/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 · 🎱 로또 번호 뽑기 — 독립 모듈 v1.0.0 (개미놀이터 미니게임)
   ─ 기존 파일(app.js · index.html · v480_widgets.* · sw.js · worker/*)을 전혀 건드리지 않는다.
   ─ 연동: <script src="ml_lotto_game.js?v=1"></script> 한 줄 + window.openLottoGame() 호출
   ─ v4.12.84: 🏆 1~3등 일치 공지 버튼 + 번호 비교 모달(뒤로가기 LIFO) · 📺 추첨 생방송 공식 링크(토 20:20~20:50 KST LIVE 배지)
   ─ 공개 API: window.openLottoGame() / window.MLLottoGame
       { version, open, close, isOpen, isBusy, drawBatch(count, opts),
         buildCardCanvas(sets, ts) → Promise<canvas>, getState, resetState,
         getOptions, setOptions(opts), setSound(on), EFFECTS, STORE_KEY, _test }
   ─ 저장: localStorage 키 "ml_lotto_game_v1"
       { v:1, sound:true, opts:{count:5,bonus:false,fixed:[],exclude:[]},
         recent:[{ ts, count, games:[{label,numbers:[6],bonus:number|null}] }] }  (최근 10세트 · v4.12.32 기본 보너스 공 제외)
   ─ 추첨기 (🎱 추첨기 탭)
       · Canvas 2D 물리 추첨기: 유리 돔 안 로또 공 45개(동행복권 공식 5색) 실시간 중력·충돌·소용돌이
       · 하단 버튼 2개: 🎲 섞기(랜덤 14종 과격 이펙트) | ✨ 기운 받기(랜덤 6종 행운 의식)
         + 풀폭 골드 🎱 번호 추첨하기 (추첨 직전에도 14종 중 랜덤 1개 자동 발동)
         + 유리 돔 직접 탭 = 랜덤 이펙트(지점 기준 망치 등)
       · 🎲 섞기 14종: 강풍 회오리 · 망치 탕! · 발차기 뻥! · 원투 펀치! · 핵폭발! · 번개 감전! ·
         블랙홀! · 지진 대폭발! · 무중력 우주! · 쓰나미 대파도! · 우주선 레이저 폭격! ·
         냥냥펀치! · 모기 윙~ · 삐약이 부리 콕!
       · ✨ 기운 받기 6종: 간절히 기도하기 · 황금 돼지꿈 · 황금 똥꿈 · 불기둥 떡상 ·
         조상님 현몽 · 네잎클로버 폭풍  (기운 충전 배지는 추첨 전까지 유지)
       · 추첨 연출: 빛나며 튜브/레일로 슈웅~ 빨려 올라와 트레이에 탕! 바운스 + 황금 스파크/컨페티
         1게임 = 공 1개씩 스릴 있게 / 5게임·10게임 = 빠른 연속 콤보 드롭 + 즉시 결과 보기(스킵)
       · 옵션: 1게임 / 5게임(1장) / 10게임 · 보너스 공 포함(기본 꺼짐 · 켜면 기억) · 고정수(최대 3)/제외수(최대 10) · 효과음(WebAudio 0파일)
       · 결과: A~E / 1~10 라벨 · 오름차순 정렬 · 복사(복사됨!) · 최근 기록(최대 10세트)
       · 공유 카드 PNG 1080px 폭(2x = 2160px) — 다크 네이비 + 골드 · [로고] 마켓라이브 · 행운의 로또 번호
   ─ 📜 지난 번호 탭 (온디맨드 · 실패해도 콘솔 에러 0 · 깔끔한 대기 안내)
       · window.ML_LOTTO_API_BASE (기본 https://chartlive-proxy.chartlive.workers.dev/lotto)
         GET {BASE}/latest · GET {BASE}?round=N · GET {BASE}/stats
         응답: { round, date, numbers[6], bonus, prize1, winners1,
                 stores:{ first:[{name,type,addr}], second:[{name,addr}] },
                 stats:{ hot:[{n,count}], cold:[{n,miss}] } }  (data/result 래핑 및 동행복권 필드 별칭 허용)
       · 최신/특정 회차 조회 · 당첨번호 5색 공 · 추첨일 · 1등 당첨금/당첨자 수
       · 내 최근 뽑은 번호 자동 대조(일치 번호 강조 · N개 일치 · 등수)
       · 📷 QR 당첨 확인: 동행복권 QR URL 파서 parseLottoQR() — 카메라(BarcodeDetector) +
         사진 확인(input file) + QR 링크 직접 붙여넣기 폴백 · 닫기 시 카메라 트랙 stop()
       · 🏪 1·2등 배출점 접힘 영역(1등 자동/수동/반자동 배지 + 2등 목록)
       · 📊 최다·최장 미출현 번호 통계(HOT/COLD TOP 5) — 번호 탭 → 고정수/제외수 바로 반영
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  if (window.MLLottoGame && window.MLLottoGame.version) return;

  var VERSION = '1.0.1';
  var STORE_KEY = 'ml_lotto_game_v1';
  var FONT = '"Pretendard Variable", Pretendard, -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", "Noto Sans CJK KR", Roboto, "Segoe UI", sans-serif';
  var EMOJI_FONT = '"Apple Color Emoji", "Noto Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", sans-serif';
  var TAU = Math.PI * 2;
  var KST_MS = 9 * 3600e3;
  var RECENT_MAX = 10;
  var FIXED_MAX = 3;
  var EXCLUDE_MAX = 10;
  var BASE = '';
  try {
    var _cs = document.currentScript || document.querySelector('script[src$="ml_lotto_game.js"], script[src*="ml_lotto_game.js"]');
    if (_cs && _cs.src) BASE = _cs.src.replace(/[^/]*$/, '');
  } catch (_) {}

  /* v4.12.84 · 📺 실시간 추첨 방송은 공식 외부 링크만(임베드 금지) + 🏆 1~3등 일치 공지 */
  var LOTTO_LIVE_URL = 'https://www.youtube.com/@MBC_Lotto645_Pension/streams';
  var LOTTO_PROG_URL = 'https://program.imbc.com/lotto';

  /* ────────────────────────────────────────────────────────────────
     0) 유틸
     ──────────────────────────────────────────────────────────────── */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function kstDate(ms) { return new Date((ms || Date.now()) + KST_MS); }
  function kstYmd(ms) { var d = kstDate(ms); return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()); }
  function kstYmdDot(ms) { return kstYmd(ms).replace(/-/g, '.'); }
  function kstYmdCompact(ms) { return kstYmd(ms).replace(/-/g, ''); }
  function kstHM(ms) { var d = kstDate(ms); return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }
  function kstStamp(ms) {
    var d = kstDate(ms);
    var wd = ['일', '월', '화', '수', '목', '금', '토'][d.getUTCDay()];
    return d.getUTCFullYear() + '.' + pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' (' + wd + ') ' + pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()) + ' KST';
  }
  function kstShort(ms) {
    var d = kstDate(ms);
    return pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' ' + pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes());
  }
  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function reduceMotion() {
    try { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (_) { return false; }
  }
  function roundRect(g, x, y, w, h, r) {
    r = Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2);
    g.beginPath();
    g.moveTo(x + r, y);
    g.arcTo(x + w, y, x + w, y + h, r);
    g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + w, y, r);
    g.closePath();
  }
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  var _rbuf = null, _rpos = 0;
  function rand() {
    try {
      if (!_rbuf || _rpos >= _rbuf.length) {
        _rbuf = new Uint32Array(64);
        (window.crypto || window.msCrypto).getRandomValues(_rbuf);
        _rpos = 0;
      }
      return _rbuf[_rpos++] / 4294967296;
    } catch (_) { return Math.random(); }
  }
  function rndInt(n) { return Math.floor(rand() * n); }
  function rndRange(a, b) { return a + (b - a) * rand(); }
  function pick(arr) { return arr[rndInt(arr.length)]; }
  function shuffleArr(a) {
    for (var i = a.length - 1; i > 0; i--) {
      var j = rndInt(i + 1), t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function hexToRgb(hex) {
    var h = String(hex || '').replace('#', '');
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var n = parseInt(h, 16);
    return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 };
  }
  function rgba(hex, a) { var c = hexToRgb(hex); return 'rgba(' + c.r + ',' + c.g + ',' + c.b + ',' + a + ')'; }

  /* ────────────────────────────────────────────────────────────────
     1) 로또 공 5색 (한국 동행복권 공식 색상)
     ──────────────────────────────────────────────────────────────── */
  var COLORS = {
    y:  { l: '#ffe27a', c: '#fbc400', d: '#b98b00', hex: '#fbc400' },   /* 1~10  노랑 */
    b:  { l: '#b5e6fb', c: '#69c8f2', d: '#3c9bc9', hex: '#69c8f2' },   /* 11~20 파랑 */
    r:  { l: '#ffb3b3', c: '#ff7272', d: '#cc4b4b', hex: '#ff7272' },   /* 21~30 빨강 */
    g:  { l: '#d6d6d6', c: '#aaaaaa', d: '#7d7d7d', hex: '#aaaaaa' },   /* 31~40 회색 */
    gr: { l: '#d8efa0', c: '#b0d840', d: '#86ab24', hex: '#b0d840' }    /* 41~45 초록 */
  };
  function colorKeyOf(n) { return n <= 10 ? 'y' : (n <= 20 ? 'b' : (n <= 30 ? 'r' : (n <= 40 ? 'g' : 'gr'))); }
  function colorOf(n) { return COLORS[colorKeyOf(n)]; }

  /* ────────────────────────────────────────────────────────────────
     2) 옵션 · 상태 (localStorage: ml_lotto_game_v1)
     ──────────────────────────────────────────────────────────────── */
  function cleanNums(a, max) {
    var out = [], seen = {};
    if (a && a.length) {
      for (var i = 0; i < a.length; i++) {
        var n = Math.floor(Number(a[i]));
        if (!(n >= 1 && n <= 45) || seen[n]) continue;
        seen[n] = 1; out.push(n);
      }
    }
    out.sort(function (x, y) { return x - y; });
    if (out.length > max) out = out.slice(0, max);
    return out;
  }
  function sanitizeOpts(o) {
    o = o && typeof o === 'object' ? o : {};
    var count = (o.count === 1 || o.count === 5 || o.count === 10) ? o.count : 5;
    var fixed = cleanNums(o.fixed, FIXED_MAX);
    var exclude = cleanNums(o.exclude, EXCLUDE_MAX);
    var fset = {}; fixed.forEach(function (n) { fset[n] = 1; });
    exclude = exclude.filter(function (n) { return !fset[n]; });
    return { count: count, bonus: o.bonus === true, fixed: fixed, exclude: exclude };   /* v4.12.32 · 보너스 공 포함은 기본 꺼짐 — 켠 경우(명시적 true)만 유지 */
  }
  function freshState() {
    return { v: 1, sound: true, opts: { count: 5, bonus: false, fixed: [], exclude: [] }, recent: [] };   /* v4.12.32 · 첫 진입 기본 보너스 공 제외(꺼짐) */
  }
  function cloneOpts(o) { return { count: o.count, bonus: o.bonus, fixed: o.fixed.slice(), exclude: o.exclude.slice() }; }

  var state = freshState();
  function loadState() {
    var st = freshState();
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (!raw) return st;
      var o = JSON.parse(raw);
      if (!o || typeof o !== 'object') return st;
      st.sound = o.sound !== false;
      st.opts = sanitizeOpts(o.opts || {});
      if (Array.isArray(o.recent)) {
        o.recent.slice(0, RECENT_MAX).forEach(function (r) {
          if (!r || !Array.isArray(r.games) || !r.games.length) return;
          var games = [];
          r.games.slice(0, 10).forEach(function (g, gi) {
            if (!g || !Array.isArray(g.numbers)) return;
            var nums = cleanNums(g.numbers, 6);
            if (nums.length !== 6) return;
            var b = Math.floor(Number(g.bonus));
            games.push({ label: String(g.label || ((r.count === 5 ? 'ABCDE' : '') + (gi + 1) + '게임')), numbers: nums, bonus: (b >= 1 && b <= 45) ? b : null });
          });
          if (!games.length) return;
          st.recent.push({ ts: Number(r.ts) || Date.now(), count: games.length, games: games });
        });
      }
    } catch (_) {}
    return st;
  }
  function saveState() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (_) {}
  }

  /* ────────────────────────────────────────────────────────────────
     3) 번호 생성 — 고정수(최대 3) · 제외수(최대 10) · 오름차순 · 보너스
     ──────────────────────────────────────────────────────────────── */
  function labelOf(count, i) { return count === 5 ? ('ABCDE'[i] || String(i + 1)) + '게임' : (i + 1) + '게임'; }
  function genSets(count, opts) {
    var o = sanitizeOpts(opts || state.opts);
    count = (count === 1 || count === 5 || count === 10) ? count : o.count;
    var exclSet = {}; o.exclude.forEach(function (n) { exclSet[n] = 1; });
    var fixedSet = {}; o.fixed.forEach(function (n) { fixedSet[n] = 1; });
    var pool = [];
    for (var n = 1; n <= 45; n++) if (!exclSet[n] && !fixedSet[n]) pool.push(n);
    var sets = [];
    for (var gi = 0; gi < count; gi++) {
      var bag = shuffleArr(pool.slice());
      var need = 6 - o.fixed.length;
      var picked = bag.splice(0, need);
      var nums = o.fixed.concat(picked).sort(function (a, b) { return a - b; });
      /* v4.12.32 · 보너스 공은 토글을 켰을 때만(기본 꺼짐 — 6개만) */
      var bonus = null;
      if (o.bonus && bag.length) bonus = bag.splice(rndInt(bag.length), 1)[0];
      sets.push({ label: labelOf(count, gi), numbers: nums, bonus: bonus });
    }
    return sets;
  }
  function fmtNums(nums) { return nums.map(pad2).join(' '); }
  /* v4.12.48 · 공유 카드 제작자 크레딧('by 닉네임') 제거 — 공유 텍스트에는 주소만 남긴다 */
  function mLNick() {
    try { if (window.MLNick && typeof window.MLNick.get === 'function') return String(window.MLNick.get() || '').trim(); } catch (_) {}
    return '';
  }
  function setsText(sets, ts) {
    var lines = ['🎱 마켓라이브 행운의 로또 번호 (' + kstYmdDot(ts) + ' ' + kstHM(ts) + ')'];
    sets.forEach(function (g) {
      lines.push(g.label + ': ' + fmtNums(g.numbers) + (g.bonus ? ' + ' + pad2(g.bonus) : ''));
    });
    var sh = lastHitForShare();
    if (sh) lines.push('※ 생성 번호 중 일치 ' + sh.text + ' (제 ' + sh.round + '회)');
    lines.push('※ 재미로 뽑는 번호');
    lines.push('👉 https://marketlive.kr');
    lines.push('🔍 구글·다음에서 "마켓라이브" 검색');
    return lines.join('\n');
  }
  /* ────────────────────────────────────────────────────────────────
     4) CSS (자동 주입 · 기존 페이지 스타일과 격리: .mll- 접두사)
     ──────────────────────────────────────────────────────────────── */
  var CSS = [
    '.mll-backdrop{position:fixed;inset:0;z-index:190;background:rgba(3,6,14,.72);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);opacity:0;transition:opacity .26s ease;}',
    '.mll-backdrop.on{opacity:1;}',
    '.mll-wrap{position:fixed;inset:0;z-index:192;display:flex;align-items:flex-end;justify-content:center;pointer-events:none;}',
    '.mll-wrap[hidden],.mll-backdrop[hidden],.mll[hidden],.mll [hidden]{display:none!important;}',
    'html.mll-open,html.mll-open body{overflow:hidden!important;}',
    '.mll,.mll *{box-sizing:border-box;}',
    '.mll{pointer-events:auto;position:relative;display:flex;flex-direction:column;width:100%;max-width:560px;height:94dvh;max-height:860px;color:#eef2f9;background:radial-gradient(120% 60% at 50% 0%,#16233f 0%,rgba(13,20,38,0) 62%),linear-gradient(180deg,#0b1224 0%,#0a101f 55%,#070c17 100%);border:1px solid rgba(245,196,81,.3);border-bottom:0;border-radius:24px 24px 0 0;box-shadow:0 -24px 70px rgba(0,0,0,.65),inset 0 1px 0 rgba(255,255,255,.06);overflow:hidden;transform:translateY(104%);transition:transform .34s cubic-bezier(.2,.9,.25,1);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Segoe UI",sans-serif;font-size:14px;line-height:1.4;letter-spacing:-.2px;text-align:left;color-scheme:dark;}',
    '.mll.on{transform:translateY(0);}',
    '@media (min-width:760px){',
    '  .mll-wrap{align-items:center;padding:24px;}',
    '  .mll{width:468px;height:min(94dvh,880px);border:1px solid rgba(245,196,81,.3);border-radius:26px;box-shadow:0 36px 90px rgba(0,0,0,.68),inset 0 1px 0 rgba(255,255,255,.06);transform:scale(.95);opacity:0;transition:transform .24s cubic-bezier(.2,.9,.25,1),opacity .2s ease;}',
    '  .mll.on{transform:none;opacity:1;}',
    '}',
    '.mll:focus{outline:none;}',
    '.mll button:focus{outline:none;}',
    '.mll button:focus-visible{outline:2px solid rgba(245,196,81,.8);outline-offset:2px;}',
    ':where(.mll) button{font-family:inherit;letter-spacing:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent;margin:0;border:0;background:none;color:inherit;padding:0;}',
    ':where(.mll) p{margin:0;}:where(.mll) h2{margin:0;}:where(.mll) ul{margin:0;padding:0;list-style:none;}:where(.mll) i{font-style:normal;}',
    '.mll-grab{display:none;}',
    '@media (max-width:759px){.mll{padding-bottom:env(safe-area-inset-bottom,0px);}.mll-grab{display:grid;place-items:center;height:12px;flex:0 0 auto;}.mll-grab span{width:38px;height:4px;border-radius:2px;background:rgba(255,255,255,.16);}}',
    '@media (min-width:760px){.mll-grab{display:none;}}',

    /* 헤더 */
    '.mll-hd{display:flex;align-items:center;gap:9px;padding:5px 12px 5px 14px;flex:0 0 auto;}',
    '.mll-hd-ic{flex:0 0 auto;width:36px;height:36px;border-radius:13px;display:grid;place-items:center;font-size:19px;background:radial-gradient(circle at 30% 25%,rgba(255,231,176,.38),rgba(245,196,81,.09) 62%,transparent);border:1px solid rgba(245,196,81,.42);box-shadow:0 0 20px rgba(245,196,81,.18);}',
    '.mll-hd-t{flex:1 1 auto;min-width:0;}',
    '.mll-hd-t h2{font-size:17px;font-weight:850;letter-spacing:-.5px;color:#fff3d6;line-height:1.22;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-hd-t p{margin-top:1px;font-size:11px;font-weight:650;color:#9aa7bd;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-icbtn{flex:0 0 auto;width:34px;height:34px;border-radius:11px;display:grid;place-items:center;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.1)!important;color:#b9c4d8!important;font-size:15px;line-height:1;}',
    '.mll-icbtn:active{transform:scale(.93);}',

    /* 옵션 */
    '.mll-opts{flex:0 0 auto;padding:0 14px 4px;display:flex;flex-direction:column;gap:4px;}',
    '.mll-seg{display:flex;gap:5px;}',
    '.mll-seg button{flex:1 1 0;height:31px;border-radius:11px;font-size:12.5px;font-weight:800;letter-spacing:-.3px;color:#9aa7bd!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.085)!important;display:inline-flex;align-items:center;justify-content:center;gap:4px;white-space:nowrap;min-width:0;}',
    '.mll-seg button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;box-shadow:0 6px 16px rgba(245,196,81,.22);}',
    '.mll-seg button i{font-style:normal;font-size:10.5px;font-weight:750;opacity:.82;}',
    '.mll-orow{display:flex;gap:6px;}',
    '.mll-otog{flex:1 1 0;height:28px;border-radius:10px;font-size:11.5px;font-weight:750;letter-spacing:-.2px;color:#9aa7bd!important;background:rgba(255,255,255,.04)!important;border:1px solid rgba(255,255,255,.08)!important;display:inline-flex;align-items:center;justify-content:center;gap:4px;white-space:nowrap;min-width:0;}',
    '.mll-otog.on{color:#ffe7b0!important;background:rgba(245,196,81,.13)!important;border-color:rgba(245,196,81,.52)!important;}',
    '.mll-otog:active{transform:scale(.985);}',

    /* 본문 · 무대 */
    '.mll-body{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;overflow-y:auto;overflow-x:hidden;padding:0 14px 6px;-webkit-overflow-scrolling:touch;overscroll-behavior:auto;}',
    '.mll-body::-webkit-scrollbar{width:0;height:0;display:none;}',
    '.mll-stage{position:relative;width:100%;flex:0 0 auto;margin-top:2px;}',
    '.mll-stage canvas{display:block;width:100%;height:auto;touch-action:manipulation;-webkit-tap-highlight-color:transparent;cursor:pointer;}',
    '.mll-badge{position:absolute;left:50%;top:6px;transform:translate(-50%,-8px) scale(.94);z-index:5;pointer-events:none;display:flex;flex-direction:column;align-items:center;gap:1px;max-width:92%;padding:6px 15px 7px;border-radius:999px;background:rgba(8,12,24,.88);border:1px solid rgba(245,196,81,.58);box-shadow:0 10px 24px rgba(0,0,0,.5),0 0 20px rgba(245,196,81,.24);opacity:0;transition:opacity .16s ease,transform .16s ease;white-space:nowrap;overflow:hidden;}',
    '.mll-badge.on{opacity:1;transform:translate(-50%,0) scale(1);}',
    '.mll-badge b{display:block;font-size:13.5px;font-weight:900;color:#ffe7b0;letter-spacing:-.3px;line-height:1.2;}',
    '.mll-badge em{display:block;font-style:normal;font-size:11px;font-weight:750;color:#9aa7bd;letter-spacing:-.2px;line-height:1.2;}',
    /* v4.12.35 · 옛 상단 이름 배지는 숨김 — 같은 멘트를 이제 기계 몸통 슬램이 크게 보여 준다(요소·클래스는 그대로 두어 기존 검수 호환) */
    '.mll-badge{display:none!important;}',
    /* v4.12.35 · 🎱 섞기/기운 받기 멘트 슬램 — 기계 몸통 위(돔 아래 ~ 트레이 위) 정중앙 · 공 45개/트레이/진행자 0% 가림 */
    '.mll-slam{position:absolute;left:50%;top:65%;transform:translate(-50%,-50%) scale(.4);z-index:5;pointer-events:none;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;padding:13px 14px 10px;border-radius:14px;opacity:0;text-align:center;white-space:nowrap;isolation:isolate;}',
    '.mll-slam.mix{border:1.5px solid rgba(110,232,255,.92);background:linear-gradient(180deg,rgba(8,22,40,.93),rgba(5,13,26,.93));box-shadow:inset 0 0 0 1px rgba(110,232,255,.22),0 0 26px rgba(56,200,255,.55),0 14px 32px rgba(0,0,0,.55);}',
    '.mll-slam.aura{border:1.5px solid rgba(255,215,110,.94);background:linear-gradient(180deg,rgba(42,30,8,.93),rgba(22,15,5,.93));box-shadow:inset 0 0 0 1px rgba(255,225,140,.22),0 0 28px rgba(255,196,64,.55),0 14px 32px rgba(0,0,0,.55);}',
    '.mll-slam .mll-slam-chip{position:absolute;left:50%;top:-10px;transform:translateX(-50%);font-style:normal;font-size:9.5px;font-weight:900;letter-spacing:-.1px;padding:3px 10px;border-radius:999px;line-height:1.25;z-index:2;}',
    '.mll-slam.mix .mll-slam-chip{color:#04141f;background:linear-gradient(135deg,#a8f4ff,#3fd3ff);box-shadow:0 0 14px rgba(70,210,255,.65);}',
    '.mll-slam.aura .mll-slam-chip{color:#1a1206;background:linear-gradient(135deg,#fff0c0,#f5c451 60%,#e0a62e);box-shadow:0 0 14px rgba(255,200,70,.65);}',
    '.mll-slam-t{display:block;font-size:20px;font-weight:900;letter-spacing:-.7px;line-height:1.16;}',
    '.mll-slam.mix .mll-slam-t{color:#8cecff;text-shadow:0 0 10px rgba(90,220,255,.95),0 0 24px rgba(40,160,255,.75),0 2px 0 rgba(0,0,0,.6);}',
    '.mll-slam.aura .mll-slam-t{color:#ffe78f;text-shadow:0 0 10px rgba(255,205,80,.95),0 0 24px rgba(255,150,30,.75),0 2px 0 rgba(0,0,0,.6);}',
    '.mll-slam-s{display:block;font-style:normal;font-size:10px;font-weight:800;letter-spacing:-.15px;line-height:1.3;}',
    '.mll-slam.mix .mll-slam-s{color:#bfeaff;}',
    '.mll-slam.aura .mll-slam-s{color:#ffe2a8;}',
    '.mll-slam-sparks{position:absolute;inset:0;pointer-events:none;z-index:1;}',
    '.mll-slam .mll-slam-sp{position:absolute;left:50%;top:50%;width:5px;height:5px;border-radius:50%;background:var(--c,#7ee9ff);box-shadow:0 0 8px var(--c,#7ee9ff);opacity:0;pointer-events:none;animation:mllSlamSpark .9s ease-out forwards;}',
    '.mll-stage.pc .mll-slam-t{font-size:23px;}',
    '.mll-slam.on{animation:mllSlamPop 1.45s cubic-bezier(.16,1.3,.3,1) both;}',
    '@keyframes mllSlamPop{0%{opacity:0;transform:translate(-50%,-50%) scale(2.15) rotate(-4deg);}14%{opacity:1;transform:translate(-50%,-50%) scale(.9) rotate(1.6deg);}24%{transform:translate(-50%,-50%) scale(1.06) rotate(-.8deg);}34%{transform:translate(-50%,-50%) scale(1) rotate(0);}78%{opacity:1;transform:translate(-50%,-50%) scale(1);}100%{opacity:0;transform:translate(-50%,-50%) scale(1.08) translateY(-4px);}}',
    '@keyframes mllSlamSpark{0%{opacity:1;transform:translate(-50%,-50%) scale(1);}100%{opacity:0;transform:translate(calc(-50% + var(--dx,0px)),calc(-50% + var(--dy,0px))) scale(.2);}}',

    /* 🎤 진행자(루나/레오) — 크로마키 누끼를 캔버스에 실시간 알파 합성(네모 박스 0%) · 미니 토글 + 플로팅 말풍선만 */
    /* v4.12.42 · 말풍선을 진행자 선택 버튼 오른쪽으로 살짝 피워(위·오른쪽) — 산타 루나 토끼귀 머리띠를 가리지 않는다 */
    '.mll-luna{position:absolute;left:5px;top:5px;z-index:6;display:flex;flex-direction:row;align-items:flex-start;gap:4px;max-width:92%;pointer-events:none;}',
    '.mll-luna-bub{position:relative;flex:0 0 auto;max-width:160px;min-width:0;padding:4px 8px 5px;border-radius:12px;border-top-left-radius:4px;background:linear-gradient(180deg,rgba(16,36,58,.95),rgba(8,20,36,.95));border:1px solid rgba(110,232,255,.58);box-shadow:0 5px 14px rgba(0,0,0,.44),0 0 12px rgba(70,170,255,.14);color:#e9f6ff;font-size:10px;font-weight:800;letter-spacing:-.3px;line-height:1.28;text-align:left;word-break:keep-all;}',
    '.mll-luna-bub::after{content:"";position:absolute;left:15px;bottom:-5px;width:8px;height:8px;transform:rotate(45deg);background:rgba(9,22,39,.95);border-right:1px solid rgba(110,232,255,.58);border-bottom:1px solid rgba(110,232,255,.58);}',
    '.mll-luna-bub b{font-weight:800;color:#e9f6ff;}',
    '.mll-luna-bub.pop{animation:mllBubPop .26s cubic-bezier(.2,1.5,.4,1);}',
    '@keyframes mllBubPop{0%{transform:scale(.93);opacity:.45;}100%{transform:none;opacity:1;}}',
    '.mll-host{display:flex;gap:3px;pointer-events:auto;}',
    '.mll-host button{flex:0 0 auto;min-width:40px;height:22px;padding:0 9px;border-radius:8px;font-size:10.5px;font-weight:850;letter-spacing:-.3px;color:#9aa7bd!important;background:rgba(255,255,255,.06)!important;border:1px solid rgba(255,255,255,.12)!important;display:inline-flex;align-items:center;justify-content:center;white-space:nowrap;line-height:1;box-shadow:0 2px 8px rgba(0,0,0,.35);}',
    '.mll-host button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;box-shadow:0 4px 12px rgba(245,196,81,.24);}',
    '.mll-luna.leo .mll-luna-bub{border-color:rgba(245,196,81,.55);background:linear-gradient(180deg,rgba(44,33,14,.95),rgba(22,17,8,.95));box-shadow:0 5px 14px rgba(0,0,0,.44),0 0 12px rgba(245,196,81,.14);color:#fff3d6;}',
    '.mll-luna.leo .mll-luna-bub::after{background:rgba(24,18,9,.95);border-color:rgba(245,196,81,.55);}',
    '.mll-luna.leo .mll-luna-bub b{color:#fff3d6;}',
    '.mll-hostvid{position:absolute;left:0;top:0;width:1px;height:1px;opacity:0.01;pointer-events:none;z-index:0;}',
    '.mll-stage.pc .mll-luna-bub{border-radius:13px;font-size:11px;padding:5px 9px 6px;max-width:184px;}',

    /* 결과 */
    '.mll-res{margin-top:8px;flex:0 0 auto;}',
    '.mll-res-hd{display:flex;align-items:center;justify-content:space-between;gap:6px;padding:2px 2px 7px;}',
    '.mll-res-hd b{flex:0 0 auto;font-size:13.5px;font-weight:850;color:#fff3d6;letter-spacing:-.3px;white-space:nowrap;}',
    '.mll-res-hd span{flex:1 1 auto;min-width:0;font-size:10.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:right;font-variant-numeric:tabular-nums;}',
    /* v4.12.83 · ↺ 초기화 — 이번 회차 결과만 비우기(최근 기록·옵션은 유지) */
    '.mll-res-clr{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;height:28px;padding:0 9px;border-radius:999px;font-size:10.5px;font-weight:800;letter-spacing:-.2px;white-space:nowrap;color:#c6d0e2!important;background:rgba(255,255,255,.055)!important;border:1px solid rgba(255,255,255,.13)!important;box-sizing:border-box;}',
    '.mll-res-clr:active{transform:scale(.96);}',
    '.mll-res-clr[disabled]{opacity:.45;pointer-events:none;}',
    '.mll-games{display:flex;flex-direction:column;gap:6px;}',
    '.mll-game{display:flex;align-items:center;gap:6px;padding:7px 8px 7px 9px;border-radius:13px;background:linear-gradient(170deg,rgba(255,255,255,.065),rgba(255,255,255,.02));border:1px solid rgba(245,196,81,.2);min-width:0;animation:mllGameIn .28s cubic-bezier(.2,1.2,.3,1) both;}',
    '@keyframes mllGameIn{0%{opacity:0;transform:translateY(8px) scale(.97);}100%{opacity:1;transform:none;}}',
    '.mll-game-lb{flex:0 0 auto;min-width:42px;height:24px;padding:0 6px;border-radius:8px;display:inline-grid;place-items:center;font-size:10.5px;font-weight:900;letter-spacing:-.3px;color:#1a1206;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e);white-space:nowrap;font-variant-numeric:tabular-nums;}',
    '.mll-balls{flex:1 1 auto;min-width:0;display:flex;align-items:center;gap:4px;flex-wrap:nowrap;}',
    '.mll-ball{flex:0 0 auto;width:28px;height:28px;border-radius:50%;display:inline-grid;place-items:center;font-size:12.5px;font-weight:900;color:#fff;text-shadow:0 1px 2px rgba(0,0,0,.6);font-variant-numeric:tabular-nums;letter-spacing:-.4px;background:radial-gradient(circle at 32% 26%,rgba(255,255,255,.92) 0 7%,rgba(255,255,255,.28) 16%,rgba(255,255,255,0) 34%),radial-gradient(circle at 40% 34%,var(--l) 0%,var(--c) 52%,var(--d) 100%);box-shadow:inset -2px -3px 4px rgba(0,0,0,.28),inset 1px 1px 2px rgba(255,255,255,.35),0 2px 4px rgba(0,0,0,.4);}',
    '.mll-ball.y{--l:#ffe27a;--c:#fbc400;--d:#b98b00;}',
    '.mll-ball.b{--l:#b5e6fb;--c:#69c8f2;--d:#3c9bc9;}',
    '.mll-ball.r{--l:#ffb3b3;--c:#ff7272;--d:#cc4b4b;}',
    '.mll-ball.g{--l:#d6d6d6;--c:#aaaaaa;--d:#7d7d7d;}',
    '.mll-ball.gr{--l:#d8efa0;--c:#b0d840;--d:#86ab24;}',
    '.mll-ball.bn{box-shadow:inset -2px -3px 4px rgba(0,0,0,.28),inset 1px 1px 2px rgba(255,255,255,.35),0 0 0 1.5px #ffe7b0,0 2px 4px rgba(0,0,0,.4);}',
    '.mll-plus{flex:0 0 auto;font-size:13px;font-weight:900;color:#f5c451;margin:0 1px;line-height:1;}',
    '.mll-res-acts{display:flex;gap:6px;margin-top:8px;}',
    '.mll-res-acts .mll-btn{flex:1 1 0;height:40px;font-size:12px;padding:0 6px;}',

    /* 최근 기록 */
    '.mll-hist{margin-top:11px;flex:0 0 auto;}',
    '.mll-hist-t{width:100%;height:36px;border-radius:11px;display:flex;align-items:center;justify-content:center;gap:5px;font-size:12px;font-weight:800;color:#b9c4d8!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.09)!important;}',
    '.mll-hist-t i{display:inline-grid;place-items:center;min-width:17px;height:17px;padding:0 5px;border-radius:999px;font-size:10px;font-weight:850;background:rgba(245,196,81,.18);color:#ffe7b0;}',
    /* v4.12.90 · ⭐ 번호 보관 UI */
    '.mll-star{margin-left:auto;flex:0 0 auto;height:26px;padding:0 8px;border-radius:999px;font-size:11px;font-weight:800;color:#ffe7b0!important;background:rgba(245,196,81,.14)!important;border:1px solid rgba(245,196,81,.34)!important;}',
    '.mll-sv-list{list-style:none;margin:6px 0 0;padding:0;display:flex;flex-direction:column;gap:8px;}',
    '.mll-sv-item{border-radius:12px;padding:9px 10px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);}',
    '.mll-sv-hd{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:6px;}',
    '.mll-sv-when{font-size:10.5px;font-weight:700;color:#8a97ab;}',
    '.mll-sv-wait{font-size:11px;font-weight:800;color:#9dc0ff;background:rgba(79,140,255,.14);border:1px solid rgba(79,140,255,.34);border-radius:999px;padding:2px 8px;}',
    '.mll-sv-win{font-size:11.5px;font-weight:850;color:#181003;background:linear-gradient(180deg,#f8e2a4,#e5c05b);border-radius:999px;padding:2px 9px;}',
    '.mll-sv-lose{font-size:11px;font-weight:800;color:#8a97ab;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:999px;padding:2px 8px;}',
    '.mll-sv-near{font-size:11px;font-weight:800;color:#e6c675;background:rgba(230,198,117,.12);border:1px solid rgba(230,198,117,.3);border-radius:999px;padding:2px 8px;}',
    '.mll-sv-date{font-size:10px;font-weight:600;color:#7f8fab;}',
    '.mll-sv-del{margin-left:auto;width:24px;height:24px;border-radius:50%;font-size:11px;color:#9aa7bb!important;background:rgba(255,255,255,.06)!important;border:1px solid rgba(255,255,255,.1)!important;}',
    '.mll-sv-nums{display:flex;align-items:center;gap:4px;flex-wrap:wrap;margin:2px 0 6px;}',
    '.mll-sv-nums .mll-ball{width:22px;height:22px;font-size:10px;}',
    '.mll-sv-game{display:flex;align-items:center;gap:6px;padding:3px 0;}',
    '.mll-sv-lb{flex:0 0 auto;font-size:10.5px;font-weight:700;color:#a9b8d0;min-width:38px;}',
    '.mll-sv-game .mll-balls{flex:1 1 auto;display:flex;gap:3px;flex-wrap:wrap;}',
    '.mll-sv-rank{flex:0 0 auto;font-size:10.5px;font-weight:850;border-radius:999px;padding:1px 7px;}',
    '.mll-sv-rank.none{color:#8a97ab;background:rgba(255,255,255,.05);}',
    '.mll-sv-rank.r1,.mll-sv-rank.r2,.mll-sv-rank.r3{color:#181003;background:linear-gradient(180deg,#f8e2a4,#e5c05b);}',
    '.mll-sv-rank.r4,.mll-sv-rank.r5{color:#ffe7b0;background:rgba(245,196,81,.16);}',
    '.mll-ball.wn{box-shadow:inset -2px -3px 4px rgba(0,0,0,.28),inset 1px 1px 2px rgba(255,255,255,.35),0 0 0 1.5px #e6c675;}',
    '.mll-hist-list{margin-top:6px;display:flex;flex-direction:column;gap:5px;}',
    '.mll-hist-item{display:flex;align-items:center;gap:7px;width:100%;text-align:left;padding:8px 10px;border-radius:11px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.07);min-width:0;}',
    '.mll-hist-item:active{transform:scale(.99);}',
    '.mll-hi-d{flex:0 0 auto;font-size:10.5px;font-weight:750;color:#8e9bb0;font-variant-numeric:tabular-nums;white-space:nowrap;}',
    '.mll-hi-v{flex:1 1 auto;min-width:0;font-size:11.5px;font-weight:800;color:#ffe7b0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:-.1px;}',
    '.mll-hi-n{flex:0 0 auto;font-size:10px;font-weight:750;color:#8e9bb0;white-space:nowrap;}',
    '.mll-hist-empty{padding:10px 2px 2px;font-size:11.5px;font-weight:650;color:#7d8aa0;text-align:center;line-height:1.5;}',

    /* 하단 메인 액션 (버튼 2개) */
    '.mll-foot{flex:0 0 auto;padding:6px 14px calc(8px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(255,255,255,.075);background:linear-gradient(180deg,rgba(10,16,31,.55),rgba(8,13,25,.97));}',
    '.mll-main{display:flex;flex-direction:column;gap:5px;}',
    '.mll-btn{height:42px;padding:0 13px;border-radius:14px;display:inline-flex;align-items:center;justify-content:center;gap:6px;font-size:14px;font-weight:850;letter-spacing:-.3px;white-space:nowrap;transition:transform .1s ease,opacity .15s;flex:0 0 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-btn:active{transform:scale(.98);}',
    '.mll-btn.mix{width:100%;color:#ffe7b0!important;background:linear-gradient(180deg,rgba(245,196,81,.17),rgba(245,196,81,.065))!important;border:1px solid rgba(245,196,81,.52)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 6px 16px rgba(0,0,0,.25);}',
    '.mll-btn.mix.skip{color:#1a1206!important;background:linear-gradient(135deg,#fff0c6,#f5c451)!important;border-color:rgba(255,231,176,.75)!important;box-shadow:0 8px 20px rgba(245,196,81,.26);}',
    '.mll-btn.primary{width:100%;height:48px;font-size:15px;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.72)!important;box-shadow:0 10px 24px rgba(245,196,81,.28);}',
    '.mll-btn.ghost{color:#dbe3f2!important;background:rgba(255,255,255,.055)!important;border:1px solid rgba(255,255,255,.11)!important;}',
    '.mll-btn[disabled]{opacity:.62;pointer-events:none;}',
    /* v4.12.44 · 🎟️ 로또 사러 가기 — 공식 동행복권 이동(과도한 베팅 유도 문구 없이 안내 뉘앙스) */
    /* v4.12.83 · 🎟️ 로또 사러 가기 + 📍 가까운 판매점(네이버 지도 거리순) 2열 버튼 */
    '.mll-buy-row{display:grid;grid-template-columns:1fr 1fr;gap:6px;}',
    '.mll-buy{width:100%;min-width:0;min-height:40px;padding:4px 4px 5px;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;font-size:12px;font-weight:850;letter-spacing:-.25px;line-height:1.25;text-align:center;white-space:nowrap;text-decoration:none!important;color:#dbe3f2!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.13)!important;box-sizing:border-box;}',
    '.mll-buy-t{display:block;max-width:100%;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-buy small{display:block;font-size:9.5px;font-weight:700;color:#8e9bb0;line-height:1.2;letter-spacing:-.1px;}',
    '.mll-buy:active{transform:scale(.985);}',

    /* 숫자 선택 미니 시트 (고정수 · 제외수) */
    '.mll-nsheet{position:absolute;inset:0;z-index:26;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.985),rgba(6,10,20,.995));padding:12px 14px calc(14px + env(safe-area-inset-bottom,0px));}',
    '.mll-nsheet-hd{display:flex;align-items:center;gap:8px;padding:2px 2px 8px;flex:0 0 auto;}',
    '.mll-nsheet-hd b{flex:1 1 auto;font-size:15px;font-weight:850;color:#fff3d6;letter-spacing:-.4px;}',
    '.mll-ntabs{display:flex;gap:6px;flex:0 0 auto;}',
    '.mll-ntabs button{flex:1 1 0;height:36px;border-radius:11px;font-size:12.5px;font-weight:850;letter-spacing:-.2px;color:#9aa7bd!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.085)!important;display:inline-flex;align-items:center;justify-content:center;gap:4px;}',
    '.mll-ntabs button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mll-ntabs button.on.exc{color:#2a0808!important;background:linear-gradient(135deg,#ffc2c2,#ff7272 55%,#d14b4b)!important;border-color:rgba(255,190,190,.7)!important;}',
    '.mll-nhint{margin:8px 2px 8px!important;font-size:11px;font-weight:650;color:#8e9bb0;line-height:1.45;flex:0 0 auto;}',
    '.mll-ngrid{flex:1 1 auto;min-height:0;overflow-y:auto;display:grid;grid-template-columns:repeat(9,1fr);gap:5px;align-content:start;padding:2px 0 6px;}',
    '.mll-ngrid::-webkit-scrollbar{width:0;height:0;display:none;}',
    '.mll-ngrid button{position:relative;height:34px;border-radius:9px;display:grid;place-items:center;font-size:12px;font-weight:850;color:#fff!important;text-shadow:0 1px 2px rgba(0,0,0,.5);font-variant-numeric:tabular-nums;background:radial-gradient(circle at 40% 30%,var(--l) 0%,var(--c) 62%,var(--d) 100%);border:1.5px solid transparent!important;opacity:.8;}',
    '.mll-ngrid button.on-fx{opacity:1;border-color:#ffe7b0!important;box-shadow:0 0 0 2px rgba(245,196,81,.6),0 0 12px rgba(245,196,81,.45);}',
    '.mll-ngrid button.on-fx::after{content:"★";position:absolute;top:-3px;right:-1px;font-size:9px;color:#ffe7b0;text-shadow:0 0 4px #000,0 0 2px #000;}',
    '.mll-ngrid button.on-ex{opacity:.34;border-color:rgba(255,114,114,.95)!important;}',
    '.mll-ngrid button.on-ex::after{content:"";position:absolute;left:14%;right:14%;top:50%;height:2px;margin-top:-1px;background:#ff7272;transform:rotate(-32deg);border-radius:2px;box-shadow:0 0 4px rgba(0,0,0,.6);}',
    '.mll-nsheet-ft{display:flex;gap:7px;padding-top:8px;flex:0 0 auto;}',
    '.mll-nsheet-ft .mll-btn{flex:1 1 0;height:44px;}',

    /* 공유 오버레이 */
    '.mll-share{position:absolute;inset:0;z-index:30;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.975),rgba(6,10,20,.995));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);padding:12px 14px calc(14px + env(safe-area-inset-bottom,0px));overflow:hidden;}',
    '.mll-share[hidden]{display:none!important;}',
    '.mll-share-hd{display:flex;align-items:center;gap:8px;flex:0 0 auto;padding:2px 2px 10px;}',
    '.mll-share-hd b{flex:1 1 auto;font-size:15px;font-weight:850;color:#fff3d6;letter-spacing:-.4px;}',
    '.mll-share-prev{flex:1 1 auto;min-height:0;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:2px 0;}',
    '.mll-share-prev img{max-width:100%;max-height:100%;width:auto;height:auto;border-radius:14px;box-shadow:0 18px 44px rgba(0,0,0,.55),0 0 0 1px rgba(245,196,81,.3);object-fit:contain;display:block;}',
    '.mll-share-meta{margin-top:8px!important;text-align:center;font-size:10.5px;font-weight:700;color:#8e9bb0;letter-spacing:-.1px;flex:0 0 auto;}',
    '.mll-share-acts{display:flex;flex-direction:column;gap:7px;margin-top:9px;flex:0 0 auto;}',
    '.mll-share-row{display:flex;gap:7px;}',
    '.mll-share-row .mll-btn{flex:1 1 0;height:42px;font-size:12.5px;}',
    '.mll-share-acts .mll-btn.primary{height:48px;font-size:14px;}',
    '.mll-share-hint{margin-top:7px!important;text-align:center;font-size:10.5px;font-weight:650;color:#7d8aa0;line-height:1.45;flex:0 0 auto;}',
    '.mll-share-spin{width:34px;height:34px;border-radius:50%;border:3px solid rgba(245,196,81,.25);border-top-color:#f5c451;animation:mllSpin .8s linear infinite;}',
    '@keyframes mllSpin{to{transform:rotate(360deg);}}',

    /* 토스트 */
    '.mll-toast{position:absolute;left:50%;bottom:110px;z-index:40;transform:translate(-50%,10px);max-width:86%;padding:9px 14px;border-radius:12px;background:rgba(238,242,249,.95);color:#0b1120;font-size:12px;font-weight:750;letter-spacing:-.2px;text-align:center;opacity:0;pointer-events:none;transition:opacity .18s,transform .18s;box-shadow:0 10px 28px rgba(0,0,0,.45);}',
    '.mll-toast.on{opacity:1;transform:translate(-50%,0);}',

    /* 모션 최소화 */
    '@media (prefers-reduced-motion: reduce){',
    '  .mll,.mll *{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;}',
    '}',
    '@media (max-width:359px){',
    '  .mll-hd-t h2{font-size:15.5px;}',
    '  .mll-seg button{font-size:11.5px;}',
    '  .mll-ball{width:25px;height:25px;font-size:11.5px;}',
    '  .mll-balls{gap:3px;}',
    '}'
  ].join('\n');

  var cssInjected = false;
  function injectCSS() {
    if (cssInjected) return;
    cssInjected = true;
    try {
      if (document.getElementById('mll-style')) return;
      var s = document.createElement('style');
      s.id = 'mll-style';
      s.textContent = CSS + '\n' + CSS_EXTRA;
      (document.head || document.documentElement).appendChild(s);
    } catch (_) {}
  }
  /* ────────────────────────────────────────────────────────────────
     5) DOM 구축 (모달 · 탭 · 옵션 · 결과 · 기록 · 숫자 시트 · 공유 · 지난 번호)
     ──────────────────────────────────────────────────────────────── */
  var modalBuilt = false;
  var ui = {
    open: false, busy: false, skip: false, closing: false, tab: 'draw',
    sets: null, drawn: 0, count: 5, ts: 0, shareOpen: false, nsheet: false, resCleared: false, noticeOpen: false,
    ntab: 'fixed', draftFixed: [], draftExclude: [], lastFocus: null,
    look: { loaded: false, loading: false, data: null, error: null, round: null, tried: 0, statsErr: 0 }
  };
  var els = {};
  var shareData = null;   /* { canvas, blob, url, name, text } */
  var numSheetTimer = 0;
  /* v4.12.85 · 📍 가까운 판매점 — '목록'이 아니라 '지도'로 + 내 위치 권한 사용
     · 개인정보: 좌표는 이 탭 메모리(NEAR.loc)에만 잠깐 둔다 — 서버 전송 0 · localStorage 저장 0
     · 모바일 + 좌표 확보: 네이버 지도 앱 검색(nmap://search?query=로또판매점) → 앱 내 위치 기준 '지도 + 판매점 핀'
       Android 는 intent:// + S.browser_fallback_url(지도뷰 URL) — 앱이 없으면 지도뷰로 자동 폴백
     · 모바일 지도뷰 URL: m.map.naver.com/map?query=로또판매점&lat=…&lng=…&level=14 (내 위치 중심 · 실측 200)
       ※ 실측: 이 페이지는 좌표를 주소로 바꿔 표시한다(판매점 핀은 앱/검색에서만) — 그래서 앱을 먼저 시도한다
     · 좌표를 못 구하면(거부·타임아웃·미지원): m.map.naver.com/search?query=로또판매점&siteSort=1 (페이지 안 '내위치' 탭)
     · PC: map.naver.com/p/search/로또판매점 (브라우저 위치 허용 시 '접속위치' 기준 지도+핀) */
  var NEAR = { loc: null, busy: false };
  function nearUa() { return (typeof navigator !== 'undefined' && navigator.userAgent) || ''; }
  function nearIsMobile() { return /Android|iPhone|iPad|iPod|Mobile/i.test(nearUa()); }
  function nearIsAndroid() { return /Android/i.test(nearUa()); }
  function nearWebUrl(loc) {
    var enc = encodeURIComponent('로또판매점');
    if (!nearIsMobile()) return 'https://map.naver.com/p/search/' + enc;
    if (loc && loc.lat && loc.lng) return 'https://m.map.naver.com/map?query=' + enc + '&lat=' + loc.lat + '&lng=' + loc.lng + '&level=14';
    return 'https://m.map.naver.com/search?query=' + enc + '&siteSort=1';
  }
  function nearAppUrl(loc) {
    var enc = encodeURIComponent('로또판매점');
    var appname = encodeURIComponent('https://marketlive.kr');
    if (nearIsAndroid() && loc) {
      var fb = encodeURIComponent(nearWebUrl(loc));
      return 'intent://search?query=' + enc + '&appname=' + appname + '#Intent;scheme=nmap;package=com.nhn.android.nmap;S.browser_fallback_url=' + fb + ';end';
    }
    return 'nmap://search?query=' + enc + '&appname=' + appname;
  }
  function naverNearbyUrl() { return nearWebUrl(NEAR.loc); }
  function nearGeoGet() {
    return new Promise(function (resolve) {
      if (!navigator.geolocation || !navigator.geolocation.getCurrentPosition) { resolve(null); return; }
      var done = false;
      var finish = function (v) { if (done) return; done = true; clearTimeout(tmr); resolve(v); };
      var tmr = setTimeout(function () { finish(null); }, 4500);
      try {
        navigator.geolocation.getCurrentPosition(function (pos) {
          var c = pos && pos.coords;
          if (c && isFinite(c.latitude) && isFinite(c.longitude)) {
            NEAR.loc = { lat: Math.round(c.latitude * 1e5) / 1e5, lng: Math.round(c.longitude * 1e5) / 1e5 };
            finish(NEAR.loc);
          } else finish(null);
        }, function () { finish(null); }, { timeout: 4000, maximumAge: 300000, enableHighAccuracy: false });
      } catch (_) { finish(null); }
    });
  }
  function nearSyncHref() {
    try { var a = document.getElementById('mllBuyNear'); if (a) a.setAttribute('href', nearWebUrl(NEAR.loc)); } catch (_) {}
  }
  function nearOpen(loc) {
    if (!nearIsMobile()) { try { window.open(nearWebUrl(loc), '_blank', 'noopener,noreferrer'); } catch (_) {} return; }
    if (loc) {
      try { window.location.href = nearAppUrl(loc); } catch (_) {}
      if (!nearIsAndroid()) setTimeout(function () { if (!document.hidden) { try { window.location.href = nearWebUrl(loc); } catch (_) {} } }, 1400);
      return;
    }
    try { window.location.href = nearWebUrl(null); } catch (_) {}
  }
  function nearClick(e) {
    if (e && e.preventDefault) e.preventDefault();
    if (NEAR.busy) return;
    if (NEAR.loc) { nearOpen(NEAR.loc); return; }
    NEAR.busy = true;
    try { toast('내 위치로 가까운 판매점 지도를 여는 중…', 1400); } catch (_) {}
    nearGeoGet().then(function (loc) {
      NEAR.busy = false;
      nearSyncHref();
      if (loc) nearOpen(loc);
      else { try { toast('위치 권한을 허용하면 내 주변 지도로 열려요', 2400); } catch (_) {} nearOpen(null); }
    });
  }
  /* 모달을 열 때 — 이미 위치 권한이 허용돼 있으면 조용히 좌표를 받아 href 미리 세팅 */
  function nearOnOpen() {
    nearSyncHref();
    try {
      if (navigator.permissions && navigator.permissions.query) {
        navigator.permissions.query({ name: 'geolocation' }).then(function (st) {
          if (st && st.state === 'granted' && !NEAR.loc) nearGeoGet().then(nearSyncHref);
        }).catch(function () {});
      }
    } catch (_) {}
  }
  var NAVER_NEARBY_URL = naverNearbyUrl();

  function ballHTML(n, extraCls) {
    return '<span class="mll-ball ' + colorKeyOf(n) + (extraCls ? ' ' + extraCls : '') + '"><i>' + pad2(n) + '</i></span>';
  }
  function gameBallsHTML(g, hits) {
    var hm = null;
    if (hits) { hm = {}; hits.forEach(function (n) { hm[n] = 1; }); }
    var h = '';
    for (var i = 0; i < g.numbers.length; i++) {
      var n = g.numbers[i];
      h += ballHTML(n, hm && hm[n] ? 'hit' : '');
    }
    if (g.bonus) h += '<span class="mll-plus" aria-hidden="true">+</span>' + ballHTML(g.bonus, 'bn' + (hm && hm[g.bonus] ? ' hit' : ''));
    return h;
  }

  function buildModal() {
    if (modalBuilt) return;
    modalBuilt = true;
    injectCSS();
    var back = document.createElement('div');
    back.className = 'mll-backdrop'; back.id = 'mllBack'; back.hidden = true;
    var wrap = document.createElement('div');
    wrap.className = 'mll-wrap'; wrap.id = 'mllWrap'; wrap.hidden = true;
    var m = document.createElement('section');
    m.className = 'mll'; m.id = 'mllModal'; m.hidden = true;
    m.setAttribute('role', 'dialog'); m.setAttribute('aria-modal', 'true'); m.setAttribute('aria-labelledby', 'mllTitle');
    m.setAttribute('tabindex', '-1');
    m.innerHTML = ''
      + '<div class="mll-grab" aria-hidden="true"><span></span></div>'
      + '<header class="mll-hd">'
      +   '<span class="mll-hd-ic" aria-hidden="true">🎱</span>'
      +   '<div class="mll-hd-t"><h2 id="mllTitle">로또 번호 뽑기</h2><p>행운의 6+1 · 손맛 나는 추첨기</p></div>'
      +   '<button type="button" class="mll-icbtn" id="mllSnd" aria-label="효과음 끄기" title="효과음">🔊</button>'
      +   '<button type="button" class="mll-icbtn" id="mllClose" aria-label="닫기" title="닫기">✕</button>'
      + '</header>'
      + '<nav class="mll-tabs" role="tablist" aria-label="로또 메뉴">'
      +   '<button type="button" class="mll-tab on" role="tab" data-mll-tab="draw" aria-selected="true">🎱 추첨기</button>'
      +   '<button type="button" class="mll-tab" role="tab" data-mll-tab="look" aria-selected="false">📜 지난 번호</button>'
      +   '<span class="mll-tabs-note" id="mllTabsNote">6/45 · 재미용</span>'
      + '</nav>'
      + '<div class="mll-body" id="mllBody">'
      +   '<button type="button" class="mll-hitbar" id="mllHitBar" hidden></button>'
      +   '<a class="mll-livebar" id="mllLiveBar" href="' + LOTTO_LIVE_URL + '" target="_blank" rel="noopener noreferrer" aria-label="MBC 유튜브에서 로또 추첨 생방송 보기">'
      +     '<span class="mll-livebar-ic" aria-hidden="true">📺</span>'
      +     '<span class="mll-livebar-tx"><span class="mll-livebar-top"><b id="mllLiveT">추첨 생방송 보기</b><span class="mll-livebar-badge" id="mllLiveBadge" hidden>🔴 LIVE · 토 20:35</span></span><small id="mllLiveSub">매주 토 20:35 KST · MBC 유튜브 ↗</small></span>'
      +   '</a>'
      +   '<div class="mll-view" id="mllViewDraw">'
      +     '<div class="mll-opts">'
      +       '<div class="mll-seg" role="group" aria-label="게임 수">'
      +         '<button type="button" data-mll-count="1">1게임</button>'
      +         '<button type="button" data-mll-count="5">5게임 <i>(1장)</i></button>'
      +         '<button type="button" data-mll-count="10">10게임</button>'
      +       '</div>'
      +       '<div class="mll-orow">'
      +         '<button type="button" class="mll-otog" id="mllBonus" aria-pressed="false">🎁 보너스 공 포함</button>'
      +         '<button type="button" class="mll-otog" id="mllNumBtn">🎯 고정수·제외수</button>'
      +       '</div>'
      +     '</div>'
      +     '<div class="mll-stage" id="mllStage">'
      +       '<canvas id="mllCanvas" width="360" height="500" aria-label="로또 추첨기 유리 돔 — 탭하면 랜덤 섞기 이펙트"></canvas>'
      +       '<div class="mll-luna" id="mllLuna" data-host="luna">'
      +         '<div class="mll-host" id="mllHost" role="group" aria-label="진행자 선택">'
      +           '<button type="button" data-mll-host="luna" class="on" aria-pressed="true">루나</button>'
      +           '<button type="button" data-mll-host="leo" aria-pressed="false">레오</button>'
      +         '</div>'
      +         '<div class="mll-luna-bub" id="mllLunaBub"><b id="mllLunaTxt">오늘 1등 기운 가득! 🍀</b></div>'
      +       '</div>'
      +       '<video id="mllLunaVid" class="mll-hostvid" muted loop playsinline preload="auto" aria-hidden="true" tabindex="-1"></video>'
      +       '<div class="mll-badge" id="mllBadge" aria-live="polite"><b id="mllBadgeT"></b><em id="mllBadgeS"></em></div>'
      +       '<div class="mll-slam" id="mllSlam" aria-live="polite"><em class="mll-slam-chip" id="mllSlamChip"></em><b class="mll-slam-t" id="mllSlamT"></b><small class="mll-slam-s" id="mllSlamS"></small><span class="mll-slam-sparks" id="mllSlamSparks" aria-hidden="true"></span></div>'
      +     '</div>'
      +     '<div class="mll-aura" id="mllAura" hidden></div>'
      +     '<div class="mll-res" id="mllRes" hidden>'
      +       '<div class="mll-res-hd"><b id="mllResTitle">이번 회차 결과</b><span id="mllResSub"></span><button type="button" class="mll-res-clr" id="mllResClear" aria-label="이번 회차 결과 초기화">↺ 초기화</button></div>'
      +       '<ul class="mll-games" id="mllGames"></ul>'
      +       '<div class="mll-res-acts">'
      +         '<button type="button" class="mll-btn ghost" id="mllSaveAll">⭐ 전체 보관</button>'
      +         '<button type="button" class="mll-btn ghost" id="mllCopy">📋 번호 복사</button>'
      +         '<button type="button" class="mll-btn ghost" id="mllShareOpen">🖼 공유 카드</button>'
      +         '<button type="button" class="mll-btn ghost" id="mllRedraw">🔄 다시 뽑기</button>'
      +       '</div>'
      +     '</div>'
      +     '<div class="mll-hist" id="mllHist">'
      +       '<button type="button" class="mll-hist-t" id="mllHistToggle" aria-expanded="false">🕘 최근 기록 <i id="mllHistCnt">0</i> <span id="mllHistArrow">▾</span></button>'
      +       '<ul class="mll-hist-list" id="mllHistList" hidden></ul>'
      +     '</div>'
      +     '<div class="mll-hist" id="mllSaved">'
      +       '<button type="button" class="mll-hist-t" id="mllSavedToggle" aria-expanded="false">⭐ 번호 보관함 <i id="mllSavedCnt">0</i> <span id="mllSavedArrow">▾</span></button>'
      +       '<ul class="mll-sv-list" id="mllSavedList" hidden></ul>'
      +     '</div>'
      +   '</div>'
      +   '<div class="mll-view" id="mllViewLook" hidden>'
      +     '<div class="mll-look-top">'
      +       '<label class="mll-look-lb" for="mllLookRound">회차</label>'
      +       '<input class="mll-look-in" id="mllLookRound" type="text" inputmode="numeric" autocomplete="off" placeholder="예: 1146" maxlength="5" aria-label="조회할 회차 번호">'
      +       '<button type="button" class="mll-look-go" id="mllLookGo">조회</button>'
      +     '</div>'
      +     '<div class="mll-look-btns">'
      +       '<button type="button" id="mllLookLatest">🔄 최신 회차 불러오기</button>'
      +       '<button type="button" class="qr" id="mllLookQr">📷 QR 당첨 확인</button>'
      +     '</div>'
      +     '<div class="mll-look-body" id="mllLookBody"></div>'
      +   '</div>'
      + '</div>'
      + '<footer class="mll-foot" id="mllFoot">'
      +   '<div class="mll-main">'
      +     '<div class="mll-main-row">'
      +       '<button type="button" class="mll-btn mix" id="mllMix">🎲 섞기</button>'
      +       '<button type="button" class="mll-btn aura" id="mllAuraBtn">✨ 기운 받기</button>'
      +     '</div>'
      +     '<button type="button" class="mll-btn primary" id="mllDraw">🎱 번호 추첨하기</button>'
      +     '<div class="mll-buy-row">'
      +       '<a class="mll-buy" id="mllBuy" href="https://www.dhlottery.co.kr/" target="_blank" rel="noopener noreferrer" aria-label="공식 동행복권에서 로또 구매 안내 보기"><span class="mll-buy-t">🎟️ 로또 사러 가기</span><small>동행복권 ↗</small></a>'
      +       '<a class="mll-buy" id="mllBuyNear" href="' + NAVER_NEARBY_URL + '" target="_blank" rel="noopener noreferrer" aria-label="네이버 지도에서 가까운 로또 판매점 찾기"><span class="mll-buy-t">📍 가까운 판매점</span><small>네이버 지도 ↗</small></a>'
      +     '</div>'
      +   '</div>'
      + '</footer>'
      + '<div class="mll-nsheet" id="mllNumSheet" hidden>'
      +   '<div class="mll-nsheet-hd"><b>🎯 고정수 · 제외수</b><button type="button" class="mll-icbtn" id="mllNumClose" aria-label="닫기">✕</button></div>'
      +   '<div class="mll-ntabs" role="tablist">'
      +     '<button type="button" class="mll-ntab on" data-mll-ntab="fixed">고정수 <i id="mllFixedCnt">0</i>/3</button>'
      +     '<button type="button" class="mll-ntab" data-mll-ntab="exclude">제외수 <i id="mllExclCnt">0</i>/10</button>'
      +   '</div>'
      +   '<p class="mll-nhint" id="mllNumHint">항상 포함할 번호를 최대 3개까지 고르세요. 고정수는 매 게임 무조건 들어가요.</p>'
      +   '<div class="mll-ngrid" id="mllNGrid"></div>'
      +   '<div class="mll-nsheet-ft">'
      +     '<button type="button" class="mll-btn ghost" id="mllNumReset">초기화</button>'
      +     '<button type="button" class="mll-btn primary" id="mllNumApply">적용</button>'
      +   '</div>'
      + '</div>'
      + '<div class="mll-share" id="mllShare" hidden>'
      +   '<div class="mll-share-hd"><b>공유 카드가 완성됐어요</b><button type="button" class="mll-icbtn" id="mllShareClose" aria-label="닫기">✕</button></div>'
      +   '<div class="mll-share-prev" id="mllSharePrev"><div class="mll-share-spin" aria-hidden="true"></div></div>'
      +   '<p class="mll-share-meta" id="mllShareMeta"></p>'
      +   '<div class="mll-share-acts">'
      +     '<button type="button" class="mll-btn primary" id="mllShareGo">📤 공유하기</button>'
      +     '<div class="mll-share-row">'
      +       '<button type="button" class="mll-btn ghost" id="mllShareCopy">📋 이미지 복사</button>'
      +       '<button type="button" class="mll-btn ghost" id="mllShareSave">⬇ 이미지 저장</button>'
      +     '</div>'
      +   '</div>'
      +   '<p class="mll-share-hint">저장이 안 되면 미리보기 이미지를 길게 눌러 사진첩에 저장하세요.</p>'
      + '</div>'
      + '<div class="mll-notice" id="mllNotice" hidden>'
      +   '<div class="mll-notice-hd"><b>🏆 1~3등 일치 공지</b><button type="button" class="mll-icbtn" id="mllNoticeClose" aria-label="닫기">✕</button></div>'
      +   '<div class="mll-notice-body" id="mllNoticeBody"></div>'
      + '</div>'
      + '<div class="mll-toast" id="mllToast" role="status" aria-live="polite"></div>';
    wrap.appendChild(m);
    document.body.appendChild(back);
    document.body.appendChild(wrap);

    els = {
      back: back, wrap: wrap, modal: m,
      snd: $('#mllSnd', m), closeBtn: $('#mllClose', m),
      tabs: Array.prototype.slice.call(m.querySelectorAll('[data-mll-tab]')),
      tabsNote: $('#mllTabsNote', m),
      body: $('#mllBody', m), foot: $('#mllFoot', m), hitBar: $('#mllHitBar', m),
      viewDraw: $('#mllViewDraw', m), viewLook: $('#mllViewLook', m),
      countBtns: Array.prototype.slice.call(m.querySelectorAll('[data-mll-count]')),
      bonus: $('#mllBonus', m), numBtn: $('#mllNumBtn', m),
      stage: $('#mllStage', m), canvas: $('#mllCanvas', m), aura: $('#mllAura', m),
      luna: $('#mllLuna', m), lunaVid: $('#mllLunaVid', m), lunaBub: $('#mllLunaBub', m), lunaTxt: $('#mllLunaTxt', m),
      hostBtns: Array.prototype.slice.call(m.querySelectorAll('[data-mll-host]')),
      badge: $('#mllBadge', m), badgeT: $('#mllBadgeT', m), badgeS: $('#mllBadgeS', m),
      slam: $('#mllSlam', m), slamChip: $('#mllSlamChip', m), slamT: $('#mllSlamT', m), slamS: $('#mllSlamS', m), slamSparks: $('#mllSlamSparks', m),
      res: $('#mllRes', m), resTitle: $('#mllResTitle', m), resSub: $('#mllResSub', m), games: $('#mllGames', m), resClear: $('#mllResClear', m),
      copy: $('#mllCopy', m), shareOpen: $('#mllShareOpen', m), redraw: $('#mllRedraw', m),
      hist: $('#mllHist', m), histToggle: $('#mllHistToggle', m), histCnt: $('#mllHistCnt', m),
      histArrow: $('#mllHistArrow', m), histList: $('#mllHistList', m),
      saveAll: $('#mllSaveAll', m), savedToggle: $('#mllSavedToggle', m), savedCnt: $('#mllSavedCnt', m),
      savedArrow: $('#mllSavedArrow', m), savedList: $('#mllSavedList', m),
      mix: $('#mllMix', m), auraBtn: $('#mllAuraBtn', m), draw: $('#mllDraw', m),
      lookRound: $('#mllLookRound', m), lookGo: $('#mllLookGo', m), lookLatest: $('#mllLookLatest', m), lookQr: $('#mllLookQr', m), lookBody: $('#mllLookBody', m),
      numSheet: $('#mllNumSheet', m), numClose: $('#mllNumClose', m),
      ntabBtns: Array.prototype.slice.call(m.querySelectorAll('[data-mll-ntab]')),
      fixedCnt: $('#mllFixedCnt', m), exclCnt: $('#mllExclCnt', m), numHint: $('#mllNumHint', m),
      nGrid: $('#mllNGrid', m), numReset: $('#mllNumReset', m), numApply: $('#mllNumApply', m),
      share: $('#mllShare', m), shareClose: $('#mllShareClose', m), sharePrev: $('#mllSharePrev', m),
      shareMeta: $('#mllShareMeta', m), shareGo: $('#mllShareGo', m), shareCopy: $('#mllShareCopy', m), shareSave: $('#mllShareSave', m),
      liveBar: $('#mllLiveBar', m), liveT: $('#mllLiveT', m), liveSub: $('#mllLiveSub', m), liveBadge: $('#mllLiveBadge', m),
      notice: $('#mllNotice', m), noticeBody: $('#mllNoticeBody', m), noticeClose: $('#mllNoticeClose', m),
      toast: $('#mllToast', m), buyNear: $('#mllBuyNear', m)
    };
    bindAll();
  }

  var toastTimer = 0;
  function toast(msg, ms) {
    if (!els.toast) return;
    els.toast.textContent = msg;
    els.toast.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { els.toast.classList.remove('on'); }, ms || 1900);
  }

  /* ────────────────────────────────────────────────────────────────
     6) 모달 열기/닫기 · 탭 · 옵션 UI
     ──────────────────────────────────────────────────────────────── */
  function openModal() {
    buildModal();
    injectCSS();
    try { nearOnOpen(); } catch (_) {}
    state = loadState();
    if (ui.open) { syncAllUI(); return; }
    ui.open = true; ui.closing = false; ui.busy = false; ui.skip = false;
    ui.tab = 'draw';
    ui.lastFocus = document.activeElement;
    try { document.documentElement.classList.add('mll-open'); } catch (_) {}
    els.modal.hidden = false; els.back.hidden = false; els.wrap.hidden = false;
    void els.wrap.offsetWidth;
    requestAnimationFrame(function () {
      els.back.classList.add('on');
      els.modal.classList.add('on');
    });
    syncAllUI();
    if (state.recent.length && !ui.sets && !ui.resCleared) showRecentResult(0, true);
    try { flushPendingLotto(); } catch (_) {}
    try { loadHitStats(); } catch (_) {}
    try { paintLiveBar(); } catch (_) {}
    layoutCanvas();
    startLoop();
    initFrameImg();
    hostNow = getHost();
    syncHostUI();
    applyHostVideo(hostNow, true);
    lunaIdleIx = rndInt(hostDef(hostNow).idle.length);
    lunaShow(hostDef(hostNow).idle[lunaIdleIx]); lunaAt = Date.now();
    clearTimeout(lunaTimer);
    lunaTimer = setTimeout(function () { lunaIdle(true); }, 4600);
    setTimeout(function () { try { els.modal.focus({ preventScroll: true }); } catch (_) {} }, 80);
  }

  function closeModal() {
    if (!ui.open) return;
    ui.closing = true;
    if (ui.busy) ui.skip = true;
    if (ui.noticeOpen) closeNotice();
    if (ui.shareOpen) closeShare(true);
    if (ui.nsheet) closeNumSheet(true);
    ui.open = false;
    stopLoop();
    clearTimeout(lunaTimer);
    try { if (els.lunaVid && els.lunaVid.pause) els.lunaVid.pause(); } catch (_) {}
    els.modal.classList.remove('on');
    els.back.classList.remove('on');
    try { document.documentElement.classList.remove('mll-open'); } catch (_) {}
    setTimeout(function () {
      if (ui.open) return;
      els.wrap.hidden = true; els.modal.hidden = true; els.back.hidden = true;
      var lf = ui.lastFocus; ui.lastFocus = null;
      try { if (lf && lf.focus) lf.focus({ preventScroll: true }); } catch (_) {}
    }, 320);
    ui.closing = false;
  }

  function switchTab(tab) {
    if (tab !== 'draw' && tab !== 'look') tab = 'draw';
    if (ui.busy) { toast('추첨 중에는 탭을 바꿀 수 없어요'); return; }
    ui.tab = tab;
    els.tabs.forEach(function (b) {
      var on = b.getAttribute('data-mll-tab') === tab;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    els.viewDraw.hidden = tab !== 'draw';
    els.viewLook.hidden = tab !== 'look';
    els.foot.hidden = tab !== 'draw';
    if (tab === 'look') {
      renderLookView();
      /* v4.12.31 · 탭을 처음 열면 최신 회차를 바로 불러온다(실패하면 조용히 안내만) */
      if (!ui.look.data && !ui.look.loading && !ui.look.tried) { ui.look.tried = 1; try { fetchLatest(); } catch (_) {} try { if (!ui.look.stats && !ui.look.statsLoading && !ui.look.statsErr) fetchStats(); } catch (_) {} }
      try { loadHitStats(); } catch (_) {}
    }
    try { els.body.scrollTop = 0; } catch (_) {}
  }

  function setSoundUI() {
    if (!els.snd) return;
    els.snd.textContent = state.sound ? '🔊' : '🔇';
    els.snd.setAttribute('aria-label', state.sound ? '효과음 끄기' : '효과음 켜기');
  }

  function syncOptionsUI() {
    var o = state.opts;
    els.countBtns.forEach(function (b) {
      b.classList.toggle('on', Number(b.getAttribute('data-mll-count')) === o.count);
    });
    els.bonus.classList.toggle('on', !!o.bonus);
    els.bonus.setAttribute('aria-pressed', o.bonus ? 'true' : 'false');
    var nf = o.fixed.length, ne = o.exclude.length;
    els.numBtn.textContent = (nf || ne) ? ('🎯 고정 ' + nf + ' · 제외 ' + ne) : '🎯 고정수·제외수';
    els.numBtn.classList.toggle('on', !!(nf || ne));
  }

  function syncDrawBtn() {
    if (!els.draw) return;
    var busy = ui.busy;
    try {
      els.countBtns.forEach(function (b) { b.disabled = busy; });
      els.bonus.disabled = busy;
      els.numBtn.disabled = busy;
      if (els.auraBtn) els.auraBtn.disabled = busy;
      if (els.resClear) els.resClear.disabled = busy;
    } catch (_) {}
    if (busy) {
      var total = ui.count || (ui.sets ? ui.sets.length : 1);
      els.draw.disabled = true;
      els.draw.textContent = '⏳ 추첨 중… ' + Math.min(total, Math.max(1, ui.drawn)) + '/' + total + '게임';
      els.mix.classList.add('skip');
      els.mix.textContent = '⏩ 즉시 결과 보기 (스킵)';
    } else {
      els.draw.disabled = false;
      els.draw.textContent = '🎱 번호 추첨하기';
      els.mix.classList.remove('skip');
      els.mix.textContent = '🎲 섞기';
    }
  }

  function syncAllUI() {
    setSoundUI();
    syncOptionsUI();
    syncDrawBtn();
    renderHistory();
    try { savedRender(); } catch (_) {}
  }

  /* ── 결과 DOM ──────────────────────────────────────────────────── */
  function renderResultRows(sets, doneCount) {
    if (!els.games) return;
    var n = doneCount == null ? sets.length : doneCount;
    var html = '';
    for (var i = 0; i < n; i++) html += gameRowHTML(sets[i], i);
    els.games.innerHTML = html;
    els.res.hidden = !n;
  }
  function gameRowHTML(g, idx) {
    return '<li class="mll-game">'
      + '<span class="mll-game-lb">' + esc(g.label) + '</span>'
      + '<div class="mll-balls">' + gameBallsHTML(g) + '</div>'
      + '<button type="button" class="mll-star" data-mll-saveone="' + (idx == null ? 0 : idx) + '" aria-label="이 게임 번호 보관하기" title="⭐ 번호 보관하기">⭐ 보관</button>'
      + '</li>';
  }
  function showResult(sets, ts, animate) {
    ui.sets = sets; ui.ts = ts || Date.now(); ui.count = sets.length; ui.resCleared = false;
    els.res.hidden = false;
    els.resTitle.textContent = '이번 회차 결과';
    els.resSub.textContent = sets.length + '게임 · ' + kstShort(ui.ts) + (sets[0] && sets[0].bonus ? ' · 보너스 포함' : '');
    renderResultRows(sets);
    if (animate) { try { els.res.classList.remove('pop'); void els.res.offsetWidth; } catch (_) {} }
  }
  function showRecentResult(idx, silent) {
    var rec = state.recent[idx];
    if (!rec) return;
    showResult(rec.games, rec.ts);
    ui.sets = rec.games; ui.ts = rec.ts; ui.count = rec.games.length; ui.resCleared = false;
    if (!silent) { try { els.res.scrollIntoView({ block: 'nearest', behavior: reduceMotion() ? 'auto' : 'smooth' }); } catch (_) {} }
  }
  /* v4.12.83 · ↺ 초기화 — '이번 회차 결과'만 비운다(최근 기록 · 고정수/제외수 · 진행자 · 기운 배지 유지)
     · 추첨 중(ui.busy)에는 무시 · 트레이 공은 유리 돔 안으로 복귀(clearTray) · 다시 열어도 비운 상태 유지(같은 세션) */
  function clearCurrentResult() {
    if (ui.busy) return;
    if (!ui.sets && els.res.hidden) return;
    ui.sets = null; ui.ts = 0; ui.count = 0; ui.drawn = 0;
    ui.resCleared = true;
    els.res.hidden = true;
    els.games.innerHTML = '';
    if (els.resSub) els.resSub.textContent = '';
    try { els.res.classList.remove('pop'); } catch (_) {}
    clearTray();
    syncDrawBtn();
    sndTick();
    toast('↺ 이번 회차 결과를 비웠어요');
    lunaSay('이번 회차 결과를 비웠어요. 새로 뽑아 볼까요?', 2600);
  }

  /* ═══ v4.12.90 · ⭐ 번호 보관하기 + 추첨 발표 후 자동 당첨 판정 ═══
     · 저장: localStorage ml.lotto.saved.v1 (기기 안에만 · 서버 전송 0)
     · [{ id, savedAt, targetRound, games:[{label, numbers:[6], bonus}] }]
     · 추첨 발표 후 GET /lotto?round=N 당첨번호와 자동 대조 → 1~5등 배지 · 일치 공은 골드 테두리(.hit) */
  var SAVED_KEY = 'ml.lotto.saved.v1';
  var SAVED_CHK = {};
  var savedOpen = false, savedBusy = false;
  function savedList() { try { var a = JSON.parse(localStorage.getItem(SAVED_KEY) || '[]'); return Array.isArray(a) ? a : []; } catch (_) { return []; } }
  function savedWrite(list) { try { localStorage.setItem(SAVED_KEY, JSON.stringify(list.slice(0, 30))); } catch (_) {} }
  function savedLatestRound() { try { var h = hitCache(); if (h && h.latest && h.latest.round) return Number(h.latest.round) || 0; } catch (_) {} return 0; }
  function savedDefaultRound() {
    var lr = savedLatestRound();
    if (lr) return lr + 1;
    var base = Date.UTC(2026, 11, 26, 11, 35, 0);   /* 1256회 추첨 = 2026-12-26 20:35 KST */
    var d = Math.floor((Date.now() - base) / (7 * 86400000));
    return 1256 + Math.max(0, d) + 1;
  }
  function savedJudge(nums, chk) {
    if (!chk || !chk.numbers) return null;
    var hit = [], bonusHit = false;
    (nums || []).forEach(function (n) { if (chk.numbers.indexOf(n) >= 0) hit.push(n); else if (n === chk.bonus) bonusHit = true; });
    var c = hit.length, rank = 0;
    if (c === 6) rank = 1; else if (c === 5 && bonusHit) rank = 2; else if (c === 5) rank = 3; else if (c === 4) rank = 4; else if (c === 3) rank = 5;
    return { rank: rank, hits: hit, c: c, bonusHit: bonusHit };
  }
  function savedSummary(it, chk) {
    var best = 0, anyBonus = false;
    (it.games || []).forEach(function (g) { var j = savedJudge(g.numbers, chk); if (j) { if (j.rank && (!best || j.rank < best)) best = j.rank; if (j.bonusHit) anyBonus = true; } });
    return { best: best, bonusMatch: anyBonus };
  }
  function savedRender() {
    if (!els.savedList) return;
    var list = savedList();
    if (els.savedCnt) els.savedCnt.textContent = String(list.length);
    if (!savedOpen) { els.savedList.hidden = true; if (els.savedArrow) els.savedArrow.textContent = '▾'; els.savedToggle.setAttribute('aria-expanded', 'false'); return; }
    if (els.savedArrow) els.savedArrow.textContent = '▴';
    els.savedToggle.setAttribute('aria-expanded', 'true');
    els.savedList.hidden = false;
    if (!list.length) {
      els.savedList.innerHTML = '<li class="mll-hist-empty">아직 보관한 번호가 없어요.<br>결과에서 ⭐ 보관을 누르면 추첨 후 당첨 여부를 자동으로 맞춰드려요.</li>';
      return;
    }
    var lr = savedLatestRound(), html = '';
    list.forEach(function (it, idx) {
      var chk = it.targetRound ? SAVED_CHK[it.targetRound] : null;
      var badge = '';
      if (!chk) {
        var dd = (lr && it.targetRound) ? Math.max(0, it.targetRound - lr) : 0;
        badge = '<span class="mll-sv-wait">' + (it.targetRound ? ('제 ' + it.targetRound + '회 · ' + (dd > 0 ? 'D-' + dd : '추첨 대기')) : '추첨 대기') + '</span>';
      } else {
        var sm = savedSummary(it, chk);
        badge = sm.best ? ('<span class="mll-sv-win">🎉 ' + sm.best + '등 당첨</span>') : (sm.bonusMatch ? '<span class="mll-sv-near">보너스 번호 일치 · 낙첨</span>' : '<span class="mll-sv-lose">아쉽지만 낙첨</span>');
        if (chk.date) badge += '<span class="mll-sv-date">' + esc(String(chk.date).slice(0, 10)) + ' 발표</span>';
      }
      html += '<li class="mll-sv-item"><div class="mll-sv-hd"><span class="mll-sv-when">' + esc(kstShort(it.savedAt || Date.now())) + ' 보관</span>' + badge
        + '<button type="button" class="mll-sv-del" data-mll-svdel="' + idx + '" aria-label="보관 삭제">✕</button></div>';
      if (chk) html += '<div class="mll-sv-nums">' + chk.numbers.map(function (n) { return ballHTML(n, 'wn'); }).join('') + (chk.bonus ? '<span class="mll-plus">+</span>' + ballHTML(chk.bonus, 'bn wn') : '') + '</div>';
      (it.games || []).forEach(function (g, gi) {
        var j = chk ? savedJudge(g.numbers, chk) : null;
        var rk = j ? (j.rank ? '<span class="mll-sv-rank r' + j.rank + '">' + j.rank + '등</span>' : '<span class="mll-sv-rank none">낙첨</span>') : '';
        html += '<div class="mll-sv-game"><span class="mll-sv-lb">' + esc(g.label || ((gi + 1) + '게임')) + '</span><div class="mll-balls">' + gameBallsHTML(g, j ? j.hits : null) + '</div>' + rk + '</div>';
      });
      html += '</li>';
    });
    els.savedList.innerHTML = html;
  }
  async function savedCheckAll() {
    if (savedBusy) return;
    var list = savedList(); if (!list.length) return;
    var need = {}; list.forEach(function (it) { if (it.targetRound && !SAVED_CHK[it.targetRound]) need[it.targetRound] = 1; });
    var rounds = Object.keys(need); if (!rounds.length) return;
    savedBusy = true;
    try {
      var lr = savedLatestRound();
      for (var i = 0; i < rounds.length; i++) {
        var rr = Number(rounds[i]);
        if (lr && rr > lr) continue;                    /* 아직 추첨 전 회차 — 대기 */
        var res = await fetchJson(lottoApiBase() + '?round=' + rr, 6500);
        var norm = res.ok ? normalizeRound(res.data) : null;
        if (norm && norm.numbers) SAVED_CHK[rr] = { numbers: norm.numbers, bonus: norm.bonus, date: norm.date || '' };
      }
    } catch (_) {}
    savedBusy = false;
    savedRender();
  }
  function saveGamesToVault(sets, which) {
    if (!sets || !sets.length) return;
    var list = savedList();
    var round = savedDefaultRound();
    var games = sets.map(function (g) { return { label: g.label, numbers: g.numbers.slice(), bonus: g.bonus || null }; });
    if (which != null) games = games[which] ? [games[which]] : games;
    list.unshift({ id: 'sv' + Date.now() + Math.floor(Math.random() * 1000), savedAt: Date.now(), targetRound: round, games: games });
    savedWrite(list);
    savedOpen = true;
    savedRender();
    try { toast('⭐ ' + games.length + '게임을 보관했어요 · 제 ' + round + '회 추첨 후 자동으로 맞춰드려요'); } catch (_) {}
    try { savedCheckAll(); } catch (_) {}
  }

  /* ── 최근 기록 ─────────────────────────────────────────────────── */
  var histOpen = false;
  function renderHistory() {
    if (!els.histList) return;
    var list = state.recent || [];
    els.histCnt.textContent = String(list.length);
    if (!histOpen) { els.histList.hidden = true; els.histArrow.textContent = '▾'; els.histToggle.setAttribute('aria-expanded', 'false'); return; }
    els.histArrow.textContent = '▴';
    els.histToggle.setAttribute('aria-expanded', 'true');
    els.histList.hidden = false;
    if (!list.length) {
      els.histList.innerHTML = '<li class="mll-hist-empty">아직 뽑은 기록이 없어요.<br>🎱 번호 추첨하기를 누르면 여기에 차곡차곡 쌓여요.</li>';
      return;
    }
    var html = '';
    list.forEach(function (rec, i) {
      var first = rec.games[0];
      var numsTxt = first ? fmtNums(first.numbers) + (first.bonus ? ' + ' + pad2(first.bonus) : '') : '';
      html += '<li><button type="button" class="mll-hist-item" data-mll-hist="' + i + '">'
        + '<span class="mll-hi-d">' + esc(kstShort(rec.ts)) + '</span>'
        + '<span class="mll-hi-v">' + esc((first ? first.label + ' ' : '') + numsTxt) + '</span>'
        + '<span class="mll-hi-n">' + rec.games.length + '게임' + (rec.games.length > 1 ? ' 외' : '') + ' · 보기</span>'
        + '</button></li>';
    });
    els.histList.innerHTML = html;
  }

  /* ── 고정수 · 제외수 미니 시트 ─────────────────────────────────── */
  function openNumSheet() {
    if (ui.busy) { toast('추첨 중에는 바꿀 수 없어요'); return; }
    ui.nsheet = true;
    ui.ntab = 'fixed';
    ui.draftFixed = state.opts.fixed.slice();
    ui.draftExclude = state.opts.exclude.slice();
    els.numSheet.hidden = false;
    renderNumSheet();
  }
  function closeNumSheet(silent) {
    ui.nsheet = false;
    els.numSheet.hidden = true;
    if (!silent) { try { els.numBtn.focus({ preventScroll: true }); } catch (_) {} }
  }
  function renderNumSheet() {
    clearTimeout(numSheetTimer);
    var isFix = ui.ntab === 'fixed';
    els.ntabBtns.forEach(function (b) {
      var t = b.getAttribute('data-mll-ntab');
      b.classList.toggle('on', t === ui.ntab);
      b.classList.toggle('exc', t === 'exclude' && t === ui.ntab);
    });
    els.fixedCnt.textContent = String(ui.draftFixed.length);
    els.exclCnt.textContent = String(ui.draftExclude.length);
    els.numHint.textContent = isFix
      ? '항상 포함할 번호를 최대 3개까지 고르세요. 고정수는 매 게임 무조건 들어가요.'
      : '뺄 번호를 최대 10개까지 고르세요. 제외수는 어떤 게임에도 나오지 않아요.';
    var fset = {}, eset = {};
    ui.draftFixed.forEach(function (n) { fset[n] = 1; });
    ui.draftExclude.forEach(function (n) { eset[n] = 1; });
    var html = '';
    for (var n = 1; n <= 45; n++) {
      var ck = colorKeyOf(n), col = COLORS[ck];
      var cls = fset[n] ? ' on-fx' : (eset[n] ? ' on-ex' : '');
      html += '<button type="button" class="' + cls + '" data-mll-n="' + n + '" style="--l:' + col.l + ';--c:' + col.c + ';--d:' + col.d + '" aria-pressed="' + (cls ? 'true' : 'false') + '">' + n + '</button>';
    }
    els.nGrid.innerHTML = html;
  }
  function toggleNumPick(n) {
    var i;
    if (ui.ntab === 'fixed') {
      i = ui.draftFixed.indexOf(n);
      if (i >= 0) ui.draftFixed.splice(i, 1);
      else if (ui.draftFixed.length >= FIXED_MAX) { toast('고정수는 최대 ' + FIXED_MAX + '개까지 고를 수 있어요'); return; }
      else {
        var ei = ui.draftExclude.indexOf(n);
        if (ei >= 0) ui.draftExclude.splice(ei, 1);
        ui.draftFixed.push(n); ui.draftFixed.sort(function (a, b) { return a - b; });
      }
    } else {
      i = ui.draftExclude.indexOf(n);
      if (i >= 0) ui.draftExclude.splice(i, 1);
      else if (ui.draftExclude.length >= EXCLUDE_MAX) { toast('제외수는 최대 ' + EXCLUDE_MAX + '개까지 고를 수 있어요'); return; }
      else {
        var fi = ui.draftFixed.indexOf(n);
        if (fi >= 0) { toast('고정수는 제외할 수 없어요 · 먼저 고정수에서 빼주세요'); return; }
        ui.draftExclude.push(n); ui.draftExclude.sort(function (a, b) { return a - b; });
      }
    }
    renderNumSheet();
  }
  function applyNumSheet() {
    state.opts.fixed = ui.draftFixed.slice();
    state.opts.exclude = ui.draftExclude.slice();
    saveState();
    closeNumSheet(true);
    syncOptionsUI();
    toast((state.opts.fixed.length || state.opts.exclude.length)
      ? '🎯 고정 ' + state.opts.fixed.length + '개 · 제외 ' + state.opts.exclude.length + '개 적용!'
      : '🎯 고정수·제외수 해제');
  }
  /* ────────────────────────────────────────────────────────────────
     7) 효과음 (Web Audio API 0파일 합성)
     ──────────────────────────────────────────────────────────────── */
  var AC = null, MASTER = null, NOISE = null;
  function audioCtx() {
    if (AC) return AC;
    var C = window.AudioContext || window.webkitAudioContext;
    if (!C) return null;
    try {
      AC = new C();
      MASTER = AC.createGain();
      MASTER.gain.value = 0.9;
      MASTER.connect(AC.destination);
    } catch (_) { AC = null; MASTER = null; }
    return AC;
  }
  function ensureAudio() {
    var ac = audioCtx();
    if (ac && ac.state === 'suspended') { try { ac.resume(); } catch (_) {} }
    return ac;
  }
  function noiseBuf(ac) {
    if (NOISE) return NOISE;
    try {
      var len = Math.floor(ac.sampleRate * 1.2);
      NOISE = ac.createBuffer(1, len, ac.sampleRate);
      var d = NOISE.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    } catch (_) { NOISE = null; }
    return NOISE;
  }
  function tone(type, f0, f1, delay, dur, vol) {
    var ac = ensureAudio(); if (!ac) return;
    try {
      var t0 = ac.currentTime + (delay || 0);
      var o = ac.createOscillator(), gn = ac.createGain();
      o.type = type || 'sine';
      o.frequency.setValueAtTime(Math.max(20, f0), t0);
      if (f1 && f1 !== f0) o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t0 + dur);
      gn.gain.setValueAtTime(0.0001, t0);
      gn.gain.exponentialRampToValueAtTime(Math.max(0.0002, vol || 0.05), t0 + 0.012);
      gn.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(gn); gn.connect(MASTER || ac.destination);
      o.start(t0); o.stop(t0 + dur + 0.04);
    } catch (_) {}
  }
  function noise(delay, dur, vol, ftype, f0, f1, q) {
    var ac = ensureAudio(); if (!ac) return;
    var buf = noiseBuf(ac); if (!buf) return;
    try {
      var t0 = ac.currentTime + (delay || 0);
      var src = ac.createBufferSource(); src.buffer = buf; src.loop = true;
      var flt = ac.createBiquadFilter(); flt.type = ftype || 'lowpass';
      flt.frequency.setValueAtTime(Math.max(30, f0 || 800), t0);
      if (f1 && f1 !== f0) flt.frequency.exponentialRampToValueAtTime(Math.max(30, f1), t0 + dur);
      flt.Q.value = q || 0.9;
      var gn = ac.createGain();
      gn.gain.setValueAtTime(0.0001, t0);
      gn.gain.exponentialRampToValueAtTime(Math.max(0.0002, vol || 0.05), t0 + 0.015);
      gn.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      src.connect(flt); flt.connect(gn); gn.connect(MASTER || ac.destination);
      src.start(t0); src.stop(t0 + dur + 0.05);
    } catch (_) {}
  }
  function sndTick() { if (!state.sound) return; tone('triangle', 700, 880, 0, 0.06, 0.035); }
  function sndPop(n) {
    if (!state.sound) return;
    var base = 460 + ((n || 1) % 10) * 26;
    tone('triangle', base, base * 1.7, 0, 0.08, 0.05);
    noise(0, 0.045, 0.03, 'highpass', 2600, 2600, 0.7);
  }
  function sndFanfare() {
    if (!state.sound) return;
    var seq = [523.25, 659.25, 783.99, 1046.5, 1318.5];
    for (var i = 0; i < seq.length; i++) {
      tone('triangle', seq[i], seq[i], i * 0.085, 0.22, 0.065);
      tone('sine', seq[i] * 2, seq[i] * 2, i * 0.085 + 0.01, 0.16, 0.02);
    }
    tone('sine', 1568, 1568, 0.44, 0.5, 0.045);
    noise(0.42, 0.5, 0.025, 'highpass', 5200, 7000, 0.8);
  }
  function sndWind(str) {
    if (!state.sound) return;
    noise(0, 1.15, 0.075 * Math.min(1.5, str || 1), 'bandpass', 320, 1250, 1.6);
    noise(0.25, 1.0, 0.05 * Math.min(1.5, str || 1), 'bandpass', 900, 420, 2.2);
    tone('sine', 86, 120, 0, 1.1, 0.03);
  }
  function sndHammer() {
    if (!state.sound) return;
    noise(0.14, 0.09, 0.11, 'lowpass', 900, 320, 0.8);
    tone('sine', 200, 44, 0.14, 0.24, 0.14);
    tone('triangle', 420, 120, 0.14, 0.07, 0.06);
  }
  function sndKick() {
    if (!state.sound) return;
    noise(0, 0.14, 0.06, 'bandpass', 320, 1500, 1.2);
    tone('sine', 170, 36, 0.1, 0.34, 0.16);
    noise(0.1, 0.1, 0.09, 'lowpass', 1200, 380, 0.8);
  }
  function sndPunch() {
    if (!state.sound) return;
    tone('sine', 215, 58, 0.06, 0.15, 0.12); noise(0.06, 0.06, 0.08, 'lowpass', 1100, 500, 0.8);
    tone('sine', 245, 48, 0.28, 0.24, 0.15); noise(0.28, 0.09, 0.1, 'lowpass', 1400, 400, 0.8);
  }
  function sndNuke() {
    if (!state.sound) return;
    noise(0, 1.5, 0.15, 'lowpass', 260, 46, 0.9);
    tone('sine', 72, 26, 0.1, 1.5, 0.2);
    tone('sine', 44, 30, 0.12, 1.1, 0.16);
    noise(0.12, 0.14, 0.1, 'highpass', 1600, 3200, 0.8);
  }
  function sndLightning() {
    if (!state.sound) return;
    var ts = [0.02, 0.2, 0.38];
    for (var i = 0; i < ts.length; i++) {
      noise(ts[i], 0.07, 0.06, 'highpass', 2400, 4200, 0.7);
      tone('sawtooth', 2500, 170, ts[i], 0.09, 0.04);
    }
  }
  function sndBlackhole() {
    if (!state.sound) return;
    tone('sine', 52, 340, 0, 0.85, 0.06);
    tone('sawtooth', 108, 430, 0, 0.85, 0.018);
    noise(0.85, 0.45, 0.12, 'lowpass', 380, 70, 0.8);
    tone('sine', 130, 28, 0.85, 0.5, 0.17);
  }
  function sndQuake() {
    if (!state.sound) return;
    for (var i = 0; i < 6; i++) {
      noise(i * 0.1, 0.14, 0.075, 'lowpass', 170, 80, 0.9);
      tone('sine', 62, 42, i * 0.1, 0.14, 0.085);
    }
  }
  function sndZeroG() {
    if (!state.sound) return;
    tone('sine', 150, 780, 0, 0.55, 0.05);
    noise(0, 0.55, 0.045, 'bandpass', 480, 1500, 1.4);
    tone('sine', 190, 44, 1.0, 0.24, 0.13);
    noise(1.0, 0.12, 0.07, 'lowpass', 900, 300, 0.8);
    tone('sine', 1320, 1320, 0.3, 0.25, 0.018);
  }
  function sndTsunami() {
    if (!state.sound) return;
    noise(0, 1.15, 0.09, 'bandpass', 260, 880, 1.1);
    noise(0.5, 0.65, 0.07, 'lowpass', 800, 200, 0.9);
    tone('sine', 74, 52, 0, 0.7, 0.05);
  }
  function sndLaser() {
    if (!state.sound) return;
    var ts = [0.1, 0.27, 0.44];
    for (var i = 0; i < ts.length; i++) {
      tone('sawtooth', 2100, 230, ts[i], 0.14, 0.05);
      tone('square', 1400, 180, ts[i], 0.1, 0.02);
    }
  }
  function sndNyan() {
    if (!state.sound) return;
    for (var i = 0; i < 5; i++) {
      var t = 0.02 + i * 0.12;
      tone('triangle', 1050 + i * 70, 1650 + i * 70, t, 0.055, 0.05);
      tone('sine', 820 + i * 30, 1260, t + 0.05, 0.13, 0.04);
      tone('sine', 1260, 880, t + 0.13, 0.09, 0.032);
    }
  }
  function sndMozzie() {
    if (!state.sound) return;
    for (var i = 0; i < 7; i++) {
      tone('sawtooth', 2250 + (i % 2) * 420, 2650 - (i % 2) * 260, 0.05 + i * 0.085, 0.08, 0.012);
    }
  }
  function sndChick() {
    if (!state.sound) return;
    tone('sine', 1550, 2350, 0.36, 0.07, 0.055);
    tone('sine', 2150, 1420, 0.45, 0.1, 0.048);
    tone('triangle', 2400, 1900, 0.46, 0.06, 0.02);
  }
  function sndPray() {
    if (!state.sound) return;
    var hs = [523.25, 659.25, 783.99, 987.77, 1174.66, 1567.98];
    for (var i = 0; i < hs.length; i++) {
      tone('sine', hs[i], hs[i], i * 0.11, 0.9, 0.042);
      tone('triangle', hs[i] * 2, hs[i] * 2, i * 0.11 + 0.02, 0.55, 0.012);
    }
    noise(0.05, 1.1, 0.022, 'highpass', 4600, 7200, 0.8);
    tone('sine', 1318.5, 1318.5, 0.7, 0.8, 0.03);
  }
  function sndPiggy() {
    if (!state.sound) return;
    for (var i = 0; i < 7; i++) {
      var f = 1100 + ((i * 373) % 1300);
      tone('triangle', f, f * 1.02, 0.04 + i * 0.085, 0.16, 0.04);
      tone('sine', f * 2.01, f * 2.01, 0.04 + i * 0.085, 0.11, 0.015);
    }
    tone('sawtooth', 240, 170, 0.12, 0.13, 0.045);
    tone('sawtooth', 210, 150, 0.3, 0.13, 0.04);
  }
  /* ────────────────────────────────────────────────────────────────
     8) Canvas 2D 물리 추첨기 — 기하 · 공 45개 · 파티클 · 렌더러
     ──────────────────────────────────────────────────────────────── */
  /* ── B안 실사 프레임(assets/lotto-b-frame.webp · 700×972) 원본 좌표계 ──
     원본 864×1152 그림에서 잘라낸 영역 x 86..778, y 97..1058 (692×961) 기준.
     돔 중심·반경·출구 파이프 중심선·트레이 1열 슬롯 좌표를 이 그림에 그대로 매칭한다. */
  var BSRC = {
    x0: 86, y0: 97, w: 692, h: 961,
    cx: 432, cy: 345, R: 232, BR: 24, domeRX: 236, domeRY: 230,
    slots: [280, 326, 372, 418, 464, 510, 556], trayCy: 954,
    outX: 431, outY: 516,
    tube: [[431, 556], [431, 600], [431, 650], [431, 700], [431, 735], [433, 760], [440, 780], [460, 800],
           [480, 820], [503, 840], [523, 860], [547, 880], [570, 900], [588, 920], [600, 935], [604, 948]]
  };
  var GEO = { W: 360, H: 500, dpr: 1, cx: 180, cy: 162, R: 112, BR: 10.6, lastR: 0,
    domeX: 114, domeY: 111, domeTop: 44, baseTop: 0, baseBot: 0, trayTop: 0, trayBot: 0, trayCy: 470, slotR: 10.6,
    centers: [], bonusX: 0, trayX0: 0, trayX1: 0, S: 0.48, FX: 12, FY: 42, FW: 336, FH: 468, pc: false,
    outX: 180, outY: 244, outR: 83, tube: {}, tubePts: [], tubeLen: 1,
    hostCx: 60, hostFeet: 340, hostTH: 410, hostTW: 231 };
  var cv = null, ctx = null, running = false, loopRaf = 0, lastT = 0;
  var balls = [], byNum = {}, flights = [], parts = [];
  var fxList = [];
  var mod = { gmul: 1, wallRest: 0.6, ballRest: 0.86, wallSpark: 0, sparkColor: '245,196,81', dropColor: null, noSpark: false };
  var shakeMag = 0, tilt = 0, tiltVel = 0, flashA = 0, flashCol = '255,255,255';
  var heat = 0, combo = 0, lastActAt = 0, lastMixId = '', boilT = 0;
  /* v4.12.49 · 게이지(과열·기운) 차감 타이밍 — 추첨 중에는 깎지 않고, 모든 공이 나오고 결과가 공개된 직후 beginGaugeDrain() 으로 0.42초 부드럽게 감소 */
  var gaugeDrain = null;   /* { from, t, dur } */
  var gradCache = {};
  var GFX = {};                       /* 레이아웃 시점 정적 그라디언트 캐시 */
  var tSec = 0, fanAngle = 0, fanSpeed = 0.10;   /* 에어 블레이드 회전 · 점멸 시계 */

  /* 출구 파이프 중심선 — Catmull-Rom 스플라인을 펴서 길이 파라미터(tubePoint)로 쓴다 */
  function catmullPts(P, n) {
    var out = [];
    for (var i = 0; i < P.length - 1; i++) {
      var p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
      for (var j = 0; j < n; j++) {
        var t = j / n, t2 = t * t, t3 = t2 * t;
        out.push([
          0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
          0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
        ]);
      }
    }
    out.push(P[P.length - 1].slice());
    return out;
  }
  function buildTubePath() {
    var sp = catmullPts(BSRC.tube, 10), S = GEO.S, FX = GEO.FX, FY = GEO.FY;
    var pts = [], len = 0;
    for (var i = 0; i < sp.length; i++) {
      var px = FX + (sp[i][0] - BSRC.x0) * S, py = FY + (sp[i][1] - BSRC.y0) * S;
      if (i) len += Math.sqrt((px - pts[i - 1].x) * (px - pts[i - 1].x) + (py - pts[i - 1].y) * (py - pts[i - 1].y));
      pts.push({ x: px, y: py, l: len });
    }
    GEO.tubePts = pts; GEO.tubeLen = len || 1;
  }
  function tubePoint(u) {
    var pts = GEO.tubePts;
    if (!pts || !pts.length) return { x: GEO.cx, y: GEO.cy };
    var target = clamp(u, 0, 1) * GEO.tubeLen, lo = 0, hi = pts.length - 1;
    while (lo < hi - 1) { var mid = (lo + hi) >> 1; if (pts[mid].l < target) lo = mid; else hi = mid; }
    var a = pts[lo], b = pts[hi], seg = (b.l - a.l) || 1, f = clamp((target - a.l) / seg, 0, 1);
    return { x: a.x + (b.x - a.x) * f, y: a.y + (b.y - a.y) * f };
  }

  function layoutCanvas() {
    if (!els.canvas || !els.stage) return;
    var w = Math.round(els.stage.clientWidth || 360);
    if (w < 260) w = 260;
    var pc = w >= 420;
    var FX, FY = 0, FW, H;
    /* 한 공간 합성: 왼쪽에 크로마키 누끼 진행자(전신) · 오른쪽에 B안 실사 추첨기 — 별도 창/네모 박스 0% */
    FW = Math.round(Math.min(pc ? 360 : 336, w * (pc ? 0.70 : 0.695)));
    FX = w - FW;
    H = Math.round(FW * BSRC.h / BSRC.w);
    var S = FW / BSRC.w;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    var mx = function (x) { return FX + (x - BSRC.x0) * S; };
    var my = function (y) { return FY + (y - BSRC.y0) * S; };
    GEO.W = w; GEO.H = H; GEO.dpr = dpr; GEO.S = S; GEO.pc = pc;
    GEO.FX = FX; GEO.FY = FY; GEO.FW = FW; GEO.FH = H - FY;
    GEO.cx = mx(BSRC.cx); GEO.cy = my(BSRC.cy);
    GEO.R = BSRC.R * S;
    GEO.BR = Math.round(BSRC.BR * S * 10) / 10;
    GEO.slotR = GEO.BR;
    GEO.domeX = BSRC.domeRX * S; GEO.domeY = BSRC.domeRY * S;
    GEO.domeTop = FY + 2;
    GEO.trayCy = my(BSRC.trayCy);
    GEO.trayTop = GEO.trayCy - GEO.BR * 1.9; GEO.trayBot = GEO.trayCy + GEO.BR * 2.0;
    GEO.centers = [];
    for (var i = 0; i < 7; i++) GEO.centers.push(mx(BSRC.slots[i]));
    GEO.bonusX = GEO.centers[6];
    GEO.trayX0 = GEO.centers[0] - GEO.BR * 1.3; GEO.trayX1 = GEO.centers[6] + GEO.BR * 1.3;
    GEO.outX = mx(BSRC.outX); GEO.outY = my(BSRC.outY);
    GEO.outR = (BSRC.outY - BSRC.cy) * S;
    GEO.baseTop = GEO.trayTop; GEO.baseBot = GEO.trayBot;   /* (레거시 참조 대비) */
    /* 누끼 진행자 배치 — 288×512 텍스처(사람이 세로 65.8% 차지, 발끝 y=92.1%) */
    GEO.hostTH = Math.round(H * 1.18);
    GEO.hostTW = Math.round(GEO.hostTH * 288 / 512);
    GEO.hostFeet = H - Math.round(H * 0.02);
    GEO.hostCx = Math.round(FX * 0.55);
    buildTubePath();
    els.canvas.width = Math.round(w * dpr);
    els.canvas.height = Math.round(H * dpr);
    els.canvas.style.height = 'auto';
    cv = els.canvas;
    ctx = cv.getContext('2d');
    gradCache = {};
    buildGfx();
    try { els.stage.classList.toggle('pc', pc); } catch (_) {}
    hostCutInit();
    if (els.badge) {
      els.badge.style.left = Math.round(GEO.cx) + 'px';
      els.badge.style.top = '6px';
      els.badge.style.maxWidth = Math.round(Math.min(GEO.FW - 4, 2 * Math.min(GEO.cx, GEO.W - GEO.cx) - 4)) + 'px';
    }
    /* v4.12.35 · 멘트 슬램 위치 — 기계 몸통(돔 아랫부분 ~ 트레이 위) 정중앙, 폭은 기계 폭의 92% (공·트레이·진행자 가림 0%) */
    if (els.slam) {
      const domeBot = GEO.cy + GEO.R;
      const bodyMid = (domeBot + GEO.trayTop) / 2;
      els.slam.style.left = Math.round(GEO.cx) + 'px';
      els.slam.style.top = Math.round(bodyMid) + 'px';
      els.slam.style.width = Math.round(Math.max(140, Math.min(GEO.FW * 0.92, 2 * Math.min(GEO.cx, GEO.W - GEO.cx) - 8))) + 'px';
    }
    if (!balls.length || Math.abs(GEO.R - GEO.lastR) > 0.5) { initBalls(); GEO.lastR = GEO.R; }
    else { for (var bi = 0; bi < balls.length; bi++) balls[bi].r = GEO.BR; }
  }

  function placeRandom(b, vel) {
    var rr = Math.sqrt(rand()) * Math.max(8, GEO.R - b.r - 8);
    var a = rand() * TAU;
    b.x = GEO.cx + Math.cos(a) * rr;
    b.y = GEO.cy + Math.sin(a) * rr;
    b.vx = (rand() - 0.5) * (vel || 140);
    b.vy = (rand() - 0.5) * (vel || 140);
    b.state = 'chamber'; b.slot = -1; b.spin = rand() * TAU; b.landT = 9;
    b.trail.length = 0;
  }
  function initBalls() {
    balls = []; byNum = {};
    for (var n = 1; n <= 45; n++) {
      var b = { n: n, r: GEO.BR, color: colorOf(n), x: 0, y: 0, vx: 0, vy: 0, state: 'chamber', slot: -1, spin: 0, trail: [], landT: 9 };
      placeRandom(b);
      balls.push(b); byNum[n] = b;
    }
    flights.length = 0;
  }
  function clearTray(fast) {
    for (var i = 0; i < balls.length; i++) {
      var b = balls[i];
      if (b.state === 'tray') {
        placeRandom(b, 220);
        b.vy = -120 - rand() * 180;
      }
    }
  }

  function bez(a, b, c, d, t) {
    var u = 1 - t;
    return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c + t * t * t * d;
  }
  function pushTrail(b) {
    b.trail.push(b.x, b.y);
    if (b.trail.length > 16) b.trail.splice(0, b.trail.length - 16);
  }

  /* ── 파티클 ────────────────────────────────────────────────────── */
  function addPart(p) {
    if (parts.length >= 660) parts.splice(0, parts.length - 630);
    p.age = 0; parts.push(p); return p;
  }
  function spawnSparks(x, y, n, rgb, speed) {
    rgb = rgb || '245,196,81';
    for (var i = 0; i < n; i++) {
      var a = rand() * TAU, sp = (speed || 320) * (0.35 + rand() * 0.85);
      addPart({ kind: 'spark', x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 50, life: 0.26 + rand() * 0.28, size: 1.3 + rand() * 1.7, color: 'rgba(' + rgb + ',.95)', grav: 760, drag: 0.985 });
    }
  }
  function spawnConfetti(x, y, n) {
    var cols = ['#ffe7b0', '#f5c451', '#ff7272', '#69c8f2', '#b0d840', '#fff6dc'];
    for (var i = 0; i < n; i++) {
      var a = -Math.PI / 2 + (rand() - 0.5) * 2.4, sp = 140 + rand() * 340;
      addPart({ kind: 'confetti', x: x, y: y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: 0.65 + rand() * 0.55, size: 3 + rand() * 3.4, rot: rand() * TAU, vr: (rand() - 0.5) * 15, color: pick(cols), grav: 640, drag: 0.99 });
    }
  }
  function addRing(x, y, o) {
    o = o || {};
    addPart({ kind: 'ring', x: x, y: y, r0: o.r0 == null ? 5 : o.r0, r1: o.r1 == null ? 120 : o.r1, life: o.life || 0.42, size: o.width || 3, color: o.color || '255,231,176', drag: 1, grav: 0 });
  }
  function addText(text, x, y, o) {
    o = o || {};
    addPart({ kind: 'text', x: x, y: y, text: text, vx: o.vx || 0, vy: o.vy == null ? -48 : o.vy, life: o.life || 0.85, size: o.size || 22, color: o.color || '#ffe7b0', stroke: o.stroke || 'rgba(6,10,20,.8)', grav: o.grav || 0, drag: 0.985 });
  }
  function addPuff(x, y, o) {
    o = o || {};
    addPart({ kind: 'puff', x: x, y: y, vx: o.vx || 0, vy: o.vy || 0, life: o.life || 0.8, size: o.size || 14, grow: o.grow || 18, color: o.color || 'rgba(255,170,60,.55)', grav: o.grav || 0, drag: 0.97 });
  }
  function updateParts(dt) {
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i];
      p.age += dt;
      if (p.age >= p.life) { parts.splice(i, 1); continue; }
      var dr = Math.pow(p.drag == null ? 1 : p.drag, dt * 60);
      p.vx *= dr; p.vy *= dr;
      p.vy += (p.grav || 0) * dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.vr) p.rot += p.vr * dt;
      if (p.grow) p.size += p.grow * dt;
    }
  }
  function heartPath(g, s) {
    g.beginPath();
    g.moveTo(0, s * 0.35);
    g.bezierCurveTo(-s * 1.05, -s * 0.35, -s * 0.5, -s * 1.05, 0, -s * 0.42);
    g.bezierCurveTo(s * 0.5, -s * 1.05, s * 1.05, -s * 0.35, 0, s * 0.35);
    g.closePath();
  }
  function pawPath(g, s) {
    g.beginPath(); g.ellipse(0, s * 0.28, s * 0.62, s * 0.5, 0, 0, TAU); g.closePath();
    g.fill();
    var toes = [[-0.62, -0.26], [-0.22, -0.58], [0.22, -0.58], [0.62, -0.26]];
    for (var i = 0; i < toes.length; i++) {
      g.beginPath(); g.ellipse(toes[i][0] * s, toes[i][1] * s, s * 0.21, s * 0.26, toes[i][0] * 0.5, 0, TAU); g.fill();
    }
  }
  function drawParts(g) {
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i], u = p.age / p.life, a = u < 0.75 ? 1 : Math.max(0, (1 - u) / 0.25);
      g.save();
      if (p.kind === 'spark') {
        g.globalAlpha = a; g.strokeStyle = p.color; g.lineCap = 'round'; g.lineWidth = p.size;
        g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(p.x - p.vx * 0.024, p.y - p.vy * 0.024); g.stroke();
      } else if (p.kind === 'confetti') {
        g.globalAlpha = a; g.translate(p.x, p.y); g.rotate(p.rot);
        g.fillStyle = p.color; g.fillRect(-p.size / 2, -p.size * 0.3, p.size, p.size * 0.62);
      } else if (p.kind === 'ring') {
        var rr = p.r0 + (p.r1 - p.r0) * (1 - Math.pow(1 - u, 2.2));
        g.globalAlpha = (1 - u) * 0.95; g.strokeStyle = 'rgba(' + p.color + ',1)'; g.lineWidth = p.size * (1 - u * 0.6);
        g.beginPath(); g.arc(p.x, p.y, Math.max(0.5, rr), 0, TAU); g.stroke();
      } else if (p.kind === 'text') {
        var pop = u < 0.18 ? (0.55 + (u / 0.18) * 0.6) : 1.06 - (u - 0.18) * 0.08;
        g.globalAlpha = a; g.translate(p.x, p.y); g.scale(pop, pop);
        g.font = '900 ' + p.size + 'px ' + FONT; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.lineJoin = 'round'; g.lineWidth = Math.max(2, p.size * 0.16); g.strokeStyle = p.stroke; g.strokeText(p.text, 0, 0);
        g.fillStyle = p.color; g.fillText(p.text, 0, 0);
      } else if (p.kind === 'puff') {
        g.globalAlpha = Math.min(1, a * 1.15); g.fillStyle = p.color;
        g.beginPath(); g.arc(p.x, p.y, Math.max(1, p.size), 0, TAU); g.fill();
      } else if (p.kind === 'drop') {
        g.globalAlpha = a; g.fillStyle = p.color;
        g.beginPath(); g.arc(p.x, p.y, p.size, 0, TAU); g.fill();
      } else if (p.kind === 'heart') {
        g.globalAlpha = a; g.translate(p.x, p.y); g.rotate(p.rot || 0); g.scale(1, 1);
        g.fillStyle = p.color; heartPath(g, p.size); g.fill();
      } else if (p.kind === 'paw') {
        g.globalAlpha = a; g.translate(p.x, p.y); g.rotate(p.rot || 0);
        g.fillStyle = p.color; pawPath(g, p.size);
      } else if (p.kind === 'streak') {
        g.globalAlpha = a; g.strokeStyle = p.color; g.lineWidth = p.size || 2; g.lineCap = 'round';
        g.beginPath(); g.arc(p.x, p.y, p.r, p.a0 + (p.rot || 0), p.a0 + (p.rot || 0) + p.span); g.stroke();
      } else if (p.kind === 'line') {
        g.globalAlpha = a; g.strokeStyle = p.color; g.lineWidth = p.size || 2; g.lineCap = 'round';
        g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(p.x2 == null ? p.x - p.vx * 0.02 : p.x2, p.y2 == null ? p.y - p.vy * 0.02 : p.y2); g.stroke();
      }
      g.restore();
    }
    /* 반짝임 별 (twinkle) */
  }

  /* ── 물리 ──────────────────────────────────────────────────────── */
  function stepPhysics(h) {
    if (!balls.length) return;
    var cx = GEO.cx, cy = GEO.cy, lim = GEO.R - GEO.BR;
    var i, j, b, bj;
    for (i = 0; i < balls.length; i++) {
      b = balls[i];
      if (b.state !== 'chamber') continue;
      b.vy += 1350 * mod.gmul * h;
      var dr = mod.gmul <= 0.02 ? 0.9985 : 0.9995;
      b.vx *= dr; b.vy *= dr;
      var sp = Math.sqrt(b.vx * b.vx + b.vy * b.vy);
      if (sp > 2500) { var k = 2500 / sp; b.vx *= k; b.vy *= k; }
      b.x += b.vx * h; b.y += b.vy * h;
      b.spin += (b.vx * 0.0009) * h * 60;
      /* 벽 충돌 (원형 유리 돔) */
      var dx = b.x - cx, dy = b.y - cy, d2 = dx * dx + dy * dy;
      if (d2 > lim * lim) {
        var d = Math.sqrt(d2) || 1, nx = dx / d, ny = dy / d;
        b.x = cx + nx * lim; b.y = cy + ny * lim;
        var vn = b.vx * nx + b.vy * ny;
        if (vn > 0) {
          b.vx -= (1 + mod.wallRest) * vn * nx;
          b.vy -= (1 + mod.wallRest) * vn * ny;
          if (vn > 480 && !mod.noSpark && parts.length < 560 && (mod.wallSpark || fxList.length) && rand() < 0.55) {
            if (mod.dropColor) {
              for (var q = 0; q < 2; q++) addPart({ kind: 'drop', x: b.x + nx * b.r * 0.8, y: b.y + ny * b.r * 0.8, vx: nx * (60 + rand() * 220) + (rand() - 0.5) * 240, vy: ny * (60 + rand() * 160) - 120 - rand() * 160, life: 0.45 + rand() * 0.3, size: 1.6 + rand() * 2.2, color: pick(['rgba(150,220,255,.9)', 'rgba(220,245,255,.95)', 'rgba(90,180,250,.9)']), grav: 760, drag: 0.99 });
            } else {
              spawnSparks(b.x + nx * b.r * 0.8, b.y + ny * b.r * 0.8, 1 + (rand() < 0.4 ? 1 : 0), mod.sparkColor, Math.min(700, vn));
            }
          }
        }
      }
    }
    /* 공-공 충돌 */
    var minD = GEO.BR * 2;
    for (i = 0; i < balls.length; i++) {
      b = balls[i]; if (b.state !== 'chamber') continue;
      for (j = i + 1; j < balls.length; j++) {
        bj = balls[j]; if (bj.state !== 'chamber') continue;
        var ddx = bj.x - b.x, ddy = bj.y - b.y;
        if (Math.abs(ddx) > minD || Math.abs(ddy) > minD) continue;
        var dd2 = ddx * ddx + ddy * ddy;
        if (dd2 >= minD * minD || dd2 < 0.0001) continue;
        var dd = Math.sqrt(dd2), nx2 = ddx / dd, ny2 = ddy / dd, ov = (minD - dd) * 0.5;
        b.x -= nx2 * ov; b.y -= ny2 * ov; bj.x += nx2 * ov; bj.y += ny2 * ov;
        var rvx = bj.vx - b.vx, rvy = bj.vy - b.vy, rvn = rvx * nx2 + rvy * ny2;
        if (rvn < 0) {
          var imp = -(1 + mod.ballRest) * rvn * 0.5;
          b.vx -= imp * nx2; b.vy -= imp * ny2; bj.vx += imp * nx2; bj.vy += imp * ny2;
          if (-rvn > 650 && !mod.noSpark && parts.length < 560 && (mod.wallSpark || fxList.length) && rand() < 0.3) {
            spawnSparks((b.x + bj.x) * 0.5, (b.y + bj.y) * 0.5, 1, mod.sparkColor, 300);
          }
        }
      }
    }
  }

  function updateFlights(dt) {
    for (var i = flights.length - 1; i >= 0; i--) {
      var f = flights[i], b = f.ball;
      f.t += dt;
      if (f.phase === 'suck') {
        var u = Math.min(1, f.t / f.d1);
        var ea = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
        var ang = f.a0 + f.dAng * ea;
        var rad = f.r0 + (f.rt - f.r0) * ea;
        b.x = GEO.cx + Math.cos(ang) * rad;
        b.y = GEO.cy + Math.sin(ang) * rad;
        b.spin += 11 * dt;
        pushTrail(b);
        if (u >= 1) { f.phase = 'tube'; f.t = 0; }
      } else if (f.phase === 'tube') {
        var u2 = Math.min(1, f.t / f.d2), e2 = u2 * u2 * (3 - 2 * u2);
        var tp2 = tubePoint(e2);
        b.x = tp2.x; b.y = tp2.y;
        b.spin += 15 * dt;
        pushTrail(b);
        if (u2 >= 1) {
          /* 유리관 끝 노즐에서 나와 트레이 레일을 따라 제 슬롯까지 굴러간다 */
          f.phase = 'roll'; f.t = 0; f.d3 = f.slow ? 0.26 : 0.14;
          f.rx0 = b.x; f.ry0 = b.y;
          f.tx1 = GEO.centers[f.slotIdx]; f.ty1 = GEO.trayCy;
        }
      } else if (f.phase === 'roll') {
        var u3 = Math.min(1, f.t / f.d3), e3 = 1 - Math.pow(1 - u3, 2.2);
        var hop = Math.sin(Math.PI * Math.min(1, u3 * 1.12)) * GEO.BR * 0.5;
        b.x = f.rx0 + (f.tx1 - f.rx0) * e3;
        b.y = f.ry0 + (f.ty1 - f.ry0) * e3 - hop;
        b.spin += 13 * dt;
        pushTrail(b);
        if (u3 >= 1) {
          var s = f.slotIdx;
          b.state = 'tray'; b.slot = s; b.landT = 0;
          b.x = GEO.centers[s]; b.y = GEO.trayCy; b.vx = 0; b.vy = 0; b.trail.length = 0;
          flights.splice(i, 1);
          onLanded(b, s, f);
        }
      }
    }
  }
  function onLanded(b, s, f) {
    var cx = GEO.centers[s], cy = GEO.trayCy;
    spawnSparks(cx, cy, f && f.slow ? 14 : 8, '245,196,81', 440);
    spawnConfetti(cx, cy, f && f.slow ? 8 : 5);
    addRing(cx, cy, { color: '255,231,176', r0: b.r * 0.8, r1: b.r * 3.0, life: 0.36, width: 2.6 });
    if (f && f.slow) addText('탕!', cx, cy - 22, { size: 15, color: '#ffe7b0', life: 0.55, vy: -30 });
    sndPop(b.n);
    try { if (state.sound && navigator.vibrate) navigator.vibrate(8); } catch (_) {}
    if (!ui.closing) lunaSay(hostDef(hostNow).land(b.n), f && f.slow ? 1200 : 650);
  }

  /* ── 메인 루프 ─────────────────────────────────────────────────── */
  function startLoop() {
    if (running) return;
    if (!cv) layoutCanvas();
    if (!cv) return;
    running = true; lastT = performance.now();
    loopRaf = requestAnimationFrame(frame);
  }
  function stopLoop() {
    running = false;
    if (loopRaf) { try { cancelAnimationFrame(loopRaf); } catch (_) {} loopRaf = 0; }
  }
  function frame(now) {
    if (!running) return;
    var dt = Math.min(0.05, Math.max(0.001, (now - lastT) / 1000));
    lastT = now;
    try { updateSim(dt); render(); } catch (_) {}
    loopRaf = requestAnimationFrame(frame);
  }
  function updateSim(dt) {
    tSec += dt;
    /* 에어 블레이드: 대기 시 은은히, 섞기·추첨 중 맹렬히 회전 */
    var fanTarget = 0.10;
    if (ui.busy) fanTarget = 1;
    else if (fxList.length) fanTarget = 0.88;
    else if (flights.length) fanTarget = 0.74;
    fanSpeed += (fanTarget - fanSpeed) * Math.min(1, dt * 5.5);
    fanAngle += dt * (1.2 + fanSpeed * 19);
    /* v4.12.49 · 🔥 과열/기운 게이지 — 추첨 중(ui.busy)에는 깎지 않는다. 결과 공개 직후 0.42초 smoothstep 감소 후 0 */
    if (gaugeDrain) {
      gaugeDrain.t += dt;
      var gdk = Math.min(1, gaugeDrain.t / gaugeDrain.dur);
      var gde = gdk * gdk * (3 - 2 * gdk);
      heat = Math.max(0, gaugeDrain.from * (1 - gde));
      if (gdk >= 1) { heat = 0; gaugeDrain = null; }
    } else if (!ui.busy) {
      heat = Math.max(0, heat - 13 * dt);
    }
    shakeMag *= Math.exp(-6.5 * dt); if (shakeMag < 0.08) shakeMag = 0;
    flashA *= Math.exp(-8.5 * dt); if (flashA < 0.004) flashA = 0;
    tiltVel += (-90 * tilt - 10 * tiltVel) * dt; tilt += tiltVel * dt;
    mod.gmul = 1; mod.wallRest = 0.6; mod.ballRest = 0.86; mod.wallSpark = 0; mod.sparkColor = '245,196,81'; mod.dropColor = null; mod.noSpark = false;
    for (var i = fxList.length - 1; i >= 0; i--) {
      var f = fxList[i]; f.t += dt;
      try { if (f.def.update) f.def.update(f, dt); } catch (_) {}
      if (f.t >= f.dur) fxList.splice(i, 1);
    }
    if (!fxList.length && mod.gmul > 0.5) {
      boilT -= dt;
      if (boilT <= 0) {
        boilT = 0.42;
        for (var k = 0; k < 3; k++) {
          var rb = balls[rndInt(45)];
          if (rb.state === 'chamber') { rb.vy -= 55 + rand() * 70; rb.vx += (rand() - 0.5) * 90; }
        }
      }
    }
    var sub = Math.min(5, Math.max(1, Math.ceil(dt / (1 / 120))));
    var h = dt / sub;
    for (var s = 0; s < sub; s++) stepPhysics(h);
    updateFlights(dt);
    for (var bi = 0; bi < balls.length; bi++) {
      var b = balls[bi];
      if (b.state === 'chamber') {
        var sp = Math.sqrt(b.vx * b.vx + b.vy * b.vy);
        if (fxList.length && sp > 320) { pushTrail(b); }
        else if (b.trail.length) b.trail.length = Math.max(0, b.trail.length - 2);
      } else if (b.state === 'tray') {
        b.landT += dt;
      }
    }
    updateParts(dt);
  }

  /* ── 렌더러 ────────────────────────────────────────────────────── */
  function shadeHex(hex, f) {
    var c = hexToRgb(hex);
    return 'rgb(' + Math.round(clamp(c.r * f, 0, 255)) + ',' + Math.round(clamp(c.g * f, 0, 255)) + ',' + Math.round(clamp(c.b * f, 0, 255)) + ')';
  }
  /* 레이아웃 시점에 정적 그라디언트를 한 번만 생성 (B안 실사 프레임 + 유리 돔 + 벨벳 트레이) */
  function buildGfx() {
    GFX = {};
    if (!ctx) return;
    var g = ctx, cx = GEO.cx, cy = GEO.cy, R = GEO.R;
    var bg = g.createLinearGradient(0, 0, 0, GEO.H);
    bg.addColorStop(0, '#070c13'); bg.addColorStop(0.48, '#0d151d'); bg.addColorStop(0.80, '#161e28'); bg.addColorStop(1, '#1b252f');
    GFX.canvasBg = bg;
    /* 돔 안쪽 유리: 짙푸른 유리 + 좌상단 광원 + 하단 앰비언트 */
    var dg = g.createRadialGradient(cx - R * 0.32, cy - R * 0.36, R * 0.05, cx, cy, R * 1.05);
    dg.addColorStop(0, '#2a4167'); dg.addColorStop(0.38, '#172a49'); dg.addColorStop(0.72, '#0c1830'); dg.addColorStop(1, '#050a16');
    GFX.domeBg = dg;
    var wg = g.createRadialGradient(cx, cy + R * 0.70, 2, cx, cy + R * 0.70, R * 0.9);
    wg.addColorStop(0, 'rgba(245,196,81,.20)'); wg.addColorStop(0.5, 'rgba(245,196,81,.06)'); wg.addColorStop(1, 'rgba(245,196,81,0)');
    GFX.domeWarm = wg;
    var cg = g.createRadialGradient(cx - R * 0.42, cy - R * 0.46, R * 0.05, cx - R * 0.28, cy - R * 0.30, R * 0.98);
    cg.addColorStop(0, 'rgba(130,190,255,.20)'); cg.addColorStop(1, 'rgba(120,180,255,0)');
    GFX.domeCool = cg;
    var vg = g.createRadialGradient(cx, cy, R * 0.70, cx, cy, R * 1.0);
    vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(0.72, 'rgba(0,0,0,.10)'); vg.addColorStop(1, 'rgba(0,0,0,.52)');
    GFX.domeVignette = vg;
    /* 앞면 유리 광택 (공 위에 얹는 시트) */
    var sh = g.createLinearGradient(cx - R, cy - R, cx + R * 0.42, cy + R * 0.42);
    sh.addColorStop(0, 'rgba(255,255,255,.20)'); sh.addColorStop(0.24, 'rgba(255,255,255,.06)'); sh.addColorStop(0.52, 'rgba(255,255,255,0)'); sh.addColorStop(1, 'rgba(255,255,255,0)');
    GFX.domeSheen = sh;
    /* 유리 돔 앞면 깊이감 오버레이 (drawDomeGlassOverlay) — 가장자리 비네트 · 곡면 반사 · 골드 림 */
    var ev = g.createRadialGradient(cx, cy, R * 0.56, cx, cy, R * 1.03);
    ev.addColorStop(0, 'rgba(2,6,14,0)'); ev.addColorStop(0.60, 'rgba(2,6,14,.04)');
    ev.addColorStop(0.84, 'rgba(2,6,14,.22)'); ev.addColorStop(1, 'rgba(2,6,14,.58)');
    GFX.domeEdgeVignette = ev;
    var grc = g.createRadialGradient(cx - R * 0.36, cy - R * 0.44, R * 0.04, cx - R * 0.28, cy - R * 0.32, R * 0.98);
    grc.addColorStop(0, 'rgba(190,222,255,.15)'); grc.addColorStop(0.44, 'rgba(150,196,255,.055)'); grc.addColorStop(1, 'rgba(150,196,255,0)');
    GFX.domeGlassCool = grc;
    var grw = g.createRadialGradient(cx, cy + GEO.domeY * 0.74, 2, cx, cy + GEO.domeY * 0.74, R * 0.88);
    grw.addColorStop(0, 'rgba(255,198,100,.17)'); grw.addColorStop(0.55, 'rgba(255,182,84,.055)'); grw.addColorStop(1, 'rgba(255,170,60,0)');
    GFX.domeGlassWarm = grw;
    /* 트레이 벨벳 */
    var tv = g.createLinearGradient(0, GEO.trayTop - GEO.BR * 0.2, 0, GEO.trayBot + GEO.BR * 0.3);
    tv.addColorStop(0, '#2d1b38'); tv.addColorStop(0.42, '#1f112b'); tv.addColorStop(0.82, '#130b1d'); tv.addColorStop(1, '#090512');
    GFX.trayVelvet = tv;
    /* 돔·트레이 아래 바닥 그림자 */
    var gs = g.createRadialGradient(cx, GEO.trayBot + GEO.BR * 1.2, 4, cx, GEO.trayBot + GEO.BR * 1.2, R * 1.7);
    gs.addColorStop(0, 'rgba(0,0,0,.45)'); gs.addColorStop(0.6, 'rgba(0,0,0,.18)'); gs.addColorStop(1, 'rgba(0,0,0,0)');
    GFX.floorShadow = gs;
    buildFrameFeather();
  }
  /* B안 프레임 좌측 엣지를 부드럽게 페더한 오프스크린 캔버스 — 스튜디오 배경과 이음매 없이 ‘한 공간’으로 */
  function buildFrameFeather() {
    GFX.frameCv = null;
    try {
      var im = ASSET.frameImg;
      if (!im || !im.naturalWidth || !GEO.FW || !GEO.FH) return;
      var dpr = GEO.dpr || 1;
      var cw = Math.max(2, Math.round(GEO.FW * dpr)), ch = Math.max(2, Math.round(GEO.FH * dpr));
      var c = document.createElement('canvas'); c.width = cw; c.height = ch;
      var x = c.getContext('2d');
      x.drawImage(im, 0, 0, cw, ch);
      var fpx = Math.max(8, Math.round(cw * 0.085));
      var gr = x.createLinearGradient(0, 0, fpx, 0);
      gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(0.45, 'rgba(0,0,0,.62)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
      x.globalCompositeOperation = 'destination-out';
      x.fillStyle = gr; x.fillRect(0, 0, fpx, ch);
      x.globalCompositeOperation = 'source-over';
      GFX.frameCv = c;
    } catch (_) { GFX.frameCv = null; }
  }

  function drawBackdrop(g) {
    var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
    g.fillStyle = GFX.canvasBg; g.fillRect(0, 0, GEO.W, GEO.H);
    /* 돔 둘레 푸른 글로우 (컷아웃 안쪽에서만 보이고 프레임에 덮임) */
    var gl = g.createRadialGradient(cx, cy, R * 0.55, cx, cy, R * 1.55);
    gl.addColorStop(0, 'rgba(60,110,200,.22)'); gl.addColorStop(0.45, 'rgba(40,80,160,.10)'); gl.addColorStop(1, 'rgba(30,60,140,0)');
    g.fillStyle = gl; g.beginPath(); g.arc(cx, cy, R * 1.55, 0, TAU); g.fill();
  }

  /* 돔 안쪽(배경 유리 · 에어 소용돌이) — 프레임 컷아웃 뒤에 그려짐 */
  function drawDomeBack(g) {
    var cx = GEO.cx, cy = GEO.cy, rx = GEO.domeX, ry = GEO.domeY;
    g.save();
    g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, TAU); g.clip();
    g.fillStyle = GFX.domeBg; g.fillRect(cx - rx, cy - ry, rx * 2, ry * 2);
    g.fillStyle = GFX.domeCool; g.fillRect(cx - rx, cy - ry, rx * 2, ry * 2);
    g.fillStyle = GFX.domeWarm; g.fillRect(cx - rx, cy - ry, rx * 2, ry * 2);
    /* 안쪽 벽 깊이 링 */
    g.beginPath(); g.ellipse(cx, cy, rx * 0.86, ry * 0.86, 0, 0, TAU); g.strokeStyle = 'rgba(120,165,240,.07)'; g.lineWidth = GEO.R * 0.10; g.stroke();
    drawVortex(g, false);
    g.fillStyle = GFX.domeVignette; g.fillRect(cx - rx, cy - ry, rx * 2, ry * 2);
    g.restore();
  }

  /* 돔 앞면 유리 광택 (공 위 · 금장 리브 아래) */
  function drawDomeSheen(g) {
    var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
    g.save();
    g.beginPath(); g.arc(cx, cy, R * 1.01, 0, TAU); g.clip();
    g.fillStyle = GFX.domeSheen; g.fillRect(cx - R, cy - R, R * 2, R * 2);
    g.save();
    g.translate(cx - R * 0.38, cy - R * 0.40); g.rotate(-0.66);
    var bd = g.createLinearGradient(-R * 0.62, 0, R * 0.62, 0);
    bd.addColorStop(0, 'rgba(255,255,255,0)'); bd.addColorStop(0.30, 'rgba(255,255,255,.15)');
    bd.addColorStop(0.58, 'rgba(255,255,255,.09)'); bd.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = bd;
    roundRect(g, -R * 0.66, -R * 0.10, R * 1.32, R * 0.21, R * 0.105); g.fill();
    g.restore();
    var sp = g.createRadialGradient(cx - R * 0.42, cy - R * 0.52, 1, cx - R * 0.42, cy - R * 0.52, R * 0.66);
    sp.addColorStop(0, 'rgba(255,255,255,.26)'); sp.addColorStop(0.40, 'rgba(220,238,255,.08)'); sp.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = sp; g.beginPath(); g.ellipse(cx - R * 0.40, cy - R * 0.50, R * 0.54, R * 0.36, -0.7, 0, TAU); g.fill();
    g.save();
    g.translate(cx - R * 0.40, cy - R * 0.52); g.rotate(-0.62);
    var hl = g.createLinearGradient(-R * 0.30, 0, R * 0.30, 0);
    hl.addColorStop(0, 'rgba(255,255,255,0)'); hl.addColorStop(0.42, 'rgba(255,255,255,.62)');
    hl.addColorStop(0.62, 'rgba(255,255,255,.72)'); hl.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = hl;
    g.beginPath(); g.ellipse(0, 0, R * 0.30, R * 0.082, 0, 0, TAU); g.fill();
    g.globalAlpha = 0.5;
    g.beginPath(); g.ellipse(R * 0.06, R * 0.20, R * 0.16, R * 0.038, 0, 0, TAU); g.fill();
    g.restore();
    drawVortex(g, true);
    g.restore();
  }

  /* 유리 돔 앞면 깊이감 합성 — 공들 바로 위(앞 레이어)에 은은한 곡면 유리 반사 · 가장자리 비네트 · 미세 골드 림 글로우.
     공들이 스티커처럼 뜨지 않고 두꺼운 크리스털 유리 돔 안쪽에 담긴 듯 보이도록. */
  function drawDomeGlassOverlay(g) {
    var cx = GEO.cx, cy = GEO.cy, rx = GEO.domeX, ry = GEO.domeY, R = GEO.R;
    g.save();
    g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, TAU); g.clip();
    /* 가장자리 비네트 — 두꺼운 유리벽 안쪽으로 가라앉는 깊이 */
    g.fillStyle = GFX.domeEdgeVignette; g.fillRect(cx - rx, cy - ry, rx * 2, ry * 2);
    /* 좌상단 곡면 유리 반사 시트 (쿨톤) */
    g.fillStyle = GFX.domeGlassCool; g.fillRect(cx - rx, cy - ry, rx * 2, ry * 2);
    /* 하단 금장 프로펠러·트레이 반사 (웜 골드) */
    g.fillStyle = GFX.domeGlassWarm; g.fillRect(cx - rx, cy - ry, rx * 2, ry * 2);
    /* 곡면 크리스털 하이라이트 호 — 좌상단 유리벽을 따라 흐르는 반사 */
    g.save();
    g.lineCap = 'round';
    g.beginPath(); g.ellipse(cx, cy, rx * 0.90, ry * 0.90, 0, Math.PI * 1.03, Math.PI * 1.40);
    g.strokeStyle = 'rgba(208,230,255,.15)'; g.lineWidth = R * 0.05; g.stroke();
    g.beginPath(); g.ellipse(cx, cy, rx * 0.955, ry * 0.955, 0, Math.PI * 1.06, Math.PI * 1.20);
    g.strokeStyle = 'rgba(236,246,255,.26)'; g.lineWidth = R * 0.022; g.stroke();
    /* 하단 곡면 굴절 반사 (웜) */
    g.beginPath(); g.ellipse(cx, cy, rx * 0.93, ry * 0.93, 0, Math.PI * 0.24, Math.PI * 0.62);
    g.strokeStyle = 'rgba(255,210,140,.15)'; g.lineWidth = R * 0.04; g.stroke();
    g.restore();
    /* 미세 골드 림 글로우 — 유리벽과 금장 리브가 만나는 안쪽 둘레 */
    g.save();
    g.shadowColor = 'rgba(255,200,110,.55)'; g.shadowBlur = R * 0.09;
    g.beginPath(); g.ellipse(cx, cy, rx * 0.962, ry * 0.962, 0, 0, TAU);
    g.strokeStyle = 'rgba(255,206,124,.22)'; g.lineWidth = R * 0.032; g.stroke();
    g.restore();
    g.restore();
  }

  /* 트레이 벨벳 바닥 (안착한 공 아래) */
  function drawTrayBack(g) {
    var x0 = GEO.centers[0] - GEO.BR * 1.55, x1 = GEO.centers[6] + GEO.BR * 1.55;
    var y0 = GEO.trayCy - GEO.BR * 1.45, y1 = GEO.trayCy + GEO.BR * 1.45;
    g.save();
    roundRect(g, x0, y0, x1 - x0, y1 - y0, GEO.BR * 0.9);
    g.fillStyle = GFX.trayVelvet; g.fill();
    g.save(); roundRect(g, x0, y0, x1 - x0, y1 - y0, GEO.BR * 0.9); g.clip();
    var sh = g.createLinearGradient(0, y0, 0, y0 + GEO.BR * 0.9);
    sh.addColorStop(0, 'rgba(0,0,0,.55)'); sh.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = sh; g.fillRect(x0, y0, x1 - x0, GEO.BR * 0.9);
    g.restore();
    g.restore();
  }

  /* B안 실사 프레임 (금장 리브·프로펠러·파이프·베이스·트레이 레일) — 돔·파이프·트레이 속은 투명 컷 */
  function drawFrame(g) {
    if (GFX.frameCv) { try { g.drawImage(GFX.frameCv, GEO.FX, GEO.FY, GEO.FW, GEO.FH); } catch (_) {} return; }
    var im = ASSET.frameImg;
    if (!im || !im.naturalWidth) return;
    try { g.drawImage(im, GEO.FX, GEO.FY, GEO.FW, GEO.FH); } catch (_) {}
  }

  /* 출구 파이프 안쪽 유리 (컷아웃 뒤에 깔리는 어두운 남색 유리관 + 원통 반사) */
  function drawTubeBack(g) {
    var pts = GEO.tubePts;
    if (!pts || pts.length < 2) return;
    var w = 56 * GEO.S;
    function trace() {
      g.beginPath(); g.moveTo(pts[0].x, pts[0].y);
      for (var i = 1; i < pts.length; i++) g.lineTo(pts[i].x, pts[i].y);
    }
    g.save(); g.lineCap = 'round'; g.lineJoin = 'round';
    trace(); g.strokeStyle = 'rgba(10,19,34,.95)'; g.lineWidth = w; g.stroke();
    trace(); g.strokeStyle = 'rgba(32,55,92,.5)'; g.lineWidth = w * 0.70; g.stroke();
    g.save(); g.translate(-w * 0.21, -w * 0.10);
    trace(); g.strokeStyle = 'rgba(176,216,255,.24)'; g.lineWidth = w * 0.15; g.stroke();
    g.restore();
    g.save(); g.translate(w * 0.23, w * 0.12);
    trace(); g.strokeStyle = 'rgba(255,226,164,.13)'; g.lineWidth = w * 0.11; g.stroke();
    g.restore();
    g.restore();
  }

  /* 유리관·트레이로 날아가는 공 (프레임 아래 깔려 유리벽·클램프·레일 뒤로 보임) */
  function drawFlights(g) {
    for (var k = 0; k < flights.length; k++) {
      var fl = flights[k], fb = fl.ball, tr = fb.trail;
      if (fl.phase === 'tube') {
        g.save(); g.globalCompositeOperation = 'lighter';
        var uu = Math.min(1, fl.t / fl.d2);
        var hr = fb.r * (2.3 + 0.7 * Math.sin(uu * Math.PI));
        var hgl = g.createRadialGradient(fb.x, fb.y, 1, fb.x, fb.y, hr);
        hgl.addColorStop(0, 'rgba(255,244,205,.85)'); hgl.addColorStop(0.35, 'rgba(255,205,110,.5)'); hgl.addColorStop(1, 'rgba(255,190,70,0)');
        g.fillStyle = hgl; g.beginPath(); g.arc(fb.x, fb.y, hr, 0, TAU); g.fill();
        g.restore();
      }
      if (tr.length >= 4) {
        g.save(); g.lineCap = 'round'; g.beginPath(); g.moveTo(tr[0], tr[1]);
        for (var j = 2; j < tr.length; j += 2) g.lineTo(tr[j], tr[j + 1]);
        g.strokeStyle = 'rgba(255,231,176,.5)'; g.lineWidth = fb.r * 1.15; g.stroke(); g.restore();
      }
      drawLottoBall(g, fb.x, fb.y, fb.r, fb.n, fb.spin, 20);
    }
  }

  /* 트레이에 가로 1열로 안착한 공 (왼쪽→오른쪽 1~6번 + 7번째 보너스) */
  function drawTrayBalls(g) {
    var i, tb, tx, ty, off, u, lift, sc, shg, cg, lg;
    /* 1) 벨벳 위 부드러운 접촉 그림자(AO) + 하단 골드 LED 바운스 웅덩이 — 공보다 먼저 깔아 이웃 공을 덮지 않게 */
    for (i = 0; i < balls.length; i++) {
      tb = balls[i];
      if (tb.state !== 'tray') continue;
      tx = GEO.centers[tb.slot]; ty = GEO.trayCy;
      off = 0;
      if (tb.landT < 0.42) { u = 1 - tb.landT / 0.42; off = -Math.abs(Math.sin(tb.landT * 24)) * tb.r * 1.15 * u * u; }
      lift = Math.max(0, Math.min(1, -off / (tb.r * 1.15)));
      sc = 1 - lift * 0.35;
      /* 넓고 부드러운 페넘브라 그림자 */
      g.save();
      g.translate(tx, ty + tb.r * 0.86); g.scale(1, 0.30);
      shg = g.createRadialGradient(0, 0, tb.r * 0.30 * sc, 0, 0, tb.r * 1.42 * sc);
      shg.addColorStop(0, 'rgba(2,1,6,' + (0.62 - lift * 0.22).toFixed(3) + ')');
      shg.addColorStop(0.50, 'rgba(2,1,6,.36)');
      shg.addColorStop(1, 'rgba(2,1,6,0)');
      g.fillStyle = shg; g.beginPath(); g.arc(0, 0, tb.r * 1.42 * sc, 0, TAU); g.fill();
      g.restore();
      /* 코어 AO — 공이 벨벳에 닿는 지점 */
      g.save();
      g.translate(tx, ty + tb.r * 0.94); g.scale(1, 0.20);
      cg = g.createRadialGradient(0, 0, 0, 0, 0, tb.r * 0.72 * sc);
      cg.addColorStop(0, 'rgba(0,0,0,' + (0.68 - lift * 0.30).toFixed(3) + ')'); cg.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = cg; g.beginPath(); g.arc(0, 0, tb.r * 0.72 * sc, 0, TAU); g.fill();
      g.restore();
      /* 하단 골드 LED 바운스 반사광 — 벨벳 위 은은한 금빛 웅덩이 */
      g.save();
      g.translate(tx, ty + tb.r * 1.02); g.scale(1, 0.26);
      lg = g.createRadialGradient(0, 0, tb.r * 0.20, 0, 0, tb.r * 1.50);
      lg.addColorStop(0, 'rgba(255,190,92,.26)'); lg.addColorStop(0.60, 'rgba(255,176,76,.08)'); lg.addColorStop(1, 'rgba(255,170,70,0)');
      g.fillStyle = lg; g.beginPath(); g.arc(0, 0, tb.r * 1.50, 0, TAU); g.fill();
      g.restore();
    }
    /* 2) 안착한 공 (트레이 모드 — 하단 골드 LED 바운스 강화) */
    for (i = 0; i < balls.length; i++) {
      tb = balls[i];
      if (tb.state !== 'tray') continue;
      tx = GEO.centers[tb.slot]; ty = GEO.trayCy; off = 0;
      if (tb.landT < 0.42) { u = 1 - tb.landT / 0.42; off = -Math.abs(Math.sin(tb.landT * 24)) * tb.r * 1.15 * u * u; }
      drawLottoBall(g, tx, ty + off, tb.r, tb.n, 0, tb.landT < 0.22 ? 16 : 0, 1);
    }
  }

  function drawVortex(g, front) {
    var sp = fanSpeed;
    if (sp < 0.05) return;
    var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
    var a0 = (front ? 0.15 : 0.40) * (0.22 + sp * 0.78);
    g.save();
    g.beginPath(); g.arc(cx, cy, R - 7, 0, TAU); g.clip();
    g.lineCap = 'round';
    for (var i = 0; i < 4; i++) {
      var rr = R * (0.30 + i * 0.17);
      var dir = (i % 2 ? -1 : 1);
      var base = dir * fanAngle * (0.55 + i * 0.10) + i * 1.9;
      var env = a0 * (0.9 - i * 0.16);
      g.beginPath();
      g.ellipse(cx, cy + R * 0.10, rr, rr * 0.88, 0, base, base + 0.75 + sp * 0.85);
      g.strokeStyle = 'rgba(185,224,255,' + env.toFixed(3) + ')';
      g.lineWidth = 1.1 + sp * 1.5; g.stroke();
      g.beginPath();
      g.ellipse(cx, cy + R * 0.10, rr * 0.9, rr * 0.79, 0, base + 2.3, base + 2.3 + 0.45 + sp * 0.55);
      g.strokeStyle = 'rgba(255,225,150,' + (env * 0.6).toFixed(3) + ')';
      g.lineWidth = 0.9 + sp * 1.1; g.stroke();
    }
    g.restore();
  }

  /* ── 포토리얼 3D 글로시 세라믹 공 팔레트 (B안 실사 기계 톤 — 원본 lotto-style-b-luxury.png 공에서 추출) ──
     웜 엠버 옐로우 · 딥 사파이어 블루 · 크림슨 루비 레드 · 브러시드 스틸 그레이 · 에메랄드 그린 */
  var RBALL = {
    y:  { hi: '#f4e08f', l: '#e3c45a', m: '#c39a2d', d: '#8f6517', k: '#452d09', ink: '#392708' },
    b:  { hi: '#a2bcdf', l: '#5a84b8', m: '#224d87', d: '#122c54', k: '#07152c', ink: '#0a1e3e' },
    r:  { hi: '#e2a29d', l: '#b95854', m: '#862720', d: '#4c1214', k: '#250709', ink: '#370b0e' },
    g:  { hi: '#d2d5d6', l: '#a6a9ab', m: '#76797c', d: '#44474b', k: '#1f2226', ink: '#1b1e22' },
    gr: { hi: '#a8d9b3', l: '#5d9f73', m: '#266e40', d: '#124023', k: '#062210', ink: '#0a2a14' }
  };
  /* 공 그라디언트 세트 캐시 — 색상·반지름·트레이 여부별로 한 번만 생성 */
  function rballGfx(ck, r, tray) {
    var rr = r.toFixed(2), key = 'rb|' + ck + '|' + rr + '|' + (tray ? '1' : '0');
    if (gradCache[key]) return gradCache[key];
    var col = RBALL[ck] || RBALL.y, F = {};
    /* 1) 구체 기본 음영 — 좌상단 키라이트에서 우하단 코어 쉐도우로 떨어지는 5단 램프 */
    var gr = ctx.createRadialGradient(-r * 0.34, -r * 0.38, r * 0.03, r * 0.08, r * 0.12, r * 1.16);
    gr.addColorStop(0, col.hi); gr.addColorStop(0.16, col.l); gr.addColorStop(0.42, col.m);
    gr.addColorStop(0.70, col.d); gr.addColorStop(0.90, col.k); gr.addColorStop(1, col.k);
    F.base = gr;
    /* 2) 가장자리 AO — 공이 배경·유리벽에 묻히도록 둘레를 부드럽게 가라앉힘 */
    var ao = ctx.createRadialGradient(0, 0, r * 0.58, 0, 0, r);
    ao.addColorStop(0, 'rgba(0,0,0,0)'); ao.addColorStop(0.72, 'rgba(0,0,0,.02)');
    ao.addColorStop(0.90, 'rgba(2,3,8,.24)'); ao.addColorStop(1, 'rgba(2,3,8,.62)');
    F.ao = ao;
    /* 3) 하단 금빛 앰비언트 바운스 (금장 프레임·트레이 LED 반사) */
    var bn = ctx.createRadialGradient(0, r * 1.02, r * 0.06, 0, r * 0.98, r * 0.95);
    if (tray) {
      bn.addColorStop(0, 'rgba(255,198,104,.52)'); bn.addColorStop(0.42, 'rgba(255,182,86,.24)');
      bn.addColorStop(0.78, 'rgba(255,170,72,.06)'); bn.addColorStop(1, 'rgba(255,170,72,0)');
    } else {
      bn.addColorStop(0, 'rgba(255,196,104,.24)'); bn.addColorStop(0.50, 'rgba(255,182,86,.10)');
      bn.addColorStop(1, 'rgba(255,170,72,0)');
    }
    F.bounce = bn;
    /* 4) 아이보리 인쇄 라벨(원형 도장) — 잘 보이면서도 반투명 아이보리로 공 색을 살짝 머금음 */
    var lr = r * 0.62;
    var lg = ctx.createRadialGradient(-lr * 0.36, -lr * 0.40, lr * 0.05, lr * 0.10, lr * 0.14, lr * 1.32);
    lg.addColorStop(0, 'rgba(252,247,236,.91)'); lg.addColorStop(0.46, 'rgba(240,234,221,.87)');
    lg.addColorStop(0.80, 'rgba(212,205,190,.83)'); lg.addColorStop(1, 'rgba(180,173,158,.79)');
    F.label = lg;
    /* 5) 인쇄 위 그림자 시트 — 번호가 구체 음영에 자연스럽게 묻히도록 */
    var ps = ctx.createLinearGradient(-r * 0.55, -r * 0.55, r * 0.62, r * 0.62);
    ps.addColorStop(0, 'rgba(4,6,12,0)'); ps.addColorStop(0.46, 'rgba(4,6,12,0)');
    ps.addColorStop(0.74, 'rgba(4,6,12,.14)'); ps.addColorStop(1, 'rgba(4,6,12,.40)');
    F.printShade = ps;
    /* 6) 넓은 소프트 키 반사 (창문 반사) */
    var hw = ctx.createRadialGradient(0, 0, 0, 0, 0, r * 0.35);
    hw.addColorStop(0, 'rgba(255,255,255,.88)'); hw.addColorStop(0.32, 'rgba(255,255,255,.50)');
    hw.addColorStop(0.68, 'rgba(255,255,255,.12)'); hw.addColorStop(1, 'rgba(255,255,255,0)');
    F.specWide = hw;
    /* 7) 날카로운 메인 스페큘러 */
    var sp = ctx.createRadialGradient(0, 0, 0, 0, 0, r * 0.115);
    sp.addColorStop(0, 'rgba(255,255,255,.98)'); sp.addColorStop(0.52, 'rgba(255,255,255,.82)');
    sp.addColorStop(1, 'rgba(255,255,255,0)');
    F.specDot = sp;
    /* 8) 우하단 환경 반사 (하단 금빛 LED 반사가 글로시 코트에 맺히는 소프트 패치) */
    var refl = ctx.createRadialGradient(0, 0, 0, 0, 0, r * 0.30);
    if (tray) { refl.addColorStop(0, 'rgba(255,210,130,.42)'); refl.addColorStop(0.60, 'rgba(255,196,110,.16)'); refl.addColorStop(1, 'rgba(255,190,100,0)'); }
    else { refl.addColorStop(0, 'rgba(255,210,130,.22)'); refl.addColorStop(0.60, 'rgba(255,196,110,.08)'); refl.addColorStop(1, 'rgba(255,190,100,0)'); }
    F.refl = refl;
    gradCache[key] = F;
    return F;
  }
  /* 포토리얼 3D 글로시 세라믹 로또 공 — 스튜디오 3점 조명(좌상단 키 · 우하단 코어쉐도우 · 하단 금빛 바운스)
     + 유리 코트 스페큘러 + 아이보리 인쇄 라벨. 조명은 화면 기준 고정, 인쇄(라벨·번호)만 구체 회전(spin)을 따라 돈다. */
  function drawLottoBall(g, x, y, r, n, spin, glow, tray) {
    var ck = colorKeyOf(n);
    var col = RBALL[ck] || RBALL.y;
    var F = rballGfx(ck, r, tray);
    g.save();
    g.translate(x, y);
    /* 1) 구체 기본 음영 */
    if (glow) { g.shadowColor = 'rgba(245,196,81,.92)'; g.shadowBlur = glow; }
    g.beginPath(); g.arc(0, 0, r, 0, TAU); g.fillStyle = F.base; g.fill();
    g.shadowBlur = 0; g.shadowColor = 'transparent';
    g.save();
    g.beginPath(); g.arc(0, 0, r, 0, TAU); g.clip();
    /* 2) 가장자리 AO + 하단 금빛 앰비언트 바운스 */
    g.fillStyle = F.ao; g.fillRect(-r, -r, r * 2, r * 2);
    g.fillStyle = F.bounce; g.fillRect(-r, -r, r * 2, r * 2);
    /* 3) 상단 우측 쿨톤 환경 반사 (푸른 유리 돔·배경 반사) */
    g.beginPath(); g.arc(0, 0, r * 0.90, -Math.PI * 0.42, -Math.PI * 0.10);
    g.strokeStyle = 'rgba(176,214,255,.16)'; g.lineWidth = r * 0.13; g.lineCap = 'round'; g.stroke();
    /* 4) 하단 웜 림 바운스 (금빛 트레이·프레임 반사) */
    g.beginPath(); g.arc(0, 0, r * 0.92, Math.PI * 0.16, Math.PI * 0.84);
    g.strokeStyle = tray ? 'rgba(255,214,140,.42)' : 'rgba(255,206,124,.22)';
    g.lineWidth = r * 0.075; g.lineCap = 'round'; g.stroke();
    /* 5) 아이보리 인쇄 라벨 + 다크 번호 (strokeText 없음 — 표면 명도에 밀착) */
    g.save();
    if (spin) g.rotate(spin);
    var lr = r * 0.62;
    g.beginPath(); g.arc(0, 0, lr, 0, TAU); g.fillStyle = F.label; g.fill();
    g.lineWidth = Math.max(0.5, r * 0.04); g.strokeStyle = 'rgba(20,16,10,.16)'; g.stroke();
    var fs = Math.round(r * 0.88 * 10) / 10;
    if (fs < 7) fs = 7;
    g.font = '900 ' + fs + 'px ' + FONT;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    g.globalAlpha = 0.93; g.fillStyle = col.ink;
    g.fillText(pad2(n), 0, r * 0.026);
    g.globalAlpha = 1;
    g.restore();
    /* 6) 인쇄 위 명암 시트 — 번호가 구체 음영 속에 자연스럽게 안착 */
    g.fillStyle = F.printShade; g.fillRect(-r, -r, r * 2, r * 2);
    /* 7) 우하단 금빛 환경 반사 (글로시 코트) */
    g.save();
    g.translate(r * 0.36, r * 0.44); g.rotate(-0.62); g.scale(1, 0.42);
    g.fillStyle = F.refl; g.beginPath(); g.arc(0, 0, r * 0.30, 0, TAU); g.fill();
    g.restore();
    /* 8) 유리 코트 스페큘러 — 넓은 창문 반사 + 날카로운 메인 하이라이트 + 작은 점 */
    g.save();
    g.translate(-r * 0.35, -r * 0.41); g.rotate(-0.62); g.scale(1, 0.60);
    g.fillStyle = F.specWide; g.beginPath(); g.arc(0, 0, r * 0.35, 0, TAU); g.fill();
    g.restore();
    g.save();
    g.translate(-r * 0.45, -r * 0.50); g.rotate(-0.62); g.scale(1, 0.72);
    g.fillStyle = F.specDot; g.beginPath(); g.arc(0, 0, r * 0.115, 0, TAU); g.fill();
    g.restore();
    g.beginPath(); g.arc(-r * 0.17, -r * 0.65, r * 0.032, 0, TAU);
    g.fillStyle = 'rgba(255,255,255,.78)'; g.fill();
    g.restore();
    g.restore();
  }

  function drawTrails() {
    var g = ctx;
    g.save(); g.lineCap = 'round';
    for (var i = 0; i < balls.length; i++) {
      var b = balls[i], tr = b.trail;
      if (tr.length < 4) continue;
      g.beginPath();
      g.moveTo(tr[0], tr[1]);
      for (var j = 2; j < tr.length; j += 2) g.lineTo(tr[j], tr[j + 1]);
      g.strokeStyle = rgba(b.color.hex, 0.34);
      g.lineWidth = b.r * 0.9;
      g.stroke();
      g.strokeStyle = 'rgba(255,255,255,.18)';
      g.lineWidth = b.r * 0.35;
      g.stroke();
    }
    g.restore();
  }
  function drawHeat() {
    if (heat <= 3) return;
    var g = ctx, x = GEO.W - 98, y = GEO.H - 24, w = 92, h = 15;   /* 하단 우측(트레이 공 아래) — 진행자·트레이 공 가림 0 */
    g.save();
    roundRect(g, x, y, w, h, 7.5); g.fillStyle = 'rgba(8,12,24,.72)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,.4)'; g.lineWidth = 1; g.stroke();
    var fw = Math.max(2, (w - 4) * heat / 100);
    roundRect(g, x + 2, y + 2, fw, h - 4, 5.5);
    var hg = g.createLinearGradient(x, 0, x + w, 0);
    hg.addColorStop(0, '#f5c451'); hg.addColorStop(0.6, '#ff9f43'); hg.addColorStop(1, '#ff5a5a');
    g.fillStyle = hg; g.fill();
    g.font = '850 9.5px ' + FONT; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillStyle = '#fff6dc';
    g.fillText('🔥 과열 ' + Math.round(heat) + '%', x + w / 2, y + h / 2 + 0.5);
    g.restore();
  }

  /* ── 렌더 순서 ────────────────────────────────────────────────────
     1) 바탕 → 2) 돔 안쪽 유리 → 3) 돔 안 공 45개(+잔상) → 4) 돔 앞면 유리 광택
     5) 파이프·트레이로 가는 공 → 6) 트레이 벨벳+안착 공 → 7) B안 실사 프레임
     8) 이펙트 → 9) 파티클 → 10) 플래시·과열 게이지                                  */
  function render() {
    if (!ctx) return;
    var W = GEO.W, H = GEO.H, g = ctx;
    g.setTransform(GEO.dpr, 0, 0, GEO.dpr, 0, 0);
    g.clearRect(0, 0, W, H);
    var sx = shakeMag ? (Math.random() * 2 - 1) * shakeMag : 0;
    var sy = shakeMag ? (Math.random() * 2 - 1) * shakeMag : 0;
    g.save();
    g.translate(sx, sy);
    if (Math.abs(tilt) > 0.0004) {
      g.translate(GEO.cx, GEO.cy); g.rotate(tilt); g.translate(-GEO.cx, -GEO.cy);
    }
    drawBackdrop(g);
    drawHostShadow(g);
    drawDomeBack(g);
    /* 돔 안 물리 공 */
    g.save();
    g.beginPath(); g.ellipse(GEO.cx, GEO.cy, GEO.domeX, GEO.domeY, 0, 0, TAU); g.clip();
    drawTrails();
    for (var i = 0; i < balls.length; i++) {
      var b = balls[i];
      if (b.state === 'chamber') drawLottoBall(g, b.x, b.y, b.r, b.n, b.spin, 0);
    }
    g.restore();
    drawDomeGlassOverlay(g);
    drawDomeSheen(g);
    drawTubeBack(g);
    drawFlights(g);
    drawTrayBack(g);
    drawFrame(g);
    drawHost(g);          /* 크로마키 누끼 진행자 — 같은 바닥 위, 기계 옆에 자연스럽게 겹침 */
    drawTrayBalls(g);
    for (var fi = 0; fi < fxList.length; fi++) {
      var f = fxList[fi];
      if (f.def.draw) { try { f.def.draw(g, f); } catch (_) {} }
    }
    drawParts(g);
    g.restore();
    if (flashA > 0.004) {
      g.fillStyle = 'rgba(' + flashCol + ',' + Math.min(1, flashA).toFixed(3) + ')';
      g.fillRect(0, 0, W, H);
    }
    drawHeat();
  }
  /* ────────────────────────────────────────────────────────────────
     9) 과격 섞기 14종 + ✨ 기운 받기 6종 (총 20종 이펙트)
     ──────────────────────────────────────────────────────────────── */
  function addShake(n) { shakeMag = Math.min(30, shakeMag + n); }
  function setFlash(a, col) { flashA = Math.max(flashA, a); if (col) flashCol = col; }
  function inDome(p) { if (!p) return false; var dx = p.x - GEO.cx, dy = p.y - GEO.cy; return dx * dx + dy * dy <= (GEO.R + 8) * (GEO.R + 8); }
  function randDomePt(rMin, rMax, aMin, aMax) {
    var a = aMin == null ? rand() * TAU : (aMin + rand() * (aMax - aMin));
    var r = GEO.R * (rMin + rand() * (rMax - rMin));
    return { x: GEO.cx + Math.cos(a) * r, y: GEO.cy + Math.sin(a) * r };
  }
  function sndPoo() {
    if (!state.sound) return;
    tone('sawtooth', 190, 80, 0.04, 0.22, 0.05);
    tone('triangle', 1180, 1180, 0.28, 0.14, 0.04);
    tone('triangle', 1570, 1570, 0.38, 0.14, 0.04);
    tone('triangle', 1970, 1970, 0.48, 0.2, 0.045);
  }
  function sndBull() {
    if (!state.sound) return;
    noise(0, 0.8, 0.07, 'bandpass', 300, 1300, 1.2);
    tone('sine', 90, 420, 0.05, 0.65, 0.07);
    tone('sine', 140, 52, 0.7, 0.3, 0.13);
    tone('triangle', 784, 784, 0.72, 0.16, 0.05);
    tone('triangle', 1046, 1046, 0.84, 0.22, 0.055);
  }
  function sndAncestor() {
    if (!state.sound) return;
    tone('sine', 220, 220, 0, 1.2, 0.05);
    tone('sine', 330, 330, 0.08, 1.1, 0.03);
    tone('sine', 440, 440, 0.16, 1.0, 0.025);
    tone('sine', 660, 660, 0.5, 0.9, 0.025);
    noise(0.1, 1.0, 0.02, 'bandpass', 900, 500, 2.4);
  }
  function sndClover() {
    if (!state.sound) return;
    var hs = [659.25, 783.99, 987.77, 1318.5, 1567.98];
    for (var i = 0; i < hs.length; i++) tone('triangle', hs[i], hs[i], i * 0.09, 0.4, 0.05);
    tone('sine', 2093, 2093, 0.5, 0.5, 0.025);
    noise(0.05, 0.8, 0.025, 'highpass', 3200, 5600, 1.2);
  }

  var EFFECTS = [
    /* ── 1) 💨 강풍 회오리 ───────────────────────────────────────── */
    {
      id: 'wind', group: 'mix', name: '💨 강풍 회오리!', dur: 1.45, snd: sndWind,
      start: function (f) { f.data.streakT = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, u = 1 - 0.55 * (f.t / f.dur), A = 2700 * f.str * u;
        for (var i = 0; i < balls.length; i++) {
          var b = balls[i]; if (b.state !== 'chamber') continue;
          var dx = b.x - cx, dy = b.y - cy, d = Math.sqrt(dx * dx + dy * dy) || 1;
          var tx = -dy / d, ty = dx / d;
          b.vx += (tx * A + (dx / d) * (-A * 0.5) + (rand() - 0.5) * 1600 * u) * dt;
          b.vy += (ty * A + (dy / d) * (-A * 0.5) - A * 0.66 * u + (rand() - 0.5) * 1600 * u) * dt;
        }
        mod.gmul = 0.72; mod.wallRest = 0.8; mod.wallSpark = 1; mod.sparkColor = '190,230,255';
        f.data.streakT -= dt;
        if (f.data.streakT <= 0) {
          f.data.streakT = 0.05;
          addPart({ kind: 'streak', x: cx, y: cy, r: GEO.R * (0.32 + rand() * 0.6), a0: rand() * TAU, span: 0.6 + rand() * 0.9, rot: 0, vr: 7 + rand() * 5, life: 0.32, size: 1.4 + rand() * 1.8, color: 'rgba(190,230,255,.55)', drag: 1, grav: 0 });
        }
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R, a = 1 - f.t / f.dur;
        g.save(); g.globalAlpha = 0.55 * a; g.lineCap = 'round';
        for (var k = 0; k < 4; k++) {
          var rr = R * (0.34 + k * 0.17), st = f.t * (5.2 + k) + k * 1.4;
          g.beginPath(); g.arc(cx, cy, rr, st, st + 1.0 + Math.sin(f.t * 6 + k) * 0.3);
          g.strokeStyle = 'rgba(190,230,255,.65)'; g.lineWidth = 2.2; g.stroke();
        }
        g.restore();
      }
    },
    /* ── 2) 🔨 망치 탕! ──────────────────────────────────────────── */
    {
      id: 'hammer', group: 'mix', name: '🔨 망치 탕!', dur: 0.95, snd: sndHammer,
      start: function (f) { f.data.hit = false; },
      update: function (f, dt) {
        if (!f.data.pt) {
          f.data.pt = (f.opts && inDome(f.opts.point)) ? { x: f.opts.point.x, y: f.opts.point.y } : randDomePt(0.18, 0.66, Math.PI * 0.16, Math.PI * 0.84);
        }
        var pt = f.data.pt;
        if (!f.data.hit && f.t >= 0.16) {
          f.data.hit = true;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = b.x - pt.x, dy = b.y - pt.y, d = Math.sqrt(dx * dx + dy * dy) + 1;
            var fall = clamp(1 - d / (GEO.R * 1.25), 0.14, 1), F = 1080 * f.str * fall;
            b.vx += (dx / d) * F + (rand() - 0.5) * 120;
            b.vy += (dy / d) * F - 190 * f.str * fall;
          }
          addRing(pt.x, pt.y, { color: '255,231,176', r0: 6, r1: 150, life: 0.42, width: 4 });
          addRing(pt.x, pt.y, { color: '245,196,81', r0: 4, r1: 92, life: 0.3, width: 2.5 });
          spawnSparks(pt.x, pt.y, 28, '245,196,81', 640);
          addShake(13); tiltVel += (rand() < 0.5 ? -1 : 1) * 1.2;
          addText('탕!', pt.x, pt.y - 26, { size: 30, color: '#ffe7b0', life: 0.72, vy: -34 });
        }
        mod.wallSpark = 1;
      },
      draw: function (g, f) {
        var t = f.t; if (t > 0.54 || !f.data.pt) return;
        var pt = f.data.pt, px = pt.x + 98, py = pt.y - 130;
        var impA = Math.atan2((pt.y - 15) - py, pt.x - px);
        var L = Math.hypot(pt.x - px, (pt.y - 15) - py);
        var u = clamp(t / 0.16, 0, 1), e = u * u, a = impA - 1.15 * (1 - e);
        var hx = px + Math.cos(a) * L, hy = py + Math.sin(a) * L;
        var alpha = t < 0.16 ? 1 : Math.max(0, 1 - (t - 0.16) / 0.38);
        g.save(); g.globalAlpha = alpha;
        g.translate(hx, hy); g.rotate(a + Math.PI / 2);
        var hg = g.createLinearGradient(0, 0, 0, 90); hg.addColorStop(0, '#e0b874'); hg.addColorStop(1, '#7a4f1c');
        roundRect(g, -6, 0, 12, 90, 5); g.fillStyle = hg; g.fill(); g.strokeStyle = 'rgba(0,0,0,.5)'; g.lineWidth = 1.4; g.stroke();
        var sg = g.createLinearGradient(0, -18, 0, 18); sg.addColorStop(0, '#f4f7fd'); sg.addColorStop(.45, '#a9b6cc'); sg.addColorStop(1, '#54617a');
        roundRect(g, -38, -18, 76, 36, 8); g.fillStyle = sg; g.fill(); g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = 1.6; g.stroke();
        roundRect(g, -34, -14, 68, 8, 4); g.fillStyle = 'rgba(255,255,255,.45)'; g.fill();
        g.restore();
      }
    },
    /* ── 3) ⚽ 발차기 뻥! ────────────────────────────────────────── */
    {
      id: 'kick', group: 'mix', name: '⚽ 발차기 뻥!', dur: 1.05, snd: sndKick,
      start: function (f) {
        var dir = rand() < 0.5 ? 1 : -1;
        f.data.dir = dir; f.data.hit = false;
        f.data.sx = GEO.cx - dir * (GEO.R + 88); f.data.sy = GEO.cy + GEO.R * 0.36;
        f.data.tx = GEO.cx - dir * GEO.R * 0.42; f.data.ty = GEO.cy + GEO.R * 0.26;
      },
      update: function (f, dt) {
        var d = f.data;
        if (!d.hit && f.t >= 0.11) {
          d.hit = true;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = b.x - d.tx, dy = b.y - d.ty, dist = Math.sqrt(dx * dx + dy * dy) + 1;
            var fall = clamp(1.25 - dist / (GEO.R * 1.4), 0.35, 1.25);
            b.vx += d.dir * 1120 * f.str * fall * (0.78 + rand() * 0.44);
            b.vy += -(540 + rand() * 520) * f.str * fall;
          }
          tilt = -d.dir * 0.085; tiltVel = 0;
          addShake(11);
          addRing(d.tx, d.ty, { color: '255,231,176', r0: 8, r1: 170, life: 0.42, width: 5 });
          spawnSparks(d.tx, d.ty, 30, '255,231,176', 720);
          addText('뻥!', d.tx, d.ty - 30, { size: 36, color: '#ffe7b0', life: 0.75, vy: -36 });
        }
        mod.wallSpark = 1; mod.wallRest = 0.72; mod.sparkColor = '255,231,176';
      },
      draw: function (g, f) {
        var d = f.data, t = f.t;
        if (t > 0.42) return;
        var u = clamp(t / 0.11, 0, 1), e = 1 - Math.pow(1 - u, 2);
        var x, y, alpha;
        if (t < 0.11) {
          x = d.sx + (d.tx - d.sx) * e; y = d.sy + (d.ty - d.sy) * e - Math.sin(e * Math.PI) * 14; alpha = 1;
        } else {
          var u2 = (t - 0.11) / 0.31;
          x = d.tx + d.dir * (60 + u2 * 150); y = d.ty - 40 - Math.sin(u2 * Math.PI) * 60;
          alpha = Math.max(0, 1 - u2);
        }
        g.save(); g.globalAlpha = alpha;
        /* 속도 잔상 */
        var lg = g.createLinearGradient(x - d.dir * 120, y + 14, x, y);
        lg.addColorStop(0, 'rgba(255,231,176,0)'); lg.addColorStop(1, 'rgba(255,231,176,.8)');
        g.strokeStyle = lg; g.lineWidth = 5; g.lineCap = 'round';
        g.beginPath(); g.moveTo(x - d.dir * 118, y + 16); g.lineTo(x, y); g.stroke();
        /* 축구공 */
        g.translate(x, y); g.rotate(t * 26 * d.dir);
        g.beginPath(); g.arc(0, 0, 17, 0, TAU); g.fillStyle = '#f8faff'; g.fill();
        g.strokeStyle = 'rgba(10,14,24,.85)'; g.lineWidth = 2; g.stroke();
        g.fillStyle = '#121826';
        g.beginPath();
        for (var i = 0; i < 5; i++) { var a = -Math.PI / 2 + i * TAU / 5; var px = Math.cos(a) * 6.2, py = Math.sin(a) * 6.2; if (i === 0) g.moveTo(px, py); else g.lineTo(px, py); }
        g.closePath(); g.fill();
        for (var k = 0; k < 5; k++) {
          var a2 = -Math.PI / 2 + k * TAU / 5 + TAU / 10;
          g.beginPath(); g.arc(Math.cos(a2) * 13.5, Math.sin(a2) * 13.5, 2.6, 0, TAU); g.fill();
        }
        g.restore();
      }
    },
    /* ── 4) 🥊 원투 펀치! ───────────────────────────────────────── */
    {
      id: 'punch', group: 'mix', name: '🥊 원투 펀치!', dur: 1.35, snd: sndPunch,
      start: function (f) {
        f.data.hits = [
          { t: 0.06, dir: 1, pt: { x: GEO.cx - GEO.R * 0.30, y: GEO.cy - GEO.R * 0.02 }, done: false },
          { t: 0.27, dir: -1, pt: { x: GEO.cx + GEO.R * 0.30, y: GEO.cy + GEO.R * 0.05 }, done: false }
        ];
      },
      update: function (f, dt) {
        var hs = f.data.hits;
        for (var h = 0; h < hs.length; h++) {
          var hi = hs[h];
          if (!hi.done && f.t >= hi.t) {
            hi.done = true;
            for (var i = 0; i < balls.length; i++) {
              var b = balls[i]; if (b.state !== 'chamber') continue;
              var dx = b.x - hi.pt.x, dy = b.y - hi.pt.y, dist = Math.sqrt(dx * dx + dy * dy) + 1;
              var fall = clamp(1.2 - dist / (GEO.R * 1.4), 0.3, 1.2);
              b.vx += hi.dir * 980 * f.str * fall * (0.75 + rand() * 0.5);
              b.vy += -(240 + rand() * 300) * f.str * fall;
            }
            addRing(hi.pt.x, hi.pt.y, { color: '255,150,150', r0: 8, r1: 140, life: 0.36, width: 4 });
            spawnSparks(hi.pt.x, hi.pt.y, 22, '255,200,170', 640);
            addShake(12); setFlash(0.16, '255,235,220');
            addText(h === 0 ? pick(['팡!', '퍽!']) : pick(['KO!', 'BOOM!']), hi.pt.x, hi.pt.y - 30, { size: h === 0 ? 28 : 36, color: h === 0 ? '#ffe7b0' : '#ffd0d0', life: 0.75, vy: -32 });
          }
        }
        mod.wallSpark = 1; mod.sparkColor = '255,190,150';
      },
      draw: function (g, f) {
        var hs = f.data.hits;
        for (var h = 0; h < hs.length; h++) {
          var hi = hs[h], t = f.t;
          if (t < hi.t - 0.09 || t > hi.t + 0.24) continue;
          var u = (t - (hi.t - 0.09)) / 0.09;
          var gx;
          if (u < 1) gx = hi.pt.x - hi.dir * (GEO.R + 42) * (1 - u * u);
          else gx = hi.pt.x - hi.dir * 46 * ((t - hi.t) / 0.24);
          var alpha = u < 1 ? 1 : Math.max(0, 1 - (t - hi.t) / 0.24);
          g.save(); g.globalAlpha = alpha;
          g.translate(gx, hi.pt.y); g.rotate(hi.dir * -0.12);
          /* 커프스 */
          roundRect(g, -hi.dir * 46, -15, 26, 30, 6); g.fillStyle = '#8f1d1d'; g.fill(); g.strokeStyle = 'rgba(0,0,0,.5)'; g.lineWidth = 1.4; g.stroke();
          /* 글러브 본체 */
          var gg = g.createRadialGradient(-8, -10, 2, 0, 0, 32);
          gg.addColorStop(0, '#ff8b8b'); gg.addColorStop(.55, '#e33b3b'); gg.addColorStop(1, '#8f1d1d');
          g.beginPath(); g.arc(0, 0, 25, 0, TAU); g.fillStyle = gg; g.fill(); g.strokeStyle = 'rgba(40,4,4,.7)'; g.lineWidth = 2; g.stroke();
          g.beginPath(); g.arc(-hi.dir * 4, -10, 8, 0, TAU); g.fillStyle = 'rgba(255,255,255,.35)'; g.fill();
          /* 엄지 */
          roundRect(g, -hi.dir * 16 - 5, 6, 16, 12, 6); g.fillStyle = '#d23131'; g.fill(); g.strokeStyle = 'rgba(40,4,4,.6)'; g.lineWidth = 1.2; g.stroke();
          g.restore();
        }
      }
    },
    /* ── 5) ☢️ 핵폭발! ──────────────────────────────────────────── */
    {
      id: 'nuke', group: 'mix', name: '☢️ 핵폭발!', dur: 2.1, snd: sndNuke,
      start: function (f) { f.data.boom = false; f.data.puffT = 0; flashA = 1; flashCol = '255,248,226'; addShake(22); },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        if (!f.data.boom && f.t >= 0.15) {
          f.data.boom = true;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = b.x - cx, dy = b.y - cy, d = Math.sqrt(dx * dx + dy * dy) + 1;
            var ang = Math.atan2(dy, dx) + (rand() - 0.5) * 1.0;
            var sp = (760 + rand() * 1150) * f.str;
            b.vx = Math.cos(ang) * sp - (dx / d) * 200;
            b.vy = Math.sin(ang) * sp - 360 - (dy / d) * 120;
          }
          addRing(cx, cy, { color: '255,240,190', r0: 12, r1: R * 2.75, life: 0.55, width: 10 });
          addRing(cx, cy, { color: '255,190,90', r0: 8, r1: R * 2.15, life: 0.72, width: 6 });
          addRing(cx, cy, { color: '255,120,60', r0: 4, r1: R * 1.6, life: 0.88, width: 4 });
          addShake(28); setFlash(0.6, '255,214,150');
          addText('쿠웅!!', cx, cy - 8, { size: 44, color: '#fff0c6', life: 1.15, vy: -20 });
          var cols = ['rgba(255,196,90,.62)', 'rgba(255,150,60,.58)', 'rgba(255,235,180,.58)', 'rgba(255,110,80,.52)'];
          for (var p = 0; p < 30; p++) {
            var a = rand() * TAU, rr = rand() * R * 0.22;
            addPuff(cx + Math.cos(a) * rr, cy + 6 + Math.sin(a) * rr * 0.4, { vx: Math.cos(a) * rand() * 170, vy: -150 - rand() * 320, life: 0.9 + rand() * 0.6, size: 12 + rand() * 16, grow: 36, color: pick(cols), grav: -34, drag: 0.975 });
          }
        }
        if (f.data.boom && f.t < 1.05) {
          f.data.puffT -= dt;
          if (f.data.puffT <= 0) {
            f.data.puffT = 0.045;
            addPuff(cx + (rand() - 0.5) * 44, cy + 18 + rand() * 8, { vx: (rand() - 0.5) * 50, vy: -230 - rand() * 170, life: 0.7, size: 9 + rand() * 10, grow: 28, color: pick(['rgba(255,175,85,.5)', 'rgba(255,210,130,.5)']), drag: 0.985 });
          }
        }
        if (f.t < 1.1) mod.gmul = 0;
        else if (f.t < 1.5) mod.gmul = clamp((f.t - 1.1) / 0.4 * 1.15, 0, 1.15);
        else mod.gmul = 1.15;
        mod.wallRest = 0.8; mod.wallSpark = 1; mod.sparkColor = '255,190,90';
      },
      draw: function (g, f) {
        if (!f.data.boom) return;
        var cx = GEO.cx, cy = GEO.cy, t = f.t - 0.15;
        var a = Math.max(0, 1 - t / 1.5);
        g.save();
        var gl = g.createRadialGradient(cx, cy - 10, 4, cx, cy - 10, GEO.R * 1.1);
        gl.addColorStop(0, 'rgba(255,210,120,' + (0.5 * a) + ')'); gl.addColorStop(1, 'rgba(255,120,40,0)');
        g.fillStyle = gl; g.beginPath(); g.arc(cx, cy, GEO.R, 0, TAU); g.fill();
        /* 버섯구름 갓 */
        if (t < 1.35) {
          var capY = cy - 30 - Math.min(64, t * 78), cr = 30 + Math.min(70, t * 70);
          var cg = g.createRadialGradient(cx, capY, 4, cx, capY, cr);
          cg.addColorStop(0, 'rgba(255,236,170,' + (0.75 * a) + ')'); cg.addColorStop(0.55, 'rgba(255,160,70,' + (0.42 * a) + ')'); cg.addColorStop(1, 'rgba(255,90,50,0)');
          g.fillStyle = cg; g.beginPath(); g.ellipse(cx, capY, cr, cr * 0.62, 0, 0, TAU); g.fill();
        }
        g.restore();
      }
    },
    /* ── 6) ⚡ 번개 감전! ───────────────────────────────────────── */
    {
      id: 'lightning', group: 'mix', name: '⚡ 번개 감전!', dur: 1.1, snd: sndLightning,
      start: function (f) {
        f.data.times = [0.02, 0.2, 0.38];
        f.data.bolts = [];
        f.data.strikes = f.data.times.map(function () { var p = randDomePt(0.05, 0.72); return { pt: p, done: false }; });
      },
      update: function (f, dt) {
        for (var i = 0; i < f.data.bolts.length; i++) f.data.bolts[i].life -= dt;
        for (var k = f.data.bolts.length - 1; k >= 0; k--) if (f.data.bolts[k].life <= 0) f.data.bolts.splice(k, 1);
        for (var s = 0; s < f.data.strikes.length; s++) {
          var st = f.data.strikes[s];
          if (!st.done && f.t >= f.data.times[s]) {
            st.done = true;
            var pt = st.pt;
            /* 지그재그 번개 줄기 */
            var pts = [], x0 = GEO.cx + (rand() - 0.5) * 90, y0 = GEO.cy - GEO.R - 6, segs = 8;
            for (var j = 0; j <= segs; j++) {
              var u = j / segs;
              pts.push({ x: x0 + (pt.x - x0) * u + (j === 0 || j === segs ? 0 : (rand() - 0.5) * 34), y: y0 + (pt.y - y0) * u });
            }
            f.data.bolts.push({ pts: pts, life: 0.15 });
            for (var bi = 0; bi < balls.length; bi++) {
              var b = balls[bi]; if (b.state !== 'chamber') continue;
              var dx = b.x - pt.x, dy = b.y - pt.y, d = Math.sqrt(dx * dx + dy * dy) + 1;
              var fall = clamp(1 - d / (GEO.R * 1.3), 0.15, 1), F = 1100 * f.str * fall;
              b.vx += (dx / d) * F + (rand() - 0.5) * 200;
              b.vy += (dy / d) * F - 150 * fall;
            }
            addRing(pt.x, pt.y, { color: '170,225,255', r0: 5, r1: 120, life: 0.32, width: 3.5 });
            spawnSparks(pt.x, pt.y, 20, '150,210,255', 760);
            addShake(10); setFlash(0.34, '205,232,255');
            addText(pick(['찌릿!', '번쩍!']), pt.x, pt.y - 22, { size: 24, color: '#d4ecff', life: 0.55, vy: -30 });
          }
        }
        mod.wallSpark = 1; mod.sparkColor = '150,210,255'; mod.wallRest = 0.78;
      },
      draw: function (g, f) {
        for (var k = 0; k < f.data.bolts.length; k++) {
          var bolt = f.data.bolts[k], a = clamp(bolt.life / 0.15, 0, 1), pts = bolt.pts;
          g.save(); g.lineJoin = 'round'; g.lineCap = 'round';
          g.beginPath(); g.moveTo(pts[0].x, pts[0].y);
          for (var j = 1; j < pts.length; j++) g.lineTo(pts[j].x, pts[j].y);
          g.strokeStyle = 'rgba(110,185,255,' + (0.45 * a) + ')'; g.lineWidth = 10; g.stroke();
          g.strokeStyle = 'rgba(210,238,255,' + (0.95 * a) + ')'; g.lineWidth = 3.4; g.stroke();
          g.strokeStyle = 'rgba(255,255,255,' + a + ')'; g.lineWidth = 1.4; g.stroke();
          g.restore();
        }
      }
    },
    /* ── 7) 🌀 블랙홀! ──────────────────────────────────────────── */
    {
      id: 'blackhole', group: 'mix', name: '🌀 블랙홀!', dur: 2.0, snd: sndBlackhole,
      start: function (f) { f.data.boom = false; f.data.sparkT = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        if (f.t < 0.9) {
          mod.gmul = 0; mod.wallRest = 0.5;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = cx - b.x, dy = cy - b.y, d = Math.sqrt(dx * dx + dy * dy) + 16;
            var pull = 3300 * f.str / (0.4 + d / (R * 0.5));
            b.vx += ((dx / d) * pull + (-dy / d) * pull * 0.85) * dt;
            b.vy += ((dy / d) * pull + (dx / d) * pull * 0.85) * dt;
          }
          f.data.sparkT -= dt;
          if (f.data.sparkT <= 0) {
            f.data.sparkT = 0.035;
            var a0 = rand() * TAU, rr = R * (0.15 + rand() * 0.65);
            addPart({ kind: 'spark', x: cx + Math.cos(a0) * rr, y: cy + Math.sin(a0) * rr, vx: -Math.sin(a0) * 220, vy: Math.cos(a0) * 220, life: 0.5, size: 1.6, color: 'rgba(190,150,255,.85)', grav: 0, drag: 0.99 });
          }
        } else {
          if (!f.data.boom) {
            f.data.boom = true;
            for (var j = 0; j < balls.length; j++) {
              var bb = balls[j]; if (bb.state !== 'chamber') continue;
              var ddx = bb.x - cx, ddy = bb.y - cy, dd = Math.sqrt(ddx * ddx + ddy * ddy) + 1;
              var sp = (1150 + rand() * 1500) * f.str;
              bb.vx = (ddx / dd) * sp + (rand() - 0.5) * 320;
              bb.vy = (ddy / dd) * sp - 240;
            }
            addRing(cx, cy, { color: '235,215,255', r0: 10, r1: R * 2.7, life: 0.5, width: 8 });
            addRing(cx, cy, { color: '170,130,255', r0: 6, r1: R * 2.0, life: 0.68, width: 5 });
            addShake(24); setFlash(0.55, '232,214,255');
            addText('빵!!', cx, cy - 14, { size: 40, color: '#efe2ff', life: 0.95, vy: -24 });
            spawnSparks(cx, cy, 34, '200,170,255', 780);
          }
          mod.gmul = f.t < 1.12 ? 0 : 1.12;
        }
        mod.wallRest = 0.8; mod.wallSpark = 1; mod.sparkColor = '205,175,255';
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, t = f.t;
        if (t < 0.9) {
          var r = 26 * Math.min(1, t / 0.4), a = Math.min(1, t / 0.25);
          g.save();
          var gl = g.createRadialGradient(cx, cy, r * 0.6, cx, cy, r * 4.2);
          gl.addColorStop(0, 'rgba(170,120,255,' + (0.5 * a) + ')'); gl.addColorStop(1, 'rgba(120,80,255,0)');
          g.fillStyle = gl; g.beginPath(); g.arc(cx, cy, r * 4.2, 0, TAU); g.fill();
          g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.fillStyle = '#05030c'; g.fill();
          g.strokeStyle = 'rgba(205,175,255,' + (0.9 * a) + ')'; g.lineWidth = 2.6; g.stroke();
          /* 강착원반 회전 아크 */
          for (var k = 0; k < 3; k++) {
            var st = t * 9 + k * 2.1;
            g.beginPath(); g.arc(cx, cy, r + 8 + k * 6, st, st + 1.4);
            g.strokeStyle = 'rgba(190,150,255,' + (0.75 - k * 0.18) + ')'; g.lineWidth = 2.6 - k * 0.5; g.stroke();
          }
          g.restore();
        }
      }
    },
    /* ── 8) 🌋 지진 대폭발! ─────────────────────────────────────── */
    {
      id: 'quake', group: 'mix', name: '🌋 지진 대폭발!', dur: 1.4, snd: sndQuake,
      start: function (f) { f.data.pulseT = 0; f.data.count = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        f.data.pulseT -= dt;
        if (f.data.pulseT <= 0) {
          f.data.pulseT = 0.085;
          f.data.count++;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var near = clamp((b.y - (cy - R * 0.2)) / (R * 1.2), 0, 1);
            b.vy -= (250 + 560 * near) * f.str * (0.7 + rand() * 0.6);
            b.vx += (rand() - 0.5) * 340 * f.str;
          }
          addShake(9);
          if (f.data.count % 2 === 0) addText(pick(['쿵쾅!', '쾅쾅!']), cx + (rand() - 0.5) * R * 0.7, cy + R * 0.62, { size: 20, color: '#ffbf7a', life: 0.5, vy: -30 });
          for (var k = 0; k < 3; k++) addPuff(cx + (rand() - 0.5) * R * 1.2, cy + R * 0.62 + rand() * 14, { vx: (rand() - 0.5) * 60, vy: -90 - rand() * 90, life: 0.5, size: 6 + rand() * 8, grow: 18, color: 'rgba(200,170,120,.35)', drag: 0.97 });
          addRing(cx + (rand() - 0.5) * R * 0.8, cy + R * 0.66, { color: '255,190,120', r0: 4, r1: 60, life: 0.3, width: 2.5 });
        }
        mod.wallSpark = 1; mod.sparkColor = '230,190,120'; mod.wallRest = 0.66;
        tiltVel += (rand() - 0.5) * 1.4;
      },
      draw: function (g, f) {
        var a = 1 - f.t / f.dur;
        g.save();
        var gl = g.createLinearGradient(0, GEO.cy + GEO.R * 0.3, 0, GEO.cy + GEO.R);
        gl.addColorStop(0, 'rgba(255,120,50,0)'); gl.addColorStop(1, 'rgba(255,120,50,' + (0.22 * a) + ')');
        g.fillStyle = gl; g.beginPath(); g.arc(GEO.cx, GEO.cy, GEO.R - 3, 0, TAU); g.fill();
        g.restore();
      }
    },
    /* ── 9) 🌌 무중력 우주! ─────────────────────────────────────── */
    {
      id: 'zeroG', group: 'mix', name: '🌌 무중력 우주!', dur: 1.8, snd: sndZeroG,
      start: function (f) {
        f.data.slam = false;
        for (var i = 0; i < balls.length; i++) {
          var b = balls[i]; if (b.state !== 'chamber') continue;
          b.vy = -(520 + rand() * 540) * f.str;
          b.vx = (rand() - 0.5) * 560 * f.str;
        }
      },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        if (f.t < 1.0) {
          mod.gmul = 0; mod.wallRest = 0.86; mod.ballRest = 0.95;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            b.spin += 2.4 * dt;
            b.vx += (rand() - 0.5) * 60 * dt;
            b.vy += (rand() - 0.5) * 60 * dt;
          }
          if (rand() < 0.25) addPart({ kind: 'spark', x: cx + (rand() - 0.5) * R * 1.7, y: cy + (rand() - 0.5) * R * 1.7, vx: 0, vy: 0, life: 0.4, size: 1.6, color: 'rgba(220,235,255,.8)', grav: 0, drag: 1 });
        } else {
          if (!f.data.slam) {
            f.data.slam = true;
            addShake(11);
            addText('쾅!', cx, cy + R * 0.55, { size: 26, color: '#dbe9ff', life: 0.6, vy: -34 });
            spawnSparks(cx, cy + R * 0.62, 16, '200,225,255', 480);
          }
          mod.gmul = f.t < 1.3 ? 3.0 : 1.45; mod.wallRest = 0.5; mod.wallSpark = 1; mod.sparkColor = '200,225,255';
        }
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        g.save();
        if (f.t < 1.05) {
          var gl = g.createLinearGradient(0, cy - R, 0, cy + R);
          gl.addColorStop(0, 'rgba(90,140,255,' + (0.16 * (1 - f.t / 1.05)) + ')'); gl.addColorStop(1, 'rgba(20,30,80,0)');
          g.fillStyle = gl; g.beginPath(); g.arc(cx, cy, R - 3, 0, TAU); g.fill();
        }
        var rnd = mulberry32(777 + Math.floor(f.t * 4));
        for (var i = 0; i < 12; i++) {
          var sx = cx + (rnd() - 0.5) * R * 1.6, sy = cy + (rnd() - 0.5) * R * 1.6, ss = 1 + rnd() * 2.6;
          g.fillStyle = 'rgba(230,240,255,' + (0.35 + rnd() * 0.5) + ')';
          g.beginPath(); g.arc(sx, sy, ss * 0.55, 0, TAU); g.fill();
          g.fillRect(sx - ss * 1.6, sy - 0.4, ss * 3.2, 0.8); g.fillRect(sx - 0.4, sy - ss * 1.6, 0.8, ss * 3.2);
        }
        g.restore();
      }
    },
    /* ── 10) 🌊 쓰나미 대파도! ──────────────────────────────────── */
    {
      id: 'tsunami', group: 'mix', name: '🌊 쓰나미 대파도!', dur: 1.65, snd: sndTsunami,
      start: function (f) { f.data.hitSet = {}; f.data.front = GEO.cx - GEO.R - 46; f.data.dropT = 0; f.data.boom = false; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        var u = clamp(f.t / 0.95, 0, 1);
        var front = (cx - R - 46) + (2 * R + 92) * u;
        f.data.front = front;
        if (f.t <= 1.0) {
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            if (b.x < front && !f.data.hitSet[b.n]) {
              f.data.hitSet[b.n] = 1;
              b.vx += 780 * f.str * (0.65 + rand() * 0.5);
              b.vy -= (360 + rand() * 430) * f.str;
            }
          }
          f.data.dropT -= dt;
          if (f.data.dropT <= 0) {
            f.data.dropT = 0.03;
            for (var k = 0; k < 2; k++) addPart({ kind: 'drop', x: front + (rand() - 0.5) * 26, y: cy + (rand() - 0.5) * R * 1.5, vx: 120 + rand() * 200, vy: -120 - rand() * 220, life: 0.45, size: 1.6 + rand() * 2.4, color: pick(['rgba(180,230,255,.9)', 'rgba(255,255,255,.9)', 'rgba(90,180,250,.9)']), grav: 700, drag: 0.99 });
          }
        } else if (!f.data.boom) {
          f.data.boom = true; addShake(7);
        }
        mod.wallSpark = 1; mod.wallRest = 0.82; mod.dropColor = '#9fdcff'; mod.sparkColor = '150,220,255';
      },
      draw: function (g, f) {
        if (f.t > 1.3) return;
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R, x = f.data.front;
        var fade = f.t <= 0.95 ? 1 : Math.max(0, 1 - (f.t - 0.95) / 0.35);
        g.save();
        g.beginPath(); g.arc(cx, cy, R - 4, 0, TAU); g.clip();
        g.globalAlpha = fade;
        g.beginPath();
        g.moveTo(x - 170, cy - R - 8);
        g.bezierCurveTo(x - 46, cy - R * 0.66, x + 30, cy - R * 0.25, x + 12, cy + R * 0.12);
        g.bezierCurveTo(x + 2, cy + R * 0.4, x - 26, cy + R * 0.8, x - 64, cy + R + 8);
        g.lineTo(x - 420, cy + R + 8); g.lineTo(x - 420, cy - R - 8); g.closePath();
        var wg = g.createLinearGradient(x - 130, cy - R, x + 20, cy + R);
        wg.addColorStop(0, 'rgba(130,215,255,.5)'); wg.addColorStop(0.5, 'rgba(48,130,235,.42)'); wg.addColorStop(1, 'rgba(20,70,170,.5)');
        g.fillStyle = wg; g.fill();
        g.strokeStyle = 'rgba(225,248,255,.85)'; g.lineWidth = 3.5; g.stroke();
        /* 거품 포말 */
        for (var k = 0; k < 9; k++) {
          var yy = cy - R * 0.86 + (k / 8) * R * 1.72;
          var fo = Math.sin((f.t * 8) + k * 1.3) * 6;
          g.beginPath(); g.arc(x + 12 + Math.sin(k * 0.9) * 14 + fo, yy, 4 + (k % 3) * 2.4, 0, TAU);
          g.fillStyle = 'rgba(240,252,255,.8)'; g.fill();
        }
        g.restore();
      }
    },
    /* ── 11) 🚀 우주선 레이저 폭격! ─────────────────────────────── */
    {
      id: 'laser', group: 'mix', name: '🚀 우주선 레이저 폭격!', dur: 1.4, snd: sndLaser,
      start: function (f) {
        f.data.times = [0.1, 0.27, 0.44];
        f.data.beams = [];
        f.data.shots = f.data.times.map(function () { return { pt: randDomePt(0.06, 0.72), done: false }; });
      },
      update: function (f, dt) {
        var cx = GEO.cx, R = GEO.R;
        for (var i = f.data.beams.length - 1; i >= 0; i--) { f.data.beams[i].life -= dt; if (f.data.beams[i].life <= 0) f.data.beams.splice(i, 1); }
        var sx = cx - R - 56 + (2 * R + 112) * clamp(f.t / 0.78, 0, 1);
        for (var s = 0; s < f.data.shots.length; s++) {
          var sh = f.data.shots[s];
          if (!sh.done && f.t >= f.data.times[s]) {
            sh.done = true;
            var pt = sh.pt;
            f.data.beams.push({ x1: sx, y1: 15, x2: pt.x, y2: pt.y, life: 0.19 });
            for (var bi = 0; bi < balls.length; bi++) {
              var b = balls[bi]; if (b.state !== 'chamber') continue;
              var dx = b.x - pt.x, dy = b.y - pt.y, d = Math.sqrt(dx * dx + dy * dy) + 1;
              var fall = clamp(1 - d / (GEO.R * 1.3), 0.15, 1), F = 1180 * f.str * fall;
              b.vx += (dx / d) * F + (rand() - 0.5) * 240;
              b.vy += (dy / d) * F - 130 * fall;
            }
            addRing(pt.x, pt.y, { color: '255,150,235', r0: 5, r1: 110, life: 0.32, width: 3.5 });
            spawnSparks(pt.x, pt.y, 18, '255,130,225', 760);
            addShake(8); setFlash(0.2, '255,205,250');
            addText('PEW!', pt.x, pt.y - 18, { size: 18, color: '#ffc0f2', life: 0.5, vy: -30 });
          }
        }
        mod.wallSpark = 1; mod.wallRest = 0.78; mod.sparkColor = '255,140,235';
      },
      draw: function (g, f) {
        var cx = GEO.cx, R = GEO.R, sx = cx - R - 56 + (2 * R + 112) * clamp(f.t / 0.78, 0, 1), sy = 15;
        if (f.t < 0.95) {
          g.save(); g.globalAlpha = f.t > 0.8 ? Math.max(0, 1 - (f.t - 0.8) / 0.15) : 1;
          /* 추진 불꽃 */
          var fg = g.createLinearGradient(sx - 26, 0, sx - 8, 0); fg.addColorStop(0, 'rgba(120,220,255,0)'); fg.addColorStop(1, 'rgba(150,235,255,.9)');
          g.fillStyle = fg; g.beginPath(); g.moveTo(sx - 30, sy); g.lineTo(sx - 9, sy - 4); g.lineTo(sx - 9, sy + 4); g.closePath(); g.fill();
          /* 기체 실루엣 */
          var sg = g.createLinearGradient(0, sy - 9, 0, sy + 9); sg.addColorStop(0, '#ffffff'); sg.addColorStop(.5, '#b9c6e0'); sg.addColorStop(1, '#5c6a86');
          g.fillStyle = sg;
          g.beginPath(); g.moveTo(sx + 24, sy); g.lineTo(sx - 2, sy - 8); g.lineTo(sx - 16, sy - 8); g.lineTo(sx - 10, sy); g.lineTo(sx - 16, sy + 8); g.lineTo(sx - 2, sy + 8); g.closePath(); g.fill();
          g.strokeStyle = 'rgba(0,0,0,.5)'; g.lineWidth = 1.2; g.stroke();
          g.beginPath(); g.arc(sx + 8, sy - 1, 2.4, 0, TAU); g.fillStyle = '#69c8f2'; g.fill();
          g.restore();
        }
        for (var k = 0; k < f.data.beams.length; k++) {
          var bm = f.data.beams[k], a = clamp(bm.life / 0.19, 0, 1);
          g.save(); g.lineCap = 'round';
          g.beginPath(); g.moveTo(bm.x1, bm.y1); g.lineTo(bm.x2, bm.y2);
          g.strokeStyle = 'rgba(255,70,220,' + (0.42 * a) + ')'; g.lineWidth = 12; g.stroke();
          g.strokeStyle = 'rgba(255,140,240,' + (0.85 * a) + ')'; g.lineWidth = 5; g.stroke();
          g.strokeStyle = 'rgba(255,240,255,' + a + ')'; g.lineWidth = 2; g.stroke();
          var ig = g.createRadialGradient(bm.x2, bm.y2, 2, bm.x2, bm.y2, 30 * a + 6);
          ig.addColorStop(0, 'rgba(255,245,255,' + a + ')'); ig.addColorStop(0.5, 'rgba(255,120,235,' + (0.6 * a) + ')'); ig.addColorStop(1, 'rgba(255,70,220,0)');
          g.fillStyle = ig; g.beginPath(); g.arc(bm.x2, bm.y2, 30 * a + 6, 0, TAU); g.fill();
          g.restore();
        }
      }
    },
    /* ── 12) 🐾 냥냥펀치! ───────────────────────────────────────── */
    {
      id: 'nyan', group: 'mix', name: '🐾 냥냥펀치!', dur: 1.4, snd: sndNyan,
      start: function (f) {
        f.data.hits = [];
        for (var i = 0; i < 5; i++) f.data.hits.push({ t: 0.05 + i * 0.12, done: false, pt: randDomePt(0.15, 0.72) });
      },
      update: function (f, dt) {
        for (var h = 0; h < f.data.hits.length; h++) {
          var hi = f.data.hits[h];
          if (!hi.done && f.t >= hi.t) {
            hi.done = true;
            var pt = hi.pt;
            for (var i = 0; i < balls.length; i++) {
              var b = balls[i]; if (b.state !== 'chamber') continue;
              var dx = b.x - pt.x, dy = b.y - pt.y, d = Math.sqrt(dx * dx + dy * dy) + 1;
              var fall = clamp(1.1 - d / (GEO.R * 1.15), 0.15, 1.1), F = 520 * f.str * fall;
              b.vx += (dx / d) * F + (rand() - 0.5) * 100;
              b.vy += (dy / d) * F - (150 + rand() * 120) * f.str * fall;
            }
            addRing(pt.x, pt.y, { color: '255,170,215', r0: 4, r1: 86, life: 0.3, width: 3 });
            addPart({ kind: 'paw', x: pt.x, y: pt.y, vx: 0, vy: -24, life: 0.32, size: 17, rot: (rand() - 0.5) * 0.8, vr: 1.4, color: 'rgba(255,150,205,.95)', drag: 0.98, grav: 0 });
            for (var k = 0; k < 4; k++) addPart({ kind: 'heart', x: pt.x + (rand() - 0.5) * 26, y: pt.y + (rand() - 0.5) * 20, vx: (rand() - 0.5) * 180, vy: -80 - rand() * 160, life: 0.55 + rand() * 0.3, size: 4.5 + rand() * 3, rot: (rand() - 0.5) * 0.8, vr: (rand() - 0.5) * 4, color: pick(['rgba(255,150,205,.95)', 'rgba(255,196,225,.95)', 'rgba(255,120,190,.9)']), drag: 0.97, grav: 220 });
            addShake(5); tiltVel += (rand() < 0.5 ? -1 : 1) * 0.6;
            addText(pick(['탁!', '냥!', '야옹~']), pt.x, pt.y - 22, { size: 17, color: '#ffd0e8', life: 0.45, vy: -30 });
          }
        }
        mod.wallSpark = 1; mod.sparkColor = '255,170,215'; mod.wallRest = 0.84;
      }
    },
    /* ── 13) 🦟 모기 윙~ (하찮은 병맛) ──────────────────────────── */
    {
      id: 'mozzie', group: 'mix', name: '🦟 모기 윙~', sub: '…아무 일 없었다', dur: 1.4, snd: sndMozzie,
      start: function (f) { f.data.nudged = 0; f.data.lastNudge = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        var u = clamp(f.t / 1.25, 0, 1);
        var mx = cx - R - 26 + (2 * R + 52) * u;
        var my = cy - R * 0.28 + Math.sin(f.t * 30) * 12 + Math.sin(f.t * 9) * 22;
        f.data.mx = mx; f.data.my = my;
        if (f.t > 0.35 && f.t < 1.15 && f.data.nudged < 2 && f.t - f.data.lastNudge > 0.34) {
          /* 가장 가까운 공 1개 살짝 움찔 */
          var best = null, bd = 1e9;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = b.x - mx, dy = b.y - my, d = dx * dx + dy * dy;
            if (d < bd) { bd = d; best = b; }
          }
          if (best) {
            f.data.nudged++; f.data.lastNudge = f.t;
            best.vx += (rand() < 0.5 ? -1 : 1) * (45 + rand() * 70);
            best.vy -= 35 + rand() * 55;
            addRing(best.x, best.y, { color: '220,230,245', r0: 6, r1: 26, life: 0.3, width: 1.6 });
            addText('?', best.x + 10, best.y - 18, { size: 13, color: '#dfe6f3', life: 0.5, vy: -22 });
          }
        }
        mod.wallSpark = 0;
      },
      draw: function (g, f) {
        if (f.t > 1.3 || f.data.mx == null) return;
        var x = f.data.mx, y = f.data.my;
        g.save(); g.translate(x, y); g.rotate(-0.18 + Math.sin(f.t * 30) * 0.25);
        g.globalAlpha = 0.95;
        /* 몸통 */
        g.fillStyle = '#1c2230';
        g.beginPath(); g.ellipse(0, 0, 5.2, 2.2, 0, 0, TAU); g.fill();
        g.beginPath(); g.arc(4.6, 0, 1.9, 0, TAU); g.fill();
        /* 바늘 */
        g.strokeStyle = '#1c2230'; g.lineWidth = 1.1; g.beginPath(); g.moveTo(6.2, 0); g.lineTo(11.5, 0.4); g.stroke();
        /* 날개 (파닥파닥) */
        var wf = Math.sin(f.t * 90) * 0.5;
        g.fillStyle = 'rgba(210,228,255,.55)';
        g.save(); g.rotate(-0.55 + wf); g.beginPath(); g.ellipse(-1, -4.4, 5.4, 1.7, 0, 0, TAU); g.fill(); g.restore();
        g.save(); g.rotate(0.4 - wf); g.beginPath(); g.ellipse(-1, 3.6, 4.6, 1.5, 0, 0, TAU); g.fill(); g.restore();
        g.restore();
      }
    },
    /* ── 14) 🐥 삐약이 부리 콕! (하찮은 병맛) ──────────────────── */
    {
      id: 'chick', group: 'mix', name: '🐥 삐약이 부리 콕!', sub: '삐약!', dur: 1.35, snd: sndChick,
      start: function (f) {
        f.data.peck = { t: 0.4, done: false };
        var R = GEO.R, cx = GEO.cx, cy = GEO.cy;
        f.data.rim = [
          { x: cx + Math.cos(-2.72) * R, y: cy + Math.sin(-2.72) * R },
          { x: cx + Math.cos(-2.42) * R, y: cy + Math.sin(-2.42) * R },
          { x: cx + Math.cos(-2.08) * R, y: cy + Math.sin(-2.08) * R },
          { x: cx + Math.cos(-1.75) * R, y: cy + Math.sin(-1.75) * R }
        ];
      },
      update: function (f, dt) {
        var d = f.data, R = GEO.R, cx = GEO.cx, cy = GEO.cy;
        if (!d.peck.done && f.t >= d.peck.t) {
          d.peck.done = true;
          var pB = d.rim[1];
          var inx = cx - pB.x, iny = cy - pB.y, il = Math.sqrt(inx * inx + iny * iny) || 1;
          var tx = pB.x + (inx / il) * 34, ty = pB.y + (iny / il) * 34;
          d.tx = tx; d.ty = ty;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = b.x - tx, dy = b.y - ty, dd = Math.sqrt(dx * dx + dy * dy) + 1;
            if (dd > R * 0.62) continue;
            var fall = clamp(1 - dd / (R * 0.62), 0.2, 1), F = 230 * f.str * fall;
            b.vx += (dx / dd) * F + (inx / il) * 60 * fall;
            b.vy += (dy / dd) * F - 70 * fall;
          }
          addRing(tx, ty, { color: '255,231,140', r0: 4, r1: 64, life: 0.3, width: 2.4 });
          for (var k = 0; k < 6; k++) addPart({ kind: 'confetti', x: tx, y: ty, vx: (rand() - 0.5) * 190, vy: -50 - rand() * 150, life: 0.5, size: 2.6 + rand() * 2, rot: rand() * TAU, vr: (rand() - 0.5) * 10, color: '#ffe27a', grav: 420, drag: 0.99 });
          addText('삐약!', tx, ty - 16, { size: 16, color: '#ffe78a', life: 0.6, vy: -28 });
        }
        mod.noSpark = true; mod.wallSpark = 0;
      },
      draw: function (g, f) {
        var d = f.data, t = f.t, rim = d.rim;
        var pos = null, bob = 0, peck = 0;
        if (t < 0.3) { var u = t / 0.3, e = u * u * (3 - 2 * u); pos = { x: rim[0].x + (rim[1].x - rim[0].x) * e, y: rim[0].y + (rim[1].y - rim[0].y) * e }; bob = Math.abs(Math.sin(u * Math.PI * 2)) * 14; }
        else if (t < 0.52) { pos = { x: rim[1].x, y: rim[1].y }; peck = Math.sin(clamp((t - 0.3) / 0.22, 0, 1) * Math.PI); }
        else if (t < 1.25) { var u2 = (t - 0.52) / 0.73, e2 = u2 * u2 * (3 - 2 * u2); var x3 = rim[3].x + (GEO.cx + GEO.R + 40 - rim[3].x) * e2, y3 = rim[3].y - 30 * e2; pos = { x: x3, y: y3 }; bob = Math.abs(Math.sin(u2 * Math.PI * 3)) * 10; }
        else return;
        if (!pos) return;
        var cx = GEO.cx, cy = GEO.cy;
        var ang = Math.atan2(cy - pos.y, cx - pos.x);
        g.save();
        g.translate(pos.x, pos.y - 8 - bob);
        g.rotate(ang + Math.PI * 0 + (peck ? 0.55 * peck : 0));
        g.globalAlpha = t > 1.1 ? Math.max(0, 1 - (t - 1.1) / 0.15) : 1;
        /* 몸통 */
        var bg = g.createRadialGradient(-4, -4, 1, 0, 0, 15);
        bg.addColorStop(0, '#fff3a8'); bg.addColorStop(.6, '#ffd84a'); bg.addColorStop(1, '#e0a51f');
        g.beginPath(); g.arc(0, 0, 13, 0, TAU); g.fillStyle = bg; g.fill(); g.strokeStyle = 'rgba(90,55,0,.55)'; g.lineWidth = 1.4; g.stroke();
        /* 날개 */
        g.beginPath(); g.ellipse(-4, 2, 6.5, 4.2, 0.35, 0, TAU); g.fillStyle = '#f2c334'; g.fill(); g.strokeStyle = 'rgba(90,55,0,.45)'; g.lineWidth = 1; g.stroke();
        /* 눈 */
        g.beginPath(); g.arc(4.5, -4, 2, 0, TAU); g.fillStyle = '#1a1306'; g.fill();
        g.beginPath(); g.arc(5.2, -4.7, 0.7, 0, TAU); g.fillStyle = '#fff'; g.fill();
        /* 부리 */
        g.beginPath(); g.moveTo(11, -1); g.lineTo(19, 1.6); g.lineTo(11, 4); g.closePath(); g.fillStyle = '#ff8a2a'; g.fill(); g.strokeStyle = 'rgba(110,40,0,.55)'; g.lineWidth = 1; g.stroke();
        /* 볼터치 */
        g.beginPath(); g.arc(4, 2.2, 2.6, 0, TAU); g.fillStyle = 'rgba(255,130,130,.55)'; g.fill();
        g.restore();
      }
    },
    /* ── 15) 🙏 간절히 기도하기 (기운 받기) ─────────────────────── */
    {
      id: 'pray', group: 'aura', name: '🙏 간절히 기도하기!', aura: { label: '간절한 기도 🙏', pct: '+100%' }, dur: 2.1, snd: sndPray,
      start: function (f) { f.data.dustT = 0; f.data.done = false; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        if (f.t < 1.75) {
          mod.gmul = 0.04; mod.wallRest = 0.7;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = b.x - cx, dy = b.y - cy, d = Math.sqrt(dx * dx + dy * dy) + 1;
            b.vy -= 92 * dt;   /* 경건하게 살짝 떠오름 */
            b.vx += ((-dy / d) * 250 + (dx / d) * -40) * dt;
            b.vy += ((dx / d) * 250 + (dy / d) * -40) * dt;
          }
          f.data.dustT -= dt;
          if (f.data.dustT <= 0) {
            f.data.dustT = 0.045;
            addPart({ kind: 'spark', x: cx + (rand() - 0.5) * R * 1.5, y: cy - R * 0.9 + rand() * R * 1.6, vx: (rand() - 0.5) * 30, vy: 60 + rand() * 90, life: 0.9, size: 1.4 + rand() * 1.8, color: pick(['rgba(255,236,170,.9)', 'rgba(255,255,255,.85)', 'rgba(255,214,110,.85)']), grav: 20, drag: 0.99 });
          }
        } else { mod.gmul = 1.2; }
        mod.wallSpark = 0;
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R, t = f.t;
        var fade = t < 1.75 ? Math.min(1, t / 0.25) : Math.max(0, 1 - (t - 1.75) / 0.35);
        g.save();
        g.beginPath(); g.arc(cx, cy, R - 4, 0, TAU); g.clip();
        /* 황금 후광 빛줄기 */
        var ox = cx, oy = cy - R * 0.98;
        for (var k = 0; k < 11; k++) {
          var a = -Math.PI / 2 + (k - 5) * 0.215 + Math.sin(t * 2.4 + k) * 0.03;
          var len = R * 2.0;
          g.beginPath(); g.moveTo(ox, oy);
          g.lineTo(ox + Math.cos(a - 0.05) * len, oy + Math.sin(a - 0.05) * len);
          g.lineTo(ox + Math.cos(a + 0.05) * len, oy + Math.sin(a + 0.05) * len);
          g.closePath();
          var lg = g.createLinearGradient(ox, oy, ox + Math.cos(a) * R * 1.8, oy + Math.sin(a) * R * 1.8);
          lg.addColorStop(0, 'rgba(255,240,190,' + (0.62 * fade) + ')'); lg.addColorStop(0.55, 'rgba(255,224,140,' + (0.26 * fade) + ')'); lg.addColorStop(1, 'rgba(255,214,110,0)');
          g.fillStyle = lg; g.fill();
        }
        /* 상단 후광 원 */
        var hg = g.createRadialGradient(ox, oy + 10, 2, ox, oy + 10, R * 0.9);
        hg.addColorStop(0, 'rgba(255,248,220,' + (0.6 * fade) + ')'); hg.addColorStop(0.4, 'rgba(255,220,130,' + (0.22 * fade) + ')'); hg.addColorStop(1, 'rgba(255,214,110,0)');
        g.fillStyle = hg; g.beginPath(); g.arc(ox, oy + 10, R * 0.9, 0, TAU); g.fill();
        g.restore();
      }
    },
    /* ── 16) 🐷 황금 돼지꿈 (기운 받기) ────────────────────────── */
    {
      id: 'piggy', group: 'aura', name: '🐷 황금 돼지꿈!', aura: { label: '황금 돼지꿈 🐷', pct: '+100%' }, dur: 2.1, snd: sndPiggy,
      start: function (f) { f.data.coins = []; f.data.spawnT = 0; f.data.pulseT = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        /* 금화 비 */
        f.data.spawnT -= dt;
        if (f.data.spawnT <= 0 && f.t < 1.5) {
          f.data.spawnT = 0.045;
          f.data.coins.push({ x: cx + (rand() - 0.5) * R * 1.7, y: cy - R + rand() * 20, vy: 130 + rand() * 170, rot: rand() * TAU, vr: (rand() - 0.5) * 9, r: 6 + rand() * 5, life: 1.5 });
        }
        for (var i = f.data.coins.length - 1; i >= 0; i--) {
          var c = f.data.coins[i];
          c.y += c.vy * dt; c.vy += 260 * dt; c.rot += c.vr * dt; c.life -= dt;
          if (c.life <= 0 || c.y > cy + R + 20) f.data.coins.splice(i, 1);
        }
        /* 행운에 퉁퉁 */
        f.data.pulseT -= dt;
        if (f.data.pulseT <= 0 && f.t < 1.5) {
          f.data.pulseT = 0.16;
          for (var k = 0; k < 7; k++) { var b = balls[rndInt(45)]; if (b.state === 'chamber') { b.vy -= 230 + rand() * 260; b.vx += (rand() - 0.5) * 220; } }
        }
        mod.wallSpark = 1; mod.sparkColor = '255,224,120'; mod.wallRest = 0.76;
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R, t = f.t;
        var fade = t < 1.8 ? 1 : Math.max(0, 1 - (t - 1.8) / 0.3);
        /* 금화 */
        for (var i = 0; i < f.data.coins.length; i++) {
          var c = f.data.coins[i];
          g.save(); g.globalAlpha = Math.min(1, c.life * 2) * fade;
          g.translate(c.x, c.y); g.rotate(c.rot);
          g.beginPath(); g.ellipse(0, 0, c.r, c.r * (0.72 + 0.28 * Math.abs(Math.cos(c.rot))), 0, 0, TAU);
          var cg = g.createRadialGradient(-c.r * 0.3, -c.r * 0.3, 1, 0, 0, c.r);
          cg.addColorStop(0, '#fff6c4'); cg.addColorStop(.55, '#f5c451'); cg.addColorStop(1, '#b07a16');
          g.fillStyle = cg; g.fill(); g.strokeStyle = 'rgba(90,55,0,.65)'; g.lineWidth = 1.2; g.stroke();
          g.beginPath(); g.arc(0, 0, c.r * 0.52, 0, TAU); g.strokeStyle = 'rgba(120,75,0,.55)'; g.lineWidth = 1; g.stroke();
          g.restore();
        }
        /* 황금 돼지 실루엣 (상단 중앙) */
        g.save(); g.globalAlpha = fade;
        g.translate(cx, cy - R * 0.62 + Math.sin(t * 4.2) * 6);
        g.save(); g.rotate(Math.sin(t * 2.6) * 0.06);
        var pg = g.createRadialGradient(-12, -14, 3, 0, 0, 46);
        pg.addColorStop(0, '#fff6c6'); pg.addColorStop(.5, '#f7ca55'); pg.addColorStop(1, '#a06c14');
        g.fillStyle = pg; g.strokeStyle = 'rgba(70,42,0,.7)'; g.lineWidth = 2;
        /* 몸통 */
        g.beginPath(); g.ellipse(-4, 4, 30, 21, 0, 0, TAU); g.fill(); g.stroke();
        /* 머리 */
        g.beginPath(); g.arc(24, -2, 16, 0, TAU); g.fill(); g.stroke();
        /* 귀 */
        g.beginPath(); g.moveTo(14, -14); g.lineTo(12, -27); g.lineTo(24, -17); g.closePath(); g.fill(); g.stroke();
        g.beginPath(); g.moveTo(28, -15); g.lineTo(36, -25); g.lineTo(37, -12); g.closePath(); g.fill(); g.stroke();
        /* 주둥이 */
        g.beginPath(); g.ellipse(39, 2, 7, 5.5, 0, 0, TAU); g.fillStyle = '#ffd98a'; g.fill(); g.stroke();
        g.fillStyle = 'rgba(90,55,0,.8)'; g.beginPath(); g.arc(37, 2, 1.2, 0, TAU); g.fill(); g.beginPath(); g.arc(41, 2, 1.2, 0, TAU); g.fill();
        /* 눈 */
        g.fillStyle = '#2a1a04'; g.beginPath(); g.arc(22, -6, 2.1, 0, TAU); g.fill();
        g.fillStyle = '#fff'; g.beginPath(); g.arc(22.7, -6.7, 0.8, 0, TAU); g.fill();
        /* 다리 */
        g.fillStyle = pg;
        roundRect(g, -22, 18, 9, 12, 3); g.fill(); g.stroke();
        roundRect(g, 6, 18, 9, 12, 3); g.fill(); g.stroke();
        /* 꼬리 (나선) */
        g.beginPath(); g.arc(-36, -2, 5, 0.4, Math.PI * 1.7); g.strokeStyle = '#f7ca55'; g.lineWidth = 3; g.stroke();
        /* 반짝임 */
        g.fillStyle = 'rgba(255,255,255,.9)';
        var sp = (t * 2.2) % 1;
        g.beginPath(); g.arc(8, -18, 2.2 + sp * 1.6, 0, TAU); g.fill();
        g.restore(); g.restore();
      }
    },
    /* ── 17) 💩 황금 똥꿈 (기운 받기) ──────────────────────────── */
    {
      id: 'poo', group: 'aura', name: '💩 황금 똥꿈!', aura: { label: '황금 똥꿈 💩', pct: '+200%' }, dur: 2.0, snd: sndPoo,
      start: function (f) { f.data.spT = 0; f.data.pulseT = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        f.data.spT -= dt;
        if (f.data.spT <= 0 && f.t < 1.5) {
          f.data.spT = 0.05;
          addPart({ kind: 'spark', x: cx + (rand() - 0.5) * R * 1.3, y: cy + (rand() - 0.5) * R * 1.3, vx: (rand() - 0.5) * 40, vy: -30 - rand() * 50, life: 0.6, size: 1.6 + rand() * 1.6, color: pick(['rgba(255,224,120,.95)', 'rgba(255,246,200,.95)']), grav: 0, drag: 0.99 });
        }
        f.data.pulseT -= dt;
        if (f.data.pulseT <= 0 && f.t < 1.4) {
          f.data.pulseT = 0.22;
          for (var k = 0; k < 5; k++) { var b = balls[rndInt(45)]; if (b.state === 'chamber') { b.vy -= 170 + rand() * 190; b.vx += (rand() - 0.5) * 190; } }
        }
        mod.wallSpark = 1; mod.sparkColor = '255,214,110'; mod.wallRest = 0.76;
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R, t = f.t;
        var fade = t < 1.7 ? Math.min(1, t / 0.18) : Math.max(0, 1 - (t - 1.7) / 0.3);
        g.save(); g.globalAlpha = fade;
        var gl = g.createRadialGradient(cx, cy - R * 0.1, 4, cx, cy - R * 0.1, R * 0.7);
        gl.addColorStop(0, 'rgba(255,214,110,.28)'); gl.addColorStop(1, 'rgba(255,214,110,0)');
        g.fillStyle = gl; g.beginPath(); g.arc(cx, cy - R * 0.1, R * 0.7, 0, TAU); g.fill();
        g.translate(cx, cy - R * 0.12 + Math.sin(t * 4.6) * 7);
        g.rotate(Math.sin(t * 3) * 0.08);
        var pg = g.createRadialGradient(-8, -14, 2, 0, 0, 44);
        pg.addColorStop(0, '#fff6c6'); pg.addColorStop(.45, '#f7ca55'); pg.addColorStop(1, '#9a6410');
        g.fillStyle = pg; g.strokeStyle = 'rgba(70,42,0,.72)'; g.lineWidth = 2.2;
        /* 3단 소프트아이스 실루엣 */
        g.beginPath(); g.ellipse(0, 16, 30, 14, 0, 0, TAU); g.fill(); g.stroke();
        g.beginPath(); g.ellipse(0, -2, 22, 12.5, 0, 0, TAU); g.fill(); g.stroke();
        g.beginPath(); g.ellipse(0, -17, 13.5, 10, 0, 0, TAU); g.fill(); g.stroke();
        g.beginPath(); g.moveTo(-2, -26); g.quadraticCurveTo(8, -36, 14, -30); g.quadraticCurveTo(8, -30, 6, -25); g.closePath(); g.fill(); g.stroke();
        /* 눈·입 */
        g.fillStyle = '#2a1a04';
        g.beginPath(); g.arc(-6, -17, 2, 0, TAU); g.fill(); g.beginPath(); g.arc(6, -17, 2, 0, TAU); g.fill();
        g.beginPath(); g.arc(0, -10, 4.5, 0.15 * Math.PI, 0.85 * Math.PI); g.strokeStyle = '#2a1a04'; g.lineWidth = 1.8; g.stroke();
        /* 반짝임 별 */
        var sp = (t * 2.4) % 1;
        g.fillStyle = 'rgba(255,255,255,.95)';
        g.beginPath(); g.arc(-20, -24, 2.4 + sp * 1.6, 0, TAU); g.fill();
        g.beginPath(); g.arc(24, 8, 1.8 + (1 - sp) * 1.6, 0, TAU); g.fill();
        g.restore();
      }
    },
    /* ── 18) 🔥 불기둥 떡상 (기운 받기) ─────────────────────────── */
    {
      id: 'bull', group: 'aura', name: '🔥 불기둥 떡상!', aura: { label: '불기둥 떡상 🔥', pct: '+300%' }, dur: 1.9, snd: sndBull,
      start: function (f) { f.data.pulseT = 0; f.data.count = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        f.data.pulseT -= dt;
        if (f.data.pulseT <= 0 && f.t < 1.05) {
          f.data.pulseT = 0.11; f.data.count++;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            b.vy -= (560 + rand() * 460) * f.str;
            b.vx += (rand() - 0.5) * 260;
          }
          addShake(8);
          addPuff(cx + (rand() - 0.5) * 30, cy + R * 0.6, { vx: (rand() - 0.5) * 60, vy: -260 - rand() * 200, life: 0.6, size: 14 + rand() * 12, grow: 30, color: pick(['rgba(255,120,60,.5)', 'rgba(255,180,80,.55)', 'rgba(255,220,140,.5)']), drag: 0.98 });
        }
        mod.wallRest = 0.7; mod.wallSpark = 1; mod.sparkColor = '255,150,80';
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R, t = f.t;
        var fade = t < 1.55 ? 1 : Math.max(0, 1 - (t - 1.55) / 0.32);
        g.save();
        g.beginPath(); g.arc(cx, cy, R - 4, 0, TAU); g.clip();
        g.globalAlpha = fade;
        /* 장대양봉 캔들 (아래→위로 솟음) */
        var rise = clamp(t / 0.7, 0, 1), e = 1 - Math.pow(1 - rise, 3);
        var topY = cy + R * 0.5 - (R * 1.52) * e, botY = cy + R * 0.72;
        var cw = 30;
        /* 꼬리(심지) */
        g.strokeStyle = 'rgba(255,90,80,.95)'; g.lineWidth = 4; g.lineCap = 'round';
        g.beginPath(); g.moveTo(cx, botY); g.lineTo(cx, Math.min(botY, topY + 50)); g.stroke();
        var cg = g.createLinearGradient(cx - cw, 0, cx + cw, 0);
        cg.addColorStop(0, '#ff9a8a'); cg.addColorStop(.5, '#ff4a4a'); cg.addColorStop(1, '#c41f2a');
        roundRect(g, cx - cw / 2, topY, cw, botY - topY, 7); g.fillStyle = cg; g.fill();
        g.strokeStyle = 'rgba(90,10,14,.7)'; g.lineWidth = 2; g.stroke();
        roundRect(g, cx - cw / 2 + 4, topY + 5, 6, Math.max(0, botY - topY - 12), 3); g.fillStyle = 'rgba(255,255,255,.38)'; g.fill();
        /* 화염 글로우 */
        var fgl = g.createLinearGradient(0, cy + R, 0, cy - R);
        fgl.addColorStop(0, 'rgba(255,110,50,.4)'); fgl.addColorStop(0.6, 'rgba(255,170,70,.16)'); fgl.addColorStop(1, 'rgba(255,200,90,0)');
        g.fillStyle = fgl; g.fillRect(cx - R, cy - R, R * 2, R * 2);
        g.restore();
        if (f.t < 0.95) addText('떡상!!', cx, cy - R * 0.55, { size: 30, color: '#ffd9a0', life: 0.7, vy: -26 });
      }
    },
    /* ── 19) 🧿 조상님 현몽 (기운 받기) ────────────────────────── */
    {
      id: 'ancestor', group: 'aura', name: '🧿 조상님 현몽!', aura: { label: '조상님 현몽 🧿', pct: '+777%' }, dur: 2.1, snd: sndAncestor,
      start: function (f) { f.data.clouds = []; for (var i = 0; i < 8; i++) f.data.clouds.push({ a: rand() * TAU, r: 0.35 + rand() * 0.55, sp: 0.4 + rand() * 0.6, s: 16 + rand() * 14 }); f.data.moteT = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        if (f.t < 1.8) {
          mod.gmul = 0.16; mod.wallRest = 0.7;
          for (var i = 0; i < balls.length; i++) {
            var b = balls[i]; if (b.state !== 'chamber') continue;
            var dx = b.x - cx, dy = b.y - cy, d = Math.sqrt(dx * dx + dy * dy) + 1;
            b.vy -= 20 * dt;
            b.vx += ((-dy / d) * 300 + (dx / d) * -60) * dt;
            b.vy += ((dx / d) * 300 + (dy / d) * -60) * dt;
          }
          f.data.moteT -= dt;
          if (f.data.moteT <= 0) {
            f.data.moteT = 0.06;
            addPart({ kind: 'spark', x: cx + (rand() - 0.5) * R * 1.6, y: cy + (rand() - 0.5) * R * 1.6, vx: (rand() - 0.5) * 60, vy: -40 - rand() * 60, life: 0.8, size: 1.5 + rand() * 1.5, color: 'rgba(190,215,255,.85)', grav: 0, drag: 0.98 });
          }
        } else mod.gmul = 1.15;
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R, t = f.t;
        var fade = t < 1.8 ? Math.min(1, t / 0.3) : Math.max(0, 1 - (t - 1.8) / 0.3);
        g.save();
        g.beginPath(); g.arc(cx, cy, R - 4, 0, TAU); g.clip();
        g.globalAlpha = fade;
        /* 신비 구름 */
        for (var i = 0; i < f.data.clouds.length; i++) {
          var c = f.data.clouds[i], a = c.a + t * c.sp;
          var x = cx + Math.cos(a) * R * c.r, y = cy + Math.sin(a) * R * c.r * 0.72 - (t * 12);
          var cg = g.createRadialGradient(x, y, 2, x, y, c.s * 1.6);
          cg.addColorStop(0, 'rgba(200,220,255,.4)'); cg.addColorStop(0.6, 'rgba(150,180,240,.18)'); cg.addColorStop(1, 'rgba(120,150,220,0)');
          g.fillStyle = cg; g.beginPath(); g.arc(x, y, c.s * 1.6, 0, TAU); g.fill();
        }
        /* 부채 (펄럭) */
        g.save();
        g.translate(cx, cy - R * 0.22 + Math.sin(t * 3.6) * 5);
        g.rotate(Math.sin(t * 5.2) * 0.24);
        g.fillStyle = 'rgba(245,196,81,.28)'; g.strokeStyle = 'rgba(255,231,176,.85)'; g.lineWidth = 2;
        g.beginPath(); g.moveTo(0, 26); g.arc(0, 26, 58, -Math.PI * 0.82, -Math.PI * 0.18); g.closePath(); g.fill(); g.stroke();
        for (var k = 0; k <= 6; k++) {
          var aa = -Math.PI * 0.82 + (k / 6) * Math.PI * 0.64;
          g.beginPath(); g.moveTo(0, 26); g.lineTo(Math.cos(aa) * 56, 26 + Math.sin(aa) * 56); g.strokeStyle = 'rgba(255,231,176,.55)'; g.lineWidth = 1.2; g.stroke();
        }
        g.beginPath(); g.arc(0, 26, 5, 0, TAU); g.fillStyle = '#f5c451'; g.fill();
        g.restore();
        /* 신비의 눈 (🧿) */
        g.save(); g.globalAlpha = fade * 0.9;
        g.translate(cx, cy - R * 0.72);
        var eg = g.createRadialGradient(0, 0, 2, 0, 0, 22);
        eg.addColorStop(0, 'rgba(220,240,255,.9)'); eg.addColorStop(.5, 'rgba(90,140,255,.55)'); eg.addColorStop(1, 'rgba(40,70,200,0)');
        g.fillStyle = eg; g.beginPath(); g.arc(0, 0, 22, 0, TAU); g.fill();
        g.beginPath(); g.ellipse(0, 0, 9, 5.5, 0, 0, TAU); g.fillStyle = '#eaf4ff'; g.fill(); g.strokeStyle = '#2a4fd0'; g.lineWidth = 1.6; g.stroke();
        g.beginPath(); g.arc(0, 0, 3, 0, TAU); g.fillStyle = '#1e3aa8'; g.fill();
        g.restore();
        g.restore();
      }
    },
    /* ── 20) 🍀 네잎클로버 폭풍 (기운 받기) ────────────────────── */
    {
      id: 'clover', group: 'aura', name: '🍀 네잎클로버 폭풍!', aura: { label: '네잎클로버 🍀', pct: '+400%' }, dur: 2.0, snd: sndClover,
      start: function (f) { f.data.leaves = []; f.data.spawnT = 0; },
      update: function (f, dt) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        f.data.spawnT -= dt;
        if (f.data.spawnT <= 0 && f.t < 1.55) {
          f.data.spawnT = 0.04;
          for (var k = 0; k < 2; k++) f.data.leaves.push({ x: cx + (rand() - 0.5) * R * 1.7, y: cy - R + rand() * 40, vx: (rand() - 0.5) * 90, vy: 70 + rand() * 150, rot: rand() * TAU, vr: (rand() - 0.5) * 7, s: 5 + rand() * 5, sw: 0.8 + rand() * 1.4, ph: rand() * TAU, life: 1.6 });
        }
        for (var i = f.data.leaves.length - 1; i >= 0; i--) {
          var l = f.data.leaves[i];
          l.x += (l.vx + Math.sin(f.t * 3 + l.ph) * 70) * dt; l.y += l.vy * dt; l.rot += l.vr * dt; l.life -= dt;
          if (l.life <= 0 || l.y > cy + R + 24) f.data.leaves.splice(i, 1);
        }
        if (f.t < 1.2) {
          /* 클로버 바람처럼 공들이 신나게 통통 */
          for (var b = 0; b < balls.length; b++) {
            var bb = balls[b]; if (bb.state !== 'chamber') continue;
            var dx = cx - bb.x, dy = cy - bb.y, d = Math.sqrt(dx * dx + dy * dy) + 1;
            var f2 = 900 * f.str * (1 - 0.45 * (f.t / 1.2));
            bb.vx += ((-dy / d) * f2 + (dx / d) * -f2 * 0.3 + (rand() - 0.5) * 500) * dt;
            bb.vy += (((dx / d) * f2) - 900 + (rand() - 0.5) * 500) * dt;
          }
        }
        mod.gmul = 0.8; mod.wallRest = 0.8; mod.wallSpark = 1; mod.sparkColor = '170,235,120';
      },
      draw: function (g, f) {
        var cx = GEO.cx, cy = GEO.cy, R = GEO.R;
        var fade = f.t < 1.7 ? 1 : Math.max(0, 1 - (f.t - 1.7) / 0.3);
        g.save(); g.globalAlpha = fade;
        for (var i = 0; i < f.data.leaves.length; i++) {
          var l = f.data.leaves[i];
          g.save(); g.translate(l.x, l.y); g.rotate(l.rot + Math.sin(f.t * l.sw + l.ph) * 0.7);
          g.fillStyle = i % 3 === 0 ? '#7fd65a' : (i % 3 === 1 ? '#a8e86a' : '#5cc04a');
          for (var k = 0; k < 4; k++) {
            g.save(); g.rotate(k * Math.PI / 2 + 0.78);
            g.beginPath(); g.ellipse(0, -l.s * 0.72, l.s * 0.5, l.s * 0.72, 0, 0, TAU); g.fill();
            g.restore();
          }
          g.strokeStyle = 'rgba(40,110,40,.7)'; g.lineWidth = 1.3; g.beginPath(); g.moveTo(0, 0); g.lineTo(l.s * 0.9, l.s * 1.1); g.stroke();
          g.beginPath(); g.arc(0, 0, l.s * 0.18, 0, TAU); g.fillStyle = 'rgba(255,255,255,.7)'; g.fill();
          g.restore();
        }
        g.restore();
      }
    }
  ];

  var FX_BY_ID = {};
  var MIX_EFFECTS = [], AURA_EFFECTS = [];
  EFFECTS.forEach(function (e) {
    FX_BY_ID[e.id] = e;
    if (e.group === 'aura') AURA_EFFECTS.push(e); else MIX_EFFECTS.push(e);
  });
  /* ────────────────────────────────────────────────────────────────
     10) 이펙트 실행 · 배지 · 기운 받기
     ──────────────────────────────────────────────────────────────── */
  function showFxBadge(def, comboN) {
    if (!els.badge) return;
    els.badgeT.textContent = def.name;
    var sub = def.sub || (def.aura ? ('✨ 기운 충전! ' + def.aura.pct) : '');
    if (comboN >= 2) sub = (sub ? sub + ' · ' : '') + comboN + '콤보!';
    els.badgeS.textContent = sub;
    els.badgeS.hidden = !sub;
    els.badge.classList.add('on');
    clearTimeout(showFxBadge.tm);
    showFxBadge.tm = setTimeout(function () { if (els.badge) els.badge.classList.remove('on'); }, 1250);
  }
  /* v4.12.35 · 🎱 멘트 슬램 — 섞기(네온 시안) / 기운 받기(황금 골드) 글로우 + 스케일 슬램 + 스파클 + 자동 페이드.
     위치는 layoutCanvas 가 기계 몸통(돔 아래 ~ 트레이 위) 정중앙에 잡는다 — 유리 돔 공 45개·트레이 7구·진행자 전신 0% 가림. */
  function showSlamFx(def, comboN) {
    if (!els.slam) return;
    var t = String(def.name || '').replace(/^[^0-9A-Za-z\uAC00-\uD7A3]+/, '');
    var isAura = def.group === 'aura';
    els.slam.className = 'mll-slam ' + (isAura ? 'aura' : 'mix');
    els.slamChip.textContent = isAura ? '✨ 기운 받기 이펙트' : '🎲 섞기 이펙트';
    els.slamT.textContent = t;
    var sub = isAura && def.aura ? ('✨ 기운 충전 · ' + def.aura.label + ' ' + def.aura.pct) : (def.sub || '');
    if (comboN >= 2) sub = (sub ? sub + ' · ' : '') + comboN + '콤보!';
    els.slamS.textContent = sub;
    els.slamS.hidden = !sub;
    if (els.slamSparks) {
      var html = '';
      for (var i = 0; i < 12; i++) {
        var a = (i / 12) * Math.PI * 2 + (Math.random() - 0.5) * 0.4;
        var d = 40 + Math.random() * 58;
        html += '<i class="mll-slam-sp" style="--dx:' + Math.round(Math.cos(a) * d) + 'px;--dy:' + Math.round(Math.sin(a) * d * 0.68) + 'px;--c:' + (isAura ? '#ffd75e' : '#7ee9ff') + ';animation-delay:' + (Math.random() * 0.12).toFixed(2) + 's"></i>';
      }
      els.slamSparks.innerHTML = html;
    }
    els.slam.classList.remove('on'); void els.slam.offsetWidth; els.slam.classList.add('on');
    clearTimeout(showSlamFx.tm);
    showSlamFx.tm = setTimeout(function () { if (els.slam) els.slam.classList.remove('on'); }, 1500);
  }
  function pickEffectId(pool) {
    var arr = pool === 'aura' ? AURA_EFFECTS : MIX_EFFECTS;
    if (!arr.length) return null;
    var cand = arr.filter(function (e) { return e.id !== lastMixId; });
    var e2 = pick(cand.length ? cand : arr);
    lastMixId = e2.id;
    return e2.id;
  }
  function fireEffect(id, opts) {
    opts = opts || {};
    if (id === 'random' || !id) id = pickEffectId(opts.pool);
    var def = FX_BY_ID[id];
    if (!def) return null;
    var now = (typeof performance !== 'undefined' ? performance.now() : Date.now());
    if (now - lastActAt < 1150) combo = Math.min(99, combo + 1); else combo = 1;
    lastActAt = now;
    heat = Math.min(100, heat + 30);
    var str = 1 + (heat / 100) * 0.7 + (opts.boost || 0);
    var inst = { id: def.id, def: def, t: 0, dur: def.dur, str: str, opts: opts, data: {} };
    fxList.push(inst);
    var hfx = hostDef(hostNow).fx;
    if (hfx[def.id]) lunaSay(hfx[def.id], 1500);
    if (opts.badge !== false) { showFxBadge(def, combo); showSlamFx(def, combo); }
    try { if (state.sound && def.snd) def.snd(str); } catch (_) {}
    try { if (def.start) def.start(inst); } catch (_) {}
    return inst;
  }
  function fireAura() {
    if (ui.busy) { toast('추첨 중에는 기운을 모을 수 없어요'); return; }
    ensureAudio();
    var id = pickEffectId('aura');
    var def = FX_BY_ID[id];
    if (!def) return;
    fireEffect(id, { badge: true });
    ui.aura = def.aura || null;
    renderAura();
    if (def.aura) { toast('✨ 기운 충전! ' + def.aura.label + ' ' + def.aura.pct, 2300); lunaSay('✨ 기운 충전! ' + def.aura.label + ' ' + def.aura.pct, 2600); }
    sndTick();
  }
  /* ────────────────────────────────────────────────────────────────
     10-b) 🎤 진행자 루나 — 상황별 짱은 말풍선 (섞기 · 기운 · 추첨 · 완료 연동)
     ──────────────────────────────────────────────────────────────── */
  /* ── 진행자 선택: 루나 / 레오 ─────────────────────────────────────
     · localStorage 'ml.lotto.host' 에 저장 (새로 열어도 유지)
     · 크로마키 누끼(Side-by-Side 컬러+알파) 5초 무한루프:
       루나 = luna-lotto-cutout.mp4 + luna-lotto-cutout-poster.webp / 레오 = leo-lotto-cutout.mp4 + leo-lotto-cutout-poster.webp
     · 영상 로드 전·실패 시에는 정적 누끼 포스터(RGBA WebP)로 같은 자리에 그대로 표시 */
  var HOST_KEY = 'ml.lotto.host';
  var HOSTS = {
    luna: {
      label: '루나', accent: 'luna', poster: 'luna-lotto-cutout-poster.webp',
      loop: 'luna-lotto-cutout.mp4', fallback: 'luna-lotto-cutout.mp4',
      idle: ['오늘 1등 기운 가득! 🍀', '행운의 번호, 같이 뽑아봐요!', '두근두근… 어떤 번호가 나올까요?', '행운을 빌어요 🍀'],
      fx: {
        wind: '우르르~ 잘 섞는 중!', hammer: '콩! 한 방이었어요!', kick: '뻥! 멀리 날아가라~', punch: '원투 펀치!',
        nuke: '우와~ 핵폭발이에요!', lightning: '찌릿찌릿 감전!', blackhole: '블랙홀에 빨려 들어가요~', quake: '쿵쾅쿵쾅! 지진이에요!',
        zeroG: '무중력 세계로 출발~', tsunami: '파도가 씽씽~!', laser: '우주선 레이저 폭격!', nyan: '냥냥펀치! 발랄해요~',
        mozzie: '앗! 모기가 지나갔어요…', chick: '삐약! 귀여운 친구 등장!',
        pray: '간절한 마음으로 기도해요 🙏', piggy: '황금 돼지꿈이에요! 🐷', poo: '황금 똥꿈! 돈 냄새가 나요 💩',
        bull: '불기둥 떡상! 🔥', ancestor: '조상님이 현몽하셨어요 🧿', clover: '네잎클로버 폭풍이에요 🍀'
      },
      land: function (n) { return '짠! ' + pad2(n) + '번 공!'; },
      start: '두근두근! 추첨 시작합니다 🎱',
      done: function (k) { return '🎉 ' + k + '게임 완성! 행운을 빌어요 🍀'; }
    },
    leo: {
      label: '레오', accent: 'leo', poster: 'leo-lotto-cutout-poster.webp',
      loop: 'leo-lotto-cutout.mp4', fallback: 'leo-lotto-cutout.mp4',
      idle: ['오늘도 1등 기운 ON! 🍀', '번호는 차분하게, 제대로 뽑아줄게요', '긴장 풀고 구경하세요, 믿어봐요!', '행운은 준비된 사람에게 오는 법!'],
      fx: {
        wind: '휘몰아친다~ 시원하게 섞어!', hammer: '묵직하게 한 방!', kick: '쭉~ 멀리 날아간다!', punch: '정타! 한 방에 정리!',
        nuke: '임팩트가 장난 아닌데?', lightning: '번쩍! 벼락 맞은 느낌이다', blackhole: '자, 빨려 들어가실 때입니다', quake: '진동 주의! 굴러갑니다!',
        zeroG: '무중력으로 잠깐 띄워볼까', tsunami: '파도 한 번 멋지게!', laser: '레이저 정밀 사격!', nyan: '냥펀치! 위트 한 스푼~',
        mozzie: '모기 한 마리 지나갔다…', chick: '삐약! 신입 등장!',
        pray: '간절하면 통하는 법이죠 🙏', piggy: '돼지꿈, 이번엔 진짜다 🐷', poo: '황금 똥꿈… 돈 냄새 난다 💩',
        bull: '불기둥 떡상! 🔥', ancestor: '조상님께서 챙겨주신다 🧿', clover: '네잎클로버 총출동 🍀'
      },
      land: function (n) { return '좋아, ' + pad2(n) + '번!'; },
      start: '좋아, 시작해볼까 🎱',
      done: function (k) { return '🎉 ' + k + '게임 완성! 대박 예감 🍀'; }
    }
  };
  var hostNow = 'luna';
  function hostDef(h) { return HOSTS[h] || HOSTS.luna; }
  function getHost() {
    try { var h = localStorage.getItem(HOST_KEY); return HOSTS[h] ? h : 'luna'; } catch (_) { return 'luna'; }
  }
  function hostAsset(name) { return (BASE || '') + 'assets/' + name + '?v=4.12.42b'; }   /* v4.12.42b · 키잉 수정본 캐시버스팅 */   /* v4.12.41 · 🎅 크리스마스 산타룩 에셋 캐시버스팅(일반 복장 캐시 무효화) */
  /* ── 크로마키 누끼 합성: Side-by-Side(좌 컬러 288×512 | 우 그레이스케일 알파 288×512) MP4 → 캔버스 알파 합성 ──
     iOS Safari(WebM VP9 알파 미지원)·안드로이드·PC 전부 호환: H.264 yuv420p 컬러 영상 하나만으로 진짜 누끼 합성 */
  var HOSTCUT = { W: 288, H: 512, cv: null, ctx: null, rawCv: null, rawCtx: null, img: null, lastT: -1, hasFrame: false, posterWho: '', posterImg: null };
  function hostCutInit() {
    if (HOSTCUT.cv) return;
    try {
      HOSTCUT.cv = document.createElement('canvas'); HOSTCUT.cv.width = HOSTCUT.W; HOSTCUT.cv.height = HOSTCUT.H;
      HOSTCUT.ctx = HOSTCUT.cv.getContext('2d');
      HOSTCUT.rawCv = document.createElement('canvas'); HOSTCUT.rawCv.width = HOSTCUT.W * 2; HOSTCUT.rawCv.height = HOSTCUT.H;
      HOSTCUT.rawCtx = HOSTCUT.rawCv.getContext('2d', { willReadFrequently: true });
      HOSTCUT.img = HOSTCUT.ctx.createImageData(HOSTCUT.W, HOSTCUT.H);
    } catch (_) {}
  }
  function hostCutSetPoster(name) {
    hostCutInit();
    if (!HOSTCUT.ctx || HOSTCUT.posterWho === name) return;
    HOSTCUT.posterWho = name; HOSTCUT.hasFrame = false; HOSTCUT.lastT = -1;
    try {
      HOSTCUT.ctx.clearRect(0, 0, HOSTCUT.W, HOSTCUT.H);
      var im = new Image();
      im.onload = function () {
        if (HOSTCUT.posterWho !== name) return;
        HOSTCUT.posterImg = im;
        hostCutResize(im.naturalWidth || HOSTCUT.W, im.naturalHeight || HOSTCUT.H);   /* v4.12.32 · 포스터 해상도(576×1024)에 맞춰 선명하게 */
        if (!HOSTCUT.hasFrame) {
          try { HOSTCUT.ctx.clearRect(0, 0, HOSTCUT.W, HOSTCUT.H); HOSTCUT.ctx.drawImage(im, 0, 0, HOSTCUT.W, HOSTCUT.H); } catch (_) {}
        }
      };
      im.src = hostAsset(name);
    } catch (_) {}
  }
  /* v4.12.32 · 누끼 영상 실제 해상도에 맞춰 캔버스 크기 동적 동기화 — SBS(좌 컬러|우 알파)라 W = videoWidth/2, H = videoHeight
     · 576×512(SBS 288×512) → 288×512 그대로, 1152×1024(SBS 576×1024) → 576×1024 1:1 초선명 렌더. 안전 상한 576×1024 · 폴백 288×512 */
  function hostCutResize(w, h) {
    try {
      if (!(w > 0 && h > 0)) return;
      w = Math.min(576, Math.max(64, Math.round(w)));
      h = Math.min(1024, Math.max(64, Math.round(h)));
      if (w === HOSTCUT.W && h === HOSTCUT.H) return;
      HOSTCUT.W = w; HOSTCUT.H = h;
      if (HOSTCUT.cv) { HOSTCUT.cv.width = w; HOSTCUT.cv.height = h; }
      if (HOSTCUT.rawCv) { HOSTCUT.rawCv.width = w * 2; HOSTCUT.rawCv.height = h; }
      if (HOSTCUT.ctx) HOSTCUT.img = HOSTCUT.ctx.createImageData(w, h);
      HOSTCUT.hasFrame = false; HOSTCUT.lastT = -1;
    } catch (_) {}
  }
  function hostCutSync(v) {
    try {
      var vw = v.videoWidth, vh = v.videoHeight;
      if (!vw || !vh) return;
      hostCutResize(vw / 2, vh);   /* SBS: 좌 컬러 | 우 알파 → 절반 폭 */
    } catch (_) {}
  }
  /* 비디오 현재 프레임을 (컬러|알파)로 읽어 알파 채널을 합성한 RGBA 캔버스(HOSTCUT.cv) 갱신 */
  function hostCutUpdate() {
    var v = els.lunaVid, C = HOSTCUT;
    if (!C.cv) hostCutInit();
    if (!C.cv || !v || v.readyState < 2 || !v.videoWidth) return;
    hostCutSync(v);
    var t = 0;
    try { t = v.currentTime; } catch (_) {}
    if (C.hasFrame && t === C.lastT) return;
    C.lastT = t;
    try {
      var rc = C.rawCtx, W = C.W, H = C.H;
      rc.clearRect(0, 0, W * 2, H);
      rc.drawImage(v, 0, 0, W * 2, H);
      var src = rc.getImageData(0, 0, W * 2, H).data;
      var s32 = new Uint32Array(src.buffer, src.byteOffset, W * 2 * H);
      var o32 = new Uint32Array(C.img.data.buffer, C.img.data.byteOffset, W * H);
      /* 좌측 절반 = 컬러 / 우측 절반 = 그레이스케일 알파 → 알파 채널(상위 바이트)만 합성 */
      for (var y = 0; y < H; y++) {
        var r0 = y * W * 2, o0 = y * W;
        for (var x = 0; x < W; x++) {
          o32[o0 + x] = (s32[r0 + x] & 0x00FFFFFF) | ((s32[r0 + x + W] & 0xFF) << 24);
        }
      }
      C.ctx.putImageData(C.img, 0, 0);
      C.hasFrame = true;
    } catch (_) {}
  }
  function hostCutRect() {
    var TH = GEO.hostTH || 410, TW = GEO.hostTW || 231;
    return { x: Math.round(GEO.hostCx - TW * 0.5), y: Math.round(GEO.hostFeet - TH * 0.921), w: TW, h: TH };
  }
  /* 발밑 부드러운 타원형 접촉 그림자(AO) + 은은한 스테이지 바닥 반사 */
  function drawHostShadow(g) {
    var TW = GEO.hostTW || 231, cx = GEO.hostCx, fy = GEO.hostFeet;
    var rx = TW * 0.30, ry = TW * 0.056;
    g.save();
    g.translate(cx, fy + ry * 0.1); g.scale(1, ry * 2.6 / rx);
    var fg = g.createRadialGradient(0, 0, rx * 0.05, 0, 0, rx);
    fg.addColorStop(0, 'rgba(150,190,255,.09)'); fg.addColorStop(0.55, 'rgba(110,150,230,.04)'); fg.addColorStop(1, 'rgba(80,120,200,0)');
    g.fillStyle = fg; g.beginPath(); g.arc(0, 0, rx, 0, TAU); g.fill();
    g.restore();
    g.save();
    g.translate(cx, fy - ry * 0.05); g.scale(1, ry / rx);
    var gr = g.createRadialGradient(0, 0, rx * 0.08, 0, 0, rx);
    gr.addColorStop(0, 'rgba(0,0,0,.62)'); gr.addColorStop(0.45, 'rgba(0,0,0,.34)'); gr.addColorStop(0.8, 'rgba(0,0,0,.10)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gr; g.beginPath(); g.arc(0, 0, rx, 0, TAU); g.fill();
    g.restore();
  }
  function drawHost(g) {
    hostCutUpdate();
    if (!HOSTCUT.cv) return;
    var r = hostCutRect();
    g.save();
    try { g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; } catch (_) {}
    g.drawImage(HOSTCUT.cv, r.x, r.y, r.w, r.h);
    g.restore();
  }
  function applyHostVideo(h, autoplay) {
    var H = hostDef(h), v = els.lunaVid;
    hostCutSetPoster(H.poster);
    if (!v) return;
    try {
      v.setAttribute('data-host', H.accent);
      v.removeAttribute('data-fallback');
      v.setAttribute('data-src-want', H.loop);
      v.src = hostAsset(H.loop);
      v.load();
      if (autoplay && v.play) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
    } catch (_) {}
  }
  function onHostVideoError() {
    /* 누끼 영상 로드 실패 시: 정적 누끼 포스터(HOSTCUT) 그대로 유지 — 박스 없이 같은 공간에 서 있음 */
    try { HOSTCUT.hasFrame = false; HOSTCUT.lastT = -1; } catch (_) {}
  }
  function syncHostUI() {
    var H = hostDef(hostNow);
    if (els.luna) { els.luna.classList.toggle('leo', H.accent === 'leo'); els.luna.setAttribute('data-host', hostNow); }
    if (els.lunaVid) { try { els.lunaVid.setAttribute('aria-label', '진행자 ' + H.label); } catch (_) {} }
    (els.hostBtns || []).forEach(function (b) {
      var on = b.getAttribute('data-mll-host') === hostNow;
      b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function setHost(h, opts) {
    if (!HOSTS[h]) h = 'luna';
    var o = opts || {};
    hostNow = h;
    try { localStorage.setItem(HOST_KEY, h); } catch (_) {}
    syncHostUI();
    if (o.video !== false) applyHostVideo(h, ui.open);
    if (o.say !== false) {
      lunaIdleIx = rndInt(hostDef(h).idle.length);
      lunaShow(hostDef(h).idle[lunaIdleIx]); lunaAt = Date.now();
      clearTimeout(lunaTimer);
      lunaTimer = setTimeout(function () { lunaIdle(true); }, 4600);
    }
    return hostNow;
  }
  var lunaIdleIx = 0, lunaTimer = 0, lunaAt = 0;
  function lunaShow(text) {
    if (!els.lunaTxt || text == null) return;
    if (els.lunaTxt.textContent === text) return;
    els.lunaTxt.textContent = text;
    if (els.lunaBub) {
      els.lunaBub.classList.remove('pop');
      void els.lunaBub.offsetWidth;
      els.lunaBub.classList.add('pop');
    }
  }
  function lunaSay(text, holdMs) {
    if (!text) return;
    lunaAt = Date.now();
    lunaShow(text);
    clearTimeout(lunaTimer);
    lunaTimer = setTimeout(function () { lunaIdle(true); }, holdMs || 2400);
  }
  function lunaIdle(force) {
    if (!ui.open) return;
    clearTimeout(lunaTimer);
    lunaTimer = setTimeout(function () { lunaIdle(true); }, 4600);
    if (!force && Date.now() - lunaAt < 2200) return;
    if (ui.busy || fxList.length) return;
    var idle = hostDef(hostNow).idle;
    lunaIdleIx = (lunaIdleIx + 1) % idle.length;
    lunaAt = Date.now();
    lunaShow(idle[lunaIdleIx]);
  }
  function renderAura() {
    if (!els.aura) return;
    if (ui.aura) {
      els.aura.hidden = false;
      els.aura.innerHTML = '✨ 기운 충전! <b>' + esc(ui.aura.label) + ' ' + esc(ui.aura.pct) + '</b> · 추첨 전까지 유지';
    } else {
      els.aura.hidden = true; els.aura.innerHTML = '';
    }
  }

  /* ────────────────────────────────────────────────────────────────
     11) 추첨 실행 흐름 (1게임 = 스릴 / 다중 = 연속 콤보 + 스킵)
     ──────────────────────────────────────────────────────────────── */
  function waitSkip(ms) {
    return new Promise(function (resolve) {
      var end = (typeof performance !== 'undefined' ? performance.now() : Date.now()) + ms;
      (function tick() {
        if (ui.skip || ui.closing) return resolve(true);
        if ((typeof performance !== 'undefined' ? performance.now() : Date.now()) >= end) return resolve(false);
        setTimeout(tick, 22);
      })();
    });
  }
  function launchBall(n, slotIdx, per) {
    var b = byNum[n];
    if (!b) return;
    if (b.state !== 'chamber') placeRandom(b, 0);
    b.state = 'flight';
    b.trail.length = 0;
    var dx = b.x - GEO.cx, dy = b.y - GEO.cy;
    var a0 = Math.atan2(dy, dx), r0 = Math.sqrt(dx * dx + dy * dy);
    var at = Math.PI / 2, rt = GEO.outR;   /* 돔 하단 중앙 출구로 빨려 들어간다 */
    var dAng = at - a0;
    while (dAng < 0) dAng += TAU;
    dAng += TAU;
    flights.push({ ball: b, phase: 'suck', t: 0, d1: per.suck, d2: per.tube, a0: a0, r0: r0, rt: rt, dAng: dAng, slotIdx: slotIdx, slow: per.slow });
    addRing(b.x, b.y, { color: '255,231,176', r0: b.r * 0.6, r1: b.r * 2.4, life: 0.26, width: 2 });
    spawnSparks(b.x, b.y, 5, '255,231,176', 260);
    sndTick();
  }
  async function runDraw(sets) {
    var count = sets.length;
    ui.busy = true; ui.skip = false; ui.sets = sets; ui.count = count; ui.drawn = 0; ui.resCleared = false;
    ui.ts = Date.now();
    /* v4.12.49 · 기운 배지·게이지 초기화를 추첨 시작 → 추첨 완료 직후(finishDraw)로 이동 — 뽑는 도중에 게이지가 빠지지 않는다 */
    gaugeDrain = null;
    clearTray();
    els.res.hidden = true; els.games.innerHTML = '';
    if (ui.tab !== 'draw') switchTab('draw');
    syncDrawBtn();
    var rec = {
      ts: ui.ts, count: count,
      games: sets.map(function (g) { return { label: g.label, numbers: g.numbers.slice(), bonus: g.bonus }; })
    };
    state.recent.unshift(rec);
    if (state.recent.length > RECENT_MAX) state.recent.length = RECENT_MAX;
    saveState();
    renderHistory();
    /* v4.12.51 · 🎱 생성 번호 비동기 기록 — await 없음(추첨 속도 0ms 영향 · fire-and-forget) */
    try { logLottoDraws(rec); } catch (_) {}
    /* 추첨 직전 14종 중 랜덤 1개 화려하게 터짐! */
    ensureAudio();
    fireEffect('random', { badge: true });
    var per = count === 1
      ? { suck: 0.30, tube: 0.36, pause: 0.30, slow: true }
      : (count === 5 ? { suck: 0.10, tube: 0.12, pause: 0.16, slow: false } : { suck: 0.085, tube: 0.10, pause: 0.12, slow: false });
    await waitSkip(count === 1 ? 760 : 620);
    for (var gi = 0; gi < sets.length; gi++) {
      if (ui.skip) break;
      if (gi > 0) clearTray();
      var g = sets[gi];
      var seq = g.numbers.slice();
      if (g.bonus) seq.push(g.bonus);
      for (var k = 0; k < seq.length; k++) {
        if (ui.skip) break;
        launchBall(seq[k], k, per);
        await waitSkip((per.suck + per.tube) * 1000);
      }
      if (ui.skip) break;
      ui.drawn = gi + 1;
      syncDrawBtn();
      renderResultRows(sets, gi + 1);
      await waitSkip(per.pause * 1000);
    }
    finishDraw(ui.skip);
  }
  function beginGaugeDrain() {
    /* v4.12.49 · 마지막 공 낙하·결과 세트 확정 뒤 ~0.42초 부드러운 감소 + 기운 배지 소진 */
    gaugeDrain = { from: Math.max(0, heat), t: 0, dur: 0.42 };
    if (ui.aura) { ui.aura = null; renderAura(); }
  }
  function finishDraw(skipped) {
    if (flights.length) {
      for (var i = flights.length - 1; i >= 0; i--) {
        if (!skipped && flights[i].phase === 'roll') continue;   /* 노즐을 막 나와 굴러가는 중이면 그대로 안착시킨다 */
        placeRandom(flights[i].ball, 80);
        flights.splice(i, 1);
      }
    }
    if (skipped) clearTray();
    renderResultRows(ui.sets);
    els.res.hidden = false;
    els.resTitle.textContent = '이번 회차 결과';
    els.resSub.textContent = ui.sets.length + '게임 · ' + kstShort(ui.ts) + (ui.sets[0].bonus ? ' · 보너스 포함' : '');
    ui.busy = false; ui.skip = false; ui.drawn = ui.sets.length;
    syncDrawBtn(); syncOptionsUI();
    /* v4.12.49 · 결과 공개 직후에만 게이지 차감 시작(추첨 도중 차감 금지) */
    beginGaugeDrain();
    setTimeout(function () { try { loadHitStats(true); } catch (_) {} }, 400);
    if (!ui.closing && ui.open) {
      sndFanfare();
      try { if (state.sound && navigator.vibrate) navigator.vibrate([12, 30, 16]); } catch (_) {}
      toast('🎉 ' + ui.sets.length + '게임 완성!' + (skipped ? ' · 즉시 결과' : ''), 2200);
      lunaSay(hostDef(hostNow).done(ui.sets.length), 4200);
    }
  }
  function startDraw(countOverride) {
    if (ui.busy) return null;
    if (ui.tab !== 'draw') switchTab('draw');
    ensureAudio();
    var count = (countOverride === 1 || countOverride === 5 || countOverride === 10) ? countOverride : state.opts.count;
    var sets = genSets(count, state.opts);
    lunaSay(hostDef(hostNow).start, 1400);
    /* v4.12.49 · 추첨 중 오류·중단 시에도 게이지는 날아가지 않는다(beginGaugeDrain 은 finishDraw 에서만) */
    Promise.resolve(runDraw(sets)).catch(function () {
      try {
        ui.busy = false; ui.skip = false;
        syncDrawBtn(); syncOptionsUI();
      } catch (_) {}
    });
    return sets;
  }

  /* ────────────────────────────────────────────────────────────────
     12) 복사 · 공유 카드 (1080px 폭 · 2x = 2160px)
     ──────────────────────────────────────────────────────────────── */
  async function copyNumbers() {
    if (!ui.sets || !ui.sets.length) { toast('먼저 번호를 뽑아 주세요'); return; }
    var txt = setsText(ui.sets, ui.ts);
    var ok = false;
    try { if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(txt); ok = true; } } catch (_) {}
    if (!ok) {
      try {
        var ta = document.createElement('textarea'); ta.value = txt;
        ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.opacity = '0';
        document.body.appendChild(ta); ta.focus(); ta.select();
        ok = document.execCommand('copy'); ta.remove();
      } catch (_) { ok = false; }
    }
    if (ok) {
      els.copy.textContent = '✅ 복사됨!';
      clearTimeout(copyNumbers.tm);
      copyNumbers.tm = setTimeout(function () { if (els.copy) els.copy.textContent = '📋 번호 복사'; }, 1700);
      toast('복사됨!');
    } else toast('복사가 안 돼요 · 길게 눌러 직접 복사해 주세요');
  }

  var ASSET = { fontsTried: false, logoImg: null, logoState: 0, frameImg: null, frameState: 0 };
  /* B안 실사 추첨기 프레임 이미지(assets/lotto-b-frame.webp) — 모달 열 때 한 번 로드 */
  function initFrameImg() {
    try {
      if (ASSET.frameState !== 0) return;
      if (typeof Image === 'undefined') { ASSET.frameState = 2; return; }
      var im = new Image();
      im.decoding = 'async';
      im.onload = function () { ASSET.frameState = (im.naturalWidth > 0) ? 1 : 2; if (ASSET.frameState === 1) buildFrameFeather(); };
      im.onerror = function () { ASSET.frameState = 2; };
      im.src = (BASE || '/') + 'assets/lotto-b-frame.webp';
      ASSET.frameImg = im;
    } catch (_) { ASSET.frameState = 2; }
  }
  function ensureFonts() {
    return new Promise(function (resolve) {
      if (ASSET.fontsTried || !document.fonts || !document.fonts.load) return resolve();
      ASSET.fontsTried = true;
      var pending = [], fams = ['"Pretendard Variable"', 'Pretendard'];
      var specs = ['500 30px', '600 30px', '650 30px', '700 30px', '750 30px', '800 30px', '850 30px', '900 30px'];
      fams.forEach(function (f) { specs.forEach(function (sp) { try { pending.push(document.fonts.load(sp + ' ' + f, '가나다 ABC 123').catch(function () {})); } catch (_) {} }); });
      try { if (document.fonts.ready) pending.push(document.fonts.ready.catch(function () {})); } catch (_) {}
      var fin = false;
      function done() { if (!fin) { fin = true; resolve(); } }
      Promise.all(pending).then(done);
      setTimeout(done, 1600);
    });
  }
  function initLogo() {
    try {
      if (ASSET.logoState !== 0) return;
      if (typeof Image === 'undefined') { ASSET.logoState = 2; return; }
      var im = new Image();
      im.onload = function () { ASSET.logoState = (im.naturalWidth > 0) ? 1 : 2; };
      im.onerror = function () { ASSET.logoState = 2; };
      im.src = (BASE || '/') + 'icons/icon-192.png';
      ASSET.logoImg = im;
    } catch (_) { ASSET.logoState = 2; }
  }
  function ensureLogo(timeoutMs) {
    return new Promise(function (resolve) {
      initLogo();
      if (ASSET.logoState === 1) return resolve(true);
      if (ASSET.logoState === 2) return resolve(false);
      var waited = 0, step = 50, limit = timeoutMs || 900;
      var t = setInterval(function () {
        waited += step;
        if (ASSET.logoState === 1) { clearInterval(t); resolve(true); }
        else if (ASSET.logoState === 2 || waited >= limit) { clearInterval(t); resolve(ASSET.logoState === 1); }
      }, step);
    });
  }
  function drawLogo(g, cx, cy, r) {
    if (ASSET.logoState === 1 && ASSET.logoImg && ASSET.logoImg.naturalWidth > 0) {
      try {
        var d = r * 2.45, x0 = cx - d / 2, y0 = cy - d / 2, rad = d * 0.28;
        g.save(); roundRect(g, x0, y0, d, d, rad); g.clip(); g.drawImage(ASSET.logoImg, x0, y0, d, d); g.restore();
        g.save(); roundRect(g, x0 + 0.5, y0 + 0.5, d - 1, d - 1, Math.max(1, rad - 0.5)); g.strokeStyle = 'rgba(245,196,81,.4)'; g.lineWidth = 1; g.stroke(); g.restore();
        return;
      } catch (_) {}
    }
    try {
      var t = Math.max(1.2, r * 0.16);
      g.save(); g.lineCap = 'butt'; g.lineWidth = t;
      g.strokeStyle = '#F5C45B'; g.beginPath(); g.arc(cx, cy, r, Math.PI * 0.76, Math.PI * 1.80); g.stroke();
      g.strokeStyle = '#F9F5E9'; g.beginPath(); g.arc(cx, cy, r, -Math.PI * 0.15, Math.PI * 0.44); g.stroke();
      g.fillStyle = '#EF4444'; g.beginPath(); g.arc(cx + r * 0.70, cy - r * 0.72, Math.max(1.4, r * 0.18), 0, Math.PI * 2); g.fill();
      var bw = r * 0.235, gap = r * 0.135, bot = cy + r * 0.84;
      var hs = [r * 0.82, r * 1.22, r * 1.66], cols = ['#F9F5E9', '#F5C45B', '#F9F5E9'];
      var x0b = cx - (bw * 1.5 + gap);
      for (var i = 0; i < 3; i++) { g.fillStyle = cols[i]; roundRect(g, x0b + i * (bw + gap), bot - hs[i], bw, hs[i], bw * 0.28); g.fill(); }
      g.restore();
    } catch (_) {}
  }
  function normSets(sets) {
    var out = [];
    (sets || []).forEach(function (g, i) {
      if (!g) return;
      var nums = Array.isArray(g) ? g : (g.numbers || g.nums || g);
      var bonus = Array.isArray(g) ? null : (g.bonus != null ? g.bonus : null);
      nums = cleanNums(nums, 6);
      if (nums.length !== 6) return;
      var b = Math.floor(Number(bonus));
      if (!(b >= 1 && b <= 45)) b = null;
      var label = (g && !Array.isArray(g) && g.label) ? String(g.label) : labelOf(sets.length, i);
      out.push({ label: label, numbers: nums, bonus: b });
    });
    return out;
  }
  function drawCardBall(g, cx, cy, r, n, isBonus) {
    var col = colorOf(n);
    g.save();
    if (isBonus) { g.shadowColor = 'rgba(245,196,81,.55)'; g.shadowBlur = r * 0.32; }
    else { g.shadowColor = 'rgba(0,0,0,.55)'; g.shadowBlur = r * 0.22; g.shadowOffsetY = r * 0.1; }
    g.beginPath(); g.arc(cx, cy, r, 0, TAU);
    var gr = g.createRadialGradient(cx - r * 0.36, cy - r * 0.4, r * 0.06, cx + r * 0.12, cy + r * 0.14, r * 1.06);
    gr.addColorStop(0, col.l); gr.addColorStop(0.5, col.c); gr.addColorStop(1, col.d);
    g.fillStyle = gr; g.fill();
    g.restore();
    /* 안쪽 테두리 */
    g.save(); g.beginPath(); g.arc(cx, cy, r - 1, 0, TAU);
    g.strokeStyle = 'rgba(0,0,0,.28)'; g.lineWidth = Math.max(1.2, r * 0.05); g.stroke();
    if (isBonus) { g.beginPath(); g.arc(cx, cy, r + r * 0.1, 0, TAU); g.strokeStyle = 'rgba(255,231,176,.85)'; g.lineWidth = Math.max(1.6, r * 0.07); g.stroke(); }
    g.restore();
    /* 흰 링 */
    g.beginPath(); g.arc(cx, cy, r * 0.73, 0, TAU);
    g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = Math.max(1.4, r * 0.075); g.stroke();
    /* 하이라이트 */
    g.beginPath(); g.ellipse(cx - r * 0.36, cy - r * 0.42, r * 0.34, r * 0.2, -0.6, 0, TAU);
    g.fillStyle = 'rgba(255,255,255,.66)'; g.fill();
    g.beginPath(); g.arc(cx - r * 0.52, cy - r * 0.5, r * 0.065, 0, TAU);
    g.fillStyle = 'rgba(255,255,255,.92)'; g.fill();
    /* 번호 */
    var fs = Math.round(r * 0.98);
    g.font = '900 ' + fs + 'px ' + FONT;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    var label = n < 10 ? '0' + n : String(n);
    g.lineJoin = 'round'; g.lineWidth = Math.max(2, r * 0.12); g.strokeStyle = 'rgba(0,0,0,.5)';
    g.strokeText(label, cx, cy + r * 0.05);
    g.fillStyle = '#ffffff';
    g.fillText(label, cx, cy + r * 0.05);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  }
  async function buildCardCanvas(sets, ts) {
    var gs = normSets(sets);
    if (!gs.length) throw new Error('empty sets');
    await ensureFonts();
    await ensureLogo(900);
    var tsUse = ts || ui.ts || Date.now();
    var CW = 1080, cnt = gs.length;
    var D = cnt <= 2 ? 100 : (cnt <= 5 ? 90 : 82);
    var r = D / 2;
    var xL = 76, xR = CW - 76;
    var rowH = D + 26;
    var gamesY = 186;
    var gamesH = cnt * rowH;
    var footH = 236;   /* v4.12.45 · 하단 검색 한 줄 여백 +26 */
    var CH = Math.max(880, gamesY + gamesH + footH + 6);
    if (cnt <= 2) gamesY = Math.round((CH - footH - gamesH) / 2 + 30);
    var S = 2;
    var cv2 = document.createElement('canvas');
    cv2.width = CW * S; cv2.height = CH * S;
    var g = cv2.getContext('2d');
    g.setTransform(S, 0, 0, S, 0, 0);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    /* 배경 */
    var bg = g.createLinearGradient(0, 0, CW, CH);
    bg.addColorStop(0, '#05070e'); bg.addColorStop(0.5, '#0a1020'); bg.addColorStop(1, '#05070e');
    g.fillStyle = bg; g.fillRect(0, 0, CW, CH);
    var gl = g.createRadialGradient(CW / 2, 40, 20, CW / 2, 40, 780);
    gl.addColorStop(0, 'rgba(245,196,81,.20)'); gl.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = gl; g.fillRect(0, 0, CW, CH);
    /* 골드 프레임 */
    var fg = g.createLinearGradient(20, 20, CW - 20, CH - 20);
    fg.addColorStop(0, '#fff6cd'); fg.addColorStop(.18, '#f8d266'); fg.addColorStop(.36, '#b9791c'); fg.addColorStop(.52, '#ffeaa4'); fg.addColorStop(.7, '#e2a936'); fg.addColorStop(.86, '#9a6514'); fg.addColorStop(1, '#f2c657');
    roundRect(g, 22, 22, CW - 44, CH - 44, 44); g.fillStyle = fg; g.fill();
    roundRect(g, 24, 24, CW - 48, CH - 48, 42); g.strokeStyle = 'rgba(255,255,255,.42)'; g.lineWidth = 2; g.stroke();
    roundRect(g, 22, 22, CW - 44, CH - 44, 44); g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = 2; g.stroke();
    /* 내부 패널 */
    var ig = g.createLinearGradient(0, 50, 0, CH - 50);
    ig.addColorStop(0, '#16234a'); ig.addColorStop(.45, '#0e1731'); ig.addColorStop(1, '#070c1c');
    roundRect(g, 50, 50, CW - 100, CH - 100, 28); g.fillStyle = ig; g.fill();
    g.save(); roundRect(g, 50, 50, CW - 100, CH - 100, 28); g.clip();
    var pg = g.createRadialGradient(CW / 2, 170, 10, CW / 2, 170, 660);
    pg.addColorStop(0, 'rgba(245,196,81,.18)'); pg.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = pg; g.fillRect(50, 50, CW - 100, CH - 100);
    var rnd = mulberry32(20261222);
    for (var si = 0; si < 46; si++) {
      var sx = 60 + rnd() * (CW - 120), sy = 60 + rnd() * (CH - 120), sr = 0.7 + rnd() * 1.9;
      g.globalAlpha = 0.08 + rnd() * 0.24; g.fillStyle = '#ffe7b0';
      g.beginPath(); g.arc(sx, sy, sr, 0, TAU); g.fill();
    }
    g.globalAlpha = 1;
    var rb = g.createLinearGradient(0, 0, CW, CH);
    rb.addColorStop(0.0, 'rgba(255,255,255,0)'); rb.addColorStop(0.3, 'rgba(255,255,255,.028)'); rb.addColorStop(0.5, 'rgba(255,255,255,0)');
    g.fillStyle = rb; g.fillRect(50, 50, CW - 100, CH - 100);
    g.restore();
    roundRect(g, 50, 50, CW - 100, CH - 100, 28); g.strokeStyle = 'rgba(0,0,0,.6)'; g.lineWidth = 3; g.stroke();
    roundRect(g, 54, 54, CW - 108, CH - 108, 24.5); g.strokeStyle = 'rgba(255,231,176,.34)'; g.lineWidth = 1.8; g.stroke();
    /* 코너 다이아 */
    [[70, 70], [CW - 70, 70], [70, CH - 70], [CW - 70, CH - 70]].forEach(function (p) {
      g.save(); g.translate(p[0], p[1]); g.strokeStyle = 'rgba(255,231,176,.85)'; g.fillStyle = 'rgba(245,196,81,.55)';
      g.lineWidth = 2; g.beginPath(); g.moveTo(0, -11); g.lineTo(11, 0); g.lineTo(0, 11); g.lineTo(-11, 0); g.closePath(); g.fill(); g.stroke();
      g.restore();
    });

    /* ── 헤더: [로고] 마켓라이브 · 행운의 로또 번호  ↔  날짜/시각 ── */
    var HY = 106;
    drawLogo(g, xL + 20, HY - 4, 17);
    g.textAlign = 'left'; g.fillStyle = '#f2c45c'; g.font = '900 30px ' + FONT;
    g.fillText('마켓라이브', xL + 50, HY + 5);
    var w1 = g.measureText('마켓라이브').width;
    g.fillStyle = 'rgba(255,243,214,.5)'; g.font = '700 26px ' + FONT;
    g.fillText('·', xL + 50 + w1 + 15, HY + 4);
    g.fillStyle = '#fff3d6'; g.font = '850 28px ' + FONT;
    g.fillText('행운의 로또 번호', xL + 50 + w1 + 35, HY + 4);
    g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '650 20px ' + FONT;
    g.fillText(kstStamp(tsUse), xR, HY + 2);
    /* v4.12.48 · 헤더 오른쪽 'by 닉네임' 크레딧 제거 — 주소는 푸터 중앙 marketlive.kr 로 통일 */
    g.textAlign = 'left';
    var dl = g.createLinearGradient(xL, 0, xR, 0);
    dl.addColorStop(0, 'rgba(245,196,81,0)'); dl.addColorStop(.14, 'rgba(245,196,81,.55)'); dl.addColorStop(.86, 'rgba(245,196,81,.55)'); dl.addColorStop(1, 'rgba(245,196,81,0)');
    g.fillStyle = dl; g.fillRect(xL, 146, xR - xL, 1.6);

    /* ── 게임 행 (칼정렬: 모든 행 동일 x 좌표) ── */
    var labelW = 112;
    var ballsX0 = xL + labelW + 14;
    var avail = xR - ballsX0;
    var plusW = cnt <= 2 ? 44 : (cnt <= 5 ? 34 : 30);
    var gap = Math.floor((avail - 16 - 7 * D - plusW) / 5);
    if (gap < 8) gap = 8;
    var totalW = 7 * D + 5 * gap + plusW;
    var startX = ballsX0 + Math.floor((avail - totalW) / 2);
    var xs = [];
    for (var xi = 0; xi < 6; xi++) xs.push(startX + xi * (D + gap));
    var bonusX = xs[5] + D + plusW;
    for (var gi = 0; gi < cnt; gi++) {
      var gg = gs[gi];
      var ry = gamesY + gi * rowH, rcy = ry + rowH / 2;
      roundRect(g, xL, ry + 4, xR - xL, rowH - 8, 20);
      var rowG = g.createLinearGradient(0, ry, 0, ry + rowH);
      rowG.addColorStop(0, 'rgba(255,255,255,.08)'); rowG.addColorStop(1, 'rgba(255,255,255,.025)');
      g.fillStyle = rowG; g.fill();
      g.strokeStyle = 'rgba(245,196,81,.3)'; g.lineWidth = 1.4; g.stroke();
      /* 라벨 칩 */
      var chipW = labelW - 6, chipH = Math.min(46, Math.round(D * 0.5));
      var cg2 = g.createLinearGradient(0, rcy - chipH / 2, 0, rcy + chipH / 2);
      cg2.addColorStop(0, '#ffe7a8'); cg2.addColorStop(.55, '#f5c451'); cg2.addColorStop(1, '#c98f2b');
      roundRect(g, xL + 14, rcy - chipH / 2, chipW, chipH, 12); g.fillStyle = cg2; g.fill();
      g.strokeStyle = 'rgba(255,255,255,.45)'; g.lineWidth = 1; g.stroke();
      g.fillStyle = '#1a1305'; g.font = '900 ' + Math.round(chipH * 0.46) + 'px ' + FONT; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(gg.label, xL + 14 + chipW / 2, rcy + 1);
      /* 공 6개 + 보너스 */
      for (var k = 0; k < 6; k++) drawCardBall(g, xs[k] + r, rcy, r, gg.numbers[k], false);
      if (gg.bonus) {
        var px = xs[5] + D + plusW / 2;
        g.fillStyle = '#f5c451'; g.font = '900 ' + Math.round(D * 0.34) + 'px ' + FONT;
        g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText('+', px, rcy + 1);
        drawCardBall(g, bonusX + r, rcy, r, gg.bonus, true);
      }
      g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    }

    /* ── 푸터 (중앙 정렬) ── */
    var FLY = CH - 200;
    var fl = g.createLinearGradient(xL, 0, xR, 0);
    fl.addColorStop(0, 'rgba(245,196,81,0)'); fl.addColorStop(.14, 'rgba(245,196,81,.5)'); fl.addColorStop(.86, 'rgba(245,196,81,.5)'); fl.addColorStop(1, 'rgba(245,196,81,0)');
    g.fillStyle = fl; g.fillRect(xL, FLY, xR - xL, 1.6);
    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    g.fillStyle = '#8e9bb0'; g.font = '600 19px ' + FONT;
    var shareHit = lastHitForShare();
    if (shareHit) g.fillText('※ 생성 번호 중 일치 ' + shareHit.text + ' (제 ' + shareHit.round + '회) · 재미·참고용', CW / 2, CH - 154);
    else g.fillText('※ 재미·참고용으로 뽑은 번호입니다 · 실제 당첨 번호와 무관', CW / 2, CH - 154);
    g.font = '900 30px ' + FONT;
    var url = 'marketlive.kr';
    var uw = g.measureText(url).width;
    var totW = 24 + 8 + uw, ux0 = CW / 2 - totW / 2;
    drawLogo(g, ux0 + 12, CH - 120, 11.5);
    var mg = g.createLinearGradient(ux0 + 28, 0, ux0 + totW, 0);
    mg.addColorStop(0, '#fff3cf'); mg.addColorStop(.5, '#f5c451'); mg.addColorStop(1, '#d99a2b');
    g.fillStyle = mg; g.textAlign = 'left';
    g.fillText(url, ux0 + 30, CH - 110);
    /* v4.12.45 · 구글·다음 검색 유도 한 줄 — marketlive.kr 바로 아래 정중앙 */
    g.textAlign = 'center'; g.fillStyle = '#e3c47e'; g.font = '800 23px ' + FONT;
    g.fillText('🔍 구글·다음에서 "마켓라이브" 검색', CW / 2, CH - 76);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    return cv2;
  }

  /* ── 공유 패널 ─────────────────────────────────────────────────── */
  async function openSharePanel() {
    if (!ui.sets || !ui.sets.length) { toast('먼저 번호를 뽑아 주세요'); return; }
    ui.shareOpen = true;
    els.share.hidden = false;
    els.sharePrev.innerHTML = '<div class="mll-share-spin" aria-hidden="true"></div>';
    els.shareMeta.textContent = '공유 카드를 만드는 중…';
    els.shareGo.disabled = true; els.shareCopy.disabled = true; els.shareSave.disabled = true;
    if (shareData && shareData.url && shareData.url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(shareData.url); } catch (_) {} }
    shareData = null;
    var canvas = null;
    try { canvas = await buildCardCanvas(ui.sets, ui.ts); } catch (_) { canvas = null; }
    if (!ui.shareOpen) return;
    if (!canvas) { els.sharePrev.innerHTML = ''; els.shareMeta.textContent = '카드를 만들지 못했어요. 다시 시도해 주세요.'; return; }
    var blob = await new Promise(function (res) { try { canvas.toBlob(function (b) { res(b); }, 'image/png'); } catch (_) { res(null); } });
    if (!ui.shareOpen) return;
    var url = blob ? URL.createObjectURL(blob) : canvas.toDataURL('image/png');
    var name = 'marketlive-lotto-' + ui.sets.length + 'games-' + kstYmdCompact(ui.ts) + '-' + kstHM(ui.ts).replace(':', '') + '.png';
    var text = setsText(ui.sets, ui.ts);
    shareData = { canvas: canvas, blob: blob, url: url, name: name, text: text };
    els.sharePrev.innerHTML = '';
    var img = new Image(); img.alt = '공유 카드 미리보기'; img.draggable = false; img.src = url;
    els.sharePrev.appendChild(img);
    var kb = blob ? Math.max(1, Math.round(blob.size / 1024)) : 0;
    els.shareMeta.textContent = canvas.width + '×' + canvas.height + 'px · PNG' + (kb ? ' · ' + kb + 'KB' : '');
    els.shareGo.disabled = false;
    els.shareCopy.disabled = !(navigator.clipboard && window.ClipboardItem && blob);
    els.shareSave.disabled = false;
    els.shareGo.textContent = navigator.share ? '📤 공유하기' : '📋 텍스트 복사';
  }
  function closeShare(silent) {
    ui.shareOpen = false;
    if (els.share) els.share.hidden = true;
    if (shareData && shareData.url && shareData.url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(shareData.url); } catch (_) {} }
    shareData = null;
    if (!silent && els.shareOpen) { try { els.shareOpen.focus({ preventScroll: true }); } catch (_) {} }
  }
  async function shareCurrent() {
    if (!shareData) return;
    var d = shareData, file = null;
    try { if (d.blob && typeof File !== 'undefined') file = new File([d.blob], d.name, { type: 'image/png' }); } catch (_) {}
    if (!navigator.share) {
      try { if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(d.text); toast('공유 문구를 복사했어요'); return; } } catch (_) {}
      toast('이 브라우저는 공유를 지원하지 않아요 · 저장을 눌러주세요'); return;
    }
    try {
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: '🎱 마켓라이브 행운의 로또 번호', text: d.text });
        toast('공유 창을 열었어요'); return;
      }
      await navigator.share({ title: '🎱 마켓라이브 행운의 로또 번호', text: d.text });
    } catch (e) { if (e && e.name === 'AbortError') return; toast('공유를 열지 못했어요 · 저장을 눌러주세요'); }
  }
  function saveCurrent() {
    if (!shareData) return;
    try {
      var a = document.createElement('a'); a.href = shareData.url; a.download = shareData.name; a.rel = 'noopener';
      document.body.appendChild(a); a.click(); a.remove();
      toast('이미지를 저장했어요');
    } catch (_) { toast('저장하지 못했어요 · 이미지를 길게 눌러 저장해 주세요'); }
  }
  async function copyCurrent() {
    if (!shareData || !shareData.blob) return;
    try {
      if (!navigator.clipboard || !window.ClipboardItem) throw new Error('no clip');
      await navigator.clipboard.write([new ClipboardItem({ 'image/png': shareData.blob })]);
      toast('이미지를 복사했어요 · 카톡에 붙여넣기 하세요');
    } catch (_) { toast('복사가 안 돼요 · 이미지 저장을 눌러 주세요'); }
  }

  /* ────────────────────────────────────────────────────────────────
     13) 📜 지난 번호 조회 · 📷 QR 당첨 확인 · 🏪 배출점 · 📊 통계
     ──────────────────────────────────────────────────────────────── */
  /* ────────────────────────────────────────────────────────────────
     v4.12.51 · 🎯 "생성 번호 중 일치" 자동 집계 — 뽑은 세트를 비동기 기록(POST /lotto/log)하고
     회차별 대조 요약(GET /lotto/hits)을 상단 배지·지난 번호 카드·공유 카드에 반영
     · 문구는 항상 "생성 번호 중 일치" (과장 문구(당첨…자 표현) 금지)
     · 개인정보 0: 익명 uid(기기 랜덤)만 · 서버는 uid·IP·닉 저장 안 함 · 세트 단위 집계
     ──────────────────────────────────────────────────────────────── */
  var HIT_KEY = 'ml_lotto_hits_v1';
  var LOTTO_UID_KEY = 'ml.lotto.uid.v1', PEND_KEY = 'ml_lotto_pending_v1';
  /* v4.12.89 · 🎱 로또 연속 생성 누락 근본 수정 — 보류 큐 상한 5 → 20 · flush 순차 전송(건당 250ms) · 실패 항목 재보존 */
  var PEND_MAX = 20, PEND_GAP_MS = 250;
  function lottoUid() {
    try {
      var v = localStorage.getItem(LOTTO_UID_KEY);
      if (v && /^u[0-9a-f]{8,40}$/.test(v)) return v;
      var a = new Uint8Array(15); (window.crypto || window.msCrypto).getRandomValues(a);
      v = 'u' + Array.prototype.map.call(a, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
      localStorage.setItem(LOTTO_UID_KEY, v); return v;
    } catch (_) { return ''; }
  }
  function hitSumOf(ranks) { var s = 0; ['1', '2', '3', '4', '5'].forEach(function (k) { s += Number(ranks && ranks[k]) || 0; }); return s; }
  function hitListOf(ranks) {
    var out = [];
    ['1', '2', '3', '4', '5'].forEach(function (k) { var n = Number(ranks && ranks[k]) || 0; if (n > 0) out.push(k + '등 ' + n.toLocaleString('ko-KR') + '건'); });
    return out.join(' · ');
  }
  function hitCache() { try { return JSON.parse(localStorage.getItem(HIT_KEY) || 'null'); } catch (_) { return null; } }
  /* v4.12.84 · 🏆 상단 「1~3등 일치 공지」 버튼 — 평상시 은은한 회색 · 1~3등 발생 시 황금 배지 강조(탭 → 번호 비교 모달) */
  function topHitsOf(d) { return (d && Array.isArray(d.topHits)) ? d.topHits : []; }
  function hit6(a) { return Array.isArray(a) ? a.map(Number).filter(function (x) { return x >= 1 && x <= 45; }).slice(0, 6) : []; }
  function fmtHitDate(str) { return fmtDateStr(str) || ''; }
  function paintHitBar(d) {
    var el = els && els.hitBar; if (!el) return;
    var L = d && d.latest;
    var top = topHitsOf(d);
    if (!L && !top.length) { el.hidden = true; try { if (ui.noticeOpen) renderNotice(); } catch (_) {} return; }
    if (top.length) {
      var h0 = top[0];
      el.innerHTML = '<span class="mll-hitbar-t">🏆 제 ' + esc(h0.round) + '회 1·2·3등 일치 번호 나왔어요!</span><em class="mll-hitbar-go">보기 ›</em>';
      el.classList.add('gold'); el.classList.remove('zero');
      el.setAttribute('aria-label', '제 ' + esc(h0.round) + '회 1~3등 일치 공지 보기');
    } else {
      var sub = '제 ' + L.round + '회 · ' + (Number(L.totalSets) || 0).toLocaleString('ko-KR') + '게임 대조';
      el.innerHTML = '<span class="mll-hitbar-t">🏆 1~3등 일치 공지 · 아직 없음</span><em class="mll-hitbar-go">' + esc(sub) + ' ›</em>';
      el.classList.add('zero'); el.classList.remove('gold');
      el.setAttribute('aria-label', '1~3등 일치 공지 보기');
    }
    el.hidden = false;
    try { if (ui.noticeOpen) renderNotice(); } catch (_) {}
  }
  function loadHitStats(force) {
    try {
      if (!force) {
        var c = hitCache();
        if (c && c.ts && Date.now() - c.ts < 5 * 60000 && Array.isArray(c.topHits) && typeof c.totalDrawsAllTime === 'number') { paintHitBar(c); return; }
      }
    } catch (_) {}
    fetchJson(lottoApiBase() + '/hits', 6000).then(function (r) {
      if (!r || !r.ok || !r.data || !r.data.ok) return;
      var d = r.data; d.ts = Date.now();
      try { localStorage.setItem(HIT_KEY, JSON.stringify(d)); } catch (_) {}
      paintHitBar(d);
    });
  }
  /* ── v4.12.84 · 📺 추첨 생방송 공식 링크 · 토 20:20~20:50 KST 라이브 창이면 🔴 LIVE 배지 자동 점등 ── */
  function isLiveWindow(ms) {
    var d = kstDate(ms == null ? Date.now() : ms);
    if (d.getUTCDay() !== 6) return false;                        /* 토요일 */
    var m = d.getUTCHours() * 60 + d.getUTCMinutes();
    return m >= 20 * 60 + 20 && m <= 20 * 60 + 50;               /* 20:20 ~ 20:50 KST */
  }
  function paintLiveBar() {
    if (!els || !els.liveBar) return;
    var live = isLiveWindow();
    els.liveBar.classList.toggle('live', live);
    if (els.liveBadge) els.liveBadge.hidden = !live;
    if (els.liveSub) els.liveSub.textContent = live
      ? '토 20:35 KST · 편성에 따라 시간이 변동될 수 있어요'
      : '매주 토 20:35 KST · MBC 유튜브 ↗';
  }
  function hitCardHTML(h) {
    var win = hit6(h.winNums), my = hit6(h.nums);
    var wset = {}; win.forEach(function (n) { wset[n] = 1; });
    var matched = 0; my.forEach(function (n) { if (wset[n]) matched++; });
    var wb = (h.winBonus != null && Number(h.winBonus) >= 1 && Number(h.winBonus) <= 45) ? Number(h.winBonus) : null;
    var mb = (h.bonus != null && Number(h.bonus) >= 1 && Number(h.bonus) <= 45) ? Number(h.bonus) : null;
    var bonusHit = !!(mb && wb && mb === wb);
    var rk = Number(h.rank) || 0;
    var rkCls = rk === 1 ? 'r1' : (rk === 2 ? 'r2' : 'r3');
    var html = '<article class="mll-nc-card ' + rkCls + '">'
      + '<div class="mll-nc-chd"><span class="mll-nc-rank ' + rkCls + '">' + rk + '등</span><b>제 ' + esc(h.round) + '회</b><em>' + esc(fmtHitDate(h.date)) + '</em></div>'
      + '<div class="mll-nc-row"><span class="mll-nc-lb">당첨 번호</span><div class="mll-balls mll-nc-balls mll-nc-winballs">';
    for (var i = 0; i < win.length; i++) html += ballHTML(win[i]);
    if (wb) html += '<span class="mll-plus" aria-hidden="true">+</span>' + ballHTML(wb, 'bn');
    html += '</div></div>'
      + '<div class="mll-nc-row"><span class="mll-nc-lb">일치 번호</span><div class="mll-balls mll-nc-balls mll-nc-myballs">';
    for (var j = 0; j < my.length; j++) html += ballHTML(my[j], wset[my[j]] ? 'hit' : '');
    if (mb) html += '<span class="mll-plus" aria-hidden="true">+</span>' + ballHTML(mb, 'bn' + (bonusHit ? ' hit' : ''));
    html += '</div></div>'
      + '<p class="mll-nc-hnote">' + matched + '개 일치' + (bonusHit ? ' + 보너스 일치' : '') + ' · 생성 번호 대조'
      + '<i>실제 구매·수령과 무관한 익명 생성 번호 대조 결과예요</i></p>'
      + '</article>';
    return html;
  }
  function broadcastHTML() {
    var live = isLiveWindow();
    return '<div class="mll-nc-live' + (live ? ' on' : '') + '">'
      + '<a class="mll-nc-livebtn" href="' + LOTTO_LIVE_URL + '" target="_blank" rel="noopener noreferrer">'
      +   '<span class="mll-nc-liveic" aria-hidden="true">📺</span>'
      +   '<span class="mll-nc-livetx"><b>추첨 생방송 보기</b><small>' + (live ? '🔴 LIVE · 토 20:35 KST · 편성에 따라 시간이 변동될 수 있어요' : '매주 토 20:35 KST · MBC 유튜브 ↗') + '</small></span>'
      + '</a>'
      + '<a class="mll-nc-prog" href="' + LOTTO_PROG_URL + '" target="_blank" rel="noopener noreferrer">MBC 로또6/45 프로그램 페이지 ↗</a>'
      + '</div>';
  }
  function renderNotice() {
    var body = els && els.noticeBody; if (!body) return;
    var d = hitCache();
    var top = topHitsOf(d);
    var C = d && d.cumulative ? d.cumulative : null;
    var h = '<div class="mll-nc-hero">'
      + '<div class="mll-nc-kick">생성 번호 중 일치 · 익명 집계</div>'
      + '<p class="mll-nc-sum">' + (C && Number(C.rounds) > 0
          ? '누적 <b>' + esc(C.rounds) + '회차</b> · <b>' + (Number(C.totalSets) || 0).toLocaleString('ko-KR') + '게임</b> 대조'
          : '아직 누적 대조 기록이 없어요') + '</p>'
      + '<div class="mll-nc-rks">';
    ['1', '2', '3', '4', '5'].forEach(function (k) {
      var n = C && C.ranks ? (Number(C.ranks[k]) || 0) : 0;
      h += '<div class="mll-nc-rk' + (k === '1' || k === '2' || k === '3' ? ' top' : '') + '"><span>' + k + '등</span><b>' + n.toLocaleString('ko-KR') + '</b></div>';
    });
    h += '</div></div>';
    if (top.length) {
      h += '<div class="mll-nc-list">';
      top.forEach(function (x) { h += hitCardHTML(x); });
      h += '</div>';
    } else {
      h += '<div class="mll-nc-empty"><div class="mll-nc-empty-ic" aria-hidden="true">🏆</div>'
        + '<b>아직 1~3등 일치 번호가 없어요</b>'
        + '<p>매주 토요일 20:35 추첨 후 자동으로 대조돼요.</p></div>';
    }
    var rec = (d && Array.isArray(d.recent)) ? d.recent : [];
    if (rec.length) {
      h += '<div class="mll-nc-recent"><div class="mll-nc-recent-h"><b>최근 회차 4·5등 대조 결과</b><em>생성 번호 중 일치</em></div>';
      rec.slice(0, 4).forEach(function (r) {
        var rk4 = Number(r.ranks && r.ranks['4']) || 0, rk5 = Number(r.ranks && r.ranks['5']) || 0;
        h += '<div class="mll-nc-rrow"><span class="mll-nc-rno">제 ' + esc(r.round) + '회</span><span class="mll-nc-rdate">' + esc(fmtHitDate(r.date)) + '</span>'
          + '<span class="mll-nc-rcnt">' + (Number(r.totalSets) || 0).toLocaleString('ko-KR') + '게임</span>'
          + '<span class="mll-nc-rb' + (rk4 ? ' on' : '') + '">4등 ' + rk4 + '</span><span class="mll-nc-rb' + (rk5 ? ' on' : '') + '">5등 ' + rk5 + '</span></div>';
      });
      h += '</div>';
    }
    h += broadcastHTML();
    h += '<p class="mll-nc-legal">※ 실제 구매·수령 확인이 아니에요 · 마켓라이브에서 익명으로 생성된 번호를 동행복권 당첨번호와 자동 대조한 결과예요 (개인정보 0 · 재미·참고용)</p>';
    body.innerHTML = h;
  }
  function openNotice() {
    if (!els || !els.notice) return;
    ui.noticeOpen = true;
    renderNotice();
    els.notice.hidden = false;
    try { els.noticeBody.scrollTop = 0; } catch (_) {}
    try { loadHitStats(); } catch (_) {}
  }
  function closeNotice() {
    if (!ui.noticeOpen) return;
    ui.noticeOpen = false;
    if (els.notice) els.notice.hidden = true;
  }
  /* ── v4.12.89 · 보류 큐(localStorage) · 보낸 결과 해석 단일 헬퍼 ── */
  function pendList() { try { var q = JSON.parse(localStorage.getItem(PEND_KEY) || '[]'); return Array.isArray(q) ? q : []; } catch (_) { return []; } }
  function pendSave(q) {
    try { if (q && q.length) localStorage.setItem(PEND_KEY, JSON.stringify(q.slice(-PEND_MAX))); else localStorage.removeItem(PEND_KEY); } catch (_) {}
  }
  function pendPush(body) { var q = pendList(); q.push(body); pendSave(q); }
  /* 400/413 은 다시 보내도 같은 결과 = 영구 오류(폐기) · 429·5xx·네트워크 오류는 나중에 다시 보낸다(보존) */
  function lottoLogPermanent(res) { return !!res && (res.status === 400 || res.status === 413); }
  function lottoLogPost(body) {
    return fetch(lottoApiBase() + '/log', { method: 'POST', headers: { 'content-type': 'application/json' }, body: body, keepalive: true, cache: 'no-store', mode: 'cors' })
      .then(function (r) { return { ok: !!r.ok, status: Number(r.status) || 0 }; }, function () { return { ok: false, status: 0 }; });
  }
  /* 로그 전송 성공 직후 이 기기의 일치 통계 캐시(5분)를 버려 #admin·공지가 바로 새 숫자를 보게 한다 */
  var lottoHitReloadTmr = 0;
  function lottoLogAfterOk() {
    try { localStorage.removeItem(HIT_KEY); } catch (_) {}
    if (lottoHitReloadTmr) return;
    lottoHitReloadTmr = setTimeout(function () { lottoHitReloadTmr = 0; try { loadHitStats(true); } catch (_) {} }, 1200);
  }
  function logLottoDraws(rec) {
    if (!rec || !rec.games || !rec.games.length) return;
    var sets = rec.games.slice(0, 10).map(function (g) { return { n: g.numbers.slice(0, 6), b: (g.bonus >= 1 && g.bonus <= 45) ? g.bonus : null }; });
    var body = JSON.stringify({ uid: lottoUid(), sets: sets });
    var done = function (res) {
      if (res && res.ok) { lottoLogAfterOk(); return; }
      if (lottoLogPermanent(res)) return;              /* 400/413 만 버림 */
      pendPush(body);                                  /* 429·5xx·네트워크 오류 → 큐에 보존(최대 20건) */
    };
    try { lottoLogPost(body).then(done); } catch (_) { done({ ok: false, status: 0 }); }
  }
  /* v4.12.89 · 이전: 큐를 통째로 지우고 forEach 로 한꺼번에 전송 → 재차 429 맞고 공중분해.
     지금: 한 건씩 순차 전송(건당 250ms) · 성공분만 제거 · 실패분은 남겨 다음 열람 때 다시 보낸다. */
  var lottoFlushing = false;
  function flushPendingLotto() {
    if (lottoFlushing) return;
    var q = pendList(); if (!q.length) return;
    lottoFlushing = true;
    var i = 0, keep = [];
    function finish() {
      lottoFlushing = false;
      var cur = pendList();
      var fresh = cur.length > q.length ? cur.slice(q.length) : [];   /* 전송 중 새로 쌓인 실패분 */
      var out = keep.concat(fresh);
      if (out.length) pendSave(out); else { try { localStorage.removeItem(PEND_KEY); } catch (_) {} }
    }
    function step() {
      if (i >= q.length) { finish(); return; }
      var body = q[i++];
      lottoLogPost(body).then(function (res) {
        if (res && res.ok) lottoLogAfterOk();
        else if (lottoLogPermanent(res)) { /* 400/413 영구 오류만 폐기 */ }
        else keep.push(body);                          /* 429·5xx·네트워크 오류 → 큐에 다시 보존 */
        setTimeout(step, PEND_GAP_MS);
      });
    }
    step();
  }
  function lastHitForShare() {
    var c = hitCache(); var L = c && c.latest;
    if (!L) return null;
    var txt = hitListOf(L.ranks);
    if (!txt) return null;
    return { round: L.round, text: txt, total: Number(L.totalSets) || 0 };
  }
  function lottoApiBase() {
    try { var b = window.ML_LOTTO_API_BASE; if (typeof b === 'string' && b) return b.replace(/\/+$/, ''); } catch (_) {}
    return 'https://chartlive-proxy.chartlive.workers.dev/lotto';
  }
  function fetchJson(url, ms) {
    return new Promise(function (resolve) {
      var done = false, ctl = null, tim = null;
      function fin(r) { if (done) return; done = true; if (tim) clearTimeout(tim); resolve(r); }
      try {
        if (typeof AbortController !== 'undefined') { ctl = new AbortController(); tim = setTimeout(function () { try { ctl.abort(); } catch (_) {} fin({ ok: false, err: 'timeout' }); }, ms || 6500); }
        fetch(url, { method: 'GET', headers: { 'Accept': 'application/json' }, mode: 'cors', cache: 'no-store', signal: ctl ? ctl.signal : undefined })
          .then(function (res) {
            if (!res.ok) { fin({ ok: false, status: res.status }); return; }
            res.json().then(function (j) { fin({ ok: true, data: j }); }, function () { fin({ ok: false, err: 'parse' }); });
          }, function (e) { fin({ ok: false, err: (e && e.name) || 'net' }); });
      } catch (e) { fin({ ok: false, err: 'net' }); }
    });
  }
  function normStores(st) {
    if (!st || typeof st !== 'object') return null;
    function normList(a) {
      if (!Array.isArray(a)) return [];
      var out = [];
      a.forEach(function (s) {
        if (!s) return;
        var nm = String(s.name || s.shop || s.store || '').trim();
        if (!nm) return;
        out.push({ name: nm, type: String(s.type || s.mode || s.auto || '').trim(), addr: String(s.addr || s.address || '').trim() });
      });
      return out;
    }
    var first = normList(st.first || st.firstPlaces || st.win1), second = normList(st.second || st.secondPlaces || st.win2);
    if (!first.length && !second.length) return null;
    return { first: first, second: second };
  }
  function normalizeRound(json) {
    var o = json;
    if (o && typeof o === 'object' && !Array.isArray(o)) {
      if (o.data && typeof o.data === 'object') o = o.data;
      else if (o.result && typeof o.result === 'object') o = o.result;
    }
    if (!o || typeof o !== 'object') return null;
    var nums = o.numbers || o.nums || o.winNumbers || o.winNums || null;
    if (!nums) {
      var keys = ['num1', 'num2', 'num3', 'num4', 'num5', 'num6'], k2 = ['drwNo1', 'drwNo2', 'drwNo3', 'drwNo4', 'drwNo5', 'drwNo6'];
      if (o[keys[0]] != null || o[k2[0]] != null) nums = keys.map(function (k, i) { return o[k] != null ? o[k] : o[k2[i]]; });
    }
    if (typeof nums === 'string') nums = nums.split(/[^0-9]+/).filter(Boolean).map(Number);
    if (!Array.isArray(nums)) return null;
    nums = cleanNums(nums, 6);
    if (nums.length !== 6) return null;
    var bv = o.bonus != null ? o.bonus : (o.bonusNo != null ? o.bonusNo : o.bnusNo);
    var bonus = Math.floor(Number(bv));
    if (!(bonus >= 1 && bonus <= 45)) bonus = null;
    var rv = o.round != null ? o.round : (o.drawNo != null ? o.drawNo : o.drwNo);
    var round = Math.floor(Number(rv));
    if (!(round >= 1)) round = null;
    var date = String(o.date || o.drawDate || o.drwNoDate || '');
    var p1 = o.prize1 != null ? o.prize1 : (o.firstPrize != null ? o.firstPrize : (o.firstWinamnt != null ? o.firstWinamnt : null));
    var w1 = o.winners1 != null ? o.winners1 : (o.firstWinners != null ? o.firstWinners : (o.firstPrzwnerCo != null ? o.firstPrzwnerCo : null));
    return {
      round: round, date: date, numbers: nums, bonus: bonus,
      prize1: (p1 != null && isFinite(Number(p1))) ? Number(p1) : null,
      winners1: (w1 != null && isFinite(Number(w1))) ? Number(w1) : null,
      stores: normStores(o.stores)
    };
  }
  function normalizeStats(json) {
    var o = json;
    if (o && typeof o === 'object' && o.data && typeof o.data === 'object') o = o.data;
    if (!o || typeof o !== 'object') return null;
    function arr(a, hot) {
      if (!Array.isArray(a)) return null;
      var out = [];
      for (var i = 0; i < a.length && out.length < 5; i++) {
        var e = a[i]; if (!e) continue;
        var n = Math.floor(Number(e.n != null ? e.n : (e.num != null ? e.num : e.number)));
        var v = Number(hot ? (e.count != null ? e.count : e.cnt) : (e.miss != null ? e.miss : (e.streak != null ? e.streak : e.gap)));
        if (n >= 1 && n <= 45 && isFinite(v)) out.push({ n: n, v: v });
      }
      return out.length ? out : null;
    }
    var hot = arr(o.hot || o.most || o.hotTop || o.top, true);
    var cold = arr(o.cold || o.longest || o.coldTop || o.miss, false);
    if (!hot && !cold) return null;
    return { hot: hot || [], cold: cold || [] };
  }
  function fmtWon(v) {
    if (v == null || !isFinite(v)) return '-';
    if (v >= 1e8) return (Math.round(v / 1e6) / 100).toFixed(2).replace(/\.00$/, '') + '억 원';
    if (v >= 1e4) return Math.round(v / 1e4).toLocaleString('ko-KR') + '만 원';
    return Math.round(v).toLocaleString('ko-KR') + '원';
  }
  function fmtDateStr(d) {
    var s = String(d || '').trim();
    var m = s.match(/^(\d{4})[-./](\d{1,2})[-./](\d{1,2})/);
    if (m) return m[1] + '.' + pad2(+m[2]) + '.' + pad2(+m[3]);
    if (/^\d{8}$/.test(s)) return s.slice(0, 4) + '.' + s.slice(4, 6) + '.' + s.slice(6, 8);
    return s;
  }
  function judgeGame(nums, winNums, winBonus) {
    var cnt = 0;
    for (var i = 0; i < nums.length; i++) if (winNums.indexOf(nums[i]) >= 0) cnt++;
    var bonusHit = !!(winBonus && nums.indexOf(winBonus) >= 0);
    var rank = 0;
    if (cnt === 6) rank = 1;
    else if (cnt === 5 && bonusHit) rank = 2;
    else if (cnt === 5) rank = 3;
    else if (cnt === 4) rank = 4;
    else if (cnt === 3) rank = 5;
    return { match: cnt, bonusHit: bonusHit, rank: rank };
  }
  function modeClass(t) {
    var s = String(t || '');
    if (/반|semi|s/i.test(s)) return 'semi';
    if (/수동|manual|^m$/i.test(s)) return 'manual';
    if (/자동|auto|^a$/i.test(s)) return 'auto';
    return 'auto';
  }
  function modeLabel(t) {
    var s = String(t || '');
    if (/반|semi/i.test(s)) return '반자동';
    if (/수동|manual|^m$/i.test(s)) return '수동';
    if (/자동|auto|^a$/i.test(s)) return '자동';
    return s || '자동';
  }
  function cmpRowHTML(label, nums, bonus, win, extraLabel) {
    var j = judgeGame(nums, win.numbers, win.bonus);
    var hits = nums.filter(function (n) { return win.numbers.indexOf(n) >= 0; });
    var badge, cls = '';
    if (j.rank) { badge = j.match + '개 일치' + (j.bonusHit ? ' + 보너스' : '') + ' · ' + j.rank + '등!'; cls = 'win'; }
    else if (j.match > 0) { badge = j.match + '개 일치'; cls = 'mid'; }
    else badge = '낙첨';
    var g = { numbers: nums, bonus: bonus ? bonus : null };
    return '<div class="mll-cmp-row">'
      + '<span class="mll-cmp-lb">' + esc(label) + '</span>'
      + '<div class="mll-balls">' + gameBallsHTML(g, hits) + '</div>'
      + '<span class="mll-cmp-badge ' + cls + '">' + esc(badge) + '</span>'
      + '</div>';
  }
  function lookEmptyHTML(reason) {
    /* v4.12.31 · 첫 진입(시도 전)에는 실패 문구 대신 조회 안내 — 실패는 응답이 왔는데 못 받았을 때만 */
    if (!reason) {
      return '<div class="mll-empty">'
        + '<div class="mll-empty-ic" aria-hidden="true">🔎</div>'
        + '<b>회차를 조회해 보세요</b>'
        + '<p>회차 번호를 입력하고 <b>조회</b>를 누르거나 <b>최신 회차</b>를 눌러 보세요.<br>📷 QR로 찍어 두면 내 번호와 바로 대조해 줄게요.</p>'
        + '<p class="mll-empty-sub">동행복권 공식 당첨번호 기준 · 최신 회차는 매주 토요일 밤 갱신</p>'
        + '</div>';
    }
    var sub = '동행복권 조회 서버가 잠시 응답하지 않아요 · 다시 시도해 주세요';
    if (ui.look.round) sub = '요청: 제 ' + ui.look.round + '회 · ' + sub;
    return '<div class="mll-empty">'
      + '<div class="mll-empty-ic" aria-hidden="true">🛰️</div>'
      + '<b>지난 회차를 불러오지 못했어요</b>'
      + '<p>동행복권 서버 응답이 지연되고 있어요.<br>회차 번호를 넣고 다시 조회하거나 📷 QR로 찍어 확인해 보세요.</p>'
      + '<p class="mll-empty-sub">' + esc(sub) + '</p>'
      + '</div>';
  }
  function lookCardHTML(w) {
    var html = '<div class="mll-card">'
      + '<div class="mll-card-hd"><span class="mll-card-round">' + (w.round ? ('제 ' + w.round + '회') : '지난 회차') + '</span><span class="mll-card-date">' + esc(fmtDateStr(w.date) || '추첨일 정보 없음') + ' 추첨</span></div>'
      + '<div class="mll-card-balls">';
    for (var i = 0; i < w.numbers.length; i++) html += ballHTML(w.numbers[i]);
    if (w.bonus) html += '<span class="mll-plus" aria-hidden="true">+</span>' + ballHTML(w.bonus, 'bn');
    html += '</div>';
    html += '<div class="mll-prize">'
      + '<div><span>1등 당첨금</span><b>' + (w.prize1 != null ? esc(fmtWon(w.prize1)) : '-') + '</b></div>'
      + '<div><span>1등 당첨자</span><b>' + (w.winners1 != null ? esc(w.winners1.toLocaleString('ko-KR')) + '명' : '-') + '</b></div>'
      + '</div>';
    /* v4.12.51 · 🎯 이 회차 생성 번호 중 일치 (생성 세트 전체 대조 요약) */
    try {
      var hc = hitCache();
      var hr = null;
      if (hc && hc.recent) { for (var hi = 0; hi < hc.recent.length; hi++) { if (Number(hc.recent[hi].round) === Number(w.round)) { hr = hc.recent[hi]; break; } } }
      if (!hr && hc && hc.latest && Number(hc.latest.round) === Number(w.round)) hr = hc.latest;
      if (hr) {
        var hlist = hitListOf(hr.ranks), htot = Number(hr.totalSets) || 0;
        html += '<div class="mll-hitagg">📊 이 회차 <b>생성 번호 중 일치</b> — 전체 <b>' + htot.toLocaleString('ko-KR') + '게임</b> 대조'
          + (hlist ? ' · <b>' + esc(hlist) + '</b>' : ' · 아직 없음')
          + '<i>※ 마켓라이브에서 생성된 번호 중 동행복권 당첨번호와 일치한 건수 (실제 구매·당첨과 무관)</i></div>';
      }
    } catch (_) {}
    /* 내 최근 번호 대조 */
    var rec = state.recent && state.recent[0];
    if (rec && rec.games && rec.games.length) {
      html += '<div class="mll-cmp"><div class="mll-cmp-h"><span>🆚 내 최근 뽑은 번호 대조</span><em>' + esc(kstShort(rec.ts)) + ' · ' + rec.games.length + '게임</em></div>';
      rec.games.forEach(function (gg) { html += cmpRowHTML(gg.label, gg.numbers, gg.bonus, w); });
      html += '</div>';
    }
    /* QR 티켓 대조 */
    var tk = ui.look.ticket;
    if (tk && Array.isArray(tk.games) && tk.games.length) {
      html += '<div class="mll-cmp"><div class="mll-cmp-h"><span>📷 QR 티켓 당첨 확인</span><em>제 ' + esc(tk.drawNo) + '회 · ' + tk.games.length + '게임</em></div>';
      tk.games.forEach(function (tg, ti) {
        var j = judgeGame(tg.nums, w.numbers, w.bonus);
        var hits = tg.nums.filter(function (n) { return w.numbers.indexOf(n) >= 0; });
        var badge, cls = '';
        if (j.rank) { badge = j.rank + '등' + (j.bonusHit && j.rank === 2 ? ' (5+보너스)' : '') + ' · ' + j.match + '개'; cls = 'win'; }
        else if (j.match > 0) { badge = j.match + '개 일치 · 낙첨'; cls = 'mid'; }
        else badge = '낙첨';
        html += '<div class="mll-cmp-row">'
          + '<span class="mll-cmp-lb">' + esc((ti + 1) + '게임') + '</span>'
          + '<div class="mll-balls">' + gameBallsHTML({ numbers: tg.nums, bonus: null }, hits) + '</div>'
          + '<span class="mll-cmp-badge ' + cls + '">' + esc(modeLabel(tg.mode)) + ' · ' + esc(badge) + '</span>'
          + '</div>';
      });
      html += '</div>';
    }
    html += '</div>';   /* /card */
    /* 🏪 1·2등 배출점 (접힘) */
    html += '<div class="mll-stores">'
      + '<button type="button" class="mll-stores-t' + (ui.look.storesOpen ? ' open' : '') + '" id="mllStoresToggle" data-mll-openstore="1" aria-expanded="' + (ui.look.storesOpen ? 'true' : 'false') + '">🏪 1·2등 배출점 <i style="font-style:normal;font-size:10.5px;font-weight:700;color:#8e9bb0;margin-left:4px;">' + (w.stores ? ((w.stores.first.length + w.stores.second.length) + '곳') : '준비 중') + '</i><span>▾</span></button>';
    if (ui.look.storesOpen) {
      html += '<div class="mll-stores-body">';
      if (w.stores) {
        html += '<div class="mll-store-group"><div class="mll-store-gh">🥇 1등 배출점 <i>' + w.stores.first.length + '곳</i></div>';
        if (w.stores.first.length) {
          html += '<div class="mll-store-list">' + w.stores.first.map(function (s) {
            return '<div class="mll-store"><span class="mll-mode ' + modeClass(s.type) + '">' + esc(modeLabel(s.type)) + '</span><div class="mll-store-n"><b>' + esc(s.name) + '</b>' + (s.addr ? '<span>' + esc(s.addr) + '</span>' : '') + '</div></div>';
          }).join('') + '</div>';
        } else html += '<div class="mll-store-empty">1등 배출점 정보가 없어요.</div>';
        html += '</div><div class="mll-store-group"><div class="mll-store-gh">🥈 2등 배출점 <i>' + w.stores.second.length + '곳</i></div>';
        if (w.stores.second.length) {
          html += '<div class="mll-store-list">' + w.stores.second.map(function (s) {
            return '<div class="mll-store"><span class="mll-mode ' + modeClass(s.type) + '">' + esc(modeLabel(s.type)) + '</span><div class="mll-store-n"><b>' + esc(s.name) + '</b>' + (s.addr ? '<span>' + esc(s.addr) + '</span>' : '') + '</div></div>';
          }).join('') + '</div>';
        } else html += '<div class="mll-store-empty">2등 배출점 정보가 없어요.</div>';
        html += '</div>';
      } else {
        html += '<div class="mll-store-empty">배출점 정보가 아직 없어요.<br>추첨 직후에는 1·2등 배출점(자동·수동·반자동) 정보가 조금 늦게 올라올 수 있어요.</div>';
      }
      html += '</div>';
    }
    html += '</div>';
    return html;
  }
  function statsHTML() {
    var st = ui.look.stats;
    var html = '<div class="mll-stats" id="mllLookStats">'
      + '<div class="mll-stats-hd"><b>📊 최다·최장 미출현 번호 통계</b><button type="button" data-mll-statload="1">' + (ui.look.statsLoading ? '불러오는 중…' : (st ? '새로고침' : '통계 불러오기')) + '</button></div>';
    if (ui.look.statsLoading) {
      html += '<div class="mll-loading"><span class="mll-spin"></span>통계를 불러오는 중…</div>';
    } else if (st) {
      html += '<div class="mll-stat-g"><div class="mll-stat-gh">🔥 최다 출현 HOT TOP 5</div><div class="mll-stat-row">';
      (st.hot || []).forEach(function (e) { html += '<button type="button" class="mll-stat-b" data-mll-snum="' + e.n + '">' + ballHTML(e.n) + '<em>' + e.v + '회</em></button>'; });
      if (!(st.hot || []).length) html += '<div class="mll-store-empty">집계된 HOT 번호가 없어요.</div>';
      html += '</div></div><div class="mll-stat-g"><div class="mll-stat-gh cold">🧊 최장 미출현 COLD TOP 5</div><div class="mll-stat-row">';
      (st.cold || []).forEach(function (e) { html += '<button type="button" class="mll-stat-b" data-mll-snum="' + e.n + '">' + ballHTML(e.n) + '<em>' + e.v + '회 연속</em></button>'; });
      if (!(st.cold || []).length) html += '<div class="mll-store-empty">집계된 COLD 번호가 없어요.</div>';
      html += '</div></div>';
      if (ui.statPick) {
        html += '<div class="mll-stat-pick"><b>' + ui.statPick + '번 반영 →</b>'
          + '<button type="button" class="pf" data-mll-pickaction="fixed" data-mll-pn="' + ui.statPick + '">🎯 고정수</button>'
          + '<button type="button" class="pe" data-mll-pickaction="exclude" data-mll-pn="' + ui.statPick + '">🚫 제외수</button>'
          + '<button type="button" class="ghost" data-mll-pickaction="cancel" style="color:#b9c4d8!important;background:rgba(255,255,255,.06)!important;flex:0 0 auto;padding:0 10px;">✕</button>'
          + '</div>';
      } else {
        html += '<p class="mll-store-empty" style="margin-top:8px;">번호를 탭하면 고정수·제외수로 바로 반영할 수 있어요.</p>';
      }
    } else if (!ui.look.statsErr) {
      /* v4.12.31 · 아직 시도 전 — 실패 문구 대신 안내 */
      html += '<div class="mll-empty" style="padding:18px 12px;">'
        + '<b style="font-size:13px;">번호별 출현 통계</b>'
        + '<p><b>통계 불러오기</b>를 누르면 전체 회차 기준 <b>🔥 최다 출현 TOP 5</b>와 <b>🧊 최장 미출현 TOP 5</b>가 여기에 표시되고, 번호를 탭해 🎯 고정수·🚫 제외수로 바로 반영할 수 있어요.</p>'
        + '</div>';
    } else {
      html += '<div class="mll-empty" style="padding:18px 12px;">'
        + '<b style="font-size:13px;">통계를 불러오지 못했어요</b>'
        + '<p>동행복권 조회 서버가 잠시 응답하지 않아요.<br>다시 시도하면 전체 회차 기준 <b>🔥 최다 출현 TOP 5</b>와 <b>🧊 최장 미출현 TOP 5</b>가 여기에 표시되고, 번호를 탭해 🎯 고정수·🚫 제외수로 바로 반영할 수 있어요.</p>'
        + '</div>';
    }
    html += '</div>';
    return html;
  }
  function renderLookResultOnly() {
    if (!els.lookBody) return;
    var host = $('#mllLookRes', els.lookBody);
    if (!host) { renderLookView(); return; }
    var html = '';
    if (ui.look.loading) html = '<div class="mll-card"><div class="mll-loading"><span class="mll-spin"></span>당첨번호를 불러오는 중…</div></div>';
    else if (ui.look.data) html = lookCardHTML(ui.look.data);
    else html = lookEmptyHTML(ui.look.error);
    host.innerHTML = html;
  }
  function renderLookView() {
    if (!els.lookBody) return;
    els.lookBody.innerHTML = '<div id="mllLookRes"></div>' + statsHTML();
    renderLookResultOnly();
  }
  function renderStatsOnly() {
    if (!els.lookBody) return;
    var st = $('#mllLookStats', els.lookBody);
    if (st) { st.outerHTML = statsHTML(); return; }
    var res = $('#mllLookRes', els.lookBody);
    var resHtml = res ? res.innerHTML : '';
    els.lookBody.innerHTML = '<div id="mllLookRes">' + resHtml + '</div>' + statsHTML();
  }
  async function fetchRound(round) {
    var rr = Math.floor(Number(round));
    if (!(rr >= 1)) { toast('회차를 숫자로 입력해 주세요 (예: 1146)'); return; }
    ui.look.loading = true; ui.look.error = null; ui.look.round = rr; ui.look.data = null; ui.look.storesOpen = false; ui.look.tried = 1;
    renderLookView();
    var res = await fetchJson(lottoApiBase() + '?round=' + rr, 6500);
    ui.look.loading = false;
    var norm = res.ok ? normalizeRound(res.data) : null;
    if (norm) { ui.look.data = norm; ui.look.error = null; if (norm.round) ui.look.round = norm.round; }
    else ui.look.error = res.ok ? 'parse' : (res.status || res.err || 'net');
    if (ui.tab === 'look') renderLookResultOnly();
    if (norm) toast('제 ' + rr + '회 당첨번호를 불러왔어요');
    else toast('조회에 실패했어요 · 잠시 뒤 다시 시도해 주세요', 2200);
  }
  async function fetchLatest() {
    ui.look.loading = true; ui.look.error = null; ui.look.data = null; ui.look.round = null; ui.look.storesOpen = false; ui.look.tried = 1;
    renderLookView();
    var res = await fetchJson(lottoApiBase() + '/latest', 6500);
    ui.look.loading = false;
    var norm = res.ok ? normalizeRound(res.data) : null;
    if (norm) {
      ui.look.data = norm; ui.look.error = null; ui.look.round = norm.round || null;
      if (norm.round) els.lookRound.value = String(norm.round);
    } else ui.look.error = res.ok ? 'parse' : (res.status || res.err || 'net');
    if (ui.tab === 'look') renderLookResultOnly();
    if (norm) toast('최신 회차' + (norm.round ? ' (제 ' + norm.round + '회)' : '') + '를 불러왔어요');
    else toast('조회에 실패했어요 · 잠시 뒤 다시 시도해 주세요', 2200);
  }
  async function fetchStats() {
    if (ui.look.statsLoading) return;
    ui.look.statsLoading = true; ui.statPick = null;
    renderStatsOnly();
    var res = await fetchJson(lottoApiBase() + '/stats', 6500);
    ui.look.statsLoading = false;
    var norm = res.ok ? normalizeStats(res.data) : null;
    if (norm) { ui.look.stats = norm; ui.look.statsErr = 0; }
    else { ui.look.statsErr = 1; toast('통계를 불러오지 못했어요 · 잠시 뒤 다시 시도해 주세요', 2200); }
    if (ui.tab === 'look') renderStatsOnly();
  }

  /* ── 📷 QR 파서 · 스캐너 (100% 클라이언트 · 0원) ──────────────── */
  var qrState = { stream: null, raf: 0, running: false, detector: null };
  function parseLottoQR(text) {
    if (!text) return null;
    var s = String(text).trim();
    if (!s) return null;
    var m = s.match(/[?&]v=([^&#\s]+)/i);
    var v = m ? m[1] : s;
    try { v = decodeURIComponent(v); } catch (_) {}
    v = v.replace(/\s+/g, '');
    var modeMap = { m: '수동', q: '자동', s: '반자동', n: '자동', a: '자동', r: '자동' };
    var dm = v.match(/^(\d{2,5})/);
    if (!dm) return null;
    var drawNo = Math.floor(Number(dm[1])), rest = v.slice(dm[0].length);
    var games = [], re = /([a-zA-Z]?)(\d{12})/g, mm;
    while ((mm = re.exec(rest))) {
      var letter = (mm[1] || '').toLowerCase(), dig = mm[2], nums = [];
      var ok = true;
      for (var i = 0; i < 6; i++) {
        var n = Math.floor(Number(dig.slice(i * 2, i * 2 + 2)));
        if (!(n >= 1 && n <= 45)) { ok = false; break; }
        nums.push(n);
      }
      if (!ok || cleanNums(nums, 6).length !== 6) continue;
      games.push({ nums: nums, mode: modeMap[letter] || '자동' });
    }
    if (!games.length) return null;
    return { drawNo: drawNo, games: games.slice(0, 10) };
  }
  function ensureQrDom() {
    if (els.qr) return;
    var d = document.createElement('div');
    d.className = 'mll-qr'; d.id = 'mllQr'; d.hidden = true;
    d.innerHTML = ''
      + '<div class="mll-qr-hd"><b>📷 QR 당첨 확인</b><button type="button" class="mll-icbtn" id="mllQrClose" aria-label="닫기">✕</button></div>'
      + '<div class="mll-qr-view" id="mllQrView"><video id="mllQrVideo" playsinline muted></video><div class="mll-qr-camico" aria-hidden="true">📷</div><div class="mll-qr-frame" aria-hidden="true"></div></div>'
      + '<p class="mll-qr-msg" id="mllQrMsg">동행복권 티켓 QR을 사각형 안에 맞춰 주세요.</p>'
      + '<div class="mll-qr-acts">'
      +   '<button type="button" class="mll-btn ghost" id="mllQrPhoto">🖼 사진으로 확인</button>'
      +   '<button type="button" class="mll-btn ghost" id="mllQrClose2">닫기</button>'
      + '</div>'
      + '<div class="mll-qr-paste"><input id="mllQrUrl" type="text" placeholder="QR 링크 붙여넣기 (dhlottery.co.kr/...)" aria-label="QR 링크 직접 입력" autocomplete="off"><button type="button" id="mllQrUrlGo">확인</button></div>'
      + '<input type="file" id="mllQrFile" accept="image/*" hidden>'
      + '<p class="mll-qr-note">카메라·사진은 이 기기 안에서만 처리되며 어디에도 전송·저장되지 않아요.</p>';
    els.modal.appendChild(d);
    els.qr = d;
    els.qrClose = $('#mllQrClose', d); els.qrClose2 = $('#mllQrClose2', d);
    els.qrVideo = $('#mllQrVideo', d); els.qrMsg = $('#mllQrMsg', d);
    els.qrPhoto = $('#mllQrPhoto', d); els.qrUrl = $('#mllQrUrl', d); els.qrUrlGo = $('#mllQrUrlGo', d); els.qrFile = $('#mllQrFile', d);
    els.qrClose.addEventListener('click', function () { closeQr(); });
    els.qrClose2.addEventListener('click', function () { closeQr(); });
    els.qrPhoto.addEventListener('click', function () { try { els.qrFile.click(); } catch (_) {} });
    els.qrUrlGo.addEventListener('click', function () { handleQrText(els.qrUrl.value || ''); });
    els.qrUrl.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); handleQrText(els.qrUrl.value || ''); } });
    els.qrFile.addEventListener('change', onQrFile);
  }
  function qrMsg(t, warn) { if (!els.qrMsg) return; els.qrMsg.textContent = t; els.qrMsg.classList.toggle('warn', !!warn); }
  async function openQr() {
    ensureQrDom();
    els.qr.hidden = false;
    els.qrUrl.value = '';
    qrMsg('동행복권 티켓 QR을 사각형 안에 맞춰 주세요.');
    try {
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        qrMsg('이 브라우저는 카메라를 열 수 없어요 · 🖼 사진으로 확인하거나 QR 링크를 붙여넣어 주세요.', true);
        return;
      }
      var st = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false });
      qrState.stream = st;
      els.qrVideo.srcObject = st;
      try { await els.qrVideo.play(); } catch (_) {}
      try { if (typeof window.BarcodeDetector === 'function') qrState.detector = new window.BarcodeDetector({ formats: ['qr_code'] }); } catch (_) { qrState.detector = null; }
      if (qrState.detector) { qrState.running = true; qrLoop(); }
      else qrMsg('카메라는 열렸지만 이 브라우저는 QR 자동 인식을 지원하지 않아요 · 🖼 사진으로 확인하거나 QR 링크를 붙여넣어 주세요.', true);
    } catch (e) {
      qrMsg('카메라를 열 수 없어요(권한 거부·미지원) · 🖼 사진으로 확인하거나 QR 링크를 붙여넣어 주세요.', true);
    }
  }
  async function qrLoop() {
    if (!qrState.running || !els.qr || els.qr.hidden) return;
    try {
      if (qrState.detector && els.qrVideo && els.qrVideo.readyState >= 2) {
        var codes = await qrState.detector.detect(els.qrVideo);
        if (codes && codes.length && codes[0].rawValue) { handleQrText(codes[0].rawValue); return; }
      }
    } catch (_) {}
    qrState.raf = setTimeout(qrLoop, 260);
  }
  function stopQr() {
    qrState.running = false;
    if (qrState.raf) { clearTimeout(qrState.raf); qrState.raf = 0; }
    if (qrState.stream) {
      try { qrState.stream.getTracks().forEach(function (t) { try { t.stop(); } catch (_) {} }); } catch (_) {}
      qrState.stream = null;
    }
    if (els.qrVideo) { try { els.qrVideo.pause(); } catch (_) {} try { els.qrVideo.srcObject = null; } catch (_) {} }
  }
  function closeQr() { stopQr(); if (els.qr) els.qr.hidden = true; }
  async function onQrFile(e) {
    var f = e.target && e.target.files && e.target.files[0];
    if (!f) return;
    try {
      if (typeof window.BarcodeDetector !== 'function') { qrMsg('이 브라우저는 사진 속 QR 인식을 지원하지 않아요 · QR 링크를 붙여넣어 주세요.', true); return; }
      qrMsg('사진에서 QR을 찾는 중…');
      var bmp = null;
      try { bmp = await createImageBitmap(f); } catch (_) { bmp = null; }
      if (!bmp) { qrMsg('사진을 읽지 못했어요. 다른 사진으로 시도해 주세요.', true); return; }
      var det = new window.BarcodeDetector({ formats: ['qr_code'] });
      var codes = await det.detect(bmp);
      if (codes && codes.length && codes[0].rawValue) handleQrText(codes[0].rawValue);
      else qrMsg('사진에서 QR을 찾지 못했어요 · QR이 크게 나오게 다시 찍어 주세요.', true);
    } catch (_) { qrMsg('사진에서 QR을 찾지 못했어요 · QR 링크를 붙여넣어 주세요.', true); }
    try { e.target.value = ''; } catch (_) {}
  }
  function handleQrText(text) {
    var p = parseLottoQR(text);
    if (!p) { qrMsg('QR에서 로또 번호를 찾지 못했어요 · 동행복권 QR을 다시 찍어 주세요.', true); return; }
    closeQr();
    ui.look.ticket = p;
    if (ui.tab !== 'look') switchTab('look');
    if (els.lookRound) els.lookRound.value = String(p.drawNo || '');
    toast('📷 QR 인식! 제 ' + p.drawNo + '회 · ' + p.games.length + '게임', 2200);
    fetchRound(p.drawNo);
  }
  /* ────────────────────────────────────────────────────────────────
     14) 추가 CSS (탭 · 기운 배지 · 지난 번호 · QR · 통계) · 이벤트 바인딩
     ──────────────────────────────────────────────────────────────── */
  var CSS_EXTRA = [
    /* v4.12.51 · 🎯 생성 번호 중 일치 배지(상단 슬림 바) — 0건이면 은은한 회색 */
    '.mll-hitbar{display:flex;align-items:center;justify-content:center;gap:5px;flex:0 0 auto;margin:0 14px 6px;padding:5px 10px;border-radius:10px;font-family:inherit;font-size:11px;font-weight:800;letter-spacing:-.2px;color:#ffe7b0;background:linear-gradient(180deg,rgba(245,196,81,.12),rgba(245,196,81,.05));border:1px solid rgba(245,196,81,.34);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-hitbar.zero{color:#9aa7bd;background:rgba(255,255,255,.035);border-color:rgba(255,255,255,.09);}',
    '.mll-hitbar[hidden]{display:none!important;}',
    /* v4.12.84 · 🏆 1~3등 일치 공지 버튼(황금 강조) · 📺 추첨 생방송 공식 링크(토 20:35 LIVE) · 번호 비교 모달 */
    '.mll-hitbar.gold{justify-content:space-between;color:#1a1206;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e);border-color:rgba(255,231,176,.8);box-shadow:0 6px 18px rgba(245,196,81,.26),inset 0 0 0 1px rgba(255,236,180,.28);animation:mllGoldPulse 1.9s ease-in-out infinite;}',
    '.mll-hitbar.gold .mll-hitbar-go{color:#3d2a05;}',
    '.mll-hitbar-t{flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}',
    '.mll-hitbar-go{flex:0 0 auto;font-style:normal;font-weight:850;font-size:10px;opacity:.86;margin-left:6px;white-space:nowrap;font-variant-numeric:tabular-nums;}',
    '@keyframes mllGoldPulse{0%,100%{box-shadow:0 6px 18px rgba(245,196,81,.22),inset 0 0 0 1px rgba(255,236,180,.24);}50%{box-shadow:0 6px 24px rgba(245,196,81,.5),inset 0 0 0 1px rgba(255,236,180,.5);}}',
    '.mll-livebar{display:flex;align-items:center;gap:8px;flex:0 0 auto;margin:0 14px 6px;padding:5px 10px;border-radius:11px;text-decoration:none;background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);color:#dfe7f5;}',
    '.mll-livebar:active{transform:scale(.985);}',
    '.mll-livebar-ic{flex:0 0 auto;font-size:15px;line-height:1;}',
    '.mll-livebar-tx{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:1px;text-align:left;}',
    '.mll-livebar-top{display:flex;align-items:center;gap:6px;min-width:0;}',
    '.mll-livebar-tx b{min-width:0;font-size:11.5px;font-weight:850;color:#e8eefb;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-livebar-tx small{font-size:9.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-livebar-badge{flex:0 0 auto;padding:3px 7px;border-radius:999px;font-size:9.5px;font-weight:900;color:#fff;background:linear-gradient(135deg,#ff5a5f,#d21f2b);box-shadow:0 0 12px rgba(255,90,95,.55);white-space:nowrap;animation:mllLivePulse 1.2s ease-in-out infinite;}',
    '.mll-livebar.live{background:linear-gradient(180deg,rgba(255,90,95,.16),rgba(255,90,95,.05));border-color:rgba(255,120,120,.6);}',
    '.mll-livebar.live .mll-livebar-tx small{color:#ffc9c9;}',
    '@keyframes mllLivePulse{0%,100%{opacity:1;}50%{opacity:.62;}}',
    '.mll-notice{position:absolute;inset:0;z-index:32;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.985),rgba(6,10,20,.995));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);}',
    '.mll-notice-hd{flex:0 0 auto;display:flex;align-items:center;gap:8px;padding:12px 14px 10px;border-bottom:1px solid rgba(255,255,255,.08);}',
    '.mll-notice-hd b{flex:1 1 auto;font-size:15px;font-weight:850;color:#ffe7b0;letter-spacing:-.35px;}',
    '.mll-notice-body{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:10px 14px calc(16px + env(safe-area-inset-bottom,0px));display:flex;flex-direction:column;gap:8px;}',
    '.mll-nc-hero{padding:10px 11px;border-radius:14px;background:linear-gradient(170deg,rgba(245,196,81,.14),rgba(15,23,44,.7) 48%,rgba(10,16,30,.86));border:1px solid rgba(245,196,81,.36);}',
    '.mll-nc-kick{font-size:10.5px;font-weight:800;color:#9aa7bd;}',
    '.mll-nc-sum{margin:3px 0 0;font-size:12.5px;font-weight:750;color:#e8eefb;letter-spacing:-.2px;word-break:keep-all;}',
    '.mll-nc-sum b{color:#ffe7b0;font-weight:900;}',
    '.mll-nc-rks{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;margin-top:8px;}',
    '.mll-nc-rk{display:flex;flex-direction:column;align-items:center;gap:1px;padding:5px 0 4px;border-radius:9px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.08);}',
    '.mll-nc-rk span{font-size:9.5px;font-weight:750;color:#9aa7bd;}',
    '.mll-nc-rk b{font-size:13px;font-weight:900;color:#fff3d6;font-variant-numeric:tabular-nums;}',
    '.mll-nc-rk.top{border-color:rgba(245,196,81,.42);background:rgba(245,196,81,.1);}',
    '.mll-nc-rk.top b{color:#ffe7b0;}',
    '.mll-nc-list{display:flex;flex-direction:column;gap:8px;}',
    '.mll-nc-card{padding:9px 10px 8px;border-radius:14px;background:linear-gradient(170deg,rgba(255,255,255,.06),rgba(255,255,255,.02));border:1px solid rgba(245,196,81,.3);}',
    '.mll-nc-card.r1{border-color:rgba(255,207,92,.68);background:linear-gradient(170deg,rgba(245,196,81,.16),rgba(15,23,44,.7) 46%,rgba(10,16,30,.86));}',
    '.mll-nc-card.r2{border-color:rgba(200,212,230,.5);}',
    '.mll-nc-card.r3{border-color:rgba(205,140,90,.5);}',
    '.mll-nc-chd{display:flex;align-items:center;gap:6px;margin-bottom:6px;}',
    '.mll-nc-rank{flex:0 0 auto;padding:2px 8px;border-radius:999px;font-size:10.5px;font-weight:900;letter-spacing:-.2px;}',
    '.mll-nc-rank.r1{color:#1a1206;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e);}',
    '.mll-nc-rank.r2{color:#141c2c;background:linear-gradient(135deg,#f2f6ff,#c3cedd 55%,#9aa8bd);}',
    '.mll-nc-rank.r3{color:#241105;background:linear-gradient(135deg,#ffd9b0,#d8915a 55%,#b06a35);}',
    '.mll-nc-chd b{font-size:13px;font-weight:900;color:#fff3d6;letter-spacing:-.3px;}',
    '.mll-nc-chd em{margin-left:auto;font-style:normal;font-size:10px;font-weight:700;color:#9aa7bd;font-variant-numeric:tabular-nums;white-space:nowrap;}',
    '.mll-nc-row{display:flex;align-items:center;gap:6px;padding:2px 0;}',
    '.mll-nc-lb{flex:0 0 auto;width:42px;font-size:10px;font-weight:850;color:#9aa7bd;white-space:nowrap;}',
    '.mll-nc-balls{flex:1 1 auto;gap:3px;}',
    '.mll-nc-balls .mll-ball{width:24px;height:24px;font-size:11px;}',
    '.mll-nc-balls .mll-ball.hit{box-shadow:inset -2px -3px 4px rgba(0,0,0,.28),inset 1px 1px 2px rgba(255,255,255,.35),0 0 0 2px #ffe7b0,0 0 10px rgba(245,196,81,.75);}',
    '.mll-nc-myballs .mll-ball.bn:not(.hit){box-shadow:inset -2px -3px 4px rgba(0,0,0,.28),inset 1px 1px 2px rgba(255,255,255,.35),0 2px 4px rgba(0,0,0,.4);}',   /* v4.12.84 · 보너스 불일치 공은 황금 링 없음(맞은 공만 강조) */
    '.mll-nc-hnote{margin:4px 0 0;font-size:10.5px;font-weight:750;color:#c7d0e2;}',
    '.mll-nc-hnote i{display:block;margin-top:1px;font-style:normal;font-size:9.5px;font-weight:650;color:#7d8aa0;}',
    '.mll-nc-empty{display:flex;flex-direction:column;align-items:center;text-align:center;padding:18px 14px 16px;border-radius:14px;background:rgba(255,255,255,.04);border:1px dashed rgba(245,196,81,.32);}',
    '.mll-nc-empty-ic{width:46px;height:46px;border-radius:14px;display:grid;place-items:center;font-size:22px;background:rgba(245,196,81,.1);border:1px solid rgba(245,196,81,.32);margin-bottom:8px;}',
    '.mll-nc-empty b{font-size:13.5px;font-weight:850;color:#fff3d6;letter-spacing:-.25px;}',
    '.mll-nc-empty p{margin:5px 0 0;font-size:11.5px;font-weight:650;color:#9aa7bd;line-height:1.5;word-break:keep-all;}',
    '.mll-nc-recent{padding:9px 10px 7px;border-radius:14px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.09);}',
    '.mll-nc-recent-h{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:5px;}',
    '.mll-nc-recent-h b{font-size:12px;font-weight:850;color:#fff3d6;}',
    '.mll-nc-recent-h em{font-style:normal;font-size:9.5px;font-weight:700;color:#7d8aa0;white-space:nowrap;}',
    '.mll-nc-rrow{display:flex;align-items:center;gap:5px;padding:4px 0;border-top:1px solid rgba(255,255,255,.06);font-size:10.5px;font-weight:750;color:#c7d0e2;white-space:nowrap;}',
    '.mll-nc-rno{font-weight:850;color:#e8eefb;}',
    '.mll-nc-rdate{color:#7d8aa0;font-size:9.5px;}',
    '.mll-nc-rcnt{margin-left:auto;color:#8e9bb0;font-size:9.5px;font-variant-numeric:tabular-nums;}',
    '.mll-nc-rb{padding:2px 6px;border-radius:7px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08);color:#8e9bb0;font-size:9.5px;font-weight:850;}',
    '.mll-nc-rb.on{color:#ffe7b0;border-color:rgba(245,196,81,.45);background:rgba(245,196,81,.12);}',
    '.mll-nc-live{display:flex;flex-direction:column;gap:5px;padding:8px 9px 7px;border-radius:14px;background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);}',
    '.mll-nc-live.on{border-color:rgba(255,120,120,.6);background:linear-gradient(180deg,rgba(255,90,95,.15),rgba(255,90,95,.04));}',
    '.mll-nc-livebtn{display:flex;align-items:center;gap:8px;text-decoration:none;color:#e8eefb;min-width:0;}',
    '.mll-nc-liveic{flex:0 0 auto;font-size:17px;}',
    '.mll-nc-livetx{min-width:0;display:flex;flex-direction:column;gap:1px;text-align:left;}',
    '.mll-nc-livetx b{font-size:12.5px;font-weight:850;color:#fff3d6;letter-spacing:-.2px;}',
    '.mll-nc-livetx small{font-size:10px;font-weight:700;color:#9aa7bd;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-nc-prog{font-size:10px;font-weight:750;color:#9fb7e8;text-decoration:none;align-self:flex-start;}',
    '.mll-nc-legal{margin:2px 0 0;font-size:9.5px;font-weight:650;color:#6f7d98;line-height:1.55;word-break:keep-all;text-align:center;}',
    '.mll-hitagg{margin:8px 0 0;padding:7px 9px;border-radius:9px;font-size:10.5px;font-weight:750;line-height:1.5;color:#c7d0e2;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.075);word-break:keep-all;}',
    '.mll-hitagg b{color:#ffe7b0;font-weight:850;}',
    '.mll-hitagg i{display:block;font-style:normal;font-size:9.5px;font-weight:700;color:#7d8aa0;margin-top:3px;}',
    '.mll-tabs{display:flex;align-items:center;gap:6px;padding:0 14px 5px;flex:0 0 auto;min-width:0;}',
    '.mll-tab{height:30px;padding:0 12px;border-radius:11px;font-size:12px;font-weight:800;letter-spacing:-.3px;color:#9aa7bd!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.085)!important;display:inline-flex;align-items:center;gap:5px;white-space:nowrap;flex:0 0 auto;}',
    '.mll-tab.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;box-shadow:0 6px 16px rgba(245,196,81,.22);}',
    '.mll-tabs-note{margin-left:auto;font-size:10.5px;font-weight:700;color:#7d8aa0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-view{width:100%;flex:0 0 auto;}',
    '.mll-aura{margin-top:6px;padding:7px 10px;border-radius:11px;font-size:11.5px;font-weight:750;color:#ffe7b0;text-align:center;letter-spacing:-.2px;background:linear-gradient(180deg,rgba(245,196,81,.16),rgba(245,196,81,.06));border:1px solid rgba(245,196,81,.45);animation:mllAura .3s ease;word-break:keep-all;}',
    '.mll-aura b{font-weight:900;color:#fff3d6;}',
    '@keyframes mllAura{from{opacity:0;transform:translateY(-4px);}to{opacity:1;transform:none;}}',
    '.mll-ball.hit{box-shadow:inset -2px -3px 4px rgba(0,0,0,.28),inset 1px 1px 2px rgba(255,255,255,.35),0 0 0 2px #ffe7b0,0 0 10px rgba(245,196,81,.7);}',
    '.mll-main-row{display:flex;gap:7px;}',
    '.mll-main-row .mll-btn{flex:1 1 0;width:auto;min-width:0;padding:0 8px;font-size:13.5px;}',
    '.mll-btn.aura{color:#ffe7b0!important;background:linear-gradient(180deg,rgba(140,110,240,.24),rgba(140,110,240,.09))!important;border:1px solid rgba(170,150,255,.55)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 6px 16px rgba(0,0,0,.25);}',
    '.mll-btn.mix.skip{font-size:12.2px!important;}',
    /* 지난 번호 */
    '.mll-look-top{display:flex;gap:6px;align-items:center;padding-top:2px;}',
    '.mll-look-lb{flex:0 0 auto;font-size:11.5px;font-weight:800;color:#9aa7bd;}',
    '.mll-look-in{flex:1 1 auto;min-width:0;height:38px;padding:0 11px;border-radius:11px;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.14);color:#f4f7ff;font-size:13px;font-weight:800;font-family:inherit;letter-spacing:-.2px;outline:none;-webkit-appearance:none;}',
    '.mll-look-in::placeholder{color:#6f7d98;font-weight:700;}',
    '.mll-look-in:focus{border-color:rgba(245,196,81,.65);box-shadow:0 0 0 3px rgba(245,196,81,.13);}',
    '.mll-look-go{flex:0 0 auto;height:38px;padding:0 16px;border-radius:11px;font-size:13px;font-weight:900;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.7)!important;}',
    '.mll-look-btns{display:flex;gap:6px;margin-top:7px;}',
    '.mll-look-btns button{flex:1 1 0;height:38px;border-radius:11px;font-size:12px;font-weight:800;letter-spacing:-.2px;color:#ffe7b0!important;background:rgba(245,196,81,.1)!important;border:1px solid rgba(245,196,81,.42)!important;display:inline-flex;align-items:center;justify-content:center;gap:5px;white-space:nowrap;min-width:0;}',
    '.mll-look-btns button.qr{color:#1a1206!important;background:linear-gradient(135deg,#fff0c6,#f5c451)!important;border-color:rgba(255,231,176,.75)!important;box-shadow:0 6px 16px rgba(245,196,81,.2);}',
    '.mll-look-body{margin-top:10px;display:flex;flex-direction:column;gap:10px;}',
    '.mll-empty{display:flex;flex-direction:column;align-items:center;text-align:center;padding:24px 16px 20px;border-radius:16px;background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.02));border:1px dashed rgba(245,196,81,.35);}',
    '.mll-empty-ic{width:54px;height:54px;border-radius:17px;display:grid;place-items:center;font-size:26px;background:rgba(245,196,81,.1);border:1px solid rgba(245,196,81,.35);margin-bottom:10px;}',
    '.mll-empty b{font-size:14.5px;font-weight:850;color:#fff3d6;letter-spacing:-.3px;}',
    '.mll-empty p{margin-top:6px;font-size:12px;font-weight:650;line-height:1.6;color:#9aa7bd;word-break:keep-all;}',
    '.mll-empty .mll-empty-sub{margin-top:9px;font-size:10.5px;font-weight:700;color:#7d8aa0;font-variant-numeric:tabular-nums;}',
    '.mll-loading{padding:26px 0;text-align:center;font-size:13px;font-weight:800;color:#f5c451;}',
    '.mll-spin{display:inline-block;width:22px;height:22px;border-radius:50%;border:3px solid rgba(245,196,81,.25);border-top-color:#f5c451;animation:mllSpin .8s linear infinite;vertical-align:-5px;margin-right:6px;}',
    '.mll-card{border-radius:16px;padding:12px 12px 12px;background:linear-gradient(170deg,rgba(245,196,81,.12),rgba(15,23,44,.72) 46%,rgba(10,16,30,.86));border:1px solid rgba(245,196,81,.4);}',
    '.mll-card-hd{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:9px;}',
    '.mll-card-round{font-size:16px;font-weight:900;color:#ffe7b0;letter-spacing:-.4px;white-space:nowrap;}',
    '.mll-card-date{font-size:10.5px;font-weight:700;color:#9aa7bd;font-variant-numeric:tabular-nums;white-space:nowrap;}',
    '.mll-card-balls{display:flex;align-items:center;justify-content:center;gap:5px;flex-wrap:nowrap;}',
    '.mll-card-balls .mll-ball{width:31px;height:31px;font-size:13.5px;}',
    '.mll-prize{display:flex;gap:6px;margin-top:10px;}',
    '.mll-prize div{flex:1 1 0;min-width:0;padding:8px 9px;border-radius:11px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.08);}',
    '.mll-prize span{display:block;font-size:10px;font-weight:750;color:#8e9bb0;}',
    '.mll-prize b{display:block;margin-top:2px;font-size:13px;font-weight:900;color:#fff3d6;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    '.mll-cmp{margin-top:11px;padding-top:10px;border-top:1px solid rgba(245,196,81,.22);}',
    '.mll-cmp-h{font-size:11.5px;font-weight:850;color:#ffe7b0;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;gap:8px;}',
    '.mll-cmp-h em{font-style:normal;font-size:10px;font-weight:700;color:#8e9bb0;white-space:nowrap;}',
    '.mll-cmp-row{display:flex;align-items:center;gap:6px;padding:5px 0;min-width:0;}',
    '.mll-cmp-row .mll-balls{gap:3px;}',
    '.mll-cmp-row .mll-ball{width:24px;height:24px;font-size:11px;}',
    '.mll-cmp-lb{flex:0 0 auto;min-width:38px;font-size:10.5px;font-weight:850;color:#ffe7b0;white-space:nowrap;}',
    '.mll-cmp-badge{flex:0 0 auto;margin-left:auto;padding:3px 7px;border-radius:999px;font-size:10px;font-weight:900;white-space:nowrap;background:rgba(255,255,255,.08);color:#9aa7bd;border:1px solid rgba(255,255,255,.1);}',
    '.mll-cmp-badge.win{background:linear-gradient(135deg,#ffe7b0,#f5c451);color:#1a1206;border-color:rgba(255,231,176,.7);}',
    '.mll-cmp-badge.mid{background:rgba(245,196,81,.16);color:#ffe7b0;border-color:rgba(245,196,81,.5);}',
    '.mll-stores{border-radius:16px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.09);overflow:hidden;}',
    '.mll-stores-t{width:100%;height:44px;padding:0 13px;display:flex;align-items:center;gap:6px;font-size:12.5px;font-weight:850;color:#ffe7b0;text-align:left;}',
    '.mll-stores-t span{margin-left:auto;font-size:11px;color:#9aa7bd;transition:transform .15s ease;}',
    '.mll-stores-t.open span{transform:rotate(180deg);}',
    '.mll-stores-body{padding:0 12px 12px;border-top:1px solid rgba(255,255,255,.07);}',
    '.mll-store-group{margin-top:10px;}',
    '.mll-store-gh{display:flex;align-items:center;gap:6px;font-size:11.5px;font-weight:900;color:#f5c451;margin-bottom:6px;}',
    '.mll-store-gh i{font-style:normal;font-weight:750;font-size:10.5px;color:#8e9bb0;}',
    '.mll-store-list{display:flex;flex-direction:column;gap:5px;}',
    '.mll-store{display:flex;align-items:flex-start;gap:7px;padding:7px 9px;border-radius:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06);}',
    '.mll-store-n{flex:1 1 auto;min-width:0;}',
    '.mll-store-n b{display:block;font-size:12px;font-weight:850;color:#f4f7ff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-store-n span{display:block;margin-top:1px;font-size:10.5px;font-weight:600;color:#8e9bb0;line-height:1.35;word-break:keep-all;}',
    '.mll-mode{flex:0 0 auto;padding:3px 7px;border-radius:7px;font-size:9.5px;font-weight:900;white-space:nowrap;line-height:1.2;}',
    '.mll-mode.auto{background:rgba(105,200,242,.18);color:#8fd8f7;border:1px solid rgba(105,200,242,.45);}',
    '.mll-mode.manual{background:rgba(245,196,81,.18);color:#ffe7b0;border:1px solid rgba(245,196,81,.5);}',
    '.mll-mode.semi{background:rgba(176,216,64,.18);color:#cbe87a;border:1px solid rgba(176,216,64,.45);}',
    '.mll-store-empty{padding:10px 2px 2px;font-size:11.5px;font-weight:650;color:#7d8aa0;line-height:1.5;text-align:center;word-break:keep-all;}',
    '.mll-stats{border-radius:16px;padding:12px 12px 12px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.09);min-height:120px;}',
    '.mll-stats-hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px;}',
    '.mll-stats-hd b{font-size:12.5px;font-weight:850;color:#fff3d6;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mll-stats-hd button{flex:0 0 auto;height:27px;padding:0 10px;border-radius:8px;font-size:10.5px;font-weight:800;color:#ffe7b0!important;background:rgba(245,196,81,.12)!important;border:1px solid rgba(245,196,81,.45)!important;white-space:nowrap;}',
    '.mll-stat-g{margin-top:8px;}',
    '.mll-stat-gh{font-size:11px;font-weight:850;color:#ffe7b0;margin-bottom:5px;}',
    '.mll-stat-gh.cold{color:#9fd8ff;}',
    '.mll-stat-row{display:flex;gap:5px;flex-wrap:nowrap;}',
    '.mll-stat-b{flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;gap:3px;padding:6px 2px 5px;border-radius:10px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);}',
    '.mll-stat-b .mll-ball{width:26px;height:26px;font-size:11.5px;}',
    '.mll-stat-b em{font-style:normal;font-size:9.5px;font-weight:800;color:#c6d0e2;white-space:nowrap;}',
    '.mll-stat-pick{margin-top:9px;padding:8px 9px;border-radius:11px;background:rgba(245,196,81,.1);border:1px solid rgba(245,196,81,.4);display:flex;align-items:center;gap:5px;}',
    '.mll-stat-pick b{font-size:11px;font-weight:850;color:#ffe7b0;white-space:nowrap;}',
    '.mll-stat-pick button{flex:1 1 0;height:30px;min-width:0;border-radius:8px;font-size:10.5px;font-weight:850;white-space:nowrap;}',
    '.mll-stat-pick button.pf{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451)!important;}',
    '.mll-stat-pick button.pe{color:#fff!important;background:rgba(255,114,114,.24)!important;border:1px solid rgba(255,114,114,.6)!important;}',
    /* QR 오버레이 */
    '.mll-qr{position:absolute;inset:0;z-index:28;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.985),rgba(6,10,20,.995));padding:12px 14px calc(14px + env(safe-area-inset-bottom,0px));overflow-y:auto;}',
    '.mll-qr-hd{display:flex;align-items:center;gap:8px;padding:2px 2px 8px;flex:0 0 auto;}',
    '.mll-qr-hd b{flex:1 1 auto;font-size:15px;font-weight:850;color:#fff3d6;letter-spacing:-.4px;}',
    '.mll-qr-view{position:relative;width:100%;aspect-ratio:4/3;max-height:44dvh;border-radius:16px;overflow:hidden;background:#04070f;border:1px solid rgba(245,196,81,.4);flex:0 0 auto;}',
    '.mll-qr-view video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;background:#04070f;}',
    '.mll-qr-frame{position:absolute;left:50%;top:50%;width:56%;aspect-ratio:1;transform:translate(-50%,-50%);border-radius:16px;box-shadow:0 0 0 999px rgba(2,5,12,.5);border:2.5px solid #f5c451;pointer-events:none;}',
    '.mll-qr-camico{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);font-size:44px;opacity:.4;pointer-events:none;}',
    '.mll-qr-msg{margin-top:8px!important;font-size:11.5px;font-weight:700;line-height:1.5;color:#9aa7bd;text-align:center;flex:0 0 auto;word-break:keep-all;}',
    '.mll-qr-msg.warn{color:#ffd0a0;}',
    '.mll-qr-acts{display:flex;gap:6px;margin-top:9px;flex:0 0 auto;}',
    '.mll-qr-acts .mll-btn{flex:1 1 0;height:44px;font-size:12.5px;width:auto;border-radius:12px;}',
    '.mll-qr-paste{display:flex;gap:6px;margin-top:9px;flex:0 0 auto;}',
    '.mll-qr-paste input{flex:1 1 auto;min-width:0;height:40px;padding:0 10px;border-radius:11px;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.14);color:#f4f7ff;font-size:11.5px;font-weight:650;font-family:inherit;outline:none;}',
    '.mll-qr-paste button{flex:0 0 auto;height:40px;padding:0 13px;border-radius:11px;font-size:12px;font-weight:850;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451)!important;}',
    '.mll-qr-note{margin-top:8px!important;font-size:10.5px;font-weight:650;color:#6f7d98;line-height:1.5;text-align:center;flex:0 0 auto;}',
    /* 모바일 컴팩트 — 390×844 한 화면에 헤더+옵션+전신 스튜디오+추첨기(트레이)+결과 1게임+하단 3버튼 무스크롤 */
    '@media (max-width:759px){',
    '  .mll-hd{padding:4px 12px 4px 14px;}',
    '  .mll-hd-ic{width:34px;height:34px;font-size:18px;border-radius:12px;}',
    '  .mll-tabs{padding:0 14px 3px;}',
    '  .mll-tab{height:28px;padding:0 11px;font-size:11.5px;}',
    '  .mll-foot{padding:5px 14px calc(7px + env(safe-area-inset-bottom,0px));}',
    '  .mll-main{gap:4px;}',
    '  .mll-main-row .mll-btn{height:40px;}',
    '  .mll-btn.primary{height:46px;font-size:14.5px;}',
    '  .mll-res{margin-top:6px;}',
    '  .mll-res-hd{padding:1px 2px 4px;}',
    '  .mll-game{padding:5px 8px 5px 9px;}',
    '  .mll-res-acts{margin-top:6px;}',
    '  .mll-res-acts .mll-btn{height:36px;font-size:11.5px;}',
    '  .mll-hist{margin-top:8px;}',
    '  .mll-hist-t{height:34px;}',
    '  .mll-body{padding:0 14px 4px;}',
    '}'
  ].join('\n');

  function applyStatPick(act, n) {
    if (act === 'cancel') { ui.statPick = null; renderStatsOnly(); return; }
    if (!(n >= 1 && n <= 45)) return;
    var o = state.opts;
    if (act === 'fixed') {
      if (o.fixed.indexOf(n) >= 0) { toast(n + '번은 이미 고정수예요'); return; }
      if (o.fixed.length >= FIXED_MAX) { toast('고정수는 최대 ' + FIXED_MAX + '개까지예요 · 먼저 하나를 빼주세요'); return; }
      o.fixed.push(n); o.fixed.sort(function (a, b) { return a - b; });
      o.exclude = o.exclude.filter(function (x) { return x !== n; });
      saveState(); syncOptionsUI(); ui.statPick = null; renderStatsOnly();
      toast('🎯 ' + n + '번 → 고정수 반영! (추첨기에 적용됨)');
    } else if (act === 'exclude') {
      if (o.exclude.indexOf(n) >= 0) { toast(n + '번은 이미 제외수예요'); return; }
      if (o.fixed.indexOf(n) >= 0) { toast(n + '번은 고정수예요 · 먼저 고정수에서 빼주세요'); return; }
      if (o.exclude.length >= EXCLUDE_MAX) { toast('제외수는 최대 ' + EXCLUDE_MAX + '개까지예요'); return; }
      o.exclude.push(n); o.exclude.sort(function (a, b) { return a - b; });
      saveState(); syncOptionsUI(); ui.statPick = null; renderStatsOnly();
      toast('🚫 ' + n + '번 → 제외수 반영! (추첨기에 적용됨)');
    }
    sndTick();
  }
  function onCanvasClick(e) {
    ensureAudio();
    var r = els.canvas.getBoundingClientRect();
    if (!r.width || !r.height) return;
    var lx = (e.clientX - r.left) * (GEO.W / r.width);
    var ly = (e.clientY - r.top) * (GEO.H / r.height);
    if (inDome({ x: lx, y: ly })) {
      fireEffect('random', { point: { x: lx, y: ly } });
      sndTick();
    }
  }
  function resetState() {
    state = freshState(); ui.sets = null; ui.ts = 0; ui.aura = null; ui.resCleared = false;
    ui.look = { loaded: false, loading: false, data: null, error: null, round: null, ticket: null, storesOpen: false, stats: null, statsLoading: false };
    ui.statPick = null; histOpen = false;
    try { localStorage.removeItem(STORE_KEY); } catch (_) {}
    if (els.modal) { syncAllUI(); renderAura(); els.res.hidden = true; els.games.innerHTML = ''; if (ui.tab === 'look') renderLookView(); }
  }
  function bindAll() {
    els.back.addEventListener('click', function () { closeModal(); });
    els.closeBtn.addEventListener('click', function () { closeModal(); });
    /* v4.12.85 · 📍 가까운 판매점 — 위치 권한 → 지도(앱/지도뷰)로 직행 */
    if (els.buyNear) els.buyNear.addEventListener('click', nearClick);
    (els.hostBtns || []).forEach(function (b) {
      b.addEventListener('click', function (e) {
        try { e.stopPropagation(); } catch (_) {}
        var h = b.getAttribute('data-mll-host');
        if (!h || h === hostNow) return;
        ensureAudio(); sndTick();
        setHost(h);
        toast(h === 'leo' ? '🦁 진행자 레오로 전환!' : '🌙 진행자 루나로 전환!');
      });
    });
    if (els.lunaVid) els.lunaVid.addEventListener('error', onHostVideoError);
    els.snd.addEventListener('click', function () {
      state.sound = !state.sound; saveState(); setSoundUI();
      if (state.sound) { ensureAudio(); sndTick(); }
    });
    els.tabs.forEach(function (b) { b.addEventListener('click', function () { switchTab(b.getAttribute('data-mll-tab')); }); });
    if (els.hitBar) els.hitBar.addEventListener('click', function () { openNotice(); });
    if (els.noticeClose) els.noticeClose.addEventListener('click', function () { closeNotice(); });
    setInterval(function () { if (ui.open) { try { paintLiveBar(); } catch (_) {} } }, 30000);
    els.countBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        if (ui.busy) return;
        var c = Number(b.getAttribute('data-mll-count'));
        if (c === state.opts.count) return;
        state.opts.count = c; saveState(); syncOptionsUI(); sndTick();
      });
    });
    els.bonus.addEventListener('click', function () {
      if (ui.busy) return;
      state.opts.bonus = !state.opts.bonus; saveState(); syncOptionsUI(); sndTick();
      toast(state.opts.bonus ? '🎁 보너스 공 포함' : '🎁 보너스 공 제외');
    });
    els.numBtn.addEventListener('click', openNumSheet);
    els.numClose.addEventListener('click', function () { closeNumSheet(); });
    els.ntabBtns.forEach(function (b) { b.addEventListener('click', function () { ui.ntab = b.getAttribute('data-mll-ntab'); renderNumSheet(); }); });
    els.nGrid.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-mll-n]') : null;
      if (b) toggleNumPick(Number(b.getAttribute('data-mll-n')));
    });
    els.numReset.addEventListener('click', function () { ui.draftFixed = []; ui.draftExclude = []; renderNumSheet(); });
    els.numApply.addEventListener('click', applyNumSheet);

    els.canvas.addEventListener('click', onCanvasClick);
    els.mix.addEventListener('click', function () {
      if (ui.busy) { ui.skip = true; return; }
      ensureAudio(); sndTick();
      fireEffect('random', {});
    });
    els.auraBtn.addEventListener('click', fireAura);
    els.draw.addEventListener('click', function () { startDraw(); });
    if (els.resClear) els.resClear.addEventListener('click', clearCurrentResult);
    els.copy.addEventListener('click', copyNumbers);
    els.shareOpen.addEventListener('click', openSharePanel);
    els.redraw.addEventListener('click', function () { if (!ui.busy) startDraw(); });
    els.histToggle.addEventListener('click', function () { histOpen = !histOpen; renderHistory(); sndTick(); });
    /* v4.12.90 · ⭐ 번호 보관함 — localStorage ml.lotto.saved.v1 · 추첨 발표 후 자동 당첨 판정 */
    if (els.saveAll) els.saveAll.addEventListener('click', function () { try { saveGamesToVault(ui.sets || state.recent[0] && state.recent[0].games, null); } catch (_) {} sndTick(); });
    if (els.savedToggle) els.savedToggle.addEventListener('click', function () { savedOpen = !savedOpen; savedRender(); if (savedOpen) { try { savedCheckAll(); } catch (_) {} } sndTick(); });
    if (els.games) els.games.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-mll-saveone]') : null;
      if (!b) return;
      var i = Number(b.getAttribute('data-mll-saveone'));
      if (ui.sets && ui.sets[i]) { saveGamesToVault(ui.sets, i); sndTick(); }
    });
    if (els.savedList) els.savedList.addEventListener('click', function (e) {
      var d = e.target && e.target.closest ? e.target.closest('[data-mll-svdel]') : null;
      if (!d) return;
      var idx = Number(d.getAttribute('data-mll-svdel'));
      var list = savedList(); if (!list[idx]) return;
      list.splice(idx, 1); savedWrite(list); savedRender();
      try { toast('보관한 번호를 삭제했어요'); } catch (_) {}
    });
    els.histList.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-mll-hist]') : null;
      if (!b) return;
      showRecentResult(Number(b.getAttribute('data-mll-hist')));
    });
    els.shareClose.addEventListener('click', function () { closeShare(); });
    els.shareGo.addEventListener('click', shareCurrent);
    els.shareCopy.addEventListener('click', copyCurrent);
    els.shareSave.addEventListener('click', saveCurrent);

    els.lookGo.addEventListener('click', function () { fetchRound(els.lookRound.value); });
    els.lookRound.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); fetchRound(els.lookRound.value); } });
    els.lookLatest.addEventListener('click', fetchLatest);
    els.lookQr.addEventListener('click', openQr);
    els.lookBody.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      var st = t.closest('[data-mll-openstore]');
      if (st) { ui.look.storesOpen = !ui.look.storesOpen; renderLookResultOnly(); return; }
      var sl = t.closest('[data-mll-statload]');
      if (sl) { fetchStats(); return; }
      var sn = t.closest('[data-mll-snum]');
      if (sn) { ui.statPick = Number(sn.getAttribute('data-mll-snum')); renderStatsOnly(); sndTick(); return; }
      var pk = t.closest('[data-mll-pickaction]');
      if (pk) { applyStatPick(pk.getAttribute('data-mll-pickaction'), Number(pk.getAttribute('data-mll-pn'))); return; }
    });
    document.addEventListener('keydown', function (e) {
      if (!ui.open) return;
      if (e.key === 'Escape' || e.key === 'Esc') {
        if (els.qr && !els.qr.hidden) closeQr();
        else if (ui.noticeOpen) closeNotice();
        else if (ui.shareOpen) closeShare();
        else if (ui.nsheet) closeNumSheet();
        else closeModal();
      }
    });
    var rzT = 0;
    window.addEventListener('resize', function () {
      if (!ui.open) return;
      clearTimeout(rzT);
      rzT = setTimeout(function () { layoutCanvas(); if (ui.tab === 'look') renderLookView(); }, 140);
    });
  }

  /* ────────────────────────────────────────────────────────────────
     15) 공개 API — window.openLottoGame() / window.MLLottoGame
     ──────────────────────────────────────────────────────────────── */
  window.openLottoGame = function () { openModal(); return window.MLLottoGame; };
  window.MLLottoGame = {
    version: VERSION,
    open: openModal,
    close: closeModal,
    isOpen: function () { return ui.open; },
    isBusy: function () { return ui.busy; },
    /* v4.12.51 · 뒤로가기 LIFO 스택 — QR 카메라·공유 카드·고정수 시트는 모달보다 먼저 한 단계씩 닫힌다 */
    isQrOpen: function () { return !!(els.qr && !els.qr.hidden); },
    closeQr: function () { closeQr(); },
    isSubOpen: function () { return !!(ui.noticeOpen || ui.shareOpen || ui.nsheet); },
    closeSub: function () { if (ui.noticeOpen) closeNotice(); else if (ui.shareOpen) closeShare(); else if (ui.nsheet) closeNumSheet(); },
    drawBatch: function (count, opts) {
      if (!ui.open) openModal();
      if (ui.busy) return null;
      var c = (count === 1 || count === 5 || count === 10) ? count : state.opts.count;
      var o = opts ? sanitizeOpts(Object.assign({}, state.opts, opts)) : state.opts;
      var sets = genSets(c, o);
      Promise.resolve(runDraw(sets)).catch(function () { try { ui.busy = false; ui.skip = false; syncDrawBtn(); syncOptionsUI(); } catch (_) {} });
      return sets;
    },
    buildCardCanvas: function (sets, ts) { return buildCardCanvas(sets, ts); },
    getState: function () { return loadState(); },
    resetState: resetState,
    getOptions: function () { return cloneOpts(state.opts); },
    setOptions: function (o) {
      var merged = Object.assign({}, state.opts, o || {});
      state.opts = sanitizeOpts(merged); saveState();
      if (els.modal) syncOptionsUI();
      return cloneOpts(state.opts);
    },
    setSound: function (on) { state.sound = !!on; saveState(); if (els.snd) setSoundUI(); },
    getHost: function () { return hostNow; },
    setHost: function (h) { return setHost(h); },
    EFFECTS: EFFECTS.map(function (e) { return { id: e.id, group: e.group, name: e.name }; }),
    STORE_KEY: STORE_KEY,
    _test: {
      geo: function () { return GEO; },
      balls: function () { return balls; },
      fxList: function () { return fxList; },
      fireEffect: fireEffect,
      fireAura: fireAura,
      genSets: genSets,
      parseLottoQR: parseLottoQR,
      judgeGame: judgeGame,
      normalizeRound: normalizeRound,
      normalizeStats: normalizeStats,
      setsText: setsText,
      kstStamp: kstStamp,
      state: function () { return state; },
      ui: function () { return ui; },
      heat: function () { return heat; },
      gaugeDrain: function () { return gaugeDrain; },
      loadHitStats: loadHitStats, hitCache: hitCache, logLottoDraws: logLottoDraws,
      openNotice: openNotice, closeNotice: closeNotice, isLiveWindow: isLiveWindow, paintLiveBar: paintLiveBar, paintHitBar: paintHitBar,
      hostcut: function () { return HOSTCUT; },
      near: NEAR, nearWebUrl: nearWebUrl, nearAppUrl: nearAppUrl, nearClick: nearClick, nearGeoGet: nearGeoGet, nearOnOpen: nearOnOpen
    }
  };
})();

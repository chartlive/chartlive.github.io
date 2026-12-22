/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 · 🧠 K-개미 투자 심리(성향) 테스트 — 완전 독립 모듈 v1.0.0
   ─ 기존 파일(app.js · v480_widgets.* · index.html · sw.js · worker/*)을 전혀 건드리지 않는다.
   ─ 연동: <script src="ml_invest_mbti.js?v=1"></script> 한 줄 + window.openInvestMbti() 호출.
   ─ localStorage 키: ml_invest_mbti_v1 (최근 결과 저장 / 다시 하기)
   ─ 전역: window.openInvestMbti(), window.closeInvestMbti(), window.InvestMbti
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  if (window.__ML_INVEST_MBTI_LOADED__) return;
  window.__ML_INVEST_MBTI_LOADED__ = true;

  var VERSION = '1.0.0';
  var LS_KEY = 'ml_invest_mbti_v1';
  var FONT = '"Pretendard Variable", Pretendard, -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", "Noto Sans CJK KR", Roboto, "Segoe UI", sans-serif';
  var EMOJI_FONT = '"Apple Color Emoji", "Noto Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", sans-serif';

  /* 스크립트 위치 기준 — 로고 이미지(icons/icon-192.png) 경로 계산용 */
  var BASE = '';
  try {
    var cur = document.currentScript || document.querySelector('script[src$="ml_invest_mbti.js"], script[src*="ml_invest_mbti.js"]');
    if (cur && cur.src) BASE = cur.src.replace(/[^/]*$/, '');
  } catch (_) {}

  /* ────────────────────────────────────────────────────────────────
     유형 8종
     ──────────────────────────────────────────────────────────────── */
  var STAT_DEFS = [
    ['멘탈력', 'm', '#60A5FA', '#38BDF8'],
    ['손절력', 's', '#34D399', '#10B981'],
    ['인내심', 'p', '#F5C451', '#FFE08A'],
    ['뇌동매매지수', 'r', '#FF6B7A', '#F43F5E']
  ];

  var TYPES = [
    {
      no: 1, id: 'beast', emoji: '🦁', name: '야수의 심장 풀매수형', short: '야수형', color: '#FF6B7A',
      summary: '떡상 각 보이면 계좌 잔고부터 확인한다',
      roasts: [
        '좋다는 말 듣고 1초 만에 계좌 풀매수.',
        '수익 나면 추가 매수, 물리면 장기투자.',
        '현금 10% 남으면 잠을 못 잔다.'
      ],
      stats: { m: 82, s: 45, p: 30, r: 88 },
      mate: 6, rival: 7,
      remedy: '풀매수 전 10분 멈춤 · 1종목은 계좌의 20%까지만 태워라.'
    },
    {
      no: 2, id: 'profitallergy', emoji: '🤑', name: '익절 알레르기형', short: '익절 알레르기형', color: '#F5C451',
      summary: '+15%도 "더 가겠지" 하며 못 판다',
      roasts: [
        '빨간불엔 식은땀, +15%엔 "더 가겠지".',
        '수익 중인 종목은 손이 안 떨어진다.',
        '그렇게 익절은 늘 다음 생으로.'
      ],
      stats: { m: 60, s: 42, p: 78, r: 48 },
      mate: 5, rival: 4,
      remedy: '목표가 +15% 닿으면 절반은 무조건 익절. 욕심은 나머지 절반으로만.'
    },
    {
      no: 3, id: 'averaging', emoji: '🪣', name: '물타기 대주주형', short: '물타기 대주주형', color: '#60A5FA',
      summary: '떨어지면 더 산다, 어차피 오른다',
      roasts: [
        '파란불만 보면 평단가가 먼저 떠오른다.',
        '물타기로 어느덧 계좌 1등 주주 등극.',
        '안 팔면 손실 아니라는 미신 보유.'
      ],
      stats: { m: 55, s: 15, p: 85, r: 40 },
      mate: 7, rival: 6,
      remedy: '물타기는 매수 이유를 말로 설명할 수 있을 때만. -7% 손절선부터 정해라.'
    },
    {
      no: 4, id: 'sleeper', emoji: '😴', name: '수면매매 시체형', short: '수면매매 시체형', color: '#8B9BB4',
      summary: '눈 감으면 손실은 없다',
      roasts: [
        '장중엔 시체, 장 끝나면 부활한다.',
        '"자고 일어나면 오르겠지"가 매매법.',
        '깰 때마다 계좌가 한 단계씩 가벼움.'
      ],
      stats: { m: 70, s: 30, p: 90, r: 20 },
      mate: 7, rival: 4,
      remedy: '장중 알림 하나만 켜둬라. 종가 기준 손절선을 적어두면 꿀잠도 지킨다.'
    },
    {
      no: 5, id: 'zombie', emoji: '🧟', name: '5초마다 앱 여는 좀비형', short: '좀비형', color: '#A78BFA',
      summary: '새로고침이 곧 숨쉬기',
      roasts: [
        '시세 확인하는데 하루가 다 간다.',
        '앱을 꺼도 5초 뒤에 다시 켠다.',
        '손익이 아니라 새로고침에 중독.'
      ],
      stats: { m: 35, s: 50, p: 20, r: 95 },
      mate: 6, rival: 3,
      remedy: '앱 알림은 30분 단위로 제한. 시세는 하루 세 번만 봐도 충분하다.'
    },
    {
      no: 6, id: 'chartmaster', emoji: '🧙', name: '차트 선 100개 긋는 도사형', short: '차트 도사형', color: '#34D399',
      summary: '선 하나로 세상이 보인다(본인만)',
      roasts: [
        '추세선·피보나치·이평선 전부 섭렵.',
        '선이 100개면 왠지 확신도 100배.',
        '지표는 다 맞는데 왜 내 계좌만?'
      ],
      stats: { m: 65, s: 72, p: 60, r: 25 },
      mate: 1, rival: 0,
      remedy: '보조지표는 2개 이하로. 선 긋는 시간에 손절가 한 줄 적어라.'
    },
    {
      no: 7, id: 'fomo', emoji: '🏃', name: '남들 오를 때만 배 아픈 FOMO형', short: 'FOMO형', color: '#FB923C',
      summary: '남들 벌 때 내 계좌만 조용하다',
      roasts: [
        '수익 인증만 보면 배에서 소리가 난다.',
        '남들 산 뒤에 타고, 남들 팔면 남는다.',
        '조용한 날엔 나만 뒤처진 기분.'
      ],
      stats: { m: 28, s: 35, p: 15, r: 92 },
      mate: 0, rival: 2,
      remedy: '남의 수익 인증은 음소거. 살 종목은 전날 정하고 시가에만 주문해라.'
    },
    {
      no: 8, id: 'buddha', emoji: '🧘', name: '-50%도 무덤덤한 부처형', short: '부처형', color: '#FDE68A',
      summary: '-50%? 스님은 평정심을 유지한다',
      roasts: [
        '계좌가 반토막 나도 표정 변화 0.',
        '손절보다 "묻고 10년"을 택한다.',
        '무덤덤한 건 좋은데 계좌도 무덤.'
      ],
      stats: { m: 99, s: 52, p: 98, r: 5 },
      mate: 3, rival: 6,
      remedy: '무덤덤함은 장점. 다만 분기마다 한 번은 계좌를 열고 리밸런싱해라.'
    }
  ];

  /* ────────────────────────────────────────────────────────────────
     포켓몬 TCG 스타일 카드 메타 (유형별 속성·엠블럼·기술 2종)
     - HP = 멘탈력 × 10
     - 기술 1 설명 = roasts[0], 기술 2(패시브) 설명 = roasts[1], 플레이버 = roasts[2]
     ──────────────────────────────────────────────────────────────── */
  var TCG = [
    { typeName: '불꽃', emblem: '🔥', skill1: { name: '1초 풀매수', dmg: '계좌 100%', cost: 3 }, skill2: { name: '강제 장투', val: '추매 ∞' } },
    { typeName: '강철', emblem: '🤑', skill1: { name: '익절 보류', dmg: '+15% 유지', cost: 2 }, skill2: { name: '다음 생 익절', val: '수익 0' } },
    { typeName: '물', emblem: '🪣', skill1: { name: '무한 물타기', dmg: '평단 −7%', cost: 2 }, skill2: { name: '대주주 등극', val: '지분 ↑' } },
    { typeName: '고스트', emblem: '😴', skill1: { name: '눈감 손절', dmg: '손실 0%', cost: 2 }, skill2: { name: '장중 시체化', val: '수면 8h' } },
    { typeName: '번개', emblem: '🧟', skill1: { name: '5초 새로고침', dmg: '×170회/일', cost: 3 }, skill2: { name: '앱 중독', val: '5초마다' } },
    { typeName: '에스퍼', emblem: '🧙', skill1: { name: '차트 100선', dmg: '확신 100배', cost: 2 }, skill2: { name: '지표 석박사', val: '지표 ∞' } },
    { typeName: '바람', emblem: '🏃', skill1: { name: '뒤늦은 추격', dmg: '체결 −10%', cost: 1 }, skill2: { name: '남들 따라하기', val: '속도 +1' } },
    { typeName: '풀', emblem: '🧘', skill1: { name: '묻고 10년', dmg: '−50% 무시', cost: 2 }, skill2: { name: '무관심', val: '표정 0' } }
  ];

  /* ────────────────────────────────────────────────────────────────
     질문 8문항 × 4선택지 (각 선택지 → 유형 1개, 유형별 정확히 4회 등장)
     ──────────────────────────────────────────────────────────────── */
  var QUESTIONS = [
    {
      title: '아침 9시, 어제 산 종목이 -20% 파란불이다',
      sub: '손가락이 먼저 움직인다. 지금 뭐 함?',
      opts: [
        { t: 2, text: "'떨어지면 더 산다' 물타기 버튼부터 누른다", fb: '물타기 본능 발동 ㅋㅋㅋ 평단가가 숨 쉰다' },
        { t: 5, text: '차트 지지선 깨졌으면 미련 없이 손절한다', fb: '칼손절… 이 화면이 바로 프로의 향기' },
        { t: 3, text: "'자고 일어나면 오르겠지' 폰 덮고 다시 잠", fb: 'ㅋㅋㅋ 눈 감으면 손실은 없다' },
        { t: 7, text: "'어차피 -20%' 뼈 묻고 10년 간다", fb: '부처님도 울고 갈 평정심' }
      ]
    },
    {
      title: '산 종목이 5분 만에 +8%를 찍었다',
      sub: '매수 버튼이 아직 손에 남아 있다',
      opts: [
        { t: 0, text: "'5분 만에 +8%면 이제 시작이다' 풀매수 추가", fb: '야수의 심장이 쿵쾅거린다' },
        { t: 1, text: "'더 가겠지' 익절 버튼엔 손도 안 댄다", fb: '그 +8%는 결국 어디로 갔을까 ㅋㅋ' },
        { t: 4, text: "'내 운 다 쓴 거 아냐?' 3초마다 새로고침", fb: '3초 새로고침… 앱 닫으라는 말은 안 들림' },
        { t: 6, text: '커뮤니티에 인증샷 올리고 반응 보며 또 오르길 기원', fb: 'ㅋㅋㅋ 인증샷부터 올리고 본다' }
      ]
    },
    {
      title: "친구가 '이거 무조건 간다'며 수익 인증 사진을 보냈다",
      sub: '사진 속 수익률은 +500%',
      opts: [
        { t: 0, text: "'형 따라 산다' 즉시 풀매수", fb: '확신은 없는데 손은 세상에서 제일 빠르다' },
        { t: 6, text: '나만 빼고 다 오르는 기분… 배 아파서 일단 산다', fb: '배 아픈 건 못 참지 ㅋㅋ' },
        { t: 5, text: '저 사람이 몇 원에 샀는지 차트 프리미엄 20개로 뜯어본다', fb: '지표가 안 그러는데… 그래도 확인은 한다' },
        { t: 2, text: '어? 내가 물려 있는 종목이네… 추가 매수한다', fb: '어? 이거 내가 물린 종목인데 ㅋㅋ' }
      ]
    },
    {
      title: '장이 끝났는데… 폰이 안 내려간다',
      sub: '오늘 장 마감 후, 내 모습은?',
      opts: [
        { t: 5, text: '관련 뉴스·공시 찾으며 내일 오를 차트 20종목 스캔', fb: '장 마감이 시작이다' },
        { t: 4, text: '토론방 글 전부 정독, 새 댓글 5초마다 확인', fb: '새 댓글 알림이 곧 심장 박동' },
        { t: 1, text: '오늘 수익 얼마 찍혔나 계산기 두드리며 익절 타이밍 고민', fb: '"아 그때 팔 걸" 3천 번째 반복 중' },
        { t: 3, text: "'장 끝났네' 폰 내려놓고 밥 한 그릇 든든하게", fb: 'ㅋㅋㅋ 그게 사람이지' }
      ]
    },
    {
      title: '야간에 미국장이 반등 중이다',
      sub: '내 종목도 오를 것 같고… 아닌 것 같고…',
      opts: [
        { t: 0, text: "'이거다' 월요일 시초가 시장가 풀매수 예약", fb: '시초가 시장가 풀매수, 분할은 남의 나라 말' },
        { t: 6, text: "'미장 오르는데 내 종목만 안 오르면?' 야간선물·환율 확인", fb: '남들 다 오르는데 나만 안 오르면? 불안 100%' },
        { t: 5, text: '시장 반영 전에 차트 패턴 5개 겹쳐 긋고 들어간다', fb: '선이 10개면 확신도 10배 ㅋㅋ' },
        { t: 7, text: "'오르면 오르고 말지' 꾸륵꾸륵 잠", fb: '오르면 오르고 말지… 이게 진짜 부처' }
      ]
    },
    {
      title: '물린 종목이 -35%… 평단가를 낮출 타이밍이다',
      sub: '추가 매수 시드가 아직 남아 있다',
      opts: [
        { t: 2, text: "'여기가 바닥' 카드로 추가 매수, 평단가 낮추기", fb: '물타기 대주주님, 오늘도 추가 매수' },
        { t: 1, text: "'여기서 팔면 바보'라며 평균단가만 계산", fb: '안 팔면 손실 아니다(아닙니다)' },
        { t: 4, text: "'내가 왜 샀더라…' 매수 이유 찾으며 계속 앱 연다", fb: '왜 샀는지 기억이 안 나는 건 함정이다' },
        { t: 3, text: '폰 덮고 잠. 눈을 감으면 -35%는 없다', fb: '수면매매 시체형 입성 준비 완료' }
      ]
    },
    {
      title: "유튜버가 '월 1천만 원 배당주 TOP 5'를 올렸다",
      sub: '조회수는 이미 30만',
      opts: [
        { t: 6, text: "'이거 무조건 간다' 영상 끝나기 전에 이미 매수", fb: 'ㅋㅋㅋ 영상 끝나기 전에 이미 매수 완료' },
        { t: 2, text: "'어? 내가 물린 그 종목이네' 더 사서 물타기", fb: '유튜버 픽이 물린 종목… 이건 운명이다' },
        { t: 7, text: "'배당주는 10년 묻어두는 거지' 넣고 잊는다", fb: '10년 뒤에 만나요, 통장아' },
        { t: 3, text: "'어차피 배당 몇 푼' … 영상도 안 보고 바쁨", fb: 'ㅋㅋㅋ 궁금증 0 · 관심 0 · 평정심 100' }
      ]
    },
    {
      title: '하루 거래 끝, 불 끄고 누웠다',
      sub: '자기 전 마지막으로 남는 생각',
      opts: [
        { t: 4, text: "'오늘 산 것까지 손익 확인' 계좌 캡처하고 또 연다", fb: '잠들기 전 마지막 손가락은 앱 새로고침' },
        { t: 0, text: "'내일 오를 종목' 검색하며 매수 리스트 작성", fb: '내일 시가도 풀매수 각인가요 ㅋㅋ' },
        { t: 1, text: "'오늘 수익 못 냈어…' 목표가를 다시 고쳐 쓴다", fb: '목표가가 또 한 번 위로 간다' },
        { t: 7, text: "'잠이 보약' 폰 끄고 꿀잠", fb: '잠이 보약 ㅋㅋ 내일 또 만나자' }
      ]
    }
  ];

  /* ────────────────────────────────────────────────────────────────
     저장 · 채점
     ──────────────────────────────────────────────────────────────── */
  function loadLast() {
    try {
      var raw = localStorage.getItem(LS_KEY);
      if (!raw) return null;
      var o = JSON.parse(raw);
      if (!o || typeof o.type !== 'number' || !TYPES[o.type]) return null;
      return o;
    } catch (_) { return null; }
  }
  function saveLast(typeIdx, picks) {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify({ v: 1, type: typeIdx, picks: picks, ts: Date.now() }));
    } catch (_) {}
  }
  function clearLast() {
    try { localStorage.removeItem(LS_KEY); } catch (_) {}
  }
  function computeResult(picks) {
    var cnt = new Array(TYPES.length);
    for (var i = 0; i < TYPES.length; i++) cnt[i] = 0;
    (picks || []).forEach(function (t) { if (TYPES[t]) cnt[t]++; });
    var best = 0;
    for (var j = 1; j < cnt.length; j++) if (cnt[j] > cnt[best]) best = j;
    return { type: best, counts: cnt };
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function pad2(n) { return String(n).padStart(2, '0'); }
  function hexA(hex, a) {
    var h = String(hex || '#ffffff').replace('#', '');
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    var n = parseInt(h, 16);
    return 'rgba(' + ((n >> 16) & 255) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')';
  }
  function fmtDate(ts) {
    try {
      var d = new Date(Number(ts) || Date.now());
      return d.getFullYear() + '.' + pad2(d.getMonth() + 1) + '.' + pad2(d.getDate());
    } catch (_) { return ''; }
  }

  /* ────────────────────────────────────────────────────────────────
     스타일 (독립 — #mlimOverlay 하위로만 적용)
     ──────────────────────────────────────────────────────────────── */
  var CSS = [
    '#mlimOverlay,#mlimOverlay *{box-sizing:border-box}',
    '#mlimOverlay{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(3,6,12,.74);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",Roboto,sans-serif;animation:mlimFade .18s ease;text-align:left}',
    '#mlimOverlay button{font-family:inherit}',
    '#mlimOverlay .mlim-sheet{position:relative;width:min(560px,100%);max-height:min(92vh,920px);display:flex;flex-direction:column;background:linear-gradient(180deg,#111b30 0%,#0a101d 100%);border:1px solid rgba(245,196,81,.30);border-radius:26px;box-shadow:0 30px 90px rgba(0,0,0,.66);overflow:hidden;animation:mlimPop .24s cubic-bezier(.2,.9,.3,1)}',
    '#mlimOverlay .mlim-head{flex:0 0 auto;display:flex;align-items:center;gap:8px;padding:13px 14px 12px 20px;border-bottom:1px solid rgba(245,196,81,.14);background:rgba(255,255,255,.015)}',
    '#mlimOverlay .mlim-mark{width:24px;height:24px;border-radius:7px;display:block;flex:0 0 auto}',
    '#mlimOverlay .mlim-brand{font-size:13.5px;font-weight:800;color:#f2c45c;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '#mlimOverlay .mlim-x{margin-left:auto;flex:0 0 auto;width:36px;height:36px;border-radius:50%;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.05);color:#cfd6e4;font-size:15px;font-weight:800;cursor:pointer;display:grid;place-items:center;line-height:1}',
    '#mlimOverlay .mlim-x:hover{background:rgba(255,255,255,.1)}',
    '#mlimOverlay .mlim-body{flex:1 1 auto;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:18px 22px calc(22px + env(safe-area-inset-bottom,0px))}',
    '#mlimOverlay .mlim-view{display:flex;flex-direction:column}',

    /* intro */
    '#mlimOverlay .mlim-hero-ico{width:86px;height:86px;margin:6px auto 0;border-radius:50%;display:grid;place-items:center;font-size:46px;background:radial-gradient(circle at 50% 40%,rgba(245,196,81,.26),rgba(245,196,81,.05) 70%);border:1.5px solid rgba(245,196,81,.5);box-shadow:0 0 46px rgba(245,196,81,.16)}',
    '#mlimOverlay .mlim-h1{margin:14px 0 0;text-align:center;font-size:23px;font-weight:900;letter-spacing:-.6px;color:#f6f8fc}',
    '#mlimOverlay .mlim-sub{margin:7px 0 0;text-align:center;font-size:12.5px;font-weight:800;color:#f5c451;letter-spacing:-.1px}',
    '#mlimOverlay .mlim-desc{margin:12px 0 0;text-align:center;font-size:13.5px;line-height:1.65;color:#c6d0e2;font-weight:600;letter-spacing:-.2px;word-break:keep-all}',
    '#mlimOverlay .mlim-last{display:flex;align-items:center;gap:8px;width:100%;margin:16px 0 0;padding:12px 14px;border-radius:15px;background:rgba(245,196,81,.07);border:1px solid rgba(245,196,81,.34);cursor:pointer;text-align:left;color:#ffe7b0}',
    '#mlimOverlay .mlim-last:hover{background:rgba(245,196,81,.12)}',
    '#mlimOverlay .mlim-last-lbl{flex:0 0 auto;font-size:11px;font-weight:900;color:#f5c451;background:rgba(245,196,81,.14);border-radius:999px;padding:4px 8px}',
    '#mlimOverlay .mlim-last-val{flex:1 1 auto;font-size:13.5px;font-weight:900;color:#fff3d9;letter-spacing:-.3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '#mlimOverlay .mlim-last-date{flex:0 0 auto;font-size:11px;font-weight:700;color:#8a94aa}',
    '#mlimOverlay .mlim-btn{width:100%;min-height:52px;border-radius:15px;font-size:15.5px;font-weight:900;cursor:pointer;border:0;letter-spacing:-.2px;transition:transform .08s,filter .15s;display:flex;align-items:center;justify-content:center;gap:6px}',
    '#mlimOverlay .mlim-btn:active{transform:scale(.985)}',
    '#mlimOverlay .mlim-btn-gold{margin-top:16px;background:linear-gradient(180deg,#ffe08a,#f5c451 55%,#e2a83c);color:#1a1305;box-shadow:0 8px 22px rgba(245,196,81,.22)}',
    '#mlimOverlay .mlim-btn-ghost{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.14);color:#dfe6f3}',
    '#mlimOverlay .mlim-note{margin:12px 0 0;text-align:center;font-size:11.5px;font-weight:600;color:#7f8ca6;line-height:1.5}',

    /* question */
    '#mlimOverlay .mlim-qhead{display:flex;justify-content:space-between;align-items:center}',
    '#mlimOverlay .mlim-qnum{color:#f5c451;font-size:15px;font-weight:900;letter-spacing:.2px;font-variant-numeric:tabular-nums}',
    '#mlimOverlay .mlim-qnum b{font-size:19px}',
    '#mlimOverlay .mlim-qbrand{color:#7c89a3;font-size:11.5px;font-weight:700}',
    '#mlimOverlay .mlim-track{height:8px;border-radius:999px;background:rgba(255,255,255,.07);margin-top:10px;overflow:hidden}',
    '#mlimOverlay .mlim-fill{height:100%;border-radius:999px;background:linear-gradient(90deg,#f5c451,#fff0bf);transition:width .35s ease;box-shadow:0 0 12px rgba(245,196,81,.55)}',
    '#mlimOverlay .mlim-qtitle{margin:18px 0 0;font-size:20px;font-weight:900;line-height:1.42;color:#f6f8fc;letter-spacing:-.4px;word-break:keep-all}',
    '#mlimOverlay .mlim-qsub{margin:7px 0 0;font-size:13.5px;font-weight:600;color:#95a4bf;letter-spacing:-.2px}',
    '#mlimOverlay .mlim-opts{display:flex;flex-direction:column;gap:10px;margin-top:16px}',
    '#mlimOverlay .mlim-opt{display:flex;align-items:flex-start;gap:11px;width:100%;text-align:left;padding:13px 14px;border-radius:14px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.10);color:#eaeef7;font-size:14.5px;font-weight:700;line-height:1.48;cursor:pointer;letter-spacing:-.2px;transition:border-color .15s,background .15s,opacity .2s,transform .08s;-webkit-tap-highlight-color:transparent;word-break:keep-all}',
    '#mlimOverlay .mlim-opt:hover{border-color:rgba(245,196,81,.55);background:rgba(245,196,81,.08)}',
    '#mlimOverlay .mlim-opt:active{transform:scale(.992)}',
    '#mlimOverlay .mlim-key{flex:0 0 auto;width:24px;height:24px;border-radius:8px;display:grid;place-items:center;font-size:12px;font-weight:900;color:#f5c451;border:1px solid rgba(245,196,81,.5);background:rgba(245,196,81,.08);margin-top:1px}',
    '#mlimOverlay .mlim-opt.is-picked{border-color:#f5c451;background:linear-gradient(180deg,rgba(245,196,81,.28),rgba(245,196,81,.12));color:#fff;box-shadow:0 0 0 1px rgba(245,196,81,.45),0 6px 18px rgba(245,196,81,.16)}',
    '#mlimOverlay .mlim-opt.is-picked .mlim-key{background:#f5c451;color:#1a1305}',
    '#mlimOverlay .mlim-opts.is-locked .mlim-opt:not(.is-picked){opacity:.36}',
    '#mlimOverlay .mlim-opts.is-locked .mlim-opt{cursor:default}',
    '#mlimOverlay .mlim-fb{min-height:54px;margin-top:12px;display:flex;align-items:center}',
    '#mlimOverlay .mlim-fb span{display:inline-block;padding:11px 14px;border-radius:12px;background:rgba(245,196,81,.12);border:1px solid rgba(245,196,81,.38);color:#ffe7b0;font-size:13.5px;font-weight:800;line-height:1.45;animation:mlimFbIn .22s ease;letter-spacing:-.2px}',
    '#mlimOverlay .mlim-qnote{margin:2px 0 0;text-align:center;font-size:11.5px;font-weight:600;color:#6f7d98}',

    /* result — 포켓몬 TCG 카드 */
    '#mlimOverlay .mlim-tcg-hdr{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:0 2px 9px;border-bottom:1px solid rgba(245,196,81,.24)}',
    '#mlimOverlay .mlim-tcg-brand{font-size:13px;font-weight:900;color:#f2c45c;letter-spacing:-.2px;white-space:nowrap}',
    '#mlimOverlay .mlim-tcg-title{font-size:12.5px;font-weight:900;color:#f2c45c;letter-spacing:-.2px;white-space:nowrap}',
    '#mlimOverlay .mlim-tcg-name{display:flex;align-items:center;gap:8px;margin-top:12px;min-height:48px}',
    '#mlimOverlay .mlim-dex{flex:0 0 auto;font-size:11.5px;font-weight:900;color:#1a1305;background:linear-gradient(180deg,#ffe7a8,#f5c451 55%,#c98f2b);border-radius:999px;padding:5px 9px;letter-spacing:-.1px;font-variant-numeric:tabular-nums;box-shadow:0 2px 8px rgba(0,0,0,.3)}',
    '#mlimOverlay .mlim-res-name{flex:1 1 auto;min-width:0;margin:0;text-align:left;font-size:21px;font-weight:900;letter-spacing:-.7px;line-height:1.2;color:#ffe7a8;word-break:keep-all}',
    '@supports ((-webkit-background-clip:text) or (background-clip:text)){#mlimOverlay .mlim-res-name{background:linear-gradient(180deg,#ffffff 8%,#ffe7a8 48%,#f5c451);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent}}',
    '#mlimOverlay .mlim-hp{flex:0 0 auto;display:flex;align-items:baseline;gap:3px;white-space:nowrap}',
    '#mlimOverlay .mlim-hp-l{font-size:11px;font-weight:900;color:#ff6b7a;letter-spacing:-.1px}',
    '#mlimOverlay .mlim-hp b{font-size:21px;font-weight:900;color:#fff;letter-spacing:-.6px;line-height:1;font-variant-numeric:tabular-nums}',
    '#mlimOverlay .mlim-type-emb{flex:0 0 auto;width:46px;height:46px;border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1;font-size:19px;font-family:"Apple Color Emoji","Noto Color Emoji","Segoe UI Emoji",sans-serif;background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.88),var(--tc,#f5c451) 46%,#0b1322);border:2px solid rgba(255,255,255,.6);box-shadow:0 0 14px var(--tca,rgba(245,196,81,.4))}',
    '#mlimOverlay .mlim-type-emb i{font-style:normal;font-size:7.5px;font-weight:900;color:#fff;margin-top:1px;letter-spacing:-.2px;text-shadow:0 1px 2px rgba(0,0,0,.6)}',
    '#mlimOverlay .mlim-tcg-art{position:relative;margin-top:12px;border-radius:18px;padding:12px 12px 10px;overflow:hidden;border:3px solid transparent;background:linear-gradient(180deg,#0c1730,#071021) padding-box,linear-gradient(135deg,#fff,var(--tc,#f5c451),#0e1a30,var(--tc,#f5c451),#fff) border-box;box-shadow:0 0 22px var(--tca,rgba(245,196,81,.35))}',
    '#mlimOverlay .mlim-tcg-art:before{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(115deg,rgba(0,229,255,.16),rgba(255,0,200,.13) 28%,rgba(255,255,255,.04) 42%,rgba(255,225,0,.13) 58%,rgba(0,255,170,.12) 76%,rgba(0,229,255,.14)),repeating-linear-gradient(115deg,rgba(255,255,255,0) 0 26px,rgba(255,255,255,.06) 26px 41px,rgba(255,255,255,0) 41px 84px)}',
    '#mlimOverlay .mlim-tcg-art:after{content:"";position:absolute;left:50%;top:47%;width:190px;height:190px;transform:translate(-50%,-50%);border-radius:50%;background:radial-gradient(circle,var(--tca,rgba(245,196,81,.35)) 0%,rgba(0,0,0,0) 70%);pointer-events:none}',
    '#mlimOverlay .mlim-art-chips{position:relative;z-index:2;display:flex;justify-content:space-between;align-items:center;gap:8px}',
    '#mlimOverlay .mlim-art-dex,#mlimOverlay .mlim-art-type{font-size:10.5px;font-weight:900;padding:4px 8px;border-radius:999px;background:rgba(5,10,22,.68);letter-spacing:-.1px;white-space:nowrap}',
    '#mlimOverlay .mlim-art-dex{color:#ffd98a;border:1px solid rgba(245,196,81,.6)}',
    '#mlimOverlay .mlim-art-type{color:#fff;border:1px solid var(--tc,#f5c451)}',
    '#mlimOverlay .mlim-art-stage{position:relative;z-index:1;height:168px;display:grid;place-items:center;margin-top:2px}',
    '#mlimOverlay .mlim-art-rays{position:absolute;width:210px;height:210px;border-radius:50%;background:repeating-conic-gradient(from 0deg,rgba(255,255,255,.16) 0deg 4deg,rgba(255,255,255,0) 4deg 15deg);-webkit-mask-image:radial-gradient(circle,transparent 39%,#000 41%,#000 70%,transparent 72%);mask-image:radial-gradient(circle,transparent 39%,#000 41%,#000 70%,transparent 72%)}',
    '#mlimOverlay .mlim-art-ring{position:absolute;width:126px;height:126px;border-radius:50%;border:2px solid var(--tc,#f5c451);box-shadow:0 0 0 7px rgba(255,255,255,.06),inset 0 0 0 1px rgba(255,255,255,.28)}',
    '#mlimOverlay .mlim-art-emb{position:relative;z-index:2;width:102px;height:102px;border-radius:50%;display:grid;place-items:center;font-size:54px;line-height:1;font-family:"Apple Color Emoji","Noto Color Emoji","Segoe UI Emoji",sans-serif;border:2px solid rgba(255,255,255,.65);background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.88),var(--tc,#f5c451) 46%,#0b1322);box-shadow:0 8px 24px rgba(0,0,0,.45)}',
    '#mlimOverlay .mlim-art-bottom{position:relative;z-index:2;margin-top:0;padding:8px 10px 6px;border-radius:12px;background:linear-gradient(180deg,rgba(4,8,18,.25),rgba(4,8,18,.78));text-align:center}',
    '#mlimOverlay .mlim-res-sum{margin:0;text-align:center;font-size:13.5px;font-weight:800;color:#fff6e2;line-height:1.45;letter-spacing:-.2px;word-break:keep-all}',
    '#mlimOverlay .mlim-flavor{margin:4px 0 0;text-align:center;font-size:11.5px;font-weight:700;color:#ffd98a;line-height:1.4;letter-spacing:-.1px;word-break:keep-all}',
    '#mlimOverlay .mlim-skill{margin-top:10px;padding:10px 13px 11px;border-radius:15px;background:linear-gradient(180deg,#101c36,#081020);border:1px solid var(--tca,rgba(245,196,81,.35));border-left:4px solid var(--tc,#f5c451)}',
    '#mlimOverlay .mlim-skill.passive{border-color:rgba(96,165,250,.36);border-left-color:#60A5FA}',
    '#mlimOverlay .mlim-skill-top{display:flex;align-items:center;gap:7px}',
    '#mlimOverlay .mlim-cost{flex:0 0 auto;display:inline-flex;gap:2px}',
    '#mlimOverlay .mlim-cost i{display:inline-grid;place-items:center;width:19px;height:19px;border-radius:50%;font-style:normal;font-size:10px;line-height:1;font-family:"Apple Color Emoji","Noto Color Emoji","Segoe UI Emoji",sans-serif;background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.9),var(--tc,#f5c451) 46%,#0b1322);border:1px solid rgba(255,255,255,.5)}',
    '#mlimOverlay .mlim-passico{flex:0 0 auto;display:inline-grid;place-items:center;width:20px;height:20px;border-radius:50%;font-size:11px;color:#f5c451;background:rgba(245,196,81,.14);border:1.5px solid #f5c451;line-height:1}',
    '#mlimOverlay .mlim-skill-top b{flex:1 1 auto;min-width:0;font-size:13.5px;font-weight:900;color:#fff4d6;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '#mlimOverlay .mlim-skill-top em{flex:0 0 auto;font-style:normal;font-size:13px;font-weight:900;color:var(--tc,#f5c451);white-space:nowrap;letter-spacing:-.2px}',
    '#mlimOverlay .mlim-skill p{margin:4px 0 0;font-size:12px;font-weight:600;line-height:1.45;color:#dfe6f3;letter-spacing:-.2px;word-break:keep-all}',
    '#mlimOverlay .mlim-sec-h{display:flex;justify-content:space-between;align-items:center;margin:14px 0 7px;font-size:13px;font-weight:900;color:#f5c451}',
    '#mlimOverlay .mlim-sec-r{font-size:11px;font-weight:700;color:#7f8ca6}',
    '#mlimOverlay .mlim-statgrid{display:grid;grid-template-columns:1fr 1fr;gap:10px 12px}',
    '#mlimOverlay .mlim-stat{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:10px 13px 12px}',
    '#mlimOverlay .mlim-stat-top{display:flex;align-items:baseline;justify-content:space-between;gap:6px}',
    '#mlimOverlay .mlim-stat-l{font-size:13px;font-weight:800;color:#dfe6f3;letter-spacing:-.2px}',
    '#mlimOverlay .mlim-stat-v{font-size:16px;font-weight:900;font-variant-numeric:tabular-nums;line-height:1}',
    '#mlimOverlay .mlim-bar{height:10px;border-radius:999px;background:rgba(255,255,255,.08);margin-top:8px;overflow:hidden}',
    '#mlimOverlay .mlim-barfill{height:100%;border-radius:999px;width:0;transition:width .9s cubic-bezier(.2,.8,.2,1)}',
    '#mlimOverlay .mlim-tcg-bottom{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,.9fr) minmax(0,1.85fr);margin-top:12px;border-radius:16px;background:linear-gradient(180deg,rgba(245,196,81,.13),rgba(245,196,81,.05));border:1px solid rgba(245,196,81,.42);overflow:hidden}',
    '#mlimOverlay .mlim-tcg-bcol{padding:9px 9px 10px;border-right:1px solid rgba(245,196,81,.2);min-width:0}',
    '#mlimOverlay .mlim-tcg-bcol span{display:block;font-size:10px;font-weight:900;letter-spacing:-.2px;white-space:nowrap}',
    '#mlimOverlay .mlim-tcg-bcol.weak span{color:#ff8b96}',
    '#mlimOverlay .mlim-tcg-bcol.resist span{color:#f5c451}',
    '#mlimOverlay .mlim-tcg-bcol .mlim-rel-n{display:block;margin-top:3px;font-size:12.5px;font-weight:900;color:#fff3d9;letter-spacing:-.3px;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-family:"Apple Color Emoji","Noto Color Emoji","Segoe UI Emoji","Pretendard Variable",Pretendard,sans-serif}',
    '#mlimOverlay .mlim-tcg-rx{padding:9px 11px 10px;min-width:0}',
    '#mlimOverlay .mlim-tcg-rx span{display:block;font-size:10px;font-weight:900;color:#f5c451;letter-spacing:-.1px;white-space:nowrap}',
    '#mlimOverlay .mlim-remedy-t{margin:3px 0 0;font-size:11.5px;font-weight:750;line-height:1.45;color:#fff6e2;letter-spacing:-.2px;word-break:keep-all}',
    '#mlimOverlay .mlim-disc{margin:12px 0 0;text-align:center;font-size:11.5px;font-weight:600;color:#7f8ca6;line-height:1.5}',
    '#mlimOverlay .mlim-acts{display:flex;flex-direction:column;gap:10px;margin-top:16px}',
    '#mlimOverlay .mlim-acts .mlim-btn-gold{margin-top:0}',
    '#mlimOverlay .mlim-acts2{display:flex;gap:10px}',
    '#mlimOverlay .mlim-acts2 .mlim-btn{flex:1 1 0;min-height:46px;font-size:14px}',

    /* card view */
    '#mlimOverlay .mlim-card-h{margin:2px 0 0;text-align:center;font-size:19px;font-weight:900;color:#f6f8fc;letter-spacing:-.4px}',
    '#mlimOverlay .mlim-card-sub{margin:6px 0 0;text-align:center;font-size:12.5px;font-weight:600;color:#95a4bf}',
    '#mlimOverlay .mlim-cardwrap{margin-top:14px;border-radius:16px;overflow:hidden;border:1px solid rgba(245,196,81,.25);background:#060b16;box-shadow:0 16px 40px rgba(0,0,0,.45)}',
    '#mlimOverlay .mlim-cardwrap img{display:block;width:100%;height:auto;aspect-ratio:1080/1350}',
    '#mlimOverlay .mlim-loading{padding:70px 0;text-align:center;font-size:14px;font-weight:800;color:#f5c451}',
    '#mlimOverlay .mlim-toast{position:absolute;left:50%;bottom:86px;transform:translateX(-50%);max-width:88%;background:rgba(8,13,24,.96);border:1px solid rgba(245,196,81,.45);color:#ffe7b0;padding:9px 15px;border-radius:999px;font-size:12.5px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;z-index:6;animation:mlimFade .2s ease;pointer-events:none}',

    '@keyframes mlimFade{from{opacity:0}to{opacity:1}}',
    '@keyframes mlimPop{from{opacity:0;transform:translateY(14px) scale(.985)}to{opacity:1;transform:none}}',
    '@keyframes mlimFbIn{from{opacity:0;transform:translateY(4px) scale(.98)}to{opacity:1;transform:none}}',
    '@media (max-width:560px){#mlimOverlay{align-items:flex-end;padding:0}#mlimOverlay .mlim-sheet{width:100%;max-width:100%;max-height:94vh;border-radius:24px 24px 0 0;border-left:0;border-right:0;border-bottom:0;animation:mlimUp .26s cubic-bezier(.2,.9,.3,1)}#mlimOverlay .mlim-body{padding:16px 20px calc(20px + env(safe-area-inset-bottom,0px))}#mlimOverlay .mlim-qtitle{font-size:19px}#mlimOverlay .mlim-res-name{font-size:18px}#mlimOverlay .mlim-tcg-title{font-size:11px}#mlimOverlay .mlim-tcg-bottom{grid-template-columns:minmax(0,1fr) minmax(0,1fr) minmax(0,1.6fr)}#mlimOverlay .mlim-tcg-bcol{padding:8px 7px 9px}#mlimOverlay .mlim-tcg-bcol span{font-size:9px;letter-spacing:-.3px}#mlimOverlay .mlim-tcg-rx{padding:8px 9px 9px}#mlimOverlay .mlim-skill-top b{font-size:12.5px}#mlimOverlay .mlim-skill-top em{font-size:12px}}',
    '@keyframes mlimUp{from{transform:translateY(40px);opacity:.5}to{transform:none;opacity:1}}'
  ].join('\n');

  function injectCSS() {
    if (document.getElementById('mlim-style')) return;
    var s = document.createElement('style');
    s.id = 'mlim-style';
    s.textContent = CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  /* ────────────────────────────────────────────────────────────────
     상태 · DOM
     ──────────────────────────────────────────────────────────────── */
  var st = {
    open: false, view: 'intro', idx: 0, picks: [], result: -1, locked: false,
    overlay: null, sheet: null, body: null, last: null,
    cardCanvas: null, cardBlob: null, cardUrl: null, toastTimer: null, advTimer: null,
    prevFocus: null, prevOverflow: ''
  };

  function brandMarkHTML() {
    if (BASE) return '<img class="mlim-mark" src="' + esc(BASE + 'icons/icon-192.png') + '" alt="" onerror="this.style.visibility=\'hidden\'">';
    return '<img class="mlim-mark" src="/icons/icon-192.png" alt="" onerror="this.style.visibility=\'hidden\'">';
  }

  function ensureOverlay() {
    injectCSS();
    if (st.overlay && st.overlay.parentNode) return;
    var ov = document.createElement('div');
    ov.id = 'mlimOverlay';
    ov.setAttribute('role', 'dialog');
    ov.setAttribute('aria-modal', 'true');
    ov.setAttribute('aria-label', 'K-개미 투자 심리 테스트');
    ov.innerHTML =
      '<div class="mlim-sheet" id="mlimSheet" tabindex="-1">' +
        '<div class="mlim-head">' +
          brandMarkHTML() +
          '<span class="mlim-brand">마켓라이브 · K-개미 투자 성향</span>' +
          '<button type="button" class="mlim-x" data-act="close" aria-label="닫기">✕</button>' +
        '</div>' +
        '<div class="mlim-body" id="mlimBody"></div>' +
      '</div>';
    document.body.appendChild(ov);
    st.overlay = ov;
    st.sheet = ov.querySelector('#mlimSheet');
    st.body = ov.querySelector('#mlimBody');
    ov.addEventListener('click', onOverlayClick);
  }

  function onOverlayClick(e) {
    if (e.target === st.overlay) { close(); return; }
    var el = e.target && e.target.closest ? e.target.closest('[data-act]') : null;
    if (!el || !st.overlay.contains(el)) return;
    var act = el.getAttribute('data-act');
    if (act === 'close') { close(); }
    else if (act === 'start') { startQuiz(); }
    else if (act === 'restart') { startQuiz(); }
    else if (act === 'last') { if (st.last) showResult(st.last.type, false); }
    else if (act === 'pick') { pickOption(Number(el.getAttribute('data-k'))); }
    else if (act === 'card') { showCard(); }
    else if (act === 'savecard') { saveCard(); }
    else if (act === 'sharecard') { shareCard(); }
    else if (act === 'back') { showResult(st.result, false); }
  }
  function onKeyDown(e) {
    if (!st.open) return;
    if (e.key === 'Escape') { e.preventDefault(); close(); }
  }

  /* ────────────────────────────────────────────────────────────────
     열기 / 닫기 / 뷰 전환
     ──────────────────────────────────────────────────────────────── */
  function open(opts) {
    opts = opts || {};
    ensureOverlay();
    if (st.open) return;
    st.open = true;
    st.last = loadLast();
    st.prevFocus = (document.activeElement && document.activeElement.focus) ? document.activeElement : null;
    try { st.prevOverflow = document.body.style.overflow; document.body.style.overflow = 'hidden'; } catch (_) {}
    document.addEventListener('keydown', onKeyDown, true);
    if (opts.restart) { startQuiz(); } else { renderIntro(); }
    try { st.sheet.focus({ preventScroll: true }); } catch (_) {}
  }

  function close() {
    if (!st.open) return;
    st.open = false;
    clearTimeout(st.advTimer);
    document.removeEventListener('keydown', onKeyDown, true);
    try { document.body.style.overflow = st.prevOverflow || ''; } catch (_) {}
    if (st.overlay && st.overlay.parentNode) st.overlay.parentNode.removeChild(st.overlay);
    st.overlay = null; st.sheet = null; st.body = null;
    revokeCardUrl();
    try { if (st.prevFocus && st.prevFocus.focus) st.prevFocus.focus({ preventScroll: true }); } catch (_) {}
  }

  function revokeCardUrl() {
    if (st.cardUrl) { try { URL.revokeObjectURL(st.cardUrl); } catch (_) {} st.cardUrl = null; }
  }
  function setBody(html) {
    st.body.innerHTML = html;
    try { st.body.scrollTop = 0; } catch (_) {}
  }

  function renderIntro() {
    st.view = 'intro';
    var last = st.last;
    var lastHTML = '';
    if (last) {
      var lt = TYPES[last.type];
      lastHTML =
        '<button type="button" class="mlim-last" data-act="last">' +
          '<span class="mlim-last-lbl">지난 결과</span>' +
          '<span class="mlim-last-val">' + lt.emoji + ' ' + esc(lt.name) + '</span>' +
          '<span class="mlim-last-date">' + esc(fmtDate(last.ts)) + '</span>' +
        '</button>';
    }
    setBody(
      '<div class="mlim-view mlim-intro">' +
        '<div class="mlim-hero-ico">🧠</div>' +
        '<h1 class="mlim-h1">K-개미 투자 심리 테스트</h1>' +
        '<p class="mlim-sub">8문항 · 1분 컷 · 찐 주식 단톡방 상황극</p>' +
        '<p class="mlim-desc">파란불 -20% 앞에서, +8% 빨간불 앞에서 — 당신의 손가락이 먼저 움직이는 순간을 골라봐. 8가지 K-개미 유형 중 내 성향은?</p>' +
        lastHTML +
        '<button type="button" class="mlim-btn mlim-btn-gold" data-act="start">' + (last ? '🔄 다시 테스트하기' : '테스트 시작하기 →') + '</button>' +
        '<p class="mlim-note">정답 없음 · 느낌대로 고르면 돼요 · 재미용 테스트(투자 권유 아님)</p>' +
      '</div>'
    );
  }

  function startQuiz() {
    st.picks = [];
    st.idx = 0;
    st.locked = false;
    st.result = -1;
    renderQuestion();
  }

  function renderQuestion() {
    st.view = 'question';
    st.locked = false;
    var i = st.idx;
    var q = QUESTIONS[i];
    var optsHTML = q.opts.map(function (o, k) {
      return '<button type="button" class="mlim-opt" data-act="pick" data-k="' + k + '" data-t="' + o.t + '">' +
        '<span class="mlim-key">' + 'ABCD'[k] + '</span>' +
        '<span class="mlim-otext">' + esc(o.text) + '</span>' +
      '</button>';
    }).join('');
    setBody(
      '<div class="mlim-view mlim-q">' +
        '<div class="mlim-qhead"><span class="mlim-qnum">Q<b>' + (i + 1) + '</b> / ' + QUESTIONS.length + '</span><span class="mlim-qbrand">🧠 K-개미 투자 심리</span></div>' +
        '<div class="mlim-track" role="progressbar" aria-label="진행률" aria-valuemin="0" aria-valuemax="' + QUESTIONS.length + '" aria-valuenow="' + i + '"><div class="mlim-fill" id="mlimFill" style="width:' + Math.round(i / QUESTIONS.length * 100) + '%"></div></div>' +
        '<h2 class="mlim-qtitle">' + esc(q.title) + '</h2>' +
        '<p class="mlim-qsub">' + esc(q.sub) + '</p>' +
        '<div class="mlim-opts" id="mlimOpts" role="group" aria-label="선택지">' + optsHTML + '</div>' +
        '<div class="mlim-fb" id="mlimFb" aria-live="polite"></div>' +
        '<p class="mlim-qnote">정답은 없어요 · 끌리는 쪽을 고르면 됩니다</p>' +
      '</div>'
    );
  }

  function pickOption(k) {
    if (st.locked || st.view !== 'question') return;
    var q = QUESTIONS[st.idx];
    var o = q.opts[k];
    if (!o) return;
    st.locked = true;
    st.picks.push(o.t);
    var optsEl = st.body.querySelector('#mlimOpts');
    var btns = optsEl ? optsEl.querySelectorAll('.mlim-opt') : [];
    for (var i = 0; i < btns.length; i++) btns[i].setAttribute('aria-pressed', 'false');
    var chosen = st.body.querySelector('.mlim-opt[data-k="' + k + '"]');
    if (chosen) { chosen.classList.add('is-picked'); chosen.setAttribute('aria-pressed', 'true'); }
    if (optsEl) optsEl.classList.add('is-locked');
    var fill = st.body.querySelector('#mlimFill');
    if (fill) fill.style.width = Math.round((st.idx + 1) / QUESTIONS.length * 100) + '%';
    var fb = st.body.querySelector('#mlimFb');
    if (fb) fb.innerHTML = '<span>💬 ' + esc(o.fb) + '</span>';
    clearTimeout(st.advTimer);
    st.advTimer = setTimeout(function () {
      if (!st.open || st.view !== 'question') return;
      st.idx++;
      if (st.idx >= QUESTIONS.length) finishQuiz();
      else renderQuestion();
    }, 850);
  }

  function finishQuiz() {
    var res = computeResult(st.picks);
    st.result = res.type;
    saveLast(res.type, st.picks.slice());
    showResult(res.type, true);
  }

  function statCellHTML(label, val, c1, c2) {
    return '<div class="mlim-stat">' +
      '<div class="mlim-stat-top"><span class="mlim-stat-l">' + esc(label) + '</span><span class="mlim-stat-v" style="color:' + c1 + '">' + val + '</span></div>' +
      '<div class="mlim-bar"><div class="mlim-barfill" data-v="' + val + '" style="background:linear-gradient(90deg,' + c1 + ',' + c2 + ')"></div></div>' +
    '</div>';
  }

  function showResult(typeIdx, animate) {
    var t = TYPES[typeIdx];
    if (!t) return;
    st.view = 'result';
    st.result = typeIdx;
    var tc = tcgOf(t);
    var mate = TYPES[t.mate], rival = TYPES[t.rival];
    var statsHTML = STAT_DEFS.map(function (d) {
      return statCellHTML(d[0], t.stats[d[1]], d[2], d[3]);
    }).join('');
    var orbs = '';
    for (var oi = 0; oi < tc.skill1.cost; oi++) orbs += '<i>' + tc.emblem + '</i>';
    setBody(
      '<div class="mlim-view mlim-result mlim-tcg" style="--tc:' + t.color + ';--tca:' + hexA(t.color, 0.36) + '">' +
        '<div class="mlim-tcg-hdr"><span class="mlim-tcg-brand">마켓라이브</span><span class="mlim-tcg-title">K-개미 투자 성향 테스트</span></div>' +
        '<div class="mlim-tcg-name">' +
          '<span class="mlim-dex">No.' + pad2(t.no) + '</span>' +
          '<h2 class="mlim-res-name">' + esc(t.name) + '</h2>' +
          '<span class="mlim-hp"><span class="mlim-hp-l">HP</span><b>' + (t.stats.m * 10) + '</b></span>' +
          '<span class="mlim-type-emb">' + tc.emblem + '<i>' + esc(tc.typeName) + '</i></span>' +
        '</div>' +
        '<div class="mlim-tcg-art">' +
          '<div class="mlim-art-chips"><span class="mlim-art-dex">No.' + pad2(t.no) + ' / 08</span><span class="mlim-art-type">' + esc(tc.typeName) + ' 타입</span></div>' +
          '<div class="mlim-art-stage"><div class="mlim-art-rays"></div><div class="mlim-art-ring"></div><div class="mlim-art-emb">' + tc.emblem + '</div></div>' +
          '<div class="mlim-art-bottom"><p class="mlim-res-sum">' + esc(t.summary) + '</p><p class="mlim-flavor">“' + esc(t.roasts[2]) + '”</p></div>' +
        '</div>' +
        '<div class="mlim-skill">' +
          '<div class="mlim-skill-top"><span class="mlim-cost">' + orbs + '</span><b>필살기 · ' + esc(tc.skill1.name) + '</b><em>' + esc(tc.skill1.dmg) + '</em></div>' +
          '<p>' + esc(t.roasts[0]) + '</p>' +
        '</div>' +
        '<div class="mlim-skill passive">' +
          '<div class="mlim-skill-top"><span class="mlim-passico">✦</span><b>패시브 · ' + esc(tc.skill2.name) + '</b><em>' + esc(tc.skill2.val) + '</em></div>' +
          '<p>' + esc(t.roasts[1]) + '</p>' +
        '</div>' +
        '<div class="mlim-sec-h"><span>📊 4대 능력치</span><span class="mlim-sec-r">0 ~ 100</span></div>' +
        '<div class="mlim-statgrid">' + statsHTML + '</div>' +
        '<div class="mlim-tcg-bottom">' +
          '<div class="mlim-tcg-bcol weak"><span>약점 (상극 ×2)</span><b class="mlim-rel-n">' + rival.emoji + ' ' + esc(rival.short) + '</b></div>' +
          '<div class="mlim-tcg-bcol resist"><span>저항 (짝꿍)</span><b class="mlim-rel-n">' + mate.emoji + ' ' + esc(mate.short) + '</b></div>' +
          '<div class="mlim-tcg-rx"><span>💊 처방전</span><p class="mlim-remedy-t">' + esc(t.remedy) + '</p></div>' +
        '</div>' +
        '<p class="mlim-disc">※ 재미용 테스트 · 투자 권유 아님 · 투자 판단의 책임은 본인에게 있습니다</p>' +
        '<div class="mlim-acts">' +
          '<button type="button" class="mlim-btn mlim-btn-gold" data-act="card">📸 공유 카드 만들기</button>' +
          '<div class="mlim-acts2">' +
            '<button type="button" class="mlim-btn mlim-btn-ghost" data-act="restart">🔄 다시 하기</button>' +
            '<button type="button" class="mlim-btn mlim-btn-ghost" data-act="close">닫기</button>' +
          '</div>' +
        '</div>' +
      '</div>'
    );
    if (animate !== false) {
      var fills = st.body.querySelectorAll('.mlim-barfill');
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          for (var i = 0; i < fills.length; i++) fills[i].style.width = fills[i].getAttribute('data-v') + '%';
        });
      });
    } else {
      var f2 = st.body.querySelectorAll('.mlim-barfill');
      for (var j = 0; j < f2.length; j++) { f2[j].style.transition = 'none'; f2[j].style.width = f2[j].getAttribute('data-v') + '%'; }
    }
  }

  /* ══════════════════════════════════════════════════════════════════
     공유 카드 캔버스 (1080 × 1350 · 2x = 2160 × 2700)
     마켓라이브 포켓몬 TCG 트레이딩 카드 스타일
     ══════════════════════════════════════════════════════════════════ */
  var CW = 1080, CH = 1350, CPAD = 84, CL = CPAD, CR = CW - CPAD, CIN = CR - CL;
  var C_TOP = 154, C_BOT = 1238;
  var C_AVAIL = C_BOT - C_TOP;
  var GAPS = [18, 16, 10, 16, 14]; /* name→illus→skill1→skill2→stats→bottom */

  function rr(g, x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    g.beginPath();
    if (g.roundRect) { g.roundRect(x, y, w, h, r); return; }
    g.moveTo(x + r, y);
    g.arcTo(x + w, y, x + w, y + h, r);
    g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + w, y, r);
    g.closePath();
  }
  function ink(g, weight, size, str) {
    g.font = weight + ' ' + size + 'px ' + FONT;
    var m = g.measureText(String(str == null ? '' : str) || ' ');
    var a = m.actualBoundingBoxAscent, d = m.actualBoundingBoxDescent;
    if (!(a > 0)) a = size * 0.78;
    if (!(d >= 0)) d = size * 0.22;
    return { a: a, d: d, w: m.width };
  }
  function fitText(g, text, maxW, weight, size, minSize) {
    var s = size;
    var str = String(text == null ? '' : text);
    g.font = weight + ' ' + s + 'px ' + FONT;
    while (s > (minSize || 8) && g.measureText(str).width > maxW) { s -= 0.5; g.font = weight + ' ' + s + 'px ' + FONT; }
    return { text: str, size: s };
  }
  function wrapText(g, text, maxW, weight, size) {
    var str = String(text == null ? '' : text);
    g.font = weight + ' ' + size + 'px ' + FONT;
    if (g.measureText(str).width <= maxW) return [str];
    var words = str.split(/\s+/);
    var out = [], cur = '';
    for (var i = 0; i < words.length; i++) {
      var w = words[i];
      var test = cur ? cur + ' ' + w : w;
      if (g.measureText(test).width <= maxW) { cur = test; continue; }
      if (cur) { out.push(cur); cur = ''; }
      if (g.measureText(w).width <= maxW) { cur = w; continue; }
      /* 단어 하나가 너무 길면 글자 단위로 자른다 */
      var piece = '';
      for (var j = 0; j < w.length; j++) {
        if (g.measureText(piece + w[j]).width <= maxW) piece += w[j];
        else { if (piece) out.push(piece); piece = w[j]; }
      }
      cur = piece;
    }
    if (cur) out.push(cur);
    return out.length ? out : [''];
  }
  /* 제목: 한 줄에 들어가면 1줄, 아니면 단어 경계에서 균형 있게 2줄 */
  function titleLayout(g, name, maxW, size, lh) {
    g.font = '900 ' + size + 'px ' + FONT;
    var fullW = g.measureText(name).width;
    var lines = null, fs = size;
    if (fullW <= maxW) {
      lines = [name];
    } else {
      for (var tryS = size; tryS >= size * 0.7; tryS -= 2) {
        g.font = '900 ' + tryS + 'px ' + FONT;
        var best = null;
        var idxs = [];
        for (var i = 0; i < name.length; i++) if (name[i] === ' ') idxs.push(i);
        if (!idxs.length) for (var k = 1; k < name.length; k++) idxs.push(k);
        for (var n = 0; n < idxs.length; n++) {
          var p = idxs[n];
          var a = name.slice(0, p).trim();
          var b = name.slice(name[p] === ' ' ? p + 1 : p).trim();
          if (!a || !b) continue;
          var wa = g.measureText(a).width, wb = g.measureText(b).width;
          if (wa <= maxW && wb <= maxW) {
            var mx = Math.max(wa, wb);
            if (!best || mx < best.mx) best = { lines: [a, b], mx: mx };
          }
        }
        if (best) { lines = best.lines; fs = tryS; break; }
      }
      if (!lines) {
        var mid = Math.ceil(name.length / 2);
        lines = [name.slice(0, mid), name.slice(mid)];
        fs = size * 0.7;
      }
    }
    var lh2 = lh * (fs / size);
    g.font = '900 ' + fs + 'px ' + FONT;
    var asc = 0, desc = 0;
    lines.forEach(function (ln) {
      var m = g.measureText(ln);
      asc = Math.max(asc, m.actualBoundingBoxAscent > 0 ? m.actualBoundingBoxAscent : fs * 0.78);
      desc = Math.max(desc, m.actualBoundingBoxDescent >= 0 ? m.actualBoundingBoxDescent : fs * 0.22);
    });
    return { lines: lines, fs: fs, lh: lh2, a: asc, d: desc, h: (lines.length - 1) * lh2 + asc + desc };
  }

  /* ── 카드 이름: 한 줄에 들어가게 최소 크기까지 줄이고, 그래도 넘치면 2줄 ── */
  function nameLayout(g, name, maxW, size, lh) {
    var s = size;
    g.font = '900 ' + s + 'px ' + FONT;
    while (s > size * 0.66 && g.measureText(name).width > maxW) { s -= 1; g.font = '900 ' + s + 'px ' + FONT; }
    if (g.measureText(name).width <= maxW) {
      var i1 = ink(g, 900, s, name);
      return { lines: [name], fs: s, lh: lh * (s / size), a: i1.a, d: i1.d, h: i1.a + i1.d };
    }
    return titleLayout(g, name, maxW, size * 0.8, lh * 0.8);
  }

  /* ── 로고 이미지 (최종 로고 icons/icon-192.png) + 벡터 폴백 ── */
  var logoImg = null, logoState = 0; /* 0 대기 · 1 성공 · 2 실패 */
  function initLogo() {
    try {
      if (logoState !== 0) return;
      if (typeof Image === 'undefined') { logoState = 2; return; }
      logoImg = new Image();
      logoImg.onload = function () { logoState = (logoImg.naturalWidth > 0) ? 1 : 2; };
      logoImg.onerror = function () { logoState = 2; };
      logoImg.src = (BASE || '/') + 'icons/icon-192.png';
    } catch (_) { logoState = 2; }
  }
  function ensureLogo(timeoutMs) {
    return new Promise(function (resolve) {
      initLogo();
      if (logoState === 1) { resolve(true); return; }
      if (logoState === 2) { resolve(false); return; }
      var waited = 0, step = 50, limit = timeoutMs || 900;
      var t = setInterval(function () {
        waited += step;
        if (logoState === 1) { clearInterval(t); resolve(true); }
        else if (logoState === 2 || waited >= limit) { clearInterval(t); resolve(logoState === 1); }
      }, step);
    });
  }
  function drawLogo(g, cx, cy, r) {
    if (logoState === 1 && logoImg && logoImg.naturalWidth > 0) {
      try {
        var d = r * 2.45, x0 = cx - d / 2, y0 = cy - d / 2, rad = d * 0.28;
        g.save();
        rr(g, x0, y0, d, d, rad); g.clip();
        g.drawImage(logoImg, x0, y0, d, d);
        g.restore();
        g.save(); rr(g, x0 + 0.5, y0 + 0.5, d - 1, d - 1, Math.max(1, rad - 0.5));
        g.strokeStyle = 'rgba(245,196,91,.34)'; g.lineWidth = 1; g.stroke(); g.restore();
        return;
      } catch (_) {}
    }
    /* 벡터 폴백 — 라이브 링 마크 */
    try {
      var t = Math.max(1.2, r * 0.16);
      g.save(); g.lineCap = 'butt'; g.lineWidth = t;
      g.strokeStyle = '#F5C45B';
      g.beginPath(); g.arc(cx, cy, r, Math.PI * 0.76, Math.PI * 1.80); g.stroke();
      g.strokeStyle = '#F9F5E9';
      g.beginPath(); g.arc(cx, cy, r, -Math.PI * 0.15, Math.PI * 0.44); g.stroke();
      g.fillStyle = '#EF4444';
      g.beginPath(); g.arc(cx + r * 0.70, cy - r * 0.72, Math.max(1.4, r * 0.18), 0, Math.PI * 2); g.fill();
      var bw = r * 0.235, gap = r * 0.135, bot = cy + r * 0.84;
      var hs = [r * 0.82, r * 1.22, r * 1.66];
      var cols = ['#F9F5E9', '#F5C45B', '#F9F5E9'];
      var x0b = cx - (bw * 1.5 + gap);
      for (var i = 0; i < 3; i++) {
        var bx = x0b + i * (bw + gap);
        g.fillStyle = cols[i];
        rr(g, bx, bot - hs[i], bw, hs[i], bw * 0.28); g.fill();
      }
      g.restore();
    } catch (_) {}
  }

  /* ── TCG 메타 조회 ── */
  function tcgOf(t) {
    return TCG[Math.max(0, Math.min(TCG.length - 1, (t.no || 1) - 1))] || TCG[0];
  }
  function star4(g, cx, cy, r, color, alpha) {
    g.save();
    g.globalAlpha = alpha == null ? 1 : alpha;
    g.fillStyle = color;
    g.beginPath();
    for (var i = 0; i < 8; i++) {
      var ang = -Math.PI / 2 + i * Math.PI / 4;
      var rad = (i % 2 === 0) ? r : r * 0.32;
      var px = cx + Math.cos(ang) * rad, py = cy + Math.sin(ang) * rad;
      if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
    }
    g.closePath(); g.fill();
    g.restore();
  }

  /* ── 카드 레이아웃 계산 (k: 전체 배율) ── */
  function calcCardLayout(g, t, k) {
    var tc = tcgOf(t);
    var m = {
      name: 46 * k, nameLH: 54 * k,
      hp: 44 * k, hpLbl: 19 * k, dexFs: 20 * k,
      skillName: 26 * k, skillDmg: 27 * k, skillDesc: 21 * k, skillDescLH: 29 * k,
      orbR: 14 * k, orbGap: 30 * k,
      sec: 23 * k, secR: 18 * k, statL: 23 * k, statV: 26 * k, barH: 12 * k,
      weakLbl: 16 * k, weakVal: 22 * k, remLbl: 17 * k, rem: 20 * k, remLH: 27 * k
    };
    g.textBaseline = 'alphabetic'; g.textAlign = 'left';

    /* 1) 이름 바 — 도감 칩 + 큰 유형명 | HP + 속성 엠블럼 */
    var dex = 'No.' + pad2(t.no);
    g.font = '900 ' + m.dexFs + 'px ' + FONT;
    var dexW = g.measureText(dex).width + 30 * k;
    var dexH = 38 * k;
    var embR = 36 * k;
    var hpNum = String(t.stats.m * 10);
    g.font = '900 ' + m.hp + 'px ' + FONT;
    var hpNumW = g.measureText(hpNum).width;
    var hpNumI = ink(g, 900, m.hp, hpNum);
    g.font = '900 ' + m.hpLbl + 'px ' + FONT;
    var hpLblW = g.measureText('HP').width;
    var hpBlockW = hpLblW + 8 * k + hpNumW;
    var rightLeft = CR - embR * 2 - 12 * k - hpBlockW;
    var nameX0 = CL + dexW + 14 * k;
    var nameMaxW = Math.max(120 * k, rightLeft - 12 * k - nameX0);
    var nm = nameLayout(g, t.name, nameMaxW, m.name, m.nameLH);
    var nameRowH = Math.max(84 * k, nm.h + 24 * k, embR * 2 + 12 * k, dexH + 8 * k);

    /* 2) 홀로그램 일러스트 액자 */
    var illusH = 448 * k;

    /* 3) TCG 기술 2개 박스 */
    function skillLay(sk, desc, passive) {
      var prefix = passive ? '패시브 · ' : '필살기 · ';
      var nameTxt = prefix + sk.name;
      var dmgTxt = passive ? sk.val : sk.dmg;
      var cost = passive ? 0 : sk.cost;
      var dmgI = ink(g, 900, m.skillDmg, dmgTxt);
      var orbH = 28 * k;
      var row1H = Math.max(orbH, ink(g, 900, m.skillName, nameTxt).a + ink(g, 900, m.skillName, nameTxt).d, dmgI.a + dmgI.d);
      var leftW = passive ? (26 * k + orbH + 10 * k) : (64 * k + (cost - 1) * m.orbGap);
      var maxNameW = CIN - leftW - 26 * k - dmgI.w - 14 * k;
      var nf = fitText(g, nameTxt, maxNameW, 900, m.skillName, 17 * k);
      var ni = ink(g, 900, nf.size, nf.text);
      var lines = wrapText(g, desc, CIN - 52 * k, 600, m.skillDesc);
      var dI = ink(g, 600, m.skillDesc, lines[0] || '가');
      var dLast = ink(g, 600, m.skillDesc, lines[lines.length - 1] || '가');
      var descH = (lines.length - 1) * m.skillDescLH + dI.a + dLast.d;
      var h = 14 * k + row1H + 8 * k + descH + 15 * k;
      return {
        h: h, row1H: row1H, orbR: m.orbR, orbGap: m.orbGap, cost: cost, passive: !!passive,
        nameTxt: nf.text, nameFs: nf.size, nameA: ni.a, nameD: ni.d,
        dmgTxt: dmgTxt, dmgFs: m.skillDmg, dmgA: dmgI.a, dmgD: dmgI.d,
        lines: lines, descFs: m.skillDesc, descLH: m.skillDescLH, descA: dI.a
      };
    }
    var s1 = skillLay(tc.skill1, t.roasts[0], false);
    var s2 = skillLay(tc.skill2, t.roasts[1], true);

    /* 4) 4대 능력치 2×2 (컴팩트) */
    var secL = ink(g, 800, m.sec, '📊 4대 능력치');
    var secR = ink(g, 700, m.secR, '0 ~ 100');
    var secH = Math.max(secL.a, secR.a) + Math.max(secL.d, secR.d);
    var ascS = 0, descS = 0;
    STAT_DEFS.forEach(function (d) {
      var il = ink(g, 800, m.statL, d[0]);
      var iv = ink(g, 900, m.statV, String(t.stats[d[1]]));
      ascS = Math.max(ascS, il.a, iv.a);
      descS = Math.max(descS, il.d, iv.d);
    });
    var cellH = ascS + descS + 6 * k + m.barH;
    var rowGap = 12 * k;
    var statsH = secH + 12 * k + cellH * 2 + rowGap;

    /* 5) 하단 약점 / 저항 / 처방전 바 */
    var padB = 16 * k;
    var lblW = ink(g, 800, m.weakLbl, '약점 (상극 ×2)');
    var lblR = ink(g, 800, m.remLbl, '💊 처방전');
    var topH = Math.max(lblW.a, lblR.a) + Math.max(lblW.d, lblR.d);
    var valI = ink(g, 900, m.weakVal, '가');
    var w1 = 204 * k, w2 = 204 * k;
    var w3 = CIN - 36 * k - w1 - w2 - 32 * k;
    var remLines = wrapText(g, t.remedy, w3, 700, m.rem);
    var remI = ink(g, 700, m.rem, remLines[0] || '가');
    var remD = ink(g, 700, m.rem, remLines[remLines.length - 1] || '가');
    var remBlockH = (remLines.length - 1) * m.remLH + remI.a + remD.d;
    var leftH = topH + 7 * k + valI.a + valI.d;
    var rightH = topH + 6 * k + remBlockH;
    var bottomH = Math.max(leftH, rightH) + padB * 2;

    var gapsH = GAPS.reduce(function (a, b) { return a + b; }, 0) * k;
    var total = nameRowH + illusH + s1.h + s2.h + statsH + bottomH + gapsH;

    return {
      k: k, tc: tc, total: total,
      blocks: {
        name: {
          h: nameRowH, dex: dex, dexW: dexW, dexH: dexH, nameX0: nameX0, name: nm,
          hpNum: hpNum, hpNumW: hpNumW, hpNumA: hpNumI.a, hpNumD: hpNumI.d, hpLblW: hpLblW, hpFs: m.hp, hpLblFs: m.hpLbl,
          embR: embR
        },
        illus: { h: illusH },
        skill1: s1,
        skill2: s2,
        stats: { h: statsH, secL: secL, secR: secR, secH: secH, ascS: ascS, descS: descS, cellH: cellH, rowGap: rowGap, fsSec: m.sec, fsSecR: m.secR, fsStatL: m.statL, fsStatV: m.statV, barH: m.barH },
        bottom: { h: bottomH, w1: w1, w2: w2, w3: w3, topH: topH, lblA: Math.max(lblW.a, lblR.a), valA: valI.a, valD: valI.d, remA: remI.a, remLines: remLines, fsWeakLbl: m.weakLbl, fsWeakVal: m.weakVal, fsRemLbl: m.remLbl, fsRem: m.rem, remLH: m.remLH }
      }
    };
  }

  /* ── 카드 배경 + 프레임 ── */
  function drawCardBackground(g, t) {
    var bg = g.createLinearGradient(0, 0, 0, CH);
    bg.addColorStop(0, '#050a15');
    bg.addColorStop(0.45, '#0c1730');
    bg.addColorStop(1, '#050a15');
    g.fillStyle = bg; g.fillRect(0, 0, CW, CH);

    /* 속성 글로우 */
    var gl = g.createRadialGradient(CW - 60, 40, 10, CW - 60, 40, 620);
    gl.addColorStop(0, hexA(t.color, 0.26)); gl.addColorStop(1, hexA(t.color, 0));
    g.fillStyle = gl; g.fillRect(0, 0, CW, CH);

    var gl2 = g.createRadialGradient(20, CH - 20, 10, 20, CH - 20, 560);
    gl2.addColorStop(0, 'rgba(96,165,250,0.20)'); gl2.addColorStop(1, 'rgba(96,165,250,0)');
    g.fillStyle = gl2; g.fillRect(0, 0, CW, CH);

    var gl3 = g.createRadialGradient(CW / 2, 260, 10, CW / 2, 260, 480);
    gl3.addColorStop(0, hexA(t.color, 0.14)); gl3.addColorStop(1, hexA(t.color, 0));
    g.fillStyle = gl3; g.fillRect(0, 0, CW, CH);

    /* 카드 전체 미세 홀로그램 시트 */
    var sheet = g.createLinearGradient(0, CH, CW, 0);
    sheet.addColorStop(0, 'rgba(0,229,255,0)');
    sheet.addColorStop(0.18, 'rgba(0,229,255,0.035)');
    sheet.addColorStop(0.36, 'rgba(255,0,200,0.03)');
    sheet.addColorStop(0.55, 'rgba(255,225,0,0.03)');
    sheet.addColorStop(0.74, 'rgba(0,255,170,0.03)');
    sheet.addColorStop(1, 'rgba(0,229,255,0)');
    g.fillStyle = sheet; g.fillRect(0, 0, CW, CH);

    /* 두툼한 골드 메탈 프레임 */
    var fg = g.createLinearGradient(26, 26, CW - 26, CH - 26);
    fg.addColorStop(0, '#fff2c0');
    fg.addColorStop(0.22, '#f5c451');
    fg.addColorStop(0.46, '#a9782a');
    fg.addColorStop(0.62, '#f5c451');
    fg.addColorStop(0.84, '#ffe7a8');
    fg.addColorStop(1, '#8a6220');
    rr(g, 28, 28, CW - 56, CH - 56, 46);
    g.strokeStyle = fg; g.lineWidth = 8; g.stroke();

    rr(g, 34, 34, CW - 68, CH - 68, 40);
    g.strokeStyle = 'rgba(0,0,0,0.55)'; g.lineWidth = 1.6; g.stroke();
    rr(g, 46, 46, CW - 92, CH - 92, 32);
    g.strokeStyle = 'rgba(245,196,81,0.26)'; g.lineWidth = 1.2; g.stroke();

    /* 모서리 다이아몬드 스터드 4개 */
    [[52, 52], [CW - 52, 52], [52, CH - 52], [CW - 52, CH - 52]].forEach(function (p) {
      star4(g, p[0], p[1], 6.5, '#ffe7a8', 0.95);
    });
  }

  /* ── 헤더 바 · 푸터 바 ── */
  function drawCardChrome(g) {
    /* 헤더 — 왼쪽: [로고] 마켓라이브 / 오른쪽: K-개미 투자 성향 테스트 */
    drawLogo(g, CL + 20, 96, 16.3);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.fillStyle = '#f2c45c'; g.font = '800 27px ' + FONT;
    g.fillText('마켓라이브', CL + 46, 105);
    g.textAlign = 'right'; g.fillStyle = '#f2c45c'; g.font = '800 24px ' + FONT;
    g.fillText('K-개미 투자 성향 테스트', CR, 105);
    g.strokeStyle = 'rgba(245,196,81,0.24)'; g.lineWidth = 1.2;
    g.beginPath(); g.moveTo(CL, 140); g.lineTo(CR, 140); g.stroke();

    /* 푸터 — 왼쪽: 면책 문구 ↔ 오른쪽: [로고] marketlive.kr */
    g.strokeStyle = 'rgba(245,196,81,0.24)'; g.lineWidth = 1.2;
    g.beginPath(); g.moveTo(CL, C_BOT); g.lineTo(CR, C_BOT); g.stroke();
    g.textAlign = 'left'; g.fillStyle = '#8d94a6'; g.font = '600 20px ' + FONT;
    g.fillText('※ 재미용 테스트 · 투자 권유 아님', CL, 1287);
    g.textAlign = 'right'; g.fillStyle = '#60A5FA'; g.font = '800 26px ' + FONT;
    var url = 'marketlive.kr';
    g.fillText(url, CR, 1287);
    var uw = g.measureText(url).width;
    g.strokeStyle = 'rgba(96,165,250,0.9)'; g.lineWidth = 1.6;
    g.beginPath(); g.moveTo(CR - uw, 1294); g.lineTo(CR, 1294); g.stroke();
    drawLogo(g, CR - uw - 26, 1278, 11);
    g.textAlign = 'left';
  }

  /* ── 이름 바: No.01 도감 칩 + 큰 유형명 | HP + 속성 엠블럼 ── */
  function drawNameBar(g, t, tc, b, k) {
    var y = b.y, cy = y + b.h / 2;
    /* 도감 칩 */
    var dg = g.createLinearGradient(0, cy - b.dexH / 2, 0, cy + b.dexH / 2);
    dg.addColorStop(0, '#ffe7a8'); dg.addColorStop(0.55, '#f5c451'); dg.addColorStop(1, '#c98f2b');
    rr(g, CL, cy - b.dexH / 2, b.dexW, b.dexH, b.dexH / 2);
    g.fillStyle = dg; g.fill();
    g.strokeStyle = 'rgba(255,255,255,0.45)'; g.lineWidth = 1; g.stroke();
    g.font = '900 ' + (20 * k) + 'px ' + FONT;
    g.fillStyle = '#1a1305'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(b.dex, CL + b.dexW / 2, cy + 1);

    /* 큰 유형명 */
    g.textBaseline = 'alphabetic'; g.textAlign = 'left';
    g.font = '900 ' + b.name.fs + 'px ' + FONT;
    var grad = g.createLinearGradient(0, cy - b.name.fs * 0.55, 0, cy + b.name.fs * 0.45);
    grad.addColorStop(0, '#ffffff'); grad.addColorStop(0.55, '#ffe7a8'); grad.addColorStop(1, '#f5c451');
    g.fillStyle = grad;
    if (b.name.lines.length === 1) {
      g.fillText(b.name.lines[0], b.nameX0, cy + (b.name.a - b.name.d) / 2);
    } else {
      var totalH = (b.name.lines.length - 1) * b.name.lh + b.name.a + b.name.d;
      var ty = cy - totalH / 2 + b.name.a;
      for (var i = 0; i < b.name.lines.length; i++) g.fillText(b.name.lines[i], b.nameX0, ty + i * b.name.lh);
    }

    /* HP + 속성 엠블럼 (오른쪽 끝 = CR) */
    var embCx = CR - b.embR, embCy = cy;
    var hpRight = embCx - b.embR - 12 * k;
    var hpBase = cy + (b.hpNumA - b.hpNumD) / 2;
    g.textAlign = 'right'; g.textBaseline = 'alphabetic';
    g.font = '900 ' + b.hpFs + 'px ' + FONT;
    var hpCol = g.createLinearGradient(0, hpBase - b.hpFs * 0.75, 0, hpBase + b.hpFs * 0.15);
    hpCol.addColorStop(0, '#ffffff'); hpCol.addColorStop(1, '#ffd0d6');
    g.fillStyle = hpCol;
    g.fillText(b.hpNum, hpRight, hpBase);
    g.font = '900 ' + b.hpLblFs + 'px ' + FONT;
    g.fillStyle = '#ff6b7a';
    g.fillText('HP', hpRight - b.hpNumW - 8 * k, hpBase - 1 * k);

    /* 속성 엠블럼 */
    g.save();
    g.shadowColor = hexA(t.color, 0.8); g.shadowBlur = 18 * k;
    g.beginPath(); g.arc(embCx, embCy, b.embR, 0, Math.PI * 2);
    var eg = g.createRadialGradient(embCx - b.embR * 0.35, embCy - b.embR * 0.4, 2 * k, embCx, embCy, b.embR);
    eg.addColorStop(0, 'rgba(255,255,255,0.95)');
    eg.addColorStop(0.36, t.color);
    eg.addColorStop(1, '#0a1222');
    g.fillStyle = eg; g.fill();
    g.restore();
    g.beginPath(); g.arc(embCx, embCy, b.embR, 0, Math.PI * 2);
    g.strokeStyle = 'rgba(255,255,255,0.6)'; g.lineWidth = 2 * k; g.stroke();
    g.beginPath(); g.arc(embCx, embCy, b.embR + 3.5 * k, 0, Math.PI * 2);
    g.strokeStyle = hexA(t.color, 0.9); g.lineWidth = 1.6 * k; g.stroke();
    g.font = '400 ' + (30 * k) + 'px ' + EMOJI_FONT;
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff';
    g.fillText(tc.emblem, embCx, embCy - 5 * k);
    g.font = '800 ' + (11.5 * k) + 'px ' + FONT;
    g.fillStyle = '#ffffff';
    g.fillText(tc.typeName, embCx, embCy + 20 * k);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  }

  /* ── 홀로그램 일러스트 액자 ── */
  function drawIllustration(g, t, tc, b, k) {
    var x = CL, y = b.y, w = CIN, h = b.h;
    var r = 26 * k;
    g.save();
    g.shadowColor = hexA(t.color, 0.45); g.shadowBlur = 26 * k;
    rr(g, x, y, w, h, r); g.fillStyle = '#0a1428'; g.fill();
    g.restore();

    var inset = 8 * k;
    var ix = x + inset, iy = y + inset, iw = w - inset * 2, ih = h - inset * 2, ir = Math.max(4, r - inset);
    var cx = x + w / 2, cy = y + h * 0.42;

    /* 내용 클립 */
    g.save();
    rr(g, ix, iy, iw, ih, ir); g.clip();

    /* 기본 그라데이션 + 속성 글로우 */
    var bg = g.createLinearGradient(ix, iy, ix + iw, iy + ih);
    bg.addColorStop(0, hexA(t.color, 0.34));
    bg.addColorStop(0.45, '#0b1730');
    bg.addColorStop(1, hexA(t.color, 0.28));
    g.fillStyle = bg; g.fillRect(ix, iy, iw, ih);

    var gl = g.createRadialGradient(cx, cy, 8, cx, cy, 320 * k);
    gl.addColorStop(0, hexA(t.color, 0.62)); gl.addColorStop(0.45, hexA(t.color, 0.22)); gl.addColorStop(1, hexA(t.color, 0));
    g.fillStyle = gl; g.fillRect(ix, iy, iw, ih);

    /* 대각선 프리즘 포일 (무지개 그라데이션) */
    var foil = g.createLinearGradient(ix, iy + ih, ix + iw, iy);
    foil.addColorStop(0, 'rgba(0,229,255,0)');
    foil.addColorStop(0.12, 'rgba(0,229,255,0.16)');
    foil.addColorStop(0.24, 'rgba(255,255,255,0.04)');
    foil.addColorStop(0.36, 'rgba(255,0,200,0.15)');
    foil.addColorStop(0.48, 'rgba(255,255,255,0.03)');
    foil.addColorStop(0.60, 'rgba(255,225,0,0.14)');
    foil.addColorStop(0.72, 'rgba(0,255,170,0.12)');
    foil.addColorStop(0.84, 'rgba(255,255,255,0.04)');
    foil.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = foil; g.fillRect(ix, iy, iw, ih);

    /* 사선 스트라이프 반사광 */
    g.save();
    g.translate(cx, cy); g.rotate(-0.44);
    var span = 760 * k;
    [[-330, 54, 0.10], [-150, 22, 0.17], [40, 76, 0.06], [230, 26, 0.14], [380, 40, 0.08]].forEach(function (s) {
      var bx = s[0] * k, bw = s[1] * k;
      var sg = g.createLinearGradient(bx - bw / 2, 0, bx + bw / 2, 0);
      sg.addColorStop(0, 'rgba(255,255,255,0)');
      sg.addColorStop(0.5, 'rgba(255,255,255,' + s[2] + ')');
      sg.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = sg;
      g.fillRect(bx - bw / 2, -span, bw, span * 2);
    });
    g.restore();

    /* 기하 아트 — 별빛 광선 + 다이아몬드 프레임 */
    g.save();
    g.translate(cx, cy);
    for (var i = 0; i < 24; i++) {
      var ang = i * Math.PI / 12;
      var len = (i % 2 === 0) ? 168 * k : 138 * k;
      g.beginPath();
      g.moveTo(Math.cos(ang) * 102 * k, Math.sin(ang) * 102 * k);
      g.lineTo(Math.cos(ang) * len, Math.sin(ang) * len);
      g.strokeStyle = 'rgba(255,255,255,' + (i % 2 === 0 ? '0.16' : '0.09') + ')';
      g.lineWidth = 1.6 * k;
      g.stroke();
    }
    g.rotate(Math.PI / 4);
    g.strokeStyle = hexA(t.color, 0.42); g.lineWidth = 2 * k;
    g.strokeRect(-128 * k, -128 * k, 256 * k, 256 * k);
    g.strokeStyle = 'rgba(255,255,255,0.16)'; g.lineWidth = 1 * k;
    g.strokeRect(-104 * k, -104 * k, 208 * k, 208 * k);
    g.restore();

    /* 동심원 링 + 대형 엠블럼 */
    g.beginPath(); g.arc(cx, cy, 112 * k, 0, Math.PI * 2);
    g.strokeStyle = hexA(t.color, 0.65); g.lineWidth = 3 * k; g.stroke();
    try {
      g.save();
      g.setLineDash([5 * k, 9 * k]);
      g.beginPath(); g.arc(cx, cy, 98 * k, 0, Math.PI * 2);
      g.strokeStyle = 'rgba(255,255,255,0.38)'; g.lineWidth = 1.6 * k; g.stroke();
      g.restore();
    } catch (_) {}

    var disc = g.createRadialGradient(cx - 24 * k, cy - 30 * k, 4 * k, cx, cy, 84 * k);
    disc.addColorStop(0, 'rgba(255,255,255,0.95)');
    disc.addColorStop(0.30, t.color);
    disc.addColorStop(1, 'rgba(8,14,28,0.95)');
    g.beginPath(); g.arc(cx, cy, 84 * k, 0, Math.PI * 2);
    g.fillStyle = disc; g.fill();
    g.strokeStyle = 'rgba(255,255,255,0.65)'; g.lineWidth = 2 * k; g.stroke();

    g.font = '400 ' + (104 * k) + 'px ' + EMOJI_FONT;
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff';
    g.fillText(tc.emblem, cx, cy + 4 * k);
    g.textBaseline = 'alphabetic';

    /* 반짝임 별 4종 */
    [[-300, -118, 15, 0.85], [285, -126, 19, 0.9], [330, 52, 11, 0.7], [-265, 62, 12, 0.7], [-170, 130, 8, 0.55], [205, 128, 9, 0.6]].forEach(function (s) {
      star4(g, cx + s[0] * k, cy + s[1] * k, s[2] * k, '#fff8dc', s[3]);
    });

    /* 상단 도감 / 속성 칩 */
    var chipY = iy + 20 * k, chipH = 32 * k;
    g.font = '800 ' + (16 * k) + 'px ' + FONT;
    g.textAlign = 'left'; g.textBaseline = 'middle';
    var dexTxt = 'No.' + pad2(t.no) + ' / 08';
    var dexWd = g.measureText(dexTxt).width + 26 * k;
    rr(g, ix + 20 * k, chipY, dexWd, chipH, chipH / 2);
    g.fillStyle = 'rgba(5,10,22,0.68)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.6)'; g.lineWidth = 1.2 * k; g.stroke();
    g.fillStyle = '#ffd98a';
    g.fillText(dexTxt, ix + 20 * k + 13 * k, chipY + chipH / 2 + 1);

    var typeTxt = tc.typeName + ' 타입';
    var typeWd = g.measureText(typeTxt).width + 26 * k;
    var typeX = ix + iw - 20 * k - typeWd;
    rr(g, typeX, chipY, typeWd, chipH, chipH / 2);
    g.fillStyle = 'rgba(5,10,22,0.68)'; g.fill();
    g.strokeStyle = hexA(t.color, 0.75); g.lineWidth = 1.2 * k; g.stroke();
    g.fillStyle = '#ffffff';
    g.fillText(typeTxt, typeX + 13 * k, chipY + chipH / 2 + 1);

    /* 하단 도감 한 줄 요약 + 플레이버 텍스트 */
    var stripH = 92 * k;
    var sg2 = g.createLinearGradient(0, iy + ih - stripH - 26 * k, 0, iy + ih);
    sg2.addColorStop(0, 'rgba(4,8,18,0)');
    sg2.addColorStop(0.35, 'rgba(4,8,18,0.72)');
    sg2.addColorStop(1, 'rgba(4,8,18,0.92)');
    g.fillStyle = sg2; g.fillRect(ix, iy + ih - stripH - 26 * k, iw, stripH + 26 * k);

    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    var sumFit = fitText(g, t.summary, iw - 70 * k, 800, 24 * k, 16 * k);
    g.font = '800 ' + sumFit.size + 'px ' + FONT;
    g.fillStyle = '#fff6e2';
    g.fillText(sumFit.text, cx, iy + ih - 50 * k);
    var flFit = fitText(g, '“' + t.roasts[2] + '”', iw - 90 * k, 600, 18.5 * k, 13 * k);
    g.font = '600 ' + flFit.size + 'px ' + FONT;
    g.fillStyle = '#ffd98a';
    g.fillText(flFit.text, cx, iy + ih - 22 * k);
    g.restore(); /* end clip */

    /* 메탈 베벨 프레임 */
    g.save();
    var metal = g.createLinearGradient(x, y, x + w, y + h);
    metal.addColorStop(0, '#ffffff');
    metal.addColorStop(0.18, t.color);
    metal.addColorStop(0.42, '#0e1a30');
    metal.addColorStop(0.62, t.color);
    metal.addColorStop(0.84, '#ffffff');
    metal.addColorStop(1, t.color);
    rr(g, x + 3.5 * k, y + 3.5 * k, w - 7 * k, h - 7 * k, r - 2 * k);
    g.strokeStyle = metal; g.lineWidth = 7 * k; g.stroke();
    rr(g, x + 7.5 * k, y + 7.5 * k, w - 15 * k, h - 15 * k, Math.max(2, ir - 2 * k));
    g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 1.2 * k; g.stroke();
    rr(g, x, y, w, h, r);
    g.strokeStyle = 'rgba(0,0,0,0.55)'; g.lineWidth = 1.5 * k; g.stroke();
    g.restore();

    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
  }

  /* ── TCG 기술 박스 ── */
  function drawSkillBox(g, t, tc, b, k) {
    var x = CL, y = b.y, w = CIN, h = b.h;
    rr(g, x, y, w, h, 18 * k);
    var bg = g.createLinearGradient(0, y, 0, y + h);
    bg.addColorStop(0, '#101c36'); bg.addColorStop(1, '#081020');
    g.fillStyle = bg; g.fill();
    g.strokeStyle = b.passive ? 'rgba(96,165,250,0.36)' : hexA(t.color, 0.5);
    g.lineWidth = 1.3 * k; g.stroke();
    /* 왼쪽 속성 포인트 바 */
    rr(g, x + 1.5 * k, y + 14 * k, 5 * k, h - 28 * k, 2.5 * k);
    g.fillStyle = t.color; g.fill();

    var padX = 26 * k;
    var rowCy = y + 14 * k + b.row1H / 2 + 1 * k;
    var ix;
    if (!b.passive) {
      var ox = x + padX + b.orbR;
      for (var i = 0; i < b.cost; i++) {
        var ocx = ox + i * b.orbGap;
        var og = g.createRadialGradient(ocx - b.orbR * 0.35, rowCy - b.orbR * 0.4, 1 * k, ocx, rowCy, b.orbR);
        og.addColorStop(0, 'rgba(255,255,255,0.92)');
        og.addColorStop(0.4, t.color);
        og.addColorStop(1, '#0b1322');
        g.beginPath(); g.arc(ocx, rowCy, b.orbR, 0, Math.PI * 2);
        g.fillStyle = og; g.fill();
        g.strokeStyle = 'rgba(255,255,255,0.55)'; g.lineWidth = 1.2 * k; g.stroke();
        g.font = '400 ' + (13 * k) + 'px ' + EMOJI_FONT;
        g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillStyle = '#fff';
        g.fillText(tc.emblem, ocx, rowCy + 1 * k);
      }
      ix = ox + (b.cost - 1) * b.orbGap + b.orbR + 10 * k;
    } else {
      var ocx2 = x + padX + b.orbR;
      g.beginPath(); g.arc(ocx2, rowCy, b.orbR, 0, Math.PI * 2);
      g.fillStyle = 'rgba(245,196,81,0.16)'; g.fill();
      g.strokeStyle = '#f5c451'; g.lineWidth = 1.8 * k; g.stroke();
      g.font = '900 ' + (16 * k) + 'px ' + FONT;
      g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#f5c451';
      g.fillText('✦', ocx2, rowCy + 1 * k);
      ix = ocx2 + b.orbR + 10 * k;
    }

    /* 기술명 */
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.font = '900 ' + b.nameFs + 'px ' + FONT;
    g.fillStyle = '#fff4d6';
    g.fillText(b.nameTxt, ix, rowCy + (b.nameA - b.nameD) / 2);
    /* 오른쪽 데미지 / 수치 */
    g.textAlign = 'right';
    g.font = '900 ' + b.dmgFs + 'px ' + FONT;
    g.fillStyle = t.color;
    g.fillText(b.dmgTxt, x + w - padX, rowCy + (b.dmgA - b.dmgD) / 2);

    /* 설명 (기존 찐 팩폭) */
    g.textAlign = 'left';
    g.font = '600 ' + b.descFs + 'px ' + FONT;
    g.fillStyle = '#dfe6f3';
    var dy = y + 14 * k + b.row1H + 8 * k + b.descA;
    for (var j = 0; j < b.lines.length; j++) {
      g.fillText(b.lines[j], x + padX, dy + j * b.descLH);
    }
    g.textAlign = 'left';
  }

  /* ── 4대 능력치 2×2 ── */
  function drawStats(g, t, b, k) {
    var y = b.y;
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.fillStyle = '#f5c451'; g.font = '800 ' + b.fsSec + 'px ' + FONT;
    g.fillText('📊 4대 능력치', CL, y + b.secL.a);
    g.textAlign = 'right'; g.fillStyle = '#7f8da8'; g.font = '700 ' + b.fsSecR + 'px ' + FONT;
    g.fillText('0 ~ 100', CR, y + b.secR.a);
    var gridTop = y + b.secH + 12 * k;
    var colGap = 16 * k;
    var cellW = (CIN - colGap) / 2;
    STAT_DEFS.forEach(function (d, idx) {
      var col = idx % 2, row = Math.floor(idx / 2);
      var x = CL + col * (cellW + colGap);
      var cy = gridTop + row * (b.cellH + b.rowGap);
      var val = t.stats[d[1]];
      g.textAlign = 'left'; g.fillStyle = '#e6ecf7'; g.font = '800 ' + b.fsStatL + 'px ' + FONT;
      g.fillText(d[0], x, cy + b.ascS);
      g.textAlign = 'right'; g.fillStyle = d[2]; g.font = '900 ' + b.fsStatV + 'px ' + FONT;
      g.fillText(String(val), x + cellW, cy + b.ascS);
      var barTop = cy + b.ascS + b.descS + 6 * k;
      rr(g, x, barTop, cellW, b.barH, b.barH / 2);
      g.fillStyle = 'rgba(255,255,255,0.09)'; g.fill();
      var fw = cellW * Math.max(3, Math.min(100, val)) / 100;
      var fg = g.createLinearGradient(x, 0, x + cellW, 0);
      fg.addColorStop(0, d[2]); fg.addColorStop(1, d[3]);
      rr(g, x, barTop, Math.max(fw, b.barH), b.barH, b.barH / 2);
      g.fillStyle = fg; g.fill();
    });
    g.textAlign = 'left';
  }

  /* ── 하단 약점 / 저항 / 처방전 바 ── */
  function drawBottomBar(g, t, b, k) {
    var x = CL, y = b.y, w = CIN, h = b.h;
    rr(g, x, y, w, h, 20 * k);
    var bg = g.createLinearGradient(0, y, 0, y + h);
    bg.addColorStop(0, 'rgba(245,196,81,0.13)'); bg.addColorStop(1, 'rgba(245,196,81,0.05)');
    g.fillStyle = bg; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.42)'; g.lineWidth = 1.3 * k; g.stroke();

    var padX = 18 * k, padY = 16 * k;
    var x1 = x + padX, w1 = b.w1;
    var x2 = x1 + w1 + 16 * k, w2 = b.w2;
    var x3 = x2 + w2 + 16 * k, w3 = b.w3;
    [x2 - 8 * k, x3 - 8 * k].forEach(function (dx) {
      g.beginPath(); g.moveTo(dx, y + 14 * k); g.lineTo(dx, y + h - 14 * k);
      g.strokeStyle = 'rgba(245,196,81,0.22)'; g.lineWidth = 1; g.stroke();
    });
    var rival = TYPES[t.rival], mate = TYPES[t.mate];

    function col(cx, cw, lbl, lblColor, valTxt) {
      g.textAlign = 'left'; g.textBaseline = 'alphabetic';
      g.fillStyle = lblColor; g.font = '800 ' + b.fsWeakLbl + 'px ' + FONT;
      g.fillText(lbl, cx, y + padY + b.lblA);
      var vf = fitText(g, valTxt, cw - 4 * k, 900, b.fsWeakVal, 14 * k);
      g.font = '900 ' + vf.size + 'px ' + FONT;
      g.fillStyle = '#fff3d9';
      g.fillText(vf.text, cx, y + padY + b.topH + 7 * k + b.valA);
    }
    col(x1, w1, '약점 (상극 ×2)', '#ff8b96', rival.emoji + ' ' + rival.short);
    col(x2, w2, '저항 (짝꿍)', '#f5c451', mate.emoji + ' ' + mate.short);

    /* 처방전 */
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.fillStyle = '#f5c451'; g.font = '800 ' + b.fsRemLbl + 'px ' + FONT;
    g.fillText('💊 처방전', x3, y + padY + b.lblA);
    g.fillStyle = '#fff6e2'; g.font = '700 ' + b.fsRem + 'px ' + FONT;
    var ry = y + padY + b.topH + 6 * k + b.remA;
    for (var i = 0; i < b.remLines.length; i++) {
      g.fillText(b.remLines[i], x3, ry + i * b.remLH);
    }
    g.textAlign = 'left';
  }

  function drawCard(g, t) {
    var tc = tcgOf(t);
    g.textBaseline = 'alphabetic';
    g.textAlign = 'left';
    try { g.letterSpacing = '0px'; } catch (_) {}
    drawCardBackground(g, t);
    drawCardChrome(g);

    /* 높이가 넘치면 k 를 낮춰 재계산 */
    var lay = null;
    for (var k = 1; k >= 0.76; k -= 0.02) {
      lay = calcCardLayout(g, t, k);
      if (lay.total <= C_AVAIL) break;
    }
    var kk = lay.k;
    var extra = Math.max(0, C_AVAIL - lay.total);
    var gapAdd = extra / GAPS.length;
    var B = lay.blocks;
    var y = C_TOP;

    B.name.y = y; drawNameBar(g, t, tc, B.name, kk);
    y += B.name.h + GAPS[0] * kk + gapAdd;
    B.illus.y = y; drawIllustration(g, t, tc, B.illus, kk);
    y += B.illus.h + GAPS[1] * kk + gapAdd;
    B.skill1.y = y; drawSkillBox(g, t, tc, B.skill1, kk);
    y += B.skill1.h + GAPS[2] * kk + gapAdd;
    B.skill2.y = y; drawSkillBox(g, t, tc, B.skill2, kk);
    y += B.skill2.h + GAPS[3] * kk + gapAdd;
    B.stats.y = y; drawStats(g, t, B.stats, kk);
    y += B.stats.h + GAPS[4] * kk + gapAdd;
    B.bottom.y = y; drawBottomBar(g, t, B.bottom, kk);
    return lay;
  }

  function buildCardCanvas(typeIdx) {
    var t = TYPES[typeIdx];
    if (!t) return null;
    var cv = document.createElement('canvas');
    cv.width = CW * 2; cv.height = CH * 2;
    var g = cv.getContext('2d');
    g.scale(2, 2);
    try { g.textBaseline = 'alphabetic'; } catch (_) {}
    drawCard(g, t);
    return cv;
  }

  function cardFileName() {
    var t = TYPES[st.result] || TYPES[0];
    return 'marketlive-k-gaemi-' + t.id + '.png';
  }

  /* ── 공유 카드 뷰 ── */
  function showCard() {
    if (st.result < 0) return;
    st.view = 'card';
    setBody('<div class="mlim-loading">공유 카드 그리는 중…</div>');
    ensureLogo(900).then(function () {
      if (!st.open || st.view !== 'card') return;
      var cv;
      try { cv = buildCardCanvas(st.result); } catch (e) { cv = null; }
      if (!cv) { toast('카드를 만들지 못했어요'); showResult(st.result, false); return; }
      st.cardCanvas = cv;
      revokeCardUrl();
      var done = function (blob) {
        st.cardBlob = blob;
        if (blob) { st.cardUrl = URL.createObjectURL(blob); } else { st.cardUrl = cv.toDataURL('image/png'); }
        renderCardView();
      };
      try {
        if (cv.toBlob) cv.toBlob(function (b) { done(b || null); }, 'image/png');
        else done(null);
      } catch (_) { done(null); }
    });
  }

  function renderCardView() {
    if (!st.open) return;
    var imgSrc = st.cardUrl || (st.cardCanvas ? st.cardCanvas.toDataURL('image/png') : '');
    var canShare = !!(navigator && navigator.share && navigator.canShare);
    var shareHTML = canShare ? '<button type="button" class="mlim-btn mlim-btn-gold" data-act="sharecard">📤 공유하기</button>' : '';
    setBody(
      '<div class="mlim-view mlim-cardview">' +
        '<h2 class="mlim-card-h">공유 카드 완성!</h2>' +
        '<p class="mlim-card-sub">아래 이미지를 길게 눌러 저장하거나 버튼으로 저장·공유하세요</p>' +
        '<div class="mlim-cardwrap"><img id="mlimCardImg" alt="K-개미 투자 성향 공유 카드" draggable="false" src="' + imgSrc + '"></div>' +
        '<div class="mlim-acts' + (canShare ? '' : ' mlim-acts-single') + '">' +
          shareHTML +
          '<button type="button" class="mlim-btn' + (canShare ? ' mlim-btn-ghost' : ' mlim-btn-gold') + '" data-act="savecard">⬇️ 이미지 저장</button>' +
          '<button type="button" class="mlim-btn mlim-btn-ghost" data-act="back">← 결과로 돌아가기</button>' +
        '</div>' +
      '</div>'
    );
  }

  function toast(msg) {
    if (!st.sheet) return;
    var old = st.sheet.querySelector('.mlim-toast');
    if (old) old.remove();
    var el = document.createElement('div');
    el.className = 'mlim-toast';
    el.textContent = msg;
    st.sheet.appendChild(el);
    clearTimeout(st.toastTimer);
    st.toastTimer = setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 2600);
  }

  function saveCard() {
    if (!st.cardBlob) { toast('이미지를 준비 중이에요. 잠시 후 다시 눌러주세요'); return; }
    try {
      var url = URL.createObjectURL(st.cardBlob);
      var a = document.createElement('a');
      a.href = url; a.download = cardFileName();
      a.style.display = 'none';
      document.body.appendChild(a); a.click();
      setTimeout(function () { try { document.body.removeChild(a); } catch (_) {} URL.revokeObjectURL(url); }, 4000);
      toast('저장 시작! 안 되면 이미지를 길게 눌러 저장해 주세요');
    } catch (_) { toast('저장을 열지 못했어요. 이미지를 길게 눌러 저장해 주세요'); }
  }

  function shareCard() {
    if (!st.cardBlob) { toast('이미지를 준비 중이에요. 잠시 후 다시 눌러주세요'); return; }
    var t = TYPES[st.result] || TYPES[0];
    try {
      var file = new File([st.cardBlob], cardFileName(), { type: 'image/png' });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        navigator.share({
          files: [file],
          title: 'K-개미 투자 심리 테스트 · 마켓라이브',
          text: '나는 「' + t.name + '」 — 너는 어떤 K-개미야? marketlive.kr'
        }).catch(function (err) {
          if (err && err.name === 'AbortError') return;
          toast('공유를 열지 못했어요. 이미지 저장을 눌러주세요');
        });
      } else {
        saveCard();
      }
    } catch (_) { saveCard(); }
  }

  /* ────────────────────────────────────────────────────────────────
     초기화 · 전역 API
     ──────────────────────────────────────────────────────────────── */
  try { initLogo(); } catch (_) {}

  window.openInvestMbti = open;
  window.closeInvestMbti = close;
  window.InvestMbti = {
    version: VERSION,
    open: open,
    close: close,
    reset: function () { clearLast(); st.last = null; if (st.open && st.view === 'intro') renderIntro(); },
    getLast: loadLast,
    computeResult: computeResult,
    buildCardCanvas: buildCardCanvas,
    TYPES: TYPES,
    QUESTIONS: QUESTIONS,
    STAT_DEFS: STAT_DEFS,
    TCG: TCG,
    LS_KEY: LS_KEY
  };
})();

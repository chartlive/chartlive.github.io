/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 · 🐉 오늘의 투자 띠별 운세 — 독립 모듈 (v1.0.0)
   ─ 개미놀이터 / 홈 / SEO 랜딩(/fortune/)용. 기존 파일과 충돌하지 않는
     단일 파일 모듈 (CSS 자동 주입 · 외부 라이브러리 0 · 0원 · 저작권 0%).
   ─ 연동: <script src="ml_fortune.js"></script> 한 줄 +
           window.MLFortune.open()   (옵션: open({ date:'YYYY-MM-DD', onSendToLotto: fn }))
   ─ 공개 API: window.MLFortune
       { version, open, close, isOpen, isDetailOpen, openDetail, closeDetail,
         getDaily(dateStr), getDailyText(dateStr),
         buildShareCard(dateStr) → Promise<canvas>, downloadShareCard(dateStr),
         getMyZodiac(), setMyZodiac(id), configure({onSendToLotto}), STORE_KEY, _test }
   ─ 저장: localStorage 키 "ml_fortune_v1"  { v:1, myZodiac:'rat'|null }
   ─ 로또 연동: 상세 시트의 [🍀 행운 숫자로 로또 뽑기] → onSendToLotto([n1,n2], detail)
     + window CustomEvent "ml:fortune-lotto"  detail={ numbers:[n1,n2], zodiac, label, date }
   ─ 결정론: KST 날짜(YYYY-MM-DD) 시드 해시 → 같은 날 누가 봐도 항상 같은 결과,
     매일 00:00 KST 에 12띠 전체가 자동으로 바뀐다.
   ─ 공유: 1080×1350 PNG(<a download>) · 카톡 텍스트 복사(클립보드).
     Web Share API 미사용 · 운영자 개인 닉네임 노출 0건.
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  if (window.MLFortune && window.MLFortune.version) return;

  var VERSION = '1.0.0';
  var STORE_KEY = 'ml_fortune_v1';
  var KST_MS = 9 * 3600e3;
  var FONT_STACK = '"IBM Plex Sans KR","ML Plex Local","Pretendard","Noto Sans CJK KR","Apple SD Gothic Neo","Noto Sans KR",sans-serif';
  var EMOJI_STACK = '"Noto Color Emoji","Apple Color Emoji","Segoe UI Emoji","Noto Emoji",sans-serif';
  var FONT_LINK_ID = 'mlf-font-link';
  var FONT_HREF = 'https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap';
  var SAFETY_TEXT = '※ 재미로 보는 운세이며, 실제 투자 판단과 책임은 본인에게 있어요.';
  var CARD_SAFETY = '※ 재미로만 보세요 · 투자 판단은 본인 몫';
  var CARD_URL = 'marketlive.kr/fortune/';
  var CARD_SEARCH = '🔍 구글·다음에서 "마켓라이브" 검색';

  /* ── 유틸 ─────────────────────────────────────────────────────────── */
  function $(s, r) { return (r || document).querySelector(s); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function kstYmd(ms) {
    var d = new Date((ms == null ? Date.now() : ms) + KST_MS);
    return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
  }
  function normYmd(s) {
    s = String(s == null ? '' : s).trim();
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
    if (!m) return null;
    var y = +m[1], mo = +m[2], da = +m[3];
    var dt = new Date(Date.UTC(y, mo - 1, da));
    if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== mo - 1 || dt.getUTCDate() !== da) return null;
    return s;
  }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  /* ── 시드 해시 PRNG (cyrb128 + mulberry32) ────────────────────────── */
  function cyrb128(str) {
    var h1 = 1779033703, h2 = 3144134277, h3 = 1013904242, h4 = 2773480762;
    for (var i = 0, k; i < str.length; i++) {
      k = str.charCodeAt(i);
      h1 = h2 ^ Math.imul(h1 ^ k, 597399067);
      h2 = h3 ^ Math.imul(h2 ^ k, 2869860233);
      h3 = h4 ^ Math.imul(h3 ^ k, 951274213);
      h4 = h1 ^ Math.imul(h4 ^ k, 2716044179);
    }
    h1 = Math.imul(h3 ^ (h1 >>> 18), 597399067);
    h2 = Math.imul(h4 ^ (h2 >>> 22), 2869860233);
    h3 = Math.imul(h1 ^ (h3 >>> 17), 951274213);
    h4 = Math.imul(h2 ^ (h4 >>> 19), 2716044179);
    return [(h1 ^ h2 ^ h3 ^ h4) >>> 0, (h2 ^ h1) >>> 0, (h3 ^ h1) >>> 0, (h4 ^ h1) >>> 0];
  }
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function seedRng(key) {
    var h = cyrb128(String(key));
    var r = mulberry32(h[0]);
    for (var i = 0; i < 5; i++) r();
    return r;
  }
  function shuffle(arr, rng) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(rng() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function pick(arr, rng) { return arr[Math.floor(rng() * arr.length)]; }
  function range(n, start) { start = (start == null) ? 1 : start; var a = []; for (var i = 0; i < n; i++) a.push(start + i); return a; }

  /* ── 12간지 ───────────────────────────────────────────────────────── */
  var ZODIACS = [
    { id: 'rat',     name: '쥐',     label: '쥐띠',      short: '쥐',     emoji: '🐭', years: [1960, 1972, 1984, 1996, 2008] },
    { id: 'ox',      name: '소',     label: '소띠',      short: '소',     emoji: '🐮', years: [1961, 1973, 1985, 1997, 2009] },
    { id: 'tiger',   name: '호랑이', label: '호랑이띠',  short: '호랑이', emoji: '🐯', years: [1962, 1974, 1986, 1998, 2010] },
    { id: 'rabbit',  name: '토끼',   label: '토끼띠',    short: '토끼',   emoji: '🐰', years: [1963, 1975, 1987, 1999, 2011] },
    { id: 'dragon',  name: '용',     label: '용띠',      short: '용',     emoji: '🐉', years: [1964, 1976, 1988, 2000, 2012] },
    { id: 'snake',   name: '뱀',     label: '뱀띠',      short: '뱀',     emoji: '🐍', years: [1965, 1977, 1989, 2001, 2013] },
    { id: 'horse',   name: '말',     label: '말띠',      short: '말',     emoji: '🐴', years: [1966, 1978, 1990, 2002, 2014] },
    { id: 'sheep',   name: '양',     label: '양띠',      short: '양',     emoji: '🐑', years: [1967, 1979, 1991, 2003, 2015] },
    { id: 'monkey',  name: '원숭이', label: '원숭이띠',  short: '원숭이', emoji: '🐵', years: [1968, 1980, 1992, 2004, 2016] },
    { id: 'rooster', name: '닭',     label: '닭띠',      short: '닭',     emoji: '🐔', years: [1969, 1981, 1993, 2005, 2017] },
    { id: 'dog',     name: '개',     label: '개띠',      short: '개',     emoji: '🐶', years: [1970, 1982, 1994, 2006, 2018] },
    { id: 'pig',     name: '돼지',   label: '돼지띠',    short: '돼지',   emoji: '🐷', years: [1971, 1983, 1995, 2007, 2019] }
  ];
  function findZodiac(id) {
    for (var i = 0; i < ZODIACS.length; i++) if (ZODIACS[i].id === id) return ZODIACS[i];
    return null;
  }

  /* ── 60갑자 간지(일진) · 납음 — 한국천문연구원 음양력 기준(공식) ───── */
  var STEMS = ['갑', '을', '병', '정', '무', '기', '경', '신', '임', '계'];
  var STEMS_H = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸'];
  var STEMS_E = ['목', '목', '화', '화', '토', '토', '금', '금', '수', '수'];
  var BRANCHES = ['자', '축', '인', '묘', '진', '사', '오', '미', '신', '유', '술', '해'];
  var BRANCHES_H = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];
  var BRANCHES_E = ['수', '토', '목', '목', '토', '화', '화', '토', '금', '금', '토', '수'];
  var NAEUM = ['해중금', '노중화', '대림목', '노방토', '검봉금', '산두화', '간하수', '성두토', '백랍금', '양류목',
    '천중수', '옥상토', '벽력화', '송백목', '장류수', '사중금', '산하화', '평지목', '벽상토', '금박금',
    '복등화', '천하수', '대역토', '차천금', '상자목', '대계수', '사중토', '천상화', '석류목', '대해수'];
  function jdnOf(y, m, d) {
    var a = Math.floor((14 - m) / 12), yy = y + 4800 - a, mm = m + 12 * a - 3;
    return d + Math.floor((153 * mm + 2) / 5) + 365 * yy + Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400) - 32045;
  }
  function ganjiOf(ymd) {
    var p = ymd.split('-'), y = +p[0], m = +p[1], d = +p[2];
    var idx = (((jdnOf(y, m, d) + 49) % 60) + 60) % 60;
    var s = idx % 10, b = idx % 12;
    return {
      idx: idx, stem: STEMS[s], stemH: STEMS_H[s], branch: BRANCHES[b], branchH: BRANCHES_H[b],
      stemEl: STEMS_E[s], branchEl: BRANCHES_E[b],
      name: STEMS[s] + BRANCHES[b], hanja: STEMS_H[s] + BRANCHES_H[b],
      naeum: NAEUM[Math.floor(idx / 2)],
      dayLabel: STEMS[s] + BRANCHES[b] + '일(' + STEMS_H[s] + BRANCHES_H[b] + ')'
    };
  }

  /* ── 오리지널 문구 풀 (저작권 0% · 직접 작성) ─────────────────────── */
  var WEALTH_POOL = [
    '손익보다 마음의 잔고부터 채우는 하루',
    '시초가 흥분만 참으면 계좌가 편안해요',
    '물타기 버튼은 잠시 봉인, 원칙만 챙겨요',
    '급등 꼬리보다 아직 안 오른 종목을 살펴봐요',
    '소문난 종목보다 내 통장 사정이 먼저예요',
    '현금 비중 10%가 오늘의 구명조끼',
    '수익권에선 욕심보다 분할 익절이 정답',
    '오늘은 매수보다 관망이 돈 버는 날',
    '카페 라테 한 잔 값과 주식 수수료를 비교해 봐요',
    '뉴스 헤드라인은 이미 가격에 다 있어요',
    '남의 수익 인증은 내 매수 이유가 못 돼요',
    '급하게 산 종목은 급하게 손절하게 돼요',
    '장중에 지갑 여는 횟수를 줄여보세요',
    '종가 딱대 검색은 인내심이 부족하다는 신호',
    '계좌 초록불엔 차분히, 빨간불엔 더 차분히',
    '오늘의 목표는 수익 극대화가 아니라 원칙 지키기',
    '적립식 매수는 지루하지만 결국 이겨요',
    '손절선은 미리 적어두고 건드리지 마세요',
    '장 시작 10분은 커피 한 모금하며 지켜봐요',
    '배당금은 조용히 들어오는 월급 같은 것',
    '고점 기대는 내려놓고 기대 수익률부터 점검',
    '시장이 흔들리면 계획 노트를 꺼내 보세요',
    '남들이 공포일 때 나도 공포면 이미 늦어요',
    '계좌 잔고와 내 하루 기분을 분리해 봐요',
    '소비 충동만 이겨도 오늘 수익률은 오릅니다',
    '편의점 영수증 한 장이 투자 실력을 보여줘요',
    '급등주 추격 전 한숨, 반드시 한숨 먼저',
    '내 매매 평균 단가를 부끄러워하지 마세요',
    '손가락보다 메모장이 빠른 하루',
    '장 마감 후 뉴스는 내일을 위한 선물이에요',
    '잃지 않는 투자가 이기는 투자예요',
    '관전 포인트는 환율과 외국인 수급',
    '매수 버튼 앞에서 3초만 세어보세요',
    '적금 자동이체는 잊고 살아도 이래요',
    '작은 수익도 기록하면 자산이 됩니다',
    '남의 리딩방은 잠시 음소거가 정답',
    '새 종목보다 가진 종목 점검이 먼저예요',
    '월급날 결제 예약은 미리 확인해 주세요',
    '유튜브 펀드 추천은 재미로만 보고 넘겨요',
    '목표가에 닿으면 미련 없이 팔아봐요',
    '계좌 앱 알림 끄고 1시간만 집중해 봐요',
    '투자 공부 10분이 무지성 매매 한 번을 막아요',
    '시장 예측보다 내 리스크 한도부터 확인',
    '하루 수익률에 일희일비하면 체력만 소모돼요',
    '지출 내역은 오늘 밤 5분만 들여다봐요',
    '적립식·배당·현금, 셋만 있어도 든든해요',
    '단타로 번 돈은 단타로 돌아가기 마련이에요',
    '계좌 불 들어오기 전에 할 일이 먼저예요',
    '용돈만 지켜도 오늘은 반은 성공',
    '급락은 기회일 수 있지만 급등은 함정이에요',
    '물린 종목은 회사를 다시 점검할 시점',
    '수수료 아끼는 제일 쉬운 길은 자주 안 사는 것',
    '투자 일지 한 줄이면 실수도 자산이 돼요',
    '금액만 보지 말고 차트도 같이 봐요',
    '남이 공포에 질릴 때 내 통장부터 확인',
    '신용융자 버튼은 오늘만큼은 잠가 두세요',
    '세액공제·연말정산 서류도 훌륭한 수익률이에요',
    '커피 대신 텀블러, 커피값이 주식 한 주가 돼요',
    '매일 100원이라도 모으는 습관이 이깁니다',
    '뉴스가 내 종목을 언급하면 차익부터 고민하세요',
    '따라 산 종목은 한 시간만 쉬어봐요',
    '목표 수익률 5%면 충분히 훌륭합니다',
    '손익계산서보다 마음의 잔고를 먼저 채워요',
    '종목 이름 말고 내 매수 이유를 설명해 보세요',
    '주말에나 보던 재무제표를 오늘 챙겨봐요',
    '시황 핑계 대며 계좌 한 번만 더 보지 않기',
    '행운은 하루 한 번의 매매에서만 오지 않아요',
    '보유 현금도 훌륭한 포지션이에요',
    '주식은 오래 버텨야 하는 운동 같은 거예요',
    '매도 버튼은 분할, 매수 버튼도 분할',
    '카드값 내역에서 구독 서비스부터 털어봐요',
    '플러스 수익률은 쓰되, 욕심은 버리세요',
    '계좌가 빨가도 인생은 계속돼요',
    '남는 건 배당이랑 시간뿐이에요',
    '시장은 내 편이 아니어도 내 원칙은 내 편이에요',
    '조급함의 반대말은 적립이에요',
    '오늘 오른 종목이 내일도 오른다는 법은 없어요',
    '수익 인증보다 매매 일기를 자랑해 봐요',
    '한 종목에 몰빵 금지, 한 번에 몰빵 금지',
    '알림창 따로, 시장 창 따로 살펴봐요',
    '잔고 확인은 하루 세 번이면 충분해요',
    '손절한 돈도 수업료라 생각하면 편해요',
    '리딩은 무료가 제일 비싸요',
    '고수는 매수 타이밍보다 보유 체력을 키워요',
    '인플레이션보다 내 소비 속도가 더 무서워요',
    '수익금 일부를 현금으로 묶어 두세요',
    '시장의 변동성은 내가 통제할 수 없어요',
    '목돈보다 매달 꾸준한 소액이 강력해요',
    '하락장에서는 현금이, 상승장에서는 담력이',
    '지갑 열기 전에 장바구니 24시간 룰',
    '내 투자 계좌는 남과 비교하지 않기',
    '보너스·성과급은 먼저 비상금으로',
    '적금 금리 0.1% 차이에도 발품 팔 가치가 있어요',
    '차트 보는 눈을 하나만 더 키워봐요',
    '배우면 아끼는 게 제일 큰 수익이에요',
    '투자에서 이기는 건 오래 살아남는 사람이에요'
  ];
  var DAILY_POOL = [
    '출근길 신호가 전부 파란불이면 기분 좋은 시작',
    '아침 알람 다섯 번 들은 사람도 성공합니다',
    '점심 메뉴는 고민 말고 제일 먼저 떠오른 걸로',
    '탕비실 커피 원두가 바뀌면 행운도 바뀌어요',
    '지하철에서 자리 하나 얻으면 소소한 로또 당첨',
    '퇴근길에 사둔 간식 하나가 하루를 구해요',
    '카톡 답장 미뤄둔 게 있다면 지금 보내봐요',
    '산책 10분이 기분을 바꿔놓는 날',
    '책상 위 정리만 해도 집중력이 돌아와요',
    '점심 후 졸음과의 싸움에서 이기는 사람이 승자',
    '눈에 띈 예쁜 하늘 사진 한 장 남겨요',
    '커피 주문할 때 사이즈 업그레이드도 좋아요',
    '오래 미룬 전화 한 통이 오늘의 복을 불러요',
    '동료가 건넨 작은 도움에 고마움을 표현해요',
    '평소 안 보던 창밖 풍경이 새로워 보여요',
    '퇴근길 마트 한 바퀴가 오늘의 재미',
    '집에 가서 가장 먼저 좋아하는 노래 틀어보세요',
    '택배 도착 알림이 오늘의 두근거림이에요',
    '유난히 달달한 디저트가 땡기는 날',
    '점심 약속이 있으면 운세가 더 좋아져요',
    '오후 회의는 짧게 끝날 기운이 보여요',
    '챙겨 입은 옷이 칭찬받을 수 있어요',
    '모르는 사람과도 반갑게 인사해 봐요',
    '지갑 속 잊힌 1천원짜리가 발견되는 날',
    '좋아하는 가수의 노래가 우연히 흘러나와요',
    '집 안 가전제품 재점검하기 좋은 날',
    '냉장고 남은 반찬으로 맛있는 요리가 돼요',
    '거울 속 내 모습이 유난히 괜찮아요',
    '엘리베이터가 바로 오는 날은 운세도 상승세',
    '온라인 장바구니에 담아둔 것중 하나는 득템해요',
    '미뤄둔 빨래를 돌리기 딱 좋은 날',
    '가족과의 저녁 식사가 유난히 화목해요',
    '퇴근길 하늘 색이 예쁘면 소원 한 번 빌어요',
    '좋아하는 사람에게 먼저 연락해 보세요',
    '편의점 2+1 행사가 나를 위해 준비됐어요',
    '출근길 옆자리 사람이 먼저 내려 좋은 날',
    '책 한 페이지라도 목표를 채워요',
    '눈이 피로하니 창밖 먼 곳을 자주 봐요',
    '하루에 한 번 크게 웃으면 복이 들어와요',
    '평소보다 걸음이 가벼운 날',
    '주변 사람이 알려주는 정보가 꽤 쓸모 있어요',
    '서랍 속 잡동사니 하나 정리해 봐요',
    '오후 간식으로 떡볶이가 땡기면 먹고 후회하세요',
    '식물 하나에 물 주기 좋은 날',
    '카톡 프로필 사진 바꾸기 좋은 날이에요',
    '퇴근 후 편의점 아이스크림 한 박스 어때요',
    '예약 알림이 도착하는 날이에요',
    '꿈에 보던 사람에게 연락이 올지도 몰라요',
    '손글씨로 메모하면 머리에 잘 들어와요',
    '단골 카페 사장님이 서비스 하나 챙겨줘요',
    '오후 3시, 달콤한 간식시간은 사수해요',
    '새벽 감성보다 아침 햇살이 좋아요',
    '좋아하는 취미에 30분만 투자해 봐요',
    '안 쓰던 물건을 중고로 팔아볼 만해요',
    '옷장에서 잊고 있던 옷이 다시 어울려요',
    '먼저 웃는 사람에게 좋은 일이 와요',
    '점심시간 산책 한 바퀴로 오후를 살려요',
    '오늘 만난 인연이 오래 남을 수 있어요',
    '집 가는 길에 들른 가게에서 예상치 못한 득템',
    '일찍 자는 게 가장 큰 복이에요',
    '주말 계획 하나만 세워두면 기분이 좋아요',
    '좋아하는 드라마 본방 시간이 기다려져요',
    '창밖 날씨가 내 편이 되어주는 날',
    '타고 있던 버스가 유난히 빨리 도착해요',
    '사무실 의자가 유난히 편하게 느껴져요',
    '사소한 실수를 웃음으로 넘길 수 있어요',
    '배달 음식 리뷰를 쓰면 기분이 좋아져요',
    '가족과 통화 한 번 해보면 좋은 날',
    '늦게 일어나도 지각 안 될 기운이에요',
    '냄새에 예민하니 맛있는 거 냄새 맡아요',
    '장갑 하나 챙기면 손이 따뜻해요',
    '미뤄둔 영화 한 편 보기 좋은 날',
    '친구가 보낸 웃긴 영상이 오늘의 활력이 돼요',
    '내가 먼저 칼퇴를 선언해 봐요',
    '따뜻한 국물 한 그릇이 오늘의 힐링',
    '자주 가는 길에서 새로운 가게를 발견해요',
    '작은 행운이 쌓여 큰 기쁨이 되는 날',
    '머리 좀 식히고 쇼핑 앱은 잠시 쉬어요',
    '말 대신 들어주는 사람이 되어줘요',
    '모르는 길로 한 번 돌아가면 재밌는 풍경이 있어요',
    '좋아하는 간식 하나에 진심을 쏟아요',
    '늦은 밤 라면은 조금만 참아요',
    '평소 고맙던 사람에게 칭찬 한마디',
    '온 가족이 함께 앉는 저녁 식탁이 복이에요',
    '유난히 시간이 빨리 가는 날',
    '퇴근 인증 한 장 남기면 좋은 추억',
    '문 앞에 놓인 꽃 한 송이에 미소 지어 봐요',
    '동료와 커피 한 잔 나눠 마셔요',
    '핸드폰 배터리처럼 내 체력도 아껴요',
    '생필품 쟁이기 좋은 날, 할인 알림을 확인해요',
    '새해 목표를 한 줄 적어봐요',
    '평소 궁금했던 거 하나 검색해 보는 날',
    '서두르지 않을수록 잘 풀려요',
    '나에게 상 한 번 주는 날로 정해요',
    '잠들기 전 좋았던 일 세 가지를 세어봐요',
    '작은 칭찬 한마디가 하루를 바꿉니다'
  ];
  var HABIT_POOL = [
    '급등 추격매수 금지 · 시초가 흥분 주의',
    '뇌동매매 주의 · 남의 리딩 따라 사지 않기',
    '카페인 과다 · 점심 후 졸음 운전 주의',
    '충동 결제 주의 · 장바구니 하루 묻어두기',
    '밤샘 시세 확인 줄이기 · 휴대폰 알림 멀리',
    '손절선 임의 수정 금지 · 약속은 지키기',
    '물타기 습관 주의 · 계획 없는 추가매수 금지',
    '뒤늦은 후회 대신 오늘의 메모 남기기',
    '지나친 욕심 주의 · 목표 수익 도달 시 분할',
    '술자리 뒷담화 조심 · 말 아끼기',
    '무리한 신용 매수 금지 · 레버리지 주의',
    '늦잠·지각 주의 · 알람 하나만 줄이기',
    'SNS 수익 인증 비교 주의 · 멘탈 관리',
    '수시로 잔고 확인하는 습관 줄이기',
    '충동 야식 주의 · 속 쓰림 조심',
    '한 종목 몰빵 금지 · 분산 투자 지키기',
    '설득당하는 매수 주의 · 내 기준 먼저 세우기',
    '과도한 뉴스 소비 주의 · 핵심만 보기',
    '화에 못 이기는 매도 금지 · 한 템포 쉬기',
    '주말 계좌 들여다보기 · 쉬는 날은 쉬기',
    '남과 비교하는 마음 주의 · 페이스 조절',
    '급한 길 가다 실수 조심 · 여유 두기',
    '과한 확신 주의 · 틀릴 가능성 먼저 생각',
    '친구·동료 추천 종목 맹신 금지',
    '계좌 불 보며 밤잠 설치지 않기',
    '카드 할부 습관 주의 · 다음 달 내 돈 확인',
    '말 한마디 앞에서 두 번 생각하기',
    '급매·급매수 금지 · 호가창 흔들림 주의',
    '오늘만큼은 시장 예측 댓글 안 보기',
    '짜증 나는 일에 바로 반응하지 않기',
    '연말모임 음주량 조절 · 내일의 나를 위한 절제',
    '충동 지름신 주의 · 좋은 건 내일도 있다',
    '무리한 목표보다 작은 습관 하나 고정',
    '손익 인증 게시글 흉내 내지 않기',
    '달콤한 순간 뒤에 오는 소비 점검',
    '뒤에서 하는 남 얘기 · 돌아오는 말 조심',
    '운전 중 휴대폰 확인 금지 · 안전 제일',
    '장중 화내지 않기 · 시장은 미워도 나는 지켜요',
    '미련한 미수 복구 시도 금지 · 현금 대기',
    '오늘의 실수는 내일의 교훈으로 적어두기'
  ];
  var OVERALL_POOL = [
    '급등 추격매수 금지 · 시초가 흥분 주의',
    '충동 결제 대신 장바구니 하루 묻어두기',
    '손절선은 약속처럼 지키기 · 임의 수정 금지',
    '남의 리딩보다 내 매매 원칙 먼저',
    '짧은 뉴스에 흔들리지 않기',
    '과음·야식 주의 · 오늘은 몸을 아끼는 날',
    '수시로 잔고 확인하는 습관 줄이기',
    '한 종목 몰빵 금지 · 나눠서 담기',
    '화에 못 이기는 매도·매수 금지',
    '뒤늦은 후회 대신 오늘 기록 한 줄',
    '무리한 신용·레버리지 금지',
    '수익 인증 게시글과 내 계좌 비교하지 않기',
    '급매 호가 흔들림에 놀라지 않기',
    '지출 내역 5분 점검 · 구독 서비스 정리',
    '늦잠 주의 · 알람 한 번 더 듣지 않기',
    '시장 예측 댓글은 재미로만 보기',
    '표정 관리 · 짜증은 한 박자 쉬고 말하기',
    '배달앱 한 번 열기 전 3초 고민하기',
    '오늘 안 한 말을 굳이 하지 않기',
    '운전·이동 중 휴대폰 확인 금지',
    '목표 수익 도달하면 욕심내지 않기',
    '충동 지름신 주의 · 내일의 나에게 묻기',
    '잃어도 된다고 생각한 돈만 투자하기',
    '잠들기 전 계좌 앱 대신 책 한 페이지'
  ];
  var BIRTH_POOL_60 = [
    '은퇴 설계 서류 한 장씩 정리하기 좋은 날',
    '연금·국민연금 수령일 다시 확인해 보세요',
    '건강검진 예약을 미루지 말고 잡아봐요',
    '자녀와 통화 한 번, 잔소리는 반으로 줄여요',
    '무리한 신규 투자보다 익숙한 배당주가 편해요',
    '오전 산책이 무릎과 기분을 함께 살려줘요',
    '손주 선물은 작아도 마음이 크면 충분해요',
    '보험 약관 한 번 점검하면 든든합니다',
    '취미 모임 하나 가입하기 좋은 날이에요',
    '비상금은 6개월치가 적당해요',
    '퇴직 후 재취업 정보 한 번 살펴봐요',
    '싱겁게 먹기, 혈압을 챙기는 하루',
    '오래된 예금·적금 만기를 정리할 때예요',
    '자녀에게 재산 이야기 꺼내기 좋은 날',
    '이웃과 인사 한 번이 큰 복이 돼요',
    '눈 건강 위해 스마트폰 보는 시간을 줄여요',
    '고향 친구에게 안부 연락 한 번 해봐요',
    '원금 보전이 최고의 수익이라는 말 기억해요',
    '주말 등산보다 가벼운 동네 걷기 추천',
    '병원 정기 검진 일정 메모해 두세요',
    '연금저축 세액공제 한도를 확인해 봐요',
    '손주와 사진 한 장 남기기 좋은 날',
    '지인이 권하는 고수익 상품은 일단 의심해요',
    '아침 식사를 거르지 않고 챙겨요',
    '배우자와 작은 여행 계획 세우면 좋아요',
    '읽어두고 싶던 책 한 권 펴보는 날',
    '노후 자금은 나눠서 관리가 답이에요',
    '카드보다 현금 지출이 편한 날',
    '장기요양보험 내용도 한 번 알아둬요',
    '화분 손질이 마음을 쉬게 해요',
    '오래된 옷장 정리로 기분 전환해 봐요',
    '자녀가 보내준 사진에 답장 한번 해요',
    '혈압 약 복용 시간을 꼭 지켜요',
    '공과금 자동이체 점검하기 좋은 날',
    '지역 복지관 프로그램 한 번 찾아봐요',
    '식사는 천천히, 꼭꼭 씹어 드세요',
    '중고 거래로 안 쓰는 물건 처분해 봐요',
    '소득 공제 서류 챙기기 좋은 날',
    '가족 일정은 달력에 크게 적어두세요',
    '오후 낮잠은 20분만, 밤잠을 지켜요',
    '위험한 곳에 흔적 남기는 투자 금지예요',
    '따뜻한 차 한 잔이 보약이 되는 날',
    '오래 만난 친구와 점심 약속 추천해요',
    '연말 기부금 영수증도 챙겨두면 좋아요',
    '무리한 운전 삼가고 여유 있게 이동해요',
    '용돈기입장 다시 시작해 보는 날',
    '보약보다 규칙적인 수면이 최고예요',
    '마음 편한 것이 최고의 재테크예요'
  ];
  var BIRTH_POOL_70 = [
    '자녀 학자금 지출표를 한 번 점검해 보세요',
    '노후 자금 입출금 계좌를 분리하기 좋은 날',
    '직장 후배에게 따뜻한 한마디 건네요',
    '집 대출 금리 다시 비교해 보는 날',
    '부모님 안부 전화 한 통, 잊지 마세요',
    '건강검진 항목을 하나 더 추가해 봐요',
    '퇴직 준비 공부 시작하기 딱 좋은 날',
    '점심값 아끼지 말고 제대로 먹어요',
    '주식은 배당과 성장을 반반 담아 봐요',
    '자녀와 진로 이야기 조심스러운 날',
    '오후 커피는 2시 전까지만 마셔요',
    '비상금 통장 하나 더 만들어 두세요',
    '가족 저녁 식사 자리에서 웃음이 늘어요',
    '목 디스크 예방 스트레칭이 좋아요',
    '연말정산 공제 항목 챙겨보는 날',
    '직장 동료와의 점심 약속이 득이 돼요',
    '내 차 정비 시점을 점검해 봐요',
    '개인연금 납입일을 확인해 보세요',
    '자녀 결혼·학비 그릇은 나눠 담아요',
    '퇴근 후 30분 걷기가 체력 보약이에요',
    '남의 투자 성과에 마음 흔들리지 않기',
    '부모님 병원 일정을 미리 챙겨요',
    '집안 대출 상환 계획을 다시 짜봐요',
    '정기 구독 서비스 두 개만 덜어내요',
    '회사에서 후배 칭찬 한 번은 해주세요',
    '렌탈·할부 조건을 다시 읽어 봐요',
    '혈압 체크하기 좋은 날이에요',
    '가족 여행 계획에 작은 예약 하나 넣어요',
    '지인 모임에서의 말은 반만 해요',
    '재취업·부업 정보 체크해 봐도 좋아요',
    '배달 음식 대신 집밥으로 가는 날',
    '오래 미룬 서류 하나 처리하기 좋은 날',
    '단타 줄이고 장기 계좌를 키워봐요',
    '허리 보호를 위해 무거운 짐은 나눠 들어요',
    '배우자에게 고맙다는 말 한 번 건네요',
    '카드값 내역 꼼꼼히 살펴보는 날',
    '자녀와의 대화는 들어주기부터 해요',
    '10분 명상으로 마음 충전해 봐요',
    '노후까지 남은 시간표를 한번 그려봐요',
    '연말 모임 일정은 하나만 덜 잡아도 돼요',
    '금리·환율 뉴스 한 번만 보는 날',
    '당신의 경력은 큰 자산이에요',
    '소화 잘 되는 메뉴를 골라요',
    '부모님과 추억 이야기 꺼내기 좋은 날',
    '고정비부터 줄여야 진짜 저축이 돼요',
    '물 2L 마시기 목표 세워보는 날',
    '손글씨로 가계부를 써보는 날',
    '마음의 여유가 돈보다 먼저예요'
  ];
  var BIRTH_POOL_80 = [
    '월급날 자동이체 순서를 다시 점검해요',
    '아이 학원·준비물 챙기기 바쁜 하루',
    '전세·대출 만기일을 달력에 표시해요',
    '점심시간은 온전히 휴식으로 갑니다',
    '커리어 고민 상담 한 번 받아보기 좋은 날',
    '중고 거래로 안 쓰는 물건 정리 좋아요',
    '아이와 놀이터 30분이 최고의 휴식',
    '적립식 ETF 자동매수 점검해 보세요',
    '배우자와 가계부 미팅 잡아보세요',
    '경력 이력서 한 번 업데이트해 둬요',
    '주식 계좌와 생활비 통장은 분리해요',
    '스마트폰 구독 서비스 정리해 봐요',
    '부모님 병원 동행 한 번 챙겨봐요',
    '오후 3시 당 충전은 견과류로 해요',
    '지속 가능한 운동 하나 정하기 좋은 날',
    '보육비·학원비 할인 카드 확인해 보세요',
    '육아에 지친 배우자에게 칭찬 한마디',
    '재테크 게시판 대신 내 계획 노트 펴봐요',
    '직장에서의 작은 성과는 메모해 두세요',
    '아이와 책 한 권 읽어보는 날',
    '대출 금리 조정 조건 한 번 물어봐요',
    '퇴근길에 내일 도시락 메뉴 정해요',
    '커피 대신 차로 카페인 줄이기',
    '경조사 일정 확인하고 마음 준비해요',
    '내 몸의 피로 신호를 무시하지 마세요',
    '부업 아이디어 하나 노트에 적어봐요',
    '아이 옷장 정리하기 좋은 날',
    '보험료 비싼 것부터 재점검해 봐요',
    '주말 가족 외식 대신 집밥에 도전해요',
    '목표 저축 만원이라도 더 넣어보세요',
    '회사 메신저보다 직접 대화가 잘 통해요',
    '어깨·허리 스트레칭은 필수예요',
    '연말정산 의료비·교육비 영수증 챙겨요',
    '아이가 먼저 웃으면 오늘이 좋은 날',
    '주식은 분할로, 육아는 함께로',
    '일찍 귀가해서 가족과 시간을 보내요',
    '내 신용점수 확인하기 좋은 날이에요',
    '오랜 친구에게 안부 카톡 한 번 보내요',
    '탕비실 간식 대신 과일을 챙겨요',
    '중도상환 수수료 확인해 보는 날',
    '작은 지출 하나가 연말을 바꿔요',
    '30분만 내 취미에 집중해 봐요',
    '회식은 한 잔만, 내일을 위해 절제해요',
    '아이와 손잡고 산책하는 날로 정해요',
    '내 경력의 다음 3년을 그려보세요',
    '배달 앱 쿠폰부터 확인해 봐요',
    '작은 절약 습관 하나를 정해봐요',
    '가족 모두 건강하면 그게 수익이에요'
  ];
  var BIRTH_POOL_90 = [
    '첫 월급날처럼 앱 구독료부터 점검해요',
    '점심 맛집 하나 새로 도전하는 날',
    '취업·이직 공고 훑어보기 좋은 날',
    '적립식 투자 만원이라도 시작해요',
    '전세 계약 조건 다시 읽어보는 날',
    '연애든 커리어든 한 발 먼저 다가가요',
    '친구와의 약속 시간은 5분 먼저 도착',
    '점심값 아끼고 저녁에 제대로 먹어요',
    '비상금 한 달 치부터 챙겨봐요',
    '카톡 답장 미룬 친구에게 연락하는 날',
    '커리어 강의 하나 수강해 보기 좋은 날',
    '부모님께 용돈 하나 쏘아 보는 날',
    '주식 공부 한 챕터만 읽어보세요',
    '이직 이력서 파일을 미리 정리해 둬요',
    '나에게 선물 한 번 사도 좋은 날',
    '친구의 투자 종목 따라 사지는 않기',
    '배달 대신 집밥으로 지출을 줄여요',
    '퇴근 후 운동 한 시간, 체력은 자산이에요',
    '새로운 사람과의 만남이 좋은 인연이 돼요',
    '청약 통장 잔고 확인해 보는 날',
    '궁금했던 자격증 정보 검색해 보세요',
    '부모님과 통화 10분 이상 해보는 날',
    '월세 대신 관리비 항목 점검해 봐요',
    '취미 동호회 한 번 방문해 보기 좋은 날',
    '점심 약속에서 좋은 정보를 얻어요',
    '카드값 결제일 전에 지출 내역 확인해요',
    '나만의 루틴 한 가지 정해보는 날',
    '약속 없이 혼자 영화 보기 좋은 날',
    '내 연봉 시세표 한번 확인해 보세요',
    '쓰레기 버리기부터 방 정리까지',
    '첫 차 구입 계획 세워보기 좋은 날',
    '친구와의 약속에서 웃음이 터져요',
    '내 소비 패턴을 돌아보는 날',
    '일기 한 줄 적으면 마음이 정리돼요',
    '도서관에서 반나절 보내기 좋은 날',
    '좋아하는 사람에게 문자 한 통 보내봐요',
    '주식 계좌는 소액부터 천천히 키워요',
    '나를 위한 시간 30분 확보하는 날',
    '경력의 큰 그림을 노트에 그려봐요',
    '편의점 도시락 대신 집밥 챙기는 날',
    '모르던 분야 강의 하나 들어보는 날',
    '일찍 자고 아침형으로 전환해 봐요',
    '부모님 건강 챙겨드리는 마음 좋은 날',
    '나의 강점 세 가지 적어보는 날',
    '친구와의 데이트 계획이 잘 풀려요',
    '주말 여행 예약을 미리 잡아보세요',
    '커피 대신 물 마시기 챌린지 하는 날',
    '작은 목표 하나 달성하면 스스로 칭찬해요'
  ];
  var BIRTH_POOL_00 = [
    '첫 월급 통장 만들기 좋은 날이에요',
    '공강·퇴근 후 도서관 가볼까요',
    '아르바이트 급여일을 확인해 봐요',
    '친구와의 약속에서 좋은 소식이 와요',
    '부모님께 먼저 전화해 보세요',
    '취업 준비 계획표를 다시 그려봐요',
    '교통카드 충전 잊지 말고 챙겨요',
    '점심 메뉴로 새로운 메뉴에 도전해요',
    '첫 투자 공부는 유튜브보다 책 한 권',
    '과제·업무 하나 먼저 끝내는 날',
    '용돈 관리 앱 추천 받아 설치해 봐요',
    '친구에게 돈은 빌려주지 않기로 해요',
    '인턴·현장 경험 하나 알아보는 날',
    '스터디 카페에서 집중력 올리는 날',
    '알바 동료와의 사이가 좋아져요',
    '원서·자소서 한 문단 써보는 날',
    '월급 10%는 자동이체로 저축 시작',
    '일찍 일어나 아침을 먹어요',
    '자격증·어학 시험 접수 확인해 보세요',
    '놀러 가지 말고 숙제 하나만 하는 날',
    '좋아하는 선배에게 조언 한 번 구해요',
    '스마트폰 배터리처럼 체력 충전하는 날',
    '첫 차·첫 자취 예산표 짜보기 좋은 날',
    '카페 음료 대신 집에서 커피 마셔요',
    '친구에게 고맙다는 말 먼저 건네요',
    '계획표대로 하루를 살아보는 날',
    '첫 적금 상품 비교해 보기 좋은 날',
    '부모님께 효도 문자 한 통 보내요',
    '취업 정보 스크랩 하나 추가해요',
    '나의 목표를 세 줄로 적어보는 날',
    '시험기간엔 50분 공부 10분 휴식',
    '빨래하고 방 청소로 기분 올리는 날',
    'SNS에 보내는 시간을 줄여봐요',
    '좋아하는 노래로 하루를 시작해요',
    '약속엔 조금 일찍 도착하는 날',
    '나를 칭찬할 일 하나 만드는 날',
    '아르바이트 한 곳 새로 알아봐요',
    '야식 참고 일찍 자보는 날',
    '첫차 시간 확인하고 여유 있게 출발',
    '나의 강점으로 자기소개 써보는 날',
    '선배가 준 조언을 노트에 적어둬요',
    '지출 내역을 앱에 기록해 보는 날',
    '친구와의 약속에서 인연이 싹트는 날',
    '목표 자격증 공부를 시작해 봐요',
    '주말에 할 일 목록 먼저 적어놓기',
    '부모님의 조언을 귀담아 들어요',
    '첫 급여로 선물 하나 마련해 봐요',
    '오늘 하루의 나를 다정하게 칭찬해요'
  ];
  var BIRTH_POOLS = [BIRTH_POOL_60, BIRTH_POOL_70, BIRTH_POOL_80, BIRTH_POOL_90, BIRTH_POOL_00];
  var COLORS = [
    { n: '골드', h: '#EAC468' },
    { n: '미드나잇 네이비', h: '#1B2A4E' },
    { n: '로열 블루', h: '#3B6FE0' },
    { n: '스카이 블루', h: '#6EC6FF' },
    { n: '민트 그린', h: '#57D6A8' },
    { n: '포레스트 그린', h: '#2F7D4F' },
    { n: '올리브 그린', h: '#7A8B3A' },
    { n: '라임', h: '#A4D93C' },
    { n: '레몬 옐로', h: '#FFE066' },
    { n: '오렌지', h: '#FF9A3D' },
    { n: '코랄', h: '#FF7A6B' },
    { n: '토마토 레드', h: '#E5484D' },
    { n: '와인 레드', h: '#8E2239' },
    { n: '벚꽃 핑크', h: '#FFA6C9' },
    { n: '로즈', h: '#E86A92' },
    { n: '라벤더', h: '#B79CFF' },
    { n: '퍼플', h: '#7B4FD1' },
    { n: '인디고', h: '#3F51B5' },
    { n: '아이보리', h: '#FFF3D6' },
    { n: '크림 화이트', h: '#F5EFE1' },
    { n: '밀크티 베이지', h: '#D8B892' },
    { n: '초콜렛 브라운', h: '#6B4328' },
    { n: '실버 그레이', h: '#C7CEDB' },
    { n: '차콜 블랙', h: '#2E3440' }
  ];
  var TIMES = [
    '오전 7시~9시 (출근길)',
    '오전 9시~10시반 (장 시작)',
    '오전 10시~11시반',
    '오전 11시~12시',
    '점심 12시~1시',
    '오후 1시~2시',
    '오후 2시~3시',
    '장 마감 전 3시~3시반',
    '오후 3시반~5시',
    '퇴근길 5시~7시',
    '저녁 7시~8시',
    '저녁 8시~9시',
    '밤 9시~10시',
    '밤 10시~11시',
    '자정 전 11시~12시',
    '오전 6시~7시 (아침형)',
    '오전 8시~9시반',
    '오전 10시반~12시',
    '오후 1시~3시',
    '오후 4시~6시',
    '저녁 6시~7시반',
    '밤 9시반~11시',
    '새벽 5시~7시',
    '점심 후 12시반~1시반'
  ];

  /* ── 결정론적 일일 운세 빌더 ──────────────────────────────────────── */
  function starText(star) { return '★ ' + star.toFixed(1); }

  function buildDaily(dateStr) {
    var ymd = normYmd(dateStr) || kstYmd();
    var p = ymd.split('-'), y = +p[0], mo = +p[1], da = +p[2];
    var wdIdx = new Date(Date.UTC(y, mo - 1, da)).getUTCDay();
    var wd = ['일', '월', '화', '수', '목', '금', '토'][wdIdx];
    var gj = ganjiOf(ymd);

    var rankPerm = shuffle(range(12, 0), seedRng('mlf|rank|' + ymd));
    var rankOf = [];
    for (var a = 0; a < 12; a++) rankOf[rankPerm[a]] = a + 1;

    var wealth = shuffle(WEALTH_POOL, seedRng('mlf|wealth|' + ymd));
    var daily = shuffle(DAILY_POOL, seedRng('mlf|daily|' + ymd));
    var habit = shuffle(HABIT_POOL, seedRng('mlf|habit|' + ymd));
    var colors = shuffle(COLORS, seedRng('mlf|color|' + ymd));
    var times = shuffle(TIMES, seedRng('mlf|time|' + ymd));
    var nums = shuffle(range(45, 1), seedRng('mlf|num|' + ymd));
    var births = [];
    for (var s = 0; s < 5; s++) births.push(shuffle(BIRTH_POOLS[s], seedRng('mlf|birth|' + ymd + '|' + s)));

    var list = [], sum = 0;
    for (var i = 0; i < 12; i++) {
      var rank = rankOf[i];
      var bit = Math.floor(seedRng('mlf|score|' + ymd + '|' + i)() * 2);
      var score = 98 - (rank - 1) * 3 - bit;
      var star = Math.round(score / 20 * 10) / 10;
      sum += score;
      var pair = [nums[i * 2], nums[i * 2 + 1]].sort(function (x, y2) { return x - y2; });
      var z = ZODIACS[i];
      var bl = [];
      for (var s2 = 0; s2 < 5; s2++) bl.push({ year: z.years[s2], label: z.years[s2] + '년생', text: births[s2][i] });
      list.push({
        idx: i, id: z.id, name: z.name, label: z.label, short: z.short, emoji: z.emoji,
        years: z.years.slice(), rank: rank, score: score, star: star, stars: starText(star),
        wealth: wealth[i], daily: daily[i], habit: habit[i],
        color: colors[i], time: times[i], numbers: pair, births: bl
      });
    }
    var sorted = list.slice().sort(function (x, y3) { return x.rank - y3.rank; });
    var avg = Math.round(sum / 12);
    var avgStar = Math.round(avg / 20 * 10) / 10;
    var caution = pick(OVERALL_POOL, seedRng('mlf|caution|' + ymd));
    return {
      date: ymd, year: y, month: mo, day: da, weekday: wd,
      dateKo: y + '년 ' + mo + '월 ' + da + '일 (' + wd + ')',
      dateShort: mo + '월 ' + da + '일 (' + wd + ')',
      ganji: gj,
      zodiacs: list,
      ranking: sorted.map(function (z) { return z.id; }),
      topId: sorted[0].id,
      overall: { avg: avg, star: avgStar, stars: starText(avgStar) },
      caution: caution
    };
  }

  function getDaily(dateStr) {
    var d = buildDaily(dateStr);
    return JSON.parse(JSON.stringify(d));
  }

  /* ── 저장소 (내 띠) ──────────────────────────────────────────────── */
  function loadStore() {
    try {
      var o = JSON.parse(localStorage.getItem(STORE_KEY) || '{}');
      if (!o || typeof o !== 'object') o = {};
      var mz = o.myZodiac;
      if (!findZodiac(mz)) mz = null;
      return { v: 1, myZodiac: mz };
    } catch (_) { return { v: 1, myZodiac: null }; }
  }
  function saveStore(st) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify({ v: 1, myZodiac: st.myZodiac || null })); } catch (_) {}
  }

  /* ── 스타일 ───────────────────────────────────────────────────────── */
  var CSS = [
    '.mlf-backdrop{position:fixed;inset:0;z-index:260;background:rgba(4,8,18,.74);-webkit-backdrop-filter:blur(5px);backdrop-filter:blur(5px);opacity:0;transition:opacity .24s ease;}',
    '.mlf-backdrop.on{opacity:1;}',
    '.mlf-wrap{position:fixed;inset:0;z-index:262;display:flex;align-items:flex-end;justify-content:center;pointer-events:none;}',
    '.mlf-wrap[hidden],.mlf-backdrop[hidden],.mlf [hidden]{display:none!important;}',
    'html.mlf-open,html.mlf-open body{overflow:hidden!important;}',
    '.mlf,.mlf *{box-sizing:border-box;}',
    '.mlf{pointer-events:auto;position:relative;display:flex;flex-direction:column;width:100%;max-width:960px;height:94dvh;max-height:940px;color:#F4F7FC;background:radial-gradient(120% 55% at 50% 0%,rgba(234,196,104,.13) 0%,rgba(13,21,40,0) 60%),linear-gradient(180deg,#101B36 0%,#0D1528 46%,#080E1C 100%);border:1px solid rgba(234,196,104,.30);border-bottom:0;border-radius:24px 24px 0 0;box-shadow:0 -24px 70px rgba(0,0,0,.66),inset 0 1px 0 rgba(255,255,255,.06);overflow:hidden;transform:translateY(104%);transition:transform .32s cubic-bezier(.2,.9,.25,1);font-family:"IBM Plex Sans KR","ML Plex Local","Pretendard","Noto Sans CJK KR","Apple SD Gothic Neo","Noto Sans KR",sans-serif;font-size:14px;line-height:1.45;letter-spacing:-.2px;text-align:left;color-scheme:dark;}',
    '.mlf.on{transform:translateY(0);}',
    '@media (min-width:760px){',
    '  .mlf-wrap{align-items:center;padding:22px;}',
    '  .mlf{width:min(940px,100%);height:auto;max-height:min(92dvh,900px);border:1px solid rgba(234,196,104,.30);border-radius:26px;box-shadow:0 36px 90px rgba(0,0,0,.68),inset 0 1px 0 rgba(255,255,255,.06);transform:scale(.96);opacity:0;transition:transform .24s cubic-bezier(.2,.9,.25,1),opacity .2s ease;}',
    '  .mlf.on{transform:none;opacity:1;}',
    '  .mlf-title{font-size:22px;}',
    '  .mlf-body{padding:16px 20px 20px;}',
    '  .mlf-hd{padding:18px 20px 12px;}',
    '}',
    /* header */
    '.mlf-hd{flex:0 0 auto;padding:14px 14px 10px;border-bottom:1px solid rgba(234,196,104,.16);background:linear-gradient(180deg,rgba(17,28,54,.92),rgba(13,21,40,.55));}',
    '.mlf-hd1{display:flex;align-items:flex-start;justify-content:space-between;gap:10px;}',
    '.mlf-hd1>div{min-width:0;}',
    '.mlf-kicker{font-size:10px;font-weight:700;letter-spacing:1.7px;color:#EAC468;line-height:1.2;margin-bottom:3px;text-transform:uppercase;}',
    '.mlf-title{margin:0;font-size:19px;font-weight:700;letter-spacing:-.5px;line-height:1.25;color:#FFFFFF;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlf-x{flex:0 0 auto;width:34px;height:34px;border-radius:11px;border:1px solid rgba(234,196,104,.28);background:rgba(255,255,255,.05);color:#E9EEF8;font-size:15px;font-weight:700;cursor:pointer;display:grid;place-items:center;line-height:1;font-family:inherit;}',
    '.mlf-date{margin-top:5px;font-size:12.5px;font-weight:600;color:#EAC468;letter-spacing:-.1px;display:flex;flex-wrap:wrap;align-items:center;gap:2px 6px;}',
    '.mlf-date i{font-style:normal;color:#7D8FAD;font-weight:500;}',
    '.mlf-actions{display:flex;gap:8px;margin-top:10px;}',
    '.mlf-btn{flex:1 1 0;height:38px;border-radius:11px;border:1px solid rgba(234,196,104,.38);background:rgba(234,196,104,.08);color:#F6E3B4;font-family:inherit;font-size:13px;font-weight:700;letter-spacing:-.2px;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:5px;white-space:nowrap;}',
    '.mlf-btn.gold{background:linear-gradient(180deg,#F3D489 0%,#EAC468 55%,#D9AE4C 100%);color:#1B1504;border-color:rgba(255,236,180,.85);box-shadow:0 6px 18px rgba(234,196,104,.22);}',
    '.mlf-btn:active{transform:scale(.985);}',
    '.mlf-mine-row{display:flex;align-items:center;gap:8px;margin-top:10px;}',
    '.mlf-mine-lbl{flex:0 0 auto;font-size:11px;font-weight:700;color:#EAC468;letter-spacing:.2px;white-space:nowrap;}',
    '.mlf-chips{display:flex;gap:6px;overflow-x:auto;padding:2px 2px 3px;scrollbar-width:none;-webkit-overflow-scrolling:touch;min-width:0;flex:1 1 auto;}',
    '.mlf-chips::-webkit-scrollbar{display:none;}',
    '.mlf-chip{flex:0 0 auto;height:30px;padding:0 10px;border-radius:999px;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.045);color:#C9D4E8;font-family:inherit;font-size:12px;font-weight:600;letter-spacing:-.2px;cursor:pointer;display:inline-flex;align-items:center;gap:4px;white-space:nowrap;}',
    '.mlf-chip.on{border-color:#EAC468;background:rgba(234,196,104,.18);color:#FFE9B8;font-weight:700;box-shadow:0 0 0 1px rgba(234,196,104,.35) inset;}',
    /* body */
    '.mlf-body{flex:1 1 auto;min-height:0;overflow-y:auto;overflow-x:hidden;padding:12px 14px 18px;-webkit-overflow-scrolling:touch;overscroll-behavior:contain;}',
    '.mlf-body::-webkit-scrollbar{width:6px;}',
    '.mlf-body::-webkit-scrollbar-thumb{background:rgba(234,196,104,.25);border-radius:6px;}',
    '.mlf-sum{display:flex;align-items:flex-start;gap:10px;padding:10px 12px;border-radius:14px;border:1px solid rgba(234,196,104,.22);background:linear-gradient(135deg,rgba(234,196,104,.12),rgba(234,196,104,.03));margin-bottom:12px;}',
    '.mlf-sum-ico{flex:0 0 auto;width:34px;height:34px;border-radius:11px;background:rgba(234,196,104,.16);display:grid;place-items:center;font-size:18px;line-height:1;}',
    '.mlf-sum-tx{flex:1 1 auto;min-width:0;}',
    '.mlf-sum-tx b{display:block;font-size:12.5px;font-weight:700;color:#FFE9B8;letter-spacing:-.2px;line-height:1.35;}',
    '.mlf-sum-tx small{display:block;margin-top:2px;font-size:11.5px;font-weight:500;color:#A9B7CD;line-height:1.4;letter-spacing:-.2px;word-break:keep-all;}',
    /* grid cards */
    '.mlf-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px 10px;padding-top:8px;}',
    '@media (min-width:600px){.mlf-grid{grid-template-columns:repeat(3,minmax(0,1fr));gap:14px 12px;}}',
    '@media (min-width:900px){.mlf-grid{grid-template-columns:repeat(4,minmax(0,1fr));}}',
    '.mlf-card{position:relative;display:flex;flex-direction:column;align-items:stretch;padding:11px 11px 10px;border-radius:15px;border:1px solid rgba(234,196,104,.16);background:linear-gradient(165deg,rgba(255,255,255,.065) 0%,rgba(255,255,255,.022) 100%);color:#EEF3FB;font-family:inherit;text-align:left;cursor:pointer;min-width:0;transition:transform .12s ease,border-color .15s ease,box-shadow .15s ease;margin:0;appearance:none;-webkit-appearance:none;}',
    '.mlf-card:active{transform:scale(.985);}',
    '.mlf-card.top{border-color:rgba(234,196,104,.72);background:linear-gradient(165deg,rgba(234,196,104,.22) 0%,rgba(234,196,104,.06) 55%,rgba(255,255,255,.02) 100%);box-shadow:0 8px 22px rgba(234,196,104,.10);}',
    '.mlf-card.mine{box-shadow:0 0 0 2px #EAC468,0 10px 24px rgba(234,196,104,.16);}',
    '.mlf-rank{position:absolute;top:-9px;left:10px;height:19px;padding:0 8px;border-radius:999px;background:linear-gradient(180deg,#F6D992,#EAC468);color:#1A1405;font-size:10.5px;font-weight:800;letter-spacing:.2px;display:inline-flex;align-items:center;gap:3px;box-shadow:0 3px 8px rgba(0,0,0,.35);line-height:1;white-space:nowrap;}',
    '.mlf-card-top{display:flex;align-items:center;gap:5px;min-width:0;width:100%;}',
    '.mlf-emo{font-size:19px;line-height:1;flex:0 0 auto;}',
    '.mlf-name{font-size:14.5px;font-weight:700;letter-spacing:-.4px;color:#FFFFFF;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;}',
    '.mlf-score{margin-left:auto;flex:0 0 auto;font-size:17px;font-weight:700;color:#EAC468;letter-spacing:-.3px;line-height:1;}',
    '.mlf-score small{font-size:10.5px;font-weight:600;margin-left:1px;color:#CDB174;}',
    '.mlf-sub{display:flex;align-items:center;gap:6px;margin-top:4px;min-height:15px;}',
    '.mlf-stars{font-size:11px;font-weight:600;color:#D8B76E;letter-spacing:.1px;line-height:1.2;}',
    '.mlf-mine-tag{font-size:9.5px;font-weight:700;color:#1A1405;background:#EAC468;border-radius:5px;padding:1px 5px;line-height:1.4;white-space:nowrap;}',
    '.mlf-wealth{margin:6px 0 0;font-size:12px;font-weight:500;line-height:1.42;color:#C9D5E8;letter-spacing:-.25px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:34px;word-break:keep-all;width:100%;}',
    '.mlf-lucky{margin-top:auto;padding-top:6px;font-size:10.5px;font-weight:700;color:#EAC468;letter-spacing:.1px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;width:100%;}',
    /* toast */
    '.mlf-toast{position:absolute;left:50%;bottom:52px;z-index:40;transform:translateX(-50%) translateY(12px);max-width:calc(100% - 36px);padding:10px 16px;border-radius:16px;background:rgba(20,30,54,.97);border:1px solid rgba(234,196,104,.5);color:#FFE9B8;font-size:12.5px;font-weight:700;letter-spacing:-.2px;text-align:center;box-shadow:0 12px 30px rgba(0,0,0,.5);opacity:0;pointer-events:none;transition:opacity .2s ease,transform .2s ease;line-height:1.4;}',
    '.mlf-toast.on{opacity:1;transform:translateX(-50%) translateY(0);}',
    /* safety footer */
    '.mlf-safety{flex:0 0 auto;padding:8px 14px calc(8px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(234,196,104,.14);background:rgba(8,13,26,.82);text-align:center;font-size:10.5px;font-weight:500;color:#8E9DB5;letter-spacing:-.2px;line-height:1.4;}',
    /* detail sheet */
    '.mlf-sheet-back{position:absolute;inset:0;z-index:5;background:rgba(3,6,14,.66);opacity:0;transition:opacity .2s ease;}',
    '.mlf-sheet-back.on{opacity:1;}',
    '.mlf-sheet{position:absolute;left:0;right:0;bottom:0;z-index:6;margin:0 auto;width:100%;max-width:600px;max-height:89%;display:flex;flex-direction:column;background:radial-gradient(120% 50% at 50% 0%,rgba(234,196,104,.14) 0%,rgba(13,21,40,0) 55%),linear-gradient(180deg,#13223F 0%,#0D162C 55%,#0A1122 100%);border:1px solid rgba(234,196,104,.36);border-bottom:0;border-radius:22px 22px 0 0;box-shadow:0 -20px 60px rgba(0,0,0,.6);transform:translateY(104%);transition:transform .3s cubic-bezier(.2,.9,.25,1);overflow:hidden;}',
    '.mlf-sheet.on{transform:none;}',
    '@media (min-width:760px){',
    '  .mlf-sheet{top:50%;bottom:auto;max-height:88%;border-radius:22px;border-bottom:1px solid rgba(234,196,104,.36);transform:translateY(-46%) scale(.97);opacity:0;transition:transform .22s ease,opacity .2s ease;}',
    '  .mlf-sheet.on{transform:translateY(-50%);opacity:1;}',
    '}',
    '.mlf-sh-hd{flex:0 0 auto;display:flex;align-items:center;gap:10px;padding:14px 14px 12px;border-bottom:1px solid rgba(234,196,104,.16);}',
    '.mlf-sh-emo{font-size:34px;line-height:1;flex:0 0 auto;}',
    '.mlf-sh-id{flex:1 1 auto;min-width:0;}',
    '.mlf-sh-id b{display:flex;align-items:center;gap:6px;font-size:20px;font-weight:700;letter-spacing:-.4px;color:#fff;line-height:1.2;}',
    '.mlf-sh-id .mlf-rank{position:static;top:auto;left:auto;}',
    '.mlf-sh-id small{display:block;margin-top:2px;font-size:11.5px;font-weight:600;color:#EAC468;}',
    '.mlf-sh-score{flex:0 0 auto;text-align:right;line-height:1.15;}',
    '.mlf-sh-score b{display:block;font-size:20px;font-weight:700;color:#EAC468;}',
    '.mlf-sh-score span{font-size:11px;color:#C7B07A;font-weight:600;}',
    '.mlf-sh-x{flex:0 0 auto;width:32px;height:32px;border-radius:10px;border:1px solid rgba(234,196,104,.28);background:rgba(255,255,255,.05);color:#E9EEF8;font-size:14px;font-family:inherit;cursor:pointer;display:grid;place-items:center;line-height:1;}',
    '.mlf-sh-body{flex:1 1 auto;min-height:0;overflow-y:auto;padding:12px 14px calc(16px + env(safe-area-inset-bottom,0px));-webkit-overflow-scrolling:touch;}',
    '.mlf-sh-body::-webkit-scrollbar{width:6px;}',
    '.mlf-sh-body::-webkit-scrollbar-thumb{background:rgba(234,196,104,.25);border-radius:6px;}',
    '.mlf-sec{margin-bottom:14px;}',
    '.mlf-sec h3{margin:0 0 6px;font-size:12px;font-weight:700;color:#EAC468;letter-spacing:.1px;display:flex;align-items:center;gap:5px;}',
    '.mlf-lead{margin:0;padding:12px 13px;border-radius:13px;border:1px solid rgba(234,196,104,.26);background:linear-gradient(135deg,rgba(234,196,104,.13),rgba(234,196,104,.03));font-size:14.5px;font-weight:600;line-height:1.5;color:#FFF3D9;letter-spacing:-.3px;word-break:keep-all;}',
    '.mlf-txt{margin:0;font-size:13.5px;font-weight:500;line-height:1.55;color:#D4DEEE;letter-spacing:-.25px;word-break:keep-all;}',
    '.mlf-births{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;}',
    '.mlf-births li{display:flex;align-items:flex-start;gap:8px;padding:9px 10px;border-radius:11px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.06);}',
    '.mlf-births .yr{flex:0 0 auto;min-width:64px;height:22px;padding:0 7px;border-radius:7px;background:rgba(234,196,104,.14);color:#F0D28C;font-size:11px;font-weight:700;display:inline-flex;align-items:center;justify-content:center;letter-spacing:-.2px;line-height:1;}',
    '.mlf-births .tx{flex:1 1 auto;font-size:12.5px;font-weight:500;line-height:1.5;color:#D4DEEE;letter-spacing:-.25px;word-break:keep-all;}',
    '.mlf-luck-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;}',
    '.mlf-luck{padding:10px 11px;border-radius:12px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);min-width:0;}',
    '.mlf-luck.full{grid-column:1 / -1;}',
    '.mlf-luck small{display:block;font-size:10.5px;font-weight:600;color:#93A3BC;letter-spacing:.1px;margin-bottom:4px;}',
    '.mlf-luck b{display:flex;align-items:center;gap:6px;font-size:13.5px;font-weight:700;color:#F6F9FF;letter-spacing:-.2px;line-height:1.3;}',
    '.mlf-swatch{flex:0 0 auto;width:16px;height:16px;border-radius:5px;border:1px solid rgba(255,255,255,.45);box-shadow:0 0 0 2px rgba(0,0,0,.18);display:inline-block;}',
    '.mlf-num{display:inline-flex;align-items:center;justify-content:center;width:34px;height:34px;border-radius:50%;background:radial-gradient(circle at 32% 28%,#FBE6AE 0%,#EAC468 55%,#C8983A 100%);color:#1A1405;font-size:15px;font-weight:800;box-shadow:0 3px 8px rgba(0,0,0,.35);letter-spacing:0;}',
    '.mlf-warn{margin:0 0 14px;padding:11px 12px;border-radius:13px;border:1px solid rgba(255,138,120,.34);background:rgba(255,110,90,.10);}',
    '.mlf-warn b{display:flex;align-items:center;gap:5px;font-size:12px;font-weight:700;color:#FFB4A4;margin-bottom:4px;}',
    '.mlf-warn p{margin:0;font-size:13px;font-weight:600;color:#FFE0D8;line-height:1.45;letter-spacing:-.25px;word-break:keep-all;}',
    '.mlf-lotto-btn{width:100%;height:46px;border:0;border-radius:14px;background:linear-gradient(180deg,#F6D992 0%,#EAC468 55%,#D6A945 100%);color:#1A1405;font-family:inherit;font-size:15px;font-weight:800;letter-spacing:-.2px;cursor:pointer;box-shadow:0 10px 24px rgba(234,196,104,.24),inset 0 1px 0 rgba(255,255,255,.5);}',
    '.mlf-lotto-btn:active{transform:scale(.988);}',
    '.mlf-sheet-note{margin:10px 0 0;text-align:center;font-size:10.5px;color:#8191A9;font-weight:500;line-height:1.4;}'
  ].join('');

  /* ── UI 상태 ──────────────────────────────────────────────────────── */
  var ui = {
    open: false, date: null, todayMode: true, daily: null, myZodiac: null,
    detailId: null, onSendToLotto: null, defaultLottoHandler: null,
    lastFocus: null, dayTimer: null, toastT: null, sheetT: null,
    els: {}
  };

  function injectFont() {
    if (document.getElementById(FONT_LINK_ID)) return;
    try {
      var l = document.createElement('link');
      l.id = FONT_LINK_ID; l.rel = 'stylesheet'; l.href = FONT_HREF;
      document.head.appendChild(l);
    } catch (_) {}
  }

  function ensureDom() {
    if (ui.els.modal) return;
    injectFont();
    if (!document.getElementById('mlf-style')) {
      var st = document.createElement('style');
      st.id = 'mlf-style'; st.textContent = CSS;
      document.head.appendChild(st);
    }
    var back = document.createElement('div');
    back.className = 'mlf-backdrop'; back.id = 'mlfBackdrop'; back.hidden = true;
    var wrap = document.createElement('div');
    wrap.className = 'mlf-wrap'; wrap.id = 'mlfWrap'; wrap.hidden = true;
    wrap.innerHTML =
      '<section class="mlf" id="mlfModal" role="dialog" aria-modal="true" aria-label="오늘의 투자 띠별 운세" hidden>' +
        '<header class="mlf-hd" id="mlfHd"></header>' +
        '<div class="mlf-body" id="mlfBody"></div>' +
        '<div class="mlf-safety" id="mlfSafety">' + esc(SAFETY_TEXT) + '</div>' +
        '<div class="mlf-sheet-back" id="mlfSheetBack" hidden></div>' +
        '<div class="mlf-sheet" id="mlfSheet" role="dialog" aria-modal="true" aria-label="띠별 상세 운세" hidden></div>' +
        '<div class="mlf-toast" id="mlfToast" role="status" aria-live="polite"></div>' +
      '</section>';
    document.body.appendChild(back);
    document.body.appendChild(wrap);

    var els = ui.els;
    els.back = back; els.wrap = wrap;
    els.modal = $('#mlfModal', wrap);
    els.hd = $('#mlfHd', wrap);
    els.body = $('#mlfBody', wrap);
    els.sheetBack = $('#mlfSheetBack', wrap);
    els.sheet = $('#mlfSheet', wrap);
    els.toast = $('#mlfToast', wrap);

    back.addEventListener('click', function () { closeModal(); });
    els.sheetBack.addEventListener('click', function () { closeDetail(); });
    els.body.addEventListener('click', function (e) {
      var c = e.target && e.target.closest ? e.target.closest('.mlf-card') : null;
      if (c) openDetail(c.getAttribute('data-mlf-zodiac'));
    });
    els.sheet.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('#mlfSheetClose, #mlfLottoBtn') : null;
      if (!b) return;
      if (b.id === 'mlfSheetClose') closeDetail(); else sendLottoToGame();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape' || !ui.open) return;
      if (ui.detailId) { closeDetail(); e.preventDefault(); }
      else { closeModal(); e.preventDefault(); }
    });
  }

  /* ── 토스트 ───────────────────────────────────────────────────────── */
  function toast(msg, ms) {
    if (!ui.els.toast) return;
    clearTimeout(ui.toastT);
    ui.els.toast.textContent = msg;
    ui.els.toast.classList.add('on');
    ui.toastT = setTimeout(function () { try { ui.els.toast.classList.remove('on'); } catch (_) {} }, ms || 2200);
  }

  /* ── 렌더 ─────────────────────────────────────────────────────────── */
  function chipsHtml() {
    return ZODIACS.map(function (z) {
      var on = z.id === ui.myZodiac;
      return '<button type="button" class="mlf-chip' + (on ? ' on' : '') + '" data-mlf-chip="' + z.id + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + z.emoji + ' ' + esc(z.short) + '</button>';
    }).join('');
  }

  function cardHtml(z, isMine) {
    var top = z.rank <= 3;
    return '<button type="button" class="mlf-card' + (top ? ' top' : '') + (isMine ? ' mine' : '') + '" data-mlf-zodiac="' + z.id + '" data-mlf-rank="' + z.rank + '" data-mlf-score="' + z.score + '">' +
      (top ? '<span class="mlf-rank">🏆 TOP ' + z.rank + '</span>' : '') +
      '<span class="mlf-card-top"><span class="mlf-emo">' + z.emoji + '</span><span class="mlf-name">' + esc(z.label) + '</span><span class="mlf-score">' + z.score + '<small>점</small></span></span>' +
      '<span class="mlf-sub"><span class="mlf-stars">' + esc(z.stars) + '</span>' + (isMine ? '<span class="mlf-mine-tag">⭐ 내 띠</span>' : '') + '</span>' +
      '<span class="mlf-wealth">' + esc(z.wealth) + '</span>' +
      '<span class="mlf-lucky">🍀 행운 ' + z.numbers[0] + ' · ' + z.numbers[1] + '</span>' +
    '</button>';
  }

  function renderHeader() {
    var d = ui.daily;
    ui.els.hd.innerHTML =
      '<div class="mlf-hd1">' +
        '<div><div class="mlf-kicker">MARKET LIVE · 마켓라이브</div>' +
        '<h2 class="mlf-title">🐉 오늘의 투자 띠별 운세</h2></div>' +
        '<button type="button" class="mlf-x" id="mlfCloseBtn" aria-label="닫기">✕</button>' +
      '</div>' +
      '<div class="mlf-date" id="mlfDate"><span>' + esc(d.dateKo) + '</span><i>·</i><span>' + esc(d.ganji.dayLabel) + '</span><i>·</i><span>납음 ' + esc(d.ganji.naeum) + '</span></div>' +
      '<div class="mlf-actions">' +
        '<button type="button" class="mlf-btn gold" id="mlfCardBtn">📷 이미지 공유</button>' +
        '<button type="button" class="mlf-btn" id="mlfCopyBtn">📋 카톡 복사</button>' +
      '</div>' +
      '<div class="mlf-mine-row"><span class="mlf-mine-lbl">⭐ 내 띠</span><div class="mlf-chips" id="mlfChips">' + chipsHtml() + '</div></div>';

    $('#mlfCloseBtn', ui.els.hd).addEventListener('click', closeModal);
    /* v4.12.86 · 표준 이미지 공유 미리보기 시트(#capModal · 공유하기/이미지 복사/이미지 저장) 로 통일 */
    $('#mlfCardBtn', ui.els.hd).addEventListener('click', function () {
      var ymd = ui.date;
      buildShareCard(ymd).then(function (canvas) {
        var name = 'fortune-card-' + ymd + '.png';
        var text = getDailyText(ymd);
        var fallbackDl = function () {
          downloadShareCard(ymd).then(function (r) {
            toast('📸 12띠 카드 저장 완료! (' + r.name + ')', 2600);
          }).catch(function () { toast('카드 저장에 실패했어요 · 잠시 후 다시 시도해 주세요'); });
        };
        var open = (typeof window.openCapModal === 'function') ? window.openCapModal : null;
        if (open && document.getElementById('capModal') && canvas.toBlob) {
          try {
            canvas.toBlob(function (blob) {
              if (!blob) { fallbackDl(); return; }
              try { open(blob, name, text, canvas); } catch (_) { fallbackDl(); }
            }, 'image/png');
            return;
          } catch (_) {}
        }
        fallbackDl();
      }).catch(function () { toast('카드 저장에 실패했어요 · 잠시 후 다시 시도해 주세요'); });
    });
    $('#mlfCopyBtn', ui.els.hd).addEventListener('click', function () {
      copyText(getDailyText(ui.date)).then(function (ok) {
        toast(ok ? '📋 카톡 복붙 문구 복사 완료! 단톡방에 붙여넣으세요' : '복사에 실패했어요 · 문구를 길게 눌러 복사해 주세요', 2400);
      });
    });
    var chips = $('#mlfChips', ui.els.hd);
    chips.addEventListener('click', function (e) {
      var c = e.target && e.target.closest ? e.target.closest('[data-mlf-chip]') : null;
      if (c) setMyZodiac(c.getAttribute('data-mlf-chip'));
    });
    var on = $('.mlf-chip.on', chips);
    if (on) { try { chips.scrollLeft = Math.max(0, on.offsetLeft - 72); } catch (_) {} }
  }

  function renderBody() {
    var d = ui.daily;
    var top = d.zodiacs.filter(function (z) { return z.rank === 1; })[0] || d.zodiacs[0];
    var order = [];
    if (ui.myZodiac) {
      for (var i = 0; i < d.zodiacs.length; i++) if (d.zodiacs[i].id === ui.myZodiac) order.push(d.zodiacs[i]);
    }
    for (var j = 0; j < d.zodiacs.length; j++) if (ui.myZodiac !== d.zodiacs[j].id) order.push(d.zodiacs[j]);

    var html =
      '<div class="mlf-sum">' +
        '<div class="mlf-sum-ico">🐉</div>' +
        '<div class="mlf-sum-tx">' +
          '<b>오늘의 전체 기운 · ' + esc(d.overall.stars) + ' (평균 ' + d.overall.avg + '점)</b>' +
          '<small>오늘의 1위 ' + top.emoji + ' ' + esc(top.label) + ' ' + top.score + '점 · 오늘의 주의: ' + esc(d.caution) + '</small>' +
        '</div>' +
      '</div>' +
      '<div class="mlf-grid" id="mlfGrid">' + order.map(function (z) { return cardHtml(z, z.id === ui.myZodiac); }).join('') + '</div>';
    ui.els.body.innerHTML = html;
    ui.els.body.scrollTop = 0;
  }

  function renderAll() {
    renderHeader();
    renderBody();
    if (ui.detailId) renderDetail(ui.detailId);
  }

  /* ── 상세 시트 ────────────────────────────────────────────────────── */
  function zodiacById(id) {
    var zs = ui.daily ? ui.daily.zodiacs : [];
    for (var i = 0; i < zs.length; i++) if (zs[i].id === id) return zs[i];
    return null;
  }

  function renderDetail(id) {
    var z = zodiacById(id);
    if (!z) return;
    var topBadge = z.rank <= 3 ? '<span class="mlf-rank">🏆 TOP ' + z.rank + '</span>' : '';
    var mine = z.id === ui.myZodiac ? ' · ⭐ 내 띠' : '';
    var births = z.births.map(function (b) {
      return '<li><span class="yr">' + b.year + '년생</span><span class="tx">' + esc(b.text) + '</span></li>';
    }).join('');
    ui.els.sheet.setAttribute('aria-label', z.label + ' 오늘의 운세');
    ui.els.sheet.innerHTML =
      '<div class="mlf-sh-hd">' +
        '<span class="mlf-sh-emo">' + z.emoji + '</span>' +
        '<div class="mlf-sh-id"><b>' + esc(z.label) + topBadge + '</b><small>오늘 12띠 중 ' + z.rank + '위' + mine + '</small></div>' +
        '<div class="mlf-sh-score"><b>' + z.score + '점</b><span>' + esc(z.stars) + '</span></div>' +
        '<button type="button" class="mlf-sh-x" id="mlfSheetClose" aria-label="상세 닫기">✕</button>' +
      '</div>' +
      '<div class="mlf-sh-body" id="mlfShBody">' +
        '<section class="mlf-sec"><h3>📈 투자·재물 멘탈</h3><p class="mlf-lead">' + esc(z.wealth) + '</p></section>' +
        '<section class="mlf-sec"><h3>☕ 오늘의 일상</h3><p class="mlf-txt">' + esc(z.daily) + '</p></section>' +
        '<section class="mlf-sec"><h3>🎂 출생년도별 한마디</h3><ul class="mlf-births">' + births + '</ul></section>' +
        '<section class="mlf-sec"><h3>🍀 오늘의 행운</h3><div class="mlf-luck-grid">' +
          '<div class="mlf-luck"><small>행운의 색</small><b><i class="mlf-swatch" style="background:' + esc(z.color.h) + '"></i>' + esc(z.color.n) + '</b></div>' +
          '<div class="mlf-luck"><small>행운의 시간</small><b>' + esc(z.time) + '</b></div>' +
          '<div class="mlf-luck full"><small>행운의 숫자 (1~45)</small><b><span class="mlf-num">' + z.numbers[0] + '</span><span class="mlf-num">' + z.numbers[1] + '</span></b></div>' +
        '</div></section>' +
        '<div class="mlf-warn"><b>⚠️ 조심할 습관</b><p>' + esc(z.habit) + '</p></div>' +
        '<button type="button" class="mlf-lotto-btn" id="mlfLottoBtn">🍀 행운 숫자로 로또 뽑기</button>' +
        '<p class="mlf-sheet-note">' + esc(SAFETY_TEXT) + '</p>' +
      '</div>';
  }

  function openDetail(id) {
    if (!ui.daily || !zodiacById(id)) return;
    clearTimeout(ui.sheetT);
    ui.detailId = id;
    renderDetail(id);
    ui.els.sheetBack.hidden = false;
    ui.els.sheet.hidden = false;
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        ui.els.sheetBack.classList.add('on');
        ui.els.sheet.classList.add('on');
      });
    });
    try { $('#mlfShBody', ui.els.sheet).scrollTop = 0; } catch (_) {}
    setTimeout(function () { var b = $('#mlfSheetClose', ui.els.sheet); if (b) try { b.focus({ preventScroll: true }); } catch (_) {} }, 80);
  }

  function closeDetail(immediate) {
    if (!ui.detailId && !ui.els.sheet) return;
    ui.detailId = null;
    if (!ui.els.sheet) return;
    ui.els.sheet.classList.remove('on');
    ui.els.sheetBack.classList.remove('on');
    clearTimeout(ui.sheetT);
    if (immediate) {
      ui.els.sheet.hidden = true; ui.els.sheetBack.hidden = true;
    } else {
      ui.sheetT = setTimeout(function () {
        if (!ui.detailId) { ui.els.sheet.hidden = true; ui.els.sheetBack.hidden = true; }
      }, 280);
    }
  }

  /* ── 로또 연동 ────────────────────────────────────────────────────── */
  function sendLottoToGame() {
    if (!ui.detailId) return;
    var z = zodiacById(ui.detailId);
    if (!z) return;
    var nums = z.numbers.slice();
    var detail = { numbers: nums.slice(), zodiac: z.id, label: z.label, date: ui.daily.date };
    var handled = false;
    var fn = ui.onSendToLotto || ui.defaultLottoHandler;
    if (typeof fn === 'function') {
      try { fn(nums.slice(), detail); handled = true; } catch (_) {}
    }
    try {
      var ev;
      if (typeof window.CustomEvent === 'function') ev = new CustomEvent('ml:fortune-lotto', { detail: detail });
      else { ev = document.createEvent('CustomEvent'); ev.initCustomEvent('ml:fortune-lotto', false, false, detail); }
      window.dispatchEvent(ev);
    } catch (_) {}
    toast(handled
      ? ('🍀 ' + z.label + ' 행운 숫자 ' + nums[0] + ' · ' + nums[1] + ' 로또로 전달했어요!')
      : ('🍀 행운 숫자 ' + nums[0] + ' · ' + nums[1] + ' · 로또 고정수로 담아보세요!'), 2400);
  }

  /* ── 내 띠 ────────────────────────────────────────────────────────── */
  function setMyZodiac(id) {
    var z = findZodiac(id);
    if (!z) return null;
    ui.myZodiac = id;
    var st = loadStore(); st.myZodiac = id; saveStore(st);
    renderAll();
    toast(z.emoji + ' ' + z.label + '를 내 띠로 저장했어요!', 1700);
    return id;
  }
  function getMyZodiac() { return ui.myZodiac || loadStore().myZodiac; }

  /* ── 카톡 텍스트 (v4.12.53 · 2줄 └ 구조 — 실폰 360~390px에서 단어가 외따로 떨어지지 않게) ── */
  function getDailyText(dateStr) {
    var d = buildDaily(normYmd(dateStr) || (ui.open && ui.date ? ui.date : kstYmd()));
    var medals = ['🥇', '🥈', '🥉'];
    var sorted = d.zodiacs.slice().sort(function (a, b) { return a.rank - b.rank; });
    var lines = [];
    lines.push('🐉 오늘의 투자 띠별 운세');
    lines.push(d.date.replace(/-/g, '.') + ' (' + d.weekday + ') · ' + d.ganji.dayLabel + ' · ' + d.overall.stars);
    lines.push('');
    sorted.forEach(function (z) {
      var m = z.rank <= 3 ? medals[z.rank - 1] + ' ' : '';
      lines.push(m + z.emoji + ' ' + z.label + ' · ' + z.score + '점');
      lines.push('└ ' + z.wealth);
    });
    lines.push('');
    var top = sorted[0];
    var mid = top.births[2];
    lines.push('👶 오늘 1위 한마디 (' + mid.label + ' ' + top.label + ')');
    lines.push('└ ' + mid.text);
    lines.push('⚠️ 오늘의 주의');
    lines.push('└ ' + d.caution);
    lines.push('');
    lines.push('※ 재미용 · 투자 판단은 본인 몫');
    lines.push('👉 ' + CARD_URL);
    return lines.join('\n');
  }

  /* ── 복사 ─────────────────────────────────────────────────────────── */
  function legacyCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.top = '0'; ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.focus(); ta.select();
      var ok = false;
      try { ok = document.execCommand('copy'); } catch (_) { ok = false; }
      document.body.removeChild(ta);
      return ok;
    } catch (_) { return false; }
  }
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return legacyCopy(text); });
    }
    return Promise.resolve(legacyCopy(text));
  }

  /* ── 1080×1350 공유 카드 (Canvas) ────────────────────────────────── */
  function fontStr(weight, size) { return weight + ' ' + size + 'px ' + FONT_STACK; }
  function rrPath(g, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    g.beginPath();
    g.moveTo(x + r, y);
    g.arcTo(x + w, y, x + w, y + h, r);
    g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + w, y, r);
    g.closePath();
  }
  function setLS(g, v) {
    try { if ('letterSpacing' in g) g.letterSpacing = v; } catch (_) {}
  }
  function wrapLines(g, text, maxW) {
    var out = [], cur = '';
    var chars = String(text).split('');
    for (var i = 0; i < chars.length; i++) {
      var ch = chars[i];
      if (ch === '\n') { out.push(cur); cur = ''; continue; }
      if (cur.length && g.measureText(cur + ch).width > maxW) {
        var sp = cur.lastIndexOf(' ');
        if (sp > 0 && ch !== ' ') { out.push(cur.slice(0, sp)); cur = cur.slice(sp + 1) + ch; }
        else { out.push(cur); cur = (ch === ' ') ? '' : ch; }
      } else cur += ch;
    }
    if (cur.length) out.push(cur);
    return out;
  }
  function fitLines(g, text, maxW, maxLines) {
    var lines = wrapLines(g, text, maxW);
    if (lines.length > maxLines) {
      lines = lines.slice(0, maxLines);
      var last = lines[maxLines - 1];
      while (last.length && g.measureText(last + '…').width > maxW) last = last.slice(0, -1);
      lines[maxLines - 1] = last + '…';
    }
    return lines;
  }
  function fitFont(g, weight, text, maxW, size, minSize) {
    var s = size;
    g.font = fontStr(weight, s);
    while (s > minSize && g.measureText(text).width > maxW) { s -= 1; g.font = fontStr(weight, s); }
    return s;
  }

  function fontsReady() {
    var p;
    try {
      if (document.fonts && document.fonts.load) {
        p = Promise.all([
          document.fonts.load('700 60px "IBM Plex Sans KR"', '오늘의 투자 띠별 운세 2026'),
          document.fonts.load('600 24px "IBM Plex Sans KR"', '오늘의 투자 띠별 운세'),
          document.fonts.load('500 22px "IBM Plex Sans KR"', '행운 숫자 마켓라이브'),
          document.fonts.load('400 24px "IBM Plex Sans KR"', '재미로만 보세요')
        ]).catch(function () {});
      } else p = Promise.resolve();
    } catch (_) { p = Promise.resolve(); }
    return Promise.race([p, wait(3200)]).then(function () { return wait(40); });
  }

  function drawOrnament(g, y, W) {
    var lg = g.createLinearGradient(70, 0, W / 2 - 24, 0);
    lg.addColorStop(0, 'rgba(234,196,104,0)'); lg.addColorStop(1, 'rgba(234,196,104,.65)');
    var rg = g.createLinearGradient(W / 2 + 24, 0, W - 70, 0);
    rg.addColorStop(0, 'rgba(234,196,104,.65)'); rg.addColorStop(1, 'rgba(234,196,104,0)');
    g.save();
    g.lineWidth = 1.6;
    g.strokeStyle = lg; g.beginPath(); g.moveTo(70, y); g.lineTo(W / 2 - 26, y); g.stroke();
    g.strokeStyle = rg; g.beginPath(); g.moveTo(W / 2 + 26, y); g.lineTo(W - 70, y); g.stroke();
    g.fillStyle = '#EAC468';
    g.beginPath();
    g.moveTo(W / 2, y - 7); g.lineTo(W / 2 + 7, y); g.lineTo(W / 2, y + 7); g.lineTo(W / 2 - 7, y);
    g.closePath(); g.fill();
    g.fillStyle = '#0D1528';
    g.beginPath(); g.arc(W / 2, y, 2.2, 0, Math.PI * 2); g.fill();
    g.restore();
  }

  function drawShareCard(daily) {
    var W = 1080, H = 1350;
    var c = document.createElement('canvas');
    c.width = W; c.height = H;
    var g = c.getContext('2d');

    /* 배경 */
    var bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#111E3B'); bg.addColorStop(.5, '#0D1528'); bg.addColorStop(1, '#070C19');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);

    var glow = g.createRadialGradient(W / 2, 20, 20, W / 2, 20, 700);
    glow.addColorStop(0, 'rgba(234,196,104,.22)'); glow.addColorStop(.55, 'rgba(234,196,104,.05)'); glow.addColorStop(1, 'rgba(234,196,104,0)');
    g.fillStyle = glow; g.fillRect(0, 0, W, 600);

    var glow2 = g.createRadialGradient(100, 1300, 10, 100, 1300, 520);
    glow2.addColorStop(0, 'rgba(64,110,220,.16)'); glow2.addColorStop(1, 'rgba(64,110,220,0)');
    g.fillStyle = glow2; g.fillRect(0, 800, W, 550);

    /* 별가루 (날짜 시드 결정론) */
    var rng = seedRng('mlf|card|' + daily.date);
    for (var s = 0; s < 34; s++) {
      var sx = 40 + rng() * (W - 80), sy = 26 + rng() * 190, sr = 0.9 + rng() * 1.8, sa = 0.06 + rng() * 0.16;
      g.fillStyle = 'rgba(246,220,150,' + sa.toFixed(3) + ')';
      g.beginPath(); g.arc(sx, sy, sr, 0, Math.PI * 2); g.fill();
    }

    /* 프레임 */
    g.save();
    rrPath(g, 22, 22, W - 44, H - 44, 38);
    g.lineWidth = 2; g.strokeStyle = 'rgba(234,196,104,.42)'; g.stroke();
    rrPath(g, 32, 32, W - 64, H - 64, 30);
    g.lineWidth = 1; g.strokeStyle = 'rgba(234,196,104,.14)'; g.stroke();
    g.restore();

    /* 브랜드 */
    g.textBaseline = 'middle'; g.textAlign = 'left';
    g.font = fontStr(700, 33);
    var brandWord = '마켓라이브';
    var bw = g.measureText(brandWord).width;
    var markW = 42, brandGap = 12, totalW = markW + brandGap + bw;
    var bx = (W - totalW) / 2, bcy = 66;
    var mg = g.createLinearGradient(bx, bcy - 21, bx, bcy + 21);
    mg.addColorStop(0, '#F8E0A4'); mg.addColorStop(.55, '#EAC468'); mg.addColorStop(1, '#C8962F');
    g.fillStyle = mg; rrPath(g, bx, bcy - 21, markW, markW, 12); g.fill();
    g.fillStyle = '#0F1B36';
    rrPath(g, bx + 9, bcy + 1, 5, 11, 2); g.fill();
    rrPath(g, bx + 18.5, bcy - 5, 5, 17, 2); g.fill();
    rrPath(g, bx + 28, bcy - 11, 5, 23, 2); g.fill();
    g.fillStyle = '#F6F9FF';
    g.fillText(brandWord, bx + markW + brandGap, bcy + 1);

    /* 타이틀 · 날짜 */
    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    var title = '🐉 오늘의 투자 띠별 운세';
    var ts = fitFont(g, 700, title, W - 150, 60, 44);
    g.fillStyle = '#FFFFFF';
    g.fillText(title, W / 2, 152);

    var dateLine = daily.dateKo + ' · ' + daily.ganji.dayLabel + ' · ' + daily.ganji.naeum;
    var ds = fitFont(g, 600, dateLine, W - 160, 26, 20);
    g.fillStyle = '#EAC468';
    g.fillText(dateLine, W / 2, 196);

    drawOrnament(g, 222, W);

    /* 2열 × 6행 카드 */
    var gx = 48, gy = 242, gapX = 18, gapY = 11;
    var cw = (W - gx * 2 - gapX) / 2;      /* 483 */
    var ch = (1162 - gy - gapY * 5) / 6;   /* 144 */
    for (var i = 0; i < daily.zodiacs.length; i++) {
      var z = daily.zodiacs[i];
      var col = i % 2, row = Math.floor(i / 2);
      drawShareCardCell(g, z, gx + col * (cw + gapX), gy + row * (ch + gapY), cw, ch);
    }

    /* 푸터 */
    drawOrnament(g, 1182, W);

    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    g.font = fontStr(500, 24); g.fillStyle = '#97A6BE';
    g.fillText(CARD_SAFETY, W / 2, 1216);

    g.font = fontStr(700, 40); g.fillStyle = '#EAC468';
    setLS(g, '.5px');
    g.fillText(CARD_URL, W / 2, 1262);
    setLS(g, '0px');

    g.font = fontStr(600, 24); g.fillStyle = '#E6EDF9';
    g.fillText(CARD_SEARCH, W / 2, 1298);

    return c;
  }

  function drawShareCardCell(g, z, x, y, w, h) {
    var top = z.rank <= 3;
    g.save();
    if (top) { g.shadowColor = 'rgba(234,196,104,.20)'; g.shadowBlur = 16; g.shadowOffsetY = 4; }
    var grad = g.createLinearGradient(x, y, x + w, y + h);
    if (top) {
      grad.addColorStop(0, '#3B3119'); grad.addColorStop(.55, '#222840'); grad.addColorStop(1, '#17233E');
    } else {
      grad.addColorStop(0, '#192745'); grad.addColorStop(1, '#111C36');
    }
    g.fillStyle = grad;
    rrPath(g, x, y, w, h, 16); g.fill();
    g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0;
    rrPath(g, x, y, w, h, 16);
    g.lineWidth = top ? 2.5 : 1.5;
    g.strokeStyle = top ? '#EAC468' : 'rgba(234,196,104,.26)';
    g.stroke();
    g.restore();

    var padX = 20;
    /* 이모지 */
    g.save();
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.font = '38px ' + EMOJI_STACK;
    g.fillText(z.emoji, x + padX, y + 44);
    g.restore();

    /* 띠 이름 */
    var nameX = x + padX + 48;
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    g.font = fontStr(700, 31);
    g.fillStyle = '#FFFFFF';
    g.fillText(z.label, nameX, y + 43);
    var nw = g.measureText(z.label).width;

    /* TOP 배지 */
    if (top) {
      g.font = fontStr(800, 15);
      var btxt = 'TOP ' + z.rank;
      var btw = g.measureText(btxt).width;
      var bpw = btw + 20, bph = 25;
      var bpx = nameX + nw + 10, bpy = y + 17;
      var bg = g.createLinearGradient(bpx, bpy, bpx, bpy + bph);
      bg.addColorStop(0, '#F8DFA2'); bg.addColorStop(1, '#E2B955');
      g.fillStyle = bg; rrPath(g, bpx, bpy, bpw, bph, 12.5); g.fill();
      g.fillStyle = '#1A1405'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.fillText(btxt, bpx + bpw / 2, bpy + bph / 2 + 1);
      g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    }

    /* 점수 (우측) */
    g.textAlign = 'right'; g.textBaseline = 'alphabetic';
    var suff = '점', rx = x + w - padX;
    g.font = fontStr(600, 18); g.fillStyle = '#CDB174';
    var sw = g.measureText(suff).width;
    g.fillText(suff, rx, y + 42);
    g.font = fontStr(700, 31); g.fillStyle = '#EAC468';
    g.fillText(String(z.score), rx - sw - 2, y + 42);

    /* 별점 (우측) */
    g.font = fontStr(600, 16); g.fillStyle = '#E2BF77';
    g.fillText(z.stars, rx, y + 66);

    /* 재물 한줄 */
    g.textAlign = 'left';
    g.font = fontStr(500, 21.5); g.fillStyle = '#D6E0F1';
    var lines = fitLines(g, z.wealth, w - padX * 2, 2);
    g.fillText(lines[0] || '', x + padX, y + 90);
    if (lines[1]) g.fillText(lines[1], x + padX, y + 116);

    /* 행운 숫자 */
    g.font = fontStr(600, 17.5); g.fillStyle = top ? '#F3D58C' : '#E5C77E';
    g.fillText('🍀 행운 ' + z.numbers[0] + ' · ' + z.numbers[1], x + padX, y + 138);
  }

  function buildShareCard(dateStr) {
    var ymd = normYmd(dateStr) || (ui.open && ui.date ? ui.date : kstYmd());
    var daily = buildDaily(ymd);
    return fontsReady().then(function () { return drawShareCard(daily); });
  }

  function downloadShareCard(dateStr) {
    var ymd = normYmd(dateStr) || (ui.open && ui.date ? ui.date : kstYmd());
    return buildShareCard(ymd).then(function (canvas) {
      var name = 'fortune-card-' + ymd + '.png';
      return new Promise(function (resolve, reject) {
        var finish = function (href, revoke) {
          try {
            var a = document.createElement('a');
            a.href = href; a.download = name; a.rel = 'noopener';
            a.style.display = 'none';
            document.body.appendChild(a);
            a.click();
            setTimeout(function () { try { a.remove(); } catch (_) {} if (revoke) { try { URL.revokeObjectURL(href); } catch (_) {} } }, 1500);
            resolve({ name: name, width: canvas.width, height: canvas.height });
          } catch (e) { reject(e); }
        };
        try {
          if (canvas.toBlob) {
            canvas.toBlob(function (blob) {
              if (!blob) { finish(canvas.toDataURL('image/png'), false); return; }
              finish(URL.createObjectURL(blob), true);
            }, 'image/png');
          } else finish(canvas.toDataURL('image/png'), false);
        } catch (e) { reject(e); }
      });
    });
  }

  /* ── 열기 / 닫기 ──────────────────────────────────────────────────── */
  function startDayTimer() {
    stopDayTimer();
    ui.dayTimer = setInterval(function () {
      if (!ui.open || !ui.todayMode) return;
      var today = kstYmd();
      if (today !== ui.date) {
        ui.date = today;
        ui.daily = buildDaily(today);
        renderAll();
        toast('🌙 날짜가 바뀌어 오늘의 운세를 새로 불러왔어요', 2200);
      }
    }, 30000);
  }
  function stopDayTimer() { if (ui.dayTimer) { clearInterval(ui.dayTimer); ui.dayTimer = null; } }

  function openModal(opts) {
    opts = opts || {};
    ensureDom();
    var ymd = normYmd(opts.date) || kstYmd();
    ui.onSendToLotto = (typeof opts.onSendToLotto === 'function') ? opts.onSendToLotto : ui.defaultLottoHandler;
    ui.date = ymd;
    ui.todayMode = !normYmd(opts.date);
    ui.daily = buildDaily(ymd);
    var st = loadStore();
    ui.myZodiac = st.myZodiac;
    ui.detailId = null;
    ui.els.sheet.hidden = true; ui.els.sheetBack.hidden = true;
    ui.els.sheet.classList.remove('on'); ui.els.sheetBack.classList.remove('on');
    renderAll();
    if (!ui.open) {
      ui.lastFocus = document.activeElement;
      ui.open = true;
      ui.els.back.hidden = false; ui.els.wrap.hidden = false; ui.els.modal.hidden = false;
      try { document.documentElement.classList.add('mlf-open'); } catch (_) {}
      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          ui.els.back.classList.add('on');
          ui.els.modal.classList.add('on');
        });
      });
      setTimeout(function () { var b = $('#mlfCloseBtn', ui.els.hd); if (b) try { b.focus({ preventScroll: true }); } catch (_) {} }, 80);
      startDayTimer();
    }
    return API;
  }

  function closeModal() {
    if (!ui.open) return;
    closeDetail(true);
    ui.open = false;
    stopDayTimer();
    ui.els.back.classList.remove('on');
    ui.els.modal.classList.remove('on');
    try { document.documentElement.classList.remove('mlf-open'); } catch (_) {}
    setTimeout(function () {
      if (ui.open) return;
      ui.els.modal.hidden = true; ui.els.wrap.hidden = true; ui.els.back.hidden = true;
    }, 340);
    try { if (ui.lastFocus && ui.lastFocus.focus) ui.lastFocus.focus({ preventScroll: true }); } catch (_) {}
  }

  function isOpen() { return ui.open; }
  function isDetailOpen() { return !!(ui.open && ui.detailId); }

  /* ── 공개 API ─────────────────────────────────────────────────────── */
  var API = {
    version: VERSION,
    open: openModal,
    close: closeModal,
    isOpen: isOpen,
    isDetailOpen: isDetailOpen,
    openDetail: function (id) { if (!ui.open) openModal(); openDetail(id); return API; },
    closeDetail: function () { closeDetail(); },
    getDaily: getDaily,
    getDailyText: getDailyText,
    buildShareCard: buildShareCard,
    downloadShareCard: downloadShareCard,
    getMyZodiac: getMyZodiac,
    setMyZodiac: setMyZodiac,
    configure: function (o) {
      o = o || {};
      if ('onSendToLotto' in o) ui.defaultLottoHandler = (typeof o.onSendToLotto === 'function') ? o.onSendToLotto : null;
      return API;
    },
    STORE_KEY: STORE_KEY,
    _test: {
      buildDaily: buildDaily,
      ganjiOf: ganjiOf,
      jdnOf: jdnOf,
      seedRng: seedRng,
      kstYmd: kstYmd,
      wait: wait,
      getDailyText: getDailyText,
      WEALTH_POOL: WEALTH_POOL,
      DAILY_POOL: DAILY_POOL,
      HABIT_POOL: HABIT_POOL,
      OVERALL_POOL: OVERALL_POOL,
      BIRTH_POOLS: BIRTH_POOLS,
      COLORS: COLORS,
      TIMES: TIMES,
      ZODIACS: ZODIACS,
      ui: function () { return ui; }
    }
  };
  window.MLFortune = API;
  window.openFortune = function (opts) { return openModal(opts); };
})();

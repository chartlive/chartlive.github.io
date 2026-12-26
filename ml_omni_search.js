/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 v4.12.96 · 🔍 옴니 검색 독립 모듈  (ml_omni_search.js)  v1.0.0
   ─ 앱 파일(app.js · styles.css · index.html)을 전혀 건드리지 않는다.
   ─ 연동(딱 두 줄): <script src="ml_omni_search.js?v=4.12.96"></script>  +
     MLOmniSearch.attachShortcuts()  ·  MLOmniSearch.attachSheetMagnifier()

   [돋보기 2종 — 역할 분리]
   ① 메뉴·기능 검색        openMenuSearch(opts?)
      · 앱 안의 실제 화면·기능 50개(MENU_INDEX)를 한글·초성(ㅊㅅㅁ→청산맵, ㄱㅍ→김프, ㄹㄸ→로또, ㅅㄱ→수급 상위,
        ㅇㄱㅅㅁ→야간선물)·키워드 별칭(김치→김프, 복기→바 리플레이)으로 찾아 원탭 점프.
      · 카테고리 칩: 전체 · 시세/차트 · 도구/분석 · 커뮤니티/게임 · 설정/가이드
      · PC 단축키 Ctrl+K / Cmd+K (input·textarea·contenteditable 포커스 중엔 가로채지 않는다!)
      · 결과 0건이면 "종목 검색에서 'xxx' 찾기" 로 기존 종목 검색(#view-search)으로 이어 준다.

   ② 차트 안 종목 바로 바꾸기 돋보기  openChartSymbolSwitcher(opts)
      · 차트 시트를 닫지 않고, 상단 종목명 옆 돋보기(또는 attachSheetMagnifier 자동 주입)를 누르면
        국장·미장·코인·지수·환율·원자재 구분 없이 '단일 검색창'으로 이름·티커·코드·초성 검색 → onPick(item) 으로 차트만 쏙 교체.
      · 필터 칩: 전체 · 국장 · 미장 · 코인 · 지수/환율/원자재
      · 빈 검색창: 최근 본 종목 TOP 6 + 인기 종목 TOP 6 (2열 타일)
      · 기존 app.js 의 searchCatalog(q) · searchKrx(q, known) · remoteSearch(q) 훅을 콜백으로 그대로 주입받는다.
        (안 주면 window 에서 같은 이름의 함수를 자동으로 찾아 쓴다 — 0줄 연동)
      · 원격(야후·네이버) 검색은 240ms 디바운스 + seq 로 늦게 온 응답 무시. 결과는 점수순 + 중복 제거(같은 종목 1번).

   [공개 API · window.MLOmniSearch]
     VERSION, MENU_INDEX(50), MENU_CATS, SWITCH_GROUPS
     chosung(str), isChosung(q), norm(s), hlText(text, q), escHtml(s)
     matchMenu(q, opts?)        → [{ item, score, order, field }]   (opts.cat · opts.limit)
     scoreSymbol(q, cand) / mergeResults(q, catalog, krx, remote) / filterGroup(list, group)
     normalizeCatalogItem(it) / normalizeKrxRow(r) / normalizeRemoteItem(x) / normalizeAuto(raw)
     openMenuSearch(opts?) → overlay el   { onPick(item), onSearchSymbol(q), initialQuery }
     closeMenuSearch(), isMenuSearchOpen()
     openChartSymbolSwitcher(opts) → overlay el
        opts: { currentSym, currentKey, currentLabel, onPick(cand),
                searchCatalog(q), searchKrx(q, knownSet), remoteSearch(q), getPopular()/popular[],
                title, pendingNote }
     closeChartSymbolSwitcher(), isChartSwitcherOpen()
     attachShortcuts(opts?) → detach()   Ctrl+K / Cmd+K
     attachSheetMagnifier(opts?) → detach()   차트 시트 .d-name 옆에 돋보기 자동 주입(MutationObserver)
     enhanceSheetHeader(opts?) → bool     한 번만 주입(수동 호출용)
     runMenuAction(entry), runChartAction(act), defaultPickSymbol(cand)
     registerMenu(items)        앞으로 통합될 기능(신용융자·기기 동기화 등)을 한 줄로 메뉴에 추가
     getMenuRecent()/pushMenuRecent(id)/clearMenuRecent()
     getRecentSymbols()/recordRecentSymbol(cand)/clearRecentSymbols()

   [저장] localStorage 'ml.os.menuRecent.1' (최근 메뉴 id ≤5) · 'ml.os.symRecent.1' (최근 종목 ≤12, 최대 6개 표시)
          저장이 막힌 환경(사생활 모드 등)에선 세션 메모리로 자동 폴백.
   [원칙] 외부 CDN·라이브러리 0 · 바닐라 JS · 네이비 #0b1220 + 골드 #d4af5f · 전문용어 0
          390px 모바일(하단 시트 · env(safe-area-inset-bottom)) + PC(가운데 팝업) · 모든 입력값 escHtml(XSS 0)
   [검증] node scratch_v41296_search/test_omni_search.mjs  (가짜 DOM 단위·통합 테스트)
           python3 scratch_v41296_search/qa/ui_qa_omni.py   (실제 앱 로컬 서빙 + Playwright 실클릭 + 캡처 3장)
   ══════════════════════════════════════════════════════════════════════ */
(function (root, factory) {
  'use strict';
  var g = (root && root.window) ? root.window : root;
  var api = factory(g);
  if (typeof module !== 'undefined' && module.exports) { try { module.exports = api; } catch (_) {} }
  try { if (g) g.MLOmniSearch = api; } catch (_) {}
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this), function (winObj) {
  'use strict';

  var VERSION = '1.0.0';
  var CSS_ID = 'mlos-style';
  var STORE_MENU_RECENT = 'ml.os.menuRecent.1';
  var STORE_SYM_RECENT = 'ml.os.symRecent.1';
  var MENU_RECENT_MAX = 5;
  var SYM_RECENT_MAX = 12;
  var SYM_TOP_N = 6;
  var SYM_RESULT_MAX = 40;
  var REMOTE_MIN_LEN = 2;
  var REMOTE_DEBOUNCE = 240;
  var Z_INDEX = 260;

  /* ────────────────────────────────────────────────────────────────
     0) 기본 유틸
     ──────────────────────────────────────────────────────────────── */
  function win() {
    try { if (winObj) return winObj; } catch (_) {}
    try { if (typeof window !== 'undefined' && window) return window; } catch (_) {}
    return null;
  }
  function doc() {
    var w = win();
    try { if (w && w.document) return w.document; } catch (_) {}
    try { if (typeof document !== 'undefined' && document) return document; } catch (_) {}
    return null;
  }
  var memStore = {};
  function storeGet(key) {
    try {
      var w = win();
      if (w && w.localStorage && typeof w.localStorage.getItem === 'function') {
        var v = w.localStorage.getItem(key);
        return v === undefined ? null : v;
      }
    } catch (_) {}
    return Object.prototype.hasOwnProperty.call(memStore, key) ? memStore[key] : null;
  }
  function storeSet(key, val) {
    memStore[key] = String(val);
    try {
      var w = win();
      if (w && w.localStorage && typeof w.localStorage.setItem === 'function') { w.localStorage.setItem(key, String(val)); return true; }
    } catch (_) {}
    return false;
  }
  function storeJson(key, fallback) {
    var raw = storeGet(key);
    if (!raw) return fallback;
    try { var v = JSON.parse(raw); return v; } catch (_) { return fallback; }
  }

  function escHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (ch) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch];
    });
  }
  function escAttr(s) { return escHtml(s); }

  var CHO = ['ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ'];
  /* app.js 의 chosung() 과 같은 규칙 — 한글은 초성, 나머지 문자는 그대로 */
  function chosung(str) {
    var s = String(str == null ? '' : str), out = '';
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      if (c >= 0xAC00 && c <= 0xD7A3) out += CHO[Math.floor((c - 0xAC00) / 588)];
      else out += s.charAt(i);
    }
    return out;
  }
  function norm(s) { return String(s == null ? '' : s).toLowerCase().replace(/\s+/g, ''); }
  function isChosung(q) { return /^[ㄱ-ㅎ]+$/.test(String(q == null ? '' : q).trim()); }

  function hasOwn(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function removeNode(n) { try { if (n && n.parentNode) n.parentNode.removeChild(n); } catch (_) {} }
  function stopEv(e) {
    if (!e) return;
    try { if (e.preventDefault) e.preventDefault(); } catch (_) {}
    try { if (e.stopPropagation) e.stopPropagation(); } catch (_) {}
    try { if (e.stopImmediatePropagation) e.stopImmediatePropagation(); } catch (_) {}
  }
  function focusInput(inp) {
    if (!inp) return;
    setTimeout(function () {
      try { inp.focus({ preventScroll: true }); } catch (_) { try { inp.focus(); } catch (_) {} }
    }, 20);
  }

  /* 검색어 강조 — escHtml 먼저, 일치 구간만 <mark>. 초성 검색은 강조 생략(오탐 방지) */
  function hlText(text, q) {
    var s = String(text == null ? '' : text);
    var qq = String(q == null ? '' : q).trim();
    if (!qq) return escHtml(s);
    if (isChosung(qq.replace(/\s+/g, ''))) return escHtml(s);
    var nq = qq.toLowerCase();
    var lower = s.toLowerCase();
    var at = lower.indexOf(nq);
    if (at < 0) return escHtml(s);
    return escHtml(s.slice(0, at)) + '<mark>' + escHtml(s.slice(at, at + nq.length)) + '</mark>' + escHtml(s.slice(at + nq.length));
  }

  /* ────────────────────────────────────────────────────────────────
     1) 메뉴 인덱스 — 실제 index.html · app.js · v480_widgets.js · v483_report.js 에서 확인한 기능만 (가짜 0)
        action.t : nav | tab | paper | search | home(home+scroll) | click | call | lazy | menu | heat | chart | href
     ──────────────────────────────────────────────────────────────── */
  var MENU_CATS = [
    { id: 'all', label: '전체' },
    { id: 'market', label: '시세/차트' },
    { id: 'tool', label: '도구/분석' },
    { id: 'play', label: '커뮤니티/게임' },
    { id: 'setting', label: '설정/가이드' }
  ];
  var CAT_LABEL = { market: '시세/차트', tool: '도구/분석', play: '커뮤니티/게임', setting: '설정/가이드' };

  var MENU_INDEX = [
    /* ── 시세/차트 (20) ─────────────────────────────── */
    { id: 'home', icon: '🏠', cat: 'market', label: '홈', desc: '첫 화면 · 리포트·지수·속보 한눈에',
      alias: ['홈', '메인', '첫화면', '처음', 'home', '대시보드'], action: { t: 'nav', nav: 'home' } },
    { id: 'market', icon: '📋', cat: 'market', label: '시장', desc: '시장 탭 · 종목 목록 보기',
      alias: ['시장', '마켓', '목록', '종목목록', '시세목록', 'market'], action: { t: 'nav', nav: 'market' } },
    { id: 'watch', icon: '⭐', cat: 'market', label: '관심종목', desc: '내가 담아 둔 종목 모아보기',
      alias: ['관심', '관심종목', '즐겨찾기', '별표', '워치', '워치리스트', '내종목', 'watch', 'watchlist'], action: { t: 'tab', tab: 'watch' } },
    { id: 'calendar', icon: '📅', cat: 'market', label: '캘린더', desc: '경제 일정 · 실적 발표 달력',
      alias: ['캘린더', '경제일정', '일정', '달력', '실적', '실적발표', 'calendar'], action: { t: 'nav', nav: 'calendar' } },
    { id: 'news', icon: '📰', cat: 'market', label: '뉴스', desc: '속보 · 경제 뉴스 모음',
      alias: ['뉴스', '속보', '기사', '헤드라인', 'news'], action: { t: 'nav', nav: 'news' } },
    { id: 'paper', icon: '🎮', cat: 'market', label: '모의투자', desc: '1억 가상머니로 주식·코인 연습',
      alias: ['모의투자', '가상투자', '모투', '페이퍼', '데모', '1억', '연습', 'paper', '모의'], action: { t: 'paper' } },
    { id: 'search', icon: '🔍', cat: 'market', label: '종목 검색', desc: '국장·미장·코인 종목 찾기',
      alias: ['종목검색', '검색', '티커', '종목코드', '돋보기', '주식검색', '코인검색', 'search'], action: { t: 'search' } },
    { id: 'ov24', icon: '🌙', cat: 'market', label: '24시간 해외가', desc: '주말·야간에도 움직이는 해외 시세',
      alias: ['24시간', '24시', '24H', '해외가', '24시간해외가', '해외선물', '주말', '야간', '나스닥선물', '하이퍼리퀴드', 'ov24'], action: { t: 'tab', tab: 'ov24' } },
    { id: 'pop', icon: '🔥', cat: 'market', label: '인기 종목', desc: '많이 찾는 대표 종목 모음',
      alias: ['인기', '인기종목', '대표종목', '많이찾는', 'top', 'hot', '인기탭'], action: { t: 'tab', tab: 'pop' } },
    { id: 'idx', icon: '📊', cat: 'market', label: '지수', desc: '코스피·나스닥·S&P500·VIX',
      alias: ['지수', '코스피', '코스닥', '나스닥', '다우', '에스앤피', 'S&P500', 'S&P 500', 'VIX', '공포지수', 'index'], action: { t: 'tab', tab: 'idx' } },
    { id: 'fut', icon: '📈', cat: 'market', label: '선물', desc: '코스피200·야간선물·원유·금·국채 선물',
      alias: ['선물', '야간선물', '야선', '코스피200선물', '코스닥150선물', '원유선물', '금선물', '국채선물', 'futures'], action: { t: 'tab', tab: 'fut' } },
    { id: 'stk', icon: '🏢', cat: 'market', label: '주식', desc: '국장·미장 개별 주식 목록',
      alias: ['주식', '국장', '미장', '국내주식', '해외주식', '개별주', 'stocks'], action: { t: 'tab', tab: 'stk' } },
    { id: 'coin', icon: '🪙', cat: 'market', label: '코인', desc: '비트코인·이더리움 등 코인 시세',
      alias: ['코인', '비트코인', '이더리움', '암호화폐', '알트코인', '업비트', 'crypto', 'coin'], action: { t: 'tab', tab: 'coin' } },
    { id: 'mix', icon: '🛢️', cat: 'market', label: '원자재·환율·채권', desc: '금·원유·달러·환율·채권 금리',
      alias: ['원자재', '환율', '채권', '금', '은', '구리', '원유', '달러', '국채', '금리', 'fx', 'bond', 'commodity'], action: { t: 'tab', tab: 'cmd' } },
    { id: 'etf', icon: '🧺', cat: 'market', label: '국내 ETF', desc: '국내 상장 ETF 목록',
      alias: ['ETF', '국내ETF', '상장지수펀드', '레버리지', '인버스'], action: { t: 'tab', tab: 'etf' } },
    { id: 'semi', icon: '💾', cat: 'market', label: '반도체', desc: '반도체 업종 종목 모음',
      alias: ['반도체', '삼성전자', 'SK하이닉스', '엔비디아', 'HBM', 'semi'], action: { t: 'tab', tab: 'semi' } },
    { id: 'short', icon: '📉', cat: 'market', label: '공매도 상위', desc: '공매도가 많은 종목 순위',
      alias: ['공매도', '숏', '공매도상위', '공매도잔고', 'short'], action: { t: 'tab', tab: 'short' } },
    { id: 'flow', icon: '🔥', cat: 'market', label: '수급 상위', desc: '외국인·기관이 많이 산 종목',
      alias: ['수급', '외국인', '기관', '개인', '순매수', '순매도', '매매동향', '주체별', '수급상위', 'flow'], action: { t: 'tab', tab: 'flow' } },
    { id: 'heat', icon: '🗺️', cat: 'market', label: '국장·미장 히트맵', desc: '한눈에 보는 업종 지도',
      alias: ['히트맵', '열지도', '국장히트맵', '미장히트맵', '섹터맵', '맵', 'heatmap', 'treemap'], action: { t: 'heat' } },
    { id: 'report', icon: '📰', cat: 'market', label: '종합 시황 리포트', desc: '장전·장중·마감 시황 브리핑',
      alias: ['리포트', '시황', '시황리포트', '데일리리포트', '장전', '마감', '브리핑', 'report'], action: { t: 'call', path: 'ML_V483.open' } },

    /* ── 도구/분석 (14) ─────────────────────────────── */
    { id: 'ai', icon: '💬', cat: 'tool', label: 'AI 증시비서', desc: '홈 · 궁금한 걸 물어보는 비서',
      alias: ['AI', '증시비서', '비서', '질문', '챗봇', '인공지능', '물어보기', 'ai'], action: { t: 'home', scroll: '#v480HomeTopSlot .w480-ai' } },
    { id: 'sent', icon: '😨', cat: 'tool', label: '공포·탐욕 지수', desc: '홈 · 시장 심리와 VIX 공포지수',
      alias: ['공포탐욕', '공포지수', '탐욕지수', '심리', 'VIX', '빅스', '변동성', 'fear', 'greed'], action: { t: 'home', scroll: '#hSentSec' } },
    { id: 'fed', icon: '🏛️', cat: 'tool', label: '연준 금리 확률', desc: '홈 · 다음 회의 금리 인하·동결 확률',
      alias: ['연준', '연준금리', '금리확률', 'FOMC', '기준금리', '금리인하', '금리인상', '금리동결', 'FedWatch', '파월', 'fed'], action: { t: 'home', scroll: '#hFedSec' } },
    { id: 'rank', icon: '🚀', cat: 'tool', label: '급등·거래대금 TOP 10', desc: '홈 · 급등주와 거래대금 상위',
      alias: ['급등', '급락', '급등주', '거래대금', '상승률', 'top10', '랭킹', 'rank'], action: { t: 'home', scroll: '#v480HomeBottomSlot .w480-rank' } },
    { id: 'sector', icon: '🔥', cat: 'tool', label: '테마·섹터 강도', desc: '오늘 센 테마와 업종 전체 보기',
      alias: ['테마', '테마주', '섹터', '업종', '섹터강도', 'theme', 'sector'], action: { t: 'call', path: 'ML_V480.openThemeAll' } },
    { id: 'kimp', icon: '💰', cat: 'tool', label: '김치프리미엄(김프)', desc: '국내·해외 코인 가격 차이',
      alias: ['김프', '김치', '김치프리미엄', '프리미엄', '업비트', 'kimchi', 'kimp'], action: { t: 'home', scroll: '#v480HomeFunSlot .w480-kc' } },
    { id: 'pf', icon: '💼', cat: 'tool', label: '내 포트폴리오', desc: '홈 · 보유 종목 수익률',
      alias: ['포트폴리오', '보유종목', '수익률', '자산', '내자산', 'portfolio', 'pf'], action: { t: 'home', scroll: '#pfSec' } },
    { id: 'tech', icon: '📐', cat: 'tool', label: '기술적 요약', desc: '홈 · 주요 지수 과매수·과매도 게이지',
      alias: ['기술적', '기술적요약', '과매수', '과매도', '반원게이지', '지표요약', 'tech'], action: { t: 'click', sel: '#homeTechBtn', nav: 'home' } },
    { id: 'alerts', icon: '🔔', cat: 'tool', label: '가격 알림', desc: '가격·지표·마감 알림 켜고 끄기',
      alias: ['알림', '가격알림', '알람', '푸시알림', '알림설정', 'alert'], action: { t: 'call', path: 'ML_V480.openAlertSettings', fallbackClick: '#alertBtn' } },
    { id: 'replay', icon: '⏪', cat: 'tool', label: '바 리플레이', desc: '차트 · 과거 봉을 하나씩 되감아 복기',
      alias: ['리플레이', '복기', '바리플레이', '과거재생', '되감기', 'replay'], action: { t: 'chart', act: 'replay' } },
    { id: 'split', icon: '🪟', cat: 'tool', label: '2분할 차트', desc: '차트 · 종목 두 개를 나란히 비교',
      alias: ['2분할', '분할차트', '멀티차트', '듀얼차트', '비교차트', 'split'], action: { t: 'chart', act: 'split' } },
    { id: 'sharecard', icon: '📸', cat: 'tool', label: '작도 공유', desc: '차트 · 그린 선까지 담아 이미지 공유',
      alias: ['작도공유', '작도', '차트공유', '공유카드', '그림공유', 'share'], action: { t: 'chart', act: 'share' } },
    { id: 'draw', icon: '✏️', cat: 'tool', label: '차트 그리기 도구', desc: '추세선·수평선·피보나치·손익비',
      alias: ['그리기', '작도도구', '추세선', '수평선', '피보나치', '직사각형', '평행채널', '손익비', 'draw'], action: { t: 'chart', act: 'draw' } },
    { id: 'indicators', icon: '📊', cat: 'tool', label: '보조지표', desc: '이평선·RSI·MACD·볼린저·일목균형표',
      alias: ['보조지표', '지표', '이동평균', '이평선', 'EMA', 'RSI', 'MACD', '볼린저', '일목균형표', '스토캐스틱', 'VWAP', '거래량', '매물대', 'indicator'], action: { t: 'chart', act: 'ind' } },

    /* ── 커뮤니티/게임 (10) ─────────────────────────── */
    { id: 'lounge', icon: '🌐', cat: 'play', label: '3D 라운지', desc: '트레이딩룸·예배당·법당·한강 등 7곳',
      alias: ['3D', '3D라운지', '라운지', '트레이딩룸', '예배당', '법당', '한강', '하와이', '화성', '길바닥', '메타버스', 'lounge'], action: { t: 'call', path: 'ML_V480.open3DLounge' } },
    { id: 'liq', icon: '💥', cat: 'tool', label: '청산맵', desc: '코인 강제청산 히트맵',
      alias: ['청산맵', '청산', '강제청산', '숏청산', '롱청산', '레버리지', '청산히트맵', 'liquidation', 'liq'], action: { t: 'menu', kind: 'liq' } },
    { id: 'lotto', icon: '🎱', cat: 'play', label: '로또번호생성기', desc: '행운 숫자로 로또 번호 뽑기',
      alias: ['로또', '로또번호', '번호생성기', '645', 'lotto'], action: { t: 'lazy', key: 'lotto', fn: 'openLottoGame' } },
    { id: 'quote', icon: '🍀', cat: 'play', label: '오늘의 투자 명언', desc: '투자 명언 카드 한 장 뽑기',
      alias: ['명언', '투자명언', '명언카드', '카드뽑기', 'quote'], action: { t: 'lazy', key: 'quote', fn: 'openQuoteGame' } },
    { id: 'fortune', icon: '🐉', cat: 'play', label: '띠별 운세', desc: '오늘의 투자 띠별 운세',
      alias: ['운세', '띠별운세', '오늘의운세', '토정비결', '운세보기', 'fortune'], action: { t: 'lazy', key: 'fortune', fn: 'MLFortune.open' } },
    { id: 'saju', icon: '🔮', cat: 'play', label: '사주 투자운', desc: '생년월일로 보는 재물운',
      alias: ['사주', '사주풀이', '재물운', '투자운', '신년운세', 'saju'], action: { t: 'call', path: 'ML_V480.openSaju' } },
    { id: 'stress', icon: '🥊', cat: 'play', label: '스트레스 풀기', desc: '손으로 치고 부수는 미니게임',
      alias: ['스트레스', '스트레스풀기', '미니게임', '게임', '때리기', '분노', 'stress'], action: { t: 'lazy', key: 'stress', fn: 'MLStressGame.open' } },
    { id: 'brake', icon: '🛑', cat: 'play', label: '뇌동매매 브레이크', desc: '충동 주문 전 10초 숨 고르기',
      alias: ['뇌동', '브레이크', '뇌동브레이크', '뇌동매매', '충동매매', '숨고르기', 'brake'], action: { t: 'call', path: 'ML_V480.openBrake' } },
    { id: 'cody', icon: '🎨', cat: 'play', label: '캐릭터 꾸미기', desc: '내 아바타 옷·머리·액세서리',
      alias: ['캐릭터', '꾸미기', '캐릭터꾸미기', '아바타', '코디', '옷', 'avatar'], action: { t: 'call', path: 'ML_V480.openAvatarCustomize' } },
    { id: 'hangang', icon: '🌊', cat: 'play', label: '한강 수온', desc: '헤더 · 실시간 한강 물 온도',
      alias: ['한강', '수온', '한강수온', '한강온도', '물온도'], action: { t: 'click', sel: '#hgChip' } },

    /* ── 설정/가이드 (6) ────────────────────────────── */
    { id: 'settings', icon: '⚙️', cat: 'setting', label: '설정', desc: '언어·알림·표시·설치 설정',
      alias: ['설정', '환경설정', '도구', 'setting', 'tools'], action: { t: 'nav', nav: 'tools' } },
    { id: 'notice', icon: '📢', cat: 'setting', label: '공지사항·패치노트', desc: '업데이트 소식 모아보기',
      alias: ['공지', '공지사항', '패치노트', '업데이트', '새소식', 'notice'], action: { t: 'click', sel: '#noticeRowBtn', nav: 'tools' } },
    { id: 'glossary', icon: '📖', cat: 'setting', label: '초보자 증시 용어 사전', desc: 'CFD·김프·청산맵 쉬운 말 풀이',
      alias: ['용어', '용어사전', '증시용어', '사전', '단어', '초보', 'CFD', '김프뜻', 'glossary'], action: { t: 'call', path: 'ML_V480.openGlossary' } },
    { id: 'install', icon: '📲', cat: 'setting', label: '앱 설치', desc: '홈 화면에 앱처럼 추가하기',
      alias: ['앱설치', '설치', '홈화면추가', 'PWA', '다운로드', 'install'], action: { t: 'click', sel: '#installBtn', nav: 'tools' } },
    { id: 'chat', icon: '💬', cat: 'setting', label: '1:1 문의', desc: '오류 제보·건의·문의 보내기',
      alias: ['문의', '1대1문의', '1:1문의', '제보', '오류제보', '건의', '고객센터', 'feedback'], action: { t: 'click', sel: '#contactMsgBtn', nav: 'tools' } },
    { id: 'guide', icon: '📚', cat: 'setting', label: '초보자 가이드', desc: '주식·코인·김프 기초 공부',
      alias: ['가이드', '초보자가이드', '배우기', '입문', '공부', 'guide'], action: { t: 'href', href: '/guide/' } }
  ];

  var MENU_BY_ID = {};
  (function buildMenuIndex() {
    for (var i = 0; i < MENU_INDEX.length; i++) MENU_BY_ID[MENU_INDEX[i].id] = MENU_INDEX[i];
  })();

  /* 앞으로 통합될 메뉴를 한 줄로 추가 — 실제 기능이 app.js 에 들어온 뒤에만 부른다(가짜 메뉴 금지) */
  function registerMenu(items) {
    if (!Array.isArray(items)) return 0;
    var added = 0;
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (!it || !it.id || !it.label || !it.cat || !it.action) continue;
      if (hasOwn(MENU_BY_ID, it.id)) continue;
      it.alias = Array.isArray(it.alias) ? it.alias : [];
      MENU_INDEX.push(it);
      MENU_BY_ID[it.id] = it;
      added++;
    }
    return added;
  }

  /* ────────────────────────────────────────────────────────────────
     2) 메뉴 점수 · 검색
     ──────────────────────────────────────────────────────────────── */
  function fieldScore(text, q, weight) {
    var t = norm(text);
    if (!t) return 0;
    if (t === q) return 100 * weight;
    if (t.indexOf(q) === 0) return 84 * weight;
    if (t.indexOf(q) >= 0) return 66 * weight;
    if (isChosung(q)) {
      /* 초성은 '앞에서부터'만 맞춘다 — 엉뚱한 단어 가운데 글자까지 걸리지 않게(ㅅㄱ → 수급 상위) */
      var c = chosung(t);
      if (c === q) return 88 * weight;
      if (c.indexOf(q) === 0) return 62 * weight;
    }
    return 0;
  }
  function bestFieldScore(item, q) {
    var best = 0, field = '';
    var s;
    s = fieldScore(item.label, q, 1);
    if (s > best) { best = s; field = 'label'; }
    var al = item.alias || [];
    for (var i = 0; i < al.length; i++) {
      s = fieldScore(al[i], q, 0.94);
      if (s > best) { best = s; field = 'alias'; }
    }
    if (item.desc) {
      s = fieldScore(item.desc, q, 0.55);
      if (s > best) { best = s; field = 'desc'; }
    }
    return { score: Math.round(best), field: field };
  }
  function scoreItemMenu(item, tokens, joined) {
    var full = bestFieldScore(item, joined);
    if (tokens.length <= 1) return full;
    var sum = 0, all = true, firstField = '';
    for (var i = 0; i < tokens.length; i++) {
      var r = bestFieldScore(item, tokens[i]);
      if (!r.score) { all = false; break; }
      sum += r.score;
      if (!firstField) firstField = r.field;
    }
    if (!all) return { score: 0, field: '' };
    var avg = Math.round(sum / tokens.length) + 4;
    if (full.score >= avg) return full;
    return { score: avg, field: firstField };
  }
  /* matchMenu(q, opts) → [{ item, score, order, field }]
     · 빈 검색어: 전체(또는 opts.cat) 메뉴를 원래 순서로
     · 여러 단어: 모든 단어가 걸려야 하고, 통짜 구절 일치가 더 높다 */
  function matchMenu(q, opts) {
    opts = opts || {};
    var cat = opts.cat || 'all';
    var raw = String(q == null ? '' : q).trim();
    var list = [];
    for (var i = 0; i < MENU_INDEX.length; i++) {
      if (cat === 'all' || MENU_INDEX[i].cat === cat) list.push(MENU_INDEX[i]);
    }
    var out = [];
    if (!raw) {
      for (var j = 0; j < list.length; j++) out.push({ item: list[j], score: 0, order: j, field: '' });
      if (opts.limit && out.length > opts.limit) out = out.slice(0, opts.limit);
      return out;
    }
    var tokens = raw.toLowerCase().split(/\s+/).filter(Boolean);
    var joined = tokens.join('');
    for (var k = 0; k < list.length; k++) {
      var sc = scoreItemMenu(list[k], tokens, joined);
      if (sc.score > 0) out.push({ item: list[k], score: sc.score, order: k, field: sc.field });
    }
    out.sort(function (a, b) { return (b.score - a.score) || (a.order - b.order); });
    if (opts.limit && out.length > opts.limit) out = out.slice(0, opts.limit);
    return out;
  }

  /* 최근 찾은 메뉴 (id 배열) */
  function getMenuRecent() {
    var v = storeJson(STORE_MENU_RECENT, []);
    if (!Array.isArray(v)) return [];
    var out = [];
    for (var i = 0; i < v.length && out.length < MENU_RECENT_MAX; i++) {
      if (typeof v[i] === 'string' && hasOwn(MENU_BY_ID, v[i]) && out.indexOf(v[i]) < 0) out.push(v[i]);
    }
    return out;
  }
  function pushMenuRecent(id) {
    if (!id || !hasOwn(MENU_BY_ID, id)) return;
    var cur = getMenuRecent().filter(function (x) { return x !== id; });
    cur.unshift(id);
    storeSet(STORE_MENU_RECENT, JSON.stringify(cur.slice(0, MENU_RECENT_MAX)));
  }
  function clearMenuRecent() { storeSet(STORE_MENU_RECENT, '[]'); }

  /* ────────────────────────────────────────────────────────────────
     3) 종목 후보 정규화 · 통합 정렬 · 중복 제거
     ──────────────────────────────────────────────────────────────── */
  var SWITCH_GROUPS = [
    { id: 'all', label: '전체' },
    { id: 'kr', label: '국장' },
    { id: 'us', label: '미장' },
    { id: 'coin', label: '코인' },
    { id: 'macro', label: '지수/환율/원자재' }
  ];
  var GROUP_LABEL = { all: '전체', kr: '국장', us: '미장', coin: '코인', macro: '지수/환율/원자재' };
  var KIND_RANK = { catalog: 0, krx: 1, remote: 2 };

  function catalogGroups(it) {
    var cat = String(it.cat || ''), mk = String(it.mk || ''), src = String(it.src || ''), badge = String(it.badge || '');
    if (cat === 'coin') return ['coin'];
    if (cat === 'stk' || cat === 'etf' || cat === 'semi') {
      if (mk === 'KR' || mk === 'KRX' || src === 'nstk' || badge === 'KRX') return ['kr'];
      return ['us'];
    }
    if (cat === 'idx') {
      var krIdx = (src === 'nidx' || mk === 'KR' || badge === 'KRX');
      var usIdx = (mk === 'US' || badge === 'US');
      if (krIdx) return ['kr', 'macro'];
      if (usIdx) return ['us', 'macro'];
      return ['macro'];
    }
    if (cat === 'fut') {
      var g = ['macro'];
      if (src === 'cf_kis' || mk === 'KRX' || badge === 'KRX') g.unshift('kr');
      return g;
    }
    if (cat === 'fx' || cat === 'cmd' || cat === 'bond' || cat === 'ov24') return ['macro'];
    if (mk === 'KR' || mk === 'KRX' || badge === 'KRX') return ['kr'];
    if (mk === 'US') return ['us'];
    return ['macro'];
  }
  function remoteGroups(x) {
    if (x.kind === 'kr' || x.type === 'KRX') return ['kr'];
    var t = String(x.type || '').toUpperCase();
    if (t === 'CRYPTOCURRENCY') return ['coin'];
    if (t === 'INDEX' || t === 'CURRENCY' || t === 'FUTURE') return ['macro'];
    return ['us'];
  }
  function badgeClassOf(groups, cat) {
    if (cat === 'coin' || (groups && groups.indexOf('coin') >= 0)) return 'coin';
    if (groups && groups[0] === 'kr') return 'kr';
    if (groups && groups[0] === 'us') return 'us';
    return 'macro';
  }
  /* 배지 글자로 색을 정한다 — '지수'가 '미장'(파랑)과 섞이지 않게 지수·선물·환율·원자재·채권은 청록(macro) */
  function badgeClsFor(badgeTxt, groups, cat) {
    if (badgeTxt === '지수' || badgeTxt === '선물' || badgeTxt === '환율' || badgeTxt === '원자재' || badgeTxt === '채권' || badgeTxt === '24H') return 'macro';
    if (badgeTxt === '코인') return 'coin';
    if (badgeTxt === '국장' || badgeTxt === 'ETF') return 'kr';
    if (badgeTxt === '미장') return 'us';
    return badgeClassOf(groups, cat);
  }
  function badgeForCatalog(it, groups) {
    var cat = String(it.cat || ''), mk = String(it.mk || ''), src = String(it.src || '');
    if (cat === 'coin') return '코인';
    if (cat === 'etf') return 'ETF';
    if (cat === 'idx') return '지수';
    if (cat === 'fut') return '선물';
    if (cat === 'fx') return '환율';
    if (cat === 'cmd') return '원자재';
    if (cat === 'bond') return '채권';
    if (cat === 'ov24') return '24H';
    if (cat === 'stk' || cat === 'semi') return (mk === 'KR' || src === 'nstk') ? '국장' : '미장';
    if (groups && groups[0] === 'kr') return '국장';
    if (groups && groups[0] === 'us') return '미장';
    if (groups && groups[0] === 'coin') return '코인';
    return '지수';
  }
  function normalizeCatalogItem(it) {
    if (!it || typeof it !== 'object') return null;
    if (it.__mlos && it.groups) return it;
    var cat = String(it.cat || ''), mk = String(it.mk || ''), src = String(it.src || '');
    var name = it.ko || (it.listName && it.listName.ko) || it.en || it.tk || it.id || '';
    var sym = String(it.tk != null ? it.tk : (it.key != null ? it.key : (it.id != null ? it.id : '')));
    var groups = catalogGroups(it);
    var badgeTxt = badgeForCatalog(it, groups);
    var subParts = [];
    if (badgeTxt) subParts.push(badgeTxt);
    if (sym && String(sym).toUpperCase() !== String(name).toUpperCase()) subParts.push(sym);
    return {
      __mlos: true, kind: 'catalog', id: String(it.id == null ? '' : it.id),
      key: it.key == null ? sym : String(it.key), sym: sym, name: String(name), en: String(it.en || ''),
      sub: subParts.join(' · '), badge: badgeTxt, badgeCls: badgeClsFor(badgeTxt, groups, cat),
      groups: groups, cat: cat, mk: mk, src: src,
      al: Array.isArray(it.al) ? it.al.slice() : [], raw: it
    };
  }
  function normalizeKrxRow(r) {
    if (!r || typeof r !== 'object') return null;
    var code = String(r.code == null ? '' : r.code);
    var name = String(r.name == null ? code : r.name);
    var mk = String(r.mk || '');
    var mkLb = mk === 'KS' ? '코스피' : (mk === 'KQ' ? '코스닥' : (mk === 'ETF' ? 'ETF' : (mk || '국장')));
    return {
      __mlos: true, kind: 'krx', id: 'kx:' + code, key: code, sym: code, name: name, en: '',
      sub: mkLb + ' · ' + code, badge: '국장', badgeCls: 'kr', groups: ['kr'],
      cat: 'stk', mk: 'KR', src: 'nstk', al: [], raw: r
    };
  }
  function normalizeRemoteItem(x) {
    if (!x || typeof x !== 'object') return null;
    if (x.__mlos && x.groups) return x;
    var sym = String(x.sym == null ? '' : x.sym);
    var name = String(x.name == null ? sym : x.name);
    var type = String(x.type || '');
    var rkind = String(x.kind || '');
    var groups = remoteGroups(x);
    var tU = type.toUpperCase();
    var badgeTxt = (rkind === 'kr' || tU === 'KRX') ? '국장'
      : tU === 'CRYPTOCURRENCY' ? '코인'
        : tU === 'INDEX' ? '지수'
          : tU === 'FUTURE' ? '선물'
            : tU === 'CURRENCY' ? '환율'
              : tU === 'ETF' ? 'ETF' : '미장';
    var sub = [x.disp, x.nat].filter(Boolean).join(' · ') || sym;
    return {
      __mlos: true, kind: 'remote', id: '', key: sym, sym: sym, name: name, en: '',
      sub: String(sub), badge: badgeTxt, badgeCls: badgeClsFor(badgeTxt, groups, ''), groups: groups,
      cat: '', mk: '', src: '', al: [], disp: String(x.disp || ''), type: type, rkind: rkind, raw: x
    };
  }
  function normalizeAuto(x) {
    if (!x || typeof x !== 'object') return null;
    if (x.__mlos && x.groups && x.kind) return x;
    if (x.cat && x.id != null && (x.ko != null || x.en != null || x.name != null) && x.mk !== undefined) return normalizeCatalogItem(x);
    if (x.code != null && x.name != null && x.mk !== undefined) return normalizeKrxRow(x);
    if (x.sym != null) return normalizeRemoteItem(x);
    return null;
  }
  function slimCandidate(c) {
    return {
      kind: c.kind, id: c.id || '', key: c.key == null ? '' : String(c.key), sym: c.sym || '',
      name: c.name || '', en: c.en || '', sub: c.sub || '', badge: c.badge || '',
      badgeCls: c.badgeCls || '', groups: (c.groups || []).slice(0, 3), al: (c.al || []).slice(0, 6),
      disp: c.disp || '', type: c.type || '', rkind: c.rkind || ''
    };
  }
  function rehydrateCandidate(o) {
    if (!o || typeof o !== 'object' || !o.kind) return null;
    var groups = Array.isArray(o.groups) && o.groups.length ? o.groups.slice(0, 3) : ['macro'];
    return {
      __mlos: true, kind: o.kind, id: String(o.id || ''), key: String(o.key || ''), sym: String(o.sym || ''),
      name: String(o.name || o.sym || ''), en: String(o.en || ''), sub: String(o.sub || ''),
      badge: String(o.badge || ''), badgeCls: String(o.badgeCls || badgeClassOf(groups, '')),
      groups: groups, cat: '', mk: '', src: '', al: Array.isArray(o.al) ? o.al.slice(0, 6) : [],
      disp: String(o.disp || ''), type: String(o.type || ''), rkind: String(o.rkind || ''), raw: null
    };
  }

  function scoreSymbol(q, c) {
    if (!c) return 0;
    var nq = norm(q);
    if (!nq) return 0;
    var keys = [norm(c.sym), norm(c.key), norm(c.name), norm(c.en)].filter(Boolean);
    var best = 0, i;
    for (i = 0; i < keys.length; i++) { if (keys[i] === nq) { best = 100; break; } }
    if (!best) { for (i = 0; i < keys.length; i++) { if (keys[i].indexOf(nq) === 0) { best = 82; break; } } }
    if (!best) { for (i = 0; i < keys.length; i++) { if (keys[i].indexOf(nq) >= 0) { best = 64; break; } } }
    if (!best && isChosung(nq)) {
      var cho = chosung(String(c.name || ''));
      if (cho.indexOf(nq) === 0) best = 70;
      else if (cho.indexOf(nq) >= 0) best = 52;
    }
    if (!best) {
      var al = c.al || [];
      for (i = 0; i < al.length; i++) {
        var a = norm(al[i]);
        if (!a) continue;
        if (a === nq) { best = 92; break; }
        if (a.indexOf(nq) === 0) { if (76 > best) best = 76; }
        else if (a.indexOf(nq) >= 0) { if (58 > best) best = 58; }
      }
    }
    return best;
  }
  function dedupeKeys(c) {
    var ks = [], i;
    function add(v) { var n = norm(v); if (n && n.length >= 2 && ks.indexOf(n) < 0) ks.push(n); }
    add(c.sym); add(c.key); add(c.name); add(c.en);
    return ks;
  }
  function filterGroup(list, group) {
    if (!group || group === 'all') return (list || []).slice();
    var out = [];
    for (var i = 0; i < (list || []).length; i++) {
      var g = list[i] && list[i].groups;
      if (g && g.indexOf(group) >= 0) out.push(list[i]);
    }
    return out;
  }
  /* 세 목록(카탈로그 → 국내 종목코드 → 원격)을 합쳐 점수순 정렬 + 같은 종목 1개만 */
  function mergeResults(q, catalog, krx, remote) {
    var all = [], i;
    function push(list) { if (!Array.isArray(list)) return; for (var j = 0; j < list.length; j++) { var c = normalizeAuto(list[j]); if (c) all.push(c); } }
    push(catalog); push(krx); push(remote);
    var qq = String(q == null ? '' : q).trim();
    var items = [];
    for (i = 0; i < all.length; i++) {
      var sc = qq ? scoreSymbol(qq, all[i]) : 0;
      /* 들어온 목록(searchCatalog·searchKrx·remoteSearch)은 이미 주입된 쪽에서 걸러 온 결과다.
         (예: 한글 '팔란티어' → 야후 영문 Palantir) 점수가 0이어도 버리지 않고 맨 뒤에 둔다. */
      if (qq && !sc) sc = 1;
      items.push({ c: all[i], ord: i, score: sc });
    }
    items.sort(function (a, b) {
      if (b.score !== a.score) return b.score - a.score;
      var ka = hasOwn(KIND_RANK, a.c.kind) ? KIND_RANK[a.c.kind] : 9;
      var kb = hasOwn(KIND_RANK, b.c.kind) ? KIND_RANK[b.c.kind] : 9;
      if (ka !== kb) return ka - kb;
      return a.ord - b.ord;
    });
    var out = [], seen = {};
    for (i = 0; i < items.length; i++) {
      var c2 = items[i].c;
      var ks = dedupeKeys(c2);
      var dup = false;
      for (var k = 0; k < ks.length; k++) { if (seen[ks[k]]) { dup = true; break; } }
      if (dup) continue;
      for (var m = 0; m < ks.length; m++) seen[ks[m]] = 1;
      out.push(c2);
      if (out.length >= SYM_RESULT_MAX) break;
    }
    return out;
  }
  function isCurrentCandidate(c, curIds) { return false; }
  function candIsCurrent(c, curIds) {
    if (!c || !curIds) return false;
    var ks = [c.id, c.sym, c.key];
    for (var i = 0; i < ks.length; i++) {
      if (ks[i] && curIds[String(ks[i]).toLowerCase()]) return true;
    }
    return false;
  }
  function listHasCand(list, c) {
    for (var i = 0; i < list.length; i++) {
      var x = list[i];
      if ((c.id && x.id === c.id) || (c.sym && x.sym && String(c.sym).toUpperCase() === String(x.sym).toUpperCase())) return true;
    }
    return false;
  }

  /* 최근 본 종목 (스위처 전용 — 앱의 검색 기록와 따로) */
  function getRecentSymbols() {
    var v = storeJson(STORE_SYM_RECENT, []);
    if (!Array.isArray(v)) return [];
    var out = [];
    for (var i = 0; i < v.length && out.length < SYM_RECENT_MAX; i++) {
      var c = rehydrateCandidate(v[i]);
      if (c) out.push(c);
    }
    return out;
  }
  function recordRecentSymbol(c) {
    if (!c) return;
    var s = slimCandidate(c);
    var key = (s.id || '') + '|' + (s.sym || '');
    var cur = getRecentSymbols().filter(function (x) { return ((x.id || '') + '|' + (x.sym || '')) !== key; });
    cur.unshift(rehydrateCandidate(s));
    var out = [];
    for (var i = 0; i < cur.length && out.length < SYM_RECENT_MAX; i++) if (cur[i]) out.push(slimCandidate(cur[i]));
    storeSet(STORE_SYM_RECENT, JSON.stringify(out));
  }
  function clearRecentSymbols() { storeSet(STORE_SYM_RECENT, '[]'); }

  /* ────────────────────────────────────────────────────────────────
     4) CSS (딱 1번 주입 · 전부 .mlos- 접두사로 격리)
     ──────────────────────────────────────────────────────────────── */
  var CSS_TEXT = [
    '#mlos-ov{position:fixed;inset:0;z-index:' + Z_INDEX + ';display:flex;justify-content:center;align-items:flex-start;padding:8vh 16px 18px;box-sizing:border-box;font-family:"Pretendard Variable","Pretendard",-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif;color:#eef2f9;text-align:left;-webkit-tap-highlight-color:transparent}',
    '#mlos-ov *,#mlos-ov *::before,#mlos-ov *::after{box-sizing:border-box}',
    '#mlos-ov button{cursor:pointer;background:none;border:0;color:inherit;font-family:inherit;font-size:inherit;line-height:inherit;margin:0;padding:0;appearance:none;-webkit-appearance:none;-webkit-tap-highlight-color:transparent}',
    '#mlos-ov .mlos-bd{position:absolute;inset:0;background:rgba(3,6,13,.70);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);animation:mlos-fade .16s ease-out both}',
    '#mlos-ov .mlos-panel{position:relative;display:flex;flex-direction:column;width:100%;max-width:620px;max-height:82vh;max-height:82dvh;background:#0b1220;border:1px solid rgba(212,175,95,.30);border-radius:18px;box-shadow:0 24px 70px rgba(0,0,0,.65);overflow:hidden;animation:mlos-pop .18s cubic-bezier(.2,.9,.25,1) both}',
    '#mlos-ov .mlos-panel::before{content:"";position:absolute;left:0;right:0;top:0;height:2px;background:linear-gradient(90deg,transparent,rgba(212,175,95,.9) 35%,rgba(212,175,95,.9) 65%,transparent);pointer-events:none;z-index:3}',
    '#mlos-ov .mlos-hd{display:flex;align-items:center;gap:8px;padding:12px 12px 8px;flex:0 0 auto}',
    '#mlos-ov .mlos-hd-sym{align-items:flex-start;padding-bottom:4px}',
    '#mlos-ov .mlos-hd-in{padding-top:2px;padding-bottom:8px}',
    '#mlos-ov .mlos-titlewrap{flex:1;min-width:0}',
    '#mlos-ov .mlos-title{display:flex;align-items:center;gap:6px;font-size:15px;font-weight:800;letter-spacing:-.2px;color:#eef2f9;line-height:1.3}',
    '#mlos-ov .mlos-title-sub{font-style:normal;font-size:10px;font-weight:700;color:#d4af5f;border:1px solid rgba(212,175,95,.42);border-radius:999px;padding:1px 7px;white-space:nowrap}',
    '#mlos-ov .mlos-curtext{margin-top:3px;font-size:11.5px;color:#8ea0b8;line-height:1.4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '#mlos-ov .mlos-curtext b{color:#f3d58b;font-weight:700}',
    '#mlos-ov .mlos-pending{margin-top:3px;font-size:11.5px;font-weight:600;color:#f3d58b;line-height:1.4}',
    '#mlos-ov .mlos-search{flex:1;min-width:0;display:flex;align-items:center;gap:8px;height:48px;padding:0 8px 0 12px;background:#101a2c;border:1px solid rgba(212,175,95,.30);border-radius:13px}',
    '#mlos-ov .mlos-search:focus-within{border-color:rgba(212,175,95,.75);box-shadow:0 0 0 3px rgba(212,175,95,.12)}',
    '#mlos-ov .mlos-search svg{flex:0 0 auto;color:#d4af5f}',
    '#mlos-ov .mlos-input{flex:1;min-width:0;width:100%;height:44px;border:0;outline:0;background:transparent;color:#eef2f9;font-size:15px;font-weight:600;line-height:1.2;padding:0;margin:0;box-shadow:none;-webkit-appearance:none;appearance:none}',
    '#mlos-ov .mlos-input::placeholder{color:#6f7f95;font-weight:500}',
    '#mlos-ov .mlos-input::-webkit-search-cancel-button,#mlos-ov .mlos-input::-webkit-search-decoration{-webkit-appearance:none;display:none}',
    '#mlos-ov .mlos-clr{flex:0 0 auto;width:32px;height:32px;border-radius:50%;background:#1a2436;color:#a9b6c9;font-size:12px;font-weight:700;display:inline-flex;align-items:center;justify-content:center}',
    '#mlos-ov .mlos-clr[hidden]{display:none}',
    '#mlos-ov .mlos-x{flex:0 0 auto;height:40px;min-width:44px;padding:0 11px;border-radius:12px;background:#101a2c;border:1px solid rgba(255,255,255,.09);color:#a9b6c9;font-size:12.5px;font-weight:800;letter-spacing:-.2px;display:inline-flex;align-items:center;justify-content:center;white-space:nowrap}',
    '#mlos-ov .mlos-x:active{background:#1a2436}',
    '#mlos-ov .mlos-chips{flex:0 0 auto;display:flex;gap:6px;padding:2px 12px 10px;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch}',
    '#mlos-ov .mlos-chips::-webkit-scrollbar{display:none}',
    '#mlos-ov .mlos-chip{flex:0 0 auto;height:32px;padding:0 13px;border-radius:999px;border:1px solid rgba(255,255,255,.10);background:#101a2c;color:#a9b6c9;font-size:12.5px;font-weight:700;white-space:nowrap;display:inline-flex;align-items:center;justify-content:center}',
    '#mlos-ov .mlos-chip.on{background:rgba(212,175,95,.16);border-color:rgba(212,175,95,.65);color:#f3d58b}',
    '#mlos-ov .mlos-list{flex:1 1 auto;min-height:96px;overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:0 8px 8px}',
    '#mlos-ov .mlos-list::-webkit-scrollbar{width:8px}',
    '#mlos-ov .mlos-list::-webkit-scrollbar-thumb{background:rgba(212,175,95,.25);border-radius:8px}',
    '#mlos-ov .mlos-sec{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:10px 10px 6px;font-size:11px;font-weight:800;color:#7d8da5;letter-spacing:.3px;line-height:1.3}',
    '#mlos-ov .mlos-cnt{display:inline-flex;align-items:center;gap:5px;font-size:10.5px;font-weight:700;color:#6f7f95;letter-spacing:0}',
    '#mlos-ov .mlos-item{display:flex;align-items:center;gap:10px;width:100%;min-height:50px;padding:7px 10px;border-radius:12px;background:transparent;color:#eef2f9;text-align:left}',
    '#mlos-ov .mlos-item:hover,#mlos-ov .mlos-item.on{background:rgba(212,175,95,.11);box-shadow:inset 3px 0 0 #d4af5f}',
    '#mlos-ov .mlos-item:focus-visible,#mlos-ov .mlos-tile:focus-visible,#mlos-ov .mlos-chip:focus-visible,#mlos-ov .mlos-x:focus-visible,#mlos-ov .mlos-emptybtn:focus-visible{outline:2px solid #d4af5f;outline-offset:-2px}',
    '#mlos-ov .mlos-ic{flex:0 0 auto;width:34px;height:34px;border-radius:10px;background:#131e33;border:1px solid rgba(255,255,255,.06);display:inline-flex;align-items:center;justify-content:center;font-size:17px;line-height:1}',
    '#mlos-ov .mlos-mid{flex:1;min-width:0;display:flex;flex-direction:column;gap:1px}',
    '#mlos-ov .mlos-lb{display:block;font-size:14px;font-weight:700;letter-spacing:-.2px;color:#eef2f9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.35}',
    '#mlos-ov .mlos-sub{display:block;font-size:11px;color:#7d8da5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.4}',
    '#mlos-ov .mlos-sym{font-size:11px;font-weight:700;color:#8ea0b8;letter-spacing:.2px;margin-left:3px}',
    '#mlos-ov .mlos-tag{flex:0 0 auto;font-size:9.5px;font-weight:700;color:#8ea0b8;border:1px solid rgba(255,255,255,.09);border-radius:6px;padding:2px 6px;white-space:nowrap;line-height:1.3}',
    '#mlos-ov .mlos-go{flex:0 0 auto;color:#d4af5f;font-size:13px;font-weight:800;opacity:.35;width:14px;text-align:center}',
    '#mlos-ov .mlos-item.on .mlos-go{opacity:1}',
    '#mlos-ov .mlos-item mark{background:rgba(212,175,95,.26);color:#f6dc9e;border-radius:3px;padding:0 1px}',
    '#mlos-ov .mlos-badge{flex:0 0 auto;font-size:9.5px;font-weight:800;padding:2px 6px;border-radius:6px;border:1px solid transparent;line-height:1.3;white-space:nowrap}',
    '#mlos-ov .mlos-badge.kr{color:#ff8a96;background:rgba(246,70,93,.14);border-color:rgba(246,70,93,.36)}',
    '#mlos-ov .mlos-badge.us{color:#8ab6ff;background:rgba(47,124,246,.14);border-color:rgba(47,124,246,.36)}',
    '#mlos-ov .mlos-badge.coin{color:#f3d58b;background:rgba(212,175,95,.15);border-color:rgba(212,175,95,.42)}',
    '#mlos-ov .mlos-badge.macro{color:#9fd0c8;background:rgba(64,160,148,.14);border-color:rgba(64,160,148,.36)}',
    '#mlos-ov .mlos-tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;padding:0 8px 6px}',
    '#mlos-ov .mlos-tile{display:flex;flex-direction:column;align-items:flex-start;justify-content:center;gap:4px;min-height:58px;padding:9px 10px;border-radius:13px;border:1px solid rgba(255,255,255,.07);background:#101a2c;color:#eef2f9;text-align:left;width:100%}',
    '#mlos-ov .mlos-tile:hover,#mlos-ov .mlos-tile.on{border-color:rgba(212,175,95,.62);background:rgba(212,175,95,.10)}',
    '#mlos-ov .mlos-tile-nm{display:block;max-width:100%;font-size:13px;font-weight:800;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.3}',
    '#mlos-ov .mlos-tile-mt{display:flex;align-items:center;gap:5px;min-width:0}',
    '#mlos-ov .mlos-tile-sym{font-size:10.5px;font-weight:700;color:#8597ae;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '#mlos-ov .mlos-idle-hint{padding:8px 14px 6px;font-size:11px;color:#6f7f95;line-height:1.55}',
    '#mlos-ov .mlos-idle-hint b{color:#b9c5d6;font-weight:700}',
    '#mlos-ov .mlos-loadrow{display:flex;align-items:center;gap:6px;padding:10px 14px 8px;font-size:12px;color:#8ea0b8;line-height:1.4}',
    '#mlos-ov .mlos-loadbig{justify-content:center;padding:26px 14px}',
    '#mlos-ov .mlos-spin{display:inline-block;width:12px;height:12px;border:2px solid rgba(212,175,95,.25);border-top-color:#d4af5f;border-radius:50%;animation:mlos-spin .8s linear infinite;flex:0 0 auto}',
    '#mlos-ov .mlos-empty{padding:26px 18px 26px;text-align:center;color:#8ea0b8;font-size:13px;line-height:1.65}',
    '#mlos-ov .mlos-empty-t b{color:#eef2f9}',
    '#mlos-ov .mlos-empty .q{color:#f3d58b}',
    '#mlos-ov .mlos-emptyactions{display:flex;flex-direction:column;align-items:center;gap:8px;margin:14px 0 4px}',
    '#mlos-ov .mlos-emptybtn{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:42px;padding:0 15px;border-radius:12px;border:1px solid rgba(212,175,95,.55);background:rgba(212,175,95,.10);color:#f3d58b;font-size:13px;font-weight:700;max-width:100%}',
    '#mlos-ov .mlos-empty-hint{margin-top:10px;font-size:11.5px;color:#6f7f95;line-height:1.55}',
    '#mlos-ov .mlos-empty-hint b{color:#b9c5d6}',
    '#mlos-ov .mlos-ft{flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 14px 9px;border-top:1px solid rgba(255,255,255,.06);background:#0a101c;font-size:10.5px;color:#6f7f95;line-height:1.3}',
    '#mlos-ov .mlos-kbds{display:inline-flex;align-items:center;gap:4px;white-space:nowrap}',
    '#mlos-ov .mlos-kbds kbd{font:inherit;font-size:10px;font-weight:700;color:#b6c2d4;background:#131e33;border:1px solid rgba(255,255,255,.10);border-radius:5px;padding:2px 5px;line-height:1.2}',
    '#mlos-ov .mlos-kbds em{font-style:normal;margin-right:4px}',
    '@keyframes mlos-fade{from{opacity:0}to{opacity:1}}',
    '@keyframes mlos-pop{from{opacity:0;transform:translateY(10px) scale(.985)}to{opacity:1;transform:none}}',
    '@keyframes mlos-up{from{opacity:.6;transform:translateY(26px)}to{opacity:1;transform:none}}',
    '@keyframes mlos-spin{to{transform:rotate(360deg)}}',
    '@media (max-width:640px){',
    '  #mlos-ov.mlos-menu,#mlos-ov.mlos-sym{align-items:flex-end;padding:0}',
    '  #mlos-ov .mlos-panel{max-width:none;width:100%;max-height:88vh;max-height:88dvh;border-radius:20px 20px 0 0;border-left:0;border-right:0;border-bottom:0;animation:mlos-up .22s cubic-bezier(.2,.9,.25,1) both}',
    '  #mlos-ov .mlos-ft{padding-bottom:calc(9px + env(safe-area-inset-bottom));justify-content:center}',
    '  #mlos-ov .mlos-kbds{display:none}',
    '  #mlos-ov .mlos-item{min-height:54px}',
    '  #mlos-ov .mlos-tile{min-height:62px}',
    '  #mlos-ov .mlos-input{font-size:16px}',
    '  #mlos-ov .mlos-hd{padding-top:14px}',
    '  #mlos-ov .mlos-chips{flex-wrap:wrap;overflow-x:visible;row-gap:6px}',
    '}',
    '/* ── 통합(integration_guide)용 보조 스타일 ── */',
    '/* ① 헤더 #menuSearchBtn 은 PC(≥1024px)에서만 — 모바일 헤더에서 브랜드명이 밀리지 않게 */',
    '@media (max-width:1023px){ #menuSearchBtn{ display:none !important; } }',
    '/* ② #view-search 검색창 아래 · ☰ 전체메뉴 맨 위 “메뉴·기능 검색” 진입 버튼 */',
    '.mlos-svbar{display:flex;justify-content:flex-start;margin-top:8px}',
    '.mlos-svbtn{display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 12px;border-radius:999px;border:1px solid rgba(212,175,95,.55);background:rgba(212,175,95,.10);color:var(--tx,#eef2f9);font-size:12px;font-weight:700;font-family:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}',
    '.mlos-svbtn b{font-weight:800;color:var(--gold,#d4af5f)}',
    '.mlos-svbtn em{font-style:normal;font-size:11px;font-weight:600;color:var(--tx-3,#7b8799)}',
    '.mlos-svbtn:active{transform:scale(.98)}',
    '.mlmenu .mlos-drawer-search{border-color:rgba(212,175,95,.38);background:rgba(212,175,95,.08);margin-bottom:6px}',
    '.mlmenu .mlos-drawer-search i{color:var(--gold,#f0b90b)}',
    '.mlmenu .mlos-drawer-search em{color:var(--gold,#f0b90b);font-weight:700}',
    '/* ③ 차트 시트 헤더(.d-name) 옆에 주입되는 돋보기 버튼 */',
    '.mlos-symsw{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;margin-left:2px;padding:0;border-radius:9px;border:1px solid rgba(212,175,95,.45);background:rgba(212,175,95,.10);color:#d4af5f;cursor:pointer;vertical-align:middle;-webkit-tap-highlight-color:transparent}',
    '.mlos-symsw:active{transform:scale(.95);background:rgba(212,175,95,.2)}',
    '.mlos-symsw:focus-visible{outline:2px solid #d4af5f;outline-offset:1px}',
    '.mlos-symsw svg{display:block}'
  ].join('\n');

  function ensureCss() {
    var d = doc();
    if (!d) return false;
    if (d.getElementById && d.getElementById(CSS_ID)) return true;
    var st = d.createElement('style');
    st.id = CSS_ID;
    st.textContent = CSS_TEXT;
    var host = d.head || d.documentElement || d.body;
    if (host) host.appendChild(st);
    return true;
  }

  /* ────────────────────────────────────────────────────────────────
     5) 공용 오버레이 골격 · 스크롤 잠금 · 전역 키 처리
     ──────────────────────────────────────────────────────────────── */
  var scrollLocked = false, scrollPrevOverflow = '';
  function lockScroll() {
    var d = doc();
    if (!d || !d.body) return;
    if (!scrollLocked) {
      scrollLocked = true;
      scrollPrevOverflow = (d.body.style && d.body.style.overflow) || '';
      d.body.style.overflow = 'hidden';
    }
  }
  function unlockScroll() {
    if (MS.open || SS.open) return;
    var d = doc();
    if (!d || !d.body) return;
    if (scrollLocked) {
      scrollLocked = false;
      d.body.style.overflow = scrollPrevOverflow || '';
    }
  }
  var globalKeyOn = false;
  function attachGlobalKey() {
    var d = doc();
    if (!d || globalKeyOn) return;
    d.addEventListener('keydown', onGlobalKey, true);
    globalKeyOn = true;
  }
  function detachGlobalKey() {
    if (MS.open || SS.open) return;
    var d = doc();
    if (d && globalKeyOn) {
      d.removeEventListener('keydown', onGlobalKey, true);
      globalKeyOn = false;
    }
  }
  function onGlobalKey(e) {
    if (!e) return;
    var key = e.key;
    if (MS.open) {
      if (key === 'Escape' || key === 'Esc') { stopEv(e); closeMenuSearch(); return; }
      if (key === 'ArrowDown') { stopEv(e); moveMenuActive(1); return; }
      if (key === 'ArrowUp') { stopEv(e); moveMenuActive(-1); return; }
      if (key === 'Enter') { var ok = pickMenu(MS.active); if (ok !== false) stopEv(e); return; }
      if (key === 'Tab') return;
      return;
    }
    if (SS.open) {
      if (key === 'Escape' || key === 'Esc') { stopEv(e); closeChartSymbolSwitcher(); return; }
      if (key === 'ArrowDown') { stopEv(e); moveSymActive(1); return; }
      if (key === 'ArrowUp') { stopEv(e); moveSymActive(-1); return; }
      if (key === 'Enter') { var ok2 = pickSym(SS.active); if (ok2 !== false) stopEv(e); return; }
      if (key === 'Tab') return;
    }
  }

  function buildOverlay(mode, cfg) {
    ensureCss();
    var d = doc();
    var prev = d.getElementById('mlos-ov');
    if (prev) removeNode(prev);
    var ov = d.createElement('div');
    ov.id = 'mlos-ov';
    ov.className = 'mlos-ov mlos-' + mode;
    ov.setAttribute('role', 'dialog');
    ov.setAttribute('aria-modal', 'true');
    ov.setAttribute('aria-label', cfg.aria || '검색');

    var chipList = (mode === 'menu') ? MENU_CATS : SWITCH_GROUPS;
    var chips = '';
    for (var i = 0; i < chipList.length; i++) {
      chips += '<button type="button" class="mlos-chip" role="tab" data-cat="' + escAttr(chipList[i].id) + '" aria-pressed="false">' + escHtml(chipList[i].label) + '</button>';
    }
    var magSvg = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false"><circle cx="11" cy="11" r="6.5"/><path d="M16.1 16.1l4.6 4.6"/></svg>';
    var inputHtml = '<input class="mlos-input" id="mlosInput" type="search" role="combobox" aria-expanded="true" aria-controls="mlosList" aria-autocomplete="list" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" placeholder="' + escAttr(cfg.placeholder || '검색') + '">';
    var headHtml;
    if (mode === 'menu') {
      headHtml =
        '<div class="mlos-hd"><div class="mlos-search">' + magSvg + inputHtml +
        '<button type="button" class="mlos-clr" aria-label="지우기" title="지우기" hidden>✕</button></div>' +
        '<button type="button" class="mlos-x" aria-label="닫기" title="닫기">닫기</button></div>' +
        '<div class="mlos-chips" role="tablist" aria-label="메뉴 분류">' + chips + '</div>';
    } else {
      headHtml =
        '<div class="mlos-hd mlos-hd-sym"><div class="mlos-titlewrap">' +
        '<div class="mlos-title"><span aria-hidden="true">🔍</span> ' + escHtml(cfg.title || '종목 바로 바꾸기') + '<em class="mlos-title-sub">차트만 쏙 교체</em></div>' +
        '<div class="mlos-curtext" id="mlosCur">' + (cfg.curLabel ? '지금 보는 종목 · <b>' + escHtml(cfg.curLabel) + '</b>' : '국장·미장·코인·지수 구분 없이 찾아서 바로 바꿔요') + '</div>' +
        (cfg.pending ? '<div class="mlos-pending">' + escHtml(cfg.pending) + '</div>' : '') +
        '</div><button type="button" class="mlos-x" aria-label="닫기" title="닫기">닫기</button></div>' +
        '<div class="mlos-hd mlos-hd-in"><div class="mlos-search">' + magSvg + inputHtml +
        '<button type="button" class="mlos-clr" aria-label="지우기" title="지우기" hidden>✕</button></div></div>' +
        '<div class="mlos-chips" role="tablist" aria-label="시장 구분">' + chips + '</div>';
    }
    ov.innerHTML = '<div class="mlos-bd" aria-hidden="true"></div><div class="mlos-panel" role="document">' + headHtml +
      '<div class="mlos-list" id="mlosList" role="listbox" aria-label="' + escAttr(cfg.aria || '검색 결과') + '"></div>' +
      '<div class="mlos-ft"><span class="mlos-ft-brand">' + (mode === 'menu' ? '🔍 마켓라이브 메뉴·기능 검색' : '🔍 차트 종목 바로 바꾸기') + '</span>' +
      '<span class="mlos-kbds"><kbd>↑</kbd><kbd>↓</kbd> <em>이동</em> <kbd>Enter</kbd> <em>열기</em> <kbd>Esc</kbd> <em>닫기</em></span></div></div>';
    (d.body || d.documentElement).appendChild(ov);

    return {
      ov: ov,
      bd: ov.querySelector('.mlos-bd'),
      panel: ov.querySelector('.mlos-panel'),
      input: ov.querySelector('.mlos-input'),
      clr: ov.querySelector('.mlos-clr'),
      x: ov.querySelector('.mlos-x'),
      chips: ov.querySelector('.mlos-chips'),
      list: ov.querySelector('#mlosList'),
      ft: ov.querySelector('.mlos-ft')
    };
  }

  function syncActiveClass(listEl, sel, active) {
    if (!listEl) return;
    var items;
    try { items = listEl.querySelectorAll(sel); } catch (_) { items = []; }
    for (var i = 0; i < items.length; i++) {
      var on = (i === active);
      try { if (on) items[i].classList.add('on'); else items[i].classList.remove('on'); } catch (_) {}
      try { items[i].setAttribute('aria-selected', on ? 'true' : 'false'); } catch (_) {}
    }
  }
  function scrollActiveIntoView(listEl, idx) {
    if (!listEl) return;
    var el = null;
    try { el = listEl.querySelector('[data-idx="' + idx + '"]'); } catch (_) {}
    if (el && typeof el.scrollIntoView === 'function') {
      try { el.scrollIntoView({ block: 'nearest' }); } catch (_) {}
    }
  }
  function updateClearBtn(els) {
    if (!els || !els.clr || !els.input) return;
    var has = !!String(els.input.value || '').length;
    els.clr.hidden = !has;
  }

  /* ────────────────────────────────────────────────────────────────
     6) ① 메뉴·기능 검색
     ──────────────────────────────────────────────────────────────── */
  var MS = { open: false, q: '', cat: 'all', results: [], view: [], active: 0, els: null, opts: null, lastFocus: null };

  function openMenuSearch(opts) {
    opts = opts || {};
    if (!doc()) return null;
    if (MS.open) { if (MS.els && MS.els.input) focusInput(MS.els.input); return MS.els ? MS.els.ov : null; }
    if (SS.open) closeChartSymbolSwitcher();
    ensureCss();
    MS.opts = {
      onPick: typeof opts.onPick === 'function' ? opts.onPick : null,
      onSearchSymbol: typeof opts.onSearchSymbol === 'function' ? opts.onSearchSymbol : null
    };
    MS.q = String(opts.initialQuery || '');
    MS.cat = 'all';
    MS.active = 0;
    MS.lastFocus = doc().activeElement || null;
    var els = buildOverlay('menu', {
      aria: '메뉴·기능 검색',
      placeholder: '메뉴·기능 검색  (예: 청산맵, ㅊㅅㅁ, 김프)'
    });
    MS.els = els;
    MS.open = true;
    lockScroll();
    bindMenuEvents();
    syncMenuChips();
    els.input.value = MS.q;
    renderMenu();
    focusInput(els.input);
    return els.ov;
  }
  function closeMenuSearch() {
    if (!MS.open) return;
    MS.open = false;
    removeNode(MS.els && MS.els.ov);
    MS.els = null;
    detachGlobalKey();
    unlockScroll();
    var lf = MS.lastFocus; MS.lastFocus = null;
    if (lf && typeof lf.focus === 'function') { try { lf.focus({ preventScroll: true }); } catch (_) {} }
  }
  function isMenuSearchOpen() { return !!MS.open; }

  function bindMenuEvents() {
    var e = MS.els;
    e.input.addEventListener('input', function () { setMenuQuery(e.input.value); });
    e.clr.addEventListener('click', function () { e.input.value = ''; setMenuQuery(''); focusInput(e.input); });
    e.x.addEventListener('click', function () { closeMenuSearch(); });
    e.bd.addEventListener('click', function () { closeMenuSearch(); });
    e.chips.addEventListener('click', function (ev) {
      var b = ev && ev.target && ev.target.closest ? ev.target.closest('[data-cat]') : null;
      if (b) setMenuCat(b.getAttribute('data-cat'));
    });
    e.list.addEventListener('click', function (ev) { onMenuListClick(ev); });
    e.list.addEventListener('mousemove', function (ev) {
      var row = ev && ev.target && ev.target.closest ? ev.target.closest('[data-idx]') : null;
      if (!row) return;
      var i = Number(row.getAttribute('data-idx'));
      if (!isNaN(i) && i !== MS.active && MS.view[i]) { MS.active = i; syncActiveClass(e.list, '.mlos-item', i); }
    });
    attachGlobalKey();
  }
  function setMenuQuery(q) {
    MS.q = String(q == null ? '' : q);
    MS.active = 0;
    renderMenu();
  }
  function setMenuCat(cat) {
    if (!cat || MS.cat === cat) return;
    MS.cat = cat;
    MS.active = 0;
    syncMenuChips();
    renderMenu();
  }
  function syncMenuChips() {
    if (!MS.els || !MS.els.chips) return;
    var cs = MS.els.chips.querySelectorAll('.mlos-chip');
    for (var i = 0; i < cs.length; i++) {
      var on = cs[i].getAttribute('data-cat') === MS.cat;
      if (on) cs[i].classList.add('on'); else cs[i].classList.remove('on');
      cs[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
  }

  function menuRowHtml(it, idx, active, q) {
    var sub = it.desc ? '<span class="mlos-sub">' + escHtml(it.desc) + '</span>' : '';
    return '<button type="button" class="mlos-item' + (active ? ' on' : '') + '" role="option" id="mlos-mo-' + idx + '" data-idx="' + idx + '" aria-selected="' + (active ? 'true' : 'false') + '">' +
      '<span class="mlos-ic" aria-hidden="true">' + escHtml(it.icon || '•') + '</span>' +
      '<span class="mlos-mid"><span class="mlos-lb">' + hlText(it.label, q) + '</span>' + sub + '</span>' +
      '<span class="mlos-tag">' + escHtml(CAT_LABEL[it.cat] || '') + '</span>' +
      '<span class="mlos-go" aria-hidden="true">↵</span></button>';
  }
  function menuEmptyHtml(q, cat) {
    var s = '<div class="mlos-empty">';
    s += '<div class="mlos-empty-t">‘<b class="q">' + escHtml(q) + '</b>’에 맞는 <b>메뉴·기능</b>이 없어요.</div>';
    s += '<div class="mlos-emptyactions">';
    s += '<button type="button" class="mlos-emptybtn" data-mlos-act="symbol-search">🔍 종목 검색에서 ‘' + escHtml(q) + '’ 찾기</button>';
    if (cat !== 'all') s += '<button type="button" class="mlos-emptybtn" data-mlos-act="cat-all">전체 메뉴에서 다시 찾기</button>';
    s += '</div>';
    s += '<div class="mlos-empty-hint">메뉴 이름이나 초성으로 다시 찾아보세요. 예: <b>ㅊㅅㅁ</b> → 청산맵</div>';
    s += '</div>';
    return s;
  }

  function renderMenu() {
    if (!MS.open || !MS.els) return;
    var q = MS.q, cat = MS.cat, trimmed = String(q).trim();
    var res = matchMenu(q, { cat: cat });
    MS.results = res;
    var html = '', view = [], i;
    if (!trimmed) {
      var recIds = getMenuRecent();
      var recItems = [];
      for (i = 0; i < recIds.length; i++) {
        var it0 = MENU_BY_ID[recIds[i]];
        if (it0 && (cat === 'all' || it0.cat === cat)) recItems.push(it0);
      }
      if (recItems.length) {
        html += '<div class="mlos-sec"><span>🕘 최근 찾은 메뉴</span></div>';
        for (i = 0; i < recItems.length; i++) {
          var idx0 = view.length; view.push({ item: recItems[i], score: 0 });
          html += menuRowHtml(recItems[i], idx0, idx0 === MS.active, '');
        }
      }
      for (var c = 1; c < MENU_CATS.length; c++) {
        var cid = MENU_CATS[c].id;
        if (cat !== 'all' && cat !== cid) continue;
        var arr = [];
        for (i = 0; i < res.length; i++) if (res[i].item.cat === cid) arr.push(res[i].item);
        if (!arr.length) continue;
        html += '<div class="mlos-sec"><span>' + escHtml(MENU_CATS[c].label) + '</span><span class="mlos-cnt">' + arr.length + '</span></div>';
        for (i = 0; i < arr.length; i++) {
          var idx1 = view.length; view.push({ item: arr[i], score: 0 });
          html += menuRowHtml(arr[i], idx1, idx1 === MS.active, '');
        }
      }
    } else if (res.length) {
      html += '<div class="mlos-sec"><span>검색 결과</span><span class="mlos-cnt">' + res.length + '개</span></div>';
      for (i = 0; i < res.length; i++) {
        view.push(res[i]);
        html += menuRowHtml(res[i].item, i, i === MS.active, trimmed);
      }
    } else {
      html = menuEmptyHtml(trimmed, cat);
    }
    MS.view = view;
    if (MS.active >= view.length) MS.active = view.length ? view.length - 1 : 0;
    if (MS.active < 0) MS.active = 0;
    MS.els.list.innerHTML = html || '';
    syncActiveClass(MS.els.list, '.mlos-item', MS.active);
    MS.els.list.scrollTop = 0;
    updateClearBtn(MS.els);
  }
  function moveMenuActive(delta) {
    var n = MS.view.length;
    if (!n) return;
    MS.active = (MS.active + delta + n) % n;
    syncActiveClass(MS.els.list, '.mlos-item', MS.active);
    scrollActiveIntoView(MS.els.list, MS.active);
  }
  function pickMenu(idx) {
    var rec = MS.view[idx];
    if (!rec) return false;
    var item = rec.item;
    pushMenuRecent(item.id);
    var cb = MS.opts && MS.opts.onPick;
    closeMenuSearch();
    if (typeof cb === 'function') { try { cb(item); } catch (_) {} }
    else { try { runMenuAction(item); } catch (_) {} }
    return true;
  }
  function onMenuListClick(ev) {
    var t = ev && ev.target;
    if (!t || !t.closest) return;
    var actBtn = t.closest('[data-mlos-act]');
    if (actBtn) {
      var act = actBtn.getAttribute('data-mlos-act');
      if (act === 'cat-all') { setMenuCat('all'); return; }
      if (act === 'symbol-search') {
        var q = String(MS.q).trim();
        var cb = MS.opts && MS.opts.onSearchSymbol;
        closeMenuSearch();
        if (typeof cb === 'function') { try { cb(q); } catch (_) {} }
        else { try { defaultSymbolSearch(q); } catch (_) {} }
        return;
      }
    }
    var row = t.closest('[data-idx]');
    if (row) {
      var i = Number(row.getAttribute('data-idx'));
      if (!isNaN(i)) pickMenu(i);
    }
  }
  /* 0건일 때 "종목 검색에서 찾기" — 기존 종목 검색 화면(#view-search)에 검색어를 채워 넘긴다 */
  function defaultSymbolSearch(q) {
    var w = win(), d = doc();
    var qq = String(q == null ? '' : q).trim();
    if (!w || !d) return false;
    try { if (typeof w.setNav === 'function') w.setNav('search'); } catch (_) {}
    setTimeout(function () {
      try {
        var inp = d.getElementById('searchInput');
        if (inp) {
          inp.value = qq;
          if (typeof w.onSearchInput === 'function') w.onSearchInput(qq);
          else inp.dispatchEvent({ type: 'input', bubbles: true });
          try { inp.focus({ preventScroll: true }); } catch (_) {}
        }
      } catch (_) {}
    }, 70);
    return true;
  }

  /* ────────────────────────────────────────────────────────────────
     7) ② 차트 종목 바로 바꾸기 (전종목 통합 돋보기)
     ──────────────────────────────────────────────────────────────── */
  var SS = {
    open: false, q: '', group: 'all', results: [], view: [], active: 0, els: null, hooks: null,
    currentSym: '', currentIds: {}, recent: [], popular: [], parts: { catalog: [], krx: [], remote: [] },
    busy: false, remoteErr: false, remoteQ: '', seq: 0, timer: 0, lastFocus: null
  };

  function resolveSymHooks(opts) {
    opts = opts || {};
    var w = win() || {};
    return {
      title: opts.title || '종목 바로 바꾸기',
      onPick: typeof opts.onPick === 'function' ? opts.onPick : null,
      searchCatalog: typeof opts.searchCatalog === 'function' ? opts.searchCatalog : (typeof w.searchCatalog === 'function' ? w.searchCatalog : null),
      searchKrx: typeof opts.searchKrx === 'function' ? opts.searchKrx : (typeof w.searchKrx === 'function' ? w.searchKrx : null),
      remoteSearch: typeof opts.remoteSearch === 'function' ? opts.remoteSearch : (typeof w.remoteSearch === 'function' ? w.remoteSearch : null),
      getPopular: typeof opts.getPopular === 'function' ? opts.getPopular : (typeof w.popItems === 'function' ? w.popItems : null),
      popular: Array.isArray(opts.popular) ? opts.popular : null,
      pendingNote: opts.pendingNote || ''
    };
  }
  function loadPopularList() {
    var out = [], src = null;
    try { src = SS.hooks.popular || (SS.hooks.getPopular ? SS.hooks.getPopular() : null); } catch (_) { src = null; }
    if (Array.isArray(src)) {
      for (var i = 0; i < src.length; i++) {
        var c = normalizeAuto(src[i]);
        if (c) out.push(c);
      }
    }
    return out;
  }

  function openChartSymbolSwitcher(opts) {
    opts = opts || {};
    if (!doc()) return null;
    if (SS.open) { if (SS.els && SS.els.input) focusInput(SS.els.input); return SS.els ? SS.els.ov : null; }
    if (MS.open) closeMenuSearch();
    ensureCss();
    SS.hooks = resolveSymHooks(opts);
    SS.currentSym = String(opts.currentSym || '');
    SS.currentIds = {};
    var ids = [opts.currentSym, opts.currentKey];
    for (var i = 0; i < ids.length; i++) if (ids[i]) SS.currentIds[String(ids[i]).toLowerCase()] = 1;
    SS.q = ''; SS.group = 'all'; SS.active = 0;
    SS.seq++; clearTimeout(SS.timer);
    SS.busy = false; SS.remoteErr = false; SS.remoteQ = '';
    SS.parts = { catalog: [], krx: [], remote: [] };
    SS.results = []; SS.view = [];
    SS.recent = getRecentSymbols();
    SS.popular = loadPopularList();
    SS.lastFocus = doc().activeElement || null;
    var els = buildOverlay('sym', {
      aria: '차트 종목 바로 바꾸기',
      title: SS.hooks.title,
      curLabel: opts.currentLabel || '',
      pending: SS.hooks.pendingNote,
      placeholder: '국장·미장·코인·지수 구분 없이 검색 (이름·티커·초성)'
    });
    SS.els = els;
    SS.open = true;
    lockScroll();
    bindSymEvents();
    syncSymChips();
    renderSym();
    focusInput(els.input);
    return els.ov;
  }
  function closeChartSymbolSwitcher() {
    if (!SS.open) return;
    SS.open = false;
    SS.seq++;
    clearTimeout(SS.timer);
    removeNode(SS.els && SS.els.ov);
    SS.els = null;
    detachGlobalKey();
    unlockScroll();
    var lf = SS.lastFocus; SS.lastFocus = null;
    if (lf && typeof lf.focus === 'function') { try { lf.focus({ preventScroll: true }); } catch (_) {} }
  }
  function isChartSwitcherOpen() { return !!SS.open; }

  function bindSymEvents() {
    var e = SS.els;
    e.input.addEventListener('input', function () { setSymQuery(e.input.value); });
    e.clr.addEventListener('click', function () { e.input.value = ''; setSymQuery(''); focusInput(e.input); });
    e.x.addEventListener('click', function () { closeChartSymbolSwitcher(); });
    e.bd.addEventListener('click', function () { closeChartSymbolSwitcher(); });
    e.chips.addEventListener('click', function (ev) {
      var b = ev && ev.target && ev.target.closest ? ev.target.closest('[data-cat]') : null;
      if (b) setSymGroup(b.getAttribute('data-cat'));
    });
    e.list.addEventListener('click', function (ev) { onSymListClick(ev); });
    e.list.addEventListener('mousemove', function (ev) {
      var row = ev && ev.target && ev.target.closest ? ev.target.closest('[data-idx]') : null;
      if (!row) return;
      var i = Number(row.getAttribute('data-idx'));
      if (!isNaN(i) && i !== SS.active && SS.view[i]) setSymActive(i);
    });
    attachGlobalKey();
  }
  function setSymActive(i) {
    SS.active = i;
    syncActiveClass(SS.els.list, '.mlos-item', i);
    syncActiveClass(SS.els.list, '.mlos-tile', i);
    scrollActiveIntoView(SS.els.list, i);
  }
  function moveSymActive(delta) {
    var n = SS.view.length;
    if (!n) return;
    setSymActive((SS.active + delta + n) % n);
  }
  function syncSymChips() {
    if (!SS.els || !SS.els.chips) return;
    var cs = SS.els.chips.querySelectorAll('.mlos-chip');
    for (var i = 0; i < cs.length; i++) {
      var on = cs[i].getAttribute('data-cat') === SS.group;
      if (on) cs[i].classList.add('on'); else cs[i].classList.remove('on');
      cs[i].setAttribute('aria-pressed', on ? 'true' : 'false');
    }
  }
  function setSymGroup(group) {
    if (!group || SS.group === group) return;
    SS.group = group;
    SS.active = 0;
    syncSymChips();
    renderSym();
  }
  function setSymQuery(v) {
    SS.q = String(v == null ? '' : v);
    SS.active = 0;
    SS.seq++;
    var seq = SS.seq;
    clearTimeout(SS.timer);
    var qq = SS.q.trim();
    if (!qq) {
      SS.busy = false; SS.remoteQ = ''; SS.remoteErr = false;
      SS.parts = { catalog: [], krx: [], remote: [] };
      SS.results = [];
      renderSym();
      return;
    }
    runLocalSym(qq, seq);
    var compact = qq.replace(/\s+/g, '');
    var canRemote = qq.length >= REMOTE_MIN_LEN && !isChosung(compact) && typeof SS.hooks.remoteSearch === 'function';
    if (canRemote) {
      SS.busy = true; SS.remoteErr = false;
      renderSym();
      SS.timer = setTimeout(function () { runRemoteSym(qq, seq); }, REMOTE_DEBOUNCE);
    }
  }
  function runLocalSym(qq, seq) {
    var H = SS.hooks || {};
    var cat = [], krx = [];
    try { if (H.searchCatalog) { var a = H.searchCatalog(qq); if (Array.isArray(a)) for (var i = 0; i < a.length; i++) { var c = normalizeAuto(a[i]); if (c) cat.push(c); } } } catch (_) { cat = []; }
    SS.parts.catalog = cat;
    var known = [];
    for (var j = 0; j < cat.length; j++) {
      if (cat[j].raw && cat[j].raw.key != null) known.push(cat[j].raw.key);
      if (cat[j].key != null) known.push(cat[j].key);
      if (cat[j].sym) known.push(cat[j].sym);
    }
    var knownSet = makeKnownSet(known);
    try { if (H.searchKrx) { var b = H.searchKrx(qq, knownSet); if (Array.isArray(b)) for (var k = 0; k < b.length; k++) { var r = normalizeAuto(b[k]); if (r) krx.push(r); } } } catch (_) { krx = []; }
    SS.parts.krx = krx;
    SS.parts.remote = [];
    SS.remoteQ = '';
    if (seq === SS.seq) {
      SS.results = mergeResults(qq, SS.parts.catalog, SS.parts.krx, SS.parts.remote);
      SS.active = 0;
      renderSym();
    }
  }
  /* app.js 의 searchKrx(q, known) 는 Set.has(code) 를 쓴다 — 진짜 Set 이 있으면 Set, 없으면 최소 호환 객체 */
  function makeKnownSet(arr) {
    var s;
    try { s = new Set(); for (var i = 0; i < arr.length; i++) s.add(arr[i]); return s; } catch (_) {}
    var box = { has: function (k) { return arr.indexOf(k) >= 0; } };
    return box;
  }
  function runRemoteSym(qq, seq) {
    var H = SS.hooks || {};
    if (typeof H.remoteSearch !== 'function') { SS.busy = false; renderSym(); return; }
    var p;
    try { p = H.remoteSearch(qq); } catch (_) { p = Promise.reject(_); }
    Promise.resolve(p).then(function (arr) {
      if (!SS.open || seq !== SS.seq) return;
      var out = [];
      if (Array.isArray(arr)) for (var i = 0; i < arr.length; i++) { var c = normalizeAuto(arr[i]); if (c) out.push(c); }
      SS.parts.remote = out;
      SS.remoteQ = qq; SS.busy = false; SS.remoteErr = false;
      SS.results = mergeResults(SS.q.trim(), SS.parts.catalog, SS.parts.krx, SS.parts.remote);
      if (SS.active >= SS.results.length) SS.active = 0;
      renderSym();
    }, function () {
      if (!SS.open || seq !== SS.seq) return;
      SS.busy = false; SS.remoteQ = qq; SS.remoteErr = true;
      renderSym();
    });
  }
  function badgeClsSafe(c) {
    var b = String((c && c.badgeCls) || '');
    return (b === 'kr' || b === 'us' || b === 'coin' || b === 'macro') ? b : 'macro';
  }
  function symRowHtml(c, idx, active, q) {
    return '<button type="button" class="mlos-item mlos-srow' + (active ? ' on' : '') + '" role="option" id="mlos-so-' + idx + '" data-idx="' + idx + '" aria-selected="' + (active ? 'true' : 'false') + '">' +
      '<span class="mlos-mid"><span class="mlos-lb">' + hlText(c.name, q) + '<span class="mlos-sym">' + escHtml(c.sym || '') + '</span></span>' +
      '<span class="mlos-sub">' + escHtml(c.sub || '') + '</span></span>' +
      '<span class="mlos-badge ' + badgeClsSafe(c) + '">' + escHtml(c.badge || '') + '</span>' +
      '<span class="mlos-go" aria-hidden="true">↵</span></button>';
  }
  function symTileHtml(c, idx, active) {
    return '<button type="button" class="mlos-tile' + (active ? ' on' : '') + '" role="option" id="mlos-so-' + idx + '" data-idx="' + idx + '" aria-selected="' + (active ? 'true' : 'false') + '">' +
      '<span class="mlos-tile-nm">' + escHtml(c.name) + '</span>' +
      '<span class="mlos-tile-mt"><span class="mlos-badge ' + badgeClsSafe(c) + '">' + escHtml(c.badge || '') + '</span><span class="mlos-tile-sym">' + escHtml(c.sym || '') + '</span></span>' +
      '</button>';
  }
  function symEmptyHtml(q, group, remoteErr) {
    var s = '<div class="mlos-empty">';
    s += '<div class="mlos-empty-t">‘<b class="q">' + escHtml(q) + '</b>’에 맞는 ' + (group !== 'all' ? '<b>' + escHtml(GROUP_LABEL[group] || group) + '</b> ' : '') + '종목이 없어요.</div>';
    s += '<div class="mlos-emptyactions">';
    if (group !== 'all') s += '<button type="button" class="mlos-emptybtn" data-mlos-act="group-all">전체에서 다시 찾기</button>';
    s += '</div>';
    s += '<div class="mlos-empty-hint">이름 · 티커(예: NVDA) · 종목코드(예: 005930) · 초성(예: ㅅㅅㅈㅈ)으로 찾아보세요.' + (remoteErr ? ' 해외 종목 검색에 잠시 연결이 안 됐어요.' : '') + '</div>';
    s += '</div>';
    return s;
  }
  function renderSym() {
    if (!SS.open || !SS.els) return;
    var q = String(SS.q || '').trim();
    if (!q) { renderSymIdle(); return; }
    var view = filterGroup(SS.results, SS.group);
    SS.view = view;
    var cur = SS.active;
    if (cur >= view.length) cur = view.length ? view.length - 1 : 0;
    if (cur < 0) cur = 0;
    SS.active = cur;
    var html = '', i;
    if (view.length) {
      html += '<div class="mlos-sec"><span>검색 결과</span><span class="mlos-cnt">' + view.length + '개' +
        (SS.busy ? '<span class="mlos-spin" aria-hidden="true"></span>해외 더 찾는 중' : '') + '</span></div>';
      for (i = 0; i < view.length; i++) html += symRowHtml(view[i], i, i === cur, q);
      if (SS.busy) html += '<div class="mlos-loadrow"><span class="mlos-spin" aria-hidden="true"></span> 해외 종목 더 찾는 중…</div>';
    } else if (SS.busy) {
      html += '<div class="mlos-loadrow mlos-loadbig"><span class="mlos-spin" aria-hidden="true"></span> 종목 찾는 중…</div>';
    } else {
      html = symEmptyHtml(q, SS.group, SS.remoteErr);
    }
    SS.els.list.innerHTML = html;
    syncActiveClass(SS.els.list, '.mlos-item', cur);
    syncActiveClass(SS.els.list, '.mlos-tile', cur);
    SS.els.list.scrollTop = 0;
    updateClearBtn(SS.els);
  }
  function renderSymIdle() {
    var curIds = SS.currentIds || {};
    var rec = [], pop = [], i;
    var recAll = filterGroup(SS.recent, SS.group);
    for (i = 0; i < recAll.length && rec.length < SYM_TOP_N; i++) if (!candIsCurrent(recAll[i], curIds)) rec.push(recAll[i]);
    var popAll = filterGroup(SS.popular, SS.group);
    for (i = 0; i < popAll.length && pop.length < SYM_TOP_N; i++) {
      if (candIsCurrent(popAll[i], curIds)) continue;
      if (listHasCand(rec, popAll[i])) continue;
      pop.push(popAll[i]);
    }
    var view = rec.concat(pop);
    SS.view = view;
    var cur = SS.active;
    if (cur >= view.length) cur = 0;
    SS.active = cur;
    var html = '';
    if (rec.length) {
      html += '<div class="mlos-sec"><span>🕘 최근 본 종목</span><span class="mlos-cnt">' + rec.length + '</span></div><div class="mlos-tiles">';
      for (i = 0; i < rec.length; i++) html += symTileHtml(rec[i], i, i === cur);
      html += '</div>';
    }
    if (pop.length) {
      html += '<div class="mlos-sec"><span>🔥 인기 종목</span><span class="mlos-cnt">' + pop.length + '</span></div><div class="mlos-tiles">';
      for (i = 0; i < pop.length; i++) html += symTileHtml(pop[i], rec.length + i, (rec.length + i) === cur);
      html += '</div>';
    }
    if (!rec.length && !pop.length) {
      html = '<div class="mlos-empty"><div class="mlos-empty-t">' + (SS.group !== 'all' ? '<b>' + escHtml(GROUP_LABEL[SS.group] || SS.group) + '</b> 종목이 아직 없어요.' : '검색어를 넣어 종목을 찾아보세요.') + '</div>' +
        '<div class="mlos-emptyactions">' + (SS.group !== 'all' ? '<button type="button" class="mlos-emptybtn" data-mlos-act="group-all">전체에서 보기</button>' : '') + '</div>' +
        '<div class="mlos-empty-hint">국장·미장·코인·지수 구분 없이 이름·티커·초성(<b>ㅅㅅㅈㅈ</b>)으로 찾아요.</div></div>';
    } else {
      html += '<div class="mlos-idle-hint">국장·미장·코인·지수 구분 없이 이름·티커·초성(<b>ㅅㅅㅈㅈ</b>)으로 찾아 차트를 바로 바꿔요.</div>';
    }
    SS.els.list.innerHTML = html;
    syncActiveClass(SS.els.list, '.mlos-tile', cur);
    syncActiveClass(SS.els.list, '.mlos-item', cur);
    SS.els.list.scrollTop = 0;
    updateClearBtn(SS.els);
  }
  function onSymListClick(ev) {
    var t = ev && ev.target;
    if (!t || !t.closest) return;
    var actBtn = t.closest('[data-mlos-act]');
    if (actBtn) {
      var act = actBtn.getAttribute('data-mlos-act');
      if (act === 'group-all') { setSymGroup('all'); return; }
    }
    var row = t.closest('[data-idx]');
    if (row) {
      var i = Number(row.getAttribute('data-idx'));
      if (!isNaN(i)) pickSym(i);
    }
  }
  function pickSym(idx) {
    var c = SS.view && SS.view[idx];
    if (!c) return false;
    recordRecentSymbol(c);
    var cb = SS.hooks && SS.hooks.onPick;
    closeChartSymbolSwitcher();
    if (typeof cb === 'function') { try { cb(c); } catch (_) {} }
    else defaultPickSymbol(c);
    return true;
  }

  /* 기본 선택 동작 — 차트 시트만 종목 교체(앱의 기존 열기 함수를 그대로 쓴다) */
  function defaultPickSymbol(c) {
    if (!c) return false;
    var w = win() || {};
    try {
      if (c.kind === 'catalog') {
        var id = c.id;
        if (!id && c.sym && typeof w.itemById === 'function') { var it = w.itemById(String(c.sym).toLowerCase()); if (it) id = it.id; }
        if (id && typeof w.openSheet === 'function') { w.openSheet(id); return true; }
      }
      if (c.kind === 'krx') {
        if (typeof w.openKrx === 'function') { w.openKrx(c.sym, c.name); return true; }
      }
      if (c.kind === 'remote') {
        if (c.rkind === 'kr' && typeof w.openKrx === 'function') { w.openKrx(c.sym, c.name); return true; }
        if (typeof w.openYahoo === 'function') { w.openYahoo(c.sym, c.name, c.disp || '', c.type || ''); return true; }
      }
    } catch (_) {}
    try { if (typeof w.toast === 'function') w.toast('종목을 열 수 없어요'); } catch (_) {}
    return false;
  }

  /* ────────────────────────────────────────────────────────────────
     8) 메뉴 점프 실행 (앱의 실제 함수를 그대로 호출)
     ──────────────────────────────────────────────────────────────── */
  var CHART_ACT_LABEL = { replay: '바 리플레이', split: '2분할 차트', share: '작도 공유', alert: '가격 알림', draw: '그리기 도구', ind: '보조지표', ai: '종목 AI 분석' };

  function callPath(path, arg) {
    var w = win();
    if (!w) return null;
    var parts = String(path || '').split('.');
    var owner = w, fn = w;
    for (var i = 0; i < parts.length; i++) {
      if (fn == null) return null;
      owner = fn;
      fn = fn[parts[i]];
    }
    if (typeof fn !== 'function') return null;
    try { return fn.call(owner, arg); } catch (_) { return null; }
  }
  function lazyThen(key, fn) {
    var w = win() || {};
    try {
      if (typeof w.__MLLazyLoad === 'function') {
        Promise.resolve(w.__MLLazyLoad(key)).then(function () { try { fn(); } catch (_) {} }, function () { try { fn(); } catch (_) {} });
        return;
      }
    } catch (_) {}
    try { fn(); } catch (_) {}
  }
  function isHiddenInView(el) {
    var n = el;
    while (n) {
      if (n.hidden === true) return true;
      if (n.classList && n.classList.contains && n.classList.contains('view') && n.hidden) return true;
      n = n.parentNode;
    }
    return false;
  }
  function scrollToSel(sel, pad) {
    var d = doc();
    if (!d) return false;
    var main = d.getElementById('main');
    var el = null;
    try { el = d.querySelector(sel); } catch (_) {}
    if (!main || !el) return false;
    try {
      var y = el.getBoundingClientRect().top - main.getBoundingClientRect().top + main.scrollTop - (pad || 60);
      y = Math.max(0, y);
      if (typeof main.scrollTo === 'function') main.scrollTo({ top: y, behavior: 'smooth' });
      else main.scrollTop = y;
      return true;
    } catch (_) { return false; }
  }
  function isSheetOpenNow() {
    var d = doc();
    if (!d) return false;
    var sheet = d.getElementById('sheet');
    if (!sheet || sheet.hidden) return false;
    if (sheet.classList && typeof sheet.classList.contains === 'function') return sheet.classList.contains('open') || !sheet.hidden;
    return !sheet.hidden;
  }
  function hasChartItem() {
    var w = win() || {};
    try { if (w.__CH && w.__CH.item) return true; } catch (_) {}
    return false;
  }
  function runChartAction(act) {
    var w = win() || {}, d = doc();
    if (!d) return false;
    if (!isSheetOpenNow() || !hasChartItem()) {
      try { if (typeof w.toast === 'function') w.toast('종목 차트를 먼저 골라 주세요'); } catch (_) {}
      return openChartSymbolSwitcher({
        pendingNote: '종목을 고르면 차트를 연 뒤 ‘' + (CHART_ACT_LABEL[act] || act) + '’ 기능을 바로 열어요',
        onPick: function (c) {
          defaultPickSymbol(c);
          setTimeout(function () { try { runChartAction(act); } catch (_) {} }, 950);
        }
      }) ? true : false;
    }
    var dtab = null;
    try { dtab = d.querySelector('#dTabs [data-dtab="chart"]'); } catch (_) {}
    if (dtab && dtab.classList && !dtab.classList.contains('on')) { try { dtab.click(); } catch (_) {} }
    if (act === 'replay' || act === 'split' || act === 'share' || act === 'alert') {
      if (typeof w.chartMoreAction === 'function') { try { w.chartMoreAction(act); return true; } catch (_) {} }
      return false;
    }
    if (act === 'draw') {
      var db = d.getElementById('drawBtn');
      if (db) { try { db.click(); return true; } catch (_) {} }
      return false;
    }
    if (act === 'ind') {
      if (d.getElementById('chartInd')) return scrollToSel('#chartInd', 70);
      return false;
    }
    if (act === 'ai') {
      var ab = d.getElementById('dAiBtn');
      if (ab) { try { ab.click(); return true; } catch (_) {} }
      try { if (typeof w.toast === 'function') w.toast('이 종목은 AI 분석이 없어요'); } catch (_) {}
      return false;
    }
    return false;
  }

  function runMenuAction(entry) {
    if (!entry || !entry.action) return false;
    var a = entry.action || {};
    var w = win() || {}, d = doc();
    if (!d) return false;
    var nav = function (n) { try { if (typeof w.setNav === 'function') { w.setNav(n); return true; } } catch (_) {} return false; };
    var curNav = ''; try { curNav = (w.__ml && w.__ml.nav) || ''; } catch (_) {}
    switch (a.t) {
      case 'nav':
        return nav(a.nav);
      case 'tab':
        try { if (typeof w.selectTab === 'function') { w.selectTab(a.tab); return true; } } catch (_) {}
        return false;
      case 'paper':
        return nav('paper');
      case 'search':
        nav('search');
        setTimeout(function () { try { var inp = d.getElementById('searchInput'); if (inp && inp.focus) inp.focus({ preventScroll: true }); } catch (_) {} }, 80);
        return true;
      case 'home':
        nav('home');
        setTimeout(function () { try { scrollToSel(a.scroll, a.pad || 64); } catch (_) {} }, 100);
        return true;
      case 'click': {
        var doClick = function () {
          var el = null;
          try { el = d.querySelector(a.sel); } catch (_) {}
          if (!el) return false;
          try { el.click(); return true; } catch (_) { return false; }
        };
        if (a.nav && curNav !== a.nav) {
          nav(a.nav);
          setTimeout(doClick, 120);
          return true;
        }
        if (doClick()) return true;
        return false;
      }
      case 'call': {
        var r = callPath(a.path);
        if (r === null && a.fallbackClick) {
          var fb = null;
          try { fb = d.querySelector(a.fallbackClick); } catch (_) {}
          if (fb) { try { fb.click(); return true; } catch (_) {} }
        }
        return r !== null;
      }
      case 'lazy':
        lazyThen(a.key, function () { callPath(a.fn); });
        return true;
      case 'menu':
        try { if (typeof w.menuGo === 'function') { w.menuGo(a.kind); return true; } } catch (_) {}
        return false;
      case 'heat':
        try { if (typeof w.openHeat === 'function') { w.openHeat(); return true; } } catch (_) {}
        return false;
      case 'chart':
        return runChartAction(a.act);
      case 'href':
        try { if (w.location) { w.location.href = a.href; return true; } } catch (_) {}
        return false;
      default:
        return false;
    }
  }

  /* ────────────────────────────────────────────────────────────────
     9) Ctrl+K / Cmd+K 단축키 (input·textarea·contenteditable 포커스 중엔 방해하지 않는다)
     ──────────────────────────────────────────────────────────────── */
  function isTypingTarget(el) {
    if (!el) return false;
    var tag = String(el.tagName || '').toUpperCase();
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return true;
    if (el.isContentEditable === true) return true;
    try { if (el.getAttribute && el.getAttribute('contenteditable') != null) return true; } catch (_) {}
    return false;
  }
  var shortcutState = null;
  function attachShortcuts(opts) {
    var d = doc();
    if (!d) return function () {};
    if (shortcutState) return shortcutState.detach;
    var onKey = function (e) {
      if (!e) return;
      if (!(e.ctrlKey || e.metaKey)) return;
      if (e.altKey || e.shiftKey) return;
      var k = String(e.key || '').toLowerCase();
      var code = String(e.code || '');
      if (k !== 'k' && code !== 'KeyK') return;
      if (isTypingTarget(e.target) || isTypingTarget(d.activeElement)) return;
      if (e.preventDefault) e.preventDefault();
      if (MS.open) { if (MS.els && MS.els.input) focusInput(MS.els.input); return; }
      openMenuSearch(opts);
    };
    d.addEventListener('keydown', onKey, true);
    var detach = function () { try { d.removeEventListener('keydown', onKey, true); } catch (_) {} shortcutState = null; };
    shortcutState = { detach: detach };
    return detach;
  }

  /* ────────────────────────────────────────────────────────────────
     10) 차트 시트 헤더(.d-name) 옆 돋보기 자동 주입
     ──────────────────────────────────────────────────────────────── */
  var SHEET_OBS = { on: false, mo: null, opts: null, detach: null };
  function currentSheetInfo() {
    var w = win() || {};
    var it = null;
    try { if (w.__CH && w.__CH.item) it = w.__CH.item; } catch (_) {}
    if (!it) {
      try {
        if (typeof sheetId !== 'undefined' && sheetId && typeof w.itemById === 'function') it = w.itemById(sheetId);
      } catch (_) {}
    }
    it = it || {};
    return {
      id: it.id || (it.key != null ? String(it.key) : '') || '',
      key: it.tk || (it.key != null ? String(it.key) : '') || '',
      label: it.ko || (it.listName && it.listName.ko) || it.en || it.name || it.tk || ''
    };
  }
  function openSwitcherForCurrent(opts) {
    var o = {}, k;
    opts = opts || SHEET_OBS.opts || {};
    for (k in opts) if (hasOwn(opts, k)) o[k] = opts[k];
    var info = currentSheetInfo();
    if (!o.currentSym) o.currentSym = info.id || info.key;
    if (!o.currentKey) o.currentKey = info.key;
    if (!o.currentLabel) o.currentLabel = info.label;
    return openChartSymbolSwitcher(o);
  }
  function injectSheetMagnifier(opts) {
    var d = doc();
    if (!d) return false;
    var sheet = d.getElementById('sheet');
    var host = d.getElementById('sheetScroll');
    if (!host) return false;
    if (sheet && sheet.hidden) return false;
    var nameEl = null;
    try { nameEl = host.querySelector('.d-head .d-name'); } catch (_) {}
    if (!nameEl) return false;
    var dup = null;
    try { dup = nameEl.querySelector('.mlos-symsw'); } catch (_) {}
    if (dup) return false;
    var btn = d.createElement('button');
    btn.type = 'button';
    btn.className = 'mlos-symsw';
    btn.id = 'mlosSymSwitchBtn';
    btn.setAttribute('aria-label', '다른 종목 차트로 바로 바꾸기');
    btn.setAttribute('title', '다른 종목 차트로 바로 바꾸기');
    btn.innerHTML = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" focusable="false"><circle cx="11" cy="11" r="6.2" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15.6 15.6L20 20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
    btn.addEventListener('click', function (e) {
      stopEv(e);
      openSwitcherForCurrent(opts || SHEET_OBS.opts || {});
    });
    nameEl.appendChild(btn);
    return true;
  }
  function enhanceSheetHeader(opts) {
    ensureCss();
    return injectSheetMagnifier(opts || SHEET_OBS.opts || {});
  }
  function attachSheetMagnifier(opts) {
    var d = doc();
    if (!d) return null;
    if (SHEET_OBS.on) { if (opts) SHEET_OBS.opts = opts; return SHEET_OBS.detach; }
    ensureCss();
    SHEET_OBS.on = true;
    SHEET_OBS.opts = opts || {};
    injectSheetMagnifier(SHEET_OBS.opts);
    var host = d.getElementById('sheet') || d.body;
    if (host && typeof MutationObserver !== 'undefined') {
      try {
        SHEET_OBS.mo = new MutationObserver(function () { try { injectSheetMagnifier(SHEET_OBS.opts); } catch (_) {} });
        SHEET_OBS.mo.observe(host, { childList: true, subtree: true });
      } catch (_) { SHEET_OBS.mo = null; }
    }
    SHEET_OBS.detach = function () {
      SHEET_OBS.on = false;
      try { if (SHEET_OBS.mo) SHEET_OBS.mo.disconnect(); } catch (_) {}
      SHEET_OBS.mo = null;
      var b = d.getElementById('mlosSymSwitchBtn');
      if (b) removeNode(b);
      return true;
    };
    return SHEET_OBS.detach;
  }

  /* ────────────────────────────────────────────────────────────────
     11) 공개 API
     ──────────────────────────────────────────────────────────────── */
  var api = {
    VERSION: VERSION,
    MENU_INDEX: MENU_INDEX,
    MENU_CATS: MENU_CATS,
    SWITCH_GROUPS: SWITCH_GROUPS,
    CAT_LABEL: CAT_LABEL,
    chosung: chosung,
    isChosung: isChosung,
    norm: norm,
    escHtml: escHtml,
    hlText: hlText,
    matchMenu: matchMenu,
    scoreSymbol: scoreSymbol,
    mergeResults: mergeResults,
    filterGroup: filterGroup,
    normalizeCatalogItem: normalizeCatalogItem,
    normalizeKrxRow: normalizeKrxRow,
    normalizeRemoteItem: normalizeRemoteItem,
    normalizeAuto: normalizeAuto,
    openMenuSearch: openMenuSearch,
    closeMenuSearch: closeMenuSearch,
    isMenuSearchOpen: isMenuSearchOpen,
    openChartSymbolSwitcher: openChartSymbolSwitcher,
    closeChartSymbolSwitcher: closeChartSymbolSwitcher,
    isChartSwitcherOpen: isChartSwitcherOpen,
    attachShortcuts: attachShortcuts,
    attachSheetMagnifier: attachSheetMagnifier,
    enhanceSheetHeader: enhanceSheetHeader,
    runMenuAction: runMenuAction,
    runChartAction: runChartAction,
    defaultPickSymbol: defaultPickSymbol,
    defaultSymbolSearch: defaultSymbolSearch,
    registerMenu: registerMenu,
    getMenuRecent: getMenuRecent,
    pushMenuRecent: pushMenuRecent,
    clearMenuRecent: clearMenuRecent,
    getRecentSymbols: getRecentSymbols,
    recordRecentSymbol: recordRecentSymbol,
    clearRecentSymbols: clearRecentSymbols,
    _keys: { CSS_ID: CSS_ID, STORE_MENU_RECENT: STORE_MENU_RECENT, STORE_SYM_RECENT: STORE_SYM_RECENT },
    _test: {
      fieldScore: fieldScore, bestFieldScore: bestFieldScore, scoreItemMenu: scoreItemMenu,
      catalogGroups: catalogGroups, remoteGroups: remoteGroups, badgeForCatalog: badgeForCatalog, badgeClsFor: badgeClsFor,
      dedupeKeys: dedupeKeys, slimCandidate: slimCandidate, rehydrateCandidate: rehydrateCandidate,
      candIsCurrent: candIsCurrent, listHasCand: listHasCand, isTypingTarget: isTypingTarget,
      makeKnownSet: makeKnownSet, isHiddenInView: isHiddenInView, callPath: callPath,
      CHART_ACT_LABEL: CHART_ACT_LABEL, Z_INDEX: Z_INDEX, REMOTE_DEBOUNCE: REMOTE_DEBOUNCE
    }
  };
  try { if (doc()) ensureCss(); } catch (_) {}
  return api;
});

/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 · 🎮 통합 모의투자 — 독립 모듈 v1.6.0 (개미놀이터)
   ─ 기존 파일(app.js · index.html · v480_widgets.* · sw.js · worker/*)을 전혀 건드리지 않는다.
   ─ v1.6.2 (v4.12.52) — ⚖️ 모의투자 코인 선물 [교차 | 격리] 2모드 + ? 초보자 한눈에 비교 도움말:
       · 주문 영역 배율 줄 아래 슬림 세그먼트 [교차 | 격리] + ? 원형 버튼 (기본값 교차 · 기존 저장 포지션은 격리로 안전 승계)
       · 교차: 교차 풀 = 가용 현금 + 모든 교차 포지션 증거금 + 교차 미실현 손익(주식 보유분 제외) ·
         여유 증거금 = max(0, 풀 − Σ 필요증거금) · 배율 변경 시 필요 한도만 갱신(청산가·현금 불변) · 풀 소진 시 일괄 [교차 강제청산]
       · 격리: 기존 그대로(그 포지션에 묶인 증거금만 담보 · 배율 상향 시 차액 현금 반환 · 청산가 재계산)
       · 보유 칩·내 계좌 포지션 카드·공유 성적표 카드 [교차]/[격리] 배지 · 내 계좌에 교차 여유 증거금/격리 묶인 증거금 요약
       · ? 도움말: 통장 한 개/봉투 비유 + 1억 BTC 예시 + 2열 비교표 · LIFO 뒤로가기 1번에 팝업만 닫힘
   ─ v1.6.0 (v4.12.49) — 🎮 UI 대다이어트 + 주간 랭킹 TOP 10:
       · 총 평가손익 중복 줄 제거(내 계좌 탭에 그대로) · 보유종목 실시간 가로 칩 바 유지
       · 국장·미장 버튼 줄 제거 → 선택 종목 옆 'KRX · 현물 1×' / 'US · 현물 1×' 배지 하나로 (검색 모달 안 국장·미장·코인 탭 유지)
       · 차트 툴바 2줄 → 타임프레임 1줄 + [📐 지표·도구(N)] 접기 토글(스르륵 펼침 · 활성 지표 개수 배지)
       · 주문 박스: [시장가|지정가] + [주문 비중] 같은 1줄 칼정렬 · 지정가 선택 시 '지정가 [−] [금액] [+]' 슬림 1줄 (지정가 탭은 딱 2줄) · 중복 안내 문구 정리 · 모서리통일
       · 🏆 랭킹: TOP 1~3 포디움 크게 · 4~10위 리스트만 (TOP 10 밖은 내 순위 1줄)
       · 차트 바깥 터치/클릭 시 십자가·툴팁 즉시 해제(원래 버튼 동작은 그대로)
   ─ v1.5.1 (v4.12.48b) — 실폰 버그 수정 + 차트 최대 축소 확장 + UI 정리:
       · 시세 재연결 중 표시 슬림화 — 차트 중앙 오버레이 제거, 상단 1줄 상태 칩(장 마감 땐 '장 마감 · 마지막 체결 기준')
       · 국장 1분봉 폴백(오늘만 먼저 → 이틀 범위) · 일시 실패는 조용히 백오프 재시도(2회 연속 실패부터 표시)
       · LIVE 배지 타임프레임 바 → 선택 종목 설명 줄 바로 위 우측으로 이동(타임프레임 10종 가림 0)
       · 국장·코인 기본 종목 가로 칩 바 제거(🔍 종목 검색 유지 · 내 보유종목 칩 바는 유지)
       · 차트 최대 축소 = 로드된 전체 봉(420봉)까지 한 화면 · 얇은 봉 1px 수직 라인 선명 렌더링
   ─ v1.5.0 (v4.12.48) — 🏆 주간 모의투자 랭킹 (전역 닉네임 + Cloudflare 무료 D1):
       · 4번째 탭 `🏆 랭킹` (📈 주식 | 🪙 코인 | 📊 내 계좌 | 🏆 랭킹 · 390px 4탭 균등)
       · 이번 주(YYYY년 M월 N주차) 참가자 수 · 내 수익률·내 순위·내 닉네임 · [🏆 랭킹 등록·갱신] · [✏️ 닉네임 변경 → 설정 탭]
       · TOP 1~3위 금·은·동 포디움 + 4~30위 리스트 (닉네임 · 수익률% · 총자산 · 거래 횟수 · 주력 종목)
       · API: GET/POST https://chartlive-proxy.chartlive.workers.dev/paper/rank (워커 v1.10.6 · D1 paper_rank · Edge Cache 30초)
       · 탭을 열 때만 1회 조회(폴링 없음) · 거래 체결·리필 때 첫 등록 뒤엔 60초 간격 자동 갱신 · 서버 60초 쿨다운
   ─ 연동: <script src="ml_paper_trade.js?v=1"></script> 한 줄 + window.openPaperTrade() 호출
   ─ 공개 API: window.openPaperTrade() / window.closePaperTrade() / window.MLPaperTrade
       { version, open, close, isOpen, getState, resetAll, refill, buildShareCanvas,
         STORE_KEY, DRAW_KEY, SEED, LEVERAGES, TIMEFRAMES, WEIGHTS, _test }
   ─ 저장: localStorage "ml.paper.v1" (계좌) · "ml.paper.draw.v1" (종목·기간별 차트 작도)
   ─ 안전선: "🎮 재미용 가상 머니 · 현금화 불가 · 투자 권유 아님" 배지 항상 고정.
   ─ 기본 시드: 100,000,000원 (1억 원) · 하루 1회 무료 리필(1억 원 복구 · 리셋).
   ─ v1.4.0 (v4.12.42) — 차트 풀업그레이드 + 코인 실세 복구:
       · (P0) 가짜 DEMO 폴백 완전 폐지 — 업비트 실패 시 바이낸스(REST×실시간 환율) → 워커 /coin/tickers → 그래도 안 되면 '시세 재연결 중…' 오버레이 + 가짜 손익·주문 잠시 보호
       · (P0) 탭 전환·모달 열기 때 본문 스크롤 맨 위로 리셋 + 코인 칩·현재가·레버리지 항상 재렌더 · 주문가능 현금 0원 안내
       · 타임프레임 10종: 1분 · 5분 · 15분 · 1시간 · 2시간 · 4시간 · 일봉 · 주봉 · 월봉 · 년봉 (가로 스크롤 슬림 바 · 없는 봉은 OHLCV 집계)
       · 현재가 수평 점선 + 오른쪽 가격축 현재가 배지
       · 터치/드래그 십자가 + 시·고·저·종·등락률·거래량 툴팁 (기본 보기 모드 = 십자가 우선 · 작도 도구 활성 시 작도 우선)
       · 십자가 가격 → 지정가 자동 입력 (지정가 탭 활성 시 실시간 반영 · 시장가 탭에선 '이 가격으로 지정가' 원터치 칩)
   ─ v1.3.1 수정 (v4.12.39):
       · 🔍 '종목 검색' 버튼을 인기 대표 칩 바에서 선택 종목·현재가 카드 오른쪽으로 이동(세로 중앙 정렬 · 칩 바 100% 폭)
         · 문구 '전 종목 검색' → '종목 검색' (검색 오버레이 제목도 '🔍 종목 검색')
         · 주식(국장/미장)·코인 탭 공통 · 모바일 390px 방어(min-width:0 · 말줄임)
   ─ v1.3.0 추가 (v4.12.38):
       · 🔍 전 종목 검색 매매 — 인기 대표 칩 옆 '🔍 전 종목 검색' 버튼 → 검색 오버레이(국장·미장·코인)
         · 국장: data/krx.json 4,345종 — 종목명·코드·초성 실시간 검색 → 선택 즉시 실시간 시세·차트·지정가/시장가 매매
         · 코인: 업비트 원화마켓 전 종목(307) — 같은 업비트 공개 WS(wss://api.upbit.com/websocket/v1)로 동적 구독
         · 미장: Yahoo 검색(티커·영문명) → 선택 즉시 Yahoo 차트·시세로 매매
         · 검색으로 고른 비고정 종목은 localStorage 'ml.paper.syms.v1' 에 저장 — 새로고침 후에도 보유·미체결 유지
       · 🏷️ 전역 닉네임(MLNick.get) — 성적표 공유 카드 '익명개미XXXX의 1억 모의투자 성적표'
   ─ v1.1.0 추가:
       · 📌 고정 '내 보유 종목' 가로 스크롤 미니 칩 바 — 탭 위에 항상 표시 · 실시간 수익률(빨강/파랑) ·
         현재 보고 있는 종목 골드 테두리 · 칩 1터치로 해당 탭·종목 차트 즉시 이동.
       · 🎯 시장가 / 지정가 주문 — 주문 패널에 시장가|지정가 토글 · 지정가 입력 + -1%·현재가·+1% 퀵 버튼 ·
         한 줄 요약 · 주문 금액/증거금 예약 차감(취소 시 100% 환불) · 실시간 틱마다 자동 체결
         (매수/롱 현재가≤지정가 · 매도/숏 현재가≥지정가) · '🎯 지정가 체결!' 토스트 + 거래 내역 기록.
       · ⏳ 미체결 주문 — 주문 패널 아래 컴팩트 목록 + 📊 내 계좌 탭 '미체결 주문' 섹션 · 각 행 취소 버튼.
         localStorage "ml.paper.v1" 의 pending: [] 에 영구 저장(기존 계좌 데이터 호환: 없으면 []).
   ─ 시장 2종:
       📈 주식 (국장·미장): 현물 전용 1× (레버리지 없음) · 초보자용 사기(매수)/팔기(매도) ·
          25% · 50% · 75% · 전액 원터치 · 미장은 원/달러 환율 반영해 원화 잔고로 계산·표시.
       🪙 코인 (BTC·ETH·SOL·XRP·DOGE): 레버리지 1×~20× (기본 1× · 5× 이상 빨간 위험 안내) ·
          상승에 베팅(롱)/하락에 베팅(숏) · 격리 마진 예상 청산가 자동 계산 · 실시간 가격 기준 강제 청산.
   ─ 초고속 실시간 차트 (자체 고성능 Canvas 엔진 · 외부 라이브러리 0):
       · 코인: 바이낸스 공개 WebSocket(wss://stream.binance.com:9443/ws/{SYM}@trade) 실시간 체결 틱
               + 업비트 REST 캔들 기준가(원화) · 연결 불가 시 업비트 WebSocket(wss://api.upbit.com/websocket/v1)
               → 1.5초 REST 폴링 자동 폴백 · Workers 요청 0 · 0원.
       · 주식: 네이버 차트(국장) · Yahoo 차트(미장) 초기 캔들 + 3초 시세 폴링으로 마지막 봉 부드럽게 갱신.
       · 타임프레임: 1분 / 5분 / 15분 / 1시간 / 일봉
       · 보조지표: MA(5·20·60) · 볼린저밴드 · 거래량 · RSI(14) · MACD(12,26,9)
       · 그리기 도구: 추세선 · 수평선 · 실행취소 · 전체지우기 (종목·기간별 자동 저장 · 빈 화면 탭 시 선택 해제)
   ─ 내 계좌 (키움증권 영웅문S 스타일 고밀도 잔고 · 마켓라이브 다크+골드):
       추정예탁자산 · 총 평가손익 · 총 수익률(1억 대비) · 주문가능(현금) · 총 매입 · 총 평가 · 실현손익 ·
       자산 비중 컬러 막대(주식/코인/현금) · 누적 수익 곡선 미니 차트 · 보유종목 2줄/4열 리스트(탭 → 차트 이동,
       1터치 전량 청산/매도) · 투자 성적표 통계(거래 횟수·승률·최고 수익·최대 손실) · 최근 거래 내역.
       손익 색상: 빨강(수익) / 파랑(손실) — 한국 주식 사용자 익숙한 기준.
   ─ 성적표 공유 카드 PNG 1080×1350 (marketlive.kr 브랜딩 · Canvas 2D).
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  if (typeof window === 'undefined' || typeof document === 'undefined') return;
  if (window.MLPaperTrade && window.MLPaperTrade.version) return;

  var VERSION = '1.6.4';
  var STORE_KEY = 'ml.paper.v1';
  var DRAW_KEY = 'ml.paper.draw.v1';
  var SEED = 100000000;                 /* 기본 시드 1억 원 (2026-12-23 사용자 확정) */
  var CF_PROXY = 'https://chartlive-proxy.chartlive.workers.dev';
  /* v1.5.0 · 🏆 주간 모의투자 랭킹 (워커 /paper/rank · D1) */
  var RANK_API = CF_PROXY + '/paper/rank';
  var RANK_UID_KEY = 'ml.paper.uid.v1';
  var RANK_NICK_KEY = 'ml.paper.rank.nick.v1';
  var RANK_AUTO_KEY = 'ml.paper.rank.auto.v1';
  var KST = 9 * 3600e3;
  var FONT = '"Pretendard Variable", Pretendard, -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", "Noto Sans CJK KR", Roboto, "Segoe UI", sans-serif';
  var EMOJI_FONT = '"Apple Color Emoji", "Noto Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol", sans-serif';
  var COL = {
    up: '#f6465d', down: '#3d8bff', gold: '#e8b43e', goldHi: '#ffe7b0', goldDim: 'rgba(232,180,62,.45)',
    ink: '#eef2f9', sub: '#93a0b8', dim: '#6b7890', panel: 'rgba(255,255,255,.045)', line: 'rgba(255,255,255,.09)'
  };
  var LEVERAGES = [1, 2, 3, 5, 10, 20];
  var WEIGHTS = [25, 50, 75, 100];
  /* v1.4.0 · 타임프레임 10종 — 2시간/4시간/주봉/월봉/년봉은 OHLCV 규칙으로 집계 생성 */
  var TIMEFRAMES = [
    { k: '1m', label: '1분', ms: 60000 },
    { k: '5m', label: '5분', ms: 300000 },
    { k: '15m', label: '15분', ms: 900000 },
    { k: '1h', label: '1시간', ms: 3600000 },
    { k: '2h', label: '2시간', ms: 7200000 },
    { k: '4h', label: '4시간', ms: 14400000 },
    /* v4.12.86 · v4.12.85 시장 차트와 동일하게 360분·480분 봉 추가 */
    { k: '6h', label: '360분', ms: 21600000 },
    { k: '8h', label: '480분', ms: 28800000 },
    { k: '1d', label: '일봉', ms: 86400000 },
    { k: '1w', label: '주봉', ms: 604800000 },
    { k: '1mo', label: '월봉', ms: 2678400000 },
    { k: '1y', label: '년봉', ms: 31536000000 }
  ];
  var TF_BY_K = {};
  TIMEFRAMES.forEach(function (t) { TF_BY_K[t.k] = t; });
  var TF_HIGH = { '1w': 1, '1mo': 1, '1y': 1 };      /* 집계 봉 — 캘린더 경계로 묶는다 */
  var TF_AGG_FROM = { '2h': '1h', '4h': '1h' };     /* 1시간 캔들 → 2시간 · 4시간 */
  var MAX_TRADES = 300;
  var MAX_SNAPS = 240;
  var MAX_CANDLES = 10000;   /* v4.12.86 · 시장 차트와 같은 최대 봉(네이버 분봉 ~3,800 · 일봉 상장 이래 ~9,500 · 업비트 1,000) */

  /* ────────────────────────────────────────────────────────────────
     0) 유틸
     ──────────────────────────────────────────────────────────────── */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function num(v) {
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    if (v == null) return NaN;
    var n = parseFloat(String(v).replace(/,/g, '').replace(/%/g, '').trim());
    return isFinite(n) ? n : NaN;
  }
  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function kstDate(ts) { return new Date((ts || Date.now()) + KST); }
  function todayKst(ts) { var d = kstDate(ts); return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()); }
  function ymdCompact(ts) { var d = kstDate(ts); return '' + d.getUTCFullYear() + pad2(d.getUTCMonth() + 1) + pad2(d.getUTCDate()); }
  function hhmm(ts) { var d = kstDate(ts); return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }
  function mdhm(ts) { var d = kstDate(ts); return pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' ' + pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }
  function ymdhm(ts) { var d = kstDate(ts); return d.getUTCFullYear() + '.' + pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' ' + pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }
  function msKst(y, m, d, hh, mi) { return Date.UTC(y, m - 1, d, hh || 0, mi || 0) - KST; }
  function bucketStart(ts, ms) { return Math.floor((ts + KST) / ms) * ms - KST; }
  /* v1.4.0 · 타임프레임별 봉 시작 시각 — 주봉(월요일 00:00 KST) · 월봉(1일 00:00 KST) · 년봉(1월 1일 00:00 KST) · 4시간(업비트 240분 정렬 = UTC 4시간 = KST 09/13/17/21/01/05시) */
  function tfBucketStart(ts, tf) {
    if (tf === '1w') {
      var d = kstDate(ts); var back = (d.getUTCDay() + 6) % 7;
      return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() - back) - KST;
    }
    if (tf === '1mo') { var m = kstDate(ts); return Date.UTC(m.getUTCFullYear(), m.getUTCMonth(), 1) - KST; }
    if (tf === '1y') { var y = kstDate(ts); return Date.UTC(y.getUTCFullYear(), 0, 1) - KST; }
    if (tf === '4h') { var B4 = 14400000; return Math.floor(ts / B4) * B4; }
    if (tf === '6h' || tf === '8h') { var BX = tf === '6h' ? 21600000 : 28800000; return Math.floor(ts / BX) * BX; }
    var t = TF_BY_K[tf];
    if (!t || !(t.ms > 0)) return ts;
    return bucketStart(ts, t.ms);
  }
  /* v1.4.0 · 호가 단위 — 업비트 KRW 마켓 · KRX · US($0.01) */
  function tickSize(item, p) {
    var a = Math.abs(p || 0);
    if (item && item.kind === 'coin') {
      if (a < 1) return 0.0001; if (a < 10) return 0.001; if (a < 100) return 0.01; if (a < 500) return 0.1;
      if (a < 1000) return 1; if (a < 10000) return 5; if (a < 50000) return 10; if (a < 100000) return 50;
      if (a < 500000) return 100; if (a < 1000000) return 500; return 1000;
    }
    if (item && item.market === 'US') return 0.01;
    if (a < 2000) return 1; if (a < 5000) return 5; if (a < 20000) return 10; if (a < 50000) return 50;
    if (a < 200000) return 100; if (a < 500000) return 500; return 1000;
  }
  function tickRound(item, p) {
    if (!(p > 0)) return 0;
    var t = tickSize(item, p);
    var v = Math.round(p / t) * t;
    if (t >= 1) return Math.round(v);
    return v;
  }
  /* 봉 시각 문자열 — 타임프레임별 표기 */
  function barTimeStr(t, tf) {
    var d = kstDate(t);
    var y = d.getUTCFullYear(), mo = pad2(d.getUTCMonth() + 1), da = pad2(d.getUTCDate()), hh = pad2(d.getUTCHours()), mi = pad2(d.getUTCMinutes());
    if (tf === '1y') return y + '년';
    if (tf === '1mo') return y + '.' + mo;
    if (tf === '1w' || tf === '1d') return y + '.' + mo + '.' + da;
    return mo + '.' + da + ' ' + hh + ':' + mi;
  }
  function tfAxisLabel(t, tf) {
    var d = kstDate(t);
    if (tf === '1y') return String(d.getUTCFullYear());
    if (tf === '1mo') return String(d.getUTCFullYear()).slice(2) + '.' + pad2(d.getUTCMonth() + 1);
    if (tf === '1w' || tf === '1d') return pad2(d.getUTCMonth() + 1) + '/' + pad2(d.getUTCDate());
    return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes());
  }
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function hashStr(s) { var h = 2166136261; s = String(s); for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function fmtInt(n) { return isFinite(n) ? Math.round(n).toLocaleString('ko-KR') : '-'; }
  function fmtWon(n) { return isFinite(n) ? Math.round(n).toLocaleString('ko-KR') + '원' : '-'; }
  function fmtSignedWon(n) {
    if (!isFinite(n)) return '-';
    var r = Math.round(n);
    return (r > 0 ? '+' : r < 0 ? '-' : '') + Math.abs(r).toLocaleString('ko-KR') + '원';
  }
  function fmtShortWon(n) {
    if (!isFinite(n)) return '-';
    var a = Math.abs(n), sign = n < 0 ? '-' : (n > 0 ? '+' : '');
    if (a >= 1e8) return sign + (a / 1e8).toFixed(2) + '억원';
    if (a >= 1e4) return sign + Math.round(a / 1e4).toLocaleString('ko-KR') + '만원';
    return fmtSignedWon(n);
  }
  function fmtPct(v, digits) {
    if (!isFinite(v)) return '-';
    var d = digits == null ? 2 : digits;
    var f = Math.pow(10, d);
    var r = Math.round(v * f) / f;
    if (r === 0) r = 0;
    return (r > 0 ? '+' : '') + r.toFixed(d) + '%';
  }
  function fmtQty(q) {
    if (!isFinite(q)) return '-';
    var abs = Math.abs(q);
    if (abs >= 1000) return q.toLocaleString('ko-KR', { maximumFractionDigits: 2 });
    if (abs >= 1) return q.toLocaleString('ko-KR', { maximumFractionDigits: 3 });
    return q.toLocaleString('ko-KR', { maximumFractionDigits: 6 });
  }
  function coinDp(p) { return p >= 100 ? 0 : (p >= 10 ? 1 : 2); }
  function priceStr(item, p) {
    if (!(p > 0)) return '-';
    if (item.kind === 'coin') return Math.round(p).toLocaleString('ko-KR') + '원';
    if (item.market === 'US') return '$' + p.toFixed(2);
    return Math.round(p).toLocaleString('ko-KR') + '원';
  }
  function axisStr(item, p) {
    if (!isFinite(p)) return '';
    if (item.kind === 'coin') { var dp = p >= 100 ? 0 : (p >= 10 ? 1 : 2); return Math.round(p).toLocaleString('ko-KR'); }
    if (item.market === 'US') return '$' + (p >= 100 ? p.toFixed(1) : p.toFixed(2));
    return Math.round(p).toLocaleString('ko-KR');
  }
  function signedBy(cmp, raw) {
    var v = num(raw); if (!isFinite(v)) return NaN;
    var code = String(cmp || '');
    if (code === '4' || code === '5' || code === 'LOWER_LIMIT' || code === 'FALLING') return -Math.abs(v);
    if (code === '1' || code === '2' || code === 'UPPER_LIMIT' || code === 'RISING') return Math.abs(v);
    if (code === '3' || code === 'STEADY' || code === 'UNCHANGED') return 0;
    return v;
  }
  function toneCls(v) { var r = Math.round((v || 0) * 100) / 100; if (r === 0) r = 0; return r > 0 ? 'up' : (r < 0 ? 'down' : 'flat'); }
  function lsGet(k, d) { try { var s = localStorage.getItem(k); return s == null ? d : JSON.parse(s); } catch (_) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (_) { return false; } }
  function lsDel(k) { try { localStorage.removeItem(k); } catch (_) {} }
  /* v4.12.38 · 전역 닉네임(ml_nickname.js) — 없으면 빈 문자열 */
  function mLNick() {
    try { if (window.MLNick && typeof window.MLNick.get === 'function') return String(window.MLNick.get() || '').trim(); } catch (_) {}
    return '';
  }
  /* v1.5.0 · 🏆 주간 랭킹 — 익명 브라우저 UUID · 닉네임(전역 MLNick, 없으면 익명개미XXXX) · 주차 라벨 */
  function rankUid() {
    var u = '';
    try { u = String(localStorage.getItem(RANK_UID_KEY) || ''); } catch (_) {}
    if (/^[A-Za-z0-9_-]{8,64}$/.test(u)) return u;
    var g = '';
    try { if (window.crypto && typeof window.crypto.randomUUID === 'function') g = window.crypto.randomUUID().replace(/-/g, ''); } catch (_) {}
    if (!g) { g = ''; for (var i = 0; i < 32; i++) g += Math.floor(Math.random() * 16).toString(16); }
    u = 'u' + g.slice(0, 31);
    try { localStorage.setItem(RANK_UID_KEY, u); } catch (_) {}
    return u;
  }
  function rankNick() {
    var n = mLNick();
    if (n) return n;
    var f = '';
    try { f = String(localStorage.getItem(RANK_NICK_KEY) || ''); } catch (_) {}
    if (!/^익명개미\d{4}$/.test(f)) {
      f = '익명개미' + ('000' + Math.floor(Math.random() * 10000)).slice(-4);
      try { localStorage.setItem(RANK_NICK_KEY, f); } catch (_) {}
    }
    return f;
  }
  function rankWeekLocal() {
    /* 서버 paperRankLabel 과 같은 규칙 — 이번 주 월요일 기준 ISO 주(YYYY-Www) + 목요일 날짜로 월·주차 라벨 */
    var d = kstDate(Date.now());
    var date = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
    var dow = date.getUTCDay() || 7;
    var mon = new Date(date.getTime() - (dow - 1) * 86400000);
    var thu = new Date(mon.getTime() + 3 * 86400000);
    var y = thu.getUTCFullYear();
    var wk = Math.ceil(((thu.getTime() - Date.UTC(y, 0, 1)) / 86400000 + 1) / 7);
    return { key: y + '-W' + pad2(wk), label: y + '년 ' + (thu.getUTCMonth() + 1) + '월 ' + Math.ceil(thu.getUTCDate() / 7) + '주차' };
  }
  function rankTone(v) { var x = Math.round((v || 0) * 100) / 100; if (x === 0) x = 0; return x > 0 ? 'up' : (x < 0 ? 'down' : 'flat'); }
  function rankShortAsset(v) {
    if (!isFinite(v) || v <= 0) return '-';
    if (v >= 1e8) return (v / 1e8).toFixed(2) + '억';
    if (v >= 1e4) return Math.round(v / 1e4).toLocaleString('ko-KR') + '만';
    return Math.round(v).toLocaleString('ko-KR');
  }

  /* ────────────────────────────────────────────────────────────────
     1) 종목 유니버스 (인기 대표 종목 · 폴백 시세 포함)
     ──────────────────────────────────────────────────────────────── */
  var UNIVERSE = [
    /* 국장 */
    { id: 'samsung', kind: 'stock', market: 'KR', name: '삼성전자', tk: '005930', dp: 0, fb: 179500, fbPrev: 178900 },
    { id: 'hynix', kind: 'stock', market: 'KR', name: 'SK하이닉스', tk: '000660', dp: 0, fb: 1185000, fbPrev: 1182000 },
    { id: 'hyundai', kind: 'stock', market: 'KR', name: '현대차', tk: '005380', dp: 0, fb: 318500, fbPrev: 316000 },
    { id: 'ecopro', kind: 'stock', market: 'KR', name: '에코프로', tk: '086520', dp: 0, fb: 71800, fbPrev: 71500 },
    { id: 'kakao', kind: 'stock', market: 'KR', name: '카카오', tk: '035720', dp: 0, fb: 30400, fbPrev: 30400 },
    { id: 'kia', kind: 'stock', market: 'KR', name: '기아', tk: '000270', dp: 0, fb: 107400, fbPrev: 107000 },
    { id: 'naver', kind: 'stock', market: 'KR', name: 'NAVER', tk: '035420', dp: 0, fb: 155800, fbPrev: 155800 },
    { id: 'celltrion', kind: 'stock', market: 'KR', name: '셀트리온', tk: '068270', dp: 0, fb: 215000, fbPrev: 213500 },
    /* 미장 */
    { id: 'nvda', kind: 'stock', market: 'US', name: '엔비디아', tk: 'NVDA', dp: 2, fb: 134.93, fbPrev: 141.44 },
    { id: 'tsla', kind: 'stock', market: 'US', name: '테슬라', tk: 'TSLA', dp: 2, fb: 392.16, fbPrev: 391.54 },
    { id: 'aapl', kind: 'stock', market: 'US', name: '애플', tk: 'AAPL', dp: 2, fb: 341.54, fbPrev: 342.02 },
    { id: 'msft', kind: 'stock', market: 'US', name: '마이크로소프트', tk: 'MSFT', dp: 2, fb: 458.91, fbPrev: 458.77 },
    { id: 'pltr', kind: 'stock', market: 'US', name: '팔란티어', tk: 'PLTR', dp: 2, fb: 205.75, fbPrev: 207.03 },
    { id: 'amzn', kind: 'stock', market: 'US', name: '아마존', tk: 'AMZN', dp: 2, fb: 272.83, fbPrev: 269.62 },
    { id: 'googl', kind: 'stock', market: 'US', name: '알파벳', tk: 'GOOGL', dp: 2, fb: 289.92, fbPrev: 290.15 },
    { id: 'meta', kind: 'stock', market: 'US', name: '메타', tk: 'META', dp: 2, fb: 732.04, fbPrev: 722.49 },
    /* 코인 (업비트 원화마켓) */
    { id: 'btc', kind: 'coin', market: 'COIN', name: '비트코인', tk: 'BTC', bsym: 'BTCUSDT', dp: 0, fb: 64690000, fbPrev: 61074000 },
    { id: 'eth', kind: 'coin', market: 'COIN', name: '이더리움', tk: 'ETH', bsym: 'ETHUSDT', dp: 0, fb: 2087000, fbPrev: 2016000 },
    { id: 'sol', kind: 'coin', market: 'COIN', name: '솔라나', tk: 'SOL', bsym: 'SOLUSDT', dp: 0, fb: 81500, fbPrev: 78700 },
    { id: 'xrp', kind: 'coin', market: 'COIN', name: '리플', tk: 'XRP', bsym: 'XRPUSDT', dp: 0, fb: 1051, fbPrev: 1023 },
    { id: 'doge', kind: 'coin', market: 'COIN', name: '도지코인', tk: 'DOGE', bsym: 'DOGEUSDT', dp: 1, fb: 68.7, fbPrev: 64.7 }
  ];
  var SYM = {};
  var KR_BY_TK = {}, US_BY_TK = {}, UP2ID = {}, BSYM2ID = {};
  var STOCK_KR = [], STOCK_US = [], COINS = [];
  UNIVERSE.forEach(function (it) {
    SYM[it.id] = it;
    if (it.kind === 'stock' && it.market === 'KR') { STOCK_KR.push(it); KR_BY_TK[it.tk] = it; }
    if (it.kind === 'stock' && it.market === 'US') { STOCK_US.push(it); US_BY_TK[it.tk] = it; }
    if (it.kind === 'coin') { COINS.push(it); UP2ID['KRW-' + it.tk] = it.id; BSYM2ID[it.bsym] = it.id; }
  });
  var FX_FB = 1336.89;
  var fxUsdKrw = FX_FB;
  var fxTs = 0;

  /* 시세 저장소 — v1.4.0 부터 종목 메타의 참고값(fb)은 '가짜 시세'다.
     real:false 인 값은 화면 참고용으로만 쓰고, 손익 계산·주문·차트에는 절대 쓰지 않는다 */
  var quotes = {};
  var FALLBACK_QUOTE = function (it) {
    return {
      p: it.fb || 0, prev: it.fbPrev || 0, pc: (it.fbPrev > 0) ? ((it.fb / it.fbPrev - 1) * 100) : 0,
      ts: 0, src: 'FALLBACK', live: false, real: false, sessionOpen: false, mst: ''
    };
  };
  UNIVERSE.forEach(function (it) { quotes[it.id] = FALLBACK_QUOTE(it); });

  function priceKrw(item, p) {
    if (!(p > 0)) return NaN;
    if (item.kind === 'stock' && item.market === 'US') return p * fxUsdKrw;
    return p;
  }

  /* ────────────────────────────────────────────────────────────────
     1b) v1.3.0 · 동적 종목 레지스트리 — 검색으로 추가한 비고정 종목(국장·미장·코인)
     · SYM·코드맵·quotes 에 등록하고 localStorage 'ml.paper.syms.v1' 에 저장한다
     · 새로고침 뒤에도 보유 포지션·미체결 주문의 종목이 살아 있게 복원한다
     ──────────────────────────────────────────────────────────────── */
  var DYN_KEY = 'ml.paper.syms.v1';
  var COIN_BY_SYM = {};
  var DYN = { KR: [], US: [], COIN: [] };
  COINS.forEach(function (it) { COIN_BY_SYM[it.tk] = it; });
  function dynMeta(it) {
    return { id: it.id, kind: it.kind, market: it.market, name: it.name, tk: it.tk, bsym: it.bsym || '', dp: it.dp || 0, fb: it.fb || 0, fbPrev: it.fbPrev || 0, ex: it.ex || '' };
  }
  function saveDynStore() {
    var out = {};
    Object.keys(SYM).forEach(function (id) { var it = SYM[id]; if (it && it.dyn) out[id] = dynMeta(it); });
    lsSet(DYN_KEY, out);
  }
  function ensureSym(it, persist) {
    if (!it || !it.id) return null;
    if (!SYM[it.id]) SYM[it.id] = it;
    var cur = SYM[it.id];
    if (cur.kind === 'coin') {
      COIN_BY_SYM[cur.tk] = cur; UP2ID['KRW-' + cur.tk] = cur.id;
      if (cur.bsym) BSYM2ID[cur.bsym] = cur.id;
      if (COINS.indexOf(cur) < 0 && DYN.COIN.indexOf(cur.id) < 0) DYN.COIN.push(cur.id);
    } else if (cur.market === 'KR') {
      KR_BY_TK[cur.tk] = cur;
      if (STOCK_KR.indexOf(cur) < 0 && DYN.KR.indexOf(cur.id) < 0) DYN.KR.push(cur.id);
    } else {
      US_BY_TK[cur.tk] = cur;
      if (STOCK_US.indexOf(cur) < 0 && DYN.US.indexOf(cur.id) < 0) DYN.US.push(cur.id);
    }
    if (!quotes[cur.id]) quotes[cur.id] = FALLBACK_QUOTE(cur);
    if (persist !== false) saveDynStore();
    return cur;
  }
  function restoreDynSyms() {
    var saved = lsGet(DYN_KEY, null);
    if (!saved || typeof saved !== 'object') return;
    Object.keys(saved).forEach(function (id) {
      var m = saved[id]; if (!m || !m.id || !m.kind) return;
      var it = Object.assign({ dyn: true, dp: 0, fb: 0, fbPrev: 0 }, m);
      if (it.kind === 'coin') it.bsym = it.bsym || '';
      ensureSym(it, false);
    });
  }
  /* 계좌에 남은 종목 id 가 레지스트리에 없으면(저장 손상 등) 최소 메타로 살려 둔다 — 포지션 유실 방지 */
  function keepAccountSymbols(a) {
    if (!a) return;
    [].concat(a.positions || [], a.pending || []).forEach(function (p) {
      if (!p || !p.symId || SYM[p.symId]) return;
      var isCoin = p.kind === 'coin';
      var tk = String(p.symId).replace(/^(kr_|us_|c_)/, '');
      ensureSym({ id: p.symId, kind: isCoin ? 'coin' : 'stock', market: isCoin ? 'COIN' : (/^us_/.test(p.symId) ? 'US' : 'KR'), name: p.name || tk || p.symId, tk: isCoin ? tk.toUpperCase() : tk, bsym: '', dp: 0, fb: 0, fbPrev: 0, dyn: true, ex: '' }, false);
    });
  }
  function activeStockItems(market) {
    var ids = {};
    if (ui.tab === 'stock' && ui.stockMarket === market && ui.stockSymId) ids[ui.stockSymId] = 1;
    (acc.positions || []).forEach(function (p) { if (p.kind === 'stock' && SYM[p.symId] && SYM[p.symId].market === market) ids[p.symId] = 1; });
    (acc.pending || []).forEach(function (o) { if (o.kind === 'stock' && SYM[o.symId] && SYM[o.symId].market === market) ids[o.symId] = 1; });
    var out = [];
    Object.keys(ids).forEach(function (id) { var it = SYM[id]; if (it && it.dyn && it.market === market) out.push(it); });
    return out;
  }
  function activeCoinItems() {
    var ids = {};
    if (ui.tab === 'coin' && ui.coinSymId) ids[ui.coinSymId] = 1;
    if (RT.symId) ids[RT.symId] = 1;
    (acc.positions || []).forEach(function (p) { if (p.kind === 'coin') ids[p.symId] = 1; });
    (acc.pending || []).forEach(function (o) { if (o.kind === 'coin') ids[o.symId] = 1; });
    var out = [];
    Object.keys(ids).forEach(function (id) { var it = SYM[id]; if (it && it.kind === 'coin' && it.dyn) out.push(it); });
    return out;
  }

  /* ────────────────────────────────────────────────────────────────
     2) 계좌(모의투자 지갑) 상태 · localStorage "ml.paper.v1"
     ──────────────────────────────────────────────────────────────── */
  function defaultAccount() {
    var now = Date.now();
    return {
      v: 1, cash: SEED, seed: SEED, positions: [], trades: [], realized: 0, pending: [],
      refillDate: '', snapshots: [{ t: now, v: SEED }], createdAt: now, updatedAt: now
    };
  }
  function normalizeAccount(a) {
    if (!a || typeof a !== 'object') return defaultAccount();
    if (typeof a.cash !== 'number' || !isFinite(a.cash)) a.cash = SEED;
    if (typeof a.realized !== 'number' || !isFinite(a.realized)) a.realized = 0;
    if (!Array.isArray(a.positions)) a.positions = [];
    if (!Array.isArray(a.trades)) a.trades = [];
    /* v1.1.0 · 지정가 미체결 주문 — 기존 계좌 데이터에 pending 이 없으면 [] 로 호환 */
    if (!Array.isArray(a.pending)) a.pending = [];
    if (!Array.isArray(a.snapshots) || !a.snapshots.length) a.snapshots = [{ t: Date.now(), v: a.cash }];
    if (typeof a.refillDate !== 'string') a.refillDate = '';
    a.seed = SEED; a.v = 1;
    /* 알 수 없는 종목 포지션은 정리 */
    a.positions = a.positions.filter(function (p) { return p && SYM[p.symId] && p.qty > 0; });
    a.pending = a.pending.filter(function (o) {
      return o && o.id && SYM[o.symId] && isNum(o.limit) && o.limit > 0 && (o.kind === 'stock' || o.kind === 'coin')
        && (o.side === 'buy' || o.side === 'sell' || o.side === 'long' || o.side === 'short') && isNum(o.qty) && o.qty > 0;
    });
    /* v4.12.52 · 증거금 모드 마이그레이션 — 기존 저장 포지션·미체결 주문은 격리(isolated)로 안전 승계(교차는 신규 주문부터) */
    a.positions.forEach(function (p) { if (p && p.kind === 'coin' && p.marginMode !== 'cross' && p.marginMode !== 'isolated') p.marginMode = 'isolated'; });
    a.pending.forEach(function (o) { if (o && o.kind === 'coin' && o.marginMode !== 'cross' && o.marginMode !== 'isolated') o.marginMode = 'isolated'; });
    return a;
  }
  restoreDynSyms();
  var acc = normalizeAccount(lsGet(STORE_KEY, null));
  keepAccountSymbols(acc);
  acc = normalizeAccount(acc);
  var accSaveT = 0;
  function saveAcc(now) {
    acc.updatedAt = Date.now();
    if (now === true) { lsSet(STORE_KEY, acc); accSaveT = Date.now(); return; }
    if (Date.now() - accSaveT < 200) return;
    accSaveT = Date.now();
    lsSet(STORE_KEY, acc);
  }
  function resetAccount(silent) {
    acc = defaultAccount();
    lsSet(STORE_KEY, acc);
    if (!silent) afterOrderChange();
    return acc;
  }
  function newPid() { return 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6); }
  function addTrade(t) {
    t.id = t.id || ('t' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5));
    acc.trades.push(t);
    if (acc.trades.length > MAX_TRADES) acc.trades.splice(0, acc.trades.length - MAX_TRADES);
  }
  function recordSnapshot(force) {
    var eq = Math.round(totalSummary().total);
    var last = acc.snapshots[acc.snapshots.length - 1];
    if (last && !force && Math.abs(eq - last.v) < 1 && Date.now() - last.t < 25000) return;
    if (last && force && Date.now() - last.t < 1200 && eq === last.v) return;
    acc.snapshots.push({ t: Date.now(), v: eq });
    if (acc.snapshots.length > MAX_SNAPS) acc.snapshots.splice(0, acc.snapshots.length - MAX_SNAPS);
  }

  /* ── 포지션 계산 ─────────────────────────────────────────────── */
  function coinPnl(p, price) {
    var diff = p.side === 'long' ? (price - p.entry) : (p.entry - price);
    return diff * p.qty;
  }
  function calcLiq(side, entry, lev) {
    if (!(entry > 0)) return 0;
    if (lev <= 1) return side === 'long' ? 0 : entry * 2;
    return side === 'long' ? entry * (1 - 1 / lev) : entry * (1 + 1 / lev);
  }
  function posValue(p) {
    var item = SYM[p.symId], q = quotes[p.symId];
    if (p.kind === 'stock') {
      if (!q || !q.real || !(q.p > 0)) return p.cost || 0;   /* v1.4.0 · 가짜 폴백 값으로 평가하지 않는다 */
      return p.qty * priceKrw(item, q.p);
    }
    var price = (q && q.real && q.p > 0) ? q.p : p.entry;
    if (posMode(p) === 'cross') return p.margin + coinPnl(p, price);   /* 교차는 손실이 자기 증거금을 넘을 수 있다 — 풀 전체가 담보 */
    return Math.max(0, p.margin + coinPnl(p, price));
  }
  function posCost(p) { return p.kind === 'stock' ? p.cost : p.margin; }
  /* ── v4.12.52 · [교차 | 격리] 2모드 증거금 ─────────────────────
     · 격리(isolated): 기존 로직 그대로 — 그 포지션에 묶인 margin 만 담보 · 개별 청산가 · 배율 변경 시 차액 현금 반환/차감
     · 교차(cross): 가용 현금 + 모든 교차 포지션의 묶인 증거금 + 교차 미실현 손익 = '교차 풀' 전체가 담보(주식 보유분 제외)
       - 배율 변경은 '필요 증거금 한도'만 갱신 → 여유 증거금만 늘고 청산가·현금은 그대로(추가 주문 전까지)
       - 교차 풀이 0 이하로 소진되면 교차 포지션 전부 강제청산(격리 포지션·현금·주식은 무사) */
  function posMode(p) { return p && p.marginMode === 'cross' ? 'cross' : 'isolated'; }
  function modeLabel(m) { return m === 'cross' ? '교차' : '격리'; }
  function curPriceOf(p) { var q = quotes[p.symId]; return (q && q.real && q.p > 0) ? q.p : p.entry; }
  function pendingCrossReserve() {
    var r = 0;
    for (var i = 0; i < acc.pending.length; i++) {
      var o = acc.pending[i];
      if (o && o.kind === 'coin' && o.marginMode === 'cross') r += (o.margin || 0);
    }
    return r;
  }
  /* 교차 풀 = 주문가능 현금 + 모든 교차 포지션 미실현 손익 − 미체결 교차 주문 예약분 (교차 증거금은 현금에서 빼지 않고 '필요 증거금 한도'로만 잡는다) */
  function crossPoolOf() {
    var pool = acc.cash - pendingCrossReserve();
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind === 'coin' && posMode(p) === 'cross') pool += coinPnl(p, curPriceOf(p));
    }
    return pool;
  }
  function crossReqOf(p) { var lev = p.leverage > 0 ? p.leverage : 1; return p.qty * p.entry / lev; }
  function crossInfo() {
    var pool = acc.cash - pendingCrossReserve(), req = 0, locked = 0, n = 0, isoN = 0;
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind !== 'coin') continue;
      if (posMode(p) === 'cross') { pool += coinPnl(p, curPriceOf(p)); req += crossReqOf(p); n++; }
      else { locked += p.margin; isoN++; }
    }
    var free = Math.max(0, pool - req);
    return { pool: pool, req: req, free: free, locked: locked, n: n, isoN: isoN, net: pool - req };
  }
  function crossFree() { return crossInfo().free; }
  function orderBaseCash() {
    /* 격리 주문도 교차 필요 증거금을 깨지 않는 한도 안에서만 — 교차 포지션이 없으면 그대로 가용 현금 */
    var cf = crossFree();
    return ui.marginMode === 'cross' ? cf : Math.min(acc.cash, cf);
  }
  /* 이 코인의 교차 청산가 — 다른 코인 손익은 고정하고 '이 코인 가격'만 움직여 교차 풀이 0이 되는 가격.
     풀(price) = B + Q·price − C · B = 주문가능 현금 − 교차 예약 + (다른 코인 교차 손익) · Q = Σ롱 qty − Σ숏 qty · C = Σ롱 qty·entry − Σ숏 qty·entry */
  function crossLiqForCoin(symId) {
    var B = acc.cash - pendingCrossReserve(), Q = 0, C = 0, any = false;
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind !== 'coin' || posMode(p) !== 'cross') continue;
      any = true;
      if (p.symId === symId) {
        if (p.side === 'long') { Q += p.qty; C += p.qty * p.entry; }
        else { Q -= p.qty; C -= p.qty * p.entry; }
      } else { B += coinPnl(p, curPriceOf(p)); }
    }
    if (!any || Math.abs(Q) < 1e-12) return 0;
    var lp = (C - B) / Q;
    return (isFinite(lp) && lp > 0) ? lp : 0;
  }
  function syncCrossLiq() {
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind === 'coin' && posMode(p) === 'cross') p.liq = crossLiqForCoin(p.symId);
    }
  }
  /* v4.12.54 · 이 코인·이 방향에 실제로 있는 교차 포지션의 합산 청산가 (없으면 0) — 주문 패널의 단일 진실 */
  function crossSideLiq(symId, side) {
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind === 'coin' && posMode(p) === 'cross' && p.symId === symId && p.side === side && p.qty > 0) return crossLiqForCoin(symId);
    }
    return 0;
  }
  function posLiqPrice(p) {
    if (!p || p.kind !== 'coin') return 0;
    if (posMode(p) === 'cross') return crossLiqForCoin(p.symId);
    return p.liq;
  }
  /* 새 교차 주문을 넣는다고 가정했을 때의 합산 청산가(이 코인 기존 교차 포지션 + 새 주문) */
  function crossPreviewLiq(symId, side, lev, margin, price) {
    if (!(price > 0) || !(margin > 0)) return 0;
    var B = acc.cash - pendingCrossReserve(), Q = 0, C = 0;
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind !== 'coin' || posMode(p) !== 'cross') continue;
      if (p.symId === symId) {
        if (p.side === 'long') { Q += p.qty; C += p.qty * p.entry; }
        else { Q -= p.qty; C -= p.qty * p.entry; }
      } else { B += coinPnl(p, curPriceOf(p)); }
    }
    var qty = margin * lev / price;
    if (side === 'long') { Q += qty; C += qty * price; } else { Q -= qty; C -= qty * price; }
    if (Math.abs(Q) < 1e-12) return 0;
    var lp = (C - B) / Q;
    return (isFinite(lp) && lp > 0) ? lp : 0;
  }
  function posPnl(p) {
    if (p.kind === 'stock') return posValue(p) - p.cost;
    var q = quotes[p.symId]; var price = (q && q.real && q.p > 0) ? q.p : p.entry;
    return coinPnl(p, price);
  }
  function posPnlPct(p) {
    var c = posCost(p); if (!(c > 0)) return 0;
    if (p.kind === 'coin') {
      var q = quotes[p.symId]; var price = (q && q.real && q.p > 0) ? q.p : p.entry;
      var diff = p.side === 'long' ? (price - p.entry) : (p.entry - price);
      return p.entry > 0 ? diff / p.entry * 100 * p.leverage : 0;   /* 증거금 대비 수익률 (레버리지 반영) */
    }
    return posPnl(p) / c * 100;
  }
  function totalSummary() {
    var stockVal = 0, isoVal = 0, crossPnl = 0, crossM = 0, cost = 0;
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind === 'stock') { stockVal += posValue(p); cost += p.cost; }
      else if (posMode(p) === 'cross') { crossPnl += posPnl(p); crossM += p.margin; cost += p.margin; }   /* 교차: 증거금은 현금에서 안 빠지고 필요 한도로만 — 평가손익만 반영 */
      else { isoVal += posValue(p); cost += p.margin; }
    }
    /* v1.1.0 · 지정가 미체결 주문 예약분 — 현금 예약(매수·코인 증거금)은 현금성으로, 매도 예약 주식은 평가액·매입으로
       v4.12.52 · 교차 미체결 주문은 현금을 예약 차감하지 않는다(여유 증거금에서만 예약) */
    var lockedCash = 0;
    for (var j = 0; j < acc.pending.length; j++) {
      var o = acc.pending[j];
      if (o.kind === 'stock' && o.side === 'sell') {
        stockVal += pendingLockValue(o); cost += (o.costPart || 0);
      } else if (o.kind === 'coin' && o.marginMode === 'cross') {
        /* 현금 차감 없음 */
      } else {
        lockedCash += (o.reserve || o.margin || 0);
      }
    }
    var coinVal = isoVal + crossM + crossPnl;          /* 코인 평가금액 표시(교차 = 증거금 + 손익) */
    var evalSum = stockVal + coinVal;
    var cashPart = Math.max(0, acc.cash + lockedCash - crossM);   /* 교차 증거금 몫은 코인으로 분류 */
    var total = acc.cash + lockedCash + stockVal + isoVal + crossPnl;
    var pnl = evalSum - cost;
    var retPct = SEED > 0 ? (total - SEED) / SEED * 100 : 0;
    /* v4.12.54 · 주문가능 = 지금 실제로 새 주문에 쓸 수 있는 돈 = min(예수금, 교차 여유 증거금).
       교차 증거금은 현금에서 빠지지 않지만 필요 한도가 잡혀 있어, 전액 베팅 뒤에는 예수금 1억이어도 주문가능은 0원이다. */
    var ciForOrd = crossInfo();
    var orderable = Math.max(0, Math.min(acc.cash, ciForOrd.free));
    return {
      total: total, cash: acc.cash, orderable: orderable, locked: lockedCash, stockVal: stockVal, coinVal: coinVal, cost: cost, evalSum: evalSum,
      pnl: pnl, pnlPct: cost > 0 ? pnl / cost * 100 : 0, retPct: retPct, realized: acc.realized,
      alloc: {
        stock: total > 0 ? stockVal / total * 100 : 0,
        coin: total > 0 ? coinVal / total * 100 : 0,
        cash: total > 0 ? cashPart / total * 100 : 100
      }
    };
  }
  function closedTradeStats() {
    var closed = acc.trades.filter(function (t) { return t.pnl != null && isFinite(t.pnl); });
    var wins = closed.filter(function (t) { return t.pnl > 0; }).length;
    var best = null, worst = null;
    for (var i = 0; i < closed.length; i++) {
      if (!best || closed[i].pnl > best.pnl) best = closed[i];
      if (!worst || closed[i].pnl < worst.pnl) worst = closed[i];
    }
    return {
      count: tradeCount(), closedN: closed.length, wins: wins,
      winRate: closed.length ? wins / closed.length * 100 : NaN,
      best: best, worst: worst, sumPnl: closed.reduce(function (s, t) { return s + t.pnl; }, 0)
    };
  }
  /* v4.12.54 · 총 거래 횟수 — 배율 변경(lev) 기록은 거래 횟수에 넣지 않는다(내역에는 남기되 횟수·랭킹에서 제외) */
  function tradeCount() {
    var n = 0;
    for (var i = 0; i < acc.trades.length; i++) { var t = acc.trades[i]; if (t && t.type !== 'lev') n++; }
    return n;
  }

  /* ── v1.1.0 · 지정가 주문(미체결 예약 → 자동 체결 · 취소 환불) ─────
     pending 항목: { id, ts, kind:'stock'|'coin', symId, name, side:'buy'|'sell'|'long'|'short',
                    leverage, limit, qty, reserve(현금 예약: 주식 매수 주문금액 / 코인 증거금),
                    margin, costPart(주식 매도 예약 매입금), fx, entry, fxAtOpen, openedAt, weightPct }
     · 매수·롱  체결: 현재가 <= 지정가   · 매도·숏  체결: 현재가 >= 지정가
     · 접수 시 현금은 이미 차감(예약) · 매도는 보유 수량·매입을 예약분만큼 분리 보관 · 취소 시 100% 환불·환원. */
  function newOid() { return 'o' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6); }
  function pendingLockValue(o) {
    if (o.kind === 'stock' && o.side === 'sell') {
      var item = SYM[o.symId], q = quotes[o.symId];
      var px = (item && q && q.p > 0) ? priceKrw(item, q.p) : o.limit;
      return o.qty * px;
    }
    return o.reserve || o.margin || 0;
  }
  function pendingHit(o) {
    var q = quotes[o.symId];
    if (!q || !(q.p > 0)) return false;
    if (o.side === 'buy' || o.side === 'long') return q.p <= o.limit;
    return q.p >= o.limit;
  }
  function pendingTag(o) {
    if (o.side === 'buy') return { cls: 'buy', txt: o.mkt ? '예약매수' : '지정매수' };
    if (o.side === 'sell') return { cls: 'sell', txt: o.mkt ? '예약매도' : '지정매도' };
    if (o.side === 'long') return { cls: 'long', txt: '롱 ' + o.leverage + '×' };
    return { cls: 'short', txt: '숏 ' + o.leverage + '×' };
  }
  function pendingFillText(o) {
    var item = SYM[o.symId] || { kind: o.kind, market: '', name: o.name, tk: '' };
    if (o.mkt) return '🎯 장 열림 체결! ' + item.name + ' ' + priceStr(item, o.limit) + (o.kind === 'coin' ? ' · ' + (o.side === 'long' ? '롱' : '숏') + ' ' + o.leverage + '×' : '');
    return '🎯 지정가 체결! ' + item.name + ' ' + priceStr(item, o.limit) + (o.kind === 'coin' ? ' · ' + (o.side === 'long' ? '롱' : '숏') + ' ' + o.leverage + '×' : '');
  }
  /* 예약해 둔 주문을 실제 포지션·거래 내역으로 반영한다(체결 시점 기준, 지정가로 체결). */
  function fillPending(o) {
    var item = SYM[o.symId];
    acc.pending = acc.pending.filter(function (x) { return x.id !== o.id; });
    if (!item) return { ok: false, msg: '' };
    if (o.kind === 'stock') {
      if (o.side === 'buy') {
        var ex = null;
        for (var i = 0; i < acc.positions.length; i++) { if (acc.positions[i].kind === 'stock' && acc.positions[i].symId === o.symId) { ex = acc.positions[i]; break; } }
        if (ex) {
          ex.entry = (ex.entry * ex.qty + o.limit * o.qty) / (ex.qty + o.qty);
          ex.qty += o.qty; ex.cost += o.reserve;
        } else {
          acc.positions.push({
            pid: newPid(), kind: 'stock', symId: o.symId, side: 'long', qty: o.qty, entry: o.limit,
            cost: o.reserve, fxAtOpen: o.fx || 1, leverage: 1, openedAt: Date.now()
          });
        }
        addTrade({
          ts: Date.now(), type: 'buy', kind: 'stock', symId: o.symId, name: item.name, side: 'long', leverage: 1,
          qty: o.qty, price: o.limit, amount: o.reserve, fx: o.fx || 1, limit: true
        });
      } else {
        var proceeds = o.qty * o.limit * (o.fx || 1);
        var pnl = proceeds - o.costPart;
        var pnlPct = o.costPart > 0 ? pnl / o.costPart * 100 : 0;
        acc.cash += proceeds; acc.realized += pnl;
        addTrade({
          ts: Date.now(), type: 'sell', kind: 'stock', symId: o.symId, name: item.name, side: 'long', leverage: 1,
          qty: o.qty, price: o.limit, amount: proceeds, pnl: pnl, pnlPct: pnlPct, fx: o.fx || 1, limit: true
        });
      }
    } else {
      var pmode = o.marginMode === 'cross' ? 'cross' : 'isolated';
      var liq = pmode === 'isolated' ? calcLiq(o.side, o.limit, o.leverage) : 0;
      var np = {
        pid: newPid(), kind: 'coin', symId: o.symId, side: o.side, qty: o.qty, entry: o.limit,
        leverage: o.leverage, margin: o.margin, liq: liq, marginMode: pmode, openedAt: Date.now()
      };
      acc.positions.push(np);
      if (pmode === 'cross') { syncCrossLiq(); liq = np.liq; }
      addTrade({
        ts: Date.now(), type: 'open', kind: 'coin', symId: o.symId, name: item.name, side: o.side, leverage: o.leverage,
        qty: o.qty, price: o.limit, amount: o.margin, notional: o.margin * o.leverage, liq: liq, limit: true,
        marginMode: pmode, mode: modeLabel(pmode)
      });
    }
    return { ok: true, msg: pendingFillText(o), id: o.id };
  }
  /* 실시간 틱·폴링마다 호출 — 조건을 만족한 미체결 주문을 자동 체결 */
  function checkPendingOrders() {
    if (!acc.pending.length) return 0;
    var filled = [], list = acc.pending.slice();
    for (var i = 0; i < list.length; i++) {
      var o = list[i];
      if (o.kind === 'coin' && !quoteFresh(o.symId)) continue;   /* v1.4.0 · 시세 재연결 중에는 지정가 체결을 미룬다 */
      /* v4.12.68 · 주식은 그 시장이 지금 열려 있을 때만 체결 — 장 마감·휴장 중에 쌓인 '예약' 주문은 장이 열린 뒤 현재가로 */
      if (o.kind === 'stock') {
        if (!stockMarketOpenNow(SYM[o.symId])) continue;
        if (o.mkt) {
          var mq = quotes[o.symId];
          if (!mq || !(mq.p > 0)) continue;
          o.limit = mq.p;
          if (o.side === 'buy') { var pk2 = priceKrw(SYM[o.symId], mq.p); if (pk2 > 0) o.qty = o.reserve / pk2; }
        }
      }
      if (!pendingHit(o)) continue;
      var still = acc.pending.some(function (x) { return x.id === o.id; });
      if (!still) continue;
      filled.push(fillPending(o));
    }
    if (filled.length) {
      afterOrderChange(true);
      for (var k = 0; k < filled.length; k++) toast(filled[k].msg);
    }
    return filled.length;
  }
  function placeStockLimit(item, action, weightPct, limitRaw) {
    var q = quotes[item.id];
    if (!q || !(q.p > 0)) return { ok: false, msg: '시세를 불러오는 중이에요. 잠시만요!' };
    var limit = num(limitRaw);
    if (!(limit > 0)) return { ok: false, msg: '지정가를 입력해 주세요' };
    limit = item.market === 'US' ? Math.round(limit * 100) / 100 : Math.round(limit);
    if (!(limit > 0)) return { ok: false, msg: '지정가를 올바르게 입력해 주세요' };
    var fx = item.market === 'US' ? fxUsdKrw : 1;
    if (!(fx > 0)) return { ok: false, msg: '환율을 불러오는 중이에요' };
    if (action === 'buy') {
      var spend = Math.floor(acc.cash * clamp(weightPct, 1, 100) / 100);
      if (spend < 1000) return { ok: false, msg: '주문 가능한 현금이 부족해요' };
      var pk = priceKrw(item, limit);
      if (!(pk > 0)) return { ok: false, msg: '환율을 불러오는 중이에요' };
      var qty = spend / pk;
      acc.cash -= spend;                      /* 주문 금액 예약 차감(취소 시 100% 환불) */
      var o = {
        id: newOid(), ts: Date.now(), kind: 'stock', symId: item.id, name: item.name, side: 'buy', leverage: 1,
        limit: limit, qty: qty, reserve: spend, fx: fx, weightPct: weightPct
      };
      acc.pending.push(o);
      /* v4.12.68 · 장 마감·휴장 중이면 즉시 체결하지 않고 '장 열리면 체결(예약)' */
      if (!stockMarketOpenNow(item)) {
        afterOrderChange(true);
        return { ok: true, filled: false, reserved: true, id: o.id, msg: '⏳ 휴장 · 예약 주문 접수 (개장 후 체결) · ' + item.name + ' 지정가 ' + priceStr(item, limit) + ' · ' + fmtWon(spend) + '어치' };
      }
      if (pendingHit(o)) {
        var r = fillPending(o); afterOrderChange(true);
        return { ok: true, filled: true, id: o.id, msg: r.msg };
      }
      afterOrderChange(true);
      return { ok: true, filled: false, id: o.id, msg: '⏳ 지정가 매수 접수 · ' + item.name + ' ' + priceStr(item, limit) + ' · ' + fmtWon(spend) + '어치' };
    }
    /* sell — 보유 수량·매입을 예약분만큼 분리 (취소 시 원금 100% 환원) */
    var p = null;
    for (var i = 0; i < acc.positions.length; i++) { if (acc.positions[i].kind === 'stock' && acc.positions[i].symId === item.id) { p = acc.positions[i]; break; } }
    if (!p) return { ok: false, msg: '보유 중인 ' + item.name + ' 이(가) 없어요' };
    var w = clamp(weightPct, 1, 100) / 100;
    var sellQty = p.qty * w, costPart = p.cost * w;
    if (!(sellQty > 1e-12)) return { ok: false, msg: '매도할 수량이 부족해요' };
    var snap = { entry: p.entry, fxAtOpen: p.fxAtOpen || 1, openedAt: p.openedAt || Date.now() };
    p.qty -= sellQty; p.cost -= costPart;
    if (p.qty <= 1e-9 || p.cost <= 0.5) acc.positions = acc.positions.filter(function (x) { return x.pid !== p.pid; });
    var o2 = {
      id: newOid(), ts: Date.now(), kind: 'stock', symId: item.id, name: item.name, side: 'sell', leverage: 1,
      limit: limit, qty: sellQty, costPart: costPart, reserve: 0, fx: fx, weightPct: weightPct,
      entry: snap.entry, fxAtOpen: snap.fxAtOpen, openedAt: snap.openedAt
    };
    acc.pending.push(o2);
    if (!stockMarketOpenNow(item)) {
      afterOrderChange(true);
      return { ok: true, filled: false, reserved: true, id: o2.id, msg: '⏳ 휴장 · 예약 주문 접수 (개장 후 체결) · ' + item.name + ' 지정가 ' + priceStr(item, limit) + ' · ' + fmtQty(sellQty) + '주' };
    }
    if (pendingHit(o2)) {
      var r2 = fillPending(o2); afterOrderChange(true);
      return { ok: true, filled: true, id: o2.id, msg: r2.msg };
    }
    afterOrderChange(true);
    return { ok: true, filled: false, id: o2.id, msg: '⏳ 지정가 매도 접수 · ' + item.name + ' ' + priceStr(item, limit) + ' · ' + fmtQty(sellQty) + '주' };
  }
  function placeCoinLimit(item, side, lev, weightPct, limitRaw) {
    var q = quotes[item.id];
    if (!q || !q.real || !(q.p > 0) || !quoteFresh(item.id)) return { ok: false, msg: '📡 시세 재연결 중이에요. 잠시 후 다시 시도해 주세요' };
    lev = LEVERAGES.indexOf(lev) >= 0 ? lev : 1;
    var limit = num(limitRaw);
    if (!(limit > 0)) return { ok: false, msg: '지정가를 입력해 주세요' };
    limit = Math.round(limit);
    if (!(limit > 0)) return { ok: false, msg: '지정가를 올바르게 입력해 주세요' };
    var ck = coinMarginErr(weightPct);
    if (!ck.ok) return { ok: false, msg: ck.msg };
    var margin = ck.margin;
    var qty = margin * lev / limit;
    var pmode = ui.marginMode === 'isolated' ? 'isolated' : 'cross';
    var liq = pmode === 'isolated' ? calcLiq(side, limit, lev) : 0;
    if (pmode === 'isolated') acc.cash -= margin;   /* 격리만 현금 예약 차감(취소 시 100% 환불) · 교차는 여유 증거금 예약만 */
    var o = {
      id: newOid(), ts: Date.now(), kind: 'coin', symId: item.id, name: item.name, side: side, leverage: lev,
      limit: limit, qty: qty, margin: margin, reserve: pmode === 'isolated' ? margin : 0, liq: liq, weightPct: weightPct,
      marginMode: pmode, mode: modeLabel(pmode)
    };
    acc.pending.push(o);
    if (pendingHit(o)) {
      var r = fillPending(o); afterOrderChange(true);
      return { ok: true, filled: true, id: o.id, msg: r.msg };
    }
    afterOrderChange(true);
    return { ok: true, filled: false, id: o.id, msg: '⏳ 지정가 ' + (side === 'long' ? '롱' : '숏') + ' ' + lev + '배 접수 · ' + item.name + ' ' + priceStr(item, limit) + ' · 증거금 ' + fmtWon(margin) };
  }
  function cancelPending(id) {
    var o = null;
    for (var i = 0; i < acc.pending.length; i++) { if (acc.pending[i].id === id) { o = acc.pending[i]; break; } }
    if (!o) return { ok: false, msg: '이미 체결되었거나 취소된 주문이에요' };
    acc.pending = acc.pending.filter(function (x) { return x.id !== id; });
    var item = SYM[o.symId];
    var refundTxt;
    if (o.kind === 'stock' && o.side === 'buy') { acc.cash += o.reserve; refundTxt = fmtWon(o.reserve) + ' 환불'; }
    else if (o.kind === 'coin') {
      if (o.marginMode === 'cross') refundTxt = '교차 여유 증거금 ' + fmtWon(o.margin) + ' 예약 해제';
      else { acc.cash += o.margin; refundTxt = '증거금 ' + fmtWon(o.margin) + ' 환불'; }
    }
    else {
      /* 주식 매도 예약 — 수량·매입 원금 환원 */
      var ex = null;
      for (var j = 0; j < acc.positions.length; j++) { if (acc.positions[j].kind === 'stock' && acc.positions[j].symId === o.symId) { ex = acc.positions[j]; break; } }
      if (ex) {
        ex.entry = (ex.entry * ex.qty + o.entry * o.qty) / (ex.qty + o.qty);
        ex.qty += o.qty; ex.cost += o.costPart;
      } else {
        acc.positions.push({
          pid: newPid(), kind: 'stock', symId: o.symId, side: 'long', qty: o.qty, entry: o.entry || o.limit,
          cost: o.costPart, fxAtOpen: o.fxAtOpen || 1, leverage: 1, openedAt: o.openedAt || Date.now()
        });
      }
      refundTxt = fmtQty(o.qty) + '주 환원';
    }
    afterOrderChange(true);
    var clbl = o.mkt ? '예약 주문 취소' : '지정가 주문 취소';   /* v4.12.68 · 휴장 예약 주문 취소 문구 */
    toast('↩️ ' + clbl + ' · ' + (item ? item.name + ' ' : '') + refundTxt);
    return { ok: true, id: id, msg: clbl + ' · ' + refundTxt };
  }

  /* ── 주문 — 주식 (현물 1×) ───────────────────────────────────── */
  function buyStock(item, weightPct) {
    var q = quotes[item.id];
    if (!q || !(q.p > 0)) return { ok: false, msg: '시세를 불러오는 중이에요. 잠시만요!' };
    /* v4.12.68 · 장 마감·휴장 중 주식 즉시 체결 금지 → 장 열리면 체결(예약) */
    if (!stockMarketOpenNow(item)) return reserveStockOrder(item, 'buy', weightPct);
    var spend = Math.floor(acc.cash * clamp(weightPct, 1, 100) / 100);
    if (spend < 1000) return { ok: false, msg: '주문 가능한 현금이 부족해요' };
    var pk = priceKrw(item, q.p);
    if (!(pk > 0)) return { ok: false, msg: '환율을 불러오는 중이에요' };
    var qty = spend / pk;
    acc.cash -= spend;
    var ex = null;
    for (var i = 0; i < acc.positions.length; i++) { if (acc.positions[i].kind === 'stock' && acc.positions[i].symId === item.id) { ex = acc.positions[i]; break; } }
    if (ex) {
      ex.entry = (ex.entry * ex.qty + q.p * qty) / (ex.qty + qty);
      ex.qty += qty; ex.cost += spend;
    } else {
      acc.positions.push({
        pid: newPid(), kind: 'stock', symId: item.id, side: 'long', qty: qty, entry: q.p,
        cost: spend, fxAtOpen: item.market === 'US' ? fxUsdKrw : 1, leverage: 1, openedAt: Date.now()
      });
    }
    addTrade({
      ts: Date.now(), type: 'buy', kind: 'stock', symId: item.id, name: item.name, side: 'long', leverage: 1,
      qty: qty, price: q.p, amount: spend, fx: item.market === 'US' ? fxUsdKrw : 1
    });
    afterOrderChange();
    return { ok: true, msg: '✅ ' + item.name + ' ' + fmtWon(spend) + '어치 샀어요', qty: qty, spend: spend };
  }
  function sellStock(item, weightPct) {
    var q = quotes[item.id];
    if (!q || !(q.p > 0)) return { ok: false, msg: '시세를 불러오는 중이에요. 잠시만요!' };
    /* v4.12.68 · 장 마감·휴장 중 주식 즉시 체결 금지 → 장 열리면 체결(예약) */
    if (!stockMarketOpenNow(item)) return reserveStockOrder(item, 'sell', weightPct);
    var p = null;
    for (var i = 0; i < acc.positions.length; i++) { if (acc.positions[i].kind === 'stock' && acc.positions[i].symId === item.id) { p = acc.positions[i]; break; } }
    if (!p) return { ok: false, msg: '보유 중인 ' + item.name + ' 이(가) 없어요' };
    var w = clamp(weightPct, 1, 100) / 100;
    var sellQty = p.qty * w;
    var costPart = p.cost * w;
    var pk = priceKrw(item, q.p);
    var proceeds = sellQty * pk;
    var pnl = proceeds - costPart;
    var pnlPct = costPart > 0 ? pnl / costPart * 100 : 0;
    acc.cash += proceeds;
    acc.realized += pnl;
    p.qty -= sellQty; p.cost -= costPart;
    if (p.qty <= 1e-9 || p.cost <= 0.5) acc.positions = acc.positions.filter(function (x) { return x.pid !== p.pid; });
    addTrade({
      ts: Date.now(), type: 'sell', kind: 'stock', symId: item.id, name: item.name, side: 'long', leverage: 1,
      qty: sellQty, price: q.p, amount: proceeds, pnl: pnl, pnlPct: pnlPct, fx: item.market === 'US' ? fxUsdKrw : 1
    });
    afterOrderChange();
    return { ok: true, msg: '✅ ' + item.name + ' ' + fmtWon(proceeds) + '어치 팔았어요 (' + fmtSignedWon(pnl) + ')', qty: sellQty, proceeds: proceeds, pnl: pnl };
  }

  /* ── v4.12.68 · 장 마감·휴장 중 주식 주문 → '장 열리면 체결(예약)' ──────────────
     · 국장: 평일 09:00~15:30 KST · 주말·KRX 휴장일 휴장 · 미장: 평일 09:30~16:00 ET · 주말·미국 휴장일 · 크리스마스 이브 13:00 ET 조기 마감
     · 현금(매수)·수량(매도)은 예약해 두고 장이 열리면 현재가로 체결한다. 미체결 목록에서 취소 가능 · 코인은 24시간 즉시 체결 그대로 */
  var KR_HOL = { '2026-12-25': 1, '2026-12-31': 1, '2027-01-01': 1 };
  var US_HOL = { '2026-12-25': 1, '2027-01-01': 1 };
  function kstYmd(ms) {
    var d = new Date((ms || Date.now()) + 9 * 3600 * 1000); var p = function (n) { return (n < 10 ? '0' : '') + n; };
    return d.getUTCFullYear() + '-' + p(d.getUTCMonth() + 1) + '-' + p(d.getUTCDate());
  }
  function etParts(ms) {
    try {
      var f = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
      var o = {}; f.formatToParts(new Date(ms || Date.now())).forEach(function (x) { o[x.type] = x.value; });
      var dow = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(o.weekday);
      return { dow: dow, mins: (parseInt(o.hour, 10) % 24) * 60 + parseInt(o.minute, 10), ymd: o.year + '-' + o.month + '-' + o.day, m: +o.month, d: +o.day };
    } catch (_) { return { dow: 1, mins: 0, ymd: '', m: 0, d: 0 }; }
  }
  function stockMarketOpenNow(item) {
    if (!item || item.kind !== 'stock') return true;   /* 코인은 24시간 */
    var now = Date.now();
    if (item.market === 'US') {
      var e = etParts(now);
      if (e.dow === 0 || e.dow === 6) return false;
      if (US_HOL[e.ymd]) return false;
      if (e.m === 12 && e.d === 24 && e.mins >= 13 * 60) return false;
      return e.mins >= 570 && e.mins < 960;
    }
    var d = kstDate(now), day = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
    if (day === 0 || day === 6) return false;
    if (KR_HOL[kstYmd(now)]) return false;
    return mins >= 540 && mins < 930;   /* 09:00~15:30 KST */
  }
  /* ═════ v4.12.72 · 소라 P1-2 — 휴장·장외 '예약 전용 모드' 안내(실제 영업일 계산 · 하드코딩 금지) ═════
     · 국장: 다음 평일(KR_HOL 제외) 09:00 KST · 미장: 다음 평일(US_HOL 제외) 09:30 ET → KST 환산
     · 버튼 문구도 '휴장 · 예약(매수/매도)' 로 바뀌고, 주문은 open 시점에만 체결된다(reserveStockOrder) */
  var WD_KO = ['일', '월', '화', '수', '목', '금', '토'];
  function pad2n(n) { return (n < 10 ? '0' : '') + n; }
  function etOffsetMin(ms) {
    try {
      var parts = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', timeZoneName: 'shortOffset' }).formatToParts(new Date(ms));
      var z = '';
      parts.forEach(function (p) { if (p.type === 'timeZoneName') z = p.value; });
      var m = /GMT([+-])(\d{1,2})(?::?(\d{2}))?/.exec(z);
      if (!m) return -300;
      return (m[1] === '-' ? -1 : 1) * ((+m[2]) * 60 + (+(m[3] || 0)));
    } catch (_) { return -300; }
  }
  function nextStockOpen(item) {
    var now = Date.now();
    if (item && item.market === 'US') {
      var e0 = etParts(now);
      var pp = String(e0.ymd || '').split('-');
      if (pp.length === 3) {
        var baseU = Date.UTC(+pp[0], +pp[1] - 1, +pp[2]);
        for (var i = 0; i < 15; i++) {
          var dd = new Date(baseU + i * 86400000);
          var w = dd.getUTCDay();
          var ymd = dd.getUTCFullYear() + '-' + pad2n(dd.getUTCMonth() + 1) + '-' + pad2n(dd.getUTCDate());
          if (w === 0 || w === 6 || US_HOL[ymd]) continue;
          if (i === 0 && e0.mins >= 570) continue;            /* 오늘 09:30 ET 지나면 다음 거래일 */
          var etOpenUtc = Date.UTC(dd.getUTCFullYear(), dd.getUTCMonth(), dd.getUTCDate(), 9, 30) - etOffsetMin(now) * 60000;
          var k = new Date(etOpenUtc + 9 * 3600 * 1000);
          var kMd = pad2n(k.getUTCMonth() + 1) + '/' + pad2n(k.getUTCDate());
          return { us: true, ymd: ymd, dow: WD_KO[w], md: pad2n(dd.getUTCMonth() + 1) + '/' + pad2n(dd.getUTCDate()), kstMd: kMd,
            kstHm: pad2n(k.getUTCHours()) + ':' + pad2n(k.getUTCMinutes()), hm: '09:30 ET' };
        }
      }
      return null;
    }
    var d = kstDate(now), yy = d.getUTCFullYear(), mo = d.getUTCMonth(), da = d.getUTCDate();
    var dow = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
    var base = Date.UTC(yy, mo, da);
    for (var j = 0; j < 15; j++) {
      var dt = new Date(base + j * 86400000);
      var ww = dt.getUTCDay();
      var ymd2 = dt.getUTCFullYear() + '-' + pad2n(dt.getUTCMonth() + 1) + '-' + pad2n(dt.getUTCDate());
      if (ww === 0 || ww === 6 || KR_HOL[ymd2]) continue;
      if (j === 0 && mins >= 540) continue;                   /* 오늘 09:00 KST 지나면 다음 거래일 */
      return { us: false, ymd: ymd2, dow: WD_KO[ww], md: pad2n(dt.getUTCMonth() + 1) + '/' + pad2n(dt.getUTCDate()), today: j === 0, hm: '09:00' };
    }
    return null;
  }
  function stockSchedNotice(item) {
    if (!item || stockMarketOpenNow(item)) return '';
    var now = Date.now();
    var isUS = item.market === 'US';
    var reason;
    if (isUS) {
      var e = etParts(now);
      reason = (e.dow === 0 || e.dow === 6 || US_HOL[e.ymd]) ? '휴장' : '장 마감';
    } else {
      var k = kstDate(now), wd = k.getUTCDay(), mins = k.getUTCHours() * 60 + k.getUTCMinutes();
      reason = (wd === 0 || wd === 6 || KR_HOL[kstYmd(now)]) ? '휴장' : (mins < 540 ? '장 시작 전' : '장 마감');
    }
    var no = nextStockOpen(item);
    var todayTxt = '';
    if (isUS) { var e2 = etParts(now); todayTxt = e2.ymd ? e2.ymd.slice(5).replace('-', '/') : ''; }
    else { var t2 = kstYmd(now); todayTxt = t2.slice(5).replace('-', '/'); }
    var nextTxt = '';
    if (no) {
      nextTxt = isUS ? ('다음 개장 ' + no.md + '(' + no.dow + ') ' + no.kstHm + ' KST (' + no.hm + ')')
        : ('다음 개장 ' + (no.today ? '오늘' : no.md + '(' + no.dow + ')') + ' ' + no.hm + ' KST');
    }
    return '<b>🔒 ' + reason + ' · 예약 전용 모드</b>'
      + '<span>' + todayTxt + ' ' + reason + (nextTxt ? ' · ' + nextTxt : '') + '</span>'
      + '<em>지금 주문하면 개장 후 현재가로 체결돼요(예약). 개장 전까지는 체결되지 않아요.</em>';
  }
  function syncStockOrderMode(item) {
    if (typeof document === 'undefined') return;
    var closed = !stockMarketOpenNow(item);
    var holEl = document.getElementById('mlpStockHoliday');
    if (holEl) {
      if (closed) { var h = stockSchedNotice(item); if (holEl.__h !== h) { holEl.__h = h; holEl.innerHTML = h; } holEl.hidden = false; }
      else { holEl.hidden = true; holEl.textContent = ''; holEl.__h = ''; }
    }
    var bb = document.getElementById('mlpStockBuy'), bs = document.getElementById('mlpStockSell');
    if (bb) {
      var bh = closed ? '🔴 ' + (item && item.market === 'US' ? '휴장 · 예약' : '휴장 · 예약') + '<em>(매수)</em>' : '🔴 사기<em>(매수)</em>';
      if (bb.__h !== bh) { bb.__h = bh; bb.innerHTML = bh; }
      bb.classList.toggle('sched', closed);
      bb.setAttribute('aria-label', closed ? '휴장 · 예약 매수 (개장 후 체결)' : '사기(매수)');
    }
    if (bs) {
      var sh = closed ? '🔵 휴장 · 예약<em>(매도)</em>' : '🔵 팔기<em>(매도)</em>';
      if (bs.__h !== sh) { bs.__h = sh; bs.innerHTML = sh; }
      bs.classList.toggle('sched', closed);
      bs.setAttribute('aria-label', closed ? '휴장 · 예약 매도 (개장 후 체결)' : '팔기(매도)');
    }
  }
  function reserveStockOrder(item, action, weightPct) {
    var q = quotes[item.id];
    if (!q || !(q.p > 0)) return { ok: false, msg: '시세를 불러오는 중이에요. 잠시만요!' };
    var px = q.p;
    var fx = item.market === 'US' ? fxUsdKrw : 1;
    if (item.market === 'US' && !(fx > 0)) return { ok: false, msg: '환율을 불러오는 중이에요' };
    if (action === 'buy') {
      var spend = Math.floor(acc.cash * clamp(weightPct, 1, 100) / 100);
      if (spend < 1000) return { ok: false, msg: '주문 가능한 현금이 부족해요' };
      var pk = priceKrw(item, px);
      if (!(pk > 0)) return { ok: false, msg: '환율을 불러오는 중이에요' };
      acc.cash -= spend;
      var o = { id: newOid(), ts: Date.now(), kind: 'stock', symId: item.id, name: item.name, side: 'buy', leverage: 1, limit: px, qty: spend / pk, reserve: spend, fx: fx, weightPct: weightPct, mkt: true, queued: true };
      acc.pending.push(o);
      afterOrderChange(true);
      return { ok: true, filled: false, reserved: true, id: o.id, msg: '⏳ 휴장 · 예약 주문 접수 (개장 후 현재가로 체결) · ' + item.name + ' ' + fmtWon(spend) + '어치' };
    }
    var p = null;
    for (var i = 0; i < acc.positions.length; i++) { if (acc.positions[i].kind === 'stock' && acc.positions[i].symId === item.id) { p = acc.positions[i]; break; } }
    if (!p) return { ok: false, msg: '보유 중인 ' + item.name + ' 이(가) 없어요' };
    var w = clamp(weightPct, 1, 100) / 100;
    var sellQty = p.qty * w, costPart = p.cost * w;
    if (!(sellQty > 1e-12)) return { ok: false, msg: '매도할 수량이 부족해요' };
    var snap = { entry: p.entry, fxAtOpen: p.fxAtOpen || 1, openedAt: p.openedAt || Date.now() };
    p.qty -= sellQty; p.cost -= costPart;
    if (p.qty <= 1e-9 || p.cost <= 0.5) acc.positions = acc.positions.filter(function (x) { return x.pid !== p.pid; });
    var o2 = { id: newOid(), ts: Date.now(), kind: 'stock', symId: item.id, name: item.name, side: 'sell', leverage: 1, limit: px, qty: sellQty, costPart: costPart, reserve: 0, fx: fx, weightPct: weightPct, entry: snap.entry, fxAtOpen: snap.fxAtOpen, openedAt: snap.openedAt, mkt: true, queued: true };
    acc.pending.push(o2);
    afterOrderChange(true);
    return { ok: true, filled: false, reserved: true, id: o2.id, msg: '⏳ 휴장 · 예약 주문 접수 (개장 후 현재가로 체결) · ' + item.name + ' ' + fmtQty(sellQty) + '주' };
  }

  /* ── 주문 — 코인 (레버리지 1×~20× · 격리 마진) ──────────────── */
  function openCoin(item, side, lev, weightPct) {
    var q = quotes[item.id];
    if (!q || !q.real || !(q.p > 0) || !quoteFresh(item.id)) return { ok: false, msg: '📡 시세 재연결 중이에요. 잠시 후 다시 시도해 주세요' };
    lev = LEVERAGES.indexOf(lev) >= 0 ? lev : 1;
    var ck = coinMarginErr(weightPct);
    if (!ck.ok) return { ok: false, msg: ck.msg };
    var margin = ck.margin;
    var price = q.p;
    var notional = margin * lev;
    var qty = notional / price;
    var pmode = ui.marginMode === 'isolated' ? 'isolated' : 'cross';
    var liq = pmode === 'isolated' ? calcLiq(side, price, lev) : 0;
    if (pmode === 'isolated') acc.cash -= margin;   /* 격리만 현금 차감 · 교차는 현금을 그대로 두고 필요 증거금 한도로만 잡는다 */
    var np = {
      pid: newPid(), kind: 'coin', symId: item.id, side: side, qty: qty, entry: price,
      leverage: lev, margin: margin, liq: liq, marginMode: pmode, openedAt: Date.now()
    };
    acc.positions.push(np);
    if (pmode === 'cross') { syncCrossLiq(); liq = np.liq; }
    addTrade({
      ts: Date.now(), type: 'open', kind: 'coin', symId: item.id, name: item.name, side: side, leverage: lev,
      qty: qty, price: price, amount: margin, notional: notional, liq: liq, marginMode: pmode, mode: modeLabel(pmode)
    });
    afterOrderChange();
    return {
      ok: true, margin: margin, lev: lev, notional: notional, liq: liq, marginMode: pmode,
      msg: '✅ ' + item.name + ' ' + lev + '배 [' + modeLabel(pmode) + '] ' + (side === 'long' ? '상승(롱)' : '하락(숏)') + ' ' + fmtWon(margin) + ' 베팅!'
    };
  }
  function closeCoinPosition(p, pct, reason) {
    pct = pct == null ? 100 : clamp(pct, 1, 100);
    var pmode = posMode(p);
    var item = SYM[p.symId], q = quotes[p.symId];
    var price = (q && q.real && q.p > 0) ? q.p : p.entry;
    if (reason === 'liquidation' && pmode === 'isolated') price = p.liq;
    var w = pct / 100;
    var qtyPart = p.qty * w, marginPart = p.margin * w;
    var pnl = coinPnl({ side: p.side, qty: qtyPart, entry: p.entry }, price);
    if (reason === 'liquidation' && pmode === 'isolated') pnl = -marginPart;   /* 격리: 묶인 증거금까지만 손실 */
    var pnlPct = marginPart > 0 ? pnl / marginPart * 100 : 0;
    acc.cash += (pmode === 'isolated' ? marginPart : 0) + pnl;   /* 교차 증거금은 현금에서 안 뺐으므로 손익만 정산 */
    if (acc.cash < 0) acc.cash = 0;
    acc.realized += pnl;
    if (pct >= 100 || p.qty - qtyPart <= 1e-12) {
      acc.positions = acc.positions.filter(function (x) { return x.pid !== p.pid; });
    } else {
      p.qty -= qtyPart; p.margin -= marginPart;
    }
    if (pmode === 'cross') syncCrossLiq();
    addTrade({
      ts: Date.now(), type: reason === 'liquidation' ? 'liquidation' : 'close', kind: 'coin', symId: p.symId, name: item.name,
      side: p.side, leverage: p.leverage, qty: qtyPart, price: price, amount: marginPart, pnl: pnl, pnlPct: pnlPct,
      reason: reason || 'manual', marginMode: pmode, mode: modeLabel(pmode)
    });
    return { ok: true, pnl: pnl, pnlPct: pnlPct, price: price, margin: marginPart };
  }
  function closeCoin(pid) {
    var p = null;
    for (var i = 0; i < acc.positions.length; i++) { if (acc.positions[i].pid === pid) { p = acc.positions[i]; break; } }
    if (!p) return { ok: false, msg: '이미 정리된 포지션이에요' };
    var cq = quotes[p.symId];
    if (!cq || !cq.real || !(cq.p > 0) || !quoteFresh(p.symId)) return { ok: false, msg: '📡 시세 재연결 중이에요. 잠시 후 다시 시도해 주세요' };
    var r = closeCoinPosition(p, 100, 'manual');
    afterOrderChange();
    return { ok: true, msg: '✅ ' + SYM[p.symId].name + ' 전량 청산 (' + fmtSignedWon(r.pnl) + ')', pnl: r.pnl };
  }
  function checkLiquidations() {
    var hit = [];
    syncCrossLiq();
    var list = acc.positions.slice();
    var crossList = [];
    for (var i = 0; i < list.length; i++) {
      var p = list[i];
      if (p.kind !== 'coin') continue;
      if (posMode(p) === 'cross') { crossList.push(p); continue; }   /* 격리 — 개별 청산가 · 교차는 아래에서 풀 단위로 판단 */
      var q = quotes[p.symId]; if (!q || !q.real || !(q.p > 0)) continue;
      if (!quoteFresh(p.symId)) continue;   /* v1.4.0 · 시세 재연결 중에는 강제 청산 판단을 미룬다 */
      if (p.leverage <= 1 && p.side === 'long') continue;     /* 1× 롱은 현물처럼 청산 없음 */
      var crossed = p.side === 'long' ? (q.p <= p.liq) : (q.p >= p.liq);
      if (!crossed) continue;
      /* 청산가에 걸렸다면 이미 보유 목록에 있는지 재확인 후 처리 */
      var still = acc.positions.some(function (x) { return x.pid === p.pid; });
      if (!still) continue;
      var r = closeCoinPosition(p, 100, 'liquidation');
      hit.push({ p: p, r: r });
      addTradeNote(p, r);
    }
    /* v4.12.52 · 교차 — 교차 풀이 0 이하로 소진되면 모든 교차 포지션 일괄 강제청산 (격리·현금·주식은 그대로) */
    if (crossList.length) {
      var fresh = true;
      for (var ci = 0; ci < crossList.length; ci++) {
        var cp = crossList[ci]; var cq2 = quotes[cp.symId];
        if (!cq2 || !cq2.real || !(cq2.p > 0) || !quoteFresh(cp.symId)) { fresh = false; break; }
      }
      if (fresh && crossPoolOf() <= 0) {
        var cps = acc.positions.filter(function (x) { return x.kind === 'coin' && posMode(x) === 'cross'; });
        for (var cj = 0; cj < cps.length; cj++) {
          var cpos = cps[cj];
          var cq = quotes[cpos.symId];
          var cprice = (cq && cq.real && cq.p > 0) ? cq.p : cpos.entry;
          var cpPnl = coinPnl(cpos, cprice);
          var cpPct = cpos.margin > 0 ? cpPnl / cpos.margin * 100 : 0;
          acc.cash += cpPnl;   /* 교차 증거금은 현금에서 안 뺐다 — 손익만 정산(풀 소진 → 현금 0) */
          acc.realized += cpPnl;
          acc.positions = acc.positions.filter(function (x) { return x.pid !== cpos.pid; });
          addTrade({
            ts: Date.now(), type: 'liquidation', kind: 'coin', symId: cpos.symId, name: SYM[cpos.symId].name,
            side: cpos.side, leverage: cpos.leverage, qty: cpos.qty, price: cprice, amount: cpos.margin,
            pnl: cpPnl, pnlPct: cpPct, reason: 'cross_liquidation', cross: true, marginMode: 'cross',
            note: '[교차 강제청산]'
          });
          hit.push({ p: cpos, r: { pnl: cpPnl, pnlPct: cpPct, price: cprice, margin: cpos.margin }, cross: true });
        }
        if (acc.cash < 0) acc.cash = 0;
        syncCrossLiq();
      }
    }
    if (hit.length) {
      afterOrderChange(true);
      for (var k = 0; k < hit.length; k++) {
        var h = hit[k];
        if (h.cross) toast('💥 [교차 강제청산] ' + SYM[h.p.symId].name + ' ' + h.p.leverage + '배 ' + (h.p.side === 'long' ? '롱' : '숏') + ' · 교차 풀 소진 (증거금 ' + fmtWon(h.p.margin) + ' 손실)');
        else toast('💥 ' + SYM[h.p.symId].name + ' ' + h.p.leverage + '배 ' + (h.p.side === 'long' ? '롱' : '숏') + ' 강제 청산 · 증거금 ' + fmtWon(h.p.margin) + ' 손실');
      }
    }
    return hit.length;
  }
  function addTradeNote() { /* 강제 청산 거래 기록은 closeCoinPosition 안에서 이미 addTrade 로 남긴다 */ }

  /* ── 하루 1회 무료 리필 (1억 원 복구 · 계좌 리셋) ───────────── */
  function canRefill() { return acc.refillDate !== todayKst(); }
  function tryRefill() {
    if (!canRefill()) { toast('오늘 무료 리필은 이미 사용했어요 · 내일 다시 할 수 있어요'); return { ok: false, msg: '오늘 리필 완료' }; }
    acc.cash = SEED; acc.positions = []; acc.trades = []; acc.realized = 0; acc.pending = [];
    acc.refillDate = todayKst();
    acc.snapshots = [{ t: Date.now(), v: SEED }];
    holdSig = null; pendMiniSig.stock = null; pendMiniSig.coin = null; posSig = '';
    afterOrderChange(true);
    toast('🔄 1억 원 무료 리필 완료! 오늘의 리필을 사용했어요');
    return { ok: true, msg: '1억 원 리필 완료' };
  }

  /* ── 주문 후 공통 처리 ──────────────────────────────────────── */
  function afterOrderChange(force) {
    recordSnapshot(true);
    saveAcc(true);
    try { scheduleUiRefresh(true); } catch (_) {}
    try { if (ui.open && ui.tab === 'acct') renderAccount(); } catch (_) {}
    try { rankMaybeAuto(); } catch (_) {}   /* v1.5.0 · 첫 랭킹 등록 뒤엔 체결·리필 때만 조용히 자동 갱신 */
  }

  /* ────────────────────────────────────────────────────────────────
     3) 보조지표 수학 (MA · 볼린저 · RSI · MACD)
     ──────────────────────────────────────────────────────────────── */
  function smaArr(vals, n) {
    var out = new Array(vals.length).fill(NaN), s = 0;
    for (var i = 0; i < vals.length; i++) {
      s += vals[i];
      if (i >= n) s -= vals[i - n];
      if (i >= n - 1) out[i] = s / n;
    }
    return out;
  }
  function emaArr(vals, n) {
    var out = new Array(vals.length).fill(NaN);
    if (!vals.length) return out;
    var k = 2 / (n + 1), prev = vals[0];
    out[0] = prev;
    for (var i = 1; i < vals.length; i++) { prev = vals[i] * k + prev * (1 - k); out[i] = prev; }
    return out;
  }
  function bbArr(closes, n, mult) {
    n = n || 20; mult = mult || 2;
    var mid = smaArr(closes, n), up = new Array(closes.length).fill(NaN), lo = new Array(closes.length).fill(NaN);
    var s = 0, s2 = 0;
    for (var i = 0; i < closes.length; i++) {
      s += closes[i]; s2 += closes[i] * closes[i];
      if (i >= n) { s -= closes[i - n]; s2 -= closes[i - n] * closes[i - n]; }
      if (i >= n - 1) {
        var mean = s / n, varr = Math.max(0, s2 / n - mean * mean), sd = Math.sqrt(varr);
        up[i] = mean + mult * sd; lo[i] = mean - mult * sd;
      }
    }
    return { mid: mid, up: up, lo: lo };
  }
  function rsiArr(closes, n) {
    n = n || 14;
    var out = new Array(closes.length).fill(NaN);
    if (closes.length <= n) return out;
    var gain = 0, loss = 0;
    for (var i = 1; i <= n; i++) { var d = closes[i] - closes[i - 1]; if (d >= 0) gain += d; else loss -= d; }
    var ag = gain / n, al = loss / n;
    out[n] = al === 0 ? 100 : 100 - 100 / (1 + ag / al);
    for (var j = n + 1; j < closes.length; j++) {
      var dd = closes[j] - closes[j - 1];
      var g = dd > 0 ? dd : 0, l = dd < 0 ? -dd : 0;
      ag = (ag * (n - 1) + g) / n; al = (al * (n - 1) + l) / n;
      out[j] = al === 0 ? 100 : 100 - 100 / (1 + ag / al);
    }
    return out;
  }
  function macdArr(closes, fast, slow, sig) {
    fast = fast || 12; slow = slow || 26; sig = sig || 9;
    var ef = emaArr(closes, fast), es = emaArr(closes, slow);
    var macd = closes.map(function (_, i) { return ef[i] - es[i]; });
    var signal = emaArr(macd, sig);
    var hist = macd.map(function (v, i) { return v - signal[i]; });
    return { macd: macd, signal: signal, hist: hist };
  }
  function computeIndicators(candles) {
    var closes = candles.map(function (c) { return c.c; });
    var bb = bbArr(closes, 20, 2);
    return {
      ma5: smaArr(closes, 5), ma20: smaArr(closes, 20), ma60: smaArr(closes, 60),
      bb: bb, rsi: rsiArr(closes, 14), macd: macdArr(closes, 12, 26, 9)
    };
  }

  /* ────────────────────────────────────────────────────────────────
     4) 실시간 시세 · 캔들 데이터 (0원 공개 API · 실패 시 안전한 데모 폴백)
     ──────────────────────────────────────────────────────────────── */
  var VIEWS = { stock: null, coin: null };
  var chartCache = {};        /* 'symId|tf' → { candles, src, at, demo } */
  var RT = { mode: 'none', ws: null, binance: null, symId: '', fallbackTimer: 0, openTimer: 0, pollTimer: 0, ticks: 0, lastTickAt: 0, bRef: 0, bRatio: 1, bRefAt: 0, connectAt: 0 };
  var feedTimers = [];
  var refreshTimer = 0;
  var visHandler = null;   /* v4.12.56 · 탭 복귀 시 즉시 1회 갱신용 visibilitychange 핸들러 */
  var snapshotTimer = 0;

  function proxyUrl(u) { return CF_PROXY + '/proxy?url=' + encodeURIComponent(u) + '&ct=20'; }
  function cnbcQuoteUrl(symbols) {
    return 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
      encodeURIComponent(symbols.join('|')) +
      '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';
  }
  function fetchWithTimeout(url, ms, asText) {
    var ctl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
    var tm = setTimeout(function () { try { ctl && ctl.abort(); } catch (_) {} }, ms || 8000);
    return fetch(url, { cache: 'no-store', signal: ctl ? ctl.signal : undefined }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return asText ? r.text() : r.json();
    }).finally(function () { clearTimeout(tm); });
  }
  function fetchJson(url, ms) { return fetchWithTimeout(url, ms, false); }
  function fetchText(url, ms) { return fetchWithTimeout(url, ms, true); }
  function parseLooseJson(txt) {
    if (typeof txt !== 'string') return txt;
    try { return JSON.parse(txt); } catch (_) {}
    var s = Math.min.apply(null, [txt.indexOf('{'), txt.indexOf('[')].filter(function (x) { return x >= 0; }));
    if (!isFinite(s)) throw new Error('응답 형식 오류');
    var e = Math.max(txt.lastIndexOf('}'), txt.lastIndexOf(']'));
    return JSON.parse(txt.slice(s, e + 1));
  }

  /* ── 시세 반영 공통 ─────────────────────────────────────────── */
  function applyQuote(item, p, prev, pc, ts, src, sessionOpen, mst) {
    if (!(p > 0)) return false;
    var old = quotes[item.id] || {};
    var prevV = (prev > 0) ? prev : (old.prev > 0 ? old.prev : p);
    var pcV = isFinite(pc) ? pc : (prevV > 0 ? (p / prevV - 1) * 100 : 0);
    quotes[item.id] = {
      p: p, prev: prevV, pc: pcV, ts: Date.now(), src: src, live: true, real: true,
      sessionOpen: !!sessionOpen, mst: mst || ''
    };
    var v = item.kind === 'coin' ? VIEWS.coin : VIEWS.stock;
    if (v && v.symId === item.id && v._ready) v.tryPushQuote(quotes[item.id]);
    if (item.kind === 'coin') checkLiquidations();
    if (acc.pending.length) checkPendingOrders();   /* v1.1.0 · 지정가 자동 체결 */
    scheduleUiRefresh(false);
    return true;
  }

  /* ── v1.4.0 · 실세(real) 여부 — 가짜 폴백 값 보호 ─────────────────────
     · 코인: 실제 체결/티커로 받은 값(real)이고 15초 이내일 때만 최신으로 인정
     · 주식: 실제 시세를 받은 적(real)이 있으면 OK (장 마감이어도 마지막 체결가 유지) */
  var COIN_STALE_MS = 15000;
  function quoteFresh(symId) {
    var q = quotes[symId]; if (!q || !q.real || !(q.p > 0)) return false;
    var it = SYM[symId];
    if (it && it.kind === 'coin') return (Date.now() - q.ts) < COIN_STALE_MS;
    return true;
  }
  function coinStale(symId) {
    var it = SYM[symId];
    return !!(it && it.kind === 'coin' && !quoteFresh(symId));
  }
  /* 실시간 환율(원/달러) — 바이낸스 달러 시세를 원화로 환산할 때 쓴다 */
  var fxFetchP = null;
  function ensureFx(maxAgeMs) {
    if (fxUsdKrw > 0 && fxTs && Date.now() - fxTs < (maxAgeMs || 60000)) return Promise.resolve(fxUsdKrw);
    if (fxFetchP) return fxFetchP;
    fxFetchP = fetchJson(proxyUrl(cnbcQuoteUrl(['KRW='])), 6000).then(function (j) {
      var list = (j && j.FormattedQuoteResult && j.FormattedQuoteResult.FormattedQuote) || [];
      for (var i = 0; i < list.length; i++) {
        if (list[i].symbol === 'KRW=' && num(list[i].last) > 0) { fxUsdKrw = num(list[i].last); fxTs = Date.now(); break; }
      }
      return fxUsdKrw;
    }).catch(function () { return fxUsdKrw; }).then(function (v) { fxFetchP = null; return v; });
    return fxFetchP;
  }

  /* 국장 — 네이버 실시간 폴링(워커 프록시 경유 · 프리마켓 NXT 포함) */
  function krPollItems() {
    var out = STOCK_KR.slice();
    activeStockItems('KR').forEach(function (it) { if (out.indexOf(it) < 0) out.push(it); });
    return out;
  }
  function fetchKrQuotes() {
    var items = krPollItems();
    var codes = items.map(function (x) { return x.tk; }).join(',');
    var u = 'https://polling.finance.naver.com/api/realtime/domestic/stock/' + codes;
    return fetchJson(proxyUrl(u), 8000).then(function (j) {
      var arr = (j && j.datas) || [];
      var n = 0;
      for (var i = 0; i < arr.length; i++) {
        var d = arr[i];
        var it = KR_BY_TK[d.itemCode]; if (!it) continue;
        var cmp = d.compareToPreviousPrice ? d.compareToPreviousPrice.code : '';
        var closeP = num(d.closePrice);
        var p = closeP;
        var chg = signedBy(cmp, d.compareToPreviousClosePrice);
        var pct = signedBy(cmp, d.fluctuationsRatio);
        var sessionOpen = false, mst = d.marketStatus || '';
        var om = d.overMarketPriceInfo;
        if (om && om.overMarketStatus === 'OPEN' && num(om.overPrice) > 0) {
          p = num(om.overPrice);
          var ocmp = om.compareToPreviousPrice ? om.compareToPreviousPrice.code : cmp;
          chg = signedBy(ocmp, om.compareToPreviousClosePrice);
          pct = signedBy(ocmp, om.fluctuationsRatio);
          sessionOpen = true;
          mst = om.tradingSessionType || mst;
        } else if (mst === 'OPEN') {
          sessionOpen = true;
        }
        if (!(p > 0)) continue;
        var prev = isFinite(chg) ? p - chg : (isFinite(closeP) && closeP > 0 ? closeP : p);
        if (applyQuote(it, p, prev, pct, Date.now(), '네이버', sessionOpen, mst)) n++;
      }
      return n;
    });
  }

  /* 미장 + 원/달러 — CNBC Quote (워커 프록시 경유). 검색으로 고른 비고정 미장 종목은 Yahoo 차트 시세로 보충 */
  function usPollItems() {
    var out = STOCK_US.slice();
    activeStockItems('US').forEach(function (it) { if (out.indexOf(it) < 0) out.push(it); });
    return out;
  }
  var yahooUsAt = 0;
  function fetchUsYahooDyn(force) {
    var dyn = activeStockItems('US');
    if (!dyn.length) return Promise.resolve(0);
    if (!force && Date.now() - yahooUsAt < 5000) return Promise.resolve(0);
    yahooUsAt = Date.now();
    var jobs = dyn.slice(0, 5).map(function (it) {
      var u = 'https://query1.finance.yahoo.com/v8/finance/chart/' + encodeURIComponent(it.tk) + '?range=1d&interval=1m&includePrePost=false';
      return fetchJson(proxyUrl(u), 8000).then(function (j) {
        var r = j && j.chart && j.chart.result && j.chart.result[0];
        var m = r && r.meta; if (!m) return 0;
        var p = num(m.regularMarketPrice); if (!(p > 0)) return 0;
        var prev = num(m.chartPreviousClose) || num(m.previousClose) || p;
        var pc = prev > 0 ? (p / prev - 1) * 100 : 0;
        var st = String(m.marketState || '');
        return applyQuote(it, p, prev, pc, Date.now(), 'Yahoo', /REGULAR|PRE|POST/.test(st), st) ? 1 : 0;
      }).catch(function () { return 0; });
    });
    return Promise.all(jobs).then(function (arr) { return arr.reduce(function (s, n) { return s + (n || 0); }, 0); });
  }
  function fetchUsQuotes() {
    var syms = usPollItems().map(function (x) { return x.tk; }).concat(['KRW=']);
    return fetchJson(proxyUrl(cnbcQuoteUrl(syms)), 8000).then(function (j) {
      var list = (j && j.FormattedQuoteResult && j.FormattedQuoteResult.FormattedQuote) || [];
      var n = 0;
      for (var i = 0; i < list.length; i++) {
        var q = list[i];
        var p = num(q.last);
        if (!(p > 0)) continue;
        if (q.symbol === 'KRW=') { fxUsdKrw = p; fxTs = Date.now(); continue; }
        var it = US_BY_TK[q.symbol]; if (!it) continue;
        var c = num(q.change);
        var pc = num(q.change_pct);
        var prev = isFinite(c) ? p - c : num(q.previous_day_closing);
        var mst = String(q.curmktstatus || '');
        var sessionOpen = (mst === 'REG_MKT');
        if (applyQuote(it, p, prev, pc, Date.now(), 'CNBC', sessionOpen, mst)) n++;
      }
      if (fxTs) scheduleUiRefresh(false);
      return n;
    }).catch(function () { return 0; }).then(function (n) {
      return fetchUsYahooDyn(false).then(function (m) { return n + m; });
    });
  }

  function coinQuoteItems() {
    var out = COINS.slice();
    activeCoinItems().forEach(function (it) { if (out.indexOf(it) < 0) out.push(it); });
    return out;
  }
  function applyCoinTickers(items) {
    var bym = {};
    for (var i = 0; i < items.length; i++) { var c = items[i]; if (c && c.m) bym[c.m] = c; }
    var n = 0, now = Date.now();
    var all = coinQuoteItems();
    for (var k = 0; k < all.length; k++) {
      var it = all[k], c = bym[it.tk]; if (!c) continue;
      var p = num(c.p != null ? c.p : c.trade_price);
      if (!(p > 0)) continue;
      var q = quotes[it.id];
      /* WS 실시간 체결이 방금 들어온 경우엔 더 느린 티커 값으로 덮지 않는다 */
      if (q && q.live && q.ts && now - q.ts < 2500 && RT.mode !== 'none' && RT.symId === it.id) {
        if (!(q.prev > 0) || q.prev === p) { q.prev = num(c.prev != null ? c.prev : c.prev_closing_price) || q.prev; }
        continue;
      }
      var prev = num(c.prev != null ? c.prev : c.prev_closing_price);
      var pc = isFinite(num(c.pc)) ? num(c.pc) : (isFinite(num(c.signed_change_rate)) ? num(c.signed_change_rate) * 100 : NaN);
      if (applyQuote(it, p, prev, pc, now, '업비트', true, '24H')) n++;
    }
    return n;
  }
  /* 바이낸스 REST 24시간 티커 × 실시간 원/달러 환율 — 업비트·워커가 모두 막혔을 때의 실제 시세 폴백 */
  function fetchBinanceCoinTickers() {
    var items = coinQuoteItems().filter(function (c) { return !!c.bsym; });
    if (!items.length) return Promise.resolve(0);
    var syms = items.map(function (c) { return c.bsym; });
    var u = 'https://api.binance.com/api/v3/ticker/24hr?symbols=' + encodeURIComponent(JSON.stringify(syms));
    return ensureFx(60000).then(function (fx) {
      return fetchJson(u, 5000).then(function (arr) {
        if (!Array.isArray(arr) || !arr.length) throw new Error('바이낸스 티커 없음');
        var r = fx > 0 ? fx : 1;
        var n = 0, now = Date.now();
        for (var i = 0; i < arr.length; i++) {
          var t = arr[i]; var it = BSYM2ID[String(t.symbol || '').toUpperCase()]; if (!it) continue;
          var sym = SYM[it]; var bp = num(t.lastPrice); if (!(bp > 0)) continue;
          var q = quotes[it];
          if (q && q.real && q.src === '업비트' && now - q.ts < 6000) continue;   /* 업비트 실시간 값이 있으면 놔둔다 */
          var prev = num(t.prevClosePrice) || bp;
          var pc = prev > 0 ? (bp / prev - 1) * 100 : 0;
          if (applyQuote(sym, bp * r, prev * r, pc, now, 'Binance', true, '24H')) n++;
        }
        return n;
      });
    });
  }
  function fetchCoinQuotes() {
    return fetchJson(CF_PROXY + '/coin/tickers?ex=upbit', 8000).then(function (j) {
      if (!j || !j.ok || !Array.isArray(j.items)) throw new Error('코인 티커 형식 오류');
      return applyCoinTickers(j.items);
    }).catch(function () {
      var mk = coinQuoteItems().map(function (c) { return 'KRW-' + c.tk; }).join(',');
      return fetchJson('https://api.upbit.com/v1/ticker?markets=' + mk, 7000).then(function (arr) {
        if (!Array.isArray(arr)) return 0;
        var items = arr.map(function (t) {
          return {
            m: String(t.market || '').replace('KRW-', ''), p: num(t.trade_price), prev: num(t.prev_closing_price),
            pc: num(t.signed_change_rate) * 100
          };
        });
        return applyCoinTickers(items);
      }).catch(function () {
        /* v1.4.0 · 3순위: 바이낸스 공개 REST × 실시간 환율 */
        return fetchBinanceCoinTickers().catch(function () { return 0; });
      });
    });
  }

  /* ── 실시간 코인 체결 (바이낸스 WS 1순위 → 업비트 WS → 1.5초 폴링) ── */
  function onCoinTick(symId, price, vol, ts, src) {
    if (!(price > 0)) return;
    var it = SYM[symId]; if (!it) return;
    var q = quotes[symId];
    if (!q) q = quotes[symId] = { p: price, prev: price, pc: 0, ts: 0, src: '', live: false, real: false, sessionOpen: true, mst: '24H' };
    if (!(q.prev > 0)) q.prev = price;
    q.p = price; q.ts = Date.now(); q.live = true; q.real = true; q.sessionOpen = true;
    q.src = src === 'binance-ws' ? 'Binance' : '업비트';
    q.pc = q.prev > 0 ? (price / q.prev - 1) * 100 : q.pc;
    RT.ticks++; RT.lastTickAt = Date.now();
    var v = VIEWS.coin;
    if (v && v.symId === symId && v._ready) v.pushTick(price, vol || 0, ts || Date.now());
    checkLiquidations();
    if (acc.pending.length) checkPendingOrders();   /* v1.1.0 · 지정가 자동 체결 */
    scheduleUiRefresh(false);
  }

  function stopRealtime() {
    clearTimeout(RT.fallbackTimer); clearTimeout(RT.openTimer); clearInterval(RT.pollTimer);
    RT.pollTimer = 0; RT.fallbackTimer = 0;
    try { if (RT.ws) { RT.ws.onopen = RT.ws.onmessage = RT.ws.onerror = RT.ws.onclose = null; RT.ws.close(); } } catch (_) {}
    try { if (RT.binance) { RT.binance.onopen = RT.binance.onmessage = RT.binance.onerror = RT.binance.onclose = null; RT.binance.close(); } } catch (_) {}
    RT.ws = null; RT.binance = null; RT.mode = 'none'; RT.symId = ''; RT.bRef = 0; RT.bRatio = 1; RT.bRefAt = 0;
  }

  function startCoinRealtime(symId) {
    if (RT.symId === symId && (RT.mode === 'binance-ws' || RT.mode === 'upbit-ws' || RT.mode === 'poll' || RT.mode === 'connecting')) return;
    stopRealtime();
    var item = SYM[symId]; if (!item || item.kind !== 'coin') return;
    RT.symId = symId; RT.mode = 'connecting'; RT.connectAt = Date.now();
    updateLiveBadges();
    /* v1.3.0 · 검색으로 고른 비고정 코인(bsym 없음)은 바이낸스를 건너뛰고 업비트 공개 WS 로 바로 구독한다 */
    if (!item.bsym) { startUpbitWs(symId); return; }
    tryBinanceWs(symId);
    clearTimeout(RT.fallbackTimer);
    RT.fallbackTimer = setTimeout(function () {
      if (RT.symId === symId && RT.mode === 'connecting') startUpbitWs(symId);
    }, 2800);
  }

  function tryBinanceWs(symId) {
    var item = SYM[symId]; if (!item) return;
    var ws;
    try { ws = new WebSocket('wss://stream.binance.com:9443/ws/' + item.bsym.toLowerCase() + '@trade'); } catch (_) { startUpbitWs(symId); return; }
    RT.binance = ws;
    ws.onopen = function () {
      if (RT.symId !== symId) { try { ws.close(); } catch (_) {} return; }
      RT.mode = 'binance-ws'; RT.bRef = 0; RT.bRefAt = 0;
      updateLiveBadges();
    };
    ws.onmessage = function (ev) {
      var d; try { d = JSON.parse(ev.data); } catch (_) { return; }
      if (!d || d.e !== 'trade') return;
      var bp = num(d.p); if (!(bp > 0)) return;
      var q = quotes[symId];
      /* v1.4.0 · 환산 비율: 업비트 실세가 있으면 그 비율, 없으면 실시간 원/달러 환율(가짜 폴백값 쓰지 않음) */
      if (!RT.bRef) { RT.bRef = bp; RT.bRatio = (q && q.real && q.p > 0) ? q.p / bp : (fxUsdKrw > 0 ? fxUsdKrw : 1); RT.bRefAt = Date.now(); }
      else if (Date.now() - RT.bRefAt > 30000) { RT.bRef = bp; RT.bRatio = (q && q.real && q.p > 0) ? q.p / bp : RT.bRatio; RT.bRefAt = Date.now(); }
      onCoinTick(symId, bp * RT.bRatio, num(d.q), num(d.T) || Date.now(), 'binance-ws');
    };
    ws.onerror = function () { try { ws.close(); } catch (_) {} };
    ws.onclose = function () {
      if (RT.binance === ws) RT.binance = null;
      if (RT.symId === symId && (RT.mode === 'connecting' || RT.mode === 'binance-ws')) startUpbitWs(symId);
    };
  }

  function startUpbitWs(symId) {
    if (RT.mode === 'upbit-ws') return;
    var item = SYM[symId]; if (!item || item.kind !== 'coin') return;
    try { if (RT.binance) { RT.binance.onopen = RT.binance.onmessage = RT.binance.onerror = RT.binance.onclose = null; RT.binance.close(); RT.binance = null; } } catch (_) {}
    var codes = ['KRW-' + item.tk];
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind === 'coin' && p.symId !== symId) { var c = 'KRW-' + SYM[p.symId].tk; if (codes.indexOf(c) < 0) codes.push(c); }
    }
    /* v1.1.0 · 미체결 코인 지정가 종목도 실시간 체결 구독 */
    for (var j = 0; j < acc.pending.length; j++) {
      var po = acc.pending[j];
      if (po.kind === 'coin' && po.symId !== symId && SYM[po.symId]) { var pc2 = 'KRW-' + SYM[po.symId].tk; if (codes.indexOf(pc2) < 0) codes.push(pc2); }
    }
    var ws;
    try { ws = new WebSocket('wss://api.upbit.com/websocket/v1'); } catch (_) { RT.mode = 'poll'; startCoinPoll(symId); updateLiveBadges(); return; }
    ws.binaryType = 'arraybuffer';
    RT.ws = ws;
    ws.onopen = function () {
      if (RT.symId !== symId) { try { ws.close(); } catch (_) {} return; }
      RT.mode = 'upbit-ws';
      try { ws.send(JSON.stringify([{ ticket: 'mlpaper' }, { type: 'trade', codes: codes, isOnlyRealtime: true }])); } catch (_) {}
      updateLiveBadges();
      /* WS 가 열려도 첫 체결이 늦을 수 있어 REST 폴링은 조용히 백업으로만 돌린다 */
    };
    ws.onmessage = function (ev) {
      var data = ev.data;
      var handle = function (txt) {
        var d; try { d = JSON.parse(txt); } catch (_) { return; }
        if (!d || d.type !== 'trade' || !d.code) return;
        var id = UP2ID[d.code]; if (!id) return;
        onCoinTick(id, num(d.trade_price), num(d.trade_volume), num(d.trade_timestamp) || Date.now(), 'upbit-ws');
      };
      if (typeof data === 'string') handle(data);
      else if (data instanceof ArrayBuffer) { try { handle(new TextDecoder().decode(data)); } catch (_) {} }
      else if (data && typeof data.text === 'function') { data.text().then(handle).catch(function () {}); }
    };
    ws.onerror = function () {};
    ws.onclose = function () {
      if (RT.ws === ws) RT.ws = null;
      if (RT.symId === symId && RT.mode === 'upbit-ws') { RT.mode = 'poll'; startCoinPoll(symId); updateLiveBadges(); }
    };
    clearTimeout(RT.openTimer);
    RT.openTimer = setTimeout(function () {
      if (RT.symId === symId && RT.mode !== 'upbit-ws') { RT.mode = 'poll'; startCoinPoll(symId); updateLiveBadges(); }
    }, 3200);
  }

  function startCoinPoll(symId) {
    if (RT.pollTimer) return;
    var item = SYM[symId]; if (!item) return;
    var run = function () {
      if (RT.symId !== symId) return;
      fetchJson('https://api.upbit.com/v1/candles/minutes/1?market=KRW-' + item.tk + '&count=1', 5000).then(function (arr) {
        if (!Array.isArray(arr) || !arr.length) return;
        var c = arr[0];
        onCoinTick(symId, num(c.trade_price), 0, num(c.timestamp) || Date.now(), 'poll');
      }).catch(function () {});
    };
    run();
    RT.pollTimer = setInterval(run, 1500);
  }

  /* ── 캔들 조회 ───────────────────────────────────────────────── */
  function aggCandles(bars, ms) {
    var out = [];
    for (var i = 0; i < bars.length; i++) {
      var b = bars[i]; if (!b || !(b.c > 0)) continue;
      var bt = bucketStart(b.t, ms);
      var last = out[out.length - 1];
      if (last && last.t === bt) {
        last.h = Math.max(last.h, b.h); last.l = Math.min(last.l, b.l); last.c = b.c; last.v += (b.v || 0);
      } else {
        out.push({ t: bt, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v || 0 });
      }
    }
    return out;
  }
  /* v1.4.0 · 타임프레임 집계 — 2시간·4시간·주봉·월봉·년봉을 OHLCV 규칙으로 묶는다 */
  function aggCandlesTf(bars, tf) {
    var out = [];
    for (var i = 0; i < bars.length; i++) {
      var b = bars[i]; if (!b || !(b.c > 0)) continue;
      var bt = tfBucketStart(b.t, tf);
      var last = out[out.length - 1];
      if (last && last.t === bt) {
        last.h = Math.max(last.h, b.h); last.l = Math.min(last.l, b.l); last.c = b.c; last.v += (b.v || 0);
      } else {
        out.push({ t: bt, o: b.o, h: b.h, l: b.l, c: b.c, v: b.v || 0 });
      }
    }
    return out;
  }

  function parseUpbitCandles(arr, tf) {
    if (!Array.isArray(arr) || arr.length < 2) throw new Error('업비트 캔들 없음');
    var bars = arr.slice().reverse().map(function (d) {
      var utc = String(d.candle_date_time_utc || '').replace(' ', 'T') + 'Z';
      var t = Date.parse(utc);
      if (!isFinite(t)) t = Date.parse(String(d.candle_date_time_kst || '').replace(' ', 'T') + '+09:00');
      return {
        t: t, o: num(d.opening_price), h: num(d.high_price), l: num(d.low_price), c: num(d.trade_price),
        v: num(d.candle_acc_trade_volume) || 0
      };
    }).filter(function (b) { return isFinite(b.t) && b.c > 0; });
    if (TF_HIGH[tf] || tf === '2h' || tf === '6h' || tf === '8h') bars = aggCandlesTf(bars, tf);
    if (bars.length < 2) throw new Error('업비트 캔들 형식 오류');
    return { candles: bars.slice(-MAX_CANDLES), src: '업비트 캔들 · ' + TF_BY_K[tf].label, demo: false };
  }
  /* 업비트 캔들 (KRW · 원화 기준 통일 · Workers 요청 0) — v4.12.86 · 커서 페이지네이션 최대 1,000봉 */
  function upbitPathFor(tf) {
    if (tf === '1d') return 'days';
    if (tf === '1w') return 'weeks';
    if (tf === '1mo' || tf === '1y') return 'months';
    if (tf === '1h' || tf === '2h' || tf === '6h') return 'minutes/60';
    if (tf === '4h' || tf === '8h') return 'minutes/240';
    return 'minutes/' + parseInt(tf, 10);
  }
  function upbitPagesFor(tf) {
    if (tf === '1m' || tf === '5m') return 5;
    if (tf === '1w') return 3;
    if (tf === '1mo' || tf === '1y') return 1;
    return 5;
  }
  function fetchUpbitCandles(item, tf) {
    var path = upbitPathFor(tf), pages = upbitPagesFor(tf), cnt = 200;
    var run = function (proxied) {
      var all = [];
      var mk = function (to) {
        var u = 'https://api.upbit.com/v1/candles/' + path + '?market=KRW-' + item.tk + '&count=' + cnt + (to ? '&to=' + encodeURIComponent(to) : '');
        return proxied ? proxyUrl(u) : u;
      };
      var step = function (to) {
        return fetchJson(mk(to), proxied ? 9000 : 7000).then(function (arr) {
          if (!Array.isArray(arr) || !arr.length) return all;
          all = arr.concat(all);
          if (arr.length < cnt || all.length >= pages * cnt) return all;
          var last = arr[arr.length - 1];
          var to2 = last && last.candle_date_time_utc;
          if (!to2) return all;
          return new Promise(function (res) { setTimeout(res, 90); }).then(function () { return step(to2); });
        });
      };
      return step(null).then(function (arrAll) {
        if (!arrAll || arrAll.length < 2) throw new Error('업비트 캔들 없음');
        return parseUpbitCandles(arrAll, tf);
      });
    };
    return run(false).catch(function (e1) {
      /* 기기 IP 가 업비트 429 를 받아도 워커(Cloudflare) 경유 업비트 캔들로 이어 간다 */
      return run(true).catch(function () { throw e1; });
    });
  }

  /* 바이낸스 REST klines (USDT → 원화 환산 · Workers 요청 0) */
  var BN_TF = { '1m': '1m', '5m': '5m', '15m': '15m', '1h': '1h', '2h': '2h', '4h': '4h', '6h': '6h', '8h': '8h', '1d': '1d', '1w': '1w', '1mo': '1M', '1y': '1M' };
  function fetchBinanceKlines(item, tf, ratio) {
    var url = 'https://api.binance.com/api/v3/klines?symbol=' + item.bsym + '&interval=' + (BN_TF[tf] || '1m') + '&limit=1000';
    return fetchJson(url, 4500).then(function (arr) {
      if (!Array.isArray(arr) || arr.length < 2) throw new Error('바이낸스 캔들 없음');
      var r = ratio > 0 ? ratio : 1;
      var bars = arr.map(function (k) {
        return {
          t: num(k[0]), o: num(k[1]) * r, h: num(k[2]) * r, l: num(k[3]) * r, c: num(k[4]) * r, v: num(k[5]) * r
        };
      }).filter(function (b) { return isFinite(b.t) && b.c > 0; });
      if (tf === '1y') bars = aggCandlesTf(bars, '1y');
      else if (tf === '1w' || tf === '1mo') bars = aggCandlesTf(bars, tf);
      if (bars.length < 2) throw new Error('바이낸스 캔들 형식 오류');
      return { candles: bars.slice(-MAX_CANDLES), src: 'Binance 캔들 · ' + TF_BY_K[tf].label, demo: false };
    });
  }

  /* v1.4.0 · 3순위 폴백 — 워커 캐시 /coin/tickers 실제 시세로 마지막 봉 보충(캔들 캐시가 있을 때만) */
  function fetchWorkerCoinCandles(item, tf) {
    var c = chartCache[cacheKey(item.id, tf)];
    var base = (c && !c.demo && c.candles && c.candles.length) ? c.candles : null;
    return fetchJson(CF_PROXY + '/coin/tickers?ex=upbit', 6000).then(function (j) {
      var it = (j && j.ok && Array.isArray(j.items)) ? j.items.filter(function (x) { return x && String(x.m || '').toUpperCase() === String(item.tk).toUpperCase(); })[0] : null;
      if (!it || !(num(it.p) > 0)) throw new Error('워커 캐시 시세 없음');
      var p = num(it.p), prev = num(it.prev) > 0 ? num(it.prev) : p;
      applyQuote(item, p, prev, isFinite(num(it.pc)) ? num(it.pc) : (prev > 0 ? (p / prev - 1) * 100 : 0), Date.now(), '업비트', true, '24H');
      if (base && base.length) {
        var bars = base.slice();
        var lastB = bars[bars.length - 1];
        bars[bars.length - 1] = { t: lastB.t, o: lastB.o, h: Math.max(lastB.h, p), l: Math.min(lastB.l, p), c: p, v: lastB.v || 0 };
        return { candles: bars, src: '업비트 캐시 · ' + TF_BY_K[tf].label, demo: false, stale: true };
      }
      throw new Error('저장된 캔들 캐시 없음');
    });
  }

  function fetchCoinCandles(item, tf) {
    /* 1순위 업비트 REST → 2순위 바이낸스 REST × 실시간 원/달러 환율 → 3순위 워커 캐시 시세 보충 */
    var up = function () { return fetchUpbitCandles(item, tf); };
    var bn = function () {
      if (!item.bsym) return Promise.reject(new Error('바이낸스 심볼 없음'));
      var ratioP = (RT.mode === 'binance-ws' && RT.bRatio > 0) ? Promise.resolve(RT.bRatio) : ensureFx(60000);
      return ratioP.then(function (fx) { return fetchBinanceKlines(item, tf, fx > 0 ? fx : fxUsdKrw); });
    };
    return up().catch(function (e1) {
      return bn().catch(function () {
        return fetchWorkerCoinCandles(item, tf).catch(function () { throw e1; });
      });
    });
  }

  /* 국장 — 네이버 차트(워커 프록시 경유) · v1.4.0: 주/월/년봉은 일봉 집계, 2시간/4시간은 분봉 집계 */
  function fetchKrCandles(item, tf) {
    var today = new Date(Date.now() + KST);
    var y = today.getUTCFullYear(), m = today.getUTCMonth() + 1, d = today.getUTCDate();
    var endYmd = '' + y + pad2(m) + pad2(d);
    var dayBack = function (n) { var t = Date.UTC(y, m - 1, d) - n * 86400000; var dd = new Date(t); return '' + dd.getUTCFullYear() + pad2(dd.getUTCMonth() + 1) + pad2(dd.getUTCDate()); };
    if (tf === '1d' || tf === '1w' || tf === '1mo' || tf === '1y') {
      var backDays = 14600;   /* v4.12.86 · 시장 차트와 같은 상장 이래 전체 일봉 */
      var fromDay = dayBack(backDays);
      var u = 'https://api.stock.naver.com/chart/domestic/item/' + item.tk + '/day?startDateTime=' + fromDay + '&endDateTime=' + endYmd;
      return fetchText(proxyUrl(u), 12000).then(function (txt) {
        var arr = parseLooseJson(txt);
        if (!Array.isArray(arr) || arr.length < 2) throw new Error('네이버 일봉 없음');
        var bars = arr.map(function (x) {
          var s = String(x.localDate || '');
          if (s.length < 8) return null;
          var t = msKst(+s.slice(0, 4), +s.slice(4, 6), +s.slice(6, 8));
          return { t: t, o: num(x.openPrice), h: num(x.highPrice), l: num(x.lowPrice), c: num(x.closePrice), v: num(x.accumulatedTradingVolume) || 0 };
        }).filter(function (b) { return b && b.c > 0; });
        if (TF_HIGH[tf]) bars = aggCandlesTf(bars, tf);
        if (bars.length < 2) throw new Error('네이버 일봉 형식 오류');
        return { candles: bars.slice(-MAX_CANDLES), src: '네이버 차트 · ' + TF_BY_K[tf].label, demo: false };
      });
    }
    var back = 14;   /* v4.12.86 · 시장 차트와 같이 14일 창(약 6거래일)으로 요청해 최대한 많은 봉 확보 */
    var fetchOnce = function (backDays) {
      var u2 = 'https://api.stock.naver.com/chart/domestic/item/' + item.tk + '/minute?startDateTime=' + dayBack(backDays) + '0800&endDateTime=' + endYmd + '2005';
      return fetchText(proxyUrl(u2), 15000).then(function (txt) {
        var arr = parseLooseJson(txt);
        if (!Array.isArray(arr) || arr.length < 2) throw new Error('네이버 분봉 없음');
        /* accumulatedTradingVolume 이 누적치인지 봉별 값인지 자동 판별 */
        var accVals = arr.map(function (x) { return num(x.accumulatedTradingVolume); });
        var inc = 0, cmpN = 0;
        for (var i = 1; i < accVals.length; i++) { if (isFinite(accVals[i]) && isFinite(accVals[i - 1])) { cmpN++; if (accVals[i] >= accVals[i - 1]) inc++; } }
        var cumulative = cmpN > 5 && inc / cmpN > 0.85;
        var dayKey = '', acc0 = 0;
        var bars = [];
        for (var k = 0; k < arr.length; k++) {
          var x = arr[k];
          var s = String(x.localDateTime || '');
          if (s.length < 12) continue;
          var day = s.slice(0, 8);
          if (day !== dayKey) { dayKey = day; acc0 = 0; }
          var acc = num(x.accumulatedTradingVolume);
          var v = 0;
          if (isFinite(acc)) { if (cumulative) { v = Math.max(0, acc - acc0); acc0 = acc; } else v = Math.max(0, acc); }
          var t = msKst(+s.slice(0, 4), +s.slice(4, 6), +s.slice(6, 8), +s.slice(8, 10), +s.slice(10, 12));
          var b = { t: t, o: num(x.openPrice), h: num(x.highPrice), l: num(x.lowPrice), c: num(x.currentPrice), v: v };
          if (b.c > 0) bars.push(b);
        }
        if (bars.length < 2) throw new Error('네이버 분봉 형식 오류');
        var out = tf === '1m' ? bars : aggCandlesTf(bars, tf);
        out = out.slice(-MAX_CANDLES);
        return { candles: out, src: '네이버 차트 · ' + TF_BY_K[tf].label, demo: false };
      });
    };
    /* v1.5.1 · 1분봉은 '오늘만' 먼저(응답 절반 → 장 마감·야간 타임아웃·고착 예방) · 실패/빈 응답이면 이틀 범위로 폴백 */
    return fetchOnce(back).catch(function (e1) {
      var fb = tf === '1m' ? 2 : back + 1;
      return fetchOnce(fb).catch(function () { throw e1; });
    });
  }

  /* 미장 — Yahoo 차트(워커 프록시 경유) · v1.4.0: 주/월/년봉은 Yahoo 기간봉·집계 */
  var YF_RANGE = {
    '1m': ['7d', '1m'], '5m': ['30d', '5m'], '15m': ['60d', '15m'], '1h': ['1y', '60m'],
    '2h': ['2y', '60m'], '4h': ['2y', '60m'], '6h': ['2y', '60m'], '8h': ['2y', '60m'], '1d': ['10y', '1d'],
    '1w': ['10y', '1wk'], '1mo': ['10y', '1mo'], '1y': ['10y', '1mo']
  };
  function fetchUsCandles(item, tf) {
    var rg = YF_RANGE[tf] || YF_RANGE['1d'];
    var url = 'https://query1.finance.yahoo.com/v8/finance/chart/' + encodeURIComponent(item.tk) + '?range=' + rg[0] + '&interval=' + rg[1] + '&includePrePost=false';
    return fetchText(proxyUrl(url), 12000).then(function (txt) {
      var j = parseLooseJson(txt);
      var r = j && j.chart && j.chart.result && j.chart.result[0];
      if (!r || !r.timestamp) throw new Error('Yahoo 차트 없음');
      var qd = (r.indicators && r.indicators.quote && r.indicators.quote[0]) || {};
      var bars = [];
      for (var i = 0; i < r.timestamp.length; i++) {
        var o = num(qd.open && qd.open[i]), h = num(qd.high && qd.high[i]), l = num(qd.low && qd.low[i]), c = num(qd.close && qd.close[i]);
        if (!(o > 0 && h > 0 && l > 0 && c > 0)) continue;
        var t = r.timestamp[i] * 1000;
        if (rg[1] === '1d' || rg[1] === '1wk' || rg[1] === '1mo') { var p = kstDate(t); t = msKst(p.getUTCFullYear(), p.getUTCMonth() + 1, p.getUTCDate()); }
        bars.push({ t: t, o: o, h: h, l: l, c: c, v: num(qd.volume && qd.volume[i]) || 0 });
      }
      if (!bars.length) throw new Error('Yahoo OHLC 없음');
      if (tf === '2h' || tf === '4h' || tf === '6h' || tf === '8h') bars = aggCandlesTf(bars, tf);
      else if (tf === '1w' || tf === '1mo') bars = aggCandlesTf(bars, tf);
      else if (tf === '1y') bars = aggCandlesTf(bars, '1y');
      if (bars.length < 2) throw new Error('Yahoo OHLC 없음');
      return { candles: bars.slice(-MAX_CANDLES), src: 'Yahoo 차트 · ' + TF_BY_K[tf].label, demo: false };
    });
  }

  /* 데모 캔들 (오프라인/테스트 안전 폴백 — 결정적 난수로 종목·기간별 고정 모양) */
  function demoCandles(item, tf) {
    var tfre = TF_BY_K[tf];
    var ms = tfre.ms, n = 180;
    var rnd = mulberry32(hashStr(item.id + '|' + tf) >>> 0);
    var volByTf = { '1m': 0.0011, '5m': 0.0022, '15m': 0.0036, '1h': 0.0062, '1d': 0.02 };
    var vol = volByTf[tf] || 0.002;
    var q = quotes[item.id];
    var last = (q && q.p > 0) ? q.p : item.fb;
    var now = Date.now();
    var end = bucketStart(now, ms);
    var bars = [];
    var price = last;
    for (var i = n - 1; i >= 0; i--) {
      var t = end - i * ms;
      var chg = (rnd() - 0.5) * 2 * vol + (rnd() - 0.5) * vol;
      var close = price;
      var open = close / (1 + chg);
      var hi = Math.max(open, close) * (1 + rnd() * vol * 0.6);
      var lo = Math.min(open, close) * (1 - rnd() * vol * 0.6);
      bars.push({ t: t, o: open, h: hi, l: lo, c: close, v: Math.round((0.5 + rnd() * 1.5) * (item.kind === 'coin' ? 120 : 90000)) });
      price = open;
    }
    return bars;
  }

  function cacheKey(symId, tf) { return symId + '|' + tf; }
  function cachedChart(symId, tf) {
    var c = chartCache[cacheKey(symId, tf)];
    if (!c) return null;
    return c;
  }

  /* 차트 데이터 로드 (뷰 단위) */
  function loadChartData(view, silent) {
    var item = SYM[view.symId]; if (!item) return Promise.resolve();
    var tf = view.tf;
    var seq = ++view.loadSeq;
    view.loading = true;
    if (!silent) { view.err = ''; }
    view.scheduleRender();
    var p;
    if (item.kind === 'coin') p = fetchCoinCandles(item, tf);
    else if (item.market === 'KR') p = fetchKrCandles(item, tf);
    else p = fetchUsCandles(item, tf);
    return p.then(function (res) {
      if (seq !== view.loadSeq) return;
      view.loading = false;
      view.failN = 0;
      clearTimeout(view.retryT); view.retryT = 0;
      view.err = '';
      view.stale = !!res.stale;
      view.lastLoadAt = Date.now();
      view.setData(res.candles, res.src, false);
      chartCache[cacheKey(view.symId, tf)] = { candles: res.candles, src: res.src, at: Date.now(), demo: false };
      var q = quotes[view.symId];
      if (q && q.real && q.p > 0) view.tryPushQuote(q);
      updateLiveBadges(); scheduleUiRefresh(true);
    }).catch(function (err) {
      if (seq !== view.loadSeq) return;
      view.loading = false;
      view.err = String((err && err.message) || err || '');
      view.failN = (view.failN || 0) + 1;
      /* v1.4.0 · 가짜 DEMO 캔들 폴백 완전 폐지 — 실제 캔들 캐시가 있으면 그대로 두고 다시 시도한다.
         v1.5.1 · 일시적 실패 1회로 '재연결 중'에 고착하지 않는다 — 2회 연속 실패부터 stale(아주 얇은 1줄 칩),
         재시도 간격은 2.5→5→10→15초 백오프 · 장 마감 시간대엔 칩에 '장 마감 · 마지막 체결 기준' 표기 */
      var c = chartCache[cacheKey(view.symId, tf)];
      if (!view.candles.length && c && !c.demo && c.candles && c.candles.length) {
        view.setData(c.candles, c.src, false); view.stale = true;
      } else if (view.candles.length) {
        view.stale = view.failN >= 2;
      } else {
        view.candles = []; view.stale = false; view._ready = true;
      }
      if (!view.retryT) {
        var delay = [2500, 5000, 10000, 15000][Math.min(3, Math.max(0, view.failN - 1))] || 15000;
        view.retryT = setTimeout(function () {
          view.retryT = 0;
          if (ui.open && view.symId === item.id && view.tf === tf) loadChartData(view, true);
        }, delay);
      }
      view.scheduleRender();
      updateLiveBadges(); scheduleUiRefresh(true);
    });
  }

  /* 활성 차트 주기적 갱신 (봉 확정·거래량 반영) — 주/월/년봉은 무거우니 간격을 늘린다 */
  function startRefreshLoop() {
    clearInterval(refreshTimer);
    refreshTimer = setInterval(function () {
      if (!ui.open || document.hidden) return;   /* v4.12.56 · 0원 다이어트 #8 — 백그라운드(숨김 탭)면 스킵 */
      var v = (ui.tab === 'coin') ? VIEWS.coin : (ui.tab === 'stock' ? VIEWS.stock : null);
      if (v && v.symId && !v.loading) {
        var age = Date.now() - (v.lastLoadAt || 0);
        var minGap = (v.tf === '1mo' || v.tf === '1y') ? 300000 : (v.tf === '1w' ? 120000 : (v.tf === '1d' ? 60000 : 20000));
        if (age >= minGap) loadChartData(v, true);
      }
      recordSnapshot(false); saveAcc(false);
    }, 20000);
  }

  function startFeeds() {
    stopFeeds();
    var tick = function () {
      if (!ui.open || document.hidden) return;   /* v4.12.56 · 0원 다이어트 #8 — document.hidden 가드(포그라운드 주기 그대로) */
      var needKr = (ui.tab === 'stock' && ui.stockMarket === 'KR') || acc.positions.some(function (p) { return p.kind === 'stock' && SYM[p.symId] && SYM[p.symId].market === 'KR'; })
        || acc.pending.some(function (o) { return o.kind === 'stock' && SYM[o.symId] && SYM[o.symId].market === 'KR'; });
      var needUs = (ui.tab === 'stock' && ui.stockMarket === 'US') || acc.positions.some(function (p) { return p.kind === 'stock' && SYM[p.symId] && SYM[p.symId].market === 'US'; })
        || acc.pending.some(function (o) { return o.kind === 'stock' && SYM[o.symId] && SYM[o.symId].market === 'US'; });
      if (needKr) fetchKrQuotes().catch(function () {});
      if (needUs) fetchUsQuotes().catch(function () {});
    };
    tick();
    feedTimers.push(setInterval(tick, 3000));
    var coinTick = function () {
      if (!ui.open || document.hidden) return;   /* v4.12.56 · document.hidden 가드 */
      var needCoin = ui.tab === 'coin' || acc.positions.some(function (p) { return p.kind === 'coin'; }) || acc.pending.some(function (o) { return o.kind === 'coin'; });
      if (needCoin) fetchCoinQuotes().catch(function () {});
    };
    coinTick();
    feedTimers.push(setInterval(coinTick, 8000));
    /* 체결이 뜸한 순간에도 2초 안에 가격이 움직이도록 — WS 가 3초 넘게 조용하면 1분봉 최신가로 조용히 보충 */
    feedTimers.push(setInterval(function () {
      if (!ui.open || document.hidden) return;   /* v4.12.56 · document.hidden 가드 */
      if (RT.mode === 'upbit-ws' && RT.symId && Date.now() - RT.lastTickAt > 3000) {
        var it = SYM[RT.symId]; if (!it) return;
        fetchJson('https://api.upbit.com/v1/candles/minutes/1?market=KRW-' + it.tk + '&count=1', 5000).then(function (arr) {
          if (RT.symId === it.id && Array.isArray(arr) && arr.length) onCoinTick(it.id, num(arr[0].trade_price), 0, num(arr[0].timestamp) || Date.now(), 'poll');
        }).catch(function () {});
      }
    }, 2000));
    /* 코인 탭이면 실시간 WS 시작(이미 코인 포지션·미체결 주문이 있으면 백그라운드 유지) */
    if (ui.tab === 'coin' && VIEWS.coin && VIEWS.coin.symId) startCoinRealtime(VIEWS.coin.symId);
    else if (acc.positions.some(function (p) { return p.kind === 'coin'; }) || acc.pending.some(function (o) { return o.kind === 'coin'; })) {
      var pos = acc.positions.filter(function (p) { return p.kind === 'coin'; })[0];
      var pendCoin = acc.pending.filter(function (o) { return o.kind === 'coin'; })[0];
      startCoinRealtime(pos ? pos.symId : (pendCoin ? pendCoin.symId : 'btc'));
    }
    startRefreshLoop();
    /* v4.12.56 · 0원 다이어트 #8 — 탭 복귀(visibilitychange) 시 즉시 1회 갱신 */
    if (visHandler) { try { document.removeEventListener('visibilitychange', visHandler); } catch (_) {} }
    visHandler = function () {
      if (document.hidden || !ui.open) return;
      try { tick(); coinTick(); } catch (_) {}
      var v = (ui.tab === 'coin') ? VIEWS.coin : (ui.tab === 'stock' ? VIEWS.stock : null);
      if (v && v.symId && !v.loading) loadChartData(v, true);
    };
    try { document.addEventListener('visibilitychange', visHandler); } catch (_) {}
  }
  function stopFeeds() {
    feedTimers.forEach(function (t) { clearInterval(t); });
    feedTimers = [];
    clearInterval(refreshTimer); refreshTimer = 0;
    if (visHandler) { try { document.removeEventListener('visibilitychange', visHandler); } catch (_) {} visHandler = null; }
  }

  /* ────────────────────────────────────────────────────────────────
     5) 자체 고성능 Canvas 차트 엔진 (캔들 · 보조지표 · 작도 · 크로스헤어)
     ──────────────────────────────────────────────────────────────── */
  var TAU = Math.PI * 2;
  var drawStore = lsGet(DRAW_KEY, {}) || {};
  if (typeof drawStore !== 'object' || Array.isArray(drawStore)) drawStore = {};
  function drawKey(symId, tf) { return symId + '|' + tf; }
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
  function distToSeg(px, py, x1, y1, x2, y2) {
    var dx = x2 - x1, dy = y2 - y1;
    var len2 = dx * dx + dy * dy;
    if (len2 <= 1e-9) return Math.hypot(px - x1, py - y1);
    var t = clamp(((px - x1) * dx + (py - y1) * dy) / len2, 0, 1);
    return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
  }

  function createChartView(cv, kind) {
    var view = {
      cv: cv, ctx: cv.getContext('2d'), kind: kind,
      symId: '', tf: '1m', candles: [], ind: null, indDirty: true,
      src: '', demo: false, loading: false, err: '', stale: false, lastLoadAt: 0, _ready: false, loadSeq: 0,
      flags: { ma: true, bb: false, vol: true, rsi: false, macd: false },
      tool: null, anchor: null, dragging: null, preview: null,
      drawings: [], sel: null, hover: null, crossTip: null, crossBtnPos: null,
      vb: { bars: kind === 'coin' ? 64 : 68, offset: 0 },
      geom: null, raf: 0, onInfo: null, retryT: 0, failN: 0
    };
    view.scheduleRender = function () {
      if (view.raf) return;
      view.raf = requestAnimationFrame(function () { view.raf = 0; renderChart(view); });
    };
    view.setData = function (candles, src, demo) {
      view.candles = (candles || []).slice();
      view.src = src || ''; view.demo = !!demo;
      view.indDirty = true; view.vb.offset = 0; view._ready = true;
      view.scheduleRender();
    };
    view.pushTick = function (price, vol, ts) { pushTickView(view, price, vol, ts); };
    view.tryPushQuote = function (q) { tryPushQuoteView(view, q); };
    view.loadDrawings = function () {
      var arr = drawStore[drawKey(view.symId, view.tf)];
      view.drawings = Array.isArray(arr) ? arr.slice() : [];
      view.sel = null; view.anchor = null; view.preview = null;
      view.scheduleRender();
    };
    view.saveDrawings = function () {
      var k = drawKey(view.symId, view.tf);
      if (view.drawings.length) drawStore[k] = view.drawings.slice();
      else delete drawStore[k];
      lsSet(DRAW_KEY, drawStore);
    };
    bindChartEvents(view);
    return view;
  }

  function pushTickView(view, price, vol, ts) {
    if (!(price > 0)) return;
    var arr = view.candles;
    if (!arr.length) return;
    var bucket = tfBucketStart(ts || Date.now(), view.tf);
    var last = arr[arr.length - 1];
    if (bucket === last.t) {
      last.c = price;
      if (price > last.h) last.h = price;
      if (price < last.l) last.l = price;
      last.v = (last.v || 0) + (vol || 0);
    } else if (bucket > last.t) {
      arr.push({ t: bucket, o: price, h: price, l: price, c: price, v: vol || 0 });
      if (arr.length > MAX_CANDLES) arr.shift();
      if (view.vb.offset > 0) view.vb.offset = Math.min(view.vb.offset + 1, Math.max(0, arr.length - 15));
    } else {
      return;
    }
    view.indDirty = true;
    view.scheduleRender();
  }

  function tryPushQuoteView(view, q) {
    if (!(q && q.p > 0) || !view._ready || !view.candles.length) return;
    if (view.kind === 'coin') { pushTickView(view, q.p, 0, Date.now()); return; }
    var bucket = tfBucketStart(Date.now(), view.tf);
    var last = view.candles[view.candles.length - 1];
    if (bucket === last.t) pushTickView(view, q.p, 0, Date.now());
    else if (bucket > last.t && q.sessionOpen) pushTickView(view, q.p, 0, Date.now());
    /* 장 마감 상태에선 마지막 봉을 건드리지 않고 헤더 가격만 실시간으로 보여 준다 */
  }

  /* v1.5.1 · 최대 축소 = 로드된 전체 봉(candles.length, 최대 420봉)까지 한 화면에 */
  function maxBarsOf(view) { return Math.max(24, (view.candles && view.candles.length) || 24); }
  function maxOffsetOf(view) {
    var len = (view.candles || []).length;
    if (!len) return 0;
    var b = clamp(view.vb.bars || 24, 15, Math.max(15, len));
    return Math.max(0, len - b);
  }
  function computeGeom(view) {
    var W = Math.max(240, view.cv.clientWidth || (view.cv.parentElement && view.cv.parentElement.clientWidth) || 344);
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    var mainH = 152;
    var volH = view.flags.vol ? 26 : 0;
    var rsiH = view.flags.rsi ? 50 : 0;
    var macdH = view.flags.macd ? 50 : 0;
    var gap = 5, axisH = 16;
    var H = 4 + mainH + (volH ? gap + volH : 0) + (rsiH ? gap + rsiH : 0) + (macdH ? gap + macdH : 0) + axisH + 2;
    if (view.cv.width !== Math.round(W * dpr)) view.cv.width = Math.round(W * dpr);
    if (view.cv.height !== Math.round(H * dpr)) view.cv.height = Math.round(H * dpr);
    view.cv.style.height = H + 'px';
    view.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    var plotL = 4, plotR = W - (view.kind === 'coin' ? 74 : 54), plotW = Math.max(60, plotR - plotL);
    var y = 4;
    var main = { top: y, h: mainH, bottom: y + mainH }; y = main.bottom;
    var vol = null; if (volH) { vol = { top: y + gap, h: volH, bottom: y + gap + volH }; y = vol.bottom; }
    var rsi = null; if (rsiH) { rsi = { top: y + gap, h: rsiH, bottom: y + gap + rsiH }; y = rsi.bottom; }
    var macd = null; if (macdH) { macd = { top: y + gap, h: macdH, bottom: y + gap + macdH }; y = macd.bottom; }
    var data = view.candles, len = data.length;
    if (len) view.vb.bars = clamp(view.vb.bars || 68, 24, Math.max(24, len));   /* 데이터 로드 전에는 기본 bars 유지(24로 깎이지 않게) */
    var bars = view.vb.bars;
    var maxOff = len ? Math.max(0, len - clamp(bars, 15, Math.max(15, len))) : 0;
    view.vb.offset = clamp(view.vb.offset, 0, maxOff);
    var end = Math.max(1, len - view.vb.offset);
    var start = Math.max(0, end - bars);
    var vis = data.slice(start, end);
    var count = Math.max(vis.length, 1);
    var bw = plotW / count;
    return {
      W: W, H: H, dpr: dpr, plotL: plotL, plotR: plotR, plotW: plotW, main: main, vol: vol, rsi: rsi, macd: macd,
      vis: vis, start: start, end: end, count: count, bw: bw, axisY: y + 4, tfMs: TF_BY_K[view.tf].ms, minP: 0, maxP: 1, yP: null
    };
  }
  function xIdx(g, k) { return g.plotL + (k + 0.5) * g.bw; }
  function timeToX(g, t) {
    var vis = g.vis; if (!vis.length) return g.plotL;
    if (t <= vis[0].t) return xIdx(g, 0);
    if (t >= vis[vis.length - 1].t) return xIdx(g, vis.length - 1);
    var lo = 0, hi = vis.length - 1;
    while (hi - lo > 1) { var mid = (lo + hi) >> 1; if (vis[mid].t <= t) lo = mid; else hi = mid; }
    var span = vis[hi].t - vis[lo].t || 1;
    var f = clamp((t - vis[lo].t) / span, 0, 1);
    return xIdx(g, lo) + (xIdx(g, hi) - xIdx(g, lo)) * f;
  }
  function pxToData(view, g, px, py) {
    var k = clamp(Math.floor((px - g.plotL) / g.bw), 0, g.vis.length - 1);
    var c = g.vis[k];
    var p = g.maxP - (py - g.main.top) / g.main.h * (g.maxP - g.minP);
    return { t: c.t, p: p };
  }

  function renderChart(view) {
    var g = computeGeom(view);
    view.geom = g;
    var ctx = view.ctx;
    var item = SYM[view.symId] || { kind: view.kind, market: '', name: '' };
    ctx.clearRect(0, 0, g.W, g.H);
    var bg = ctx.createLinearGradient(0, 0, 0, g.H);
    bg.addColorStop(0, '#0d1528'); bg.addColorStop(1, '#080d19');
    ctx.fillStyle = bg; ctx.fillRect(0, 0, g.W, g.H);
    ctx.textBaseline = 'middle';
    if (!g.vis.length) {
      ctx.fillStyle = '#7f8ca3'; ctx.font = '600 12px ' + FONT; ctx.textAlign = 'center';
      ctx.fillText(view.loading ? '차트 불러오는 중…' : '차트 데이터가 없어요', g.W / 2, g.H / 2);
      if (view.onInfo) view.onInfo(view, null, false);
      return;
    }
    if (view.indDirty || !view.ind) { view.ind = computeIndicators(view.candles); view.indDirty = false; }
    var ind = view.ind;
    var i /* loop */;
    var minP = Infinity, maxP = -Infinity;
    for (i = 0; i < g.vis.length; i++) { if (g.vis[i].l < minP) minP = g.vis[i].l; if (g.vis[i].h > maxP) maxP = g.vis[i].h; }
    var addR = function (arr) { for (var q = g.start; q < g.end; q++) { var v = arr[q]; if (isFinite(v)) { if (v < minP) minP = v; if (v > maxP) maxP = v; } } };
    if (view.flags.ma) { addR(ind.ma5); addR(ind.ma20); addR(ind.ma60); }
    if (view.flags.bb) { addR(ind.bb.up); addR(ind.bb.lo); }
    if (!isFinite(minP) || !isFinite(maxP)) { minP = 0; maxP = 1; }
    if (maxP - minP < 1e-9) { maxP += 1; minP -= 1; }
    var padP = (maxP - minP) * 0.075; minP -= padP; maxP += padP;
    g.minP = minP; g.maxP = maxP;
    var yP = function (p) { return g.main.top + (maxP - p) / (maxP - minP) * g.main.h; };
    g.yP = yP;

    /* 그리드 + 오른쪽 가격 축 — v4.12.86 · 시장 종목차트(chartColors) 토큰과 같은 색·위치 */
    ctx.lineWidth = 1;
    ctx.font = '600 9.5px ' + FONT;
    ctx.save(); ctx.globalAlpha = 0.5; ctx.strokeStyle = '#1c2431';
    for (var r = 0; r <= 4; r++) {
      var gy = g.main.top + g.main.h * r / 4;
      ctx.beginPath(); ctx.moveTo(g.plotL, Math.round(gy) + 0.5); ctx.lineTo(g.plotR, Math.round(gy) + 0.5); ctx.stroke();
      var pv = maxP - (maxP - minP) * r / 4;
      ctx.globalAlpha = 1; ctx.fillStyle = '#7b8799'; ctx.textAlign = 'left';
      /* v4.12.67 · P2-25 — 가격축 눈금을 호가 단위로 반올림(184,038 → 184,000) */
      ctx.fillText(axisStr(item, tickRound(item, pv)), g.plotR + 5, gy);
      ctx.globalAlpha = 0.5;
    }
    ctx.restore();
    /* 세로 그리드 — 시장 차트처럼 점선 */
    ctx.save(); ctx.setLineDash([2, 4]); ctx.strokeStyle = 'rgba(28,36,49,.7)';
    for (var vgi = 1; vgi < 5; vgi++) {
      var vx = g.plotL + g.plotW * vgi / 5;
      ctx.beginPath(); ctx.moveTo(Math.round(vx) + 0.5, g.main.top); ctx.lineTo(Math.round(vx) + 0.5, g.main.bottom); ctx.stroke();
    }
    ctx.restore();

    /* 캔들 — v1.5.1 · 아주 얇을 때(bw<2.2px)는 1px 수직 라인으로 또렷하게(몸통·꼬리 뭉개짐 방지) */
    var thin = g.bw < 2.2;
    var bodyW = thin ? 1 : Math.max(1, Math.min(28, Math.round(g.bw * 0.68)));
    var wickW = thin ? 1 : (g.bw >= 16 ? 2 : g.bw >= 5 ? 1.4 : 1);
    for (var k = 0; k < g.vis.length; k++) {
      var c = g.vis[k];
      var cx = thin ? Math.round(xIdx(g, k)) + 0.5 : Math.round(xIdx(g, k)) + 0.5;
      var up = c.c >= c.o;
      var col = up ? COL.up : COL.down;
      ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = wickW;
      ctx.beginPath(); ctx.moveTo(cx, yP(c.h)); ctx.lineTo(cx, yP(c.l)); ctx.stroke();
      var yo = yP(c.o), yc = yP(c.c);
      var top = Math.min(yo, yc), bh = Math.max(1, Math.abs(yo - yc));
      ctx.fillRect(cx - bodyW / 2, top, bodyW, bh);
    }

    var linePath = function (arr, color, width, dash, yMap) {
      ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = width || 1.3;
      if (dash) ctx.setLineDash(dash);
      ctx.beginPath(); var st = false;
      for (var q = g.start; q < g.end; q++) {
        var v = arr[q]; if (!isFinite(v)) continue;
        var x = xIdx(g, q - g.start), y = (yMap || yP)(v);
        if (!st) { ctx.moveTo(x, y); st = true; } else ctx.lineTo(x, y);
      }
      ctx.stroke(); ctx.restore();
    };

    /* 볼린저밴드 */
    if (view.flags.bb) {
      ctx.save(); ctx.beginPath(); var st = false;
      for (i = g.start; i < g.end; i++) { var vu = ind.bb.up[i]; if (!isFinite(vu)) continue; var x1 = xIdx(g, i - g.start), y1 = yP(vu); if (!st) { ctx.moveTo(x1, y1); st = true; } else ctx.lineTo(x1, y1); }
      for (i = g.end - 1; i >= g.start; i--) { var vl = ind.bb.lo[i]; if (!isFinite(vl)) continue; ctx.lineTo(xIdx(g, i - g.start), yP(vl)); }
      ctx.closePath(); ctx.fillStyle = 'rgba(106,169,255,.065)'; ctx.fill(); ctx.restore();
      linePath(ind.bb.up, 'rgba(140,180,255,.72)', 1, [4, 3]);
      linePath(ind.bb.lo, 'rgba(140,180,255,.72)', 1, [4, 3]);
      linePath(ind.bb.mid, 'rgba(140,180,255,.35)', 1, []);
    }
    /* MA 5 · 20 · 60 */
    if (view.flags.ma) {
      linePath(ind.ma5, '#f0b90b', 1.4);
      linePath(ind.ma20, '#4f7cff', 1.4);
      linePath(ind.ma60, '#b07cf6', 1.4);
      /* 범례 */
      ctx.font = '700 9px ' + FONT; ctx.textAlign = 'left';
      var leg = [['MA5', '#f0b90b'], ['MA20', '#4f7cff'], ['MA60', '#b07cf6']];
      var lw = 0;
      for (var lm = 0; lm < leg.length; lm++) lw += ctx.measureText(leg[lm][0]).width + 20;
      ctx.fillStyle = 'rgba(9,15,30,.7)'; roundRect(ctx, g.plotL + 1, g.main.top + 1, lw + 4, 15, 4); ctx.fill();
      var lx = g.plotL + 3, ly = g.main.top + 8;
      for (var li = 0; li < leg.length; li++) {
        ctx.fillStyle = leg[li][1]; ctx.fillRect(lx, ly - 3, 7, 2);
        ctx.fillStyle = '#9aa7bd'; ctx.fillText(leg[li][0], lx + 9, ly - 2);
        lx += ctx.measureText(leg[li][0]).width + 20;
      }
    }

    /* 거래량 */
    if (g.vol) {
      var vmax = 0;
      for (i = g.start; i < g.end; i++) { var vv = view.candles[i].v || 0; if (vv > vmax) vmax = vv; }
      if (vmax <= 0) vmax = 1;
      for (var vk = 0; vk < g.vis.length; vk++) {
        var vc = g.vis[vk]; var vh = Math.min(1, (vc.v || 0) / vmax) * g.vol.h;
        if (vh > 0.5) {
          ctx.fillStyle = vc.c >= vc.o ? 'rgba(246,70,93,.5)' : 'rgba(47,124,246,.5)';
          ctx.fillRect(thin ? Math.round(xIdx(g, vk)) : (xIdx(g, vk) - bodyW / 2), g.vol.bottom - vh, bodyW, vh);
        }
      }
      ctx.fillStyle = '#7b8799'; ctx.font = '700 9px ' + FONT; ctx.textAlign = 'left';
      ctx.fillText('거래량', g.plotL + 3, g.vol.top + 8);
      ctx.strokeStyle = '#1c2431'; ctx.beginPath(); ctx.moveTo(g.plotL, g.vol.top - 3.5); ctx.lineTo(g.plotR, g.vol.top - 3.5); ctx.stroke();
    }

    /* RSI(14) */
    if (g.rsi) {
      ctx.fillStyle = 'rgba(255,255,255,.022)'; ctx.fillRect(g.plotL, g.rsi.top, g.plotW, g.rsi.h);
      var yR = function (v) { return g.rsi.top + (100 - clamp(v, 0, 100)) / 100 * g.rsi.h; };
      ctx.save(); ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
      ctx.strokeStyle = 'rgba(246,70,93,.62)';
      ctx.beginPath(); ctx.moveTo(g.plotL, Math.round(yR(70)) + 0.5); ctx.lineTo(g.plotR, Math.round(yR(70)) + 0.5); ctx.stroke();
      ctx.strokeStyle = 'rgba(47,124,246,.62)';
      ctx.beginPath(); ctx.moveTo(g.plotL, Math.round(yR(30)) + 0.5); ctx.lineTo(g.plotR, Math.round(yR(30)) + 0.5); ctx.stroke();
      ctx.restore();
      ctx.font = '700 8px ' + FONT; ctx.fillStyle = 'rgba(246,70,93,.92)'; ctx.textAlign = 'left';
      ctx.fillText('70', g.plotR + 5, yR(70));
      ctx.fillStyle = 'rgba(47,124,246,.92)'; ctx.fillText('30', g.plotR + 5, yR(30));
      ctx.fillStyle = '#7b8799'; ctx.font = '700 8px ' + FONT; ctx.fillText('RSI 14', g.plotL + 3, g.rsi.top + 8);
      linePath(ind.rsi, '#c084fc', 1.5, null, yR);
    }

    /* MACD(12,26,9) */
    if (g.macd) {
      var mm = ind.macd;
      var mAbs = 0;
      for (i = g.start; i < g.end; i++) {
        mAbs = Math.max(mAbs, Math.abs(mm.macd[i] || 0), Math.abs(mm.signal[i] || 0), Math.abs(mm.hist[i] || 0));
      }
      if (!(mAbs > 0)) mAbs = 1;
      var midY = g.macd.top + g.macd.h / 2;
      var yM = function (v) { return midY - (v / mAbs) * (g.macd.h / 2 - 2); };
      ctx.strokeStyle = '#1c2431'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(g.plotL, Math.round(midY) + 0.5); ctx.lineTo(g.plotR, Math.round(midY) + 0.5); ctx.stroke();
      for (var mk = 0; mk < g.vis.length; mk++) {
        var hv = mm.hist[g.start + mk] || 0;
        var y0 = yM(0), y1 = yM(hv);
        ctx.fillStyle = hv >= 0 ? 'rgba(246,70,93,.55)' : 'rgba(47,124,246,.55)';
        ctx.fillRect(xIdx(g, mk) - bodyW / 2, Math.min(y0, y1), bodyW, Math.max(1, Math.abs(y1 - y0)));
      }
      linePath(mm.macd, '#4f7cff', 1.4, null, yM);
      linePath(mm.signal, '#f0b90b', 1.4, null, yM);
      ctx.fillStyle = '#7b8799'; ctx.font = '700 8px ' + FONT; ctx.textAlign = 'left';
      ctx.fillText('MACD 12,26,9', g.plotL + 3, g.macd.top + 8);
    }

    /* v1.4.0 · 현재가 수평 점선 + 오른쪽 가격축 현재가 배지 */
    var curQ = quotes[view.symId];
    var curP = (curQ && curQ.real && curQ.p > 0) ? curQ.p : 0;
    if (curP > 0) {
      var cy = yP(curP);
      if (cy >= g.main.top - 0.5 && cy <= g.main.bottom + 0.5) {
        var ccol = (curQ.pc || 0) >= 0 ? COL.up : COL.down;
        ctx.save();
        ctx.strokeStyle = ccol; ctx.lineWidth = 1.2; ctx.setLineDash([4, 3]);
        ctx.beginPath(); ctx.moveTo(g.plotL, Math.round(cy) + 0.5); ctx.lineTo(g.plotR, Math.round(cy) + 0.5); ctx.stroke();
        ctx.restore();
        var ctag = axisStr(item, curP);
        ctx.font = '800 10px ' + FONT;
        var cbw = Math.max(ctx.measureText(ctag).width + 10, g.W - g.plotR - 4);
        var cbx = g.plotR + 3, cby = clamp(cy - 8.5, g.main.top, g.main.bottom - 17);
        ctx.fillStyle = ccol;
        roundRect(ctx, cbx, cby, cbw, 17, 4); ctx.fill();
        ctx.fillStyle = '#ffffff'; ctx.textAlign = 'left';
        ctx.fillText(ctag, cbx + 5, cby + 8.5);
      }
    }

    /* 작도 (추세선 · 수평선) */
    drawDrawings(view, g);

    /* 시간 축 */
    ctx.font = '600 9.5px ' + FONT; ctx.fillStyle = '#7b8799'; ctx.textAlign = 'center';
    var nLab = Math.min(5, g.vis.length);
    var multiDay = g.vis.length > 1 && (g.vis[g.vis.length - 1].t - g.vis[0].t) > 86400000;
    var intradayTf = (view.tf === '1m' || view.tf === '5m' || view.tf === '15m' || view.tf === '1h' || view.tf === '2h' || view.tf === '4h' || view.tf === '6h' || view.tf === '8h');
    for (var l = 0; l < nLab; l++) {
      var lk = nLab === 1 ? 0 : Math.round(l * (g.vis.length - 1) / (nLab - 1));
      var lc = g.vis[lk];
      var d = kstDate(lc.t);
      var lab = tfAxisLabel(lc.t, view.tf);
      if (intradayTf && multiDay && l === 0) lab = pad2(d.getUTCMonth() + 1) + '/' + pad2(d.getUTCDate());
      ctx.textAlign = l === 0 ? 'left' : l === nLab - 1 ? 'right' : 'center';
      ctx.fillText(lab, clamp(xIdx(g, lk), g.plotL, g.plotR), g.axisY + 6);
    }

    /* 크로스헤어 + 툴팁 (v1.4.0 — 터치/드래그 십자가 · 시고저종·등락률·거래량) */
    var hb = null;
    view.crossTip = null;
    if (view.hover && view.hover.x >= g.plotL && view.hover.x <= g.plotR && view.hover.y >= g.main.top && view.hover.y <= g.main.bottom) {
      var hk = clamp(Math.floor((view.hover.x - g.plotL) / g.bw), 0, g.vis.length - 1);
      hb = g.vis[hk];
      var hx = xIdx(g, hk);
      ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,.36)'; ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(hx, g.main.top); ctx.lineTo(hx, g.main.bottom); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(g.plotL, view.hover.y); ctx.lineTo(g.plotR, view.hover.y); ctx.stroke();
      ctx.restore();
      var hpv = maxP - (view.hover.y - g.main.top) / g.main.h * (maxP - minP);
      var htag = axisStr(item, hpv);
      ctx.font = '700 9.5px ' + FONT; var htw = ctx.measureText(htag).width + 8;
      var htabw = Math.min(htw, g.W - g.plotR - 2);
      ctx.fillStyle = '#2b3854'; roundRect(ctx, g.plotR + 1, view.hover.y - 8, htabw, 16, 4); ctx.fill();
      ctx.fillStyle = '#ffe7b0'; ctx.textAlign = 'left'; ctx.fillText(htag, g.plotR + 5, view.hover.y + 0.5);
      /* 시간 태그 */
      var ttag = barTimeStr(hb.t, view.tf);
      ctx.font = '700 9.5px ' + FONT; var ttw = ctx.measureText(ttag).width + 10;
      var ttx = clamp(hx - ttw / 2, g.plotL, g.plotR - ttw);
      ctx.fillStyle = '#2b3854'; roundRect(ctx, ttx, g.axisY - 1, ttw, 15, 4); ctx.fill();
      ctx.fillStyle = '#ffe7b0'; ctx.textAlign = 'center'; ctx.fillText(ttag, ttx + ttw / 2, g.axisY + 6);

      /* 툴팁 박스 — 시간 · 시 · 고 · 저 · 종 · 등락률 · 거래량 */
      var prevClose = hk > 0 ? g.vis[hk - 1].c : hb.o;
      var chgPct = prevClose > 0 ? (hb.c / prevClose - 1) * 100 : 0;
      var tipW = 118, tipH = 90;
      var tipX = (hx + 10 + tipW + 4 <= g.plotR) ? hx + 10 : Math.max(g.plotL + 2, hx - 10 - tipW);
      var tipY = clamp(view.hover.y - tipH / 2, g.main.top + 3, g.main.bottom - tipH - 3);
      view.crossTip = { x: tipX, y: tipY, w: tipW, h: tipH };
      ctx.save();
      ctx.fillStyle = 'rgba(8,13,26,.95)'; roundRect(ctx, tipX, tipY, tipW, tipH, 7); ctx.fill();
      ctx.strokeStyle = 'rgba(232,180,62,.55)'; ctx.lineWidth = 1; roundRect(ctx, tipX + 0.5, tipY + 0.5, tipW - 1, tipH - 1, 7); ctx.stroke();
      ctx.textAlign = 'left'; ctx.font = '800 9px ' + FONT; ctx.fillStyle = '#ffe7b0';
      ctx.fillText(barTimeStr(hb.t, view.tf), tipX + 7, tipY + 11);
      var trows = [
        ['시', briefStr(item, hb.o), '#c7d0e2'],
        ['고', briefStr(item, hb.h), '#f6465d'],
        ['저', briefStr(item, hb.l), '#3d8bff'],
        ['종', briefStr(item, hb.c), hb.c >= hb.o ? '#f6465d' : '#3d8bff'],
        ['등', fmtPct(chgPct), chgPct >= 0 ? '#f6465d' : '#3d8bff'],
        ['량', fmtVol(hb.v), '#c7d0e2']
      ];
      for (var tr = 0; tr < trows.length; tr++) {
        var ry = tipY + 23 + tr * 11.5;
        ctx.font = '700 8.5px ' + FONT; ctx.fillStyle = '#8e9bb0'; ctx.textAlign = 'left';
        ctx.fillText(trows[tr][0], tipX + 7, ry);
        ctx.font = '800 9.5px ' + FONT; ctx.fillStyle = trows[tr][2]; ctx.textAlign = 'right';
        ctx.fillText(String(trows[tr][1]), tipX + tipW - 7, ry);
      }
      ctx.restore();
    }

    /* v1.4.0 · 구멍 오버레이 제거(v1.5.1) — 재연결·지연 상태는 차트 위 1줄 상태 칩(#mlpStockChip/#mlpCoinChip)으로만 표시 */
    updateCrossBtn(view);
    if (view._updatePanReset) view._updatePanReset();
    if (view.onInfo) view.onInfo(view, hb || g.vis[g.vis.length - 1], !!hb);
  }

  /* v1.5.1 · '시세 재연결 중…' 차트 중앙 오버레이 — 폐지(캔들을 가리지 않음) · 상태 칩으로 대체 */
  function drawReconnectOverlay(view, g) { /* no-op */ }

  function drawDrawings(view, g) {
    var ctx = view.ctx;
    var list = view.drawings.slice();
    if (view.anchor) {
      var anc = view.anchor;
      var tx = timeToX(g, anc.t), ty = g.yP(anc.p);
      ctx.save(); ctx.fillStyle = '#ffe7b0'; ctx.strokeStyle = 'rgba(255,231,176,.8)'; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(tx, ty, 4, 0, TAU); ctx.fill();
      ctx.beginPath(); ctx.arc(tx, ty, 8, 0, TAU); ctx.stroke();
      ctx.restore();
    }
    if (view.preview) list = list.concat([view.preview]);
    for (var i = 0; i < list.length; i++) {
      var d = list[i];
      var selected = !!(view.sel && d.id === view.sel);
      ctx.save();
      if (d.type === 'trend') {
        var x1 = timeToX(g, d.t1), y1 = g.yP(d.p1), x2 = timeToX(g, d.t2), y2 = g.yP(d.p2);
        ctx.strokeStyle = selected ? '#ffe7b0' : 'rgba(232,180,62,.92)';
        ctx.lineWidth = selected ? 2.2 : 1.5;
        if (selected) { ctx.shadowColor = 'rgba(232,180,62,.85)'; ctx.shadowBlur = 8; }
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        ctx.shadowBlur = 0;
        if (selected || d.id === 'preview') {
          ctx.fillStyle = '#ffe7b0';
          ctx.beginPath(); ctx.arc(x1, y1, 3.4, 0, TAU); ctx.fill();
          ctx.beginPath(); ctx.arc(x2, y2, 3.4, 0, TAU); ctx.fill();
        }
      } else if (d.type === 'hline') {
        var y = g.yP(d.p);
        if (y < g.main.top - 2 || y > g.main.bottom + 2) { ctx.restore(); continue; }
        ctx.strokeStyle = selected ? '#ffe7b0' : 'rgba(232,180,62,.88)';
        ctx.lineWidth = selected ? 2 : 1.3;
        ctx.setLineDash([6, 4]);
        ctx.beginPath(); ctx.moveTo(g.plotL, Math.round(y) + 0.5); ctx.lineTo(g.plotR, Math.round(y) + 0.5); ctx.stroke();
        ctx.setLineDash([]);
        var item = SYM[view.symId] || { kind: view.kind, market: '' };
        var tag = axisStr(item, d.p);
        ctx.font = '700 9.5px ' + FONT;
        var tw = Math.min(66, ctx.measureText(tag).width + 8);
        ctx.fillStyle = selected ? '#ffe7b0' : 'rgba(232,180,62,.95)';
        roundRect(ctx, g.plotR - tw - 1, y - 8, tw, 16, 4); ctx.fill();
        ctx.fillStyle = '#1a1206'; ctx.textAlign = 'center';
        ctx.fillText(tag, g.plotR - 1 - tw / 2, y + 0.5);
        if (selected) { ctx.fillStyle = '#ffe7b0'; ctx.beginPath(); ctx.arc(g.plotL + 6, y, 3.5, 0, TAU); ctx.fill(); }
      }
      ctx.restore();
    }
  }

  function hitTestDrawing(view, g, x, y) {
    var best = null, bestD = 14;
    for (var i = view.drawings.length - 1; i >= 0; i--) {
      var d = view.drawings[i];
      if (d.type === 'hline') {
        var ly = g.yP(d.p);
        if (y >= g.main.top - 8 && y <= g.main.bottom + 8) {
          var dd = Math.abs(y - ly);
          if (dd < bestD) { bestD = dd; best = d; }
        }
      } else if (d.type === 'trend') {
        var x1 = timeToX(g, d.t1), y1 = g.yP(d.p1), x2 = timeToX(g, d.t2), y2 = g.yP(d.p2);
        var ds = distToSeg(x, y, x1, y1, x2, y2);
        if (ds < bestD) { bestD = ds; best = d; }
      }
    }
    return best;
  }

  function addDrawing(view, d) {
    var item = { id: 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), type: d.type };
    if (d.type === 'trend') { item.t1 = d.t1; item.p1 = d.p1; item.t2 = d.t2; item.p2 = d.p2; }
    else if (d.type === 'hline') { item.p = d.p; item.t = d.t || Date.now(); }
    view.drawings.push(item);
    view.sel = item.id;
    view.saveDrawings();
    view.scheduleRender();
    if (typeof updateDrawCount === 'function') updateDrawCount(view);
    return item;
  }
  function undoDrawing(view) {
    if (!view.drawings.length) { toast('실행취소할 작도가 없어요'); return; }
    var removed = view.drawings.pop();
    if (view.sel === removed.id) view.sel = null;
    view.saveDrawings(); view.scheduleRender();
    if (typeof updateDrawCount === 'function') updateDrawCount(view);
  }
  function clearDrawings(view) {
    if (!view.drawings.length) { toast('지울 작도가 없어요'); return; }
    view.drawings = []; view.sel = null; view.anchor = null; view.preview = null;
    view.saveDrawings(); view.scheduleRender();
    if (typeof updateDrawCount === 'function') updateDrawCount(view);
    toast('🧹 작도를 모두 지웠어요');
  }

  /* ══ v1.4.0 · 십자가 → 지정가 자동 입력 헬퍼 ══ */
  function crossPriceAt(view, g, y) {
    if (!g || !(g.maxP > 0) || !(g.maxP > g.minP)) return 0;
    if (y < g.main.top || y > g.main.bottom) return 0;
    var p = g.maxP - (y - g.main.top) / g.main.h * (g.maxP - g.minP);
    if (!(p > 0)) return 0;
    var item = SYM[view.symId]; if (!item) return 0;
    return tickRound(item, p);
  }
  function crossLimitPrice(view) {
    if (!view || !view.hover) return 0;
    return crossPriceAt(view, view.geom, view.hover.y);
  }
  function setCross(view, g, px, py, mouse) {
    var inX = px >= g.plotL && px <= g.plotR;
    if (mouse && !(inX && py >= g.main.top && py <= g.main.bottom)) {
      if (view.hover) { view.hover = null; view.crossTip = null; view.scheduleRender(); updateCrossBtn(view); }
      return;
    }
    view.hover = { x: clamp(px, g.plotL, g.plotR), y: clamp(py, g.main.top, g.main.bottom) };
    view.scheduleRender();
    applyCrossLimit(view);
  }
  function applyCrossLimit(view) {
    if (!view || ui.orderType[view.kind] !== 'limit') { updateCrossBtn(view); return; }
    var px = crossLimitPrice(view); if (!(px > 0)) { updateCrossBtn(view); return; }
    var item = SYM[view.symId]; var inp = limitEl(view.kind);
    if (inp && item) {
      var s = limitInputStr(item, px);
      if (inp.value !== s) { inp.value = s; updateOrderPanel(); }
    }
    updateCrossBtn(view);
  }
  function updateCrossBtn(view) {
    if (!view || !els || !els.modal) return;
    var btn = view.kind === 'coin' ? els.coinCrossBtn : els.stockCrossBtn;
    if (!btn) return;
    var g = view.geom;
    var px = crossLimitPrice(view);
    var show = !!(view.hover && g && px > 0 && ui.orderType[view.kind] === 'market' && view.crossTip && view.crossTip.w > 0);
    if (!show) { if (!btn.hidden) btn.hidden = true; return; }
    var tip = view.crossTip;
    if (btn.hidden) { btn.hidden = false; btn.textContent = '이 가격으로 지정가'; }
    var bw = btn.offsetWidth || 112, bh = btn.offsetHeight || 26;
    var left = clamp(tip.x, 2, Math.max(2, g.W - bw - 2));
    var top = tip.y + tip.h + 4;
    if (top + bh > g.H - 2) top = Math.max(2, tip.y - bh - 4);
    btn.style.left = Math.round(left) + 'px';
    btn.style.top = Math.round(top) + 'px';
  }
  function applyCrossBtn(kind) {
    var view = kind === 'coin' ? VIEWS.coin : VIEWS.stock;
    if (!view) return;
    var px = crossLimitPrice(view); if (!(px > 0)) return;
    var item = SYM[view.symId]; if (!item) return;
    setOrderType(kind, 'limit');
    var inp = limitEl(kind);
    if (inp) inp.value = limitInputStr(item, px);
    updateOrderPanel();
    toast('🎯 지정가 탭으로 전환 · ' + priceStr(item, px) + ' 입력했어요');
    view.scheduleRender();
  }

  /* v1.6.0 · 차트 래퍼(.mlp-cvwrap) 바깥을 터치/클릭하면 십자가·툴팁 즉시 해제.
     document pointerdown(capture) — preventDefault() 절대 금지! 누른 버튼·탭·지표 등 원래 동작은 그대로 간다. */
  var crossOutsideBound = false;
  function bindCrossOutside() {
    if (crossOutsideBound) return;
    crossOutsideBound = true;
    document.addEventListener('pointerdown', function (ev) {
      var t = ev.target;
      var wrap = (t && t.closest) ? t.closest('.mlp-cvwrap') : null;
      if (wrap) return;                      /* 차트 안쪽 터치는 십자가 생성·이동(기존 동작) */
      if (!ui.open) return;
      ['stock', 'coin'].forEach(function (kind) {
        var v = VIEWS[kind]; if (!v) return;
        if (v.hover || v.crossTip) {
          v.hover = null; v.crossTip = null; v.dragging = null;
          v.scheduleRender(); updateCrossBtn(v);
          try { if (v._unlockIfIdle) v._unlockIfIdle(); } catch (_) {}
        }
      });
    }, true);
  }

  function bindChartEvents(view) {
    var cv = view.cv;
    bindCrossOutside();
    /* v4.12.86 · 평소 touch-action: pan-y(모달 세로 스크롤 자연스럽게) ·
       핀치 줌 / 300ms 꾹·탭 십자가 / 그리기 도구 / 전체화면에서만 none(.locked) */
    function setLock(on) {
      view._locked = !!on;
      try { cv.style.touchAction = on ? 'none' : 'pan-y'; } catch (_) {}
      cv.classList.toggle('locked', !!on);
    }
    function unlockIfIdle() {
      if (Object.keys(view._ptrs).length > 1) return;
      if (view.tool || ui.fs) return;
      if (view.hover) return;
      setLock(false);
    }
    view._setLock = setLock;
    view._unlockIfIdle = unlockIfIdle;
    setLock(!!(ui.fs || view.tool));
    view._ptrs = {};
    function local(ev) { var r = cv.getBoundingClientRect(); return { x: ev.clientX - r.left, y: ev.clientY - r.top }; }
    var lpTimer = 0;
    function clearLP() { if (lpTimer) { clearTimeout(lpTimer); lpTimer = 0; } }
    function showTapCross(p) {
      var g = view.geom; if (!g) return;
      if (p.y < g.main.top || p.y > g.main.bottom || p.x < g.plotL - 4 || p.x > g.plotR + 4) return;
      setLock(true);
      setCross(view, g, clamp(p.x, g.plotL, g.plotR), clamp(p.y, g.main.top, g.main.bottom));
      updateCrossBtn(view);
    }
    cv.addEventListener('pointerdown', function (ev) {
      var g = view.geom; if (!g || !g.vis.length) return;
      var p = local(ev);
      var isTouch = (ev.pointerType === 'touch' || ev.pointerType === 'pen');
      view._ptType = ev.pointerType || 'mouse';
      view._ptrs[ev.pointerId] = 1;
      clearLP();
      if (Object.keys(view._ptrs).length > 1) { view.dragging = null; view.anchor = null; view.preview = null; setLock(true); return; }
      var inMain = p.y >= g.main.top && p.y <= g.main.bottom && p.x >= g.plotL - 4 && p.x <= g.plotR + 4;
      if (view.tool === 'hline') {
        if (!inMain) return;
        var d = pxToData(view, g, p.x, p.y);
        addDrawing(view, { type: 'hline', p: d.p, t: d.t });
        return;
      }
      if (view.tool === 'trend') {
        if (!inMain) return;
        var d2 = pxToData(view, g, p.x, p.y);
        if (view.anchor) {
          addDrawing(view, { type: 'trend', t1: view.anchor.t, p1: view.anchor.p, t2: d2.t, p2: d2.p });
          view.anchor = null; view.preview = null; view.scheduleRender();
          return;
        }
        view.anchor = { t: d2.t, p: d2.p };
        view.dragging = { kind: 'trend', pointerId: ev.pointerId, startX: p.x, startY: p.y, moved: false };
        try { cv.setPointerCapture(ev.pointerId); } catch (_) {}
        view.scheduleRender();
        return;
      }
      if (view.tool) return;
      var lastPanelBottom = g.macd ? g.macd.bottom : g.rsi ? g.rsi.bottom : g.vol ? g.vol.bottom : g.main.bottom;
      var inStrip = p.y > lastPanelBottom + 2;
      if (!inMain && !inStrip) return;
      if (isTouch) {
        /* v4.12.86 · 평소 좌우 드래그 = 부드러운 팬 · 300ms 꾹 = 십자가 고정 · 짧은 탭 1회 = 십자가 고정 */
        view.dragging = { kind: 'pan', pointerId: ev.pointerId, startX: p.x, startY: p.y, startOff: view.vb.offset, startT: Date.now(), moved: false, panning: false, axis: null };
        if (inMain) {
          lpTimer = setTimeout(function () {
            lpTimer = 0;
            if (!view.dragging || view.dragging.kind !== 'pan' || view.dragging.moved) return;
            var g2 = view.geom; if (!g2) return;
            view.dragging = { kind: 'cross', pointerId: ev.pointerId, startX: p.x, startY: p.y, moved: true, pinned: true };
            try { if (navigator.vibrate) navigator.vibrate(10); } catch (_) {}
            setLock(true);
            setCross(view, g2, p.x, p.y);
            updateCrossBtn(view);
          }, 300);
        }
        try { cv.setPointerCapture(ev.pointerId); } catch (_) {}
        return;
      }
      /* 마우스 — 기존 호버 십자가 · 아래 스트립 드래그 팬 */
      if (inMain) {
        view.dragging = { kind: 'cross', pointerId: ev.pointerId, startX: p.x, startY: p.y, moved: false };
        setCross(view, g, p.x, p.y);
        try { cv.setPointerCapture(ev.pointerId); } catch (_) {}
      } else {
        view.dragging = { kind: 'pan', pointerId: ev.pointerId, startX: p.x, startY: p.y, startOff: view.vb.offset, startT: Date.now(), moved: false, panning: true, axis: 'x' };
        try { cv.setPointerCapture(ev.pointerId); } catch (_) {}
      }
    });
    cv.addEventListener('pointermove', function (ev) {
      var g = view.geom; if (!g) return;
      if (Object.keys(view._ptrs).length > 1) return;   /* 핀치 줌 중에는 십자가·팬을 멈춘다 */
      var p = local(ev);
      view._ptType = ev.pointerType || view._ptType || 'mouse';
      var dr = view.dragging;
      if (dr) {
        if (dr.kind === 'cross') {
          if (Math.hypot(p.x - dr.startX, p.y - dr.startY) > 3) dr.moved = true;
          setCross(view, g, p.x, p.y);
          return;
        }
        if (dr.kind === 'trend') {
          var dx = p.x - dr.startX, dy = p.y - dr.startY;
          if (Math.hypot(dx, dy) > 9) dr.moved = true;
          if (dr.moved && view.anchor) {
            var d = pxToData(view, g, clamp(p.x, g.plotL, g.plotR), clamp(p.y, g.main.top, g.main.bottom));
            view.preview = { id: 'preview', type: 'trend', t1: view.anchor.t, p1: view.anchor.p, t2: d.t, p2: d.p };
            view.scheduleRender();
          }
          return;
        }
        if (dr.kind === 'pan') {
          var dx2 = p.x - dr.startX, dy2 = p.y - dr.startY;
          if (!dr.panning && !dr.moved) {
            var adx = Math.abs(dx2), ady = Math.abs(dy2);
            if (adx < 6 && ady < 6) return;
            clearLP();
            if (adx > ady * 1.15) { dr.axis = 'x'; dr.panning = true; setLock(true); }
            else if (ady > adx * 1.15) { dr.axis = 'y'; view.dragging = null; return; }   /* 세로 스크롤에 양보 */
            else return;
          }
          if (dr.axis !== 'x') return;
          dr.moved = true;
          var barsDelta = (p.x - dr.startX) / Math.max(1, g.bw);
          view.vb.offset = clamp(Math.round(dr.startOff + barsDelta), 0, maxOffsetOf(view));
          view.scheduleRender();
          return;
        }
      }
      if (ev.pointerType !== 'touch') setCross(view, g, p.x, p.y, true);
    });
    function finishPointer(ev) {
      var g = view.geom;
      try { delete view._ptrs[ev.pointerId]; } catch (_) {}
      clearLP();
      if (!g) return;
      var p = local(ev);
      var dr = view.dragging; view.dragging = null;
      if (!dr) { unlockIfIdle(); return; }
      try { cv.releasePointerCapture(dr.pointerId); } catch (_) {}
      if (dr.kind === 'cross') {
        /* 손을 떠도 십자가·툴팁·지정가 가격은 그 자리에 남는다 */
        setCross(view, g, p.x, p.y);
        return;
      }
      if (dr.kind === 'trend') {
        if (dr.moved && view.anchor) {
          var d = pxToData(view, g, clamp(p.x, g.plotL, g.plotR), clamp(p.y, g.main.top, g.main.bottom));
          addDrawing(view, { type: 'trend', t1: view.anchor.t, p1: view.anchor.p, t2: d.t, p2: d.p });
          view.anchor = null; view.preview = null; view.scheduleRender();
        }
        /* 짧게 탭(웨이브)한 경우엔 첫 점만 찍고 다음 탭을 기다린다 */
        return;
      }
      if (dr.kind === 'pan') {
        if (!dr.moved) {
          if (view._ptType === 'touch' || ev.pointerType === 'touch' || ev.pointerType === 'pen') {
            /* 짧은 탭 1회 → 십자가 고정 · 320ms 안에 두 번째 탭이면 최신 봉 복귀 */
            var now = Date.now();
            var inMainTap = p.y >= g.main.top && p.y <= g.main.bottom && p.x >= g.plotL - 4 && p.x <= g.plotR + 4;
            if (inMainTap) {
              if (view._lastTap && now - view._lastTap < 320 && view.vb.offset > 0) {
                view._lastTap = 0;
                view.vb.offset = 0; view.hover = null; view.crossTip = null;
                view.scheduleRender(); updateCrossBtn(view);
                setLock(false);
                toast('⏭ 최신 봉으로 돌아왔어요', 1400);
              } else {
                view._lastTap = now;
                showTapCross(p);
              }
            }
          } else {
            var hit = hitTestDrawing(view, g, p.x, p.y);
            view.sel = hit ? hit.id : null;
            view.scheduleRender();
          }
          return;
        }
        unlockIfIdle();
        if (view._updatePanReset) view._updatePanReset();
      }
    }
    cv.addEventListener('pointerup', finishPointer);
    cv.addEventListener('pointercancel', function (ev) {
      clearLP();
      try { if (ev && ev.pointerId != null) delete view._ptrs[ev.pointerId]; } catch (_) {}
      view.dragging = null; view.anchor = null; view.preview = null; view.scheduleRender();
      unlockIfIdle();
    });
    /* ══ v1.4.0 · 두 손가락 핀치 줌 — 브라우저 화면 확대 대신 차트 캔들 확대·축소 ══ */
    var pinch = null;
    function tdist(t) { var dx = t[0].clientX - t[1].clientX, dy = t[0].clientY - t[1].clientY; return Math.hypot(dx, dy) || 1; }
    cv.addEventListener('touchstart', function (ev) {
      if (ev.touches && ev.touches.length >= 2) {
        ev.preventDefault();
        clearLP();
        var g = view.geom; if (!g) return;
        view.dragging = null; view.preview = null; view.anchor = null; view._ptrs = {};
        setLock(true);
        var r = cv.getBoundingClientRect();
        var midX = (ev.touches[0].clientX + ev.touches[1].clientX) / 2 - r.left;
        pinch = { d0: tdist(ev.touches), bars0: view.vb.bars, off0: view.vb.offset, f: clamp((midX - g.plotL) / Math.max(1, g.plotW), 0, 1) };
      }
    }, { passive: false });
    cv.addEventListener('touchmove', function (ev) {
      if (ev.touches && ev.touches.length >= 2) {
        ev.preventDefault();
        if (!pinch) return;
        var d = tdist(ev.touches);
        var nb = clamp(Math.round(pinch.bars0 * pinch.d0 / d), 24, maxBarsOf(view));
        if (nb !== view.vb.bars) {
          view.vb.bars = nb;
          var maxOff = maxOffsetOf(view);
          view.vb.offset = clamp(Math.round(pinch.off0 + (pinch.bars0 - nb) * (1 - pinch.f)), 0, maxOff);
          view.scheduleRender();
        }
        return;
      }
      if (view.dragging && view.dragging.kind === 'pan' && view.dragging.panning && ev.cancelable) ev.preventDefault();
    }, { passive: false });
    cv.addEventListener('touchend', function (ev) {
      if (!ev.touches || ev.touches.length < 2) {
        if (pinch) { pinch = null; unlockIfIdle(); }
      }
    }, { passive: false });
    cv.addEventListener('touchcancel', function () { pinch = null; unlockIfIdle(); }, { passive: false });
    /* iOS Safari 페이지 핀치 줌(gesturestart) 차단 */
    cv.addEventListener('gesturestart', function (ev) { ev.preventDefault(); }, { passive: false });
    cv.addEventListener('pointerleave', function (ev) {
      if ((ev && ev.pointerType === 'touch') || view._ptType === 'touch') return;
      /* 툴팁 옆 '이 가격으로 지정가' 칩으로 마우스가 옮겨간 경우에는 십자가를 유지한다 */
      var rt = ev && ev.relatedTarget;
      if (rt && cv.parentElement && cv.parentElement.contains(rt)) return;
      view.hover = null; view.scheduleRender(); updateCrossBtn(view);
      unlockIfIdle();
    });
    cv.addEventListener('wheel', function (ev) {
      ev.preventDefault();
      var delta = ev.deltaY > 0 ? 6 : -6;
      view.vb.bars = clamp(view.vb.bars + delta, 24, maxBarsOf(view));
      view.vb.offset = clamp(view.vb.offset, 0, maxOffsetOf(view));
      view.scheduleRender();
    }, { passive: false });
    /* v4.12.86 · '최신 봉' 복귀 플로팅 버튼 — 과거로 팬한 경우에만 표시 */
    var pr = document.getElementById(view.kind === 'coin' ? 'mlpCoinPanReset' : 'mlpStockPanReset');
    view._panResetEl = pr;
    if (pr) {
      pr.addEventListener('click', function (e) {
        e.preventDefault(); e.stopPropagation();
        view.vb.offset = 0; view.scheduleRender();
        if (view._updatePanReset) view._updatePanReset();
      });
    }
    view._updatePanReset = function () {
      if (!pr) return;
      var show = (view.vb.offset || 0) > 0;
      if (pr.hidden === !show) return;
      pr.hidden = !show;
    };
  }

  /* ────────────────────────────────────────────────────────────────
     6) UI — 모달 · CSS · 화면 렌더링
     ──────────────────────────────────────────────────────────────── */
  var CSS = [
    '.mlp-backdrop{position:fixed;inset:0;z-index:190;background:rgba(3,6,14,.72);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);opacity:0;transition:opacity .26s ease;}',
    '.mlp-backdrop.on{opacity:1;}',
    '.mlp-wrap{position:fixed;inset:0;z-index:192;display:flex;align-items:flex-end;justify-content:center;pointer-events:none;}',
    '.mlp-wrap[hidden],.mlp-backdrop[hidden],.mlp[hidden],.mlp [hidden]{display:none!important;}',
    'html.mlp-open,html.mlp-open body{overflow:hidden!important;}',
    '.mlp,.mlp *{box-sizing:border-box;}',
    '.mlp{pointer-events:auto;position:relative;display:flex;flex-direction:column;width:100%;max-width:560px;height:94dvh;max-height:874px;color:#eef2f9;background:radial-gradient(120% 60% at 50% 0%,#16233f 0%,rgba(13,20,38,0) 62%),linear-gradient(180deg,#0b1224 0%,#0a101f 55%,#070c17 100%);border:1px solid rgba(232,180,62,.32);border-bottom:0;border-radius:24px 24px 0 0;box-shadow:0 -24px 70px rgba(0,0,0,.65),inset 0 1px 0 rgba(255,255,255,.06);overflow:hidden;transform:translateY(104%);transition:transform .34s cubic-bezier(.2,.9,.25,1);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Segoe UI",sans-serif;font-size:13.5px;line-height:1.38;letter-spacing:-.2px;text-align:left;color-scheme:dark;}',
    '.mlp.on{transform:translateY(0);}',
    '@media (min-width:760px){',
    '  .mlp-wrap{align-items:center;padding:20px;}',
    '  .mlp{width:480px;height:min(94dvh,890px);border:1px solid rgba(232,180,62,.32);border-radius:26px;box-shadow:0 36px 90px rgba(0,0,0,.68),inset 0 1px 0 rgba(255,255,255,.06);transform:scale(.95);opacity:0;transition:transform .24s cubic-bezier(.2,.9,.25,1),opacity .2s ease;}',
    '  .mlp.on{transform:none;opacity:1;}',
    '}',
    '.mlp:focus{outline:none;}',
    '.mlp button:focus{outline:none;}',
    '.mlp button:focus-visible{outline:2px solid rgba(232,180,62,.8);outline-offset:2px;}',
    ':where(.mlp) button{font-family:inherit;letter-spacing:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent;margin:0;border:0;background:none;color:inherit;padding:0;}',
    ':where(.mlp) h2{margin:0;}:where(.mlp) p{margin:0;}:where(.mlp) i{font-style:normal;}',
    '.mlp-grab{display:none;}',
    '@media (max-width:759px){.mlp{padding-bottom:env(safe-area-inset-bottom,0px);}.mlp-grab{display:grid;place-items:center;height:11px;flex:0 0 auto;}.mlp-grab span{width:38px;height:4px;border-radius:2px;background:rgba(255,255,255,.16);}}',
    '@media (min-width:760px){.mlp-grab{display:none;}}',
    '.mlp .up{color:#f6465d!important;}.mlp .down{color:#3d8bff!important;}.mlp .flat{color:#c7d0e2!important;}',
    /* 헤더 */
    '.mlp-hd{display:flex;align-items:center;gap:9px;padding:4px 12px 3px 14px;flex:0 0 auto;}',
    '.mlp-hd-ic{flex:0 0 auto;width:34px;height:34px;border-radius:12px;display:grid;place-items:center;font-size:18px;background:radial-gradient(circle at 30% 25%,rgba(255,231,176,.38),rgba(232,180,62,.09) 62%,transparent);border:1px solid rgba(232,180,62,.42);box-shadow:0 0 18px rgba(232,180,62,.18);}',
    '.mlp-hd-t{flex:1 1 auto;min-width:0;}',
    '.mlp-hd-t h2{font-size:16.5px;font-weight:850;letter-spacing:-.5px;color:#fff3d6;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-hd-t p{margin-top:1px;font-size:10.5px;font-weight:650;color:#9aa7bd;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-icbtn{flex:0 0 auto;width:32px;height:32px;border-radius:10px;display:grid;place-items:center;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.1)!important;color:#b9c4d8!important;font-size:14px;line-height:1;}',
    '.mlp-icbtn:active{transform:scale(.93);}',
    /* v4.12.38 · 헤더 슬림 버튼 2개(⛶ 전체화면 · 📷 캡처) — 기존 ✕ 왼쪽 · 다크/골드 톤 */
    '.mlp-hbtn{background:rgba(232,180,62,.10)!important;border:1px solid rgba(232,180,62,.42)!important;color:#ffe7b0!important;font-size:15px;}',
    '.mlp-hbtn.on{background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;color:#1a1206!important;border-color:rgba(255,231,176,.82)!important;}',
    /* 전체화면 모드 — 모달이 100vw × 100dvh (모서리 0 · 여백 0) 로 펼쳐진다 */
    '.mlp-wrap.mlp-fs{padding:0!important;align-items:stretch!important;justify-content:stretch!important;}',
    '.mlp.mlp-fs{width:100vw!important;max-width:none!important;height:100dvh!important;max-height:none!important;border:0!important;border-radius:0!important;box-shadow:none!important;transform:none!important;opacity:1!important;padding-top:env(safe-area-inset-top,0px);}',
    '.mlp.mlp-fs .mlp-grab{display:none!important;}',
    '.mlp.mlp-fs .mlp-hd{padding-top:8px;}',
    '.mlp.mlp-fs .mlp-toast{top:calc(58px + env(safe-area-inset-top,0px));}',
    '.mlp.mlp-fs .mlp-share-prev canvas{max-height:72dvh;}',
    /* 안전 배지 */
    '.mlp-safety{flex:0 0 auto;margin:8px 12px 10px;padding:4px 6px 0;font-size:9.5px;font-weight:600;letter-spacing:-.1px;text-align:center;color:rgba(160,174,198,.52);border-top:1px solid rgba(255,255,255,.06);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    /* 상단 자산 스트립 */
    '.mlp-top{flex:0 0 auto;display:flex;align-items:center;gap:8px;margin:0 12px 5px;padding:4px 7px 4px 11px;border-radius:13px;background:linear-gradient(170deg,rgba(255,255,255,.07),rgba(255,255,255,.02));border:1px solid rgba(232,180,62,.22);min-width:0;}',
    '.mlp-top-l{flex:1 1 auto;min-width:0;display:flex;align-items:baseline;gap:6px;white-space:nowrap;overflow:hidden;}',
    '.mlp-top em{font-style:normal;font-size:10.5px;font-weight:700;color:#93a0b8;}',
    '.mlp-top b{font-size:15px;font-weight:900;color:#fff3d6;font-variant-numeric:tabular-nums;letter-spacing:-.4px;}',
    '.mlp-top-r{flex:0 0 auto;display:flex;align-items:baseline;gap:4px;white-space:nowrap;}',
    '.mlp-top-r b{font-size:12.5px;font-weight:900;}',
    '.mlp-top-refill{flex:0 0 auto;height:27px;padding:0 9px;border-radius:9px;font-size:10.5px;font-weight:850;color:#ffe7b0!important;background:rgba(232,180,62,.14)!important;border:1px solid rgba(232,180,62,.5)!important;white-space:nowrap;}',
    '.mlp-top-refill:disabled{opacity:.45;}',
    /* 탭 */
    '.mlp-tabs{flex:0 0 auto;display:flex;gap:5px;padding:0 12px 6px;}',
    '.mlp-tabs button{flex:1 1 0;height:33px;border-radius:11px;font-size:12.5px;font-weight:850;letter-spacing:-.3px;color:#9aa7bd!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.08)!important;white-space:nowrap;}',
    '.mlp-tabs button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;box-shadow:0 6px 16px rgba(232,180,62,.22);}',
    /* v1.1.0 · 고정 내 보유 종목 미니 칩 바 (가로 스크롤 · 스크롤바 숨김)
       v1.2.0 · 가로 버전 — 종합 1줄 요약(총 평가손익 · N종목 · 내 계좌 ›) + 얇은 구분선 + 아래 가로 스크롤 2줄 칩 */
    '.mlp-hbar{flex:0 0 auto;display:flex;flex-direction:column;gap:6px;margin:0 12px 6px;padding:0;min-width:0;overflow:visible;}',
    '.mlp-hbar-empty{font-size:10.5px;font-weight:700;color:#7f8ca3;white-space:nowrap;padding:2px 4px;}',
    '.mlp-hsum{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:0 2px 7px;border-bottom:1px solid rgba(255,255,255,.06);min-width:0;}',
    '.mlp-hsum-l{display:inline-flex;align-items:baseline;gap:6px;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-hsum-l .hlbl{font-style:normal;flex:0 0 auto;font-size:10.5px;font-weight:800;color:#8794ae;letter-spacing:-.1px;}',
    '.mlp-hsum-l b{font-size:12.5px;font-weight:900;font-variant-numeric:tabular-nums;letter-spacing:-.3px;}',
    '.mlp-hsum-l .hpct{font-style:normal;font-size:11px;font-weight:850;font-variant-numeric:tabular-nums;letter-spacing:-.2px;}',
    '.mlp-hacct{flex:0 0 auto;display:inline-flex;align-items:center;gap:1px;padding:2px 0 2px 4px;background:none!important;border:0!important;color:#f5cf79!important;font-size:10.5px;font-weight:850;letter-spacing:-.1px;white-space:nowrap;}',
    '.mlp-hacct:active{opacity:.7;}',
    '.mlp-hacct svg{display:block;margin-left:1px;}',
    '.mlp-hchips{display:flex;align-items:stretch;gap:6px;width:100%;min-width:0;padding:2px 2px 3px 0;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:none;overscroll-behavior-x:contain;}',
    '.mlp-hchips::-webkit-scrollbar{display:none;}',
    '.mlp-hchip{flex:0 0 auto;width:max-content;display:inline-flex;flex-direction:column;align-items:flex-start;justify-content:center;gap:3px;padding:7px 11px 7px;border-radius:11px;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.09)!important;white-space:nowrap;text-align:left;line-height:1.15;}',
    '.mlp-hchip:active{transform:scale(.98);}',
    '.mlp-hchip .hl1{display:inline-flex;align-items:center;gap:4px;}',
    '.mlp-hchip em{font-style:normal;font-size:8.5px;font-weight:850;padding:1px 4px;border-radius:4px;letter-spacing:-.1px;}',
    '.mlp-hchip em.hb-spot{background:rgba(120,200,140,.16);color:#9de3b0;}',
    '.mlp-hchip em.hb-long{background:rgba(246,70,93,.2);color:#ff9aa6;}',
    '.mlp-hchip em.hb-short{background:rgba(61,139,255,.2);color:#9cc4ff;}',
    '.mlp-hchip b{font-size:11.5px;font-weight:800;color:#e7edf8;}',
    '.mlp-hchip .hl2{display:inline-flex;align-items:baseline;gap:6px;font-size:11px;font-weight:850;font-variant-numeric:tabular-nums;letter-spacing:-.2px;}',
    '.mlp-hchip.cur{border-color:#e8b43e!important;background:rgba(232,180,62,.14)!important;box-shadow:0 0 0 1px rgba(232,180,62,.32);}',
    /* v1.1.0 · 시장가 | 지정가 토글 · 지정가 입력 · 미체결 컴팩트 목록 */
    /* v1.6.0 · 주문 박스 1줄 칼정렬 — [시장가|지정가] + [25|50|75|전액] 같은 줄 · 지정가일 때만 2번째 줄 */
    '.mlp-orow{display:flex;align-items:center;gap:6px;min-width:0;}',
    '.mlp-otype{display:flex;flex:0 0 auto;height:30px;border-radius:10px;overflow:hidden;border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.03);}',
    '.mlp-otype button{height:28px!important;padding:0 10px!important;font-size:11px;font-weight:850;color:#9aa7bd!important;background:transparent!important;border:0!important;border-radius:0!important;white-space:nowrap;}',
    '.mlp-otype button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;}',
    '.mlp-orow .mlp-wchips{flex:1 1 auto;display:flex;gap:4px;min-width:0;}',
    '.mlp-orow .mlp-wchips button{flex:1 1 0;height:30px;border-radius:10px;font-size:11px;font-weight:850;color:#9aa7bd!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.09)!important;white-space:nowrap;min-width:0;padding:0;}',
    '.mlp-orow .mlp-wchips button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-limitrow{display:flex;align-items:center;gap:5px;min-width:0;}',
    '.mlp-limitrow[hidden]{display:none!important;}',
    '.mlp-limitlb{flex:0 0 auto;height:30px;padding:0 9px;border-radius:10px;font-size:10.5px;font-weight:850;letter-spacing:-.2px;color:#ffe7b0!important;background:rgba(232,180,62,.12)!important;border:1px solid rgba(232,180,62,.4)!important;white-space:nowrap;}',
    '.mlp-limitlb:active{transform:scale(.96);}',
    '.mlp-step{flex:0 0 auto;width:34px;height:30px;padding:0;border-radius:10px;font-size:15px;font-weight:850;line-height:1;color:#ffe7b0!important;background:rgba(232,180,62,.12)!important;border:1px solid rgba(232,180,62,.4)!important;white-space:nowrap;display:inline-flex;align-items:center;justify-content:center;}',
    '.mlp-step:active{transform:scale(.95);}',
    '.mlp-limit{flex:1 1 auto;min-width:0;height:30px;padding:0 9px;border-radius:10px;border:1px solid rgba(232,180,62,.35);background:rgba(8,12,24,.6);color:#fff3d6;font-size:12px;font-weight:800;font-family:inherit;font-variant-numeric:tabular-nums;text-align:center;}',
    '.mlp-limit:focus{outline:none;border-color:rgba(232,180,62,.8);}',
    '.mlp-limit::placeholder{color:#6b7890;font-weight:700;}',
    '.mlp-pendmini{display:flex;flex-direction:column;gap:4px;max-height:64px;overflow-y:auto;scrollbar-width:none;}',
    '.mlp-pendmini::-webkit-scrollbar{display:none;}',
    '.mlp-pendmini[hidden]{display:none!important;}',
    '.mlp-pendlist{display:flex;flex-direction:column;gap:5px;}',
    '.mlp-prow{display:flex;align-items:center;gap:5px;padding:4px 6px;border-radius:8px;background:rgba(232,180,62,.07);border:1px solid rgba(232,180,62,.26);font-size:10px;min-width:0;}',
    '.mlp-prow .ptag{flex:0 0 auto;padding:1px 5px;border-radius:5px;font-size:8.5px;font-weight:850;white-space:nowrap;}',
    '.mlp-prow .ptag.buy,.mlp-prow .ptag.long{background:rgba(246,70,93,.2);color:#ff9aa6;}',
    '.mlp-prow .ptag.sell,.mlp-prow .ptag.short{background:rgba(61,139,255,.2);color:#9cc4ff;}',
    '.mlp-prow .pnm{flex:0 0 auto;font-weight:800;color:#e7edf8;white-space:nowrap;}',
    '.mlp-prow .pinfo{flex:1 1 auto;min-width:0;font-weight:700;color:#c7d0e2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    '.mlp-prow .pamt{flex:0 0 auto;font-weight:750;color:#93a0b8;white-space:nowrap;font-variant-numeric:tabular-nums;}',
    '.mlp-prow button{flex:0 0 auto;height:22px;padding:0 7px;border-radius:6px;font-size:9.5px;font-weight:850;color:#ff9aa6!important;background:rgba(246,70,93,.12)!important;border:1px solid rgba(246,70,93,.4)!important;white-space:nowrap;}',
    /* 본문 */
    '.mlp-body{flex:1 1 auto;min-height:0;overflow-y:auto;overflow-x:hidden;padding:0 12px 12px;-webkit-overflow-scrolling:touch;overscroll-behavior:auto;}',
    '.mlp-body::-webkit-scrollbar{width:0;height:0;display:none;}',
    '.mlp-pane{display:flex;flex-direction:column;gap:5px;min-width:0;}',
    /* 시장 행 */
    '.mlp-mkrow{display:flex;align-items:center;gap:8px;min-width:0;}',
    '.mlp-mkseg{display:flex;gap:4px;flex:0 0 auto;}',
    '.mlp-mkseg button{height:27px;padding:0 10px;border-radius:9px;font-size:11.5px;font-weight:800;color:#9aa7bd!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.09)!important;white-space:nowrap;}',
    '.mlp-mkseg button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-mknote{flex:1 1 auto;min-width:0;font-size:10px;font-weight:750;color:#8ea0bd;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    /* 종목 칩 */
    '.mlp-syms{display:flex;gap:5px;overflow-x:auto;overflow-y:hidden;padding-bottom:2px;scrollbar-width:none;-webkit-overflow-scrolling:touch;}',
    '.mlp-syms::-webkit-scrollbar{display:none;}',
    '.mlp-chip{flex:0 0 auto;min-width:84px;padding:3px 9px 3px;border-radius:11px;background:rgba(255,255,255,.04)!important;border:1px solid rgba(255,255,255,.08)!important;display:flex;flex-direction:column;align-items:flex-start;gap:1px;text-align:left;}',
    '.mlp-chip.on{border-color:rgba(232,180,62,.7)!important;background:rgba(232,180,62,.12)!important;box-shadow:0 0 0 1px rgba(232,180,62,.28);}',
    '.mlp-chip b{font-size:11px;font-weight:800;color:#e7edf8;white-space:nowrap;line-height:1.15;}',
    '.mlp-chip span{font-size:10.5px;font-weight:800;color:#fff3d6;font-variant-numeric:tabular-nums;white-space:nowrap;line-height:1.15;}',
    '.mlp-chip i{font-style:normal;font-size:9.5px;font-weight:800;font-variant-numeric:tabular-nums;white-space:nowrap;line-height:1.15;}',
    /* 시세 헤더 */
    /* v1.3.1 · 선택 종목·현재가 카드 — 좌측 종목정보 / 우측 '🔍 종목 검색' 버튼(세로 중앙 정렬) */
    '.mlp-quote{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:5px 10px 5px;border-radius:13px;background:linear-gradient(170deg,rgba(255,255,255,.06),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.07);min-width:0;}',
    '.mlp-q-main{flex:1 1 auto;min-width:0;overflow:hidden;}',
    '.mlp-q-name{font-size:12.5px;font-weight:850;color:#fff3d6;display:flex;align-items:center;gap:4px;white-space:nowrap;overflow:hidden;min-width:0;}',
    '.mlp-q-nm{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}',
    '.mlp-q-name em{flex:0 0 auto;font-style:normal;font-size:10.5px;font-weight:700;color:#8e9bb0;}',
    '.mlp-q-name i{flex:0 0 auto;}',
    '.mlp-q-px{display:flex;align-items:baseline;gap:6px;margin-top:1px;white-space:nowrap;min-width:0;overflow:hidden;}',
    '.mlp-q-px b{font-size:21px;font-weight:900;letter-spacing:-.6px;color:#fff;font-variant-numeric:tabular-nums;line-height:1.15;}',
    '.mlp-q-px span{font-size:12.5px;font-weight:850;font-variant-numeric:tabular-nums;}',
    '.mlp-q-sub{margin-top:1px;font-size:10px;font-weight:650;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-bd{font-style:normal;font-size:9.5px;font-weight:850;padding:1px 5px;border-radius:5px;letter-spacing:-.1px;white-space:nowrap;}',
    '.mlp-bd.kr{background:rgba(106,169,255,.18);color:#9cc4ff;border:1px solid rgba(106,169,255,.4);}',
    '.mlp-bd.us{background:rgba(192,132,252,.18);color:#d8b4fe;border:1px solid rgba(192,132,252,.4);}',
    '.mlp-bd.coin{background:rgba(232,180,62,.18);color:#ffe7b0;border:1px solid rgba(232,180,62,.45);}',
    '.mlp-bd.spot{background:rgba(120,200,140,.16);color:#9de3b0;border:1px solid rgba(120,200,140,.4);}',
    '.mlp-bd.long{background:rgba(246,70,93,.2);color:#ff9aa6;border:1px solid rgba(246,70,93,.45);}',
    '.mlp-bd.short{background:rgba(61,139,255,.2);color:#9cc4ff;border:1px solid rgba(61,139,255,.45);}',
    '.mlp-risk{padding:6px 10px;border-radius:10px;font-size:10.5px;font-weight:800;line-height:1.35;color:#ff9aa6;background:rgba(246,70,93,.12);border:1px solid rgba(246,70,93,.45);}',
    /* 차트 카드 */
    '.mlp-chart{border-radius:13px;background:linear-gradient(180deg,rgba(12,19,36,.92),rgba(8,13,25,.92));border:1px solid rgba(255,255,255,.08);padding:5px 6px 4px;min-width:0;}',
    '.mlp-tfrow{display:flex;align-items:center;gap:6px;padding:0 1px 4px;}',
    /* v1.5.1 · 상태 줄(차트 위) — 왼쪽 얇은 상태 칩(시세 재연결/장 마감) · 오른쪽 LIVE 배지(타임프레임 가림 0) */
    '.mlp-statrow{display:flex;align-items:center;justify-content:flex-end;gap:6px;padding:0 3px 3px;min-height:15px;min-width:0;}',
    '.mlp-stchip{flex:0 1 auto;margin-right:auto;min-width:0;display:inline-flex;align-items:center;gap:3px;padding:1px 6px;border-radius:6px;font-size:9px;font-weight:800;letter-spacing:-.1px;color:#ffb86b;background:rgba(255,184,107,.09);border:1px solid rgba(255,184,107,.34);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-stchip.calm{color:#e8b43e;background:rgba(232,180,62,.07);border-color:rgba(232,180,62,.3);}',
    '.mlp-stchip[hidden]{display:none!important;}',
    '.mlp-tfs{display:flex;gap:4px;flex:1 1 auto;min-width:0;overflow-x:auto;scrollbar-width:none;}',
    '.mlp-tfs::-webkit-scrollbar{display:none;}',
    '.mlp-tfs button{flex:0 0 auto;height:25px;padding:0 8px;border-radius:8px;font-size:10.5px;font-weight:800;color:#9aa7bd!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.08)!important;white-space:nowrap;}',
    '.mlp-tfs button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-live{flex:0 0 auto;display:inline-flex;align-items:center;gap:4px;font-size:9.5px;font-weight:850;color:#9de3b0;white-space:nowrap;}',
    '.mlp-live i{width:6px;height:6px;border-radius:50%;background:#4ae07c;box-shadow:0 0 6px #4ae07c;}',
    '.mlp-live b{font-weight:850;}',
    '.mlp-live.demo{color:#e8b43e;}',
    '.mlp-live.demo i{background:#e8b43e;box-shadow:none;}',
    '.mlp-live.warn{color:#ffb86b;}',
    '.mlp-live.warn i{background:#ffb86b;box-shadow:0 0 6px #ffb86b;}',
    '.mlp-live.off{color:#8e9bb0;}',
    '.mlp-live.off i{background:#8e9bb0;box-shadow:none;}',
    /* v1.6.0 · 툴바 접기 — 평소엔 타임프레임 1줄만, [📐 지표·도구]를 누를 때만 스르륵 펼침 */
    '.mlp-idxbtn{flex:0 0 auto;display:inline-flex;align-items:center;gap:3px;height:25px;padding:0 8px;border-radius:8px;font-size:10.5px;font-weight:850;letter-spacing:-.2px;color:#ffe7b0!important;background:rgba(232,180,62,.10)!important;border:1px solid rgba(232,180,62,.42)!important;white-space:nowrap;}',
    '.mlp-idxbtn.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-idxbtn:active{transform:scale(.96);}',
    '.mlp-idxbtn i{font-style:normal;font-weight:900;}',
    '.mlp-indrow{display:flex;align-items:center;gap:5px;padding:0 1px;min-width:0;max-height:0;opacity:0;overflow:hidden;pointer-events:none;transition:max-height .22s ease,opacity .16s ease,padding .2s ease;}',
    '.mlp-indrow.on{max-height:40px;opacity:1;padding:2px 1px 4px;pointer-events:auto;overflow:visible;}',
    '.mlp-inds{display:flex;gap:4px;flex:1 1 auto;min-width:0;overflow-x:auto;scrollbar-width:none;}',
    '.mlp-inds::-webkit-scrollbar{display:none;}',
    '.mlp-tools{display:flex;gap:4px;flex:0 0 auto;}',
    '.mlp-inds button,.mlp-tools button{flex:0 0 auto;height:24px;padding:0 7px;border-radius:7px;font-size:10px;font-weight:800;letter-spacing:-.2px;color:#9aa7bd!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.08)!important;white-space:nowrap;}',
    '.mlp-inds button.on,.mlp-tools button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-cvwrap{position:relative;width:100%;border-radius:9px;overflow:hidden;background:#090f1e;}',
    '.mlp-cvwrap canvas{display:block;width:100%;height:auto;-webkit-tap-highlight-color:transparent;cursor:crosshair;touch-action:pan-y;}',
    '.mlp-cvwrap canvas.locked{touch-action:none!important;}',
    '.mlp-panreset{position:absolute;right:6px;top:6px;z-index:5;height:24px;padding:0 8px;border-radius:999px;font-size:10px;font-weight:850;letter-spacing:-.2px;white-space:nowrap;color:#ffe7b0!important;background:rgba(11,18,36,.82)!important;border:1px solid rgba(232,180,62,.55)!important;box-shadow:0 4px 12px rgba(0,0,0,.4);}',
    '.mlp-panreset[hidden]{display:none!important;}',
    '.mlp-panreset:active{transform:scale(.95);}',
    /* v1.4.0 · 십자가 툴팁 옆 원터치 '이 가격으로 지정가' 칩 */
    '.mlp-crossbtn{position:absolute;z-index:6;height:26px;padding:0 10px;border-radius:8px;font-size:10.5px;font-weight:850;letter-spacing:-.2px;white-space:nowrap;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.9)!important;box-shadow:0 6px 16px rgba(0,0,0,.5);}',
    '.mlp-crossbtn[hidden]{display:none!important;}',
    '.mlp-crossbtn:active{transform:scale(.95);}',
    '.mlp-ohlc{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:2px 9px;padding:3px 6px 0;font-size:9px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:visible;font-variant-numeric:tabular-nums;}',
    '.mlp-ohlc span{white-space:nowrap;}',
    '.mlp-ohlc b{font-weight:800;color:#c7d0e2;}',
    '.mlp-drawhint{padding:3px 4px 0;font-size:10px;font-weight:750;color:#ffe7b0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    /* 주문 패널 — 모바일에서 항상 하단 고정(3초 매수) */
    '.mlp-order{position:sticky;bottom:-10px;z-index:6;display:flex;flex-direction:column;gap:6px;margin:0 -3px;padding:8px 3px 6px;background:linear-gradient(180deg,rgba(10,16,31,0) 0,#0a101f 12px,#0a101f 100%);min-width:0;}',
    '.mlp-wrow{display:flex;align-items:center;gap:7px;min-width:0;}',
    '.mlp-wlb{flex:0 0 auto;font-size:10.5px;font-weight:800;color:#93a0b8;white-space:nowrap;}',
    '.mlp-wchips{flex:1 1 auto;display:flex;gap:4px;min-width:0;}',
    '.mlp-wchips button{flex:1 1 0;height:30px;border-radius:9px;font-size:11.5px;font-weight:850;color:#9aa7bd!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.09)!important;white-space:nowrap;min-width:0;}',
    '.mlp-wchips button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-levrow{display:flex;align-items:center;gap:7px;min-width:0;}',
    /* v4.12.51 · 🔁 기존 포지션 배율 변경 — 증거금 반환/추가 안내 + 원탭 버튼 */
    '.mlp-levchg{display:flex;flex-direction:column;gap:4px;margin:2px 0 2px;}',
    '.mlp-levchg[hidden]{display:none;}',
    '.mlp-lc-row{display:flex;flex-direction:column;gap:3px;}',
    '.mlp-lc-info{margin:0;text-align:center;font-size:10px;font-weight:750;color:#9fb0c9;letter-spacing:-.2px;}',
    '.mlp-lc-btn{width:100%;min-height:32px;padding:5px 8px;border-radius:9px;font-family:inherit;font-size:10.5px;font-weight:850;line-height:1.25;letter-spacing:-.3px;color:#ffe7b0;background:linear-gradient(180deg,rgba(245,196,81,.2),rgba(245,196,81,.08));border:1px solid rgba(245,196,81,.55);white-space:normal;word-break:keep-all;}',
    '.mlp-lc-btn.need{color:#b9c9e6;background:rgba(91,157,255,.1);border-color:rgba(91,157,255,.45);}',
    '.mlp-levchips{flex:1 1 auto;display:flex;gap:4px;min-width:0;}',
    '.mlp-levchips button{flex:1 1 0;height:30px;border-radius:9px;font-size:11.5px;font-weight:850;color:#9aa7bd!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.09)!important;white-space:nowrap;min-width:0;font-variant-numeric:tabular-nums;}',
    '.mlp-levchips button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-levchips button.hi.on{color:#fff!important;background:linear-gradient(135deg,#ff5c70,#f6465d 55%,#d92e46)!important;border-color:rgba(255,140,152,.65)!important;}',
    '.mlp-sum{font-size:11px;font-weight:750;color:#c7d0e2;text-align:center;white-space:normal;overflow:visible;text-overflow:clip;line-height:1.42;word-break:keep-all;padding:2px 4px 0;font-variant-numeric:tabular-nums;}',
    '#mlpCoinSum{white-space:normal;}',
    '.mlp-liq{padding:5px 9px;border-radius:9px;font-size:10.5px;font-weight:800;color:#ffe7b0;text-align:center;background:rgba(232,180,62,.09);border:1px solid rgba(232,180,62,.3);white-space:normal;overflow:visible;line-height:1.5;font-variant-numeric:tabular-nums;}',
    '.mlp-liq .mlp-liq2{display:block;font-weight:700;color:#c9d4e8;font-size:10px;}',
    '.mlp-holnote{display:flex;flex-direction:column;gap:2px;margin:0 0 7px;padding:8px 10px;border-radius:11px;border:1px solid rgba(245,158,11,.5);background:rgba(245,158,11,.10);font-size:11px;line-height:1.45;color:var(--tx,#e8eef8);word-break:keep-all;}',
    '.mlp-holnote b{font-size:11.5px;font-weight:850;color:#f6b73c;}',
    '.mlp-holnote span{font-weight:750;}',
    '.mlp-holnote em{font-style:normal;font-size:10.5px;color:var(--tx-2,#a8b6d4);}',
    '.mlp-big2 button.sched{filter:saturate(.72);box-shadow:none!important;}',
    '.mlp-big2{display:flex;gap:6px;}',
    '.mlp-big2 button{flex:1 1 0;height:48px;border-radius:13px;font-size:14px;font-weight:900;letter-spacing:-.3px;display:inline-flex;align-items:center;justify-content:center;gap:3px;white-space:nowrap;min-width:0;}',
    '.mlp-big2 button em{font-style:normal;font-size:11.5px;font-weight:800;opacity:.92;}',
    '.mlp-big2 .mlp-bbuy{color:#fff!important;background:linear-gradient(135deg,#ff5c70,#f6465d 55%,#d92e46)!important;border:1px solid rgba(255,140,152,.6)!important;box-shadow:0 8px 20px rgba(246,70,93,.28);}',
    '.mlp-big2 .mlp-bsell{color:#fff!important;background:linear-gradient(135deg,#5aa3ff,#3d8bff 55%,#2a6ddb)!important;border:1px solid rgba(150,195,255,.6)!important;box-shadow:0 8px 20px rgba(61,139,255,.28);}',
    '.mlp-big2 button:active{transform:scale(.975);}',
    '.mlp-hold{font-size:10.5px;font-weight:700;color:#93a0b8;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    /* 내 계좌 — 영웅문S 스타일 고밀도 잔고 */
    '.mlp-asset{padding:9px 11px 9px;border-radius:15px;background:radial-gradient(120% 80% at 50% 0%,rgba(232,180,62,.13),rgba(232,180,62,0) 60%),linear-gradient(170deg,rgba(255,255,255,.07),rgba(255,255,255,.02));border:1px solid rgba(232,180,62,.3);min-width:0;}',
    '.mlp-asset-hd{display:flex;align-items:flex-end;justify-content:space-between;gap:8px;min-width:0;}',
    '.mlp-asset-hd em{display:block;font-style:normal;font-size:10.5px;font-weight:750;color:#93a0b8;white-space:nowrap;}',
    '.mlp-asset-hd em span{color:#6f7d96;font-weight:650;margin-left:4px;}',
    '.mlp-asset-tot{min-width:0;}',
    '.mlp-asset-tot b{display:block;font-size:23px;font-weight:900;letter-spacing:-.8px;color:#fff;line-height:1.16;font-variant-numeric:tabular-nums;white-space:nowrap;}',
    '.mlp-asset-ret{text-align:right;flex:0 0 auto;}',
    '.mlp-asset-ret b{display:block;font-size:16px;font-weight:900;font-variant-numeric:tabular-nums;white-space:nowrap;}',
    '.mlp-kg{display:grid;grid-template-columns:repeat(3,1fr);gap:5px 6px;margin-top:7px;padding-top:7px;border-top:1px solid rgba(255,255,255,.08);}',
    '.mlp-kg div{min-width:0;}',
    '.mlp-kg em{display:block;font-style:normal;font-size:9.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-kg b{display:block;margin-top:1px;font-size:11.5px;font-weight:850;color:#e7edf8;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:-.2px;}',
    '.mlp-alloc{margin-top:8px;}',
    '.mlp-allocbar{display:flex;height:7px;border-radius:4px;overflow:hidden;background:rgba(255,255,255,.07);}',
    '.mlp-allocbar i{display:block;height:100%;transition:width .3s ease;}',
    '.mlp-allocbar .stk{background:#f6465d;}',
    '.mlp-allocbar .coin{background:#e8b43e;}',
    '.mlp-allocbar .cash{background:#3d8bff;}',
    '.mlp-alloclb{display:flex;justify-content:space-between;margin-top:4px;font-size:9.5px;font-weight:750;color:#93a0b8;}',
    '.mlp-alloclb b{color:#e7edf8;font-variant-numeric:tabular-nums;}',
    '.mlp-curve{padding:8px 10px 5px;border-radius:13px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.07);}',
    '.mlp-sechd{display:flex;align-items:baseline;justify-content:space-between;gap:8px;padding:1px 2px;}',
    '.mlp-sechd b{font-size:12.5px;font-weight:850;color:#fff3d6;letter-spacing:-.3px;}',
    '.mlp-sechd span{font-size:10px;font-weight:700;color:#8e9bb0;}',
    '.mlp-curve canvas{display:block;width:100%;height:64px;margin-top:3px;}',
    '.mlp-sharebtn{width:100%;height:42px;border-radius:12px;font-size:13px;font-weight:900;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.72)!important;box-shadow:0 8px 20px rgba(232,180,62,.24);}',
    '.mlp-statgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;}',
    '.mlp-statgrid div{padding:6px 5px;border-radius:11px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);min-width:0;text-align:center;}',
    '.mlp-statgrid em{display:block;font-style:normal;font-size:9px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-statgrid b{display:block;margin-top:2px;font-size:11.5px;font-weight:900;color:#fff3d6;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-statgrid i{display:block;font-style:normal;font-size:8.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-poslist,.mlp-tradelist{display:flex;flex-direction:column;gap:5px;}',
    '.mlp-pos{padding:7px 9px 6px;border-radius:12px;background:linear-gradient(170deg,rgba(255,255,255,.065),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.09);cursor:pointer;min-width:0;}',
    '.mlp-pos:active{background:rgba(255,255,255,.08);}',
    '.mlp-pos-hd{display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;}',
    '.mlp-pos-nm{display:flex;align-items:center;gap:4px;min-width:0;white-space:nowrap;overflow:hidden;}',
    '.mlp-pos-nm b{font-size:12.5px;font-weight:850;color:#fff3d6;white-space:nowrap;}',
    '.mlp-pos-pnl{flex:0 0 auto;display:flex;align-items:baseline;gap:5px;white-space:nowrap;font-variant-numeric:tabular-nums;}',
    '.mlp-pos-pnl b{font-size:12.5px;font-weight:900;}',
    '.mlp-pos-pnl span{font-size:11px;font-weight:850;}',
    '.mlp-pos-g{display:grid;grid-template-columns:repeat(4,1fr);gap:3px 5px;margin-top:5px;}',
    '.mlp-pos-g div{min-width:0;}',
    '.mlp-pos-g em{display:block;font-style:normal;font-size:8.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-pos-g span{display:block;font-size:10.5px;font-weight:800;color:#dbe4f3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    '.mlp-pos-g2{margin-top:4px;padding-top:4px;border-top:1px dashed rgba(255,255,255,.09);align-items:center;}',
    '.mlp-pos-btn button{width:100%;height:28px;border-radius:8px;font-size:10.5px;font-weight:850;color:#ffe7b0!important;background:rgba(232,180,62,.14)!important;border:1px solid rgba(232,180,62,.5)!important;white-space:nowrap;}',
    '.mlp-trade{display:flex;align-items:center;gap:6px;padding:6px 8px;border-radius:10px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.06);font-size:10.5px;min-width:0;}',
    '.mlp-trade .tm{flex:0 0 auto;color:#8e9bb0;font-weight:700;font-variant-numeric:tabular-nums;}',
    '.mlp-trade .tag{flex:0 0 auto;padding:1px 5px;border-radius:5px;font-size:9px;font-weight:850;white-space:nowrap;}',
    '.mlp-trade .tag.buy,.mlp-trade .tag.long{background:rgba(246,70,93,.2);color:#ff9aa6;}',
    '.mlp-trade .tag.sell,.mlp-trade .tag.short{background:rgba(61,139,255,.2);color:#9cc4ff;}',
    '.mlp-trade .tag.open{background:rgba(232,180,62,.2);color:#ffe7b0;}',
    '.mlp-trade .tag.close{background:rgba(120,200,140,.18);color:#9de3b0;}',
    '.mlp-trade .tag.liq{background:rgba(255,255,255,.16);color:#fff;}',
    '.mlp-trade .nm{flex:1 1 auto;min-width:0;font-weight:800;color:#e7edf8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-trade .nm i{font-style:normal;font-weight:650;color:#8e9bb0;font-size:9.5px;margin-left:3px;}',
    '.mlp-trade .amt{flex:0 0 auto;font-weight:850;white-space:nowrap;font-variant-numeric:tabular-nums;}',
    '.mlp-empty{padding:14px 10px;border-radius:12px;border:1px dashed rgba(255,255,255,.14);text-align:center;font-size:11.5px;font-weight:700;color:#8e9bb0;line-height:1.6;}',
    '.mlp-refillbox{padding:4px 0 2px;text-align:center;}',
    '.mlp-refillbtn{width:100%;height:40px;border-radius:12px;font-size:12.5px;font-weight:850;color:#ffe7b0!important;background:rgba(232,180,62,.12)!important;border:1px solid rgba(232,180,62,.48)!important;}',
    '.mlp-refillbtn:disabled{opacity:.45;}',
    '.mlp-refillbox p{margin:5px 0 0;font-size:10px;font-weight:650;color:#7f8ca3;}',
    /* 공유 오버레이 */
    '.mlp-share{position:absolute;inset:0;z-index:30;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.975),rgba(6,10,20,.995));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);padding:10px 12px calc(12px + env(safe-area-inset-bottom,0px));overflow-y:auto;}',
    '.mlp-share-hd{display:flex;align-items:center;justify-content:space-between;padding:2px 2px 8px;flex:0 0 auto;}',
    '.mlp-share-hd b{font-size:14.5px;font-weight:900;color:#fff3d6;}',
    '.mlp-share-prev{flex:0 1 auto;display:flex;justify-content:center;padding:2px 0;min-height:0;}',
    '.mlp-share-prev canvas{display:block;width:auto;max-width:100%;height:auto;max-height:60dvh;border-radius:12px;box-shadow:0 16px 40px rgba(0,0,0,.55);}',
    '.mlp-share-meta{flex:0 0 auto;text-align:center;font-size:10.5px;font-weight:700;color:#8e9bb0;padding:6px 0 8px;}',
    '.mlp-share-btns{flex:0 0 auto;display:flex;gap:6px;}',
    '.mlp-share-save{flex:1 1 auto;height:46px;border-radius:13px;font-size:14px;font-weight:900;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.72)!important;}',
    /* v4.12.52 · 슬림 다크/골드 1~2줄 토스트 — 상단 고정(주문 요약 가림 0) · 예: 🔁 10×→20× · +5,000만원 반환 · 청산가 … */
    /* v4.12.54b · 토스트를 모달 헤더("통합 모의투자"·닫기) 아래로 내려 제목 가림 0건 (예전 top:6px 가 헤더를 덮었다) */
    '.mlp-toast{position:absolute;left:50%;top:58px;z-index:40;transform:translate(-50%,-8px);max-width:94%;padding:6px 12px;border-radius:11px;background:linear-gradient(135deg,rgba(20,27,46,.94),rgba(8,12,22,.96));color:#ffe7b0;border:1px solid rgba(232,180,62,.55);font-size:10.5px;font-weight:800;letter-spacing:-.3px;line-height:1.3;text-align:center;opacity:0;pointer-events:none;transition:opacity .18s,transform .18s;box-shadow:0 8px 22px rgba(0,0,0,.5);white-space:normal;word-break:keep-all;}',
    '.mlp-toast.on{opacity:1;transform:translate(-50%,0);}',
    /* v1.3.1 · 🔍 종목 검색 버튼 — 선택 종목·현재가 카드 오른쪽(다크/골드 · 세로 중앙 정렬 · 줄바꿈 금지) */
    '.mlp-searchbtn{flex:0 0 auto;align-self:center;display:inline-flex;align-items:center;justify-content:center;gap:2px;height:32px;padding:0 10px;border-radius:10px;font-size:11px;font-weight:850;letter-spacing:-.2px;color:#ffe7b0!important;background:rgba(232,180,62,.13)!important;border:1px solid rgba(232,180,62,.5)!important;white-space:nowrap;}',
    '.mlp-searchbtn:active{transform:scale(.96);}',
    '.mlp-search{position:absolute;inset:0;z-index:32;display:flex;flex-direction:column;gap:7px;background:linear-gradient(180deg,rgba(8,13,26,.98),rgba(6,10,20,.995));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);padding:12px 12px calc(12px + env(safe-area-inset-bottom,0px));overflow:hidden;}',
    '.mlp-search[hidden]{display:none!important;}',
    '.mlp-search-hd{display:flex;align-items:center;justify-content:space-between;gap:8px;flex:0 0 auto;}',
    '.mlp-search-hd b{font-size:14.5px;font-weight:900;color:#fff3d6;letter-spacing:-.3px;}',
    '.mlp-smkt{display:flex;gap:5px;flex:0 0 auto;}',
    '.mlp-smkt button{flex:1 1 0;height:32px;border-radius:10px;font-size:12px;font-weight:850;color:#9aa7bd!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.08)!important;white-space:nowrap;}',
    '.mlp-smkt button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-sbox{display:flex;align-items:center;gap:6px;flex:0 0 auto;height:38px;padding:0 10px;border-radius:11px;border:1px solid rgba(232,180,62,.38);background:rgba(8,12,24,.65);}',
    '.mlp-sbox span{font-size:13px;line-height:1;flex:0 0 auto;}',
    '.mlp-sbox input{flex:1 1 auto;min-width:0;height:34px;border:0;background:transparent;color:#fff3d6;font-size:13px;font-weight:750;font-family:inherit;outline:none;}',
    '.mlp-sbox input::placeholder{color:#6b7890;font-weight:650;}',
    '.mlp-sbox:focus-within{border-color:rgba(232,180,62,.8);}',
    '.mlp-smeta{flex:0 0 auto;font-size:10px;font-weight:700;color:#8e9bb0;padding:0 2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-slist{flex:1 1 auto;min-height:0;overflow-y:auto;-webkit-overflow-scrolling:touch;border-top:1px solid rgba(255,255,255,.07);}',
    '.mlp-slist::-webkit-scrollbar{width:0;height:0;}',
    '.mlp-srow{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;padding:9px 4px;border-bottom:1px solid rgba(255,255,255,.06);text-align:left;}',
    '.mlp-srow:active{background:rgba(255,255,255,.05);}',
    '.mlp-sr-nm{min-width:0;display:flex;flex-direction:column;gap:1px;overflow:hidden;}',
    '.mlp-sr-nm b{font-size:12.5px;font-weight:800;color:#e7edf8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-sr-nm i{font-style:normal;font-size:9.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-sr-pv{flex:0 0 auto;display:flex;flex-direction:column;align-items:flex-end;gap:1px;white-space:nowrap;}',
    '.mlp-sr-pv b{font-size:11.5px;font-weight:850;color:#fff3d6;font-variant-numeric:tabular-nums;}',
    '.mlp-sr-pv em{font-style:normal;font-size:10px;font-weight:800;font-variant-numeric:tabular-nums;}',
    '.mlp-sr-pv .mlp-sr-b{font-style:normal;font-size:8.5px;font-weight:800;color:#9cc4ff;background:rgba(106,169,255,.14);border:1px solid rgba(106,169,255,.32);border-radius:6px;padding:0 4px;line-height:1.35;}',
    '.mlp-sempty{padding:26px 12px;text-align:center;font-size:11.5px;font-weight:700;color:#8e9bb0;line-height:1.65;}',
    /* v1.5.0 · 🏆 주간 모의투자 랭킹 (4탭 균등 · 390px 가로 넘침 0) */
    '.mlp-tabs button{min-width:0;padding:0 4px;font-size:12px;letter-spacing:-.45px;}',
    '.mlp-rk-hero{display:flex;flex-direction:column;gap:7px;padding:9px 10px;border-radius:14px;background:linear-gradient(160deg,rgba(232,180,62,.14),rgba(255,255,255,.03));border:1px solid rgba(232,180,62,.32);min-width:0;}',
    '.mlp-rk-hero-top{display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;}',
    '.mlp-rk-week{min-width:0;display:flex;flex-direction:column;gap:1px;overflow:hidden;}',
    '.mlp-rk-week b{font-size:14px;font-weight:900;color:#fff3d6;letter-spacing:-.3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-rk-week span{font-size:10px;font-weight:700;color:#93a0b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-rk-badge{flex:0 0 auto;padding:3px 8px;border-radius:999px;font-size:10px;font-weight:850;color:#1a1206;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e);white-space:nowrap;}',
    '.mlp-rk-me{display:grid;grid-template-columns:1fr 1fr 1.25fr;gap:5px;min-width:0;}',
    '.mlp-rk-me div{min-width:0;padding:6px 7px;border-radius:10px;background:rgba(8,12,24,.45);border:1px solid rgba(255,255,255,.07);}',
    '.mlp-rk-me em{display:block;font-style:normal;font-size:9px;font-weight:700;color:#8e9bb0;white-space:nowrap;}',
    '.mlp-rk-me b{display:block;margin-top:2px;font-size:12.5px;font-weight:900;color:#fff3d6;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-rk-regbtn{width:100%;height:38px;border-radius:11px;font-size:12.5px;font-weight:900;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.72)!important;box-shadow:0 6px 16px rgba(232,180,62,.2);}',
    '.mlp-rk-regbtn:disabled{opacity:.55;}',
    '.mlp-rk-note{display:flex;align-items:center;justify-content:space-between;gap:6px;min-width:0;}',
    '.mlp-rk-note span{font-size:9.5px;font-weight:650;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;}',
    '.mlp-rk-nicklink{flex:0 0 auto;padding:2px 0;font-size:10.5px;font-weight:850;color:#ffe7b0!important;background:transparent!important;border:0!important;text-decoration:underline;text-underline-offset:2px;white-space:nowrap;}',
    /* v1.6.0 · TOP 1~3 포디움 확대(존재감 있게) · 4~10위만 */
    '.mlp-rk-podium{display:grid;grid-template-columns:1fr 1.12fr 1fr;gap:6px;align-items:end;min-width:0;}',
    '.mlp-rk-podium[data-n="0"]{display:none;}',
    '.mlp-rk-podium[data-n="1"]{grid-template-columns:1fr 1.05fr 1fr;}',
    '.mlp-rk-podium[data-n="1"] .mlp-rk-pod{grid-column:2;}',
    '.mlp-rk-podium[data-n="2"]{grid-template-columns:1fr 1fr;}',
    '.mlp-rk-podium[data-n="3"] .mlp-rk-pod.p1{order:2;}',
    '.mlp-rk-podium[data-n="3"] .mlp-rk-pod.p2{order:1;}',
    '.mlp-rk-podium[data-n="3"] .mlp-rk-pod.p3{order:3;}',
    '.mlp-rk-pod{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:4px;min-height:132px;padding:14px 6px 12px;border-radius:16px;text-align:center;min-width:0;border:1px solid rgba(255,255,255,.1);background:linear-gradient(180deg,rgba(255,255,255,.07),rgba(255,255,255,.02));}',
    '.mlp-rk-pod.p1{min-height:162px;border-color:rgba(245,196,81,.72);background:linear-gradient(180deg,rgba(245,196,81,.26),rgba(245,196,81,.05));box-shadow:0 10px 26px rgba(232,180,62,.22);padding-top:18px;padding-bottom:16px;}',
    '.mlp-rk-pod.p2{min-height:146px;border-color:rgba(203,213,225,.55);background:linear-gradient(180deg,rgba(203,213,225,.18),rgba(203,213,225,.03));}',
    '.mlp-rk-pod.p3{min-height:146px;border-color:rgba(205,127,50,.55);background:linear-gradient(180deg,rgba(205,127,50,.18),rgba(205,127,50,.03));}',
    '.mlp-rk-pod.me{outline:2px solid rgba(255,231,176,.9);outline-offset:-2px;}',
    '.mlp-rk-pod.empty{border-style:dashed;border-color:rgba(255,255,255,.2);background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.015));}',
    '.mlp-rk-pod.empty .md{opacity:.5;filter:grayscale(.35);}',
    '.mlp-rk-pod.empty .nm{color:#93a0b8;}',
    '.mlp-rk-pod.empty.p1{border-color:rgba(245,196,81,.42);}',
    '.mlp-rk-pod.empty.p2{border-color:rgba(203,213,225,.36);}',
    '.mlp-rk-pod.empty.p3{border-color:rgba(205,127,50,.36);}',
    '.mlp-rk-pod .md{font-size:30px;line-height:1;}',
    '.mlp-rk-pod.p1 .md{font-size:44px;}',
    '.mlp-rk-pod .nm{max-width:100%;font-size:12.5px;font-weight:850;color:#eef2f9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-rk-pod.p1 .nm{font-size:14.5px;}',
    '.mlp-rk-pod .rt{font-size:19px;font-weight:900;font-variant-numeric:tabular-nums;white-space:nowrap;letter-spacing:-.4px;}',
    '.mlp-rk-pod.p1 .rt{font-size:26px;}',
    '.mlp-rk-pod .sb{max-width:100%;font-size:10px;font-weight:700;color:#93a0b8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    '.mlp-rk-pod.p1 .sb{font-size:11px;}',
    '.mlp-rk-list{display:flex;flex-direction:column;gap:4px;min-width:0;}',
    '.mlp-rk-row{display:flex;align-items:center;gap:8px;padding:7px 8px;border-radius:11px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.06);min-width:0;}',
    '.mlp-rk-row.me{border-color:rgba(232,180,62,.6);background:rgba(232,180,62,.1);}',
    '.mlp-rk-row .no{flex:0 0 22px;text-align:center;font-size:11.5px;font-weight:900;color:#93a0b8;font-variant-numeric:tabular-nums;}',
    '.mlp-rk-row.top3 .no{color:#ffe7b0;}',
    '.mlp-rk-row .mid{flex:1 1 auto;min-width:0;display:flex;flex-direction:column;gap:1px;}',
    '.mlp-rk-row .mid b{font-size:12px;font-weight:850;color:#eef2f9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-rk-row .mid i{font-style:normal;font-size:9.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    '.mlp-rk-row .rt{flex:0 0 auto;font-size:13px;font-weight:900;font-variant-numeric:tabular-nums;white-space:nowrap;}',
    '.mlp-rk-split{display:flex;align-items:center;gap:6px;padding:2px 2px 0;}',
    '.mlp-rk-split b{font-size:11.5px;font-weight:850;color:#fff3d6;}',
    '.mlp-rk-split span{font-size:9.5px;font-weight:700;color:#8e9bb0;}',
    '.mlp-rk-msg{padding:10px 8px;border-radius:11px;border:1px dashed rgba(255,255,255,.14);text-align:center;font-size:11px;font-weight:700;color:#8e9bb0;line-height:1.55;white-space:pre-line;}',
    '.mlp-rk-msg[hidden]{display:none!important;}',
    '.mlp-rk-foot{padding:2px 4px 4px;text-align:center;font-size:9.5px;font-weight:650;color:rgba(160,174,198,.62);line-height:1.5;}',
    '.mlp-rk-hd[hidden]{display:none!important;}',
    /* ══ v4.12.52 · [교차 | 격리] 2모드 + ? 도움말 ══ */
    '.mlp-modrow{display:flex;align-items:center;gap:6px;min-width:0;margin:0 0 1px;}',
    '.mlp-modseg{flex:0 0 auto;display:inline-flex;gap:2px;padding:2px;border-radius:10px;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.1);}',
    '.mlp-modseg button{height:25px;padding:0 12px;border-radius:8px;font-size:11px;font-weight:850;color:#93a0b8!important;background:transparent!important;border:1px solid transparent!important;white-space:nowrap;line-height:1;}',
    '.mlp-modseg button.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlp-qbtn{flex:0 0 auto;width:24px;height:24px;padding:0;border-radius:50%;display:grid;place-items:center;font-size:12px;font-weight:900;color:#ffe7b0!important;background:rgba(232,180,62,.14)!important;border:1px solid rgba(232,180,62,.55)!important;line-height:1;}',
    '.mlp-qbtn:active{transform:scale(.92);}',
    '.mlp-modnote{flex:1 1 auto;min-width:0;font-size:9.5px;font-weight:750;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:right;}',
    '.mlp-hchip em.hb-mode{font-size:8px;padding:1px 4px;}',
    '.mlp-hchip em.hb-cross{background:rgba(232,180,62,.22);color:#ffe7b0;}',
    '.mlp-hchip em.hb-iso{background:rgba(147,160,184,.18);color:#c7d0e2;}',
    '.mlp-bd.cross{background:rgba(232,180,62,.22);color:#ffe7b0;border:1px solid rgba(232,180,62,.55);}',
    '.mlp-bd.iso{background:rgba(147,160,184,.16);color:#c7d0e2;border:1px solid rgba(147,160,184,.4);}',
    '.mlp-msum{display:grid;grid-template-columns:1fr 1fr;gap:5px;margin-top:6px;}',
    '.mlp-msum>div{padding:5px 8px;border-radius:9px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);min-width:0;}',
    '.mlp-msum em{display:block;font-style:normal;font-size:8.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlp-msum b{display:block;font-size:11.5px;font-weight:850;color:#fff3d6;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    '.mlp-msum i{display:block;font-style:normal;font-size:8.5px;font-weight:700;color:#8e9bb0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',
    '.mlp-help{position:absolute;inset:0;z-index:34;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.985),rgba(6,10,20,.995));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);}',
    '.mlp-help-hd{flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;padding:12px 12px 8px;}',
    '.mlp-help-hd b{font-size:15px;font-weight:900;color:#fff3d6;letter-spacing:-.2px;}',
    '.mlp-help-body{flex:1 1 auto;overflow-y:auto;padding:0 12px calc(16px + env(safe-area-inset-bottom,0px));display:flex;flex-direction:column;gap:8px;}',
    '.mlp-help-lead{margin:0;font-size:12px;font-weight:700;color:#c7d0e2;line-height:1.5;word-break:keep-all;}',
    '.mlp-help-lead b{color:#ffe7b0;}',
    '.mlp-help-cards{display:grid;grid-template-columns:1fr 1fr;gap:7px;}',
    '.mlp-hcard{padding:9px 10px;border-radius:13px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.09);min-width:0;}',
    '.mlp-hcard.cross{border-color:rgba(232,180,62,.5);background:rgba(232,180,62,.08);}',
    '.mlp-hcard.iso{border-color:rgba(106,169,255,.4);background:rgba(106,169,255,.07);}',
    '.mlp-hcard-t{display:flex;flex-direction:column;gap:2px;margin-bottom:5px;}',
    '.mlp-hcard-t b{font-size:14px;font-weight:900;color:#ffe7b0;}',
    '.mlp-hcard.iso .mlp-hcard-t b{color:#9cc4ff;}',
    '.mlp-hcard-t em{font-style:normal;font-size:9.5px;font-weight:800;color:#93a0b8;}',
    '.mlp-hcard p{margin:0 0 4px;font-size:10px;font-weight:700;color:#c7d0e2;line-height:1.45;word-break:keep-all;}',
    '.mlp-hcard p b{color:#fff3d6;}',
    '.mlp-hcard p.warn{color:#ffb3bc;}',
    '.mlp-hcard p.warn b{color:#ff9aa6;}',
    '.mlp-hcmp{width:100%;border-collapse:collapse;font-size:10px;table-layout:fixed;}',
    '.mlp-hcmp th,.mlp-hcmp td{padding:6px 5px;border-bottom:1px solid rgba(255,255,255,.07);text-align:left;vertical-align:top;line-height:1.35;word-break:keep-all;}',
    '.mlp-hcmp thead th{font-size:10.5px;font-weight:900;color:#93a0b8;border-bottom:1px solid rgba(255,255,255,.16);}',
    '.mlp-hcmp thead th.c{color:#ffe7b0;}','.mlp-hcmp thead th.i{color:#9cc4ff;}',
    '.mlp-hcmp tbody th{width:24%;font-weight:850;color:#8e9bb0;font-size:9.5px;}',
    '.mlp-hcmp td{font-weight:750;color:#dbe4f3;}',
    '.mlp-hex{padding:8px 10px;border-radius:12px;background:rgba(232,180,62,.07);border:1px dashed rgba(232,180,62,.4);font-size:10px;font-weight:700;color:#dbe4f3;line-height:1.5;word-break:keep-all;}',
    '.mlp-hex>b{display:block;color:#ffe7b0;font-size:10.5px;margin-bottom:3px;}',
    '.mlp-hex .r{display:flex;gap:6px;margin-top:2px;}',
    '.mlp-hex .r em{flex:0 0 30px;font-style:normal;font-weight:900;}',
    '.mlp-hex .r em.c{color:#ffe7b0;}','.mlp-hex .r em.i{color:#9cc4ff;}',
    '.mlp-hfoot{margin:0;font-size:9px;font-weight:650;color:rgba(160,174,198,.7);line-height:1.5;word-break:keep-all;}',
    '.mlp-hok{flex:0 0 auto;height:42px;border-radius:12px;font-size:13px;font-weight:900;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.72)!important;margin-top:4px;}'
  ].join('\n');

  var ui = { open: false, tab: 'stock', stockMarket: 'KR', stockSymId: 'samsung', coinSymId: 'btc', lastStock: { KR: 'samsung', US: 'nvda' }, weights: { stock: 25, coin: 25 }, coinLev: 1, marginMode: 'cross', helpOpen: false, orderType: { stock: 'market', coin: 'market' }, indOpen: { stock: false, coin: false }, shareOpen: false, shareKind: 'report', searchOpen: false, fs: false };
  var els = {};
  /* v1.3.0 · 🔍 종목 검색 상태 */
  var SEARCH = { mkt: 'KR', q: { KR: '', US: '', COIN: '' }, seq: 0, kr: null, krP: null, coins: null, coinsAt: 0, coinsP: null, usCache: {}, timer: 0 };
  var toastT = 0, refreshT = 0, refreshAt = 0, acctAt = 0, lastTopSig = '';

  function injectCss() {
    if (document.getElementById('mlpStyle')) return;
    var st = document.createElement('style');
    st.id = 'mlpStyle';
    st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  function buildDom() {
    if (els.modal) return;
    injectCss();
    var bd = document.createElement('div'); bd.className = 'mlp-backdrop'; bd.id = 'mlpBackdrop'; bd.hidden = true;
    var wrap = document.createElement('div'); wrap.className = 'mlp-wrap'; wrap.id = 'mlpWrap'; wrap.hidden = true;
    var modal = document.createElement('section'); modal.className = 'mlp'; modal.id = 'mlpModal';
    modal.setAttribute('role', 'dialog'); modal.setAttribute('aria-modal', 'true'); modal.setAttribute('aria-label', '통합 모의투자');
    modal.tabIndex = -1;
    modal.innerHTML = [
      '<div class="mlp-grab"><span></span></div>',
      '<header class="mlp-hd">',
      '  <div class="mlp-hd-ic">🎮</div>',
      '  <div class="mlp-hd-t"><h2>통합 모의투자</h2><p>1억 가상머니로 주식·코인 연습 · 로그인 없음</p></div>',
      '  <button class="mlp-icbtn mlp-hbtn" id="mlpFs" type="button" aria-label="전체화면" title="전체화면" aria-pressed="false">⛶</button>',
      '  <button class="mlp-icbtn mlp-hbtn" id="mlpCap" type="button" aria-label="차트 캡처 · 공유" title="캡처 · 공유">📷</button>',
      '  <button class="mlp-icbtn" id="mlpClose" type="button" aria-label="닫기">✕</button>',
      '</header>',
      '<div class="mlp-top">',
      '  <div class="mlp-top-l"><em>총자산</em><b id="mlpTopTotal">-</b></div>',
      '  <div class="mlp-top-r"><em>수익률</em><b id="mlpTopRet">-</b></div>',
      '  <button class="mlp-top-refill" id="mlpTopRefill" type="button">🔄 리필</button>',
      '</div>',
      '<nav class="mlp-tabs" role="tablist">',
      '  <button type="button" data-mlp-tab="stock" class="on" role="tab">📈 주식</button>',
      '  <button type="button" data-mlp-tab="coin" role="tab">🪙 코인</button>',
      '  <button type="button" data-mlp-tab="acct" role="tab">📊 내 계좌</button>',
      '  <button type="button" data-mlp-tab="rank" role="tab">🏆 랭킹</button>',
      '</nav>',
      '<!-- v1.1.0 · 📌 고정 내 보유 종목 미니 칩 바 (탭 아래 · 실시간 수익률 · 1터치 차트 이동) · v1.2.0 가로 버전(종합 1줄 요약 + 아래 가로 스크롤 칩) -->',
      '<div class="mlp-hbar" id="mlpHoldBar" aria-label="내 보유 종목"></div>',
      '<div class="mlp-body" id="mlpBody">',
      '  <section class="mlp-pane" id="mlpPaneStock">',
      '    <div class="mlp-quote" id="mlpStockQuote"></div>',
      '    <div class="mlp-statrow"><span class="mlp-stchip" id="mlpStockChip" hidden></span><span class="mlp-live off" id="mlpStockLive"><i></i><b>불러오는 중…</b></span></div>',
      '    <div class="mlp-chart">',
      '      <div class="mlp-tfrow"><div class="mlp-tfs" data-mlp-tfs="stock"></div><button type="button" class="mlp-idxbtn" data-mlp-idxtoggle="stock" aria-expanded="false" aria-label="지표·도구 펼치기">📐 지표·도구<i></i></button></div>',
      '      <div class="mlp-indrow" data-mlp-indrow="stock"><div class="mlp-inds" data-mlp-inds="stock"></div><div class="mlp-tools" data-mlp-tools="stock"></div></div>',
      '      <div class="mlp-cvwrap"><canvas id="mlpStockCv" aria-label="주식 실시간 차트"></canvas><button type="button" class="mlp-panreset" id="mlpStockPanReset" hidden>최신 봉 ▸</button><button type="button" class="mlp-crossbtn" id="mlpStockCrossBtn" hidden>이 가격으로 지정가</button></div>',
      '      <div class="mlp-ohlc" id="mlpStockOhlc"></div>',
      '      <div class="mlp-drawhint" id="mlpStockDrawHint" hidden></div>',
      '    </div>',
      '    <div class="mlp-order">',
      '      <div class="mlp-orow">',
      '        <div class="mlp-otype" data-mlp-otype="stock" role="group" aria-label="주식 주문 유형">',
      '          <button type="button" data-mlp-ot="market" class="on">시장가</button><button type="button" data-mlp-ot="limit">지정가</button>',
      '        </div>',
      '        <div class="mlp-wchips" data-mlp-weights="stock" role="group" aria-label="주문 비중"></div>',
      '      </div>',
      '      <div class="mlp-limitrow" id="mlpStockLimitRow" data-mlp-qkind="stock" hidden>',
      '        <button type="button" class="mlp-limitlb" data-mlp-qp="0" title="현재가로 채우기" aria-label="현재가로 채우기">지정가</button>',
      '        <button type="button" class="mlp-step" data-mlp-qp="-1" aria-label="1% 낮게">−</button>',
      '        <input class="mlp-limit" id="mlpStockLimit" type="text" inputmode="decimal" autocomplete="off" placeholder="가격 입력" aria-label="주식 지정가">',
      '        <button type="button" class="mlp-step" data-mlp-qp="1" aria-label="1% 높게">+</button>',
      '      </div>',
      '      <div class="mlp-sum" id="mlpStockSum"></div>',
      '      <div class="mlp-holnote" id="mlpStockHoliday" hidden></div>',
      '      <div class="mlp-big2"><button type="button" class="mlp-bbuy" id="mlpStockBuy">🔴 사기<em>(매수)</em></button><button type="button" class="mlp-bsell" id="mlpStockSell">🔵 팔기<em>(매도)</em></button></div>',
      '      <div class="mlp-hold" id="mlpStockHold"></div>',
      '      <div class="mlp-pendmini" id="mlpStockPend" hidden></div>',
      '    </div>',
      '  </section>',
      '  <section class="mlp-pane" id="mlpPaneCoin" hidden>',
      '    <div class="mlp-levrow"><span class="mlp-wlb">레버리지</span><div class="mlp-levchips" data-mlp-levs="coin"></div></div>',
      '    <!-- v4.12.52 · [교차 | 격리] 증거금 모드 + ? 초보자 도움말 -->',
      '    <div class="mlp-modrow">',
      '      <div class="mlp-modseg" role="group" aria-label="증거금 모드">',
      '        <button type="button" data-mlp-mode="cross" class="on" aria-pressed="true">교차</button>',
      '        <button type="button" data-mlp-mode="isolated" aria-pressed="false">격리</button>',
      '      </div>',
      '      <button type="button" class="mlp-qbtn" id="mlpModeHelpBtn" aria-label="교차·격리 도움말" title="교차·격리 도움말">?</button>',
      '      <span class="mlp-modnote" id="mlpModeNote">통장 전체가 같이 버팀 · 기본</span>',
      '    </div>',
      '    <div class="mlp-levchg" id="mlpCoinLevChg" hidden></div>',
      '    <div class="mlp-risk" id="mlpCoinRisk" hidden>⚠️ 5배 이상은 가격이 조금만 반대로 움직여도 100% 손실·강제 청산될 수 있어요!</div>',
      '    <div class="mlp-quote" id="mlpCoinQuote"></div>',
      '    <div class="mlp-statrow"><span class="mlp-stchip" id="mlpCoinChip" hidden></span><span class="mlp-live off" id="mlpCoinLive"><i></i><b>연결 중…</b></span></div>',
      '    <div class="mlp-chart">',
      '      <div class="mlp-tfrow"><div class="mlp-tfs" data-mlp-tfs="coin"></div><button type="button" class="mlp-idxbtn" data-mlp-idxtoggle="coin" aria-expanded="false" aria-label="지표·도구 펼치기">📐 지표·도구<i></i></button></div>',
      '      <div class="mlp-indrow" data-mlp-indrow="coin"><div class="mlp-inds" data-mlp-inds="coin"></div><div class="mlp-tools" data-mlp-tools="coin"></div></div>',
      '      <div class="mlp-cvwrap"><canvas id="mlpCoinCv" aria-label="코인 실시간 차트"></canvas><button type="button" class="mlp-panreset" id="mlpCoinPanReset" hidden>최신 봉 ▸</button><button type="button" class="mlp-crossbtn" id="mlpCoinCrossBtn" hidden>이 가격으로 지정가</button></div>',
      '      <div class="mlp-ohlc" id="mlpCoinOhlc"></div>',
      '      <div class="mlp-drawhint" id="mlpCoinDrawHint" hidden></div>',
      '    </div>',
      '    <div class="mlp-order">',
      '      <div class="mlp-orow">',
      '        <div class="mlp-otype" data-mlp-otype="coin" role="group" aria-label="코인 주문 유형">',
      '          <button type="button" data-mlp-ot="market" class="on">시장가</button><button type="button" data-mlp-ot="limit">지정가</button>',
      '        </div>',
      '        <div class="mlp-wchips" data-mlp-weights="coin" role="group" aria-label="증거금 비중"></div>',
      '      </div>',
      '      <div class="mlp-limitrow" id="mlpCoinLimitRow" data-mlp-qkind="coin" hidden>',
      '        <button type="button" class="mlp-limitlb" data-mlp-qp="0" title="현재가로 채우기" aria-label="현재가로 채우기">지정가</button>',
      '        <button type="button" class="mlp-step" data-mlp-qp="-1" aria-label="1% 낮게">−</button>',
      '        <input class="mlp-limit" id="mlpCoinLimit" type="text" inputmode="decimal" autocomplete="off" placeholder="가격 입력" aria-label="코인 지정가">',
      '        <button type="button" class="mlp-step" data-mlp-qp="1" aria-label="1% 높게">+</button>',
      '      </div>',
      '      <div class="mlp-liq" id="mlpCoinLiq"></div>',
      '      <div class="mlp-sum" id="mlpCoinSum"></div>',
      '      <div class="mlp-big2"><button type="button" class="mlp-bbuy" id="mlpCoinLong">🔴 상승에 베팅<em>(롱)</em></button><button type="button" class="mlp-bsell" id="mlpCoinShort">🔵 하락에 베팅<em>(숏)</em></button></div>',
      '      <div class="mlp-hold" id="mlpCoinHold"></div>',
      '      <div class="mlp-pendmini" id="mlpCoinPend" hidden></div>',
      '    </div>',
      '  </section>',
      '  <section class="mlp-pane" id="mlpPaneAcct" hidden>',
      '    <div class="mlp-asset">',
      '      <div class="mlp-asset-hd">',
      '        <div class="mlp-asset-tot"><em>추정예탁자산</em><b id="mlpAcctTotal">-</b></div>',
      '        <div class="mlp-asset-ret"><em>총 수익률 <span>1억 대비</span></em><b id="mlpAcctRet">-</b></div>',
      '      </div>',
      '      <div class="mlp-kg">',
      '        <div><em>총 평가손익</em><b id="mlpAcctPnl">-</b></div>',
      '        <div><em>총 수익률</em><b id="mlpAcctRet2">-</b></div>',
      '        <div title="지금 새 주문에 쓸 수 있는 돈 = 예수금과 교차 여유 증거금 중 작은 값"><em>주문가능</em><b id="mlpAcctCash">-</b></div>',
      '        <div><em>총 매입</em><b id="mlpAcctCost">-</b></div>',
      '        <div><em>총 평가</em><b id="mlpAcctEval">-</b></div>',
      '        <div><em>실현손익</em><b id="mlpAcctReal">-</b></div>',
      '      </div>',
      '      <div class="mlp-msum" id="mlpMarginSum">',
      '        <div><em>교차 여유 증거금</em><b id="mlpCrossFree">-</b><i id="mlpCrossPool">풀 -</i></div>',
      '        <div><em>격리 묶인 증거금</em><b id="mlpIsoLocked">-</b><i id="mlpIsoCount">격리 포지션 0건</i></div>',
      '      </div>',
      '      <div class="mlp-alloc">',
      '        <div class="mlp-allocbar"><i class="stk" id="mlpAllocStk"></i><i class="coin" id="mlpAllocCoin"></i><i class="cash" id="mlpAllocCash"></i></div>',
      '        <div class="mlp-alloclb"><span>주식 <b id="mlpAllocStkT">0%</b></span><span>코인 <b id="mlpAllocCoinT">0%</b></span><span>현금 <b id="mlpAllocCashT">100%</b></span></div>',
      '      </div>',
      '    </div>',
      '    <div class="mlp-curve"><div class="mlp-sechd"><b>누적 수익 곡선</b><span>1억 원 대비</span></div><canvas id="mlpCurveCv"></canvas></div>',
      '    <button type="button" class="mlp-sharebtn" id="mlpShareBtn">📸 내 모의투자 성적표 공유 카드 만들기</button>',
      '    <div class="mlp-statgrid">',
      '      <div><em>총 거래 횟수</em><b id="mlpStatN">0회</b></div>',
      '      <div><em>승률</em><b id="mlpStatWin">-</b></div>',
      '      <div><em>최고 수익 거래</em><b id="mlpStatBest">-</b><i id="mlpStatBestSub"></i></div>',
      '      <div><em>최대 손실 거래</em><b id="mlpStatWorst">-</b><i id="mlpStatWorstSub"></i></div>',
      '    </div>',
      '    <div class="mlp-sechd"><b>보유 종목</b><span id="mlpHoldCount">0건</span></div>',
      '    <div class="mlp-poslist" id="mlpPosList"></div>',
      '    <div class="mlp-sechd"><b>미체결 주문</b><span id="mlpPendCount">0건</span></div>',
      '    <div class="mlp-pendlist" id="mlpPendList"></div>',
      '    <div class="mlp-sechd"><b>최근 거래 내역</b><span>최근 30건</span></div>',
      '    <div class="mlp-tradelist" id="mlpTradeList"></div>',
      '    <div class="mlp-refillbox">',
      '      <button type="button" class="mlp-refillbtn" id="mlpRefillBtn">🔄 오늘의 무료 리필 (1억 원 복구)</button>',
      '      <p>하루 1회 · 계좌가 1억 원으로 초기화되고 보유 포지션·거래 기록이 정리돼요.</p>',
      '    </div>',
      '  </section>',
      '  <section class="mlp-pane" id="mlpPaneRank" hidden>',
      '    <div class="mlp-rk-hero">',
      '      <div class="mlp-rk-hero-top"><div class="mlp-rk-week"><b id="mlpRkWeek">-</b><span id="mlpRkCount">참가자 -명</span></div><span class="mlp-rk-badge">🏆 주간 랭킹</span></div>',
      '      <div class="mlp-rk-me">',
      '        <div><em>내 수익률</em><b id="mlpRkMyRet">-</b></div>',
      '        <div><em>내 순위</em><b id="mlpRkMyRank">-</b></div>',
      '        <div><em>내 닉네임</em><b id="mlpRkMyNick">-</b></div>',
      '      </div>',
      '      <button type="button" class="mlp-rk-regbtn" id="mlpRkRegBtn">🔄 지금 반영</button>',
      '      <div class="mlp-rk-note"><span id="mlpRkStatus">거래 후 자동 반영 (약 1분 주기)</span><button type="button" class="mlp-rk-nicklink" id="mlpRkNickBtn">✏️ 닉네임 변경</button></div>',
      '    </div>',
      '    <div class="mlp-sechd mlp-rk-hd" id="mlpRkPodHd"><b>TOP 3</b><span>이번 주 수익률</span></div>',
      '    <div class="mlp-rk-podium" id="mlpRkPodium" data-n="0"></div>',
      '    <div class="mlp-sechd mlp-rk-hd" id="mlpRkListHd"><b>TOP 10</b><span>수익률순</span></div>',
      '    <div class="mlp-rk-list" id="mlpRkList"></div>',
      '    <div class="mlp-rk-msg" id="mlpRkMsg" hidden></div>',
      '    <div class="mlp-rk-foot">※ 재미·모의투자 랭킹 (매주 월요일 00:00 KST 초기화 · 현금화 불가)</div>',
      '  </section>',
      '  <div class="mlp-safety" id="mlpSafety">재미용 가상 머니 · 현금화 불가 · 투자 권유 아님</div>',
      '</div>',
      '<div class="mlp-share" id="mlpShare" hidden>',
      '  <div class="mlp-share-hd"><b id="mlpShareTitle">📸 내 모의투자 성적표</b><button type="button" class="mlp-icbtn" id="mlpShareClose" aria-label="공유 카드 닫기">✕</button></div>',
      '  <div class="mlp-share-prev"><canvas id="mlpSharePrev"></canvas></div>',
      '  <div class="mlp-share-meta" id="mlpShareMeta">1080×1420 PNG · marketlive.kr</div>',
      '  <div class="mlp-share-btns"><button type="button" class="mlp-share-save" id="mlpShareSave">⬇️ 이미지 저장 (PNG)</button></div>',
      '</div>',
      '<!-- v1.3.0 · 🔍 종목 검색 오버레이(국장·미장·코인) -->',
      '<div class="mlp-search" id="mlpSearch" hidden>',
      '  <div class="mlp-search-hd"><b>🔍 종목 검색</b><button type="button" class="mlp-icbtn" id="mlpSearchClose" aria-label="검색 닫기">✕</button></div>',
      '  <div class="mlp-smkt" role="tablist" aria-label="검색 시장">',
      '    <button type="button" role="tab" data-mlp-smkt="KR" class="on" aria-selected="true">국장</button>',
      '    <button type="button" role="tab" data-mlp-smkt="US" aria-selected="false">미장</button>',
      '    <button type="button" role="tab" data-mlp-smkt="COIN" aria-selected="false">코인</button>',
      '  </div>',
      '  <div class="mlp-sbox"><span aria-hidden="true">🔍</span><input id="mlpSearchInp" type="search" autocomplete="off" autocapitalize="characters" enterkeyhint="search" placeholder="종목명 · 코드 · 초성으로 검색" aria-label="종목 검색"></div>',
      '  <div class="mlp-smeta" id="mlpSearchMeta"></div>',
      '  <div class="mlp-slist" id="mlpSearchList"></div>',
      '</div>',
      '<!-- v4.12.52 · ? 교차 vs 격리 초보자 한눈에 비교 도움말 (LIFO 뒤로가기 1번으로 닫힘) -->',
      '<div class="mlp-help" id="mlpModeHelp" hidden>',
      '  <div class="mlp-help-hd"><b>⚖️ 교차 vs 격리 — 뭐가 달라요?</b><button type="button" class="mlp-icbtn" id="mlpModeHelpClose" aria-label="도움말 닫기">✕</button></div>',
      '  <div class="mlp-help-body">',
      '    <p class="mlp-help-lead">둘 다 레버리지로 베팅하는 건 같아요. <b>터질 때 내 어느 돈까지 걸리느냐</b>가 달라요!</p>',
      '    <div class="mlp-help-cards">',
      '      <div class="mlp-hcard cross"><div class="mlp-hcard-t"><b>교차</b><em>통장 한 개 같이 쓰기 · 기본</em></div>',
      '        <p>내 계좌 돈 <b>전체</b>가 같이 버텨 줘서 <b>청산이 느림</b>.<br>배율(10×→20×) 올려도 <b>추가 주문 안 넣는 한 청산가는 그대로!</b></p>',
      '        <p class="warn">진짜 터지면 계좌의 코인 포지션·현금 <b>전체 위험</b></p></div>',
      '      <div class="mlp-hcard iso"><div class="mlp-hcard-t"><b>격리</b><em>봉투 따로 떼어 두기</em></div>',
      '        <p><b>그 주문에 넣은 돈만</b> 걸림. 청산은 <b>더 빠르지만</b>, 터져도 <b>다른 현금·종목은 안전!</b></p>',
      '        <p>배율(10×→20×) 올리면 남는 증거금이 <b>현금으로 즉시 반환</b>되며 청산가 당겨짐</p></div>',
      '    </div>',
      '    <table class="mlp-hcmp">',
      '      <thead><tr><th></th><th class="c">교차</th><th class="i">격리</th></tr></thead>',
      '      <tbody>',
      '        <tr><th>담보 범위</th><td>내 현금 + 모든 교차 포지션</td><td>그 주문에 넣은 돈만</td></tr>',
      '        <tr><th>청산 속도</th><td>느림 (같이 버텨 줌)</td><td>빠름</td></tr>',
      '        <tr><th>10×→20× 올릴 때</th><td>청산가 그대로 · 추가 매수 여력↑</td><td>증거금 즉시 반환 · 청산가 당겨짐</td></tr>',
      '        <tr><th>터졌을 때</th><td>교차 포지션·현금 전체 위험</td><td>그 봉투만 손실 · 나머지 안전</td></tr>',
      '      </tbody>',
      '    </table>',
      '    <div class="mlp-hex"><b>예: 1억 원 BTC 10× 전액 매수 → 20×로 올리면?</b>',
      '      <div class="r"><em class="c">교차</em><span>청산가 그대로 · 5,000만 원 추가 매수 여력 생김</span></div>',
      '      <div class="r"><em class="i">격리</em><span>5,000만 원 현금 즉시 반환 · 청산가 0.90억 → 0.95억으로 당겨짐</span></div>',
      '    </div>',
      '    <p class="mlp-hfoot">교차 풀 = 주문가능 현금 + 교차 미실현 손익 · 여유 증거금 = 풀 − 필요 증거금(Σ 수량×평단÷배율) · 주식 보유분은 교차 담보에서 제외 · 재미용 가상 머니</p>',
      '    <button type="button" class="mlp-hok" id="mlpModeHelpOk">확인했어요</button>',
      '  </div>',
      '</div>',
      '<div class="mlp-toast" id="mlpToast"></div>'
    ].join('');
    wrap.appendChild(modal);
    (document.body || document.documentElement).appendChild(bd);
    (document.body || document.documentElement).appendChild(wrap);
    els.backdrop = bd; els.wrap = wrap; els.modal = modal;
    els.body = $('#mlpBody', modal); els.toast = $('#mlpToast', modal);
    els.share = $('#mlpShare', modal);
    els.search = $('#mlpSearch', modal);
    els.searchInp = $('#mlpSearchInp', modal);
    els.searchList = $('#mlpSearchList', modal);
    els.searchMeta = $('#mlpSearchMeta', modal);
    els.stockCv = $('#mlpStockCv', modal); els.coinCv = $('#mlpCoinCv', modal);
    els.stockCrossBtn = $('#mlpStockCrossBtn', modal); els.coinCrossBtn = $('#mlpCoinCrossBtn', modal);
    els.stockQuote = $('#mlpStockQuote', modal); els.coinQuote = $('#mlpCoinQuote', modal);
    els.stockSyms = null; els.coinSyms = null;   /* v1.5.1 · 기본 종목 가로 칩 바 제거(종목 검색으로 대체) */
    els.stockOhlc = $('#mlpStockOhlc', modal); els.coinOhlc = $('#mlpCoinOhlc', modal);
    els.stockHint = $('#mlpStockDrawHint', modal); els.coinHint = $('#mlpCoinDrawHint', modal);
    els.stockLive = $('#mlpStockLive', modal); els.coinLive = $('#mlpCoinLive', modal);
    els.stockSum = $('#mlpStockSum', modal); els.coinSum = $('#mlpCoinSum', modal); els.coinLevChg = $('#mlpCoinLevChg', modal);
    els.stockHold = $('#mlpStockHold', modal); els.coinHold = $('#mlpCoinHold', modal);
    els.coinLiq = $('#mlpCoinLiq', modal); els.coinRisk = $('#mlpCoinRisk', modal);
    els.modeHelp = $('#mlpModeHelp', modal); els.modeNote = $('#mlpModeNote', modal);
    els.all = modal;

    if (!VIEWS.stock) {
      VIEWS.stock = createChartView(els.stockCv, 'stock');
      VIEWS.coin = createChartView(els.coinCv, 'coin');
      VIEWS.stock.onInfo = chartInfoUpdate;
      VIEWS.coin.onInfo = chartInfoUpdate;
    }
    bindModalEvents();
  }

  /* ── 토스트 ── */
  function toast(msg) {
    if (!els.toast) return;
    els.toast.textContent = msg;
    els.toast.classList.add('on');
    clearTimeout(toastT);
    toastT = setTimeout(function () { els.toast.classList.remove('on'); }, 2300);
  }

  /* ── 시간/가중치/레버리지 · 지표 · 도구 버튼 렌더 ── */
  function renderTfButtons(view) {
    var host = $('[data-mlp-tfs="' + view.kind + '"]', els.modal);
    if (!host) return;
    host.innerHTML = TIMEFRAMES.map(function (t) {
      return '<button type="button" data-mlp-tf="' + t.k + '"' + (view.tf === t.k ? ' class="on"' : '') + '>' + t.label + '</button>';
    }).join('');
    /* v1.4.0 · 가로 스크롤 바(v4.12.86 12종) — 선택한 봉이 보이도록 자동 스크롤 */
    try {
      var on = host.querySelector('.on'); if (on) {
        var hr = host.getBoundingClientRect(), br = on.getBoundingClientRect();
        if (br.left < hr.left || br.right > hr.right) host.scrollLeft = Math.max(0, host.scrollLeft + (br.left - hr.left) - 8);
      }
    } catch (_) {}
  }
  function renderIndButtons(view) {
    var host = $('[data-mlp-inds="' + view.kind + '"]', els.modal);
    if (!host) return;
    var list = [['ma', 'MA'], ['bb', '볼린저'], ['vol', '거래량'], ['rsi', 'RSI'], ['macd', 'MACD']];
    host.innerHTML = list.map(function (p) {
      return '<button type="button" data-mlp-ind="' + p[0] + '"' + (view.flags[p[0]] ? ' class="on"' : '') + '>' + p[1] + '</button>';
    }).join('');
    renderToolButtons(view);
    /* v1.6.0 · [📐 지표·도구(N)] 토글 버튼 — 활성 지표 개수 배지 · 접힘/펌침 상태 반영 */
    updateIndToggle(view);
  }
  function updateIndToggle(view) {
    if (!view) return;
    var row = $('[data-mlp-indrow="' + view.kind + '"]', els.modal);
    var btn = $('[data-mlp-idxtoggle="' + view.kind + '"]', els.modal);
    var open = !!ui.indOpen[view.kind];
    if (row) row.classList.toggle('on', open);
    if (btn) {
      var n = 0; ['ma', 'bb', 'vol', 'rsi', 'macd'].forEach(function (k) { if (view.flags[k]) n++; });
      btn.classList.toggle('on', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      btn.setAttribute('aria-label', (open ? '지표·도구 접기' : '지표·도구 펼치기') + (n ? ' · 활성 지표 ' + n + '개' : ''));
      btn.innerHTML = '📐 지표·도구' + (n ? '<i>(' + n + ')</i>' : '');
    }
  }
  function toggleIndOpen(kind) {
    kind = kind === 'coin' ? 'coin' : 'stock';
    ui.indOpen[kind] = !ui.indOpen[kind];
    var v = VIEWS[kind] || (kind === 'coin' ? VIEWS.coin : VIEWS.stock);
    updateIndToggle(v || { kind: kind, flags: {} });
    if (v) v.scheduleRender();
  }
  function renderToolButtons(view) {
    var host = $('[data-mlp-tools="' + view.kind + '"]', els.modal);
    if (!host) return;
    host.innerHTML = [
      '<button type="button" data-mlp-tool="trend" aria-label="추세선"' + (view.tool === 'trend' ? ' class="on"' : '') + '>추세</button>',
      '<button type="button" data-mlp-tool="hline" aria-label="수평선"' + (view.tool === 'hline' ? ' class="on"' : '') + '>수평</button>',
      '<button type="button" data-mlp-undo="1" aria-label="실행취소" title="실행취소">↶</button>',
      '<button type="button" data-mlp-clear="1" aria-label="전체지우기" title="전체지우기">🗑</button>'
    ].join('');
  }
  function renderWeightButtons() {
    $$('[data-mlp-weights]', els.modal).forEach(function (host) {
      var kind = host.getAttribute('data-mlp-weights') === 'coin' ? 'coin' : 'stock';
      host.innerHTML = WEIGHTS.map(function (w) {
        return '<button type="button" data-mlp-weight="' + w + '"' + (ui.weights[kind] === w ? ' class="on"' : '') + '>' + (w === 100 ? '전액' : w + '%') + '</button>';
      }).join('');
    });
  }
  function renderLevButtons() {
    var host = $('[data-mlp-levs="coin"]', els.modal);
    if (!host) return;
    host.innerHTML = LEVERAGES.map(function (l) {
      var cls = (ui.coinLev === l ? 'on' : '') + (l >= 5 ? ' hi' : '');
      cls = cls.trim();
      return '<button type="button" data-mlp-lev="' + l + '"' + (cls ? ' class="' + cls + '"' : '') + '>' + l + '×</button>';
    }).join('');
    if (els.coinRisk) els.coinRisk.hidden = ui.coinLev < 5;
  }

  /* ── v1.1.0 · 시장가/지정가 토글 · 지정가 입력 헬퍼 ── */
  function curItemFor(kind) { return SYM[kind === 'coin' ? ui.coinSymId : ui.stockSymId]; }
  function limitEl(kind) { return document.getElementById(kind === 'coin' ? 'mlpCoinLimit' : 'mlpStockLimit'); }
  function limitRowEl(kind) { return document.getElementById(kind === 'coin' ? 'mlpCoinLimitRow' : 'mlpStockLimitRow'); }
  function limitInputStr(item, p) {
    if (!(p > 0)) return '';
    if (item.kind === 'coin') {
      /* v1.4.0 · 업비트 호가 단위로 반올림 */
      var t = tickSize(item, p), dp = t >= 1 ? 0 : (t >= 0.01 ? 2 : 4);
      var v = tickRound(item, p);
      return dp === 0 ? String(Math.round(v)) : String(Number(v.toFixed(dp)));
    }
    if (item.market === 'US') return (Math.round(p * 100) / 100).toFixed(2);
    return String(tickRound(item, p));
  }
  function renderOrderTypeUI(kind) {
    kind = kind === 'coin' ? 'coin' : 'stock';
    var type = ui.orderType[kind] === 'limit' ? 'limit' : 'market';
    $$('[data-mlp-otype="' + kind + '"] [data-mlp-ot]', els.modal).forEach(function (b) {
      b.classList.toggle('on', b.getAttribute('data-mlp-ot') === type);
    });
    var row = limitRowEl(kind); if (row) row.hidden = type !== 'limit';
  }
  function setOrderType(kind, type) {
    kind = kind === 'coin' ? 'coin' : 'stock';
    type = type === 'limit' ? 'limit' : 'market';
    ui.orderType[kind] = type;
    renderOrderTypeUI(kind);
    if (type === 'limit') {
      var inp = limitEl(kind);
      if (inp && !(num(inp.value) > 0)) {
        var item = curItemFor(kind), q = item ? quotes[item.id] : null;
        if (item && q && q.p > 0) inp.value = limitInputStr(item, q.p);
      }
    }
    updateOrderPanel();
  }
  function applyLimitQuick(kind, delta) {
    var item = curItemFor(kind), q = item ? quotes[item.id] : null;
    if (!item || !q || !(q.p > 0)) { toast('시세를 불러오는 중이에요. 잠시만요!'); return; }
    var p = q.p * (1 + (Number(delta) || 0) / 100);
    var inp = limitEl(kind); if (inp) inp.value = limitInputStr(item, p);
    updateOrderPanel();
  }
  function updateDrawCount(view) {
    var hint = view.kind === 'coin' ? els.coinHint : els.stockHint;
    if (!hint) return;
    var n = view.drawings.length;
    if (view.tool === 'trend') { hint.hidden = false; hint.textContent = '✏️ 추세선: 두 점을 탭하거나 드래그' + (n ? ' · 작도 ' + n + '개' : ''); }
    else if (view.tool === 'hline') { hint.hidden = false; hint.textContent = '➖ 수평선: 가격 위치를 탭' + (n ? ' · 작도 ' + n + '개' : ''); }
    else if (n) { hint.hidden = false; hint.textContent = '✏️ 작도 ' + n + '개 · 선 탭=선택 · 빈 곳 탭=해제'; }
    else hint.hidden = true;
  }

  /* ── 종목 칩/시세 헤더 ── */
  function renderStockChips() {
    if (!els.stockSyms) return;   /* v1.5.1 · 칩 바 제거 — 🔍 종목 검색 버튼이 대신한다 */
    var list = (ui.stockMarket === 'KR' ? STOCK_KR : STOCK_US).slice();
    /* v1.3.0 · 검색으로 고른 비고정 종목은 현재 칩 바 끝에 하나 더 보여 준다 */
    var cur = SYM[ui.stockSymId];
    if (cur && cur.market === ui.stockMarket && list.indexOf(cur) < 0) list.push(cur);
    els.stockSyms.innerHTML = list.map(function (it) {
      var q = quotes[it.id] || { p: 0, pc: 0 };
      return '<button type="button" class="mlp-chip' + (ui.stockSymId === it.id ? ' on' : '') + '" data-mlp-sym="' + it.id + '">' +
        '<b>' + esc(it.name) + '</b>' +
        '<span data-mlp-chip-price="' + it.id + '">' + priceStr(it, q.p) + '</span>' +
        '<i data-mlp-chip-pct="' + it.id + '" class="' + toneCls(q.pc) + '">' + fmtPct(q.pc) + '</i></button>';
    }).join('');
  }
  function renderCoinChips() {
    if (!els.coinSyms) return;   /* v1.5.1 · 칩 바 제거 — 🔍 종목 검색 버튼이 대신한다 */
    var list = COINS.slice();
    var cur = SYM[ui.coinSymId];
    if (cur && cur.kind === 'coin' && list.indexOf(cur) < 0) list.push(cur);
    els.coinSyms.innerHTML = list.map(function (it) {
      var q = quotes[it.id] || { p: 0, pc: 0 };
      return '<button type="button" class="mlp-chip' + (ui.coinSymId === it.id ? ' on' : '') + '" data-mlp-sym="' + it.id + '">' +
        '<b>' + esc(it.name) + '</b>' +
        '<span data-mlp-chip-price="' + it.id + '">' + priceStr(it, q.p) + '</span>' +
        '<i data-mlp-chip-pct="' + it.id + '" class="' + toneCls(q.pc) + '">' + fmtPct(q.pc) + '</i></button>';
    }).join('');
  }
  /* v4.12.54 · 국장 시세 기준 라벨 — 지금 받은 값이 KRX 정규장 / NXT 프리·애프터 / 전일 종가 중 무엇인지 화면에 명시 */
  function krSessInfo(q) {
    var mst = String((q && q.mst) || '').toUpperCase();
    var open = !!(q && q.sessionOpen);
    if (open && /PRE/.test(mst)) return { key: 'pre', badge: 'NXT 프리', sub: 'NXT 프리마켓 실시간 · KRX 정규장 09:00 전' };
    if (open && /AFTER/.test(mst)) return { key: 'after', badge: 'NXT 애프터', sub: 'NXT 애프터마켓 실시간 · KRX 정규장 마감(15:30)' };
    if (open) return { key: 'krx', badge: 'KRX 정규장', sub: '한국거래소 정규장 실시간 (09:00~15:30)' };
    if (/PRE/.test(mst)) return { key: 'preopen', badge: '전일 종가', sub: '개장 전 · 직전 KRX 정규장 종가 기준' };
    if (/CLOSE/.test(mst)) return { key: 'close', badge: 'NXT 최종', sub: '정규장 마감 뒤 NXT 최종 체결가 기준' };
    return { key: 'none', badge: 'KRX', sub: '한국거래소 시세' };
  }
  function renderStockQuoteHeader() {
    var item = SYM[ui.stockSymId] || STOCK_KR[0]; var q = quotes[item.id] || { p: 0, pc: 0 };
    /* v4.12.54 · 국장은 지금 세션(NXT 프리·KRX 정규장·NXT 애프터·전일 종가)을 배지·설명에 정확히 표기 — 예전에는 NXT 프리 가격을 'KRX · 현물 1×'로 내보냈다 */
    var ks = item.market === 'US' ? null : krSessInfo(q);
    var badge = item.market === 'US' ? '<i class="mlp-bd us">US · 현물 1×</i>'
      : '<i class="mlp-bd kr" data-krsess="' + ks.key + '">' + esc(ks.badge) + ' · 현물 1×</i>';
    var sub = item.market === 'US'
      ? '원화 환산 <b id="mlpStockSubKrw">' + fmtWon(priceKrw(item, q.p)) + '</b> · 환율 ' + fxUsdKrw.toFixed(2) + '원'
      : esc(ks.sub);
    els.stockQuote.innerHTML = '<div class="mlp-q-main">' +
      '<div class="mlp-q-name"><span class="mlp-q-nm">' + esc(item.name) + '</span> <em>' + esc(item.tk) + '</em> ' + badge + '</div>' +
      '<div class="mlp-q-px"><b id="mlpStockPrice">' + priceStr(item, q.p) + '</b><span id="mlpStockPct" class="' + toneCls(q.pc) + '">' + fmtPct(q.pc) + '</span></div>' +
      '<div class="mlp-q-sub" id="mlpStockSub">' + sub + '</div>' +
      '</div>' +
      '<button type="button" class="mlp-searchbtn" id="mlpStockSearch" aria-label="종목 검색">🔍 종목 검색</button>';
  }
  function renderCoinQuoteHeader() {
    var item = SYM[ui.coinSymId] || COINS[0]; var q = quotes[item.id] || { p: 0, pc: 0 };
    var st = coinStale(item.id);
    els.coinQuote.innerHTML = '<div class="mlp-q-main">' +
      '<div class="mlp-q-name"><span class="mlp-q-nm">' + esc(item.name) + '</span> <em>' + esc(item.tk) + '</em> <i class="mlp-bd coin">업비트 KRW</i> <i class="mlp-bd ' + (ui.coinLev >= 5 ? 'long' : 'spot') + '">' + ui.coinLev + '×</i></div>' +
      '<div class="mlp-q-px"><b id="mlpCoinPrice">' + (st ? '시세 재연결 중…' : priceStr(item, q.p)) + '</b><span id="mlpCoinPct" class="' + toneCls(q.pc) + '">' + (st ? '' : fmtPct(q.pc)) + '</span></div>' +
      '<div class="mlp-q-sub" id="mlpCoinSub">' + (st ? '업비트 응답 지연 · 복구되면 자동으로 이어져요' : '업비트 원화 기준 · 24시간 · 실시간 체결') + '</div>' +
      '</div>' +
      '<button type="button" class="mlp-searchbtn" id="mlpCoinSearch" aria-label="종목 검색">🔍 종목 검색</button>';
  }

  /* ── 주문 요약 · 보유 안내 ── */
  /* v4.12.51 · 코인 배율↔증거금 안내 정리 — 필요 증거금 = 가용 현금 × 비중%, 총 포지션 = 증거금 × 배율.
     배율을 올리면 '총 포지션·예상 청산가'가 바뀌고 증거금은 그대로(증거금 비중 기준)임을 문장으로 명확히.
     가용 현금 0원 / 1만 원 미만은 원인으로 구분해 안내한다(예전: 둘 다 '증거금이 부족해요'로 뭉뚱그려 배율 올려도 안내가 똑같았다). */
  function coinMarginOf(weightPct) {
    /* v4.12.52 · 격리 = 가용 현금 그대로 · 교차 = 교차 여유 증거금(max(0, 교차 풀 − 교차 필요 증거금)) 안에서만 새로 베팅 */
    var w = clamp(weightPct, 1, 100);
    var base = orderBaseCash();
    var margin = Math.floor(base * w / 100);
    return { w: w, margin: margin, cash: base, mode: ui.marginMode === 'isolated' ? 'isolated' : 'cross' };
  }
  function coinMarginErr(weightPct) {
    var r = coinMarginOf(weightPct);
    var lb = r.mode === 'cross' ? '교차 여유 증거금' : '가용 현금';
    if (!(r.cash > 0)) return { ok: false, margin: 0, msg: lb + ' 0원 · 보유 포지션 정리(청산) 또는 리필 후 이용할 수 있어요' };
    if (r.cash < 10000) return { ok: false, margin: r.margin, msg: lb + ' ' + fmtWon(r.cash) + ' · 최소 증거금 1만 원보다 적어요 — 리필 후 이용' };
    if (r.margin < 10000) return { ok: false, margin: r.margin, msg: '필요 증거금 ' + fmtWon(r.margin) + ' (비중 ' + r.w + '%) · 최소 1만 원 미만이에요 — 비중을 높이거나 리필하세요' };
    return { ok: true, margin: r.margin, w: r.w, mode: r.mode };
  }
  /* ── v4.12.51 · 🔁 기존 포지션 배율 변경 — 선물 거래소 방식(상향=증거금 반환 · 하향=추가 증거금) ──
     · notional = qty × entry 고정 · newMargin = notional ÷ newLev · freed = oldMargin − newMargin
     · 총자산 = cash + Σ(margin + pnl) 불변식 유지 — 바뀐 증거금 차액만큼 현금 반환(+) / 차감(−), 수량·평단 불변 */
  function levPositions(item, side, newLev) {
    var out = [];
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      if (p.kind === 'coin' && p.symId === item.id && (!side || p.side === side) && p.leverage !== newLev) out.push(p);
    }
    return out;
  }
  function levChangePlan(item, side, newLev) {
    var ps = levPositions(item, side, newLev);
    var oldM = 0, newM = 0, levs = [];
    var isoFreed = 0, isoNeed = 0, crossDelta = 0, crossN = 0, isoN = 0;
    for (var i = 0; i < ps.length; i++) {
      var p = ps[i];
      var notional = p.qty * p.entry;
      var nm = notional / newLev;
      oldM += p.margin; newM += nm;
      if (posMode(p) === 'cross') { crossDelta += nm - crossReqOf(p); crossN++; }   /* 교차: 필요 증거금 한도 변화량만 */
      else { isoFreed += p.margin - nm; isoNeed += Math.max(0, nm - p.margin); isoN++; }
      if (levs.indexOf(p.leverage) < 0) levs.push(p.leverage);
    }
    var freed = oldM - newM;   /* 격리=실제 현금 반환/차감 · 교차=필요 증거금 한도 변화(현금 이동 없음) */
    return { n: ps.length, oldM: oldM, newM: newM, freed: freed, need: Math.max(0, -freed), levs: levs, ps: ps,
      isoFreed: isoFreed, isoNeed: isoNeed, crossDelta: crossDelta, crossN: crossN, isoN: isoN };
  }
  function changeCoinLev(side, newLev) {
    var item = SYM[ui.coinSymId]; if (!item) return { ok: false, msg: '종목을 먼저 골라 주세요' };
    if (LEVERAGES.indexOf(newLev) < 0) return { ok: false, msg: '지원하지 않는 배율이에요' };
    var plan = levChangePlan(item, side, newLev);
    if (!plan.n) return { ok: false, msg: '배율을 바꿀 기존 포지션이 없어요' };
    var q = quotes[item.id]; var price = (q && q.real && q.p > 0) ? q.p : 0;
    if (price > 0) {
      for (var i = 0; i < plan.ps.length; i++) {
        var p2 = plan.ps[i];
        if (posMode(p2) === 'cross') continue;   /* 교차는 배율을 바꿔도 청산가·현금 불변 → 즉시 청산 가드 해당 없음 */
        var nl = calcLiq(p2.side, p2.entry, newLev);
        if ((p2.side === 'long' && price <= nl) || (p2.side === 'short' && price >= nl)) {
          return { ok: false, msg: '⚠️ 현재가에서 ' + newLev + '×로 바꾸면 즉시 청산되는 가격이에요 — 증거금을 더 넣거나 다른 배율을 골라 주세요' };
        }
      }
    }
    var ciNow = crossInfo();
    var availIso = ciNow.n ? Math.min(acc.cash, ciNow.free) : acc.cash;
    if (plan.isoNeed > availIso + 0.001) return { ok: false, msg: '추가 증거금 ' + fmtWon(Math.ceil(plan.isoNeed)) + '이 필요해요 · 가용 현금 ' + fmtWon(availIso) + ' 부족' };
    if (plan.crossN) {
      var ci = crossInfo();
      var freeAfter = (ci.pool + plan.isoFreed) - (ci.req + plan.crossDelta);
      if (freeAfter < -0.001) return { ok: false, msg: '추가 증거금 ' + fmtWon(Math.ceil(-freeAfter)) + '이 필요해요 · 교차 여유 증거금 ' + fmtWon(Math.max(0, ci.free)) + ' 부족' };
    }
    for (var j = 0; j < plan.ps.length; j++) {
      var p = plan.ps[j];
      var notional = p.qty * p.entry;
      if (posMode(p) === 'cross') {
        /* 교차 — 필요 증거금 한도(notional ÷ 배율)만 갱신 · 묶인 증거금·현금·청산가 불변(추가 주문 전까지) */
        p.leverage = newLev;
      } else {
        p.margin = notional / newLev;
        p.leverage = newLev;
        p.liq = calcLiq(p.side, p.entry, newLev);
      }
    }
    acc.cash += plan.isoFreed;   /* 격리만: 상향이면 + 반환 · 하향이면 − 추가 증거금 */
    syncCrossLiq();
    var mMode = plan.crossN && !plan.isoN ? 'cross' : (plan.isoN && !plan.crossN ? 'isolated' : '');
    var lb = plan.levs.join('/') + '×→' + newLev + '×';
    var liqP = plan.ps[0] ? posLiqPrice(plan.ps[0]) : 0;
    /* v4.12.54 · 거래 내역의 금액도 토스트와 같은 값(교차 = 여유 증거금 변화량)으로 기록 — 예전에는 교차도 isoFreed(0)를 적어 '+0원' 충돌 */
    var levAmt = (plan.crossN && !plan.isoN) ? -plan.crossDelta : plan.isoFreed;
    addTrade({ ts: Date.now(), type: 'lev', kind: 'coin', symId: item.id, name: item.name, side: side, leverage: newLev, fromLev: plan.levs.join('/'), amount: levAmt, qty: 0, price: price || 0, marginMode: mMode, mode: mMode ? modeLabel(mMode) : '혼합', liqAfter: liqP || 0 });
    afterOrderChange(true);
    var liqTxt = liqP > 0 ? ' · 청산가 ' + fmtWon(liqP) : '';
    var deltaTxt;
    if (plan.crossN && !plan.isoN) {
      var cf = -plan.crossDelta;   /* >0 여유 증거금 증가 · <0 감소 */
      deltaTxt = '여유 ' + (cf >= 0 ? '+' : '-') + fmtShortWon(Math.abs(cf)).replace('+', '');
    } else {
      deltaTxt = plan.isoFreed >= 0 ? ('+' + fmtShortWon(plan.isoFreed).replace('+', '') + ' 반환') : ('-' + fmtShortWon(-plan.isoFreed).replace('+', '') + ' 추가');
    }
    return { ok: true, freed: plan.isoFreed, freeDelta: -plan.crossDelta, newLev: newLev, msg: '🔁 ' + lb + ' · ' + deltaTxt + liqTxt };
  }

  function updateOrderPanel() {
    syncCrossLiq();
    /* 주식 */
    var sItem = SYM[ui.stockSymId] || STOCK_KR[0], sq = quotes[sItem.id] || { p: 0, pc: 0 };
    try { syncStockOrderMode(sItem); } catch (_) {}   /* v4.12.72 · 휴장·장외 예약 전용 모드 안내·버튼 문구 */
    var spend = Math.floor(acc.cash * ui.weights.stock / 100);
    if (els.stockSum) {
      if (!stockMarketOpenNow(sItem)) {
        /* v4.12.68 · 장 마감·휴장 안내 — 지금 주문하면 장이 열릴 때 체결(예약)된다는 걸 분명하게 */
        var slInp0 = limitEl('stock'), slv0 = slInp0 ? num(slInp0.value) : NaN;
        els.stockSum.textContent = (ui.orderType.stock === 'limit' && slv0 > 0)
          ? ('⏳ 휴장 · 예약 주문 · 개장 후 체결 · 지정가 ' + priceStr(sItem, slv0) + ' · ' + fmtWon(spend) + '어치')
          : ('⏳ 휴장 · 예약 주문 · 개장 후 현재가로 체결 (' + fmtWon(spend) + '어치)');
      } else if (ui.orderType.stock === 'limit') {
        var slInp = limitEl('stock'), slv = slInp ? num(slInp.value) : NaN;
        els.stockSum.textContent = (slv > 0)
          ? ('지정가 ' + priceStr(sItem, slv) + '에 ' + fmtWon(spend) + '어치 주문 대기 · 도달 시 자동 체결')
          : '지정가를 입력해 주세요 · -1% / 현재가 / +1% 퀵 버튼';
      } else if (spend <= 0) els.stockSum.textContent = '주문가능 현금이 없어요 · 보유 매도 또는 리필 후 주문할 수 있어요';
      else if (spend < 1000) els.stockSum.textContent = '주문가능 현금이 부족해요 (' + fmtWon(spend) + ')';
      else els.stockSum.textContent = '이 가격으로 ' + fmtWon(spend) + '어치 주문 · 주문가능 ' + fmtWon(acc.cash);
    }
    var sp = null;
    for (var i = 0; i < acc.positions.length; i++) { if (acc.positions[i].kind === 'stock' && acc.positions[i].symId === sItem.id) { sp = acc.positions[i]; break; } }
    if (els.stockHold) {
      if (sp) {
        var pnl = posPnl(sp), pct = posPnlPct(sp);
        els.stockHold.hidden = false;
        els.stockHold.innerHTML = '보유 <b>' + fmtQty(sp.qty) + '주</b> · 평단 ' + priceStr(sItem, sp.entry) + ' · 평가손익 <b class="' + toneCls(pnl) + '">' + fmtSignedWon(pnl) + ' (' + fmtPct(pct) + ')</b>';
      } else { els.stockHold.hidden = true; els.stockHold.textContent = ''; }   /* v1.6.0 · 중복 안내 문구 정리 — 보유 없을 땐 숨김 */
    }
    /* 코인 */
    var cItem = SYM[ui.coinSymId] || COINS[0], cq = quotes[cItem.id] || { p: 0, pc: 0 };
    var lev = ui.coinLev;
    var mode = ui.marginMode === 'isolated' ? 'isolated' : 'cross';
    var modeLb = mode === 'cross' ? '교차' : '격리';
    var baseLb = mode === 'cross' ? '교차 여유 증거금' : '가용 현금';
    var cm = coinMarginOf(ui.weights.coin);
    var margin = cm.margin;
    var liqL, liqS;
    if (mode === 'cross') {
      liqL = crossPreviewLiq(cItem.id, 'long', lev, margin, cq.p); liqS = crossPreviewLiq(cItem.id, 'short', lev, margin, cq.p);
    } else { liqL = calcLiq('long', cq.p, lev); liqS = calcLiq('short', cq.p, lev); }
    if (els.coinLiq) {
      if (mode === 'cross') {
        /* v4.12.54 · 교차 청산가 SSOT — ① 보유 교차 포지션이 있으면 그 합산 청산가(내 계좌·토스트와 같은 값)를 먼저,
           ② 실제로 낼 수 있는 주문이 있을 때만 '이 주문까지 넣으면' 값을 아랬줄에 따로 보여준다.
           (예전에는 보유만 있으면 새 주문 0원 기준으로 계산돼 '롱 없음 / 숏 없음', 20× 변경 뒤에는 예상값이 청산가인 척해 토스트와 충돌) */
        var lqTxt = function (v) { return v > 0 ? (fmtWon(v) + (cq.p > 0 ? ' (' + fmtPct((v / cq.p - 1) * 100, 1) + ')' : '')) : '없음'; };
        var exL = crossSideLiq(cItem.id, 'long'), exS = crossSideLiq(cItem.id, 'short');
        var hasEx = exL > 0 || exS > 0;
        var prevOk = hasEx && margin >= 10000 && cq.p > 0 && cm.cash > 0;
        var mainTxt = hasEx
          ? ('[교차] 합산 청산가 · 롱 ' + lqTxt(exL) + ' / 숏 ' + lqTxt(exS))
          : ('[교차] 주문 예상 청산가 · 롱 ' + lqTxt(liqL) + ' / 숏 ' + lqTxt(liqS));
        var subTxt = prevOk ? ('이 주문까지 넣으면 · 롱 ' + lqTxt(liqL) + ' / 숏 ' + lqTxt(liqS) + ' · 증거금 ' + fmtWon(margin)) : '';
        els.coinLiq.innerHTML = esc(mainTxt) + (subTxt ? '<span class="mlp-liq2" id="mlpCoinLiq2">' + esc(subTxt) + '</span>' : '');
      } else {
        var pctMove = Math.round(100 / lev);
        els.coinLiq.textContent = '[격리] 예상 청산가 · 롱 ' + (liqL > 0 ? fmtWon(liqL) : '없음(1×)') + ' / 숏 ' + fmtWon(liqS) + '  (−' + pctMove + '% / +' + pctMove + '%)';
      }
    }
    if (els.coinSum) {
      var notional = margin * lev;
      els.coinSum.dataset.margin = String(margin);
      els.coinSum.dataset.lev = String(lev);
      els.coinSum.dataset.notional = String(notional);
      els.coinSum.dataset.cash = String(cm.cash);
      els.coinSum.dataset.mode = mode;
      if (coinStale(cItem.id)) { els.coinSum.textContent = '📡 시세 재연결 중… · 복구되면 주문할 수 있어요'; }
      else if (ui.orderType.coin === 'limit') {
        var clInp = limitEl('coin'), clv = clInp ? num(clInp.value) : NaN;
        if (clv > 0) els.coinSum.textContent = '[' + modeLb + '] 지정가 ' + priceStr(cItem, clv) + ' · 필요 증거금 ' + fmtWon(margin) + ' · ' + lev + '× 총 포지션 ' + fmtWon(notional) + ' · 도달 시 자동 체결';
        else els.coinSum.textContent = '지정가를 입력해 주세요 · -1% / 현재가 / +1% 퀵 버튼';
      } else if (!(cm.cash > 0)) {
        els.coinSum.textContent = baseLb + ' 0원 · 보유 포지션 정리(청산) 또는 리필 후 이용할 수 있어요';
      } else if (cm.cash < 10000) {
        els.coinSum.textContent = baseLb + ' ' + fmtWon(cm.cash) + ' · 최소 증거금 1만 원보다 적어요 — 리필 후 이용';
      } else if (margin < 10000) {
        els.coinSum.textContent = '필요 증거금 ' + fmtWon(margin) + ' (' + baseLb + '의 ' + cm.w + '%) · 최소 1만 원 미만 — 비중을 높이거나 리필하세요';
      } else {
        els.coinSum.textContent = '[' + modeLb + '] 필요 증거금 ' + fmtWon(margin) + ' (' + baseLb + '의 ' + cm.w + '%) · ' + lev + '× → 총 포지션 ' + fmtWon(notional) + ' · ' + baseLb + ' ' + fmtWon(cm.cash);
      }
    }
    if (els.coinLevChg) {
      var chgHtml = '';
      var chgSides = ['long', 'short'];
      for (var ci = 0; ci < chgSides.length; ci++) {
        var csd = chgSides[ci];
        var cAll = acc.positions.filter(function (p) { return p.kind === 'coin' && p.symId === cItem.id && p.side === csd; });
        if (!cAll.length) continue;
        var cL = [], cM = 0, cReq = 0, cMd = {};
        for (var ck = 0; ck < cAll.length; ck++) {
          cM += cAll[ck].margin; var cv = cAll[ck].leverage + '×'; if (cL.indexOf(cv) < 0) cL.push(cv);
          cMd[posMode(cAll[ck])] = 1;
          if (posMode(cAll[ck]) === 'cross') cReq += crossReqOf(cAll[ck]);
        }
        var cDir = csd === 'long' ? '롱' : '숏';
        var cMdKeys = Object.keys(cMd);
        var cMdTxt = cMdKeys.length === 1 ? (' · ' + modeLabel(cMdKeys[0])) : '';
        var cDepTxt = cMdKeys.length === 1 && cMdKeys[0] === 'cross'
          ? ('필요 증거금 ' + fmtWon(Math.round(cReq)) + ' · 풀 ' + fmtWon(Math.round(crossInfo().pool)))
          : ('묶인 증거금 ' + fmtWon(Math.round(cM)));
        chgHtml += '<div class="mlp-lc-row"><p class="mlp-lc-info">🔒 기존 포지션 ' + cDir + ' ' + cL.join('/') + cMdTxt + ' · ' + cDepTxt + '</p>';
        var cpl = levChangePlan(cItem, csd, lev);
        if (cpl.n) {
          var cOld = cpl.levs.join('/') + '×';
          var cTxt;
          if (cpl.crossN && !cpl.isoN) {
            var cFreeDelta = -cpl.crossDelta;
            cTxt = '기존 ' + cOld + ' → ' + lev + '× 변경 · 여유 증거금 ' + (cFreeDelta >= 0 ? '+' : '-') + fmtShortWon(Math.abs(cFreeDelta)).replace('+', '') + (cFreeDelta >= 0 ? ' 증가' : ' 필요');
          } else {
            cTxt = cpl.freed >= 0
              ? ('기존 ' + cOld + ' → ' + lev + '× 변경 · 증거금 +' + fmtWon(Math.round(cpl.freed)) + ' 반환')
              : ('기존 ' + cOld + ' → ' + lev + '× 변경 · 추가 증거금 ' + fmtWon(Math.ceil(cpl.need)) + ' 필요');
          }
          var cBlocked = (cpl.isoNeed > acc.cash + 0.001) || (cpl.crossN && ((crossInfo().pool + cpl.isoFreed) - (crossInfo().req + cpl.crossDelta) < -0.001));
          chgHtml += '<button type="button" class="mlp-lc-btn' + (cBlocked ? ' need' : '') + '" data-mlp-levchg="' + csd + '" data-mlp-levnew="' + lev + '">🔁 ' + cTxt + '</button>';
        }
        chgHtml += '</div>';
      }
      els.coinLevChg.innerHTML = chgHtml;
      els.coinLevChg.hidden = !chgHtml;
    }
    var cps = acc.positions.filter(function (p) { return p.kind === 'coin' && p.symId === cItem.id; });
    if (els.coinHold) {
      if (cps.length) {
        var sumPnl = cps.reduce(function (s, p) { return s + posPnl(p); }, 0);
        els.coinHold.hidden = false;
        els.coinHold.innerHTML = cItem.name + ' 보유 <b>' + cps.length + '건</b> · 평가손익 <b class="' + toneCls(sumPnl) + '">' + fmtSignedWon(sumPnl) + '</b> · 내 계좌에서 1터치 청산';
      } else { els.coinHold.hidden = true; els.coinHold.textContent = ''; }
    }
  }

  /* ── v1.1.0 · 📌 고정 내 보유 종목 미니 칩 바 → v1.2.0 가로 버전(종합 1줄 요약 + 아래 가로 스크롤 2줄 칩) ── */
  var holdSig = '';
  var pendMiniSig = { stock: '', coin: '' };
  var HOLD_CHEV = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>';
  function holdChipHtml(p) {
    var item = SYM[p.symId]; if (!item) return '';
    var badgeCls = p.kind === 'coin' ? (p.side === 'long' ? 'hb-long' : 'hb-short') : 'hb-spot';
    var badgeTxt = p.kind === 'coin' ? ((p.side === 'long' ? '롱' : '숏') + ' ' + p.leverage + '×') : '현물';
    var modeBd = p.kind === 'coin' ? '<em class="hb-mode ' + (posMode(p) === 'cross' ? 'hb-cross' : 'hb-iso') + '">' + modeLabel(posMode(p)) + '</em>' : '';
    var pct = posPnlPct(p), pnl = posPnl(p), cls = toneCls(pnl), pcls = toneCls(pct);
    return '<button type="button" class="mlp-hchip" data-mlp-hchip="' + p.pid + '" data-mlp-hjump="' + p.symId + '" data-mode="' + posMode(p) + '" aria-label="' + esc(item.name) + ' 차트 보기">' +
      '<span class="hl1"><em class="' + badgeCls + '">' + badgeTxt + '</em>' + modeBd + '<b>' + esc(item.name) + '</b></span>' +
      '<span class="hl2"><span data-mlp-hpct class="' + pcls + '">' + fmtPct(pct) + '</span><span data-mlp-hpnl class="' + cls + '">' + fmtSignedWon(pnl) + '</span></span></button>';
  }
  function holdSummaryHtml() {
    /* v1.6.0 · 총 평가손익 중복 줄 삭제(내 계좌 탭에 그대로) — 보유종목 실시간 가로 스크롤 칩 바만 유지 */
    return '<div class="mlp-hchips" role="group" aria-label="내 보유 종목">' + acc.positions.map(holdChipHtml).join('') + '</div>';
  }
  function updateHoldBar(force) {
    var el = document.getElementById('mlpHoldBar');
    if (!el) return;
    syncCrossLiq();
    var sig = acc.positions.map(function (p) { return p.pid + ':' + p.symId + ':' + p.kind + ':' + (p.side || '') + ':' + (p.leverage || 1) + ':' + posMode(p); }).join('|');
    if (force || sig !== holdSig || !el.children.length) {
      holdSig = sig;
      if (!acc.positions.length) el.innerHTML = '<span class="mlp-hbar-empty">보유 종목 없음 · 아래에서 첫 주문을 넣어보세요</span>';
      else el.innerHTML = holdSummaryHtml();
    }
    if (!acc.positions.length) return;
    var curSid = ui.tab === 'stock' ? ui.stockSymId : (ui.tab === 'coin' ? ui.coinSymId : '');
    for (var i = 0; i < acc.positions.length; i++) {
      var p = acc.positions[i];
      var chip = el.querySelector('[data-mlp-hchip="' + p.pid + '"]');
      if (!chip) continue;
      var staleP = (p.kind === 'coin' && coinStale(p.symId));
      var pc = posPnlPct(p), pn = posPnl(p), cls = toneCls(pn), pcls = toneCls(pc);
      var pe = chip.querySelector('[data-mlp-hpct]');
      if (pe) {
        var ps = staleP ? '재연결' : fmtPct(pc), pcc = staleP ? 'flat' : pcls;
        if (pe.textContent !== ps) pe.textContent = ps;
        if (pe.className !== pcc) pe.className = pcc;
      }
      var ne = chip.querySelector('[data-mlp-hpnl]');
      if (ne) {
        var ns = staleP ? '—' : fmtSignedWon(pn), ncc = staleP ? 'flat' : cls;
        if (ne.textContent !== ns) ne.textContent = ns;
        if (ne.className !== ncc) ne.className = ncc;
      }
      var isCur = !!curSid && p.symId === curSid && ((p.kind === 'stock' && ui.tab === 'stock') || (p.kind === 'coin' && ui.tab === 'coin'));
      chip.classList.toggle('cur', isCur);
    }
  }

  /* ── v1.1.0 · ⏳ 미체결 주문 목록 (주문 패널 컴팩트 · 내 계좌 섹션 공용) ── */
  function pendingRowHtml(o, mini) {
    var item = SYM[o.symId] || { name: o.name || '', tk: '', kind: o.kind, market: '' };
    var tg = pendingTag(o);
    var amt = (o.kind === 'stock' && o.side === 'buy') ? fmtWon(o.reserve) : (o.kind === 'coin' ? '증거금 ' + fmtWon(o.margin) : fmtWon(o.costPart || 0));
    var info = o.mkt ? ('휴장 · 예약 · 개장 후 현재가로 체결 (' + priceStr(item, o.limit) + ')') : ('지정가 ' + priceStr(item, o.limit));
    return '<div class="mlp-prow" data-mlp-pend="' + o.id + '">' +
      '<span class="ptag ' + tg.cls + '">' + tg.txt + '</span>' +
      '<span class="pnm">' + esc(item.name) + '</span>' +
      '<span class="pinfo">' + esc(info) + (mini ? '' : ' · ' + esc(amt)) + '</span>' +
      '<span class="pamt">' + esc(mini ? amt : mdhm(o.ts)) + '</span>' +
      '<button type="button" data-mlp-cancel="' + o.id + '" aria-label="지정가 주문 취소">취소</button></div>';
  }
  function renderPendingMini(kind) {
    kind = kind === 'coin' ? 'coin' : 'stock';
    var el = document.getElementById(kind === 'coin' ? 'mlpCoinPend' : 'mlpStockPend');
    if (!el) return;
    var list = acc.pending.filter(function (o) { return o.kind === kind; });
    var sig = list.map(function (o) { return o.id; }).join(',');
    if (sig !== pendMiniSig[kind]) {
      pendMiniSig[kind] = sig;
      el.innerHTML = list.map(function (o) { return pendingRowHtml(o, true); }).join('');
    }
    el.hidden = !list.length;
  }

  /* ── 상단 자산 스트립 · 실시간 dom 갱신 ── */
  function drawEquityCurve(cv, snaps) {
    if (!cv) return;
    var W = Math.max(220, cv.clientWidth || 320), H = 64;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    if (cv.width !== Math.round(W * dpr)) cv.width = Math.round(W * dpr);
    if (cv.height !== Math.round(H * dpr)) cv.height = Math.round(H * dpr);
    var ctx = cv.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.textBaseline = 'middle';
    var arr = (snaps && snaps.length) ? snaps : [{ t: Date.now(), v: SEED }];
    if (arr.length < 2) {
      ctx.strokeStyle = 'rgba(232,180,62,.4)'; ctx.setLineDash([4, 4]); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(4, H / 2); ctx.lineTo(W - 4, H / 2); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#7f8ca3'; ctx.font = '700 10.5px ' + FONT; ctx.textAlign = 'center';
      ctx.fillText('거래를 시작하면 수익 곡선이 여기에 그려져요', W / 2, H / 2 - 12);
      return;
    }
    var vals = arr.map(function (s) { return s.v; });
    var min = Math.min.apply(null, vals.concat([SEED])), max = Math.max.apply(null, vals.concat([SEED]));
    if (max - min < 1) { max += 1; min -= 1; }
    var pad = (max - min) * 0.14; min -= pad; max += pad;
    var yOf = function (v) { return 5 + (max - v) / (max - min) * (H - 12); };
    var xOf = function (i) { return 4 + (arr.length === 1 ? 0 : i / (arr.length - 1)) * (W - 8); };
    /* 기준선 1억 */
    ctx.strokeStyle = 'rgba(255,255,255,.16)'; ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(4, yOf(SEED)); ctx.lineTo(W - 4, yOf(SEED)); ctx.stroke(); ctx.setLineDash([]);
    /* 면 */
    var grd = ctx.createLinearGradient(0, 0, 0, H);
    grd.addColorStop(0, 'rgba(232,180,62,.26)'); grd.addColorStop(1, 'rgba(232,180,62,0)');
    ctx.beginPath(); ctx.moveTo(xOf(0), yOf(arr[0].v));
    for (var i = 1; i < arr.length; i++) ctx.lineTo(xOf(i), yOf(arr[i].v));
    ctx.lineTo(xOf(arr.length - 1), H - 2); ctx.lineTo(xOf(0), H - 2); ctx.closePath();
    ctx.fillStyle = grd; ctx.fill();
    /* 선 */
    ctx.beginPath(); ctx.moveTo(xOf(0), yOf(arr[0].v));
    for (var j = 1; j < arr.length; j++) ctx.lineTo(xOf(j), yOf(arr[j].v));
    ctx.strokeStyle = '#e8b43e'; ctx.lineWidth = 1.8; ctx.lineJoin = 'round'; ctx.stroke();
    /* 현재 점 */
    var lx = xOf(arr.length - 1), ly = yOf(arr[arr.length - 1].v);
    ctx.fillStyle = '#ffe7b0'; ctx.beginPath(); ctx.arc(lx, ly, 3, 0, TAU); ctx.fill();
    ctx.fillStyle = '#7f8ca3'; ctx.font = '700 9px ' + FONT; ctx.textAlign = 'right';
    ctx.fillText('기준 1억', W - 5, clamp(yOf(SEED) - 7, 7, H - 6));
  }

  function refreshLiveDOM() {
    var s = totalSummary();
    var totalEl = $('#mlpTopTotal', els.modal), retEl = $('#mlpTopRet', els.modal);
    if (totalEl) totalEl.textContent = fmtWon(s.total);
    if (retEl) { retEl.textContent = fmtPct(s.retPct); retEl.className = toneCls(s.retPct); }
    var rf = $('#mlpTopRefill', els.modal), rfb = $('#mlpRefillBtn', els.modal);
    if (rf) { rf.disabled = !canRefill(); }
    if (rfb) {
      rfb.disabled = !canRefill();
      rfb.textContent = canRefill() ? '🔄 오늘의 무료 리필 (1억 원 복구)' : '✓ 오늘 리필 완료 · 내일 다시 가능';
    }
    /* 활성 탭 헤더 */
    if (ui.tab === 'stock') {
      var it = SYM[ui.stockSymId] || STOCK_KR[0], q = quotes[it.id] || { p: 0, pc: 0 };
      var pe = $('#mlpStockPrice', els.modal), ce = $('#mlpStockPct', els.modal);
      if (pe) pe.textContent = q.real ? priceStr(it, q.p) : '시세 불러오는 중…';
      if (ce) { ce.textContent = q.real ? fmtPct(q.pc) : ''; ce.className = toneCls(q.pc); }
      var sk = $('#mlpStockSubKrw', els.modal);
      if (sk) sk.textContent = fmtWon(priceKrw(it, q.p));
      var sub = $('#mlpStockSub', els.modal);
      if (sub && it.market === 'US') sub.innerHTML = '원화 환산 <b id="mlpStockSubKrw">' + fmtWon(priceKrw(it, q.p)) + '</b> · 환율 ' + fxUsdKrw.toFixed(2) + '원';
    } else if (ui.tab === 'coin') {
      var it2 = SYM[ui.coinSymId] || COINS[0];
      var q2 = quotes[it2.id] || { p: 0, pc: 0 };
      var pe2 = $('#mlpCoinPrice', els.modal), ce2 = $('#mlpCoinPct', els.modal);
      var st2 = coinStale(it2.id);
      if (pe2) {
        if (st2) { if (pe2.textContent !== '시세 재연결 중…') pe2.textContent = '시세 재연결 중…'; pe2.style.fontSize = '14px'; pe2.style.color = '#ffb86b'; }
        else { var pts = priceStr(it2, q2.p); if (pe2.textContent !== pts) pe2.textContent = pts; if (pe2.style.fontSize) { pe2.style.fontSize = ''; pe2.style.color = ''; } }
      }
      if (ce2) { var cts = st2 ? '' : fmtPct(q2.pc); if (ce2.textContent !== cts) ce2.textContent = cts; ce2.className = toneCls(q2.pc); }
      var sub2 = $('#mlpCoinSub', els.modal);
      if (sub2) { var sbs = st2 ? '업비트 응답 지연 · 복구되면 자동으로 이어져요' : '업비트 원화 기준 · 24시간 · 실시간 체결'; if (sub2.textContent !== sbs) sub2.textContent = sbs; }
    }
    /* 종목 칩 시세 */
    var chips = $$('[data-mlp-chip-price]', els.modal);
    for (var i = 0; i < chips.length; i++) {
      var id = chips[i].getAttribute('data-mlp-chip-price');
      var qi = quotes[id]; if (!qi) continue;
      var cIt = SYM[id]; if (!cIt) continue;
      var staleChip = (cIt.kind === 'coin' && coinStale(id));
      var t = staleChip ? '재연결' : (qi.real ? priceStr(cIt, qi.p) : '—');
      if (chips[i].textContent !== t) chips[i].textContent = t;
      var pe = chips[i].parentElement.querySelector('[data-mlp-chip-pct]');
      if (pe) { var pt2 = staleChip || !qi.real ? '' : fmtPct(qi.pc); if (pe.textContent !== pt2) pe.textContent = pt2; pe.className = toneCls(qi.pc); }
    }
    if (ui.tab === 'stock' || ui.tab === 'coin') updateOrderPanel();
    try { updateHoldBar(); renderPendingMini('stock'); renderPendingMini('coin'); } catch (_) {}
    /* v1.4.0 · 실시간 시세가 들어오면 LIVE/재연결 배지도 같이 갱신 */
    try { updateLiveBadges(); } catch (_) {}
    if (ui.tab === 'acct') {
      if (Date.now() - acctAt > 450) { acctAt = Date.now(); renderAccount(); }
    }
    if (ui.tab === 'rank') { try { updateRankMeLive(); } catch (_) {} }
  }
  function scheduleUiRefresh(force) {
    if (!ui.open || !els.modal) return;
    if (force) { clearTimeout(refreshT); refreshT = 0; refreshAt = 0; refreshLiveDOM(); return; }
    if (refreshT) return;
    refreshT = setTimeout(function () { refreshT = 0; refreshAt = Date.now(); refreshLiveDOM(); }, 110);
  }

  /* v1.5.1 · 국장 정규장 마감 여부(KST) — 평일 08:00 이전· 15:45 이후 · 주말 */
  function krMarketClosedNow() {
    var d = kstDate(Date.now()), day = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
    if (day === 0 || day === 6) return true;
    if (KR_HOL[kstYmd(Date.now())]) return true;   /* v4.12.69 · KRX 휴장일 */
    return mins < 8 * 60 || mins >= 15 * 60 + 45;
  }
  /* v4.12.69 · 휴장·마감 상태 배지 — `● LIVE · 네이버` 대신 `휴장 · 12/24 종가` */
  function krLastSessMMDD() {
    var t = Date.now() + 9 * 3600e3;   /* KST 날짜를 UTC 날짜로 쓰기 위해 +9h */
    for (var i = 0; i < 14; i++) {
      t -= 24 * 3600e3;
      var d = new Date(t), wd = d.getUTCDay();
      var ymd = d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
      if (wd !== 0 && wd !== 6 && !KR_HOL[ymd]) return pad2(d.getUTCMonth() + 1) + '/' + pad2(d.getUTCDate());
    }
    return '';
  }
  function krClosedBadgeTxt() {
    var d = kstDate(Date.now()), wd = d.getUTCDay();
    var hol = wd === 0 || wd === 6 || !!KR_HOL[kstYmd(Date.now())];
    return (hol ? '휴장' : '마감') + ' · ' + krLastSessMMDD() + ' 종가';
  }
  /* v1.5.1 · 아주 얇은 1줄 상태 칩 — 중앙 오버레이 대신 차트 위 상태 줄 왼쪽에만 표시
     · 장 마감 시간대에 캔들 갱신이 잠시 안 되면 '장 마감 · 마지막 체결 기준'으로 명확하게 */
  function updateChartStatus(view) {
    if (!view) return;
    var chip = document.getElementById(view.kind === 'coin' ? 'mlpCoinChip' : 'mlpStockChip');
    if (!chip) return;
    var item = SYM[view.symId] || {};
    var closed = view.kind === 'stock' && item.market === 'KR' && krMarketClosedNow();
    var t = '', calm = false;
    if (view.kind === 'coin' && coinStale(view.symId)) t = '📡 시세 재연결 중… ' + (view.candles.length ? '마지막 실제 시세' : '다시 시도 중');
    else if (view.stale) {
      if (closed) { t = '장 마감 · 마지막 체결 기준'; calm = true; }
      else t = '📡 시세 지연 · 마지막 실제 시세';
    } else if (view.err && !view.loading && !view.candles.length) {
      /* 캔들이 아직 없을 때만 표시 — 캔들이 있는 일시 실패 1회는 조용히 재시도 */
      if (closed) { t = '장 마감 · 마지막 체결 기준'; calm = true; }
      else t = '📡 시세 재연결 중… 다시 시도 중';
    }
    if (!t) { chip.hidden = true; chip.textContent = ''; chip.className = 'mlp-stchip'; return; }
    chip.hidden = false; chip.textContent = t; chip.className = 'mlp-stchip' + (calm ? ' calm' : '');
  }
  function updateLiveBadges() {
    var sv = VIEWS.stock, cv = VIEWS.coin;
    if (els.stockLive) {
      var b = els.stockLive.querySelector('b'); var cls = 'mlp-live';
      var txt;
      var sIt = sv && SYM[sv.symId];
      var sClosed = krMarketClosedNow() && !(sIt && sIt.market === 'US');
      if (sv && sv.loading && !sv.candles.length) { txt = '불러오는 중…'; cls += ' off'; }
      else if (sv && sv.stale) {
        if (sClosed) { txt = '장 마감 · 마지막 체결 기준'; cls += ' off'; }
        else { txt = '📡 재연결 중…'; cls += ' warn'; }
      }
      else if (sv && sv.err && !sv.candles.length) { txt = sClosed ? '장 마감 · 마지막 체결 기준' : '📡 재연결 중…'; cls += sClosed ? ' off' : ' warn'; }
      else if (sClosed) { txt = krClosedBadgeTxt(); cls += ' off'; }   /* v4.12.69 · 휴장·마감 시 `● LIVE · 네이버` 금지 */
      else if (sv && sv.src) { txt = 'LIVE · ' + (sv.src.indexOf('Yahoo') >= 0 ? 'Yahoo' : sv.src.indexOf('네이버') >= 0 ? '네이버' : '실시간'); }
      else { txt = '대기'; cls += ' off'; }
      els.stockLive.className = cls; if (b) b.textContent = txt;
    }
    if (els.coinLive) {
      var b2 = els.coinLive.querySelector('b'); var cls2 = 'mlp-live';
      var txt2;
      var staleNow = ui.tab === 'coin' && coinStale(ui.coinSymId);
      if (staleNow) { txt2 = '📡 시세 재연결 중…'; cls2 += ' warn'; }
      else if (RT.mode === 'binance-ws') txt2 = 'LIVE · Binance WS';
      else if (RT.mode === 'upbit-ws') txt2 = 'LIVE · 업비트 WS';
      else if (RT.mode === 'poll') { txt2 = 'LIVE · 1.5초 갱신'; }
      else if (RT.mode === 'connecting') { txt2 = '연결 중…'; cls2 += ' off'; }
      else { txt2 = '실시간 대기'; cls2 += ' off'; }
      els.coinLive.className = cls2; if (b2) b2.textContent = txt2;
    }
    updateChartStatus(sv); updateChartStatus(cv);
  }

  /* ── OHLC 정보줄 ── */
  var lastOhlc = { stock: '', coin: '' };
  function fmtVol(v) {
    if (!isFinite(v)) return '-'; var a = Math.abs(v);
    if (a >= 1e8) return (v / 1e8).toFixed(1) + '억';
    if (a >= 1e4) return (v / 1e4).toFixed(1) + '만';
    if (a >= 100) return Math.round(v).toLocaleString('ko-KR');
    return v.toFixed(2);
  }
  function briefStr(item, p) {
    if (!(p > 0)) return '-';
    if (item.kind === 'stock' && item.market === 'US') return '$' + p.toFixed(2);
    return Math.round(p).toLocaleString('ko-KR');
  }
  function chartInfoUpdate(view, bar, hover) {
    var el = view.kind === 'coin' ? els.coinOhlc : els.stockOhlc;
    if (!el) return;
    if (!bar) { el.innerHTML = ''; lastOhlc[view.kind] = ''; return; }
    var item = SYM[view.symId] || { kind: view.kind, market: '', name: '' };
    var arr = view.candles || [];
    var idx = arr.length - 1;
    if (hover) { for (var i = arr.length - 1; i >= 0; i--) { if (arr[i].t === bar.t) { idx = i; break; } } }
    var prevC = idx > 0 ? arr[idx - 1].c : bar.o;
    var chg = prevC > 0 ? (bar.c / prevC - 1) * 100 : 0;
    var sig = bar.t + '|' + bar.c + '|' + bar.h + '|' + bar.l + '|' + bar.v + '|' + hover + '|' + view.tf + '|' + Math.round(chg * 100);
    if (lastOhlc[view.kind] === sig) return;
    lastOhlc[view.kind] = sig;
    el.innerHTML = '<span>시 <b>' + briefStr(item, bar.o) + '</b></span><span>고 <b>' + briefStr(item, bar.h) + '</b></span><span>저 <b>' + briefStr(item, bar.l) + '</b></span><span>종 <b class="' + toneCls(bar.c - bar.o) + '">' + briefStr(item, bar.c) + '</b> <i class="' + toneCls(chg) + '" style="font-style:normal;font-weight:800">' + fmtPct(chg) + '</i></span><span>량 <b>' + fmtVol(bar.v) + '</b></span>';
  }

  /* ── 탭 전환 · 종목 선택 · 기간/지표/도구 ── */
  function activeView() {
    if (ui.tab === 'stock') return VIEWS.stock;
    if (ui.tab === 'coin') return VIEWS.coin;
    return null;
  }
  function setTab(tab) {
    if (tab !== 'stock' && tab !== 'coin' && tab !== 'acct' && tab !== 'rank') return;
    ui.tab = tab;
    $$('[data-mlp-tab]', els.modal).forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-mlp-tab') === tab); });
    $('#mlpPaneStock', els.modal).hidden = tab !== 'stock';
    $('#mlpPaneCoin', els.modal).hidden = tab !== 'coin';
    $('#mlpPaneAcct', els.modal).hidden = tab !== 'acct';
    $('#mlpPaneRank', els.modal).hidden = tab !== 'rank';
    /* v1.4.0 · 탭을 바꿀 때 본문을 맨 위로 — 스크롤 때문에 칩·현재가·레버리지가 가려지는 일 방지 */
    if (els.body) els.body.scrollTop = 0;
    if (tab === 'stock') {
      var sid = (SYM[ui.stockSymId] && SYM[ui.stockSymId].kind === 'stock') ? ui.stockSymId : (ui.stockMarket === 'US' ? (ui.lastStock.US || 'nvda') : (ui.lastStock.KR || 'samsung'));
      ui.stockSymId = sid;
      if (!VIEWS.stock._ready || !VIEWS.stock.candles.length) selectStock(sid, true);
      else {
        /* v1.4.0 · 열기·전환마다 칩·현재가 헤더·기간·지표를 항상 다시 그려 빈 화면을 막는다 */
        VIEWS.stock.symId = sid; VIEWS.stock.hover = null;
        renderStockChips(); renderStockQuoteHeader(); renderTfButtons(VIEWS.stock); renderIndButtons(VIEWS.stock); updateLiveBadges();
        updateDrawCount(VIEWS.stock);
        requestAnimationFrame(function () { VIEWS.stock.scheduleRender(); });
      }
      if (acc.positions.some(function (p) { return p.kind === 'coin'; }) && RT.mode === 'none') {
        var cp = acc.positions.filter(function (p) { return p.kind === 'coin'; })[0];
        startCoinRealtime(cp.symId);
      }
    } else if (tab === 'coin') {
      var cid = (SYM[ui.coinSymId] && SYM[ui.coinSymId].kind === 'coin') ? ui.coinSymId : 'btc';
      ui.coinSymId = cid;
      if (!VIEWS.coin._ready || !VIEWS.coin.candles.length) selectCoin(cid, true);
      else {
        VIEWS.coin.symId = cid; VIEWS.coin.hover = null;
        renderCoinChips(); renderCoinQuoteHeader(); renderTfButtons(VIEWS.coin); renderIndButtons(VIEWS.coin); updateLiveBadges();
        updateDrawCount(VIEWS.coin);
        requestAnimationFrame(function () { VIEWS.coin.scheduleRender(); });
      }
      startCoinRealtime(cid);
      fetchCoinQuotes().catch(function () {});
    } else if (tab === 'rank') {
      /* v1.5.0 · 🏆 랭킹 — 탭을 열 때만 1회 조회(30초 내 재열람은 캐시 사용 · 폴링 없음)
         v1.12.66 · 거래 1건+ 인데 아직 서버에 없으면 진입 즉시 자동 전송(60초 쿨다운) */
      renderRank();
      rankFetch(false);
      try { rankMaybeAuto({ cooldownMs: 60000 }); } catch (_) {}
    } else {
      renderAccount();
      requestAnimationFrame(function () { renderAccount(); });
    }
    try { updateHoldBar(); } catch (_) {}
    scheduleUiRefresh(true);
  }
  function setStockMarket(mkt) {
    ui.stockMarket = mkt === 'US' ? 'US' : 'KR';
    $$('[data-mlp-mkt]', els.modal).forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-mlp-mkt') === ui.stockMarket); });
    var id = ui.lastStock[ui.stockMarket] || (ui.stockMarket === 'KR' ? 'samsung' : 'nvda');
    renderStockChips();
    selectStock(id);
    if (ui.stockMarket === 'US') fetchUsQuotes().catch(function () {});
    else fetchKrQuotes().catch(function () {});
  }
  function applyCachedOrLoad(view, silent) {
    var c = cachedChart(view.symId, view.tf);
    if (c && !c.demo && Date.now() - c.at < 15000) {
      view.setData(c.candles, c.src, c.demo);
      view._ready = true;
      loadChartData(view, true);
    } else {
      if (c && !c.demo) { view.setData(c.candles, c.src, c.demo); view._ready = true; loadChartData(view, true); }
      else { view.candles = []; view._ready = true; view.loading = true; view.scheduleRender(); loadChartData(view, false); }
    }
  }
  function selectStock(id, initial) {
    var item = SYM[id]; if (!item || item.kind !== 'stock') return;
    if (item.market !== ui.stockMarket) ui.stockMarket = item.market;
    ui.stockSymId = id; ui.lastStock[item.market] = id;
    var v = VIEWS.stock;
    v.symId = id; v.hover = null; v.crossTip = null;
    renderStockChips();
    renderStockQuoteHeader();
    renderTfButtons(v); renderIndButtons(v);
    v.loadDrawings();
    updateDrawCount(v);
    applyCachedOrLoad(v, initial);
    updateOrderPanel(); updateLiveBadges();
    if (ui.orderType.stock === 'limit') { var sli = limitEl('stock'); var sq0 = quotes[id]; if (sli && sq0 && sq0.p > 0) sli.value = limitInputStr(item, sq0.p); updateOrderPanel(); }
    try { updateHoldBar(); } catch (_) {}
    if (item.market === 'KR') fetchKrQuotes().catch(function () {});
    else fetchUsQuotes().catch(function () {});
  }
  function selectCoin(id, initial) {
    var item = SYM[id]; if (!item || item.kind !== 'coin') return;
    ui.coinSymId = id;
    var v = VIEWS.coin;
    v.symId = id; v.hover = null; v.crossTip = null;
    renderCoinChips();
    renderCoinQuoteHeader();
    renderTfButtons(v); renderIndButtons(v);
    v.loadDrawings();
    updateDrawCount(v);
    applyCachedOrLoad(v, initial);
    updateOrderPanel();
    if (ui.orderType.coin === 'limit') { var cli = limitEl('coin'); var cq0 = quotes[id]; if (cli && cq0 && cq0.p > 0) cli.value = limitInputStr(item, cq0.p); updateOrderPanel(); }
    try { updateHoldBar(); } catch (_) {}
    startCoinRealtime(id);
    updateLiveBadges();
  }
  function setTimeframe(tf) {
    var v = activeView(); if (!v || !TF_BY_K[tf]) return;
    v.tf = tf; v.hover = null; v.crossTip = null;
    renderTfButtons(v);
    v.loadDrawings();
    updateDrawCount(v);
    applyCachedOrLoad(v, false);
    updateCrossBtn(v);
  }
  function toggleIndicator(k) {
    var v = activeView(); if (!v || !(k in v.flags)) return;
    v.flags[k] = !v.flags[k];
    renderIndButtons(v);
    v.indDirty = true; v.scheduleRender();
  }
  function setTool(tool) {
    var v = activeView(); if (!v) return;
    v.tool = (v.tool === tool) ? null : tool;
    v.anchor = null; v.preview = null;
    v.cv.style.touchAction = 'none';   /* v1.4.0 · 작도 중에도 항상 none — 브라우저 핀치 줌 금지 */
    renderToolButtons(v);
    updateDrawCount(v);
    v.scheduleRender();
  }
  function setWeight(w, which) {
    if (WEIGHTS.indexOf(w) < 0) return;
    var kind = which === 'coin' ? 'coin' : (which === 'stock' ? 'stock' : (ui.tab === 'coin' ? 'coin' : 'stock'));
    ui.weights[kind] = w;
    renderWeightButtons();
    updateOrderPanel();
  }
  function setLev(l) {
    if (LEVERAGES.indexOf(l) < 0) return;
    ui.coinLev = l;
    renderLevButtons();
    renderCoinQuoteHeader();
    /* v4.12.51 · 🔁 배율 버튼을 누르는 순간 — 현재 선택 코인에 보유 포지션이 있으면 배율 자동 변경
       상향=증거금 차액 즉시 반환(가용 현금↑ → 바로 추가 매수) · 하향=추가 증거금 차감 · 즉시 청산 가격이면 차단 */
    try {
      var item = SYM[ui.coinSymId];
      if (item && item.kind === 'coin') {
        ['long', 'short'].forEach(function (sd) {
          var plan = levChangePlan(item, sd, l);
          if (plan && plan.n) { var r = changeCoinLev(sd, l); if (r && r.msg) toast(r.msg); }
        });
      }
    } catch (_) {}
    updateOrderPanel();
  }
  function doStockBuy() {
    var item = SYM[ui.stockSymId];
    var r = (ui.orderType.stock === 'limit')
      ? placeStockLimit(item, 'buy', ui.weights.stock, limitEl('stock') ? limitEl('stock').value : '')
      : buyStock(item, ui.weights.stock);
    toast(r.msg); if (r.ok) { updateOrderPanel(); if (ui.tab === 'acct') renderAccount(); }
  }
  function doStockSell() {
    var item = SYM[ui.stockSymId];
    var r = (ui.orderType.stock === 'limit')
      ? placeStockLimit(item, 'sell', ui.weights.stock, limitEl('stock') ? limitEl('stock').value : '')
      : sellStock(item, ui.weights.stock);
    toast(r.msg); if (r.ok) { updateOrderPanel(); if (ui.tab === 'acct') renderAccount(); }
  }
  function doCoinOpen(side) {
    var item = SYM[ui.coinSymId];
    var r = (ui.orderType.coin === 'limit')
      ? placeCoinLimit(item, side, ui.coinLev, ui.weights.coin, limitEl('coin') ? limitEl('coin').value : '')
      : openCoin(item, side, ui.coinLev, ui.weights.coin);
    toast(r.msg); if (r.ok) {
      if (RT.symId === item.id) startCoinRealtime(item.id);
      updateOrderPanel(); if (ui.tab === 'acct') renderAccount();
    }
  }
  function closePositionByPid(pid) {
    var p = null;
    for (var i = 0; i < acc.positions.length; i++) if (acc.positions[i].pid === pid) p = acc.positions[i];
    if (!p) { toast('이미 정리된 포지션이에요'); return; }
    var r;
    if (p.kind === 'stock') r = sellStock(SYM[p.symId], 100);
    else r = closeCoin(pid);
    toast(r.msg);
    renderAccount();
  }
  function jumpToSymbol(symId) {
    var item = SYM[symId]; if (!item) return;
    if (item.kind === 'coin') { setTab('coin'); selectCoin(symId); }
    else { ui.stockMarket = item.market; $$('[data-mlp-mkt]', els.modal).forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-mlp-mkt') === ui.stockMarket); }); setTab('stock'); selectStock(symId); }
    els.body.scrollTop = 0;
  }

  /* ── 내 계좌 렌더 (영웅문S 스타일) ── */
  var posSig = '';
  function renderAccount() {
    if (!els.modal) return;
    syncCrossLiq();
    var s = totalSummary();
    var set = function (id, txt, cls) { var el = document.getElementById(id); if (!el) return; el.textContent = txt; if (cls != null) el.className = cls; };
    set('mlpAcctTotal', fmtWon(s.total));
    var retCls = toneCls(s.retPct);
    set('mlpAcctRet', fmtPct(s.retPct), retCls);
    set('mlpAcctPnl', fmtSignedWon(s.pnl), toneCls(s.pnl));
    set('mlpAcctRet2', fmtPct(s.retPct), retCls);
    set('mlpAcctCash', fmtWon(s.orderable));
    set('mlpAcctCost', fmtWon(s.cost));
    set('mlpAcctEval', fmtWon(s.evalSum));
    set('mlpAcctReal', fmtSignedWon(s.realized), toneCls(s.realized));
    /* 비중 막대 */
    var a = s.alloc;
    var elS = document.getElementById('mlpAllocStk'), elC = document.getElementById('mlpAllocCoin'), elK = document.getElementById('mlpAllocCash');
    if (elS) elS.style.width = a.stock.toFixed(2) + '%';
    if (elC) elC.style.width = a.coin.toFixed(2) + '%';
    if (elK) elK.style.width = a.cash.toFixed(2) + '%';
    set('mlpAllocStkT', a.stock.toFixed(a.stock >= 10 ? 0 : 1) + '%');
    set('mlpAllocCoinT', a.coin.toFixed(a.coin >= 10 ? 0 : 1) + '%');
    set('mlpAllocCashT', a.cash.toFixed(a.cash >= 10 ? 0 : 1) + '%');
    /* v4.12.52 · 교차 여유 증거금 / 격리 묶인 증거금 분리 요약 */
    var ci = crossInfo();
    set('mlpCrossFree', fmtWon(ci.free));
    var shortW = function (v) { return fmtShortWon(Math.max(0, Math.round(v))).replace('+', ''); };
    set('mlpCrossPool', '풀 ' + shortW(ci.pool) + ' · 필요 ' + shortW(Math.ceil(ci.req)) + ' · ' + ci.n + '건');
    set('mlpIsoLocked', fmtWon(ci.locked));
    set('mlpIsoCount', '격리 포지션 ' + ci.isoN + '건');
    /* 수익 곡선 */
    drawEquityCurve(document.getElementById('mlpCurveCv'), acc.snapshots);
    /* 통계 */
    var st = closedTradeStats();
    set('mlpStatN', st.count + '회');
    set('mlpStatWin', isFinite(st.winRate) ? st.winRate.toFixed(0) + '%' : '-');
    set('mlpStatBest', st.best ? fmtShortWon(st.best.pnl) : '-', st.best ? toneCls(st.best.pnl) : null);
    set('mlpStatBestSub', st.best ? st.best.name + ' ' + fmtPct(st.best.pnlPct) : '');
    set('mlpStatWorst', st.worst ? fmtShortWon(st.worst.pnl) : '-', st.worst ? toneCls(st.worst.pnl) : null);
    set('mlpStatWorstSub', st.worst ? st.worst.name + ' ' + fmtPct(st.worst.pnlPct) : '');
    set('mlpHoldCount', acc.positions.length + '건');
    /* 보유 종목 */
    var listEl = document.getElementById('mlpPosList');
    var sig = acc.positions.map(function (p) { return p.pid + ':' + p.side + ':' + p.leverage + ':' + p.qty + ':' + p.cost + ':' + p.margin + ':' + posMode(p); }).join('|');
    if (sig !== posSig || !listEl.children.length) {
      posSig = sig;
      if (!acc.positions.length) listEl.innerHTML = '<div class="mlp-empty">아직 보유 중인 종목이 없어요.<br>📈 주식 · 🪙 코인 탭에서 첫 거래를 해 보세요!</div>';
      else listEl.innerHTML = acc.positions.map(posCardHtml).join('');
    } else {
      for (var i = 0; i < acc.positions.length; i++) {
        var p = acc.positions[i];
        var row = listEl.querySelector('[data-mlp-pos="' + p.pid + '"]');
        if (!row) continue;
        var item = SYM[p.symId], q = quotes[p.symId];
        var staleP = (p.kind === 'coin' && coinStale(p.symId));
        var pnl = posPnl(p), pct = posPnlPct(p), val = posValue(p);
        var wt = s.total > 0 ? val / s.total * 100 : 0;
        var f1 = row.querySelector('[data-f="pnl"]'), f2 = row.querySelector('[data-f="pct"]'), f3 = row.querySelector('[data-f="cur"]'), f4 = row.querySelector('[data-f="val"]'), f5 = row.querySelector('[data-f="wt"]'), f6 = row.querySelector('[data-f="liq"]');
        if (f1) { f1.textContent = staleP ? '—' : fmtSignedWon(pnl); f1.className = staleP ? 'flat' : toneCls(pnl); }
        if (f2) { f2.textContent = staleP ? '재연결 중' : fmtPct(pct); f2.className = staleP ? 'flat' : toneCls(pct); }
        if (f3) f3.textContent = staleP ? '—' : priceStr(item, q.p);
        if (f4) f4.textContent = fmtWon(val);
        if (f5) f5.textContent = wt.toFixed(1) + '%';
        if (f6 && p.kind === 'coin') { var lq = posLiqPrice(p); f6.textContent = lq > 0 ? fmtWon(lq) : '청산 없음'; }
      }
    }
    /* v1.1.0 · 미체결 주문 */
    var pendEl = document.getElementById('mlpPendList');
    set('mlpPendCount', acc.pending.length + '건');
    if (pendEl) {
      var psig = acc.pending.map(function (o) { return o.id; }).join(',');
      if (pendEl.getAttribute('data-sig') !== psig) {
        pendEl.setAttribute('data-sig', psig);
        pendEl.innerHTML = acc.pending.length
          ? acc.pending.map(function (o) { return pendingRowHtml(o, false); }).join('')
          : '<div class="mlp-empty">미체결 지정가 주문이 없어요.<br>지정가로 주문하면 여기에 대기하고, 가격에 닿으면 자동 체결돼요.</div>';
      }
    }
    /* 거래 내역 */
    var trEl = document.getElementById('mlpTradeList');
    var tsig = acc.trades.length + ':' + (acc.trades.length ? acc.trades[acc.trades.length - 1].id : '') + ':' + acc.trades[0]?.id;
    if (trEl && trEl.getAttribute('data-sig') !== tsig) {
      trEl.setAttribute('data-sig', tsig);
      if (!acc.trades.length) trEl.innerHTML = '<div class="mlp-empty">아직 거래 내역이 없어요.<br>첫 주문을 넣으면 여기에 기록돼요.</div>';
      else trEl.innerHTML = acc.trades.slice(-30).reverse().map(tradeRowHtml).join('');
    }
  }
  function posCardHtml(p) {
    var item = SYM[p.symId], q = quotes[p.symId];
    var pnl = posPnl(p), pct = posPnlPct(p), val = posValue(p), cost = posCost(p);
    var s = totalSummary();
    var wt = s.total > 0 ? val / s.total * 100 : 0;
    var staleCard = (p.kind === 'coin' && coinStale(p.symId));
    var badgeCls = p.kind === 'coin' ? (p.side === 'long' ? 'long' : 'short') : 'spot';
    var badgeTxt = p.kind === 'coin' ? ((p.side === 'long' ? '롱' : '숏') + ' ' + p.leverage + '×') : '현물 1×';
    var pMode = posMode(p);
    var modeBd = p.kind === 'coin' ? '<i class="mlp-bd ' + (pMode === 'cross' ? 'cross' : 'iso') + '" data-mode="' + pMode + '">' + modeLabel(pMode) + '</i>' : '';
    var col3label, col3val;
    if (p.kind === 'coin') {
      col3label = pMode === 'cross' ? '교차 청산가' : '예상 청산가';
      var lq3 = posLiqPrice(p);
      col3val = lq3 > 0 ? fmtWon(lq3) : '청산 없음';
      if (pMode === 'isolated' && p.leverage <= 1 && p.side === 'long') col3val = '청산 없음';
    }
    else if (item.market === 'US') { col3label = '원화 현재가'; col3val = fmtWon(priceKrw(item, q.p)); }
    else { col3label = '시장'; col3val = '국장 현물'; }
    return '<div class="mlp-pos" data-mlp-pos="' + p.pid + '" data-mlp-jump="' + p.symId + '" data-mode="' + pMode + '">' +
      '<div class="mlp-pos-hd"><div class="mlp-pos-nm"><b>' + esc(item.name) + '</b><i class="mlp-bd ' + badgeCls + '">' + badgeTxt + '</i>' + modeBd + '</div>' +
      '<div class="mlp-pos-pnl"><b data-f="pnl" class="' + (staleCard ? 'flat' : toneCls(pnl)) + '">' + (staleCard ? '—' : fmtSignedWon(pnl)) + '</b><span data-f="pct" class="' + (staleCard ? 'flat' : toneCls(pct)) + '">' + (staleCard ? '재연결 중' : fmtPct(pct)) + '</span></div></div>' +
      '<div class="mlp-pos-g">' +
      '<div><em>보유수량</em><span>' + fmtQty(p.qty) + (p.kind === 'coin' ? ' ' + esc(item.tk) : '주') + '</span></div>' +
      '<div><em>매입평균가</em><span>' + priceStr(item, p.entry) + '</span></div>' +
      '<div><em>현재가</em><span data-f="cur">' + (staleCard ? '—' : priceStr(item, q.p)) + '</span></div>' +
      '<div><em>비중</em><span data-f="wt">' + wt.toFixed(1) + '%</span></div></div>' +
      '<div class="mlp-pos-g mlp-pos-g2">' +
      '<div><em>매입금액</em><span>' + fmtWon(cost) + '</span></div>' +
      '<div><em>평가금액</em><span data-f="val">' + fmtWon(val) + '</span></div>' +
      '<div><em>' + col3label + '</em><span data-f="liq">' + col3val + '</span></div>' +
      '<div class="mlp-pos-btn"><button type="button" data-mlp-close="' + p.pid + '">' + (p.kind === 'coin' ? '전량 청산' : '전량 매도') + '</button></div></div></div>';
  }
  function tradeRowHtml(t) {
    var item = SYM[t.symId] || { kind: t.kind, market: '', name: t.name, tk: '' };
    var tagCls, tagTxt;
    if (t.type === 'buy') { tagCls = 'buy'; tagTxt = '매수'; }
    else if (t.type === 'sell') { tagCls = 'sell'; tagTxt = '매도'; }
    else if (t.type === 'open') { tagCls = t.side === 'long' ? 'long' : 'short'; tagTxt = (t.side === 'long' ? '롱' : '숏') + ' ' + t.leverage + '×'; }
    else if (t.type === 'liquidation') { tagCls = 'liq'; tagTxt = t.cross ? '교차청산' : '강제청산'; }
    else if (t.type === 'lev') { tagCls = t.side === 'long' ? 'long' : 'short'; tagTxt = '배율 ' + (t.fromLev || '') + '→' + t.leverage + '×'; }
    else { tagCls = 'close'; tagTxt = '청산'; }
    var amtTxt, amtCls = '';
    if (t.type === 'buy' || t.type === 'sell') { amtTxt = (t.type === 'buy' ? '-' : '+') + fmtWon(t.amount); amtCls = t.type === 'buy' ? 'flat' : 'flat'; }
    else if (t.type === 'open') { amtTxt = '증거금 ' + fmtWon(t.amount); amtCls = 'flat'; }
    else if (t.type === 'lev') { amtTxt = t.marginMode === 'cross' ? ('여유 ' + (t.amount >= 0 ? '+' : '-') + fmtShortWon(Math.abs(t.amount)).replace('+', '')) : ((t.amount >= 0 ? '+' : '') + fmtWon(t.amount) + (t.amount >= 0 ? ' 반환' : ' 추가')); amtCls = 'flat'; }
    else { amtTxt = fmtSignedWon(t.pnl) + ' (' + fmtPct(t.pnlPct) + ')'; amtCls = toneCls(t.pnl); }
    var modeNote = (t.kind === 'coin' && t.mode && t.type !== 'lev') ? (' · ' + t.mode) : '';
    var sub;
    if (t.type === 'lev') sub = '기존 ' + (t.fromLev || '') + '× → ' + t.leverage + '× · ' + (t.marginMode === 'cross' ? '교차 필요증거금 한도 갱신' : '증거금 재계산') + (t.marginMode === 'cross' ? ' · 교차' : '') + (t.liqAfter > 0 ? ' · 청산가 ' + fmtWon(t.liqAfter) : '');
    else {
      sub = fmtQty(t.qty) + (t.kind === 'coin' ? ' ' + esc(item.tk || '') : '주') + ' @ ' + priceStr(item, t.price) + (t.limit ? ' 지정' : '') + modeNote;
      if (t.cross) sub = '[교차 강제청산] ' + sub;
    }
    return '<div class="mlp-trade"><span class="tm">' + mdhm(t.ts) + '</span><span class="tag ' + tagCls + '">' + tagTxt + '</span>' +
      '<span class="nm">' + esc(t.name) + '<i>' + sub + '</i></span><span class="amt ' + amtCls + '">' + amtTxt + '</span></div>';
  }

  /* ══ v1.5.0 · 🏆 주간 모의투자 랭킹 (워커 /paper/rank · D1 paper_rank) ══
     · 탭을 열 때만 1회 GET(Edge Cache 30초) · 백그라운드 폴링 없음
     · [🏆 랭킹 등록·갱신] → POST(서버 60초 쿨다운 · upsert) → 응답의 fresh payload로 즉시 갱신
     · 첫 등록 뒤에는 거래 체결·리필 때만 60초 간격으로 조용히 자동 갱신 */
  var RANK = { loadedAt: 0, loadedOnce: false, weekKey: '', label: '', total: 0, top: [], me: null, loading: false, posting: false, err: '', lastAutoAt: 0 };

  function rankApiUrl() { return RANK_API + '?week=current&uid=' + encodeURIComponent(rankUid()); }
  function rankMyReturn() { try { return totalSummary().retPct; } catch (_) { return 0; } }
  function rankMyAsset() { try { return totalSummary().total; } catch (_) { return SEED; } }
  /* v1.12.66 · 모투랭킹 자동 등록/갱신 — 수동 [등록] 버튼 게이트(RANK_AUTO_KEY) 폐지: 거래 횟수(배율 변경 제외) ≥ 1건이면 자동 */
  function rankAutoOn() { try { return tradeCount() >= 1; } catch (_) { return false; } }
  function rankSetAuto(on) { try { if (on) localStorage.setItem(RANK_AUTO_KEY, '1'); else localStorage.removeItem(RANK_AUTO_KEY); } catch (_) {} }
  function rankBestSymbol() {
    /* 주력 종목 — 실현손익 합계 최고 → 없으면 거래 횟수 최다 → 없으면 보유 1순위 */
    var byPnl = {}, byCnt = {};
    for (var i = 0; i < acc.trades.length; i++) {
      var t = acc.trades[i];
      var nm = (SYM[t.symId] && SYM[t.symId].name) || t.name || '';
      if (!nm) continue;
      byCnt[nm] = (byCnt[nm] || 0) + 1;
      if (t.pnl != null && isFinite(t.pnl)) byPnl[nm] = (byPnl[nm] || 0) + t.pnl;
    }
    var best = '', bv = -Infinity, k;
    for (k in byPnl) { if (Object.prototype.hasOwnProperty.call(byPnl, k) && byPnl[k] > bv) { bv = byPnl[k]; best = k; } }
    if (!best) { var bc = 0; for (k in byCnt) { if (Object.prototype.hasOwnProperty.call(byCnt, k) && byCnt[k] > bc) { bc = byCnt[k]; best = k; } } }
    if (!best && acc.positions.length) { var p0 = acc.positions[0]; best = (SYM[p0.symId] && SYM[p0.symId].name) || ''; }
    return best;
  }
  function rankSetData(d) {
    if (!d || !d.ok) return false;
    RANK.weekKey = String(d.week || '');
    RANK.label = String(d.label || rankWeekLocal().label);
    RANK.total = Math.max(0, Math.round(num(d.total) || 0));
    RANK.top = Array.isArray(d.top) ? d.top : [];
    RANK.me = (d.me && typeof d.me === 'object') ? d.me : null;
    RANK.loadedAt = Date.now();
    RANK.loadedOnce = true;
    RANK.err = '';
    return true;
  }
  function rankFetch(force) {
    if (RANK.loading) return Promise.resolve();
    if (!force && RANK.loadedOnce && Date.now() - RANK.loadedAt < 30000) { renderRank(); return Promise.resolve(); }
    RANK.loading = true; RANK.err = '';
    renderRank();
    return fetch(rankApiUrl(), { method: 'GET', cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        RANK.loading = false;
        if (RANK.posting) { renderRank(); return; }   /* v1.12.66 · 자동 등록 POST 가 진행 중이면 더 신선한 POST 응답으로 덮는다(Edge 30초 캐시 구값 방지) */
        if (!rankSetData(d)) RANK.err = (d && d.message) || '랭킹을 불러오지 못했어요.';
        renderRank();
      })
      .catch(function () {
        RANK.loading = false;
        RANK.err = '랭킹 서버에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.';
        renderRank();
      });
  }
  function rankPost(silent) {
    if (RANK.posting) return Promise.resolve(false);
    RANK.posting = true;
    if (!silent) { RANK.err = ''; renderRank(); }
    var payload = {
      uid: rankUid(), nick: rankNick(),
      returnPct: Math.round(rankMyReturn() * 100) / 100,
      totalAsset: Math.round(rankMyAsset()),
      trades: tradeCount(),
      bestSymbol: rankBestSymbol()
    };
    return fetch(RANK_API, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(payload) })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        RANK.posting = false;
        if (d && d.ok) {
          rankSetData(d);
          RANK.lastAutoAt = Date.now();   /* 자동 갱신 60초 간격 기준 — 방금 갱신했으니 바로 또 보내지 않는다 */
          if (!silent) {
            rankSetAuto(true);
            toast('🏆 랭킹에 반영됐어요!' + (RANK.me ? ' 내 순위 ' + RANK.me.rank + '위' : '') + ' · 거래 후 자동 반영 (약 1분 주기)');
          }
          if (ui.tab === 'rank') renderRank();
          return true;
        }
        if (d && d.error === 'cooldown') {
          if (!silent) toast('⏳ ' + (d.message || '잠시 뒤에 다시 갱신할 수 있어요.'));
        } else {
          if (!silent) toast((d && d.message) || '랭킹 등록에 실패했어요. 잠시 후 다시 시도해 주세요.');
          RANK.err = (d && d.message) || '랭킹 등록에 실패했어요.';
        }
        if (ui.tab === 'rank') renderRank();
        return false;
      })
      .catch(function () {
        RANK.posting = false;
        if (!silent) toast('랭킹 서버에 연결하지 못했어요. 잠시 후 다시 시도해 주세요.');
        if (ui.tab === 'rank') renderRank();
        return false;
      });
  }
  /* v1.12.66 · 자동 등록 — 사용자 지시 "모투랭킹은 자동 등록되게 하자" + "무리 안 가는 선에서" (최종 60초 쿨다운)
     · 폴링 0 — 체결·리필·닉네임 변경·랭킹 탭 오픈 때만 호출된다.
     · 거래 0건이면 아직 등록하지 않는다(1회 체결하는 순간부터 자동 진입 · 0.00%로 채우지 않음).
     · 최초 1회는 즉시, 이후 자동 갱신은 60초 쿨다운(서버 60초 쿨다운과 일치) — Worker/D1 쓰기 절약. */
  var RANK_AUTO_CD_MS = 60000;
  function rankMaybeAuto(opts) {
    if (RANK.posting) return false;
    if (tradeCount() < 1) return false;
    var o = opts || {};
    var cd = (o.cooldownMs != null) ? Math.max(0, o.cooldownMs) : RANK_AUTO_CD_MS;
    var last = RANK.lastAutoAt || 0;
    if (last && Date.now() - last < cd) return false;
    RANK.lastAutoAt = Date.now();
    rankPost(true);
    return true;
  }
  function rankRowHtml(o, mine) {
    var t = rankTone(o.returnPct);
    var sub = '총자산 ' + rankShortAsset(o.totalAsset) + '원 · 거래 ' + (o.trades || 0) + '회' + (o.bestSymbol ? ' · 주력 ' + esc(o.bestSymbol) : '');
    return '<div class="mlp-rk-row' + (o.rank <= 3 ? ' top3' : '') + (mine ? ' me' : '') + '" data-mlp-rk-row="' + o.rank + '">' +
      '<span class="no">' + o.rank + '</span>' +
      '<span class="mid"><b>' + esc(o.nick) + (mine ? ' <em style="font-style:normal;color:#ffe7b0;font-size:9px;font-weight:850">나</em>' : '') + '</b><i>' + sub + '</i></span>' +
      '<span class="rt ' + t + '">' + fmtPct(o.returnPct) + '</span></div>';
  }
  function rankPodHtml(o, mine) {
    var md = o.rank === 1 ? '🥇' : (o.rank === 2 ? '🥈' : '🥉');
    var t = rankTone(o.returnPct);
    return '<div class="mlp-rk-pod p' + o.rank + (mine ? ' me' : '') + '" data-mlp-rk-pod="' + o.rank + '">' +
      '<span class="md">' + md + '</span><span class="nm">' + esc(o.nick) + (mine ? ' <em style="font-style:normal;color:#ffe7b0;font-size:8.5px;font-weight:850">나</em>' : '') + '</span>' +
      '<span class="rt ' + t + '">' + fmtPct(o.returnPct) + '</span>' +
      '<span class="sb">' + rankShortAsset(o.totalAsset) + '원 · ' + (o.trades || 0) + '회</span>' +
      '<span class="sb">' + (o.bestSymbol ? '주력 ' + esc(o.bestSymbol) : '주력 -') + '</span></div>';
  }
  /* v1.6.0 · 빈 포디움 자리표시자 — 참가자가 0~2명이어도 절대 휑하지 않게(가짜 봇 데이터는 넣지 않는다) */
  function rankPodEmptyHtml(rank) {
    var md = rank === 1 ? '🥇' : (rank === 2 ? '🥈' : '🥉');
    return '<div class="mlp-rk-pod p' + rank + ' empty" data-mlp-rk-pod="' + rank + '" data-empty="1">' +
      '<span class="md">' + md + '</span>' +
      '<span class="nm">' + rank + '위 대기</span>' +
      '<span class="rt flat" style="opacity:.5">—</span>' +
      '<span class="sb">👑 도전하기</span></div>';
  }
  function renderRank() {
    if (!els.modal) return;
    var pane = document.getElementById('mlpPaneRank');
    if (!pane) return;
    var lw = rankWeekLocal();
    var set = function (id, txt, cls) { var el = document.getElementById(id); if (!el) return; el.textContent = txt; if (cls != null) el.className = cls; };
    set('mlpRkWeek', RANK.label || lw.label);
    set('mlpRkCount', RANK.loadedOnce ? ('참가자 ' + RANK.total + '명') : (RANK.loading ? '불러오는 중…' : '참가자 -명'));
    var myRet = rankMyReturn();
    set('mlpRkMyRet', fmtPct(myRet), rankTone(myRet));
    var me = RANK.me;
    var rankTxt = (me && me.rank) ? (me.rank + '위 / ' + Math.max(RANK.total, me.rank) + '명') : (RANK.loadedOnce ? '미등록' : '-');
    set('mlpRkMyRank', rankTxt, null);
    set('mlpRkMyNick', rankNick(), null);
    var btn = document.getElementById('mlpRkRegBtn');
    var tc = tradeCount();
    if (btn) {
      btn.disabled = RANK.posting || tc < 1;
      btn.textContent = RANK.posting ? '반영 중…' : (tc < 1 ? '거래하면 자동 등록' : (me ? '🔄 지금 갱신' : '🔄 지금 등록'));
    }
    var stEl = document.getElementById('mlpRkStatus');
    if (stEl) {
      if (RANK.posting) stEl.textContent = '이번 주 성적을 랭킹에 반영하는 중…';
      else if (RANK.err) stEl.textContent = RANK.err;
      else if (me && me.rank) stEl.textContent = (me.nick || rankNick()) + ' · ' + (me.bestSymbol ? '주력 ' + me.bestSymbol + ' · ' : '') + '랭킹 반영됨 · 거래 후 자동 반영 (약 1분 주기)';
      else if (tc < 1) stEl.textContent = '첫 거래를 하면 자동으로 랭킹에 등록돼요 · 거래 후 자동 반영 (약 1분 주기)';
      else stEl.textContent = '거래 후 자동 반영 (약 1분 주기)';
    }
    var top = RANK.top || [];
    var top3 = top.filter(function (o) { return o.rank <= 3; });
    var rest = top.filter(function (o) { return o.rank > 3 && o.rank <= 10; });   /* v1.6.0 · 4~10위만 노출 */
    var pod = document.getElementById('mlpRkPodium');
    if (pod) {
      /* v1.6.0 · 참가자가 적어도 1·2·3위 포디움을 빈 자리표시자로 꽉 채운다(실제 D1 유저 데이터만 · 가짜 봇 없음) */
      var byRank = {};
      top3.forEach(function (o) { byRank[o.rank] = o; });
      var showPod = top.length > 0 || RANK.loadedOnce;
      pod.setAttribute('data-n', showPod ? '3' : '0');
      var podHtml = '';
      if (showPod) {
        for (var pr = 1; pr <= 3; pr++) podHtml += byRank[pr] ? rankPodHtml(byRank[pr], !!(me && me.rank === byRank[pr].rank)) : rankPodEmptyHtml(pr);
      }
      pod.innerHTML = podHtml;
    }
    var podHd = document.getElementById('mlpRkPodHd'), listHd = document.getElementById('mlpRkListHd');
    var showPod2 = top.length > 0 || RANK.loadedOnce;
    var showList = rest.length > 0;
    if (podHd) podHd.hidden = !showPod2;
    if (listHd) listHd.hidden = !showList;
    var listEl = document.getElementById('mlpRkList');
    if (listEl) {
      var html = rest.map(function (o) { return rankRowHtml(o, !!(me && me.rank === o.rank)); }).join('');
      if (me && me.rank > 10) html += '<div class="mlp-rk-split"><b>내 순위</b><span>TOP 10 밖</span></div>' + rankRowHtml(me, true);
      listEl.innerHTML = html;
    }
    var msgEl = document.getElementById('mlpRkMsg');
    if (msgEl) {
      var msg = '';
      if (RANK.loading && !RANK.loadedOnce) msg = '랭킹을 불러오는 중…';
      else if (RANK.err && !RANK.loadedOnce) msg = RANK.err + '\n잠시 후 🏆 랭킹 탭을 다시 열어 주세요.';
      else if (RANK.loadedOnce && top.length <= 3) msg = '👑 지금 바로 이번 주 첫 TOP 3에 도전해 보세요!';
      msgEl.hidden = !msg;
      msgEl.textContent = msg;
    }
    /* TOP 3 안의 '나'는 포디움에, 4~10위 '나'는 리스트에, 10위 밖 '나'는 리스트 끝에 별도 행으로 표시된다 */
  }
  function updateRankMeLive() {
    if (ui.tab !== 'rank') return;
    var el = document.getElementById('mlpRkMyRet');
    if (!el) return;
    var r = rankMyReturn();
    var txt = fmtPct(r);
    if (el.textContent !== txt) { el.textContent = txt; el.className = rankTone(r); }
  }
  function goNickSettings() {
    /* 닉네임 변경 → 모의투자 모달을 닫고 앱 설정 탭(전역 닉네임 카드)으로 이동 */
    closeModal();
    setTimeout(function () {
      try {
        var b = document.querySelector('#tabbar [data-nav="tools"], #pcNav [data-nav="tools"]');
        if (b && typeof b.click === 'function') b.click();
      } catch (_) {}
    }, 80);
  }

  /* ── 공유 카드 오버레이 — v4.12.38: '성적표(report)' · '차트 캡처(chart)' 2종 ── */
  function shareCanvasFor(kind) { return kind === 'chart' ? buildChartShareCanvas() : buildShareCanvas(); }
  function openShare(kind) {
    if (!els.share) return;
    ui.shareKind = kind === 'chart' ? 'chart' : 'report';
    var cv = shareCanvasFor(ui.shareKind);
    var prev = document.getElementById('mlpSharePrev');
    if (prev) {
      prev.width = 1080; prev.height = 1350;
      var pc = prev.getContext('2d');
      pc.clearRect(0, 0, 1080, 1350);
      pc.drawImage(cv, 0, 0);
    }
    var tt = document.getElementById('mlpShareTitle');
    if (tt) {
      if (ui.shareKind === 'chart') {
        var it = ui.tab === 'coin' ? SYM[ui.coinSymId] : SYM[ui.stockSymId];
        tt.textContent = '📷 ' + ((it && it.name) || '차트') + ' 차트 캡처';
      } else { tt.textContent = '📸 내 모의투자 성적표'; }
    }
    els.share.hidden = false;
    ui.shareOpen = true;
    var meta = document.getElementById('mlpShareMeta');
    if (meta) meta.textContent = '1080×1420 PNG · marketlive.kr · ' + ymdhm(Date.now());
  }
  function closeShare() {
    if (els.share) els.share.hidden = true;
    ui.shareOpen = false;
  }
  function saveSharePng() {
    var isChart = ui.shareKind === 'chart';
    var cv = shareCanvasFor(isChart ? 'chart' : 'report');
    var name = (isChart ? 'marketlive-paper-chart-' : 'marketlive-paper-trade-') + ymdCompact(Date.now()) + '.png';
    var dl = function (blob) {
      try {
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url; a.download = name; a.style.display = 'none';
        (document.body || document.documentElement).appendChild(a);
        a.click();
        setTimeout(function () { try { document.body.removeChild(a); URL.revokeObjectURL(url); } catch (_) {} }, 1200);
        toast(isChart ? '📸 차트 캡처 PNG를 저장했어요' : '📸 성적표 PNG를 저장했어요');
      } catch (_) { toast('저장에 실패했어요. 길게 눌러 이미지 저장을 해 보세요'); }
    };
    if (cv.toBlob) cv.toBlob(function (b) { if (b) dl(b); else { var a = document.createElement('a'); a.href = cv.toDataURL('image/png'); a.download = name; a.click(); } }, 'image/png');
    else { var a = document.createElement('a'); a.href = cv.toDataURL('image/png'); a.download = name; a.click(); }
  }

  /* ── v4.12.38 · ⛶ 전체화면 모달 토글 (100vw × 100dvh · 다시 누르기/Escape/뒤로가기로 복귀)
     · 뒤로가기는 app.js closeTopOverlay → MLPaperTrade.isFs()→setFs(false, true) 로 먼저 소비된다 */
  function setFs(on, fromPop) {
    on = !!on;
    if (!els.modal) return;
    ui.fs = on;
    els.modal.classList.toggle('mlp-fs', on);
    if (els.wrap) els.wrap.classList.toggle('mlp-fs', on);
    var fb = document.getElementById('mlpFs');
    if (fb) {
      fb.classList.toggle('on', on);
      fb.setAttribute('aria-pressed', on ? 'true' : 'false');
      fb.setAttribute('aria-label', on ? '전체화면 끄기' : '전체화면');
      fb.title = on ? '전체화면 끄기' : '전체화면';
    }
    /* v4.12.86 · 전체화면일 때만 차트 touch-action:none */
    try {
      ['stock', 'coin'].forEach(function (k) {
        var v = VIEWS[k]; if (!v) return;
        if (on && v._setLock) v._setLock(true);
        else if (!on && v._unlockIfIdle) v._unlockIfIdle();
      });
    } catch (_) {}
    try { if (ui.open) { VIEWS.stock && VIEWS.stock.scheduleRender(); VIEWS.coin && VIEWS.coin.scheduleRender(); } } catch (_) {}
    setTimeout(function () { try { window.dispatchEvent(new Event('resize')); } catch (_) {} }, 40);
  }
  function toggleFs() { setFs(!ui.fs); }
  function isFs() { return !!ui.fs; }

  /* ── v1.3.0 · 🔍 전 종목 검색 — 국장 data/krx.json 4,345종 · 코인 업비트 원화 307종 · 미장 Yahoo 검색 ── */
  var CHOSUNG_ARR = ['ㄱ','ㄲ','ㄴ','ㄷ','ㄸ','ㄹ','ㅁ','ㅂ','ㅃ','ㅅ','ㅆ','ㅇ','ㅈ','ㅉ','ㅊ','ㅋ','ㅌ','ㅍ','ㅎ'];
  function toChosung(s) {
    var out = '';
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i) - 0xAC00;
      if (c < 0 || c > 11171) { out += s.charAt(i); continue; }
      out += CHOSUNG_ARR[Math.floor(c / 588)];
    }
    return out;
  }
  function fmtVolWon(v) {
    if (!isFinite(v)) return '-';
    var a = Math.abs(v);
    if (a >= 1e12) return (v / 1e12).toFixed(1) + '조';
    if (a >= 1e8) return Math.round(v / 1e8).toLocaleString('ko-KR') + '억';
    if (a >= 1e4) return Math.round(v / 1e4).toLocaleString('ko-KR') + '만';
    return Math.round(v).toLocaleString('ko-KR');
  }
  function searchIdFor(kind, code) {
    if (kind === 'KR') { var ex = KR_BY_TK[code]; return ex ? ex.id : ('kr_' + code); }
    if (kind === 'US') { var ux = US_BY_TK[code]; return ux ? ux.id : ('us_' + code.replace(/[.\-]/g, '_')); }
    var cex = COIN_BY_SYM[code] || (UP2ID['KRW-' + code] ? SYM[UP2ID['KRW-' + code]] : null);
    return cex ? cex.id : ('c_' + code);
  }
  function ensureKrxList() {
    if (SEARCH.kr) return Promise.resolve(SEARCH.kr);
    if (SEARCH.krP) return SEARCH.krP;
    SEARCH.krP = fetch('data/krx.json', { cache: 'default' }).then(function (r) { return r.json(); }).then(function (arr) {
      SEARCH.kr = (Array.isArray(arr) ? arr : []).map(function (row) {
        return { code: String(row[0] || ''), name: String(row[1] || ''), ex: String(row[2] === 'KQ' ? 'KOSDAQ' : 'KOSPI') };
      }).filter(function (x) { return x.code && x.name; });
      SEARCH.krP = null;
      return SEARCH.kr;
    }).catch(function (e) { SEARCH.krP = null; throw e; });
    return SEARCH.krP;
  }
  function ensureCoinList(force) {
    if (!force && SEARCH.coins && Date.now() - SEARCH.coinsAt < 20000) return Promise.resolve(SEARCH.coins);
    if (SEARCH.coinsP) return SEARCH.coinsP;
    SEARCH.coinsP = fetchJson(CF_PROXY + '/coin/tickers?ex=upbit', 8000).then(function (j) {
      SEARCH.coins = (j && j.ok && Array.isArray(j.items)) ? j.items.slice() : [];
      SEARCH.coinsAt = Date.now(); SEARCH.coinsP = null;
      return SEARCH.coins;
    }).catch(function (e) { SEARCH.coinsP = null; throw e; });
    return SEARCH.coinsP;
  }
  function usSearchFetch(q) {
    var key = q.toLowerCase();
    var c = SEARCH.usCache[key];
    if (c && Date.now() - c.at < 300000) return Promise.resolve(c.items);
    var u = 'https://query1.finance.yahoo.com/v1/finance/search?q=' + encodeURIComponent(q) + '&quotesCount=15&newsCount=0&enableFuzzyQuery=false';
    return fetchJson(proxyUrl(u), 8000).then(function (j) {
      var arr = (j && j.quotes) || [];
      var items = [];
      arr.forEach(function (x) {
        if (!x || !x.symbol) return;
        var qt = String(x.quoteType || '');
        if (qt && !/^(EQUITY|ETF)$/i.test(qt)) return;
        items.push({ symbol: String(x.symbol).toUpperCase(), name: String(x.shortname || x.longname || x.symbol), ex: String(x.exchDisp || x.exchange || '') });
      });
      SEARCH.usCache[key] = { at: Date.now(), items: items };
      return items;
    });
  }
  function searchQuoteHtml(it) {
    if (!it) return '';
    var q = quotes[it.id];
    if (!q || !(q.p > 0)) return '';
    /* v4.12.54 · 검색 결과에도 기준 라벨 — 국장만 (NXT 프리 / KRX 정규장 / 전일 종가 …) */
    var tag = '';
    if (it.market === 'KR') { var ks = krSessInfo(q); tag = '<i class="mlp-sr-b" data-krsess="' + ks.key + '">' + esc(ks.badge) + '</i>'; }
    return '<span class="mlp-sr-pv"><b>' + esc(priceStr(it, q.p)) + '</b>' + tag + '<em class="' + toneCls(q.pc) + '">' + fmtPct(q.pc) + '</em></span>';
  }
  function srowHtml(kind, code, name, ex, subTxt, id, rightHtml) {
    return '<button type="button" class="mlp-srow" data-mlp-pick="' + esc(id) + '" data-mlp-k="' + kind + '" data-mlp-nm="' + esc(name) + '" data-mlp-tk="' + esc(code) + '" data-mlp-ex="' + esc(ex || '') + '">' +
      '<span class="mlp-sr-nm"><b>' + esc(name) + '</b><i>' + esc(subTxt || '') + '</i></span>' + (rightHtml || '') + '</button>';
  }
  function krFilter(list, qRaw) {
    var q = String(qRaw || '').trim().toLowerCase().replace(/\s+/g, '');
    if (!q) return [];
    var isCho = /^[ㄱ-ㅎ]+$/.test(q);
    var out = [];
    for (var i = 0; i < list.length; i++) {
      var r = list[i]; var nm = r.name.toLowerCase().replace(/\s+/g, ''); var code = r.code.toLowerCase();
      var score = -1;
      if (code === q) score = 0; else if (nm === q) score = 1;
      else if (nm.indexOf(q) === 0) score = 2; else if (code.indexOf(q) === 0) score = 3;
      else if (nm.indexOf(q) >= 0) score = 4; else if (isCho && toChosung(r.name).indexOf(q) >= 0) score = 5;
      if (score >= 0) out.push({ r: r, s: score });
    }
    out.sort(function (a, b) { return (a.s - b.s) || (a.r.name.length - b.r.name.length) || (a.r.name < b.r.name ? -1 : 1); });
    return out.slice(0, 60).map(function (x) { return x.r; });
  }
  function coinFilter(list, qRaw) {
    var q = String(qRaw || '').trim().toLowerCase().replace(/\s+/g, '');
    var isCho = /^[ㄱ-ㅎ]+$/.test(q);
    var out = [];
    for (var i = 0; i < list.length; i++) {
      var c = list[i]; var m = String(c.m || '').toUpperCase(); var ko = String(c.ko || ''); var en = String(c.en || '');
      if (!q || m.toLowerCase().indexOf(q) >= 0 || ko.toLowerCase().replace(/\s+/g, '').indexOf(q) >= 0 || en.toLowerCase().replace(/\s+/g, '').indexOf(q) >= 0 || (isCho && toChosung(ko).indexOf(q) >= 0)) out.push(c);
    }
    out.sort(function (a, b) { return (num(b.vol) || 0) - (num(a.vol) || 0); });
    return out;
  }
  function paintUs(qu, items) {
    if (SEARCH.mkt !== 'US') return;
    els.searchMeta.textContent = items.length ? (items.length + '개 찾음 · 종목을 탭하면 바로 차트로 이동') : '검색 결과가 없어요';
    if (!items.length) { els.searchList.innerHTML = '<div class="mlp-sempty">검색 결과가 없어요</div>'; return; }
    els.searchList.innerHTML = items.map(function (r) {
      var id = searchIdFor('US', r.symbol);
      return srowHtml('US', r.symbol, r.name, r.ex, r.symbol + (r.ex ? ' · ' + r.ex : ''), id, searchQuoteHtml(SYM[id]));
    }).join('');
  }
  function renderSearch() {
    if (!ui.searchOpen || !els.searchList) return;
    var mkt = SEARCH.mkt;
    var q = SEARCH.q[mkt] || '';
    var my = ++SEARCH.seq;
    if (els.searchInp) els.searchInp.placeholder = mkt === 'KR' ? '종목명 · 코드 · 초성 (예: ㅅㅅㅈㅈ)' : (mkt === 'US' ? '티커 · 영문명 (예: TSLA, Palantir)' : '코인명 · 심볼 (예: 비트, SOL)');
    if (mkt === 'KR') {
      if (!SEARCH.kr) {
        els.searchMeta.textContent = '국장 종목 목록 불러오는 중…';
        els.searchList.innerHTML = '<div class="mlp-sempty">불러오는 중…</div>';
        ensureKrxList().then(function () { if (my === SEARCH.seq) renderSearch(); }).catch(function () {
          if (my === SEARCH.seq) { els.searchMeta.textContent = '종목 목록을 불러오지 못했어요'; els.searchList.innerHTML = '<div class="mlp-sempty">잠시 뒤 다시 시도해 주세요</div>'; }
        });
        return;
      }
      var total = SEARCH.kr.length;
      var list = krFilter(SEARCH.kr, q);
      if (!String(q).trim()) {
        els.searchMeta.textContent = '국장 ' + total.toLocaleString('ko-KR') + '종 · 종목명·코드·초성으로 검색하세요';
        els.searchList.innerHTML = '<div class="mlp-sempty">🔍 예: 삼성전자 · 005930 · ㅅㅅㅈㅈ<br>찾으면 바로 실시간 시세로 사고팔 수 있어요</div>';
        return;
      }
      els.searchMeta.textContent = list.length ? (list.length + '개 찾음 · 종목을 탭하면 바로 차트로 이동') : '검색 결과가 없어요';
      if (!list.length) { els.searchList.innerHTML = '<div class="mlp-sempty">검색 결과가 없어요</div>'; return; }
      els.searchList.innerHTML = list.map(function (r) {
        var id = searchIdFor('KR', r.code);
        return srowHtml('KR', r.code, r.name, r.ex, r.code + ' · ' + r.ex, id, searchQuoteHtml(SYM[id]));
      }).join('');
      return;
    }
    if (mkt === 'COIN') {
      if (!SEARCH.coins) {
        els.searchMeta.textContent = '업비트 원화마켓 목록 불러오는 중…';
        els.searchList.innerHTML = '<div class="mlp-sempty">불러오는 중…</div>';
        ensureCoinList().then(function () { if (my === SEARCH.seq) renderSearch(); }).catch(function () {
          if (my === SEARCH.seq) { els.searchMeta.textContent = '코인 목록을 불러오지 못했어요'; els.searchList.innerHTML = '<div class="mlp-sempty">잠시 뒤 다시 시도해 주세요</div>'; }
        });
        return;
      }
      var all = SEARCH.coins;
      var cl = coinFilter(all, q).slice(0, 60);
      els.searchMeta.textContent = String(q).trim() ? (cl.length ? (cl.length + '개 찾음 · 업비트 원화마켓') : '검색 결과가 없어요') : ('업비트 원화마켓 ' + all.length + '종 · 거래대금순');
      if (!cl.length) { els.searchList.innerHTML = '<div class="mlp-sempty">검색 결과가 없어요</div>'; return; }
      els.searchList.innerHTML = cl.map(function (c) {
        var sym = String(c.m || '').toUpperCase();
        var id = searchIdFor('COIN', sym);
        var nm = String(c.ko || c.en || sym);
        var sub = sym + (c.en && c.ko && c.en !== c.ko ? ' · ' + c.en : '') + ' · ' + fmtVolWon(num(c.vol));
        var qq = quotes[id];
        var right = (qq && qq.p > 0) ? searchQuoteHtml(SYM[id])
          : '<span class="mlp-sr-pv"><b>' + fmtWon(num(c.p)) + '</b><em class="' + toneCls(num(c.pc)) + '">' + fmtPct(num(c.pc)) + '</em></span>';
        return srowHtml('COIN', sym, nm, '', sub, id, right);
      }).join('');
      return;
    }
    /* US */
    var qu = String(q || '').trim();
    if (qu.length < 1) {
      els.searchMeta.textContent = '미장 · 티커·영문명으로 검색 (예: TSLA, Palantir)';
      els.searchList.innerHTML = '<div class="mlp-sempty">🔍 티커(TSLA)나 영문 회사명으로 검색하세요<br>탭하면 바로 $ 시세·차트로 매매할 수 있어요</div>';
      return;
    }
    var cached = SEARCH.usCache[qu.toLowerCase()];
    if (cached && Date.now() - cached.at < 300000) { paintUs(qu, cached.items); return; }
    els.searchMeta.textContent = '미장 종목 검색 중…';
    els.searchList.innerHTML = '<div class="mlp-sempty">검색 중…</div>';
    usSearchFetch(qu).then(function (items) {
      if (my !== SEARCH.seq || SEARCH.mkt !== 'US' || SEARCH.q.US !== q) return;
      paintUs(qu, items);
    }).catch(function () {
      if (my !== SEARCH.seq) return;
      els.searchMeta.textContent = '검색에 실패했어요 · 잠시 뒤 다시 시도해 주세요';
      els.searchList.innerHTML = '<div class="mlp-sempty">네트워크 오류이거나 결과가 없어요</div>';
    });
  }
  function setSearchMkt(mkt) {
    SEARCH.mkt = mkt === 'COIN' ? 'COIN' : (mkt === 'US' ? 'US' : 'KR');
    if (els.search) els.search.querySelectorAll('[data-mlp-smkt]').forEach(function (b) {
      var on = b.getAttribute('data-mlp-smkt') === SEARCH.mkt;
      b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    if (els.searchInp) els.searchInp.value = SEARCH.q[SEARCH.mkt] || '';
    renderSearch();
  }
  function openSearch(mkt) {
    if (!els.search) return;
    ui.searchOpen = true;
    els.search.hidden = false;
    setSearchMkt(mkt);
    setTimeout(function () { try { els.searchInp.focus(); } catch (_) {} }, 30);
  }
  function closeSearch() {
    if (!ui.searchOpen) return;
    ui.searchOpen = false;
    if (els.search) els.search.hidden = true;
    clearTimeout(SEARCH.timer); SEARCH.timer = 0;
  }
  function pickSearchResult(el) {
    var id = el.getAttribute('data-mlp-pick'); if (!id) return;
    var k = el.getAttribute('data-mlp-k') || 'KR';
    var nm = el.getAttribute('data-mlp-nm') || id, tk = el.getAttribute('data-mlp-tk') || '', ex = el.getAttribute('data-mlp-ex') || '';
    if (!SYM[id]) {
      if (k === 'COIN') {
        var tt = (SEARCH.coins || []).filter(function (x) { return String(x.m || '').toUpperCase() === tk.toUpperCase(); })[0] || {};
        var p = num(tt.p), pv = num(tt.prev);
        ensureSym({ id: id, kind: 'coin', market: 'COIN', name: nm, tk: tk, bsym: '', dp: coinDp(p || 0), fb: p || 0, fbPrev: pv || 0, dyn: true, ex: ex });
        if (p > 0) applyQuote(SYM[id], p, pv, num(tt.pc), Date.now(), '업비트', true, '24H');
      } else if (k === 'US') {
        ensureSym({ id: id, kind: 'stock', market: 'US', name: nm, tk: tk, dp: 2, fb: 0, fbPrev: 0, dyn: true, ex: ex });
      } else {
        ensureSym({ id: id, kind: 'stock', market: 'KR', name: nm, tk: tk, dp: 0, fb: 0, fbPrev: 0, dyn: true, ex: ex });
      }
    }
    closeSearch();
    jumpToSymbol(id);
    try { els.body.scrollTop = 0; } catch (_) {}
  }

  /* ── v4.12.52 · [교차 | 격리] 모드 전환 + ? 도움말 ── */
  function syncModeUI() {
    if (!els.modal) return;
    var m = ui.marginMode === 'isolated' ? 'isolated' : 'cross';
    $$('[data-mlp-mode]', els.modal).forEach(function (b) {
      var on = b.getAttribute('data-mlp-mode') === m;
      b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    if (els.modeNote) els.modeNote.textContent = m === 'cross' ? '통장 전체가 같이 버팀 · 기본' : '봉투 따로 떼어 두기';
  }
  function setMarginMode(m, silent) {
    m = m === 'isolated' ? 'isolated' : 'cross';
    var changed = ui.marginMode !== m;
    ui.marginMode = m;
    syncModeUI();
    updateOrderPanel();
    if (!silent && changed) toast(m === 'cross' ? '⚖️ 교차 모드 · 내 계좌 전체가 같이 담보' : '⚖️ 격리 모드 · 그 주문에 넣은 돈만 담보');
    return ui.marginMode;
  }
  function openModeHelp() {
    if (!els.modeHelp) return;
    try { if (ui.searchOpen) closeSearch(); if (ui.shareOpen) closeShare(); } catch (_) {}
    els.modeHelp.hidden = false; ui.helpOpen = true;
    try { if (els.toast) els.toast.classList.remove('on'); } catch (_) {}
    try { els.modeHelp.scrollTop = 0; } catch (_) {}
  }
  function closeModeHelp() {
    if (els.modeHelp) els.modeHelp.hidden = true;
    ui.helpOpen = false;
  }

  /* ── 이벤트 바인딩 ── */
  function bindModalEvents() {
    els.modal.addEventListener('click', function (ev) {
      var t = ev.target && ev.target.closest ? ev.target.closest('button') : null;
      if (t) {
        var id = t.id;
        if (id === 'mlpClose') { closeModal(); return; }
        if (id === 'mlpFs') { toggleFs(); return; }
        if (id === 'mlpCap') { if (ui.tab === 'acct') openShare('report'); else openShare('chart'); return; }
        if (id === 'mlpShareClose') { closeShare(); return; }
        if (id === 'mlpModeHelpBtn') { openModeHelp(); return; }
        if (id === 'mlpModeHelpClose' || id === 'mlpModeHelpOk') { closeModeHelp(); return; }
        if (id === 'mlpShareSave') { saveSharePng(); return; }
        if (id === 'mlpShareBtn') { openShare('report'); return; }
        if (id === 'mlpStockSearch') { openSearch(ui.stockMarket === 'US' ? 'US' : 'KR'); return; }
        if (id === 'mlpCoinSearch') { openSearch('COIN'); return; }
        if (id === 'mlpStockCrossBtn') { applyCrossBtn('stock'); return; }
        if (id === 'mlpCoinCrossBtn') { applyCrossBtn('coin'); return; }
        if (id === 'mlpSearchClose') { closeSearch(); return; }
        if (id === 'mlpRefillBtn' || id === 'mlpTopRefill') { tryRefill(); if (ui.tab === 'acct') renderAccount(); scheduleUiRefresh(true); return; }
        if (id === 'mlpRkRegBtn') { rankPost(false); return; }          /* v1.5.0 · 🏆 랭킹 등록·갱신 */
        if (id === 'mlpRkNickBtn') { goNickSettings(); return; }        /* ✏️ 닉네임 변경 → 설정 탭 */
        if (id === 'mlpStockBuy') { doStockBuy(); return; }
        if (id === 'mlpStockSell') { doStockSell(); return; }
        if (id === 'mlpCoinLong') { doCoinOpen('long'); return; }
        if (id === 'mlpCoinShort') { doCoinOpen('short'); return; }
        var ot = t.getAttribute('data-mlp-ot'); if (ot) { var og = t.closest('[data-mlp-otype]'); setOrderType(og ? og.getAttribute('data-mlp-otype') : 'stock', ot); return; }
        var qp = t.getAttribute('data-mlp-qp'); if (qp !== null) { var qg = t.closest('[data-mlp-qkind]'); applyLimitQuick(qg ? qg.getAttribute('data-mlp-qkind') : 'stock', qp); return; }
        var idxt = t.getAttribute('data-mlp-idxtoggle'); if (idxt) { toggleIndOpen(idxt); return; }
        var cn = t.getAttribute('data-mlp-cancel'); if (cn) { cancelPending(cn); return; }
        var htab = t.getAttribute('data-mlp-htab'); if (htab) { setTab(htab); return; }
        var hj = t.getAttribute('data-mlp-hjump'); if (hj) { jumpToSymbol(hj); return; }
        var tab = t.getAttribute('data-mlp-tab'); if (tab) { setTab(tab); return; }
        var mkt = t.getAttribute('data-mlp-mkt'); if (mkt) { setStockMarket(mkt); return; }
        var sym = t.getAttribute('data-mlp-sym'); if (sym) { if (SYM[sym].kind === 'coin') selectCoin(sym); else selectStock(sym); return; }
        var tf = t.getAttribute('data-mlp-tf'); if (tf) { setTimeframe(tf); return; }
        var ind = t.getAttribute('data-mlp-ind'); if (ind) { toggleIndicator(ind); return; }
        var tool = t.getAttribute('data-mlp-tool'); if (tool) { setTool(tool); return; }
        if (t.hasAttribute('data-mlp-undo')) { var av = activeView(); if (av) undoDrawing(av); return; }
        if (t.hasAttribute('data-mlp-clear')) { var av2 = activeView(); if (av2) clearDrawings(av2); return; }
        var w = t.getAttribute('data-mlp-weight'); if (w) { var wh = t.closest('[data-mlp-weights]'); setWeight(Number(w), wh ? wh.getAttribute('data-mlp-weights') : null); return; }
        var lev = t.getAttribute('data-mlp-lev'); if (lev) { setLev(Number(lev)); return; }
        var md = t.getAttribute('data-mlp-mode'); if (md) { setMarginMode(md); return; }
        var lc = t.getAttribute('data-mlp-levchg'); if (lc) { var rlc = changeCoinLev(lc, Number(t.getAttribute('data-mlp-levnew'))); if (rlc && rlc.msg) toast(rlc.msg); return; }
        var cp = t.getAttribute('data-mlp-close'); if (cp) { ev.stopPropagation(); closePositionByPid(cp); return; }
        var smk = t.getAttribute('data-mlp-smkt'); if (smk) { if (smk !== SEARCH.mkt) setSearchMkt(smk); return; }
        var pk = t.getAttribute('data-mlp-pick'); if (pk) { pickSearchResult(t); return; }
      }
      if (ev.target && ev.target.id === 'mlpModeHelp') { closeModeHelp(); return; }
      var row = ev.target && ev.target.closest ? ev.target.closest('[data-mlp-jump]') : null;
      if (row) jumpToSymbol(row.getAttribute('data-mlp-jump'));
    });
    els.modal.addEventListener('input', function (ev) {
      var t = ev.target;
      if (t && (t.id === 'mlpStockLimit' || t.id === 'mlpCoinLimit')) updateOrderPanel();
      if (t && t.id === 'mlpSearchInp') {
        SEARCH.q[SEARCH.mkt] = t.value || '';
        clearTimeout(SEARCH.timer);
        SEARCH.timer = setTimeout(function () { SEARCH.timer = 0; renderSearch(); }, SEARCH.mkt === 'US' ? 320 : 90);
      }
    });
    els.backdrop.addEventListener('click', function () { closeModal(); });
    /* v1.5.0 · 전역 닉네임 변경 시 랭킹 내 닉네임 즉시 반영 */
    window.addEventListener('ml:nick-changed', function () { try { if (ui.open && ui.tab === 'rank') renderRank(); try { rankMaybeAuto({ cooldownMs: 60000 }); } catch (_) {} } catch (_) {} });
    document.addEventListener('keydown', function (ev) {
      if (!ui.open) return;
      if (ev.key === 'Escape' || ev.key === 'Esc') {
        if (ui.helpOpen) { closeModeHelp(); return; }
        if (ui.searchOpen) { closeSearch(); return; }
        if (ui.shareOpen) { closeShare(); return; }
        if (ui.fs) { setFs(false); return; }
        closeModal();
      }
    });
    window.addEventListener('resize', function () {
      if (!ui.open) return;
      if (VIEWS.stock) VIEWS.stock.scheduleRender();
      if (VIEWS.coin) VIEWS.coin.scheduleRender();
      if (ui.tab === 'acct') drawEquityCurve(document.getElementById('mlpCurveCv'), acc.snapshots);
    });
    /* v4.12.38 · 뒤로가기(popstate) 시 전체화면 → 일반 모달로 복귀 */
    window.addEventListener('popstate', function () {
      if (!ui.open) return;
      if (ui.fs) setFs(false, true);
    });
  }

  /* ── 모달 열기 / 닫기 ── */
  function openModal() {
    buildDom();
    els.backdrop.hidden = false; els.wrap.hidden = false;
    requestAnimationFrame(function () {
      els.backdrop.classList.add('on');
      els.modal.classList.add('on');
      try { els.modal.focus({ preventScroll: true }); } catch (_) {}
    });
    ui.open = true; ui.shareOpen = false; els.share.hidden = true;
    ui.searchOpen = false; if (els.search) els.search.hidden = true;
    /* v1.6.0 · 열 때는 지표·도구 툴바 접힘(타임프레임 1줄만 보이게) */
    ui.indOpen = { stock: false, coin: false };
    /* v1.4.0 · 열 때는 항상 본문 맨 위 + 십자가 초기화 */
    if (els.body) els.body.scrollTop = 0;
    try { if (VIEWS.stock) { VIEWS.stock.hover = null; VIEWS.stock.crossTip = null; } if (VIEWS.coin) { VIEWS.coin.hover = null; VIEWS.coin.crossTip = null; } } catch (_) {}
    /* v4.12.38 · 열 때는 항상 일반 모달로 시작 */
    if (ui.fs) setFs(false, true);
    try { document.documentElement.classList.add('mlp-open'); } catch (_) {}
    renderWeightButtons(); renderLevButtons();
    renderOrderTypeUI('stock'); renderOrderTypeUI('coin');
    syncModeUI();
    /* 현재 탭/종목 초기화 */
    if (!VIEWS.stock._ready) selectStock(ui.stockMarket === 'US' ? (ui.lastStock.US || 'nvda') : (ui.lastStock.KR || 'samsung'), true);
    setTab(ui.tab);
    try { updateIndToggle(VIEWS.stock); updateIndToggle(VIEWS.coin); } catch (_) {}
    startFeeds();
    scheduleUiRefresh(true); updateLiveBadges();
    return window.MLPaperTrade;
  }
  function closeModal() {
    if (!ui.open) return;
    ui.open = false;
    try { closeModeHelp(); } catch (_) {}
    try { closeSearch(); } catch (_) {}
    try { if (ui.fs) setFs(false, true); } catch (_) {}
    stopFeeds(); stopRealtime();
    try { document.documentElement.classList.remove('mlp-open'); } catch (_) {}
    if (els.modal) els.modal.classList.remove('on');
    if (els.backdrop) els.backdrop.classList.remove('on');
    setTimeout(function () { if (!ui.open && els.wrap) { els.wrap.hidden = true; els.backdrop.hidden = true; } }, 340);
  }

  /* ────────────────────────────────────────────────────────────────
     7) 성적표 공유 카드 PNG (1080×1350 · marketlive.kr)
     ──────────────────────────────────────────────────────────────── */
  function toneCol(v) { return v > 0 ? '#f6465d' : (v < 0 ? '#3d8bff' : '#c7d0e2'); }
  function fitFont(g, text, weight, size, maxW) {
    var s = size;
    g.font = weight + ' ' + s + 'px ' + FONT;
    var w = g.measureText(text).width;
    while (w > maxW && s > 10) { s -= 1; g.font = weight + ' ' + s + 'px ' + FONT; w = g.measureText(text).width; }
    return s;
  }
  function drawBrandMark(g, cx, cy, r) {
    g.save();
    g.strokeStyle = '#e8b43e'; g.lineWidth = Math.max(2, r * 0.16);
    g.beginPath(); g.arc(cx, cy, r * 0.7, 0, TAU); g.stroke();
    g.fillStyle = '#ffe7b0'; g.beginPath(); g.arc(cx, cy, r * 0.24, 0, TAU); g.fill();
    g.strokeStyle = 'rgba(232,180,62,.6)'; g.lineWidth = Math.max(1.5, r * 0.1);
    g.beginPath(); g.arc(cx, cy, r * 1.04, -0.62, 0.62); g.stroke();
    g.beginPath(); g.arc(cx, cy, r * 1.04, Math.PI - 0.62, Math.PI + 0.62); g.stroke();
    g.restore();
  }
  function drawShareCurve(g, snaps, x, y, w, h) {
    if (!snaps || snaps.length < 2) {
      g.save(); g.strokeStyle = 'rgba(232,180,62,.4)'; g.setLineDash([8, 8]); g.lineWidth = 2;
      g.beginPath(); g.moveTo(x, y + h / 2); g.lineTo(x + w, y + h / 2); g.stroke(); g.restore();
      g.fillStyle = '#7f8ca3'; g.font = '700 18px ' + FONT; g.textAlign = 'center';
      g.fillText('거래하면 여기에 수익 곡선이 그려져요', x + w / 2, y + h / 2 - 18);
      return;
    }
    var vals = snaps.map(function (s) { return s.v; });
    var min = Math.min.apply(null, vals.concat([SEED])), max = Math.max.apply(null, vals.concat([SEED]));
    if (max - min < 1) { max += 1; min -= 1; }
    var pad = (max - min) * 0.12; min -= pad; max += pad;
    var yOf = function (v) { return y + (max - v) / (max - min) * h; };
    var xOf = function (i) { return x + i / (snaps.length - 1) * w; };
    g.save(); g.strokeStyle = 'rgba(255,255,255,.16)'; g.setLineDash([6, 6]); g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(x, yOf(SEED)); g.lineTo(x + w, yOf(SEED)); g.stroke(); g.restore();
    var grd = g.createLinearGradient(0, y, 0, y + h);
    grd.addColorStop(0, 'rgba(232,180,62,.3)'); grd.addColorStop(1, 'rgba(232,180,62,0)');
    g.beginPath(); g.moveTo(xOf(0), yOf(snaps[0].v));
    for (var i = 1; i < snaps.length; i++) g.lineTo(xOf(i), yOf(snaps[i].v));
    g.lineTo(x + w, y + h); g.lineTo(x, y + h); g.closePath(); g.fillStyle = grd; g.fill();
    g.beginPath(); g.moveTo(xOf(0), yOf(snaps[0].v));
    for (var j = 1; j < snaps.length; j++) g.lineTo(xOf(j), yOf(snaps[j].v));
    g.strokeStyle = '#e8b43e'; g.lineWidth = 4; g.lineJoin = 'round'; g.stroke();
    g.fillStyle = '#ffe7b0'; g.beginPath(); g.arc(xOf(snaps.length - 1), yOf(snaps[snaps.length - 1].v), 7, 0, TAU); g.fill();
  }

  /* ── v4.12.38 · 📷 차트 캡처 공유 카드(1080×1420 · v4.12.45 하단 검색 한 줄) — 현재 주식/코인 차트 탭 화면(종목명·현재가·캔들/지표·보유 손익·닉네임·marketlive.kr) ── */
  function buildChartShareCanvas() {
    var W = 1080, H = 1420;   /* v4.12.45 · 1350 → 1420(하단 검색 한 줄 여백 +70) */
    var cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    var g = cv.getContext('2d');
    syncCrossLiq();
    var isCoin = ui.tab === 'coin';
    var view = isCoin ? VIEWS.coin : VIEWS.stock;
    var item = SYM[isCoin ? ui.coinSymId : ui.stockSymId] || (isCoin ? COINS[0] : STOCK_KR[0]);
    var q = quotes[item.id] || { p: 0, prev: 0, pc: 0, src: '', mst: '', live: false };
    var now = Date.now();
    var s = totalSummary();

    var bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#0c1630'); bg.addColorStop(0.45, '#080e1c'); bg.addColorStop(1, '#04070d');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    var rg = g.createRadialGradient(W * 0.5, -40, 0, W * 0.5, -40, 760);
    rg.addColorStop(0, 'rgba(232,180,62,.26)'); rg.addColorStop(1, 'rgba(232,180,62,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, 780);
    g.save(); g.strokeStyle = 'rgba(232,180,62,.06)'; g.lineWidth = 2;
    for (var rr = 0; rr < 4; rr++) { g.beginPath(); g.arc(W - 70, H - 170, 120 + rr * 70, 0, TAU); g.stroke(); }
    g.restore();
    g.strokeStyle = 'rgba(232,180,62,.7)'; g.lineWidth = 3; roundRect(g, 26, 26, W - 52, H - 52, 40); g.stroke();
    g.strokeStyle = 'rgba(232,180,62,.22)'; g.lineWidth = 1.5; roundRect(g, 40, 40, W - 80, H - 80, 30); g.stroke();

    var x0 = 72, x1 = W - 72, innerW = x1 - x0;
    g.textBaseline = 'middle';
    /* 헤더 */
    drawBrandMark(g, x0 + 26, 104, 24);
    g.textAlign = 'left';
    g.fillStyle = '#ffe7b0'; g.font = '900 32px ' + FONT; g.fillText('마켓라이브', x0 + 66, 94);
    var nick = mLNick();
    var sub = (nick ? nick + '의 ' : '') + '모의투자 차트 캡처';
    g.fillStyle = '#93a0b8'; g.font = '700 20px ' + FONT;
    fitFont(g, sub, 700, 20, x1 - (x0 + 66) - 235);
    g.fillText(sub, x0 + 66, 124);
    g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '700 19px ' + FONT; g.fillText(ymdhm(now) + ' KST', x1, 108);
    g.strokeStyle = 'rgba(255,255,255,.10)'; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, 162); g.lineTo(x1, 162); g.stroke();

    /* 종목 헤더 */
    var mktLabel = isCoin ? '코인 · 업비트 KRW' : (item.market === 'US' ? '미장 · ' + (item.ex || 'US') : '국장 · ' + (item.ex || 'KRX'));
    g.textAlign = 'left'; g.fillStyle = 'rgba(232,180,62,.16)'; g.font = '800 17px ' + FONT;
    var mw = g.measureText(mktLabel).width + 26;
    roundRect(g, x0, 184, mw, 34, 17); g.fill();
    g.fillStyle = '#ffe7b0'; g.fillText(mktLabel, x0 + 13, 202);
    fitFont(g, item.name, 900, 46, innerW - 330);
    g.fillStyle = '#ffffff'; g.fillText(item.name, x0, 256);
    var tfLabel = (TIMEFRAMES.filter(function (t) { return t.k === (view && view.tf); })[0] || { label: '1분' }).label;
    var codeTxt = isCoin ? (item.tk + ' · 업비트') : (item.tk + ' · ' + (item.ex || (item.market === 'US' ? 'US' : 'KRX')));
    var srcTxt = (view && view.src) || (q.src ? q.src : '');
    var metaLine = codeTxt + ' · ' + tfLabel + '봉' + (srcTxt ? ' · ' + (srcTxt.indexOf(tfLabel) >= 0 ? srcTxt.replace(new RegExp('\\s*·\\s*' + tfLabel + '\\s*$'), '') : srcTxt) : '');
    fitFont(g, metaLine, 700, 19, innerW - 330);
    g.fillStyle = '#93a0b8'; g.fillText(metaLine, x0, 298);
    g.textAlign = 'right';
    fitFont(g, priceStr(item, q.p), 900, 58, 360);
    g.fillStyle = '#fff3d6'; g.fillText(priceStr(item, q.p), x1, 242);
    var pc = num(q.pc);
    g.font = '900 28px ' + FONT; g.fillStyle = toneCol(pc); g.fillText(fmtPct(pc), x1, 298);

    /* 캔들 차트 패널 */
    var cx0 = x0, cy0 = 336, cw = innerW, ch = 548;
    g.fillStyle = 'rgba(255,255,255,.045)'; roundRect(g, cx0, cy0, cw, ch, 26); g.fill();
    g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1.5; roundRect(g, cx0, cy0, cw, ch, 26); g.stroke();
    var all = (view && view.candles) ? view.candles.filter(function (c) { return c && c.c > 0 && isFinite(c.t); }) : [];
    var N = Math.min(64, all.length);
    var sl = N ? all.slice(all.length - N) : [];
    g.textAlign = 'left'; g.fillStyle = '#fff3d6'; g.font = '850 21px ' + FONT;
    g.fillText('캔들 차트', cx0 + 24, cy0 + 30);
    g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '700 17px ' + FONT;
    g.fillText(tfLabel + '봉 ' + N + '개' + (view && view.demo ? ' · 데모' : ''), cx0 + cw - 24, cy0 + 30);
    var pL = cx0 + 24, pR = cx0 + cw - 82, pT = cy0 + 66, pB = cy0 + ch - 150;
    var vT = pB + 24, vB = cy0 + ch - 24;
    if (!sl.length) {
      g.textAlign = 'center'; g.fillStyle = '#7f8ca3'; g.font = '700 21px ' + FONT;
      g.fillText('차트 데이터를 불러오는 중이에요', cx0 + cw / 2, cy0 + ch / 2 + 20);
    } else {
      var lo = Infinity, hi = -Infinity, vmax = 0;
      for (var i = 0; i < sl.length; i++) { var c = sl[i]; if (c.l < lo) lo = c.l; if (c.h > hi) hi = c.h; if ((c.v || 0) > vmax) vmax = c.v || 0; }
      if (!(hi > lo)) hi = lo + Math.max(1, lo * 0.01);
      var padP = (hi - lo) * 0.07; lo -= padP; hi += padP;
      var yP = function (p) { return pT + (hi - p) / (hi - lo) * (pB - pT); };
      var ind = computeIndicators(sl);
      g.font = '700 16px ' + FONT;
      for (var gI = 0; gI <= 4; gI++) {
        var gy = pT + gI * (pB - pT) / 4, gp = hi - gI * (hi - lo) / 4;
        g.strokeStyle = 'rgba(255,255,255,.07)'; g.lineWidth = 1.5;
        g.beginPath(); g.moveTo(pL, gy); g.lineTo(pR, gy); g.stroke();
        g.textAlign = 'left'; g.fillStyle = '#7f8ca3'; g.fillText(axisStr(item, gp), pR + 10, gy);
      }
      var vmaxS = vmax > 0 ? vmax : 1;
      var step = (pR - pL) / sl.length;
      var bw = Math.max(3, Math.min(11, step * 0.62));
      for (var vi = 0; vi < sl.length; vi++) {
        var vc = sl[vi], vh = Math.max(0, ((vc.v || 0) / vmaxS) * (vB - vT)), xC = pL + step * (vi + 0.5);
        g.fillStyle = vc.c >= vc.o ? 'rgba(246,70,93,.5)' : 'rgba(61,139,255,.5)';
        g.fillRect(xC - bw / 2, vB - vh, bw, vh);
      }
      function drawLine(arr, color) {
        g.save(); g.strokeStyle = color; g.lineWidth = 2.6; g.lineJoin = 'round'; g.lineCap = 'round';
        g.beginPath(); var started = false;
        for (var k = 0; k < sl.length; k++) {
          var v = arr[k]; if (!isFinite(v) || v <= 0) continue;
          var xL = pL + step * (k + 0.5), yL = yP(v);
          if (!started) { g.moveTo(xL, yL); started = true; } else g.lineTo(xL, yL);
        }
        g.stroke(); g.restore();
      }
      drawLine(ind.ma5, '#e8b43e'); drawLine(ind.ma20, '#7cc4ff');
      for (var ci = 0; ci < sl.length; ci++) {
        var b = sl[ci], xK = pL + step * (ci + 0.5);
        var clr = b.c >= b.o ? COL.up : COL.down;
        var yO = yP(b.o), yC = yP(b.c), yH = yP(b.h), yL = yP(b.l);
        g.strokeStyle = clr; g.lineWidth = 2; g.beginPath(); g.moveTo(xK, yH); g.lineTo(xK, yL); g.stroke();
        g.fillStyle = clr;
        var top = Math.min(yO, yC), bh = Math.max(2, Math.abs(yC - yO));
        g.fillRect(xK - bw / 2, top, bw, bh);
      }
      g.textAlign = 'left'; g.font = '700 16px ' + FONT;
      g.fillStyle = '#e8b43e'; g.fillText('● MA5', cx0 + 110, cy0 + 30);
      g.fillStyle = '#7cc4ff'; g.fillText('● MA20', cx0 + 182, cy0 + 30);
      g.fillStyle = '#8e9bb0'; g.fillText('거래량', pL + 2, vT - 12);
    }

    /* 이 종목 내 보유 손익 패널 */
    var hy = 908, hh = 148;
    g.fillStyle = 'rgba(255,255,255,.045)'; roundRect(g, x0, hy, innerW, hh, 24); g.fill();
    g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1.5; roundRect(g, x0, hy, innerW, hh, 24); g.stroke();
    var mine = acc.positions.filter(function (p) { return p.symId === item.id && (isCoin ? p.kind === 'coin' : p.kind === 'stock'); });
    var myPnl = 0, myCost = 0;
    mine.forEach(function (p) { myPnl += posPnl(p); myCost += posCost(p); });
    g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '750 20px ' + FONT; g.fillText('이 종목 보유 손익', x0 + 24, hy + 30);
    var myPct = myCost > 0 ? (myPnl / myCost * 100) : NaN;
    g.textAlign = 'right'; g.font = '900 26px ' + FONT; g.fillStyle = mine.length ? toneCol(myPnl) : '#7f8ca3';
    g.fillText(mine.length ? (fmtSignedWon(myPnl) + '  ' + (isFinite(myPct) ? '(' + fmtPct(myPct, 2) + ')' : '')) : '보유 없음', x1 - 24, hy + 30);
    if (!mine.length) {
      g.textAlign = 'left'; g.fillStyle = '#7f8ca3'; g.font = '700 20px ' + FONT;
      g.fillText('이 종목은 아직 보유하지 않았어요 — 모의투자로 연습 중!', x0 + 24, hy + 82);
    } else {
      var rowsShown = mine.slice(0, 3);
      for (var mi = 0; mi < rowsShown.length; mi++) {
        var pp = rowsShown[mi], ry = hy + 56 + mi * 30;
        g.textAlign = 'left'; g.fillStyle = '#eef2f9'; g.font = '800 18px ' + FONT;
        var tag = pp.kind === 'coin' ? ((pp.side === 'long' ? '롱' : '숏') + ' ' + pp.leverage + '× [' + modeLabel(posMode(pp)) + '] · 수량 ' + fmtQty(pp.qty)) : ('현물 1× · ' + fmtQty(pp.qty) + '주');
        g.fillText(tag + ' · 평단 ' + priceStr(item, pp.entry), x0 + 24, ry);
        g.textAlign = 'right'; g.fillStyle = toneCol(posPnl(pp)); g.font = '850 18px ' + FONT;
        g.fillText(fmtPct(posPnlPct(pp)) + '  ' + fmtSignedWon(posPnl(pp)), x1 - 24, ry);
      }
    }

    /* 내 계좌 요약 3칸 */
    var sy = 1076, sh = 86;
    var cards = [['내 총 평가자산', fmtWon(s.total), '#fff3d6'], ['총 수익률', fmtPct(s.retPct), toneCol(s.retPct)], ['보유 종목', acc.positions.length + '개', '#fff3d6']];
    var cw3 = (innerW - 24) / 3;
    for (var k = 0; k < 3; k++) {
      var sx = x0 + k * (cw3 + 12);
      g.fillStyle = 'rgba(255,255,255,.045)'; roundRect(g, sx, sy, cw3, sh, 18); g.fill();
      g.strokeStyle = 'rgba(255,255,255,.07)'; g.lineWidth = 1.5; roundRect(g, sx, sy, cw3, sh, 18); g.stroke();
      g.textAlign = 'center'; g.fillStyle = '#8e9bb0'; g.font = '700 16px ' + FONT; g.fillText(cards[k][0], sx + cw3 / 2, sy + 22);
      fitFont(g, cards[k][1], 850, 24, cw3 - 16); g.fillStyle = cards[k][2]; g.fillText(cards[k][1], sx + cw3 / 2, sy + 56);
    }

    /* 푸터 */
    g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x0, 1236); g.lineTo(x1, 1236); g.stroke();
    g.textAlign = 'center'; g.fillStyle = '#8e9bb0'; g.font = '750 20px ' + FONT;
    g.fillText('🎮 재미용 가상 머니 · 현금화 불가 · 투자 권유 아님', W / 2, 1268);
    g.fillStyle = '#e8b43e'; g.font = '900 30px ' + FONT;
    g.fillText('marketlive.kr', W / 2, 1322);
    /* v4.12.45 · 구글·다음 검색 유도 한 줄 — marketlive.kr 바로 아래 정중앙 */
    g.fillStyle = '#e3c47e'; g.font = '800 23px ' + FONT;
    g.fillText('🔍 구글·다음에서 "마켓라이브" 검색', W / 2, 1356);
    return cv;
  }

  function buildShareCanvas() {
    var W = 1080, H = 1420;   /* v4.12.45 · 1350 → 1420(하단 검색 한 줄 여백 +70) */
    var cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    var g = cv.getContext('2d');
    syncCrossLiq();
    var s = totalSummary();
    var st = closedTradeStats();
    var now = Date.now();

    var bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#0c1630'); bg.addColorStop(0.45, '#080e1c'); bg.addColorStop(1, '#04070d');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    var rg = g.createRadialGradient(W * 0.5, -40, 0, W * 0.5, -40, 760);
    rg.addColorStop(0, 'rgba(232,180,62,.26)'); rg.addColorStop(1, 'rgba(232,180,62,0)');
    g.fillStyle = rg; g.fillRect(0, 0, W, 780);
    g.save(); g.strokeStyle = 'rgba(232,180,62,.06)'; g.lineWidth = 2;
    for (var rr = 0; rr < 4; rr++) { g.beginPath(); g.arc(W - 70, H - 170, 120 + rr * 70, 0, TAU); g.stroke(); }
    g.restore();
    g.strokeStyle = 'rgba(232,180,62,.7)'; g.lineWidth = 3; roundRect(g, 26, 26, W - 52, H - 52, 40); g.stroke();
    g.strokeStyle = 'rgba(232,180,62,.22)'; g.lineWidth = 1.5; roundRect(g, 40, 40, W - 80, H - 80, 30); g.stroke();

    var x0 = 72, x1 = W - 72, innerW = x1 - x0;
    g.textBaseline = 'middle';
    /* 헤더 */
    drawBrandMark(g, x0 + 26, 104, 24);
    g.textAlign = 'left';
    g.fillStyle = '#ffe7b0'; g.font = '900 32px ' + FONT; g.fillText('마켓라이브', x0 + 66, 94);
    /* v1.3.0 · 전역 닉네임 — '익명개미XXXX의 1억 모의투자 성적표' */
    var shareNick = mLNick();
    var shareSub = (shareNick ? shareNick + '의 ' : '') + '1억 모의투자 성적표';
    g.fillStyle = '#93a0b8'; g.font = '700 20px ' + FONT;
    fitFont(g, shareSub, 700, 20, x1 - (x0 + 66) - 235);
    g.fillText(shareSub, x0 + 66, 124);
    g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '700 19px ' + FONT; g.fillText(ymdhm(now) + ' KST', x1, 108);
    g.strokeStyle = 'rgba(255,255,255,.10)'; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, 162); g.lineTo(x1, 162); g.stroke();

    /* 추정예탁자산 */
    g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '750 23px ' + FONT; g.fillText('추정예탁자산', x0, 206);
    var totTxt = fmtInt(s.total) + '원';
    fitFont(g, totTxt, 900, 84, innerW);
    g.fillStyle = '#ffffff'; g.fillText(totTxt, x0, 278);
    /* 수익률 pill */
    var retTxt = fmtPct(s.retPct);
    g.font = '900 30px ' + FONT;
    var pw = g.measureText(retTxt).width + 36;
    g.fillStyle = s.retPct > 0 ? COL.up : (s.retPct < 0 ? COL.down : '#56637c');
    roundRect(g, x0, 316, pw, 46, 23); g.fill();
    g.fillStyle = '#ffffff'; g.textAlign = 'left'; g.fillText(retTxt, x0 + 18, 340);
    g.fillStyle = '#93a0b8'; g.font = '700 21px ' + FONT; g.fillText('1억 원 대비 누적 수익률', x0 + pw + 16, 340);

    /* 6칸 지표 패널 */
    var py = 392, ph = 190;
    g.fillStyle = 'rgba(255,255,255,.05)'; roundRect(g, x0, py, innerW, ph, 26); g.fill();
    g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1.5; roundRect(g, x0, py, innerW, ph, 26); g.stroke();
    var cells = [
      ['총 평가손익', fmtSignedWon(s.pnl), toneCol(s.pnl)],
      ['총 수익률', fmtPct(s.retPct), toneCol(s.retPct)],
      ['실현손익', fmtSignedWon(s.realized), toneCol(s.realized)],
      ['주문가능', fmtWon(s.orderable), '#eef2f9'],
      ['총 매입', fmtWon(s.cost), '#eef2f9'],
      ['총 평가', fmtWon(s.evalSum), '#eef2f9']
    ];
    var cw = innerW / 3;
    for (var i = 0; i < cells.length; i++) {
      var col = i % 3, row = Math.floor(i / 3);
      var cx = x0 + 26 + col * cw, cy = py + 30 + row * 84;
      g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '700 19px ' + FONT; g.fillText(cells[i][0], cx, cy);
      fitFont(g, cells[i][1], 850, 28, cw - 34);
      g.fillStyle = cells[i][2]; g.fillText(cells[i][1], cx, cy + 36);
    }

    /* 자산 비중 */
    var ay = 616;
    g.textAlign = 'left'; g.fillStyle = '#93a0b8'; g.font = '750 20px ' + FONT; g.fillText('자산 비중', x0, ay);
    var abY = ay + 16, abH = 14;
    g.fillStyle = 'rgba(255,255,255,.08)'; roundRect(g, x0, abY, innerW, abH, 7); g.fill();
    var al = s.alloc, ax = x0;
    var segs = [[al.stock, '#f6465d'], [al.coin, '#e8b43e'], [al.cash, '#3d8bff']];
    g.save(); roundRect(g, x0, abY, innerW, abH, 7); g.clip();
    for (var si = 0; si < segs.length; si++) {
      var sw = innerW * clamp(segs[si][0], 0, 100) / 100;
      if (sw > 0) { g.fillStyle = segs[si][1]; g.fillRect(ax, abY, sw, abH); ax += sw; }
    }
    g.restore();
    g.font = '750 19px ' + FONT; g.textAlign = 'left';
    var albs = [['● 주식 ' + al.stock.toFixed(1) + '%', '#f6465d'], ['● 코인 ' + al.coin.toFixed(1) + '%', '#e8b43e'], ['● 현금 ' + al.cash.toFixed(1) + '%', '#3d8bff']];
    var lx = x0;
    for (var li = 0; li < albs.length; li++) { g.fillStyle = albs[li][1]; g.fillText(albs[li][0], lx, abY + 36); lx += g.measureText(albs[li][0]).width + 22; }

    /* 누적 수익 곡선 */
    var cy0 = 700, ch = 190;
    g.fillStyle = 'rgba(255,255,255,.04)'; roundRect(g, x0, cy0, innerW, ch, 24); g.fill();
    g.strokeStyle = 'rgba(255,255,255,.08)'; g.lineWidth = 1.5; roundRect(g, x0, cy0, innerW, ch, 24); g.stroke();
    g.fillStyle = '#fff3d6'; g.font = '850 21px ' + FONT; g.textAlign = 'left'; g.fillText('누적 수익 곡선', x0 + 24, cy0 + 30);
    g.fillStyle = '#8e9bb0'; g.font = '700 17px ' + FONT; g.textAlign = 'right'; g.fillText('기준 1억 원', x1 - 24, cy0 + 30);
    drawShareCurve(g, acc.snapshots, x0 + 24, cy0 + 52, innerW - 48, ch - 70);

    /* 성적표 통계 4종 */
    var sy = 912, sh = 94;
    var stc = [
      ['총 거래 횟수', st.count + '회', '#fff3d6', ''],
      ['승률', isFinite(st.winRate) ? st.winRate.toFixed(0) + '%' : '-', '#fff3d6', st.closedN ? st.closedN + '건 기준' : ''],
      ['최고 수익 거래', st.best ? fmtSignedWon(st.best.pnl) : '-', st.best ? toneCol(st.best.pnl) : '#8e9bb0', st.best ? st.best.name : ''],
      ['최대 손실 거래', st.worst ? fmtSignedWon(st.worst.pnl) : '-', st.worst ? toneCol(st.worst.pnl) : '#8e9bb0', st.worst ? st.worst.name : '']
    ];
    var sw4 = (innerW - 3 * 12) / 4;
    for (var k = 0; k < 4; k++) {
      var sx = x0 + k * (sw4 + 12);
      g.fillStyle = 'rgba(255,255,255,.045)'; roundRect(g, sx, sy, sw4, sh, 18); g.fill();
      g.strokeStyle = 'rgba(255,255,255,.07)'; g.lineWidth = 1.5; roundRect(g, sx, sy, sw4, sh, 18); g.stroke();
      g.textAlign = 'center'; g.fillStyle = '#8e9bb0'; g.font = '700 16px ' + FONT; g.fillText(stc[k][0], sx + sw4 / 2, sy + 22);
      fitFont(g, stc[k][1], 850, 23, sw4 - 14); g.fillStyle = stc[k][2]; g.fillText(stc[k][1], sx + sw4 / 2, sy + 50);
      if (stc[k][3]) { fitFont(g, stc[k][3], 650, 14, sw4 - 14); g.fillStyle = '#7f8ca3'; g.fillText(stc[k][3], sx + sw4 / 2, sy + 76); }
    }

    /* 보유 종목 TOP 3 */
    var posY = 1036;
    g.textAlign = 'left'; g.fillStyle = '#fff3d6'; g.font = '850 21px ' + FONT; g.fillText('보유 종목', x0, posY);
    g.textAlign = 'right'; g.fillStyle = '#8e9bb0'; g.font = '700 17px ' + FONT;
    g.fillText(acc.positions.length ? '수익률 상위 ' + Math.min(3, acc.positions.length) + '개' : '', x1, posY);
    var sorted = acc.positions.slice().sort(function (a, b) { return posPnlPct(b) - posPnlPct(a); }).slice(0, 3);
    if (!sorted.length) {
      g.textAlign = 'left'; g.fillStyle = '#7f8ca3'; g.font = '700 20px ' + FONT;
      g.fillText('아직 보유 중인 종목이 없어요 — 첫 거래를 시작해 보세요!', x0, posY + 42);
    } else {
      for (var p = 0; p < sorted.length; p++) {
        var pp = sorted[p], item = SYM[pp.symId];
        var pct = posPnlPct(pp), pnl = posPnl(pp);
        var ry = posY + 22 + p * 44;
        g.fillStyle = 'rgba(255,255,255,.04)'; roundRect(g, x0, ry, innerW, 38, 12); g.fill();
        g.textAlign = 'left'; g.fillStyle = '#eef2f9'; g.font = '800 19px ' + FONT;
        g.fillText(item.name + '  ' + (pp.kind === 'coin' ? ((pp.side === 'long' ? '롱' : '숏') + ' ' + pp.leverage + '× [' + modeLabel(posMode(pp)) + ']') : '현물 1×'), x0 + 14, ry + 19);
        g.textAlign = 'right'; g.fillStyle = toneCol(pct); g.font = '850 20px ' + FONT;
        g.fillText(fmtPct(pct) + '   ' + fmtSignedWon(pnl), x1 - 14, ry + 19);
      }
    }

    /* 푸터 */
    g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(x0, 1236); g.lineTo(x1, 1236); g.stroke();
    g.textAlign = 'center'; g.fillStyle = '#8e9bb0'; g.font = '750 20px ' + FONT;
    g.fillText('🎮 재미용 가상 머니 · 현금화 불가 · 투자 권유 아님', W / 2, 1268);
    g.fillStyle = '#e8b43a'; g.fillStyle = '#e8b43e'; g.font = '900 30px ' + FONT;
    g.fillText('marketlive.kr', W / 2, 1322);
    /* v4.12.45 · 구글·다음 검색 유도 한 줄 — marketlive.kr 바로 아래 정중앙 */
    g.fillStyle = '#e3c47e'; g.font = '800 23px ' + FONT;
    g.fillText('🔍 구글·다음에서 "마켓라이브" 검색', W / 2, 1356);
    return cv;
  }

  /* ────────────────────────────────────────────────────────────────
     8) 공개 API — window.openPaperTrade() / window.closePaperTrade() / window.MLPaperTrade
     ──────────────────────────────────────────────────────────────── */
  function getState() {
    var s = totalSummary();
    return {
      total: s.total, cash: s.cash, stockVal: s.stockVal, coinVal: s.coinVal, cost: s.cost, evalSum: s.evalSum,
      pnl: s.pnl, pnlPct: s.pnlPct, retPct: s.retPct, realized: s.realized, alloc: s.alloc,
      positions: acc.positions.map(function (p) { return Object.assign({}, p); }),
      trades: tradeCount(), snapshots: acc.snapshots.length,
      pendingCount: acc.pending.length, pending: acc.pending.map(function (o) { return Object.assign({}, o); }),
      orderType: Object.assign({}, ui.orderType),
      refillDate: acc.refillDate, canRefill: canRefill(), seed: SEED, fx: fxUsdKrw,
      tab: ui.tab, weight: ui.weights.stock, weights: Object.assign({}, ui.weights), coinLev: ui.coinLev, stockMarket: ui.stockMarket,
      marginMode: ui.marginMode, helpOpen: !!ui.helpOpen, cross: crossInfo(),
      stockSymId: ui.stockSymId, coinSymId: ui.coinSymId, shareOpen: ui.shareOpen, shareKind: ui.shareKind,
      fs: !!ui.fs,
      nick: mLNick(), searchOpen: !!ui.searchOpen, searchMkt: SEARCH.mkt,
      dynKeys: Object.keys(SYM).filter(function (id) { return SYM[id] && SYM[id].dyn; })
    };
  }
  function resetAll() {
    stopFeeds(); stopRealtime();
    acc = defaultAccount(); lsSet(STORE_KEY, acc);
    drawStore = {}; lsDel(DRAW_KEY);
    chartCache = {};
    RANK.loadedOnce = false; RANK.loadedAt = 0; RANK.top = []; RANK.me = null; RANK.err = ''; RANK.total = 0; RANK.label = ''; RANK.lastAutoAt = 0;
    ui.weights = { stock: 25, coin: 25 }; ui.coinLev = 1; ui.tab = 'stock'; ui.stockMarket = 'KR'; ui.stockSymId = 'samsung'; ui.coinSymId = 'btc';
    ui.lastStock = { KR: 'samsung', US: 'nvda' };
    ui.orderType = { stock: 'market', coin: 'market' };
    ui.marginMode = 'cross'; ui.helpOpen = false;
    posSig = ''; lastOhlc.stock = ''; lastOhlc.coin = ''; holdSig = null; pendMiniSig.stock = null; pendMiniSig.coin = null;
    var resetView = function (v, symId, bars) {
      if (!v) return;
      v.symId = symId; v.tf = '1m'; v.candles = []; v._ready = false; v.tool = null; v.drawings = []; v.sel = null; v.anchor = null; v.preview = null;
      v.flags = { ma: true, bb: false, vol: true, rsi: false, macd: false }; v.vb = { bars: bars, offset: 0 }; v.indDirty = true; v.src = ''; v.demo = false; v.loading = false; v.stale = false; v.lastLoadAt = 0; v.hover = null; v.crossTip = null; v.failN = 0;
      v.scheduleRender();
    };
    resetView(VIEWS.stock, 'samsung', 68);
    resetView(VIEWS.coin, 'btc', 64);
    if (els.modal) {
      $$('[data-mlp-mkt]', els.modal).forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-mlp-mkt') === 'KR'); });
      renderWeightButtons(); renderLevButtons();
      renderOrderTypeUI('stock'); renderOrderTypeUI('coin');
      if (els.modeHelp) els.modeHelp.hidden = true;
      syncModeUI();
      ['mlpStockLimit', 'mlpCoinLimit'].forEach(function (id) { var el = document.getElementById(id); if (el) el.value = ''; });
    }
    if (ui.open) { setTab('stock'); selectStock('samsung'); startFeeds(); scheduleUiRefresh(true); }
    return getState();
  }

  window.openPaperTrade = function () { openModal(); return window.MLPaperTrade; };
  window.closePaperTrade = function () { closeModal(); };
  window.MLPaperTrade = {
    version: VERSION,
    open: openModal,
    close: closeModal,
    isOpen: function () { return ui.open; },
    isSubOpen: function () { return !!(ui.searchOpen || ui.shareOpen || ui.helpOpen); },
    closeSub: function () { if (ui.helpOpen) closeModeHelp(); else if (ui.searchOpen) closeSearch(); else if (ui.shareOpen) closeShare(); },
    getState: getState,
    getAccount: function () { return acc; },
    refill: tryRefill,
    resetAll: resetAll,
    rankPost: rankPost, rankFetch: rankFetch, rank: function () { return RANK; },
    buildShareCanvas: buildShareCanvas,
    buildChartShareCanvas: buildChartShareCanvas,
    setFs: setFs, isFs: isFs, toggleFs: toggleFs,
    STORE_KEY: STORE_KEY,
    DRAW_KEY: DRAW_KEY,
    SEED: SEED,
    LEVERAGES: LEVERAGES.slice(),
    WEIGHTS: WEIGHTS.slice(),
    TIMEFRAMES: TIMEFRAMES.map(function (t) { return { k: t.k, label: t.label, ms: t.ms }; }),
    _test: {
      sym: function (id) { return SYM[id]; },   /* v4.12.68 · 휴장 주문 예약 검수용 */
      quotes: function () { return quotes; },
      account: function () { return acc; },
      total: function () { return totalSummary(); },
      stats: function () { return closedTradeStats(); },
      chart: function (which) {
        var v = VIEWS[which]; if (!v) return null;
        return {
          symId: v.symId, tf: v.tf, n: v.candles.length, last: v.candles[v.candles.length - 1] || null,
          first: v.candles[0] || null, src: v.src, demo: v.demo, loading: v.loading, err: v.err,
          stale: !!v.stale, lastLoadAt: v.lastLoadAt || 0, hover: v.hover ? { x: v.hover.x, y: v.hover.y } : null,
          crossTip: v.crossTip ? { x: v.crossTip.x, y: v.crossTip.y, w: v.crossTip.w, h: v.crossTip.h } : null,
          crossPrice: crossLimitPrice(v), geom: v.geom ? { plotL: v.geom.plotL, plotR: v.geom.plotR, mainTop: v.geom.main.top, mainBottom: v.geom.main.bottom, minP: v.geom.minP, maxP: v.geom.maxP, W: v.geom.W, H: v.geom.H } : null,
          flags: Object.assign({}, v.flags), tool: v.tool, drawings: v.drawings.slice(), sel: v.sel,
          bars: v.vb.bars, offset: v.vb.offset, canvasW: v.cv.width, canvasH: v.cv.height, ready: v._ready
        };
      },
      indicators: function (which) {
        var v = VIEWS[which]; if (!v) return null;
        if (v.indDirty || !v.ind) { v.ind = computeIndicators(v.candles); v.indDirty = false; }
        var n = v.candles.length - 1, ind = v.ind;
        return {
          n: v.candles.length, ma5: ind.ma5[n], ma20: ind.ma20[n], ma60: ind.ma60[n],
          bbUp: ind.bb.up[n], bbLo: ind.bb.lo[n], rsi: ind.rsi[n],
          macd: ind.macd.macd[n], signal: ind.macd.signal[n], hist: ind.macd.hist[n]
        };
      },
      realtime: function () { return { mode: RT.mode, ticks: RT.ticks, symId: RT.symId, lastTickAt: RT.lastTickAt, ratio: RT.bRatio }; },
      simulatePrice: function (symId, price) { onCoinTick(symId, price, 0, Date.now(), 'test'); },
      /* v1.1.0 · 검수용 — 주식·코인 공통 시세 주입(예: 지정가 자동 체결 확인) */
      simulateQuote: function (symId, price) {
        var it = SYM[symId]; if (!it || !(price > 0)) return false;
        if (it.kind === 'coin') { onCoinTick(symId, price, 0, Date.now(), 'test'); return true; }
        var q0 = quotes[symId] || {};
        var prev = q0.prev > 0 ? q0.prev : price;
        return applyQuote(it, price, prev, prev > 0 ? (price / prev - 1) * 100 : 0, Date.now(), 'test', !!q0.sessionOpen, q0.mst || '');
      },
      checkPendingOrders: checkPendingOrders,
      stockMarketOpenNow: stockMarketOpenNow,   /* v4.12.68 · 휴장 중 주문 → 장 열리면 체결(예약) 검수용 */
      placeStockLimit: placeStockLimit, placeCoinLimit: placeCoinLimit, cancelPending: cancelPending,
      pending: function () { return acc.pending; },
      updateHoldBar: updateHoldBar,
      setOrderType: setOrderType,
      normalizeAccount: normalizeAccount,
      checkLiquidations: checkLiquidations,
      buyStock: buyStock, sellStock: sellStock, openCoin: openCoin, closeCoin: closeCoin,
      setTab: setTab, selectStock: selectStock, selectCoin: selectCoin, setTimeframe: setTimeframe,
      toggleIndicator: toggleIndicator, setTool: setTool, setWeight: setWeight, setLev: setLev,
      openShare: openShare, closeShare: closeShare,
      openSearch: openSearch, closeSearch: closeSearch, pickSearchResult: pickSearchResult,
      renderSearch: renderSearch, setSearchMkt: setSearchMkt,
      searchState: function () { return { mkt: SEARCH.mkt, q: SEARCH.q, krN: SEARCH.kr ? SEARCH.kr.length : 0, coinsN: SEARCH.coins ? SEARCH.coins.length : 0, usCache: Object.keys(SEARCH.usCache), open: !!ui.searchOpen }; },
      krFilter: krFilter, coinFilter: coinFilter, searchIdFor: searchIdFor, toChosung: toChosung,
      dynamicIds: function () { return Object.keys(SYM).filter(function (id) { return SYM[id] && SYM[id].dyn; }); },
      drawingsStore: function () { return drawStore; },
      ui: function () { return ui; },
      canRefill: canRefill,
      shareSize: function () { var c = buildShareCanvas(); return { w: c.width, h: c.height }; },
      toggleFs: toggleFs, setFs: setFs, openShare: openShare, shareCanvasFor: shareCanvasFor,
      calcLiq: calcLiq,
      crossInfo: crossInfo, crossPoolOf: crossPoolOf, crossLiqForCoin: crossLiqForCoin, crossPreviewLiq: crossPreviewLiq,
      levChangePlan: levChangePlan, changeCoinLev: changeCoinLev, posLiqPrice: posLiqPrice, posMode: posMode,
      setMarginMode: setMarginMode, openModeHelp: openModeHelp, closeModeHelp: closeModeHelp,
      isHelpOpen: function () { return !!ui.helpOpen; }, closeSub: function () { if (ui.helpOpen) closeModeHelp(); else if (ui.searchOpen) closeSearch(); else if (ui.shareOpen) closeShare(); },
      computeIndicators: computeIndicators,
      demoCandles: demoCandles,
      tickSize: tickSize, tickRound: tickRound, tfBucketStart: tfBucketStart, aggCandlesTf: aggCandlesTf,
      quoteFresh: quoteFresh, coinStale: coinStale, limitInputStr: limitInputStr,
      crossLimitPrice: function (which) { return crossLimitPrice(VIEWS[which]); },
      applyCrossBtn: applyCrossBtn,
      setCrossAt: function (which, x, y) { var v = VIEWS[which]; if (v && v.geom) setCross(v, v.geom, x, y); },
      rank: function () { return { loadedOnce: RANK.loadedOnce, loadedAt: RANK.loadedAt, weekKey: RANK.weekKey, label: RANK.label, total: RANK.total, top: RANK.top.slice(), me: RANK.me ? Object.assign({}, RANK.me) : null, loading: RANK.loading, posting: RANK.posting, err: RANK.err, auto: rankAutoOn(), uid: rankUid(), nick: rankNick() }; },
      rankFetch: rankFetch, rankPost: rankPost, rankSetAuto: rankSetAuto, rankBestSymbol: rankBestSymbol, rankWeekLocal: rankWeekLocal, rankNick: rankNick, rankUid: rankUid,
      rankMaybeAuto: rankMaybeAuto, rankResetAutoClock: function () { RANK.lastAutoAt = 0; },
      refresh: function () { scheduleUiRefresh(true); }
    }
  };
})();

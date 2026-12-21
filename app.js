/* ═══════════════════════════════════════════════════════════
   마켓라이브 · 실시간 시세  v4.1
   ─ 국내 주식·지수 : 네이버 금융 (한국거래소 기준)
   ─ 해외 지수·선물·환율·금리·미국 주식 : CNBC Quote (2초 폴링)
   ─ 코인 원화 : 업비트 단독 (WebSocket 실시간 · 09:00 KST 전일 종가 기준)
   ─ 금·은 현물 : CNBC XAU=·XAG= (폴백 gold-api) / 차트 : 업비트·CNBC·네이버·Yahoo OHLC 캔들
   ─ 차트 주기 : 분봉 1·3·5·15·30·60·120·240 + 일·주·월·년 (전부 실제 OHLC)
   ─ 보조지표 : 거래량 · 이동평균(5/20/60) · 볼린저밴드(20,2)
   ═══════════════════════════════════════════════════════════ */
'use strict';

/* 런타임 오류 수집(검증용 · 화면에는 나오지 않음) */
window.__errs = [];
window.addEventListener('error', (e) => { try { window.__errs.push(String(e.message) + ' @' + String(e.filename || '').split('/').pop() + ':' + (e.lineno || '')); } catch (_) {} });
window.addEventListener('unhandledrejection', (e) => { try { window.__errs.push('promise: ' + String((e.reason && (e.reason.message || e.reason)) || '')); } catch (_) {} });
window.__netFails = [];
(function () {
  const of = window.fetch;
  window.fetch = function (input, init) {
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    return of.call(this, input, init).then((r) => {
      if (!r.ok && window.__netFails.length < 40) window.__netFails.push(r.status + ' ' + String(url).slice(0, 110));
      return r;
    }).catch((e) => {
      if (window.__netFails.length < 40) window.__netFails.push('ERR ' + String(url).slice(0, 110));
      throw e;
    });
  };
})();

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const VERSION = 'v4.12.15';   /* v4.11.6 · 🌃 시그니엘 60층 실사 한강 파노라마 + 창밖 모션·장중 날씨·3D 시차 + 🌃 창밖 뷰 보기 · 🔐 풀화면 관제센터(#admin) · 📷 홈 카드 미니 캡처 5곳 */   /* v4.11.4 · 🌐 marketlive.kr 전수 교체(정식 오픈 슬림 배너) · ⚙️ 설정 문의 카드 이동+관리자 숨김 · 🔠 보통 글씨 한 단계 확대 · 🛡️ P0 데이터 신뢰 수정(코스피200 선물 기준·휴장 배지·이상값 주의·뉴스 건수·추천 관심종목) */
/* 화면에 쓰는 종목 이름 — 현재 언어(i18n) 기준. 사전이 없으면 한국어 그대로 */
const nm = (it) => (window.ML && it ? ML.itemName(it) : (it ? it.ko : ''));
/* v4.12.10 · 짧은 슬롯(홈 퀵카드·상세 부제 등)용 — it.short 가 있으면 그것 (예: US 500 · CFD) */
const nmShort = (it) => (it && it.short ? it.short : nm(it));
/* v4.12.15 · 목록 카드 1줄 제목용 — it.listName 이 있으면 현재 언어로 그것 (예: S&P500) · 없으면 nm(it) */
const nmList = (it) => {
  if (!it) return '';
  const ln = it.listName;
  if (!ln) return nm(it);
  const L = (window.ML && ML.lang && ML.lang()) || 'ko';
  return ln[L] || ln.ko || nm(it);
};
/* v4.12.10 · CFD 출처·기준 시각 한 줄 — 카드·상세 헤더·리포트 공통 문구 */
const CFD_TXT = () => (window.ML ? ML.t('인베스팅닷컴 CFD 기준') : '인베스팅닷컴 CFD 기준');
function cfdSrcTxt(q) { return `${CFD_TXT()} · ${q && q.ts ? hmsKst(q.ts) : '–'}`; }
const nmDesc = (it) => (window.ML && it ? ML.itemDesc(it) : '');
/* v4.12.4 · PC 엑스박스(미지원 이모지) 전수 수정 — 인라인 SVG 아이콘·국기 배지 */
const mlIco = (name) => `<span class="ml-i ml-i-${name}" aria-hidden="true"></span>`;
/* v4.12.13 · 공용 인라인 SVG 아이콘 — 단일 굵기 1.8px (v480_widgets.js 의 window.__ML_SVG) */
const mlSvg = (n, c, s) => (window.__ML_SVG ? window.__ML_SVG(n, c, s) : '');
const mlFlag = (cc) => `<span class="ml-flag ${cc}" aria-hidden="true"></span>`;

/* ── 카테고리 ─────────────────────────────────────────── */
/* v4.9.9d · 기본 탭 순서(사용자 지정) — 지수 · 선물 · 주식 · 암호화폐 · 환율 · 국내 ETF · 반도체 · 원자재 · 채권
   (관심종목 ⭐은 맨 앞 고정) */
const CATS = [
  { id: 'watch', label: '관심종목', icon: '⭐' },
  { id: 'idx',   label: '지수',     icon: '📊' },
  { id: 'fut',   label: '선물',     icon: '📈' },
  { id: 'stk',   label: '주식',     icon: '🏢' },
  { id: 'coin',  label: '암호화폐', icon: mlIco('coin') },
  { id: 'fx',    label: '환율',     icon: '💱' },
  { id: 'etf',   label: '국내 ETF', icon: '🧺' },
  { id: 'semi',  label: '반도체',   icon: '💾' },
  { id: 'cmd',   label: '원자재',   icon: '🛢️' },
  { id: 'bond',  label: '채권',     icon: '🏦' },
];

/* ── 종목 카탈로그 ─────────────────────────────────────
   src: cnbc | nidx(국내지수) | nstk(국내주식) | coin | gold | derive | ysym
   unit: P(포인트) KRW USD USDoz USDbbl USDlb USDmmbtu USDbu USDgal USDt USDxbu(¢/bu) USDxlb(¢/lb) PCT
   mk: KR US JP HK CN EU FUT CRYPTO FX BOND
   ─────────────────────────────────────────────────── */
const ITEMS = [
  /* 지수 */
  { id:'kospi',    ko:'코스피',            en:'KOSPI',              tk:'KOSPI',    cat:'idx', src:'nidx', key:'KOSPI',    dp:2, unit:'P',    badge:'KRX', mk:'KR', al:['코스피지수','종합주가지수'] },
  { id:'kosdaq',   ko:'코스닥',            en:'KOSDAQ',             tk:'KOSDAQ',   cat:'idx', src:'nidx', key:'KOSDAQ',   dp:2, unit:'P',    badge:'KRX', mk:'KR' },
  { id:'kospi200', ko:'코스피200',         en:'KOSPI 200',          tk:'KOSPI200', cat:'idx', src:'nidx', key:'KPI200',   dp:2, unit:'P',    badge:'KRX', mk:'KR' },
  /* 미국 4대 지수 — 현물 지수 · 정규장 마감 기준 (선물 탭의 인베스팅 실시간 CFD와 구분) */
  { id:'spx',      ko:'S&P 500',            en:'S&P 500',            tk:'SPX',      cat:'idx', src:'cnbc', key:'.SPX',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['에스앤피','스탠다드앤푸어스','US 500','US500','S&P500'] },
  { id:'ixic',     ko:'나스닥 종합',       en:'NASDAQ Composite',   tk:'IXIC',     cat:'idx', src:'cnbc', key:'.IXIC',    dp:2, unit:'P',    badge:'US',  mk:'US', al:['나스닥','나스닥지수'] },
  { id:'ndx',      ko:'나스닥 100',         en:'Nasdaq 100',         tk:'NDX',      cat:'idx', src:'cnbc', key:'.NDX',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['나스닥100','나스닥 100','나스닥100지수','US TECH 100','USTECH100','US100','NDX'] },
  { id:'dji',      ko:'다우존스',           en:'Dow Jones',          tk:'DJI',      cat:'idx', src:'cnbc', key:'.DJI',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['다우','다우산업평균','US 30','US30'] },
  { id:'rut',      ko:'러셀 2000',          en:'Russell 2000',       tk:'RUT',      cat:'idx', src:'cnbc', key:'.RUT',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['러셀','US 2000','US2000'] },
  { id:'sox',      ko:'필라델피아 반도체', en:'PHLX Semiconductor', tk:'SOX',      cat:'idx', src:'cnbc', key:'.SOX',     dp:2, unit:'P',    badge:'US',  mk:'US', also:['semi'], al:['반도체지수','필반도체','SOX'] },
  { id:'vix',      ko:'VIX 공포지수',      en:'CBOE Volatility',    tk:'VIX',      cat:'idx', src:'cnbc', key:'.VIX',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['빅스','공포지수','변동성지수'] },
  { id:'n225',     ko:'닛케이 225',        en:'Nikkei 225',         tk:'N225',     cat:'idx', src:'cnbc', key:'.N225',    dp:2, unit:'P',    badge:'JP',  mk:'JP', al:['닛케이','일본지수'] },
  { id:'hsi',      ko:'항셍',              en:'Hang Seng',          tk:'HSI',      cat:'idx', src:'cnbc', key:'.HSI',     dp:2, unit:'P',    badge:'HK',  mk:'HK', al:['홍콩지수'] },
  { id:'twii',     ko:'대만 가권',         en:'Taiwan TAIEX',       tk:'TWII',     cat:'idx', src:'cnbc', key:'.TWII',    dp:2, unit:'P',    badge:'TW',  mk:'TW', al:['대만지수','가권지수','타이완','TAIEX'] },
  { id:'ssec',     ko:'상해종합',          en:'Shanghai Composite', tk:'SSEC',     cat:'idx', src:'cnbc', key:'.SSEC',    dp:2, unit:'P',    badge:'CN',  mk:'CN', al:['상해','중국지수'] },
  { id:'sx5e',     ko:'유로스톡스 50',     en:'Euro STOXX 50',      tk:'SX5E',     cat:'idx', src:'cnbc', key:'.STOXX50E',dp:2, unit:'P',    badge:'EU',  mk:'EU', al:['유로스톡스'] },
  { id:'ftse',     ko:'영국 FTSE 100',     en:'FTSE 100',           tk:'FTSE',     cat:'idx', src:'cnbc', key:'.FTSE',    dp:2, unit:'P',    badge:'EU',  mk:'EU', al:['영국지수'] },
  { id:'dax',      ko:'독일 DAX',          en:'DAX',                tk:'DAX',      cat:'idx', src:'cnbc', key:'.GDAXI',   dp:2, unit:'P',    badge:'EU',  mk:'EU', al:['독일지수'] },

  /* 선물 — grp: idx 지수선물 / eng 에너지·금속 / agr 농산물 / rat 국채·통화
     · 국내선물(코스피200·코스닥150·국채·미국달러) : 한국투자증권 KIS OpenAPI (Cloudflare Worker 중계, src:'cf_kis')
     · 해외선물 : CNBC·Yahoo 공개 시세로 값과 OHLC 캔들이 실제로 확인된 심볼만 넣는다
     · 목록 순서 = 중요도 순 (지수 → 에너지·금속 → 국채·통화 → 농산물) */
  { id:'kospi200f', ko:'코스피200 선물',   en:'KOSPI 200 Futures',  tk:'K2F',    cat:'fut', grp:'idx', src:'cf_kis', key:'kospi200', dp:2, unit:'P', badge:'KRX', mk:'KRX', al:['코스피200선물','kospi200f','코스피선물'] },
  { id:'kosdaq150f',ko:'코스닥150 선물',   en:'KOSDAQ 150 Futures', tk:'KQ150',  cat:'fut', grp:'idx', src:'cf_kis', key:'kosdaq150', dp:2, unit:'P', badge:'KRX', mk:'KRX', al:['코스닥150선물','코스닥선물','kosdaq150f'] },
  /* 미국 4대 지수 선물 — 인베스팅닷컴 실시간 지수 선물(파생/Cash) 값을 그대로 쓴다(src:'inv') */
  /* v4.12.10 · 인베스팅닷컴 CFD(현물지수 기반 파생) 그대로 — CME 실물 선물과 값이 다르므로 '선물'·만기월 표기 금지 */
  { id:'esf',      ko:'S&P500 (US 500 · CFD)', en:'S&P 500 (US 500 · CFD)', tk:'US 500', short:'US 500 · CFD', listName:{ko:'S&P500',en:'S&P 500',zh:'标普500',ja:'S&P500'}, cat:'fut', grp:'idx', src:'inv', cfd:true, inv:'us500', key:'@SP.1', dp:2, unit:'P', badge:'FUT', mk:'FUT', al:['US500','US 500','SP500','S&P500 CFD','US 500 CFD','에스앤피500'] },
  { id:'nqf',      ko:'나스닥100 (US TECH 100 · CFD)', en:'Nasdaq 100 (US TECH 100 · CFD)', tk:'US TECH 100', short:'US TECH 100 · CFD', listName:{ko:'나스닥100',en:'Nasdaq 100',zh:'纳斯达克100',ja:'ナスダック100'}, cat:'fut', grp:'idx', src:'inv', cfd:true, inv:'ustech100', key:'@ND.1', dp:2, unit:'P', badge:'FUT', mk:'FUT', al:['US100','NAS100','NDX','나스닥100 CFD','US TECH 100 CFD','US TECH 100','USTECH100'] },
  { id:'ymf',      ko:'다우 (US 30 · CFD)', en:'Dow (US 30 · CFD)', tk:'US 30', short:'US 30 · CFD', listName:{ko:'다우',en:'Dow',zh:'道琼斯',ja:'ダウ'}, cat:'fut', grp:'idx', src:'inv', cfd:true, inv:'us30', key:'@DJ.1', dp:2, unit:'P', badge:'FUT', mk:'FUT', al:['US30','US 30','DOW','다우30 CFD','US 30 CFD'] },
  { id:'rtyf',     ko:'러셀2000 (US 2000 · CFD)', en:'Russell 2000 (US 2000 · CFD)', tk:'US 2000', short:'US 2000 · CFD', listName:{ko:'러셀2000',en:'Russell 2000',zh:'罗素2000',ja:'ラッセル2000'}, cat:'fut', grp:'idx', src:'inv', cfd:true, inv:'us2000', key:'RTY=F', dp:1, unit:'P', badge:'FUT', mk:'FUT', al:['US2000','US 2000','러셀2000 CFD','US 2000 CFD'] },
  { id:'nkf',      ko:'닛케이225 선물',    en:'Nikkei 225 Futures', tk:'NIY',     cat:'fut', grp:'idx', src:'cnbc', key:'@NK.1', dp:0, unit:'P', badge:'FUT', mk:'FUT', al:['닛케이선물','일본선물'] },
  { id:'hsif',     ko:'항셍 선물',         en:'Hang Seng Futures',  tk:'HSI',     cat:'fut', grp:'idx', src:'cf_kis_os', key:'HSI', dp:0, unit:'P', badge:'HK', mk:'HK', al:['항셍선물','홍콩선물','HangSeng'] },

  { id:'goldf',    ko:'금 선물',           en:'Gold Futures (COMEX)',tk:'GC',     cat:'fut', grp:'eng', src:'cnbc', key:'@GC.1', dp:2, unit:'USDoz',badge:'FUT', mk:'FUT', al:['금선물','골드선물'] },
  { id:'silverf',  ko:'은 선물',           en:'Silver Futures',     tk:'SI',      cat:'fut', grp:'eng', src:'cnbc', key:'@SI.1', dp:3, unit:'USDoz',badge:'FUT', mk:'FUT' },
  { id:'wti',      ko:'WTI 원유',          en:'WTI Crude',          tk:'CL',      cat:'fut', grp:'eng', src:'cnbc', key:'@CL.1', dp:2, unit:'USDbbl',badge:'FUT', mk:'FUT', also:['cmd'], al:['원유','wti','서부텍사스'] },
  { id:'brent',    ko:'브렌트유',          en:'Brent Crude',        tk:'BZ',      cat:'fut', grp:'eng', src:'cnbc', key:'@LCO.1',dp:2, unit:'USDbbl',badge:'FUT', mk:'FUT', also:['cmd'], al:['브렌트'] },
  { id:'ng',       ko:'천연가스',          en:'Natural Gas',        tk:'NG',      cat:'fut', grp:'eng', src:'cnbc', key:'@NG.1', dp:3, unit:'USDmmbtu', badge:'FUT', mk:'FUT', also:['cmd'] },
  { id:'copper',   ko:'구리 선물',         en:'Copper Futures',     tk:'HG',      cat:'fut', grp:'eng', src:'cnbc', key:'@HG.1', dp:4, unit:'USDlb',badge:'FUT', mk:'FUT', also:['cmd'] },
  { id:'platinum', ko:'백금 선물',         en:'Platinum Futures',   tk:'PL',      cat:'fut', grp:'eng', src:'cnbc', key:'@PL.1', dp:2, unit:'USDoz',badge:'FUT', mk:'FUT' },
  { id:'palladium',ko:'팔라듐 선물',       en:'Palladium Futures',  tk:'PA',      cat:'fut', grp:'eng', src:'cnbc', key:'@PA.1', dp:2, unit:'USDoz',badge:'FUT', mk:'FUT' },
  { id:'rb',       ko:'휘발유 선물',       en:'RBOB Gasoline',      tk:'RB',      cat:'fut', grp:'eng', src:'cnbc', key:'@RB.1', dp:4, unit:'USDgal',badge:'FUT', mk:'FUT' },
  { id:'ho',       ko:'난방유 선물',       en:'Heating Oil',        tk:'HO',      cat:'fut', grp:'eng', src:'cnbc', key:'@HO.1', dp:4, unit:'USDgal',badge:'FUT', mk:'FUT' },

  { id:'usdfut',   ko:'미국달러 선물',     en:'USD/KRW Futures',    tk:'USD1',    cat:'fut', grp:'rat', src:'cf_kis', key:'usdfut', dp:2, unit:'KRW', badge:'KRX', mk:'KRX', al:['달러선물','미국달러선물','usdfut'] },
  { id:'us10f',    ko:'미국채10년 선물',   en:'US 10Y T-Note Future',tk:'ZN',     cat:'fut', grp:'rat', src:'cnbc', key:'@TY.1', dp:4, unit:'P', badge:'FUT', mk:'FUT' },
  { id:'us30f',    ko:'미국채30년 선물',   en:'US 30Y T-Bond Future',tk:'ZB',     cat:'fut', grp:'rat', src:'cnbc', key:'@US.1', dp:2, unit:'P', badge:'FUT', mk:'FUT' },
  { id:'us2f',     ko:'미국채2년 선물',    en:'US 2Y T-Note Future', tk:'ZT',     cat:'fut', grp:'rat', src:'cnbc', key:'@TU.1', dp:3, unit:'P', badge:'FUT', mk:'FUT' },
  { id:'us5f',     ko:'미국채5년 선물',    en:'US 5Y T-Note Future', tk:'ZF',     cat:'fut', grp:'rat', src:'cnbc', key:'@FV.1', dp:4, unit:'P', badge:'FUT', mk:'FUT' },
  { id:'ktb3f',    ko:'국채3년 선물',      en:'KTB 3Y Futures',     tk:'KTB3',    cat:'fut', grp:'rat', src:'cf_kis', key:'ktb3', dp:2, unit:'P', badge:'KRX', mk:'KRX', al:['3년국채선물','국채3년선물','ktb3f'] },
  { id:'ktb10f',   ko:'국채10년 선물',     en:'KTB 10Y Futures',    tk:'KTB10',   cat:'fut', grp:'rat', src:'cf_kis', key:'ktb10', dp:2, unit:'P', badge:'KRX', mk:'KRX', al:['10년국채선물','국채10년선물','ktb10f'] },
  { id:'dxf',      ko:'달러인덱스 선물',   en:'Dollar Index Future',tk:'DX',      cat:'fut', grp:'rat', src:'cnbc', key:'@DX.1', dp:3, unit:'P', badge:'FUT', mk:'FUT' },
  { id:'eurkrwf',  ko:'유로 선물',         en:'EUR/KRW Futures',    tk:'EUR1',    cat:'fut', grp:'rat', src:'cf_kis', key:'eurfut', dp:2, unit:'KRW', badge:'KRX', mk:'KRX', al:['유로선물'] },
  { id:'jpykrwf',  ko:'엔 선물',           en:'JPY/KRW Futures',    tk:'JPY1',    cat:'fut', grp:'rat', src:'cf_kis', key:'jpyfut', dp:2, unit:'KRW', badge:'KRX', mk:'KRX', al:['엔선물','엔화선물'] },
  { id:'cnykrwf',  ko:'위안 선물',         en:'CNY/KRW Futures',    tk:'CNY1',    cat:'fut', grp:'rat', src:'cf_kis', key:'cnyfut', dp:2, unit:'KRW', badge:'KRX', mk:'KRX', al:['위안선물','위안화선물'] },
  { id:'eurofx',   ko:'유로 FX 선물',      en:'Euro FX Future',     tk:'6E',      cat:'fut', grp:'rat', src:'cnbc', key:'@URO.1',dp:4, unit:'P', badge:'FUT', mk:'FUT' },
  { id:'jpyfx',    ko:'엔화 선물(CME)',    en:'Japanese Yen Future',tk:'6J',      cat:'fut', grp:'rat', src:'cnbc', key:'@JY.1', dp:5, unit:'P', badge:'FUT', mk:'FUT', al:['엔선물','엔화선물'] },
  { id:'gbpfx',    ko:'파운드 FX 선물',    en:'British Pound Future',tk:'6B',     cat:'fut', grp:'rat', src:'cnbc', key:'@BP.1', dp:4, unit:'P', badge:'FUT', mk:'FUT' },

  /* 농산물 9종은 달러가 아니라 센트 단위로 호가된다 — ¢/bu(부셸당 센트), ¢/lb(파운드당 센트) */
  { id:'corn',     ko:'옥수수',            en:'Corn Futures',       tk:'ZC',      cat:'fut', grp:'agr', src:'cnbc', key:'@C.1',  dp:2, unit:'USDxbu',badge:'FUT', mk:'FUT' },
  { id:'soybean',  ko:'대두',              en:'Soybean Futures',    tk:'ZS',      cat:'fut', grp:'agr', src:'cnbc', key:'@S.1',  dp:2, unit:'USDxbu',badge:'FUT', mk:'FUT', al:['콩','대콩'] },
  { id:'wheat',    ko:'밀(시카고)',        en:'Chicago Wheat',      tk:'ZW',      cat:'fut', grp:'agr', src:'cnbc', key:'@W.1',  dp:2, unit:'USDxbu',badge:'FUT', mk:'FUT', al:['밀','소맥'] },
  { id:'coffee',   ko:'커피',              en:'Coffee Futures',     tk:'KC',      cat:'fut', grp:'agr', src:'cnbc', key:'@KC.1', dp:2, unit:'USDxlb',badge:'FUT', mk:'FUT' },
  { id:'sugar',    ko:'설탕',              en:'Sugar Futures',      tk:'SB',      cat:'fut', grp:'agr', src:'cnbc', key:'@SB.1', dp:2, unit:'USDxlb',badge:'FUT', mk:'FUT' },
  { id:'cocoa',    ko:'카카오',            en:'Cocoa Futures',      tk:'CC',      cat:'fut', grp:'agr', src:'cnbc', key:'@CC.1', dp:0, unit:'USDt', badge:'FUT', mk:'FUT' },
  { id:'cotton',   ko:'면화',              en:'Cotton Futures',     tk:'CT',      cat:'fut', grp:'agr', src:'cnbc', key:'@CT.1', dp:2, unit:'USDxlb',badge:'FUT', mk:'FUT', al:['목화'] },
  { id:'ojuice',   ko:'오렌지주스',        en:'Orange Juice',       tk:'OJ',      cat:'fut', grp:'agr', src:'cnbc', key:'@OJ.1', dp:2, unit:'USDxlb',badge:'FUT', mk:'FUT', al:['오렌지'] },
  { id:'cattle',   ko:'생우',              en:'Live Cattle',        tk:'LE',      cat:'fut', grp:'agr', src:'cnbc', key:'@LC.1', dp:2, unit:'USDxlb',badge:'FUT', mk:'FUT', al:['소','생우'] },
  { id:'hogs',     ko:'돼지',              en:'Lean Hogs',          tk:'HE',      cat:'fut', grp:'agr', src:'cnbc', key:'@LH.1', dp:2, unit:'USDxlb',badge:'FUT', mk:'FUT' },

  /* 국내 주식 */
  { id:'samsung',  ko:'삼성전자',          en:'Samsung Electronics',tk:'005930',   cat:'stk', src:'nstk', key:'005930',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', also:['semi'], al:['삼전','반도체'] },
  { id:'hynix',    ko:'SK하이닉스',        en:'SK hynix',           tk:'000660',   cat:'stk', src:'nstk', key:'000660',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', also:['semi'], al:['하이닉스','하닉'] },
  { id:'hmmi',     ko:'한미반도체',        en:'Hanmi Semiconductor',tk:'042700',  cat:'stk', src:'nstk', key:'042700',  dp:0, unit:'KRW',  badge:'KRX', mk:'KR', also:['semi'], al:['한미','042700'] },
  { id:'mu',       ko:'마이크론',          en:'Micron Technology',  tk:'MU',      cat:'stk', src:'cnbc', key:'MU',   dp:2, unit:'USD', badge:'US', mk:'US', also:['semi'], al:['micron'] },
  { id:'asml',     ko:'ASML',              en:'ASML Holding',       tk:'ASML',    cat:'stk', src:'cnbc', key:'ASML', dp:2, unit:'USD', badge:'US', mk:'US', also:['semi'] },
  { id:'hyundai',  ko:'현대차',            en:'Hyundai Motor',      tk:'005380',   cat:'stk', src:'nstk', key:'005380',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', al:['현대자동차'] },
  { id:'kia',      ko:'기아',              en:'Kia',                tk:'000270',   cat:'stk', src:'nstk', key:'000270',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', al:['기아차','기아자동차'] },
  { id:'naver',    ko:'NAVER',             en:'NAVER',              tk:'035420',   cat:'stk', src:'nstk', key:'035420',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', al:['네이버'] },
  { id:'kakao',    ko:'카카오',            en:'Kakao',              tk:'035720',   cat:'stk', src:'nstk', key:'035720',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },
  { id:'celltrion',ko:'셀트리온',          en:'Celltrion',          tk:'068270',   cat:'stk', src:'nstk', key:'068270',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },
  { id:'ecopro',   ko:'에코프로',          en:'EcoPro',             tk:'086520',   cat:'stk', src:'nstk', key:'086520',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },

  /* 미국 주식 */
  { id:'nvda',     ko:'엔비디아',          en:'NVIDIA',             tk:'NVDA',     cat:'stk', src:'cnbc', key:'NVDA',  dp:2, unit:'USD', badge:'US', mk:'US', also:['semi'], al:['nvidia'] },
  { id:'aapl',     ko:'애플',              en:'Apple',              tk:'AAPL',     cat:'stk', src:'cnbc', key:'AAPL',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'msft',     ko:'마이크로소프트',    en:'Microsoft',          tk:'MSFT',     cat:'stk', src:'cnbc', key:'MSFT',  dp:2, unit:'USD', badge:'US', mk:'US', al:['MS'] },
  { id:'amzn',     ko:'아마존',            en:'Amazon',             tk:'AMZN',     cat:'stk', src:'cnbc', key:'AMZN',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'googl',    ko:'알파벳(구글)',      en:'Alphabet',           tk:'GOOGL',    cat:'stk', src:'cnbc', key:'GOOGL', dp:2, unit:'USD', badge:'US', mk:'US', al:['구글','알파벳'] },
  { id:'meta',     ko:'메타(페이스북)',    en:'Meta Platforms',     tk:'META',     cat:'stk', src:'cnbc', key:'META',  dp:2, unit:'USD', badge:'US', mk:'US', al:['페이스북','메타'] },
  { id:'tsla',     ko:'테슬라',            en:'Tesla',              tk:'TSLA',     cat:'stk', src:'cnbc', key:'TSLA',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'tsm',      ko:'TSMC',              en:'Taiwan Semiconductor',tk:'TSM',     cat:'stk', src:'cnbc', key:'TSM',   dp:2, unit:'USD', badge:'US', mk:'US', also:['semi'] },
  { id:'avgo',     ko:'브로드컴',          en:'Broadcom',           tk:'AVGO',     cat:'stk', src:'cnbc', key:'AVGO',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'amd',      ko:'AMD',               en:'Advanced Micro Devices', tk:'AMD',  cat:'stk', src:'cnbc', key:'AMD',   dp:2, unit:'USD', badge:'US', mk:'US' },
  /* v4.8.29 · 미국 주식 대표 59종목 추가 — 빅테크·AI / 반도체 / 금융·결제 / 소비·헬스케어 / 에너지·산업 */
  { id:'orcl', ko:'오라클', en:'Oracle', tk:'ORCL', cat:'stk', src:'cnbc', key:'ORCL', dp:2, unit:'USD', badge:'US', mk:'US', al:['오라클'] },
  { id:'crm', ko:'세일즈포스', en:'Salesforce', tk:'CRM', cat:'stk', src:'cnbc', key:'CRM', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'adbe', ko:'어도비', en:'Adobe', tk:'ADBE', cat:'stk', src:'cnbc', key:'ADBE', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'ibm', ko:'IBM', en:'IBM', tk:'IBM', cat:'stk', src:'cnbc', key:'IBM', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'now', ko:'서비스나우', en:'ServiceNow', tk:'NOW', cat:'stk', src:'cnbc', key:'NOW', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'pltr', ko:'팔란티어', en:'Palantir', tk:'PLTR', cat:'stk', src:'cnbc', key:'PLTR', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'arm', ko:'ARM', en:'Arm Holdings', tk:'ARM', cat:'stk', src:'cnbc', key:'ARM', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'snow', ko:'스노플레이크', en:'Snowflake', tk:'SNOW', cat:'stk', src:'cnbc', key:'SNOW', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'dell', ko:'델 테크놀로지', en:'Dell Technologies', tk:'DELL', cat:'stk', src:'cnbc', key:'DELL', dp:2, unit:'USD', badge:'US', mk:'US', al:['델'] },

  { id:'intc', ko:'인텔', en:'Intel', tk:'INTC', cat:'stk', src:'cnbc', key:'INTC', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'qcom', ko:'퀄컴', en:'Qualcomm', tk:'QCOM', cat:'stk', src:'cnbc', key:'QCOM', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'txn', ko:'텍사스인스트루먼트', en:'Texas Instruments', tk:'TXN', cat:'stk', src:'cnbc', key:'TXN', dp:2, unit:'USD', badge:'US', mk:'US', al:['텍사스인스트루먼트','TI'] },
  { id:'amat', ko:'어플라이드머티리얼즈', en:'Applied Materials', tk:'AMAT', cat:'stk', src:'cnbc', key:'AMAT', dp:2, unit:'USD', badge:'US', mk:'US', al:['어플라이드'] },
  { id:'lrcx', ko:'램리서치', en:'Lam Research', tk:'LRCX', cat:'stk', src:'cnbc', key:'LRCX', dp:2, unit:'USD', badge:'US', mk:'US', al:['램리서치'] },
  { id:'klac', ko:'KLA', en:'KLA', tk:'KLAC', cat:'stk', src:'cnbc', key:'KLAC', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'adi', ko:'아날로그디바이시스', en:'Analog Devices', tk:'ADI', cat:'stk', src:'cnbc', key:'ADI', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'mrvl', ko:'마벨테크놀로지', en:'Marvell Technology', tk:'MRVL', cat:'stk', src:'cnbc', key:'MRVL', dp:2, unit:'USD', badge:'US', mk:'US', al:['마벨'] },
  { id:'nxpi', ko:'NXP반도체', en:'NXP Semiconductors', tk:'NXPI', cat:'stk', src:'cnbc', key:'NXPI', dp:2, unit:'USD', badge:'US', mk:'US', al:['NXP'] },
  { id:'mpwr', ko:'모노리식파워', en:'Monolithic Power', tk:'MPWR', cat:'stk', src:'cnbc', key:'MPWR', dp:2, unit:'USD', badge:'US', mk:'US', al:['모노리식'] },

  { id:'jpm', ko:'JP모건체이스', en:'JPMorgan Chase', tk:'JPM', cat:'stk', src:'cnbc', key:'JPM', dp:2, unit:'USD', badge:'US', mk:'US', al:['JP모건','제이피모건'] },
  { id:'bac', ko:'뱅크오브아메리카', en:'Bank of America', tk:'BAC', cat:'stk', src:'cnbc', key:'BAC', dp:2, unit:'USD', badge:'US', mk:'US', al:['뱅크오브아메리카','BOA'] },
  { id:'wfc', ko:'웰스파고', en:'Wells Fargo', tk:'WFC', cat:'stk', src:'cnbc', key:'WFC', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'c', ko:'씨티그룹', en:'Citigroup', tk:'C', cat:'stk', src:'cnbc', key:'C', dp:2, unit:'USD', badge:'US', mk:'US', al:['씨티'] },
  { id:'gs', ko:'골드만삭스', en:'Goldman Sachs', tk:'GS', cat:'stk', src:'cnbc', key:'GS', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'brkb', ko:'버크셔해서웨이', en:'Berkshire Hathaway', tk:'BRK.B', cat:'stk', src:'cnbc', key:'BRK.B', dp:2, unit:'USD', badge:'US', mk:'US', ysym:'BRK-B', al:['버크셔','버크셔 해서웨이','BRK-B'] },
  { id:'ms', ko:'모간스탠리', en:'Morgan Stanley', tk:'MS', cat:'stk', src:'cnbc', key:'MS', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'v', ko:'비자', en:'Visa', tk:'V', cat:'stk', src:'cnbc', key:'V', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'ma', ko:'마스터카드', en:'Mastercard', tk:'MA', cat:'stk', src:'cnbc', key:'MA', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'axp', ko:'아메리칸익스프레스', en:'American Express', tk:'AXP', cat:'stk', src:'cnbc', key:'AXP', dp:2, unit:'USD', badge:'US', mk:'US', al:['아멕스'] },
  { id:'pypl', ko:'페이팔', en:'PayPal', tk:'PYPL', cat:'stk', src:'cnbc', key:'PYPL', dp:2, unit:'USD', badge:'US', mk:'US' },

  { id:'lly', ko:'일라이릴리', en:'Eli Lilly', tk:'LLY', cat:'stk', src:'cnbc', key:'LLY', dp:2, unit:'USD', badge:'US', mk:'US', al:['릴리'] },
  { id:'jnj', ko:'존슨앤존슨', en:'Johnson & Johnson', tk:'JNJ', cat:'stk', src:'cnbc', key:'JNJ', dp:2, unit:'USD', badge:'US', mk:'US', al:['존슨앤드존슨'] },
  { id:'unh', ko:'유나이티드헬스', en:'UnitedHealth', tk:'UNH', cat:'stk', src:'cnbc', key:'UNH', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'pfe', ko:'화이자', en:'Pfizer', tk:'PFE', cat:'stk', src:'cnbc', key:'PFE', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'mrk', ko:'머크', en:'Merck', tk:'MRK', cat:'stk', src:'cnbc', key:'MRK', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'abbv', ko:'애브비', en:'AbbVie', tk:'ABBV', cat:'stk', src:'cnbc', key:'ABBV', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'tmo', ko:'써모피셔', en:'Thermo Fisher', tk:'TMO', cat:'stk', src:'cnbc', key:'TMO', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'amgn', ko:'암젠', en:'Amgen', tk:'AMGN', cat:'stk', src:'cnbc', key:'AMGN', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'gild', ko:'길리어드', en:'Gilead Sciences', tk:'GILD', cat:'stk', src:'cnbc', key:'GILD', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'cost', ko:'코스트코', en:'Costco', tk:'COST', cat:'stk', src:'cnbc', key:'COST', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'wmt', ko:'월마트', en:'Walmart', tk:'WMT', cat:'stk', src:'cnbc', key:'WMT', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'hd', ko:'홈디포', en:'Home Depot', tk:'HD', cat:'stk', src:'cnbc', key:'HD', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'mcd', ko:'맥도날드', en:'McDonald\'s', tk:'MCD', cat:'stk', src:'cnbc', key:'MCD', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'nke', ko:'나이키', en:'Nike', tk:'NKE', cat:'stk', src:'cnbc', key:'NKE', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'sbux', ko:'스타벅스', en:'Starbucks', tk:'SBUX', cat:'stk', src:'cnbc', key:'SBUX', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'pg', ko:'P&G', en:'Procter & Gamble', tk:'PG', cat:'stk', src:'cnbc', key:'PG', dp:2, unit:'USD', badge:'US', mk:'US', al:['피앤지'] },
  { id:'ko', ko:'코카콜라', en:'Coca-Cola', tk:'KO', cat:'stk', src:'cnbc', key:'KO', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'pep', ko:'펩시코', en:'PepsiCo', tk:'PEP', cat:'stk', src:'cnbc', key:'PEP', dp:2, unit:'USD', badge:'US', mk:'US', al:['펩시'] },
  { id:'dis', ko:'디즈니', en:'Walt Disney', tk:'DIS', cat:'stk', src:'cnbc', key:'DIS', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'nflx', ko:'넷플릭스', en:'Netflix', tk:'NFLX', cat:'stk', src:'cnbc', key:'NFLX', dp:2, unit:'USD', badge:'US', mk:'US' },

  { id:'xom', ko:'엑슨모빌', en:'Exxon Mobil', tk:'XOM', cat:'stk', src:'cnbc', key:'XOM', dp:2, unit:'USD', badge:'US', mk:'US', al:['엑슨'] },
  { id:'cvx', ko:'셰브론', en:'Chevron', tk:'CVX', cat:'stk', src:'cnbc', key:'CVX', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'cop', ko:'코노코필립스', en:'ConocoPhillips', tk:'COP', cat:'stk', src:'cnbc', key:'COP', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'cat', ko:'캐터필러', en:'Caterpillar', tk:'CAT', cat:'stk', src:'cnbc', key:'CAT', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'ba', ko:'보잉', en:'Boeing', tk:'BA', cat:'stk', src:'cnbc', key:'BA', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'ge', ko:'GE에어로스페이스', en:'GE Aerospace', tk:'GE', cat:'stk', src:'cnbc', key:'GE', dp:2, unit:'USD', badge:'US', mk:'US', al:['GE'] },
  { id:'hon', ko:'허니웰', en:'Honeywell', tk:'HON', cat:'stk', src:'cnbc', key:'HON', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'rtx', ko:'RTX', en:'RTX', tk:'RTX', cat:'stk', src:'cnbc', key:'RTX', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'lmt', ko:'록히드마틴', en:'Lockheed Martin', tk:'LMT', cat:'stk', src:'cnbc', key:'LMT', dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'ups', ko:'UPS', en:'United Parcel Service', tk:'UPS', cat:'stk', src:'cnbc', key:'UPS', dp:2, unit:'USD', badge:'US', mk:'US' },

  /* 원자재 — 금·은은 CNBC 현물(XAU=·XAG=, $/oz) 시세·등락·차트, 에너지·구리는 선물 탭과 같은 심볼 */
  { id:'gold',     ko:'국제 금',           en:'Gold Spot',          tk:'XAU/USD',  cat:'cmd', src:'cnbc', key:'XAU=',   dp:2, unit:'USDoz', badge:'CMD', mk:'FX', al:['금','금값','국제금','골드'] },
  { id:'silver',   ko:'국제 은',           en:'Silver Spot',        tk:'XAG/USD',  cat:'cmd', src:'cnbc', key:'XAG=',   dp:2, unit:'USDoz', badge:'CMD', mk:'FX', al:['은','은값','실버'] },

  /* 환율 — 중요도 순: 핵심 원화·지수 → 주요국 원화 환율 → 해외 교차 환율 */
  { id:'usdkrw',   ko:'원/달러',           en:'USD/KRW',            tk:'USDKRW',   cat:'fx', src:'cnbc', key:'KRW=',   dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['달러','환율','원달러','달러원'] },
  { id:'jpy100',   ko:'100엔/원',          en:'JPY/KRW (x100)',     tk:'JPYKRW',   cat:'fx', src:'derive', key:'jpy100',dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['엔화','엔','100엔'] },
  { id:'eurkrw',   ko:'유로/원',           en:'EUR/KRW',            tk:'EURKRW',   cat:'fx', src:'derive', key:'eurkrw',dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['유로'] },
  { id:'cnykrw',   ko:'위안/원',           en:'CNY/KRW',            tk:'CNYKRW',   cat:'fx', src:'derive', key:'cnykrw',dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['위안','중국환율'] },
  { id:'dxy',      ko:'달러인덱스',        en:'Dollar Index',       tk:'DXY',      cat:'fx', src:'cnbc', key:'.DXY',   dp:3, unit:'P',   badge:'FX', mk:'FX', al:['달러지수','dxy'] },

  { id:'gbpkrw',   ko:'파운드/원',         en:'GBP/KRW',            tk:'GBPKRW',   cat:'fx', src:'derive', key:'gbpkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['파운드','영국','gbp'] },
  { id:'audkrw',   ko:'호주달러/원',       en:'AUD/KRW',            tk:'AUDKRW',   cat:'fx', src:'derive', key:'audkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['호주','호주달러','aud'] },
  { id:'cadkrw',   ko:'캐나다달러/원',     en:'CAD/KRW',            tk:'CADKRW',   cat:'fx', src:'derive', key:'cadkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['캐나다','캐나다달러','cad'] },
  { id:'chfkrw',   ko:'스위스프랑/원',     en:'CHF/KRW',            tk:'CHFKRW',   cat:'fx', src:'derive', key:'chfkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['스위스','프랑','스위스프랑','chf'] },
  { id:'hkdkrw',   ko:'홍콩달러/원',       en:'HKD/KRW',            tk:'HKDKRW',   cat:'fx', src:'derive', key:'hkdkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['홍콩','홍콩달러','hkd'] },
  { id:'sgdkrw',   ko:'싱가포르/원',       en:'SGD/KRW',            tk:'SGDKRW',   cat:'fx', src:'derive', key:'sgdkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['싱가포르','싱가폴','sgd'] },
  { id:'twdkrw',   ko:'대만달러/원',       en:'TWD/KRW',            tk:'TWDKRW',   cat:'fx', src:'derive', key:'twdkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['대만','대만달러','twd'] },
  { id:'thdkrw',   ko:'태국 바트/원',      en:'THB/KRW',            tk:'THBKRW',   cat:'fx', src:'derive', key:'thdkrw', dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['태국','바트','thb'] },
  { id:'vnd100',   ko:'100베트남 동/원',   en:'VND/KRW (x100)',     tk:'VNDKRW',   cat:'fx', src:'derive', key:'vnd100',dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['베트남','동','브이엔디','vnd','100동'] },

  { id:'eurusd',   ko:'유로/달러',         en:'EUR/USD',            tk:'EURUSD',   cat:'fx', src:'cnbc', key:'EUR=',   dp:4, unit:'P',   badge:'FX', mk:'FX' },
  { id:'usdjpy',   ko:'달러/엔',           en:'USD/JPY',            tk:'USDJPY',   cat:'fx', src:'cnbc', key:'JPY=',   dp:2, unit:'P',   badge:'FX', mk:'FX', al:['달러엔'] },
  { id:'gbpusd',   ko:'파운드/달러',       en:'GBP/USD',            tk:'GBPUSD',   cat:'fx', src:'cnbc', key:'GBP=',   dp:4, unit:'P',   badge:'FX', mk:'FX', al:['파운드'] },

  /* 암호화폐 */
  { id:'btc',      ko:'비트코인',          en:'Bitcoin',            tk:'BTC',      cat:'coin', src:'coin', key:'BTC',   dp:0, unit:'KRW', badge:'COIN', mk:'CRYPTO', al:['비트','btc'] },
  { id:'eth',      ko:'이더리움',          en:'Ethereum',           tk:'ETH',      cat:'coin', src:'coin', key:'ETH',   dp:0, unit:'KRW', badge:'COIN', mk:'CRYPTO', al:['이더','eth'] },
  { id:'xrp',      ko:'리플',              en:'XRP',                tk:'XRP',      cat:'coin', src:'coin', key:'XRP',   dp:0, unit:'KRW', badge:'COIN', mk:'CRYPTO', al:['엑스알피','ripple'] },
  { id:'sol',      ko:'솔라나',            en:'Solana',             tk:'SOL',      cat:'coin', src:'coin', key:'SOL',   dp:0, unit:'KRW', badge:'COIN', mk:'CRYPTO' },
  { id:'doge',     ko:'도지코인',          en:'Dogecoin',           tk:'DOGE',     cat:'coin', src:'coin', key:'DOGE',  dp:0, unit:'KRW', badge:'COIN', mk:'CRYPTO', al:['도지','doge'] },
  { id:'usdt',     ko:'테더',              en:'Tether',             tk:'USDT',     cat:'coin', src:'coin', key:'USDT',  dp:1, unit:'KRW', badge:'COIN', mk:'CRYPTO', al:['테더','usdt'] },

  /* 채권·금리 */
  { id:'us10y',    ko:'미국채 10년',       en:'US 10Y Yield',       tk:'US10Y',    cat:'bond', src:'cnbc', key:'US10Y', dp:3, unit:'PCT', badge:'BOND', mk:'BOND', al:['미국10년물','국채10년','금리'] },
  { id:'us2y',     ko:'미국채 2년',        en:'US 2Y Yield',        tk:'US2Y',     cat:'bond', src:'cnbc', key:'US2Y',  dp:3, unit:'PCT', badge:'BOND', mk:'BOND', al:['미국2년물','단기금리'] },
  { id:'us30y',    ko:'미국채 30년',       en:'US 30Y Yield',       tk:'US30Y',    cat:'bond', src:'cnbc', key:'US30Y', dp:3, unit:'PCT', badge:'BOND', mk:'BOND', al:['미국30년물','장기금리'] },
  { id:'us5y',     ko:'미국채 5년',        en:'US 5Y Yield',        tk:'US5Y',     cat:'bond', src:'cnbc', key:'US5Y',  dp:3, unit:'PCT', badge:'BOND', mk:'BOND' },
  { id:'us3m',     ko:'미국채 3개월',      en:'US 3M Yield',        tk:'US3M',     cat:'bond', src:'cnbc', key:'US3M',  dp:3, unit:'PCT', badge:'BOND', mk:'BOND', al:['미국3개월','단기채'] },
];

/* Yahoo 심볼 (차트·스파크라인·검색 조회) */
const YSYM = {
  spx:'^GSPC', ixic:'^IXIC', ndx:'^NDX', dji:'^DJI', rut:'^RUT', sox:'^SOX', vix:'^VIX',
  n225:'^N225', hsi:'^HSI', twii:'^TWII', ssec:'000001.SS', sx5e:'^STOXX50E', ftse:'^FTSE', dax:'^GDAXI',
  nqf:'NQ=F', esf:'ES=F', ymf:'YM=F', nkf:'NIY=F', rtyf:'RTY=F', hsif:'^HSI',
  goldf:'GC=F', silverf:'SI=F', platinum:'PL=F', palladium:'PA=F', rb:'RB=F', ho:'HO=F',
  corn:'ZC=F', soybean:'ZS=F', wheat:'ZW=F', coffee:'KC=F', sugar:'SB=F', cotton:'CT=F', cocoa:'CC=F', ojuice:'OJ=F', cattle:'LE=F', hogs:'HE=F',
  us30f:'ZB=F', us10f:'ZN=F', us5f:'ZF=F', us2f:'ZT=F', eurofx:'6E=F', jpyfx:'6J=F', gbpfx:'6B=F',
  kospi:'^KS11', kosdaq:'^KQ11', kospi200:'^KS200',
  samsung:'005930.KS', hynix:'000660.KS', hyundai:'005380.KS', kia:'000270.KS',
  naver:'035420.KS', kakao:'035720.KS', celltrion:'068270.KS', ecopro:'086520.KQ',
  nvda:'NVDA', aapl:'AAPL', msft:'MSFT', amzn:'AMZN', googl:'GOOGL', meta:'META',
  tsla:'TSLA', tsm:'TSM', avgo:'AVGO', amd:'AMD', brkb:'BRK-B',
  gold:'GC=F', silver:'SI=F', copper:'HG=F', wti:'CL=F', brent:'BZ=F', ng:'NG=F',
  usdkrw:'KRW=X', jpy100:'JPYKRW=X', eurkrw:'EURKRW=X', cnykrw:'CNYKRW=X',
  gbpkrw:'GBPKRW=X', audkrw:'AUDKRW=X', cadkrw:'CADKRW=X', chfkrw:'CHFKRW=X',
  hkdkrw:'HKDKRW=X', sgdkrw:'SGDKRW=X', twdkrw:'TWDKRW=X', thdkrw:'THBKRW=X', vnd100:'VNDKRW=X',
  dxy:'DX-Y.NYB', eurusd:'EURUSD=X', usdjpy:'JPY=X', gbpusd:'GBP=X',
  us10y:'^TNX', us2y:'', us30y:'^TYX', us5y:'^FVX', us3m:'^IRX',
  btc:'BTC-USD', eth:'ETH-USD', xrp:'XRP-USD', sol:'SOL-USD', doge:'DOGE-USD', usdt:'USDT-USD',
  /* v4.9.9g · 미국 주식 61종 — Yahoo 1d/15m 스파크로 미장 탭·반도체 탭·관심종목 캡처의 빈칸을 채운다 */
  mu:'MU', asml:'ASML', orcl:'ORCL', crm:'CRM', adbe:'ADBE', ibm:'IBM', now:'NOW', pltr:'PLTR', arm:'ARM',
  snow:'SNOW', dell:'DELL', intc:'INTC', qcom:'QCOM', txn:'TXN', amat:'AMAT', lrcx:'LRCX', klac:'KLAC', adi:'ADI',
  mrvl:'MRVL', nxpi:'NXPI', mpwr:'MPWR', jpm:'JPM', bac:'BAC', wfc:'WFC', c:'C', gs:'GS', ms:'MS', v:'V', ma:'MA',
  axp:'AXP', pypl:'PYPL', lly:'LLY', jnj:'JNJ', unh:'UNH', pfe:'PFE', mrk:'MRK', abbv:'ABBV', tmo:'TMO', amgn:'AMGN',
  gild:'GILD', cost:'COST', wmt:'WMT', hd:'HD', mcd:'MCD', nke:'NKE', sbux:'SBUX', pg:'PG', ko:'KO', pep:'PEP',
  dis:'DIS', nflx:'NFLX', xom:'XOM', cvx:'CVX', cop:'COP', cat:'CAT', ba:'BA', ge:'GE', hon:'HON', rtx:'RTX',
  lmt:'LMT', ups:'UPS',
};

const COIN_KRW = { btc:'BTC', eth:'ETH', xrp:'XRP', sol:'SOL', doge:'DOGE', usdt:'USDT' };
const COIN_USD = { btc:'BTC-USD', eth:'ETH-USD', xrp:'XRP-USD', sol:'SOL-USD', doge:'DOGE-USD', usdt:'USDT-USD' };

const DEFAULT_WATCH = ['btc','kospi','samsung','ixic','usdkrw','gold','nvda','spx'];

/* ── 저장소 ───────────────────────────────────────────── */
const LS = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (_) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) {} },
};
const KEY = { set: 'ml.settings.3', watch: 'ml.watch.3', custom: 'ml.custom.3', recent: 'ml.recent.3', cache: 'ml.cache.3', order: 'ml.order.1', catorder: 'ml.catorder.2', coinex: 'ml.coinex.1' };   /* v4.9.9d · catorder.2 — 새 기본 탭 순서를 기존 기기에도 바로 적용 */

/* ── 상태 ─────────────────────────────────────────────── */
const state = {
  quotes: {},          // id → {p,c,pc,prev,open,high,low,vol,ts,src,delayed,mst}
  sparks: {},          // id → [값…]
  usd: {},             // 코인 달러 {btc:{p,ch,pc}, ...}
  settings: (function () {
    const s0 = Object.assign({ colors:'kr', theme:'dark', refresh:5000, chartType:'candle' }, LS.get(KEY.set, {}));
    /* v4.10.5 · 예전 숫자 주기(3000·5000·10000 ms 등) → 자동(5초) / 수동(0) 2단계로 마이그레이션 */
    s0.refresh = Number(s0.refresh) === 0 ? 0 : 5000;
    return s0;
  })(),
  watch: LS.get(KEY.watch, null) || DEFAULT_WATCH.slice(),
  custom: LS.get(KEY.custom, {}) || {},
  recent: LS.get(KEY.recent, []) || [],
  tab: 'idx',
  nav: 'home',
  lastOk: null,
  online: true,
  cachedAt: 0,
  lastChartErr: '',
  krx: null,
  jinaDown: 0,
  sparkAt: {},
  reorder: false,      // v4.4.0 · 종목 순서 편집 모드
  catSel: 'watch',     // v4.5.0 · 순서 편집 바에서 고른 상단 탭(◀ ▶ 로 옮긴다)
};
/* v4.10.5 · 자동 갱신 기본 주기 = 5초 (수동은 0) — 마이그레이션 결과를 바로 저장 */
const AUTO_REFRESH_MS = 5000;
LS.set(KEY.set, state.settings);

const CHANGE_SRC = { cnbc:'CNBC', nidx:'네이버', nstk:'네이버', coin:'업비트', coinall:'업비트', gold:'gold-api', ysym:'Yahoo', derive:'계산', inv:'인베스팅' };

/* ── 유틸 ─────────────────────────────────────────────── */
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);

function num(v) {
  if (v == null) return NaN;
  if (typeof v === 'number') return v;
  const s = String(v).trim();
  if (!s) return NaN;
  if (/^(unch(anged)?|n\/?a|-|--)$/i.test(s)) return /^unch/i.test(s) ? 0 : NaN;
  const n = parseFloat(s.replace(/[,\s%₩$원]/g, ''));
  return Number.isFinite(n) ? n : NaN;
}
function fmt(v, dp = 2) {
  if (!isNum(v)) return '–';
  return v.toLocaleString('ko-KR', { minimumFractionDigits: dp, maximumFractionDigits: dp });
}
function sign(v) { return v > 0 ? '+' : v < 0 ? '' : ''; }
function arrowOf(v) { return v > 0 ? '▲' : v < 0 ? '▼' : '–'; }
function dirOf(v) { return v > 0 ? 'up' : v < 0 ? 'down' : 'flat'; }
function pctText(v) { return isNum(v) ? (v > 0 ? '+' : '') + v.toFixed(2) + '%' : '–'; }
function absText(v, dp = 2) { return isNum(v) ? fmt(Math.abs(v), dp) : '–'; }

const PRE = { KRW:'', USD:'$', USDoz:'$', USDbbl:'$', USDlb:'$', USDmmbtu:'$', USDbu:'$', USDgal:'$', USDt:'$', USDxbu:'', USDxlb:'', PCT:'', P:'', };
const SUF = { KRW:'원', USD:'', USDoz:'/oz', USDbbl:'/bbl', USDlb:'/lb', USDmmbtu:'/MMBtu', USDbu:'/bu', USDgal:'/gal', USDt:'/t', USDxbu:'¢/bu', USDxlb:'¢/lb', PCT:'%', P:'' };
/* 농산물 9종처럼 센트(¢)로 호가되는 단위 — 원화 환산 시 100으로 나눠 달러로 바꾼 뒤 환율을 곱한다 */
const isCentUnit = (u) => u === 'USDxbu' || u === 'USDxlb';
const centMark = (it) => (it && isCentUnit(it.unit) ? '¢' : '');

function priceHtml(it, v) {
  if (!isNum(v)) return '<span class="px">–</span>';
  const pre = PRE[it.unit] || '', suf = SUF[it.unit] || '';
  return `<span class="px">${pre}${fmt(v, it.dp)}<em style="font-size:.72em;font-weight:700;opacity:.62;margin-left:1px">${suf}</em></span>`;
}
/* v4.11.4 · 극소 코인(SHIB 0.00441원 등)은 유효숫자 4자리 이상이 되도록 소수점 자리를 자동 확대 */
function coinSigDp(v) {
  const a = Math.abs(num(v));
  if (!(a > 0) || a >= 1) return NaN;
  return Math.min(10, Math.max(2, 3 - Math.floor(Math.log10(a))));
}
function dpOf(it, v) {
  if (it.cat === 'coin' && isNum(v)) {
    if (v > 0 && v < 1) return coinSigDp(v);
    return v < 100 ? 2 : v < 1000 ? 1 : (it.dp || 0);
  }
  return it.dp;
}
function pricePlain(it, v) {
  if (!isNum(v)) return '–';
  return (PRE[it.unit] || '') + fmt(v, dpOf(it, v)) + (SUF[it.unit] || '');
}
function changePair(it, q) {
  if (!q || !isNum(q.p)) return { cls:'flat', abs:'–', pct:'', txt:'–' };
  if (it.unit === 'PCT') {
    const bp = isNum(q.c) ? q.c * 100 : NaN;
    const abs = !isNum(bp) ? '–' : Math.abs(bp) < 0.05 ? '보합' : `${arrowOf(bp)} ${fmt(Math.abs(bp), 1)}bp`;
    return { cls: dirOf(bp), abs, pct:'', txt:abs };
  }
  const aC = Math.abs(num(q.c));
  const absDp = it.cat === 'coin' ? (aC > 0 && aC < 1 ? coinSigDp(aC) : aC < 10 ? 2 : aC < 100 ? 1 : 0) : dpOf(it, q.p);
  const abs = isNum(q.c) ? (q.c === 0 ? '보합' : `${arrowOf(q.c)} ${fmt(Math.abs(q.c), absDp)}`) : '';
  const pct = (isNum(q.pc) && !(q.c === 0)) ? `${q.pc > 0 ? '+' : ''}${q.pc.toFixed(2)}%` : '';
  return { cls: dirOf(q.c), abs, pct, txt: (abs + ' ' + pct).trim() };
}
function fmtVol(v) {
  if (!isNum(v) || v <= 0) return '–';
  const L = (window.ML && ML.lang()) || 'ko';
  if (L === 'ko') {
    if (v >= 1e8) return (v / 1e8).toFixed(2) + '억';
    if (v >= 1e4) return (v / 1e4).toFixed(1) + '만';
    return fmt(v, 0);
  }
  if (v >= 1e9) return (v / 1e9).toFixed(2) + 'B';
  if (v >= 1e6) return (v / 1e6).toFixed(2) + 'M';
  if (v >= 1e3) return (v / 1e3).toFixed(1) + 'K';
  return fmt(v, 0);
}

function signedPrice(it, v) {
  if (!isNum(v)) return '–';
  const pre = PRE[it.unit] || '', suf = SUF[it.unit] || '';
  const sign = v > 0 ? '+' : v < 0 ? '-' : '';
  const aV = Math.abs(v);
  const dp = it.cat === 'coin' ? (aV > 0 && aV < 1 ? coinSigDp(aV) : aV < 10 ? 2 : aV < 100 ? 1 : 0) : dpOf(it, v);
  return `${sign}${pre}${fmt(Math.abs(v), dp)}${suf}`;
}

/* ═════════ v4.11.4 · ⚠️ 이상값 주의 — 스테이블코인 KRW 괴리 · 등락 ±30% 초과 ═════════
   · SHIB 0.00441원처럼 극소 가격은 coinSigDp 로 유효숫자 4자리 이상 표시
   · 스테이블코인(USDT·USDC·USDS …)이 원/달러 환율과 ±5% 넘게 괴리하면 '이상값 괴리'
   · 어떤 종목이든 등락률이 ±30% 를 넘으면 '이상값' 배지 — 실제 거래가와 다를 수 있음을 알린다 */
const STABLE_SYMS = new Set(['USDT','USDC','USDS','DAI','TUSD','USDE','FDUSD','PYUSD','USD1','USDP','GUSD','USDD','FRAX','CRVUSD','RLUSD','USDT0','USDJ','XUSD','USDX','BUSD','USDR','EURC','EURT']);
function stableSymOf(it) {
  if (!it || it.cat !== 'coin') return false;
  const s = String(it.key || it.tk || '').replace(/^KRW-/i, '').toUpperCase();
  if (STABLE_SYMS.has(s)) return true;
  return /스테이블|stable/i.test(String(it.ko || '') + ' ' + String(it.en || ''));
}
function anomFxKrw() {
  const q = state.quotes && state.quotes.usdkrw;
  const v = num(q && q.p);
  if (v > 0) return v;
  return (typeof OV !== 'undefined' && OV && num(OV.usdkrw) > 0) ? num(OV.usdkrw) : NaN;
}
function anomOf(it, q) {
  if (!it || !q || !isNum(q.p) || q.p <= 0) return null;
  /* 스테이블코인 KRW 괴리를 먼저 본다 — USDS 4,333원(환율 1,344원 대비 +222%)처럼 원인이 분명한 값 */
  if (stableSymOf(it)) {
    const fx = anomFxKrw();
    if (fx > 0) {
      const dev = (q.p / fx - 1) * 100;
      if (Math.abs(dev) > 5) return { key: 'depeg', dev, fx };
    }
  }
  const pc = num(q.pc);
  if (isNum(pc) && Math.abs(pc) > 30) return { key: 'jump', pc };
  return null;
}
function anomShort(a) { return a && a.key === 'depeg' ? '이상값 괴리' : '이상값'; }
function anomWhy(a) {
  if (!a) return '';
  if (a.key === 'depeg') return `이상값 주의 · 스테이블코인인데 원/달러 환율 대비 ${a.dev > 0 ? '+' : ''}${a.dev.toFixed(1)}% 괴리 (기준 환율 ${fmt(a.fx, 0)}원)`;
  return `이상값 주의 · 등락률 ${a.pc > 0 ? '+' : ''}${a.pc.toFixed(2)}% (±30% 초과)`;
}
function anomBadgeHtml(it, q) {
  const a = anomOf(it, q);
  if (!a) return '';
  return `<span class="anom" title="${escAttr(anomWhy(a))}">⚠ ${escHtml(anomShort(a))}</span>`;
}
function anomWarnHtml(it, q) {
  const a = anomOf(it, q);
  if (!a) return '';
  return `<div class="d-anom" role="note">⚠️ ${escHtml(anomWhy(a))} · 실제 거래가와 다를 수 있어요</div>`;
}

/* 시간 ── */
const TZ = { KR:'Asia/Seoul', JP:'Asia/Tokyo', HK:'Asia/Hong_Kong', TW:'Asia/Taipei', CN:'Asia/Shanghai', EU:'Europe/London', US:'America/New_York', BOND:'America/New_York', FUT:'America/New_York', CRYPTO:'Asia/Seoul', FX:'Asia/Seoul' };
const clockFmt = new Intl.DateTimeFormat('ko-KR', { timeZone:'Asia/Seoul', hour:'2-digit', minute:'2-digit', second:'2-digit', hour12:false });
function hm(ms) { const d = new Date(ms); return String(d.getHours()).padStart(2,'0') + ':' + String(d.getMinutes()).padStart(2,'0'); }
function md(ms) { const d = new Date(ms); return `${d.getMonth()+1}/${d.getDate()}`; }
function mdhm(ms) { return md(ms) + ' ' + hm(ms); }
/* v4.12.10 · HH:MM:SS (KST) — 인베스팅닷컴 CFD 기준 시각 표기 */
function hmsKst(ms) {
  if (!(ms > 0)) return '–';
  const d = new Date(ms + 9 * 3600e3);
  const p = (n) => String(n).padStart(2, '0');
  return p(d.getUTCHours()) + ':' + p(d.getUTCMinutes()) + ':' + p(d.getUTCSeconds());
}
function msKst(y, mo, d, h = 0, mi = 0, s = 0) { return Date.UTC(y, mo - 1, d, h, mi, s) - 9 * 3600e3; }
function tzClock(tz) {
  const f = new Intl.DateTimeFormat('en-US', { timeZone: tz, weekday:'short', hour:'2-digit', minute:'2-digit', hour12:false });
  const p = Object.fromEntries(f.formatToParts(new Date()).map(x => [x.type, x.value]));
  const dow = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].indexOf(p.weekday);
  const mins = (parseInt(p.hour, 10) % 24) * 60 + parseInt(p.minute, 10);
  return { dow, mins, weekend: dow === 0 || dow === 6 };
}
/* 넥스트레이드(NXT) 프리·애프터마켓이 지금 살아 있는지 — 네이버가 준 세션 정보가 기준 */
function nxtLive(it) {
  const q = state.quotes[it.id];
  const nx = q && q.nx;
  if (!nx || nx.status !== 'OPEN' || !(nx.p > 0)) return null;
  if (nx.ts && Date.now() - nx.ts > 15 * 60e3) return null;   // 오래된 시세로 배지를 띄우지 않는다
  const t = tzClock(TZ.KR);
  if (t.weekend) return null;
  if (t.mins >= 540 && t.mins < 930) return null;              // 정규장에는 '장중'을 쓴다
  // 네이버가 장 마감 후에도 OPEN을 남기는 경우를 막는 시간대 울타리(프리 08:00~08:50 · 애프터 15:30~20:00)
  const win = nx.sess === 'pre' ? (t.mins >= 478 && t.mins < 535) : (t.mins >= 928 && t.mins < 1207);
  return win ? nx : null;
}
function nxtLabel(nx) { return nx && nx.sess === 'pre' ? 'NXT 프리' : 'NXT 애프터'; }
/* v4.8.30 · NXT 차트 마지막 봉 가격 — 프리·애프터 장중이면 NXT 현재가, 그날 NXT 마감(20:00) 후에는
   NXT 마감 확정가(overPrice), 그 밖(정규장 등)에는 일반 현재가(state.quotes.p)를 쓴다. */
function nxtLastPrice(it, refMs) {
  const q = state.quotes[it.id];
  if (!q) return NaN;
  const nx = q.nx;
  if (nx && nx.p > 0) {
    if (nx.status === 'OPEN') return nx.p;
    const np = tzParts(nx.ts || 0, TZ.KR);
    const rc = tzParts(isNum(refMs) ? refMs : Date.now(), TZ.KR);
    const same = np.y === rc.y && np.m === rc.m && np.d === rc.d;
    if (same && np.hh * 60 + np.mi >= 1200) return nx.p;
  }
  return q.p;
}
/* v4.9.9g · 국내선물(KIS) 마지막 거래 세션 — 워커 /kis/futures 의 sess 값 기준
   night_close = 야간장 마감(06:00) 후 · day_close = 평일 15:45 주간장 마감 직후(야간 개장 전) */
function futSessOf(q) {
  const s = q && q.sess;
  return (s === 'night_close' || s === 'night_live' || s === 'day_close' || s === 'day_live') ? s : '';
}
function futSessBadge(it, q) {
  if (!it || it.src !== 'cf_kis') return null;
  const s = futSessOf(q);
  if (s === 'night_close') return { key: s, label: '야간 마감', cls: 'nightc' };
  if (s === 'day_close') return { key: s, label: '주간 마감', cls: 'closed' };
  if (s === 'night_live') return { key: s, label: '야간', cls: 'open' };
  if (s === 'day_live') return { key: s, label: '장중', cls: 'open' };
  return null;
}
/* '2026-12-19 06:00' → '12/19 06:00' */
function futTmTxt(t) {
  const s = String(t || '');
  if (s.length < 16) return '';
  return s.slice(5, 7) + '/' + s.slice(8, 10) + ' ' + s.slice(11, 16);
}
/* 툴팁용 — '12/19 06:00 야간 마감 · 기준 782.55 (주간 마감)' */
function futSessTip(it, q) {
  const b = futSessBadge(it, q);
  if (!b) return '';
  const bits = [];
  const tm = futTmTxt(q && q.lastTradeAt);
  if (tm) bits.push(tm);
  bits.push(b.label);
  if (futSessOf(q) === 'night_close' && isNum(q.dayClose)) bits.push('기준 ' + pricePlain(it, q.dayClose) + ' (주간 마감)');
  return bits.join(' · ');
}
/* v4.12.5 · 외환·금·은 글로벌 세션 휴장 판정(뉴욕 시각 t) — 일요일 17:00 ET 개장 ~ 금요일 17:00 ET 마감 */
function fxSessionClosed(t) {
  return t.dow === 6 || (t.dow === 0 && t.mins < 17 * 60) || (t.dow === 5 && t.mins >= 17 * 60);
}
function marketState(it) {
  const q = state.quotes[it.id];
  const mk = it.mk;
  if (mk === 'CRYPTO') return { on:true, label:'24시간', cls:'open' };
  if (mk === 'FX') {
    /* v4.12.5 · 외환·금·은 글로벌 세션 — 일요일 17:00 뉴욕(한국 월요일 06~07시) 개장 ~ 금요일 17:00 뉴욕(한국 토요일 06~07시) 마감.
       예전엔 뉴욕 달력의 주말(일요일 하루 종일)을 휴장으로 봐서 한국 월요일 오전 정규장 시간에도 '주말 휴장'이 떴다. */
    const t = tzClock('America/New_York');
    if (fxSessionClosed(t)) return { on:false, label:'주말 휴장', cls:'closed' };
    return { on:true, label:'24시간', cls:'open' };
  }
  if (mk === 'KRX') {                       // 국내 선물: 주간 08:45~15:45 · 야간 18:00~06:00 (KST)
    const fs = futSessOf(q);                // v4.9.9g · 워커가 알려준 실제 마지막 거래 세션 우선
    if (fs === 'night_close') return { on:false, label:'야간 마감', cls:'nightc' };
    if (fs === 'day_close') return { on:false, label:'주간 마감', cls:'closed' };
    if (fs === 'night_live') return { on:true, label:'야간', cls:'open' };
    if (fs === 'day_live') return { on:true, label:'장중', cls:'open' };
    const t = tzClock(TZ.KR);
    if (t.weekend) return { on:false, label:'주말 휴장', cls:'closed' };
    if (t.mins >= 525 && t.mins < 945) return { on:true, label:'장중', cls:'open' };
    if (t.mins >= 1080 || t.mins < 300) return { on:true, label:'야간', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'FUT') {
    /* v4.12.10 · 인베스팅닷컴 CFD 종목은 '선물' 대신 실시간/마감 — CME 선물로 오해하지 않게 */
    if (it && it.cfd) return futOpenNow() ? { on:true, label:'실시간', cls:'open' } : { on:false, label:'마감', cls:'closed' };
    if (!futOpenNow()) return { on:false, label:'마감', cls:'closed' };   /* v4.11.4 · 주말 CME 휴장은 마감으로 */
    return { on:true, label:'선물', cls:'open' };
  }
  if (mk === 'BOND') {
    const t = tzClock('America/New_York');
    if (t.weekend) return { on:false, label:'휴장', cls:'closed' };
    if (t.mins >= 480 && t.mins < 1020) return { on:true, label:'장중', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'US') {
    const t = tzClock('America/New_York');
    if (t.weekend) return { on:false, label:'마감', cls:'closed' };
    if (t.mins >= 570 && t.mins < 960) return { on:true, label:'장중', cls:'open' };
    if (t.mins >= 240 && t.mins < 570) return { on:true, label:'장전', cls:'pre' };
    if (t.mins >= 960 && t.mins < 1200) return { on:true, label:'시간외', cls:'pre' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'KR') {
    const nx = nxtLive(it);
    if (nx) return { on:true, label:nxtLabel(nx), cls:'nxt' };
    const t = tzClock(TZ.KR);
    if (!t.weekend && t.mins >= 540 && t.mins < 930) return { on:true, label:'장중', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'JP') {
    const t = tzClock(TZ.JP);
    if (!t.weekend && t.mins >= 540 && t.mins < 900) return { on:true, label:'장중', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'HK') {
    const t = tzClock(TZ.HK);
    if (!t.weekend && t.mins >= 570 && t.mins < 960) return { on:true, label:'장중', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'TW') {                       // 대만증권거래소 09:00~13:30 (현지)
    const t = tzClock(TZ.TW);
    if (!t.weekend && t.mins >= 540 && t.mins < 810) return { on:true, label:'장중', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'CN') {
    const t = tzClock(TZ.CN);
    if (!t.weekend && t.mins >= 570 && t.mins < 900) return { on:true, label:'장중', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  if (mk === 'EU') {
    const t = tzClock(TZ.EU);
    if (!t.weekend && t.mins >= 480 && t.mins < 990) return { on:true, label:'장중', cls:'open' };
    return { on:false, label:'마감', cls:'closed' };
  }
  return { on:true, label:'시세', cls:'open' };
}

/* 초성 */
const CHO = ['ㄱ','ㄲ','ㄴ','ㄷ','ㄸ','ㄹ','ㅁ','ㅂ','ㅃ','ㅅ','ㅆ','ㅇ','ㅈ','ㅉ','ㅊ','ㅋ','ㅌ','ㅍ','ㅎ'];
function chosung(str) {
  let out = '';
  for (const ch of str) {
    const c = ch.charCodeAt(0);
    if (c >= 0xAC00 && c <= 0xD7A3) out += CHO[Math.floor((c - 0xAC00) / 588)];
    else out += ch;
  }
  return out;
}
const norm = (s) => String(s || '').toLowerCase().replace(/\s+/g, '');
/* v4.12.10 · 초성 매칭 공용 — 전역 검색·주식 목록(국장/미장)·코인 목록 검색이 같은 규칙을 쓴다 */
function choHit(names, q) {
  const s = String(q || '').trim();
  if (!/^[ㄱ-ㅎ]+$/.test(s)) return false;
  return (names || []).some(n => n && chosung(String(n)).includes(s));
}

/* ── 네트워크 ─────────────────────────────────────────── */
function withTimeout(p, ms, tag) {
  return new Promise((res, rej) => {
    const t = setTimeout(() => rej(new Error((tag || '요청') + ' 시간 초과')), ms);
    p.then(v => { clearTimeout(t); res(v); }, e => { clearTimeout(t); rej(e); });
  });
}
/* 요청 하나가 늘어지면 AbortController 로 실제 연결을 끊는다(대기만 하는 타임아웃 금지) */
function abortedFetch(url, ms, signal, tag) {
  const ctl = new AbortController();
  const kill = () => { try { ctl.abort(); } catch (_) {} };
  if (signal) { if (signal.aborted) kill(); else signal.addEventListener('abort', kill, { once: true }); }
  const tmr = setTimeout(() => { kill(); }, ms);
  return fetch(url, { cache: 'no-store', mode: 'cors', signal: ctl.signal })
    .finally(() => clearTimeout(tmr))
    .catch((e) => { throw (e && e.name === 'AbortError') ? new Error((tag || '요청') + ' 시간 초과') : e; });
}
async function getJSON(url, ms = 7000, signal) {
  const r = await abortedFetch(url, ms, signal, '시세');
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}
async function getText(url, ms = 20000, signal) {
  const r = await abortedFetch(url, ms, signal, '프록시');
  if (!r.ok) throw Object.assign(new Error('HTTP ' + r.status), { status:r.status });
  return r.text();
}

/* ── Cloudflare Worker 고속 프록시 (chartlive-proxy · v4.5.4) ──
   네이버·야후·CNBC를 서버사이드에서 그대로 중계한다. 응답 0.1~0.3초로 r.jina.ai(2~8초·분당 20회
   제한)의 지연·401·429 문제를 없앤다. 워커가 막히면 자동으로 기존 r.jina.ai 폴백으로 넘어간다. */
const CF_PROXY = 'https://chartlive-proxy.chartlive.workers.dev';
const CF_HOSTS = new Set(['m.stock.naver.com', 'api.stock.naver.com', 'polling.finance.naver.com', 'ac.stock.naver.com',
  'query1.finance.yahoo.com', 'query2.finance.yahoo.com', 'quote.cnbc.com', 'webapi.cnbc.com',
  'ts-api.cnbc.com', 'news.google.com', 'api.upbit.com']);
let cfDown = 0;
function cfEligible(url) { try { return CF_HOSTS.has(new URL(url, location.href).hostname); } catch (_) { return false; } }
/* 고속 프록시 — 8초 이상 기다리고(원 서버가 느린 경우 대비) 실패하면 0.3초 뒤 한 번 더 시도한다 */
async function cfFetch(url, ms = 12000) {
  const once = async () => {
    const r = await abortedFetch(CF_PROXY + '/proxy?url=' + encodeURIComponent(url) + '&ct=20', ms, null, '고속프록시');
    if (!r.ok) throw Object.assign(new Error('HTTP ' + r.status), { status: r.status });
    return r.text();
  };
  try { return await once(); }
  catch (e) {
    if (e && (e.status === 400 || e.status === 403 || e.status === 404)) throw e;   // 주소·호스트 문제는 재시도 무의미
    await new Promise(r => setTimeout(r, 300));
    return once();
  }
}
async function cfGetJSON(url, ms = 10000, signal) {
  const txt = await cfFetch(url, ms);
  return JSON.parse(txt);
}
/* 워커 자체 엔드포인트(/kis/trend·/dram·/news)는 프록시를 거치지 않고 바로 읽는다 */
async function mlApiJSON(path, ms = 14000) {
  const r = await abortedFetch(CF_PROXY + path, ms, null, '워커');
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}
/* 워커 POST — 번역처럼 본문을 보내야 하는 요청 (v4.8.0) */
async function mlApiPost(path, body, ms = 20000) {
  const ctl = new AbortController();
  const tmr = setTimeout(() => { try { ctl.abort(); } catch (_) {} }, ms);
  try {
    const r = await fetch(CF_PROXY + path, {
      method: 'POST', cache: 'no-store', mode: 'cors', signal: ctl.signal,
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(body || {}),
    });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  } finally { clearTimeout(tmr); }
}

/* r.jina.ai 프록시 큐 — 분당 20회 제한을 넘지 않게 직렬 처리 */
const jina = { q: [], busy:false, lastAt:0, cool:0 };
function jinaQueue(url, timeout = 22000, front = false) {
  return new Promise((resolve, reject) => {
    const job = { url, resolve, reject, timeout };
    if (front) jina.q.unshift(job); else jina.q.push(job);
    pumpJina();
  });
}
async function pumpJina() {
  if (jina.busy || !jina.q.length) return;
  const now = Date.now();
  if (now < jina.cool) { setTimeout(pumpJina, jina.cool - now); return; }
  jina.busy = true;
  const job = jina.q.shift();
  const gap = Math.max(0, 380 - (Date.now() - jina.lastAt));
  if (gap) await new Promise(r => setTimeout(r, gap));
  jina.lastAt = Date.now();
  try {
    const txt = await getText('https://r.jina.ai/' + job.url, job.timeout);
    if (/x-ratelimit|rate limit|Returned error 429|too many requests/i.test(txt.slice(0, 400)) && !/\{/.test(txt)) {
      throw Object.assign(new Error('프록시 제한'), { status:429 });
    }
    job.resolve(txt);
  } catch (e) {
    if (e && (e.status === 429 || e.status === 403)) {
      jina.cool = Date.now() + 25000;
      state.jinaDown = Date.now();
    } else if (e && e.status === 401) {
      // 프록시 인증/차단(IP 평판 등) — 잠시 쉬었다가 다시 시도해 요청 폭주를 막는다
      jina.cool = Date.now() + 60000;
      state.jinaDown = Date.now();
    }
    job.reject(e);
  } finally {
    jina.busy = false;
    setTimeout(pumpJina, 30);
  }
}
/* 화이트리스트 호스트는 고속 프록시 → 실패 시 r.jina.ai */
function jinaFetch(url, timeout = 22000, front = false) {
  if (cfEligible(url) && Date.now() >= cfDown) {
    /* 프록시는 최소 8초까지 기다린다(차트처럼 짧은 타임아웃을 넘겨도 원 서버 지연을 견디게) */
    return cfFetch(url, Math.min(Math.max(timeout, 8000), 12000)).catch((e) => {
      const st = e && e.status;
      if (st === 401 || st === 403 || st === 429 || st >= 500) cfDown = Date.now() + 45000;
      return jinaQueue(url, timeout, front);
    });
  }
  return jinaQueue(url, timeout, front);
}

/* jina 텍스트에서 JSON 객체/배열 추출 (중괄호·대괄호 짝 맞추기) */
function parseJsonText(text, marker) {
  let start = marker ? text.indexOf(marker) : -1;
  if (start < 0) start = text.indexOf('{');
  if (start < 0) throw new Error('응답 형식 오류');
  const stack = [];
  let inStr = false, esc = false;
  for (let i = start; i < text.length; i++) {
    const ch = text[i];
    if (inStr) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === '"') inStr = false;
      continue;
    }
    if (ch === '"') { inStr = true; continue; }
    if (ch === '{' || ch === '[') stack.push(ch);
    else if (ch === '}' || ch === ']') {
      stack.pop();
      if (!stack.length) return JSON.parse(text.slice(start, i + 1));
    }
  }
  throw new Error('응답 형식 오류');
}

/* ── 소스 1. CNBC (지수·선물·환율·금리·미국주식) ───────── */
const CNBC_MAP = {};
ITEMS.forEach(it => { if (it.src === 'cnbc') CNBC_MAP[it.key] = it.id; });
/* 화면에 따로 띄우지 않고 계산에만 쓰는 시세 */
const CNBC_EXTRA = { 'CNY=':'usdcny', '.KS11':'_ks11', '.KQ11':'_kq11', '.KS200':'_ks200',
  'AUD=':'usdaud', 'CAD=':'usdcad', 'CHF=':'usdchf', 'HKD=':'usdhkd',
  'SGD=':'usdsgd', 'TWD=':'usdtwd', 'THB=':'usdthb', 'VND=':'usdvnd' };
Object.entries(CNBC_EXTRA).forEach(([k, id]) => { CNBC_MAP[k] = id; });
const CNBC_SYMBOLS = Object.keys(CNBC_MAP);
function cnbcQuoteUrl(symbols) {
  return 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
    encodeURIComponent(symbols.join('|')) +
    '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';
}
/* CNBC mktcapView 문자열('3.306T'·'799.073B'·'22.5M') → 숫자(달러) */
function capNum(s) {
  const m = /^([\d.]+)\s*([TBMK]?)$/i.exec(String(s == null ? '' : s).trim());
  if (!m) return NaN;
  const n = parseFloat(m[1]);
  if (!Number.isFinite(n)) return NaN;
  const u = (m[2] || '').toUpperCase();
  return n * ({ T: 1e12, B: 1e9, M: 1e6, K: 1e3 }[u] || 1);
}
function applyCnbcList(j) {
  const list = j?.FormattedQuoteResult?.FormattedQuote;
  if (!Array.isArray(list) || !list.length) return 0;
  const pos = (v) => { const n = num(v); return n > 0 ? n : NaN; };
  let ok = 0;
  for (const q of list) {
    const id = CNBC_MAP[q.symbol];
    if (!id || q.code !== 0) continue;
    const p = num(q.last);
    if (!(p > 0)) continue;
    const c = num(q.change);
    const pc = num(q.change_pct);
    // CNBC의 previous_day_closing은 종목에 따라 어긋나서, 등락폭으로 역산하는 편이 더 정확하다
    const prev = isNum(c) ? p - c : num(q.previous_day_closing);
    const raw = q.last_time || '';
    const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(raw);
    let ts = dateOnly ? null : (() => { const d = new Date(String(raw).replace(/([+-]\d{2})(\d{2})$/, '$1:$2')); return isNaN(d) ? null : d.getTime(); })();
    // 생우·돼지 등 일부 선물은 last_time이 장외 시간대로 미래 시각으로 내려온다 → 현재 시각으로 클램프
    if (ts && ts > Date.now() + 60000) ts = Date.now();
    const item = itemById(id);
    const cm = contractMonthOf(item, q);
    state.quotes[id] = {
      p, prev: isNum(prev) ? prev : NaN,
      c: isNum(c) ? c : (isNum(prev) ? p - prev : NaN),
      pc: isNum(pc) ? pc : (isNum(prev) && prev ? (p / prev - 1) * 100 : NaN),
      open: pos(q.open), high: pos(q.high), low: pos(q.low),
      vol: pos(q.volume),
      // 금·은 현물(XAU=·XAG=)은 52주 통계가 없어(당일 값만 내려옴) 표시하지 않는다
      w52h: (id === 'gold' || id === 'silver') ? NaN : pos(q.yrhiprice),
      w52l: (id === 'gold' || id === 'silver') ? NaN : pos(q.yrloprice),
      contract: q.onAirName || q.name || '', expiry: q.expiration_date || '',
      cm: cm ? cm.label : '', cmT: cm ? cm.title : '',
      per: pos(q.pe), divy: num(q.dividendyield),
      ts, src: 'CNBC', delayed: q.realTime === 'false',
      mst: q.curmktstatus || '',
      mktcap: capNum(q.mktcapView), exch: String(q.exchange || ''),   /* v4.8.29 · 미국 주식 시총 정렬용 */
    };
    ok++;
  }
  if (ok) deriveFx();
  return ok;
}

/* CNBC 응답의 계약월 표기(onAirName의 '(Mar\'27)' 등 또는 expiration_date)를 '3월물'로 변환 */
const CM_NAME = { jan:1, feb:2, mar:3, apr:4, may:5, jun:6, jul:7, aug:8, sep:9, oct:10, nov:11, dec:12 };
function parseCmFromName(name) {
  const m = /\(([A-Za-z]{3,9})\.?\s*'?(\d{2,4})\)/.exec(String(name || ''));
  if (!m) return null;
  const mo = CM_NAME[m[1].slice(0, 3).toLowerCase()];
  if (!mo) return null;
  let yr = +m[2];
  if (yr < 100) yr += 2000;
  return { y: yr, m: mo };
}
function contractMonthOf(it, q) {
  if (!it || it.cfd || it.src === 'inv') return null;   /* v4.12.10 · 인베스팅 CFD 종목에는 만기월이 없다 */
  if (!it || (it.cat !== 'fut' && it.badge !== 'FUT')) return null;
  let ym = parseCmFromName(q && (q.onAirName || q.contract || q.name));
  if (!ym && q && /^\d{4}-\d{2}/.test(String(q.expiration_date || ''))) {
    const s = String(q.expiration_date);
    let y = +s.slice(0, 4), mo = +s.slice(5, 7);
    // 난방유(HO)는 전월 말일 만기 → 계약월은 다음 달(예: 2026-12-31 만기 = 2027년 1월물)
    if (it.key === '@HO.1') { mo += 1; if (mo > 12) { mo = 1; y += 1; } }
    ym = { y, m: mo };
  }
  return ym ? (window.ML ? ML.contractMonth(ym.m, ym.y) : { label: `${ym.m}월물`, title: `${ym.y}년 ${ym.m}월물` }) : null;
}
function cmOf(it) {
  if (!it || it.cfd || it.src === 'inv') return null;   /* v4.12.10 · CFD 종목 만기월 표기 삭제 */
  if (!it || (it.cat !== 'fut' && it.badge !== 'FUT')) return null;
  const q = state.quotes[it.id];
  let label = q && q.cm, title = q && q.cmT;
  // 러셀2000 선물(Yahoo)은 계약월 문자열이 없어 같은 분기 지수선물(S&P500 선물)의 계약월을 따른다
  if (!label && it.id === 'rtyf') { const e = state.quotes.esf; if (e && e.cm) { label = e.cm; title = e.cmT; } }
  return label ? { label, title: title || label } : null;
}
async function loadCnbc() {
  const j = await getJSON(cnbcQuoteUrl(CNBC_SYMBOLS), 7000);
  const ok = applyCnbcList(j);
  if (!ok) throw new Error('CNBC 유효 시세 없음');
  // CNBC 응답은 한 번에 5~6개 심볼이 간헐적으로 code:1로 빠질 때가 있어 빠진 심볼만 한 번 더 요청한다
  const missing = CNBC_SYMBOLS.filter(sym => { const q = state.quotes[CNBC_MAP[sym]]; return !q || !isNum(q.p); }).slice(0, 24);
  if (missing.length) {
    try { applyCnbcList(await getJSON(cnbcQuoteUrl(missing), 6000)); } catch (_) {}
  }
}

/* CNBC 빠른 무음 폴링 전용: 지금 보이는 목록 + 열린 상세 종목에 필요한 심볼만 묶어 요청 */
function cnbcNeededSymbols() {
  const set = new Set();
  const addItem = (it) => {
    if (!it) return;
    if (it.src === 'cnbc') set.add(it.key);
    else if (it.src === 'derive') {
      const d = DERIVE_SRC[it.key];
      if (d) { set.add(d.a); set.add(d.b); }
    }
  };
  let stkFastN = 0;
  for (const it of visibleItems()) {
    /* v4.8.29 · 미장 주식 목록은 위 30종만 2초 폴링(전 종목은 배경 CNBC 폴링이 채운다) */
    if (it && it.cat === 'stk' && it.mk === 'US') { if (stkFastN >= 30) continue; stkFastN++; }
    addItem(it);
  }
  if (sheetOpen && CH.item) addItem(CH.item);
  /* v4.9.2 · 🗺️ 미장 히트맵이 열려 있으면 대표 44종 시세·시총을 빠른 폴링에 함께 넣는다 */
  if (heatState.open) for (const id of HEAT_IDS) { const it = itemById(id); if (it && it.src === 'cnbc') set.add(it.key); }
  // 계산·보정에 쓰는 기초 시세(현물 금·은은 둘을 함께 묶어야 응답이 온다, 교차환율)
  ['XAU=', 'XAG=', 'CNY=', 'KRW=', 'JPY=', 'EUR=', 'GBP=', 'AUD=', 'CAD=', 'CHF=', 'HKD=', 'SGD=', 'TWD=', 'THB=', 'VND='].forEach(k => set.add(k));
  return Array.from(set).filter(k => CNBC_MAP[k]);
}
async function loadCnbcFast(syms) {
  if (!syms.length) return 0;
  const j = await getJSON(cnbcQuoteUrl(syms), 6000);
  const ok = applyCnbcList(j);
  if (!ok) throw new Error('CNBC 유효 시세 없음');
  state.lastOk = new Date();
  queuePaint();
  saveCache();
  return ok;
}

/* ── 소스 1b. 인베스팅닷컴 기준 미국 4대 지수 선물 (US 30 · US 500 · US TECH 100 · US 2000) ──
   인베스팅닷컴 「지수 선물」 화면에 뜨는 실시간 파생(Cash) 호가와 같은 값으로 맞춘다.
   CME 실물 근월물(CNBC @DJ.1·@SP.1·@ND.1)과는 기준이 달라 1% 안팠 차이가 난다.
   워커(/investing/futures)가 kr.investing.com __NEXT_DATA__ 를 6초 캐시로 중계한다.
   워커가 막히면 CNBC 근월물로 임시 유지(출처 CNBC · 지연 표시). */
const invList = () => ITEMS.filter(it => it.src === 'inv');
let invSleepUntil = 0;
/* 분기월(3·6·9·12) 두 번째 목요일 만기 기준 최근월물 — 차트봉 라벨용 */
function invFrontMonth() {
  const now = new Date();
  let y = now.getFullYear(), m = now.getMonth() + 1;
  for (let i = 0; i < 15; i++) {
    if (m % 3 === 0) {
      const first = new Date(y, m - 1, 1);
      const day = 1 + ((4 - first.getDay() + 7) % 7) + 7;   // 두 번째 목요일
      if (now < new Date(y, m - 1, day, 23, 59)) return { y, m };
    }
    m += 1; if (m > 12) { m = 1; y += 1; }
  }
  return { y, m: 3 };
}
/* 워커까지 막혔을 때만 — CNBC 근월물로 화면을 비우지 않는다 */
async function invCnbcFallback() {
  const map = {};
  for (const it of invList()) if (/^@/.test(it.key)) map[it.key] = it.id;
  const keys = Object.keys(map);
  if (!keys.length) return false;
  let j = null;
  try { j = await getJSON(cnbcQuoteUrl(keys), 7000); } catch (_) { return false; }
  const list = j && j.FormattedQuoteResult && j.FormattedQuoteResult.FormattedQuote;
  if (!Array.isArray(list)) return false;
  let ok = 0;
  for (const q of list) {
    const id = map[q.symbol];
    const p = num(q.last);
    if (!id || q.code !== 0 || !(p > 0)) continue;
    const c = num(q.change), pc = num(q.change_pct);
    state.quotes[id] = {
      p, c: isNum(c) ? c : NaN, pc: isNum(pc) ? pc : NaN,
      prev: isNum(c) ? p - c : NaN,
      open: num(q.open) > 0 ? num(q.open) : NaN, high: num(q.high) > 0 ? num(q.high) : NaN, low: num(q.low) > 0 ? num(q.low) : NaN,
      vol: NaN, ts: Date.now(), src: 'CNBC', delayed: true, mst: '', stale: true,
    };
    ok++;
  }
  return ok > 0;
}
async function loadInvestingFutures() {
  if (Date.now() < invSleepUntil) throw new Error('인베스팅 잠시 대기');
  let j = null;
  try {
    j = await getJSON(CF_PROXY + '/investing/futures', 9000);
  } catch (e) {
    invSleepUntil = Date.now() + 25000;          // 워커·인베스팅 동시 장애 — 25초 쉼
  }
  let ok = 0;
  if (j && j.ok && j.items) {
    for (const it of invList()) {
      const d = j.items[it.inv];
      if (!d || !(num(d.last) > 0)) continue;
      const last = num(d.last), chg = num(d.change);
      state.quotes[it.id] = {
        p: last,
        c: isNum(chg) ? chg : NaN,
        pc: isNum(num(d.changePct)) ? num(d.changePct) : NaN,
        prev: isNum(chg) ? last - chg : NaN,
        open: num(d.open) > 0 ? num(d.open) : NaN,
        high: num(d.high) > 0 ? num(d.high) : NaN,
        low: num(d.low) > 0 ? num(d.low) : NaN,
        vol: NaN,
        ts: d.t ? (Date.parse(d.t) || Date.now()) : Date.now(),
        src: '인베스팅', delayed: false, mst: '',
        /* v4.12.10 · 인베스팅 CFD 호가 — 만기월(cm)·계약명 없음, 기준 시각(ts)만 */
        stale: !!j.stale,
      };
      ok++;
    }
  }
  if (!ok) {
    /* 실패 — 이미 값이 있으면 직전값을 그대로 두고(깜박임 방지), 한 번도 못 받았으면 CNBC 폴백 */
    if (invList().some(it => isNum((state.quotes[it.id] || {}).p))) return;
    if (!(await invCnbcFallback())) throw new Error('인베스팅 선물 시세 실패');
  }
  state.lastOk = new Date();
  queuePaint();
  saveCache();
}

/* ── 소스 2. 네이버 (국내 주식·지수) ───────────────────── */
function naverUrl(kind, codes) {
  const base = kind === 'idx' ? 'https://polling.finance.naver.com/api/realtime/domestic/index/' : 'https://polling.finance.naver.com/api/realtime/domestic/stock/';
  return base + codes.join(',');
}
function parseNaver(text) {
  const j = parseJsonText(text, '{"pollingInterval"');
  if (!Array.isArray(j.datas)) throw new Error('네이버 응답 형식 오류');
  return j.datas;
}
/* ── KRX 정규장 종가 기록 ───────────────────────────────
   네이버·다음 모두 15:30 이후에는 NXT 체결을 현재가에 합쳐서 내려주고, KRX 정규장 종가만 따로 주는 필드가 없다.
   그래서 정규장(09:00~15:30)에 마지막으로 받은 시세를 그 종목의 ‘정규장 종가’로 기기에 기록해 두고 쓴다. */
const KRXC = { map: LS.get('ml.krxclose', {}) || {}, at: 0 };
function inRegularKr() {
  const t = tzClock(TZ.KR);
  return !t.weekend && t.mins >= 540 && t.mins < 930;
}
function krxCloseSet(id, p) {
  if (!(p > 0)) return;
  const d = new Date();
  const key = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
  const cur = KRXC.map[id];
  if (!cur || cur.d !== key || cur.p !== p) {
    KRXC.map[id] = { d: key, p };
    if (Date.now() - KRXC.at > 5000) {
      KRXC.at = Date.now();
      try { LS.set('ml.krxclose', KRXC.map); } catch (_) {}
    }
  }
}
function krxCloseOf(it) {
  const m = KRXC.map[it.id];
  return m && isNum(m.p) && m.p > 0 ? m.p : NaN;
}

/* 등락 부호: 네이버 compareToPreviousPrice 공식 규격
   1 UPPER_LIMIT(상한가) = + · 2 RISING(상승) = + · 3 STEADY(보합) = 0 · 4 LOWER_LIMIT(하한가) = - · 5 FALLING(하락) = -
   (예전엔 1 을 하락으로 잘못 처리해 상한가 종목의 등락률·전일종가가 부호 반대로 뒤집혔다) */
function signedBy(cmp, raw) {
  const v = num(raw);
  if (!isNum(v)) return NaN;
  const code = String((cmp && cmp.code) || '');
  const name = String((cmp && cmp.name) || '').toUpperCase();
  if (code === '4' || code === '5' || name === 'LOWER_LIMIT' || name === 'FALLING') return -Math.abs(v);
  if (code === '1' || code === '2' || name === 'UPPER_LIMIT' || name === 'RISING') return Math.abs(v);
  if (code === '3' || name === 'STEADY') return 0;
  return v;
}
/* 넥스트레이드(NXT) 프리·애프터마켓 — 네이버가 내려주는 overMarketPriceInfo */
function nxtParse(d) {
  const om = d && d.overMarketPriceInfo;
  if (!om) return null;
  const p = num(om.overPrice);
  if (!(p > 0)) return null;
  const c = signedBy(om.compareToPreviousPrice, om.compareToPreviousClosePriceRaw ?? om.compareToPreviousClosePrice);
  const sess = om.tradingSessionType === 'PRE_MARKET' ? 'pre'
    : om.tradingSessionType === 'AFTER_MARKET' ? 'after'
    : (d.marketSessionType === 'preMarket' ? 'pre' : 'after');
  const lt = om.localTradedAt ? new Date(om.localTradedAt).getTime() : Date.now();
  return {
    sess, status: om.overMarketStatus || '', p, c,
    pc: signedBy(om.compareToPreviousPrice, om.fluctuationsRatioRaw ?? om.fluctuationsRatio),
    prev: isNum(c) ? p - c : NaN,
    open: num(om.openPrice), high: num(om.highPrice), low: num(om.lowPrice),
    vol: num(om.accumulatedTradingVolumeRaw ?? om.accumulatedTradingVolume),
    value: num(om.accumulatedTradingValueRaw ?? om.accumulatedTradingValue),
    ts: isNaN(lt) ? Date.now() : lt,
  };
}
function applyNaver(datas, kind) {
  let ok = 0;
  for (const d of datas) {
    const code = d.itemCode || d.symbolCode;
    let id = null;
    if (kind === 'idx') {
      const it = ITEMS.find(x => x.src === 'nidx' && x.key === code);
      id = it ? it.id : null;
    } else {
      const it = ITEMS.find(x => x.src === 'nstk' && x.key === code);
      id = it ? it.id : (etfAll.codeId[code] || krAll.codeId[code] || ('kx:' + code));
    }
    if (!id) continue;
    let nx = nxtParse(d);
    /* v4.12.3 · 응답에 overMarketPriceInfo 가 일시 누락돼도 같은 세션 OPEN nx(15분 내)가 있으면 종가로 떨어뜨리지 않는다 */
    if (!nx) {
      const oldQ = state.quotes[id];
      const onx = oldQ && oldQ.nx;
      if (onx && onx.status === 'OPEN' && onx.p > 0 && onx.ts && Date.now() - onx.ts < 15 * 60e3) {
        const tc = tzClock(TZ.KR);
        const sameWin = onx.sess === 'pre' ? (!tc.weekend && tc.mins < 540) : (!tc.weekend && tc.mins >= 930 && tc.mins < 1207);
        if (sameWin) nx = onx;
      }
    }
    const nxOn = !!(nx && nx.status === 'OPEN');
    const closeP = num(d.closePriceRaw ?? d.closePrice);
    const cReg = signedBy(d.compareToPreviousPrice, d.compareToPreviousClosePriceRaw ?? d.compareToPreviousClosePrice);
    const pcReg = signedBy(d.compareToPreviousPrice, d.fluctuationsRatioRaw ?? d.fluctuationsRatio);
    // 프리·애프터 장중에는 네이버 현재가(closePrice)까지 NXT 시세로 내려온다 → NXT 값을 현재가로 쓰고,
    // KRX 정규장 종가는 정규장(09:00~15:30) 마지막 시세를 이 기기에 직접 기록해 둔 값을 쓴다.
    const p = nxOn ? nx.p : closeP;
    if (!(p > 0)) continue;
    const c = nxOn ? nx.c : cReg;
    const prev = isNum(c) ? p - c : NaN;
    if (!nxOn && kind === 'stk' && inRegularKr()) krxCloseSet(id, p);
    const lt = d.localTradedAt ? new Date(d.localTradedAt).getTime() : Date.now();
    state.quotes[id] = {
      p, c, pc: nxOn ? nx.pc : pcReg,
      prev, nx: nxOn ? nx : null,   /* v4.8.30 · v4.8.29: 마감 후엔 null */
      open: num(d.openPriceRaw ?? d.openPrice), high: num(d.highPriceRaw ?? d.highPrice), low: num(d.lowPriceRaw ?? d.lowPrice),
      vol: num(d.accumulatedTradingVolumeRaw ?? d.accumulatedTradingVolume),
      ts: isNaN(lt) ? Date.now() : lt, src: '네이버', delayed: false,
      mst: d.marketStatus || '',
    };
    /* v4.8.30 · NXT 마감 후에도 overMarketPriceInfo(overPrice·CLOSE·20:00)를 쥐고 있어
       차트 마지막 20:00 봉의 종가를 실제 NXT 마감 확정가로 맞춘다. nxtLive() 는 status==='OPEN' 만 본다. */
    if (nx) state.quotes[id].nx = nx;
    ok++;
  }
  return ok;
}
async function loadNaverStocks(codes) {
  if (!codes.length) return;
  const txt = await jinaFetch(naverUrl('stk', codes));
  const n = applyNaver(parseNaver(txt), 'stk');
  if (!n) throw new Error('네이버 주식 시세 없음');
}
async function loadNaverIdx(codes) {
  if (!codes.length) return;
  try {
    const txt = await jinaFetch(naverUrl('idx', codes));
    const n = applyNaver(parseNaver(txt), 'idx');
    if (!n) throw new Error('네이버 지수 시세 없음');
  } catch (e) {
    krIdxFromCnbc();
    throw e;
  }
}
/* 네이버가 막혔을 때 국내지수는 CNBC(20분 지연)로 버틴다 */
function krIdxFromCnbc() {
  const map = { kospi:'_ks11', kosdaq:'_kq11', kospi200:'_ks200' };
  for (const [id, hid] of Object.entries(map)) {
    const s = state.quotes[hid];
    if (!s || !(s.p > 0)) continue;
    const cur = state.quotes[id];
    if (cur && cur.src === '네이버' && cur.ts && Date.now() - cur.ts < 120000) continue;
    state.quotes[id] = Object.assign({}, s, { src:'CNBC', delayed:true });
  }
}

/* ── 소스 3. 코인 — 업비트 단독 (v4.8.21 · 빗썸 폴백 제거) ─────────────
   · 원화 시세 기준은 업비트 하나(전일 종가 09:00 KST)만 쓴다.
   · 실시간 WebSocket이 살아 있으면(wsHealthy) REST 시세로 state.quotes 를 덮어쓰지 않는다
     — 기준가·등락률이 교차로 덮이는 널뛰기 원천 차단. REST는 state.usd 만 갱신.
   · 업비트가 429·오류를 주면 3→6→12→24→48→96→120초 지수 백오프로 다시 시도하고,
     그동안은 기존 캐시 시세를 그대로 유지한다. */
const coinState = { usdUntil: 0 };
const upLimit = { fails: 0, until: 0 };   // Date.now() < until 이면 업비트 REST 재요청을 건너뛴다
function upBackoff(ms) {
  upLimit.fails = Math.min(upLimit.fails + 1, 8);
  const wait = ms || Math.min(120000, 3000 * Math.pow(2, upLimit.fails - 1));
  upLimit.until = Date.now() + wait;
  return wait;
}
function upBackoffReset() { upLimit.fails = 0; upLimit.until = 0; }

/* 업비트 공개 API JSON — 직접 호출이 429·차단이면 같은 업비트 API를 Cloudflare Worker 릴레이로 한 번 더 시도한다.
   직접 호출이 429를 주면 3→6→12→24→48→60초 지수 백오프 동안은 릴레이로 바로 간다(같은 업비트 데이터·09:00 KST 기준). */
const upDirect = { fails: 0, until: 0 };
async function upbitJSON(url, ms = 6000) {
  let firstErr = null;
  if (Date.now() >= upDirect.until) {
    try {
      const j = await getJSON(url, ms);
      if (j != null) { upDirect.fails = 0; upDirect.until = 0; return j; }
    } catch (e) {
      firstErr = e;
      if (/429/.test(String((e && e.message) || ''))) {
        upDirect.fails = Math.min(upDirect.fails + 1, 6);
        upDirect.until = Date.now() + Math.min(60000, 3000 * Math.pow(2, upDirect.fails - 1));
      }
    }
  }
  try {
    const txt = await cfFetch(url, 8000);
    return JSON.parse(txt);
  } catch (e2) {
    throw firstErr || e2;
  }
}

async function loadCoins() {
  const markets = Object.values(COIN_KRW).map(c => 'KRW-' + c);
  let done = false;
  if (!wsHealthy() && Date.now() >= upLimit.until) {
    try {
      const j = await upbitJSON('https://api.upbit.com/v1/ticker?markets=' + markets.join(','), 6000);
      if (Array.isArray(j) && j.length) {
        // 응답을 기다리는 사이 WebSocket이 살아났다면 그 실시간 값을 존중해 덮지 않는다
        if (!wsHealthy()) {
          for (const t of j) {
            const code = String(t.market || '').replace('KRW-', '');
            const id = Object.keys(COIN_KRW).find(k => COIN_KRW[k] === code);
            if (!id) continue;
            const p = num(t.trade_price), prev = num(t.prev_closing_price);
            if (!(p > 0) || !(prev > 0)) continue;   // 기준가 없는 비정상 응답은 무시 — 기존 시세 유지
            state.quotes[id] = {
              p, c: num(t.signed_change_price), pc: num(t.signed_change_rate) * 100,
              prev, open: num(t.opening_price), high: num(t.high_price), low: num(t.low_price),
              vol: num(t.acc_trade_volume_24h), ts: num(t.trade_timestamp) || Date.now(),
              w52h: num(t.highest_52_week_price), w52l: num(t.lowest_52_week_price),
              src:'업비트', delayed:false, mst:'24H',
            };
          }
        }
        done = true;
        upBackoffReset();
      } else {
        upBackoff();
      }
    } catch (e) {
      upBackoff();
    }
    if (!upWS.ws && !upWS.timer) connectUpbitWS();
  }
  // 달러 시세 (김치프리미엄·USD 병기)
  if (Date.now() > coinState.usdUntil) {
    coinState.usdUntil = Date.now() + 20000;
    const jobs = Object.entries(COIN_USD).map(async ([id, sym]) => {
      const j = await getJSON(`https://api.exchange.coinbase.com/products/${sym}/stats`, 6000);
      const p = num(j?.last), o = num(j?.open);
      state.usd[id] = { p, c: isNum(o) ? p - o : NaN, pc: isNum(o) && o ? (p / o - 1) * 100 : NaN };
    });
    await Promise.allSettled(jobs);
  }
  if (!done && !wsHealthy() && !Object.keys(state.quotes).some(k => COIN_KRW[k] && state.quotes[k] && state.quotes[k].p > 0)) throw new Error('코인 시세 실패');
}

/* ── 실시간 WebSocket — 업비트 · OKX (v4.10.5) ──────────────────────
   ① 업비트 공개 WebSocket(v1) ticker — KRW 마켓(기본 6종 + 화면에 보이는 주요 코인)
      · document.hidden · 수동 모드 · 오프라인이면 연결을 닫는다
      · 끊기면 재연결 백오프 2s→5s→10s · 차단 시 기존 REST 폴링(loadCoins) 안전 폴백
   ② OKX 공개 WebSocket(v5 public) tickers — SPOT *-USDT(코인 USDT 보조 시세) + SWAP *-USDT-SWAP(주말·야간 해외 추정가)
      · wss://ws.okx.com/ws/v5/public (443) 우선 → 끊기면 8443 번갈아 재시도
      · 워커 요청 0건 · 0.1초 틱 즉시 반영 · 재연결 백오프 2s→5s→10s · 중복 소켓 방지
      · 끊기거나 차단 시 기존 REST(loadOkxSpot · loadOvRef) 안전 폴백 */
const WS_BACKOFF = [2000, 5000, 10000];
function wsBackoffMs(retry) { return WS_BACKOFF[Math.min(Math.max(0, retry | 0), WS_BACKOFF.length - 1)]; }

const COIN_ID = {};
Object.entries(COIN_KRW).forEach(([id, sym]) => { COIN_ID['KRW-' + sym] = id; });
const WS_URL = 'wss://api.upbit.com/websocket/v1';
const WS_SRC = '업비트 실시간';
const upWS = { ws: null, venue: 'upbit', state: 'idle', lastMsg: 0, retry: 0, timer: null, openedAt: 0, gotMsg: false, lastFailAt: 0, codes: '', subT: 0, connAt: 0 };
function wsHealthy() { return state.settings.refresh !== 0 && upWS.state === 'open' && Date.now() - upWS.lastMsg < 25000; }
/* 업비트 KRW 마켓 코드 → 앱 종목 id (수동 6종 · 동적 코인 cu:심볼) */
function coinIdByMarket(code) {
  if (COIN_ID[code]) return COIN_ID[code];
  const sym = String(code || '').replace(/^KRW-/, '').toUpperCase();
  if (!sym) return null;
  return coinIdOf(sym);
}
/* 업비트에 구독할 KRW 마켓 — 기본 6종 + 화면에 보이는 코인(최대 16개)·관심코인·상세 코인 */
function upbitSubCodes() {
  const set = new Set(Object.values(COIN_KRW).map(c => 'KRW-' + c));
  const add = (it) => {
    if (!it || it.cat !== 'coin') return;
    const sym = String(coinSym(it) || '').toUpperCase();
    if (sym) set.add('KRW-' + sym);
  };
  try {
    if (state.tab === 'coin') visibleItems().slice(0, 16).forEach(add);
    state.watch.slice(0, 16).forEach(id => add(itemById(id)));
    if (sheetOpen && CH.item) add(CH.item);
  } catch (_) {}
  return Array.from(set).slice(0, 30);
}
function applyWsTicker(m, venue) {
  if (!m || m.type !== 'ticker') return;
  const id = coinIdByMarket(m.code);
  if (!id) return;
  const p = num(m.trade_price);
  if (!(p > 0)) return;
  const old = state.quotes[id];
  const prevRaw = num(m.prev_closing_price);
  const hasPrev = prevRaw > 0;
  /* prev_closing_price 가 누락되거나 0인 비정상 ticker — 기존 기준가를 보존하고,
     기존 기준가도 없으면 이 메시지는 무시한다(등락률이 튀지 않게) */
  const oldPrev = old && num(old.prev);
  if (!hasPrev && !(oldPrev > 0)) return;
  const prevClose = hasPrev ? prevRaw : oldPrev;
  const c = num(m.signed_change_price);
  const rate = num(m.signed_change_rate);
  state.quotes[id] = {
    p,
    c: isNum(c) ? c : p - prevClose,
    pc: isNum(rate) ? rate * 100 : (prevClose ? (p / prevClose - 1) * 100 : NaN),
    prev: prevClose, open: num(m.opening_price), high: num(m.high_price), low: num(m.low_price),
    vol: num(m.acc_trade_volume_24h), ts: num(m.trade_timestamp) || num(m.timestamp) || Date.now(),
    src: WS_SRC, delayed: false, mst: '24H', ws: true,
  };
  upWS.lastMsg = Date.now();
  state.lastOk = new Date();
  queuePaint();
  saveCache();
}
function onWsFail() {
  clearTimeout(upWS.timer);
  /* v4.10.5 · 재연결 백오프 2s→5s→10s */
  const delay = wsBackoffMs(upWS.retry++);
  upWS.lastFailAt = Date.now();
  upWS.timer = setTimeout(() => {
    upWS.timer = null;
    if (upWS.ws) return;
    connectUpbitWS();
  }, delay);
}
function connectUpbitWS() {
  if (state.settings.refresh === 0) return;                     // 수동 모드 — WebSocket 정지
  if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
  if (upWS.ws && (upWS.ws.readyState === 0 || upWS.ws.readyState === 1)) return;   // 중복 소켓 방지
  if (typeof WebSocket === 'undefined') return;
  clearTimeout(upWS.timer); upWS.timer = null;
  let ws;
  try { ws = new WebSocket(WS_URL); } catch (_) { onWsFail(); return; }
  ws.binaryType = 'arraybuffer';
  const codes = upbitSubCodes();
  upWS.ws = ws; upWS.venue = 'upbit'; upWS.state = 'connecting'; upWS.gotMsg = false; upWS.codes = codes.join(','); upWS.connAt = Date.now();
  ws.onopen = () => {
    if (upWS.ws !== ws) return;
    upWS.state = 'open'; upWS.openedAt = Date.now();
    try {
      ws.send(JSON.stringify([{ ticket: 'marketlive-v4' }, { type: 'ticker', codes }]));
    } catch (_) {}
  };
  ws.onmessage = (ev) => {
    if (upWS.ws !== ws) return;
    let s = ev.data;
    if (typeof s !== 'string') { try { s = new TextDecoder().decode(s); } catch (_) { return; } }
    let m; try { m = JSON.parse(s); } catch (_) { return; }
    if (!m || !m.type) return; // 구독 응답 등
    upWS.gotMsg = true;
    if (upWS.openedAt && Date.now() - upWS.openedAt > 5000) upWS.retry = 0;
    applyWsTicker(m, upWS.venue);
  };
  ws.onerror = () => {};
  ws.onclose = () => {
    if (upWS.ws !== ws) return;
    const got = upWS.gotMsg;
    upWS.ws = null; upWS.state = 'closed';
    if (state.settings.refresh === 0 || document.visibilityState !== 'visible') return;
    if (!got) onWsFail();
    else scheduleWSReconnect();
  };
}
function scheduleWSReconnect() {
  if (state.settings.refresh === 0) return;
  if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
  if (upWS.ws || upWS.timer) return;
  const delay = wsBackoffMs(upWS.retry++);
  upWS.timer = setTimeout(() => { upWS.timer = null; connectUpbitWS(); }, delay);
}
function closeUpbitWS(forBackground) {
  clearTimeout(upWS.timer); upWS.timer = null;
  clearTimeout(upWS.subT); upWS.subT = null;
  const ws = upWS.ws; upWS.ws = null; upWS.venue = 'upbit'; upWS.state = 'closed'; upWS.codes = '';
  if (ws) {
    try { ws.onopen = null; ws.onmessage = null; ws.onerror = null; ws.onclose = null; ws.close(); } catch (_) {}
  }
  if (!forBackground) scheduleWSReconnect();
}
function kickCoinRealtime(delay) {
  setTimeout(() => {
    if (state.settings.refresh === 0) return;
    if (upWS.ws || upWS.state === 'open') return;
    if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
    connectUpbitWS();
  }, delay || 1800);
}
let wsResyncAt = 0;
/* paint() 가 자주 불리므로 2초에 한 번만 구독 목록 변화를 본다 */
function wsResyncTick() {
  const now = Date.now();
  if (now - wsResyncAt < 2000) return;
  wsResyncAt = now;
  upbitResync();
  okxResync();
}
/* 탭·관심종목·상세가 바뀌어 구독 목록이 달라지면 잠시 뒤 새 코드로 다시 붙는다 */
function upbitResync() {
  /* v4.10.5 · 탭·관심종목·상세로 새 코인이 보이면 끊었다 붙지 않고 같은 연결에 추가 구독 프레임을 보낸다
     (업비트 WS 는 한 커넥션에서 구독 추가 요청 가능 · 재연결 429 연결 제한 회피) */
  if (state.settings.refresh === 0 || document.visibilityState !== 'visible' || navigator.onLine === false) return;
  if (!upWS.ws || upWS.state !== 'open') return;
  const cur = upWS.codes ? upWS.codes.split(',') : [];
  const added = upbitSubCodes().filter(c => cur.indexOf(c) < 0);
  if (!added.length || upWS.subT) return;
  upWS.subT = setTimeout(() => {
    upWS.subT = null;
    if (state.settings.refresh === 0 || upWS.state !== 'open' || !upWS.ws) return;
    const c2 = upWS.codes ? upWS.codes.split(',') : [];
    const add2 = upbitSubCodes().filter(c => c2.indexOf(c) < 0);
    if (!add2.length) return;
    try {
      upWS.ws.send(JSON.stringify([{ ticket: 'marketlive-v4-' + Date.now() }, { type: 'ticker', codes: add2 }]));
      upWS.codes = c2.concat(add2).join(',');
    } catch (_) {
      closeUpbitWS(true);
      setTimeout(() => { if (state.settings.refresh !== 0) connectUpbitWS(); }, 200);
    }
  }, 600);
}

/* ── OKX 실시간 WebSocket — SPOT USDT + SWAP 해외 추정가 (v4.10.5 · 워커 요청 0건) ──
   OKX 공개 WS 는 443(기본 wss)과 8443 둘 다 열려 있다 — 방화벽·통신사가 8443 을 막는 경우가 있어
   wss://ws.okx.com/ws/v5/public (443) 먼저 시도하고, 끊기면 8443 으로 번갈아 재시도한다. */
const OKX_WS_URLS = ['wss://ws.okx.com/ws/v5/public', 'wss://ws.okx.com:8443/ws/v5/public'];
const OKX_WS_URL = OKX_WS_URLS[0];
let okxWsUrlIdx = 0;
const okxWS = { ws: null, state: 'idle', lastMsg: 0, retry: 0, timer: null, openedAt: 0, gotMsg: false, subs: '', subT: 0, connAt: 0 };
function okxWsHealthy() { return state.settings.refresh !== 0 && okxWS.state === 'open' && Date.now() - okxWS.lastMsg < 45000; }
/* OKX 구독 목록 — SPOT: 코인 USDT 보조 시세 · SWAP: 주말·야간 해외 추정가(게이트 전용 6종 제외) */
function okxSubArgs() {
  const args = [];
  const seen = new Set();
  const add = (instId) => {
    if (!instId || seen.has(instId)) return;
    seen.add(instId);
    args.push({ channel: 'tickers', instId });
  };
  const syms = new Set(Object.values(COIN_KRW).map(s => String(s).toUpperCase()));
  try {
    const addIt = (it) => { if (it && it.cat === 'coin') { const sym = okxSymOf(it); if (sym) syms.add(sym); } };
    if (state.tab === 'coin') visibleItems().slice(0, 16).forEach(addIt);
    state.watch.slice(0, 16).forEach(id => addIt(itemById(id)));
    if (sheetOpen && CH.item) addIt(CH.item);
  } catch (_) {}
  Array.from(syms).slice(0, 24).forEach(s => add(s + '-USDT'));
  try {
    (OV.items || []).forEach((row) => {
      const code = String(row.code || '').toUpperCase();
      if (!code || OV_GATE_ONLY.includes(code)) return;
      add(ovSymOf(code) + '-USDT-SWAP');
    });
  } catch (_) {}
  return args;
}
let okxWsPaintT = 0;
function okxWsQueuePaint() {
  if (okxWsPaintT) return;
  okxWsPaintT = setTimeout(() => {
    okxWsPaintT = 0;
    try { okxPaintRows(); } catch (_) {}
    try {
      if (sheetOpen && CH.item && CH.item.cat === 'coin' && CH.coinCur === 'USDT') { updateSheet(); maybeLiveTick(); }
    } catch (_) {}
    try { updateLiveChip(); } catch (_) {}
  }, 120);
}
/* OKX SPOT 티커 틱 → OKX.spot 즉시 반영 (USDT 보조 줄 · USDT 상세 시트) */
function okxWsApplySpot(sym, x) {
  const e = okxNorm(x);
  if (!e) return;
  e.ws = true; e.wsAt = Date.now();
  const prev = OKX.spot[sym];
  if (prev) {
    /* open24h·sodUtc0 가 비어 있는 티커는 기존 기준가를 보존 */
    if (!(e.open24h > 0)) e.open24h = prev.open24h;
    if (!(e.sodUtc0 > 0)) e.sodUtc0 = prev.sodUtc0;
    const base = e.sodUtc0 > 0 ? e.sodUtc0 : e.open24h;
    e.prev = base > 0 ? base : prev.prev;
    e.c = base > 0 ? e.last - base : prev.c;
    e.pc = base > 0 ? (e.last / base - 1) * 100 : prev.pc;
  }
  OKX.spot[sym] = e; OKX.at = Date.now();
  okxWsQueuePaint();
}
let ovWsPaintT = 0;
function ovWsPaintTiles() {
  try {
    document.querySelectorAll('.ov-t[data-ovopen]').forEach((el) => {
      const code = el.getAttribute('data-ovopen');
      const row = (OV.items || []).find(r => String(r.code).toUpperCase() === String(code).toUpperCase());
      if (!row) return;
      const kEl = el.querySelector('.ov-k'); if (kEl && kEl.textContent !== ovMainTxt(row)) kEl.textContent = ovMainTxt(row);
      const uEl = el.querySelector('.ov-u'); if (uEl && uEl.textContent !== ovSubTxt(row)) uEl.textContent = ovSubTxt(row);
      const pEl = el.querySelector('.ov-p'); if (pEl) { pEl.textContent = ovPctTxt(row.pct); pEl.className = 'ov-p ' + dirOf(row.pct); }
      const bEl = el.querySelector('.ov-basis'); if (bEl) { bEl.className = 'ov-basis ' + ovBasisCls(row); bEl.textContent = ovBasisTag(row); bEl.setAttribute('data-ovbasis', ovBasisKey(row)); }
    });
  } catch (_) {}
}
function ovWsQueuePaint() {
  if (ovWsPaintT) return;
  ovWsPaintT = setTimeout(() => {
    ovWsPaintT = 0;
    ovWsPaintTiles();
    try { if (typeof ovSheetOnRef === 'function') ovSheetOnRef(); } catch (_) {}
    try { updateLiveChip(); } catch (_) {}
  }, 250);
}
/* OKX SWAP 티커 틱 → 주말·야간 해외 추정가 OV.items 즉시 반영 */
function okxWsApplySwap(instId, x) {
  const m = /^([A-Z0-9]+)-USDT-SWAP$/.exec(String(instId || ''));
  if (!m) return;
  const last = num(x && x.last);
  if (!(last > 0)) return;
  if (typeof OV === 'undefined' || !OV || !Array.isArray(OV.items) || !OV.items.length) return;
  const sod = num(x.sodUtc0), open = num(x.open24h);
  const n = applyOvOkx(new Map([[m[1], { last, sod: sod > 0 ? sod : NaN, open: open > 0 ? open : NaN }]]));
  if (!n) return;
  OV.at = Date.now();
  ovWsQueuePaint();
}
function connectOkxWS() {
  if (state.settings.refresh === 0) return;                     // 수동 모드 — WebSocket 정지
  if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
  if (okxWS.ws && (okxWS.ws.readyState === 0 || okxWS.ws.readyState === 1)) return;   // 중복 소켓 방지
  if (typeof WebSocket === 'undefined') return;
  clearTimeout(okxWS.timer); okxWS.timer = null;
  let ws;
  try { ws = new WebSocket(OKX_WS_URLS[okxWsUrlIdx % OKX_WS_URLS.length]); } catch (_) { okxWsUrlIdx++; scheduleOkxReconnect(); return; }
  const subs = okxSubArgs();
  okxWS.ws = ws; okxWS.state = 'connecting'; okxWS.gotMsg = false;
  okxWS.subs = subs.map(a => a.instId).join(','); okxWS.connAt = Date.now();
  ws.onopen = () => {
    if (okxWS.ws !== ws) return;
    okxWS.state = 'open'; okxWS.openedAt = Date.now();
    try {
      /* OKX 는 한 요청에 채널이 너무 많지 않게 40개씩 나눠 구독한다 */
      for (let i = 0; i < subs.length; i += 40) {
        ws.send(JSON.stringify({ op: 'subscribe', args: subs.slice(i, i + 40) }));
      }
    } catch (_) {}
  };
  ws.onmessage = (ev) => {
    if (okxWS.ws !== ws) return;
    let m; try { m = JSON.parse(ev.data); } catch (_) { return; }
    if (!m) return;
    if (m.event) return;                       // subscribe 응답·일부 채널 오류는 무시(나머지는 계속 수신)
    if (!m.arg || !Array.isArray(m.data) || !m.data.length) return;
    okxWS.gotMsg = true; okxWS.lastMsg = Date.now();
    if (okxWS.openedAt && Date.now() - okxWS.openedAt > 5000) okxWS.retry = 0;
    const ins = String(m.arg.instId || '');
    if (/-USDT-SWAP$/.test(ins)) okxWsApplySwap(ins, m.data[0]);
    else if (/-USDT$/.test(ins)) okxWsApplySpot(ins.slice(0, -5), m.data[0]);
    try { updateLiveChip(); } catch (_) {}
  };
  ws.onerror = () => {};
  ws.onclose = () => {
    if (okxWS.ws !== ws) return;
    const got = okxWS.gotMsg;
    okxWS.ws = null; okxWS.state = 'closed';
    if (!got) okxWsUrlIdx++;          /* 연결이 안 되면 다른 포트(443 ↔ 8443)로 번갈아 시도 */
    if (state.settings.refresh === 0 || document.visibilityState !== 'visible') return;
    scheduleOkxReconnect();
  };
}
function scheduleOkxReconnect() {
  if (state.settings.refresh === 0) return;
  if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
  if (okxWS.ws || okxWS.timer) return;
  /* v4.10.5 · 재연결 백오프 2s→5s→10s */
  const delay = wsBackoffMs(okxWS.retry++);
  okxWS.timer = setTimeout(() => { okxWS.timer = null; connectOkxWS(); }, delay);
}
function closeOkxWS(forBackground) {
  clearTimeout(okxWS.timer); okxWS.timer = null;
  clearTimeout(okxWS.subT); okxWS.subT = null;
  const ws = okxWS.ws; okxWS.ws = null; okxWS.state = 'closed'; okxWS.subs = '';
  if (ws) {
    try { ws.onopen = null; ws.onmessage = null; ws.onerror = null; ws.onclose = null; ws.close(); } catch (_) {}
  }
  if (!forBackground) scheduleOkxReconnect();
}
function kickOkxRealtime(delay) {
  setTimeout(() => {
    if (state.settings.refresh === 0) return;
    if (okxWS.ws || okxWS.state === 'open') return;
    if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
    connectOkxWS();
  }, delay || 2000);
}
/* 탭·관심종목이 바뀌면 OKX 구독 목록도 다시 맞춘다 */
function okxResync() {
  /* v4.10.5 · OKX WS 도 열린 연결에 {op:'subscribe', args} 를 추가로 보내 SWAP(해외 추정가)·새 코인을 바로 구독 */
  if (state.settings.refresh === 0 || document.visibilityState !== 'visible' || navigator.onLine === false) return;
  if (!okxWS.ws || okxWS.state !== 'open') return;
  const cur = okxWS.subs ? okxWS.subs.split(',') : [];
  const added = okxSubArgs().filter(a => cur.indexOf(a.instId) < 0);
  if (!added.length || okxWS.subT) return;
  okxWS.subT = setTimeout(() => {
    okxWS.subT = null;
    if (state.settings.refresh === 0 || okxWS.state !== 'open' || !okxWS.ws) return;
    const c2 = okxWS.subs ? okxWS.subs.split(',') : [];
    const add2 = okxSubArgs().filter(a => c2.indexOf(a.instId) < 0);
    if (!add2.length) return;
    try {
      for (let i = 0; i < add2.length; i += 40) okxWS.ws.send(JSON.stringify({ op: 'subscribe', args: add2.slice(i, i + 40) }));
      okxWS.subs = c2.concat(add2.map(a => a.instId)).join(',');
    } catch (_) {
      closeOkxWS(true);
      setTimeout(() => { if (state.settings.refresh !== 0) connectOkxWS(); }, 200);
    }
  }, 600);
}

/* ══════════════════════════════════════════════════════════════
   소스 3b. 업비트 원화마켓 전체 코인 (307종 · v4.8.21 빗썸 제거)
   · 워커 /coin/tickers?ex=upbit 가 업비트 공식 무료 API(시장 목록 + ticker 100개 청크)를
     서버에서 합쳐 거래대금 순으로 내려준다. 워커가 막히면 브라우저가 직접 같은 API를 부른다.
   · 수동 6종(btc·eth·xrp·sol·doge·usdt)은 카탈로그 id 를 그대로 써 중복이 생기지 않고,
     나머지는 cu:SIM 으로 붙는다. (빗썸 cb: 종목은 더 이상 만들지 않는다)
   ══════════════════════════════════════════════════════════════ */
const coinAll = {
  upbit: { items: [], at: 0, ok: false },
  reg: {},        // id → 동적 코인 아이템(검색·관심목록·상세에서 쓴다)
  list: [],       // Object.values(reg) 캐시
  rows: [],       // 업비트 원화마켓 전체 행(거래대금 순)
  man: {},        // 수동 6종 심볼 → 카탈로그 id
  drawn: '',      // 현재 그려진 행 서명
};
ITEMS.forEach(it => { if (it.cat === 'coin') coinAll.man[it.key] = it.id; });
function coinIdOf(sym) { return coinAll.man[sym] || 'cu:' + sym; }
/* 행 아이템 얻기 — 수동 6종은 카탈로그 객체를 그대로 재사용(중복 없음) */
function dynCoin(c) {
  const man = coinAll.man[c.m];
  if (man) {
    const it = ITEMS.find(x => x.id === man);
    if (it) {
      it.cvol = Math.max(it.cvol || 0, num(c.vol) || 0);
      return it;
    }
  }
  const id = coinIdOf(c.m);
  let it = coinAll.reg[id];
  if (!it) {
    it = { id, ko: c.ko || c.m, en: c.en || c.m, tk: c.m, cat:'coin', src:'coin', key: c.m,
      dp: 0, unit:'KRW', badge:'COIN', mk:'CRYPTO', dyn: true, al: [c.ko, c.en, c.m].filter(Boolean) };
    coinAll.reg[id] = it;
  }
  it.cvol = Math.max(it.cvol || 0, num(c.vol) || 0);
  return it;
}
function rebuildCoinRows() {
  const byVol = (a, b) => (b.cvol || 0) - (a.cvol || 0);
  coinAll.rows = coinAll.upbit.items.map(c => dynCoin(c)).sort(byVol);
  coinAll.list = Object.values(coinAll.reg);
}
function coinRows() { return coinAll.rows; }
/* ── v4.12.10 · 암호화폐 목록 검색(이름·티커·초성) + 정렬(시총순/상승률/하락률/거래대금) ──
   시총은 업비트 API 에 없어 CoinGecko 공개 API(무료·키 없음)를 워커 /proxy(엣지 캐시)로 10분 캐시한다. */
const COIN_SORTS = [['cap', '시총순'], ['up', '상승률'], ['down', '하락률'], ['value', '거래대금']];
const COIN_SORT_TITLE = { cap: '시총순', up: '상승률 순', down: '하락률 순', value: '거래대금 순' };
const coinView = { q: '', sort: 'value', _t: 0 };
const COIN_CAPS = { map: {}, at: 0, busy: false, err: '' };
try { const v = JSON.parse(localStorage.getItem('ml.coincap.1') || 'null'); if (v && v.map && typeof v.map === 'object') { COIN_CAPS.map = v.map; COIN_CAPS.at = num(v.at) || 0; } } catch (_) {}
function coinCapOf(it) { const k = String((it && it.key) || '').toUpperCase(); return isNum(COIN_CAPS.map[k]) ? COIN_CAPS.map[k] : NaN; }
function coinPctOf(it) { const q = state.quotes[it.id] || {}; return isNum(q.pc) ? q.pc : NaN; }
async function loadCoinCaps(force) {
  if (COIN_CAPS.busy) return;
  if (!force && COIN_CAPS.at && Date.now() - COIN_CAPS.at < 10 * 60000 && Object.keys(COIN_CAPS.map).length) return;
  COIN_CAPS.busy = true;
  try {
    /* 워커 /coin/caps — Coinpaprika 무료 티커에서 symbol→시총(KRW)만 추려 10분 Edge 캐시(약 30KB) */
    const d = await mlApiJSON('/coin/caps', 12000);
    const map = {};
    if (d && d.ok && d.caps && typeof d.caps === 'object') {
      for (const k of Object.keys(d.caps)) { const cap = num(d.caps[k]); if (cap > 0) map[k.toUpperCase()] = cap; }
    }
    if (Object.keys(map).length) {
      COIN_CAPS.map = map; COIN_CAPS.at = Date.now(); COIN_CAPS.err = '';
      try { localStorage.setItem('ml.coincap.1', JSON.stringify({ at: COIN_CAPS.at, map })); } catch (_) {}
    } else COIN_CAPS.err = (d && d.error) || 'empty';
  } catch (e) { COIN_CAPS.err = String((e && e.message) || e).slice(0, 120); }
  COIN_CAPS.busy = false;
  if (state.tab === 'coin') coinPaintView();
}
function coinViewRows() {
  const qRaw = String(coinView.q || '').trim();
  const q = norm(qRaw);
  let arr = coinRows();
  if (q) {
    arr = arr.filter(it => {
      const names = [it.ko, it.en, it.tk, ...(it.al || [])].filter(Boolean);
      if (names.some(n => norm(n).includes(q))) return true;
      return choHit(names, qRaw);
    });
  }
  const sort = coinView.sort;
  const vol = (x) => x.cvol || 0;
  const N = (v, asc) => (isNaN(v) ? (asc ? Infinity : -Infinity) : v);
  return arr.slice().sort((a, b) =>
    sort === 'up' ? (N(coinPctOf(b), 0) - N(coinPctOf(a), 0)) || (vol(b) - vol(a))
    : sort === 'down' ? (N(coinPctOf(a), 1) - N(coinPctOf(b), 1)) || (vol(b) - vol(a))
    : sort === 'cap' ? (N(coinCapOf(b), 0) - N(coinCapOf(a), 0)) || (vol(b) - vol(a))
    : (vol(b) - vol(a)));
}
function coinCapTxt(it) {
  const c = coinCapOf(it);
  if (!(c > 0)) return '';
  return AI_TXT('시총') + ' ' + wonEokTxt(c);
}
function coinSecTitleHtml() {
  const cat = catOf('coin') || { icon: mlIco('coin'), label: '암호화폐' };
  /* v4.10.5 · 코인 헤더 작은 ● LIVE — WebSocket 실시간 연결(초록)/폴백(금색)/수동(회색) */
  const liveCls = state.settings.refresh === 0 ? 'off' : (wsHealthy() || okxWsHealthy()) ? 'ws' : 'gold';
  return `${cat.icon} ${cat.label} · 업비트 · ${AI_TXT(COIN_SORT_TITLE[coinView.sort] || '거래대금 순')}<span class="ws-live ${liveCls}" id="coinLive"><i></i>LIVE</span>${mlHelpBtn('tabCoin')}`;
}
function coinEmptyHtml() {
  const q = coinView.q.trim();
  return `<div class="sempty">${q ? `‘${escHtml(q)}’ 검색 결과가 없어요.` : '코인 목록을 불러오지 못했어요.'}<br>${q ? '이름·티커·초성으로 다시 찾아보세요.' : '잠시 뒤 다시 시도해 주세요.'}</div>`;
}
function coinBarHtml() {
  const q = coinView.q || '';
  return `<div class="coinbar etfbar" id="coinSortBar" role="group" aria-label="정렬">
      ${COIN_SORTS.map(([k, lb]) => `<button type="button" class="cchip${coinView.sort === k ? ' on' : ''}" data-coin-sort="${k}" aria-pressed="${coinView.sort === k ? 'true' : 'false'}">${AI_TXT(lb)}</button>`).join('')}
    </div>
    <div class="etfsearch">
      <div class="searchbox">
        <svg class="si" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M16 16l4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        <input id="coinQ" type="search" value="${escAttr(q)}" placeholder="${escAttr('코인 이름·티커·초성 검색 (예: 비트코인, BTC, ㅂㅌ)')}" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" aria-label="코인 검색" />
        <button class="clearbtn" id="coinQClear" type="button" aria-label="지우기"${q ? '' : ' hidden'}>${mlSvg('close', '', 13)}</button>
      </div>
    </div>`;
}
function bindCoinBar(host) {
  host.querySelectorAll('[data-coin-sort]').forEach(b => {
    b.onclick = () => {
      const k = b.dataset.coinSort;
      if (coinView.sort === k) return;
      coinView.sort = k;
      if (k === 'cap') {
        const has = Object.keys(COIN_CAPS.map).length > 0;
        if (!has) { loadCoinCaps(true); toast(AI_TXT('코인 시총 불러오는 중…')); }
        else loadCoinCaps(false);
      }
      coinPaintView();
    };
  });
  const inp = host.querySelector('#coinQ'), clr = host.querySelector('#coinQClear');
  if (inp) {
    inp.oninput = () => {
      coinView.q = inp.value;
      if (clr) clr.hidden = !inp.value;
      clearTimeout(coinView._t);
      coinView._t = setTimeout(coinPaintView, 150);
    };
    inp.onkeydown = (e) => {
      if (e.key === 'Enter') { e.preventDefault(); clearTimeout(coinView._t); coinPaintView(); try { inp.blur(); } catch (_) {} }
    };
  }
  if (clr) clr.onclick = () => {
    coinView.q = '';
    if (inp) { inp.value = ''; try { inp.focus(); } catch (_) {} }
    clr.hidden = true;
    clearTimeout(coinView._t);
    coinPaintView();
  };
}
/* 코인 탭 부분 갱신 — 검색창·정렬 칩은 그대로 두고 제목·개수·행만 다시 그린다(입력 포커스 유지) */
function coinPaintView() {
  const host = $('#list');
  if (!host || state.tab !== 'coin') return;
  const items = visibleItems();
  coinAll.drawn = coinRows().map(it => it.id).join(',');
  const rowsEl = host.querySelector('#coinRows');
  if (rowsEl) {
    rowsEl.innerHTML = items.length ? items.map(it => rowHtml(it, !!state.reorder)).join('') : coinEmptyHtml();
    for (const k of Object.keys(rowsById)) delete rowsById[k];
    $$('.row[data-id]', rowsEl).forEach(el => { (rowsById[el.dataset.id] = rowsById[el.dataset.id] || []).push(el); });
  }
  const sec = host.querySelector('.sec');
  if (sec) {
    const sp = sec.querySelector('span'); if (sp) sp.innerHTML = coinSecTitleHtml();
    const em = sec.querySelector('em'); if (em) em.textContent = fmt(items.length, 0);
  }
  host.querySelectorAll('[data-coin-sort]').forEach(b => { const on = b.dataset.coinSort === coinView.sort; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  paint();
}
function applyCoinList(j) {
  const arr = (j && j.ok && Array.isArray(j.items)) ? j.items : [];
  if (!arr.length) return 0;
  for (const c of arr) {
    if (coinAll.man[c.m]) continue;      // 수동 6종은 loadCoins·WS 값을 그대로 둔다
    const id = coinIdOf(c.m);
    const prev = num(c.prev);
    if (!(num(c.p) > 0) || !(prev > 0)) continue;   // 기준가 없는 비정상 행은 건너뛴다
    state.quotes[id] = {
      p: num(c.p), c: num(c.c), pc: num(c.pc), prev,
      open: num(c.op), high: num(c.hi), low: num(c.lo),
      vol: num(c.vq), ts: num(c.t) || Date.now(),
      w52h: num(c.h52), w52l: num(c.l52),
      src:'업비트', delayed: false, mst: '24H',
    };
  }
  coinAll.upbit = { items: arr, at: Date.now(), ok: true };
  rebuildCoinRows();
  const sig = coinRows().map(it => it.id).join(',');
  /* v4.12.10 · 코인 가격 갱신은 검색창을 다시 만들지 않고 행만 제자리 갱신(포커스 유지) */
  if (state.tab === 'coin' && sig !== coinAll.drawn) coinPaintView();
  return arr.length;
}
/* 워커가 막혔을 때 — 브라우저가 업비트 공식 API를 직접 100개 단위로 청크 호출 */
async function coinDirectFetch() {
  const base = 'https://api.upbit.com';
  const mk = await upbitJSON(base + '/v1/market/all?isDetails=false', 9000);
  const list = (Array.isArray(mk) ? mk : []).filter(x => x && String(x.market || '').startsWith('KRW-'));
  if (!list.length) throw new Error('업비트 목록 없음');
  const nameOf = {};
  for (const x of list) nameOf[x.market] = { ko: x.korean_name || '', en: x.english_name || '' };
  const markets = list.map(x => x.market);
  const chunks = [];
  for (let i = 0; i < markets.length; i += 100) chunks.push(markets.slice(i, i + 100));
  const out = [];
  for (const ck of chunks) {
    const j = await upbitJSON(base + '/v1/ticker?markets=' + ck.join(','), 9000);
    for (const t of (Array.isArray(j) ? j : [])) {
      const p = num(t.trade_price);
      if (!(p > 0)) continue;
      const nmx = nameOf[t.market] || {};
      out.push({
        m: String(t.market || '').replace('KRW-', ''), ko: nmx.ko, en: nmx.en,
        p, c: num(t.signed_change_price), pc: num(t.signed_change_rate) * 100,
        prev: num(t.prev_closing_price), op: num(t.opening_price), hi: num(t.high_price), lo: num(t.low_price),
        vol: num(t.acc_trade_price_24h) || 0, vq: num(t.acc_trade_volume_24h) || 0,
        h52: num(t.highest_52_week_price), l52: num(t.lowest_52_week_price),
        t: num(t.trade_timestamp) || Date.now(),
      });
    }
  }
  if (!out.length) throw new Error('업비트 시세 없음');
  out.sort((a, b) => (b.vol || 0) - (a.vol || 0));
  return { ok: true, ex: 'upbit', items: out };
}
async function loadCoinAll() {
  let j = null, lastErr = null;
  try { j = await getJSON(CF_PROXY + '/coin/tickers?ex=upbit', 12000); } catch (e) { lastErr = e; }
  if (!j || !j.ok) {
    try { j = await coinDirectFetch(); } catch (e) { lastErr = e; }
  }
  const n = applyCoinList(j);
  if (!n) throw (lastErr || new Error('코인 전체 목록 실패'));
  state.lastOk = new Date();
  paint();
  saveCache();
}

/* ══════════════════════════════════════════════════════════════
   소스 3c. 🧺 국내 상장 ETF 전체 (약 1,200종 · v4.8.27)
   · 워커 /etf/kr 가 네이버 금융 etfItemList 전체를 20초 캐시하고
     sort(cap|value|up|down) · tab(0~7) · q(이름/코드) · limit(1~200) 로 골라 준다.
   · 항목은 etf_<코드> 로 등록 — 기존 상세 시트(openSheet)의 분봉·일봉·주봉·월봉·년봉·
     AI 종합 분석·차트 캡처·⭐ 즐겨찾기가 그대로 동작한다.
   · ⭐ 담은 ETF 정의는 ml.etf.watch.1 에 남겨 새로고침 뒤에도 관심목록에 보인다. */
const ETF_WATCH_KEY = 'ml.etf.watch.1';
const etfAll = {
  reg: {}, codeId: {}, meta: {},     // id → item / code → id / id → {nav,r3m,val,cap,valText,capText,tab}
  items: [], counts: null, total: 0, matched: 0,
  sig: '', at: 0, ts: 0, src: '', err: '', busy: false, seq: 0, reqSig: '', qTimer: 0,
};
const etfView = { sort: 'cap', tab: '0', q: '', limit: 60 };
const ETF_SORTS = [['cap', '시총순'], ['value', '거래대금'], ['up', '상승률'], ['down', '하락률']];
const ETF_TABS = [['0', '전체'], ['1', '국내지수'], ['2', '업종·테마'], ['3', '파생·레버'], ['4', '해외'], ['6', '채권']];
const ETF_TAB_NAME = { 1: '국내지수', 2: '업종·테마', 3: '파생·레버', 4: '해외', 5: '원자재', 6: '채권', 7: '기타' };
function etfSigOf() { return etfView.sort + '|' + etfView.tab + '|' + String(etfView.q || '').trim(); }
function etfQuery() {
  const q = String(etfView.q || '').trim();
  return '/etf/kr?sort=' + encodeURIComponent(etfView.sort) + '&tab=' + encodeURIComponent(etfView.tab) +
    '&limit=' + etfView.limit + (q ? '&q=' + encodeURIComponent(q) : '');
}
function ensureEtfItem(code, name, tab) {
  const id = 'etf_' + code;
  let it = etfAll.reg[id];
  if (!it) {
    it = { id, ko: name || code, en: '', tk: code, cat: 'etf', src: 'nstk', key: code,
      dp: 0, unit: 'KRW', badge: 'ETF', mk: 'KR', etfTab: num(tab) || 0, ysym: code + '.KS', dyn: true };
    etfAll.reg[id] = it;
  } else {
    if (name) it.ko = name;
    if (num(tab)) it.etfTab = num(tab);
  }
  etfAll.codeId[code] = id;
  return it;
}
/* ⭐ 담아 둔 ETF 정의 복원 — 목록을 받기 전에도 itemById·관심종목 탭이 찾을 수 있게 */
function etfRestoreWatch() {
  const saved = LS.get(ETF_WATCH_KEY, null);
  if (!saved || typeof saved !== 'object') return;
  for (const id of Object.keys(saved)) {
    const x = saved[id];
    if (x && x.code) ensureEtfItem(String(x.code), x.name || '', x.tab);
  }
}
function etfPersistWatch() {
  const out = {};
  for (const id of state.watch) {
    const it = etfAll.reg[id];
    if (it) out[id] = { code: it.key, name: it.ko, tab: it.etfTab || 0 };
  }
  LS.set(ETF_WATCH_KEY, out);
}
function applyEtfList(j, sig) {
  const arr = Array.isArray(j && j.items) ? j.items : [];
  const items = [];
  for (const r of arr) {
    if (!r || !r.code) continue;
    const it = ensureEtfItem(String(r.code), r.name || '', r.tab);
    etfAll.meta[it.id] = {
      tab: num(r.tab), nav: isNum(r.nav) ? r.nav : NaN, r3m: isNum(r.r3m) ? r.r3m : NaN,
      vol: num(r.vol), val: num(r.val), valText: r.valText || '', cap: num(r.cap), capText: r.capText || '',
    };
    const p = num(r.price);
    if (p > 0) {
      const d = num(r.diff);
      state.quotes[it.id] = {
        p, c: isNum(d) ? d : NaN, pc: num(r.pct), prev: isNum(d) ? p - d : NaN, vol: num(r.vol),
        ts: num(j.ts) || Date.now(), src: '네이버', delayed: false, mst: '',
      };
    }
    items.push(it);
  }
  etfAll.items = items;
  if (j.counts) etfAll.counts = j.counts;
  etfAll.total = num(j.total) || etfAll.total;
  etfAll.matched = num(j.matched) || items.length;
  etfAll.ts = num(j.dataTs) || num(j.ts) || Date.now();
  etfAll.at = Date.now();
  etfAll.src = j.src || '';
  etfAll.sig = sig;
  etfAll.err = '';
}
async function loadEtfKr(force) {
  const sig = etfSigOf();
  if (!force && etfAll.sig === sig && etfAll.at && Date.now() - etfAll.at < 12000) return etfAll.items;
  if (etfAll.busy && etfAll.reqSig === sig) return etfAll.items;
  const my = ++etfAll.seq;
  etfAll.busy = true; etfAll.reqSig = sig;
  try {
    const j = await mlApiJSON(etfQuery(), 15000);
    if (my !== etfAll.seq) return etfAll.items;
    if (!j || !j.ok) throw new Error((j && j.error) || 'ETF 목록 오류');
    applyEtfList(j, sig);
  } catch (e) {
    if (my === etfAll.seq) etfAll.err = String((e && e.message) || e);
  } finally {
    if (my === etfAll.seq) etfAll.busy = false;
  }
  if (my === etfAll.seq && state.tab === 'etf') etfPaintView();
  return etfAll.items;
}

/* ── 🧺 국내 ETF 전용 뷰 ───────────────────────────────── */
function etfRowHtml(it) {
  const m = etfAll.meta[it.id] || {};
  const q = state.quotes[it.id] || {};
  const ch = changePair(it, q);
  const r3m = isNum(m.r3m) ? m.r3m : NaN;
  const r3mTxt = isNum(r3m) ? (r3m > 0 ? '+' : '') + r3m.toFixed(2) + '%' : '–';
  const navTxt = isNum(m.nav) ? fmt(m.nav, m.nav >= 100 ? 0 : 2) : '–';
  return `<button class="row etfrow" data-id="${it.id}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${escHtml(nm(it))}</span></div>
      <div class="r-meta"><span class="badge etf">ETF</span><span class="r-tk">${escHtml(it.key)}</span><span class="etf-cat">${escHtml(ETF_TAB_NAME[m.tab] || '')}</span></div>
      <div class="etf-s"><span>NAV <b>${navTxt}</b></span><span>3개월 <b class="${dirOf(r3m)}">${r3mTxt}</b></span></div>
      <div class="etf-s"><span>거래대금 <b>${escHtml(m.valText || '–')}</b></span><span>시총 <b>${escHtml(m.capText || '–')}</b></span></div>
    </div>
    <div class="r-price">
      <span class="px ${ch.cls}">${pricePlainHTML(it, q)}</span>
      <span class="chg ${ch.cls}"><i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}</span>
    </div>
  </button>`;
}
function etfBarHtml() {
  const q = etfView.q || '';
  const c = etfAll.counts || null;
  const cntEl = (k) => {
    if (!c) return '';
    const n = k === '0' ? num(c.all) : num(c[k]);
    return `<em>${isNum(n) ? fmt(n, 0) : '0'}</em>`;
  };
  return `<div class="coinbar etfbar" id="etfSortBar" role="group" aria-label="정렬">
      ${ETF_SORTS.map(([k, lb]) => `<button type="button" class="cchip${etfView.sort === k ? ' on' : ''}" data-etfsort="${k}" aria-pressed="${etfView.sort === k}">${lb}</button>`).join('')}
    </div>
    <div class="coinbar etfbar" id="etfTabBar" role="group" aria-label="분류">
      ${ETF_TABS.map(([k, lb]) => `<button type="button" class="cchip${etfView.tab === k ? ' on' : ''}" data-etftab="${k}" aria-pressed="${etfView.tab === k}">${lb}${cntEl(k)}</button>`).join('')}
    </div>
    <div class="etfsearch">
      <div class="searchbox">
        <svg class="si" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M16 16l4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        <input id="etfQ" type="search" value="${escAttr(q)}" placeholder="ETF 이름·코드 검색 (예: KODEX, TIGER, S&P, 반도체, 배당)" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" aria-label="ETF 검색" />
        <button class="clearbtn" id="etfQClear" type="button" aria-label="지우기"${q ? '' : ' hidden'}>${mlSvg('close', '', 13)}</button>
      </div>
    </div>`;
}
function etfSecHtml() {
  const sl = (ETF_SORTS.find((x) => x[0] === etfView.sort) || ['', '시총순'])[1];
  const q = etfView.q.trim();
  let em = '…';
  if (etfAll.sig === etfSigOf()) {
    const shown = etfAll.items.length, matched = etfAll.matched || shown;
    if (matched > shown) em = `${fmt(shown, 0)} / ${fmt(matched, 0)}`;
    else if (etfView.tab === '0' && !q && etfAll.total > shown) em = `${fmt(shown, 0)} / ${fmt(etfAll.total, 0)}`;
    else em = fmt(shown, 0);
  }
  return `<div class="sec" id="etfSec"><span>🧺 국내 ETF · ${sl}${q ? ' · ' + escHtml(q) : ''}${mlHelpBtn('tabEtf')}</span><em id="etfCount">${em}</em></div>`;
}
function etfRowsHtml() {
  if (etfAll.sig !== etfSigOf()) return `<div class="sloading"><span class="spinner"></span> ETF 목록을 불러오는 중…</div>`;
  if (!etfAll.items.length) {
    if (etfAll.err) return `<div class="sempty">ETF 목록을 불러오지 못했어요.<br>잠시 뒤 다시 시도해 주세요.<br><button class="ghost tiny" id="etfRetry" type="button">다시 시도</button></div>`;
    return `<div class="sempty">찾는 ETF가 없어요.<br>검색어나 분류를 바꿔 보세요.</div>`;
  }
  return etfAll.items.map(etfRowHtml).join('');
}
function bindEtfRows(host) {
  const root = host || document;
  root.querySelectorAll('#etfRows .etfrow').forEach((el) => { el.onclick = () => openSheet(el.dataset.id); });
  const rt = root.querySelector('#etfRetry');
  if (rt) rt.onclick = () => { etfAll.at = 0; loadEtfKr(true); };
}
function bindEtfView(host) {
  host.querySelectorAll('[data-etfsort]').forEach((b) => {
    b.onclick = () => {
      if (etfView.sort === b.dataset.etfsort) return;
      etfView.sort = b.dataset.etfsort;
      renderList();
    };
  });
  host.querySelectorAll('[data-etftab]').forEach((b) => {
    b.onclick = () => {
      if (etfView.tab === b.dataset.etftab) return;
      etfView.tab = b.dataset.etftab;
      renderList();
    };
  });
  const inp = host.querySelector('#etfQ');
  const clr = host.querySelector('#etfQClear');
  if (inp) {
    inp.oninput = () => {
      etfView.q = inp.value;
      if (clr) clr.hidden = !inp.value;
      clearTimeout(etfAll.qTimer);
      etfAll.qTimer = setTimeout(() => { loadEtfKr(true); }, 220);
    };
    inp.onkeydown = (e) => {
      if (e.key === 'Enter') { e.preventDefault(); clearTimeout(etfAll.qTimer); loadEtfKr(true); try { inp.blur(); } catch (_) {} }
    };
  }
  if (clr) clr.onclick = () => {
    etfView.q = '';
    if (inp) { inp.value = ''; try { inp.focus(); } catch (_) {} }
    clr.hidden = true;
    clearTimeout(etfAll.qTimer);
    loadEtfKr(true);
  };
  bindEtfRows(host);
}
/* 응답 뒤 행·개수만 다시 그린다 — 검색 입력 중에는 칸을 다시 만들지 않는다(포커스 유지) */
function etfPaintView() {
  const host = $('#list');
  if (!host || state.tab !== 'etf') return;
  const rows = host.querySelector('#etfRows');
  if (rows) { rows.innerHTML = etfRowsHtml(); bindEtfRows(host); }
  const sec = host.querySelector('#etfSec');
  if (sec) sec.outerHTML = etfSecHtml();
  const c = etfAll.counts;
  if (c) host.querySelectorAll('[data-etftab]').forEach((b) => {
    const k = b.dataset.etftab;
    let em = b.querySelector('em');
    if (!em) { em = document.createElement('em'); b.appendChild(em); }
    const n = k === '0' ? num(c.all) : num(c[k]);
    em.textContent = isNum(n) ? fmt(n, 0) : '0';
  });
  host.querySelectorAll('[data-etftab]').forEach((b) => { const on = b.dataset.etftab === etfView.tab; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  host.querySelectorAll('[data-etfsort]').forEach((b) => { const on = b.dataset.etfsort === etfView.sort; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
}
function renderEtfList(host) {
  host.innerHTML = `<div class="etfview">
      ${etfBarHtml()}
      ${etfSecHtml()}
      <div id="etfRows">${etfRowsHtml()}</div>
      <div class="listfoot">ETF 시세·NAV·수익률은 네이버 금융 기준이에요.<br>시세는 참고용이며 투자 판단의 책임은 본인에게 있습니다.</div>
    </div>`;
  bindEtfView(host);
  if (etfAll.sig !== etfSigOf() || !etfAll.at || Date.now() - etfAll.at > 20000) loadEtfKr(true);
}

/* ══════════════════════════════════════════════════════════════
   v4.8.29 · 🏢 주식 전용 뷰 — KR 국장(/stocks/kr) + US 미장(ITEMS 미국 주식 71종)
   · 국장: 워커 /stocks/kr — 네이버 시총·거래대금·상승·하락 상위를 합친 목록(20초 캐시)
   · 미장: CNBC 실시간 시세(시총은 mktcapView 파싱) · 거래대금 = 현재가 × 거래량
   · 1단 시장(KR 국장 | US 미장) → 2단 정렬 → 3단 분류 → 4단 검색
   · 클릭 → 기존 상세 시트(openSheet) + [N] 종토방 (src nstk · cat stk → jongtoUrl 그대로)
   ══════════════════════════════════════════════════════════════ */
const KR_WATCH_KEY = 'ml.kr.watch.1';
const krAll = {
  reg: {}, codeId: {}, meta: {},     // id → item / code → id / id → {market, sector, value, cap, …}
  items: [], counts: null, total: 0, matched: 0,
  sig: '', at: 0, ts: 0, src: '', err: '', busy: false, seq: 0, reqSig: '', qTimer: 0,
};
const stkView = { market: 'KR', sort: 'cap', tab: 'all', q: '', limit: 60 };
const STK_SORTS = [['cap', '시총순'], ['value', '거래대금'], ['up', '상승률'], ['down', '하락률']];
const STK_KR_TABS = [['all', '전체'], ['kospi', '코스피'], ['kosdaq', '코스닥'], ['semi', '반도체·AI'],
  ['battery', '2차전지·자동차'], ['bio', '바이오'], ['finance', '금융·지주'], ['internet', '인터넷·SW'], ['industry', '산업·에너지']];
const STK_US_TABS = [['all', '전체'], ['big', '빅테크·AI'], ['semi', '반도체'], ['finance', '금융·결제'],
  ['consumer', '소비·헬스케어'], ['industry', '에너지·산업']];
const STK_SECTOR_LABEL = { semi:'반도체·AI', battery:'2차전지·자동차', bio:'바이오', finance:'금융·지주', internet:'인터넷·SW', industry:'산업·에너지' };
const STK_US_TAB_LABEL = { all:'전체', big:'빅테크·AI', semi:'반도체', finance:'금융·결제', consumer:'소비·헬스케어', industry:'에너지·산업' };
/* 미국 주식 섹터 — 기존 12종 + v4.8.29 추가 59종 */
const US_STK_SECTOR = {
  /* big — 빅테크·AI */
  aapl:'big', msft:'big', amzn:'big', googl:'big', meta:'big', orcl:'big', crm:'big', adbe:'big', ibm:'big',
  now:'big', pltr:'big', snow:'big', dell:'big',
  /* semi — 반도체 */
  nvda:'semi', avgo:'semi', amd:'semi', mu:'semi', tsm:'semi', asml:'semi', arm:'semi', intc:'semi', qcom:'semi',
  txn:'semi', amat:'semi', lrcx:'semi', klac:'semi', adi:'semi', mrvl:'semi', nxpi:'semi', mpwr:'semi',
  /* finance — 금융·결제 */
  jpm:'finance', bac:'finance', wfc:'finance', c:'finance', gs:'finance', ms:'finance', v:'finance', brkb:'finance',
  ma:'finance', axp:'finance', pypl:'finance',
  /* consumer — 소비·헬스케어 */
  lly:'consumer', jnj:'consumer', unh:'consumer', pfe:'consumer', mrk:'consumer', abbv:'consumer', tmo:'consumer',
  amgn:'consumer', gild:'consumer', cost:'consumer', wmt:'consumer', hd:'consumer', mcd:'consumer', nke:'consumer',
  sbux:'consumer', pg:'consumer', ko:'consumer', pep:'consumer', dis:'consumer', nflx:'consumer', tsla:'consumer',
  /* industry — 에너지·산업 */
  xom:'industry', cvx:'industry', cop:'industry', cat:'industry', ba:'industry', ge:'industry', hon:'industry',
  rtx:'industry', lmt:'industry', ups:'industry',
};
let stkUsOrderSig = '';
function krSigOf() { return stkView.sort + '|' + stkView.tab + '|' + String(stkView.q || '').trim(); }
function krQuery() {
  const q = String(stkView.q || '').trim();
  return '/stocks/kr?sort=' + encodeURIComponent(stkView.sort) + '&tab=' + encodeURIComponent(stkView.tab) +
    '&limit=' + stkView.limit + (q ? '&q=' + encodeURIComponent(q) : '');
}
/* 국내 종목은 기존 ITEMS(nstk)에 같은 코드가 있으면 그대로 재사용하고(⭐ 관심종목 호환),
   나머지는 kr_<코드> 임시 항목으로 등록한다 */
function ensureKrItem(code, name, market, sector) {
  code = String(code || '').trim();
  if (!code) return null;
  const ex = ITEMS.find((x) => x.src === 'nstk' && x.key === code);
  let it = ex || krAll.reg['kr_' + code];
  if (!it) {
    it = { id: 'kr_' + code, ko: name || code, en: '', tk: code, cat: 'stk', src: 'nstk', key: code,
      dp: 0, unit: 'KRW', badge: market || 'KOSPI', mk: 'KR', krMkt: market || 'KOSPI', krSector: sector || '',
      ysym: code + (market === 'KOSDAQ' ? '.KQ' : '.KS'), dyn: true };
    krAll.reg[it.id] = it;
  } else {
    if (!ex && name) it.ko = name;
    if (!ex && market) { it.badge = market; it.krMkt = market; }
    if (sector) it.krSector = sector;
    if (!ex && market) it.ysym = code + (market === 'KOSDAQ' ? '.KQ' : '.KS');
  }
  krAll.codeId[code] = it.id;
  return it;
}
/* ⭐ 담아 둔 국내 주식 정의 복원 — 목록을 받기 전에도 itemById·관심종목 탭이 찾게 */
function krRestoreWatch() {
  const saved = LS.get(KR_WATCH_KEY, null);
  if (!saved || typeof saved !== 'object') return;
  for (const id of Object.keys(saved)) {
    const x = saved[id];
    if (x && x.code) ensureKrItem(String(x.code), x.name || '', x.market || 'KOSPI', x.sector || '');
  }
}
function krPersistWatch() {
  const out = {};
  for (const id of state.watch) {
    const it = krAll.reg[id];
    if (it) out[id] = { code: it.key, name: it.ko, market: it.badge || 'KOSPI', sector: it.krSector || '' };
  }
  LS.set(KR_WATCH_KEY, out);
}
function applyKrList(j, sig) {
  const arr = Array.isArray(j && j.items) ? j.items : [];
  const items = [];
  for (const r of arr) {
    if (!r || !r.code) continue;
    const it = ensureKrItem(String(r.code), r.name || '', r.market || 'KOSPI', r.sector || '');
    if (!it) continue;
    krAll.meta[it.id] = { market: r.market || 'KOSPI', sector: r.sector || '',
      value: num(r.value), valueText: r.valueText || '', cap: num(r.cap), capText: r.capText || '' };
    const p = num(r.price);
    if (p > 0) {
      /* v4.12.3 · 국장 목록(KRX 기준)이 5초 실시간(NXT·네이버) 시세를 덮어쓰지 못하게 가드
         — 60초 내 받은 실시간 값이 있거나 NXT 프리·애프터가 열려 있으면 시세는 그대로 두고 meta만 갱신 */
      const old = state.quotes[it.id];
      const fresh = old && isNum(old.ts) && (Date.now() - old.ts < 60000);
      if (!fresh && !nxtLive(it)) {
        const d = num(r.diff);
        state.quotes[it.id] = { p, c: isNum(d) ? d : NaN, pc: num(r.pct), prev: isNum(d) ? p - d : NaN,
          vol: num(r.volume), ts: num(j.ts) || Date.now(), src: '네이버', delayed: false, mst: '' };
      }
    }
    items.push(it);
  }
  krAll.items = items;
  if (j.counts) krAll.counts = j.counts;
  krAll.total = num(j.total) || krAll.total;
  krAll.matched = num(j.matched) || items.length;
  krAll.ts = num(j.dataTs) || num(j.ts) || Date.now();
  krAll.at = Date.now();
  krAll.src = j.src || '';
  krAll.sig = sig;
  krAll.err = '';
}
async function loadStocksKr(force) {
  const sig = krSigOf();
  if (!force && krAll.sig === sig && krAll.at && Date.now() - krAll.at < 12000) return krAll.items;
  if (krAll.busy && krAll.reqSig === sig) return krAll.items;
  const my = ++krAll.seq;
  krAll.busy = true; krAll.reqSig = sig;
  try {
    const j = await mlApiJSON(krQuery(), 15000);
    if (my !== krAll.seq) return krAll.items;
    if (!j || !j.ok) throw new Error((j && j.error) || '주식 목록 오류');
    applyKrList(j, sig);
  } catch (e) {
    if (my === krAll.seq) krAll.err = String((e && e.message) || e);
  } finally {
    if (my === krAll.seq) krAll.busy = false;
  }
  if (my === krAll.seq && state.tab === 'stk') stkPaintView();
  return krAll.items;
}
/* ── 미장(미국 주식) — ITEMS · state.quotes(CNBC) 기준 정렬·분류·검색 ── */
function usStkItems() { return ITEMS.filter((it) => it.cat === 'stk' && it.mk === 'US'); }
function usSectorOf(it) { return US_STK_SECTOR[it.id] || ''; }
function usCap(it) { const q = state.quotes[it.id] || {}; return isNum(q.mktcap) ? q.mktcap : NaN; }
function usVal(it) { const q = state.quotes[it.id] || {}; return (isNum(q.p) && isNum(q.vol)) ? q.p * q.vol : NaN; }
function usPct(it) { const q = state.quotes[it.id] || {}; return isNum(q.pc) ? q.pc : NaN; }
function usStkFiltered() {
  const qRaw = String(stkView.q || '').trim();
  const q = qRaw.toLowerCase().replace(/\s+/g, '');
  const tab = stkView.tab;
  return usStkItems().filter((it) => {
    if (tab !== 'all' && usSectorOf(it) !== tab) return false;
    if (q) {
      const hay = [it.ko, it.en, it.tk, it.id].concat(it.al || []).filter(Boolean).join('|').toLowerCase().replace(/\s+/g, '');
      if (!hay.includes(q) && !choHit([it.ko, it.en, ...(it.al || [])], qRaw)) return false;   /* v4.12.10 · 초성 검색 */
    }
    return true;
  });
}
function usStkSorted() {
  const sort = stkView.sort;
  const arr = usStkFiltered();
  const N = (v, asc) => (isNaN(v) ? (asc ? Infinity : -Infinity) : v);
  return arr.map((it) => ({ it, cap: usCap(it), value: usVal(it), pct: usPct(it) }))
    .sort((a, b) => sort === 'value' ? (N(b.value, 0) - N(a.value, 0)) || (N(b.cap, 0) - N(a.cap, 0))
      : sort === 'up' ? (N(b.pct, 0) - N(a.pct, 0)) || (N(b.cap, 0) - N(a.cap, 0))
      : sort === 'down' ? (N(a.pct, 1) - N(b.pct, 1)) || (N(b.cap, 0) - N(a.cap, 0))
      : (N(b.cap, 0) - N(a.cap, 0)) || (N(b.value, 0) - N(a.value, 0)))
    .map((x) => x.it);
}
function usStkCounts() {
  const c = { all: 0, big: 0, semi: 0, finance: 0, consumer: 0, industry: 0 };
  for (const it of usStkItems()) { c.all++; const s = usSectorOf(it); if (s && c[s] != null) c[s]++; }
  return c;
}
function fmtUsdBig(v) {
  if (!isNum(v) || v <= 0) return '–';
  if (v >= 1e12) return '$' + (v / 1e12).toFixed(2) + 'T';
  if (v >= 1e9) return '$' + (v / 1e9).toFixed(1) + 'B';
  if (v >= 1e6) return '$' + (v / 1e6).toFixed(1) + 'M';
  return '$' + fmt(v, 0);
}
/* ── 행 ─────────────────────────────────────────────────── */
/* v4.12.3 · 국장 거래대금 표기 — KRX 거래대금이 0이면(장전) 숫자 0 대신 NXT 거래대금 또는 `개장 전`/`–` */
function wonEokTxt(v) {
  const n = Math.abs(num(v));
  if (!(n > 0)) return '–';
  if (n >= 1e12) { const jo = Math.floor(n / 1e12); const eok = Math.round((n % 1e12) / 1e8); return jo + '조' + (eok ? ' ' + fmt(eok, 0) + '억' : ''); }
  if (n >= 1e8) return fmt(Math.round(n / 1e8), 0) + '억';
  if (n >= 1e4) return fmt(Math.round(n / 1e4), 0) + '만';
  return fmt(Math.round(n), 0);
}
function krValTxt(it) {
  const m = krAll.meta[it.id] || {};
  const q = state.quotes[it.id] || {};
  if (isNum(m.value) && m.value > 0 && m.valueText) return m.valueText;
  const nxv = q.nx && isNum(q.nx.value) ? q.nx.value : NaN;
  if (isNum(nxv) && nxv > 0) return wonEokTxt(nxv);
  const t = tzClock(TZ.KR);
  return (!t.weekend && t.mins < 540) ? '개장 전' : '–';
}
function krStkRowHtml(it) {
  const m = krAll.meta[it.id] || {};
  const q = state.quotes[it.id] || {};
  const ch = changePair(it, q);
  const mk = m.market || it.krMkt || 'KOSPI';
  const sec = m.sector || it.krSector || '';
  const secLb = STK_SECTOR_LABEL[sec] || '';
  const nx = nxtLive(it);
  return `<button class="row etfrow stkrow" data-id="${it.id}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${escHtml(nm(it))}</span></div>
      <div class="r-meta"><span class="badge ${mk === 'KOSDAQ' ? 'kosdaq' : 'kr'}">${mk}</span><span class="r-tk">${escHtml(it.key)}</span>${secLb ? `<span class="etf-cat">${escHtml(secLb)}</span>` : ''}<span class="badge nxt" data-nxtb${nx ? '' : ' hidden'}>${escHtml(nx ? nxtLabel(nx) : 'NXT 프리')}</span></div>
      <div class="etf-s"><span>시총 <b data-stkcap>${escHtml(m.capText || '–')}</b></span><span>거래대금 <b data-stkval>${escHtml(krValTxt(it))}</b></span></div>
    </div>
    <div class="r-price">
      <span class="px ${ch.cls}">${pricePlainHTML(it, q)}</span>
      <span class="chg ${ch.cls}"><i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}</span>
    </div>
  </button>`;
}
function usStkRowHtml(it) {
  const q = state.quotes[it.id] || {};
  const ch = changePair(it, q);
  const secLb = STK_US_TAB_LABEL[usSectorOf(it)] || '';
  return `<button class="row etfrow stkrow" data-id="${it.id}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${escHtml(nm(it))}</span></div>
      <div class="r-meta"><span class="badge us">US</span><span class="r-tk">${escHtml(it.tk)}</span>${secLb ? `<span class="etf-cat">${escHtml(secLb)}</span>` : ''}</div>
      <div class="etf-s"><span>시총 <b data-stkcap>${fmtUsdBig(usCap(it))}</b></span><span>거래대금 <b data-stkval>${fmtUsdBig(usVal(it))}</b></span></div>
    </div>
    <div class="r-price">
      <span class="px ${ch.cls}">${pricePlainHTML(it, q)}</span>
      <span class="chg ${ch.cls}"><i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}</span>
    </div>
  </button>`;
}
/* ── 상단 바: 1단 시장 · 2단 정렬 · 3단 분류 · 4단 검색 ─────── */
function stkTabList() { return stkView.market === 'KR' ? STK_KR_TABS : STK_US_TABS; }
function stkCountNum(k) {
  if (stkView.market === 'KR') { const c = krAll.counts; return c ? num(c[k]) : NaN; }
  return usStkCounts()[k] || 0;
}
function stkBarHtml() {
  const q = stkView.q || '';
  const tabs = stkTabList();
  const cntEl = (k) => {
    const n = stkCountNum(k);
    return Number.isFinite(n) ? `<em>${fmt(n, 0)}</em>` : '';
  };
  const ph = stkView.market === 'KR'
    ? '주식 이름·코드·초성 검색 (예: 삼성전자, 005930, ㅅㅅ)'
    : '미국 주식 이름·티커·초성 검색 (예: 엔비디아, NVDA, ㅇㅂ)';
  return `<div class="coinbar stkbar" id="stkMktBar" role="group" aria-label="시장">
      <button type="button" class="cchip${stkView.market === 'KR' ? ' on' : ''}" data-stkmkt="KR" aria-pressed="${stkView.market === 'KR'}">${mlFlag('kr')} 국장</button>
      <button type="button" class="cchip${stkView.market === 'US' ? ' on' : ''}" data-stkmkt="US" aria-pressed="${stkView.market === 'US'}">${mlFlag('us')} 미장</button>
      <button type="button" class="cchip heat-chip" id="stkHeatBtn" aria-label="미장 히트맵 열기">🗺️ 미장 히트맵</button>
    </div>
    <div class="coinbar etfbar" id="stkSortBar" role="group" aria-label="정렬">
      ${STK_SORTS.map(([k, lb]) => `<button type="button" class="cchip${stkView.sort === k ? ' on' : ''}" data-stksort="${k}" aria-pressed="${stkView.sort === k}">${lb}</button>`).join('')}
    </div>
    <div class="coinbar etfbar" id="stkTabBar" role="group" aria-label="분류">
      ${tabs.map(([k, lb]) => `<button type="button" class="cchip${stkView.tab === k ? ' on' : ''}" data-stktab="${k}" aria-pressed="${stkView.tab === k}">${lb}${cntEl(k)}</button>`).join('')}
    </div>
    <div class="etfsearch">
      <div class="searchbox">
        <svg class="si" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M16 16l4.5 4.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        <input id="stkQ" type="search" value="${escAttr(q)}" placeholder="${escAttr(ph)}" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" aria-label="주식 검색" />
        <button class="clearbtn" id="stkQClear" type="button" aria-label="지우기"${q ? '' : ' hidden'}>${mlSvg('close', '', 13)}</button>
      </div>
    </div>`;
}
function stkSecHtml() {
  const sl = (STK_SORTS.find((x) => x[0] === stkView.sort) || ['', '시총순'])[1];
  const q = stkView.q.trim();
  const mkLb = stkView.market === 'KR' ? '국내 주식' : '해외 주식';
  let em = '…';
  if (stkView.market === 'KR') {
    if (krAll.sig === krSigOf()) {
      const shown = krAll.items.length, matched = krAll.matched || shown;
      if (matched > shown) em = `${fmt(shown, 0)} / ${fmt(matched, 0)}`;
      else if (stkView.tab === 'all' && !q && krAll.total > shown) em = `${fmt(shown, 0)} / ${fmt(krAll.total, 0)}`;
      else em = fmt(shown, 0);
    }
  } else {
    const shown = usStkSorted().length;
    em = fmt(shown, 0);
  }
  return `<div class="sec" id="stkSec"><span>🏢 ${mkLb} · ${sl}${q ? ' · ' + escHtml(q) : ''}${mlHelpBtn('tabStk')}</span><em id="stkCount">${em}</em></div>`;
}
function stkRowsHtml() {
  if (stkView.market === 'KR') {
    if (krAll.sig !== krSigOf()) return `<div class="sloading"><span class="spinner"></span> 주식 목록을 불러오는 중…</div>`;
    if (!krAll.items.length) {
      if (krAll.err) return `<div class="sempty">주식 목록을 불러오지 못했어요.<br>잠시 뒤 다시 시도해 주세요.<br><button class="ghost tiny" id="stkRetry" type="button">다시 시도</button></div>`;
      return `<div class="sempty">찾는 종목이 없어요.<br>검색어나 분류를 바꿔 보세요.</div>`;
    }
    return krAll.items.map(krStkRowHtml).join('');
  }
  const arr = usStkSorted();
  if (!arr.length) return `<div class="sempty">찾는 종목이 없어요.<br>검색어나 분류를 바꿔 보세요.</div>`;
  return arr.map(usStkRowHtml).join('');
}
function bindStkRows(host) {
  const root = host || document;
  root.querySelectorAll('#stkRows .stkrow').forEach((el) => { el.onclick = () => openSheet(el.dataset.id); });
  const rt = root.querySelector('#stkRetry');
  if (rt) rt.onclick = () => { krAll.at = 0; loadStocksKr(true); };
}
function bindStkView(host) {
  host.querySelectorAll('[data-stkmkt]').forEach((b) => {
    b.onclick = () => {
      const mk = b.dataset.stkmkt === 'US' ? 'US' : 'KR';
      if (stkView.market === mk) return;
      stkView.market = mk; stkView.tab = 'all'; stkView.q = '';
      renderList();
    };
  });
  const stkHeatBtn = host.querySelector('#stkHeatBtn');
  if (stkHeatBtn) stkHeatBtn.onclick = () => openHeat();
  host.querySelectorAll('[data-stksort]').forEach((b) => {
    b.onclick = () => {
      if (stkView.sort === b.dataset.stksort) return;
      stkView.sort = b.dataset.stksort;
      renderList();
    };
  });
  host.querySelectorAll('[data-stktab]').forEach((b) => {
    b.onclick = () => {
      if (stkView.tab === b.dataset.stktab) return;
      stkView.tab = b.dataset.stktab;
      renderList();
    };
  });
  const inp = host.querySelector('#stkQ');
  const clr = host.querySelector('#stkQClear');
  const refilter = () => {
    if (stkView.market === 'KR') {
      if (krAll.at && Date.now() - krAll.at < 8000 && krAll.sig !== krSigOf()) { krAll.at = 0; }
      loadStocksKr(true);
    } else {
      stkPaintView();
    }
  };
  if (inp) {
    inp.oninput = () => {
      stkView.q = inp.value;
      if (clr) clr.hidden = !inp.value;
      clearTimeout(krAll.qTimer);
      krAll.qTimer = setTimeout(refilter, 220);
    };
    inp.onkeydown = (e) => {
      if (e.key === 'Enter') { e.preventDefault(); clearTimeout(krAll.qTimer); refilter(); try { inp.blur(); } catch (_) {} }
    };
  }
  if (clr) clr.onclick = () => {
    stkView.q = '';
    if (inp) { inp.value = ''; try { inp.focus(); } catch (_) {} }
    clr.hidden = true;
    clearTimeout(krAll.qTimer);
    if (stkView.market === 'KR') { krAll.at = 0; loadStocksKr(true); }
    else stkPaintView();
  };
  bindStkRows(host);
}
/* 응답 뒤 행·개수만 다시 그린다 — 검색 입력 중에는 칸을 다시 만들지 않는다(포커스 유지) */
function stkPaintView() {
  const host = $('#list');
  if (!host || state.tab !== 'stk') return;
  const rows = host.querySelector('#stkRows');
  if (rows) { rows.innerHTML = stkRowsHtml(); bindStkRows(host); }
  const sec = host.querySelector('#stkSec');
  if (sec) sec.outerHTML = stkSecHtml();
  host.querySelectorAll('[data-stktab]').forEach((b) => {
    const k = b.dataset.stktab;
    const n = stkCountNum(k);
    let em = b.querySelector('em');
    if (Number.isFinite(n)) { if (!em) { em = document.createElement('em'); b.appendChild(em); } em.textContent = fmt(n, 0); }
    else if (em) em.remove();
    const on = k === stkView.tab; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
  host.querySelectorAll('[data-stksort]').forEach((b) => { const on = b.dataset.stksort === stkView.sort; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  host.querySelectorAll('[data-stkmkt]').forEach((b) => { const on = b.dataset.stkmkt === stkView.market; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  const inp = host.querySelector('#stkQ');
  if (inp && inp.value !== stkView.q) inp.value = stkView.q;
  stkUsOrderSig = stkView.market === 'US' ? usStkSorted().map((x) => x.id).join(',') : '';
}
function renderStkList(host) {
  host.innerHTML = `<div class="etfview stkview">
      ${stkBarHtml()}
      <div class="ovwrap ovwrap-stk" id="stkOvWrap"></div>
      ${stkSecHtml()}
      <div id="stkRows">${stkRowsHtml()}</div>
      <div class="listfoot">국내 주식은 네이버 금융, 미국 주식은 CNBC 기준이에요.<br>시세는 참고용이며 투자 판단의 책임은 본인에게 있습니다.</div>
    </div>`;
  bindStkView(host);
  /* v4.9.5 · 🌙 국장 상단에도 주말·야간 해외 추정가 — 정규장에는 접힌 보조 카드
     v4.9.9d · 🏦 주식 > US 미장 탭에도 같은 카드(기본 필터 '미장 17종') */
  const ovh = host.querySelector('#stkOvWrap');
  if (ovh) {
    OV.scope = (stkView.market === 'US') ? 'us' : '';
    ovh.innerHTML = ovCardHtml();
    OV.scope = '';
    if (!OV.at && !OV.busy) loadOvRef();
    ovTileSparkSync();
  }
  stkUsOrderSig = stkView.market === 'US' ? usStkSorted().map((x) => x.id).join(',') : '';
  if (stkView.market === 'KR' && (krAll.sig !== krSigOf() || !krAll.at || Date.now() - krAll.at > 20000)) loadStocksKr(true);
}
/* 실시간 시세가 올 때 행의 가격·등락만 제자리에서 갱신 */
function stkPaintQuotes() {
  if (state.tab !== 'stk') return;
  const host = $('#list'); if (!host) return;
  host.querySelectorAll('.stkrow').forEach((el) => {
    const it = itemById(el.dataset.id); if (!it) return;
    const q = state.quotes[it.id];
    const ch = changePair(it, q);
    const px = el.querySelector('.px'), cg = el.querySelector('.chg');
    if (px) { px.innerHTML = pricePlainHTML(it, q); px.classList.remove('up', 'down', 'flat'); px.classList.add(ch.cls); }
    if (cg) { cg.className = 'chg ' + ch.cls; cg.innerHTML = `<i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}`; }
    if (it.mk === 'US') {
      const capEl = el.querySelector('[data-stkcap]'), valEl = el.querySelector('[data-stkval]');
      if (capEl) capEl.textContent = fmtUsdBig(usCap(it));
      if (valEl) valEl.textContent = fmtUsdBig(usVal(it));
    } else if (it.mk === 'KR') {
      const m = krAll.meta[it.id] || {};
      const capEl = el.querySelector('[data-stkcap]'), valEl = el.querySelector('[data-stkval]');
      if (capEl) capEl.textContent = m.capText || '–';
      if (valEl) valEl.textContent = krValTxt(it);
      /* v4.12.3 · NXT 프리·애프터 배지 제자리 갱신 */
      const nxEl = el.querySelector('[data-nxtb]');
      if (nxEl) {
        const nx = nxtLive(it);
        if (nx) { nxEl.hidden = false; nxEl.textContent = nxtLabel(nx); }
        else nxEl.hidden = true;
      }
    }
  });
}

/* ══════════════════════════════════════════════════════════════
   v4.9.5 · 🌙 주말·야간 해외 추정가 (추정)
   ─ 요청: "코스피랩처럼 주말에도 주요 주식 시세 나오게 하되, 잘 구분해서
     주말·야간 참고가라고 알 수 있게"
   ─ 데이터: 워커 GET /kr/overseas-ref — Gate·OKX·KuCoin 24시간 무기한 선물가 × 원/달러.
     정규장 공식(KRX) 시세와 절대 섞이지 않게 제목·배지·안내문으로 분리한다.
   ─ 노출: 홈(글로벌 마켓 위) + 🏢 주식 > KR 국장 상단.
     주말·야간·시간외에는 펼쳐 강조하고, 정규장(09:00~15:30)에는 접힌 보조 카드로 둔다.
   ─ 캡처: 432×2.5 = 1080px 다크&골드 카드 — 제목 아래 'KRX 공식 시세 아님' 배지 명시.
   ─ 문구: 카드는 data-i18n-skip 으로 i18n 부분 치환에서 빼고, 아래 OV_SAY 4개 언어를 쓴다
     (금요일 종가 대비·KRX 공식 시세 아님 같은 문장이 단어 단위로 섞여 번역되던 것 방지).
   ══════════════════════════════════════════════════════════════ */
/* v4.9.9 · 40종 확장 — group('kr'|'idx'|'cmd'|'us'|'fx') · unit('krw'|'pt'|'usd'|'fx') · digits */
const OV_META = [
  /* KR 국내 — 원화 환산(코스피200만 포인트) */
  { code: '005930', ko: '삼성전자', en: 'Samsung Electronics', group: 'kr', unit: 'krw', digits: 0 },
  { code: '000660', ko: 'SK하이닉스', en: 'SK hynix', group: 'kr', unit: 'krw', digits: 0 },
  { code: '005380', ko: '현대차', en: 'Hyundai Motor', group: 'kr', unit: 'krw', digits: 0 },
  { code: '009150', ko: '삼성전기', en: 'Samsung Electro-Mechanics', group: 'kr', unit: 'krw', digits: 0 },
  { code: '035420', ko: 'NAVER', en: 'NAVER', group: 'kr', unit: 'krw', digits: 0 },
  { code: '066570', ko: 'LG전자', en: 'LG Electronics', group: 'kr', unit: 'krw', digits: 0 },
  { code: 'KR200', ko: '코스피200', en: 'KOSPI 200', group: 'kr', unit: 'pt', digits: 2 },
  { code: 'EWY', ko: '한국 ETF(EWY)', en: 'Korea ETF (EWY)', group: 'kr', unit: 'krw', digits: 0 },
  { code: 'CSOPSAMSUNG2L', ko: '삼성전자 2X', en: 'CSOP Samsung 2x', group: 'kr', unit: 'krw', digits: 0 },
  { code: 'CSOPSKHYNIX2L', ko: 'SK하이닉스 2X', en: 'CSOP SK hynix 2x', group: 'kr', unit: 'krw', digits: 0 },
  /* 📊 지수·ETF — 포인트·달러 그대로 */
  { code: 'NAS100', ko: '나스닥100', en: 'Nasdaq 100', group: 'idx', unit: 'pt', digits: 1 },
  { code: 'SPX500', ko: 'S&P500', en: 'S&P 500', group: 'idx', unit: 'pt', digits: 1 },
  { code: 'QQQ', ko: '나스닥 ETF(QQQ)', en: 'Nasdaq 100 ETF (QQQ)', group: 'idx', unit: 'usd', digits: 2 },
  { code: 'SPY', ko: 'S&P500 ETF(SPY)', en: 'S&P 500 ETF (SPY)', group: 'idx', unit: 'usd', digits: 2 },
  { code: 'TQQQ', ko: '나스닥 3배 롱(TQQQ)', en: 'Nasdaq 3x Long (TQQQ)', group: 'idx', unit: 'usd', digits: 2 },
  { code: 'SQQQ', ko: '나스닥 3배 인버스(SQQQ)', en: 'Nasdaq 3x Inverse (SQQQ)', group: 'idx', unit: 'usd', digits: 2 },
  { code: 'TLT', ko: '미국 20년 국채(TLT)', en: 'US 20Y Treasury (TLT)', group: 'idx', unit: 'usd', digits: 2 },
  /* 🛢️ 원자재 — 달러 그대로 */
  { code: 'XAU', ko: '금', en: 'Gold', group: 'cmd', unit: 'usd', digits: 2 },
  { code: 'XAG', ko: '은', en: 'Silver', group: 'cmd', unit: 'usd', digits: 2 },
  { code: 'CL', ko: 'WTI 원유', en: 'WTI Crude', group: 'cmd', unit: 'usd', digits: 2 },
  { code: 'NG', ko: '천연가스', en: 'Natural Gas', group: 'cmd', unit: 'usd', digits: 2 },
  /* US 미국 인기주 — 달러 그대로 */
  { code: 'NVDA', ko: '엔비디아', en: 'NVIDIA', group: 'us', unit: 'usd', digits: 2 },
  { code: 'TSLA', ko: '테슬라', en: 'Tesla', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AAPL', ko: '애플', en: 'Apple', group: 'us', unit: 'usd', digits: 2 },
  { code: 'MSFT', ko: '마이크로소프트', en: 'Microsoft', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AMZN', ko: '아마존', en: 'Amazon', group: 'us', unit: 'usd', digits: 2 },
  { code: 'GOOGL', ko: '구글(알파벳)', en: 'Alphabet (Google)', group: 'us', unit: 'usd', digits: 2 },
  { code: 'META', ko: '메타', en: 'Meta', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AMD', ko: 'AMD', en: 'AMD', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AVGO', ko: '브로드컴', en: 'Broadcom', group: 'us', unit: 'usd', digits: 2 },
  { code: 'MU', ko: '마이크론', en: 'Micron', group: 'us', unit: 'usd', digits: 2 },
  { code: 'TSM', ko: 'TSMC', en: 'TSMC', group: 'us', unit: 'usd', digits: 2 },
  { code: 'PLTR', ko: '팔란티어', en: 'Palantir', group: 'us', unit: 'usd', digits: 2 },
  { code: 'COIN', ko: '코인베이스', en: 'Coinbase', group: 'us', unit: 'usd', digits: 2 },
  { code: 'MSTR', ko: '스트래티지(MSTR)', en: 'Strategy (MSTR)', group: 'us', unit: 'usd', digits: 2 },
  { code: 'IONQ', ko: '아이온큐', en: 'IonQ', group: 'us', unit: 'usd', digits: 2 },
  { code: 'ORCL', ko: '오라클', en: 'Oracle', group: 'us', unit: 'usd', digits: 2 },
  { code: 'CPNG', ko: '쿠팡', en: 'Coupang', group: 'us', unit: 'usd', digits: 2 },
  /* 💱 환율 — 소수점 4자리 */
  { code: 'EURUSD', ko: '유로/달러', en: 'EUR/USD', group: 'fx', unit: 'fx', digits: 4 },
  { code: 'GBPUSD', ko: '파운드/달러', en: 'GBP/USD', group: 'fx', unit: 'fx', digits: 4 },
];
const OV_GROUP_ORDER = ['kr', 'idx', 'cmd', 'us', 'fx'];
const OV_CAT_CHIPS = [
  { key: 'all', icon: '', say: 'catAll' },
  { key: 'kr', icon: '🏠', say: 'catKr' },
  { key: 'idx', icon: '📊', say: 'catIdx' },
  { key: 'cmd', icon: '🛢️', say: 'catCmd' },
  { key: 'us', icon: '🗽', say: 'catUs' },
  { key: 'fx', icon: '💱', say: 'catFx' },
];
const OV_CAT_KEYS = OV_CAT_CHIPS.map((c) => c.key);
/* '전체' 기본 보기 — 카테고리별 대표 12종(모바일에서 길어지지 않게). 더보기로 전체 40종 펼침 */
const OV_PICK = ['005930', '000660', 'KR200', 'NAS100', 'SPX500', 'QQQ', 'XAU', 'CL', 'EURUSD', 'NVDA', 'TSLA', 'AAPL'];
const OV_SAY = {
  ko: {
    title: '주말·야간 해외 추정가', badge: '추정치 · KRX 공식 시세 아님',
    note: '해외 거래소 24시간 무기한 선물(OKX·Gate) 가격 기준 추정가입니다. 국내 종목은 국내 종가 대비, 해외 종목(지수·원자재·미국 주식·환율)은 OKX UTC 0시(한국시간 09:00) 또는 Gate 24시간 변동 기준입니다. 정규장 공식 시세가 아닙니다.',
    basisWeekend: '금요일 종가 대비', basisPrev: '전일 종가 대비',
    asof: '{t} 기준', fx: 'USD/KRW {v}', cnt: '{n}종',
    catAll: '전체', catKr: '국내', catIdx: '지수·ETF', catCmd: '원자재', catUs: '미장', catFx: '환율',
    catsAria: '카테고리 선택', more: '더보기 · 총 {n}종', less: '접기', capMore: '외 {n}종 더', capOf: '{v} / 전체 {n}종',
    basisUtc0: 'UTC 0시 기준', basis24h: '24시간 전 대비', basisIntl: 'UTC 0시 · 24시간 기준', basisMixed: '국내 종가 · 해외 UTC 0시/24h',
    /* v4.9.9k · 종목별 변동 기준 — 짧은 배지(종가·09시·24h) · 상세 문구 · 카드 부제 범례 */
    tagClose: '종가', tagUtc0: '09시', tag24h: '24h',
    weekendEst: '주말 해외 추정', nightEst: '야간 해외 추정',
    titleOpen: '정규장 해외 추정 참고가', openEst: '정규장 기준 추정',
    diffFut: '코스피200 선물 홈 {a}(KRX {sess}) ≠ 여기 {b}(OKX 추정) — 기준 시장이 달라요',
    longClose: '직전 국내 종가 대비', longUtc0: '오늘 09시(UTC 0시) 대비', long24h: '24시간 전 대비',
    lgClose: '직전 종가', lgUtc0: '오늘 09시', lg24h: '24시간 전',
    legendTxt: '종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전', legendAria: '등락률 기준 안내',
    prevUtc0: 'UTC 0시 기준가', prev24h: '24시간 전 가격',
    weekend: '주말', night: '야간', open: '정규장', after: '시간외',
    cap: '캡처', expand: '펼치기', collapse: '접기',
    emptyT: '해외 추정가를 불러오지 못했어요',
    emptyB: '24시간 해외 선물 시세와 환율이 연결되면 주말·야간에도 여기에 표시돼요.',
    retry: '다시 시도',
    capNone: '추정가를 아직 불러오지 못했어요 · 잠시 뒤 다시 눌러주세요',
    capFail: '이미지를 만들지 못했어요 · 다시 시도해 주세요',
    cardHeadL: '종목 · 거래소', cardHeadR: '추정가 · 등락률',
    cardNote1: '해외 거래소 24시간 무기한 선물(OKX·Gate) 기준 추정가 · 국내는 원/달러 환율 환산.',
    cardNote2: '해외 종목은 UTC 0시(한국 09:00) 또는 24시간 변동 기준. 정규장 공식 시세가 아닙니다.',
    cardFoot: '{t} KST · 추정가', srcLbl: '출처 {s}',
    shareTitle: '🌙 주말·야간 해외 추정가 (KRX 공식 시세 아님)',
    shareBasis: '기준 {b} · 해외 선물 추정가',
    sheetEst: '추정가', statKrw: '원화 추정가', statPt: '코스피200 포인트', usdEst: '달러 환산', unitPt: '포인트',
    statPts: '포인트', statUsd: '달러 가격', statFx: '환율', unitUsd: 'USD', unitFx: '환율',
    closeFri: '금요일 종가', vs: '대비', venue: '거래소', ch24: '24시간 변동', lastBar: '최근 봉',
    barsLbl: '봉 주기', barsFmt: '{tf} · {n}봉',
    stale: '직전 값 표시 중', retryB: '다시 시도',
    loadT: '해외 추정가 차트를 불러오는 중…',
    failT: '해외 추정가 차트를 불러오지 못했어요', failB: '잠시 뒤 다시 시도해 주세요.', failNo: '해외 추정가 차트를 제공하지 않아요',
    note2: '차트는 해외 거래소 무기한 선물 봉 그대로예요. 국내 종목은 원/달러 환율로 환산한 원화(코스피200은 포인트), 해외 지수는 포인트, 미국 주식·원자재는 달러, 환율은 환율 그대로 보여줘요.',
    shareChart: '🌙 주말·야간 해외 추정가 차트 (KRX 공식 시세 아님)',
    capFoot: '해외 추정가 · KRX 공식 시세 아님 · {t} KST', srcLabel: '해외 추정가',
  },
  en: {
    title: 'Weekend / After-hours overseas estimated price', badge: 'ESTIMATE · NOT AN OFFICIAL KRX QUOTE',
    note: 'Estimated from 24h perpetual futures (OKX·Gate). Korean items are vs the domestic close; global items (indices, commodities, US stocks, FX) are vs 00:00 UTC (09:00 KST) or the Gate 24h change. This is not the official regular-session price.',
    basisWeekend: 'vs Friday close', basisPrev: 'vs previous close',
    asof: 'as of {t}', fx: 'USD/KRW {v}', cnt: '{n} items',
    catAll: 'All', catKr: 'Korea', catIdx: 'Index·ETF', catCmd: 'Commodities', catUs: 'US stocks', catFx: 'FX',
    catsAria: 'Choose category', more: 'Show all · {n}', less: 'Show less', capMore: '+{n} more', capOf: '{v} of {n}',
    basisUtc0: 'vs 00:00 UTC', basis24h: 'vs 24h ago', basisIntl: '00:00 UTC · 24h', basisMixed: 'KR close · global 00:00 UTC/24h',
    tagClose: 'Close', tagUtc0: '09:00', tag24h: '24h',
    weekendEst: 'Weekend overseas estimate', nightEst: 'Overnight overseas estimate',
    titleOpen: 'Regular-session overseas estimate', openEst: 'Regular-session estimate',
    diffFut: 'KOSPI 200 futures: home {a} (KRX {sess}) ≠ here {b} (OKX est.) — different markets',
    longClose: 'vs previous Korean close', longUtc0: 'vs today 09:00 KST (00:00 UTC)', long24h: 'vs 24 hours ago',
    lgClose: 'prev close', lgUtc0: 'today 09:00 KST', lg24h: '24h ago',
    legendTxt: 'Close=prev close · 09:00=today 09:00 KST · 24h=24h ago', legendAria: 'Change basis legend',
    prevUtc0: '00:00 UTC price', prev24h: 'Price 24h ago',
    weekend: 'Weekend', night: 'Night', open: 'Regular', after: 'After-hrs',
    cap: 'Capture', expand: 'Open', collapse: 'Close',
    emptyT: 'Could not load the overseas estimated prices',
    emptyB: 'Once 24h futures and the FX rate are connected, they will show here on weekends and at night.',
    retry: 'Retry',
    capNone: 'No estimated prices yet · try again in a moment',
    capFail: 'Could not create the image · please try again',
    cardHeadL: 'Symbol · Venue', cardHeadR: 'Est. · Change',
    cardNote1: '24h perpetual futures (OKX·Gate) · KR items converted at USD/KRW.',
    cardNote2: 'Global items: 00:00 UTC (09:00 KST) or 24h change. Not an official regular-session quote.',
    cardFoot: '{t} KST · estimated price', srcLbl: 'source {s}',
    shareTitle: '🌙 Weekend / after-hours overseas estimated price (estimate · not an official KRX quote)',
    shareBasis: 'basis {b} · futures estimate',
    sheetEst: 'est.', statKrw: 'KRW estimate', statPt: 'KOSPI 200 points', usdEst: 'USD eq.', unitPt: 'points',
    statPts: 'points', statUsd: 'USD price', statFx: 'FX rate', unitUsd: 'USD', unitFx: 'FX',
    closeFri: 'Friday close', vs: 'vs', venue: 'Venue', ch24: '24h change', lastBar: 'Last bar',
    barsLbl: 'Timeframe', barsFmt: '{tf} · {n} bars',
    stale: 'showing last value', retryB: 'Retry',
    loadT: 'Loading the overseas estimated chart…',
    failT: 'Could not load the overseas estimated chart', failB: 'Please try again in a moment.', failNo: 'No overseas estimated chart for this symbol',
    note2: 'The chart plots 24h perpetual futures candles as they are: Korean items converted to KRW (KOSPI 200 in points), global indices in points, US stocks and commodities in USD, FX as the rate.',
    shareChart: '🌙 Weekend / after-hours overseas estimate chart (not an official KRX quote)',
    capFoot: 'overseas estimate · not an official KRX quote · {t} KST', srcLabel: 'Overseas estimate',
  },
  zh: {
    title: '周末·夜间海外推算价', badge: '推算值 · 非 KRX 官方行情',
    note: '以海外交易所24小时永续合约(OKX·Gate)价格为基准的推算价。韩国标的较国内收盘，海外标的（指数、大宗商品、美股、汇率）较OKX UTC 0点（韩国时间09:00）或Gate 24小时变动。并非正规市场官方报价。',
    basisWeekend: '较周五收盘', basisPrev: '较前收盘',
    asof: '{t} 基准', fx: 'USD/KRW {v}', cnt: '{n}项',
    catAll: '全部', catKr: '韩国', catIdx: '指数·ETF', catCmd: '大宗商品', catUs: '美股', catFx: '汇率',
    catsAria: '选择分类', more: '展开全部 · {n}项', less: '收起', capMore: '另有{n}项', capOf: '{v} / 共{n}项',
    basisUtc0: '较UTC 0点', basis24h: '较24小时前', basisIntl: 'UTC 0点 · 24小时', basisMixed: '韩国收盘 · 海外UTC 0点/24h',
    tagClose: '收盘', tagUtc0: '09点', tag24h: '24h',
    weekendEst: '周末海外推算', nightEst: '夜间海外估值',
    titleOpen: '正规市海外推算参考价', openEst: '正规市基准推算',
    diffFut: 'KOSPI 200期货 首页 {a}(KRX {sess}) ≠ 这里 {b}(OKX推算) — 基准市场不同',
    longClose: '较前一国内收盘', longUtc0: '较今日09:00(UTC 0点)', long24h: '较24小时前',
    lgClose: '前收盘', lgUtc0: '今日09:00', lg24h: '24小时前',
    legendTxt: '收盘=前收盘 · 09点=今日09:00 · 24h=24小时前', legendAria: '涨跌幅基准说明',
    prevUtc0: 'UTC 0点价格', prev24h: '24小时前价格',
    weekend: '周末', night: '夜间', open: '正规市', after: '盘后',
    cap: '截图', expand: '展开', collapse: '收起',
    emptyT: '未能加载海外推算价',
    emptyB: '接通24小时海外期货行情与汇率后，周末和夜间也会显示在这里。',
    retry: '重试',
    capNone: '还没有推算价 · 请稍后再按',
    capFail: '图片生成失败 · 请重试',
    cardHeadL: '标的 · 交易所', cardHeadR: '推算价 · 涨跌幅',
    cardNote1: '海外交易所24小时永续合约(OKX·Gate)基准推算价 · 韩国标的按韩元/美元汇率换算。',
    cardNote2: '海外标的：UTC 0点（韩国09:00）或24小时变动基准。并非正规市场官方报价。',
    cardFoot: '{t} KST · 推算价格', srcLbl: '来源 {s}',
    shareTitle: '🌙 周末·夜间海外推算价 (推算值 · 非 KRX 官方行情)',
    shareBasis: '基准 {b} · 期货推算',
    sheetEst: '推算价', statKrw: '韩元推算价', statPt: 'KOSPI 200 点位', usdEst: '美元折算', unitPt: '点',
    statPts: '点位', statUsd: '美元价格', statFx: '汇率', unitUsd: 'USD', unitFx: '汇率',
    closeFri: '周五收盘', vs: '较', venue: '交易所', ch24: '24小时变动', lastBar: '最新K线',
    barsLbl: 'K线周期', barsFmt: '{tf} · {n}根',
    stale: '显示上次值', retryB: '重试',
    loadT: '正在加载海外推算价图表…',
    failT: '未能加载海外推算价图表', failB: '请稍后重试。', failNo: '该标的没有海外推算价图表',
    note2: '图表按海外交易所永续合约K线原样绘制：韩国标的按韩元/美元汇率换算为韩元（KOSPI 200为点位），海外指数为点位，美股、大宗商品为美元，汇率为汇率本身。',
    shareChart: '🌙 周末·夜间海外推算价图表 (非 KRX 官方行情)',
    capFoot: '海外推算价 · 非 KRX 官方行情 · {t} KST', srcLabel: '海外推算价',
  },
  ja: {
    title: '週末・夜間の海外推定価格', badge: '推定値 · KRX 公式価格ではありません',
    note: '海外取引所の24時間無期限先物(OKX·Gate)価格を基準にした推定価格です。韓国銘柄は国内終値比、海外銘柄（指数・商品・米国株・為替）はOKX UTC 0時（韓国時間09:00）またはGate 24時間変動基準です。通常取引の公式価格ではありません。',
    basisWeekend: '金曜終値比', basisPrev: '前日終値比',
    asof: '{t} 基準', fx: 'USD/KRW {v}', cnt: '{n}銘柄',
    catAll: 'すべて', catKr: '韓国', catIdx: '指数・ETF', catCmd: '商品', catUs: '米国株', catFx: '為替',
    catsAria: 'カテゴリ選択', more: 'すべて表示 · {n}銘柄', less: '閉じる', capMore: '他{n}銘柄', capOf: '{v} / 全{n}銘柄',
    basisUtc0: 'UTC 0時基準', basis24h: '24時間前比', basisIntl: 'UTC 0時・24時間', basisMixed: '韓国終値・海外UTC 0時/24h',
    tagClose: '終値', tagUtc0: '09時', tag24h: '24h',
    weekendEst: '週末海外推定', nightEst: '夜間海外推定',
    titleOpen: '通常取引の海外推定参考価格', openEst: '通常取引基準の推定',
    diffFut: 'KOSPI 200先物 ホーム {a}(KRX {sess}) ≠ ここ {b}(OKX推定) — 基準市場が違います',
    longClose: '前回の国内終値比', longUtc0: '本日09時(UTC 0時)比', long24h: '24時間前比',
    lgClose: '前回終値', lgUtc0: '本日09時', lg24h: '24時間前',
    legendTxt: '終値=前回終値 · 09時=本日09:00 · 24h=24時間前', legendAria: '騰落率の基準案内',
    prevUtc0: 'UTC 0時価格', prev24h: '24時間前価格',
    weekend: '週末', night: '夜間', open: '通常取引', after: '時間外',
    cap: 'キャプチャ', expand: '開く', collapse: '閉じる',
    emptyT: '海外推定価格を読み込めませんでした',
    emptyB: '24時間の海外先物価格と為替がつながると、週末・夜間もここに表示されます。',
    retry: '再試行',
    capNone: '推定価格がまだありません · 少し後にもう一度押してください',
    capFail: '画像を作成できませんでした · もう一度お試しください',
    cardHeadL: '銘柄 · 取引所', cardHeadR: '推定価格 · 騰落率',
    cardNote1: '海外取引所の24時間無期限先物(OKX·Gate)基準の推定価格・韓国銘柄はウォン/ドル為替で換算。',
    cardNote2: '海外銘柄はUTC 0時（韓国09:00）または24時間変動基準。通常取引の公式価格ではありません。',
    cardFoot: '{t} KST · 推定価格', srcLbl: '出典 {s}',
    shareTitle: '🌙 週末・夜間の海外推定価格 (推定値 · KRX 公式価格ではありません)',
    shareBasis: '基準 {b} · 先物推定',
    sheetEst: '推定価格', statKrw: 'ウォン推定価格', statPt: 'KOSPI 200 ポイント', usdEst: 'ドル換算', unitPt: 'ポイント',
    statPts: 'ポイント', statUsd: 'ドル価格', statFx: '為替レート', unitUsd: 'USD', unitFx: '為替',
    closeFri: '金曜終値', vs: '比', venue: '取引所', ch24: '24時間変動', lastBar: '最新足',
    barsLbl: '足種', barsFmt: '{tf} · {n}本',
    stale: '前回の値を表示中', retryB: '再試行',
    loadT: '海外推定価格チャートを読み込み中…',
    failT: '海外推定価格チャートを読み込めませんでした', failB: '少し後にもう一度お試しください。', failNo: 'この銘柄の海外推定価格チャートはありません',
    note2: 'チャートは海外取引所の無期限先物の足をそのまま描いています。韓国銘柄はウォン/ドル為替で換算したウォン（KOSPI 200はポイント）、海外指数はポイント、米国株・商品はドル、為替はレートそのままです。',
    shareChart: '🌙 週末・夜間の海外推定価格チャート (KRX 公式価格ではありません)',
    capFoot: '海外推定価格 · KRX 公式価格ではありません · {t} KST', srcLabel: '海外推定価格',
  },
};
function ovS(key, vars) {
  const lang = (window.ML && typeof ML.lang === 'function' && ML.lang()) || 'ko';
  const D = OV_SAY[lang] || OV_SAY.ko;
  let s = D[key] != null ? D[key] : (OV_SAY.ko[key] != null ? OV_SAY.ko[key] : key);
  if (vars) for (const k of Object.keys(vars)) s = s.split('{' + k + '}').join(String(vars[k]));
  return s;
}
function ovTitle(ph) {
  const p = ph || ovPhase();
  return ovS(p.key === 'open' ? 'titleOpen' : 'title');
}
function ovName(x) {
  const lang = (window.ML && typeof ML.lang === 'function' && ML.lang()) || 'ko';
  if (lang === 'ko') return x.ko || x.en;
  return x.en || x.ko;
}
const OV_KEY = { open: 'ml.ov.open.1', cache: 'ml.ov.cache.2', cat: 'ml.ov.cat.1', uscat: 'ml.ov.uscat.2' };
const OV = { at: 0, ts: 0, usdkrw: NaN, items: [], err: '', busy: false, seq: 0,
  userOpen: LS.get(OV_KEY.open, null) === true ? true : (LS.get(OV_KEY.open, null) === false ? false : null),
  cat: (() => { const c = LS.get(OV_KEY.cat, 'all'); return OV_CAT_KEYS.includes(c) ? c : 'all'; })(),
  /* v4.9.9g · 🏦 주식 > US 미장 탭 카드도 국장과 동일하게 '전체'(40종 중 대표 12종) 기본 — 키를 uscat.2 로 올려 기존 'us' 저장값도 새 기본값으로 정리 */
  usCat: (() => { const c = LS.get(OV_KEY.uscat, 'all'); return OV_CAT_KEYS.includes(c) ? c : 'all'; })(),
  scope: '',   /* 카드를 그리는 동안만 — 'us' 면 미장 탭 카드(usCat)를 쓴다 */
  more: false };
function ovCur() { return OV.scope === 'us' ? OV.usCat : OV.cat; }
function ovSetCat(k) {
  if (!OV_CAT_KEYS.includes(k)) return;
  if (OV.scope === 'us') {
    if (OV.usCat === k) return;
    OV.usCat = k; OV.more = false;
    LS.set(OV_KEY.uscat, k);
    ovPaintAll();
    return;
  }
  if (OV.cat === k) return;
  OV.cat = k; OV.more = false;
  LS.set(OV_KEY.cat, k);
  ovPaintAll();
}
function ovSetMore(v) { OV.more = !!v; ovPaintAll(); }

/* 지금이 주말·야간·정규장 중 어디인지 — 카드 강조 강도와 등락 기준 문구가 여기서 갈린다 */
function ovPhase() {
  const d = new Date(Date.now() + 9 * 3600 * 1000);
  const dow = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
  if (dow === 0 || dow === 6) return { key: 'weekend', hot: true, weekend: true };
  if (mins < 9 * 60) return { key: 'night', hot: true, weekend: false };
  if (mins <= 15 * 60 + 30) return { key: 'open', hot: false, weekend: false };
  if (mins <= 20 * 60) return { key: 'after', hot: false, weekend: false };
  return { key: 'night', hot: true, weekend: false };
}
function ovBasis(ph) { return ovS(ph.weekend ? 'basisWeekend' : 'basisPrev'); }
function ovIsOpen() {
  if (OV.userOpen === true || OV.userOpen === false) return OV.userOpen;
  const ph = ovPhase();
  return ph.hot || ph.key === 'after';
}
function ovSetOpen(v) {
  OV.userOpen = !!v;
  LS.set(OV_KEY.open, OV.userOpen);
  ovPaintAll();
}
function ovNum0() {
  for (let i = 0; i < arguments.length; i++) { const n = num(arguments[i]); if (isNum(n)) return n; }
  return NaN;
}
function ovNum() {
  for (let i = 0; i < arguments.length; i++) { const n = num(arguments[i]); if (isNum(n) && n > 0) return n; }
  return NaN;
}
function ovUsdTxt(v) {
  if (!isNum(v) || v <= 0) return '–';
  return '$' + fmt(v, v >= 100 ? 1 : v >= 10 ? 2 : 3);
}
function ovPctTxt(v) { return isNum(v) ? (v > 0 ? '+' : '') + v.toFixed(2) + '%' : '–'; }
function ovKrwTxt(v) { return isNum(v) && v > 0 ? fmt(Math.round(v), 0) + '원' : '–'; }
/* v4.9.9 · 단위별 가격 포맷 — krw '177,700원' · pt '27,885.8 pt' · usd '$3,666.15' · fx '1.0690' */
function ovDigitsOf(x) {
  const u = String((x && x.unit) || 'krw').toLowerCase();
  if (isNum(x && x.digits)) return x.digits;
  return u === 'fx' ? 4 : u === 'krw' ? 0 : 2;
}
function ovPriceTxt(v, unit, digits) {
  if (!isNum(v) || v <= 0) return '–';
  unit = String(unit || 'krw').toLowerCase();
  const d = isNum(digits) ? digits : (unit === 'fx' ? 4 : unit === 'krw' ? 0 : 2);
  if (unit === 'krw') return fmt(v, 0) + '원';
  if (unit === 'usd') return '$' + fmt(v, d);
  if (unit === 'fx') return fmt(v, d);
  return fmt(v, d) + ' pt';
}
/* 카드 한 칸의 큰 금액 — 국내는 원화 환산, 코스피200·지수는 포인트, 해외는 달러·환율 그대로 */
function ovMainTxt(x) { return ovPriceTxt(x.price, x.unit, ovDigitsOf(x)); }
function ovSubTxt(x) { return String(x.unit || 'krw').toLowerCase() === 'krw' ? ovUsdTxt(x.usd) : ''; }
/* v4.9.9k · 종목별 변동 기준 — close(직전 국내 종가) · utc0(OKX UTC 0시=한국 09시) · 24h(24시간 전) */
function ovBasisKey(row) {
  const b = String((row && row.basis) || 'close');
  return b === 'utc0' ? 'utc0' : b === '24h' ? '24h' : 'close';
}
function ovBasisCls(row) { const k = ovBasisKey(row); return k === '24h' ? 'h24' : k; }
function ovBasisTag(row) {
  const k = ovBasisKey(row);
  return ovS(k === 'utc0' ? 'tagUtc0' : k === '24h' ? 'tag24h' : 'tagClose');
}
function ovBasisLong(row) {
  const k = ovBasisKey(row);
  return ovS(k === 'utc0' ? 'longUtc0' : k === '24h' ? 'long24h' : 'longClose');
}
/* 등락 기준 라벨 — '직전 국내 종가 대비' · '오늘 09시(UTC 0시) 대비' · '24시간 전 대비' */
function ovRowBasisLabel(row, ph) {
  return ovBasisLong(row);
}
function ovSubBasis(ph) {
  const c = ovCur();
  if (c === 'kr') return ovBasis(ph);
  if (c === 'all') return ovS('basisMixed');
  return ovS('basisIntl');
}
function ovCategoryLabel(cat) {
  const c = OV_CAT_CHIPS.find((x) => x.key === cat) || OV_CAT_CHIPS[0];
  return (c.icon ? c.icon + ' ' : '') + ovS(c.say);
}
function ovHM(ms) {
  const d = new Date(isNum(ms) && ms > 0 ? ms : Date.now());
  return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
}
function ovStamp(ms) {
  const d = new Date(isNum(ms) && ms > 0 ? ms : Date.now());
  const p2 = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}`;
}

/* ══════════════════════════════════════════════════════════════
   v4.9.9a · 🔌 OKX 브라우저 직결 (1순위)
   ─ 워커의 클라우드플레어 공유 IP 는 OKX 에 429 로 자주 막혀 Gate 로 떨어진다.
     사용자 브라우저(한국 IP)에서 OKX 공개 API 를 직접 불러 OKX 시세·캔들을 우선 쓰고,
     실패·타임아웃(3.5초)이면 워커 응답(Gate 폴백)을 조용히 유지한다(에러 토스트 금지).
   ══════════════════════════════════════════════════════════════ */
const OV_SYM = {
  '005930': 'SAMSUNG', '000660': 'SKHYNIX', '005380': 'HYUNDAI', '009150': 'SAMSUNGEM',
  '035420': 'NAVER', '066570': 'LGELECTRONICS',
};
/* OKX 에 상장이 없어 Gate 로만 받는 6종 — 직결 시도도 하지 않는다 */
const OV_GATE_ONLY = ['009150', 'NAS100', 'SPX500', 'CPNG', 'EURUSD', 'GBPUSD'];
function ovSymOf(code) { return OV_SYM[code] || code; }
function ovOkxBarOf(apiTf) {
  const t = String(apiTf || '').toUpperCase();
  if (t === '1H' || t === '4H' || t === '1D') return t;
  return String(apiTf || '15m').toLowerCase();
}
async function ovDirectJSON(url, ms) {
  const ctl = new AbortController();
  const tmr = setTimeout(() => { try { ctl.abort(); } catch (_) {} }, ms || 3500);
  try {
    const r = await fetch(url, { signal: ctl.signal, headers: { accept: 'application/json' }, cache: 'no-store' });
    if (!r.ok) throw new Error('http ' + r.status);
    const j = await r.json();
    if (j && j.code != null && String(j.code) !== '0') throw new Error('okx ' + j.code);
    return j;
  } finally { clearTimeout(tmr); }
}
async function ovOkxTickers() {
  const j = await ovDirectJSON('https://www.okx.com/api/v5/market/tickers?instType=SWAP', 3500);
  const arr = (j && Array.isArray(j.data)) ? j.data : [];
  const m = new Map();
  for (const x of arr) {
    const mm = /^([A-Z0-9]+)-USDT-SWAP$/.exec(String((x && x.instId) || ''));
    if (!mm) continue;
    const last = num(x.last), sod = num(x.sodUtc0), open = num(x.open24h);
    if (!(last > 0)) continue;
    m.set(mm[1], { last, sod: sod > 0 ? sod : NaN, open: open > 0 ? open : NaN });
  }
  if (!m.size) throw new Error('OKX tickers empty');
  return m;
}
/* OKX 응답으로 OV.items 를 덮어쓴다 — 국내는 원화 환산(×usdkrw) 후 국내 종가 기준 등락 유지,
   해외는 OKX sodUtc0(UTC 0시 = 한국 09:00) 기준 등락, 없으면 24시간(open24h) 변동 */
function applyOvOkx(m) {
  if (!m || !m.size) return 0;
  const fx = OV.usdkrw;
  const rnd = (v, d) => { const p = Math.pow(10, d == null ? 2 : d); return Math.round(v * p) / p; };
  let n = 0;
  OV.items.forEach((row) => {
    const code = String(row.code || '').toUpperCase();
    if (OV_GATE_ONLY.includes(code)) return;
    const e = m.get(ovSymOf(code));
    if (!e || !(e.last > 0)) return;
    const unit = String(row.unit || 'krw').toLowerCase();
    const digits = ovDigitsOf(row);
    const isKr = row.group === 'kr';
    const isPt = unit === 'pt';
    let price;
    if (unit === 'krw') {
      if (!(isNum(fx) && fx > 0)) return;               /* 환율이 없으면 워커 값을 그대로 둔다 */
      price = Math.round(e.last * fx);
    } else {
      price = rnd(e.last, digits);
    }
    const prevRaw = num(row.prevClose);
    const prevUnit = String(row.prevCloseUnit || '').toUpperCase();
    const prevUnitOfRow = isPt ? 'PT' : unit === 'usd' ? 'USD' : unit === 'fx' ? 'FX' : 'KRW';
    row.price = price; row.usd = e.last;
    if (unit === 'krw') row.krw = price;
    if (isPt) row.pt = price;
    /* v4.9.9k · 기준(basis)을 정확히 — 워커가 국내 종가를 기준으로 잰 종목(basis 'close')만 '종가' 기준을 유지한다.
       국내 종가가 없는 2X ETF 등은 워커가 utc0/24h 로 잰 기준을 그대로 따라 OKX sodUtc0 / open24h 로 다시 계산. */
    if (isKr && row.basis === 'close' && prevRaw > 0) {
      /* 국내 — 국내 종가(또는 EWY 달러 전일 종가) 기준 등락 유지 */
      const base = (prevUnit === 'USD' && isNum(fx) && fx > 0) ? prevRaw * fx : prevRaw;
      if (base > 0) row.pct = rnd((price / base - 1) * 100, 2);
      row.basis = 'close';
    } else if (e.sod > 0) {
      row.basis = 'utc0';
      row.prevClose = rnd(e.sod, unit === 'krw' ? 2 : 4);
      row.prevCloseUnit = (isKr && !isPt) ? 'USD' : prevUnitOfRow;
      row.pct = rnd((e.last / e.sod - 1) * 100, 2);
    } else if (e.open > 0) {
      row.basis = '24h';
      row.pct = rnd((e.last / e.open - 1) * 100, 2);
      row.prevClose = rnd(e.last / (1 + row.pct / 100), unit === 'krw' ? 2 : 4);
      row.prevCloseUnit = (isKr && !isPt) ? 'USD' : prevUnitOfRow;
    }
    if (e.open > 0) row.p24 = rnd((e.last / e.open - 1) * 100, 2);
    row.ex = 'OKX';
    n++;
  });
  return n;
}
/* 지금 목록에 실제로 반영된 출처 — 'OKX', 'Gate', 섞이면 'OKX · Gate' */
function ovSrcSummary() {
  const s = new Set();
  (OV.items || []).forEach((x) => { if (x && x.ex) s.add(String(x.ex)); });
  const order = ['OKX', 'Gate', 'KuCoin'];
  const arr = order.filter((k) => s.has(k)).concat([...s].filter((k) => !order.includes(k)));
  return arr.join(' · ');
}
function ovSaveCache() {
  try { LS.set(OV_KEY.cache, { t: OV.at, ts: OV.ts, usdkrw: OV.usdkrw, items: OV.items }); } catch (_) {}
}

/* ══════════════════════════════════════════════════════════════
   v4.10.4 · 💰 OKX USDT 테더 시세 — OKX 현물(SPOT) 기준
   · 코인 목록·홈 카드의 작은 보조 줄: `$47,191.2 · +3.4% OKX` (업비트 원화 가격은 그대로 크게)
   · 코인 상세 [KRW | USDT] 전환 탭: USDT 선택 시 OKX 현물 캔들·현재가·등락률
   · OKX 공개 API 는 marketlive.kr(한국 IP) 브라우저에서 CORS 직결 HTTP 200 확인 완료
   ══════════════════════════════════════════════════════════════ */
const OKX = { spot: {}, at: 0, busy: null };
const OKX_SPOT_URL = 'https://www.okx.com/api/v5/market/tickers?instType=SPOT';
const OKX_TICKER_URL = 'https://www.okx.com/api/v5/market/ticker?instId=';
const OKX_CANDLE_URL = 'https://www.okx.com/api/v5/market/candles?instId=';
/* OKX bar 표기: 소문자 m=분, 대문자 M=월 (1M=월봉, 1m=1분봉) */
const OKX_BAR = { '1m': '1m', '3m': '3m', '5m': '5m', '15m': '15m', '30m': '30m', '60m': '1H', '120m': '2H', '240m': '4H', 'D': '1D', 'W': '1W', 'MO': '1M', 'Y': '1M' };
function okxSymOf(it) { return String(coinSym(it) || '').toUpperCase(); }
function okxNorm(x) {
  if (!x) return null;
  const id = String(x.instId || '');
  if (!/-USDT$/.test(id)) return null;
  const last = num(x.last); if (!(last > 0)) return null;
  const sod = num(x.sodUtc0), open = num(x.open24h);
  const base = sod > 0 ? sod : open;          /* 09:00 KST(UTC 0시) 기준가 — 업비트 '전일 종가' 와 같은 시각 */
  return {
    sym: id.slice(0, -5), last, open24h: open, sodUtc0: sod,
    high24h: num(x.high24h), low24h: num(x.low24h), vol24h: num(x.vol24h), volCcy24h: num(x.volCcy24h),
    ts: num(x.ts) || Date.now(),
    prev: base > 0 ? base : NaN, c: base > 0 ? last - base : NaN, pc: base > 0 ? (last / base - 1) * 100 : NaN,
  };
}
function okxQuoteOf(it) {
  const e = it ? OKX.spot[okxSymOf(it)] : null;
  if (!e) return null;
  return { p: e.last, prev: e.prev, c: e.c, pc: e.pc, open: e.open24h, high: e.high24h, low: e.low24h,
    vol: e.vol24h, volCcy: e.volCcy24h, ts: e.ts, src: 'OKX 현물', mst: '24H' };
}
/* 지금 상세 시트가 이 코인의 USDT 모드인가 */
function coinUsdtOn(it) { return !!(it && it.cat === 'coin' && CH.item && CH.item.id === it.id && CH.coinCur === 'USDT'); }
function usdtDp(v) {
  if (!isNum(v)) return 2;
  const a = Math.abs(v);
  return a >= 1000 ? 1 : a >= 100 ? 2 : a >= 1 ? 3 : a >= 0.01 ? 4 : a >= 0.0001 ? 6 : 8;
}
function usdtTxt(v) { return isNum(v) ? '$' + fmt(v, usdtDp(v)) : '–'; }
function okxRowInner(it) {
  const q = okxQuoteOf(it);
  if (!q || !isNum(q.p)) return '<span class="u-p">USDT –</span><i class="u-src">OKX</i>';
  const cls = dirOf(q.c);
  return `<span class="u-p">${usdtTxt(q.p)}</span><span class="u-dot">·</span><b class="u-c ${cls}">${isNum(q.pc) ? pctText(q.pc) : '–'}</b><i class="u-src">OKX</i>`;
}
function okxPaintRows() {
  try {
    $$('[data-usdt]').forEach((el) => {
      const it = itemById(el.getAttribute('data-usdt'));
      if (!it) return;
      const q = okxQuoteOf(it);
      el.hidden = !q;
      el.innerHTML = okxRowInner(it);
      el.setAttribute('data-ok', '');
    });
    $$('[data-hqu]').forEach((el) => {
      const it = itemById(el.getAttribute('data-hqu'));
      if (!it) return;
      const q = okxQuoteOf(it);
      el.hidden = !q;
      el.innerHTML = okxRowInner(it);
      el.setAttribute('data-ok', '');
    });
  } catch (_) {}
}
async function loadOkxSpot() {
  if (OKX.busy) return OKX.busy;
  OKX.busy = (async () => {
    try {
      const j = await ovDirectJSON(OKX_SPOT_URL, 6000);
      const arr = (j && Array.isArray(j.data)) ? j.data : [];
      const m = {};
      for (const x of arr) { const e = okxNorm(x); if (e) m[e.sym] = e; }
      if (!Object.keys(m).length) throw new Error('OKX SPOT 비어 있음');
      OKX.spot = m; OKX.at = Date.now();
      okxPaintRows();
      if (sheetOpen && CH.item && CH.item.cat === 'coin' && CH.coinCur === 'USDT') { updateSheet(); maybeLiveTick(); }
      return Object.keys(m).length;
    } finally { OKX.busy = null; }
  })();
  return OKX.busy;
}
async function ensureOkxQuote(sym) {
  const s = String(sym || '').toUpperCase();
  if (OKX.spot[s]) return OKX.spot[s];
  try {
    const j = await ovDirectJSON(OKX_TICKER_URL + encodeURIComponent(s + '-USDT'), 4500);
    const x = (j && Array.isArray(j.data)) ? j.data[0] : null;
    const e = okxNorm(x);
    if (e) {
      OKX.spot[s] = e;
      okxPaintRows();
      if (sheetOpen && CH.item && CH.item.cat === 'coin' && CH.coinCur === 'USDT' && okxSymOf(CH.item) === s) { updateSheet(); maybeLiveTick(); }
      return e;
    }
  } catch (_) {}
  return null;
}
/* OKX 현물 캔들 — 상세 USDT 차트 전용 (브라우저 직결) */
async function okxSpotCandles(it, range, sig) {
  const sym = okxSymOf(it);
  if (!sym) throw new Error('OKX 심볼 없음');
  const bar = OKX_BAR[range] || '1D';
  const j = await ovDirectJSON(OKX_CANDLE_URL + encodeURIComponent(sym + '-USDT') + '&bar=' + bar + '&limit=300', 5000);
  const arr = (j && Array.isArray(j.data)) ? j.data : [];
  const raw = arr.map((c) => ({ t: num(c[0]), o: num(c[1]), h: num(c[2]), l: num(c[3]), c: num(c[4]), v: num(c[5]) }))
    .filter((x) => isNum(x.t) && isNum(x.o) && isNum(x.c));
  if (raw.length < 2) throw new Error('OKX 캔들 없음');
  raw.sort((a, b) => a.t - b.t);
  const t = tfMeta(range);
  let candles = mkCandles(raw), unitMs = t.unit;
  if (range === 'Y') { candles = aggTo(candles, 'Y', it, 'upbit'); unitMs = 0; }
  else if (range === 'MO') unitMs = 0;
  if (candles.length < 2) throw new Error('OKX 캔들 부족');
  const oq = okxQuoteOf(it);
  return { candles, prev: (oq && isNum(oq.prev)) ? oq.prev : null, src: `OKX 현물 · ${t.label}`, unitMs, bucketMode: 'upbit' };
}
function syncCoinCurUI() {
  const box = $('#curTabs'); if (!box) return;
  const cur = CH.coinCur === 'USDT' ? 'USDT' : 'KRW';
  box.querySelectorAll('[data-cur]').forEach((b) => {
    const on = b.dataset.cur === cur;
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}
function setCoinCur(cur) {
  const c = cur === 'USDT' ? 'USDT' : 'KRW';
  if (CH.coinCur === c) return;
  CH.coinCur = c;
  if (!sheetOpen || !CH.item || CH.item.cat !== 'coin') return;
  if (c === 'USDT') ensureOkxQuote(okxSymOf(CH.item));
  syncCoinCurUI();
  updateSheet();
  loadChart(CH.item, CH.range);
}

/* ── 응답 정규화 — 워커 필드 이름이 조금 달라도(code/sym, usdPrice/usd …) 받아낸다 ── */
function ovKeyOf(v) { return String(v == null ? '' : v).toUpperCase().replace(/[^0-9A-Z]/g, ''); }
function ovFind(arr, m) {
  const want = ovKeyOf(m.code);
  const byCode = arr.find((x) => x && [x.code, x.sym, x.symbol, x.ticker, x.id].some((v) => ovKeyOf(v) === want));
  if (byCode) return byCode;
  const name = String(m.en || m.ko).replace(/\s+/g, '').toUpperCase();
  return arr.find((x) => {
    const n = String((x && (x.name || x.ko || x.en)) || '').replace(/\s+/g, '').toUpperCase();
    return n && (n.includes(name) || name.includes(n));
  }) || null;
}
function ovParse(x, m, usdkrw) {
  x = x || {};
  const unit = String(x.unit || m.unit || 'krw').toLowerCase();
  const digits = isNum(x.digits) ? x.digits : (isNum(m.digits) ? m.digits : (unit === 'fx' ? 4 : unit === 'krw' ? 0 : 2));
  const group = String(x.group || m.group || 'kr');
  const usd = ovNum(x.usdPrice, x.usd, x.priceUsd, x.px, x.last);
  const krwRaw = ovNum(x.krwPrice, x.krw, x.priceKrw, x.priceKrwEst);
  /* 워커가 주는 price(단위 그대로)가 1순위 — 없으면 기존 필드로 보완한다 */
  let price = ovNum0(x.price);
  if (!isNum(price)) {
    if (unit === 'krw') price = isNum(krwRaw) ? krwRaw : (isNum(usd) && isNum(usdkrw) && usdkrw > 0 ? Math.round(usd * usdkrw) : NaN);
    else if (unit === 'pt') price = ovNum(x.level, x.usdPrice, x.price);
    else price = ovNum(x.usdPrice, x.usd, x.price);
  }
  const prevClose = num(x.prevClose);
  const prevCloseUnit = String(x.prevCloseUnit || '').toUpperCase();
  let pct = ovNum0(x.pctVsClose, x.pctClose, x.vsClose, x.pctChange, x.changePct);
  if (!isNum(pct) && isNum(prevClose) && prevClose > 0 && isNum(price) && price > 0) {
    if (prevCloseUnit === 'USD' && unit === 'krw') { /* EWY 처럼 달러 전일 종가 — 원화로 맞춰 비교 */
      if (isNum(usdkrw) && usdkrw > 0) pct = (price / (prevClose * usdkrw) - 1) * 100;
    } else pct = (price / prevClose - 1) * 100;
  }
  if (!isNum(pct)) pct = ovNum0(x.pct24h, x.chg24h, x.pct);
  return {
    code: m.code, ko: m.ko, en: m.en, group, unit, digits,
    price, krw: unit === 'krw' ? price : NaN, pt: unit === 'pt' ? price : NaN, usd,
    pct, prevClose: (isNum(prevClose) && prevClose > 0) ? prevClose : NaN, prevCloseUnit,
    p24: ovNum0(x.pct24h, x.chg24h),
    ex: String(x.exchange || x.ex || x.src || '').trim(),
    basis: String(x.basis || 'close'),
  };
}
function applyOvRef(j) {
  const arr = Array.isArray(j && j.items) ? j.items : (Array.isArray(j) ? j : []);
  /* 워커는 usdkrw 를 {value, src, ts} 객체로, 다른 소스는 숫자로 줄 수 있다 */
  const fxRaw = j && j.usdkrw && typeof j.usdkrw === 'object' ? j.usdkrw.value : (j && j.usdkrw);
  const fx = ovNum(fxRaw, j && j.fx, j && j.usdKrw, j && j.krw);
  if (isNum(fx) && fx > 0) OV.usdkrw = fx;
  if (!arr.length) { OV.err = (j && (j.error || j.message)) || 'overseas-ref empty'; return false; }
  const out = [];
  let ok = 0;
  OV_META.forEach((m, i) => {
    /* 코드·이름이 안 맞으면 워커가 정한 순서 그대로(40종을 같은 순서로 준다) */
    const x = ovFind(arr, m) || (arr.length === OV_META.length ? arr[i] : null);
    const row = ovParse(x || {}, m, OV.usdkrw);
    if (isNum(row.price) && row.price > 0) ok++;
    out.push(row);
  });
  if (!ok) { OV.err = 'overseas-ref 값 없음'; return false; }
  OV.items = out;
  OV.at = Date.now();
  OV.ts = num(j && j.ts) || Date.now();
  OV.err = '';
  try { LS.set(OV_KEY.cache, { t: OV.at, ts: OV.ts, usdkrw: OV.usdkrw, items: OV.items }); } catch (_) {}
  return true;
}
function ovLoadCache() {
  const c = LS.get(OV_KEY.cache, null);
  if (!c || !c.t || !Array.isArray(c.items) || !c.items.length) return;
  if (Date.now() - c.t > 12 * 3600 * 1000) return;      // 하루 지난 추정치는 보여주지 않는다
  OV.items = c.items;
  OV.ts = num(c.ts) || c.t;
  OV.usdkrw = num(c.usdkrw);
  OV.at = 0;                                            // 화면은 바로 그리고, 곧 새로 받는다
}
async function loadOvRef() {
  if (OV.busy) return OV.items;
  OV.busy = true;
  const my = ++OV.seq;
  try {
    /* v4.9.9a · 워커 40종 뼈대 + OKX 브라우저 직결을 동시에 — OKX 가 오면 워커 값 위에 덮어쓴다 */
    const [jw, okx] = await Promise.all([
      mlApiJSON('/kr/overseas-ref', 15000).catch((e) => ({ __err: e })),
      ovOkxTickers().catch(() => null),
    ]);
    if (my !== OV.seq) return OV.items;
    let ok = false;
    if (jw && !jw.__err) ok = applyOvRef(jw);
    else if (!OV.items.length) OV.err = String((jw && jw.__err && jw.__err.message) || 'overseas-ref');
    /* OKX 직결 성공 — 실패하면 조용히 워커 응답(기존 폴백) 유지, 에러 토스트 없음 */
    if (okx) {
      const n = applyOvOkx(okx);
      if (n) { OV.okx = n; OV.at = Date.now(); ovSaveCache(); }
    }
  } catch (e) {
    if (my === OV.seq && !OV.items.length) OV.err = String((e && e.message) || e);
  } finally {
    if (my === OV.seq) OV.busy = false;
  }
  if (my === OV.seq) ovPaintAll();
  return OV.items;
}

/* ── 화면 ─────────────────────────────────────────────── */
function ovItemsInCat(cat) {
  if (cat === 'all') return OV.items;
  return OV.items.filter((x) => x.group === cat);
}
/* 지금 보일 목록 — '전체' 기본은 대표 12종, 더보기 또는 카테고리 선택 시 해당 그룹 전부 */
function ovVisibleItems() {
  const cat = ovCur();
  if (cat === 'all' && !OV.more) {
    const pick = OV_PICK.map((c) => OV.items.find((x) => x.code === c)).filter(Boolean);
    return pick.length ? pick : OV.items.slice(0, 12);
  }
  return ovItemsInCat(cat);
}
function ovTileHtml(x) {
  const cls = dirOf(x.pct);
  const bk = ovBasisKey(x), bc = ovBasisCls(x);
  /* v4.9.9 · 전 종목을 누르면 해외 추정가 전용 차트 시트(cat:'ovref')가 열린다 */
  const tip = ovName(x) + ' · ' + ovBasisLong(x) + ' ' + ovPctTxt(x.pct);
  return `<button class="ov-t" type="button" data-ovopen="${escAttr(x.code)}" title="${escAttr(tip)}">
      <span class="ov-n"><b>${escHtml(ovName(x))}</b><em>${escHtml(x.ex || 'FUT')}</em></span>
      <span class="ov-k">${ovMainTxt(x)}</span>
      <span class="ov-d"><span class="ov-u">${ovSubTxt(x)}</span><span class="ov-basis ${bc}" data-ovbasis="${bk}">${escHtml(ovBasisTag(x))}</span><span class="ov-p ${cls}">${ovPctTxt(x.pct)}</span></span>
      <span class="ov-sp" data-ovsp="${escAttr(x.code)}" data-ovdir="${cls}" aria-hidden="true"></span>
    </button>`;
}
function ovCatBarHtml() {
  return `<div class="ov-cats" role="group" aria-label="${escAttr(ovS('catsAria'))}">` +
    OV_CAT_CHIPS.map((c) => `<button type="button" class="ov-cat${ovCur() === c.key ? ' on' : ''}" data-ovcat="${c.key}" aria-pressed="${ovCur() === c.key ? 'true' : 'false'}">${c.icon ? `<i class="ov-ci" aria-hidden="true">${c.icon}</i>` : ''}${escHtml(ovS(c.say))}</button>`).join('') +
    '</div>';
}
function ovGridHtml(list, withSections) {
  const grid = (arr) => `<div class="ov-grid">${arr.map(ovTileHtml).join('')}</div>`;
  if (!withSections) return grid(list);
  return OV_GROUP_ORDER.map((g) => {
    const arr = list.filter((x) => x.group === g);
    if (!arr.length) return '';
    return `<div class="ov-sec"><span>${escHtml(ovCategoryLabel(g))}</span><em>${arr.length}</em></div>` + grid(arr);
  }).join('');
}
function ovStateHtml() {
  if (OV.items.length) {
    const vis = ovVisibleItems();
    const withSections = ovCur() === 'all' && OV.more;
    const more = ovCur() === 'all'
      ? `<button type="button" class="ov-more" data-ovmore="1" aria-expanded="${OV.more ? 'true' : 'false'}">${escHtml(ovS(OV.more ? 'less' : 'more', { n: OV.items.length }))}<i aria-hidden="true">${OV.more ? '▲' : '▼'}</i></button>`
      : '';
    const body = vis.length ? ovGridHtml(vis, withSections)
      : `<div class="ov-empty"><b>${escHtml(ovS('emptyT'))}</b></div>`;
    return ovCatBarHtml() + `<div class="ov-list">${body}</div>` + more;
  }
  if (OV.busy) return `<div class="ov-skel" aria-hidden="true"><span></span><span></span><span></span><span></span></div>`;
  return `<div class="ov-empty">
      <b>${escHtml(ovS('emptyT'))}</b>
      <span>${escHtml(ovS('emptyB'))}</span>
      <button class="ghost tiny" type="button" data-ovretry="1">${escHtml(ovS('retry'))}</button>
    </div>`;
}
/* v4.9.9k · 카드 부제 범례 — 타일의 기준 배지 색·모양 그대로, 초보자도 1초에 읽힌다
   (종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전) */
function ovLegendHtml() {
  const item = (k, cls, lg) => `<span class="ov-lg"><b class="ov-basis ${cls}">${escHtml(ovS(k))}</b>${escHtml(ovS(lg))}</span>`;
  return `<div class="ov-legend" role="note" aria-label="${escAttr(ovS('legendAria'))}" data-i18n-skip title="${escAttr(ovS('legendTxt'))}">` +
    item('tagClose', 'close', 'lgClose') + item('tagUtc0', 'utc0', 'lgUtc0') + item('tag24h', 'h24', 'lg24h') + '</div>';
}
/* v4.11.4 · 코스피200 선물 3곳(홈 티커·주말 추정·리포트) 값 차이 안내 — 홈 = KRX 야간/주간 마감, 여기 = 해외 무기한 선물 추정 */
function ovDiffFutTxt() {
  const it = OV.items && OV.items.find((x) => x.code === 'KR200');
  const q = state.quotes && state.quotes.kospi200f;
  const fit = itemById('kospi200f');
  if (!it || !fit || !isNum(it.price) || !q || !isNum(q.p)) return '';
  const fb = futSessBadge(fit, q);
  const sess = fb ? fb.label : '마감';
  const a = pricePlain(fit, q.p);
  const b = ovPriceTxt(it.price, it.unit, ovDigitsOf(it));
  return ovS('diffFut', { a, b, sess });
}
function ovCardHtml() {
  const ph = ovPhase();
  const open = ovIsOpen();
  const n = OV.items.length;
  const srcSum = ovSrcSummary();
  const sub = [n ? ovS('cnt', { n }) : '',
    srcSum ? ovS('srcLbl', { s: srcSum }) : '',
    OV.ts ? ovS('asof', { t: ovHM(OV.ts) }) : '',
    isNum(OV.usdkrw) && OV.usdkrw > 0 ? ovS('fx', { v: fmt(OV.usdkrw, 1) }) : ''].filter(Boolean).join(' · ');
  const mini = (!open && n)
    ? `<div class="ov-mini">${OV.items.slice(0, 3).map((x) => `<span><b>${escHtml(ovName(x))}</b> ${ovMainTxt(x)} <i class="ov-basis ${ovBasisCls(x)}">${escHtml(ovBasisTag(x))}</i> <em class="${dirOf(x.pct)}">${ovPctTxt(x.pct)}</em></span>`).join('')}</div>`
    : '';
  return `<div class="ovcard${open ? '' : ' closed'}${ph.hot ? ' hot' : ''}" data-i18n-skip>
      <div class="ov-h">
        <span class="ov-ic" aria-hidden="true">🌙</span>
        <b class="ov-ti">${escHtml(ovTitle(ph))}</b>
        ${mlHelpBtn('ovref')}
        <span class="ov-ph ${ph.key}">${escHtml(ovS(ph.key))}</span>
        <button class="ov-tg" type="button" data-ovtg="1" aria-expanded="${open ? 'true' : 'false'}">${escHtml(ovS(open ? 'collapse' : 'expand'))}</button>
        <button class="capbtn ov-cap" type="button" data-ovcap="1" aria-label="${escAttr(ovS('cap'))}">${mlSvg('cam', '', 14)} ${escHtml(ovS('cap'))}</button>
      </div>
      <div class="ov-badges"><span class="ov-badge">${escHtml(ovS('badge'))}</span><span class="ov-badge est">${escHtml(ovS(ph.weekend ? 'weekendEst' : ph.key === 'open' ? 'openEst' : 'nightEst'))}</span>${sub ? `<span class="ov-sub">${escHtml(sub)}</span>` : ''}</div>
      <p class="ov-diff" id="ovDiffFut">${escHtml(ovDiffFutTxt())}</p>
      ${n ? ovLegendHtml() : ''}
      ${mini}
      <div class="ov-body">${ovStateHtml()}</div>
      <p class="ov-note">${escHtml(ovS('note'))}</p>
    </div>`;
}
/* v4.9.9d · 이 카드가 어느 그릇에 있는지 — 🏦 주식 > US 미장 탭 카드면 'us'(기본 필터 미장) */
function ovScopeOfEl(el) {
  const w = el && el.closest ? el.closest('#stkOvWrap') : null;
  return (w && state.tab === 'stk' && stkView.market === 'US') ? 'us' : '';
}
function ovPaintAll() {
  const h = $('#hOvWrap');
  if (h) { OV.scope = ''; h.innerHTML = ovCardHtml(); h.hidden = false; }
  const s = $('#stkOvWrap');
  if (s) { OV.scope = (state.tab === 'stk' && stkView.market === 'US') ? 'us' : ''; s.innerHTML = ovCardHtml(); OV.scope = ''; }
  if (typeof ovSheetOnRef === 'function') ovSheetOnRef();
  ovTileSparkSync();
}
/* v4.9.6 · 카드 → 국내장 openSheet 가 아니라 해외 추정가 전용 상세 차트(openOvSheet) */
function ovOpenItem(code) {
  if (typeof openOvSheet === 'function') openOvSheet(code);
}
function bindOv() {
  document.addEventListener('click', (e) => {
    const t = e.target && e.target.closest ? e.target.closest('[data-ovcap],[data-ovtg],[data-ovretry],[data-ovopen],[data-ovcat],[data-ovmore]') : null;
    if (!t) return;
    if (t.hasAttribute('data-ovcap')) { e.preventDefault(); ovCapture(ovScopeOfEl(t)); return; }
    if (t.hasAttribute('data-ovtg')) { e.preventDefault(); ovSetOpen(!ovIsOpen()); return; }
    if (t.hasAttribute('data-ovcat')) { e.preventDefault(); OV.scope = ovScopeOfEl(t); ovSetCat(t.getAttribute('data-ovcat')); OV.scope = ''; return; }
    if (t.hasAttribute('data-ovmore')) { e.preventDefault(); ovSetMore(!OV.more); return; }
    if (t.hasAttribute('data-ovretry')) {
      e.preventDefault();
      OV.err = ''; OV.busy = false; OV.at = 0;
      ovPaintAll();
      loadOvRef();
      return;
    }
    if (t.hasAttribute('data-ovopen')) { e.preventDefault(); ovOpenItem(t.getAttribute('data-ovopen')); }
  }, false);
}

/* ── 📷 캡처 — 432×2.5(1080px) 다크&골드 카드 ─────────────── */
/* ══════════════════════════════════════════════════════════════
   v4.9.9g · 🌙 해외 추정가 캡처 카드 미니 선 그래프(스파크라인)
   ─ OKX 브라우저 직결 15분봉(최근 96봉=24시간) → 실패·Gate 전용 6종은 워커 /kr/overseas-candles 폴백
   ─ 동시 4개 · 짧은 타임아웃 · 메모리 캐시 5분(이미 받은 종목은 캡처가 즉시 열린다)
   ══════════════════════════════════════════════════════════════ */
const OV_SPK = { map: {}, inf: {}, q: [], pend: {}, busy: 0 };
function ovSparkOf(code) {
  const e = OV_SPK.map[String(code || '').toUpperCase()];
  return (e && e.vals && e.vals.length > 2) ? e.vals : null;
}
function ovSparkIsFresh(code) {
  const e = OV_SPK.map[String(code || '').toUpperCase()];
  if (!e) return false;
  if (e.neg) return Date.now() - e.t < 20 * 1000;   /* 실패는 20초만 기억 — 다음 기회에 다시 시도 */
  return Date.now() - e.t < 5 * 60 * 1000;
}
async function ovSparkFetch(code) {
  const up = String(code || '').toUpperCase();
  if (ovSparkIsFresh(up)) return OV_SPK.map[up].vals;
  if (OV_SPK.inf[up]) return OV_SPK.inf[up];
  OV_SPK.inf[up] = (async () => {
    let closes = [];
    if (!OV_GATE_ONLY.includes(up)) {
      try {
        const j = await ovDirectJSON('https://www.okx.com/api/v5/market/candles?instId=' + encodeURIComponent(ovSymOf(up) + '-USDT-SWAP') + '&bar=15m&limit=96', 3200);
        const rows = (j && Array.isArray(j.data)) ? j.data : [];
        closes = rows.slice().reverse().map((r) => num(r[4])).filter((v) => v > 0);
      } catch (_) { closes = []; }
    }
    /* v4.9.9h · Gate 전용·워커 폴백은 거래소 공용 IP 429 로 한 번 실패할 수 있다 — 최대 3번 천천히 다시 시도 */
    for (let attempt = 0; attempt < 3 && closes.length < 3; attempt++) {
      if (attempt) await new Promise((res) => setTimeout(res, 700 * attempt));
      try {
        const j = await mlApiJSON('/kr/overseas-candles?id=' + encodeURIComponent(up) + '&tf=15m', 8000);
        const cs = (j && Array.isArray(j.candles)) ? j.candles : [];
        closes = cs.slice(-96).map((x) => num(x.c)).filter((v) => v > 0);
      } catch (_) { /* 다음 시도 */ }
    }
    const vals = closes.length > 2 ? downsample(closes, 32) : [];
    OV_SPK.map[up] = { t: Date.now(), vals, neg: !(vals.length > 2) };
    return vals;
  })();
  try { return await OV_SPK.inf[up]; }
  finally { try { delete OV_SPK.inf[up]; } catch (_) {} }
}
async function ovEnsureSparks(codes) {
  const need = [];
  for (const c of codes || []) {
    const up = String(c || '').toUpperCase();
    const e = OV_SPK.map[up];
    if (e && e.neg) { try { delete OV_SPK.map[up]; } catch (_) {} }
    if (!(e && Date.now() - e.t < 5 * 60 * 1000 && !e.neg)) need.push(c);
  }
  if (!need.length) return;
  let i = 0;
  const work = async () => { while (i < need.length) { const c = need[i++]; try { await ovSparkFetch(c); } catch (_) {} } };
  await Promise.all([work(), work(), work(), work()]);
  ovSparkPaintTiles();
}
/* v4.9.9h · 🌙 해외 추정가 화면 타일 미니 스파크라인 — 가격 아래 24~26px · 빨강 상승/파랑 하락 · 그라데이션 + 끝점 도트 */
let ovSparkSeq = 0;
function ovSparkSvg(vals, cls, w, h) {
  if (!vals || vals.length < 2) return '';
  w = Math.max(24, Math.round(w || 140)); h = Math.round(h || 24);
  const rawMin = Math.min(...vals), rawMax = Math.max(...vals);
  const pad = (rawMax - rawMin) * 0.14 || Math.abs(rawMax) * 0.002 || 1;
  const min = rawMin - pad, max = rawMax + pad, span = (max - min) || 1;
  const x0 = 3, x1 = w - 3, y0 = 3, y1 = h - 3;
  const step = (x1 - x0) / (vals.length - 1);
  let d = '', lx = x0, ly = y1;
  for (let i = 0; i < vals.length; i++) {
    lx = x0 + i * step;
    ly = y1 - ((vals[i] - min) / span) * (y1 - y0);
    d += (i ? 'L' : 'M') + lx.toFixed(1) + ' ' + ly.toFixed(1);
  }
  const col = cls === 'up' ? 'var(--up)' : cls === 'down' ? 'var(--down)' : 'var(--flat)';
  const gid = 'ovsg' + (++ovSparkSeq);
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">
    <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" style="stop-color:${col};stop-opacity:.26"/>
      <stop offset="1" style="stop-color:${col};stop-opacity:0"/>
    </linearGradient></defs>
    <path d="${d} L ${x1.toFixed(1)} ${h} L ${x0} ${h} Z" fill="url(#${gid})"/>
    <path d="${d}" fill="none" stroke="${col}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="2.4" fill="${col}"/>
  </svg>`;
}
function ovTileSparkPaint(el, up) {
  const vals = ovSparkOf(up);
  if (!vals) return false;
  const w = Math.round(el.clientWidth || 0), h = Math.round(el.clientHeight || 24);
  if (w < 24) return false;
  el.innerHTML = ovSparkSvg(vals, el.getAttribute('data-ovdir') || 'flat', w, h);
  return true;
}
function ovSparkPaintTiles() {
  document.querySelectorAll('#hOvWrap [data-ovsp], #stkOvWrap [data-ovsp]').forEach((el) => {
    if (el.clientWidth < 24) return;
    ovTileSparkPaint(el, String(el.getAttribute('data-ovsp') || '').toUpperCase());
  });
}
function ovSparkStart() {
  while (OV_SPK.busy < 4 && OV_SPK.q.length) {
    const up = OV_SPK.q.shift();
    OV_SPK.busy++;
    (async () => {
      try { await ovSparkFetch(up); } catch (_) {}
      OV_SPK.busy--;
      try { delete OV_SPK.pend[up]; } catch (_) {}
      document.querySelectorAll('#hOvWrap [data-ovsp], #stkOvWrap [data-ovsp]').forEach((el) => {
        if (String(el.getAttribute('data-ovsp') || '').toUpperCase() === up && el.clientWidth >= 24) ovTileSparkPaint(el, up);
      });
      ovSparkStart();
    })();
  }
}
/* 보이는 타일(기본 12종·선택 카테고리·더보기)의 스파크를 즉시 채우고, 없는 종목은 동시 4개로 천천히 받는다 */
function ovTileSparkSync() {
  const els = document.querySelectorAll('#hOvWrap [data-ovsp], #stkOvWrap [data-ovsp]');
  if (!els.length) return;
  const add = [];
  els.forEach((el) => {
    if (el.clientWidth < 24) return;                 /* 접힌 카드(숨김)는 열릴 때 다시 */
    const up = String(el.getAttribute('data-ovsp') || '').toUpperCase();
    if (!up) return;
    if (ovSparkOf(up)) { ovTileSparkPaint(el, up); return; }
    if (ovSparkIsFresh(up) || OV_SPK.pend[up] || add.includes(up)) return;
    add.push(up);
  });
  if (!add.length) return;
  for (const up of add) { OV_SPK.pend[up] = 1; OV_SPK.q.push(up); }
  ovSparkStart();
}
/* v4.9.9 · 지금 선택된 카테고리의 보이는 목록을 담는다 — 최대 20행, 나머지는 '외 N종 더' */
function ovCapItems() {
  const vis = ovVisibleItems();
  const MAX = 20;
  return { list: vis.slice(0, MAX), extra: Math.max(0, vis.length - MAX), total: vis.length };
}
function ovCapCanvas() {
  if (!OV.items.length) return null;
  const catName = ovCategoryLabel(ovCur());
  const ci = ovCapItems();
  const list = ci.list;
  const W = 432, PAD = 22, S = 2.5, ROW = 40, inner = W - PAD * 2;
  const extraH = ci.extra > 0 ? 20 : 0;
  const topH = 156, noteH = 76, footH = 46;
  const H = topH + list.length * ROW + extraH + noteH + footH;
  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const g = cv.getContext('2d');
  g.scale(S, S); g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  const bg = g.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#0c0906'); bg.addColorStop(.55, '#151006'); bg.addColorStop(1, '#0a0806');
  g.fillStyle = bg; g.fillRect(0, 0, W, H);
  const gl = g.createRadialGradient(W - 20, 6, 6, W - 20, 6, 300);
  gl.addColorStop(0, 'rgba(245,196,81,0.20)'); gl.addColorStop(1, 'rgba(245,196,81,0)');
  g.fillStyle = gl; g.fillRect(0, 0, W, H);
  const gl2 = g.createRadialGradient(10, H - 10, 6, 10, H - 10, 260);
  gl2.addColorStop(0, 'rgba(245,196,81,0.10)'); gl2.addColorStop(1, 'rgba(245,196,81,0)');
  g.fillStyle = gl2; g.fillRect(0, 0, W, H);
  roundRect(g, 9, 9, W - 18, H - 18, 22); g.strokeStyle = 'rgba(245,196,81,0.42)'; g.lineWidth = 1.2; g.stroke();
  roundRect(g, 15, 15, W - 30, H - 30, 17); g.strokeStyle = 'rgba(245,196,81,0.13)'; g.lineWidth = 0.8; g.stroke();

  /* 브랜드 · 기준 시각 — v4.11.7 최종 로고 마크(라이브 링) */
  try { if (window.__ML_MARK) window.__ML_MARK(g, PAD + 8, 32.5, 8.2, false); else { g.beginPath(); g.arc(PAD + 5, 33.5, 4, 0, Math.PI * 2); g.fillStyle = '#f2c45c'; g.fill(); } } catch (_) {}
  g.fillStyle = '#f2c45c'; g.font = '850 12.5px ' + CAP_FONT;
  g.fillText(window.ML ? ML.brand() : '마켓라이브', PAD + 22, 38);
  g.fillStyle = '#b9a982'; g.font = '700 11px ' + CAP_FONT; g.textAlign = 'right';
  g.fillText(ovStamp(OV.ts) + ' KST', W - PAD, 38);
  g.textAlign = 'left';

  /* 제목 — 골드 그라데이션 */
  const tf = capFit(g, '🌙 ' + ovTitle(), inner, 23, 900, 14);
  g.font = '900 ' + tf.size + 'px ' + CAP_FONT;
  const tg = g.createLinearGradient(PAD, 60, PAD + 280, 84);
  tg.addColorStop(0, '#fff4d6'); tg.addColorStop(.55, '#f5c451'); tg.addColorStop(1, '#d99a2b');
  g.fillStyle = tg; g.textAlign = 'left';
  g.fillText(tf.text, PAD, 80);

  /* 경고 배지 — KRX 공식 시세가 아님을 제목 바로 아래에 + 현재 카테고리 칩 */
  const badge = ovS('badge');
  g.font = '800 10px ' + CAP_FONT;
  const bw = Math.min(inner, g.measureText(badge).width + 16);
  roundRect(g, PAD, 91, bw, 19, 6);
  g.fillStyle = 'rgba(255,93,108,0.16)'; g.fill();
  g.strokeStyle = 'rgba(255,93,108,0.55)'; g.lineWidth = 1; g.stroke();
  const bf = capFit(g, badge, bw - 14, 10, 800, 7);
  g.font = '800 ' + bf.size + 'px ' + CAP_FONT; g.fillStyle = '#ffa9b1';
  g.fillText(bf.text, PAD + 8, 104.5);
  g.font = '800 10px ' + CAP_FONT;
  const cw = Math.min(inner - bw - 6, g.measureText(catName).width + 18);
  if (cw > 34) {
    const cx0 = W - PAD - cw;
    roundRect(g, cx0, 91, cw, 19, 6);
    g.fillStyle = 'rgba(245,196,81,0.15)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.5)'; g.lineWidth = 1; g.stroke();
    const cf = capFit(g, catName, cw - 10, 10, 800, 7);
    g.font = '800 ' + cf.size + 'px ' + CAP_FONT; g.fillStyle = '#ffd98a'; g.textAlign = 'center';
    g.fillText(cf.text, cx0 + cw / 2, 104.5);
    g.textAlign = 'left';
  }

  /* 기준 줄 — 지금 보이는 묶음 · 기준 · 환율 */
  const cntTxt = (ovCur() === 'all' && !OV.more && OV.items.length > ci.total)
    ? ovS('capOf', { v: ci.total, n: OV.items.length })
    : ovS('cnt', { n: ci.total });
  const srcSum = ovSrcSummary();
  const sub = [cntTxt,
    srcSum ? ovS('srcLbl', { s: srcSum }) : '',
    isNum(OV.usdkrw) && OV.usdkrw > 0 ? ovS('fx', { v: fmt(OV.usdkrw, 1) }) : ''].filter(Boolean).join(' · ');
  g.fillStyle = '#b9a982';
  const sf = capFit(g, sub, inner, 10, 700, 7);
  g.font = '700 ' + sf.size + 'px ' + CAP_FONT;
  g.fillText(sf.text, PAD, 124);

  /* 컬럼 헤더 */
  g.strokeStyle = 'rgba(245,196,81,0.22)'; g.lineWidth = 1;
  g.beginPath(); g.moveTo(PAD, 136); g.lineTo(W - PAD, 136); g.stroke();
  g.fillStyle = '#8a7a57'; g.font = '800 8.6px ' + CAP_FONT;
  g.fillText(capFit(g, ovS('cardHeadL'), 150, 8.6, 800, 7).text, PAD, 149);
  g.textAlign = 'right';
  g.fillText(capFit(g, ovS('cardHeadR'), 250, 8.6, 800, 7).text, W - PAD, 149);
  g.textAlign = 'left';

  /* 종목 행 */
  const exW = 58, priceRight = W - PAD - exW - 10;
  const OVT = { up: '#ff5d6c', down: '#5b9dff', flat: '#98a3b6' };
  list.forEach((r, i) => {
    const yT = topH + i * ROW;
    if (i % 2 === 0) { roundRect(g, PAD - 8, yT + 1, inner + 16, ROW - 2, 8); g.fillStyle = 'rgba(245,196,81,0.045)'; g.fill(); }
    /* v4.9.9g · 종목명 ↔ 가격 사이 빈 공간에 15분봉 24시간 미니 선 그래프 */
    const ptxt = ovMainTxt(r);
    g.font = '800 13px ' + CAP_FONT;
    const pw = g.measureText(ptxt).width;
    const spVals = ovSparkOf(r.code);
    const hasSp = !!(spVals && spVals.length > 2);
    const cls = dirOf(r.pct);
    /* v4.9.9k · 등락률 옆 기준 배지(종가·09시·24h) 폭을 먼저 재서 스파크라인·이름이 겹치지 않게 */
    const pline = (ovSubTxt(r) ? ovSubTxt(r) + ' · ' : '') + ovPctTxt(r.pct);
    g.font = '750 9.6px ' + CAP_FONT;
    const plw = g.measureText(pline).width;
    const btag = ovBasisTag(r);
    g.font = '800 7.8px ' + CAP_FONT;
    const btw = g.measureText(btag).width + 10;
    const btx = priceRight - plw - 6 - btw;
    const nf = capFit(g, ovName(r), priceRight - pw - PAD - (hasSp ? 72 : 10), 13, 750, 9);
    g.font = '750 ' + nf.size + 'px ' + CAP_FONT; g.fillStyle = '#f6eedc'; g.textAlign = 'left';
    g.fillText(nf.text, PAD, yT + 17);
    if (hasSp) {
      const sx = PAD + g.measureText(nf.text).width + 10, ex = Math.min(priceRight - pw - 10, btx - 8);
      if (ex - sx >= 24) capSpark(g, spVals, dirOf(r.pct), OVT, sx, yT + 8, ex - sx, 24, { lw: 1.8, r: 2.6 });
    }
    g.fillStyle = '#8a7a57'; g.font = '700 8.6px ' + CAP_FONT;
    g.fillText(r.code, PAD, yT + 31);
    g.textAlign = 'right';
    g.fillStyle = '#fff4d6'; g.font = '800 13px ' + CAP_FONT;
    g.fillText(ptxt, priceRight, yT + 17);
    g.fillStyle = cls === 'up' ? '#ff5d6c' : cls === 'down' ? '#5b9dff' : '#98a3b6';
    g.font = '750 9.6px ' + CAP_FONT;
    g.fillText(pline, priceRight, yT + 31);
    /* v4.9.9k · 기준 배지 — 등락률 바로 왼쪽(종가·09시·24h) */
    if (btx > PAD + 78) {
      roundRect(g, btx, yT + 21.5, btw, 12, 4);
      g.fillStyle = 'rgba(245,196,81,0.10)'; g.fill();
      g.strokeStyle = 'rgba(245,196,81,0.34)'; g.lineWidth = 1; g.stroke();
      g.fillStyle = '#e3c47e'; g.font = '800 7.8px ' + CAP_FONT; g.textAlign = 'center';
      g.fillText(btag, btx + btw / 2, yT + 30.5);
    }
    /* 거래소 배지 */
    const ex = (r.ex || 'FUT').slice(0, 9);
    g.font = '800 8.4px ' + CAP_FONT;
    const ew = Math.max(38, Math.min(exW + 6, g.measureText(ex).width + 12));
    roundRect(g, W - PAD - ew, yT + 10, ew, 17, 5);
    g.fillStyle = 'rgba(245,196,81,0.08)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.28)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = '#c9b382'; g.textAlign = 'center';
    g.fillText(ex, W - PAD - ew / 2, yT + 22);
  });
  g.textAlign = 'left';

  /* 20행을 넘으면 '외 N종 더' */
  let noteBase = topH + list.length * ROW;
  if (ci.extra > 0) {
    g.fillStyle = '#c9b382'; g.font = '800 9.4px ' + CAP_FONT; g.textAlign = 'center';
    g.fillText(ovS('capMore', { n: ci.extra }), W / 2, noteBase + 14);
    g.textAlign = 'left';
    noteBase += extraH;
  }

  /* 안내문 — ① 추정가 안내 ② 등락 기준 범례(종가·09시·24h) ③ 정규장 공식 시세 아님 */
  const noteY = noteBase + 20;
  g.fillStyle = '#8a7a57'; g.font = '600 8.9px ' + CAP_FONT;
  g.fillText(capFit(g, ovS('cardNote1'), inner, 8.9, 600, 7).text, PAD, noteY);
  /* v4.9.9k · 기준 범례 — 타일 배지와 같은 세 기준을 한 줄로 */
  g.fillStyle = '#e3c47e'; g.font = '800 8.9px ' + CAP_FONT;
  g.fillText(capFit(g, ovS('legendTxt'), inner, 8.9, 800, 7).text, PAD, noteY + 13);
  g.fillStyle = '#8a7a57'; g.font = '600 8.9px ' + CAP_FONT;
  g.fillText(capFit(g, ovS('cardNote2'), inner, 8.9, 600, 7).text, PAD, noteY + 26);

  /* 푸터 */
  const footY = H - 26;
  g.strokeStyle = 'rgba(245,196,81,0.18)'; g.lineWidth = 1;
  g.beginPath(); g.moveTo(PAD, footY - 22); g.lineTo(W - PAD, footY - 22); g.stroke();
  g.textAlign = 'center'; g.fillStyle = '#f0c35a'; g.font = '850 13px ' + CAP_FONT;
  /* v4.11.7 · 푸터 텍스트 왼쪽에 최종 로고 마크(라이브 링) */
  try { const _ft = (window.ML ? ML.brand() : '마켓라이브') + ' · marketlive.kr'; const _fw = g.measureText(_ft).width; if (window.__ML_MARK) window.__ML_MARK(g, W / 2 - _fw / 2 - 12, footY - 4.5, 7.2, false); } catch (_) {}
  g.fillText((window.ML ? ML.brand() : '마켓라이브') + ' · marketlive.kr', W / 2, footY);
  g.fillStyle = '#8a7a57'; g.font = '600 8.8px ' + CAP_FONT;
  g.fillText(ovS('cardFoot', { t: ovStamp(Date.now()) }), W / 2, footY + 13);
  g.textAlign = 'left';

  const shareLines = [];
  for (let i = 0; i < list.length; i += 4) {
    shareLines.push(list.slice(i, i + 4).map((x) => `${ovName(x)} ${ovMainTxt(x)} ${ovPctTxt(x.pct)}`).join(' · '));
  }
  if (ci.extra > 0) shareLines.push(ovS('capMore', { n: ci.extra }));
  return {
    cv,
    name: 'market-live-overseas-ref-' + ovCur() + '-' + capFileStamp() + '.png',
    text: [ovS('shareTitle') + ' · ' + catName + ' · ' + cntTxt,
      ...shareLines,
      ovS('shareBasis', { b: ovS('legendTxt') }),
      'marketlive.kr'].filter(Boolean).join('\n'),
  };
}
async function ovCapture(scope) {
  if (!OV.items.length) { toast(ovS('capNone')); return; }
  try { if (document.fonts && document.fonts.ready) await document.fonts.ready; } catch (_) {}
  const prevScope = OV.scope; OV.scope = (scope === 'us') ? 'us' : '';   /* v4.9.9d · 미장 탭 카드 캡처는 그 카드의 필터로 */
  let out = null;
  try {
    /* v4.9.9g · 캡처할 종목들의 미니 선 그래프를 먼저 채운다 — 캐시 있으면 즉시, 없으면 최대 4.5초까지만 기다린다 */
    try { await Promise.race([ovEnsureSparks(ovCapItems().list.map((r) => r.code)), new Promise((res) => setTimeout(res, 4500))]); } catch (_) {}
    out = ovCapCanvas();
  } finally { OV.scope = prevScope; }
  if (!out) { toast(ovS('capNone')); return; }
  const blob = await new Promise((res) => { try { out.cv.toBlob(res, 'image/png'); } catch (_) { res(null); } });
  if (!blob) { toast(ovS('capFail')); return; }
  openCapModal(blob, out.name, out.text, out.cv);
}

/* ══════════════════════════════════════════════════════════════
   v4.9.6 · 🌙 주말·야간 해외 추정가 24시간 캔들 차트 (cat:'ovref')
   ─ 요청: "주말 시세는 주말 전용 시세 차트로 안 되나? 코인 거래소 차트 있을 거 아니에요.
     종목 눌리니까 국내장 시세로 가버리는데?"
   ─ 카드의 8종을 누르면 국내장 openSheet 대신 이 시트가 열린다.
   ─ 데이터: 워커 GET /kr/overseas-candles?id=…&tf=1m|5m|15m|1H|4H|1D (OKX·Gate·KuCoin → 원화 환산)
   ─ 차트 그리기·십자가·보조지표·전체화면·📷 캡처는 국내 시트와 같은 CH·drawChart 를 그대로 쓴다.
   ══════════════════════════════════════════════════════════════ */
const OV_TF_API = { '1m': '1m', '5m': '5m', '15m': '15m', '60m': '1H', '240m': '4H', 'D': '1D' };
const OV_TF_KEYS = ['1m', '5m', '15m', '60m', '240m', 'D'];
const OV_TF_NAME = {
  ko: { '1m': '1분', '5m': '5분', '15m': '15분', '60m': '1시간', '240m': '4시간', 'D': '일' },
  en: { '1m': '1m', '5m': '5m', '15m': '15m', '60m': '1H', '240m': '4H', 'D': '1D' },
  zh: { '1m': '1分', '5m': '5分', '15m': '15分', '60m': '1小时', '240m': '4小时', 'D': '日' },
  ja: { '1m': '1分', '5m': '5分', '15m': '15分', '60m': '1時間', '240m': '4時間', 'D': '日' },
};
function ovLang() { return (window.ML && typeof ML.lang === 'function' && ML.lang()) || 'ko'; }
function ovTfName(r) { return (OV_TF_NAME[ovLang()] || OV_TF_NAME.ko)[r] || r; }
function ovTfSaved() { const r = LS.get('ml.ov.tf', '15m'); return OV_TF_KEYS.includes(r) ? r : '15m'; }
const OVSH = { code: '', data: null, at: 0, sig: '' };

function ovChartItem(code) {
  const meta = OV_META.find((m) => m.code === code);
  if (!meta) return null;
  const unit = meta.unit || 'krw';
  return {
    id: 'ovref_' + code, cat: 'ovref', src: 'ovref', key: code, tk: code,
    ko: meta.ko, en: meta.en, mk: 'OV',
    unit: unit === 'pt' ? 'PT' : unit === 'krw' ? 'KRW' : unit === 'fx' ? 'FX' : 'USD',
    dp: isNum(meta.digits) ? meta.digits : 2, badge: 'OV',
  };
}
function ovSheetOpen() { return !!(sheetOpen && CH.item && CH.item.cat === 'ovref'); }
function ovRowOf(code) { return (OV.items || []).find((x) => x.code === code) || null; }
/* 시트 단위 라벨·스탯 라벨 — krw·pt·usd·fx */
function ovUnitCur(unit) {
  unit = String(unit || 'krw').toLowerCase();
  if (unit === 'pt') return ovS('unitPt');
  if (unit === 'usd') return 'USD';
  if (unit === 'fx') return ovS('unitFx');
  return ovS('sheetEst');
}
function ovStatMainKey(unit) {
  unit = String(unit || 'krw').toLowerCase();
  return unit === 'pt' ? 'statPts' : unit === 'usd' ? 'statUsd' : unit === 'fx' ? 'statFx' : 'statKrw';
}
function ovPrevLabel(row, ph) {
  const b = String((row && row.basis) || 'close');
  if (b === 'utc0') return ovS('prevUtc0');
  if (b === '24h') return ovS('prev24h');
  return ovS('closeFri');
}
function ovPrevTxt(v, unit, digits) {
  if (!isNum(v) || v <= 0) return '–';
  const u = String(unit || '').toUpperCase();
  const d = isNum(digits) ? digits : 2;
  if (u === 'PT') return fmt(v, isNum(digits) ? digits : 2) + ' pt';
  if (u === 'USD') return '$' + fmt(v, isNum(digits) ? digits : 2);
  if (u === 'FX') return fmt(v, 4);
  return fmt(Math.round(v), 0) + '원';
}
/* 지금 시트에 보여줄 값 — 워커 캔들 응답(OVSH.data)이 1순위, 없으면 카드의 OV.items */
function ovSheetVals() {
  const it = CH.item || {};
  const code = it.key || OVSH.code;
  const meta = OV_META.find((m) => m.code === code) || {};
  const d = OVSH.data;
  const row = ovRowOf(code) || {};
  const unit = String(row.unit || meta.unit || 'krw').toLowerCase();
  const digits = isNum(row.digits) ? row.digits : (isNum(meta.digits) ? meta.digits : (unit === 'fx' ? 4 : unit === 'krw' ? 0 : 2));
  const isPt = unit === 'pt';
  const lastC = (d && d.last && isNum(d.last.c)) ? d.last.c : row.price;
  const usd = (d && isNum(d.lastUsd)) ? d.lastUsd : row.usd;
  const pct = (d && isNum(d.pctVsClose)) ? d.pctVsClose : row.pct;
  const pct24 = (d && isNum(d.pct24h)) ? d.pct24h : row.p24;
  const ex = (d && d.exchange) || row.ex || '—';
  const fx = (d && d.usdkrw && isNum(d.usdkrw.value)) ? d.usdkrw.value : OV.usdkrw;
  const fxSrc = (d && d.usdkrw && d.usdkrw.src) || '';
  /* 캔들 응답에 직전 값이 없으면 카드의 OV.items 로 폴백한다(국내 EWY 는 달러 전일 종가 × 환율) */
  const prevRaw = (d && isNum(d.prevClose) && d.prevClose > 0) ? d.prevClose : (isNum(row.prevClose) && row.prevClose > 0 ? row.prevClose : NaN);
  const prevUnit = (d && d.prevClose > 0 && d.prevCloseUnit) || row.prevCloseUnit || (isPt ? 'PT' : (unit === 'krw' ? 'KRW' : unit === 'fx' ? 'FX' : 'USD'));
  let prevC = (d && isNum(d.prevChart)) ? d.prevChart : NaN;
  if (!isNum(prevC) && isNum(prevRaw)) {
    prevC = (unit === 'krw' && prevUnit === 'USD') ? (isNum(fx) ? prevRaw * fx : NaN) : prevRaw;
  }
  const cs = CH.candles || [];
  const lastT = (d && d.last && isNum(d.last.t)) ? d.last.t : (cs.length ? cs[cs.length - 1].t : NaN);
  const basis = String(row.basis || 'close');
  return { it, code, d, row, meta, unit, digits, isPt, lastC, usd, pct, pct24, ex, fx, fxSrc, prevRaw, prevUnit, prevC, basis, tf: CH.range, n: cs.length, lastT, stale: !!(d && d.stale) };
}
function ovSheetPaintHeader() {
  if (!ovSheetOpen()) return;
  const V = ovSheetVals();
  const ph = ovPhase();
  const basisLbl = ovRowBasisLabel({ basis: V.basis }, ph);
  const prevLbl = ovPrevLabel({ basis: V.basis }, ph);
  const cls = dirOf(V.pct);
  const sig = [V.lastC, V.usd, V.pct, V.pct24, V.ex, V.fx, V.prevRaw, V.prevUnit, V.prevC, V.unit, V.digits, V.basis, ph.key, basisLbl, V.tf, V.n, V.lastT, V.stale ? 1 : 0, ovLang()].join('|');
  if (sig === OVSH.sig) { if (land.on) { updateFsHead(); scheduleDraw(); } return; }
  OVSH.sig = sig;
  const exEl = $('#ovsEx'); if (exEl) exEl.textContent = V.ex;
  const priceEl = $('#ovsPrice');
  if (priceEl) priceEl.innerHTML = `
    <div class="d-px-row"><b class="d-px ${cls}">${ovPriceTxt(V.lastC, V.unit, V.digits)}</b><span class="d-cur">${escHtml(ovUnitCur(V.unit))}</span></div>
    <div class="d-chg">
      <span class="d-chip ${cls}">${ovPctTxt(V.pct)}</span>
      <span class="d-state ovs-state"><i></i>🌙 ${escHtml(ovS(ph.key))}</span>
    </div>`;
  const metaEl = $('#ovsMeta');
  if (metaEl) metaEl.innerHTML = [
    `<span class="ovs-meta-i"><em>${escHtml(ovS('venue'))}</em> <b>${escHtml(V.ex)}</b></span>`,
    ((V.unit === 'krw' || V.unit === 'pt') && isNum(V.fx) && V.fx > 0) ? `<span class="ovs-meta-i"><em>USD/KRW</em> <b>${fmt(V.fx, 1)}</b>${V.fxSrc ? `<i>${escHtml(V.fxSrc)}</i>` : ''}</span>` : '',
    isNum(V.prevRaw) ? `<span class="ovs-meta-i"><em>${escHtml(prevLbl)}</em> <b>${escHtml(ovPrevTxt(V.prevRaw, V.prevUnit, V.digits))}</b></span>` : '',
    V.stale ? `<span class="ovs-meta-i"><em>${escHtml(ovS('stale'))}</em></span>` : '',
  ].filter(Boolean).join('');
  /* v4.9.9k · 이 종목 등락률의 정확한 기준 — 배지(종가·09시·24h) + 문구(직전 국내 종가 대비 등) */
  const bEl = $('#ovsBasis');
  if (bEl) bEl.innerHTML = `<span class="ov-basis ${ovBasisCls({ basis: V.basis })}" data-ovbasis="${ovBasisKey({ basis: V.basis })}">${escHtml(ovBasisTag({ basis: V.basis }))}</span><span class="ovs-basis-t">${escHtml(basisLbl)}</span>`;
  const stEl = $('#ovsStats');
  if (stEl) {
    const cells = [];
    const add = (k, v, c) => cells.push(`<div class="stat"><div class="k">${escHtml(k)}</div><div class="v${c ? ' ' + c : ''}">${v}</div></div>`);
    add(ovS(ovStatMainKey(V.unit)), escHtml(ovPriceTxt(V.lastC, V.unit, V.digits)), cls);
    if (V.unit === 'krw') add(ovS('usdEst'), escHtml(ovUsdTxt(V.usd)));
    else if (V.unit === 'pt' || V.unit === 'usd') add('USD/KRW', escHtml((isNum(V.fx) && V.fx > 0) ? fmt(V.fx, 1) : '–'));
    add(prevLbl, escHtml(ovPrevTxt(V.prevRaw, V.prevUnit, V.digits)));
    const diff = (isNum(V.lastC) && isNum(V.prevC)) ? V.lastC - V.prevC : NaN;
    let diffTxt = '';
    if (isNum(diff)) {
      const a = Math.abs(diff);
      const at = V.unit === 'krw' ? fmt(Math.round(a), 0) + '원' : V.unit === 'usd' ? '$' + fmt(a, V.digits) : V.unit === 'fx' ? fmt(a, V.digits) : fmt(a, V.digits) + ' pt';
      diffTxt = `<em class="ovs-diff">${diff > 0 ? '+' : diff < 0 ? '−' : ''}${at}</em>`;
    }
    add(basisLbl, `${ovPctTxt(V.pct)}${diffTxt}`, cls);
    add(ovS('ch24'), escHtml(ovPctTxt(V.pct24)), dirOf(V.pct24));
    add(ovS('venue'), escHtml(V.ex));
    add(ovS('lastBar'), escHtml(isNum(V.lastT) ? ovStamp(V.lastT).slice(5) : '–'));
    add(ovS('barsLbl'), escHtml(ovS('barsFmt', { tf: ovTfName(V.tf), n: V.n })));
    stEl.innerHTML = cells.join('');
  }
  const noteEl = $('#ovsNote');
  if (noteEl) noteEl.innerHTML = `<span class="dn">${escHtml(ovS('note'))}</span><span class="dn">${escHtml(ovS('note2'))}</span>` + (V.stale ? `<span class="dn">${escHtml(ovS('stale'))}</span>` : '');
  if (land.on) { updateFsHead(); scheduleDraw(); }
}
/* 카드의 30초 갱신이 끝날 때마다(ovPaintAll) — 시트가 열려 있으면 헤더·마지막 봉을 따라 갱신 */
function ovSheetOnRef() {
  if (!ovSheetOpen()) return;
  ovSheetPaintHeader();
  /* 캔들 자체는 20초 넘게 오래됐으면 조용히 다시 받아온다(새 봉·실시간 종가) */
  if (OVSH.at && Date.now() - OVSH.at > 20000) scheduleQuietRefresh();
}
/* v4.9.9a · OKX 캔들 브라우저 직결 — 워커 응답과 같은 모양(j)으로 돌려준다. 실패 시 throw → 워커 폴백 */
async function ovOkxCandles(it, range, apiTf) {
  const code = String(it.key || '').toUpperCase();
  const meta = OV_META.find((m) => m.code === code) || {};
  const row = ovRowOf(code) || {};
  const unit = String(row.unit || meta.unit || 'krw').toLowerCase();
  const digits = isNum(row.digits) ? row.digits : ovDigitsOf({ unit, digits: meta.digits });
  const group = String(row.group || meta.group || 'kr');
  const isKr = group === 'kr';
  const isPt = unit === 'pt';
  const fx = OV.usdkrw;
  if (unit === 'krw' && !(isNum(fx) && fx > 0)) throw new Error('환율 없음');
  const bar = ovOkxBarOf(apiTf);
  const j = await ovDirectJSON('https://www.okx.com/api/v5/market/candles?instId=' + encodeURIComponent(ovSymOf(code) + '-USDT-SWAP') + '&bar=' + encodeURIComponent(bar) + '&limit=300', 3500);
  const rows = (j && Array.isArray(j.data)) ? j.data : [];
  const raw = [];
  for (const r of rows) {
    const t = num(r[0]), o = num(r[1]), h = num(r[2]), l = num(r[3]), c = num(r[4]);
    if (!(t > 0) || !(o > 0) || !(h > 0) || !(l > 0) || !(c > 0)) continue;
    const v = num(r[7]) > 0 ? num(r[7]) : num(r[6]);
    raw.push({ t, o, h, l, c, v: isNum(v) ? v : 0 });
  }
  raw.sort((a, b) => a.t - b.t);
  if (raw.length < 2) throw new Error('OKX 캔들 없음');
  /* 국내 주식·ETF(원화)만 × usdkrw. KR200·지수·달러·환율은 OKX 계약값 그대로(pt·usd·fx) — Gate KR200 과 달리 환율을 곱하지 않는다 */
  const mul = unit === 'krw' ? fx : 1;
  const rnd = unit === 'krw' ? (v) => Math.round(v) : (v) => { const p = Math.pow(10, digits); return Math.round(v * p) / p; };
  const candles = raw.map((c) => ({ t: c.t, o: rnd(c.o * mul), h: rnd(c.h * mul), l: rnd(c.l * mul), c: rnd(c.c * mul), v: c.v }));
  const lastRaw = raw[raw.length - 1], last = candles[candles.length - 1];
  const usdLast = Math.round(lastRaw.c * 10000) / 10000;
  const prevClose = num(row.prevClose) > 0 ? num(row.prevClose) : null;
  const prevCloseUnit = prevClose ? String(row.prevCloseUnit || '') : '';
  let prevChart = null;
  if (prevClose) {
    if (isKr) {
      if (isPt) prevChart = prevCloseUnit.toUpperCase() === 'PT' ? prevClose : prevClose * fx;
      else if (prevCloseUnit.toUpperCase() === 'USD') prevChart = prevClose * fx;
      else prevChart = prevClose;
      prevChart = isPt ? Math.round(prevChart * 100) / 100 : Math.round(prevChart);
    } else {
      const p = Math.pow(10, digits);
      prevChart = Math.round(prevClose * p) / p;
    }
  }
  let pctVsClose = (prevChart > 0 && last.c > 0) ? (last.c / prevChart - 1) * 100 : null;
  if (pctVsClose != null && Math.abs(pctVsClose) > (isKr ? 40 : 60)) pctVsClose = null;
  let pct24h = null;
  if (last && last.c > 0) {
    const cut = last.t - 24 * 3600 * 1000;
    let base = null;
    for (const c of candles) { if (c.t <= cut) base = c; else if (!base) { base = c; break; } }
    if (base && base.c > 0 && base.t < last.t) {
      const p = (last.c / base.c - 1) * 100;
      if (Math.abs(p) < 60) pct24h = Math.round(p * 100) / 100;
    }
  }
  const unitOut = isKr ? (isPt ? 'PT' : 'KRW') : (unit === 'pt' ? 'PT' : unit === 'fx' ? 'FX' : 'USD');
  return {
    ok: true, v: '4.9.9a', ts: Date.now(), code, name: meta.ko || it.ko, nameEn: meta.en || it.en,
    sym: ovSymOf(code), group, digits, unit: unitOut,
    exchange: 'OKX', source: 'direct', tf: apiTf, bar,
    usdkrw: isNum(fx) && fx > 0 ? { value: Math.round(fx * 100) / 100, src: '', ts: Date.now() } : null,
    candles, count: candles.length,
    last: { t: last.t, o: last.o, h: last.h, l: last.l, c: last.c, v: last.v },
    lastUsd: (unit === 'krw' || unit === 'usd') ? usdLast : null,
    prevClose: prevClose ? Math.round(prevClose * 100) / 100 : null,
    prevCloseUnit: prevClose ? prevCloseUnit : '',
    prevChart,
    pctVsClose: pctVsClose == null ? null : Math.round(pctVsClose * 100) / 100,
    pct24h,
  };
}
/* 해외 추정가 캔들 — OKX 브라우저 직결 1순위 → 실패 시 워커 /kr/overseas-candles 폴백 (이미 원화 환산·KR200 은 포인트) */
async function ovCandles(it, range) {
  const apiTf = OV_TF_API[range] || '1D';
  let j = null;
  /* v4.9.9a · Gate 전용(OKX 미상장) 6종을 빼고는 브라우저에서 OKX 를 먼저 직접 호출 */
  if (!OV_GATE_ONLY.includes(String(it.key || '').toUpperCase())) {
    try { j = await ovOkxCandles(it, range, apiTf); } catch (_) { j = null; }
  }
  if (!j || !j.ok || !(j.candles && j.candles.length)) {
    j = await mlApiJSON('/kr/overseas-candles?id=' + encodeURIComponent(it.key) + '&tf=' + apiTf, 15000);
  }
  if (!j || !j.ok) throw new Error((j && (j.message || j.error)) || '해외 추정가 캔들 없음');
  const candles = mkCandles((j.candles || []).map((x) => ({ t: num(x.t), o: num(x.o), h: num(x.h), l: num(x.l), c: num(x.c), v: num(x.v) })));
  if (candles.length < 2) throw new Error('해외 추정가 캔들 없음');
  OVSH.data = j; OVSH.at = Date.now();
  const t = tfMeta(range);
  const unitMs = t.kind === 'day' ? 86400000 : t.unit;
  const prev = (isNum(j.prevChart) && j.prevChart > 0) ? j.prevChart : null;
  const out = {
    candles, prev, unitMs, bucketMode: 'tz',
    src: ovS('srcLabel') + ' · ' + (j.exchange || 'FUT') + ' ' + ovTfName(range),
    ovMeta: j,
  };
  return out;
}
function ovChartCardHtml() {
  const ind = CH.ind || {};
  const inds = [['vol', '거래량'], ['ma', '이평선'], ['bb', '볼린저'], ['rsi', 'RSI'], ['macd', 'MACD'], ['profile', '매물대']];
  return `<div class="chartcard ovscard">
      <div class="chart-top ovstop">
        <div class="periods ovper" id="periods" role="group" aria-label="봉 주기">
          ${OV_TF_KEYS.map((k) => `<button type="button" data-r="${k}" class="${CH.range === k ? 'on' : ''}">${escHtml(ovTfName(k))}</button>`).join('')}
        </div>
        <div class="ovs-ctools">
          <button type="button" id="chartCap" class="chartcap-first" data-cap="chart" aria-label="차트 캡처" title="차트 캡처">${mlSvg('cam', '', 18)}</button>
          <button type="button" id="chartPort" class="cfull chartfs-top" aria-label="세로 전체화면" title="세로로 크게 보기">${mlSvg('full', '', 18)}</button>
          <div class="ctype" id="chartType" role="group" aria-label="차트 형식">
            <button type="button" data-ct="candle">봉</button>
            <button type="button" data-ct="line">선</button>
            <button type="button" id="drawBtn" class="cfull cdraw" aria-label="차트에 그리기" aria-pressed="false" title="차트에 그리기">${mlSvg('pencil', '', 16)}</button>
            <button type="button" id="chartLand" class="cfull" aria-label="가로 회전 전체화면" title="가로로 돌려 보기">${mlSvg('rotate', '', 16)}</button>
          </div>
        </div>
      </div>
      <div class="chart-ind" id="chartInd" role="group" aria-label="보조지표">
        ${inds.map(([k, t]) => `<button type="button" data-ind="${k}" class="${ind[k] ? 'on' : ''}">${t}</button>`).join('')}
      </div>
      <div class="chart-draw" id="chartDraw" hidden role="group" aria-label="그리기 도구">
        <button type="button" data-dt="trend">추세선</button>
        <button type="button" data-dt="hline">수평선</button>
        <button type="button" data-dt="vline">수직선</button>
        <button type="button" data-dt="quarters">4등분선</button>
        <button type="button" data-dt="fib">피보나치</button>
        <button type="button" data-dt="del" id="drawDelSel" class="dw-act" disabled>선택 삭제</button>
        <button type="button" data-dt="undo" class="dw-act">되돌리기</button>
        <button type="button" data-dt="clear" class="dw-act">전체 삭제</button>
      </div>
      <div class="chart-legend" id="chartLegend"></div>
      <div class="chart-indlegend" id="indLegend"></div>
      <div class="chart-note" id="chartNote" hidden></div>
      <div class="chart" id="chartWrap">
        <canvas id="chartCanvas" aria-label="해외 추정가 차트"></canvas>
        <button type="button" id="chartResetFab" class="chart-reset" aria-label="차트 초기화" title="차트를 기본 상태로 되돌리기" hidden>초기화</button>
        <div class="chart-tip" id="chartTip" hidden></div>
        <div class="chart-empty" id="chartMsg" hidden></div>
      </div>
      <div class="chart-foot"><span id="chartSrc" data-i18n-skip></span><span id="chartRange" data-i18n-skip></span></div>
    </div>`;
}
function ovJongtoHtml(it) {
  if (!/^\d{6}$/.test(it.key)) return '';
  const url = jongtoUrl(Object.assign({}, it, { src: 'nstk' }));
  if (!url) return '';
  const label = (window.ML && ML.t) ? ML.t('종토방') : '종토방';
  return `<button class="jongtobtn" id="jongtoBtn" type="button" data-url="${url}" aria-label="네이버 ${label} 열기" title="네이버 ${label}">` +
    `<span class="jongto-n" aria-hidden="true">N</span><span class="jongto-tx">${label}</span></button>`;
}
function buildOvSheet(it) {
  const row = ovRowOf(it.key) || {};
  const ex0 = (OVSH.data && OVSH.data.exchange) || row.ex || '—';
  $('#sheetScroll').innerHTML = `
    <div class="d-head ovs-head">
      <div class="d-title">
        <div class="ovs-kick" data-i18n-skip><span aria-hidden="true">🌙</span> <b>${escHtml(ovTitle())}</b></div>
        <div class="d-name"><span class="d-nm">${escHtml(ovName(it))}</span><span class="ovs-warn" data-i18n-skip>${escHtml(ovS('badge'))}</span></div>
        <div class="d-sub"><span data-i18n-skip>${escHtml(it.key)}</span>${it.en && it.en !== it.ko ? ` · <span data-i18n-skip>${escHtml(it.en)}</span>` : ''} · <span class="ovs-ex" id="ovsEx" data-i18n-skip>${escHtml(ex0)}</span></div>
      </div>
      <div class="d-acts">
        ${ovJongtoHtml(it)}
        <button class="closebtn" id="sheetClose" type="button" aria-label="닫기">
          ${mlSvg('close', '', 18)}
        </button>
      </div>
    </div>
    <div class="ovs-top" data-i18n-skip>
      <div class="d-price ovs-price" id="ovsPrice"></div>
      <div class="ovs-basis-row" id="ovsBasis"></div>
      <div class="ovs-meta" id="ovsMeta"></div>
    </div>
    ${ovChartCardHtml()}
    <div class="stats ovs-stats" id="ovsStats" data-i18n-skip></div>
    <p class="d-note" id="ovsNote" data-i18n-skip></p>
  `;
  $('#sheetClose').onclick = closeSheet;
  const jb = $('#jongtoBtn');
  if (jb) jb.onclick = () => { const u = jb.dataset.url; if (u) window.open(u, '_blank', 'noopener'); };
  bindChartCard();
  ovSheetPaintHeader();
}
/* 카드의 8종 → 전용 해외 추정가 상세 차트 시트 */
function openOvSheet(code) {
  const it = ovChartItem(code);
  if (!it) return;
  if (land.on) exitLandscape();
  sheetId = it.id;
  CH.item = it;
  CH.range = ovTfSaved();
  CH.candles = []; CH.prev = null; CH.view = null; CH.busy = false; CH.futSess = '';
  CH.hover = null; CH.pinned = false; CH.pinIdx = null; CH.lineOnly = false; CH.reason = '';
  CH.unitMs = 0; CH.bucketMode = 'tz';
  drawLoad(it);
  OVSH.code = code; OVSH.data = null; OVSH.at = 0; OVSH.sig = '';
  sheetShown.id = it.id; sheetShown.p = NaN;
  sheetOpen = true;
  buildOvSheet(it);
  $('#backdrop').hidden = false;
  $('#sheet').hidden = false;
  requestAnimationFrame(() => {
    $('#backdrop').classList.add('on');
    $('#sheet').classList.add('open');
  });
  document.body.style.overflow = 'hidden';
  syncPcDetail();
  loadChart(it, CH.range);
  if (!OV.at || Date.now() - OV.at > 15000) loadOvRef();     /* 카드 값이 오래됐으면 배경에서 한 번 더 */
}
/* 📷 해외 추정가 차트 캡처 — 추정가 카드(ovCapCanvas)와 같은 다크&골드 432×2.5(1080px) 카드 */
function capOvChartImage(it) {
  if (!CH.candles || CH.candles.length < 2 || !CH.view) return null;
  const V = ovSheetVals();
  const phC = ovPhase();
  const basis = ovRowBasisLabel({ basis: V.basis }, phC);
  const prevLbl = ovPrevLabel({ basis: V.basis }, phC);
  const cls = dirOf(V.pct);
  const W = 432, PAD = 22, S = 2.5, inner = W - PAD * 2;
  const subN = chartSubCount();
  const chartH = 250 + subN * 60;
  const sumH = 44, gap = 6;
  const H = 224 + chartH + 14 + (sumH * 2 + gap) + 60;
  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const g = cv.getContext('2d');
  g.scale(S, S); g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  const bg = g.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, '#0c0906'); bg.addColorStop(.55, '#151006'); bg.addColorStop(1, '#0a0806');
  g.fillStyle = bg; g.fillRect(0, 0, W, H);
  const gl = g.createRadialGradient(W - 20, 6, 6, W - 20, 6, 300);
  gl.addColorStop(0, 'rgba(245,196,81,0.20)'); gl.addColorStop(1, 'rgba(245,196,81,0)');
  g.fillStyle = gl; g.fillRect(0, 0, W, H);
  const gl2 = g.createRadialGradient(10, H - 10, 6, 10, H - 10, 260);
  gl2.addColorStop(0, 'rgba(245,196,81,0.10)'); gl2.addColorStop(1, 'rgba(245,196,81,0)');
  g.fillStyle = gl2; g.fillRect(0, 0, W, H);
  roundRect(g, 9, 9, W - 18, H - 18, 22); g.strokeStyle = 'rgba(245,196,81,0.42)'; g.lineWidth = 1.2; g.stroke();
  roundRect(g, 15, 15, W - 30, H - 30, 17); g.strokeStyle = 'rgba(245,196,81,0.13)'; g.lineWidth = 0.8; g.stroke();

  /* 브랜드 · 기준 시각 — v4.11.7 최종 로고 마크(라이브 링) */
  try { if (window.__ML_MARK) window.__ML_MARK(g, PAD + 8, 32.5, 8.2, false); else { g.beginPath(); g.arc(PAD + 5, 33.5, 4, 0, Math.PI * 2); g.fillStyle = '#f2c45c'; g.fill(); } } catch (_) {}
  g.fillStyle = '#f2c45c'; g.font = '850 12.5px ' + CAP_FONT;
  g.fillText(window.ML ? ML.brand() : '마켓라이브', PAD + 22, 38);
  g.fillStyle = '#b9a982'; g.font = '700 11px ' + CAP_FONT; g.textAlign = 'right';
  g.fillText(ovStamp(Date.now()) + ' KST', W - PAD, 38);
  g.textAlign = 'left';

  /* 제목 — 골드 그라데이션 */
  const tf = capFit(g, '🌙 ' + ovTitle(phC), inner, 23, 900, 14);
  g.font = '900 ' + tf.size + 'px ' + CAP_FONT;
  const tg = g.createLinearGradient(PAD, 60, PAD + 280, 84);
  tg.addColorStop(0, '#fff4d6'); tg.addColorStop(.55, '#f5c451'); tg.addColorStop(1, '#d99a2b');
  g.fillStyle = tg; g.fillText(tf.text, PAD, 80);

  /* 경고 배지 — KRX 공식 시세가 아님 */
  const badge = ovS('badge');
  g.font = '800 10px ' + CAP_FONT;
  const bw = Math.min(inner, g.measureText(badge).width + 16);
  roundRect(g, PAD, 90, bw, 19, 6);
  g.fillStyle = 'rgba(255,93,108,0.16)'; g.fill();
  g.strokeStyle = 'rgba(255,93,108,0.55)'; g.lineWidth = 1; g.stroke();
  const bf = capFit(g, badge, bw - 14, 10, 800, 7);
  g.font = '800 ' + bf.size + 'px ' + CAP_FONT; g.fillStyle = '#ffa9b1';
  g.fillText(bf.text, PAD + 8, 103.5);

  /* 종목명 · 코드 · 거래소 */
  let x = PAD;
  const nameY = 137;
  const nf = capFit(g, ovName(it), inner - 150, 19, 850, 12);
  g.font = '850 ' + nf.size + 'px ' + CAP_FONT; g.fillStyle = '#f6eedc';
  g.fillText(nf.text, x, nameY);
  x += g.measureText(nf.text).width + 7;
  g.font = '700 10.5px ' + CAP_FONT; g.fillStyle = '#8a7a57';
  g.fillText(it.key, x, nameY - 1);
  x += g.measureText(it.key).width + 7;
  g.font = '800 9px ' + CAP_FONT;
  const exTxt = String(V.ex).slice(0, 10);
  const exW = Math.max(36, g.measureText(exTxt).width + 14);
  roundRect(g, x, nameY - 13, exW, 17, 5);
  g.fillStyle = 'rgba(245,196,81,0.08)'; g.fill();
  g.strokeStyle = 'rgba(245,196,81,0.28)'; g.lineWidth = 1; g.stroke();
  g.fillStyle = '#c9b382'; g.textAlign = 'center'; g.fillText(exTxt, x + exW / 2, nameY - 1); g.textAlign = 'left';

  /* 추정가 · 기준 대비 */
  const priceY = 172;
  const pTxt = ovPriceTxt(V.lastC, V.unit, V.digits);
  let ps = 27;
  g.font = '900 ' + ps + 'px ' + CAP_FONT;
  while (ps > 16 && g.measureText(pTxt).width > inner - 110) { ps -= 1; g.font = '900 ' + ps + 'px ' + CAP_FONT; }
  g.fillStyle = cls === 'up' ? '#ff5d6c' : cls === 'down' ? '#5b9dff' : '#f6eedc';
  g.fillText(pTxt, PAD, priceY);
  const pw = g.measureText(pTxt).width;
  g.font = '800 14px ' + CAP_FONT;
  g.fillStyle = cls === 'up' ? '#ff5d6c' : cls === 'down' ? '#5b9dff' : '#98a3b6';
  g.fillText(ovPctTxt(V.pct), PAD + pw + 8, priceY - 1);

  /* 보조 줄 — USD · 기준가 · 환율(단위별) */
  g.font = '700 10px ' + CAP_FONT; g.fillStyle = '#b9a982';
  const subParts = [];
  if (V.unit === 'krw') subParts.push(ovUsdTxt(V.usd));
  if (isNum(V.prevRaw)) subParts.push(prevLbl + ' ' + ovPrevTxt(V.prevRaw, V.prevUnit, V.digits));
  if ((V.unit === 'krw' || V.unit === 'pt') && isNum(V.fx) && V.fx > 0) subParts.push('USD/KRW ' + fmt(V.fx, 1));
  g.fillText(capFit(g, subParts.filter((s) => s && s !== '–').join(' · '), inner, 10, 700, 7).text, PAD, 190);

  /* 주기 · 형식 · 보조지표 칩 */
  let cx = PAD; const chipY = 199;
  const chip = (txt, kind) => {
    g.font = '800 9.5px ' + CAP_FONT;
    const tw = g.measureText(txt).width + 14;
    if (cx + tw > W - PAD) return;
    roundRect(g, cx, chipY, tw, 17, 6);
    if (kind === 'accent') { g.fillStyle = 'rgba(245,196,81,.16)'; g.fill(); g.strokeStyle = 'rgba(245,196,81,.46)'; }
    else { g.fillStyle = 'rgba(255,255,255,.04)'; g.fill(); g.strokeStyle = 'rgba(245,196,81,.18)'; }
    g.lineWidth = 1; g.stroke();
    g.fillStyle = kind === 'accent' ? '#ffd98a' : '#c9b382'; g.textAlign = 'center';
    g.fillText(txt, cx + tw / 2, chipY + 12); g.textAlign = 'left';
    cx += tw + 5;
  };
  const lineNow = effectiveType() === 'line' || CH.lineOnly;
  const TXT = (s) => (window.ML && ML.t ? ML.t(s) : s);
  chip(ovTfName(CH.range), 'accent');
  chip(TXT(lineNow ? '선차트' : '봉차트'), 'plain');
  const inds = [];
  if (CH.ind.ma) inds.push(TXT('이평선'));
  if (CH.ind.vol) inds.push(TXT('거래량'));
  if (CH.ind.bb) inds.push(TXT('볼린저'));
  if (CH.ind.rsi) inds.push('RSI');
  if (CH.ind.macd) inds.push('MACD');
  if (CH.ind.profile) inds.push(TXT('매물대'));
  if (inds.length) chip(inds.join(' · '), 'plain');

  /* 차트 — 화면과 같은 CH.view·보조지표를 다크골드 팔레트로 오프스크린에 다시 그린다 */
  const chartY = 224;
  roundRect(g, PAD, chartY, inner, chartH, 14);
  g.fillStyle = 'rgba(13,10,6,.92)'; g.fill();
  const inset = 6, tmpW = inner - inset * 2;
  const tmp = document.createElement('canvas');
  tmp.width = Math.round(tmpW * S); tmp.height = Math.round(chartH * S);
  const prevHover = CH.hover, prevSel = CH.drawSel, prevKey = CH.colorsKey, prevCols = CH.colors, prevGeo = CH.geo;
  CH.hover = null; CH.drawSel = null;
  CH.colorsKey = '__ovcap__';
  CH.colors = { up:'#ff5d6c', down:'#5b9dff', flat:'#98a3b6', tx:'#f6eedc', tx2:'#c9b382', tx3:'#8a7a57', line:'rgba(245,196,81,.45)', grid:'rgba(245,196,81,.16)', card:'#151006', bg:'#0c0906', accent:'#f0b90b' };
  try { drawChart({ canvas: tmp, W: tmpW, H: chartH, dpr: S }); } catch (_) {}
  CH.hover = prevHover; CH.drawSel = prevSel; CH.colorsKey = prevKey; CH.colors = prevCols; CH.geo = prevGeo;
  g.save(); roundRect(g, PAD, chartY, inner, chartH, 14); g.clip();
  try { g.drawImage(tmp, PAD + inset, chartY, tmpW, chartH); } catch (_) {}
  g.restore();
  roundRect(g, PAD + 0.5, chartY + 0.5, inner - 1, chartH - 1, 14);
  g.strokeStyle = 'rgba(245,196,81,.26)'; g.lineWidth = 1; g.stroke();

  /* 요약 2×2 */
  const sy = chartY + chartH + 14;
  const gW = (inner - gap) / 2;
  const cards = [
    [ovS(ovStatMainKey(V.unit)), ovPriceTxt(V.lastC, V.unit, V.digits), cls],
    [prevLbl, ovPrevTxt(V.prevRaw, V.prevUnit, V.digits), ''],
    [basis, ovPctTxt(V.pct), cls],
    [ovS('ch24'), ovPctTxt(V.pct24), dirOf(V.pct24)],
  ];
  cards.forEach(([lab, val, c], i) => {
    const gx = PAD + (i % 2) * (gW + gap), gy = sy + Math.floor(i / 2) * (sumH + gap);
    roundRect(g, gx + 0.5, gy + 0.5, gW - 1, sumH - 1, 9);
    g.fillStyle = 'rgba(245,196,81,.05)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,.18)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = '#8a7a57'; g.font = '700 8.6px ' + CAP_FONT; g.textAlign = 'left';
    g.fillText(capFit(g, lab, gW - 18, 8.6, 700, 6.5).text, gx + 9, gy + 14);
    const vf = capFit(g, String(val), gW - 18, 14, 850, 9);
    g.font = '850 ' + vf.size + 'px ' + CAP_FONT;
    g.fillStyle = c === 'up' ? '#ff5d6c' : c === 'down' ? '#5b9dff' : '#f6eedc';
    g.fillText(vf.text, gx + 9, gy + 33);
  });

  /* 푸터 */
  const footY = H - 26;
  g.strokeStyle = 'rgba(245,196,81,0.18)'; g.lineWidth = 1;
  g.beginPath(); g.moveTo(PAD, footY - 22); g.lineTo(W - PAD, footY - 22); g.stroke();
  g.textAlign = 'center'; g.fillStyle = '#f0c35a'; g.font = '850 13px ' + CAP_FONT;
  /* v4.11.7 · 푸터 텍스트 왼쪽에 최종 로고 마크(라이브 링) */
  try { const _ft = (window.ML ? ML.brand() : '마켓라이브') + ' · marketlive.kr'; const _fw = g.measureText(_ft).width; if (window.__ML_MARK) window.__ML_MARK(g, W / 2 - _fw / 2 - 12, footY - 4.5, 7.2, false); } catch (_) {}
  g.fillText((window.ML ? ML.brand() : '마켓라이브') + ' · marketlive.kr', W / 2, footY);
  g.fillStyle = '#8a7a57'; g.font = '600 8.8px ' + CAP_FONT;
  g.fillText(capFit(g, ovS('capFoot', { t: ovStamp(Date.now()) }), inner, 8.8, 600, 6.5).text, W / 2, footY + 13);
  g.textAlign = 'left';

  return {
    cv,
    name: 'market-live-overseas-chart-' + it.key + '-' + CH.range + '-' + capFileStamp() + '.png',
    text: [ovS('shareChart'),
      `${ovName(it)} ${ovPriceTxt(V.lastC, V.unit, V.digits)} (${ovPctTxt(V.pct)}) · ${V.ex} · ${ovTfName(CH.range)}`,
      'marketlive.kr'].join('\n'),
  };
}

/* ── 소스 4. 금·은 현물 폴백 (CNBC 현물 XAU=·XAG= 이전에 먼저 그릴 때만) ──
   금·은 가격·등락률·전일가·차트는 모두 CNBC 현물(XAU=·XAG=)을 쓴다.
   CNBC 현물 시세를 아직 못 받았을 때만 gold-api의 현재가로 빈칸을 채운다(등락은 계산하지 않는다). */
async function loadMetals() {
  const pend = [['gold', 'XAU'], ['silver', 'XAG']].filter(([id]) => {
    const q = state.quotes[id];
    return !q || !isNum(q.p) || q.src !== 'CNBC';
  });
  if (!pend.length) return;
  const jobs = pend.map(async ([id, sym]) => {
    const j = await getJSON(`https://api.gold-api.com/price/${sym}`, 6000);
    const p = num(j?.price);
    if (!(p > 0)) return false;
    const cur = state.quotes[id];
    if (cur && cur.src === 'CNBC' && isNum(cur.p)) return true; // 그사이 CNBC 현물이 먼저 왔으면 덮지 않는다
    const ts = j.updatedAt ? new Date(j.updatedAt).getTime() : Date.now();
    state.quotes[id] = {
      p, c: NaN, pc: NaN, prev: NaN, open: NaN, high: NaN, low: NaN,
      ts: isNaN(ts) ? Date.now() : ts, src: 'gold-api', delayed: false, mst: '24H',
    };
    return true;
  });
  const r = await Promise.allSettled(jobs);
  if (!r.some(x => x.status === 'fulfilled' && x.value)) throw new Error('귀금속 시세 실패');
}

/* ── 소스 6. 한투 KIS 국내선물 (Cloudflare Worker 경유) ────
   코스피200·코스닥150·국채3/10년·미국달러·엔·유로·파운드 선물을 워커가 한 번에 받아온다.
   워커가 만기(결제월 두 번째 목요일) 지난 월물을 건너뛰고 최근월물 코드를 스스로 골라 준다. */
function kisItems() { return allItems().filter(it => it.src === 'cf_kis'); }
function cmLabelOf(expiry) {
  const m = /^(\d{4})-(\d{1,2})$/.exec(String(expiry || ''));
  return m ? (+m[2]) + '월물' : '';
}
async function loadKisFutures(keys) {
  const list = (keys && keys.length ? keys : kisItems().map(it => it.key));
  if (!list.length) return;
  const j = await getJSON(CF_PROXY + '/kis/futures?ids=' + encodeURIComponent(list.join(',')), 15000);
  const arr = (j && j.items) || [];
  const items = kisItems();
  let ok = 0;
  for (const d of arr) {
    const p = num(d && d.price);
    if (!(p > 0)) continue;
    const it = items.find(x => x.key === d.id);
    if (!it) continue;
    const prev = num(d.prevClose) > 0 ? num(d.prevClose) : (isNum(d.change) ? p - num(d.change) : NaN);
    state.quotes[it.id] = {
      p, prev,
      c: isNum(d.change) ? num(d.change) : (isNum(prev) ? p - prev : NaN),
      pc: isNum(d.changePct) ? num(d.changePct) : (isNum(prev) && prev ? (p / prev - 1) * 100 : NaN),
      open: num(d.open) > 0 ? num(d.open) : NaN,
      high: num(d.high) > 0 ? num(d.high) : NaN,
      low: num(d.low) > 0 ? num(d.low) : NaN,
      vol: num(d.volume) > 0 ? num(d.volume) : NaN,
      contract: d.code || '', expiry: String(d.expiry || '').replace(/-/g, '.'), cm: cmLabelOf(d.expiry), cmT: '',
      ts: d.ts || Date.now(), src: '한투 KIS', delayed: false, mst: '', stale: !!d.stale, night: !!d.night,
      nightClosed: !!d.nightClosed, sess: d.sess || '',
      dayClose: num(d.dayClose) > 0 ? num(d.dayClose) : NaN,
      lastTradeAt: d.lastTradeAt || '', lastTradeMs: num(d.lastTradeMs) > 0 ? num(d.lastTradeMs) : NaN,
    };
    /* v4.9.9g · 선물 스파크라인 — 워커가 /kis/futures 응답에 실어 준 5분봉 종가(32점)를 그대로 쓴다 */
    if (Array.isArray(d.spark) && d.spark.length > 2) {
      const sv = d.spark.map(num).filter(isNum);
      if (sv.length > 2) {
        state.sparks[it.id] = downsample(sv, 40);
        state.sparkAt = state.sparkAt || {};
        state.sparkAt[it.id] = Date.now();
      }
    }
    ok++;
  }
  if (!ok) throw new Error('KIS 선물 시세 없음');
}

/* 해외선물(홍콩 항셍) — 한투 KIS 해외선물 시세. 최근월물은 워커가 알아서 고른다. */
const KIS_OS = { hsif: { api: '/kis/hkfront', key: 'HSI' } };
function kisOsItems() { return allItems().filter(it => it.src === 'cf_kis_os'); }
async function loadKisOverseas() {
  for (const it of kisOsItems()) {
    const conf = KIS_OS[it.id];
    if (!conf) continue;
    try {
      const d = await getJSON(CF_PROXY + conf.api + '?id=' + conf.key, 9000);
      if (!d || !(num(d.price) > 0)) continue;
      state.quotes[it.id] = {
        p: num(d.price), prev: num(d.prev) > 0 ? num(d.prev) : NaN,
        c: isNum(d.change) ? num(d.change) : NaN,
        pc: isNum(d.changePct) ? num(d.changePct) : NaN,
        open: num(d.open) > 0 ? num(d.open) : NaN, high: num(d.high) > 0 ? num(d.high) : NaN,
        low: num(d.low) > 0 ? num(d.low) : NaN, vol: num(d.vol) > 0 ? num(d.vol) : NaN,
        contract: d.symbol || '', expiry: String(d.expiry || '').replace(/-/g, '.'), cm: cmLabelOf(d.expiry), cmT: '',
        ts: d.ts || Date.now(), src: '한투 KIS', delayed: false, mst: '',
      };
      /* v4.9.9h · 항셍 선물 스파크라인 — 워커가 /kis/hkfront 응답에 실어 준 Yahoo ^HSI 참고 1시간봉(32점), 가격·등락률은 KIS 그대로 */
      if (Array.isArray(d.spark) && d.spark.length > 2) {
        const sv = d.spark.map(num).filter(isNum);
        if (sv.length > 2) {
          state.sparks[it.id] = downsample(sv, 40);
          state.sparkAt = state.sparkAt || {};
          state.sparkAt[it.id] = Date.now();
        }
      }
    } catch (_) { /* 다음 폴링에서 재시도 */ }
  }
}
const KIS_FAST_KEYS = ['kospi200', 'kosdaq150', 'usdfut'];
async function loadKisAll() {
  /* 화면에 먼저 보이는 3종을 먼저 받고, 나머지(국채·통화)는 이어서 받는다 — 첫 화면이 늦게 비지 않게 */
  const r = await Promise.allSettled([loadKisFutures(KIS_FAST_KEYS), loadKisOverseas()]);
  const rest = kisItems().map(it => it.key).filter(k => !KIS_FAST_KEYS.includes(k));
  /* 나머지는 종목별로 따로 받아 한 종목 지연이 다른 종목을 막지 않게 한다 */
  const r2 = rest.length ? await Promise.allSettled(rest.map(k => loadKisFutures([k]))) : [{ status: 'fulfilled' }];
  if (!r.some(x => x.status === 'fulfilled') && !(r2[0] && r2[0].status === 'fulfilled')) {
    throw (r[0] && r[0].reason) || new Error('KIS 시세 없음');
  }
}

/* ── 소스 5. Yahoo 스파크 (스파크라인 + 폴백) ──────────── */
const sparkFetched = { at: 0 };
async function loadSparks() {
  const list = Object.values(YSYM).filter(s => s && !/^(BTC|ETH|XRP|SOL|DOGE|USDT)-USD$/.test(s));
  const uniq = Array.from(new Set(list));
  const chunks = [];
  for (let i = 0; i < uniq.length; i += 14) chunks.push(uniq.slice(i, i + 14));
  let ok = 0;
  for (const chunk of chunks) {
    try {
      const url = 'https://query1.finance.yahoo.com/v7/finance/spark?symbols=' + encodeURIComponent(chunk.join(',')) + '&range=1d&interval=15m';
      const txt = await jinaFetch(url);
      const j = parseJsonText(txt, '{"spark"');
      for (const row of j?.spark?.result || []) {
        const resp = row?.response?.[0];
        const meta = resp?.meta;
        if (!meta) continue;
        const closes = (resp.indicators?.quote?.[0]?.close || []).filter(v => isNum(v));
        const ts = resp.timestamp || [];
        /* v4.9.9d · 같은 Yahoo 심볼을 쓰는 종목이 둘 이상(금·은: gold/goldf 등)이면 모두 받는다 — watch·캡처에 빠지지 않게 */
        const ids = Object.keys(YSYM).filter(k => YSYM[k] === row.symbol);
        const id = ids[0];
        if (!id) continue;
        if (closes.length > 2) ids.forEach((k) => { state.sparks[k] = closes; });
        // 폴백 시세: 네이버·CNBC가 아직 못 채운 경우 + Yahoo 전용 종목은 갱신
        const ysymItem = itemById(id);
        const needQ = !state.quotes[id] || (ysymItem && ysymItem.src === 'ysym');
        /* v4.9.9g · 환율 교차(derive) 종목은 스파크 모양만 받고 시세는 계산값(deriveFx)을 쓴다 */
        if (needQ && isNum(meta.regularMarketPrice) && !(ysymItem && ysymItem.src === 'derive')) {
          const prev = num(meta.chartPreviousClose) || num(meta.previousClose);
          const oldQ = state.quotes[id];
          state.quotes[id] = {
            p: meta.regularMarketPrice,
            c: isNum(prev) ? meta.regularMarketPrice - prev : NaN,
            pc: isNum(prev) && prev ? (meta.regularMarketPrice / prev - 1) * 100 : (isNum(meta.regularMarketChangePercent) ? meta.regularMarketChangePercent : NaN),
            prev, open: num(meta.regularMarketOpen) > 0 ? num(meta.regularMarketOpen) : NaN,
            high: num(meta.regularMarketDayHigh) > 0 ? num(meta.regularMarketDayHigh) : NaN,
            low: num(meta.regularMarketDayLow) > 0 ? num(meta.regularMarketDayLow) : NaN,
            vol: num(meta.regularMarketVolume) > 0 ? num(meta.regularMarketVolume) : (oldQ && isNum(oldQ.vol) ? oldQ.vol : NaN),
            ts: meta.regularMarketTime ? meta.regularMarketTime * 1000 : null,
            src:'Yahoo', delayed:true, mst:'',
          };
        }
        ok++;
      }
    } catch (e) { /* 다음 청크 */ }
  }
  sparkFetched.at = Date.now();
  if (!ok) throw new Error('스파크 실패');
}

/* 국내 종목 스파크라인 — 네이버 분봉에서 만든다(값 일치) */
const sparkReq = { q: [], busy:false };
function queueKrSpark(item) {
  const s = state.sparks[item.id];
  if (s && s.length > 2 && Date.now() - (state.sparkAt?.[item.id] || 0) < 600000) return;
  if (sparkReq.q.some(x => x.id === item.id)) return;
  sparkReq.q.push({ id:item.id, item });
  pumpSpark();
}
async function pumpSpark() {
  if (sparkReq.busy || !sparkReq.q.length) return;
  sparkReq.busy = true;
  const job = sparkReq.q.shift();
  try {
    const now = new Date();
    const ymd = (d) => `${d.getFullYear()}${String(d.getMonth()+1).padStart(2,'0')}${String(d.getDate()).padStart(2,'0')}`;
    const kind = job.item.src === 'nidx' ? 'index' : 'item';
    let vals = [];
    /* v4.9.9g · 오늘 분봉이 비어 있으면(주말·장 시작 전) 직전 거래일로 거슬러 올라가 스파크를 채운다 */
    for (let back = 0; back < 6 && vals.length <= 2; back++) {
      const day = ymd(new Date(now.getTime() - back * 86400000));
      try {
        const url = `https://api.stock.naver.com/chart/domestic/${kind}/${job.item.key}/minute?startDateTime=${day}0900&endDateTime=${day}1530`;
        const txt = await jinaFetch(url, 22000);
        const arr = parseJsonText(txt, '[{');
        vals = Array.isArray(arr) ? arr.map(d => num(d.currentPrice)).filter(isNum) : [];
      } catch (_) { vals = []; }
    }
    if (vals.length > 2) {
      state.sparks[job.id] = downsample(vals, 40);
      state.sparkAt = state.sparkAt || {};
      state.sparkAt[job.id] = Date.now();
    } else {
      state.sparkAt = state.sparkAt || {};
      state.sparkAt[job.id] = Date.now();
    }
  } catch (_) {
    /* 스파크 없으면 폴백 유지 — 실패한 종목은 10분간 재요청하지 않는다 */
    state.sparkAt = state.sparkAt || {};
    state.sparkAt[job.id] = Date.now();
  }
  finally { sparkReq.busy = false; setTimeout(pumpSpark, 650); }
}
/* v4.9.9d · 코인 스파크라인 — 업비트 15분봉 24시간(96개)을 천천히 채워 코인 목록·홈·캡처에도 일일 흐름 선을 그린다 */
async function pumpCoinSpark() {
  if (coinSparkReq.busy || !coinSparkReq.q.length) return;
  coinSparkReq.busy = true;
  const job = coinSparkReq.q.shift();
  try {
    const j = await upbitJSON(`https://api.upbit.com/v1/candles/minutes/15?market=KRW-${coinSym(job.item)}&count=96`, 8000);
    const vals = Array.isArray(j) ? j.slice().reverse().map(d => num(d.trade_price)).filter(isNum) : [];
    state.sparkAt = state.sparkAt || {};
    if (vals.length > 2) {
      state.sparks[job.id] = downsample(vals, 40);
      state.sparkAt[job.id] = Date.now();
      queuePaint();
    } else state.sparkAt[job.id] = Date.now();
  } catch (_) {
    state.sparkAt = state.sparkAt || {};
    state.sparkAt[job.id] = Date.now();
  }
  finally { coinSparkReq.busy = false; setTimeout(pumpCoinSpark, 350); }
}
function queueCoinSpark(item) {
  const s = state.sparks[item.id];
  if (s && s.length > 2 && Date.now() - (state.sparkAt?.[item.id] || 0) < 600000) return;
  if (coinSparkReq.q.some(x => x.id === item.id)) return;
  coinSparkReq.q.push({ id: item.id, item });
  pumpCoinSpark();
}
const coinSparkReq = { q: [], busy: false };
function downsample(arr, n) {
  if (arr.length <= n) return arr.slice();
  const out = [];
  const step = (arr.length - 1) / (n - 1);
  for (let i = 0; i < n; i++) out.push(arr[Math.round(i * step)]);
  return out;
}

/* ── 파생 환율 ──────────────────────────────────────────
   CNBC 표기 방향(2026-12-16 실측): GBP=·AUD=는 ‘1통화당 달러’(GBP/USD·AUD/USD) → × 원/달러
   CAD=·CHF=·HKD=·SGD=·TWD=·THB=·VND=는 ‘1달러당 해당 통화’(USD/CAD 등) → 원/달러 ÷ 환율 */
function deriveFx() {
  const q = state.quotes;
  const usdkrw = q.usdkrw;
  const set = (id, p, prev) => {
    if (!(p > 0)) return;
    state.quotes[id] = {
      p, prev, c: isNum(prev) && prev ? p - prev : NaN,
      pc: isNum(prev) && prev ? (p / prev - 1) * 100 : NaN,
      open: NaN, high: NaN, low: NaN, ts: Date.now(), src:'계산', delayed:false, mst:'24H',
    };
  };
  if (!usdkrw || !(usdkrw.p > 0)) return;
  const krw = usdkrw.p, krwPrev = usdkrw.prev;
  /* a·b: a는 ‘1통화당 달러’(GBP·AUD·EUR), b는 ‘1달러당 통화’(JPY·CNY·CAD…) */
  const mul = (id, base) => {
    if (!base || !(base.p > 0)) return;
    set(id, base.p * krw, (base.prev > 0 && krwPrev > 0) ? base.prev * krwPrev : NaN);
  };
  const div = (id, base, k = 1) => {
    if (!base || !(base.p > 0)) return;
    set(id, (k * krw) / base.p, (base.prev > 0 && krwPrev > 0) ? (k * krwPrev) / base.prev : NaN);
  };
  mul('eurkrw', q.eurusd);          // EUR/USD × 원/달러
  mul('gbpkrw', q.gbpusd);          // GBP/USD × 원/달러
  mul('audkrw', q.usdaud);          // AUD/USD × 원/달러
  div('jpy100', q.usdjpy, 100);     // 100 × 원/달러 ÷ (USD/JPY)
  div('cnykrw', q.usdcny);          // 원/달러 ÷ (USD/CNY)
  div('cadkrw', q.usdcad);
  div('chfkrw', q.usdchf);
  div('hkdkrw', q.usdhkd);
  div('sgdkrw', q.usdsgd);
  div('twdkrw', q.usdtwd);
  div('thdkrw', q.usdthb);
  div('vnd100', q.usdvnd, 100);     // 100 × 원/달러 ÷ (USD/VND)
}

/* ── 마지막 시세 캐시 (즉시 그리기) ───────────────────── */
let __cacheAt = 0;
function cacheQuotes() {
  /* 동적 코인(업비트 전체)은 300여 종이라 캐시에 담지 않는다 — 다시 1초면 받는다 */
  const out = {};
  for (const id in state.quotes) {
    if (id.startsWith('cu:')) continue;  // 동적 코인은 캐시하지 않는다
    out[id] = state.quotes[id];
  }
  return out;
}
function saveCache() {
  const now = Date.now();
  if (now - __cacheAt < 8000) return;
  __cacheAt = now;
  try { LS.set(KEY.cache, { t: now, quotes: cacheQuotes(), usd: state.usd, sparks: state.sparks, sparkAt: state.sparkAt }); } catch (_) {}
}
function loadCache() {
  const c = LS.get(KEY.cache, null);
  if (!c || !c.t || Date.now() - c.t > 30 * 60 * 1000) return;
  state.quotes = c.quotes || {};
  state.usd = c.usd || {};
  state.sparks = c.sparks || {};
  state.sparkAt = c.sparkAt || {};
  state.cachedAt = c.t;
  sparkFetched.at = c.t;
}

/* ── 스케줄러 ─────────────────────────────────────────── */
const SRC = {
  cnbc:    { last:0, min:0,     lock:false, fails:0, next:0 },
  inv:     { last:0, min:5000,  lock:false, fails:0, next:0 },
  kis:     { last:0, min:0,     lock:false, fails:0, next:0 },
  coin:    { last:0, min:0,     lock:false, fails:0, next:0 },
  coinall: { last:0, min:15000, lock:false, fails:0, next:0 },
  etf:     { last:0, min:15000, lock:false, fails:0, next:0 },   // v4.8.27 · 국내 ETF 목록(워커 캐시 20초)
  kr:      { last:0, min:15000, lock:false, fails:0, next:0 },   // v4.8.29 · 국내 주식 목록(워커 캐시 20초)
  metals:  { last:0, min:25000, lock:false, fails:0, next:0 },
  nstk:    { last:0, min:5000,  lock:false, fails:0, next:0 },   // v4.10.5 · 자동 5초 주기
  nidx:    { last:0, min:5000,  lock:false, fails:0, next:0 },   // v4.10.5 · 자동 5초 주기
  spark:   { last:0, min:120000,lock:false, fails:0, next:0 },
  ov:      { last:0, min:30000, lock:false, fails:0, next:0 },   // v4.9.5 · 주말·야간 해외 추정가(워커 캐시 10초)
  okx:     { last:0, min:30000, lock:false, fails:0, next:0 },   // v4.10.4 · OKX 현물 USDT 보조 시세(SPOT 티커 전체 · 30초)
};
let tickCount = 0;

function manualMode() { return state.settings.refresh === 0; }
function refreshMs() {
  return state.settings.refresh === 0 ? 0 : AUTO_REFRESH_MS;
}
function fastActive() {
  return document.visibilityState === 'visible' && state.settings.refresh !== 0 && navigator.onLine !== false;
}
/* v4.10.5 · 해외선물(CME Globex) 개장 시각 — 주말(금 22:00 UTC ~ 일 22:00 UTC)엔 휴장 */
function futOpenNow() {
  const d = new Date();
  const day = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
  if (day === 6) return false;
  if (day === 0 && mins < 22 * 60) return false;
  if (day === 5 && mins >= 22 * 60) return false;
  return true;
}
/* v4.10.5 · 지금 빠르게 폴링할 가치가 있는 종목인가 — 휴장 종목은 건너뛰어 절전 */
function fastMarketOpen(it) {
  if (!it) return false;
  if (it.mk === 'CRYPTO') return true;
  if (it.mk === 'FUT') return futOpenNow();
  return marketState(it).on;
}
/* 국내 주식·ETF 거래 가능 시간 — 08:00~20:00 KST (NXT 프리·애프터 포함 · 주말 제외) */
function krStockOpen() {
  const t = tzClock(TZ.KR);
  return !t.weekend && t.mins >= 480 && t.mins < 1200;
}
function kisAnyOpen() { return kisItems().concat(kisOsItems()).some(it => fastMarketOpen(it)); }
function cnbcFastNeeded() {
  const check = (it) => !!(it && it.src === 'cnbc' && fastMarketOpen(it));
  if (visibleItems().some(check)) return true;
  if (state.nav === 'home') {
    const ids = HOME_BOARD.concat(state.watch);
    if (ids.some(id => check(itemById(id)))) return true;
  }
  if (sheetOpen && check(CH.item)) return true;
  if (heatState.open && HEAT_IDS.some(id => check(itemById(id)))) return true;
  return false;
}
function naverDetailOpen() {
  return fastActive() && sheetOpen && CH.item && (CH.item.src === 'nstk' || CH.item.src === 'nidx');
}
function naverFastActive() { // 장중 국내 종목 상세: r.jina.ai 분당 한도 안에서 최우선 폴링
  return naverDetailOpen() && marketState(CH.item).on;
}
function run(key, fn, force) {
  const s = SRC[key];
  if (s.lock) return;
  const now = Date.now();
  if (now < s.next) return;
  if (state.settings.refresh === 0 && !force) return;          // 수동 모드
  const floor = key === 'cnbc' ? refreshMs()
    : key === 'kis' ? Math.max(12000, refreshMs())   // KIS는 호출 제한이 있어 배경 갱신은 12초에 한 번
    : key === 'coin' ? (wsHealthy() ? Math.max(30000, refreshMs()) : refreshMs()) // WS 정상이면 REST는 보험용
    : key === 'ov' ? (okxWsHealthy() ? Math.max(60000, refreshMs()) : s.min)     // v4.10.5 · OKX SWAP WS 정상이면 REST는 60초 보험용
    : s.min;
  if (!force && now - s.last < floor) return;
  s.lock = true;
  s.last = now;
  fn()
    .then(() => { s.fails = 0; s.next = 0; state.lastOk = new Date(); })
    .catch(() => { s.fails++; s.next = now + Math.min(60000, 4000 * Math.pow(2, s.fails)); })
    .finally(() => { s.lock = false; });
}

async function tick(force) {
  if (!force && document.visibilityState !== 'visible') return;
  tickCount++;
  const fastOn = fastActive();
  const krDetail = naverDetailOpen();
  const futOpen = futOpenNow();
  const krOpen = krStockOpen();

  // 자동 모드에선 CNBC는 5초 빠른 폴링이 담당 (수동 모드·강제 새로고침은 여기서)
  if (force || !fastOn) run('cnbc', () => loadCnbc(), force);
  /* v4.10.5 · 휴장(주말)엔 선물·국내주식 폴링을 멈춰 절전 */
  if (force || futOpen) run('inv', () => loadInvestingFutures(), force);
  if (force || kisAnyOpen()) run('kis', () => loadKisAll(), force);
  run('coin', () => loadCoins(), force);
  run('coinall', () => loadCoinAll(), force);
  /* v4.10.4 · 💰 OKX 현물 USDT 보조 시세 — 코인 탭·홈 카드·코인 상세를 보고 있을 때만 */
  if (state.tab === 'coin' || state.nav === 'home' || (sheetOpen && CH.item && CH.item.cat === 'coin') || state.watch.some((id) => { const w = itemById(id); return !!(w && w.cat === 'coin'); })) run('okx', () => loadOkxSpot(), force);
  run('metals', () => loadMetals(), force);
  /* v4.8.27 · 국내 ETF 목록 — ETF 탭·⭐담은 ETF·ETF 상세 시트를 보고 있을 때만 */
  if (state.tab === 'etf' || (sheetOpen && CH.item && CH.item.cat === 'etf') || state.watch.some((id) => id.indexOf('etf_') === 0)) run('etf', () => loadEtfKr(), force);
  /* v4.9.5 · 🌙 주말·야간 해외 추정가 — 홈·국장을 보는 동안 30초마다 */
  if (state.nav === 'home' || (state.tab === 'stk' && stkView.market === 'KR' && state.nav === 'market')) run('ov', () => loadOvRef(), force);
  /* v4.8.29 · 국내 주식 목록 — 🏢 주식(국장) 탭·⭐담은 국내주식·국내주식 상세 시트를 보고 있을 때만 */
  if ((state.tab === 'stk' && stkView.market === 'KR') || (sheetOpen && CH.item && CH.item.id && CH.item.id.indexOf('kr_') === 0) || state.watch.some((id) => id.indexOf('kr_') === 0)) run('kr', () => loadStocksKr(), force);

  if (!krDetail && (force || krOpen)) {
    const krCodes = allItems().filter(it => it.src === 'nstk').map(it => it.key);
    /* v4.8.27 · ⭐ 담은 ETF 코드도 네이버 폴링에 함께 넣어 관심종목 시세를 갱신한다 */
    const wEtf = state.watch.filter((id) => id.indexOf('etf_') === 0).map((id) => id.slice(4));
    const wKr = state.watch.filter((id) => id.indexOf('kr_') === 0).map((id) => id.slice(3));
    /* v4.12.3 · 국장 탭에 보이는 목록 상위 18종목도 실시간(NXT 포함) 폴링에 합친다 (중복 제거 · 최대 24종) */
    const listCodes = (state.tab === 'stk' && stkView.market === 'KR') ? krAll.items.slice(0, 18).map(it => it.key) : [];
    const pollKr = Array.from(new Set([].concat(listCodes, krCodes, wEtf, wKr))).slice(0, 24);
    if (pollKr.length) run('nstk', () => loadNaverStocks(pollKr), force);
    const krIdx = allItems().filter(it => it.src === 'nidx').map(it => it.key);
    if (krIdx.length) run('nidx', () => loadNaverIdx(krIdx), force);
    if (force || Date.now() - sparkFetched.at > SRC.spark.min) run('spark', () => loadSparks(), force);
    // 보이는 국내 종목 스파크라인 (천천히 채움)
    const list = state.tab === 'stk' ? [] : visibleItems();   /* v4.8.29 · 주식 전용 뷰는 스파크라인 없음 */
    list.filter(it => (it.src === 'nstk' || it.src === 'nidx') && it.cat !== 'etf').slice(0, 14).forEach(it => queueKrSpark(it));
    /* v4.9.9g · 🧺 국내 ETF 탭・🏢 주식(국장) 탭도 네이버 분봉으로 스파크라인을 채운다 — 캡처 카드 빈칸 방지 */
    if (state.tab === 'etf') visibleItems().filter(it => it.src === 'nstk').slice(0, 12).forEach(it => queueKrSpark(it));
    if (state.tab === 'stk' && stkView.market === 'KR') visibleItems().slice(0, 14).forEach(it => queueKrSpark(it));
    if (state.tab === 'watch') visibleItems().filter(it => it.cat === 'etf' || String(it.id).indexOf('kr_') === 0).slice(0, 8).forEach(it => queueKrSpark(it));
    /* v4.9.9d · 코인 스파크라인 — 보이는 코인 + 홈 보드 코인(비트코인·이더리움) */
    const coinList = visibleItems().filter(it => it.cat === 'coin');
    if (state.nav === 'home') HOME_BOARD.map(itemById).filter(Boolean).forEach(it => { if (it.cat === 'coin' && !coinList.includes(it)) coinList.push(it); });
    coinList.slice(0, 12).forEach(it => queueCoinSpark(it));
  }
  paint();
  saveCache();
}

/* ── 빠른 무음 폴링 루프 (v4.10.5 · 자동 5초 주기 · 휴장 종목은 절전) ── */
const fast = { cnbcNext: 0, cnbcBusy: false, cnbcBackoff: 0, naverNext: 0, naverBusy: false, kisNext: 0, kisBusy: false };
function fastTick() {
  if (!fastActive()) return;
  const now = Date.now();
  if (!fast.cnbcBusy && now >= fast.cnbcNext) {
    const syms = cnbcNeededSymbols();
    /* v4.10.5 · 5초 주기 · 보이는 종목이 전부 휴장이면 폴링하지 않는다(절전) */
    if (syms.length && cnbcFastNeeded()) {
      fast.cnbcBusy = true;
      const gapMs = 5000;
      fast.cnbcNext = now + (fast.cnbcBackoff || gapMs);
      loadCnbcFast(syms)
        .then(() => { fast.cnbcBackoff = 0; })
        .catch(() => { fast.cnbcBackoff = Math.min(15000, (fast.cnbcBackoff || 5000) * 2); })
        .finally(() => { fast.cnbcBusy = false; });
    } else fast.cnbcNext = now + 5000;
  }
  // 국내선물: 선물 탭·관심종목·상세를 보고 있을 때만 5초 (워커가 2초 캐시) — 휴장이면 절전
  if (!fast.kisBusy && now >= fast.kisNext) {
    if (!kisAnyOpen()) fast.kisNext = now + 5000;
    else {
      /* 자주 보는 3종(코스피200·코스닥150·미국달러)만 빠르게 — 나머지는 배경 갱신(12초)이 채운다 */
      const KIS_FAST = ['kospi200', 'kosdaq150', 'usdfut'];
      const need = kisItems().filter(it => fastMarketOpen(it) && (KIS_FAST.includes(it.key) || !state.quotes[it.id]
        || (CH.item && CH.item.id === it.id) || state.watch.includes(it.id)));
      if (need.length) {
        fast.kisBusy = true; fast.kisNext = now + 5000;
        loadKisFutures(need.map(it => it.key))
          .then(() => queuePaint()).catch(() => {})
          .finally(() => { fast.kisBusy = false; });
        if (kisOsItems().some(it => fastMarketOpen(it) && ((CH.item && CH.item.id === it.id) || state.tab === 'fut' || state.watch.includes(it.id)))) {
          loadKisOverseas().then(() => queuePaint()).catch(() => {});
        }
      } else fast.kisNext = now + 5000;
    }
  }
  // 국내 주식·지수: 열린 상세 종목만 집중 폴링 (r.jina.ai 분당 20회 한도 안에서)
  if (!fast.naverBusy && naverDetailOpen() && now >= fast.naverNext) {
    const it = CH.item;
    const live = naverFastActive();
    if (!live && !krStockOpen()) fast.naverNext = now + 30000;     // v4.10.5 · 휴장엔 상세 폴링 절전
    else {
      const interval = live ? 5000 : 12000;
      fast.naverBusy = true; fast.naverNext = now + interval;
      const kind = it.src === 'nidx' ? 'idx' : 'stk';
      jinaFetch(naverUrl(kind, [it.key]), 20000, true).then(txt => {
        const n = applyNaver(parseNaver(txt), kind);
        if (n) { state.lastOk = new Date(); queuePaint(); }
      }).catch(() => {}).finally(() => { fast.naverBusy = false; });
    }
  }
}

/* ── 렌더: 탭 ─────────────────────────────────────────── */
function allItems() {
  if (!coinAll.list.length) return ITEMS.concat(Object.values(state.custom));
  return ITEMS.concat(coinAll.list, Object.values(state.custom));
}
function itemById(id) {
  return ITEMS.find(i => i.id === id) || state.custom[id] || coinAll.reg[id] || etfAll.reg[id] || krAll.reg[id] || null;
}
function watched() {
  return state.watch.map(id => itemById(id)).filter(Boolean);
}
/* v4.11.4 · 기본 8종목(직접 편집 전)은 '추천 관심종목' — 한 번이라도 담기/빼기/초기화로 편집하면 '내 관심종목' */
function watchIsDefault() {
  const a = state.watch || [];
  if (a.length !== DEFAULT_WATCH.length) return false;
  const s = new Set(DEFAULT_WATCH);
  return a.every((id) => s.has(id));
}
function watchTitle() { return watchIsDefault() ? '추천 관심종목' : '내 관심종목'; }
function syncWatchLabels() {
  const t = watchTitle();
  const hw = $('#hWatchTitle'); if (hw) hw.textContent = '⭐ ' + t;
  const sl = $('#watchSetLbl'); if (sl) sl.textContent = t;
  const wc = $('#watchCount'); if (wc) wc.textContent = (state.watch || []).length;
}
function visibleItems() {
  if (state.tab === 'watch') return orderedFor('watch', watched());
  /* 암호화폐 탭 = 업비트 원화마켓 전체(거래대금 순). 아직 못 받았으면 수동 6종만 */
  if (state.tab === 'coin' && coinRows().length) {
    const rows = coinViewRows();
    return (coinView.q.trim() || coinView.sort !== 'value') ? rows : orderedFor('coin', rows);
  }
  /* v4.8.27 · 국내 ETF 탭 = 워커 /etf/kr 가 골라 준 순서 그대로 */
  if (state.tab === 'etf') return etfAll.sig === etfSigOf() ? etfAll.items.slice() : [];
  /* v4.8.29 · 🏢 주식 탭 = 국장(/stocks/kr)·미장(ITEMS 미국주식) 전용 뷰 */
  if (state.tab === 'stk') return stkView.market === 'KR' ? krAll.items.slice() : usStkSorted();
  const out = [];
  for (const it of allItems()) {
    if (it.cat === state.tab) { out.push(it); continue; }
    if (it.also && it.also.includes(state.tab)) {
      // 같은 종목이 다른 탭에도 나오면 사본 표시(원자재 탭의 유가·구리 선물 등)
      out.push(Object.assign({}, it, { dupOf: it.id }));
    }
  }
  return orderedFor(state.tab, out);
}

/* ── v4.4.0 · 탭·종목 순서 자유 배치 ──────────────────────
   탭 순서는 ml.catorder.1, 카테고리별 종목 순서는 ml.order.1에 저장한다.
   저장된 순서에 없는 종목(새로 담은 관심종목·검색으로 추가한 종목)은
   관심목록은 맨 위, 그 밖의 탭은 맨 아래에 자연 순서대로 붙는다. */
const ORDER = {
  map: (() => { const v = LS.get(KEY.order, {}); return v && typeof v === 'object' ? v : {}; })(),
  cat: (() => {
    const ids = CATS.map(c => c.id);
    const saved = LS.get(KEY.catorder, null);
    if (!Array.isArray(saved)) return ids.slice();
    const out = saved.filter(x => ids.includes(x));
    for (const id of ids) if (!out.includes(id)) out.push(id);
    return out.length ? out : ids.slice();
  })(),
};
function catOf(id) { return CATS.find(c => c.id === id) || null; }
function catsOrdered() { return ORDER.cat.map(id => catOf(id)).filter(Boolean); }
function saveCatOrder() { LS.set(KEY.catorder, ORDER.cat); }
function moveCat(id, dir) {
  const i = ORDER.cat.indexOf(id), j = i + dir;
  if (i < 0 || j < 0 || j >= ORDER.cat.length) return false;
  ORDER.cat.splice(j, 0, ORDER.cat.splice(i, 1)[0]);
  saveCatOrder();
  return true;
}
function resetCatOrder() { ORDER.cat = CATS.map(c => c.id); saveCatOrder(); }
function orderOf(cat) { const v = ORDER.map[cat]; return Array.isArray(v) ? v.slice() : []; }
function saveOrder(cat, ids) {
  if (ids && ids.length) ORDER.map[cat] = ids.slice();
  else delete ORDER.map[cat];
  LS.set(KEY.order, ORDER.map);
}
function orderedFor(cat, arr) {
  const saved = orderOf(cat);
  if (!saved.length || !arr.length) return arr;
  const rank = new Map(saved.map((id, i) => [id, i]));
  const ids = arr.map(it => it.id);
  const listed = saved.filter(id => ids.includes(id));
  const rest = ids.filter(id => !rank.has(id));
  const out = cat === 'watch' ? rest.concat(listed) : listed.concat(rest);
  return out.map(id => arr.find(it => it.id === id)).filter(Boolean);
}
function moveItem(cat, id, dir) {
  const ids = displayOrder();
  const i = ids.indexOf(id), j = i + dir;
  if (i < 0 || j < 0 || j >= ids.length) return false;
  ids.splice(j, 0, ids.splice(i, 1)[0]);
  saveOrder(cat, ids);
  return true;
}
/* 화면에 실제로 보이는 순서 — 선물 탭은 지수·에너지·농산물·국채 4그룹으로 나뉘어 그려지므로
   그룹 순서대로 펼친 목록을 기준으로 옮겨야 ↑ ↓ 가 눈에 보이는 대로 동작한다. */
function displayOrder() {
  const items = visibleItems();
  if (state.tab !== 'fut') return items.map(it => it.id);
  const out = [];
  const grps = ['idx', 'eng', 'agr', 'rat'];
  for (const g of grps) out.push(...items.filter(it => (it.grp || 'idx') === g).map(it => it.id));
  out.push(...items.filter(it => !grps.includes(it.grp || 'idx')).map(it => it.id));
  return out;
}
function resetItemOrder(cat) { saveOrder(cat, null); }

function selectTab(id) {
  if (!catOf(id)) return;
  state.tab = id;
  if ((id === 'etf' || id === 'stk') && state.reorder) state.reorder = false;   // v4.8.27/29 · ETF·주식 탭은 정렬 칩으로 정렬한다
  setNav(id === 'watch' ? 'watch' : 'market');
  buildTabs();
  renderList();
  const on = $('#tabs') && $('#tabs').querySelector('.tab.on');
  if (on) on.scrollIntoView({ inline:'center', block:'nearest', behavior:'smooth' });
  updateTabsFade(); setTimeout(updateTabsFade, 320);
}
/* v4.12.10 · 모바일 탭 오른쪽 잘림 — 남은 스크롤 방향을 페이드로 알려 주고, 끝에 닿으면 페이드를 끈다 */
function updateTabsFade() {
  const el = $('#tabs');
  if (!el) return;
  const max = el.scrollWidth - el.clientWidth;
  const l = el.scrollLeft;
  el.classList.toggle('fade-l', max > 2 && l > 2);
  el.classList.toggle('fade-r', max > 2 && l < max - 2);
}
function buildTabs() {
  const el = $('#tabs');
  if (!el) return;
  el.innerHTML = catsOrdered().map(c =>
    `<button class="tab ${c.id === state.tab ? 'on' : ''}" data-tab="${c.id}" type="button">${c.icon} ${c.label}</button>`
  ).join('');
  el.onclick = (e) => {
    const b = e.target.closest('[data-tab]');
    if (!b) return;
    selectTab(b.dataset.tab);
  };
  if (!el._fadeBound) { el._fadeBound = true; el.addEventListener('scroll', updateTabsFade, { passive: true }); }
  requestAnimationFrame(updateTabsFade);
  setTimeout(updateTabsFade, 60);
}

/* ── 렌더: 목록 ───────────────────────────────────────── */
const rowsById = {};   // id → [row 요소 …]

function renderList() {
  const host = $('#list');
  for (const k of Object.keys(rowsById)) delete rowsById[k];
  /* v4.8.27 · 국내 ETF 탭 전용 뷰 — 정렬·분류 칩 + 검색 + 지표(NAV·3개월·거래대금·시총) 행 */
  if (state.tab === 'etf') {
    if (state.reorder) state.reorder = false;
    renderEtfList(host);
    syncOrderUI();
    return;
  }
  /* v4.8.29 · 🏢 주식 탭 전용 뷰 — 1단 국장/미장 · 2단 정렬 · 3단 분류 · 4단 검색 */
  if (state.tab === 'stk') {
    if (state.reorder) state.reorder = false;
    renderStkList(host);
    syncOrderUI();
    return;
  }
  const items = visibleItems();
  if (state.tab === 'coin') coinAll.drawn = coinRows().map(it => it.id).join(',');

  if (!items.length && state.tab !== 'coin') {
    host.innerHTML = `<div class="sempty">아직 관심종목이 없어요.<br><b>검색</b>에서 종목을 찾아 ⭐를 눌러 담아보세요.</div>`;
    syncOrderUI();
    return;
  }

  const groups = [];
  if (state.tab === 'watch') {
    groups.push({ title:'⭐ ' + watchTitle(), items });
  } else if (state.tab === 'fut') {
    // 선물 탭은 지수·에너지/금속·농산물·국채/통화로 나눠 보여준다
    const labels = { idx:'지수 선물', eng:'에너지 · 금속', agr:'농산물', rat:'국채 · 통화' };
    for (const g of ['idx', 'eng', 'agr', 'rat']) {
      const arr = items.filter(it => (it.grp || 'idx') === g);
      if (arr.length) groups.push({ title:`📈 ${labels[g]}`, items: arr });
    }
    const rest = items.filter(it => !['idx','eng','agr','rat'].includes(it.grp || 'idx'));
    if (rest.length) groups.push({ title:'📈 선물', items: rest });
  } else if (state.tab === 'coin') {
    /* v4.12.10 · 코인 헤더 — 선택한 정렬 기준 표시 + 검색/정렬 바 */
    groups.push({ title: coinSecTitleHtml(), raw: true, items });
  } else {
    const cat = catOf(state.tab) || { icon:'📊', label:'시장' };
    groups.push({ title:`${cat.icon} ${cat.label}`, items });
  }

  const reorder = !!state.reorder;
  let html = '';
  /* v4.5.0 · 시장 화면에서 바로 상단 탭 순서까지 바꾼다 */
  if (reorder) html += catBarHtml();
  if (state.tab === 'semi') html += dramPanelHtml();
  if (state.tab === 'coin') html += coinBarHtml();
  const helpOfSec = (t) => {
    if (state.tab === 'fut') return String(t).indexOf('지수 선물') >= 0 ? mlHelpBtn('futclose') : '';
    if (state.tab === 'idx') return mlHelpBtn('tabIdx');
    if (state.tab === 'stk') return mlHelpBtn('tabStk');
    if (state.tab === 'coin') return mlHelpBtn('tabCoin');
    if (state.tab === 'fx') return mlHelpBtn('tabFx');
    if (state.tab === 'semi') return mlHelpBtn('tabSemi');
    if (state.tab === 'cmd') return mlHelpBtn('tabRaw');
    if (state.tab === 'bond') return mlHelpBtn('bond');
    if (state.tab === 'watch') return mlHelpBtn('homeWatch');
    return '';
  };
  for (const g of groups) {
    html += `<div class="sec"><span>${g.raw ? g.title : g.title + helpOfSec(g.title)}</span><em>${g.items.length}</em></div>`;
    if (state.tab === 'coin') {
      html += `<div id="coinRows">${g.items.length ? g.items.map(it => rowHtml(it, reorder)).join('') : coinEmptyHtml()}</div>`;
    } else {
      html += g.items.map(it => rowHtml(it, reorder)).join('');
    }
  }
  html += `<div class="listfoot">국내는 네이버 금융(한국거래소), 해외는 CNBC, 코인은 업비트 기준이에요.<br>시세는 참고용이며 투자 판단의 책임은 본인에게 있습니다.</div>`;
  host.innerHTML = html;
  if (state.tab === 'semi') { bindDramRows(); loadDramSpot(); }
  if (state.tab === 'coin') bindCoinBar(host);

  /* 순서 편집 바 — 칩을 고르고 ◀ ▶ 로 옮기면 상단 탭·스와이프 순서가 같이 바뀐다 */
  const cb = $('#catBar', host);
  if (cb) cb.addEventListener('click', (e) => {
    const t = e.target && e.target.closest ? e.target.closest('[data-csel],[data-cstep],[data-creset]') : null;
    if (!t) return;
    e.preventDefault();
    if (t.hasAttribute('data-creset')) {
      resetCatOrder(); buildTabs(); renderList();
      toast(AI_TXT('탭 순서를 기본값으로 되돌렸어요'));
      return;
    }
    if (t.dataset.csel) { state.catSel = t.dataset.csel; renderList(); return; }
    const dir = Number(t.dataset.cstep) < 0 ? -1 : 1;
    if (moveCat(state.catSel, dir)) { buildTabs(); renderList(); }
  });

  $$('.row[data-id]', host).forEach(el => {
    const id = el.dataset.id;
    (rowsById[id] = rowsById[id] || []).push(el);
  });
  /* v4.12.10 · 행 클릭은 #list 부모의 위임 핸들러 하나로 처리(자동 갱신으로 행 DOM 이 바뀌어도 클릭 유실 0) */
  syncOrderUI();
  paint();
}

/* 순서 편집 바 상태 — 편집 중에만 안내·초기화 버튼을 보여준다 */
function syncOrderUI() {
  const btn = $('#orderToggle'), hint = $('#orderHint'), rst = $('#orderReset');
  const isEtf = state.tab === 'etf' || state.tab === 'stk';
  if (btn) {
    btn.hidden = isEtf;                       // v4.8.27 · ETF 탭은 정렬 칩으로 정렬한다
    btn.classList.toggle('on', !!state.reorder && !isEtf);
    btn.setAttribute('aria-pressed', state.reorder && !isEtf ? 'true' : 'false');
    btn.innerHTML = state.reorder ? '✓ <b>완료</b>' : '⇅ <b>순서 편집</b>';
  }
  if (hint) hint.hidden = !state.reorder || isEtf;
  if (rst) rst.hidden = !state.reorder || isEtf || !orderOf(state.tab).length;
}
function toggleReorder() {
  if (state.tab === 'etf') { toast('국내 ETF 탭은 위쪽 정렬 칩으로 순서를 바꿔요'); return; }
  if (state.tab === 'stk') { toast('주식 탭은 위쪽 정렬 칩으로 순서를 바꿔요'); return; }
  state.reorder = !state.reorder;
  renderList();
  if (state.reorder) toast(AI_TXT('종목 순서와 상단 탭 순서를 여기서 한 번에 바꿔보세요'));
}

/* v4.5.0 · 순서 편집 바 — 상단 카테고리 탭 순서(ml.catorder.1)를 시장 화면에서 바로 바꾼다.
   도구 탭의 '탭 순서' 카드와 같은 ORDER.cat 을 쓰므로 어느 쪽에서 바꿔도 똑같이 저장된다. */
function catBarHtml() {
  const list = catsOrdered();
  const sel = catOf(state.catSel) ? state.catSel : ((list[0] && list[0].id) || 'idx');
  state.catSel = sel;
  const i = list.findIndex(c => c.id === sel);
  return `<div class="catbar" id="catBar">
    <div class="cb-hd">
      <span class="cb-t">⇅ ${AI_TXT('상단 탭 순서')}</span>
      <em>${i + 1}/${list.length}</em>
      <button type="button" class="ghost tiny" data-creset="1">${AI_TXT('초기화')}</button>
    </div>
    <div class="cb-chips">${list.map(c => `<button type="button" class="cb-chip${c.id === sel ? ' on' : ''}" data-csel="${c.id}" aria-pressed="${c.id === sel ? 'true' : 'false'}">${c.icon} ${AI_TXT(c.label)}</button>`).join('')}</div>
    <div class="cb-acts">
      <button type="button" class="cb-mv" data-cstep="-1"${i <= 0 ? ' disabled' : ''} aria-label="${AI_TXT('왼쪽으로 옮기기')}">${mlSvg('chev-left', '', 15)}</button>
      <button type="button" class="cb-mv" data-cstep="1"${i >= list.length - 1 ? ' disabled' : ''} aria-label="${AI_TXT('오른쪽으로 옮기기')}">${mlSvg('chev-right', '', 15)}</button>
      <span class="cb-tip">${AI_TXT('탭을 고르고 ◀ ▶ 로 옮기면 위쪽 탭에 바로 저장돼요')}</span>
    </div>
  </div>`;
}

function rowHtml(it, reorder) {
  const q = state.quotes[it.id];
  const ch = changePair(it, q);
  const badge = it.cfd ? 'CFD' : (it.badge || 'ETC');   /* v4.12.10 · 인베스팅 CFD 종목은 CFD 배지 */
  const badgeCls = { KRX:'kr', US:'us', FUT:'fut', CFD:'fut', COIN:'coin', BOND:'bond', CMD:'cmd', FX:'kr', JP:'us', HK:'us', CN:'us', EU:'us', ETF:'etf', ETC:'' }[badge] || '';
  const isKrWon = it.mk === 'KR';
  const stateTag = isKrWon ? '' : '';
  const cm = cmOf(it);
  /* v4.12.15 · 목록 카드 2줄 다이어트 — CFD 카드의 긴 '인베스팅닷컴 CFD 기준 · HH:MM:SS' 노란 배지는 목록에서 빼고
     (상세 헤더·통계·차트 푸터·AI 컨텍스트·리포트에만 유지), [CFD] · US 500(코드) · 실시간(상태) 한 줄로 다른 선물 카드와 같은 높이를 맞춘다. 만기월은 원래 없음 */
  const cmHtml = (!it.cfd && (it.cat === 'fut' || badge === 'FUT'))
    ? `<span class="r-cm" title="${cm ? cm.title : ''}">${cm ? cm.label : ''}</span>` : '';
  const stHtml = `<span class="r-state ${marketState(it).cls}">${marketState(it).label}</span>`;
  const an = anomOf(it, q);
  const anHtml = `<span class="r-anom" data-anom="${it.id}" title="${an ? escAttr(anomWhy(an)) : ''}"${an ? '' : ' hidden'}>⚠ ${an ? escHtml(anomShort(an)) : '이상값'}</span>`;
  /* v4.12.15 · 목록 카드 제목은 1줄 고정 — CFD 4종은 listName(S&P500·나스닥100·다우·러셀2000, 배지 [CFD]와 중복이라 CFD 표기 생략)으로 짧게.
     정식 이름(S&P500 (US 500 · CFD) 등)은 상세 시트 헤더(nm)에 그대로 유지.
     긴 이름(예: 나스닥 100 (US TECH 100))은 괄호 앞에서 두 줄로 나뉘게 — 인베스팅 코드가 잘리지 않는다 */
  const nmTxt = nmList(it);
  const longName = nmTxt.length > 15;
  const nmHtml = longName ? nmTxt.replace(/\(/, '\u200b(') : nmTxt;
  const usdtRow = (it.cat === 'coin' && it.key !== 'USDT')
    ? `<span class="r-usdt" data-usdt="${escAttr(it.id)}"${okxQuoteOf(it) ? '' : ' hidden'}>${okxRowInner(it)}</span>` : '';
  /* v4.12.10 · 코인 시총순일 때만 시총 칩 표시(다른 정렬·기본 화면은 기존과 동일) */
  const capTxt = (it.cat === 'coin' && state.tab === 'coin' && coinView.sort === 'cap') ? coinCapTxt(it) : '';
  const capHtml = capTxt ? `<span class="r-cm r-cap">${escHtml(capTxt)}</span>` : '';
  const inner = `
    <div class="r-main">
      <div class="r-name${longName ? ' wrap' : ''}"><span>${nmHtml}</span></div>
      <div class="r-meta">
        <span class="badge ${badgeCls}">${badge}</span>
        <span class="r-tk">${it.tk}</span>
        ${cmHtml}
        ${capHtml}
        ${stHtml}
        ${anHtml}
      </div>
    </div>
    <div class="r-spark" data-spark="${it.id}"></div>
    <div class="r-price">
      <span class="px ${ch.cls}">${pricePlainHTML(it, q)}</span>
      <span class="chg ${ch.cls}"><i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}</span>
      ${usdtRow}
    </div>`;
  /* v4.4.0 · 순서 편집 모드에서는 <button> 안에 버튼을 넣을 수 없어(중첩 불가) 행을 div 로 그린다 */
  if (reorder) {
    return `<div class="row reordering" data-id="${it.id}" role="button" tabindex="0">
      <div class="ordcell">
        <button class="ordbtn" type="button" data-move="up" aria-label="위로 이동">${mlSvg('arrow-up', '', 14)}</button>
        <button class="ordbtn" type="button" data-move="down" aria-label="아래로 이동">${mlSvg('arrow-down', '', 14)}</button>
      </div>${inner}</div>`;
  }
  return `<button class="row" data-id="${it.id}" type="button">${inner}</button>`;
}
function pricePlainHTML(it, q) {
  if (!q || !isNum(q.p)) return '–';
  const pre = PRE[it.unit] || '', suf = SUF[it.unit] || '';
  return `${pre}${fmt(q.p, dpOf(it, q.p))}${suf ? `<em class="sfx">${suf}</em>` : ''}`;
}

function paint() {
  for (const id of Object.keys(rowsById)) {
    const it = itemById(id);
    const els = rowsById[id];
    if (!it || !els) continue;
    const q = state.quotes[id];
    const ch = changePair(it, q);
    const prevP = shownP[id];
    for (const el of els) {
      const px = el.querySelector('.px');
      const cg = el.querySelector('.chg');
      if (px) {
        px.innerHTML = pricePlainHTML(it, q);
        px.classList.remove('up', 'down', 'flat');
        px.classList.add(ch.cls);
        if (isNum(q && q.p) && isNum(prevP) && q.p !== prevP) flashEl(px, q.p > prevP ? 'up' : 'down');
      }
      if (cg) {
        cg.className = 'chg ' + ch.cls;
        cg.innerHTML = `<i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}`;
      }
      const sp = el.querySelector('[data-spark]');
      if (sp) {
        const vals = state.sparks[id];
        sp.innerHTML = (vals && vals.length > 2) ? sparkSvg(vals, ch.cls) : '';
      }
      const cmEl = el.querySelector('.r-cm:not(.r-cap)');
      if (cmEl) { const cm = cmOf(it); cmEl.textContent = cm ? cm.label : ''; cmEl.title = cm ? cm.title : ''; }
      const stEl = el.querySelector('.r-state');
      if (stEl) { const st = marketState(it); stEl.className = 'r-state ' + st.cls; stEl.textContent = st.label; }
      const anEl = el.querySelector('.r-anom');
      if (anEl) { const a = anomOf(it, q); anEl.hidden = !a; if (a) { anEl.textContent = '⚠ ' + anomShort(a); anEl.title = anomWhy(a); } }
      /* v4.10.4 · OKX USDT 보조 줄 — OKX 현물에 있는 코인만 표시 */
      const usEl = el.querySelector('.r-usdt');
      if (usEl) {
        const oq = okxQuoteOf(it);
        usEl.hidden = !oq;
        const sig = oq ? (oq.p + '|' + oq.pc) : '';
        if (usEl.getAttribute('data-ok') !== sig) { usEl.setAttribute('data-ok', sig); usEl.innerHTML = okxRowInner(it); }
      }
    }
    if (q && isNum(q.p)) shownP[id] = q.p;
  }
  if (state.tab === 'stk' && state.nav === 'market') {
    /* v4.8.29 · 주식 전용 뷰 — 미장은 정렬 순서가 바뀌면 다시 그리고(시총 도착 전), 아니면 가격만 제자리 갱신 */
    if (stkView.market === 'US') {
      const sig = usStkSorted().map((x) => x.id).join(',');
      if (sig !== stkUsOrderSig) stkPaintView(); else stkPaintQuotes();
    } else stkPaintQuotes();
  }
  if (state.nav === 'home') {
    paintHome();
    /* v4.8.20 · 시장 심리(공포·탐욕·VIX)를 홈으로 옮기면서 VIX 시세 갱신을 여기서 다시 그린다 */
    if (Date.now() - (SENT.renderAt || 0) > 2000) { SENT.renderAt = Date.now(); renderSentiment(); }
  }
  updateStatus();
  try { wsResyncTick(); } catch (_) {}
  if (heatState.open) heatTick();   /* v4.9.2 · 🗺️ 미장 히트맵 — 시세·시총이 갱신되면 타일 색·크기 다시 그리기(스로틀) */
  if (sheetOpen) { updateSheet(); maybeLiveTick(); }
}

let sparkSeq = 0;
function sparkSvg(vals, cls, w = 62, h = 28) {
  if (!vals || vals.length < 2) return '';
  const rawMin = Math.min(...vals), rawMax = Math.max(...vals);
  const pad = (rawMax - rawMin) * 0.14 || Math.abs(rawMax) * 0.002 || 1;
  const min = rawMin - pad, max = rawMax + pad;
  const span = (max - min) || 1;
  const step = w / (vals.length - 1);
  let d = '';
  for (let i = 0; i < vals.length; i++) {
    const x = i * step, y = h - 3 - ((vals[i] - min) / span) * (h - 6);
    d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
  }
  const col = cls === 'up' ? 'var(--up)' : cls === 'down' ? 'var(--down)' : 'var(--flat)';
  const gid = 'sg' + (++sparkSeq);
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">
    <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" style="stop-color:${col};stop-opacity:.22"/>
      <stop offset="1" style="stop-color:${col};stop-opacity:0"/>
    </linearGradient></defs>
    <path d="${d} L ${w} ${h} L 0 ${h} Z" fill="url(#${gid})"/>
    <path d="${d}" fill="none" stroke="${col}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>`;
}

/* ── 상태표시 ─────────────────────────────────────────── */
function updateStatus() {
  const dot = $('#statusDot'), txt = $('#statusText'), cd = $('#countdown');
  const late = state.lastOk ? (Date.now() - state.lastOk.getTime()) / 1000 : 999;
  if (!navigator.onLine) {
    dot.className = 'sdot err'; txt.textContent = '오프라인 · 저장된 시세를 보는 중';
  } else if (late < 12) {
    dot.className = 'sdot';
    txt.textContent = `${clockFmt.format(state.lastOk || new Date())} 갱신 · ${state.settings.refresh === 0 ? '수동 갱신' : '자동'}`;
  } else if (late < 70) {
    dot.className = 'sdot warn'; txt.textContent = '일부 시세 지연 · 다시 시도 중';
  } else {
    dot.className = 'sdot err'; txt.textContent = '연결이 느려요 · 재시도 중';
  }
  if (cd) {
    /* v4.10.5 · 카운트다운 — 자동은 `N초 후 갱신`, 수동은 `수동 모드` */
    if (state.settings.refresh === 0) cd.textContent = '수동 모드';
    else {
      const left = Math.max(0, Math.ceil((nextTickAt - Date.now()) / 1000));
      cd.textContent = `${left}초 후 갱신`;
    }
  }
  updateLiveChip();
}
/* ═════════ v4.11.4 · 🎉 정식 오픈 슬림 1줄 배너 — × 로 닫으면 localStorage(ml.openBannerClosed)에 영구 저장 ═════════ */
const OPEN_BANNER_KEY = 'ml.openBannerClosed';
function initOpenBanner() {
  const el = $('#openBanner'); if (!el) return;
  let closed = false;
  try { closed = localStorage.getItem(OPEN_BANNER_KEY) === '1'; } catch (_) {}
  if (closed) { el.hidden = true; return; }
  el.hidden = false;
  const x = $('#openBannerX');
  if (x && x.dataset.mlOpenBanner !== '1') {
    x.dataset.mlOpenBanner = '1';
    x.addEventListener('click', (e) => {
      e.preventDefault();
      try { localStorage.setItem(OPEN_BANNER_KEY, '1'); } catch (_) {}
      el.hidden = true;
      toast('정식 오픈 배너를 다시 보지 않아요');
    });
  }
}
/* v4.10.5 · 헤더 LIVE 칩 — WebSocket 연결(초록) / 연결 중·폴링 대체(금색) / 수동 모드(회색) */
function updateLiveChip() {
  const manual = state.settings.refresh === 0;
  const live = !manual && (wsHealthy() || okxWsHealthy());
  const cls = manual ? 'off' : live ? 'ws' : 'gold';
  const lc = $('#liveChip');
  if (lc) lc.className = 'live ' + cls;
  const cl = $('#coinLive');
  if (cl) cl.className = 'ws-live ' + cls;
}

/* ── 상세 시트 ────────────────────────────────────────── */
let sheetOpen = false;
let sheetId = null;

function openSheet(id) {
  const it = itemById(id);
  if (!it) return;
  if (land.on) exitLandscape();
  sheetId = id;
  CH.item = it; CH.range = savedRange(); CH.candles = []; CH.prev = null; CH.view = null; CH.busy = false;
  CH.coinCur = 'KRW';                 /* v4.10.4 · 코인 상세는 항상 KRW → USDT 탭으로 전환 */
  CH.futSess = '';                    /* v4.8.23 · 선물 세션 토글 — 기본은 지금 세션 자동 */
  drawLoad(it);                       // v4.6.0 · 종목별로 저장한 그림(ml.drawings.1) 복원
  CH.hover = null; CH.pinned = false; CH.pinIdx = null; CH.lineOnly = false; CH.reason = '';
  CH.unitMs = 0; CH.bucketMode = 'tz';
  sheetShown.id = id; sheetShown.p = NaN;
  AI.res = null; AI.itemId = id; AI.at = 0;
  sheetOpen = true;   /* v4.8.27 · buildSheet 끝의 updateSheet 가 시세·지표를 바로 채우도록 먼저 켜 둔다 */
  buildSheet(it);
  $('#backdrop').hidden = false;
  $('#sheet').hidden = false;
  requestAnimationFrame(() => {
    $('#backdrop').classList.add('on');
    $('#sheet').classList.add('open');
  });
  document.body.style.overflow = 'hidden';
  syncPcDetail();   /* v4.9.0 · PC 넓은 화면에서 시장 목록에서 열면 오른쪽 도킹(마스터-디테일) */
  loadChart(it, CH.range);
}
/* 마지막으로 고른 차트 주기 (기본: 일봉) */
function savedRange() {
  const r = LS.get('ml.tf', 'D');
  return (TF_KEYS.concat(TF_BIG).includes(r)) ? r : 'D';
}
function setRange(range) {
  CH.range = range;
  /* v4.9.6 · 해외 추정가 시트(ovref)의 주기는 국내 차트 기본 주기(ml.tf)를 덮어쓰지 않는다 */
  if (CH.item && CH.item.cat === 'ovref') LS.set('ml.ov.tf', range);
  else LS.set('ml.tf', range);
  syncTfUI();
  if (CH.item) loadChart(CH.item, range);
}
function syncTfUI() {
  const sel = $('#tfSel');
  if (sel) sel.value = isIntra(CH.range) ? CH.range : '';
  $$('#periods button').forEach(b => b.classList.toggle('on', b.dataset.r === CH.range));
  syncFutSessUI();
}
/* v4.8.23 · 코스피200 선물 가격 차트 세션 토글(주간 08:45~15:45 / 야간 18:00~06:00 / 전체) */
function futSessActive() {
  if (CH.futSess) return CH.futSess;
  return futSessionNow().s === 'night' ? 'night' : 'day';
}
function syncFutSessUI() {
  const box = $('#chartSess');
  if (!box) return;
  const it = CH.item;
  const show = !!(it && it.id === 'kospi200f' && isIntra(CH.range));
  box.hidden = !show;
  const act = futSessActive();
  box.querySelectorAll('[data-fs]').forEach((b) => b.classList.toggle('on', b.dataset.fs === act));
}
function closeSheet() {
  if (land.on) exitLandscape();
  sheetOpen = false; sheetId = null;
  CH.pointers.clear(); CH.drag = null; CH.pinch = null; CH.hover = null; CH.pinned = false; CH.pinIdx = null;
  $('#sheet').classList.remove('open');
  $('#backdrop').classList.remove('on');
  document.body.style.overflow = '';
  document.body.classList.remove('pc-detail');   /* v4.9.0 · PC 도킹 상세 해제 */
  setTimeout(() => {
    if (!sheetOpen) { $('#sheet').hidden = true; $('#backdrop').hidden = true; }
  }, 320);
}

/* ══════════════════════════════════════════════════════════════
   v4.9.2 · 🗺️ 미장 시총별 섹터 히트맵 (Finviz 스타일 Squarified Treemap)
   · app.js · styles.css · index.html · sw.js 만으로 동작 — 새 워커 엔드포인트 없음
   · 타일 면적 = 시가총액(state.quotes[id].mktcap 실시간, 아직 없으면 기준 시총)
   · 색 = 등락률 — 미국식(상승 초록·하락 빨강) ↔ 한국식(상승 빨강·하락 파랑) 토글
   · 글씨(티커·한글명·등락률)는 타일 면적에 비례해 자동 스케일 · 작은 타일은 깔끔히 클리핑
   · 타일 클릭/탭 → 기존 상세 차트 시트(openSheet)
   ══════════════════════════════════════════════════════════════ */
const HEAT_SECTORS = [
  { id:'big',      label:'빅테크·소프트웨어', items:['aapl','msft','googl','meta','amzn','orcl','crm','adbe','nflx','pltr'] },
  { id:'semi',     label:'반도체·AI',         items:['nvda','avgo','amd','mu','tsm','qcom','txn','intc','asml','arm'] },
  { id:'finance',  label:'금융',              items:['brkb','jpm','v','ma','bac','gs'] },
  { id:'health',   label:'헬스케어',          items:['lly','unh','jnj','abbv','mrk'] },
  { id:'consumer', label:'소비재·자동차',     items:['tsla','wmt','cost','hd','mcd','ko','pep','nke'] },
  { id:'energy',   label:'에너지·산업',       items:['xom','cvx','cat','ge','ba'] },
];
/* 기준 시가총액(달러) — CNBC 실시간 mktcap 도착 전 타일 면적 비율용(2026-12 기준) */
const HEAT_BASE_CAP = {
  aapl:4.826e12, msft:3.319e12, googl:3.333e12, meta:1.855e12, amzn:2.844e12, orcl:375.258e9, crm:126.723e9, adbe:79.177e9, nflx:250.691e9, pltr:490.333e9,
  nvda:3.24e12, avgo:1.834e12, amd:812.86e9, mu:988.10e9, tsm:1.81e12, qcom:176.229e9, txn:262.435e9, intc:298.587e9, asml:538.57e9, arm:201.518e9,
  brkb:1.234e12, jpm:805.553e9, v:795.166e9, ma:571.16e9, bac:320.308e9, gs:236.92e9,
  lly:1.222e12, unh:314.45e9, jnj:609.049e9, abbv:503.755e9, mrk:336.457e9,
  tsla:1.536e12, wmt:962.965e9, cost:457.375e9, hd:331.478e9, mcd:198.389e9, ko:400.765e9, pep:189.292e9, nke:48.005e9,
  xom:621.551e9, cvx:390.647e9, cat:260.49e9, ge:344.669e9, ba:122.354e9,
};
const HEAT_IDS = HEAT_SECTORS.reduce((a, s) => a.concat(s.items), []);
const HEAT_KEY = 'ml.heat.col';
const heatState = { open:false, col:(LS.get(HEAT_KEY, 'us') === 'kr' ? 'kr' : 'us'), sig:'', lastPaint:0, resizeT:0, pressAt:0 };

function heatCapOf(id) {
  const q = state.quotes[id] || {};
  return (isNum(q.mktcap) && q.mktcap > 0) ? q.mktcap : (HEAT_BASE_CAP[id] || 1e9);
}
function heatPctOf(id) { const q = state.quotes[id] || {}; return isNum(q.pc) ? q.pc : NaN; }
/* 등락률 → 타일 색 등급: flat / up0·up1·up2 / dn0·dn1·dn2 */
function heatDirCls(p) {
  if (!isNum(p) || Math.abs(p) < 0.03) return 'flat';
  const a = Math.abs(p);
  const lv = a >= 2.5 ? 2 : a >= 0.8 ? 1 : 0;
  return (p > 0 ? 'up' : 'dn') + lv;
}
/* Squarified Treemap (Bruls et al.) — items:[{key,value,...}] → [{…,x,y,w,h}] */
function heatSquarify(items, x, y, w, h) {
  const out = [];
  const arr = items.filter((d) => d.value > 0).sort((a, b) => b.value - a.value);
  if (!arr.length || w <= 0 || h <= 0) return out;
  const totalV = arr.reduce((s, d) => s + d.value, 0);
  const scale = (w * h) / totalV;
  const worstOf = (sum, maxV, minV, side) => {
    const t = (sum * scale) / side;
    return (t * t) / (maxV * scale) > (minV * scale) / (t * t) ? (t * t) / (maxV * scale) : (minV * scale) / (t * t);
  };
  let px = x, py = y, pw = w, ph = h, i = 0;
  while (i < arr.length) {
    const side = Math.min(pw, ph);
    let row = [], rowSum = 0;
    while (i < arr.length) {
      const v = arr[i].value, nsum = rowSum + v;
      const cur = row.length ? worstOf(rowSum, row[0].value, row[row.length - 1].value, side) : Infinity;
      const nxt = worstOf(nsum, row[0] ? row[0].value : v, v, side);
      if (!row.length || nxt <= cur) { row.push(arr[i]); rowSum = nsum; i++; } else break;
    }
    const rowArea = rowSum * scale;
    if (pw >= ph) {
      const stripW = ph > 0 ? rowArea / ph : 0;
      let cy = py;
      for (const d of row) {
        const dh = ph * (d.value / rowSum);
        out.push(Object.assign({ key: d.key, m: d.m }, { x: px, y: cy, w: stripW, h: dh }));
        cy += dh;
      }
      px += stripW; pw -= stripW;
    } else {
      const stripH = pw > 0 ? rowArea / pw : 0;
      let cx = px;
      for (const d of row) {
        const dw = pw * (d.value / rowSum);
        out.push(Object.assign({ key: d.key, m: d.m }, { x: cx, y: py, w: dw, h: stripH }));
        cx += dw;
      }
      py += stripH; ph -= stripH;
    }
  }
  return out;
}
function heatTileHtml(m, x, y, w, h, narrow) {
  const it = m.it || itemById(m.id) || {};
  const q = m.q || {};
  const pc = m.pc;
  const cls = heatDirCls(pc);
  const tk = String(it.tk || it.key || it.id || '').toUpperCase();
  const name = nm(it) || it.ko || '';
  const pctTxt = isNum(pc) ? (pc > 0 ? '+' : '') + pc.toFixed(2) + '%' : '–';
  const pad = (w < 46 || h < 30) ? 1 : (narrow ? 2 : 3);
  const iw = Math.max(2, w - pad * 2), ih = Math.max(2, h - pad * 2);
  /* 시총 크기(=타일 면적) 비례 글씨 — 티커 > 한글명 > 등락률
     · 글자가 타일 밖으로 반쯤 잘리지 않도록 실제 글자폭(0.70em)으로 맞춘다
     · 너무 작아 7.4px 미만이면 티커도 생략하고 깔끔한 색 타일만 남긴다 */
  let fs = Math.sqrt(w * h) * (narrow ? 0.165 : 0.16);
  const fitW = iw / (0.70 * Math.max(2, tk.length));
  const fitH = ih / 1.16;
  fs = Math.min(fs, 44, fitW, fitH);
  fs = Math.max(fs, 7.5);
  fs = Math.min(fs, fitW, fitH);
  const showTk = fs >= 7.4;
  let nf = Math.max(8, Math.min(15, fs * 0.44));
  let pf = Math.max(8.5, Math.min(22, fs * 0.58));
  /* 등락률은 글자폭(0.74em)에 맞춰 줄이고, 7.5px 미만이면 생략 */
  const pctW = pctTxt.length * 0.74;
  if (pf > (iw - 2) / pctW) pf = (iw - 2) / pctW;
  const showPct = showTk && pf >= 7.5 && ih >= fs + pf + 1;
  const showName = showPct && ih >= fs + nf + pf + 6 && iw >= name.length * nf * 0.96 + 2;
  const priceTxt = isNum(q.p) ? '$' + fmt(q.p, 2) : '–';
  const tip = `${name} ${tk} · ${priceTxt} · ${pctTxt} · 시총 ${fmtUsdBig(m.cap)}`;
  return `<button type="button" class="ht-tile ${cls}" data-id="${escAttr(m.id)}" style="left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;width:${Math.max(1, w).toFixed(1)}px;height:${Math.max(1, h).toFixed(1)}px;padding:${pad}px" title="${escAttr(tip)}" aria-label="${escAttr(tip)}">`
    + (showTk ? `<span class="ht-tk" style="font-size:${fs.toFixed(1)}px">${escHtml(tk)}</span>` : '')
    + (showName ? `<span class="ht-nm" style="font-size:${nf.toFixed(1)}px">${escHtml(name)}</span>` : '')
    + (showPct ? `<span class="ht-pc" style="font-size:${pf.toFixed(1)}px">${pctTxt}</span>` : '')
    + `</button>`;
}
function heatSig() {
  let s = '';
  for (const id of HEAT_IDS) {
    const q = state.quotes[id];
    if (!q) { s += id + ':-;'; continue; }
    s += id + ':' + (isNum(q.pc) ? q.pc.toFixed(2) : '-') + ':' + (isNum(q.mktcap) ? Math.round(q.mktcap / 1e9) : '-') + ';';
  }
  return s;
}
function heatRender() {
  const board = $('#heatBoard');
  if (!board) return;
  const W = board.clientWidth, H = board.clientHeight;
  if (W < 60 || H < 60) return;
  const narrow = W < 720;
  const SH = narrow ? 17 : 23;    // 섹터 헤더 높이
  const SP = narrow ? 2 : 3;      // 섹터 상자 안쪽 여백
  const secs = HEAT_SECTORS.map((s) => {
    const members = s.items.map((id) => {
      const it = itemById(id) || { id, tk: id.toUpperCase(), ko: id };
      const q = state.quotes[id] || {};
      return { id, it, q, cap: heatCapOf(id), pc: heatPctOf(id) };
    });
    let capSum = 0, wp = 0, wn = 0;
    for (const m of members) { capSum += m.cap; if (isNum(m.pc)) { wp += m.pc * m.cap; wn += m.cap; } }
    return Object.assign({}, s, { members, value: capSum, avg: wn > 0 ? wp / wn : NaN });
  });
  const boxes = heatSquarify(secs.map((s) => ({ key: s.id, value: s.value })), 0, 0, W, H);
  const byKey = {};
  for (const b of boxes) byKey[b.key] = b;
  let html = '';
  for (const s of secs) {
    const b = byKey[s.id];
    if (!b) continue;
    const innerW = Math.max(0, b.w - SP * 2);
    const innerH = Math.max(0, b.h - SH - SP * 2);
    const avgCls = heatDirCls(s.avg);
    const avgTxt = isNum(s.avg) ? (s.avg > 0 ? '+' : '') + s.avg.toFixed(2) + '%' : '–';
    let tiles = '';
    if (innerW > 8 && innerH > 8) {
      const tb = heatSquarify(s.members.map((m) => ({ key: m.id, value: m.cap, m })), 0, 0, innerW, innerH);
      for (const t of tb) tiles += heatTileHtml(t.m, t.x, t.y, t.w, t.h, narrow);
    }
    const showAvg = b.w >= (narrow ? 100 : 132) && innerH > 12;
    html += `<div class="ht-sector${narrow ? ' sm' : ''}" data-sec="${escAttr(s.id)}" style="left:${b.x.toFixed(1)}px;top:${b.y.toFixed(1)}px;width:${b.w.toFixed(1)}px;height:${b.h.toFixed(1)}px">`
      + `<div class="ht-sh" style="height:${SH}px;padding:0 ${SP + 2}px"><b>${escHtml(s.label)}</b>${showAvg ? `<em class="${avgCls}">${avgTxt}</em>` : ''}</div>`
      + `<div class="ht-tiles" style="left:${SP}px;top:${SH}px;right:${SP}px;bottom:${SP}px">${tiles}</div>`
      + `</div>`;
  }
  board.innerHTML = html;
  const tm = $('#heatTime');
  if (tm) tm.textContent = 'CNBC · ' + clockFmt.format(new Date()) + ' 갱신';
  heatState.sig = heatSig();
  heatState.lastPaint = Date.now();
}
function heatTick() {
  if (!heatState.open) return;
  const now = Date.now();
  if (now - heatState.lastPaint < 700) return;
  if (now - (heatState.pressAt || 0) < 700) return;   /* 손가락/마우스로 타일을 누는 중에는 다시 그리지 않는다(탭 유실 방지) */
  if (heatSig() === heatState.sig) return;
  heatRender();
}
function syncHeatSeg() {
  $$('#heatColorSeg [data-heatcol]').forEach((b) => {
    const on = b.dataset.heatcol === heatState.col;
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}
function setHeatCol(col) {
  heatState.col = col === 'kr' ? 'kr' : 'us';
  LS.set(HEAT_KEY, heatState.col);
  const m = $('#heatModal');
  if (m) m.dataset.heatcol = heatState.col;
  syncHeatSeg();
}
function openHeat() {
  const m = $('#heatModal'), back = $('#heatBack');
  if (!m || !back) return;
  if (land.on) exitLandscape();
  heatState.open = true;
  m.dataset.heatcol = heatState.col;
  syncHeatSeg();
  back.hidden = false; m.hidden = false;
  requestAnimationFrame(() => {
    back.classList.add('on');
    heatRender();
    requestAnimationFrame(() => { if (heatState.open) heatRender(); });
  });
  document.body.style.overflow = 'hidden';
  updateScrollTop();
  try { loadCnbc().catch(() => {}); } catch (_) {}   /* 대표 44종 시세·시총 즉시 요청 */
}
function closeHeat() {
  if (!heatState.open) return;
  heatState.open = false;
  const m = $('#heatModal'), back = $('#heatBack');
  if (m) m.hidden = true;
  if (back) { back.classList.remove('on'); back.hidden = true; }
  document.body.style.overflow = '';
  updateScrollTop();
}
function bindHeat() {
  const m = $('#heatModal');
  if (!m) return;
  const x = $('#heatClose'); if (x) x.onclick = closeHeat;
  const back = $('#heatBack'); if (back) back.onclick = closeHeat;
  const seg = $('#heatColorSeg');
  if (seg) seg.onclick = (e) => {
    const b = e.target && e.target.closest ? e.target.closest('[data-heatcol]') : null;
    if (b) setHeatCol(b.dataset.heatcol);
  };
  const homeBtn = $('#homeHeatBtn');
  if (homeBtn) homeBtn.onclick = (e) => { if (e && e.stopPropagation) e.stopPropagation(); openHeat(); };
  const board = $('#heatBoard');
  if (board) {
    board.addEventListener('pointerdown', () => { heatState.pressAt = Date.now(); }, true);
    board.addEventListener('click', (e) => {
      const t = e.target && e.target.closest ? e.target.closest('.ht-tile') : null;
      if (!t) return;
      const id = t.dataset.id;
      closeHeat();
      if (id) openSheet(id);
    });
  }
  window.addEventListener('keydown', (e) => { if (e.key === 'Escape' && heatState.open) closeHeat(); });
  const relayout = () => {
    if (!heatState.open) return;
    clearTimeout(heatState.resizeT);
    heatState.resizeT = setTimeout(() => { if (heatState.open) heatRender(); }, 90);
  };
  window.addEventListener('resize', relayout);
  window.addEventListener('orientationchange', relayout);
}

/* ── v4.9.0 · PC 마스터-디테일 도킹 ──────────────────────────────
   넓은 PC 화면(>=1280px)에서 시장 목록·관심목록에서 종목을 열면 모달 대신
   오른쪽에 상세 패널(차트·수급)을 도킹하고, 왼쪽에는 종목 목록을 그대로 남긴다.
   (홈 등 다른 화면에서 열면 styles.css 의 1080px 중앙 대형 패널로 뜬다) */
const PC_SPLIT_MQ = '(min-width:1280px)';
function syncPcDetail() {
  const split = !!(sheetOpen && window.matchMedia && window.matchMedia(PC_SPLIT_MQ).matches
    && (state.nav === 'market' || state.nav === 'watch'));
  document.body.classList.toggle('pc-detail', split);
}

/* ── v4.8.28 · 네이버 종토방 바로가기 ─────────────────────
   · 국내 주식·국내 ETF(src nstk · 6자리 종목코드) → 모바일 네이버 국내주식 토론방
   · 미국 주요 종목 → 네이버 해외주식 토론방(티커 교환 코드가 확인된 종목만)
   · 지수·환율·코인·원자재·채권·선물 등은 매핑이 확실치 않으니 버튼을 아예 띄우지 않는다 */
const JONGTO_US = {
  MU:'MU.O', ASML:'ASML.O', NVDA:'NVDA.O', AAPL:'AAPL.O', MSFT:'MSFT.O', AMZN:'AMZN.O',
  GOOGL:'GOOGL.O', META:'META.O', TSLA:'TSLA.O', TSM:'TSM', AVGO:'AVGO.O', AMD:'AMD.O',

  /* v4.8.29 · 추가 미국주식 55종 — 네이버 월드스톡 페이지에서 코드 확인된 종목만 */
  CRM:'CRM', ADBE:'ADBE.O', IBM:'IBM', NOW:'NOW', PLTR:'PLTR.O', ARM:'ARM.O', INTC:'INTC.O', QCOM:'QCOM.O',
  TXN:'TXN.O', AMAT:'AMAT.O', LRCX:'LRCX.O', KLAC:'KLAC.O', ADI:'ADI.O', MRVL:'MRVL.O', NXPI:'NXPI.O',
  MPWR:'MPWR.O', JPM:'JPM', BAC:'BAC', WFC:'WFC', C:'C', GS:'GS', MS:'MS', V:'V', MA:'MA', AXP:'AXP',
  PYPL:'PYPL.O', LLY:'LLY', JNJ:'JNJ', UNH:'UNH', PFE:'PFE', MRK:'MRK', TMO:'TMO', AMGN:'AMGN.O',
  GILD:'GILD.O', COST:'COST.O', WMT:'WMT.O', HD:'HD', MCD:'MCD', NKE:'NKE', SBUX:'SBUX.O', PG:'PG', KO:'KO',
  PEP:'PEP.O', DIS:'DIS', NFLX:'NFLX.O', XOM:'XOM', CVX:'CVX', COP:'COP', CAT:'CAT', BA:'BA', GE:'GE',
  HON:'HON.O', RTX:'RTX', LMT:'LMT', UPS:'UPS',
};
function jongtoUrl(it) {
  if (!it) return '';
  const code = String(it.tk || it.key || '').trim();
  const key = String(it.key || it.tk || '').trim();
  if (it.src === 'nstk') {
    const c = /^[0-9A-Z]{6}$/i.test(code) ? code : key;
    if (/^[0-9A-Z]{6}$/i.test(c)) return 'https://m.stock.naver.com/domestic/stock/' + c + '/discussion';
  }
  if (it.mk === 'US' && it.cat === 'stk') {
    const tk = code.toUpperCase();
    if (JONGTO_US[tk]) return 'https://m.stock.naver.com/worldstock/stock/' + JONGTO_US[tk] + '/discussion';
    /* 검색으로 추가한 미국 주식 — 거래소 배지가 나스닥/NYSE 계열로 확인될 때만 */
    if (it.src === 'ysym' && it.custom) {
      const ex = String(it.badge || '').toUpperCase();
      if (/^(NMS|NGM|NCM|NAS|NASDAQ)$/.test(ex)) return 'https://m.stock.naver.com/worldstock/stock/' + tk + '.O/discussion';
      if (/^(NYQ|NYS|NYSE)$/.test(ex)) return 'https://m.stock.naver.com/worldstock/stock/' + tk + '.N/discussion';
    }
  }
  return '';
}
function jongtoBtnHtml(it) {
  const url = jongtoUrl(it);
  if (!url) return '';
  const label = (window.ML && ML.t) ? ML.t('종토방') : '종토방';
  return `<button class="jongtobtn" id="jongtoBtn" type="button" data-url="${url}" aria-label="네이버 ${label} 열기" title="네이버 ${label}">` +
    `<span class="jongto-n" aria-hidden="true">N</span><span class="jongto-tx">${label}</span></button>`;
}

function buildSheet(it) {
  const q = state.quotes[it.id] || {};
  const inWatch = state.watch.includes(it.id);
  const st = marketState(it);
  const badge = it.cfd ? 'CFD' : (it.badge || 'ETC');   /* v4.12.10 · CFD 종목은 CFD 배지 */
  const badgeCls = { KRX:'kr', US:'us', FUT:'fut', CFD:'fut', COIN:'coin', BOND:'bond', CMD:'cmd', FX:'kr', ETF:'etf' }[badge] || '';
  /* v4.12.10 · CFD 상세 헤더 — '인베스팅닷컴 CFD 기준 · HH:MM:SS' 출처·기준 시각 명시 */
  const dSubHtml = it.cfd
    ? `<span data-i18n-skip>${escHtml(it.short || it.tk)}</span> · <span class="d-cfd" id="dCfd">${escHtml(cfdSrcTxt(q))}</span>`
    : `${it.tk}${it.en && it.en !== it.tk ? ' · ' + it.en : ''}${it.custom ? ' · 검색으로 추가' : ''}`;
  $('#sheetScroll').innerHTML = `
    <div class="d-head">
      <div class="d-title">
        <div class="d-name"><span class="d-nm">${nm(it)}</span> <span class="badge ${badgeCls}">${badge}</span></div>
        <div class="d-sub">${dSubHtml}</div>
        ${nmDesc(it) ? `<p class="d-desc">${nmDesc(it)}</p>` : ''}
      </div>
      <div class="d-acts">
        ${jongtoBtnHtml(it)}
        <button class="starbtn ${inWatch ? 'on' : ''}" id="starBtn" type="button" aria-label="관심종목 ${inWatch ? '빼기' : '담기'}">
          <svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 4.6l2.3 4.7 5.2.75-3.75 3.65.9 5.15L12 16.4l-4.65 2.45.9-5.15L4.5 10.05l5.2-.75z" fill="${inWatch ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>
        </button>
        <button class="closebtn" id="sheetClose" type="button" aria-label="닫기">
          ${mlSvg('close', '', 18)}
        </button>
      </div>
    </div>
    <!-- v4.9.0 · 모바일에서는 display:contents(기존과 100% 동일) · PC에서는 좌(차트)/우(지표·AI·수급) 2단 -->
    <div class="d-cols">
    <div class="d-col d-col-l">
    ${it.cat === 'coin' ? `<div class="curtabs" id="curTabs" role="group" aria-label="통화 전환">
      <button type="button" data-cur="KRW" class="on" aria-pressed="true">KRW</button>
      <button type="button" data-cur="USDT" aria-pressed="false">USDT</button>
    </div>` : ''}
    <div class="d-price" id="dPrice"></div>
    <div class="dayrange" id="dRange"></div>

    <div class="chartcard">
      <div class="chart-top">
        <div class="tfsel">
          <select id="tfSel" aria-label="분봉 주기">
            <option value="">분봉</option>
            ${TF_KEYS.map(k => `<option value="${k}"${CH.range === k ? ' selected' : ''}>${tfLabel(k)}</option>`).join('')}
          </select>
        </div>
        <div class="bigtf" id="periods" role="group" aria-label="봉 주기">
          ${TF_BIG.map(k => `<button type="button" data-r="${k}" class="${CH.range === k ? 'on' : ''}">${window.ML ? ML.tfShort(k) : TF[k].label.replace('봉', '')}</button>`).join('')}
        </div>
        <button type="button" id="chartCap" class="chartcap-first" data-cap="chart" aria-label="차트 캡처" title="차트 캡처">${mlSvg('cam', '', 18)}</button>
        <button type="button" id="chartPort" class="cfull chartfs-top" aria-label="세로 전체화면" title="세로로 크게 보기">${mlSvg('full', '', 18)}</button>
        <div class="ctype" id="chartType" role="group" aria-label="차트 형식">
          <button type="button" data-ct="candle">봉</button>
          <button type="button" data-ct="line">선</button>
          <button type="button" id="drawBtn" class="cfull cdraw" aria-label="차트에 그리기" aria-pressed="false" title="차트에 그리기">${mlSvg('pencil', '', 16)}</button>
          <button type="button" id="chartLand" class="cfull" aria-label="가로 회전 전체화면" title="가로로 돌려 보기">${mlSvg('rotate', '', 16)}</button>
        </div>
      </div>
      <div class="chart-sess" id="chartSess" hidden role="group" aria-label="선물 세션">
        <button type="button" data-fs="day">주간 <em>08:45~15:45</em></button>
        <button type="button" data-fs="night">야간 <em>18:00~06:00</em></button>
        <button type="button" data-fs="all">전체</button>
      </div>
      <div class="chart-ind" id="chartInd" role="group" aria-label="보조지표">
        <button type="button" data-ind="vol" class="${CH.ind.vol ? 'on' : ''}">거래량</button>
        <button type="button" data-ind="ma" class="${CH.ind.ma ? 'on' : ''}">이평선</button>
        <button type="button" data-ind="bb" class="${CH.ind.bb ? 'on' : ''}">볼린저</button>
        <button type="button" data-ind="rsi" class="${CH.ind.rsi ? 'on' : ''}">RSI</button>
        <button type="button" data-ind="macd" class="${CH.ind.macd ? 'on' : ''}">MACD</button>
        <button type="button" data-ind="profile" class="${CH.ind.profile ? 'on' : ''}">매물대</button>
      </div>
      <div class="chart-draw" id="chartDraw" hidden role="group" aria-label="그리기 도구">
        <button type="button" data-dt="trend">추세선</button>
        <button type="button" data-dt="hline">수평선</button>
        <button type="button" data-dt="vline">수직선</button>
        <button type="button" data-dt="quarters">4등분선</button>
        <button type="button" data-dt="fib">피보나치</button>
        <button type="button" data-dt="del" id="drawDelSel" class="dw-act" disabled>선택 삭제</button>
        <button type="button" data-dt="undo" class="dw-act">되돌리기</button>
        <button type="button" data-dt="clear" class="dw-act">전체 삭제</button>
      </div>
      <div class="chart-legend" id="chartLegend"></div>
      <div class="chart-indlegend" id="indLegend"></div>
      <div class="chart-note" id="chartNote" hidden></div>
      <div class="chart" id="chartWrap">
        <canvas id="chartCanvas" aria-label="가격 차트"></canvas>
        <button type="button" id="chartResetFab" class="chart-reset" aria-label="차트 초기화" title="차트를 기본 상태로 되돌리기" hidden>초기화</button>
        <div class="chart-tip" id="chartTip" hidden></div>
        <div class="chart-empty" id="chartMsg" hidden></div>
      </div>
      <div class="chart-foot"><span id="chartSrc">불러오는 중…</span><span id="chartRange"></span></div>
    </div>
    </div><!-- /d-col-l -->
    <div class="d-col d-col-r">

    <div class="aicard" id="aiCard">
      <button class="aibtn" id="aiRun" type="button">
        <span class="ai-ico" aria-hidden="true">🤖</span>
        <span class="ai-tx"><b>AI 종합 분석</b><small>높을수록 유리 · 4개 항목 · 누를 때만 계산</small></span>
        <span class="ai-go" aria-hidden="true">›</span>
      </button>
      <div class="aiout" id="aiOut" hidden></div>
    </div>

    <div id="dTrend"></div>

    <div class="stats" id="dStats"></div>
    <div id="dExtra"></div>
    <p class="d-note" id="dNote"></p>
    </div><!-- /d-col-r -->
    </div><!-- /d-cols -->
  `;

  $('#sheetClose').onclick = closeSheet;
  $('#starBtn').onclick = () => toggleWatch(it.id);
  /* v4.10.4 · [KRW | USDT] 통화 전환 탭 */
  const curBox = $('#curTabs');
  if (curBox) curBox.onclick = (e) => {
    const b = e.target && e.target.closest ? e.target.closest('[data-cur]') : null;
    if (b) setCoinCur(b.dataset.cur);
  };
  const jb = $('#jongtoBtn');
  if (jb) jb.onclick = () => { const u = jb.dataset.url; if (u) window.open(u, '_blank', 'noopener'); };
  /* v4.9.6 · 차트카드 공통 바인딩은 bindChartCard() 로 추출 — 해외 추정가 시트(ovref)와 같은 코드를 쓴다 */
  bindChartCard();
  const aiRun = $('#aiRun');
  if (aiRun) aiRun.onclick = () => runAiAnalysis();
  const aiOut = $('#aiOut');
  if (aiOut) aiOut.addEventListener('click', (e) => {
    const b = e.target && e.target.closest ? e.target.closest('#aiShare') : null;
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    doAiShare();
  });
  updateSheet();
  if (it.src === 'nstk') loadStockTrend(it);            // v4.7.1 · 개인·외국인·기관 매매동향
  else if (it.id === 'kospi200f') loadFutTrend(it);      // v4.7.1 · 코스피200 선물 오늘의 매매동향
}

/* v4.9.6 · 상세 시트 차트카드 공통 바인딩 — 국내 종목 시트(buildSheet)와 해외 추정가 시트(buildOvSheet)가 함께 쓴다.
   주기·보조지표·그리기 도구·봉/선·전체화면·초기화 버튼을 하나하나 연결하고 차트 포인터 이벤트를 붙인다. */
function bindChartCard() {
  const tfSel = $('#tfSel');
  if (tfSel) tfSel.onchange = () => { if (tfSel.value) setRange(tfSel.value); };
  const sbox = $('#chartSess');
  if (sbox) sbox.onclick = (e) => {
    const b = e.target.closest('[data-fs]'); if (!b) return;
    const want = b.dataset.fs;
    /* 이미 표시 중인 세션(자동 선택 포함)를 다시 누르면 그대로 둔다 */
    if (futSessActive() === want) return;
    CH.futSess = want;
    syncFutSessUI();
    if (CH.item) loadChart(CH.item, CH.range);
  };
  const per = $('#periods');
  if (per) per.onclick = (e) => {
    const b = e.target.closest('[data-r]');
    if (!b) return;
    setRange(b.dataset.r);
  };
  const indBar = $('#chartInd');
  if (indBar) indBar.onclick = (e) => {
    const b = e.target.closest('[data-ind]');
    if (!b) return;
    const k = b.dataset.ind;
    CH.ind[k] = !CH.ind[k];
    LS.set('ml.ind.1', CH.ind);
    b.classList.toggle('on', !!CH.ind[k]);
    syncChartHeight();
    updateChartLegend(); scheduleDraw();
  };
  /* v4.6.0 · 그리기 도구 모음 접기/펼치기 + 도구 선택 */
  const drawBtn = $('#drawBtn');
  if (drawBtn) drawBtn.onclick = () => {
    const row = $('#chartDraw'); if (!row) return;
    row.hidden = !row.hidden;
    if (row.hidden) drawToolOff(); else { syncDrawUI(); }
  };
  const drawRow = $('#chartDraw');
  if (drawRow) drawRow.onclick = (e) => {
    const b = e.target.closest('[data-dt]');
    if (!b) return;
    const k = b.dataset.dt;
    if (k === 'undo') { drawUndo(); return; }
    if (k === 'clear') { drawClearAll(); return; }
    if (k === 'del') { drawDeleteSel(); return; }
    drawToolSet(k);
  };
  const cp = $('#chartPort');
  if (cp) cp.onclick = () => { if (land.on && land.mode === 'port') closeChartFull(); else openChartFull('port'); };
  const cl = $('#chartLand');
  if (cl) cl.onclick = () => { if (land.on && land.mode === 'land') closeChartFull(); else openChartFull('land'); };
  const ct = $('#chartType');
  if (ct) ct.onclick = (e) => {
    const b = e.target.closest('[data-ct]');
    if (!b) return;
    if (b.dataset.ct === 'candle' && CH.lineOnly) { toast(CH.reason || '이 종목은 선차트만 지원해요'); return; }
    const cur = state.settings.chartType === 'line' ? 'line' : 'candle';
    if (cur !== b.dataset.ct) { state.settings.chartType = b.dataset.ct; LS.set(KEY.set, state.settings); }
    updateChartTypeUI(); updateChartLegend(); scheduleDraw();
  };
  const rf = $('#chartResetFab');
  if (rf) rf.onclick = () => resetView();
  bindChartEvents();
  updateChartTypeUI();
  updateChartLegend();
  syncDrawUI();
  syncFutSessUI();
}

function updateSheet() {
  const it = CH.item;
  if (!it || !sheetOpen) return;
  /* v4.9.6 · 해외 추정가 시트(ovref)는 국내 시트 대신 자기 헤더를 그린다 */
  if (it.cat === 'ovref') { ovSheetPaintHeader(); return; }
  /* v4.10.4 · 코인 상세 [KRW | USDT] — USDT 선택 시 OKX 현물 시세·등락률로 그린다 */
  const usdtOn = coinUsdtOn(it);
  const q = usdtOn ? (okxQuoteOf(it) || {}) : (state.quotes[it.id] || {});
  const st = marketState(it);
  const ch = changePair(it, q);

  const priceEl = $('#dPrice');
  const anNow = anomOf(it, q);
  if (priceEl) {
    const cur = it.unit === 'KRW' ? '원' : it.unit === 'PCT' ? '%' : isCentUnit(it.unit) ? SUF[it.unit] : it.unit.startsWith('USD') ? '달러' : '';
    const chip = `<span class="d-chip ${ch.cls}">${ch.abs}${ch.pct ? `<em style="font-weight:750;opacity:.8">${ch.pct}</em>` : ''}</span>`;
    priceEl.innerHTML = usdtOn ? `
      <div class="d-px-row">
        <b class="d-px ${ch.cls}">${isNum(q.p) ? '$' + fmt(q.p, usdtDp(q.p)) : '–'}</b>
        <span class="d-cur">USDT</span>
      </div>
      <div class="d-chg">
        ${chip}
        <span class="d-state open"><i></i>OKX 현물</span>
      </div>` : `
      <div class="d-px-row">
        <b class="d-px ${ch.cls}">${isNum(q.p) ? (PRE[it.unit] || '') + fmt(q.p, dpOf(it, q.p)) : '–'}</b>
        <span class="d-cur">${cur}</span>
      </div>
      <div class="d-chg">
        ${chip}
        <span class="d-state ${st.cls}" title="${escAttr(futSessTip(it, q))}"><i></i>${st.label}${(futSessOf(q) === 'night_close' && q.lastTradeAt) ? ' · ' + futTmTxt(q.lastTradeAt) : ''}</span>
      </div>${anNow ? anomWarnHtml(it, q) : ''}`;
    const dpEl = priceEl.querySelector('.d-px');
    if (dpEl && isNum(q.p)) {
      if (sheetShown.id === it.id && isNum(sheetShown.p) && q.p !== sheetShown.p) flashEl(dpEl, q.p > sheetShown.p ? 'up' : 'down');
      sheetShown.id = it.id; sheetShown.p = q.p;
    }
  }

  const rangeEl = $('#dRange');  if (rangeEl) {
    const hi = q.high, lo = q.low;
    if (isNum(hi) && isNum(lo) && hi > lo && isNum(q.p)) {
      const p = Math.min(100, Math.max(0, ((q.p - lo) / (hi - lo)) * 100));
      rangeEl.innerHTML = `
        <div class="dr-top"><span>저가 ${usdtOn ? usdtTxt(lo) : pricePlain(it, lo)}</span><span>고가 ${usdtOn ? usdtTxt(hi) : pricePlain(it, hi)}</span></div>
        <div class="dr-bar"><span class="dr-dot" style="left:${p.toFixed(1)}%"></span></div>`;
    } else rangeEl.innerHTML = '';
  }

  const dCfd = $('#dCfd');
  if (dCfd && it.cfd) dCfd.textContent = cfdSrcTxt(q);
  const stEl = $('#dStats');
  if (stEl) {
    const cells = [];
    const add = (k, v) => cells.push(`<div class="stat"><div class="k">${k}</div><div class="v">${v}</div></div>`);
    if (usdtOn) {
      add('전일 종가 (09:00)', isNum(q.prev) ? usdtTxt(q.prev) : '–');
      add('전일 대비', isNum(q.c) ? (q.c > 0 ? '+' : q.c < 0 ? '-' : '') + '$' + fmt(Math.abs(q.c), usdtDp(q.c)) : '–');
      add('고가 (24h)', isNum(q.high) ? usdtTxt(q.high) : '–');
      add('저가 (24h)', isNum(q.low) ? usdtTxt(q.low) : '–');
      if (isNum(q.vol)) add('거래량 (24h)', fmtVol(q.vol) + ' ' + okxSymOf(it));
      if (isNum(q.volCcy)) add('거래대금 (24h)', fmtVol(q.volCcy) + ' USDT');
      add('출처', 'OKX 현물');
      add('갱신', q.ts ? mdhm(q.ts) : '–');
    } else {
    if (it.unit === 'PCT') {
      add('전일 종가', isNum(q.prev) ? fmt(q.prev, 3) + '%' : '–');
      add('전일 대비', isNum(q.c) ? `${q.c > 0 ? '+' : ''}${(q.c * 100).toFixed(1)}bp` : '–');
    } else {
      add(futSessOf(q) === 'night_close' ? '주간장 마감 (기준)' : '전일 종가', isNum(q.prev) ? pricePlain(it, q.prev) : '–');
      add('전일 대비', isNum(q.c) ? signedPrice(it, q.c) : '–');
      if (futSessOf(q) === 'night_close') add('야간장 마감', q.lastTradeAt ? futTmTxt(q.lastTradeAt) : '–');
    }
    const nxl = nxtLive(it);
    if (nxl) {
      // KRX 정규장 종가 ↔ NXT 프리·애프터 현재가를 나란히 비교
      const kc = krxCloseOf(it);
      const dif = (isNum(kc) && isNum(nxl.p)) ? nxl.p - kc : NaN;
      if (isNum(kc)) add('KRX 정규장 종가', pricePlain(it, kc));
      const difTxt = (isNum(dif) && dif !== 0)
        ? ` <em class="nxt-diff ${dirOf(dif)}">${dif > 0 ? '+' : '-'}${fmt(Math.abs(dif), dpOf(it, nxl.p))}</em>` : '';
      add(nxl.sess === 'pre' ? 'NXT 프리 현재가' : 'NXT 애프터 현재가', isNum(nxl.p) ? pricePlain(it, nxl.p) + difTxt : '–');
      if (isNum(nxl.vol) && nxl.vol > 0) add(nxl.sess === 'pre' ? 'NXT 프리 거래량' : 'NXT 애프터 거래량', fmtVol(nxl.vol));
    }
    if (isNum(q.open)) add('시가', pricePlain(it, q.open));
    add('고가', isNum(q.high) ? pricePlain(it, q.high) : '–');
    add('저가', isNum(q.low) ? pricePlain(it, q.low) : '–');
    if (isNum(q.vol)) add('거래량', fmtVol(q.vol));
    if (it.cat === 'etf' && etfAll.meta[it.id]) {
      const m = etfAll.meta[it.id];
      if (isNum(m.nav)) add('NAV', fmt(m.nav, m.nav >= 100 ? 0 : 2));
      if (isNum(m.r3m)) add('3개월 수익률', (m.r3m > 0 ? '+' : '') + m.r3m.toFixed(2) + '%');
      if (m.valText) add('거래대금', m.valText);
      if (m.capText) add('시총', m.capText);
      if (ETF_TAB_NAME[m.tab]) add('분류', ETF_TAB_NAME[m.tab]);
    }
    if (it.cfd) {
      /* v4.12.10 · CFD — 계약·만기 없음. 인베스팅닷컴 CFD 기준 + 기준 시각(초) */
      add('기준', CFD_TXT());
      add('출처', q.src ? AI_TXT(q.src) : '–');
      add('갱신', q.ts ? hmsKst(q.ts) : '–');
    } else {
      if (q.contract && (it.cat === 'fut' || it.badge === 'FUT')) add('계약', q.contract);
      if (it.id === 'gold' || it.id === 'silver') add('기준', '현물 ' + it.tk);
      if (q.expiry) add('만기', String(q.expiry).replace(/-/g, '.'));
      if (isNum(q.w52h)) add('52주 최고', pricePlain(it, q.w52h));
      if (isNum(q.w52l)) add('52주 최저', pricePlain(it, q.w52l));
      add('출처', q.src ? AI_TXT(q.src) : '–');
      add('갱신', q.ts ? mdhm(q.ts) : (state.lastOk ? mdhm(state.lastOk.getTime()) : '–'));
    }
    }
    stEl.innerHTML = cells.join('');
  }

  const extra = $('#dExtra');
  if (extra) {
    const bits = [];
    if (it.id === 'gold' || it.id === 'silver') {
      const fx = state.quotes.usdkrw?.p;
      if (fx && isNum(q.p)) {
        const perG = (q.p * fx) / 31.1034768;
        bits.push(`<div class="kimp"><span class="k">1g 환산 <b>${fmt(perG, 0)}원</b></span><span class="k">1돈(3.75g) <b>${fmt(perG * 3.75, 0)}원</b></span></div>`);
      }
    }
    if (it.cat === 'coin') {
      if (usdtOn) {
        const krwQ = state.quotes[it.id];
        if (krwQ && isNum(krwQ.p)) bits.push(`<div class="kimp"><span class="k">업비트 원화 <b>${pricePlain(it, krwQ.p)}</b></span><span class="k">OKX USDT <b>${usdtTxt(q.p)}</b></span></div>`);
      } else {
        const usd = state.usd[it.id];
        const fx = state.quotes.usdkrw?.p;
        if (usd && isNum(usd.p) && fx && isNum(q.p)) {
          const kimp = (q.p / (usd.p * fx) - 1) * 100;
          bits.push(`<div class="kimp"><span class="k">김치프리미엄 <b class="${dirOf(kimp)}">${pctText(kimp)}</b></span><span class="k">달러 환산 <b>$${fmt(usd.p, 2)}</b></span></div>`);
        }
      }
    }
    extra.innerHTML = bits.join('');
  }

  const note = $('#dNote');
  if (note) {
    const parts = [];
    if (it.id === 'gold' || it.id === 'silver') parts.push('<b>금·은은 국제 현물(XAU/USD·XAG/USD, $/oz) 기준</b>이고 등락률·전일가·차트까지 모두 같은 현물 시세로 보여줘요.');
    if (it.cat === 'coin') {
      if (usdtOn) parts.push(`USDT 시세·차트는 <b>OKX 현물(${okxSymOf(it)}-USDT)</b> 기준이고 등락률은 09:00 KST(UTC 0시) 시세 대비예요.`);
      else parts.push('코인 원화 시세는 업비트 기준(전일 종가 09:00 KST), 김치프리미엄은 코인베이스 달러 × 원/달러로 계산해요.');
    }
    if (nxtLive(it)) parts.push('프리·애프터 시세는 <b>넥스트레이드(NXT)</b> 기준이고, 정규장 종가는 <b>한국거래소(KRX)</b> 기준이에요.');
    if (it.src === 'nstk' || it.src === 'nidx') parts.push('국내 시세는 네이버 금융(한국거래소 기준)에서 받아와요.');
    if (it.cat === 'etf') parts.push('ETF 시세·NAV·3개월 수익률·거래대금·시총은 네이버 금융 기준이고, 차트는 ETF 실제 거래 OHLC 봉이에요.');
    if (it.src === 'cnbc' && it.cat !== 'fut') parts.push('해외 시세는 CNBC Quote 기준이며, 장 마감 뒤에는 마지막 거래가가 표시돼요.');
    if (it.src === 'cf_kis') parts.push('국내선물 시세는 <b>한국투자증권 KIS OpenAPI</b>를 Cloudflare Worker로 중계해 받아와요. 만기가 지난 월물은 건너뛰고 최근월물을 스스로 골라요.'
      + (futSessOf(q) === 'night_close' ? ' 지금은 <b>야간장 마감</b> 후라 직전 야간장 마지막 거래(06:00) 종가를 보여주고, 등락률은 직전 <b>주간장 마감가</b> 대비예요.'
        : futSessOf(q) === 'day_close' ? ' 지금은 주간 정규장이 끝나 <b>주간장 마감가</b>를 보여줘요(야간장 18:00~06:00).'
        : (q && q.night ? ' 지금은 <b>야간선물</b> 시간대라 야간 체결가를 보여줘요(주간장은 08:45~15:45).' : '')));
    if (it.src === 'cf_kis_os') parts.push('항셍 선물은 <b>한국투자증권 KIS 해외선물 시세</b> 기준이에요. 이 종목은 KIS가 OHLC 차트를 제공하지 않아 시세만 보여줘요.');
    if (it.cfd) parts.push('미국 지수 CFD는 인베스팅닷컴 CFD 기준(현물지수 기반 파생)이고, 차트도 인베스팅닷컴 CFD 봉이에요. CME 실물 선물(ES·NQ)과 값이 달라요.');
    else if (it.cat === 'fut' && it.src !== 'cf_kis' && it.src !== 'cf_kis_os') parts.push('선물은 CNBC·Yahoo 최근월물 기준이고, 차트는 같은 심볼의 실제 OHLC 봉이에요. 목록의 1월물·3월물 배지는 실제 계약월이에요.');
    if (isCentUnit(it.unit)) parts.push(`농산물 선물은 달러가 아닌 센트(¢) 호가예요. 이 종목은 ${SUF[it.unit]}(${it.unit === 'USDxbu' ? '부셸당 센트' : '파운드당 센트'}) 기준이에요.`);
    if (it.unit === 'PCT') parts.push('금리는 %로 표시하고, 등락은 bp(1bp=0.01%p)로 보여줘요.');
    if (it.cat === 'coin') {
      if (usdtOn) parts.push('위쪽 <b>[KRW | USDT]</b> 탭으로 업비트 원화 시세와 전환할 수 있어요.');
      else parts.push('코인 시세·차트 마지막 봉은 업비트 WebSocket 체결가로 실시간 갱신되고, USDT 보조 시세는 OKX WebSocket으로 갱신돼요.');
    }
    if (CH.item && CH.item.id === it.id && CH.src) parts.push(`차트는 ${CH.src} OHLC 기준이에요.`);
    if (anNow) parts.push('⚠️ ' + anomWhy(anNow) + ' — 시세가 비정상으로 보여 참고만 해 주세요.');
    parts.push('시세는 참고용이며 투자 판단의 책임은 본인에게 있어요.');
    /* 문장마다 따로 그린다 — 다국어 번역이 문장 단위로 정확히 걸리게(이어 붙이면 일부만 번역된다) */
    note.innerHTML = parts.map(t => `<span class="dn">${t}</span>`).join('');
  }
  if (land.on) { updateFsHead(); scheduleDraw(); }
}

function toggleWatch(id) {
  const i = state.watch.indexOf(id);
  if (i >= 0) state.watch.splice(i, 1);
  else state.watch.unshift(id);
  LS.set(KEY.watch, state.watch);
  if (etfAll.reg[id]) etfPersistWatch();   // v4.8.27 · ⭐ 담은 ETF 정의 저장
  if (krAll.reg[id]) krPersistWatch();     // v4.8.29 · ⭐ 담은 국내 주식 정의 저장
  const star = $('#starBtn');
  if (star) {
    star.classList.toggle('on', state.watch.includes(id));
    star.querySelector('path').setAttribute('fill', state.watch.includes(id) ? 'currentColor' : 'none');
  }
  syncWatchLabels();
  if (state.tab === 'watch' || state.nav !== 'market') { /* 목록은 아래에서 다시 */ }
  renderList();
  toast(state.watch.includes(id) ? '관심종목에 담았어요 ⭐' : '관심종목에서 뺐어요');
}

/* ── 차트 v4: 봉차트/선차트 · 줌/팬/크로스헤어 · 실시간 마지막 봉 ── */
/* ── 차트 주기 ────────────────────────────────────────────
   분봉 1·3·5·15·30·60·120·240  +  일·주·월·년
   모든 봉은 실제 OHLC(거래소·공급자 원본)를 쓰고, 없는 주기는 하위 봉을 시간 경계에 맞춰 병합한다. */
const TF = {
  '1m':   { label:'1분',   kind:'min', unit:60000 },
  '3m':   { label:'3분',   kind:'min', unit:180000 },
  '5m':   { label:'5분',   kind:'min', unit:300000 },
  '15m':  { label:'15분',  kind:'min', unit:900000 },
  '30m':  { label:'30분',  kind:'min', unit:1800000 },
  '60m':  { label:'60분',  kind:'min', unit:3600000 },
  '120m': { label:'120분', kind:'min', unit:7200000 },
  '240m': { label:'240분', kind:'min', unit:14400000 },
  'D':    { label:'일봉',  kind:'day',   unit:86400000 },
  'W':    { label:'주봉',  kind:'week',  unit:7 * 86400000 },
  'MO':   { label:'월봉',  kind:'month', unit:0 },
  'Y':    { label:'년봉',  kind:'year',  unit:0 },
};
const TF_KEYS = ['1m','3m','5m','15m','30m','60m','120m','240m'];
const TF_BIG = ['D','W','MO','Y'];
const tfMeta = (r) => TF[r] || TF.D;
const isIntra = (r) => tfMeta(r).kind === 'min';
const isShort = (r) => ['min', 'day'].includes(tfMeta(r).kind);
const tfLabel = (r) => (window.ML ? ML.tfLabel(r) : tfMeta(r).label);

const CH = {
  range: (TF_KEYS.concat(TF_BIG).includes(LS.get('ml.tf', 'D')) ? LS.get('ml.tf', 'D') : 'D'),
  ind: Object.assign({ vol:false, ma:false, bb:false, rsi:false, macd:false, profile:false }, LS.get('ml.ind.1', {}) || {}),
  candles: [], prev: null, item: null, busy: false, cache: new Map(),
  lineOnly: false, reason: '', src: '', unitMs: 0, bucketMode: 'tz', view: null, follow: true,
  hover: null, pinned: false, pointers: new Map(), drag: null, pinch: null,
  raf: 0, reqId: 0, lastTap: 0, geo: null, colors: null, colorsKey: '',
  /* v4.6.0 · 일반 차트 그리기 — 도구·임시 점·종목별 그림 저장소(ml.drawings.1) */
  drawings: LS.get('ml.drawings.1', {}) || {}, drawList: [], drawTool: '', drawPts: [], drawPrev: null,
  drawing: false, drawPtr: 0, drawStart: null, drawItemId: '',
  /* v4.7.0 · 그린 도형 선택·이동 — drawSel(선택 인덱스)·drawDrag(끌고 있는 핸들/몸통) */
  drawSel: null, drawDrag: null, drawHadP1: false,
  /* v4.10.4 · 코인 상세 통화 전환 — 'KRW'(업비트 원화) | 'USDT'(OKX 현물 테더) */
  coinCur: 'KRW',
};

/* 월·년 경계 (거래소 시간대 기준) */
function monthStartTz(ts, it) { const p = tzParts(ts, dailyTzOf(it)); return msKst(p.y, p.m, 1); }
function yearStartTz(ts, it) { const p = tzParts(ts, dailyTzOf(it)); return msKst(p.y, 1, 1); }

/* 하위 봉 → 상위 봉 병합 (시가=첫봉, 고가=max, 저가=min, 종가=마지막봉, 거래량=합) */
function aggTo(candles, target, it, mode) {
  const map = new Map();
  for (const c of candles) {
    let b;
    if (target === 'MO') b = monthStartTz(c.t, it);
    else if (target === 'Y') b = yearStartTz(c.t, it);
    else b = bucketStart(c.t, target, it, mode);
    const cur = map.get(b);
    if (!cur) map.set(b, { t:b, o:c.o, h:c.h, l:c.l, c:c.c, v:isNum(c.v) ? c.v : 0 });
    else {
      cur.h = Math.max(cur.h, c.h);
      cur.l = Math.min(cur.l, c.l);
      cur.c = c.c;
      cur.v = (cur.v || 0) + (isNum(c.v) ? c.v : 0);
    }
  }
  return Array.from(map.values()).sort((a, b) => a.t - b.t);
}

/* 이동평균·볼린저밴드 (종가 기준) */
function smaOf(vals, n) {
  const out = new Array(vals.length).fill(NaN);
  let sum = 0, cnt = 0;
  for (let i = 0; i < vals.length; i++) {
    const v = vals[i];
    if (isNum(v)) { sum += v; cnt++; }
    if (i >= n) { const o = vals[i - n]; if (isNum(o)) { sum -= o; cnt--; } }
    if (i >= n - 1 && cnt === n) out[i] = sum / n;
  }
  return out;
}
function bollOf(vals, n = 20, k = 2) {
  const mid = smaOf(vals, n);
  const up = new Array(vals.length).fill(NaN);
  const lo = new Array(vals.length).fill(NaN);
  for (let i = n - 1; i < vals.length; i++) {
    if (!isNum(mid[i])) continue;
    let s = 0;
    for (let j = i - n + 1; j <= i; j++) s += Math.pow((isNum(vals[j]) ? vals[j] : mid[i]) - mid[i], 2);
    const sd = Math.sqrt(s / n);
    up[i] = mid[i] + k * sd; lo[i] = mid[i] - k * sd;
  }
  return { mid, up, lo };
}

/* RSI(14, Wilder) — 종가 상승폭·하락폭을 14기간 지수평활 */
function rsiOf(vals, n = 14) {
  const out = new Array(vals.length).fill(NaN);
  if (!vals || vals.length <= n) return out;
  let g = 0, l = 0;
  for (let i = 1; i <= n; i++) {
    const d = vals[i] - vals[i - 1];
    if (!isNum(d)) continue;
    if (d >= 0) g += d; else l -= d;
  }
  let ag = g / n, al = l / n;
  const val = (ag, al) => al === 0 ? (ag === 0 ? 50 : 100) : 100 - 100 / (1 + ag / al);
  out[n] = val(ag, al);
  for (let i = n + 1; i < vals.length; i++) {
    const d = vals[i] - vals[i - 1];
    if (isNum(d)) {
      ag = (ag * (n - 1) + (d > 0 ? d : 0)) / n;
      al = (al * (n - 1) + (d < 0 ? -d : 0)) / n;
    }
    out[i] = val(ag, al);
  }
  return out;
}
/* EMA — 첫 n개는 단순평균으로 시드, 이후 지수평활 */
function emaOf(vals, n) {
  const out = new Array(vals.length).fill(NaN);
  const k = 2 / (n + 1);
  let sum = 0, cnt = 0, prev = NaN;
  for (let i = 0; i < vals.length; i++) {
    const v = vals[i];
    if (!isNum(v)) continue;
    if (!isNum(prev)) {
      sum += v; cnt++;
      if (cnt === n) { prev = sum / n; out[i] = prev; }
    } else {
      prev = v * k + prev * (1 - k);
      out[i] = prev;
    }
  }
  return out;
}
/* MACD(12, 26, 9) — MACD선 = EMA12 − EMA26, Signal = MACD선의 EMA9, 히스토그램 = MACD − Signal */
function macdOf(vals, fast = 12, slow = 26, sigN = 9) {
  const eF = emaOf(vals, fast), eS = emaOf(vals, slow);
  const line = new Array(vals.length).fill(NaN);
  for (let i = 0; i < vals.length; i++) if (isNum(eF[i]) && isNum(eS[i])) line[i] = eF[i] - eS[i];
  const sig = new Array(vals.length).fill(NaN);
  const k = 2 / (sigN + 1);
  let sum = 0, cnt = 0, prev = NaN;
  for (let i = 0; i < vals.length; i++) {
    const v = line[i];
    if (!isNum(v)) continue;
    if (!isNum(prev)) {
      sum += v; cnt++;
      if (cnt === sigN) { prev = sum / sigN; sig[i] = prev; }
    } else { prev = v * k + prev * (1 - k); sig[i] = prev; }
  }
  const hist = new Array(vals.length).fill(NaN);
  for (let i = 0; i < vals.length; i++) if (isNum(line[i]) && isNum(sig[i])) hist[i] = line[i] - sig[i];
  return { line, sig, hist };
}

/* 보조지표 값 계산 (차트 그리기와 범례가 같은 값을 쓰도록 한 곳에서) */
function indSeries() {
  const cs = CH.candles || [];
  const closes = cs.map(c => c.c);
  const out = { closes };
  if (CH.ind.ma) out.ma = { 5: smaOf(closes, 5), 20: smaOf(closes, 20), 60: smaOf(closes, 60) };
  if (CH.ind.bb) out.bb = bollOf(closes, 20, 2);
  if (CH.ind.rsi) out.rsi = rsiOf(closes, 14);
  if (CH.ind.macd) out.macd = macdOf(closes, 12, 26, 9);
  out.hasVol = cs.some(c => isNum(c.v) && c.v > 0);
  return out;
}
const sheetShown = { id: null, p: NaN };
const shownP = {};

function flashEl(el, dir) {
  if (!el) return;
  const cls = dir === 'up' ? 'fl-up' : 'fl-down';
  const other = dir === 'up' ? 'fl-down' : 'fl-up';
  el.classList.remove(other, cls);
  void el.offsetWidth;
  el.classList.add(cls);
  clearTimeout(el._flT);
  el._flT = setTimeout(() => el.classList.remove(cls), 480);   /* v4.10.5 · 0.45초 미세 플래시 */
}
let paintRaf = 0;
function queuePaint() {
  if (paintRaf) return;
  paintRaf = requestAnimationFrame(() => { paintRaf = 0; paint(); });
}

/* 인메모리 LRU 차트 캐시 — 디스크(localStorage)에 아무것도 쓰지 않는다. 최대 25개 · TTL 45초 */
const CH_CACHE_MAX = 25;
const CH_CACHE_TTL = 45000;
function cacheTouch(k) {
  const v = CH.cache.get(k);
  if (!v) return null;
  CH.cache.delete(k); CH.cache.set(k, v);
  return v;
}
const cacheGet = (k) => { const v = cacheTouch(k); return v && Date.now() < v.exp ? v.data : null; };
function chartCachePeek(k) {
  const v = cacheTouch(k);
  return v ? { data: v.data, stale: !(Date.now() < v.exp), age: Date.now() - v.at } : null;
}
function cachePut(k, data, ttl) {
  CH.cache.delete(k);
  CH.cache.set(k, { data, exp: Date.now() + (ttl || CH_CACHE_TTL), at: Date.now() });
  while (CH.cache.size > CH_CACHE_MAX) CH.cache.delete(CH.cache.keys().next().value);
}

function chartDp(it, v) {
  if (!it) return 2;
  if (it.cat === 'coin') {
    /* v4.10.4 · USDT 차트 — $47,191.2 처럼 테더 기준 소수 자리 */
    if (coinUsdtOn(it) && isNum(v)) return usdtDp(v);
    return dpOf(it, v);
  }
  return it.dp;
}
function chartPrefix(it) { return coinUsdtOn(it) ? '$' : ''; }
function chartPrice(it, v) { return isNum(v) ? chartPrefix(it) + fmt(v, chartDp(it, v)) + centMark(it) : '–'; }
function vnum(v) { return num(v); }
function effectiveType() {
  if (CH.lineOnly) return 'line';
  return state.settings.chartType === 'line' ? 'line' : 'candle';
}

/* 시간 버킷: 실시간 마지막 봉의 시각 정렬 (KST 기준 분봉, 거래소 날짜 기준 일봉, 월요일 시작 주봉) */
const tzDateFmt = {};
function tzParts(ms, tz) {
  let f = tzDateFmt[tz];
  if (!f) f = tzDateFmt[tz] = new Intl.DateTimeFormat('en-US', { timeZone: tz, year:'numeric', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', hour12:false });
  const o = {};
  for (const p of f.formatToParts(new Date(ms))) o[p.type] = p.value;
  return { y:+o.year, m:+o.month, d:+o.day, hh:(+o.hour) % 24, mi:+o.minute };
}
function dateKeyTz(ms, tz) {
  const p = tzParts(ms, tz || 'UTC');
  return `${p.y}${String(p.m).padStart(2,'0')}${String(p.d).padStart(2,'0')}`;
}
function dailyTzOf(it) {
  if (!it) return 'America/New_York';
  /* v4.9.6 · 해외 추정가 캔들(OKX·Gate)은 09:00 KST(00:00 UTC) 일봉 경계 → KST 날짜 */
  if (it.src === 'ovref' || it.cat === 'ovref') return 'Asia/Seoul';
  if (it.src === 'coin' || it.src === 'nstk' || it.src === 'nidx') return 'Asia/Seoul';
  if (it.mk === 'KR') return 'Asia/Seoul';
  if (it.mk === 'JP') return 'Asia/Tokyo';
  if (it.mk === 'HK') return 'Asia/Hong_Kong';
  if (it.mk === 'TW') return 'Asia/Taipei';
  if (it.mk === 'CN') return 'Asia/Shanghai';
  if (it.mk === 'EU') return 'Europe/London';
  return 'America/New_York';
}
function bucketStart(ts, unitMs, it, mode) {
  if (!unitMs) return ts;
  const m = mode || ((it && it.src === 'coin') ? 'upbit' : 'tz');
  if (m === 'upbit') {
    // 업비트 캔들: 분봉·240분봉 모두 UTC 기준 정렬(09:00 KST = 00:00 UTC), 일봉 00:00 UTC(09:00 KST), 주봉 월요일 00:00 UTC
    if (unitMs === 7 * 86400e3) {
      const day = Math.floor(ts / 86400e3);
      const dow = new Date(day * 86400e3).getUTCDay(); // 0=일
      const back = (dow + 6) % 7;
      return (day - back) * 86400e3;
    }
    if (unitMs >= 86400e3) return Math.floor(ts / 86400e3) * 86400e3;
    return Math.floor(ts / unitMs) * unitMs;
  }
  if (m === 'kst') {
    // 업비트·네이버: 일봉 09:00 KST, 그 밖의 분봉·4시간봉은 UTC 정렬
    if (unitMs === 7 * 86400e3) {
      const p = tzParts(ts, 'Asia/Seoul');
      const dayStart = msKst(p.y, p.m, p.d);
      const dow = new Date(dayStart + 9 * 3600e3).getUTCDay();
      const back = (dow + 6) % 7;
      return dayStart - back * 86400e3;
    }
    if (unitMs >= 86400e3) {
      const p = tzParts(ts, 'Asia/Seoul');
      return msKst(p.y, p.m, p.d);
    }
    const kst = ts + 9 * 3600e3;
    return Math.floor(kst / unitMs) * unitMs - 9 * 3600e3;
  }
  // 'tz' (CNBC·교차환율·Yahoo): 일봉은 거래소 날짜, 분봉은 UTC 정렬(시차가 모두 정시 단위)
  if (unitMs >= 86400e3) {
    const p = tzParts(ts, dailyTzOf(it));
    return msKst(p.y, p.m, p.d);
  }
  return Math.floor(ts / unitMs) * unitMs;
}

/* 시세가 갱신될 때마다 차트 마지막 봉(또는 선차트 끝점)만 살짝 갱신 — 뷰/줌 위치는 유지 */
function maybeLiveTick() {
  if (!sheetOpen || !CH.item || !CH.candles || CH.candles.length < 2 || CH.busy) return;
  const it = CH.item;
  /* v4.10.4 · USDT 차트의 실시간 마지막 봉은 OKX 현물 시세로 맞춘다 */
  let q = coinUsdtOn(it) ? (okxQuoteOf(it) || {}) : state.quotes[it.id];
  let p = q && q.p, ts = q && q.ts;
  if (!isNum(p) || p <= 0) return;
  if (q && q.stale) return;          // 직전 값 유지 중(일시 실패)이면 봉을 건드리지 않는다
  /* v4.12.2 · 인베스팅 CFD 상단 시세는 같은 출처의 인베스팅 봉(CH.qsrc==='inv')에만 반영한다.
     다른 출처 봉(CNBC 실물 근월물 등)에 인베스팅 가격을 덮으면 기준 차이로 가짜 폭락·폭등 장대음봉이 생긴다 */
  if (it.src === 'inv' && CH.qsrc !== 'inv') return;
  const last = CH.candles[CH.candles.length - 1];
  if (CH.lineOnly) {
    const pl = (it.src === 'nstk' && isIntra(CH.range)) ? nxtLastPrice(it, last.t) : p;
    const pv = (it.src === 'nstk' && isIntra(CH.range) && isNum(pl) && pl > 0) ? pl : p;
    if (last.c === pv) return;
    last.c = pv;
    updateChartLegend(); scheduleDraw();
    return;
  }
  if (!isNum(ts) || ts <= 0) return;
  if (!CH.unitMs) {
    // 월봉·년봉: 지금 기간의 봉이면 마지막 봉을 실시간으로 갱신 (아니면 조용히 다시 불러오기)
    const kind = tfMeta(CH.range).kind;
    if (kind !== 'month' && kind !== 'year') return;
    const curStart = kind === 'month' ? monthStartTz(Date.now(), it) : yearStartTz(Date.now(), it);
    const lastStart = kind === 'month' ? monthStartTz(last.t, it) : yearStartTz(last.t, it);
    if (lastStart !== curStart) { scheduleQuietRefresh(); return; }
    if (p !== last.c || p > last.h || p < last.l) {
      last.c = p; last.h = Math.max(last.h, p); last.l = Math.min(last.l, p);
      updateChartLegend(); scheduleDraw();
    }
    return;
  }
  // 너무 오래된 시세(휴장 중 이전 거래분 등)로 봉을 만들지 않는다
  if (isIntra(CH.range) && Math.abs(Date.now() - ts) > 3 * 86400e3) return;
  const is24 = it.cat === 'coin' || is24hItem(it) || it.id === 'gold' || it.id === 'silver';
  // 24시간 자산(선물·환율·금리·귀금속)은 CNBC last_time이 늦게 찍히는 경우가 있어 폴링 시각을 쓴다
  const tsEff = is24 ? Math.max(ts, Date.now()) : ts;
  /* v4.8.30 · NXT(nstk) 분봉은 마지막 봉 종가가 NXT 마감 확정가(장중엔 현재가)를 따라간다 */
  if (it.src === 'nstk' && isIntra(CH.range)) {
    const np = nxtLastPrice(it, last.t);
    if (isNum(np) && np > 0) p = np;
  }
  const unit = CH.unitMs;
  const b = bucketStart(tsEff, unit, it, CH.bucketMode);
  let changed = false;
  if (b === last.t) {
    if (p !== last.c || p > last.h || p < last.l) {
      last.c = p; last.h = Math.max(last.h, p); last.l = Math.min(last.l, p);
      changed = true;
    }
  } else if (b > last.t) {
    // 일봉·주봉은 단일 체결가로 새 봉의 시·고·저를 만들지 않고 차트를 조용히 다시 불러온다
    if (unit >= 86400e3) { scheduleQuietRefresh(); return; }
    if (b - last.t > 2 * unit) { scheduleQuietRefresh(); return; } // 빠진 구간은 다시 불러와 채움
    if (!is24) {
      const st = marketState(it);
      if (!st.on || st.cls !== 'open') return; // 휴장·장전·시간외에는 새 봉을 추가하지 않음
      if (it.mk === 'US') { const np = nyParts(tsEff); if (np.wd === 'Sat' || np.wd === 'Sun' || np.mins < 570 || np.mins >= 960) return; }
    }
    CH.candles.push({ t: b, o: p, h: p, l: p, c: p, v: 0 });
    if (CH.follow && CH.view) { CH.view.a += 1; CH.view.b += 1; }
    changed = true;
    syncChartFooter();
  } else {
    return;
  }
  if (changed) { updateChartLegend(); scheduleDraw(); }
}

/* 뷰/줌을 건드리지 않고 차트 데이터만 조용히 다시 불러오기 (새 날짜 봉·빠진 구간 보충) */
function scheduleQuietRefresh() {
  if (!sheetOpen || CH.busy || CH._qrBusy) return;
  const now = Date.now();
  if (CH.qrAt && now - CH.qrAt < 15000) return;
  CH.qrAt = now;
  quietRefreshChart();
}
async function quietRefreshChart() {
  if (!sheetOpen || CH.busy || CH._qrBusy || !CH.item) return;
  const it = CH.item, range = CH.range;
  const req = CH.reqId;
  CH._qrBusy = true;
  try {
    const data = await chartData(it, range, true);
    if (req !== CH.reqId || !sheetOpen || CH.item?.id !== it.id || CH.range !== range) return;
    if (!data || !data.candles || data.candles.length < 2) return;
    const oldN = CH.candles.length, newN = data.candles.length;
    CH.candles = data.candles; CH.prev = data.prev;
    if (data.src) CH.src = data.src;
    CH.qsrc = data.qsrc || '';
    if (data.unitMs) CH.unitMs = data.unitMs;
    if (data.bucketMode) CH.bucketMode = data.bucketMode;
    CH.lineOnly = !!data.lineOnly; CH.reason = data.reason || '';
    if (it.cat === 'ovref') {
      if (data.ovMeta) { OVSH.data = data.ovMeta; OVSH.at = Date.now(); }
      ovSheetPaintHeader();
    }
    if (CH.view) {
      if (CH.follow) { CH.view.a += (newN - oldN); CH.view.b += (newN - oldN); }
      clampView(CH.view.a, CH.view.b);
    } else CH.view = defaultView(newN, range);
    if (CH.hover) CH.hover.idx = Math.max(0, Math.min(newN - 1, CH.hover.idx));
    updateChartTypeUI(); updateChartLegend(); syncChartFooter(); scheduleDraw();
  } catch (_) {
    /* 조용한 갱신 실패 — 기존 차트 유지 */
  } finally { CH._qrBusy = false; }
}

/* ── 차트 데이터 소스 (전부 실제 OHLC — 가짜 캔들 생성 금지) ── */
function mkCandles(arr) {
  const out = [];
  for (const x of arr || []) {
    if (!x || ![x.t, x.o, x.h, x.l, x.c].every(isNum)) continue;
    out.push({ t: x.t, o: x.o, h: x.h, l: x.l, c: x.c, v: isNum(x.v) ? x.v : 0 });
  }
  out.sort((a, b) => a.t - b.t);
  const ded = [];
  for (const x of out) {
    if (ded.length && ded[ded.length - 1].t === x.t) ded[ded.length - 1] = x;
    else ded.push(x);
  }
  return ded;
}

const UP_MIN = { '1m':1, '3m':3, '5m':5, '15m':15, '30m':30, '60m':60, '240m':240 };
/* 동적 코인(업비트 전체)도 같은 함수를 쓴다 — 심볼은 it.key(KRW 마켓 코드) */
function coinSym(it) { return (it && it.key) ? it.key : (COIN_KRW[it && it.id] || 'BTC'); }
async function upbitCandles(it, range, sig) {
  const sym = 'KRW-' + coinSym(it);
  const grab = async (kind, count) => {
    const j = await upbitJSON(`https://api.upbit.com/v1/candles/${kind}?market=${sym}&count=${count}`, 9000);
    if (!Array.isArray(j) || j.length < 2) throw new Error('업비트 캔들 없음');
    return j.slice().reverse().map(d => ({
      t: Date.parse(String(d.candle_date_time_utc || '').replace(' ', 'T') + 'Z'),
      o: num(d.opening_price), h: num(d.high_price), l: num(d.low_price), c: num(d.trade_price),
      v: num(d.candle_acc_trade_volume),
    }));
  };
  const t = tfMeta(range);
  let raw, unitMs = t.unit;
  if (t.kind === 'min') {
    if (range === '120m') raw = aggTo(await grab('minutes/60', 200), t.unit, it, 'upbit');
    else raw = await grab('minutes/' + UP_MIN[range], 200);
  } else if (t.kind === 'day') raw = await grab('days', 200);
  else if (t.kind === 'week') raw = await grab('weeks', 200);
  else if (t.kind === 'month') { raw = await grab('months', 112); unitMs = 0; }
  else { raw = aggTo(await grab('months', 112), 'Y', it, 'upbit'); unitMs = 0; }
  const candles = mkCandles(raw);
  if (candles.length < 2) throw new Error('업비트 캔들 형식 오류');
  return { candles, prev: state.quotes[it.id]?.prev ?? null, src: `업비트 캔들 · ${t.label}`, unitMs, bucketMode: 'upbit' };
}

/* 네이버 분봉의 누적 거래량을 '그 봉의 거래량'으로 바꿔준다 */
function parseNaverMinute(arr) {
  let acc0 = 0, dayKey = '';
  return mkCandles((arr || []).map(d => {
    const s = String(d.localDateTime || '');
    if (s.length < 12) return null;
    const day = s.slice(0, 8);
    const acc = num(d.accumulatedTradingVolume);
    if (day !== dayKey) { dayKey = day; acc0 = 0; }
    let v = 0;
    if (isNum(acc)) { v = Math.max(0, acc - acc0); acc0 = acc; }
    return {
      t: msKst(+s.slice(0, 4), +s.slice(4, 6), +s.slice(6, 8), +s.slice(8, 10), +s.slice(10, 12)),
      o: num(d.openPrice), h: num(d.highPrice), l: num(d.lowPrice), c: num(d.currentPrice),
      v,
    };
  }));
}
function aggregateCandles(candles, ms) {
  return aggTo(candles, ms, null, 'kst');
}
/* v4.8.30 · NXT 마지막 봉 보정 — 네이버 1분봉의 마지막 봉(19:59 등)은 19:59:00~19:59:59 체결이라
   라벨이 19:59 로 온다. 20:00 에 끝나는 마지막 봉(1m은 19:59, 5m는 19:55, 15m는 19:45, 30m는 19:30)을
   20:00 마감 시각으로 옮기고 종가를 실제 NXT 마감 확정가(state.quotes.nx.p = overPrice)로 맞춘다.
   (장중 실시간이면 현재가 반영, h/l 범위도 깨지지 않게 함께 보정) */
function fixNxtLastBar(candles, it, unitMs) {
  if (!candles || candles.length < 2 || it.src !== 'nstk' || !unitMs) return;
  const q = state.quotes[it.id];
  if (!q) return;
  const last = candles[candles.length - 1];
  const lp = tzParts(last.t, TZ.KR);
  const endMs = last.t + unitMs;
  const ep = tzParts(endMs, TZ.KR);
  const ends2000 = ep.y === lp.y && ep.m === lp.m && ep.d === lp.d && ep.hh === 20 && ep.mi === 0;
  const nx = q.nx && q.nx.p > 0 ? q.nx : null;
  let p = NaN, move = false;
  if (nx) {
    const np = tzParts(nx.ts || 0, TZ.KR);
    const nxSame = np.y === lp.y && np.m === lp.m && np.d === lp.d;
    const nxMins = np.hh * 60 + np.mi;
    if (nx.status === 'OPEN' && nxSame) p = nx.p;                         // 장중 — NXT 현재가
    else if (nxSame && nxMins >= 1200 && ends2000) { p = nx.p; move = true; }   // 마감 후 — NXT 마감 확정가
  }
  if (!(p > 0) && q.p > 0) {
    /* NXT 정보가 없을 때 — 현재가가 마지막 봉과 같은 날이면 그 값으로 */
    const qp = tzParts(q.ts || 0, TZ.KR);
    if (qp.y === lp.y && qp.m === lp.m && qp.d === lp.d) p = q.p;
  }
  if (move) last.t = endMs;      // 20:00 마감 봉으로 이동
  if (p > 0) { last.c = p; last.h = Math.max(last.h, p); last.l = Math.min(last.l, p); }
}
async function naverCandles(it, range, sig) {
  const kind = it.src === 'nidx' ? 'index' : 'item';
  const t = tfMeta(range);
  const today = new Date();
  if (t.kind === 'min') {
    const back = { '1m':1, '3m':1, '5m':2, '15m':3, '30m':5 }[range] ?? 7;
    const from = ymd(addDays(today, -back));
    /* v4.8.29 · 국내 주식·ETF(nstk)는 넥스트레이드(NXT) 프리·애프터 분봉까지 — 08:00~20:05 KST
       (지수 nidx 는 기존 정규장 09:00~15:35 그대로) */
    const wS = kind === 'index' ? '0900' : '0800', wE = kind === 'index' ? '1535' : '2005';
    const txt = await jinaFetch(`https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/minute?startDateTime=${from}${wS}&endDateTime=${ymd(today)}${wE}`, 4000, true);
    const bars = parseNaverMinute(parseJsonText(txt, '[{'));
    if (bars.length < 2) throw new Error('네이버 분봉 없음');
    const candles = range === '1m' ? bars : aggTo(bars, t.unit, it, 'kst');
    if (it.src === 'nstk') fixNxtLastBar(candles, it, t.unit);   /* v4.8.30 · NXT 마지막 봉 20:00 · 마감 확정가 */
    if (candles.length < 2) throw new Error('네이버 분봉 없음');
    return { candles, prev: state.quotes[it.id]?.prev ?? null, src: `네이버 · ${t.label}`, unitMs: t.unit, bucketMode: 'kst' };
  }
  const days = t.kind === 'day' ? 260 : t.kind === 'week' ? 365 * 3 : t.kind === 'month' ? 365 * 6 : 365 * 10;
  const url = `https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/day?startDateTime=${ymd(addDays(today, -days))}&endDateTime=${ymd(today)}`;
  const txt = await jinaFetch(url, 4000, true);
  const arr = parseJsonText(txt, '[{');
  const daily = mkCandles((arr || []).map(d => {
    const s = String(d.localDate || '');
    if (s.length < 8) return null;
    return {
      t: msKst(+s.slice(0, 4), +s.slice(4, 6), +s.slice(6, 8)),
      o: num(d.openPrice), h: num(d.highPrice), l: num(d.lowPrice), c: num(d.closePrice),
      v: num(d.accumulatedTradingVolume),
    };
  }));
  if (daily.length < 2) throw new Error('네이버 일봉 없음');
  let candles = daily, unitMs = 86400000;
  if (t.kind === 'week') { candles = aggTo(daily, t.unit, it, 'kst'); unitMs = t.unit; }
  else if (t.kind === 'month') { candles = aggTo(daily, 'MO', it, 'kst'); unitMs = 0; }
  else if (t.kind === 'year') { candles = aggTo(daily, 'Y', it, 'kst'); unitMs = 0; }
  if (candles.length < 2) throw new Error('네이버 캔들 부족');
  return { candles, prev: null, src: `네이버 · ${t.label}`, unitMs, bucketMode: 'kst' };
}

/* CNBC 차트 bars API — CORS 허용(★), 0원 공개 엔드포인트 (지수·선물·미국주식·환율·금리·귀금속) */
const CB_BARS = 'https://ts-api.cnbc.com/harmony/app/bars/';
const KR_IDX_SYM = { kospi: '.KS11', kosdaq: '.KQ11', kospi200: '.KS200' };
function utcStamp(ms) {
  const d = new Date(ms);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}${p(d.getUTCHours())}${p(d.getUTCMinutes())}${p(d.getUTCSeconds())}`;
}
const CB_BAR_MS = { '1M': 60000, '5M': 300000, '30M': 1800000, '1H': 3600000, '1D': 86400000, '1W': 604800000 };
async function cnbcRawBars(sym, bar, startMs, endMs, sig) {
  // CNBC bars는 요창 시작 시각을 기준으로 봉을 나눈다 → 5분·30분 등 깔끔한 경계로 내림
  const unit = CB_BAR_MS[bar] || 1;
  const s = Math.floor(startMs / unit) * unit, e = Math.floor(endMs / unit) * unit;
  const url = `${CB_BARS}${encodeURIComponent(sym)}/${bar}/${utcStamp(s)}/${utcStamp(e)}/adjusted/UTC.json`;
  let j;
  try { j = await cfGetJSON(url, 9000); }
  catch (_) { j = await getJSON(url, 9000, sig); }
  const bars = j?.barData?.priceBars;
  if (!Array.isArray(bars)) throw new Error('CNBC 차트 응답 없음');
  return bars;
}
function cbToCandles(bars, daily) {
  return mkCandles((bars || []).map(b => {
    let t;
    if (daily) {
      const s = String(b.tradeTime || '');
      t = s.length >= 8 ? msKst(+s.slice(0, 4), +s.slice(4, 6), +s.slice(6, 8)) : num(b.tradeTimeinMills);
    } else t = num(b.tradeTimeinMills);
    return { t, o: num(b.open), h: num(b.high), l: num(b.low), c: num(b.close), v: num(b.volume) };
  }));
}
function is24hItem(it) {
  if (it.src === 'gold') return true;
  return ['FUT', 'FX', 'BOND'].includes(it.mk);
}
let nyFmtCache = null;
function nyParts(ms) {
  if (!nyFmtCache) nyFmtCache = new Intl.DateTimeFormat('en-US', { timeZone:'America/New_York', year:'numeric', month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', weekday:'short', hour12:false });
  const o = {};
  for (const p of nyFmtCache.formatToParts(new Date(ms))) o[p.type] = p.value;
  return { date: `${o.year}${o.month}${o.day}`, wd: o.weekday, mins: ((+o.hour) % 24) * 60 + (+o.minute) };
}
function filterUsRegular(candles, mode) { // 미국 정규장 09:30~16:00 ET만
  const reg = candles.filter(c => {
    const p = nyParts(c.t);
    if (p.wd === 'Sat' || p.wd === 'Sun') return false;
    return p.mins >= 570 && p.mins < 960;
  });
  if (mode === 'all' || !reg.length) return reg;
  const lastDate = nyParts(reg[reg.length - 1].t).date;
  return reg.filter(c => nyParts(c.t).date === lastDate);
}
/* 분봉·큰봉 주기별 CNBC 봉 설정 — [bars 단위, 조회 일수, 병합 배수]
   1M· 5M· 30M· 1H· 1D· 1W 만 직접 제공되므로 3분/15분/120분/240분은 하위 봉을 병합한다 */
const CB_UNIT = {
  '1m':['1M', 1.05, 1], '3m':['1M', 1.2, 3], '5m':['5M', 1.15, 1], '15m':['5M', 5, 3],
  '30m':['30M', 3, 1], '60m':['1H', 8, 1], '120m':['1H', 16, 2], '240m':['1H', 30, 4],
};
async function cnbcCandles(it, range, opts = {}, sig) {
  opts = opts || {};
  const sym = opts.sym || it.key;
  if (!sym) throw new Error('차트 미지원');
  const now = Date.now();
  const h24 = is24hItem(it) || !!opts.force24h;
  const t = tfMeta(range);
  let candles, unitMs = t.unit, label = tfLabel(range);
  if (t.kind === 'min') {
    const [bar, days, merge] = CB_UNIT[range];
    const bars = await cnbcRawBars(sym, bar, now - days * 86400e3, now, sig);
    candles = cbToCandles(bars, false);
    if (it.mk === 'US' && !h24) candles = filterUsRegular(candles, 'all');
    if (merge > 1) candles = aggTo(candles, t.unit, it, 'tz');
    const cut = now - days * 86400e3;
    candles = candles.filter(c => c.t >= cut);
  } else if (t.kind === 'day') {
    const bars = await cnbcRawBars(sym, '1D', now - 260 * 86400e3, now, sig);
    candles = cbToCandles(bars, true);
    unitMs = 86400000;
  } else if (t.kind === 'week') {
    const bars = await cnbcRawBars(sym, '1W', now - 5 * 365 * 86400e3, now, sig);
    candles = mkCandles(cbToCandles(bars, true).map(c => ({ ...c, t: bucketStart(c.t, 7 * 86400e3, it, 'kst') })));
    unitMs = 7 * 86400000;
  } else {
    const yrs = t.kind === 'month' ? 6 : 10;
    const bars = await cnbcRawBars(sym, '1D', now - yrs * 365 * 86400e3, now, sig);
    const daily = cbToCandles(bars, true);
    candles = aggTo(daily, t.kind === 'month' ? 'MO' : 'Y', it, 'tz');
    if (t.kind === 'month') candles = candles.slice(-120);
    unitMs = 0;
  }
  if (candles.length < 2) throw new Error('CNBC 캔들 없음');
  const base = /^@(GC|SI)/.test(sym) ? 'COMEX 선물' : sym === 'XAU=' ? '금 현물' : sym === 'XAG=' ? '은 현물' : 'CNBC';
  return {
    candles,
    prev: isIntra(range) ? (state.quotes[it.id]?.prev ?? null) : null,
    src: `${base} · ${label}`, unitMs, bucketMode: 'tz',
  };
}

/* 교차 환율(100엔/원·유로/원·위안/원) — 두 기초 통화의 실제 OHLC를 조합해 계산 */
const DERIVE_SRC = {
  jpy100: { a: 'KRW=', b: 'JPY=', fn: (a, b) => 100 * a / b },
  eurkrw: { a: 'EUR=', b: 'KRW=', fn: (a, b) => a * b },
  cnykrw: { a: 'KRW=', b: 'CNY=', fn: (a, b) => a / b },
  gbpkrw: { a: 'GBP=', b: 'KRW=', fn: (a, b) => a * b },
  audkrw: { a: 'AUD=', b: 'KRW=', fn: (a, b) => a * b },
  cadkrw: { a: 'KRW=', b: 'CAD=', fn: (a, b) => a / b },
  chfkrw: { a: 'KRW=', b: 'CHF=', fn: (a, b) => a / b },
  hkdkrw: { a: 'KRW=', b: 'HKD=', fn: (a, b) => a / b },
  sgdkrw: { a: 'KRW=', b: 'SGD=', fn: (a, b) => a / b },
  twdkrw: { a: 'KRW=', b: 'TWD=', fn: (a, b) => a / b },
  thdkrw: { a: 'KRW=', b: 'THB=', fn: (a, b) => a / b },
  vnd100: { a: 'KRW=', b: 'VND=', fn: (a, b) => 100 * a / b },
};
async function deriveCandles(it, range, sig) {
  const d = DERIVE_SRC[it.key];
  if (!d) throw new Error('파생 차트 미지원');
  const now = Date.now();
  const t = tfMeta(range);
  let bar = '1D', days = 260, target = null;
  if (t.kind === 'min') { [bar, days] = CB_UNIT[range]; target = t.unit; }
  else if (t.kind === 'week') { days = 365 * 10; target = t.unit; }
  else if (t.kind === 'month') { days = 365 * 10; target = 'MO'; }
  else if (t.kind === 'year') { days = 365 * 10; target = 'Y'; }
  const daily = bar === '1D';
  const [ab, bb] = await Promise.all([
    cnbcRawBars(d.a, bar, now - days * 86400e3, now),
    cnbcRawBars(d.b, bar, now - days * 86400e3, now),
  ]);
  let A = cbToCandles(ab, daily), B = cbToCandles(bb, daily);
  if (!daily) { const cut = now - days * 86400e3; A = A.filter(c => c.t >= cut); B = B.filter(c => c.t >= cut); }
  const bmap = new Map(B.map(c => [c.t, c]));
  const raw = [];
  const f = d.fn;
  for (const a of A) {
    const b = bmap.get(a.t);
    if (!b) continue;
    const o = f(a.o, b.o), c = f(a.c, b.c);
    const vals = [f(a.h, b.h), f(a.h, b.l), f(a.l, b.h), f(a.l, b.l), o, c].filter(isNum);
    if (vals.length < 6) continue;
    raw.push({ t: a.t, o, c, h: Math.max(...vals), l: Math.min(...vals), v: 0 });
  }
  let candles = target ? aggTo(mkCandles(raw), target, it, 'tz') : mkCandles(raw);
  if (target === 'MO') candles = candles.slice(-120);
  if (candles.length < 2) throw new Error('교차환율 캔들 없음');
  return {
    candles,
    prev: isIntra(range) ? (state.quotes[it.id]?.prev ?? null) : null,
    src: `계산 · CNBC ${t.label}`, unitMs: target === 'MO' || target === 'Y' ? 0 : (target || 86400000), bucketMode: 'tz',
  };
}

const YF_RANGE = {
  '1m':['1d','1m',1], '3m':['1d','1m',3], '5m':['5d','5m',1], '15m':['5d','15m',1], '30m':['5d','30m',1],
  '60m':['1mo','60m',1], '120m':['3mo','60m',2], '240m':['6mo','60m',4],
  'D':['1y','1d',1], 'W':['10y','1wk',1], 'MO':['10y','1mo',1], 'Y':['10y','1mo',1],
};
async function yahooCandles(it, range, sig) {
  const sym = it.ysym || YSYM[it.id] || (it.cat === 'coin' ? (it.key + '-USD') : it.key);
  if (!sym) throw new Error('차트 미지원');
  const t = tfMeta(range);
  const [rng, itv, merge] = YF_RANGE[range] || YF_RANGE.D;
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=${rng}&interval=${itv}&includePrePost=false`;
  const txt = await jinaFetch(url, 4000, true);
  const j = parseJsonText(txt, '{"chart"');
  const r = j?.chart?.result?.[0];
  if (!r || !r.timestamp) throw new Error('차트 없음');
  const qd = r.indicators?.quote?.[0] || {};
  const raw = r.timestamp.map((ts, i) => {
    const o = qd.open?.[i], h = qd.high?.[i], l = qd.low?.[i], c = qd.close?.[i];
    if (![o, h, l, c].every(isNum)) return null;
    let tt = ts * 1000;
    if (['1d', '1wk', '1mo'].includes(itv)) { // 일·주·월봉은 거래소 날짜의 KST 경계로 통일
      const p = tzParts(tt, dailyTzOf(it));
      tt = itv === '1mo' ? msKst(p.y, p.m, 1) : msKst(p.y, p.m, p.d);
      if (itv === '1wk') tt = bucketStart(tt, 7 * 86400e3, it, 'kst');
    }
    return { t: tt, o, h, l, c, v: isNum(qd.volume?.[i]) ? qd.volume[i] : 0 };
  }).filter(Boolean);
  let candles = mkCandles(raw);
  let unitMs = itv === '1m' ? 60000 : itv === '5m' ? 300000 : itv === '15m' ? 900000 : itv === '30m' ? 1800000
    : itv === '60m' ? 3600000 : itv === '1d' ? 86400000 : itv === '1wk' ? 7 * 86400000 : 0;
  if (t.kind === 'min' && merge > 1) candles = aggTo(candles, t.unit, it, 'tz');
  if (t.kind === 'year') { candles = aggTo(candles, 'Y', it, 'tz'); unitMs = 0; }
  if (t.kind === 'min') unitMs = t.unit;
  if (t.kind === 'month') unitMs = 0;
  if (candles.length < 2) throw new Error('OHLC 없음');
  const pv = num(r.meta?.chartPreviousClose);
  return { candles, prev: isNum(pv) ? pv : null, src: `Yahoo Finance · ${t.label}`, unitMs, bucketMode: 'tz', meta: r.meta || null };
}

/* 구버전 종가 전용 차트 (OHLC를 못 구했을 때 선차트 폴백으로만 사용) */
function ymd(d) { return `${d.getFullYear()}${String(d.getMonth()+1).padStart(2,'0')}${String(d.getDate()).padStart(2,'0')}`; }
function addDays(d, n) { const x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }

async function naverLineChart(it, range) {
  const kind = it.src === 'nidx' ? 'index' : 'item';
  const t = tfMeta(range);
  const today = new Date();
  if (t.kind === 'min') {
    const from = ymd(addDays(today, -2));
    const wS = kind === 'index' ? '0900' : '0800', wE = kind === 'index' ? '1535' : '2005';   /* v4.8.29 · nstk는 NXT 포함 */
    const txt = await jinaFetch(`https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/minute?startDateTime=${from}${wS}&endDateTime=${ymd(today)}${wE}`, 4000, true);
    const arr = parseJsonText(txt, '[{');
    if (!Array.isArray(arr) || !arr.length) throw new Error('분봉 없음');
    let pts = arr.map(d => {
      const s = String(d.localDateTime || '');
      return { t: msKst(+s.slice(0,4), +s.slice(4,6), +s.slice(6,8), +s.slice(8,10), +s.slice(10,12)), v: num(d.currentPrice) };
    }).filter(p => isNum(p.v));
    if (pts.length < 2) throw new Error('분봉 없음');
    if (it.src === 'nstk') {
      /* v4.8.30 · 선차트도 마지막 점을 20:00 마감 시각 · NXT 마감 확정가로 */
      const last = pts[pts.length - 1];
      const lp = tzParts(last.t, TZ.KR);
      const q = state.quotes[it.id];
      const nx = q && q.nx && q.nx.p > 0 ? q.nx : null;
      if (nx) {
        const np = tzParts(nx.ts || 0, TZ.KR);
        const same = np.y === lp.y && np.m === lp.m && np.d === lp.d;
        const nxMins = np.hh * 60 + np.mi;
        if (same && nx.status !== 'OPEN' && nxMins >= 1200 && lp.hh === 19 && lp.mi === 59) {
          last.t = msKst(lp.y, lp.m, lp.d, 20, 0); last.v = nx.p;
        } else if (same && nx.status === 'OPEN') { last.v = nx.p; }
      }
    }
    return { pts: downsample(pts, 160), prev: state.quotes[it.id]?.prev ?? null, src:'네이버 분봉' };
  }
  const days = t.kind === 'day' ? 260 : t.kind === 'week' ? 1825 : 3650;
  const url = `https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/day?startDateTime=${ymd(addDays(today, -days))}&endDateTime=${ymd(today)}`;
  const txt = await jinaFetch(url, 4000, true);
  const arr = parseJsonText(txt, '[{');
  if (!Array.isArray(arr) || !arr.length) throw new Error('일봉 없음');
  const pts = arr.map(d => {
    const s = String(d.localDate || '');
    return { t: msKst(+s.slice(0,4), +s.slice(4,6), +s.slice(6,8)), v: num(d.closePrice) };
  }).filter(p => isNum(p.v));
  return { pts: t.kind === 'day' ? pts : downsample(pts, 200), prev: null, src:'네이버 일봉' };
}
async function yahooLineChart(it, range) {
  const sym = it.ysym || YSYM[it.id] || (it.cat === 'coin' ? (it.key + '-USD') : it.key);
  if (!sym) throw new Error('차트 미지원');
  const t = tfMeta(range);
  const [rng, itv] = YF_RANGE[range] || YF_RANGE.D;
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=${rng}&interval=${itv}&includePrePost=false`;
  const txt = await jinaFetch(url, 4000, true);
  const j = parseJsonText(txt, '{"chart"');
  const r = j?.chart?.result?.[0];
  if (!r || !r.timestamp) throw new Error('차트 없음');
  const closes = r.indicators?.quote?.[0]?.close || [];
  const pts = [];
  r.timestamp.forEach((tt, i) => { const v = closes[i]; if (isNum(v)) pts.push({ t: tt * 1000, v }); });
  if (pts.length < 2) throw new Error('차트 데이터 없음');
  const pv = num(r.meta?.chartPreviousClose);
  return { pts, prev: isNum(pv) ? pv : null, src:'Yahoo Finance', meta: r.meta || null };
}
async function lineFallback(it, range, s) {
  let data = null;
  try {
    if (it.src === 'nidx' || it.src === 'nstk') data = await naverLineChart(it, range);
    else data = await yahooLineChart(it, range);
  } catch (_) {
    try {
      if (it.src === 'nidx' || it.src === 'nstk') data = await yahooLineChart(it, range);
      else data = await yahooLineChart(it, range);
    } catch (__) { data = null; }
  }
  if (!data || !data.pts || data.pts.length < 2) return null;
  const isHsiFut = it && it.id === 'hsif';
  return {
    candles: data.pts.map(p => ({ t: p.t, o: NaN, h: NaN, l: NaN, c: p.v, v: 0 })),
    prev: data.prev ?? null,
    src: isHsiFut ? '참고용 현물(^HSI) (선)' : (data.src || '종가') + ' (선)', unitMs: 0, lineOnly: true,
    reason: isHsiFut ? '항셍 선물은 한투 KIS가 OHLC 캔들을 주지 않아 참고용 현물(^HSI) 선차트로 대신 보여요.'
      : '무료 공개 API에서 OHLC 캔들 데이터를 주지 않아 선차트로 표시해요.',
    meta: data.meta || null,
  };
}

/* 한투 KIS 국내선물 차트 — 워커가 일·주·월·년봉과 분봉(1분 원본을 집계)을 내려준다 */
const KIS_IV = { '1m':1, '3m':3, '5m':5, '15m':15, '30m':30, '60m':60, '120m':120, '240m':240, 'D':'D', 'W':'W', 'MO':'M', 'Y':'Y' };
function kisBarTime(b) {
  const s = String(b.t || '');
  if (s.length >= 16) return msKst(+s.slice(0, 4), +s.slice(5, 7), +s.slice(8, 10), +s.slice(11, 13), +s.slice(14, 16));
  return msKst(+s.slice(0, 4), +s.slice(5, 7), +s.slice(8, 10));
}
async function kisCandles(it, range, sig) {
  const iv = KIS_IV[range] || 'D';
  /* v4.8.23 · 코스피200 선물 분봉은 세션 토글(주간/야간/전체)을 워커에 넘긴다.
     응답이 늦게 와도 라벨이 바뀌지 않도록 세션을 요청 시점에 고정한다 */
  const sessOn = it.id === 'kospi200f' && isIntra(range);
  const sessAt = sessOn ? futSessActive() : '';
  const url = CF_PROXY + '/kis/chart?id=' + encodeURIComponent(it.key) + '&interval=' + iv + (sessOn ? '&sess=' + sessAt : '');
  const j = await getJSON(url, 16000, sig);
  const arr = (j && j.bars) || [];
  if (arr.length < 2) throw new Error('KIS 차트 없음');
  const t = tfMeta(range);
  const candles = mkCandles(arr.map(b => ({
    t: typeof b.t === 'number' ? b.t : kisBarTime(b),
    o: num(b.o), h: num(b.h), l: num(b.l), c: num(b.c), v: num(b.v),
  })));
  if (candles.length < 2) throw new Error('KIS 차트 없음');
  const unitMs = t.kind === 'day' ? 86400000 : t.kind === 'week' ? 7 * 86400000 : t.kind === 'min' ? t.unit : 0;
  const sessName = sessAt ? ({ day: '주간', night: '야간', all: '전체' })[sessAt] : '';
  return { candles, prev: state.quotes[it.id]?.prev ?? null, src: `한투 KIS · ${tfLabel(range)}` + (sessName ? ` · ${window.ML ? ML.t(sessName) : sessName}` : ''), unitMs, bucketMode: 'kst' };
}

/* ── v4.12.2 · 인베스팅닷컴 지수 선물 차트 — 상단 시세와 같은 인베스팅 CFD OHLC ──
   워커 /investing/candles?id=nqf&tf=pt15m&limit=500 이 endpoints.investing.com 의
   인베스팅 CFD 캔들(pairId 1175151·1175153·1175152·1174944)을 그대로 중계한다.
   상단 현재가·고가·저가(/investing/futures — 같은 인베스팅 CFD)와 같은 출처라 숫자가 100% 일치한다. */
const INV_TF = { '1m':'pt1m', '3m':'pt3m', '5m':'pt5m', '15m':'pt15m', '30m':'pt30m', '60m':'pt1h', '120m':'pt2h', '240m':'pt4h', 'D':'p1d', 'W':'p1w', 'MO':'p1m', 'Y':'p1m' };
async function invCandles(it, range, sig) {
  const t = tfMeta(range);
  const tf = INV_TF[range];
  if (!tf) throw new Error('인베스팅 차트 미지원');
  const limit = t.kind === 'year' ? 1000 : 500;
  const j = await getJSON(CF_PROXY + '/investing/candles?id=' + encodeURIComponent(it.id) + '&tf=' + tf + '&limit=' + limit, 9000, sig);
  const arr = (j && j.ok && Array.isArray(j.candles)) ? j.candles : [];
  if (arr.length < 2) throw new Error('인베스팅 캔들 없음');
  /* 일·주·월봉은 인베스팅이 거래일(뉴욕 날짜) 00:00Z 로 주므로 날짜를 그대로 KST 자정 라벨로 옮긴다 */
  const dayKst = (s) => { const d = String(s || '').slice(0, 10).split('-'); return d.length === 3 ? msKst(+d[0], +d[1], +d[2]) : NaN; };
  let raw;
  if (t.kind === 'min') {
    raw = arr.map(x => ({ t: Date.parse(x.t), o: num(x.o), h: num(x.h), l: num(x.l), c: num(x.c), v: num(x.v) }));
  } else if (t.kind === 'day' || t.kind === 'week') {
    raw = arr.map(x => ({ t: dayKst(x.t), o: num(x.o), h: num(x.h), l: num(x.l), c: num(x.c), v: num(x.v) }));
  } else {
    /* 월봉은 그대로, 년봉은 월봉을 해 단위로 합친다 */
    const months = arr.map(x => {
      const d = String(x.t || '').slice(0, 7).split('-');
      return { t: d.length === 2 ? msKst(+d[0], +d[1], 1) : NaN, o: num(x.o), h: num(x.h), l: num(x.l), c: num(x.c), v: num(x.v) };
    }).filter(x => isNum(x.t));
    if (t.kind === 'month') raw = months;
    else {
      const map = new Map();
      for (const c of months) {
        const y = tzParts(c.t, TZ.KR).y;
        const b = msKst(y, 1, 1);
        const cur = map.get(b);
        if (!cur) map.set(b, { t: b, o: c.o, h: c.h, l: c.l, c: c.c, v: c.v });
        else { cur.h = Math.max(cur.h, c.h); cur.l = Math.min(cur.l, c.l); cur.c = c.c; }
      }
      raw = Array.from(map.values());
    }
  }
  const candles = mkCandles(raw);
  if (candles.length < 2) throw new Error('인베스팅 캔들 없음');
  const unitMs = t.kind === 'min' ? t.unit : t.kind === 'day' ? 86400000 : t.kind === 'week' ? 7 * 86400000 : 0;
  return {
    candles,
    prev: isIntra(range) ? (state.quotes[it.id]?.prev ?? null) : null,
    src: `인베스팅닷컴 CFD · ${tfLabel(range)}`, unitMs, bucketMode: 'tz', qsrc: 'inv',
  };
}

async function chartData(it, range, force) {
  const sessOn = it.id === 'kospi200f' && isIntra(range);
  const key = `${it.id}|${range}` + (it.cat === 'coin' && CH.coinCur === 'USDT' ? '|USDT' : '') + (sessOn ? '|' + futSessActive() : '');
  if (!force) {
    const hit = cacheGet(key);
    if (hit) return hit;
  }
  let out = null, lastErr = null;
  /* 단일 소스가 3.8초를 넘기면 연결을 끊고 곧장 다음 소스로 넘어간다 */
  const CH_BUDGET = it.cat === 'ovref' ? 14000 : (sessOn ? 17000 : 9000);   /* v4.8.23 · 선물 세션 차트(1분 야간 8페이지·전체 13페이지)는 더 기다린다 */
  const tryStep = async (fn, tag) => {
    const ctl = new AbortController();
    let tmr = 0;
    try {
      const r = await new Promise((resolve, reject) => {
        tmr = setTimeout(() => {
          try { ctl.abort(); } catch (_) {}
          reject(Object.assign(new Error(tag + ' 응답 지연'), { timeout: true }));
        }, CH_BUDGET);
        Promise.resolve().then(() => fn(ctl.signal)).then(resolve, reject);
      });
      if (r && r.candles && r.candles.length > 1) return r;
      lastErr = new Error(tag + ' 데이터 없음');
    } catch (e) { lastErr = e; state.lastChartErr = `${it.id}/${range} ${tag}: ${((e && e.message) || e)}`; }
    finally { clearTimeout(tmr); }
    return null;
  };
  if (it.cat === 'ovref') {
    /* v4.9.6 · 🌙 주말·야간 해외 추정가 24시간 캔들 (워커 /kr/overseas-candles)
       거래소 공용 API 429 로 한 번 실패할 수 있다 — 700ms 뒤 한 번 더 시도한다 */
    out = await tryStep((s) => ovCandles(it, range, s), '해외 추정가');
    if (!out) {
      await new Promise((res) => setTimeout(res, 700));
      out = await tryStep((s) => ovCandles(it, range, s), '해외 추정가');
    }
  } else if (it.src === 'cf_kis') {
    out = await tryStep((s) => kisCandles(it, range, s), '한투 KIS');
  } else if (it.src === 'coin') {
    /* v4.10.4 · 상세 [KRW | USDT] — USDT 선택 시 OKX 현물 캔들 직결(실패 시 Yahoo USD 폴백) */
    if (it.cat === 'coin' && CH.coinCur === 'USDT') {
      out = await tryStep((s) => okxSpotCandles(it, range, s), 'OKX 현물');
      if (!out) out = await tryStep((s) => yahooCandles(it, range, s), 'Yahoo');
    } else {
    // 업비트 단독(v4.8.21) — 캔들도 업비트만. 429·실패 시 지수 백오프 후 Yahoo 장기봉 보충
    if (Date.now() >= upLimit.until) {
      out = await tryStep((s) => upbitCandles(it, range, s), '업비트');
      if (!out && /429/.test(String((lastErr && lastErr.message) || ''))) upBackoff();
    }
    // 장기 봉(월·년)은 거래소 분봉 한도가 짧아 Yahoo 장기 데이터로 보충한다
    if (!out) out = await tryStep((s) => yahooCandles(it, range, s), 'Yahoo');
    }
  } else if (it.src === 'nidx') {
    out = await tryStep((s) => cnbcCandles(it, range, { sym: KR_IDX_SYM[it.id] }, s), 'CNBC');
    if (!out) out = await tryStep((s) => naverCandles(it, range, s), '네이버');
  } else if (it.src === 'nstk') {
    out = await tryStep((s) => naverCandles(it, range, s), '네이버');
    if (!out) out = await tryStep((s) => yahooCandles(it, range, s), 'Yahoo');
  } else if (it.src === 'inv') {
    /* v4.12.2 · 지수 선물 4종 차트 = 상단 시세와 같은 인베스팅 CFD OHLC.
       다른 출처(CNBC·Yahoo)로 대체하면 위·아래 가격이 어긋나므로 대체하지 않는다 */
    out = await tryStep((s) => invCandles(it, range, s), '인베스팅 차트');
    if (!out) {
      await new Promise((res) => setTimeout(res, 500));
      out = await tryStep((s) => invCandles(it, range, s), '인베스팅 차트');
    }
  } else if (it.src === 'cnbc' || it.src === 'gold') {
    out = await tryStep((s) => cnbcCandles(it, range, null, s), 'CNBC');
    if (!out) out = await tryStep((s) => yahooCandles(it, range, s), 'Yahoo');
  } else if (it.src === 'cf_kis_os') {
    out = null;                       // 해외선물은 KIS가 차트 OHLC를 주지 않는다(시세만)
  } else if (it.src === 'derive') {
    out = await tryStep((s) => deriveCandles(it, range, s), '교차환율');
    if (!out) out = await tryStep((s) => yahooCandles(it, range, s), 'Yahoo');
  } else {
    out = await tryStep((s) => yahooCandles(it, range, s), 'Yahoo');
  }
  if (!out && it.src !== 'inv') out = await lineFallback(it, range);
  if (!out) throw (lastErr || new Error('차트 데이터 없음'));
  if (out.candles && out.candles.length > 1) cachePut(key, out, CH_CACHE_TTL);
  return out;
}

/* ── 차트 뷰: 기본 구간·클램프·줌·리셋 ─────────────── */
function defaultView(n, range) {
  if (!n) return { a: 0, b: 1 };
  const full = { a: -0.5, b: n - 0.5 };
  const t = tfMeta(range);
  const keep = t.kind === 'min' ? 90 : t.kind === 'day' ? 120 : t.kind === 'week' ? 104 : 0;
  if (keep) {
    const k = Math.min(n, keep);
    if (k >= n) return full;
    return { a: n - k - 0.5, b: n - 0.5 };
  }
  return full;
}
/* 확대·축소 시 보이는 봉 수 범위 — 최대 확대 10봉, 최대 축소는 봉 한 칸이 1.2px보다 좁아지지 않는 선까지(겹침 방지) */
function chartBarRange(n) {
  const g = chartGeom();
  const plotW = g ? Math.max(140, g.W - g.padL - 56) : 280;
  const minBars = Math.min(n, 10);
  const maxBars = Math.max(minBars, Math.min(n, Math.floor(plotW / 1.2)));
  return { minBars, maxBars };
}
/* 하단 보조지표 패널 수(거래량·RSI·MACD)에 맞춰 차트 높이 조정 — 가로 채움 모드에서는 CSS가 높이를 꽉 채운다 */
function chartSubCount() {
  const cs = CH.candles || [];
  const hasVol = cs.some(c => isNum(c.v) && c.v > 0);
  return (CH.ind.vol && hasVol ? 1 : 0) + (CH.ind.rsi ? 1 : 0) + (CH.ind.macd ? 1 : 0);
}
function syncChartHeight() {
  const wrap = $('#chartWrap'); if (!wrap) return;
  /* v4.9.0 · PC(>=1024px)에서는 차트를 더 크게 — 340px + 보조지표 패널 72px */
  const wide = window.matchMedia && window.matchMedia('(min-width:1024px)').matches;
  wrap.style.height = ((wide ? 340 : 204) + chartSubCount() * (wide ? 74 : 58)) + 'px';
}

/* ── 차트 전체화면 모드 (v4.2.1) ──
   · port : 화면을 돌리지 않고 세로 방향 그대로 모바일 화면 전체(100vw × 100dvh)를 차트로 채운다
   · land : 카드를 #landRot(rotate 90deg)로 옮겨 가로 전체화면으로 펼친다(기존 v4.2.0 방식)
   두 모드는 같은 카드 DOM을 서로 옮겨 다니며 바로 전환하고, ✕ 또는 같은 버튼을 다시 누르면 상세 시트로 돌아간다. */
const land = { on: false, mode: 'land', card: null, anchor: null };
function openChartFull(mode) {
  if (!sheetOpen) return;
  const ov = $('#landOv'), rot = $('#landRot'), port = $('#landPort');
  if (!ov || !rot || !port) return;
  const want = mode === 'port' ? 'port' : 'land';
  if (!land.on) {
    const card = $('#sheetScroll .chartcard');
    if (!card) return;
    const anchor = document.createComment('chartcard');
    card.parentNode.insertBefore(anchor, card);
    land.anchor = anchor; land.card = card;
    land.on = true;
    ov.hidden = false;
  }
  const card = land.card;
  if (!card) return;
  const target = want === 'port' ? port : rot;
  rot.hidden = want !== 'land';
  port.hidden = want !== 'port';
  if (card.parentNode !== target) target.appendChild(card);
  land.mode = want;
  document.documentElement.classList.add('land-on');
  updateFsHead();
  CH.hover = null; CH.pinned = false; CH.pinIdx = null; CH.pointers.clear(); CH.drag = null; CH.pinch = null;
  const redraw = () => {
    if (!land.on || land.mode !== want) return;
    if (CH.view) clampView(CH.view.a, CH.view.b);
    updateChartLegend(); drawChart();
  };
  requestAnimationFrame(() => { redraw(); requestAnimationFrame(redraw); });
  setTimeout(redraw, 120);
  setTimeout(redraw, 360);
}
function closeChartFull() {
  if (!land.on) return;
  land.on = false;
  document.documentElement.classList.remove('land-on');
  const ov = $('#landOv'), rot = $('#landRot'), port = $('#landPort'), card = land.card;
  if (card) {
    if (land.anchor && land.anchor.parentNode) {
      land.anchor.parentNode.insertBefore(card, land.anchor);
      land.anchor.remove();
    } else {
      const host = $('#sheetScroll'); if (host) host.appendChild(card);
    }
  }
  if (rot) rot.hidden = true;
  if (port) port.hidden = true;
  if (ov) ov.hidden = true;
  land.card = null; land.anchor = null; land.mode = 'land';
  CH.hover = null; CH.pinned = false; CH.pinIdx = null; CH.pointers.clear(); CH.drag = null; CH.pinch = null;
  if (sheetOpen) {
    syncChartHeight();
    const redraw = () => {
      if (!land.on && sheetOpen) {
        if (CH.view) clampView(CH.view.a, CH.view.b);
        updateChartLegend(); drawChart();
      }
    };
    requestAnimationFrame(redraw);
    setTimeout(redraw, 340);
  }
}
function enterLandscape() { openChartFull('land'); }
function exitLandscape() { closeChartFull(); }
/* 전체화면 상단 헤더 — 종목명·큰 현재가·등락폭/률·세션 배지 (paint마다 갱신) */
function updateFsHead() {
  const it = CH.item;
  if (!it) return;
  /* v4.9.6 · 해외 추정가 시트(ovref) 전체화면 헤더 — 추정가·등락·배지 */
  if (it.cat === 'ovref') {
    const V = ovSheetVals();
    const cls = dirOf(V.pct);
    const html = `<span class="fs-name">${escHtml(ovName(it))}</span>` +
      `<b class="fs-px ${cls}">${ovPriceTxt(V.lastC, V.unit, V.digits)}</b>` +
      `<em class="fs-chg ${cls}">${ovPctTxt(V.pct)}</em>` +
      `<span class="fs-state ovs-state">🌙 ${escHtml(ovS('sheetEst'))}</span>` +
      `<button class="fs-cap" type="button" data-cap="chart" aria-label="차트 캡처" title="차트 캡처">${mlSvg('cam', '', 18)}</button>`;
    for (const sel of ['#fsHeadRot', '#fsHeadPort']) { const el = $(sel); if (el) el.innerHTML = html; }
    return;
  }
  const usdtFs = coinUsdtOn(it);
  const q = usdtFs ? (okxQuoteOf(it) || {}) : (state.quotes[it.id] || {});
  const ch = changePair(it, q);
  const st = usdtFs ? { cls: 'open', label: 'OKX 현물' } : marketState(it);
  const px = isNum(q.p) ? (usdtFs ? '$' + fmt(q.p, usdtDp(q.p)) : (PRE[it.unit] || '') + fmt(q.p, dpOf(it, q.p))) : '–';
  const html = `<span class="fs-name">${nm(it)}</span>` +
    `<b class="fs-px ${ch.cls}">${px}</b>` +
    `<em class="fs-chg ${ch.cls}">${ch.txt || ''}</em>` +
    `<span class="fs-state ${st.cls}">${st.label}</span>` +
    `<button class="fs-cap" type="button" data-cap="chart" aria-label="차트 캡처" title="차트 캡처">${mlSvg('cam', '', 18)}</button>`;
  for (const sel of ['#fsHeadRot', '#fsHeadPort']) { const el = $(sel); if (el) el.innerHTML = html; }
}
function clampView(a, b) {
  const n = CH.candles.length;
  if (!n) return;
  const { minBars, maxBars } = chartBarRange(n);
  let span = b - a;
  if (!(span > 0)) span = minBars;
  span = Math.max(minBars, Math.min(maxBars, span));
  if (a < -0.5) { a = -0.5; b = a + span; }
  if (b > n - 0.5) { b = n - 0.5; a = b - span; }
  if (a < -0.5) { a = -0.5; b = Math.min(n - 0.5, a + span); }
  CH.view = { a, b };
  CH.follow = b >= n - 0.5 - 1e-6;
}
function resetView() {
  if (!CH.candles.length) return;
  CH.view = defaultView(CH.candles.length, CH.range);
  CH.follow = true; CH.hover = null; CH.pinned = false; CH.pinIdx = null;
  updateChartLegend(); drawChart();
  syncResetBtn();
}
/* 플로팅 [초기화] 버튼(v4.2.5) — 줌/팬으로 기본 뷰에서 벗어났을 때만 보인다 */
function isViewDefault() {
  if (!CH.view || !CH.candles || CH.candles.length < 2) return true;
  const d = defaultView(CH.candles.length, CH.range);
  return Math.abs(CH.view.a - d.a) < 0.02 && Math.abs(CH.view.b - d.b) < 0.02;
}
function syncResetBtn() {
  const btn = $('#chartResetFab');
  if (!btn) return;
  const show = !isViewDefault();
  if (btn.hidden === !show) return;
  btn.hidden = !show;
}
function zoomAt(fracX, factor) {
  if (!CH.view) return;
  const n = CH.candles.length;
  const a = CH.view.a, b = CH.view.b, span = b - a;
  const { minBars, maxBars } = chartBarRange(n);
  let ns = Math.max(minBars, Math.min(maxBars, span * factor));
  if (Math.abs(ns - span) < 1e-6) return;
  const anchor = a + fracX * span;
  const na = anchor - fracX * ns;
  clampView(na, na + ns);
  updateChartLegend(); scheduleDraw();
}

/* ── 차트 그리기 (Canvas) ─────────────────────────────── */
function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || '#888';
}
function chartColors() {
  const key = (document.documentElement.dataset.theme || 'dark') + '|' + (document.documentElement.dataset.colors || 'kr');
  if (CH.colors && CH.colorsKey === key) return CH.colors;
  CH.colorsKey = key;
  CH.colors = {
    up: cssVar('--up'), down: cssVar('--down'), flat: cssVar('--flat'),
    tx: cssVar('--tx'), tx2: cssVar('--tx-2'), tx3: cssVar('--tx-3'),
    line: cssVar('--line-2') || cssVar('--line'), grid: cssVar('--line'),
    card: cssVar('--card'), bg: cssVar('--bg-elev'),
  };
  return CH.colors;
}
function withAlpha(col, a) {
  const c = String(col || '').trim();
  let m = /^#([0-9a-f]{6})$/i.exec(c);
  if (m) {
    const n = parseInt(m[1], 16);
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
  }
  m = /^#([0-9a-f]{3})$/i.exec(c);
  if (m) {
    const h = m[1];
    return `rgba(${parseInt(h[0] + h[0], 16)},${parseInt(h[1] + h[1], 16)},${parseInt(h[2] + h[2], 16)},${a})`;
  }
  return c;
}
function roundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
function niceTicks(lo, hi, want) {
  const span = hi - lo;
  if (!(span > 0)) return [lo];
  const raw = span / want;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  const step = (norm >= 5 ? 5 : norm >= 2 ? 2 : 1) * mag;
  const start = Math.ceil(lo / step) * step;
  const out = [];
  for (let v = start; v <= hi + step * 1e-6 && out.length < 12; v += step) out.push(Math.abs(v) < step * 1e-9 ? 0 : v);
  return out;
}
/* 화면 차트 기하 — 캡처(v4.2.3)는 el 대신 W·H를 넘겨 오프스크린 캔버스에 같은 코드로 그린다 */
function chartGeom(el, w, h) {
  const wrap = el || $('#chartWrap');
  if (!wrap && !(w > 0 && h > 0)) return null;
  const W = Math.max(200, Math.round(w || wrap.clientWidth || 320));
  const H = Math.max(140, Math.round(h || wrap.clientHeight || 204));
  const padL = 2, padR = 52, padT = 8, padB = 18;
  return { W, H, padL, padR, padT, padB, plotW: W - padL - padR, plotH: H - padT - padB };
}
function scheduleDraw() {
  if (CH.raf) return;
  CH.raf = requestAnimationFrame(() => { CH.raf = 0; drawChart(); });
}
function monthKeyKst(t) { const p = tzParts(t, 'Asia/Seoul'); return `${p.y}.${String(p.m).padStart(2, '0')}`; }
function yearKeyKst(t) { return String(tzParts(t, 'Asia/Seoul').y); }

/* ── v4.6.0 · 일반 차트 그리기 도구 ────────────────────────────
   추세선·수평선·수직선·4등분선·피보나치. 그린 그림은 종목 id별로 localStorage
   (ml.drawings.1)에 저장하고, 점은 봉 인덱스가 아니라 시각(t)+가격(v)으로 남겨
   줌·이동·주기 변경 뒤에도 같은 자리에 그려진다. */
const DRAW_KEY = 'ml.drawings.1';
const DRAW_MAX = 60;
const DRAW_COL = { trend:'#4f7cff', hline:'#8fa6c8', vline:'#8fa6c8', quarters:'#f0b90b', fib:'#b07cf6' };
const DT = (s) => (window.ML ? ML.t(s) : s);

function drawSave() {
  if (!CH.item) return;
  CH.drawings[CH.item.id] = CH.drawList.slice(-DRAW_MAX);
  try { LS.set(DRAW_KEY, CH.drawings); } catch (_) {}
  syncDrawUI();
}
function drawLoad(it) {
  CH.drawItemId = it ? it.id : '';
  const v = (it && CH.drawings[it.id]) || [];
  CH.drawList = Array.isArray(v) ? v.filter(d => d && d.k).slice(-DRAW_MAX) : [];
  CH.drawTool = ''; CH.drawPts = []; CH.drawPrev = null; CH.drawing = false; CH.drawPtr = 0; CH.drawStart = null;
  CH.drawSel = null; CH.drawDrag = null;
  syncDrawUI();
}
function syncDrawUI() {
  const bar = $('#chartDraw');
  if (bar) $$('#chartDraw [data-dt]').forEach(b => b.classList.toggle('on', !!CH.drawTool && CH.drawTool === b.dataset.dt));
  const btn = $('#drawBtn');
  if (btn) {
    const n = CH.drawList.length;
    btn.classList.toggle('on', !!CH.drawTool || n > 0);
    /* v4.9.6 · 그린 그림이 없을 때는 data-n 자체를 지운다 — 빈 값에도 [data-n]:after 점이 찍히던 것 */
    if (n) btn.dataset.n = String(n); else btn.removeAttribute('data-n');
    btn.setAttribute('aria-pressed', CH.drawTool ? 'true' : 'false');
    btn.title = CH.drawTool ? DT('그리기 도구 사용 중') : DT('차트에 그리기');
  }
  const del = $('#drawDelSel');
  if (del) {
    const on = CH.drawSel != null && !!CH.drawList[CH.drawSel];
    del.disabled = !on;
    del.classList.toggle('on', on);
  }
  const wrap = $('#chartWrap');
  if (wrap) wrap.classList.toggle('drawing', !!CH.drawTool);
  if (wrap) wrap.classList.toggle('pickable', CH.drawList.length > 0);
}
function drawToolOff() {
  CH.drawTool = ''; CH.drawPts = []; CH.drawPrev = null; CH.drawing = false; CH.drawPtr = 0;
  CH.drawDrag = null;
  syncDrawUI(); scheduleDraw();
}
function drawToolSet(k) {
  if (CH.drawTool === k) { drawToolOff(); return; }
  CH.drawTool = k; CH.drawPts = []; CH.drawPrev = null; CH.drawing = false;
  CH.hover = null; CH.pinned = false; CH.pinIdx = null;
  updateChartLegend();
  const two = (k === 'trend' || k === 'quarters' || k === 'fib');
  toast(two ? DT('차트에서 끌어서 그리거나, 두 번 탭해 두 점을 찍으세요') : DT('차트에서 끌어서 놓으면 그 자리에 그려져요'));
  syncDrawUI(); scheduleDraw();
}
function drawUndo() {
  if (!CH.drawList.length) { toast(DT('지울 그림이 없어요')); return; }
  CH.drawList.pop(); CH.drawSel = null; drawSave(); scheduleDraw();
}
function drawDeleteSel() {
  if (CH.drawSel == null || !CH.drawList[CH.drawSel]) { toast(DT('지울 그림을 먼저 선택해 주세요')); return; }
  CH.drawList.splice(CH.drawSel, 1);
  CH.drawSel = null; CH.drawDrag = null;
  drawSave(); scheduleDraw();
  toast(DT('선택한 그림을 지웠어요'));
}
function drawClearAll() {
  if (!CH.drawList.length) { toast(DT('지울 그림이 없어요')); return; }
  CH.drawList = []; CH.drawSel = null; CH.drawDrag = null; drawSave(); scheduleDraw();
  toast(DT('그린 그림을 모두 지웠어요'));
}
/* 시각(t) → 지금 차트의 봉 인덱스 (가까운 봉) */
function drawIdxOf(t) {
  const cs = CH.candles;
  if (!cs || !cs.length || !isNum(t)) return null;
  let lo = 0, hi = cs.length - 1;
  while (lo < hi) { const m = (lo + hi) >> 1; if (cs[m].t < t) lo = m + 1; else hi = m; }
  if (lo > 0 && Math.abs(cs[lo - 1].t - t) <= Math.abs(cs[lo].t - t)) return lo - 1;
  return lo;
}
/* 캔버스 좌표 → {t, v, i} (줌·이동·전체화면 좌표계 모두 CH.geo 기준) */
function chartDataAt(x, y) {
  const g = CH.geo, cs = CH.candles;
  if (!g || !CH.view || !cs || !cs.length) return null;
  const a = CH.view.a, b = CH.view.b, span = Math.max(1e-6, b - a);
  const iF = a + ((x - g.padL) / Math.max(1, g.plotW)) * span;
  const i = Math.max(0, Math.min(cs.length - 1, Math.round(iF)));
  const yy = Math.max(g.padT, Math.min(g.padT + g.priceH, y));
  const v = g.lo + (1 - (yy - g.padT) / Math.max(1, g.priceH)) * (g.hi - g.lo);
  return { t: cs[i].t, v, i };
}
function drawAdd(d) {
  if (!CH.item || !d || !d.k) return;
  CH.drawList.push(d);
  if (CH.drawList.length > DRAW_MAX) CH.drawList.shift();
  drawSave(); scheduleDraw();
}
function drawCommit(p2) {
  const p1 = CH.drawPts && CH.drawPts[0];
  if (!p1 || !p2) return;
  const sameX = Math.abs(p1.t - p2.t) < 1;
  const sameY = Math.abs(p1.v - p2.v) < Math.max(1e-9, Math.abs(p1.v) * 1e-5);
  if (CH.drawTool === 'quarters' || CH.drawTool === 'fib') {
    if (sameY) { toast(DT('위아래로 조금 더 벌려 주세요')); CH.drawPts = []; CH.drawPrev = null; CH.drawing = false; scheduleDraw(); return; }
  } else if (sameX || sameY) {
    CH.drawPts = []; CH.drawPrev = null; CH.drawing = false; scheduleDraw(); return;   // 거의 안 움직인 손가락 = 무시
  }
  drawAdd({ k: CH.drawTool, a: { t: p1.t, v: p1.v }, b: { t: p2.t, v: p2.v } });
  CH.drawSel = CH.drawList.length - 1;
  drawToolOff();
}

/* ═════════ v4.7.0 · 도형 선택 · 이동 · 핸들 수정 ═════════
   · 데이터 좌표(t·v) ↔ 화면 좌표 변환은 지금 그려져 있는 차트 기하(CH.geo)를 따른다.
   · 핸들·선에서 18px 안을 탭하면 그 도형이 선택되고, 핸들을 끌면 그 점만,
     몸통을 끌면 도형 전체가 시간축·가격축으로 함께 움직인다. */
const DRAW_HIT = 18;
function drawXY(t, v) {
  const g = CH.geo;
  if (!g) return { x: null, y: null };
  const span = Math.max(1e-9, g.b - g.a);
  const i = drawIdxOf(t);
  const x = i == null ? null : g.padL + ((i - g.a) / span) * g.plotW;
  const y = g.padT + (1 - (v - g.lo) / Math.max(1e-9, g.hi - g.lo)) * g.priceH;
  return { x, y };
}
/* 도형의 조절 핸들 위치 — hline 은 선 가운데, vline 은 세로선 가운데, 나머지는 양 끝점 */
function drawHandles(d) {
  const g = CH.geo;
  if (!d || !g) return [];
  if (d.k === 'hline') return [{ key: 'o', x: g.padL + g.plotW * 0.5, y: drawXY(0, d.v).y }];
  if (d.k === 'vline') return [{ key: 'o', x: drawXY(d.t, 0).x, y: g.padT + g.priceH * 0.5 }];
  const a = drawXY(d.a.t, d.a.v), b = drawXY(d.b.t, d.b.v);
  return [{ key: 'a', x: a.x, y: a.y }, { key: 'b', x: b.x, y: b.y }];
}
function drawSegDist(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const len2 = dx * dx + dy * dy;
  let t = len2 ? ((px - x1) * dx + (py - y1) * dy) / len2 : 0;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}
function drawNearBody(d, x, y) {
  const g = CH.geo; if (!d || !g) return false;
  const yTop = g.padT, yBot = g.padT + g.priceH;
  if (d.k === 'hline') {
    const yy = drawXY(0, d.v).y;
    return x >= g.padL - 6 && x <= g.padL + g.plotW + 6 && Math.abs(y - yy) <= 12;
  }
  if (d.k === 'vline') {
    const xx = drawXY(d.t, 0).x;
    return xx != null && Math.abs(x - xx) <= 12 && y >= yTop - 6 && y <= yBot + 6;
  }
  if (d.k === 'trend') {
    const a = drawXY(d.a.t, d.a.v), b = drawXY(d.b.t, d.b.v);
    if (a.x == null || b.x == null) return false;
    return drawSegDist(x, y, a.x, a.y, b.x, b.y) <= 12;
  }
  /* quarters · fib — 비슷한 높이의 가로선 중 하나에 가까우면 잡힌 것 */
  const rs = d.k === 'quarters' ? [0, 25, 50, 75, 100] : [0, 23.6, 38.2, 50, 61.8, 100];
  const top = Math.max(d.a.v, d.b.v), bot = Math.min(d.a.v, d.b.v);
  for (const r of rs) {
    const yy = drawXY(0, top + (bot - top) * r / 100).y;
    if (Math.abs(y - yy) <= 10) return true;
  }
  return false;
}
/* 탭한 좌표에 있는 도형 — 핸들 우선, 그 다음 위에 그려진 것(나중 것)부터 */
function drawHitTest(x, y) {
  const list = CH.drawList || [];
  if (CH.drawSel != null && list[CH.drawSel]) {
    for (const h of drawHandles(list[CH.drawSel])) {
      if (h.x != null && Math.hypot(h.x - x, h.y - y) <= DRAW_HIT) return { i: CH.drawSel, mode: 'handle', key: h.key };
    }
  }
  for (let i = list.length - 1; i >= 0; i--) {
    const hs = drawHandles(list[i]);
    for (const h of hs) {
      if (h.x != null && Math.hypot(h.x - x, h.y - y) <= DRAW_HIT) return { i, mode: 'handle', key: h.key };
    }
    if (drawNearBody(list[i], x, y)) return { i, mode: 'body' };
  }
  return null;
}
/* 몸통 끌기 — 시작점에서 움직인 시간(봉)·가격 차이를 도형 전체에 더한다 */
function drawApplyDrag(dp) {
  const dg = CH.drawDrag;
  if (!dg) return false;
  const d = CH.drawList[dg.i];
  if (!d) return false;
  const o = dg.orig;
  if (dg.mode === 'handle') {
    if (d.k === 'hline') d.v = dp.v;
    else if (d.k === 'vline') d.t = dp.t;
    else if (o.a && o.b) {
      if (dg.key === 'a') d.a = { t: dp.t, v: dp.v };
      else d.b = { t: dp.t, v: dp.v };
    }
    return true;
  }
  /* 몸통 이동 */
  const cs = CH.candles || [];
  const g = CH.geo;
  if (d.k === 'hline') { d.v = o.v + (dp.v - dg.v0); return true; }
  if (d.k === 'vline') {
    const i0 = drawIdxOf(o.t);
    if (i0 == null) return false;
    const span = Math.max(1e-9, g.b - g.a);
    const dIdx = Math.round((drawPtrPt.x - dg.x0) / Math.max(1, g.plotW) * span);
    const ni = Math.max(0, Math.min(cs.length - 1, i0 + dIdx));
    d.t = cs[ni].t;
    return true;
  }
  if (!o.a || !o.b) return false;
  const iA = drawIdxOf(o.a.t), iB = drawIdxOf(o.b.t);
  if (iA == null || iB == null) return false;
  const span = Math.max(1e-9, g.b - g.a);
  const dIdx = Math.round((drawPtrPt.x - dg.x0) / Math.max(1, g.plotW) * span);
  const dV = dp.v - dg.v0;
  const snap = (i) => { const k = Math.max(0, Math.min(cs.length - 1, i + dIdx)); return cs[k].t; };
  d.a = { t: snap(iA), v: o.a.v + dV };
  d.b = { t: snap(iB), v: o.b.v + dV };
  return true;
}
/* 마지막 포인터 화면 좌표 — 몸통 이동에서 x 이동량을 정확히 계산하려고 둔다 */
const drawPtrPt = { x: 0, y: 0 };

/* 그려 둔 도형을 잡았을 때: 선택하고 끌기 시작(그리기 도구가 꺼져 있어도 동작) */
function drawPick(e, pt, hit) {
  const cv = $('#chartCanvas');
  try { if (cv) cv.setPointerCapture(e.pointerId); } catch (_) {}
  const dp = chartDataAt(pt.x, pt.y);
  if (!dp) return false;
  CH.drawing = false; CH.drawPrev = null; CH.drawPts = [];
  CH.drawSel = hit.i;
  CH.drawDrag = { i: hit.i, mode: hit.mode, key: hit.key, ptr: e.pointerId, x0: pt.x, y0: pt.y, v0: dp.v, orig: JSON.parse(JSON.stringify(CH.drawList[hit.i])) };
  openDrawBar();
  syncDrawUI(); scheduleDraw();
  return true;
}
function openDrawBar() {
  const row = $('#chartDraw');
  if (row && row.hidden) row.hidden = false;
  syncDrawUI();
}

function drawPointerDown(e, pt) {
  const cv = $('#chartCanvas');
  try { if (cv) cv.setPointerCapture(e.pointerId); } catch (_) {}
  const dp = chartDataAt(pt.x, pt.y);
  if (!dp) return;
  drawPtrPt.x = pt.x; drawPtrPt.y = pt.y;
  /* 1) 그려 둔 도형을 잡으면 선택해서 끈다(핸들이면 그 점만, 몸통이면 전체 이동) */
  if (!(CH.drawPts && CH.drawPts.length)) {
    const hit = drawHitTest(pt.x, pt.y);
    if (hit) { drawPick(e, pt, hit); return; }
    if (CH.drawSel != null) { CH.drawSel = null; syncDrawUI(); }
  }
  /* 2) 새 도형 — 누른 채 끌면 미리보기, 손을 뗄 때 확정 */
  CH.drawHadP1 = !!(CH.drawPts && CH.drawPts.length);
  CH.drawing = true; CH.drawPtr = e.pointerId;
  CH.drawStart = { x: pt.x, y: pt.y, dp };
  if (CH.drawTool === 'hline' || CH.drawTool === 'vline') {
    CH.drawPts = []; CH.drawPrev = dp;
    scheduleDraw(); return;
  }
  if (!CH.drawPts || !CH.drawPts.length) CH.drawPts = [dp];
  CH.drawPrev = CH.drawHadP1 ? dp : null;
  scheduleDraw();
}
function drawPointerMove(e) {
  const pt = chartPoint(e.clientX, e.clientY);
  drawPtrPt.x = pt.x; drawPtrPt.y = pt.y;
  if (CH.drawDrag && e.pointerId === CH.drawDrag.ptr) {
    const dp = chartDataAt(pt.x, pt.y);
    if (!dp) return;
    if (drawApplyDrag(dp)) scheduleDraw();
    return;
  }
  if (!CH.drawing || e.pointerId !== CH.drawPtr) return;
  const dp = chartDataAt(pt.x, pt.y);
  if (!dp) return;
  CH.drawPrev = dp; scheduleDraw();
}
function drawPointerUp(e) {
  const pt = chartPoint(e.clientX, e.clientY);
  drawPtrPt.x = pt.x; drawPtrPt.y = pt.y;
  /* 선택한 도형 끌기 종료 → 그 자리에서 바로 저장(ml.drawings.1) */
  if (CH.drawDrag && e.pointerId === CH.drawDrag.ptr) {
    CH.drawDrag = null;
    drawSave();
    scheduleDraw();
    return;
  }
  if (!CH.drawing || e.pointerId !== CH.drawPtr) return;
  CH.drawing = false;
  const dp = chartDataAt(pt.x, pt.y);
  if (!dp) { CH.drawPrev = null; CH.drawPts = []; scheduleDraw(); return; }
  const moved = CH.drawStart && (Math.abs(pt.x - CH.drawStart.x) > 6 || Math.abs(pt.y - CH.drawStart.y) > 6);
  /* 수평·수직선 — 드디어 손을 뗀 위치에 확정 */
  if (CH.drawTool === 'hline') { drawAdd({ k: 'hline', v: dp.v }); CH.drawSel = CH.drawList.length - 1; drawToolOff(); return; }
  if (CH.drawTool === 'vline') { drawAdd({ k: 'vline', t: dp.t }); CH.drawSel = CH.drawList.length - 1; drawToolOff(); return; }
  /* 두 점 도형 — 이미 앵커가 있으면 이번에 뗀 자리가 두 번째 점,
     앵커가 없으면 끌어서 뗏을 때만 완성하고 짧은 탭이면 첫 점만 찍어 둔다 */
  if (CH.drawHadP1 || moved) drawCommit(dp);
  else { CH.drawPrev = null; scheduleDraw(); }
}
/* 그린 그림 렌더 — drawChart 안에서 봉·지표 위에 얹는다 */
function renderDrawings(ctx, E) {
  const list = CH.drawList || [];
  const ghost = (CH.drawTool && CH.drawPts && CH.drawPts.length && CH.drawPrev)
    ? [{ k: CH.drawTool, a: CH.drawPts[0], b: CH.drawPrev, ghost: true }] : [];
  if (!list.length && !ghost.length) return;
  const g = E.g, priceH = E.priceH;
  const xOfT = (t) => { const i = drawIdxOf(t); return i == null ? null : E.xOf(i); };
  const yTop = g.padT, yBot = g.padT + priceH;
  const inY = (y) => y >= yTop - 1 && y <= yBot + 1;
  const clipPlot = () => { ctx.beginPath(); ctx.rect(g.padL - 1, yTop - 1, g.plotW + 2, priceH + 2); ctx.clip(); };
  /* 라벨은 모든 도형을 그린 뒤 마지막에 얹는다(추세선·캔들에 글자가 가리지 않게) */
  const labelQ = [];
  const pill = (txt, y, col, align) => labelQ.push(() => {
    ctx.save();
    ctx.font = '700 9px Pretendard, -apple-system, sans-serif';
    const tw = ctx.measureText(txt).width;
    const x = align === 'left' ? g.padL + 4 : g.padL + g.plotW - 4 - tw;
    const bx = align === 'left' ? g.padL + 1 : g.padL + g.plotW - 7 - tw;
    ctx.fillStyle = withAlpha(E.C.card || '#111823', 0.9);
    roundRect(ctx, bx, y - 7, tw + 8, 14, 4); ctx.fill();
    ctx.fillStyle = col; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillText(txt, x, y + 0.5);
    ctx.restore();
  });
  const drawOne = (d) => {
    const col = DRAW_COL[d.k] || E.C.accent || '#4f7cff';
    const aw = d.ghost ? 0.55 : 0.95;
    if (d.k === 'hline') {
      const y = E.yOf(d.v);
      if (!inY(y)) return;
      ctx.save(); clipPlot();
      ctx.strokeStyle = col; ctx.lineWidth = 1.3; ctx.globalAlpha = aw; ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(g.padL, Math.round(y) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(y) + 0.5); ctx.stroke();
      ctx.restore();
      pill((E.pfx || '') + fmt(d.v, E.dp) + E.cmk, y, col, 'right');
      return;
    }
    if (d.k === 'vline') {
      const x = xOfT(d.t); if (x == null || x < g.padL - 1 || x > g.padL + g.plotW + 1) return;
      ctx.save(); clipPlot();
      ctx.strokeStyle = col; ctx.lineWidth = 1.3; ctx.globalAlpha = aw; ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, yTop); ctx.lineTo(Math.round(x) + 0.5, yBot); ctx.stroke();
      ctx.restore();
      const i = drawIdxOf(d.t); const c = i == null ? null : CH.candles[i];
      if (c) {
        const txt = crossTimeLabel(c.t, CH.range);
        labelQ.push(() => {
          ctx.save();
          ctx.font = '700 9px Pretendard, -apple-system, sans-serif';
          const tw = ctx.measureText(txt).width;
          const bx = Math.max(g.padL, Math.min(g.padL + g.plotW - tw - 8, x - tw / 2 - 4));
          ctx.fillStyle = withAlpha(E.C.card || '#111823', 0.92);
          roundRect(ctx, bx, yBot - 17, tw + 8, 14, 4); ctx.fill();
          ctx.fillStyle = col; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
          ctx.fillText(txt, bx + 4, yBot - 10);
          ctx.restore();
        });
      }
      return;
    }
    if (d.k === 'trend') {
      const xa = xOfT(d.a.t), xb = xOfT(d.b.t);
      if (xa == null || xb == null) return;
      const ya = E.yOf(d.a.v), yb = E.yOf(d.b.v);
      ctx.save(); clipPlot();
      ctx.strokeStyle = col; ctx.lineWidth = d.ghost ? 1.2 : 1.7; ctx.globalAlpha = aw;
      ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(xa, ya); ctx.lineTo(xb, yb); ctx.stroke();
      for (const [x, y] of [[xa, ya], [xb, yb]]) {
        ctx.beginPath(); ctx.arc(x, y, 2.8, 0, Math.PI * 2);
        ctx.fillStyle = col; ctx.fill(); ctx.strokeStyle = E.C.card || '#111823'; ctx.lineWidth = 1.2; ctx.stroke();
      }
      ctx.restore();
      return;
    }
    if (d.k === 'quarters' || d.k === 'fib') {
      const rs = d.k === 'quarters' ? [0, 25, 50, 75, 100] : [0, 23.6, 38.2, 50, 61.8, 100];
      const top = Math.max(d.a.v, d.b.v), bot = Math.min(d.a.v, d.b.v);
      const yA = E.yOf(top), yB = E.yOf(bot);
      ctx.save(); clipPlot();
      ctx.globalAlpha = d.ghost ? 0.05 : 0.07; ctx.fillStyle = col;
      ctx.fillRect(g.padL, Math.min(yA, yB), g.plotW, Math.abs(yB - yA));
      ctx.globalAlpha = aw; ctx.strokeStyle = col; ctx.lineWidth = 1; ctx.setLineDash(d.ghost ? [4, 3] : []);
      for (const r of rs) {
        const y = E.yOf(top + (bot - top) * r / 100);
        if (!inY(y)) continue;
        ctx.beginPath(); ctx.moveTo(g.padL, Math.round(y) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(y) + 0.5); ctx.stroke();
      }
      /* 선택한 두 시점을 얇은 세로선으로 표시 */
      ctx.setLineDash([3, 3]); ctx.globalAlpha = d.ghost ? 0.3 : 0.4;
      for (const t of [d.a.t, d.b.t]) {
        const x = xOfT(t); if (x == null) continue;
        ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, yTop); ctx.lineTo(Math.round(x) + 0.5, yBot); ctx.stroke();
      }
      ctx.restore();
      /* 비율·가격 라벨 — 가까운 레벨끼리 겹치지 않게 12px씩 밀어 놓는다 */
      const rows = rs.map(r => ({ y: E.yOf(top + (bot - top) * r / 100), r, p: top + (bot - top) * r / 100 }))
        .filter(o => inY(o.y)).sort((a, b) => a.y - b.y);
      for (let i = 1; i < rows.length; i++) if (rows[i].y - rows[i - 1].y < 12) rows[i].y = rows[i - 1].y + 12;
      for (const o of rows) pill(`${o.r}%  ${E.pfx || ''}${fmt(o.p, E.dp)}${E.cmk}`, o.y, col, 'right');
    }
  };
  for (const d of list) drawOne(d);
  for (const d of ghost) drawOne(d);
  if (labelQ.length) {
    ctx.save();
    ctx.textBaseline = 'middle';
    for (const f of labelQ) f();
    ctx.restore();
  }
  /* 첫 점만 찍힌 상태의 앵커 표시 */
  if (!ghost.length && CH.drawPts && CH.drawPts.length) {
    const p = CH.drawPts[0]; const x = xOfT(p.t); const y = E.yOf(p.v);
    if (x != null && inY(y)) {
      ctx.save();
      ctx.beginPath(); ctx.arc(x, y, 3.4, 0, Math.PI * 2);
      ctx.fillStyle = DRAW_COL[CH.drawTool] || '#4f7cff'; ctx.globalAlpha = 0.9; ctx.fill();
      ctx.restore();
    }
  }
  /* v4.7.0 · 선택한 도형 — 같은 선을 한 번 더 반짝이게 그리고 양 끝에 조절 핸들 */
  const sel = (CH.drawSel != null) ? list[CH.drawSel] : null;
  if (sel) {
    const col = DRAW_COL[sel.k] || E.C.accent || '#4f7cff';
    ctx.save(); clipPlot();
    ctx.globalAlpha = 0.95;
    ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 3.2; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.setLineDash(sel.k === 'quarters' || sel.k === 'fib' ? [] : []);
    if (sel.k === 'hline') {
      const y = E.yOf(sel.v);
      ctx.globalAlpha = 0.18;
      ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
    } else if (sel.k === 'vline') {
      const x = xOfT(sel.t);
      if (x != null) { ctx.globalAlpha = 0.18; ctx.beginPath(); ctx.moveTo(x, yTop); ctx.lineTo(x, yBot); ctx.stroke(); }
    } else if (sel.k === 'trend') {
      const xa = xOfT(sel.a.t), xb = xOfT(sel.b.t);
      if (xa != null && xb != null) {
        ctx.globalAlpha = 0.18;
        ctx.beginPath(); ctx.moveTo(xa, E.yOf(sel.a.v)); ctx.lineTo(xb, E.yOf(sel.b.v)); ctx.stroke();
      }
    } else {
      const top = Math.max(sel.a.v, sel.b.v), bot = Math.min(sel.a.v, sel.b.v);
      const yA = E.yOf(top), yB = E.yOf(bot);
      ctx.globalAlpha = 0.1; ctx.strokeStyle = col; ctx.lineWidth = 3;
      ctx.strokeRect(g.padL + 1, Math.min(yA, yB), g.plotW - 2, Math.abs(yB - yA));
    }
    ctx.restore();
    /* 핸들 — 차트 밖으로 나간 점은 그리지 않는다 */
    for (const h of drawHandles(sel)) {
      if (h.x == null || h.y == null) continue;
      if (h.x < g.padL - 24 || h.x > g.padL + g.plotW + 24) continue;
      if (h.y < yTop - 24 || h.y > yBot + 24) continue;
      ctx.save();
      ctx.beginPath(); ctx.arc(h.x, h.y, 7, 0, Math.PI * 2);
      ctx.fillStyle = withAlpha(E.C.card || '#111823', 0.94); ctx.fill();
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.4; ctx.stroke();
      ctx.beginPath(); ctx.arc(h.x, h.y, 7, 0, Math.PI * 2);
      ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.globalAlpha = 0.9; ctx.stroke();
      ctx.beginPath(); ctx.arc(h.x, h.y, 2.4, 0, Math.PI * 2);
      ctx.fillStyle = col; ctx.fill();
      ctx.restore();
    }
  }
}
/* ── v4.6.0 · 매물대(Volume Profile) ────────────────────────────
   화면에 보이는 봉(vi0~vi1)의 거래량을 가격 20~24구간에 나눠 쌓는다.
   각 봉의 거래량은 그 봉의 저가~고가 구간에 고르게 분배하고, 거래량이 없는
   지수·환율은 봉 빈도로 대신한다. 최대 구간(POC)을 점선+가격 라벨로 강조. */
function volumeProfile(cs, i0, i1, lo, hi, bins) {
  const B = bins || 22;
  if (!cs || !cs.length || !(hi > lo)) return null;
  const step = (hi - lo) / B;
  const acc = new Array(B).fill(0);
  let hasVol = false;
  for (let i = i0; i <= i1; i++) { const c = cs[i]; if (c && isNum(c.v) && c.v > 0) { hasVol = true; break; } }
  for (let i = i0; i <= i1; i++) {
    const c = cs[i]; if (!c || !isNum(c.c)) continue;
    const w = hasVol ? (isNum(c.v) && c.v > 0 ? c.v : 0) : 1;
    if (!(w > 0)) continue;
    const pl = isNum(c.l) ? c.l : c.c, ph = isNum(c.h) ? c.h : c.c;
    let b0 = Math.floor((Math.min(pl, ph) - lo) / step);
    let b1 = Math.floor((Math.max(pl, ph) - lo) / step);
    b0 = Math.max(0, Math.min(B - 1, b0)); b1 = Math.max(0, Math.min(B - 1, b1));
    if (b1 < b0) { const t = b0; b0 = b1; b1 = t; }
    const k = b1 - b0 + 1;
    for (let b = b0; b <= b1; b++) acc[b] += w / k;
  }
  let max = 0, poc = -1;
  for (let b = 0; b < B; b++) if (acc[b] > max) { max = acc[b]; poc = b; }
  if (!(max > 0)) return null;
  return { acc, max, step, lo, hi, B, poc, hasVol };
}
function paintProfile(ctx, g, yOf, prof, dp, cmk, C, pfx) {
  if (!prof) return;
  /* v4.7.0 · 매물대는 차트 왼쪽 벽에서 오른쪽으로 뷴는다 — 오른쪽 가격 축·최근 봉과 겹치지 않게 폭 26% */
  const maxW = Math.max(26, g.plotW * 0.26);
  const bw = 0.72;
  ctx.save();
  ctx.beginPath(); ctx.rect(g.padL, g.padT, g.plotW, g.priceH); ctx.clip();
  /* 바탕 판 — 왼쪽 벽에 은은한 옅은 그라데이션으로 영역을 표시 */
  const bgw = maxW + 6;
  const bg = ctx.createLinearGradient(g.padL, 0, g.padL + bgw, 0);
  bg.addColorStop(0, withAlpha('#8fa6c8', 0.07));
  bg.addColorStop(1, withAlpha('#8fa6c8', 0));
  ctx.fillStyle = bg;
  ctx.fillRect(g.padL, g.padT, bgw, g.priceH);
  for (let b = 0; b < prof.B; b++) {
    const v = prof.acc[b]; if (!(v > 0)) continue;
    const w = Math.max(1, (v / prof.max) * maxW);
    const yLow = prof.lo + b * prof.step, yHigh = yLow + prof.step;
    const y1 = yOf(yHigh), y2 = yOf(yLow);
    const h = Math.max(1, (y2 - y1) * bw);
    const isPoc = b === prof.poc;
    ctx.fillStyle = withAlpha(isPoc ? '#4f7cff' : '#8fa6c8', isPoc ? 0.5 : 0.22);
    ctx.fillRect(g.padL, y1 + (y2 - y1 - h) / 2, w, h);
  }
  /* POC — 최대 매물대 점선 + 가격 라벨 */
  const pocP = prof.lo + (prof.poc + 0.5) * prof.step;
  const y = Math.round(yOf(pocP)) + 0.5;
  ctx.setLineDash([4, 3]); ctx.strokeStyle = withAlpha('#4f7cff', 0.55); ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + maxW + 12, y); ctx.stroke();
  ctx.restore();
  ctx.save();
  ctx.font = '700 8.5px Pretendard, -apple-system, sans-serif';
  const txt = `POC ${pfx || ''}${fmt(pocP, dp)}${cmk}`;
  const tw = ctx.measureText(txt).width;
  const lx = g.padL + g.plotW - tw - 6;
  ctx.fillStyle = withAlpha(C.card || '#111823', 0.9);
  roundRect(ctx, lx, y - 13, tw + 8, 12, 3); ctx.fill();
  ctx.fillStyle = withAlpha('#8fb0ff', 1); ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.fillText(txt, lx + 4, y - 7);
  ctx.restore();
}
function fmtXTime(t, range, multiDay) {
  const k = tfMeta(range).kind;
  if (k === 'min') {
    if (multiDay) return `${md(t)} ${hm(t)}`;
    const d = new Date(t);
    return (d.getHours() === 0 && d.getMinutes() === 0) ? md(t) : hm(t);
  }
  if (k === 'day' || k === 'week') return md(t);
  if (k === 'month') return monthKeyKst(t).slice(2);
  return yearKeyKst(t);
}
/* t를 넘기면 그 캔버스(오프스크린)에 dpr 배율로 그린다 — 캡처 이미지 합성용 */
function drawChart(t) {
  const cv = (t && t.canvas) || $('#chartCanvas');
  if (!cv) return;
  const cs = CH.candles;
  if (!cs || cs.length < 2 || !CH.view) return;
  if (!t) syncResetBtn();
  const g0 = chartGeom(t && t.wrap, t && t.W, t && t.H); if (!g0) return;
  const g = Object.assign({}, g0);
  const dpr = (t && t.dpr) || Math.min(3, window.devicePixelRatio || 1);
  const bwPx = Math.round(g.W * dpr), bhPx = Math.round(g.H * dpr);
  if (cv.width !== bwPx || cv.height !== bhPx) { cv.width = bwPx; cv.height = bhPx; }
  const ctx = cv.getContext('2d');
  if (!ctx) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, g.W, g.H);
  const C = chartColors();
  const it = CH.item || {};
  const n = cs.length;
  const a = CH.view.a, b = CH.view.b, span = Math.max(1e-6, b - a);
  const type = effectiveType();
  const isLine = type === 'line' || CH.lineOnly;
  const ind = indSeries();
  const showVol = !!CH.ind.vol && ind.hasVol;
  const showRsi = !!CH.ind.rsi && !!ind.rsi;
  const showMacd = !!CH.ind.macd && !!ind.macd;

  // 가시 구간 고/저 (보조지표 포함)
  let lo = Infinity, hi = -Infinity;
  const vi0 = Math.max(0, Math.floor(a)), vi1 = Math.min(n - 1, Math.ceil(b));
  for (let i = vi0; i <= vi1; i++) {
    const c = cs[i];
    const l = isLine ? c.c : c.l;
    const h = isLine ? c.c : c.h;
    if (isNum(l) && l < lo) lo = l;
    if (isNum(h) && h > hi) hi = h;
  }
  const consider = (arr) => {
    if (!arr) return;
    for (let i = vi0; i <= vi1; i++) {
      const v = arr[i];
      if (!isNum(v)) continue;
      if (v < lo) lo = v;
      if (v > hi) hi = v;
    }
  };
  if (ind.ma) { consider(ind.ma[5]); consider(ind.ma[20]); consider(ind.ma[60]); }
  if (ind.bb) { consider(ind.bb.up); consider(ind.bb.lo); }
  // 전일 종가 기준선은 어디까지나 '보조선' — Y축 범위는 지금 보이는 봉/보조지표만으로 잡는다
  // (전일 종가가 멀리 있으면 확대해도 봉이 납작하게 찌그러지는 원인이었음)
  const showPrev = isIntra(CH.range) && isNum(CH.prev) && CH.prev > 0;
  if (!isFinite(lo) || !isFinite(hi)) return;
  if (hi - lo < 1e-9) { const d = Math.abs(hi) * 0.002 || 1; hi += d; lo -= d; }
  const padV = (hi - lo) * 0.08;
  lo -= padV; hi += padV;

  // 오른쪽 가격 라벨 폭에 맞춰 padR 조정
  const dp = chartDp(it, hi);
  const cmk = centMark(it);
  const pfx = chartPrefix(it);
  ctx.font = '600 9.5px Pretendard, -apple-system, sans-serif';
  const ticks = niceTicks(lo, hi, 4);
  let maxTw = 0;
  for (const tv of ticks) maxTw = Math.max(maxTw, ctx.measureText(pfx + fmt(tv, dp) + cmk).width);
  g.padR = Math.max(44, Math.min(84, Math.ceil(maxTw) + 10));
  g.plotW = g.W - g.padL - g.padR;
  g.plotH = g.H - g.padT - g.padB;
  // 하단 서브패널(거래량 · RSI · MACD)을 세로로 고르게 분배 — 켜진 것만, 1·2·3개일 때 높이를 조정
  const subs = [];
  if (showVol) subs.push('vol');
  if (showRsi) subs.push('rsi');
  if (showMacd) subs.push('macd');
  const kSub = subs.length, subGap = kSub ? 6 : 0;
  let subH = 0;
  if (kSub) {
    const frac = kSub === 1 ? 0.24 : kSub === 2 ? 0.19 : 0.16;
    const cap = kSub === 1 ? 62 : kSub === 2 ? 50 : 46;
    subH = Math.max(kSub === 3 ? 26 : 28, Math.min(cap, Math.round(g.plotH * frac)));
    const maxH = Math.floor((g.plotH - 56 - kSub * subGap) / kSub);
    if (maxH < subH) subH = Math.max(12, maxH);
  }
  const priceH = Math.max(30, g.plotH - kSub * (subH + subGap));
  const panelTop = {};
  { let yy = g.padT + priceH + subGap; for (const s of subs) { panelTop[s] = yy; yy += subH + subGap; } }
  const volTop = panelTop.vol ?? 0, volH = showVol ? subH : 0;
  const prevGeo = CH.geo;   // 캡처용 임시 캔버스에 그릴 때는 화면 기하(CH.geo)를 건드리지 않는다
  CH.geo = { padL: g.padL, padR: g.padR, plotW: g.plotW, W: g.W, H: g.H, padT: g.padT, padB: g.padB, plotH: g.plotH, priceH, volTop, volH,
             subs, subH, panelTop, rsiTop: panelTop.rsi ?? 0, rsiH: showRsi ? subH : 0, macdTop: panelTop.macd ?? 0, macdH: showMacd ? subH : 0,
             lo, hi, a, b };
  if (t) CH.geo = prevGeo;

  const xOf = (i) => g.padL + ((i - a) / span) * g.plotW;
  const yOf = (v) => g.padT + (1 - (v - lo) / (hi - lo)) * priceH;

  // 그리드 + 가격 눈금
  ctx.textBaseline = 'middle';
  ctx.lineWidth = 1;
  for (const tv of ticks) {
    const y = Math.round(yOf(tv)) + 0.5;
    if (y < g.padT - 1 || y > g.padT + priceH + 1) continue;
    ctx.strokeStyle = C.grid; ctx.globalAlpha = 0.5;
    ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
    ctx.globalAlpha = 1; ctx.fillStyle = C.tx3; ctx.textAlign = 'left';
    ctx.fillText(pfx + fmt(tv, dp) + cmk, g.padL + g.plotW + 5, y);
  }

  /* v4.6.0 · 매물대 — 봉 뒤쪽에 반투명 가로 히스토그램 (POC 강조) */
  const prof = CH.ind.profile ? volumeProfile(cs, vi0, vi1, lo, hi, 22) : null;
  if (prof) paintProfile(ctx, Object.assign({}, g, { priceH }), yOf, prof, dp, cmk, C, pfx);

  // 볼린저밴드 (봉 뒤쪽)
  if (ind.bb) {
    const band = (arr, i) => (isNum(arr[i]) ? yOf(arr[i]) : null);
    ctx.save();
    const upPts = [], loPts = [];
    for (let i = vi0; i <= vi1; i++) {
      const u = band(ind.bb.up, i), l = band(ind.bb.lo, i);
      if (u == null || l == null) continue;
      upPts.push([xOf(i), u]); loPts.push([xOf(i), l]);
    }
    if (upPts.length > 1) {
      ctx.beginPath();
      upPts.forEach((p, k) => { if (k) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); });
      for (let k = loPts.length - 1; k >= 0; k--) ctx.lineTo(loPts[k][0], loPts[k][1]);
      ctx.closePath();
      ctx.fillStyle = withAlpha(C.accent || '#4f7cff', 0.09); ctx.fill();
      ctx.strokeStyle = withAlpha('#8fa6c8', 0.75); ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      for (const arr of [upPts, loPts]) {
        ctx.beginPath();
        arr.forEach((p, k) => { if (k) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); });
        ctx.stroke();
      }
      ctx.setLineDash([]);
    }
    ctx.restore();
  }

  // 시리즈 (봉·선) — 봉 너비·심지 굵기는 화면에 보이는 봉 수(barStep)에 비례해 확대/축소 때마다 다시 계산
  const barStep = g.plotW / span;                       // 봉 한 칸의 픽셀 폭
  const bodyW = Math.max(1, Math.min(28, Math.round(barStep * 0.68)));
  const wickW = barStep >= 16 ? 2 : barStep >= 5 ? 1.4 : 1;
  const iStart = Math.max(0, Math.floor(a) - 1);
  const iEnd = Math.min(n - 1, Math.ceil(b) + 1);
  if (!isLine) {
    for (let i = iStart; i <= iEnd; i++) {
      const c = cs[i];
      if (!isNum(c.o)) continue;
      const x = xOf(i);
      if (x < g.padL - bodyW || x > g.padL + g.plotW + bodyW) continue;
      const up = c.c >= c.o;
      const col = up ? C.up : C.down;
      const yH = yOf(c.h), yL = yOf(c.l), yO = yOf(c.o), yC = yOf(c.c);
      const cx = Math.round(x) + 0.5;
      const bx = Math.round(x - bodyW / 2);
      ctx.strokeStyle = col; ctx.fillStyle = col;
      ctx.lineWidth = wickW;
      ctx.beginPath(); ctx.moveTo(cx, yH); ctx.lineTo(cx, yL); ctx.stroke();
      const top = Math.min(yO, yC), bh = Math.max(1, Math.abs(yC - yO));
      ctx.fillRect(bx, top, bodyW, bh);
    }
  } else {
    const pts = [];
    for (let i = iStart; i <= iEnd; i++) {
      const c = cs[i];
      if (!isNum(c.c)) continue;
      pts.push([xOf(i), yOf(c.c)]);
    }
    if (pts.length >= 2) {
      const firstClose = cs[Math.max(0, vi0)].c, lastClose = cs[Math.min(n - 1, vi1)].c;
      const up = lastClose >= firstClose;
      const col = up ? C.up : C.down;
      let d = '';
      pts.forEach((p, k) => { d += (k ? 'L' : 'M') + p[0].toFixed(2) + ' ' + p[1].toFixed(2); });
      const grad = ctx.createLinearGradient(0, g.padT, 0, g.padT + priceH);
      grad.addColorStop(0, withAlpha(col, 0.26));
      grad.addColorStop(1, withAlpha(col, 0));
      ctx.beginPath();
      ctx.moveTo(pts[0][0], g.padT + priceH);
      pts.forEach(p => ctx.lineTo(p[0], p[1]));
      ctx.lineTo(pts[pts.length - 1][0], g.padT + priceH);
      ctx.closePath();
      ctx.fillStyle = grad; ctx.fill();
      ctx.beginPath();
      pts.forEach((p, k) => { if (k) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); });
      ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      ctx.stroke();
      const lp = pts[pts.length - 1];
      ctx.beginPath(); ctx.arc(lp[0], lp[1], 2.8, 0, Math.PI * 2);
      ctx.fillStyle = col; ctx.fill();
      ctx.strokeStyle = C.card; ctx.lineWidth = 1.5; ctx.stroke();
    }
  }

  // 이동평균선 5 / 20 / 60
  if (ind.ma) {
    const cols = { 5:'#f0b90b', 20:'#4f7cff', 60:'#b07cf6' };
    for (const k of [60, 20, 5]) {
      const arr = ind.ma[k];
      if (!arr) continue;
      ctx.save();
      ctx.beginPath();
      let started = false;
      for (let i = iStart; i <= iEnd; i++) {
        const v = arr[i];
        if (!isNum(v)) { started = false; continue; }
        const x = xOf(i), y = yOf(v);
        if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = cols[k]; ctx.lineWidth = k === 60 ? 1.2 : 1.4;
      ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.globalAlpha = 0.92;
      ctx.stroke();
      ctx.restore();
    }
  }

  // 전일 종가 기준선 (분봉에서만)
  if (showPrev) {
    const y = Math.round(yOf(CH.prev)) + 0.5;
    if (y > g.padT && y < g.padT + priceH) {
      ctx.save();
      ctx.setLineDash([3, 3]); ctx.strokeStyle = C.tx3; ctx.globalAlpha = 0.6; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
      ctx.restore();
      const lbl = (it.cat === 'ovref' ? ovPrevLabel(ovRowOf(it.key) || {}, ovPhase()) : '전일') + ' ' + chartPrice(it, CH.prev);
      ctx.font = '600 8.5px Pretendard, -apple-system, sans-serif';
      const tw = ctx.measureText(lbl).width + 8;
      ctx.fillStyle = withAlpha(C.bg, 0.86);
      roundRect(ctx, g.padL + 2, y - 15, tw, 12, 3); ctx.fill();
      ctx.fillStyle = C.tx3; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(lbl, g.padL + 6, y - 9);
    }
  }

  /* v4.12.4 · 현재가 수평 점선 + Y축 현재가 배지 — 크로스헤어가 떠 있어도 항상 유지한다.
     여기서는 값·Y좌표만 계산하고, 실제 선·배지는 십자가보다 위(마지막)에 그려 가려지지 않게 한다. */
  let lastPriceGuide = null;
  {
    /* v4.10.4 · USDT 차트는 OKX 현물 현재가로 점선·배지 */
    const lq = coinUsdtOn(it) ? (okxQuoteOf(it) || {}) : state.quotes[it.id];
    let liveP = (lq && isNum(lq.p) && lq.p >= lo && lq.p <= hi) ? { v: lq.p, c: lq.c } : null;
    if (!liveP) {
      const lc = cs[vi1];
      if (lc && isNum(lc.c)) liveP = { v: lc.c, c: isNum(lc.c) && isNum(cs[vi0] && cs[vi0].o) ? lc.c - cs[vi0].o : NaN };
    }
    if (liveP) {
      const y = Math.round(yOf(liveP.v)) + 0.5;
      lastPriceGuide = { y, col: liveP.c < 0 ? C.down : C.up, lbl: pfx + fmt(liveP.v, dp) + cmk };
    }
  }

  // 거래량 막대 (하단 별도 패널)
  if (showVol) {
    let maxV = 0;
    for (let i = vi0; i <= vi1; i++) { const v = cs[i].v; if (isNum(v) && v > maxV) maxV = v; }
    if (maxV > 0) {
      ctx.save();
      ctx.strokeStyle = withAlpha(C.grid, 0.8); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(g.padL, Math.round(volTop - 3.5) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(volTop - 3.5) + 0.5); ctx.stroke();
      for (let i = iStart; i <= iEnd; i++) {
        const c = cs[i];
        const v = c.v;
        if (!isNum(v) || v <= 0) continue;
        const x = xOf(i);
        if (x < g.padL - bodyW || x > g.padL + g.plotW + bodyW) continue;
        const h = Math.max(1, (v / maxV) * (volH - 2));
        const up = isNum(c.o) ? c.c >= c.o : (i > 0 ? c.c >= cs[i - 1].c : true);
        ctx.fillStyle = withAlpha(up ? C.up : C.down, 0.5);
        ctx.fillRect(Math.round(x - bodyW / 2), volTop + volH - h, bodyW, h);
      }
      ctx.restore();
    }
  }

  // RSI(14) 하단 패널 — 0~100 고정 스케일, 70 과매수 · 30 과매도 기준선
  if (showRsi) {
    const top = panelTop.rsi, ph = subH, arr = ind.rsi;
    const yR = (v) => top + (1 - Math.max(0, Math.min(100, v)) / 100) * ph;
    ctx.save();
    ctx.strokeStyle = withAlpha(C.grid, 0.8); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(g.padL, Math.round(top - 3.5) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(top - 3.5) + 0.5); ctx.stroke();
    ctx.setLineDash([3, 3]); ctx.lineWidth = 1;
    ctx.strokeStyle = withAlpha(C.up, 0.62);
    ctx.beginPath(); ctx.moveTo(g.padL, Math.round(yR(70)) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(yR(70)) + 0.5); ctx.stroke();
    ctx.strokeStyle = withAlpha(C.down, 0.62);
    ctx.beginPath(); ctx.moveTo(g.padL, Math.round(yR(30)) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(yR(30)) + 0.5); ctx.stroke();
    ctx.strokeStyle = withAlpha(C.grid, 0.42); ctx.setLineDash([2, 4]);
    ctx.beginPath(); ctx.moveTo(g.padL, Math.round(yR(50)) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(yR(50)) + 0.5); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = '700 8px Pretendard, -apple-system, sans-serif';
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillStyle = withAlpha(C.up, 0.92); ctx.fillText('70', g.padL + g.plotW + 5, yR(70));
    ctx.fillStyle = withAlpha(C.down, 0.92); ctx.fillText('30', g.padL + g.plotW + 5, yR(30));
    let started = false;
    ctx.beginPath();
    for (let i = iStart; i <= iEnd; i++) {
      const v = arr[i];
      if (!isNum(v)) { started = false; continue; }
      const x = xOf(i), y = yR(v);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = '#c084fc'; ctx.lineWidth = 1.5; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    ctx.stroke();
    const li = Math.min(n - 1, vi1);
    if (li >= vi0 && isNum(arr[li])) {
      ctx.beginPath(); ctx.arc(xOf(li), yR(arr[li]), 2.4, 0, Math.PI * 2);
      ctx.fillStyle = '#c084fc'; ctx.fill();
    }
    ctx.font = '700 8px Pretendard, -apple-system, sans-serif';
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    const tag = 'RSI 14';
    const tw = ctx.measureText(tag).width + 8;
    ctx.fillStyle = withAlpha(C.card, 0.94); roundRect(ctx, g.padL + 2, top + 1.5, tw, 12, 3); ctx.fill();
    ctx.fillStyle = C.tx3; ctx.fillText(tag, g.padL + 6, top + 8);
    ctx.restore();
  }

  // MACD(12, 26, 9) 하단 패널 — 0선 히스토그램(양수 상승색·음수 하락색), MACD선·Signal선
  if (showMacd) {
    const top = panelTop.macd, ph = subH, m = ind.macd;
    const line = m.line, sig = m.sig, hist = m.hist;
    let mx = 0;
    for (let i = vi0; i <= vi1; i++) {
      for (const arr of [line, sig, hist]) { const v = arr[i]; if (isNum(v) && Math.abs(v) > mx) mx = Math.abs(v); }
    }
    if (!(mx > 0)) mx = 1;
    mx *= 1.12;
    const yM = (v) => top + (1 - (v + mx) / (2 * mx)) * ph;
    const y0 = Math.round(yM(0)) + 0.5;
    ctx.save();
    ctx.strokeStyle = withAlpha(C.grid, 0.8); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(g.padL, Math.round(top - 3.5) + 0.5); ctx.lineTo(g.padL + g.plotW, Math.round(top - 3.5) + 0.5); ctx.stroke();
    const bw = Math.max(1, Math.min(bodyW, Math.max(1, Math.floor(barStep * 0.5))));
    for (let i = iStart; i <= iEnd; i++) {
      const v = hist[i];
      if (!isNum(v) || v === 0) continue;
      const x = xOf(i);
      if (x < g.padL - bw || x > g.padL + g.plotW + bw) continue;
      const y = yM(v);
      ctx.fillStyle = withAlpha(v >= 0 ? C.up : C.down, 0.55);
      ctx.fillRect(Math.round(x - bw / 2), Math.min(y, y0), bw, Math.max(1, Math.abs(y - y0)));
    }
    ctx.strokeStyle = withAlpha(C.line, 0.95); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(g.padL, y0); ctx.lineTo(g.padL + g.plotW, y0); ctx.stroke();
    const strokeLine = (arr, col) => {
      let started = false;
      ctx.beginPath();
      for (let i = iStart; i <= iEnd; i++) {
        const v = arr[i];
        if (!isNum(v)) { started = false; continue; }
        const x = xOf(i), y = yM(v);
        if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = col; ctx.lineWidth = 1.4; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
    };
    strokeLine(sig, '#f0b90b');
    strokeLine(line, '#4f7cff');
    ctx.font = '700 8px Pretendard, -apple-system, sans-serif';
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillStyle = C.tx3; ctx.fillText('0', g.padL + g.plotW + 5, Math.max(top + 6, Math.min(top + ph - 6, y0)));
    const tag = 'MACD 12,26,9';
    const tw = ctx.measureText(tag).width + 8;
    ctx.fillStyle = withAlpha(C.card, 0.94); roundRect(ctx, g.padL + 2, top + 1.5, tw, 12, 3); ctx.fill();
    ctx.fillStyle = C.tx3; ctx.fillText(tag, g.padL + 6, top + 8);
    ctx.restore();
  }

  // X축 시간 라벨
  ctx.font = '600 9px Pretendard, -apple-system, sans-serif';
  ctx.fillStyle = C.tx3; ctx.textBaseline = 'middle';
  const xCount = g.plotW < 250 ? 3 : 4;
  const xMulti = (cs[iEnd].t - cs[iStart].t) > 1.6 * 86400e3;
  let lastRight = -1e9;
  for (let k = 0; k < xCount; k++) {
    const frac = k / (xCount - 1);
    const idx = Math.max(0, Math.min(n - 1, Math.round(a + span * frac)));
    const label = fmtXTime(cs[idx].t, CH.range, xMulti);
    const x = g.padL + frac * g.plotW;
    const w = ctx.measureText(label).width;
    const align = k === 0 ? 'left' : k === xCount - 1 ? 'right' : 'center';
    const lx = align === 'left' ? x : align === 'right' ? x - w : x - w / 2;
    if (lx < lastRight + 4) continue;
    ctx.textAlign = align;
    ctx.fillText(label, x, g.H - 7);
    lastRight = lx + w;
  }

  /* v4.6.0 · 사용자가 그린 그림(추세선·수평선·수직선·4등분선·피보나치) — 십자가보다 아래 */
  renderDrawings(ctx, { g, priceH, xOf, yOf, C, dp, cmk, pfx });

  // 크로스헤어 + 가격/시간 태그
  if (CH.hover && isNum(CH.hover.idx)) {
    const iF = Math.max(0, Math.min(n - 1, CH.hover.idx));
    const i = Math.round(iF);
    const c = cs[i];
    if (c) {
      const x = Math.round(xOf(iF)) + 0.5;
      /* 가로선은 봉 종가가 아니라 손가락이 닿은 Y좌표(가격 영역으로 클램프)를 따라간다 */
      const yTouch = isNum(CH.hover.y) ? CH.hover.y : yOf(c.c);
      const y = Math.round(Math.max(g.padT, Math.min(g.padT + priceH, yTouch))) + 0.5;
      ctx.save();
      /* v4.12.4 · 십자가 선은 현재가 점선과 구분되는 밝은 회색·촘촘한 점선으로 — 현재가 선을 지우거나 대체하지 않는다 */
      ctx.strokeStyle = withAlpha(C.tx, 0.68); ctx.lineWidth = 1; ctx.setLineDash([2, 2]);
      ctx.beginPath(); ctx.moveTo(x, g.padT); ctx.lineTo(x, g.padT + g.plotH); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
      ctx.setLineDash([]);
      const yv = lo + (1 - (y - g.padT) / priceH) * (hi - lo);
      const ptag = pfx + fmt(yv, dp) + cmk;
      ctx.font = '700 9.5px Pretendard, -apple-system, sans-serif';
      const pw = ctx.measureText(ptag).width + 8;
      const upC = isLine ? (c.c >= cs[Math.max(0, vi0)].c) : (c.c >= c.o);
      /* v4.12.4 · 현재가 배지와 겹치면 십자가 가격표를 위/아래로 비켜 두 배지가 모두 보이게 한다 */
      let tagY = y;
      if (lastPriceGuide && Math.abs(tagY - lastPriceGuide.y) < 18) {
        tagY = (tagY <= lastPriceGuide.y ? lastPriceGuide.y - 18 : lastPriceGuide.y + 18);
        tagY = Math.max(g.padT + 9, Math.min(g.padT + priceH - 9, tagY));
      }
      ctx.fillStyle = upC ? C.up : C.down;
      roundRect(ctx, g.padL + g.plotW + 3, tagY - 8, Math.max(pw, g.padR - 4), 16, 4); ctx.fill();
      ctx.fillStyle = '#ffffff'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(ptag, g.padL + g.plotW + 7, tagY);
      const ttxt = crossTimeLabel(c.t, CH.range);
      const tw2 = ctx.measureText(ttxt).width + 10;
      let tx = x - tw2 / 2;
      tx = Math.max(g.padL, Math.min(g.padL + g.plotW - tw2, tx));
      ctx.fillStyle = withAlpha(C.tx, 0.92);
      roundRect(ctx, tx, g.padT + g.plotH + 2, tw2, 14, 4); ctx.fill();
      ctx.fillStyle = C.bg; ctx.textAlign = 'center';
      ctx.fillText(ttxt, tx + tw2 / 2, g.padT + g.plotH + 9.5);
      // 봉 위치 점
      if (isLine) {
        ctx.beginPath(); ctx.arc(x, yOf(c.c), 3, 0, Math.PI * 2);
        ctx.fillStyle = C.bg; ctx.fill(); ctx.strokeStyle = upC ? C.up : C.down; ctx.lineWidth = 2; ctx.stroke();
      }
      ctx.restore();
    }
  }

  /* v4.12.4 · 현재가 수평 점선 + Y축 현재가 배지 — 십자가보다 위(마지막)에 항상 그려 가려지지 않게 한다 */
  if (lastPriceGuide) {
    const lg = lastPriceGuide;
    ctx.save();
    ctx.setLineDash([4, 3]); ctx.strokeStyle = withAlpha(lg.col, 0.95); ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(g.padL, lg.y); ctx.lineTo(g.padL + g.plotW, lg.y); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = '800 10px Pretendard, -apple-system, sans-serif';
    const tw3 = ctx.measureText(lg.lbl).width + 10;
    const bw = Math.max(tw3, g.padR - 4);
    ctx.fillStyle = lg.col;
    roundRect(ctx, g.padL + g.plotW + 3, lg.y - 8.5, bw, 17, 4); ctx.fill();
    /* 배지 테두리를 배경색으로 살짝 둘러 십자가 선이 비치지 않게 한다 */
    ctx.strokeStyle = withAlpha(C.bg, 0.9); ctx.lineWidth = 1;
    roundRect(ctx, g.padL + g.plotW + 3.5, lg.y - 8, bw - 1, 16, 4); ctx.stroke();
    ctx.fillStyle = '#ffffff'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillText(lg.lbl, g.padL + g.plotW + 8, lg.y);
    ctx.restore();
  }
}

/* v4.12.5 · 날짜 점 표기 통일 — 2026.12.21 (연도 생략은 shortYear) · KST 기준 */
function dateDotKst(ms, shortYear) {
  const p = tzParts(ms, TZ.KR);
  const p2 = (n) => String(n).padStart(2, '0');
  return `${shortYear ? String(p.y).slice(2) : String(p.y)}.${p2(p.m)}.${p2(p.d)}`;
}
function whenLabel(t, range) {
  const k = tfMeta(range).kind;
  if (k === 'min') return mdhm(t);
  if (k === 'day' || k === 'week') return dateDotKst(t);   /* v4.12.5 · was `2026.12/21` 점·슬래시 혼용 */
  if (k === 'month') return monthKeyKst(t);
  return `${yearKeyKst(t)}년`;
}
function updateChartLegend() {
  const el = $('#chartLegend'); if (!el) return;
  const cs = CH.candles;
  const indEl = $('#indLegend');
  if (!cs || !cs.length) { el.innerHTML = ''; el.dataset.idx = ''; if (indEl) indEl.innerHTML = ''; updateChartTip(); return; }
  // 호버 중이 아니면 '지금 화면에 보이는 가장 오른쪽 봉'의 OHLC를 보여준다(팬·줌 때 범례가 화면과 어긋나지 않게)
  let idx = (CH.hover && isNum(CH.hover.idx)) ? CH.hover.idx
    : (CH.view ? Math.floor(CH.view.b) : cs.length - 1);
  /* 십자가 이동 애니메이션 중에는 idx 가 소수다 — 봉을 찾을 때는 정수로 맞춘다 */
  idx = Math.max(0, Math.min(cs.length - 1, Math.round(idx)));
  const c = cs[idx];
  const it = CH.item || {};
  const type = effectiveType();
  const when = whenLabel(c.t, CH.range);
  if (type === 'line' || CH.lineOnly) {
    el.innerHTML = `<span class="lg-t">${when}</span><span class="lg-i">종가 <b>${chartPrice(it, c.c)}</b></span>`;
  } else {
    const cls = c.c >= c.o ? 'up' : 'down';
    el.innerHTML = `<span class="lg-t">${when}</span>` +
      `<span class="lg-i">시가 <b class="${cls}">${chartPrice(it, c.o)}</b></span>` +
      `<span class="lg-i">고가 <b class="${cls}">${chartPrice(it, c.h)}</b></span>` +
      `<span class="lg-i">저가 <b class="${cls}">${chartPrice(it, c.l)}</b></span>` +
      `<span class="lg-i">종가 <b class="${cls}">${chartPrice(it, c.c)}</b></span>`;
  }
  el.dataset.idx = String(idx);
  el.dataset.type = type;
  el.dataset.time = String(c.t);
  if (!CH.lineOnly && type === 'candle') {
    el.dataset.o = String(c.o); el.dataset.h = String(c.h); el.dataset.l = String(c.l); el.dataset.c = String(c.c);
  } else {
    el.dataset.open = ''; el.dataset.high = ''; el.dataset.low = ''; el.dataset.close = String(c.c);
  }
  if (indEl) {
    const ind = indSeries();
    const parts = [];
    if (CH.ind.ma && ind.ma) {
      for (const k of [5, 20, 60]) {
        const v = ind.ma[k][idx];
        if (isNum(v)) parts.push(`<span class="lg-m${k}">MA${k} <b>${chartPrice(it, v)}</b></span>`);
      }
    }
    if (CH.ind.bb && ind.bb) {
      const b = ind.bb;
      if (isNum(b.up[idx])) parts.push(`<span class="lg-bb">BB <b>${chartPrice(it, b.up[idx])}</b> / ${chartPrice(it, b.lo[idx])}</span>`);
    }
    if (CH.ind.vol) {
      parts.push(ind.hasVol ? `<span class="lg-vol">거래량 <b>${fmtVol(c.v)}</b></span>` : `<span class="lg-vol">거래량 없음</span>`);
    }
    if (CH.ind.rsi) {
      const v = ind.rsi ? ind.rsi[idx] : NaN;
      const cls = isNum(v) ? (v >= 70 ? 'up' : v <= 30 ? 'down' : '') : '';
      parts.push(`<span class="lg-rsi">RSI(14) <b class="${cls}">${isNum(v) ? v.toFixed(1) : '–'}</b></span>`);
    }
    if (CH.ind.macd) {
      const m = ind.macd;
      const lv = m ? m.line[idx] : NaN, sv = m ? m.sig[idx] : NaN, hv = m ? m.hist[idx] : NaN;
      const dpM = chartDp(it, isNum(c.c) ? c.c : 0);
      const fmtM = (v) => isNum(v) ? (v > 0 ? '+' : '') + fmt(v, dpM) : '–';
      parts.push(`<span class="lg-macd">MACD <b class="${isNum(lv) ? (lv >= 0 ? 'up' : 'down') : ''}">${fmtM(lv)}</b></span>`);
      parts.push(`<span class="lg-sig">Signal <b>${fmtM(sv)}</b></span>`);
      parts.push(`<span class="lg-hist">Hist <b class="${isNum(hv) ? (hv >= 0 ? 'up' : 'down') : ''}">${fmtM(hv)}</b></span>`);
    }
    indEl.innerHTML = parts.join('');
  }
  updateChartTip();
}
function syncChartFooter() {
  const src = $('#chartSrc'), rl = $('#chartRange');
  if (src) {
    /* v4.12.10 · 인베스팅 CFD 차트 — 출처·기준 시각(초) 함께 표시 */
    const cfd = CH.qsrc === 'inv' ? (CH.item && CH.item.cfd ? state.quotes[CH.item.id] : null) : null;
    src.textContent = CH.src ? `${CH.src} · ${CH.candles.length}개${cfd ? ' · ' + cfdSrcTxt(cfd) : ''}` : '';
  }
  if (rl && CH.candles.length) {
    const a = CH.candles[0].t, b = CH.candles[CH.candles.length - 1].t;
    const k = tfMeta(CH.range).kind;
    const pa = tzParts(a, TZ.KR), pb = tzParts(b, TZ.KR);
    rl.textContent = k === 'min' ? `${mdhm(a)} ~ ${mdhm(b)}`
      : k === 'year' ? `${yearKeyKst(a)} ~ ${yearKeyKst(b)}`
      : k === 'month' ? `${monthKeyKst(a)} ~ ${monthKeyKst(b)}`
      : pa.y !== pb.y ? `${dateDotKst(a, true)} ~ ${dateDotKst(b, true)}`   /* v4.12.5 · 해를 넘기면 연도를 붙인다 (12/22 ~ 12/21 → 25.12.22 ~ 26.12.21) */
      : `${md(a)} ~ ${md(b)}`;
  }
}
function updateChartTypeUI() {
  const host = $('#chartType');
  if (!host) return;
  const type = effectiveType();
  host.querySelectorAll('[data-ct]').forEach(b => {
    b.classList.toggle('on', b.dataset.ct === type);
    if (b.dataset.ct === 'candle') {
      b.disabled = !!CH.lineOnly;
      b.title = CH.lineOnly ? 'OHLC 캔들 미제공' : '';
    }
  });
  const note = $('#chartNote');
  if (note) {
    if (CH.lineOnly && CH.reason) { note.hidden = false; note.textContent = 'ⓘ ' + CH.reason; }
    else { note.hidden = true; note.textContent = ''; }
  }
}

function setChartMsg(html) {
  const msg = $('#chartMsg'); if (!msg) return;
  if (!html) { msg.hidden = true; msg.innerHTML = ''; return; }
  msg.hidden = false; msg.innerHTML = html;
}
/* ── 차트 그리기(v4.3.0) ──────────────────────────────────
   캐시에 있으면 0ms 로 먼저 그리고, TTL(45초)이 지났으면 백그라운드에서 조용히 받아 교체한다(SWR). */
function applyChart(it, range, data) {
  setChartMsg('');
  CH.candles = data.candles;
  CH.prev = data.prev; CH.unitMs = data.unitMs || 0; CH.bucketMode = data.bucketMode || 'tz';
  CH.lineOnly = !!data.lineOnly; CH.reason = data.reason || ''; CH.src = data.src || '';
  CH.qsrc = data.qsrc || '';
  CH.view = defaultView(CH.candles.length, range); CH.follow = true;
  clampView(CH.view.a, CH.view.b);
  syncResetBtn();
  syncChartHeight();
  /* v4.9.6 · 해외 추정가 시트(ovref) — 캔들과 같은 응답으로 헤더·요약을 맞춘다 */
  if (it.cat === 'ovref') {
    if (data.ovMeta) { OVSH.data = data.ovMeta; OVSH.at = Date.now(); }
    ovSheetPaintHeader();
  }
  if (data.meta) {
    const q0 = state.quotes[it.id] || {};
    const posv = (v) => (num(v) > 0 ? num(v) : NaN);
    state.quotes[it.id] = Object.assign({}, q0, {
      high: (q0.high > 0) ? q0.high : posv(data.meta.regularMarketDayHigh),
      low: (q0.low > 0) ? q0.low : posv(data.meta.regularMarketDayLow),
      vol: isNum(q0.vol) ? q0.vol : posv(data.meta.regularMarketVolume),
      w52h: posv(data.meta.fiftyTwoWeekHigh),
      w52l: posv(data.meta.fiftyTwoWeekLow),
    });
    if (!(state.quotes[it.id].prev > 0) && isNum(data.prev)) state.quotes[it.id].prev = data.prev;
    updateSheet();
  }
  updateChartTypeUI();
  updateChartLegend();
  syncChartFooter();
  scheduleDraw();
  // 시트가 열리는 중이면 레이아웃 안정 뒤 한 번 더
  setTimeout(() => { if (sheetOpen && CH.item?.id === it.id && CH.range === range) scheduleDraw(); }, 340);
}
async function loadChart(it, range) {
  CH.item = it; CH.range = range;
  const req = ++CH.reqId;
  CH.hover = null; CH.pinned = false; CH.pinIdx = null; CH.pointers.clear(); CH.drag = null; CH.pinch = null;
  const key = `${it.id}|${range}` + (it.cat === 'coin' && CH.coinCur === 'USDT' ? '|USDT' : '') + (it.id === 'kospi200f' && isIntra(range) ? '|' + futSessActive() : '');
  const hit = chartCachePeek(key);
  const hasCache = !!(hit && hit.data && hit.data.candles && hit.data.candles.length > 1);
  if (hasCache) applyChart(it, range, hit.data);          // 캐시 히트 → 즉시 그린다(0ms)
  if (hasCache && !hit.stale) { CH.busy = false; return; } // 45초 안이면 그대로
  CH.busy = true;
  if (!hasCache) setChartMsg('<div class="chart-empty"><span class="spinner" style="display:inline-block"></span> 차트 불러오는 중…</div>');
  let data = null, err = null;
  try { data = await chartData(it, range, true); } catch (e) { err = e; state.lastChartErr = (e && e.message) || String(e); }
  if (req !== CH.reqId || !sheetOpen || CH.item?.id !== it.id || CH.range !== range) return;
  CH.busy = false;
  if (!data || !data.candles || data.candles.length < 2) {
    if (hasCache) return;   // 캐시된 차트는 그대로 두고 조용히 넘어간다
    const noChart = err && /미지원/.test(err.message || '');
    CH.candles = []; CH.view = null; CH.lineOnly = false; CH.reason = '';
    setChartMsg(noChart ? '이 종목은 차트를 제공하지 않아요'
      : `<div style="display:flex;flex-direction:column;gap:10px;align-items:center;justify-content:center"><span>차트를 불러오지 못했어요</span><button class="ghost" id="chartRetry" type="button" style="padding:6px 14px">다시 시도</button></div>`);
    const rb = $('#chartRetry'); if (rb) rb.onclick = () => loadChart(it, range);
    const src = $('#chartSrc'); if (src) src.textContent = noChart ? '차트 없음' : '불러오기 실패';
    syncResetBtn();
    updateChartTypeUI(); updateChartLegend();
    return;
  }
  applyChart(it, range, data);
}

/* ── 차트 인터랙션: 마우스 휠/드래그/호버 · 터치 팬/핀치/탭 크로스헤어 ── */
function chartMetrics() {
  const wrap = $('#chartWrap'); const cv = $('#chartCanvas');
  if (!wrap || !cv || !CH.view || !CH.candles.length) return null;
  const g = chartGeom(); if (!g) return null;
  const padR = CH.geo?.padR ?? g.padR;
  const plotW = g.W - g.padL - padR;
  return { wrap, cv, W: g.W, H: g.H, padL: g.padL, padR, plotW, a: CH.view.a, b: CH.view.b, n: CH.candles.length };
}
/* 화면 좌표 → 캔버스 로컬 좌표. 가로 채움 모드에서는 rotate(90deg)된 바운딩박스를 역변환한다 */
function chartPoint(clientX, clientY) {
  const cv = $('#chartCanvas');
  if (!cv) return { x: 0, y: 0 };
  const rect = cv.getBoundingClientRect();
  if (land.on && land.mode === 'land') return { x: clientY - rect.top, y: rect.right - clientX };
  return { x: clientX - rect.left, y: clientY - rect.top };
}
function chartIdxFromX(x) {
  const m = chartMetrics(); if (!m || !m.plotW) return null;
  const frac = (x - m.padL) / m.plotW;
  return Math.max(0, Math.min(m.n - 1, Math.round(m.a + frac * (m.b - m.a))));
}
function chartIdxAt(clientX, clientY) {
  const p = chartPoint(clientX, clientY);
  return chartIdxFromX(p.x);
}
/* ── 업비트식 크로스헤어(v4.3.0): 탭하면 그 봉에 고정, 다른 봉을 탭하면 부드럽게 이동,
      같은 봉을 다시 탭하거나 초기화를 누르면 해제. 드래그하면 봉을 따라 실시간 이동 ──
   v4.5.5 · 세로선은 봉에 스냅하지만, 가로선·Y축 가격 배지는 ‘실제로 누른 Y좌표’의 가격을 따라간다. */
let crossTimer = 0;
function toggleCrosshair(idx, animate, y) {
  if (CH.pinned && CH.pinIdx === idx) {
    CH.hover = null; CH.pinned = false; CH.pinIdx = null;
    updateChartLegend(); scheduleDraw();
    return;
  }
  CH.pinned = true; CH.pinIdx = idx;
  moveCrosshair(idx, !!(animate && CH.hover && isNum(CH.hover.idx)), y);
}
/* 다른 봉을 탭하면 150ms 동안 부드럽게 옮겨간다(setTimeout 기반 — rAF 스로틀과 무관) */
function moveCrosshair(idx, animate, y) {
  const yv = isNum(y) ? y : null;
  const from = (CH.hover && isNum(CH.hover.idx)) ? CH.hover.idx : idx;
  clearTimeout(crossTimer);
  if (!animate || Math.abs(from - idx) < 0.4) {
    CH.hover = { idx, y: yv }; CH.pinIdx = idx;
    updateChartLegend(); scheduleDraw();
    return;
  }
  CH.pinIdx = idx;
  const t0 = Date.now(), dur = 150;
  const step = () => {
    const k = Math.min(1, Math.max(0, (Date.now() - t0) / dur));
    const e = 1 - Math.pow(1 - k, 3);
    CH.hover = { idx: from + (idx - from) * e, y: yv };
    updateChartLegend(); scheduleDraw();
    if (k < 1) crossTimer = setTimeout(step, 16);
    else {
      CH.hover = { idx, y: yv };
      updateChartLegend(); scheduleDraw();
    }
  };
  step();
}
/* X축 배지 표기 — 분봉은 MM/DD HH:mm, 그 위는 YYYY.MM.DD */
function crossTimeLabel(ts, range) {
  const k = tfMeta(range).kind;
  if (k === 'min') return md(ts) + ' ' + hm(ts);
  const p = tzParts(ts, dailyTzOf(CH.item || {}));
  return `${p.y}.${String(p.m).padStart(2, '0')}.${String(p.d).padStart(2, '0')}`;
}
/* 십자가 떠 있는 동안 보여주는 플로팅 카드 — 시·고·저·종가 + 전봉 대비 + 거래량 */
function updateChartTip() {
  const tip = $('#chartTip');
  if (!tip) return;
  const cs = CH.candles;
  if (!CH.hover || !isNum(CH.hover.idx) || !cs || cs.length < 1) { tip.hidden = true; return; }
  const m = chartMetrics();
  if (!m) { tip.hidden = true; return; }
  const n = cs.length;
  const i = Math.max(0, Math.min(n - 1, Math.round(CH.hover.idx)));
  const c = cs[i];
  if (!c) { tip.hidden = true; return; }
  const it = CH.item || {};
  const T = (s) => (window.ML ? ML.t(s) : s);
  const prev = i > 0 ? cs[i - 1].c : NaN;
  const pct = (isNum(prev) && prev) ? (c.c / prev - 1) * 100 : NaN;
  const cls = isNum(pct) ? (pct > 0 ? 'up' : pct < 0 ? 'down' : 'flat') : 'flat';
  const px = (v) => (isNum(v) ? chartPrice(it, v) : '–');
  tip.innerHTML = `<div class="ct-h"><span>${crossTimeLabel(c.t, CH.range)}</span><em class="${cls}">${isNum(pct) ? (pct > 0 ? '+' : '') + pct.toFixed(2) + '%' : ''}</em></div>` +
    `<div class="ct-g">` +
    `<span>${T('시가')}</span><b>${px(c.o)}</b>` +
    `<span>${T('고가')}</span><b class="up">${px(c.h)}</b>` +
    `<span>${T('저가')}</span><b class="down">${px(c.l)}</b>` +
    `<span>${T('종가')}</span><b class="${cls}">${px(c.c)}</b>` +
    `<span>${T('거래량')}</span><b>${isNum(c.v) && c.v > 0 ? fmtVol(c.v) : '–'}</b>` +
    `</div>`;
  tip.hidden = false;
  const wrapW = m.wrap.clientWidth || 320;
  const wrapH = m.wrap.clientHeight || 204;
  const x = m.padL + ((i - m.a) / Math.max(1e-6, m.b - m.a)) * m.plotW;
  const y = isNum(CH.hover.y) ? Math.min(CH.hover.y, wrapH - 10) : wrapH * 0.5;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  /* Y축 가격 배지 자리(padR)는 비워 둔다 — 카드가 가격 배지를 가리지 않게 */
  const maxRight = wrapW - (m.padR || 0) - 4;
  let left = x + 14;
  if (left + tw > maxRight) left = x - tw - 14;
  if (left < 4) left = 4;
  if (left + tw > maxRight) left = Math.max(4, maxRight - tw);
  let top = y + 12;
  if (top + th > wrapH - 4) top = y - th - 12;
  if (top < 4) top = 4;
  tip.style.left = Math.round(left) + 'px';
  tip.style.top = Math.round(top) + 'px';
}
let chartEventsBound = false;
function bindChartEvents() {
  const cv = $('#chartCanvas');
  if (!cv) return;
  cv.addEventListener('pointerdown', (e) => {
    if (!CH.view) return;
    /* 그리기 도구가 켜져 있으면 팬·십자가 대신 그리기 입력만 받는다 */
    if (CH.drawTool) { drawPointerDown(e, chartPoint(e.clientX, e.clientY)); return; }
    /* v4.7.0 · 일반 모드에서도 그려 둔 도형(선·핸들 18px 이내)을 잡으면 선택해서 끈다 */
    if (CH.drawList.length) {
      const pt0 = chartPoint(e.clientX, e.clientY);
      const hit = drawHitTest(pt0.x, pt0.y);
      if (hit) { drawPick(e, pt0, hit); return; }
    }
    try { cv.setPointerCapture(e.pointerId); } catch (_) {}
    const pt = chartPoint(e.clientX, e.clientY);
    CH.pointers.set(e.pointerId, { x: pt.x, y: pt.y });
    if (CH.pointers.size === 1) {
      const m = chartMetrics(); if (!m) return;
      // 십자가 고정돼 있으면 드래그는 십자가를 봉 따라 움직인다(업비트 방식). 아니면 1:1 팬.
      if (CH.pinned && CH.hover) CH.drag = { mode: 'cross', id: e.pointerId, x0: pt.x, y0: pt.y, moved: false };
      else CH.drag = { mode: 'pan', id: e.pointerId, x0: pt.x, y0: pt.y, a0: CH.view.a, b0: CH.view.b, moved: false };
    } else if (CH.pointers.size === 2) {
      const pts = Array.from(CH.pointers.values());
      const m = chartMetrics(); if (!m) return;
      const midX = (pts[0].x + pts[1].x) / 2;
      const frac = Math.max(0, Math.min(1, (midX - m.padL) / m.plotW));
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1;
      CH.pinch = { dist0: dist, span0: m.b - m.a, anchor: m.a + frac * (m.b - m.a), frac };
      CH.drag = { mode: 'pinch' };
      CH.hover = null; CH.pinned = false; CH.pinIdx = null;
      updateChartLegend(); scheduleDraw();
    }
  });
  cv.addEventListener('pointermove', (e) => {
    if (!CH.view) return;
    if (CH.drawDrag) { drawPointerMove(e); return; }
    if (CH.drawTool) {
      if (CH.drawing) drawPointerMove(e);
      return;
    }
    const pt = chartPoint(e.clientX, e.clientY);
    if (CH.pointers.has(e.pointerId)) CH.pointers.set(e.pointerId, { x: pt.x, y: pt.y });
    if (CH.pointers.size === 2 && CH.pinch) {
      const pts = Array.from(CH.pointers.values());
      const m = chartMetrics(); if (!m) return;
      const midX = (pts[0].x + pts[1].x) / 2;
      const frac = Math.max(0, Math.min(1, (midX - m.padL) / m.plotW));
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1;
      const n = CH.candles.length;
      const { minBars, maxBars } = chartBarRange(n);
      let ns = CH.pinch.span0 * (CH.pinch.dist0 / dist);
      ns = Math.max(minBars, Math.min(maxBars, ns));
      const na = CH.pinch.anchor - frac * ns;
      clampView(na, na + ns);
      updateChartLegend(); scheduleDraw();
      return;
    }
    const d = CH.drag;
    if (d && d.id === e.pointerId) {
      if (d.mode === 'pan') {
        const dx = pt.x - d.x0;
        if (Math.abs(dx) > 5 || Math.abs(pt.y - d.y0) > 5) d.moved = true;
        if (d.moved) {
          const m = chartMetrics(); if (!m) return;
          const span = d.b0 - d.a0;
          const shift = -(dx / m.plotW) * span;
          clampView(d.a0 + shift, d.b0 + shift);
          if (CH.hover || CH.pinned) { CH.hover = null; CH.pinned = false; CH.pinIdx = null; }
          updateChartLegend();
          scheduleDraw();
        }
      } else if (d.mode === 'cross') {
        if (Math.abs(pt.x - d.x0) > 3 || Math.abs(pt.y - d.y0) > 3) d.moved = true;
        const idx = chartIdxFromX(pt.x);
        if (idx != null) {
          const sameIdx = CH.hover && isNum(CH.hover.idx) && idx === Math.round(CH.hover.idx);
          const sameY = CH.hover && isNum(CH.hover.y) && Math.abs(CH.hover.y - pt.y) < 0.5;
          if (!sameIdx || !sameY) {
            CH.hover = { idx, y: pt.y };
            CH.pinned = true; CH.pinIdx = idx;
            updateChartLegend(); scheduleDraw();
          }
        }
      }
      return;
    }
    if (e.pointerType === 'mouse') {
      if (CH.pinned) return;               // 십자가 고정 중에는 마우스 호버가 십자가를 끌고 다니지 않는다
      const m = chartMetrics(); if (!m) return;
      const x = pt.x;
      const inPlot = x >= m.padL - 6 && x <= m.padL + m.plotW + 6;
      if (!inPlot) {
        if (CH.hover && !CH.pinned) { CH.hover = null; updateChartLegend(); scheduleDraw(); }
        return;
      }
      const idx = chartIdxFromX(x);
      if (idx == null) return;
      if (!CH.hover || CH.hover.idx !== idx || CH.hover.y !== pt.y) {
        CH.hover = { idx, y: pt.y };
        updateChartLegend(); scheduleDraw();
      }
    }
  });
  const onUp = (e, cancelled) => {
    if (CH.drawDrag) { CH.pointers.delete(e.pointerId); if (cancelled) { CH.drawDrag = null; scheduleDraw(); } else drawPointerUp(e); return; }
    if (CH.drawTool) { CH.pointers.delete(e.pointerId); if (cancelled) { CH.drawing = false; scheduleDraw(); } else drawPointerUp(e); return; }
    CH.pointers.delete(e.pointerId);
    const wasPinch = !!(CH.pinch || (CH.drag && CH.drag.mode === 'pinch'));
    if (CH.pointers.size < 2) CH.pinch = null;
    if (wasPinch) {
      CH.drag = null;
      if (CH.pointers.size === 1) {
        const rest = Array.from(CH.pointers.entries())[0];
        CH.drag = { mode: 'pan', id: rest[0], x0: rest[1].x, y0: rest[1].y, a0: CH.view?.a ?? 0, b0: CH.view?.b ?? 1, moved: true };
      }
      return;
    }
    const d = CH.drag;
    if (d && d.id === e.pointerId) {
      if (!cancelled && !d.moved && (d.mode === 'pan' || d.mode === 'cross')) {
        const pt = chartPoint(e.clientX, e.clientY);
        const idx = chartIdxFromX(pt.x);
        if (idx != null) toggleCrosshair(idx, true, pt.y);
      }
      CH.drag = null;
    }
  };
  cv.addEventListener('pointerup', (e) => onUp(e, false));
  cv.addEventListener('pointercancel', (e) => onUp(e, true));
  cv.addEventListener('pointerleave', (e) => {
    if (e.pointerType === 'mouse' && !CH.drag && CH.hover && !CH.pinned) { CH.hover = null; updateChartLegend(); scheduleDraw(); }
  });
  cv.addEventListener('wheel', (e) => {
    if (!CH.view) return;
    e.preventDefault();
    const m = chartMetrics(); if (!m) return;
    const pt = chartPoint(e.clientX, e.clientY);
    if (Math.abs(e.deltaX) > Math.abs(e.deltaY) * 1.2) {
      const span = CH.view.b - CH.view.a;
      const shift = (e.deltaX / m.plotW) * span;
      clampView(CH.view.a + shift, CH.view.b + shift);
      updateChartLegend(); scheduleDraw();
      return;
    }
    const frac = Math.max(0, Math.min(1, (pt.x - m.padL) / m.plotW));
    zoomAt(frac, e.deltaY > 0 ? 1.14 : 0.88);
  }, { passive: false });
  chartEventsBound = true;
}

/* ── 검색 ─────────────────────────────────────────────── */
const search = { q:'', seq:0, timer:null, remote:[], remoteQ:'', busy:false, kq:'' };

function matchItem(it, q) {
  const nq = norm(q);
  if (!nq) return false;
  const extra = window.ML ? ML.itemNames(it) : [];
  const hay = [it.ko, it.en, it.tk, it.id, ...(it.al || []), ...extra].map(norm);
  if (hay.some(h => h.includes(nq))) return true;
  if (choHit([it.ko, it.en, ...(it.al || [])], q)) return true;
  return false;
}

function searchCatalog(q) {
  const nq = norm(q);
  const items = allItems();
  const scored = [];
  for (const it of items) {
    const ko = norm(it.ko), tk = norm(it.tk), en = norm(it.en);
    const als = (it.al || []).map(norm);
    // 한국어·영문·중문·일문 이름 어느 쪽으로 쳐도 같은 종목이 걸린다
    const loc = (window.ML ? ML.itemNames(it) : []).map(norm).filter(n => n && n !== ko && n !== tk && n !== en);
    let s = 0;
    // 별칭(US30 → 다우 선물 등) 정확 일치를 티커 접두 일치(US30Y 등)보다 우선
    if (ko === nq || tk === nq || als.includes(nq) || loc.includes(nq)) s = 100;
    else if (ko.startsWith(nq) || tk.startsWith(nq) || als.some(a => a.startsWith(nq)) || loc.some(n => n.startsWith(nq))) s = 80;
    else if (ko.includes(nq) || tk.includes(nq) || en.includes(nq) || als.some(a => a.includes(nq)) || loc.some(n => n.includes(nq))) s = 60;
    else if (choHit([it.ko, it.en, ...(it.al || [])], q)) s = 40;
    if (s) scored.push({ it, s });
  }
  scored.sort((a, b) => b.s - a.s);
  /* 같은 코인이 검색 결과에 한 번만 나오게 — 점수가 높은 쪽을 남긴다 */
  const out = [], seenCoin = new Set();
  for (const x of scored) {
    const it = x.it;
    if (it.cat === 'coin') {
      const sym = String(it.key || it.tk || it.id);
      if (seenCoin.has(sym)) continue;
      seenCoin.add(sym);
    }
    out.push(it);
    if (out.length >= 12) break;
  }
  return out;
}

async function loadKrx() {
  if (state.krx) return state.krx;
  try {
    const r = await withTimeout(fetch('data/krx.json', { cache:'force-cache' }), 8000, '종목목록');
    state.krx = await r.json();
  } catch (_) { state.krx = []; }
  return state.krx;
}
function searchKrx(q, known) {
  if (!state.krx || !state.krx.length) return [];
  const nq = norm(q);
  const isCho = /^[ㄱ-ㅎ]+$/.test(q);
  const isCode = /^\d{3,6}$/.test(nq);
  const out = [];
  for (const [code, name, mk] of state.krx) {
    if (known.has(code)) continue;
    let hit = false;
    if (isCode) hit = code.startsWith(nq);
    else if (isCho) hit = chosung(name).startsWith(q);
    else hit = norm(name).includes(nq);
    if (hit) {
      out.push({ code, name, mk });
      if (out.length >= 10) break;
    }
  }
  return out;
}

function remoteQuery(q) {
  return /^[a-zA-Z0-9.\-^=]{1,12}$/.test(q.trim());
}
/* v4.6.0 · 원격 검색 대상 — 티커(영문)뿐 아니라 '모더나'·'팔란티어' 같은 한글 종목명도 */
function remoteEligible(q) {
  const s = String(q || '').trim();
  if (s.length < 2) return false;
  return remoteQuery(s) || /[가-힣]/.test(s);
}
async function searchYahoo(q) {
  const url = `https://query1.finance.yahoo.com/v1/finance/search?q=${encodeURIComponent(q)}&quotesCount=12&newsCount=0&listsCount=0&enableFuzzyQuery=true`;
  const txt = await jinaFetch(url);
  const j = parseJsonText(txt, '{"explains"');
  return (j.quotes || [])
    .filter(x => ['EQUITY','ETF','INDEX','CRYPTOCURRENCY','FUTURE','CURRENCY'].includes(x.quoteType))
    .slice(0, 10)
    .map(x => ({ sym: x.symbol, name: x.longname || x.shortname || x.symbol, disp: x.exchDisp || '', type: x.quoteType || '', kind: 'yh', nat: '' }));
}
/* 네이버 증권 자동완성 — 한글 종목명으로 미국주식·ETF까지 (워커 /proxy 경유, CORS 통과) */
async function searchNaver(q) {
  const u = 'https://ac.stock.naver.com/ac?q=' + encodeURIComponent(q) + '&target=stock,worldstock,etf,index';
  const j = await getJSON(CF_PROXY + '/proxy?url=' + encodeURIComponent(u) + '&ct=120', 6000);
  const items = (j && j.items) || [];
  return items.filter(x => x && x.code && x.name).slice(0, 10).map(x => {
    const dom = x.nationCode === 'KOR' || /^KOS|^KONEX/.test(x.typeCode || '');
    return {
      sym: x.code,
      name: x.name,
      disp: dom ? (x.typeCode === 'KOSDAQ' ? '코스닥' : x.typeCode === 'KOSPI' ? '코스피' : (x.typeName || '')) : (x.typeCode || ''),
      type: dom ? 'KRX' : (x.category === 'etf' ? 'ETF' : 'EQUITY'),
      kind: dom ? 'kr' : 'yh',
      nat: x.nationName || '',
    };
  });
}
/* 야후 + 네이버 자동완성을 병렬로 받아 기호(symbol) 중복을 제거 */
async function remoteSearch(q) {
  const jobs = [];
  if (remoteQuery(q)) jobs.push(searchYahoo(q).catch(() => []));
  jobs.push(searchNaver(q).catch(() => []));
  const out = [], seen = new Set();
  for (const arr of await Promise.all(jobs)) {
    for (const x of arr) {
      const k = String(x.sym || '').toUpperCase();
      if (!k || seen.has(k)) continue;
      seen.add(k); out.push(x);
    }
  }
  return out.slice(0, 12);
}

function renderSearch() {
  const body = $('#searchBody');
  const q = search.q.trim();
  if (!q) {
    body.innerHTML = `
      ${state.recent.length ? `<div class="sgroup">최근 검색</div><div class="chips">${state.recent.map(r => `<button class="chip" data-q="${r}">${r}</button>`).join('')}</div>` : ''}
      <div class="sgroup">인기 검색</div>
      <div class="chips">${['코스피','삼성전자','엔비디아','비트코인','원/달러','금','나스닥','테슬라','미국채 10년'].map(r => `<button class="chip" data-q="${r}">${r}</button>`).join('')}</div>
      <div class="sempty">종목명·티커(예: NVDA)·종목코드(예: 005930)로 찾을 수 있어요.<br>초성 검색도 됩니다. <b>ㅅㅅㅈㅈ</b></div>`;
    body.onclick = (e) => {
      const b = e.target.closest('[data-q]');
      if (b) { $('#searchInput').value = b.dataset.q; onSearchInput(b.dataset.q); }
    };
    return;
  }

  const local = searchCatalog(q);
  const known = new Set(local.map(i => i.key));
  const krx = searchKrx(q, known);

  let html = '';
  if (local.length) {
    html += `<div class="sgroup">시세 종목</div>` + local.map(it => searchRowCatalog(it)).join('');
  }
  if (krx.length) {
    html += `<div class="sgroup">국내 종목</div>` + krx.map(r => {
      const q2 = state.quotes['kx:' + r.code];
      const mkLabel = r.mk === 'KS' ? '코스피' : r.mk === 'KQ' ? '코스닥' : 'ETF';
      const ch = q2 && isNum(q2.pc) ? dirOf(q2.pc) : 'flat';
      return `<button class="row plain" data-krx="${r.code}" data-name="${r.name}" type="button">
        <div class="r-main">
          <div class="r-name"><span>${r.name}</span></div>
          <div class="r-meta"><span class="badge kr">${mkLabel}</span><span class="r-tk">${r.code}</span></div>
        </div>
        <div class="r-price">
          <span class="px ${ch}">${q2 && isNum(q2.p) ? fmt(q2.p, 0) + '원' : '<span style="color:var(--tx-3);font-size:12px;font-weight:600">조회</span>'}</span>
          <span class="chg ${ch}">${q2 && isNum(q2.pc) ? (q2.pc > 0 ? '▲ ' : q2.pc < 0 ? '▼ ' : '') + Math.abs(q2.pc).toFixed(2) + '%' : ''}</span>
        </div>
      </button>`;
    }).join('');
    if (krx.length) prefetchKrx(krx.map(r => r.code));
  }
  if (remoteEligible(q)) {
    const remoteShown = (search.remoteQ === q && search.remote.length)
      ? search.remote.filter(x => !(x.kind === 'kr' && krx.some(r => r.code === x.sym))) : [];
    html += `<div class="sgroup">한글 종목명 · 해외 종목 · ETF</div>`;
    if (search.busy) html += `<div class="sloading"><span class="spinner"></span> 종목 찾는 중…</div>`;
    else if (search.remoteQ === q && remoteShown.length) {
      html += remoteShown.map(x => remoteRow(x)).join('');
    } else if (search.remoteQ === q && !search.remote.length) {
      html += `<div class="sempty" style="padding:18px">검색 결과가 없어요.</div>`;
    } else {
      html += `<div class="sloading"><span class="spinner"></span> 종목 찾는 중…</div>`;
    }
  }
  if (!local.length && !krx.length && !remoteEligible(q)) {
    html += `<div class="sempty">‘${q}’ 검색 결과가 없어요.<br><b>티커</b>(예: AAPL)나 <b>종목코드</b>(예: 005930)로도 찾아보세요.</div>`;
  }
  body.innerHTML = html;

  body.onclick = (e) => {
    const row = e.target.closest('.row');
    if (!row) return;
    if (row.dataset.id) { openSheet(row.dataset.id); return; }
    if (row.dataset.krx) { openKrx(row.dataset.krx, row.dataset.name); return; }
    /* v4.6.0 · 네이버 자동완성의 국내 종목은 종목코드로 바로 연다 */
    if (row.dataset.kind === 'kr') { openKrx(row.dataset.sym, row.dataset.name); return; }
    if (row.dataset.sym) { openYahoo(row.dataset.sym, row.dataset.name, row.dataset.disp, row.dataset.type); }
  };
}

function searchRowCatalog(it) {
  const q = state.quotes[it.id];
  const ch = changePair(it, q);
  const badge = it.badge || 'ETC';
  const badgeCls = { KRX:'kr', US:'us', FUT:'fut', COIN:'coin', BOND:'bond', CMD:'cmd', FX:'kr', ETF:'etf' }[badge] || '';
  return `<button class="row plain" data-id="${it.id}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${nm(it)}</span></div>
      <div class="r-meta"><span class="badge ${badgeCls}">${badge}</span><span class="r-tk">${it.tk}</span></div>
    </div>
    <div class="r-price"><span class="px ${ch.cls}">${pricePlainHTML(it, q)}</span><span class="chg ${ch.cls}">${isNum(q?.pc) ? (q.pc > 0 ? '▲ ' : q.pc < 0 ? '▼ ' : '') + Math.abs(q.pc).toFixed(2) + '%' : ''}</span></div>
  </button>`;
}
function remoteRow(x) {
  const typeLabel = x.type === 'KRX' ? '국내' : ({ EQUITY:'주식', ETF:'ETF', INDEX:'지수', CRYPTOCURRENCY:'코인', FUTURE:'선물', CURRENCY:'환율' }[x.type] || '');
  const name = x.name || x.sym;
  const meta = [x.disp, x.nat].filter(Boolean).join(' · ');
  return `<button class="row plain" data-sym="${escAttr(x.sym)}" data-name="${escAttr(name)}" data-disp="${escAttr(x.disp)}" data-type="${escAttr(x.type)}" data-kind="${escAttr(x.kind)}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${escAttr(name)}</span></div>
      <div class="r-meta"><span class="badge us">${typeLabel}</span><span class="r-tk">${escAttr(x.sym)}</span><span>${meta}</span></div>
    </div>
    <div class="r-price"><span class="px" style="font-size:13px;color:var(--tx-2)">${escAttr(x.sym)}</span></div>
  </button>`;
}
const escAttr = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (m) => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;' }[m]));

let krxPrefetchAt = {};
function prefetchKrx(codes) {
  const key = codes.join(',');
  if (krxPrefetchAt[key] && Date.now() - krxPrefetchAt[key] < 20000) return;
  krxPrefetchAt[key] = Date.now();
  jinaFetch(naverUrl('stk', codes.slice(0, 10))).then(txt => {
    applyNaver(parseNaver(txt), 'stk');
    if (search.q) renderSearch();
  }).catch(() => {});
}

function addSearchHistory(q) {
  q = q.trim();
  if (!q) return;
  state.recent = [q, ...state.recent.filter(x => x !== q)].slice(0, 6);
  LS.set(KEY.recent, state.recent);
}

/* v4.12.10 · 전역 검색 ✕ — 검색어가 있으면 '지우기', 비어 있으면 '검색 닫기' (항상 보인다) */
function syncSearchClear() {
  const b = $('#clearSearch'); if (!b) return;
  const has = !!String(search.q || '').length;
  b.hidden = false;
  b.setAttribute('aria-label', has ? '지우기' : '검색 닫기');
  b.title = has ? '지우기' : '검색 닫기';
}
function closeSearch() {
  search.q = ''; search.remote = []; search.remoteQ = '';
  clearTimeout(search.timer);
  const inp = $('#searchInput'); if (inp) inp.value = '';
  const back = (SEARCH_NAV.back && SEARCH_NAV.back !== 'search') ? SEARCH_NAV.back : 'home';
  setNav(back);
}
function onSearchInput(v) {
  search.q = v;
  syncSearchClear();
  clearTimeout(search.timer);
  renderSearch();
  const q = v.trim();
  if (!q || !remoteEligible(q)) return;
  search.timer = setTimeout(async () => {
    if (search.remoteQ === q && (search.remote.length || search.busy)) return;
    search.busy = true; renderSearch();
    try {
      const res = await remoteSearch(q);
      if (search.q.trim() !== q) return;
      search.remote = res; search.remoteQ = q;
    } catch (_) { search.remote = []; search.remoteQ = q; }
    finally { search.busy = false; if (search.q.trim() === q) renderSearch(); }
  }, 420);
}

/* ── 커스텀 종목 열기 ─────────────────────────────────── */
function ensureCustom(item) {
  state.custom[item.id] = item;
  LS.set(KEY.custom, state.custom);
  return item;
}
function openKrx(code, name) {
  const id = 'kx:' + code;
  if (state.custom[id]) return openSheet(id);
  const item = ensureCustom({
    id, ko: name, en: name, tk: code, cat:'stk', src:'nstk', key: code,
    dp: 0, unit:'KRW', badge:'KRX', mk:'KR', custom:true,
  });
  addSearchHistory(name);
  // 시세 먼저 받고 열기
  jinaFetch(naverUrl('stk', [code])).then(txt => { applyNaver(parseNaver(txt), 'stk'); paint(); }).catch(() => {});
  renderList();
  setTimeout(() => openSheet(id), 60);
}
function openYahoo(sym, name, exch, type) {
  const id = 'yh:' + sym;
  if (state.custom[id]) return openSheet(id);
  const isEtf = type === 'ETF';
  const item = ensureCustom({
    id, ko: name || sym, en: sym, tk: sym, cat: isEtf ? 'stk' : 'stk', src:'ysym', key: sym,
    dp: 2, unit: sym.endsWith('.KS') || sym.endsWith('.KQ') ? 'KRW' : 'USD', badge: exch && exch.length < 8 ? exch.toUpperCase() : 'US', mk:'US', custom:true,
  });
  addSearchHistory(name || sym);
  jinaFetch(`https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=1d&interval=5m`)
    .then(txt => {
      const j = parseJsonText(txt, '{"chart"');
      const m = j?.chart?.result?.[0]?.meta;
      if (!m || !isNum(m.regularMarketPrice)) return;
      const prev = num(m.chartPreviousClose) || num(m.previousClose);
      state.quotes[id] = {
        p: m.regularMarketPrice, prev,
        c: isNum(prev) ? m.regularMarketPrice - prev : NaN,
        pc: isNum(prev) && prev ? (m.regularMarketPrice / prev - 1) * 100 : NaN,
        open: NaN, high: num(m.regularMarketDayHigh), low: num(m.regularMarketDayLow),
        ts: m.regularMarketTime ? m.regularMarketTime * 1000 : Date.now(),
        src:'Yahoo', delayed:true, mst:'',
      };
      paint();
      if (item.unit === 'USD' && m.currency === 'KRW') item.unit = 'KRW';
    }).catch(() => {});
  renderList();
  setTimeout(() => openSheet(id), 60);
}

/* ── 공유 문구 ────────────────────────────────────────── */
function line(id, name, dp) {
  const it = itemById(id);
  const q = state.quotes[id];
  if (!it || !q || !isNum(q.p)) return null;
  const d = dp ?? dpOf(it, q.p);
  const cd = it.cat === 'coin' ? (Math.abs(q.c) < 10 ? 2 : Math.abs(q.c) < 100 ? 1 : 0) : d;
  const v = (PRE[it.unit] || '') + fmt(q.p, d) + (SUF[it.unit] || '');
  if (it.unit === 'PCT') {
    const bp = isNum(q.c) ? q.c * 100 : NaN;
    return `${name} ${fmt(q.p, 3)}% ${isNum(bp) ? (bp > 0 ? '▲' : bp < 0 ? '▼' : '–') + Math.abs(bp).toFixed(1) + 'bp' : ''}`.trim();
  }
  if (!isNum(q.pc)) return `${name} ${v}`;
  const ar = q.pc > 0 ? '▲' : q.pc < 0 ? '▼' : '–';
  return `${name} ${v} ${ar}${fmt(Math.abs(q.c), cd)} (${q.pc > 0 ? '+' : ''}${q.pc.toFixed(2)}%)`;
}
function buildShareText() {
  const now = state.lastOk || new Date();
  const L = [];
  L.push(`📈 ${now.getMonth()+1}/${now.getDate()} ${hm(now.getTime())} 실시간 시세`);
  L.push('');
  const block = (title, rows) => {
    const list = rows.filter(Boolean);
    if (!list.length) return;
    L.push(title);
    list.forEach(t => L.push('· ' + t));
    L.push('');
  };
  block('국내증시', [
    line('kospi','코스피'), line('kosdaq','코스닥'), line('kospi200','코스피200(현물)'),
  ]);
  block('미국증시', [
    line('spx','S&P500'), line('ixic','나스닥'), line('dji','다우'), line('rut','러셀2000'),
    line('sox','반도체(SOX)'), line('vix','VIX'),
  ]);
  block('📈 선물', [ line('nkf','닛케이 선물') ]);
  block('📈 미국 지수 CFD (인베스팅닷컴)', [
    line('nqf','나스닥100 (US TECH 100·CFD)'), line('esf','S&P500 (US 500·CFD)'), line('ymf','다우 (US 30·CFD)'),
  ]);
  block('일본 · 중국 · 대만', [ line('n225','닛케이225'), line('hsi','항셍'), line('twii','대만 가권'), line('ssec','상해종합') ]);
  const fxRows = [
    line('usdkrw','원/달러'),
    state.quotes.jpy100?.p ? line('jpy100','100엔') : null,
    line('eurkrw','유로'), line('cnykrw','위안'), line('dxy','달러인덱스'),
  ];
  block('💱 환율', fxRows);
  if (state.quotes.btc?.p) {
    const rows = ['btc','eth','xrp','sol','doge'].map(id => line(id, itemById(id)?.ko)).filter(Boolean);
    const usd = state.usd.btc, fx = state.quotes.usdkrw?.p;
    if (usd && fx && isNum(usd.p)) {
      const kimp = (state.quotes.btc.p / (usd.p * fx) - 1) * 100;
      rows.push(`김치프리미엄 ${kimp > 0 ? '+' : ''}${kimp.toFixed(2)}% · BTC $${fmt(usd.p, 0)}`);
    }
    block(`코인 (${state.quotes.btc?.src || '업비트'})`, rows);
  }
  const cmdRows = [];
  const w = line('wti','WTI'), b = line('brent','브렌트');
  if (w) cmdRows.push(w);
  if (b) cmdRows.push(b);
  const fx = state.quotes.usdkrw?.p;
  for (const id of ['gold','silver']) {
    const q = state.quotes[id];
    const nm = id === 'gold' ? '금' : '은';
    if (q && isNum(q.p)) {
      let s = `${nm} $${fmt(q.p, 2)}/oz`;
      if (id === 'gold' && fx) {
        const perG = (q.p * fx) / 31.1034768;
        s += ` (1돈 ${fmt(perG * 3.75, 0)}원)`;
      }
      if (isNum(q.pc)) s += ` ${q.pc > 0 ? '▲' : q.pc < 0 ? '▼' : '–'}${Math.abs(q.pc).toFixed(2)}%`;
      cmdRows.push(s);
    }
  }
  const cu = line('copper','구리');
  if (cu) cmdRows.push(cu);
  block('🛢️ 원자재', cmdRows);
  block('🏦 미국 금리', [ line('us10y','미국채10년'), line('us2y','미국채2년'), line('us30y','미국채30년') ]);
  L.push('출처 네이버금융 · CNBC · 업비트 · 코인베이스 · gold-api');
  return L.join('\n');
}

async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
  } catch (_) {}
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly','');
    ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;';
    document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, text.length);
    const ok = document.execCommand('copy');
    document.body.removeChild(ta);
    return ok;
  } catch (_) { return false; }
}

let toastTimer = null;
function toast(msg, ms) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.add('on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('on'), ms || 2100);
}
function openModal(text) {
  $('#modalText').value = text;
  $('#modalBack').hidden = false; $('#modal').hidden = false;
  setTimeout(() => { const ta = $('#modalText'); ta.focus(); ta.select(); }, 80);
}
function closeModal() { $('#modal').hidden = true; $('#modalBack').hidden = true; }

/* ── 설정 ─────────────────────────────────────────────── */
/* ── v4.8.29 · 글씨 크기 설정 (ml.fontScale) ──────────────────
   v4.11.4 · 보통을 한 단계 확대: 작게 0.96 · 보통 1.07 · 크게 1.15 · 아주 크게 1.23
   모든 CSS 규칙의 font-size(px) 선언을 '원래 값 × 배율' 로 다시 쓴다.
   상단 헤더(#hdr)·하단 6칸 탭바(.tabbar)·카테고리 탭(.tabs)은 제외해
   390px 화면에서 줄바꿈·넘침이 생기지 않게 한다. */
const FONT_SCALE_KEY = 'ml.fontScale';
const FONT_SCALES = { sm: 0.96, md: 1.07, lg: 1.15, xl: 1.23 };
const FONT_SCALE_LABEL = { sm: '작게', md: '보통', lg: '크게', xl: '아주 크게' };
const fontScale = { cur: 'md', ready: false };
function fsReadCur() {
  let v = '';
  try { v = String(localStorage.getItem(FONT_SCALE_KEY) || '').toLowerCase(); } catch (_) {}
  return FONT_SCALES[v] ? v : 'md';
}
function fsSkipSelector(sel) {
  return /\.tabbar|\.hdr\b|#hdr\b|\.hdr-|\.brand\b|\.brand-|\.langwrap|\.langbtn|\.langmenu|\.statusbar|\.tabs\b|\.tab\b|\.clock\b|\.live\b|\.icon-btn|\.alertbtn|\.alertdot|\.opnb\b/.test(String(sel || ''));
}
function fsScaleRules(rules, scale) {
  for (let i = 0; i < rules.length; i++) {
    const rule = rules[i];
    if (rule.cssRules) { try { fsScaleRules(rule.cssRules, scale); } catch (_) {} }
    const st = rule.style;
    if (!st) continue;
    if (rule.selectorText && fsSkipSelector(rule.selectorText)) continue;
    let base = rule.__fsBase;
    if (base === undefined) {
      const fs = st.fontSize;
      if (fs && /px$/i.test(fs)) {
        const n = parseFloat(fs);
        if (Number.isFinite(n)) { base = n; rule.__fsBase = n; }
      }
    }
    if (base !== undefined) st.fontSize = (Math.round(base * scale * 100) / 100) + 'px';
  }
}
function applyFontScale(v) {
  const key = FONT_SCALES[v] ? v : 'md';
  fontScale.cur = key;
  const scale = FONT_SCALES[key];
  document.documentElement.dataset.fs = key;
  try { localStorage.setItem(FONT_SCALE_KEY, key); } catch (_) {}
  let sheets = [];
  try { sheets = Array.from(document.styleSheets); } catch (_) {}
  for (const sheet of sheets) {
    let rules = null;
    try { rules = sheet.cssRules; } catch (_) { continue; }
    if (!rules) continue;
    try { fsScaleRules(rules, scale); fontScale.ready = true; } catch (_) {}
  }
  $$('[data-seg="fontScale"] button').forEach((b) => b.classList.toggle('on', b.dataset.val === key));
  return key;
}
function applySettings() {
  document.documentElement.dataset.theme = state.settings.theme;
  document.documentElement.dataset.colors = state.settings.colors;
  applyFontScale(fsReadCur());   /* v4.8.29 · 글씨 크기 복원(ml.fontScale) */
  $('#metaTheme')?.setAttribute('content', state.settings.theme === 'light' ? '#f4f6fa' : '#0b111e');
  $$('[data-seg="colors"] button').forEach(b => b.classList.toggle('on', b.dataset.val === state.settings.colors));
  $$('[data-seg="theme"] button').forEach(b => b.classList.toggle('on', b.dataset.val === state.settings.theme));
  /* v4.10.5 · [자동 | 수동] 2버튼 — 자동(5000) · 수동(0) */
  const isManual = state.settings.refresh === 0;
  $$('#refreshOpts button').forEach(b => b.classList.toggle('on', (Number(b.dataset.val) === 0) === isManual));
  const hint = $('#refreshHint');
  if (hint) hint.textContent = isManual
    ? '수동 모드예요. 오른쪽 위 새로고침 버튼을 누를 때만 갱신돼요.'
    : '자동 모드예요. 주식·선물·지수는 5초마다, 코인·해외 추정가는 WebSocket 실시간으로 갱신돼요.';
  LS.set(KEY.set, state.settings);
  if (sheetOpen) updateSheet();
  paint();
}
function bindSettings() {
  $$('[data-seg]').forEach(seg => {
    seg.onclick = (e) => {
      const b = e.target.closest('button[data-val]');
      if (!b) return;
      if (seg.dataset.seg === 'fontScale') {   /* v4.8.29 · 글씨 크기 — ml.fontScale 에 저장 */
        const k = applyFontScale(b.dataset.val);
        toast(`${AI_TXT('글씨 크기')}: ${AI_TXT(FONT_SCALE_LABEL[k])}`);
        return;
      }
      state.settings[seg.dataset.seg] = b.dataset.val;
      applySettings();
    };
  });
  $('#refreshOpts').onclick = (e) => {
    const b = e.target.closest('button[data-val]');
    if (!b) return;
    const val = Number(b.dataset.val) === 0 ? 0 : 5000;
    if (val === Number(state.settings.refresh)) { applySettings(); return; }
    state.settings.refresh = val;
    Object.values(SRC).forEach(s => { s.next = 0; s.last = 0; });
    fast.cnbcNext = 0; fast.cnbcBackoff = 0; fast.naverNext = 0;
    applySettings();
    if (val === 0) {
      /* 수동 — 자동 폴링·WebSocket 모두 정지 */
      closeUpbitWS(true); closeOkxWS(true); stopTick();
      toast('수동 모드로 바꿨어요 · 오른쪽 위 ↻ 를 누를 때만 갱신돼요');
    } else {
      scheduleTick(); kickCoinRealtime(400); kickOkxRealtime(400);
      toast('자동 모드로 바꿨어요 · 5초마다 갱신해요');
    }
    updateStatus();
  };
  $('#resetWatch').onclick = () => {
    state.watch = DEFAULT_WATCH.slice();
    LS.set(KEY.watch, state.watch);
    etfPersistWatch();
    renderList(); paint();
    syncWatchLabels();
    toast('관심종목을 기본값으로 되돌렸어요');
  };
  /* v4.8.20 · 설정 탭 '알림 설정 열기' — v480_widgets.js 의 알림 설정 모달을 그대로 연다 */
  const ab = $('#alertSetBtn');
  if (ab) ab.onclick = () => {
    try {
      const M = window.ML_V480;
      if (M && typeof M.openAlertSettings === 'function') M.openAlertSettings();
    } catch (_) {}
  };
  syncWatchLabels();
}

/* ═════════ 도구 탭 : 시장 심리 · 경제 캘린더 · 포트폴리오 · 안내 ═════════ */

/* ── 1. 시장 심리 ─────────────────────────────────────── */
const SENT = { fng:null, at:0, busy:false, err:'' };
const FNG_KO = { 'Extreme Fear':'극단적 공포', 'Fear':'공포', 'Neutral':'중립', 'Greed':'탐욕', 'Extreme Greed':'극단적 탐욕' };
const FNG_COL = (v) => v < 25 ? '#2f6ff6' : v < 45 ? '#3f9be0' : v < 55 ? '#8b95a7' : v < 75 ? '#f0a90b' : '#f6465d';
async function loadFng(force) {
  if (!force && SENT.fng && Date.now() - SENT.at < 300000) return;
  if (SENT.busy) return;
  SENT.busy = true;
  try {
    const j = await getJSON('https://api.alternative.me/fng/?limit=1', 8000);
    const d = j && Array.isArray(j.data) ? j.data[0] : null;
    if (!d) throw new Error('응답 없음');
    SENT.fng = { v: Number(d.value), cls: d.value_classification || '', ts: (Number(d.timestamp) * 1000) || Date.now() };
    SENT.err = ''; SENT.at = Date.now();
  } catch (e) { SENT.err = (e && e.message) || '불러오기 실패'; }
  finally { SENT.busy = false; renderSentiment(); }
}
function arcPath(cx, cy, r, a0, a1) {
  const px = (a) => [cx + r * Math.cos((a * Math.PI) / 180), cy + r * Math.sin((a * Math.PI) / 180)];
  const [x0, y0] = px(a0), [x1, y1] = px(a1);
  return `M${x0.toFixed(2)} ${y0.toFixed(2)} A${r} ${r} 0 0 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}
function gaugeHtml(v, label, color) {
  const val = Math.max(0, Math.min(100, Number(v)));
  const segs = [[180, 216, '#2f6ff6'], [216, 252, '#3f9be0'], [252, 288, '#8b95a7'], [288, 324, '#f0a90b'], [324, 360, '#f6465d']];
  const ang = 180 + val * 1.8;
  const cx = 64, cy = 62, r = 46;
  const nx = cx + (r - 9) * Math.cos((ang * Math.PI) / 180), ny = cy + (r - 9) * Math.sin((ang * Math.PI) / 180);
  return `<svg viewBox="0 0 128 72" class="gauge" aria-hidden="true">
    ${segs.map(([a0, a1, c]) => `<path d="${arcPath(cx, cy, r, a0, a1)}" fill="none" stroke="${c}" stroke-width="9" stroke-linecap="butt" opacity=".85"/>`).join('')}
    <line x1="${cx}" y1="${cy}" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" stroke="var(--tx)" stroke-width="2.4" stroke-linecap="round"/>
    <circle cx="${cx}" cy="${cy}" r="3.6" fill="var(--tx)"/>
    <text x="8" y="70" class="g-lb">0</text><text x="120" y="70" class="g-lb" text-anchor="end">100</text>
  </svg>
  <div class="g-val" style="color:${color}">${val}<em>${label}</em></div>`;
}
function vixZone(v) {
  if (!isNum(v)) return { txt:'–', cls:'' };
  if (v < 13) return { txt:'극단적 안정', cls:'down' };
  if (v < 17) return { txt:'안정', cls:'down' };
  if (v < 21) return { txt:'보통', cls:'' };
  if (v < 26) return { txt:'경계', cls:'up' };
  if (v < 33) return { txt:'공포', cls:'up' };
  return { txt:'극단적 공포', cls:'up' };
}
function renderSentiment() {
  const fb = $('#fngBox');
  if (fb) {
    if (SENT.fng) {
      fb.innerHTML = `<div class="sg-h">크립토 공포·탐욕${mlHelpBtn('fng')}${miniCapBtn('fng')}</div>` + gaugeHtml(SENT.fng.v, FNG_KO[SENT.fng.cls] || SENT.fng.cls, FNG_COL(SENT.fng.v)) +
        `<div class="sg-f">${mdhm(SENT.fng.ts)} 기준 · alternative.me</div>`;
    } else {
      fb.innerHTML = `<div class="sg-h">크립토 공포·탐욕${mlHelpBtn('fng')}${miniCapBtn('fng')}</div><div class="sg-empty">${SENT.busy ? '불러오는 중…' : (SENT.err ? '지금은 불러올 수 없어요' : '불러오는 중…')}</div>`;
    }
  }
  const vb = $('#vixBox');
  if (vb) {
    const q = state.quotes.vix;
    const z = vixZone(q && q.p);
    vb.innerHTML = `<div class="sg-h">증시 변동성 (VIX)${mlHelpBtn('vix')}${miniCapBtn('vix')}</div>` +
      `<div class="vix-val"><b class="${z.cls}">${q && isNum(q.p) ? fmt(q.p, 2) : '–'}</b><em class="${z.cls}">${q && isNum(q.p) ? z.txt : '시세 없음'}</em></div>` +
      `<div class="vix-bar"><span style="left:${q && isNum(q.p) ? Math.max(0, Math.min(100, (q.p / 40) * 100)).toFixed(0) : 0}%"></span></div>` +
      `<div class="sg-f">${q && isNum(q.pc) ? pctText(q.pc) + ' · ' : ''}CBOE · 0~40 구간</div>`;
  }
}

/* ── 2. 📅 증시 캘린더 (v4.5.0) ────────────────────────────
   data/calendar.json = GitHub Actions(.github/workflows/update-calendar.yml)가 하루 4회
   ForexFactory 주간 일정 JSON(ff_calendar_thisweek/nextweek)을 받아 KST 로 바꾸고,
   data/official.json 의 공식 확인 일정(한국거래소·한국은행·연준·BLS)을 병합해 커밋한 파일.
   · 화면은 이 파일 하나만 읽는다(외부 API 직접 호출 없음 → 차단·지연 없음, 오프라인은 서비스워커 캐시)
   · 공식 일정은 제목·설명이 4개 언어로 들어 있고, 지표 이름은 i18n-data.js 의 calTitles 표를 쓴다. */
const CAL = { data:null, at:0, busy:false, err:'', filter:'all', offMore:12, base:null, invHit:0, invAdded:0, cal:null };
const CAL_RANGE = 14;          // 오늘부터 14일치를 날짜별로, 그 뒤 공식 일정은 아래 '주요 공식 일정'으로
const CAL_FLAG = { USD: mlFlag('us'), EUR: mlFlag('eu'), GBP: mlFlag('gb'), JPY: mlFlag('jp'), CNY: mlFlag('cn'), KRW: mlFlag('kr'), KR: mlFlag('kr'),
  CAD: mlFlag('ca'), AUD: mlFlag('au'), NZD: mlFlag('nz'), CHF: mlFlag('ch'), ALL: '🌐' };
const CAL_BADGE = { USD:'us', EUR:'us', GBP:'us', CAD:'us', CHF:'us', AUD:'us', NZD:'us',
  JPY:'us', CNY:'us', KRW:'kr', KR:'kr', ALL:'' };

const CAL_L = {
  ko: { wd:['일','월','화','수','목','금','토'], today:'오늘', tomorrow:'내일', allDay:'종일',
    date:(m, d, w) => `${m}월 ${d}일 (${w})`, prev:'이전', fc:'예상', act:'실제', released:'발표',
    cnt:(n, h) => `일정 ${n}개 · 중요 ${h}개`, upd:(s) => `업데이트 ${s}`,
    none:'이 조건에 맞는 일정이 없어요', official:'📌 다음 주요 공식 일정', more:(n) => `공식 일정 ${n}개 더 보기`,
    loading:'일정을 불러오는 중…', fail:'일정을 불러오지 못했어요 · 잠시 후 다시 시도해 주세요', retry:'다시 시도',
    prevM:'이전 달', nextM:'다음 달', month:(y, m) => `${y}년 ${m}월`, todayBtn:'오늘', dayNone:'예정된 주요 일정이 없어요',
    viewUp:'전체 다가오는 일정 보기', upcoming:'다가오는 일정', holiday:'휴장', exdiv:'배당락',
    quietWeekend:'주말·휴장일로 오늘 주요 일정이 적어요 — 다음 주/다가오는 일정을 확인해 보세요' },
  en: { wd:['Sun','Mon','Tue','Wed','Thu','Fri','Sat'], today:'Today', tomorrow:'Tomorrow', allDay:'All day',
    date:(m, d, w) => `${['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m - 1]} ${d} (${w})`,
    prev:'Previous', fc:'Forecast', act:'Actual', released:'Released',
    cnt:(n, h) => `${n} events · ${h} high impact`, upd:(s) => `Updated ${s}`,
    none:'No events match this filter', official:'📌 Next official events', more:(n) => `Show ${n} more official events`,
    loading:'Loading the calendar…', fail:'Could not load the calendar. Please try again.', retry:'Retry',
    prevM:'Previous month', nextM:'Next month', month:(y, m) => `${['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m - 1]} ${y}`,
    todayBtn:'Today', dayNone:'No major events scheduled', viewUp:'View all upcoming events', upcoming:'Upcoming events', holiday:'Closed', exdiv:'Ex-div',
    quietWeekend:'Few major events today (weekend/holiday) — check next week / upcoming events' },
  zh: { wd:['周日','周一','周二','周三','周四','周五','周六'], today:'今天', tomorrow:'明天', allDay:'全天',
    date:(m, d, w) => `${m}月${d}日 (${w})`, prev:'前值', fc:'预期', act:'实际', released:'已公布',
    cnt:(n, h) => `日程 ${n}个 · 重要 ${h}个`, upd:(s) => `更新 ${s}`,
    none:'没有符合条件的日程', official:'📌 后续官方日程', more:(n) => `再显示${n}个官方日程`,
    loading:'正在加载日程…', fail:'无法加载日程，请稍后重试。', retry:'重试',
    prevM:'上个月', nextM:'下个月', month:(y, m) => `${y}年${m}月`, todayBtn:'今天', dayNone:'当天没有重要日程',
    viewUp:'查看全部即将到来的日程', upcoming:'即将到来的日程', holiday:'休市', exdiv:'除息',
    quietWeekend:'周末或休市日，今天重要日程较少 — 查看下周/即将到来的日程' },
  ja: { wd:['日','月','火','水','木','金','土'], today:'今日', tomorrow:'明日', allDay:'終日',
    date:(m, d, w) => `${m}月${d}日 (${w})`, prev:'前回', fc:'予想', act:'実績', released:'発表済み',
    cnt:(n, h) => `予定 ${n}件 · 重要 ${h}件`, upd:(s) => `更新 ${s}`,
    none:'条件に合う予定がありません', official:'📌 今後の公式予定', more:(n) => `公式予定をあと${n}件表示`,
    loading:'予定を読み込み中…', fail:'予定を読み込めませんでした。しばらくして再度お試しください。', retry:'再試行',
    prevM:'前の月', nextM:'次の月', month:(y, m) => `${y}年${m}月`, todayBtn:'今日', dayNone:'予定されている主な日程はありません',
    viewUp:'今後の日程をすべて見る', upcoming:'今後の日程', holiday:'休場', exdiv:'配当落ち',
    quietWeekend:'週末・休場日で今日の主な予定が少ないです — 来週/今後の予定を確認しましょう' },
};
function calLang() { return (window.ML && ML.lang()) || 'ko'; }
function calT() { return CAL_L[calLang()] || CAL_L.ko; }

/* 지표 이름 번역표 — i18n-data.js 의 calTitles [영문, 한국어, 中文, 日本語] */
const CAL_TMAP = new Map();
const CAL_REV = new Map();      // 한국어·중문·일문 제목 → 같은 행 (인베스팅 제목을 다국어로)
const CAL_NORM = (s) => String(s == null ? '' : s).toLowerCase().replace(/[^0-9a-z가-힣一-龥ァ-ヶぁ-ゖ]/g, '');
((window.ML_I18N_DATA && window.ML_I18N_DATA.calTitles) || []).forEach((r) => {
  if (!Array.isArray(r) || !r[0]) return;
  CAL_TMAP.set(r[0], r);
  for (const k of [r[1], r[2], r[3]]) if (k && !CAL_REV.has(CAL_NORM(k))) CAL_REV.set(CAL_NORM(k), r);
});
function calRowText(row, lang, fb) {
  if (!row) return fb;
  return lang === 'ko' ? (row[1] || fb) : lang === 'zh' ? (row[2] || fb) : lang === 'ja' ? (row[3] || fb) : (row[0] || fb);
}
/* v4.12.5 · 같은 제목 일정 구분 — 인베스팅 path 의 만기 표시(…-5y-2225 → 5년물, pboc-loan-prime-rate-1967 → 1년물) */
function invTermOf(v) {
  const p = String((v && v.path) || '').toLowerCase();
  const seg = p.split('/').pop() || '';
  const m = /-(\d{1,2})y-\d+$/.exec(seg);
  if (m) { const n = +m[1]; if (n > 0 && n <= 30) return n; }
  if (/loan-prime-rate/.test(seg)) return 1;
  return 0;
}
function calTermTxt(n) {
  const L = calLang();
  if (L === 'ko') return ` (${n}년물)`;
  if (L === 'zh' || L === 'ja') return ` (${n}年)`;
  return ` (${n}Y)`;
}
function calTitle(ev) {
  if (!ev) return '';
  const t = ev.title;
  let out;
  if (t && typeof t === 'object') out = t[calLang()] || t.ko || t.en || '';
  else {
    const lang = calLang();
    const row = CAL_TMAP.get(t) || CAL_REV.get(CAL_NORM(t));
    out = !row ? String(t || '') : calRowText(row, lang, t);
  }
  const term = ev.term ? +ev.term : 0;
  return term > 0 ? out + calTermTxt(term) : out;
}
/* 두 제목이 같은 지표인지? — 글자 2개 묶음(bigram) 겹침으로 0~1 점수 */
function calSim(a, b) {
  const x = CAL_NORM(a), y = CAL_NORM(b);
  if (!x || !y) return 0;
  if (x === y) return 1;
  if (x.length < 2 || y.length < 2) return x === y ? 1 : 0;
  const bg = (s) => { const m = new Map(); for (let i = 0; i < s.length - 1; i++) { const k = s.slice(i, i + 2); m.set(k, (m.get(k) || 0) + 1); } return m; };
  const A = bg(x), B = bg(y);
  let inter = 0, na = 0, nb = 0;
  A.forEach((v) => { na += v; }); B.forEach((v) => { nb += v; });
  A.forEach((v, k) => { const w = B.get(k); if (w) inter += Math.min(v, w); });
  return (2 * inter) / (na + nb);
}
function calNote(ev) {
  const n = ev && ev.note;
  if (!n || typeof n !== 'object') return '';
  return n[calLang()] || n.ko || '';
}
function dday(t) {
  const now = new Date();
  const d0 = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const d = new Date(t);
  const d1 = new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const n = Math.round((d1 - d0) / 86400000);
  if (n === 0) return '오늘';
  if (n === 1) return '내일';
  if (n > 1) return `D-${n}`;
  return `${-n}일 전`;
}
function calStartOfDay(ts) {
  const d = new Date(ts);
  return new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
}
function calHm(ev) { return ev.allDay ? '' : (ev.time || ''); }

async function loadCalendar(force) {
  if (CAL.busy) return;
  if (!force && CAL.data && Date.now() - CAL.at < 120000) { renderCalView(); return; }
  CAL.busy = true; CAL.err = '';
  if (!CAL.data) renderCalView();
  try {
    const url = 'data/calendar.json?v=' + VERSION + (force ? '&t=' + Date.now() : '');
    const r = await withTimeout(fetch(url, { cache: force ? 'reload' : 'default' }), 9000, '캘린더');
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const j = await r.json();
    const list = [];
    for (const e of (j.events || [])) {
      if (!e || !e.date) continue;
      const ts = Date.parse(e.kst || (e.date + 'T' + (e.time || '00:00') + ':00+09:00'));
      if (!Number.isFinite(ts)) continue;
      list.push(Object.assign({}, e, { ts }));
    }
    list.sort((a, b) => a.ts - b.ts || (a.official ? -1 : 1));
    CAL.base = list.map((e) => Object.assign({}, e));   // 실시간 머지의 원본(정적 일정)
    CAL.data = list;
    CAL.meta = { updatedAt: j.updatedAt || '', source: j.source || '' };
    CAL.at = Date.now();
    applyInvCal();
  } catch (e) {
    CAL.err = String((e && e.message) || e);
  }
  CAL.busy = false;
  renderCalView();
  if (state.nav === 'home') { renderHome(); renderCalendar(); }
}

/* ═════════ v4.7.0 · 인베스팅닷컴 실시간 경제 캘린더 ═════════
   Worker(/investing/calendar)가 kr.investing.com 의 __NEXT_DATA__ 에서 읽은
   그날 지표(이전·예상·**실제**·actualColor)를 30초마다 가져온다.
   ─ 포렉스팩토리 정적 일정(data/calendar.json)의 같은 날짜·시각·통화 항목에
     실제·예상 값을 채워 넣고(제목은 다국어 사전이 있는 정적 제목 유지),
   ─ 정적 일정에 없던 지표는 중요도 2 이상이거나 실제 값이 있을 때만 덧붙인다.
   ─ CAL.base 를 원본으로 두고 매번 새로 합성하므로 30초 갱신이 중복을 만들지 않는다. */
const INV = { data:null, at:0, busy:false, err:'', updated:'', fired:0 };

/* (날짜·시각·통화) 키가 인베스팅에 있으면 그 키는 인베스팅 값으로 갈아 끼운다 —
   정적 일정(포렉스팩토리)과 제목 언어가 달라 짝을 하나씩 맞추면 엉뚱한 지표에 실제 값이 붙고,
   같은 지표가 두 줄로 보인다. 그래서 키 단위로 통째 교체한다(오늘 날짜의 키만 해당).
   · 휴장·금통위처럼 시각만 있는 공식 일정(official)은 그대로 둔다.
   · 인베스팅 한국어 제목이 calTitles 사전에 있으면 그 영문 표준 제목을 써서 ko/en/zh/ja 로 번역된다. */
function applyInvCal() {
  if (!CAL.base) return;
  const inv = Array.isArray(INV.data) ? INV.data : [];
  CAL.invHit = 0; CAL.invAdded = 0;
  if (!inv.length) { CAL.data = CAL.base.map((e) => Object.assign({}, e)); return; }
  const keyOf = (ccy, date, time) => (ccy || '') + '|' + (date || '') + '|' + (time || '');
  const invByKey = new Map();
  for (const v of inv) {
    const k = keyOf(v.currency, v.date, v.time);
    if (!invByKey.has(k)) invByKey.set(k, []);
    invByKey.get(k).push(v);
  }
  const out = [];
  const swapped = new Set();
  const invRow = (v) => {
    const ts = v.ts || Date.parse(v.date + 'T' + v.time + ':00+09:00');
    if (!Number.isFinite(ts)) return null;
    const row = CAL_REV.get(CAL_NORM(v.event)) || CAL_REV.get(CAL_NORM(v.eventLong));
    return {
      date: v.date, time: v.time, kst: v.date + 'T' + v.time + ':00+09:00', ts,
      country: v.currency, title: row ? row[0] : (v.eventLong || v.event),
      impact: v.importance, previous: v.previous || '', forecast: v.forecast || '',
      actual: v.actual || '', actualColor: v.actualColor || '', inv: 1, added: 1,
      term: invTermOf(v),
    };
  };
  const emit = (k) => {
    if (swapped.has(k)) return;
    swapped.add(k);
    for (const v of invByKey.get(k) || []) {
      if (!(v.imp >= 2 || (v.actual && String(v.actual).trim()))) continue;
      const row = invRow(v);
      if (row) { out.push(row); CAL.invAdded++; }
    }
  };
  for (const e of CAL.base) {
    const k = keyOf(e.country, e.date, e.time);
    if (!invByKey.has(k) || e.official) { out.push(Object.assign({}, e)); continue; }
    emit(k);
  }
  /* 정적 일정에 아예 없던 시각·통화 키도 인베스팅에 있으면 추가 */
  for (const k of invByKey.keys()) emit(k);
  CAL.invHit = out.filter((e) => e.inv).length;
  out.sort((a, b) => a.ts - b.ts || (a.official ? -1 : 1));
  CAL.data = out;
}

async function loadInvCal(force) {
  if (INV.busy) return;
  if (!force && INV.at && Date.now() - INV.at < 25000) return;
  INV.busy = true;
  try {
    const slot = Math.floor(Date.now() / 30000);
    const r = await withTimeout(fetch(CF_PROXY + '/investing/calendar?slot=' + slot, { cache: 'no-store' }), 9000, '경제 캘린더');
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const j = await r.json();
    if (!j || !j.ok) throw new Error(String((j && (j.error || j.status)) || 'no data'));
    INV.data = Array.isArray(j.events) ? j.events : [];
    INV.at = Date.now(); INV.err = ''; INV.updated = j.updated || ''; INV.fired = j.fired || 0;
    applyInvCal();
  } catch (e) {
    INV.err = String((e && e.message) || e);
  }
  INV.busy = false;
  if (state.nav === 'calendar') renderCalView();
  if (state.nav === 'home') { renderHome(); renderCalendar(); }
}

function calInRange(ev, from, to) { return ev.ts >= from && ev.ts < to; }
function calPass(ev, f) {
  if (f === 'high') return ev.impact === 'High';
  if (f === 'us') return ev.country === 'USD' || ev.country === 'US';
  if (f === 'kr') return ev.country === 'KR' || ev.country === 'KRW';
  if (f === 'etc') return !(ev.country === 'USD' || ev.country === 'US' || ev.country === 'KR' || ev.country === 'KRW');
  return true;
}
function calEvHtml(ev, now, idx) {
  const L = calT();
  const imp = ev.impact === 'High' ? 3 : ev.impact === 'Medium' ? 2 : 1;
  const fired = ev.actual != null && String(ev.actual).trim() !== '';
  const past = ev.ts < now;
  const tm = calHm(ev);
  const flag = CAL_FLAG[ev.country] || '🌐';
  const ticker = ev.tag || ev.country;
  const note = calNote(ev);
  /* 이전·예상·실제가 모두 없는 일정(휴장·개장·금통위처럼 시각만 있는 공식 일정)은 3열을 그리지 않는다 */
  const hasNums = fired || !!(ev.previous || ev.forecast);
  return `<div class="cev${imp === 3 ? ' hi' : ''}${past ? ' past' : ''}${ev.official ? ' off' : ''}" data-cev="${idx}" role="button" tabindex="0" aria-label="${escAttr(calTitle(ev))} 자세히 보기">
    <div class="cev-t">${tm ? `<b>${tm}</b><em>KST</em>` : `<b class="allday">${L.allDay}</b>`}</div>
    <div class="cev-b">
      <div class="cev-top">
        <span class="badge ${CAL_BADGE[ev.country] || ''}">${flag} ${ticker}</span>
        <span class="cev-st" aria-label="${imp}/3">${'★'.repeat(imp)}${'☆'.repeat(3 - imp)}</span>
        <span class="cev-go" aria-hidden="true">›</span>
        <span class="cev-ti">${calTitle(ev)}</span>
      </div>
      ${hasNums ? `<div class="cev-n">
        <span><i>${L.prev}</i><b>${ev.previous || '–'}</b></span>
        <span><i>${L.fc}</i><b>${ev.forecast || '–'}</b></span>
        <span class="cev-a${fired ? ' on' : ''}"><i>${L.act}</i><b>${fired ? ev.actual : '–'}</b>${fired ? `<em>${L.released}</em>` : ''}</span>
      </div>` : ''}
      ${note ? `<div class="cev-nt">${note}</div>` : ''}
    </div>
  </div>`;
}

function calPad2(n) { return (n < 10 ? '0' : '') + n; }
function calYmdOf(y, m, d) { return y + '-' + calPad2(m) + '-' + calPad2(d); }
/* v4.8.29 · 달력 상태 — 보고 있는 달(y·m) · 고른 날짜(sel) · mode('day'|'upcoming') */
function calEnsure() {
  if (CAL.cal) return CAL.cal;
  const t = new Date();
  CAL.cal = { y: t.getFullYear(), m: t.getMonth() + 1, sel: calYmdOf(t.getFullYear(), t.getMonth() + 1, t.getDate()), mode: 'day' };
  return CAL.cal;
}
function calDayEvents(ymdStr) {
  if (!CAL.data) return [];
  return CAL.data.filter((e) => e.date === ymdStr && calPass(e, CAL.filter)).sort((a, b) => a.ts - b.ts || (a.official ? -1 : 1));
}
/* 공식 일정 제목에서 휴장·배당락 배지 뽑기 */
function calDayBadge(evs) {
  const L = calT();
  for (const e of evs) {
    if (!e.official) continue;
    const t = e.title;
    const s = (t && typeof t === 'object') ? ((t.ko || '') + ' ' + (t.en || '')) : String(t || '');
    if (/휴장|폐장|holiday|closed|Market close/i.test(s)) return L.holiday;
    if (/배당락|Ex-dividend/i.test(s)) return L.exdiv;
  }
  return '';
}
function calGridHtml() {
  const L = calT();
  const cal = calEnsure();
  const nowD = new Date();
  const todayStr = calYmdOf(nowD.getFullYear(), nowD.getMonth() + 1, nowD.getDate());
  const y = cal.y, m = cal.m;
  const firstDow = new Date(y, m - 1, 1).getDay();
  const dim = new Date(y, m, 0).getDate();
  const total = Math.ceil((firstDow + dim) / 7) * 7;
  const byDay = new Map();
  if (CAL.data) {
    for (const e of CAL.data) {
      if (!e.date || !calPass(e, CAL.filter)) continue;
      if (!byDay.has(e.date)) byDay.set(e.date, []);
      byDay.get(e.date).push(e);
    }
  }
  let cells = '';
  for (let i = 0; i < total; i++) {
    const dnum = i - firstDow + 1;
    const dt = new Date(y, m - 1, dnum);
    const yy = dt.getFullYear(), mm = dt.getMonth() + 1, dd = dt.getDate();
    const key = calYmdOf(yy, mm, dd);
    const evs = byDay.get(key) || [];
    const inM = dnum >= 1 && dnum <= dim;
    /* 종류별 점 — 중요(금색) · 보통(파랑) · 낮음(회색) 이 있는 날에만 각각 하나씩 */
    const hasHi = evs.some((e) => e.impact === 'High');
    const hasMd = evs.some((e) => e.impact === 'Medium');
    const hasLo = evs.some((e) => !e.impact || e.impact === 'Low');
    const dots = (hasHi ? '<i class="dg hi"></i>' : '') + (hasMd ? '<i class="dg md"></i>' : '') + (hasLo ? '<i class="dg lo"></i>' : '');
    const bg = calDayBadge(evs);
    const selOn = cal.mode === 'day' && cal.sel === key;
    const cls = ['calg-cell', inM ? '' : 'out', key === todayStr ? 'today' : '', selOn ? 'sel' : ''].filter(Boolean).join(' ');
    cells += `<button type="button" class="${cls}" data-calday="${key}" aria-pressed="${selOn ? 'true' : 'false'}" aria-label="${escAttr(key)}${evs.length ? ` · ${evs.length}` : ''}">` +
      `<b class="calg-d">${dd}</b>${bg ? `<em class="calg-b">${escHtml(bg)}</em>` : ''}<span class="calg-dots">${dots}</span></button>`;
  }
  const wd = L.wd.map((w, i) => `<span class="calg-wd${i === 0 ? ' sun' : i === 6 ? ' sat' : ''}">${w}</span>`).join('');
  return `<section class="calg" id="calGrid" aria-label="${escAttr(L.month(y, m))}">
    <div class="calg-nav">
      <button type="button" class="calg-ar" id="calPrevM" aria-label="${escAttr(L.prevM)}">${mlSvg('chev-left', '', 15)}</button>
      <b class="calg-title" id="calTitle">${escHtml(L.month(y, m))}</b>
      <button type="button" class="calg-ar" id="calNextM" aria-label="${escAttr(L.nextM)}">${mlSvg('chev-right', '', 15)}</button>
      <button type="button" class="calg-today" id="calToday">${escHtml(L.todayBtn)}</button>
    </div>
    <div class="calg-wds">${wd}</div>
    <div class="calg-grid">${cells}</div>
  </section>`;
}
function calMonthShift(delta) {
  const cal = calEnsure();
  let y = cal.y, m = cal.m + delta;
  if (m < 1) { m = 12; y -= 1; } else if (m > 12) { m = 1; y += 1; }
  cal.y = y; cal.m = m;
  const ym = y + '-' + calPad2(m);
  if (cal.sel && String(cal.sel).slice(0, 7) !== ym) { cal.sel = null; cal.mode = 'upcoming'; }
  renderCalView();
}
function calPickDay(ymdStr) {
  const mt = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(ymdStr || ''));
  if (!mt) return;
  const cal = calEnsure();
  cal.y = +mt[1]; cal.m = +mt[2]; cal.sel = ymdStr; cal.mode = 'day';
  renderCalView();
}
function calGoToday() {
  const t = new Date();
  CAL.cal = { y: t.getFullYear(), m: t.getMonth() + 1, sel: calYmdOf(t.getFullYear(), t.getMonth() + 1, t.getDate()), mode: 'day' };
  renderCalView();
}
function renderCalView() {
  const host = $('#calBody');
  if (!host) return;
  const L = calT();
  const now = Date.now();
  const day0 = calStartOfDay(now);
  const to = day0 + CAL_RANGE * 864e5;
  const cal = calEnsure();

  if (!CAL.data) {
    host.innerHTML = `<div class="calv-msg">${CAL.err ? AI_TXT(L.fail) + `<button class="ghost" id="calRetry" type="button">${AI_TXT(L.retry)}</button>` : AI_TXT(L.loading)}</div>`;
    const rt = $('#calRetry');
    if (rt) rt.onclick = () => loadCalendar(true);
    $('#calSum') && ($('#calSum').textContent = '');
    return;
  }

  const inRange = CAL.data.filter((e) => calInRange(e, day0, to));
  const shown = inRange.filter((e) => calPass(e, CAL.filter));

  /* 상단 필터 칩의 개수 배지 */
  $$('#calChips [data-calf]').forEach((b) => {
    const f = b.dataset.calf;
    b.classList.toggle('on', f === CAL.filter);
    b.setAttribute('aria-pressed', f === CAL.filter ? 'true' : 'false');
    const n = inRange.filter((e) => calPass(e, f)).length;
    let cnt = b.querySelector('.cnt');
    if (!cnt) { cnt = document.createElement('span'); cnt.className = 'cnt'; b.appendChild(cnt); }
    cnt.textContent = String(n);
  });

  const sum = $('#calSum');
  const evs = [];
  const evHtml = (e) => { evs.push(e); return calEvHtml(e, now, evs.length - 1); };
  let html = calGridHtml();

  if (cal.mode === 'day' && cal.sel) {
    /* 선택한 날짜의 상세 일정 — 달력 날짜를 누르면 바로 여기만 바뀐다 */
    const arr = calDayEvents(cal.sel);
    const dt = new Date(cal.sel + 'T00:00:00+09:00');
    const dtitle = L.date(dt.getMonth() + 1, dt.getDate(), L.wd[dt.getDay()]);
    if (sum) sum.textContent = `${dtitle} · ${L.cnt(arr.length, arr.filter((e) => e.impact === 'High').length)}` +
      (INV.data ? ` · ${AI_TXT('인베스팅 실시간')}` : '');
    html += `<div class="calv-dayhead"><span>${dtitle}</span>${
      arr.length ? `<button class="ghost tiny" id="calShowUpcoming" type="button">${escHtml(L.viewUp)}</button>` : ''}</div>`;
    /* v4.10.1 · 주말·휴장일 등 오늘 일정이 0~3건뿐일 때 — 다음 주/다가오는 일정 바로가기 배너 */
    let _isToday = false;
    try { const nd = new Date(now + 9 * 3600e3); _isToday = cal.sel === calYmdOf(nd.getUTCFullYear(), nd.getUTCMonth() + 1, nd.getUTCDate()); } catch (_) {}
    if (_isToday && arr.length <= 3) {
      html += `<div class="calv-quiet"><div class="calv-quiet-msg">${escHtml(L.quietWeekend)}</div>` +
        `<button class="ghost wide" id="calShowUpcoming2" type="button">${escHtml(L.viewUp)}</button></div>`;
    }
    if (!arr.length) {
      html += `<div class="calv-empty"><div class="calv-msg">${escHtml(L.dayNone)}</div>` +
        `<button class="ghost wide" id="calShowUpcoming" type="button">${escHtml(L.viewUp)}</button></div>`;
    } else {
      html += arr.map(evHtml).join('');
    }
  } else {
    /* 다가오는 일정 전체 — 예전 14일 목록 + 이후 주요 공식 일정 */
    if (sum) sum.textContent = `${L.cnt(shown.length, shown.filter((e) => e.impact === 'High').length)}` +
      (INV.data ? ` · ${AI_TXT('인베스팅 실시간')}` : '') +
      (INV.data && INV.updated ? ` ${calStamp(INV.updated)}` : (CAL.meta && CAL.meta.updatedAt ? ` · ${L.upd(calStamp(CAL.meta.updatedAt))}` : ''));
    html += `<div class="calv-dayhead"><span>${escHtml(L.upcoming)}</span><button class="ghost tiny" id="calShowDay" type="button">${escHtml(L.todayBtn)}</button></div>`;
    if (!shown.length) {
      html += `<div class="calv-msg">${L.none}</div>`;
    } else {
      const byDay = new Map();
      for (const e of shown) {
        if (!byDay.has(e.date)) byDay.set(e.date, []);
        byDay.get(e.date).push(e);
      }
      const days = [...byDay.keys()].sort();
      for (const d of days) {
        const arr = byDay.get(d);
        const dt = new Date(d + 'T00:00:00+09:00');
        const d0 = calStartOfDay(dt.getTime());
        const rel = d0 === day0 ? L.today : d0 === day0 + 864e5 ? L.tomorrow : '';
        html += `<div class="calv-day${rel ? ' now' : ''}">
          <span>${L.date(dt.getMonth() + 1, dt.getDate(), L.wd[dt.getDay()])}</span>
          ${rel ? `<em>${rel}</em>` : ''}
          <b>${arr.length}</b>
        </div>`;
        html += arr.map(evHtml).join('');
      }
    }
    /* 14일 뒤 공식 일정 — 연말·연초 휴장, 금통위, FOMC 처럼 미리 알아야 하는 것들 */
    const later = CAL.data.filter((e) => e.official && e.ts >= to && calPass(e, CAL.filter)).sort((a, b) => a.ts - b.ts);
    if (later.length) {
      html += `<div class="calv-day rest"><span>${L.official}</span><b>${later.length}</b></div>`;
      html += later.slice(0, CAL.offMore).map(evHtml).join('');
      if (later.length > CAL.offMore) {
        html += `<button class="ghost wide" id="calOffMore" type="button">${L.more(Math.min(12, later.length - CAL.offMore))}</button>`;
      }
    }
  }
  host.innerHTML = html;
  /* 행을 누르면 그 지표의 요약 모달 — 행 객체는 DOM 에 직접 붙여 둔다(문자열 안에 넣지 않는다) */
  host.querySelectorAll('[data-cev]').forEach((el) => { el.__ev = evs[+el.dataset.cev] || null; });
  const more = $('#calOffMore');
  if (more) more.onclick = () => { CAL.offMore += 12; renderCalView(); };

  const foot = $('#calFoot');
  if (foot) foot.textContent = AI_TXT('발표 시각은 한국시간(KST)이에요. 일정·수치는 자동 수집이라 바뀔 수 있어요.') +
    (CAL.meta && CAL.meta.updatedAt ? ` · ${L.upd(calStamp(CAL.meta.updatedAt))}` : '');
}

function calStamp(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso).slice(0, 16).replace('T', ' ');
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getMonth() + 1}/${d.getDate()} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

/* 도구 탭 요약 — 다가오는 3건 + '전체 보기' */
function renderCalendar() {
  const el = $('#calList');
  if (!el) return;
  if (!CAL.data) {
    el.innerHTML = `<div class="sg-empty">${CAL.err ? AI_TXT('일정을 불러오지 못했어요') : AI_TXT('일정을 불러오는 중…')}</div>`;
    return;
  }
  const now = Date.now();
  const up = CAL.data.filter((e) => e.ts >= now - 10 * 60e3).slice(0, 3);
  if (!up.length) { el.innerHTML = `<div class="sg-empty">${AI_TXT('예정된 일정이 없어요')}</div>`; return; }
  el.innerHTML = up.map((e) => {
    const d = new Date(e.ts);
    const time = e.allDay ? calT().allDay : e.time;
    const imp = e.impact === 'High' ? 3 : e.impact === 'Medium' ? 2 : 1;
    return `<div class="cal-row">
      <div class="cal-dd"><b>${dday(e.ts)}</b><em>${d.getMonth() + 1}/${d.getDate()}</em></div>
      <div class="cal-main"><div class="cal-nm"><span class="badge ${CAL_BADGE[e.country] || ''}">${CAL_FLAG[e.country] || '🌐'} ${e.tag || e.country}</span>${calTitle(e)}</div>
        <div class="cal-sub">${time} ${e.allDay ? '' : 'KST'} · <span class="stars">${'★'.repeat(imp)}${'☆'.repeat(3 - imp)}</span></div></div>
    </div>`;
  }).join('');
}

/* ═════════ v4.8.0 · 📅 지표 요약 모달 ═════════
   캘린더 탭·홈 주요 일정의 지표 행을 누르면 — ① 무엇을 보는 지표인지 ② 실제/예상/이전 비교 해석
   ③ 시장 영향 요약을 한 장으로 보여 준다. 설명 사전(CAL_INFO)에 없는 지표는 숫자·중요도만 정리하고
   '해석 사전이 없다'고 솔직히 적는다(없는 설명을 지어내지 않는다). */
const CAL_M = {
  ko: { what: '무엇을 보는 지표인가요', cmp: '숫자 비교', impact: '시장 영향', note: '자동 수집한 값이라 잠시 뒤 바뀔 수 있어요. 투자 판단의 책임은 본인에게 있습니다.',
    before: '아직 발표 전이에요', beforeSub: '예상과 이전 값을 보고 미리 대비해 보세요.', above: '예상 상회', below: '예상 하회', inLine: '예상 부합',
    relHigh: '높았어요', relLow: '낮았어요', relSame: '같았어요', vsForecast: '예상', vsPrev: '이전', fcHigher: '높아요', fcLower: '낮아요', fcSame: '같아요',
    hotUp: '지표가 예상보다 강하면 금리가 더 오래 높게 유지될 수 있어 주식·채권엔 부담, 달러엔 우호적이에요.',
    hotDown: '지표가 예상보다 약하면 금리 인하 기대가 살아나 주식엔 우호적이에요. 다만 너무 빠른 악화는 침체 우려로 이어질 수 있어요.',
    coolUp: '실업·청구처럼 경기가 식는 신호가 강해지면 금리 인하 기대가 커져요(주식엔 단기 우호적).',
    coolDown: '고용이 예상보다 탄탄하면 금리 인하 기대가 줄어 주식엔 부담이 될 수 있어요.',
    neutral: '방향이 한쪽으로 정해지지 않는 지표라, 다른 지표와 같이 보는 게 좋아요.',
    close: '확인', more: '캘린더 전체 보기', release: '발표' },
  en: { what: 'What this indicator measures', cmp: 'Numbers', impact: 'Market impact', note: 'Collected automatically, so values can change. Investing decisions are your own.',
    before: 'Not released yet', beforeSub: 'Use the forecast and previous value to prepare.', above: 'Above forecast', below: 'Below forecast', inLine: 'In line',
    relHigh: 'was higher', relLow: 'was lower', relSame: 'was the same', vsForecast: 'forecast', vsPrev: 'previous', fcHigher: 'higher', fcLower: 'lower', fcSame: 'unchanged',
    hotUp: 'A stronger-than-expected reading can keep rates high for longer: a headwind for stocks and bonds, support for the dollar.',
    hotDown: 'A weaker reading revives rate-cut hopes, which tends to help stocks — unless the slowdown looks too fast.',
    coolUp: 'More layoffs or claims raise rate-cut expectations, which usually helps stocks short term.',
    coolDown: 'A resilient labour market trims rate-cut hopes, which can weigh on stocks.',
    neutral: 'Direction is not clear-cut for this one; read it with other releases.',
    close: 'Close', more: 'Open calendar', release: 'Released' },
};
function calM() { const l = calLang(); return l === 'ko' ? CAL_M.ko : CAL_M.en; }
/* _k 는 한국어·영어 제목에 같이 걸리는 정규식. 순서가 중요하다(근원 CPI 를 CPI 보다 먼저) */
const CAL_INFO = [
  { k: /근원\s*소비자물가|근원\s*CPI|core\s*cpi/i, hot: 1, cat: { ko: '물가', en: 'Inflation' },
    name: { ko: '근원 소비자물가 (Core CPI)', en: 'Core CPI' },
    what: { ko: '식품·에너지를 뺀 물가 상승률이에요. 잘 튀는 항목을 빼서 물가의 큰 흐름을 봅니다.', en: 'Inflation excluding food and energy — the trend least distorted by volatile prices.' },
    watch: { ko: '연준이 가장 중시하는 물가 지표예요. 발표 직후 나스닥·미 국채금리·달러가 크게 흔들립니다.', en: 'The Fed’s preferred inflation gauge; Nasdaq, Treasury yields and the dollar react immediately.' } },
  { k: /소비자물가|\bCPI\b/, hot: 1, cat: { ko: '물가', en: 'Inflation' },
    name: { ko: '소비자물가 (CPI)', en: 'CPI' },
    what: { ko: '소비자가 사는 물건·서비스 가격이 얼마나 올랐는지 보는 지표예요.', en: 'How much prices of goods and services consumers buy have risen.' },
    watch: { ko: '물가가 예상보다 강하면 금리 인하가 미뤄져 주식엔 부담, 달러엔 강세로 이어져요.', en: 'Hotter inflation delays rate cuts — a headwind for stocks and support for the dollar.' } },
  { k: /생산자물가|\bPPI\b|도매물가/, hot: 1, cat: { ko: '물가', en: 'Inflation' },
    name: { ko: '생산자물가 (PPI)', en: 'Producer prices (PPI)' },
    what: { ko: '공장에서 물건을 내보낼 때의 가격이에요. 소비자물가보다 1~2달 먼저 움직입니다.', en: 'Factory-gate prices; they usually move a month or two before consumer prices.' },
    watch: { ko: '생산자물가가 오르면 곧 소비자물가로 이어질 수 있어 금리·물가 경계심을 키워요.', en: 'Rising producer prices can pass through to consumers and raise rate worries.' } },
  { k: /\bPCE\b|개인소비지출/, hot: 1, cat: { ko: '물가', en: 'Inflation' },
    name: { ko: '개인소비지출 물가 (PCE)', en: 'PCE price index' },
    what: { ko: '미국 개인소비지출 물가예요. 연준이 물가 목표(2%)를 판단할 때 보는 대표 지표입니다.', en: 'The Fed’s headline inflation measure for its 2% target.' },
    watch: { ko: '연준이 보는 물가라 금리 전망에 직접 영향을 줍니다.', en: 'Directly shapes the Fed’s rate outlook.' } },
  { k: /비농업|non-?farm|고용보고서/i, hot: 1, cat: { ko: '고용', en: 'Jobs' },
    name: { ko: '미국 비농업 고용 (NFP)', en: 'US non-farm payrolls' },
    what: { ko: '미국 비농업 일자리가 한 달에 몇 개 늘었는지 보는 고용 지표예요.', en: 'How many non-farm jobs the US added in the month.' },
    watch: { ko: '고용이 예상보다 강하면 금리 인하 기대가 줄어 주식엔 부담이 될 수 있어요.', en: 'Strong hiring trims rate-cut hopes and can weigh on stocks.' } },
  { k: /\bADP\b/, hot: 1, cat: { ko: '고용', en: 'Jobs' },
    name: { ko: 'ADP 민간 고용', en: 'ADP employment' },
    what: { ko: '민간 고용조사 업체 ADP가 집계한 민간 일자리 변화예요. 비농업 고용의 미리보기로 봅니다.', en: 'Private payrolls from ADP, often read as a preview of non-farm payrolls.' },
    watch: { ko: '비농업 고용 발표 전에 시장 기대를 움직이는 참고 지표예요.', en: 'A warm-up that shifts expectations before the official payrolls report.' } },
  { k: /실업률|unemployment\s*rate/i, hot: -1, cat: { ko: '고용', en: 'Jobs' },
    name: { ko: '실업률', en: 'Unemployment rate' },
    what: { ko: '일할 의사가 있는데 일자리가 없는 사람의 비율이에요.', en: 'The share of people who want work but do not have a job.' },
    watch: { ko: '실업률이 오르면 금리 인하 기대가 커져요. 너무 빠르면 침체 우려로 주식이 흔들립니다.', en: 'Rising unemployment feeds rate-cut hopes, though a rapid rise can spark recession fears.' } },
  { k: /실업수당|unemployment\s*claims|claimant/i, hot: -1, cat: { ko: '고용', en: 'Jobs' },
    name: { ko: '신규 실업수당 청구', en: 'Jobless claims' },
    what: { ko: '새로 실업수당을 신청한 사람 수예요. 고용시장이 식는지 가장 빨리 보여 줍니다.', en: 'New claims for unemployment benefits — the fastest read on the labour market.' },
    watch: { ko: '청구가 늘면 고용 둔화 신호로 금리 인하 기대가 커져요.', en: 'More claims signal cooling hiring and lift rate-cut expectations.' } },
  { k: /\bGDP\b|국내총생산|\bGDPNow\b/i, hot: 1, cat: { ko: '성장', en: 'Growth' },
    name: { ko: '국내총생산 (GDP)', en: 'GDP' },
    what: { ko: '한 나라가 일정 기간에 만든 재화·서비스의 총량(경제 성장률)이에요.', en: 'Total goods and services an economy produced in the period.' },
    watch: { ko: '성장이 예상보다 강하면 경기엔 좋지만 금리 부담이 커질 수 있어요.', en: 'Stronger growth is good for the economy but can raise rate pressure.' } },
  { k: /소매판매|retail\s*sales/i, hot: 1, cat: { ko: '소비', en: 'Consumer' },
    name: { ko: '소매판매', en: 'Retail sales' },
    what: { ko: '소비자가 매장·온라인에서 쓴 돈의 변화예요. 미국 경제의 3분의 2가 소비입니다.', en: 'Changes in consumer spending; consumption is about two-thirds of the US economy.' },
    watch: { ko: '소비가 강하면 경기엔 긍정적이지만 금리 인하 기대는 줄어요.', en: 'Strong spending supports growth but trims rate-cut hopes.' } },
  { k: /\bPMI\b|\bISM\b|제조업\s*PMI|서비스업\s*PMI/, hot: 1, cat: { ko: '경기', en: 'Business' },
    name: { ko: '구매담당자 경기지수 (PMI)', en: 'PMI' },
    what: { ko: '구매담당자 설문으로 만든 경기 체감 지수예요. 50을 넘으면 확장, 아래면 위축입니다.', en: 'A survey of purchasing managers: above 50 means expansion, below means contraction.' },
    watch: { ko: '50을 경계로 경기 방향을 읽어요. 예상을 크게 웃돌면 경기 기대가 살아납니다.', en: 'Watch the 50 line; a big beat revives growth optimism.' } },
  { k: /필라델피아|엠파이어|empire\s*state|philly\s*fed|시카고\s*연준|리치먼드/i, hot: 1, cat: { ko: '경기', en: 'Business' },
    name: { ko: '지역 연준 제조업지수', en: 'Regional Fed manufacturing' },
    what: { ko: '지역 연방준비은행이 조사한 제조업 체감 지수예요. 0을 넘으면 확장입니다.', en: 'A regional Fed survey of manufacturers; above zero means expansion.' },
    watch: { ko: '미국 제조업 분위기를 이른 시점에 보여 줍니다.', en: 'An early read on US manufacturing sentiment.' } },
  { k: /소비자심리|consumer\s*sentiment|소비자신뢰|consumer\s*confidence|GfK|ZEW|ifo/i, hot: 1, cat: { ko: '소비', en: 'Consumer' },
    name: { ko: '소비자·기업 심리지수', en: 'Consumer / business sentiment' },
    what: { ko: '소비자·기업이 지금 경기와 앞날을 어떻게 느끼는지 설문한 지수예요.', en: 'Survey measures of how consumers and firms see the economy now and ahead.' },
    watch: { ko: '심리가 나빠지면 소비·투자가 줄 수 있어 주식엔 부담이에요.', en: 'Falling sentiment can cut spending and investment, weighing on stocks.' } },
  { k: /금리|정책금리|기준금리|\bFOMC\b|\bRate\b|금통위|MPC/i, hot: 1, cat: { ko: '금리', en: 'Rates' },
    name: { ko: '기준금리 결정', en: 'Policy rate decision' },
    what: { ko: '중앙은행이 정한 기준금리예요. 시장 금리·환율·주식의 출발점입니다.', en: 'The central bank’s policy rate — the anchor for market rates, FX and stocks.' },
    watch: { ko: '예상과 같아도 향후 금리 전망(점도표·기자회견) 문구에 시장이 크게 반응해요.', en: 'Even an expected hold can move markets through the guidance and press conference.' } },
  { k: /연설|speaks|기자회견|press\s*conference|연준의장|의장/i, hot: 0, cat: { ko: '금리', en: 'Rates' },
    name: { ko: '중앙은행 인사 발언', en: 'Central bank remarks' },
    what: { ko: '중앙은행 인사가 정책 방향을 말하는 자리예요. 숫자 지표가 아니라 말이 재료입니다.', en: 'Central bankers speaking about policy — words, not numbers, are the input.' },
    watch: { ko: '매파(긴축) 발언이면 금리 부담, 비둘기(완화) 발언이면 주식에 우호적이에요.', en: 'Hawkish remarks pressure stocks; dovish ones help them.' } },
  { k: /무역수지|trade\s*balance|경상수지|current\s*account/i, hot: 0, cat: { ko: '무역', en: 'Trade' },
    name: { ko: '무역수지', en: 'Trade balance' },
    what: { ko: '수출에서 수입을 뺀 금액이에요. 흑자면 벌어들인 돈이 많다는 뜻입니다.', en: 'Exports minus imports; a surplus means the country earned more than it spent.' },
    watch: { ko: '수출 회복은 그 나라 통화·주식에 긍정적이에요.', en: 'Improving exports support the currency and equities.' } },
  { k: /주택|housing|home\s*sales|건축허가|building\s*permits|NAHB/i, hot: 0, cat: { ko: '부동산', en: 'Housing' },
    name: { ko: '주택시장 지표', en: 'Housing market' },
    what: { ko: '주택 착공·허가·판매·가격처럼 부동산 시장의 온도를 보는 지표예요.', en: 'Housing starts, permits, sales and prices — the temperature of the property market.' },
    watch: { ko: '금리에 민감해서, 금리 전망이 바뀌면 주택 지표가 크게 출렁여요.', en: 'Rate-sensitive, so housing data swings with rate expectations.' } },
  { k: /원유|crude|천연가스|natural\s*gas|원유재고|API\s*Weekly/i, hot: 0, cat: { ko: '원자재', en: 'Commodities' },
    name: { ko: '원유·천연가스 재고', en: 'Oil & gas inventories' },
    what: { ko: '미국이 보관 중인 원유·휘발유·천연가스 재고량이에요.', en: 'US stockpiles of crude, gasoline and natural gas.' },
    watch: { ko: '재고가 늘면 유가엔 하락 압력, 줄면 상승 압력이에요.', en: 'More inventory pushes energy prices down; less pushes them up.' } },
  { k: /인플레이션\s*기대|inflation\s*expectations/i, hot: 1, cat: { ko: '물가', en: 'Inflation' },
    name: { ko: '인플레이션 기대', en: 'Inflation expectations' },
    what: { ko: '사람들이 앞으로 물가가 얼마나 오를 것으로 보는지예요.', en: 'How much people expect prices to rise in the future.' },
    watch: { ko: '기대 인플레이션이 오르면 금리 인하가 어려워져요.', en: 'Higher expectations make rate cuts harder.' } },
  { k: /고용변화|employment\s*change|payrolls/i, hot: 1, cat: { ko: '고용', en: 'Jobs' },
    name: { ko: '고용 변화', en: 'Employment change' },
    what: { ko: '그 나라의 일자리 수 변화예요.', en: 'The change in jobs for that economy.' },
    watch: { ko: '고용이 강하면 그 나라 통화가 강해지는 쪽이에요.', en: 'Stronger hiring tends to strengthen that country’s currency.' } },
  { k: /산업생산|industrial\s*production/i, hot: 1, cat: { ko: '경기', en: 'Business' },
    name: { ko: '산업생산', en: 'Industrial production' },
    what: { ko: '공장·광산·전력이 실제로 얼마나 생산했는지예요.', en: 'Actual output of factories, mines and utilities.' },
    watch: { ko: '생산이 늘면 경기 회복 신호예요.', en: 'Rising output is a recovery signal.' } },
];
function calInfoFor(ev) {
  const ko = calTitle(ev);
  const en = (ev && typeof ev.title === 'object') ? (ev.title.en || '') : String((ev && ev.title) || '');
  for (const it of CAL_INFO) { try { if (it.k.test(ko) || it.k.test(en)) return it; } catch (_) {} }
  return { hot: 0, cat: { ko: '일정', en: 'Event' }, name: { ko: ko, en: ko || 'Event' },
    what: { ko: '자동으로 모은 경제 일정이에요. 이 지표의 해석 사전은 아직 없어서 숫자와 중요도만 정리했어요.', en: 'A scheduled event. We do not have a dictionary entry yet, so only the numbers are summarised.' },
    watch: { ko: '중요도가 높은 일정일수록 발표 직후 시장이 크게 움직여요.', en: 'Higher-impact events tend to move markets more.' } };
}
/* 휴장·개장·금통위처럼 숫자 없이 시각만 있는 공식 일정 */
const CAL_OFFICIAL = { hot: 0, cat: { ko: '공식 일정', en: 'Official' }, name: { ko: '', en: '' },
  what: { ko: '휴장·개장·금통위처럼 숫자 없이 미리 알아 두어야 하는 공식 일정이에요.', en: 'An official schedule item such as a market holiday or opening, with no numbers.' },
  watch: { ko: '거래 시간이나 발표 일정이 바뀔 수 있으니 그날 계획에 미리 넣어 두세요.', en: 'Trading hours or release plans can shift, so keep it in mind for that day.' } };
function calNum(v) {
  const s = String(v == null ? '' : v).replace(/[,\s]/g, '').replace(/[−–]/g, '-');
  const m = s.match(/^(-?\d+(?:\.\d+)?)([KMBT])?/i);
  if (!m) return NaN;
  const sc = { k: 1e3, m: 1e6, b: 1e9, t: 1e12 }[String(m[2] || '').toLowerCase()] || 1;
  return parseFloat(m[1]) * sc;
}
function calUnitOf(v) {
  const s = String(v == null ? '' : v);
  if (/%/.test(s)) return '%';
  const m = s.match(/-?\d+(?:\.\d+)?\s*([KMBT])/i);
  return m ? m[1].toUpperCase() : '';
}
function calDiffTxt(d, unit) {
  const a = Math.abs(d);
  const body = a >= 100 ? Math.round(a).toLocaleString('ko-KR') : String(Math.round(a * 100) / 100);
  return (d > 0 ? '+' : '−') + body + (unit === '%' ? '%p' : (unit ? unit : ''));
}
/* 부호 없는 차이 — '예상보다 0.8%p 낮았어요' 처럼 쓰기 위해 */
function calDiffAbs(d, unit) {
  const a = Math.abs(d);
  const body = a >= 100 ? Math.round(a).toLocaleString('ko-KR') : String(Math.round(a * 100) / 100);
  return body + (unit === '%' ? '%p' : (unit ? unit : ''));
}
function calModalHtml(ev) {
  const L = calM();
  const lang = calLang() === 'ko' ? 'ko' : 'en';
  const info = (ev.official && !(ev.actual != null && String(ev.actual).trim() !== '') && !ev.previous && !ev.forecast) ? CAL_OFFICIAL : calInfoFor(ev);
  const TX = (o) => (o && (o[lang] || o.ko || o.en)) || '';
  const imp = ev.impact === 'High' ? 3 : ev.impact === 'Medium' ? 2 : 1;
  const fired = ev.actual != null && String(ev.actual).trim() !== '';
  const an = calNum(ev.actual), fn = calNum(ev.forecast), pn = calNum(ev.previous);
  const unit = calUnitOf(ev.actual) || calUnitOf(ev.forecast) || calUnitOf(ev.previous);
  const hasNums = fired || !!(ev.previous || ev.forecast);
  /* 예상·실제 비교 */
  const cmp = [];
  if (isNum(fn) && isNum(pn)) {
    const d = fn - pn;
    cmp.push(`${L.vsPrev} ${ev.previous} → ${L.vsForecast} ${ev.forecast}: ${d > 0 ? L.fcHigher : d < 0 ? L.fcLower : L.fcSame} (${calDiffTxt(d, unit)})`);
  } else if (isNum(fn)) {
    cmp.push(`${L.vsForecast} ${ev.forecast}`);
  } else if (isNum(pn)) {
    cmp.push(`${L.vsPrev} ${ev.previous}`);
  }
  let verdict = '', vcls = 'flat';
  if (isNum(an) && isNum(fn)) {
    const d = an - fn;
    const same = Math.abs(d) < 1e-9;
    verdict = same ? L.inLine : d > 0 ? L.above : L.below;
    vcls = same ? 'flat' : d > 0 ? 'up' : 'down';
    cmp.push(`${L.release} ${ev.actual} — ${L.vsForecast} ${ev.forecast}${lang === 'ko' ? '보다' : ' vs'} ${same ? L.relSame : `${calDiffAbs(d, unit)} ${d > 0 ? L.relHigh : L.relLow}`}`);
    if (isNum(pn) && Math.abs(an - pn) > 0) {
      cmp.push(`${L.vsPrev} ${ev.previous}${lang === 'ko' ? '보다' : ' vs'} ${calDiffAbs(an - pn, unit)} ${an > pn ? L.relHigh : L.relLow}`);
    }
  }
  /* 방향별 시장 영향 */
  let dir = '';
  if (isNum(an) && isNum(fn)) {
    const strong = an > fn;
    if (info.hot > 0) dir = strong ? L.hotUp : L.hotDown;
    else if (info.hot < 0) dir = strong ? L.coolDown : L.coolUp;
    else dir = L.neutral;
  } else dir = L.neutral;
  const flag = CAL_FLAG[ev.country] || '🌐';
  const ticker = ev.tag || ev.country || '';
  const nm = TX(info.name) || calTitle(ev);
  const realTitle = calTitle(ev);
  return `<div class="calm-head">
      <span class="badge ${CAL_BADGE[ev.country] || ''}">${flag} ${escHtml(ticker)}</span>
      <span class="cev-st" aria-label="${imp}/3">${'★'.repeat(imp)}${'☆'.repeat(3 - imp)}</span>
      <span class="calm-cat">${escHtml(TX(info.cat))}</span>
      ${verdict ? `<span class="calm-verdict ${vcls}">${verdict}</span>` : ''}
    </div>
    <h2 class="art-title calm-title" id="calModalTitle">${escHtml(realTitle)}</h2>
    ${nm && nm !== realTitle ? `<p class="calm-sub">${escHtml(nm)}</p>` : ''}
    ${hasNums ? `<div class="calm-nums">
      <div><i>${calT().prev}</i><b>${escHtml(ev.previous || '–')}</b></div>
      <div><i>${calT().fc}</i><b>${escHtml(ev.forecast || '–')}</b></div>
      <div class="on"><i>${calT().act}</i><b>${escHtml(fired ? ev.actual : '–')}</b></div>
    </div>` : ''}
    <section class="calm-sec"><h3>${L.what}</h3><p>${escHtml(TX(info.what))}</p></section>
    <section class="calm-sec"><h3>${L.cmp}</h3>
      ${cmp.length ? cmp.map((s) => `<p class="calm-line">${escHtml(s)}</p>`).join('')
        : `<p class="calm-line">${L.before} · ${L.beforeSub}</p>`}
    </section>
    <section class="calm-sec"><h3>${L.impact}</h3>
      <p>${escHtml(TX(info.watch))}</p>
      <p class="calm-dir">${escHtml(dir)}</p>
    </section>`;
}
function openCalModal(ev) {
  if (!ev) return;
  const m = $('#calModal'), b = $('#calBack'), body = $('#calModalBody');
  if (!m || !body) return;
  body.innerHTML = calModalHtml(ev);
  const when = $('#calModalWhen');
  if (when) {
    const d = new Date(ev.ts);
    const wd = calT().wd[d.getDay()];
    when.textContent = `${d.getMonth() + 1}.${d.getDate()}(${wd}) ${calHm(ev) || calT().allDay} KST`;
  }
  m.hidden = false;
  if (b) b.hidden = false;
  m.scrollTop = 0; body.scrollTop = 0;
}
function closeCalModal() {
  const m = $('#calModal'), b = $('#calBack');
  if (m) m.hidden = true;
  if (b) b.hidden = true;
}

/* ── 4. 개인정보처리방침 · 투자 유의 ─────────────────── */
const DOCS = {
  privacy: {
    title: '개인정보처리방침',
    body: `<p><b>마켓라이브는 회원가입도, 서버도 없습니다.</b> 관심종목·차트 설정·포트폴리오는 모두 이 기기(브라우저 localStorage)에만 저장되고 외부 서버로 보내지 않아요.</p>
<ul>
<li>수집하는 개인정보: 없음 (이름·전화번호·이메일·위치·연락처를 요구하지 않습니다)</li>
<li>기기 저장 항목: 관심종목, 탭·종목 순서, 표시 설정(테마·등락색·갱신주기), 차트 주기·보조지표, 최근 검색어, 설치 배너 닫기 여부, 시세 캐시, 개미 놀이터 닉네임·사주 입력값(생년월일·시간·성별·양력 기준)</li>
<li>전송되는 것: 종목 시세를 받기 위한 심볼(예: 005930, NVDA)만 시세 제공처에 요청돼요. 사용자를 식별하는 값은 보내지 않습니다</li>
<li>광고·분석 도구: 없음 (추적 스크립트·광고 SDK를 넣지 않았습니다)</li>
<li>보관·삭제: 앱 데이터 삭제 또는 브라우저 저장소 초기화로 언제든 전부 지워집니다</li>
<li>시세 제공처: 네이버 금융, CNBC, 업비트, 코인베이스, gold-api, Yahoo Finance, alternative.me</li>
</ul>
<p class="dim">문의: 앱을 설치한 사용자 본인이 직접 관리합니다.</p>`,
  },
  disclaimer: {
    title: '투자 유의 · 면책 안내',
    body: `<p><b>이 앱은 정보 제공용이며 투자 권유가 아닙니다.</b></p>
<ul>
<li>표시되는 시세는 각 제공처의 공개 데이터로, 지연·오류·누락이 있을 수 있어요.</li>
<li>주식·선물·지수는 5초 폴링, 코인·해외 추정가는 업비트·OKX WebSocket 실시간 기준이며 제공처 사정에 따라 지연될 수 있습니다.</li>
<li>선물 가격은 최근월물 기준이고, 계약월·만기일은 종목 상세에서 확인할 수 있어요.</li>
<li>기도예배당에 올린 기도 글·함께 기도와 투표는 익명 닉네임과 함께 공개 저장소(KV)에 보관되며, 사주 풀이는 재미용 참고 정보입니다.</li>
<li>이 앱의 정보로 인한 투자 판단과 결과의 책임은 사용자 본인에게 있습니다.</li>
</ul>
<p class="dim">© 마켓라이브 · 무료 공개 시세 기반</p>`,
  },
};
function openDoc(key) {
  const d = DOCS[key]; if (!d) return;
  $('#docTitle').textContent = d.title;
  $('#docBody').innerHTML = d.body;
  $('#docBack').hidden = false; $('#docModal').hidden = false;
}
function closeDoc() { $('#docModal').hidden = true; $('#docBack').hidden = true; }
function bindDocs() {
  /* v4.11.2 · 개인정보처리방침은 정적 페이지(privacy.html)로 연결 — 버튼인 경우에만 내부 모달 */
  const pb = $('#privacyBtn'), db = $('#disclaimerBtn');
  if (pb && pb.tagName === 'BUTTON') pb.onclick = () => openDoc('privacy');
  if (db) db.onclick = () => openDoc('disclaimer');
  const c = $('#docClose'), bk = $('#docBack');
  if (c) c.onclick = closeDoc;
  if (bk) bk.onclick = closeDoc;
}

/* ═════════ v4.11.2 · ✉️ 문의 · 오류 제보 · 제안 — 공개 메일 통일 + 1초 관리자 메시지 ═════════
   · 문의 메일: marketlive.kr@gmail.com (복사 · mailto)
   · 💬 1초 메시지: v480_widgets.js 의 Supabase feedback 바텀시트(window.__ML_FEEDBACK)를 연다
   · 관리자: #admin 해시 또는 설정 맨 아래 작은 '관리자' 링크 → window.__ML_ADMIN (비밀번호는 앱에 넣지 않는다) */
const CONTACT_EMAIL = 'marketlive.kr@gmail.com';
async function copyTextToClipboard(str) {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(str); return true; }
  } catch (_) {}
  try {
    const ta = document.createElement('textarea');
    ta.value = str; ta.setAttribute('readonly', '');
    ta.style.position = 'fixed'; ta.style.left = '-9999px'; ta.style.top = '0';
    document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, str.length);
    const ok = document.execCommand && document.execCommand('copy');
    ta.remove(); return !!ok;
  } catch (_) { return false; }
}
/* ═════════ v4.11.6 · 📷 홈 카드 1탭 미니 캡처 — 공포·탐욕 · VIX · 투자자 매매동향 (+ 위젯 한강 수온·김치프리미엄)
   · 카드 제목 옆 작은 [📷] 를 누르면 그 카드만 캡처 카드로 PNG 저장/공유 (window.__ML_MINI_CAP · 하단 🌐 https://marketlive.kr) */
function miniCapBtn(kind) {
  const lb = kind === 'fng' ? '크립토 공포·탐욕 캡처' : kind === 'vix' ? 'VIX 캡처' : kind === 'trend' ? '투자자 매매동향 캡처' : '캡처';
  return `<button type="button" class="capbtn mini sg-cap" data-minicap="${kind}" aria-label="${lb}" title="${lb}">${mlSvg('cam', '', 14)}</button>`;
}
function miniCapPayload(kind) {
  if (kind === 'fng') {
    if (!SENT.fng) return null;
    return { v: SENT.fng.v, label: FNG_KO[SENT.fng.cls] || SENT.fng.cls, col: FNG_COL(SENT.fng.v), ts: mdhm(SENT.fng.ts) };
  }
  if (kind === 'vix') {
    const q = state.quotes.vix; if (!q || !isNum(q.p)) return null;
    const z = vixZone(q.p);
    return { p: q.p, pc: q.pc, zone: z.txt, cls: z.cls };
  }
  if (kind === 'trend') {
    const D = MKT_TREND.data; if (!D) return null;
    const mk = (nm, d) => d ? { name: nm, date: trDate(d.d), vals: [['개인', trAmt(d.p)], ['외국인', trAmt(d.f)], ['기관', trAmt(d.o)]] } : null;
    const rows = [mk('코스피', D.kospi), mk('코스닥', D.kosdaq), mk('코스피200 선물', D.fut)].filter(Boolean);
    return rows.length ? { rows: rows } : null;
  }
  return null;
}
function bindMiniCap() {
  if (document.documentElement.dataset.mlMinicap === '1') return;
  document.documentElement.dataset.mlMinicap = '1';
  document.addEventListener('click', (e) => {
    const b = e.target && e.target.closest ? e.target.closest('[data-minicap]') : null; if (!b) return;
    const kind = b.getAttribute('data-minicap');
    if (kind === 'hangang' || kind === 'kimchi') return;    /* v480 위젯이 자기 카드로 직접 캡처 */
    e.preventDefault();
    const p = miniCapPayload(kind);
    if (!p) { toast('캡처할 값이 아직 없어요'); return; }
    try { if (window.__ML_MINI_CAP && window.__ML_MINI_CAP.show) window.__ML_MINI_CAP.show(kind, p); } catch (_) {}
  });
}
function bindVerTap() {
  /* ⚙️ 설정 탭 맨 아래 버전 숫자(v4.11.6) 5번 연속 탭 → 숨은 #admin 관제센터 진입 (일반 유저 노출 0) */
  const v = $('#verLine'); if (!v || v.dataset.mlVertap === '1') return;
  v.dataset.mlVertap = '1';
  let n = 0, last = 0;
  v.addEventListener('click', () => {
    const now = Date.now();
    if (now - last > 1800) n = 0;
    last = now; n += 1;
    if (n >= 5) {
      n = 0;
      try { if (window.__ML_ADMIN && window.__ML_ADMIN.open) window.__ML_ADMIN.open(); } catch (_) {}
    }
  });
}
function bindContact() {
  const cp = $('#contactCopyBtn');
  if (cp && cp.dataset.mlContact !== '1') {
    cp.dataset.mlContact = '1';
    cp.addEventListener('click', async () => {
      const ok = await copyTextToClipboard(CONTACT_EMAIL);
      toast(ok ? '📋 주소가 복사됐어요 · ' + CONTACT_EMAIL : '📋 주소를 길게 눌러 복사해 주세요 · ' + CONTACT_EMAIL, 2400);
      cp.classList.add('copied');
      setTimeout(() => { try { cp.classList.remove('copied'); } catch (_) {} }, 1600);
    });
  }
  const mb = $('#contactMsgBtn');
  if (mb && mb.dataset.mlContact !== '1') {
    mb.dataset.mlContact = '1';
    mb.addEventListener('click', () => {
      try { if (window.__ML_FEEDBACK && window.__ML_FEEDBACK.open) { window.__ML_FEEDBACK.open(); return; } } catch (_) {}
      try { location.href = 'mailto:' + CONTACT_EMAIL; } catch (_) {}
    });
  }
  const al = $('#adminLink');
  if (al && al.dataset.mlContact !== '1') {
    al.dataset.mlContact = '1';
    al.addEventListener('click', () => {
      try { if (window.__ML_ADMIN && window.__ML_ADMIN.open) { window.__ML_ADMIN.open(); return; } } catch (_) {}
      try { location.hash = '#admin'; } catch (_) {}
    });
  }
}

/* ⚙️ 설정 탭 (v4.8.20 · 예전 도구 탭) — 순수 앱 설정. 시장 심리는 홈, 부가 도구는 기타 탭으로 옮겼다 */
function renderTools() {
  renderCatOrder();
  updateInstallUI();
  syncWatchLabels();
}

/* 🎡 개미 놀이터 (v4.8.29 · 기타 탭 → 개미놀이터) — 위젯 슬롯(기도예배당·뇌동매매 브레이크·사주 투자운) · 공유
   (v4.8.29 · 중복이던 '주요 경제 일정' 카드는 캘린더 탭이 대신하므로 제거) */
function renderExtra() {
  updateInstallUI();
}

/* ═════════ v4.4.0 · 📲 홈 화면에 추가 (PWA 원클릭 설치) ═════════
   안드로이드 크롬·삼성인터넷은 beforeinstallprompt 의 deferredPrompt 를 잡아 두었다가
   버튼 한 번으로 설치 창을 띄운다. iOS 사파리·인앱 브라우저(카카오톡 등)는
   prompt() 가 없으므로 그 환경에 맞는 2줄 안내 모달을 보여준다. */
function isStandalone() {
  try {
    return !!(window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) || window.navigator.standalone === true;
  } catch (_) { return false; }
}
function updateInstallUI() {
  const standalone = isStandalone();
  const btn = $('#installBtn');
  if (btn) {
    btn.hidden = standalone;
    btn.innerHTML = `📲 ${AI_TXT('앱 설치')}`;
  }
  const card = $('#installCard');
  if (card) card.hidden = standalone;
}
/* 설치 완료 안내 — 안드로이드는 WebAPK 라 '앱 목록'에도 들어간다(홈 화면 바로가기와 다르다) */
let installDoneAt = 0;
function installDoneToast() {
  if (Date.now() - installDoneAt < 6000) return;   // prompt 수락 → appinstalled 로 두 번 뜨지 않게
  installDoneAt = Date.now();
  toast(AI_TXT('설치 완료! 바탕화면이나 앱 목록에서 마켓라이브를 열어보세요.'));
}
async function doInstall() {
  if (isStandalone()) { toast(AI_TXT('이미 앱으로 열고 있어요')); return; }
  const bip = window.__bip;
  if (bip && bip.prompt) {
    try {
      bip.prompt();
      const res = await bip.userChoice;
      window.__bip = null;
      updateInstallUI();
      if (res && res.outcome === 'accepted') {
        /* v4.8.3 · 안드로이드 앱 검사(Play Protect)·WebAPK 설치가 몇 초간 진행된다 */
        toast(AI_TXT('앱 검사가 잠시 진행된 뒤 설치가 완료돼요! 바탕화면이나 앱 목록에서 확인해 보세요.'), 4200);
      }
      return;
    } catch (_) {}
  }
  openInstallHelp();
}
function openInstallHelp() {
  const T = AI_TXT;
  const ua = String(navigator.userAgent || '');
  const ios = /iPhone|iPad|iPod/i.test(ua) || (navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1);
  const inapp = /KAKAOTALK|NAVER|Instagram|FBAN|FBAV|Line\/|DaumApps|everytime|Whale/i.test(ua);
  const kakao = /KAKAOTALK/i.test(ua);
  const steps = (arr) => `<ol class="ih-steps">${arr.map((s) => `<li>${s}</li>`).join('')}</ol>`;
  let head = '';
  if (inapp && !ios) {
    /* v4.8.3 · 카톡 인앱이면 크롬으로 바로 넘기는 intent 버튼 (iOS 는 scheme 미지원이라 숨김) */
    head += `<a class="ih-chrome" id="installChromeBtn" href="intent://marketlive.kr/#Intent;scheme=https;package=com.android.chrome;end">🚀 ${T('크롬 브라우저로 바로 열기')}</a>`;
  }
  const rows = [];
  if (inapp) {
    rows.push([T(kakao ? '카카오톡 안에서는 설치가 안 돼요' : '앱 안의 브라우저예요'), steps([
      T('화면 오른쪽 아래 ⋮ 누르기'),
      T('다른 브라우저로 열기 (삼성 인터넷 또는 크롬) 선택'),
      T('열린 화면에서 파란색 앱 설치 버튼 누르기'),
      T("'앱 검사 중…' 화면이 몇 초간 진행된 뒤 설치 완료!"),
    ]) + `<p class="ih-safe">✅ ${T('안전한 공식 웹앱이라 안심하고 기다려 주세요.')}</p>`]);
  }
  if (ios) rows.push([T('아이폰 · 사파리'), steps([T('아래 공유(□↑) 누르기'), T('홈 화면에 추가 선택')])]);
  rows.push([T('안드로이드 · 크롬 / 삼성 인터넷'), steps([
    T('오른쪽 위 ⋮ (또는 하단 ≡) 누르기'),
    T('홈 화면에 추가 또는 앱 설치 선택'),
    T("'앱 검사' 진행 후 설치 완료"),
  ])]);
  $('#docTitle').textContent = T('앱 설치 방법');
  $('#docBody').innerHTML = head + `<ul class="ih-list">` + rows.map(([t, d]) => `<li><b>${t}</b>${d}</li>`).join('') +
    `</ul><p class="dim">${T('이 브라우저는 설치 창을 바로 띄우지 못해요. 위 메뉴로 추가하면 주소창 없이 앱처럼 열려요.')}</p>`;
  $('#docBack').hidden = false;
  $('#docModal').hidden = false;
}

/* ═════════ v4.4.0 · 도구 탭의 탭 순서 편집 ═════════ */
function renderCatOrder() {
  const host = $('#catOrder');
  if (!host) return;
  const list = catsOrdered();
  host.innerHTML = list.map((c, i) => `
    <div class="catrow" data-cat="${c.id}">
      <span class="cr-lb">${c.icon} ${AI_TXT(c.label)}</span>
      <span class="cr-acts">
        <button type="button" data-cmove="up" aria-label="${AI_TXT('위로 이동')}"${i === 0 ? ' disabled' : ''}>${mlSvg('arrow-up', '', 14)}</button>
        <button type="button" data-cmove="down" aria-label="${AI_TXT('아래로 이동')}"${i === list.length - 1 ? ' disabled' : ''}>${mlSvg('arrow-down', '', 14)}</button>
      </span>
    </div>`).join('');
}
function bindOrderUI() {
  const t = $('#orderToggle');
  if (t) t.onclick = toggleReorder;
  const rst = $('#orderReset');
  if (rst) rst.onclick = () => {
    resetItemOrder(state.tab);
    renderList();
    toast(AI_TXT('종목 순서를 기본값으로 되돌렸어요'));
  };
  const co = $('#catOrder');
  if (co) co.onclick = (e) => {
    const b = e.target && e.target.closest ? e.target.closest('[data-cmove]') : null;
    if (!b) return;
    const row = b.closest('[data-cat]');
    if (!row) return;
    if (!moveCat(row.dataset.cat, b.dataset.cmove === 'up' ? -1 : 1)) return;
    buildTabs(); renderList(); renderCatOrder();
  };
  const cr = $('#catOrderReset');
  if (cr) cr.onclick = () => {
    resetCatOrder(); buildTabs(); renderList(); renderCatOrder();
    toast(AI_TXT('탭 순서를 기본값으로 되돌렸어요'));
  };
  const ib = $('#installBtn');
  if (ib) ib.onclick = doInstall;
  window.addEventListener('ml:bip', () => { updateInstallUI(); installBannerPaint(); });
  window.addEventListener('appinstalled', () => { updateInstallUI(); installBannerPaint(); installDoneToast(); });
  try {
    const mq = window.matchMedia('(display-mode: standalone)');
    if (mq && mq.addEventListener) mq.addEventListener('change', () => { updateInstallUI(); installBannerPaint(); });
  } catch (_) {}
  bindInstallBanner();
}

/* ═════════ v4.9.9b · 📲 홈 상단 앱 설치 배너 — 홈 첫 화면에서 앱 설치 유도 ═════════
   · 위치: #view-home 맨 위(#hInstWrap) — 시황 리포트·AI 비서 위
   · 노출: 이미 설치된 PWA(display-mode: standalone · iOS navigator.standalone)에서도 항상 노출
           (v4.9.9b · 사용자 요청 — 설치된 앱에서도 배너가 보여야 확인할 수 있다)
   · 숨김: ✕ 닫기 → localStorage 7일 쿨다운일 때만 숨김
   · 동작: beforeinstallprompt 가 있으면 네이티브 설치 창 즉시 호출,
           없으면(아이폰 사파리·삼성 인터넷 등) 설치 안내 모달(미니 애니메이션 플레이어) */
const INST_SAY = {
  ko: {
    title: '마켓라이브 앱 설치', sub: '홈 화면에 추가하면 한 번에 열려요', btn: '📲 앱 설치', close: '닫기',
    gTitle: '📲 마켓라이브 앱 설치', gSub: '아래 안내 영상을 보고 그대로 따라 하면 10초면 끝나요',
    gInstalled: '✅ 이미 앱으로 설치되어 실행 중이에요',
    gWarn: '⚠️ 카톡 등 앱 안에서는 설치가 안 돼요 → 오른쪽 위/아래 ⋮ → [다른 브라우저로 열기]를 먼저 눌러 주세요',
    gIphone: '아이폰 · 사파리', gIphone1: '하단 가운데 공유(↗) 버튼 누르기', gIphone2: '메뉴 내려서 [홈 화면에 추가] 선택', gIphone3: '오른쪽 위 [추가] 누르면 끝!',
    gSamsung: '삼성 인터넷', gSamsung1: '하단 오른쪽 메뉴(≡) 누르기', gSamsung2: '[현재 페이지 추가] → [홈 화면] 선택', gSamsung3: '[추가] 누르면 끝!',
    gChrome: '크롬', gChrome1: '오른쪽 위 메뉴(⋮) 누르기', gChrome2: '[홈 화면에 추가] 또는 [앱 설치] 선택', gChrome3: '[설치] 누르면 끝!',
    gKakao: '카톡', gKakao1: '오른쪽 아래/위 더보기(⋮) 누르기', gKakao2: '[다른 브라우저로 열기] 누르기', gKakao3: '열린 브라우저에서 [홈 화면에 추가 / 앱 설치]',
    scOpenOther: '다른 브라우저로 열기', scLinkCopy: '링크 복사',
    gFoot: '▶ 자동 재생 — 단계 1·2·3을 눌러 바로 볼 수 있어요', gOk: '확인', gPause: '⏸ 일시정지', gPlay: '▶ 재생',
    scAdd: '추가', scInstall: '설치', scCancel: '취소', scCurPage: '현재 페이지 추가', scHome: '홈 화면',
    scAddHome: '홈 화면에 추가', scInstallApp: '앱 설치', scBookmark: '북마크', scShare: '공유', scNewTab: '새 탭', scTabs: '탭',
    scTitle: '홈 화면에 추가', scInstallTitle: '앱 설치',
  },
  en: {
    title: 'Install the MarketLive app', sub: 'Open it in one tap from your home screen', btn: '📲 Install app', close: 'Close',
    gTitle: '📲 Install the MarketLive app', gSub: 'Watch the guide below and follow along — takes 10 seconds',
    gInstalled: '✅ Already installed and running as an app',
    gWarn: '⚠️ Can’t install inside KakaoTalk or other apps → tap ⋮ (top/bottom right) → [Open in browser] first',
    gIphone: 'iPhone · Safari', gIphone1: 'Tap Share (↗) at the bottom center', gIphone2: 'Scroll down and select [Add to Home Screen]', gIphone3: 'Tap [Add] at the top right — done!',
    gSamsung: 'Samsung Internet', gSamsung1: 'Tap the menu (≡) at the bottom right', gSamsung2: 'Select [Add current page] → [Home screen]', gSamsung3: 'Tap [Add] — done!',
    gChrome: 'Chrome', gChrome1: 'Tap the menu (⋮) at the top right', gChrome2: 'Select [Add to Home screen] or [Install app]', gChrome3: 'Tap [Install] — done!',
    gKakao: 'KakaoTalk', gKakao1: 'Tap ⋮ (more) at the bottom/top right', gKakao2: 'Tap [Open in another browser]', gKakao3: 'In the opened browser, tap [Add to Home screen / Install app]',
    scOpenOther: 'Open in another browser', scLinkCopy: 'Copy link',
    gFoot: '▶ Autoplay — tap step 1·2·3 to jump', gOk: 'OK', gPause: '⏸ Pause', gPlay: '▶ Play',
    scAdd: 'Add', scInstall: 'Install', scCancel: 'Cancel', scCurPage: 'Add current page', scHome: 'Home screen',
    scAddHome: 'Add to Home screen', scInstallApp: 'Install app', scBookmark: 'Bookmarks', scShare: 'Share', scNewTab: 'New tab', scTabs: 'Tabs',
    scTitle: 'Add to Home Screen', scInstallTitle: 'Install app',
  },
  zh: {
    title: '安装 MarketLive 应用', sub: '添加到主屏幕，一点即开', btn: '📲 安装应用', close: '关闭',
    gTitle: '📲 安装 MarketLive 应用', gSub: '观看下方指引，照着做只需10秒',
    gInstalled: '✅ 已作为应用安装并正在运行',
    gWarn: '⚠️ 在KakaoTalk等应用内无法安装 → 请先点右上/下方 ⋮ → [在浏览器中打开]',
    gIphone: 'iPhone · Safari', gIphone1: '点击底部中间的分享(↗)按钮', gIphone2: '下滑菜单选择[添加到主屏幕]', gIphone3: '点击右上角[添加]即可！',
    gSamsung: 'Samsung Internet', gSamsung1: '点击右下角菜单(≡)', gSamsung2: '选择[添加当前页面] → [主屏幕]', gSamsung3: '点击[添加]即可！',
    gChrome: 'Chrome', gChrome1: '点击右上角菜单(⋮)', gChrome2: '选择[添加到主屏幕]或[安装应用]', gChrome3: '点击[安装]即可！',
    gKakao: 'KakaoTalk', gKakao1: '点击右下/右上 更多(⋮)', gKakao2: '点击[在浏览器中打开]', gKakao3: '在打开的浏览器中点击[添加到主屏幕 / 安装应用]',
    scOpenOther: '在浏览器中打开', scLinkCopy: '复制链接',
    gFoot: '▶ 自动播放 — 点击步骤1·2·3可跳转', gOk: '确定', gPause: '⏸ 暂停', gPlay: '▶ 播放',
    scAdd: '添加', scInstall: '安装', scCancel: '取消', scCurPage: '添加当前页面', scHome: '主屏幕',
    scAddHome: '添加到主屏幕', scInstallApp: '安装应用', scBookmark: '书签', scShare: '分享', scNewTab: '新标签页', scTabs: '标签页',
    scTitle: '添加到主屏幕', scInstallTitle: '安装应用',
  },
  ja: {
    title: 'マーケットライブ アプリをインストール', sub: 'ホーム画面に追加して1タップで開けます', btn: '📲 アプリをインストール', close: '閉じる',
    gTitle: '📲 マーケットライブ アプリをインストール', gSub: '下のガイド動画を見てそのまま進めれば10秒で完了',
    gInstalled: '✅ すでにアプリとしてインストール済み・実行中です',
    gWarn: '⚠️ カカオトークなどのアプリ内ではインストールできません → 右上/下部の ⋮ → [ブラウザで開く]を先に押してください',
    gIphone: 'iPhone · Safari', gIphone1: '下部中央の共有(↗)ボタンをタップ', gIphone2: 'メニューを下げて[ホーム画面に追加]を選択', gIphone3: '右上の[追加]をタップで完了！',
    gSamsung: 'Samsung Internet', gSamsung1: '右下のメニュー(≡)をタップ', gSamsung2: '[現在のページを追加] → [ホーム画面]を選択', gSamsung3: '[追加]をタップで完了！',
    gChrome: 'Chrome', gChrome1: '右上のメニュー(⋮)をタップ', gChrome2: '[ホーム画面に追加]または[アプリをインストール]を選択', gChrome3: '[インストール]をタップで完了！',
    gKakao: 'カカオトーク', gKakao1: '右下/右上のその他(⋮)をタップ', gKakao2: '[別のブラウザで開く]をタップ', gKakao3: '開いたブラウザで[ホーム画面に追加 / アプリをインストール]',
    scOpenOther: '別のブラウザで開く', scLinkCopy: 'リンクをコピー',
    gFoot: '▶ 自動再生 — ステップ1·2·3をタップで移動', gOk: 'OK', gPause: '⏸ 一時停止', gPlay: '▶ 再生',
    scAdd: '追加', scInstall: 'インストール', scCancel: 'キャンセル', scCurPage: '現在のページを追加', scHome: 'ホーム画面',
    scAddHome: 'ホーム画面に追加', scInstallApp: 'アプリをインストール', scBookmark: 'ブックマーク', scShare: '共有', scNewTab: '新しいタブ', scTabs: 'タブ',
    scTitle: 'ホーム画面に追加', scInstallTitle: 'アプリをインストール',
  },
};
const INST_KEY = { cd: 'ml.install.banner.cd.1' };
function instS() { return INST_SAY[(window.ML && ML.lang && ML.lang()) || 'ko'] || INST_SAY.ko; }
function instCooling() { const u = num(LS.get(INST_KEY.cd, 0)); return u > Date.now(); }
let instGuideTimer = 0, instGuideTick = 0, instGuideLeft = 0;
const INST_IG_MS = 2200;   /* v4.9.9b · 설치 안내 미니 플레이어 — 단계당 재생 시간(2.2초) */
/* v4.9.9c · 📲 홈 상단 설치 배너 — 앱을 열어 홈 화면이 보이면 5초 동안 보였다가 부드럽게 접혀 사라진다.
   · 5초 안에 ✕ → 즉시 숨김 + 7일 쿨다운 · 5초 안에 [📲 앱 설치] → 타이머 취소(설치 중 사라지지 않게)
   · 한 번 사라지면(5초 종료·✕·설치 버튼 처리) 이번 페이지 로드 동안은 절대 다시 나타나지 않는다 — instBannerDismissedThisSession */
const INST_BANNER_MS = 5000;
let instBannerTimer = 0, instBannerArmed = false, instBannerArmedAt = 0, instBannerDismissedThisSession = false, instBannerHold = false, instBannerSig = '';
function installBannerCancel() { clearTimeout(instBannerTimer); instBannerTimer = 0; }
function installBannerArm() {
  if (instBannerArmed || instBannerDismissedThisSession || instBannerHold) return;
  const host = $('#hInstWrap');
  const hv = $('#view-home');
  if (!host || host.hidden || (hv && hv.hidden)) return;   /* 홈 화면이 보일 때부터 5초를 센다 */
  instBannerArmed = true;
  instBannerArmedAt = Date.now();
  installBannerCancel();
  instBannerTimer = setTimeout(() => {
    instBannerTimer = 0;
    if (instBannerHold || instBannerDismissedThisSession) return;
    const h = $('#hInstWrap');
    if (!h || h.hidden) return;
    h.style.maxHeight = h.scrollHeight + 'px';
    h.offsetHeight;
    h.classList.add('instb-out');
    setTimeout(() => {
      if (!h.classList.contains('instb-out')) return;
      h.hidden = true; h.innerHTML = ''; h.classList.remove('instb-out');
      h.style.maxHeight = ''; instBannerSig = ''; instBannerDismissedThisSession = true;
    }, 560);
  }, INST_BANNER_MS);
}

function installBannerPaint() {
  const host = $('#hInstWrap');
  if (!host) return;
  /* v4.9.9c · 7일 쿨다운이거나 이번 세션에 이미 사라진 배너면 무조건 숨김 — 탭 이동·이벤트·언어 변경으로 다시 불려도 재등장 없음 */
  if (instCooling() || instBannerDismissedThisSession) { host.hidden = true; host.innerHTML = ''; host.classList.remove('instb-out'); host.style.maxHeight = ''; return; }
  if (host.classList.contains('instb-out')) return;   /* 접혀 나가는 중에는 다시 그리지 않는다 */
  const S = instS();
  const sig = (window.ML && ML.lang && ML.lang()) || 'ko';
  host.hidden = false;
  host.classList.toggle('instb-paused', instBannerHold);
  /* 같은 문구면 다시 그리지 않는다 — 5초 진행 바 애니메이션이 끊기지 않게 */
  if (instBannerSig !== sig || !host.querySelector('.instb-in')) {
    instBannerSig = sig;
    host.innerHTML = `<div class="instb-in">
      <span class="instb-ico" aria-hidden="true">📲</span>
      <span class="instb-tx"><b>${escHtml(S.title)}</b><small>${escHtml(S.sub)}</small></span>
      <button class="instb-go" type="button" data-instgo="1">${escHtml(S.btn)}</button>
      <button class="instb-x" type="button" data-instx="1" aria-label="${escAttr(S.close)}">${mlSvg('close', '', 13)}</button>
      <i class="instb-bar" aria-hidden="true"></i>
    </div>`;
  }
  installBannerArm();
}
function closeInstallGuide() {
  clearTimeout(instGuideTimer); clearInterval(instGuideTick);
  instGuideTimer = 0; instGuideTick = 0;
  const el = $('#instGuide');
  if (el) el.remove();
  /* v4.9.9c · 설치 안내 모달을 닫으면(📲 앱 설치로 열었던) 배너를 이번 세션 동안 숨김 고정 */
  try { if (instBannerDismissedThisSession) installBannerPaint(); } catch (_) {}
}
/* v4.9.9c · 설치 안내 미니 플레이어 화면 — 실제 브라우저 UI를 흉내 낸 폰 목업(외부 미디어 없음)
   tab: kakao | iphone | samsung | chrome · step: 0·1·2 · 눌러야 할 버튼에 반짝이는 링(.ig-hit) + 탭 포인터(.ig-tap) */
function instPhoneHTML(tab, step, S) {
  const tap = '<i class="ig-tap" aria-hidden="true">👆</i>';
  const hit = (inner) => `<span class="ig-hit">${inner}${tap}</span>`;
  const bars = [34, 48, 40, 62, 54, 70, 60, 82, 74].map((h) => `<i style="height:${h}%"></i>`).join('');
  const url = '<span class="ig-url">marketlive.kr</span>';
  const page = `<div class="ig-page">
      <div class="ig-logo"><span>📈</span><b>MarketLive</b></div>
      <div class="ig-chart">${bars}</div>
      <div class="ig-tiles"><span><b>KOSPI</b><em>▲ 0.8%</em></span><span><b>BTC</b><em>▲ 1.2%</em></span></div>
    </div>`;
  if (tab === 'samsung') {
    const menu = '<span class="ig-nav ig-menu">≡</span>';
    const top = `<div class="ig-top">${url}</div>`;
    const bot = `<div class="ig-bot">
        <span class="ig-nav">‹</span><span class="ig-nav">›</span><span class="ig-nav">⌂</span><span class="ig-nav">▢</span>
        ${step === 0 ? hit(menu) : menu}
      </div>`;
    let ov = '';
    if (step === 1) {
      ov = `<div class="ig-sheet">
        <span class="ig-srow">${escHtml(S.scBookmark)}</span>
        ${hit(`<span class="ig-srow ig-hot">${escHtml(S.scCurPage)} → ${escHtml(S.scHome)}</span>`)}
        <span class="ig-srow">${escHtml(S.scShare)}</span>
      </div>`;
    } else if (step === 2) {
      ov = `<div class="ig-dlg"><b class="ig-dtitle">${escHtml(S.scTitle)}</b>
        <div class="ig-dbtns"><span class="ig-bt">${escHtml(S.scCancel)}</span>${hit(`<span class="ig-bt ig-pri">${escHtml(S.scAdd)}</span>`)}</div></div>`;
    }
    return top + page + bot + ov;
  }
  if (tab === 'iphone') {
    if (step === 2) {
      return `<div class="ig-top ig-cn"><span class="ig-xic">✕</span><b class="ig-ttl">${escHtml(S.scTitle)}</b>${hit(`<span class="ig-addtx">${escHtml(S.scAdd)}</span>`)}</div>
        <div class="ig-page"><div class="ig-prev"><span class="ig-appicon">📈</span><span class="ig-previnfo"><b>MarketLive</b><em>marketlive.kr</em></span></div></div>`;
    }
    const share = '<span class="ig-nav ig-share">↗</span>';
    const top = `<div class="ig-top">${url}</div>`;
    const bot = `<div class="ig-bot">
        <span class="ig-nav">‹</span><span class="ig-nav">›</span>
        ${step === 0 ? hit(share) : share}
        <span class="ig-nav">▤</span><span class="ig-nav">▢</span>
      </div>`;
    let ov = '';
    if (step === 1) {
      ov = `<div class="ig-sheet">
        <span class="ig-srow">${escHtml(S.scBookmark)}</span>
        <span class="ig-srow">${escHtml(S.scTabs)}</span>
        ${hit(`<span class="ig-srow ig-hot">${escHtml(S.scAddHome)}</span>`)}
        <span class="ig-srow">${escHtml(S.scShare)}</span>
      </div>`;
    }
    return top + page + bot + ov;
  }
  if (tab === 'kakao') {
    /* v4.9.9c · 카톡 인앱 브라우저 — 1단계 하단 바 우측 ⋮ → 2단계 [다른 브라우저로 열기] 시트 → 3단계 열린 브라우저 메뉴 [홈 화면에 추가 / 앱 설치] */
    if (step === 2) {
      return `<div class="ig-top">${url}<span class="ig-btn ig-menu">⋮</span></div>${page}
        <div class="ig-drop ig-kdrop">${hit(`<span class="ig-kcol"><span class="ig-srow ig-hot">${escHtml(S.scAddHome)}</span><span class="ig-srow ig-hot">${escHtml(S.scInstallApp)}</span></span>`)}</div>`;
    }
    const more = '<span class="ig-nav ig-menu ig-kmore">⋮</span>';
    const top = `<div class="ig-top"><span class="ig-kdot" aria-hidden="true">💬</span>${url}</div>`;
    const bot = `<div class="ig-bot ig-kbot">
        <span class="ig-nav">‹</span><span class="ig-nav">›</span><span class="ig-nav">⌂</span><span class="ig-nav">↻</span>
        ${step === 0 ? hit(more) : more}
      </div>`;
    let ov = '';
    if (step === 1) {
      ov = `<div class="ig-sheet ig-ksheet">
        ${hit(`<span class="ig-srow ig-hot">${escHtml(S.scOpenOther)}</span>`)}
        <span class="ig-srow">${escHtml(S.scLinkCopy)}</span>
        <span class="ig-srow">${escHtml(S.scShare)}</span>
      </div>`;
    }
    return top + page + bot + ov;
  }
  /* chrome (기본) */
  const dots = '<span class="ig-btn ig-menu">⋮</span>';
  const top = `<div class="ig-top">${url}${step === 0 ? hit(dots) : dots}</div>`;
  let ov = '';
  if (step === 1) {
    ov = `<div class="ig-drop">
        <span class="ig-srow">${escHtml(S.scNewTab)}</span>
        <span class="ig-srow">${escHtml(S.scBookmark)}</span>
        ${hit(`<span class="ig-srow ig-hot">${escHtml(S.scAddHome)}</span>`)}
        ${hit(`<span class="ig-srow ig-hot">${escHtml(S.scInstallApp)}</span>`)}
      </div>`;
  } else if (step === 2) {
    ov = `<div class="ig-dlg"><b class="ig-dtitle">${escHtml(S.scInstallTitle)}</b>
        <div class="ig-dbtns"><span class="ig-bt">${escHtml(S.scCancel)}</span>${hit(`<span class="ig-bt ig-pri">${escHtml(S.scInstall)}</span>`)}</div></div>`;
  }
  return top + page + ov;
}
function openInstallGuide() {
  closeInstallGuide();
  const S = instS();
  const ua = String(navigator.userAgent || '');
  const ios = /iPhone|iPad|iPod/i.test(ua) || (navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1);
  const samsung = /SamsungBrowser/i.test(ua);
  const inapp = /KAKAOTALK|NAVER|Instagram|FBAN|FBAV|Line\/|; wv\)/i.test(ua);
  const kakao = /KAKAOTALK/i.test(ua);
  const standalone = isStandalone();
  const tabs = [
    { k: 'kakao', icon: '💬', label: S.gKakao, steps: [S.gKakao1, S.gKakao2, S.gKakao3] },
    { k: 'iphone', icon: '🍎', label: S.gIphone, steps: [S.gIphone1, S.gIphone2, S.gIphone3] },
    { k: 'samsung', icon: '🌐', label: S.gSamsung, steps: [S.gSamsung1, S.gSamsung2, S.gSamsung3] },
    { k: 'chrome', icon: '🧭', label: S.gChrome, steps: [S.gChrome1, S.gChrome2, S.gChrome3] },
  ];
  /* UA 로 지금 쓰는 브라우저 탭을 기본 선택 — 카톡 인앱 / 아이폰·사파리 / 삼성 인터넷 / 그 외 크롬 */
  let cur = kakao ? 'kakao' : ios ? 'iphone' : samsung ? 'samsung' : 'chrome';
  let step = 0, playing = true, elapsed = 0;
  const el = document.createElement('div');
  el.id = 'instGuide';
  el.className = 'instg-back';
  el.setAttribute('role', 'dialog');
  el.setAttribute('aria-modal', 'true');
  el.setAttribute('aria-label', S.gTitle);
  el.innerHTML = `<div class="instg-modal">
      <button class="instg-x" type="button" data-igx="1" aria-label="${escAttr(S.close)}">${mlSvg('close', '', 13)}</button>
      ${standalone ? `<div class="instg-badge" id="instgInstalled">${escHtml(S.gInstalled)}</div>` : ''}
      ${inapp ? `<div class="instg-warn" id="instgWarn">${escHtml(S.gWarn)}</div>` : ''}
      <div class="instg-hd"><b>${escHtml(S.gTitle)}</b></div>
      <p class="instg-sub">${escHtml(S.gSub)}</p>
      <div class="instg-tabs" role="tablist">${tabs.map((t) => `<button type="button" class="instg-tab${t.k === cur ? ' on' : ''}" data-igt="${t.k}" role="tab" aria-selected="${t.k === cur ? 'true' : 'false'}">${t.icon} ${escHtml(t.label)}</button>`).join('')}</div>
      <div class="instg-cinema"><div class="instg-phone"><div class="instg-screen" id="instgScreen"></div></div></div>
      <div class="instg-steps" id="instgSteps"></div>
      <div class="instg-prog" id="instgProgBar" role="progressbar" aria-label="${escAttr(S.gTitle)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i id="instgProg"></i></div>
      <div class="instg-ctrl">
        <div class="instg-nums">${[1, 2, 3].map((n) => `<button type="button" class="instg-num" data-ign="${n}" aria-label="${n}" aria-pressed="false">${n}</button>`).join('')}</div>
        <button type="button" class="instg-play" data-igp="1">${escHtml(S.gPause)}</button>
        <button type="button" class="instg-ok" data-igx="1">${escHtml(S.gOk)}</button>
      </div>
      <div class="instg-foot"><small>${escHtml(S.gFoot)}</small></div>
    </div>`;
  const qs = (s) => el.querySelector(s);
  const paintProg = () => {
    const p = Math.min(100, ((step * INST_IG_MS + elapsed) / (3 * INST_IG_MS)) * 100);
    const bar = qs('#instgProg');
    if (bar) bar.style.width = p.toFixed(1) + '%';
    const pb = qs('#instgProgBar');
    if (pb) pb.setAttribute('aria-valuenow', String(Math.round(p)));
  };
  const paintScene = () => {
    const t = tabs.find((x) => x.k === cur) || tabs[0];
    el.querySelectorAll('.instg-tab').forEach((b) => { const on = b.getAttribute('data-igt') === cur; b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
    qs('#instgScreen').innerHTML = instPhoneHTML(cur, step, S);
    qs('#instgSteps').innerHTML = t.steps.map((s, i) => `<div class="instg-step${i === step ? ' on' : ''}"><i>${i + 1}</i><span>${escHtml(s)}</span></div>`).join('');
    el.querySelectorAll('.instg-num').forEach((b) => { const on = (+b.getAttribute('data-ign') - 1) === step; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    paintProg();
  };
  const paintPlay = () => {
    const b = qs('[data-igp]');
    if (b) b.textContent = playing ? S.gPause : S.gPlay;
    el.classList.toggle('ig-paused', !playing);
  };
  el.addEventListener('click', (e) => {
    const t = e.target && e.target.closest ? e.target.closest('[data-igt],[data-igx],[data-ign],[data-igp]') : null;
    if (!t) { if (e.target === el) closeInstallGuide(); return; }
    if (t.hasAttribute('data-igt')) { cur = t.getAttribute('data-igt'); step = 0; elapsed = 0; paintScene(); return; }
    if (t.hasAttribute('data-ign')) { step = Math.max(0, Math.min(2, (+t.getAttribute('data-ign')) - 1)); elapsed = 0; paintScene(); return; }
    if (t.hasAttribute('data-igp')) { playing = !playing; paintPlay(); return; }
    closeInstallGuide();
  });
  document.body.appendChild(el);
  paintScene(); paintPlay();
  /* 자동 닫힘 없음(v4.9.9b) — 영상을 보는 동안엔 닫히지 않고 확인/✕ 로 직접 닫는다.
     미니 플레이어: 2.2초마다 다음 단계로 자동 전환·반복, ⏸ 로 일시정지, 1·2·3 으로 바로 이동 */
  instGuideTick = setInterval(() => {
    if (!playing) return;
    elapsed += 60;
    if (elapsed >= INST_IG_MS) { elapsed = 0; step = (step + 1) % 3; paintScene(); return; }
    paintProg();
  }, 60);
}
async function installBannerClick() {
  /* v4.9.9c · [📲 앱 설치]를 누르면 5초 자동 숨김 타이머를 취소 — 설치 창·안내 모달을 보는 도중 배너가 사라지지 않게
     하고, 처리가 끝나면 instBannerDismissedThisSession 으로 잠가 이번 페이지 로드 동안은 다시 나타나지 않게 한다 */
  instBannerHold = true;
  installBannerCancel();
  const hb = $('#hInstWrap'); if (hb) hb.classList.add('instb-paused');
  /* v4.9.9b · 이미 설치된 앱(standalone)에서도 배너가 보이므로 — 누르면 설치 안내 모달('설치되어 실행 중' 배지)을 연다 */
  if (isStandalone()) { openInstallGuide(); instBannerDismissedThisSession = true; return; }
  const bip = window.__bip;
  if (bip && bip.prompt) {
    try {
      bip.prompt();
      const res = await bip.userChoice;
      window.__bip = null;
      instBannerDismissedThisSession = true;
      updateInstallUI(); installBannerPaint();
      if (res && res.outcome === 'accepted') {
        toast(AI_TXT('앱 검사가 잠시 진행된 뒤 설치가 완료돼요! 바탕화면이나 앱 목록에서 확인해 보세요.'), 4200);
      }
      return;
    } catch (_) {}
  }
  openInstallGuide();
  instBannerDismissedThisSession = true;   /* 안내 모달을 닫으면 installBannerPaint 가 배너를 숨긴다 */
}
function bindInstallBanner() {
  const host = $('#hInstWrap');
  if (host && !host.dataset.bound) {
    host.dataset.bound = '1';
    host.addEventListener('click', (e) => {
      const t = e.target && e.target.closest ? e.target.closest('[data-instgo],[data-instx]') : null;
      if (!t) return;
      if (t.hasAttribute('data-instx')) {
        e.preventDefault();
        LS.set(INST_KEY.cd, Date.now() + 7 * 24 * 3600 * 1000);
        instBannerDismissedThisSession = true; instBannerHold = false;
        installBannerCancel();
        installBannerPaint();
        return;
      }
      e.preventDefault();
      installBannerClick();
    });
  }
  installBannerPaint();
}

/* ── 실시간 경제 뉴스 피드 (v4.2.4) ─────────────────────
   언론사 공개 RSS·REST를 브라우저에서 '직접' 받는다(프록시·rss2json 캐시 없음 → 지연 없음).
   · ⚡속보: 최근 60분 안에 들어온 모든 분류 기사(뉴스와이어 잡뉴스는 싣지 않는다)
   · KR국내: 뉴시스 경제·산업 RSS
   · 🌎해외: CNBC Economy·World·Asia RSS + MarketWatch Top Stories
   · 💰코인: 블록미디어(워드프레스 REST)·AMBCrypto(REST)·Bitcoin.com News RSS
   실제 응답만 표시하고 가짜·하드코딩 기사는 두지 않는다. */
const NEWS_KEY = 'ml.news.2';
const NEWS_TTL = 45000;                 // 탭 전환 쿨타임 45초
const NEWS_AUTO = 60000;                // 뉴스 탭을 보는 동안 자동 갱신 60초
const NEWS_FRESH = 30 * 60000;          // NEW 강조 기준 30분
const NEWS_BRK_SPAN = 60 * 60000;       // v4.8.3 이전 속보 기준(최근 60분) — 아래 필터와 함께 사용
/* v4.8.3 · ⚡ 속보는 '최근 들어온 모든 기사'가 아니라 진짜 속보·시장 핵심 기사만 보여준다
   ─ 제외(블랙리스트): [인사]·[부고]·[동정]·[포토]·[화보]·[칼럼]·[사설]·[기고] 등 보도자료·행사·칼럼
   ─ 포함(화이트리스트): [속보]·[단독]·[특징주]·긴급·BREAKING·ALERT 또는 시장 핵심 키워드
   ─ 시간창: 최근 6시간(없으면 12시간) */
const NEWS_BRK_6H = 6 * 3600 * 1000;
const NEWS_BRK_12H = 12 * 3600 * 1000;
const NEWS_BRK_EXCL = /(?:\[|【)?\s*(?:인사|부고|동정|포토|화보|칼럼|사설|기고|특집|기획|만화|사진)\s*(?:\]|】)|인터뷰|기부|봉사|캠페인|공모전|공모|전시(?:회)?|할인|프로모션|이벤트|모집|선정(?:되|돼|됐|되었|자)|수상|체결식|업무협약|MOU|위촉|간담회|세미나|컨퍼런스|박람회|페스티벌|축제|특강|설명회|나눔|후원|기탁|성금|품앗이/i;
const NEWS_BRK_INCL = /(?:\[|【)?\s*속보\s*(?:\]|】)?|\[\s*단독\s*\]|\[\s*특징주\s*\]|특징주|긴급|BREAKING|ALERT/i;
const NEWS_BRK_KEY = /(금리|기준금리|FOMC|연준|연방준비|한은|한국은행|CPI|PCE|고용|비농업|실업|GDP|물가|인플레이션|관세|제재|수출규제|사이드카|서킷브레이커|상한가|하한가|폭등|폭락|급등|급락|어닝|실적|영업이익|공시|유상증자|무상증자|자사주|인수|합병|파산|상장폐지|상장|ETF|환율|원\/달러|유가|WTI|반도체|엔비디아|삼성전자|SK하이닉스|마이크론|TSMC|HBM|비트코인|이더리움|코인|가상자산|디폴트|부도|회생|파업|정전|전쟁|미사일|\b(?:Fed|FOMC|Powell|Trump|Tariff|Rates?|Surge|Plunge|Crash|Sell-?off|Rally|SEC|CPI|Nvidia|Bitcoin)\b)/i;
function newsIsBreaking(it) {
  if (!it || !it.title) return false;
  const title = String(it.title);
  const joined = title + ' ' + String(it.desc || '');
  if (NEWS_BRK_EXCL.test(title)) return false;      // 인사·칼럼·행사·홍보성 보도자료는 속보가 아니다
  if (NEWS_BRK_INCL.test(title)) return true;
  return NEWS_BRK_KEY.test(joined);
}
function newsBreakingList(now) {
  const t0 = now || Date.now();
  const arr = (NEWS.items || []).filter(it => it && it.ts && (t0 - it.ts) <= NEWS_BRK_12H && newsIsBreaking(it));
  const h6 = arr.filter(it => (t0 - it.ts) <= NEWS_BRK_6H);
  return (h6.length ? h6 : arr).sort((a, b) => (b.ts || 0) - (a.ts || 0));
}
const NEWS = {
  items: [], pool: [], at: 0, busy: false, filter: 'all', lastOk: 0, lastTotal: 0, failed: [], rev: 0,
  cats: [
    { id: 'all', label: '전체' },
    { id: 'brk', label: '⚡ 속보' },
    { id: 'kr', label: mlFlag('kr') + ' 국내' },
    { id: 'global', label: '🌎 해외' },
    { id: 'coin', label: mlIco('coin') + ' 코인' },
  ],
  prio: { kr: 1, global: 2, coin: 3, brk: 4 },   // 같은 기사가 여러 피드에 있으면 내용 분류(국내·해외·코인)를 남긴다
  sources: [
    { id:'ns-eco',    cat:'kr',     name:'뉴시스',      tag:'경제',  kind:'xml', max:45, url:'https://www.newsis.com/RSS/economy.xml' },
    { id:'ns-ind',    cat:'kr',     name:'뉴시스',      tag:'산업',  kind:'xml', max:30, url:'https://www.newsis.com/RSS/industry.xml' },
    /* v4.8.6 · IT·바이오 섹션 — 섹터별 핫뉴스 랭킹(반도체·AI / 바이오·제약)의 국내 기사 밀도를 채운다 */
    { id:'ns-itbio',  cat:'kr',     name:'뉴시스',      tag:'IT·바이오', kind:'xml', max:24, url:'https://www.newsis.com/RSS/health.xml' },
    { id:'cnbc-eco',  cat:'global', name:'CNBC',        tag:'경제',  kind:'xml', max:12, url:'https://www.cnbc.com/id/20910258/device/rss/rss.html' },
    { id:'cnbc-wld',  cat:'global', name:'CNBC',        tag:'증시',  kind:'xml', max:12, url:'https://www.cnbc.com/id/100727362/device/rss/rss.html' },
    { id:'cnbc-asia', cat:'global', name:'CNBC',        tag:'아시아', kind:'xml', max:12, url:'https://www.cnbc.com/id/19832390/device/rss/rss.html' },
    /* v4.8.6 · 섹터 보강 피드 — 기술(반도체·AI)·제약·헬스사이언스(바이오)·투자(미장) */
    { id:'cnbc-tech', cat:'global', name:'CNBC',        tag:'기술',  kind:'xml', max:20, url:'https://www.cnbc.com/id/19854910/device/rss/rss.html' },
    { id:'cnbc-phar', cat:'global', name:'CNBC',        tag:'제약',  kind:'xml', max:14, url:'https://www.cnbc.com/id/10000112/device/rss/rss.html' },
    { id:'cnbc-hsci', cat:'global', name:'CNBC',        tag:'바이오', kind:'xml', max:14, url:'https://www.cnbc.com/id/10000108/device/rss/rss.html' },
    { id:'cnbc-inv',  cat:'global', name:'CNBC',        tag:'투자',  kind:'xml', max:12, url:'https://www.cnbc.com/id/15839069/device/rss/rss.html' },
    { id:'mw-top',    cat:'global', name:'MarketWatch', tag:'증시',  kind:'xml', max:8,  url:'https://feeds.content.dowjones.io/public/rss/mw_topstories' },
    { id:'mw-pulse',  cat:'global', name:'MarketWatch', tag:'시황',  kind:'xml', max:16, url:'https://feeds.content.dowjones.io/public/rss/mw_marketpulse' },
    { id:'bm',        cat:'coin',   name:'블록미디어',  tag:'코인',  kind:'wp',  max:14, url:'https://www.blockmedia.co.kr/wp-json/wp/v2/posts?per_page=20&_fields=date_gmt,link,title,excerpt' },
    { id:'amb',       cat:'coin',   name:'AMBCrypto',   tag:'코인',  kind:'wp',  max:12, url:'https://ambcrypto.com/wp-json/wp/v2/posts?per_page=20&_fields=date_gmt,link,title,excerpt' },
    { id:'btcnews',   cat:'coin',   name:'Bitcoin.com', tag:'코인',  kind:'xml', max:8,  url:'https://news.bitcoin.com/feed/' },
  ],
};
const NEWS_CAT_LABEL = { brk: '속보', kr: '국내', global: '해외', coin: '코인' };
function newsClean(s, max = 0) {
  let t = String(s == null ? '' : s);
  if (/<[a-z!/]/i.test(t)) {
    try { const doc = new DOMParser().parseFromString(t, 'text/html'); t = (doc.body && doc.body.textContent) || ''; } catch (_) {}
  }
  for (let k = 0; k < 2; k++) {
    if (!/&[a-zA-Z#0-9]+;/.test(t)) break;
    try { const d = document.createElement('textarea'); d.innerHTML = t; t = d.value; } catch (_) { break; }
  }
  t = t.replace(/\s+/g, ' ').trim();
  if (max && t.length > max) t = t.slice(0, max - 1).trimEnd() + '…';
  return t;
}
function newsParseDate(s) {
  if (!s) return NaN;
  const t = String(s).trim();
  let ts;
  if (/^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2})?$/.test(t)) ts = Date.parse(t.replace(' ', 'T') + 'Z'); // 시간대 없는 값은 UTC(워드프레스 date_gmt)
  else ts = Date.parse(t);
  if (!isNum(ts)) return NaN;
  // 피드가 현지시각(KST)을 문자로만 줘서 미래로 찍히면 9시간 되돌린다
  if (ts - Date.now() > 3600e3) return ts - 9 * 3600e3;
  return ts;
}
function newsAgo(ts) {
  if (!isNum(ts) || ts <= 0) return '';
  const d = Date.now() - ts;
  if (d < 60000) return '방금';
  if (d < 3600000) return Math.floor(d / 60000) + '분 전';
  if (d < 86400000) return Math.floor(d / 3600000) + '시간 전';
  const p = tzParts(ts, 'Asia/Seoul');
  return `${p.m}/${p.d} ${String(p.hh).padStart(2, '0')}:${String(p.mi).padStart(2, '0')}`;
}
function newsKstClock(ms) {
  const d = new Date(ms + 9 * 3600000); // KST = UTC+9 (서머타임 없음)
  const p = (n) => String(n).padStart(2, '0');
  return `${p(d.getUTCHours())}:${p(d.getUTCMinutes())}:${p(d.getUTCSeconds())}`;
}
/* 통신사 기사 도입부의 '[서울=뉴시스]' 같은 머리표만 떼어낸다 */
function newsDesc(s, max) {
  let t = newsClean(s, 0);
  const m = t.match(/^\[([^\]]{2,40})\]\s*/);
  if (m && /[=·]|뉴시스|연합/.test(m[1])) t = t.slice(m[0].length);
  if (max && t.length > max) t = t.slice(0, max - 1).trimEnd() + '…';
  return t.trim();
}
async function fetchNewsSource(s) {
  const res = await withTimeout(fetch(s.url, { cache: 'no-store' }), 14000, 'news');
  if (!res.ok) throw new Error('HTTP ' + res.status);
  if (s.kind === 'wp') {
    const arr = await res.json();
    if (!Array.isArray(arr)) throw new Error('응답 형식 오류');
    return arr.map(p => ({
      title: newsClean(p && p.title && (p.title.rendered || p.title)),
      link: String((p && p.link) || '').trim(),
      desc: newsDesc(p && p.excerpt && (p.excerpt.rendered || p.excerpt), 140),
      ts: newsParseDate(p && (p.date_gmt || p.date)),
    }));
  }
  const xml = new DOMParser().parseFromString(await res.text(), 'application/xml');
  if (xml.querySelector('parsererror')) throw new Error('XML 파싱 오류');
  return Array.from(xml.querySelectorAll('item')).map(el => ({
    title: newsClean(el.querySelector('title')?.textContent),
    link: (el.querySelector('link')?.textContent || '').trim(),
    desc: newsDesc(el.querySelector('description')?.textContent, 140),
    ts: newsParseDate(el.querySelector('pubDate')?.textContent),
  }));
}
function newsLoadCache() {
  const c = LS.get(NEWS_KEY, null);
  if (c && Array.isArray(c.items)) {
    NEWS.items = c.items.filter(x => x && x.title && /^https?:\/\//.test(x.link || '') && NEWS.prio[x.cat] != null);
    NEWS.pool = NEWS.items;                 /* v4.8.6 · 캐시로 시작할 때는 목록 = 풀 */
    NEWS.at = c.at || 0;
  }
}
function newsByCat(id) {
  if (id === 'all') return NEWS.items;
  // v4.8.3 · 속보 = 최근 6시간(없으면 12시간) 안의 핵심 속보·시장 주요 뉴스만 (newsIsBreaking 통과분)
  if (id === 'brk') return newsBreakingList();
  return NEWS.items.filter(it => it.cat === id);
}
function newsIsFresh(ts) { return isNum(ts) && ts > 0 && Date.now() - ts <= NEWS_FRESH; }
async function loadNews(force, silent) {
  if (NEWS.busy) return;
  if (!force && NEWS.at && Date.now() - NEWS.at < NEWS_TTL && NEWS.items.length) return;
  NEWS.busy = true;
  const btn = $('#newsRefresh'); if (btn) btn.classList.add('spin');
  if (!NEWS.items.length) renderNews();
  newsStatus();
  const settled = await Promise.allSettled(NEWS.sources.map(async (s) => {
    const arr = await fetchNewsSource(s);
    const list = arr
      .filter(x => x.title && /^https?:\/\//.test(x.link))
      .map(x => ({ src: s.name, tag: s.tag, cat: s.cat, sid: s.id, title: x.title, link: x.link, desc: x.desc, ts: isNum(x.ts) ? x.ts : 0 }));
    return list.slice(0, s.max || 30);
  }));
  const merged = []; const failed = []; let ok = 0;
  settled.forEach((r, i) => {
    if (r.status === 'fulfilled' && r.value && r.value.length) { ok++; for (const x of r.value) merged.push(x); }
    else failed.push(NEWS.sources[i].name + ' ' + NEWS.sources[i].tag);
  });
  NEWS.lastOk = ok; NEWS.lastTotal = NEWS.sources.length; NEWS.failed = failed;
  if (ok > 0) {
    merged.sort((a, b) => (b.ts || 0) - (a.ts || 0));
    // 중복 제거 — 같은 링크/같은 제목이면 '국내 > 해외 > 코인 > 속보' 순으로 남긴다
    const byLink = new Map(); const byTitle = new Map(); const uniq = [];
    const tkey = (t) => String(t || '').replace(/[^0-9a-z가-힣]/gi, '').slice(0, 42);
    for (const x of merged) {
      const lk = x.link.split('#')[0];
      const tk = tkey(x.title);
      const idx = byLink.has(lk) ? byLink.get(lk) : (tk ? byTitle.get(tk) : undefined);
      if (idx != null) {
        const cur = uniq[idx];
        if (cur && NEWS.prio[x.cat] < NEWS.prio[cur.cat]) {
          const oldTk = tkey(cur.title);
          if (oldTk && byTitle.get(oldTk) === idx) byTitle.delete(oldTk);
          uniq[idx] = x;
          byLink.set(lk, idx);
          if (tk) byTitle.set(tk, idx);
        }
        continue;
      }
      const i = uniq.length;
      byLink.set(lk, i);
      if (tk) byTitle.set(tk, i);
      uniq.push(x);
    }
    // 일주일 전 기사까지 끌고 오는 피드가 있어 48시간 안의 기사만 목록에 남긴다
    const cut = Date.now() - 48 * 3600000;
    /* v4.11.4 · 목록·핫뉴스·캡처가 모두 같은 기사 집합(NEWS.items)을 세도록 48시간 필터·200건 컷을 먼저 적용한다 (건수 불일치 해소) */
    NEWS.items = uniq.filter(x => !x.ts || x.ts >= cut).slice(0, 200);
    NEWS.pool = NEWS.items;
    NEWS.at = Date.now();
    NEWS.rev++;
    LS.set(NEWS_KEY, { at: NEWS.at, items: NEWS.items });
  }
  NEWS.busy = false;
  if (btn) btn.classList.remove('spin');
  if (state.nav === 'news') renderNews(silent);
  if (state.nav === 'home') renderHome();
  if (force && !silent) {
    if (ok === 0) toast('뉴스를 불러오지 못했어요 · 잠시 후 다시 시도');
    else toast(`경제 뉴스 ${NEWS.items.length}건 업데이트`);
  }
}
function newsStatus() {
  const el = $('#newsStatus'); if (!el) return;
  if (!NEWS.at) {
    el.innerHTML = NEWS.busy
      ? '<span class="dot live"></span>실시간 자동 갱신 (60초) · 뉴스를 불러오는 중…'
      : '<span class="dot"></span>실시간 자동 갱신 (60초) · 새로고침을 눌러 주세요';
    return;
  }
  let s = `<span class="dot live"></span>실시간 자동 갱신 (60초) · 마지막 갱신 <b>${newsKstClock(NEWS.at)}</b> KST`;
  if (NEWS.failed && NEWS.failed.length) s += ` <span class="warn">출처 오류 ${NEWS.failed.length}/${NEWS.lastTotal}</span>`;
  el.innerHTML = s;
}
/* 목록을 다시 그리지 않고 상대 시간만 갱신 (스크롤·읽던 위치 유지) */
function newsTickLabels() {
  const now = Date.now();
  $$('#newsList .nitem').forEach(a => {
    const ts = +a.dataset.ts || 0;
    const t = a.querySelector('.n-time'); if (t) t.textContent = newsAgo(ts);
    const fresh = newsIsFresh(ts);
    a.classList.toggle('fresh', fresh);
    const nb = a.querySelector('.n-new'); if (nb) nb.hidden = !(fresh && a.dataset.cat !== 'brk');
  });
  if (window.MLNewsRank) window.MLNewsRank.tick();   /* v4.8.6 · 랭킹 보드의 경과 시간만 갱신 */
  newsStatus();
}
/* 자동 갱신 — 뉴스 탭을 보는 동안 60초마다 */
function newsAutoTick() {
  if (state.nav !== 'news' || document.visibilityState !== 'visible') return;
  const now = Date.now();
  if (now - (NEWS.tickAt || 0) >= 5000) { NEWS.tickAt = now; newsTickLabels(); } // 상대 시간은 5초에 한 번만
  if (!NEWS.busy && now - NEWS.at >= NEWS_AUTO) loadNews(false, true);            // 60초 자동 갱신
}
function newsAnchor() {
  if (appScrollTop() < 140) return null;   /* v4.8.33 · #main 내부 스크롤 기준 */
  for (const el of $$('#newsList .nitem')) {
    const r = el.getBoundingClientRect();
    if (r.bottom > 90) return { link: el.getAttribute('href'), top: r.top };
  }
  return null;
}
function newsRestore(anchor) {
  if (!anchor) return;
  const el = $$('#newsList .nitem').find(a => a.getAttribute('href') === anchor.link);
  if (!el) return;
  const d = el.getBoundingClientRect().top - anchor.top;
  if (Math.abs(d) > 4) appScrollBy(d);   /* v4.8.33 · #main 내부 스크롤 기준 */
}
/* v4.11.1 · [#99021] Top10 뉴스를 펼쳐 둔 채 국내/해외/코인 탭을 눌러도 맨 위로 튀지 않게 —
   재렌더 중 목록 높이가 잠시 줄어 브라우저가 스크롤을 올려 버리지 않도록 최소 높이를 보존하고,
   렌더 직후 + rAF 2회까지 원래 스크롤 위치(scrollTop)를 그대로 복원한다. */
function newsHoldScroll(fn) {
  const sc = appScroller();
  const top = sc ? sc.scrollTop : (window.scrollY || 0);
  const listEl = $('#newsList');
  const prevMin = listEl ? listEl.style.minHeight : '';
  if (listEl) { const h = listEl.offsetHeight; if (h > 0) listEl.style.minHeight = h + 'px'; }
  try { fn(); } catch (err) { try { console.error('newsHoldScroll: ' + err); } catch (_) {} }
  const apply = () => {
    if (sc) { if (Math.abs(sc.scrollTop - top) > 0.5) sc.scrollTop = top; }
    else if (Math.abs((window.scrollY || 0) - top) > 0.5) window.scrollTo(0, top);
  };
  apply();
  const release = () => { if (listEl) { listEl.style.minHeight = prevMin || ''; apply(); } };
  if (typeof requestAnimationFrame === 'function') {
    requestAnimationFrame(() => { apply(); requestAnimationFrame(() => { apply(); release(); }); });
  } else release();
  try { updateScrollTop(); } catch (_) {}
}
function renderNews(silent) {
  const chipsEl = $('#newsChips'), listEl = $('#newsList'), foot = $('#newsFoot');
  if (!chipsEl || !listEl) return;
  const anchor = silent ? newsAnchor() : null;
  chipsEl.innerHTML = NEWS.cats.map(c => {
    const n = newsByCat(c.id).length;
    const tip = c.id === 'brk' ? '최근 핵심 속보·시장 주요 뉴스' : c.id === 'all' ? '전체 기사' : '';
    return `<button type="button" data-ncat="${c.id}" class="${NEWS.filter === c.id ? 'on' : ''}" aria-pressed="${NEWS.filter === c.id}"${tip ? ` title="${tip}"` : ''}>${c.label}<b class="cnt">${n}</b></button>`;
  }).join('');
  chipsEl.onclick = (e) => {
    const b = e.target.closest('[data-ncat]'); if (!b) return;
    if (NEWS.filter === b.dataset.ncat) return;
    /* v4.11.1 · [#99021] 탭 전환 때 맨 위로 보내던 appScrollTo(0) 제거 — 원래 스크롤 위치를 그대로 지킨다 */
    newsHoldScroll(() => {
      NEWS.filter = b.dataset.ncat;
      renderNews();
    });
  };
  const items = newsByCat(NEWS.filter);
  listEl.textContent = '';
  if (!items.length) {
    listEl.innerHTML = NEWS.busy
      ? '<div class="sloading"><span class="spinner"></span> 뉴스를 불러오는 중…</div>'
      : (NEWS.filter === 'brk'
        ? '<div class="sempty">최근 6시간 안에 핵심 속보가 없어요.<br>60초마다 자동으로 다시 확인합니다.</div>'
        : '<div class="sempty">불러온 뉴스가 없어요.<br><b>새로고침</b>을 눌러 다시 시도해 주세요.</div>');
  } else {
    const frag = document.createDocumentFragment();
    for (const it of items) {
      const fresh = newsIsFresh(it.ts);
      const a = document.createElement('a');
      a.className = 'nitem' + (fresh ? ' fresh' : '') + (it.cat === 'brk' ? ' brk' : '');
      a.href = it.link; a.target = '_blank'; a.rel = 'noopener noreferrer';
      a.dataset.ts = String(it.ts || 0);
      a.dataset.cat = it.cat;
      const top = document.createElement('div'); top.className = 'n-top';
      const tag = document.createElement('span'); tag.className = 'n-tag ' + it.cat; tag.textContent = NEWS_CAT_LABEL[it.cat] || it.tag || '';
      const nu = document.createElement('span'); nu.className = 'n-new'; nu.textContent = 'NEW'; nu.hidden = !(fresh && it.cat !== 'brk');
      const src = document.createElement('span'); src.className = 'n-src';
      src.textContent = it.tag && it.tag !== tag.textContent ? `${it.src} · ${it.tag}` : (it.src || '');
      const tm = document.createElement('span'); tm.className = 'n-time'; tm.textContent = newsAgo(it.ts);
      top.append(tag, nu, src, tm);
      const h = document.createElement('div'); h.className = 'n-title'; h.textContent = it.title || '제목 없음';
      a.append(top, h);
      if (it.desc) { const d = document.createElement('div'); d.className = 'n-desc'; d.textContent = it.desc; a.appendChild(d); }
      frag.appendChild(a);
    }
    listEl.appendChild(frag);
  }
  if (foot) {
    let txt = '';
    if (NEWS.at) {
      txt = `⚡속보 = 최근 핵심 속보·시장 주요 뉴스 · NEW = 최근 30분 기사.`;
      txt += ` 출처: 뉴시스(경제·산업) · CNBC(Economy·World·Asia) · MarketWatch · 블록미디어 · AMBCrypto · Bitcoin.com News — 언론사 RSS/REST 직접 수신(프록시·캐시 없음)`;
      if (NEWS.failed && NEWS.failed.length) txt += ` · 일부 출처 일시 오류(${NEWS.failed.join(', ')})`;
      txt += ' · 기사를 누르면 원문이 새 탭에서 열립니다.';
    } else if (NEWS.busy) {
      txt = '실시간 경제 뉴스를 불러오는 중…';
    }
    foot.textContent = txt;
  }
  newsStatus();
  if (anchor) newsRestore(anchor);
  rankNews();        /* v4.8.6 · 🔥 섹터별 핫뉴스 랭킹 보드 */
  mountV480();       /* v4.8.0 · 속보 목록이 갱신되면 위젯(거시 속보 알림)의 news ctx 도 따라간다 */
}

/* v4.8.6 · 🔥 섹터별 핫뉴스 랭킹 (v486_news_rank.js)
   뉴스 탭 상단 보드를 NEWS.items 로 그리고, 기사 클릭은 기존 상세 모달(#artModal)로 연결한다. */
function rankNews() {
  const M = window.MLNewsRank;
  if (!M) return;
  M.init({
    host: $('#newsRank'),
    getItems: () => (NEWS.pool && NEWS.pool.length ? NEWS.pool : NEWS.items),
    getRev: () => NEWS.rev,
    getAt: () => NEWS.at,
    onOpen: (it) => openNewsArticle(it.link, it),
    ago: newsAgo,
    onUpdate: () => M.render(true),
  });
  M.render();
}

/* ═════════ v4.7.0 · 🏠 홈 화면 ═════════
   실시간 전광판 · 글로벌 마켓 · 내 관심종목 · 오늘 주요 일정 · 실시간 속보를 모은 시작 화면.
   시세는 다른 화면과 같은 state.quotes 를 쓰고, 값이 갱신되면 paintHome() 이 글자만 바꾼다
   (전광판이 처음부터 다시 흐르지 않게 DOM 을 새로 그리지 않는다). */
const HOME_TICKER = ['kospi', 'kosdaq', 'kospi200f', 'spx', 'ndx', 'usdkrw', 'btc', 'gold'];
const HOME_BOARD = ['kospi', 'kosdaq', 'spx', 'ndx', 'kospi200f', 'esf', 'usdkrw', 'btc', 'eth', 'gold'];
const homeT = (s) => (window.ML ? ML.t(s) : s);
const impOf = (e) => (e && e.impact === 'High' ? 3 : e && e.impact === 'Medium' ? 2 : 1);

function homeTickerGroup(dup) {
  return HOME_TICKER.map((id) => {
    const it = itemById(id);
    if (!it) return '';
    const has = isNum(state.quotes[id] && state.quotes[id].p);
    return `<button class="tk-i" data-hid="${id}" type="button"${dup ? ' tabindex="-1" aria-hidden="true"' : ''}>
      <span class="n">${nm(it)}</span><span class="s" data-hsess="${id}" hidden></span><span class="p${has ? '' : ' skel'}">–</span><span class="c${has ? ' flat' : ' skel'}">–</span>
    </button>`;
  }).join('');
}
function homeQuickHtml() {
  return HOME_BOARD.map((id) => {
    const it = itemById(id);
    if (!it) return '';
    const has = isNum(state.quotes[id] && state.quotes[id].p);
    const usdtQ = (it.cat === 'coin' && it.key !== 'USDT')
      ? `<span class="q-usdt" data-hqu="${escAttr(id)}"${okxQuoteOf(it) ? '' : ' hidden'}>${okxRowInner(it)}</span>` : '';
    return `<button class="qc" data-hid="${id}" type="button">
      <span class="q-top"><span class="q-nm">${escHtml(nmShort(it))}</span><span class="q-sp" data-hspark="${id}"></span></span>
      <span class="q-p${has ? '' : ' skel'}" data-hp="${id}">–</span>
      <span class="q-c${has ? ' flat' : ' skel'}" data-hc="${id}">–</span>
      ${usdtQ}
    </button>`;
  }).join('');
}
function homeWatchHtml() {
  const list = orderedFor('watch', watched()).slice(0, 4);
  if (!list.length) return `<div class="hempty">${homeT('아직 담은 종목이 없어요.')}<br>${homeT('검색에서 ⭐를 눌러 담아보세요.')}</div>`;
  return list.map((it) => {
    const has = isNum(state.quotes[it.id] && state.quotes[it.id].p);
    return `<button class="hrow" data-hid="${it.id}" type="button">
      <span class="h-main"><span class="h-nm">${nm(it)}</span>
        <span class="h-mt"><span class="badge">${it.badge || 'ETC'}</span>${it.tk}</span></span>
      <span class="h-v"><span class="h-p${has ? '' : ' skel'}" data-hp="${it.id}">–</span><span class="h-c${has ? ' flat' : ' skel'}" data-hc="${it.id}">–</span></span>
    </button>`;
  }).join('');
}
/* 오늘 주요 일정 — 오늘 날짜의 일정을 중요도 높은 순으로 3개 */
function homeCalTop() {
  if (!CAL.data || !CAL.data.length) return [];
  const d0 = calStartOfDay(Date.now()), d1 = d0 + 864e5;
  const today = CAL.data.filter((e) => e.ts >= d0 && e.ts < d1);
  const pool = today.length ? today : CAL.data.filter((e) => e.ts >= Date.now());
  return pool.slice().sort((a, b) => impOf(b) - impOf(a) || a.ts - b.ts).slice(0, 3);
}
function homeCalHtml() {
  HOME_CAL_ROWS = [];
  if (!CAL.data) {
    return `<div class="hempty skelwrap"><span class="skel-line"></span><span class="skel-line short"></span></div>`;
  }
  const top = homeCalTop();
  HOME_CAL_ROWS = top;
  if (!top.length) return `<div class="hempty">${homeT('예정된 일정이 없어요')}</div>`;
  const L = calT();
  return top.map((e, i) => {
    const imp = impOf(e);
    const fired = e.actual != null && String(e.actual).trim() !== '';
    return `<button class="hrow" data-hcal="${i}" type="button">
      <span class="h-time">${e.allDay ? L.allDay : (e.time || '')}<em>${e.allDay ? '' : 'KST'}</em></span>
      <span class="h-main"><span class="h-nm">${calTitle(e)}</span>
        <span class="h-mt"><span class="badge ${CAL_BADGE[e.country] || ''}">${CAL_FLAG[e.country] || '🌐'} ${e.tag || e.country}</span><span class="h-st">${'★'.repeat(imp)}${'☆'.repeat(3 - imp)}</span></span></span>
      ${fired ? `<span class="h-act">${L.act} ${e.actual}</span>` : '<span class="h-go">›</span>'}
    </button>`;
  }).join('');
}
let HOME_CAL_ROWS = [];
/* 실시간 속보 — v4.8.3 · 진짜 속보 필터(newsByCat('brk')) 통과본 우선, 없으면 최신 3건 */
function homeNewsTop() {
  const arr = (NEWS.items || []);
  if (!arr.length) return [];
  const brk = newsByCat('brk');
  return (brk.length ? brk : arr).slice(0, 3);
}
function homeNewsHtml() {
  const top = homeNewsTop();
  if (!top.length) {
    if (NEWS.busy || !NEWS.at) return `<div class="hempty skelwrap"><span class="skel-line"></span><span class="skel-line"></span><span class="skel-line short"></span></div>`;
    return `<div class="hempty">${homeT('불러온 뉴스가 없어요.')}</div>`;
  }
  return top.map((x) => `<button class="hrow" data-hnews="1" type="button" data-hlink="${escAttr(x.link)}">
      <span class="h-main"><span class="h-nm">${newsClean(x.title, 120)}</span>
        <span class="h-mt"><span class="badge">${NEWS_CAT_LABEL[x.cat] || x.tag || ''}</span>${x.src || ''} · ${newsAgo(x.ts)}</span></span>
      ${newsIsFresh(x.ts) ? '<span class="h-new">NEW</span>' : '<span class="h-go">›</span>'}
    </button>`).join('');
}
function renderHome() {
  const tk = $('#hTkTrack');
  if (!tk) return;
  syncWatchLabels();
  /* v4.12.10 · 자동 갱신(캘린더·뉴스)마다 renderHome 이 불려도 전광판·퀵보드는 구성이 같으면 DOM 을 다시 만들지 않는다 */
  const tkSig = HOME_TICKER.join(',');
  if (tk.dataset.sig !== tkSig) { tk.dataset.sig = tkSig; tk.innerHTML = `<div class="tk-g">${homeTickerGroup(false)}</div><div class="tk-g">${homeTickerGroup(true)}</div>`; }
  /* v4.9.5 · 🌙 주말·야간 해외 추정가 — 글로벌 마켓 위. 첫 진입이면 데이터도 여기서 당긴다 */
  const ovh = $('#hOvWrap');
  if (ovh) {
    ovh.innerHTML = ovCardHtml();
    ovh.hidden = false;
    if (!OV.at && !OV.busy) loadOvRef();
    ovTileSparkSync();
  }
  const q = $('#hQuick');
  if (q) { const qSig = HOME_BOARD.join(','); if (q.dataset.sig !== qSig) { q.dataset.sig = qSig; q.innerHTML = homeQuickHtml(); } }
  const w = $('#hWatch'); if (w) w.innerHTML = homeWatchHtml();
  const c = $('#hCal');
  if (c) {
    c.innerHTML = homeCalHtml();
    c.querySelectorAll('[data-hcal]').forEach((el) => { el.__ev = HOME_CAL_ROWS[+el.dataset.hcal] || null; });
  }
  const n = $('#hNews'); if (n) n.innerHTML = homeNewsHtml();
  renderMktTrend();                 // v4.7.1 · 코스피·코스닥 투자자 매매동향
  /* v4.8.0 · 무거운 후속 데이터(매동·캘린더·뉴스)는 첫 화면을 그린 뒤에 채운다 — setNav('home') 가 예약한다 */
  const f = $('#hFine');
  if (f) {
    const at = state.lastOk || new Date();
    f.textContent = homeT('시세') + ' ' + clockFmt.format(at) + ' KST · ' +
      (INV.data ? homeT('경제 일정 인베스팅 실시간') : homeT('경제 일정 2분마다 갱신')) +
      ' · ' + homeT('참고용 시세예요. 투자 판단의 책임은 본인에게 있습니다.');
  }
  paintHome();
  mountV480();       /* v4.8.0 · 위젯에 최신 시세·뉴스를 넘긴다(이미 붙었으면 ctx 만 새로) */
}
function flashOnChange(el, p) {
  /* v4.10.5 · 홈 카드·전광판 가격 변동 미세 플래시 — 이전 값은 요소에 기억한다 */
  if (!el) return;
  const prev = el._lastP;
  if (isNum(p)) {
    if (isNum(prev) && p !== prev) flashEl(el, p > prev ? 'up' : 'down');
    el._lastP = p;
  }
}
function paintHome() {
  if (state.nav !== 'home') return;
  const ovd = $$('.ov-diff');
  if (ovd.length) { const dt = ovDiffFutTxt(); ovd.forEach((el) => { if (el.textContent !== dt) el.textContent = dt; }); }
  $$('#hTkTrack .tk-i').forEach((el) => {
    const it = itemById(el.dataset.hid);
    if (!it) return;
    const q = state.quotes[it.id], ch = changePair(it, q);
    const p = el.querySelector('.p'), c = el.querySelector('.c');
    if (p) {
      p.textContent = pricePlain(it, q && q.p); if (isNum(q && q.p)) p.classList.remove('skel');
      flashOnChange(p, q && q.p);
    }
    if (c) {
      c.className = 'c ' + (isNum(q && q.p) ? ch.cls : 'skel');
      c.textContent = isNum(q && q.p) ? (ch.pct ? `${ch.abs} ${ch.pct}` : ch.abs) : '–';
    }
    /* v4.9.9g · 전광판에도 국내선물 마지막 거래 세션 배지(야간 마감 / 주간 마감) */
    const sb = el.querySelector('[data-hsess]');
    if (sb) {
      const fb = futSessBadge(it, q);
      if (fb) { sb.textContent = fb.label; sb.className = 's ' + fb.cls; sb.hidden = false; sb.title = futSessTip(it, q); }
      else { sb.hidden = true; }
    }
  });
  $$('#hQuick .qc').forEach((el) => {
    const id = el.dataset.hid, it = itemById(id);
    if (!it) return;
    const q = state.quotes[id], ch = changePair(it, q);
    const p = el.querySelector('[data-hp]'), c = el.querySelector('[data-hc]'), sp = el.querySelector('[data-hspark]');
    if (p) {
      p.innerHTML = pricePlain(it, q && q.p);
      p.classList.remove('skel', 'up', 'down', 'flat');
      p.classList.add(isNum(q && q.p) ? ch.cls : 'skel');
      flashOnChange(p, q && q.p);   /* v4.10.5 · 미세 플래시 */
    }
    if (c) {
      const fb = futSessBadge(it, q);
      c.className = 'q-c ' + (isNum(q && q.p) ? ch.cls : 'skel');
      c.innerHTML = isNum(q && q.p)
        ? `<i>${ch.abs}</i>${ch.pct ? `<span class="pc">${ch.pct}</span>` : ''}${fb ? `<span class="q-sess ${fb.cls}" title="${escAttr(futSessTip(it, q))}">${fb.label}</span>` : ''}`
        : '–';
    }
    if (sp) {
      const vals = state.sparks[id];
      sp.innerHTML = (vals && vals.length > 2) ? sparkSvg(vals, ch.cls, 44, 20) : '';
    }
    /* v4.10.4 · 홈 코인 카드 OKX USDT 보조 줄 */
    const uq = el.querySelector('.q-usdt');
    if (uq) {
      const oq = okxQuoteOf(it);
      uq.hidden = !oq;
      const sig = oq ? (oq.p + '|' + oq.pc) : '';
      if (uq.getAttribute('data-ok') !== sig) { uq.setAttribute('data-ok', sig); uq.innerHTML = okxRowInner(it); }
    }
  });
  $$('#hWatch .hrow').forEach((el) => {
    const id = el.dataset.hid, it = itemById(id);
    if (!it) return;
    const q = state.quotes[id], ch = changePair(it, q);
    const p = el.querySelector('.h-p'), c = el.querySelector('.h-c');
    if (p) {
      p.textContent = pricePlain(it, q && q.p);
      p.classList.remove('skel', 'up', 'down', 'flat');
      p.classList.add(isNum(q && q.p) ? ch.cls : 'skel');
      flashOnChange(p, q && q.p);   /* v4.10.5 · 미세 플래시 */
    }
    if (c) { c.className = 'h-c ' + (isNum(q && q.p) ? ch.cls : 'skel'); c.textContent = isNum(q && q.p) ? (ch.pct ? `${ch.abs} ${ch.pct}` : ch.abs) : '–'; }
  });
}

/* ═════════ v4.7.1 · 📊 실시간 투자자 매매동향 (코스피 · 코스닥) ═════════
   네이버 금융 지수 trend API — 개인·외국인·기관 순매수 금액(억원, + 순매수 / - 순매도).
   워커(/proxy)로 20초 캐시해 받고, 홈을 보는 동안 25초마다 다시 읽는다.
   값이 없거나 순매수 0 이면 게이지 없이 숫자만 보여준다. */
/* ═════════ v4.7.2 · 📊 실시간 투자자 매매동향 (한투 KIS 1순위 · 네이버 폴백) ═════════
   워커 `/kis/trend/market` — KIS 시장별 투자자매매동향(일별)을 1순위로, 실패·빈값이면 네이버.
   홈 카드에서 오늘(장중 시간대별) · 일별 · 주별 · 월별 그래프를 그리고 25초마다 갱신한다.
   장 마감 뒤에는 배지를 `장마감` 으로 바꿔 실시간으로 오해하지 않게 한다. */
const MKT_TREND = { data: null, rows: {}, intra: {}, phase: '', at: 0, busy: false, err: false, sel: 'kospi', view: 'today',
  /* v4.8.23 · 선물 매매동향 [주간/야간/해외] + 야간 ΔOI + CFTC 포지션 */
  futMode: 'day', night: null, cftc: null, cftcSel: 'NQ', cftcAt: 0, cftcBusy: false, cftcErr: false };
const TR_MKTS = [['kospi', '코스피', 'KOSPI'], ['kosdaq', '코스닥', 'KOSDAQ'], ['fut', '코스피200 선물', 'FUT']];
const TR_VIEWS = [['today', '오늘'], ['day', '일별'], ['week', '주별'], ['month', '월별']];
const TR_DAYS = { today: 14, day: 14, week: 70, month: 160 };
const trApi = (path) => `${CF_PROXY}/kis/trend/${path}`;
function trPhaseLocal() {
  const d = new Date(Date.now() + 9 * 3600 * 1000);
  const dow = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
  if (dow === 0 || dow === 6) return 'weekend';
  if (mins < 9 * 60) return 'pre';
  if (mins <= 15 * 60 + 35) return 'open';
  return 'closed';
}
/* 배지 — 당일 데이터에만 붙는다. 장중이면 빨강 `● 실시간 (HH:MM 기준)`, 그 밖엔 회색 `장마감` */
function trBadge(phase, isToday, hm) {
  const T = homeT;
  const stamp = hm ? ` (${hm} ${T('기준')})` : '';
  if (isToday) {
    if (phase === 'open') return `<span class="trbadge live"><i></i>${T('실시간')}${stamp}</span>`;
    if (phase === 'pre') return `<span class="trbadge shut">${T('장전')}</span>`;   /* v4.12.3 · 장전에 `장마감`으로 잘못 표기되던 것 */
    return `<span class="trbadge shut">${T('장마감')}</span>`;
  }
  /* 오늘 확정치가 아직 없는데 장중이면(개장 직후) 날짜만 보여주고 배지는 붙이지 않는다 */
  if (phase === 'open') return '';
  if (phase === 'pre') return `<span class="trbadge shut">${T('장전')}</span>`;
  return `<span class="trbadge shut">${T('장마감')}</span>`;
}
/* ═════════ v4.8.4 · 코스피200 선물 매매동향 — 주간장 / 야간장 구분 ═════════
   야간선물(18:00~06:00)은 KRX·네이버가 장중 투자자별 매매동향을 주지 않아
   직전 주간 정규장 마감 수치가 그대로 온다 — 배지·기준 시각으로 구분해 보여 준다. */
function futSessionNow() {
  const d = new Date(Date.now() + 9 * 3600 * 1000);
  const dow = d.getUTCDay(), mins = d.getUTCHours() * 60 + d.getUTCMinutes();
  const hm = String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0');
  const weekday = dow >= 1 && dow <= 5;
  if (weekday && mins >= 8 * 60 + 45 && mins <= 15 * 60 + 45) return { s: 'day', hm };
  if (weekday && (mins >= 18 * 60 || mins < 6 * 60)) return { s: 'night', hm };
  return { s: 'closed', hm };
}
function trKstHM(ts) {
  const t = (isNum(ts) && ts > 0) ? ts : Date.now();
  const d = new Date(t + 9 * 3600 * 1000);
  return String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0');
}
function trMDHM(ts) {
  const t = (isNum(ts) && ts > 0) ? ts : Date.now();
  const d = new Date(t + 9 * 3600 * 1000);
  return String(d.getUTCMonth() + 1).padStart(2, '0') + '.' + String(d.getUTCDate()).padStart(2, '0') + ' ' + trKstHM(t) + ' 기준';
}
function futBadgeHtml(sess) {
  const T = homeT;
  if (sess === 'day') return `<span class="trbadge live fut"><i></i>☀️ ${T('주간장')} · ● ${T('실시간')}</span>`;
  if (sess === 'night') return `<span class="trbadge night fut">🌙 ${T('야간장 (주간 마감 기준)')}</span>`;
  return `<span class="trbadge shut fut">${T('주간장 마감')}</span>`;
}
function futNoteText(sess) {
  if (sess === 'night') return '야간선물은 실시간 투자자별 매매동향이 제공되지 않아 직전 주간 정규장 마감 수치예요.';
  if (sess === 'day') return '주간 정규장(08:45~15:45) 실시간 투자자별 순매수 금액이에요(억원, 네이버 금융).';
  return '주간 정규장 마감 기준 투자자별 순매수 금액이에요(억원, 네이버 금융).';
}
function mktNum(v) {
  const n = parseFloat(String(v == null ? '' : v).replace(/[+,%\s]/g, ''));
  return Number.isFinite(n) ? n : NaN;
}
function mktTrendParse(j) {
  if (!j || typeof j !== 'object' || !j.ok) return null;
  return {
    d: String(j.bizdate || '').slice(0, 8),
    p: mktNum(j.personalValue), f: mktNum(j.foreignValue), o: mktNum(j.institutionalValue),
    src: j.src || '', ts: isNum(j.ts) ? j.ts : 0,
  };
}
function trAmt(v, dp = 0) {
  if (!isNum(v)) return '–';
  const body = fmt(Math.abs(v), dp);
  return v > 0 ? '+' + body : v < 0 ? '-' + body : '0';
}
/* v4.9.9d · 막대 위 수치 라벨 — 1,000 = 1K (억원 단위 매매동향 막대 전용).
   예: 1500 → 1.5K · 500 → 0.5K · -1230 → -1.2K · 10000 → 10.0K.
   0에 가까운 막대(|v| < 50)는 0.0K 로 지저분해지지 않게 생략한다. */
function trBarK(v) {
  if (!isNum(v) || Math.abs(v) < 50) return '';
  return (v < 0 ? '-' : '') + (Math.abs(v) / 1000).toFixed(1) + 'K';
}
function trDate(d) {
  const s = String(d || '');
  return s.length >= 8 ? `${s.slice(0, 4)}.${s.slice(4, 6)}.${s.slice(6, 8)}` : '';
}
function trMMDD(d) {
  const s = String(d || '');
  return s.length >= 8 ? `${s.slice(4, 6)}.${s.slice(6, 8)}` : '';
}
function kstToday() {
  const d = new Date(Date.now() + 9 * 3600 * 1000);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}`;
}

/* ── 공용 차트 도구 — 홈 카드·종목 상세가 같은 색/축 규칙을 쓴다 ── */
const TRC_COL = {
  dark: { p: '#FBBF24', f: '#F6465D', o: '#38BDF8' },
  light: { p: '#D97706', f: '#E11D48', o: '#0284C7' },
};
function trPalette() {
  const light = (document.documentElement.dataset.theme || 'dark') === 'light';
  return {
    light, C: TRC_COL[light ? 'light' : 'dark'],
    tx3: light ? '#8b95a7' : '#66717f', line: light ? '#e6eaf1' : '#1f2937',
    /* v4.8.1 · 날짜 칸 구분 — 교차 배경띠를 또렷하게, 경계선은 충분한 대비 */
    band: light ? 'rgba(15,23,42,.05)' : 'rgba(148,163,184,.09)',
    sep: light ? 'rgba(15,23,42,.20)' : 'rgba(148,163,184,.36)',
    panel: light ? '#f4f7fb' : '#0d141e',
  };
}
function trCv(cv, cssH) {
  const box = cv.parentElement;
  const cssW = Math.max(180, Math.round((box && box.clientWidth) || cv.clientWidth || 320));
  const dpr = Math.min(3, window.devicePixelRatio || 2);
  cv.width = Math.round(cssW * dpr); cv.height = Math.round(cssH * dpr);
  cv.style.height = cssH + 'px';
  const ctx = cv.getContext('2d');
  if (!ctx) return false;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);
  return { ctx, cssW, cssH };
}
const trFont = (ctx, px, w) => { ctx.font = `${w} ${px}px Pretendard, -apple-system, "Noto Sans KR", sans-serif`; };
/* 하단 툴팁 — 캔버스를 누르거나(터치) 마우스를 올리면 그 날짜/시각의 3주체 값을 크게 보여준다.
   v4.8.0 · 글자를 키우고(값 13px) 주체 색 점 + 3줄 배치로 바꿨다. 누른 자리에 세로 기준선도 같이 그린다. */
function trTipBind(cv, tipEl, slots, fmtVal, unit, labs) {
  if (!cv || !tipEl) return;
  cv.__trTip = { el: tipEl, slots, fmtVal, unit, labs: labs || null };
  if (cv.__trTipBound) return;
  cv.__trTipBound = true;
  let hideTimer = 0;
  const paint = (ev) => {
    const cur = cv.__trTip || {};
    const list = cur.slots || [], fmt = cur.fmtVal || ((v) => String(v));
    const el = cur.el;
    if (!el || !list.length) return;
    const r = cv.getBoundingClientRect();
    const x = (ev.touches ? ev.touches[0].clientX : ev.clientX) - r.left;
    let hit = null, best = Infinity;
    for (const s of list) {
      const d = Math.abs((s.x0 + s.x1) / 2 - x);
      if (d < best) { best = d; hit = s; }
    }
    if (!hit) return;
    clearTimeout(hideTimer);
    const T = homeT;
    const LB = cur.labs || { p: T('개인'), f: T('외국인'), o: T('기관') };
    /* v4.9.0 · 툴팁 헤더 — 날짜(왼쪽) · `단위: 억원`(오른쪽 끝) 좌우 정렬 */
    el.innerHTML = `<b class="trtip-h"><span class="trtip-d">${hit.label}</span>${cur.unit ? `<em class="trtip-u">${T('단위')}: ${cur.unit}</em>` : ''}</b>`
      + `<span class="tr"><i class="p"></i>${LB.p}<b class="p">${fmt(hit.p)}</b></span>`
      + `<span class="tr"><i class="f"></i>${LB.f}<b class="f">${fmt(hit.f)}</b></span>`
      + `<span class="tr"><i class="o"></i>${LB.o}<b class="o">${fmt(hit.o)}</b></span>`;
    el.hidden = false;
    const w = el.offsetWidth || 148;
    el.style.left = Math.max(4, Math.min(Math.max(4, r.width - w - 4), (hit.x0 + hit.x1) / 2 - w / 2)) + 'px';
    cv.__trSel = hit;
    if (cv.__trRedraw) cv.__trRedraw();
  };
  const hide = (ms) => {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => {
      tipEl.hidden = true;
      cv.__trSel = null;
      if (cv.__trRedraw) cv.__trRedraw();
    }, ms);
  };
  cv.addEventListener('pointerdown', (ev) => { cv.__trHold = 1; paint(ev); });
  cv.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse' || ev.buttons) paint(ev); });
  cv.addEventListener('pointerup', () => { cv.__trHold = 0; hide(2600); });
  cv.addEventListener('pointercancel', () => { cv.__trHold = 0; tipEl.hidden = true; cv.__trSel = null; if (cv.__trRedraw) cv.__trRedraw(); });
  cv.addEventListener('pointerleave', (ev) => { if (ev.pointerType === 'mouse' && !cv.__trHold) hide(60); });
}
/* 툴팁을 띄운 자리에 세로 기준선 — 막대·선 어느 쪽에서도 같은 규칙 */
function trFocusLine(ctx, x, top, bottom, P) {
  ctx.save();
  ctx.strokeStyle = P.light ? 'rgba(15,23,42,.40)' : 'rgba(255,255,255,.42)';
  ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
  ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, top - 2); ctx.lineTo(Math.round(x) + 0.5, bottom); ctx.stroke();
  ctx.restore();
}

/* ═════════ v4.9.0 · Y축 금액 눈금 + 가로 점선 가이드 ─────────────
   증권사 HTS/MTS처럼 0을 가운데 두고 위·아래 대칭 눈금(±step, ±top)을 그린다.
   데이터 최대값을 1·1.5·2·2.5·3·4·5·6·8·10 × 10^n 중 딱 떨어지는 눈금으로 올려
   눈금은 항상 5줄(+top · +step · 0 · -step · -top)이 된다. */
function trNiceAxis(maxVal) {
  const m = Math.max(1e-9, Math.abs(maxVal) || 0);
  const raw = m / 2;                                   // 위·아래 각각 2칸
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const cand = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
  let step = 10 * mag;
  for (const c of cand) { if (c * mag >= raw - 1e-9) { step = c * mag; break; } }
  const top = Math.max(step, Math.ceil(m / step - 1e-9) * step);
  return { step, top };
}
function trAxisLabel(v, step, fmtFn) {
  if (fmtFn) return v === 0 ? '0' : fmtFn(v);
  const a = Math.abs(v);
  const s = step < 0.05 ? a.toFixed(2) : step < 0.5 ? a.toFixed(1) : fmt(Math.round(a), 0);
  return (v > 0 ? '+' : v < 0 ? '-' : '') + s;
}
/* 왼쪽 여백 폭 — 가장 긴 눈금 글자(+top)에 맞춰 계산 */
function trYPadL(ctx, axis, fmtFn) {
  trFont(ctx, 8.5, 700);
  const w = Math.max(ctx.measureText(trAxisLabel(axis.top, axis.step, fmtFn)).width,
                     ctx.measureText(trAxisLabel(axis.step, axis.step, fmtFn)).width);
  return Math.max(30, Math.ceil(w) + 7);
}
/* 눈금 글자 + 점선 가이드라인 — 0선은 호출부에서 실선으로 그리므로 건너뛴다 */
function trYAxis(ctx, axis, geo, P, fmtFn) {
  const ticks = [axis.top, axis.step, 0, -axis.step, -axis.top];
  trFont(ctx, 8.5, 700);
  ticks.forEach((v) => {
    const y = Math.round(geo.yOf(v)) + 0.5;
    if (v !== 0) {
      ctx.save();
      ctx.strokeStyle = P.line; ctx.globalAlpha = 0.9; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(geo.padL, y); ctx.lineTo(geo.padL + geo.plotW, y); ctx.stroke();
      ctx.restore();
    }
    ctx.fillStyle = P.tx3; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    const ly = Math.max(geo.top + 5, Math.min(geo.top + geo.plotH - 4, y));
    ctx.fillText(trAxisLabel(v, axis.step, fmtFn), geo.padL - 4, ly);
  });
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
}

/* ── 오늘 장중 — X축 09:00~15:30 고정, 지금까지 채운다 ── */
function trDrawIntraday(cv, pts, phase, sel, opt) {
  const g = trCv(cv, 116); if (!g) return;
  const { ctx, cssW, cssH } = g, P = trPalette();
  /* v4.8.16 · opt 로 시간축을 바꿀 수 있다 — 코스피·코스닥 09:00~15:30 / 선물 08:45~15:45 */
  const minOfDay = (opt && opt.min) || 9 * 60, maxOfDay = (opt && opt.max) || 15 * 60 + 30;
  const ticks = (opt && opt.ticks) || [[540, '09:00', 'left'], [660, '11:00', 'center'], [780, '13:00', 'center'], [930, '15:30', 'right']];
  const hmOf = (x) => String(x.hm || String(x.t || '').replace(':', '')).padStart(4, '0');
  const list = (pts || []).filter((x) => !futPtZero(x)).map((x) => {
    const hm = hmOf(x);
    return { m: (+hm.slice(0, 2)) * 60 + (+hm.slice(2, 4)), p: x.p, f: x.f, o: x.o };
  }).filter((x) => x.m >= minOfDay && x.m <= maxOfDay);
  const all = list.flatMap((x) => [x.p, x.f, x.o]).filter(isNum);
  /* v4.9.0 · Y축 — 0 가운데 대칭 눈금(±step, ±top) + 가로 점선 가이드 */
  const axis = trNiceAxis(all.length ? Math.max(...all.map(Math.abs)) : 2000);
  const top = 12, bottom = 18;
  const padL = trYPadL(ctx, axis, null), padR = 4;
  const plotW = cssW - padL - padR, plotH = cssH - top - bottom;
  const zero = top + plotH / 2;
  const yOf = (v) => zero - (v / axis.top) * (plotH / 2 - 3);
  const xOf = (m) => padL + ((Math.max(minOfDay, Math.min(maxOfDay, m)) - minOfDay) / (maxOfDay - minOfDay)) * plotW;
  /* 세로 눈금 09:00 · 11:00 · 13:00 · 15:30 (선물은 08:45 · 11:00 · 13:00 · 15:45) */
  trFont(ctx, 8.5, 700); ctx.fillStyle = P.tx3; ctx.textBaseline = 'alphabetic';
  ticks.forEach(([m, lb, al]) => {
    const x = xOf(m);
    ctx.strokeStyle = P.line; ctx.globalAlpha = 0.7; ctx.beginPath();
    ctx.moveTo(Math.round(x) + 0.5, top - 4); ctx.lineTo(Math.round(x) + 0.5, top + plotH); ctx.stroke(); ctx.globalAlpha = 1;
    ctx.textAlign = al; ctx.fillText(lb, x, cssH - 4);
  });
  /* 0선(실선) + Y축 눈금·점선 */
  ctx.strokeStyle = P.line; ctx.beginPath(); ctx.moveTo(padL, Math.round(zero) + 0.5); ctx.lineTo(padL + plotW, Math.round(zero) + 0.5); ctx.stroke();
  trYAxis(ctx, axis, { padL, plotW, top, plotH, yOf }, P, null);
  if (!list.length) {
    trFont(ctx, 10, 700); ctx.fillStyle = P.tx3; ctx.textAlign = 'center';
    ctx.fillText(homeT('장중 시간대별 데이터가 아직 없어요'), padL + plotW / 2, zero - 6);
    cv.__trSlots = [];
    return;
  }
  const nowMin = (() => { const d = new Date(Date.now() + 9 * 3600 * 1000); return d.getUTCHours() * 60 + d.getUTCMinutes(); })();
  const endMin = (phase === 'open' && nowMin >= minOfDay && nowMin <= maxOfDay) ? nowMin : maxOfDay;
  [['p', P.C.p], ['f', P.C.f], ['o', P.C.o]].forEach(([k, col]) => {
    ctx.beginPath(); ctx.strokeStyle = col; ctx.lineWidth = 1.8; ctx.lineJoin = 'round';
    let started = false;
    for (const x of list) {
      if (x.m > endMin) break;
      const px = xOf(x.m), py = yOf(isNum(x[k]) ? x[k] : 0);
      if (!started) { ctx.moveTo(px, py); started = true; } else ctx.lineTo(px, py);
    }
    ctx.stroke();
    const last = list.filter((x) => x.m <= endMin).slice(-1)[0];
    if (last) {
      ctx.beginPath(); ctx.fillStyle = col;
      ctx.arc(xOf(last.m), yOf(isNum(last[k]) ? last[k] : 0), 2.1, 0, Math.PI * 2); ctx.fill();
    }
  });
  cv.__trSlots = list.map((x, i) => ({
    i, x0: xOf(x.m) - 6, x1: xOf(x.m) + 6,
    label: `${String(Math.floor(x.m / 60)).padStart(2, '0')}:${String(x.m % 60).padStart(2, '0')}`,
    p: x.p, f: x.f, o: x.o,
  }));
  /* 누른 자리 세로 기준선 + 3색 점 — 어느 시각을 보고 있는지 바로 보이게 */
  const pick = sel && isNum(sel.i) ? cv.__trSlots[sel.i] : null;
  if (pick) {
    const px = (pick.x0 + pick.x1) / 2;
    trFocusLine(ctx, px, top, top + plotH, P);
    [['p', P.C.p], ['f', P.C.f], ['o', P.C.o]].forEach(([k, col]) => {
      if (!isNum(pick[k])) return;
      ctx.beginPath(); ctx.fillStyle = col; ctx.strokeStyle = P.panel; ctx.lineWidth = 1.6;
      ctx.arc(px, yOf(pick[k]), 3.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    });
  }
}
/* v4.8.1 · X축 날짜 라벨 — 12칸 이하면 모든 칸에 빠짐없이.
   같은 달이면 일(05·08)만, 첫 칸·월이 바뀌는 칸은 월/일(12/04)로 짧게 적어 390px에서도 겹치지 않게. */
function trAxisLabels(list, mode) {
  return list.map((r, i) => {
    const s = String(r.label || '');
    if (mode === 'month') return s;                 // '25.12' 그대로
    const m = /^(\d{2})\.(\d{2})$/.exec(s);
    if (!m) return s;                               // '오늘' 등
    if (i === 0) return `${m[1]}/${m[2]}`;
    const pm = /^(\d{2})\.(\d{2})$/.exec(String((list[i - 1] || {}).label || ''));
    return (pm && pm[1] === m[1]) ? m[2] : `${m[1]}/${m[2]}`;
  });
}
/* 라벨 글자 크기 — 칸 폭에 맞춰 절대 겹치지 않게 줄인다 */
function trFitFont(ctx, labels, maxW) {
  let px = 8.5;
  trFont(ctx, px, 700);
  const widest = Math.max(1, ...labels.map((s) => ctx.measureText(String(s)).width));
  if (widest > maxW) { px = Math.max(6.5, Math.round(px * maxW / widest * 10) / 10); trFont(ctx, px, 700); }
  return px;
}
/* ── 기간별 막대 — 날짜 칸마다 교차 배경띠 + 선명한 경계선 + 3색 막대 ──
   v4.8.1 · 칸 경계를 확실히, 막대 그룹은 칸의 65~70% 이하(좌우 여백), X축은 12칸 이하면 전부 라벨. */
function trDrawBars(cv, groups, cssH = 128, sel, axisFmt, barFmt) {
  /* v4.9.9d · barFmt 를 주면 막대 끝에 수치 라벨을 그린다 — 라벨 자리를 위해 위·아래 여백을
     늘리고(총 26px) 그만큼 차트 높이도 키워 막대 영역(plotH)은 예전 그대로 둔다. */
  const hasLab = typeof barFmt === 'function';
  const g = trCv(cv, cssH + (hasLab ? 26 : 0)); if (!g) return;
  const { ctx, cssW, cssH: H } = g, P = trPalette();
  const top = hasLab ? 22 : 8, bottom = hasLab ? 30 : 18;
  const list = groups || [];
  if (!list.length) { trFont(ctx, 10, 700); ctx.fillStyle = P.tx3; ctx.textAlign = 'center'; ctx.fillText(homeT('표시할 데이터가 없어요'), cssW / 2, top + (H - top - bottom) / 2); cv.__trSlots = []; return; }
  const maxV = Math.max(1e-9, ...list.flatMap((r) => [r.p, r.f, r.o]).filter(isNum).map(Math.abs));
  /* v4.9.0 · Y축 — 0 가운데 대칭 눈금 + 가로 점선 가이드 */
  const axis = trNiceAxis(maxV);
  const padL = trYPadL(ctx, axis, axisFmt || null), padR = 4;
  const plotW = cssW - padL - padR, plotH = H - top - bottom;
  const zero = top + plotH / 2;
  const yOf = (v) => zero - (v / axis.top) * (plotH / 2 - 2);
  const slot = plotW / list.length;
  /* ① 날짜 칸 — 짝수 칸 또렷한 배경띠 + 칸마다 선명한 세로 경계선 */
  list.forEach((_, i) => {
    const x0 = padL + slot * i;
    if (i % 2 === 0) { ctx.fillStyle = P.band; ctx.fillRect(x0, top - 2, slot, plotH + 4); }
    if (i) {
      ctx.strokeStyle = P.sep; ctx.globalAlpha = 1; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(Math.round(x0) + 0.5, top - 2); ctx.lineTo(Math.round(x0) + 0.5, top + plotH + 2); ctx.stroke();
    }
  });
  /* 좌우 끝 테두리 */
  ctx.strokeStyle = P.sep; ctx.globalAlpha = 0.55; ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(padL + 0.5, top - 2); ctx.lineTo(padL + 0.5, top + plotH + 2);
  ctx.moveTo(Math.round(padL + plotW) - 0.5, top - 2); ctx.lineTo(Math.round(padL + plotW) - 0.5, top + plotH + 2);
  ctx.stroke(); ctx.globalAlpha = 1;
  /* ② 0선 + Y축 눈금·점선 가이드 */
  ctx.strokeStyle = P.tx3; ctx.globalAlpha = 0.6; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(padL, Math.round(zero) + 0.5); ctx.lineTo(padL + plotW, Math.round(zero) + 0.5); ctx.stroke(); ctx.globalAlpha = 1;
  trYAxis(ctx, axis, { padL, plotW, top, plotH, yOf }, P, axisFmt || null);
  /* ③ 막대 — 그룹 전체 폭이 칸의 68% 이하(이웃 칸 막대와 붙지 않게 좌우 여백) · 넓은 차트(오늘 1칸 등)는 막대를 조금 더 두껍게 */
  const groupW = Math.min(slot * 0.68, slot > 160 ? 110 : 54);
  const gap = Math.max(1, groupW * 0.08);
  const bw = Math.max(2.2, (groupW - gap * 2) / 3);
  const hi = sel && isNum(sel.i) ? sel.i : -1;
  const barRects = [];
  list.forEach((r, i) => {
    const cx = padL + slot * (i + 0.5);
    const gx = cx - (bw * 3 + gap * 2) / 2;
    [['p', P.C.p], ['f', P.C.f], ['o', P.C.o]].forEach(([k, col], si) => {
      const v = r[k];
      if (!isNum(v) || v === 0) return;
      const h = Math.max(1.4, (Math.abs(v) / axis.top) * (plotH / 2 - 2));
      const x = gx + si * (bw + gap);
      ctx.fillStyle = col; ctx.globalAlpha = hi < 0 || hi === i ? 1 : 0.42;
      roundRect(ctx, x, v > 0 ? zero - h : zero, bw, h, Math.min(1.8, bw / 2));
      ctx.fill(); ctx.globalAlpha = 1;
      if (hasLab) barRects.push({ x0: x, x1: x + bw, y0: v > 0 ? zero - h : zero, y1: v > 0 ? zero : zero + h });
    });
  });
  /* ③-b v4.9.9d · 막대 수치 라벨(K) — 양수는 막대 위 4px, 음수는 막대 아래 4px · 글자색은 막대와 같은 주체 색.
     모바일 10거래일처럼 칸이 좁으면 큰 값부터 자리를 잡고, 이미 놓은 라벨과 겹치는 라벨은 건너뛴다. */
  if (hasLab) {
    const fs = bw >= 15 ? 10 : bw >= 9 ? 9.5 : 9;
    trFont(ctx, fs, 800);
    const cands = [];
    list.forEach((r, i) => {
      const cx = padL + slot * (i + 0.5);
      const gx = cx - (bw * 3 + gap * 2) / 2;
      [['p', P.C.p], ['f', P.C.f], ['o', P.C.o]].forEach(([k, col], si) => {
        const v = r[k];
        if (!isNum(v) || v === 0) return;
        const txt = barFmt(v);
        if (!txt) return;
        const h = Math.max(1.4, (Math.abs(v) / axis.top) * (plotH / 2 - 2));
        const tx = gx + si * (bw + gap) + bw / 2;
        const w = ctx.measureText(txt).width;
        const y = v > 0 ? zero - h - 4 : zero + h + 4;     // 양수: 글자 아래끝(alphabetic) · 음수: 글자 위끝(top)
        const rect = v > 0 ? { x0: tx - w / 2 - 1.2, x1: tx + w / 2 + 1.2, y0: y - fs, y1: y + 1 }
                           : { x0: tx - w / 2 - 1.2, x1: tx + w / 2 + 1.2, y0: y - 1, y1: y + fs };
        cands.push({ txt, col, tx, y, v, i, rect, mag: Math.abs(v) });
      });
    });
    cands.sort((a, b) => b.mag - a.mag);
    const placed = [];
    cands.forEach((c) => {
      const R = c.rect;
      if (R.y0 < 1 || R.y1 > H - 13) return;               // 위끝 잘림 · 아래 X축 날짜 라벨과 겹침 방지
      if (barRects.some((b) => R.x0 < b.x1 + 1 && R.x1 > b.x0 - 1 && R.y0 < b.y1 + 1 && R.y1 > b.y0 - 1)) return;   // 다른 막대 위에 덮어쓰지 않게
      if (placed.some((p) => R.x0 < p.x1 && R.x1 > p.x0 && R.y0 < p.y1 && R.y1 > p.y0)) return;
      placed.push(R);
      ctx.globalAlpha = hi < 0 || hi === c.i ? 1 : 0.42;
      ctx.fillStyle = c.col; ctx.textAlign = 'center';
      ctx.textBaseline = c.v > 0 ? 'alphabetic' : 'top';
      ctx.fillText(c.txt, c.tx, c.y);
    });
    ctx.globalAlpha = 1; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  }
  /* ④ X축 라벨 — 12칸 이하면 모든 칸에 빠짐없이, 넘으면 3개만 */
  ctx.textBaseline = 'alphabetic';
  if (list.length <= 12) {
    const labs = trAxisLabels(list, list.trMode);
    trFitFont(ctx, labs, Math.max(14, slot - 2));
    ctx.fillStyle = P.tx3; ctx.textAlign = 'center';
    labs.forEach((s, i) => ctx.fillText(s, padL + slot * (i + 0.5), H - 4));
  } else {
    trFont(ctx, 8.5, 700); ctx.fillStyle = P.tx3;
    const idx = [0, Math.floor((list.length - 1) / 2), list.length - 1];
    idx.forEach((n, k) => {
      ctx.textAlign = k === 0 ? 'left' : k === idx.length - 1 ? 'right' : 'center';
      const x = k === 0 ? padL : k === idx.length - 1 ? padL + plotW : padL + slot * (n + 0.5);
      ctx.fillText(String(list[n].label || ''), x, H - 4);
    });
  }
  cv.__trSlots = list.map((r, i) => ({ i, x0: padL + slot * i, x1: padL + slot * (i + 1), label: r.label, p: r.p, f: r.f, o: r.o }));
  if (hi >= 0 && hi < list.length) trFocusLine(ctx, padL + slot * (hi + 0.5), top, top + plotH, P);
}
/* ── 누적 추세 — 0선 기준 3색 선, 끝점에 이름+값 ──
   v4.8.0 · 끝점 숫자를 `+1,760만` 처럼 줄여 쓴다(길게 붙어 잘리던 문제). fmt 를 안 주면 주식 수 축약. */
function trDrawCum(cv, groups, cssH = 124, sel, fmt) {
  const g = trCv(cv, cssH); if (!g) return;
  const { ctx, cssW, cssH: H } = g, P = trPalette();
  const f = fmt || ((v) => (isNum(v) ? trQty(v) : '–'));
  const list = groups || [];
  if (!list.length) { trFont(ctx, 10, 700); ctx.fillStyle = P.tx3; ctx.textAlign = 'center'; ctx.fillText(homeT('표시할 데이터가 없어요'), cssW / 2, 12 + (H - 29) / 2); cv.__trSlots = []; return; }
  const cum = []; let sp = 0, sf = 0, so = 0;
  for (const r of list) {
    sp += isNum(r.p) ? r.p : 0; sf += isNum(r.f) ? r.f : 0; so += isNum(r.o) ? r.o : 0;
    cum.push({ label: r.label, p: sp, f: sf, o: so });
  }
  const all = cum.flatMap((r) => [r.p, r.f, r.o]);
  /* v4.9.0 · Y축 — 0 가운데 대칭 눈금 + 가로 점선 가이드 (fmt 가 있으면 같은 축약 표기) */
  const axis = trNiceAxis(Math.max(1e-9, ...all.map((v) => Math.abs(v))));
  const top = 12, bottom = 17;
  const padL = trYPadL(ctx, axis, fmt || null);
  const padR = trCumPadR(ctx, f, cum);
  const plotW = cssW - padL - padR, plotH = H - top - bottom;
  const zero = top + plotH / 2;
  const xOf = (i) => padL + (cum.length === 1 ? plotW / 2 : (plotW / (cum.length - 1)) * i);
  const yOf = (v) => zero - (v / axis.top) * (plotH / 2 - 2);
  /* ① 날짜 칸 — 짝수 칸 교차 배경띠 + 지점마다 옅은 세로 구분선 (v4.8.1) */
  const step = cum.length > 1 ? plotW / (cum.length - 1) : plotW;
  cum.forEach((_, i) => {
    const x = xOf(i);
    if (i % 2 === 0) {
      const bx0 = Math.max(padL, x - step / 2), bx1 = Math.min(padL + plotW, x + step / 2);
      ctx.fillStyle = P.band; ctx.fillRect(bx0, top - 2, Math.max(0, bx1 - bx0), plotH + 4);
    }
    if (i) {
      ctx.strokeStyle = P.sep; ctx.globalAlpha = 0.5; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, top - 2); ctx.lineTo(Math.round(x) + 0.5, top + plotH + 2); ctx.stroke(); ctx.globalAlpha = 1;
    }
  });
  ctx.strokeStyle = P.line; ctx.beginPath(); ctx.moveTo(padL, Math.round(zero) + 0.5); ctx.lineTo(padL + plotW, Math.round(zero) + 0.5); ctx.stroke();
  trYAxis(ctx, axis, { padL, plotW, top, plotH, yOf }, P, fmt || null);
  /* 끝점 라벨 — 겹치지 않게 위아래로 밀어 놓는다 */
  const labs = [];
  [['p', P.C.p], ['f', P.C.f], ['o', P.C.o]].forEach(([k, col]) => {
    ctx.beginPath(); ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.lineJoin = 'round';
    cum.forEach((r, i) => { const x = xOf(i), y = yOf(r[k]); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
    ctx.stroke();
    const last = cum[cum.length - 1];
    ctx.beginPath(); ctx.fillStyle = col; ctx.arc(xOf(cum.length - 1), yOf(last[k]), 2.2, 0, Math.PI * 2); ctx.fill();
    labs.push({ k, col, y: Math.max(top + 6, Math.min(H - bottom, yOf(last[k]))), txt: f(last[k]) });
  });
  labs.sort((a, b) => a.y - b.y);
  for (let i = 1; i < labs.length; i++) if (labs[i].y - labs[i - 1].y < 11) labs[i].y = labs[i - 1].y + 11;
  for (let i = labs.length - 1; i >= 0; i--) {
    const lim = H - bottom + 2;
    if (labs[i].y > lim) { labs[i].y = lim; if (i) labs[i - 1].y = Math.min(labs[i - 1].y, lim - 11); }
  }
  labs.forEach((L) => {
    trFont(ctx, 9, 800); ctx.fillStyle = L.col; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillText(L.txt, padL + plotW + 5, L.y);
  });
  /* X축 날짜 라벨 — 12칸 이하면 모든 지점에 빠짐없이(막대와 같은 규칙), 넘으면 3개만 */
  ctx.textBaseline = 'alphabetic';
  if (cum.length <= 12) {
    const xLabs = trAxisLabels(cum, list.trMode);
    trFitFont(ctx, xLabs, Math.max(14, step - 4));
    ctx.fillStyle = P.tx3;
    xLabs.forEach((s, i) => {
      const lastI = i === xLabs.length - 1;
      ctx.textAlign = i === 0 ? 'left' : lastI ? 'right' : 'center';
      ctx.fillText(s, i === 0 ? padL : lastI ? padL + plotW : xOf(i), H - 4);
    });
  } else {
    trFont(ctx, 8.5, 700); ctx.fillStyle = P.tx3;
    const idx = [0, Math.floor((cum.length - 1) / 2), cum.length - 1];
    idx.forEach((n, k) => {
      ctx.textAlign = k === 0 ? 'left' : k === idx.length - 1 ? 'right' : 'center';
      ctx.fillText(cum[n].label, k === 0 ? padL : k === idx.length - 1 ? padL + plotW : xOf(n), H - 4);
    });
  }
  cv.__trSlots = cum.map((r, i) => ({ i, x0: xOf(i) - 8, x1: xOf(i) + 8, label: r.label, p: r.p, f: r.f, o: r.o }));
  const hi = sel && isNum(sel.i) ? sel.i : -1;
  if (hi >= 0 && hi < cum.length) trFocusLine(ctx, xOf(hi), top, top + plotH, P);
}
/* 누적 그래프 오른쪽 여백 — 끝점 라벨(축약) 길이에 맞춰 넓힌다 */
function trCumPadR(ctx, f, cum) {
  const last = cum[cum.length - 1];
  if (!last) return 40;
  trFont(ctx, 9, 800);
  const w = Math.max(ctx.measureText(f(last.p)).width, ctx.measureText(f(last.f)).width, ctx.measureText(f(last.o)).width);
  return Math.max(34, Math.min(74, Math.round(w) + 9));
}
/* ── 일·주·월 집계 ── */
function trAgg(rows, mode) {
  const list = (rows || []).slice().sort((a, b) => (a.d < b.d ? -1 : 1));  // 과거 → 최근
  if (mode === 'day') {
    const out = list.slice(-10).map((r) => ({ label: trMMDD(r.d), d: r.d, c: r.c, p: r.p, f: r.f, o: r.o, n: 1 }));
    out.trMode = mode; return out;
  }
  const map = new Map();
  for (const r of list) {
    let key;
    if (mode === 'week') {
      const t = new Date(`${r.d.slice(0, 4)}-${r.d.slice(4, 6)}-${r.d.slice(6, 8)}T00:00:00Z`);
      const dow = (t.getUTCDay() + 6) % 7;                         // 월요일 시작
      const mon = new Date(t.getTime() - dow * 86400000);
      key = mon.toISOString().slice(0, 10).replace(/-/g, '');
    } else key = r.d.slice(0, 6);
    const cur = map.get(key) || { key, p: 0, f: 0, o: 0, c: r.c, d: r.d, n: 0 };
    cur.p += isNum(r.p) ? r.p : 0; cur.f += isNum(r.f) ? r.f : 0; cur.o += isNum(r.o) ? r.o : 0;
    cur.c = r.c; cur.d = r.d; cur.n++;
    map.set(key, cur);
  }
  const arr = Array.from(map.values());
  const lim = mode === 'week' ? 8 : 6;
  const out = arr.slice(-lim).map((r) => ({
    label: mode === 'week' ? trMMDD(r.key) : `${r.key.slice(2, 4)}.${r.key.slice(4, 6)}`,
    d: r.d, c: r.c, p: r.p, f: r.f, o: r.o, n: r.n,
  }));
  out.trMode = mode; return out;
}
function noteForView() {
  if (MKT_TREND.view !== 'today') return '한투 KIS 일별 투자자 매매동향을 주·월 단위로 합산했어요(억원).';
  const intra = MKT_TREND.intra[MKT_TREND.sel];
  if (MKT_TREND.sel === 'fut') {
    const n = intra && intra.pts ? intra.pts.length : 0;
    if (n >= 2) return '오늘 주간 정규장(08:45~15:45)을 5분 단위로 누적한 실시간 꺾은선 흐름이에요(억원).';
    return '장중 5분 단위로 실시간 꺾은선이 자동 누적됩니다. 지금은 오늘 하루 3주체 막대로 보여줘요(억원).';
  }
  if (intra && intra.pts && intra.pts.length) return '오늘 장중 09:00~15:30 투자자별 누적 순매수 흐름이에요(억원).';
  return '장중 시간대별 원천이 없어 최근 거래일 수급 흐름으로 보여줘요(억원).';
}
function bindMktChips() {
  const box = $('#hTrend'); if (!box) return;
  box.querySelectorAll('[data-trmk]').forEach((b) => { b.onclick = () => { MKT_TREND.sel = b.dataset.trmk; renderMktTrend(); }; });
  /* v4.8.23 · 선물 [주간 / 야간 / 해외] 전환 */
  box.querySelectorAll('[data-futm]').forEach((b) => {
    b.onclick = async () => {
      if (MKT_TREND.futMode === b.dataset.futm) return;
      MKT_TREND.futMode = b.dataset.futm;
      renderMktTrend();
      if (MKT_TREND.futMode === 'cftc' && !(MKT_TREND.cftc && MKT_TREND.cftc.ok)) await loadCftc();
      else if (MKT_TREND.futMode === 'night') await loadMktTrend(true);
    };
  });
  box.querySelectorAll('[data-cfid]').forEach((b) => { b.onclick = () => { MKT_TREND.cftcSel = b.dataset.cfid; renderMktTrend(); }; });
  box.querySelectorAll('[data-trvw]').forEach((b) => {
    b.onclick = async () => {
      if (MKT_TREND.view === b.dataset.trvw) return;
      MKT_TREND.view = b.dataset.trvw;
      MKT_TREND.loading = true;
      renderMktTrend();          // 버튼을 누른 즉시 그 보기로 다시 그린다(가진 자료로 먼저)
      await loadMktTrend(true);
      MKT_TREND.loading = false;
      renderMktTrend();          // 기간별 자료가 다 도착했으면 마지막으로 한 번 더
    };
  });
  $$('#hTrend .trm').forEach((el) => { el.onclick = () => openSheet(String(el.dataset.trm).toLowerCase() === 'fut' ? 'kospi200f' : String(el.dataset.trm).toLowerCase()); });
}
function paintHomeTrend(keepSel) {
  const cv = $('#hTrCv'); if (!cv) return;
  const tip = $('#hTrTip');
  const key = MKT_TREND.sel;
  const D = MKT_TREND.data && MKT_TREND.data[key];
  const rows = (MKT_TREND.rows[key] || (D ? [D] : [])).slice().sort((a, b) => (a.d < b.d ? -1 : 1));
  const keep = keepSel ? cv.__trSel : null;
  cv.__trRedraw = () => paintHomeTrend(true);
  if (MKT_TREND.view === 'today') {
    const intra = MKT_TREND.intra[key];
    const rawPts = (intra && intra.pts) || [];
    /* v4.8.22 · 장 마감 확정 — 마지막 점이 오늘 확정치(15:30/15:45)와 어긋나면 확정점으로 맞춰 그린다 */
    const pts = rawPts.length ? trEffPts(key, rows, intra) : rawPts;
    /* v4.8.16 · 선물은 장중 점이 2개 이상 모여야 꺾은선, 1점 이하는 막대 1세트 + 자동 누적 안내 */
    const useLine = !!(pts.length && (key !== 'fut' || pts.length >= 2));
    if (useLine) {
      trDrawIntraday(cv, pts, MKT_TREND.phase, keep, key === 'fut' ? FUT_AXIS : null);
    } else {
      /* 장중 시계열이 없으면 오늘 하루 3주체만 — 일별(10거래일) 막대와 모양부터 다르게 보여 준다 */
      const last = rows[rows.length - 1];
      const groups = last ? [{ label: homeT('오늘'), d: last.d, p: last.p, f: last.f, o: last.o }] : [];
      trDrawBars(cv, groups, 116, keep, null, trBarK);
    }
  } else {
    trDrawBars(cv, trAgg(rows, MKT_TREND.view), 116, keep, null, trBarK);
  }
  if (tip) trTipBind(cv, tip, cv.__trSlots, (v) => trAmt(v), homeT('억원'));
}
async function loadMktTrend(force) {
  /* 앞선 요청이 아직 돌고 있으면 ⇒ 기다린 뒤, 강제(탭 전환)면 새 기간으로 다시 읽는다.
     (기다리지 않고 돌아가면 주별·월별 탭을 빨리 누를 때 이전 기간 자료가 남는다) */
  if (MKT_TREND.busy && MKT_TREND._p) {
    try { await MKT_TREND._p; } catch (_) {}
    if (!force) return MKT_TREND.data;
  }
  const days = TR_DAYS[MKT_TREND.view] || 14;
  const ttl = days > 40 ? 120000 : 20000;
  if (!force && MKT_TREND.data && Date.now() - MKT_TREND.at < ttl) return MKT_TREND.data;
  MKT_TREND.busy = true;
  const run = loadMktTrendRun(days);
  MKT_TREND._p = run;
  try { await run; } finally { MKT_TREND.busy = false; MKT_TREND._p = null; }
  renderMktTrend();
  return MKT_TREND.data;
}
async function loadMktTrendRun(days) {
  let ok = false;
  try {
    const res = await Promise.all(TR_MKTS.map(([, , m]) =>
      mlApiJSON(`/kis/trend/market?market=${m}&days=${days}`, 16000).catch(() => null)));
    const data = {}, rows = {}, intra = {};
    let phase = '', night = MKT_TREND.night;
    res.forEach((j, i) => {
      const [k] = TR_MKTS[i];
      const d = mktTrendParse(j);
      if (d) data[k] = d;
      if (j && Array.isArray(j.rows)) rows[k] = j.rows;
      const ni = futIntraNorm(j && j.intraday);
      if (ni && ni.pts.length) intra[k] = ni;
      if (j && j.phase) phase = j.phase;
      if (k === 'fut') { const nn = futNightNorm(j && j.night); if (nn) night = nn; }   /* v4.8.23 · 야간 ΔOI */
    });
    if (data.kospi || data.kosdaq || data.fut) {
      MKT_TREND.data = data; MKT_TREND.rows = rows; MKT_TREND.intra = intra;
      MKT_TREND.phase = phase || trPhaseLocal();
      MKT_TREND.night = night;
      MKT_TREND.at = Date.now(); ok = true;
    }
    MKT_TREND.err = !ok;
  } catch (_) { MKT_TREND.err = true; }
  return MKT_TREND.data;
}
/* ═════════ v4.8.0 · 매매동향을 한눈에 — 고정 범례 · 큰 숫자 카드 · 보기 안내 ═════════
   사용자 피드백: 무슨 색이 누구인지, 지금 값이 얼마인지, '오늘'과 '일별'이 뭐가 다른지 모르겠다.
   → 색은 **누가**(개인 노랑 · 외국인 🔴 · 기관 🔵), 위치·부호는 **방향**(0선 위/오른쪽 = 순매수)으로 통일한다. */
function trWd(d) {
  const s = String(d || '');
  if (s.length < 8) return '';
  const t = new Date(`${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6, 8)}T00:00:00+09:00`);
  return ['일', '월', '화', '수', '목', '금', '토'][t.getDay()] || '';
}
/* 고정 범례 — 차트 위에 항상 같은 자리·같은 색으로 */
function trLegendHtml(right) {
  const T = homeT;
  return `<div class="trlg">`
    + `<span class="trlg-i"><i class="p"></i>${T('개인')}</span>`
    + `<span class="trlg-i"><i class="f"></i>${T('외국인')}</span>`
    + `<span class="trlg-i"><i class="o"></i>${T('기관')}</span>`
    + (right ? `<em>${right}</em>` : '')
    + `</div>`;
}
/* 큰 숫자 요약 카드 — 최신일(선택일) 순매수 금액을 먼저 보여 준다 */
function trBigHtml(v, fmt, unitLabel, caption) {
  const T = homeT;
  if (!v) return '';
  const cells = [['p', T('개인'), v.p], ['f', T('외국인'), v.f], ['o', T('기관'), v.o]].map(([k, name, n]) =>
    `<div class="trbg ${k}"><span class="k"><i></i>${name}</span><b class="${k}">${fmt(n)}</b><em>${unitLabel}</em></div>`).join('');
  return `<div class="trbig">${cells}</div>` + (caption ? `<p class="trbig-d">${caption}</p>` : '');
}
/* ═════════ v4.8.22 · 장 마감 확정 정렬 — 상단 3칸 수치·꺾은선 마지막 점·요약 카드가 모두 오늘 확정치와 같게 ═════════
   장 마감(15:30 코스피·코스닥 / 15:45 선물) 뒤에는 오늘 행(확정치)이 있으면
   '오늘' 보기의 마지막 점을 확정점으로 맞추고 라벨도 `15:30 장마감` / `15:45 장마감` 으로 표기한다. */
const TR_FINAL_HM = { kospi: '1530', kosdaq: '1530', fut: '1545' };
function trMinsNow() {
  const d = new Date(Date.now() + 9 * 3600 * 1000);
  return d.getUTCHours() * 60 + d.getUTCMinutes();
}
function trHMText(hm) {
  const s = String(hm || '').padStart(4, '0');
  return `${s.slice(0, 2)}:${s.slice(2, 4)}`;
}
function trTodayRow(rows, today) {
  const list = (rows || []).filter((r) => r && String(r.d || '').slice(0, 8) === today);
  return list.length ? list[list.length - 1] : null;
}
/* 장 마감 확정 시점인가 — 확정점(1530/1545)이 이미 들어왔거나, 장이 끝나고 마감 시각을 지났으면 참 */
function trFinalized(key, phase, intra) {
  const hm = TR_FINAL_HM[key] || '1530';
  const finMin = (+hm.slice(0, 2)) * 60 + (+hm.slice(2, 4));
  const pts = (intra && intra.pts) || [];
  const last = pts[pts.length - 1];
  const lastHm = last ? String(last.hm || String(last.t || '').replace(':', '')).padStart(4, '0') : '';
  if (lastHm >= hm) return true;
  return phase !== 'open' && trMinsNow() >= finMin;
}
/* '오늘' 보기의 꺾은선 점 목록 — 장 마감 확정 뒤에는 마지막 점을 15:30/15:45 확정치로 덮어쓰거나 이어 붙인다 */
function trFinalIntra(key, pts, rows) {
  const hm = TR_FINAL_HM[key] || '1530';
  const fr = trTodayRow(rows, kstToday());
  const list = (pts || []).map((x) => Object.assign({}, x)).map((x) => {
    const h = String(x.hm || String(x.t || '').replace(':', '')).padStart(4, '0');
    return Object.assign(x, { hm: h });
  }).filter((x) => /^\d{4}$/.test(x.hm) && x.hm <= hm);
  if (!fr) return list;
  const fin = { hm, p: fr.p, f: fr.f, o: fr.o };
  if (key === 'fut') fin.t = trHMText(hm);
  const last = list[list.length - 1];
  if (last && last.hm === hm) list[list.length - 1] = Object.assign({}, last, fin);   /* 확정값으로 덮어쓰기 */
  else list.push(fin);                                                               /* 마지막 5분 점 뒤에 15:30/15:45 확정점 추가 */
  return list;
}
/* 이번 렌더에 실제로 그릴 '오늘' 꺾은선 점 — 점이 없으면 그대로(막대 폴백) */
function trEffPts(key, rows, intra) {
  const raw = (intra && intra.pts) || [];
  if (!raw.length) return raw;
  if (MKT_TREND.view !== 'today') return raw;
  if (!trFinalized(key, MKT_TREND.phase, intra)) return raw;
  return trFinalIntra(key, raw, rows);
}
/* 선택 시장·기간의 최신(마지막) 값 3개 — 오늘 보기는 장중 마지막 점(장 마감 뒤엔 15:30/15:45 확정치), 일/주/월 보기는 마지막 묶음 */
function trLatest(key) {
  const D = MKT_TREND.data && MKT_TREND.data[key];
  const rows = (MKT_TREND.rows[key] || (D ? [D] : [])).slice().sort((a, b) => (a.d < b.d ? -1 : 1));
  if (!rows.length) return null;
  const last = rows[rows.length - 1];
  if (MKT_TREND.view === 'today') {
    const intra = MKT_TREND.intra[key];
    const fr = trTodayRow(rows, kstToday());
    if (fr && trFinalized(key, MKT_TREND.phase, intra)) {
      /* v4.8.22 · 장 마감 확정 — 상단 3칸은 항상 오늘 확정치(15:30 장마감 / 15:45 장마감) */
      const list = trFinalIntra(key, intra && intra.pts, rows);
      const p = list.length ? list[list.length - 1] : fr;
      return { intra: list.length ? 1 : 0, final: 1, label: trHMText(TR_FINAL_HM[key] || '1530'), d: fr.d, p: p.p, f: p.f, o: p.o };
    }
    if (intra && intra.pts && intra.pts.length) {
      const p = intra.pts[intra.pts.length - 1];
      const hm = String(p.hm || '').padStart(4, '0');
      return { intra: 1, label: `${hm.slice(0, 2)}:${hm.slice(2, 4)}`, d: last.d, p: p.p, f: p.f, o: p.o };
    }
    return { label: homeT('오늘'), d: last.d, p: last.p, f: last.f, o: last.o };
  }
  const g = trAgg(rows, MKT_TREND.view);
  const t = g[g.length - 1];
  return t ? { label: t.label, d: t.d, p: t.p, f: t.f, o: t.o } : null;
}
function trBigCaption(key) {
  const T = homeT;
  const v = trLatest(key);
  if (!v) return '';
  const wd = v.d ? trWd(v.d) : '';
  if (MKT_TREND.view === 'today') {
    if (v.final) return `${v.label} ${T('장마감')}`;
    return v.intra ? `${v.label} ${T('장중')}` : `${T('오늘')} ${T('확정치')}`;
  }
  if (MKT_TREND.view === 'day') return `${trMMDD(v.d)}${wd ? `(${wd})` : ''} ${T('종가')}`;
  if (MKT_TREND.view === 'week') return `${v.label}~${trMMDD(v.d)} ${T('주간 합산')}`;
  return `${v.label} ${T('월간 합산')}`;
}
/* 보기 안내 띠 — '오늘'과 '일별'이 같은 막대로 보이지 않게 하는 라벨 */
function trViewBanner(o) {
  const T = homeT, v = o.view;
  let b = '', s = '';
  if (v === 'today') {
    if (o.fut && !o.intra) { b = T('오늘'); s = T(o.final ? '장마감 확정' : '장중 5분 단위로 실시간 꺾은선이 자동 누적됩니다'); }
    else if (o.intra) { b = `${T('오늘')}(${T(o.final ? '장마감 확정' : '장중 흐름')})`; s = (o.fut ? '08:45~15:45 ' : '09:00~15:30 ') + T('시간대별 누적 순매수'); }
    else if (o.stock) { b = T('오늘'); s = T('오늘 하루 순매수') + ' · ' + T('아래 10거래일 막대와 달라요'); }
    else { b = `${T('오늘')}(${T('장중 흐름')})`; s = T('장중 시계열이 없어 오늘 하루 3주체 막대로 보여줘요'); }
  } else if (v === 'day') { b = T('일별'); s = T('최근 10거래일') + ' · ' + T('날짜별 순매수'); }
  else if (v === 'week') { b = T('주별'); s = T('최근 8주') + ' · ' + T('주 단위 합산'); }
  else { b = T('월별'); s = T('최근 6개월') + ' · ' + T('월 단위 합산'); }
  /* 지금 그리는 모양(누적 선·막대)도 같이 적어 두면 보기 버튼과 그래프가 어긋나 보이지 않는다 */
  if (o.mode === 'cum') s += ' · ' + T('누적 추세');
  else if (o.mode === 'bar') s += ' · ' + T('일별 막대');
  else if (o.mode === 'line') { if (!o.final) s += ' · ' + T('장중 실시간 꺾은선'); }
  const live = (v === 'today' && o.intra && !o.final && MKT_TREND.phase === 'open') ? `<i class="trvb-live">${T('실시간')}</i>` : '';
  const wait = (o.fut && v === 'today' && !o.intra) ? `<i class="trvb-live wait">${T('자동 누적 대기')}</i>` : '';
  return `<div class="trvb"><b>${b}</b>${live}${wait}<span>${s}</span></div>`;
}
/* 게이지 — 색은 주체(k), 방향은 0선 기준 좌(순매도)·우(순매수) */
function trGauge(v, max, k) {
  const w = (max > 0 && isNum(v)) ? Math.max(2, Math.min(50, (Math.abs(v) / max) * 50)) : 0;
  const side = (isNum(v) && v < 0) ? 'right:50%' : 'left:50%';
  const col = k || ((isNum(v) && v < 0) ? 'down' : 'up');
  return `<span class="trg">${w ? `<i class="${col}" style="${side};width:${w.toFixed(2)}%"></i>` : ''}<b></b></span>`;
}
/* 시장 한 칸 — 주체 색 점 + 게이지 + 주체 색 숫자(▲▼로 방향) */
function trMarketHtml(name, code, d, phase) {
  const T = homeT;
  if (!d) return '';
  const v = d || {};
  const isFut = String(code).toUpperCase() === 'FUT';
  const sess = futSessionNow();
  const max = Math.max(...[v.p, v.f, v.o].filter(isNum).map(Math.abs), 0);
  const today = kstToday();
  const bad = isFut ? futBadgeHtml(sess.s) : trBadge(phase || MKT_TREND.phase, v.d === today, v.ts ? trKstHM(v.ts) : '');
  const stamp = isFut
    ? (sess.s === 'day' ? `<span class="trm-d">${trMDHM(v.ts || Date.now())}</span>` : `<span class="trm-d">${sess.s === 'night' ? trMMDD(v.d) + ' ' + T('주간장 마감 기준') : trDate(v.d)}</span>`)
    : (v.ts && (phase || MKT_TREND.phase) === 'open' ? `<span class="trm-d">${trMDHM(v.ts)}</span>` : '');
  const sel = String(code).toLowerCase() === MKT_TREND.sel ? ' on' : '';
  const rows = [['p', T('개인'), v.p], ['f', T('외국인'), v.f], ['o', T('기관'), v.o]].map(([k, label, n]) =>
    `<div class="trm-r"><span class="trm-k"><i class="td ${k}"></i>${label}</span>${trGauge(n, max, k)}<span class="trm-v ${k}">${trArrow(n)}${trAmt(n)}</span></div>`).join('');
  const note = isFut ? `<p class="trm-note">${T(futNoteText(sess.s))}</p>` : '';
  return `<div class="trm${sel}" data-trm="${code}" data-futsess="${isFut ? sess.s : ''}"><div class="trm-h"><b>${T(name)}</b>${bad}${stamp}</div>${rows}${note}</div>`;
}
/* 방향 표시 — 주체 색은 유지하고 부호·화살표만 바꿔 순매수/순매도를 알린다 */
function trArrow(n) {
  if (!isNum(n) || n === 0) return '';
  return n > 0 ? '<em>▲</em>' : '<em>▼</em>';
}
function trSelRow() {
  const T = homeT;
  const isFut = MKT_TREND.sel === 'fut';
  const viewRow = `<div class="trsel trsel-2">${TR_VIEWS.map(([k, label]) =>
      `<button type="button" class="trtb ${MKT_TREND.view === k ? 'on' : ''}" data-trvw="${k}">${T(label)}</button>`).join('')}</div>`;
  return `<div class="trsel">${TR_MKTS.map(([k, label]) =>
      `<button type="button" class="trtb ${MKT_TREND.sel === k ? 'on' : ''}" data-trmk="${k}">${k === 'fut' ? T('선물') : T(label)}</button>`).join('')}</div>`
    + (isFut ? futModeTabsHtml(MKT_TREND.futMode, 'data-futm') : '')
    + ((!isFut || MKT_TREND.futMode === 'day') ? viewRow : '');
}
function renderMktTrend() {
  const box = $('#hTrend');
  if (!box) return;
  const D = MKT_TREND.data;
  const de = $('#hTrendDate');
  const be = $('#hTrendBadge');
  const hmH = $('#hTrendSec .hm-h');
  if (!D) {
    if (de) de.textContent = '';
    if (be) { be.innerHTML = ''; be.hidden = true; }
    box.innerHTML = `<div class="trm"><div class="hempty">${MKT_TREND.err ? homeT('매매동향을 불러오지 못했어요.') : homeT('매매동향을 불러오는 중…')}</div></div>`;
    return;
  }
  const key = MKT_TREND.sel;
  const futSpecial = key === 'fut' && (MKT_TREND.futMode === 'night' || MKT_TREND.futMode === 'cftc');
  if (hmH) hmH.hidden = futSpecial;
  /* v4.8.23 · 선물 야간 미결제(ΔOI) 수급 */
  if (key === 'fut' && MKT_TREND.futMode === 'night') {
    if (de) de.textContent = '';
    if (be) { be.innerHTML = ''; be.hidden = true; }
    box.innerHTML = trSelRow()
      + `<div class="ntsec" id="hNightSec"><div class="nttitle"><b>🌙 ${homeT('선물 야간 미결제(ΔOI) 수급')}</b><span>${homeT('18:00~06:00 KST · 5분 누적')}</span></div>`
      + futNightBodyHtml(MKT_TREND.night, 'h') + `</div>`;
    bindMktChips();
    paintNight('h');
    return;
  }
  /* v4.8.23 · 해외선물 CFTC 공식 COT 포지션 */
  if (key === 'fut' && MKT_TREND.futMode === 'cftc') {
    if (de) de.textContent = '';
    if (be) { be.innerHTML = ''; be.hidden = true; }
    const cd = MKT_TREND.cftc;
    box.innerHTML = trSelRow()
      + `<div class="ntsec" id="hCftcSec"><div class="nttitle"><b>${mlFlag('us')} ${homeT('해외선물 CFTC 포지션')}</b><span>${homeT('CFTC 공식 · 주간 · 최근 12주')}</span></div>`
      + (cd && cd.ok ? cftcBodyHtml(cd, 'h') : `<div class="hempty">${MKT_TREND.cftcErr ? homeT('CFTC 포지션을 불러오지 못했어요') : homeT('CFTC 포지션을 불러오는 중…')}</div>`)
      + `</div>`;
    bindMktChips();
    paintCftc('h');
    if (!cd && !MKT_TREND.cftcBusy && !MKT_TREND.cftcErr) loadCftc();
    return;
  }
  const curD = (key === 'fut' ? D.fut : key === 'kosdaq' ? D.kosdaq : D.kospi) || D.kospi || D.kosdaq || D.fut || null;
  const date = (curD && curD.d) || (D.kospi && D.kospi.d) || (D.kosdaq && D.kosdaq.d) || (D.fut && D.fut.d) || '';
  const futSess = futSessionNow().s;
  if (de) de.innerHTML = date
    ? `<span class="hm-d-full">${escHtml(trDate(date))}</span><span class="hm-d-short">${escHtml(trMMDD(date))}</span>`   /* v4.12.5 · 좁은 화면은 12.21(짧은 날짜)로 잘림 0 */
    : '';
  if (be) {
    be.innerHTML = key === 'fut' ? futBadgeHtml(futSess)
      : trBadge(MKT_TREND.phase, date === kstToday(), (curD && curD.ts) ? trKstHM(curD.ts) : '');
    be.hidden = !be.innerHTML;
  }
  const rawIntra = MKT_TREND.intra[key];
  const rawN = rawIntra && rawIntra.pts ? rawIntra.pts.length : 0;
  /* v4.8.22 · 장 마감 확정점(15:30/15:45)까지 반영한 뒤의 점 개수로 꺾은선 여부를 판단 */
  const rowsFor = MKT_TREND.rows[key] || (curD ? [curD] : []);
  const effPts = rawN ? trEffPts(key, rowsFor, rawIntra) : rawIntra && rawIntra.pts || [];
  const effN = effPts.length;
  /* v4.8.16 · 선물은 장중 점이 2개 이상 모여야 꺾은선으로 그린다(1점 이하는 막대 1세트 + 자동 누적 안내) */
  const intraOk = !!(MKT_TREND.view === 'today' && effN && (key !== 'fut' || effN >= 2));
  const todayFinal = !!(MKT_TREND.view === 'today' && rawN && trFinalized(key, MKT_TREND.phase, rawIntra));
  const g = trLatest(key);
  const range = MKT_TREND.view === 'today' ? (intraOk ? homeT('오늘 장중') : homeT('오늘'))
    : MKT_TREND.view === 'day' ? homeT('최근 10거래일')
    : MKT_TREND.view === 'week' ? homeT('최근 8주') : homeT('최근 6개월');
  box.innerHTML = trSelRow()
    + trBigHtml(g, (v) => trAmt(v, Number.isInteger(v) ? 0 : 1), homeT('억원'), trBigCaption(key))
    + `<div class="trchart-wrap">`
    + trLegendHtml(`${range} · ${homeT('억원')}${MKT_TREND.loading ? ' · ' + homeT('불러오는 중…') : ''}`)
    + trViewBanner({ view: MKT_TREND.view, intra: intraOk, fut: key === 'fut', final: todayFinal, mode: (key === 'fut' && MKT_TREND.view === 'today') ? (intraOk ? 'line' : 'bar') : '' })
    + `<div class="trgraph"><canvas id="hTrCv" aria-label="${homeT('투자자 매매동향 그래프')}"></canvas><div class="trtip" id="hTrTip" hidden></div></div>`
    + `<div class="trleg-foot"><span>${homeT('0선 위 + · 아래 −')}</span><span>${homeT('누르면 값')}</span></div>`
    + `</div>`
    + trMarketHtml('코스피', 'KOSPI', D.kospi, MKT_TREND.phase)
    + trMarketHtml('코스닥', 'KOSDAQ', D.kosdaq, MKT_TREND.phase)
    + trMarketHtml('코스피200 선물', 'FUT', D.fut, MKT_TREND.phase)
    + `<p class="trnote">${homeT(noteForView())}</p>`;
  bindMktChips();
  paintHomeTrend();
}

/* ═════════ v4.7.2 · 📊 국내주식 투자자별 매매동향 (한투 KIS 1순위 · 네이버 폴백) ═════════
   워커 `/kis/trend/stock?code=…&days=…` — KIS 종목별 일별 투자자매매동향 + 네이버 외인 보유비중.
   오늘 / 일별 / 주별 / 월별 보기와 누적 추세·일별 막대 전환, 날짜 그룹 배경띠, 터치 툴팁. */
const STK_TREND = new Map();
const STK_VIEW = { view: 'day', mode: 'cum' };
function trQty(v) {
  if (!isNum(v)) return '–';
  const a = Math.abs(v), s = v > 0 ? '+' : v < 0 ? '-' : '';
  const L = (window.ML && ML.lang()) || 'ko';
  if (L === 'ko') {
    if (a >= 1e8) return s + (a / 1e8).toFixed(2) + '억';
    if (a >= 1e4) return s + (a / 1e4 >= 1000 ? Math.round(a / 1e4).toLocaleString('ko-KR') : (a / 1e4).toFixed(1)) + '만';
    return s + Math.round(a).toLocaleString('ko-KR');
  }
  if (a >= 1e9) return s + (a / 1e9).toFixed(2) + 'B';
  if (a >= 1e6) return s + (a / 1e6).toFixed(1) + 'M';
  if (a >= 1e3) return s + (a / 1e3).toFixed(1) + 'K';
  return s + Math.round(a).toLocaleString('en-US');
}
/* ── v4.8.16 · 코스피200 선물 — 홈 매매동향과 같은 차트 경험(오늘 꺾은선·일/주/월 막대·누적) ── */
const FUT_AXIS = { min: 8 * 60 + 45, max: 15 * 60 + 45, ticks: [[525, '08:45', 'left'], [660, '11:00', 'center'], [780, '13:00', 'center'], [945, '15:45', 'right']] };
const FUT_VIEW = { view: 'today', mode: 'cum', sess: 'day' };
const FUT_DAYS = { today: 14, day: 14, week: 70, month: 160 };
/* v4.12.3 · 선물 장중 수급이 개장 직후 전부 0인 점(네이버 미수집)은 선에서 건너뛴다 */
function futPtZero(x) {
  const a = num(x && x.p), b = num(x && x.f), c = num(x && x.o);
  return !((isNum(a) && a !== 0) || (isNum(b) && b !== 0) || (isNum(c) && c !== 0));
}
function futIntraNorm(intra) {
  if (!intra || !Array.isArray(intra.pts)) return null;
  const pts = intra.pts.map((x) => {
    const hm = String(x.hm || String(x.t || '').replace(':', '')).padStart(4, '0');
    return { hm, t: x.t || (hm.slice(0, 2) + ':' + hm.slice(2, 4)), p: x.p, f: x.f, o: x.o };
  }).filter((x) => /^\d{4}$/.test(x.hm) && !futPtZero(x));
  return { date: intra.date || '', src: intra.src || '', pts };
}
function futGroups(rows) {
  if (FUT_VIEW.view === 'today') {
    const t = (rows || [])[0];
    return t ? [{ label: homeT('오늘'), d: t.d, p: t.p, f: t.f, o: t.o, n: 1 }] : [];
  }
  return trAgg(rows, FUT_VIEW.view);
}
function futTrendHtml(d, phase, rows, intra) {
  const T = AI_TXT;
  const sess = futSessionNow().s;
  rows = (rows || []).filter((r) => r && r.d);
  const v = FUT_VIEW.view;
  /* v4.8.22 · 장 마감(15:45) 확정 — 마지막 점과 상단 3칸을 오늘 확정치로 맞춘다 */
  const fin = v === 'today' && trFinalized('fut', phase, intra) && !!trTodayRow(rows, kstToday());
  const rawPts = ((intra && Array.isArray(intra.pts)) ? intra.pts : []).filter((x) => !futPtZero(x));
  const pts = (fin && rawPts.length) ? trFinalIntra('fut', rawPts, rows) : rawPts;
  const lineOk = v === 'today' && pts.length >= 2;
  const groups = futGroups(rows);
  const lastG = groups.length ? groups[groups.length - 1] : (rows[0] ? { label: T('오늘'), d: rows[0].d, p: rows[0].p, f: rows[0].f, o: rows[0].o } : null);
  let big = lastG, caption = '';
  if (v === 'today' && pts.length) {
    const lp = pts[pts.length - 1];
    const hm = String(lp.hm).padStart(4, '0');
    big = { p: lp.p, f: lp.f, o: lp.o };
    caption = `${hm.slice(0, 2)}:${hm.slice(2, 4)} ${fin ? T('장마감') : T('장중')}`;
  } else if (v === 'today') caption = fin ? `15:45 ${T('장마감')}` : `${T('오늘')} ${T('확정치')}`;
  else if (lastG) {
    const wd = lastG.d ? trWd(lastG.d) : '';
    caption = v === 'day' ? `${trMMDD(lastG.d)}${wd ? `(${wd})` : ''} ${T('종가')}`
      : v === 'week' ? `${lastG.label}~${trMMDD(lastG.d)} ${T('주간 합산')}` : `${lastG.label} ${T('월간 합산')}`;
  }
  const stamp = sess === 'day' ? trMDHM(d.ts || Date.now())
    : (sess === 'night' ? trMMDD(d.d) + ' ' + T('주간장 마감 기준') : trDate(d.d));
  const showMode = v !== 'today';
  const tabs = futModeTabsHtml('day', 'data-fuvs') + `<div class="trsel trsel-2">${TR_VIEWS.map(([k, label]) =>
    `<button type="button" class="trtb ${FUT_VIEW.view === k ? 'on' : ''}" data-fuv="${k}">${T(label)}</button>`).join('')}</div>`
    + (showMode ? `<div class="trsel trsel-2">${[['cum', '누적 추세'], ['bar', '일별 막대']].map(([k, label]) =>
      `<button type="button" class="trtb ${FUT_VIEW.mode === k ? 'on' : ''}" data-fum="${k}">${T(label)}</button>`).join('')}</div>` : '');
  const range = v === 'today' ? (lineOk ? T('오늘 장중') : T('오늘')) : v === 'day' ? T('최근 10거래일') : v === 'week' ? T('최근 8주') : T('최근 6개월');
  const mode = v === 'today' ? (lineOk ? 'line' : 'bar') : FUT_VIEW.mode;
  const fmt = (x) => trAmt(x, Number.isInteger(x) ? 0 : 1);
  return `<section class="trsec" id="dTrendSec" data-futsess="${sess}">
      <div class="trsec-h"><b>📊 ${T('오늘의 투자자 매매동향')}</b>${futBadgeHtml(sess)}<span>${stamp} · ${T('억원')}</span></div>
      ${tabs}
      ${trBigHtml(big, fmt, T('억원'), caption)}
      <div class="trchart">
        ${trLegendHtml(`${T('억원')} · ${range}`)}
        ${trViewBanner({ view: v, intra: lineOk ? 1 : 0, fut: 1, final: fin ? 1 : 0, mode })}
        <canvas id="dTrendCv" aria-label="${T('투자자별 순매수 그래프')}"></canvas>
        <div class="trtip" id="dTrendTip" hidden></div>
        <div class="trleg-foot"><span>${T('0선 위 + · 아래 −')}</span><span>${T('누르면 값')}</span></div>
      </div>
      <p class="trnote">${T(futNoteText(sess))}</p>
    </section>`;
}
function paintFutTrend(d, phase, rows, intra, keepSel, tries) {
  const cv = $('#dTrendCv');
  if (!cv) return;
  const w = (cv.parentElement && cv.parentElement.clientWidth) || cv.clientWidth || 0;
  if (w < 200 && (tries || 0) < 8) { setTimeout(() => { if ($('#dTrendCv')) paintFutTrend(d, phase, rows, intra, keepSel, (tries || 0) + 1); }, 150); return; }
  requestAnimationFrame(() => {
    try {
      const rawPts = ((intra && Array.isArray(intra.pts)) ? intra.pts : []).filter((x) => !futPtZero(x));
      /* v4.8.22 · 장 마감 확정 — 마지막 점을 15:45 확정치로 맞춰 그린다 */
      const pts = (FUT_VIEW.view === 'today' && rawPts.length && trFinalized('fut', phase, intra)) ? trFinalIntra('fut', rawPts, rows) : rawPts;
      const keep = keepSel ? cv.__trSel : null;
      const fmt = (x) => trAmt(x, Number.isInteger(x) ? 0 : 1);
      cv.__trRedraw = () => paintFutTrend(d, phase, rows, intra, true);
      if (FUT_VIEW.view === 'today') {
        if (pts.length >= 2) trDrawIntraday(cv, pts, phase, keep, FUT_AXIS);
        else trDrawBars(cv, futGroups(rows), 116, keep, null, trBarK);
      } else if (FUT_VIEW.mode === 'cum') trDrawCum(cv, futGroups(rows), 124, keep, fmt);
      else trDrawBars(cv, futGroups(rows), 116, keep, null, trBarK);
      const tip = $('#dTrendTip');
      if (tip) trTipBind(cv, tip, cv.__trSlots, fmt, AI_TXT('억원'));
    } catch (_) {}
  });
}
/* ═════════ v4.8.23 · 🌙 선물 야간 미결제(ΔOI) 수급 & 해외 CFTC COT ═════════
   ─ 야간: KRX 야간선물(18:00~06:00)은 투자자별 매매동향이 비공개 → 5분마다 누적한
     가격·미결제약정(OI)·ΔOI 로 4국면(신규 롱 유입 / 숏커버링 / 신규 숏 유입 / 롱 청산)을 판정.
   ─ 해외: CFTC 공식 주간 COT(최근 12주) — 자산운용·레버리지펀드·개인 순포지션(Long - Short). */
const FUT_MODE_TABS = [['day', '주간'], ['night', '야간'], ['cftc', '해외']];
const CFTC_ASSET_TABS = [['NQ', '나스닥100'], ['ES', 'S&P 500'], ['BTC', 'CME 비트코인']];
const NIGHT_REGIME = {
  long_in:     { label: '신규 매수(롱) 유입', short: '신규 롱 유입', cls: 'up',   ico: '▲' },
  short_cover: { label: '숏커버링 반등',      short: '숏커버링',    cls: 'acc',  ico: '↗' },
  short_in:    { label: '신규 매도(숏) 유입', short: '신규 숏 유입', cls: 'down', ico: '▼' },
  long_exit:   { label: '기존 롱 청산',       short: '롱 청산',      cls: 'exit', ico: '↘' },
  flat:        { label: '관망',              short: '관망',        cls: 'flat', ico: '–' },
};
function nightRegimeOf(code) { return NIGHT_REGIME[code] || NIGHT_REGIME.flat; }
function futModeTabsHtml(active, attr) {
  const T = homeT;
  return `<div class="trsel trsel-2 futsess">${FUT_MODE_TABS.map(([k, label]) =>
    `<button type="button" class="trtb ${active === k ? 'on' : ''}" ${attr}="${k}">${T(label)}</button>`).join('')}</div>`;
}
function futNightNorm(n) {
  if (!n || !Array.isArray(n.pts)) return null;
  const pts = n.pts.map((x) => ({
    t: String(x.t || ''), m: num(x.m), p: num(x.p), oi: num(x.oi), doi: num(x.doi), dp: num(x.dp),
    vol: num(x.vol), regime: String(x.regime || 'flat'),
  })).filter((x) => isNum(x.m) && isNum(x.p) && isNum(x.oi));
  pts.sort((a, b) => a.m - b.m);
  return {
    date: String(n.date || ''), session: String(n.session || n.date || ''),
    live: !!n.live, pts, latest: pts.length ? pts[pts.length - 1] : null,
  };
}
function futNightSessionLabel(n) {
  const d = String((n && (n.session || n.date)) || '');
  if (!/^\d{8}$/.test(d)) return '';
  const nd = new Date(Date.UTC(+d.slice(0, 4), +d.slice(4, 6) - 1, +d.slice(6, 8)) + 86400000);
  const nx = String(nd.getUTCMonth() + 1).padStart(2, '0') + '.' + String(nd.getUTCDate()).padStart(2, '0');
  return `${d.slice(4, 6)}.${d.slice(6, 8)} 18:00 ~ ${nx} 06:00`;
}
function futNightBigHtml(latest, prev) {
  const T = homeT;
  if (!latest) return '';
  const chg = prev ? latest.p - prev.p : 0;
  const pct = prev && prev.p ? (chg / prev.p) * 100 : 0;
  const cls = dirOf(chg);
  return `<div class="ntbig">`
    + `<div class="ntb px"><span class="k">${T('야간선물 가격')}</span><b class="${cls}">${fmt(latest.p, 2)}</b><em class="${cls}">${chg ? `${chg > 0 ? '+' : ''}${chg.toFixed(2)} (${pct > 0 ? '+' : ''}${pct.toFixed(2)}%)` : T('변동 없음')}</em></div>`
    + `<div class="ntb oi"><span class="k">${T('미결제약정 (OI)')}</span><b>${fmt(latest.oi, 0)}</b><em class="${dirOf(latest.doi)}">ΔOI ${latest.doi > 0 ? '+' : ''}${fmt(latest.doi, 0)}</em></div>`
    + `<div class="ntb vol"><span class="k">${T('누적 거래량')}</span><b>${fmtVol(latest.vol)}</b><em>${latest.t} ${T('기준')}</em></div>`
    + `</div>`;
}
function futNightBodyHtml(n, idp) {
  const T = homeT;
  const pts = (n && n.pts) || [];
  const latest = pts.length ? pts[pts.length - 1] : null;
  const prev = pts.length > 1 ? pts[pts.length - 2] : null;
  const live = !!(n && n.live);
  const reg = nightRegimeOf(latest ? latest.regime : 'flat');
  const sessTxt = futNightSessionLabel(n);
  const badge = (live && latest)
    ? `<span class="trbadge live fut"><i></i>🌙 ${T('야간장 실시간')}</span>`
    : (latest ? `<span class="trbadge night fut">🌙 ${T('직전 야간 세션')}</span>`
              : `<span class="trbadge shut fut">🌙 ${T('야간장 대기')}</span>`);
  const head = `<div class="nthead">${badge}${sessTxt ? `<span class="ntsess">${sessTxt} ${T('KST')}</span>` : ''}${latest ? `<span class="ntreg ${reg.cls}"><i>${reg.ico}</i>${T(reg.label)}</span>` : ''}</div>`;
  if (!latest) {
    return head + `<div class="ntempty"><b>🌙 ${T('야간장은 18:00에 시작해요')}</b><span>${T('18:00부터 5분마다 야간선물 가격·미결제약정(OI)을 누적해 ΔOI 수급 국면을 판정해요.')}</span></div>`;
  }
  const legend = `<div class="trlg ntlg"><span class="trlg-i"><i class="p"></i>${T('가격')}</span>`
    + `<span class="trlg-i"><i class="o"></i>${T('미결제 (OI)')}</span>`
    + `<span class="trlg-i"><i class="f"></i>${T('ΔOI')}</span>`
    + `<em>${T('18:00~06:00')} · ${T('5분 누적')}</em></div>`;
  return head + futNightBigHtml(latest, prev)
    + `<div class="ntchart">${legend}`
    + `<div class="trgraph ntgraph"><canvas id="${idp}NightCv" aria-label="${T('야간선물 미결제 수급 그래프')}"></canvas><div class="trtip nttip" id="${idp}NightTip" hidden></div></div>`
    + `<div class="trleg-foot"><span>${T('가격 ▲·미결제 ▲ = 신규 롱 유입')}</span><span>${T('누르면 값')}</span></div></div>`
    + `<p class="trnote">${T('KRX 야간 개인/외인/기관 순매수는 비공개 → 미결제 증감(ΔOI) 기반 수급 추적')}. ${T('직전 5분 대비 가격(ΔP)과 미결제(ΔOI) 방향으로 4국면을 판정해요.')}</p>`;
}
function cftcAsset() {
  const d = MKT_TREND.cftc;
  if (!d || !Array.isArray(d.assets) || !d.assets.length) return null;
  return d.assets.find((a) => a.id === MKT_TREND.cftcSel) || d.assets[0];
}
function cftcDateText(s) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || ''));
  if (!m) return String(s || '');
  const wd = ['일', '월', '화', '수', '목', '금', '토'][new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay()];
  return `${m[1]}.${m[2]}.${m[3]} (${wd})`;
}
function trSigned(v, dp = 0) {
  if (!isNum(v)) return '–';
  return (v > 0 ? '+' : v < 0 ? '-' : '') + fmt(Math.abs(v), dp);
}
function cftcNet(w, k) { const x = w && w[k]; return (x && isNum(num(x.n))) ? num(x.n) : NaN; }
function cftcBodyHtml(d, idp) {
  const T = homeT;
  if (!d || !d.ok) return `<div class="ntempty"><b>${T('CFTC 포지션을 불러오지 못했어요')}</b><span>${T('잠시 뒤 다시 확인해 주세요.')}</span></div>`;
  const a = cftcAsset();
  if (!a || !a.weeks || !a.weeks.length) return `<div class="ntempty"><b>${T('CFTC 포지션 데이터가 비어 있어요')}</b></div>`;
  const w = a.weeks, last = w[w.length - 1], prev = w[w.length - 2];
  const chg = (k) => (prev && isNum(cftcNet(last, k)) && isNum(cftcNet(prev, k))) ? cftcNet(last, k) - cftcNet(prev, k) : NaN;
  const cells = [
    ['nr', T('개인 (비보고)'), 'p'], ['am', T('자산운용 (기관)'), 'f'], ['lm', T('레버리지펀드'), 'o'],
  ].map(([k, name, col]) => {
    const c = chg(k);
    return `<div class="cfb ${col}"><span class="k">${name}</span><b>${trSigned(cftcNet(last, k), 0)}</b><em class="${dirOf(c)}">${T('전주 대비')} ${trSigned(c, 0)}</em></div>`;
  }).join('');
  const chips = `<div class="trsel cftc-chips">${CFTC_ASSET_TABS.map(([id, label]) =>
    `<button type="button" class="trtb ${a.id === id ? 'on' : ''}" data-cfid="${id}">${T(label)}</button>`).join('')}</div>`;
  const legend = `<div class="trlg ntlg"><span class="trlg-i"><i class="p"></i>${T('개인')}</span><span class="trlg-i"><i class="f"></i>${T('자산운용')}</span><span class="trlg-i"><i class="o"></i>${T('레버리지펀드')}</span><em>${T('순포지션 (Long − Short) · 계약')}</em></div>`;
  return chips
    + `<div class="cfbig">${cells}</div>`
    + `<div class="cftc-meta"><span>${T('CFTC 공식 COT (Legacy · 주간)')}</span><b>${T('발표 기준일')} ${cftcDateText(last.d)}</b><em>${T('미국 CFTC · 매주 금요일 발표(화요일 기준)')}</em></div>`
    + legend
    + `<div class="trgraph ntgraph"><canvas id="${idp}CftcCv" aria-label="${T('CFTC 순포지션 추세')}"></canvas><div class="trtip nttip" id="${idp}CftcTip" hidden></div></div>`
    + `<div class="trleg-foot"><span>${T('0선 위 + (순롱) · 아래 − (순숏)')}</span><span>${T('누르면 값')}</span></div>`
    + `<p class="trnote">${T('자산운용(기관) · 레버리지펀드(헤지펀드) · 개인(비보고)의 주간 순포지션이에요. CFTC 공식 보고서(cftc.gov · 최근 12주) 기준이고 매주 금요일 갱신돼요.')}</p>`;
}

/* ── 야간 미결제 수급 차트 — 18:00~06:00 고정 시간축 · 3단(가격 / OI / ΔOI 막대) ── */
function trDrawNight(cv, pts, sel) {
  const g = trCv(cv, 196); if (!g) return;
  const { ctx, cssW, cssH } = g, P = trPalette();
  const T = homeT;
  const padL = 4, padR = 4, plotW = cssW - padL - padR;
  const X0 = 18 * 60, X1 = 30 * 60;   /* 1080(18:00) ~ 1800(익일 06:00) */
  const xOf = (m) => padL + ((Math.max(X0, Math.min(X1, m)) - X0) / (X1 - X0)) * plotW;
  const list = (pts || []).filter((x) => isNum(x.m) && isNum(x.p) && isNum(x.oi)).slice().sort((a, b) => a.m - b.m);
  const pTop = 12, pH = 48, oTop = 70, oH = 40, dTop = 122, dH = 46, dMid = dTop + dH / 2, xY = cssH - 8;
  const ticks = [[1080, '18:00', 'left'], [1260, '21:00', 'center'], [1440, '00:00', 'center'], [1620, '03:00', 'center'], [1800, '06:00', 'right']];
  trFont(ctx, 8.5, 700); ctx.fillStyle = P.tx3; ctx.textBaseline = 'alphabetic';
  ticks.forEach(([m, lb, al]) => {
    const x = xOf(m);
    ctx.strokeStyle = P.line; ctx.globalAlpha = 0.75; ctx.lineWidth = 1; ctx.beginPath();
    ctx.moveTo(Math.round(x) + 0.5, pTop - 4); ctx.lineTo(Math.round(x) + 0.5, dTop + dH); ctx.stroke(); ctx.globalAlpha = 1;
    ctx.textAlign = al; ctx.fillText(lb, x, xY);
  });
  if (!list.length) {
    trFont(ctx, 10, 700); ctx.fillStyle = P.tx3; ctx.textAlign = 'center';
    ctx.fillText(T('야간장 18:00부터 5분마다 누적돼요'), padL + plotW / 2, (pTop + dTop + dH) / 2);
    cv.__ntSlots = [];
    return;
  }
  /* ① 가격 */
  const pv = list.map((x) => x.p);
  let pMin = Math.min(...pv), pMax = Math.max(...pv);
  if (pMax - pMin < 1e-6) { pMax += 0.5; pMin -= 0.5; }
  const pPad = (pMax - pMin) * 0.08; pMin -= pPad; pMax += pPad;
  const yP = (v) => pTop + pH - ((v - pMin) / (pMax - pMin)) * pH;
  ctx.strokeStyle = P.line; ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.moveTo(padL, pTop + pH + 0.5); ctx.lineTo(padL + plotW, pTop + pH + 0.5); ctx.stroke(); ctx.globalAlpha = 1;
  ctx.beginPath(); ctx.strokeStyle = P.C.p; ctx.lineWidth = 1.9; ctx.lineJoin = 'round';
  list.forEach((x, i) => { const px = xOf(x.m), py = yP(x.p); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
  ctx.stroke();
  const last = list[list.length - 1];
  ctx.beginPath(); ctx.fillStyle = P.C.p; ctx.arc(xOf(last.m), yP(last.p), 2.4, 0, Math.PI * 2); ctx.fill();
  trFont(ctx, 8, 700); ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillStyle = P.tx3;
  ctx.fillText(fmt(pMax - pPad, 2), padL + plotW - 1, pTop + 5);
  ctx.fillText(fmt(pMin + pPad, 2), padL + plotW - 1, pTop + pH - 5);
  /* ② 미결제 (OI) */
  const ov = list.map((x) => x.oi);
  let oMin = Math.min(...ov), oMax = Math.max(...ov);
  if (oMax - oMin < 1e-6) { oMax += 1; oMin -= 1; }
  const oPad = (oMax - oMin) * 0.08; oMin -= oPad; oMax += oPad;
  const yO = (v) => oTop + oH - ((v - oMin) / (oMax - oMin)) * oH;
  ctx.strokeStyle = P.line; ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.moveTo(padL, oTop + oH + 0.5); ctx.lineTo(padL + plotW, oTop + oH + 0.5); ctx.stroke(); ctx.globalAlpha = 1;
  ctx.beginPath(); ctx.strokeStyle = P.C.o; ctx.lineWidth = 1.6; ctx.lineJoin = 'round';
  list.forEach((x, i) => { const px = xOf(x.m), py = yO(x.oi); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
  ctx.stroke();
  ctx.beginPath(); ctx.fillStyle = P.C.o; ctx.arc(xOf(last.m), yO(last.oi), 2.2, 0, Math.PI * 2); ctx.fill();
  trFont(ctx, 8, 700); ctx.textAlign = 'left'; ctx.textBaseline = 'middle'; ctx.fillStyle = P.tx3;
  ctx.fillText('OI ' + fmt(oMax - oPad, 0), padL + 1, oTop + 5);
  ctx.fillText(fmt(oMin + oPad, 0), padL + 1, oTop + oH - 5);
  /* ③ ΔOI 막대 — 0선 위(+)/아래(−) */
  const dv = list.map((x) => (isNum(x.doi) ? x.doi : 0));
  const dMax = Math.max(1, ...dv.map(Math.abs));
  ctx.strokeStyle = P.tx3; ctx.globalAlpha = 0.55; ctx.beginPath(); ctx.moveTo(padL, Math.round(dMid) + 0.5); ctx.lineTo(padL + plotW, Math.round(dMid) + 0.5); ctx.stroke(); ctx.globalAlpha = 1;
  const slotW = list.length > 1 ? plotW / (list.length - 1) : plotW;
  const bw = Math.max(1.6, Math.min(5, slotW * 0.55));
  list.forEach((x) => {
    const v = isNum(x.doi) ? x.doi : 0;
    if (!v) return;
    const h = Math.max(1.2, (Math.abs(v) / dMax) * (dH / 2 - 2));
    ctx.fillStyle = v > 0 ? P.C.f : P.C.o;
    roundRect(ctx, xOf(x.m) - bw / 2, v > 0 ? dMid - h : dMid, bw, h, Math.min(1.2, bw / 2));
    ctx.fill();
  });
  trFont(ctx, 8, 700); ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillStyle = P.tx3;
  ctx.fillText('ΔOI ' + (dMax >= 1000 ? (dMax / 1000).toFixed(1) + 'K' : String(Math.round(dMax))), padL + plotW - 1, dTop + 5);
  const slots = list.map((x, i) => ({ i, x: xOf(x.m), x0: xOf(x.m) - 7, x1: xOf(x.m) + 7, label: x.t, p: x.p, oi: x.oi, doi: x.doi, regime: x.regime }));
  cv.__ntSlots = slots;
  const hi = sel && isNum(sel.i) ? sel.i : -1;
  if (hi >= 0 && hi < slots.length) {
    const s = slots[hi];
    ctx.save(); ctx.strokeStyle = P.light ? 'rgba(15,23,42,.40)' : 'rgba(255,255,255,.42)'; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(Math.round(s.x) + 0.5, pTop - 2); ctx.lineTo(Math.round(s.x) + 0.5, dTop + dH); ctx.stroke(); ctx.restore();
    ctx.beginPath(); ctx.fillStyle = P.C.p; ctx.strokeStyle = P.panel; ctx.lineWidth = 1.6; ctx.arc(s.x, yP(s.p), 3, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.fillStyle = P.C.o; ctx.arc(s.x, yO(s.oi), 3, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  }
}
function trNightTipBind(cv, tipEl) {
  if (!cv || !tipEl) return;
  cv.__ntTipEl = tipEl;
  if (cv.__ntTipBound) return;
  cv.__ntTipBound = true;
  let hideTimer = 0;
  const paint = (ev) => {
    const list = cv.__ntSlots || [], el = cv.__ntTipEl;
    if (!el || !list.length) return;
    const r = cv.getBoundingClientRect();
    const x = (ev.touches ? ev.touches[0].clientX : ev.clientX) - r.left;
    let hit = null, best = Infinity;
    for (const s of list) { const d = Math.abs(s.x - x); if (d < best) { best = d; hit = s; } }
    if (!hit) return;
    clearTimeout(hideTimer);
    const T = homeT, reg = nightRegimeOf(hit.regime);
    const dcol = hit.doi > 0 ? 'up' : hit.doi < 0 ? 'down' : 'flat';
    el.innerHTML = `<b>${hit.label}<em>${T('야간선물')}</em></b>`
      + `<span class="tr"><i class="p"></i>${T('가격')}<b class="p">${fmt(hit.p, 2)}</b></span>`
      + `<span class="tr"><i class="o"></i>${T('미결제 (OI)')}<b class="o">${fmt(hit.oi, 0)}</b></span>`
      + `<span class="tr"><i class="f"></i>ΔOI<b class="${dcol}">${hit.doi > 0 ? '+' : ''}${fmt(hit.doi, 0)}</b></span>`
      + `<span class="tr"><b class="ntreg-mini ${reg.cls}">${reg.ico} ${T(reg.label)}</b></span>`;
    el.hidden = false;
    const w = el.offsetWidth || 148;
    el.style.left = Math.max(4, Math.min(Math.max(4, r.width - w - 4), hit.x - w / 2)) + 'px';
    cv.__ntSel = hit;
    if (cv.__ntRedraw) cv.__ntRedraw();
  };
  const hide = (ms) => {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => { const el = cv.__ntTipEl; if (el) el.hidden = true; cv.__ntSel = null; if (cv.__ntRedraw) cv.__ntRedraw(); }, ms);
  };
  cv.addEventListener('pointerdown', (ev) => { cv.__ntHold = 1; paint(ev); });
  cv.addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse' || ev.buttons) paint(ev); });
  cv.addEventListener('pointerup', () => { cv.__ntHold = 0; hide(2600); });
  cv.addEventListener('pointercancel', () => { cv.__ntHold = 0; const el = cv.__ntTipEl; if (el) el.hidden = true; cv.__ntSel = null; if (cv.__ntRedraw) cv.__ntRedraw(); });
  cv.addEventListener('pointerleave', (ev) => { if (ev.pointerType === 'mouse' && !cv.__ntHold) hide(60); });
}
function paintNight(idp, keepSel) {
  const cv = $('#' + idp + 'NightCv'); if (!cv) return;
  const n = MKT_TREND.night;
  const pts = (n && n.pts) || [];
  const w = (cv.parentElement && cv.parentElement.clientWidth) || cv.clientWidth || 0;
  if (w < 200) {
    cv.__ntTries = (cv.__ntTries || 0) + 1;
    if (cv.__ntTries <= 8) setTimeout(() => paintNight(idp, keepSel), 150);
    return;
  }
  requestAnimationFrame(() => {
    try {
      const keep = keepSel ? cv.__ntSel : null;
      cv.__ntRedraw = () => paintNight(idp, true);
      trDrawNight(cv, pts, keep);
      const tip = $('#' + idp + 'NightTip');
      if (tip) trNightTipBind(cv, tip);
    } catch (_) {}
  });
}
function cftcGroups(a) {
  const g = (a.weeks || []).map((w) => ({
    label: String(w.d || '').slice(5, 7) + '.' + String(w.d || '').slice(8, 10), d: w.d,
    p: cftcNet(w, 'nr'), f: cftcNet(w, 'am'), o: cftcNet(w, 'lm'),
  }));
  g.trMode = 'day';
  return g;
}
function paintCftc(idp, keepSel) {
  const cv = $('#' + idp + 'CftcCv'); if (!cv) return;
  const a = cftcAsset(); if (!a) return;
  const w = (cv.parentElement && cv.parentElement.clientWidth) || cv.clientWidth || 0;
  if (w < 200) {
    cv.__cfTries = (cv.__cfTries || 0) + 1;
    if (cv.__cfTries <= 8) setTimeout(() => paintCftc(idp, keepSel), 150);
    return;
  }
  requestAnimationFrame(() => {
    try {
      const keep = keepSel ? cv.__trSel : null;
      cv.__trRedraw = () => paintCftc(idp, true);
      trDrawBars(cv, cftcGroups(a), 158, keep);
      const tip = $('#' + idp + 'CftcTip');
      if (tip) trTipBind(cv, tip, cv.__trSlots, (v) => trSigned(v, 0), homeT('계약'), { p: homeT('개인'), f: homeT('자산운용'), o: homeT('레버리지펀드') });
    } catch (_) {}
  });
}
async function loadCftc(force) {
  if (MKT_TREND.cftcBusy) return MKT_TREND.cftc;
  if (!force && MKT_TREND.cftc && MKT_TREND.cftc.ok && Date.now() - MKT_TREND.cftcAt < 10 * 60 * 1000) return MKT_TREND.cftc;
  MKT_TREND.cftcBusy = true;
  try {
    const j = await mlApiJSON('/trend/cftc', 16000);
    if (j && j.ok) { MKT_TREND.cftc = j; MKT_TREND.cftcAt = Date.now(); MKT_TREND.cftcErr = false; }
    else MKT_TREND.cftcErr = true;
  } catch (_) { MKT_TREND.cftcErr = true; }
  MKT_TREND.cftcBusy = false;
  if (state.nav === 'home') renderMktTrend();
  if (sheetId === 'kospi200f' && $('#dTrend') && FUT_VIEW.sess === 'cftc') renderFutTrend(CH.item || itemById('kospi200f'), MKT_TREND.data && MKT_TREND.data.fut);
  return MKT_TREND.cftc;
}
function renderFutTrend(it, d) {
  const box = $('#dTrend');
  if (!box) return;
  const rows = (MKT_TREND.rows && MKT_TREND.rows.fut) || [];
  const intra = (MKT_TREND.intra && MKT_TREND.intra.fut) || null;
  const sess = FUT_VIEW.sess || 'day';
  if (sess === 'night') {
    box.innerHTML = `<section class="trsec" id="dTrendSec" data-futsess="night"><div class="trsec-h"><b>🌙 ${AI_TXT('선물 야간 미결제(ΔOI) 수급')}</b><span>${AI_TXT('18:00~06:00 KST · 5분 누적')}</span></div>`
      + futModeTabsHtml('night', 'data-fuvs')
      + futNightBodyHtml(MKT_TREND.night, 'd')
      + `</section>`;
  } else if (sess === 'cftc') {
    const cd = MKT_TREND.cftc;
    box.innerHTML = `<section class="trsec" id="dTrendSec"><div class="trsec-h"><b>${mlFlag('us')} ${AI_TXT('해외선물 CFTC 포지션')}</b><span>${AI_TXT('CFTC 공식 · 주간 · 최근 12주')}</span></div>`
      + futModeTabsHtml('cftc', 'data-fuvs')
      + (cd ? cftcBodyHtml(cd, 'd') : `<div class="trfail">${AI_TXT('CFTC 포지션을 불러오는 중…')}</div>`)
      + `</section>`;
  } else {
    box.innerHTML = futTrendHtml(d, MKT_TREND.phase, rows, intra);
  }
  box.querySelectorAll('[data-fuvs]').forEach((bt) => {
    bt.onclick = async () => {
      if (FUT_VIEW.sess === bt.dataset.fuvs) return;
      FUT_VIEW.sess = bt.dataset.fuvs;
      renderFutTrend(it, d);
      if (FUT_VIEW.sess === 'cftc' && !(MKT_TREND.cftc && MKT_TREND.cftc.ok)) await loadCftc();
    };
  });
  box.querySelectorAll('[data-fuv]').forEach((bt) => {
    bt.onclick = () => { if (FUT_VIEW.view === bt.dataset.fuv) return; FUT_VIEW.view = bt.dataset.fuv; loadFutTrend(it, true); };
  });
  box.querySelectorAll('[data-fum]').forEach((bt) => {
    bt.onclick = () => { if (FUT_VIEW.mode === bt.dataset.fum) return; FUT_VIEW.mode = bt.dataset.fum; renderFutTrend(it, d); };
  });
  box.querySelectorAll('[data-cfid]').forEach((bt) => {
    bt.onclick = () => { MKT_TREND.cftcSel = bt.dataset.cfid; renderFutTrend(it, d); };
  });
  if (sess === 'night') paintNight('d');
  else if (sess === 'cftc') paintCftc('d');
  else paintFutTrend(d, MKT_TREND.phase, rows, intra);
}
async function loadFutTrend(it, force) {
  const box = $('#dTrend');
  if (!box) return;
  const days = FUT_DAYS[FUT_VIEW.view] || 14;
  const cached = MKT_TREND.data && MKT_TREND.data.fut;
  if (!force && cached && MKT_TREND.futDays === days && Date.now() - MKT_TREND.at < 60000) { renderFutTrend(it, cached); return; }
  box.innerHTML = `<section class="trsec" id="dTrendSec"><div class="trsec-h"><b>📊 ${AI_TXT('오늘의 투자자 매매동향')}</b></div><div class="trfail">${AI_TXT('매매동향을 불러오는 중…')}</div></section>`;
  try {
    const j = await mlApiJSON(`/kis/trend/market?market=FUT&days=${days}`, 16000);
    const d = mktTrendParse(j);
    if (!d || (!isNum(d.p) && !isNum(d.f) && !isNum(d.o))) throw new Error('empty');
    MKT_TREND.data = Object.assign({ kospi: null, kosdaq: null, fut: null }, MKT_TREND.data || {}, { fut: d });
    MKT_TREND.rows = Object.assign({}, MKT_TREND.rows || {});
    if (j && Array.isArray(j.rows)) MKT_TREND.rows.fut = j.rows.map((x) => ({ d: String(x.d || '').slice(0, 8), c: mktNum(x.c), p: mktNum(x.p), f: mktNum(x.f), o: mktNum(x.o) })).filter((x) => /^\d{8}$/.test(x.d));
    MKT_TREND.intra = Object.assign({}, MKT_TREND.intra || {});
    const ni = futIntraNorm(j && j.intraday);
    if (ni && ni.pts.length) MKT_TREND.intra.fut = ni;
    const nn = futNightNorm(j && j.night);
    if (nn) MKT_TREND.night = nn;
    MKT_TREND.phase = (j && j.phase) || MKT_TREND.phase || trPhaseLocal();
    MKT_TREND.futDays = days;
    MKT_TREND.at = Date.now();
    if (sheetId === it.id && $('#dTrend')) renderFutTrend(it, d);
    if (state.nav === 'home') renderMktTrend();
  } catch (_) {
    if (sheetId === it.id && $('#dTrend')) {
      $('#dTrend').innerHTML = `<section class="trsec" id="dTrendSec"><div class="trsec-h"><b>📊 ${AI_TXT('오늘의 투자자 매매동향')}</b></div><div class="trfail">${AI_TXT('투자자별 매매동향을 불러오지 못했어요.')}</div></section>`;
    }
  }
}
window.addEventListener('resize', () => {
  if (!sheetOpen) return;
  if (CH.item && CH.item.id === 'kospi200f') {
    if ($('#dNightCv')) { try { paintNight('d'); } catch (_) {} return; }
    if ($('#dCftcCv')) { try { paintCftc('d'); } catch (_) {} return; }
    if ($('#dTrendCv')) {
      const d = MKT_TREND.data && MKT_TREND.data.fut;
      if (d) { try { paintFutTrend(d, MKT_TREND.phase, (MKT_TREND.rows && MKT_TREND.rows.fut) || [], (MKT_TREND.intra && MKT_TREND.intra.fut) || null); } catch (_) {} }
    }
  }
});
/* ── 종목 상세 — 탭(오늘·일별·주별·월별) + 전환(누적 추세·일별 막대) ── */
function stkGroups(rows) {
  if (STK_VIEW.view === 'today') {
    const t = (rows || [])[0];
    return t ? [{ label: homeT('오늘'), d: t.d, p: t.p, f: t.f, o: t.o, n: 1 }] : [];
  }
  return trAgg(rows, STK_VIEW.view);
}
function stockTrendHtml(rows) {
  const T = AI_TXT;
  const sum = (k) => rows.slice(0, 5).map((r) => r[k]).filter(isNum).reduce((a, b) => a + b, 0);
  const chip = (label, v) => `<span class="trchip">${label} <b class="${dirOf(v)}">${trQty(v)}</b></span>`;
  const last = rows[0] || {};
  const today = kstToday();
  const bad = trBadge(MKT_TREND.phase, last.d === today);
  const chips = `<span class="trchip t">${T('최근 5일 합계')}</span>`
    + chip(T('개인'), sum('p')) + chip(T('외국인'), sum('f')) + chip(T('기관'), sum('o'))
    + (isNum(last.r) ? `<span class="trchip">${T('외인 보유')} <b>${last.r.toFixed(2)}%</b></span>` : '');
  const groups = stkGroups(rows);
  const showMode = STK_VIEW.view !== 'today';
  const lastG = groups.length ? groups[groups.length - 1] : null;
  const tabs = `<div class="trsel">${TR_VIEWS.map(([k, label]) =>
    `<button type="button" class="trtb ${STK_VIEW.view === k ? 'on' : ''}" data-stv="${k}">${T(label)}</button>`).join('')}</div>`
    + (showMode ? `<div class="trsel trsel-2">${[['cum', '누적 추세'], ['bar', '일별 막대']].map(([k, label]) =>
      `<button type="button" class="trtb ${STK_VIEW.mode === k ? 'on' : ''}" data-stm="${k}">${T(label)}</button>`).join('')}</div>` : '');
  const head = `<div class="trsec-h"><b>📊 ${T('투자자별 매매동향')}</b>${bad}<span>${STK_VIEW.view === 'today' ? T('오늘') : STK_VIEW.view === 'day' ? T('최근 10거래일') : STK_VIEW.view === 'week' ? T('최근 8주') : T('최근 6개월')} · ${T('주')}</span></div>`;
  const table = STK_VIEW.view === 'day' ? `<table class="trtab">
        <colgroup><col style="width:21%" /><col style="width:17%" /><col style="width:15%" /><col style="width:16%" /><col style="width:16%" /><col style="width:15%" /></colgroup>
        <thead><tr><th class="d">${T('일자')}</th><th>${T('종가')}</th><th>${T('개인')}</th><th>${T('외국인')}</th><th>${T('기관')}</th><th>${T('외인')}</th></tr></thead>
        <tbody>${rows.slice(0, 10).map((r, i) => `<tr class="${i === 0 ? 'today' : ''}">
          <td class="d">${trMMDD(r.d)}${r.d === today ? bad : ''}</td>
          <td class="c">${isNum(r.c) ? fmt(r.c, 0) : '–'}</td>
          <td class="${dirOf(r.p)}">${trQty(r.p)}</td>
          <td class="${dirOf(r.f)}">${trQty(r.f)}</td>
          <td class="${dirOf(r.o)}">${trQty(r.o)}</td>
          <td class="r">${isNum(r.r) ? r.r.toFixed(2) + '%' : '–'}</td></tr>`).join('')}</tbody>
      </table>`
    : `<table class="trtab">
        <colgroup><col style="width:34%" /><col style="width:22%" /><col style="width:22%" /><col style="width:22%" /></colgroup>
        <thead><tr><th class="d">${STK_VIEW.view === 'week' ? T('주') : T('월')}</th><th>${T('개인')}</th><th>${T('외국인')}</th><th>${T('기관')}</th></tr></thead>
        <tbody>${groups.slice().reverse().map((r) => `<tr>
          <td class="d">${r.label}</td>
          <td class="${dirOf(r.p)}">${trQty(r.p)}</td>
          <td class="${dirOf(r.f)}">${trQty(r.f)}</td>
          <td class="${dirOf(r.o)}">${trQty(r.o)}</td></tr>`).join('')}</tbody>
      </table>`;
  return `<section class="trsec" id="dTrendSec">
      ${head}${tabs}
      ${trBigHtml(lastG, (v) => trQty(v), T('주'), stkBigCaption(lastG))}
      <div class="trsum">${chips}</div>
      <div class="trchart">
        ${trLegendHtml(`${T('주')} · ${stkRangeLabel()}`)}
        ${trViewBanner({ view: STK_VIEW.view, stock: 1, intra: 0, mode: STK_VIEW.view === 'today' ? 'bar' : STK_VIEW.mode })}
        <canvas id="dTrendCv" aria-label="${T('투자자별 순매수 그래프')}"></canvas>
        <div class="trtip" id="dTrendTip" hidden></div>
        <div class="trleg-foot"><span>${T('0선 위 + · 아래 −')}</span><span>${T('누르면 값')}</span></div>
      </div>
      ${table}
      <p class="trnote">${T('한투 KIS 투자자별 매매동향(주) · 외인 보유비중은 네이버 금융 기준이에요.')}</p>
    </section>`;
}
/* 종목 상세 보기 라벨·기준일 */
function stkRangeLabel() {
  const T = AI_TXT, v = STK_VIEW.view;
  if (v === 'today') return T('오늘');
  if (v === 'day') return T('최근 10거래일');
  if (v === 'week') return T('최근 8주');
  return T('최근 6개월');
}
function stkBigCaption(g) {
  const T = AI_TXT;
  if (!g) return '';
  const v = STK_VIEW.view;
  if (v === 'today') return `${T('오늘')} ${T('하루')}`;
  const wd = g.d ? trWd(g.d) : '';
  if (v === 'day') return `${trMMDD(g.d)}${wd ? `(${wd})` : ''} ${T('종가')}`;
  if (v === 'week') return `${g.label}~${trMMDD(g.d)} ${T('주간 합산')}`;
  return `${g.label} ${T('월간 합산')}`;
}
function paintStockTrend(rows, tries, keepSel) {
  const cv = $('#dTrendCv');
  if (!cv) return;
  const w = (cv.parentElement && cv.parentElement.clientWidth) || cv.clientWidth || 0;
  if (w < 200 && (tries || 0) < 8) { setTimeout(() => paintStockTrend(rows, (tries || 0) + 1, keepSel), 150); return; }
  requestAnimationFrame(() => {
    try {
      const groups = stkGroups(rows);
      const keep = keepSel ? cv.__trSel : null;
      cv.__trRedraw = () => paintStockTrend(rows, 0, true);
      if (STK_VIEW.view === 'today') trDrawBars(cv, groups, 108, keep, (v) => trQty(v));
      else if (STK_VIEW.mode === 'cum') trDrawCum(cv, groups, 124, keep, (v) => trQty(v));
      else trDrawBars(cv, groups, 116, keep, (v) => trQty(v));
      const tip = $('#dTrendTip');
      if (tip) trTipBind(cv, tip, cv.__trSlots, (v) => trQty(v), AI_TXT('주'));
    } catch (_) {}
  });
}
window.addEventListener('resize', () => {
  if (!sheetOpen || !$('#dTrendCv')) return;
  const hit = STK_TREND.get(String((CH.item || {}).key || ''));
  if (hit && hit.rows) { try { paintStockTrend(hit.rows); } catch (_) {} }
});
function bindStockTrendChips(rows) {
  const box = $('#dTrend'); if (!box) return;
  box.querySelectorAll('[data-stv]').forEach((b) => {
    b.onclick = async () => {
      if (STK_VIEW.view === b.dataset.stv) return;
      STK_VIEW.view = b.dataset.stv;
      await loadStockTrend(CH.item, true);
    };
  });
  box.querySelectorAll('[data-stm]').forEach((b) => {
    b.onclick = () => {
      if (STK_VIEW.mode === b.dataset.stm) return;
      STK_VIEW.mode = b.dataset.stm;
      box.innerHTML = stockTrendHtml(rows);
      bindStockTrendChips(rows);
      paintStockTrend(rows);
    };
  });
}
async function loadStockTrend(it, force) {
  const box = $('#dTrend');
  if (!box) return;
  if (!it || it.src !== 'nstk') { box.innerHTML = ''; return; }
  const code = String(it.key || '');
  const days = STK_VIEW.view === 'month' ? 160 : STK_VIEW.view === 'week' ? 70 : 14;
  const hit = STK_TREND.get(code);
  const fresh = hit && hit.days === days && Date.now() - hit.at < (days > 40 ? 300000 : 180000);
  if (!force && fresh) {
    box.innerHTML = stockTrendHtml(hit.rows);
    bindStockTrendChips(hit.rows);
    paintStockTrend(hit.rows);
    return;
  }
  box.innerHTML = `<section class="trsec" id="dTrendSec"><div class="trsec-h"><b>📊 ${AI_TXT('투자자별 매매동향')}</b></div><div class="trfail">${AI_TXT('매매동향을 불러오는 중…')}</div></section>`;
  try {
    const j = await mlApiJSON(`/kis/trend/stock?code=${encodeURIComponent(code)}&days=${days}`, 20000);
    const rows = (j && Array.isArray(j.rows) ? j.rows : []).map((x) => ({
      d: String(x.d || '').slice(0, 8), c: mktNum(x.c),
      p: mktNum(x.p), f: mktNum(x.f), o: mktNum(x.o), r: mktNum(x.r),
    })).filter((x) => /^\d{8}$/.test(x.d));
    if (!rows.length) throw new Error('empty');
    if (j && j.phase) MKT_TREND.phase = j.phase;
    STK_TREND.set(code, { at: Date.now(), rows, days });
    if (sheetId === it.id && $('#dTrend')) {
      box.innerHTML = stockTrendHtml(rows);
      bindStockTrendChips(rows);
      paintStockTrend(rows);
    }
  } catch (_) {
    if (sheetId === it.id && $('#dTrend')) {
      $('#dTrend').innerHTML = `<section class="trsec" id="dTrendSec"><div class="trsec-h"><b>📊 ${AI_TXT('투자자별 매매동향')}</b></div><div class="trfail">${AI_TXT('투자자별 매매동향을 불러오지 못했어요.')}</div></section>`;
    }
  }
}

/* ═════════ v4.7.2 · 📰 뉴스 기사 상세 모달 + 단톡방 유입용 기사 카드 ═════════
   목록에서 기사를 누르면 바로 외부로 나가지 않고 앱 안에서 사진·본문·원문 링크를 먼저 보여준다.
   본문은 워커 `/news/article`(원문 HTML og:image·og:title·<p>·긴 줄 파싱)에서 받고,
   실패하면 RSS 제목·요약·언론사로 그대로 그린다(빈 화면 없음).
   `📷 기사 카드 공유` 는 1080px PNG — 대표 이미지 + 제목 + 핵심 요약 + 언론사/시각 + 하단 링크. */
const ART = { cur: null, imgOk: false, busy: false, tr: null, trOn: false, trBusy: false, note: '' };
function newsByLink(link) {
  const l = String(link || '');
  return NEWS.items.find((x) => x.link === l) || null;
}
function artCatLabel(cat) { return NEWS_CAT_LABEL[cat] || ''; }
function openNewsArticle(link, seed) {
  const it = seed || newsByLink(link) || { link, title: '', src: '', ts: 0, cat: '', desc: '' };
  if (window.MLNewsRank) window.MLNewsRank.markView(it.link);   /* v4.8.6 · 사이트 내 반응(경량) */
  ART.cur = {
    link: it.link, title: newsClean(it.title, 200), src: it.src || '', ts: it.ts || 0,
    cat: it.cat || '', desc: it.desc || '', image: '', publisher: '', published: '',
    paragraphs: [], loaded: false, shortUrl: '', shortCode: '', _shortBusy: false, _shortImg: '', _shortAgain: false,
  };
  ART.imgOk = false;
  ART.tr = null; ART.trOn = false; ART.trBusy = false; ART.note = '';
  const m = $('#artModal');
  $('#artPub').textContent = it.src || '';
  $('#artTime').textContent = it.ts ? newsAgo(it.ts) : '';
  const hero = $('#artHero'); if (hero) hero.hidden = true;
  artPaint();
  artSyncTrBtn();
  m.hidden = false;
  const back = $('#artBack'); if (back) back.hidden = false;
  loadNewsArticleBody(ART.cur);
  /* v4.8.3 · 단축 링크를 미리 받아둔다 — 공유 버튼 클릭 순간에는 즉시 navigator.share (제스처 타이밍 유지) */
  artWarmShort(ART.cur);
}
function escHtml(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
/* ── v4.8.0 · KR 한글 번역 토글 (해외 기사) ────────────────────────
   영어 기사면 제목줄에 `KR 한글 번역` 이 보이고, 누르면 워커 POST /translate 로
   제목·본문 단락을 한국어로 바꿔 그린다. 다시 누르면 `🌐 원문 보기` 로 원문으로 돌아온다.
   번역 상태에서 📷 기사 카드 공유 를 누르면 번역된 제목·요약으로 카드를 만든다. */
function artNeedTranslate(A) {
  if (!A) return false;
  const t = [A.title, A.desc].concat((A.paragraphs || []).slice(0, 3)).join(' ');
  const han = (t.match(/[\uac00-\ud7af]/g) || []).length;
  const lat = (t.match(/[A-Za-z]/g) || []).length;
  return han === 0 && lat >= 10;      // 한글이 하나도 없고 영문이 충분히 많으면 해외 기사
}
function artSyncTrBtn() {
  const b = $('#artTr');
  if (!b) return;
  const A = ART.cur;
  b.hidden = !artNeedTranslate(A);
  b.dataset.on = ART.trOn ? '1' : '0';
  b.dataset.busy = ART.trBusy ? '1' : '0';
  b.disabled = !!ART.trBusy;
  b.textContent = ART.trBusy ? '번역 중…' : (ART.trOn ? '🌐 원문 보기' : '한글 번역');
  b.setAttribute('aria-pressed', ART.trOn ? 'true' : 'false');
}
function artPaint() {
  const A = ART.cur;
  if (!A) return;
  const tr = (ART.trOn && ART.tr) ? ART.tr : null;
  const titleEl = $('#artTitle'), textEl = $('#artText'), noteEl = $('#artNote');
  if (titleEl) titleEl.textContent = (tr && tr.title) ? tr.title : (A.title || '');
  const paras = tr ? (tr.paras || []) : (A.paragraphs || []);
  const fb = tr ? (tr.desc || '') : (A.desc || '');
  if (textEl) {
    if (paras.length) textEl.innerHTML = paras.map((p) => `<p>${escHtml(p)}</p>`).join('');
    else if (fb) textEl.innerHTML = `<p>${escHtml(fb)}</p>`;
    else textEl.innerHTML = `<p class="art-load">${homeT('본문을 불러오는 중…')}</p>`;
  }
  if (noteEl) {
    noteEl.textContent = homeT(tr
      ? '기계 번역으로 옮긴 한국어예요. 원문은 아래 `원문 보기`에서 확인할 수 있어요.'
      : (A.note || ''));
  }
}
async function translateClientFallback(texts) {
  const out = new Array(texts.length).fill('');
  for (let i = 0; i < texts.length; i++) {
    const s = String(texts[i] || '').replace(/\r?\n+/g, ' ').trim();
    if (!s) continue;
    try {
      const r = await fetch('https://translate.googleapis.com/translate_a/single?' +
        new URLSearchParams({ client: 'gtx', sl: 'en', tl: 'ko', dt: 't', q: s.slice(0, 1400) }));
      if (r.ok) {
        const j = await r.json();
        const segs = Array.isArray(j) && Array.isArray(j[0]) ? j[0] : [];
        const t = segs.map((x) => (x && x[0]) || '').join('').trim();
        if (t) { out[i] = t; continue; }
      }
    } catch (_) {}
    try {
      const parts = [];
      for (let pos = 0; pos < s.length; pos += 440) parts.push(s.slice(pos, pos + 440));
      const resParts = [];
      for (const p of parts.slice(0, 4)) {
        const mr = await fetch('https://api.mymemory.translated.net/get?' +
          new URLSearchParams({ q: p, langpair: 'en|ko' }));
        if (!mr.ok) break;
        const mj = await mr.json();
        const mt = mj && mj.responseData && mj.responseData.translatedText;
        if (!mt || /QUERY LENGTH LIMIT|INVALID|MYMEMORY WARNING/i.test(mt)) break;
        resParts.push(String(mt).trim());
      }
      if (resParts.length) out[i] = resParts.join(' ');
    } catch (_) {}
  }
  return out;
}
async function artToggleTranslate() {
  const A = ART.cur;
  if (!A) return;
  if (ART.trBusy) return;
  if (ART.trOn) { ART.trOn = false; artPaint(); artSyncTrBtn(); return; }   // 원문으로
  if (ART.tr) { ART.trOn = true; artPaint(); artSyncTrBtn(); return; }      // 이미 받아둔 번역
  const hasTitle = !!(A.title && A.title.trim());
  const texts = [];
  if (hasTitle) texts.push(A.title);
  const srcParas = (A.paragraphs && A.paragraphs.length)
    ? A.paragraphs
    : (A.desc ? [A.desc] : []);
  srcParas.slice(0, 14).forEach((p) => { if (String(p || '').trim()) texts.push(String(p)); });
  if (!texts.length) { toast(homeT('번역할 본문이 없어요')); return; }
  ART.trBusy = true;
  artSyncTrBtn();
  try {
    let j = null;
    try { j = await mlApiPost('/translate', { texts, target: 'ko' }, 20000); } catch (_) { j = null; }
    let out = (j && Array.isArray(j.translated)) ? j.translated : [];
    let live = out.filter((t) => String(t || '').trim()).length;
    if (!live) {
      out = await translateClientFallback(texts);
      live = out.filter((t) => String(t || '').trim()).length;
      if (live) j = { ok: true, partial: live < texts.length };
    }
    if (!live) throw new Error('empty');
    let title = A.title, rest = out;
    if (hasTitle) { title = String(out[0] || '').trim() || A.title; rest = out.slice(1); }
    const paras = rest.map((x) => String(x || '').trim()).filter(Boolean);
    ART.tr = { title, paras, desc: paras[0] || '' };
    if (ART.cur !== A) return;          // 그새 다른 기사를 열었다면 버린다
    ART.trOn = true;
    artPaint();
    toast(homeT((j && j.partial) ? '일부 문단만 번역했어요 · 원문 보기로 확인' : '한국어로 번역했어요'));
  } catch (e) {
    toast(homeT('번역을 지금은 할 수 없어요. 잠시 뒤 다시 눌러주세요.'));
  } finally {
    ART.trBusy = false;
    artSyncTrBtn();
  }
}
async function loadNewsArticleBody(A) {
  if (!A || ART.busy) return;
  ART.busy = true;
  try {
    const j = await mlApiJSON('/news/article?url=' + encodeURIComponent(A.link), 16000);
    if (!A || ART.cur !== A) return;
    if (j && j.ok) {
      A.loaded = true;
      /* v4.8.26 · 사진이 늦게 채워지면 단축링크 KV 에도 img: A.image 가 저장되도록 artWarmShort 가 다시 POST 한다 */
      A.image = j.image || '';
      A.publisher = j.publisher || A.src;
      A.published = j.published || '';
      A.paragraphs = Array.isArray(j.paragraphs) ? j.paragraphs : [];
      A.title = (j.title || A.title || '').slice(0, 200);
      A.desc = j.desc || A.desc;
      if (A.publisher) $('#artPub').textContent = A.publisher;
      const when = A.published ? artWhen(A.published) : (A.ts ? newsAgo(A.ts) : '');
      if (when) $('#artTime').textContent = when;
      const hero = $('#artHero'), img = $('#artImg');
      if (hero && img && A.image) {
        img.crossOrigin = 'anonymous';
        img.src = CF_PROXY + '/news/img?url=' + encodeURIComponent(A.image);
        img.onload = () => { hero.hidden = false; ART.imgOk = true; };
        img.onerror = () => { hero.hidden = true; ART.imgOk = false; };
      }
      A.note = A.paragraphs.length
        ? '원문 전체는 아래 `원문 보기`에서 볼 수 있어요.'
        : '이 매체는 본문을 앱으로 보내지 않아요. 제목·요약과 원문 링크로 보여드려요.';
      /* 본문(제목)이 새로 왔으면 이전 번역은 버린다 — 화면과 다른 제목이 남지 않게 */
      ART.tr = null; ART.trOn = false;
      artPaint();
      artWarmShort(A);      /* v4.8.3 · 제목·대표사진이 확정된 뒤 단축 링크 메타 갱신 */
    } else {
      A.note = '원문이 열리지 않아 요약으로 보여드려요. 아래 `원문 보기`를 눌러주세요.';
      artPaint();
    }
    artSyncTrBtn();
  } catch (_) {
    if (A && A.note !== undefined) A.note = '원문이 열리지 않아 요약으로 보여드려요. 아래 `원문 보기`를 눌러주세요.';
    if (ART.cur === A) { artPaint(); artSyncTrBtn(); }
  } finally {
    ART.busy = false;
  }
}
function artWhen(iso) {
  const t = Date.parse(iso);
  if (!isFinite(t)) return '';
  const p = tzParts(t, 'Asia/Seoul');
  const d = new Date(t + 9 * 3600 * 1000);
  return `${d.getUTCFullYear()}.${String(d.getUTCMonth() + 1).padStart(2, '0')}.${String(d.getUTCDate()).padStart(2, '0')} ${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`;
}
function closeNewsArticle() {
  const m = $('#artModal'); if (m) m.hidden = true;
  const b = $('#artBack'); if (b) b.hidden = true;
  ART.cur = null;
  ART.tr = null; ART.trOn = false; ART.trBusy = false;
  const t = $('#artTr'); if (t) t.hidden = true;
}
/* 공유 링크는 언론사 원문이 아니라 우리 앱으로 들어오게 — 열면 뉴스 탭 + 그 기사 상세가 바로 뜬다.
   v4.8.2 · 카톡·단톡방 미리보기에 기사 사진·제목이 뜨도록 워커의 /s(공유 미리보기)를 거친다.
   봇(카카오톡 스크랩 등)에게는 OG 메타가 담긴 HTML, 사람에게는 302 로 ?nav=news&article= 딥링크.
   제목·언론사를 쿼리에 넣지 않는다 — 한글이 %EB… 로 붙어 링크가 외계어처럼 길어지던 원인. */
/* v4.8.3 · 단축 링크(POST /s) — 기사 모달이 열릴 때 미리 받아 ART.cur.shortUrl 에 둔다.
   같은 URL 이면 워커가 같은 6자리 코드를 재사용한다. 실패해도 기존 /s?u= 링크로 공유된다. */
async function artWarmShort(A) {
  if (!A || !A.link) return '';
  const img = A.image || '';
  /* v4.8.26 · 같은 단축코드라도 대표사진이 아직 비어 있었다면(_shortImg) 한 번 더 POST 해 img 를 저장한다 */
  if (A.shortUrl && A.shortUrl.endsWith('/s/' + A.shortCode) && (A._shortImg || '') === img) return A.shortUrl;
  if (A._shortBusy) { A._shortAgain = true; return A.shortUrl || ''; }
  A._shortBusy = true;
  try {
    const r = await fetch(CF_PROXY + '/s', {
      method: 'POST', cache: 'no-store', mode: 'cors',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ url: A.link, title: A.title || '', img, src: A.src || A.publisher || '' }),
    });
    const j = await r.json();
    if (j && j.ok && j.shortUrl) { A.shortUrl = j.shortUrl; A.shortCode = j.code || ''; A._shortImg = img; }
  } catch (_) {}
  finally {
    A._shortBusy = false;
    if (A._shortAgain) { A._shortAgain = false; try { return await artWarmShort(A); } catch (_) {} }
  }
  return A.shortUrl || '';
}
function artDeeplink(A) {
  try {
    if (!A || !A.link) return 'https://' + CAP_SITE + '/';
    if (A.shortUrl) return A.shortUrl;                       // v4.8.3 · /s/<6자리> 단축 링크
    return CF_PROXY + '/s?u=' + encodeURIComponent(A.link);
  } catch (_) { return 'https://' + CAP_SITE + '/'; }
}
async function artShareLink() {
  const A = ART.cur; if (!A) return;
  /* 모바일 navigator.share 는 클릭 직후 바로 호출해야 한다 — 모달을 열 때 미리 받아 둔 단축 링크를 쓴다 */
  let url = A.shortUrl || '';
  if (!url) {
    try {
      url = await Promise.race([artWarmShort(A), new Promise((res) => setTimeout(() => res(''), 450))]);
    } catch (_) {}
  }
  if (!url) url = artDeeplink(A);
  /* v4.8.24 · 공유 문구 — 제목 + 짧은 링크 2줄만(홍보 문구 제거) */
  const text = `📰 ${A.title}\n${url}`;
  const noted = () => { if (window.MLNewsRank) window.MLNewsRank.markShare(A.link); };   /* v4.8.6 */
  /* v4.8.2 · 안드로이드 navigator.share 는 title·text·url 을 스스로 이어 붙여
     제목·URL 이 두 번씩 찍혔다 — text 한 덩어리만 넘긴다. */
  try {
    if (navigator.share) { await navigator.share({ text }); noted(); toast(homeT('링크를 공유했어요')); return; }
  } catch (e) {
    if (e && e.name === 'AbortError') return;
    /* 공유 시트가 열리지 않는 브라우저는 아래 복사로 */
  }
  try {
    await navigator.clipboard.writeText(text);
    noted();
    toast(homeT('링크를 복사했어요 · 단톡방에 붙여넣기 하세요'));
  } catch (_) { toast(homeT('링크를 복사하지 못했어요')); }
}
function artOpenOriginal() {
  const A = ART.cur; if (!A) return;
  window.open(A.link, '_blank', 'noopener');
}
/* ── 1080px 기사 카드 PNG — 상단 파란선 없음, 하단 🌐 링크 ── */
async function artCardImage() {
  const A = ART.cur; if (!A) return null;
  /* 번역 상태면 번역된 제목·요약으로 카드를 만든다 (v4.8.0) */
  const tr = (ART.trOn && ART.tr) ? ART.tr : null;
  const cardTitle = (tr && tr.title) ? tr.title : (A.title || homeT('제목 없음'));
  const bodySrc = tr
    ? (tr.paras && tr.paras.length ? tr.paras.slice(0, 2).join(' ') : (tr.desc || ''))
    : (A.paragraphs && A.paragraphs.length ? A.paragraphs.slice(0, 2).join(' ') : (A.desc || ''));
  try { if (document.fonts && document.fonts.ready) await document.fonts.ready; } catch (_) {}
  const T = capTheme(), W = CAP.W, S = CAP.S, pad = CAP.pad, inner = W - pad * 2;
  const meas = document.createElement('canvas').getContext('2d');
  capF(meas, 25.5, 800);
  let titleLines = capWrap(meas, cardTitle, inner);
  const titleCut = titleLines.length > 4;
  if (titleCut) {
    titleLines = titleLines.slice(0, 4);
    let t = titleLines[3];
    while (t.length > 1 && meas.measureText(t + '…').width > inner) t = t.slice(0, -1);
    titleLines[3] = t + '…';
  }
  capF(meas, 13, 600);
  let bodyLines = capWrap(meas, bodySrc, inner);
  const bodyMax = 6;
  const bodyCut = bodyLines.length > bodyMax;
  if (bodyCut) {
    bodyLines = bodyLines.slice(0, bodyMax);
    let t = bodyLines[bodyMax - 1];
    while (t.length > 1 && meas.measureText(t + '…').width > inner) t = t.slice(0, -1);
    bodyLines[bodyMax - 1] = t + '…';
  }
  /* 대표 이미지 — 420px 폭에서는 16:9보다 조금 큰 56% 비율 유지 */
  let img = null;
  if (A.image) {
    img = await capLoadImage(CF_PROXY + '/news/img?url=' + encodeURIComponent(A.image), 6000);
  }
  const heroH = Math.round(inner * 0.56);   /* v4.8.7 · 대표 사진이 없어도 같은 비율의 브랜드 커버로 세로 균형 유지 */
  const titleH = titleLines.length * 36;
  const bodyH = bodyLines.length * 21;
  const H = Math.max(CAP_MIN_H, pad + 22 + titleH + heroH + 18 + bodyH + 56 + 44);
  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, T.card); g.addColorStop(1, T.bg);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  let y = pad + 6;
  /* 상단 — 📰 + 언론사 + 시각 */
  const when = A.published ? artWhen(A.published) : (A.ts ? newsAgo(A.ts) : '');
  let whenW = 0;
  if (when) { capF(ctx, 10.5, 700); whenW = ctx.measureText(when).width + 10; }
  const pubTxt = '📰 ' + (A.publisher || A.src || homeT('경제 뉴스'));
  const pf = capFit(ctx, pubTxt, inner - whenW, 12.5, 800, 9);
  capF(ctx, pf.size, 800); ctx.fillStyle = T.accent; ctx.textAlign = 'left';
  ctx.fillText(pf.text, pad, y + 12);
  if (when) {
    capF(ctx, 10.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'right';
    ctx.fillText(when, W - pad, y + 12); ctx.textAlign = 'left';
  }
  y += 22;
  capDivider(ctx, T, pad, W - pad, y);
  y += 26;
  /* 제목 */
  capF(ctx, 25.5, 800); ctx.fillStyle = T.tx;
  for (const ln of titleLines) { ctx.fillText(ln, pad, y); y += 36; }
  /* 대표 이미지 — 없으면 브랜드 커버 */
  {
    y += 2;
    ctx.save();
    roundRect(ctx, pad, y, inner, heroH, 14);
    ctx.clip();
    if (img) {
      const ir = img.width / img.height, br = inner / heroH;
      let sw = img.width, sh = img.height, sx = 0, sy = 0;
      if (ir > br) { sw = img.height * br; sx = (img.width - sw) / 2; } else { sh = img.width / br; sy = (img.height - sh) / 2; }
      try { ctx.drawImage(img, sx, sy, sw, sh, pad, y, inner, heroH); }
      catch (_) { ctx.fillStyle = T.panel; ctx.fillRect(pad, y, inner, heroH); }
    } else {
      /* v4.8.7 · 사진 없는 기사 — 420px 세로 카드가 비지 않게 브랜드 커버 */
      const hg = ctx.createLinearGradient(pad, y, pad + inner, y + heroH);
      hg.addColorStop(0, withAlpha(T.accent, T.light ? 0.16 : 0.24));
      hg.addColorStop(1, withAlpha(T.accent, T.light ? 0.05 : 0.07));
      ctx.fillStyle = hg; ctx.fillRect(pad, y, inner, heroH);
      const mcx = pad + inner / 2, mcy = y + heroH / 2;
      ctx.save(); ctx.translate(mcx - 20, mcy - 42); ctx.scale(2, 2); capLogo(ctx, 0, 0); ctx.restore();
      ctx.textAlign = 'center';
      capF(ctx, 20, 800); ctx.fillStyle = T.tx;
      ctx.fillText(window.ML ? ML.brand() : '마켓라이브', mcx, mcy + 14);
      capF(ctx, 11, 700); ctx.fillStyle = T.tx3;
      ctx.fillText(tv('실시간 증시 · 차트 · 경제지표'), mcx, mcy + 35);
      ctx.textAlign = 'left';
    }
    ctx.restore();
    ctx.strokeStyle = T.line; ctx.lineWidth = 1;
    roundRect(ctx, pad + 0.5, y + 0.5, inner - 1, heroH - 1, 14); ctx.stroke();
    y += heroH + 18;
  }
  /* 핵심 요약 */
  if (bodyLines.length) {
    capF(ctx, 13, 600); ctx.fillStyle = T.tx2;
    for (const ln of bodyLines) { ctx.fillText(ln, pad, y); y += 21; }
  }
  /* 하단 링크 · 브랜드 (v4.6.0 규격) */
  const base = H - 26;
  capDivider(ctx, T, pad, W - pad, base - 18);
  capWatermark(ctx, T, pad, W - pad, base);
  return {
    cv,
    name: `market-live-news-${capFileStamp()}.png`,
    text: `${cardTitle}\n🌐 ${CAP_SITE}`,
  };
}
function capLoadImage(src, ms) {
  return new Promise((res) => {
    const im = new Image();
    im.crossOrigin = 'anonymous';
    const t = setTimeout(() => res(null), ms || 6000);
    im.onload = () => { clearTimeout(t); res(im.naturalWidth > 0 ? im : null); };
    im.onerror = () => { clearTimeout(t); res(null); };
    im.src = src;
  });
}
async function artShareCard() {
  const A = ART.cur; if (!A) return;
  toast(homeT('기사 카드를 만드는 중…'));
  let out = null;
  try { out = await artCardImage(); } catch (e) { console.warn('art card fail', e); }
  if (!out) { toast(homeT('기사 카드를 만들지 못했어요')); return; }
  const blob = await new Promise((res) => { try { out.cv.toBlob(res, 'image/png'); } catch (_) { res(null); } });
  if (!blob) { toast(homeT('이미지를 만들지 못했어요')); return; }
  openCapModal(blob, out.name, out.text, out.cv);
}
function bindNewsArticle() {
  /* 뉴스 탭 목록 — 기사를 누르면 상세 모달 */
  const list = $('#newsList');
  if (list && !list.__artBound) {
    list.__artBound = true;
    list.addEventListener('click', (e) => {
      const a = e.target && e.target.closest ? e.target.closest('a.nitem') : null;
      if (!a) return;
      e.preventDefault();
      openNewsArticle(a.getAttribute('href'));
    });
  }
  const on = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
  on('#artClose', closeNewsArticle);
  on('#artBack', closeNewsArticle);
  on('#artOpen', artOpenOriginal);
  on('#artLink', artShareLink);
  on('#artCard', artShareCard);
  on('#artTr', artToggleTranslate);
}

/* ═════════ v4.7.2 · 💾 반도체 탭 — DRAMeXchange D램·낸드 현물가 + 과거 차트 ═════════
   워커 `/dram/spot`(dramexchange.com 현물가 표) · `/dram/chart`(KV 하루 1회 누적).
   과거 차트(chart.dramexchange.com)는 MI 회원 전용이라, 무료 공개 스냅샷으로 만든
   `data/dram-history.json` 시드와 워커 누적분을 합쳐 30일/90일/1년 그래프를 그린다. */
const DRAM = { data: null, at: 0, busy: false, seed: null, seedAt: 0, cur: null, days: 90, err: false };
const DRAM_LABEL = { dram: 'D램 현물가', module: 'DDR5 모듈', flash: '낸드 플래시', gddr: 'GDDR', wafer: '낸드 웨이퍼' };
/* v4.12.5 · 등락률 표기 — 반올림하면 0.00% 인 미세 변동은 –/▼ 부호 없이 `0.00%` 로 */
function dramChgCls(chg) { const n = num(chg) || 0; return Math.abs(n) < 0.005 ? 'flat' : n > 0 ? 'up' : 'down'; }
function dramChgTxt(chg) { const n = num(chg) || 0; const a = Math.abs(n); return a < 0.005 ? '0.00%' : `${n > 0 ? '▲' : '▼'} ${a.toFixed(2)}%`; }
function dramPanelHtml() {
  const T = homeT;
  if (!DRAM.data) {
    return `<div class="drampanel" id="semiDram"><div class="dram-h"><b>💾 ${T('D램·낸드 현물가')}</b></div>
      <div class="trfail">${DRAM.err ? T('현물가를 불러오지 못했어요.') : T('현물가를 불러오는 중…')}</div></div>`;
  }
  const secs = (DRAM.data.sections || []).filter((s) => s.rows && s.rows.length);
  if (!secs.length) return `<div class="drampanel" id="semiDram"><div class="dram-h"><b>💾 ${T('D램·낸드 현물가')}</b></div><div class="trfail">${T('현물가를 불러오지 못했어요.')}</div></div>`;
  const date = secs[0].date || '';
  /* v4.8.2 · 현물가는 실시간이 아니라 발표 기준일 값이다 — 섹션마다 '언제 기준'인지 함께 보여준다 */
  const cadence = (sec) => T(['dram', 'flash'].includes(sec) ? '일간 발표 · 실시간 아님' : '주간 발표 · 실시간 아님');
  const body = secs.map((s) => `
    <div class="dram-sec">
      <div class="dram-sh"><b>${T(DRAM_LABEL[s.sec] || s.title)}${s.sec === 'dram' ? mlHelpBtn('dram') : ''}</b><span>${escHtml(s.date || date || '')} ${T('기준')} · ${escHtml(cadence(s.sec))}</span></div>
      ${s.rows.map((r) => `<button type="button" class="dram-r" data-dram="${escAttr(r.k)}" data-dramname="${escAttr(r.n)}" data-dramsec="${s.sec}">
        <span class="dram-n">${escHtml(r.n)}</span>
        <span class="dram-v">${fmt(r.avg, r.avg >= 100 ? 1 : r.avg >= 10 ? 2 : 3)}<i>${T('달러')}</i></span>
        <span class="dram-c ${dramChgCls(r.chg)}">${dramChgTxt(r.chg)}</span>
        <span class="dram-hl">${T('고')} ${fmt(r.h, 2)} · ${T('저')} ${fmt(r.l, 2)}</span>
      </button>`).join('')}
    </div>`).join('');
  return `<div class="drampanel" id="semiDram">
    <div class="dram-h"><b>💾 ${T('D램·낸드 현물가')}</b><span>DRAMeXchange · ${date} ${T('기준')} · ${T('일간 발표 · 실시간 아님')}</span></div>
    ${body}
    <p class="dram-note">${T('항목을 누르면 30일·90일·1년 과거 차트를 볼 수 있어요. 과거 시계열은 DRAMeXchange 공개 스냅샷과 앱 누적 기록이에요.')}</p>
  </div>`;
}
async function loadDramSpot(force) {
  if (DRAM.busy) return DRAM.data;
  loadDramSeed();          // v4.8.0 · 미리 받아 두면 항목을 눌렀을 때 로컬 시드로 즉시 그릴 수 있다
  if (!force && DRAM.data && Date.now() - DRAM.at < 300000) return DRAM.data;
  DRAM.busy = true;
  try {
    const j = await mlApiJSON('/dram/spot', 18000);
    if (j && j.ok) { DRAM.data = j; DRAM.at = Date.now(); DRAM.err = false; }
    else DRAM.err = true;
  } catch (_) { DRAM.err = true; }
  DRAM.busy = false;
  const box = $('#semiDram');
  if (box && state.tab === 'semi') {
    const tmp = document.createElement('div');
    tmp.innerHTML = dramPanelHtml();
    box.replaceWith(tmp.firstElementChild);
    bindDramRows();
  }
  return DRAM.data;
}
function bindDramRows() {
  $$('#semiDram [data-dram]').forEach((b) => {
    b.onclick = () => openDramChart(b.dataset.dram, b.dataset.dramname, b.dataset.dramsec);
  });
}
async function loadDramSeed() {
  if (DRAM.seed && Date.now() - DRAM.seedAt < 3600000) return DRAM.seed;
  try {
    const r = await fetch('data/dram-history.json', { cache: 'force-cache' });
    const j = await r.json();
    DRAM.seed = (j && j.items) || {};
    DRAM.seedAt = Date.now();
  } catch (_) { DRAM.seed = DRAM.seed || {}; }
  return DRAM.seed;
}
async function openDramChart(key, name, sec) {
  DRAM.cur = { key, name, sec, pts: [], seq: 0 };
  DRAM.days = DRAM.days || 90;
  const m = $('#dramModal'); if (!m) return;
  $('#dramTitle').textContent = name || key;
  const secs = (DRAM.data && DRAM.data.sections) || [];
  const row = (secs.find((x) => x.sec === sec) || {}).rows || [];
  const mine = row.find((r) => r.k === key);
  $('#dramNow').textContent = (secs.find((x) => x.sec === sec) || {}).date || '';
  if (mine) $('#dramTitle').textContent = mine.n;
  m.hidden = false;
  const b = $('#dramBack'); if (b) b.hidden = false;
  if (DRAM.syncHref) DRAM.syncHref();      /* v4.8.2 · 지금 품목의 원문 링크로 */
  renderDramChips();
  /* v4.8.0 · 누르자마자 멈춘 것처럼 보이지 않게 — 이미 받아 둔 로컬 시드로 곧바로 1차로 그린다.
     (원격 /dram/chart 는 최대 12초까지 걸릴 수 있어, 그동안 빈 캔버스가 남지 않도록) */
  paintDramLocal();
  loadDramSeries();          // 원격은 뒤에서 채운다 — 기다리지 않는다
}
/* v4.8.2 · DRAMeXchange 원문 링크 — 품목별 차트 페이지가 있으면 그쪽, 없으면 사이트 첫 화면.
   버튼에 href 를 함께 걸어 두어(새 탭으로 열기·길게 눌러 복사) 어떤 브라우저에서도 열린다. */
function dramOpenUrl() {
  const A = DRAM.cur;
  const k = (A && A.key) || '';
  /* 품목별 딥링크는 사이트 개편 때 404 가 되므로(2026-12 확인) 공개 첫 화면으로 보낸다 */
  return 'https://www.dramexchange.com/';
}
function bindDramOpen() {
  const btn = $('#dramOpen');
  if (!btn) return;
  const go = (e) => {
    if (e) { e.preventDefault(); e.stopPropagation(); }
    const url = dramOpenUrl();
    try { window.open(url, '_blank', 'noopener'); } catch (_) { location.href = url; }
  };
  btn.onclick = go;
  try { btn.setAttribute('href', 'https://www.dramexchange.com/'); btn.setAttribute('rel', 'noopener noreferrer'); } catch (_) {}
  if (!DRAM.openSync) {
    DRAM.openSync = true;
    const sync = () => { try { btn.setAttribute('href', dramOpenUrl()); } catch (_) {} };
    DRAM.syncHref = sync;
  }
  if (DRAM.syncHref) DRAM.syncHref();
}
/* v4.8.0 · DRAM 현물가 과거 차트 모달 닫기 — #dramClose·#dramBack 에 리스너가 없어
   한 번 열면 닫히지 않던 문제를 고친다(버튼·백드롭·Escape·뒤로가기 모두 여기로 모인다). */
function closeDramChart() {
  const m = $('#dramModal'), b = $('#dramBack');
  if (m) m.hidden = true;
  if (b) b.hidden = true;
  DRAM.cur = null;           // 진행 중이던 원격 응답은 그리지 않는다
}
/* 로컬 시드(data/dram-history.json)만으로 즉시 1차 그리기 — 시드가 아직 없으면 안내 문구 */
function paintDramLocal() {
  const A = DRAM.cur; if (!A) return;
  const cv = $('#dramCv'); if (!cv) return;
  const map = new Map();
  const s = DRAM.seed && DRAM.seed[A.key];
  if (s && Array.isArray(s.pts)) for (const [d, v] of s.pts) map.set(d, v);
  const pts = dramClip(map, DRAM.days);
  A.pts = pts;
  drawDramChart(cv, pts, A.name);
  const note = $('#dramNote');
  if (note) note.textContent = pts.length
    ? homeT('저장된 과거 시계열로 먼저 보여드려요. 최신 값은 뒤에서 채우는 중이에요.')
    : homeT('과거 차트를 불러오는 중이에요…');
}
function dramClip(map, days) {
  const from = (() => { const d = new Date(Date.now() + 9 * 3600 * 1000 - days * 86400000); return d.toISOString().slice(0, 10); })();
  return Array.from(map.entries()).filter(([d]) => d >= from).sort((a, b) => (a[0] < b[0] ? -1 : 1));
}
function renderDramChips() {
  const box = $('#dramChips'); if (!box) return;
  box.innerHTML = [[30, '30일'], [90, '90일'], [365, '1년']].map(([d, lb]) =>
    `<button type="button" class="trtb ${DRAM.days === d ? 'on' : ''}" data-drd="${d}">${homeT(lb)}</button>`).join('');
  box.querySelectorAll('[data-drd]').forEach((b) => {
    b.onclick = async () => { DRAM.days = +b.dataset.drd; renderDramChips(); await loadDramSeries(); };
  });
}
async function loadDramSeries() {
  const A = DRAM.cur; if (!A) return;
  const cv = $('#dramCv'); if (!cv) return;
  const seq = (A.seq = (A.seq || 0) + 1);      // 기간을 빠르게 바꿔도 늦게 온 응답이 덮어쓰지 않게
  const map = new Map();
  const seed = await loadDramSeed();
  const s = seed && seed[A.key];
  if (s && Array.isArray(s.pts)) for (const [d, v] of s.pts) map.set(d, v);
  if (A.seq !== seq || DRAM.cur !== A) return;
  /* 시드만으로 먼저 한 번 그린다 — 원격 응답을 기다리는 동안 화면이 비어 있지 않게 */
  const pts0 = dramClip(map, DRAM.days);
  A.pts = pts0;
  drawDramChart(cv, pts0, A.name);
  const note0 = $('#dramNote');
  if (note0) note0.textContent = pts0.length
    ? homeT('저장된 과거 시계열로 먼저 보여드려요. 최신 값은 뒤에서 채우는 중이에요.')
    : homeT('과거 차트를 불러오는 중이에요…');
  let remoteFail = false;
  try {
    const j = await mlApiJSON(`/dram/chart?item=${encodeURIComponent(A.key)}&days=${DRAM.days}`, 12000);
    if (j && j.ok && Array.isArray(j.pts)) for (const [d, v] of j.pts) map.set(d, v);
  } catch (_) { remoteFail = true; }
  if (A.seq !== seq || DRAM.cur !== A) return;   // 그 사이 닫혔거나 다른 항목·기간을 눌렀다
  const pts = dramClip(map, DRAM.days);
  A.pts = pts;
  drawDramChart(cv, pts, A.name);
  const note = $('#dramNote');
  if (note) {
    note.textContent = pts.length
      ? homeT('Session Average(달러) 기준이에요. 과거 값은 DRAMeXchange 공개 스냅샷과 앱 누적 기록입니다.')
      : remoteFail
        ? homeT('과거 시계열을 지금 불러오지 못했어요. 잠시 뒤 30일·90일·1년을 다시 눌러 주세요.')
        : homeT('이 항목의 과거 시계열이 아직 없어요. 오늘 값부터 하루 1회 쌓입니다.');
  }
}
function drawDramChart(cv, pts, name) {
  const g = trCv(cv, 150); if (!g) return;
  const { ctx, cssW, cssH } = g, P = trPalette();
  const padL = 40, padR = 8, top = 12, bottom = 18;
  const plotW = cssW - padL - padR, plotH = cssH - top - bottom;
  if (!pts.length) {
    trFont(ctx, 10, 700); ctx.fillStyle = P.tx3; ctx.textAlign = 'center';
    ctx.fillText(homeT('과거 데이터가 없어요'), cssW / 2, top + plotH / 2);
    return;
  }
  const vals = pts.map(([, v]) => v);
  let lo = Math.min(...vals), hi = Math.max(...vals);
  if (hi === lo) { hi = lo * 1.08 + 0.1; lo = lo * 0.92; }
  const pad = (hi - lo) * 0.1; lo -= pad; hi += pad;
  const xOf = (i) => padL + (pts.length === 1 ? plotW / 2 : (plotW / (pts.length - 1)) * i);
  const yOf = (v) => top + plotH - ((v - lo) / (hi - lo)) * plotH;
  /* 가로 눈금 3개 */
  trFont(ctx, 8.5, 700); ctx.fillStyle = P.tx3; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  [hi, (hi + lo) / 2, lo].forEach((v, i) => {
    const y = yOf(v);
    ctx.strokeStyle = P.line; ctx.globalAlpha = i === 0 || i === 2 ? 0.9 : 0.5;
    ctx.beginPath(); ctx.moveTo(padL, Math.round(y) + 0.5); ctx.lineTo(padL + plotW, Math.round(y) + 0.5); ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillText(v >= 100 ? v.toFixed(0) : v.toFixed(2), padL - 5, y);
  });
  /* 면 + 선 */
  ctx.beginPath();
  pts.forEach(([d, v], i) => { const x = xOf(i), y = yOf(v); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
  ctx.strokeStyle = '#60A5FA'; ctx.lineWidth = 2; ctx.lineJoin = 'round'; ctx.stroke();
  ctx.lineTo(xOf(pts.length - 1), top + plotH); ctx.lineTo(xOf(0), top + plotH); ctx.closePath();
  const gr = ctx.createLinearGradient(0, top, 0, top + plotH);
  gr.addColorStop(0, 'rgba(96,165,250,.32)'); gr.addColorStop(1, 'rgba(96,165,250,0)');
  ctx.fillStyle = gr; ctx.fill();
  /* 최근 값 표시 */
  const last = pts[pts.length - 1];
  ctx.beginPath(); ctx.fillStyle = '#60A5FA'; ctx.arc(xOf(pts.length - 1), yOf(last[1]), 2.8, 0, Math.PI * 2); ctx.fill();
  trFont(ctx, 9.5, 800); ctx.fillStyle = '#60A5FA'; ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic';
  ctx.fillText('$' + (last[1] >= 100 ? last[1].toFixed(1) : last[1].toFixed(3)), padL + plotW, top + 10);
  /* 날짜 라벨 */
  trFont(ctx, 8.5, 700); ctx.fillStyle = P.tx3;
  const idx = pts.length <= 2 ? pts.map((_, i) => i) : [0, Math.floor((pts.length - 1) / 2), pts.length - 1];
  idx.forEach((n, k) => {
    ctx.textAlign = k === 0 ? 'left' : k === idx.length - 1 ? 'right' : 'center';
    const x = k === 0 ? padL : k === idx.length - 1 ? padL + plotW : xOf(n);
    ctx.fillText(pts[n][0].slice(2).replace(/-/g, '.'), x, cssH - 4);
  });
  cv.__trSlots = pts.map(([d, v], i) => ({ x0: xOf(i) - 8, x1: xOf(i) + 8, label: d, p: v, f: NaN, o: NaN }));
}

/* ── 내비게이션 ───────────────────────────────────────── */
/* ── v4.6.0 · 보던 화면 유지 ─────────────────────────────────
   하단 탭(NAV)·시장 카테고리(CAT)를 바꿀 때마다 sessionStorage 와 주소(?nav=&cat=)에
   남겨 두고, 새로고침(pull-to-refresh)·재실행 때 첫 화면이 아니라 그 탭으로 바로 복원한다.
   뒤로가기 2회 종료 가드가 history.state 를 쓰므로 여기서는 replaceState 만 쓴다. */
const VIEW_KEY = 'ml.view.1';
function saveView() {
  const nav = (state.nav === 'search') ? 'market' : state.nav;   // 검색 화면은 임시 화면이라 복원하지 않는다
  try { sessionStorage.setItem(VIEW_KEY, JSON.stringify({ nav, cat: state.tab })); } catch (_) {}
  try {
    const u = new URL(location.href);
    u.searchParams.set('nav', nav);
    if (nav === 'market' || nav === 'watch') u.searchParams.set('cat', state.tab);
    else u.searchParams.delete('cat');
    history.replaceState(history.state, '', u.pathname + u.search + u.hash);
  } catch (_) {}
}
function savedView() {
  try { return JSON.parse(sessionStorage.getItem(VIEW_KEY) || 'null'); } catch (_) { return null; }
}
const SEARCH_NAV = { back: 'home' };   /* v4.12.10 · 검색 닫기(✕, 빈 입력) → 직전 화면으로 */
function setNav(nav) {
  if (nav === 'search' && state.nav && state.nav !== 'search') SEARCH_NAV.back = state.nav;
  state.nav = nav;
  const isMarket = nav === 'market' || nav === 'watch';
  $('#view-home').hidden = nav !== 'home';
  if (nav === 'home') { try { installBannerArm(); } catch (_) {} }   /* v4.9.9c · 홈이 보이면 설치 배너 5초 카운트 시작 */
  $('#view-market').hidden = !isMarket;
  $('#view-search').hidden = nav !== 'search';
  $('#view-calendar').hidden = nav !== 'calendar';
  $('#view-news').hidden = nav !== 'news';
  $('#view-extra').hidden = nav !== 'extra';
  $('#view-tools').hidden = nav !== 'tools';
  const hdr = $('#hdr');
  if (hdr) hdr.classList.toggle('no-tabs', !isMarket);
  /* v4.9.0 · PC 상단 가로 내비게이션(#pcNav)도 하단 탭바와 같은 활성 표시를 쓴다 */
  $$('#tabbar button, #pcNav button').forEach(b => b.classList.toggle('on', b.dataset.nav === nav));
  if (sheetOpen && !isMarket) closeSheet();   /* v4.9.0 · PC 도킹 상세를 연 채 다른 화면으로 가면 상세를 닫는다 */
  syncPcDetail();
  if (nav === 'home') {
    renderHome();
    /* v4.8.0 · 첫 화면(전광판·지수 카드)을 먼저 그리고, 무거운 후속 데이터(매동·캘린더·뉴스)는
       두 번의 rAF 뒤(첫 페인트 뒤)에 병렬로 채운다 — 진입 체감 대기를 줄인다. */
    afterPaint(() => {
      loadFng();         /* v4.8.20 · 시장 심리(공포·탐욕) — 홈으로 이동 */
      loadCalendar();
      loadInvCal();
      loadMktTrend();               // v4.7.1 · 매매동향은 홈에서 25초마다 갱신
      if (!NEWS.items.length || Date.now() - NEWS.at > NEWS_TTL) loadNews();
    }, 40);
  } else if (nav === 'market') {
    if (state.tab === 'watch') { state.tab = 'idx'; buildTabs(); renderList(); }
    else if (!$('#list').childElementCount) renderList();   // 첫 페인트 뒤로 미뤄 둔 목록을 여기서 채운다
  } else if (nav === 'watch') {
    if (state.tab !== 'watch') { state.tab = 'watch'; buildTabs(); renderList(); }
  } else if (nav === 'search') {
    setTimeout(() => { $('#searchInput').focus({ preventScroll:true }); }, 60);
    loadKrx().then(() => { if (search.q) renderSearch(); });
    syncSearchClear();
    renderSearch();
  } else if (nav === 'calendar') {
    renderCalView();
    loadCalendar();
  } else if (nav === 'news') {
    renderNews();
    loadNews();
  } else if (nav === 'tools') {
    renderTools();
  } else if (nav === 'extra') {
    renderExtra();
  }
  mountV480();       /* v4.8.0 · 슬롯에 위젯을 붙이고(첫 1회) 시세·뉴스 ctx 를 새로 넘긴다 */
  headerHeight();
  updateTabsFade();
  appScrollTo(0, false);   /* v4.8.33 · 탭 전환 시 내부 스크롤 컨테이너(#main)를 맨 위로 초기화 */
  updateScrollTop();  /* v4.8.1 · 탭 전환 직후 맨 위로 버튼 상태를 scrollTop 에 맞춰 즉시 갱신 */
  saveView();
  backGuardOnNav();   /* v4.11.0 · 사용자 제스처로 탭을 옮겼으면 새 탭 해시 항목을 동기로 장전 */
}

/* ── v4.8.33 · 내부 스크롤 컨테이너(#main) ──────────────────────────────
   삼성 인터넷 브라우저가 하단 가운데에 자동으로 띄우는 '맨 위로 가기(⌅)' 버튼은
   바깥(window) 스크롤이 있을 때만 나타난다. html·body 스크롤을 잠그고(styles.css)
   본문 #main 만 스크롤되게 해서 그 버튼이 뜨지 않게 한다.
   window.scrollY / window.scrollTo / window.scrollBy 를 쓰던 곳은 전부 이 컨테이너 기준으로 바꾼다. */
function appScroller() { return document.getElementById('main'); }
function appScrollTop() {
  const el = appScroller();
  return el ? el.scrollTop : (window.scrollY || 0);
}
function appScrollTo(top, smooth) {
  const el = appScroller();
  if (el) {
    if (smooth && typeof el.scrollTo === 'function') el.scrollTo({ top, behavior: 'smooth' });
    else el.scrollTop = top;
    return;
  }
  if (smooth) window.scrollTo({ top, behavior: 'smooth' }); else window.scrollTo(0, top);
}
function appScrollBy(d) {
  const el = appScroller();
  if (el) el.scrollBy(0, d); else window.scrollBy(0, d);
}

/* ── v4.8.1 · 맨 위로 버튼 (하단 목록바 바로 위 · 오른쪽 구석) ──────────
   v4.8.33 · 내부 스크롤 컨테이너(#main)의 scrollTop > 240 일 때만 나타나고,
   모달·시트가 열려 있으면 숨긴다. */
function overlayOpen() {
  if (document.querySelector('.w480-modal-wrap')) return true;
  for (const sel of ['#sheet', '#modal', '#docModal', '#capModal', '#artModal', '#calModal', '#dramModal', '#reportModal', '#landOv', '#heatModal']) {
    const el = $(sel);
    if (el && !el.hidden) return true;
  }
  return false;
}
let SCROLLTOP_RAF = 0;
function updateScrollTop() {
  const btn = $('#scrollTopBtn');
  if (!btn) return;
  const show = appScrollTop() > 240 && !overlayOpen();
  if (btn.hidden !== !show) btn.hidden = !show;
}
function bindScrollTop() {
  const btn = $('#scrollTopBtn');
  if (!btn) return;
  btn.addEventListener('click', () => appScrollTo(0, true));
  const queue = () => {
    if (SCROLLTOP_RAF) return;
    SCROLLTOP_RAF = requestAnimationFrame(() => { SCROLLTOP_RAF = 0; updateScrollTop(); });
  };
  const sc = appScroller();
  if (sc) sc.addEventListener('scroll', queue, { passive: true });   /* v4.8.33 · 내부 스크롤 컨테이너 */
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', queue, { passive: true });
  /* 시트·모달은 hidden/클래스가 바뀌어 열리고 닫힌다 — DOM 변화를 엿봐 바로 반영 */
  if (typeof MutationObserver !== 'undefined') {
    const mo = new MutationObserver(queue);
    mo.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'class'] });
  }
  updateScrollTop();
}

/* ── v4.9.0 · 📱 모바일 당겨서 새로고침(Pull-to-Refresh) ─────────────────────
   v4.8.33 부터 html·body 바깥 스크롤을 잠그고 #main 만 내부 스크롤을 쏜다(삼성 인터넷 ⌅ 방지).
   그 대신 없어진 브라우저 기본 당겨서 새로고침을 여기서 직접 만든다.
   · #main 이 맨 위(scrollTop <= 0) · 모달·시트·차트·가로 스와이프 조작 중 아님 ·
     세로로 내려 당길 때(dy > |dx| * 1.5) 에만 동작한다.
   · 당긴 거리만큼 인디케이터(#ptr)가 내려오고, 62px 이상 당긴 채 놓으면 location.reload(). */
const PTR = { ok: false, axis: null, x0: 0, y0: 0, dist: 0, busy: false };
const PTR_MAX = 96, PTR_TRIG = 62;
function ptrBlocked(t) {
  if (!t || !t.closest) return false;
  if (document.querySelector('.w480-modal-wrap')) return true;
  return !!t.closest('.chart, canvas, .chartcard, .land-ov, .tabs, .cb-chips, .coinbar, .trsel, .news-chips, .calv-chips, input, textarea, select');
}
function ptrReset(animate) {
  const el = $('#ptr');
  PTR.ok = false; PTR.axis = null; PTR.dist = 0;
  if (!el) return;
  el.classList.remove('on', 'ready');
  el.style.transition = animate ? 'transform .18s ease, opacity .14s' : '';
  el.style.transform = 'translate(-50%, -100%)';
  if (animate) setTimeout(() => { if (el && PTR.dist === 0 && !PTR.busy) el.style.transition = ''; }, 230);
}
function bindPullToRefresh() {
  const sc = appScroller();
  const el = $('#ptr');
  if (!sc || !el) return;
  const setDist = (d) => {
    PTR.dist = d;
    const ic = el.querySelector('.ptr-ic'), tx = el.querySelector('.ptr-tx');
    const ready = d >= PTR_TRIG;
    el.classList.add('on');
    el.classList.toggle('ready', ready);
    if (ic) ic.textContent = ready ? '🔄' : '↓';
    if (tx) tx.textContent = ready ? homeT('놓으면 새로고침') : homeT('당겨서 새로고침');
    el.style.transition = 'opacity .14s';
    el.style.transform = `translate(-50%, ${Math.round(-34 + d)}px)`;
  };
  sc.addEventListener('touchstart', (e) => {
    PTR.ok = false; PTR.axis = null; PTR.dist = 0;
    if (e.touches.length !== 1 || PTR.busy) return;
    if (appScrollTop() > 0) return;
    if (overlayOpen() || sheetOpen || land.on) return;
    if (ptrBlocked(e.target)) return;
    const t = e.touches[0];
    PTR.x0 = t.clientX; PTR.y0 = t.clientY; PTR.ok = true;
  }, { passive: true });
  sc.addEventListener('touchmove', (e) => {
    if (!PTR.ok) return;
    if (e.touches.length !== 1) { ptrReset(false); return; }
    const t = e.touches[0];
    const dx = t.clientX - PTR.x0, dy = t.clientY - PTR.y0;
    if (PTR.axis === null) {
      if (Math.abs(dx) < 6 && Math.abs(dy) < 6) return;
      if (dy <= 0 || Math.abs(dx) * 1.5 >= dy) { ptrReset(false); return; }   /* 위로/좌우로 → 가로 스와이프 등에 양보 */
      if (appScrollTop() > 0) { ptrReset(false); return; }
      PTR.axis = 'y';
    }
    if (PTR.axis !== 'y') return;
    if (e.cancelable) e.preventDefault();
    setDist(Math.min(PTR_MAX, Math.max(0, (dy - 6) * 0.52)));
  }, { passive: false });
  const finish = (cancelled) => {
    if (!PTR.ok) return;
    const trig = !cancelled && PTR.axis === 'y' && PTR.dist >= PTR_TRIG;
    PTR.ok = false; PTR.axis = null;
    if (trig) {
      PTR.busy = true;
      const tx = el.querySelector('.ptr-tx'), ic = el.querySelector('.ptr-ic');
      if (ic) ic.textContent = '🔄';
      if (tx) tx.textContent = homeT('새로고침 중…');
      el.classList.add('on', 'ready');
      el.style.transition = 'transform .18s ease, opacity .14s';
      el.style.transform = 'translate(-50%, 10px)';
      setTimeout(() => { try { location.reload(); } catch (_) {} }, 140);
      setTimeout(() => { PTR.busy = false; ptrReset(true); }, 5000);   /* reload 가 막힌 환경 대비 */
      return;
    }
    ptrReset(true);
  };
  sc.addEventListener('touchend', () => finish(false), { passive: true });
  sc.addEventListener('touchcancel', () => finish(true), { passive: true });
}

/* ── 초기화 ───────────────────────────────────────────── */
let nextTickAt = Date.now() + AUTO_REFRESH_MS;
let tickTimer = 0;
/* v4.10.5 · 자동 갱신 스케줄러 — 자동(5초)일 때만 5초마다 tick, 수동이면 완전히 멈춘다 */
function scheduleTick(wait) {
  try { clearTimeout(tickTimer); } catch (_) {}
  tickTimer = 0;
  if (state.settings.refresh === 0) { nextTickAt = 0; return; }
  const ms = wait == null ? AUTO_REFRESH_MS : wait;
  nextTickAt = Date.now() + ms;
  tickTimer = setTimeout(() => {
    tickTimer = 0;
    if (state.settings.refresh === 0) return;
    if (document.visibilityState === 'visible') tick();
    scheduleTick();
  }, ms);
}
function stopTick() { try { clearTimeout(tickTimer); } catch (_) {} tickTimer = 0; nextTickAt = 0; }
/* 첫 페인트 뒤로 작업을 미룬다 — 두 번의 rAF 로 화면이 실제로 그려진 다음에 실행된다 */
function afterPaint(fn, delay) {
  const run = () => setTimeout(fn, delay || 0);
  if (window.requestAnimationFrame) requestAnimationFrame(() => requestAnimationFrame(run));
  else run();
}
/* 검증용 성능 표시 — 화면에는 영향 없음(브라우저 Performance 타임라인에 남는다) */
function perfMark(name) { try { performance.mark('ml:' + name); } catch (_) {} }

function headerHeight() {
  const h = $('#hdr');
  if (!h) return;
  document.documentElement.style.setProperty('--hdr-h', h.offsetHeight + 'px');
}
if (typeof ResizeObserver !== 'undefined') {
  document.addEventListener('DOMContentLoaded', () => {
    const h = $('#hdr');
    if (h) new ResizeObserver(() => headerHeight()).observe(h);
  });
}

/* ── 시장 탭 좌우 스와이프 (v4.3.0 · 손가락 추종) ──────────
   touchmove 동안 #view-market 을 dx 그대로 translate3d 로 밀어 손가락을 따라오게 하고,
   |dx|>=65px 이거나 빠른 플릭이면 0.22s 이징으로 밀려 나가며 다음/이전 탭으로 바뀐다.
   첫 탭(관심종목)에서 오른쪽, 마지막 탭(채권)에서 왼쪽으로 더 당기면 0.28배 저항만 준다.
   세로 스크롤·상세 시트·차트 전체화면·모달·가로 스크롤 영역에서는 동작하지 않는다. */
const SWIPE = { x0: 0, y0: 0, ok: false, axis: null, dx: 0, vx: 0, t0: 0, xLast: 0, tLast: 0, busy: false, suppressClick: 0 };
const SWIPE_MS = 220;
const SWIPE_EASE = 'cubic-bezier(0.22, 1, 0.36, 1)';
function swipeBlockedTarget(t) {
  if (!t || !t.closest) return true;
  if (t.closest('.tabs, .subchips, .news-chips')) return true;
  let el = t;
  while (el && el !== document.body) {
    if (el.id === 'view-market') break;
    const cs = getComputedStyle(el);
    if ((cs.overflowX === 'auto' || cs.overflowX === 'scroll') && el.scrollWidth > el.clientWidth + 1) return true;
    el = el.parentElement;
  }
  return false;
}
function swipeOverlayOpen() {
  if (sheetOpen || land.on) return true;
  for (const sel of ['#sheet', '#landOv', '#capModal', '#modal', '#docModal', '#artModal', '#dramModal', '#calModal']) {
    const el = $(sel);
    if (el && !el.hidden) return true;
  }
  return false;
}
/* 인라인 transform/transition 을 넣고 지운다 — 애니메이션이 끝나면 흔적을 남기지 않는다 */
function swipeSet(vm, tf, ms) {
  if (tf == null) { vm.style.transform = ''; vm.style.transition = ''; vm.style.willChange = ''; return; }
  vm.style.willChange = 'transform';
  vm.style.transition = ms ? `transform ${ms}ms ${SWIPE_EASE}` : 'none';
  vm.style.transform = tf;
}
function swipeAnimEnd(vm, fn, ms) {
  let done = false;
  const onEnd = (e) => { if (e.target === vm && e.propertyName === 'transform') finish(); };
  const finish = () => { if (done) return; done = true; vm.removeEventListener('transitionend', onEnd); clearTimeout(tmr); fn(); };
  vm.addEventListener('transitionend', onEnd);
  const tmr = setTimeout(finish, ms + 90);
}
function swipeTabIdx() { return ORDER.cat.indexOf(state.tab); }
function bindMarketSwipe() {
  const vm = $('#view-market');
  if (!vm) return;
  const back = (ms) => {
    swipeSet(vm, 'translate3d(0,0,0)', SWIPE_MS);
    swipeAnimEnd(vm, () => { if (!SWIPE.busy) swipeSet(vm, null); }, SWIPE_MS);
  };
  vm.addEventListener('touchstart', (e) => {
    if (SWIPE.busy) return;
    SWIPE.ok = false; SWIPE.axis = null; SWIPE.dx = 0; SWIPE.vx = 0;
    if (e.touches.length !== 1) return;
    if (swipeOverlayOpen() || swipeBlockedTarget(e.target)) return;
    const t = e.touches[0];
    SWIPE.x0 = SWIPE.xLast = t.clientX; SWIPE.y0 = t.clientY;
    SWIPE.t0 = SWIPE.tLast = performance.now();
    SWIPE.ok = true;
  }, { passive: true });

  vm.addEventListener('touchmove', (e) => {
    if (!SWIPE.ok) return;
    if (e.touches.length !== 1) { SWIPE.ok = false; swipeSet(vm, null); return; }
    const t = e.touches[0];
    const dx = t.clientX - SWIPE.x0, dy = t.clientY - SWIPE.y0;
    if (SWIPE.axis === null) {
      if (Math.abs(dx) < 6 && Math.abs(dy) < 6) return;
      if (Math.abs(dx) > Math.abs(dy) * 1.35) { SWIPE.axis = 'x'; swipeSet(vm, 'translate3d(0,0,0)', 0); }
      else { SWIPE.axis = 'y'; SWIPE.ok = false; return; }
    }
    if (SWIPE.axis !== 'x') return;
    if (e.cancelable) e.preventDefault();
    const i = swipeTabIdx();
    const edge = (dx > 0 && i <= 0) || (dx < 0 && i === ORDER.cat.length - 1);
    SWIPE.dx = edge ? dx * 0.28 : dx;
    const now = performance.now();
    const dt = now - SWIPE.tLast;
    if (dt > 12) { SWIPE.vx = (t.clientX - SWIPE.xLast) / dt; SWIPE.xLast = t.clientX; SWIPE.tLast = now; }
    swipeSet(vm, `translate3d(${SWIPE.dx.toFixed(1)}px,0,0)`, 0);
  }, { passive: false });

  const finish = (e, cancelled) => {
    if (!SWIPE.ok) { if (!SWIPE.busy) swipeSet(vm, null); return; }
    SWIPE.ok = false;
    const t = e.changedTouches && e.changedTouches[0];
    if (SWIPE.axis !== 'x' || !t || cancelled) { back(); return; }
    const rawDx = t.clientX - SWIPE.x0;
    const dy = t.clientY - SWIPE.y0;
    if (Math.abs(rawDx) <= Math.abs(dy) * 1.2) { back(); return; }
    const i = swipeTabIdx();
    const dir = rawDx < 0 ? 1 : -1;
    const target = i + dir;
    const flick = Math.abs(SWIPE.vx) > 0.45 && Math.abs(rawDx) > 24;
    const far = Math.abs(rawDx) >= 65;
    if (!(far || flick) || target < 0 || target >= ORDER.cat.length) { back(); return; }
    SWIPE.busy = true;
    SWIPE.suppressClick = Date.now() + 420;
    const w = vm.clientWidth || 390;
    swipeSet(vm, `translate3d(${dir > 0 ? -w : w}px,0,0)`, SWIPE_MS);
    swipeAnimEnd(vm, () => {
      const cur = swipeTabIdx();
      const next = cur + dir;
      if (next < 0 || next >= ORDER.cat.length) { SWIPE.busy = false; swipeSet(vm, null); return; }
      selectTab(ORDER.cat[next]);
      /* 새 탭 내용은 반대쪽에서 들어온다 */
      swipeSet(vm, `translate3d(${dir > 0 ? w : -w}px,0,0)`, 0);
      void vm.offsetWidth;
      swipeSet(vm, 'translate3d(0,0,0)', SWIPE_MS);
      swipeAnimEnd(vm, () => { SWIPE.busy = false; swipeSet(vm, null); }, SWIPE_MS);
    }, SWIPE_MS);
  };
  vm.addEventListener('touchend', (e) => finish(e, false), { passive: true });
  vm.addEventListener('touchcancel', (e) => finish(e, true), { passive: true });
  document.addEventListener('click', (e) => {
    if (Date.now() >= SWIPE.suppressClick) return;
    SWIPE.suppressClick = 0;
    if (e.target && e.target.closest && e.target.closest('#view-market')) { e.preventDefault(); e.stopPropagation(); }
  }, true);
}
function bind() {
  $$('#tabbar button, #pcNav button').forEach(b => b.onclick = () => setNav(b.dataset.nav));
  /* v4.7.0 · 🏠 홈 화면 — 전광판·퀵보드·관심종목 행은 누르면 상세, 섹션 '더보기'는 해당 탭으로 */
  const hMore = (sel, fn) => { const el = $(sel); if (el) el.onclick = fn; };
  const btnCap = (sel, kind) => { const el = $(sel); if (el) el.onclick = (e) => { e.stopPropagation(); doCapture(kind); }; };
  hMore('#hMktMore', () => selectTab('idx'));
  hMore('#hWatchMore', () => selectTab('watch'));
  hMore('#hCalMore', () => setNav('calendar'));
  hMore('#hNewsMore', () => setNav('news'));
  /* v4.7.1 · 화면별 우측 상단 📷 캡처 — 그 화면 전용 리포트를 바로 만든다 */
  btnCap('#capHome', 'home'); btnCap('#capMarket', 'market');
  btnCap('#capCal', 'cal'); btnCap('#capNews', 'news');
  /* v4.12.10 · 🏠 홈 카드 클릭 — 자동 갱신(캘린더·뉴스 재렌더) 중 DOM 이 교체돼도 클릭이 유실되지 않게
     pointerdown 에서 카드 id 를 잡아 두고 pointerup 에서 연다(부모 #view-home 위임 · 이동 14px 초과 시 취소).
     기존 click 위임은 키보드(Esc·Tab+Enter)용 폴백으로 남긴다. */
  const HOME_PTR = { cur: null, openedAt: 0 };
  const homeView = $('#view-home');
  if (homeView) {
    homeView.addEventListener('pointerdown', (e) => {
      const t = e.target;
      const row = t && t.closest ? t.closest('[data-hid]') : null;
      if (!row || !row.dataset.hid) { HOME_PTR.cur = null; return; }
      if (t.closest('[data-hnews],[data-hcal],[data-hlink]')) { HOME_PTR.cur = null; return; }
      HOME_PTR.cur = { id: row.dataset.hid, x: e.clientX, y: e.clientY, t: Date.now() };
    }, true);
    const homePtrUp = (e) => {
      const p = HOME_PTR.cur; HOME_PTR.cur = null;
      if (!p) return;
      if (Date.now() - p.t > 1500) return;
      if (Math.hypot((e.clientX || 0) - p.x, (e.clientY || 0) - p.y) > 14) return;
      if (!itemById(p.id)) return;
      HOME_PTR.openedAt = Date.now();
      if (!(sheetOpen && sheetId === p.id)) openSheet(p.id);
    };
    window.addEventListener('pointerup', homePtrUp, true);
    window.addEventListener('pointercancel', () => { HOME_PTR.cur = null; }, true);
    homeView.addEventListener('click', (e) => {
      if (Date.now() - HOME_PTR.openedAt < 700) return;   /* pointerup 에서 이미 열었다 */
      const t = e.target;
      if (!t || !t.closest) return;
      if (t.closest('.hm-more')) return;
      const link = t.closest('[data-hlink]');
      if (link) { openNewsArticle(link.dataset.hlink); return; }
      const calRow = t.closest('[data-hcal]');
      if (calRow) { openCalModal(calRow.__ev); return; }
      if (t.closest('[data-hnews]')) { setNav('news'); return; }
      const row = t.closest('[data-hid]');
      if (row && row.dataset.hid) openSheet(row.dataset.hid);
    });
  }
  /* v4.12.10 · 시장 목록 행 클릭·순서 이동 — #list 부모 위임(리렌더로 DOM 이 바뀌어도 유실 0) */
  const listHost = $('#list');
  if (listHost) {
    const LIST_PTR = { cur: null, openedAt: 0 };
    const listRowOf = (t) => {
      if (!t || !t.closest) return null;
      const el = t.closest('.row[data-id]');
      if (!el || el.closest('.etfview')) return null;   /* ETF·주식 전용 뷰는 자체 바인딩을 쓴다 */
      return el;
    };
    listHost.addEventListener('pointerdown', (e) => {
      const el = listRowOf(e.target);
      if (!el || el.classList.contains('reordering') || (e.target.closest && e.target.closest('[data-move]'))) { LIST_PTR.cur = null; return; }
      LIST_PTR.cur = { id: el.dataset.id, x: e.clientX, y: e.clientY, t: Date.now() };
    }, true);
    window.addEventListener('pointerup', (e) => {
      const p = LIST_PTR.cur; LIST_PTR.cur = null;
      if (!p) return;
      if (Date.now() - p.t > 1500) return;
      if (Math.hypot((e.clientX || 0) - p.x, (e.clientY || 0) - p.y) > 14) return;
      if (!(state.nav === 'market' || state.nav === 'watch')) return;
      if (!itemById(p.id)) return;
      LIST_PTR.openedAt = Date.now();
      if (!(sheetOpen && sheetId === p.id)) openSheet(p.id);
    }, true);
    window.addEventListener('pointercancel', () => { LIST_PTR.cur = null; }, true);
    listHost.addEventListener('click', (e) => {
      const el = listRowOf(e.target);
      if (!el) return;
      const mb = e.target.closest('[data-move]');
      if (mb) {
        e.preventDefault(); e.stopPropagation();
        if (moveItem(state.tab, el.dataset.id, mb.dataset.move === 'up' ? -1 : 1)) renderList();
        return;
      }
      if (Date.now() - LIST_PTR.openedAt < 700) return;   /* pointerup 에서 이미 열었다 */
      if (el.classList.contains('reordering')) return;
      openSheet(el.dataset.id);
    });
  }
  bindDocs();
  bindContact();     /* v4.11.2 · ✉️ 문의 메일 복사 · 1초 메시지 · 관리자 링크 */
  bindMiniCap();     /* v4.11.6 · 📷 홈 카드 1탭 미니 캡처 (공포·탐욕 · VIX · 매매동향) */
  bindVerTap();      /* v4.11.6 · 🔐 설정 맨 아래 버전 숫자 5번 연속 탭 → #admin 관제센터 */
  bindCapture();
  bindNewsArticle();
  bindHeat();   /* v4.9.2 · 🗺️ 미장 히트맵 모달 · 홈/주식 버튼 연결 */
  bindModalCaps();   /* v4.9.3 · 📷 히트맵·D램 현물가·경제지표·기사 모달 캡처 버튼 연결 */
  const calRefresh = $('#calRefresh');
  if (calRefresh) calRefresh.onclick = () => { CAL.at = 0; loadCalendar(true).then(() => toast(AI_TXT(CAL.err ? '일정을 불러오지 못했어요' : '일정을 새로 불러왔어요'))); };
  const calChips = $('#calChips');
  if (calChips) calChips.onclick = (ev) => {
    const b = ev.target && ev.target.closest ? ev.target.closest('[data-calf]') : null;
    if (!b) return;
    CAL.filter = b.dataset.calf;
    renderCalView();
  };
  /* v4.8.0 · 캘린더 지표 행 → 요약 모달 / v4.8.29 · 달력 날짜 클릭 → 그날 일정 */
  const calBody = $('#calBody');
  if (calBody) {
    const pick = (e) => {
      const row = e.target && e.target.closest ? e.target.closest('[data-cev]') : null;
      if (!row || !row.__ev) return false;
      openCalModal(row.__ev);
      return true;
    };
    calBody.addEventListener('click', (e) => {
      if (pick(e)) return;
      const t = e.target && e.target.closest ? e.target : null;
      if (!t) return;
      const day = t.closest('[data-calday]');
      if (day) { calPickDay(day.dataset.calday); return; }
      if (t.closest('#calPrevM')) { calMonthShift(-1); return; }
      if (t.closest('#calNextM')) { calMonthShift(1); return; }
      if (t.closest('#calToday') || t.closest('#calShowDay')) { calGoToday(); return; }
      if (t.closest('#calShowUpcoming') || t.closest('#calShowUpcoming2')) { const c = calEnsure(); c.sel = null; c.mode = 'upcoming'; renderCalView(); return; }
    });
    calBody.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { if (pick(e)) e.preventDefault(); } });
  }
  const calModalBtn = (sel, fn) => { const el = $(sel); if (el) el.onclick = fn; };
  calModalBtn('#calModalClose', closeCalModal);
  calModalBtn('#calModalOk', closeCalModal);
  calModalBtn('#calBack', closeCalModal);
  calModalBtn('#calModalMore', () => { closeCalModal(); setNav('calendar'); });
  $('#searchBtn').onclick = () => setNav('search');
  $('#newsRefresh') && ($('#newsRefresh').onclick = () => loadNews(true));
  $('#landClose') && ($('#landClose').onclick = exitLandscape);
  $('#portClose') && ($('#portClose').onclick = exitLandscape);
  $('#refreshBtn').onclick = () => {
    Object.values(SRC).forEach(s => { s.next = 0; s.last = 0; });
    sparkFetched.at = 0;
    fast.cnbcNext = 0; fast.cnbcBackoff = 0; fast.naverNext = 0;
    if (!upWS.ws) { upWS.retry = 0; }
    if (!okxWS.ws) { okxWS.retry = 0; }
    if (state.nav === 'news') loadNews(true);
    const b = $('#refreshBtn');
    b.classList.add('spin');
    tick(true).finally(() => setTimeout(() => b.classList.remove('spin'), 600));
    kickCoinRealtime(700);
    kickOkxRealtime(700);
    if (state.settings.refresh !== 0) scheduleTick();   /* 수동 모드 · 카운트다운 재시작 */
    toast('새로고침 중…');
  };
  $('#copyBtn').onclick = async () => {
    const txt = buildShareText();
    if (txt.split('\n').length < 4) { toast('아직 시세를 못 불러왔어요'); return; }
    state.lastShareText = txt;
    const ok = await copyText(txt);
    if (ok) toast('복사했어요! 단톡방에 붙여넣기 하세요 📋');
    else openModal(txt);
  };
  $('#modalClose').onclick = closeModal;
  $('#modalBack').onclick = closeModal;
  $('#modalCopy').onclick = async () => {
    const ok = await copyText($('#modalText').value);
    toast(ok ? '복사했어요!' : '길게 눌러 직접 복사해 주세요');
  };
  $('#backdrop').onclick = closeSheet;

  const input = $('#searchInput');
  input.oninput = (e) => onSearchInput(e.target.value);
  input.onkeydown = (e) => { if (e.key === 'Enter') { e.target.blur(); addSearchHistory(e.target.value); } };
  $('#clearSearch').onclick = () => {
    /* v4.12.10 · 검색어 있으면 지우기 → 비어 있으면 검색 패널 닫기(직전 화면으로) */
    if (input.value) { input.value = ''; onSearchInput(''); input.focus(); return; }
    closeSearch();
  };

  // 시트 드래그 닫기
  const grab = $('#grab');
  let sy = null;
  grab.addEventListener('pointerdown', (e) => { sy = e.clientY; grab.setPointerCapture(e.pointerId); });
  grab.addEventListener('pointermove', (e) => {
    if (sy == null) return;
    const dy = Math.max(0, e.clientY - sy);
    $('#sheet').style.transform = `translateX(-50%) translateY(${dy}px)`;
  });
  grab.addEventListener('pointerup', (e) => {
    if (sy == null) return;
    const dy = Math.max(0, e.clientY - sy);
    $('#sheet').style.transform = '';
    sy = null;
    if (dy > 90) closeSheet();
  });

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      Object.values(SRC).forEach(s => { s.next = 0; s.last = 0; });
      fast.cnbcNext = 0; fast.cnbcBackoff = 0; fast.naverNext = 0;
      upWS.retry = 0; okxWS.retry = 0;
      tick(true);
      kickCoinRealtime(1500);
      kickOkxRealtime(1500);
      scheduleTick();
      if (state.nav === 'news') loadNews();
    } else {
      /* v4.10.5 · 화면을 벗어나면 WebSocket·자동 갱신을 모두 잠시 멈춘다(document.hidden) */
      closeUpbitWS(true);
      closeOkxWS(true);
      stopTick();
    }
    updateStatus();
  });
  window.addEventListener('online', () => {
    state.online = true;
    upWS.retry = 0; okxWS.retry = 0; fast.cnbcNext = 0; fast.cnbcBackoff = 0; fast.naverNext = 0;
    tick(true);
    kickCoinRealtime(1500);
    kickOkxRealtime(1500);
    scheduleTick();
  });
  window.addEventListener('offline', () => { state.online = false; closeUpbitWS(true); closeOkxWS(true); updateStatus(); });
  window.addEventListener('resize', () => { headerHeight(); updateTabsFade(); if (sheetOpen) { syncPcDetail(); syncChartHeight(); drawChart(); } });
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    window.__bip = e;
    updateInstallUI(); installBannerPaint();
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (!$('#capModal').hidden) { closeCapModal(); return; } if ($('#calModal') && !$('#calModal').hidden) { closeCalModal(); return; } if ($('#artModal') && !$('#artModal').hidden) { closeNewsArticle(); return; } if ($('#dramModal') && !$('#dramModal').hidden) { closeDramChart(); return; } if (land.on) { exitLandscape(); return; } if (sheetOpen) closeSheet(); if (!$('#modal').hidden) closeModal(); } });
}

/* ═══════════════════════════════════════════════════════════
   v4.4.0 · 🤖 AI 종합 분석 (0원 · 지금 앱이 가진 데이터만으로 계산)
   ─ 버튼을 누를 때만 실행한다(불필요한 API 호출 없음).
   ─ 4개 항목 × 100점 + 종합 점수(4항목 평균):
       1) 밸류에이션 · 현재가 위치  — PER·PBR·배당수익률·52주 범위(국내는 네이버 통합 지표 1회 조회)
       2) 차트 추세                — 일봉 MA5/20/60 배열·20일선 이격·20일선 기울기
       3) 과열 · 타이밍            — RSI(14)·MACD 히스토그램·볼린저 %B·거래량 변화
       4) 실시간 뉴스 분위기        — 수집된 9개 언론사 기사에서 종목 키워드 매칭 + 호재/악재 키워드
   ─ 없는 지표는 0점으로 깎지 않고 '그 종목에 있는 지표'만으로 평균을 낸다(무엇을 썼는지 화면에 표시).
   ─ 참고용 데이터 분석이며 투자 권유가 아니다. */
const AI = { busy:false, res:null, itemId:null, at:0 };
const AIF = new Map();   // 국내 종목 네이버 통합 지표 캐시(10분) — 같은 종목을 다시 열면 즉시 계산
const AIP = new Map();   // 동일업종 대표 종목 PER·PBR 캐시(30분)
const AI_TXT = (s) => (window.ML ? ML.t(s) : s);

const aiLast = (arr) => { for (let i = (arr ? arr.length : 0) - 1; i >= 0; i--) if (isNum(arr[i])) return arr[i]; return NaN; };
function aiAvg(arr) { const v = (arr || []).filter(isNum); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : NaN; }
const aiClamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

/* 국내 종목 밸류에이션 — 네이버 통합 페이지가 내려주는 PER·PBR·배당·52주·시총·수급·컨센서스 (r.jina.ai 경유 1회)
   + 동일업종 대표 2~3곳의 PER·PBR을 워커(/proxy)로 병렬 조회해 업종 평균 대비 저평가/고평가를 낸다 */
/* 네이버 금액 문자열('3조 5,438억', '826,334') → 원 단위 숫자 */
function korMoney(s) {
  const t = String(s == null ? '' : s).replace(/\s+/g, '');
  if (!t || /N\/A/i.test(t)) return NaN;
  let v = 0, hit = false;
  const grab = (re, mul) => { const m = re.exec(t); if (m) { const n = parseFloat(m[1].replace(/,/g, '')); if (isFinite(n)) { v += n * mul; hit = true; } } };
  grab(/([\d,.]+)조/, 1e12);
  grab(/([\d,.]+)억/, 1e8);
  grab(/([\d,.]+)만/, 1e4);
  if (!hit) { const n = parseFloat(t.replace(/,/g, '')); if (isFinite(n)) return n; }
  return hit ? v : NaN;
}
const aiMean = (arr) => { const v = (arr || []).filter(x => isNum(x) && x > 0); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : NaN; };
/* 네이버 integration 응답 → 지표 객체 */
function aiParseIntegration(j) {
  const map = {};
  for (const t of (j.totalInfos || [])) map[t.code] = t.value;
  const d = {
    per: num(map.per), pbr: num(map.pbr), divy: num(map.dividendYieldRatio),
    w52h: num(map.highPriceOf52Weeks), w52l: num(map.lowPriceOf52Weeks),
    cnsPer: num(map.cnsPer), cnsEps: num(map.cnsEps), eps: num(map.eps), bps: num(map.bps), div: num(map.dividend),
    mcap: korMoney(map.marketValue), fRate: num(map.foreignRate),
    target: NaN, recomm: NaN, cAt: '',
    peers: [], deal: [], avgPer: NaN, avgPbr: NaN, perVs: NaN, pbrVs: NaN, peerN: 0,
  };
  const ci = j.consensusInfo;
  if (ci) { d.target = num(ci.priceTargetMean); d.recomm = num(ci.recommMean); d.cAt = ci.createDate || ''; }
  const dt = Array.isArray(j.dealTrendInfos) ? j.dealTrendInfos : [];
  d.deal = dt.slice(0, 5).map(x => ({
    d: String(x.bizdate || '').slice(0, 8),
    f: num(x.foreignerPureBuyQuant), o: num(x.organPureBuyQuant), r: num(x.foreignerHoldRatio),
  })).filter(x => isNum(x.f) || isNum(x.o));
  return d;
}
/* 연속 순매수/순매도 일수와 합계 — deal 은 최신일이 앞 */
function aiDealStreak(deal, key) {
  const v = (deal || []).map(x => x[key]).filter(isNum);
  if (!v.length || v[0] === 0) return null;
  const neg = v[0] < 0;
  let n = 0, sum = 0;
  for (const x of v) { if (x === 0 || (x < 0) !== neg) break; n++; sum += x; }
  return { n, sum, dir: neg ? 'sell' : 'buy' };
}
/* 동일업종 대표 2~3곳의 PER·PBR — 워커 /proxy 병렬 조회(같은 응답의 industryCompareInfo 종목코드 사용) */
async function aiPeers(j) {
  const arr = (Array.isArray(j.industryCompareInfo) ? j.industryCompareInfo : []).slice(0, 3);
  const jobs = arr.map(async (x) => {
    const code = String(x.itemCode || '');
    if (!code) return null;
    const hit = AIP.get(code);
    if (hit && Date.now() - hit.at < 30 * 60000) return Object.assign({ code, name: x.stockName || code }, hit.data);
    try {
      const r = await cfGetJSON('https://m.stock.naver.com/api/stock/' + code + '/integration', 9000);
      const mp = {};
      for (const t of (r && r.totalInfos) || []) mp[t.code] = t.value;
      const data = { per: num(mp.per), pbr: num(mp.pbr) };
      AIP.set(code, { at: Date.now(), data });
      return Object.assign({ code, name: x.stockName || code }, data);
    } catch (_) { return null; }
  });
  return (await Promise.all(jobs)).filter(Boolean);
}
/* 업종 평균 대비 저평가/고평가 % */
function aiPeerStats(d) {
  const peers = (d.peers || []).filter(p => p && (isNum(p.per) || isNum(p.pbr)));
  d.peerN = peers.length;
  d.avgPer = aiMean(peers.filter(p => isNum(p.per) && p.per > 0).map(p => p.per));
  d.avgPbr = aiMean(peers.filter(p => isNum(p.pbr) && p.pbr > 0).map(p => p.pbr));
  d.perVs = (isNum(d.per) && d.per > 0 && isNum(d.avgPer) && d.avgPer > 0) ? (d.per / d.avgPer - 1) * 100 : NaN;
  d.pbrVs = (isNum(d.pbr) && d.pbr > 0 && isNum(d.avgPbr) && d.avgPbr > 0) ? (d.pbr / d.avgPbr - 1) * 100 : NaN;
  /* v4.12.7 · 업종 평균 괴리가 ±200%를 넘으면 같은 업종으로 보기 어렵다(지주사 vs 제조사 등) → '참고(업종 편차 큼)' */
  d.perExtreme = isNum(d.perVs) && Math.abs(d.perVs) > 200;
  d.pbrExtreme = isNum(d.pbrVs) && Math.abs(d.pbrVs) > 200;
  return d;
}
async function aiFundamentals(it) {
  const q = state.quotes[it.id] || {};
  const out = { per: q.per, pbr: NaN, divy: q.divy, w52h: q.w52h, w52l: q.w52l, src: q.src || '' };
  if (it.src !== 'nstk') return out;
  const hit = AIF.get(it.key);
  if (hit && Date.now() - hit.at < 10 * 60000) return Object.assign(out, hit.data);
  try {
    const txt = await jinaFetch(`https://m.stock.naver.com/api/stock/${it.key}/integration`, 12000);
    const j = parseJsonText(txt, '{"stockEndType"');
    const data = aiParseIntegration(j);
    try { data.peers = await withTimeout(aiPeers(j), 6000, '업종 비교'); } catch (_) { data.peers = []; }
    aiPeerStats(data);
    AIF.set(it.key, { at: Date.now(), data });
    return Object.assign(out, data);
  } catch (_) { return out; }
}

/* ── 1) 밸류에이션 · 현재가 위치 ── */
function aiPerScore(v) {
  if (!isNum(v) || v <= 0) return null;
  if (v <= 8) return 100;
  if (v <= 12) return 88;
  if (v <= 18) return 74;
  if (v <= 25) return 58;
  if (v <= 35) return 42;
  if (v <= 50) return 26;
  return 12;
}
function aiPbrScore(v) {
  if (!isNum(v) || v <= 0) return null;
  if (v <= 1) return 100;
  if (v <= 1.5) return 86;
  if (v <= 2.5) return 70;
  if (v <= 4) return 54;
  if (v <= 6) return 38;
  return 22;
}
function aiDivScore(v) {
  if (!isNum(v)) return null;
  if (v <= 0) return 18;
  if (v < 1) return 34;
  if (v < 2) return 52;
  if (v < 3) return 68;
  if (v < 4) return 84;
  return 96;
}
/* 동일업종 평균 PER 대비 — 마이너스(저평가)일수록 높은 점수 */
function aiPeerScore(vs) {
  if (!isNum(vs)) return null;
  if (vs <= -40) return 100;
  if (vs <= -20) return 88;
  if (vs <= -10) return 78;
  if (vs <= 10) return 62;
  if (vs <= 25) return 44;
  if (vs <= 50) return 28;
  return 14;
}
/* 증권사 평균 목표주가 상승여력 */
function aiUpsideScore(u) {
  if (!isNum(u)) return null;
  if (u >= 40) return 100;
  if (u >= 25) return 90;
  if (u >= 15) return 78;
  if (u >= 5) return 64;
  if (u >= -5) return 48;
  if (u >= -15) return 32;
  return 18;
}
/* 목표주가·수급·업종비교를 한 카드에 묶어 보여준다(있는 지표만) */
function aiFundBlock(it, f) {
  const T = AI_TXT;
  const q = state.quotes[it.id] || {};
  const p = num(q.p);
  const rows = [];
  const money = (v) => fmt(v, v >= 1000 ? 0 : v >= 100 ? 1 : 2) + T('원');
  if (f && f.peerN) {
    const bits = [];
    if (isNum(f.perVs)) bits.push(`${T('업종 평균 PER')} ${fmt(f.avgPer, f.avgPer < 10 ? 2 : 1)}${T('배')} ${T('대비')} <b>${Math.abs(f.perVs).toFixed(0)}% ${f.perVs < 0 ? T('저평가') : T('고평가')}</b>`);
    if (isNum(f.pbrVs)) bits.push(`PBR ${Math.abs(f.pbrVs).toFixed(0)}% ${f.pbrVs < 0 ? T('저평가') : T('고평가')}`);
    if (bits.length) rows.push({ k: T('동일업종'), v: bits.join(' · '), s: (f.peers || []).map(x => x.name).join(' · ') });
  }
  if (isNum(f && f.target) && f.target > 0) {
    const up = isNum(p) && p > 0 ? (f.target / p - 1) * 100 : NaN;
    const bits = [`${T('평균')} ${money(f.target)}`];
    if (isNum(up)) bits.push(`<b class="${dirOf(up)}">${pctText(up)}</b> ${T('괴리')}`);
    if (isNum(f.recomm)) bits.push(`${T('투자의견')} ${f.recomm.toFixed(2)}/5`);
    rows.push({ k: T('목표주가'), v: bits.join(' · '), s: f.cAt ? `${f.cAt} ${T('기준')}` : '' });
  }
  if (f && f.deal && f.deal.length) {
    const fs = aiDealStreak(f.deal, 'f'), os = aiDealStreak(f.deal, 'o');
    const bits = [];
    const say = (lab, x) => {
      if (!x) return;
      bits.push(`${lab} <b class="${x.dir === 'buy' ? 'up' : 'down'}">${x.n}${T('일 연속')} ${x.dir === 'buy' ? T('순매수') : T('순매도')}</b> ${x.sum > 0 ? '+' : ''}${fmt(x.sum, 0)}${T('주')}`);
    };
    say(T('외국인'), fs); say(T('기관'), os);
    if (bits.length) rows.push({ k: T('수급'), v: bits.join(' · '), s: '' });
  }
  const basics = [];
  if (isNum(f && f.cnsPer) && f.cnsPer > 0) basics.push(`${T('추정PER')} ${fmt(f.cnsPer, f.cnsPer < 10 ? 2 : 1)}${T('배')}`);
  if (isNum(f && f.mcap) && f.mcap > 0) {
    const jo = f.mcap / 1e12;
    basics.push(`${T('시총')} ${jo >= 1 ? fmt(jo, jo >= 100 ? 0 : jo >= 10 ? 1 : 2) + T('조') : fmt(f.mcap / 1e8, 0) + T('억')}`);
  }
  if (isNum(f && f.fRate)) basics.push(`${T('외인소진율')} ${f.fRate.toFixed(2)}%`);
  if (basics.length) rows.push({ k: T('기본'), v: basics.join(' · '), s: '' });
  if (!rows.length) return '';
  return `<div class="ai-facts">${rows.map(r =>
    `<div class="ai-fact"><span>${r.k}</span><div>${r.v}${r.s ? `<em>${r.s}</em>` : ''}</div></div>`).join('')}</div>`;
}
function aiValuation(it, f) {
  const q = state.quotes[it.id] || {};
  const p = q.p;
  const parts = [];
  const scores = [];
  let pos52 = NaN;
  if (isNum(p) && isNum(f.w52h) && isNum(f.w52l) && f.w52h > f.w52l) {
    pos52 = aiClamp((p - f.w52l) / (f.w52h - f.w52l), 0, 1);
    const s = Math.round(100 - pos52 * 100);
    scores.push(s);
    parts.push({ k: AI_TXT('52주'), v: Math.round(pos52 * 100) + '%', u: '', s });
  }
  const perS = aiPerScore(f.per);
  if (perS != null) { scores.push(perS); parts.push({ k: 'PER', v: fmt(f.per, f.per < 10 ? 2 : 1), u: '배', s: perS }); }
  const pbrS = aiPbrScore(f.pbr);
  if (pbrS != null) { scores.push(pbrS); parts.push({ k: 'PBR', v: fmt(f.pbr, 2), u: '배', s: pbrS }); }
  const divS = aiDivScore(f.divy);
  if (divS != null) { scores.push(divS); parts.push({ k: AI_TXT('배당'), v: fmt(f.divy, 2) + '%', u: '', s: divS }); }
  /* v4.5.5 · 동일업종 대비 저평가/고평가 — 점수에도 반영
     v4.12.7 · 괴리가 ±200%를 넘으면 비교 자체가 무의미 → 점수에서 빼고 '참고(업종 편차 큼)'만 보여 준다 */
  const peerExt = f.perExtreme || (isNum(f.perVs) && Math.abs(f.perVs) > 200);
  const peerS = peerExt ? null : aiPeerScore(f.perVs);
  if (peerS != null) {
    scores.push(peerS);
    parts.push({ k: AI_TXT('업종PER'), v: (f.perVs > 0 ? '+' : '-' ) + Math.abs(f.perVs).toFixed(0) + '%', u: '', s: peerS });
  }
  /* v4.5.5 · 증권사 평균 목표주가 상승여력 — 점수에도 반영 */
  const upside = (isNum(f.target) && f.target > 0 && isNum(p) && p > 0) ? (f.target / p - 1) * 100 : NaN;
  const upS = aiUpsideScore(upside);
  if (upS != null) {
    scores.push(upS);
    parts.push({ k: AI_TXT('목표가'), v: pctText(upside), u: '', s: upS });
  }
  /* v4.12.7 · 업종 편차가 극단적이면 빨간 숫자(+1367%) 대신 한 줄 참고만 */
  if (peerExt || f.pbrExtreme) parts.push({ k: AI_TXT('업종 비교'), v: AI_TXT('참고(편차 큼)'), u: '', note: true });
  /* 52주·PER 같은 지표가 아예 없는 종목(교차환율 등)은 당일 고저 범위로만 판단한다 */
  let posDay = NaN;
  if (!scores.length && isNum(p) && isNum(q.high) && isNum(q.low) && q.high > q.low) {
    posDay = aiClamp((p - q.low) / (q.high - q.low), 0, 1);
    const s = Math.round(100 - posDay * 100);
    scores.push(s);
    parts.push({ k: AI_TXT('당일'), v: Math.round(posDay * 100) + '%', u: '', s });
  }
  const score = scores.length ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length) : 50;
  /* v4.12.7 · 개별 점수·장문 표(밸류/수급/업종 표)는 덜어내고 지표 값만 한 줄 칩으로 */
  const chips = parts.map(pt =>
    `<span class="mt${pt.note ? ' note' : ''}"><b>${pt.k}</b> ${pt.v}${pt.u ? `<em>${AI_TXT(pt.u)}</em>` : ''}</span>`).join('');
  const tip = chips
    ? `<div class="ai-chips">${chips}</div>`
    : `<p class="ai-tip">${AI_TXT('가용 지표 없음')}</p>`;
  return { score, parts, pos52, posDay, per: f.per, pbr: f.pbr, divy: f.divy, tip,
    w52h: f.w52h, w52l: f.w52l, high: q.high, low: q.low,
    peers: f.peers || [], avgPer: f.avgPer, avgPbr: f.avgPbr, perVs: f.perVs, pbrVs: f.pbrVs, peerN: f.peerN,
    peerExtreme: !!(peerExt || f.pbrExtreme),
    target: f.target, upside, recomm: f.recomm, cAt: f.cAt, cnsPer: f.cnsPer, mcap: f.mcap, fRate: f.fRate,
    deal: f.deal || [], fStreak: aiDealStreak(f.deal || [], 'f'), oStreak: aiDealStreak(f.deal || [], 'o') };
}

/* v4.12.10 · 20일선 기울기 판정 단일 함수 — 모달 팁·핵심 코멘트·리포트 PNG 가 같은 기준(±0.3%)을 쓴다.
   (기존: PNG 요약 줄이 r.trend.slopeBand(없는 필드)를 읽어 항상 '보합'으로 떨어지던 버그) */
const AI_SLOPE_FLAT = 0.3;
function aiSlopeBand(v) { return !isNum(v) ? '' : v > AI_SLOPE_FLAT ? 'up' : v < -AI_SLOPE_FLAT ? 'down' : 'flat'; }
function aiSlopeWord(v) { return ({ up: '상승', flat: '보합', down: '하락' })[aiSlopeBand(v)] || ''; }

/* ── 2) 차트 추세 (일봉) ── */
function aiTrend(it, candles) {
  const closes = (candles || []).map(c => c && c.c).filter(isNum);
  if (closes.length < 21) return { score: 50, word: '', dev: NaN, tip: `<p class="ai-tip">${AI_TXT('차트 데이터 부족')}</p>` };
  const q = state.quotes[it.id] || {};
  const p = isNum(q.p) ? q.p : closes[closes.length - 1];
  const m5 = aiLast(smaOf(closes, 5)), m20 = aiLast(smaOf(closes, 20));
  const m60 = closes.length >= 60 ? aiLast(smaOf(closes, 60)) : NaN;
  let alignS, word;
  if (isNum(m60)) {
    if (m5 > m20 && m20 > m60) { alignS = 45; word = '정배열'; }
    else if (m5 > m20) { alignS = 26; word = '단기 반등'; }
    else if (m20 > m60) { alignS = 18; word = '조정'; }
    else { alignS = 5; word = '역배열'; }
  } else {
    if (m5 > m20) { alignS = 45; word = '정배열'; } else { alignS = 10; word = '역배열'; }
  }
  const dev = (isNum(m20) && m20) ? (p / m20 - 1) * 100 : NaN;
  let devS = 16;
  if (isNum(dev)) {
    if (dev >= 0 && dev < 5) devS = 25;
    else if (dev >= 5 && dev < 12) devS = 18;
    else if (dev >= 12) devS = 10;
    else if (dev >= -3) devS = 18;
    else if (dev >= -8) devS = 10;
    else devS = 4;
  }
  const ma20arr = smaOf(closes, 20);
  const m20prev = closes.length >= 26 ? ma20arr[closes.length - 6] : NaN;
  const slope = (isNum(m20prev) && m20prev && isNum(m20)) ? (m20 / m20prev - 1) * 100 : NaN;
  /* v4.12.7 · 5일·60일선 기울기도 함께 계산 — "모두 우상향" 같은 실제와 다른 문장을 쓰지 않는다 */
  const slOf = (arr, lag = 5) => {
    const a = aiLast(arr), b = arr && arr.length > lag ? arr[arr.length - 1 - lag] : NaN;
    return (isNum(a) && isNum(b) && b) ? (a / b - 1) * 100 : NaN;
  };
  const slope5 = closes.length >= 11 ? slOf(smaOf(closes, 5)) : NaN;
  const slope60 = closes.length >= 66 ? slOf(smaOf(closes, 60)) : NaN;
  let slopeS = 16;
  if (isNum(slope)) slopeS = slope > 1 ? 30 : slope > 0.3 ? 26 : slope > -0.3 ? 16 : slope > -1 ? 8 : 3;
  const score = aiClamp(Math.round(alignS + devS + slopeS), 0, 100);
  const slopeBand = aiSlopeBand(slope);
  const slopeWord = aiSlopeWord(slope);
  /* v4.12.7 · 국내 주식 MA 도 기본 단위(dp=0)로 통일 — 30,502.50 vs 30,503원 불일치 제거 */
  const tip = `<p class="ai-tip"><span>MA5</span> ${isNum(m5) ? aopPrice(it, m5) : '–'} · ` +
    `<span>MA20</span> ${isNum(m20) ? aopPrice(it, m20) : '–'} · ` +
    `${AI_TXT('20일선 이격')} <b class="${dirOf(dev)}">${isNum(dev) ? pctText(dev) : '–'}</b>` +
    `${isNum(slope) ? ` · ${AI_TXT('20일선 기울기')} <b class="${dirOf(slope)}">${pctText(slope)}</b> ${AI_TXT(slopeWord)}` : ''}</p>`;
  return { score, word, m5, m20, m60, dev, slope, slope5, slope60, slopeBand, tip };
}

/* ── 3) 과열 · 타이밍 ── */
function aiHeat(it, candles) {
  const cs = (candles || []).filter(c => c && isNum(c.c));
  if (cs.length < 30) return { score: 50, rsi: NaN, tip: `<p class="ai-tip">${AI_TXT('차트 데이터 부족')}</p>` };
  const closes = cs.map(c => c.c);
  const q = state.quotes[it.id] || {};
  const p = isNum(q.p) ? q.p : closes[closes.length - 1];
  const rsi = aiLast(rsiOf(closes, 14));
  const md = macdOf(closes);
  const hist = aiLast(md.hist), hist1 = md.hist[md.hist.length - 2];
  const bb = bollOf(closes, 20, 2);
  const up = aiLast(bb.up), lo = aiLast(bb.lo);
  const pb = (isNum(up) && isNum(lo) && up > lo) ? (p - lo) / (up - lo) : NaN;
  const vols = cs.map(c => (isNum(c.v) ? c.v : NaN));
  const v5 = aiAvg(vols.slice(-5)), v20 = aiAvg(vols.slice(-25, -5));
  const vr = (isNum(v5) && isNum(v20) && v20 > 0) ? v5 / v20 : NaN;
  const scores = [];
  let rsiW = '';
  if (isNum(rsi)) {
    let s;
    if (rsi < 20) { s = 30; rsiW = '침체'; }
    else if (rsi < 30) { s = 60; rsiW = '약세'; }
    else if (rsi <= 45) { s = 88; rsiW = '안정'; }
    else if (rsi <= 60) { s = 100; rsiW = '중립'; }
    else if (rsi <= 70) { s = 72; rsiW = '상승 지속'; }
    else if (rsi <= 80) { s = 40; rsiW = '과열'; }
    else { s = 16; rsiW = '과열'; }
    scores.push(s);
  }
  let macdW = '';
  if (isNum(hist)) {
    const rise = isNum(hist1) ? hist - hist1 : 0;
    if (hist > 0 && rise >= 0) { scores.push(100); macdW = '양전'; }
    else if (hist > 0) { scores.push(65); macdW = '양전'; }
    else if (rise > 0) { scores.push(55); macdW = '음전'; }
    else { scores.push(20); macdW = '음전'; }
  }
  if (isNum(pb)) scores.push(pb > 1 ? 25 : pb >= 0.8 ? 52 : pb >= 0.2 ? 100 : pb >= 0 ? 62 : 35);
  if (isNum(vr)) scores.push(vr >= 0.8 && vr <= 1.2 ? 70 : vr > 1.2 && vr <= 2.5 ? 100 : vr > 2.5 && vr <= 4 ? 55 : vr > 4 ? 35 : 45);
  const score = scores.length ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length) : 50;
  const tip = `<p class="ai-tip">RSI ${isNum(rsi) ? rsi.toFixed(1) : '–'}` +
    `${rsiW ? ` (${AI_TXT(rsiW)})` : ''} · ${AI_TXT('MACD')} ${macdW ? AI_TXT(macdW) : '–'}` +
    `${isNum(pb) ? ` · ${AI_TXT('볼린저')} ${Math.round(pb * 100)}%` : ''}` +
    `${isNum(vr) ? ` · ${AI_TXT('거래량')} ${vr.toFixed(1)}${AI_TXT('배')}` : ''}</p>`;
  return { score, rsi, rsiW, macdW, pb, vr, tip, hist, hist1, bbUp: up, bbLo: lo };
}

/* ── 4) 실시간 뉴스 분위기 ── */
const AI_POS = /(상승|급등|강세|호조|호실적|신고가|사상 최대|최고가|수주|흑자|개선|반등|순매수|목표가 상향|상향|돌파|성장|수혜|긍정|surge|soar|rally|jump|record high|beat|upgrade|bullish|gains?|rises?|profit|growth|strong)/i;
const AI_NEG = /(하락|급락|약세|부진|악화|적자|손실|우려|리스크|논란|소송|조사|제재|파산|순매도|목표가 하향|하향|경고|둔화|침체|신저가|plunge|crash|slump|drops?|falls?|miss(es)?|downgrade|lawsuit|probe|warning|bearish|risk|loss|weak)/i;
function aiKeywords(it) {
  const words = [];
  const push = (s) => {
    const t = String(s || '').trim();
    if (t.length < 2 || words.includes(t)) return;
    words.push(t);
  };
  push(it.ko);
  if (it.en && it.en !== it.ko) push(it.en);
  if (it.tk && it.tk.length >= 2) push(it.tk);
  for (const a of (it.al || [])) push(a);
  const skip = new Set(['지수', '선물', '주식', '코인', '달러', '환율', '금리', '국제']);
  return words.filter(w => !skip.has(w)).map(w => {
    const esc = w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return /^[A-Za-z0-9./=&\- ]+$/.test(w)
      ? new RegExp(`(^|[^A-Za-z0-9])${esc}([^A-Za-z0-9]|$)`, 'i')
      : new RegExp(esc, 'i');
  });
}
/* 뉴스 합치기 — 종목 전용으로 받아온 기사(extra)를 일반 뉴스보다 앞에 두고, 같은 제목은 한 번만 */
function aiNewsPool(base, extra) {
  const out = [], seen = new Set();
  const key = (t) => String(t || '').replace(/[^0-9a-z가-힣]/gi, '').slice(0, 40);
  for (const n of (extra || []).concat(base || [])) {
    const k = key(n && n.title);
    if (!k || seen.has(k)) continue;
    seen.add(k);
    out.push(n);
  }
  return out;
}
/* Google News RSS(XML) → [{title,desc,link,ts}] */
function rssNewsItems(txt) {
  try {
    const doc = new DOMParser().parseFromString(String(txt || ''), 'application/xml');
    if (doc.querySelector('parsererror')) return [];
    return Array.from(doc.querySelectorAll('item')).slice(0, 20).map(el => ({
      title: newsClean(el.querySelector('title')?.textContent, 120),
      link: (el.querySelector('link')?.textContent || '').trim(),
      desc: newsDesc(el.querySelector('description')?.textContent, 140),
      ts: newsParseDate(el.querySelector('pubDate')?.textContent) || 0,
    })).filter(x => x.title);
  } catch (_) { return []; }
}
/* 종목 전용 실시간 뉴스 — 국내 종목·지수는 네이버 종목뉴스, 그 밖은 Google News RSS.
   AI 종합 분석을 누를 때만 1회 조회하고 3분 동안 재사용한다. */
const AI_NEWS_CACHE = new Map();
const NAVER_NEWS_CODE = { kospi: 'KOSPI', kosdaq: 'KOSDAQ', kospi200: 'KOSPI', kospi200f: 'KOSPI' };
async function aiSymbolNews(it) {
  const hit = AI_NEWS_CACHE.get(it.id);
  if (hit && Date.now() - hit.at < 180000) return hit.items;
  const out = [];
  const code = /^\d{6}$/.test(it.key || '') ? it.key : (NAVER_NEWS_CODE[it.id] || '');
  if (code) {
    try {
      const j = await getJSON(CF_PROXY + '/proxy?url=' + encodeURIComponent(
        `https://m.stock.naver.com/api/news/stock/${code}?pageSize=15`) + '&ct=120', 9000);
      for (const g of (Array.isArray(j) ? j : [])) {
        for (const n of (g && g.items) || []) {
          const t = newsClean(n.titleFull || n.title || '');   // &quot; 같은 엔티티·태그 제거
          if (!t) continue;
          const dt = String(n.datetime || '');
          out.push({
            title: t, link: n.mobileNewsUrl || '', desc: String(n.body || '').slice(0, 140),
            ts: dt.length >= 12 ? msKst(+dt.slice(0, 4), +dt.slice(4, 6), +dt.slice(6, 8), +dt.slice(8, 10), +dt.slice(10, 12)) : 0,
          });
        }
      }
    } catch (_) {}
  }
  if (!out.length) {
    try {
      const q = (it.ko || it.en || '').replace(/\s+/g, ' ').trim();
      if (q) out.push(...rssNewsItems(await cfFetch(
        `https://news.google.com/rss/search?q=${encodeURIComponent(q)}&hl=ko&gl=KR&ceid=KR:ko`, 9000)));
    } catch (_) {}
  }
  const items = out.slice(0, 20);
  AI_NEWS_CACHE.set(it.id, { at: Date.now(), items });
  return items;
}

function aiNews(it, extra) {
  const pool = aiNewsPool(NEWS.items, extra);
  if (!pool.length) {
    return { score: 50, n: 0, pos: 0, neg: 0, word: '중립', tip: `<p class="ai-tip">${AI_TXT('뉴스를 아직 불러오지 못했어요')}</p>`, tops: [] };
  }
  const keys = aiKeywords(it);
  const hits = [];
  for (const n of pool) {
    const inTitle = keys.some(re => re.test(n.title || ''));
    const inDesc = keys.some(re => re.test(n.desc || ''));
    if (inTitle || inDesc) hits.push({ n, rank: inTitle ? 2 : 1 });
  }
  /* 대표 헤드라인은 제목에서 종목이 직접 걸린 기사를 먼저 — 요약에만 스친 기사가 맨 앞에 오지 않게 */
  hits.sort((a, b) => b.rank - a.rank);
  const hitList = hits.map((h) => h.n);
  let pos = 0, neg = 0;
  for (const h of hitList) {
    if (AI_POS.test(h.title || '')) pos += 2; else if (AI_POS.test(h.desc || '')) pos += 1;
    if (AI_NEG.test(h.title || '')) neg += 2; else if (AI_NEG.test(h.desc || '')) neg += 1;
  }
  const n = hitList.length;
  const score = n ? aiClamp(Math.round(50 + 40 * (pos - neg) / Math.max(1, pos + neg) + Math.min(n, 4) * 2.5), 5, 96) : 50;
  const word = !n ? '중립' : pos > neg * 1.2 ? '긍정' : neg > pos * 1.2 ? '부정' : '중립';
  const top = hitList[0];
  /* v4.12.7 · 헤드라인은 이미 따옴표가 있으면 그대로(1겹) — 바깥 따옴표를 겹쳐 감싸던 버그 수정 */
  const topTxt = top ? String(top.title || '').slice(0, 70) : '';
  const tip = n
    ? `<p class="ai-tip">${AI_TXT('관련 기사')} <b>${n}</b> · ${AI_TXT('호재')} ${pos} · ${AI_TXT('악재')} ${neg}` +
      `${topTxt ? ` — <span class="n-title">${AOP_ESC(aiHeadline(topTxt, aiOpLang()))}</span>` : ''}</p>`
    : `<p class="ai-tip">${AI_TXT('최근 직접 기사 없음')} — ${AI_TXT('중립 50점')}</p>`;
  return { score, n, pos, neg, word, tip, top: top ? top.title : '', tops: hitList.slice(0, 3).map(h => String(h.title || '')) };
}

/* ═══════════════════════════════════════════════════════════
   v4.5.1 · 💡 AI 종합 분석 의견 · 핵심 지표 요약 그리드
   ─ 추가 요청 0건: AI.res 에 이미 계산된 실제 수치만 재료로 쓴다.
   ─ 문장은 언어별 템플릿으로 직접 만든다(ko/en/zh/ja).
     화면 번역기를 거치지 않아 숫자·조사가 섞인 문장도 4개 언어에서 자연스럽다.
   ═══════════════════════════════════════════════════════════ */
function aiOpLang() { try { return (window.ML && ML.lang && ML.lang()) || 'ko'; } catch (_) { return 'ko'; } }
const AOP_B = (x) => `<b>${x}</b>`;
const AOP_ESC = (s) => String(s).replace(/[&<>"]/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[m]));
const aopSgn = (v) => isNum(v) ? (v > 0 ? '+' : '') + v.toFixed(1) + '%' : '–';
/* 대표 헤드라인 — 70자에서 자르고, 잘렸으면 말줄임표 */
function aopHead(s) {
  const t = String(s || '').trim();
  return t.length > 70 ? t.slice(0, 70).trim() + '…' : t;
}
/* 가격 표기 — 한국어 밖에서는 원(KRW)을 ₩ 로 써서 문장 속에 한글이 섞이지 않게 */
function aopPrice(it, v) {
  if (!isNum(v)) return '–';
  if (it.unit === 'KRW' && aiOpLang() !== 'ko') return '₩' + fmt(v, dpOf(it, v));
  return pricePlain(it, v);
}

function aiOpCtx(r) {
  const it = r.it, q = state.quotes[it.id] || {}, v = r.val || {}, t = r.trend || {}, h = r.heat || {}, n = r.news || {};
  const p = q.p;
  const c = { it, q, r, p };
  c.pct = isNum(q.pc) ? q.pc : NaN;
  c.dir = dirOf(q.pc);
  c.pos52 = isNum(v.pos52) ? Math.round(v.pos52 * 100) : null;
  c.posDay = isNum(v.posDay) ? Math.round(v.posDay * 100) : null;
  c.w52h = isNum(v.w52h) ? v.w52h : NaN;
  c.w52l = isNum(v.w52l) ? v.w52l : NaN;
  c.hi = isNum(q.high) ? q.high : NaN;
  c.lo = isNum(q.low) ? q.low : NaN;
  c.per = isNum(v.per) && v.per > 0 ? v.per : NaN;
  c.pbr = isNum(v.pbr) && v.pbr > 0 ? v.pbr : NaN;
  c.divy = isNum(v.divy) ? v.divy : NaN;
  c.hasFund = isNum(c.per) || isNum(c.pbr) || isNum(c.divy);
  c.dev = isNum(t.dev) ? t.dev : NaN;
  c.slope = isNum(t.slope) ? t.slope : NaN;
  c.slope5 = isNum(t.slope5) ? t.slope5 : NaN;
  c.slope60 = isNum(t.slope60) ? t.slope60 : NaN;
  c.m5 = isNum(t.m5) ? t.m5 : NaN;
  c.m20 = isNum(t.m20) ? t.m20 : NaN;
  c.m60 = isNum(t.m60) ? t.m60 : NaN;
  c.word = t.word || '';
  c.rsi = isNum(h.rsi) ? h.rsi : NaN;
  c.rsiW = h.rsiW || '';
  c.macdW = h.macdW || '';
  c.hist = isNum(h.hist) ? h.hist : NaN;
  c.hist1 = isNum(h.hist1) ? h.hist1 : NaN;
  c.pb = isNum(h.pb) ? h.pb : NaN;
  c.vr = isNum(h.vr) ? h.vr : NaN;
  c.bbUp = isNum(h.bbUp) ? h.bbUp : NaN;
  c.bbLo = isNum(h.bbLo) ? h.bbLo : NaN;
  c.nN = n.n | 0; c.nPos = n.pos | 0; c.nNeg = n.neg | 0; c.nWord = n.word || '중립';
  c.tops = Array.isArray(n.tops) ? n.tops.filter(Boolean) : (n.top ? [n.top] : []);
  c.scores = { val: v.score | 0, trend: t.score | 0, heat: h.score | 0, news: n.score | 0 };
  /* v4.5.5 · 동일업종 비교 · 목표주가 · 수급 (국내 종목만 값이 있다) */
  c.peerN = v.peerN | 0;
  c.avgPer = isNum(v.avgPer) ? v.avgPer : NaN;
  c.avgPbr = isNum(v.avgPbr) ? v.avgPbr : NaN;
  c.perVs = isNum(v.perVs) ? v.perVs : NaN;
  c.pbrVs = isNum(v.pbrVs) ? v.pbrVs : NaN;
  c.peerNames = (v.peers || []).map(x => x.name).filter(Boolean).slice(0, 3).join(' · ');
  c.target = isNum(v.target) ? v.target : NaN;
  c.upside = isNum(v.upside) ? v.upside : NaN;
  c.recomm = isNum(v.recomm) ? v.recomm : NaN;
  c.cnsPer = isNum(v.cnsPer) ? v.cnsPer : NaN;
  c.mcap = isNum(v.mcap) ? v.mcap : NaN;
  c.fRate = isNum(v.fRate) ? v.fRate : NaN;
  c.fs = v.fStreak || null;
  c.os = v.oStreak || null;
  /* 구간·방향 코드 — 문장 템플릿이 언어별로 이 코드를 단어로 바꾼다 */
  c.band52 = c.pos52 == null ? '' : c.pos52 < 25 ? 'low' : c.pos52 < 50 ? 'midLow' : c.pos52 < 75 ? 'midHigh' : 'high';
  c.perBand = !isNum(c.per) ? '' : c.per <= 8 ? 'cheap' : c.per <= 18 ? 'fair' : c.per <= 25 ? 'moderate' : c.per <= 35 ? 'rich' : 'expensive';
  c.pbrBand = !isNum(c.pbr) ? '' : c.pbr <= 1 ? 'deep' : c.pbr <= 2.5 ? 'fair' : c.pbr <= 4 ? 'high' : 'premium';
  c.divBand = !isNum(c.divy) ? '' : c.divy <= 0 ? 'zero' : c.divy < 1 ? 'low' : c.divy < 2 ? 'ok' : c.divy < 3 ? 'good' : c.divy < 4 ? 'high' : 'very';
  c.devBand = !isNum(c.dev) ? '' : c.dev >= 12 ? 'hot' : c.dev >= 5 ? 'high' : c.dev >= 0 ? 'ok' : c.dev >= -3 ? 'dip' : c.dev >= -8 ? 'below' : 'deep';
  c.slopeBand = aiSlopeBand(c.slope);   /* v4.12.10 · 단일 판정 함수 재사용 */
  c.vrBand = !isNum(c.vr) ? '' : c.vr >= 2.5 ? 'hot' : c.vr >= 1.2 ? 'busy' : c.vr >= 0.8 ? 'normal' : 'quiet';
  c.pbBand = !isNum(c.pb) ? '' : c.pb > 1 ? 'over' : c.pb >= 0.8 ? 'nearUp' : c.pb >= 0.2 ? 'mid' : c.pb >= 0 ? 'nearLo' : 'under';
  c.macdUp = isNum(c.hist) && isNum(c.hist1) ? c.hist > c.hist1 : isNum(c.hist) ? c.hist > 0 : false;
  c.macdBand = c.macdW === '양전' ? (c.macdUp ? 'posUp' : 'posDown') : c.macdW === '음전' ? (c.macdUp ? 'negUp' : 'negDown') : '';
  const ts = c.scores.trend, hs = c.scores.heat;
  c.verdict = ts >= 70 && hs >= 60 ? 'strong' : ts >= 60 && hs < 45 ? 'trendOnly' : ts < 45 && hs >= 60 ? 'reboundOnly' : ts < 45 && hs < 45 ? 'weak' : 'neutral';
  c.advice = c.devBand === 'hot' ? 'hot' : c.devBand === 'deep' ? 'deep' : c.pbBand === 'over' ? 'over' : c.pbBand === 'under' ? 'under' : 'mid';
  c.dUp = isNum(c.bbUp) && isNum(p) && p ? (c.bbUp / p - 1) * 100 : NaN;
  c.dLo = isNum(c.bbLo) && isNum(p) && p ? (c.bbLo / p - 1) * 100 : NaN;
  /* 지지·저항 후보 — 현재가 기준 아래/위로 실제로 놓인 선만 고른다 */
  c.below = []; c.above = [];
  const lv = (name, val, gap) => ({ name, val, gap });
  if (isNum(c.m20) && isNum(p)) (c.m20 <= p ? c.below : c.above).push(lv('ma20', c.m20, (c.m20 / p - 1) * 100));
  if (isNum(c.bbLo) && isNum(p)) (c.bbLo <= p ? c.below : c.above).push(lv('bbLo', c.bbLo, (c.bbLo / p - 1) * 100));
  if (isNum(c.bbUp) && isNum(p)) (c.bbUp > p ? c.above : c.below).push(lv('bbUp', c.bbUp, (c.bbUp / p - 1) * 100));
  c.below.sort((a, b) => b.val - a.val); c.above.sort((a, b) => a.val - b.val);
  c.toHi = isNum(c.w52h) && isNum(p) && p ? (c.w52h / p - 1) * 100 : NaN;
  /* 52주 저점까지의 하락 여지 — 저점이 현재가보다 낮으면 음수로(최대 -100%) */
  c.toLo = isNum(c.w52l) && isNum(p) && p ? (c.w52l / p - 1) * 100 : NaN;
  /* v4.12.7 · 2단계 추세선 위치 · 지지/저항(차트 오른쪽 태그와 같은 값) · 업종 편차 극단치 */
  const tech = r.tech || null;
  c.sup = tech && tech.sup && isNum(tech.sup.p) && isNum(p) && p ? { p: tech.sup.p, gap: (tech.sup.p / p - 1) * 100 } : null;
  c.res = tech && tech.res && isNum(tech.res.p) && isNum(p) && p ? { p: tech.res.p, gap: (tech.res.p / p - 1) * 100 } : null;
  c.tl = tech && tech.trendLong ? tech.trendLong : null;
  c.tlDir = c.tl ? c.tl.dir : '';
  c.tlPos = '';
  if (c.tl && isNum(p)) {
    const a = c.tl.hiLast, b = c.tl.loLast;
    if (isNum(a) && isNum(b)) c.tlPos = p > a ? 'above' : p < b ? 'below' : 'inside';
    else if (isNum(a)) c.tlPos = p > a ? 'above' : 'inside';
    else if (isNum(b)) c.tlPos = p < b ? 'below' : 'inside';
  }
  c.peerExtreme = (isNum(c.perVs) && Math.abs(c.perVs) > 200) || (isNum(c.pbrVs) && Math.abs(c.pbrVs) > 200);
  return c;
}

/* ── 한국어 ── */
function aopKo(c) {
  const it = c.it, px = (v) => aopPrice(it, v);
  const s1 = [];
  if (c.pos52 != null) {
    const zone = {
      low: '52주 최저가 부근의 바닥권으로 추가 하락 여지는 상대적으로 좁지만 반등 탄력도 아직 확인되지 않은 자리',
      midLow: '52주 범위 하단~중단에 머물러 아직 추세 전환을 확인하기 이른 자리',
      midHigh: '52주 범위 상단 절반에서 강세를 유지하고 있는 자리',
      high: '52주 최고가 부근의 고점권으로 신고가 기대와 차익 매물 부담이 함께 있는 자리',
    }[c.band52];
    s1.push(`현재가는 52주 최저 ${px(c.w52l)}~최고 ${px(c.w52h)} 범위의 ${AOP_B(c.pos52 + '%')} 지점으로, ${zone}입니다.`);
    if (isNum(c.toHi) && isNum(c.toLo)) s1.push(`52주 고점까지는 ${AOP_B(aopSgn(c.toHi))}의 상승 여력이, 저점까지는 ${AOP_B(pctText(c.toLo))}의 하방 여지가 남아 있습니다.`);
  }
  if (c.hasFund) {
    const bits = [];
    if (isNum(c.per)) bits.push(`PER ${AOP_B(fmt(c.per, c.per < 10 ? 2 : 1) + '배')}(${({
      cheap: '이익 대비 저렴한 구간', fair: '무난한 수준', moderate: '성장 기대가 일부 반영된 수준', rich: '다소 높은 편', expensive: '이익 대비 부담이 큰 고밸류',
    })[c.perBand]})`);
    if (isNum(c.pbr)) bits.push(`PBR ${AOP_B(fmt(c.pbr, 2) + '배')}(${({
      deep: '자산가치 이하로 저평가', fair: '자산가치 대비 무난', high: '자산 대비 다소 높은 편', premium: '자산가치 대비 높은 프리미엄',
    })[c.pbrBand]})`);
    if (isNum(c.divy)) bits.push(`배당수익률 ${AOP_B(fmt(c.divy, 2) + '%')}(${({
      zero: '배당 없음', low: '배당 매력은 크지 않음', ok: '배당을 조금 기대할 수 있는 수준', good: '배당 매력 양호', high: '배당 매력이 높은 편', very: '고배당주로 분류될 만큼 높음',
    })[c.divBand]})`);
    s1.push(`재무 지표는 ${bits.join(', ')}입니다.`);
    const vv = c.scores.val >= 70 ? '매력이 높은 편' : c.scores.val >= 55 ? '무난한 수준' : c.scores.val >= 40 ? '가격 위치는 중립적' : '현재 가격 부담이 큰 편';
    s1.push(`밸류에이션 점수 ${AOP_B(c.scores.val + '점')} 기준으로는 ${vv}입니다.`);
  } else if (c.pos52 != null) {
    s1.push('PER·PBR·배당 같은 재무 지표는 제공되지 않아 52주 가격 위치와 당일 등락만으로 평가했습니다.');
  }
  /* v4.5.5 · 동일업종 대비 · 목표주가 · 수급 */
  if (c.peerN) {
    const bits = [];
    if (isNum(c.perVs)) bits.push(`PER은 업종 평균 ${AOP_B(fmt(c.avgPer, c.avgPer < 10 ? 2 : 1) + '배')} 대비 ${AOP_B(Math.abs(c.perVs).toFixed(0) + '%')} ${c.perVs < 0 ? '낮아 저평가' : '높아 고평가'}`);
    if (isNum(c.pbrVs)) bits.push(`PBR도 ${AOP_B(Math.abs(c.pbrVs).toFixed(0) + '%')} ${c.pbrVs < 0 ? '낮은' : '높은'} 수준`);
    if (bits.length) s1.push(`동일업종 대표 ${AOP_B(c.peerN + '곳')}(${c.peerNames})과 견주면 ${bits.join(', ')}입니다.`);
  }
  if (isNum(c.upside)) {
    s1.push(`증권사 평균 목표주가는 ${AOP_B(px(c.target))}로 현재가 대비 ${AOP_B(pctText(c.upside))} ${c.upside >= 0 ? '상승 여력이' : '괴리가'} 있습니다` +
      `${isNum(c.recomm) ? `(투자의견 ${AOP_B(c.recomm.toFixed(2) + '/5')})` : ''}.`);
  }
  if (c.fs || c.os) {
    const bits = [];
    if (c.fs) bits.push(`외국인 ${c.fs.n}일 연속 ${c.fs.dir === 'buy' ? '순매수' : '순매도'}(${AOP_B((c.fs.sum > 0 ? '+' : '') + fmt(c.fs.sum, 0) + '주')})`);
    if (c.os) bits.push(`기관 ${c.os.n}일 연속 ${c.os.dir === 'buy' ? '순매수' : '순매도'}`);
    s1.push(`수급은 ${bits.join(', ')} 흐름입니다.`);
  }
  if (c.pos52 == null && !c.hasFund) {
    if (c.posDay != null && isNum(c.lo) && isNum(c.hi)) {
      const z = c.posDay < 30 ? '당일 저가 부근에서 반등을 시도하고 있는 자리' : c.posDay < 70 ? '당일 중간대에서 등락하고 있는 자리' : '당일 고가 부근에서 강세를 유지하고 있는 자리';
      s1.push(`PER·PBR 같은 재무 지표가 없는 지수·선물·코인 등이라, 당일 저가 ${px(c.lo)}~고가 ${px(c.hi)} 범위의 ${AOP_B(c.posDay + '%')} 지점에서 움직이며 ${z}입니다.`);
    }
    if (isNum(c.pct)) s1.push(`전일 대비로는 ${AOP_B(pctText(c.pct))} ${c.dir === 'up' ? '상승' : c.dir === 'down' ? '하락' : '보합'} 중입니다.`);
  }
  if (!s1.length) s1.push('현재 이 종목에서 읽을 수 있는 가격 지표가 제한적입니다.');

  const s2 = [];
  if (c.word) s2.push(`일봉 기준 ${({
    '정배열': '5·20·60일 이동평균이 모두 우상향으로 배열된 정배열',
    '단기 반등': '5일선이 20일선을 웃도는 단기 반등 국면',
    '조정': '20일선은 60일선 위를 지키지만 5일선이 눌린 조정 국면',
    '역배열': '단기선이 장기선 아래로 내려앉은 역배열',
  })[c.word] || c.word}입니다.`);
  if (isNum(c.dev)) s2.push(`현재가는 20일선(${px(c.m20)}) 대비 ${AOP_B(pctText(c.dev))} 이격으로, ${({
    hot: '단기 과열을 경계할 만큼 크게 벌어진 상태', high: '추세 대비 다소 높게 벌어져 눌림 여지가 있는 상태', ok: '건강한 범위의 이격을 유지하고 있는 상태',
    dip: '20일선에 바짝 붙어 지지 여부를 시험하는 자리', below: '20일선 아래로 눌려 단기 약세를 보이는 상태', deep: '추세 훼손 우려가 있는 깊은 이격',
  })[c.devBand]}입니다.`);
  if (isNum(c.slope)) s2.push(`20일선 기울기는 최근 5일간 ${AOP_B(pctText(c.slope))}로 ${({ up: '상승', flat: '보합', down: '하락' })[c.slopeBand]} 흐름입니다.`);
  if (isNum(c.rsi)) {
    const rd = { '침체': '극단적 과매도 구간', '약세': '과매도 경계에 가까운 약세 구간', '안정': '과매도권을 막 벗어나 힘을 되찾는 구간', '중립': '과열과 침체 어디에도 치우치지 않은 중립 구간', '상승 지속': '상승 모멘텀이 이어지되 과열 직전의 구간', '과열': '과매수 부담이 커진 과열 구간' }[c.rsiW] || '';
    s2.push(`RSI(14) ${AOP_B(c.rsi.toFixed(1))}${rd ? ' — ' + rd : ''}입니다.`);
  }
  const md = { posUp: 'MACD는 양전(매수 우위) 흐름을 이어가고 있습니다', posDown: 'MACD는 양전이지만 히스토그램이 줄어 탄력이 둔화되고 있습니다', negUp: 'MACD는 음전에서 개선 조짐을 보이고 있습니다', negDown: 'MACD는 음전 상태로 약세 압력이 남아 있습니다' }[c.macdBand];
  if (md) s2.push(md + '.');
  if (isNum(c.pb)) s2.push(`볼린저 밴드 내 위치는 ${AOP_B(Math.round(c.pb * 100) + '%')}(${({ over: '상단 밴드 위로 뚫은 과열권', nearUp: '상단 밴드에 근접', mid: '밴드 중간 영역', nearLo: '하단 밴드에 근접', under: '하단 밴드를 이탈한 과매도권' })[c.pbBand]})입니다.`);
  if (isNum(c.vr)) s2.push(`거래량은 20일 평균 대비 ${AOP_B(c.vr.toFixed(1) + '배')}로 ${({ hot: '거래가 크게 몰린 과열 수준', busy: '평균을 웃도는 활발한 거래', normal: '평소 수준의 거래', quiet: '관심이 식은 한산한 거래' })[c.vrBand]}입니다.`);
  if (!s2.length) s2.push('일봉 데이터가 충분하지 않아 차트 진단은 제한적입니다.');
  else s2.push(`종합하면 ${({ strong: '추세와 모멘텀이 함께 살아 있는 우호적 흐름', trendOnly: '추세는 버티고 있지만 단기 과열·눌림 부담이 겹친 구간', reboundOnly: '추세는 약하지만 단기 반등 모멘텀이 붙은 자리', weak: '추세와 모멘텀이 모두 약해져 방어가 필요한 구간', neutral: '방향성이 뚜렷하지 않은 중립적 흐름' })[c.verdict]}입니다.`);

  const s3 = [];
  {
    const nm = { ma20: '20일선', bbLo: '볼린저 하단', bbUp: '볼린저 상단' };
    const lab = (l) => `${nm[l.name]} ${px(l.val)}(${pctText(l.gap)})`;
    const sup = c.below.map(lab), res = c.above.map(lab);
    if (sup.length && res.length) s3.push(`아래로는 ${sup.join('과 ')}이 지지 후보, 위로는 ${res.join('과 ')}이 저항 후보입니다.`);
    else if (sup.length) s3.push(`아래로는 ${sup.join('과 ')}이 지지 후보입니다.`);
    else if (res.length) s3.push(`위로는 ${res.join('과 ')}이 저항 후보입니다.`);
  }
  s3.push(({ hot: '20일선과의 간격이 크게 벌어져 있어 눌림이 나올 때 20일선 지지 여부를 먼저 확인하는 것이 좋습니다', deep: '20일선 아래 이탈이 깊어 반등 시 20일선 회복 여부가 관건입니다', over: '볼린저 상단을 뚫은 상태라 단기 되돌림 가능성도 함께 열어 두는 것이 좋습니다', under: '볼린저 하단을 이탈한 상태라 과매도 반등이 나오는지 지켜볼 자리입니다', mid: '현재가는 밴드 안쪽에 있어 상·하단 돌파 방향을 지켜보면 됩니다' })[c.advice] + '.');
  if (c.nN > 0) {
    s3.push(`실시간 뉴스에서는 관련 기사 ${AOP_B(c.nN + '건')}에서 호재 신호 ${AOP_B(c.nPos + '건')}, 악재 신호 ${AOP_B(c.nNeg + '건')}이 잡혀 ${AOP_B(c.nWord)} 분위기입니다.` + (c.tops[0] ? ` 대표 헤드라인은 <span class="n-title">“${AOP_ESC(aopHead(c.tops[0]))}”</span>입니다.` : ''));
  } else {
    s3.push('최근 수집된 기사 중 직접 관련 기사가 없어 뉴스 항목은 중립 50점으로 반영됐습니다.');
  }

  const card = [];
  if (c.pos52 != null) {
    const fund = [];
    if (isNum(c.per)) fund.push(`PER ${fmt(c.per, c.per < 10 ? 2 : 1)}배`);
    if (isNum(c.pbr)) fund.push(`PBR ${fmt(c.pbr, 2)}배`);
    if (isNum(c.divy)) fund.push(`배당 ${fmt(c.divy, 2)}%`);
    card.push(`현재가는 52주 범위의 ${c.pos52}% 지점${fund.length ? '으로 ' + fund.join('·') + ' 수준' : ''}입니다.`);
  } else if (c.posDay != null) {
    card.push(`재무 지표가 없는 자산으로, 당일 변동 범위의 ${c.posDay}% 지점에서${isNum(c.pct) ? ' 전일 대비 ' + pctText(c.pct) + (c.dir === 'up' ? ' 상승 중' : c.dir === 'down' ? ' 하락 중' : ' 보합 중') : ' 움직이고'}입니다.`);
  }
  const tBits = [];
  if (c.word) tBits.push(`일봉은 ${c.word}`);
  if (isNum(c.rsi)) tBits.push(`RSI ${c.rsi.toFixed(1)}${c.rsiW ? '(' + c.rsiW + ')' : ''}`);
  if (c.macdW) tBits.push(`MACD ${c.macdW}`);
  if (isNum(c.dev)) tBits.push(`20일선 대비 ${pctText(c.dev)}`);
  card.push(`${tBits.length ? tBits.join(', ') + '로 ' : ''}${({ strong: '추세와 모멘텀이 함께 살아 있는 흐름', trendOnly: '추세는 버티지만 단기 과열 부담이 겹친 구간', reboundOnly: '추세는 약하나 단기 반등 모멘텀이 붙은 자리', weak: '추세와 모멘텀이 모두 약해 방어가 필요한 구간', neutral: '방향성이 뚜렷하지 않은 중립 흐름' })[c.verdict]}입니다.`);
  const cBits = [];
  const nmK = { ma20: '20일선', bbLo: '볼린저 하단', bbUp: '볼린저 상단' };
  const labK = (l) => `${nmK[l.name]} ${px(l.val)}(${pctText(l.gap)})`;
  if (c.below.length) cBits.push(`${c.below.map(labK).join('·')}이 지지`);
  if (c.above.length) cBits.push(`${c.above.map(labK).join('·')}이 저항`);
  card.push(`${cBits.length ? cBits.join(', ') + '이며, ' : ''}뉴스는 ${c.nN ? `관련 기사 ${c.nN}건 ${c.nWord}` : '직접 관련 기사 없음(중립)'}입니다.`);
  return { s1: s1.join(' '), s2: s2.join(' '), s3: s3.join(' '), card };
}

/* ── English ── */
function aopEn(c) {
  const it = c.it, px = (v) => aopPrice(it, v);
  const s1 = [];
  if (c.pos52 != null) {
    const zone = {
      low: 'near the bottom of the 52-week range, where downside room is narrower but a rebound is not yet confirmed',
      midLow: 'in the lower-to-middle part of the 52-week range, still early to call a trend reversal',
      midHigh: 'in the upper half of the 52-week range, holding on to its strength',
      high: 'near the 52-week high, where breakout hope and profit-taking pressure sit side by side',
    }[c.band52];
    s1.push(`At ${AOP_B(c.pos52 + '%')} of its 52-week range (${px(c.w52l)}–${px(c.w52h)}), the price is ${zone}.`);
    if (isNum(c.toHi) && isNum(c.toLo)) s1.push(`That leaves ${AOP_B(aopSgn(c.toHi))} to the high and ${AOP_B(pctText(c.toLo))} to the low.`);
  }
  if (c.hasFund) {
    const bits = [];
    if (isNum(c.per)) bits.push(`PER ${AOP_B(fmt(c.per, c.per < 10 ? 2 : 1) + 'x')} (${({ cheap: 'cheap versus earnings', fair: 'a reasonable level', moderate: 'partly pricing in growth', rich: 'on the high side', expensive: 'demanding versus earnings' })[c.perBand]})`);
    if (isNum(c.pbr)) bits.push(`PBR ${AOP_B(fmt(c.pbr, 2) + 'x')} (${({ deep: 'below book value', fair: 'reasonable versus book value', high: 'a bit rich versus assets', premium: 'a rich premium to book value' })[c.pbrBand]})`);
    if (isNum(c.divy)) bits.push(`a dividend yield of ${AOP_B(fmt(c.divy, 2) + '%')} (${({ zero: 'no dividend', low: 'a modest yield', ok: 'a small but visible yield', good: 'a solid yield', high: 'an attractive yield', very: 'a high-yield level' })[c.divBand]})`);
    s1.push(`On valuation: ${bits.join(', ')}.`);
    const vv = c.scores.val >= 70 ? 'valuation appeal is strong' : c.scores.val >= 55 ? 'valuation is reasonable' : c.scores.val >= 40 ? 'the price position is neutral' : 'the price looks stretched';
    s1.push(`With a valuation score of ${AOP_B(c.scores.val)}, ${vv}.`);
  } else if (c.pos52 != null) {
    s1.push('No PER, PBR or dividend data is available, so the reading relies on the 52-week position and today’s move alone.');
  }
  if (c.peerN) {
    const bits = [];
    if (isNum(c.perVs)) bits.push(`its PER is ${AOP_B(Math.abs(c.perVs).toFixed(0) + '%')} ${c.perVs < 0 ? 'below' : 'above'} the peer average of ${AOP_B(fmt(c.avgPer, c.avgPer < 10 ? 2 : 1) + 'x')}`);
    if (isNum(c.pbrVs)) bits.push(`PBR is ${AOP_B((c.pbrVs > 0 ? '+' : '') + c.pbrVs.toFixed(0) + '%')} versus peers`);
    if (bits.length) s1.push(`Against ${AOP_B(c.peerN + ' industry peers')} (${c.peerNames}), ${bits.join(' and ')}.`);
  }
  if (isNum(c.upside)) {
    s1.push(`The average analyst target is ${AOP_B(px(c.target))}, ${AOP_B(pctText(c.upside))} ${c.upside >= 0 ? 'above' : 'below'} the current price` +
      `${isNum(c.recomm) ? ` (consensus ${AOP_B(c.recomm.toFixed(2) + '/5')})` : ''}.`);
  }
  if (c.fs || c.os) {
    const bits = [];
    if (c.fs) bits.push(`foreigners ${c.fs.n} sessions of net ${c.fs.dir === 'buy' ? 'buying' : 'selling'} (${AOP_B((c.fs.sum > 0 ? '+' : '') + fmt(c.fs.sum, 0))} shares)`);
    if (c.os) bits.push(`institutions ${c.os.n} sessions of net ${c.os.dir === 'buy' ? 'buying' : 'selling'}`);
    s1.push(`On flows: ${bits.join(', ')}.`);
  }
  if (c.pos52 == null && !c.hasFund) {
    if (c.posDay != null && isNum(c.lo) && isNum(c.hi)) {
      const z = c.posDay < 30 ? 'near the day’s low, trying to bounce' : c.posDay < 70 ? 'in the middle of the day’s range' : 'near the day’s high, holding its strength';
      s1.push(`With no financial metrics such as PER or PBR (an index, futures or crypto asset), it trades at ${AOP_B(c.posDay + '%')} of today’s ${px(c.lo)}–${px(c.hi)} range — ${z}.`);
    }
    if (isNum(c.pct)) s1.push(`It is ${c.dir === 'up' ? 'up ' : c.dir === 'down' ? 'down ' : 'flat, '}${AOP_B(pctText(c.pct))} from the previous close.`);
  }
  if (!s1.length) s1.push('Price metrics available for this symbol are limited.');

  const s2 = [];
  if (c.word) s2.push(`On the daily chart, ${({
    '정배열': 'the 5-, 20- and 60-day moving averages are stacked upward in a bullish alignment',
    '단기 반등': 'the 5-day average has crossed above the 20-day in a short-term rebound',
    '조정': 'the 20-day holds above the 60-day while the 5-day is capped in a pullback',
    '역배열': 'the short-term averages have slipped below the long-term ones in a bearish alignment',
  })[c.word] || c.word}.`);
  if (isNum(c.dev)) s2.push(`The price is ${AOP_B(pctText(c.dev))} versus the 20-day average (${px(c.m20)}) — ${({
    hot: 'stretched far enough to warrant overheating caution', high: 'a bit extended, leaving room for a pullback', ok: 'a healthy gap above the 20-day line',
    dip: 'hugging the 20-day line and testing whether it holds', below: 'pressed below the 20-day line in short-term weakness', deep: 'a deep gap below the 20-day line that raises trend-damage concerns',
  })[c.devBand]}.`);
  if (isNum(c.slope)) s2.push(`The 20-day slope over the last five sessions is ${AOP_B(pctText(c.slope))} (${({ up: 'rising', flat: 'flat', down: 'falling' })[c.slopeBand]}).`);
  if (isNum(c.rsi)) {
    const rd = { '침체': 'deeply oversold', '약세': 'weak and close to oversold', '안정': 'just above oversold, regaining its footing', '중립': 'neutral, neither overheated nor depressed', '상승 지속': 'carrying upward momentum just short of overbought', '과열': 'in overheated territory with growing overbought pressure' }[c.rsiW] || '';
    s2.push(`RSI(14) at ${AOP_B(c.rsi.toFixed(1))} is ${rd || 'neutral'}.`);
  }
  const md = { posUp: 'MACD is positive (bullish) and still rising', posDown: 'MACD is positive but its histogram is shrinking, so momentum is fading', negUp: 'MACD is negative but showing signs of improvement', negDown: 'MACD is negative, with bearish pressure still in place' }[c.macdBand];
  if (md) s2.push(md + '.');
  if (isNum(c.pb)) s2.push(`Bollinger %B is ${AOP_B(Math.round(c.pb * 100) + '%')} (${({ over: 'above the upper band — overheated', nearUp: 'near the upper band', mid: 'in the middle of the bands', nearLo: 'near the lower band', under: 'below the lower band — oversold' })[c.pbBand]}).`);
  if (isNum(c.vr)) s2.push(`Volume is ${AOP_B(c.vr.toFixed(1) + 'x')} the 20-day average (${({ hot: 'heavy, crowded trading', busy: 'busier than average', normal: 'around normal', quiet: 'quiet, with fading interest' })[c.vrBand]}).`);
  if (!s2.length) s2.push('Not enough daily data for a meaningful chart read.');
  else s2.push(`In sum, ${({ strong: 'trend and momentum are both supportive', trendOnly: 'the trend is holding but short-term overheating and pullback risk are stacking up', reboundOnly: 'the trend is weak, but a short-term rebound is gathering momentum', weak: 'both trend and momentum have weakened, so defense is warranted', neutral: 'direction is not yet clear — a neutral setup' })[c.verdict]}.`);

  const s3 = [];
  {
    const nm = { ma20: 'the 20-day average', bbLo: 'the lower Bollinger band', bbUp: 'the upper Bollinger band' };
    const lab = (l) => `${nm[l.name]} ${px(l.val)} (${pctText(l.gap)})`;
    const sup = c.below.map(lab), res = c.above.map(lab);
    if (sup.length && res.length) s3.push(`Support sits at ${sup.join(' and ')}; resistance at ${res.join(' and ')}.`);
    else if (sup.length) s3.push(`Support sits at ${sup.join(' and ')}.`);
    else if (res.length) s3.push(`Resistance sits at ${res.join(' and ')}.`);
  }
  s3.push(({ hot: 'The gap above the 20-day average is wide, so on any pullback check first whether the 20-day holds', deep: 'The break below the 20-day average is deep, so whether it is reclaimed on a bounce is the key test', over: 'With the price above the upper band, keep the possibility of a short-term pullback in mind', under: 'With the price below the lower band, watch for an oversold bounce', mid: 'The price sits inside the bands — watch which band it breaks' })[c.advice] + '.');
  if (c.nN > 0) {
    s3.push(`Live news: ${AOP_B(c.nN + (c.nN === 1 ? ' related article' : ' related articles'))} with ${AOP_B(c.nPos)} positive and ${AOP_B(c.nNeg)} negative signals, a ${AOP_B(({ '긍정': 'positive', '부정': 'negative', '중립': 'neutral' })[c.nWord] || 'neutral')} tone.` + (c.tops[0] ? ` Top headline: <span class="n-title">“${AOP_ESC(aopHead(c.tops[0]))}”</span>.` : ''));
  } else {
    s3.push('No directly related article was found in the latest news feed, so the news item stays at a neutral 50.');
  }

  const card = [];
  if (c.pos52 != null) {
    const fund = [];
    if (isNum(c.per)) fund.push(`PER ${fmt(c.per, c.per < 10 ? 2 : 1)}x`);
    if (isNum(c.pbr)) fund.push(`PBR ${fmt(c.pbr, 2)}x`);
    if (isNum(c.divy)) fund.push(`yield ${fmt(c.divy, 2)}%`);
    card.push(`The price sits at ${c.pos52}% of its 52-week range${fund.length ? ' (' + fund.join(', ') + ')' : ''}.`);
  } else if (c.posDay != null) {
    card.push(`With no financial metrics, it trades at ${c.posDay}% of today’s range${isNum(c.pct) ?`, ${pctText(c.pct)} ${c.dir === 'up' ? 'higher' : c.dir === 'down' ? 'lower' : 'flat'} on the day` : ''}.`);
  }
  const tBits = [];
  if (c.word) tBits.push(`daily ${({ '정배열': 'bullish alignment', '단기 반등': 'short-term rebound', '조정': 'pullback', '역배열': 'bearish alignment' })[c.word] || c.word}`);
  if (isNum(c.rsi)) tBits.push(`RSI ${c.rsi.toFixed(1)}${c.rsiW ? ' (' + ({ '침체': 'sluggish', '약세': 'weak', '안정': 'steady', '중립': 'neutral', '상승 지속': 'still rising', '과열': 'overheated' })[c.rsiW] + ')' : ''}`);
  if (c.macdW) tBits.push(`MACD ${c.macdW === '양전' ? 'positive' : 'negative'}`);
  if (isNum(c.dev)) tBits.push(`${pctText(c.dev)} vs the 20-day`);
  if (tBits.length) tBits[0] = tBits[0].charAt(0).toUpperCase() + tBits[0].slice(1);
  card.push(`${tBits.length ? tBits.join(', ') + ' — ' : ''}${({ strong: 'trend and momentum are both supportive', trendOnly: 'the trend is holding but short-term overheating is stacking up', reboundOnly: 'the trend is weak but a short-term rebound is gathering momentum', weak: 'both trend and momentum have weakened and defense is warranted', neutral: 'direction is not yet clear' })[c.verdict]}.`);
  const nmE = { ma20: 'the 20-day average', bbLo: 'the lower band', bbUp: 'the upper band' };
  const labE = (l) => `${nmE[l.name]} ${px(l.val)} (${pctText(l.gap)})`;
  const cBits = [];
  if (c.below.length) cBits.push(`${c.below.map(labE).join(' and ')} as support`);
  if (c.above.length) cBits.push(`${c.above.map(labE).join(' and ')} as resistance`);
  const newsTxt = c.nN ? `${c.nN} related ${c.nN === 1 ? 'article' : 'articles'} (${({ '긍정': 'positive', '부정': 'negative', '중립': 'neutral' })[c.nWord] || 'neutral'})` : 'neutral, with no direct article';
  card.push(`${cBits.length ? 'Watch ' + cBits.join(', and ') + '; ' : ''}news has ${newsTxt}.`);
  return { s1: s1.join(' '), s2: s2.join(' '), s3: s3.join(' '), card };
}

/* ── 中文 ── */
function aopZh(c) {
  const it = c.it, px = (v) => aopPrice(it, v);
  const s1 = [];
  if (c.pos52 != null) {
    const zone = {
      low: '处于52周低点附近的底部区域，进一步下行空间相对有限，但反弹力度尚未确认',
      midLow: '位于52周区间下半部，目前判断趋势反转仍为时尚早',
      midHigh: '位于52周区间上半部，仍保持强势',
      high: '接近52周高点，既有创新高的期待，也面临获利了结压力',
    }[c.band52];
    s1.push(`现价位于52周最低 ${px(c.w52l)}～最高 ${px(c.w52h)} 区间的 ${AOP_B(c.pos52 + '%')} 位置，${zone}。`);
    if (isNum(c.toHi) && isNum(c.toLo)) s1.push(`距高点还有 ${AOP_B(aopSgn(c.toHi))}，距低点还有 ${AOP_B(pctText(c.toLo))} 的空间。`);
  }
  if (c.hasFund) {
    const bits = [];
    if (isNum(c.per)) bits.push(`PER ${AOP_B(fmt(c.per, c.per < 10 ? 2 : 1) + '倍')}（${({ cheap: '相对盈利偏低', fair: '水平适中', moderate: '已部分反映增长预期', rich: '略偏高', expensive: '相对盈利偏高' })[c.perBand]}）`);
    if (isNum(c.pbr)) bits.push(`PBR ${AOP_B(fmt(c.pbr, 2) + '倍')}（${({ deep: '低于净资产，估值偏低', fair: '相对净资产适中', high: '相对净资产略高', premium: '相对净资产溢价较高' })[c.pbrBand]}）`);
    if (isNum(c.divy)) bits.push(`股息率 ${AOP_B(fmt(c.divy, 2) + '%')}（${({ zero: '无股息', low: '股息吸引力有限', ok: '有一定股息', good: '股息吸引力尚可', high: '股息率较高', very: '属于高股息水平' })[c.divBand]}）`);
    s1.push(`估值指标方面，${bits.join('，')}。`);
    const vv = c.scores.val >= 70 ? '估值吸引力较高' : c.scores.val >= 55 ? '估值水平尚可' : c.scores.val >= 40 ? '价格位置偏中性' : '当前价格偏高';
    s1.push(`以估值得分 ${AOP_B(c.scores.val + '分')} 来看，${vv}。`);
  } else if (c.pos52 != null) {
    s1.push('暂无PER、PBR、股息等财务数据，仅以52周价格位置和当日涨跌进行评估。');
  }
  if (c.peerN) {
    const bits = [];
    if (isNum(c.perVs)) bits.push(`PER较同业均值 ${AOP_B(fmt(c.avgPer, c.avgPer < 10 ? 2 : 1) + '倍')} ${c.perVs < 0 ? '低 ' : '高 '}${AOP_B(Math.abs(c.perVs).toFixed(0) + '%')}（${c.perVs < 0 ? '低估' : '高估'}）`);
    if (isNum(c.pbrVs)) bits.push(`PBR为 ${AOP_B((c.pbrVs > 0 ? '+' : '') + c.pbrVs.toFixed(0) + '%')} 的水平`);
    if (bits.length) s1.push(`与同业 ${AOP_B(c.peerN + '家')}（${c.peerNames}）相比，${bits.join('，')}。`);
  }
  if (isNum(c.upside)) {
    s1.push(`券商平均目标价为 ${AOP_B(px(c.target))}，较现价 ${AOP_B(pctText(c.upside))}` + `${isNum(c.recomm) ? `（投资意见 ${AOP_B(c.recomm.toFixed(2) + '/5')}）` : ''}。`);
  }
  if (c.fs || c.os) {
    const bits = [];
    if (c.fs) bits.push(`外资连续 ${c.fs.n} 日净${c.fs.dir === 'buy' ? '买入' : '卖出'}（${AOP_B((c.fs.sum > 0 ? '+' : '') + fmt(c.fs.sum, 0) + '股')}）`);
    if (c.os) bits.push(`机构连续 ${c.os.n} 日净${c.os.dir === 'buy' ? '买入' : '卖出'}`);
    s1.push(`资金流向方面，${bits.join('，')}。`);
  }
  if (c.pos52 == null && !c.hasFund) {
    if (c.posDay != null && isNum(c.lo) && isNum(c.hi)) {
      const z = c.posDay < 30 ? '处于当日低点附近，正在尝试反弹' : c.posDay < 70 ? '在当日区间中部震荡' : '处于当日高点附近，保持强势';
      s1.push(`该资产没有PER、PBR等财务指标（指数、期货或加密货币等），现价位于当日最低 ${px(c.lo)}～最高 ${px(c.hi)} 区间的 ${AOP_B(c.posDay + '%')} 位置，${z}。`);
    }
    if (isNum(c.pct)) s1.push(`较前收盘${AOP_B(pctText(c.pct))}，${c.dir === 'up' ? '上涨' : c.dir === 'down' ? '下跌' : '持平'}。`);
  }
  if (!s1.length) s1.push('该标的目前可读取的价格指标较为有限。');

  const s2 = [];
  if (c.word) s2.push(`日线级别上，${({
    '정배열': '5日、20日、60日均线呈多头排列且整体向上',
    '단기 반등': '5日线站上20日线的短期反弹格局',
    '조정': '20日线仍在60日线上方，但5日线受压的调整格局',
    '역배열': '短期均线跌破长期均线的空头排列',
  })[c.word] || c.word}。`);
  if (isNum(c.dev)) s2.push(`现价较20日均线（${px(c.m20)}）${AOP_B(pctText(c.dev))}，${({
    hot: '偏离过大，需警惕短线过热', high: '偏离略高，存在回调空间', ok: '偏离处于健康范围',
    dip: '紧贴20日线，正在测试支撑', below: '位于20日线下方，短线偏弱', deep: '偏离较深，趋势受损风险上升',
  })[c.devBand]}。`);
  if (isNum(c.slope)) s2.push(`20日均线近5个交易日斜率 ${AOP_B(pctText(c.slope))}，呈${({ up: '上升', flat: '走平', down: '下降' })[c.slopeBand]}态势。`);
  if (isNum(c.rsi)) {
    const rd = { '침체': '处于极度超卖区', '약세': '偏弱并接近超卖', '안정': '刚脱离超卖、正在恢复的区间', '중립': '不偏热也不过冷的中性区间', '상승 지속': '上行动能延续、接近超买', '과열': '超买压力上升的过热区间' }[c.rsiW] || '';
    s2.push(`RSI(14) 为 ${AOP_B(c.rsi.toFixed(1))}${rd ? '，' + rd : ''}。`);
  }
  const md = { posUp: 'MACD转正（多头占优）且动能仍在增强', posDown: 'MACD虽为正值但柱状线缩短，动能放缓', negUp: 'MACD仍为负值但出现改善迹象', negDown: 'MACD仍为负值，空头压力尚未解除' }[c.macdBand];
  if (md) s2.push(md + '。');
  if (isNum(c.pb)) s2.push(`布林带位置 ${AOP_B(Math.round(c.pb * 100) + '%')}（${({ over: '突破上轨的过热区', nearUp: '接近上轨', mid: '位于轨道中部', nearLo: '接近下轨', under: '跌破下轨的超卖区' })[c.pbBand]}）。`);
  if (isNum(c.vr)) s2.push(`成交量为20日均量的 ${AOP_B(c.vr.toFixed(1) + '倍')}，${({ hot: '成交量明显放大', busy: '高于均量的活跃交易', normal: '与平时相当', quiet: '交易清淡' })[c.vrBand]}。`);
  if (!s2.length) s2.push('日线数据不足，图表诊断较为有限。');
  else s2.push(`综合判断，${({ strong: '趋势与动能同时向好', trendOnly: '趋势尚能维持，但短线过热与回调压力叠加', reboundOnly: '趋势偏弱，但短线反弹动能正在积聚', weak: '趋势与动能均走弱，需要保持防守', neutral: '方向尚不明朗，属中性走势' })[c.verdict]}。`);

  const s3 = [];
  {
    const nm = { ma20: '20日均线', bbLo: '布林下轨', bbUp: '布林上轨' };
    const lab = (l) => `${nm[l.name]} ${px(l.val)}（${pctText(l.gap)}）`;
    const sup = c.below.map(lab), res = c.above.map(lab);
    if (sup.length && res.length) s3.push(`下方 ${sup.join('、')} 可视为支撑参考，上方 ${res.join('、')} 可视为阻力参考。`);
    else if (sup.length) s3.push(`下方 ${sup.join('、')} 可视为支撑参考。`);
    else if (res.length) s3.push(`上方 ${res.join('、')} 可视为阻力参考。`);
  }
  s3.push(({ hot: '与20日线差距较大，出现回调时先看20日线能否守住', deep: '跌破20日线幅度较深，反弹时能否收复20日线是关键', over: '已突破布林上轨，也需留意短线回落的可能', under: '已跌破布林下轨，可关注超卖反弹的契机', mid: '现价位于布林带内部，可关注上下轨的突破方向' })[c.advice] + '。');
  if (c.nN > 0) {
    s3.push(`实时新闻中，相关报道 ${AOP_B(c.nN + '条')}，利好信号 ${AOP_B(c.nPos)}、利空信号 ${AOP_B(c.nNeg)}，整体氛围${AOP_B(({ '긍정': '偏正面', '부정': '偏负面', '중립': '中性' })[c.nWord] || '中性')}。` + (c.tops[0] ? ` 代表标题：<span class="n-title">“${AOP_ESC(aopHead(c.tops[0]))}”</span>。` : ''));
  } else {
    s3.push('最近收集的新闻中没有直接相关的报道，新闻项按中性50分计入。');
  }

  const card = [];
  if (c.pos52 != null) {
    const fund = [];
    if (isNum(c.per)) fund.push(`PER ${fmt(c.per, c.per < 10 ? 2 : 1)}倍`);
    if (isNum(c.pbr)) fund.push(`PBR ${fmt(c.pbr, 2)}倍`);
    if (isNum(c.divy)) fund.push(`股息 ${fmt(c.divy, 2)}%`);
    card.push(`现价位于52周区间的 ${c.pos52}% 位置${fund.length ? '（' + fund.join('、') + '）' : ''}。`);
  } else if (c.posDay != null) {
    card.push(`该资产没有财务指标，现价位于当日区间的 ${c.posDay}% 位置${isNum(c.pct) ? `，较前收盘${pctText(c.pct)}${c.dir === 'up' ? '上涨' : c.dir === 'down' ? '下跌' : '持平'}` : ''}。`);
  }
  const tBits = [];
  if (c.word) tBits.push(`日线${({ '정배열': '多头排列', '단기 반등': '短期反弹', '조정': '调整', '역배열': '空头排列' })[c.word] || c.word}`);
  if (isNum(c.rsi)) tBits.push(`RSI ${c.rsi.toFixed(1)}${c.rsiW ? '（' + ({ '침체': '低迷', '약세': '弱势', '안정': '稳定', '중립': '中性', '상승 지속': '涨势延续', '과열': '过热' })[c.rsiW] + '）' : ''}`);
  if (c.macdW) tBits.push(`MACD ${c.macdW === '양전' ? '转正' : '转负'}`);
  if (isNum(c.dev)) tBits.push(`较20日线 ${pctText(c.dev)}`);
  card.push(`${tBits.length ? tBits.join('，') + '，' : ''}${({ strong: '趋势与动能同时向好', trendOnly: '趋势尚能维持，但短线过热压力叠加', reboundOnly: '趋势偏弱，但短线反弹动能正在积聚', weak: '趋势与动能均走弱，需要保持防守', neutral: '方向尚不明朗' })[c.verdict]}。`);
  const nmZ = { ma20: '20日均线', bbLo: '布林下轨', bbUp: '布林上轨' };
  const labZ = (l) => `${nmZ[l.name]} ${px(l.val)}（${pctText(l.gap)}）`;
  const cBits = [];
  if (c.below.length) cBits.push(`${c.below.map(labZ).join('、')}为支撑`);
  if (c.above.length) cBits.push(`${c.above.map(labZ).join('、')}为阻力`);
  card.push(`${cBits.length ? cBits.join('，') + '，' : ''}新闻方面${c.nN ? `有 ${c.nN} 条相关报道（${({ '긍정': '偏正面', '부정': '偏负面', '중립': '中性' })[c.nWord] || '中性'}）` : '暂无直接相关报道（中性）'}。`);
  return { s1: s1.join(''), s2: s2.join(''), s3: s3.join(''), card };
}

/* ── 日本語 ── */
function aopJa(c) {
  const it = c.it, px = (v) => aopPrice(it, v);
  const s1 = [];
  if (c.pos52 != null) {
    const zone = {
      low: '52週安値付近の底値圏で、下値余地は相対的に限られるものの反発力はまだ確認されていない位置',
      midLow: '52週レンジの下半分にとどまり、トレンド転換と判断するには早い位置',
      midHigh: '52週レンジの上半分で強さを維持している位置',
      high: '52週高値付近の高値圏で、新高値への期待と利益確定の重みが同居する位置',
    }[c.band52];
    s1.push(`現在値は52週安値 ${px(c.w52l)}〜高値 ${px(c.w52h)} レンジの ${AOP_B(c.pos52 + '%')} 水準にあり、${zone}です。`);
    if (isNum(c.toHi) && isNum(c.toLo)) s1.push(`高値まで ${AOP_B(aopSgn(c.toHi))}、安値まで ${AOP_B(pctText(c.toLo))} の余地があります。`);
  }
  if (c.hasFund) {
    const bits = [];
    if (isNum(c.per)) bits.push(`PER ${AOP_B(fmt(c.per, c.per < 10 ? 2 : 1) + '倍')}（${({ cheap: '利益に対して割安', fair: '妥当な水準', moderate: '成長期待を一部織り込んだ水準', rich: 'やや高め', expensive: '利益に対して割高感が強い水準' })[c.perBand]}）`);
    if (isNum(c.pbr)) bits.push(`PBR ${AOP_B(fmt(c.pbr, 2) + '倍')}（${({ deep: '純資産を下回る割安水準', fair: '純資産比で妥当', high: '資産比でやや高め', premium: '純資産比で高いプレミアム' })[c.pbrBand]}）`);
    if (isNum(c.divy)) bits.push(`配当利回り ${AOP_B(fmt(c.divy, 2) + '%')}（${({ zero: '配当なし', low: '配当の魅力は限定的', ok: 'わずかな配当が見込める水準', good: '配当の魅力は良好', high: '配当利回りは高め', very: '高配当といえる水準' })[c.divBand]}）`);
    s1.push(`バリュエーションは、${bits.join('、')}です。`);
    const vv = c.scores.val >= 70 ? '高め' : c.scores.val >= 55 ? '妥当な水準' : c.scores.val >= 40 ? '中立的' : '乏しい水準';
    s1.push(`バリュエーション・スコア ${AOP_B(c.scores.val + '点')} では、魅力は${vv}と評価できます。`);
  } else if (c.pos52 != null) {
    s1.push('PER・PBR・配当のデータがないため、52週の位置と当日の値動きだけで評価しています。');
  }
  if (c.peerN) {
    const bits = [];
    if (isNum(c.perVs)) bits.push(`PERは同業平均 ${AOP_B(fmt(c.avgPer, c.avgPer < 10 ? 2 : 1) + '倍')} に対して ${AOP_B(Math.abs(c.perVs).toFixed(0) + '%')} ${c.perVs < 0 ? '低く割安' : '高く割高'}`);
    if (isNum(c.pbrVs)) bits.push(`PBRも ${AOP_B((c.pbrVs > 0 ? '+' : '') + c.pbrVs.toFixed(0) + '%')} の水準`);
    if (bits.length) s1.push(`同業の代表 ${AOP_B(c.peerN + '社')}（${c.peerNames}）と比べると、${bits.join('、')}です。`);
  }
  if (isNum(c.upside)) {
    s1.push(`証券会社の平均目標株価は ${AOP_B(px(c.target))} で、現在値から ${AOP_B(pctText(c.upside))}` + `${isNum(c.recomm) ? `（投資判断 ${AOP_B(c.recomm.toFixed(2) + '/5')}）` : ''} の位置です。`);
  }
  if (c.fs || c.os) {
    const bits = [];
    if (c.fs) bits.push(`外国人は ${c.fs.n} 日連続${c.fs.dir === 'buy' ? '買い越し' : '売り越し'}（${AOP_B((c.fs.sum > 0 ? '+' : '') + fmt(c.fs.sum, 0) + '株')}）`);
    if (c.os) bits.push(`機関は ${c.os.n} 日連続${c.os.dir === 'buy' ? '買い越し' : '売り越し'}`);
    s1.push(`需給は${bits.join('、')}の流れです。`);
  }
  if (c.pos52 == null && !c.hasFund) {
    if (c.posDay != null && isNum(c.lo) && isNum(c.hi)) {
      const z = c.posDay < 30 ? '当日安値付近で反発を試みている位置' : c.posDay < 70 ? '当日レンジの中盤で推移している位置' : '当日高値付近で強さを維持している位置';
      s1.push(`PER・PBRなどの財務指標がない指数・先物・暗号資産などのため、当日安値 ${px(c.lo)}〜高値 ${px(c.hi)} レンジの ${AOP_B(c.posDay + '%')} 水準で推移しており、${z}です。`);
    }
    if (isNum(c.pct)) s1.push(`前日比は ${AOP_B(pctText(c.pct))} の${c.dir === 'up' ? '上昇' : c.dir === 'down' ? '下落' : '横ばい'}です。`);
  }
  if (!s1.length) s1.push('この銘柄で読み取れる価格指標は限られています。');

  const s2 = [];
  if (c.word) s2.push(`日足では${({
    '정배열': '5日・20日・60日移動平均線がすべて上向きに並ぶパーフェクトオーダー',
    '단기 반등': '5日線が20日線を上回る短期反発局面',
    '조정': '20日線は60日線の上を維持するものの5日線が押し戻された調整局面',
    '역배열': '短期線が長期線を下回る逆パーフェクトオーダー',
  })[c.word] || c.word}です。`);
  if (isNum(c.dev)) s2.push(`現在値は20日線（${px(c.m20)}）に対して ${AOP_B(pctText(c.dev))} で、${({
    hot: '短期的な過熱を警戒すべき大きく開いた乖離', high: 'やや上に開いており、押し戻しの余地がある状態', ok: '健全な範囲のプラス乖離を維持している状態',
    dip: '20日線に貼り付き、支持されるかを試す位置', below: '20日線の下に押し込まれた短期弱含みの状態', deep: 'トレンド毀損が懸念される深いマイナス乖離',
  })[c.devBand]}です。`);
  if (isNum(c.slope)) s2.push(`20日線の傾きは直近5日で ${AOP_B(pctText(c.slope))} と${({ up: '上昇', flat: '横ばい', down: '下降' })[c.slopeBand]}基調です。`);
  if (isNum(c.rsi)) {
    const rd = { '침체': '極端な売られ過ぎ圏', '약세': '売られ過ぎに近い弱含み', '안정': '売られ過ぎ圏を抜けて持ち直しつつある圏', '중립': '過熱でも低迷でもない中立圏', '상승 지속': '上昇モメンタムが続く過熱手前の圏', '과열': '買われ過ぎの負担が増した過熱圏' }[c.rsiW] || '';
    s2.push(`RSI(14) は ${AOP_B(c.rsi.toFixed(1))}${rd ? ' で、' + rd : ''}です。`);
  }
  const md = { posUp: 'MACDはプラス（買い優勢）でなお上向きです', posDown: 'MACDはプラスだがヒストグラムが縮み、勢いが鈍化しています', negUp: 'MACDはマイナスながら改善の兆しがあります', negDown: 'MACDはマイナスで弱気圧力が残っています' }[c.macdBand];
  if (md) s2.push(md + '。');
  if (isNum(c.pb)) s2.push(`ボリンジャーバンド内の位置は ${AOP_B(Math.round(c.pb * 100) + '%')}（${({ over: '上バンドを超えた過熱圏', nearUp: '上バンド付近', mid: 'バンド中央', nearLo: '下バンド付近', under: '下バンドを割り込んだ売られ過ぎ圏' })[c.pbBand]}）です。`);
  if (isNum(c.vr)) s2.push(`出来高は20日平均の ${AOP_B(c.vr.toFixed(1) + '倍')} で、${({ hot: '取引が大きく集中した水準', busy: '平均を上回る活発な取引', normal: '平常時並みの取引', quiet: '関心が薄れた閑散とした取引' })[c.vrBand]}です。`);
  if (!s2.length) s2.push('日足データが十分ではなく、チャート診断は限定的です。');
  else s2.push(`総合すると、${({ strong: 'トレンドとモメンタムがともに働く好材料の流れ', trendOnly: 'トレンドは維持するものの短期的な過熱・押し戻しの重みが重なる局面', reboundOnly: 'トレンドは弱いものの短期反発のモメンタムが付いた位置', weak: 'トレンドとモメンタムがともに弱まり、守りが必要な局面', neutral: '方向感に乏しい中立の流れ' })[c.verdict]}です。`);

  const s3 = [];
  {
    const nm = { ma20: '20日線', bbLo: 'ボリンジャー下バンド', bbUp: 'ボリンジャー上バンド' };
    const lab = (l) => `${nm[l.name]} ${px(l.val)}（${pctText(l.gap)}）`;
    const sup = c.below.map(lab), res = c.above.map(lab);
    if (sup.length && res.length) s3.push(`支持線は${sup.join('と')}、抵抗線は${res.join('と')}が意識されそうです。`);
    else if (sup.length) s3.push(`支持線は${sup.join('と')}が意識されそうです。`);
    else if (res.length) s3.push(`抵抗線は${res.join('と')}が意識されそうです。`);
  }
  s3.push(({ hot: '20日線との乖離が大きく開いているため、押し戻しが来た際は20日線の支持をまず確認したいところです', deep: '20日線割れが深く、反発局面では20日線を回復できるかが鍵です', over: 'ボリンジャー上バンドを突破しており、短期的な反落の可能性も念頭に置くべきです', under: 'ボリンジャー下バンドを割り込んでおり、売られ過ぎからの反発を注視したい位置です', mid: '現在値はバンドの内側にあり、上下バンドのどちらに抜けるかを注視すれば十分です' })[c.advice] + '。');
  if (c.nN > 0) {
    s3.push(`リアルタイムニュースでは関連記事 ${AOP_B(c.nN + '件')} のうち好材料 ${AOP_B(c.nPos)}・悪材料 ${AOP_B(c.nNeg)} で、${AOP_B(({ '긍정': '強気', '부정': '弱気', '중립': '中立' })[c.nWord] || '中立')}な雰囲気です。` + (c.tops[0] ? ` 代表ヘッドラインは<span class="n-title">「${AOP_ESC(aopHead(c.tops[0]))}」</span>です。` : ''));
  } else {
    s3.push('最近収集した記事に直接関連するものがないため、ニュース項目は中立50点として反映しました。');
  }

  const card = [];
  if (c.pos52 != null) {
    const fund = [];
    if (isNum(c.per)) fund.push(`PER ${fmt(c.per, c.per < 10 ? 2 : 1)}倍`);
    if (isNum(c.pbr)) fund.push(`PBR ${fmt(c.pbr, 2)}倍`);
    if (isNum(c.divy)) fund.push(`配当 ${fmt(c.divy, 2)}%`);
    card.push(`現在値は52週レンジの ${c.pos52}% 水準${fund.length ? '（' + fund.join('・') + '）' : ''}です。`);
  } else if (c.posDay != null) {
    card.push(`財務指標がない資産で、当日レンジの ${c.posDay}% 水準${isNum(c.pct) ? `、前日比 ${pctText(c.pct)} の${c.dir === 'up' ? '上昇' : c.dir === 'down' ? '下落' : '横ばい'}` : ''}です。`);
  }
  const tBits = [];
  if (c.word) tBits.push(`日足は${({ '정배열': 'パーフェクトオーダー', '단기 반등': '短期反発', '조정': '調整', '역배열': '逆パーフェクトオーダー' })[c.word] || c.word}`);
  if (isNum(c.rsi)) tBits.push(`RSI ${c.rsi.toFixed(1)}${c.rsiW ? '（' + ({ '침체': '低迷', '약세': '弱含み', '안정': '安定', '중립': '中立', '상승 지속': '上昇継続', '과열': '過熱' })[c.rsiW] + '）' : ''}`);
  if (c.macdW) tBits.push(`MACD ${c.macdW === '양전' ? 'プラス' : 'マイナス'}`);
  if (isNum(c.dev)) tBits.push(`20日線比 ${pctText(c.dev)}`);
  card.push(`${tBits.length ? tBits.join('、') + 'で、' : ''}${({ strong: 'トレンドとモメンタムがともに働く好材料の流れ', trendOnly: 'トレンドは維持するものの短期的な過熱の重みが重なる局面', reboundOnly: 'トレンドは弱いものの短期反発のモメンタムが付いた位置', weak: 'トレンドとモメンタムがともに弱まり守りが必要な局面', neutral: '方向感に乏しい中立の流れ' })[c.verdict]}です。`);
  const nmJ = { ma20: '20日線', bbLo: '下バンド', bbUp: '上バンド' };
  const labJ = (l) => `${nmJ[l.name]} ${px(l.val)}（${pctText(l.gap)}）`;
  const cBits = [];
  if (c.below.length) cBits.push(`${c.below.map(labJ).join('・')}が支持`);
  if (c.above.length) cBits.push(`${c.above.map(labJ).join('・')}が抵抗`);
  card.push(`${cBits.length ? cBits.join('、') + 'で、' : ''}ニュースは${c.nN ? `関連記事 ${c.nN}件（${({ '긍정': '強気', '부정': '弱気', '중립': '中立' })[c.nWord] || '中立'}）` : '直接関連記事なし（中立）'}です。`);
  return { s1: s1.join(''), s2: s2.join(''), s3: s3.join(''), card };
}

const AI_OP_TITLE = { ko: 'AI 종합 분석 의견', en: 'AI analysis opinion', zh: 'AI综合分析意见', ja: 'AI総合分析の見解' };
const AI_OP_SECS = {
  ko: ['밸류·가격 위치', '차트·타이밍 흐름', '체크 포인트·뉴스'],
  en: ['Valuation & price position', 'Chart & timing', 'Checkpoints & news'],
  zh: ['估值与价格位置', '图表与时机走势', '关注点与新闻'],
  ja: ['バリュエーション・価格位置', 'チャート・タイミングの流れ', 'チェックポイント・ニュース'],
};
const AI_OP_FOOT = {
  ko: (b, w) => `가장 강한 항목은 ${b.label}(${b.score}점), 가장 약한 항목은 ${w.label}(${w.score}점)입니다.`,
  en: (b, w) => `Strongest: ${b.label} (${b.score}) · Weakest: ${w.label} (${w.score})`,
  zh: (b, w) => `最强项：${b.label}（${b.score}分） · 最弱项：${w.label}（${w.score}分）`,
  ja: (b, w) => `最も強い項目：${b.label}（${b.score}点） · 最も弱い項目：${w.label}（${w.score}点）`,
};
function aiOpinion(r) {
  const c = aiOpCtx(r);
  const L = aiOpLang();
  const f = L === 'en' ? aopEn(c) : L === 'zh' ? aopZh(c) : L === 'ja' ? aopJa(c) : aopKo(c);
  const rank = AI_ITEMS.map(({ key, label }) => ({ key, label: AI_TXT(label), score: r[key].score | 0 })).sort((a, b) => b.score - a.score);
  const foot = (AI_OP_FOOT[L] || AI_OP_FOOT.ko)(rank[0], rank[rank.length - 1]);
  return { c, f, L, title: AI_OP_TITLE[L] || AI_OP_TITLE.ko, secs: AI_OP_SECS[L] || AI_OP_SECS.ko, foot };
}
/* 리포트 안 미니 스탯 그리드 — 4칸(52주·PER/PBR / MA20·거래량 / RSI·MACD / 관련 기사) */
function aiStatGrid(r) {
  const T = AI_TXT;
  const c = aiOpCtx(r);
  const tiles = [];
  {
    const hasPos = c.pos52 != null;
    const main = hasPos ? c.pos52 + '%' : c.posDay != null ? c.posDay + '%' : '–';
    const bits = [];
    if (isNum(c.per)) bits.push('PER ' + fmt(c.per, c.per < 10 ? 2 : 1));
    if (isNum(c.pbr)) bits.push('PBR ' + fmt(c.pbr, 2));
    if (!bits.length && isNum(c.divy)) bits.push(T('배당') + ' ' + fmt(c.divy, 2) + '%');
    const dayRange = isNum(c.lo) && isNum(c.hi) ? `${fmt(c.lo, dpOf(c.it, c.lo))}~${fmt(c.hi, dpOf(c.it, c.hi))}` : T('가용 지표 없음');
    const sub = bits.length ? bits.join(' · ') : (hasPos ? T('가용 지표 없음') : dayRange);
    const label = hasPos ? (bits.length || isNum(c.divy) ? T('52주 위치 · PER/PBR') : T('52주 위치')) : T('당일 범위');
    tiles.push([label, main, sub, '']);
  }
  {
    const main = isNum(c.dev) ? pctText(c.dev) : '–';
    const cls = isNum(c.dev) ? dirOf(c.dev) : '';
    const sub = isNum(c.vr) ? T('거래량') + ' ' + c.vr.toFixed(1) + T('배') : (c.word ? T(c.word) : '–');
    tiles.push([T('MA20 이격 · 거래량'), main, sub, cls]);
  }
  {
    const main = isNum(c.rsi) ? 'RSI ' + c.rsi.toFixed(1) : 'RSI –';
    const sub = c.macdW ? 'MACD ' + T(c.macdW) + (c.rsiW ? ' · ' + T(c.rsiW) : '') : 'MACD –';
    tiles.push(['RSI · MACD', main, sub, '']);
  }
  {
    const cls = c.nWord === '긍정' ? 'up' : c.nWord === '부정' ? 'down' : '';
    const main = c.nN + T('건');
    const sub = c.nN ? T('호재') + ' ' + c.nPos + ' · ' + T('악재') + ' ' + c.nNeg : T('최근 직접 기사 없음');
    tiles.push([T('관련 기사'), main, sub, cls]);
  }
  return `<div class="ai-grid-h">${T('핵심 지표 요약')}</div>
    <div class="ai-grid" aria-label="${T('핵심 지표 요약')}">${tiles.map(t =>
    `<div class="ai-gt"><em>${t[0]}</em><b class="${t[3]}">${t[1]}</b><small>${t[2]}</small></div>`).join('')}</div>`;
}
function aiOpinionHtml(r) {
  const op = aiOpinion(r);
  const bodies = [op.f.s1, op.f.s2, op.f.s3];
  const secHtml = bodies.map((b, i) => b ? `<div class="ai-op-sec"><h4><i>${i + 1}</i>${op.secs[i]}</h4><p>${b}</p></div>` : '').join('');
  return `<div class="ai-op">
    <div class="ai-op-h"><span>💡</span> ${op.title}</div>
    ${secHtml}
    <div class="ai-op-foot">${op.foot}</div>
  </div>`;
}
function aiCardText(r) {
  try { return (aiOpinion(r).f.card || []).filter(Boolean).join(' '); } catch (_) { return ''; }
}

/* ── 종합 ── */
/* ── v4.12.7 · 점수 기준 통일 — 100점에 가까울수록 유리(좋음) ──
   70점 이상: 양호(파랑) · 45~69점: 보통(노랑) · 44점 이하: 주의(빨강)
   항목명도 누구나 바로 이해하는 쉬운 말로: 가격 매력 · 차트 추세 · 진입 타이밍 · 뉴스 분위기 */
function aiBandOf(v) { return v >= 70 ? 'good' : v >= 45 ? 'mid' : 'low'; }
function aiGradeOf(v) { return v >= 70 ? { cls: 'good', label: '양호' } : v >= 45 ? { cls: 'mid', label: '보통' } : { cls: 'low', label: '주의' }; }
const AI_ITEMS = [
  { key: 'val',   label: '가격 매력 (저평가·자리)', short: '가격 매력',   words: ['부담 적음', '보통', '비쌈'] },
  { key: 'trend', label: '차트 추세',              short: '차트 추세',   words: ['추세 강함', '보통', '약함'] },
  { key: 'heat',  label: '진입 타이밍',            short: '진입 타이밍', words: ['여유', '보통', '과열'] },
  { key: 'news',  label: '뉴스 분위기',            short: '뉴스 분위기', words: ['호재 우세', '중립', '악재 우세'] },
];
function aiItemWord(score, item) {
  const i = score >= 70 ? 0 : score >= 45 ? 1 : 2;
  return AI_TXT(item.words[i]);
}
/* 점수 분포 한 줄 요약 — 좋은 항목과 주의 항목이 3초 안에 딱 보이게 */
function aiSummary(r) {
  const L = aiOpLang();
  const list = AI_ITEMS.map(x => ({ n: AI_TXT(x.short), s: r[x.key].score | 0 }));
  const good = list.filter(x => x.s >= 70).map(x => x.n);
  const low = list.filter(x => x.s < 45).map(x => x.n);
  const jg = (arr) => arr.join(L === 'en' ? ', ' : '·');
  if (L === 'en') {
    if (good.length && low.length) return `${jg(good)} favorable · ${jg(low)} caution`;
    if (good.length) return `${jg(good)} favorable · no clear weak spot`;
    if (low.length) return `${jg(low)} caution · no clear strength`;
    return 'Broadly neutral — no clear edge either way';
  }
  if (L === 'zh') {
    if (good.length && low.length) return `${jg(good)}良好 · ${jg(low)}需注意`;
    if (good.length) return `${jg(good)}良好 · 无明显弱点`;
    if (low.length) return `${jg(low)}需注意 · 无明显优势`;
    return '整体中性 · 方向尚不明确';
  }
  if (L === 'ja') {
    if (good.length && low.length) return `${jg(good)}は良好 · ${jg(low)}は注意`;
    if (good.length) return `${jg(good)}は良好 · 明確な弱点なし`;
    if (low.length) return `${jg(low)}は注意 · 明確な強みなし`;
    return '全体として中立 · 方向感に乏しい';
  }
  if (good.length && low.length) return `${jg(good)} 양호 · ${jg(low)} 주의`;
  if (good.length) return `${jg(good)} 양호 · 약한 항목 없음`;
  if (low.length) return `${jg(low)} 주의 · 강한 항목 없음`;
  return '전체적으로 무난한 중립';
}
/* 헤드라인 따옴표 — 이미 따옴표로 감싼 제목은 그대로(1겹), 아닐 때만 바깥을 한 번 감싼다 */
function aiHeadline(s, L) {
  const t = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
  if (!t) return '';
  if (/^["'“”‘’]/.test(t) || /["'“”‘’]$/.test(t)) return t;
  return L === 'ja' ? `「${t}」` : `“${t}”`;
}
const AI_CORE_TITLE = { ko: 'AI 핵심 코멘트', en: 'AI key takeaway', zh: 'AI核心点评', ja: 'AI要点コメント' };
const AI_CORE_KEYS = {
  ko: ['추세·자리', '수급·밸류', '체크 가격', '결론·주의'],
  en: ['Trend · position', 'Flows · valuation', 'Key levels', 'Bottom line'],
  zh: ['趋势·位置', '资金·估值', '关键价位', '结论·注意'],
  ja: ['トレンド・位置', '需給・バリュエーション', 'チェック価格', '結論・注意'],
};
function aiCoreComment(r) {
  const c = aiOpCtx(r);
  const L = aiOpLang();
  const f = L === 'en' ? aicEn(c) : L === 'zh' ? aicZh(c) : L === 'ja' ? aicJa(c) : aicKo(c);
  const keys = AI_CORE_KEYS[L] || AI_CORE_KEYS.ko;
  return { L, title: AI_CORE_TITLE[L] || AI_CORE_TITLE.ko, lines: keys.map((k, i) => ({ k, t: f[i] || '' })).filter(x => x.t) };
}
const aicPct1 = (v) => isNum(v) ? (v > 0 ? '+' : '') + v.toFixed(1) + '%' : '–';

/* ── 💡 AI 핵심 코멘트 (한국어) — ① 추세·자리 ② 수급·밸류 ③ 체크 가격 ④ 결론·주의 ── */
function aicKo(c) {
  const px = (v) => aopPrice(c.it, v);
  const B = AOP_B;
  /* ① 추세·자리 */
  const l1 = [];
  {
    const w = { '정배열': '5·20·60일선 정배열', '단기 반등': '5일선이 20일선 위인 단기 반등', '조정': '20일선은 60일선 위지만 5일선이 눌린 조정', '역배열': '5·20·60일선 역배열' }[c.word] || '';
    const sl = { up: '상승', flat: '보합', down: '하락' }[c.slopeBand] || '';
    if (w) {
      if (c.word === '정배열' && c.slopeBand === 'down') l1.push(`${w}이지만 ${B('20일선 기울기')}는 ${B(pctText(c.slope))}로 하락`);
      else if (isNum(c.slope)) l1.push(`${w} · 20일선 기울기 ${B(sl + ' (' + pctText(c.slope) + ')')}`);
      else l1.push(w);
    } else if (isNum(c.slope)) l1.push(`20일선 기울기 ${B(sl + ' (' + pctText(c.slope) + ')')}`);
    if (isNum(c.dev)) l1.push(`현재가 20일선 ${c.dev >= 0 ? '위' : '아래'} ${B(pctText(c.dev))}`);
    if (c.tl && c.tlPos) {
      const dirW = { up: '상승', down: '하락', flat: '횡보' }[c.tlDir] || '';
      const posW = { above: '상단 돌파', below: '하단 이탈', inside: '채널 안' }[c.tlPos];
      l1.push(`장기 ${dirW} 추세 ${B(posW)}`);
    }
    if (c.pos52 != null) l1.push(`52주 범위 ${B(c.pos52 + '%')} 지점`);
    else if (c.posDay != null) l1.push(`당일 범위 ${B(c.posDay + '%')} 지점`);
  }
  const t1 = l1.join(' · ') + '.';

  /* ② 수급·밸류 */
  const l2 = [];
  {
    const flow = [];
    if (c.fs) flow.push(`외국인 ${c.fs.n}일 연속 ${c.fs.dir === 'buy' ? '순매수' : '순매도'}`);
    if (c.os) flow.push(`기관 ${c.os.n}일 연속 ${c.os.dir === 'buy' ? '순매수' : '순매도'}`);
    if (flow.length) l2.push(flow.join(' · '));
    const val = [];
    if (isNum(c.per)) {
      const pw = { cheap: '저렴', fair: '무난', moderate: '보통', rich: '부담', expensive: '고평가' }[c.perBand] || '';
      val.push(`PER ${B(fmt(c.per, c.per < 10 ? 2 : 1) + '배')}${pw ? '(' + pw + ')' : ''}`);
    }
    if (isNum(c.pbr)) val.push(`PBR ${B(fmt(c.pbr, 2) + '배')}`);
    if (isNum(c.divy)) val.push(`배당 ${B(fmt(c.divy, 2) + '%')}`);
    if (isNum(c.upside)) val.push(`목표가 ${B(pctText(c.upside))}`);
    if (!c.peerExtreme && isNum(c.perVs)) val.push(`업종 PER 대비 ${B(Math.abs(c.perVs).toFixed(0) + '% ' + (c.perVs < 0 ? '낮음' : '높음'))}`);
    if (val.length) l2.push(val.join(' · '));
    if (!l2.length) l2.push('뚜렷한 수급·밸류 지표 없음');
  }
  const t2 = l2.join(' · ') + '.';

  /* ③ 체크 가격 — 차트 오른쪽 축의 지지/저항 태그와 같은 값 */
  const l3 = [];
  {
    if (c.sup) l3.push(`지지 ${B(px(c.sup.p))} (${aicPct1(c.sup.gap)})`);
    else if (isNum(c.w52l) && isNum(c.p) && c.w52l < c.p) l3.push(`지지 ${B(px(c.w52l))} (52주 저점, ${aicPct1((c.w52l / c.p - 1) * 100)})`);
    if (c.res) l3.push(`저항 ${B(px(c.res.p))} (${aicPct1(c.res.gap)})`);
    else if (isNum(c.w52h) && isNum(c.p) && c.w52h > c.p) l3.push(`저항 ${B(px(c.w52h))} (52주 고점, ${aicPct1((c.w52h / c.p - 1) * 100)})`);
    if (!l3.length) l3.push('뚜렷한 지지·저항 가격대 없음');
  }
  const t3 = l3.join(' · ') + '.';

  /* ④ 결론·주의 — 실제 지표에서 나온 강점·주의만 */
  const good = [], warn = [];
  if (c.scores.trend >= 70) good.push('차트 추세');
  if (c.scores.heat >= 70) good.push('진입 타이밍');
  if (c.scores.val >= 70) good.push('가격 매력');
  if (c.scores.news >= 70) good.push('뉴스 분위기');
  if (c.slopeBand === 'down') warn.push('20일선 기울기 하락');
  if (c.fs && c.fs.dir === 'sell') warn.push(`외국인 ${c.fs.n}일 연속 순매도`);
  if (c.rsiW === '과열' || c.pbBand === 'over') warn.push(`RSI ${c.rsi.toFixed(1)} 과열`);
  else if (c.devBand === 'hot') warn.push('20일선 이격 과대');
  if (c.scores.val < 45) {
    if (c.perBand === 'rich' || c.perBand === 'expensive') warn.push(`밸류 부담(PER ${fmt(c.per, c.per < 10 ? 2 : 1)}배)`);
    else if (c.band52 === 'high') warn.push('52주 고점 부근 부담');
    else warn.push('가격 부담');
  }
  if (c.os && c.os.dir === 'sell' && warn.length < 3) warn.push(`기관 ${c.os.n}일 연속 순매도`);
  if (c.scores.trend < 45) warn.push('추세 약화');
  if (c.scores.news < 45) warn.push('악재 기사 우세');
  const gTop = good.slice(0, 2).join('·'), wTop = warn.slice(0, 2).join('·');
  let t4;
  if (gTop && wTop) t4 = `${B(gTop)} 양호, ${B(wTop)} 주의`;
  else if (gTop) t4 = `${B(gTop)} 양호 — 뚜렷한 주의 신호 없음`;
  else if (wTop) t4 = `${B(wTop)} 주의 — 신중하게 접근`;
  else t4 = '방향성 뚜렷하지 않음 — 관망';
  return [t1, t2, t3, t4 + '.'];
}

/* ── 💡 AI 핵심 코멘트 (English) ── */
function aicEn(c) {
  const px = (v) => aopPrice(c.it, v);
  const B = AOP_B;
  const l1 = [];
  {
    const w = {
      '정배열': 'the 5/20/60-day averages are in bullish alignment',
      '단기 반등': 'a short-term rebound with the 5-day above the 20-day',
      '조정': 'a pullback — the 20-day holds above the 60-day while the 5-day is capped',
      '역배열': 'the 5/20/60-day averages are in bearish alignment',
    }[c.word] || '';
    const sl = { up: 'rising', flat: 'flat', down: 'falling' }[c.slopeBand] || '';
    if (w) {
      if (c.word === '정배열' && c.slopeBand === 'down') l1.push(`${w}, but the 20-day slope is ${B('falling (' + pctText(c.slope) + ')')}`);
      else if (isNum(c.slope)) l1.push(`${w} · 20-day slope ${B(sl + ' (' + pctText(c.slope) + ')')}`);
      else l1.push(w);
    } else if (isNum(c.slope)) l1.push(`20-day slope ${B(sl + ' (' + pctText(c.slope) + ')')}`);
    if (isNum(c.dev)) l1.push(`price ${B(pctText(c.dev))} vs the 20-day`);
    if (c.tl && c.tlPos) {
      const dirW = { up: 'rising', down: 'falling', flat: 'sideways' }[c.tlDir] || '';
      const posW = { above: 'above the upper channel', below: 'below the lower channel', inside: 'inside the channel' }[c.tlPos];
      l1.push(`long-term ${dirW} trend: ${B(posW)}`);
    }
    if (c.pos52 != null) l1.push(`at ${B(c.pos52 + '%')} of the 52-week range`);
    else if (c.posDay != null) l1.push(`at ${B(c.posDay + '%')} of today’s range`);
  }
  const t1 = l1.join(' · ') + '.';

  const l2 = [];
  {
    const flow = [];
    if (c.fs) flow.push(`foreigners net ${c.fs.dir === 'buy' ? 'buying' : 'selling'} ${c.fs.n} sessions in a row`);
    if (c.os) flow.push(`institutions net ${c.os.dir === 'buy' ? 'buying' : 'selling'} ${c.os.n} sessions in a row`);
    if (flow.length) l2.push(flow.join(' · '));
    const val = [];
    if (isNum(c.per)) val.push(`PER ${B(fmt(c.per, c.per < 10 ? 2 : 1) + 'x')}${c.perBand === 'rich' || c.perBand === 'expensive' ? ' (pricey)' : c.perBand === 'cheap' || c.perBand === 'fair' ? ' (reasonable)' : ''}`);
    if (isNum(c.pbr)) val.push(`PBR ${B(fmt(c.pbr, 2) + 'x')}`);
    if (isNum(c.divy)) val.push(`yield ${B(fmt(c.divy, 2) + '%')}`);
    if (isNum(c.upside)) val.push(`target ${B(pctText(c.upside))}`);
    if (!c.peerExtreme && isNum(c.perVs)) val.push(`peer PER ${B(Math.abs(c.perVs).toFixed(0) + '% ' + (c.perVs < 0 ? 'lower' : 'higher'))}`);
    if (val.length) l2.push(val.join(' · '));
    if (!l2.length) l2.push('no clear flow or valuation data');
  }
  const t2 = l2.join(' · ') + '.';

  const l3 = [];
  if (c.sup) l3.push(`support ${B(px(c.sup.p))} (${aicPct1(c.sup.gap)})`);
  else if (isNum(c.w52l) && isNum(c.p) && c.w52l < c.p) l3.push(`support ${B(px(c.w52l))} (52-week low, ${aicPct1((c.w52l / c.p - 1) * 100)})`);
  if (c.res) l3.push(`resistance ${B(px(c.res.p))} (${aicPct1(c.res.gap)})`);
  else if (isNum(c.w52h) && isNum(c.p) && c.w52h > c.p) l3.push(`resistance ${B(px(c.w52h))} (52-week high, ${aicPct1((c.w52h / c.p - 1) * 100)})`);
  const t3 = (l3.length ? l3.join(' · ') : 'no clear support or resistance nearby') + '.';

  const good = [], warn = [];
  if (c.scores.trend >= 70) good.push('chart trend');
  if (c.scores.heat >= 70) good.push('entry timing');
  if (c.scores.val >= 70) good.push('price appeal');
  if (c.scores.news >= 70) good.push('news mood');
  if (c.slopeBand === 'down') warn.push('falling 20-day slope');
  if (c.fs && c.fs.dir === 'sell') warn.push(`foreigners selling ${c.fs.n} sessions straight`);
  if (c.rsiW === '과열' || c.pbBand === 'over') warn.push(`RSI ${c.rsi.toFixed(1)} overheated`);
  else if (c.devBand === 'hot') warn.push('overextended above the 20-day');
  if (c.scores.val < 45) {
    if (c.perBand === 'rich' || c.perBand === 'expensive') warn.push(`rich valuation (PER ${fmt(c.per, c.per < 10 ? 2 : 1)}x)`);
    else if (c.band52 === 'high') warn.push('near the 52-week high');
    else warn.push('stretched price');
  }
  if (c.os && c.os.dir === 'sell' && warn.length < 3) warn.push(`institutions selling ${c.os.n} sessions`);
  if (c.scores.trend < 45) warn.push('weakening trend');
  if (c.scores.news < 45) warn.push('negative news skew');
  const gTop = good.slice(0, 2).join(' · '), wTop = warn.slice(0, 2).join(' · ');
  let t4;
  if (gTop && wTop) t4 = `${B(gTop)} favorable, watch ${B(wTop)}`;
  else if (gTop) t4 = `${B(gTop)} favorable — no clear warning signs`;
  else if (wTop) t4 = `${B(wTop)} — proceed with caution`;
  else t4 = 'No clear direction — wait and see';
  return [t1, t2, t3, t4 + '.'];
}

/* ── 💡 AI 핵심 코멘트 (中文) ── */
function aicZh(c) {
  const px = (v) => aopPrice(c.it, v);
  const B = AOP_B;
  const l1 = [];
  {
    const w = {
      '정배열': '5/20/60日均线呈多头排列',
      '단기 반등': '5日线站上20日线的短期反弹',
      '조정': '20日线仍在60日线上方，但5日线受压的调整',
      '역배열': '5/20/60日均线呈空头排列',
    }[c.word] || '';
    const sl = { up: '上升', flat: '走平', down: '下降' }[c.slopeBand] || '';
    if (w) {
      if (c.word === '정배열' && c.slopeBand === 'down') l1.push(`${w}，但20日均线斜率${B('下降(' + pctText(c.slope) + ')')}`);
      else if (isNum(c.slope)) l1.push(`${w} · 20日均线斜率${B(sl + '(' + pctText(c.slope) + ')')}`);
      else l1.push(w);
    } else if (isNum(c.slope)) l1.push(`20日均线斜率${B(sl + '(' + pctText(c.slope) + ')')}`);
    if (isNum(c.dev)) l1.push(`现价位于20日线${c.dev >= 0 ? '上方' : '下方'} ${B(pctText(c.dev))}`);
    if (c.tl && c.tlPos) {
      const dirW = { up: '上升', down: '下降', flat: '横盘' }[c.tlDir] || '';
      const posW = { above: '突破上轨', below: '跌破下轨', inside: '通道内' }[c.tlPos];
      l1.push(`长期${dirW}趋势：${B(posW)}`);
    }
    if (c.pos52 != null) l1.push(`52周区间 ${B(c.pos52 + '%')} 位置`);
    else if (c.posDay != null) l1.push(`当日区间 ${B(c.posDay + '%')} 位置`);
  }
  const t1 = l1.join(' · ') + '。';

  const l2 = [];
  {
    const flow = [];
    if (c.fs) flow.push(`外资连续 ${c.fs.n} 日净${c.fs.dir === 'buy' ? '买入' : '卖出'}`);
    if (c.os) flow.push(`机构连续 ${c.os.n} 日净${c.os.dir === 'buy' ? '买入' : '卖出'}`);
    if (flow.length) l2.push(flow.join(' · '));
    const val = [];
    if (isNum(c.per)) val.push(`PER ${B(fmt(c.per, c.per < 10 ? 2 : 1) + '倍')}${c.perBand === 'rich' || c.perBand === 'expensive' ? '（偏高）' : c.perBand === 'cheap' || c.perBand === 'fair' ? '（合理）' : ''}`);
    if (isNum(c.pbr)) val.push(`PBR ${B(fmt(c.pbr, 2) + '倍')}`);
    if (isNum(c.divy)) val.push(`股息 ${B(fmt(c.divy, 2) + '%')}`);
    if (isNum(c.upside)) val.push(`目标价 ${B(pctText(c.upside))}`);
    if (!c.peerExtreme && isNum(c.perVs)) val.push(`较同业PER ${B(Math.abs(c.perVs).toFixed(0) + '% ' + (c.perVs < 0 ? '偏低' : '偏高'))}`);
    if (val.length) l2.push(val.join(' · '));
    if (!l2.length) l2.push('暂无明确的资金或估值指标');
  }
  const t2 = l2.join(' · ') + '。';

  const l3 = [];
  if (c.sup) l3.push(`支撑 ${B(px(c.sup.p))} (${aicPct1(c.sup.gap)})`);
  else if (isNum(c.w52l) && isNum(c.p) && c.w52l < c.p) l3.push(`支撑 ${B(px(c.w52l))} (52周低点，${aicPct1((c.w52l / c.p - 1) * 100)})`);
  if (c.res) l3.push(`阻力 ${B(px(c.res.p))} (${aicPct1(c.res.gap)})`);
  else if (isNum(c.w52h) && isNum(c.p) && c.w52h > c.p) l3.push(`阻力 ${B(px(c.w52h))} (52周高点，${aicPct1((c.w52h / c.p - 1) * 100)})`);
  const t3 = (l3.length ? l3.join(' · ') : '附近暂无明确的支撑或阻力') + '。';

  const good = [], warn = [];
  if (c.scores.trend >= 70) good.push('图表趋势');
  if (c.scores.heat >= 70) good.push('入场时机');
  if (c.scores.val >= 70) good.push('价格吸引力');
  if (c.scores.news >= 70) good.push('新闻氛围');
  if (c.slopeBand === 'down') warn.push('20日均线斜率下降');
  if (c.fs && c.fs.dir === 'sell') warn.push(`外资连续 ${c.fs.n} 日卖出`);
  if (c.rsiW === '과열' || c.pbBand === 'over') warn.push(`RSI ${c.rsi.toFixed(1)} 过热`);
  else if (c.devBand === 'hot') warn.push('偏离20日线过大');
  if (c.scores.val < 45) {
    if (c.perBand === 'rich' || c.perBand === 'expensive') warn.push(`估值偏高(PER ${fmt(c.per, c.per < 10 ? 2 : 1)}倍)`);
    else if (c.band52 === 'high') warn.push('接近52周高点');
    else warn.push('价格偏高');
  }
  if (c.os && c.os.dir === 'sell' && warn.length < 3) warn.push(`机构连续 ${c.os.n} 日卖出`);
  if (c.scores.trend < 45) warn.push('趋势走弱');
  if (c.scores.news < 45) warn.push('利空占优');
  const gTop = good.slice(0, 2).join('·'), wTop = warn.slice(0, 2).join('·');
  let t4;
  if (gTop && wTop) t4 = `${B(gTop)}良好，${B(wTop)}需注意`;
  else if (gTop) t4 = `${B(gTop)}良好 — 无明显风险信号`;
  else if (wTop) t4 = `${B(wTop)} — 谨慎应对`;
  else t4 = '方向尚不明确 — 观望';
  return [t1, t2, t3, t4 + '。'];
}

/* ── 💡 AI 핵심 코멘트 (日本語) ── */
function aicJa(c) {
  const px = (v) => aopPrice(c.it, v);
  const B = AOP_B;
  const l1 = [];
  {
    const w = {
      '정배열': '5・20・60日線のパーフェクトオーダー',
      '단기 반등': '5日線が20日線を上回る短期反発',
      '조정': '20日線は60日線の上を維持するが5日線が押し戻された調整',
      '역배열': '5・20・60日線の逆パーフェクトオーダー',
    }[c.word] || '';
    const sl = { up: '上昇', flat: '横ばい', down: '下降' }[c.slopeBand] || '';
    if (w) {
      if (c.word === '정배열' && c.slopeBand === 'down') l1.push(`${w}だが20日線の傾きは${B('下降(' + pctText(c.slope) + ')')}`);
      else if (isNum(c.slope)) l1.push(`${w} · 20日線の傾き${B(sl + '(' + pctText(c.slope) + ')')}`);
      else l1.push(w);
    } else if (isNum(c.slope)) l1.push(`20日線の傾き${B(sl + '(' + pctText(c.slope) + ')')}`);
    if (isNum(c.dev)) l1.push(`現在値は20日線の${c.dev >= 0 ? '上' : '下'} ${B(pctText(c.dev))}`);
    if (c.tl && c.tlPos) {
      const dirW = { up: '上昇', down: '下降', flat: '横ばい' }[c.tlDir] || '';
      const posW = { above: '上バンド突破', below: '下バンド割れ', inside: 'チャネル内' }[c.tlPos];
      l1.push(`長期${dirW}トレンド: ${B(posW)}`);
    }
    if (c.pos52 != null) l1.push(`52週レンジ ${B(c.pos52 + '%')} 位置`);
    else if (c.posDay != null) l1.push(`当日レンジ ${B(c.posDay + '%')} 位置`);
  }
  const t1 = l1.join(' · ') + '。';

  const l2 = [];
  {
    const flow = [];
    if (c.fs) flow.push(`外国人 ${c.fs.n} 日連続${c.fs.dir === 'buy' ? '買い越し' : '売り越し'}`);
    if (c.os) flow.push(`機関 ${c.os.n} 日連続${c.os.dir === 'buy' ? '買い越し' : '売り越し'}`);
    if (flow.length) l2.push(flow.join(' · '));
    const val = [];
    if (isNum(c.per)) val.push(`PER ${B(fmt(c.per, c.per < 10 ? 2 : 1) + '倍')}${c.perBand === 'rich' || c.perBand === 'expensive' ? '（割高）' : c.perBand === 'cheap' || c.perBand === 'fair' ? '（妥当）' : ''}`);
    if (isNum(c.pbr)) val.push(`PBR ${B(fmt(c.pbr, 2) + '倍')}`);
    if (isNum(c.divy)) val.push(`配当 ${B(fmt(c.divy, 2) + '%')}`);
    if (isNum(c.upside)) val.push(`目標株価 ${B(pctText(c.upside))}`);
    if (!c.peerExtreme && isNum(c.perVs)) val.push(`同業PER比 ${B(Math.abs(c.perVs).toFixed(0) + '% ' + (c.perVs < 0 ? '低い' : '高い'))}`);
    if (val.length) l2.push(val.join(' · '));
    if (!l2.length) l2.push('明確な需給・バリュエーション指標なし');
  }
  const t2 = l2.join(' · ') + '。';

  const l3 = [];
  if (c.sup) l3.push(`支持 ${B(px(c.sup.p))} (${aicPct1(c.sup.gap)})`);
  else if (isNum(c.w52l) && isNum(c.p) && c.w52l < c.p) l3.push(`支持 ${B(px(c.w52l))} (52週安値、${aicPct1((c.w52l / c.p - 1) * 100)})`);
  if (c.res) l3.push(`抵抗 ${B(px(c.res.p))} (${aicPct1(c.res.gap)})`);
  else if (isNum(c.w52h) && isNum(c.p) && c.w52h > c.p) l3.push(`抵抗 ${B(px(c.w52h))} (52週高値、${aicPct1((c.w52h / c.p - 1) * 100)})`);
  const t3 = (l3.length ? l3.join(' · ') : '近くに明確な支持・抵抗なし') + '。';

  const good = [], warn = [];
  if (c.scores.trend >= 70) good.push('チャートトレンド');
  if (c.scores.heat >= 70) good.push('エントリータイミング');
  if (c.scores.val >= 70) good.push('価格魅力');
  if (c.scores.news >= 70) good.push('ニュース雰囲気');
  if (c.slopeBand === 'down') warn.push('20日線の傾き低下');
  if (c.fs && c.fs.dir === 'sell') warn.push(`外国人 ${c.fs.n} 日連続売り越し`);
  if (c.rsiW === '과열' || c.pbBand === 'over') warn.push(`RSI ${c.rsi.toFixed(1)} 過熱`);
  else if (c.devBand === 'hot') warn.push('20日線からの乖離が過大');
  if (c.scores.val < 45) {
    if (c.perBand === 'rich' || c.perBand === 'expensive') warn.push(`バリュエーション負担(PER ${fmt(c.per, c.per < 10 ? 2 : 1)}倍)`);
    else if (c.band52 === 'high') warn.push('52週高値付近の重み');
    else warn.push('価格負担');
  }
  if (c.os && c.os.dir === 'sell' && warn.length < 3) warn.push(`機関 ${c.os.n} 日売り越し`);
  if (c.scores.trend < 45) warn.push('トレンド弱体化');
  if (c.scores.news < 45) warn.push('悪材料優勢');
  const gTop = good.slice(0, 2).join('・'), wTop = warn.slice(0, 2).join('・');
  let t4;
  if (gTop && wTop) t4 = `${B(gTop)}は良好、${B(wTop)}は注意`;
  else if (gTop) t4 = `${B(gTop)}は良好 — 明確な注意サインなし`;
  else if (wTop) t4 = `${B(wTop)} — 慎重に`;
  else t4 = '方向感に乏しい — 様子見';
  return [t1, t2, t3, t4 + '。'];
}

/* ── v4.12.7 · AI 기술적 차트 데이터 ─────────────────────────────
   runAiAnalysis 가 이미 받아 둔 일봉 OHLCV 만으로(추가 API 호출 0건)
   최근 180봉(중장기) + 20/60일선 + 매물대(POC)
   + 2단계 자동 추세선: 중장기 추세 채널(90~180봉, 굵고 은은) / 단기 추세선(최근 ~45봉, 선명)
   + 핵심 지지/저항(현재가 기준 가장 가까운 위·아래)을 계산해 모달과 리포트 PNG 에 그린다. */
function aiTechData(cs) {
  if (!cs || cs.length < 24) return null;
  const n = cs.length;
  const N = Math.min(180, n);
  const win = cs.slice(n - N);
  const closes = cs.map(c => c.c);
  const ma20 = smaOf(closes, 20).slice(n - N);
  const ma60 = smaOf(closes, 60).slice(n - N);
  let lo = Infinity, hi = -Infinity;
  for (const c of win) {
    if (isNum(c.l) && c.l < lo) lo = c.l;
    if (isNum(c.h) && c.h > hi) hi = c.h;
  }
  if (!(hi > lo)) return null;
  const pad = (hi - lo) * 0.05; lo -= pad; hi += pad;
  const W = win.length;
  const prof = volumeProfile(win, 0, W - 1, lo, hi, 22);
  const poc = prof ? prof.lo + (prof.poc + 0.5) * prof.step : NaN;
  const swH = [], swL = [], k = 3;
  for (let i = k; i < W - k; i++) {
    const c = win[i];
    let isH = true, isL = true;
    for (let j = 1; j <= k; j++) {
      if (win[i - j].h >= c.h || win[i + j].h > c.h) isH = false;
      if (win[i - j].l <= c.l || win[i + j].l < c.l) isL = false;
    }
    if (isH) swH.push({ i, p: c.h });
    if (isL) swL.push({ i, p: c.l });
  }
  const last = win[W - 1].c;
  const m20 = aiLast(ma20), m60 = aiLast(ma60);
  const proj = (t, i) => (t ? t.p2 + t.k * (i - t.i2) : NaN);
  const mid = (hi + lo) / 2;

  /* 최소제곱 회귀선으로 구간을 감싸는 채널 경계선(스윙 짝이 없을 때 폴백) */
  const regLine = (kind, i0, i1) => {
    let sx = 0, sy = 0, sxx = 0, sxy = 0, cnt = 0;
    for (let i = i0; i <= i1; i++) {
      const c = win[i], y = kind === 'hi' ? c.h : c.l;
      if (!isNum(y)) continue;
      sx += i; sy += y; sxx += i * i; sxy += i * y; cnt++;
    }
    if (cnt < 3) return null;
    const den = cnt * sxx - sx * sx;
    if (!den) return null;
    const kk = (cnt * sxy - sx * sy) / den;
    const a = (sy - kk * sx) / cnt;
    let ext = 0;
    for (let i = i0; i <= i1; i++) {
      const c = win[i], y = kind === 'hi' ? c.h : c.l;
      if (!isNum(y)) continue;
      const d = kind === 'hi' ? y - (a + kk * i) : (a + kk * i) - y;
      if (d > ext) ext = d;
    }
    const p1 = a + kk * i0 + (kind === 'hi' ? ext : -ext);
    const p2 = a + kk * i1 + (kind === 'hi' ? ext : -ext);
    return { i1: i0, p1, i2: i1, p2, k: kk, broken: false, breakI: -1, reg: true };
  };
  /* ── v4.12.10 · 추세선 재설계 — 비관통 접선 + 최대 3선(장기/중기/단기) + 돌파 표시 ──
     · 후보 (A,B) 는 두 스윙 사이([A.i..B.i]) 어떤 캔들도 선을 0.6% 넘게 뚫지 않아야 한다(바깥 접선).
     · B 뒤부터 끝(현재)까지 아무 캔들도 뚫지 않으면 '유효(intact)' 선 → 우선 채택(기존 점수).
     · B 뒤에서 뚫히면 '돌파(hi)/이탈(lo)' 된 선 — 처음 뚫린 지점(breakI)에서 선을 멈추고,
       피벗 중요도(직전 30봉 대비 뛰어난 고점)를 반영해 앵커를 고른다.
       (예: 이수스페셜티케미컬은 맨 왼쪽 고점 → 9만 원대 핵심 고점 92,900 을 지나 돌파 지점에서 멈춘다) */
  const TOL = 0.006;
  const atP = (A, kk, i) => A.p + kk * (i - A.i);
  const breach = (kind, A, kk, i) => {
    const v = atP(A, kk, i);
    if (!(v > 0)) return true;
    return kind === 'hi' ? win[i].h > v * (1 + TOL) : win[i].l < v * (1 - TOL);
  };
  /* 회귀 폴백도 차트 밖으로 빠지면 생략 — 잘린 선이 그려지지 않게 */
  const regInBounds = (kind, i0, i1) => {
    const r = regLine(kind, i0, i1);
    if (!r) return null;
    return (r.p2 >= lo && r.p2 <= hi) ? r : null;
  };
  const pickLine2 = (sw, kind, i0, minSpan, opt) => {
    const pts = sw.filter(s => s.i >= i0);
    if (pts.length < 2) return (opt && opt.noReg) ? null : regInBounds(kind, i0, W - 1);
    const minSp = Math.max(4, minSpan);
    /* poolA: 시작 앵커 후보 · poolB: 끝 앵커 후보(장기 구간에서는 A 만 창의 최고(저) 피벗으로 제한하고 B 는 자유) */
    const build = (poolA, poolB) => {
      let bestIntact = null, bestBroken = null;
      for (let a = 0; a < poolA.length; a++) {
        const A = poolA[a];
        for (let b = 0; b < poolB.length; b++) {
          const B = poolB[b];
          if (B.i <= A.i) continue;
          const span = B.i - A.i;
          if (span < minSp) continue;
          const kk = (B.p - A.p) / span;
          let ok = true;
          for (let i = A.i + 1; i <= B.i; i++) if (breach(kind, A, kk, i)) { ok = false; break; }
          if (!ok) continue;
          const endP = atP(A, kk, W - 1);
          /* v4.12.10 · 선이 차트 위/아래로 빠져나가 잘리지 않게 — 연장한 끝값이 가격 범위(패딩 포함) 안이어야 한다 */
          if (kind === 'hi' && (endP < last * 0.75 || endP > hi)) continue;
          if (kind === 'lo' && (endP > last * 1.25 || endP < lo)) continue;
          let breakI = -1;
          for (let i = B.i + 1; i < W; i++) if (breach(kind, A, kk, i)) { breakI = i; break; }
          if (breakI < 0) {
            const rec = span + B.i * 0.5;
            if (!bestIntact || rec > bestIntact.rec) bestIntact = { i1: A.i, p1: A.p, i2: B.i, p2: B.p, k: kk, span, rec, broken: false, breakI: -1 };
          } else {
            let ref = kind === 'hi' ? -Infinity : Infinity;
            for (let j = Math.max(i0, B.i - 30); j <= Math.max(i0, B.i - 3); j++) {
              if (kind === 'hi') { if (isNum(win[j].h) && win[j].h > ref) ref = win[j].h; }
              else if (isNum(win[j].l) && win[j].l < ref) ref = win[j].l;
            }
            const promPct = isFinite(ref) ? (kind === 'hi' ? (B.p - ref) / B.p * 100 : (ref - B.p) / ref * 100) : 0;
            const ageW = (W - 1 - breakI) <= 60 ? 1 : 0.55;   /* 너무 오래전에 깨진 선은 감점 */
            const rec = (span + Math.max(0, promPct) * 8) * ageW;
            if (!bestBroken || rec > bestBroken.rec) bestBroken = { i1: A.i, p1: A.p, i2: B.i, p2: B.p, k: kk, span, rec, promPct, broken: true, breakI };
          }
        }
      }
      return bestIntact || bestBroken;
    };
    let best = null;
    const ext = opt && opt.extreme;
    if (ext && kind === 'hi') {
      const mx = Math.max(...pts.map(s => s.p));
      best = build(pts.filter(s => s.p >= mx * 0.985), pts);
    } else if (ext && kind === 'lo') {
      const mn = Math.min(...pts.map(s => s.p));
      best = build(pts.filter(s => s.p <= mn * 1.015), pts);
    }
    if (!best) best = build(pts, pts);
    if (best) return best;
    /* v4.12.10 · 회귀 폴백은 장기(1순위)에서만 — 중기·단기는 실제 피벗 접선이 없으면 생략 */
    return (opt && opt.noReg) ? null : regInBounds(kind, i0, W - 1);
  };
  const channel = (i0, minSpan, extreme) => {
    const o = { extreme: !!extreme, noReg: !extreme };
    const hiL = pickLine2(swH, 'hi', i0, minSpan, o);
    const loL = pickLine2(swL, 'lo', i0, minSpan, o);
    if (!hiL && !loL) return null;
    const hiLast = hiL ? proj(hiL, W - 1) : NaN;
    const loLast = loL ? proj(loL, W - 1) : NaN;
    const kAvg = ((hiL ? hiL.k : 0) + (loL ? loL.k : 0)) / ((hiL ? 1 : 0) + (loL ? 1 : 0) || 1);
    const chg = W > 1 ? (kAvg * (W - 1)) / mid : 0;
    const dir = chg > 0.03 ? 'up' : chg < -0.03 ? 'down' : 'flat';
    return { hi: hiL, lo: loL, hiLast, loLast, dir, hiBroken: !!(hiL && hiL.broken), loBroken: !!(loL && loL.broken) };
  };
  const trendLong = W >= 60 ? channel(0, Math.round(W * 0.22), true) : null;
  const trendShort = W >= 30 ? channel(Math.max(0, W - 46), 8, false) : null;
  /* 중기(보조) — 최근 90봉 창. 장기·단기 선과 앵커/끝값이 겹치지 않고 뚜렷이 다를 때만 그린다 */
  let trendMid = W >= 110 ? channel(Math.max(0, W - 90), Math.max(8, Math.round(Math.min(90, W) * 0.14)), false) : null;
  if (trendMid) {
    const lk = (L) => L ? `${L.i1}-${L.i2}` : '';
    const dEnd = (L, M) => (L && isNum(proj(L, W - 1)) && isNum(proj(M, W - 1))) ? Math.abs(proj(L, W - 1) - proj(M, W - 1)) / (last || 1) : 1;
    const okMid = (side) => {
      const M = trendMid[side]; if (!M) return false;
      const L = trendLong && trendLong[side], S = trendShort && trendShort[side];
      if (L && (lk(L) === lk(M) || L.i2 === M.i2)) return false;
      if (S && (lk(S) === lk(M) || S.i2 === M.i2)) return false;
      if (L && dEnd(L, M) < 0.03) return false;
      if (S && dEnd(S, M) < 0.03) return false;
      return true;
    };
    trendMid.useHi = okMid('hi');
    trendMid.useLo = okMid('lo');
    if (!trendMid.useHi && !trendMid.useLo) trendMid = null;
  }

  /* 지지·저항 후보 — 최근 60봉의 스윙 + 매물대 + 20/60일선 + 중장기 추세선 경계 */
  const cands = [];
  if (isNum(poc)) cands.push({ p: poc, src: 'poc' });
  for (const s of swH.filter(s => s.i >= W - 60).slice(-5)) cands.push({ p: s.p, src: 'swH' });
  for (const s of swL.filter(s => s.i >= W - 60).slice(-5)) cands.push({ p: s.p, src: 'swL' });
  if (isNum(m20)) cands.push({ p: m20, src: 'ma20' });
  if (isNum(m60)) cands.push({ p: m60, src: 'ma60' });
  if (trendLong) {
    if (isNum(trendLong.hiLast)) cands.push({ p: trendLong.hiLast, src: 'trendHi' });
    if (isNum(trendLong.loLast)) cands.push({ p: trendLong.loLast, src: 'trendLo' });
  }
  let sup = null, res = null;
  for (const c of cands) {
    if (!isNum(c.p) || !isFinite(c.p)) continue;
    if (c.p < last * 0.998 && (!sup || c.p > sup.p)) sup = c;
    if (c.p > last * 1.002 && (!res || c.p < res.p)) res = c;
  }
  return { win, lo, hi, ma20, ma60, prof, poc, sup, res, last, trendLong, trendMid, trendShort };
}
/* AI 기술적 차트 그리기 — 화면 모달과 공유 PNG가 같은 코드를 쓴다
   v4.12.7 · 2단계 추세선(중장기 채널 + 단기 채널) · 오른쪽 축 지지/현재가/저항 태그
   ─ 하단에 은은한 거래량 바(가격 영역의 17%)
   ─ 매물대는 왼쪽 벽에서 오른쪽으로(폭 26%), POC 만 얇은 점선
   ─ 위쪽 1줄 범례: MA20 · MA60 · 중장기 · 단기 · 지지 · 저항 */
function aiTechDraw(cv, W, H, dpr, r) {
  const tech = r && r.tech;
  if (!cv || !tech) return false;
  const C = chartColors();
  cv.width = Math.max(1, Math.round(W * dpr)); cv.height = Math.max(1, Math.round(H * dpr));
  const ctx = cv.getContext('2d');
  if (!ctx) return false;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  const padL = 8, padR = 50, padT = 18, padB = 10;
  const plotW = Math.max(40, W - padL - padR);
  const fullH = Math.max(50, H - padT - padB);
  const volH = Math.max(9, Math.min(30, fullH * 0.17));
  const gapV = 5;
  const priceH = Math.max(36, fullH - volH - gapV);
  const volTop = padT + priceH + gapV;
  const { win, lo, hi, prof } = tech;
  const n = win.length;
  const xOf = (i) => padL + (i + 0.5) * (plotW / n);
  const yOf = (v) => padT + (1 - (v - lo) / (hi - lo)) * priceH;
  const dp = chartDp(r.it || CH.item || {}, hi);
  const light = (document.documentElement.dataset.theme || 'dark') === 'light';
  const F = (s, w = 700) => { ctx.font = `${w} ${s}px Pretendard, -apple-system, sans-serif`; };
  const upCol = C.up || '#f6465d', downCol = C.down || '#2f7cf6';
  const longCol = light ? '#c98200' : '#f0b90b';   // 장기 저항/접선(금색)
  const midCol = light ? '#4d7c0f' : '#a3e635';    // 중기 추세선(라임 · 보조)
  const shortCol = light ? '#0891b2' : '#22d3ee';  // 단기 채널(청록 점선)
  const nowCol = light ? '#0f172a' : '#eef2f9';    // 현재가 태그(검정/흰색)
  const proj = (t, i) => (t ? t.p2 + t.k * (i - t.i2) : NaN);
  const tl = tech.trendLong || null, ts = tech.trendShort || null, tm = tech.trendMid || null;

  ctx.fillStyle = C.bg; ctx.fillRect(0, 0, W, H);
  /* v4.12.7 · 현재가 — 마지막 봉 종가 대신 실시간 시세(state.quotes)가 있으면 그걸 쓴다(헤더 현재가와 일치) */
  const qNow = state.quotes[(r.it || CH.item || {}).id] || {};
  const curP = isNum(qNow.p) && qNow.p > 0 ? qNow.p : tech.last;
  /* 오른쪽 축에 붙을 지지·현재가·저항 태그 높이 — 같은 높이의 눈금 글자는 건너뛴다 */
  const tagYs = [yOf(curP)];
  if (tech.sup && isNum(tech.sup.p)) tagYs.push(yOf(tech.sup.p));
  if (tech.res && isNum(tech.res.p)) tagYs.push(yOf(tech.res.p));
  /* 가격 눈금 — 가로 그리드는 아주 얇게 */
  F(8.5, 600); ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  for (const v of niceTicks(lo, hi, 3)) {
    const y = Math.round(yOf(v)) + 0.5;
    if (y < padT || y > padT + priceH) continue;
    ctx.strokeStyle = C.grid; ctx.globalAlpha = 0.38; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + plotW, y); ctx.stroke();
    ctx.globalAlpha = 1; ctx.fillStyle = C.tx3;
    if (tagYs.some((t) => Math.abs(t - y) < 8)) continue;
    ctx.fillText(fmt(v, dp), padL + plotW + 5, y);
  }
  /* 거래량 칸 바탕 */
  ctx.save();
  ctx.globalAlpha = 0.35; ctx.strokeStyle = C.grid; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(padL, volTop - 0.5); ctx.lineTo(padL + plotW, volTop - 0.5); ctx.stroke();
  ctx.restore();

  ctx.save();
  ctx.beginPath(); ctx.rect(padL, padT, plotW, priceH); ctx.clip();
  /* 매물대 — 왼쪽 벽에서 오른쪽으로 */
  if (prof) {
    const maxW = plotW * 0.26;
    const bg = ctx.createLinearGradient(padL, 0, padL + maxW, 0);
    bg.addColorStop(0, withAlpha('#8fa6c8', 0.06)); bg.addColorStop(1, withAlpha('#8fa6c8', 0));
    ctx.fillStyle = bg; ctx.fillRect(padL, padT, maxW, priceH);
    for (let b = 0; b < prof.B; b++) {
      const v = prof.acc[b]; if (!(v > 0)) continue;
      const w = Math.max(1, (v / prof.max) * maxW);
      const y1 = yOf(prof.lo + (b + 1) * prof.step), y2 = yOf(prof.lo + b * prof.step);
      const bh = Math.max(1, (y2 - y1) * 0.68);
      const isPoc = b === prof.poc;
      ctx.fillStyle = withAlpha(isPoc ? '#4f7cff' : '#8fa6c8', isPoc ? 0.52 : 0.20);
      ctx.fillRect(padL, y1 + (y2 - y1 - bh) / 2, w, bh);
    }
  }
  /* 추세 채널 채움 — 장기(금색, 은은) / 중기(라임, 옅게) / 단기(청록, 살짝 진하게)
     v4.12.10 · 돌파/이탈된 선은 끊긴 지점까지만 채운다 */
  const fillChannel = (ch, col, a) => {
    if (!ch || !ch.hi || !ch.lo) return;
    const i0 = Math.max(0, Math.min(ch.hi.i1, ch.lo.i1));
    const eH = (ch.hi.broken && ch.hi.breakI >= 0) ? Math.min(n - 1, ch.hi.breakI) : n - 1;
    const eL = (ch.lo.broken && ch.lo.breakI >= 0) ? Math.min(n - 1, ch.lo.breakI) : n - 1;
    const i1 = Math.max(i0, Math.min(eH, eL));
    if (i1 <= i0) return;
    ctx.beginPath();
    for (let i = i0; i <= i1; i++) ctx.lineTo(xOf(i), yOf(proj(ch.hi, i)));
    for (let i = i1; i >= i0; i--) ctx.lineTo(xOf(i), yOf(proj(ch.lo, i)));
    ctx.closePath();
    ctx.fillStyle = withAlpha(col, a); ctx.fill();
  };
  fillChannel(tl, longCol, light ? 0.07 : 0.055);
  if (tm && tm.hi && tm.lo && tm.useHi && tm.useLo) fillChannel(tm, midCol, light ? 0.05 : 0.035);
  fillChannel(ts, shortCol, light ? 0.10 : 0.075);
  /* 매물대 POC 만 차트 안에서 얇게 표시 */
  if (isNum(tech.poc)) {
    const y = Math.round(yOf(tech.poc)) + 0.5;
    ctx.setLineDash([3, 3]); ctx.strokeStyle = withAlpha('#4f7cff', 0.40); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + plotW, y); ctx.stroke(); ctx.setLineDash([]);
  }
  /* 캔들 — 꼬리 1px, 몸통은 밝기를 살짝 올려 대비 */
  const step = plotW / n;
  const bw = Math.max(1, Math.min(4.5, Math.round(step * 0.6)));
  for (let i = 0; i < n; i++) {
    const c = win[i];
    if (!isNum(c.o)) continue;
    const up = c.c >= c.o, col = up ? upCol : downCol;
    const x = Math.round(xOf(i)) + 0.5;
    ctx.strokeStyle = withAlpha(col, 0.75); ctx.fillStyle = withAlpha(col, 0.92); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(x, yOf(c.h)); ctx.lineTo(x, yOf(c.l)); ctx.stroke();
    const yO = yOf(c.o), yC = yOf(c.c);
    ctx.fillRect(Math.round(x - bw / 2), Math.min(yO, yC), bw, Math.max(1.2, Math.abs(yC - yO)));
  }
  /* 20일선 / 60일선 */
  const strokeArr = (arr, col, w) => {
    let started = false;
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const v = arr[i];
      if (!isNum(v)) { started = false; continue; }
      const x = xOf(i), y = yOf(v);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = withAlpha(col, 0.9); ctx.lineWidth = w; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
  };
  strokeArr(tech.ma60, '#b07cf6', 1.3);
  strokeArr(tech.ma20, '#4f7cff', 1.5);
  /* 현재가 가는 점선 */
  {
    const y = Math.round(yOf(curP)) + 0.5;
    ctx.setLineDash([2, 3]); ctx.strokeStyle = withAlpha(nowCol, 0.34); ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + plotW, y); ctx.stroke(); ctx.setLineDash([]);
  }
  /* 3단계 추세선 — 장기: 금색 굵은 실선 / 중기: 라임 얇은 실선(보조) / 단기: 청록 점선
     v4.12.10 · 돌파(또는 이탈)된 선은 처음 뚫린 지점에서 멈춘다 — 캔들을 뚫고 지나가지 않는다 */
  const drawTrend = (line, col, w, alpha, dash) => {
    if (!line) return;
    const endI = (line.broken && line.breakI >= 0) ? Math.min(n - 1, line.breakI) : n - 1;
    if (endI <= line.i1) return;
    ctx.strokeStyle = withAlpha(col, alpha); ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.setLineDash(dash || []);
    ctx.beginPath(); ctx.moveTo(xOf(line.i1), yOf(line.p1)); ctx.lineTo(xOf(endI), yOf(proj(line, endI))); ctx.stroke();
    ctx.setLineDash([]);
  };
  const drawBreak = (line, kind, col) => {
    if (!line || !line.broken || !(line.breakI >= 0)) return;
    const txt = kind === 'hi' ? DT('돌파') : DT('이탈');
    F(6.8, 800);
    const tw = ctx.measureText(txt).width, bw = tw + 8, bh = 11;
    const bx = xOf(line.breakI), by0 = yOf(proj(line, line.breakI));
    let bx0 = bx - bw / 2, by = kind === 'hi' ? by0 - bh - 4 : by0 + 4;
    bx0 = Math.max(padL + 1, Math.min(padL + plotW - bw - 1, bx0));
    by = Math.max(padT + 1, Math.min(padT + priceH - bh - 1, by));
    roundRect(ctx, bx0, by, bw, bh, 3.5);
    ctx.fillStyle = withAlpha(col, 0.24); ctx.fill();
    ctx.strokeStyle = withAlpha(col, 0.78); ctx.lineWidth = 1; ctx.stroke();
    ctx.fillStyle = col; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
    ctx.fillText(txt, bx0 + 4, by + bh / 2 + 0.5);
    ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  };
  if (tl) { drawTrend(tl.hi, longCol, 2.1, 0.66, []); drawTrend(tl.lo, longCol, 2.1, 0.66, []); }
  if (tm) { if (tm.useHi) drawTrend(tm.hi, midCol, 1.7, 0.85, []); if (tm.useLo) drawTrend(tm.lo, midCol, 1.7, 0.85, []); }
  if (ts) { drawTrend(ts.hi, shortCol, 1.6, 0.95, [4, 3]); drawTrend(ts.lo, shortCol, 1.6, 0.95, [4, 3]); }
  drawBreak(tl && tl.hi, 'hi', longCol); drawBreak(tl && tl.lo, 'lo', longCol);
  if (tm) { if (tm.useHi) drawBreak(tm.hi, 'hi', midCol); if (tm.useLo) drawBreak(tm.lo, 'lo', midCol); }
  drawBreak(ts && ts.hi, 'hi', shortCol); drawBreak(ts && ts.lo, 'lo', shortCol);
  ctx.restore();
  /* 거래량 바 — 가격 영역 아래 17% 칸 (가격 clip 밖에서 따로 자른다) */
  let vmax = 0, hasVol = false;
  for (const c of win) if (isNum(c.v) && c.v > vmax) { vmax = c.v; hasVol = true; }
  if (hasVol && vmax > 0) {
    ctx.save();
    ctx.beginPath(); ctx.rect(padL, volTop, plotW, volH); ctx.clip();
    const base = volTop + volH;
    const vbw = Math.max(1, Math.min(4, Math.round(step * 0.55)));
    for (let i = 0; i < n; i++) {
      const c = win[i];
      if (!isNum(c.v) || !(c.v > 0)) continue;
      const h = Math.max(1, (c.v / vmax) * (volH - 1));
      const up = !isNum(c.o) || c.c >= c.o;
      ctx.fillStyle = withAlpha(up ? upCol : downCol, 0.26);
      ctx.fillRect(Math.round(xOf(i) - vbw / 2), base - h, vbw, h);
    }
    ctx.restore();
  }

  /* ── 지지·현재가·저항 = 오른쪽 Y축 가격 태그 (차트 안에 글자를 띄우지 않는다) ── */
  const tags = [];
  if (tech.sup && isNum(tech.sup.p)) tags.push({ p: tech.sup.p, bg: upCol, fg: '#fff' });
  if (tech.res && isNum(tech.res.p)) tags.push({ p: tech.res.p, bg: downCol, fg: '#fff' });
  tags.push({ p: curP, bg: nowCol, fg: light ? '#ffffff' : '#0b0f17' });
  const rows = tags.map(o => ({ ...o, y: yOf(o.p) }))
    .filter(o => o.y >= padT - 1 && o.y <= padT + priceH + 1)
    .sort((a, b) => a.y - b.y);
  for (let i = 1; i < rows.length; i++) if (rows[i].y - rows[i - 1].y < 12) rows[i].y = rows[i - 1].y + 12;
  ctx.textBaseline = 'middle';
  for (const o of rows) {
    const txt = fmt(o.p, dp);
    let fs = 8;
    F(fs, 800);
    while (fs > 6.2 && ctx.measureText(txt).width + 8 > padR - 4) { fs -= 0.4; F(fs, 800); }
    const tw = ctx.measureText(txt).width;
    const boxW = Math.min(padR - 3, tw + 9);
    ctx.fillStyle = withAlpha(o.bg, 0.94);
    roundRect(ctx, padL + plotW + 2.5, o.y - 6.5, boxW, 13, 3.5); ctx.fill();
    ctx.fillStyle = o.fg; ctx.textAlign = 'center';
    ctx.fillText(txt, padL + plotW + 2.5 + boxW / 2, o.y + 0.5);
    ctx.textAlign = 'left';
  }
  /* ── 상단 1줄 범례 칩: MA20 · MA60 · 장기 · 중기 · 단기 · 지지 · 저항 ── */
  const chips = [
    { t: 'MA20', c: '#4f7cff', k: 'dot' },
    { t: 'MA60', c: '#b07cf6', k: 'dot' },
    { t: DT('장기'), c: longCol, k: 'line' },
  ];
  if (tm && (tm.useHi || tm.useLo)) chips.push({ t: DT('중기'), c: midCol, k: 'line' });
  chips.push({ t: DT('단기'), c: shortCol, k: 'dash' });
  if (tech.sup && isNum(tech.sup.p)) chips.push({ t: DT('지지'), c: upCol, k: 'line' });
  if (tech.res && isNum(tech.res.p)) chips.push({ t: DT('저항'), c: downCol, k: 'line' });
  let cfs = 8;
  const chipsW = () => { F(cfs, 800); return chips.reduce((a, ch) => a + ctx.measureText(ch.t).width + 15, 0); };
  while (cfs > 6.4 && chipsW() > plotW - 2) cfs -= 0.3;
  F(cfs, 800);
  let cx = padL + 1;
  for (const ch of chips) {
    const tw = ctx.measureText(ch.t).width;
    const need = tw + 15;
    if (cx + need > padL + plotW + 1) break;
    ctx.fillStyle = ch.c;
    if (ch.k === 'dot') { ctx.beginPath(); ctx.arc(cx + 3, 6.8, 2.5, 0, Math.PI * 2); ctx.fill(); }
    else if (ch.k === 'dash') { ctx.fillRect(cx + 0.5, 5.4, 2.4, 1.6); ctx.fillRect(cx + 4.2, 5.4, 2.4, 1.6); }
    else { ctx.fillRect(cx + 0.5, 6, 6, 1.7); }
    ctx.fillStyle = C.tx3; ctx.textAlign = 'left';
    ctx.fillText(ch.t, cx + 9.5, 7.2);
    cx += need;
  }
  ctx.textBaseline = 'alphabetic';
  return true;
}
function drawAiTech() {
  const cv = $('#aiTechCv');
  if (!cv || !AI.res) return;
  const W = cv.clientWidth || 300, H = cv.clientHeight || 190;
  /* v4.12.7 · 모달 차트도 최소 2배 해상도(고DPI폰은 3배까지) — 확대해도 흐림 0 */
  const dpr = Math.min(3, Math.max(2, window.devicePixelRatio || 2));
  try { aiTechDraw(cv, W, H, dpr, AI.res); } catch (_) {}
}

async function runAiAnalysis() {
  const it = CH.item;
  if (!it || AI.busy) return;
  AI.busy = true; AI.itemId = it.id; AI.res = null;
  const out = $('#aiOut'), btn = $('#aiRun');
  if (out) { out.hidden = false; out.innerHTML = `<div class="ai-load"><span class="spinner"></span> ${AI_TXT('실시간 데이터로 계산하는 중…')}</div>`; }
  if (btn) btn.disabled = true;
  try {
    const q0 = state.quotes[it.id] || {};
    const f = await withTimeout(aiFundamentals(it), 9000, 'AI 지표')
      .catch(() => ({ per: q0.per, pbr: NaN, divy: q0.divy, w52h: q0.w52h, w52l: q0.w52l }));
    let daily = null;
    try {
      const d = await withTimeout(chartData(it, 'D'), 9000, 'AI 차트');
      if (d && d.candles && d.candles.length > 20) daily = d.candles;
    } catch (_) {}
    const candles = daily || CH.candles || [];
    if (!NEWS.items.length || Date.now() - (NEWS.at || 0) > 5 * 60000) {
      try { await withTimeout(loadNews(false, true), 11000, 'AI 뉴스'); } catch (_) {}
    }
    const val = aiValuation(it, f);
    const trend = aiTrend(it, candles);
    const heat = aiHeat(it, candles);
    let extraNews = [];
    try { extraNews = await withTimeout(aiSymbolNews(it), 8000, 'AI 종목뉴스'); } catch (_) {}
    const news = aiNews(it, extraNews);
    const overall = Math.round((val.score + trend.score + heat.score + news.score) / 4);
    AI.res = { it, at: Date.now(), val, trend, heat, news, overall, bars: candles.length, daily: !!daily, range: daily ? 'D' : CH.range, tech: aiTechData(candles) };
    AI.at = Date.now();
    if (sheetOpen && sheetId === it.id) renderAiReport();
  } finally {
    AI.busy = false;
    if (btn) btn.disabled = false;
  }
}

function renderAiReport() {
  const r = AI.res;
  const out = $('#aiOut');
  if (!r || !out) return;
  const T = AI_TXT;
  const g = aiGradeOf(r.overall);
  const color = g.cls === 'good' ? 'var(--accent)' : g.cls === 'mid' ? 'var(--gold)' : 'var(--warn)';
  const rows = AI_ITEMS.map((itm) => {
    const d = r[itm.key];
    const band = aiBandOf(d.score);
    const word = aiItemWord(d.score, itm);
    return `<div class="ai-item">
      <div class="ai-l"><span>${T(itm.label)}</span><span class="ai-r"><em class="ai-badge ${band}">${word}</em><b>${d.score}</b></span></div>
      <div class="ai-bar"><i class="${band === 'good' ? '' : band}" style="width:${aiClamp(d.score, 2, 100)}%"></i></div>
      ${d.tip}
    </div>`;
  }).join('');
  const core = aiCoreComment(r);
  out.innerHTML = `
    <div class="ai-top">
      <div class="ai-ring" style="--rc:${color}">
        <svg viewBox="0 0 100 100" aria-hidden="true">
          <circle class="ai-trk" cx="50" cy="50" r="42"></circle>
          <circle class="ai-val" cx="50" cy="50" r="42" style="stroke-dasharray:${(264 * aiClamp(r.overall, 0, 100) / 100).toFixed(1)} 264"></circle>
        </svg>
        <div class="ai-ringtx"><b>${r.overall}</b><i>/100</i></div>
      </div>
      <div class="ai-sum">
        <div class="ai-grade ${g.cls}">${T(g.label)}</div>
        <div class="ai-sumline">${aiSummary(r)}</div>
        <div class="ai-meta">${T('4개 항목 평균')} · ${capStamp()} KST<br>${r.daily ? T('일봉 기준') : tfLabel(r.range)} · ${(window.ML && ML.barsLabel) ? ML.barsLabel(r.bars) : r.bars} · ${T('참고용 분석')}</div>
      </div>
    </div>
    <div class="ai-scale"><b>${T('높을수록 유리 · 0~100점')}</b><span>${T('70+ 양호 · 45~69 보통 · 44↓ 주의')}</span></div>
    <div class="ai-items">${rows}</div>
    ${r.tech ? `<div class="ai-tech">
      <div class="ai-tech-h"><span aria-hidden="true">📈</span> ${T('AI 기술적 차트')}<em>${T(r.tech && r.tech.trendMid ? '장기·중기·단기 추세선 · 지지/저항' : '장기·단기 추세선 · 지지/저항')}</em></div>
      <canvas id="aiTechCv" aria-label="${T('AI 기술적 차트')}"></canvas>
    </div>` : ''}
    <div class="ai-op">
      <div class="ai-op-h"><span>💡</span> ${core.title}</div>
      ${core.lines.map(l => `<div class="ai-op-line"><span class="ai-op-k">${l.k}</span><p>${l.t}</p></div>`).join('')}
    </div>
    <p class="ai-warn">${T('참고용 데이터 분석이며 투자 권유가 아닙니다')}</p>
    <button class="ai-share ml-icbtn" id="aiShare" type="button">${mlSvg('cam', '', 14)} ${T('리포트 이미지로 공유')}</button>`;
  const btn = $('#aiRun');
  if (btn) {
    const small = btn.querySelector('small');
    if (small) small.textContent = T('다시 분석');
  }
  /* v4.6.0 · AI 기술적 차트 캔버스 — 레이아웃이 잡힌 다음 프레임에 그린다 */
  if ($('#aiTechCv')) requestAnimationFrame(() => drawAiTech());
}

/* ── v4.12.7 · 리포트 카드 PNG — 2160px 2× 초고화질(Retina)
   기존 420px 논리 좌표계는 그대로 두고 캔버스 버퍼만 2160px 폭으로 키운다(S = 2160/420).
   담는 것: 종합 점수(양호/보통/주의 + 한 줄 판단) · 4개 항목 점수/상태 배지/한 줄 지표 ·
   AI 기술적 차트(중장기+단기 2단계 추세선 · 지지/현재가/저항 태그) · 💡 AI 핵심 코멘트 4줄.
   군더더기(핵심 지표 그리드·밸류 표·관련 뉴스 목록·장문 3문단)는 덜어냈다. */
function aiPlain(s) {
  return String(s == null ? '' : s)
    .replace(/<br\s*\/?>/gi, ' ')
    .replace(/<[^>]+>/g, '')
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&apos;/g, "'")
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ').trim();
}
/* 캔버스용 한 줄 팁 (HTML 태그 없이) — 모달과 같은 내용을 담는다 */
function aiTipText(r, key) {
  const T = AI_TXT;
  const d = r[key];
  const it = r.it || {};
  if (key === 'val') {
    if (!d.parts || !d.parts.length) return T('가용 지표 없음');
    return d.parts.map(pt => `${pt.k} ${pt.v}${pt.u ? T(pt.u) : ''}`).join(' · ');
  }
  if (key === 'trend') {
    if (!isNum(d.dev)) return T('차트 데이터 부족');
    const pv = (v) => isNum(v) ? aopPrice(it, v) : '–';
    const out = [`MA5 ${pv(d.m5)}`, `MA20 ${pv(d.m20)}`, `${T('20일선 이격')} ${pctText(d.dev)}`];
    if (isNum(d.slope)) out.push(`${T('20일선 기울기')} ${pctText(d.slope)} ${T(aiSlopeWord(d.slope))}`);   /* v4.12.10 · 단일 판정 함수 */
    return out.join(' · ');
  }
  if (key === 'heat') {
    if (!isNum(d.rsi)) return T('차트 데이터 부족');
    return `RSI ${d.rsi.toFixed(1)}${d.rsiW ? ' (' + T(d.rsiW) + ')' : ''} · MACD ${d.macdW ? T(d.macdW) : '–'}` +
      `${isNum(d.pb) ? ' · ' + T('볼린저') + ' ' + Math.round(d.pb * 100) + '%' : ''}` +
      `${isNum(d.vr) ? ' · ' + T('거래량') + ' ' + d.vr.toFixed(1) + T('배') : ''}`;
  }
  if (key === 'news') {
    const base = d.n ? `${T('관련 기사')} ${d.n} · ${T('호재')} ${d.pos} · ${T('악재')} ${d.neg}` : T('최근 직접 기사 없음');
    const top = String((d.tops && d.tops[0]) || d.top || '').trim().slice(0, 70);
    return top ? `${base} — ${aiHeadline(top, aiOpLang())}` : base;
  }
  return '';
}
const AI_CAP_W = 2160;
function aiBandColor(th, band) { return band === 'good' ? th.accent : band === 'mid' ? '#f0b90b' : (th.light ? '#d92d3f' : '#ff6b6b'); }
function capAiImage() {
  const r = AI.res;
  if (!r) return null;
  const it = r.it;
  const T = AI_TXT;
  const q = state.quotes[it.id] || {};
  const ch = changePair(it, q);
  const th = capTheme(), W = CAP.W, pad = CAP.pad, inner = W - pad * 2;
  const S = AI_CAP_W / W;   /* v4.12.7 · 420 논리 px × 5.142857 = 2160 px (2배 초고화질) */

  /* ── 1) 먼저 재기 — 글줄 수만큼 높이가 늘어난다 ── */
  const mctx = document.createElement('canvas').getContext('2d');
  const wrap = (txt, w, size, weight) => {
    if (!txt) return [];
    capF(mctx, size, weight);
    return capWrap(mctx, txt, w);
  };
  const items = AI_ITEMS.map((itm) => {
    const d = r[itm.key];
    const band = aiBandOf(d.score);
    const word = aiItemWord(d.score, itm);
    const lines = wrap(aiTipText(r, itm.key) || '', inner, 9.5, 650);
    return { key: itm.key, label: itm.label, d, band, word, lines, h: 40 + lines.length * 13 };
  });
  const core = aiCoreComment(r);
  const coreRows = core.lines.map((ln) => {
    capF(mctx, 9.2, 800);
    const kw = Math.max(76, mctx.measureText(ln.k).width + 12);
    const lines = wrap(aiPlain(ln.t), inner - (10 + kw + 8 + 10), 10.2, 650);
    return { k: ln.k, kw, lines, h: Math.max(20, lines.length * 13.5) + 9 };
  });
  const coreH = coreRows.reduce((a, x) => a + x.h, 0);
  const boxH = coreH + 12;

  const itemsH = items.reduce((a, x) => a + x.h, 0);
  const scaleH = 20;
  const techH = 196;
  const gapTech = r.tech ? 4 + 18 + 8 + techH + 10 : 0;
  const gapCore = 4 + 18 + 10 + boxH;
  const headH = pad + 32 + 18 + 42 + 96;
  const gapFoot = 8 + 22 + 20;
  const H = Math.round(headH + scaleH + itemsH + gapTech + gapCore + gapFoot);

  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const bgG = ctx.createLinearGradient(0, 0, 0, H);
  bgG.addColorStop(0, th.card); bgG.addColorStop(1, th.bg);
  ctx.fillStyle = bgG; ctx.fillRect(0, 0, W, H);

  let y = pad;
  capBrand(ctx, th, pad, W - pad, y);
  y += 32;
  capDivider(ctx, th, pad, W - pad, y - 8);
  y += 18;

  /* 제목 · 종목명 */
  capF(ctx, 16, 800); ctx.fillStyle = th.tx;
  ctx.fillText(T('AI 종합 분석'), pad, y + 7);
  const cf = capFit(ctx, nm(it), inner - 128, 23, 800, 12);
  capF(ctx, cf.size, 800); ctx.fillStyle = th.tx; ctx.textAlign = 'right';
  ctx.fillText(cf.text, W - pad, y + 12);
  ctx.textAlign = 'left';
  {
    const codeTxt = [it.tk || it.id, it.badge || ''].filter(Boolean).join(' · ');
    capF(ctx, 11, 800);
    const cw = ctx.measureText(codeTxt).width + 16;
    const chTop = y + 19;
    roundRect(ctx, W - pad - cw, chTop, cw, 18, 9);
    ctx.fillStyle = th.light ? 'rgba(79,124,255,.10)' : 'rgba(88,120,255,.17)';
    ctx.fill();
    ctx.strokeStyle = th.light ? 'rgba(79,124,255,.30)' : 'rgba(120,150,255,.32)';
    ctx.lineWidth = 1; ctx.stroke();
    ctx.fillStyle = th.light ? '#2b56d6' : '#a9bcff';
    ctx.fillText(codeTxt, W - pad - cw + 8, chTop + 13);
  }
  y += 42;

  /* 종합 점수 링 + 상태(양호/보통/주의) + 한 줄 판단 + 현재가 */
  const cx = pad + 48, cy = y + 46, rad = 38;
  const g = aiGradeOf(r.overall);
  const rc = aiBandColor(th, g.cls);
  ctx.save();
  ctx.lineWidth = 9; ctx.lineCap = 'round';
  ctx.strokeStyle = th.line;
  ctx.beginPath(); ctx.arc(cx, cy, rad, -Math.PI / 2, Math.PI * 1.5); ctx.stroke();
  ctx.strokeStyle = rc;
  ctx.beginPath(); ctx.arc(cx, cy, rad, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * (aiClamp(r.overall, 0, 100) / 100)); ctx.stroke();
  ctx.restore();
  ctx.textAlign = 'center';
  capF(ctx, 30, 800); ctx.fillStyle = th.tx;
  ctx.fillText(String(r.overall), cx, cy + 5);
  capF(ctx, 9.5, 700); ctx.fillStyle = th.tx3;
  ctx.fillText('/100', cx, cy + 19);
  ctx.textAlign = 'left';
  const tx = cx + rad + 16;
  /* 상태 배지(양호/보통/주의) */
  const glTxt = T(g.label);
  capF(ctx, 11, 800);
  const glW = ctx.measureText(glTxt).width + 16;
  roundRect(ctx, tx, cy - 32, glW, 19, 9.5);
  ctx.fillStyle = withAlpha(rc, 0.16); ctx.fill();
  ctx.strokeStyle = withAlpha(rc, 0.42); ctx.lineWidth = 1; ctx.stroke();
  ctx.fillStyle = rc; ctx.fillText(glTxt, tx + 8, cy - 19);
  /* 한 줄 판단 — 점수 분포 반영 */
  const sumF = capFit(ctx, aiSummary(r), W - pad - tx, 12.5, 800, 8.5);
  capF(ctx, sumF.size, 800); ctx.fillStyle = th.tx;
  ctx.fillText(sumF.text, tx, cy + 1);
  /* 현재가 · 등락 한 줄 + 그 아래 작은 기준 줄 — 오른쪽 시각과 겹치지 않게 분리 */
  const prf = capFit(ctx, aopPrice(it, q.p), W - pad - tx - 64, 17, 800, 11);
  capF(ctx, prf.size, 800); ctx.fillStyle = capColor(ch.cls, th);
  ctx.fillText(prf.text, tx, cy + 21);
  const prW = ctx.measureText(prf.text).width;
  const chF = capFit(ctx, `${ch.abs}${ch.pct ? '  ' + ch.pct : ''}`, Math.max(40, W - pad - tx - prW - 10), 11.5, 800, 8);
  capF(ctx, chF.size, 800); ctx.fillStyle = capColor(ch.cls, th);
  ctx.fillText(chF.text, tx + prW + 8, cy + 21);
  capF(ctx, 9.5, 700); ctx.fillStyle = th.tx3;
  ctx.fillText(`${T('4개 항목 평균')} · ${r.daily ? T('일봉 기준') : tfLabel(r.range)} · ${(window.ML && ML.barsLabel) ? ML.barsLabel(r.bars) : r.bars}`, tx, cy + 38);
  ctx.textAlign = 'left';
  y += 96;

  /* 점수 기준 1줄 — 높을수록 유리 · 0~100점 */
  capF(ctx, 10, 800); ctx.fillStyle = th.tx2;
  ctx.fillText(T('높을수록 유리 · 0~100점'), pad, y + 2);
  capF(ctx, 9, 650); ctx.fillStyle = th.tx3; ctx.textAlign = 'right';
  ctx.fillText(T('70+ 양호 · 45~69 보통 · 44↓ 주의'), W - pad, y + 2);
  ctx.textAlign = 'left';
  y += scaleH;

  /* 4개 항목 — 상태 배지 + 점수 + 게이지 + 한 줄 지표 */
  items.forEach((x) => {
    const d = x.d;
    const col = aiBandColor(th, x.band);
    capF(ctx, 12, 750); ctx.fillStyle = th.tx2;
    ctx.fillText(T(x.label), pad, y + 12);
    capF(ctx, 13, 800); ctx.fillStyle = th.tx; ctx.textAlign = 'right';
    ctx.fillText(String(d.score), W - pad, y + 12);
    const sw = ctx.measureText(String(d.score)).width;
    capF(ctx, 9, 800);
    const bt = x.word, bw = ctx.measureText(bt).width + 12;
    const bx = W - pad - sw - 8 - bw;
    roundRect(ctx, bx, y - 1, bw, 16, 8);
    ctx.fillStyle = withAlpha(col, 0.16); ctx.fill();
    ctx.strokeStyle = withAlpha(col, 0.40); ctx.lineWidth = 1; ctx.stroke();
    ctx.fillStyle = col; ctx.textAlign = 'left';
    ctx.fillText(bt, bx + 6, y + 10.5);
    roundRect(ctx, pad, y + 19, inner, 6, 3);
    ctx.fillStyle = th.line; ctx.fill();
    roundRect(ctx, pad, y + 19, Math.max(3, inner * aiClamp(d.score, 0, 100) / 100), 6, 3);
    ctx.fillStyle = col; ctx.fill();
    capF(ctx, 9.5, 650); ctx.fillStyle = th.tx3;
    x.lines.forEach((ln, i) => ctx.fillText(ln, pad, y + 38 + i * 13));
    y += x.h;
  });

  /* 📈 AI 기술적 차트 */
  if (r.tech) {
    y += 4;
    capDivider(ctx, th, pad, W - pad, y - 2);
    y += 18;
    capF(ctx, 12, 800); ctx.fillStyle = th.tx;
    ctx.fillText(T('AI 기술적 차트'), pad, y);
    capF(ctx, 9.5, 650); ctx.fillStyle = th.tx3; ctx.textAlign = 'right';
    ctx.fillText(T(r.tech && r.tech.trendMid ? '장기·중기·단기 추세선 · 지지/저항' : '장기·단기 추세선 · 지지/저항'), W - pad, y);
    ctx.textAlign = 'left';
    y += 8;
    roundRect(ctx, pad, y, inner, techH, 10);
    ctx.fillStyle = th.panel; ctx.fill();
    ctx.strokeStyle = th.line; ctx.lineWidth = 1; ctx.stroke();
    ctx.save();
    roundRect(ctx, pad, y, inner, techH, 10); ctx.clip();
    try {
      const tmp2 = document.createElement('canvas');
      if (aiTechDraw(tmp2, inner, techH, S, r)) ctx.drawImage(tmp2, pad, y, inner, techH);
    } catch (_) {}
    ctx.restore();
    y += techH + 10;
  }

  /* 💡 AI 핵심 코멘트 — 4줄 */
  y += 4;
  capDivider(ctx, th, pad, W - pad, y - 2);
  y += 18;
  capF(ctx, 12, 800); ctx.fillStyle = th.tx;
  ctx.fillText(T('AI 핵심 코멘트'), pad, y);
  y += 10;
  roundRect(ctx, pad, y, inner, boxH, 9);
  ctx.fillStyle = withAlpha(th.accent, 0.09); ctx.fill();
  ctx.strokeStyle = withAlpha(th.accent, 0.30); ctx.lineWidth = 1; ctx.stroke();
  let oy = y + 8;
  coreRows.forEach((row) => {
    capF(ctx, 9.2, 800);
    roundRect(ctx, pad + 10, oy + 2, row.kw, 17, 5.5);
    ctx.fillStyle = withAlpha(th.accent, 0.20); ctx.fill();
    ctx.fillStyle = th.light ? '#2b56d6' : '#9db6ff';
    ctx.fillText(row.k, pad + 16, oy + 14);
    capF(ctx, 10.2, 650); ctx.fillStyle = th.tx2;
    const lx = pad + 10 + row.kw + 8;
    row.lines.forEach((ln, i) => ctx.fillText(ln, lx, oy + 14 + i * 13.5));
    oy += row.h;
  });
  y += boxH;

  /* 유의문구 · 워터마크 */
  y += 8;
  capF(ctx, 9, 650); ctx.fillStyle = th.tx3;
  ctx.fillText(T('참고용 데이터 분석이며 투자 권유가 아닙니다'), pad, y + 2);
  y += 22;
  capDivider(ctx, th, pad, W - pad, y - 6);
  capWatermark(ctx, th, pad, W - pad, y + 8);

  const stamp = capFileStamp();
  return {
    cv,
    name: `market-live-ai-${it.id}-${stamp}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${nm(it)} ${T('AI 종합 분석')} ${r.overall}/100 (${T(g.label)})\n${aiSummary(r)}\n${CAP_SITE}`,
  };
}

async function doAiShare() {
  if (!AI.res) { toast('먼저 AI 분석을 실행해 주세요'); return; }
  try { if (document.fonts && document.fonts.ready) await document.fonts.ready; } catch (_) {}
  let out = null;
  try { out = capAiImage(); } catch (e) { console.warn('ai capture failed', e); }
  if (!out) { toast('리포트 이미지를 만들지 못했어요 · 다시 시도해 주세요'); return; }
  const blob = await new Promise((res) => { try { out.cv.toBlob(res, 'image/png'); } catch (_) { res(null); } });
  if (!blob) { toast('이미지를 만들지 못했어요 · 다시 시도해 주세요'); return; }
  openCapModal(blob, out.name, out.text, out.cv);
}

/* ───────── v4.2.3 · 원클릭 캡처 & 단톡방 공유 ─────────
   html2canvas 같은 외부 스크립트를 쓰지 않는다. 지금 화면의 데이터(state.quotes·
   state.sparks)와 차트 Canvas를 같은 코드(drawChart)로 다시 그려 공유용 PNG 한 장을
   합성하므로 DOM 캡처에서 생기는 CORS·폰트·잘림 오류가 생길 자리가 없다.
   v4.8.7 · 모바일 세로모드 표준 — 논리 폭 420px, 2.5배(1050px) 고화질, 최소 세로 비율 H≥W×1.25(525px). */
const CAP = { W:420, S:2.5, pad:20, blob:null, url:'', dataUrl:'', name:'', text:'', items:[] };
const CAP_MIN_H = Math.ceil(CAP.W * 1.25);   /* v4.8.7 · 어떤 캡처든 가로보다 세로가 긴 세로 카드 보장 */
const CAP_FONT = 'Pretendard, "Pretendard Variable", -apple-system, "Noto Sans KR", sans-serif';
const CAP_SITE = 'marketlive.kr';

function capTheme() {
  const light = (document.documentElement.dataset.theme || 'dark') === 'light';
  return {
    light,
    bg: light ? '#e9edf4' : '#080b11',
    card: light ? '#ffffff' : '#111823',
    panel: light ? '#f7f9fc' : '#0d121b',
    line: light ? '#e6eaf1' : '#1f2937',
    tx: light ? '#0f172a' : '#eef2f9',
    tx2: light ? '#5a6577' : '#98a3b6',
    tx3: light ? '#8b95a7' : '#66717f',
    up: cssVar('--up') || '#f6465d',
    down: cssVar('--down') || '#2f7cf6',
    flat: cssVar('--flat') || '#8b95a7',
    accent: cssVar('--accent') || '#4f7cff',
    trp: cssVar('--tr-p') || '#FBBF24',
    trf: cssVar('--tr-f') || '#F6465D',
    tro: cssVar('--tr-o') || '#38BDF8',
  };
}
const capColor = (cls, T) => (cls === 'up' ? T.up : cls === 'down' ? T.down : T.flat);
const capF = (ctx, size, weight = 700) => { ctx.font = `${weight} ${size}px ${CAP_FONT}`; };
function capFit(ctx, text, maxW, size, weight = 800, min = 9) {
  let s = size;
  ctx.font = `${weight} ${s}px ${CAP_FONT}`;
  while (s > min && ctx.measureText(text).width > maxW) { s -= 0.5; ctx.font = `${weight} ${s}px ${CAP_FONT}`; }
  let t = String(text);
  if (ctx.measureText(t).width > maxW) {
    while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1);
    t += '…';
  }
  return { text:t, size:s, weight };
}
/* 캔버스 줄바꿈 — 공백 단위로 접고, 한 덩어리가 폭을 넘으면(CJK 등) 글자 단위로 나눈다 */
function capWrap(ctx, text, maxW) {
  const out = [];
  const words = String(text || '').split(/\s+/).filter(Boolean);
  let cur = '';
  const breakWord = (w) => {
    for (const ch of Array.from(w)) {
      if (cur && ctx.measureText(cur + ch).width > maxW) { out.push(cur); cur = ''; }
      cur += ch;
    }
  };
  for (const w of words) {
    const cand = cur ? cur + ' ' + w : w;
    if (ctx.measureText(cand).width <= maxW) { cur = cand; continue; }
    if (cur) { out.push(cur); cur = ''; }
    if (ctx.measureText(w).width <= maxW) cur = w; else breakWord(w);
  }
  if (cur) out.push(cur);
  return out;
}
function capStamp() {
  const d = new Date();
  return `${d.getMonth() + 1}/${d.getDate()} ${clockFmt.format(d)}`;
}
function capFileStamp() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}`;
}
/* v4.11.7 · 최종 확정 로고(라이브 링 + 3바 + 빨간 점) — v480_widgets.js 의 window.__ML_MARK 를 그대로 쓴다 */
function capLogo(ctx, x, y) {
  try {
    if (window.__ML_MARK) {
      /* v4.12.5 · 최종 로고(앱 헤더와 같은 icons/icon-192.png 라이브 링)를 그대로 — 별도 원형 배지 없이 */
      window.__ML_MARK(ctx, x + 10.5, y + 10.5, 9.0, false);
      return;
    }
  } catch (_) {}
  ctx.save();
  ctx.beginPath(); ctx.arc(x + 10, y + 10, 4, 0, Math.PI * 2); ctx.fillStyle = '#F5C45B'; ctx.fill();
  ctx.restore();
}
function capDivider(ctx, T, x1, x2, y) {
  ctx.save();
  ctx.strokeStyle = T.line; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(x1, Math.round(y) + 0.5); ctx.lineTo(x2, Math.round(y) + 0.5); ctx.stroke();
  ctx.restore();
}
function capBrand(ctx, T, x, rightX, y) {
  capLogo(ctx, x, y);
  capF(ctx, 14, 800); ctx.fillStyle = T.tx; ctx.textAlign = 'left';
  ctx.fillText(window.ML ? ML.brand() : '마켓라이브', x + 27, y + 15.5);
  capF(ctx, 10.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'right';
  ctx.fillText(`${capStamp()} KST`, rightX, y + 15);
  ctx.textAlign = 'left';
}
function capChip(ctx, T, x, y, text, kind) {
  const h = 20;
  capF(ctx, 10.5, 800);
  const w = ctx.measureText(text).width + 16;
  roundRect(ctx, x, y, w, h, 7);
  if (kind === 'accent') { ctx.fillStyle = withAlpha(T.accent, 0.16); ctx.fill(); ctx.strokeStyle = withAlpha(T.accent, 0.44); }
  else { ctx.fillStyle = T.panel; ctx.fill(); ctx.strokeStyle = T.line; }
  ctx.lineWidth = 1; ctx.stroke();
  ctx.fillStyle = kind === 'accent' ? (T.light ? '#2b56d6' : '#9db6ff') : T.tx2;
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.fillText(text, x + 8, y + h / 2 + 0.5);
  ctx.textBaseline = 'alphabetic';
  return w;
}
function capTag(ctx, T, x, yTop, text, tone) {
  const h = 18;
  capF(ctx, 10, 800);
  const w = ctx.measureText(text).width + 12;
  const col = tone === 'nxt' ? '#8b5cf6' : tone === 'open' ? T.accent : T.tx3;
  roundRect(ctx, x, yTop, w, h, 5);
  ctx.fillStyle = withAlpha(col, 0.16); ctx.fill();
  ctx.strokeStyle = withAlpha(col, 0.42); ctx.lineWidth = 1; ctx.stroke();
  ctx.fillStyle = tone === 'nxt' ? (T.light ? '#6d28d9' : '#c4b5fd') : tone === 'open' ? T.accent : T.tx2;
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  ctx.fillText(text, x + 6, yTop + h / 2 + 0.5);
  ctx.textBaseline = 'alphabetic';
  return w;
}
function capWatermark(ctx, T, x1, x2, base) {
  const lTxt = window.ML ? ML.t('마켓라이브 · 실시간 증시') : '마켓라이브 · 실시간 증시';
  const url = CAP_SITE;
  const rTxt = '🌐 ' + url;
  /* v4.8.7 · 420px 폭에서도 좌우 문구가 절대 겹치지 않게 — 두 폭의 합이 남는 자리를 넘으면 함께 줄인다 */
  const budget = (x2 - x1) - 8;
  let ls = 11, rs = 12.5;
  capF(ctx, ls, 800); let lw = ctx.measureText(lTxt).width;
  capF(ctx, rs, 800); let rw = ctx.measureText(rTxt).width;
  for (let i = 0; i < 12 && lw + rw > budget && (ls > 8.2 || rs > 9.2); i++) {
    const k = Math.max(0.72, (budget / (lw + rw)) * 0.97);
    ls = Math.max(8.2, ls * k); rs = Math.max(9.2, rs * k);
    capF(ctx, ls, 800); lw = ctx.measureText(lTxt).width;
    capF(ctx, rs, 800); rw = ctx.measureText(rTxt).width;
  }
  capF(ctx, ls, 800); ctx.fillStyle = T.tx2; ctx.textAlign = 'left';
  const lf = capFit(ctx, lTxt, Math.min(lw + 1, Math.max(40, budget - rw - 6)), ls, 800, 7.5);
  ctx.font = `800 ${lf.size}px ${CAP_FONT}`;
  ctx.fillText(lf.text, x1, base);
  /* v4.6.0 · 주소는 누가 봐도 링크로 — 지구본 + 밝은 파랑(#60A5FA) + 밑줄 */
  const rf = capFit(ctx, rTxt, Math.max(60, budget - ctx.measureText(lf.text).width - 6), rs, 800, 7.5);
  ctx.font = `800 ${rf.size}px ${CAP_FONT}`;
  ctx.textAlign = 'right';
  ctx.fillStyle = '#60A5FA';
  ctx.fillText(rf.text, x2, base);
  const uw = ctx.measureText(rf.text.endsWith(url) ? url : rf.text).width;
  ctx.strokeStyle = 'rgba(96,165,250,.9)'; ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x2 - uw, Math.round(base + 3) + 0.5); ctx.lineTo(x2, Math.round(base + 3) + 0.5); ctx.stroke();
  ctx.textAlign = 'left';
}
/* v4.9.9d · 캡처 카드 미니 선 그래프 — 상승=빨강 · 하락=파랑 선 + 옅은 그라데이션 채움 + 마지막 점 도트.
   opt: { lw 선 두께(기본 2) · r 상하 여백(점 반지름, 기본 3) } */
function capSpark(ctx, vals, cls, T, x, y, w, h, opt) {
  if (!vals || vals.length < 3 || !(w > 8)) return;
  const min0 = Math.min(...vals), max0 = Math.max(...vals);
  const pad = (max0 - min0) * 0.14 || Math.abs(max0) * 0.002 || 1;
  const min = min0 - pad, max = max0 + pad, span = (max - min) || 1;
  const col = capColor(cls, T);
  const lw = (opt && opt.lw) || 2;
  const m = Math.max((opt && opt.r) || 3, lw);
  const step = w / (vals.length - 1);
  const pts = vals.map((v, i) => [x + i * step, y + h - m - ((v - min) / span) * Math.max(2, h - m * 2)]);
  ctx.save();
  const g = ctx.createLinearGradient(0, y, 0, y + h);
  g.addColorStop(0, withAlpha(col, 0.26)); g.addColorStop(1, withAlpha(col, 0));
  ctx.beginPath(); ctx.moveTo(pts[0][0], y + h);
  pts.forEach(p => ctx.lineTo(p[0], p[1]));
  ctx.lineTo(pts[pts.length - 1][0], y + h); ctx.closePath();
  ctx.fillStyle = g; ctx.fill();
  ctx.beginPath();
  pts.forEach((p, i) => { if (i) ctx.lineTo(p[0], p[1]); else ctx.moveTo(p[0], p[1]); });
  ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
  /* v4.9.9d · 마지막 점 도트 — 지금 값이 어디서 끝나는지 한눈에 */
  const last = pts[pts.length - 1];
  ctx.beginPath(); ctx.fillStyle = col; ctx.arc(last[0], last[1], Math.max(1.5, lw * 0.78), 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}
/* v4.9.9g · 캡처 카드 세션 배지(야간 마감 / 주간 마감) — 왼쪽 x 에서 그린 뒤 오른쪽 끝 좌표를 돌려준다 */
function capSessBadge(ctx, T, text, x, yTop, h, tone) {
  if (!text) return x;
  const hh = h || 13;
  const fsz = Math.round(hh * 0.64 * 10) / 10;
  ctx.save();
  ctx.font = `800 ${fsz}px ${CAP_FONT}`;
  const w = Math.ceil(ctx.measureText(text).width) + 8;
  roundRect(ctx, x, yTop, w, hh, 4);
  const col = tone === 'gold' ? '#f2c45c' : T.tx3;
  ctx.fillStyle = withAlpha(col, 0.16); ctx.fill();
  ctx.strokeStyle = withAlpha(col, 0.5); ctx.lineWidth = 0.8; ctx.stroke();
  ctx.fillStyle = col; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(text, x + w / 2, yTop + hh / 2 + 0.4);
  ctx.restore();
  return x + w;
}
function capSessW(ctx, text, h) {
  if (!text) return 0;
  const fsz = Math.round((h || 13) * 0.64 * 10) / 10;
  ctx.save(); ctx.font = `800 ${fsz}px ${CAP_FONT}`;
  const w = Math.ceil(ctx.measureText(text).width) + 8; ctx.restore();
  return w;
}

/* 상세 차트 캡처 — 종목·가격·주기·차트·생성 시각을 한 장으로 */
function capChartImage() {
  const it = CH.item;
  if (!it) return null;
  /* v4.9.6 · 🌙 해외 추정가 차트 캡처는 추정가 전용 다름&골드 카드로 */
  if (it.cat === 'ovref') return capOvChartImage(it);
  if (!CH.candles || CH.candles.length < 2 || !CH.view) return null;
  const T = capTheme(), S = CAP.S, W = CAP.W, pad = CAP.pad, inner = W - pad * 2;
  const q = state.quotes[it.id] || {};
  const ch = changePair(it, q);
  const st = marketState(it);
  const nx = nxtLive(it);
  /* v4.8.7 · 세로 카드 — 차트 340/320px + 아래 2×2 시세 요약 카드 (420×~660, 1050×~1650) */
  const chartH = chartSubCount() ? 340 : 320;
  const SUM_H = 2 * 42 + 6;                    /* 2×2 요약 카드: 카드 42 + 간격 6 */
  const H = pad + 30 + 16 + 34 + 46 + 30 + chartH + 10 + SUM_H + 14 + 26 + 22;

  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';

  // 바탕 — 위는 카드색, 아래로 살짝 어두워지는 결
  const bgG = ctx.createLinearGradient(0, 0, 0, H);
  bgG.addColorStop(0, T.card); bgG.addColorStop(1, T.bg);
  ctx.fillStyle = bgG; ctx.fillRect(0, 0, W, H);

  let y = pad;
  capBrand(ctx, T, pad, W - pad, y);
  y += 30;
  capDivider(ctx, T, pad, W - pad, y - 6);
  y += 16;

  // 종목명 · 심볼 · NXT/세션 배지
  const nameBase = y + 24;
  const tagTxt = nx ? nxtLabel(nx) : (st.label + ((futSessOf(q) === 'night_close' && q.lastTradeAt) ? ' · ' + futTmTxt(q.lastTradeAt) : ''));
  capF(ctx, 10, 800); const tagW = ctx.measureText(tagTxt).width + 12;
  capF(ctx, 10.5, 700); const tkW = ctx.measureText(it.tk).width;
  const nf = capFit(ctx, nm(it), inner - tkW - tagW - 22, 25, 800, 12.5);
  ctx.font = `800 ${nf.size}px ${CAP_FONT}`;
  ctx.fillStyle = T.tx;
  ctx.fillText(nf.text, pad, nameBase);
  let x = pad + ctx.measureText(nf.text).width + 8;
  capF(ctx, 10.5, 700); ctx.fillStyle = T.tx3;
  ctx.fillText(it.tk, x, nameBase - 1);
  x += tkW + 8;
  capTag(ctx, T, x, nameBase - 15, tagTxt, nx ? 'nxt' : st.cls);
  y += 34;

  // 현재가 · 전일대비(등락폭+률)
  const priceBase = y + 34;
  const priceTxt = isNum(q.p) ? (PRE[it.unit] || '') + fmt(q.p, dpOf(it, q.p)) : '–';
  const suf = SUF[it.unit] || '';
  let ps = 38;
  capF(ctx, ps, 800);
  while (ps > 22 && ctx.measureText(priceTxt).width > inner - 170) { ps -= 1; ctx.font = `800 ${ps}px ${CAP_FONT}`; }
  ctx.fillStyle = isNum(q.p) ? capColor(ch.cls, T) : T.tx3;
  ctx.fillText(priceTxt, pad, priceBase);
  let pxW = ctx.measureText(priceTxt).width;
  if (suf) {
    capF(ctx, 15, 700); ctx.fillStyle = T.tx2;
    ctx.fillText(suf, pad + pxW + 3, priceBase);
    pxW += ctx.measureText(suf).width + 4;
  }
  if (isNum(q.p)) {
    const chTxt = `${ch.abs}${ch.pct ? '  ' + ch.pct : ''}`;
    const cf = capFit(ctx, chTxt, W - pad - (pad + pxW + 10), 15.5, 800, 9.5);
    capF(ctx, cf.size, 800); ctx.fillStyle = capColor(ch.cls, T);
    ctx.fillText(cf.text, pad + pxW + 10, priceBase - 3);
  }
  y += 46;

  // 주기 · 형식 · 보조지표 칩
  const chipTop = y + 3;
  let cx = pad;
  const chip = (txt, kind) => {
    capF(ctx, 10.5, 800);
    const tw = ctx.measureText(txt).width + 16;
    if (cx + tw > W - pad) return;
    cx += capChip(ctx, T, cx, chipTop, txt, kind) + 6;
  };
  chip(tfLabel(CH.range), 'accent');
  chip(window.ML ? ML.t(effectiveType() === 'line' || CH.lineOnly ? '선차트' : '봉차트') : (effectiveType() === 'line' || CH.lineOnly ? '선차트' : '봉차트'), 'plain');
  const inds = [];
  const TXT = (s) => (window.ML ? ML.t(s) : s);
  if (CH.ind.ma) inds.push(TXT('이평선'));
  if (CH.ind.bb) inds.push(TXT('볼린저'));
  if (CH.ind.vol) inds.push(TXT('거래량'));
  if (CH.ind.rsi) inds.push('RSI');
  if (CH.ind.macd) inds.push('MACD');
  if (inds.length) chip(inds.join(' · '), 'plain');
  y += 30;

  // 차트 — 화면과 같은 상태(CH.view·보조지표)를 오프스크린 캔버스에 그대로 다시 그린다
  const chartY = y;
  ctx.save();
  roundRect(ctx, pad, chartY, inner, chartH, 14);
  ctx.fillStyle = T.panel; ctx.fill();
  ctx.clip();
  const tmp = document.createElement('canvas');
  /* v4.8.7 · 좌우 6px 안쪽 여백 — 420px 폭에서도 첫·마지막 X축 날짜 라벨이 둥근 모서리에 잘리지 않는다 */
  const inset = 6, tmpW = inner - inset * 2;
  tmp.width = Math.round(tmpW * S); tmp.height = Math.round(chartH * S);
  const prevHover = CH.hover, prevSel = CH.drawSel;
  CH.hover = null; CH.drawSel = null;
  try { drawChart({ canvas: tmp, W: tmpW, H: chartH, dpr: S }); } catch (_) {}
  CH.hover = prevHover; CH.drawSel = prevSel;
  try { ctx.drawImage(tmp, pad + inset, chartY, tmpW, chartH); } catch (_) {}
  ctx.restore();
  roundRect(ctx, pad + 0.5, chartY + 0.5, inner - 1, chartH - 1, 14);
  ctx.strokeStyle = T.line; ctx.lineWidth = 1; ctx.stroke();
  y += chartH + 10;

  /* v4.8.7 · 핵심 시세 요약 2×2 — 시가·고가·저가·전일종가 (없으면 마지막 봉 값으로 대체) */
  {
    const lastC = CH.candles[CH.candles.length - 1] || {};
    const pickV = (a, b) => (isNum(a) ? a : (isNum(b) ? b : NaN));
    const sumCards = [
      [TXT('시가'), pickV(q.open, lastC.o)],
      [TXT('고가'), pickV(q.high, lastC.h)],
      [TXT('저가'), pickV(q.low, lastC.l)],
      [TXT('전일종가'), pickV(q.prev, NaN)],
    ];
    const gW = (inner - 6) / 2, gH = 42;
    sumCards.forEach(([lab, val], i) => {
      const gx = pad + (i % 2) * (gW + 6), gy = y + Math.floor(i / 2) * (gH + 6);
      roundRect(ctx, gx + 0.5, gy + 0.5, gW - 1, gH - 1, 9);
      ctx.fillStyle = T.panel; ctx.fill();
      ctx.strokeStyle = T.line; ctx.lineWidth = 1; ctx.stroke();
      capF(ctx, 9, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
      ctx.fillText(lab, gx + 10, gy + 14);
      const vtxt = isNum(val) ? pricePlain(it, val) : '–';
      const vf = capFit(ctx, vtxt, gW - 20, 13.5, 800, 9);
      capF(ctx, vf.size, 800); ctx.fillStyle = isNum(val) ? T.tx : T.tx3;
      ctx.fillText(vf.text, gx + 10, gy + 33);
    });
    y += SUM_H;
  }

  // 차트 출처·구간
  const footBase = y + 14;
  capF(ctx, 10, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
  // CH.src 는 이미 "네이버 일봉 · 일봉"처럼 주기를 포함한다 — 같은 주기를 두 번 쓰지 않는다
  const rlbl = ' · ' + tfLabel(CH.range);
  let srcTxt = CH.src || tfLabel(CH.range);
  if (srcTxt.endsWith(rlbl)) srcTxt = srcTxt.slice(0, -rlbl.length);
  const leftSrc = [srcTxt, (window.ML ? ML.barsLabel(CH.candles.length) : `${CH.candles.length}봉`)].join(' · ');
  const rl = $('#chartRange');
  let rightW = 0;
  if (rl && rl.textContent) { capF(ctx, 10, 700); rightW = ctx.measureText(rl.textContent).width + 10; }
  const lf = capFit(ctx, leftSrc, inner - rightW, 10, 700, 8);
  capF(ctx, lf.size, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
  ctx.fillText(lf.text, pad, footBase);
  if (rl && rl.textContent) { capF(ctx, 10, 700); ctx.textAlign = 'right'; ctx.fillText(rl.textContent, W - pad, footBase); ctx.textAlign = 'left'; }

  // 워터마크
  const wmBase = footBase + 26;
  capDivider(ctx, T, pad, W - pad, wmBase - 16);
  capWatermark(ctx, T, pad, W - pad, wmBase);

  const stamp = capFileStamp();
  return {
    cv,
    name: `market-live-${it.id}-${CH.range}-${stamp}.png`,
    text: `${ML.brand()} · ${nm(it)} ${tfLabel(CH.range)}\n${CAP_SITE}`,
  };
}

/* 메인 목록 캡처 — 지금 탭의 종목을 2열 카드로 */
function capCell(ctx, T, it, x, y, w, h) {
  const q = state.quotes[it.id];
  const ch = changePair(it, q);
  roundRect(ctx, x + 0.5, y + 0.5, w - 1, h - 1, 12);
  ctx.fillStyle = T.panel; ctx.fill();
  ctx.strokeStyle = T.line; ctx.lineWidth = 1; ctx.stroke();

  /* v4.9.9d · 종목명과 오른쪽 가격 사이 빈 공간에 일일 흐름 스파크라인을 길게 채운다(긴 이름은 괄호 표기를 줄여 온전히) */
  const spark = state.sparks[it.id];
  const hasSp = !!(spark && spark.length > 2);
  const maxNW = w - 20 - (hasSp ? 60 : 0);            // 스파크라인 최소 44px 자리는 남긴다
  const fullName = nm(it);
  let nf = capFit(ctx, fullName, maxNW, 12.5, 800, 10);
  if (nf.text.endsWith('…') && /\([^)]*\)\s*$/.test(fullName)) {
    const shortName = fullName.replace(/\s*\([^)]*\)\s*$/, '').trim();
    const nf2 = capFit(ctx, shortName, maxNW, 12.5, 800, 10);
    if (nf2.text && !nf2.text.endsWith('…')) nf = nf2;
  }
  ctx.font = `800 ${nf.size}px ${CAP_FONT}`;
  ctx.fillStyle = T.tx; ctx.textAlign = 'left';
  ctx.fillText(nf.text, x + 10, y + 22);
  if (hasSp) {
    const sx = x + 10 + ctx.measureText(nf.text).width + 10, ex = x + w - 10;
    if (ex - sx >= 24) capSpark(ctx, spark, ch.cls, T, sx, y + 8, ex - sx, 20);
  }

  const priceTxt = isNum(q && q.p) ? (PRE[it.unit] || '') + fmt(q.p, dpOf(it, q.p)) + (SUF[it.unit] || '') : '–';
  const pf = capFit(ctx, priceTxt, w - 20 - 70, 14.5, 800, 10);
  ctx.font = `800 ${pf.size}px ${CAP_FONT}`;
  ctx.fillStyle = isNum(q && q.p) ? capColor(ch.cls, T) : T.tx3;
  ctx.fillText(pf.text, x + 10, y + 46);
  const priceW2 = ctx.measureText(pf.text).width;

  const cht = ch.pct || ch.abs || '–';
  /* v4.9.9g · 국내선물은 둘째 줄 오른쪽에 야간 마감 / 주간 마감 배지, 그 왼쪽에 등락률 */
  const fb = futSessBadge(it, q);
  let fbW = 0;
  if (fb) {
    fbW = capSessW(ctx, fb.label, 13);
    capSessBadge(ctx, T, fb.label, x + w - 10 - fbW, y + 35, 13, fb.cls === 'nightc' ? 'gold' : '');
  }
  const chMaxW = Math.max(30, (x + w - 10 - (fbW ? fbW + 4 : 0)) - (x + 10 + priceW2) - 6);
  const cf = capFit(ctx, cht, chMaxW, 11, 800, 8.5);
  ctx.font = `800 ${cf.size}px ${CAP_FONT}`;
  ctx.fillStyle = capColor(ch.cls, T);
  ctx.textAlign = 'right';
  ctx.fillText(cf.text, x + w - 10 - (fbW ? fbW + 4 : 0), y + 46);
  ctx.textAlign = 'left';
}
function capMainImage() {
  const T = capTheme(), S = CAP.S, W = CAP.W, pad = CAP.pad, inner = W - pad * 2;
  const items = visibleItems().slice(0, 12);
  if (!items.length) return null;
  const cat = state.tab === 'watch' ? { label:'관심종목' } : (catOf(state.tab) || { label:'시장' });
  const catLabel = window.ML ? ML.t(cat.label) : cat.label;
  const gap = 8, cellH = 62, cw = (inner - gap) / 2;
  const rows = Math.ceil(items.length / 2);
  const gridH = rows * cellH + Math.max(0, rows - 1) * gap;
  const H = Math.max(CAP_MIN_H, gridH + 204);

  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';

  const bgG = ctx.createLinearGradient(0, 0, 0, H);
  bgG.addColorStop(0, T.card); bgG.addColorStop(1, T.bg);
  ctx.fillStyle = bgG; ctx.fillRect(0, 0, W, H);

  let y = pad;
  capBrand(ctx, T, pad, W - pad, y);
  y += 30;
  capDivider(ctx, T, pad, W - pad, y - 6);
  y += 16;

  // 탭명 + 종목 수
  capF(ctx, 24, 800); ctx.fillStyle = T.tx; ctx.textAlign = 'left';
  ctx.fillText(catLabel, pad, y + 24);
  capF(ctx, 11.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'right';
  const capTotal = visibleItems().length;
  ctx.fillText(capTotal > items.length
    ? (window.ML ? `${ML.t('상위')} ${ML.listHead(items.length)}` : `상위 ${items.length}종목`)
    : (window.ML ? ML.listHead(items.length) : `${items.length}종목`), W - pad, y + 24);
  ctx.textAlign = 'left';
  y += 40;

  // 기준 시각
  const at = state.lastOk || new Date();
  const T2 = (s) => (window.ML ? ML.t(s) : s);
  const rate = state.settings.refresh === 0 ? T2('수동 갱신') : `${Math.round(state.settings.refresh / 1000)}${ML.lang() === 'ko' ? '초 자동 갱신' : ' ' + T2('자동')}`;
  capF(ctx, 10.5, 700); ctx.fillStyle = T.tx3;
  ctx.fillText(`${window.ML ? ML.t('시세 기준') : '시세 기준'} ${clockFmt.format(at)} · ${rate}`, pad, y + 12);
  y += 26;

  items.forEach((it, i) => {
    const col = i % 2, row = (i - col) / 2;
    capCell(ctx, T, it, pad + col * (cw + gap), y + row * (cellH + gap), cw, cellH);
  });
  const fy = Math.max(y + gridH + 26, H - 44);

  capF(ctx, 10, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
  ctx.fillText(window.ML ? ML.t('네이버 금융 · CNBC · 업비트 · Yahoo 기준') : '네이버 금융 · CNBC · 업비트 · Yahoo 기준', pad, fy);
  capDivider(ctx, T, pad, W - pad, fy + 8);
  capWatermark(ctx, T, pad, W - pad, fy + 22);

  return {
    cv,
    name: `market-live-${state.tab}-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${catLabel} ${window.ML ? ML.t('실시간 시세') : '실시간 시세'}\n${CAP_SITE}`,
  };
}

/* ═════════ v4.7.0 · 화면별 전용 캡처 ═════════
   상단 📷 는 지금 보고 있는 화면에 맞는 리포트를 그린다 — 홈 / 시장(현재 카테고리) /
   캘린더(현재 필터) / 뉴스(현재 분류). 모두 v4.6.0 규격을 따른다:
   상단 파란선 없음, 하단 오른쪽 `🌐 https://marketlive.kr` 밝은 파랑(#60A5FA) + 밑줄. */
const tv = (s) => (window.ML ? ML.t(s) : s);
function capKindForNav() {
  if (state.nav === 'calendar') return 'cal';
  if (state.nav === 'news') return 'news';
  if (state.nav === 'home') return 'home';
  return 'market';
}
function capShell(H, title, sub) {
  const T = capTheme(), S = CAP.S, W = CAP.W, pad = CAP.pad;
  H = Math.max(Math.round(H), CAP_MIN_H);
  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const g = ctx.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, T.card); g.addColorStop(1, T.bg);
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  capBrand(ctx, T, pad, W - pad, pad);
  capDivider(ctx, T, pad, W - pad, pad + 24);
  const inner = W - pad * 2;
  let y = pad + 30 + 16;
  if (title) {
    /* v4.8.7 · 420px 폭 — 긴 제목(반도체 등)도 넘치지 않게 폭에 맞춰 축소 */
    const tf = capFit(ctx, title, inner, 21, 800, 12.5);
    capF(ctx, tf.size, 800); ctx.fillStyle = T.tx; ctx.textAlign = 'left';
    ctx.fillText(tf.text, pad, y + 18);
    y += 26;
  }
  if (sub) {
    const sf = capFit(ctx, sub, inner, 10.5, 700, 8);
    capF(ctx, sf.size, 700); ctx.fillStyle = T.tx3;
    ctx.fillText(sf.text, pad, y + 10);
    y += 18;
  }
  return { cv, ctx, T, W, pad, inner, y, H };
}
function capFoot(ctx, T, W, pad, base) {
  capDivider(ctx, T, pad, W - pad, base - 16);
  capWatermark(ctx, T, pad, W - pad, base);
}

/* ── 캔버스용 투자자 매매동향 게이지 — 0 기준선에서 좌우로 */
function capTrendBar(ctx, T, x, y, w, h, v, max, col) {
  roundRect(ctx, x, y, w, h, h / 2); ctx.fillStyle = T.panel; ctx.fill();
  const half = w / 2;
  if (max > 0 && isNum(v)) {
    const len = Math.max(2, Math.min(half, (Math.abs(v) / max) * half));
    const bx = v >= 0 ? x + half : x + half - len;
    roundRect(ctx, bx, y, len, h, Math.min(h / 2, len / 2));
    ctx.fillStyle = col || (v >= 0 ? T.up : T.down); ctx.fill();
  }
  ctx.fillStyle = withAlpha(T.tx3, 0.55);
  ctx.fillRect(Math.round(x + half), y - 1, 1, h + 2);
}
/* 홈 캡처 — 코스피·코스닥·코스피200 선물 투자자별 매매동향 3줄 요약. 그린 뒤 다음 y(기준선)를 돌려준다 */
function capTrendBlock(ctx, T, x, inner, y, D, rightX) {
  if (!D) return y;
  capF(ctx, 11.5, 800); ctx.fillStyle = T.tx2; ctx.textAlign = 'left';
  ctx.fillText(tv('📊 실시간 투자자 매매동향') + ' ' + tv('(억원)'), x, y + 13);
  const dt = trDate((D.kospi && D.kospi.d) || (D.kosdaq && D.kosdaq.d) || (D.fut && D.fut.d) || '');
  if (dt) {
    capF(ctx, 10, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'right';
    ctx.fillText(dt, rightX, y + 13); ctx.textAlign = 'left';
  }
  y += 18;
  /* 색 범례 — 화면과 같은 규칙(개인 노랑 · 외국인 빨강 · 기관 파랑) */
  let lx = x;
  [['개인', T.trp], ['외국인', T.trf], ['기관', T.tro]].forEach(([nm2, col]) => {
    roundRect(ctx, lx, y + 1, 7, 7, 2); ctx.fillStyle = col; ctx.fill();
    capF(ctx, 9.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
    ctx.fillText(tv(nm2), lx + 10, y + 8);
    lx += 12 + ctx.measureText(tv(nm2)).width + 10;
  });
  y += 13;
  const rows = [['코스피', D.kospi], ['코스닥', D.kosdaq], ['코스피200 선물', D.fut]].filter(r => !!r[1]);
  /* v4.8.7 · 420px — 시장명 68px + 3열 균등. 라벨과 수치가 겹치지 않게 수치는 남은 폭에 맞춰 축소 */
  const nameW = 68, cellW = (inner - nameW) / 3;
  rows.forEach(([mname, d], ri) => {
    const ry = y + ri * 19 + 9;
    const fit = capFit(ctx, tv(mname), nameW - 8, 10.5, 800, 8);
    capF(ctx, fit.size, 800); ctx.fillStyle = T.tx; ctx.textAlign = 'left';
    ctx.fillText(fit.text, x, ry);
    [['개인', d.p, T.trp], ['외국인', d.f, T.trf], ['기관', d.o, T.tro]].forEach(([label, n, col], ci) => {
      const cx = x + nameW + cellW * ci;
      capF(ctx, 9.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
      ctx.fillText(tv(label), cx, ry);
      const lw = ctx.measureText(tv(label)).width;
      const vf = capFit(ctx, trAmt(n), cellW - lw - 14, 10.5, 800, 8);
      capF(ctx, vf.size, 800); ctx.fillStyle = isNum(n) ? col : T.tx3;
      ctx.textAlign = 'right'; ctx.fillText(vf.text, cx + cellW - 8, ry); ctx.textAlign = 'left';
    });
  });
  return y + 9 + rows.length * 19 - 8;
}

/* ── 🏠 홈 — 오늘의 글로벌 증시 요약 + 핵심 마켓 보드 ── */
function capHomeImage() {
  /* v4.8.7 · 420px 세로 카드 — 2열 보드(셀 186×56) + 매매동향 + 일정 + 속보 → 420×~745 */
  const T = capTheme(), gap = 8, cellH = 54, cw = (CAP.W - CAP.pad * 2 - gap) / 2;
  const items = HOME_BOARD.map(itemById).filter(Boolean);
  if (!items.length) return null;
  const rows = Math.ceil(items.length / 2);
  const gridH = rows * cellH + Math.max(0, rows - 1) * gap;
  const calTop = homeCalTop(), newsTop = homeNewsTop();
  const bodyTop = 112;                       /* 제목·부제 아래 본문 시작 */
  let est = bodyTop + gridH + 18;
  {   // v4.7.1 · 투자자 매매동향 블록 — 시장 수(코스피·코스닥·선물)만큼 19px 씩
    const trN = MKT_TREND.data ? [MKT_TREND.data.kospi, MKT_TREND.data.kosdaq, MKT_TREND.data.fut].filter(Boolean).length : 0;
    if (trN) est += 32 + trN * 19 + 12;
  }
  if (calTop.length) est += 18 + calTop.length * 20;
  if (newsTop.length) est += 18 + newsTop.length * 20;
  /* v4.7.1 · 어림값(est)은 넉넉히 잡고, 다 그린 뒤 실제 높이로 잘라 낸다 — 행이 접히거나
     값 배지가 붙어 한 줄이 조금만 높아져도 글자가 하단 링크에 겹치지 않는다. */
  const H = Math.max(CAP_MIN_H, est + 80);
  const now = new Date();
  const wd = calT().wd[now.getDay()];
  const sub = `${now.getMonth() + 1}/${now.getDate()} (${wd}) ${clockFmt.format(now)} KST · ${tv('시세 기준')} ${clockFmt.format(state.lastOk || now)}`;
  const sh = capShell(H, tv('오늘의 글로벌 증시 요약'), sub);
  const { ctx, W, pad, inner } = sh;
  let y = bodyTop;
  items.forEach((it, i) => {
    const col = i % 2, row = (i - col) / 2;
    capCell(ctx, T, it, pad + col * (cw + gap), y + row * (cellH + gap), cw, cellH);
  });
  y += gridH + 18;
  if (MKT_TREND.data) y = capTrendBlock(ctx, T, pad, inner, y, MKT_TREND.data, W - pad) + 12;
  if (calTop.length) {
    capF(ctx, 11.5, 800); ctx.fillStyle = T.tx2; ctx.textAlign = 'left';
    ctx.fillText(tv('오늘 주요 일정'), pad, y + 14);
    y += 18;
    const L = calT();
    for (const e of calTop) {
      y += 20;
      capF(ctx, 10.5, 800); ctx.fillStyle = T.tx3;
      ctx.fillText(e.allDay ? L.allDay : (e.time || ''), pad, y);
      capF(ctx, 11, 700); ctx.fillStyle = T.tx;
      const nmx = capFit(ctx, `${e.country || ''}  ${calTitle(e)}`, inner - 150, 11, 700, 8).text;
      ctx.fillText(nmx, pad + 42, y);
      const fired = e.actual != null && String(e.actual).trim() !== '';
      if (fired) {
        capF(ctx, 10.5, 800); ctx.fillStyle = T.accent; ctx.textAlign = 'right';
        ctx.fillText(`${L.act} ${e.actual}`, W - pad, y); ctx.textAlign = 'left';
      }
    }
  }
  if (newsTop.length) {
    if (calTop.length) y += 14;   /* v4.8.7 · 일정 ↔ 속보 제목 사이 여유 */
    capF(ctx, 11.5, 800); ctx.fillStyle = T.tx2;
    ctx.fillText(tv('실시간 속보'), pad, y + 16);
    y += 18;
    for (const x of newsTop) {
      y += 20;
      capF(ctx, 9.5, 800); ctx.fillStyle = T.tx3;
      ctx.fillText(newsAgo(x.ts), pad, y);
      capF(ctx, 11, 700); ctx.fillStyle = T.tx;
      ctx.fillText(capFit(ctx, newsClean(x.title, 90), inner - 74, 11, 700, 8).text, pad + 52, y);
    }
  }
  const realBase = Math.max(y + 26, CAP_MIN_H - 22);
  capFoot(ctx, T, W, pad, realBase);
  const finalH = Math.round(realBase + 22);
  let outCv = sh.cv;
  if (finalH > 40 && finalH < H) {
    outCv = document.createElement('canvas');
    outCv.width = sh.cv.width;
    outCv.height = Math.round(finalH * CAP.S);
    const octx = outCv.getContext('2d');
    octx.drawImage(sh.cv, 0, 0, outCv.width, outCv.height, 0, 0, outCv.width, outCv.height);
  }
  return {
    cv: outCv,
    name: `market-live-home-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${tv('오늘의 글로벌 증시')}\n${CAP_SITE}`,
  };
}

/* ── 📊 시장 — 지금 보고 있는 카테고리의 상위 8~10종목 시세판 (v4.8.7 · 1열 컴팩트 카드) ── */
function capMarketImage() {
  const all = visibleItems();
  if (!all.length) return null;
  /* v4.8.7 · 420px 세로 카드 — 2열 그리드 대신 1열 컴팩트 카드(최대 10개). 종목명·스파크·현재가·등락이 한 카드에 */
  const items = all.slice(0, 10);
  const cat = state.tab === 'watch' ? { label: '관심종목', icon: '⭐' } : (catOf(state.tab) || { label: '시장', icon: '📊' });
  const catLabel = tv(cat.label);
  const cardH = 50, cardGap = 5;
  const listH = items.length * cardH + Math.max(0, items.length - 1) * cardGap;
  const listTop = CAP.pad + 30 + 16 + 26 + 18 + 16;   /* capShell.y(110) + 16 */
  const H = Math.max(CAP_MIN_H, listTop + listH + 24 + 22);
  const at = state.lastOk || new Date();
  const rate = state.settings.refresh === 0 ? tv('수동 갱신') : `${Math.round(state.settings.refresh / 1000)}${ML.lang() === 'ko' ? '초 자동 갱신' : ' ' + tv('자동')}`;
  const cnt = all.length > items.length
    ? (ML.lang() === 'ko' ? `상위 ${items.length}종목 · 전체 ${all.length}종목` : `${tv('상위')} ${ML.listHead(items.length)} / ${all.length}`)
    : (ML.lang() === 'ko' ? `${all.length}종목` : `${all.length} ${tv('종목')}`);
  const sub = `${tv('시세 기준')} ${clockFmt.format(at)} KST · ${rate} · ${cnt}`;
  const sh = capShell(H, catLabel, sub);
  const { ctx, T, W, pad, inner } = sh;
  let y = sh.y + 10;
  capF(ctx, 9, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
  ctx.fillText(tv('종목'), pad + 28, y);
  ctx.textAlign = 'right'; ctx.fillText(`${tv('현재가')} · ${tv('등락')}`, W - pad - 12, y);
  ctx.textAlign = 'left';
  items.forEach((it, i) => {
    const ty = listTop + i * (cardH + cardGap);
    roundRect(ctx, pad + 0.5, ty + 0.5, inner - 1, cardH - 1, 11);
    ctx.fillStyle = T.panel; ctx.fill();
    ctx.strokeStyle = T.line; ctx.lineWidth = 1; ctx.stroke();
    const q = state.quotes[it.id];
    const ch = changePair(it, q);
    capF(ctx, 9.5, 800); ctx.fillStyle = T.tx3; ctx.textAlign = 'center';
    ctx.fillText(String(i + 1), pad + 14, ty + 30);
    ctx.textAlign = 'left';
    /* v4.9.9d · 종목명 ↔ 현재가 사이 빈 공간에 일일 흐름 스파크라인을 길게 — 종목명 끝에서 가격 왼쪽까지 꽉 채운다 */
    const spark = state.sparks[it.id];
    const hasSp = !!(spark && spark.length > 2);
    const rightX = W - pad - 12, priceW = 86;
    const nameX = pad + 28, priceX0 = rightX - priceW;
    const nameMax = Math.min(priceX0 - nameX - (hasSp ? 80 : 8), hasSp ? 156 : 999);
    const nf = capFit(ctx, nm(it), nameMax, 12.5, 800, 9.5);
    ctx.font = `800 ${nf.size}px ${CAP_FONT}`; ctx.fillStyle = T.tx;
    ctx.fillText(nf.text, nameX, ty + 30);
    if (hasSp) {
      const sx = nameX + ctx.measureText(nf.text).width + 12, ex = priceX0 - 10;
      if (ex - sx >= 24) capSpark(ctx, spark, ch.cls, T, sx, ty + 11, ex - sx, 28, { lw: 2.2, r: 3 });
    }
    const priceTxt = isNum(q && q.p) ? (PRE[it.unit] || '') + fmt(q.p, dpOf(it, q.p)) + (SUF[it.unit] || '') : '–';
    const pf = capFit(ctx, priceTxt, priceW, 14, 800, 9.5);
    ctx.font = `800 ${pf.size}px ${CAP_FONT}`;
    ctx.fillStyle = isNum(q && q.p) ? capColor(ch.cls, T) : T.tx3;
    ctx.textAlign = 'right'; ctx.fillText(pf.text, rightX, ty + 22);
    /* v4.9.9g · 국내선물은 둘째 줄 오른쪽에 야간 마감 / 주간 마감 배지, 그 왼쪽에 등락률 */
    const fb = futSessBadge(it, q);
    let fbW = 0;
    if (fb) {
      fbW = capSessW(ctx, fb.label, 13);
      capSessBadge(ctx, T, fb.label, rightX - fbW, ty + 29, 13, fb.cls === 'nightc' ? 'gold' : '');
    }
    const cf = capFit(ctx, ch.pct || ch.abs || '–', Math.max(26, priceW - (fbW ? fbW + 4 : 0)), 10.5, 800, 8);
    ctx.font = `800 ${cf.size}px ${CAP_FONT}`; ctx.fillStyle = capColor(ch.cls, T);
    ctx.fillText(cf.text, rightX - (fbW ? fbW + 4 : 0), ty + 39);
    ctx.textAlign = 'left';
  });
  const footBase = Math.max(listTop + listH + 24, H - 22);
  capFoot(ctx, T, W, pad, footBase);
  return {
    cv: sh.cv,
    name: `market-live-${state.tab}-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${catLabel} ${tv('시세')}\n${CAP_SITE}`,
  };
}

/* ── 💾 반도체 — 주요 반도체 시세 + DRAMeXchange D램·낸드 현물가 (v4.8.2 / v4.8.7 세로 카드) */
function capSemiImage() {
  const cats = ['semi'];
  const stocks = allItems().filter((it) => cats.includes(it.cat) || (it.also && it.also.includes('semi'))).slice(0, 6);
  const secs = ((DRAM.data && DRAM.data.sections) || []).filter((x) => x.rows && x.rows.length);
  /* v4.8.7 · D램 → 낸드 → 모듈 순으로 최대 10줄 (420px 폭에서 한 줄에 깔끔히 들어가는 만큼만) */
  const dRows = [];
  ['dram', 'flash', 'module'].forEach((k) => {
    const sec = secs.find((x) => x.sec === k);
    if (!sec) return;
    for (const r of sec.rows) {
      if (dRows.length >= 10) break;
      dRows.push({ sec: DRAM_LABEL[sec.sec] || sec.title, sdate: sec.date || '', ...r });
    }
  });
  if (!stocks.length && !dRows.length) return null;
  const stockH = 40, stockGap = 5, dRowH = 34, dHeadH = 30;
  const stocksH = stocks.length ? 18 + stocks.length * stockH + Math.max(0, stocks.length - 1) * stockGap : 0;
  const dH = dRows.length ? dHeadH + dRows.length * dRowH : 0;
  const y0 = CAP.pad + 30 + 16 + 26 + 18 + 2;
  const H = Math.max(CAP_MIN_H, y0 + stocksH + (stocks.length && dRows.length ? 12 : 0) + dH + 24 + 22);
  const at = state.lastOk || new Date();
  const dDate = (secs[0] && secs[0].date) || '';
  const dramDate = ((secs.find((s) => s.sec === 'dram') || {}).date) || dDate;
  const flashDate = ((secs.find((s) => s.sec === 'flash') || {}).date) || dDate;
  const cad = tv('일간/주간 발표 · 실시간 아님');
  const sub = `DRAMeXchange · ${cad} · ${tv('시세 기준')} ${clockFmt.format(at)} KST`;
  const sh = capShell(H, `💾 ${tv('반도체')} · ${tv('D램·낸드 현물가')} & ${tv('주요 반도체')}`, sub);
  const { ctx, T, W, pad, inner } = sh;
  let y = sh.y + 2;
  if (stocks.length) {
    capF(ctx, 11, 800); ctx.fillStyle = T.accent;
    ctx.fillText(tv('주요 반도체'), pad, y + 10);
    y += 18;
    stocks.forEach((it, i) => {
      const ty = y + i * (stockH + stockGap);
      roundRect(ctx, pad + 0.5, ty + 0.5, inner - 1, stockH - 1, 10);
      ctx.fillStyle = T.panel; ctx.fill(); ctx.strokeStyle = T.line; ctx.lineWidth = 1; ctx.stroke();
      const q = state.quotes[it.id];
      const ch = changePair(it, q);
      const rightX = W - pad - 12, priceW = 82, changeW = 62;
      const nameX = pad + 12, priceX0 = rightX - changeW - 6 - priceW;
      const spark = state.sparks[it.id];
      const hasSp = !!(spark && spark.length > 2);
      const nf = capFit(ctx, nm(it), Math.min(priceX0 - nameX - (hasSp ? 80 : 14), hasSp ? 168 : 999), 12.5, 800, 9.5);
      ctx.font = `800 ${nf.size}px ${CAP_FONT}`; ctx.fillStyle = T.tx; ctx.textAlign = 'left';
      ctx.fillText(nf.text, nameX, ty + 26);
      if (hasSp) {                                /* v4.9.9d · 종목명 ↔ 현재가 사이 스파크라인 */
        const sx = nameX + ctx.measureText(nf.text).width + 12, ex = priceX0 - 8;
        if (ex - sx >= 24) capSpark(ctx, spark, ch.cls, T, sx, ty + 8, ex - sx, 24, { lw: 2.2, r: 3 });
      }
      const priceTxt = isNum(q && q.p) ? (PRE[it.unit] || '') + fmt(q.p, dpOf(it, q.p)) + (SUF[it.unit] || '') : '–';
      const pf = capFit(ctx, priceTxt, priceW, 13, 800, 9);
      ctx.font = `800 ${pf.size}px ${CAP_FONT}`;
      ctx.fillStyle = isNum(q && q.p) ? capColor(ch.cls, T) : T.tx3;
      ctx.textAlign = 'right'; ctx.fillText(pf.text, rightX - changeW - 6, ty + 26);
      const cf = capFit(ctx, ch.pct || ch.abs || '–', changeW, 10.5, 800, 8);
      ctx.font = `800 ${cf.size}px ${CAP_FONT}`; ctx.fillStyle = capColor(ch.cls, T);
      ctx.fillText(cf.text, rightX, ty + 26);
      ctx.textAlign = 'left';
    });
    y += stocks.length * stockH + Math.max(0, stocks.length - 1) * stockGap;
    if (dRows.length) y += 12;
  }
  if (dRows.length) {
    capF(ctx, 11, 800); ctx.fillStyle = T.accent; ctx.textAlign = 'left';
    ctx.fillText(tv('D램·낸드 현물가') + ` (${tv('달러')})`, pad, y + 10);
    /* 기준일을 한 줄에 — D램·낸드의 발표 기준일을 각각 표시 */
    const note = [dramDate ? `D램 ${dramDate}` : '', flashDate ? `낸드 ${flashDate}` : ''].filter(Boolean).join(' · ') + ` ${tv('기준')} · ${cad}`;
    const df = capFit(ctx, note, inner, 8.5, 700, 7.5);
    capF(ctx, df.size, 700); ctx.fillStyle = T.tx3;
    ctx.fillText(df.text, pad, y + 23);
    y += dHeadH;
    dRows.forEach((r, i) => {
      const ty = y + i * dRowH;
      if (i) { ctx.fillStyle = T.line; ctx.fillRect(pad, ty, inner, 1); }
      capF(ctx, 8, 800); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
      const secLab = tv(r.sec === 'DDR5 모듈' ? '모듈' : r.sec === '낸드 플래시' ? '낸드' : 'D램');
      ctx.fillText(secLab, pad, ty + 14);
      const priceStr = fmt(r.avg, r.avg >= 100 ? 1 : r.avg >= 10 ? 2 : 3);
      const pf = capFit(ctx, priceStr, 64, 12.5, 800, 9);
      ctx.font = `800 ${pf.size}px ${CAP_FONT}`; ctx.fillStyle = T.tx; ctx.textAlign = 'right';
      ctx.fillText(pf.text, W - pad, ty + 14);
      const nf = capFit(ctx, String(r.n || ''), inner - 28 - 64 - 8, 11.5, 800, 8.5);
      ctx.font = `800 ${nf.size}px ${CAP_FONT}`; ctx.fillStyle = T.tx; ctx.textAlign = 'left';
      ctx.fillText(nf.text, pad + 28, ty + 14);
      const cLbl = dramChgTxt(r.chg);
      const cf = capFit(ctx, cLbl, inner - 28 - 120, 10, 800, 8);
      capF(ctx, cf.size, 800); ctx.fillStyle = capColor(dramChgCls(r.chg), T);
      ctx.fillText(cf.text, pad + 28, ty + 29);
      capF(ctx, 9, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'right';
      ctx.fillText(`${tv('고')} ${fmt(r.h, r.h >= 100 ? 1 : 2)} / ${tv('저')} ${fmt(r.l, r.l >= 100 ? 1 : 2)}`, W - pad, ty + 29);
      ctx.textAlign = 'left';
    });
    y += dRows.length * dRowH;
  }
  const footBase = Math.max(y + 24, H - 22);
  capFoot(ctx, T, W, pad, footBase);
  return {
    cv: sh.cv,
    name: `market-live-semi-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${tv('반도체')} · ${tv('D램·낸드 현물가')} (${dDate} ${tv('기준')}) · DRAMeXchange\n${CAP_SITE}`,
  };
}

/* ── 📅 캘린더 — 지금 고른 필터의 주요 경제지표 일정표 (v4.8.7 · 2줄 행) ── */
function capCalImage() {
  if (!CAL.data || !CAL.data.length) return null;
  const L = calT(), now = Date.now();
  const day0 = calStartOfDay(now), to = day0 + CAL_RANGE * 864e5;
  const cands = CAL.data.filter((e) => e.ts >= day0 && e.ts < to && calPass(e, CAL.filter));
  const picks = cands.slice().sort((a, b) => impOf(b) - impOf(a) || a.ts - b.ts).slice(0, 12)
    .sort((a, b) => a.ts - b.ts);
  if (!picks.length) return null;
  const filterLabel = { all: '전체', high: '중요', us: '미국', kr: '한국', etc: '기타' }[CAL.filter] || '전체';
  /* v4.8.7 · 420px 폭 — 1줄에 시각·통화·중요도·지표를 넣으면 지표명이 잘리므로
     1행을 두 줄로: 윗줄 시각·통화·★·지표(전폭), 아랫줄 이전·예상·실제 */
  const rowH = 42;
  const listTop = CAP.pad + 30 + 16 + 26 + 18 + 6;
  const listH = picks.length * rowH;
  const H = Math.max(CAP_MIN_H, listTop + listH + 24 + 22);
  const upd = INV.data && INV.updated ? calStamp(INV.updated) : (CAL.meta && CAL.meta.updatedAt ? calStamp(CAL.meta.updatedAt) : '');
  const sub = `${tv('필터')} ${tv(filterLabel)} · KST · ${INV.data ? tv('인베스팅 실시간') : tv('자동 수집')}${upd ? ' · ' + upd : ''}`;
  const sh = capShell(H, tv('주요 경제지표 일정'), sub);
  const { ctx, T, W, pad, inner } = sh;
  let y = sh.y + 6;
  picks.forEach((e, i) => {
    const ty = y + i * rowH;
    if (i) { ctx.fillStyle = T.line; ctx.fillRect(pad, ty - 1, inner, 1); }
    const fired = e.actual != null && String(e.actual).trim() !== '';
    const tf = capFit(ctx, e.allDay ? L.allDay : (e.time || ''), 36, 10, 800, 8);
    capF(ctx, tf.size, 800); ctx.fillStyle = e.ts < now ? T.tx3 : T.tx2; ctx.textAlign = 'left';
    ctx.fillText(tf.text, pad, ty + 16);
    const cf = capFit(ctx, String(e.country || ''), 28, 9.5, 800, 7.5);
    capF(ctx, cf.size, 800); ctx.fillStyle = T.tx2;
    ctx.fillText(cf.text, pad + 40, ty + 16);
    const imp = impOf(e);
    capF(ctx, 9, 800); ctx.fillStyle = imp === 3 ? T.up : T.tx3;
    ctx.fillText('★'.repeat(imp), pad + 72, ty + 16);
    const nf = capFit(ctx, calTitle(e), inner - 102, 11.5, 800, 8.5);
    ctx.font = `800 ${nf.size}px ${CAP_FONT}`; ctx.fillStyle = T.tx;
    ctx.fillText(nf.text, pad + 102, ty + 16);
    /* 둘째 줄 — 이전 / 예상 / 실제 (라벨 회색 · 값 진한색 · 실제는 강조) */
    const parts = [
      [L.prev + ' ', 700, T.tx3], [e.previous || '–', 700, T.tx2], ['   ' + L.fc + ' ', 700, T.tx3],
      [e.forecast || '–', 700, T.tx2], ['   ' + L.act + ' ', 700, T.tx3],
      [fired ? String(e.actual) : '–', 800, fired ? T.accent : T.tx3],
    ];
    const segW = (sz) => parts.reduce((a, p) => { ctx.font = `${p[1]} ${sz}px ${CAP_FONT}`; return a + ctx.measureText(p[0]).width; }, 0);
    let sz = 9.5;
    while (sz > 8 && segW(sz) > inner - 102) sz -= 0.5;
    let sx = pad + 102;
    for (const [t, wt, col] of parts) {
      ctx.font = `${wt} ${sz}px ${CAP_FONT}`; ctx.fillStyle = col; ctx.textAlign = 'left';
      ctx.fillText(t, sx, ty + 33); sx += ctx.measureText(t).width;
    }
  });
  const footBase = Math.max(y + listH + 24, H - 22);
  capFoot(ctx, T, W, pad, footBase);
  return {
    cv: sh.cv,
    name: `market-live-calendar-${CAL.filter}-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${tv('주요 경제지표 일정')}\n${CAP_SITE}`,
  };
}

/* ── 📰 뉴스 — 지금 고른 분류의 증시 핵심 헤드라인 TOP 7 (v4.8.9 · TOP 랭킹 브리핑 카드) ──
   · 비금융 일반 사회 기사(농축산물 TF·마라탕·녹조·비료·축산분뇨 등)는 거르고
     증시·거시·금리·반도체·기업·코인 핵심 뉴스를 위주로 고른다(핫뉴스 랭킹 가점).
   · 영문 제목은 캡처 시점에 한글로 자동 번역한다(워커 /translate → 클라이언트 폴백, 2초 내외).
   · 상단: 필터에 맞는 제목(🔥 증시 핫뉴스 TOP 7 등) + 선별 기준 부제 + 요약 칩 바 1줄.
   · 카드: 01~03위 시각적 위계(1위 핫 오렌지 · 2·3위 시안블루 · 4위↓ 슬레이트)
     + 🔥 N건 보도 / ⚡ 속보 이슈 배지 + 카테고리 컬러 칩 + 언론사·시각 + 2줄 제목. */
const CAP_NEWS_CHIP = {
  brk:    { col: '#f6465d', d: '#ff9aa5', l: '#c81e3a' },
  kr:     { col: '#4f7cff', d: '#9db6ff', l: '#2b56d6' },
  global: { col: '#14b8a6', d: '#5eead4', l: '#0f766e' },
  coin:   { col: '#f59e0b', d: '#fcd34d', l: '#b45309' },
};
const CAP_NEWS_FIN = /(증시|주가|주식|코스피|코스닥|나스닥|S&P|다우|월가|뉴욕증시|미국\s*증시|채권|국채|금리|기준금리|연준|Fed|FOMC|한은|한국은행|물가|CPI|PCE|인플레이션|환율|원·달러|원\/달러|달러인덱스|유가|WTI|금값|GDP|고용|실업|비농업|관세|무역|수출|수입|반도체|삼성전자|SK하이닉스|하이닉스|마이크론|TSMC|엔비디아|HBM|D램|DRAM|낸드|파운드리|인공지능|\bAI\b|배터리|2차전지|전기차|바이오|제약|신약|임상|실적|영업이익|매출|공시|유상증자|무상증자|자사주|배당|인수|합병|M&A|상장|IPO|파산|회생|ETF|비트코인|이더리움|코인|가상자산|블록체인|업비트|빗썸|은행|증권|보험|금융|대출|재정|세수|예산|어닝|특징주|속보|급등|급락|폭등|폭락|상한가|하한가|사이드카|서킷브레이커|제재|수출\s*규제|파업|정전|전쟁|미사일|\b(?:stock|stocks|market|shares|earnings|rates?|inflation|fed|tariff|bitcoin|ethereum|crypto|nasdaq|dow|s&p|yield|treasury|oil|gold)\b)/i;
/* v4.8.8 · 농축산물 TF·마라탕·녹조·비료 같은 비금융 일반 사회 기사는 브리핑에서 거른다 */
const CAP_NEWS_JUNK = /(농축산물|마라탕|챗GPT\s*물가|녹조|비료|축산분뇨|축산|가뭄|홍수|태풍|폭염|한파|미세먼지|날씨|스포츠|야구|축구|배구|농구|올림픽|월드컵|FIFA|연예|아이돌|드라마|영화|개봉|예능|방송|방영|중계|공연|미술|전시(?:회)?|축제|맛집|여행|레시피|보건소|복지|주민센터|교육|학교|입시|수능|아파트|분양|청약|재개발|재건축|부동산|주택|전세|월세|교통|지하철|사고|화재|경찰|검찰|법원|재판|선거|정치|국회|여당|야당|대통령|장관|의원|인사\s*\]|부고|동정|포토|화보|칼럼|사설|기고|만평)/;
function newsIsFinTitle(t) {
  const s = String(t || '');
  const m = s.match(new RegExp(CAP_NEWS_FIN.source, 'gi'));
  return m ? m.length : 0;
}
function newsNeedKoTitle(t) {
  const s = String(t || '');
  const han = (s.match(/[\uac00-\ud7af]/g) || []).length;
  const lat = (s.match(/[A-Za-z]/g) || []).length;
  return han === 0 && lat >= 12;      // 한글 없이 영문만 — 해외 기사 제목
}
/* v4.8.9 · 캡처 제목 — 지금 고른 뉴스 필터(전체/국내/해외/코인/속보)에 맞는 TOP 랭킹 제목 */
const CAP_NEWS_TOPIC = {
  all:    { icon: '🔥', label: '증시 핫뉴스' },
  kr:     { icon: '🏠', label: '국내 증시 핫뉴스' },
  global: { icon: '🌍', label: '해외 증시 핫뉴스' },
  coin:   { icon: '💰', label: '코인 핫뉴스' },
  brk:    { icon: '⚡', label: '실시간 속보' },
};
/* v4.8.9 · 기계 번역이 어색하게 옮기는 대표 금융 고유명사·표기를 가볍게 다듬는다(동기 치환 · 속도 영향 없음) */
const CAP_NEWS_KO_FIX = [
  [/\bLutnick\b/g, '러트닉'], [/\bNvidia\b/g, '엔비디아'], [/\bMicron\b/g, '마이크론'], [/\bJim Cramer\b/g, '짐 크레이머'],
  [/\bCramer\b/g, '크레이머'], [/\bPowell\b/g, '파월'], [/\bBessent\b/g, '베센트'], [/\bTrump\b/g, '트럼프'],
  [/\bMusk\b/g, '머스크'], [/\bWall Street\b/g, '월스트리트'], [/\bFed\b/g, '연준'], [/\bTSMC\b/g, 'TSMC'],
  [/SK\s*하이닉스/g, 'SK하이닉스'], [/삼성\s*전자/g, '삼성전자'], [/LG\s*에너지\s*솔루션/g, 'LG에너지솔루션'],
  [/마이크로\s*소프트/g, '마이크로소프트'], [/인공\s*지능/g, '인공지능'], [/기준\s*금리/g, '기준금리'],
  [/연방\s*준비\s*제도/g, '연방준비제도'], [/연방\s*준비\s*은행/g, '연방준비은행'], [/월\s*스트리트/g, '월스트리트'],
  [/주식\s*시장/g, '증시'], [/칩\s*주식/g, '반도체주'], [/수익을\s*앞질렀/g, '예상치를 웃돌았'],
  [/수익이\s*(\d+)\s*배\s*이상\s*증가하면서/g, '매출이 $1배 이상 늘면서'],
];
function capNewsKoFix(s) {
  let t = String(s || '');
  for (const [re, r] of CAP_NEWS_KO_FIX) t = t.replace(re, r);
  return t.replace(/\s+/g, ' ').trim();
}
/* v4.8.9 · 순위별 뱃지·테두리·틴트 — 1위 핫 오렌지 · 2·3위 시안블루 · 4위 아래 슬레이트 */
function capNewsRankLook(i, T) {
  const dark = !T.light;
  if (i === 0) return {
    bg1: '#ff9a2e', bg2: '#ff3d3d', bd: '#ff7a2f', bdA: 0.92, bw: 1.7,
    tint: '#ff6a2a', tintA: dark ? 0.13 : 0.10, rw: 30, fs: 10.5,
  };
  if (i === 1) return {
    bg1: '#38bdf8', bg2: '#2563eb', bd: '#38bdf8', bdA: dark ? 0.58 : 0.55, bw: 1.25,
    tint: '#38bdf8', tintA: dark ? 0.07 : 0.06, rw: 25, fs: 9.5,
  };
  if (i === 2) return {
    bg1: '#22d3ee', bg2: '#1d4ed8', bd: '#22d3ee', bdA: dark ? 0.42 : 0.5, bw: 1.1,
    tint: '#22d3ee', tintA: dark ? 0.05 : 0.05, rw: 25, fs: 9.5,
  };
  return {
    bg1: dark ? '#3c485c' : '#7d8aa0', bg2: dark ? '#566379' : '#64748b',
    bd: T.line, bdA: 1, bw: 1, tint: '#000', tintA: 0, rw: 25, fs: 9.5,
  };
}
/* 캡처용 뉴스 선별 — 필터(전체/속보/국내/해외/코인) 안에서 금융 핵심 위주로 6~7건 */
function capNewsPick() {
  const base = NEWS.filter === 'all'
    ? (NEWS.pool && NEWS.pool.length ? NEWS.pool : NEWS.items)
    : newsByCat(NEWS.filter);
  const list = (base || []).filter((x) => x && x.title && x.link);
  if (!list.length) return [];
  /* 핫뉴스 랭킹 상위 링크는 가점 — 규칙 기반 화제도(MLNewsRank)를 그대로 빌린다 */
  const hot = new Map();
  const clMeta = new Map();     /* v4.8.9 · 같은 이슈 다중 보도 수(size) — 카드의 `🔥 N건 보도` 배지 */
  try {
    const R = window.MLNewsRank;
    if (R && typeof R.buildRanking === 'function' && typeof R.topFor === 'function') {
      const pool = (NEWS.pool && NEWS.pool.length ? NEWS.pool : list);
      const cl = R.buildRanking(pool, Date.now());
      const keyOf = (u) => String(u || '').split('#')[0];
      (cl || []).forEach((c, i) => {
        const sz = Math.max(1, c.size || (c.items && c.items.length) || 1);
        const sc = c.score || 0;
        const keys = new Set();
        if (c.rep && c.rep.link) keys.add(keyOf(c.rep.link));
        (c.items || []).forEach((it) => { if (it && it.link) keys.add(keyOf(it.link)); });
        keys.forEach((k) => {
          if (!k) return;
          const prev = clMeta.get(k);
          if (!prev || sc > prev.score) clMeta.set(k, { size: sz, score: sc, rank: i + 1 });
        });
      });
      R.topFor(cl, 'all', 16).forEach((c, i) => {
        const k = keyOf(c.rep && c.rep.link);
        if (k && !hot.has(k)) hot.set(k, Math.max(0, 18 - i));
      });
    }
  } catch (_) {}
  const now = Date.now();
  const scored = list.map((x) => {
    const title = newsClean(x.title, 160);
    const fin = newsIsFinTitle(title);
    const junk = CAP_NEWS_JUNK.test(title);
    const ageH = x.ts ? Math.max(0, (now - x.ts) / 3600000) : 24;
    const rec = Math.max(0, 14 - ageH * 1.6);
    const hotB = hot.get(String(x.link).split('#')[0]) || 0;
    const brkB = (x.cat === 'brk' || newsIsBreaking(x)) ? 6 : 0;
    const score = fin * 9 + hotB + rec + brkB - (junk ? (fin ? 14 : 80) : 0);
    return { x, title, fin, junk, score };
  }).sort((a, b) => b.score - a.score || (b.x.ts || 0) - (a.x.ts || 0));
  const R = window.MLNewsRank;
  const tok = (t) => {
    try { return R && R.tokens ? R.tokens(t) : null; } catch (_) { return null; }
  };
  const same = (a, b) => {
    try { return !!(R && R.similar && a && b && R.similar(a, b)); } catch (_) { return false; }
  };
  const out = [];
  const seen = [];
  for (const row of scored) {
    const tk = tok(row.title);
    if (tk && tk.length && seen.some((s0) => same(tk, s0))) continue;   // 같은 사건 도배 방지
    const key = String(row.x.link || '').split('#')[0];
    const cm = clMeta.get(key) || null;
    const brk = row.x.cat === 'brk' || /(?:\[|【)?\s*(?:속보|긴급|breaking)/i.test(row.title);
    out.push({ ...row, cnt: cm ? cm.size : 1, hotRank: cm ? cm.rank : 0, brk });
    if (tk && tk.length) seen.push(tk);
    if (out.length >= 7) break;
  }
  return out;
}
/* 영문 제목 → 한글 제목 (워커 /translate 2초 → 클라이언트 폴백, 실패 시 원문 유지) */
async function capNewsTranslate(rows) {
  const need = rows.filter((r) => newsNeedKoTitle(r.title) && !r.x._capKo);
  if (!need.length) return;
  const texts = need.map((r) => r.title.slice(0, 200));
  let out = [];
  try {
    const j = await Promise.race([
      mlApiPost('/translate', { texts, target: 'ko' }, 2000),
      new Promise((res) => setTimeout(() => res(null), 2100)),
    ]);
    if (j && Array.isArray(j.translated)) out = j.translated;
  } catch (_) {}
  if (!out.some((t) => /[\uac00-\ud7af]/.test(String(t || '')))) {
    try {
      out = await Promise.all(texts.map((t) => Promise.race([
        translateClientFallback([t]).then((a) => (a && a[0]) || ''),
        new Promise((res) => setTimeout(() => res(''), 1900)),
      ])));
    } catch (_) { out = []; }
  }
  need.forEach((r, i) => {
    const k = capNewsKoFix(String(out[i] || ''));
    if (k && /[\uac00-\ud7af]/.test(k)) r.x._capKo = k.slice(0, 140);
  });
}
async function capNewsImage() {
  let rows = capNewsPick();
  if (!rows.length) return null;
  try { await capNewsTranslate(rows); } catch (_) {}
  rows = rows.map((r) => ({ ...r, show: r.x._capKo ? capNewsKoFix(r.x._capKo) : r.title }));
  const T = capTheme(), W = CAP.W, pad = CAP.pad, innerW = W - pad * 2;
  const meas = document.createElement('canvas').getContext('2d');
  /* v4.8.9 · 카드 여백·간격 — 7건이 1050×1850~2090px 안에 시원하게 들어간다 */
  const PADX = 13, PADY = 11, TOPH = 18, GAP_TOP = 7, LH = 18.5, CARD_GAP = 8, AR = 13;
  const lay = rows.map((r, i) => {
    const tsz = i === 0 ? 14 : 13.5;              /* 1위 제목만 살짝 크게 */
    capF(meas, tsz, 800);
    const all = capWrap(meas, r.show, innerW - PADX * 2);
    let lines = all.slice(0, 2);
    if (all.length > 2) {
      let t = lines[1];
      while (t.length > 1 && meas.measureText(t + '…').width > innerW - PADX * 2) t = t.slice(0, -1);
      lines[1] = t + '…';
    }
    if (!lines.length) lines = ['제목 없음'];
    const h = PADY + TOPH + GAP_TOP + lines.length * LH + PADY;
    return { ...r, lines, h, tsz };
  });
  const use = lay.slice(0, 7);
  const calcH = (arr) => arr.reduce((a, r) => a + r.h, 0) + Math.max(0, arr.length - 1) * CARD_GAP;
  const listH = calcH(use);
  const at = NEWS.at || Date.now();
  const nCnt = newsByCat(NEWS.filter).length;
  const hhmm = clockFmt.format(new Date(at)).slice(0, 5);
  const topic = CAP_NEWS_TOPIC[NEWS.filter] || CAP_NEWS_TOPIC.all;
  const nTop = use.length;
  const title = `${topic.icon} ${tv(topic.label)} TOP ${nTop}`;
  /* v4.8.9 · 부제 = 선별 기준(무엇을 몇 건 중 몇 개 뽑았는지) */
  const critLabel = NEWS.filter === 'all' ? tv('전체') : tv(NEWS_CAT_LABEL[NEWS.filter] || '전체');
  const subA = `${hhmm} KST · ${critLabel} ${nCnt}${tv('건')} ${tv('중')} `;
  const subB = `${tv('핵심도·다중 보도 엄선')} `;
  const subC = `TOP ${nTop}`;
  /* v4.8.9 · 요약 칩 바 1줄 — 필터 성격 · 번역 여부 · 국내/해외/코인 구성 · 다중 보도 */
  const krN = use.filter((r) => !r.x._capKo && r.x.cat !== 'global' && r.x.cat !== 'coin').length;
  const glN = use.filter((r) => r.x.cat === 'global' || newsNeedKoTitle(r.title)).length;
  const coinN = use.filter((r) => r.x.cat === 'coin').length;
  const trN = use.filter((r) => !!r.x._capKo).length;
  const multiN = use.filter((r) => r.cnt >= 2).length;
  const modeChip = NEWS.filter === 'global' ? '🌍 해외 위주' : NEWS.filter === 'coin' ? '💰 코인 위주'
    : NEWS.filter === 'brk' ? '⚡ 속보 위주' : '📊 시장핵심 위주';
  const chips = [{ t: tv(modeChip), accent: true }];
  if (trN) chips.push({ t: `🌐 ${tv('해외기사 한글번역')} ${trN}` });
  chips.push({ t: coinN ? `${tv('국내')} ${krN} · ${tv('해외')} ${glN} · ${tv('코인')} ${coinN}`
    : `${tv('국내')} ${krN} · ${tv('해외')} ${glN}` });
  if (multiN) chips.push({ t: `🔥 ${tv('다중 보도')} ${multiN}` });
  const CH_H = 21, CH_GAP = 5, CH_PAD = 8;
  const chipsW = (arr, fs2) => {
    capF(meas, fs2, 800);
    return arr.reduce((a, c) => a + meas.measureText(c.t).width + CH_PAD * 2, 0) + Math.max(0, arr.length - 1) * CH_GAP;
  };
  const chipsUse = chips.slice();
  let chFs = 8.5;
  while (chipsUse.length > 2 && chipsW(chipsUse, chFs) > innerW) chipsUse.pop();
  while (chFs > 7 && chipsW(chipsUse, chFs) > innerW) chFs -= 0.5;
  /* capShell.y(110) → 칩 바(112~133) → 카드 시작 145 */
  const chipsTop = CAP.pad + 30 + 16 + 26 + 18 + 2;
  const listTop = chipsTop + CH_H + 12;
  /* 7건이면 1850px 이상 세로 카드 — 최대 7건 2줄일 때 약 2090px */
  const minH = use.length >= 7 ? 740 : 660;
  const H = Math.max(CAP_MIN_H, minH, listTop + listH + 22 + 34);
  const sh = capShell(H, title, '');
  const { ctx } = sh;
  /* v4.8.9 · 선별 기준 부제 — 흐린 회색 대신 기준 문구를 밝게 강조해 한눈에 읽히게 */
  {
    const subY = CAP.pad + 30 + 16 + 26 + 10;      /* 제목 바로 아래 기준선(102) */
    const subW = (fs2) => {
      capF(ctx, fs2, 700); const a = ctx.measureText(subA).width;
      capF(ctx, fs2, 800); return a + ctx.measureText(subB).width + ctx.measureText(subC).width;
    };
    let sfs = 10.5;
    while (sfs > 8.5 && subW(sfs) > innerW) sfs -= 0.5;
    let sx = pad;
    capF(ctx, sfs, 700); ctx.fillStyle = T.tx2; ctx.textAlign = 'left';
    ctx.fillText(subA, sx, subY); sx += ctx.measureText(subA).width;
    capF(ctx, sfs, 800); ctx.fillStyle = T.light ? '#2b56d6' : '#9db6ff';
    ctx.fillText(subB, sx, subY); sx += ctx.measureText(subB).width;
    ctx.fillStyle = T.tx; ctx.fillText(subC, sx, subY);
  }
  /* 요약 칩 바 */
  let chx = pad;
  chipsUse.forEach((c) => {
    capF(ctx, chFs, 800);
    const cw = ctx.measureText(c.t).width + CH_PAD * 2;
    roundRect(ctx, chx, chipsTop + 0.5, cw, CH_H - 1, 7);
    if (c.accent) { ctx.fillStyle = withAlpha(T.accent, 0.16); ctx.fill(); ctx.strokeStyle = withAlpha(T.accent, 0.46); }
    else { ctx.fillStyle = T.panel; ctx.fill(); ctx.strokeStyle = T.line; }
    ctx.lineWidth = 1; ctx.stroke();
    capF(ctx, chFs, 800); ctx.fillStyle = c.accent ? (T.light ? '#2b56d6' : '#9db6ff') : T.tx2;
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillText(c.t, chx + CH_PAD, chipsTop + CH_H / 2 + 0.5);
    ctx.textBaseline = 'alphabetic';
    chx += cw + CH_GAP;
  });
  let y = listTop;
  use.forEach((r, i) => {
    const look = capNewsRankLook(i, T);
    /* 카드 바탕 + 1~3위 미세 틴트 */
    roundRect(ctx, pad, y, innerW, r.h, AR);
    ctx.fillStyle = T.panel; ctx.fill();
    if (look.tintA > 0) {
      const tg = ctx.createLinearGradient(pad, y, pad + innerW, y + r.h);
      tg.addColorStop(0, withAlpha(look.tint, look.tintA));
      tg.addColorStop(0.62, withAlpha(look.tint, look.tintA * 0.28));
      tg.addColorStop(1, withAlpha(look.tint, 0));
      roundRect(ctx, pad, y, innerW, r.h, AR);
      ctx.fillStyle = tg; ctx.fill();
    }
    roundRect(ctx, pad + 0.5, y + 0.5, innerW - 1, r.h - 1, AR);
    ctx.strokeStyle = withAlpha(look.bd, look.bdA); ctx.lineWidth = look.bw; ctx.stroke();
    /* 순위 뱃지 01·02… — 1위 핫 오렌지 · 2·3위 시안블루 · 4위↓ 슬레이트 */
    const bx = pad + PADX, by = y + PADY;
    const bg = ctx.createLinearGradient(bx, by, bx + look.rw, by + TOPH);
    bg.addColorStop(0, look.bg1); bg.addColorStop(1, look.bg2);
    roundRect(ctx, bx, by, look.rw, TOPH, 6);
    ctx.fillStyle = bg; ctx.fill();
    capF(ctx, look.fs, 800); ctx.fillStyle = '#fff'; ctx.textAlign = 'center';
    ctx.fillText(String(i + 1).padStart(2, '0'), bx + look.rw / 2, by + TOPH / 2 + 3.4);
    ctx.textAlign = 'left';
    /* 카테고리 컬러 칩 */
    const ckey = r.x.cat === 'brk' ? 'brk' : (CAP_NEWS_CHIP[r.x.cat] ? r.x.cat : 'kr');
    const chip = CAP_NEWS_CHIP[ckey];
    const tag = tv(NEWS_CAT_LABEL[ckey] || r.x.tag || '뉴스');
    capF(ctx, 8.5, 800);
    const tw = ctx.measureText(tag).width + 12;
    const cx = bx + look.rw + 5;
    roundRect(ctx, cx, by + 0.5, tw, TOPH - 1, 5);
    ctx.fillStyle = withAlpha(chip.col, 0.16); ctx.fill();
    ctx.strokeStyle = withAlpha(chip.col, 0.42); ctx.lineWidth = 1;
    roundRect(ctx, cx + 0.5, by + 1, tw - 1, TOPH - 2, 5); ctx.stroke();
    capF(ctx, 8.5, 800); ctx.fillStyle = T.light ? chip.l : chip.d;
    ctx.fillText(tag, cx + 6, by + 12.2);
    /* v4.8.9 · 이슈 배지 — ⚡ 속보 / 🔥 N건 보도 (왜 이 기사가 상위인지 한눈에) */
    let lx = cx + tw + 5;
    const drawMini = (txt, col, colT, fillA) => {
      capF(ctx, 8, 800);
      const w = ctx.measureText(txt).width + 10;
      roundRect(ctx, lx, by + 1, w, TOPH - 2, 5);
      ctx.fillStyle = withAlpha(col, 0.15); ctx.fill();
      ctx.strokeStyle = withAlpha(col, 0.46); ctx.lineWidth = 1;
      roundRect(ctx, lx + 0.5, by + 1.5, w - 1, TOPH - 3, 5); ctx.stroke();
      capF(ctx, 8, 800); ctx.fillStyle = colT;
      ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(txt, lx + 5, by + TOPH / 2 + 0.4);
      ctx.textBaseline = 'alphabetic';
      lx += w + 4;
    };
    if (r.brk) drawMini('⚡ 속보', '#f6465d', T.light ? '#c81e3a' : '#ff9aa5');
    if (r.cnt >= 2) drawMini(`🔥 ${r.cnt}건 보도`, '#f59e0b', T.light ? '#b45309' : '#fcd34d');
    /* 언론사 · 시각 (오른쪽 끝) */
    const agoTxt = newsAgo(r.x.ts);
    const fresh = newsIsFresh(r.x.ts);
    const rx = pad + innerW - PADX;
    capF(ctx, 8.5, 700);
    const agw = agoTxt ? ctx.measureText(agoTxt).width : 0;
    ctx.textAlign = 'right';
    if (agoTxt) { ctx.fillStyle = fresh ? T.up : T.tx3; ctx.fillText(agoTxt, rx, by + 12.2); }
    const srcTxt = r.x.src || '';
    if (srcTxt) {
      const room = Math.max(24, rx - (agoTxt ? agw + 6 : 0) - lx - 2);
      const sf = capFit(ctx, srcTxt + (agoTxt ? ' ·' : ''), room, 8.5, 700, 7);
      ctx.font = `700 ${sf.size}px ${CAP_FONT}`;
      ctx.fillStyle = T.tx3;
      ctx.fillText(sf.text, rx - (agoTxt ? agw + 4 : 0), by + 12.2);
    }
    ctx.textAlign = 'left';
    /* 제목 — 1위 14px · 나머지 13.5px 800 · 줄간격 18.5px · 최대 2줄 */
    capF(ctx, r.tsz, 800); ctx.fillStyle = T.tx;
    const tx = pad + PADX;
    const ty0 = y + PADY + TOPH + GAP_TOP + r.tsz - 0.5;
    r.lines.forEach((ln, k) => ctx.fillText(ln, tx, ty0 + k * LH));
    y += r.h + CARD_GAP;
  });
  const footBase = Math.max(listTop + listH + 22, H - 22);
  capFoot(ctx, T, W, pad, footBase);
  return {
    cv: sh.cv,
    name: `market-live-news-${NEWS.filter}-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${title}\n${CAP_SITE}`,
  };
}
/* ══════════════════════════════════════════════════════════════
   v4.9.3 · 📷 새창·모달 캡처 — 🗺️ 미장 히트맵 · 💾 D램 현물가 · 📅 경제지표 · 📰 기사
   · 각 모달 헤더의 📷 를 누르면 지금 보고 있는 내용을 캔버스 카드 PNG 로 다시 그려
     기존 openCapModal() 뷰어(공유·복사·저장)로 연다.
   · 히트맵은 1440×1020 가로형(1.5배 = 2160×1530 출력) — 6섹터 44종 · 색상 테마 그대로.
   ══════════════════════════════════════════════════════════════ */
const HEAT_CAP = { W: 1440, H: 1020, S: 1.5 };
function heatCapPalette(col) {
  return col === 'kr'
    ? { up1: '#DC2626', up2: '#B91C1C', dn1: '#2563EB', dn2: '#1D4ED8', flat: '#475569' }
    : { up1: '#16A34A', up2: '#15803D', dn1: '#DC2626', dn2: '#B91C1C', flat: '#475569' };
}
function heatCapMix(hex, base, a) {
  const p = (h) => { const n = parseInt(String(h).replace('#', ''), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
  const A = p(hex), B = p(base);
  return `rgb(${Math.round(A[0] * a + B[0] * (1 - a))},${Math.round(A[1] * a + B[1] * (1 - a))},${Math.round(A[2] * a + B[2] * (1 - a))})`;
}
function heatCapFill(cls, P) {
  if (cls === 'flat') return P.flat;
  const dir = cls.slice(0, 2), lv = +cls.slice(2);
  if (lv === 2) return dir === 'up' ? P.up2 : P.dn2;
  if (lv === 1) return dir === 'up' ? P.up1 : P.dn1;
  return heatCapMix(dir === 'up' ? P.up1 : P.dn1, '#0b1120', 0.6);
}
function heatCapTile(ctx, t, P) {
  const m = t.m || {}, it = m.it || {}, w = t.w, h = t.h;
  roundRect(ctx, t.x + 0.75, t.y + 0.75, Math.max(1, w - 1.5), Math.max(1, h - 1.5), 4);
  ctx.fillStyle = heatCapFill(heatDirCls(m.pc), P); ctx.fill();
  ctx.strokeStyle = 'rgba(0,0,0,.34)'; ctx.lineWidth = 1; ctx.stroke();
  if (w < 26 || h < 22) return;
  const iw = w - 8, ih = h - 8;
  const tk = String(it.tk || it.key || it.id || '').toUpperCase();
  const name = nm(it) || it.ko || '';
  const pc = m.pc;
  const pctTxt = isNum(pc) ? (pc > 0 ? '+' : '') + pc.toFixed(2) + '%' : '–';
  let fs = Math.min(Math.sqrt(w * h) * 0.16, 42, ih / 1.16);
  capF(ctx, 100, 900);
  fs = Math.min(fs, iw / Math.max(0.5, ctx.measureText(tk).width / 100));
  if (fs < 8) return;                       /* 아주 작은 타일은 깔끔한 색 타일만 */
  let pf = Math.max(8.5, Math.min(22, fs * 0.58));
  capF(ctx, 100, 800);
  pf = Math.min(pf, (iw - 2) / Math.max(0.5, ctx.measureText(pctTxt).width / 100));
  const showPct = pf >= 7.8 && ih >= fs + 3 + pf * 1.12;
  let nf = Math.max(8, Math.min(15, fs * 0.44));
  capF(ctx, 100, 700);
  nf = Math.min(nf, iw / Math.max(0.5, ctx.measureText(name).width / 100));
  const showName = showPct && nf >= 8 && ih >= fs + 3 + nf * 1.18 + 2 + pf * 1.12;
  const blockH = fs + (showName ? 2 + nf * 1.18 : 3) + (showPct ? pf * 1.12 : 0);
  const cx = t.x + w / 2;
  let cy = t.y + h / 2 - blockH / 2;
  ctx.save();
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(0,0,0,.55)'; ctx.shadowBlur = 2; ctx.shadowOffsetY = 1;
  ctx.fillStyle = '#fff';
  capF(ctx, fs, 900); ctx.fillText(tk, cx, cy + fs / 2); cy += fs + 3;
  if (showName) { ctx.globalAlpha = 0.94; capF(ctx, nf, 700); ctx.fillText(name, cx, cy + nf * 0.59); ctx.globalAlpha = 1; cy += nf * 1.18 + 2; }
  if (showPct) { capF(ctx, pf, 850); ctx.fillText(pctTxt, cx, cy + pf * 0.56); }
  ctx.restore();
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
}
function capHeatImage() {
  if (typeof HEAT_SECTORS === 'undefined' || !HEAT_SECTORS.length) return null;
  const T = capTheme(), { W, H, S } = HEAT_CAP, pad = 36;
  const kr = heatState.col === 'kr';
  const P = heatCapPalette(heatState.col);
  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, T.card); bg.addColorStop(1, T.bg);
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

  /* 상단 — 브랜드 · 기준 시각 */
  capBrand(ctx, T, pad, W - pad, pad);
  capDivider(ctx, T, pad, W - pad, pad + 26);

  /* 제목 + 부제 · 오른쪽에 색상 범례/현재 색상 테마/갱신 시각 */
  const tBase = pad + 26 + 40;                    /* 102 */
  const titleTxt = '🗺️ 미장 히트맵';
  capF(ctx, 34, 850); ctx.fillStyle = T.tx; ctx.textAlign = 'left';
  ctx.fillText(titleTxt, pad, tBase);
  const subTxt = 'S&P500·나스닥 대표 44종 · 6개 섹터 · 시총 크기별 · 면적 = 시가총액';
  const timeTxt = (() => { const el = $('#heatTime'); return (el && el.textContent) ? el.textContent : ('CNBC · ' + clockFmt.format(new Date()) + ' 갱신'); })();
  capF(ctx, 12, 700);
  const timeW = ctx.measureText(timeTxt).width + 4;
  const sf = capFit(ctx, subTxt, W - pad * 2 - timeW - 20, 13.5, 700, 9.5);
  capF(ctx, sf.size, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
  ctx.fillText(sf.text, pad, tBase + 24);
  capF(ctx, 12, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'right';
  ctx.fillText(timeTxt, W - pad, tBase + 24);
  ctx.textAlign = 'left';

  /* 색 범례 + 현재 색상 테마 칩 */
  const legend = [['상승', P.up1], ['보합', P.flat], ['하락', P.dn1]];
  capF(ctx, 12.5, 800);
  let lgW = 0;
  for (const [lb] of legend) lgW += 16 + ctx.measureText(lb).width + (lgW ? 16 : 0);
  const modeTxt = kr ? '한국식' : '미국식';
  capF(ctx, 10.5, 800);
  const chipW = ctx.measureText(modeTxt).width + 16;
  let lx = W - pad - chipW - 18 - lgW;
  for (const [lb, col] of legend) {
    roundRect(ctx, lx, tBase - 10, 11, 11, 3); ctx.fillStyle = col; ctx.fill();
    capF(ctx, 12.5, 800); ctx.fillStyle = T.tx2; ctx.textAlign = 'left';
    ctx.fillText(lb, lx + 16, tBase);
    lx += 16 + ctx.measureText(lb).width + 16;
  }
  capChip(ctx, T, W - pad - chipW, tBase - 19, modeTxt, 'accent');

  /* 트리맵 보드 — 화면과 같은 heatSquarify 로 6섹터 44종 */
  const boardX = pad, boardY = tBase + 46, boardW = W - pad * 2, boardH = H - 64 - boardY;
  const secs = HEAT_SECTORS.map((s) => {
    const members = s.items.map((id) => {
      const it = itemById(id) || { id, tk: id.toUpperCase(), ko: id };
      const q = state.quotes[id] || {};
      return { id, it, q, cap: heatCapOf(id), pc: heatPctOf(id) };
    });
    let capSum = 0, wp = 0, wn = 0;
    for (const m of members) { capSum += m.cap; if (isNum(m.pc)) { wp += m.pc * m.cap; wn += m.cap; } }
    return Object.assign({}, s, { members, value: capSum, avg: wn > 0 ? wp / wn : NaN });
  });
  const boxes = heatSquarify(secs.map((s) => ({ key: s.id, value: s.value })), boardX, boardY, boardW, boardH);
  const byKey = {}; for (const b of boxes) byKey[b.key] = b;
  const SH = 26, SP = 5;
  for (const s of secs) {
    const b = byKey[s.id]; if (!b) continue;
    roundRect(ctx, b.x + 1, b.y + 1, Math.max(1, b.w - 2), Math.max(1, b.h - 2), 10);
    ctx.fillStyle = withAlpha(T.card, 0.55); ctx.fill();
    ctx.strokeStyle = T.line; ctx.lineWidth = 1; ctx.stroke();
    /* 섹터 헤더 — 이름 + 시총가중 평균 등락률 */
    const hL = b.x + SP + 4, hR = b.x + b.w - SP - 4;
    const avgTxt = isNum(s.avg) ? (s.avg > 0 ? '+' : '') + s.avg.toFixed(2) + '%' : '–';
    const avgCol = !isNum(s.avg) || Math.abs(s.avg) < 0.03 ? P.flat : s.avg > 0 ? P.up1 : P.dn1;
    capF(ctx, 13, 850); const avgW = ctx.measureText(avgTxt).width;
    const hf = capFit(ctx, s.label, Math.max(40, hR - hL - avgW - 12), 14, 800, 8.5);
    ctx.font = `800 ${hf.size}px ${CAP_FONT}`; ctx.fillStyle = T.tx; ctx.textAlign = 'left';
    ctx.fillText(hf.text, hL, b.y + 18);
    capF(ctx, 13, 850); ctx.fillStyle = avgCol; ctx.textAlign = 'right';
    ctx.fillText(avgTxt, hR, b.y + 18);
    ctx.textAlign = 'left';
    /* 타일 */
    const ix = b.x + SP, iy = b.y + SH, iw = b.w - SP * 2, ih = b.h - SH - SP;
    if (iw < 10 || ih < 10) continue;
    const tb = heatSquarify(s.members.map((m) => ({ key: m.id, value: m.cap, m })), ix, iy, iw, ih);
    for (const t of tb) heatCapTile(ctx, t, P);
  }

  /* 하단 안내 + 출처 푸터 */
  capF(ctx, 11, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
  ctx.fillText('타일을 누르면 해당 종목의 상세 차트가 열려요 · 시세 CNBC 기준(지연될 수 있음)', pad, H - 50);
  capFoot(ctx, T, W, pad, H - 24);
  return {
    cv,
    name: `market-live-us-heatmap-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · 미장 시총별 섹터 히트맵 (${kr ? '한국식 색상' : '미국식 색상'})\n${CAP_SITE}`,
  };
}

/* ── 💾 D램 현물가 모달 캡처 — 품목명 · 최근가 · 등락 · 추이 차트 · 같은 섹션 시세 ── */
function capDramImage() {
  const A = DRAM.cur; if (!A) return null;
  const T = capTheme(), W = CAP.W, S = CAP.S, pad = CAP.pad, inner = W - pad * 2;
  const pts = (A.pts || []).filter((p) => p && isNum(p[1])).slice();
  const secs = (DRAM.data && DRAM.data.sections) || [];
  const secObj = secs.find((x) => x.sec === A.sec) || {};
  const rows = (secObj.rows || []).filter(Boolean);
  const mine = rows.find((r) => r.k === A.key) || null;
  const name = (mine && mine.n) || A.name || A.key || 'D램 현물가';
  const dateTxt = secObj.date || (($('#dramNow') || {}).textContent || '');
  const last = pts.length ? pts[pts.length - 1][1] : (mine ? mine.avg : NaN);
  const first = pts.length ? pts[0][1] : NaN;
  let chg = NaN, chgLabel = '';
  if (pts.length > 1 && first > 0) { chg = ((last - first) / first) * 100; chgLabel = `${DRAM.days || 90}일`; }
  else if (mine && isNum(mine.chg)) { chg = mine.chg; chgLabel = '전일 대비'; }
  const chgCls = !isNum(chg) || Math.abs(chg) < 0.005 ? 'flat' : chg > 0 ? 'up' : 'down';
  const chgCol = chgCls === 'up' ? T.up : chgCls === 'down' ? T.down : T.tx3;
  const chgTxt = isNum(chg) ? `${chg > 0 ? '▲' : chg < 0 ? '▼' : '–'} ${chg > 0 ? '+' : ''}${chg.toFixed(2)}%` : '–';
  const priceTxt = isNum(last) ? '$' + fmt(last, last >= 100 ? 2 : last >= 10 ? 3 : 4) : '–';
  const vals = pts.map((p) => p[1]);
  const hiP = (mine && isNum(mine.h)) ? mine.h : (vals.length ? Math.max(...vals) : NaN);
  const loP = (mine && isNum(mine.l)) ? mine.l : (vals.length ? Math.min(...vals) : NaN);
  const dailyChg = (mine && isNum(mine.chg)) ? mine.chg : NaN;
  const tbl = rows.slice(0, 6);

  /* 높이 계산 */
  const chartH = 150;
  const y0 = pad + 46;                        // 브랜드(30)+구분선(16) 아래
  const titleY = y0 + 18;
  const subY = titleY + 17;
  const priceBase = subY + 42;
  const statsTop = priceBase + 12, statsH = 44;
  const chartTop = statsTop + statsH + 16;
  const tblTop = chartTop + chartH + 16;
  const tblH = tbl.length ? 18 + tbl.length * 22 : 0;
  const noteY = tblTop + tblH + (tbl.length ? 12 : 0) + 12;
  const footBase = Math.max(noteY + 26, CAP_MIN_H - 22);   /* 푸터 구분선(base-16)이 안내 문구를 지나지 않게 */
  const H = Math.round(footBase + 22);

  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, T.card); bg.addColorStop(1, T.bg);
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

  capBrand(ctx, T, pad, W - pad, pad);
  capDivider(ctx, T, pad, W - pad, pad + 24);

  /* 제목 · 기준 */
  const tf = capFit(ctx, `💾 ${name}`, inner, 21, 800, 12.5);
  capF(ctx, tf.size, 800); ctx.fillStyle = T.tx;
  ctx.fillText(tf.text, pad, titleY);
  const subTxt = `${dateTxt ? dateTxt + ' 기준 · ' : ''}DRAMeXchange · Session Average(달러)`;
  const sf = capFit(ctx, subTxt, inner, 10.5, 700, 8.5);
  capF(ctx, sf.size, 700); ctx.fillStyle = T.tx3;
  ctx.fillText(sf.text, pad, subY);

  /* 최근가 + 기간 등락 */
  let ps = 38;
  capF(ctx, ps, 800);
  while (ps > 22 && ctx.measureText(priceTxt).width > inner - 150) { ps -= 1; ctx.font = `800 ${ps}px ${CAP_FONT}`; }
  ctx.fillStyle = isNum(last) ? T.tx : T.tx3;
  ctx.fillText(priceTxt, pad, priceBase);
  const pw = ctx.measureText(priceTxt).width;
  const cf = capFit(ctx, `${chgTxt}  ${chgLabel}`, inner - pw - 14, 15.5, 800, 9.5);
  capF(ctx, cf.size, 800); ctx.fillStyle = chgCol; ctx.textAlign = 'right';
  ctx.fillText(cf.text, W - pad, priceBase - 3);
  ctx.textAlign = 'left';

  /* 3칸 요약 — 고가 / 저가 / 전일 변동 */
  const gap = 8, cw = (inner - gap * 2) / 3;
  const stats = [
    ['고가(달러)', isNum(hiP) ? fmt(hiP, hiP >= 100 ? 1 : hiP >= 10 ? 2 : 3) : '–', T.tx],
    ['저가(달러)', isNum(loP) ? fmt(loP, loP >= 100 ? 1 : loP >= 10 ? 2 : 3) : '–', T.tx],
    ['전일 변동', isNum(dailyChg) ? `${dailyChg > 0 ? '▲' : dailyChg < 0 ? '▼' : '–'} ${Math.abs(dailyChg).toFixed(2)}%` : '–', dailyChg > 0 ? T.up : dailyChg < 0 ? T.down : T.tx3],
  ];
  stats.forEach(([lb, val, col], i) => {
    const sx = pad + i * (cw + gap);
    roundRect(ctx, sx, statsTop, cw, statsH, 9);
    ctx.fillStyle = T.panel; ctx.fill();
    ctx.strokeStyle = T.line; ctx.lineWidth = 1; ctx.stroke();
    capF(ctx, 9.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
    ctx.fillText(lb, sx + 9, statsTop + 16);
    const vf = capFit(ctx, String(val), cw - 14, 12.5, 800, 8.5);
    capF(ctx, vf.size, 800); ctx.fillStyle = col;
    ctx.fillText(vf.text, sx + 9, statsTop + 34);
  });

  /* 추이 차트 */
  const cx0 = pad + 40, cx1 = W - pad - 4, cy0 = chartTop, cy1 = chartTop + chartH - 18;
  const plotW = cx1 - cx0, plotH = cy1 - cy0;
  if (pts.length >= 2) {
    let lo = Math.min(...vals), hi = Math.max(...vals);
    if (hi === lo) { hi = lo * 1.05 + 0.01; lo = lo * 0.95 - 0.01; }
    const pd = (hi - lo) * 0.1; lo -= pd; hi += pd;
    const xOf = (i) => cx0 + (pts.length === 1 ? plotW / 2 : (plotW / (pts.length - 1)) * i);
    const yOf = (v) => cy1 - ((v - lo) / (hi - lo)) * plotH;
    /* 가로 눈금 3개 */
    capF(ctx, 8.5, 700); ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    [hi, (hi + lo) / 2, lo].forEach((v, i) => {
      const yy = yOf(v);
      ctx.strokeStyle = T.line; ctx.globalAlpha = (i === 0 || i === 2) ? 0.95 : 0.5;
      ctx.beginPath(); ctx.moveTo(cx0, Math.round(yy) + 0.5); ctx.lineTo(cx1, Math.round(yy) + 0.5); ctx.stroke();
      ctx.globalAlpha = 1; ctx.fillStyle = T.tx3;
      ctx.fillText(v >= 100 ? v.toFixed(0) : v >= 10 ? v.toFixed(2) : v.toFixed(3), cx0 - 6, yy);
    });
    ctx.textBaseline = 'alphabetic';
    /* 면 + 선 */
    ctx.beginPath();
    pts.forEach(([d, v], i) => { const xx = xOf(i), yy = yOf(v); i ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy); });
    ctx.strokeStyle = '#60A5FA'; ctx.lineWidth = 2; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.stroke();
    ctx.lineTo(xOf(pts.length - 1), cy1); ctx.lineTo(xOf(0), cy1); ctx.closePath();
    const gr = ctx.createLinearGradient(0, cy0, 0, cy1);
    gr.addColorStop(0, 'rgba(96,165,250,.30)'); gr.addColorStop(1, 'rgba(96,165,250,0)');
    ctx.fillStyle = gr; ctx.fill();
    /* 최근 값 점 · 라벨 */
    const lv = pts[pts.length - 1][1];
    ctx.beginPath(); ctx.fillStyle = '#60A5FA'; ctx.arc(xOf(pts.length - 1), yOf(lv), 3, 0, Math.PI * 2); ctx.fill();
    capF(ctx, 10, 800); ctx.fillStyle = '#60A5FA'; ctx.textAlign = 'right';
    ctx.fillText('$' + (lv >= 100 ? lv.toFixed(2) : lv.toFixed(3)), xOf(pts.length - 1), Math.max(cy0 + 10, yOf(lv) - 8));
    /* 날짜 라벨 */
    capF(ctx, 8.5, 700); ctx.fillStyle = T.tx3;
    const idx = [0, Math.floor((pts.length - 1) / 2), pts.length - 1];
    idx.forEach((k, j) => {
      ctx.textAlign = j === 0 ? 'left' : j === idx.length - 1 ? 'right' : 'center';
      const xx = j === 0 ? cx0 : j === idx.length - 1 ? cx1 : xOf(k);
      ctx.fillText(String(pts[k][0]).slice(2).replace(/-/g, '.'), xx, chartTop + chartH - 2);
    });
    ctx.textAlign = 'left';
  } else {
    capF(ctx, 10.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'center';
    ctx.fillText('과거 시계열이 아직 없어요 · 오늘 값부터 하루 1회 쌓여요', (cx0 + cx1) / 2, chartTop + chartH / 2);
    ctx.textAlign = 'left';
  }

  /* 같은 섹션 현물가 비교 표 */
  if (tbl.length) {
    capF(ctx, 11.5, 800); ctx.fillStyle = T.tx2; ctx.textAlign = 'left';
    ctx.fillText('같은 섹션 현물가', pad, tblTop + 12);
    capF(ctx, 9.5, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'right';
    ctx.fillText('달러 · 등락률', W - pad, tblTop + 12); ctx.textAlign = 'left';
    tbl.forEach((r, i) => {
      const ry = tblTop + 18 + i * 22;
      const cur = r.k === A.key;
      if (cur) { roundRect(ctx, pad - 4, ry + 1, inner + 8, 20, 6); ctx.fillStyle = withAlpha(T.accent, 0.12); ctx.fill(); }
      const nf = capFit(ctx, String(r.n || r.k || ''), inner - 150, 10.5, cur ? 800 : 700, 8);
      capF(ctx, nf.size, cur ? 800 : 700); ctx.fillStyle = cur ? T.tx : T.tx2; ctx.textAlign = 'left';
      ctx.fillText(nf.text, pad, ry + 15);
      capF(ctx, 10.5, 800); ctx.fillStyle = T.tx; ctx.textAlign = 'right';
      ctx.fillText('$' + fmt(r.avg, r.avg >= 100 ? 1 : r.avg >= 10 ? 2 : 3), W - pad - 58, ry + 15);
      capF(ctx, 10, 800);
      const dcCls = dramChgCls(r.chg);
      ctx.fillStyle = dcCls === 'up' ? T.up : dcCls === 'down' ? T.down : T.tx3;
      ctx.fillText(dramChgTxt(r.chg), W - pad, ry + 15);
      ctx.textAlign = 'left';
    });
  }

  /* 안내 + 푸터 */
  const note = '출처 DRAMeXchange · Session Average(달러) 기준 · 일간/주간 발표 현물가(실시간 아님)';
  const nf2 = capFit(ctx, note, inner, 9.5, 700, 7.5);
  capF(ctx, nf2.size, 700); ctx.fillStyle = T.tx3; ctx.textAlign = 'left';
  ctx.fillText(nf2.text, pad, noteY);
  capFoot(ctx, T, W, pad, footBase);
  return {
    cv,
    name: `market-live-dram-${A.key || 'spot'}-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${name} D램 현물가\n${CAP_SITE}`,
  };
}

/* ── 📅 경제지표 상세 모달 캡처 — 지금 모달에 그려진 내용 그대로 카드로 ── */
function capCalModalImage() {
  const body = $('#calModalBody'), titleEl = $('#calModalTitle');
  if (!body || !titleEl) return null;
  const T = capTheme(), W = CAP.W, S = CAP.S, pad = CAP.pad, inner = W - pad * 2;
  const txt = (el) => (el && el.textContent ? el.textContent.trim() : '');
  const verdictEl = body.querySelector('.calm-head .calm-verdict');
  const title = txt(titleEl) || '경제지표';
  const sub = txt(body.querySelector('.calm-sub'));
  const badge = txt(body.querySelector('.calm-head .badge'));
  const stars = txt(body.querySelector('.calm-head .cev-st'));
  const cat = txt(body.querySelector('.calm-head .calm-cat'));
  const verdict = txt(verdictEl);
  const vcls = verdictEl ? (verdictEl.classList.contains('up') ? 'up' : verdictEl.classList.contains('down') ? 'down' : 'flat') : 'flat';
  const nums = Array.from(body.querySelectorAll('.calm-nums > div')).map((d) => ({
    l: txt(d.querySelector('i')), v: txt(d.querySelector('b')), on: d.classList.contains('on'),
  }));
  const secs = Array.from(body.querySelectorAll('.calm-sec')).map((s) => ({
    h: txt(s.querySelector('h3')),
    ps: Array.from(s.querySelectorAll('p')).map((p) => txt(p)).filter(Boolean),
  }));
  const when = txt($('#calModalWhen'));
  const GOLD = cssVar('--gold') || '#f0b90b';

  /* 측정 — 제목/부제/본문 줄바꿈 */
  const meas = document.createElement('canvas').getContext('2d');
  const TITLE_FS = 21, TITLE_LH = 27;
  capF(meas, TITLE_FS, 800);
  let titleLines = capWrap(meas, title, inner);
  if (titleLines.length > 3) {
    titleLines = titleLines.slice(0, 3);
    let t = titleLines[2];
    while (t.length > 1 && meas.measureText(t + '…').width > inner) t = t.slice(0, -1);
    titleLines[2] = t + '…';
  }
  capF(meas, 12, 700);
  const subLines = sub ? capWrap(meas, sub, inner).slice(0, 2) : [];
  const secLines = secs.map((s) => {
    const lines = [];
    capF(meas, 12, 700);
    for (const p of s.ps) lines.push(...capWrap(meas, p, inner));
    return { h: s.h, lines };
  });

  const y0 = pad + 46;                    // 브랜드 + 구분선 아래 (66)
  const headY = y0;                      // 배지 줄
  let y = y0 + 26;
  const titleTop = y; y += titleLines.length * TITLE_LH;
  const subTop = y; if (subLines.length) y += subLines.length * 16 + 4;
  const numsTop = y + 4; if (nums.length) y += 4 + 56;
  const secsTop = y + 8; y = secsTop;
  for (const s of secLines) y += 18 + s.lines.length * 18.5 + 8;
  const footBase = Math.max(y + 10, CAP_MIN_H - 22);
  const H = Math.round(footBase + 22);

  const cv = document.createElement('canvas');
  cv.width = Math.round(W * S); cv.height = Math.round(H * S);
  const ctx = cv.getContext('2d');
  ctx.setTransform(S, 0, 0, S, 0, 0);
  ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, T.card); bg.addColorStop(1, T.bg);
  ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

  capBrand(ctx, T, pad, W - pad, pad);
  capDivider(ctx, T, pad, W - pad, pad + 24);

  /* 배지 줄 — 국가/통화 배지 · 중요도 ★ · 분류 · 판정 */
  let hx = pad;
  if (badge) hx += capChip(ctx, T, hx, headY - 2, badge, 'accent') + 6;
  if (stars) { capF(ctx, 11, 800); ctx.fillStyle = GOLD; ctx.fillText(stars, hx + 2, headY + 12); hx += ctx.measureText(stars).width + 10; }
  if (verdict) {
    const vcol = vcls === 'up' ? T.up : vcls === 'down' ? T.down : T.tx3;
    capF(ctx, 10.5, 800);
    const vw = ctx.measureText(verdict).width + 14;
    const vx = W - pad - vw;
    if (vx > hx + 4) {
      roundRect(ctx, vx, headY - 2, vw, 20, 6);
      ctx.fillStyle = withAlpha(vcol, 0.16); ctx.fill();
      ctx.strokeStyle = withAlpha(vcol, 0.5); ctx.lineWidth = 1; ctx.stroke();
      ctx.fillStyle = vcol; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(verdict, vx + vw / 2, headY + 8.5);
      ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    }
  }
  if (cat || when) {
    const catTxt = [cat, when].filter(Boolean).join(' · ');
    const catRoom = W - pad - hx - (verdict ? 84 : 0);
    const cf = capFit(ctx, catTxt, Math.max(20, catRoom), 11, 700, 8);
    capF(ctx, cf.size, 700); ctx.fillStyle = T.tx3;
    ctx.fillText(cf.text, hx + 2, headY + 12);
  }

  /* 제목 */
  capF(ctx, TITLE_FS, 800); ctx.fillStyle = T.tx;
  titleLines.forEach((ln, i) => ctx.fillText(ln, pad, titleTop + 21 + i * TITLE_LH));
  /* 부제 */
  if (subLines.length) {
    capF(ctx, 12, 700); ctx.fillStyle = T.tx2;
    subLines.forEach((ln, i) => ctx.fillText(ln, pad, subTop + 13 + i * 16));
  }

  /* 이전 / 예상 / 실제 3칸 */
  if (nums.length) {
    const gap = 6, bw = (inner - gap * (nums.length - 1)) / nums.length;
    nums.forEach((n, i) => {
      const bx = pad + i * (bw + gap);
      roundRect(ctx, bx, numsTop, bw, 52, 10);
      ctx.fillStyle = n.on ? withAlpha(T.accent, 0.16) : T.panel; ctx.fill();
      ctx.strokeStyle = n.on ? withAlpha(T.accent, 0.55) : T.line; ctx.lineWidth = 1; ctx.stroke();
      ctx.textAlign = 'center';
      capF(ctx, 10, 700); ctx.fillStyle = T.tx3; ctx.fillText(n.l, bx + bw / 2, numsTop + 19);
      const vf = capFit(ctx, n.v || '–', bw - 14, 15.5, 800, 9);
      capF(ctx, vf.size, 800); ctx.fillStyle = n.on ? T.accent : T.tx;
      ctx.fillText(vf.text, bx + bw / 2, numsTop + 40);
    });
    ctx.textAlign = 'left';
  }

  /* 섹션 — 무엇을 보는 지표 / 예상·실제 비교 / 시장 영향 */
  let sy = secsTop;
  for (const s of secLines) {
    if (s.h) {
      capF(ctx, 11.5, 800); ctx.fillStyle = T.tx2; ctx.textAlign = 'left';
      ctx.fillText(s.h, pad, sy + 12);
    }
    sy += 18;
    capF(ctx, 12, 700); ctx.fillStyle = T.tx2;
    for (const ln of s.lines) { ctx.fillText(ln, pad, sy + 13); sy += 18.5; }
    sy += 8;
  }

  capFoot(ctx, T, W, pad, footBase);
  return {
    cv,
    name: `market-live-cal-event-${capFileStamp()}.png`,
    text: `${window.ML ? ML.brand() : '마켓라이브'} · ${title}${when ? ' (' + when + ')' : ''}\n${CAP_SITE}`,
  };
}

/* v4.9.3 · 모달 헤더 📷 공통 처리 — 그린 카드의 blob 을 openCapModal() 로 열기 */
async function modalCapOpen(fn, failMsg) {
  try { if (document.fonts && document.fonts.ready) await document.fonts.ready; } catch (_) {}
  let out = null;
  try { out = fn(); } catch (e) { console.warn('modal capture failed', e); }
  if (!out) { toast(failMsg || '캡처할 내용이 없어요'); return; }
  const blob = await new Promise((res) => { try { out.cv.toBlob(res, 'image/png'); } catch (_) { res(null); } });
  if (!blob) { toast('이미지를 만들지 못했어요 · 다시 시도해 주세요'); return; }
  openCapModal(blob, out.name, out.text, out.cv);
}
function bindModalCaps() {
  const on = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
  on('#heatCap', () => modalCapOpen(capHeatImage, '히트맵을 캡처하지 못했어요 · 다시 시도해 주세요'));
  on('#dramCap', () => modalCapOpen(capDramImage, '현물가 캡처할 내용이 없어요'));
  on('#calModalCap', () => modalCapOpen(capCalModalImage, '지표를 캡처할 내용이 없어요'));
  on('#artCap', artShareCard);
}

async function doCapture(kind) {
  if (kind === 'auto' || kind === 'main') kind = capKindForNav();
  if (kind === 'chart') {
    if (!sheetOpen || !CH.item) { toast('종목 상세를 연 뒤 차트 캡처를 눌러주세요'); return; }
    if (!CH.candles || CH.candles.length < 2 || !CH.view) { toast('차트를 아직 불러오는 중이에요 · 잠시 뒤 다시 눌러주세요'); return; }
  }
  try { if (document.fonts && document.fonts.ready) await document.fonts.ready; } catch (_) {}
  /* v4.7.1 · 홈 캡처에는 오늘의 투자자 매매동향이 빠지지 않도록 최신 값을 한 번 더 확인한다 */
  if (kind === 'home') { try { await loadMktTrend(); } catch (_) {} }
  let out = null;
  /* v4.8.2 · 시장 → 반도체 탭은 반도체 전용 캡처(주요 종목 + D램·낸드 현물가) */
  if (kind === 'market' && state.tab === 'semi') kind = 'semi';
  try {
    /* v4.8.8 · 뉴스 브리핑 카드는 영문 제목을 한글로 번역한 뒤 그리므로 await 로 받는다 */
    out = await (kind === 'chart' ? capChartImage()
      : kind === 'home' ? capHomeImage()
      : kind === 'cal' ? capCalImage()
      : kind === 'news' ? capNewsImage()
      : kind === 'semi' ? capSemiImage()
      : capMarketImage());
  }
  catch (e) { console.warn('capture failed', e); }
  if (!out) {
    toast(kind === 'chart' ? '차트를 아직 그리지 못했어요 · 잠시 뒤 다시 눌러주세요'
      : kind === 'cal' ? '일정을 아직 불러오지 못했어요 · 잠시 뒤 다시 눌러주세요'
      : kind === 'news' ? '뉴스를 아직 불러오지 못했어요 · 잠시 뒤 다시 눌러주세요'
      : '캡처할 시세가 없어요');
    return;
  }
  const blob = await new Promise((res) => { try { out.cv.toBlob(res, 'image/png'); } catch (_) { res(null); } });
  if (!blob) { toast('이미지를 만들지 못했어요 · 다시 시도해 주세요'); return; }
  openCapModal(blob, out.name, out.text, out.cv);
}

function capDataUrlOf(cv) {
  let d = '';
  if (cv) { try { d = cv.toDataURL('image/png'); } catch (_) { d = ''; } }
  return d;
}
function capSuffixName(name, i, len) {
  if (len <= 1) return name || 'market-live.png';
  const s = String(name || 'market-live.png');
  const ext = (s.match(/\.[a-z0-9]+$/i) || ['.png'])[0];
  const base = s.replace(/\.[a-z0-9]+$/i, '');
  return `${base}-${i + 1}${ext}`;
}
function capReleaseItems() {
  (CAP.items || []).forEach((it) => {
    if (it && it.url) { try { URL.revokeObjectURL(it.url); } catch (_) {} it.url = ''; }
  });
}
function capEnsureItemBlob(it) {
  return new Promise((res) => {
    if (!it) return res(null);
    if (it.blob) return res(it.blob);
    if (it.canvas) {
      try { it.canvas.toBlob((b) => { if (b) it.blob = b; res(it.blob || null); }, 'image/png'); return; } catch (_) {}
    }
    if (it.dataUrl) {
      try { fetch(it.dataUrl).then((r) => r.blob()).then((b) => { it.blob = b; res(b); }).catch(() => res(null)); return; } catch (_) {}
    }
    res(null);
  });
}
function capShareFiles(items) {
  const out = [];
  (items || []).forEach((it, i) => {
    if (!it || !it.blob) return;
    try { out.push(new File([it.blob], it.name || `market-live-${i + 1}.png`, { type: it.blob.type || 'image/png' })); } catch (_) {}
  });
  return out;
}
function capCanShareFiles(files) {
  try { return !!(files && files.length && navigator.canShare && navigator.canShare({ files })); } catch (_) { return false; }
}
function capUpdateControls() {
  const items = CAP.items || [];
  const files = capShareFiles(items);
  const shareBtn = $('#capShare'), copyBtn = $('#capCopy'), saveBtn = $('#capSave');
  const canOne = capCanShareFiles(files.slice(0, 1));
  const canAll = files.length > 1 && capCanShareFiles(files);
  const canShare = canAll || canOne;
  const canCopy = !!(navigator.clipboard && window.ClipboardItem);
  if (shareBtn) {
    shareBtn.disabled = !canShare;
    shareBtn.textContent = items.length > 1 ? `📤 공유하기 (${items.length}장)` : '공유하기';
  }
  if (copyBtn) copyBtn.disabled = !canCopy;
  if (saveBtn) {
    saveBtn.disabled = !items.length;
    saveBtn.textContent = items.length > 1 ? `💾 이미지 저장 (${items.length}장)` : '이미지 저장';
  }
  const hint = $('#capHint');
  if (hint) {
    const multi = items.length > 1;
    let txt;
    if (multi) {
      txt = canAll ? `총 ${items.length}장을 한 번에 공유할 수 있어요. 카카오톡을 고르면 모든 장이 전송돼요.`
        : canOne ? `이 브라우저는 여러 장 동시 공유가 안 돼요 · 1/${items.length} 요약 카드 1장만 공유되고 나머지는 저장해서 올려주세요.`
        : '이 브라우저는 공유 창을 지원하지 않아요. 각 장을 저장해서 올려주세요.';
      txt += ' 저장이 안 되면 각 이미지를 꾹 눌러 사진첩에 저장해 주세요.';
    } else {
      txt = (canShare
        ? '공유하기를 누르면 카카오톡을 바로 고를 수 있어요. 붙여넣기용으로 복사만 해도 돼요.'
        : '이 브라우저는 공유 창을 지원하지 않아요. 이미지 복사나 저장을 써주세요.')
        + ' 저장이 안 되면 위 이미지를 꾹 눌러 사진첩에 저장해 주세요.';
    }
    hint.textContent = txt;
  }
}
function capRenderPreview() {
  const items = CAP.items || [];
  const multi = items.length > 1;
  const modal = $('#capModal');
  if (modal) modal.classList.toggle('multi', multi);
  const img = $('#capImg');
  if (img && items[0]) {
    const src = items[0].dataUrl || items[0].url || '';
    if (src) img.src = src;
    img.alt = `${items[0].name} 미리보기`;
    img.setAttribute('draggable', 'false');
  }
  const box = $('#capMulti');
  if (box) {
    box.hidden = !multi;
    if (multi) {
      const escA = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
      box.innerHTML = items.map((it, i) => {
        const src = it.dataUrl || it.url || '';
        const dim = it.canvas ? ` · ${it.canvas.width}×${it.canvas.height}` : '';
        return `<div class="cap-page" data-i="${i}">`
          + `<div class="cap-ptop"><span class="cap-pnum">${i + 1}/${items.length}</span>`
          + `<button type="button" class="cap-pg-save" data-i="${i}">💾 이 장 저장${dim}</button></div>`
          + (src ? `<img src="${src}" alt="${escA(it.name)} ${i + 1}번째 장" draggable="false" />` : '')
          + '</div>';
      }).join('');
      box.querySelectorAll('.cap-pg-save').forEach((b) => { b.onclick = () => capSaveItem(+b.dataset.i); });
    } else {
      box.innerHTML = '';
    }
  }
  const meta = $('#capMeta');
  if (meta && items.length) {
    let bytes = 0, maxW = 0, maxH = 0;
    items.forEach((it) => {
      if (it.blob) bytes += it.blob.size;
      else if (it.dataUrl) bytes += Math.round(it.dataUrl.length * 3 / 4);
      if (it.canvas) { maxW = Math.max(maxW, it.canvas.width); maxH = Math.max(maxH, it.canvas.height); }
    });
    const kb = Math.max(1, Math.round(bytes / 1024));
    if (multi) {
      meta.textContent = `총 ${items.length}장 · ${maxW || 1080}×${maxH}px 이하 · 고화질 · ${kb}KB`;
    } else {
      const c = items[0].canvas;
      const wh = c ? `${c.width}×${c.height}px` : (maxW ? `${maxW}×${maxH}px` : '');
      /* v4.8.11 · 단일 고화질 카드(1장) 표기 */
      meta.textContent = wh ? `${wh} · 1장 고화질 · ${kb}KB` : `${kb}KB`;
    }
  }
  capUpdateControls();
}
function openCapModal(blobOrItems, name, text, cv, extraCanvases) {
  const defText = text || `${window.ML ? ML.brand() : '마켓라이브'} · ${window.ML ? ML.t('실시간 시세') : '실시간 시세'}\n${CAP_SITE}`;
  let raw = [];
  if (Array.isArray(blobOrItems)) raw = blobOrItems.slice();
  else if (Array.isArray(extraCanvases) && extraCanvases.length) {
    /* v4.8.10 · 4번째 인자 extraCanvases — 캔버스 여러 장을 이어 붙여 다중 카드로 */
    const nAll = 1 + extraCanvases.length;
    raw = [{ blob: blobOrItems, canvas: cv || null, name: capSuffixName(name || 'market-live.png', 0, nAll) }];
    extraCanvases.forEach((c, k) => raw.push({ canvas: c, name: capSuffixName(name || 'market-live.png', k + 1, nAll) }));
  } else {
    raw = [{ blob: blobOrItems, canvas: cv || null, name: name }];
  }
  capReleaseItems();
  if (CAP.url) { URL.revokeObjectURL(CAP.url); CAP.url = ''; }
  const baseName = name || 'market-live.png';
  const items = [];
  raw.forEach((r, i) => {
    let it = null;
    if (r && r.blob) it = { blob: r.blob, canvas: r.canvas || null, dataUrl: r.dataUrl || capDataUrlOf(r.canvas), name: r.name || capSuffixName(baseName, i, raw.length) };
    else if (r && typeof Blob !== 'undefined' && r instanceof Blob) it = { blob: r, canvas: null, dataUrl: '', name: capSuffixName(baseName, i, raw.length) };
    else if (r && r.canvas && typeof r.canvas.toDataURL === 'function') it = { blob: null, canvas: r.canvas, dataUrl: capDataUrlOf(r.canvas), name: r.name || capSuffixName(baseName, i, raw.length) };
    else if (r && typeof r.toDataURL === 'function') it = { blob: null, canvas: r, dataUrl: capDataUrlOf(r), name: capSuffixName(baseName, i, raw.length) };
    if (it) items.push(it);
  });
  CAP.items = items;
  CAP.text = defText;
  const first = items[0] || { blob: null, canvas: null, dataUrl: '', name: baseName };
  CAP.blob = first.blob; CAP.name = first.name; CAP.dataUrl = first.dataUrl || '';
  CAP.url = first.blob ? URL.createObjectURL(first.blob) : '';
  items.forEach((it) => {
    if (!it.url && it.blob) { try { it.url = URL.createObjectURL(it.blob); } catch (_) {} }
    if (!it.dataUrl && it.blob) {
      try {
        const fr = new FileReader();
        fr.onload = () => { it.dataUrl = String(fr.result || ''); capRenderPreview(); };
        fr.readAsDataURL(it.blob);
      } catch (_) {}
    }
  });
  capRenderPreview();
  $('#capBack').hidden = false;
  $('#capModal').hidden = false;
  /* 4번째 인자 extraCanvases 등 blob 이 없는 항목은 toBlob 으로 채운 뒤 상태를 갱신 */
  if (items.some((it) => !it.blob)) {
    Promise.all(items.map(capEnsureItemBlob)).then(() => {
      items.forEach((it) => { if (!it.url && it.blob) { try { it.url = URL.createObjectURL(it.blob); } catch (_) {} } });
      capRenderPreview();
    });
  }
}
function closeCapModal() {
  $('#capModal').hidden = true;
  $('#capBack').hidden = true;
  const url = CAP.url;
  CAP.url = '';
  CAP.dataUrl = '';
  const items = CAP.items || [];
  CAP.items = [];
  CAP.blob = null;
  if (url) setTimeout(() => { try { URL.revokeObjectURL(url); } catch (_) {} }, 400);
  items.forEach((it) => {
    if (it && it.url) {
      const u = it.url; it.url = '';
      setTimeout(() => { try { URL.revokeObjectURL(u); } catch (_) {} }, 400);
    }
  });
  const modal = $('#capModal'); if (modal) modal.classList.remove('multi');
  const box = $('#capMulti'); if (box) { box.hidden = true; box.innerHTML = ''; }
}

async function capShare() {
  const items = CAP.items || [];
  if (!items.length) return;
  await Promise.all(items.map(capEnsureItemBlob));
  capUpdateControls();
  const files = capShareFiles(items);
  if (!files.length) { toast('공유할 이미지를 준비하지 못했어요 · 저장을 눌러주세요'); return; }
  let shareFiles = files;
  let multiNote = '';
  if (files.length > 1 && !capCanShareFiles(files)) {
    if (capCanShareFiles([files[0]])) {
      shareFiles = [files[0]];
      multiNote = `이 브라우저는 여러 장 동시 공유가 안 돼요 · 1/${files.length} 요약 카드만 공유했어요`;
    } else {
      toast('이 브라우저는 공유를 지원하지 않아요 · 저장해서 카톡에 올려주세요');
      return;
    }
  } else if (!capCanShareFiles(files)) {
    toast('이 브라우저는 공유를 지원하지 않아요 · 저장해서 카톡에 올려주세요');
    return;
  }
  try {
    await navigator.share({ files: shareFiles, title: (window.ML ? ML.t('마켓라이브 · 실시간 시세') : '마켓라이브 · 실시간 시세'), text: CAP.text });
    toast(multiNote || (files.length > 1
      ? `카드 ${files.length}장을 한 번에 공유했어요! 단톡방에 올라갔는지 확인해 주세요`
      : '공유 완료! 단톡방에 올라갔는지 확인해 주세요'));
  } catch (e) {
    if (e && e.name === 'AbortError') return;   // 사용자가 공유 창을 닫음
    toast('공유를 열지 못했어요 · 이미지 복사나 저장을 써주세요');
  }
}
async function capCopy() {
  const items = CAP.items || [];
  if (!items.length) return;
  if (!navigator.clipboard || !window.ClipboardItem) {
    toast('이 브라우저는 이미지 복사를 지원하지 않아요 · 저장을 눌러주세요');
    return;
  }
  await capEnsureItemBlob(items[0]);
  const blob = items[0].blob;
  if (!blob) { toast('복사할 이미지를 준비하지 못했어요 · 이미지 저장을 눌러주세요'); return; }
  const multi = items.length > 1;
  try {
    await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
    toast(multi ? `1/${items.length} 요약 카드를 복사했어요! 카톡에 붙여넣기 하세요` : '이미지가 복사되었어요! 카톡에 붙여넣기 하세요');
    return;
  } catch (_) {}
  try {
    await navigator.clipboard.write([new ClipboardItem({ 'image/png': Promise.resolve(blob) })]);
    toast(multi ? `1/${items.length} 요약 카드를 복사했어요! 카톡에 붙여넣기 하세요` : '이미지가 복사되었어요! 카톡에 붙여넣기 하세요');
  } catch (_) {
    toast('복사가 안 됐어요 · 이미지 저장을 눌러주세요');
  }
}
function capDownload() {
  const href = CAP.url || CAP.dataUrl;
  if (!href) return false;
  try {
    const a = document.createElement('a');
    a.href = href;
    a.download = CAP.name || 'market-live.png';
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    a.remove();
    return true;
  } catch (_) { return false; }
}
function capDownloadItem(i) {
  const it = (CAP.items || [])[i];
  if (!it) return false;
  const href = it.dataUrl || it.url || '';
  if (!href) return false;
  try {
    const a = document.createElement('a');
    a.href = href;
    a.download = it.name || 'market-live.png';
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    a.remove();
    return true;
  } catch (_) { return false; }
}
function capSaveItem(i) {
  const it = (CAP.items || [])[i];
  if (!it) return;
  const go = () => {
    if (capDownloadItem(i)) toast(`${i + 1}번째 장을 저장했어요`, 2200);
    else toast('저장하지 못했어요 · 이미지를 꾹 눌러 저장해 주세요', 2600);
  };
  if (it.dataUrl || it.url) { go(); return; }
  capEnsureItemBlob(it).then(() => { if (it.blob && !it.url) { try { it.url = URL.createObjectURL(it.blob); } catch (_) {} } go(); });
}
async function capSave() {
  const items = CAP.items || [];
  if (!items.length) return;
  /* v4.8.8 · 안드로이드 PWA·카카오톡/인앱 브라우저는 blob: URL 에 <a download> 를 걸어도
     저장이 무시되는 경우가 많다 — 인앱이면 공유 시트(사진 저장)를 먼저 열고,
     일반 브라우저는 다운로드를 시도한 뒤 "꾹 눌러 저장" 안내를 함께 보여준다. */
  const ua = navigator.userAgent || '';
  const inApp = /KAKAOTALK|NAVER|Instagram|FBAN|FBAV|Line\/|; wv\)/i.test(ua);
  let standalone = false;
  try { standalone = window.matchMedia('(display-mode: standalone)').matches || window.navigator.standalone === true; } catch (_) {}
  if (items.length > 1) {
    /* v4.8.10 · 분할 카드 — 모든 장을 순차 저장(인앱은 공유 시트로 전체 저장 시도) */
    await Promise.all(items.map(capEnsureItemBlob));
    items.forEach((it) => { if (!it.url && it.blob) { try { it.url = URL.createObjectURL(it.blob); } catch (_) {} } });
    const files = capShareFiles(items);
    if ((inApp || standalone) && capCanShareFiles(files) && typeof navigator.share === 'function') {
      try {
        await navigator.share({ files, title: '마켓라이브 이미지', text: CAP.text || '' });
        toast('저장 창에서 사진 저장을 골라주세요 · 안 뜨면 각 이미지를 꾹 눌러 저장해 주세요', 3600);
        return;
      } catch (e) { if (e && e.name === 'AbortError') return; }
    }
    let saved = 0;
    for (let i = 0; i < items.length; i++) {
      if (capDownloadItem(i)) saved++;
      await new Promise((res) => setTimeout(res, 320));
    }
    toast(saved
      ? `총 ${items.length}장을 순서대로 저장했어요 · 안 되면 각 이미지를 꾹 눌러 저장해 주세요`
      : '저장하지 못했어요 · 각 이미지를 꾹 눌러 저장해 주세요', 3600);
    return;
  }
  if (!CAP.blob && !CAP.dataUrl) return;
  let file = null;
  try { if (CAP.blob) file = new File([CAP.blob], CAP.name || 'market-live.png', { type: 'image/png' }); } catch (_) {}
  const canShare = !!(file && navigator.canShare && navigator.canShare({ files: [file] }));
  if ((inApp || standalone) && canShare && typeof navigator.share === 'function') {
    try {
      navigator.share({ files: [file], title: '마켓라이브 이미지', text: CAP.text || '' })
        .then(() => toast('저장 창에서 사진 저장을 골라주세요 · 안 뜨면 이미지를 꾹 눌러 저장해 주세요', 3600))
        .catch((e) => {
          if (e && e.name === 'AbortError') return;
          capDownload();
          toast('저장 창이 안 뜨면 위 이미지를 꾹 눌러 저장해 주세요', 3600);
        });
      return;
    } catch (_) {}
  }
  capDownload();
  toast((inApp || standalone)
    ? '저장 창이 안 뜨면 위 이미지를 꾹 눌러 사진첩에 저장해 주세요'
    : '이미지를 저장했어요 · 안 되면 위 이미지를 꾹 눌러 저장해 주세요', 3400);
}

/* 헤더·차트·전체화면의 📷 는 모두 data-cap으로 한 곳에서 받는다 */
function bindCapture() {
  document.addEventListener('click', (e) => {
    const b = e.target && e.target.closest ? e.target.closest('[data-cap]') : null;
    if (!b) return;
    /* v4.8.0 · 위젯(v480) 카드의 📷 버튼은 위젯이 자기 카드로 처리한다 —
       같은 data-cap 속성을 쓰므로 여기서는 건너뛴다(앱 화면 캡처가 겹쳐 열리던 문제) */
    if (b.closest('.w480')) return;
    e.preventDefault();
    doCapture(b.dataset.cap || 'auto');
  });
  const on = (id, fn) => { const el = $(id); if (el) el.onclick = fn; };
  on('#capClose', closeCapModal);
  on('#capBack', closeCapModal);
  on('#capShare', capShare);
  on('#capCopy', capCopy);
  on('#capSave', capSave);
}

function startClock() {
  const tickFn = () => {
    const c = $('#clock');
    if (c) c.textContent = clockFmt.format(new Date());
    if (document.visibilityState === 'visible') {
      const left = Math.max(0, Math.ceil((nextTickAt - Date.now()) / 1000));
      const cd = $('#countdown');
      if (cd) cd.textContent = state.settings.refresh === 0 ? '수동 모드' : `${left}초 후 갱신`;
    }
  };
  tickFn();
  setInterval(tickFn, 1000);
}

/* ═════════ v4.8.31 · 뒤로가기 가드 (안드로이드 크롬/PWA — 뒤로가기 한 번에 종료되지 않게) ═════════
   · 뒤로가기 1회 → ① 열린 모달·시트(최상단 하나)만 닫기 ② 홈이 아닌 탭이면 홈 탭으로
     ③ 홈이면 "'뒤로' 버튼을 한 번 더 누르시면 종료됩니다." 안내만 띄우고 앱 유지.
   · 홈에서 안내 뒤 진짜 뒤로가기를 한 번 더 누르면 = 히스토리의 첫 항목 → 안드로이드가 앱을 닫는다.
   ■ 왜 v4.8.0~4.8.30 은 실폰에서 '또 한 번에 종료'가 됐나 —
     크롬(크로미움)의 History Manipulation Intervention:
       ㉠ 사용자 활성화 없이 history.pushState 로 만든 항목을 '건너뛸 항목'으로 표시하고,
       ㉡ 그 순간 '이 문서의 모든 같은 문서 히스토리 항목'을 건너뛸 항목으로 바꾼다
          → CanGoBack() 이 false → 다음 뒤로가기 한 번에 탭/앱이 닫힌다.
       ㉢ 같은 문서 뒤로가기(하드웨어 뒤로가기) 뒤에는 새 사용자 제스처가 있을 때까지
          이전 활성화를 인정하지 않는다(crbug.com/1248529).
     이전 버전은 popstate 직후·2초 타이머·제스처 뒤 setTimeout 에서 pushState 를 해서
     그 항목이 skippable 이 되고 히스토리 전체가 독이 됐다 → 다음 뒤로가기 한 번에 종료.
   ■ v4.8.31 규칙 — pushState 는 오직 '진짜 사용자 제스처' 핸들러 안에서 동기로만 한다.
     (탭 pointerup · click · keydown · 마우스 pointerdown = 브라우저가 사용자 활성화를 준 순간)
     popstate·타이머 안에서는 절대 pushState 하지 않는다. 가드 항목이 소비되면(뒤로가기)
     다음 탭/클릭 순간 onActivate 가 다시 쌓는다. */
/* v4.11.0 · 🔙 삼성 인터넷(PWA) 맞춤 뒤로가기 가드 — v4.8.31 규칙(진짜 사용자 제스처 핸들러 안에서 동기 pushState만,
   popstate·타이머에서는 절대 pushState 금지)은 그대로 지키면서 삼성 인터넷이 싫어하는 두 가지를 고친다:
     ① 똑같은 `#app` 해시는 삼성 인터넷이 히스토리 1칸으로 합칠 수 있다 → 탭별 실제 해시
        `#home` · `#mkt` · `#cal` · `#news` · `#plaza` · `#set` (+ 오버레이가 열려 있으면 `-ov`) 를 쓴다.
     ② 삼성 인터넷은 pointerup 을 사용자 제스처로 인정하지 않을 때가 있다 → `click` · `touchend` · `keydown`
        (캡처에서 동기 장전 + 버블에서 한 번 더 맞춤)에서만 장전한다.
   우선순위는 그대로 — ① 열린 모달/시트/미니게임 닫기 → ② 홈이 아닌 탭이면 홈으로 → ③ 홈에서 2초 내 재클릭 시 종료 토스트. */
/* v4.12.1 · idx = 지금 위치에서 뒤로가기로 소비할 수 있는 가드 항목 수(홈 1 + 오버레이 1 + 홈이 아닌 탭 1, 최대 3) */
const BACK_GUARD = { lastBackAt: 0, gesturing: false, gTmr: 0, idx: 0 };
function backGuardState() {
  try { return !!(history.state && history.state.ml === 1); } catch (_) { return false; }
}
/* 지금 화면(탭)의 실제 해시 — `-ov` 는 모달·시트·도움말·미니게임 등 오버레이가 열려 있을 때 */
function backGuardTabHash(nav) {
  const n = nav === undefined ? state.nav : nav;
  if (n === 'market' || n === 'watch' || n === 'search') return 'mkt';
  if (n === 'calendar') return 'cal';
  if (n === 'news') return 'news';
  if (n === 'extra') return 'plaza';
  if (n === 'tools') return 'set';
  return 'home';
}
function backGuardOverlayOpen() {
  try {
    if (window.ML_HELP && ML_HELP.open) return true;
    if (document.querySelector('.w480-modal-wrap')) return true;
    const w = document.querySelector('.w480-sp-world');
    if (w && w.classList.contains('fs')) return true;
    if (document.querySelector('.w480-sp-pane.on .w480-game:not([hidden])')) return true;
    if (document.querySelector('.w480-av-panel:not([hidden])')) return true;
    if (heatState.open) return true;
    for (const sel of ['#capModal', '#calModal', '#dramModal', '#artModal', '#docModal', '#modal']) { const el = $(sel); if (el && !el.hidden) return true; }
    if (window.ML_V483 && ML_V483.isOpen && ML_V483.isOpen()) return true;
    if (sheetOpen) return true;
  } catch (_) {}
  return false;
}
function backGuardTag() { return backGuardTabHash() + (backGuardOverlayOpen() ? '-ov' : ''); }
function backGuardHref(tag) {
  try {
    const u = new URL(location.href);
    return u.pathname + u.search + '#' + (tag || backGuardTag());
  } catch (_) { return '#' + (tag || backGuardTag()); }
}
/* 사용자 활성화가 살아 있는 제스처 핸들러 안에서만 호출한다 (동기)
   v4.11.7 · 🔙 히스토리 쌓임 수정 — 탭을 옮길 때마다 pushState 로 계속 쌓지 않고,
   활성 항목이 이미 있으면 history.replaceState 로 해시만 바꿔 끼운다(뒤에 가드 항목 1개만 유지).
   · 뒤로가기 1번(다른 탭) → 홈 · 홈에서 1번 → ‘한 번 더 누르면 종료’ 토스트 · 2초 안에 또 누르면 종료
   · 활성 항목은 오직 ‘진짜 사용자 제스처’ 안에서 딱 1번만 pushState (Chrome 히스토리 개입 규칙 준수 · 타이머/popstate 에서는 절대 pushState 금지) */
/* 지금 화면 단계만큼 필요한 가드 항목 수 — 홈 1 + (오버레이 열림 ? 1 : 0) + (홈이 아닌 탭 ? 1 : 0) */
function backGuardNeed() {
  let n = 1;
  try { if (backGuardOverlayOpen()) n++; } catch (_) {}
  try { if (state.nav !== 'home') n++; } catch (_) {}
  return n;
}
/* 현재 항목의 해시만 지금 화면에 맞춘다(replaceState — 항목을 새로 만들지 않아 skippable 표시 대상이 아니다) */
function backGuardSyncHash() {
  try {
    if (BACK_GUARD.idx > 0) {
      const tag = backGuardTag();
      if (location.hash !== '#' + tag) history.replaceState({ ml: 1, t: Date.now(), tab: tag }, '', backGuardHref(tag));
      return true;
    }
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
    return false;
  } catch (_) { return false; }
}
/* v4.12.1 · 🔙 뒤로가기 가드 재설계 — pushState 는 오직 진짜 사용자 제스처(click·touchend·keydown) 핸들러 안에서만.
   · 크롬 History Manipulation Intervention: 사용자 활성화 없이 pushState 하면 같은 문서 항목 ‘전체’가 skippable 이 되고
     (CanGoBack=false → 앱 종료), 같은 문서 뒤로가기 직후에는 새 제스처가 있을 때까지 이전 활성화를 인정하지 않는다.
   · 그래서 popstate 안에서는 절대 pushState 하지 않는다(v4.11.7 은 popstate 안에서 replaceState+pushState 를 해
     가드를 소비한 뒤 항목 전체가 skippable 이 되어 다음 뒤로가기 한 번에 앱이 닫혔다).
   · 대신 제스처마다 ‘화면 단계만큼’ 가드를 미리 쌓아 둔다: 홈 1칸 · 홈이 아닌 탭이면 +1 · 오버레이가 열려 있으면 +1.
     뒤로가기 1번 = 가드 1칸 소비 → ① 열린 오버레이 닫기 ② 홈으로 ③ 홈이면 “한 번 더 누르면 종료돼요” 토스트. */
function backGuardSync() {
  try {
    if (!BACK_GUARD.gesturing) return (backGuardSyncHash(), BACK_GUARD.idx > 0);
    const need = backGuardNeed();
    while (BACK_GUARD.idx < need) {
      history.pushState({ ml: 1, t: Date.now(), tab: backGuardTag() }, '', backGuardHref(backGuardTag()));
      BACK_GUARD.idx++;
    }
    backGuardSyncHash();
    return BACK_GUARD.idx > 0;
  } catch (_) { return false; }
}
/* setNav 가 진짜 사용자 제스처(click·touchend·keydown) 처리 중에 불렸을 때만 가드 항목을 채운다 */
function backGuardOnNav() {
  try { if (BACK_GUARD.gesturing) backGuardSync(); } catch (_) {}
}
/* 앱을 열거나 되돌아올 때 — 가드 상태가 아닌 해시(#app·옛 해시)만 남아 있으면 기준 주소로 되돌린다.
   여기서는 pushState 를 하지 않는다(replaceState 는 '건너뛸 항목' 표시 대상이 아니다). */
function backGuardBoot() {
  try {
    /* v4.11.2 · #admin 해시 — 오빠 전용 관리자 인박스 진입 (해시를 정리한 뒤 인박스를 연다) */
    if (String(location.hash || '').toLowerCase() === '#admin') {
      try { history.replaceState(null, '', location.pathname + location.search); } catch (_) {}
      setTimeout(() => { try { if (window.__ML_ADMIN && window.__ML_ADMIN.open) window.__ML_ADMIN.open(); } catch (_) {} }, 0);
      return;
    }
    if (location.hash && !backGuardState()) history.replaceState(null, '', location.pathname + location.search);
  } catch (_) {}
}
/* v4.12.1 · 첫 실행 가드 1칸 — 터치 전에는 크롬이 이 항목을 skippable 로 보지만,
   첫 제스처(터치)가 오는 순간 같은 문서 항목 전체가 unskippable 로 풀려 첫 뒤로가기부터 가드가 산다.
   (터치 없는 ‘첫 뒤로가기’는 웹 보안 정책상 막을 수 없다.) 원격 주소의 #admin 진입은 가드를 얹지 않는다. */
function backGuardInit() {
  try {
    backGuardBoot();
    if (String(location.hash || '').toLowerCase() === '#admin') { BACK_GUARD.idx = 0; return; }
    if (!backGuardState()) history.pushState({ ml: 1, t: Date.now(), tab: backGuardTag() }, '', backGuardHref(backGuardTag()));
    BACK_GUARD.idx = 1;
  } catch (_) { BACK_GUARD.idx = 0; }
}
/* 열려 있는 가장 위 오버레이 하나만 닫는다 — 닫았으면 true */
function closeTopOverlay() {
  const vis = (el) => !!el && !el.hidden;
  /* v4.10.2 · ❓ 도움말 팝오버가 가장 위 — 먼저 닫는다 */
  if (window.ML_HELP && ML_HELP.open) { try { mlHelpClose(); } catch (_) {} return true; }
  /* v4.8.1 · 위젯(v480) 모달 — 알림 설정·계산기·100위 랭킹·AI 비서 카드·📢 공지사항 등 (z-index 120 으로 가장 위) */
  const wm = document.querySelector('.w480-modal-wrap');
  if (wm) { const x = wm.querySelector('[data-close]'); if (x) x.click(); else wm.remove(); return true; }
  /* v4.10.2 · 3D 메타버스 — 전체화면 → 미니게임 → 코디 패널 순으로 닫는다 */
  try {
    const w = document.querySelector('.w480-sp-world');
    if (w && w.classList.contains('fs')) { if (window.__ML_SPACES && window.__ML_SPACES.setFull) window.__ML_SPACES.setFull(false); return true; }
    const gm = document.querySelector('.w480-sp-pane.on .w480-game:not([hidden])');
    if (gm) { const x = gm.querySelector('.w480-game-x, .w480-rocket-x, .w480-rhythm-x'); if (x) x.click(); else gm.hidden = true; return true; }
    const av = document.querySelector('.w480-av-panel:not([hidden])');
    if (av) { const c = av.querySelector('.w480-av-close'); if (c) c.click(); else av.hidden = true; return true; }
  } catch (_) {}
  /* v4.9.2 · 🗺️ 미장 히트맵 모달 — 뒤로가기하면 먼저 닫는다 */
  if (heatState.open) { closeHeat(); return true; }
  if (vis($('#capModal'))) { closeCapModal(); return true; }
  /* v4.8.3 · 📰 데일리 리포트 모달 — 뒤로가기하면 먼저 닫는다 */
  if (window.ML_V483 && ML_V483.isOpen && ML_V483.isOpen()) { try { ML_V483.close(); } catch (_) {} return true; }
  if (vis($('#calModal'))) { closeCalModal(); return true; }
  if (vis($('#dramModal'))) { closeDramChart(); return true; }
  if (vis($('#artModal'))) { closeNewsArticle(); return true; }
  if (vis($('#docModal'))) { closeDoc(); return true; }
  if (vis($('#modal'))) { closeModal(); return true; }
  if (sheetOpen) { closeSheet(); return true; }
  return false;
}
function bindBackGuard() {
  if (!window.history || !history.pushState) return;
  backGuardInit();
  /* ① 진짜 사용자 제스처 — 캡처(핸들러보다 먼저)에서 표시를 켜고 동기로 한 번 장전,
     버블(그 클릭의 모든 핸들러가 끝난 뒤)에서 탭 이동·오버레이 열림/닫힘을 반영해 한 번 더 맞춘다.
     둘 다 '그 제스처 이벤트 안'에서 동기로 실행되므로 사용자 활성화가 살아 있다. */
  const onGestureStart = (e) => {
    if (!e || e.isTrusted !== true) return;
    BACK_GUARD.gesturing = true;
    try { clearTimeout(BACK_GUARD.gTmr); } catch (_) {}
    /* 중간에서 stopPropagation 으로 버블을 막아도 표시가 남지 않도록 안전 해제(타이머는 표시만 끈다 — pushState 금지) */
    BACK_GUARD.gTmr = setTimeout(() => { BACK_GUARD.gesturing = false; }, 300);
    backGuardSync();
  };
  const onGestureEnd = (e) => {
    if (!e || e.isTrusted !== true) return;
    try { backGuardSync(); } catch (_) {}
    BACK_GUARD.gesturing = false;
    try { clearTimeout(BACK_GUARD.gTmr); } catch (_) {}
  };
  /* click · touchend · keydown — 어느 기기에서나 사용자 활성화를 동반하는 실제 제스처 (삼성 인터넷은 pointerup 을 씹을 수 있다) */
  ['click', 'touchend', 'keydown'].forEach((ev) => {
    window.addEventListener(ev, onGestureStart, true);
    window.addEventListener(ev, onGestureEnd, false);
  });
  /* 앱을 다시 열거나(설치 앱·탭 복귀) bfcache 에서 돌아오면 — 해시만 정리한다(pushState 금지) */
  window.addEventListener('pageshow', backGuardBoot);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') backGuardBoot(); });
  /* ② 뒤로가기 — 여기서는 절대 pushState 하지 않는다 (활성화가 인정되지 않아 항목 전체가 skippable 이 된다).
     v4.12.1 · 뒤로가기 1번 = 미리 쌓아 둔 가드 항목 1칸 소비(idx--). 가드는 제스처(①) 안에서만 화면 단계만큼 채운다.
     ① 열린 모달·시트·공지·코디·미니게임·전체화면 닫기 → ② 홈이 아니면 홈으로
     → ③ 홈이면 “한 번 더 누르면 종료돼요” 토스트(2초) → 그 다음 뒤로가기에 종료. */
  window.addEventListener('popstate', () => {
    /* v4.12.1 · 뒤로가기 1번 = 가드 항목 1칸 소비. 여기서는 절대 pushState 하지 않는다(활성화 없는 pushState 금지). */
    if (BACK_GUARD.idx > 0) BACK_GUARD.idx--;
    try { if (closeTopOverlay()) { backGuardSyncHash(); return; } } catch (_) {}
    if (state.nav !== 'home') {
      try { setNav('home'); } catch (_) {}
      backGuardSyncHash();
      return;
    }
    /* 홈에서 할 일이 없는데 아직 가드가 남아 있으면(탭을 직접 눌러 과잉 가드가 생긴 경우) 한 칸 더 건너뛴다 */
    if (BACK_GUARD.idx > 0) { try { history.back(); } catch (_) {} return; }
    const now = Date.now();
    if (now - BACK_GUARD.lastBackAt <= 2000) { BACK_GUARD.lastBackAt = 0; return; }
    BACK_GUARD.lastBackAt = now;
    toast(AI_TXT('한 번 더 누르면 종료돼요'), 2000);
  });
}

/* ═════════ v4.8.0 · 🔔 알림·💬 AI 비서·🌊 한강/김프·🔥 랭킹·🗳️ 투표·🧰 도구 위젯 통합
   v480_widgets.js 의 공개 API(window.ML_V480)만 쓴다. 슬롯(#v480HomeTopSlot·
   #v480HomeBottomSlot·#v480ToolsSlot·#alertBtn)에 첫 1회만 붙이고, 그 다음부터는
   갱신된 시세·뉴스를 ctx 로 넘기기만 한다(위젯이 같은 데이터를 다시 받지 않게). */
const V480 = { mounted: false, handles: null, lastNews: 0 };
/* 위젯(랭킹·비서)은 종목 코드만 넘긴다 — 앱 화면이 쓰는 종목 id 로 바꿔 상세를 연다 */
function v480OpenDetail(code) {
  const c = String(code || '').trim();
  if (!c) return;
  if (itemById(c)) { openSheet(c); return; }
  const all = allItems().concat(Object.values(state.custom || {}));
  const hit = all.find((it) => it && (it.tk === c || it.key === c));
  if (hit) { openSheet(hit.id); return; }
  const row = (state.krx || []).find((r) => r && r[0] === c);
  openKrx(c, (row && row[1]) || c);   // 목록에 없는 종목은 커스텀 종목으로 열기
}
function v480ItemMeta(it) {
  return it ? { id: it.id, ko: it.ko, en: it.en, tk: it.tk, key: it.key, cat: it.cat, mk: it.mk,
    badge: it.badge || '', unit: it.unit || '', dp: it.dp || 0, al: it.al || null } : null;
}
/* v4.10.5 · 트레이딩룸 모니터 설정 — 앱 전체 종목(카탈로그 + 코인 전체 + ETF + 국내 주식) 검색 */
function v480SearchItems(q, limit) {
  const qq = String(q || '').toLowerCase().replace(/\s+/g, '');
  const seen = new Set();
  const out = [];
  const pool = allItems().concat(etfAll.items || [], krAll.items || []);
  for (const it of pool) {
    if (!it || !it.id || seen.has(it.id)) continue;
    seen.add(it.id);
    const hay = [it.ko, it.en, it.tk, it.key, it.id, (it.al || []).join(',')].join(' ').toLowerCase().replace(/\s+/g, '');
    if (qq && hay.indexOf(qq) < 0) continue;
    out.push(v480ItemMeta(it));
    if (out.length >= (limit || 30)) break;
  }
  return out;
}
function v480Ctx() {
  return {
    quotes: state.quotes,
    usd: state.usd,
    news: (NEWS.items || []).map((x) => ({ title: x.title, link: x.link, at: x.ts, source: x.src })),
    openDetail: v480OpenDetail,
    toast: (m, ms) => toast(m, ms),
    lang: (window.ML && ML.lang && ML.lang()) || 'ko',
    /* v4.8.2 · AI 비서 동적 종목 탐색 — 앱에 이미 로드된 전 종목(지수·미장·선물·코인·원자재 포함) */
    items: allItems().map((it) => ({
      id: it.id, ko: it.ko, en: it.en, tk: it.tk, key: it.key, cat: it.cat, mk: it.mk,
      al: it.al || null, badge: it.badge || '', unit: it.unit || '', dp: it.dp || 0, src: it.src || '',
    })),
    /* v4.10.5 · 트레이딩룸 🖥️ 모니터 설정 — 내 관심종목(상위 6개 자동) · 앱 전체 종목 검색·해석 */
    watch: (state.watch || []).slice(),
    itemMeta: (id) => { try { return v480ItemMeta(itemById(id)); } catch (_) { return null; } },
    searchItems: (q, limit) => { try { return v480SearchItems(q, limit); } catch (_) { return []; } },
    /* 지금 상세 시트로 보고 있는 종목이면 그 id — "이거 어때" 같은 말을 받아준다 */
    current: () => (sheetOpen && sheetId ? sheetId : ''),
  };
}
/* ── v4.9.0 · 💬 AI 비서 입력칸 안내 문구 · 10초 쿨타임 안내 ────────────
   위젯 본체(v480_widgets.js)는 병렬 작업 파일이라 건드리지 않고, 마운트 직후 DOM 으로 덮어쓴다.
   · placeholder: 특정 종목·지표 예시만 나열하던 문구를 '증시 질문·저녁 추천… 뭐든' 느낌으로 교체
   · 10초 쿨타임: 워커 AI_COOLDOWN(10초)와 같은 간격 — 연타하면 조용히 실패하는 대신
     몇 초 뒤에 다시 물을 수 있는지 토스트로 알려준다. */
const AI_PH_COPY = {
  ko: '증시 질문, 저녁 추천 뭐든 물어보세요',
  en: 'Stock questions, dinner ideas — ask me anything',
  zh: '股市提问、晚餐推荐，什么都可以问',
  ja: '相場の質問も夕食のおすすめも、何でも聞いてください',
};
function applyAiCopy() {
  const inp = document.querySelector('#v480HomeTopSlot .w480-ai .w480-form input');
  if (!inp) return;
  const lang = (window.ML && typeof ML.lang === 'function' && ML.lang()) || 'ko';
  const copy = AI_PH_COPY[lang] || AI_PH_COPY.ko;
  if (inp.getAttribute('placeholder') !== copy) inp.setAttribute('placeholder', copy);
}
const AI_COOL_MS = 10000;
let aiAskAt = 0;
function bindAiCooldown() {
  const wrap = document.querySelector('#v480HomeTopSlot .w480-ai');
  if (!wrap || wrap.dataset.coolBound) return;
  const form = wrap.querySelector('.w480-form');
  const input = form && form.querySelector('input');
  if (!form || !input) return;
  wrap.dataset.coolBound = '1';
  const check = (e, force) => {
    if (!force && !String(input.value || '').trim()) return;
    const left = Math.ceil((AI_COOL_MS - (Date.now() - aiAskAt)) / 1000);
    if (left > 0) {
      if (e && e.preventDefault) e.preventDefault();
      if (e && e.stopPropagation) e.stopPropagation();
      if (e && e.stopImmediatePropagation) e.stopImmediatePropagation();
      toast(homeT('잠시만요! ') + left + homeT('초 뒤에 다시 물어보세요.'));
      return;
    }
    aiAskAt = Date.now();
  };
  form.addEventListener('submit', (e) => check(e, false), true);
  form.addEventListener('click', (e) => { if (e.target && e.target.closest && e.target.closest('button')) check(e, false); }, true);
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') check(e, false); }, true);
  wrap.addEventListener('click', (e) => { if (e.target && e.target.closest && e.target.closest('.w480-chip')) check(e, true); }, true);
}
function mountV480() {
  const M = window.ML_V480;
  if (!M || typeof M.mountIntoSlots !== 'function') return;
  try {
    if (!V480.mounted) {
      V480.handles = M.mountIntoSlots(v480Ctx());
      V480.mounted = true;
    } else {
      if (typeof M.setCtx === 'function') M.setCtx(v480Ctx());
    }
  } catch (e) {
    console.warn('v480 mount fail', e);   // 위젯이 죽어도 앱 본체는 계속 돈다
  }
  try { applyAiCopy(); bindAiCooldown(); } catch (_) {}
}

/* v4.8.16 · 조용한 방문자 집계 — 화면에는 아무것도 표시하지 않고 1회만 알린다 */
function trackVisit() {
  try {
    if (location.protocol === 'file:') return;
    let cid = LS.get('ml.cid.v1', null);
    if (!cid || typeof cid !== 'string') {
      cid = (window.crypto && crypto.randomUUID) ? crypto.randomUUID()
        : 'c-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 12);
      LS.set('ml.cid.v1', cid);
    }
    fetch(CF_PROXY + '/visit', {
      method: 'POST', keepalive: true, mode: 'cors', cache: 'no-store',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ clientId: cid, path: location.pathname + location.search }),
    }).catch(() => {});
  } catch (_) {}
}

/* ══════════════════════════════════════════════════════════════
   v4.9.9n · ❓ 초보자용 도움말 팝오버 — 공용 부품
   ─ 제목 옆 작은 동그라미 ?(.ml-help-btn)를 누르면 화면 아래에서
     3초 이해 카드(#mlHelpPop)가 열린다(① 한 줄 뜻 · ② 오르면/내리면? · ③ 실전 팁).
   ─ 문구는 이 모듈이 4개국어(ko/en/zh/ja)를 직접 골라 그린다.
   ─ 버튼 클릭은 document 캡처 단계에서 받아 카드 접기·행 열기·탭 이동 등 기존 클릭과 겹치지 않는다.
   ══════════════════════════════════════════════════════════════ */
const ML_HELP_UI = {
  "ko": {
    "one": "① 한 줄 뜻",
    "dir": "② 오르면 / 내리면?",
    "tip": "③ 실전 팁",
    "src": "📊 데이터 출처",
    "modelLbl": "모델",
    "realLbl": "실청산",
    "bitgetNote": "Bitget은 응답이 오면 자동으로 합쳐져요",
    "close": "닫기",
    "help": "도움말"
  },
  "en": {
    "one": "① In one line",
    "dir": "② If it rises / falls?",
    "tip": "③ Quick tip",
    "src": "📊 Data source",
    "modelLbl": "Model",
    "realLbl": "Real liqs",
    "bitgetNote": "Bitget joins automatically when its data arrives",
    "close": "Close",
    "help": "Help"
  },
  "zh": {
    "one": "① 一句话意思",
    "dir": "② 上涨 / 下跌时?",
    "tip": "③ 实战提示",
    "src": "📊 数据来源",
    "modelLbl": "模型",
    "realLbl": "实清算",
    "bitgetNote": "Bitget 有响应时会自动合并",
    "close": "关闭",
    "help": "帮助"
  },
  "ja": {
    "one": "① ひとことで",
    "dir": "② 上がる / 下がると?",
    "tip": "③ 実践ヒント",
    "src": "📊 データ出典",
    "modelLbl": "モデル",
    "realLbl": "実清算",
    "bitgetNote": "Bitget は応答があれば自動で合算",
    "close": "閉じる",
    "help": "ヘルプ"
  }
};
const ML_HELP_ITEMS = {
  "fng": {
    "ko": {
      "t": "크립토 공포·탐욕 지수",
      "one": "0~100 숫자로, 코인 시장이 지금 얼마나 무서워하는지(또는 들떠 있는지)를 보여줘요.",
      "dir": "25 이하면 다들 무서워서 파는 중 — 저점 매수를 노리는 사람도 많아요. 75 이상이면 너무 들뜬 상태라 조정에 주의해요.",
      "tip": "예: 12(극단적 공포)면 바닥 근처일 수 있지만, 공포는 한동안 계속될 수 있어요. 한 번에 다 사지 말고 나눠서 사는 게 안전해요."
    },
    "en": {
      "t": "Crypto Fear & Greed Index",
      "one": "A 0–100 number showing how scared (or greedy) the crypto market is right now.",
      "dir": "Under 25 = everyone is scared and selling (many also look to buy the dip). Over 75 = everyone is too excited, so watch for a pullback.",
      "tip": "E.g. 12 (Extreme Fear) can be near a bottom, but fear can last a while. Buying in small steps is safer than buying all at once."
    },
    "zh": {
      "t": "加密恐惧与贪婪指数",
      "one": "用0~100的数字显示加密货币市场现在有多恐慌（或有多狂热）。",
      "dir": "25以下说明大家都在害怕抛售（也有很多人想抄底）。75以上说明太兴奋了，要注意回调。",
      "tip": "例如12（极度恐慌）可能接近底部，但恐慌可能持续一段时间。不要一次全买，分批买入更安全。"
    },
    "ja": {
      "t": "暗号資産の恐怖・強欲指数",
      "one": "0〜100の数字で、暗号資産市場が今どれくらい怖がっているか（または浮かれているか）を表します。",
      "dir": "25以下ならみんな怖がって売っている状態（底値買いを狙う人も多い）。75以上なら浮かれすぎなので調整に注意。",
      "tip": "例：12（極度の恐怖）は底値近くのこともありますが、恐怖はしばらく続くことも。一度に買わず分割買いが安心です。"
    }
  },
  "vix": {
    "ko": {
      "t": "증시 변동성 (VIX)",
      "one": "일명 공포 지수. 미국 주식 시장이 앞으로 얼마나 출렁일지 보여줘요.",
      "dir": "20 이하면 차분한 장세, 30 이상이면 폭락·급등이 잦은 출렁임 주의예요.",
      "tip": "VIX가 갑자기 뛰면 시장이 불안해하고 있다는 신호예요. 주식을 사기 전에 한 번쯤 확인해 보세요."
    },
    "en": {
      "t": "Market Volatility (VIX)",
      "one": "Nicknamed the fear gauge. It shows how much US stocks are expected to swing.",
      "dir": "Below 20 = calm market. Above 30 = expect violent drops and spikes.",
      "tip": "When the VIX jumps suddenly, the market is nervous. It is worth a glance before you buy."
    },
    "zh": {
      "t": "股市波动率 (VIX)",
      "one": "别称“恐慌指数”。显示美国股市接下来会有多剧烈波动。",
      "dir": "20以下市场平静，30以上要小心暴跌、暴涨的剧烈震荡。",
      "tip": "VIX突然飙升说明市场不安。买入股票前不妨先看一眼。"
    },
    "ja": {
      "t": "市場の変動性（VIX）",
      "one": "通称「恐怖指数」。米国株式市場が今後どれくらい荒れそうかを表します。",
      "dir": "20以下なら落ち着いた相場、30以上なら急落・急騰の荒れに注意。",
      "tip": "VIXが急に跳ねたら市場が不安がっているサイン。買う前に一度チェックしましょう。"
    }
  },
  "trend": {
    "ko": {
      "t": "투자자 매매동향",
      "one": "오늘 누가 샀고 누가 팔았는지(개인·외국인·기관)를 한눈에 보여줘요. 숫자는 순매수 금액(산 금액 − 판 금액)이에요.",
      "dir": "보통 외국인·기관이 같이 사면 상승 탄력이 좋고, 개인만 사면 무거울 수 있어요.",
      "tip": "예: 외국인 +8,154 · 기관 −9,434면 외국인이 사고 기관이 판 날이에요. 한쪽만 보고 단정하지 말고 최근 며칠 흐름을 같이 보세요."
    },
    "en": {
      "t": "Investor trading activity",
      "one": "See who bought and who sold today (retail, foreign, institutional). The numbers are net buying (buys minus sells).",
      "dir": "When foreign and institutional investors buy together, the rally usually has more strength; if only retail buys, the market can be heavy.",
      "tip": "E.g. Foreign +8,154 · Institutions −9,434 means foreigners bought and institutions sold. Do not judge by one day; check the last few days too."
    },
    "zh": {
      "t": "投资者买卖动向",
      "one": "一眼看今天是谁在买、谁在卖（个人·外国人·机构）。数字是净买入金额（买入 − 卖出）。",
      "dir": "通常外国人和机构一起买时上涨动力更足；只有个人在买时可能涨得吃力。",
      "tip": "例如外国人 +8,154 · 机构 −9,434，说明外国人买、机构卖。不要只看一天，要结合最近几天的趋势。"
    },
    "ja": {
      "t": "投資家の売買動向",
      "one": "今日誰が買って誰が売ったか（個人・外国人・機関）をひと目で表示。数字は純買い（買い − 売り）の金額です。",
      "dir": "ふつう外国人と機関が一緒に買うと上昇の勢いが強く、個人だけが買うと重くなりがちです。",
      "tip": "例：外国人 +8,154・機関 −9,434 なら外国人買い・機関売り。一日だけで決めず直近数日の流れも見ましょう。"
    }
  },
  "futclose": {
    "ko": {
      "t": "선물 야간/주간 마감",
      "one": "정규장(주간)이 끝난 뒤 밤에도 거래되는 게 야간선물이에요. 주말·새벽엔 가장 마지막 거래인 야간 마감 가격이 최신 기준이 돼요.",
      "dir": "야간 마감 옆의 등락률은 직전 주간 마감 가격과 비교한 거예요. 야간에 오르면 다음 날 주간장이 강하게 출발할 가능성이 있어요(항상 그런 건 아님).",
      "tip": "주말·새벽에 선물 가격이 크게 움직이면 월요일 개장 분위기를 미리 가늠할 수 있어요. 다만 참고용으로만 보세요."
    },
    "en": {
      "t": "Futures night / day close",
      "one": "After the regular (day) session ends, futures keep trading at night — that is \"night futures\". On weekends and pre-dawn, the last trade, the \"night close\", is the freshest reference price.",
      "dir": "The change next to \"Night close\" is compared with the previous \"Day close\". If night futures rise, the next day session may start stronger (not always).",
      "tip": "Big futures moves on weekends or at dawn hint at Monday opening mood, but treat it as a reference only."
    },
    "zh": {
      "t": "期货夜盘/日盘收盘",
      "one": "正规（日盘）结束后，夜间也能交易的就是“夜盘期货”。周末、凌晨时，最后成交的“夜盘收盘价”就是最新基准。",
      "dir": "“夜盘收盘”旁的涨跌幅是与前一“日盘收盘价”比较的。夜盘上涨，次日日盘可能强势开盘（并非总是如此）。",
      "tip": "周末、凌晨期货大幅波动，可以提前感受周一开盘气氛，但仅供参考。"
    },
    "ja": {
      "t": "先物のナイト／デイ終値",
      "one": "通常取引（デイ）が終わった後、夜も取引できるのが「ナイト先物」。週末や明け方は、最後の取引である「ナイト終値」が最新の基準になります。",
      "dir": "「ナイト終値」の横の騰落率は直前の「デイ終値」との比較。夜に上がると翌日のデイが強く始まる可能性があります（必ずではありません）。",
      "tip": "週末や明け方の先物の大きな動きは月曜の始まりの雰囲気を先読みするヒントになりますが、参考程度に。"
    }
  },
  "ovref": {
    "ko": {
      "t": "주말·야간 해외 추정가",
      "one": "주말·밤에 한국 장이 닫혀 있을 때, 24시간 도는 해외 거래소 가격 × 환율로 계산한 추정치예요.",
      "dir": "정규장 공식 시세가 아니에요! 실제 다음 거래일 시가와 다를 수 있으니 참고용으로만 보세요. 등락률 기준은 종가(직전 종가) / 09시(오늘 09시) / 24h(24시간 전) 배지를 확인하세요.",
      "tip": "예: 주말에 삼성전자 추정가가 +2%면 월요일 시초가가 오를 분위기라는 힌트 정도로만 받아들이세요."
    },
    "en": {
      "t": "Weekend / night overseas estimate",
      "one": "When the Korean market is closed on weekends or at night, this is an estimate calculated from 24h overseas exchange prices × the FX rate.",
      "dir": "It is not an official regular-session quote! It can differ from the actual next session open — use it as a reference only. Check the basis badge: Close (previous close) / 09:00 (today 09:00 KST) / 24h (24h ago).",
      "tip": "E.g. if the Samsung Electronics estimate is +2% over the weekend, take it only as a hint that Monday may open higher."
    },
    "zh": {
      "t": "周末·夜间海外推算价",
      "one": "周末或夜间韩国市场休市时，用24小时交易的海外交易所价格×汇率算出的推算价。",
      "dir": "不是正规市场的官方行情！可能与下一个交易日的实际开盘价不同，仅供参考。请注意涨跌幅基准徽章：收盘（前收盘）/ 09点（今日09:00）/ 24h（24小时前）。",
      "tip": "例如周末三星电子推算价+2%，只能当作周一可能高开的参考线索。"
    },
    "ja": {
      "t": "週末・夜間の海外推定価格",
      "one": "週末や夜に韓国市場が閉まっている間、24時間動く海外取引所の価格×為替で計算した推定値です。",
      "dir": "通常取引の公式価格ではありません！次の取引日の実際の始値とは違うこともあるので参考程度に。騰落率の基準バッジ（終値／09時／24h）も確認しましょう。",
      "tip": "例：週末にサムスン電子の推定値が+2%なら、月曜が高く始まるかもしれないというヒント程度に。"
    }
  },
  "heat": {
    "ko": {
      "t": "미장 시총별 섹터 히트맵",
      "one": "미국 주식 대표 종목을 업종별로 모아, 네모 크기(시가총액)와 색(등락률)으로 한눈에 보여줘요.",
      "dir": "네모가 클수록 큰 회사, 빨강은 오름·파랑은 내림(한국식 색)이에요. 무엇이 오르고 내리는지 1초 만에 파악해요.",
      "tip": "오늘 어느 업종(섹터)에 돈이 몰렸는지 볼 수 있어요. 예: 반도체가 온통 빨갛다면 오늘 시장의 관심이 반도체에 쏠렸다는 뜻이에요. 타일을 누르면 상세 차트가 열려요."
    },
    "en": {
      "t": "US market-cap sector heatmap",
      "one": "Major US stocks grouped by sector, sized by market cap and colored by change — at a glance.",
      "dir": "Bigger square = bigger company. Red = up, blue = down (Korean convention). You can tell what is rising and falling in a second.",
      "tip": "See which sector money is flowing into today. E.g. if semiconductors are all red, that is where today focus is. Tap a tile for the chart."
    },
    "zh": {
      "t": "美股按市值板块热力图",
      "one": "把美国代表性股票按行业归类，用方块大小（市值）和颜色（涨跌幅）一眼看清。",
      "dir": "方块越大公司越大；红涨蓝跌（韩国式配色）。一秒就能看出什么在涨、什么在跌。",
      "tip": "可以看出今天资金涌向哪个板块。例如半导体一片红，说明今天市场焦点就在半导体。点方块会打开详细图表。"
    },
    "ja": {
      "t": "米国株の時価総額・セクターヒートマップ",
      "one": "米国の代表的な銘柄を業種ごとにまとめ、四角の大きさ（時価総額）と色（騰落率）で一目で表示します。",
      "dir": "四角が大きいほど大きな会社。赤は上昇、青は下落（韓国式の色）。何が上がって何が下がっているかを一瞬で把握できます。",
      "tip": "今日どの業種に資金が集まっているかが分かります。例：半導体が真っ赤なら今日の注目は半導体。タイルを押すと詳細チャートが開きます。"
    }
  },
  "dram": {
    "ko": {
      "t": "D램 현물가 (DXI)",
      "one": "반도체 메모리(D램·낸드)의 현물 가격을 보여주는 반도체 가격 온도계예요. 기준일(보통 전날) 값이라 실시간이 아니에요.",
      "dir": "D램 가격이 오르면 삼성전자·SK하이닉스의 실적 기대감이 커져요. 반대로 계속 내리면 메모리 경기가 꺾인다는 신호로 볼 수 있어요.",
      "tip": "예: DDR5 16Gb가 ▲2%면 메모리 가격이 오르는 중 — 반도체 주식을 볼 때 같이 확인하면 좋아요. 항목을 누르면 1년 차트가 열려요."
    },
    "en": {
      "t": "DRAM spot price (DXI)",
      "one": "A thermometer for memory chip (DRAM/NAND) spot prices. It is the value for the date shown (usually the previous day), not real-time.",
      "dir": "When DRAM prices rise, expectations for Samsung Electronics and SK hynix earnings grow. If they keep falling, it can signal a cooling memory cycle.",
      "tip": "E.g. DDR5 16Gb ▲2% means memory prices are climbing — useful to check alongside chip stocks. Tap an item for the 1-year chart."
    },
    "zh": {
      "t": "DRAM现货价 (DXI)",
      "one": "显示半导体存储器（DRAM·NAND）现货价格的“半导体价格温度计”。是基准日（通常为前一天）的值，不是实时价。",
      "dir": "DRAM价格上涨，对三星电子、SK海力士的业绩期待就会变大；持续下跌则可能是存储器景气转弱的信号。",
      "tip": "例如DDR5 16Gb ▲2%说明存储器在涨价——看半导体股票时不妨一起看。点项目可打开1年走势图。"
    },
    "ja": {
      "t": "DRAM現物価格 (DXI)",
      "one": "半導体メモリ（DRAM・NAND）の現物価格を表す「半導体価格の温度計」。基準日（ふつうは前日）の値で、リアルタイムではありません。",
      "dir": "DRAM価格が上がると、サムスン電子・SKハイニックスの業績期待が高まります。下がり続けるとメモリ景気の減速サインかも。",
      "tip": "例：DDR5 16Gbが▲2%ならメモリ価格は上昇中。半導体株を見るときに一緒に確認すると便利。項目を押すと1年チャートが開きます。"
    }
  },
  "kimchi": {
    "ko": {
      "t": "김치프리미엄 (김프)",
      "one": "해외보다 한국 코인 가격이 몇 % 비싼지(또는 싼지) 보여줘요. 업비트 원화가 ÷ 환율 ÷ 해외 달러가로 계산해요.",
      "dir": "+면 한국이 더 비싸고 과열 기미, −면 역프리미엄(해외보다 싸게 거래)이에요.",
      "tip": "예: 김프가 +5%면 같은 비트코인이 해외보다 5% 비싸다는 뜻 — 막 따라 사기보다 과열 신호로 봐요."
    },
    "en": {
      "t": "Kimchi premium (KIMP)",
      "one": "How much more (or less) Korean crypto prices are compared with overseas. Calculated as Upbit KRW price ÷ FX rate ÷ global USD price − 1.",
      "dir": "+ means Korea is more expensive (overheated); − is a reverse premium (cheaper than overseas).",
      "tip": "E.g. a +5% premium means the same Bitcoin costs 5% more in Korea — treat it as a sign of overheating rather than chasing it."
    },
    "zh": {
      "t": "泡菜溢价 (KIMP)",
      "one": "显示韩国加密货币价格比海外贵（或便宜）多少%。按 Upbit 韩元价 ÷ 汇率 ÷ 海外美元价 − 1 计算。",
      "dir": "+ 表示韩国更贵，有过热苗头；− 就是“逆溢价”（比海外便宜）。",
      "tip": "例如溢价 +5% 意味着同一枚比特币在韩国贵5%——与其追买，不如当作过热信号。"
    },
    "ja": {
      "t": "キムチプレミアム（キンプ）",
      "one": "韓国の暗号資産価格が海外より何%高い（または安い）かを表します。Upbitウォン価格 ÷ 為替 ÷ 海外ドル価格 − 1 で計算。",
      "dir": "+なら韓国の方が高く過熱気味、−なら「逆プレミアム」（海外より安く取引）です。",
      "tip": "例：プレミアム+5%なら同じビットコインが韓国で5%高いということ。追いかけて買うより過熱サインとして見ましょう。"
    }
  },
  "liqoi": {
    "ko": {
      "t": "OKX 롱숏비율 · OI (미결제약정)",
      "one": "롱숏비율은 상승 베팅(롱)과 하락 베팅(숏)의 비율, OI는 아직 정리되지 않은 총 계약 금액이에요.",
      "dir": "롱숏비율이 높을수록 상승에 베팅한 사람이 많아요. OI가 클수록(늘수록) 터질 때 가격이 크게 움직여요.",
      "tip": "예: 롱숏비율 2.03이면 롱이 숏의 두 배 — 한쪽으로 쏠렸으니 반대 방향 급변에 주의하세요."
    },
    "en": {
      "t": "OKX long/short ratio · OI",
      "one": "\"Long/short ratio\" is up-bets (longs) vs down-bets (shorts). \"OI\" (open interest) is the total value of contracts still open.",
      "dir": "A higher ratio means more people are betting on a rise. Bigger (or growing) OI means prices can move violently when positions unwind.",
      "tip": "E.g. a ratio of 2.03 means longs are twice shorts — when everyone leans one way, watch for sharp moves the other way."
    },
    "zh": {
      "t": "OKX 多空比 · OI（未平仓合约）",
      "one": "“多空比”是做多（看涨）与做空（看跌）的比例；“OI”是尚未平仓的合约总金额。",
      "dir": "多空比越高，看涨的人越多；OI越大（越增加），平仓时价格波动越剧烈。",
      "tip": "例如多空比2.03，做多是做空的两倍——一边倒时要小心反方向的急变。"
    },
    "ja": {
      "t": "OKX ロングショート比・OI（建玉）",
      "one": "「ロングショート比」は上昇ベット（ロング）と下落ベット（ショート）の比率、「OI」はまだ決済されていない契約の総額です。",
      "dir": "比率が高いほど上昇に賭ける人が多い状態。OIが大きい（増える）ほど、崩れるとき価格が大きく動きます。",
      "tip": "例：ロングショート比2.03ならロングがショートの2倍。偏りが大きいときは逆方向の急変に注意しましょう。"
    }
  },
  "bond": {
    "ko": {
      "t": "채권 · 국채 금리",
      "one": "채권은 돈을 빌려주고 이자를 받는 상품이에요. 여기 나오는 %가 그 금리(수익률)예요.",
      "dir": "국채 금리가 오르면 돈 빌리는 비용이 비싸져 주식(특히 기술주)엔 부담이 될 수 있어요. 금리가 내리면 보통 주식에 우호적이에요.",
      "tip": "예: 미국채 10년 금리가 4.98%로 오르면 시장이 금리 부담을 느낀다는 신호로 볼 수 있어요. ▲1.4bp는 어제보다 0.014%포인트 오른 거예요."
    },
    "en": {
      "t": "Bonds · government bond yields",
      "one": "A bond is lending money in exchange for interest. The % shown here is the yield (interest rate).",
      "dir": "When yields rise, borrowing gets more expensive and that can weigh on stocks (especially tech). Falling yields are usually friendly to stocks.",
      "tip": "E.g. the US 10-year at 4.98% can signal the market feels rate pressure. ▲1.4bp means it rose 0.014 percentage points from yesterday."
    },
    "zh": {
      "t": "债券 · 国债收益率",
      "one": "债券是把钱借出去收取利息的产品。这里显示的%就是“利率”（收益率）。",
      "dir": "国债利率上升会让借钱成本变贵，对股票（尤其科技股）可能是负担；利率下降通常对股票友好。",
      "tip": "例如美国10年期利率升到4.98%，可以看作市场感到利率压力的信号。▲1.4bp表示比昨天上升了0.014个百分点。"
    },
    "ja": {
      "t": "債券・国債金利",
      "one": "債券はお金を貸してお金を受け取る商品。ここに出る%がその「金利」（利回り）です。",
      "dir": "国債金利が上がると借りるコストが高くなり、株式（特にテクノロジー株）の重荷になることがあります。下がると通常は株式に追い風です。",
      "tip": "例：米国債10年の金利が4.98%に上がると、市場が金利負担を感じているサインかも。▲1.4bpは昨日より0.014%ポイント上昇という意味です。"
    }
  },
  "liqmap": {
    "ko": {
      "t": "거래소 종합 청산맵",
      "k1": "① 한 줄 뜻",
      "k2": "② 어떻게 읽어요?",
      "k3": "③ 실전 팁",
      "one": "여러 거래소의 무기한 선물 거래대금을 합쳐서 \"청산이 몰릴 자리\"를 추정한 지도예요.",
      "dir": "가격이 밝은 띠(청산 대기 물량)에 닿으면 청산이 터지며 급하게 움직일 수 있어요. 왼쪽은 옛날 물량(지나갔으면 청산됨), 맨 오른쪽은 지금 남은 물량이에요.",
      "tip": "청산이 많이 쌓인 쪽으로 가격이 끌려가는 경우가 많아요. 자세한 그림 설명은 카드의 \"보는 법\"을 눌러 보세요."
    },
    "en": {
      "t": "All-exchange liquidation map",
      "k1": "① In one line",
      "k2": "② How to read it?",
      "k3": "③ Quick tip",
      "one": "A map estimating where liquidations may pile up, built by combining perpetual futures turnover from several exchanges.",
      "dir": "When price touches a bright band (pending liquidation volume), liquidations can fire and price may move sharply. The left band is old volume (already closed if price passed it); the far right band is what is still open now.",
      "tip": "Price often gets pulled toward where liquidations are stacked. For the picture guide, tap \"How to read\" on the card."
    },
    "zh": {
      "t": "交易所综合清算图",
      "k1": "① 一句话意思",
      "k2": "② 怎么看？",
      "k3": "③ 实战提示",
      "one": "把多家交易所的永续合约成交额合并起来，估算“清算会集中在哪里”的地图。",
      "dir": "价格触及亮带（待清算量）时，清算会被触发、价格可能急动。左边的亮带是以前的量（被突破就已清算），最右侧是现在仍剩下的量。",
      "tip": "价格常会被清算堆得多的方向吸引。更详细的图示说明请点卡片上的“怎么看”。"
    },
    "ja": {
      "t": "取引所総合清算マップ",
      "k1": "① ひとことで",
      "k2": "② どう読む？",
      "k3": "③ 実践ヒント",
      "one": "複数取引所の無期限先物の売買代金を合算し、「清算が溜まりそうな場所」を推定したマップです。",
      "dir": "価格が明るい帯（清算待ちの量）に届くと清算が発生し、急に動くことがあります。左の帯は昔の量（抜けていれば清算済み）、一番右の帯が今残っている量です。",
      "tip": "清算が多く積まれた方へ価格が引っ張られることがよくあります。詳しい図の説明はカードの「見方」を押してみてください。"
    }
  }
};
const ML_HELP = { open: '', lastFocus: null, built: false };

/* ══════════════════════════════════════════════════════════════════
   v4.10.2 · ❓ 도움말 확대 — 홈·시장·캘린더·뉴스·설정·개미놀이터·3D 메타버스
   ─ 톤: ① 왜 만들었나요? (따뜻한 의도) ② 쉽게 이해하기 · 쓰는 법 ③ 참고
   ─ 기존 11개 항목에도 '만든 의도' 한 줄을 붙여 같은 결로 읽히게 했다.
   ══════════════════════════════════════════════════════════════════ */
const HELP_WHY = {
  fng: { ko: '지금 코인 시장이 공포인지 탐욕인지 한눈에 느끼시라고 만들었어요.', en: 'So you can feel at a glance whether the crypto market is fearful or greedy.', zh: '让你一眼感受加密市场现在是恐慌还是贪婪。', ja: '暗号資産市場が今怖がりか強欲かをひと目で感じてもらうために作りました。' },
  vix: { ko: '미국 증시가 얼마나 출렁일지 미리 가늠하시라고 만들었어요.', en: 'To help you gauge how much US stocks might swing.', zh: '帮你提前掂量美国股市会波动多大。', ja: '米国株がどれだけ荒れそうかを先に測ってもらうために作りました。' },
  trend: { ko: '오늘 누가 사고 누가 팔았는지 챙겨 보시라고 만들었어요.', en: 'So you can see who bought and who sold today.', zh: '让你看清今天谁在买、谁在卖。', ja: '今日誰が買って誰が売ったかを確認してもらうために作りました。' },
  futclose: { ko: '주말·밤에도 다음 장 분위기를 미리 느끼시라고 만들었어요.', en: 'So you can sense the next session even on weekends and at night.', zh: '周末和夜里也能提前感受下一场的气氛。', ja: '週末や夜でも次の相場の雰囲気を先に感じてもらうために作りました。' },
  ovref: { ko: '주말·야간에도 다음 장이 궁금하실 때 흐름을 미리 보시라고 만들었어요!', en: 'For peeking at the next session on weekends and nights when the KR market is closed!', zh: '周末、夜间韩国休市时，也能提前看看下一场的走势！', ja: '週末や夜間に韓国市場が閉まっていても次の流れを先に見てもらうために作りました！' },
  heat: { ko: '미국 빅테크·반도체가 어디로 쏠렸는지 한 장으로 보시라고 만들었어요.', en: 'So you can see in one picture where US big tech and chips are moving.', zh: '让你一张图看清美国科技和半导体资金流向。', ja: '米国のビッグテックや半導体がどこへ動いたかを一枚で見てもらうために作りました。' },
  dram: { ko: 'D램 가격 흐름이 반도체 주식에 어떤 바람인지 느끼시라고 만들었어요.', en: 'To feel which way D램 price trends are blowing for chip stocks.', zh: '让你感受D램价格走势对半导体股票是什么风向。', ja: 'D램価格の流れが半導体株にどんな風かを感じてもらうために作りました。' },
  kimchi: { ko: '국내 코인 가격이 해외보다 얼마나 비싼지 알려 드리려고 만들었어요.', en: 'To show how much higher Korean coin prices are than overseas.', zh: '告诉你韩国币价比海外贵多少。', ja: '韓国のコイン価格が海外よりどれだけ高いかをお知らせするために作りました。' },
  liqoi: { ko: '코인 선물 시장에 돈이 얼마나 쌓였는지 보시라고 만들었어요.', en: 'To show how much money is stacked in coin futures markets.', zh: '让你看到币圈合约市场堆积了多少资金。', ja: 'コイン先物市場にどれだけお金が積まれているかを見てもらうために作りました。' },
  bond: { ko: '금리가 오르내리는 게 주식에 어떤 신호인지 알려 드리려고 만들었어요.', en: 'To show what rising and falling yields signal for stocks.', zh: '告诉你利率涨跌对股市是什幺信号。', ja: '金利の上下が株式にどんなサインかを知らせるために作りました。' },
  liqmap: { ko: '선물에서 청산이 몰릴 자리를 미리 그려 보시라고 만들었어요.', en: 'To map where liquidations may pile up in futures in advance.', zh: '提前画出合约清算可能集中的位置。', ja: '先物で清算が溜まりそうな場所をあらかじめ描いてもらうために作りました。' },
};
const HELP_UI2 = {
  ko: { k1: '① 왜 만들었나요?', k2: '② 쉽게 이해하기 · 쓰는 법', k3: '③ 참고' },
  en: { k1: '① Why we made it', k2: '② In plain words · how to use', k3: '③ Note' },
  zh: { k1: '① 为什么做这个？', k2: '② 轻松理解 · 怎么用', k3: '③ 参考' },
  ja: { k1: '① なぜ作った？', k2: '② かんたん理解・使い方', k3: '③ 参考' },
};
function helpItem(t, why, how, note) {
  return {
    ko: { t: t[0], k1: HELP_UI2.ko.k1, k2: HELP_UI2.ko.k2, k3: HELP_UI2.ko.k3, one: why[0], dir: how[0], tip: note[0] },
    en: { t: t[1], k1: HELP_UI2.en.k1, k2: HELP_UI2.en.k2, k3: HELP_UI2.en.k3, one: why[1], dir: how[1], tip: note[1] },
    zh: { t: t[2], k1: HELP_UI2.zh.k1, k2: HELP_UI2.zh.k2, k3: HELP_UI2.zh.k3, one: why[2], dir: how[2], tip: note[2] },
    ja: { t: t[3], k1: HELP_UI2.ja.k1, k2: HELP_UI2.ja.k2, k3: HELP_UI2.ja.k3, one: why[3], dir: how[3], tip: note[3] },
  };
}
const ML_HELP_ITEMS_V4102 = {
  homeMkt: helpItem(
    ['글로벌 마켓', 'Global markets', '全球市场', 'グローバル市場'],
    ['아침에 눈 뜨자마자 세계 시장 분위기를 한눈에 보시라고 홈 맨 위에 모아 뒀어요!', 'We put world markets at the top of Home so you can see the mood right when you wake up!', '把世界市场放在首页最上方，一睁眼就能看清全球气氛！', '朝起きた瞬間に世界の相場感をひと目で見てもらうため、ホームの一番上に集めました！'],
    ['코스피·나스닥·환율·금·비트코인처럼 많이 보는 대표 종목을 카드로 보여줘요. 카드를 누르면 상세 차트가 열려요.', 'Shows the most-watched symbols — KOSPI, Nasdaq, FX, gold, Bitcoin — as cards. Tap one to open its chart.', '用卡片展示大家最常看的代表性标的——韩国综指、纳斯达克、汇率、黄金、比特币。点卡片即可打开详细图表。', 'コスピ・ナスダック・為替・金・ビットコインなど、よく見る代表銘柄をカードで表示。タップで詳細チャートが開きます。'],
    ['색은 상승·하락을 뜻해요(설정에서 빨강/초록을 바꿀 수 있어요). 시세는 참고용이에요.', 'Colors mean up or down (you can swap red/green in Settings). Quotes are for reference only.', '颜色代表涨跌（可在设置里切换红/绿）。行情仅供参考。', '色は上昇・下落の意味です（設定で赤/緑を入れ替え可能）。相場は参考用です。']),
  homeWatch: helpItem(
    ['내 관심종목', 'My watchlist', '我的自选', 'お気に入り'],
    ['자주 들여다보는 종목만 모아 빠르게 확인하시라고 만들었어요.', 'So you can quickly check only the stocks you follow often.', '只收集你常看的标的，方便快速确认。', 'よく見る銘柄だけを集めて素早く確認してもらうために作りました。'],
    ['검색에서 종목을 찾아 ☆를 누르면 여기에 담겨요. 순서는 ⇅ 순서 편집으로 바꿀 수 있어요.', 'Search a symbol and tap ☆ to add it here. Reorder them with ⇅ Edit order.', '在搜索里找到标的点☆就会加到这里。可用⇅顺序编辑调整顺序。', '検索で銘柄を見つけて☆を押すとここに追加。順番は⇅順序編集で変えられます。'],
    ['관심종목은 이 기기에만 저장돼요.', 'Your watchlist is saved only on this device.', '自选只保存在本设备上。', 'お気に入りはこの端末にだけ保存されます。']),
  homeCal: helpItem(
    ['오늘 주요 일정', 'Today’s key events', '今日主要日程', '今日の主な予定'],
    ['오늘 어떤 경제 발표가 시장을 흔들지 미리 챙기시라고 홈에 넣었어요.', 'So you can see in advance which economic releases might move the market today.', '让你提前知道今天哪些经济数据会搅动市场。', '今日どんな経済発表が相場を動かしそうかを先に確認してもらうためホームに置きました。'],
    ['중요한(★) 일정부터 3개를 보여줘요. 누르면 그 일정의 설명 모달이 열리고, 캘린더 › 로 전체를 볼 수 있어요.', 'Shows the top 3 events, most important (★) first. Tap one for details, or Cartridge/Calendar › for all.', '优先显示最重要的(★)3个日程。点开可看说明，点日历›可看全部。', '重要な(★)予定から3件表示。タップで説明が開き、カレンダー›で全体を見られます。'],
    ['발표 시각은 한국시간(KST) 기준이에요.', 'Times are in Korea Standard Time (KST).', '发布时间为韩国时间(KST)。', '発表時刻は韓国時間(KST)基準です。']),
  homeNews: helpItem(
    ['실시간 속보', 'Live headlines', '实时快讯', 'リアルタイム速報'],
    ['중요한 뉴스가 터졌을 때 가장 먼저 보시라고 홈에 속보만 모았어요.', 'We gathered only breaking headlines on Home so you see big news first.', '把快讯集中放在首页，重要新闻一出来你最先看到。', '大事なニュースが飛び込んだとき真っ先に見てもらうため、速報だけをホームに集めました。'],
    ['진짜 속보(⚡)가 있으면 속보를 먼저, 없으면 최신 뉴스 3건을 보여줘요. 누르면 기사 모달이 열려요.', 'Shows breaking news (⚡) first; otherwise the latest 3 stories. Tap to open the article.', '有真正快讯(⚡)时优先显示，否则显示最新3条。点击打开文章。', '本物の速報(⚡)があれば先に、なければ最新3件を表示。タップで記事が開きます。'],
    ['뉴스 제목·요약은 언론사 원문 기준이에요.', 'Titles and summaries come from the original outlets.', '标题和摘要以媒体原文为准。', '見出し・要約は報道元の原文基準です。']),
  aiBrief: helpItem(
    ['AI 증시 비서', 'AI market assistant', 'AI股市助手', 'AI相場アシスタント'],
    ['어려운 증시 질문도 편하게 물어보시라고 만든 말벗이에요. 오늘 시황·종목 고민 뭐든 물어보세요!', 'A buddy so you can ask market questions comfortably — today’s mood, any stock, anything!', '让你轻松问股市问题的伙伴——今天行情、个股疑惑都可以问！', '難しい相場の質問も気軽に聞いてもらうための話し相手です。今日の相場でも銘柄の悩みでも何でもどうぞ！'],
    ['아래 입력칸에 궁금한 걸 적거나 추천 질문 칩을 누르면 돼요. 앱에 있는 전 종목을 알고 있어요.', 'Type in the box below or tap a suggested chip. It knows every symbol in the app.', '在下方输入框写问题，或点推荐问题标签。它了解应用里的全部标的。', '下の入力欄に質問を書くか、おすすめチップを押してください。アプリ内の全銘柄を把握しています。'],
    ['AI 답변은 참고용이에요. 투자 결정과 책임은 본인에게 있어요. 연속 질문은 10초 쉬어야 해요.', 'AI answers are for reference only. Investment decisions are yours. Please wait 10 seconds between questions.', 'AI回答仅供参考，投资决定与责任在你。连续提问需间隔10秒。', 'AIの回答は参考用です。投資判断と責任はご自身にあります。連続質問は10秒おきに。']),
  hotRank: helpItem(
    ['실시간 핫 랭킹', 'Hot ranking', '实时热门排行', 'リアルタイム人気ランキング'],
    ['지금 돈이 몰리는 종목이 어디인지 빠르게 보시라고 만들었어요.', 'So you can quickly see where money is crowding right now.', '让你快速看到资金正涌向哪些标的。', '今お金が集まっている銘柄を素早く見てもらうために作りました。'],
    ['거래대금 순 / 상승률 순으로 볼 수 있고, 더보기로 100위까지 펼쳐요.', 'Switch between turnover and gainers, and tap More for the top 100.', '可看成交额榜/涨幅榜，点更多可展开到100名。', '売買代金順／上昇率順で見られ、もっと見るで100位まで開きます。'],
    ['순위는 안정적인 운영과 무료 서비스를 위해 약 15초마다 네이버 금융·한국투자(KIS) 자료에서 조용히 새로 고쳐져요.', 'To keep the service stable and free, the ranking quietly refreshes about every 15 seconds from Naver Finance and KIS data.', '为了让服务稳定且免费，排行大约每15秒从Naver金融与韩国投资(KIS)资料静默刷新一次。', '安定した運営と無料サービスを守るため、ランキングは約15秒ごとにNaver金融・韓国投資(KIS)のデータから静かに更新されます。']),
  hangangTemp: helpItem(
    ['실시간 한강 수온', 'Han River water temperature', '汉江实时水温', '漢江のリアルタイム水温'],
    ['더위·추위를 몸으로 느끼시라고 한강 수온을 시세처럼 보여 드려요.', 'We show the Han River’s water temperature like a quote, so you can feel the weather.', '把汉江水温像行情一样显示，让你感受冷热。', '暑さ・寒さを肌で感じてもらうため、漢江の水温を相場のように表示しています。'],
    ['측정소 이름과 수온(℃)을 보여줘요. 이상하게 튀면 새로고침(↻)을 눌러 보세요.', 'Shows the station name and water temperature (℃). If it looks off, tap refresh (↻).', '显示观测站名称和水温(℃)。若数值异常可点刷新(↻)。', '観測所名と水温(℃)を表示。おかしければ更新(↻)を押してみてください。'],
    ['공개 수온 자료 기준의 참고 정보예요.', 'Reference info based on public water temperature data.', '基于公开水温资料的参考信息。', '公開水温データに基づく参考情報です。']),
  tabIdx: helpItem(
    ['지수', 'Indices', '指数', '指数'],
    ['한국과 미국 시장이 지금 어디쯤인지 나란히 비교하시라고 만들었어요.', 'So you can compare where Korean and US markets stand side by side.', '让你并排比较韩美市场现在的位置。', '韓国と米国の市場が今どのあたりかを並べて比べてもらうために作りました。'],
    ['코스피·코스닥은 한국 정규장(09:00~15:30), 나스닥·S&P500은 미국 시간(밤)에 움직여요. 미국 지수의 등락은 한국 밤사이 결과가 아침에 보여요.', 'KOSPI/KOSDAQ move during the Korean session (09:00–15:30); Nasdaq/S&P 500 move during US hours (our night). US moves show up the next morning.', '韩国综指·科斯达克在韩国盘(09:00~15:30)波动，纳斯达克·标普500在美国时段(我们夜里)波动，第二天早上能看到隔夜结果。', 'コスピ・コスダックは韓国の取引時間(09:00〜15:30)、ナスダック・S&P500は米国時間(日本の夜)に動きます。米国の動きは翌朝に反映されます。'],
    ['지수는 시장 전체의 분위기예요. 개별 종목 시세와 다를 수 있어요.', 'An index shows the overall market mood and may differ from individual stocks.', '指数反映整体市场气氛，可能与个股行情不同。', '指数は市場全体の雰囲気です。個別銘柄の相場とは異なることがあります。']),
  tabStk: helpItem(
    ['주식', 'Stocks', '股票', '株式'],
    ['국내 주식부터 미국 주식, 주말 해외 추정가까지 한 곳에서 보시라고 만들었어요.', 'So you can see Korean stocks, US stocks and weekend estimates all in one place.', '让你在一处看韩国股票、美国股票和周末海外估值。', '韓国株から米国株、週末の海外推定値まで一か所で見てもらうために作りました。'],
    ['上方 국장/미장을 고르고 시총순·거래대금·상승률로 정렬해요. 국내는 정규장 뒤 넥스트레이드(애프터마켓)까지, 미국은 프리/애프터/정규장을 표시해요. 주말·야간에는 카드의 종가/09시/24h 기준 배지를 확인해요.', 'Pick KR/US, sort by market cap, turnover or gainers. KR includes the NXT after-market; US shows pre/after/regular. On weekends check the close/09:00/24h basis badge.', '先选韩国/美国，再按市值、成交额、涨幅排序。韩国含盘后Nextrade，美国显示盘前/盘后/正规盘。周末夜间请看收盘/09时/24h基准标签。', '韓国/米国を選び、時価総額・売買代金・上昇率で並べ替え。韓国はNXTアフターマーケット、米国はプレ/アフター/通常取引を表示。週末・夜間は終値/09時/24hの基準バッジを確認しましょう。'],
    ['주말·야간 해외 추정가는 공식 시세가 아닌 참고가예요.', 'Weekend/overnight overseas estimates are references, not official quotes.', '周末夜间海外估值为参考价，不是官方行情。', '週末・夜間の海外推定値は公式相場ではなく参考値です。']),
  tabCoin: helpItem(
    ['암호화폐', 'Crypto', '加密货币', '暗号資産'],
    ['코인을 업비트 기준으로 한눈에 보고, 선물에서 청산이 몰릴 자리까지 챙기시라고 만들었어요.', 'So you can see coins based on Upbit and also spot where futures liquidations may pile up.', '让你按Upbit基准看币，还能看到合约清算可能集中的位置。', 'コインをUpbit基準でひと目で見て、先物で清算が溜まりそうな場所も確認してもらうために作りました。'],
    ['목록은 거래대금 순이에요. 위쪽 청산맵은 레버리지 추정 청산 구간과 1h·4h·24h 실청산 요약을 보여줘요. 종목을 누르면 차트와 상세 정보가 열려요. 카드 아래 작은 줄은 OKX 현물 USDT 시세이고, 상세의 [KRW | USDT] 탭으로 차트를 테더 기준으로 바꿀 수 있어요.', 'The list is sorted by turnover. The liquidation map above shows estimated leverage liquidation bands and 1h/4h/24h real-liquidation summaries. Tap a coin for chart and details. The small line under each card is the OKX spot USDT price, and the [KRW | USDT] tabs in the detail switch the chart to Tether terms.', '列表按成交额排序。上方清算图显示杠杆估算清算区间和1h·4h·24h实清算摘要。点币种可看图表和详情。卡片下方的小字是OKX现货USDT行情，详情里的[KRW | USDT]标签可将图表切到泰达计价。', '一覧は売買代金順。上の清算マップはレバレッジ推定清算帯と1h・4h・24hの実清算要約を表示。銘柄をタップするとチャートと詳細が開きます。カード下の小さな行はOKX現物USDT相場で、詳細の[KRW | USDT]タブでチャートをテザー建てに切替できます。'],
    ['청산 구간은 추정 모델이에요. 원화 가격은 업비트, USDT 가격은 OKX 현물 기준이에요.', 'Liquidation bands are model estimates. KRW prices are from Upbit; USDT prices are from OKX spot.', '清算区间为估算模型。韩元价格以Upbit为准，USDT价格以OKX现货为准。', '清算帯は推定モデルです。ウォン価格はUpbit、USDT価格はOKX現物基準です。']),
  tabFx: helpItem(
    ['환율', 'Exchange rates', '汇率', '為替'],
    ['해외여행·달러 투자·수출 기업까지 환율이 왜 중요할까를 쉽게 보시라고 만들었어요.', 'So you can easily see why FX matters — travel, dollar investing, exporters.', '让你轻松理解汇率为何重要——旅行、美元投资、出口企业。', '海外旅行・ドル投資・輸出企業まで為替がなぜ大事かをかんたんに見てもらうために作りました。'],
    ['원/달러(USD/KRW)는 1달러가 몇 원인지예요. 달러 인덱스(DXY)는 달러가 주요 통화 대비 강한지 약한지를 보여줘요.', 'USD/KRW is how many won one dollar costs. The dollar index (DXY) shows whether the dollar is strong or weak against major currencies.', '韩元/美元(USD/KRW)是1美元值多少韩元。美元指数(DXY)显示美元对主要货币的强弱。', 'ウォン/ドル(USD/KRW)は1ドルが何ウォンか。ドル指数(DXY)はドルが主要通貨に対して強いか弱いかを示します。'],
    ['환율은 밤에도 움직여요. 시세는 참고용이에요.', 'FX moves overnight too. Quotes are for reference only.', '汇率夜间也会波动。行情仅供参考。', '為替は夜も動きます。相場は参考用です。']),
  tabEtf: helpItem(
    ['국내 ETF', 'Domestic ETFs', '国内ETF', '国内ETF'],
    ['여러 종목을 한 바구니로 담고 싶으실 때 어떤 ETF가 있는지 쉽게 찾으시라고 만들었어요.', 'So you can easily find which ETF to use when you want a basket of stocks.', '想一篮子买入多只股票时，方便你找到有哪些ETF。', '複数銘柄をバスケットで持ちたいときに、どのETFがあるか探しやすくするために作りました。'],
    ['레버리지는 하루 등락을 2배 추종(위험도 2배), 인버스는 지수가 내리면 오르는 ETF예요. 배당 ETF는 배당을 꾸준히 나눠줘요. NAV·3개월 수익률·거래대금·시총을 같이 봐요.', 'Leveraged follows daily moves 2x (double the risk), inverse rises when the index falls, and dividend ETFs pay steady payouts. Check NAV, 3-month return, turnover and market cap.', '杠杆ETF追踪单日涨跌2倍(风险也2倍)，反向ETF在指数下跌时上涨，红利ETF持续分红。请一起看NAV、3个月收益率、成交额和市值。', 'レバレッジは1日の変動を2倍追従（リスクも2倍）、インバースは指数下落で上がるETF、配当ETFは配当をしっかり配ります。NAV・3か月リターン・売買代金・時価総額も確認しましょう。'],
    ['레버리지·인버스는 변동성이 커요. 시세·NAV는 네이버 금융 기준이에요.', 'Leveraged/inverse can swing hard. Quotes/NAV are from Naver Finance.', '杠杆·反向波动较大。行情·NAV以Naver金融为准。', 'レバレッジ・インバースは変動が大きいです。相場・NAVはNaver金融基準です。']),
  tabSemi: helpItem(
    ['반도체', 'Semiconductors', '半导体', '半導体'],
    ['반도체가 시장을 움직이는 걸 자주 보실 것 같아 D램 현물가까지 같이 챙겨 드려요.', 'Semiconductors move the market often, so we also bring D램 spot prices into view.', '半导体常左右市场，所以我们也把D램现货价一起整理给你。', '半導体が相場を動かすことが多いので、D램スポット価格も一緒にチェックできるようにしました。'],
    ['필라델피아 반도체 지수(SOX)는 미국 반도체 대표 지수예요. D램 현물가가 오르면 메모리 회사(삼성전자·SK하이닉스·마이크론) 실적 기대가 커질 수 있어요.', 'The PHLX Semiconductor index (SOX) is the US chip benchmark. Rising D램 spot prices can raise hopes for memory makers (Samsung, SK hynix, Micron).', '费城半导体指数(SOX)是美国半导体代表指数。D램现货价上涨，市场对存储公司(三星、SK海力士、美光)业绩的期待可能变大。', 'フィラデルフィア半導体指数(SOX)は米国半導体の代表指数。D램スポット価格が上がるとメモリ企業(サムスン・SKハイニックス・マイクロン)の業績期待が高まることがあります。'],
    ['현물가·지수는 참고용이에요. 바로 다음 날 주가로 이어지지 않을 수 있어요.', 'Spot prices and indices are references and may not show up in next-day stock moves.', '现货价与指数仅供参考，未必直接反映到次日股价。', 'スポット価格や指数は参考用で、翌日の株価にすぐ結びつくとは限りません。']),
  tabRaw: helpItem(
    ['원자재', 'Commodities', '大宗商品', '商品'],
    ['금·은·유가·구리가 세상을 어떻게 움직이는지 쉽게 보시라고 만들었어요.', 'To easily see how gold, silver, oil and copper move the world.', '让你轻松看懂黄金、白银、油价、铜如何影响世界。', '金・銀・原油・銅が世界をどう動かすか、かんたんに見てもらうために作りました。'],
    ['금은 안전자산, 유가(WTI)는 경기와 물가, 구리는 제조업 경기 바로미터로 자주 불려요. 가격 변동이 관련 종목에 영향을 줄 수 있어요.', 'Gold is a safe haven, oil (WTI) tracks growth and inflation, and copper is a manufacturing gauge. Moves can affect related stocks.', '黄金常被称为避险资产，油价(WTI)与景气和物价相关，铜是制造业的晴雨表。价格波动可能影响相关个股。', '金は安全資産、原油(WTI)は景気と物価、銅は製造業のバロメーターと呼ばれます。価格変動が関連銘柄に影響することがあります。'],
    ['선물 가격은 만기·환율에 따라 달라요. 참고용이에요.', 'Futures prices vary with expiry and FX. For reference only.', '期货价格随到期和汇率变化，仅供参考。', '先物価格は限月・為替で変わります。参考用です。']),
  calendar: helpItem(
    ['증시 캘린더', 'Market calendar', '股市日历', '相場カレンダー'],
    ['언제 어떤 경제 발표가 있는지 미리 알고 시장을 대비하시라고 만들었어요.', 'So you know in advance when key releases land and can prepare.', '让你提前知道何时有哪些经济数据，做好市场准备。', 'いつどんな経済発表があるかを先に知って相場に備えてもらうために作りました。'],
    ['중요도(★)가 높을수록 시장이 크게 흔들릴 수 있어요. 이전·예상·실제 숫자를 비교해요 — 실제가 예상보다 크면 보통 그 나라 통화·금리에 영향이 가요. 휴장·배당락·만기 배지도 표시돼요.', 'More stars (★) = bigger potential market moves. Compare previous, forecast and actual — if actual beats forecast it usually moves that country’s currency and yields. Holiday, ex-dividend and expiry badges are shown too.', '★越多，市场波动可能越大。比较前值·预期·实际——实际高于预期通常会影响该国货币和利率。还会显示休市、除息、到期标签。', '★が多いほど相場が大きく動く可能性があります。前回・予想・実際を比べましょう — 実際が予想を上回ると通常はその国の通貨・金利に影響します。休場・配当落ち・限月バッジも表示されます。'],
    ['발표 시각은 한국시간(KST) 기준이에요. 일정은 참고용이에요.', 'Times are KST. Schedules are for reference only.', '发布时间为韩国时间(KST)。日程仅供参考。', '発表時刻は韓国時間(KST)基準です。予定は参考用です。']),
  news: helpItem(
    ['실시간 뉴스', 'Live news', '实时新闻', 'リアルタイムニュース'],
    ['국내·해외·코인 소식을 한 곳에서 빠르게 훑어보시라고 만들었어요.', 'To quickly skim Korean, global and crypto news in one place.', '让你在一处快速浏览韩国、海外、币圈消息。', '国内・海外・コインのニュースを一か所ですばやく流し読みしてもらうために作りました。'],
    ['속보·국내·해외·코인으로 걸러 보고, 🔥 핫뉴스 TOP 10으로 지금 많이 보는 뉴스만 모아 볼 수 있어요. 기사를 누르면 요약과 함께 원문으로 이동해요.', 'Filter by breaking, Korean, global or crypto, and check 🔥 Hot TOP 10 for the most-read stories. Tap an article for a summary and the original link.', '可按快讯、国内、海外、币圈筛选，还能用🔥热门TOP10只看当前看的人多的新闻。点文章可看摘要并跳转原文。', '速報・国内・海外・コインで絞り込み、🔥ホットニュースTOP10で今よく読まれる記事だけ見られます。タップで要約と原文へ移動します。'],
    ['해외 기사 제목은 자동 번역이 섞여요. 정확한 내용은 원문을 확인해 주세요.', 'Foreign headlines may be auto-translated — check the original for accuracy.', '海外标题可能含自动翻译，准确内容请看原文。', '海外記事の見出しは自動翻訳が混じります。正確な内容は原文で確認してください。']),
  setLang: helpItem(
    ['언어 설정', 'Language', '语言设置', '言語設定'],
    ['한국어가 편하신 날도, 외국어로 보고 싶은 날도 있어서 4개 언어를 넣어 뒀어요.', 'Some days Korean feels right, some days another language — so we support four languages.', '有时看韩语舒服，有时想看外语，所以我们提供四种语言。', '韓国語がいい日も外国語で見たい日もあるので、4言語を用意しました。'],
    ['한국어·English·中文·日本語 중에 고르면 화면 전체가 바로 바뀌어요. 위쪽 🌐 버튼에서도 바꿀 수 있어요.', 'Pick 한국어, English, 中文 or 日本語 and the whole screen switches. You can also use the 🌐 button at the top.', '选择한국어、English、中文、日本語后整屏立即切换。也可用顶部🌐按钮切换。', '한국어・English・中文・日本語を選ぶと画面全体がすぐ切り替わります。上部の🌐ボタンからも変えられます。'],
    ['설정은 이 기기에 저장돼요.', 'The choice is saved on this device.', '设置保存在本设备上。', '設定はこの端末に保存されます。']),
  setAlert: helpItem(
    ['알림 설정', 'Alert settings', '提醒设置', '通知設定'],
    ['주식을 다 보지 못하는 순간에도 중요한 움직임을 놓치지 않으시라고 만들었어요.', 'So you don\'t miss important moves even when you\'re not watching the screen.', '让你没看盘时也不错过重要波动。', '画面を見られないときも大事な動きを逃さないように作りました。'],
    ['가격 알림·지표·장 마감 브리핑 중 받고 싶은 것만 켜고 꺼요. 처음엔 브라우저 알림 권한을 허용해 주셔야 해요.', 'Turn on only the price alerts, indicators and close briefings you want. You need to allow browser notifications first.', '价格提醒、指标、收盘简报只开你想要的。初次需要允许浏览器通知权限。', '価格通知・指標・取引終了ブリーフィングから受け取りたいものだけをオンにします。最初はブラウザの通知許可が必要です。'],
    ['알림 권한은 이 기기에서만 쓰고, 언제든 설정에서 끌 수 있어요.', 'Notification permission applies to this device only and can be turned off anytime in Settings.', '通知权限只在本设备使用，可随时在设置里关闭。', '通知権限はこの端末だけで使われ、設定からいつでもオフにできます。']),
  setRefresh: helpItem(
    ['자동 갱신', 'Auto refresh', '自动刷新', '自動更新'],
    ['시세를 내 속도와 배터리에 맞게 보시라고 [자동 | 수동] 두 버튼만 두었어요.', 'Just two buttons — Auto or Manual — so quotes fit your pace and battery.', '只留[自动 | 手动]两个按钮，让行情刷新符合你的节奏和电量。', '相場を自分のペースと電池に合わせてもらえるよう、[自動｜手動]の2ボタンだけにしました。'],
    ['자동은 주식·선물·지수 5초마다, 코인은 업비트·OKX WebSocket 실시간(0.1초), 해외 추정가는 OKX WebSocket 실시간으로 갱신돼요. 수동은 오른쪽 위 새로고침(↻) 버튼을 누를 때만 갱신되고, 자동 폴링도 WebSocket도 멈춰요.', 'Auto refreshes stocks, futures and indices every 5 seconds, coins live over Upbit·OKX WebSocket (0.1s) and overseas estimates over OKX WebSocket. Manual refreshes only when you tap ↻ at the top right, and stops both polling and WebSocket.', '自动模式：股票·期货·指数每5秒，币种通过Upbit·OKX WebSocket实时（0.1秒），海外估值通过OKX WebSocket实时更新。手动模式：只有按右上角刷新(↻)才更新，自动轮询和WebSocket都会停止。', '自動は株式・先物・指数を5秒ごと、コインはUpbit・OKX WebSocketでリアルタイム(0.1秒)、海外推定値はOKX WebSocketでリアルタイム更新。手動は右上の更新(↻)を押したときだけ更新され、自動ポーリングもWebSocketも止まります。'],
    ['화면을 벗어나거나 휴장이면 자동 갱신을 잠시 멈춰 배터리와 통신을 아껴요.', 'Leaving the screen or a closed market pauses auto-refresh to save battery and data.', '离开画面或休市时自动刷新会暂停，省电又省流量。', '画面を離れたときや休場のときは自動更新を一時停止して電池と通信を節約します。']),
  setData: helpItem(
    ['데이터 출처', 'Data sources', '数据来源', 'データ出典'],
    ['숫자를 믿고 보셔도 되게, 어디서 온 값인지 투명하게 적어 두었어요.', 'So you can trust the numbers, we list transparently where each value comes from.', '为了让你放心相信数字，我们透明地写明了数据出处。', '数字を信じて見てもらえるよう、どこから来た値かを透明に書いておきました。'],
    ['국내는 네이버 금융(한국거래소), 해외는 CNBC 5초 폴링, 코인 원화는 업비트 WebSocket, 코인 USDT·해외 추정가는 OKX WebSocket 실시간, 경제 일정은 연준·BLS·한국은행 기준이에요.', 'Korea uses Naver Finance (KRX), overseas runs on CNBC 5-second polling, KRW coins stream over Upbit WebSocket, coin USDT and overseas estimates over OKX WebSocket, and economic events follow the Fed, BLS and BOK.', '国内用Naver金融(韩国交易所)，海外用CNBC 5秒轮询，韩元币价通过Upbit WebSocket实时，币种USDT与海外估值通过OKX WebSocket实时，经济日程依据美联储、BLS、韩国银行。', '国内はNaver金融(韓国取引所)、海外はCNBC 5秒ポーリング、コインのウォンはUpbit WebSocket、コインUSDTと海外推定値はOKX WebSocketでリアルタイム、経済日程はFRB・BLS・韓国銀行基準です。'],
    ['시세는 참고용이에요. 투자 판단과 책임은 본인에게 있어요.', 'Quotes are for reference only. Investment decisions and responsibility are yours.', '行情仅供参考，投资判断与责任在你自己。', '相場は参考用です。投資判断と責任はご自身にあります。']),
  setDisplay: helpItem(
    ['표시 설정', 'Display settings', '显示设置', '表示設定'],
    ['보기 편한 색과 글씨 크기로 보시라고 설정을 열어 뒀어요.', 'We opened display options so you can use colors and text size that feel right.', '开放显示设置，让你用顺眼的颜色和字号。', '見やすい色と文字の大きさで見てもらうため、表示設定を用意しました。'],
    ['등락 색상(한국식 빨강↑ / 글로벌 초록↑), 다크·라이트 테마, 글씨 크기 4단을 고를 수 있어요.', 'Choose up/down colors (Korean red↑ / global green↑), dark or light theme, and four text sizes.', '可选涨跌颜色(韩式红↑/国际绿↑)、深色·浅色主题、4档字号。', '騰落カラー（韓国式赤↑／グローバル緑↑）、ダーク・ライトテーマ、文字サイズ4段を選べます。'],
    ['바뀐 설정은 이 기기에만 저장돼요.', 'Changes are saved on this device only.', '改动只保存在本设备上。', '変更はこの端末にのみ保存されます。']),
  noticeHelp: helpItem(
    ['공지사항 · 패치노트', 'Notice · Patch notes', '公告 · 更新日志', 'お知らせ · パッチノート'],
    ['마켓라이브가 어떻게 좋아지고 있는지 한눈에 보시라고 만들었어요.', 'So you can see at a glance how MarketLive keeps getting better.', '让你一眼看到MarketLive的改进历程。', 'MarketLiveがどう良くなってきたかをひと目で見てもらうために作りました。'],
    ['실제 버전 순서대로 최신 업데이트를 타임라인으로 보여줘요. 새 소식이 있으면 헤더 📢 에 빨간 NEW 점이 떠요. 한 번 열어 보면 점이 사라져요.', 'Shows real updates newest first on a timeline. A red NEW dot appears on 📢 when there is news; it clears once you open it.', '按真实版本倒序以时间线显示最新更新。有新消息时顶部📢会出现红色NEW点，看一次就消失。', '実際のバージョン順に最新の更新をタイムラインで表示。新着があると上部📢に赤いNEWドットが付き、一度開くと消えます。'],
    ['모든 기록은 실제 배포된 버전 기준이에요.', 'Every entry is based on actually released versions.', '所有记录均以实际发布的版本为准。', 'すべての記録は実際にリリースされたバージョン基準です。']),
  prayerBoard: helpItem(
    ['기도매매 전광판', 'Prayer trading board', '祈祷交易屏', '祈り取引掲示板'],
    ['주식 하다 지칠 때 서로 한마디씩 응원하시라고 만든 익명 공간이에요. 다들 힘내시라고요!', 'An anonymous corner for cheering each other on when the market wears you out. Hang in there!', '炒股累了时互相打气用的匿名空间，大家一起加油！', '株式で疲れたときにみんなで励まし合うための匿名スペースです。みんな頑張りましょう！'],
    ['닉네임과 한마디를 적어 올리면 전광판에 흘러가요. 다른 글이나 시드 기도에 🕯️ 아멘으로 응원할 수 있고, 최근 30개 글을 보여줘요. 올리기는 15초에 한 번이에요.', 'Write a nickname and a line, and it flows on the ticker. Tap 🕯️ to cheer other posts, and the latest 30 posts are shown. Posting is once every 15 seconds.', '写下昵称和一句话就会显示在滚动屏。可给别人的帖子和种子祈祷点🕯️应援，显示最近30条，每15秒可发一次。', 'ニックネームとひとことを書くと電光掲示板に流れます。他の投稿やシード祈りに🕯️で応援でき、直近30件を表示。投稿は15秒に1回です。'],
    ['익명 게시판이에요. 개인정보나 특정인을 공격하는 글은 삼가 주세요.', 'It is anonymous — please avoid personal info or attacks on anyone.', '这是匿名板，请勿发布个人信息或攻击他人的内容。', '匿名掲示板です。個人情報や特定の人への攻撃は控えてください。']),
  metaverse: helpItem(
    ['7대 3D 메타버스', 'Seven 3D worlds', '七大3D世界', '7大3Dワールド'],
    ['시세만 보다 지루하실 때 직접 걸어 다니며 구경하시라고 7대 월드를 3D로 만들었어요!', 'When quotes get boring, walk around yourself — seven worlds in 3D!', '看行情看腻了的时候，可以亲自走一走看看——七大世界都是3D的！', '相場を見るのに飽きたら自分で歩いて回れるよう、7大ワールドを3Dで作りました！'],
    ['⛪ 예배당 · ☸️ 법당 · 🖥️ 트레이딩룸 · 🚀 화성 · 🌉 한강 · 🌴 하와이 · 📦 길바닥 중 골라요. 왼쪽 아래 조이스틱(또는 바닥 탭·WASD)으로 걷고, 화면을 드래그하면 360° 회전, ＋/－·핀치로 확대해요. 물건 가까이 가면 👆 근접 배지가 떠요.', 'Pick ⛪ Chapel, ☸️ Temple, 🖥️ Trading room, 🚀 Mars, 🌉 Han River, 🌴 Hawaii or 📦 Street. Walk with the joystick (or tap the floor / WASD), drag to orbit 360°, zoom with ＋/－ or pinch. Near objects a 👆 badge pops up.', '选择⛪礼拜堂、☸️佛堂、🖥️交易室、🚀火星、🌉汉江、🌴夏威夷、📦街头。用左下摇杆(或点地板/WASD)走动，拖动画面可360°旋转，＋/－或双指缩放。靠近物体会出现👆提示。', '⛪礼拝堂・☸️仏堂・🖥️トレードルーム・🚀火星・🌉漢江・🌴ハワイ・📦路上から選択。左下のジョイスティック（または床タップ・WASD）で歩き、ドラッグで360°回転、＋/－やピンチでズーム。物に近づくと👆バッジが出ます。'],
    ['👕 코디로 의상·머리색·액세서리를 바꾸고, 실제 KOSPI/BTC 등락(±2%)에 따라 날씨(맑음·비·축제)가 바뀌어요. 수동 전환도 돼요. 🌴 하와이는 축제 날씨에 밤·불꽃놀이로 바뀌고, 📦 길바닥은 비(하락장)일 때 빗줄기가 더 굵어져요.', 'Change outfit, hair and accessories with 👕. Weather (clear, rain, festival) follows real KOSPI/BTC moves (±2%), and can be switched manually. 🌴 Hawaii turns into a starry night with fireworks in Festival weather, and 📦 Street gets heavier rain when the market is in the red.', '👕换装可改服装、发色、饰品，天气(晴·雨·庆典)会随实际KOSPI/BTC涨跌(±2%)变化，也可手动切换。🌴夏威夷在庆典天气变成星空烟花之夜，📦街头在雨天(下跌行情)雨线更粗。', '👕コーデで衣装・髪色・アクセサリーを変えられ、実際のKOSPI/BTCの変動(±2%)で天気（晴れ・雨・祭り）が変わります。手動切替も可能です。🌴ハワイは祭りの天気で星空と花火の夜になり、📦路上は雨（下落相場）で雨足が太くなります。']),
  minigame: helpItem(
    ['🎮 미니게임', '🎮 Minigame', '🎮 小游戏', '🎮 ミニゲーム'],
    ['잠깐 쉬어 가며 웃으시라고 공간마다 작은 미니게임을 하나씩 넣어 뒀어요!', 'A small minigame in each world so you can take a laugh break!', '每个空间都放了一个小游戏，休息时乐一乐！', 'ひと休みして笑ってもらえるよう、場所ごとに小さなミニゲームを1つずつ入れました！'],
    ['예배당 📜 황금 말씀 함 · 법당 🥁 목탁 리듬 · 트레이딩룸 📈 5초 급등/급락 · 화성 🚀 로켓 발사 · 한강 🍜 황금 라면 · 🌴 하와이 🏄 서핑 파도 타기 · 📦 길바닥 💰 동전 줍기예요. 미니게임은 일반 행동 버튼과 구분해 아래 카드에 모아 뒀어요.', 'Chapel 📜 Golden Word box · Temple 🥁 Moktak rhythm · Trading room 📈 5s up/down · Mars 🚀 Rocket launch · Han River 🍜 Golden ramen · 🌴 Hawaii 🏄 Surf the waves · 📦 Street 💰 Grab the coins. They sit in the card below, apart from normal actions.', '礼拜堂📜黄金圣言盒·佛堂🥁木鱼节奏·交易室📈5秒涨跌·火星🚀火箭发射·汉江🍜黄金拉面·🌴夏威夷🏄冲浪过浪·📦街头💰捡硬币。小游戏集中在下方卡片，与普通动作按钮分开。', '礼拝堂📜黄金みことば箱・仏堂🥁木魚リズム・トレードルーム📈5秒騰落・🚀火星ロケット発射・🌉漢江🍜黄金ラーメン・🌴ハワイ🏄サーフ波乗り・📦路上💰コイン拾い。通常の行動ボタンと分けて下のカードにまとめました。'],
    ['잘하면 내 3D 아바타 이름표 위에 황금 별(★)이 하나씩 붙어요(최대 7개 · 5개 이상은 전설 황금 오라 유지) — 법당은 🥁 목탁 리듬 5콤보, 예배당 📜 말씀 뽑기, 트레이딩룸 📈 5초 정답, 한강 🍜 라면 SSS·꼬들꼬들, 화성 🚀 궤도 성공, 🌴 하와이 🏄 서핑 5콤보, 📦 길바닥 💰 동전 5콤보예요. 법당의 108배 버튼은 재미용이고 별 조건이 아니에요. 별은 이 기기에 저장돼요.', 'Do well and a golden star (★) appears above your 3D avatar name tag (max 7; 5+ keeps the legendary golden aura) — Temple: 5 combo in 🥁 Moktak rhythm · Chapel: 📜 draw a verse · Trading room: 📈 5s correct call · Han River: 🍜 ramen SSS/chewy · Mars: 🚀 reach orbit · 🌴 Hawaii: 🏄 5 surf combo · 📦 Street: 💰 5 coin combo. The Temple 108-bows button is just for fun, not a star condition. Stars are saved on this device.', '玩得好，3D角色名牌上方会多一颗金星(★)（最多7颗 · 5颗以上保持传说金色光环）——佛堂：🥁木鱼节奏5连击 · 礼拜堂：📜抽取圣言 · 交易室：📈5秒猜对 · 汉江：🍜拉面SSS/劲道 · 火星：🚀抵达轨道 · 🌴夏威夷：🏄冲浪5连击 · 📦街头：💰捡币5连击。佛堂108拜按钮只是娱乐，不是星星条件。星星保存在本设备。', 'うまくいくと3Dアバター名札の上に金色の星(★)が1つずつ付きます（最大7個・5個以上は伝説の金色オーラ維持）— 仏堂は🥁木魚リズム5コンボ、礼拝堂は📜みことばを引く、トレードルームは📈5秒正解、漢江は🍜ラーメンSSS・ちょうどいい食感、火星は🚀軌道到達、🌴ハワイは🏄サーフ5コンボ、📦路上は💰コイン5コンボ。仏堂の108拝ボタンはお楽しみ用で星の条件ではありません。星はこの端末に保存されます。']),
  brake: helpItem(
    ['뇌동매매 브레이크', 'Impulse-trade brake', '冲动交易刹车', '衝動売買ブレーキ'],
    ['급하게 사고 싶거나 팔고 싶을 때 10초만 숨 고르시라고 만들었어요. 충동을 이기는 게 수익의 시작이니까요!', 'So you take 10 seconds to breathe when you feel the urge to buy or sell. Beating impulse is where profit begins!', '当你想冲动买或卖时，先深呼吸10秒。战胜冲动就是盈利的开始！', 'すぐ買いたい・売りたいと感じたとき、10秒だけ深呼吸してもらうために作りました。衝動に勝つのが利益の第一歩です！'],
    ['추격매수·패닉셀 같은 상황을 고르면 10초 숨 고르기 타이머가 돌고, 그 뒤에 내 결정을 차분히 다시 적어 보게 돼요.', 'Pick a situation like chasing a rally or panic selling, and a 10-second breathing timer runs before you decide again.', '选择追涨买入、恐慌抛售等情况后，会开始10秒深呼吸计时，之后再冷静重写你的决定。', '追いかけ買い・パニック売りなどの状況を選ぶと、10秒の深呼吸タイマーが回り、その後に改めて落ち着いて決断します。'],
    ['기록은 이 기기에만 저장돼요. 투자 조언이 아니라 습관을 돌아보는 작은 도구예요.', 'Records stay on this device. It is not investment advice, just a small habit check.', '记录只保存在本设备。这不是投资建议，只是回顾习惯的小工具。', '記録はこの端末にだけ保存されます。投資助言ではなく、習慣を振り返る小さな道具です。']),
  saju: helpItem(
    ['투자 사주', 'Investing saju', '投资四柱', '投資四柱'],
    ['오늘의 운세를 재미로 보시라고 만든 놀이터예요. 가볍게 웃고 가세요!', 'A fun corner to peek at today\'s fortune. Take it lightly!', '看看今天的运势，纯属娱乐，轻松一笑！', '今日の運勢を娯楽として見てもらうための遊び場です。気軽に笑ってください！'],
    ['생년월일·시간·성별을 넣으면 일간 기질, 오늘의 십신, 투자운 점수와 조심할 습관을 풀어 드려요. 결과는 카드로 저장·공유할 수 있어요.', 'Enter birth date, time and sex to get your element temperament, today\'s reading, a fun score and habits to watch. You can save or share the card.', '输入出生日期、时间、性别，就能看到日干气质、今日十神、投资运势分数和要注意的习惯。结果可保存或分享成卡片。', '生年月日・時刻・性別を入れると、日干の気質・今日の十神・投資運スコア・気になる習慣を読み解きます。結果はカードで保存・共有できます。'],
    ['재미로 보는 오행·운세이고 실제 투자 조언이 아니에요. 투자 판단은 본인이 해요.', 'It is an elemental fortune for fun, not real investment advice. Decisions are yours.', '五行·运势仅供娱乐，不是实际投资建议。投资判断由你自己做。', '五行・運勢は娯楽用で実際の投資助言ではありません。投資判断はご自身で。']),
  bamboo: helpItem(
    ['대나무숲', 'Bamboo forest', '竹林', '竹林'],
    ['익명으로 속마음을 털어놓고 서로 공감하시라고 만든 공간이에요.', 'To vent anonymously and share a laugh together.', '让你匿名说出心里话、互相共情。', '匿名で本音を吐き出して共感し合うための場所です。'],
    ['글 아래 👍·😂·😭·🔥 네 감정을 원하는 만큼 동시에 누를 수 있어요. 글은 최신순으로 보여요.', 'You can tap 👍, 😂, 😭, 🔥 together as many as you like. Posts show newest first.', '文章下方👍·😂·😭·🔥四种情绪可同时按多个。文章按最新顺序显示。', '投稿の下で👍・😂・😭・🔥の4感情を好きなだけ同時に押せます。投稿は新着順です。'],
    ['익명이에요. 남을 공격하는 글은 삼가 주세요.', 'It is anonymous — please do not attack others.', '这是匿名的，请勿攻击他人。', '匿名です。人を攻撃する投稿は控えてください。']),
  setContact: helpItem(
    ['문의 · 오류 제보 · 제안', 'Contact · Bug report · Ideas', '咨询 · 报错 · 建议', 'お問い合わせ・不具合・提案'],
    ['앱을 쓰다가 불편한 점이나 고장 난 곳을 발견하시면 바로 알려 주시라고 만들었어요. 한 줄이라도 큰 도움이 됩니다!', 'So you can tell us right away when something feels wrong or breaks — even one line helps a lot!', '让你在使用中遇到不便或故障时立刻告诉我们——哪怕一句话也很有帮助！', 'アプリを使っていて不便な点や不具合に気づいたらすぐ教えてもらうために作りました。一行でも大きな助けになります！'],
    ['문의 메일은 marketlive.kr@gmail.com 하나로 통일했어요. 📋 주소 복사로 적어 두거나 📧 메일 보내기로 바로 보내고, 💬 1초 메시지 보내기로 앱 안에서 유형(오류·제안·문의)을 골라 500자까지 보낼 수 있어요. 회신받을 연락처나 닉네임은 선택이에요.', 'All contact goes to one address, marketlive.kr@gmail.com. Copy it with 📋, open your mail app with 📧, or tap 💬 1-second message to pick a type (bug · idea · other) and send up to 500 characters right inside the app. A contact or nickname for a reply is optional.', '咨询邮箱统一为 marketlive.kr@gmail.com。可用📋复制地址、用📧发邮件，或点💬一键留言在应用内选择类型（报错·建议·其他）发送最多500字。回信联系方式或昵称可选。', 'お問い合わせメールは marketlive.kr@gmail.com に統一。📋でアドレスをコピー、📧でメール送信、💬1秒メッセージでアプリ内から種類（不具合・提案・その他）を選んで500文字まで送れます。返信用の連絡先やニックネームは任意です。'],
    ['보낸 메시지는 운영자만 확인해요. 개인정보를 꼭 적어야 하는 내용은 메일로 보내 주세요.', 'Only the operator can read messages. For anything that needs personal details, please use email.', '留言仅运营者可见。如必须填写个人信息，请用邮件发送。', 'メッセージは運営者のみ確認します。個人情報が必要な内容はメールでお送りください。']),
};
Object.keys(ML_HELP_ITEMS_V4102).forEach((k) => { ML_HELP_ITEMS[k] = ML_HELP_ITEMS_V4102[k]; });

function mlHelpLang() {
  try { if (window.ML && typeof ML.lang === 'function') return ML.lang(); } catch (_) {}
  return 'ko';
}
function mlHelpDict() {
  const l = mlHelpLang();
  return { l, ui: ML_HELP_UI[l] || ML_HELP_UI.ko };
}
/* 작은 ? 버튼 마크업 — data-help 로 팝오버 항목을 고른다 */
function mlHelpBtn(id) {
  const { ui } = mlHelpDict();
  return `<button type="button" class="ml-help-btn" data-help="${escAttr(id)}" aria-label="${escAttr(ui.help)}">${mlSvg('help')}</button>`;
}
function mlHelpBuild() {
  if (ML_HELP.built) return;
  ML_HELP.built = true;
  const wrap = document.createElement('div');
  wrap.id = 'mlHelpWrap';
  wrap.hidden = true;
  wrap.innerHTML = `
    <div class="mlhelp-back" id="mlHelpBack"></div>
    <section class="mlhelp" id="mlHelpPop" role="dialog" aria-modal="true" aria-labelledby="mlHelpTitle" tabindex="-1">
      <div class="mlhelp-grab" aria-hidden="true"><span></span></div>
      <div class="mlhelp-hd">
        <span class="mlhelp-q" aria-hidden="true">${mlSvg('help', '', 14)}</span>
        <b id="mlHelpTitle"></b>
        <button type="button" class="mlhelp-x" id="mlHelpClose" aria-label="닫기">${mlSvg('close', '', 13)}</button>
      </div>
      <div class="mlhelp-body" id="mlHelpBody"></div>
      <button type="button" class="mlhelp-ok" id="mlHelpOk"></button>
    </section>`;
  document.body.appendChild(wrap);
  wrap.querySelector('#mlHelpBack').addEventListener('click', () => mlHelpClose());
  wrap.querySelector('#mlHelpClose').addEventListener('click', () => mlHelpClose());
  wrap.querySelector('#mlHelpOk').addEventListener('click', () => mlHelpClose());
  /* ESC — 팝오버가 열려 있을 때만 닫고, 뒤 모달에는 전달하지 않는다 */
  document.addEventListener('keydown', (e) => {
    if (!ML_HELP.open) return;
    if (e.key === 'Escape' || e.key === 'Esc') { e.preventDefault(); e.stopPropagation(); mlHelpClose(); }
  }, true);
  /* 캡처 단계 — 행 클릭(상세 열기)·카드 접기/펼치기·탭 전환과 겹치지 않게 */
  document.addEventListener('click', (e) => {
    const b = e.target && e.target.closest ? e.target.closest('.ml-help-btn') : null;
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    mlHelpOpen(b.getAttribute('data-help'), b);
  }, true);
}
function mlHydrateHelp(root) {
  const host = root && root.querySelectorAll ? root : document;
  host.querySelectorAll('.ml-help-btn').forEach((b) => {
    if (b.querySelector('svg.ml-ic')) return;
    if (String(b.textContent || '').trim() !== '?') return;
    b.innerHTML = mlSvg('help');
  });
}
function mlHelpInit() {
  mlHelpBuild();
  /* 정적 HTML 에 박힌 버튼들의 aria-label 을 현재 언어로 맞춘다 */
  const { ui } = mlHelpDict();
  try { $$('.ml-help-btn[data-help]').forEach((b) => b.setAttribute('aria-label', ui.help)); } catch (_) {}
  /* v4.12.13 · ? 도움말 버튼 안을 단일 굵기 SVG 로 채운다 — 나중에 생기는 위젯·미니게임 버튼도 자동 */
  try { mlHydrateHelp(); } catch (_) {}
  try {
    if (!window.__mlHelpObs && window.MutationObserver) {
      let pend = false;
      const hasHelp = (n) => !!(n && n.nodeType === 1 && ((n.classList && n.classList.contains('ml-help-btn')) || (n.querySelector && n.querySelector('.ml-help-btn'))));
      const obs = new MutationObserver((ms) => {
        let hit = false;
        for (const m of ms) { if (m.addedNodes && Array.from(m.addedNodes).some(hasHelp)) { hit = true; break; } }
        if (!hit || pend) return;
        pend = true;
        requestAnimationFrame(() => { pend = false; try { mlHydrateHelp(); } catch (_) {} });
      });
      obs.observe(document.body, { childList: true, subtree: true });
      window.__mlHelpObs = obs;
    }
  } catch (_) {}
}
function mlHelpOpen(id, from) {
  mlHelpBuild();
  const it = ML_HELP_ITEMS[id];
  if (!it) return;
  const { l, ui } = mlHelpDict();
  const d = it[l] || it.ko || {};
  const wrap = $('#mlHelpWrap');
  if (!wrap) return;
  const ttl = $('#mlHelpTitle'), body = $('#mlHelpBody');
  const ok = $('#mlHelpOk'), x = $('#mlHelpClose');
  if (!ttl || !body) return;
  ttl.textContent = d.t || ui.help;
  let srcHtml = '';
  if (id === 'liqmap') {
    const s = window.ML_LIQ_SRC && Array.isArray(window.ML_LIQ_SRC.model) && window.ML_LIQ_SRC.model.length ? window.ML_LIQ_SRC : null;
    const m = s ? s.model.slice() : ['OKX', 'Gate'];
    const r = (s && Array.isArray(s.real) && s.real.length) ? s.real.slice() : ['Binance', 'Bybit', 'OKX', 'Bitget'];
    const bitgetNote = m.indexOf('Bitget') < 0 ? ui.bitgetNote : '';
    srcHtml = `<div class="mlhelp-src">
        <span class="mlhelp-sk">${escHtml(ui.src)}</span>
        <p class="mlhelp-srcl"><span class="mlhelp-srck">${escHtml(ui.modelLbl)}</span><b>${escHtml(m.join(' · '))}</b></p>
        ${bitgetNote ? `<p class="mlhelp-srcn">${escHtml(bitgetNote)}</p>` : ''}
        <p class="mlhelp-srcl"><span class="mlhelp-srck">${escHtml(ui.realLbl)}</span><b>${escHtml(r.join(' · '))}</b> <span class="mlhelp-srcw">(liquidation.lol)</span></p>
      </div>`;
  }
  body.innerHTML = `
      ${(() => {
        const wm = HELP_WHY[id];
        const whyTxt = d.why || (wm ? (wm[l] || wm.ko) : '');
        const hui = HELP_UI2[l] || HELP_UI2.ko;
        return whyTxt ? `<div class="mlhelp-sec mlhelp-one"><span class="mlhelp-k">${escHtml(hui.k1)}</span><p>${escHtml(whyTxt)}</p></div>` : '';
      })()}
      <div class="mlhelp-sec mlhelp-one"><span class="mlhelp-k">${escHtml(d.k1 || ui.one)}</span><p>${escHtml(d.one || '')}</p></div>
      <div class="mlhelp-sec mlhelp-dir"><span class="mlhelp-k">${escHtml(d.k2 || ui.dir)}</span><p>${escHtml(d.dir || '')}</p></div>
      <div class="mlhelp-sec mlhelp-tip"><span class="mlhelp-k">${escHtml(d.k3 || ui.tip)}</span><p>${escHtml(d.tip || '')}</p></div>
      ${srcHtml}`;
  if (ok) ok.textContent = ui.close;
  if (x) x.setAttribute('aria-label', ui.close);
  ML_HELP.lastFocus = from || document.activeElement;
  ML_HELP.open = id;
  wrap.hidden = false;
  requestAnimationFrame(() => { requestAnimationFrame(() => wrap.classList.add('on')); });
  setTimeout(() => { if (ok) { try { ok.focus({ preventScroll: true }); } catch (_) {} } }, 80);
}
function mlHelpClose() {
  const wrap = $('#mlHelpWrap');
  if (!wrap || wrap.hidden) return;
  wrap.classList.remove('on');
  ML_HELP.open = '';
  setTimeout(() => { if (!ML_HELP.open) wrap.hidden = true; }, 200);
  const f = ML_HELP.lastFocus;
  ML_HELP.lastFocus = null;
  if (f && f.focus) { try { f.focus({ preventScroll: true }); } catch (_) {} }
}

function init() {
  perfMark('init-start');
  trackVisit();
  applySettings();
  etfRestoreWatch();   /* v4.8.27 · ⭐ 담은 ETF 정의 복원(목록 로드 전에도 관심종목·상세가 찾게) */
  krRestoreWatch();    /* v4.8.29 · ⭐ 담은 국내 주식 정의 복원 */
  bindMarketSwipe();
  bindOrderUI();
  bindOv();          /* v4.9.5 · 🌙 주말·야간 해외 추정가 — 캡처·접기·다시 시도·종목 열기 */
  mlHelpInit();      /* v4.9.9n · ❓ 초보자용 도움말 팝오버 — 공용 바텀시트 + ? 버튼(위임) */
  ovLoadCache();     /* v4.9.5 · 지난 성공본이 있으면 먼저 그리고 새로 받는다 */
  loadCache();
  newsLoadCache();
  buildTabs();
  bind();
  bindScrollTop();   /* v4.8.1 · 맨 위로 버튼 */
  bindPullToRefresh();   /* v4.9.0 · 📱 당겨서 새로고침(#main 내부 스크롤 유지) */
  bindSettings();
  startClock();
  headerHeight();
  $('#verLine').textContent = `${VERSION} · ${new Date().getFullYear()}.${String(new Date().getMonth()+1).padStart(2,'0')} 배포`;
  /* v4.8.0 · 💾 DRAM 현물가 차트 닫기 — 버튼·백드롭에 리스너가 없어 한 번 열면 닫히지 않던 문제 */
  const dramClose = $('#dramClose');
  if (dramClose) dramClose.onclick = closeDramChart;
  const dramBack = $('#dramBack');
  if (dramBack) dramBack.onclick = closeDramChart;
  /* v4.8.2 · 'DRAMeXchange ↗' — 리스너가 없어 눌러도 아무 일이 없던 버튼. 지금 품목의 원문으로 새 탭 */
  bindDramOpen();
  syncWatchLabels();
  initOpenBanner();
  renderCatOrder();
  updateInstallUI();

  const p = new URLSearchParams(location.search);
  const sv = savedView() || {};
  const pnav = p.get('nav') || sv.nav || '';
  const pcat = p.get('cat') || sv.cat || '';
  if (pnav === 'search' || pnav === 'calendar' || pnav === 'news' || pnav === 'tools' || pnav === 'extra' || pnav === 'home') setNav(pnav);
  else if (pnav === 'watch' || pcat === 'watch') { state.tab = 'watch'; buildTabs(); setNav('watch'); }
  else if (pnav === 'market') {
    if (pcat && catOf(pcat)) state.tab = pcat;
    setNav('market'); buildTabs();
  } else {
    /* v4.7.0 · 처음 열면(저장된 화면 없음) 🏠 홈에서 시작 */
    state.tab = 'idx';
    buildTabs();
    setNav('home');
  }
  if (p.get('lang') && window.ML) document.documentElement.dataset.lang = ML.lang();

  /* v4.7.2 · 공유 링크(?nav=news&article=…)로 들어오면 뉴스 탭 + 그 기사 상세를 바로 연다 */
  const artParam = p.get('article') || '';
  if (artParam && /^https?:\/\//.test(artParam)) {
    state.nav = 'news';
    setNav('news');
    setTimeout(() => {
      loadNews().finally(() => {
        openNewsArticle(artParam, { link: artParam, title: p.get('title') || '', src: p.get('src') || '', ts: 0, cat: 'kr', desc: '' });
      });
    }, 260);
  }

  /* v4.8.3 · 📰 데일리 리포트 딥링크 — https://marketlive.kr/?nav=report → 홈에서 리포트 모달 자동 오픈 */
  if (p.get('nav') === 'report') {
    setTimeout(() => { try { if (window.ML_V483 && ML_V483.openFromDeepLink) ML_V483.openFromDeepLink(); } catch (_) {} }, 320);
  }

  window.__ml = state;
  window.__CH = CH;   // 검증용(차트 상태 열람) — 화면에는 영향 없음

  /* v4.8.0 · 홈으로 시작하면 화면에 보이지 않는 시장 목록은 첫 페인트 뒤에 그린다 */
  perfMark('home-painted');
  if (state.nav === 'home') afterPaint(() => { renderList(); paint(); perfMark('list'); }, 0);
  else { renderList(); perfMark('list'); }
  bindBackGuard();
  window.__mlWS = { up: upWS, okx: okxWS };
  tick(true);
  kickCoinRealtime(1800);
  kickOkxRealtime(2200);
  setInterval(fastTick, 450);
  const openId = p.get('open');
  if (openId) setTimeout(() => openSheet(openId), 900);
  scheduleTick();   /* v4.10.5 · 자동 5초 주기 (수동이면 시작 안 함) */
  // 뉴스 탭을 보고 있는 동안 60초마다 자동 갱신 + 상대 시간('방금','3분 전') 갱신
  setInterval(newsAutoTick, 1000);
  // v4.7.0 · 경제 캘린더 실시간 — 캘린더·홈을 보는 동안 30초마다 인베스팅 값을 다시 읽는다
  setInterval(() => {
    if (document.visibilityState !== 'visible') return;
    if (state.nav === 'calendar' || state.nav === 'home') loadInvCal();
  }, 30000);
  // v4.7.1 · 투자자 매매동향 — 홈을 보는 동안 25초마다 다시 읽는다(워커 캐시 20초)
  setInterval(() => {
    if (document.visibilityState !== 'visible') return;
    if (state.nav === 'home') loadMktTrend();
  }, 25000);

  /* v4.8.8 · 서비스워커가 새 버전으로 바뀌면(controllerchange) 한 번만 자동 새로고침 —
     폰에 예전 sw.js 캐시의 옛 app.js 가 남아 바로 반영되지 않던 문제를 막는다.
     · updateViaCache:'none' + reg.update() 로 sw.js 를 HTTP 캐시 없이 자주 확인
     · 첫 설치(컨트롤러 없음) 때는 새로고침하지 않고, 무한 루프는 sessionStorage 로 차단 */
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    const hadCtrl = !!navigator.serviceWorker.controller;
    let swReloading = false;
    navigator.serviceWorker.addEventListener('controllerchange', () => {
      if (!hadCtrl || swReloading) return;
      swReloading = true;
      try {
        const k = 'ml.sw.reload';
        const last = +sessionStorage.getItem(k) || 0;
        if (Date.now() - last < 15000) return;      // 15초 안 반복 금지
        sessionStorage.setItem(k, String(Date.now()));
      } catch (_) {}
      location.reload();
    });
    navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then((reg) => {
      try { reg.update(); } catch (_) {}
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') { try { reg.update(); } catch (_) {} }
      });
    }).catch(() => {});
  }
  setTimeout(() => loadKrx(), 1200);
  setTimeout(() => loadCalendar(), 900);   // v4.5.0 · 증시 캘린더(도구 탭 요약에도 쓰인다)
  setTimeout(() => loadInvCal(), 1600);    // v4.7.0 · 인베스팅 실시간 실제 값(30초 캐시)
}

document.addEventListener('DOMContentLoaded', init);

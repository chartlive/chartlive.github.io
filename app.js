/* ═══════════════════════════════════════════════════════════
   마켓라이브 · 실시간 시세  v3.0
   ─ 국내 주식·지수 : 네이버 금융 (한국거래소 기준)
   ─ 해외 지수·선물·환율·금리·미국 주식 : CNBC Quote
   ─ 코인 원화 : 업비트 → 빗썸 폴백 / 코인 달러 : 코인베이스
   ─ 금·은 현물 : gold-api / 차트·검색 : Yahoo Finance (프록시)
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
const VERSION = 'v3.1.2';

/* ── 카테고리 ─────────────────────────────────────────── */
const CATS = [
  { id: 'watch', label: '관심종목', icon: '⭐' },
  { id: 'idx',   label: '지수',     icon: '📊' },
  { id: 'fut',   label: '선물',     icon: '📈' },
  { id: 'stk',   label: '주식',     icon: '🏢' },
  { id: 'cmd',   label: '원자재',   icon: '🛢️' },
  { id: 'fx',    label: '환율',     icon: '💱' },
  { id: 'coin',  label: '암호화폐', icon: '🪙' },
  { id: 'bond',  label: '채권',     icon: '🏦' },
];

/* ── 종목 카탈로그 ─────────────────────────────────────
   src: cnbc | nidx(국내지수) | nstk(국내주식) | coin | gold | derive | ysym
   unit: P(포인트) KRW USD USDoz USDbbl USDlb PCT USDmmbtu
   mk: KR US JP HK CN EU FUT CRYPTO FX BOND
   ─────────────────────────────────────────────────── */
const ITEMS = [
  /* 지수 */
  { id:'kospi',    ko:'코스피',            en:'KOSPI',              tk:'KOSPI',    cat:'idx', src:'nidx', key:'KOSPI',    dp:2, unit:'P',    badge:'KRX', mk:'KR', al:['코스피지수','종합주가지수'] },
  { id:'kosdaq',   ko:'코스닥',            en:'KOSDAQ',             tk:'KOSDAQ',   cat:'idx', src:'nidx', key:'KOSDAQ',   dp:2, unit:'P',    badge:'KRX', mk:'KR' },
  { id:'kospi200', ko:'코스피200',         en:'KOSPI 200',          tk:'KOSPI200', cat:'idx', src:'nidx', key:'KPI200',   dp:2, unit:'P',    badge:'KRX', mk:'KR', also:['fut'] },
  { id:'spx',      ko:'S&P 500',           en:'S&P 500',            tk:'SPX',      cat:'idx', src:'cnbc', key:'.SPX',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['에스앤피','스탠다드앤푸어스'] },
  { id:'ixic',     ko:'나스닥 종합',       en:'NASDAQ Composite',   tk:'IXIC',     cat:'idx', src:'cnbc', key:'.IXIC',    dp:2, unit:'P',    badge:'US',  mk:'US', al:['나스닥','나스닥지수'] },
  { id:'dji',      ko:'다우존스',          en:'Dow Jones',          tk:'DJI',      cat:'idx', src:'cnbc', key:'.DJI',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['다우','다우산업평균'] },
  { id:'rut',      ko:'러셀 2000',         en:'Russell 2000',       tk:'RUT',      cat:'idx', src:'cnbc', key:'.RUT',     dp:2, unit:'P',    badge:'US',  mk:'US' },
  { id:'sox',      ko:'필라델피아 반도체', en:'PHLX Semiconductor', tk:'SOX',      cat:'idx', src:'cnbc', key:'.SOX',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['반도체지수','필반도체'] },
  { id:'vix',      ko:'VIX 공포지수',      en:'CBOE Volatility',    tk:'VIX',      cat:'idx', src:'cnbc', key:'.VIX',     dp:2, unit:'P',    badge:'US',  mk:'US', al:['빅스','공포지수','변동성지수'] },
  { id:'n225',     ko:'닛케이 225',        en:'Nikkei 225',         tk:'N225',     cat:'idx', src:'cnbc', key:'.N225',    dp:2, unit:'P',    badge:'JP',  mk:'JP', al:['닛케이','일본지수'] },
  { id:'hsi',      ko:'항셍',              en:'Hang Seng',          tk:'HSI',      cat:'idx', src:'cnbc', key:'.HSI',     dp:2, unit:'P',    badge:'HK',  mk:'HK', al:['홍콩지수'] },
  { id:'ssec',     ko:'상해종합',          en:'Shanghai Composite', tk:'SSEC',     cat:'idx', src:'cnbc', key:'.SSEC',    dp:2, unit:'P',    badge:'CN',  mk:'CN', al:['상해','중국지수'] },
  { id:'sx5e',     ko:'유로스톡스 50',     en:'Euro STOXX 50',      tk:'SX5E',     cat:'idx', src:'cnbc', key:'.STOXX50E',dp:2, unit:'P',    badge:'EU',  mk:'EU', al:['유로스톡스'] },
  { id:'ftse',     ko:'영국 FTSE 100',     en:'FTSE 100',           tk:'FTSE',     cat:'idx', src:'cnbc', key:'.FTSE',    dp:2, unit:'P',    badge:'EU',  mk:'EU', al:['영국지수'] },
  { id:'dax',      ko:'독일 DAX',          en:'DAX',                tk:'DAX',      cat:'idx', src:'cnbc', key:'.GDAXI',   dp:2, unit:'P',    badge:'EU',  mk:'EU', al:['독일지수'] },

  /* 선물 */
  { id:'nqf',      ko:'나스닥100 선물',    en:'Nasdaq 100 Futures', tk:'NQ',       cat:'fut', src:'cnbc', key:'@ND.1',    dp:2, unit:'P',    badge:'FUT', mk:'FUT' },
  { id:'esf',      ko:'S&P500 선물',       en:'S&P 500 Futures',    tk:'ES',       cat:'fut', src:'cnbc', key:'@SP.1',    dp:2, unit:'P',    badge:'FUT', mk:'FUT' },
  { id:'ymf',      ko:'다우 선물',         en:'Dow Futures',        tk:'YM',       cat:'fut', src:'cnbc', key:'@DJ.1',    dp:2, unit:'P',    badge:'FUT', mk:'FUT' },
  { id:'nkf',      ko:'닛케이 선물',       en:'Nikkei Futures',     tk:'NIY',      cat:'fut', src:'cnbc', key:'@NK.1',    dp:2, unit:'P',    badge:'FUT', mk:'FUT' },

  /* 국내 주식 */
  { id:'samsung',  ko:'삼성전자',          en:'Samsung Electronics',tk:'005930',   cat:'stk', src:'nstk', key:'005930',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },
  { id:'hynix',    ko:'SK하이닉스',        en:'SK hynix',           tk:'000660',   cat:'stk', src:'nstk', key:'000660',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },
  { id:'hyundai',  ko:'현대차',            en:'Hyundai Motor',      tk:'005380',   cat:'stk', src:'nstk', key:'005380',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', al:['현대자동차'] },
  { id:'kia',      ko:'기아',              en:'Kia',                tk:'000270',   cat:'stk', src:'nstk', key:'000270',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', al:['기아차','기아자동차'] },
  { id:'naver',    ko:'NAVER',             en:'NAVER',              tk:'035420',   cat:'stk', src:'nstk', key:'035420',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR', al:['네이버'] },
  { id:'kakao',    ko:'카카오',            en:'Kakao',              tk:'035720',   cat:'stk', src:'nstk', key:'035720',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },
  { id:'celltrion',ko:'셀트리온',          en:'Celltrion',          tk:'068270',   cat:'stk', src:'nstk', key:'068270',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },
  { id:'ecopro',   ko:'에코프로',          en:'EcoPro',             tk:'086520',   cat:'stk', src:'nstk', key:'086520',   dp:0, unit:'KRW',  badge:'KRX', mk:'KR' },

  /* 미국 주식 */
  { id:'nvda',     ko:'엔비디아',          en:'NVIDIA',             tk:'NVDA',     cat:'stk', src:'cnbc', key:'NVDA',  dp:2, unit:'USD', badge:'US', mk:'US', al:['nvidia'] },
  { id:'aapl',     ko:'애플',              en:'Apple',              tk:'AAPL',     cat:'stk', src:'cnbc', key:'AAPL',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'msft',     ko:'마이크로소프트',    en:'Microsoft',          tk:'MSFT',     cat:'stk', src:'cnbc', key:'MSFT',  dp:2, unit:'USD', badge:'US', mk:'US', al:['MS'] },
  { id:'amzn',     ko:'아마존',            en:'Amazon',             tk:'AMZN',     cat:'stk', src:'cnbc', key:'AMZN',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'googl',    ko:'알파벳(구글)',      en:'Alphabet',           tk:'GOOGL',    cat:'stk', src:'cnbc', key:'GOOGL', dp:2, unit:'USD', badge:'US', mk:'US', al:['구글','알파벳'] },
  { id:'meta',     ko:'메타(페이스북)',    en:'Meta Platforms',     tk:'META',     cat:'stk', src:'cnbc', key:'META',  dp:2, unit:'USD', badge:'US', mk:'US', al:['페이스북','메타'] },
  { id:'tsla',     ko:'테슬라',            en:'Tesla',              tk:'TSLA',     cat:'stk', src:'cnbc', key:'TSLA',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'tsm',      ko:'TSMC',              en:'Taiwan Semiconductor',tk:'TSM',     cat:'stk', src:'cnbc', key:'TSM',   dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'avgo',     ko:'브로드컴',          en:'Broadcom',           tk:'AVGO',     cat:'stk', src:'cnbc', key:'AVGO',  dp:2, unit:'USD', badge:'US', mk:'US' },
  { id:'amd',      ko:'AMD',               en:'Advanced Micro Devices', tk:'AMD',  cat:'stk', src:'cnbc', key:'AMD',   dp:2, unit:'USD', badge:'US', mk:'US' },

  /* 원자재 */
  { id:'gold',     ko:'국제 금',           en:'Gold Spot',          tk:'XAU/USD',  cat:'cmd', src:'gold', key:'XAU',    dp:2, unit:'USDoz', badge:'CMD', mk:'FX', al:['금','금값','국제금','골드'] },
  { id:'silver',   ko:'국제 은',           en:'Silver Spot',        tk:'XAG/USD',  cat:'cmd', src:'gold', key:'XAG',    dp:2, unit:'USDoz', badge:'CMD', mk:'FX', al:['은','은값','실버'] },
  { id:'copper',   ko:'구리',              en:'Copper',             tk:'HG',       cat:'cmd', src:'cnbc', key:'@HG.1',   dp:3, unit:'USDlb', badge:'CMD', mk:'FUT' },
  { id:'wti',      ko:'WTI 유',            en:'WTI Crude',          tk:'CL',       cat:'cmd', src:'cnbc', key:'@CL.1',   dp:2, unit:'USDbbl',badge:'CMD', mk:'FUT', al:['원유','wti','서부텍사스'] },
  { id:'brent',    ko:'브렌트유',          en:'Brent Crude',        tk:'BZ',       cat:'cmd', src:'cnbc', key:'@LCO.1',  dp:2, unit:'USDbbl',badge:'CMD', mk:'FUT', al:['브렌트'] },
  { id:'ng',       ko:'천연가스',          en:'Natural Gas',        tk:'NG',       cat:'cmd', src:'cnbc', key:'@NG.1',   dp:3, unit:'USDmmbtu', badge:'CMD', mk:'FUT' },

  /* 환율 */
  { id:'usdkrw',   ko:'원/달러',           en:'USD/KRW',            tk:'USDKRW',   cat:'fx', src:'cnbc', key:'KRW=',   dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['달러','환율','원달러','달러원'] },
  { id:'jpy100',   ko:'100엔/원',          en:'JPY/KRW (x100)',     tk:'JPYKRW',   cat:'fx', src:'derive', key:'jpy100',dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['엔화','엔','100엔'] },
  { id:'eurkrw',   ko:'유로/원',           en:'EUR/KRW',            tk:'EURKRW',   cat:'fx', src:'derive', key:'eurkrw',dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['유로'] },
  { id:'cnykrw',   ko:'위안/원',           en:'CNY/KRW',            tk:'CNYKRW',   cat:'fx', src:'derive', key:'cnykrw',dp:2, unit:'KRW', badge:'FX', mk:'FX', al:['위안','중국환율'] },
  { id:'dxy',      ko:'달러인덱스',        en:'Dollar Index',       tk:'DXY',      cat:'fx', src:'cnbc', key:'.DXY',   dp:3, unit:'P',   badge:'FX', mk:'FX', al:['달러지수','dxy'] },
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
  spx:'^GSPC', ixic:'^IXIC', dji:'^DJI', rut:'^RUT', sox:'^SOX', vix:'^VIX',
  n225:'^N225', hsi:'^HSI', ssec:'000001.SS', sx5e:'^STOXX50E', ftse:'^FTSE', dax:'^GDAXI',
  nqf:'NQ=F', esf:'ES=F', ymf:'YM=F', nkf:'NIY=F',
  kospi:'^KS11', kosdaq:'^KQ11', kospi200:'^KS200',
  samsung:'005930.KS', hynix:'000660.KS', hyundai:'005380.KS', kia:'000270.KS',
  naver:'035420.KS', kakao:'035720.KS', celltrion:'068270.KS', ecopro:'086520.KQ',
  nvda:'NVDA', aapl:'AAPL', msft:'MSFT', amzn:'AMZN', googl:'GOOGL', meta:'META',
  tsla:'TSLA', tsm:'TSM', avgo:'AVGO', amd:'AMD',
  gold:'GC=F', silver:'SI=F', copper:'HG=F', wti:'CL=F', brent:'BZ=F', ng:'NG=F',
  usdkrw:'KRW=X', jpy100:'JPYKRW=X', eurkrw:'EURKRW=X', cnykrw:'CNYKRW=X',
  dxy:'DX-Y.NYB', eurusd:'EURUSD=X', usdjpy:'JPY=X', gbpusd:'GBP=X',
  us10y:'^TNX', us2y:'', us30y:'^TYX', us5y:'^FVX', us3m:'^IRX',
  btc:'BTC-USD', eth:'ETH-USD', xrp:'XRP-USD', sol:'SOL-USD', doge:'DOGE-USD', usdt:'USDT-USD',
};

const COIN_KRW = { btc:'BTC', eth:'ETH', xrp:'XRP', sol:'SOL', doge:'DOGE', usdt:'USDT' };
const COIN_USD = { btc:'BTC-USD', eth:'ETH-USD', xrp:'XRP-USD', sol:'SOL-USD', doge:'DOGE-USD', usdt:'USDT-USD' };

const DEFAULT_WATCH = ['btc','kospi','samsung','ixic','usdkrw','gold','nvda','spx'];

/* ── 저장소 ───────────────────────────────────────────── */
const LS = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (_) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) {} },
};
const KEY = { set: 'ml.settings.3', watch: 'ml.watch.3', custom: 'ml.custom.3', recent: 'ml.recent.3', cache: 'ml.cache.3' };

/* ── 상태 ─────────────────────────────────────────────── */
const state = {
  quotes: {},          // id → {p,c,pc,prev,open,high,low,vol,ts,src,delayed,mst}
  sparks: {},          // id → [값…]
  usd: {},             // 코인 달러 {btc:{p,ch,pc}, ...}
  settings: Object.assign({ colors:'kr', theme:'dark', refresh:3000 }, LS.get(KEY.set, {})),
  watch: LS.get(KEY.watch, null) || DEFAULT_WATCH.slice(),
  custom: LS.get(KEY.custom, {}) || {},
  recent: LS.get(KEY.recent, []) || [],
  tab: 'idx',
  nav: 'market',
  lastOk: null,
  online: true,
  cachedAt: 0,
  lastChartErr: '',
  krx: null,
  jinaDown: 0,
  sparkAt: {},
};

const CHANGE_SRC = { cnbc:'CNBC', nidx:'네이버', nstk:'네이버', coin:'업비트', gold:'gold-api', ysym:'Yahoo', derive:'계산' };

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

const PRE = { KRW:'', USD:'$', USDoz:'$', USDbbl:'$', USDlb:'$', USDmmbtu:'$', PCT:'', P:'', };
const SUF = { KRW:'원', USD:'', USDoz:'/oz', USDbbl:'/bbl', USDlb:'/lb', USDmmbtu:'/MMBtu', PCT:'%', P:'' };

function priceHtml(it, v) {
  if (!isNum(v)) return '<span class="px">–</span>';
  const pre = PRE[it.unit] || '', suf = SUF[it.unit] || '';
  return `<span class="px">${pre}${fmt(v, it.dp)}<em style="font-size:.72em;font-weight:700;opacity:.62;margin-left:1px">${suf}</em></span>`;
}
function dpOf(it, v) {
  if (it.cat === 'coin' && isNum(v)) return v < 100 ? 2 : v < 1000 ? 1 : 0;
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
  const absDp = it.cat === 'coin' ? (Math.abs(q.c) < 10 ? 2 : Math.abs(q.c) < 100 ? 1 : 0) : dpOf(it, q.p);
  const abs = isNum(q.c) ? (q.c === 0 ? '보합' : `${arrowOf(q.c)} ${fmt(Math.abs(q.c), absDp)}`) : '';
  const pct = (isNum(q.pc) && !(q.c === 0)) ? `${q.pc > 0 ? '+' : ''}${q.pc.toFixed(2)}%` : '';
  return { cls: dirOf(q.c), abs, pct, txt: (abs + ' ' + pct).trim() };
}
function fmtVol(v) {
  if (!isNum(v) || v <= 0) return '–';
  if (v >= 1e8) return (v / 1e8).toFixed(2) + '억';
  if (v >= 1e4) return (v / 1e4).toFixed(1) + '만';
  return fmt(v, 0);
}

function signedPrice(it, v) {
  if (!isNum(v)) return '–';
  const pre = PRE[it.unit] || '', suf = SUF[it.unit] || '';
  const sign = v > 0 ? '+' : v < 0 ? '-' : '';
  return `${sign}${pre}${fmt(Math.abs(v), it.dp)}${suf}`;
}

/* 시간 ── */
const TZ = { KR:'Asia/Seoul', JP:'Asia/Tokyo', HK:'Asia/Hong_Kong', CN:'Asia/Shanghai', EU:'Europe/London', US:'America/New_York', BOND:'America/New_York', FUT:'America/New_York', CRYPTO:'Asia/Seoul', FX:'Asia/Seoul' };
const clockFmt = new Intl.DateTimeFormat('ko-KR', { timeZone:'Asia/Seoul', hour:'2-digit', minute:'2-digit', second:'2-digit', hour12:false });
function hm(ms) { const d = new Date(ms); return String(d.getHours()).padStart(2,'0') + ':' + String(d.getMinutes()).padStart(2,'0'); }
function md(ms) { const d = new Date(ms); return `${d.getMonth()+1}/${d.getDate()}`; }
function mdhm(ms) { return md(ms) + ' ' + hm(ms); }
function msKst(y, mo, d, h = 0, mi = 0, s = 0) { return Date.UTC(y, mo - 1, d, h, mi, s) - 9 * 3600e3; }
function tzClock(tz) {
  const f = new Intl.DateTimeFormat('en-US', { timeZone: tz, weekday:'short', hour:'2-digit', minute:'2-digit', hour12:false });
  const p = Object.fromEntries(f.formatToParts(new Date()).map(x => [x.type, x.value]));
  const dow = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'].indexOf(p.weekday);
  const mins = (parseInt(p.hour, 10) % 24) * 60 + parseInt(p.minute, 10);
  return { dow, mins, weekend: dow === 0 || dow === 6 };
}
function marketState(it) {
  const q = state.quotes[it.id];
  const mk = it.mk;
  if (mk === 'CRYPTO') return { on:true, label:'24시간', cls:'open' };
  if (mk === 'FX') {
    const t = tzClock('America/New_York');
    if (t.weekend) return { on:false, label:'주말 휴장', cls:'closed' };
    return { on:true, label:'24시간', cls:'open' };
  }
  if (mk === 'FUT') return { on:true, label:'선물', cls:'open' };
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

/* ── 네트워크 ─────────────────────────────────────────── */
function withTimeout(p, ms, tag) {
  return new Promise((res, rej) => {
    const t = setTimeout(() => rej(new Error((tag || '요청') + ' 시간 초과')), ms);
    p.then(v => { clearTimeout(t); res(v); }, e => { clearTimeout(t); rej(e); });
  });
}
async function getJSON(url, ms = 7000) {
  const r = await withTimeout(fetch(url, { cache:'no-store', mode:'cors' }), ms, '시세');
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}
async function getText(url, ms = 20000) {
  const r = await withTimeout(fetch(url, { cache:'no-store', mode:'cors' }), ms, '프록시');
  if (!r.ok) throw Object.assign(new Error('HTTP ' + r.status), { status:r.status });
  return r.text();
}

/* r.jina.ai 프록시 큐 — 분당 20회 제한을 넘지 않게 직렬 처리 */
const jina = { q: [], busy:false, lastAt:0, cool:0 };
function jinaFetch(url, timeout = 22000, front = false) {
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
    }
    job.reject(e);
  } finally {
    jina.busy = false;
    setTimeout(pumpJina, 30);
  }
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
const CNBC_EXTRA = { '@GC.1':'_goldf', '@SI.1':'_silverf', 'CNY=':'usdcny', '.KS11':'_ks11', '.KQ11':'_kq11', '.KS200':'_ks200' };
Object.entries(CNBC_EXTRA).forEach(([k, id]) => { CNBC_MAP[k] = id; });
const CNBC_SYMBOLS = Object.keys(CNBC_MAP);
const CNBC_URL = () => 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
  encodeURIComponent(CNBC_SYMBOLS.join('|')) +
  '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';

async function loadCnbc() {
  const j = await getJSON(CNBC_URL(), 7000);
  const list = j?.FormattedQuoteResult?.FormattedQuote;
  if (!Array.isArray(list) || !list.length) throw new Error('CNBC 응답 없음');
  const pos = (v) => { const n = num(v); return n > 0 ? n : NaN; };
  let ok = 0;
  for (const q of list) {
    const id = CNBC_MAP[q.symbol];
    if (!id || q.code !== 0) continue;
    const p = num(q.last);
    if (!(p > 0)) continue;
    const c = num(q.change);
    const pc = num(q.change_pct);
    // CNBC의 previous_day_closing은 종목에 따라 어긋나서, 등락폭으로 역산하는 편이 정확하다
    const prev = isNum(c) ? p - c : num(q.previous_day_closing);
    const raw = q.last_time || '';
    const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(raw);
    const ts = dateOnly ? null : (() => { const d = new Date(String(raw).replace(/([+-]\d{2})(\d{2})$/, '$1:$2')); return isNaN(d) ? null : d.getTime(); })();
    state.quotes[id] = {
      p, prev: isNum(prev) ? prev : NaN,
      c: isNum(c) ? c : (isNum(prev) ? p - prev : NaN),
      pc: isNum(pc) ? pc : (isNum(prev) && prev ? (p / prev - 1) * 100 : NaN),
      open: pos(q.open), high: pos(q.high), low: pos(q.low),
      ts, src: 'CNBC', delayed: q.realTime === 'false',
      mst: q.curmktstatus || '',
    };
    ok++;
  }
  if (!ok) throw new Error('CNBC 유효 시세 없음');
  deriveFx();
  patchMetalChange();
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
      id = it ? it.id : ('kx:' + code);
    }
    if (!id) continue;
    const p = num(d.closePriceRaw ?? d.closePrice);
    if (!(p > 0)) continue;
    const cRaw = num(d.compareToPreviousClosePriceRaw ?? d.compareToPreviousClosePrice);
    const signCode = d.compareToPreviousPrice?.code;      // 1 하락 · 2 상승 · 3 보합
    const c = signCode === '1' ? -Math.abs(cRaw) : signCode === '2' ? Math.abs(cRaw) : (isNum(cRaw) ? cRaw : 0);
    const pc = num(d.fluctuationsRatioRaw ?? d.fluctuationsRatio);
    const prev = isNum(c) ? p - c : NaN;
    const lt = d.localTradedAt ? new Date(d.localTradedAt).getTime() : Date.now();
    state.quotes[id] = {
      p, c, pc: (signCode === '1' ? -Math.abs(pc) : signCode === '2' ? Math.abs(pc) : pc),
      prev, open: num(d.openPriceRaw ?? d.openPrice), high: num(d.highPriceRaw ?? d.highPrice), low: num(d.lowPriceRaw ?? d.lowPrice),
      vol: num(d.accumulatedTradingVolumeRaw ?? d.accumulatedTradingVolume),
      ts: isNaN(lt) ? Date.now() : lt, src: '네이버', delayed: false,
      mst: d.marketStatus || '',
    };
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

/* ── 소스 3. 코인 ─────────────────────────────────────── */
const coinState = { mode:'upbit', bithumbUntil:0, usdUntil:0 };

async function loadCoins() {
  const markets = Object.values(COIN_KRW).map(c => 'KRW-' + c);
  let done = false;
  if (coinState.mode === 'upbit') {
    try {
      const j = await getJSON('https://api.upbit.com/v1/ticker?markets=' + markets.join(','), 6000);
      if (Array.isArray(j) && j.length) {
        for (const t of j) {
          const code = String(t.market || '').replace('KRW-', '');
          const id = Object.keys(COIN_KRW).find(k => COIN_KRW[k] === code);
          if (!id) continue;
          state.quotes[id] = {
            p: num(t.trade_price), c: num(t.signed_change_price), pc: num(t.signed_change_rate) * 100,
            prev: num(t.prev_closing_price), open: num(t.opening_price), high: num(t.high_price), low: num(t.low_price),
            vol: num(t.acc_trade_volume_24h), ts: num(t.trade_timestamp) || Date.now(),
            src:'업비트', delayed:false, mst:'24H',
          };
        }
        done = true;
      }
    } catch (e) {
      coinState.mode = 'bithumb';
      coinState.bithumbUntil = Date.now() + 180000;
    }
  }
  if (!done && Date.now() > (coinState.bithumbUntil - 150000)) {
    // 빗썸 개별 시세 (ALL_KRW는 170KB라 개별 호출)
    if (Date.now() > coinState.bithumbUntil) coinState.mode = 'upbit';
    const jobs = Object.entries(COIN_KRW).map(async ([id, sym]) => {
      const j = await getJSON(`https://api.bithumb.com/public/ticker/${sym}_KRW`, 6000);
      const d = j && j.data;
      const p = num(d?.closing_price);
      if (!(p > 0)) return false;
      const prev = num(d.prev_closing_price);
      state.quotes[id] = {
        p, c: isNum(prev) ? p - prev : NaN,
        pc: isNum(prev) && prev ? (p / prev - 1) * 100 : NaN,
        prev, open: num(d.opening_price), high: num(d.max_price), low: num(d.min_price),
        vol: num(d.units_traded_24H), ts: num(d.date) || Date.now(),
        src:'빗썸', delayed:false, mst:'24H',
      };
      return true;
    });
    const r = await Promise.allSettled(jobs);
    done = r.some(x => x.status === 'fulfilled' && x.value);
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
  if (!done && !Object.keys(state.quotes).some(k => COIN_KRW[k])) throw new Error('코인 시세 실패');
}

/* ── 소스 4. 금·은 현물 ───────────────────────────────── */
async function loadMetals() {
  const jobs = [['gold','XAU'], ['silver','XAG']].map(async ([id, sym]) => {
    const j = await getJSON(`https://api.gold-api.com/price/${sym}`, 6000);
    const p = num(j?.price);
    if (!(p > 0)) return false;
    const old = state.quotes[id];
    const ts = j.updatedAt ? new Date(j.updatedAt).getTime() : Date.now();
    // 등락은 COMEX 선물(같은 방향)에서 가져온다
    const ref = futRef(id === 'gold' ? '_goldf' : '_silverf');
    state.quotes[id] = {
      p,
      c: isNum(ref.c) ? ref.c : (old && isNum(old.prev) ? p - old.prev : NaN),
      pc: isNum(ref.pc) ? ref.pc : (old ? old.pc : NaN),
      prev: old && isNum(old.p) ? old.p : NaN,
      open: NaN, high: NaN, low: NaN,
      ts: isNaN(ts) ? Date.now() : ts, src:'gold-api', delayed:false, mst:'24H',
      futPct: isNum(ref.pc) ? ref.pc : NaN,
    };
    return true;
  });
  const r = await Promise.allSettled(jobs);
  patchMetalChange();
  if (!r.some(x => x.status === 'fulfilled' && x.value)) throw new Error('귀금속 시세 실패');
}
/* 금·은: COMEX 선물 등락률로 현물 등락을 보정 (둘은 거의 같이 움직인다) */
function patchMetalChange() {
  for (const [id, hid] of [['gold','_goldf'], ['silver','_silverf']]) {
    const q = state.quotes[id], f = state.quotes[hid];
    if (!q || !f || !isNum(f.pc) || !(q.p > 0)) continue;
    q.pc = f.pc;
    q.c = (q.p * f.pc) / 100;
    if (!(q.prev > 0)) q.prev = q.p - q.c;
  }
}

/* 금·은 등락 참조용 COMEX 선물 */
function futRef(id) {
  const q = state.quotes[id];
  return q ? { c: q.c, pc: q.pc } : { c: NaN, pc: NaN };
}

/* ── 소스 5. Yahoo 스파크 (스파크라인 + 폴백) ──────────── */
const sparkFetched = { at: 0 };
async function loadSparks() {
  const list = Object.values(YSYM).filter(s => s && !/^(BTC|ETH|XRP|SOL|DOGE|USDT)-USD$/.test(s)
    && !['JPYKRW=X','EURKRW=X','CNYKRW=X'].includes(s));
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
        const id = Object.keys(YSYM).find(k => YSYM[k] === row.symbol);
        if (!id) continue;
        if (closes.length > 2) state.sparks[id] = closes;
        // 폴백 시세: 네이버·CNBC가 아직 못 채운 경우에만
        if (!state.quotes[id] && isNum(meta.regularMarketPrice)) {
          const prev = num(meta.chartPreviousClose) || num(meta.previousClose);
          state.quotes[id] = {
            p: meta.regularMarketPrice,
            c: isNum(prev) ? meta.regularMarketPrice - prev : NaN,
            pc: isNum(meta.regularMarketChangePercent) ? meta.regularMarketChangePercent : NaN,
            prev, open: NaN,
            high: num(meta.regularMarketDayHigh) > 0 ? num(meta.regularMarketDayHigh) : NaN,
            low: num(meta.regularMarketDayLow) > 0 ? num(meta.regularMarketDayLow) : NaN,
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
    const today = ymd(now);
    const kind = job.item.src === 'nidx' ? 'index' : 'item';
    const url = `https://api.stock.naver.com/chart/domestic/${kind}/${job.item.key}/minute?startDateTime=${today}0900&endDateTime=${today}1530`;
    const txt = await jinaFetch(url, 22000);
    const arr = parseJsonText(txt, '[{');
    const vals = Array.isArray(arr) ? arr.map(d => num(d.currentPrice)).filter(isNum) : [];
    if (vals.length > 2) {
      state.sparks[job.id] = downsample(vals, 40);
      state.sparkAt = state.sparkAt || {};
      state.sparkAt[job.id] = Date.now();
    }
  } catch (_) { /* 스파크 없으면 폴백 유지 */ }
  finally { sparkReq.busy = false; setTimeout(pumpSpark, 2500); }
}
function downsample(arr, n) {
  if (arr.length <= n) return arr.slice();
  const out = [];
  const step = (arr.length - 1) / (n - 1);
  for (let i = 0; i < n; i++) out.push(arr[Math.round(i * step)]);
  return out;
}

/* ── 파생 환율 ────────────────────────────────────────── */
function deriveFx() {
  const usdkrw = state.quotes.usdkrw, usdjpy = state.quotes.usdjpy,
        eurusd = state.quotes.eurusd, usdcny = state.quotes.usdcny;
  const set = (id, p, prev) => {
    if (!(p > 0)) return;
    state.quotes[id] = {
      p, prev, c: isNum(prev) && prev ? p - prev : NaN,
      pc: isNum(prev) && prev ? (p / prev - 1) * 100 : NaN,
      open: NaN, high: NaN, low: NaN, ts: Date.now(), src:'계산', delayed:false, mst:'24H',
    };
  };
  if (usdkrw && usdkrw.p > 0 && usdjpy && usdjpy.p > 0) {
    set('jpy100', (100 * usdkrw.p) / usdjpy.p,
      (usdkrw.prev > 0 && usdjpy.prev > 0) ? (100 * usdkrw.prev) / usdjpy.prev : NaN);
  }
  if (usdkrw && usdkrw.p > 0 && eurusd && eurusd.p > 0) {
    set('eurkrw', eurusd.p * usdkrw.p,
      (eurusd.prev > 0 && usdkrw.prev > 0) ? eurusd.prev * usdkrw.prev : NaN);
  }
  if (usdkrw && usdkrw.p > 0 && usdcny && usdcny.p > 0) {
    set('cnykrw', usdkrw.p / usdcny.p,
      (usdkrw.prev > 0 && usdcny.prev > 0) ? usdkrw.prev / usdcny.prev : NaN);
  }
}

/* ── 마지막 시세 캐시 (즉시 그리기) ───────────────────── */
let __cacheAt = 0;
function saveCache() {
  const now = Date.now();
  if (now - __cacheAt < 8000) return;
  __cacheAt = now;
  try { LS.set(KEY.cache, { t: now, quotes: state.quotes, usd: state.usd, sparks: state.sparks, sparkAt: state.sparkAt }); } catch (_) {}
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
  coin:    { last:0, min:0,     lock:false, fails:0, next:0 },
  metals:  { last:0, min:25000, lock:false, fails:0, next:0 },
  nstk:    { last:0, min:10000, lock:false, fails:0, next:0 },
  nidx:    { last:0, min:20000, lock:false, fails:0, next:0 },
  spark:   { last:0, min:120000,lock:false, fails:0, next:0 },
};
let tickCount = 0;

function refreshMs() {
  return state.settings.refresh === 0 ? 0 : Math.max(3000, state.settings.refresh);
}
function run(key, fn, force) {
  const s = SRC[key];
  if (s.lock) return;
  const now = Date.now();
  if (now < s.next) return;
  if (state.settings.refresh === 0 && !force) return;          // 수동 모드
  const floor = (key === 'cnbc' || key === 'coin') ? refreshMs() : s.min;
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

  run('cnbc', () => loadCnbc(), force);
  run('coin', () => loadCoins(), force);
  run('metals', () => loadMetals(), force);

  const krCodes = allItems().filter(it => it.src === 'nstk').map(it => it.key);
  if (krCodes.length) run('nstk', () => loadNaverStocks(krCodes.slice(0, 24)), force);
  const krIdx = allItems().filter(it => it.src === 'nidx').map(it => it.key);
  if (krIdx.length) run('nidx', () => loadNaverIdx(krIdx), force);

  if (force || Date.now() - sparkFetched.at > SRC.spark.min) run('spark', () => loadSparks(), force);

  // 보이는 국내 종목 스파크라인 (천천히 채움)
  const list = visibleItems();
  list.filter(it => it.src === 'nstk' || it.src === 'nidx').slice(0, 14).forEach(it => queueKrSpark(it));

  paint();
  saveCache();
}

/* ── 렌더: 탭 ─────────────────────────────────────────── */
function allItems() {
  return ITEMS.concat(Object.values(state.custom));
}
function itemById(id) {
  return ITEMS.find(i => i.id === id) || state.custom[id] || null;
}
function watched() {
  return state.watch.map(id => itemById(id)).filter(Boolean);
}
function visibleItems() {
  if (state.tab === 'watch') return watched();
  const out = [];
  for (const it of allItems()) {
    if (it.cat === state.tab) { out.push(it); continue; }
    if (it.also && it.also.includes(state.tab)) {
      // 같은 종목이 다른 탭에도 나오면 사본 표시(선물 탭의 코스피200)
      out.push(Object.assign({}, it, { dupOf: it.id }));
    }
  }
  return out;
}
function buildTabs() {
  const el = $('#tabs');
  el.innerHTML = CATS.map(c =>
    `<button class="tab ${c.id === state.tab ? 'on' : ''}" data-tab="${c.id}" type="button">${c.icon} ${c.label}</button>`
  ).join('');
  el.onclick = (e) => {
    const b = e.target.closest('[data-tab]');
    if (!b) return;
    state.tab = b.dataset.tab;
    setNav(state.tab === 'watch' ? 'watch' : 'market');
    buildTabs();
    renderList();
    const on = el.querySelector('.tab.on');
    if (on) on.scrollIntoView({ inline:'center', block:'nearest', behavior:'smooth' });
  };
}

/* ── 렌더: 목록 ───────────────────────────────────────── */
const rowsById = {};   // id → [row 요소 …]

function renderList() {
  const host = $('#list');
  for (const k of Object.keys(rowsById)) delete rowsById[k];
  const items = visibleItems();

  if (!items.length) {
    host.innerHTML = `<div class="sempty">아직 관심종목이 없어요.<br><b>검색</b>에서 종목을 찾아 ⭐를 눌러 담아보세요.</div>`;
    return;
  }

  const groups = [];
  if (state.tab === 'watch') {
    groups.push({ title:'⭐ 내 관심종목', items });
  } else {
    const cat = CATS.find(c => c.id === state.tab);
    groups.push({ title:`${cat.icon} ${cat.label}`, items });
  }

  let html = '';
  for (const g of groups) {
    html += `<div class="sec"><span>${g.title}</span><em>${g.items.length}</em></div>`;
    html += g.items.map(it => rowHtml(it)).join('');
  }
  html += `<div class="listfoot">국내는 네이버 금융(한국거래소), 해외는 CNBC, 코인은 업비트·빗썸 기준이에요.<br>시세는 참고용이며 투자 판단의 책임은 본인에게 있습니다.</div>`;
  host.innerHTML = html;

  $$('.row', host).forEach(el => {
    const id = el.dataset.id;
    (rowsById[id] = rowsById[id] || []).push(el);
  });
  $$('.row', host).forEach(el => {
    el.addEventListener('click', () => openSheet(el.dataset.id));
  });
  paint();
}

function rowHtml(it) {
  const q = state.quotes[it.id];
  const ch = changePair(it, q);
  const badge = it.badge || 'ETC';
  const badgeCls = { KRX:'kr', US:'us', FUT:'fut', COIN:'coin', BOND:'bond', CMD:'cmd', FX:'kr', JP:'us', HK:'us', CN:'us', EU:'us', ETC:'' }[badge] || '';
  const isKrWon = it.mk === 'KR';
  const stateTag = isKrWon ? '' : '';
  return `<button class="row" data-id="${it.id}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${it.ko}</span></div>
      <div class="r-meta">
        <span class="badge ${badgeCls}">${badge}</span>
        <span class="r-tk">${it.tk}</span>
        <span class="r-state ${marketState(it).cls}">${marketState(it).label}</span>
      </div>
    </div>
    <div class="r-spark" data-spark="${it.id}"></div>
    <div class="r-price">
      <span class="px ${ch.cls}">${pricePlainHTML(it, q)}</span>
      <span class="chg ${ch.cls}"><i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}</span>
    </div>
  </button>`;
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
    for (const el of els) {
      const px = el.querySelector('.px');
      const cg = el.querySelector('.chg');
      if (px) { px.innerHTML = pricePlainHTML(it, q); px.className = 'px ' + ch.cls; }
      if (cg) {
        cg.className = 'chg ' + ch.cls;
        cg.innerHTML = `<i>${ch.abs}</i>${ch.pct ? `<em class="pct">${ch.pct}</em>` : ''}`;
      }
      const sp = el.querySelector('[data-spark]');
      if (sp) {
        const vals = state.sparks[id];
        sp.innerHTML = (vals && vals.length > 2) ? sparkSvg(vals, ch.cls) : '';
      }
    }
  }
  updateStatus();
  if (sheetOpen) updateSheet();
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
    if (state.settings.refresh === 0) cd.textContent = '';
    else {
      const left = Math.max(0, Math.ceil((nextTickAt - Date.now()) / 1000));
      cd.textContent = `${left}초 후 갱신`;
    }
  }
}

/* ── 상세 시트 ────────────────────────────────────────── */
let sheetOpen = false;
let sheetId = null;
const CH = { range:'1D', pts:[], prev:null, item:null, busy:false, cache:new Map() };

function openSheet(id) {
  const it = itemById(id);
  if (!it) return;
  sheetId = id;
  CH.item = it; CH.range = '1D'; CH.pts = []; CH.prev = null;
  buildSheet(it);
  $('#backdrop').hidden = false;
  $('#sheet').hidden = false;
  requestAnimationFrame(() => {
    $('#backdrop').classList.add('on');
    $('#sheet').classList.add('open');
  });
  document.body.style.overflow = 'hidden';
  sheetOpen = true;
  loadChart(it, '1D');
}
function closeSheet() {
  sheetOpen = false; sheetId = null;
  $('#sheet').classList.remove('open');
  $('#backdrop').classList.remove('on');
  document.body.style.overflow = '';
  setTimeout(() => {
    if (!sheetOpen) { $('#sheet').hidden = true; $('#backdrop').hidden = true; }
  }, 320);
}

function buildSheet(it) {
  const q = state.quotes[it.id] || {};
  const inWatch = state.watch.includes(it.id);
  const st = marketState(it);
  const badge = it.badge || 'ETC';
  const badgeCls = { KRX:'kr', US:'us', FUT:'fut', COIN:'coin', BOND:'bond', CMD:'cmd', FX:'kr' }[badge] || '';
  $('#sheetScroll').innerHTML = `
    <div class="d-head">
      <div class="d-title">
        <div class="d-name">${it.ko} <span class="badge ${badgeCls}">${badge}</span></div>
        <div class="d-sub">${it.tk}${it.en && it.en !== it.tk ? ' · ' + it.en : ''}${it.custom ? ' · 검색으로 추가' : ''}</div>
      </div>
      <div class="d-acts">
        <button class="starbtn ${inWatch ? 'on' : ''}" id="starBtn" type="button" aria-label="관심종목 ${inWatch ? '빼기' : '담기'}">
          <svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 4.6l2.3 4.7 5.2.75-3.75 3.65.9 5.15L12 16.4l-4.65 2.45.9-5.15L4.5 10.05l5.2-.75z" fill="${inWatch ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>
        </button>
        <button class="closebtn" id="sheetClose" type="button" aria-label="닫기">
          <svg viewBox="0 0 24 24" width="18" height="18"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
        </button>
      </div>
    </div>

    <div class="d-price" id="dPrice"></div>
    <div class="dayrange" id="dRange"></div>

    <div class="chartcard">
      <div class="periods" id="periods">
        ${['1D','1W','1M','3M','1Y'].map(r => `<button type="button" data-r="${r}" class="${r === CH.range ? 'on' : ''}">${r}</button>`).join('')}
      </div>
      <div class="chart" id="chartWrap"><div class="chart-empty">불러오는 중…</div></div>
      <div class="chart-foot"><span id="chartSrc">불러오는 중…</span><span id="chartRange"></span></div>
    </div>

    <div class="stats" id="dStats"></div>
    <div id="dExtra"></div>
    <p class="d-note" id="dNote"></p>
  `;

  $('#sheetClose').onclick = closeSheet;
  $('#starBtn').onclick = () => toggleWatch(it.id);
  $('#periods').onclick = (e) => {
    const b = e.target.closest('[data-r]');
    if (!b) return;
    $$('#periods button').forEach(x => x.classList.toggle('on', x === b));
    CH.range = b.dataset.r;
    loadChart(it, CH.range);
  };
  updateSheet();
}

function updateSheet() {
  const it = CH.item;
  if (!it || !sheetOpen) return;
  const q = state.quotes[it.id] || {};
  const st = marketState(it);
  const ch = changePair(it, q);

  const priceEl = $('#dPrice');
  if (priceEl) {
    const cur = it.unit === 'KRW' ? '원' : it.unit === 'PCT' ? '%' : it.unit.startsWith('USD') ? '달러' : '';
    const chip = `<span class="d-chip ${ch.cls}">${ch.abs}${ch.pct ? `<em style="font-weight:750;opacity:.8">${ch.pct}</em>` : ''}</span>`;
    priceEl.innerHTML = `
      <div class="d-px-row">
        <b class="d-px ${ch.cls}">${isNum(q.p) ? (PRE[it.unit] || '') + fmt(q.p, it.dp) : '–'}</b>
        <span class="d-cur">${cur}</span>
      </div>
      <div class="d-chg">
        ${chip}
        <span class="d-state"><i></i>${st.label}</span>
      </div>`;
  }

  const rangeEl = $('#dRange');
  if (rangeEl) {
    const hi = q.high, lo = q.low;
    if (isNum(hi) && isNum(lo) && hi > lo && isNum(q.p)) {
      const p = Math.min(100, Math.max(0, ((q.p - lo) / (hi - lo)) * 100));
      rangeEl.innerHTML = `
        <div class="dr-top"><span>저가 ${pricePlain(it, lo)}</span><span>고가 ${pricePlain(it, hi)}</span></div>
        <div class="dr-bar"><span class="dr-dot" style="left:${p.toFixed(1)}%"></span></div>`;
    } else rangeEl.innerHTML = '';
  }

  const stEl = $('#dStats');
  if (stEl) {
    const cells = [];
    const add = (k, v) => cells.push(`<div class="stat"><div class="k">${k}</div><div class="v">${v}</div></div>`);
    if (it.unit === 'PCT') {
      add('전일 종가', isNum(q.prev) ? fmt(q.prev, 3) + '%' : '–');
      add('전일 대비', isNum(q.c) ? `${q.c > 0 ? '+' : ''}${(q.c * 100).toFixed(1)}bp` : '–');
    } else {
      add('전일 종가', isNum(q.prev) ? pricePlain(it, q.prev) : '–');
      add('전일 대비', isNum(q.c) ? signedPrice(it, q.c) : '–');
    }
    if (isNum(q.open)) add('시가', pricePlain(it, q.open));
    add('고가', isNum(q.high) ? pricePlain(it, q.high) : '–');
    add('저가', isNum(q.low) ? pricePlain(it, q.low) : '–');
    if (isNum(q.vol)) add('거래량', fmtVol(q.vol));
    if (isNum(q.w52h)) add('52주 최고', pricePlain(it, q.w52h));
    if (isNum(q.w52l)) add('52주 최저', pricePlain(it, q.w52l));
    add('출처', q.src || '–');
    add('갱신', q.ts ? mdhm(q.ts) : (state.lastOk ? mdhm(state.lastOk.getTime()) : '–'));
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
      const usd = state.usd[it.id];
      const fx = state.quotes.usdkrw?.p;
      if (usd && isNum(usd.p) && fx && isNum(q.p)) {
        const kimp = (q.p / (usd.p * fx) - 1) * 100;
        bits.push(`<div class="kimp"><span class="k">김치프리미엄 <b class="${dirOf(kimp)}">${pctText(kimp)}</b></span><span class="k">달러 환산 <b>$${fmt(usd.p, 2)}</b></span></div>`);
      }
    }
    extra.innerHTML = bits.join('');
  }

  const note = $('#dNote');
  if (note) {
    const parts = [];
    if (it.id === 'gold' || it.id === 'silver') parts.push('<b>금·은은 국제 현물($/oz) 기준</b>이고 등락률·차트는 COMEX 선물 시세를 참고해요.');
    if (it.cat === 'coin') parts.push('코인 원화 시세는 업비트(막히면 빗썸) 기준, 김치프리미엄은 코인베이스 달러 × 원/달러로 계산해요.');
    if (it.src === 'nstk' || it.src === 'nidx') parts.push('국내 시세는 네이버 금융(한국거래소 기준)에서 받아와요.');
    if (it.src === 'cnbc') parts.push('해외 시세는 CNBC Quote 기준이며, 장 마감 뒤에는 마지막 거래가가 표시돼요.');
    if (it.unit === 'PCT') parts.push('금리는 %로 표시하고, 등락은 bp(1bp=0.01%p)로 보여줘요.');
    parts.push('시세는 참고용이며 투자 판단의 책임은 본인에게 있어요.');
    note.innerHTML = parts.join(' ');
  }
}

function toggleWatch(id) {
  const i = state.watch.indexOf(id);
  if (i >= 0) state.watch.splice(i, 1);
  else state.watch.unshift(id);
  LS.set(KEY.watch, state.watch);
  const star = $('#starBtn');
  if (star) {
    star.classList.toggle('on', state.watch.includes(id));
    star.querySelector('path').setAttribute('fill', state.watch.includes(id) ? 'currentColor' : 'none');
  }
  $('#watchCount') && ($('#watchCount').textContent = state.watch.length);
  if (state.tab === 'watch' || state.nav !== 'market') { /* 목록은 아래에서 다시 */ }
  renderList();
  toast(state.watch.includes(id) ? '관심종목에 담았어요 ⭐' : '관심종목에서 뺐어요');
}

/* ── 차트 ─────────────────────────────────────────────── */
const cacheGet = (k) => { const v = CH.cache.get(k); return v && Date.now() < v.exp ? v.data : null; };
const cachePut = (k, data, ttl) => { CH.cache.set(k, { data, exp: Date.now() + ttl }); };

async function chartData(it, range) {
  const key = `${it.id}|${range}`;
  const hit = cacheGet(key);
  if (hit) return hit;
  let out = null;
  try {
    if (it.src === 'nidx' || it.src === 'nstk') out = await naverChart(it, range);
    else if (it.cat === 'coin') out = await bithumbChart(it, range);
    else out = await yahooChart(it, range);
  } catch (e) {
    state.lastChartErr = 'primary: ' + ((e && e.message) || e);
    if (it.src === 'nidx' || it.src === 'nstk') out = await yahooChart(it, range).catch(() => null);
    else throw e;
  }
  if (out && out.pts && out.pts.length > 1) cachePut(key, out, range === '1D' ? 55000 : 600000);
  return out;
}

function ymd(d) { return `${d.getFullYear()}${String(d.getMonth()+1).padStart(2,'0')}${String(d.getDate()).padStart(2,'0')}`; }
function addDays(d, n) { const x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }

async function naverChart(it, range) {
  const kind = it.src === 'nidx' ? 'index' : 'item';
  const today = new Date();
  if (range === '1D' || range === '1W') {
    const back = range === '1D' ? 0 : 7;
    const from = ymd(addDays(today, -back));
    const to = ymd(today);
    const url = `https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/minute?startDateTime=${from}0900&endDateTime=${to}1530`;
    const txt = await jinaFetch(url, 22000, true);
    const arr = parseJsonText(txt, '[{');
    if (!Array.isArray(arr) || !arr.length) throw new Error('분봉 없음');
    let pts = arr.map(d => {
      const s = String(d.localDateTime || '');
      return { t: msKst(+s.slice(0,4), +s.slice(4,6), +s.slice(6,8), +s.slice(8,10), +s.slice(10,12)), v: num(d.currentPrice) };
    }).filter(p => isNum(p.v));
    if (range === '1D') {
      const lastDay = String(arr[arr.length-1].localDateTime || '').slice(0,8);
      pts = pts.filter(p => ymd(new Date(p.t)) === `${lastDay.slice(0,4)}${lastDay.slice(4,6)}${lastDay.slice(6,8)}`);
      if (pts.length < 2) {
        const from2 = ymd(addDays(today, -6));
        const txt2 = await jinaFetch(`https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/minute?startDateTime=${from2}0900&endDateTime=${ymd(today)}1530`, 22000, true);
        const arr2 = parseJsonText(txt2, '[{');
        const lastDay2 = String(arr2[arr2.length-1].localDateTime).slice(0,8);
        pts = arr2.filter(d => String(d.localDateTime).slice(0,8) === lastDay2).map(d => {
          const s = String(d.localDateTime);
          return { t: msKst(+s.slice(0,4), +s.slice(4,6), +s.slice(6,8), +s.slice(8,10), +s.slice(10,12)), v: num(d.currentPrice) };
        }).filter(p => isNum(p.v));
      }
    } else {
      pts = downsample(pts, 140);
    }
    return { pts, prev: state.quotes[it.id]?.prev ?? null, src:'네이버 분봉' };
  }
  const days = { '1M':40, '3M':100, '1Y':380 }[range] || 40;
  const url = `https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/day?startDateTime=${ymd(addDays(today, -days))}&endDateTime=${ymd(today)}`;
  const txt = await jinaFetch(url, 22000, true);
  const arr = parseJsonText(txt, '[{');
  if (!Array.isArray(arr) || !arr.length) throw new Error('일봉 없음');
  const pts = arr.map(d => {
    const s = String(d.localDate || '');
    return { t: msKst(+s.slice(0,4), +s.slice(4,6), +s.slice(6,8)), v: num(d.closePrice) };
  }).filter(p => isNum(p.v));
  return { pts, prev: null, src:'네이버 일봉' };
}

async function bithumbChart(it, range) {
  const unit = (range === '1D' || range === '1W') ? '1h' : '24h';
  const sym = COIN_KRW[it.id] || 'BTC';
  const j = await getJSON(`https://api.bithumb.com/public/candlestick/${sym}_KRW/${unit}`, 8000);
  const arr = j?.data;
  if (!Array.isArray(arr) || !arr.length) throw new Error('캔들 없음');
  let pts = arr.map(d => ({ t: +d[0], v: num(d[2]) })).filter(p => isNum(p.v)).sort((a,b) => a.t - b.t);
  const span = { '1D':86400e3, '1W':7*86400e3, '1M':30*86400e3, '3M':95*86400e3, '1Y':365*86400e3 }[range];
  const cut = Date.now() - span;
  const sub = pts.filter(p => p.t >= cut);
  pts = range === '1D' ? (sub.length > 2 ? sub : pts.slice(-24)) : (sub.length > 2 ? sub : pts);
  if (range === '1M' || range === '3M' || range === '1Y') pts = pts.slice(-Math.min(pts.length, range === '1M' ? 31 : range === '3M' ? 95 : 200));
  return { pts, prev: state.quotes[it.id]?.prev ?? null, src:'빗썸 캔들' };
}

async function yahooChart(it, range) {
  let sym = YSYM[it.id] || it.key;
  if (!sym) throw new Error('차트 미지원');
  const map = { '1D':['1d','5m'], '1W':['5d','30m'], '1M':['1mo','1d'], '3M':['3mo','1d'], '1Y':['1y','1d'] }[range] || ['1d','5m'];
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=${map[0]}&interval=${map[1]}&includePrePost=false`;
  const txt = await jinaFetch(url, 22000, true);
  const j = parseJsonText(txt, '{"chart"');
  const r = j?.chart?.result?.[0];
  if (!r || !r.timestamp) throw new Error('차트 없음');
  const closes = r.indicators?.quote?.[0]?.close || [];
  const pts = [];
  r.timestamp.forEach((t, i) => { const v = closes[i]; if (isNum(v)) pts.push({ t: t * 1000, v }); });
  if (pts.length < 2) throw new Error('차트 데이터 없음');
  const pv = num(r.meta?.chartPreviousClose);
  return { pts, prev: isNum(pv) ? pv : null, src:'Yahoo Finance', meta: r.meta || null };
}

async function loadChart(it, range) {
  CH.item = it; CH.range = range; CH.busy = true;
  const wrap = $('#chartWrap');
  if (wrap) wrap.innerHTML = `<div class="chart-empty"><span class="spinner" style="display:inline-block"></span> 차트 불러오는 중…</div>`;
  let data = null, err = null;
  try { data = await chartData(it, range); } catch (e) { err = e; state.lastChartErr = (e && e.message) || String(e); }
  if (!sheetOpen || CH.item?.id !== it.id || CH.range !== range) return;
  CH.busy = false;
  if (!data || !data.pts || data.pts.length < 2) {
    const noChart = err && /미지원/.test(err.message || '');
    if (wrap) {
      wrap.innerHTML = noChart
        ? `<div class="chart-empty">이 종목은 차트를 제공하지 않아요</div>`
        : `<div class="chart-empty" style="display:flex;flex-direction:column;gap:10px;align-items:center;justify-content:center">
             <span>차트를 불러오지 못했어요</span>
             <button class="ghost" id="chartRetry" type="button" style="padding:6px 14px">다시 시도</button>
           </div>`;
      const rb = $('#chartRetry');
      if (rb) rb.onclick = () => loadChart(it, range);
    }
    $('#chartSrc') && ($('#chartSrc').textContent = noChart ? '차트 없음' : '불러오기 실패');
    return;
  }
  CH.pts = data.pts; CH.prev = data.prev;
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
  const src = $('#chartSrc');
  if (src) src.textContent = `${data.src} · ${CH.pts.length}개`;
  const rl = $('#chartRange');
  if (rl) {
    const a = CH.pts[0].t, b = CH.pts[CH.pts.length-1].t;
    rl.textContent = range === '1D' ? `${hm(a)} ~ ${hm(b)} KST` : `${md(a)} ~ ${md(b)}`;
  }
  drawChart();
}

function drawChart() {
  const wrap = $('#chartWrap');
  if (!wrap) return;
  const pts = CH.pts;
  if (!pts || pts.length < 2) return;
  const W = Math.max(220, wrap.clientWidth || 320);
  const H = wrap.clientHeight || 186;
  const padT = 12, padB = 16;
  const vals = pts.map(p => p.v);
  let min = Math.min(...vals), max = Math.max(...vals);
  const prev = CH.prev;
  if (CH.range === '1D' && isNum(prev) && prev > 0) { min = Math.min(min, prev); max = Math.max(max, prev); }
  if (max - min < 1e-9) { min -= 1; max += 1; }
  const span = max - min;
  const xOf = (i) => (i / (pts.length - 1)) * W;
  const yOf = (v) => padT + (1 - (v - min) / span) * (H - padT - padB);
  const trend = pts[pts.length-1].v >= pts[0].v ? 'up' : 'down';
  const col = trend === 'up' ? cssVar('--up') : cssVar('--down');
  const colVar = trend === 'up' ? 'var(--up)' : 'var(--down)';

  let line = '';
  for (let i = 0; i < pts.length; i++) line += (i ? 'L' : 'M') + xOf(i).toFixed(2) + ' ' + yOf(pts[i].v).toFixed(2);
  const area = `${line} L ${W} ${H - padB} L 0 ${H - padB} Z`;

  const maxV = Math.max(...vals), minV = Math.min(...vals);
  const xLabels = [0, Math.floor((pts.length-1)/2), pts.length-1];
  const xTxt = xLabels.map(i => {
    const t = pts[i].t;
    return CH.range === '1D' ? hm(t) : md(t);
  });

  let svg = `<defs><linearGradient id="ga" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${col}" stop-opacity=".26"/>
      <stop offset="1" stop-color="${col}" stop-opacity="0"/>
    </linearGradient></defs>`;
  svg += `<path d="${area}" fill="url(#ga)"/>`;
  if (CH.range === '1D' && isNum(prev) && prev > 0) {
    const yb = yOf(prev);
    const lbl = `전일 ${fmt(prev, CH.item?.dp ?? 2)}`;
    svg += `<line class="base" x1="0" y1="${yb.toFixed(1)}" x2="${W}" y2="${yb.toFixed(1)}"/>`;
    svg += `<rect x="0" y="${(yb - 13).toFixed(1)}" width="${(lbl.length * 5.4 + 6).toFixed(0)}" height="12" rx="3" fill="${cssVar('--card')}" opacity=".82"/>`;
    svg += `<text class="base-lb" x="3" y="${(yb - 4).toFixed(1)}">${lbl}</text>`;
  }
  svg += `<path class="line" d="${line}" style="stroke:${colVar}"/>`;
  // 가격 라벨 (오른쪽)
  const lr = (v, y) => `<text class="hi-lb" x="${W - 2}" y="${y}" text-anchor="end">${fmt(v, CH.item?.dp ?? 2)}</text>`;
  svg += lr(maxV, padT + 8);
  svg += lr(minV, H - padB - 4);
  // 시간 라벨
  svg += xTxt.map((t, k) => {
    const anchor = k === 0 ? 'start' : k === xTxt.length - 1 ? 'end' : 'middle';
    const x = k === 0 ? 1 : k === xTxt.length - 1 ? W - 1 : W / 2;
    return `<text class="ax-lb" x="${x}" y="${H - 3}" text-anchor="${anchor}">${t}</text>`;
  }).join('');
  svg += `<circle cx="${xOf(pts.length-1).toFixed(1)}" cy="${yOf(pts[pts.length-1].v).toFixed(1)}" r="2.6" fill="${colVar}"/>`;

  wrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${svg}</svg>
    <div class="xhair" id="xhair"></div>
    <div class="xdot" id="xdot" style="color:${colVar}"></div>
    <div class="xtip" id="xtip"></div>`;

  const el = { xhair: $('#xhair', wrap), xdot: $('#xdot', wrap), xtip: $('#xtip', wrap) };
  let dragging = false;
  const show = (clientX) => {
    const rect = wrap.getBoundingClientRect();
    const px = Math.max(0, Math.min(W, clientX - rect.left));
    const idx = Math.round((px / W) * (pts.length - 1));
    const p = pts[idx];
    const x = xOf(idx), y = yOf(p.v);
    el.xhair.style.left = x + 'px'; el.xhair.style.opacity = '1';
    el.xdot.style.left = x + 'px'; el.xdot.style.top = y + 'px'; el.xdot.style.opacity = '1';
    const when = CH.range === '1D' ? `${md(p.t)} ${hm(p.t)}` : `${md(p.t)}`;
    el.xtip.innerHTML = `<b>${pricePlain(CH.item, p.v)}</b><span>${when}</span>`;
    el.xtip.style.left = Math.min(W - 46, Math.max(46, x)) + 'px';
    el.xtip.style.top = '2px';
    el.xtip.style.opacity = '1';
  };
  const hide = () => { dragging = false; el.xhair.style.opacity = '0'; el.xdot.style.opacity = '0'; el.xtip.style.opacity = '0'; };
  wrap.onpointerdown = (e) => { dragging = true; wrap.setPointerCapture?.(e.pointerId); show(e.clientX); };
  wrap.onpointermove = (e) => { if (dragging) { e.preventDefault?.(); show(e.clientX); } else if (e.pointerType === 'mouse') show(e.clientX); };
  wrap.onpointerup = hide;
  wrap.onpointercancel = hide;
  wrap.onpointerleave = hide;
}

function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || '#888';
}

/* ── 검색 ─────────────────────────────────────────────── */
const search = { q:'', seq:0, timer:null, remote:[], remoteQ:'', busy:false, kq:'' };

function matchItem(it, q) {
  const nq = norm(q);
  if (!nq) return false;
  const hay = [it.ko, it.en, it.tk, it.id, ...(it.al || [])].map(norm);
  if (hay.some(h => h.includes(nq))) return true;
  if (/^[ㄱ-ㅎ]+$/.test(q)) {
    return [it.ko, ...(it.al || [])].some(name => chosung(name).includes(q));
  }
  return false;
}

function searchCatalog(q) {
  const nq = norm(q);
  const items = allItems();
  const scored = [];
  for (const it of items) {
    const ko = norm(it.ko), tk = norm(it.tk), en = norm(it.en);
    let s = 0;
    if (ko === nq || tk === nq) s = 100;
    else if (ko.startsWith(nq) || tk.startsWith(nq)) s = 80;
    else if (ko.includes(nq) || tk.includes(nq) || en.includes(nq)) s = 60;
    else if ((it.al || []).some(a => norm(a).includes(nq))) s = 50;
    else if (/^[ㄱ-ㅎ]+$/.test(q) && ([it.ko, ...(it.al || [])].some(n => chosung(n).startsWith(q)))) s = 40;
    if (s) scored.push({ it, s });
  }
  scored.sort((a, b) => b.s - a.s);
  return scored.map(x => x.it).slice(0, 12);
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
async function searchYahoo(q) {
  const url = `https://query1.finance.yahoo.com/v1/finance/search?q=${encodeURIComponent(q)}&quotesCount=12&newsCount=0&listsCount=0&enableFuzzyQuery=true`;
  const txt = await jinaFetch(url);
  const j = parseJsonText(txt, '{"explains"');
  return (j.quotes || []).filter(x => ['EQUITY','ETF','INDEX','CRYPTOCURRENCY','FUTURE','CURRENCY'].includes(x.quoteType)).slice(0, 10);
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
  if (remoteQuery(q)) {
    html += `<div class="sgroup">해외 종목·지수·ETF</div>`;
    if (search.busy) html += `<div class="sloading"><span class="spinner"></span> 해외 종목 찾는 중…</div>`;
    else if (search.remoteQ === q && search.remote.length) {
      html += search.remote.map(x => remoteRow(x)).join('');
    } else if (search.remoteQ === q && !search.remote.length) {
      html += `<div class="sempty" style="padding:18px">해외 검색 결과가 없어요.</div>`;
    } else {
      html += `<div class="sloading"><span class="spinner"></span> 해외 종목 찾는 중…</div>`;
    }
  }
  if (!local.length && !krx.length && !remoteQuery(q)) {
    html += `<div class="sempty">‘${q}’ 검색 결과가 없어요.<br><b>티커</b>(예: AAPL)나 <b>종목코드</b>(예: 005930)로도 찾아보세요.</div>`;
  }
  body.innerHTML = html;

  body.onclick = (e) => {
    const row = e.target.closest('.row');
    if (!row) return;
    if (row.dataset.id) { openSheet(row.dataset.id); return; }
    if (row.dataset.krx) { openKrx(row.dataset.krx, row.dataset.name); return; }
    if (row.dataset.sym) { openYahoo(row.dataset.sym, row.dataset.name, row.dataset.exch, row.dataset.type); }
  };
}

function searchRowCatalog(it) {
  const q = state.quotes[it.id];
  const ch = changePair(it, q);
  const badge = it.badge || 'ETC';
  const badgeCls = { KRX:'kr', US:'us', FUT:'fut', COIN:'coin', BOND:'bond', CMD:'cmd', FX:'kr' }[badge] || '';
  return `<button class="row plain" data-id="${it.id}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${it.ko}</span></div>
      <div class="r-meta"><span class="badge ${badgeCls}">${badge}</span><span class="r-tk">${it.tk}</span></div>
    </div>
    <div class="r-price"><span class="px ${ch.cls}">${pricePlainHTML(it, q)}</span><span class="chg ${ch.cls}">${isNum(q?.pc) ? (q.pc > 0 ? '▲ ' : q.pc < 0 ? '▼ ' : '') + Math.abs(q.pc).toFixed(2) + '%' : ''}</span></div>
  </button>`;
}
function remoteRow(x) {
  const typeLabel = { EQUITY:'주식', ETF:'ETF', INDEX:'지수', CRYPTOCURRENCY:'코인', FUTURE:'선물', CURRENCY:'환율' }[x.quoteType] || '';
  const nm = x.longname || x.shortname || x.symbol;
  return `<button class="row plain" data-sym="${x.symbol}" data-name="${(x.shortname || nm).replace(/"/g,'')}" data-exch="${x.exchDisp || ''}" data-type="${x.quoteType || ''}" type="button">
    <div class="r-main">
      <div class="r-name"><span>${nm}</span></div>
      <div class="r-meta"><span class="badge us">${typeLabel}</span><span class="r-tk">${x.symbol}</span><span>${x.exchDisp || ''}</span></div>
    </div>
    <div class="r-price"><span class="px" style="font-size:13px;color:var(--tx-2)">${x.symbol}</span></div>
  </button>`;
}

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

function onSearchInput(v) {
  search.q = v;
  $('#clearSearch').hidden = !v;
  clearTimeout(search.timer);
  renderSearch();
  const q = v.trim();
  if (!q || !remoteQuery(q) || q.length < 2) return;
  search.timer = setTimeout(async () => {
    if (search.remoteQ === q && (search.remote.length || search.busy)) return;
    search.busy = true; renderSearch();
    try {
      const res = await searchYahoo(q);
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
  block('🇰🇷 국내증시', [
    line('kospi','코스피'), line('kosdaq','코스닥'), line('kospi200','코스피200(현물)'),
  ]);
  block('🇺🇸 미국증시', [
    line('spx','S&P500'), line('ixic','나스닥'), line('dji','다우'), line('rut','러셀2000'),
    line('sox','반도체(SOX)'), line('vix','VIX'),
  ]);
  block('📈 선물', [
    line('nqf','나스닥100'), line('esf','S&P500'), line('ymf','다우'), line('nkf','닛케이'),
  ]);
  block('🇯🇵 일본 · 🇨🇳 중국', [ line('n225','닛케이225'), line('hsi','항셍'), line('ssec','상해종합') ]);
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
    block(`🪙 코인 (${state.quotes.btc?.src || '업비트'})`, rows);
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
function toast(msg) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.add('on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('on'), 2100);
}
function openModal(text) {
  $('#modalText').value = text;
  $('#modalBack').hidden = false; $('#modal').hidden = false;
  setTimeout(() => { const ta = $('#modalText'); ta.focus(); ta.select(); }, 80);
}
function closeModal() { $('#modal').hidden = true; $('#modalBack').hidden = true; }

/* ── 설정 ─────────────────────────────────────────────── */
function applySettings() {
  document.documentElement.dataset.theme = state.settings.theme;
  document.documentElement.dataset.colors = state.settings.colors;
  $('#metaTheme')?.setAttribute('content', state.settings.theme === 'light' ? '#f4f6fa' : '#0a0e16');
  $$('[data-seg="colors"] button').forEach(b => b.classList.toggle('on', b.dataset.val === state.settings.colors));
  $$('[data-seg="theme"] button').forEach(b => b.classList.toggle('on', b.dataset.val === state.settings.theme));
  $$('#refreshOpts button').forEach(b => b.classList.toggle('on', Number(b.dataset.val) === Number(state.settings.refresh)));
  const hint = $('#refreshHint');
  if (hint) hint.textContent = state.settings.refresh === 0
    ? '수동 모드예요. 오른쪽 위 새로고침 버튼을 누를 때만 갱신돼요.'
    : `해외 시세·코인은 ${state.settings.refresh/1000}초마다, 국내 주식·지수는 10초마다 갱신돼요.`;
  LS.set(KEY.set, state.settings);
  if (sheetOpen) updateSheet();
  paint();
}
function bindSettings() {
  $$('[data-seg]').forEach(seg => {
    seg.onclick = (e) => {
      const b = e.target.closest('button[data-val]');
      if (!b) return;
      state.settings[seg.dataset.seg] = b.dataset.val;
      applySettings();
    };
  });
  $('#refreshOpts').onclick = (e) => {
    const b = e.target.closest('button[data-val]');
    if (!b) return;
    state.settings.refresh = Number(b.dataset.val);
    Object.values(SRC).forEach(s => { s.next = 0; });
    applySettings();
    toast(state.settings.refresh === 0 ? '수동 갱신으로 바꿨어요' : `${state.settings.refresh/1000}초마다 갱신해요`);
  };
  $('#resetWatch').onclick = () => {
    state.watch = DEFAULT_WATCH.slice();
    LS.set(KEY.watch, state.watch);
    renderList(); paint();
    toast('관심종목을 기본값으로 되돌렸어요');
  };
  $('#watchCount') && ($('#watchCount').textContent = state.watch.length);
}

/* ── 내비게이션 ───────────────────────────────────────── */
function setNav(nav) {
  state.nav = nav;
  const isMarket = nav === 'market' || nav === 'watch';
  $('#view-market').hidden = !isMarket;
  $('#view-search').hidden = nav !== 'search';
  $('#view-tools').hidden = nav !== 'tools';
  const hdr = $('#hdr');
  if (hdr) hdr.classList.toggle('no-tabs', !isMarket);
  $$('#tabbar button').forEach(b => b.classList.toggle('on', b.dataset.nav === nav));
  if (nav === 'market') {
    if (state.tab === 'watch') { state.tab = 'idx'; buildTabs(); renderList(); }
  } else if (nav === 'watch') {
    if (state.tab !== 'watch') { state.tab = 'watch'; buildTabs(); renderList(); }
  } else if (nav === 'search') {
    setTimeout(() => { $('#searchInput').focus({ preventScroll:true }); }, 60);
    loadKrx().then(() => { if (search.q) renderSearch(); });
    renderSearch();
  } else if (nav === 'tools') {
    $('#watchCount') && ($('#watchCount').textContent = state.watch.length);
  }
  headerHeight();
  window.scrollTo(0, 0);
}

/* ── 초기화 ───────────────────────────────────────────── */
let nextTickAt = Date.now() + 3000;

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

function bind() {
  $$('#tabbar button').forEach(b => b.onclick = () => setNav(b.dataset.nav));
  $('#searchBtn').onclick = () => setNav('search');
  $('#refreshBtn').onclick = () => {
    Object.values(SRC).forEach(s => { s.next = 0; s.last = 0; });
    sparkFetched.at = 0;
    const b = $('#refreshBtn');
    b.classList.add('spin');
    tick(true).finally(() => setTimeout(() => b.classList.remove('spin'), 600));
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
  $('#clearSearch').onclick = () => { input.value = ''; onSearchInput(''); input.focus(); };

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
      Object.values(SRC).forEach(s => { s.next = 0; });
      tick(true);
    }
    updateStatus();
  });
  window.addEventListener('online', () => { state.online = true; tick(true); });
  window.addEventListener('offline', () => { state.online = false; updateStatus(); });
  window.addEventListener('resize', () => { headerHeight(); if (sheetOpen) drawChart(); });
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    window.__bip = e;
    const btn = $('#installBtn');
    if (btn) { btn.hidden = false; btn.onclick = async () => { btn.hidden = true; window.__bip.prompt(); await window.__bip.userChoice; }; }
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (sheetOpen) closeSheet(); if (!$('#modal').hidden) closeModal(); } });
}

function startClock() {
  const tickFn = () => {
    const c = $('#clock');
    if (c) c.textContent = clockFmt.format(new Date());
    if (document.visibilityState === 'visible') {
      const left = Math.max(0, Math.ceil((nextTickAt - Date.now()) / 1000));
      const cd = $('#countdown');
      if (cd) cd.textContent = state.settings.refresh === 0 ? '' : `${left}초 후 갱신`;
    }
  };
  tickFn();
  setInterval(tickFn, 1000);
}

function init() {
  applySettings();
  loadCache();
  buildTabs();
  bind();
  bindSettings();
  startClock();
  headerHeight();
  $('#verLine').textContent = `${VERSION} · ${new Date().getFullYear()}.${String(new Date().getMonth()+1).padStart(2,'0')} 배포`;
  $('#watchCount') && ($('#watchCount').textContent = state.watch.length);

  const p = new URLSearchParams(location.search);
  if (p.get('nav') === 'search') setNav('search');
  else if (p.get('tab') === 'watch') { state.tab = 'watch'; buildTabs(); setNav('watch'); }
  else setNav('market');

  window.__ml = state;

  renderList();
  tick(true);
  const openId = p.get('open');
  if (openId) setTimeout(() => openSheet(openId), 900);
  setInterval(() => {
    nextTickAt = Date.now() + (refreshMs() || 3000);
    tick();
  }, Math.max(1000, Math.min(3000, refreshMs() || 3000)));

  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
  setTimeout(() => loadKrx(), 1200);
}

document.addEventListener('DOMContentLoaded', init);

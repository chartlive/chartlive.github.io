/* ═══════════════════════════════════════════════════════════
   마켓라이브 · 실시간 시세  v4.0
   ─ 국내 주식·지수 : 네이버 금융 (한국거래소 기준)
   ─ 해외 지수·선물·환율·금리·미국 주식 : CNBC Quote (2초 폴링)
   ─ 코인 원화 : 업비트 WebSocket 실시간 → 빗썸 폴백
   ─ 금·은 현물 : gold-api / 차트 : 업비트·CNBC·네이버·Yahoo OHLC 캔들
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
const VERSION = 'v4.0.1';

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
  settings: Object.assign({ colors:'kr', theme:'dark', refresh:3000, chartType:'candle' }, LS.get(KEY.set, {})),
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
function cnbcQuoteUrl(symbols) {
  return 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
    encodeURIComponent(symbols.join('|')) +
    '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';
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
  if (ok) { deriveFx(); patchMetalChange(); }
  return ok;
}
async function loadCnbc() {
  const j = await getJSON(cnbcQuoteUrl(CNBC_SYMBOLS), 7000);
  const ok = applyCnbcList(j);
  if (!ok) throw new Error('CNBC 유효 시세 없음');
}

/* CNBC 빠른 무음 폴링 전용: 지금 보이는 목록 + 열린 상세 종목에 필요한 심볼만 묶어 요청 */
function cnbcNeededSymbols() {
  const set = new Set();
  const addItem = (it) => {
    if (!it) return;
    if (it.src === 'cnbc') set.add(it.key);
    else if (it.src === 'gold') set.add(it.id === 'gold' ? '@GC.1' : '@SI.1');
    else if (it.src === 'derive') {
      const d = DERIVE_SRC[it.key];
      if (d) { set.add(d.a); set.add(d.b); }
    }
  };
  for (const it of visibleItems()) addItem(it);
  if (sheetOpen && CH.item) addItem(CH.item);
  // 계산·보정에 쓰는 기초 시세(귀금속 등락, 교차환율)
  ['@GC.1', '@SI.1', 'CNY=', 'KRW=', 'JPY=', 'EUR='].forEach(k => set.add(k));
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
let upDeadUntil = Math.max(0, Number(LS.get('ml.updead', 0)) || 0); // 업비트 429 기간엔 업비트 요청을 건너뛰고 빗썸으로 바로 우회 (재방문에도 유지)
function markUpDead(ms) {
  upDeadUntil = Math.max(upDeadUntil, Date.now() + ms);
  LS.set('ml.updead', upDeadUntil);
}
function clearUpDead() {
  if (upDeadUntil) { upDeadUntil = 0; LS.set('ml.updead', 0); }
}

async function loadCoins() {
  const markets = Object.values(COIN_KRW).map(c => 'KRW-' + c);
  let done = false;
  if (coinState.mode === 'bithumb' && coinState.bithumbUntil && Date.now() > coinState.bithumbUntil) { coinState.mode = 'upbit'; clearUpDead(); }
  if (coinState.mode === 'upbit' && Date.now() < upDeadUntil) { coinState.mode = 'bithumb'; coinState.bithumbUntil = Math.max(coinState.bithumbUntil || 0, upDeadUntil); }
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
        clearUpDead();
        if (!upWS.ws) connectUpbitWS('upbit');
      }
    } catch (e) {
      coinState.mode = 'bithumb';
      coinState.bithumbUntil = Date.now() + 180000;
      markUpDead(180000);
      if (!upWS.ws) connectUpbitWS('bithumb');
    }
  }
  if (!done) {
    // 빗썸 개별 시세 (ALL_KRW는 170KB라 개별 호출)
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
    if (done && !upWS.ws) connectUpbitWS(Date.now() < upDeadUntil ? 'bithumb' : 'upbit');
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

/* ── 코인 실시간 WebSocket (업비트 1순위 → 빗썸 자동 폴백) ──
   두 거래소 모두 공개 WebSocket(v1)에서 같은 형식의 ticker JSON을 준다.
   업비트가 연결 제한(429)을 주면 잠시 빗썸 WebSocket으로 붙는다. */
const COIN_ID = {};
Object.entries(COIN_KRW).forEach(([id, sym]) => { COIN_ID['KRW-' + sym] = id; });
const WS_URL = { upbit: 'wss://api.upbit.com/websocket/v1', bithumb: 'wss://ws-api.bithumb.com/websocket/v1' };
const WS_SRC = { upbit: '업비트 실시간', bithumb: '빗썸 실시간' };
const upWS = { ws: null, venue: null, state: 'idle', lastMsg: 0, retry: 0, timer: null, openedAt: 0, gotMsg: false, lastFailAt: 0 };
function wsHealthy() { return upWS.state === 'open' && Date.now() - upWS.lastMsg < 25000; }
function applyWsTicker(m, venue) {
  if (!m || m.type !== 'ticker') return;
  const id = COIN_ID[m.code];
  if (!id) return;
  const p = num(m.trade_price);
  if (!(p > 0)) return;
  const prevClose = num(m.prev_closing_price);
  const c = num(m.signed_change_price);
  const rate = num(m.signed_change_rate);
  state.quotes[id] = {
    p,
    c: isNum(c) ? c : (isNum(prevClose) ? p - prevClose : NaN),
    pc: isNum(rate) ? rate * 100 : (isNum(prevClose) && prevClose ? (p / prevClose - 1) * 100 : NaN),
    prev: prevClose, open: num(m.opening_price), high: num(m.high_price), low: num(m.low_price),
    vol: num(m.acc_trade_volume_24h), ts: num(m.trade_timestamp) || num(m.timestamp) || Date.now(),
    src: WS_SRC[venue] || '업비트 실시간', delayed: false, mst: '24H', ws: true,
  };
  upWS.lastMsg = Date.now();
  state.lastOk = new Date();
  queuePaint();
  saveCache();
}
function onWsFail(v) {
  if (v === 'upbit') markUpDead(180000); // 업비트 제한 → 잠시 빗썸 WS로
  clearTimeout(upWS.timer);
  const rapid = upWS.lastFailAt && Date.now() - upWS.lastFailAt < 8000;
  const delay = rapid ? Math.min(30000, 1200 * Math.pow(1.7, Math.min(upWS.retry++, 6))) : 300;
  upWS.lastFailAt = Date.now();
  upWS.timer = setTimeout(() => {
    upWS.timer = null;
    if (upWS.ws) return;
    if (v === 'upbit') connectUpbitWS(Date.now() < upDeadUntil ? 'bithumb' : 'upbit');
    else connectUpbitWS(Date.now() < upDeadUntil ? 'bithumb' : 'upbit');
  }, delay);
}
function connectUpbitWS(venue) {
  if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
  if (upWS.ws && (upWS.ws.readyState === 0 || upWS.ws.readyState === 1)) return;
  if (typeof WebSocket === 'undefined') return;
  const v = (venue === 'upbit' || venue === 'bithumb') ? venue : (Date.now() < upDeadUntil ? 'bithumb' : 'upbit');
  clearTimeout(upWS.timer); upWS.timer = null;
  let ws;
  try { ws = new WebSocket(WS_URL[v]); } catch (_) { onWsFail(v); return; }
  ws.binaryType = 'arraybuffer';
  upWS.ws = ws; upWS.venue = v; upWS.state = 'connecting'; upWS.gotMsg = false;
  ws.onopen = () => {
    if (upWS.ws !== ws) return;
    upWS.state = 'open'; upWS.openedAt = Date.now();
    try {
      ws.send(JSON.stringify([{ ticket: 'marketlive-v4' }, { type: 'ticker', codes: Object.values(COIN_KRW).map(c => 'KRW-' + c) }]));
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
    const failedVenue = upWS.venue, got = upWS.gotMsg;
    upWS.ws = null; upWS.state = 'closed';
    if (!got) onWsFail(failedVenue);
    else scheduleWSReconnect();
  };
}
function scheduleWSReconnect() {
  if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
  clearTimeout(upWS.timer);
  const delay = Math.min(30000, 1500 * Math.pow(1.8, Math.min(upWS.retry++, 6)));
  upWS.timer = setTimeout(() => { upWS.timer = null; connectUpbitWS(); }, delay);
}
function closeUpbitWS(forBackground) {
  clearTimeout(upWS.timer); upWS.timer = null;
  const ws = upWS.ws; upWS.ws = null; upWS.venue = null; upWS.state = 'closed';
  if (ws) {
    try { ws.onopen = null; ws.onmessage = null; ws.onerror = null; ws.onclose = null; ws.close(); } catch (_) {}
  }
  if (!forBackground) scheduleWSReconnect();
}
function kickCoinRealtime(delay) {
  setTimeout(() => {
    if (upWS.ws || upWS.state === 'open') return;
    if (document.visibilityState !== 'visible' || navigator.onLine === false) return;
    connectUpbitWS();
  }, delay || 1800);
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
  } catch (_) {
    /* 스파크 없으면 폴백 유지 — 실패한 종목은 10분간 재요청하지 않는다 */
    state.sparkAt = state.sparkAt || {};
    state.sparkAt[job.id] = Date.now();
  }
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
function fastActive() {
  return document.visibilityState === 'visible' && state.settings.refresh !== 0 && navigator.onLine !== false;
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
    : key === 'coin' ? (wsHealthy() ? Math.max(30000, refreshMs()) : refreshMs()) // WS 정상이면 REST는 보험용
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

  // 자동 모드에선 CNBC는 2초 빠른 폴링이 담당 (수동 모드·강제 새로고침은 여기서)
  if (force || !fastOn) run('cnbc', () => loadCnbc(), force);
  run('coin', () => loadCoins(), force);
  run('metals', () => loadMetals(), force);

  if (!krDetail) {
    const krCodes = allItems().filter(it => it.src === 'nstk').map(it => it.key);
    if (krCodes.length) run('nstk', () => loadNaverStocks(krCodes.slice(0, 24)), force);
    const krIdx = allItems().filter(it => it.src === 'nidx').map(it => it.key);
    if (krIdx.length) run('nidx', () => loadNaverIdx(krIdx), force);
    if (force || Date.now() - sparkFetched.at > SRC.spark.min) run('spark', () => loadSparks(), force);
    // 보이는 국내 종목 스파크라인 (천천히 채움)
    const list = visibleItems();
    list.filter(it => it.src === 'nstk' || it.src === 'nidx').slice(0, 14).forEach(it => queueKrSpark(it));
  }
  paint();
  saveCache();
}

/* ── 빠른 무음 폴링 루프 (CNBC 2초 · 국내 상세 3.2초) ── */
const fast = { cnbcNext: 0, cnbcBusy: false, cnbcBackoff: 0, naverNext: 0, naverBusy: false };
function fastTick() {
  if (!fastActive()) return;
  const now = Date.now();
  if (!fast.cnbcBusy && now >= fast.cnbcNext) {
    const syms = cnbcNeededSymbols();
    if (syms.length) {
      fast.cnbcBusy = true;
      fast.cnbcNext = now + (fast.cnbcBackoff || 1900);
      loadCnbcFast(syms)
        .then(() => { fast.cnbcBackoff = 0; })
        .catch(() => { fast.cnbcBackoff = Math.min(15000, (fast.cnbcBackoff || 1900) * 2); })
        .finally(() => { fast.cnbcBusy = false; });
    } else fast.cnbcNext = now + 1000;
  }
  // 국내 주식·지수: 열린 상세 종목만 집중 폴링 (r.jina.ai 분당 20회 한도 안에서)
  if (!fast.naverBusy && naverDetailOpen() && now >= fast.naverNext) {
    const it = CH.item;
    const interval = naverFastActive() ? 3200 : 12000;
    fast.naverBusy = true; fast.naverNext = now + interval;
    const kind = it.src === 'nidx' ? 'idx' : 'stk';
    jinaFetch(naverUrl(kind, [it.key]), 20000, true).then(txt => {
      const n = applyNaver(parseNaver(txt), kind);
      if (n) { state.lastOk = new Date(); queuePaint(); }
    }).catch(() => {}).finally(() => { fast.naverBusy = false; });
  }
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
    }
    if (q && isNum(q.p)) shownP[id] = q.p;
  }
  updateStatus();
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

function openSheet(id) {
  const it = itemById(id);
  if (!it) return;
  sheetId = id;
  CH.item = it; CH.range = '1D'; CH.candles = []; CH.prev = null; CH.view = null; CH.busy = false;
  CH.hover = null; CH.pinned = false; CH.lineOnly = false; CH.reason = '';
  CH.unitMs = 0; CH.bucketMode = 'tz';
  sheetShown.id = id; sheetShown.p = NaN;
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
  CH.pointers.clear(); CH.drag = null; CH.pinch = null; CH.hover = null; CH.pinned = false;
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
      <div class="chart-top">
        <div class="periods" id="periods">
          ${['1D','1W','1M','3M','1Y'].map(r => `<button type="button" data-r="${r}" class="${r === CH.range ? 'on' : ''}">${r}</button>`).join('')}
        </div>
        <div class="ctype" id="chartType" role="group" aria-label="차트 형식">
          <button type="button" data-ct="candle">봉</button>
          <button type="button" data-ct="line">선</button>
          <button type="button" id="chartReset" class="creset" aria-label="차트 초기화" title="차트 초기화">↺</button>
        </div>
      </div>
      <div class="chart-legend" id="chartLegend"></div>
      <div class="chart-note" id="chartNote" hidden></div>
      <div class="chart" id="chartWrap">
        <canvas id="chartCanvas" aria-label="가격 차트"></canvas>
        <div class="chart-empty" id="chartMsg" hidden></div>
      </div>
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
  const ct = $('#chartType');
  if (ct) ct.onclick = (e) => {
    const b = e.target.closest('[data-ct]');
    if (!b) return;
    if (b.dataset.ct === 'candle' && CH.lineOnly) { toast(CH.reason || '이 종목은 선차트만 지원해요'); return; }
    const cur = state.settings.chartType === 'line' ? 'line' : 'candle';
    if (cur !== b.dataset.ct) { state.settings.chartType = b.dataset.ct; LS.set(KEY.set, state.settings); }
    updateChartTypeUI(); updateChartLegend(); scheduleDraw();
  };
  const cr = $('#chartReset');
  if (cr) cr.onclick = () => resetView();
  bindChartEvents();
  updateChartTypeUI();
  updateChartLegend();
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
    const dpEl = priceEl.querySelector('.d-px');
    if (dpEl && isNum(q.p)) {
      if (sheetShown.id === it.id && isNum(sheetShown.p) && q.p !== sheetShown.p) flashEl(dpEl, q.p > sheetShown.p ? 'up' : 'down');
      sheetShown.id = it.id; sheetShown.p = q.p;
    }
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
    if (it.cat === 'coin') parts.push('코인 시세·차트 마지막 봉은 업비트 WebSocket 체결가로 실시간 갱신돼요.');
    if (CH.item && CH.item.id === it.id && CH.src) parts.push(`차트는 ${CH.src} OHLC 기준이에요.`);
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

/* ── 차트 v4: 봉차트/선차트 · 줌/팬/크로스헤어 · 실시간 마지막 봉 ── */
const CH = {
  range: '1D', candles: [], prev: null, item: null, busy: false, cache: new Map(),
  lineOnly: false, reason: '', src: '', unitMs: 0, bucketMode: 'tz', view: null, follow: true,
  hover: null, pinned: false, pointers: new Map(), drag: null, pinch: null,
  raf: 0, reqId: 0, lastTap: 0, geo: null, colors: null, colorsKey: '',
};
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
  el._flT = setTimeout(() => el.classList.remove(cls), 760);
}
let paintRaf = 0;
function queuePaint() {
  if (paintRaf) return;
  paintRaf = requestAnimationFrame(() => { paintRaf = 0; paint(); });
}

const cacheGet = (k) => { const v = CH.cache.get(k); return v && Date.now() < v.exp ? v.data : null; };
const cachePut = (k, data, ttl) => { CH.cache.set(k, { data, exp: Date.now() + ttl }); };

function chartDp(it, v) {
  if (!it) return 2;
  if (it.cat === 'coin') return dpOf(it, v);
  return it.dp;
}
function chartPrice(it, v) { return isNum(v) ? fmt(v, chartDp(it, v)) : '–'; }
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
  if (it.src === 'coin' || it.src === 'nstk' || it.src === 'nidx') return 'Asia/Seoul';
  if (it.mk === 'KR') return 'Asia/Seoul';
  if (it.mk === 'JP') return 'Asia/Tokyo';
  if (it.mk === 'HK') return 'Asia/Hong_Kong';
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
    // 빗썸·네이버: 일봉 00:00 KST, 주봉 월요일 00:00 KST, 4시간봉 등 KST 정렬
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
  let q = state.quotes[it.id];
  let p = q && q.p, ts = q && q.ts;
  if (it.id === 'gold' || it.id === 'silver') { // 현물가 대신 COMEX 선물가로 봉 갱신 (차트와 같은 기준)
    const f = state.quotes[it.id === 'gold' ? '_goldf' : '_silverf'];
    if (f && isNum(f.p) && f.p > 0) { p = f.p; ts = f.ts; }
  }
  if (!isNum(p) || p <= 0) return;
  const last = CH.candles[CH.candles.length - 1];
  if (CH.lineOnly) {
    if (last.c === p) return;
    last.c = p;
    updateChartLegend(); scheduleDraw();
    return;
  }
  if (!isNum(ts) || ts <= 0) return;
  if (!CH.unitMs) return;
  // 너무 오래된 시세(휴장 중 이전 거래분 등)로 봉을 만들지 않는다
  if (CH.range === '1D' && Math.abs(Date.now() - ts) > 3 * 86400e3) return;
  const is24 = it.cat === 'coin' || is24hItem(it) || it.id === 'gold' || it.id === 'silver';
  // 24시간 자산(선물·환율·금리·귀금속)은 CNBC last_time이 늦게 찍히는 경우가 있어 폴링 시각을 쓴다
  const tsEff = is24 ? Math.max(ts, Date.now()) : ts;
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
    if (data.unitMs) CH.unitMs = data.unitMs;
    if (data.bucketMode) CH.bucketMode = data.bucketMode;
    CH.lineOnly = !!data.lineOnly; CH.reason = data.reason || '';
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

async function upbitCandles(it, range) {
  const sym = 'KRW-' + (COIN_KRW[it.id] || 'BTC');
  const cfg = {
    '1D': ['minutes/10', 144, 600000, '10분봉'],
    '1W': ['minutes/240', 42, 14400000, '4시간봉'],
    '1M': ['days', 30, 86400000, '일봉'],
    '3M': ['days', 92, 86400000, '일봉'],
    '1Y': ['weeks', 52, 7 * 86400000, '주봉'],
  }[range] || ['minutes/10', 144, 600000, '10분봉'];
  const j = await getJSON(`https://api.upbit.com/v1/candles/${cfg[0]}?market=${sym}&count=${cfg[1]}`, 8000);
  if (!Array.isArray(j) || j.length < 2) throw new Error('업비트 캔들 없음');
  const raw = j.slice().reverse().map(d => ({
    t: Date.parse(String(d.candle_date_time_utc || '').replace(' ', 'T') + 'Z'),
    o: num(d.opening_price), h: num(d.high_price), l: num(d.low_price), c: num(d.trade_price),
    v: num(d.candle_acc_trade_volume),
  }));
  const candles = mkCandles(raw);
  if (candles.length < 2) throw new Error('업비트 캔들 형식 오류');
  return { candles, prev: state.quotes[it.id]?.prev ?? null, src: `업비트 캔들 · ${cfg[3]}`, unitMs: cfg[2], bucketMode: 'upbit' };
}

async function bithumbCandles(it, range) {
  const sym = COIN_KRW[it.id] || 'BTC';
  const cfg = {
    '1D': ['10m', 24 * 3600e3, 600000, '10분봉'],
    '1W': ['4h', 7 * 86400e3, 14400000, '4시간봉'],
    '1M': ['24h', 30 * 86400e3, 86400000, '일봉'],
    '3M': ['24h', 92 * 86400e3, 86400000, '일봉'],
    '1Y': ['1w', 366 * 86400e3, 7 * 86400000, '주봉'],
  }[range] || ['10m', 24 * 3600e3, 600000, '10분봉'];
  const j = await getJSON(`https://api.bithumb.com/public/candlestick/${sym}_KRW/${cfg[0]}`, 8000);
  const arr = j && j.data;
  if (!Array.isArray(arr)) throw new Error('빗썸 캔들 없음');
  // 빗썸 캔들 형식: [시각, 시가, 종가, 고가, 저가, 거래량]
  let raw = arr.map(d => ({ t: +d[0], o: num(d[1]), c: num(d[2]), h: num(d[3]), l: num(d[4]), v: num(d[5]) }));
  const cut = Date.now() - cfg[1];
  if (range !== '1Y') raw = raw.filter(x => x.t >= cut);
  const candles = mkCandles(raw);
  if (candles.length < 2) throw new Error('빗썸 캔들 부족');
  return { candles, prev: state.quotes[it.id]?.prev ?? null, src: `빗썸 캔들 · ${cfg[3]}`, unitMs: cfg[2], bucketMode: 'kst' };
}

function parseNaverMinute(arr) {
  return mkCandles((arr || []).map(d => {
    const s = String(d.localDateTime || '');
    if (s.length < 12) return null;
    return {
      t: msKst(+s.slice(0, 4), +s.slice(4, 6), +s.slice(6, 8), +s.slice(8, 10), +s.slice(10, 12)),
      o: num(d.openPrice), h: num(d.highPrice), l: num(d.lowPrice), c: num(d.currentPrice),
      v: num(d.accumulatedTradingVolume),
    };
  }));
}
function aggregateCandles(candles, ms) {
  const map = new Map();
  for (const c of candles) {
    const b = Math.floor((c.t + 9 * 3600e3) / ms) * ms - 9 * 3600e3;
    const cur = map.get(b);
    if (!cur) map.set(b, { t: b, o: c.o, h: c.h, l: c.l, c: c.c, v: c.v || 0 });
    else { cur.h = Math.max(cur.h, c.h); cur.l = Math.min(cur.l, c.l); cur.c = c.c; cur.v += c.v || 0; }
  }
  return Array.from(map.values()).sort((a, b) => a.t - b.t);
}
async function naverCandles(it, range) {
  const kind = it.src === 'nidx' ? 'index' : 'item';
  const today = new Date();
  if (range === '1D' || range === '1W') {
    if (range === '1D') {
      let bars = [];
      try {
        const url = `https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/minute?startDateTime=${ymd(today)}0900&endDateTime=${ymd(today)}1530`;
        const txt = await jinaFetch(url, 22000, true);
        bars = parseNaverMinute(parseJsonText(txt, '[{'));
      } catch (_) { bars = []; }
      let lastDate = bars.length ? ymd(new Date(bars[bars.length - 1].t)) : '';
      let dayBars = bars.filter(b => ymd(new Date(b.t)) === lastDate);
      if (dayBars.length < 2) {
        const from = ymd(addDays(today, -7));
        const txt2 = await jinaFetch(`https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/minute?startDateTime=${from}0900&endDateTime=${ymd(today)}1530`, 22000, true);
        bars = parseNaverMinute(parseJsonText(txt2, '[{'));
        lastDate = bars.length ? ymd(new Date(bars[bars.length - 1].t)) : '';
        dayBars = bars.filter(b => ymd(new Date(b.t)) === lastDate);
      }
      if (dayBars.length < 2) throw new Error('네이버 분봉 없음');
      return { candles: dayBars, prev: state.quotes[it.id]?.prev ?? null, src: '네이버 분봉', unitMs: 60000, bucketMode: 'kst' };
    }
    const from = ymd(addDays(today, -7));
    const txt = await jinaFetch(`https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/minute?startDateTime=${from}0900&endDateTime=${ymd(today)}1530`, 22000, true);
    const arr = parseJsonText(txt, '[{');
    const agg = aggregateCandles(parseNaverMinute(arr), 30 * 60000);
    const cut = Date.now() - 7 * 86400e3;
    const candles = agg.filter(c => c.t >= cut);
    if (candles.length < 2) throw new Error('네이버 분봉 없음');
    return { candles, prev: null, src: '네이버 분봉 · 30분', unitMs: 30 * 60000, bucketMode: 'kst' };
  }
  const days = { '1M': 40, '3M': 100, '1Y': 380 }[range] || 40;
  const url = `https://api.stock.naver.com/chart/domestic/${kind}/${it.key}/day?startDateTime=${ymd(addDays(today, -days))}&endDateTime=${ymd(today)}`;
  const txt = await jinaFetch(url, 22000, true);
  const arr = parseJsonText(txt, '[{');
  const candles = mkCandles((arr || []).map(d => {
    const s = String(d.localDate || '');
    if (s.length < 8) return null;
    return {
      t: msKst(+s.slice(0, 4), +s.slice(4, 6), +s.slice(6, 8)),
      o: num(d.openPrice), h: num(d.highPrice), l: num(d.lowPrice), c: num(d.closePrice),
      v: num(d.accumulatedTradingVolume),
    };
  }));
  if (candles.length < 2) throw new Error('네이버 일봉 없음');
  return { candles, prev: null, src: '네이버 일봉', unitMs: 86400000, bucketMode: 'kst' };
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
async function cnbcRawBars(sym, bar, startMs, endMs) {
  // CNBC bars는 요창 시작 시각을 기준으로 봉을 나눈다 → 5분·30분 등 깔끔한 경계로 내림
  const unit = CB_BAR_MS[bar] || 1;
  const s = Math.floor(startMs / unit) * unit, e = Math.floor(endMs / unit) * unit;
  const url = `${CB_BARS}${encodeURIComponent(sym)}/${bar}/${utcStamp(s)}/${utcStamp(e)}/adjusted/UTC.json`;
  const j = await getJSON(url, 9000);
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
async function cnbcCandles(it, range, opts = {}) {
  const sym = opts.sym || (it.src === 'gold' ? (it.id === 'gold' ? '@GC.1' : '@SI.1') : it.key);
  if (!sym) throw new Error('차트 미지원');
  const now = Date.now();
  const h24 = is24hItem(it) || !!opts.force24h;
  const cfg = {
    '1D': { bar: '5M', days: h24 ? 1.15 : 5, label: '5분봉' },
    '1W': { bar: '30M', days: 7.5, label: '30분봉' },
    '1M': { bar: '1D', days: 40, label: '일봉' },
    '3M': { bar: '1D', days: 100, label: '일봉' },
    '1Y': { bar: '1D', days: 380, label: '일봉' },
  }[range] || { bar: '5M', days: 1.15, label: '5분봉' };
  const bars = await cnbcRawBars(sym, cfg.bar, now - cfg.days * 86400e3, now);
  const daily = cfg.bar === '1D';
  let candles = cbToCandles(bars, daily);
  if (!daily) {
    if (range === '1D') {
      if (it.mk === 'US' && !h24) candles = filterUsRegular(candles, 'last');
      else if (h24) candles = candles.filter(c => c.t >= now - 24 * 3600e3);
      else if (candles.length) {
        const tz = TZ[it.mk] || 'UTC';
        const lastDay = dateKeyTz(candles[candles.length - 1].t, tz);
        candles = candles.filter(c => dateKeyTz(c.t, tz) === lastDay);
      }
    } else if (range === '1W') {
      if (it.mk === 'US' && !h24) candles = filterUsRegular(candles, 'all');
      candles = candles.filter(c => c.t >= now - 7 * 86400e3);
    }
  }
  if (candles.length < 2) throw new Error('CNBC 캔들 없음');
  const base = /^@(GC|SI)/.test(sym) ? 'COMEX 선물' : 'CNBC';
  const unitMs = { '5M': 300000, '30M': 1800000, '1D': 86400000 }[cfg.bar];
  return {
    candles,
    prev: range === '1D' ? (state.quotes[it.id]?.prev ?? null) : null,
    src: `${base} · ${cfg.label}`, unitMs, bucketMode: 'tz',
  };
}

/* 교차 환율(100엔/원·유로/원·위안/원) — 두 기초 통화의 실제 OHLC를 조합해 계산 */
const DERIVE_SRC = {
  jpy100: { a: 'KRW=', b: 'JPY=', fn: (a, b) => 100 * a / b },
  eurkrw: { a: 'EUR=', b: 'KRW=', fn: (a, b) => a * b },
  cnykrw: { a: 'KRW=', b: 'CNY=', fn: (a, b) => a / b },
};
async function deriveCandles(it, range) {
  const d = DERIVE_SRC[it.key];
  if (!d) throw new Error('파생 차트 미지원');
  const now = Date.now();
  const cfg = {
    '1D': { bar: '5M', days: 1.15, unitMs: 300000, label: '5분봉' },
    '1W': { bar: '30M', days: 7.5, unitMs: 1800000, label: '30분봉' },
    '1M': { bar: '1D', days: 40, unitMs: 86400000, label: '일봉' },
    '3M': { bar: '1D', days: 100, unitMs: 86400000, label: '일봉' },
    '1Y': { bar: '1D', days: 380, unitMs: 86400000, label: '일봉' },
  }[range] || { bar: '5M', days: 1.15, unitMs: 300000, label: '5분봉' };
  const daily = cfg.bar === '1D';
  const [ab, bb] = await Promise.all([
    cnbcRawBars(d.a, cfg.bar, now - cfg.days * 86400e3, now),
    cnbcRawBars(d.b, cfg.bar, now - cfg.days * 86400e3, now),
  ]);
  let A = cbToCandles(ab, daily), B = cbToCandles(bb, daily);
  if (!daily) {
    const cut = now - (range === '1W' ? 7 * 86400e3 : 24 * 3600e3);
    A = A.filter(c => c.t >= cut); B = B.filter(c => c.t >= cut);
  }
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
  const candles = mkCandles(raw);
  if (candles.length < 2) throw new Error('교차환율 캔들 없음');
  return {
    candles,
    prev: range === '1D' ? (state.quotes[it.id]?.prev ?? null) : null,
    src: `계산 · CNBC ${cfg.label}`, unitMs: cfg.unitMs, bucketMode: 'tz',
  };
}

async function yahooCandles(it, range) {
  const sym = YSYM[it.id] || it.key;
  if (!sym) throw new Error('차트 미지원');
  const map = { '1D':['1d','5m'], '1W':['5d','30m'], '1M':['1mo','1d'], '3M':['3mo','1d'], '1Y':['1y','1d'] }[range] || ['1d','5m'];
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(sym)}?range=${map[0]}&interval=${map[1]}&includePrePost=false`;
  const txt = await jinaFetch(url, 22000, true);
  const j = parseJsonText(txt, '{"chart"');
  const r = j?.chart?.result?.[0];
  if (!r || !r.timestamp) throw new Error('차트 없음');
  const qd = r.indicators?.quote?.[0] || {};
  const raw = r.timestamp.map((t, i) => {
    const o = qd.open?.[i], h = qd.high?.[i], l = qd.low?.[i], c = qd.close?.[i];
    if (![o, h, l, c].every(isNum)) return null;
    let tt = t * 1000;
    if (map[1] === '1d' && range !== '1D' && range !== '1W') { // 일봉은 거래소 날짜의 KST 자정으로 통일
      const p = tzParts(tt, dailyTzOf(it));
      tt = msKst(p.y, p.m, p.d);
    }
    return { t: tt, o, h, l, c, v: isNum(qd.volume?.[i]) ? qd.volume[i] : 0 };
  }).filter(Boolean);
  const candles = mkCandles(raw);
  if (candles.length < 2) throw new Error('OHLC 없음');
  const pv = num(r.meta?.chartPreviousClose);
  const unitMs = map[1] === '5m' ? 300000 : map[1] === '30m' ? 1800000 : 86400000;
  return { candles, prev: isNum(pv) ? pv : null, src: 'Yahoo Finance', unitMs, bucketMode: 'tz', meta: r.meta || null };
}

/* 구버전 종가 전용 차트 (OHLC를 못 구했을 때 선차트 폴백으로만 사용) */
function ymd(d) { return `${d.getFullYear()}${String(d.getMonth()+1).padStart(2,'0')}${String(d.getDate()).padStart(2,'0')}`; }
function addDays(d, n) { const x = new Date(d.getTime()); x.setDate(x.getDate() + n); return x; }

async function naverLineChart(it, range) {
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
    } else pts = downsample(pts, 140);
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
async function bithumbLineChart(it, range) {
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
async function yahooLineChart(it, range) {
  const sym = YSYM[it.id] || it.key;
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
async function lineFallback(it, range) {
  let data = null;
  try {
    if (it.src === 'nidx' || it.src === 'nstk') data = await naverLineChart(it, range);
    else if (it.cat === 'coin') data = await bithumbLineChart(it, range);
    else data = await yahooLineChart(it, range);
  } catch (_) {
    try {
      if (it.src === 'nidx' || it.src === 'nstk') data = await yahooLineChart(it, range);
      else if (it.cat === 'coin') data = await bithumbLineChart(it, range);
    } catch (__) { data = null; }
  }
  if (!data || !data.pts || data.pts.length < 2) return null;
  return {
    candles: data.pts.map(p => ({ t: p.t, o: NaN, h: NaN, l: NaN, c: p.v, v: 0 })),
    prev: data.prev ?? null, src: (data.src || '종가') + ' (선)', unitMs: 0, lineOnly: true,
    reason: '무료 공개 API에서 OHLC 캔들 데이터를 주지 않아 선차트로 표시해요.',
    meta: data.meta || null,
  };
}

async function chartData(it, range, force) {
  const key = `${it.id}|${range}`;
  if (!force) {
    const hit = cacheGet(key);
    if (hit) return hit;
  }
  let out = null, lastErr = null;
  const tryStep = async (fn, tag) => {
    try {
      const r = await fn();
      if (r && r.candles && r.candles.length > 1) return r;
      lastErr = new Error(tag + ' 데이터 없음');
    } catch (e) { lastErr = e; state.lastChartErr = `${it.id}/${range} ${tag}: ${((e && e.message) || e)}`; }
    return null;
  };
  if (it.src === 'coin') {
    if (Date.now() >= upDeadUntil) {
      out = await tryStep(() => upbitCandles(it, range), '업비트');
      if (!out && /429/.test(String((lastErr && lastErr.message) || ''))) markUpDead(60000);
    }
    if (!out) out = await tryStep(() => bithumbCandles(it, range), '빗썸');
  } else if (it.src === 'nidx') {
    out = await tryStep(() => cnbcCandles(it, range, { sym: KR_IDX_SYM[it.id] }), 'CNBC');
    if (!out) out = await tryStep(() => naverCandles(it, range), '네이버');
  } else if (it.src === 'nstk') {
    out = await tryStep(() => naverCandles(it, range), '네이버');
    if (!out) out = await tryStep(() => yahooCandles(it, range), 'Yahoo');
  } else if (it.src === 'cnbc' || it.src === 'gold') {
    out = await tryStep(() => cnbcCandles(it, range), 'CNBC');
    if (!out) out = await tryStep(() => yahooCandles(it, range), 'Yahoo');
  } else if (it.src === 'derive') {
    out = await tryStep(() => deriveCandles(it, range), '교차환율');
    if (!out) out = await tryStep(() => yahooCandles(it, range), 'Yahoo');
  } else {
    out = await tryStep(() => yahooCandles(it, range), 'Yahoo');
  }
  if (!out) out = await lineFallback(it, range);
  if (!out) throw (lastErr || new Error('차트 데이터 없음'));
  const ttl = range === '1D' ? 30000 : range === '1W' ? 120000 : 600000;
  if (out.candles && out.candles.length > 1) cachePut(key, out, ttl);
  return out;
}

/* ── 차트 뷰: 기본 구간·클램프·줌·리셋 ─────────────── */
function defaultView(n, range) {
  if (!n) return { a: 0, b: 1 };
  const full = { a: -0.5, b: n - 0.5 };
  if (range === '1D' || range === '1W') {
    const k = Math.min(n, 80);
    if (k >= n) return full;
    return { a: n - k - 0.5, b: n - 0.5 };
  }
  return full;
}
function clampView(a, b) {
  const n = CH.candles.length;
  if (!n) return;
  const minBars = Math.min(n, 12);
  let span = b - a;
  if (!(span > 0)) span = minBars;
  span = Math.max(minBars, Math.min(n, span));
  if (a < -0.5) { a = -0.5; b = a + span; }
  if (b > n - 0.5) { b = n - 0.5; a = b - span; }
  if (a < -0.5) { a = -0.5; b = Math.min(n - 0.5, a + span); }
  CH.view = { a, b };
  CH.follow = b >= n - 0.5 - 1e-6;
}
function resetView() {
  if (!CH.candles.length) return;
  CH.view = defaultView(CH.candles.length, CH.range);
  CH.follow = true; CH.hover = null; CH.pinned = false;
  updateChartLegend(); drawChart();
}
function zoomAt(fracX, factor) {
  if (!CH.view) return;
  const n = CH.candles.length;
  const a = CH.view.a, b = CH.view.b, span = b - a;
  const minBars = Math.min(n, 12), maxBars = n;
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
function chartGeom() {
  const wrap = $('#chartWrap');
  if (!wrap) return null;
  const W = Math.max(200, wrap.clientWidth || 320);
  const H = Math.max(140, wrap.clientHeight || 204);
  const padL = 2, padR = 52, padT = 8, padB = 18;
  return { W, H, padL, padR, padT, padB, plotW: W - padL - padR, plotH: H - padT - padB };
}
function scheduleDraw() {
  if (CH.raf) return;
  CH.raf = requestAnimationFrame(() => { CH.raf = 0; drawChart(); });
}
function fmtXTime(t, range) {
  if (range === '1D') return hm(t);
  if (range === '1W') return `${md(t)} ${hm(t)}`;
  return md(t);
}
function drawChart() {
  const wrap = $('#chartWrap'); const cv = $('#chartCanvas');
  if (!wrap || !cv) return;
  const cs = CH.candles;
  if (!cs || cs.length < 2 || !CH.view) return;
  const g0 = chartGeom(); if (!g0) return;
  const g = Object.assign({}, g0);
  const dpr = Math.min(3, window.devicePixelRatio || 1);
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

  // 가시 구간 고/저
  let lo = Infinity, hi = -Infinity;
  const vi0 = Math.max(0, Math.floor(a)), vi1 = Math.min(n - 1, Math.ceil(b));
  for (let i = vi0; i <= vi1; i++) {
    const c = cs[i];
    const l = isLine ? c.c : c.l;
    const h = isLine ? c.c : c.h;
    if (isNum(l) && l < lo) lo = l;
    if (isNum(h) && h > hi) hi = h;
  }
  const showPrev = CH.range === '1D' && isNum(CH.prev) && CH.prev > 0;
  if (showPrev) { lo = Math.min(lo, CH.prev); hi = Math.max(hi, CH.prev); }
  if (!isFinite(lo) || !isFinite(hi)) return;
  if (hi - lo < 1e-9) { const d = Math.abs(hi) * 0.002 || 1; hi += d; lo -= d; }
  const padV = (hi - lo) * 0.08;
  lo -= padV; hi += padV;

  // 오른쪽 가격 라벨 폭에 맞춰 padR 조정
  const dp = chartDp(it, hi);
  ctx.font = '600 9.5px Pretendard, -apple-system, sans-serif';
  const ticks = niceTicks(lo, hi, 4);
  let maxTw = 0;
  for (const tv of ticks) maxTw = Math.max(maxTw, ctx.measureText(fmt(tv, dp)).width);
  g.padR = Math.max(44, Math.min(84, Math.ceil(maxTw) + 10));
  g.plotW = g.W - g.padL - g.padR;
  g.plotH = g.H - g.padT - g.padB;
  CH.geo = { padL: g.padL, plotW: g.plotW, W: g.W, H: g.H, padT: g.padT, padB: g.padB };

  const xOf = (i) => g.padL + ((i - a) / span) * g.plotW;
  const yOf = (v) => g.padT + (1 - (v - lo) / (hi - lo)) * g.plotH;

  // 그리드 + 가격 눈금
  ctx.textBaseline = 'middle';
  ctx.lineWidth = 1;
  for (const tv of ticks) {
    const y = Math.round(yOf(tv)) + 0.5;
    if (y < g.padT - 1 || y > g.padT + g.plotH + 1) continue;
    ctx.strokeStyle = C.grid; ctx.globalAlpha = 0.5;
    ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
    ctx.globalAlpha = 1; ctx.fillStyle = C.tx3; ctx.textAlign = 'left';
    ctx.fillText(fmt(tv, dp), g.padL + g.plotW + 5, y);
  }

  // 시리즈
  const iStart = Math.max(0, Math.floor(a) - 1);
  const iEnd = Math.min(n - 1, Math.ceil(b) + 1);
  if (!isLine) {
    const slot = g.plotW / span;
    const bodyW = Math.max(1, Math.min(18, slot * 0.66));
    for (let i = iStart; i <= iEnd; i++) {
      const c = cs[i];
      if (!isNum(c.o)) continue;
      const x = xOf(i);
      if (x < g.padL - bodyW || x > g.padL + g.plotW + bodyW) continue;
      const up = c.c >= c.o;
      const col = up ? C.up : C.down;
      const yH = yOf(c.h), yL = yOf(c.l), yO = yOf(c.o), yC = yOf(c.c);
      const cx = Math.round(x) + 0.5;
      ctx.strokeStyle = col; ctx.fillStyle = col;
      ctx.lineWidth = slot > 4 ? 1.2 : 1;
      ctx.beginPath(); ctx.moveTo(cx, yH); ctx.lineTo(cx, yL); ctx.stroke();
      const top = Math.min(yO, yC), bh = Math.max(1, Math.abs(yC - yO));
      if (bodyW >= 2) ctx.fillRect(cx - bodyW / 2, top, Math.max(1, Math.round(bodyW)), bh);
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
      const grad = ctx.createLinearGradient(0, g.padT, 0, g.padT + g.plotH);
      grad.addColorStop(0, withAlpha(col, 0.26));
      grad.addColorStop(1, withAlpha(col, 0));
      ctx.beginPath();
      ctx.moveTo(pts[0][0], g.padT + g.plotH);
      pts.forEach(p => ctx.lineTo(p[0], p[1]));
      ctx.lineTo(pts[pts.length - 1][0], g.padT + g.plotH);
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

  // 전일 종가 기준선 (1D)
  if (showPrev) {
    const y = Math.round(yOf(CH.prev)) + 0.5;
    if (y > g.padT && y < g.padT + g.plotH) {
      ctx.save();
      ctx.setLineDash([3, 3]); ctx.strokeStyle = C.tx3; ctx.globalAlpha = 0.6; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
      ctx.restore();
      const lbl = `전일 ${chartPrice(it, CH.prev)}`;
      ctx.font = '600 8.5px Pretendard, -apple-system, sans-serif';
      const tw = ctx.measureText(lbl).width + 8;
      ctx.fillStyle = withAlpha(C.bg, 0.86);
      roundRect(ctx, g.padL + 2, y - 15, tw, 12, 3); ctx.fill();
      ctx.fillStyle = C.tx3; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(lbl, g.padL + 6, y - 9);
    }
  }

  // X축 시간 라벨
  ctx.font = '600 9px Pretendard, -apple-system, sans-serif';
  ctx.fillStyle = C.tx3; ctx.textBaseline = 'middle';
  const xCount = g.plotW < 250 ? 3 : 4;
  let lastRight = -1e9;
  for (let k = 0; k < xCount; k++) {
    const frac = k / (xCount - 1);
    const idx = Math.max(0, Math.min(n - 1, Math.round(a + span * frac)));
    const label = fmtXTime(cs[idx].t, CH.range);
    const x = g.padL + frac * g.plotW;
    const w = ctx.measureText(label).width;
    const align = k === 0 ? 'left' : k === xCount - 1 ? 'right' : 'center';
    const lx = align === 'left' ? x : align === 'right' ? x - w : x - w / 2;
    if (lx < lastRight + 4) continue;
    ctx.textAlign = align;
    ctx.fillText(label, x, g.H - 7);
    lastRight = lx + w;
  }

  // 크로스헤어 + 가격/시간 태그
  if (CH.hover && isNum(CH.hover.idx)) {
    const i = Math.max(0, Math.min(n - 1, CH.hover.idx));
    const c = cs[i];
    if (c) {
      const x = Math.round(xOf(i)) + 0.5;
      const y = Math.round(isNum(CH.hover.y) ? CH.hover.y : yOf(c.c)) + 0.5;
      ctx.save();
      ctx.strokeStyle = withAlpha(C.tx2, 0.55); ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(x, g.padT); ctx.lineTo(x, g.padT + g.plotH); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
      ctx.setLineDash([]);
      const yv = lo + (1 - (y - g.padT) / g.plotH) * (hi - lo);
      const ptag = fmt(yv, dp);
      ctx.font = '700 9.5px Pretendard, -apple-system, sans-serif';
      const pw = ctx.measureText(ptag).width + 8;
      const upC = isLine ? (c.c >= cs[Math.max(0, vi0)].c) : (c.c >= c.o);
      ctx.fillStyle = upC ? C.up : C.down;
      roundRect(ctx, g.padL + g.plotW + 3, y - 8, Math.max(pw, g.padR - 4), 16, 4); ctx.fill();
      ctx.fillStyle = '#ffffff'; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
      ctx.fillText(ptag, g.padL + g.plotW + 7, y);
      const ttxt = mdhm(c.t);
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
}

function updateChartLegend() {
  const el = $('#chartLegend'); if (!el) return;
  const cs = CH.candles;
  if (!cs || !cs.length) { el.innerHTML = ''; el.dataset.idx = ''; return; }
  let idx = (CH.hover && isNum(CH.hover.idx)) ? CH.hover.idx : cs.length - 1;
  idx = Math.max(0, Math.min(cs.length - 1, idx));
  const c = cs[idx];
  const it = CH.item || {};
  const type = effectiveType();
  const when = (CH.range === '1D' || CH.range === '1W') ? mdhm(c.t) : `${new Date(c.t).getFullYear()}.${md(c.t)}`;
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
}
function syncChartFooter() {
  const src = $('#chartSrc'), rl = $('#chartRange');
  if (src) src.textContent = CH.src ? `${CH.src} · ${CH.candles.length}개` : '';
  if (rl && CH.candles.length) {
    const a = CH.candles[0].t, b = CH.candles[CH.candles.length - 1].t;
    rl.textContent = CH.range === '1D' ? `${mdhm(a)} ~ ${mdhm(b)}` : `${md(a)} ~ ${md(b)}`;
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
async function loadChart(it, range) {
  CH.item = it; CH.range = range; CH.busy = true;
  const req = ++CH.reqId;
  CH.hover = null; CH.pinned = false; CH.pointers.clear(); CH.drag = null; CH.pinch = null;
  setChartMsg('<div class="chart-empty"><span class="spinner" style="display:inline-block"></span> 차트 불러오는 중…</div>');
  let data = null, err = null;
  try { data = await chartData(it, range); } catch (e) { err = e; state.lastChartErr = (e && e.message) || String(e); }
  if (req !== CH.reqId || !sheetOpen || CH.item?.id !== it.id || CH.range !== range) return;
  CH.busy = false;
  if (!data || !data.candles || data.candles.length < 2) {
    const noChart = err && /미지원/.test(err.message || '');
    CH.candles = []; CH.view = null; CH.lineOnly = false; CH.reason = '';
    setChartMsg(noChart ? '이 종목은 차트를 제공하지 않아요'
      : `<div style="display:flex;flex-direction:column;gap:10px;align-items:center;justify-content:center"><span>차트를 불러오지 못했어요</span><button class="ghost" id="chartRetry" type="button" style="padding:6px 14px">다시 시도</button></div>`);
    const rb = $('#chartRetry'); if (rb) rb.onclick = () => loadChart(it, range);
    const src = $('#chartSrc'); if (src) src.textContent = noChart ? '차트 없음' : '불러오기 실패';
    updateChartTypeUI(); updateChartLegend();
    return;
  }
  setChartMsg('');
  CH.candles = data.candles;
  CH.prev = data.prev; CH.unitMs = data.unitMs || 0; CH.bucketMode = data.bucketMode || 'tz';
  CH.lineOnly = !!data.lineOnly; CH.reason = data.reason || ''; CH.src = data.src || '';
  CH.view = defaultView(CH.candles.length, range); CH.follow = true;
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
  setTimeout(() => { if (sheetOpen && CH.item?.id === it.id) scheduleDraw(); }, 340);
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
function chartIdxAt(clientX) {
  const m = chartMetrics(); if (!m || !m.plotW) return null;
  const rect = m.cv.getBoundingClientRect();
  const x = clientX - rect.left;
  const frac = (x - m.padL) / m.plotW;
  return Math.max(0, Math.min(m.n - 1, Math.round(m.a + frac * (m.b - m.a))));
}
let chartEventsBound = false;
function bindChartEvents() {
  const cv = $('#chartCanvas');
  if (!cv) return;
  cv.addEventListener('pointerdown', (e) => {
    if (!CH.view) return;
    try { cv.setPointerCapture(e.pointerId); } catch (_) {}
    CH.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (CH.pointers.size === 1) {
      const m = chartMetrics(); if (!m) return;
      const rect = cv.getBoundingClientRect();
      const xIn = e.clientX - rect.left;
      const hIdx = (CH.pinned && CH.hover) ? CH.hover.idx : null;
      let nearCross = false;
      if (hIdx != null) {
        const cx = m.padL + ((hIdx - m.a) / (m.b - m.a)) * m.plotW;
        nearCross = Math.abs(cx - xIn) < 22;
      }
      if (nearCross) CH.drag = { mode: 'cross', id: e.pointerId };
      else CH.drag = { mode: 'pan', id: e.pointerId, x0: e.clientX, y0: e.clientY, a0: CH.view.a, b0: CH.view.b, moved: false };
    } else if (CH.pointers.size === 2) {
      const pts = Array.from(CH.pointers.values());
      const m = chartMetrics(); if (!m) return;
      const rect = cv.getBoundingClientRect();
      const midX = (pts[0].x + pts[1].x) / 2 - rect.left;
      const frac = Math.max(0, Math.min(1, (midX - m.padL) / m.plotW));
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1;
      CH.pinch = { dist0: dist, span0: m.b - m.a, anchor: m.a + frac * (m.b - m.a), frac };
      CH.drag = { mode: 'pinch' };
      CH.hover = null; CH.pinned = false;
      updateChartLegend(); scheduleDraw();
    }
  });
  cv.addEventListener('pointermove', (e) => {
    if (!CH.view) return;
    if (CH.pointers.has(e.pointerId)) CH.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (CH.pointers.size === 2 && CH.pinch) {
      const pts = Array.from(CH.pointers.values());
      const m = chartMetrics(); if (!m) return;
      const rect = cv.getBoundingClientRect();
      const midX = (pts[0].x + pts[1].x) / 2 - rect.left;
      const frac = Math.max(0, Math.min(1, (midX - m.padL) / m.plotW));
      const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y) || 1;
      const n = CH.candles.length;
      const minBars = Math.min(n, 12), maxBars = n;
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
        const dx = e.clientX - d.x0;
        if (Math.abs(dx) > 5 || Math.abs(e.clientY - d.y0) > 5) d.moved = true;
        if (d.moved) {
          const m = chartMetrics(); if (!m) return;
          const span = d.b0 - d.a0;
          const shift = -(dx / m.plotW) * span;
          clampView(d.a0 + shift, d.b0 + shift);
          if (CH.hover || CH.pinned) { CH.hover = null; CH.pinned = false; updateChartLegend(); }
          scheduleDraw();
        }
      } else if (d.mode === 'cross') {
        const idx = chartIdxAt(e.clientX);
        if (idx != null) { CH.hover = { idx, y: null }; CH.pinned = true; updateChartLegend(); scheduleDraw(); }
      }
      return;
    }
    if (e.pointerType === 'mouse') {
      const rect = cv.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const m = chartMetrics(); if (!m) return;
      const inPlot = x >= m.padL - 6 && x <= m.padL + m.plotW + 6;
      if (!inPlot) {
        if (CH.hover && !CH.pinned) { CH.hover = null; updateChartLegend(); scheduleDraw(); }
        return;
      }
      const idx = chartIdxAt(e.clientX);
      if (idx == null) return;
      if (!CH.hover || CH.hover.idx !== idx || CH.hover.y !== e.clientY - rect.top) {
        CH.hover = { idx, y: e.clientY - rect.top };
        updateChartLegend(); scheduleDraw();
      }
    }
  });
  const onUp = (e, cancelled) => {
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
      if (!cancelled && d.mode === 'pan' && !d.moved) {
        const now = Date.now();
        if (now - CH.lastTap < 320) { CH.lastTap = 0; CH.drag = null; resetView(); return; }
        CH.lastTap = now;
        const idx = chartIdxAt(e.clientX);
        if (idx != null) { CH.hover = { idx, y: null }; CH.pinned = true; updateChartLegend(); scheduleDraw(); }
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
    const rect = cv.getBoundingClientRect();
    if (Math.abs(e.deltaX) > Math.abs(e.deltaY) * 1.2) {
      const span = CH.view.b - CH.view.a;
      const shift = (e.deltaX / m.plotW) * span;
      clampView(CH.view.a + shift, CH.view.b + shift);
      updateChartLegend(); scheduleDraw();
      return;
    }
    const frac = Math.max(0, Math.min(1, (e.clientX - rect.left - m.padL) / m.plotW));
    zoomAt(frac, e.deltaY > 0 ? 1.14 : 0.88);
  }, { passive: false });
  cv.addEventListener('dblclick', () => resetView());
  chartEventsBound = true;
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
    : '해외·선물·환율은 약 2초 실시간, 코인은 WebSocket 실시간으로 갱신돼요. 국내 주식·지수는 10초 간격이에요.';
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
    fast.cnbcNext = 0; fast.cnbcBackoff = 0; fast.naverNext = 0;
    if (!upWS.ws) { upWS.retry = 0; }
    const b = $('#refreshBtn');
    b.classList.add('spin');
    tick(true).finally(() => setTimeout(() => b.classList.remove('spin'), 600));
    kickCoinRealtime(700);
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
      Object.values(SRC).forEach(s => { s.next = 0; s.last = 0; });
      fast.cnbcNext = 0; fast.cnbcBackoff = 0; fast.naverNext = 0;
      upWS.retry = 0;
      tick(true);
      kickCoinRealtime(1500);
    } else {
      closeUpbitWS(true); // 백그라운드에서는 연결을 잠시 닫아둔다
    }
    updateStatus();
  });
  window.addEventListener('online', () => {
    state.online = true;
    upWS.retry = 0; fast.cnbcNext = 0; fast.cnbcBackoff = 0; fast.naverNext = 0;
    tick(true);
    kickCoinRealtime(1500);
  });
  window.addEventListener('offline', () => { state.online = false; closeUpbitWS(true); updateStatus(); });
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
  kickCoinRealtime(1800);
  setInterval(fastTick, 450);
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

/* ═══════════════════════════════════════════════════════════════
   chartlive-proxy  ·  Cloudflare Worker (ES module)  v1.4.0
   ─ 한투 KIS OpenAPI 중계 : 국내선물 시세·차트 (/kis/*)
   ─ 고속 시세/차트 프록시 : 화이트리스트 서버사이드 fetch (/proxy)
   ─ 실시간 경제 캘린더 : 인베스팅닷컴 __NEXT_DATA__ (/investing/calendar)
   ─ KIS 토큰 캐시 : 메모리 + Cache API (12h, 1분 1회 발급 제한 회피)
   시크릿은 Cloudflare Worker Secrets(KIS_APP_KEY·KIS_APP_SECRET)에서만 읽는다.
   ═══════════════════════════════════════════════════════════════ */

const KIS_BASE = 'https://openapi.koreainvestment.com:9443';
const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, OPTIONS',
  'Access-Control-Allow-Headers': '*',
  'Access-Control-Max-Age': '86400',
};

/* 국내선물 상품 — 단축코드 = A + xy(2) + 연도1 + 월1 (2026년 만기부터 신코드) */
const PRODUCTS = {
  kospi200:  { ko: '코스피200 선물',  en: 'KOSPI 200 Futures',  xy: '01', quarterly: true,  mkt: 'F' },
  kosdaq150: { ko: '코스닥150 선물',  en: 'KOSDAQ 150 Futures', xy: '06', quarterly: true,  mkt: 'F' },
  ktb3:      { ko: '국채3년 선물',    en: 'KTB 3Y Futures',     xy: '65', quarterly: true,  mkt: 'CF' },
  ktb10:     { ko: '국채10년 선물',   en: 'KTB 10Y Futures',    xy: '67', quarterly: true,  mkt: 'CF' },
  usdfut:    { ko: '미국달러 선물',   en: 'USD/KRW Futures',    xy: '75', quarterly: false, mkt: 'CF' },
  jpyfut:    { ko: '엔 선물',         en: 'JPY/KRW Futures',    xy: '76', quarterly: false, mkt: 'CF' },
  eurfut:    { ko: '유로 선물',       en: 'EUR/KRW Futures',    xy: '77', quarterly: false, mkt: 'CF' },
  cnyfut:    { ko: '위안 선물',       en: 'CNY/KRW Futures',    xy: '78', quarterly: false, mkt: 'CF' },
};

function jbody(obj, status = 200, extra = {}) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...CORS, ...extra },
  });
}
const num = (v) => {
  const n = parseFloat(String(v == null ? '' : v).replace(/,/g, ''));
  return isFinite(n) ? n : 0;
};
const pad2 = (n) => String(n).padStart(2, '0');
function kstNow() { return new Date(Date.now() + 9 * 3600 * 1000); }
function kstParts() {
  const d = kstNow();
  return {
    ymd: '' + d.getUTCFullYear() + pad2(d.getUTCMonth() + 1) + pad2(d.getUTCDate()),
    date: d, mins: d.getUTCHours() * 60 + d.getUTCMinutes(),
  };
}
/* 야간선물(18:00~05:00) 여부 */
function nightNow() { const m = kstParts().mins; return m >= 1080 || m < 510; }

/* ── KIS access token ─ 메모리 → Cloudflare KV(전역 영구 공유) → Cache API → 발급(singleflight) ── */
let memTok = null;
let tokPromise = null;
let memFut = null;
const lastMkt = {};
const lastQuote = {};    // 상품별 마지막 성공 시세(주간/야간 구분 포함) — 실패 시 이 값으로 유지
const lastMinute = {};   // 분봉 마지막 성공본 (code|barSec|mkt)   // 상품별로 마지막에 성공한 시장구분(CM/CF/F) — 다음 조회는 그 시장부터
async function kisToken(env) {
  if (memTok && memTok.exp > Date.now() + 1800000) return memTok.t;
  if (tokPromise) return tokPromise;
  tokPromise = (async () => {
    try {
      if (env.KIS_KV) {
        try {
          const kv = await env.KIS_KV.get('kis_token_v1', 'json');
          if (kv && kv.t && kv.exp > Date.now() + 1800000) {
            memTok = kv;
            return kv.t;
          }
        } catch (_) {}
      }
      const cache = caches.default;
      const key = new Request('https://kis-token.internal/token-v2');
      const hit = await cache.match(key);
      if (hit) {
        try {
          const j = await hit.json();
          if (j && j.t && j.exp > Date.now() + 1800000) { memTok = j; return j.t; }
        } catch (_) {}
      }
      if (!env.KIS_APP_KEY || !env.KIS_APP_SECRET) throw new Error('KIS secrets not bound');
      const r = await fetch(KIS_BASE + '/oauth2/tokenP', {
        method: 'POST',
        headers: { 'content-type': 'application/json; charset=utf-8' },
        body: JSON.stringify({ grant_type: 'client_credentials', appkey: env.KIS_APP_KEY, appsecret: env.KIS_APP_SECRET }),
      });
      const txt = await r.text();
      let j = {};
      try { j = JSON.parse(txt); } catch (_) {}
      if (!r.ok || !j.access_token) {
        if (hit) { try { const o = await hit.json(); if (o && o.t) { memTok = o; return o.t; } } catch (_) {} }
        throw new Error('token ' + r.status + ' ' + (j.msg1 || j.error_description || txt.slice(0, 140)));
      }
      const ttl = Math.max(600, (j.expires_in ? j.expires_in : 86400) - 600);
      memTok = { t: j.access_token, exp: Date.now() + ttl * 1000 };
      if (env.KIS_KV) {
        try { await env.KIS_KV.put('kis_token_v1', JSON.stringify(memTok), { expirationTtl: ttl }); } catch (_) {}
      }
      try {
        await cache.put(key, new Response(JSON.stringify(memTok), {
          headers: { 'content-type': 'application/json', 'cache-control': 'max-age=' + Math.min(ttl, 43200) },
        }));
      } catch (_) {}
      return memTok.t;
    } finally {
      tokPromise = null;
    }
  })();
  return tokPromise;
}

/* 모든 KIS 호출을 한 줄로 세워 초당 제한(EGW00201)을 피한다 — 4/sec 내외 */
let kisChain = Promise.resolve();
function kisQueue(fn, gap = 60) {
  const p = kisChain.then(async () => {
    try { return await fn(); }
    finally { await new Promise((r) => setTimeout(r, gap)); }
  });
  kisChain = p.catch(() => {});
  return p;
}

async function kisGet(env, path, params, trId, timeout = 9000) {
  return kisQueue(() => kisGetRaw(env, path, params, trId, timeout));
}

async function kisGetRaw(env, path, params, trId, timeout = 9000) {
  const token = await kisToken(env);
  const url = KIS_BASE + path + '?' + new URLSearchParams(params).toString();
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout);
  try {
    const r = await fetch(url, {
      signal: ctl.signal,
      headers: {
        'content-type': 'application/json; charset=utf-8',
        authorization: 'Bearer ' + token,
        appkey: env.KIS_APP_KEY,
        appsecret: env.KIS_APP_SECRET,
        tr_id: trId,
        custtype: 'P',
      },
    });
    const txt = await r.text();
    let j = null;
    try { j = JSON.parse(txt); } catch (_) {}
    return { status: r.status, json: j, text: txt };
  } finally { clearTimeout(timer); }
}

/* ── 최근월물 코드 : 결제월 두 번째 목요일 만기 ── */
function secondThursday(y, m) {
  const first = new Date(Date.UTC(y, m - 1, 1));
  const day = 1 + ((3 - first.getUTCDay() + 7) % 7) + 7;
  return new Date(Date.UTC(y, m - 1, day, 23, 59, 59));
}
const MONTH_CODE = ['', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C'];
function monthCands(y, m, product, count) {
  const out = [];
  let yy = y, mm = m;
  while (out.length < count) {
    if (!product.quarterly || [3, 6, 9, 12].includes(mm)) out.push({ y: yy, m: mm });
    mm += 1; if (mm > 12) { mm = 1; yy += 1; }
  }
  return out;
}
/* 단축코드 = A + xy(2) + 연도1 + 월2 (예: A01703 = 코스피200 선물 2027년 3월물, A01612 = 2026년 12월물) */
const fcode = (product, y, m) => 'A' + product.xy + String(y % 10) + pad2(m);

/* ── 현재가 ── */
function mapPrice(prod, id, code, o, extra = {}) {
  const sign = String(o.prdy_vrss_sign || '3');
  const chgAbs = num(o.futs_prdy_vrss != null ? o.futs_prdy_vrss : o.prdy_vrss);
  const chg = sign === '4' || sign === '5' ? -Math.abs(chgAbs) : (sign === '3' ? 0 : Math.abs(chgAbs));
  const pctAbs = Math.abs(num(o.futs_prdy_ctrt != null ? o.futs_prdy_ctrt : o.prdy_ctrt));
  return {
    ok: num(o.futs_prpr) > 0,
    src: 'kis', id, code,
    name: o.hts_kor_isnm || prod.ko,
    ko: prod.ko, en: prod.en,
    price: num(o.futs_prpr),
    change: chg,
    changePct: (sign === '4' || sign === '5' ? -1 : 1) * pctAbs,
    open: num(o.futs_oprc),
    high: num(o.futs_hgpr),
    low: num(o.futs_lwpr),
    prevClose: Math.abs(chg) > 0 ? num(o.futs_prpr) - chg : num(o.futs_prdy_clpr),
    volume: num(o.acml_vol),
    openInterest: num(o.hts_otst_stpl_qty),
    expiry: extra.expiry || '',
    night: !!extra.night,
    ts: Date.now(),
  };
}

async function quoteOnce(env, prod, code, mkt) {
  return kisGet(env, '/uapi/domestic-futureoption/v1/quotations/inquire-price',
    { FID_COND_MRKT_DIV_CODE: mkt, FID_INPUT_ISCD: code }, 'FHMIF10000000', 8000);
}

/* 만기 지난 월물은 건너뛰고 유효 월물을 고른다. 야간에는 야간선물(CM) 시세를 우선. */
async function priceOf(env, key, attempts = 3) {
  const prod = PRODUCTS[key];
  if (!prod) return { ok: false, error: 'unknown ' + key };
  const now = kstNow();
  const cands = monthCands(now.getUTCFullYear(), now.getUTCMonth() + 1, prod, attempts)
    .filter((c) => now < secondThursday(c.y, c.m));
  const isNight = nightNow();
  /* 야간장: 지수선물은 야간선물(CM)만 — 주간 종가(784.75)와 섞이면 3초마다 값이 널뛴다.
     금리·통화선물은 야간 체결이 없어 주간 마지막 체결가(CF)를 그대로 보여준다(값이 변하지 않아 널뛰지 않는다). */
  const order = isNight ? (prod.mkt === 'CF' ? ['CF', 'CM'] : ['CM']) : [prod.mkt === 'CF' ? 'CF' : 'F'];
  let last = null;
  for (const c of cands) {
    const code = fcode(prod, c.y, c.m);
    const expiry = c.y + '-' + pad2(c.m);
    for (let attempt = 0; attempt < 2; attempt++) {
      for (const mode of order) {
        const mkt = mode === 'CM' ? 'CM' : (prod.mkt === 'CF' ? 'CF' : 'F');
        let r = null;
        try { r = await quoteOnce(env, prod, code, mkt); } catch (e) {
          last = { ok: false, id: key, code, error: String(e.message || e) };
          continue;
        }
        const ok = r && r.status === 200 && r.json && r.json.output1 && num(r.json.output1.futs_prpr) > 0;
        if (ok) {
          lastMkt[key] = mode;
          const p = mapPrice(prod, key, code, r.json.output1, { expiry, night: mode === 'CM' });
          lastQuote[key] = { q: p, t: Date.now(), night: isNight };
          return p;
        }
        const msg1 = (r && r.json && r.json.msg1) || '';
        const msgCd = (r && r.json && r.json.msg_cd) || '';
        last = { ok: false, src: 'kis', id: key, code, mkt, msg: msg1 || msgCd || (r && r.text || '').slice(0, 120) };
        /* 초당 제한·인증 같은 일시 오류면 다음 월물로 넘어가지 않는다(엉뚱한 월물 가격 방지) */
        if (/^EGW/.test(msgCd) || /초당|유효하지 않은|잠시/.test(msg1)) return cacheOr(last, key, isNight);
      }
      /* 최근월물이 일시적 호출 제한으로 비면 다음 달로 넘기기 전에 한 번 더 시도 */
      await new Promise((res) => setTimeout(res, 300));
    }
  }
  return cacheOr(last || { ok: false, id: key, error: 'no candidate' }, key, isNight);
}

/* 이번 세션(주간/야간)의 마지막 성공값이 있으면 그 값을 유지 — 종가와 현재가가 번갈아 나오지 않게 */
function cacheOr(fallback, key, isNight) {
  const cache = lastQuote[key];
  if (cache && cache.night === isNight && Date.now() - cache.t < 20 * 60 * 1000) {
    return Object.assign({}, cache.q, { stale: true });
  }
  return fallback;
}

/* ── 일·주·월·년 봉 ── */
function mapDailyBars(list) {
  const bars = [];
  for (const b of list || []) {
    const t = b.stck_bsop_date;
    const c = num(b.futs_prpr || b.futu_prpr);
    if (!t || !c) continue;
    /* 상장 전 구간은 KIS가 기초지수 값(거래량 0·1)을 채워 준다 — 차트를 왜곡하므로 버린다 */
    if (num(b.acml_vol) < 2) continue;
    bars.push({
      t: t.slice(0, 4) + '-' + t.slice(4, 6) + '-' + t.slice(6, 8),
      o: num(b.futs_oprc || b.futu_oprc) || c,
      h: num(b.futs_hgpr || b.futu_hgpr) || c,
      l: num(b.futs_lwpr || b.futu_lwpr) || c,
      c,
      v: num(b.acml_vol),
    });
  }
  return bars.sort((a, b) => (a.t < b.t ? -1 : 1));
}
async function dailyChart(env, code, period, date1, date2, mkt) {
  const r = await kisGet(env, '/uapi/domestic-futureoption/v1/quotations/inquire-daily-fuopchartprice', {
    FID_COND_MRKT_DIV_CODE: mkt || 'F', FID_INPUT_ISCD: code,
    FID_INPUT_DATE_1: date1, FID_INPUT_DATE_2: date2, FID_PERIOD_DIV_CODE: period,
  }, 'FHKIF03020100', 12000);
  if (r.status !== 200 || !r.json) return { bars: [], err: (r.text || '').slice(0, 160) };
  return { bars: mapDailyBars(r.json.output2), msg: r.json.msg1 };
}

/* ── 분봉 : FID_HOUR_CLS_CODE = 봉 길이(초). 한 번에 최대 102건, 날짜·시각으로 이어 받기 ── */
function kstMsFrom(ymd, hms) {
  let h = +hms.slice(0, 2), mi = +hms.slice(2, 4);
  const base = Date.UTC(+ymd.slice(0, 4), +ymd.slice(4, 6) - 1, +ymd.slice(6, 8), h, mi);
  if (h >= 24) return base - 24 * 3600 * 1000 + 24 * 3600 * 1000; // 24시간 표기는 달력상 다음 날
  return base;
}
function barLabel(ymd, hms) {
  const d = kstMsFrom(ymd, hms);
  const dt = new Date(d);
  return dt.toISOString().slice(0, 16).replace('T', ' ');
}
function mapMinuteBars(list) {
  const out = [];
  for (const b of list || []) {
    const d = b.stck_bsop_date, hm = b.stck_cntg_hour || '';
    const c = num(b.futs_prpr);
    if (!d || !hm || !c) continue;
    out.push({
      t: barLabel(d, hm),
      o: num(b.futs_oprc) || c, h: num(b.futs_hgpr) || c, l: num(b.futs_lwpr) || c, c,
      v: num(b.cntg_vol),
    });
  }
  out.sort((a, b) => (a.t < b.t ? -1 : 1));
  const seen = new Set();
  return out.filter((b) => (seen.has(b.t) ? false : (seen.add(b.t), true)));
}
async function minuteChart(env, code, mkt, barSec, pages) {
  const all = [];
  const p0 = kstParts();
  let date = p0.ymd, hour = '235959';
  let err = '';
  for (let i = 0; i < pages; i++) {
    let r = null;
    for (let a = 0; a < 2; a++) {
      if (a) await new Promise((res) => setTimeout(res, 250));
      r = await kisGet(env, '/uapi/domestic-futureoption/v1/quotations/inquire-time-fuopchartprice', {
        FID_COND_MRKT_DIV_CODE: mkt, FID_INPUT_ISCD: code,
        FID_HOUR_CLS_CODE: String(barSec), FID_PW_DATA_INCU_YN: 'Y', FID_FAKE_TICK_INCU_YN: 'N',
        FID_INPUT_DATE_1: date, FID_INPUT_HOUR_1: hour,
      }, 'FHKIF03020200', 12000);
      if (r.status === 200 && r.json) break;
      err = (r.text || '').slice(0, 160);
    }
    if (!r || r.status !== 200 || !r.json) break;
    const bars = mapMinuteBars(r.json.output2);
    if (!bars.length) break;
    all.unshift(...bars);
    const first = bars[0];
    const [d, hm] = first.t.split(' ');
    let secs = (+hm.slice(0, 2)) * 3600 + (+hm.slice(3, 5)) * 60 - barSec;
    let dd = d.replace(/-/g, '');
    if (secs < 0) {            // 이른 시각 → 이전 영업일로 넘어간다
      const t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() - 1);
      dd = t.toISOString().slice(0, 10).replace(/-/g, '');
      secs += 24 * 3600;
    }
    if (secs < 8 * 3600) break; // 08:00 이전이면 그날 장 시작 전 → 중지
    date = dd; hour = pad2(Math.floor(secs / 3600)) + pad2(Math.floor((secs % 3600) / 60)) + '00';
    await new Promise((res) => setTimeout(res, 220));
  }
  const seen = new Set();
  const uniq = all.filter((b) => (seen.has(b.t) ? false : (seen.add(b.t), true)));
  /* 최근 30시간만 남긴다 — 주간장에 이어지는 야간장 봉까지 한 번에 보이게 */
  if (!uniq.length) return { bars: uniq, err };
  const lastMs = Date.parse(uniq[uniq.length - 1].t.replace(' ', 'T') + ':00Z');
  const cut = lastMs - 30 * 3600 * 1000;
  const bars = uniq.filter((b) => Date.parse(b.t.replace(' ', 'T') + ':00Z') >= cut);
  return { bars, err };
}
function aggregate(bars, n) {
  if (n <= 1) return bars;
  const out = [];
  let cur = null, cnt = 0;
  for (const b of bars) {
    if (!cur) { cur = { ...b }; cnt = 1; }
    else { cur.h = Math.max(cur.h, b.h); cur.l = Math.min(cur.l, b.l); cur.c = b.c; cur.v += b.v; cnt++; }
    if (cnt >= n) { out.push(cur); cur = null; cnt = 0; }
  }
  if (cur) out.push(cur);
  return out;
}

/* ── 해외선물(홍콩 HKFE) — 월물 코드 자동 생성 ── */
const HK_MONTH = ['F', 'G', 'H', 'J', 'K', 'M', 'N', 'Q', 'U', 'V', 'X', 'Z'];
function hkSymbols(base, n) {
  const d = kstNow();
  let y = d.getUTCFullYear(), m = d.getUTCMonth() + 1;
  const out = [];
  while (out.length < n) {
    out.push(base + HK_MONTH[m - 1] + String(y % 100).padStart(2, '0'));
    m += 1; if (m > 12) { m = 1; y += 1; }
  }
  return out;
}
async function overseasQuote(env, sym) {
  const r = await kisGet(env, '/uapi/overseas-futureoption/v1/quotations/inquire-price', { SRS_CD: sym }, 'HHDFC55010000', 8000);
  const o = (r.json && r.json.output1) || null;
  if (!o || num(o.last_price) <= 0) return { ok: false, id: sym, msg: (r.json && r.json.msg1) || '' };
  const chg = num(o.prev_diff_price) * (String(o.prev_diff_flag) === '4' || String(o.prev_diff_flag) === '5' ? -1 : 1);
  return {
    ok: true, src: 'kis', id: sym, symbol: sym,
    price: num(o.last_price), prev: num(o.prev_price), change: chg, changePct: num(o.prev_diff_rate),
    open: num(o.open_price), high: num(o.high_price), low: num(o.low_price), vol: num(o.vol),
    proc: ((o.proc_date || '') + ' ' + (o.proc_time || '')).trim(),
    expiry: '20' + sym.slice(-2) + '-' + pad2(HK_MONTH.indexOf(sym.slice(-3, -2)) + 1), ts: Date.now(),
  };
}

/* ═══════════════════════════════════════════════════════════════
   인베스팅닷컴 기준 지수 선물 — /investing/futures
   인베스팅닷컴(kr.investing.com) 「지수 선물」 페이지의 __NEXT_DATA__ 에서
   US 30(1175152) · US 500(1175153) · US Tech 100(1175151) · US 2000(1174944)
   실시간 파생(Cash) 호가를 그대로 읽어 온다. 앱의 지수 선물 4종을 이 값에 맞춘다.
   (CME 실물 선물가와는 기준이 달라 몇 % 차이가 난다 — 인베스팅 화면과 같은 값이 목표)
   ═══════════════════════════════════════════════════════════════ */
const INV_IDS = { '1175152': 'us30', '1175153': 'us500', '1175151': 'ustech100', '1174944': 'us2000' };
const INV_URL = 'https://kr.investing.com/indices/indices-futures';
let invMem = null;          // isolate 메모리 캐시 6초
let invLast = null;         // 마지막 성공값 (인베스팅이 막혀도 직전값 유지)

function invCollect(o, out, depth) {
  if (!o || typeof o !== 'object' || depth > 12) return;
  if (Array.isArray(o)) { for (const v of o) invCollect(v, out, depth + 1); return; }
  const id = o.id != null ? String(o.id) : '';
  if (id && INV_IDS[id] && typeof o.last === 'number' && o.last > 0) out[INV_IDS[id]] = o;
  for (const k in o) invCollect(o[k], out, depth + 1);
}
function invShape(q, key) {
  const last = num(q.last), pct = num(q.changeOneDayPercent), chg = num(q.changeOneDay);
  return {
    key, name: q.name || q.title || key, symbol: q.symbol || '',
    last, change: chg, changePct: pct,
    open: num(q.open), high: num(q.high), low: num(q.low),
    prev: last && chg ? last - chg : 0,
    t: q.lastUpdateTime || '',
  };
}
async function investingFutures() {
  const now = Date.now();
  if (invMem && now - invMem.t < 6000) return invMem.d;
  const ck = new Request('https://investing-cache.internal/futures-v1');
  const cache = caches.default;
  const hit = await cache.match(ck);
  if (hit) {
    try {
      const d = await hit.json();
      if (d && d.ok && now - num(d.ts) < 9000) { invMem = { t: now, d }; return d; }
    } catch (_) {}
  }
  let html = '';
  let status = 0;
  try {
    const r = await fetch(INV_URL, {
      headers: {
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
        accept: 'text/html,application/xhtml+xml',
        'accept-language': 'ko-KR,ko;q=0.9,en;q=0.8',
      },
    });
    status = r.status;
    if (r.ok) html = await r.text();
  } catch (e) {
    status = 0;
  }
  const out = {};
  if (html) {
    const m = html.match(/<script id="__NEXT_DATA__" type="application\/json">([\s\S]*?)<\/script>/);
    if (m) {
      try { invCollect(JSON.parse(m[1]), out, 0); } catch (_) {}
    }
  }
  const keys = Object.keys(out);
  if (keys.length) {
    const items = {};
    for (const k of keys) items[k] = invShape(out[k], k);
    const d = { ok: true, src: 'investing', url: INV_URL, ts: now, status, items };
    invLast = d;
    invMem = { t: now, d };
    try {
      await cache.put(ck, new Response(JSON.stringify(d), {
        headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'max-age=8' },
      }));
    } catch (_) {}
    return d;
  }
  /* 실패 → 직전 성공값(5분 이내) 또는 오류 사유 */
  if (invLast && now - invLast.ts < 5 * 60 * 1000) return Object.assign({}, invLast, { stale: true, status });
  return { ok: false, src: 'investing', status, error: html ? 'parse fail' : 'fetch fail', ts: now };
}

/* ═══════════════════════════════════════════════════════════════
   업비트·빗썸 원화마켓 전체 코인 — /coin/tickers?ex=upbit|bithumb
   각 거래소 공식 무료 API (시장 목록 v1/market/all + v1/ticker 100개 단위 청크)를
   서버에서 합쳐 앱에 필요한 필드만 추린다(업비트 307 · 빗썸 489).
   ═══════════════════════════════════════════════════════════════ */
const COIN_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';
const coinMem = {};
let coinLast = {};
async function coinTickers(ex) {
  const venue = ex === 'bithumb' ? 'bithumb' : 'upbit';
  const now = Date.now();
  if (coinMem[venue] && now - coinMem[venue].t < 5000) return coinMem[venue].d;
  const base = venue === 'bithumb' ? 'https://api.bithumb.com' : 'https://api.upbit.com';
  const ck = new Request('https://coin-cache.internal/tickers-' + venue + '-v1');
  const cache = caches.default;
  const hit = await cache.match(ck);
  if (hit) {
    try {
      const d = await hit.json();
      if (d && d.ok && now - num(d.ts) < 8000) { coinMem[venue] = { t: now, d }; return d; }
    } catch (_) {}
  }
  const getj = async (url) => {
    const r = await fetch(url, { headers: { 'user-agent': COIN_UA, accept: 'application/json' } });
    if (!r.ok) throw new Error(venue + ' ' + r.status);
    return r.json();
  };
  let items = [];
  try {
    const mk = await getj(base + '/v1/market/all?isDetails=false');
    const list = (Array.isArray(mk) ? mk : []).filter((x) => x && String(x.market || '').startsWith('KRW-'));
    const nameOf = {};
    for (const x of list) nameOf[x.market] = { ko: x.korean_name || '', en: x.english_name || '' };
    const markets = list.map((x) => x.market);
    const chunks = [];
    for (let i = 0; i < markets.length; i += 100) chunks.push(markets.slice(i, i + 100));
    const tick = await Promise.all(chunks.map((c) => getj(base + '/v1/ticker?markets=' + c.join(','))));
    for (const arr of tick) {
      for (const t of (Array.isArray(arr) ? arr : [])) {
        const p = num(t.trade_price);
        if (!(p > 0)) continue;
        const nmx = nameOf[t.market] || {};
        const prev = num(t.prev_closing_price);
        items.push({
          m: String(t.market || '').replace('KRW-', ''), ko: nmx.ko, en: nmx.en,
          p, c: num(t.signed_change_price), pc: num(t.signed_change_rate) * 100,
          prev, op: num(t.opening_price), hi: num(t.high_price), lo: num(t.low_price),
          vol: num(t.acc_trade_price_24h) || 0, vq: num(t.acc_trade_volume_24h) || 0,
          h52: num(t.highest_52_week_price), l52: num(t.lowest_52_week_price),
          t: num(t.trade_timestamp) || now,
        });
      }
    }
    if (!items.length) throw new Error('empty');
    items.sort((a, b) => b.vol - a.vol);
    const d = { ok: true, ex: venue, ts: now, count: items.length, items };
    coinLast[venue] = d;
    coinMem[venue] = { t: now, d };
    try {
      await cache.put(ck, new Response(JSON.stringify(d), {
        headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'max-age=6' },
      }));
    } catch (_) {}
    return d;
  } catch (e) {
    const last = coinLast[venue];
    if (last && now - last.ts < 3 * 60 * 1000) return Object.assign({}, last, { stale: true, error: String(e.message || e) });
    return { ok: false, ex: venue, ts: now, error: String(e.message || e) };
  }
}

/* ═══════════════════════════════════════════════════════════════
   인베스팅닷컴 실시간 경제 캘린더 — /investing/calendar
   kr.investing.com/economic-calendar 의 __NEXT_DATA__ →
   props.pageProps.state.economicCalendarStore.calendarEventsByDate 에
   그날 모든 지표가 이전·예상·**실제(actual)**·actualColor 까지 들어 있다.
   발표 시각에 맞춰 actual 이 채워지므로 앱은 30초마다 이 값을 다시 읽는다.
   ─ 시각(time)은 UTC ISO → KST(한국시간) 날짜·HH:MM 으로 바꿔 준다.
   ─ 30초 캐시(메모리 + Cache API). 실패하면 직전 성공값(10분) 유지.
   ═══════════════════════════════════════════════════════════════ */
const INV_CAL_URL = 'https://kr.investing.com/economic-calendar';
const INV_CAL_TTL = 30000;
const INV_IMP = { '1': 'Low', '2': 'Medium', '3': 'High' };
let invCalMem = null;      // isolate 메모리 캐시 30초
let invCalLast = null;     // 마지막 성공값

function invKst(iso) {
  const t = Date.parse(iso);
  if (!isFinite(t)) return null;
  const d = new Date(t + 9 * 3600 * 1000);   // UTC getter 로 KST 벽시계를 읽는다
  return {
    ts: t,
    date: d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()),
    time: pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()),
  };
}

function invCalShape(e) {
  const k = invKst(e && e.time);
  if (!k) return null;
  const imp = INV_IMP[String(e.importance || '')] || 'Low';
  const s = (v) => (v == null ? '' : String(v).trim());
  return {
    date: k.date, time: k.time, ts: k.ts,
    currency: s(e.currency).toUpperCase(), country: s(e.country),
    importance: imp, imp: imp === 'High' ? 3 : imp === 'Medium' ? 2 : 1,
    event: s(e.event), eventLong: s(e.eventLong), period: s(e.period),
    previous: s(e.previous), forecast: s(e.forecast), actual: s(e.actual),
    actualColor: s(e.actualColor), revisedFrom: s(e.revisedFrom), unit: s(e.unit),
    speech: !!e.isSpeech, path: s(e.path),
  };
}

async function investingCalendar() {
  const now = Date.now();
  if (invCalMem && now - invCalMem.t < INV_CAL_TTL) return invCalMem.d;
  const ck = new Request('https://investing-cache.internal/calendar-v1');
  const cache = caches.default;
  try {
    const hit = await cache.match(ck);
    if (hit) {
      const d = await hit.json();
      if (d && d.ok && now - num(d.ts) < INV_CAL_TTL) { invCalMem = { t: now, d }; return d; }
    }
  } catch (_) {}
  let html = '';
  let status = 0;
  try {
    const r = await fetch(INV_CAL_URL, {
      headers: {
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
        accept: 'text/html,application/xhtml+xml',
        'accept-language': 'ko-KR,ko;q=0.9,en;q=0.8',
      },
    });
    status = r.status;
    if (r.ok) html = await r.text();
  } catch (_) { status = 0; }

  let events = [];
  if (html) {
    const m = html.match(/<script id="__NEXT_DATA__" type="application\/json">([\s\S]*?)<\/script>/);
    if (m) {
      try {
        const j = JSON.parse(m[1]);
        const byDate = j && j.props && j.props.pageProps && j.props.pageProps.state
          && j.props.pageProps.state.economicCalendarStore
          && j.props.pageProps.state.economicCalendarStore.calendarEventsByDate;
        if (byDate && typeof byDate === 'object') {
          for (const k of Object.keys(byDate)) {
            for (const e of (Array.isArray(byDate[k]) ? byDate[k] : [])) {
              const x = invCalShape(e);
              if (x && x.event) events.push(x);
            }
          }
        }
      } catch (_) {}
    }
  }

  if (events.length) {
    events.sort((a, b) => a.ts - b.ts || b.imp - a.imp);
    const d = {
      ok: true, src: 'investing', url: INV_CAL_URL, ts: now, status,
      updated: new Date(now).toISOString(), count: events.length,
      fired: events.filter((e) => e.actual).length, events,
    };
    invCalLast = d;
    invCalMem = { t: now, d };
    try {
      await cache.put(ck, new Response(JSON.stringify(d), {
        headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'max-age=30' },
      }));
    } catch (_) {}
    return d;
  }
  if (invCalLast && now - invCalLast.ts < 10 * 60 * 1000) return Object.assign({}, invCalLast, { stale: true, status });
  return { ok: false, src: 'investing', status, ts: now, error: html ? 'parse fail' : 'fetch fail', events: [] };
}

/* ── 고속 프록시 화이트리스트 ── */
const ALLOW = new Set([
  'm.stock.naver.com', 'api.stock.naver.com', 'polling.finance.naver.com',
  'ac.stock.naver.com',
  'query1.finance.yahoo.com', 'query2.finance.yahoo.com',
  'quote.cnbc.com', 'webapi.cnbc.com', 'ts-api.cnbc.com', 'news.google.com',
  'api.upbit.com', 'api.bithumb.com', 'kr.investing.com',
]);

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const p = url.pathname;
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
    try {
      if (p === '/' || p === '/health') {
        return jbody({ ok: true, service: 'chartlive-proxy', v: '1.4.0', keys: !!env.KIS_APP_KEY && !!env.KIS_APP_SECRET,
          sameCred: !!env.KIS_APP_KEY && env.KIS_APP_KEY === env.KIS_APP_SECRET,
          keyHint: String(env.KIS_APP_KEY || '').slice(-2), night: nightNow(), t: new Date().toISOString() });
      }

      /* 국내선물 일괄 현재가 : /kis/futures?ids=kospi200,kosdaq150,... */
      if (p === '/kis/futures') {
        const ids = (url.searchParams.get('ids') || 'kospi200,kosdaq150,usdfut,ktb3,ktb10,eurfut,cnyfut,jpyfut');
        const keys = ids.split(',').map((s) => s.trim()).filter((k) => PRODUCTS[k]);
        /* 같은 isolate 안에서 2초 캐시 — 다중 클라이언트·중복 요청의 KIS 호출을 줄인다 */
        const now = Date.now();
        if (memFut && memFut.k === ids && now - memFut.t < 3000) return jbody(memFut.d, 200, { 'cache-control': 'public, max-age=2' });
        /* KIS 초당 호출 제한(EGW00201)이 있어 동시 3개까지만 병렬로, 실패한 종목만 1회 재시도 */
        const out = new Array(keys.length);
        let cursor = 0;
        const worker = async () => {
          while (true) {
            const i = cursor++;
            if (i >= keys.length) return;
            const k = keys[i];
            let r = await priceOf(env, k).catch((e) => ({ ok: false, id: k, error: String(e.message || e) }));
            if (!r || !r.ok) {
              await new Promise((res) => setTimeout(res, 250));
              const again = await priceOf(env, k).catch(() => null);
              if (again && again.ok) r = again;
            }
            out[i] = r;
          }
        };
        await Promise.all([worker(), worker()]);
        const d = { ok: true, ts: now, night: nightNow(), items: out };
        memFut = { k: ids, t: now, d };
        return jbody(d, 200, { 'cache-control': 'public, max-age=2' });
      }

      /* 국내선물 현재가 : /kis/future?id=kospi200 또는 ?id=A01703&product=kospi200 */
      if (p === '/kis/future' || p === '/kis/price') {
        const id = url.searchParams.get('id') || 'kospi200';
        if (PRODUCTS[id]) return jbody(await priceOf(env, id));
        const prod = PRODUCTS[url.searchParams.get('product') || 'kospi200'];
        const r = await kisGet(env, '/uapi/domestic-futureoption/v1/quotations/inquire-price',
          { FID_COND_MRKT_DIV_CODE: prod.mkt, FID_INPUT_ISCD: id }, 'FHMIF10000000');
        if (r.status !== 200 || !r.json) return jbody({ ok: false, code: id, error: (r.text || '').slice(0, 160) }, 502);
        return jbody(mapPrice(prod, prod.ko, id, r.json.output1 || {}));
      }

      if (p === '/kis/kospi200f') return jbody(await priceOf(env, 'kospi200'));

      /* 차트 : /kis/chart?id=kospi200&interval=D|W|M|Y|1|3|5|15|30|60|120|240&mkt=auto|F|CM */
      if (p === '/kis/chart' || p === '/kis/kospi200f/chart') {
        const id = p === '/kis/kospi200f/chart' ? 'kospi200' : (url.searchParams.get('id') || 'kospi200');
        const iv = (url.searchParams.get('interval') || 'D').toUpperCase();
        const mktParam = (url.searchParams.get('mkt') || 'auto').toUpperCase();
        let prod = PRODUCTS[id], code = null, expiry = '';
        if (prod) {
          const pr = await priceOf(env, id);
          code = pr.code; expiry = pr.expiry;
        } else { code = id; prod = PRODUCTS[url.searchParams.get('product') || 'kospi200']; }
        if (!code) return jbody({ ok: false, id, error: 'no code' }, 502);

        if (['D', 'W', 'M', 'Y'].includes(iv)) {
          const mk = prod.mkt === 'CF' ? 'CF' : 'F';
          const t = kstNow();
          const to = t.toISOString().slice(0, 10).replace(/-/g, '');
          const back = (days) => new Date(t.getTime() - days * 86400000).toISOString().slice(0, 10).replace(/-/g, '');
          /* KIS는 일·주·월봉을 직접 주고 연봉은 주지 않는다 → 연봉은 월봉을 해 단위로 묶는다 */
          const period = iv === 'Y' ? 'M' : iv;
          const span = iv === 'D' ? 400 : iv === 'W' ? 1500 : iv === 'M' ? 3200 : 4600;
          let bars = [];
          for (let attempt = 0; attempt < 3 && !bars.length; attempt++) {
            if (attempt) await new Promise((r) => setTimeout(r, 500));
            bars = (await dailyChart(env, code, period, back(span), to, mk)).bars;
          }
          if (iv === 'D' && bars.length >= 70) {
            const page2 = await dailyChart(env, code, 'D', back(span), bars[0].t.replace(/-/g, ''), mk);
            const seen = new Set(bars.map((b) => b.t));
            bars = page2.bars.filter((b) => !seen.has(b.t)).concat(bars);
          }
          /* 상장 전 기초지수 값(거래량 극소)이 앞에 붙는 경우가 있어, 최근 거래량의 1% 미만 봉은 걷어낸다 */
          if (bars.length > 5) {
            const lastV = bars[bars.length - 1].v || 0;
            const cut = Math.max(2, lastV * 0.001);
            const kept = bars.filter((b) => b.v >= cut);
            if (kept.length >= 5) bars = kept;
          }
          /* 일봉은 최근 5개월만 — 최근월물의 얇은 상장 초기 호가가 화면을 눌러 세로 폭을 잡아먹지 않게 */
          if (iv === 'D' && bars.length) {
            const cutoff = Date.now() - 150 * 86400000;
            const recent = bars.filter((b) => Date.parse(b.t + 'T00:00:00Z') >= cutoff);
            if (recent.length >= 20) bars = recent;
          }
          if (iv === 'Y' && bars.length) {
            const byYear = new Map();
            for (const b of bars) {
              const y = b.t.slice(0, 4);
              const cur = byYear.get(y);
              if (!cur) byYear.set(y, { ...b, t: y + '-12-31' });
              else { cur.h = Math.max(cur.h, b.h); cur.l = Math.min(cur.l, b.l); cur.c = b.c; cur.v += b.v; }
            }
            bars = Array.from(byYear.values()).sort((a, b) => (a.t < b.t ? -1 : 1));
          }
          return jbody({ ok: bars.length > 0, src: 'kis', id, code, expiry, interval: iv, bars: bars.slice(-400) },
            200, { 'cache-control': 'public, max-age=' + (iv === 'D' ? 120 : 600) });
        }

        const n = parseInt(iv, 10) || 1;
        const barSec = n * 60;
        /* 야간에는 야간선물(CM) 봉을 우선 — 지금 체결되는 세션을 보여준다 */
        const auto = prod.mkt === 'CF' ? 'CF' : (nightNow() ? 'CM' : 'F');
        const mkt = mktParam === 'AUTO' ? auto : mktParam;
        const pages = barSec <= 60 ? 2 : barSec <= 300 ? 2 : 1;
        let m = await minuteChart(env, code, mkt, barSec, pages);
        if (!m.bars.length) {                                   // 첫 시도가 초당 제한에 걸리면 한 번 더
          await new Promise((r) => setTimeout(r, 400));
          m = await minuteChart(env, code, mkt, barSec, pages);
        }
        const mkey = code + '|' + barSec + '|' + mkt;
        if (m.bars.length) lastMinute[mkey] = { bars: m.bars, t: Date.now() };
        else {
          const c = lastMinute[mkey];
          if (c && Date.now() - c.t < 15 * 60 * 1000) m = { bars: c.bars, err: 'stale' };   // 직전 유효 봉 유지
        }
        let note = '';
        if (!m.bars.length && barSec >= 120) {            // 2·4시간봉은 1시간봉을 묶는다
          const h = await minuteChart(env, code, mkt, 3600, 2);
          m = { bars: h.bars, err: h.err };
          if (h.bars.length) { note = 'agg3600'; }
        }
        let bars = note ? aggregate(m.bars, barSec / 3600) : m.bars;
        return jbody({ ok: bars.length > 0, src: 'kis', id, code, expiry, interval: iv, mkt, bars: bars.slice(-500), err: m.err, note },
          200, { 'cache-control': 'public, max-age=20' });
      }

      /* 홍콩 항셍 선물 최근월물 자동 : /kis/hkfront?id=HSI */
      if (p === '/kis/hkfront') {
        const base = url.searchParams.get('id') || 'HSI';
        const cands = hkSymbols(base, 3);
        const memKey = 'hk:' + base;
        for (const sym of cands) {
          try {
            const r = await overseasQuote(env, sym);
            if (r && r.ok) { lastQuote[memKey] = { q: Object.assign({}, r, { id: 'hsif' }), t: Date.now(), night: true }; return jbody(r); }
          } catch (_) { /* 다음 월물 시도 */ }
          await new Promise((res) => setTimeout(res, 300));
        }
        const c = lastQuote[memKey];
        if (c && Date.now() - c.t < 20 * 60 * 1000) return jbody(Object.assign({}, c.q, { stale: true }));
        return jbody({ ok: false, id: base, symbols: cands, error: 'no quote' });
      }

      /* 해외선물 : /kis/overseas?id=HSIZ26 */
      if (p === '/kis/overseas') {
        const id = url.searchParams.get('id') || '';
        const r = await kisGet(env, '/uapi/overseas-futureoption/v1/quotations/inquire-price',
          { SRS_CD: id }, 'HHDFC55010000');
        const o = (r.json && r.json.output1) || null;
        return jbody({
          ok: r.status === 200 && !!(o && num(o.last_price) > 0), status: r.status, id,
          rt_cd: r.json && r.json.rt_cd, msg_cd: r.json && r.json.msg_cd, msg: r.json && r.json.msg1,
          price: o ? num(o.last_price) : null, prev: o ? num(o.prev_price) : null,
          chg: o ? num(o.prev_diff_price) : null, pct: o ? num(o.prev_diff_rate) : null,
          open: o ? num(o.open_price) : null, high: o ? num(o.high_price) : null, low: o ? num(o.low_price) : null,
          vol: o ? num(o.vol) : null, proc: o ? ((o.proc_date || '') + ' ' + (o.proc_time || '')).trim() : '',
          raw: o ? undefined : (r.text || '').slice(0, 300),
        }, (r.status === 200 ? 200 : 502));
      }

      /* 인베스팅닷컴 기준 지수 선물 4종 : /investing/futures */
      if (p === '/investing/futures') {
        const d = await investingFutures();
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 6 : 2) });
      }

      /* 인베스팅닷컴 실시간 경제 캘린더 : /investing/calendar (30초 캐시) */
      if (p === '/investing/calendar') {
        const d = await investingCalendar();
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 30 : 5) });
      }

      /* 업비트·빗썸 전체 코인 : /coin/tickers?ex=upbit|bithumb */
      if (p === '/coin/tickers') {
        const d = await coinTickers((url.searchParams.get('ex') || 'upbit').toLowerCase());
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 5 : 2) });
      }

      /* 고속 프록시 : /proxy?url=...&ct=20 */
      if (p === '/proxy') {
        const target = url.searchParams.get('url');
        if (!target) return jbody({ ok: false, error: 'url required' }, 400);
        let tu;
        try { tu = new URL(target); } catch (_) { return jbody({ ok: false, error: 'bad url' }, 400); }
        if (!ALLOW.has(tu.hostname) || !/^https?:$/.test(tu.protocol)) return jbody({ ok: false, error: 'host not allowed', host: tu.hostname }, 403);
        const ct = Math.min(300, Math.max(0, parseInt(url.searchParams.get('ct') || '20', 10) || 20));
        const ck = new Request('https://proxy-cache.internal/' + encodeURIComponent(tu.toString()));
        const cache = caches.default;
        const hit = ct > 0 ? await cache.match(ck) : null;
        if (hit) return new Response(hit.body, { status: 200, headers: { ...CORS, 'content-type': hit.headers.get('content-type') || 'application/json; charset=utf-8', 'x-proxy': 'hit', 'cache-control': 'public, max-age=' + ct } });
        const ctl = new AbortController();
        const timer = setTimeout(() => ctl.abort(), 12000);
        let r;
        try {
          r = await fetch(tu.toString(), {
            signal: ctl.signal,
            headers: {
              'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
              accept: '*/*',
              'accept-language': 'ko-KR,ko;q=0.9,en;q=0.8',
              referer: tu.hostname.includes('naver') ? 'https://m.stock.naver.com/'
                : tu.hostname.includes('yahoo') ? 'https://finance.yahoo.com/' : 'https://' + tu.hostname + '/',
            },
          });
        } finally { clearTimeout(timer); }
        const buf = await r.arrayBuffer();
        const ctype = r.headers.get('content-type') || 'application/json; charset=utf-8';
        if (ct > 0 && r.ok) {
          const cc = new Response(buf, { status: 200, headers: { 'content-type': ctype, 'cache-control': 'max-age=' + ct } });
          ctx.waitUntil(cache.put(ck, cc));
        }
        return new Response(buf, { status: r.status, headers: { ...CORS, 'content-type': ctype, 'x-proxy': 'miss', 'cache-control': 'public, max-age=' + ct } });
      }

      return jbody({ ok: false, error: 'not found', path: p }, 404);
    } catch (e) {
      return jbody({ ok: false, error: String((e && e.message) || e) }, 500);
    }
  },
};

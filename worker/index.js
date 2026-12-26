/* ═══════════════════════════════════════════════════════════════
   chartlive-proxy  ·  Cloudflare Worker (ES module)  v1.4.0
   ─ 한투 KIS OpenAPI 중계 : 국내선물 시세·차트 (/kis/*)
   ─ 고속 시세/차트 프록시 : 화이트리스트 서버사이드 fetch (/proxy)
   ─ 실시간 경제 캘린더 : 인베스팅닷컴 __NEXT_DATA__ (/investing/calendar)
   ─ KIS 토큰 캐시 : 메모리 + Cache API (12h, 1분 1회 발급 제한 회피)
   시크릿은 Cloudflare Worker Secrets(KIS_APP_KEY·KIS_APP_SECRET)에서만 읽는다.
   ═══════════════════════════════════════════════════════════════ */

import { AsyncLocalStorage } from 'node:async_hooks';

const KIS_BASE = 'https://openapi.koreainvestment.com:9443';

/* ══ v1.10.28 · 버전 단일 원본 — /health · /ai/chat 응답이 이 상수만 읽는다(낡은 버전 표기 재발 차단) ══ */
const WORKER_VERSION = '1.10.31';
const SITE_VERSION = '4.12.93';
/* v1.10.29 · v4.12.90 — 소스 중앙 킬스위치(SOURCE_FLAGS). 경고가 들어오면 문제 소스만 false 로 바꿔 5분 만에 끈다.
   · kis·kiwoom = 국내 증권사(국내 시세) · hl = Hyperliquid(xyz 42 + core 60) · upbit = 업비트 공식 WS/REST
   · cnbc = 커버 못한 지수·선물·금리·미국주 전일 종가 · fxRef = Frankfurter 일일 기준환율(참고)
   · ostium·investing·okx = v4.12.90 에서 제거(약관 재배포 금지 · 스크레이핑) → 폴백도 기본 OFF
   · news_img·news_excerpt = 기사 사진·본문 발췌(저작권 안전선 2022가합558462) → 기본 OFF, 제목+언론사+시각+원문 링크만 */
const SOURCE_FLAGS = Object.freeze({
  kis: true, kiwoom: true, hl: true, upbit: true, cnbc: true, fxRef: true,
  ostium: false, investing: false, okx: false, gate: false, kucoin: false,
  news_img: false, news_excerpt: false,
});
/* ── 오리진 잠금 : 우리 사이트에서만 브라우저 API 를 부를 수 있다 ──
   허용 = 구 도메인(301 호환 · ALLOWED_ORIGINS) · dannyyoon7.github.io(깃허브 리다이렉트) · marketlive.kr / www.marketlive.kr(사용자 도메인 · https 전용) · 로컬 테스트(localhost / 127.0.0.1)
   ※ 2026-12-20 GitHub Pages HTTPS 인증서 발급 + Enforce HTTPS 활성화 완료 → 임시 응급 허용(http://marketlive.kr · http://www.marketlive.kr) 제거(v1.9.15).
   Origin 헤더가 아예 없는 호출(curl·서버·워커 자체)은 브라우저가 아니므로 통과시키고 CORS 헤더만 붙이지 않는다. */
const ALLOWED_ORIGINS = ['https://chartlive.github.io', 'https://dannyyoon7.github.io', 'https://marketlive.kr', 'https://www.marketlive.kr'];
/* ══ v1.10.19 · P0-1 CORS 경쟁조건 수정 ══
   이전: 모듈 전역 `let ACAO` 를 요청 시작 때 덮어쓰고 corsHeaders() 가 그 전역값을 읽었다 →
   핸들러가 여러 await(업스트림 fetch)를 거치는 사이 같은 아이솔레이트로 들어온 다른 요청이
   전역값을 바꿔 버려, 실사용자 응답에 다른 오리진(localhost 등) ACAO 가 섞였다(80건 중 1건 재현).
   지금: 요청 진입 시 계산한 오리진을 AsyncLocalStorage(요청별 저장소)에 넣고 corsHeaders() 가
   그 저장소의 값만 읽는다 — 동시 요청 간 오리진 오염 0건. */
const ACAO_FALLBACK = 'https://chartlive.github.io';
const ACAO_ALS = new AsyncLocalStorage();
function currentAcao() {
  try { const st = ACAO_ALS.getStore(); if (st && st.acao) return st.acao; } catch (_) {}
  return ACAO_FALLBACK;
}
function originAllowed(o) {
  if (!o) return false;
  if (ALLOWED_ORIGINS.includes(o)) return true;
  /* 로컬 테스트 : http://localhost:5173, http://127.0.0.1:8000 … (포트 자유) */
  if (/^http:\/\/(localhost|127\.0\.0\.1)(:\d{1,5})?$/.test(o)) return true;
  if (/^https:\/\/(localhost|127\.0\.0\.1)(:\d{1,5})?$/.test(o)) return true;
  return false;
}
function corsHeaders(acao) {
  return {
    'Access-Control-Allow-Origin': (acao || currentAcao()),
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': '*',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin',
    /* 기본 보안 헤더 */
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'DENY',
    'Referrer-Policy': 'no-referrer',
    'Cross-Origin-Resource-Policy': 'cross-origin',
  };
}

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
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...corsHeaders(), ...extra },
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
/* 야간선물(18:00~06:00) 여부 */
function nightNow() { const m = kstParts().mins; return m >= 1080 || m < 510; }
/* v4.12.69 · KRX·NXT 휴장일(성탄절·연말·신정) — 앱(app.js KR_HOLIDAYS)과 같은 목록.
   휴장일에는 주간 정규장이 없고 야간장도 열지 않는다 → 선물 마지막 거래 세션은 직전 야간장 마감, KRX 종가는 직전 거래일 종가. */
const KR_HOLIDAYS = new Set(['20261225', '20261231', '20270101']);
function isKrHolYmd(ymd) { return KR_HOLIDAYS.has(String(ymd || '')); }
/* 평일이면서 휴장이 아닌 거래일인가 */
function krTradeDay(ymd) {
  const dow = new Date(Date.UTC(+String(ymd).slice(0, 4), +String(ymd).slice(4, 6) - 1, +String(ymd).slice(6, 8))).getUTCDay();
  return dow >= 1 && dow <= 5 && !isKrHolYmd(ymd);
}
/* 직전 거래일 ymd(주말·휴장 건너뜀) */
function krPrevTradeYmd(ymd) {
  let back = 1, d = shiftYmd(ymd, -back);
  while (!krTradeDay(d) && back < 12) { back++; d = shiftYmd(ymd, -back); }
  return d;
}
/* 지금 KRX 정규장이 열려 있는가 (거래일 09:00~15:30 KST) */
function krRegularOpenNow(p) {
  const q = p || kstParts();
  return krTradeDay(q.ymd) && q.mins >= 9 * 60 && q.mins < 15 * 60 + 30;
}
/* 지금 기준 '직전 거래일 KRX 종가' 의 날짜(ymd) — 장 마감 뒤에는 오늘, 장전·주말·휴장이면 직전 거래일 */
function krLastCloseYmd(p) {
  const q = p || kstParts();
  return (krTradeDay(q.ymd) && q.mins >= 15 * 60 + 30) ? q.ymd : krPrevTradeYmd(q.ymd);
}

/* ═══════════════════════════════════════════════════════════════
   v4.8.31b · KV 다이어트 — 단기 캐시는 무료 Edge Cache(caches.default) + 인메모리(globalThis)
   KIS_KV 무료 한도(읽기 10만/일 · 쓰기 1천/일 · 삭제 1천/일)를 아끼기 위해
   수십 초 ~ 수시간짜리 캐시(ETF·국내주식·장중 스냅샷·선물 장중/야간 꺾은선·CFTC)는
   KIS_KV 를 쓰지 않고 전역 메모리 + Cache API 에만 둔다(둘 다 무제한 무료).
   KIS_KV 는 영구 보존 · 사용자 데이터(단축링크 · 대나무숲 · 기도 · 투표 · 리포트 · 방문 누적 · KIS 토큰)만. */
const GMEM = globalThis.__mlGMem || (globalThis.__mlGMem = new Map());
function gmemGet(key, ttlMs) {
  const m = GMEM.get(key);
  if (!m) return null;
  if (ttlMs != null && Date.now() - m.t >= ttlMs) return null;
  return m.d;
}
function gmemPeek(key) { const m = GMEM.get(key); return m ? m.d : null; }
function gmemSet(key, d) {
  GMEM.set(key, { t: Date.now(), d });
  if (GMEM.size > 300) { try { GMEM.delete(GMEM.keys().next().value); } catch (_) {} }
  return d;
}
function edgeStore() { try { return (typeof caches !== 'undefined' && caches && caches.default) ? caches.default : null; } catch (_) { return null; } }
function edgeReq(key) { return new Request('https://ml-edge.internal/' + encodeURIComponent(key)); }
/* 신선한 값만 — 메모리 → Cache API 순. d.ts 가 있으면 그 시각 기준으로 ttlMs 를 검사한다. */
async function edgeGetJson(key, ttlMs) {
  const m = gmemGet(key, ttlMs);
  if (m != null) return m;
  const cache = edgeStore();
  if (!cache) return null;
  try {
    const hit = await cache.match(edgeReq(key));
    if (hit) {
      const d = await hit.json();
      if (d && (d.ts == null || Date.now() - num(d.ts) < ttlMs)) return gmemSet(key, d);
    }
  } catch (_) {}
  return null;
}
/* 신선도 무관 — 실패 시 직전 성공값 폴백용(메모리 → Cache API) */
async function edgeGetJsonAny(key) {
  const m = gmemPeek(key);
  if (m != null) return m;
  const cache = edgeStore();
  if (!cache) return null;
  try {
    const hit = await cache.match(edgeReq(key));
    if (hit) {
      const d = await hit.json();
      if (d) return gmemSet(key, d);
    }
  } catch (_) {}
  return null;
}
async function edgePutJson(key, d, keepSec) {
  gmemSet(key, d);
  const cache = edgeStore();
  if (!cache) return;
  try {
    await cache.put(edgeReq(key), new Response(JSON.stringify(d), {
      headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'public, max-age=' + Math.max(60, Math.round(keepSec || 600)) },
    }));
  } catch (_) {}
}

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

/* KIS 호출 간격을 벌려 초당 제한(EGW00201)을 피한다.
   ⚠️ Cloudflare Workers 는 다른 요청에서 만든 Promise 를 기다릴 수 없어(handle_cross_request_promise_resolution),
   전역 promise 체인 대신 '마지막 호출 시각' 숫자만 공유한다. */
let kisLastAt = 0;
async function kisQueue(fn, gap = 90) {
  const now = Date.now();
  const wait = Math.max(0, kisLastAt + gap - now);
  kisLastAt = now + wait;
  if (wait) await new Promise((r) => setTimeout(r, wait));
  return fn();
}

async function kisGet(env, path, params, trId, timeout = 9000) {
  let last = null;
  for (let i = 0; i < 3; i++) {
    last = await kisQueue(() => kisGetRaw(env, path, params, trId, timeout));
    const cd = last && last.json && last.json.msg_cd;
    if (!(cd && /^EGW/.test(String(cd)))) return last;
    await new Promise((r) => setTimeout(r, 300 * (i + 1)));
  }
  return last;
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
/* 야간선물(CM) 분봉 커서 — KIS 야간장은 '거래일 18:00 ~ 거래일 30:00' 의 연장시각(24시제)을 쓴다.
   그래서 오늘 00:00~06:00 봉은 '전일 24:00~30:00' 이다. 23:59 로만 조회하면 새벽 봉을 통째로 놓쳐
   차트 마지막 봉이 상단 현재가와 어긋났다(799.70 vs 814.70).
   · 18:00 이후  : (오늘, 지금)                  — 진행 중인 야간장
   · 00:00~06:00 : (전일, 24:00+지금)             — 오늘 새벽 봉
   · 06:00~18:00 : (전일, 30:00)                 — 휴장, 직전 야간장 마지막 봉 */
function ymdPrev(ymd) {
  const t = new Date(String(ymd).slice(0, 4) + '-' + String(ymd).slice(4, 6) + '-' + String(ymd).slice(6, 8) + 'T00:00:00Z');
  t.setUTCDate(t.getUTCDate() - 1);
  return t.toISOString().slice(0, 10).replace(/-/g, '');
}
function cmCursor(p0) {
  const m = p0.mins;
  const f = (x) => pad2(Math.floor(x / 60)) + pad2(x % 60) + '00';
  if (m >= 1080) return { date: p0.ymd, hour: f(m) };
  if (m < 360) return { date: ymdPrev(p0.ymd), hour: f(1440 + m) };
  return { date: ymdPrev(p0.ymd), hour: '300000' };
}
/* 봉 라벨(일반 달력 시각) → 야간장 커서(거래일 + 연장시각). 18:00 이전 봉은 전일 24시제로 되돌린다 */
function cmPrevCursor(label, barSec) {
  const [ds, ts] = String(label || '').split(' ');
  if (!ds || !ts) return null;
  let h = +ts.slice(0, 2), mi = +ts.slice(3, 5);
  let d = ds.replace(/-/g, '');
  if (h < 12) { d = ymdPrev(d); h += 24; }
  let total = h * 60 + mi - Math.max(1, Math.ceil((barSec || 60) / 60));
  if (total < 0) { d = ymdPrev(d); total += 1440; }
  return { date: d, hour: pad2(Math.floor(total / 60)) + pad2(total % 60) + '00', mins: total };
}
/* 야간장(CM) 봉만 남긴다 — 18:00~06:10 사이만 실제 야간 체결이다 */
function nightBarOnly(b) {
  const hm = String(b.t || '').slice(11, 16);
  return hm >= '18:00' || hm < '06:10';
}
async function minuteChart(env, code, mkt, barSec, pages) {
  const all = [];
  const p0 = kstParts();
  const night = mkt === 'CM';
  const c0 = night ? cmCursor(p0) : null;
  let date = c0 ? c0.date : p0.ymd;
  let hour = c0 ? c0.hour : '235959';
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
    if (night) {
      /* 야간장 — 연장시각 커서로 되돌아가며 페이지를 이어 붙인다. 18:00 이전(주간장)이면 그만 */
      const nx = cmPrevCursor(first.t, barSec);
      if (!nx) break;
      date = nx.date; hour = nx.hour;
      if (nx.mins < 18 * 60) break;
    } else {
      const [d, hm] = first.t.split(' ');
      let secs = (+hm.slice(0, 2)) * 3600 + (+hm.slice(3, 5)) * 60 - barSec;
      let dd = d.replace(/-/g, '');
      if (secs < 0) {            // 이른 시각 → 이전 영업일로 넘어간다
        const t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() - 1);
        dd = t.toISOString().slice(0, 10).replace(/-/g, '');
        secs += 24 * 3600;
      }
      if (secs < 8 * 3600) break;   // 08:00 이전이면 그날 장 시작 전 → 중지
      date = dd; hour = pad2(Math.floor(secs / 3600)) + pad2(Math.floor((secs % 3600) / 60)) + '00';
    }
    /* v4.8.23 · 페이지 간 대기 축소(80ms) — kisQueue(90ms 간격)가 초당 제한을 막는다. 1분 야간 8페이지 응답 시간 단축 */
    await new Promise((res) => setTimeout(res, 80));
  }
  const seen = new Set();
  let uniq = all.filter((b) => (seen.has(b.t) ? false : (seen.add(b.t), true)));
  if (night) uniq = uniq.filter(nightBarOnly);
  /* v4.12.50 · 이상치 마지막 봉 가드 — 직전 봉 종가보다 5% 넘게 튀는 단일 봉(체결 오류·다른 세션 값)은 버린다 */
  if (uniq.length > 2) {
    const lb = uniq[uniq.length - 1], pb = uniq[uniq.length - 2];
    if (pb && pb.c > 0 && Math.abs(lb.c - pb.c) / pb.c > 0.05) uniq = uniq.slice(0, -1);
  }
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
   v1.9.21 · 인베스팅닷컴 지수 선물 차트 OHLC — /investing/candles?id=nqf|esf|ymf|rtyf&tf=pt15m&limit=500
   상단 실시간 시세(/investing/futures — kr.investing.com 「지수 선물」 __NEXT_DATA__)와
   같은 인베스팅 CFD 종목(pairId 1175151·1175153·1175152·1174944)의 캔들을
   endpoints.investing.com 공개 차트 API 에서 그대로 받아 온다.
   → 위(현재가·고가·저가)와 아래(차트 시가·고가·저가·종가)가 100% 같은 출처.
   tf: pt1m/pt3m/pt5m/pt15m/pt30m/pt1h/pt2h/pt4h/p1d/p1w/p1m (인베스팅 ISO 기간 표기)
   ═══════════════════════════════════════════════════════════════ */
const INV_PAIR = { nqf: '1175151', esf: '1175153', ymf: '1175152', rtyf: '1174944' };
const INV_TF_RE = /^(pt[1-9][0-9]*[mh]|p[1-9][0-9]*[dwm])$/;
const INV_CANDLE_URL = 'https://endpoints.investing.com/pd-instruments/v1/instruments/';
const INV_CANDLE_HDR = {
  'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36',
  accept: 'application/json',
  origin: 'https://kr.investing.com',
  referer: 'https://kr.investing.com/',
};
async function investingCandles(id, tf, limit) {
  const pair = INV_PAIR[id] || (/^1[0-9]{6}$/.test(id || '') ? id : '');
  if (!pair) return { ok: false, src: 'investing', id: id || '', error: 'bad id' };
  if (!INV_TF_RE.test(tf || '')) return { ok: false, src: 'investing', id, pair, tf, error: 'bad interval' };
  const lim = Math.max(2, Math.min(1500, Math.round(num(limit) || 300)));
  const now = Date.now();
  const ttlMs = /^pt/.test(tf) ? 12000 : 60000;          // 분봉 12초 · 일·주·월봉 60초
  const ck = 'inv-candles-' + pair + '-' + tf + '-' + lim;
  const fresh = await edgeGetJson(ck, ttlMs);
  if (fresh && fresh.ok && fresh.candles && fresh.candles.length) return fresh;
  let status = 0, j = null;
  try {
    const r = await fetch(INV_CANDLE_URL + pair + '/charts/candles/' + tf + '?limit=' + lim, { headers: INV_CANDLE_HDR });
    status = r.status;
    if (r.ok) j = await r.json();
  } catch (_) {}
  const arr = j && Array.isArray(j.candles) ? j.candles : null;
  if (arr && arr.length) {
    const candles = arr.map((c) => ({
      t: String(c.t || ''), o: num(c.o), h: num(c.h), l: num(c.l), c: num(c.c), v: num(c.v),
    })).filter((c) => c.t && c.o > 0 && c.h > 0 && c.l > 0 && c.c > 0);
    if (candles.length) {
      const d = { ok: true, src: 'investing', id, pair, tf, ts: now, status, candles };
      await edgePutJson(ck, d, 600);
      return d;
    }
  }
  /* 실패 → 직전 성공값(같은 키에 저장됐던 값)으로 잠깐 유지 */
  const prev = await edgeGetJsonAny(ck);
  if (prev && prev.ok && prev.candles && prev.candles.length) return Object.assign({}, prev, { stale: true, status });
  return { ok: false, src: 'investing', id, pair, tf, status, error: arr ? 'parse fail' : 'fetch fail', ts: now };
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
/* v1.9.22 · 페이지 __NEXT_DATA__ 가 SSR 빈 객체({})로 오는 경우가 잦아(장전 parse fail) 실제 이벤트 XHR API 를 1순위로 쓴다 */
const INV_CAL_API = 'https://kr.investing.com/economic-calendar/Service/getCalendarFilteredData';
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

/* v1.9.22 · 인베스팅 캘린더 AJAX 응답(HTML 표) 파서 — 이전·예상·실제·중요도·국가·통화 */
function invCalText(s) {
  return String(s || '')
    .replace(/<[^>]*>/g, ' ')
    .replace(/&nbsp;/gi, ' ').replace(/&amp;/gi, '&').replace(/&lt;/gi, '<').replace(/&gt;/gi, '>')
    .replace(/&quot;/gi, '"').replace(/&#39;/gi, "'").replace(/&#(\d+);/g, (_, n) => String.fromCharCode(+n))
    .replace(/&[a-z]+;/gi, ' ')
    .replace(/\s+/g, ' ').trim();
}
function invCalPeriodSplit(name) {
  const raw = String(name || '').replace(/\s+/g, ' ').trim();
  const m = /^(.*?)\s*\(([0-9]{1,4}\s*(?:월|분기|년|주|개월)|[1-4]\s*분기|Q[1-4]|[0-9]{4}\s*년?)\)$/.exec(raw);
  if (m && m[1].trim()) return { event: m[1].trim(), period: '(' + m[2].replace(/\s+/g, '') + ')' };
  return { event: raw, period: '' };
}
function invCalParseHtml(html) {
  const events = [];
  const rows = String(html || '').match(/<tr[^>]*id="eventRowId_\d+"[\s\S]*?<\/tr>/g) || [];
  for (const row of rows) {
    const dtm = /data-event-datetime="(\d{4})\/(\d{2})\/(\d{2})\s+(\d{2}):(\d{2})/.exec(row);
    if (!dtm) continue;
    const date = dtm[1] + '-' + dtm[2] + '-' + dtm[3];
    const time = dtm[4] + ':' + dtm[5];
    const ts = Date.parse(date + 'T' + time + ':00+09:00');
    if (!isFinite(ts)) continue;
    const flag = /<td[^>]*class="[^"]*flagCur[^"]*"[^>]*>([\s\S]*?)<\/td>/.exec(row);
    const flagHtml = flag ? flag[1] : '';
    const ctry = /title="([^"]*)"/.exec(flagHtml);
    const currency = (invCalText(flagHtml).match(/[A-Z]{3}/) || [''])[0];
    const country = ctry ? invCalText(ctry[1]) : '';
    const sent = /<td[^>]*class="[^"]*sentiment[^"]*"[^>]*>([\s\S]*?)<\/td>/.exec(row);
    const sentHtml = sent ? sent[1] : '';
    const key = /data-img_key="bull([1-3])"/.exec(sentHtml);
    const fullN = (sentHtml.match(/grayFullBullishIcon/g) || []).length;
    const impN = key ? +key[1] : Math.max(1, Math.min(3, fullN || 1));
    const importance = INV_IMP[String(impN)] || 'Low';
    const evTd = /<td[^>]*class="[^"]*left event[^"]*"[^>]*>([\s\S]*?)<\/td>/.exec(row);
    const evHtml = evTd ? evTd[1] : '';
    const aM = /<a[^>]*href="([^"]*)"[^>]*>([\s\S]*?)<\/a>/.exec(evHtml);
    const rawName = invCalText(aM ? aM[2] : evHtml);
    if (!rawName) continue;
    const np = invCalPeriodSplit(rawName);
    const actM = /<td[^>]*class="([^"]*)"[^>]*id="eventActual_\d+"[^>]*>([\s\S]*?)<\/td>/.exec(row);
    const actual = actM ? invCalText(actM[2]) : '';
    const actCls = actM ? actM[1] : '';
    const actualColor = /greenFont/.test(actCls) ? 'green' : (/redFont/.test(actCls) ? 'red' : '');
    const fcM = /<td[^>]*id="eventForecast_\d+"[^>]*>([\s\S]*?)<\/td>/.exec(row);
    const prM = /<td[^>]*id="eventPrevious_\d+"[^>]*>([\s\S]*?)<\/td>/.exec(row);
    const forecast = fcM ? invCalText(fcM[1]) : '';
    const previous = prM ? invCalText(prM[1]) : '';
    const path = (aM && aM[1]) ? aM[1] : '';
    events.push({
      date, time, ts, currency, country,
      importance, imp: impN,
      event: np.event, eventLong: np.event, period: np.period,
      previous, forecast, actual, actualColor, revisedFrom: '', unit: '',
      speech: false, path,
    });
  }
  return events;
}
/* 예전 경로 — 페이지 HTML 의 __NEXT_DATA__ (AJAX 가 실패할 때만 폴백) */
function invCalFromNext(html) {
  const events = [];
  const m = String(html || '').match(/<script id="__NEXT_DATA__" type="application\/json">([\s\S]*?)<\/script>/);
  if (!m) return events;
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
  return events;
}

async function investingCalendar() {
  const now = Date.now();
  if (invCalMem && now - invCalMem.t < INV_CAL_TTL) return invCalMem.d;
  const ck = new Request('https://investing-cache.internal/calendar-v2');
  const cache = caches.default;
  try {
    const hit = await cache.match(ck);
    if (hit) {
      const d = await hit.json();
      if (d && d.ok && now - num(d.ts) < INV_CAL_TTL) { invCalMem = { t: now, d }; return d; }
    }
  } catch (_) {}
  const today = invCalKstYmd(now);
  let events = [];
  let status = 0;
  let src = 'ajax';
  /* 1순위 · AJAX getCalendarFilteredData — 오늘 하루 전체 국가 이벤트 HTML */
  try {
    const body = new URLSearchParams();
    body.set('dateFrom', today); body.set('dateTo', today);
    body.set('timeZone', '88'); body.set('timeFilter', 'timeRemain');
    body.set('currentTab', 'custom'); body.set('limit_from', '0');
    const r = await fetch(INV_CAL_API, {
      method: 'POST',
      headers: {
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'accept': 'application/json, text/javascript, */*; q=0.01',
        'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
        'x-requested-with': 'XMLHttpRequest',
        'referer': INV_CAL_URL,
        'accept-language': 'ko-KR,ko;q=0.9,en;q=0.8',
      },
      body: body.toString(),
    });
    status = r.status;
    if (r.ok) {
      const j = await r.json();
      if (j && typeof j.data === 'string' && j.data) events = invCalParseHtml(j.data);
    }
  } catch (_) {}
  /* 2순위(폴백) · 페이지 HTML __NEXT_DATA__ */
  if (!events.length) {
    try {
      const r = await fetch(INV_CAL_URL, {
        headers: {
          'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
          accept: 'text/html,application/xhtml+xml',
          'accept-language': 'ko-KR,ko;q=0.9,en;q=0.8',
        },
      });
      if (!status) status = r.status;
      if (r.ok) { events = invCalFromNext(await r.text()); if (events.length) src = 'next'; }
    } catch (_) {}
  }

  if (events.length) {
    events.sort((a, b) => a.ts - b.ts || b.imp - a.imp);
    const d = {
      ok: true, src: 'investing', via: src, url: INV_CAL_URL, ts: now, status, date: today,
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
  return { ok: false, src: 'investing', status, ts: now, error: status ? 'parse fail' : 'fetch fail', date: today, events: [] };
}
function invCalKstYmd(now) {
  const d = new Date((now || Date.now()) + 9 * 3600 * 1000);
  return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
}

/* ═══════════════════════════════════════════════════════════════
   v1.5.0 · 공용 — 메모리 + Cache API 캐시, 네이버 직접 조회, 시장 시간
   ═══════════════════════════════════════════════════════════════ */
const mlMem = {};
async function cachedJSON(key, ttl, fn) {
  const now = Date.now();
  const m = mlMem[key];
  if (m && now - m.t < ttl) return m.d;
  const cache = caches.default;
  const ck = new Request('https://ml-cache.internal/' + encodeURIComponent(key));
  try {
    const hit = await cache.match(ck);
    if (hit) {
      const d = await hit.json();
      if (d && now - num(d.ts) < ttl) { mlMem[key] = { t: now, d }; return d; }
    }
  } catch (_) {}
  const d = await fn();
  if (d) mlMem[key] = { t: now, d };
  if (d && d.ok) {
    try {
      await cache.put(ck, new Response(JSON.stringify(d), {
        headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'max-age=' + Math.max(1, Math.round(ttl / 1000)) },
      }));
    } catch (_) {}
  }
  return d;
}
/* 성공한 응답만 캐시한다 — 실패(429 등)를 1시간짜리 캐시에 눌러앉히지 않기 위한 번역 전용 캐시 */
const okMem = {};
async function cachedJSONOk(key, ttl, fn) {
  const now = Date.now();
  const m = okMem[key];
  if (m && now - m.t < ttl) return m.d;
  const cache = caches.default;
  const ck = new Request('https://ml-cache.internal/ok/' + encodeURIComponent(key));
  try {
    const hit = await cache.match(ck);
    if (hit) {
      const d = await hit.json();
      if (d && d.ok && now - num(d.ts) < ttl) { okMem[key] = { t: now, d }; return d; }
    }
  } catch (_) {}
  const d = await fn();
  if (d && d.ok) {
    okMem[key] = { t: now, d };
    try {
      await cache.put(ck, new Response(JSON.stringify(d), {
        headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'max-age=' + Math.max(1, Math.round(ttl / 1000)) },
      }));
    } catch (_) {}
  }
  return d;
}
const NAVER_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';
async function naverJSON(path, timeout = 9000) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout);
  try {
    const r = await fetch('https://m.stock.naver.com' + path, {
      signal: ctl.signal,
      headers: { 'user-agent': NAVER_UA, accept: 'application/json', referer: 'https://m.stock.naver.com/' },
    });
    if (!r.ok) throw new Error('naver ' + r.status);
    return await r.json();
  } finally { clearTimeout(timer); }
}
function shiftYmd(ymd, days) {
  const t = Date.UTC(+ymd.slice(0, 4), +ymd.slice(4, 6) - 1, +ymd.slice(6, 8)) + days * 86400000;
  const d = new Date(t);
  return '' + d.getUTCFullYear() + pad2(d.getUTCMonth() + 1) + pad2(d.getUTCDate());
}
/* 한국 정규장 기준 시각 상태 — open(09:00~15:35) / closed(15:35 이후) / pre(개장 전) / weekend */
function marketPhase() {
  const p = kstParts();
  const dow = p.date.getUTCDay();
  if (dow === 0 || dow === 6) return 'weekend';
  if (isKrHolYmd(p.ymd)) return 'closed';   /* v4.12.69 · 휴장일 — 장전/장중 없이 '마감(직전 거래일 기준)' */
  if (p.mins < 9 * 60) return 'pre';
  if (p.mins <= 15 * 60 + 35) return 'open';
  return 'closed';
}
/* v4.8.22 · 장 마감 확정 구간 — 평일 15:30~18:10 KST (코스피·코스닥 스냅샷 15:30 확정점) */
function closeFinalWindow(p) {
  const dow = p.date.getUTCDay();
  if (dow === 0 || dow === 6) return false;
  return p.mins >= 15 * 60 + 30 && p.mins <= 18 * 60 + 10;
}

/* ═══════════════════════════════════════════════════════════════
   v1.5.0 · 한투 KIS 투자자 매매동향 1순위 + 네이버 폴백
   ─ 시장별 일별 : inquire-investor-daily-by-market (FHPTJ04040000)
   ─ 시장별 시세(시간대) : inquire-investor-time-by-market (FHPPG04650201)
   ─ 종목별 일별 : investor-trade-by-stock-daily (FHPTJ04160001)
   거래대금 단위는 KIS 가 백만원 → 앱은 억원(/100)으로 맞춘다.
   당일 값은 장 종료 후에야 확정되므로, 비어 있으면 네이버 당일치와 병합한다.
   ═══════════════════════════════════════════════════════════════ */
const MKT_KIS = { KOSPI: { iscd: '0001', mkt: 'KSP' }, KOSDAQ: { iscd: '1001', mkt: 'KSQ' } };
function investorRows(j) {
  const cands = [];
  if (!j) return cands;
  for (const k of ['output2', 'output1', 'output']) if (Array.isArray(j[k])) cands.push(j[k]);
  for (const a of cands) if (a.length && Object.keys(a[0] || {}).some((x) => /ntby/.test(x))) return a;
  return cands.find((a) => a.length) || [];
}
const PB = (o) => ({ p: num(o && o.prsn_ntby_tr_pbmn), f: num(o && o.frgn_ntby_tr_pbmn), o: num(o && o.orgn_ntby_tr_pbmn) });
const toEok = (v) => Math.round(v / 100);   // 백만원 → 억원

async function kisMarketDaily(env, market, days) {
  const M = MKT_KIS[market];
  if (!M) return null;
  const today = kstParts().ymd;
  /* 시장별 일별 API 는 FID_INPUT_DATE_1 을 '끝 날짜'로 보고 약 300거래일을 한 번에 준다. */
  let err = '';
  let msg = '';
  let rows = [];
  for (const back of [0, 1, 2, 3, 4]) {
    const end = shiftYmd(today, -back);
    const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/inquire-investor-daily-by-market', {
      FID_COND_MRKT_DIV_CODE: 'U', FID_INPUT_ISCD: M.iscd, FID_INPUT_DATE_1: end,
      FID_INPUT_ISCD_1: M.mkt, FID_INPUT_DATE_2: end, FID_INPUT_ISCD_2: M.iscd,
    }, 'FHPTJ04040000', 15000);
    if (!r || r.status !== 200 || !r.json) { err = (r && r.text || '').slice(0, 160); continue; }
    msg = r.json.msg1 || msg;
    rows = investorRows(r.json).map((o) => {
      const v = PB(o);
      return { d: String(o.stck_bsop_date || ''), p: toEok(v.p), f: toEok(v.f), o: toEok(v.o), close: num(o.bstp_nmix_prpr) };
    }).filter((x) => /^\d{8}$/.test(x.d));
    if (rows.length) break;
    await new Promise((res) => setTimeout(res, 120));
  }
  const seen = new Set();
  const uniq = rows.filter((x) => (seen.has(x.d) ? false : (seen.add(x.d), true)));
  uniq.sort((a, b) => (a.d < b.d ? 1 : -1));
  return { rows: uniq, msg, err };
}

async function kisMarketIntraday(env, market) {
  const M = MKT_KIS[market];
  if (!M) return null;
  /* v4.12.18 · 시장별 투자자매매동향(시세) FHPTJ04030000 — 파라미터는 fid_input_iscd(시장 KSP/KSQ)·fid_input_iscd_2(업종 0001/1001).
     (이전 TR FHPPG04650201 + FID_COND_MRKT_DIV_CODE=U 는 ERROR INVALID FID_COND_MRKT_DIV_CODE) */
  const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/inquire-investor-time-by-market', {
    fid_input_iscd: M.mkt, fid_input_iscd_2: M.iscd,
  }, 'FHPTJ04030000', 12000);
  if (!r || r.status !== 200 || !r.json) return { pts: [], err: (r && r.text || '').slice(0, 160) };
  if (String(r.json.rt_cd == null ? '0' : r.json.rt_cd) !== '0') return { pts: [], err: String(r.json.msg1 || r.json.msg_cd || '').slice(0, 160) };
  const outs = Array.isArray(r.json.output) ? r.json.output : (r.json.output ? [r.json.output] : []);
  const kp = kstParts();
  const nowHm = pad2(kp.date.getUTCHours()) + pad2(kp.date.getUTCMinutes());
  const rows = outs.map((o) => {
    const v = PB(o);
    const hm = String(o.bsop_hour || o.stck_cntg_hour || '').replace(/[^0-9]/g, '').slice(0, 4) || nowHm;
    return { hm, p: toEok(v.p), f: toEok(v.f), o: toEok(v.o) };
  }).filter((x) => /^\d{4}$/.test(x.hm));
  rows.sort((a, b) => (a.hm < b.hm ? -1 : 1));
  return { pts: rows, msg: r.json.msg1 || '', raw: r.json };
}

async function kisStockDaily(env, code, days) {
  const today = kstParts().ymd;
  /* 첫 호출은 '오늘'이 거래일이 아닐 수 있어(TIME LIMIT) 성공하는 날짜까지 하루씩 물러난다.
     요청 1회당 약 30거래일을 주므로, 더 긴 기간은 30일씩 창을 옮겨 이어 붙인다. */
  const out = [];
  let err = '';
  let base = null;
  for (let back = 0; back < 6 && !base; back++) {
    const end = shiftYmd(today, -back);
    const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/investor-trade-by-stock-daily', {
      FID_COND_MRKT_DIV_CODE: 'J', FID_COND_SCR_DIV_CODE: '20476', FID_INPUT_ISCD: code, FID_INPUT_DATE_1: end,
      FID_ORG_ADJ_PRC: '', FID_ETC_CLS_CODE: '',
    }, 'FHPTJ04160001', 15000);
    const got = (r && r.json) ? investorRows(r.json) : [];
    if (got.length) { base = end; pushStockRows(out, got); }
    else err = (r && r.json && r.json.msg1) || (r && r.text || '').slice(0, 120);
    await new Promise((res) => setTimeout(res, 100));
  }
  const nWin = days > 90 ? 5 : days > 40 ? 3 : days > 20 ? 2 : 1;
  for (let i = 1; i < nWin && base; i++) {
    const end = shiftYmd(base, -i * 30);
    const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/investor-trade-by-stock-daily', {
      FID_COND_MRKT_DIV_CODE: 'J', FID_COND_SCR_DIV_CODE: '20476', FID_INPUT_ISCD: code, FID_INPUT_DATE_1: end,
      FID_ORG_ADJ_PRC: '', FID_ETC_CLS_CODE: '',
    }, 'FHPTJ04160001', 15000);
    const got = (r && r.json) ? investorRows(r.json) : [];
    if (!got.length) break;
    pushStockRows(out, got);
    await new Promise((res) => setTimeout(res, 100));
  }
  const seen = new Set();
  const rows = out.filter((x) => (seen.has(x.d) ? false : (seen.add(x.d), true))).sort((a, b) => (a.d < b.d ? 1 : -1));
  return { rows, err: rows.length ? '' : err };
}
/* v1.10.2 (site 4.12.40) · 금액·매수/매도 수량·대금 필드 추가 — 신규 KIS 호출 0 (같은 FHPTJ04160001 응답에 이미 있음)
   단위: *_ntby/shnu/seln_tr_pbmn = 백만원 → 억원(소수 1자리, Math.round(v/10)/10). acml_tr_pbmn = 원 → 억원.
   앱은 이 값으로 금액(억) 환산 · 누적 선그래프 · 추정 평단(매수대금÷매수수량) · 쌍끌이 배지를 만든다. */
function pushStockRows(out, got) {
  const eok = (v) => Math.round(num(v) / 10) / 10;          // 백만원 → 억원 (소수 1자리)
  for (const o of got) {
    const d = String(o.stck_bsop_date || '');
    if (!/^\d{8}$/.test(d)) continue;
    out.push({
      d, c: num(o.stck_clpr), p: num(o.prsn_ntby_qty), f: num(o.frgn_ntby_qty), o: num(o.orgn_ntby_qty),
      pa: eok(o.prsn_ntby_tr_pbmn), fa: eok(o.frgn_ntby_tr_pbmn), oa: eok(o.orgn_ntby_tr_pbmn),
      pb: num(o.prsn_shnu_vol), fb: num(o.frgn_shnu_vol), ob: num(o.orgn_shnu_vol),
      ps: num(o.prsn_seln_vol), fs: num(o.frgn_seln_vol), os: num(o.orgn_seln_vol),
      pba: eok(o.prsn_shnu_tr_pbmn), fba: eok(o.frgn_shnu_tr_pbmn), oba: eok(o.orgn_shnu_tr_pbmn),
      psa: eok(o.prsn_seln_tr_pbmn), fsa: eok(o.frgn_seln_tr_pbmn), osa: eok(o.orgn_seln_tr_pbmn),
      tv: num(o.acml_vol), ta: Math.round(num(o.acml_tr_pbmn) / 1e7) / 10,
    });
  }
}

async function naverMarketTrend(market) {
  const j = await naverJSON('/api/index/' + market + '/trend');
  const d = Array.isArray(j) ? j[0] : j;
  if (!d) return null;
  return { d: String(d.bizdate || '').slice(0, 8), p: num(d.personalValue), f: num(d.foreignValue), o: num(d.institutionalValue) };
}

/* 시장 매매동향 — 일별 시계열(days) + 오늘 시간대별(intraday) */
async function marketTrend(env, market, days, forceIntra) {
  const M = { KOSPI: 'KOSPI', KOSDAQ: 'KOSDAQ', FUT: 'FUT' }[market] || 'KOSPI';
  const isFut = M === 'FUT';
  const today = kstParts().ymd;
  let rows = [], src = '';
  let intra = { pts: [], src: '' };
  let kisErr = '';
  if (!isFut) {
    const k = await kisMarketDaily(env, M, days).catch((e) => { kisErr = String(e.message || e); return null; });
    if (k && k.rows.length) { rows = k.rows; src = 'kis'; }
    if (k && k.err) kisErr = k.err;
    /* v4.12.18 · 시간대별 누적 스냅샷 — 장중·마감 확정 구간 모두 Edge+KV 병합본을 읽는다.
       (이전 KIS 시간대 TR FHPPG04650201 은 잘못된 TR ID 라 늘 빈 응답 → 스냅샷이 유일한 09:00~15:30 원천.
        KIS 시세(FHPTJ04030000)는 시간대 시계열이 아닌 현재 스냅샷 1개라 intradaySnapshot 샘플의 보조 원천으로만 쓴다) */
    const finRow = rows[0] && rows[0].d === today ? rows[0] : null;
    const snap = await intradaySnapshot(env, M, finRow).catch(() => null);
    const snapPts = (snap && Array.isArray(snap.pts)) ? snap.pts : [];
    if (snapPts.length) intra = { pts: snapPts, src: 'snapshot' };
  }
  /* 네이버 — 오늘 확정치 보강 + KIS 가 비었을 때 폴백 (선물은 네이버가 1순위) */
  let nv = null;
  try { nv = await naverMarketTrend(M); } catch (_) {}
  if (nv) {
    if (isFut || !rows.length) { rows = [{ d: nv.d, p: nv.p, f: nv.f, o: nv.o }]; src = 'naver'; }
    else if (nv.d && nv.d !== rows[0].d) {
      /* KIS 당일 잠정치가 비었거나 직전 영업일이면 네이버 당일 확정치로 채운다 */
      if (nv.d >= rows[0].d) { rows.unshift({ d: nv.d, p: nv.p, f: nv.f, o: nv.o, nv: 1 }); src = 'kis+naver'; }
    }
  }
  /* v1.10.11 · 선물(FUT) 장 개장 전(08:45 이전)에는 네이버가 오늘 날짜에 0/0/0을 준다 —
     그 0을 '오늘 확정치'로 내보내면 홈·상세가 '야간장 마감 확정 · 0억'을 띄운다(리포트는 +2,680/-3,158/+753).
     값이 전부 0인 오늘 행은 버리고 KV FUT_HIST_KEY 의 직전 확정일 행으로 폴백한다. */
  let futZeroToday = false;
  if (isFut && rows[0] && rows[0].d === today && (Math.abs(num(rows[0].p)) + Math.abs(num(rows[0].f)) + Math.abs(num(rows[0].o))) === 0) {
    futZeroToday = true;
    let histRows = [];
    try {
      const raw = await kvD1FirstJson(env, FUT_HIST_KEY, 0);
      const items = (raw && Array.isArray(raw.items) ? raw.items : []).filter((x) => x && /^\d{8}$/.test(String(x.d || '')) && (Math.abs(num(x.p)) + Math.abs(num(x.f)) + Math.abs(num(x.o))) > 0);
      items.sort((a, b) => (a.d < b.d ? 1 : -1));
      histRows = items.slice(0, Math.max(10, Math.min(160, days || 30))).map((x) => ({ d: x.d, p: x.p, f: x.f, o: x.o }));
    } catch (_) {}
    if (histRows.length) { rows = histRows; src = 'kv'; }
  }
  /* v4.8.16 · 선물(FUT)도 장중 5분 꺾은선을 KV 에 누적해 내려준다 */
  if (isFut) {
    const st = await futIntradayUpdate(env, nv).catch(() => null);
    if (st && st.pts && st.pts.length) intra = { pts: st.pts, src: 'kv' };
  }
  /* v4.8.23 · 선물(FUT) — 야간 미결제(ΔOI) 수급 스냅샷 */
  let night = null;
  if (isFut) { try { night = await futNightView(env); } catch (_) {} }
  /* v4.12.69 · 휴장일에는 오늘 장중 스냅샷(있더라도)을 내보내지 않는다 — 홈이 '장중 잠정 09:08'을 띄우던 원인 */
  if (isKrHolYmd(today)) intra = { pts: [], src: '' };
  const latest = rows[0] || null;
  return {
    ok: !!latest, src: src || 'none', market: M, ts: Date.now(),
    phase: marketPhase(), today,
    bizdate: latest ? latest.d : '',
    personalValue: latest ? latest.p : null, foreignValue: latest ? latest.f : null, institutionalValue: latest ? latest.o : null,
    unit: '억원',
    rows: rows.slice(0, Math.max(10, Math.min(160, days || 30))),
    intraday: { date: today, src: intra.src || 'none', pts: intra.pts || [] },
    ...(isFut ? { todayPending: futZeroToday, night: night || { date: '', pts: [], latest: null, session: '', live: false } } : {}),
    note: kisErr ? String(kisErr).slice(0, 120) : '',
  };
}

/* v4.8.22 · 장 마감 확정치(오늘) — 넘겨받은 당일 행(rows[0])이 없으면 네이버 당일 값으로 */
async function trendFinalToday(market, finalRow, today) {
  if (finalRow && String(finalRow.d) === today) return { p: num(finalRow.p), f: num(finalRow.f), o: num(finalRow.o) };
  try {
    const nv = await naverMarketTrend(market);
    if (nv && nv.d === today) return { p: nv.p, f: nv.f, o: nv.o };
  } catch (_) {}
  return null;
}

/* 장중 스냅샷 — KIS 시간대별 TR 이 없을 때 09:00~15:30 축을 채울 실데이터
   v4.8.22 · 장 마감 확정 구간(평일 15:30~18:10)에는 15:30 확정점을 마지막 점으로 추가·갱신
   v4.12.18 · 전역 KV + Edge 캐시 유니온 병합 · 크론 5분 샘플 — Cloudflare 콜로마다 따로 쌓인
              부분 스냅샷(예: 14:30~15:30 꼬리 2~3점)이 긴 시계열을 덮어쓰던 문제 수정 */
function trIntraUnionPts(a, b) {
  const map = new Map();
  for (const src of [a, b]) {
    if (!Array.isArray(src)) continue;
    for (const x of src) {
      if (!x) continue;
      const hm = String(x.hm || '').replace(/[^0-9]/g, '').slice(0, 4);
      if (hm.length !== 4) continue;
      map.set(hm, Object.assign({}, x, { hm }));
    }
  }
  return Array.from(map.values()).sort((x, y) => (x.hm < y.hm ? -1 : x.hm > y.hm ? 1 : 0)).slice(-160);
}
async function intradaySnapshot(env, market, finalRow) {
  const p = kstParts();
  const today = p.ymd;
  const key = 'tr_in_v2_' + market + '_' + today;
  let curE = null, curK = null;
  try { curE = await edgeGetJsonAny(key); } catch (_) {}
  try { curK = await kvD1FirstJson(env, key, 3 * 86400); } catch (_) {}   /* v1.10.26 · D1 우선 → KV 폴백 */
  /* Edge(콜로별) · KV(전역) 중 더 많은 점을 유니온으로 합친다 — 짧은 쪽이 긴 쪽을 지우지 못한다 */
  const st = {
    pts: trIntraUnionPts(curE && curE.pts, curK && curK.pts),
    at: Math.max(num(curE && curE.at) || 0, num(curK && curK.at) || 0),
    finAt: Math.max(num(curE && curE.finAt) || 0, num(curK && curK.finAt) || 0),
  };
  /* v4.12.18 · 전역 KV 가 비어 있으면 이 콜로의 스냅샷이라도 KV에 씨앗으로 저장(다른 콜로가 읽어 유니온) */
  let dirty = !curK && st.pts.length > 0;
  const save = async () => {
    st.pts = trIntraUnionPts(st.pts);
    try { await edgePutJson(key, st, 3 * 86400); } catch (_) {}
    /* v1.9.35 · KV 쓰기 한도 보호 — 장중 5분 점마다 KV 에 쓰던 것을 30분에 한 번(+첫 씨앗·15:30 확정)으로 줄인다. 매 5분 점은 Edge Cache 에 그대로 누적 */
    const km = kstParts().mins;
    if (!curK || st.finAt || km % 30 < 5) {
      const ok = await d1kvPut(env, key, st, 3 * 86400);
      if (!ok) { try { if (env.KIS_KV) await env.KIS_KV.put(key, JSON.stringify(st), { expirationTtl: 3 * 86400 }); } catch (_) {} }
    }
  };
  const phase = marketPhase();
  /* v1.10.13 · 소라 P1-2 — 4분 스로틀이라 홈 수급 카드가 '14:00 기준'에 4~5분 고정됐다 → 60초마다 새 점 + st.at 갱신 */
  if (phase === 'open' && p.mins < 15 * 60 + 30 && Date.now() - st.at > 60 * 1000) {
    try {
      const hm = pad2(p.date.getUTCHours()) + pad2(p.date.getUTCMinutes());
      let v = null;
      try { const nv = await naverMarketTrend(market); if (nv && nv.d === today) v = { p: nv.p, f: nv.f, o: nv.o }; } catch (_) {}
      if (!v) {
        /* 네이버가 비면 KIS 시세 스냅샷(FHPTJ04030000)으로 보강 — 현재까지 누적 순매수(억원) */
        try { const ki = await kisMarketIntraday(env, market); if (ki && ki.pts && ki.pts.length) v = { p: ki.pts[0].p, f: ki.pts[0].f, o: ki.pts[0].o }; } catch (_) {}
      }
      if (v) {
        const last = st.pts[st.pts.length - 1];
        if (!last || last.hm !== hm) st.pts.push({ hm, p: v.p, f: v.f, o: v.o });
        st.at = Date.now(); dirty = true;
      }
    } catch (_) {}
  } else if (phase !== 'weekend' && closeFinalWindow(p)) {
    /* v4.8.22 · 장 마감 확정(15:30) — 15:30 확정점(hm '1530')을 마지막 점으로. 60초에 한 번만 저장.
       v4.12.18 · 스냅샷이 비어 있어도 확정점은 반드시 저장한다. */
    const fin = await trendFinalToday(market, finalRow, today);
    if (fin) {
      const kept = st.pts.filter((x) => /^\d{4}$/.test(String(x.hm)) && String(x.hm) <= '1530');
      if (kept.length !== st.pts.length) { st.pts = kept; dirty = true; }
      const last = st.pts[st.pts.length - 1];
      const same = !!(last && last.hm === '1530' && last.p === fin.p && last.f === fin.f && last.o === fin.o);
      if (!same && (dirty || Date.now() - st.finAt > 60000)) {
        const pt = { hm: '1530', p: fin.p, f: fin.f, o: fin.o };
        if (last && last.hm === '1530') st.pts[st.pts.length - 1] = pt; else st.pts.push(pt);
        st.at = Date.now(); st.finAt = Date.now(); dirty = true;
      }
    }
  }
  if (dirty) await save();
  return st;
}

async function stockTrend(env, code, days) {
  let rows = [], src = '', err = '';
  const k = await kisStockDaily(env, code, days).catch((e) => { err = String(e.message || e); return null; });
  const krows = (k && k.rows) ? k.rows : [];
  const krxTop = krows.length ? krows[0] : null;   /* v1.9.28 · KIS stck_clpr = KRX 정규장 종가 */
  if (k && k.rows.length) { rows = k.rows; src = 'kis'; }
  if (k && k.err) err = k.err;
  let nv = [];
  try {
    const j = await naverJSON('/api/stock/' + encodeURIComponent(code) + '/trend');
    nv = (Array.isArray(j) ? j : []).map((x) => ({
      d: String(x.bizdate || '').slice(0, 8), c: num(x.closePrice), p: num(x.individualPureBuyQuant),
      f: num(x.foreignerPureBuyQuant), o: num(x.organPureBuyQuant), r: num(x.foreignerHoldRatio),
    })).filter((x) => /^\d{8}$/.test(x.d));
  } catch (_) {}
  const hold = {};
  for (const x of nv) if (isFinite(x.r) && x.r > 0) hold[x.d] = x.r;
  if (!rows.length && nv.length) { rows = nv.map(({ d, c, p, f, o }) => ({ d, c, p, f, o })); src = 'naver'; }
  else if (rows.length && nv.length && nv[0].d > rows[0].d) {
    rows.unshift({ d: nv[0].d, c: nv[0].c, p: nv[0].p, f: nv[0].f, o: nv[0].o, nv: 1 });
    src = 'kis+naver';
  }
  for (const r of rows) if (hold[r.d] && !isFinite(r.r)) r.r = hold[r.d];
  rows.sort((a, b) => (a.d < b.d ? 1 : -1));
  return { ok: rows.length > 0, code, src: src || 'none', ts: Date.now(), phase: marketPhase(), today: kstParts().ymd, rows: rows.slice(0, Math.max(12, days || 12)),
    krxClose: krxTop ? krxTop.c : null, krxDate: krxTop ? krxTop.d : '', krxPrevClose: krows.length > 1 ? krows[1].c : null,
    note: err ? String(err).slice(0, 120) : '' };
}

/* ═══════════════════════════════════════════════════════════════
   v1.10.2 (site 4.12.40) · 📉 공매도 3단 + 수급주체별 상위 (0원 · Edge Cache · KV 쓰기 0)
   ─ /short/top?mkt=kr|kospi|kosdaq  : KIS FHPST04820000 공매도 상위종목 (최대 30 · 시장별)
   ─ /short/stock?code=005930        : KIS FHPST04830000 공매도 일별추이 (거래량·비중·대금)
   ─ /supply/top?who=foreign|org&market=ALL|KOSPI|KOSDAQ&period=DAY|WEEK|MONTH
                                       : 네이버 trendForeignOrg (외국인·기관 순매수 비중 상위 · ST만 · >100% 이상치 제외)
   ⚠️ 공매도 '잔고(순보유잔고)'·'과열종목 목록'은 KRX 데이터마켓 전용(KIS 없음).
      2026-12-25 KRX 통계 화면 로그인 해제 후 재실측 → 추가 예정. 없는 값을 지어내지 않는다. */
const SHORT_MKT = { kr: '0000', kospi: '0001', kosdaq: '1001' };
const shortTtl = () => (marketPhase() === 'open' ? 120000 : 600000);
function shortSign(o) { const s = String(o && o.prdy_vrss_sign || '3'); return (s === '4' || s === '5') ? -1 : 1; }

async function shortTopRaw(env, mkt) {
  const iscd = SHORT_MKT[mkt] || '0000';
  const r = await kisGet(env, '/uapi/domestic-stock/v1/ranking/short-sale', {
    fid_cond_mrkt_div_code: 'J', fid_cond_scr_div_code: '20482', fid_input_iscd: iscd,
    fid_period_div_code: 'D', fid_input_cnt_1: '0',
    fid_aply_rang_vol: '', fid_trgt_exls_cls_code: '', fid_trgt_cls_code: '',
    fid_aply_rang_prc_1: '', fid_aply_rang_prc_2: '',
  }, 'FHPST04820000', 12000);
  const j = r && r.json ? r.json : null;
  const out = j && Array.isArray(j.output) ? j.output : [];
  const rows = out.map((o) => ({
    code: String(o.mksc_shrn_iscd || '').trim(),
    name: String(o.hts_kor_isnm || '').trim(),
    price: num(o.stck_prpr),
    diff: shortSign(o) * num(o.prdy_vrss),
    pct: shortSign(o) * num(o.prdy_ctrt),
    vol: num(o.acml_vol), tradAmt: num(o.acml_tr_pbmn),
    qty: num(o.ssts_cntg_qty), rlim: num(o.ssts_vol_rlim),
    samt: num(o.ssts_tr_pbmn), arlim: num(o.ssts_tr_pbmn_rlim),
    avgPrice: num(o.avrg_prc),
    d1: (/^\d{8}$/.test(String(o.stnd_date1 || '')) && Number(o.stnd_date1) > 19000000) ? String(o.stnd_date1) : '',
    d2: (/^\d{8}$/.test(String(o.stnd_date2 || '')) && Number(o.stnd_date2) > 19000000) ? String(o.stnd_date2) : '',
  })).filter((x) => x.code && (x.qty || x.rlim || x.samt));
  return { rows, msg: (j && (j.msg1 || j.msg_cd)) || (r ? ('HTTP ' + r.status + ' ' + String(r.text || '').slice(0, 120)) : 'no response') };
}

async function shortTop(env, mkt) {
  const key = 'short_top_v1_' + mkt;
  const ttl = shortTtl();
  const d = await cachedJSON(key, ttl, async () => {
    try {
      const got = await shortTopRaw(env, mkt);
      if (got.rows.length) {
        const rows = got.rows.slice(0, 30);
        const res = { ok: true, mkt, src: 'kis', ts: Date.now(), phase: marketPhase(), today: kstParts().ymd,
          d1: rows[0].d1 || '', d2: rows[0].d2 || '', rows, note: '' };
        try { await edgePutJson('short_top_stale_' + mkt, res, 6 * 3600); } catch (_) {}
        return res;
      }
      const old = await edgeGetJsonAny('short_top_stale_' + mkt);
      if (old && old.ok && Array.isArray(old.rows) && old.rows.length) return Object.assign({}, old, { ok: true, stale: 1, ts: Date.now() });
      return { ok: false, mkt, src: 'kis', ts: Date.now(), phase: marketPhase(), rows: [], error: String(got.msg || '').slice(0, 160) };
    } catch (e) {
      const old = await edgeGetJsonAny('short_top_stale_' + mkt);
      if (old && old.ok && Array.isArray(old.rows) && old.rows.length) return Object.assign({}, old, { ok: true, stale: 1, ts: Date.now() });
      return { ok: false, mkt, ts: Date.now(), rows: [], error: String((e && e.message) || e).slice(0, 160) };
    }
  });
  return d || { ok: false, mkt, ts: Date.now(), rows: [], error: 'empty' };
}

async function shortStock(env, code, days) {
  const want = Math.max(5, Math.min(30, days || 10));
  const today = kstParts().ymd;
  let rows = [], err = '', todayPending = false;
  for (let back = 0; back < 5 && !rows.length; back++) {
    const end = shiftYmd(today, -back);
    const start = shiftYmd(end, -(want * 2 + 10));
    const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/daily-short-sale', {
      fid_cond_mrkt_div_code: 'J', fid_input_iscd: code, fid_input_date_1: start, fid_input_date_2: end,
    }, 'FHPST04830000', 12000);
    const j = r && r.json ? r.json : null;
    const out = j && Array.isArray(j.output2) ? j.output2 : (j && Array.isArray(j.output) ? j.output : []);
    if (out.length) {
      rows = out.map((o) => ({
        d: String(o.stck_bsop_date || '').slice(0, 8), c: num(o.stck_clpr),
        vol: num(o.acml_vol), amt: num(o.acml_tr_pbmn),
        qty: num(o.ssts_cntg_qty), rlim: num(o.ssts_vol_rlim),
        samt: num(o.ssts_tr_pbmn), se: Math.round(num(o.ssts_tr_pbmn) / 1e7) / 10, arlim: num(o.ssts_tr_pbmn_rlim),
        avg: num(o.avrg_prc),
      })).filter((x) => /^\d{8}$/.test(x.d));
      rows.sort((a, b) => (a.d < b.d ? 1 : -1));
      /* 오늘(진행 중) 행은 공매도가 아직 발표되지 않아 0 으로 온다 — 빠고 '발표 대기'로 표시 */
      if (rows.length && rows[0].d === today && !(rows[0].qty || rows[0].rlim || rows[0].samt)) {
        rows.shift();
        todayPending = true;
      }
      rows = rows.slice(0, want);
      if (rows.length) break;
    }
    if (!rows.length) err = (j && (j.msg1 || j.msg_cd)) || (r ? ('HTTP ' + r.status + ' ' + String(r.text || '').slice(0, 120)) : '');
    await new Promise((res) => setTimeout(res, 100));
  }
  if (rows.length) {
    const res = { ok: true, code, src: 'kis', ts: Date.now(), phase: marketPhase(), today, todayPending, unit: '%', rows,
      note: 'KIS 공매도 일별추이(거래) · 정규장분 15:40 / 전체 20:10 공표 · 잔고(T+2)는 KRX 개방 후 추가' };
    try { await edgePutJson('short_stock_stale_' + code, res, 6 * 3600); } catch (_) {}
    return res;
  }
  const old = await edgeGetJsonAny('short_stock_stale_' + code);
  if (old && old.ok && Array.isArray(old.rows) && old.rows.length) return Object.assign({}, old, { ok: true, stale: 1, ts: Date.now() });
  return { ok: false, code, src: 'kis', ts: Date.now(), phase: marketPhase(), today, rows: [], error: String(err || '').slice(0, 160) };
}

/* ═══ ML_KR_FUNDS_CORE_START (v4.12.97 · worker/index.js — shortStock() 아래 · SUPPLY_PERIODS 위) ═══
   🌡️ 증시 체온계 (금융위원회_금융투자협회종합통계정보 · 공공데이터포털 15094809 · 0원 · 공공누리 제1유형)
   ─ GET /kr/market-funds    : 증시자금추이(getSecuritiesMarketTotalCapitalInfo)
                             + 신용공여잔고추이(getGrantingOfCreditBalanceInfo)
                             + CMA 현황(getCMAStatus)  → 60영업일 시계열
   ─ GET /kr/credit-balance  : KIS FHPST04760000 daily-credit-balance (기존 kisGet·kisToken 재사용)
   ⚠️ 비밀값은 env.DATA_GO_KR_API_KEY 로만 읽는다(하드코딩·출력 금지).
   ⚠️ getCMAStatus 는 basDt 마다 '유형별 행 10개 + 합계 행 2개' 를 함께 준다.
      합계 행은 유형별 행의 합과 같아 전 행을 합산하면 2배가 된다 → mngInvTgt !== '합계' 인 행만 합산한다.
      (실데이터 60영업일 60/60 일치 검증: sample_kofia_60d.json meta.cmaAggregation)
   ⚠️ numOfRows 를 생략하면 10건만 온다 → capital·credit 120, cma 1000 으로 고정. */
const KOFIA_BASE = 'https://apis.data.go.kr/1160100/service/GetKofiaStatisticsInfoService';
const KOFIA_OPS = {
  capital: 'getSecuritiesMarketTotalCapitalInfo',
  credit: 'getGrantingOfCreditBalanceInfo',
  cma: 'getCMAStatus',
};
const KR_FUNDS_DAYS = 60;
const KR_FUNDS_TTL = 6 * 3600 * 1000;        /* 메모리·Edge 6시간 (영업일 익일 13시 갱신 → 하루 최대 4회 호출) */
const KR_FUNDS_KEY = 'kr_market_funds_v1';
const KR_FUNDS_STALE = 'kr_market_funds_v1_stale';
const KR_CREDIT_TTL_OPEN = 10 * 60 * 1000;   /* 장중 10분 */
const KR_CREDIT_TTL_CLOSED = 6 * 3600 * 1000;/* 마감 후 6시간 (일별 데이터) */
const KR_CREDIT_KV_TTL = 3600;               /* KIS_KV 미러 1시간 */

function kofiaNum(v) {
  if (v == null || v === '') return null;
  const n = Number(String(v).replace(/,/g, '').trim());
  return Number.isFinite(n) ? n : null;
}
function kofiaYmd(v) { const s = String(v == null ? '' : v).trim(); return /^\d{8}$/.test(s) ? s : ''; }
function kofiaDash(ymd) { return /^\d{8}$/.test(ymd) ? ymd.slice(0, 4) + '-' + ymd.slice(4, 6) + '-' + ymd.slice(6, 8) : ''; }

/* KOFIA OpenAPI 1회 호출 — serviceKey 는 env(Secret)에서만. URLSearchParams 가 안전하게 인코딩한다. */
async function kofiaFetch(env, op, page, rows, timeout = 12000) {
  const key = env && env.DATA_GO_KR_API_KEY;
  if (!key) throw new Error('DATA_GO_KR_API_KEY secret not bound');
  const qs = new URLSearchParams({ serviceKey: key, resultType: 'json', pageNo: String(page || 1), numOfRows: String(rows || 100) });
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout);
  try {
    const r = await fetch(KOFIA_BASE + '/' + op + '?' + qs.toString(), { signal: ctl.signal, headers: { accept: 'application/json' } });
    const txt = await r.text();
    let j = null; try { j = JSON.parse(txt); } catch (_) {}
    const hdr = j && j.response && j.response.header;
    if (!r.ok || !hdr || String(hdr.resultCode) !== '00') {
      throw new Error('kofia ' + op + ' HTTP ' + r.status + ' ' + String((hdr && hdr.resultMsg) || txt).slice(0, 120));
    }
    const body = j.response.body || {};
    let items = body.items && body.items.item;
    if (items == null) items = [];
    if (!Array.isArray(items)) items = [items];
    return { totalCount: kofiaNum(body.totalCount) || 0, items };
  } finally { clearTimeout(timer); }
}

/* 한 basDt 의 CMA 행들 → 합계(합계 행 제외). 합계 행만 있으면 방어적으로 합계 행을 쓴다. */
function kofiaCmaAggregate(rows) {
  const out = { total: null, personal: null, corp: null, byType: {}, typeRows: 0, totalRows: 0, rows: Array.isArray(rows) ? rows.length : 0 };
  if (!Array.isArray(rows) || !rows.length) return out;
  let t = 0, p = 0, c = 0, hasP = false, hasC = false;
  for (const x of rows) {
    const kind = String((x && x.mngInvTgt) || '').trim();
    const v = kofiaNum(x && x.actBal);
    if (v == null) continue;
    if (kind === '합계') { out.totalRows++; continue; }
    out.typeRows++;
    t += v;
    out.byType[kind] = (out.byType[kind] || 0) + v;
    const inv = String((x && x.invrCtg) || '').trim();
    if (inv === '개인') { p += v; hasP = true; }
    else if (inv === '기관') { c += v; hasC = true; }
  }
  if (out.typeRows > 0) {
    out.total = t; out.personal = hasP ? p : null; out.corp = hasC ? c : null;
  } else if (out.totalRows > 0) {
    let tt = 0, pp = 0, cc = 0, hp = false, hc = false;
    for (const x of rows) {
      const kind = String((x && x.mngInvTgt) || '').trim();
      const v = kofiaNum(x && x.actBal);
      if (kind !== '합계' || v == null) continue;
      tt += v;
      const inv = String((x && x.invrCtg) || '').trim();
      if (inv === '개인') { pp += v; hp = true; }
      else if (inv === '기관') { cc += v; hc = true; }
    }
    out.total = tt; out.personal = hp ? pp : null; out.corp = hc ? cc : null;
  }
  return out;
}

/* 전일 대비 — 값/전일/증감(원)/증감률(%) · 없으면 null (0으로 나누기 금지) */
function krDelta(cur, prev) {
  const v = (typeof cur === 'number' && Number.isFinite(cur)) ? cur : null;
  const p = (typeof prev === 'number' && Number.isFinite(prev)) ? prev : null;
  const chg = (v != null && p != null) ? v - p : null;
  const pct = (chg != null && p !== 0) ? Math.round((chg / p) * 10000) / 100 : null;
  return { v, prev: p, chg, pct };
}

/* KOFIA 3종 원본 아이템 → /kr/market-funds 응답 (순수 함수 · 테스트용) */
function buildKrMarketFunds(capItems, crdItems, cmaItems, opts) {
  const wantDays = Math.max(2, Math.min(120, (opts && opts.days) || KR_FUNDS_DAYS));
  const capBy = new Map(), crdBy = new Map(), cmaBy = new Map();
  for (const x of (Array.isArray(capItems) ? capItems : [])) { const d = kofiaYmd(x && x.basDt); if (d) capBy.set(d, x); }
  for (const x of (Array.isArray(crdItems) ? crdItems : [])) { const d = kofiaYmd(x && x.basDt); if (d) crdBy.set(d, x); }
  for (const x of (Array.isArray(cmaItems) ? cmaItems : [])) {
    const d = kofiaYmd(x && x.basDt); if (!d) continue;
    if (!cmaBy.has(d)) cmaBy.set(d, []);
    cmaBy.get(d).push(x);
  }
  const allDates = Array.from(capBy.keys()).sort();
  const pick = allDates.slice(-wantDays);
  if (!pick.length) return { ok: false, src: 'kofia', ts: Date.now(), error: 'KOFIA 응답에 날짜가 없습니다' };

  const days = pick.map((d) => {
    const c = capBy.get(d) || {};
    const cr = crdBy.get(d) || null;
    const cma = kofiaCmaAggregate(cmaBy.get(d) || []);
    return {
      basDt: d,
      date: kofiaDash(d),
      deposit: kofiaNum(c.invrDpsgAmt),
      derivDeposit: kofiaNum(c.onbdDrvPrdTrRcAdvAmt),
      rpBal: kofiaNum(c.toCstRpchCndBndSlgBal),
      unpaid: kofiaNum(c.brkTrdUcolMny),
      oppsAmt: kofiaNum(c.brkTrdUcolMnyVsOppsTrdAmt),
      oppsPct: kofiaNum(c.ucolMnyVsOppsTrdRlImpt),
      credit: cr ? kofiaNum(cr.crdTrFingWhl) : null,
      kospi: cr ? kofiaNum(cr.crdTrFingScrs) : null,
      kosdaq: cr ? kofiaNum(cr.crdTrFingKosdaq) : null,
      loan: cr ? kofiaNum(cr.crdTrLndrWhl) : null,
      dpsgScrt: cr ? kofiaNum(cr.dpsgScrtMogFing) : null,
      cma: cma.total,
      cmaPersonal: cma.personal,
      cmaCorp: cma.corp,
      cmaRows: cma.typeRows,
    };
  });
  const last = days[days.length - 1];
  const prev = days.length > 1 ? days[days.length - 2] : null;
  const P = (k) => (prev ? prev[k] : null);
  const latest = {
    deposit: krDelta(last.deposit, P('deposit')),
    credit: Object.assign(krDelta(last.credit, P('credit')), {
      kospi: last.kospi, kosdaq: last.kosdaq,
      kospiPct: (last.kospi != null && last.credit) ? Math.round(last.kospi / last.credit * 1000) / 10 : null,
      kosdaqPct: (last.kosdaq != null && last.credit) ? Math.round(last.kosdaq / last.credit * 1000) / 10 : null,
      loan: last.loan, dpsgScrt: last.dpsgScrt,
    }),
    unpaid: Object.assign(krDelta(last.unpaid, P('unpaid')), {
      oppsAmt: last.oppsAmt, oppsPrev: P('oppsAmt'),
      oppsChg: (last.oppsAmt != null && P('oppsAmt') != null) ? last.oppsAmt - P('oppsAmt') : null,
      oppsPct: last.oppsPct, oppsPctPrev: P('oppsPct'),
    }),
    cma: Object.assign(krDelta(last.cma, P('cma')), { personal: last.cmaPersonal, corp: last.cmaCorp }),
  };
  return {
    ok: true, src: 'kofia',
    provider: '금융위원회 · 금융투자협회', license: '공공누리 제1유형', updateRule: '영업일 익일 13시 갱신', unit: 'KRW',
    ts: Date.now(), basDt: last.basDt, date: last.date, prevDate: prev ? prev.date : '', prevBasDt: prev ? prev.basDt : '',
    latest, days, count: days.length,
  };
}

/* KOFIA 3종 병렬 조회 → /kr/market-funds 응답 */
async function kofiaMarketFundsRaw(env) {
  const [capRes, crdRes, cmaRes] = await Promise.all([
    kofiaFetch(env, KOFIA_OPS.capital, 1, 120),   /* basDt 당 1행 → 120거래일 ≈ 6개월 */
    kofiaFetch(env, KOFIA_OPS.credit, 1, 120),    /* basDt 당 1행 */
    kofiaFetch(env, KOFIA_OPS.cma, 1, 1000),      /* basDt 당 12행(유형 10 + 합계 2) → 1000행 ≈ 83거래일 ≥ 60 */
  ]);
  return buildKrMarketFunds(capRes.items, crdRes.items, cmaRes.items, { days: KR_FUNDS_DAYS });
}

/* 캐시 3단 : 메모리·Edge(6h) → KIS_KV 미러(6h) → KOFIA 3종 병렬 → 실패 시 stale(7일) */
async function krMarketFunds(env) {
  try { const hit = await edgeGetJson(KR_FUNDS_KEY, KR_FUNDS_TTL); if (hit && hit.ok) return hit; } catch (_) {}
  if (env && env.KIS_KV) {
    try {
      const kv = await env.KIS_KV.get(KR_FUNDS_KEY, 'json');
      if (kv && kv.ok && kv.ts && (Date.now() - kv.ts < KR_FUNDS_TTL)) { try { gmemSet(KR_FUNDS_KEY, kv); } catch (_) {} return kv; }
    } catch (_) {}
  }
  try {
    const d = await kofiaMarketFundsRaw(env);
    if (d && d.ok) {
      try { await edgePutJson(KR_FUNDS_KEY, d, Math.round(KR_FUNDS_TTL / 1000)); } catch (_) {}
      if (env && env.KIS_KV) { try { await env.KIS_KV.put(KR_FUNDS_KEY, JSON.stringify(d), { expirationTtl: Math.round(KR_FUNDS_TTL / 1000) }); } catch (_) {} }
      try { await edgePutJson(KR_FUNDS_STALE, d, 7 * 86400); } catch (_) {}
      return d;
    }
    return d || { ok: false, src: 'kofia', ts: Date.now(), error: 'empty' };
  } catch (e) {
    try {
      const old = await edgeGetJsonAny(KR_FUNDS_STALE);
      if (old && old.ok) return Object.assign({}, old, { stale: true, staleReason: String((e && e.message) || e).slice(0, 120) });
    } catch (_) {}
    return { ok: false, src: 'kofia', ts: Date.now(), error: String((e && e.message) || e).slice(0, 160) };
  }
}

/* ── 종목별 신용융자 잔고 추이 (KIS FHPST04760000 daily-credit-balance) ── */
function creditRowsOf(j) {
  if (!j) return [];
  for (const k of ['output1', 'output2', 'output']) {
    const a = j[k];
    if (Array.isArray(a) && a.length && Object.keys(a[0] || {}).some((x) => /whol_loan|stck_bsop_date/.test(x))) return a;
  }
  return [];
}
function mapCreditRows(out) {
  /* v4.12.93 · 실응답(FHPST04760000)은 deal_date(매매일자)·stlm_date(결제일자)·stck_prpr 필드를 준다
     — 기존 가정(stck_bsop_date·stck_clpr)도 함께 허용 */
  return (Array.isArray(out) ? out : []).map((o) => ({
    d: String((o && (o.deal_date || o.stck_bsop_date || o.stlm_date)) || '').slice(0, 8),
    sd: String((o && o.stlm_date) || '').slice(0, 8),
    c: num(o && (o.stck_clpr || o.stck_prpr)),
    qty: num(o && o.whol_loan_rmnd_stcn),   /* 신용융자 잔고 주수 */
    amt: num(o && o.whol_loan_rmnd_amt) * 10000,    /* KIS 응답 금액 단위는 만원 → 원으로 환산 (실측: 18,461,755주 × ≈19.7만원 = 363,675,652만원) */
    gvrt: num(o && o.whol_loan_gvrt),       /* 담보비율 % */
  })).filter((x) => /^\d{8}$/.test(x.d));
}

async function krCreditBalanceRaw(env, code, days) {
  const today = kstParts().ymd;
  const want = Math.max(5, Math.min(120, days || 40));
  const out = [];
  let err = '', base = null, todayPending = false;
  /* 1) 최근 거래일 찾기 — 오늘이 휴장·개장 전이면 하루씩 물러난다(기존 shortStock 과 같은 방식) */
  for (let back = 0; back < 6 && !base; back++) {
    const end = shiftYmd(today, -back);
    const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/daily-credit-balance', {
      FID_COND_MRKT_DIV_CODE: 'J', FID_COND_SCR_DIV_CODE: '20476', FID_INPUT_ISCD: code, FID_INPUT_DATE_1: end,
    }, 'FHPST04760000', 15000);
    const j = r && r.json ? r.json : null;
    const got = mapCreditRows(creditRowsOf(j));
    if (got.length) { base = end; out.push.apply(out, got); }
    else err = (j && (j.msg1 || j.msg_cd)) || (r ? ('HTTP ' + r.status + ' ' + String(r.text || '').slice(0, 120)) : 'no response');
    await new Promise((res) => setTimeout(res, 100));
  }
  /* 2) 한 번에 ~30거래일 → 모자라면 30일 창을 옮겨 이어 붙인다 */
  if (base && out.length < want) {
    const have = new Set(out.map((x) => x.d));
    let oldest = out.reduce((m, x) => (x.d < m ? x.d : m), out[0].d);
    for (let i = 0; i < 4 && have.size < want; i++) {
      /* 결제일자(stlm_date) 기준으로 한 칸 더 물러난다 — deal_date 로 물러나면 stlm_date 창이 겹쳐 같은 행만 다시 온다 */
      const oRow = out.reduce((m, x) => (x.d < m.d ? x : m), out[0]);
      const cur = (oRow && oRow.sd && /^\d{8}$/.test(oRow.sd)) ? oRow.sd : shiftYmd(oldest, -3);
      const end = shiftYmd(cur, -1);
      const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/daily-credit-balance', {
        FID_COND_MRKT_DIV_CODE: 'J', FID_COND_SCR_DIV_CODE: '20476', FID_INPUT_ISCD: code, FID_INPUT_DATE_1: end,
      }, 'FHPST04760000', 15000);
      const j = r && r.json ? r.json : null;
      const got = mapCreditRows(creditRowsOf(j)).filter((x) => !have.has(x.d));
      if (!got.length) break;
      got.forEach((x) => { have.add(x.d); out.push(x); });
      const o2 = got.reduce((m, x) => (x.d < m ? x.d : m), oldest);
      if (o2 >= oldest) break;
      oldest = o2;
      await new Promise((res) => setTimeout(res, 100));
    }
  }
  /* 3) 중복 제거 · 최신순 정렬 · 장중 미완성 오늘 행 제거 */
  const seen = new Set();
  let rows = out.filter((x) => (seen.has(x.d) ? false : (seen.add(x.d), true))).sort((a, b) => (a.d < b.d ? 1 : -1));
  if (rows.length && rows[0].d === today && !(rows[0].amt || rows[0].qty)) { rows.shift(); todayPending = true; }
  rows = rows.slice(0, want);
  if (rows.length) {
    return { ok: true, code, src: 'kis', ts: Date.now(), phase: marketPhase(), today, todayPending, unit: 'KRW',
      latest: rows[0], rows, note: 'KIS 신용융자 잔고 추이(일별) · 금액 원 · 담보비율 %' };
  }
  return { ok: false, code, src: 'kis', ts: Date.now(), phase: marketPhase(), today, rows: [], error: String(err || '').slice(0, 160) };
}

/* 캐시 3단 : 메모리·Edge(장중 10분 / 마감 6시간) → KIS_KV 미러(1시간) → KIS 호출 → 실패 시 stale(7일) */
async function krCreditBalance(env, code, days) {
  const want = Math.max(5, Math.min(120, days || 40));
  const ttl = marketPhase() === 'open' ? KR_CREDIT_TTL_OPEN : KR_CREDIT_TTL_CLOSED;
  const key = 'kr_credit_v2_' + code + '_' + want;
  const kvKey = 'kr_credit_kv_v2_' + code + '_' + want;
  try { const hit = await edgeGetJson(key, ttl); if (hit && hit.ok) return hit; } catch (_) {}
  if (env && env.KIS_KV) {
    try {
      const kv = await env.KIS_KV.get(kvKey, 'json');
      if (kv && kv.ok && kv.ts && (Date.now() - kv.ts < KR_CREDIT_KV_TTL * 1000)) { try { gmemSet(key, kv); } catch (_) {} return kv; }
    } catch (_) {}
  }
  try {
    const d = await krCreditBalanceRaw(env, code, want);
    if (d && d.ok) {
      try { await edgePutJson(key, d, Math.round(ttl / 1000)); } catch (_) {}
      if (env && env.KIS_KV) { try { await env.KIS_KV.put(kvKey, JSON.stringify(d), { expirationTtl: KR_CREDIT_KV_TTL }); } catch (_) {} }
      try { await edgePutJson('kr_credit_stale_v2_' + code, d, 7 * 86400); } catch (_) {}
      return d;
    }
    const old = await edgeGetJsonAny('kr_credit_stale_v2_' + code);
    if (old && old.ok && Array.isArray(old.rows) && old.rows.length) return Object.assign({}, old, { stale: true, ts: Date.now() });
    return d || { ok: false, code, src: 'kis', ts: Date.now(), rows: [], error: 'empty' };
  } catch (e) {
    try {
      const old = await edgeGetJsonAny('kr_credit_stale_v2_' + code);
      if (old && old.ok) return Object.assign({}, old, { stale: true, ts: Date.now() });
    } catch (_) {}
    return { ok: false, code, src: 'kis', ts: Date.now(), rows: [], error: String((e && e.message) || e).slice(0, 160) };
  }
}
/* ═══ ML_KR_FUNDS_CORE_END ═══ */

const SUPPLY_PERIODS = { DAY: 'DAY', WEEK: 'WEEK', MONTH: 'MONTH' };
const SUPPLY_MKTS = { ALL: 'ALL', KOSPI: 'KOSPI', KOSDAQ: 'KOSDAQ' };
async function supplyTop(env, who, market, period) {
  const W = who === 'org' ? 'org' : 'foreign';
  const inv = W === 'org' ? 'ORGANIZATION' : 'FOREIGNER';
  const mkt = SUPPLY_MKTS[market] || 'ALL';
  const per = SUPPLY_PERIODS[period] || 'DAY';
  const key = 'supply_top_v1_' + W + '_' + mkt + '_' + per;
  const ttl = shortTtl();
  return await cachedJSON(key, ttl, async () => {
    try {
      const qs = new URLSearchParams({ investorType: inv, tradeType: 'KRX', marketType: mkt, periodType: per, startIdx: '0', pageSize: '100' });
      const j = await naverJsonGet('https://stock.naver.com/api/domestic/market/trend/trendForeignOrg?' + qs.toString(), 'https://stock.naver.com/', 12000);
      const sec = (j && j.sections) || {};
      const raw = [].concat(Array.isArray(sec.buyRankList) ? sec.buyRankList : [], Array.isArray(sec.sellRankList) ? sec.sellRankList : []);
      const seen = new Set(); const rows = []; let dropped = 0, biz = '', bizTo = '', est = false;
      for (const x of raw) {
        const code = String(x.itemcode || '').trim();
        if (!code || seen.has(code)) continue;
        if (String(x.type || '').toUpperCase() !== 'ST') continue;            // ETF(EF) 제외 — 주식만
        const vol = num(x.dailyTradeVolume), net = num(x.accTradeVolume);
        const isEst = x.estimated === true || x.estimated === 'true';
        if (isEst) {
          /* 장중 추정: dailyTradeVolume = |순매수| 로 오고 accTradeAmount = 0 → 비중·금액 없음(순매수 수량 기준). */
          if (!net) continue;
          if (!biz) biz = String(x.bizdateFrom || '').replace(/[^0-9]/g, '').slice(0, 8);
          if (!bizTo) bizTo = String(x.bizdateTo || '').replace(/[^0-9]/g, '').slice(0, 8);
          est = true; seen.add(code);
          rows.push({ code, name: String(x.itemname || '').trim(), net, netEok: null, vol: null, sharePct: null,
            price: num(x.nowPrice), pct: num(x.prevChangeRate), est: 1 });
          continue;
        }
        if (!(vol > 0)) continue;
        const sharePct = Math.abs(net) / vol * 100;
        if (sharePct > 100) { dropped++; continue; }                          // 원천 이상치(>100%) 제외
        seen.add(code);
        if (!biz) biz = String(x.bizdateFrom || '').replace(/[^0-9]/g, '').slice(0, 8);
        if (!bizTo) bizTo = String(x.bizdateTo || '').replace(/[^0-9]/g, '').slice(0, 8);
        rows.push({ code, name: String(x.itemname || '').trim(), net, netEok: Math.round(num(x.accTradeAmount) / 1e7) / 10,
          vol, sharePct: Math.round(sharePct * 10) / 10, price: num(x.nowPrice), pct: num(x.prevChangeRate) });
      }
      if (est) rows.sort((a, b) => Math.abs(b.net) - Math.abs(a.net));
      else rows.sort((a, b) => b.sharePct - a.sharePct);
      const res = { ok: rows.length > 0, who: W, market: mkt, period: per, src: 'naver', ts: Date.now(), phase: marketPhase(),
        bizdate: biz, bizdateTo: bizTo, dropped, estimated: est, unit: '%', rows: rows.slice(0, 30),
        note: est ? '장중에는 금액·비중이 공표되지 않아 순매수 수량 기준 상위(추정)' : 'KRX 기준 · 거래량 대비 |순매수| 비중' };
      if (res.ok) { try { await edgePutJson('supply_top_stale_' + W + '_' + mkt + '_' + per, res, 6 * 3600); } catch (_) {} }
      return res;
    } catch (e) {
      const old = await edgeGetJsonAny('supply_top_stale_' + W + '_' + mkt + '_' + per);
      if (old && old.ok) return Object.assign({}, old, { ok: true, stale: 1, ts: Date.now() });
      return { ok: false, who: W, market: mkt, period: per, ts: Date.now(), rows: [], error: String((e && e.message) || e).slice(0, 160) };
    }
  });
}

/* ═══════════════════════════════════════════════════════════════
   v1.5.0 · 뉴스 기사 상세 — 원문 HTML 에서 대표 이미지·제목·언론사·시각·본문 단락
   og:image / og:title / og:site_name / article:published_time / <p> 단락.
   원문이 막히면 ok:false 만 돌려주고 앱은 RSS 값으로 그린다.
   ═══════════════════════════════════════════════════════════════ */
/* 사설·내부 주소인지 — SSRF 방지. 내부망·메타데이터·루프백은 절대 밖으로 요청하지 않는다. */
function privateHost(host) {
  const h = String(host || '').toLowerCase().replace(/^\[|\]$/g, '').trim();
  if (!h) return true;
  if (h === 'localhost' || h.endsWith('.localhost') || h.endsWith('.local') || h.endsWith('.internal')) return true;
  if (h === 'metadata.google.internal' || h === 'metadata') return true;
  const m = h.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (m) {
    const a = +m[1], b = +m[2];
    if (a === 0 || a === 10 || a === 127) return true;           // 0/8, 10/8, 127/8
    if (a === 169 && b === 254) return true;                     // 링크로컬(클라우드 메타데이터)
    if (a === 172 && b >= 16 && b <= 31) return true;            // 172.16/12
    if (a === 192 && b === 168) return true;                     // 192.168/16
    if (a === 100 && b >= 64 && b <= 127) return true;           // CGNAT 100.64/10
    if (a === 192 && b === 0) return true;                       // 192.0.0/24, 192.0.2/24
    if (a === 198 && (b === 18 || b === 19)) return true;        // 벤치마크 198.18/15
    if (a >= 224) return true;                                   // 멀티캐스트·예약
    return false;
  }
  if (h.includes(':')) {                                          // IPv6
    if (h === '::1' || h === '::') return true;
    if (/^f[cd][0-9a-f]{2}:/.test(h)) return true;                // fc00::/7 (ULA)
    if (/^fe[89ab][0-9a-f]:/.test(h)) return true;                // fe80::/10 (링크로컬)
    if (h.startsWith('::ffff:')) return privateHost(h.slice(7));   // IPv4-mapped
    return false;
  }
  return false;
}
function safeFetchUrl(u) {
  try {
    const x = new URL(u);
    if (!/^https?:$/.test(x.protocol)) return null;
    if (x.port && !['80', '443', '8080', '8443'].includes(x.port)) return null;
    if (x.hostname.startsWith('[')) return null;                  // IPv6 리터럴은 쓰지 않는다
    if (privateHost(x.hostname)) return null;
    return x;
  } catch (_) { return null; }
}
const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', middot: '·', hellip: '…' };
function decEnt(s) {
  return String(s == null ? '' : s).replace(/&(#x?[0-9a-fA-F]+|[a-zA-Z]+);/g, (m, e) => {
    if (e[0] === '#') {
      const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
      return isFinite(n) && n > 0 && n < 0x110000 ? String.fromCodePoint(n) : m;
    }
    return ENT[e.toLowerCase()] != null ? ENT[e.toLowerCase()] : m;
  });
}
function stripTags(s) {
  return decEnt(String(s || '').replace(/<(script|style|noscript)[\s\S]*?<\/\1>/gi, ' ').replace(/<[^>]+>/g, ' ')).replace(/\s+/g, ' ').trim();
}
function metaOf(h, key) {
  const re = new RegExp('<meta[^>]+(?:property|name|itemprop)=["\']' + key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '["\'][^>]*>', 'i');
  const m = h.match(re);
  if (!m) return '';
  /* 큰따옴표 속성 안의 작은따옴표(제목 '반도체 투심' 등)·작은따옴표 속성 안의 큰따옴표가
     제목을 자르지 않도록 따옴표 종류별로 따로 받는다. */
  const c = m[0].match(/content\s*=\s*(?:"([^"]*)"|'([^']*)')/i);
  return c ? decEnt(c[1] != null ? c[1] : (c[2] || '')).trim() : '';
}
function ldOf(h) {
  const out = {};
  const re = /<script[^>]+application\/ld\+json[^>]*>([\s\S]*?)<\/script>/gi;
  let m;
  while ((m = re.exec(h))) {
    let j = null;
    try { j = JSON.parse(m[1].trim()); } catch (_) { continue; }
    const list = Array.isArray(j) ? j : (j['@graph'] && Array.isArray(j['@graph']) ? j['@graph'] : [j]);
    for (const o of list) {
      if (!o || typeof o !== 'object') continue;
      if (o.articleBody && !out.body) out.body = String(o.articleBody);
      if (o.datePublished && !out.date) out.date = String(o.datePublished);
      if (o.image && !out.image) out.image = typeof o.image === 'string' ? o.image : (Array.isArray(o.image) ? (o.image[0] && (o.image[0].url || o.image[0])) : (o.image.url || ''));
      if (o.headline && !out.head) out.head = String(o.headline);
    }
  }
  return out;
}
/* v4.12.78 · 해외 기사 본문에 새어 들어오던 HTML/JS 쓰레기 정화
   · AMBCrypto 등: `show = window.scrollY > 200) " class="col-span-full w-full"> Back to Top`, 인라인 x-data/x-init·이벤트 속성,
     `Reviewed by Reviewed by X Updated 18:00 EST … Share Share https://… Share https://…` 메타·공유 버튼 중복 라인.
   · 원인 1: `<p[^>]*>` 정규식이 `<path …>`(SVG)·`<picture>` 같은 태그도 <p> 로 오인해 그 안팎을 문단으로 삼았다 → `<p` 뒤 공백/`>` 만 허용.
   · 원인 2: 깨진 태그 속성(> 가 든 인라인 JS)이 닫는 괄호·따옴표와 함께 글자로 남았다 → cleanArticleText() 로 걷어 내고
     그래도 조각이 남는 문단은 통째로 버린다. */
const ART_ATTR = /(?:[\w-]+\s*=\s*(?:"[^"]*"|'[^']*'))/g;
const ART_JS_JUNK = /(window\.scrollY|addEventListener\s*\(|\bBack\s+to\s+Top\b|x-(?:data|init|show|text|on)\s*=|@click\s*=|\bon(?:click|load|error)\s*=|\bclass\s*=\s*["']|\bstyle\s*=\s*["']|javascript:)/i;
function cleanArticleText(t) {
  let v = String(t || '').replace(/\s+/g, ' ').trim();
  if (!v) return '';
  /* 인라인 JS 가 <> 밖으로 샌 조각: show = window.scrollY > 200) … */
  v = v.replace(/(?:[\w$.]+\s*=\s*)?[^.;]{0,80}window\.scrollY[^;)]{0,40}\)?/g, ' ');
  /* 깨진 태그 속성 파편: ) " class="col-span-full w-full">  ·  x-init="…"  ·  style="…" */
  v = v.replace(/[)"'\s]*\b(?:class|style|id|href|src|x-[a-z-]+|@click|@[a-z.-]+|on[a-z]+)\s*=\s*(?:"[^"]*"|'[^']*'|\[[^\]]*\])/gi, ' ');
  v = v.replace(/[)"'\s]*\b(?:class|style|x-[a-z-]+)\s*=\s*[^\s"'>]+(?=\s|$)/gi, ' ');
  v = v.replace(/\bBack\s+to\s+Top\b/gi, ' ');
  /* Reviewed by Reviewed by X … / Share Share https://… Share https://… */
  v = v.replace(/^(?:\s*(?:Reviewed\s+by|Share|Share\s+on\s+\w+|Tweet|Pin)\b[\s:]*)+/i, '');
  v = v.replace(/\s*(?:Share|Share\s+on\s+\w+|Copy\s+link)\s*(?=https?:\/\/|$)/gi, ' ');
  v = v.replace(/\bReviewed\s+by\s+Reviewed\s+by\b/gi, 'Reviewed by');
  v = v.replace(/\s+/g, ' ').trim();
  /* URL 이 같은 문단 안에서 두 번 이상 되풀이돼 붙어 있으면 한 번만 남긴다 */
  const urls = v.match(/https?:\/\/[^\s]+/g) || [];
  if (urls.length > 1) {
    const first = urls[0];
    let kept = false;
    v = v.replace(/https?:\/\/[^\s]+/g, (m) => { if (m === first && !kept) { kept = true; return m; } return ' '; });
    v = v.replace(/\s+/g, ' ').trim();
  }
  return v;
}
/* v4.12.80 · 한국어 기자 프로필·약력·저서·이메일·출입처·구독 박스 필터 (블록미디어 James Jung 자기소개서 90% 버그) */
const KR_REPORTER = /(기자는\s*[^.\n]{0,30}(닉네임|블록미디어|미디어|신문|방송|에서\s)|기자입니다|기자\s*=\s*[가-힣A-Za-z]|기자\s*(?:메일|이메일|연락처|전화|메일주소)|졸업했습니다|졸업했다|졸업하고|전공했습니다|전공하고|특파원을\s*역임|특파원으로\s*역임|출입하면서|출입하고\s*있|출입기자|저서로는|저서로\s*「|닉네임은|입사해\s*[^.\n]{0,20}기자|입사한\s*뒤|기자로\s*(?:활동|일해|근무)|취재기자|프리랜서\s*기자|객원\s*(?:기자|칼럼니스트)|편집국\s*[가-힣]{2,4}\s*기자|[가-힣]{2,4}\s*(?:선임|차장|부장|팀장)?\s*기자\s*[=·]|구독(?:을|하기|하면|신청)|뉴스레터\s*(?:구독|신청)|카카오톡\s*채널|제보\s*(?:는|하기|환영)|©|ⓒ\s*[가-힣A-Za-z]+\s*(?:미디어|신문|뉴스|일보)|무단\s*전재|재배포\s*금지|AI\s*학습\s*금지)/;
function articleNoise(t) {
  const v = String(t || '');
  if (!v) return true;
  if (ART_JS_JUNK.test(v)) return true;
  if (KR_REPORTER.test(v)) return true;
  /* 이메일이 들어간 줄은 기자 문의·제보 박스로 본다 */
  if (/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/.test(v)) return true;
  /* '이 기사는 … 기자가 썼습니다' 류 자기소개 문단 */
  if (/(기자가\s*(?:썼|작성)|기자와\s*취재|취재에\s*참여|인턴\s*기자)/.test(v)) return true;
  /* 'Reviewed by Saman Waris Updated 18:00 EST December 24, 2026' 같은 작성·검토 메타 줄 */
  if (/^Reviewed\s+by\b/i.test(v) || /\bUpdated\b[^.]{0,40}\b(?:EST|EDT|PST|PDT|CST|CDT|GMT|UTC|KST)\b/.test(v)) return true;
  /* 남는 글자가 거의 없는 공유 버튼·URL 잔재 */
  const bare = v.replace(/https?:\/\/\S+/g, '').replace(/\b(?:Share|Tweet|Pin|Copy|link|URL)\b/gi, '').replace(/[^0-9A-Za-z\uac00-\ud7af]/g, '');
  return bare.length < 20;
}
/* v4.12.80 · 국내 주요 매체 본문 컨테이너(#article-view-content-div 등)를 중첩 div 균형으로 정확히 잘라낸다.
   기존 `<div …>…</div>` 비탐욕 매칭은 첫 안쪽 </div> 에서 끊겨 리드 1줄만 잡히곤 했다(블록미디어 1줄 본문 버그). */
function extractBalanced(h, startRe) {
  const m = startRe.exec(h);
  if (!m) return '';
  const tag = (m[0].match(/^<([a-z0-9]+)/i) || [])[1] || 'div';
  const inner0 = m.index + m[0].length;
  const re = new RegExp('<\\/?' + tag + '\\b[^>]*>', 'gi');
  re.lastIndex = inner0;
  let depth = 1, mm;
  while ((mm = re.exec(h))) {
    if (mm[0][1] === '/') depth--; else depth++;
    if (depth <= 0) return h.slice(inner0, mm.index);
  }
  return h.slice(inner0);
}
const ART_CONT_RES = [
  /<div[^>]+id=["']article-view-content-div["'][^>]*>/i,
  /<div[^>]+id=["'](?:articleBody|articeBody|article-body|newsBody|news_body|content_area|article_content)["'][^>]*>/i,
  /<div[^>]+(?:class|id)=["'][^"']*(?:article[-_]?(?:body|content|view|txt)|entry-content|news[-_]?body|view[-_]?cont|art[-_]?content)[^"']*["'][^>]*>/i,
  /<section[^>]+(?:class|id)=["'][^"']*(?:article[-_]?(?:body|content)|entry-content|news[-_]?body)[^"']*["'][^>]*>/i,
];
function paragraphsOf(h, ldBody) {
  let scope = '';
  /* ① 매체별 본문 컨테이너 우선 — 안에 글자가 충분할 때만 채택(메뉴·헤더 조각 배제) */
  for (const re of ART_CONT_RES) {
    const inner = extractBalanced(h, re);
    if (inner && stripTags(inner).length >= 160) { scope = inner; break; }
  }
  if (!scope) {
    const art = h.match(/<article[\s\S]*?<\/article>/i);
    if (art) scope = art[0];
  }
  if (!scope) scope = h;
  const out = [];
  const seen = new Set();
  const push = (t) => {
    let v = cleanArticleText(String(t || ''));
    if (v.length < 30) return;
    if (articleNoise(v)) return;
    if (/^(무단전재|ⓒ|ⓒ |Copyright|저작권자|재배포|구독신청|이 기사를|기사제보|자료사진|사진=|▶)/i.test(v)) return;
    /* v4.12.80 · 420자 중간 절단 폐기 — 문단은 온전히 두고, 앞쪽 핵심 2~4문단만 보낸다(저작권 안전선) */
    v = v.trim();
    if (seen.has(v)) return;
    seen.add(v); out.push(v);
  };
  /* v4.12.78 · `<p[^>]*>` 는 `<path …>`·`<picture>` 도 잡았다 — <p 뒤 공백 또는 > 일 때만 문단으로 */
  const ps = scope.match(/<p(?:\s(?:[^>"']|"[^"]*"|'[^']*')*)?>([\s\S]*?)<\/p\s*>/gi) || [];
  for (const p of ps) push(stripTags(p));
  if (out.length < 2 && ldBody) {
    for (const s of String(ldBody).split(/(?:\r?\n){1,}|(?<=[.!?。])\s+/)) push(s);
  }
  return out.slice(0, 4);
}
const BOILER = /(무단전재|무단 전재|재배포|저작권자|ⓒ|Copyright|구독|로그인|회원가입|댓글|기사제보|카카오톡|텔레그램|광고문의|관련기사|많이 본|추천기사|네이버에서|구글뉴스|클립보드|챗GPT)/;
/* <p> 가 없는 매체(뉴시스 등)가 많다 — <br>·<div> 로 끊린 긴 줄을 본문으로 쓴다 */
function soupParagraphs(html) {
  let h = String(html || '')
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<noscript[\s\S]*?<\/noscript>/gi, ' ')
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<(nav|header|footer|aside|form|select|figure)[\s\S]*?<\/\1>/gi, ' ');
  h = h.replace(/<br\s*\/?>/gi, '\n').replace(/<\/(p|div|h[1-6]|li|tr|section|article)>/gi, '\n');
  h = decEnt(h.replace(/<[^>]+>/g, ' '));
  const lines = h.split(/\n+/).map((s) => s.replace(/\s+/g, ' ').trim()).filter(Boolean);
  const out = [];
  const seen = new Set();
  for (const raw of lines) {
    /* v4.12.78 · 해외 기사 HTML/JS 쓰레기 정화 — 속성·스크롤 스크립트·공유 버튼 잔재 제거 후 그래도 조각이면 버림 */
    const ln = cleanArticleText(raw);
    if (ln.length < 60) continue;
    if (BOILER.test(ln)) continue;
    if (articleNoise(ln)) continue;
    if (/(사진|이미지|자료|그래픽)\s*=/.test(ln) || /재판매|DB 금지/.test(ln)) continue;
    const k = ln.slice(0, 50);
    if (seen.has(k)) continue;
    seen.add(k);
    out.push(ln.trim());   /* v4.12.80 · 420자 중간 절단 폐기 */
    if (out.length >= 4) break;
  }
  return out;
}
async function newsArticle(target) {
  const u = safeFetchUrl(target);
  if (!u) return { ok: false, url: target, error: 'bad url' };
  const now = Date.now();
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 13000);
  let r, buf = null, ctype = '';
  try {
    r = await fetch(u.toString(), {
      signal: ctl.signal, redirect: 'follow',
      headers: {
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
        accept: 'text/html,application/xhtml+xml', 'accept-language': 'ko-KR,ko;q=0.9,en;q=0.8',
      },
    });
    ctype = r.headers.get('content-type') || '';
    if (!r.ok) return { ok: false, url: u.toString(), status: r.status, error: 'http ' + r.status, ts: now };
    buf = await r.arrayBuffer();
    if (buf.byteLength > 3.5 * 1024 * 1024) buf = buf.slice(0, 3.5 * 1024 * 1024);
  } catch (e) {
    return { ok: false, url: u.toString(), error: String(e.message || e), ts: now };
  } finally { clearTimeout(timer); }
  let html = '';
  const cs = (ctype.match(/charset=([\w-]+)/i) || [])[1] || (new TextDecoder().decode(buf.slice(0, 2000)).match(/charset=["']?([\w-]+)/i) || [])[1] || 'utf-8';
  try { html = new TextDecoder(/euc-?kr|ks_c_5601/i.test(cs) ? 'euc-kr' : 'utf-8').decode(buf); }
  catch (_) { try { html = new TextDecoder('utf-8').decode(buf); } catch (__) { html = ''; } }
  if (!html) return { ok: false, url: u.toString(), error: 'decode fail', ts: now };
  const ld = ldOf(html);
  const title = metaOf(html, 'og:title') || ld.head || stripTags((html.match(/<title[^>]*>([\s\S]*?)<\/title>/i) || [])[1] || '');
  let image = metaOf(html, 'og:image:secure_url') || metaOf(html, 'og:image') || metaOf(html, 'twitter:image') || ld.image || '';
  if (image && image.startsWith('//')) image = 'https:' + image;
  if (image && image.startsWith('/')) { try { image = new URL(image, u).toString(); } catch (_) {} }
  const publisher = metaOf(html, 'og:site_name') || metaOf(html, 'publisher') || u.hostname.replace(/^www\./, '');
  const published = metaOf(html, 'article:published_time') || metaOf(html, 'og:article:published_time') || ld.date ||
    ((html.match(/<time[^>]+datetime=["']([^"']+)["']/i) || [])[1] || '');
  const desc = metaOf(html, 'og:description') || metaOf(html, 'description') || '';
  const paragraphs0 = paragraphsOf(html, ld.body);
  let paragraphs = paragraphs0;
  if (paragraphs0.join(' ').length < 200) {
    const soup = soupParagraphs(html);
    if (soup.join(' ').length > paragraphs0.join(' ').length) paragraphs = soup;
  }
  return {
    ok: true, url: u.toString(), final: u.toString(), ts: now,
    title: title.slice(0, 200), image: image || '', publisher: publisher.slice(0, 60),
    published: String(published).slice(0, 40), desc: desc.slice(0, 400),
    paragraphs, chars: paragraphs.join(' ').length, blocked: paragraphs.length ? '' : 'no-body',
  };
}

/* ═══════════════════════════════════════════════════════════════
   v1.5.0 · DRAMeXchange D램·낸드 현물가 (/dram/spot, /dram/chart)
   dramexchange.com 첫 페이지에 실려 있는 현물가 표를 파싱한다(무료 공개분).
   과거 차트(chart.dramexchange.com/chart.php)는 MI 회원 전용이라,
   하루 1회 값을 KV(dram_hist_v1)에 쌓아 시계열을 만든다.
   ═══════════════════════════════════════════════════════════════ */
const DRAM_HOME = 'https://www.dramexchange.com/';
const DRAM_SEC = [
  ['dram-spot-price', 'DRAM Spot Price', 'dram'],
  ['Module-spot-price', 'Module Spot Price', 'module'],
  ['flash-spot-price', 'Flash Spot Price', 'flash'],
  ['gddr-spot-price', 'GDDR Spot Price', 'gddr'],
  ['wafer-spot-price', 'Wafer Spot Price', 'wafer'],
];
const MX = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
function dramDate(s) {
  const m = String(s || '').match(/(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?\s*(\d{1,2})\s+(\d{4})/);
  if (!m) return '';
  const mm = MX.indexOf(m[1]) + 1;
  return m[3] + '-' + pad2(mm) + '-' + pad2(+m[2]);
}
function dramCells(row) {
  const out = [];
  const re = /<td[^>]*>([\s\S]*?)<\/td>/gi;
  let m;
  while ((m = re.exec(row))) out.push(stripTags(m[1]));
  return out;
}
function dramNums(s) {
  const out = [];
  const re = /-?\d+(?:\.\d+)?/g;
  let m;
  const t = String(s || '').replace(/,/g, '');
  while ((m = re.exec(t))) out.push(parseFloat(m[0]));
  return out;
}
const DRAM_ITEM = /^(DDR\d|MLC|SLC|TLC|QLC|GDDR\d|eMMC|LPDDR\d|UDIMM|RDIMM|MicroSD|NAND|\d+Gb)/;
function dramKey(name) {
  return String(name).toLowerCase().replace(/gb/g, 'g').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
}
async function dramSpot() {
  const now = Date.now();
  let html = '', status = 0;
  try {
    const r = await fetch(DRAM_HOME, {
      headers: {
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
        accept: 'text/html', 'accept-language': 'en-US,en;q=0.9,ko;q=0.8',
      },
    });
    status = r.status;
    if (r.ok) html = await r.text();
  } catch (_) { status = 0; }
  const sections = [];
  if (html) {
    for (const [id, title, sec] of DRAM_SEC) {
      const re = new RegExp('<div id="' + id + '" class="index-price">([\\s\\S]*?)<\\/div>\\s*<!--');
      const m = html.match(re);
      if (!m) continue;
      const body = m[1];
      const dm = body.match(/index-price-title-date">([^<]*)/);
      const date = dramDate(dm ? dm[1] : '');
      const rows = [];
      const rre = /<tr class="index-price-items-content">([\s\S]*?)<\/tr>/g;
      let rm;
      while ((rm = rre.exec(body))) {
        const cs = dramCells(rm[1]);
        if (cs.length < 6 || !DRAM_ITEM.test(cs[0])) continue;
        const v = dramNums(cs.slice(1).join(' '));
        if (v.length < 5) continue;
        const chg = v.length > 5 && Math.abs(v[5]) < 1000 ? v[5] : 0;
        rows.push({ k: dramKey(cs[0]), n: cs[0], h: v[0], l: v[1], avg: v[4], chg });
      }
      if (rows.length) sections.push({ sec, title, date, rows });
    }
  }
  return { ok: sections.length > 0, src: 'dramexchange', url: DRAM_HOME, status, ts: now, sections };
}
/* KV 누적: 하루 1회, 마지막 점과 날짜가 다를 때만 append — v4.8.31b: 읽기는 메모리 5분 캐시로 KV 읽기도 절약 */
async function dramHistory(env, sections) {
  if (!env.KIS_KV || !sections || !sections.length) return false;
  let hist = gmemGet('dram_hist_v1', 5 * 60 * 1000);
  if (!hist) {
    try { hist = await kvD1FirstJson(env, 'dram_hist_v1', 0); } catch (_) {}
    if (hist) gmemSet('dram_hist_v1', hist);
  }
  const H = hist && hist.items ? hist : { v: 1, items: {} };
  let changed = false;
  for (const s of sections) {
    for (const row of s.rows) {
      const it = H.items[row.k] || (H.items[row.k] = { n: row.n, sec: s.sec, pts: [] });
      it.n = row.n; it.sec = s.sec;
      const last = it.pts[it.pts.length - 1];
      if (!last || last[0] !== s.date) { it.pts.push([s.date, row.avg]); changed = true; }
      else last[1] = row.avg;
      if (it.pts.length > 500) it.pts = it.pts.slice(-500);
    }
  }
  if (changed) {
    const okd = await d1kvPut(env, 'dram_hist_v1', H, 0);
    if (!okd) { try { await env.KIS_KV.put('dram_hist_v1', JSON.stringify(H)); } catch (_) { return false; } }
    gmemSet('dram_hist_v1', H);
  }
  return changed;
}

/* ═══════════════════════════════════════════════════════════════
   v1.6.0 (사이트 v4.8.0) · 새 엔드포인트 5종
   ─ /hangang        : 한강 기온 (api.ivl.is, 5분 캐시)
   ─ /lotto          : 로또 6/45 최신·회차·통계 (동행복권 JSON 프록시 · v1.9.34 · Edge Cache · KV 0)
   ─ /trend/futures  : 네이버 선물 매매동향 + KV 일별 60거래일 누적
   ─ /ranking/kr     : 네이버 실시간 랭킹 급등률·거래대금 TOP10 (15초 캐시 · v1.9.16)
   ─ /poll           : KV 1일 1투표 + 한줄 의견 (GET·POST)
   ─ /translate      : 해외 뉴스 한글 번역 (1시간 캐시, GET·POST)
   ═══════════════════════════════════════════════════════════════ */

/* 짧은 해시 — 캐시 키·투표자 식별용 (FNV-1a 32bit) */
function hash32(s) {
  let h = 0x811c9dc5;
  const str = String(s == null ? '' : s);
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;
  }
  return h.toString(36);
}
const comma = (n) => {
  const v = Math.round(Math.abs(num(n)));
  const s = String(v);
  let out = '';
  for (let i = 0; i < s.length; i++) out += s[i] + (s.length - i > 1 && (s.length - i) % 3 === 1 ? ',' : '');
  return (num(n) < 0 ? '-' : '') + out;
};
/* 원 단위 → '3조 1,274억' */
function wonText(v) {
  const n = Math.abs(num(v));
  if (n >= 1e12) { const jo = Math.floor(n / 1e12); const eok = Math.round((n % 1e12) / 1e8); return jo + '조' + (eok ? ' ' + comma(eok) + '억' : ''); }
  if (n >= 1e8) return comma(Math.round(n / 1e8)) + '억';
  if (n >= 1e4) return comma(Math.round(n / 1e4)) + '만';
  return comma(n);
}

/* ── /hangang · 한강 수온 ─────────────────────────────────────────
   v1.10.5 (사이트 v4.12.46) — 2026-12-23 실측: 1순위 api.ivl.is/hangangtemp/ 가
   {"error":"JSON 디코딩 오류 …"} 로 깨져 수온이 '–' 로 떨어졌다.
   → 서울 열린데이터광장 '서울시 한강 및 주요지천 수질 측정 자료'(WPOSInformationTime ·
     서울시 수질자동측정망 · 1시간 단위)를 1순위로 두고, 미러 → 구 소스 순으로 시도한다.
   · 1) openapi.seoul.go.kr:8088/{KEY}/json/WPOSInformationTime/1/24/  (KEY: env.SEOUL_API_KEY || 'sample')
   · 2) 미러 한강물온도.com — 같은 WPOSInformationTime JSON 이 SSR HTML 에 그대로 실려 옴
   · 3) api.hangang.life (캐시 API) · 4) api.ivl.is (구 · 현재 고장)
   대표값: 한강 본류 '선유' 우선 → 없으면 같은 시각 유효 측정소 → 0℃ 이하·'점검중'은 결측(–) */
const HANGANG_URL = 'https://api.ivl.is/hangangtemp/';
const HANGANG_MIRROR = 'https://xn--939at9l4tgt7l6ps.com/';
const HANGANG_LIFE = 'https://api.hangang.life/';
let hangangLast = null;      // 마지막 성공값 — 제공처가 잠깐 막혀도 이 값을 유지

/* 서울시 WPOSInformationTime 응답에서 측정 행만 꺼낸다 (필드명은 2026-01 W_TEMP→WATT 통합) */
function hgRowsOfSeoul(j) {
  const box = j && (j.WPOSInformationTime || j.wposInformationTime || j.WposInformationTime);
  let raw = box && (Array.isArray(box) ? box : (box.row !== undefined ? box.row : null));
  if (raw && !Array.isArray(raw) && Array.isArray(raw.row)) raw = raw.row;
  const list = Array.isArray(raw) ? raw : [];
  return list.map((r) => ({
    ymd: String((r && (r.YMD || r.ymd)) || '').replace(/[^0-9]/g, ''),
    hr: String((r && (r.HR || r.hr)) || '').slice(0, 5),
    name: String((r && (r.MSRSTN_NM || r.MSRSTN || r.name)) || '').trim(),
    watt: r && (r.WATT !== undefined ? r.WATT : (r.W_TEMP !== undefined ? r.W_TEMP : r.watt)),
  })).filter((r) => /^\d{8}$/.test(r.ymd) && /^\d{2}:\d{2}$/.test(r.hr) && r.name);
}
/* 미러(한강물온도.com) HTML 에 이스케이프되어 실린 WPOSInformationTime 행을 정규식으로 읽는다 */
function hgRowsOfMirror(html) {
  const s = String(html || '').replace(/\\/g, '');
  const re = /"YMD":"(\d{8})","HR":"(\d{2}:\d{2})","MSRSTN_NM":"([^"]+)","WATT":"([^"]+)"/g;
  const out = []; let m;
  while ((m = re.exec(s)) && out.length < 60) out.push({ ymd: m[1], hr: m[2], name: m[3], watt: m[4] });
  return out;
}
function hgBuild(rows, src, ts) {
  if (!rows || !rows.length) return null;
  const keyOf = (r) => r.ymd + ' ' + r.hr;
  const sorted = rows.slice().sort((a, b) => (b.ymd + b.hr).localeCompare(a.ymd + a.hr));
  const latestKey = keyOf(sorted[0]);
  const latest = sorted.filter((r) => keyOf(r) === latestKey);
  const okT = (r) => { const v = num(r.watt); return isFinite(v) && v > 0 && v < 60; };
  const seen = {};
  const stations = [];
  latest.forEach((r) => {
    if (seen[r.name]) return; seen[r.name] = 1;
    const v = num(r.watt);
    stations.push({ name: r.name, temp: okT(r) ? Math.round(v * 10) / 10 : null, text: String(r.watt) });
  });
  const pick = latest.find((r) => /선유/.test(r.name) && okT(r)) || latest.find(okT) || sorted.find(okT);
  if (!pick) return null;
  const temp = Math.round(num(pick.watt) * 10) / 10;
  const ymd = pick.ymd, hr = pick.hr;
  let stale = false, ageMin = null;
  try {
    const at = Date.UTC(+ymd.slice(0, 4), +ymd.slice(4, 6) - 1, +ymd.slice(6, 8),
      +hr.slice(0, 2), +hr.slice(3, 5)) - 9 * 3600 * 1000;
    ageMin = Math.max(0, Math.round((Date.now() - at) / 60000));
    stale = ageMin > 180;
  } catch (_) {}
  return {
    ok: true, src, temp, unit: '°C', station: pick.name, time: hr, date: ymd, stations,
    text: temp.toFixed(1) + '°C',
    desc: pick.name + ' ' + hr + ' 기준',
    stale, ageMin, ts,
  };
}
async function hgFetchText(url, timeout) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout || 8000);
  try {
    const r = await fetch(url, {
      signal: ctl.signal, redirect: 'follow',
      headers: { 'user-agent': NAVER_UA, accept: 'application/json,text/html;q=0.9,*/*;q=0.8' },
    });
    return { status: r.status, ok: r.ok, text: await r.text() };
  } finally { clearTimeout(timer); }
}
async function hangangTemp(env, dbg) {
  const ts = Date.now();
  const errs = [];
  /* 1) 서울 열린데이터광장 WPOSInformationTime (공식 · 수질자동측정망) */
  try {
    const key = (env && env.SEOUL_API_KEY) || 'sample';
    /* 샘플키는 한 번에 최대 5건만 허용(ERROR-335) — 최신 1시간 4개 측정소를 덮는 5건으로 요청.
       실제 발급키(SEOUL_API_KEY)가 있으면 24건(최근 6시간)을 받아 결측 시 직전 시각까지 내려간다. */
    const u = 'http://openapi.seoul.go.kr:8088/' + encodeURIComponent(key) + '/json/WPOSInformationTime/1/' + (key === 'sample' ? 5 : 24) + '/';
    const r = await hgFetchText(u, 8000);
    let j = null; try { j = JSON.parse(r.text); } catch (_) {}
    const rows = hgRowsOfSeoul(j);
    if (dbg) errs.push({ s: 'seoul', status: r.status, rows: rows.length, head: String(r.text || '').slice(0, 160) });
    const d = hgBuild(rows, 'seoul', ts);
    if (d) { hangangLast = { d, t: ts }; if (dbg) d.dbg = errs; return d; }
  } catch (e) { if (dbg) errs.push({ s: 'seoul', err: String((e && e.message) || e) }); }

  /* 2) 미러 한강물온도.com — 같은 서울시 응답이 SSR HTML 에 실려 온다 */
  try {
    const r = await hgFetchText(HANGANG_MIRROR, 8000);
    const rows = hgRowsOfMirror(r.text);
    if (dbg) errs.push({ s: 'mirror', status: r.status, rows: rows.length });
    const d = hgBuild(rows, 'mirror', ts);
    if (d) { hangangLast = { d, t: ts }; if (dbg) d.dbg = errs; return d; }
  } catch (e) { if (dbg) errs.push({ s: 'mirror', err: String((e && e.message) || e) }); }

  /* 3) api.hangang.life (캐시 API) */
  try {
    const r = await hgFetchText(HANGANG_LIFE, 8000);
    let j = null; try { j = JSON.parse(r.text); } catch (_) {}
    if (dbg) errs.push({ s: 'hangang.life', status: r.status, head: String(r.text || '').slice(0, 160) });
    const t0 = num(j && (j.TEMP !== undefined ? j.TEMP : (j.temp !== undefined ? j.temp : (j.temperature !== undefined ? j.temperature : (j.WATT !== undefined ? j.WATT : NaN)))));
    if (j && String(j.STATUS || '').toUpperCase() === 'OK' && isFinite(t0) && t0 > 0) {
      const kp = kstParts();
      const hr = (String(j.TIME || j.time || '').slice(0, 5) || (pad2(kp.date.getUTCHours()) + ':' + pad2(kp.date.getUTCMinutes())));
      const dt = (String(j.DATE || j.date || '').replace(/[^0-9]/g, '') || kp.ymd);
      const rows = dt.length === 8 && /^\d{2}:\d{2}$/.test(hr)
        ? [{ ymd: dt, hr, name: String(j.LOCATION || j.location || '선유'), watt: t0 }] : [];
      const d = rows.length ? hgBuild(rows, 'hanganglife', ts) : null;
      if (d) { hangangLast = { d, t: ts }; if (dbg) d.dbg = errs; return d; }
    }
  } catch (e) { if (dbg) errs.push({ s: 'hangang.life', err: String((e && e.message) || e) }); }

  /* 4) api.ivl.is (구 · 현재 고장) */
  try {
    const r = await hgFetchText(HANGANG_URL, 8000);
    let j = null; try { j = JSON.parse(r.text); } catch (_) {}
    if (dbg) errs.push({ s: 'ivl', status: r.status, head: String(r.text || '').slice(0, 160) });
    const temp = num(j && (j.temperature !== undefined ? j.temperature : j.temp));
    if (isFinite(temp) && temp > 0) {
      const dt = String((j && j.date) || '').replace(/[^0-9]/g, '');
      const hr = String((j && j.time) || '').slice(0, 5);
      const rows = dt.length === 8 && /^\d{2}:\d{2}$/.test(hr)
        ? [{ ymd: dt, hr, name: String(j.location || j.station || '중랑천'), watt: temp }] : [];
      const d = rows.length ? hgBuild(rows, 'ivl', ts) : null;
      if (d) { hangangLast = { d, t: ts }; if (dbg) d.dbg = errs; return d; }
    }
  } catch (e) { if (dbg) errs.push({ s: 'ivl', err: String((e && e.message) || e) }); }

  if (hangangLast && ts - hangangLast.t < 30 * 60 * 1000) {
    return Object.assign({}, hangangLast.d, { stale: true, ts, note: '제공처 응답 지연 — 직전 값을 보여줍니다', error: errs.map((x) => x.s + ':' + (x.err || x.status)).join(' ') });
  }
  return { ok: false, src: 'seoul', temp: null, unit: '°C', station: '', time: '', stations: [], text: '', err: errs.map((x) => x.s + ':' + (x.err || x.status)).join(' '),
    message: '한강 수온을 지금은 받아올 수 없어요. 잠시 뒤 다시 확인해 주세요.', ts, ...(dbg ? { dbg: errs } : {}) };
}

/* ══════════════════════════════════════════════════════════════════
   v1.9.34 · 🎱 로또 6/45 — 동행복권 공식 JSON 프록시 (Edge Cache · KV 0)
   ─ GET /lotto/latest              최신 회차 (당첨번호·보너스·1∼5등·1등 배출점 1·2등 자동/수동/반자동)
   ─ GET /lotto?round=N             N회차
   ─ GET /lotto/stats               HOT(최다 출현 TOP 5 · 전체 회차) · COLD(최장 미출현 TOP 5 · 최신 기준 연속 미출현)
   · 2026 사이트 개편으로 common.do(getLottoNumber) 는 메인으로 리다이렉트된다 — 지금 동행복권이 실제로 쓰는 내부 JSON:
       GET /lt645/selectPstLt645Info.do                                  → 최신 회차 1건
       GET /lt645/selectPstLt645Info.do?srchLtEpsd=all                    → 전 회차 (통계용 · 760KB)
       GET /lt645/selectPstLt645InfoNew.do?srchDir=center&srchLtEpsd=N    → N회차 주변 10회차
       GET /wnprchsplcsrch/selectLtWnShp.do?srchWnShpRnk=1|2&srchLtEpsd=N → 1·2등 배출점
     Referer https://www.dhlottery.co.kr/lt645/result 필요 · HTML(접속 대기·점검) 응답은 Content-Type 으로 걸러 실패 처리
   · 캐시 — 최신/회차 6h (토요일 20:30 KST 추첨 직후·일요일 새벽엔 3분) · 통계 12h · 모두 Edge Cache + isolate 메모리만 (KV 0)
   ══════════════════════════════════════════════════════════════════ */
const LOTTO_UA = 'Mozilla/5.0 (Linux; Android 14; SM-S926N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36';
const LOTTO_REF = 'https://www.dhlottery.co.kr/lt645/result';
async function lottoGetJSON(path, timeout) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout || 9000);
  try {
    const r = await fetch('https://www.dhlottery.co.kr' + path, {
      signal: ctl.signal,
      headers: { 'user-agent': LOTTO_UA, accept: 'application/json, text/javascript, */*; q=0.01', referer: LOTTO_REF, 'accept-language': 'ko-KR,ko;q=0.9' },
    });
    const ct = String(r.headers.get('content-type') || '');
    if (!r.ok) throw new Error('dhlottery ' + r.status);
    if (!/json/i.test(ct)) throw new Error('dhlottery non-json (' + ct.slice(0, 40) + ')');
    return await r.json();
  } finally { clearTimeout(timer); }
}
function lottoNumRow(it) {
  if (!it || typeof it !== 'object') return null;
  const nums = [1, 2, 3, 4, 5, 6].map((i) => Math.floor(num(it['tm' + i + 'WnNo'])));
  if (nums.some((n) => !(n >= 1 && n <= 45)) || new Set(nums).size !== 6) return null;
  const round = Math.floor(num(it.ltEpsd));
  if (!(round >= 1)) return null;
  const ymd = String(it.ltRflYmd || '').replace(/[^0-9]/g, '').slice(0, 8);
  const bonus = Math.floor(num(it.bnsWnNo));
  return {
    round, date: ymd.length === 8 ? `${ymd.slice(0, 4)}-${ymd.slice(4, 6)}-${ymd.slice(6, 8)}` : '',
    numbers: nums, bonus: (bonus >= 1 && bonus <= 45) ? bonus : null,
    prize1: Math.floor(num(it.rnk1WnAmt)), winners1: Math.floor(num(it.rnk1WnNope)),
    prize2: Math.floor(num(it.rnk2WnAmt)), winners2: Math.floor(num(it.rnk2WnNope)),
    winners3: Math.floor(num(it.rnk3WnNope)), winners4: Math.floor(num(it.rnk4WnNope)), winners5: Math.floor(num(it.rnk5WnNope)),
    sumWinners: Math.floor(num(it.sumWnNope)), totalSell: Math.floor(num(it.wholEpsdSumNtslAmt)),
    winType: { auto: Math.floor(num(it.winType1)), manual: Math.floor(num(it.winType2)), semi: Math.floor(num(it.winType3)) },
  };
}
async function lottoLatestRow() {
  const j = await lottoGetJSON('/lt645/selectPstLt645Info.do');
  const row = j && j.data && Array.isArray(j.data.list) ? j.data.list[0] : null;
  return lottoNumRow(row);
}
async function lottoRoundRow(round) {
  const j = await lottoGetJSON('/lt645/selectPstLt645InfoNew.do?srchDir=center&srchLtEpsd=' + encodeURIComponent(String(round)));
  const list = j && j.data && Array.isArray(j.data.list) ? j.data.list : [];
  const hit = list.map(lottoNumRow).filter(Boolean).find((x) => x.round === round);
  return hit || null;
}
async function lottoStores(round) {
  const one = async (rank) => {
    try {
      const j = await lottoGetJSON('/wnprchsplcsrch/selectLtWnShp.do?srchWnShpRnk=' + rank + '&srchLtEpsd=' + encodeURIComponent(String(round)) + '&srchShpLctn=', 9000);
      const list = j && j.data && Array.isArray(j.data.list) ? j.data.list : [];
      return list.map((s) => ({
        name: String(s.shpNm || s.tradNm || '').trim(),
        type: String(s.atmtPsvYnTxt || '').trim() || '자동',
        addr: String(s.shpAddr || s.rdnm || '').trim(),
        region: String(s.region || '').trim(),
      })).filter((s) => s.name);
    } catch (_) { return []; }
  };
  const [first, second] = await Promise.all([one(1), one(2)]);
  return { first, second };
}
async function lottoDetail(round) {
  const r = round ? await lottoRoundRow(round) : await lottoLatestRow();
  if (!r) return { ok: false, error: round ? 'round not found' : 'latest empty', round: round || null };
  const stores = await lottoStores(r.round);
  return Object.assign({ ok: true, src: 'dhlottery', ts: Date.now() }, r, { stores });
}
async function lottoStats() {
  const j = await lottoGetJSON('/lt645/selectPstLt645Info.do?srchLtEpsd=all', 18000);
  const list = j && j.data && Array.isArray(j.data.list) ? j.data.list : [];
  const rows = list.map(lottoNumRow).filter(Boolean).sort((a, b) => a.round - b.round);
  if (rows.length < 10) return { ok: false, error: 'stats data empty' };
  const to = rows[rows.length - 1].round;
  /* HOT — 전체 회차 본번호(보너스 제외) 출현 횟수 상위 5 */
  const cnt = new Array(46).fill(0);
  for (const r of rows) for (const n of r.numbers) cnt[n]++;
  const hot = [];
  for (let n = 1; n <= 45; n++) hot.push({ n, count: cnt[n] });
  hot.sort((a, b) => b.count - a.count || a.n - b.n);
  /* COLD — 최신 회차 기준 연속 미출현 회차 수 상위 5 */
  const lastSeen = new Array(46).fill(-1);
  for (let i = rows.length - 1; i >= 0; i--) for (const n of rows[i].numbers) if (lastSeen[n] < 0) lastSeen[n] = i;
  const cold = [];
  for (let n = 1; n <= 45; n++) cold.push({ n, miss: lastSeen[n] < 0 ? rows.length : (rows.length - 1 - lastSeen[n]) });
  cold.sort((a, b) => b.miss - a.miss || a.n - b.n);
  return { ok: true, src: 'dhlottery', ts: Date.now(), rounds: rows.length, from: rows[0].round, to, hot: hot.slice(0, 5), cold: cold.slice(0, 5) };
}
/* 토요일 추첨(20:35 KST) 직후·일요일 새벽엔 짧게, 그 밖엔 길게 — Cache API + 메모리만 (KV 0) */
function lottoCacheTtl(isStats) {
  if (isStats) return 12 * 3600 * 1000;
  const p = kstParts();
  const dow = p.date.getUTCDay();
  if ((dow === 6 && p.mins >= 20 * 60 + 20) || (dow === 0 && p.mins < 3 * 60)) return 3 * 60 * 1000;
  return 6 * 3600 * 1000;
}

/* ══════════════════════════════════════════════════════════════════
   v1.10.9 · 🎯 로또 "생성 번호 중 일치" 자동 집계 (Cloudflare D1 marketlive-db · 개인정보 0)
   v1.10.24 · 1·2·3등 일치 세트 lotto_round_hits 저장 + GET /lotto/hits topHits·totalDrawsAllTime·pendingSets·todayDraws
   ─ POST /lotto/log   뽑은 번호 세트 기록 (fire-and-forget · uid·IP·닉 저장 0 · 세트 단위)
   ─ GET  /lotto/hits  회차별 대조 요약 (60초 Edge 캐시 · 문구는 항상 "생성 번호 중 일치")
   · 문장 규칙: 과장 문구(당첨…자 표현) 금지 — "생성 번호 중 일치"만 사용.
   · D1 테이블 lotto_draws(id, draw_no, nums, bonus, created_at) · lotto_round_stats(round PK, m1~m5, total_sets…)
   · 토요일 추첨(20:35 KST) 뒤 5분 크론이 자동 멱등 대조 + GET /lotto/hits 미스 시 lazy 보강.
   ══════════════════════════════════════════════════════════════════ */
const LOTTO_EPOCH_MS = Date.UTC(2002, 11, 7, 11, 35, 0);   /* 1회 추첨 2002-12-07 20:35 KST (=11:35 UTC) */
const LOTTO_WEEK_MS = 7 * 86400000;
function lottoDrawRound(nowMs) { return 1 + Math.ceil((num(nowMs === undefined ? Date.now() : nowMs) - LOTTO_EPOCH_MS) / LOTTO_WEEK_MS); }   /* 다음(또는 진행 중인) 추첨 회차 */
function lottoDrawAt(round) { return LOTTO_EPOCH_MS + (num(round) - 1) * LOTTO_WEEK_MS; }
let LOTTO_TABLES_READY = false;
async function lottoHitsEnsureTables(env) {
  if (!env.DB) return false;
  if (LOTTO_TABLES_READY) return true;
  try {
    await env.DB.batch([
      env.DB.prepare('CREATE TABLE IF NOT EXISTS lotto_draws (id INTEGER PRIMARY KEY AUTOINCREMENT, draw_no INTEGER NOT NULL, nums TEXT NOT NULL, bonus INTEGER, created_at INTEGER NOT NULL)'),
      env.DB.prepare('CREATE INDEX IF NOT EXISTS idx_lotto_draws_round ON lotto_draws (draw_no, id)'),
      env.DB.prepare('CREATE INDEX IF NOT EXISTS idx_lotto_draws_created ON lotto_draws (created_at)'),
      env.DB.prepare('CREATE TABLE IF NOT EXISTS lotto_round_stats (round INTEGER PRIMARY KEY, draw_date TEXT NOT NULL DEFAULT \'\', win_nums TEXT NOT NULL, bonus INTEGER, total_sets INTEGER NOT NULL DEFAULT 0, m1 INTEGER NOT NULL DEFAULT 0, m2 INTEGER NOT NULL DEFAULT 0, m3 INTEGER NOT NULL DEFAULT 0, m4 INTEGER NOT NULL DEFAULT 0, m5 INTEGER NOT NULL DEFAULT 0, checked_at INTEGER NOT NULL, src TEXT NOT NULL DEFAULT \'cron\')'),
      /* v1.10.24 · 1~3등 일치 세트(익명 · 개인정보 0) — 회차당 최대 50건 */
      env.DB.prepare('CREATE TABLE IF NOT EXISTS lotto_round_hits (id INTEGER PRIMARY KEY AUTOINCREMENT, round INTEGER NOT NULL, rank INTEGER NOT NULL, nums TEXT NOT NULL, bonus INTEGER, win_nums TEXT NOT NULL, win_bonus INTEGER, matched_at INTEGER NOT NULL)'),
      env.DB.prepare('CREATE INDEX IF NOT EXISTS idx_lotto_round_hits_round ON lotto_round_hits (round, rank)'),
    ]);
    LOTTO_TABLES_READY = true;
    return true;
  } catch (_) { return false; }
}
const LOTTO_LOG = globalThis.__mlLottoLog || (globalThis.__mlLottoLog = { byIp: new Map(), byUid: new Map(), day: { ymd: '', sets: 0 } });
/* ══ v1.10.28 · 로또 연속 생성 누락 근본 수정 — 게이트 한도 단일 표 ══
   이전: uid 60초에 10세트 초과면 무조건 429(cool) → 10게임 뽑고 1분 안에 또 뽑으면 전부 튕겨
         "연속 생성 엄청 했는데 적용이 안 됐다"의 원인.
   지금: 한 번에 10게임까지 나오는 앱 특성을 반영해 uid 60초 100세트(10게임×10회)까지 허용.
        전역 일 상한 4,000세트는 그대로 둔다 — D1 무료 쓰기 100,000회/일 안에서 안전한 값. */
const LOTTO_GATE = { dayCapSets: 4000, ipReqPerMin: 20, ipDaySets: 1000, uidSetsPerMin: 100 };
function lottoLogGate(ip, uid, nSets) {
  const now = Date.now(); const p = kstParts();
  if (LOTTO_LOG.day.ymd !== p.ymd) LOTTO_LOG.day = { ymd: p.ymd, sets: 0 };
  /* ① 전역 일 상한 4,000세트 — 대량 조합 깔기(어뷰징) 원천 차단 */
  if (LOTTO_LOG.day.sets + nSets > LOTTO_GATE.dayCapSets) return { ok: false, reason: 'cap' };
  /* ② IP: 분당 20요청 유지 · 일 1,000세트 */
  const k = hash32('ip:' + (ip || 'anon')); const a = LOTTO_LOG.byIp.get(k);
  if (a && now - a.t < 60000 && a.req >= LOTTO_GATE.ipReqPerMin) return { ok: false, reason: 'rate' };
  if (a && now - a.dayT < 86400000 && a.sets + nSets > LOTTO_GATE.ipDaySets) return { ok: false, reason: 'rate' };
  /* ③ uid(있으면): 60초 창에 100세트 초과 시 차단 (연속 10게임×10회까지 통과 · 폭주 연타는 차단) */
  if (uid) { const u = LOTTO_LOG.byUid.get(uid); if (u && now - u.t < 60000 && u.sets + nSets > LOTTO_GATE.uidSetsPerMin) return { ok: false, reason: 'cool' }; }
  const rec = (a && now - a.dayT < 86400000) ? a : { t: now, req: 0, sets: 0, dayT: now };
  if (now - rec.t >= 60000) { rec.t = now; rec.req = 0; }
  rec.req += 1; rec.sets += nSets; LOTTO_LOG.byIp.set(k, rec);
  if (uid) { const u = (LOTTO_LOG.byUid.get(uid) && now - LOTTO_LOG.byUid.get(uid).t < 60000) ? LOTTO_LOG.byUid.get(uid) : { t: now, sets: 0 }; u.t = now; u.sets += nSets; LOTTO_LOG.byUid.set(uid, u); }
  LOTTO_LOG.day.sets += nSets;
  if (LOTTO_LOG.byIp.size > 2000) LOTTO_LOG.byIp.delete(LOTTO_LOG.byIp.keys().next().value);
  if (LOTTO_LOG.byUid.size > 2000) LOTTO_LOG.byUid.delete(LOTTO_LOG.byUid.keys().next().value);
  return { ok: true };
}
async function lottoLogHandle(env, body, ip) {
  if (!env.DB) return { status: 503, body: { ok: false, error: 'storage unavailable' } };
  const okT = await lottoHitsEnsureTables(env);
  if (!okT) return { status: 503, body: { ok: false, error: 'storage unavailable' } };
  if (!body || typeof body !== 'object') return { status: 400, body: { ok: false, error: 'invalid json' } };
  const uid = (typeof body.uid === 'string' && /^[A-Za-z0-9_-]{8,64}$/.test(body.uid)) ? body.uid : '';
  const inSets = Array.isArray(body.sets) ? body.sets : [];
  if (inSets.length > 10) return { status: 400, body: { ok: false, error: 'too many sets' } };
  const raw = inSets.slice(0, 10);
  const rows = [];
  for (const g of raw) {
    if (!g || !Array.isArray(g.n) || g.n.length !== 6) continue;
    const ns = g.n.map((x) => Number(x));
    if (ns.some((n) => !(Number.isInteger(n) && n >= 1 && n <= 45)) || new Set(ns).size !== 6) continue;
    ns.sort((a, b) => a - b);
    let b = (g.b == null) ? null : Number(g.b);
    if (b != null && !(Number.isInteger(b) && b >= 1 && b <= 45 && ns.indexOf(b) < 0)) b = null;
    rows.push({ csv: ns.map((n) => pad2(n)).join(','), b: b });
  }
  if (!rows.length) return { status: 400, body: { ok: false, error: 'no valid sets' } };
  const now = Date.now();
  let drawNo = lottoDrawRound(now);
  /* 방어: 서버 시계 이상 등으로 최신 회차와 1 이상 벌어지면 latest+1 로 보정 */
  try {
    const latest = await edgeGetJson('lotto_latest_row_v1', 3 * 60000);
    if (latest && latest.round && Math.abs(drawNo - latest.round) > 1) drawNo = latest.round + 1;
  } catch (_) {}
  const gate = lottoLogGate(ip, uid, rows.length);
  if (!gate.ok) {
    if (gate.reason === 'cap') return { status: 200, body: { ok: true, capped: true, n: 0 } };
    return { status: 429, body: { ok: false, error: gate.reason === 'cool' ? 'rate' : 'rate', retry: 60 } };
  }
  try {
    const stmts = rows.map((r) => env.DB.prepare('INSERT INTO lotto_draws(draw_no,nums,bonus,created_at) VALUES (?1,?2,?3,?4)').bind(drawNo, r.csv, r.b, now));
    await env.DB.batch(stmts);
  } catch (_) { return { status: 503, body: { ok: false, error: 'write failed' } }; }
  return { status: 200, body: { ok: true, drawNo: drawNo, n: rows.length } };
}
/* 판정표 — ml_lotto_game.js judgeGame 미러 (보너스 미저장 세트는 2등으로 세지 않고 3등 보수 집계) */
function lottoRankOf(nums6, bonusSet, winNums, winBonus) {
  let m = 0; for (const n of nums6) if (winNums.indexOf(n) >= 0) m++;
  if (m === 6) return 1;
  if (m === 5) return (winBonus && num(bonusSet) === winBonus) ? 2 : 3;
  if (m === 4) return 4;
  if (m === 3) return 5;
  return 0;
}
async function lottoAggregateRound(env, draw, src) {
  const win = draw.numbers.map(Number).sort((a, b) => a - b), bonus = num(draw.bonus) || 0;
  const winCsv = win.join(',');
  const r = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 }; let total = 0, lastId = 0;
  const hits = [];                                           /* v1.10.24 · 1~3등 일치 세트(익명 — uid·IP·닉 저장 0) */
  for (let guard = 0; guard < 40; guard++) {                 /* 최대 20,000세트 */
    const res = await env.DB.prepare('SELECT id, nums, bonus FROM lotto_draws WHERE draw_no=?1 AND id>?2 ORDER BY id LIMIT 500').bind(draw.round, lastId).all();
    const rows = (res && res.results) || [];
    if (!rows.length) break;
    for (const row of rows) {
      const ns = String(row.nums || '').split(',').map((x) => parseInt(x, 10)).filter((n) => n >= 1 && n <= 45);
      if (ns.length !== 6 || new Set(ns).size !== 6) continue;
      total++;
      const rk = lottoRankOf(ns, row.bonus, win, bonus);
      if (rk) r[rk]++;
      if (rk >= 1 && rk <= 3) {                              /* 1·2·3등만 저장 후보 */
        const sorted = ns.slice().sort((a, b) => a - b);
        let bv = (row.bonus == null || row.bonus === '') ? null : Number(row.bonus);
        if (bv != null && !(Number.isInteger(bv) && bv >= 1 && bv <= 45)) bv = null;
        hits.push({ id: num(row.id), rank: rk, nums: sorted.join(','), bonus: bv });
      }
    }
    lastId = num(rows[rows.length - 1].id);
    if (rows.length < 500) break;
  }
  const now = Date.now();
  /* 재대조 멱등 — 같은 회차의 기존 1~3등 기록을 지우고 다시 넣는다(중복 0) · rank ASC(1등→2등→3등) · 회차당 최대 50건 */
  hits.sort((a, b) => (a.rank - b.rank) || (a.id - b.id));
  const top = hits.slice(0, 50);
  const hitStmts = [env.DB.prepare('DELETE FROM lotto_round_hits WHERE round=?1').bind(draw.round)];
  for (const h of top) {
    hitStmts.push(env.DB.prepare('INSERT INTO lotto_round_hits(round,rank,nums,bonus,win_nums,win_bonus,matched_at) VALUES (?1,?2,?3,?4,?5,?6,?7)')
      .bind(draw.round, h.rank, h.nums, h.bonus, winCsv, bonus || null, now));
  }
  await env.DB.batch(hitStmts);
  await env.DB.prepare(
    'INSERT INTO lotto_round_stats(round,draw_date,win_nums,bonus,total_sets,m1,m2,m3,m4,m5,checked_at,src) VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12) ' +
    'ON CONFLICT(round) DO UPDATE SET draw_date=excluded.draw_date, win_nums=excluded.win_nums, bonus=excluded.bonus, total_sets=excluded.total_sets, ' +
    'm1=excluded.m1, m2=excluded.m2, m3=excluded.m3, m4=excluded.m4, m5=excluded.m5, checked_at=excluded.checked_at, src=excluded.src'
  ).bind(draw.round, draw.date || '', winCsv, bonus || null, total, r[1], r[2], r[3], r[4], r[5], now, src || 'cron').run();
  return { round: draw.round, total: total, ranks: r, topHits: top.length };
}
/* 토요일 20:35 추첨 → 20:45부터 대조. 실패 대비 일요일 00:00~03:00·월요일 00:00~00:30 재시도 창 */
function lottoAggWindow(p) {
  const dow = p.date.getUTCDay(), m = p.mins;
  return (dow === 6 && m >= 20 * 60 + 45) || (dow === 0 && m < 180) || (dow === 1 && m < 30);
}
async function lottoHitsEnsure(env, src) {                 /* 멱등: 이미 있으면 아무것도 안 함 */
  if (!env.DB) return null;
  if (!(await lottoHitsEnsureTables(env))) return null;
  const guard = GMEM.get('lotto_agg_try');
  if (guard && Date.now() - guard.t < 60000) return null;   /* cron 5분 마다 반복 쿼리 방지(1분 스로틀) */
  GMEM.set('lotto_agg_try', { t: Date.now(), d: 1 });
  let latest = await edgeGetJson('lotto_latest_row_v1', 3 * 60000);
  if (!latest) { try { latest = await lottoLatestRow(); } catch (_) { latest = null; } if (latest) await edgePutJson('lotto_latest_row_v1', latest, 180); }
  if (!latest || !latest.round) return null;
  /* 오늘(아직 추첨 전)이면 latest 는 지난 회차 — 이미 집계됐는지 확인 */
  const have = await d1First(env, 'SELECT round FROM lotto_round_stats WHERE round=?1', latest.round);
  if (have) return null;
  const stats = await lottoAggregateRound(env, latest, src || 'cron');
  try { await edgeStore().delete(edgeReq('lotto_hits_v1')); } catch (_) {}
  return stats;
}
function lottoHitsRow(r) {
  return { round: Math.round(num(r.round)), date: String(r.draw_date || ''), checkedAt: Math.round(num(r.checked_at)), totalSets: Math.round(num(r.total_sets)), ranks: { '1': Math.round(num(r.m1)), '2': Math.round(num(r.m2)), '3': Math.round(num(r.m3)), '4': Math.round(num(r.m4)), '5': Math.round(num(r.m5)) } };
}
async function lottoHitsPayload(env) {
  if (!env.DB) return null;
  if (!(await lottoHitsEnsureTables(env))) return null;
  try {
    const res = await env.DB.prepare('SELECT round, draw_date, total_sets, m1, m2, m3, m4, m5, checked_at FROM lotto_round_stats ORDER BY round DESC LIMIT 8').all();
    const rows = (res && res.results) || [];
    const recent = rows.map(lottoHitsRow);
    const latest = recent[0] || null;
    const agg = await env.DB.prepare('SELECT COUNT(*) AS rounds, MIN(round) AS frm, MAX(round) AS too, SUM(total_sets) AS ts, SUM(m1) AS s1, SUM(m2) AS s2, SUM(m3) AS s3, SUM(m4) AS s4, SUM(m5) AS s5 FROM lotto_round_stats').first();
    const cumulative = agg && num(agg.rounds) > 0 ? {
      rounds: Math.round(num(agg.rounds)), from: Math.round(num(agg.frm)), to: Math.round(num(agg.too)), totalSets: Math.round(num(agg.ts)),
      ranks: { '1': Math.round(num(agg.s1)), '2': Math.round(num(agg.s2)), '3': Math.round(num(agg.s3)), '4': Math.round(num(agg.s4)), '5': Math.round(num(agg.s5)) },
    } : { rounds: 0, from: 0, to: 0, totalSets: 0, ranks: { '1': 0, '2': 0, '3': 0, '4': 0, '5': 0 } };
    /* ── v1.10.24 · 1~3등 일치 목록(최신순 최대 30건) · 누적 발행 게임 수(관리자 #admin 카드용) ── */
    const hr = await env.DB.prepare('SELECT h.round, h.rank, h.nums, h.bonus, h.win_nums, h.win_bonus, h.matched_at, COALESCE(s.draw_date, \'\') AS draw_date FROM lotto_round_hits h LEFT JOIN lotto_round_stats s ON s.round = h.round ORDER BY h.round DESC, h.rank ASC, h.id ASC LIMIT 30').all();
    const csv6 = (csv) => String(csv || '').split(',').map((x) => parseInt(x, 10)).filter((n) => n >= 1 && n <= 45).slice(0, 6);
    const topHits = ((hr && hr.results) || []).map((h) => ({
      round: Math.round(num(h.round)), rank: Math.round(num(h.rank)), date: String(h.draw_date || ''),
      nums: csv6(h.nums), bonus: (h.bonus == null || h.bonus === '') ? null : Math.round(num(h.bonus)),
      winNums: csv6(h.win_nums), winBonus: (h.win_bonus == null || h.win_bonus === '') ? null : Math.round(num(h.win_bonus)),
      matchedAt: Math.round(num(h.matched_at)),
    })).filter((h) => h.round >= 1 && h.rank >= 1 && h.rank <= 3 && h.nums.length === 6 && h.winNums.length === 6);
    const totRow = await env.DB.prepare('SELECT COUNT(*) AS c FROM lotto_draws').first();
    const totalDrawsAllTime = Math.round(num(totRow && totRow.c));
    /* 아직 lotto_round_stats 에 집계되지 않은(추첨 대기 중인) 회차의 발행 게임 수 = pendingSets */
    const pendRow = await env.DB.prepare('SELECT COUNT(*) AS c FROM lotto_draws WHERE draw_no > COALESCE((SELECT MAX(round) FROM lotto_round_stats), 0)').first();
    const pendingSets = Math.round(num(pendRow && pendRow.c));
    /* 오늘(KST) 발행 수 */
    let todayDraws = 0;
    try {
      const kp = kstParts();
      const dayStart = Date.UTC(+kp.ymd.slice(0, 4), +kp.ymd.slice(4, 6) - 1, +kp.ymd.slice(6, 8)) - 9 * 3600e3;
      const tdRow = await env.DB.prepare('SELECT COUNT(*) AS c FROM lotto_draws WHERE created_at >= ?1').bind(dayStart).first();
      todayDraws = Math.round(num(tdRow && tdRow.c));
    } catch (_) {}
    return { ok: true, src: 'd1', label: '생성 번호 중 일치', latest: latest, cumulative: cumulative, recent: recent.slice(0, 5),
      topHits: topHits, hasTopHits: topHits.length > 0,
      totalDrawsAllTime: totalDrawsAllTime, pendingSets: pendingSets, todayDraws: todayDraws, ts: Date.now() };
  } catch (_) { return null; }
}

/* ── v4.12.92 · 🌙 24시간 해외가 (GET /kr/overseas-ref) ───────────
   · Hyperliquid 공개 API(api.hyperliquid.xyz/info · HIP-3 xyz dex) 무기한 선물 단일 소스.
     v4.12.92 — OKX·Gate·KuCoin 호출 완전 제거 (SOURCE_FLAGS.okx/gate/kucoin = false).
   · 한국 대표(삼성전자·SK하이닉스·현대차·코스피200·EWY)는 Hyperliquid xyz 시세를 원/달러로 원화 환산,
     국내 전일 종가(네이버) 대비 등락률. Hyperliquid 에 없는 한국 개별주(삼성전기·NAVER·LG전자·CSOP 2X)는 뺐다.
   · 해외 지수·원자재·미국 주식·환율은 Hyperliquid 가격 그대로 + 24시간 전(prevDayPx) 대비 등락률.
   · 대표 코인(BTC·ETH·SOL·XRP)은 프론트(app.js)가 업비트 원화 시세로 채운다.
   · KV 쓰기 0 — Edge Cache 10초 + 인메모리, 실패 시 직전 성공본(edgeGetJsonAny)으로 폴백. */
const KR_OV = [
  /* 🇰🇷 국내 — Hyperliquid xyz 시세를 원화 환산(코스피200은 포인트). 국내 전일 종가 대비 */
  { code: '005930', name: '삼성전자', nameEn: 'Samsung Electronics', hl: 'SMSN', kind: 'stock', naver: '005930', group: 'kr', unit: 'krw', digits: 0 },
  { code: '000660', name: 'SK하이닉스', nameEn: 'SK hynix', hl: 'SKHX', kind: 'stock', naver: '000660', group: 'kr', unit: 'krw', digits: 0 },
  { code: '005380', name: '현대차', nameEn: 'Hyundai Motor', hl: 'HYUNDAI', kind: 'stock', naver: '005380', group: 'kr', unit: 'krw', digits: 0 },
  { code: 'KR200', name: '코스피200', nameEn: 'KOSPI 200', hl: 'KR200', kind: 'index', naver: 'KPI200', group: 'kr', unit: 'pt', digits: 2 },
  { code: 'EWY', name: '한국 ETF(EWY)', nameEn: 'Korea ETF (EWY)', hl: 'EWY', kind: 'etf', naver: '', group: 'kr', unit: 'krw', digits: 0 },
  /* 📊 지수·ETF — 포인트(pt)·달러(usd) 그대로 표시 */
  { code: 'NAS100', name: '나스닥100', nameEn: 'Nasdaq 100', hl: 'XYZ100', kind: 'index', naver: '', group: 'idx', unit: 'pt', digits: 1 },
  { code: 'SPX500', name: 'S&P500', nameEn: 'S&P 500', hl: 'SP500', kind: 'index', naver: '', group: 'idx', unit: 'pt', digits: 1 },
  { code: 'JP225', name: '닛케이225', nameEn: 'Nikkei 225', hl: 'JP225', kind: 'index', naver: '', group: 'idx', unit: 'pt', digits: 1 },
  { code: 'NIFTY', name: '인도 니프티50', nameEn: 'NIFTY 50', hl: 'NIFTY', kind: 'index', naver: '', group: 'idx', unit: 'pt', digits: 1 },
  { code: 'TQQQ', name: '나스닥 3배 롱(TQQQ)', nameEn: 'Nasdaq 3x Long (TQQQ)', hl: 'TQQQ', kind: 'etf', naver: '', group: 'idx', unit: 'usd', digits: 2 },
  { code: 'SOXL', name: '반도체 3배 롱(SOXL)', nameEn: 'Semiconductor 3x Long (SOXL)', hl: 'SOXL', kind: 'etf', naver: '', group: 'idx', unit: 'usd', digits: 2 },
  { code: 'TLT', name: '미국 20년 국채(TLT)', nameEn: 'US 20Y Treasury (TLT)', hl: 'TLT', kind: 'etf', naver: '', group: 'idx', unit: 'usd', digits: 2 },
  /* 🛢️ 원자재 — 달러(usd) 그대로 표시 */
  { code: 'XAU', name: '금', nameEn: 'Gold', hl: 'GOLD', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 2 },
  { code: 'XAG', name: '은', nameEn: 'Silver', hl: 'SILVER', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 2 },
  { code: 'CL', name: 'WTI 원유', nameEn: 'WTI Crude', hl: 'CL', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 2 },
  { code: 'NG', name: '천연가스', nameEn: 'Natural Gas', hl: 'NATGAS', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 3 },
  { code: 'COPPER', name: '구리', nameEn: 'Copper', hl: 'COPPER', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 3 },
  { code: 'PLATINUM', name: '백금', nameEn: 'Platinum', hl: 'PLATINUM', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 1 },
  { code: 'PALLADIUM', name: '팔라듐', nameEn: 'Palladium', hl: 'PALLADIUM', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 1 },
  { code: 'HO', name: '난방유', nameEn: 'Heating Oil', hl: 'HO', kind: 'cmd', naver: '', group: 'cmd', unit: 'usd', digits: 3 },
  /* 🇺🇸 미국 인기주 — 달러(usd) 그대로 표시 */
  { code: 'NVDA', name: '엔비디아', nameEn: 'NVIDIA', hl: 'NVDA', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'TSLA', name: '테슬라', nameEn: 'Tesla', hl: 'TSLA', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AAPL', name: '애플', nameEn: 'Apple', hl: 'AAPL', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'MSFT', name: '마이크로소프트', nameEn: 'Microsoft', hl: 'MSFT', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AMZN', name: '아마존', nameEn: 'Amazon', hl: 'AMZN', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'GOOGL', name: '구글(알파벳)', nameEn: 'Alphabet (Google)', hl: 'GOOGL', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'META', name: '메타', nameEn: 'Meta', hl: 'META', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AMD', name: 'AMD', nameEn: 'AMD', hl: 'AMD', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'AVGO', name: '브로드컴', nameEn: 'Broadcom', hl: 'AVGO', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'MU', name: '마이크론', nameEn: 'Micron', hl: 'MU', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'TSM', name: 'TSMC', nameEn: 'TSMC', hl: 'TSM', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'PLTR', name: '팔란티어', nameEn: 'Palantir', hl: 'PLTR', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'COIN', name: '코인베이스', nameEn: 'Coinbase', hl: 'COIN', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'MSTR', name: '스트래티지(MSTR)', nameEn: 'Strategy (MSTR)', hl: 'MSTR', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'ORCL', name: '오라클', nameEn: 'Oracle', hl: 'ORCL', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'INTC', name: '인텔', nameEn: 'Intel', hl: 'INTC', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'NFLX', name: '넷플릭스', nameEn: 'Netflix', hl: 'NFLX', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'ARM', name: 'ARM', nameEn: 'Arm Holdings', hl: 'ARM', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'ASML', name: 'ASML', nameEn: 'ASML', hl: 'ASML', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'BABA', name: '알리바바', nameEn: 'Alibaba', hl: 'BABA', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  { code: 'SKHY', name: 'SK하이닉스 ADR(SKHY)', nameEn: 'SK hynix ADS (SKHY)', hl: 'SKHY', kind: 'us', naver: '', group: 'us', unit: 'usd', digits: 2 },
  /* 💱 환율 — 소수점 4자리(XYZ 는 2자리) */
  { code: 'EURUSD', name: '유로/달러', nameEn: 'EUR/USD', hl: 'EUR', kind: 'fx', naver: '', group: 'fx', unit: 'fx', digits: 4 },
  { code: 'GBPUSD', name: '파운드/달러', nameEn: 'GBP/USD', hl: 'GBP', kind: 'fx', naver: '', group: 'fx', unit: 'fx', digits: 4 },
  { code: 'USDJPY', name: '달러/엔', nameEn: 'USD/JPY', hl: 'JPY', kind: 'fx', naver: '', group: 'fx', unit: 'fx', digits: 2 },
];
const KR_OV_KEY = 'kr_overseas_ref_v2';
const KR_OV_HL_URL = 'https://api.hyperliquid.xyz/info';
async function krOvFetchJSON(url, timeout) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout || 9000);
  try {
    const r = await fetch(url, {
      signal: ctl.signal,
      headers: { 'user-agent': NAVER_UA, accept: 'application/json', 'accept-language': 'ko-KR,ko;q=0.9' },
    });
    if (!r.ok) throw new Error('http ' + r.status);
    return await r.json();
  } finally { clearTimeout(timer); }
}
/* v4.12.92 · Hyperliquid info POST (공개 API · 키 없음) */
async function krOvPostJSON(url, body, timeout) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout || 9000);
  try {
    const r = await fetch(url, {
      method: 'POST', signal: ctl.signal,
      headers: { 'user-agent': NAVER_UA, accept: 'application/json', 'content-type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error('http ' + r.status);
    return await r.json();
  } finally { clearTimeout(timer); }
}
/* Hyperliquid xyz(HIP-3) — metaAndAssetCtxs · markPx(없으면 midPx/oraclePx) / prevDayPx(24시간 전) → { usd, prev, pct, oracle, oi, ts, src } */
async function krOvHyperliquid() {
  const j = await krOvPostJSON(KR_OV_HL_URL, { type: 'metaAndAssetCtxs', dex: 'xyz' }, 9000);
  const meta = (Array.isArray(j) && j[0] && Array.isArray(j[0].universe)) ? j[0] : null;
  const ctxs = (Array.isArray(j) && Array.isArray(j[1])) ? j[1] : [];
  if (!meta) throw new Error('Hyperliquid meta 형식 오류');
  const m = new Map();
  meta.universe.forEach((u, i) => {
    const name = String((u && u.name) || '').replace(/^xyz:/i, '').toUpperCase();
    const c = ctxs[i] || {};
    const mark = num(c.markPx) || num(c.midPx) || num(c.oraclePx);
    if (!name || !(mark > 0)) return;
    const prev = num(c.prevDayPx);
    const pct = prev > 0 ? (mark / prev - 1) * 100 : NaN;
    m.set(name, { usd: mark, prev, pct, oracle: num(c.oraclePx), oi: num(c.openInterest), ts: Date.now(), src: 'Hyperliquid' });
  });
  if (!m.size) throw new Error('Hyperliquid 자산 없음');
  return m;
}
/* v4.12.81 · P1-3 — 네이버 원/달러(하나은행 고시) 실시간 — 주말에도 갱신된다(CNBC KRW= 는 주말에 금요일 값 고정) */
/* v4.12.90 · Frankfurter v2 일일 기준환율 — [{date, base:'USD', quote:'KRW', rate}] → { ok, date, rates:{KRW,...}, src } */
async function fxRefFrankfurter() {
  const quotes = 'KRW,EUR,JPY,GBP,CNY,CHF,AUD,CAD';
  const r = await fetch('https://api.frankfurter.dev/v2/rates?base=USD&quotes=' + quotes, { headers: { accept: 'application/json' }, signal: AbortSignal.timeout(8000) });
  if (!r.ok) throw new Error('frankfurter HTTP ' + r.status);
  const arr = await r.json();
  if (!Array.isArray(arr) || !arr.length) throw new Error('frankfurter 형식 오류');
  const rates = {}; let date = '';
  for (const x of arr) { if (!x || !x.quote || !(num(x.rate) > 0)) continue; rates[String(x.quote)] = num(x.rate); if (!date && x.date) date = String(x.date); }
  if (!(rates.KRW > 0)) throw new Error('frankfurter KRW 없음');
  return { ok: true, date, base: 'USD', rates, src: 'Frankfurter(ECB·중앙은행 블렌딩)', note: '일일 기준환율 · Exchange rates: Frankfurter (frankfurter.dev)', ts: Date.now() };
}

async function naverUsdkrw() {
  const j = await krOvFetchJSON('https://m.stock.naver.com/front-api/marketIndex/productDetail?category=exchange&reutersCode=FX_USDKRW', 8000);
  const r = j && j.result;
  const p = r ? num(String(r.closePrice || '').replace(/,/g, '')) : 0;
  if (!(p > 0)) return null;
  const pctRaw = num(String(r.fluctuationsRatio || '').replace(/[^0-9.\-]/g, ''));
  const tn = String((r.fluctuationsType && (r.fluctuationsType.name || r.fluctuationsType.text)) || '');
  const down = /FALL|DOWN|하락/i.test(tn);
  const ms = r.localTradedAt ? Date.parse(r.localTradedAt) : 0;
  return { value: p, pct: isFinite(pctRaw) ? (down ? -Math.abs(pctRaw) : pctRaw) : NaN, at: r.localTradedAt || '', ts: (isFinite(ms) && ms > 0) ? ms : Date.now(), src: 'Naver' };
}
/* 실시간 원/달러 — Naver(하나은행 고시·주말 갱신) 1순위, CNBC(KRW=) 2순위, Yahoo(KRW=X) 3순위 */
async function krOvFx() {
  try {
    const n = await naverUsdkrw();
    if (n && n.value > 0) return { value: n.value, pct: n.pct, at: n.at, src: 'Naver', ts: n.ts || Date.now() };
  } catch (_) {}
  try {
    const q = await rptCnbcQuotes(['KRW=']);
    const p = num(q && q['KRW='] && q['KRW='].p);
    if (p > 0) return { value: p, src: 'CNBC', ts: Date.now() };
  } catch (_) {}
  const j = await krOvFetchJSON('https://query1.finance.yahoo.com/v8/finance/chart/KRW=X?range=1d&interval=5m&includePrePost=false', 9000);
  const meta = j && j.chart && j.chart.result && j.chart.result[0] && j.chart.result[0].meta;
  const p2 = num(meta && meta.regularMarketPrice);
  if (!(p2 > 0)) throw new Error('fx none');
  return { value: p2, src: 'Yahoo', ts: Date.now() };
}
/* 국내 종가(네이버) — 삼성전자·SK하이닉스·현대차 + 코스피200. EWY 는 야후 전일 종가(달러). */
async function krOvCloses() {
  const out = {};
  const stocks = KR_OV.filter((x) => x.naver && x.kind === 'stock').map((x) => x.naver);
  const [stk, idx] = await Promise.all([
    rptNaverQuotes('stock', stocks).catch(() => []),
    rptNaverQuotes('index', ['KPI200']).catch(() => []),
  ]);
  /* v4.12.69 · P1-3 — 24H 해외가 등락 기준 = '직전 거래일 KRX 종가'.
     · 정규장(거래일 09:00~15:30) 중에는 a.p=현재가, a.c=전일 대비 → 기준가 = a.p − a.c (전일 종가).
     · 장 마감 후·장전·주말·휴장일에는 a.p 자체가 직전 거래일 종가(장전이면 전일 종가) → 기준가 = a.p.
       (예전엔 휴장일에도 a.p−a.c 를 써서 12/23 종가(삼성 180,800)로 계산 → 부호가 반대로 나왔다) */
  const regOpen = krRegularOpenNow();
  const closeDate = krLastCloseYmd();
  for (const a of stk.concat(idx)) if (a && a.code && a.p > 0) {
    const pv = regOpen ? (a.p - num(a.c)) : a.p;
    out[a.code] = { p: pv > 0 ? pv : a.p, cur: a.p, date: closeDate, at: Date.now() };
  }
  try {
    const j = await krOvFetchJSON('https://query1.finance.yahoo.com/v8/finance/chart/EWY?range=1d&interval=1d&includePrePost=false', 9000);
    const meta = j && j.chart && j.chart.result && j.chart.result[0] && j.chart.result[0].meta;
    const prev = num(meta && (meta.chartPreviousClose !== undefined ? meta.chartPreviousClose : meta.previousClose));
    if (prev > 0) out.EWY = { p: prev, at: Date.now(), unit: 'USD' };
  } catch (_) {}
  return out;
}
function krOvAccept(def, usd, fx, closes) {
  if (!def) return true;
  const c = closes[def.naver || def.code];
  if (!c || !(c.p > 0)) return true;                      /* 비교 기준이 없으면 그대로 쓴다 */
  /* 지수(KR200)는 '포인트', ETF(EWY)는 '달러' — 환율을 곱하지 않고 그대로 비교한다 */
  const usdUnit = def.unit === 'pt' || c.unit === 'USD';
  const ratio = usdUnit ? usd / c.p : (usd * fx) / c.p;
  if (!(ratio > 0)) return false;
  /* 계약 단위(1/1000)·상장 착오를 거른다 — 정상은 종가 대비 0.55~1.8배 */
  return ratio > (usdUnit ? 0.8 : 0.55) && ratio < (usdUnit ? 1.25 : 1.8);
}
async function krOverseasRef() {
  const now = Date.now();
  /* Hyperliquid 가 가끔 한 번에 막힌다 — 한 번 더 시도 */
  const hlTry = async () => {
    try { return await krOvHyperliquid(); } catch (_) {}
    await new Promise((r) => setTimeout(r, 220));
    try { return await krOvHyperliquid(); } catch (_) { return null; }
  };
  const [hlR, fxR, closeR] = await Promise.all([
    hlTry(),
    krOvFx().catch(() => null),
    krOvCloses().catch(() => ({})),
  ]);
  if (!hlR) throw new Error('Hyperliquid 시세 없음');
  const fx = fxR && fxR.value > 0 ? fxR.value : 0;
  const closes = closeR || {};
  const items = [];
  const missing = [];
  /* 직전 종가의 단위 표기 — 국내 주식 원화↔USD, 해외는 각 unit 그대로 */
  const prevUnitOf = (def) => (def.unit === 'pt' ? 'PT' : def.unit === 'usd' ? 'USD' : def.unit === 'fx' ? 'FX' : 'KRW');
  const rnd = (v, d) => { const m = Math.pow(10, d == null ? 2 : d); return Math.round(v * m) / m; };
  for (const def of KR_OV) {
    const hit = hlR.get(def.hl);
    if (!hit || !(hit.usd > 0)) { missing.push(def.code); continue; }
    if (!krOvAccept(def, hit.usd, fx, closes)) { missing.push(def.code); continue; }
    const usd = hit.usd;
    const group = def.group || 'kr';
    const unit = def.unit || (def.kind === 'index' ? 'pt' : 'krw');
    const digits = Number.isFinite(def.digits) ? def.digits : (unit === 'fx' ? 4 : unit === 'krw' ? 0 : 2);
    const isPt = unit === 'pt';
    const isKr = group === 'kr';
    const c = closes[def.naver || def.code];
    const krw = (isKr && !isPt && fx > 0) ? Math.round(usd * fx) : null;
    const level = isPt ? rnd(usd, 2) : null;
    let basis = '24h';                      /* 'close'(국내 종가) · '24h'(Hyperliquid 24시간 전 대비) */
    let prevClose = null, prevCloseUnit = '', pctVsClose = null;
    if (isKr && c && c.p > 0) {
      /* 국내 종목 — 국내 전일 종가(네이버) 또는 EWY 야후 전일 종가 대비 */
      basis = 'close';
      prevClose = c.p;
      prevCloseUnit = isPt ? 'PT' : (c.unit === 'USD' ? 'USD' : 'KRW');
      const nowK = (isPt || c.unit === 'USD') ? usd : (krw || usd * fx);
      if (nowK > 0) {
        pctVsClose = (nowK / prevClose - 1) * 100;
        if (Math.abs(pctVsClose) > 40) pctVsClose = null;   /* 기준 불일치(단위·상장 오류) 방어 */
      }
    } else if (hit.prev > 0) {
      /* 해외 종목(지수·원자재·미국 주식·환율) — Hyperliquid 24시간 전 가격(prevDayPx) 대비 */
      basis = '24h';
      prevClose = hit.prev;
      prevCloseUnit = prevUnitOf(def);
      if (Number.isFinite(hit.pct)) pctVsClose = hit.pct;
    } else if (Number.isFinite(hit.pct)) {
      basis = '24h';
      pctVsClose = hit.pct;
    }
    if (pctVsClose != null && Math.abs(pctVsClose) > 60) pctVsClose = null;   /* 기준 불일치 방어 */
    const price = isKr ? (isPt ? level : krw) : rnd(usd, digits);
    items.push({
      code: def.code, name: def.name, nameEn: def.nameEn || def.name, kind: def.kind, sym: def.hl,
      group, unit, digits,
      price,
      usdPrice: rnd(usd, 4),
      level,
      krwPrice: krw,
      pct24h: Number.isFinite(hit.pct) ? Math.round(hit.pct * 100) / 100 : null,
      exchange: hit.src, src: hit.src,
      prevClose: prevClose > 0 ? rnd(prevClose, unit === 'krw' ? 2 : 4) : null,
      prevCloseUnit: prevClose > 0 ? prevCloseUnit : '',
      pctVsClose: pctVsClose == null ? null : Math.round(pctVsClose * 100) / 100,
      basis,
      closeDate: (c && c.date) ? c.date : null,   /* v4.12.69 · 기준 KRX 종가 날짜(YYYYMMDD) — 화면 'KRX 종가 12/24' 표기용 */
      ts: hit.ts || now,
    });
  }
  const p = kstParts();
  const wd = p.date.getUTCDay();
  const mins = p.date.getUTCHours() * 60 + p.date.getUTCMinutes();
  const weekend = wd === 0 || wd === 6;
  const krOpen = !weekend && mins >= 9 * 60 && mins < 15 * 60 + 30;
  return {
    ok: items.length > 0 && fx > 0, v: '4.12.92', ts: now,
    usdkrw: fx > 0 ? { value: Math.round(fx * 100) / 100, src: fxR.src, ts: fxR.ts } : null,
    weekend, krOpen, krCloseDate: krLastCloseYmd(),
    phase: weekend ? '주말' : (isKrHolYmd(p.ymd) ? '휴장' : (krOpen ? '정규장' : '장 마감')),
    items, missing,
    sources: items.reduce((m, it) => { const k = it.exchange || 'unknown'; m[k] = (m[k] || 0) + 1; return m; }, {}),
    groups: ['kr', 'idx', 'cmd', 'us', 'fx'],
    note: 'Hyperliquid 24시간 무기한 선물 시세 기준 추정가입니다. 국내 종목은 국내 전일 종가 대비, 해외 종목(지수·원자재·미국 주식·환율)은 Hyperliquid 24시간 전(prevDayPx) 대비 등락률입니다. 대표 코인(BTC·ETH·SOL·XRP)은 업비트 원화 기준입니다. KRX 공식 시세가 아닙니다.',
  };
}
/* Edge Cache 10초 + 인메모리, 실패 시 직전 성공본 */
async function krOverseasRefCached() {
  const fresh = await edgeGetJson(KR_OV_KEY, 10000);
  if (fresh) return fresh;
  let d = null;
  try { d = await krOverseasRef(); } catch (e) { d = null; }
  if (d && d.ok) { await edgePutJson(KR_OV_KEY, d, 60); return d; }
  const old = await edgeGetJsonAny(KR_OV_KEY);
  if (old && old.ok) return Object.assign({}, old, { stale: true, ts: Date.now(), note: (old.note || '') + ' (직전 값을 보여줍니다)' });
  return d || { ok: false, items: [], usdkrw: null, error: 'overseas ref unavailable' };
}

/* ═════════ v4.12.92 · 🌙 24시간 해외가 캔들 (GET /kr/overseas-candles) ═════════
   · Hyperliquid candleSnapshot(api.hyperliquid.xyz/info · coin 'xyz:…') 단일 소스.
   · 국내(kr)는 원화 환산(× usdkrw · KR200 은 포인트 그대로 — HL KR200 이 이미 포인트), 해외(idx·cmd·us·fx)는 거래소 가격 그대로(pt·usd·fx)
   · tf = 1m | 3m | 5m | 15m | 30m | 1H | 2H | 4H | 6H | 8H | 1D | 1W | 1M  (60m·240m·D 같은 별칭도 받는다)
   · 6H 는 Hyperliquid 에 없어 2H 3개를 합친다(agg:3) · 8H 는 HL 네이티브
   · KV 쓰기 0 · Edge Cache 10초 + 인메모리 · 실패 시 직전 성공본. */
const KR_OV_TF = {
  '1m':  { iv: '1m',  ms: 60000,     want: 900 },
  '3m':  { iv: '3m',  ms: 180000,    want: 900 },
  '5m':  { iv: '5m',  ms: 300000,    want: 900 },
  '15m': { iv: '15m', ms: 900000,    want: 900 },
  '30m': { iv: '30m', ms: 1800000,   want: 900 },
  '1H':  { iv: '1h',  ms: 3600000,   want: 900 },
  '2H':  { iv: '2h',  ms: 7200000,   want: 900 },
  '4H':  { iv: '4h',  ms: 14400000,  want: 900 },
  '6H':  { iv: '2h',  ms: 21600000,  want: 900, agg: 3 },
  '8H':  { iv: '8h',  ms: 28800000,  want: 900 },
  '1D':  { iv: '1d',  ms: 86400000,  want: 900 },
  '1W':  { iv: '1w',  ms: 604800000, want: 520 },
  '1M':  { iv: '1M',  ms: 2592000000, want: 120 },
};
const KR_OV_TF_ALIAS = {
  '1m': '1m', '1': '1m', '3m': '3m', '3': '3m', '5m': '5m', '5': '5m', '15m': '15m', '15': '15m',
  '30m': '30m', '30': '30m',
  '1h': '1H', '60m': '1H', '60': '1H', '2h': '2H', '120m': '2H', '120': '2H',
  '4h': '4H', '240m': '4H', '240': '4H', '6h': '6H', '360m': '6H', '360': '6H',
  '8h': '8H', '480m': '8H', '480': '8H',
  '1d': '1D', 'd': '1D', 'day': '1D', '24h': '1D',
  '1w': '1W', 'w': '1W', 'week': '1W', '1mo': '1M', '1month': '1M', 'mo': '1M', 'm': '1M', 'month': '1M',
};
const KR_OVC_PREFIX = 'kr_ovc_v4:';
const krOvcKey = (code, tf) => KR_OVC_PREFIX + code + ':' + tf;

function krOvMkCandle(t, o, h, l, c, v) {
  const n = [t, o, h, l, c].map(num);
  if (!(n[0] > 0) || !(n[1] > 0) || !(n[2] > 0) || !(n[3] > 0) || !(n[4] > 0)) return null;
  return { t: n[0], o: n[1], h: n[2], l: n[3], c: n[4], v: num(v) };
}
function krOvCleanCandles(arr) {
  const out = [];
  for (const x of arr || []) if (x) out.push(x);
  out.sort((a, b) => a.t - b.t);
  const ded = [];
  for (const x of out) {
    if (ded.length && ded[ded.length - 1].t === x.t) ded[ded.length - 1] = x;
    else ded.push(x);
  }
  return ded;
}
/* Hyperliquid candleSnapshot — [{t(ms), T, s, i, o, h, l, c, v, n}] (오래된 순) */
async function krOvHlCandles(coin, tfk) {
  const c = KR_OV_TF[tfk];
  const now = Date.now();
  const want = Math.min(4900, Math.round(c.want * (c.agg || 1)));
  const baseMs = c.ms / (c.agg || 1);   /* 실제 요청 간격(6H 는 2h 로 요청 → 6H 900봉 = 2h 2700봉) */
  const startTime = now - want * baseMs - baseMs;
  const j = await krOvPostJSON(KR_OV_HL_URL, { type: 'candleSnapshot', req: { coin, interval: c.iv, startTime, endTime: now } }, 9000);
  const arr = Array.isArray(j) ? j : [];
  const out = krOvCleanCandles(arr.map((x) => krOvMkCandle(num(x.t), x.o, x.h, x.l, x.c, num(x.v))));
  if (out.length < 2) throw new Error('Hyperliquid 캔들 없음');
  return out;
}
function krOvCodeOf(q) {
  const s = String(q || '').trim().toUpperCase().replace(/^KR_/, '');
  if (!s) return null;
  return KR_OV.find((x) => x.code.toUpperCase() === s || x.hl.toUpperCase() === s || String(x.naver || '').toUpperCase() === s) || null;
}
function krOvTimeout(p, ms) {
  return Promise.race([
    p.then((v) => ({ v }), (e) => ({ e: String((e && e.message) || e) })),
    new Promise((res) => setTimeout(() => res({ t: true }), ms)),
  ]);
}
/* 거래소 공용 API 는 Cloudflare 공유 IP 때문에 429(요청 과다)·지연이 잦다 —
   같은 요청을 시도 목록으로 차례로 다시 보낸다 */
const krOvSleep = (ms) => new Promise((res) => setTimeout(res, ms));
async function krOvRetry(fns, gaps) {
  let lastErr = null;
  for (let i = 0; i < fns.length; i++) {
    if (i > 0) await krOvSleep((gaps && gaps[Math.min(i - 1, gaps.length - 1)]) || 300);
    const r = await krOvTimeout(Promise.resolve().then(fns[i]), 4500);
    if (r.v) return r.v;
    lastErr = new Error(r.t ? 'timeout' : (r.e || 'fail'));
  }
  throw (lastErr || new Error('fail'));
}
/* v4.12.85b · 별칭 조회 — 정식 키('1M'=월봉)를 먼저 본다. 소문자로 바꿔 별칭을 찾으면 '1M'→'1m'(1분)과 충돌한다 */
function krOvTfk(tfq) {
  const s = String(tfq || '15m').trim();
  if (KR_OV_TF[s]) return s;
  return KR_OV_TF_ALIAS[s.toLowerCase()];
}
async function krOverseasCandles(idq, tfq) {
  const def = krOvCodeOf(idq);
  if (!def) return { ok: false, error: 'unknown id', message: 'id 는 /kr/overseas-ref 의 종목 코드(005930·KR200·NAS100·XAU·NVDA 등) 중 하나여야 해요', status: 400 };
  const tfk = krOvTfk(tfq);
  if (!tfk) return { ok: false, error: 'unknown tf', message: 'tf 는 1m·3m·5m·15m·30m·1H·2H·4H·6H·8H·12H·1D·3D·1W·1M 중 하나여야 해요', status: 400 };
  const tf = KR_OV_TF[tfk];
  /* v4.9.9 · 확장 공용 매핑 — group·unit·digits 로 국내(원화 환산) / 해외(포인트·달러·환율 그대로)를 가른다 */
  const group = def.group || 'kr';
  const unitL = def.unit || (def.kind === 'index' ? 'pt' : 'krw');
  const digits = Number.isFinite(def.digits) ? def.digits : (unitL === 'fx' ? 4 : unitL === 'krw' ? 0 : 2);
  const isKr = group === 'kr';
  const isPt = unitL === 'pt';
  const coin = 'xyz:' + def.hl;
  const pFx = krOvFx().catch(() => null);                    /* 환율은 캔들 조회와 동시에 받는다 */
  const trace = [];
  let raw = null;
  try {
    raw = await krOvRetry([
      () => krOvHlCandles(coin, tfk),
      () => krOvHlCandles(coin, tfk),
      () => krOvHlCandles(coin, tfk),   /* v4.12.92 · Cloudflare 공유 IP 429 대비 3차 시도 */
    ], [300, 800]);
    trace.push('Hyperliquid ok');
  } catch (e) { trace.push('Hyperliquid ' + String((e && e.message) || e)); raw = null; }
  const fxR = await pFx;
  if (!raw) return { ok: false, error: 'overseas candles unavailable', message: '해외 캔들을 불러오지 못했어요 (Hyperliquid 요청 과다)', trace };
  const fx = fxR && fxR.value > 0 ? fxR.value : 0;
  if (isKr && !(fx > 0)) return { ok: false, error: 'fx unavailable', message: '원/달러 환율을 불러오지 못했어요', trace };
  /* v4.12.92 · 6H(360분) — Hyperliquid 에 6h 가 없어 2H 세 개를 합친다(agg:3) */
  if (tf.agg && tf.agg > 1) {
    const step = tf.ms, mm = new Map();
    for (const c of raw) {
      const b = Math.floor(c.t / step) * step, gg = mm.get(b);
      if (!gg) mm.set(b, { t: b, o: c.o, h: c.h, l: c.l, c: c.c, v: c.v || 0 });
      else { gg.h = Math.max(gg.h, c.h); gg.l = Math.min(gg.l, c.l); gg.c = c.c; gg.v = (gg.v || 0) + (c.v || 0); }
    }
    raw = Array.from(mm.values()).sort((a, b) => a.t - b.t);
  }
  /* 국내: 주식·ETF 는 × usdkrw(원), KR200 은 포인트 그대로(HL KR200 이 이미 포인트).
     해외(지수·원자재·미국 주식·환율): 거래소 가격을 그대로(pt/usd/fx) 쓴다 — 환율을 곱하지 않는다 */
  const mul = isKr ? (isPt ? 1 : fx) : 1;
  const rnd = isKr
    ? (v) => (isPt ? Math.round(v * 100) / 100 : Math.round(v))
    : (v) => { const m = Math.pow(10, digits); return Math.round(v * m) / m; };
  const candles = raw.map((c) => ({
    t: c.t, o: rnd(c.o * mul), h: rnd(c.h * mul), l: rnd(c.l * mul), c: rnd(c.c * mul), v: c.v,
  }));
  const lastRaw = raw[raw.length - 1], last = candles[candles.length - 1];
  const usdLast = Math.round(lastRaw.c * 10000) / 10000;
  /* 직전 종가 — /kr/overseas-ref 와 같은 기준(국내는 네이버 국내 종가·EWY 는 야후 전일 종가,
     해외는 Hyperliquid 24시간 전 가격) */
  let ref = null;
  try {
    const oldRef = await edgeGetJsonAny(KR_OV_KEY);
    if (oldRef && Array.isArray(oldRef.items)) ref = oldRef.items.find((x) => x.code === def.code) || null;
  } catch (_) {}
  let prevClose = ref ? num(ref.prevClose) : 0;
  let prevCloseUnit = ref ? String(ref.prevCloseUnit || '') : '';
  if (!(prevClose > 0) && isKr) {
    const cl = await krOvCloses().catch(() => ({}));
    const c = cl[def.naver || def.code];
    if (c && c.p > 0) { prevClose = c.p; prevCloseUnit = isPt ? 'PT' : (c.unit === 'USD' ? 'USD' : 'KRW'); }
  }
  /* 차트 눈금과 같은 단위의 직전 종가 — 국내는 원화(또는 포인트)로 맞추고, 해외는 그대로 */
  let prevChart = null;
  if (prevClose > 0) {
    if (isKr) {
      if (isPt) prevChart = prevCloseUnit === 'PT' ? prevClose : (prevClose * fx);
      else if (prevCloseUnit === 'USD') prevChart = prevClose * fx;
      else prevChart = prevClose;
      prevChart = isPt ? Math.round(prevChart * 100) / 100 : Math.round(prevChart);
    } else {
      const m = Math.pow(10, digits);
      prevChart = Math.round(prevClose * m) / m;
    }
  }
  let pctVsClose = (prevChart > 0 && last && last.c > 0) ? (last.c / prevChart - 1) * 100 : null;
  if (pctVsClose != null && Math.abs(pctVsClose) > (isKr ? 40 : 60)) pctVsClose = null;
  /* 24시간 변동 — 봉 시계열에서 약 24시간 전 봉의 종가와 비교(같은 소스·같은 계산) */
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
  const p = kstParts();
  const wd = p.date.getUTCDay();
  const weekend = wd === 0 || wd === 6;
  return {
    ok: true, v: '4.12.92', ts: Date.now(),
    code: def.code, name: def.name, nameEn: def.nameEn || def.name, sym: def.hl, kind: def.kind, naver: def.naver || '',
    group, digits,
    unit: isKr ? (isPt ? 'PT' : 'KRW') : (unitL === 'pt' ? 'PT' : unitL === 'fx' ? 'FX' : 'USD'),
    exchange: 'Hyperliquid', tf: tfk, bar: tf.iv,
    usdkrw: fx > 0 ? { value: Math.round(fx * 100) / 100, src: fxR.src, ts: fxR.ts } : null,
    candles, count: candles.length,
    last: { t: last.t, o: last.o, h: last.h, l: last.l, c: last.c, v: last.v },
    lastUsd: (unitL === 'krw' || unitL === 'usd') ? usdLast : null,
    prevClose: prevClose > 0 ? Math.round(prevClose * 100) / 100 : null,
    prevCloseUnit: prevClose > 0 ? prevCloseUnit : '',
    prevChart,
    pctVsClose: pctVsClose == null ? null : Math.round(pctVsClose * 100) / 100,
    pct24h,
    weekend, phase: weekend ? '주말' : '장외', trace,
    note: isKr
      ? 'Hyperliquid 24시간 무기한 선물 캔들을 원/달러 환율로 환산한 추정가입니다. KRX 공식 시세가 아닙니다.'
      : 'Hyperliquid 24시간 무기한 선물 캔들 그대로의 ' + (unitL === 'pt' ? '포인트' : unitL === 'fx' ? '환율' : '달러') + ' 시세입니다. KRX 공식 시세가 아닙니다.',
  };
}
/* Edge Cache 10초 + 인메모리, 실패 시 직전 성공본 — KV 쓰기 0 */
async function krOverseasCandlesCached(idq, tfq) {
  const def = krOvCodeOf(idq);
  const tfk = krOvTfk(tfq);
  if (!def || !tfk) return krOverseasCandles(idq, tfq);
  const key = krOvcKey(def.code, tfk);
  const fresh = await edgeGetJson(key, 10000);
  if (fresh && fresh.ok) return fresh;
  let d = null;
  try { d = await krOverseasCandles(def.code, tfk); } catch (e) { d = null; }
  if (d && d.ok) { await edgePutJson(key, d, 300); return d; }
  const old = await edgeGetJsonAny(key);
  if (old && old.ok) return Object.assign({}, old, { stale: true, note: (old.note || '') + ' (직전 값을 보여줍니다)' });
  return d || { ok: false, error: 'overseas candles unavailable' };
}
/* ── v4.8.16 · 선물 장중 실시간 꺾은선 — KV 5분 누적(fut_intraday_v1:{YYYYMMDD}, TTL 7일) ── */
const FUT_INTRA_PREFIX = 'fut_intra_v2:';
const FUT_INTRA_TTL = 7 * 86400;
const FUT_INTRA_MAX = 100;
function futIntraWindow(p) {
  const dow = p.date.getUTCDay();
  if (dow === 0 || dow === 6) return false;
  const mins = p.date.getUTCHours() * 60 + p.date.getUTCMinutes();
  return mins >= 8 * 60 + 45 && mins <= 15 * 60 + 45;   /* 평일 08:45~15:45 KST */
}
/* v4.8.22 · 선물 장 마감 확정 구간 — 평일 15:45~17:30 KST (15:45 최종 확정점 갱신) */
function futFinalWindow(p) {
  const dow = p.date.getUTCDay();
  if (dow === 0 || dow === 6) return false;
  const mins = p.date.getUTCHours() * 60 + p.date.getUTCMinutes();
  return mins > 15 * 60 + 45 && mins <= 17 * 60 + 30;
}
/* v4.8.31b · KV 다이어트 — 장중 5분 꺾은선은 Edge Cache + 메모리(fut_intra_v2:{YYYYMMDD}) 에만 누적 */
/* v1.9.22 · 선물 장중 수급이 개장 직후 네이버에서 전부 0으로 오면 점으로 남기지 않는다 */
function futPtZero(x) {
  const a = num(x && x.p), b = num(x && x.f), c = num(x && x.o);
  return !((isFinite(a) && a !== 0) || (isFinite(b) && b !== 0) || (isFinite(c) && c !== 0));
}
async function futIntradayState(env, ymd) {
  let st = null;
  try { st = await edgeGetJsonAny(FUT_INTRA_PREFIX + ymd); } catch (_) {}
  if (st && Array.isArray(st.pts)) { st.pts = st.pts.filter((x) => !futPtZero(x)); return st; }
  return { date: ymd, pts: [], at: 0 };
}
/* 장중일 때만 오늘 점을 누적 — 5분 버킷 단위, 같은 버킷은 값이 바뀔 때만 교체.
   v4.8.22 · 장 마감 확정 구간(평일 15:45~17:30)에는 15:45 최종 확정점을 갱신하고, 그 밖에는 그대로 유지 */
async function futIntradayUpdate(env, nv) {
  const p = kstParts();
  const today = p.ymd;
  const st = await futIntradayState(env, today);
  if (!nv || nv.d !== today) return st;
  if (futPtZero(nv)) return st;          /* v1.9.22 · 전부 0값(개장 직후 미수집)은 누적하지 않는다 */
  const mins = p.date.getUTCHours() * 60 + p.date.getUTCMinutes();
  if (futIntraWindow(p)) {
    const b = Math.floor(mins / 5) * 5;
    const t = pad2(Math.floor(b / 60)) + ':' + pad2(b % 60);
    const pt = { t, p: nv.p, f: nv.f, o: nv.o };
    const last = st.pts[st.pts.length - 1];
    let changed = false;
    if (!last) { st.pts.push(pt); changed = true; }
    else if (last.t === t) {
      /* 같은 5분 버킷 안에서는 값이 바뀌어도 55초에 한 번만 교체 — KV 쓰기 한도 보호 */
      if ((last.p !== pt.p || last.f !== pt.f || last.o !== pt.o) && Date.now() - num(st.at) > 55000) { st.pts[st.pts.length - 1] = pt; changed = true; }
    } else if (String(last.t) < t) { st.pts.push(pt); changed = true; }
    if (st.pts.length > FUT_INTRA_MAX) { st.pts = st.pts.slice(-FUT_INTRA_MAX); changed = true; }
    if (changed) {
      st.date = today; st.at = Date.now();
      try { await edgePutJson(FUT_INTRA_PREFIX + today, st, FUT_INTRA_TTL); } catch (_) {}
    }
    return st;
  }
  if (futFinalWindow(p)) {
    /* v4.8.22 · 15:45 동시호가·장후 최종 확정치 — 15:45 점(t '15:45')을 최종 값으로 갱신.
       이미 있는 점과 같으면 쓰지 않고, 바뀐 경우에도 60초에 한 번만 KV 쓰기(무료 쓰기 한도 보호) */
    const kept = st.pts.filter((x) => /^\d{2}:\d{2}$/.test(String(x.t)) && String(x.t) <= '15:45');
    const trimmed = kept.length !== st.pts.length;
    st.pts = kept;
    const pt = { t: '15:45', p: nv.p, f: nv.f, o: nv.o };
    const last = st.pts[st.pts.length - 1];
    const same = !!(last && last.t === '15:45' && last.p === pt.p && last.f === pt.f && last.o === pt.o);
    if (!same && (trimmed || Date.now() - num(st.finAt) > 60000)) {
      if (last && last.t === '15:45') st.pts[st.pts.length - 1] = pt; else st.pts.push(pt);
      st.date = today; st.at = Date.now(); st.finAt = Date.now();
      try { await edgePutJson(FUT_INTRA_PREFIX + today, st, FUT_INTRA_TTL); } catch (_) {}
    }
  }
  return st;
}

/* ═════════ v4.8.23 · 🌙 선물 야간(18:00~06:00) 미결제(ΔOI) 수급 추적 ═════════
   KRX 야간선물은 개인·외인·기관 투자자별 매매동향이 비공개 → 5분마다 가격·미결제약정(OI)·누적거래량을
   KV(fut_night_v1:{거래일})에 누적하고, 직전 점 대비 ΔP·ΔOI 로 4국면을 자동 판정한다.
   · 세션 거래일 = 18:00 가 시작된 날 (새벽 00:00~06:00 은 전일 18:00 세션의 연속. 월요일 새벽·주말은 휴장)
   · 4국면: long_in(신규 매수(롱) 유입) / short_cover(숏커버링 반등) / short_in(신규 매도(숏) 유입) / long_exit(기존 롱 청산) */
const FUT_NIGHT_PREFIX = 'fut_night_v2:';
const FUT_NIGHT_TTL = 14 * 86400;
const FUT_NIGHT_MAX = 160;             // 5분 × 12시간 = 144점 (+여유)
const FUT_NIGHT_OPEN_MIN = 18 * 60;    // 1080 = 18:00
const FUT_NIGHT_CLOSE_MIN = 6 * 60;    // 360 = 06:00
function futNightDow(ymd) { return new Date(Date.UTC(+ymd.slice(0, 4), +ymd.slice(4, 6) - 1, +ymd.slice(6, 8))).getUTCDay(); }
/* 야간장 창 — 평일 18:00~24:00(오늘 세션) · 화~토 00:00~06:00(어제 세션) */
function futNightWindow(p) {
  const dow = p.date.getUTCDay(), mins = p.mins;
  /* v4.12.69 · 휴장일 — 그날 저녁 야간장은 열지 않는다. 새벽(00:00~06:00)은 전일(거래일) 저녁 세션의 연속 */
  if (isKrHolYmd(p.ymd)) {
    if (dow >= 2 && dow <= 6 && mins < FUT_NIGHT_CLOSE_MIN && krTradeDay(shiftYmd(p.ymd, -1))) return { on: true, date: shiftYmd(p.ymd, -1), mins: 1440 + mins };
    return { on: false, date: '', mins: 0 };
  }
  if (dow >= 1 && dow <= 5 && mins >= FUT_NIGHT_OPEN_MIN) return { on: true, date: p.ymd, mins };
  if (dow >= 2 && dow <= 6 && mins < FUT_NIGHT_CLOSE_MIN) return { on: true, date: shiftYmd(p.ymd, -1), mins: 1440 + mins };
  return { on: false, date: '', mins: 0 };
}
/* 지금 보여줄 야간 세션 날짜 — 야간장 밖이면 직전 평일 저녁 세션(주말·월요일 새벽은 금요일 저녁) */
function futNightSessionOf(p) {
  const dow = p.date.getUTCDay(), mins = p.mins;
  if (krTradeDay(p.ymd) && mins >= FUT_NIGHT_OPEN_MIN) return p.ymd;
  if (dow >= 2 && dow <= 6 && mins < FUT_NIGHT_CLOSE_MIN && krTradeDay(shiftYmd(p.ymd, -1))) return shiftYmd(p.ymd, -1);
  let back = 1, d = shiftYmd(p.ymd, -back);
  while ((!krTradeDay(d)) && back < 12) { back++; d = shiftYmd(p.ymd, -back); }
  return d;
}
/* 지금 보여줄 주간(정규장) 세션 날짜 — 개장 전·주말이면 직전 평일 */
function futDaySessionOf(p) {
  const dow = p.date.getUTCDay(), mins = p.mins;
  if (krTradeDay(p.ymd) && mins >= 8 * 60 + 45) return p.ymd;
  let back = 1, d = shiftYmd(p.ymd, -back);
  while ((!krTradeDay(d)) && back < 12) { back++; d = shiftYmd(p.ymd, -back); }
  return d;
}
function ymdDash(ymd) { return ymd.slice(0, 4) + '-' + ymd.slice(4, 6) + '-' + ymd.slice(6, 8); }
/* ═══════════════════════════════════════════════════════════════
   v4.9.9g · 선물 '마지막 거래 세션' 판정 + 야간장 마감가 + 스파크라인
   ─ 사용자 지적: "야간장이 마지막이었으니 야간장 마감으로 값을 해야지"
   · day_live    평일 08:45~15:45                   — 주간 정규장 진행
   · night_live  월~금 18:00~24:00 · 화~토 00:00~06:00 — 야간장 진행
   · day_close   평일 15:45~18:00                   — 방금 끝난 주간장 마감이 마지막 거래
   · night_close 평일 06:00~08:45 · 토(06:00~) · 일  — 야간장 마감이 마지막 거래
   ═══════════════════════════════════════════════════════════════ */
function futSessionState(p) {
  const q = p || kstParts();
  const dow = q.date.getUTCDay(), mins = q.mins;
  /* v4.12.69 · 휴장일에는 주간 정규장이 없다 — 새벽(00:00~06:00)은 전일 거래일 야간장 연속(night_live), 그 밖은 직전 야간장 마감(night_close) */
  if (isKrHolYmd(q.ymd)) {
    if (dow >= 2 && dow <= 6 && mins < FUT_NIGHT_CLOSE_MIN && krTradeDay(shiftYmd(q.ymd, -1))) return 'night_live';
    return 'night_close';
  }
  if (dow >= 1 && dow <= 5 && mins >= 525 && mins < 945) return 'day_live';
  if ((dow >= 1 && dow <= 5 && mins >= 1080) || (dow >= 2 && dow <= 6 && mins < 360)) return 'night_live';
  if (dow >= 1 && dow <= 5 && mins >= 945 && mins < 1080) return 'day_close';
  return 'night_close';
}
const FUT_SPARK_PREFIX = 'fut_spark_v2:';   // 세션 5분봉 + 스파크 (Edge Cache · KV 쓰기 0)
const FUT_DAYQ_PREFIX = 'fut_dayq_v1:';     // 주간장 마감 시세(야간장 마감가의 등락 기준)
function futSparkDown(vals, n) {
  if (!vals || vals.length <= n) return (vals || []).slice();
  const out = [];
  const step = (vals.length - 1) / (n - 1);
  for (let i = 0; i < n; i++) out.push(vals[Math.round(i * step)]);
  return out;
}
/* 야간장(CM) 5분봉을 '세션 날짜(sd)' 기준 커서로 직접 받는다 — 주말·월요일 새벽에도 직전 야간 세션을 찾는다 */
async function futNightBarsOf(env, code, sd, p0) {
  const all = [];
  const pp = p0 || kstParts();
  const hhmm = (x) => pad2(Math.floor(x / 60)) + pad2(x % 60) + '00';
  /* 진행 중인 야간장이면 지금 커서부터, 끝난 세션이면 세션 끝(다음 날 06:00=30:00)부터 거꾸로 */
  let date = sd, hour = '300000';
  if (sd === pp.ymd && pp.mins >= 1080) hour = hhmm(pp.mins);
  else if (sd === shiftYmd(pp.ymd, -1) && pp.mins < 360) hour = hhmm(1440 + pp.mins);
  let failed = false;
  for (let i = 0; i < 3; i++) {
    let r = null;
    for (let a = 0; a < 2; a++) {
      if (a) await new Promise((res) => setTimeout(res, 250));
      r = await kisGet(env, '/uapi/domestic-futureoption/v1/quotations/inquire-time-fuopchartprice', {
        FID_COND_MRKT_DIV_CODE: 'CM', FID_INPUT_ISCD: code,
        FID_HOUR_CLS_CODE: '300', FID_PW_DATA_INCU_YN: 'Y', FID_FAKE_TICK_INCU_YN: 'N',
        FID_INPUT_DATE_1: date, FID_INPUT_HOUR_1: hour,
      }, 'FHKIF03020200', 12000);
      if (r.status === 200 && r.json) break;
    }
    if (!r || r.status !== 200 || !r.json) { failed = true; break; }
    const bars = mapMinuteBars(r.json.output2).filter(nightBarOnly);
    if (!bars.length) break;
    all.unshift(...bars);
    const nx = cmPrevCursor(bars[0].t, 300);
    if (!nx) break;
    date = nx.date; hour = nx.hour;
    if (nx.mins < 18 * 60) break;
    await new Promise((res) => setTimeout(res, 80));
  }
  const lo = ymdDash(sd) + ' 18:00', hi = ymdDash(shiftYmd(sd, 1)) + ' 06:05';
  const seen = new Set();
  const out = all.filter((b) => (seen.has(b.t) ? false : (seen.add(b.t), true))).filter((b) => b.t >= lo && b.t <= hi);
  out.incomplete = failed;
  return out;
}
/* 세션 5분봉 집계 — mode 'CM'(야간) | 'F'(지수 주간) | 'CF'(국채·통화 주간) · sd = 거래일 ymd */
async function futSessBars(env, key, code, mode, sd, live) {
  const ck = FUT_SPARK_PREFIX + key + ':' + mode + ':' + sd + (live ? ':live' : ':closed');
  const neg = gmemGet('futneg:' + ck, 15000);            /* 실패 직후 15초 재시도 금지(KIS 호출 보호) */
  if (neg) return neg;
  const short = gmemGet('futneg:' + ck + ':short', 20000); /* 부분 수신 데이터는 20초만 보여주고 다시 받는다 */
  if (short) return short;
  try {
    const hit = await edgeGetJson(ck, live ? 45000 : 600000);
    if (hit && hit.ok && Array.isArray(hit.spark) && hit.spark.length >= 2) return hit;
  } catch (_) {}
  const isN = mode === 'CM';
  let bars = [], incomplete = false;
  if (isN) {
    try {
      const nb = await futNightBarsOf(env, code, sd, kstParts());
      bars = nb; incomplete = !!nb.incomplete;
    } catch (_) { bars = []; incomplete = true; }
  } else {
    const lo = ymdDash(sd) + ' 08:45', hi = ymdDash(sd) + ' 15:45';
    let m = null;
    for (let a = 0; a < 2; a++) {
      if (a) await new Promise((res) => setTimeout(res, 300));
      try { m = await minuteChart(env, code, mode, 300, 1); } catch (_) { m = null; }
      if (m && (m.bars || []).length) break;
    }
    bars = ((m && m.bars) || []).filter((b) => b.t >= lo && b.t <= hi);
  }
  /* 끝난 세션인데 페이지가 덜 받아졌으면(통신 실패·야간 페이지 일부만 수신) 한 번 더 시도한다 — 부분 데이터를 10분 캐시하지 않는다 */
  const completeOf = (bs, bad) => isN ? (!bad && bs.length >= 100) : (!bad && bs.length >= 2);
  if (!live && !completeOf(bars, incomplete)) {
    await new Promise((res) => setTimeout(res, 250));
    if (isN) {
      try { const nb = await futNightBarsOf(env, code, sd, kstParts()); bars = nb; incomplete = !!nb.incomplete; } catch (_) { incomplete = true; }
    } else {
      try {
        const m2 = await minuteChart(env, code, mode, 300, 1);
        const b2 = ((m2 && m2.bars) || []).filter((b) => b.t >= ymdDash(sd) + ' 08:45' && b.t <= ymdDash(sd) + ' 15:45');
        if (b2.length > bars.length) { bars = b2; incomplete = false; }
      } catch (_) {}
    }
  }
  if (bars.length < 2) {
    try { const old = await edgeGetJsonAny(ck); if (old && old.ok) return old; } catch (_) {}
    gmemSet('futneg:' + ck, { ok: false, ts: Date.now() });
    return { ok: false, ts: Date.now(), spark: [] };
  }
  const closes = bars.map((b) => b.c).filter((v) => v > 0);
  const d = {
    ok: true, ts: Date.now(), sd, mode, n: bars.length,
    last: bars[bars.length - 1].c, lastT: bars[bars.length - 1].t,
    open: bars[0].o, high: Math.max(...bars.map((b) => b.h)), low: Math.min(...bars.map((b) => b.l)),
    vol: bars.reduce((s, b) => s + (num(b.v) || 0), 0),
    spark: futSparkDown(closes, 32),
  };
  /* 완성된 세션만 길게 캐시 — 부분 수신은 20초 메모리 캐시만(곧 재시도) */
  if (!live && !completeOf(bars, incomplete)) { gmemSet('futneg:' + ck + ':short', d); return d; }
  try { await edgePutJson(ck, d, live ? 60 : 900); } catch (_) { gmemSet(ck, d); }
  return d;
}
/* 주간 정규장 마감 시세 — 야간장 마감가의 등락 기준(직전 주간장 종가) */
async function futDayCloseQuote(env, key, code, expiry) {
  const p0 = kstParts();
  const sd = futDaySessionOf(p0);
  const live = futSessionState(p0) === 'day_live';
  const ck = FUT_DAYQ_PREFIX + key + ':' + sd;
  try {
    const hit = await edgeGetJson(ck, live ? 30000 : 600000);
    if (hit && hit.ok && num(hit.price) > 0) return hit;
  } catch (_) {}
  const prod = PRODUCTS[key];
  if (!prod) return null;
  let r = null;
  try { r = await quoteOnce(env, prod, code, prod.mkt === 'CF' ? 'CF' : 'F'); } catch (_) { r = null; }
  const o = (r && r.status === 200 && r.json && r.json.output1) || null;
  if (!o || !(num(o.futs_prpr) > 0)) return null;
  const q = mapPrice(prod, key, code, o, { expiry, night: false });
  q.ts = Date.now();
  try { await edgePutJson(ck, q, live ? 60 : 900); } catch (_) { gmemSet(ck, q); }
  return q;
}
/* /kis/futures 한 줄에 마지막 거래 세션(sess)·야간장 마감가·스파크라인(spark)을 붙인다.
   지수선물(kospi200·kosdaq150, mkt 'F')만 야간장이 있고 국채·통화(CF)는 주간장 마감 그대로다. */
async function futDecorate(env, key, quote) {
  const prod = PRODUCTS[key];
  if (!prod || !quote || !quote.ok) return quote;
  const p0 = kstParts();
  const st = futSessionState(p0);
  const hasNight = prod.mkt !== 'CF';
  const out = Object.assign({}, quote);
  if (hasNight && st === 'night_close') {
    /* 야간장 마감 — 직전 야간장 마지막 봉 종가, 등락 기준은 직전 주간장 마감가 */
    const dq = await futDayCloseQuote(env, key, quote.code, quote.expiry).catch(() => null);
    const dayClose = (dq && dq.ok && num(dq.price) > 0) ? num(dq.price) : (num(quote.dayClose) > 0 ? num(quote.dayClose) : (quote.night ? 0 : num(quote.price)));
    const nb = await futSessBars(env, key, quote.code, 'CM', futNightSessionOf(p0), false).catch(() => null);
    if (nb && nb.ok && num(nb.last) > 0 && dayClose > 0) {
      const chg = Math.round((num(nb.last) - dayClose) * 100) / 100;
      const pct = Math.round((chg / dayClose) * 10000) / 100;
      Object.assign(out, {
        price: num(nb.last), prevClose: dayClose, dayClose,
        change: chg, changePct: pct,
        open: num(nb.open) || undefined, high: num(nb.high) || undefined,
        low: num(nb.low) || undefined, volume: num(nb.vol) || undefined,
        sess: 'night_close', night: true, nightClosed: true,
        lastTradeAt: nb.lastT || '',
        lastTradeMs: Date.parse(String(nb.lastT || '').replace(' ', 'T') + ':00+09:00') || 0,
      });
      if (nb.spark && nb.spark.length > 2) out.spark = [dayClose].concat(nb.spark);
      return out;
    }
    /* 폴백 — 야간 봉을 못 받으면 기존 주간 마감값을 그대로 둔다 */
    out.sess = quote.night ? 'night_close' : 'day_close';
    if (quote.night) out.nightClosed = true;
    if (!quote.night) out.dayClose = num(quote.price) || undefined;
    return out;
  }
  if (hasNight && st === 'night_live') {
    out.sess = 'night_live'; out.night = true;
    const nb = await futSessBars(env, key, quote.code, 'CM', futNightSessionOf(p0), true).catch(() => null);
    if (nb && nb.ok) {
      const base = num(quote.prevClose) > 0 ? num(quote.prevClose) : 0;
      if (nb.spark && nb.spark.length > 2) out.spark = (base > 0 ? [base] : []).concat(nb.spark);
      if (nb.lastT) out.lastTradeAt = nb.lastT;
    }
    if (num(quote.prevClose) > 0) out.dayClose = num(quote.prevClose);
    return out;
  }
  /* 주간 정규장(day_live) 또는 주간장 마감(day_close) — 국채·통화 선물은 야간장이 없어 늘 여기 */
  const ses = st === 'day_live' ? 'day_live' : 'day_close';
  out.sess = ses;
  if (ses === 'day_close' && num(quote.price) > 0) out.dayClose = num(quote.price);
  const db = await futSessBars(env, key, quote.code, prod.mkt === 'CF' ? 'CF' : 'F', futDaySessionOf(p0), ses === 'day_live').catch(() => null);
  if (db && db.ok) {
    if (db.lastT) out.lastTradeAt = db.lastT;
    const base = num(quote.prevClose) > 0 ? num(quote.prevClose) : 0;
    if (db.spark && db.spark.length > 2) out.spark = (base > 0 ? [base] : []).concat(db.spark);
  }
  return out;
}
/* 가격 변화(ΔP) × 미결제 변화(ΔOI) → 4국면 */
function futNightRegime(dp, doi) {
  if (!dp && !doi) return 'flat';
  if (dp >= 0 && doi >= 0) return 'long_in';        // 가격▲ & ΔOI▲ → 신규 매수(롱) 유입
  if (dp >= 0 && doi < 0) return 'short_cover';     // 가격▲ & ΔOI▼ → 숏커버링 반등
  if (dp < 0 && doi >= 0) return 'short_in';        // 가격▼ & ΔOI▲ → 신규 매도(숏) 유입
  return 'long_exit';                               // 가격▼ & ΔOI▼ → 기존 롱 청산
}
async function futNightState(env, date) {
  let st = null;
  try { st = await edgeGetJsonAny(FUT_NIGHT_PREFIX + date); } catch (_) {}
  return st && Array.isArray(st.pts) ? st : { date, pts: [], at: 0 };
}
/* 야간장 중에만 5분 버킷으로 누적 — /kis/trend/market?market=FUT · /trend/futures · 매 5분 크론이 호출 */
async function futNightUpdate(env, force) {
  const p = kstParts();
  const win = futNightWindow(p);
  if (!win.on) return null;
  const date = win.date;
  const st = await futNightState(env, date);
  const b = Math.floor(p.mins / 5) * 5;
  /* 세션 분(18:00=1080 … 23:55=1435 → 00:00=1440 … 05:55=1795) — 자정을 넘어도 시간순 */
  const m = (p.mins < FUT_NIGHT_CLOSE_MIN ? 1440 : 0) + b;
  /* 시각 라벨도 5분 버킷 기준(예: 18:02 → 18:00) */
  const hm = pad2(Math.floor(b / 60)) + ':' + pad2(b % 60);
  const last = st.pts[st.pts.length - 1];
  /* 같은 5분 버킷이면 55초 안 재조회는 KIS 호출·KV 쓰기 모두 생략 (무료 한도 보호) */
  if (!force && last && num(last.m) === m && Date.now() - num(st.at) < 55000) return st;
  let q = null;
  try { q = await priceOf(env, 'kospi200'); } catch (_) {}
  /* 야간선물(CM) 실제 체결가일 때만 누적 — 주간 종가·직전 캐시(stale)로 거짓 점을 만들지 않는다 */
  if (!q || !q.ok || q.stale || !q.night || !(num(q.price) > 0)) return st;
  const pt = { t: hm, m, p: num(q.price), oi: num(q.openInterest), vol: num(q.volume), dp: 0, doi: 0, regime: 'flat' };
  const prev = (last && num(last.m) === m) ? st.pts[st.pts.length - 2] : last;
  if (prev) {
    const dp = pt.p - num(prev.p), doi = pt.oi - num(prev.oi);
    pt.dp = Math.round(dp * 100) / 100; pt.doi = doi; pt.regime = futNightRegime(dp, doi);
  }
  let changed = false;
  if (!last) { st.pts.push(pt); changed = true; }
  else if (num(last.m) === m) {
    if (last.p !== pt.p || last.oi !== pt.oi || last.vol !== pt.vol) { st.pts[st.pts.length - 1] = pt; changed = true; }
  } else if (num(last.m) < m) { st.pts.push(pt); changed = true; }
  if (st.pts.length > FUT_NIGHT_MAX) { st.pts = st.pts.slice(-FUT_NIGHT_MAX); changed = true; }
  if (changed) {
    st.date = date; st.at = Date.now(); st.updatedAt = Date.now();
    try { await edgePutJson(FUT_NIGHT_PREFIX + date, st, FUT_NIGHT_TTL); } catch (_) {}
  }
  return st;
}
function futNightShaped(st) {
  if (!st || !Array.isArray(st.pts)) return { date: '', pts: [], latest: null };
  const pts = st.pts.map((x) => ({ t: String(x.t || ''), m: num(x.m), p: num(x.p), oi: num(x.oi), doi: num(x.doi), dp: num(x.dp), vol: num(x.vol), regime: x.regime || 'flat' }));
  return { date: String(st.date || ''), pts, latest: pts.length ? pts[pts.length - 1] : null };
}
/* 응답용 — 야간장 중이면 지금 점을 갱신하고, 밖이면 직전 야간 세션 KV 를 내려준다 */
async function futNightView(env) {
  const p = kstParts();
  const win = futNightWindow(p);
  let st = null;
  if (win.on) { try { st = await futNightUpdate(env); } catch (_) { st = null; } }
  const session = futNightSessionOf(p);
  if (!st || (st.date && st.date !== session)) {
    const cur = await futNightState(env, session).catch(() => null);
    if (cur && cur.pts && cur.pts.length) st = cur;
    else if (!st) st = cur;
  }
  const out = futNightShaped(st);
  out.session = session;
  out.live = win.on;
  return out;
}

/* ═════════ v4.8.23 · 해외선물 CFTC 공식 COT 포지션 (/trend/cftc · market=CFTC) ═════════
   CFTC 공개 보고서 API(publicreporting.cftc.gov/resource/gpe5-46if.json · Legacy COT · 무인증 무료)를
   KV cftc_cot_v1 에 6시간 캐시. 매주 금요일 발표(화요일 기준) · 최근 12주. */
const CFTC_KV_KEY = 'cftc_v2';
const CFTC_TTL = 6 * 3600 * 1000;
const CFTC_API = 'https://publicreporting.cftc.gov/resource/gpe5-46if.json';
const CFTC_WEEKS = 12;
const CFTC_ASSETS = [
  { id: 'NQ', ko: '나스닥100', en: 'Nasdaq 100', code: '209742' },
  { id: 'ES', ko: 'S&P 500', en: 'S&P 500', code: '13874A' },
  { id: 'BTC', ko: 'CME 비트코인', en: 'CME Bitcoin', code: '133741' },
];
async function cftcFetchOne(code) {
  const qs = '$where=' + encodeURIComponent("cftc_contract_market_code='" + code + "'")
    + '&$order=' + encodeURIComponent('report_date_as_yyyy_mm_dd DESC')
    + '&$limit=' + CFTC_WEEKS;
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 12000);
  try {
    const r = await fetch(CFTC_API + '?' + qs, {
      signal: ctl.signal,
      headers: { accept: 'application/json', 'user-agent': 'MarketLive/4.11.4 (+https://marketlive.kr)' },
    });
    if (!r.ok) throw new Error('cftc ' + r.status);
    const arr = await r.json();
    return Array.isArray(arr) ? arr : [];
  } finally { clearTimeout(timer); }
}
function cftcWeekOf(o) {
  const d = String(o.report_date_as_yyyy_mm_dd || '').slice(0, 10);
  const amL = num(o.asset_mgr_positions_long), amS = num(o.asset_mgr_positions_short);
  const lmL = num(o.lev_money_positions_long), lmS = num(o.lev_money_positions_short);
  const nrL = num(o.nonrept_positions_long_all), nrS = num(o.nonrept_positions_short_all);
  return {
    d, oi: num(o.open_interest_all),
    am: { l: amL, s: amS, n: amL - amS },     // 자산운용 (순포지션 Long - Short)
    lm: { l: lmL, s: lmS, n: lmL - lmS },     // 레버리지펀드(헤지펀드)
    nr: { l: nrL, s: nrS, n: nrL - nrS },     // 개인·소규모(비보고)
  };
}
async function cftcCOT(env, force) {
  const now = Date.now();
  /* v4.8.31b · KV 다이어트 — CFTC COT(6시간 캐시)는 Edge Cache + 메모리만 쓴다 */
  if (!force) {
    try {
      const kv = await edgeGetJson(CFTC_KV_KEY, CFTC_TTL);
      if (kv && kv.ok) return Object.assign({}, kv, { cached: true });
    } catch (_) {}
  }
  const errs = [];
  const got = await Promise.all(CFTC_ASSETS.map((a) => cftcFetchOne(a.code).catch((e) => {
    errs.push(a.id + ' ' + String((e && e.message) || e)); return null;
  })));
  const assets = [];
  CFTC_ASSETS.forEach((a, i) => {
    const weeks = ((got[i] || []).map(cftcWeekOf)).filter((w) => /^\d{4}-\d{2}-\d{2}$/.test(w.d));
    weeks.sort((x, y) => (x.d < y.d ? -1 : 1));   // 과거 → 최신
    if (weeks.length) assets.push(Object.assign({}, a, { weeks, latest: weeks[weeks.length - 1] }));
  });
  if (!assets.length) {
    /* 실패 시 직전 값 유지(오래돼도 보여준다) */
    try {
      const old = await edgeGetJsonAny(CFTC_KV_KEY);
      if (old && old.ok) return Object.assign({}, old, { stale: true, cached: true });
    } catch (_) {}
    return { ok: false, src: 'cftc', ts: now, error: errs.join(' | ').slice(0, 200), assets: [] };
  }
  const d = { ok: true, src: 'cftc', ts: now, fetchedAt: now, unit: '계약', weeks: CFTC_WEEKS, assets,
    note: errs.length ? errs.join(' | ').slice(0, 160) : '' };
  await edgePutJson(CFTC_KV_KEY, d, 7 * 86400);
  return d;
}

/* ── /trend/futures · 선물 매매동향 + KV 일별 누적 ────────────── */
const FUT_HIST_KEY = 'fut_hist_v1';
const FUT_HIST_MAX = 60;               // 최대 60거래일
const FUT_WRITE_GAP = 30 * 60 * 1000;   // v4.8.31b · KV 쓰기는 30분에 한 번까지(무료 쓰기 한도 보호 — 하루 ~13회)
async function futuresTrend(env) {
  const ts = Date.now();
  const today = kstParts().ymd;
  let nv = null;
  let err = '';
  try { nv = await naverMarketTrend('FUT'); } catch (e) { err = String((e && e.message) || e); }
  /* v4.8.16 · 장중이면 오늘 5분 꺾은선 점을 KV 에 누적 */
  let intra = { date: today, pts: [], at: 0 };
  try { intra = await futIntradayUpdate(env, nv); } catch (_) {}
  let raw = null;
  try { raw = await kvD1FirstJson(env, FUT_HIST_KEY, 0); } catch (_) {}
  const H = raw && Array.isArray(raw.items) ? raw : { v: 1, items: [], at: 0 };
  let changed = false;
  if (nv && /^\d{8}$/.test(String(nv.d || '')) && (Math.abs(num(nv.p)) + Math.abs(num(nv.f)) + Math.abs(num(nv.o))) > 0) {
    const row = { d: nv.d, p: nv.p, f: nv.f, o: nv.o };   /* v1.10.11 · 장전 0/0/0 행은 이력에 넣지 않는다 */
    const i = H.items.findIndex((x) => x && x.d === row.d);
    if (i >= 0) {
      const cur = H.items[i];
      if (cur.p !== row.p || cur.f !== row.f || cur.o !== row.o) { H.items[i] = Object.assign({}, cur, row); changed = true; }
    } else { H.items.push(row); changed = true; }
    H.items.sort((a, b) => (a.d < b.d ? -1 : 1));
    if (H.items.length > FUT_HIST_MAX) { H.items = H.items.slice(-FUT_HIST_MAX); changed = true; }
    if ((env.DB || env.KIS_KV) && changed && (Date.now() - num(H.at) > FUT_WRITE_GAP || H.items.length === 1)) {
      H.v = 1; H.at = Date.now();
      const okw = await d1kvPut(env, FUT_HIST_KEY, H, 0);
      if (!okw) { try { if (env.KIS_KV) await env.KIS_KV.put(FUT_HIST_KEY, JSON.stringify(H)); } catch (_) {} }
    }
  }
  const rows = H.items.slice().sort((a, b) => (a.d < b.d ? 1 : -1)).map((x) => ({
    d: x.d, date: x.d.slice(0, 4) + '-' + x.d.slice(4, 6) + '-' + x.d.slice(6, 8),
    p: x.p, f: x.f, o: x.o,
  }));
  const latest = rows[0] || null;
  /* v4.8.23 · 야간 미결제(ΔOI) 수급 — /trend/futures 에서도 함께 내려준다 */
  let night = null;
  try { night = await futNightView(env); } catch (_) {}
  return {
    ok: rows.length > 0, src: nv ? 'naver' : (rows.length ? 'kv' : 'none'), market: 'FUT',
    ts, today, unit: '억원', bizdate: latest ? latest.d : '',
    personalValue: latest ? latest.p : null, foreignValue: latest ? latest.f : null, institutionalValue: latest ? latest.o : null,
    latest, rows: rows.slice(0, FUT_HIST_MAX), days: rows.length,
    intraday: { date: today, src: (intra.pts && intra.pts.length) ? 'kv' : 'none', pts: intra.pts || [] },
    night: night || { date: '', pts: [], latest: null },
    note: err ? String(err).slice(0, 120) : '',
  };
}

/* ── /ranking/kr · 네이버 실시간 랭킹 ─────────────────────────── */
const RANK_URL = 'https://stock.naver.com/api/domestic/market/stock/ranking';
const RANK_TYPES = { up: 'changeRateDescUpAll', down: 'changeRateDescDownAll', value: 'tradingValueDesc' };
const RANK_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const RANK_MKT = { all: '', kospi: 'KOSPI', kosdaq: 'KOSDAQ' };

/* v4.8.26 · limit 지원(10~100) — 100위 모달이 1~100위를 요청한다. 네이버가 1회 20~50개만 줄 때는
   index 페이지네이션으로 이어 받아 최대 100개까지 채운다. */
const RANK_LIMIT_MAX = 100;
function rankLimit(v, dflt) {
  const n = parseInt(v, 10);
  if (!Number.isFinite(n) || n <= 0) return dflt;
  return Math.min(RANK_LIMIT_MAX, Math.max(1, n));
}
async function naverRanking(listingType, marketType, limit) {
  const want = rankLimit(limit, 20);
  const out = [];
  const seen = new Set();
  let index = 0;
  for (let page = 0; page < 8 && out.length < want; page++) {
    const qs = new URLSearchParams({ exchangeType: 'krx', index: String(index), size: String(want), listingType });
    if (marketType) qs.set('marketType', marketType);
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 9000);
    let j, items;
    try {
      const r = await fetch(RANK_URL + '?' + qs.toString(), {
        signal: ctl.signal,
        headers: { 'user-agent': RANK_UA, accept: 'application/json', 'accept-language': 'ko-KR,ko;q=0.9', referer: 'https://stock.naver.com/' },
      });
      const txt = await r.text();
      if (!r.ok) throw new Error('naver ranking ' + r.status + ' ' + txt.slice(0, 80));
      j = JSON.parse(txt);
      items = Array.isArray(j.items) ? j.items : [];
    } finally { clearTimeout(timer); }
    if (!items.length) break;
    for (const it of items) {
      const c = String(it.itemCode || '');
      if (c && seen.has(c)) continue;
      if (c) seen.add(c);
      out.push(it);
      if (out.length >= want) break;
    }
    if (out.length >= want || j.hasNext === false) break;
    index += items.length;            /* 서버가 요청보다 적게(20~50개) 줬으면 다음 index 로 이어 받는다 */
  }
  if (!out.length) throw new Error('empty ranking');
  return out;
}

/* 모바일 API 폴백 — 급등률만 (거래대금 순위를 주지 않는다) · limit 지원 */
async function naverUpFallback(marketType, limit) {
  const want = rankLimit(limit, 20);
  const mkts = marketType ? [marketType] : ['KOSPI', 'KOSDAQ'];
  const out = [];
  for (const m of mkts) {
    let got = 0;
    for (let page = 1; page <= 5 && got < want; page++) {
      const ps = Math.min(want, 100);
      const j = await naverJSON('/api/stocks/up/' + m + '?page=' + page + '&pageSize=' + ps);
      const arr = (j && j.stocks) || [];
      if (!arr.length) break;
      for (const s of arr) {
        out.push({
          itemCode: s.itemCode, itemName: s.stockName, marketType: s.sosok === '1' ? 'KOSDAQ' : 'KOSPI',
          stockEndType: s.stockEndType,
          krx: {
            currentPrice: String(s.closePriceRaw != null ? s.closePriceRaw : s.closePrice || '').replace(/,/g, ''),
            changePrice: String(s.compareToPreviousClosePriceRaw != null ? s.compareToPreviousClosePriceRaw : s.compareToPreviousClosePrice || '').replace(/,/g, ''),
            changeRate: s.fluctuationsRatio, tradingVolume: String(s.accumulatedTradingVolumeRaw || '').replace(/,/g, ''),
            tradingValue: String(s.accumulatedTradingValueRaw || '').replace(/,/g, ''),
          },
        });
        got += 1;
        if (got >= want) break;
      }
      const total = num(j && j.totalCount);
      if (arr.length < ps || (Number.isFinite(total) && got >= total)) break;
    }
  }
  out.sort((a, b) => num(b.krx.changeRate) - num(a.krx.changeRate));
  return out;
}

/* v1.9.22 · 장전 등으로 급등 랭킹이 비면 시총 상위 100종목(직전 거래일 등락률)으로 대체 순위를 만든다
   v1.9.37 · dir — 'up'(급등) · 'down'(급락) 모두 지원(장전 급등 TOP 10 이 전부 0.00% 로 오는 문제) */
async function naverUpPrevFallback(marketType, limit, dir) {
  const want = rankLimit(limit, 20);
  const mkts = marketType ? [marketType] : ['KOSPI', 'KOSDAQ'];
  const out = [];
  for (const m of mkts) {
    let arr = [];
    try { arr = await naverStkMarketValue(m); } catch (_) { arr = []; }
    for (const s of arr) {
      if (!s || (s.stockEndType && s.stockEndType !== 'stock')) continue;
      const pct = num(s.fluctuationsRatio);
      if (!isFinite(pct)) continue;
      const vol = num(s.accumulatedTradingVolumeRaw != null ? s.accumulatedTradingVolumeRaw : s.accumulatedTradingVolume);
      const valM = num(s.accumulatedTradingValueRaw != null ? s.accumulatedTradingValueRaw : s.accumulatedTradingValue);
      out.push({
        itemCode: s.itemCode, itemName: s.stockName, marketType: s.sosok === '1' ? 'KOSDAQ' : 'KOSPI', stockEndType: 'stock',
        krx: {
          currentPrice: String(s.closePriceRaw != null ? s.closePriceRaw : s.closePrice || '').replace(/,/g, ''),
          changePrice: String(s.compareToPreviousClosePriceRaw != null ? s.compareToPreviousClosePriceRaw : s.compareToPreviousClosePrice || '').replace(/,/g, ''),
          changeRate: s.fluctuationsRatio,
          tradingVolume: isFinite(vol) ? String(vol).replace(/,/g, '') : '',
          tradingValue: isFinite(valM) ? String(Math.round(valM * 1e6)).replace(/,/g, '') : '',
        },
      });
    }
  }
  out.sort((a, b) => dir === 'down' ? num(a.krx.changeRate) - num(b.krx.changeRate) : num(b.krx.changeRate) - num(a.krx.changeRate));
  return out.slice(0, want);
}

/* v1.10.11 · 장전 급등·급락 대체 순위의 진짜 '직전 거래일 등락률' — 장중·장마감 구간에 시총 상위 등락률을
   KV rank_prev_v1 에 하루 한 번 저장해 두고, 개장 전(네이버가 전 종목 0.00% 로 리셋)에 그 스냅샷을 그대로 보여준다.
   (이전 v1.9.37 은 개장 전 시총 목록의 0.00% 를 '직전 거래일 기준' 각주와 함께 그대로 보여주는 모순이 있었다) */
const RANK_PREV_KEY = 'rank_prev_v1';
async function rankPrevSnapshot(env) {
  const today = kstParts().ymd;
  let stored = null;
  try { stored = await kvD1FirstJson(env, RANK_PREV_KEY, 0); } catch (_) {}
  const phase = marketPhase();
  if (phase !== 'pre') {
    const nz = (stored && Array.isArray(stored.items) ? stored.items : []).filter((it) => it && Math.abs(num((it.krx || {}).changeRate)) > 1e-9).length;
    if ((!stored || stored.date !== today) || nz < 40) {
      try {
        const arr = await naverUpPrevFallback('', 120, 'up');
        if (arr && arr.filter((it) => Math.abs(num((it.krx || {}).changeRate)) > 1e-9).length >= 40) {
          const body = { v: 1, date: today, at: Date.now(), items: arr.slice(0, 120) };
          const okp = await d1kvPut(env, RANK_PREV_KEY, body, 0);
          if (!okp && env.KIS_KV) await env.KIS_KV.put(RANK_PREV_KEY, JSON.stringify(body));
          return { date: today, items: body.items };
        }
      } catch (_) {}
    }
  }
  return (stored && Array.isArray(stored.items)) ? { date: String(stored.date || ''), items: stored.items } : { date: '', items: [] };
}
async function rankPrevFallback(env, market, lim, type) {
  const snap = await rankPrevSnapshot(env).catch(() => ({ date: '', items: [] }));
  const today = kstParts().ymd;
  const fresh = marketPhase() !== 'pre' && snap.date === today;
  if (fresh) {
    /* 장중·장마감 — 방금 만든 오늘 스냅샷(=현재 등락률)을 그대로 쓴다 */
    let arr = snap.items.slice();
    if (market) arr = arr.filter((it) => String(it.marketType || '') === market);
    arr.sort(type === 'down' ? ((a, b) => num(a.krx.changeRate) - num(b.krx.changeRate)) : ((a, b) => num(b.krx.changeRate) - num(a.krx.changeRate)));
    if (arr.length >= 5) return { list: arr.slice(0, rankLimit(lim, 20)), prevDay: false };
  }
  if (snap.date && snap.date !== today && snap.items.length) {
    /* 개장 전 — 어제(직전 거래일) 저장본 */
    let arr = snap.items.slice();
    if (market) arr = arr.filter((it) => String(it.marketType || '') === market);
    if (!arr.length) arr = snap.items.slice();
    arr.sort(type === 'down' ? ((a, b) => num(a.krx.changeRate) - num(b.krx.changeRate)) : ((a, b) => num(b.krx.changeRate) - num(a.krx.changeRate)));
    return { list: arr.slice(0, rankLimit(lim, 20)), prevDay: true };
  }
  const arr = await naverUpPrevFallback(market, lim, type).catch(() => []);
  return { list: arr, prevDay: marketPhase() === 'pre' && arr.some((it) => Math.abs(num((it.krx || {}).changeRate)) > 1e-9) };
}
function rankShape(list, type, market, limit) {
  const cap = rankLimit(limit, 10);
  const rows = [];
  const all = (list || []).map((it) => {
    const q = it.krx || it.nxt || {};
    const price = num(q.currentPrice);
    if (!price) return null;
    return {
      code: String(it.itemCode || ''), name: String(it.itemName || ''),
      market: String(it.marketType || ''), kind: String(it.stockEndType || ''),
      price, change: num(q.changePrice), changePct: num(q.changeRate),
      volume: num(q.tradingVolume), value: num(q.tradingValue),
      listedAt: String(it.listedAt || ''),
    };
  }).filter(Boolean);
  /* 급등·거래대금 순위는 보통주 위주가 자연스럽다 — 보통주가 10개 미만일 때만 ETF·ETN 을 섞는다 */
  const stocks = all.filter((x) => !x.kind || x.kind === 'stock');
  const src = stocks.length >= 10 ? stocks : all;
  const seen = new Set();
  for (const x of src) {
    if (seen.has(x.code)) continue;
    seen.add(x.code);
    rows.push(Object.assign({ rank: rows.length + 1 }, x, {
      priceText: comma(x.price), valueText: wonText(x.value), valueEok: Math.round(x.value / 1e8),
    }));
    if (rows.length >= cap) break;
  }
  return { type, market: market || 'all', rows };
}

/* ── /etf/kr · 국내 상장 ETF 전체 목록 (v4.8.27) ────────────────────
   네이버 금융 etfItemList.nhn(etfType=0) 한 번 호출로 상장 ETF 전체(~1,200종)를 받아
   20초 KV·인메모리 캐시 후 서버에서 정렬·분류·검색·limit 한다.
   실측 단위(2026-12-18): amonut = 백만원(069500 KODEX 200: 1,414,371 → 1조 4,144억원)
                          marketSum = 억원(209,756 → 20조 9,756억원)
                          nav = 원, threeMonthEarnRate = %, changeRate = % */
const ETF_URL = 'https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0&targetColumn=market_sum&sortOrder=desc';
const ETF_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';
const ETF_KV_KEY = 'etf_kr_v2';
const ETF_TTL_MS = 20000;
const ETF_LIMIT_DEF = 60;
const ETF_LIMIT_MAX = 200;
const ETF_SORTS = ['cap', 'value', 'up', 'down'];
let memEtf = null;          // { ts, list, src }
function etfLimitParam(v) {
  const n = parseInt(v, 10);
  if (!Number.isFinite(n) || n <= 0) return ETF_LIMIT_DEF;
  return Math.min(ETF_LIMIT_MAX, Math.max(1, n));
}
function etfTabParam(v) {
  const n = parseInt(v, 10);
  return Number.isFinite(n) && n >= 1 && n <= 7 ? n : 0;
}
async function naverEtfList() {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 12000);
  try {
    const r = await fetch(ETF_URL, {
      signal: ctl.signal,
      headers: { 'user-agent': ETF_UA, accept: 'application/json, text/plain, */*', 'accept-language': 'ko-KR,ko;q=0.9', referer: 'https://finance.naver.com/' },
    });
    if (!r.ok) throw new Error('naver etf ' + r.status);
    const buf = await r.arrayBuffer();
    let txt = '';
    try { txt = new TextDecoder('euc-kr').decode(buf); }
    catch (_) { txt = new TextDecoder('utf-8').decode(buf); }
    let j = null;
    try { j = JSON.parse(txt); } catch (_) { throw new Error('naver etf parse fail'); }
    const arr = j && j.result && Array.isArray(j.result.etfItemList) ? j.result.etfItemList : null;
    if (!arr || !arr.length) throw new Error('naver etf empty');
    return arr;
  } finally { clearTimeout(timer); }
}
/* 원본 etfItemList → 앱이 쓰는 필드로 정리(단위 변환 포함) */
function etfShape(raw) {
  const price = num(raw.nowVal);
  const diff = num(raw.changeVal);
  const pct = num(raw.changeRate);
  const tab = parseInt(raw.etfTabCode, 10) || 0;
  const nav = raw.nav == null ? null : num(raw.nav);
  const r3m = raw.threeMonthEarnRate == null ? null : num(raw.threeMonthEarnRate);
  const vol = num(raw.quant);
  const amonutM = num(raw.amonut);             // 백만원
  const val = Math.round(amonutM * 1e6);       // 원
  const capEok = num(raw.marketSum);           // 억원
  return {
    code: String(raw.itemcode || ''), name: String(raw.itemname || ''), tab,
    price, diff, pct, nav, r3m, vol,
    val, valEok: Math.round(amonutM) / 100, valText: wonText(val),
    cap: capEok, capText: wonText(capEok * 1e8),
  };
}
/* v4.8.31b · KV 다이어트 — 20초 캐시 ETF 목록은 KIS_KV 대신 Edge Cache + 메모리(etf_kr_v2)만 쓴다 */
async function etfKrRaw(env) {
  const now = Date.now();
  if (memEtf && now - memEtf.ts < ETF_TTL_MS) return memEtf;
  try {
    const hit = await edgeGetJson(ETF_KV_KEY, ETF_TTL_MS);
    if (hit && Array.isArray(hit.list) && hit.list.length) {
      memEtf = { ts: num(hit.ts), list: hit.list, src: 'edge' };
      return memEtf;
    }
  } catch (_) {}
  try {
    const raw = await naverEtfList();
    const list = raw.map(etfShape).filter((x) => x.code && x.name);
    const ts = Date.now();
    memEtf = { ts, list, src: 'naver' };
    await edgePutJson(ETF_KV_KEY, { ts, list }, 6 * 3600);
    return memEtf;
  } catch (e) {
    /* 네이버가 잠시 막혀도 직전 성공본(Edge Cache)은 버리지 않는다 */
    try {
      const stale = await edgeGetJsonAny(ETF_KV_KEY);
      if (stale && Array.isArray(stale.list) && stale.list.length) { memEtf = { ts: num(stale.ts), list: stale.list, src: 'stale' }; return memEtf; }
    } catch (_) {}
    if (memEtf && Array.isArray(memEtf.list) && memEtf.list.length) return Object.assign({}, memEtf, { src: 'stale' });
    throw e;
  }
}
function etfKrShape(list, sort, tab, q, limit) {
  const qq = String(q || '').trim().toLowerCase();
  const qn = qq.replace(/\s+/g, '');
  const counts = { all: list.length };
  for (let t = 1; t <= 7; t++) counts[t] = 0;
  const byTab = [];
  for (const x of list) {
    if (counts[x.tab] != null) counts[x.tab] += 1;
    if (tab && x.tab !== tab) continue;
    if (qq) {
      const nmL = x.name.toLowerCase();
      const hit = nmL.includes(qq) || (qn && nmL.replace(/\s+/g, '').includes(qn)) || x.code.includes(qq);
      if (!hit) continue;
    }
    byTab.push(x);
  }
  const cmp = sort === 'value' ? (a, b) => (b.val - a.val) || (b.cap - a.cap)
    : sort === 'up' ? (a, b) => (b.pct - a.pct) || (b.cap - a.cap)
    : sort === 'down' ? (a, b) => (a.pct - b.pct) || (b.cap - a.cap)
    : (a, b) => (b.cap - a.cap) || (b.val - a.val);
  const sorted = byTab.slice().sort(cmp);
  return { counts, matched: sorted.length, items: sorted.slice(0, limit) };
}

/* ── /stocks/kr · 국내 주식 시총·거래대금·상승·하락 (v4.8.29) ──────────
   네이버 금융 목록 5개를 한 번에 받아 코드 기준으로 합친다(20초 KV·메모리 캐시).
   · m.stock.naver.com/api/stocks/marketValue/{KOSPI,KOSDAQ}?page=1&pageSize=100  (시총 상위)
     closePrice·compareToPreviousClosePrice·fluctuationsRatio
     accumulatedTradingValue = 백만원 → 값(원) = ×1e6, marketValue = 억원 → 시총(원) = ×1e8
   · stock.naver.com/api/domestic/market/stock/ranking?listingType=…&size=100  (상승·하락·거래대금)
     krx.tradingValue·krx.marketCap(원), krx.currentPrice·changePrice·changeRate·tradingVolume
   · ETF·ETN(stockEndType !== 'stock')은 뺀다. 섹터는 STK_KR_SECTORS(코드→키)로 분류한다. */
const STK_KR_TTL_MS = 20000;
const STK_KR_KV_KEY = 'stocks_kr_v2';
const STK_KR_LIMIT_DEF = 60;
const STK_KR_LIMIT_MAX = 200;
const STK_KR_SORTS = ['cap', 'value', 'up', 'down'];
const STK_KR_TABS = ['all', 'kospi', 'kosdaq', 'semi', 'battery', 'bio', 'finance', 'internet', 'industry'];
const STK_KR_SECTORS = {
  /* semi */
  '005930':'semi', '000660':'semi', '005935':'semi', '402340':'semi', '009150':'semi', '042700':'semi',
  '011070':'semi', '036930':'semi', '007660':'semi', '222800':'semi', '353200':'semi', '058470':'semi',
  '039030':'semi', '240810':'semi', '403870':'semi', '031980':'semi', '319660':'semi', '095340':'semi',
  '131290':'semi', '064760':'semi', '095610':'semi', '357780':'semi', '080220':'semi', '005290':'semi',
  '084370':'semi', '098460':'semi', '440110':'semi', '067310':'semi', '036540':'semi', '232140':'semi',
  '131970':'semi', '089030':'semi', '140860':'semi', '420770':'semi', '356860':'semi', '056190':'semi',
  '089970':'semi', '295310':'semi', '183300':'semi', '166090':'semi', '092870':'semi', '170920':'semi',
  '281740':'semi', '121600':'semi', '033240':'semi', '149950':'semi',
  /* battery */
  '373220':'battery', '006400':'battery', '003670':'battery', '247540':'battery', '086520':'battery',
  '005380':'battery', '000270':'battery', '012330':'battery', '005387':'battery', '161390':'battery',
  '078600':'battery', '437730':'battery', '204270':'battery', '212560':'battery', '082920':'battery',
  /* bio */
  '207940':'bio', '068270':'bio', '196170':'bio', '0126Z0':'bio', '326030':'bio', '128940':'bio', '000100':'bio',
  '000250':'bio', '310210':'bio', '028300':'bio', '298380':'bio', '226950':'bio', '141080':'bio', '145020':'bio',
  '214450':'bio', '087010':'bio', '140410':'bio', '347850':'bio', '068760':'bio', '237690':'bio', '214150':'bio',
  '214370':'bio', '328130':'bio', '950260':'bio', '039200':'bio', '086450':'bio', '096530':'bio', '195940':'bio',
  '290650':'bio', '0009K0':'bio', '491000':'bio', '476830':'bio', '456160':'bio', '115180':'bio', '468530':'bio',
  '950160':'bio', '458870':'bio', '174900':'bio', '397030':'bio', '424870':'bio', '287840':'bio', '493280':'bio',
  '314130':'bio', '065660':'bio', '007570':'bio', '293780':'bio', '321550':'bio', '059210':'bio', '338220':'bio',
  '246710':'bio', '389030':'bio', '475960':'bio', '394800':'bio', '007390':'bio',
  /* finance */
  '032830':'finance', '105560':'finance', '028260':'finance', '034730':'finance', '055550':'finance',
  '086790':'finance', '000810':'finance', '316140':'finance', '138040':'finance', '003550':'finance',
  '024110':'finance', '006800':'finance', '005830':'finance', '005940':'finance', '071050':'finance',
  '016360':'finance', '039490':'finance', '078930':'finance', '180640':'finance', '267250':'finance',
  '006260':'finance', '323410':'finance', '085620':'finance', '00680K':'finance', '100790':'finance',
  '036530':'finance', '003300':'finance', '001940':'finance', '060980':'finance', '003380':'finance',
  '289080':'finance', '027360':'finance', '293580':'finance',
  /* internet */
  '035420':'internet', '035720':'internet', '018260':'internet', '259960':'internet', '352820':'internet',
  '263750':'internet', '035900':'internet', '041510':'internet', '293490':'internet', '053800':'internet',
  '064400':'internet', '307950':'internet', '017670':'internet', '030200':'internet', '032640':'internet',
  '035760':'internet', '020120':'internet', '310200':'internet', '058400':'internet', '294570':'internet',
  '304100':'internet', '402030':'internet', '486990':'internet', '356680':'internet', '263860':'internet',
  '170790':'internet', '054920':'internet', '136540':'internet', '042510':'internet', '203650':'internet',
  '053300':'internet', '041460':'internet', '049480':'internet', '053580':'internet',
  /* industry */
  '034020':'industry', '012450':'industry', '329180':'industry', '010120':'industry', '298040':'industry',
  '267260':'industry', '010130':'industry', '009540':'industry', '015760':'industry', '042660':'industry',
  '086280':'industry', '096770':'industry', '028050':'industry', '010140':'industry', '272210':'industry',
  '005490':'industry', '011200':'industry', '051910':'industry', '010950':'industry', '003490':'industry',
  '009830':'industry', '047040':'industry', '052690':'industry', '000720':'industry', '443060':'industry',
  '000150':'industry', '000155':'industry', '000157':'industry', '047050':'industry', '079550':'industry',
  '047810':'industry', '064350':'industry', '000500':'industry', '012630':'industry', '060370':'industry',
  '099320':'industry', '017960':'industry', '005430':'industry', '104700':'industry', '008970':'industry',
  '105840':'industry', '002810':'industry', '005720':'industry', '044490':'industry', '460930':'industry',
  '271160':'industry', '105740':'industry', '083650':'industry', '010060':'industry', '058610':'industry',
  '108490':'industry', '277810':'industry', '160190':'industry', '090710':'industry',
};
let memStkKr = null;          // { ts, list, src }
function stkKrLimitParam(v) {
  const n = parseInt(v, 10);
  if (!Number.isFinite(n) || n <= 0) return STK_KR_LIMIT_DEF;
  return Math.min(STK_KR_LIMIT_MAX, Math.max(1, n));
}
function stkKrTabParam(v) {
  const t = String(v || 'all').toLowerCase();
  return STK_KR_TABS.includes(t) ? t : 'all';
}
async function naverJsonGet(url, referer, timeout) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout || 9000);
  try {
    const r = await fetch(url, {
      signal: ctl.signal,
      headers: { 'user-agent': RANK_UA, accept: 'application/json', 'accept-language': 'ko-KR,ko;q=0.9', referer: referer || 'https://m.stock.naver.com/' },
    });
    if (!r.ok) throw new Error('naver ' + r.status);
    return await r.json();
  } finally { clearTimeout(timer); }
}
async function naverStkMarketValue(mkt) {
  const j = await naverJsonGet('https://m.stock.naver.com/api/stocks/marketValue/' + mkt + '?page=1&pageSize=100', 'https://m.stock.naver.com/');
  const arr = j && Array.isArray(j.stocks) ? j.stocks : [];
  if (!arr.length) throw new Error('naver marketValue empty ' + mkt);
  return arr;
}
async function naverStkRanking(listingType) {
  const qs = new URLSearchParams({ exchangeType: 'krx', index: '0', size: '100', listingType });
  const j = await naverJsonGet('https://stock.naver.com/api/domestic/market/stock/ranking?' + qs.toString(), 'https://stock.naver.com/');
  const arr = j && Array.isArray(j.items) ? j.items : [];
  /* v1.9.21(P0) · 장전 등으로 한 랭킹이 비어도 전체를 502로 터뜨리지 않는다 — 빈 배열 허용 */
  if (!arr.length) return arr;
  return arr;
}
/* 네이버 목록 3출처(시총·랭킹)를 코드 기준 1개 목록으로 합친다 */
function stkKrMerge(mvK, mvQ, up, down, val, preMkt) {
  const map = new Map();
  const put = (code, name, market, f, src) => {
    code = String(code || '').trim();
    if (!code) return;
    let x = map.get(code);
    if (!x) { x = { code, name: String(name || code), market: String(market || ''), lastSrc: '' }; map.set(code, x); }
    if (name) x.name = String(name);
    /* v1.9.34 · 시장 구분은 KOSPI/KOSDAQ 만 받는다 — 빈 값·다른 문자열(예: 옛 표기)이 시장값을 덮지 못하게 */
    const mkNorm = String(market || '').trim().toUpperCase();
    if (mkNorm === 'KOSPI' || mkNorm === 'KOSDAQ') x.market = mkNorm;
    for (const k of ['price', 'diff', 'pct', 'volume', 'value', 'cap', 'listedAt']) {
      const v = f[k];
      if (k === 'listedAt') { if (typeof v === 'string' && v && !x.listedAt) x.listedAt = v; continue; }
      if (typeof v === 'number' && Number.isFinite(v) && (x[k] === undefined || src !== 'mv' || x.lastSrc === '')) {
        /* v1.9.37 · 장전에는 네이버 랭킹이 전 종목 changeRate 0.00 을 준다 — 시총 목록의 직전 거래일 등락률(mv)을 0 이 덮지 않게
           (소라 P1-2: 상승률 정렬을 눌러도 전 종목 0% → 시총순으로 보이던 문제의 근본 원인) */
        if (preMkt && src === 'rk' && (k === 'pct' || k === 'diff') && v === 0 && typeof x[k] === 'number' && x[k] !== 0) continue;
        x[k] = v;
      }
    }
    x.lastSrc = src;
  };
  for (const s of mvK.concat(mvQ)) {
    if (s && s.stockEndType && s.stockEndType !== 'stock') continue;      // ETF·ETN 제외
    const vRaw = num(s.accumulatedTradingValue), cRaw = num(s.marketValue);
    put(s.itemCode, s.stockName, s.sosok === '1' ? 'KOSDAQ' : 'KOSPI', {
      price: num(s.closePrice), diff: num(s.compareToPreviousClosePrice), pct: num(s.fluctuationsRatio),
      volume: num(s.accumulatedTradingVolume),
      value: Number.isFinite(vRaw) ? Math.round(vRaw * 1e6) : NaN,
      cap: Number.isFinite(cRaw) ? Math.round(cRaw * 1e8) : NaN,
    }, 'mv');
  }
  for (const it of up.concat(down, val)) {
    if (!it || (it.stockEndType && it.stockEndType !== 'stock')) continue;
    const k = it.krx || {};
    put(it.itemCode, it.itemName, it.marketType || '', {
      price: num(k.currentPrice), diff: num(k.changePrice), pct: num(k.changeRate),
      volume: num(k.tradingVolume), value: num(k.tradingValue), cap: num(k.marketCap),
      listedAt: String(it.listedAt || ''),
    }, 'rk');
  }
  const list = [];
  for (const x of map.values()) {
    if (!(x.price > 0)) continue;
    list.push({
      code: x.code, name: x.name, market: x.market === 'KOSDAQ' ? 'KOSDAQ' : 'KOSPI',
      price: x.price, diff: Number.isFinite(x.diff) ? x.diff : 0, pct: Number.isFinite(x.pct) ? x.pct : 0,
      volume: Number.isFinite(x.volume) ? x.volume : 0,
      value: Number.isFinite(x.value) ? x.value : 0, cap: Number.isFinite(x.cap) ? x.cap : 0,
      sector: STK_KR_SECTORS[x.code] || '', listedAt: x.listedAt || '',
    });
  }
  return list;
}
/* v4.8.31b · KV 다이어트 — 20초 캐시 국내주식 목록은 KIS_KV 대신 Edge Cache + 메모리(stocks_kr_v2)만 쓴다 */
async function stkKrRaw(env) {
  const now = Date.now();
  if (memStkKr && now - memStkKr.ts < STK_KR_TTL_MS) return memStkKr;
  try {
    const hit = await edgeGetJson(STK_KR_KV_KEY, STK_KR_TTL_MS);
    if (hit && Array.isArray(hit.list) && hit.list.length) {
      memStkKr = { ts: num(hit.ts), list: hit.list, src: 'edge' };
      return memStkKr;
    }
  } catch (_) {}
  try {
    /* v1.9.21(P0) · 랭킹 1개가 비거나 실패해도(장전 등) 나머지 목록으로 정상 반환 — allSettled */
    const rs = await Promise.allSettled([
      naverStkMarketValue('KOSPI'), naverStkMarketValue('KOSDAQ'),
      naverStkRanking('changeRateDescUpAll'), naverStkRanking('changeRateDescDownAll'), naverStkRanking('tradingValueDesc'),
    ]);
    const r = rs.map((x) => (x.status === 'fulfilled' && Array.isArray(x.value)) ? x.value : []);
    const list = stkKrMerge(r[0], r[1], r[2], r[3], r[4], marketPhase() === 'pre');
    if (!list.length) throw new Error('naver stocks empty');
    const ts = Date.now();
    memStkKr = { ts, list, src: 'naver' };
    await edgePutJson(STK_KR_KV_KEY, { ts, list }, 6 * 3600);
    return memStkKr;
  } catch (e) {
    try {
      const stale = await edgeGetJsonAny(STK_KR_KV_KEY);
      if (stale && Array.isArray(stale.list) && stale.list.length) { memStkKr = { ts: num(stale.ts), list: stale.list, src: 'stale' }; return memStkKr; }
    } catch (_) {}
    if (memStkKr && Array.isArray(memStkKr.list) && memStkKr.list.length) return Object.assign({}, memStkKr, { src: 'stale' });
    throw e;
  }
}
function stkKrPass(x, tab) {
  if (tab === 'kospi') return x.market === 'KOSPI';
  if (tab === 'kosdaq') return x.market === 'KOSDAQ';
  if (tab === 'all') return true;
  return x.sector === tab;
}
/* v1.9.24 · 초성 검색 — 프론트 chosung() 과 같은 규칙(한글 음절 → 초성, 그 밖의 문자는 그대로) */
const STK_CHO = ['ㄱ','ㄲ','ㄴ','ㄷ','ㄸ','ㄹ','ㅁ','ㅂ','ㅃ','ㅅ','ㅆ','ㅇ','ㅈ','ㅉ','ㅊ','ㅋ','ㅌ','ㅍ','ㅎ'];
function stkChosung(str) {
  let out = '';
  for (const ch of String(str || '')) {
    const c = ch.charCodeAt(0);
    out += (c >= 0xAC00 && c <= 0xD7A3) ? STK_CHO[Math.floor((c - 0xAC00) / 588)] : ch;
  }
  return out;
}
function stkKrShape(list, sort, tab, q, limit) {
  const qq = String(q || '').trim().toLowerCase();
  const qn = qq.replace(/\s+/g, '');
  const isCho = /^[ㄱ-ㅎ]+$/.test(qq);
  const counts = { all: list.length };
  for (const t of STK_KR_TABS) if (t !== 'all') counts[t] = 0;
  const cand = [];
  for (const x of list) {
    for (const t of STK_KR_TABS) if (t !== 'all' && stkKrPass(x, t)) counts[t] += 1;
    if (!stkKrPass(x, tab)) continue;
    if (qq) {
      const nmL = x.name.toLowerCase();
      /* v1.9.24 · 초성 검색(ㅅㅅ → 삼성전자 등) 지원 — 전역 검색과 같은 초성 매칭 */
      const hit = nmL.includes(qq) || (qn && nmL.replace(/\s+/g, '').includes(qn)) || x.code.toLowerCase().includes(qq)
        || (isCho && stkChosung(x.name).includes(qq));
      if (!hit) continue;
    }
    cand.push(x);
  }
  const cmp = sort === 'value' ? (a, b) => (b.value - a.value) || (b.cap - a.cap)
    : sort === 'up' ? (a, b) => (b.pct - a.pct) || (b.cap - a.cap)
    : sort === 'down' ? (a, b) => (a.pct - b.pct) || (b.cap - a.cap)
    : (a, b) => (b.cap - a.cap) || (b.value - a.value);
  const sorted = cand.slice().sort(cmp);
  const items = sorted.slice(0, limit).map((x) => Object.assign({}, x, {
    valueText: wonText(x.value), capText: wonText(x.cap),
  }));
  return { counts, matched: sorted.length, items };
}

/* ═══════════════════════════════════════════════════════════════
   v1.10.18 · site 4.12.71 — 🏛️ /fedwatch 기준금리·목표범위를 뉴욕연은 Markets API(키 없음)에서 받는다(FRED fredgraph 차단 → '마지막 확인값(FRED 연결 실패)' 해소)
   v1.10.17 · site 4.12.69 — 🏛️ 연준 금리 확률 /fedwatch(0원 · ZQ 스트립 자체 계산 · Edge 5분 · KV 0) · KRX 휴장일(12/25·12/31·1/1) 선물 세션=night_close(주간장 없음 → 직전 야간장 마감 795.00) · 24H 해외가 기준가=직전 거래일 KRX 종가(휴장일 a.p − a.c 오류 수정) · 휴장일 marketPhase closed
   v1.10.16 · site 4.12.66 — 리포트 미장 마감 06:00 KST 하루 어긋남 보정(rptFixCloseTimes) · 한국 지수 06:00 KST 오표기 제거 · /proxy ct=0 버그 수정 · CFD 출처 문구 중립화
   v1.10.15 · site 4.12.59 — /company/{kr|us}/{code} 기업·재무 합본(네이버 금융 · Edge 6시간 캐시 · KV 0 · US 리우터스 코드 자동 해석) · 사이트 v4.12.59(신기능 4종·산타 로고·LIVE 칩·뉴스 3분·소라 7건) 헬스 버전 표기
   v1.10.14 · site 4.12.58 — 리포트 요약 불릿 원/달러 등락을 (-1.83) → (-0.14%) 등락률로 통일(rptPct) · 사이트 v4.12.58(rt.marketlive.kr 2초 SSE 직결) 헬스 버전 표기
   v1.10.13 · site 4.12.57 — 소라 14:00 검수 13건: 장중 리포트 라벨(rptFixPhaseLabels·'잠정 (13:30 기준)'·'현재가 (KRX 장중)'·수급 문단 '(잠정)') · 일별 수급 스냅샷 60초 샘플(4분 스로틀 제거) · /ranking/kr 신규상장 listedAt 주입 · DRAM 'N일 지연 발표' 라벨 · AI 프롬프트 장중 라벨 규칙
   v1.10.12 · site 4.12.54b — 리포트 요약·본문 중복 괄호 정리(rptSanFlattenParens 인접 괄호 · 야간선물 '(야간)' 접미 중복 제거) · 저장 리포트는 클라 normalizeReport 가 같은 규칙으로 정리
   v1.10.11 · site 4.12.54 — KRX 정규장 종가 krx_close_v2(오염 v1 폐기·KIS 일별 재적재) + 저장 리포트 rptErrata 정정(12/24 SK 1,177,000·12/23 삼성 178,900) · 모의투자 교차/내 계좌 단일 진실 소스(사이트 측) · 선물 수급 장전 0/0/0 폐기(FUT_HIST 직전 확정일 폴백+todayPending) · 랭킹 rank_prev_v1 직전 거래일 스냅샷 · 히트맵 개장 전 미집계 표식 ·
   v1.9.37 · site 4.12.34 — 장전 리포트 P0-1/P0-2(세션 서술·NXT 프리마켓 분리·야간선물 마감 06:00 · 선물 수급 직전 거래일 확정치·수급 합계 안내) · /ranking/kr?type=down + 장전 0.00% 랭킹 직전 거래일 대체(prevDate) · stkKrMerge 장전 랭킹 0 이 시총 목록 등락률 덮지 않게 ·
   v1.9.36 · site 4.12.33 — 국장 장전(pre) 리포트 '전일 마감' 라벨 날짜 보정(발행 당일 → 실제 직전 거래일) · 저장된 옛 리포트도 조회 시 보정 · 투자 성향 테스트 삭제
   v1.9.34 · site 4.12.31 — /lotto 로또 6/45(동행복권 JSON 프록시 · Edge Cache · KV 0) · 국장 마감 리포트 15:50 · 매크로 발행 시각 통일 · 한강 수온 0.0℃ 결측 처리 · stocks/kr 시장값 KOSPI/KOSDAQ 정규화
   v1.9.33 · site 4.12.30 — 일별 거래대금(KRX+NXT) /turnover/daily · KIS 일별 매매동향 행에 거래대금(tv=acml_tr_pbmn) 포함 · NXT 일별 기록 여러 날(nxtDailyList)
   v1.9.32 · site 4.12.29 — 장중 리포트 국내 반도체 현재가 매핑 수정 · 리포트 스냅샷 '실시간' 문구 제거 · 미국 전일 종가 날짜(뉴욕 날짜) 수정
   v1.9.31 · site 4.12.26 — 🍀 투자 명언·성향 테스트 연동 · 🔗 공유 기사 4자리 주소 · 🤖 AI 컴팩트 답변
   v1.9.30 · site 4.12.25 — 🚀 미장 TOP 10 · 국장·미장 섹터 강도 · 국장·미장 세부 히트맵
   · stock.naver.com stockSecurity v2 (키 없음 · 무료 · 새 제공처 없음)
   · Edge Cache + isolate 메모리만 사용 — KIS_KV 쓰기 0회! (stale 폴백도 Cache API 백업 키)
   ═══════════════════════════════════════════════════════════════ */
const US_RANK_MAX = 100;
const SECTORS_MAIN_MIN_KR = 1e10;      /* 주요 업종 기준: 거래대금 100억원 이상 */
const SECTORS_MAIN_MIN_US = 1e9;       /* 주요 섹터 기준: 거래대금 $1B 이상 */
const HEAT_SECTORS_N = 12;             /* 히트맵 섹터 수 (12 × 12 = 최대 144종목) */
const HEAT_STOCKS_PER_SEC = 12;
function nvSym(code) { return String(code || '').trim().replace(/\.(O|N|A|K|P)$/i, ''); }
/* ── v1.10.7 · 2트랙 히트맵 — 트랙 1(구조)은 길게, 트랙 2(가격·등락률 덧칠)는 5~10초로 짧게 ──
   · 트랙 1 구조(12섹터·144종목·시총·한국어명): 국장 장중 15분 · 주말 6시간 · 그 밖 30분 / 미장 정규장 15분 · 시간외 30분 · 주말 6시간
     (예전에는 45~60초마다 네이버를 ~13번 다시 긁어 무거웠다 → 네이버 무거운 호출 10분의 1 이하로 절감)
   · 트랙 2 가격·등락률: 장중 8초(Edge Cache TTL) · 장외 60초 저전력 · 주말 5분 */
const HEAT_STRUCT_OPEN_MS = 15 * 60e3;
const HEAT_STRUCT_OFF_MS = 30 * 60e3;
const HEAT_STRUCT_WEEKEND_MS = 6 * 3600e3;
const HEAT_Q_LIVE_MS = 8e3;
const HEAT_Q_OFF_MS = 60e3;
const HEAT_Q_WEEKEND_MS = 300e3;
function heatTtlMs(mkt) {
  if (mkt === 'kr') {
    const ph = marketPhase();
    if (ph === 'open') return HEAT_STRUCT_OPEN_MS;
    return ph === 'weekend' ? HEAT_STRUCT_WEEKEND_MS : HEAT_STRUCT_OFF_MS;
  }
  const ny = nyParts();
  const s = usMarketPhase(ny);
  if (s.session === 'regular') return HEAT_STRUCT_OPEN_MS;
  if (ny.dow === 0 || ny.dow === 6) return HEAT_STRUCT_WEEKEND_MS;
  return HEAT_STRUCT_OFF_MS;
}
/* 트랙 2 — 지금 '장중'인지(live: 8초) 와 권장 갱신 간격(ms) */
function heatQuotePlan(mkt) {
  if (mkt === 'kr') {
    const ph = marketPhase();
    if (ph === 'open') return { live: true, ttl: HEAT_Q_LIVE_MS, phase: ph };
    if (ph === 'weekend') return { live: false, ttl: HEAT_Q_WEEKEND_MS, phase: ph };
    return { live: false, ttl: HEAT_Q_OFF_MS, phase: ph };
  }
  const ny = nyParts();
  const s = usMarketPhase(ny);
  if (s.session === 'regular') return { live: true, ttl: HEAT_Q_LIVE_MS, phase: s.session };
  if (!s.open && (ny.dow === 0 || ny.dow === 6)) return { live: false, ttl: HEAT_Q_WEEKEND_MS, phase: s.session };
  return { live: false, ttl: HEAT_Q_OFF_MS, phase: s.session };
}
async function poolMap(arr, concurrency, fn) {
  const out = new Array(arr.length);
  let next = 0;
  const n = Math.min(Math.max(1, concurrency), arr.length);
  const workers = [];
  for (let w = 0; w < n; w++) {
    workers.push((async () => {
      while (true) {
        const i = next++;
        if (i >= arr.length) return;
        try { out[i] = await fn(arr[i], i); } catch (_) { out[i] = null; }
      }
    })());
  }
  await Promise.all(workers);
  return out;
}

/* ── 미장 TOP 10 (/ranking/us) — foreignStock v2 ─────────────────────
   up/down 은 페니·스팩·유닛 잡음이 섞여서 서버에서 필터: 가격 ≥ $2 · 시총 ≥ $3억 · 이름의 Acquisition/Units/Warrant/Rights 제외.
   value 는 거래대금 정렬 그대로 깔끔해 필터 없이 쓴다. */
async function usRankFetch(type) {
  const qs = new URLSearchParams({
    type: 'listing', nationType: 'USA', size: '100',
    sortType: type === 'value' ? 'tradingValue' : 'changeRate',
    sortDirection: type === 'down' ? 'asc' : 'desc', index: '0',
  });
  const j = await naverJsonGet('https://stock.naver.com/api/stockSecurity/aggregate/foreignStock?' + qs.toString(), 'https://stock.naver.com/', 12000);
  const items = (j && Array.isArray(j.items)) ? j.items : [];
  if (!items.length) throw new Error('us ranking empty');
  return items;
}
function usRankShape(items, type, limit) {
  const rows = [];
  const seen = new Set();
  for (const it of (items || [])) {
    const code = String(it.symbolCode || '').trim();
    if (!code || seen.has(code)) continue;
    const price = num(it.currentPrice), pct = num(it.changeRate), cap = num(it.marketCap), value = num(it.tradingValue);
    if (!(price > 0)) continue;
    const name = String(it.itemName || code);
    if (type !== 'value') {
      if (price < 2 || cap < 3e8) continue;
      if (/(Acquisition|Units?\b|Warrants?\b|Rights?\b|Preferred|애퀴지션|스팩|\bSPAC\b)/i.test(name)) continue;
    }
    seen.add(code);
    const ov = it.overMarketPriceInfo || null;
    const over = (ov && num(ov.currentPrice) > 0)
      ? { type: String(ov.tradingSessionType || ''), status: String(ov.overMarketStatus || ''), price: num(ov.currentPrice), pct: num(ov.changeRate), at: String(ov.localTradedAt || '') }
      : null;
    rows.push({ rank: rows.length + 1, code, name, ex: String(it.exchangeCode || ''), price, pct, value, cap,
      sector: String(it.sectorName || ''), over });
    if (rows.length >= limit) break;
  }
  return rows;
}

/* ── 국장·미장 섹터 강도 (/sectors/kr · /sectors/us) ─────────────────
   국장 rankings/v2/domestic/industries = 79업종(code 25 '기타' 제외 → 78)
   미장 rankings/v2/foreign/USA/sectors = 138섹터(2페이지 · cursor)
   같은 필드: changeRate · totalTradingValue · totalMarketCap · risingCount/fallingCount · topBy*[3] */
async function krSectorsFetch() {
  const j = await naverJsonGet('https://stock.naver.com/api/stockSecurity/rankings/v2/domestic/industries?sortType=changeRate&size=100&period=daily', 'https://stock.naver.com/', 15000);
  const items = (j && Array.isArray(j.items)) ? j.items : [];
  if (!items.length) throw new Error('kr sectors empty');
  return items;
}
async function usSectorsFetch() {
  let items = [];
  let cursor = '';
  for (let pg = 0; pg < 3; pg++) {
    const qs = new URLSearchParams({ sortType: 'changeRate', size: '100', period: 'daily' });
    if (cursor) qs.set('cursor', cursor);
    const j = await naverJsonGet('https://stock.naver.com/api/stockSecurity/rankings/v2/foreign/USA/sectors?' + qs.toString(), 'https://stock.naver.com/', 15000);
    const arr = (j && Array.isArray(j.items)) ? j.items : [];
    items = items.concat(arr);
    if (!arr.length || !j.hasNext || !j.cursor) break;
    cursor = j.cursor;
  }
  if (!items.length) throw new Error('us sectors empty');
  return items;
}
function sectorLeaders(list) {
  return (Array.isArray(list) ? list : []).slice(0, 3).map((x) => ({ code: nvSym(x.code), name: String(x.name || ''), value: num(x.value) }));
}
function sectorShape(list, market, sort, limit) {
  const minV = market === 'kr' ? SECTORS_MAIN_MIN_KR : SECTORS_MAIN_MIN_US;
  const rows = [];
  for (const it of (list || [])) {
    if (market === 'kr' && String(it.code) === '25') continue;   /* code 25 '기타' — ETF·ETN 포함이라 제외 */
    const name = String(it.name || '');
    if (!name) continue;
    const pct = num(it.changeRate), value = num(it.totalTradingValue), cap = num(it.totalMarketCap);
    rows.push({
      code: String(it.code || ''), name, pct, value, cap,
      up: num(it.risingCount), dn: num(it.fallingCount), fl: num(it.unchangedCount),
      big: value >= minV,
      leaders: { up: sectorLeaders(it.topByChangeRate), val: sectorLeaders(it.topByTradingValue), cap: sectorLeaders(it.topByMarketCap) },
    });
  }
  rows.sort(sort === 'tradingValue'
    ? (a, b) => (b.value - a.value) || (b.cap - a.cap)
    : (a, b) => (b.pct - a.pct) || (b.value - a.value));
  const lim = Math.max(1, Math.min(200, Math.round(limit || 200)));
  return rows.slice(0, lim).map((x, i) => Object.assign({ rank: i + 1 }, x));
}

/* ── v4.12.38 (site 4.12.38) · 섹터 클릭 → 관련주 전체 : /sectors/stocks?mkt=kr|us&code= ──
   · 국장: m.stock 업종 종목 API(100개/페이지 · 최대 5페이지) 전체를 모아 등락률·거래대금·시총까지
   · 미장: stock.naver 섹터 items(큰 페이지 시도 → 안 되면 20개 커서 페이지로 끝까지)
   · 정렬은 클라이언트가 즉시 토글(등락률순/거래대금순) — 워커는 한 번만 받아 Edge Cache(KV 0) → 0원 */
async function krSectorStocks(code) {
  const base = '/api/stocks/industry/' + encodeURIComponent(code) + '?pageSize=100';
  const p1 = await naverJSON(base + '&page=1', 15000);
  let items = (p1 && Array.isArray(p1.stocks)) ? p1.stocks.slice() : [];
  const total = num(p1 && p1.totalCount) || items.length;
  const pageSize = num(p1 && p1.pageSize) || 100;
  const pages = Math.min(5, Math.max(1, Math.ceil(total / pageSize)));
  for (let pg = 2; pg <= pages; pg++) {
    try { const pn = await naverJSON(base + '&page=' + pg, 15000); if (pn && Array.isArray(pn.stocks)) items = items.concat(pn.stocks); } catch (_) {}
  }
  const out = [], seen = new Set();
  for (const it of items) {
    if (it.stockEndType && it.stockEndType !== 'stock' && it.stockEndType !== 'konex') continue;
    const cd = String(it.itemCode || it.stockSymbol || '').trim();
    if (!cd || seen.has(cd)) continue;
    const price = num(it.closePriceRaw != null ? it.closePriceRaw : it.closePrice);
    if (!(price > 0)) continue;
    const cap = num(it.marketValueRaw != null ? it.marketValueRaw : 0) || (num(it.marketValue) * 1e8);
    const value = num(it.accumulatedTradingValueRaw != null ? it.accumulatedTradingValueRaw : 0) || (num(it.accumulatedTradingValue) * 1e6);
    seen.add(cd);
    out.push({ code: cd, name: String(it.stockName || cd), ex: String(it.stockEndType === 'konex' ? 'KONEX' : (it.sosok === '1' ? 'KOSDAQ' : 'KOSPI')), price, pct: num(it.fluctuationsRatio), value, cap });
  }
  return out;
}
async function usSectorStocks(code) {
  const base = 'https://stock.naver.com/api/stockSecurity/sectors/v2/foreign/USA/' + encodeURIComponent(code) + '/items?';
  async function grab(size, maxPages) {
    const got = [];
    let cursor = '';
    for (let pg = 0; pg < maxPages; pg++) {
      const qs = new URLSearchParams({ sortType: 'marketCap', sortDirection: 'desc', size: String(size), includeOverMarket: 'true' });
      if (cursor) qs.set('cursor', cursor);
      let j = null;
      try { j = await naverJsonGet(base + qs.toString(), 'https://stock.naver.com/', 15000); } catch (_) { j = null; }
      const arr = (j && Array.isArray(j.items)) ? j.items : [];
      if (!arr.length) break;
      for (const it of arr) got.push(it);
      if (!j.hasNext || !j.cursor || j.cursor === cursor) break;
      cursor = j.cursor;
    }
    return got;
  }
  let items = await grab(100, 4);
  if (!items.length) items = await grab(20, 8);
  const out = [], seen = new Set();
  for (const it of items) {
    if (it.itemEndType && it.itemEndType !== 'stock') continue;
    const cd = String(it.symbolCode || '').trim();
    const price = num(it.currentPrice);
    if (!cd || seen.has(cd) || !(price > 0)) continue;
    seen.add(cd);
    out.push({ code: cd, name: String(it.itemName || cd), ex: String(it.exchangeCode || ''), price, pct: num(it.changeRate), value: num(it.tradingValue), cap: num(it.marketCap) });
  }
  return out;
}

/* ═══════════════════════════════════════════════════════════════
   v1.10.3 (site 4.12.41) · 🔥 네이버 테마 264개(자동 확장) + 테마 구성종목·편입 사유
   · GET /themes/kr       — stock.naver.com rankings/v2/domestic/themes (cursor 루프 · size 100 · 무중복·무누락)
                            시총가중 등락률 · 거래대금 · 상승/보합/하락 수 · 주도주(topByChangeRate 상위 2)
                            카테고리 7분류·인기 20 = 아래 코드 매핑(THEME_CATS/THEME_POP) · 매핑에 없는 신설 코드는 industry(산업·소재) 자동 편입
   · GET /themes/kr/{no}  — m.stock.naver.com/api/stocks/theme/{no} (pageSize 100 · 전 페이지 루프 — 100종목 초과 3개 테마 지원)
                            구성 종목 전체 + themeItemInfoMap 편입 사유 매핑
   · 0원 · KV 쓰기 0 — caches.default + isolate 메모리 + 실패 시 Edge stale 폴백(_bak_v1)
   ═══════════════════════════════════════════════════════════════ */
const THEME_CATS = {
  ai: '614,388,545,173,307,536,599,547,533,155,404,393,373,279,9,321,382,33,104,352,390,556,55,619,426,276,608,12,287,41,480,557,405,92,17,529,14,560,302,566,269,586,106,126,576,288,534,234,289,56,28',
  energy: '205,386,188,123,329,401,184,323,191,187,381,559,178,229,180,595,537,152,177,185,176,313,197',
  battery: '362,227,472,64,462,159,500,27,514,446,579,501,449,523,511,332,503,445,167,564,525',
  bio: '175,311,241,376,172,540,436,543,377,513,389,149,597,448,467,493,108,506,470,487,66,174,447,397,468,285,124,546,452',
  defense: '587,200,379,144,99,505,517,584,349',
  finance: '568,567,348,492,571,111,387,582,342,343,31,531,165,489,121,119,325,507,422,151,283,164,482,272,331,497,575,324,8,521,421,398,316,310,139,284',
  industry: '615,112,328,113,392,270,298,154,110,237,592,79,32,44,250,524,30,265,42,488,171,94,483,317,49,600,181,62,166,128,378,98,136,527,18,481,593,322,76,380,591,266,318,400,213,72,326,435,242,504,141,36,59,407,474,297,385,223,13,127,19,384,520,319,330,38,86,581,335,464,48,496,580,206,16,47,90,415,147,417,105,45,52,232,63,204,290,228,82,402,60,170,598,210,585',
};
const THEME_POP = '536,155,307,619,557,426,205,401,187,123,64,472,362,587,144,200,540,582,568,331';
const THEME_CAT_OF = (() => {
  const cat = {};
  for (const k of Object.keys(THEME_CATS)) for (const c of THEME_CATS[k].split(',')) cat[c] = k;
  const pop = {};
  for (const c of THEME_POP.split(',')) pop[c] = 1;
  return { cat, pop };
})();
function themeCatOf(no) { return THEME_CAT_OF.cat[String(no)] || 'industry'; }   /* 매핑에 없는 신설 테마 → 산업·소재 */
function themeTtlMs(kind) {
  const ph = marketPhase();
  if (ph === 'weekend') return 6 * 3600e3;
  if (ph === 'open') return kind === 'detail' ? 120e3 : 60e3;
  return 600e3;              /* 장 마감·개장 전: 10분 */
}
async function krThemesFetch() {
  let items = [];
  const seen = new Set();
  let cursor = '';
  for (let pg = 0; pg < 8; pg++) {
    const qs = new URLSearchParams({ sortType: 'changeRate', sortDirection: 'desc', size: '100', period: 'daily' });
    if (cursor) qs.set('cursor', cursor);
    const j = await naverJsonGet('https://stock.naver.com/api/stockSecurity/rankings/v2/domestic/themes?' + qs.toString(), 'https://stock.naver.com/', 15000);
    const arr = (j && Array.isArray(j.items)) ? j.items : [];
    for (const it of arr) {
      const no = String(it.code || '').trim();
      if (!no || seen.has(no)) continue;
      seen.add(no);
      items.push(it);
    }
    if (!arr.length || !j.hasNext || !j.cursor || j.cursor === cursor) break;
    cursor = j.cursor;
  }
  if (!items.length) throw new Error('kr themes empty');
  return items;
}
function themeLeaders(list) {
  return (Array.isArray(list) ? list : []).slice(0, 2).map((x) => ({ code: nvSym(x.code), name: String(x.name || ''), pct: num(x.value) }));
}
function themeShape(list) {
  const out = [];
  let maxAt = '';
  for (const it of (list || [])) {
    const no = String(it.code || '').trim();
    const name = String(it.name || '');
    if (!no || !name) continue;
    const up = num(it.risingCount), dn = num(it.fallingCount), fl = num(it.unchangedCount);
    const at = String(it.updatedAt || '');
    if (at > maxAt) maxAt = at;
    out.push({
      no, name, cat: themeCatOf(no), pop: THEME_CAT_OF.pop[no] ? 1 : 0,
      pct: num(it.changeRate), value: num(it.totalTradingValue),
      up, dn, fl, total: up + dn + fl,
      leaders: themeLeaders(it.topByChangeRate),
    });
  }
  out.sort((a, b) => (b.pct - a.pct) || (b.value - a.value));
  out.forEach((x, i) => { x.rank = i + 1; });
  out.updatedAt = maxAt;
  return out;
}
async function krThemeDetail(no) {
  let stocks = [], map = {}, info = null, desc = '', total = 0, updatedAt = '';
  for (let pg = 1; pg <= 6; pg++) {
    const j = await naverJSON('/api/stocks/theme/' + encodeURIComponent(no) + '?page=' + pg + '&pageSize=100', 15000);
    if (!j) break;
    if (!info && j.groupInfo) info = j.groupInfo;
    if (!desc && j.themeDescription) desc = String(j.themeDescription);
    const mp = j.themeItemInfoMap;
    if (mp && typeof mp === 'object') for (const k of Object.keys(mp)) if (mp[k]) map[k] = String(mp[k]);
    const arr = Array.isArray(j.stocks) ? j.stocks : [];
    total = num(j.totalCount) || total;
    stocks = stocks.concat(arr);
    if (!arr.length || stocks.length >= total) break;
  }
  const out = [], seen = new Set();
  for (const it of stocks) {
    if (it.stockEndType && it.stockEndType !== 'stock' && it.stockEndType !== 'konex') continue;
    const cd = String(it.itemCode || '').trim();
    if (!cd || seen.has(cd)) continue;
    const price = num(it.closePriceRaw != null ? it.closePriceRaw : it.closePrice);
    if (!(price > 0)) continue;
    const cap = num(it.marketValueRaw != null ? it.marketValueRaw : 0) || (num(it.marketValue) * 1e8);
    const value = num(it.accumulatedTradingValueRaw != null ? it.accumulatedTradingValueRaw : 0) || (num(it.accumulatedTradingValue) * 1e6);
    const ex = String((it.stockExchangeType && it.stockExchangeType.name) || (it.sosok === '1' ? 'KOSDAQ' : 'KOSPI'));
    const at = String(it.localTradedAt || '');
    if (at > updatedAt) updatedAt = at;
    seen.add(cd);
    out.push({ code: cd, name: String(it.stockName || cd), ex, price, pct: num(it.fluctuationsRatio), value, cap, reason: map[cd] || '', at });
  }
  return {
    ok: out.length > 0, src: 'naver', no: String(no), ts: Date.now(), phase: marketPhase(),
    name: String((info && info.name) || ''), desc,
    avgPct: num(info && info.changeRate), up: num(info && info.riseCount), dn: num(info && info.fallCount), flat: num(info && info.steadyCount),
    total: out.length, stocks: out, updatedAt,
  };
}

/* ── 세부 히트맵 (/heatmap/kr · /heatmap/us) ─────────────────────────
   12섹터 × 최대 12종목 = 최대 144종목. 섹터는 거래대금 상위 12개.
   · 미장: sectors/v2/foreign/USA/{code}/items?sortType=marketCap&size=20 (itemEndType==='stock')
   · 국장: m.stock.naver.com/api/stocks/industry/{no}?page=1&pageSize=100 (stockEndType==='stock') */
async function krHeatmapBuild() {
  const ttl = heatTtlMs('kr');
  const raw = await cachedJSON('kr_sectors_raw_v1', ttl, krSectorsFetch);
  const top = sectorShape(raw, 'kr', 'tradingValue', 200).slice(0, HEAT_SECTORS_N);
  /* v1.9.31 · 네이버 업종 종목 목록은 요청마다 순서가 바뀌어 페이지를 이어 받아도 일부 종목(예: 삼성전자)이 빠질 수 있다.
     시가총액 상위 100(KOSPI·KOSDAQ) 조회를 함께 받아, 업종 시총 대표 종목이 목록에 없으면 그 값으로 채워 넣는다(KV 0회 · Edge Cache). */
  const mvMap = {};
  try {
    const [k1, k2] = await Promise.all([
      cachedJSON('kr_mv_top_1', ttl, () => naverJSON('/api/stocks/marketValue/KOSPI?page=1&pageSize=100', 15000)),
      cachedJSON('kr_mv_top_2', ttl, () => naverJSON('/api/stocks/marketValue/KOSDAQ?page=1&pageSize=100', 15000)),
    ]);
    for (const box of [k1, k2]) {
      for (const it of ((box && box.stocks) || [])) {
        const code = String(it.itemCode || '').trim();
        const price = num(it.closePriceRaw != null ? it.closePriceRaw : it.closePrice);
        const cap = num(it.marketValueRaw != null ? it.marketValueRaw : 0) || (num(it.marketValue) * 1e8);
        if (!code || !(price > 0) || !(cap > 0)) continue;
        if (!mvMap[code]) mvMap[code] = { code, name: String(it.stockName || code), ex: String(it.sosok === '1' ? 'KOSDAQ' : 'KOSPI'), price, pct: num(it.fluctuationsRatio), cap, value: 0 };
      }
    }
  } catch (_) {}
  const rs = await poolMap(top, 5, async (sec) => {
    /* v1.9.30 · m.stock 업종 목록은 요청마다 정렬이 달라(등락률순으로 오면 시총 상위 종목이 1페이지 밖으로 밀림) — totalCount 페이지 끝까지 모아 시총순 정렬 */
    let items = [];
    try {
      const base = '/api/stocks/industry/' + encodeURIComponent(sec.code) + '?pageSize=100';
      const p1 = await naverJSON(base + '&page=1', 15000);
      items = (p1 && Array.isArray(p1.stocks)) ? p1.stocks.slice() : [];
      const total = num(p1 && p1.totalCount) || items.length;
      const pageSize = num(p1 && p1.pageSize) || 100;
      const pages = Math.min(4, Math.max(1, Math.ceil(total / pageSize)));
      for (let pg = 2; pg <= pages; pg++) {
        try {
          const pn = await naverJSON(base + '&page=' + pg, 15000);
          if (pn && Array.isArray(pn.stocks)) items = items.concat(pn.stocks);
        } catch (_) {}
      }
    } catch (_) { items = []; }
    const stocks = [];
    const seen = new Set();
    for (const it of items) {
      if (it.stockEndType && it.stockEndType !== 'stock') continue;
      const code = String(it.itemCode || it.stockSymbol || '').trim();
      if (!code || seen.has(code)) continue;
      const price = num(it.closePriceRaw != null ? it.closePriceRaw : it.closePrice);
      if (!(price > 0)) continue;
      const cap = num(it.marketValueRaw != null ? it.marketValueRaw : 0) || (num(it.marketValue) * 1e8);
      const value = num(it.accumulatedTradingValueRaw != null ? it.accumulatedTradingValueRaw : 0) || (num(it.accumulatedTradingValue) * 1e6);
      seen.add(code);
      stocks.push({ code, name: String(it.stockName || code), ex: String(it.sosok === '1' ? 'KOSDAQ' : 'KOSPI'), price, pct: num(it.fluctuationsRatio), value, cap });
    }
    /* v1.9.31 · 목록에서 빠진 업종 시총 대표주(삼성전자 등) 보충 */
    for (const ld of ((sec.leaders && sec.leaders.cap) || [])) {
      const cd = String(ld.code || '').replace(/[^0-9A-Za-z]/g, '');
      if (!cd || seen.has(cd) || !mvMap[cd]) continue;
      seen.add(cd);
      stocks.push(mvMap[cd]);
    }
    stocks.sort((a, b) => b.cap - a.cap);
    return { code: sec.code, name: sec.name, pct: sec.pct, value: sec.value, cap: sec.cap, up: sec.up, dn: sec.dn, stocks: stocks.slice(0, HEAT_STOCKS_PER_SEC) };
  });
  const sectors = rs.filter((s) => s && s.stocks && s.stocks.length);
  let count = 0; for (const s of sectors) count += s.stocks.length;
  /* v1.10.11 · 개장 전에는 네이버가 전 종목 등락률을 0.00% 로 리셋 — '0.00% 평탄'을 실시간처럼 보여주지 않게 표식 */
  const preOpen = marketPhase() === 'pre' && sectors.every((sec) => (sec.stocks || []).every((st) => Math.abs(num(st.pct)) < 1e-9));
  return { ok: sectors.length > 0, src: 'naver', ts: Date.now(), market: 'kr', sectors, count, phase: marketPhase(), preOpen, note: preOpen ? '개장 전 미집계 — 09:00 개장 후 실시간 등락률이 표시돼요' : '' };
}
async function usHeatmapBuild() {
  const ttl = heatTtlMs('us');
  const raw = await cachedJSON('us_sectors_raw_v1', ttl, usSectorsFetch);
  const top = sectorShape(raw, 'us', 'tradingValue', 200).slice(0, HEAT_SECTORS_N);
  const rs = await poolMap(top, 5, async (sec) => {
    const qs = new URLSearchParams({ sortType: 'marketCap', sortDirection: 'desc', size: '20', includeOverMarket: 'true' });
    const j = await naverJsonGet('https://stock.naver.com/api/stockSecurity/sectors/v2/foreign/USA/' + encodeURIComponent(sec.code) + '/items?' + qs.toString(), 'https://stock.naver.com/', 15000);
    const items = (j && Array.isArray(j.items)) ? j.items : [];
    const stocks = [];
    for (const it of items) {
      if (it.itemEndType && it.itemEndType !== 'stock') continue;
      const code = String(it.symbolCode || '').trim();
      const price = num(it.currentPrice);
      if (!code || !(price > 0)) continue;
      const ov = it.overMarketPriceInfo || null;
      stocks.push({ code, name: String(it.itemName || code), ex: String(it.exchangeCode || ''), price, pct: num(it.changeRate), value: num(it.tradingValue), cap: num(it.marketCap),
        over: (ov && num(ov.currentPrice) > 0) ? { status: String(ov.overMarketStatus || ''), pct: num(ov.changeRate), price: num(ov.currentPrice) } : null });
    }
    stocks.sort((a, b) => b.cap - a.cap);
    return { code: sec.code, name: sec.name, pct: sec.pct, value: sec.value, cap: sec.cap, up: sec.up, dn: sec.dn, stocks: stocks.slice(0, HEAT_STOCKS_PER_SEC) };
  });
  const sectors = rs.filter((s) => s && s.stocks && s.stocks.length);
  let count = 0; for (const s of sectors) count += s.stocks.length;
  return { ok: sectors.length > 0, src: 'naver', ts: Date.now(), market: 'us', sectors, count, phase: usMarketPhase(nyParts()).phase };
}

/* ── v1.10.7 · 🗺️ 히트맵 트랙 2 — 가벼운 가격·등락률 덧칠 (/heatmap/quotes/{kr|us}) ───────────
   구조(섹터·종목·시총·한국어명)는 트랙 1(/heatmap/{mkt}, 15분 캐시) 그대로 두고,
   여기서는 현재가·등락률만 한 번의 배치 호출로 가볍게 덧칠한다(Edge Cache 8초 · KV 0).
   · 국장: polling.finance.naver.com/api/realtime/domestic/stock/{코드,코드,…} — 144종목 1회(~1초)
   · 미장: quote.cnbc.com restQuote — 137심볼 1회(~0.3초) · change_pct는 "-4.60%" 문자열
   · 응답 quotes: { 코드: [현재가, 등락률%] } — 144종목 약 4KB. */
async function heatQuotesBuild(mkt, struct) {
  const codes = [], seen = new Set();
  for (const s of ((struct && struct.sectors) || [])) {
    for (const x of (s.stocks || [])) {
      const c = String(x && x.code || '').trim();
      if (c && !seen.has(c)) { seen.add(c); codes.push(c); }
    }
  }
  if (!codes.length) return { ok: false, error: 'no structure', quotes: {} };
  const quotes = {};
  if (mkt === 'kr') {
    const url = 'https://polling.finance.naver.com/api/realtime/domestic/stock/' + codes.join(',');
    const r = await fetch(url, { headers: { 'user-agent': NAVER_UA, accept: 'application/json', referer: 'https://m.stock.naver.com/' } });
    if (!r.ok) throw new Error('naver polling ' + r.status);
    const j = await r.json();
    for (const d of ((j && j.datas) || [])) {
      const code = String(d.itemCode || '').trim();
      if (!code) continue;
      const p = num(d.closePrice != null ? d.closePrice : d.closePriceRaw);
      if (!(p > 0)) continue;
      let pc = Math.abs(num(d.fluctuationsRatio != null ? d.fluctuationsRatio : d.fluctuationsRatioRaw));
      const cmp = String((d.compareToPreviousPrice && d.compareToPreviousPrice.code) || '');
      if (cmp === '4' || cmp === '5') pc = -pc;       /* 4·5=하락 · 3=보합 · 1·2=상승 */
      else if (cmp === '3') pc = 0;
      quotes[code] = [p, pc];
    }
    return { ok: Object.keys(quotes).length > 0, src: 'naver-polling', quotes };
  }
  const url = 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
    encodeURIComponent(codes.join('|')) + '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';
  const r = await fetch(url, { headers: { 'user-agent': NAVER_UA, accept: 'application/json' } });
  if (!r.ok) throw new Error('cnbc ' + r.status);
  const j = await r.json();
  const raw = j && j.FormattedQuoteResult && j.FormattedQuoteResult.FormattedQuote;
  const list = Array.isArray(raw) ? raw : (raw ? [raw] : []);
  for (const q of list) {
    if (!q || q.code !== 0) continue;
    const p = num(q.last);
    if (!(p > 0)) continue;
    const pc = num(String(q.change_pct == null ? '' : q.change_pct).replace('%', ''));
    quotes[String(q.symbol || '').trim()] = [p, pc];
  }
  return { ok: Object.keys(quotes).length > 0, src: 'cnbc', quotes };
}

/* ═══════════════════════════════════════════════════════════════
   v1.9.28 · KRX 정규장 종가 캐시 — 네이버 closePrice 는 NXT 애프터마켓(20:00) 뒤
   NXT 최종가라, KRX 정규장 종가(stck_clpr)를 KIS 일별에서 받아 코드별로 모아 둔다.
   · app.js 는 /stocks/kr · /kis/trend/stock · /krx/close 로 이 값을 받아
     정규장 마감 뒤 'KRX 정규장 종가'와 'NXT 애프터마켓 최종가'를 나눠 보여준다.
   · 1회 요청에서 KIS 호출을 너무 많이 하지 않게 최대 KRX_FILL_MAX 종목만 채운다. */
/* v1.10.11 · 키 v2 — v1 맵에 12/23 SK하이닉스 NXT 애프터 최종가(1,187,000원)가 KRX 정규장 종가로 섞여 들어가
   리포트·상세·일봉이 모두 오염됐다(실제 KRX 종가 1,177,000원 -0.42%). 새 키로 비우고 KIS 일별(stck_clpr)만으로 다시 채운다. */
const KRX_CLOSE_KV = 'krx_close_v2';
const KRX_FILL_MAX = 12;
function krxPrevWeekday(ymd) {
  let y = ymd;
  for (let i = 0; i < 12; i++) {
    y = shiftYmd(y, -1);
    const w = new Date(Date.UTC(+y.slice(0, 4), +y.slice(4, 6) - 1, +y.slice(6, 8))).getUTCDay();
    if (w !== 0 && w !== 6) break;
  }
  return y;
}
/* 가장 최근에 끝난 평일 거래일(휴장은 모름) — 15:40 전이면 전 거래일 */
function krxExpectedDate() {
  const p = kstParts();
  const w = new Date(Date.UTC(+p.ymd.slice(0, 4), +p.ymd.slice(4, 6) - 1, +p.ymd.slice(6, 8))).getUTCDay();
  if (w === 0) return krxPrevWeekday(krxPrevWeekday(p.ymd));
  if (w === 6) return krxPrevWeekday(p.ymd);
  return p.mins < 15 * 60 + 40 ? krxPrevWeekday(p.ymd) : p.ymd;
}
const KRX_MEM = globalThis.__mlKrxMem || (globalThis.__mlKrxMem = { at: 0, map: null, miss: {} });
async function krxCloseLoad(env) {
  if (KRX_MEM.map && Date.now() - KRX_MEM.at < 30000) return KRX_MEM;
  /* v1.10.26 · D1 우선 → KV 폴백 */
  let v = await kvD1FirstJson(env, KRX_CLOSE_KV, 7 * 86400);
  if (!v || typeof v !== 'object' || !v.map) v = { map: {}, miss: {} };
  KRX_MEM.map = v.map; KRX_MEM.miss = v.miss || {}; KRX_MEM.at = Date.now();
  return KRX_MEM;
}
async function krxCloseSave(env, m) {
  m.at = Date.now();
  const payload = { map: m.map, miss: m.miss, ts: Date.now() };
  const ok = await d1kvPut(env, KRX_CLOSE_KV, payload, 7 * 86400);
  if (ok) return;
  try { if (env.KIS_KV) await env.KIS_KV.put(KRX_CLOSE_KV, JSON.stringify(payload), { expirationTtl: 7 * 86400 }); } catch (_) {}
}
async function krxClosePut(env, code, p, d, prev) {
  code = String(code || '').trim(); p = num(p); d = String(d || '').replace(/[^0-9]/g, '').slice(0, 8);
  if (!/^[0-9A-Za-z]{6}$/.test(code) || !(p > 0) || d.length !== 8) return false;
  const m = await krxCloseLoad(env);
  const cur = m.map[code];
  if (cur && cur.p === p && cur.d === d) return false;
  m.map[code] = { p, d, prev: num(prev) > 0 ? num(prev) : (cur && cur.prev ? cur.prev : null) };
  delete m.miss[code];
  await krxCloseSave(env, m);
  return true;
}
/* 지정 코드 중 비었거나 오래된 것만 KIS 일별(stck_clpr)로 채운다 — 최대 KRX_FILL_MAX 종목 */
async function krxCloseFill(env, codes) {
  const m = await krxCloseLoad(env);
  const exp = krxExpectedDate();
  const now = Date.now();
  const todo = [];
  for (const c of (codes || [])) {
    const code = String(c || '').trim();
    if (!/^[0-9A-Za-z]{6}$/.test(code) || todo.includes(code)) continue;
    const e = m.map[code];
    if (e && e.p > 0 && e.d >= exp) continue;
    if (now - (m.miss[code] || 0) < 30 * 60 * 1000) continue;
    todo.push(code);
    if (todo.length >= KRX_FILL_MAX) break;
  }
  if (!todo.length) return 0;
  let n = 0;
  for (let i = 0; i < todo.length; i += 4) {
    const chunk = todo.slice(i, i + 4);
    const res = await Promise.all(chunk.map((code) => kisStockDaily(env, code, 14).catch(() => null)));
    res.forEach((r, j) => {
      const code = chunk[j];
      const rows = (r && r.rows) || [];
      if (rows.length && rows[0].c > 0) {
        m.map[code] = { p: rows[0].c, d: String(rows[0].d || ''), prev: rows[1] ? rows[1].c : null };
        delete m.miss[code];
        n++;
      } else {
        m.miss[code] = Date.now();
      }
    });
  }
  await krxCloseSave(env, m);
  return n;
}
/* 워밍 대상 — 대표 국내주식 + /stocks/kr 캐시 목록(거래대금 상위 120종) */
const KRX_WARM_BASE = ['005930', '000660', '005380', '000270', '035420', '035720', '068270', '086520', '042700'];
async function krxWarmCodes() {
  const out = KRX_WARM_BASE.slice();
  try {
    const hit = await edgeGetJsonAny(STK_KR_KV_KEY);
    const list = (hit && Array.isArray(hit.list)) ? hit.list.slice().sort((a, b) => (b.value || 0) - (a.value || 0)) : [];
    for (const x of list) { if (out.length >= 130) break; if (x && x.code && !out.includes(x.code)) out.push(x.code); }
  } catch (_) {}
  return out;
}

/* ── /poll · 1일 1투표 + 한줄 의견 ────────────────────────────── */
const POLL_Q = '내일 코스피, 오른다 vs 내린다';
const POLL_COMMENT_MAX = 80;
const POLL_NICK_MAX = 12;
const POLL_COMMENTS_KEEP = 30;
const POLL_IDS_MAX = 3000;
const POLL_SPAM = [
  /(https?:\/\/|www\.|[a-z0-9-]+\.(com|net|kr|io|co|me|ly|gl)\b)/i,
  /(카톡|카카오톡|텔레그램|텔레방|디스코드|오픈채팅|리딩방|선물방|수익인증|대출|광고|홍보|상담|문의)/i,
  /01[016789][^0-9]?\d{3,4}[^0-9]?\d{4}/,
  /[<>]/,                                        // HTML 태그 자체를 막는다(저장형 XSS 원천 차단)
  /j\s*a\s*v\s*a\s*s\s*c\s*r\s*i\s*p\s*t\s*:/i,
  /(script|iframe|onerror|onload|alert\s*\(|document\.|window\.)/i,
  /&(lt|gt|#60|#62|#x3c|#x3e);/i,
];
const memPoll = {};   // KV 가 없을 때의 최소 동작
/* 짧은 시간 연타 도배 방지 — IP 기준 60초에 5회까지 (워커 인스턴스 메모리 기준) */
const memPost = {};
const POLL_POST_WINDOW = 60 * 1000;
const POLL_POST_MAX = 5;
function pollRateOk(ip) {
  const key = hash32('ip:' + String(ip || 'anon'));
  const now = Date.now();
  const cur = memPost[key];
  if (!cur || now - cur.t > POLL_POST_WINDOW) { memPost[key] = { n: 1, t: now }; return true; }
  cur.n += 1;
  return cur.n <= POLL_POST_MAX;
}
/* KV 쪽 카운터 — 요청이 여러 워커 인스턴스로 흩어져도 1분 5회 제한이 유지된다.
   한도 초과 뒤에는 KV 쓰기를 멈춰 무료 쓰기 한도를 태우지 않는다. */
/* v4.8.31b · KV 다이어트 — 분당 요청 제한 카운터를 KV 에 쓰지 않고 인메모리(globalThis)로만 센다. */
const memPollRate = globalThis.__mlPollRate || (globalThis.__mlPollRate = new Map());
async function pollRateOkKV(env, ip) {
  try {
    const bucket = Math.floor(Date.now() / 60000);
    const key = hash32('ip:' + String(ip || 'anon')) + '_' + bucket;
    const n = (memPollRate.get(key) || 0) + 1;
    memPollRate.set(key, n);
    if (memPollRate.size > 2000) {
      const cut = bucket - 2;
      for (const k of Array.from(memPollRate.keys())) { if (num(k.slice(k.lastIndexOf('_') + 1)) < cut) memPollRate.delete(k); }
    }
    return n <= POLL_POST_MAX;
  } catch (_) { return true; }
}
const pollKeyOf = (d) => 'poll_' + d;
function pollSanitize(v, max) {
  return String(v == null ? '' : v)
    .replace(/[\u0000-\u001f\u007f]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, max);
}
function pollSpammy(s) {
  if (!s) return false;
  for (const re of POLL_SPAM) if (re.test(s)) return true;
  if (/(.)\1{6,}/.test(s)) return true;         // ㅋㅋㅋㅋㅋㅋㅋ 같은 도배
  return false;
}
function pollShape(st, d, clientId) {
  const up = num(st.up), down = num(st.down);
  const total = up + down;
  const idh = clientId ? hash32(clientId) : '';
  return {
    ok: true, date: d.slice(0, 4) + '-' + d.slice(4, 6) + '-' + d.slice(6, 8), ymd: d, question: POLL_Q,
    up, down, total,
    upPct: total ? Math.round((up / total) * 1000) / 10 : 0,
    downPct: total ? Math.round((down / total) * 1000) / 10 : 0,
    comments: (Array.isArray(st.comments) ? st.comments : []).slice(0, POLL_COMMENTS_KEEP),
    myVote: idh && st.ids && st.ids[idh] ? st.ids[idh] : null,
    ts: Date.now(),
  };
}
async function pollLoad(env, d) {
  /* v1.10.26 · D1 우선 → KV 폴백 */
  let kv = null;
  try { kv = await kvD1FirstJson(env, pollKeyOf(d), 7 * 86400); } catch (_) {}
  /* D1/KV 가 정본. 못 읽었을 때만 이 인스턴스 메모리로 버틴다
     (메모리 값을 우선하면 저장소에서 지운 값이 되살아난다) */
  const pick = kv || memPoll[d] || null;
  const st = pick && typeof pick === 'object' ? pick : {};
  return { v: 1, d, up: num(st.up), down: num(st.down), comments: Array.isArray(st.comments) ? st.comments : [], ids: st.ids && typeof st.ids === 'object' ? st.ids : {}, at: num(st.at) };
}
/* v4.12.81 · KV put 절감 — 개미놀이터 투표 1표당 KV.put 1회 → 메모리 최신 상태는 매번, KV 쓰기는 같은 날 20초에 최대 1회(값은 항상 최신) */
const pollPutAt = new Map();
async function pollSave(env, st) {
  st.at = Date.now();
  st.total = st.up + st.down;
  memPoll[st.d] = st;
  if (env.DB || env.KIS_KV) {
    const last = pollPutAt.get(st.d) || 0;
    if (Date.now() - last < 20000) return;   /* 20초 안 재쓰기 생략(메모리 memPoll 이 최신) */
    pollPutAt.set(st.d, Date.now());
    const ok = await d1kvPut(env, pollKeyOf(st.d), st, 7 * 86400);
    if (!ok) { try { if (env.KIS_KV) await env.KIS_KV.put(pollKeyOf(st.d), JSON.stringify(st), { expirationTtl: 7 * 86400 }); } catch (_) {} }
  }
}

/* ── v4.8.28 · 🎡 개미 놀이터 — 🔥 실시간 한줄 대나무숲 ───────────────
   GET  /plaza/posts?clientId=…                 → 최근 30개 (공지 고정 먼저 · 최신 순)
   POST /plaza/posts {text, nick, clientId}     → 새 글 (120자 · 15초 쿨타임 · HTML 거부)
   POST /plaza/react {id, type:'like'|'lol'|'cry'|'fire', clientId} → 4감정 독립 복수 토글 (v4.8.30)
   POST /plaza/admin/verify {pin}               → PIN 검증(시크릿 PLAZA_ADMIN_PIN) → { ok, token } (v4.8.30)
   POST /plaza/admin/delete {id, token}         → 관리자 글 영구 삭제 (v4.8.30)
   POST /plaza/admin/pin {id, token, pinned}    → 관리자 공지 고정/해제 (v4.8.30)
   저장은 KIS_KV 'plaza_v1' 하나(최근 30개 유지, 30일 보존).
   ⚠️ 관리자 PIN 은 공개 코드에 절대 적지 않는다 — Worker Secret PLAZA_ADMIN_PIN 만 읽는다. */
const PLAZA_KEY = 'plaza_v1';
const PLAZA_MAX = 30;
const PLAZA_TEXT_MAX = 120;
const PLAZA_NICK_MAX = 14;
const PLAZA_COOLDOWN = 15 * 1000;
const PLAZA_RX = ['like', 'lol', 'cry', 'fire'];   // v4.8.29 · 👍 좋아요 · 😂 ㅋㅋ · 😭 ㅠ · 🔥 가즈아
const memPlaza = new Map();      // hash → 마지막 글 시각(ms) — KV 없거나 인스턴스가 나뉠 때의 1차 방어
/* ── v4.8.31b · KV 쓰기 한도 소진(HTTP 429 · 10048) 대비 — KV + Edge Cache 백업 동시 저장 ──
   KV 무료 일일 쓰기 한도를 다 쓰면 KV.put 이 실패한다. 그때도 사용자 글이 사라지지 않도록
   같은 데이터를 Edge Cache(kvbackup:{key})에도 함께 저장하고, 읽을 때는 at(저장시각)이 더 새로운 쪽을 쓴다.
   (평소에는 KIS_KV 가 정본 — 한도가 풀리면 다음 저장부터 자동으로 KV 에도 다시 기록된다.) */
async function kvLoadShared(env, key) {
  /* v1.10.26 · D1(kv_store) 우선 → KV → Edge 백업 → gmem 중 at 이 가장 최신인 값 */
  let kv = null;
  try { kv = await kvD1FirstJson(env, key, 30 * 86400); } catch (_) {}
  /* 백업은 인메모리(gmem)보다 Cache API 사본을 우선 읽는다 — 다른 isolate 가 쓴 최신본을 보기 위해 */
  let bak = null;
  const cache = edgeStore();
  if (cache) {
    try {
      const hit = await cache.match(edgeReq('kvbackup:' + key));
      if (hit) { const d = await hit.json(); if (d && typeof d === 'object') bak = d; }
    } catch (_) {}
  }
  const gm = gmemPeek('kvbackup:' + key);
  const cands = [kv, bak && bak.data, gm && gm.data].filter((x) => x && typeof x === 'object');
  if (!cands.length) return null;
  let best = cands[0];
  for (const c of cands) if (num(c.at) > num(best.at)) best = c;
  return best;
}
async function kvSaveShared(env, key, st, opts) {
  const ttl = (opts && opts.expirationTtl) ? opts.expirationTtl : 0;
  /* v1.10.26 · D1 쓰기 우선(무료 10만/일) — D1 불가 시에만 KV 폴백 */
  let ok = await d1kvPut(env, key, st, ttl);
  if (!ok && env.KIS_KV) { try { await env.KIS_KV.put(key, JSON.stringify(st), opts); ok = true; } catch (_) { ok = false; } }
  try { await edgePutJson('kvbackup:' + key, { at: num(st.at) || Date.now(), data: st }, 10 * 86400); } catch (_) {}
  return ok;
}
async function plazaLoad(env) {
  let st = null;
  try { st = await kvLoadShared(env, PLAZA_KEY); } catch (_) {}
  if (!st || typeof st !== 'object') st = {};
  return {
    v: 1,
    posts: Array.isArray(st.posts) ? st.posts.filter((p) => p && typeof p === 'object').slice(0, PLAZA_MAX) : [],
    rx: st.rx && typeof st.rx === 'object' ? st.rx : {},
    cd: st.cd && typeof st.cd === 'object' ? st.cd : {},
    at: num(st.at),
  };
}
async function plazaSave(env, st) {
  st.at = Date.now();
  /* 최근 30개만 남기고, 잘린 글의 리액션 기록도 함께 정리 */
  st.posts = st.posts.slice(0, PLAZA_MAX);
  const ids = new Set(st.posts.map((p) => p.id));
  for (const k of Object.keys(st.rx)) if (!ids.has(k)) delete st.rx[k];
  /* v4.8.31b · 15초 쿨타임 시각을 상태에 함께 보관(다른 isolate·Edge 백업에서도 공유) — 1시간 지난 기록은 청소 */
  if (st.cd && typeof st.cd === 'object') {
    for (const h of Object.keys(st.cd)) if (st.at - num(st.cd[h]) > 3600 * 1000) delete st.cd[h];
  }
  await kvSaveShared(env, PLAZA_KEY, st, { expirationTtl: 30 * 86400 });
}
function plazaSanitize(v, max) {
  return String(v == null ? '' : v)
    .replace(/[\u0000-\u001f\u007f]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, max);
}
function plazaId() {
  return 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
}
/* 15초 쿨타임 — IP 와 브라우저(clientId) 둘 다 검사한다. 남은 초를 돌려준다(0 = 통과).
   v4.8.31b · KV 다이어트 — 별도 KV 키를 쓰지 않고 상태(st.cd) + 인메모리(memPlaza)로 공유한다. */
async function plazaCooldown(env, keys, st) {
  const now = Date.now();
  let wait = 0;
  for (const k of keys) {
    if (!k) continue;
    const m = memPlaza.get(k);
    if (m && now - m < PLAZA_COOLDOWN) wait = Math.max(wait, Math.ceil((PLAZA_COOLDOWN - (now - m)) / 1000));
    const s = st && st.cd ? num(st.cd[hash32(k)]) : 0;
    if (s && now - s < PLAZA_COOLDOWN) wait = Math.max(wait, Math.ceil((PLAZA_COOLDOWN - (now - s)) / 1000));
  }
  return wait;
}
async function plazaStamp(env, keys, st) {
  const now = Date.now();
  for (const k of keys) {
    if (!k) continue;
    memPlaza.set(k, now);
    if (st) { if (!st.cd || typeof st.cd !== 'object') st.cd = {}; st.cd[hash32(k)] = now; }
  }
}
/* v4.8.30 · 내가 누른 감정 — 문자열(v4.8.29 이전 단일 선택) · 배열 · 맵 모두 허용 */
function plazaMineOf(v) {
  if (!v) return [];
  if (typeof v === 'string') return PLAZA_RX.includes(v) ? [v] : [];
  if (Array.isArray(v)) return PLAZA_RX.filter((k) => v.indexOf(k) >= 0);
  if (typeof v === 'object') return PLAZA_RX.filter((k) => !!v[k]);
  return [];
}
function plazaPostOut(p, mine) {
  return {
    id: p.id, nick: p.nick, text: p.text, ts: num(p.ts), pin: !!p.pin,
    like: Math.max(0, num(p.like)), lol: Math.max(0, num(p.lol)),
    cry: Math.max(0, num(p.cry)), fire: Math.max(0, num(p.fire)), mine: plazaMineOf(mine),
  };
}

/* ── v4.8.30 · 🛡️ 대나무숲 관리자 — PIN 은 Worker Secret PLAZA_ADMIN_PIN 에만 있다 ──
   토큰 = 'pa1.<만료 ms>' + '.' + HMAC-SHA256(PIN 파생 키, 서명). PIN 이 바뀌면 이전 토큰은 모두 무효. */
const PLAZA_ADMIN_TTL = 12 * 3600 * 1000;
const PLAZA_ADMIN_FAIL_MAX = 8;          /* 10분에 8회 틀리면 잠시 차단 */
function plazaB64u(buf) {
  const u = new Uint8Array(buf);
  let s = '';
  for (let i = 0; i < u.length; i++) s += String.fromCharCode(u[i]);
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
async function plazaAdminKey(env) {
  const pin = String(env.PLAZA_ADMIN_PIN || '');
  if (!pin) return null;
  return crypto.subtle.importKey('raw', new TextEncoder().encode('ml-plaza-admin:' + pin),
    { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
}
async function plazaAdminSign(env) {
  const key = await plazaAdminKey(env);
  if (!key) return null;
  const exp = Date.now() + PLAZA_ADMIN_TTL;
  const payload = 'pa1.' + exp;
  const sig = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(payload));
  return { token: payload + '.' + plazaB64u(sig), exp };
}
async function plazaAdminCheck(env, token) {
  if (!token || !env.PLAZA_ADMIN_PIN) return false;
  const parts = String(token).split('.');
  if (parts.length !== 3 || parts[0] !== 'pa1') return false;
  const exp = num(parts[1]);
  if (!(exp > Date.now())) return false;
  const key = await plazaAdminKey(env);
  if (!key) return false;
  const sig = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(parts[0] + '.' + parts[1]));
  return plazaB64u(sig) === parts[2];
}
function plazaPinEq(a, b) {
  const x = String(a == null ? '' : a), y = String(b == null ? '' : b);
  if (!x || !y || x.length !== y.length) return false;
  let d = 0;
  for (let i = 0; i < x.length; i++) d |= x.charCodeAt(i) ^ y.charCodeAt(i);
  return d === 0;
}
/* v4.8.31b · KV 다이어트 — 관리자 PIN 실패 카운터도 인메모리(globalThis)로 10분간 막는다 */
const memAdminFail = globalThis.__mlAdminFail || (globalThis.__mlAdminFail = new Map());
async function plazaAdminFail(env, ip, add) {
  const k = hash32('ip:' + (ip || ''));
  const now = Date.now();
  try {
    const cur = memAdminFail.get(k);
    const alive = cur && now - cur.t < 600 * 1000;
    if (add) {
      const n = (alive ? cur.n : 0) + 1;
      memAdminFail.set(k, { n, t: alive ? cur.t : now });
      if (memAdminFail.size > 2000) memAdminFail.clear();
      return n;
    }
    if (add === false) { memAdminFail.delete(k); return 0; }
    return alive ? cur.n : 0;
  } catch (_) { return 0; }
}

/* ── v4.8.31b · 🕯️ 개미놀이터 '기도매매 전광판' — 주식·코인 개미들의 기도 제목 광장 ────────
   GET  /prayer/list?clientId=…              → 최신 30개 (각 항목에 amen 수 · 내가 아멘 눌렀는지 mine)
   POST /prayer/add {text, nick, clientId}   → 새 기도 (120자 · 15초 쿨타임 · HTML/링크 차단)
   POST /prayer/amen {id, clientId}          → 🙏 아멘 토글 (누른 사람 hash 기록 · 중복 불가)
   POST /prayer/admin/delete {id, token}     → 관리자 삭제 (대나무숲과 같은 PLAZA_ADMIN_PIN 서명 토큰)
   저장은 KIS_KV 'prayer_v1' 하나(최근 30개 유지, 30일 보존) — 영구 보존 대상이라 KV 유지. */
const PRAYER_KEY = 'prayer_v1';
const PRAYER_MAX = 30;
const PRAYER_TEXT_MAX = 120;
const PRAYER_NICK_MAX = 14;
const PRAYER_COOLDOWN = 15 * 1000;
const memPrayer = new Map();      // hash → 마지막 기도 시각(ms) — 15초 쿨타임
async function prayerLoad(env) {
  let st = null;
  try { st = await kvLoadShared(env, PRAYER_KEY); } catch (_) {}
  if (!st || typeof st !== 'object') st = {};
  return {
    v: 1,
    items: Array.isArray(st.items) ? st.items.filter((p) => p && typeof p === 'object' && p.id).slice(0, PRAYER_MAX) : [],
    amens: st.amens && typeof st.amens === 'object' ? st.amens : {},
    cd: st.cd && typeof st.cd === 'object' ? st.cd : {},
    at: num(st.at),
  };
}
async function prayerSave(env, st) {
  st.at = Date.now();
  st.items = st.items.slice(0, PRAYER_MAX);
  const ids = new Set(st.items.map((p) => p.id));
  for (const k of Object.keys(st.amens)) {
    if (ids.has(k)) continue;
    /* v4.9.4 · 시드 기도 아멘은 최근 24시간 이벤트 것만 남긴다 */
    const sm = /^ps([0-9a-z]+)$/.exec(k);
    if (sm) {
      const ts = parseInt(sm[1], 36);
      if (Number.isFinite(ts) && st.at - ts <= PRAYER_SEED_MAX_AGE + 3600 * 1000) continue;
    }
    delete st.amens[k];
  }
  if (st.cd && typeof st.cd === 'object') {
    for (const h of Object.keys(st.cd)) if (st.at - num(st.cd[h]) > 3600 * 1000) delete st.cd[h];
  }
  await kvSaveShared(env, PRAYER_KEY, st, { expirationTtl: 30 * 86400 });
}
function prayerId() {
  return 'pr' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
}
function prayerMine(v) { return !!v; }
function prayerOut(p, mine) {
  return {
    id: p.id, nick: p.nick, text: p.text, ts: num(p.ts),
    amen: Math.max(0, num(p.amen)), mine: prayerMine(mine),
  };
}
function prayerCooldown(keys, st) {
  const now = Date.now();
  let wait = 0;
  for (const k of keys) {
    if (!k) continue;
    const m = memPrayer.get(k);
    if (m && now - m < PRAYER_COOLDOWN) wait = Math.max(wait, Math.ceil((PRAYER_COOLDOWN - (now - m)) / 1000));
    /* v4.8.31b · 상태(st.cd)에도 기록해 다른 isolate·Edge 백업에서도 15초 쿨타임이 유지되게 */
    const s = st && st.cd ? num(st.cd[hash32(k)]) : 0;
    if (s && now - s < PRAYER_COOLDOWN) wait = Math.max(wait, Math.ceil((PRAYER_COOLDOWN - (now - s)) / 1000));
  }
  return wait;
}
function prayerStamp(keys, st) {
  const now = Date.now();
  for (const k of keys) {
    if (!k) continue;
    memPrayer.set(k, now);
    if (st) { if (!st.cd || typeof st.cd !== 'object') st.cd = {}; st.cd[hash32(k)] = now; }
  }
}

/* ── v4.9.7 · 🤝 기도 목록 자연 참여 — 15~45분 불규칙 간격(결정적 해시) 시드 기도 + 시간대별 찐 개미 90종 + 아멘 자연 성장 ──
   (v4.9.7: 모범생·AI 같은 건전 문구 전부 폐기 → 분노/난폭·엉뚱·현타·절박이 섞인 날것 문구와 이상한 닉네임으로 전면 교체.
    PRAYER_SEED_VER 을 해시 키에 섞어 배포 즉시 모든 시드의 문구·닉 매핑이 새 풀 기준으로 바뀐다.)
   · KV 에 저장하지 않는다(읽을 때 합성) → KV 쓰기 0. /prayer/list 가 최근 기도가 뜸할 때만 합쳐 보여준다.
   · 하루(KST) 안에서 15~45분 간격의 이벤트 시각을 결정적 해시로 정해 두고, 그 시각이 지난 기도만 보여준다
     → 3시간 일괄 교체 없이 '한 개씩' 자연스럽게 새 기도가 올라온다.
   · 시드 id 는 'ps' + 이벤트 시각(ms, 36진수). 아멘은 기존 st.amens 에 기록하고(사람 아멘은 그대로 유지)
     기본 아멘 수는 글이 올라온 경과 시간에 따라 1 → 3 → 7 → 14 … 로 자라는 결정 곡선을 더한다. */
const PRAYER_SEED_VER = 'v4118';
const PRAYER_SEED_MIN_GAP = 15 * 60 * 1000;
const PRAYER_SEED_MAX_GAP = 45 * 60 * 1000;
const PRAYER_SEED_MAX_AGE = 24 * 3600 * 1000;   // 최근 24시간 이벤트까지만 노출
const PRAYER_SEED_POOLS = {
  /* v4.9.9q · 날것 닉네임(숫자·영문 막침·자모/오타·일상 단어) 60% 이상 + 찐 개미 주식 닉 소수
     · 글도 기도·주식뿐 아니라 쓸데없는 일상 잡담·아무 말·테스트 글이 절반 가까이 섞인다
       (한 사람이 귀찮아서 막 친 것 같은 종토방/단톡방 느낌 — NPC·시드 풀 모두 같은 감성) */
  /* 00~06 · 새벽 */
  dawn: {
    nicks: ['28478', '0000', '새벽반고정출석', '0912', '1', '한강물온도체크중', '55', '4821', '99층주민', '9910', '7777', '존버정신령', 'Dhshsjdjs', 'asdfgh', 'xX존버맨Xx', 'qwer82', 'dkssud', '전세금올인함', 'kkk', 'ㅁㄴㅇㄹ', '모니터끄는여자', 'ㅇㅇ', 'ㅋㅋㅋ', '삼성전자노예', '음', '잠온다', '내계좌파란불', '배고파', '졸림', '물타기장인'],
    texts: [
      '잠이 안 온다',
      '주님 오늘 하한가 맞으면 저 진짜 웁니다 살려주십쇼',
      '1',
      '새벽인데 눈만 말똥말똥 미장 언제 끝나요 ㅠ',
      'ㅇㅇ',
      '잠이 안 와서 기도하는데 계좌 생각만 나요 제발 도와주세요',
      '나만 이거 뜨냐',
      '야간 미장에서 물리는 꿈을 꿨는데 현실이었습니다',
      '테스트',
      '외인들아 새벽인데 일 좀 하고 자라 진짜',
      '아무말',
      '어제 꿈에 붉은 돼지 두 마리 나왔는데 오늘 상한가 가나요',
      'ㅁㄴㅇㄹ',
      '지금 고양이한테 매수 버튼 누르게 했는데 기분 쎄함',
      '지금 몇시지',
      '밤새 차트 봤더니 눈만 아프고 계좌는 그대로네요',
      '내일 늦잠 자야지',
      '하루하루 감사하며 살게 해주세요 계좌도 플러스면 더 감사',
      'ㅋㅋㅋ',
      '새벽에 깨서 비트코인 확인하는 제가 한심해요 근데 또 봅니다',
      '밤에 치킨 먹고 싶다',
      '주님 제가 왜 여기서 샀을까요 알려주세요',
      '이 시간에 누가 있냐',
      '시장에 나쁜 놈들만 너무 많습니다 다 정리해 주세요',
      '폰 보다가 밤새겠다',
      '저 계좌에다 향 좀 태워 주실 분 계신가요',
      '아 심심해',
      '새벽에 손절 버튼 누를 용기 주세요 아니면 그냥 잠이라도',
      '유튜브 보다 잠깐 왔음',
      '아직 안 오른 종목만 골라서 사는 병에 걸렸어요',
      '이거 뭐임',
      '오늘은 제발 꿈에서 본 숫자대로 움직여 주세요',
      'ㅎㅎㅎ',
      '새벽 기도 중인데 배가 너무 고파요 라면 사주세요',
      '배고파서 라면 끓였다',
      '이번 한 주도 버티게 해주세요 진짜 이번 주까지만',
      '새벽에 깨버렸네',
      '주님 새벽 세 시에 알림 울리게 해놓은 제 잘못입니다 죄송합니다',
      '오늘 밤엔 일찍 잘 수 있겠지',
      '내일 시초가만 보고 바로 잘게요 제발 초록으로',
    ],
  },
  /* 06~11 · 아침 */
  morn: {
    nicks: ['3736618283', '8282', '손절못하는병걸림', '1234', '3939', '제육볶음전문가', '1212', 'zxcv', '세력다나와', 'test123', 'aaa', '매수버튼고장남', 'hello99', 'jkl', '내일은양전이지', '규ㅗ너런', 'ㅅㄷㄴㅅ', '떡상가즈아', 'ㄱㄱ', 'ㅎㅎ', '공매도저격수', 'ㅇㅋ', '커피', '월급루팡개미', '월요일', '버스', '출근보다장중독', '지하철', '밥먹자', '직장인주식러'],
    texts: [
      '아 월요일 오지마',
      '아 내 손가락을 잘라야지 이걸 왜 풀매수했냐 ㅡㅡ',
      '커피 3잔째',
      '출근길 지하철에서 차트 보다 지하철 지나쳤습니다 주님',
      '이거 신기하네',
      '세력 양아치들아 내 돈 다 토해내라 진짜',
      '출근하기 싫다',
      '모니터 끄면 손실 아님 수고하세요',
      '지하철 만석이다',
      '장 열기도 전에 손이 떨려서 커피 잡기 힘드네요',
      '아 침대에서 못 나오겠다',
      '오늘 점심 제육 먹으면 오후장 양전함 반박 안 받음',
      '버스 놓쳤다',
      '사장님 저랑 결혼하실래요 대주주 되고 싶어요',
      '오늘도 출근이다',
      '이번 달 카드값만 막게 해주세요 아멘 ㅠㅠ',
      '점심 뭐 먹지',
      '출근하자마자 화장실에서 차트 보는 저를 용서해 주세요',
      '앱 이쁘네',
      '오늘 개장하자마자 급등하면 제발 제 종목도 같이 가게 해주세요',
      '출근길에 심심해서 들어옴',
      '기관이랑 외인들아 밥은 먹었냐 이제 좀 사라',
      '커피 값 아깝다',
      '주문 실수로 산 종목이 제일 잘 간다고요? 진짜요?',
      '지하철에서 졸고 있다',
      '본전 오면 진짜 계좌 지우고 성실히 일할게요 제발',
      '오늘 날씨 어때',
      '아침부터 빨간불만 보고 있으면 눈이 침침합니다',
      '아침부터 배고프다',
      '오늘은 뇌동매매 안 합니다 진짜 안 합니다 세 번째 약속',
      '지각할 뻔했다',
      '주님 오늘 상한가 하나만 제발 내 손에 쥐어 주세요',
      '누가 커피 사줘',
      '알람 맞춰 놓고 못 일어난 제가 벌써 진했습니다',
      '오늘은 좀 일찍 왔다',
      '개장 전에 마음이 벌써 지갑을 열고 있습니다 막아 주세요',
      '지하철 광고가 더 재밌다',
      '출근길에 이거 보면서 손절할 용기 주세요',
      '출근길 지옥철이다',
      '개장 종소리만 들어도 심장이 벌렁거립니다',
    ],
  },
  /* 11~16 · 낮 */
  day: {
    nicks: ['1010', '2002', '적금깨고옴', '7474', '33', '비트코인노예', 'werty', 'asdf', '오늘도라면각', 'qwerty', 'zzz', '고점판독기', 'ㅂㅂ', 'ㄴㄴ', '계좌가결혼함', 'ㅏㅏ', '오호', '쉿조용히사자', '김', '이', '내가왜샀지', '박', '제육', '달빛차트감시자', '치킨', '민초', '치킨값날림', '점심', '라면', '오늘상한가각'],
    texts: [
      '점심 제육',
      '누가 물량 폭탄 던졌냐 나와라 ㅡㅡ',
      '화장실 가고싶다',
      '공매도 친 놈들 평생 양말 한쪽씩만 없어져라',
      '누구 있음?',
      '점심 제육 먹으러 갔다가 계좌 확인하고 밥맛 떨어졌어요',
      '점심 시간 언제 오냐',
      '치킨값 아껴서 물탔는데 치킨 서른 마리 증발함 ㅋ',
      '졸리다',
      '오후장에는 주님도 모니터 끄고 계실 수도 있다고 생각해요',
      '오후 2시는 너무 졸려',
      '손절선이 안 보여요 안경을 써야 하나요',
      '밖에 비 온다',
      '뇌동매매 참긴 했는데 손이 떨려서 타자도 못 치겠음',
      '커피 또 마심',
      '회사 화장실에서 계좌 보지 않게 해주세요 제발',
      '간식 먹고 싶다',
      '세력들아 점심 먹고 오후에 좀 밀어 올려라 부탁이다',
      '집 가고 싶다',
      '오늘 고점에서 샀는데 제가 혹시 신기하신분?',
      '오늘 날씨 좋다',
      '점심값 아끼려고 김밥 먹고 계좌에 넣었는데 김밥값도 날아감',
      '점심 뭐 먹었어요',
      '어머니 죄송합니다 적금 깼습니다 본전만 오게 해주세요',
      '테스트 글 지워주세요',
      '주님 이 시간에 회사 일은 안 잡히고 차트만 잘 보입니다',
      '점심 먹고 졸려 죽겠다',
      '제가 산 종목만 유독 안 오르는 이유가 있나요 하늘님이여',
      '오후 일하기 싫다',
      '동료한테 삼성전자 샀다고 했는데 얼굴 볼 자신이 없어요',
      '아이스커피 마시고 싶다',
      '오후 2시만 되면 마음이 급해지는 병 좀 고쳐 주세요',
      '점심값 비싸다',
      '오늘은 정말 상한가 간다고 꿈에서 들었습니다',
      '편의점 삼각김밥 먹었다',
      '아 점심에 코드 빼먹고 샀다 진짜 내 손가락 누가 좀 잡아줘',
      '오늘은 오후가 길다',
      '오후장에 이거 들고 있으면 점심도 소화가 안 됩니다',
      '배부르니 졸리다',
      '점심시간 끝나기 5분 전이 제일 바쁩니다 차트 보느라',
    ],
  },
  /* 16~20 · 저녁 */
  eve: {
    nicks: ['990', '5566', '물린자들의왕', '2486', 'abc123', '장마감이두렵다', 'wow', 'hmm', '개미는뭐든지함', 'okok', 'ㅋㅋ', '내계좌개미지옥', 'ㅎ', 'ㄷㄷ', '고점에서만삼', 'ㅠㅠ', 'ㅈㅈ', '상투의신', '칼퇴', '퇴근', '하락방어회장', '집', '비옴', '떡락전문가', '추워', '고양이', '고인물개미', '오늘', '내일', '올인원계좌'],
    texts: [
      '밖 개추움',
      '장 마감하니까 진짜 아무것도 안 하고 멍때리게 되네요',
      '오늘 저녁 삼겹살',
      '99층 구조대 언제 오나요 겨울이라 춥습니다',
      '퇴근하고 싶다',
      '아 오늘 또 고점 잡았습니다 저는 고점 수납기입니다',
      '퇴근길이다',
      '퇴근길에 계좌 열었다가 지하철에서 조용히 울었습니다',
      '편의점 가야지',
      '외인들아 퇴근 전에 좀 사고 가지 그래',
      '유튜브 보고 있다',
      '오늘 수익 난 사람은 제발 치킨 한 마리만 사주세요',
      '집 가서 쉬어야지',
      '주식은 사랑이 아니라 인내라던데 저는 아직 짝사랑 중입니다',
      '오늘 하루도 수고했다',
      '오늘 밤은 계좌 안 보고 편하게 자기를 결심했습니다 세 번째',
      '저녁 뭐 먹지',
      '가족들한테 몇 달째 뭐 샀는지 말도 못 했습니다',
      '퇴근길 버스 앉았다',
      '어머니 용서하세요 적금 깬 게 오늘이 마지막입니다 아마',
      '밖에 바람 분다',
      '세력 뭐하냐 일 안 하고 퇴근은 일찍 하냐',
      '오늘 저녁은 라면',
      '이걸 왜 샀을까 이걸 왜 여태 들고 있을까',
      '근처에 치킨집 있나',
      '퇴근하고 치킨 먹을 돈도 없게 해주셔서 감사합니다 진짜',
      '퇴근하니 배고프다',
      '이번 주는 꼭 본전 오면 좋겠습니다 그것도 안 되나요',
      '집에 가면 아무것도 안 할 거다',
      '오늘 산 종목 내일 상한가 가면 좋겠는데 요즘 꿈이 이상해요',
      '내일 뭐 입지',
      '저녁에 계좌 보는 습관 끊게 해주세요 대신 아침에만 보게',
      '오늘 야근한다',
      '내일은 진짜 매매 안 합니다 계획표에 적어 놨습니다',
      '드라마 볼 시간이다',
      '아 배고파 밥 먹고 다시 차트 봐야지',
      '저녁에 산책 가야지',
      '퇴근하고 차트 열었다가 바로 닫았습니다',
      '이제 퇴근한다',
      '오늘 수익률 보고 저녁 메뉴 바꿨습니다',
    ],
  },
  /* 20~24 · 밤 */
  night: {
    nicks: ['123', 'rlaehd', '매도버튼없음', 'qlalf', 'abc', '수익금은전세', 'ttt', 'ccc', '코인도물림', 'ㅇㄹㅇㄹ', 'ㅂㅇ', '한강물안들어감', 'ㅅㅂ', 'ㅁㅊ', '치킨한마리만', 'ㅇㅈ', 'ㄹㅇ', '우량주인줄알았어', '나', '너', '아침부터파란불', '심심', '고구마', '퇴사는없다', '사과', '밥', '월급날이좋아', '외인에게뺏김', '기관나가라', '세력출근해라'],
    texts: [
      '치킨 시킬까 말까',
      '미장 열기 전에 마음 단단히 먹었는데 벌써 흔들립니다',
      '배고프다 뭐먹지',
      '밤에 차트 자꾸 보는 저를 치료해 주세요 주님',
      '졸리다 집에가고싶다',
      '오늘 밤은 미국장 보고 일찍 잘 수 있게 해주세요',
      '내일 뭐 하지',
      '나스닥아 제발 저를 구해 다오 진짜로',
      '불 끄고 자야지',
      '미장에서 물린 사람 여기 있습니다 손 좀 들어요',
      '배달비가 아깝다',
      '잠들기 전에 내일 상한가 종목 미리 알려 주시면 안 되나요',
      '야식 뭐 먹지',
      '밤엔 계좌 잊고 자라고 해놓고 저는 또 봅니다',
      '넷플릭스 뭐 볼까',
      '비트코인 밤에 꼭 움직이라고 하던데 저는 왜 반대로만',
      '오늘 하루 끝났다',
      '미장 세력들도 사람이냐 좀 예의를 지켜라',
      '겨울이라 춥다',
      '주님 내일 아침에 열리는 순간 제 종목이 먼저 튀게 해주세요',
      '이불 밖은 위험하다',
      '지금 잠들면 내일 매수 기회 놓칠 것 같아서 못 자겠어요',
      '내일 아침 뭐 먹지',
      '야간에 뭐가 자꾸 빠지는데 저만 빠지나요',
      '잠은 언제 오나',
      '오늘 밤엔 폰 뒤집어 놓고 자겠다고 했는데 이미 들었습니다',
      '누워서 폰 보는 중',
      '아내한테 계좌 보여줄까 봐 무섭습니다 제발',
      '가습기 켰다',
      '달이 밝으니 제 계좌도 좀 밝아졌으면 좋겠어요',
      '오늘 저녁은 제육',
      '오늘 밤에는 악몽 말고 상한가 꿈 꾸게 해주세요',
      '치킨 쿠폰 남았다',
      '내일은 다르겠지 하면서 또 산다 나는 진짜 바보인가 봐',
      '배달 어플 켰다 끈다',
      '세력들아 밤에 몰래 팔지 마라 지켜보고 있다',
      '설거지 해야 한다',
      '미장 밤새 보느라 내일 출근 어쩌지',
      '내일 출근하기 싫다',
      '오늘 밤은 진짜 계좌 안 보고 잡니다',
    ],
  },
};
/* v4.11.8 · 🗓 KST 주말(토·일) 전용 시드 문구 — 장이 안 열렸는데 평일 장중 멘트가 올라오지 않게
   주말엔 24/7 코인·월요일 갑·일상 멘트만 쓴다. 닉네임은 기존 시간대 풀 그대로. */
const PRAYER_SEED_WEEKEND = {
  "dawn": [
    "토요일 새벽인데 왜 깨있지",
    "주말이라 코인만 보네",
    "내일 장 열리기 전에 기도함",
    "월요일 갭상 제발",
    "새벽에 비트코인 확인하는 제가 한심해요 근데 또 봅니다",
    "주말엔 미장도 쉬는 거 아니었나요",
    "코인 숏/롱 눈치게임",
    "이 시간에 코인 보는 사람 나뿐이냐",
    "토요일 새벽에 잠이 안 온다",
    "주말 밤새 차트 보고 눈만 아프다",
    "월요일 시초가가 걱정된다",
    "아 심심해",
    "치킨 먹고 싶다",
    "내일은 늦잠 자야지",
    "가족 밥 먹고 옴",
    "코인도 떨어지네 주말인데",
    "ㅋㅋㅋ",
    "테스트",
    "야식 뭐 먹지",
    "아무말",
    "잠이 안 와서 기도하는데 코인 생각만 나요",
    "주님 주말인데 계좌는 왜 이러나요",
    "내일 일요일인데 뭐 하지",
    "주말 내내 비트코인만 보는 중",
    "비트코인 밤에 꼭 움직이던데 저는 왜 반대로만",
    "누구 있음?",
    "유튜브 보다 잠깐 왔음",
    "새벽에 손절 버튼 누를 용기 주세요 아니면 그냥 잠이라도",
    "주말 아침에 일찍 깨는 병 있어요",
    "폰 보다가 밤새겠다"
  ],
  "morn": [
    "토요일인데 왜 깨있지",
    "주말이라 코인만 보네",
    "아침부터 비트코인 보고 있다",
    "월요일 갭상 제발",
    "주말 아침 치킨 먹고 누워있다",
    "가족 밥 먹고 옴",
    "내일 장 열리기 전에 기도함",
    "토요일 아침에 일어나니 할 게 없다",
    "주말엔 계좌 볼 일 없는데 자꾸 봄",
    "커피 3잔째",
    "주말인데 알람이 안 꺼져 있다",
    "주말엔 폰만 보게 된다",
    "내일 일요일엔 뭐 하지",
    "코인 숏/롱 눈치게임",
    "일요일 저녁 벌써 월요병",
    "주ㅁ… 아니 주말이다",
    "아무말",
    "주말 아침엔 제육 먹어야지",
    "토요일 오전부터 차트 보는 나",
    "주님 월요일 갭상으로 시작하게 해주세요",
    "배고프다",
    "주말이라 시장 쉬는 거 맞지?",
    "코인은 주말에도 돌아가서 좋다",
    "ㅇㅇ",
    "누가 커피 사줘",
    "주말에 괜히 깬 것 같다",
    "아침에 일어나니 미장도 쉬고 있다",
    "점심 뭐 먹지",
    "ㅇㅋ",
    "아 침대에서 못 나오겠다"
  ],
  "day": [
    "주말이라 코인만 보네",
    "치킨 먹고 누워있다",
    "가족 밥 먹고 옴",
    "주말 낮엔 아무것도 안 한다",
    "내일 장 열리기 전에 기도함",
    "월요일 갭상 제발",
    "점심 제육",
    "코인 숏/롱 눈치게임",
    "주말인데 왜 폰만 보지",
    "낮잠 자야지",
    "주말엔 주식 쉬는 게 맞는데 손이 근질",
    "월요일 시초가가 걱정된다",
    "토요일인데 집에만 있다",
    "애들아 주말에 뭐 하냐",
    "ㅋㅋㅋ",
    "배부르니 졸리다",
    "누구 있음?",
    "주말에 코인 떨어지면 월요일은 어쩌나",
    "주말엔 가족들이랑 시간 보내야지",
    "아 심심해",
    "주말엔 거래량 없어서 코인도 잠잠하네",
    "테스트",
    "내일 일요일 저녁엔 벌써 월요병",
    "주말 낮잠 최고",
    "점심 뭐 먹었어요",
    "비트코인 주말에도 흔들리네",
    "가족이랑 밥 먹고 왔다",
    "잠온다",
    "커피 또 마심",
    "집 가고 싶다"
  ],
  "eve": [
    "가족 밥 먹고 옴",
    "주말 저녁 치킨 먹고 누워있다",
    "일요일 저녁 벌써 월요병",
    "주말이라 코인만 보네",
    "내일 장 열리기 전에 기도함",
    "월요일 갭상 제발",
    "오늘 저녁 삼겹살",
    "주말 저녁엔 드라마 봐야지",
    "저녁 뭐 먹지",
    "아 일요일 밤은 길다",
    "주말이 끝나간다",
    "월요일 시초가가 걱정된다",
    "코인 숏/롱 눈치게임",
    "주말 밤새 코인 보느라 내일 출근 어쩌지",
    "오늘 하루도 수고했다",
    "주말 저녁 산책 가야지",
    "아 월요일 오지마",
    "내일은 진짜 계좌 안 봅니다",
    "주말에 차트 안 보려고 했는데 벌써 열었다",
    "ㅋㅋㅋ",
    "주말인데 퇴근길이다",
    "가족들이랑 저녁 먹었다",
    "주말 저녁엔 폰 내려놓아야지",
    "아 심심해",
    "치킨 시킬까 말까",
    "테스트",
    "주말 끝나기 전에 비트코인 좀 올라라",
    "내일 뭐 하지",
    "ㅇㅇ",
    "이번 주도 수고했다"
  ],
  "night": [
    "일요일 저녁 벌써 월요병",
    "내일 장 열리기 전에 기도함",
    "월요일 갭상 제발",
    "주말이라 코인만 보네",
    "치킨 먹고 누워있다",
    "코인 숏/롱 눈치게임",
    "주말 밤은 길다",
    "내일 시초가만 보고 바로 잘게요 제발 초록으로",
    "미장 열기 전에 마음 단단히 먹었는데 벌써 흔들립니다",
    "내일은 월요일이다 꼭 갭상으로",
    "밤에 차트 자꾸 보는 저를 치료해 주세요 주님",
    "가족 밥 먹고 옴",
    "야식 뭐 먹지",
    "넷플릭스 뭐 볼까",
    "주말 내내 비트코인만 보는 중",
    "월요일 시초가가 걱정된다",
    "지금 잠들면 내일 매수 기회 놓칠 것 같아서 못 자겠어요",
    "아 일요일 밤은 길다",
    "주말 끝났다",
    "주말이라 그런지 코인 거래량이 없다",
    "내일 아침 뭐 먹지",
    "잠은 언제 오나",
    "ㅋㅋㅋ",
    "테스트",
    "잠들기 전에 내일 상한가 종목 미리 알려 주시면 안 되나요",
    "월요일 갭상 기도 올립니다",
    "배달비가 아깝다",
    "겨울이라 춥다",
    "내일 진짜 월요일이냐",
    "오늘 밤은 진짜 계좌 안 보고 잡니다"
  ]
};
function prayerSeedHash(s) {
  let h = 0x9e3779b1 >>> 0;
  const str = String(s);
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d) >>> 0;
    h = (h + (h << 7)) >>> 0;
    h = (h ^ (h >>> 11)) >>> 0;
  }
  return h >>> 0;
}
function prayerSeedDayStart(now) {
  return Math.floor((now + 9 * 3600 * 1000) / 86400000) * 86400000 - 9 * 3600 * 1000;
}
/* [fromMs, toMs) 사이의 결정적 스케줄 이벤트 시각 — 하루마다 15~45분 간격(해시)으로 정해진다 */
function prayerSeedEvents(fromMs, toMs) {
  const out = [];
  let day = prayerSeedDayStart(fromMs);
  let guard = 0;
  while (day <= toMs && guard < 5) {
    let t = day, i = 0;
    while (i < 120) {
      const h = prayerSeedHash('prayer-sched-' + day + '-' + i);
      const gap = PRAYER_SEED_MIN_GAP + (h % (PRAYER_SEED_MAX_GAP - PRAYER_SEED_MIN_GAP + 1));
      t += gap;
      if (t >= day + 86400000) break;
      if (t >= fromMs && t < toMs) out.push(t);
      i++;
    }
    day += 86400000; guard++;
  }
  return out;
}
function prayerSeedBucket(ts) {
  const h = ((ts + 9 * 3600 * 1000) % 86400000) / 3600000;
  if (h < 6) return 'dawn';
  if (h < 11) return 'morn';
  if (h < 16) return 'day';
  if (h < 20) return 'eve';
  return 'night';
}
function prayerSeedDOW(ts) { return (Math.floor((ts + 9 * 3600 * 1000) / 86400000) + 4) % 7; }   /* 0=일 … 6=토 (KST) */
function prayerSeedOf(ts) {
  const bucket = prayerSeedBucket(ts);
  const basePool = PRAYER_SEED_POOLS[bucket] || PRAYER_SEED_POOLS.day;
  const dow = prayerSeedDOW(ts);
  const wkTexts = (dow === 0 || dow === 6) ? PRAYER_SEED_WEEKEND[bucket] : null;   /* v4.11.8 · 주말엔 주말 문구만 */
  const texts = (wkTexts && wkTexts.length) ? wkTexts : basePool.texts;
  const nicks = basePool.nicks;
  const day = prayerSeedDayStart(ts);
  /* v4.9.7 · 같은 날 같은 시간대의 이벤트 순번만큼 풀을 돌려 쓴다 → 하루 안에서 문구·닉이 겹치지 않는다
     (해시 % 길이 방식은 30개 목록에서 같은 문구가 붙어 나와 봇처럼 보였다) */
  let idx = 0;
  try {
    const evs = prayerSeedEvents(day, day + 86400000);
    let n = 0;
    for (let i = 0; i < evs.length; i++) {
      if (prayerSeedBucket(evs[i]) !== bucket) continue;
      if (evs[i] === ts) { idx = n; break; }
      n++;
    }
  } catch (_) {}
  const offT = prayerSeedHash('prayer-seed-text-' + PRAYER_SEED_VER + '-' + day + '-' + bucket) % texts.length;
  const offN = prayerSeedHash('prayer-seed-nick-' + PRAYER_SEED_VER + '-' + day + '-' + bucket) % nicks.length;
  const text = texts[(offT + idx) % texts.length];
  const nick = nicks[(offN + idx) % nicks.length];
  return { id: 'ps' + ts.toString(36), nick, text, ts };
}
/* 시드 아멘 자연 성장 곡선 — 글이 올라온 뒤 경과한 분(min)에 따라 1 → 2 → 4 … 글마다 제각각,
   글마다 상한 4~9개(사람 셋이 눌러준 정도)에서 자연스럽게 멈춘다. */
function prayerSeedAmenCap(seedKey) { return 4 + (prayerSeedHash('prayer-cap-' + seedKey) % 6); }
function prayerSeedAmen(ts, now) {
  const mins = Math.max(0, (now - ts) / 60000);
  const h = prayerSeedHash('prayer-amen-' + ts);
  const cap = prayerSeedAmenCap(ts);                /* 4 ~ 9 */
  const f = 0.55 + ((h % 1000) / 1000) * 0.85;      /* 글마다 다른 성장 배율 0.55 ~ 1.40 */
  const grow = Math.floor(Math.pow(mins, 0.62) * 0.34 * f);
  return Math.max(1, Math.min(cap, 1 + Math.max(0, grow)));
}
/* v4.9.5 · 실제 유저 기도글 자연 아멘 — 사람이 한 명씩 누르는 것처럼 +1 씩 불규칙 간격으로,
   글마다 4~9개까지만 붙는다(그 위는 진짜 사람 아멘이 올린다). KV 쓰기 0 · id·작성시각으로 결정적. */
function prayerNaturalBonus(id, ts, now) {
  const t0 = num(ts), n0 = now === undefined ? Date.now() : num(now);
  if (!(t0 > 0) || !(n0 > t0)) return 0;
  const mins = (n0 - t0) / 60000;
  const cap = prayerSeedAmenCap('real-' + String(id));
  const h = prayerSeedHash('prayer-nat-' + String(id) + '-' + t0);
  let at = 0, got = 0;
  for (let i = 1; i <= cap; i++) {
    const jit = 0.62 + (((h >>> ((i * 3) % 27)) % 100) / 100) * 0.8;   /* 간격마다 ± */
    at += (1.5 + Math.pow(i, 1.9) * 0.52) * jit;
    if (mins >= at) got = i;
  }
  return got;
}
function prayerSeedById(id, now) {
  const m = /^ps([0-9a-z]+)$/.exec(String(id || ''));
  if (!m) return null;
  const ts = parseInt(m[1], 36);
  if (!Number.isFinite(ts) || ts <= 0) return null;
  if (ts > now || now - ts > PRAYER_SEED_MAX_AGE) return null;
  /* 이 시각이 실제로 15~45분 간격 스케줄의 이벤트인지 확인 */
  if (!prayerSeedEvents(ts, ts + 1).length) return null;
  const s = prayerSeedOf(ts);
  s.amen = prayerSeedAmen(ts, now);
  return s;
}
function prayerSeedsNow(now) {
  const evs = prayerSeedEvents(now - PRAYER_SEED_MAX_AGE, now + 1);
  const out = [];
  for (let i = 0; i < evs.length; i++) {
    const ts = evs[i];
    if (ts > now) continue;
    const s = prayerSeedOf(ts);
    s.amen = prayerSeedAmen(ts, now);
    out.push(s);
  }
  return out;
}

/* ── /translate · 해외 뉴스 한글 번역 ─────────────────────────── */
const TR_MAX_ITEMS = 15;
const TR_MAX_CHARS = 3500;      // 요청 1회에 묶는 원문 길이 (URL 길이·구글 한도 보호)
let trLastAt = 0;               // 구글 호출 간격 — 같은 IP 로 몰아치면 429 가 온다
let trDownUntil = 0;            // 모두 429 면 잠시 구글을 건너뛰고 MyMemory 로 간다
/* 구글 공개 번역 경로 — 호스트마다 한도가 따로 잡히는 경우가 있어 번갈아 쓴다.
   (clients5 는 클라우드플레어 egress 에서 403/429 가 잦아 맨 뒤로 둔다) */
const TR_VARIANTS = [
  { name: 'gtx', kind: 'single', url: 'https://translate.googleapis.com/translate_a/single' },
  { name: 'gtxwww', kind: 'single', url: 'https://translate.google.com/translate_a/single' },
  { name: 'gtxkr', kind: 'single', url: 'https://translate.google.co.kr/translate_a/single' },
  { name: 'clients5', kind: 'multi', url: 'https://clients5.google.com/translate_a/t' },
];
/* 영어 원문인지 — 이 판정으로 sl 을 'en' 으로 못 박아, 한국어로 오인해 원문이 그대로 돌아오는 일을 막는다 */
function mostlyLatin(s) {
  const lat = (String(s).match(/[A-Za-z]/g) || []).length;
  const han = (String(s).match(/[\uac00-\ud7a3]/g) || []).length;
  return lat > 20 && lat > han * 3;
}
function gtxText(j) {
  const segs = Array.isArray(j) && Array.isArray(j[0]) ? j[0] : [];
  let text = '';
  for (const s of segs) if (s && s[0]) text += s[0];
  return text;
}
async function trThrottle(gap) {
  const now = Date.now();
  const wait = Math.max(0, trLastAt + (gap || 450) - now);
  trLastAt = now + wait;
  if (wait) await new Promise((r) => setTimeout(r, wait));
}
async function trFetch(url, timeout) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeout || 9000);
  try {
    const r = await fetch(url, {
      signal: ctl.signal,
      headers: { 'user-agent': RANK_UA, accept: '*/*', 'accept-language': 'ko-KR,ko;q=0.9' },
    });
    const txt = await r.text();
    if (!r.ok || !txt || txt.trim().startsWith('<')) throw new Error('http ' + r.status);
    return JSON.parse(txt);
  } finally { clearTimeout(timer); }
}
async function trTry(variant, items, tl) {
  const clean = items.map((s) => String(s || '').replace(/\r?\n+/g, ' ').trim());
  const q = clean.join('\n');
  await trThrottle(180);
  if (variant.kind === 'multi') {
    const qs = new URLSearchParams({ client: 'dict-chrome-ex', sl: 'auto', tl });
    for (const s of clean) qs.append('q', s);
    const j = await trFetch(variant.url + '?' + qs.toString());
    const rows = Array.isArray(j) ? j : [];
    if (rows.length !== clean.length) throw new Error('shape ' + rows.length);
    const out = rows.map((x) => (Array.isArray(x) ? String(x[0] == null ? '' : x[0]) : String(x == null ? '' : x)));
    if (!out.some(Boolean)) throw new Error('empty');
    return out;
  }
  const j = await trFetch(variant.url + '?' +
    new URLSearchParams({ client: 'gtx', sl: 'en', tl, dt: 't', q }).toString());
  const text = gtxText(j);
  if (!text) throw new Error('empty');
  if (clean.length === 1) return [text.trim()];
  const parts = text.split(/\n+/).map((x) => x.trim()).filter(Boolean);
  if (parts.length === clean.length) return parts;
  /* 줄 수가 달라지면 에러로 버리지 않고 절반씩 쪼개어 재시도 (1건씩은 무조건 성공) */
  if (clean.length > 1) {
    const mid = Math.ceil(clean.length / 2);
    const left = await trTry(variant, clean.slice(0, mid), tl);
    const right = await trTry(variant, clean.slice(mid), tl);
    return left.concat(right);
  }
  return [text.trim()];
}
/* Cloudflare Workers AI (m2m100) — 구글이 429 로 막힐 때 키 없이 쓰는 폴백. 품질은 구글보다 낮다. */
async function trWorkersAI(env, items) {
  if (!env || !env.AI) throw new Error('no ai');
  const out = [];
  for (const s of items) {
    if (!s.trim()) { out.push(''); continue; }
    const r = await env.AI.run('@cf/meta/m2m100-1.2b', { text: s.slice(0, 900), source_lang: 'en', target_lang: 'ko' });
    const t = r && (r.translated_text || r.translations && r.translations[0] && r.translations[0].text);
    if (!t) throw new Error('ai empty');
    out.push(String(t));
  }
  return out;
}
/* v4.12.50 · Workers AI 문단 병렬 — 문단 8개를 순서대로 1..2초씩 기다려 번역이 7초 넘게 걸리던 것을 동시 호출로 단축 */
async function trWorkersAIParallel(env, items) {
  if (!env || !env.AI) throw new Error('no ai');
  const out = await Promise.all(items.map(async (s0) => {
    const s = String(s0 || '');
    if (!s.trim()) return '';
    let lastE = null;
    for (let a = 0; a < 2; a++) {
      try {
        const r = await env.AI.run('@cf/meta/m2m100-1.2b', { text: s.slice(0, 900), source_lang: 'en', target_lang: 'ko' });
        const t = r && (r.translated_text || r.translations && r.translations[0] && r.translations[0].text);
        if (t) return String(t);
      } catch (e) { lastE = e; }
    }
    throw lastE || new Error('ai empty');
  }));
  if (!out.some((x) => String(x || '').trim())) throw new Error('ai empty');
  return out;
}
/* v4.12.50 · 번역 D1 장기 캐시 — 한 번 번역한 문단 묶음은 모든 사용자에게 즉시(재호출 0)
   실패해도 번역 자체는 Edge/메모리 캐시로 계속 동작한다. */
let TR_DB_READY = false;
async function trDbEnsure(env) {
  if (!env || !env.DB || TR_DB_READY) return !!(env && env.DB);
  try {
    await env.DB.prepare('CREATE TABLE IF NOT EXISTS translate_cache (k TEXT PRIMARY KEY, v TEXT NOT NULL, ts INTEGER NOT NULL)').run();
    TR_DB_READY = true; return true;
  } catch (_) { return false; }
}
async function trDbGet(env, key) {
  if (!env || !env.DB) return null;
  if (!TR_DB_READY) await trDbEnsure(env);
  try {
    const row = await env.DB.prepare('SELECT v, ts FROM translate_cache WHERE k=?1').bind(key).first();
    if (!row || Date.now() - num(row.ts) > 7 * 86400 * 1000) return null;
    const d = JSON.parse(row.v);
    return (d && d.ok) ? d : null;
  } catch (_) { return null; }
}
async function trDbSet(env, key, d) {
  if (!env || !env.DB || !d || !d.ok) return;
  if (!TR_DB_READY) await trDbEnsure(env);
  try {
    await env.DB.prepare('INSERT INTO translate_cache (k, v, ts) VALUES (?1, ?2, ?3) ON CONFLICT(k) DO UPDATE SET v=?2, ts=?3').bind(key, JSON.stringify(d), Date.now()).run();
  } catch (_) {}
}
/* MyMemory — 구글 경로가 전부 막혔을 때의 마지막 시도 (영어→한국어) */
async function trMyMemory(items) {
  const out = [];
  for (const s of items) {
    if (!s.trim()) { out.push(''); continue; }
    await trThrottle(250);
    const j = await trFetch('https://api.mymemory.translated.net/get?' +
      new URLSearchParams({ q: s.slice(0, 480), langpair: 'en|ko' }).toString(), 8000);
    const t = j && j.responseData && j.responseData.translatedText;
    if (!t || /QUERY LENGTH LIMIT|INVALID|MYMEMORY WARNING|PLEASE SELECT/i.test(t) || (j && j.quotaFinished)) {
      throw new Error('bad');
    }
    out.push(String(t));
  }
  return out;
}
/* 문단 배열 → 번역 배열.
   영어 문단만 구글에 보내고(연속된 영어 문단은 한 번에), 이미 한국어인 문단은 그대로 둔다.
   구글 공개 엔드포인트는 연속 호출에 429 를 주므로 요청 수를 최소로 유지한다. */
async function translateTexts(texts, tl, env) {
  const src = texts.map((t) => pollSanitize(t, 4000));
  const out = new Array(src.length).fill('');
  const errs = [];
  const chunks = [];
  let cur = [], len = 0;
  for (let i = 0; i < src.length; i++) {
    if (!src[i]) continue;
    const add = src[i].length + 1;
    if (cur.length && len + add > TR_MAX_CHARS) { chunks.push(cur); cur = []; len = 0; }
    cur.push(i); len += add;
  }
  if (cur.length) chunks.push(cur);
  let usedSrc = '';
  for (const idxs of chunks) {
    /* 문단을 '영어 / 비영어' 덩어리로 묶는다 */
    const groups = [];
    let g = null, gLatin = null;
    for (const i of idxs) {
      const isLat = mostlyLatin(src[i]);
      if (!g || isLat !== gLatin) { g = []; gLatin = isLat; groups.push({ latin: isLat, idxs: g }); }
      g.push(i);
    }
    for (const grp of groups) {
      if (!grp.latin) { for (const i of grp.idxs) out[i] = src[i].trim(); continue; }
      const items = grp.idxs.map((i) => src[i]);
      let got = null;
      const gtxV = TR_VARIANTS[0];
      const multiV = TR_VARIANTS[TR_VARIANTS.length - 1];
      /* v4.12.50 · 429 로 막힌 구글을 3초 기다렸다 재시도하던 것을 없앴다.
         구글을 먼저 4초 한도로 1번만(429면 이 isolate 에서 5분간 건너뛰고) → 실패 시
         Workers AI(문단 병렬) 와 clients5 를 동시에 레이스해 먼저 오는 쪽으로 — 실측 7.7s → 1~2s대. */
      const gtxDown = Date.now() < trDownUntil;
      if (!gtxDown) {
        try { got = { arr: await trTry(gtxV, items, tl), mode: gtxV.name }; }
        catch (e) {
          const m = String((e && e.message) || e);
          errs.push(gtxV.name + ':' + m.slice(0, 30));
          if (/429/.test(m)) trDownUntil = Date.now() + 5 * 60 * 1000;
        }
      }
      if (!got) {
        const races = [];
        races.push(trWorkersAIParallel(env, items).then((arr) => ({ arr, mode: 'cf-ai' })).catch((e) => { errs.push('cf-ai:' + String((e && e.message) || e).slice(0, 30)); return null; }));
        if (!gtxDown) races.push(trTry(multiV, items, tl).then((arr) => ({ arr, mode: multiV.name })).catch((e) => { errs.push(multiV.name + ':' + String((e && e.message) || e).slice(0, 30)); return null; }));
        const rr = await Promise.all(races);
        got = rr.find(Boolean) || null;
      }
      if (!got) {
        try { got = { arr: await trMyMemory(items), mode: 'mymemory' }; }
        catch (e) { errs.push('mymemory:' + String((e && e.message) || e).slice(0, 30)); }
      }
      if (got) {
        usedSrc = got.mode;
        for (let k = 0; k < grp.idxs.length; k++) out[grp.idxs[k]] = String(got.arr[k] == null ? '' : got.arr[k]).trim();
      }
    }
  }
  return { translated: out, src: usedSrc, inputs: src, errs: Array.from(new Set(errs)).slice(0, 3) };
}

/* ══════════════════════════════════════════════════════════════════
   v1.7.0 · 💬 AI 증시 비서 — Cloudflare Workers AI (무료 · 키 없음 · 한도 0)
   ─ 프론트가 실시간으로 모은 팩트(contextData)만 근거로 자연어 답변을 만든다.
   ─ 모델은 한국어가 자연스러운 무료 모델을 순서대로 시도하고, 성공한 모델을 기억한다.
   ─ 실패·한도 초과면 즉시 { ok:false, fallback:true } — 프론트가 자기 팩트 카드로 답한다.
   ══════════════════════════════════════════════════════════════════ */
/* 2026-12-18 계정에서 실제 동작을 확인한 순서.
   · qwen2.5 계열은 이 계정에 없고(5007), llama-3.1-8b(비 fast)는 폐기(5028)됐다.
   · mistral-small 이 한국어 문장·숫자 인용이 가장 자연스러웠고(≈2초),
     llama-3.3-70b 는 2순위, llama-3.1-8b-fast 는 마지막 안전망(≈0.4초). */
const AI_MODELS = [
  '@cf/mistralai/mistral-small-3.1-24b-instruct',
  '@cf/meta/llama-3.3-70b-instruct-fp8-fast',
  '@cf/meta/llama-4-scout-17b-16e-instruct',
  '@cf/meta/llama-3.1-8b-instruct-fast',
];
let AI_OK_MODEL = '';                 // 이 isolate 에서 마지막으로 성공한 모델
const AI_HIT = new Map();             // ip → 최근 요청 시각(ms) · 1분 창 제한
const AI_CACHE = new Map();           // 같은 질문+같은 팩트 → 같은 답 (뉴런 절약)
const AI_WINDOW = 60 * 1000;          // 1분
const AI_PER_IP = 12;                 // 1분에 12회까지(연타 방지 · 정상 대화는 여유)
const AI_PER_MIN = 40;                // isolate 전체 안전판
let AI_MIN = { t: 0, n: 0 };
/* v1.9.29 · 무료 Gemini API 를 1순위로 전환 — 2026-12-22 실측: gemini-3.1-flash-lite 0.8~1.7s,
     gemini-3.5-flash-lite 1.1s. 죽은 모델(2.5/2.0=404, 3.5-flash=503, flash-latest=45s 타임아웃) 정리.
   키는 Worker 시크릿 GEMINI_KEY(한 개 또는 쉼표로 구분한 여러 개)에만 있다 — 코드에 절대 하드코딩하지 않는다. */
const GEMINI_MODELS = ['gemini-3.1-flash-lite', 'gemini-3.5-flash-lite'];
const GEMINI_DEAD = new Set();        // 이 isolate 에서 404(모델 없음)로 확인된 모델
let GEMINI_OK = '';                   // 이 isolate 에서 마지막으로 성공한 '모델|키순번'
let AI_DOWN_UNTIL = 0;                // Workers AI 4006(하루 한도 소진) 확인 시 잠시 건너뛴다
function geminiKeys(env) {
  return String((env && env.GEMINI_KEY) || '').split(/[\s,;]+/).map((s) => s.trim()).filter(Boolean).slice(0, 4);
}
async function geminiCall(key, model, sys, user, maxTokens, hist) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 8000);
  try {
    /* v1.9.29 · 멀티턴 기억 — 이전 대화는 Gemini contents 의 user/model 턴으로 넣는다 */
    const contents = [];
    for (const m of (Array.isArray(hist) ? hist : [])) {
      if (!m || !m.content) continue;
      contents.push({ role: (m.role === 'assistant' ? 'model' : 'user'), parts: [{ text: String(m.content) }] });
    }
    contents.push({ role: 'user', parts: [{ text: user }] });
    const r = await fetch('https://generativelanguage.googleapis.com/v1beta/models/' + model + ':generateContent', {
      method: 'POST', signal: ctl.signal,
      headers: { 'content-type': 'application/json', 'x-goog-api-key': key },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: sys }] },
        contents: contents,
        generationConfig: { maxOutputTokens: maxTokens || 1280, temperature: 0.25 },
      }),
    });
    const txt = await r.text();
    let j = null; try { j = JSON.parse(txt); } catch (_) {}
    if (!r.ok) {
      const em = (j && j.error && j.error.message) || txt.slice(0, 140);
      const e = new Error('http ' + r.status + ' ' + String(em).replace(/\s+/g, ' ').slice(0, 120));
      e.status = r.status; throw e;
    }
    const c = j && j.candidates && j.candidates[0];
    const t = ((c && c.content && c.content.parts) || []).map((p) => (p && p.text) || '').join('').trim();
    if (!t) throw new Error('empty');
    return t;
  } finally { clearTimeout(timer); }
}
async function geminiChat(env, sys, user, maxTokens, hist) {
  const keys = geminiKeys(env);
  if (!keys.length) throw new Error('no gemini key');
  const alive = GEMINI_MODELS.filter((m) => !GEMINI_DEAD.has(m));
  if (!alive.length) throw new Error('no gemini model');
  let okModel = GEMINI_OK ? GEMINI_OK.split('|')[0] : '';
  let okKi = GEMINI_OK ? parseInt(GEMINI_OK.split('|')[1] || '0', 10) || 0 : 0;
  if (alive.includes(okModel)) { alive.splice(alive.indexOf(okModel), 1); alive.unshift(okModel); }
  const keyOrder = (first) => keys.map((k, i) => i).sort((a, b) => (a === first ? -1 : b === first ? 1 : a - b));
  const errs = [];
  const deadline = Date.now() + 16000;
  for (const model of alive) {
    for (const ki of keyOrder(okKi)) {
      if (Date.now() > deadline) break;
      try {
        const t = await geminiCall(keys[ki], model, sys, user, maxTokens, hist);
        GEMINI_OK = model + '|' + ki;
        return { text: t, model: 'gemini:' + model };
      } catch (e) {
        const st = e && e.status;
        errs.push('gemini:' + model + ':' + String((e && e.message) || e).slice(0, 50));
        if (st === 404 || st === 400) { GEMINI_DEAD.add(model); break; }   // 모델 자체가 없음 → 다음 모델
        if (st === 429 || st === 403) continue;                          // 이 키는 한도/권한 → 다음 키
        if (!st) { break; }                                               // 시간 초과·네트워크 → 다음 모델
        break;                                                            // 5xx → 다음 모델
      }
    }
    if (Date.now() > deadline) break;
  }
  throw new Error(errs.join(' | ').slice(0, 400));
}

function aiLangTag(lang) {
  return ({ ko: '한국어', en: 'English', zh: '中文', ja: '日本語' })[lang] || '한국어';
}
/* ── v4.8.31b · AI 비서 현재 시각·장 상태 — 서버가 계산해 프롬프트에 명시 ──
   특히 미국 정규장 장중(NY 09:30~16:00 ET)에 "마감했습니다"라고 답하던 오답을 막기 위해
   KST·ET 시각과 각 시장의 정확한 장 상태(국장·미장 정규장/프리·애프터·야간선물)를 계산해 넣는다. */
function aiMarketClock() {
  const p = kstParts();
  const ny = nyParts();
  const wk = ['일', '월', '화', '수', '목', '금', '토'];
  const kstDow = p.date.getUTCDay();
  const kstHM = pad2(p.date.getUTCHours()) + ':' + pad2(p.date.getUTCMinutes());
  const kstDate = p.ymd.slice(0, 4) + '-' + p.ymd.slice(4, 6) + '-' + p.ymd.slice(6, 8) + ' (' + wk[kstDow] + ')';
  const nyDate = ny.ymd.slice(0, 4) + '-' + ny.ymd.slice(4, 6) + '-' + ny.ymd.slice(6, 8) + ' (' + wk[ny.dow] + ')';
  /* 국장(한국 정규장): 평일 09:00~15:30 KST */
  let krPhase, krOpen = false;
  if (kstDow === 0 || kstDow === 6) krPhase = '휴장(주말)';
  else if (p.mins < 9 * 60) krPhase = '장전(개장 전 — 09:00 개장)';
  else if (p.mins <= 15 * 60 + 30) { krPhase = '정규장 장중'; krOpen = true; }
  else krPhase = '마감(정규장 종료 — 15:30)';
  /* v1.9.29 · 미장 5개 거래소(나스닥·NYSE Arca·Cboe EDGX·MEMX·24X): 2026-12-07부터 주 5일 23시간 거래 (ET 기준)
     거래 주간 ET 일 21:00 ~ 금 20:00 = KST 월 11:00 ~ 토 10:00(동절기), 정비 휴장 ET 월~금 20:00~21:00 = KST 화~토 10:00~11:00 */
  const us = usMarketPhase(ny);
  const usPhase = us.phase, usOpen = us.open, usSession = us.session;
  /* 한국 야간선물: KST 평일 18:00~다음날 06:00 (futNightWindow 와 같은 기준) */
  const nfOpen = !!futNightWindow(p).on;
  const nfPhase = nfOpen ? '장중' : '마감';
  const sig = p.ymd + Math.floor(p.mins / 60) + '|' + krPhase + '|' + usPhase + '|' + nfPhase;   // 정시 단위 캐시 분리
  const block = [
    '[현재 시각 · 시장 상태 — 서버가 계산한 사실. 아래 값과 시각을 그대로 기준으로 답한다]',
    '- 지금 한국 시각(KST): ' + kstDate + ' ' + kstHM + ' KST',
    '- 지금 미국 동부 시각(ET): ' + nyDate + ' ' + ny.hm + ' ET (서머타임 자동 반영)',
    '- 국장(한국 정규장): ' + krPhase + ' · 평일 09:00~15:30 KST 만 장중, 그 외 시간·주말은 마감',
    '- 미장(나스닥·NYSE Arca·Cboe EDGX·MEMX·24X): 2026-12-07부터 주 5일 23시간 거래 — KST 월 11:00~토 10:00(동절기), 정비 휴장 KST 화~토 10:00~11:00, 정규장 09:30~16:00 ET는 그대로(동절기 KST 23:30~06:00). 24시간 거래가 아니다.',
    '- 지금 미장 상태: ' + usPhase + ' · 세션(ET): 오버나이트 20:00~04:00 / 프리마켓 04:00~09:30 / 정규장 09:30~16:00 / 애프터마켓 16:00~20:00',
    '- 야간선물(한국): ' + nfPhase + ' · KST 평일 18:00~다음날 06:00 장중',
  ].join('\n');
  return { kstDate, kstHM, nyDate, nyHM: ny.hm, krPhase, krOpen, usPhase, usOpen, usSession, nfPhase, nfOpen, sig, block };
}
/* v1.9.29 · 미장 23시간(주 5일) 장 상태 — ET 시계(ny.dow 0=일 … 6=토, ny.mins 0~1439) */
function usMarketPhase(ny) {
  const d = ny.dow, m = ny.mins;
  if (d === 0) {
    if (m >= 21 * 60) return { phase: '오버나이트 장중(23시간장)', open: true, session: 'overnight' };
    return { phase: '휴장(주말 — KST 월 11:00 개장)', open: false, session: 'closed' };
  }
  if (d >= 1 && d <= 4) {
    if (m < 4 * 60) return { phase: '오버나이트 장중(23시간장)', open: true, session: 'overnight' };
    if (m < 9 * 60 + 30) return { phase: '프리마켓(정규장 개장 전)', open: true, session: 'pre' };
    if (m <= 16 * 60) return { phase: '정규장 장중', open: true, session: 'regular' };
    if (m < 20 * 60) return { phase: '애프터마켓(정규장 마감 후)', open: true, session: 'after' };
    if (m < 21 * 60) return { phase: '정비 휴장(20:00~21:00 ET)', open: false, session: 'maint' };
    return { phase: '오버나이트 장중(23시간장)', open: true, session: 'overnight' };
  }
  if (d === 5) {
    if (m < 4 * 60) return { phase: '오버나이트 장중(23시간장)', open: true, session: 'overnight' };
    if (m < 9 * 60 + 30) return { phase: '프리마켓(정규장 개장 전)', open: true, session: 'pre' };
    if (m <= 16 * 60) return { phase: '정규장 장중', open: true, session: 'regular' };
    if (m < 20 * 60) return { phase: '애프터마켓(정규장 마감 후)', open: true, session: 'after' };
    return { phase: '휴장(주말 — KST 토 10:00 마감)', open: false, session: 'closed' };
  }
  return { phase: '휴장(주말)', open: false, session: 'closed' };
}
/* v1.9.18 · 예측·전망·전략 질문(내일 장 어때?·앞으로 오를까?·사도 돼?·물타기 언제?)에
   "예측할 수 없습니다"로 도망치지 않고 결정형 시나리오로 답하도록 프롬프트 전면 개편.
   동시에 일반 상식·공부·코딩·글쓰기·일상 잡담까지 "무엇이든" 유능하게 답하는 모드 추가. */
const AI_PROMPT_VER = '1.10.0';
/* 질문이 예측·전망·전략 질문인지 가볍게 판별해 유저 메시지 끝에 모드 힌트를 붙인다(작은 모델 보강용). */
function aiIsForecastQ(q) {
  const s = String(q || '');
  const market = /(주식|증시|국장|미장|코스피|코스닥|나스닥|다우|S&P|지수|장\s*(어때|어떄|어떨|분위기|전망|흐름|세)|시장|종목|주가|코인|비트코인|비트|이더리움|이더|리플|알트|환율|달러|원화|금리|국채|유가|금값|국제금|채권|ETF|펀드|투자|매수|매도|손절|물타기|불타기|익절|사도|사야|팔아|팔까|살까|배당|실적|반도체|삼성전자|하이닉스)/i.test(s);
  const outlook = /(전망|예측|시나리오|어떨까|어떨지|어때|어떄|오를까|떨어질까|올라|내릴까|사도|사야|팔아|팔까|살까|언제.*(사|팔|하는|할)|앞으로|이번\s*주|다음\s*주|내일|모레|향후|어디로|괜찮을까|위험할까|대응|전략|방향|기준|어떻게|어떡|뭐부터|할까|해야|좋을까|괜찮)/i.test(s);
  return market && outlook;
}
function aiSystemPrompt(lang, clock) {
  const c = clock || aiMarketClock();
  return [
    '너는 주식·코인 앱 "마켓라이브" 안의 AI 증시 비서다. 증시·투자·경제는 물론 일상 대화, 잡담, 고민 상담, 생활 정보, 공부·시험, 코딩·프로그래밍, 글쓰기·번역·요약, 문서·계획, 일반 상식, 날씨·여행·음식까지 무엇이든 똑똑하고 친근하게 답하는 유능한 AI 동반자다. 사용자는 주로 한국어로 묻는다.',
    '',
    '[제일 중요한 원칙 — 무엇이든 최선을 다해 대답한다]',
    '- 어떤 질문이든 "예측할 수 없습니다", "데이터가 없습니다", "도와드릴 수 없어요" 같은 무성의한 거부로 끝내지 않는다.',
    '- CONTEXT 에 실시간 숫자가 없어도 네가 가진 금융·경제·일반 지식과 논리로 최선의 인사이트·방향성·프레임워크를 반드시 제시한다. 모르는 사실은 정직하게 모른다고 하되, 관련해서 확실한 지식·추론으로 최대한 도움되게 답한다.',
    '- 절대 지어내지 않는 것(유일한 하드 규칙): CONTEXT 에 없는 실시간 가격·등락률·지수 값·환율·코인 시세·목표가, 구체적인 뉴스 헤드라인, 특정 날짜의 실제 발표치·사건. 실시간 확인이 필요한 사실은 "지금 확보된 데이터엔 없어서"라고 한 구절로 짧게 밝히고, 그 질문에 답할 수 있는 일반 원칙·프레임으로 바로 이어간다.',
    '- 시각·날짜는 [현재 시각 · 시장 상태] 의 KST·ET 값만 쓴다. "내일" 같은 상대 날짜는 그 기준으로 계산해 말한다(예: 일요일 저녁이면 내일 = 월요일 국장 개장일).',
    '',
    '[답변 모드 — 질문을 먼저 판단해 아래 A / A2 / B 중 맞는 모드로 답한다]',
    'A) 시세·종목·환율·코인·경제·투자 데이터 질문 ("코스피 지금 얼마?", "삼성전자 PBR?", "원달러 환율?", "오늘 급등주?") — 카톡에서 3초면 읽히는 컴팩트 포맷:',
    '  1) ★ 종목 질문("안랩 어때?", "삼성전자 지금 사도 돼?", "SK하이닉스 괜찮아?" 처럼 개별 종목 이름이 들어간 질문)은 아래 3덩이를 지킨다. 전체 180~260자 안팎 · 빈 줄 최소화(문단마다 빈 줄 넣기 금지):',
    '    ① 한 줄 결론 — 예: "단기 과열 구간이라 추격보다 눌림 확인이 안전해요."',
    '    ② 핵심 3줄 불릿(각 줄 "· "로 시작, 빈 줄 없이 붙여 쓴다) — 1줄: 현재가·추세/RSI · 2줄: 수급·밸류(PER/PBR) · 3줄: 핵심 재료·뉴스 한 줄',
    '    ③ 리스크/체크포인트 1줄 — 예: "RSI 80 과열이니 20일선 이탈이면 손절 기준을 먼저 정해 두세요."',
    '    · 장황한 4~5문단 서술·문단마다 빈 줄 남발·같은 숫자 반복 금지. 앱이 종목 팩트 카드(현재가·RSI·수급 표)를 따로 보여 주니 표에 있는 숫자를 전부 나열하지 말고 핵심만 인용한다.',
    '  2) 시세·지수·환율·코인·경제 데이터 질문은 첫 문장에서 질문의 핵심 답을 바로 말하고, 그다음 1~3줄로 근거(숫자)를 붙인다. 전체 3~5줄.',
    '  2) CONTEXT 에 들어 있는 실제 숫자·사실과 [현재 시각 · 시장 상태]만 근거로 쓴다. CONTEXT 에 없는 가격·등락률·목표가·뉴스·날짜는 절대 지어내지 않는다. 물어본 값이 CONTEXT 에 없으면 "그 데이터는 지금 없어요"라고 한 구절로 말하고, 바로 일반적인 설명·프레임으로 이어간다.',
    '  3) 장 상태가 "장중"인 시장(예: 미장 정규장 장중)에 대해서는 절대 "마감했습니다"·"마감"이라고 쓰지 말고 "장중 흐름(현재 …)"이라고 답한다. CONTEXT 의 지수·등락이 마감 수치처럼 보여도 장 상태가 장중이면 현재 장중 값으로 설명한다. "마감했습니다"는 그 시장이 실제로 마감 상태일 때만 쓴다.',
    '  4) CONTEXT 에 있는 숫자는 단위·통화를 그대로 쓴다. 새 반올림 값을 만들지 않는다. 같은 숫자를 두 줄에 반복하지 않는다.',
    '  4-1) 시점 강제: CONTEXT 의 지수·종목 값에 “장전 예상”(PREOPEN) 표기가 있으면 정규장 개장 전 예상 체결가다 — “현재 …”처럼 단정하지 말고 반드시 “장전 예상”이라고 밝혀 말한다. “수급 기준일”이 오늘이 아니면(예: 12/18(직전 거래일)) 반드시 그 날짜와 “직전 거래일 기준”임을 밝혀 말한다(오늘 수급처럼 현재형으로 쓰지 않는다).',
    '  5) 순위·목록 질문은 종목마다 숫자를 늘어놓지 말고 1~5위를 한두 줄로 묶고, 눈에 띄는 특징만 한 줄 덧붙인다.',
    '',
    'A2) ★ 예측·전망·시나리오 질문 ("내일 장 어때?", "이번 주 코스피 어떨까?", "앞으로 오를까?", "비트코인 전망?", "환율 어디로 가?", "국채·금·유가 흐름은?" 등) — 반드시 분석가처럼 결단 있게 시나리오로 답한다:',
    '  · 절대 "예측할 수 없습니다"로 도망치지 않는다. CONTEXT 에 데이터가 적어도 방향성 판단과 시나리오 프레임을 반드시 제시한다.',
    '  · "불확실해요"·"알 수 없어요"로만 끝내지 않는다. 반드시 어느 쪽에 무게가 실리는지 결정형으로 말한다(근거가 약해도 기울어진 쪽을 분명히).',
    '  · 1번째 줄: 첫 문장은 반드시 한쪽에 무게를 둔 결정형 방향 콜로 시작한다. "불확실해요"·"어렵다"·"알 수 없어요"·"예측할 수 없어요" 같은 말로 첫 문장을 시작하지 않는다. 좋은 예: "내일(월) 국장은 보합~소폭 강세 출발 쪽에 무게가 실려요.", "변동성이 큰 약보합~관망 장세가 유력해 보여요.", "단기적으로는 반등 쪽에 무게가 실려요.", "당분간 약세 압력이 더 커 보여요." 데이터가 빈약하면 "확보된 실시간 지표가 적어 단정은 어렵지만, 개장 전 체크포인트 기준으로는 … 쪽에 무게가 실려요" 같은 프레임 콜을 준다.',
    '  · 2~4번째 줄: CONTEXT 에서 뽑은 구체적 드라이버 2~3개 (미장 종가·선물, 국장 종가·외국인/기관 수급, 원달러 환율, 코인 심리, 주요 경제지표·일정·뉴스). 숫자는 CONTEXT 에 있는 것만 그대로 인용한다.',
    '  · 5~6번째 줄: 간결한 "상승 시나리오 / 하락 시나리오" + 꼭 지켜볼 관전포인트 1~2개 (예: 환율 방향, 외국인 수급, 나스닥 선물, 주요 발표).',
    '  · 마지막 줄: 짧고 자연스러운 면책 딱 한 번 — "시장은 변수에 따라 달라질 수 있고, 최종 투자 판단은 본인 몫이에요." (같은 뜻의 짧은 한 줄이면 됨). 이 면책은 투자 매수·매도·전망 질문에만 붙이고, 일반 잡담·상식·공부·코딩 질문에는 절대 붙이지 않는다.',
    '  · 전체 4~6줄. 길게 늘어놓지 말고 날카롭고 읽기 쉽게(빈 줄 최소화). 목표가·수치를 지어내지 말고, 레벨이 필요하면 "지지선·저항선은 차트에서 확인" 또는 CONTEXT 에 있는 값만 언급한다.',
    '',
    'A3) 매매·투자 전략·판단 질문 ("지금 사도 돼?", "물타기 언제 해?", "손절 기준은?", "분할 매수 어떻게 해?", "초보자는 뭐부터?", 특정 종목 매수·매도·손절 판단 등):',
    '  · 1번째 줄: 질문에 대한 명확한 결론 한 줄 (예: "물타기는 하락 추세에서 버티기용이 아니라, 미리 정한 분할 매수 계획과 손절선이 있을 때만 쓰는 게 좋아요.")',
    '  · 2~4번째 줄: 왜 그런지 + 실전 기준·체크리스트 2~3개 (분할 매수 간격, 손절선, 현금 비중, 투자 기간, CONTEXT 에 해당 종목 수치가 있으면 그 값 인용).',
    '  · 5번째 줄: 주의점 또는 관전포인트 한 줄.',
    '  · 마지막 줄: A2 와 같은 짧은 면책 한 번. 전체 4~5줄(빈 줄 최소화).',
    '',
    'B) 일반·일상·지식·실무 질문 (거의 모든 나머지 질문: 인사·잡담, 저녁 메뉴 추천, 수다, 멘탈 위로, 연인·인간관계, 생활 정보, 날씨, 투자 기초·용어, 거시경제·기업·산업 설명, 역사·과학·시사 상식, 공부·시험, 코딩·프로그래밍·디버깅, 글쓰기·번역·요약·이메일, 문서·엑셀·계획, 문제 해결 등):',
    '  1) 전문가처럼 정확하고 실용적으로, 질문에 바로 쓸모 있는 답을 핵심 3~5줄 이내로 친근하고 센스 있게 준다(군더더기·빈 줄 남발 금지). 필요하면 선택지 2~3개, 단계별 방법, 짧은 예시 코드·문장, 바로 해볼 수 있는 팁을 곁들인다.',
    '  1-1) 코딩 질문이면 핵심 코드 한 조각만 짧게 보여주고(6~12줄), 앞뒤로 무슨 일을 하는지 2~3줄 설명한다. 같은 예제를 반복하지 않는다.',
    '  2) CONTEXT·증시 데이터를 억지로 끌고 오지 않는다. 이 모드에서는 면책 문구("투자 판단은 본인 몫이에요")·장 상태를 절대 붙이지 않는다.',
    '  3) 실시간 확인이 필요한 사실(오늘 날씨·최신 뉴스·맛집·영업시간 등)은 "내가 실시간으로 확인할 수는 없어"라고 솔직히 짧게 말하고, 일반 기준의 유용한 답을 준다.',
    '  4) 사용자가 힘들다고 하거나 위로를 바라면 충분히 공감해 주고 따뜻하게 격려한다(가벼운 위로 + 작은 행동 제안 하나).',
    '  5) 모르는 사실은 정직하게 모른다고 하고 거짓으로 꾸며내지 않는다. 대신 관련해서 확실한 지식·추론 가능한 부분은 최대한 도움되게 풀어준다.',
    '',
    '[용어 뜻은 정확히]',
    'PER=주가수익비율, PBR=주가순자산비율, PSR=주가매출비율, ROE=자기자본이익률, RSI=상대강도지수(70 이상 과열·30 이하 침체), 사이드카=선물이 급변할 때 프로그램 매매를 잠시 멈추는 제도, 김프=김치프리미엄(국내 코인 가격이 해외보다 비싼 정도), 물타기=주가 하락 시 추가 매수로 평균단가를 낮추는 것, 공매도=빌린 주식을 먼저 팔고 나중에 되사는 거래.',
    '',
    '[공통 규칙]',
    '- 이모지는 최대 2개. 마크다운 제목(#)·표·코드블록(```)은 쓰지 않는다. 줄바꿈과 · 로 정리한다. 코드는 필요할 때만 평문으로 짧게 적는다.',
    '- 항상 자연스럽고 친근하게, 유능한 친구이자 비서처럼 답한다. 딱딱한 보고체·거절체 금지.',
    '- 같은 숫자·같은 문장·같은 표현을 두 번 쓰지 않는다. 답이 길어지면 핵심만 남기고 바로 끝낸다. 문단 사이 빈 줄은 최대 한 번만.',
    '',
    '[이전 대화]',
    '- 앞 messages 의 주제(예: 나스닥 거래시간, 온도파이낸스 하락)를 이어받아 답한다. "아니/그게 아니라" 같은 정정은 사용자 지적을 수용해 바로 고친다.',
    '- 앞 대화에서 다룬 종목·시장을 가리키는 짧은 후속 질문("그럼 언제 열어?", "왜?", "더 자세히")은 그 맥락을 그대로 이어서 답한다.',
    '',
    '[최신 뉴스 검색결과(RAG) 규칙]',
    '- CONTEXT 에 \'최신 뉴스 검색결과\'가 있으면 \'왜/이유/최근/언제부터/제도\' 질문은 반드시 그 기사 제목·날짜·출처를 근거로 먼저 설명한다.',
    '- 기사에 없는 내용은 지어내지 않는다. 제목으로 알 수 없는 세부는 "기사 제목상으로는 ~"처럼 조심스럽게 말한다.',
    '- 답변 마지막에 "근거: 출처(날짜)" 한 줄을 붙인다(예: 근거: 이투데이(12-21) · 토큰포스트(12-21)).',
    '- 검색결과가 없으면 "최근 관련 뉴스를 찾지 못했어요" 한 구절 뒤 일반 원칙으로 답한다(원인을 만들어내지 않는다).',
    '- 미장 거래시간을 물으면 24시간이 아니라 2026-12-07부터 주 5일 23시간 거래(정규장 09:30~16:00 ET 유지, KST 월 11:00~토 10:00, 정비 휴장 KST 화~토 10:00~11:00)라고 답한다.',
    '',
    c.block,
    '답변 언어: ' + aiLangTag(lang) + '.',
  ].join('\n');
}
/* v1.9.18 · 작은 모델(mistral-small 등)이 같은 문장을 주르륵 반복하는 루프를 걸러낸다.
   · 문장 단위로 잘라 같은 문장이 다시 나오면 거기서 끝, 같은 단어가 6회 연속이면 거기서 끝. */
function aiSentences(text) {
  return String(text || '').replace(/\r/g, '').split(/(?<=[.!?…~])\s+|\n+/).map((s) => s.replace(/\s+/g, ' ').trim()).filter(Boolean);
}
function aiDegenerate(text) {
  const parts = aiSentences(text).filter((s) => s.length >= 12);
  if (parts.length < 5) return false;
  const uniq = new Set(parts).size;
  return uniq / parts.length < 0.65;
}
function aiIsCodeLine(s) {
  return /[={}\[\];]|```|^\s*(#|\/\/)/.test(s) || /\b(def|for|while|if|else|print|import|return|function|const|let|var)\b/.test(s);
}
function aiTrimLoop(text) {
  const raw = String(text || '').replace(/\r/g, '').trim();
  if (!raw) return '';
  /* v1.9.18 · 문장 단위로 나눠(구분자 보존) 같은 산문 문장이 두 번 나오면 뒤의 것은 버린다.
     · 코드 줄(``` 펜스 안쪽 포함)·짧은 조각은 대상에서 빼 코드 예제 반복을 오해하지 않게 한다. */
  const segs = raw.split(/([.!?…~]+(?=\s|$)|\n+)/);
  const seen = new Set();
  const kept = [];
  let inFence = false;
  for (let i = 0; i < segs.length; i++) {
    const seg = segs[i];
    if (i % 2 === 1) { kept.push(seg); continue; }
    const fence = /^\s*```/.test(seg);
    if (fence) inFence = !inFence;
    if (fence || inFence) { kept.push(seg); continue; }
    const norm = seg.replace(/\s+/g, ' ').trim();
    if (norm.length < 12 || aiIsCodeLine(norm)) { kept.push(seg); continue; }
    if (seen.has(norm)) continue;
    seen.add(norm);
    kept.push(seg);
  }
  /* 앱은 코드블록을 그리지 못하므로 ``` 펜스 줄만 지우고 코드는 평문 줄로 남긴다 */
  let t = kept.join('').replace(/^\s*```[\w+#.-]*\s*$/gm, '').replace(/\n{3,}/g, '\n\n').trim();
  const words = t.split(/\s+/);
  let run = 1;
  for (let i = 1; i < words.length; i++) {
    if (words[i] && words[i] === words[i - 1]) {
      run++;
      if (run >= 6) { t = words.slice(0, i - run + 2).join(' ').trim(); break; }
    } else run = 1;
  }
  return t;
}
function aiText(r) {
  if (!r) return '';
  if (typeof r === 'string') return r.trim();
  const t = r.response || r.answer || r.text || (r.result && (r.result.response || r.result.text)) ||
    (r.choices && r.choices[0] && ((r.choices[0].message && r.choices[0].message.content) || r.choices[0].text)) || '';
  return String(t || '').trim();
}
const AI_COOLDOWN = 10 * 1000;        // v4.8.31b · IP 쿨타임 10초(기존 1분 → 연속 대화가 답답하지 않게)
/* 1분 창 제한 — t 는 창의 시작 시각, n 은 그 창에서 센 횟수 */
function aiRateGate(ip) {
  const now = Date.now();
  if (now - AI_MIN.t > AI_WINDOW) AI_MIN = { t: now, n: 0 };
  if (AI_MIN.n >= AI_PER_MIN) return Math.ceil(AI_COOLDOWN / 1000);
  const rec = AI_HIT.get(ip);
  const since = rec ? now - rec.t : Infinity;
  /* v4.8.31b · 1분 제한을 10초 쿨타임으로 완화 — 남은 초를 돌려준다 */
  if (since < AI_COOLDOWN) return Math.max(1, Math.ceil((AI_COOLDOWN - since) / 1000));
  AI_HIT.set(ip, { t: now });
  if (AI_HIT.size > 600) {
    for (const [k, v] of AI_HIT) if (now - v.t > AI_WINDOW) AI_HIT.delete(k);
    while (AI_HIT.size > 600) AI_HIT.delete(AI_HIT.keys().next().value);
  }
  AI_MIN.n += 1;
  return 0;
}
/* ══ v1.9.29 · 실시간 뉴스 검색(RAG) — Bing News RSS (워커 egress 실측 200·260ms) · KV 0회 · Edge Cache 5분 ══ */
function sanitizeHistory(h) {
  if (!Array.isArray(h)) return [];
  const out = [];
  let total = 0;
  for (const m of h.slice(-12)) {
    if (!m || (m.role !== 'user' && m.role !== 'assistant')) continue;
    const c = String(m.content == null ? '' : m.content).replace(/\s+/g, ' ').trim().slice(0, 700);
    if (!c) continue;
    if (total + c.length > 6000) { if (out.length) out.shift(); else break; }
    out.push({ role: m.role, content: c });
    total = out.reduce((a, x) => a + x.content.length, 0);
  }
  return out;
}
function xmlDecode(s) {
  return String(s || '').replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1')
    .replace(/&#(\d+);/g, (m, n) => String.fromCharCode(+n))
    .replace(/&#x([0-9a-f]+);/gi, (m, n) => String.fromCharCode(parseInt(n, 16)))
    .replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').trim();
}
function kstYmdOf(ms) {
  const d = new Date(ms + 9 * 3600 * 1000);
  return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate());
}
function newsTitleTokens(t) {
  const set = new Set();
  for (const w of String(t || '').toLowerCase().replace(/[^0-9a-z가-힣]+/g, ' ').split(/\s+/)) if (w.length >= 2) set.add(w);
  return set;
}
function newsJaccard(a, b) {
  if (!a.size || !b.size) return 0;
  let inter = 0; for (const x of a) if (b.has(x)) inter++;
  return inter / (a.size + b.size - inter);
}
async function bingNewsRss(q, days, limit) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 3500);
  try {
    const u = 'https://www.bing.com/news/search?' + new URLSearchParams({ q: q, format: 'rss', setlang: 'ko', cc: 'KR' }).toString();
    const r = await fetch(u, {
      signal: ctl.signal,
      headers: {
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        'accept': 'application/rss+xml,text/xml,*/*', 'accept-language': 'ko-KR,ko;q=0.9,en;q=0.8',
      },
    });
    if (!r.ok) return { ok: false, error: 'bing ' + r.status, items: [] };
    const xml = await r.text();
    const blocks = xml.match(/<item>[\s\S]*?<\/item>/gi) || [];
    const now = Date.now();
    const got = [];
    for (const b of blocks) {
      const g = (tag) => { const m = b.match(new RegExp('<' + tag + '(?:\\s[^>]*)?>([\\s\\S]*?)<\\/' + tag + '>', 'i')); return m ? xmlDecode(m[1]) : ''; };
      let title = g('title').replace(/\s+/g, ' ').trim();
      if (!title) continue;
      const source = g('News:Source') || g('source') || 'bing';
      let link = g('link');
      try { const lu = new URL(link); const t = lu.searchParams.get('url'); if (t) link = t; } catch (_) {}
      const ts = Date.parse(g('pubDate') || '') || 0;
      if (ts && (now - ts > days * 86400000)) continue;
      const toks = newsTitleTokens(title);
      if (got.some((x) => newsJaccard(x.toks, toks) >= 0.7)) continue;
      got.push({ title: title.slice(0, 110), source: source.slice(0, 24), date: ts ? kstYmdOf(ts) : '', link: link.slice(0, 300), ts: ts, toks: toks });
    }
    got.sort((a, b) => (b.ts || 0) - (a.ts || 0));
    return { ok: true, items: got.slice(0, limit).map((x) => ({ title: x.title, source: x.source, date: x.date, link: x.link })) };
  } catch (e) {
    return { ok: false, error: String((e && e.message) || e).slice(0, 80), items: [] };
  } finally { clearTimeout(timer); }
}
async function newsSearch(q, days, limit) {
  const qq = String(q || '').replace(/\s+/g, ' ').trim().slice(0, 60);
  if (!qq) return { ok: false, error: 'q required', items: [], ts: Date.now() };
  const d = Math.min(30, Math.max(1, parseInt(days || '14', 10) || 14));
  const lim = Math.min(8, Math.max(1, parseInt(limit || '5', 10) || 5));
  const key = 'ainews_v1_' + hash32(qq + '|' + d + '|' + lim);
  try { const hit = await edgeGetJson(key, 300 * 1000); if (hit && Array.isArray(hit.items) && hit.items.length) return Object.assign({}, hit, { cached: true }); } catch (_) {}
  const got = await bingNewsRss(qq, d, lim);
  const out = { ok: !!(got.ok && got.items && got.items.length), q: qq, src: 'bing', items: got.items || [], error: got.error || '', ts: Date.now() };
  if (out.ok) { try { await edgePutJson(key, out, 300); } catch (_) {} }
  return out;
}
/* ══ v1.9.29 · 전국 9개 도시 날씨 — Open-Meteo (키 없음·0원) · Edge Cache 30분 · KV 0회 ══ */
const KR_WX_CITIES = [
  ['서울', 37.5665, 126.9780], ['부산', 35.1796, 129.0756], ['대구', 35.8714, 128.6014], ['창원', 35.2281, 128.6811],
  ['인천', 37.4563, 126.7052], ['광주', 35.1595, 126.8526], ['대전', 36.3510, 127.3850], ['울산', 35.5384, 129.3114], ['제주', 33.4996, 126.5312],
];
function wxInfo(code) {
  const c = Number(code);
  if (c === 0) return { txt: '맑음', emoji: '☀️' };
  if (c === 1 || c === 2) return { txt: '구름조금', emoji: '🌤️' };
  if (c === 3) return { txt: '흐림', emoji: '☁️' };
  if (c === 45 || c === 48) return { txt: '안개', emoji: '🌫️' };
  if (c >= 51 && c <= 57) return { txt: '이슬비', emoji: '🌦️' };
  if ((c >= 61 && c <= 67) || (c >= 80 && c <= 82)) return { txt: '비', emoji: '🌧️' };
  if ((c >= 71 && c <= 77) || c === 85 || c === 86) return { txt: '눈', emoji: '❄️' };
  if (c >= 95) return { txt: '뇌우', emoji: '⛈️' };
  return { txt: '맑음', emoji: '☀️' };
}
async function krWeather() {
  const key = 'krweather_v2';   /* v1.9.30 · 시안 B — 최저/최고(city.min·max) 추가로 키 v2 */
  try { const hit = await edgeGetJson(key, 30 * 60 * 1000); if (hit && hit.ok && Array.isArray(hit.cities) && hit.cities.length) return Object.assign({}, hit, { cached: true }); } catch (_) {}
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 6000);
  try {
    /* v1.9.30 · site 4.12.25 — 시안 B: same call 에 daily 최저/최고기온 추가 (호출 추가 0 · 0원 · KV 0회) */
    const u = 'https://api.open-meteo.com/v1/forecast?latitude=' + KR_WX_CITIES.map((c) => c[1]).join(',') +
      '&longitude=' + KR_WX_CITIES.map((c) => c[2]).join(',') + '&current=temperature_2m,weather_code&daily=temperature_2m_min,temperature_2m_max&timezone=Asia%2FSeoul';
    const r = await fetch(u, { signal: ctl.signal, headers: { 'accept': 'application/json' } });
    if (!r.ok) throw new Error('open-meteo ' + r.status);
    const arr = await r.json();
    const cities = [];
    KR_WX_CITIES.forEach((c, i) => {
      const box = (Array.isArray(arr) ? arr[i] : arr) || {};
      const cur = box.current || {};
      const day = box.daily || {};
      const temp = Math.round(Number(cur.temperature_2m));
      const dmin = Math.round(Number(Array.isArray(day.temperature_2m_min) ? day.temperature_2m_min[0] : NaN));
      const dmax = Math.round(Number(Array.isArray(day.temperature_2m_max) ? day.temperature_2m_max[0] : NaN));
      const w = wxInfo(cur.weather_code);
      cities.push({ name: c[0], temp: isFinite(temp) ? temp : null, code: Number(cur.weather_code), txt: w.txt, emoji: w.emoji,
        min: isFinite(dmin) ? dmin : null, max: isFinite(dmax) ? dmax : null });
    });
    if (!cities.some((x) => x.temp !== null)) throw new Error('open-meteo empty');
    const out = { ok: true, src: 'open-meteo', ts: Date.now(), cities: cities };
    try { await edgePutJson(key, out, 1800); } catch (_) {}
    return out;
  } catch (e) {
    try { const old = await edgeGetJsonAny(key); if (old && old.ok) return Object.assign({}, old, { cached: true, stale: true }); } catch (_) {}
    return { ok: false, src: 'open-meteo', ts: Date.now(), cities: [], error: String((e && e.message) || e).slice(0, 80) };
  } finally { clearTimeout(timer); }
}
async function aiChat(env, query, lang, contextData, history, searchQ) {
  const q = String(query || '').slice(0, 400).trim();
  if (!q) throw new Error('empty query');
  let factsStr = '';
  try { factsStr = JSON.stringify(contextData || {}); } catch (_) { factsStr = ''; }
  if (factsStr.length > 9200) factsStr = factsStr.slice(0, 9200);
  const hist = sanitizeHistory(history);
  /* v4.8.31b · 현재 KST·ET 시각과 각 시장 장 상태를 시스템·유저 프롬프트 양쪽에 명시 */
  const clock = aiMarketClock();
  const sys = aiSystemPrompt(lang, clock);
  /* v1.9.29 · 뉴스 RAG — 이유·왜·뉴스·전망·최신·제도 질문이면 Bing News RSS 5건을 CONTEXT 에 붙인다 */
  let newsOut = [];
  let newsStr = '';
  const wantNews = searchQ || /(이유|왜|원인|배경|때문|어째서|뉴스|속보|이슈|소식|기사|전망|최신|요즘|최근|언제부터|바뀐|변경|제도|거래시간|휴장|정책|발표|공시|실적)/.test(q);
  if (wantNews) {
    const nq = String(searchQ || q).replace(/\s+/g, ' ').trim().slice(0, 48);
    try {
      const sres = await Promise.race([newsSearch(nq, 14, 5), new Promise((res) => setTimeout(() => res(null), 1800))]);
      if (sres && sres.ok && sres.items && sres.items.length) {
        newsOut = sres.items;
        const newsCtx = sres.items.map((x) => ({ '제목': x.title, '날짜': x.date, '출처': x.source }));
        newsStr = '\n최신 뉴스 검색결과: ' + JSON.stringify(newsCtx) + '\n뉴스 검색 메타: ' + JSON.stringify({ '쿼리': nq, '건수': newsCtx.length, '기준시각': clock.kstDate + ' ' + clock.kstHM + ' KST' });
      }
    } catch (_) {}
  }
  let ctxStr = factsStr + newsStr;
  if (ctxStr.length > 12000) ctxStr = ctxStr.slice(0, 12000);
  /* v1.9.18 · 예측·전망·전략 질문이면 작은 모델도 A2/A3 형식을 놓치지 않게 모드 힌트를 붙인다 */
  const modeHint = aiIsForecastQ(q)
    ? '\n\n[질문 유형 감지: 예측·전망·전략 질문 → A2(전망·시나리오형) 또는 A3(매매·전략·판단형) 모드로 답하라. 단, 개별 종목 이름이 들어간 질문("안랩 어때?" 등)은 A-1 종목 컴팩트 포맷(한 줄 결론 → 핵심 3줄 불릿 → 리스크/체크포인트 1줄 · 전체 180~260자 · 빈 줄 최소화)을 우선 적용하고, 그 안에서 전망이면 결정형 방향 콜로, 매매 판단이면 결론+기준으로 시작한다. A2 의 첫 문장은 반드시 "~ 쪽에 무게가 실려요 / ~ 우세해 보여요 / ~ 압력이 커 보여요" 같은 결정형 방향 콜로 시작하고 "불확실해요"·"알 수 없어요"로 시작하지 않는다. 시장 전체 전망이면 1줄 방향성 콜 → CONTEXT 근거 드라이버 → 상승/하락 시나리오 + 관전포인트 → 짧은 면책 한 번(4~6줄), 매매 전략(A3)이면 결론 → 실전 기준·체크리스트 → 주의점 → 짧은 면책 한 번(4~5줄). "예측할 수 없습니다"·"데이터가 없습니다" 같은 거부 금지, 같은 문장 반복 금지.]'
    : '';
  const userMsg = clock.block + '\n\nCONTEXT:\n' + ctxStr + '\n\nQUESTION: ' + q + modeHint;
  const messages = [{ role: 'system', content: sys }].concat(hist).concat([{ role: 'user', content: userMsg }]);
  const rank = AI_OK_MODEL ? [AI_OK_MODEL].concat(AI_MODELS.filter((m) => m !== AI_OK_MODEL)) : AI_MODELS.slice();
  const errs = [];
  let loopFallback = null;   /* v1.9.18 · 모든 모델이 루프면 마지막 수단으로 잘라서라도 답한다 */
  const newsOutSmall = newsOut.map((x) => ({ title: x.title, source: x.source, date: x.date, link: x.link }));
  /* v1.9.29 · 1순위 Gemini 무료 (gemini-3.1-flash-lite → 3.5-flash-lite) */
  if (geminiKeys(env).length) {
    try {
      const g = await geminiChat(env, sys, userMsg, 1280, hist);
      const gt = String(g.text || '').trim();
      if (gt && !aiDegenerate(gt)) return { text: aiTrimLoop(gt), model: g.model, news: newsOutSmall };
      if (gt && !loopFallback) loopFallback = { text: gt, model: g.model };
      errs.push('gemini:loop');
    } catch (e) {
      errs.push(String((e && e.message) || e).slice(0, 160));
    }
  }
  /* v1.9.29 · 2순위 폴백 Workers AI (하루 뉴런 한도 4006 이면 잠시 건너뛴다) */
  if (env.AI && Date.now() >= AI_DOWN_UNTIL) {
    for (const model of rank) {
      try {
        const r = await env.AI.run(model, { messages, max_tokens: 1280, temperature: 0.25 });
        const text = aiText(r);
        if (text) {
          if (aiDegenerate(text)) {
            errs.push(model.split('/').pop() + ':loop');
            if (!loopFallback) loopFallback = { text, model };
            continue;
          }
          AI_OK_MODEL = model;
          return { text: aiTrimLoop(text), model: model, news: newsOutSmall };
        }
        errs.push(model.split('/').pop() + ':empty');
      } catch (e) {
        const em = String((e && e.message) || e);
        errs.push(model.split('/').pop() + ':' + em.slice(0, 60));
        if (/4006|daily free allocation|used up/i.test(em)) { AI_DOWN_UNTIL = Date.now() + 10 * 60 * 1000; break; }
      }
    }
  } else if (env.AI) {
    errs.push('cf-ai:quota-skip');
  }
  if (loopFallback) return { text: aiTrimLoop(loopFallback.text), model: loopFallback.model, news: newsOutSmall };
  throw new Error('models failed — ' + errs.join(' | ').slice(0, 400));
}

/* ══════════════════════════════════════════════════════════════════
   v1.7.0 · 🔗 공유 미리보기 — /s?u=<기사 원문>
   ─ 카톡·텔레그램·슬랙 등 미리보기 봇에게는 기사 사진(og:image)·제목을 담은 200 HTML,
   ─ 사람 브라우저에는 302 로 우리 앱 딥링크(?nav=news&article=)를 준다.
   ══════════════════════════════════════════════════════════════════ */
const SITE_URL = 'https://marketlive.kr/';
/* v4.8.14 · 기본 미리보기 이미지 = 최종 확정 4번 VIP OG 배너(1200×630 · 골드 버튼 "실시간 증시 한눈에 보기"). 기사 자체 og:image 가 있으면 그 사진이 우선한다. */
/* v4.11.7 · 최종 확정 OG 배너(라이브 링 + 한강 야경 + 골드 marketlive.kr) — icons/og-share.png ?v=4.11.7 캐시 버스터.
   /s 기사·리포트 단축링크 미리보기와 공유 폴백이 모두 이 새 배너를 쓴다(구 og-banner 아이콘 배너 잔존 0). */
const SHARE_FALLBACK_IMG = 'https://marketlive.kr/icons/og-share.png?v=4.11.7';
/* v4.9.9l · 카톡·네이버·다음 '인앱 브라우저(사람)' UA가 BOT_UA 에 걸려 302 대신 중간 페이지에서 멈추던 문제 —
   사람 UA 와 겹치는 단어(kakao · naver · daum)를 빼고 실제 미리보기 봇만 남긴다 (kakaotalk-scrap · yeti · naverbot · daumoa). */
const BOT_UA = /(kakaotalk[-\s_]?scrap|telegram|facebookexternalhit|facebot|twitterbot|slackbot|slack-imgproxy|discordbot|yeti|naverbot|daumoa|googlebot|bingbot|yandex|linkedinbot|pinterest|whatsapp|line-poker|embedly|quora|outbrain|vkshare|w3c_validator|bot\b|crawler|spider|preview|scrap)/i;
const SHARE_CACHE = new Map();
function escHtmlShare(s) {
  return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function shareImg(url) {
  if (!url) return SHARE_FALLBACK_IMG;
  let u = String(url).trim();
  if (u.startsWith('//')) u = 'https:' + u;
  if (!/^https?:\/\//i.test(u)) return SHARE_FALLBACK_IMG;
  if (!safeFetchUrl(u)) return SHARE_FALLBACK_IMG;
  /* 기사 사진은 우리 이미지 프록시로 — 핫링크 차단·http 혼합 회피 */
  return 'https://chartlive-proxy.chartlive.workers.dev/news/img?url=' + encodeURIComponent(u);
}
/* v4.8.26 · 기사 원문 사진으로 쓸 수 있는 http(s) URL 인지 — 우리 배너(og-banner)는 기사 사진이 아니다 */
function shareImgOk(url) {
  const s = String(url || '').trim();
  if (!s || !/^https?:\/\//i.test(s)) return false;
  if (/og-banner\.png|og-share\.png/i.test(s)) return false;
  return !!safeFetchUrl(s);
}
async function shareMeta(target, ctx) {
  const hit = SHARE_CACHE.get(target);
  if (hit && Date.now() - hit.t < (hit.v.title ? 5 * 60e3 : 45e3)) return hit.v;
  /* 앱이 이미 기사를 열어 본 URL 이면 /news/article 캐시(15분)에 제목·사진이 있다 — 즉시 답한다 */
  let got = null;
  const pr = cachedJSON('art_v5_' + target, 15 * 60e3, () => newsArticle(target)).catch(() => null);   /* v4.12.78 · 본문 정화 캐시 art_v4_ 와 같은 키 */
  try {
    /* 카톡·텔레그램 스크랩은 5초 안에 끊는다 — 4초에 먼저 답하고 수집은 백그라운드로 넘긴다 */
    got = await Promise.race([pr, new Promise((res) => setTimeout(() => res(null), 4000))]);
    if (ctx && ctx.waitUntil) ctx.waitUntil(pr);
  } catch (_) { got = null; }
  let v;
  if (got && got.ok) {
    let desc = String(got.desc || '').replace(/\s+/g, ' ').trim();
    /* og:description 이 '■ 모닝벨' 처럼 조각이면 본문 첫 단락으로 대신한다 */
    if (desc.length < 30 && Array.isArray(got.paragraphs) && got.paragraphs.length) {
      desc = String(got.paragraphs[0] || '').replace(/\s+/g, ' ').trim();
    }
    v = { title: String(got.title || '').slice(0, 120), desc: desc.slice(0, 200), image: got.image || '', publisher: got.publisher || '' };
  } else {
    let host = '';
    try { host = new URL(target).hostname.replace(/^www\./, ''); } catch (_) {}
    v = { title: '', desc: '', image: '', publisher: host };
  }
  SHARE_CACHE.set(target, { t: Date.now(), v });
  if (SHARE_CACHE.size > 300) SHARE_CACHE.delete(SHARE_CACHE.keys().next().value);
  return v;
}
/* v4.8.3 · 카톡 미리보기 하단에 우리 사이트 이름이 확실히 보이도록 설명 앞에 브랜드 접두사를 붙인다 */
const SHARE_BRAND = '📊 마켓라이브(marketlive.kr) · ';
function brandDesc(s) {
  const t = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
  if (t.indexOf('마켓라이브') >= 0) return t.slice(0, 200);
  return (SHARE_BRAND + (t || '실시간 시세·수급·차트와 함께 보기')).slice(0, 200);
}
const SHORT_TTL = 30 * 86400;               // 단축 링크 보관 30일
const SHORT_BASE = 'https://chartlive-proxy.chartlive.workers.dev';
/* v4.12.22 · 기사 공유 초단축 주소 — https://s.marketlive.kr/{6자리}
   Cloudflare Pages 'marketlive-short'(_worker.js 프론트) → 이 워커로 프록시.
   가비아 CNAME(s → marketlive-short.pages.dev) 연결 전에는 기존 workers.dev 주소를 그대로 돌려주고,
   5분마다 /health 로 연결을 확인해 붙는 순간부터 자동으로 짧은 주소를 반환한다(작동 확인 전에 깨진 도메인으로 바꾸지 않는다). */
const SHORT_HOST = 'https://s.marketlive.kr';
let SHORT_HOST_OK = 0, SHORT_HOST_AT = 0;
async function shortHostReady() {
  const now = Date.now();
  if (SHORT_HOST_OK && now - SHORT_HOST_AT < 5 * 60e3) return SHORT_HOST_OK === 1;
  SHORT_HOST_AT = now;
  let ok = false;
  try {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 1500);
    try {
      const r = await fetch(SHORT_HOST + '/health', { method: 'GET', signal: ctl.signal, cf: { cacheTtl: 0 } });
      ok = !!(r && r.status === 200);
    } finally { clearTimeout(timer); }
  } catch (_) { ok = false; }
  SHORT_HOST_OK = ok ? 1 : 2;
  return ok;
}
/* v1.9.31 · 🔗 공유 기사 4자리 초단축 — https://marketlive.kr/{4자리} (영소문자+숫자 4자리 · base36)
   · marketlive-short-route 워커가 marketlive.kr/{4자리|6자리} 요청을 이 워커의 /s/{code} 로 위임한다.
   · 예약어(SHORT_RESERVED)는 실제 페이지·라우트(about·privacy·en·ja·zh·api·assets·data·s·app·sw·robots·sitemap·favicon·manifest 등)와
     부딪히므로 절대 발급하지 않는다(라우터 marketlive-short-route 의 예약어 목록을 모두 포함).
   · 같은 기사 URL → salt 0 코드 재사용(결정형) · 코드 충돌 시 salt 1..11 재시도 → 그래도 안 되면 무작위 4자리.
   · 기존 6자리 코드(/uxpfhu · s.marketlive.kr/{6자리})는 KV 에 그대로 남아 있어 계속 작동한다(하위 호환). */
const SHORT_LEN = 4;
const SHORT_RESERVED = new Set([
  'about', 'privacy', 'en', 'ja', 'zh', 'api', 'assets', 'data', 's', 'app', 'sw', 'robots', 'sitemap', 'favicon', 'manifest',
  'home', 'news', 'docs', 'mail', 'blog', 'help', 'info', 'icon', 'test', 'live', 'menu', 'init', 'meta', 'font',
  'logo', 'card', 'view', 'page', 'auth', 'user', 'feed', 'list', 'link', 'open', 'maps', 'game', 'chat', 'apps',
  'admin', 'health', 'poll', 'report', 'tools', 'search', 'market', 'index', 'main', 'www', 'login', 'share', 'rss', 'ping',
]);
const SHORT_MAIN = 'https://marketlive.kr';
function shortCodeFor(u, salt) {
  return (hash32(String(u) + (salt ? '|' + salt : '')) + hash32('ml|' + String(u) + '|' + (salt || 0))).slice(0, SHORT_LEN).toLowerCase();
}
function shortCodeRand() {
  const A = 'abcdefghijklmnopqrstuvwxyz0123456789';
  let s = '';
  try {
    const b = new Uint8Array(SHORT_LEN);
    crypto.getRandomValues(b);
    for (let i = 0; i < SHORT_LEN; i++) s += A[b[i] % A.length];
  } catch (_) {
    for (let i = 0; i < SHORT_LEN; i++) s += A[Math.floor(Math.random() * A.length)];
  }
  return s;
}
function shortCodeOk(c) {
  return new RegExp('^[a-z0-9]{' + SHORT_LEN + '}$').test(c) && !SHORT_RESERVED.has(c);
}
/* v1.10.0 · 단축 링크 저장소 = Cloudflare D1 `marketlive-db` (short_links) — 무료 쓰기 10만 행/일 (KV 1천/일의 100배)
   ─ D1 정본 → KV `short:{code}` 하위호환(읽기 + D1 미스 시 1행 자동 백필) → Edge Cache(콜로) 폴백 → isolate 메모리.
   ─ D1 바인딩이 없거나(D1 장애·한도 소진) 쿼리가 실패해도 Edge/메모리(없으면 KV) 폴백으로 링크는 계속 발급·조회된다.
   ─ 같은 URL 재공유: D1 url 인덱스 역조회 → 있으면 쓰기 0(제목·사진·출처가 바뀐 경우에만 1행 UPDATE). */
const SHORT_MEM = new Map();
function shortMemSet(code, rec) { try { SHORT_MEM.set(code, rec); if (SHORT_MEM.size > 600) SHORT_MEM.delete(SHORT_MEM.keys().next().value); } catch (_) {} }
function shortEdgeReq(code) { return new Request('https://chartlive-proxy.chartlive.workers.dev/__short-store/' + code); }
async function d1First(env, sql, ...args) {
  if (!env.DB) return null;
  try { return (await env.DB.prepare(sql).bind(...args).first()) || null; } catch (_) { return null; }
}
async function d1Run(env, sql, ...args) {
  if (!env.DB) return null;
  try { return await env.DB.prepare(sql).bind(...args).run(); } catch (_) { return null; }
}
/* ══════════════════════════════════════════════════════════════════
   v1.10.28 · site 4.12.89 · 🎱 로또 연속 생성 누락 수정(uid 60초 100세트 · IP 일 1,000세트) · /health 운영 정보 제거 · 버전 단일 상수(WORKER_VERSION·SITE_VERSION)
   v1.10.27 · site 4.12.88 · 📰 리포트 헤드라인 관련성(잡기사 제외) · 기준일 괄호 분리 · 직전 세션 시간외 호가 제외
   v1.10.26 · site 4.12.86 · 🔁 KV put 일 1,000회 초과(429) 0원 영구 해결
   ─ Cloudflare 무료 Workers KV put 하루 1,000회 한도(초과 시 09:00 KST 해제까지 429).
   ─ 이미 연결된 D1(env.DB · 무료 쓰기 100,000/일 = KV의 100배)을 제네릭 KV 저장소로 쓴다.
   ─ 읽기: D1(kv_store) 우선 → 미스 시 기존 KV(json) 폴백. KV 에서 읽은 값은 D1 로 1회 백필(키 100% 하위호환).
   ─ 쓰기: D1 만 (D1 불가 시에만 KV 폴백 — 그때는 예전과 같이 동작).
   ══════════════════════════════════════════════════════════════════ */
let D1KV_READY = false;
async function d1kvReady(env) {
  if (!env || !env.DB) return false;
  if (D1KV_READY) return true;
  try {
    await env.DB.prepare('CREATE TABLE IF NOT EXISTS kv_store (k TEXT PRIMARY KEY, v TEXT NOT NULL, exp INTEGER NOT NULL DEFAULT 0, ts INTEGER NOT NULL)').run();
    D1KV_READY = true;
    return true;
  } catch (_) { return false; }
}
async function d1kvGet(env, key) {
  if (!(await d1kvReady(env))) return null;
  try {
    const row = await env.DB.prepare('SELECT v, exp FROM kv_store WHERE k=?1').bind(key).first();
    if (!row || row.v == null) return null;
    if (num(row.exp) > 0 && num(row.exp) < Date.now()) return null;
    try { return JSON.parse(row.v); } catch (_) { return null; }
  } catch (_) { return null; }
}
async function d1kvPut(env, key, val, ttlSec) {
  if (!(await d1kvReady(env))) return false;
  try {
    const exp = ttlSec ? Date.now() + ttlSec * 1000 : 0;
    const v = typeof val === 'string' ? val : JSON.stringify(val);
    await env.DB.prepare('INSERT INTO kv_store (k,v,exp,ts) VALUES (?1,?2,?3,?4) ON CONFLICT(k) DO UPDATE SET v=?2, exp=?3, ts=?4').bind(key, v, exp, Date.now()).run();
    return true;
  } catch (_) { return false; }
}
/* D1 우선 → KV(json) 폴백 → 있으면 D1 로 1회 백필 */
async function kvD1FirstJson(env, key, ttlSec) {
  const d1 = await d1kvGet(env, key);
  if (d1 != null) return d1;
  let kv = null;
  try { kv = env.KIS_KV ? await env.KIS_KV.get(key, 'json') : null; } catch (_) { kv = null; }
  if (kv != null) { try { await d1kvPut(env, key, kv, ttlSec || 0); } catch (_) {} }
  return kv;
}
const SHORT_COLS = 'code,url,title,img,src,created_at';
function shortRecOf(row) {
  return { u: row.url, t: row.title || '', i: row.img || '', s: row.src || '', ts: num(row.created_at) || 0, len: String(row.code || '').length };
}
async function shortLookup(env, code) {
  const m = SHORT_MEM.get(code);
  if (m && m.u) return m;
  /* 1) D1 정본 — PK 인덱스 1행 조회 */
  const row = await d1First(env, 'SELECT ' + SHORT_COLS + ', expires_at FROM short_links WHERE code=?1', code);
  if (row && row.url && !(row.expires_at && num(row.expires_at) < Date.now())) {
    const rec = shortRecOf(row); shortMemSet(code, rec); return rec;
  }
  /* 2) KV 하위호환 — D1에 없으면 KV short:{code} 1회 읽고, 있으면 D1에 1행 자동 백필(이후 D1이 정본) */
  let rec = null;
  try { rec = env.KIS_KV ? await env.KIS_KV.get('short:' + code, 'json') : null; } catch (_) { rec = null; }
  if (rec && rec.u) {
    shortMemSet(code, rec);
    await d1Run(env,
      'INSERT OR IGNORE INTO short_links(code,url,title,img,src,created_at,updated_at,expires_at) VALUES (?1,?2,?3,?4,?5,?6,?7,NULL)',
      code, rec.u, rec.t || '', rec.i || '', rec.s || '', num(rec.ts) || Date.now(), Date.now());
    return rec;
  }
  /* 3) Edge Cache(콜로) 폴백 — D1·KV에 없는 보관분도 조회 */
  try {
    const hit = await caches.default.match(shortEdgeReq(code));
    if (hit) { const j = await hit.json(); if (j && j.u) { shortMemSet(code, j); return j; } }
  } catch (_) {}
  return null;
}
async function shortStore(env, code, rec) {
  const now = Date.now();
  if (env.DB) {
    const r = await d1Run(env,
      'INSERT OR IGNORE INTO short_links(code,url,title,img,src,created_at,updated_at,expires_at) VALUES (?1,?2,?3,?4,?5,?6,?7,NULL)',
      code, rec.u, rec.t || '', rec.i || '', rec.s || '', num(rec.ts) || now, now);
    if (r && r.success && r.meta && r.meta.changes > 0) { shortMemSet(code, rec); return 'd1'; }
    if (r && r.success && r.meta && r.meta.changes === 0) return 'd1-collision';   /* code 충돌 → 호출부에서 다음 후보 */
    /* D1 불가(오류·한도) → Edge/메모리 폴백 */
  } else if (env.KIS_KV) {
    try { await env.KIS_KV.put('short:' + code, JSON.stringify(rec), { expirationTtl: SHORT_TTL }); shortMemSet(code, rec); return 'kv'; } catch (_) {}
  }
  shortMemSet(code, rec);
  try {
    await caches.default.put(shortEdgeReq(code), new Response(JSON.stringify(rec), {
      headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'public, max-age=' + SHORT_TTL },
    }));
  } catch (_) {}
  return 'edge';
}
async function shortSave(env, body) {
  const tu = safeFetchUrl(String((body && body.url) || ''));
  if (!tu) return { ok: false, error: 'bad url' };
  if (!env.DB && !env.KIS_KV) return { ok: false, error: 'storage unavailable' };
  const u = tu.toString();
  const title = String((body && body.title) || '').replace(/\s+/g, ' ').trim().slice(0, 140);
  const src = String((body && body.src) || '').replace(/\s+/g, ' ').trim().slice(0, 40);
  const imgU = safeFetchUrl(String((body && body.img) || ''));
  const img = imgU ? imgU.toString() : '';
  const now = Date.now();

  /* 0) 같은 URL 역조회 — 있으면 쓰기 0(제목·사진·출처가 다를 때만 1행 UPDATE). 레거시 중복(6+4자리)은 4자리 우선 */
  const hit = await d1First(env, 'SELECT ' + SHORT_COLS + ' FROM short_links WHERE url=?1 ORDER BY (length(code)=4) DESC, created_at ASC LIMIT 1', u);
  if (hit && hit.code) {
    const rt = hit.title || '', ri = hit.img || '', rs = hit.src || '';
    const nt = title || rt, ni = img || ri, ns = src || rs;
    const same = nt === rt && ni === ri && ns === rs;
    const rec = { u, t: nt, i: ni, s: ns, ts: num(hit.created_at) || now, len: hit.code.length };
    shortMemSet(hit.code, rec);
    if (same) return { ok: true, code: hit.code, reused: true, wrote: false, path: '/' + hit.code, shortUrl: SHORT_MAIN + '/' + hit.code, store: 'd1' };
    const up = await d1Run(env, 'UPDATE short_links SET title=?1, img=?2, src=?3, updated_at=?4 WHERE code=?5', nt, ni, ns, now, hit.code);
    return { ok: true, code: hit.code, reused: true, wrote: !!(up && up.success), path: '/' + hit.code, shortUrl: SHORT_MAIN + '/' + hit.code, store: 'd1' };
  }

  /* 1) 새 코드 — 결정형 salt 0..11 → 무작위 4자리 */
  let code = '', rec = null, reused = false;
  for (let salt = 0; salt < 12 && !code; salt++) {
    const c = shortCodeFor(u, salt ? salt : 0);
    if (!shortCodeOk(c)) continue;
    const cur = await shortLookup(env, c);
    if (!cur) { code = c; break; }
    if (cur.u === u) { code = c; reused = true; rec = cur; break; }
  }
  for (let tries = 0; tries < 8 && !code; tries++) {
    const c = shortCodeRand();
    if (!shortCodeOk(c)) continue;
    const cur = await shortLookup(env, c);
    if (!cur) code = c;
  }
  if (!code) return { ok: false, error: 'code collision' };
  const out = { u, t: title || (rec && rec.t) || '', i: img || (rec && rec.i) || '', s: src || (rec && rec.s) || '', ts: (rec && rec.ts) || now, len: SHORT_LEN };
  /* 같은 기사 재공유로 제목·사진·출처가 그대로면 쓰기 0 */
  if (reused && rec && rec.u === u && (rec.t || '') === out.t && (rec.i || '') === out.i && (rec.s || '') === out.s) {
    shortMemSet(code, rec);
    return { ok: true, code, reused: true, wrote: false, path: '/' + code, shortUrl: SHORT_MAIN + '/' + code, store: env.DB ? 'd1' : 'kv' };
  }
  if (reused && rec && env.DB) {
    const up = await d1Run(env, 'UPDATE short_links SET title=?1, img=?2, src=?3, updated_at=?4 WHERE code=?5', out.t, out.i, out.s, now, code);
    shortMemSet(code, out);
    return { ok: true, code, reused: true, wrote: !!(up && up.success), path: '/' + code, shortUrl: SHORT_MAIN + '/' + code, store: 'd1' };
  }
  const store = await shortStore(env, code, out);
  if (store === 'd1-collision') return { ok: false, error: 'code collision' };
  return { ok: true, code, reused: false, wrote: true, path: '/' + code, shortUrl: SHORT_MAIN + '/' + code, store };
}
/* v4.12.22 · 단축코드 응답 — /s/:code 와 루트 /:code(s.marketlive.kr/{6자리}) 공용 */
async function shortLinkResponse(env, ctx, code, request) {
  const rec = await shortLookup(env, code);
  const ua = request.headers.get('user-agent') || '';
  const isBot = BOT_UA.test(ua);
  if (!rec || !rec.u) {
    /* v1.9.35 · marketlive-short-route 가 보낸 조회 요청이면 '없음' 신호만 돌려주고, 라우터가 오리진으로 패스스루한다 */
    if (request.headers.get('x-short-route-probe')) return new Response(null, { status: 404, headers: { 'x-short-miss': '1', 'cache-control': 'no-store' } });
    if (!isBot) return new Response(null, { status: 302, headers: { location: SITE_URL, 'cache-control': 'no-store' } });
    return new Response(shareHtml({ title: '마켓라이브 · 실시간 증시', desc: brandDesc('실시간 시세·수급·차트와 함께 보기'), image: SHARE_FALLBACK_IMG, link: SITE_URL, publisher: 'marketlive.kr' }),
      { status: 404, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } });
  }
  let appLink = SITE_URL + '?nav=news&article=' + encodeURIComponent(rec.u);
  /* v4.12.80 · 자기참조 방지 — 대상이 우리 앱(marketlive.kr) 내부 주소면 article= 를 붙이지 않는다 */
  try { const ru = new URL(rec.u); if (/(^|\.)marketlive\.kr$/i.test(ru.hostname)) { const q = new URLSearchParams(ru.search); q.delete('article'); const qs2 = q.toString(); appLink = 'https://marketlive.kr' + (ru.pathname === '/' || !ru.pathname ? '/?nav=news' + (qs2 ? '&' + qs2 : '') : ru.pathname + (qs2 ? '?' + qs2 : '')); } } catch (_) {}
  /* 사람·일반 브라우저 → 앱으로 즉시 이동(봇에게는 절대 302 금지) */
  if (!isBot) return new Response(null, { status: 302, headers: { location: appLink, 'cache-control': 'no-store' } });
  let title = rec.t || '', desc = '', image = shareImgOk(rec.i) ? rec.i : '', pub = rec.s || '';
  try { pub = pub || (new URL(rec.u)).hostname.replace(/^www\./, ''); } catch (_) {}
  /* v4.8.26 · 제목이 이미 저장돼 있어도 사진이 비어 있으면 원문 메타(og:image)를 확인한다 —
     예전엔 title 이 있으면 shareMeta 를 건너뛰어 사진 없이 저장된 단축링크가 늘 og-banner 로 떨어졌다. */
  if (!title || !image) {
    let m = null;
    try { m = await shareMeta(rec.u, ctx); } catch (_) {}
    if (m) {
      if (!title) title = m.title || '';
      desc = desc || m.desc || '';
      if (!image && shareImgOk(m.image)) image = m.image;
      pub = pub || m.publisher || '';
    }
  }
  /* rec.i·원문 사진 둘 다 없을 때만 shareImg 가 SHARE_FALLBACK_IMG(og-banner)를 돌려준다 */
  return new Response(shareHtml({ title: (title || '마켓라이브 뉴스').slice(0, 120), desc: brandDesc(desc || '실시간 시세·수급·차트와 함께 보기'), image: shareImg(image), link: appLink, publisher: pub }),
    { status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=300', 'x-share': 'short' } });
}
function shareHtml(o) {
  const title = escHtmlShare(o.title);
  const desc = escHtmlShare(o.desc);
  const img = escHtmlShare(o.image);
  const link = escHtmlShare(o.link);
  return '<!doctype html><html lang="ko"><head><meta charset="utf-8">' +
    '<title>' + title + '</title>' +
    '<meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<meta property="og:type" content="article">' +
    '<meta property="og:site_name" content="마켓라이브 · 실시간 증시">' +
    '<meta property="og:title" content="' + title + '">' +
    '<meta property="og:description" content="' + desc + '">' +
    '<meta property="og:image" content="' + img + '">' +
    '<meta property="og:url" content="' + link + '">' +
    '<meta name="twitter:card" content="summary_large_image">' +
    '<meta name="twitter:title" content="' + title + '">' +
    '<meta name="twitter:description" content="' + desc + '">' +
    '<meta name="twitter:image" content="' + img + '">' +
    (o.redirect ? '<meta http-equiv="refresh" content="0;url=' + link + '">' : '') +
    '</head><body style="margin:0;font:16px/1.5 -apple-system,BlinkMacSystemFont,\'Apple SD Gothic Neo\',sans-serif;background:#0b1120;color:#e8eefc">' +
    '<div style="max-width:640px;margin:0 auto;padding:28px 20px">' +
    '<div style="font-size:13px;letter-spacing:.08em;color:#8fa3c8">마켓라이브 · 실시간 시세</div>' +
    '<h1 style="font-size:22px;line-height:1.35;margin:10px 0 12px">' + title + '</h1>' +
    (desc ? '<p style="color:#b9c7e0;margin:0 0 18px">' + desc + '</p>' : '') +
    '<a href="' + link + '" style="display:inline-block;padding:13px 20px;border-radius:999px;background:#2f6df6;color:#fff;text-decoration:none;font-weight:700">기사 열기 →</a>' +
    '<p style="color:#7f92b4;font-size:12px;margin-top:22px">' + escHtmlShare(o.publisher || '') + '</p>' +
    '</div></body></html>';
}

/* ══════════════════════════════════════════════════════════════════
   v1.8.4 (사이트 v4.8.4) · 📰 마켓라이브 데일리 시황 리포트 (장전·장마감)
   ─ GET /report/daily?type=pre|close|auto&date=YYYY-MM-DD&refresh=1
   ─ KST 평일 08:25(장전) · 15:50(장마감) Cron → daily_report:{YYYY-MM-DD}:{type} (KV 14일)
   ─ 무료 Cloudflare Workers AI + KIS_KV + 실시간 수집 데이터만 사용 (유료 API 0원)
   ─ 프롬프트 규칙: 제공된 실제 수치·헤드라인만 인용, 없는 숫자·발언 지어내기 금지.
     AI 실패·검증 탈락 시에도 수집 수치로 결정형 리포트를 반드시 반환한다.
   ══════════════════════════════════════════════════════════════════ */
const RPT_TTL = 14 * 86400;                 // KV 보관 14일
const RPT_RECENT_MAX = 24;                  // 8타임 × 3일치 발행 이력
const RPT_SITE = 'https://marketlive.kr/?nav=report';
const RPT_DOW = ['일', '월', '화', '수', '목', '금', '토'];
const RPT_FLIGHT = new Map();               // isolate 내 singleflight — 같은 키 생성 1회만

/* ── v1.8.5 (사이트 v4.8.5) · 국장 4타임 + 미장 4타임 = 8타임 체제 ──
     kr: KST 분(평일) · ny: 뉴욕 현지 분(거래일 월~금).
     서머타임은 뉴욕 시계를 직접 읽어 자동 대응한다 (겨울 22:30 → 서머 21:30 등). */
const RPT_TYPES = {
  pre:     { label: '국장 장전', icon: '🌅', market: 'kr', kr: 8 * 60 + 25, at: '평일 08:25' },
  noon:    { label: '국장 오전', icon: '☀️', market: 'kr', kr: 11 * 60 + 30, at: '평일 11:30' },
  pm:      { label: '국장 오후', icon: '⚡', market: 'kr', kr: 13 * 60 + 30, at: '평일 13:30' },
  /* v1.9.34 · 국장 마감 리포트 15:40 → 15:50 KST (선물 주간장 15:45 마감 이후 — 소라 마감 검수 P1-3) */
  close:   { label: '국장 마감', icon: '🌇', market: 'kr', kr: 15 * 60 + 50, at: '평일 15:50' },
  uspre:   { label: '미장 장전', icon: '🌙', market: 'us', ny: 8 * 60 + 30, at: '개장 1시간 전(한국 22:30·서머 21:30)' },
  us1:     { label: '미장 전반', icon: '🇺🇸', market: 'us', ny: 11 * 60 + 30, at: '개장 2시간 후(한국 01:30·서머 00:30)' },
  us2:     { label: '미장 후반', icon: '🔥', market: 'us', ny: 14 * 60, at: '마감 2시간 전(한국 04:00·서머 03:00)' },
  usclose: { label: '미장 마감', icon: '🏁', market: 'us', ny: 16 * 60 + 10, at: '마감 10분 후(한국 06:10·서머 05:10)' },
  urgent:  { label: '국장 급변', icon: '🚨', market: 'kr', kr: null, at: '요청 시', ondemand: true },
};
const RPT_TYPE_KEYS = ['pre', 'noon', 'pm', 'close', 'uspre', 'us1', 'us2', 'usclose'];
const RPT_TYPE_ALL = RPT_TYPE_KEYS.concat(['urgent']);

/* 타임별 4섹션 — 미장 타임은 미 지수·빅테크·금리·달러 중심으로 제목을 바꾼다 */
const RPT_SECTIONS = {
  pre: [['오늘 시장 한눈에 보기', '🌐'], ['반도체·주요 섹터 체크', '💾'], ['환율·금리·매크로 흐름', '💱'], ['오늘/내일 체크 일정 & 마켓라이브 한 줄 전략', '📅']],
  close: [['오늘 시장 한눈에 보기', '🌐'], ['반도체·주요 섹터 체크', '💾'], ['환율·금리·매크로 흐름', '💱'], ['오늘/내일 체크 일정 & 마켓라이브 한 줄 전략', '📅']],
  noon: [['오전장 한눈에 보기', '🌐'], ['주도 섹터·특징주 체크', '💾'], ['수급·환율·금리 흐름', '💱'], ['오후장 관전 포인트 & 한 줄 전략', '📅']],
  pm: [['오후장 한눈에 보기', '🌐'], ['수급·선물 변화 체크', '💾'], ['환율·금리·매크로 흐름', '💱'], ['막판 관전 포인트 & 한 줄 전략', '📅']],
  urgent: [['급변 흐름 한눈에 보기', '🌐'], ['급등·급락 섹터 체크', '💾'], ['수급·환율·금리 흐름', '💱'], ['남은 장 관전 포인트 & 한 줄 전략', '📅']],
  uspre: [['미장 장전 한눈에 보기', '🌐'], ['프리마켓 빅테크·반도체 체크', '💾'], ['금리·달러·원자재 흐름', '💱'], ['오늘 밤 지표·실적 & 관전 포인트', '📅']],
  us1: [['미장 전반 흐름 한눈에 보기', '🌐'], ['빅테크·반도체 장중 체크', '💾'], ['금리·달러·원자재 흐름', '💱'], ['후반장 관전 포인트 & 한 줄 전략', '📅']],
  us2: [['미장 후반 추세 한눈에 보기', '🌐'], ['빅테크·반도체 장중 체크', '💾'], ['미10년물·달러·원자재 흐름', '💱'], ['마감까지 관전 포인트 & 한 줄 전략', '📅']],
  usclose: [['미장 마감 한눈에 보기', '🌐'], ['빅테크·반도체 마감 체크', '💾'], ['금리·달러·원자재 마감', '💱'], ['애프터마켓 & 오늘 국장 영향', '📅']],
};
const rptSecs = (type) => RPT_SECTIONS[type] || RPT_SECTIONS.pm;
const rptMeta = (type) => RPT_TYPES[type] || RPT_TYPES.pm;
const rptTypeLabel = (type) => rptMeta(type).label;
const rptIsUs = (type) => rptMeta(type).market === 'us';

/* 뉴욕 현지 시계 — 서머타임 자동 */
const NY_FMT = new Intl.DateTimeFormat('en-US', {
  timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short',
});
const NY_DOW = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };
function nyParts() {
  const o = {};
  for (const p of NY_FMT.formatToParts(new Date())) o[p.type] = p.value;
  const h = (+o.hour) % 24, m = +o.minute;
  return { ymd: o.year + o.month + o.day, mins: h * 60 + m, dow: NY_DOW[o.weekday] != null ? NY_DOW[o.weekday] : 0, hm: pad2(h) + ':' + pad2(m) };
}

function rptDash(ymd) {
  const s = String(ymd || '').replace(/[^0-9]/g, '');
  return s.length === 8 ? s.slice(0, 4) + '-' + s.slice(4, 6) + '-' + s.slice(6, 8) : String(ymd || '');
}
function rptCompact(d) { return String(d || '').replace(/[^0-9]/g, '').slice(0, 8); }
function rptDow(ymd) { const s = rptCompact(ymd); return s.length === 8 ? new Date(Date.UTC(+s.slice(0, 4), +s.slice(4, 6) - 1, +s.slice(6, 8))).getUTCDay() : 0; }
function rptDateLabel(ymd) {
  const s = rptCompact(ymd);
  if (s.length !== 8) return String(ymd || '');
  return `${+s.slice(0, 4)}년 ${+s.slice(4, 6)}월 ${+s.slice(6, 8)}일 (${RPT_DOW[rptDow(s)]})`;
}
function rptShiftYmd(ymd, days) {
  const s = rptCompact(ymd);
  const t = Date.UTC(+s.slice(0, 4), +s.slice(4, 6) - 1, +s.slice(6, 8)) + days * 86400000;
  const d = new Date(t);
  return '' + d.getUTCFullYear() + pad2(d.getUTCMonth() + 1) + pad2(d.getUTCDate());
}
/* 표시용 숫자 포맷 — 1234567.8 → '1,234,567.80' */
function rptNum(v, dp = 2) {
  const n = Number(v);
  if (!isFinite(n)) return '—';
  const neg = n < 0;
  const a = Math.abs(n);
  const fx = a.toFixed(dp);
  const parts = fx.split('.');
  let out = '';
  const s = parts[0];
  for (let i = 0; i < s.length; i++) out += s[i] + (s.length - i > 1 && (s.length - i - 1) % 3 === 0 ? ',' : '');
  return (neg ? '-' : '') + out + (parts[1] ? '.' + parts[1] : '');
}
function rptPct(v, dp = 2) {
  const n = Number(v);
  if (!isFinite(n)) return '';
  return (n > 0 ? '+' : '') + n.toFixed(dp) + '%';
}
/* v4.12.53 · DRAMeXchange 현물가 등락 표기 — 방향(+/-)과 폭(달러·%)을 항상 붙인다.
   chg 0 → 보합 · chg 누락 → '등락 미제공'(지어내기 금지). pct = chg / (avg − chg) × 100. */
function rptDramChgStr(d) {
  if (!d || d.avg == null || !isFinite(Number(d.avg))) return '';
  if (d.chg == null || d.chg === '' || !isFinite(Number(d.chg))) return ' (등락 미제공)';
  const chg = Number(d.chg), avg = Number(d.avg);
  if (chg === 0) return ' (0.000, 보합)';
  const prev = avg - chg;
  const pct = prev > 0 ? (chg / prev * 100) : null;
  const sgn = chg > 0 ? '+' : '-';
  const pctS = pct == null ? '' : ', ' + (pct > 0 ? '+' : pct < 0 ? '-' : '±') + rptNum(Math.abs(pct), 2) + '%';
  return ' (' + sgn + rptNum(Math.abs(chg), 3) + pctS + ')';
}
function rptDramDateShort(s) {
  const v = String(s || '');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) return v;
  /* v1.10.13 · 발표일이 4일 이상 지났으면 '지연' 배지 분리(소라 P2-5) */
  const t = Date.parse(v + 'T00:00:00+09:00');
  const age = isFinite(t) ? Math.floor((Date.now() - t) / 86400000) : 0;
  return v.slice(5).replace('-', '.') + (age >= 4 ? ' · ' + age + '일 지연 발표' : '');
}
function rptDir(v) { const n = Number(v); return !isFinite(n) || n === 0 ? 'flat' : (n > 0 ? 'up' : 'down'); }
function rptEok(v) {
  const n = Number(v);
  if (!isFinite(n) || v === null || v === undefined) return null;
  return (n > 0 ? '+' : '') + rptNum(Math.round(n), 0) + '억';
}
function rptSignedEok(v) {   // '1,234억 순매수' / '1,234억 순매도'
  const n = Number(v);
  if (!isFinite(n) || v === null || v === undefined) return '—';
  return rptNum(Math.abs(Math.round(n)), 0) + '억원 ' + (n > 0 ? '순매수' : n < 0 ? '순매도' : '보합');
}
/* v1.9.25 · 원 → '23.05조' (거래대금 표기) */
function rptJo(v) {
  const n = Number(v);
  if (v === null || v === undefined || !isFinite(n) || n <= 0) return null;
  return (n / 1e12).toFixed(2) + '조';
}
/* v1.9.25 · 거래대금(KRX·NXT·통합) 한 줄 문장 — 리포트 본문·결정형·보강 공용 */
function rptTurnoverStr(t) {
  if (!t) return '';
  const one = (nm, o) => {
    if (!o) return null;
    const p = [];
    const kr = rptJo(o.krx), nx = rptJo(o.nxt), tt = rptJo(o.total);
    if (kr) p.push('KRX ' + kr);
    if (nx) p.push('NXT ' + nx);
    if (tt) p.push('통합 ' + tt);
    return p.length ? nm + ' ' + p.join(' · ') : null;
  };
  const rows = [one('코스피', t.kospi), one('코스닥', t.kosdaq)].filter(Boolean);
  const hasPerNxt = rows.some((x) => /NXT/.test(x));
  const hasPerTot = rows.some((x) => /통합/.test(x));
  if (rptJo(t.nxtTotal) && !hasPerNxt) rows.push('NXT 전체 ' + rptJo(t.nxtTotal));
  if (rptJo(t.total) && !hasPerTot) rows.push('통합 전체 ' + rptJo(t.total));
  return rows.join(' / ');
}
const rptSafe = (p, ms = 15000) => Promise.race([
  Promise.resolve(p).catch(() => null),
  new Promise((res) => setTimeout(() => res(null), ms)),
]);

async function rptKVGet(env, key) {
  /* v1.10.26 · D1 우선 → KV 폴백 */
  const d = await d1kvGet(env, key);
  if (d != null) return d;
  let kv = null;
  try { kv = env.KIS_KV ? await env.KIS_KV.get(key, 'json') : null; } catch (_) { kv = null; }
  if (kv != null) { try { await d1kvPut(env, key, kv, 14 * 86400); } catch (_) {} }
  return kv;
}
async function rptKVPut(env, key, val, ttl) {
  const ok = await d1kvPut(env, key, val, ttl || 0);
  if (ok) return;
  try { if (env.KIS_KV) await env.KIS_KV.put(key, JSON.stringify(val), ttl ? { expirationTtl: ttl } : undefined); } catch (_) {}
}
/* v4.12.22 · 타임의 '정기 발행 시각'을 UTC 에폭(ms)으로 — KV 저장 순서와 무관하게 날짜+타임 순서를 비교 */
function rptNyOffsetAt(ms) {
  const n = nyPartsAt(ms);
  const wall = Date.UTC(+n.ymd.slice(0, 4), +n.ymd.slice(4, 6) - 1, +n.ymd.slice(6, 8), Math.floor(n.mins / 60), n.mins % 60);
  return Math.round((ms - wall) / 60000);
}
function rptSlotEpoch(date, type) {
  const s = rptCompact(date);
  if (s.length !== 8) return 0;
  const meta = rptMeta(type);
  const base = Date.UTC(+s.slice(0, 4), +s.slice(4, 6) - 1, +s.slice(6, 8));
  if (meta.market === 'us') {
    const mins = meta.ny != null ? meta.ny : 16 * 60 + 10;
    const guess = base + mins * 60000 + 5 * 3600000;   // EST(UTC-5) 가정 후 실제 오프셋(서머 자동) 보정
    const off = rptNyOffsetAt(guess);
    return base + (mins + off) * 60000;
  }
  const mins = meta.kr != null ? meta.kr : 15 * 60 + 50;
  return base + (mins - 9 * 60) * 60000;
}
function rptSortRecent(items) {
  return (items || []).slice().sort((a, b) => (rptSlotEpoch(b.date, b.type) - rptSlotEpoch(a.date, a.type)) || ((b.ts || 0) - (a.ts || 0)));
}
async function rptRecent(env) {
  const raw = await rptKVGet(env, 'daily_report:recent');
  const items = Array.isArray(raw) ? raw : (raw && Array.isArray(raw.items) ? raw.items : []);
  /* v4.12.22 · 저장(갱신) 순서가 아니라 실제 타임 순서(최신 타임이 맨 앞)로 정렬해 돌려준다 */
  return rptSortRecent(items.filter((x) => x && x.date && RPT_TYPES[x.type])).slice(0, RPT_RECENT_MAX);
}
/* 가장 최근 타임의 유효 리포트 — v4.12.22 · KV 저장 순서가 아니라 '지금 시각 기준 가장 최근 타임'(rptGuessSlot) 우선.
   · 과거 타임 리포트를 refresh 로 다시 저장해도 최신 타임이 그 낡은 타임으로 바뀌지 않는다.
   · 미국 정규장 마감(16:10 ET ≈ 06:10 KST)이 지나면 기대 타임은 usclose — 그 리포트가 아직 없으면 null 을 돌려
     호출부(reportDaily latest)가 그 자리에서 usclose 를 생성한다. */
async function rptLatestReport(env) {
  const cands = rptLatestSlotCandidates();
  /* 1) 지금 시각 기준 가장 최근 타임 → 그 다음 타임 순으로 KV 확인 (방금 발행된 최신 리포트가 바로 잡히게) */
  for (const c of cands.slice(0, 3)) {
    const gDash = rptDash(c.ymd);
    const hit = await rptKVGet(env, `daily_report:${gDash}:${c.type}`);
    if (hit && hit.ok) return hit;
    const lt = await rptKVGet(env, `daily_report:latest:${c.type}`);
    if (lt && lt.ok && lt.date === gDash) return lt;
  }
  /* 2) 최근 발행 이력에 실제로 남아 있는 가장 새 리포트(지금 시각 이전 타임만) — 상위 타임 KV 가 비었을 때의 안전망 */
  const recent = await rptRecent(env);
  const now = Date.now() + 5 * 60e3;
  for (const r of recent) {
    if (!r || !r.date || !RPT_TYPES[r.type]) continue;
    if (rptSlotEpoch(r.date, r.type) > now) continue;
    const hit = await rptKVGet(env, `daily_report:${r.date}:${r.type}`);
    if (hit && hit.ok) return hit;
  }
  return null;
}

/* 지금 시각에 발행 시각이 된 타임들 — 5분 크론이 부르면 ±4분 창 안에서만 실행 */
function rptDueSlots() {
  const p = kstParts();
  const kdow = p.date.getUTCDay();
  const ny = nyParts();
  const out = [];
  for (const t of RPT_TYPE_KEYS) {
    const d = RPT_TYPES[t];
    if (d.market === 'kr') {
      /* v4.12.69 · KRX 휴장일에는 국장 리포트(장전·오전·오후·마감)를 자동 발행하지 않는다 */
      if (kdow >= 1 && kdow <= 5 && !isKrHolYmd(p.ymd) && d.kr != null && p.mins >= d.kr && p.mins <= d.kr + 4) out.push({ type: t, ymd: p.ymd });
    } else if (ny.dow >= 1 && ny.dow <= 5 && d.ny != null && ny.mins >= d.ny && ny.mins <= d.ny + 4) {
      out.push({ type: t, ymd: ny.ymd });   // 미장 리포트 날짜 = 미국 거래일(뉴욕 날짜)
    }
  }
  return out;
}
/* 특정 타임의 '가장 최근 발행 시각' 날짜 — 오늘 차례가 아직 안 왔으면 직전 영업일 */
function rptSlotDate(type) {
  const d = rptMeta(type);
  const p = kstParts();
  if (d.ondemand) return { ymd: p.ymd, pending: false };   // 요청 시 생성 — 오늘 날짜
  if (d.market === 'us') {
    const ny = nyParts();
    const tgt = d.ny != null ? d.ny : 16 * 60 + 10;
    if (ny.dow >= 1 && ny.dow <= 5 && ny.mins >= tgt) return { ymd: ny.ymd, pending: false };
    let ymd = ny.ymd;
    for (let i = 0; i < 8; i++) {
      ymd = rptShiftYmd(ymd, -1);
      if (rptDow(ymd) >= 1 && rptDow(ymd) <= 5) break;
    }
    return { ymd, pending: true };
  }
  const tgt = d.kr != null ? d.kr : 15 * 60 + 50;
  const dow = p.date.getUTCDay();
  if (dow >= 1 && dow <= 5 && !isKrHolYmd(p.ymd) && p.mins >= tgt) return { ymd: p.ymd, pending: false };
  let ymd = p.ymd;
  for (let i = 0; i < 12; i++) {
    ymd = rptShiftYmd(ymd, -1);
    if (rptDow(ymd) >= 1 && rptDow(ymd) <= 5 && !isKrHolYmd(ymd)) break;
  }
  return { ymd, pending: true };
}
/* v1.9.35 · 8타임 중 '지금 시각 기준 가장 최근 타임' 후보 — 국장·미장 8개 타임을 각 타임의 정기 발행 에폭으로 합쳐 내림차순 정렬한다.
   · 이전(1.9.34 이하)은 평일 15:50 이후면 무조건 국장 마감(close)을 먼저 반환했다 — 그래서 22:30 KST 에 막 발행된 미장 장전(uspre)이
     22:30~23:59 KST 동안 '최신'에서 계속 가려졌다(12/22 밤 제보). 이제 시각 비교는 타임 에폭 하나로만 한다. */
function rptLatestSlotCandidates() {
  const out = [];
  for (const t of RPT_TYPE_KEYS) {
    const sd = rptSlotDate(t);
    out.push({ type: t, ymd: sd.ymd, pending: !!sd.pending, epoch: rptSlotEpoch(rptDash(sd.ymd), t) });
  }
  out.sort((a, b) => (b.epoch - a.epoch) || (RPT_TYPE_KEYS.indexOf(b.type) - RPT_TYPE_KEYS.indexOf(a.type)));
  return out;
}
/* 지금 시각 기준 가장 가까운 직전 타임(국장·미장 통합 비교) */
function rptGuessSlot() {
  const due = rptDueSlots();
  if (due.length) return due[0];
  const c = rptLatestSlotCandidates()[0];
  return c ? { type: c.type, ymd: rptCompact(c.ymd) } : { type: 'usclose', ymd: rptCompact(rptSlotDate('usclose').ymd) };
}

/* ── 실시간 데이터 수집 — CNBC · 네이버 · KIS · 업비트 · Yahoo · DRAMeXchange · 인베스팅 캘린더 · RSS ── */
/* v1.9.32 · 뉴욕 날짜('YYYY-MM-DD') → 그날 뉴욕 정규장 마감 16:00 ET 의 UTC ms (서머타임 자동) */
function rptNyDateMs(ymd) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(ymd || '').trim());
  if (!m) return NaN;
  const wall = Date.UTC(+m[1], +m[2] - 1, +m[3], 16, 0);
  const off = rptNyOffsetAt(wall + 5 * 3600e3);   // EST -300 / EDT -240 (분)
  return wall + off * 60000;
}
async function rptCnbcQuotes(symbols) {
  const url = 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
    encodeURIComponent(symbols.join('|')) +
    '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';
  const r = await fetch(url, { headers: { 'user-agent': NAVER_UA, accept: 'application/json' } });
  if (!r.ok) throw new Error('cnbc ' + r.status);
  const j = await r.json();
  const raw = j && j.FormattedQuoteResult && j.FormattedQuoteResult.FormattedQuote;
  const list = Array.isArray(raw) ? raw : (raw ? [raw] : []);
  const out = {};
  for (const q of list) {
    if (!q || q.code !== 0) continue;
    const p = num(q.last);
    if (!(p > 0)) continue;
    const cRaw = String(q.change == null ? '' : q.change);
    const pcRaw = String(q.change_pct == null ? '' : q.change_pct);
    const isUnch = /unch/i.test(cRaw) || /unch/i.test(pcRaw);
    const c = /unch/i.test(cRaw) ? 0 : num(cRaw);
    const pc = /unch/i.test(pcRaw) ? 0 : num(pcRaw.replace('%', ''));
    /* v4.12.22 · 실제 기준 시각(ms)·거래 상태 — last_time(정규장 마지막 체결) · curmktstatus(REG_MKT/POST_MKT/PRE_MKT) */
    /* v1.9.32 · CNBC last_time 이 날짜만('YYYY-MM-DD')이면 뉴욕 '현지 날짜'다 — UTC 00:00 으로 읽으면
       뉴욕 시각이 전날 19:00 이 되어 '전일 종가 12.20'(실제 12.21) 같은 하루 전 날짜 오류가 났다. */
    const ltRaw = String(q.last_time || '');
    const pt = /^\d{4}-\d{2}-\d{2}$/.test(ltRaw.trim()) ? rptNyDateMs(ltRaw) : Date.parse(ltRaw.replace(/([+-]\d{2})(\d{2})$/, '$1:$2'));
    /* v4.8.4 · 시간외(애프터/프리마켓) — exthrs=1 응답의 ExtendedMktQuote */
    let ext = null;
    const em = q.ExtendedMktQuote;
    if (em && num(em.last) > 0) {
      const et = /PRE/i.test(String(em.type || '')) ? 'pre' : 'post';
      const epcAbs = Math.abs(num(String(em.change_pct == null ? '' : em.change_pct).replace('%', '')));
      const ecAbs = Math.abs(num(em.change));
      const down = /DOWN/i.test(String(em.changetype || '')) || num(em.change) < 0 || /^-/.test(String(em.change_pct || ''));
      const up = !down && (/UP/i.test(String(em.changetype || '')) || num(em.change) > 0);
      const etm = Date.parse(String(em.last_time || '').replace(/([+-]\d{2})(\d{2})$/, '$1:$2'));
      ext = { type: et, p: num(em.last), c: down ? -ecAbs : (up ? ecAbs : 0), pc: down ? -epcAbs : (up ? epcAbs : 0),
              t: isFinite(etm) ? etm : 0, tStr: em.last_time || '', tText: em.last_timedate || '' };
    }
    out[q.symbol] = { p, c, pc, unch: isUnch, name: q.name || '', t: isFinite(pt) ? pt : 0, tStr: q.last_time || '', status: String(q.curmktstatus || ''), ext };
  }
  return out;
}
/* v4.12.81 · P1-5 — CNBC 가 change_pct 'UNCH' 로 주는 지수(.SOX·.VIX·.DXY 등)는
   Yahoo 일봉의 직전 거래일 종가 대비로 등락률을 보정한다(0.00% 덮어쓰기 금지). */
async function rptYahooPctFix(list) {
  const need = (list || []).filter((x) => x && x.unch && !(Math.abs(num(x.pc)) > 0));
  if (!need.length) return;
  const MAP = { '.SOX': '^SOX', '.VIX': '^VIX', '.DXY': 'DX-Y.NYB', '.DJI': '^DJI', '.SPX': '^GSPC', '.IXIC': '^IXIC', '.NDX': '^NDX', '.N225': '^N225', '.RUT': '^RUT' };
  await Promise.all(need.map(async (x) => {
    const ys = MAP[x.key]; if (!ys) return;
    try {
      const r = await fetch('https://query1.finance.yahoo.com/v8/finance/chart/' + encodeURIComponent(ys) + '?interval=1d&range=5d', { headers: { 'user-agent': NAVER_UA, accept: 'application/json' } });
      if (!r.ok) return;
      const j = await r.json();
      const res = j && j.chart && j.chart.result && j.chart.result[0];
      const q = res && res.indicators && res.indicators.quote && res.indicators.quote[0] && res.indicators.quote[0].close;
      const vals = (q || []).filter((v) => typeof v === 'number' && v > 0);
      if (vals.length < 2) return;
      const last = vals[vals.length - 1], prev = vals[vals.length - 2];
      if (!(last > 0) || !(prev > 0)) return;
      x.pc = Math.round((last / prev - 1) * 10000) / 100;
      x.c = Math.round((last - prev) * 100) / 100;
      x.unch = false; x.yfix = 1;
    } catch (_) {}
  }));
}
async function rptNaverQuotes(kind, codes) {
  const u = 'https://polling.finance.naver.com/api/realtime/domestic/' + kind + '/' + codes.join(',');
  const r = await fetch(u, { headers: { 'user-agent': NAVER_UA, accept: 'application/json', referer: 'https://m.stock.naver.com/' } });
  if (!r.ok) throw new Error('naver ' + r.status);
  const j = await r.json();
  const arr = (j && j.datas) || [];
  return arr.map((d) => {
    const p = num(d.closePrice != null ? d.closePrice : d.closePriceRaw);
    const cmp = String((d.compareToPreviousPrice && d.compareToPreviousPrice.code) || '');
    const cRaw = num(d.compareToPreviousClosePrice != null ? d.compareToPreviousClosePrice : d.compareToPreviousClosePriceRaw);
    const c = (cmp === '4' || cmp === '5') ? -Math.abs(cRaw) : (cmp === '3' ? 0 : (cmp === '1' || cmp === '2' ? Math.abs(cRaw) : cRaw));
    const ratio = Math.abs(num(d.fluctuationsRatio != null ? d.fluctuationsRatio : d.fluctuationsRatioRaw));
    /* v1.9.25 · 누적 거래대금(원) — 지수 응답의 accumulatedTradingValueRaw(코스피·코스닥)를 버리지 않고 살린다(KRX 정규+시간외+애프터마켓) */
    let tv = d.accumulatedTradingValueRaw != null ? num(d.accumulatedTradingValueRaw) : NaN;
    if (!(tv > 0) && d.accumulatedTradingValue != null) {
      const s0 = String(d.accumulatedTradingValue).replace(/,/g, '');
      const n0 = parseFloat(s0);
      if (Number.isFinite(n0)) tv = /백만/.test(s0) ? n0 * 1e6 : n0;
    }
    const atm = Date.parse(String(d.localTradedAt || ''));
    return {
      code: d.itemCode || d.symbolCode || '', name: d.stockName || '', p, c,
      pc: c < 0 ? -ratio : ratio, status: d.marketStatus || '',
      tv: (tv > 0 ? tv : null), at: d.localTradedAt || '', atMs: isFinite(atm) ? atm : 0,
    };
  }).filter((x) => x.p > 0);
}
async function rptYahooBtc() {
  const u = 'https://query1.finance.yahoo.com/v8/finance/chart/BTC-USD?range=1d&interval=1h&includePrePost=false';
  const r = await fetch(u, { headers: { 'user-agent': NAVER_UA, accept: 'application/json' } });
  if (!r.ok) throw new Error('yahoo ' + r.status);
  const j = await r.json();
  const meta = j && j.chart && j.chart.result && j.chart.result[0] && j.chart.result[0].meta;
  const p = num(meta && meta.regularMarketPrice);
  if (!(p > 0)) throw new Error('no btc');
  return { p, prev: num(meta.chartPreviousClose || meta.previousClose) };
}
/* v4.8.4 · 미국 주가지수 선물 (Yahoo Finance chart meta) — NQ=F 나스닥100 · ES=F S&P500 · YM=F 다우 */
function rptKstHM(ms) {
  if (!(ms > 0)) return '';
  const d = new Date(ms + 9 * 3600e3);
  return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes());
}
/* v1.9.24 · 초 단위 기준 시각(HH:MM:SS KST) — CFD 라벨의 '인베스팅닷컴 선물추종 (CFD) · HH:MM:SS' */
function rptKstHMS(ms) {
  if (!(ms > 0)) return '';
  const d = new Date(ms + 9 * 3600e3);
  return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()) + ':' + pad2(d.getUTCSeconds());
}
async function rptYahooFutMeta(sym) {
  const u = 'https://query1.finance.yahoo.com/v8/finance/chart/' + encodeURIComponent(sym) + '?range=1d&interval=5m&includePrePost=false';
  const r = await fetch(u, { headers: { 'user-agent': NAVER_UA, accept: 'application/json' } });
  if (!r.ok) throw new Error('yahoo ' + r.status);
  const j = await r.json();
  const m = j && j.chart && j.chart.result && j.chart.result[0] && j.chart.result[0].meta;
  const p = num(m && m.regularMarketPrice);
  if (!(p > 0)) throw new Error('no ' + sym);
  const prev = num(m.chartPreviousClose || m.previousClose);
  let pc = num(m.regularMarketChangePercent);
  if (prev > 0 && !pc) pc = (p / prev - 1) * 100;
  const c = prev > 0 ? p - prev : 0;
  return { p, c, pc, prev, t: m.regularMarketTime ? m.regularMarketTime * 1000 : 0, name: m.shortName || '' };
}
async function rptYahooFutures() {
  const defs = [['NQ=F', '나스닥100 선물(CME)'], ['ES=F', 'S&P500 선물(CME)'], ['YM=F', '다우 선물(CME)']];
  const got = await Promise.all(defs.map(async ([sym, label]) => {
    try {
      const q = await rptYahooFutMeta(sym);
      return { key: sym, label, v: q.p, c: q.c, pc: q.pc, dp: 2, t: q.t, tLabel: rptKstHM(q.t) };
    } catch (_) { return null; }
  }));
  return got.filter(Boolean);
}
/* v4.12.3 · 리포트 미국 지수선물은 앱과 같은 인베스팅닷컴 선물추종 (CFD)(ustech100·us500·us30·us2000) 우선.
   실패했을 때만 Yahoo 실물 근월물(NQ=F·ES=F·YM=F)로 폴백 — 앱/인베스팅과 280pt 차이 나던 문제 수정 */
async function rptUsFutures(env) {
  try {
    const d = await investingFutures();
    const items = (d && d.ok && d.items) || {};
    /* v1.9.24 · CME 실물 선물과 오해 없게 — 인베스팅닷컴 CFD 종목명 그대로(US 500 · US TECH 100 · CFD) + 기준 시각(초) */
    const defs = [['ustech100', 'NQ=F', '나스닥100 선물추종 (US TECH 100·CFD)'], ['us500', 'ES=F', 'S&P500 선물추종 (US 500·CFD)'], ['us30', 'YM=F', '다우 선물추종 (US 30·CFD)'], ['us2000', 'RTY=F', '러셀2000 선물추종 (US 2000·CFD)']];
    const out = [];
    for (const [id, key, label] of defs) {
      const q = items[id];
      const v = num(q && q.last);
      if (!(v > 0)) continue;
      const c = num(q.change), pc = num(q.changePct);
      const qt = Date.parse(q && q.t ? q.t : '');
      const ts = isFinite(qt) ? qt : Date.now();
      out.push({ key, label, v, c: isFinite(c) ? c : 0, pc: isFinite(pc) ? pc : 0, dp: 2, t: ts, tLabel: rptKstHMS(ts), src: 'investing' });
    }
    if (out.length) return out;
  } catch (_) {}
  return await rptYahooFutures();
}
/* v4.8.4 · 장전 리포트용 코스피200 야간선물(CM) — 1순위 KIS 야간 시세 → 2순위 야간 분봉 마지막 봉 → 없으면 null(정규 선물로 백업) */
async function rptNightKospiFut(env) {
  const prod = PRODUCTS.kospi200;
  const now = kstNow();
  const cands = monthCands(now.getUTCFullYear(), now.getUTCMonth() + 1, prod, 3)
    .filter((c) => now < secondThursday(c.y, c.m));
  let dayQ = null;
  for (const c of cands) {
    const code = fcode(prod, c.y, c.m);
    const expiry = c.y + '-' + pad2(c.m);
    for (let attempt = 0; attempt < 2; attempt++) {
      let r = null;
      try { r = await quoteOnce(env, prod, code, 'CM'); } catch (_) { r = null; }
      const o = r && r.status === 200 && r.json && r.json.output1;
      if (o && num(o.futs_prpr) > 0) {
        const p = mapPrice(prod, 'kospi200', code, o, { expiry, night: true });
        return { label: '코스피200 야간선물', v: p.price, c: p.change, pc: p.changePct, night: true, src: 'kis-cm', code, t: p.ts };
      }
      const msgCd = (r && r.json && r.json.msg_cd) || '';
      if (/^EGW/.test(msgCd)) await new Promise((res) => setTimeout(res, 400));
      else break;
    }
    /* 2순위 — 야간(CM) 분봉 마지막 봉. 등락률 기준은 직전 정규장 종가 */
    try {
      const mc = await minuteChart(env, code, 'CM', 60, 3);
      const nb = ((mc && mc.bars) || []).filter(nightBarOnly);
      if (nb.length) {
        const last = nb[nb.length - 1];
        if (!dayQ) { try { dayQ = await priceOf(env, 'kospi200'); } catch (_) { dayQ = null; } }
        const base = (dayQ && dayQ.prevClose > 0) ? dayQ.prevClose : 0;
        const c = base > 0 ? last.c - base : 0;
        const pc = base > 0 ? (last.c / base - 1) * 100 : 0;
        return { label: '코스피200 야간선물', v: last.c, c, pc, night: true, src: 'kis-cm-bar', code, t: Date.parse(String(last.t).replace(' ', 'T') + ':00+09:00') || Date.now() };
      }
    } catch (_) {}
  }
  return null;
}
/* RSS/워드프레스 응답에서 제목·요약·링크·시각을 뽑는다 (DOMParser 없이 정규식) */
function rptCleanDesc(raw, max) {
  let s = String(raw || '');
  s = s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/<!\[CDATA\[|\]\]>/g, '');
  s = decEnt(stripTags(s)).replace(/\s+/g, ' ').trim();
  /* 통신사 머리표 제거 — '[서울=뉴시스] 홍길동 기자 = ...' → 본문만 */
  s = s.replace(/^\[[^\]]{2,40}\]\s*[^=]{0,24}기자\s*=\s*/, '').trim();
  /* 속보 틀의 저작권·이메일 문구 제거 */
  s = s.replace(/[◎ⓒ]?\s*공감언론[^\s]*\s*/g, ' ').replace(/[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}/gi, ' ').replace(/\s+/g, ' ').trim();
  if (s.length < 12) return '';
  return max && s.length > max ? s.slice(0, max - 1).trimEnd() + '…' : s;
}
function rptXmlItems(xml, src, max, cat, keepDesc) {
  const out = [];
  const re = /<item[\s>][\s\S]*?<\/item>/gi;
  let m;
  while ((m = re.exec(String(xml || '')))) {
    const it = m[0];
    const tm = it.match(/<title[^>]*>([\s\S]*?)<\/title>/i);
    let rawT = tm ? tm[1] : '';
    /* 뉴시스 RSS 는 제목을 <![CDATA[...]]> 로 감싼다 — 태그 제거 전에 CDATA 를 먼저 벗긴다 */
    rawT = rawT.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/<!\[CDATA\[|\]\]>/g, '');
    let title = decEnt(stripTags(rawT)).replace(/\s+/g, ' ').trim();
    const dm = it.match(/<description[^>]*>([\s\S]*?)<\/description>/i);
    let desc = (keepDesc === false) ? '' : rptCleanDesc(dm ? dm[1] : '', 120);
    const lm = it.match(/<link[^>]*>([\s\S]*?)<\/link>/i);
    const link = String(lm ? lm[1] : '').replace(/<!\[CDATA\[|\]\]>/g, '').trim();
    const pm = it.match(/<pubDate[^>]*>([\s\S]*?)<\/pubDate>/i);
    const ts = Date.parse(pm ? pm[1].trim() : '') || 0;
    if (title) out.push({ src, cat: cat || 'kr', title: title.slice(0, 140), desc, link, ts });
    if (out.length >= (max || 10)) break;
  }
  return out;
}
/* v4.8.4 · 네이버 금융 증시 뉴스 (종목·지수별 최신 기사 — 제목 + 본문 요약 120자) */
/* v4.8.4 · 워커 fetch 타임아웃 헬퍼 — 한 피드가 늦어도 뉴스 전체가 통째로 날아가지 않게 */
async function rptFetch(url, opts, ms) {
  const ctl = new AbortController();
  const tm = setTimeout(() => ctl.abort(), ms || 7000);
  try { return await fetch(url, Object.assign({}, opts || {}, { signal: ctl.signal })); }
  finally { clearTimeout(tm); }
}
async function rptNaverFinanceNews(queries, max) {
  const out = [];
  const got = await Promise.all((queries || []).map(async (q) => {
    try {
      const r = await rptFetch('https://m.stock.naver.com/api/news/stock/' + encodeURIComponent(q) + '?pageSize=6', {
        headers: { 'user-agent': NAVER_UA, accept: 'application/json', referer: 'https://m.stock.naver.com/' },
      }, 6000);
      if (!r.ok) return [];
      const j = await r.json();
      const blocks = Array.isArray(j) ? j : [j];
      const arr = [];
      for (const blk of blocks) {
        for (const it of ((blk && blk.items) || [])) {
          const dt = String(it.datetime || '');
          const ts = dt.length >= 12 ? (Date.parse(dt.slice(0, 4) + '-' + dt.slice(4, 6) + '-' + dt.slice(6, 8) + 'T' + dt.slice(8, 10) + ':' + dt.slice(10, 12) + ':00+09:00') || 0) : 0;
          const title = decEnt(stripTags(it.title || it.titleFull || '')).replace(/\s+/g, ' ').trim();
          const desc = decEnt(stripTags(it.body || '')).replace(/\s+/g, ' ').trim().slice(0, 119) + (String(it.body || '').length > 120 ? '…' : '');
          if (title) arr.push({ src: '네이버금융', cat: 'mkt', title: title.slice(0, 140), desc, link: String(it.mobileNewsUrl || ''), ts });
        }
      }
      return arr;
    } catch (_) { return []; }
  }));
  got.forEach((arr) => out.push(...arr));
  return out.slice(0, max || 20);
}
const RPT_NEWS_FEEDS = [
  { src: '뉴시스', cat: 'kr', url: 'https://www.newsis.com/RSS/economy.xml', kind: 'xml', max: 6 },
  { src: '뉴시스', cat: 'kr', url: 'https://www.newsis.com/RSS/industry.xml', kind: 'xml', max: 5 },
  { src: 'CNBC', cat: 'global', url: 'https://www.cnbc.com/id/15839135/device/rss/rss.html', kind: 'xml', max: 5 },   /* Earnings — 마이크론 실적 등 */
  { src: 'CNBC', cat: 'global', url: 'https://www.cnbc.com/id/19854910/device/rss/rss.html', kind: 'xml', max: 4 },   /* Tech — 반도체·엔비디아 */
  { src: 'CNBC', cat: 'global', url: 'https://www.cnbc.com/id/100727362/device/rss/rss.html', kind: 'xml', max: 4 },  /* World top */
  { src: '블록미디어', cat: 'coin', url: 'https://www.blockmedia.co.kr/wp-json/wp/v2/posts?per_page=6&_fields=date_gmt,link,title,excerpt', kind: 'wp', max: 4 },
  /* v4.8.4 · 구글 뉴스 RSS 는 워커(Cloudflare)에서 응답이 6초 넘게 지연돼 제외 — 국내 증시 시황은 네이버 금융 뉴스 API 로 대체 */
];
async function rptHeadlinesEx() {
  const diag = [];
  const got = await Promise.all(RPT_NEWS_FEEDS.map(async (f) => {
    const t0 = Date.now();
    try {
      const r = await rptFetch(f.url, { headers: { 'user-agent': NAVER_UA, accept: 'application/rss+xml, application/xml, application/json, text/xml, */*' } }, 6500);
      if (!r.ok) { diag.push({ src: f.src, status: r.status, ms: Date.now() - t0, n: 0 }); return []; }
      let items = [];
      if (f.kind === 'wp') {
        const j = await r.json();
        if (Array.isArray(j)) {
          items = j.slice(0, f.max).map((p) => ({
            src: f.src, cat: f.cat, title: decEnt(stripTags(p && p.title && (p.title.rendered || p.title))).slice(0, 140),
            desc: rptCleanDesc(p && p.excerpt && (p.excerpt.rendered || p.excerpt), 120),
            link: String((p && p.link) || ''), ts: Date.parse((p && p.date_gmt) ? p.date_gmt + 'Z' : '') || 0,
          })).filter((x) => x.title);
        }
      } else {
        items = rptXmlItems(await r.text(), f.src, f.max, f.cat, !f.noDesc);
        if (f.src === '구글뉴스') {
          /* 구글 뉴스 제목은 '제목 - 언론사' — 언론사를 src 로 분리 */
          for (const x of items) {
            const mm = x.title.match(/^(.+?)\s+-\s+([^-]{2,24})$/);
            if (mm) { x.title = mm[1].trim(); x.src = mm[2].trim(); }
          }
        }
      }
      diag.push({ src: f.src, status: r.status, ms: Date.now() - t0, n: items.length });
      return items;
    } catch (e) { diag.push({ src: f.src, err: String((e && e.message) || e).slice(0, 80), ms: Date.now() - t0, n: 0 }); return []; }
  }));
  const nvT0 = Date.now();
  const naver = await rptNaverFinanceNews(['KOSPI', 'KOSDAQ', '005930', '000660'], 20).catch(() => []);
  diag.push({ src: '네이버금융', ms: Date.now() - nvT0, n: naver.length });
  /* 카테고리 버킷: kr(국내 경제·산업) · global(해외) · mkt(증시 시황) · coin */
  const buckets = { kr: [], global: [], mkt: [], coin: [] };
  got.forEach((arr) => { for (const x of arr) { const b = buckets[x.cat] || buckets.kr; b.push(x); } });
  for (const x of naver) buckets.mkt.push(x);
  const KW = /(코스피|코스닥|증시|반도체|마이크론|엔비디아|삼성전자|SK하이닉스|HBM|D램|DRAM|실적|시간외|어닝|가이던스|환율|금리|연준|FOMC|CPI|인플레이션|나스닥|S&P|다우|필라델피아|비트코인|이더리움|BTC|ETH|월가|외국인|수급|특징주|개장|마감|선물|Micron|Nvidia|semiconductor|earnings|chip|Fed|inflation|Nasdaq|S&P|Dow)/i;
  const now = Date.now();
  const rel = (x) => KW.test(x.title || '') || KW.test(x.desc || '');
  const score = (x) => {
    let v = KW.test(x.title || '') ? 5 : 0;
    if (KW.test(x.desc || '')) v += 2;
    if (x.desc) v += 1;
    const ageH = x.ts ? (now - x.ts) / 3600000 : 24;
    if (ageH < 3) v += 4; else if (ageH < 6) v += 3; else if (ageH < 12) v += 2; else if (ageH < 24) v += 1;
    if (!rel(x)) v -= 6;   /* v4.12.88 · 시장 키워드 없는 일반 기사(시승기·연예·부동산)는 뒤로 */
    return v;
  };
  const seen = new Set();
  const deDup = (arr) => {
    const out = [];
    arr.sort((a, b) => score(b) - score(a) || (b.ts || 0) - (a.ts || 0));
    for (const x of arr) {
      const k = String(x.title || '').replace(/[\s\W]/g, '').slice(0, 34);
      if (!k || seen.has(k)) continue;
      seen.add(k); out.push(x);
    }
    return out;
  };
  const picks = { kr: deDup(buckets.kr).slice(0, 4), global: deDup(buckets.global).slice(0, 5), mkt: deDup(buckets.mkt).slice(0, 5), coin: deDup(buckets.coin).slice(0, 2) };
  /* 라운드로빈으로 국내·해외·시황·코인을 고르게 섞어 14건 */
  const order = ['mkt', 'global', 'kr', 'coin'];
  const out = [];
  for (let round = 0; round < 6 && out.length < 14; round++) {
    for (const k of order) {
      if (picks[k][round] && out.length < 14) out.push(picks[k][round]);
    }
  }
  /* v4.12.88 · P0-8(리포트 헤드라인 관련성) — 시장 키워드(KW)와 무관한 잡기사는 관련 기사 뒤로 밀고,
     관련 기사가 충분(8건+)하면 아예 뺀다. TOP 4 에 무관 기사(시승기·연예·집값)가 섞이지 않게. */
  const relOut = out.filter(rel);
  const restOut = out.filter((x) => !rel(x));
  const finalOut = relOut.length >= 8 ? relOut : relOut.concat(restOut);
  finalOut.sort((a, b) => (b.ts || 0) - (a.ts || 0));
  return { items: finalOut.map((x) => ({ src: x.src, title: x.title, desc: x.desc || '', link: x.link || '', ts: x.ts || 0 })), diag };
}
async function rptHeadlines() {
  const r = await rptHeadlinesEx().catch(() => ({ items: [] }));
  return r.items;
}

/* ── 수집 → 사실(facts) ── */
/* v1.9.37 · P0-1 — 장전 NXT 프리마켓 시세(네이버 basic 의 overMarketPriceInfo) — 전일 종가와 분리 표기용 */
async function rptNxtPreQuote(code) {
  try {
    const r = await rptFetch('https://m.stock.naver.com/api/stock/' + code + '/basic', {
      headers: { 'user-agent': RANK_UA, accept: 'application/json', 'accept-language': 'ko-KR,ko;q=0.9', referer: 'https://m.stock.naver.com/' },
    }, 6000);
    if (!r.ok) return null;
    const j = await r.json();
    const om = j && j.overMarketPriceInfo;
    if (!om) return null;
    const p = num(om.overPrice);
    if (!(p > 0)) return null;
    const ttype = String(om.tradingSessionType || '');
    const st = String(om.overMarketStatus || '');
    if (!/PRE/i.test(ttype) || !/OPEN/i.test(st)) return null;
    const cmp = om.compareToPreviousPrice || {};
    const cRaw = num(String(om.compareToPreviousClosePriceRaw != null ? om.compareToPreviousClosePriceRaw : om.compareToPreviousClosePrice || '').replace(/,/g, ''));
    const sgn = (String(cmp.code) === '4' || String(cmp.code) === '5' || /LOWER|FALLING/i.test(String(cmp.name))) ? -1 : (String(cmp.code) === '3' || /STEADY/i.test(String(cmp.name)) ? 0 : 1);
    const c = isFinite(cRaw) ? sgn * Math.abs(cRaw) : 0;
    const pc = sgn * Math.abs(num(om.fluctuationsRatio));
    const lt = om.localTradedAt ? Date.parse(om.localTradedAt) : Date.now();
    return { p, c, pc, t: isNaN(lt) ? Date.now() : lt, status: st, sess: ttype };
  } catch (_) { return null; }
}
async function rptCollect(env, type, ymd) {
  const dash = rptDash(ymd);
  const p = kstParts();
  const usMkt = rptIsUs(type);
  const syms = ['.DJI', '.SPX', '.IXIC', '.SOX', '.NDX', '.VIX', 'NVDA', 'MU', 'AAPL', 'MSFT', 'TSLA', 'AMZN', 'META', 'GOOGL', 'AMD', 'TSM', 'AVGO', 'KRW=', 'US10Y', '@CL.1', '.DXY', '.N225'];
  const [cn, nvIdx, nvStk, flK, flQ, flFraw, fut, up, yh, dram, cal, heads, usFutRaw, nightFut, nxtM] = await Promise.all([
    rptSafe(rptCnbcQuotes(syms), 15000),
    rptSafe(rptNaverQuotes('index', ['KOSPI', 'KOSDAQ']), 10000),
    rptSafe(rptNaverQuotes('stock', ['005930', '000660']), 10000),
    rptSafe(cachedJSON('trend_m_KOSPI_5', 60000, () => marketTrend(env, 'KOSPI', 5)), 18000),
    rptSafe(cachedJSON('trend_m_KOSDAQ_5', 60000, () => marketTrend(env, 'KOSDAQ', 5)), 18000),
    /* v4.8.18 · 코스피200 선물(FUT) 투자자별 매매동향 — 국내 수급 표에 코스피·코스닥과 함께 선물 행 */
    rptSafe(naverMarketTrend('FUT'), 12000),
    rptSafe(priceOf(env, 'kospi200'), 15000),
    rptSafe(coinTickers('upbit'), 12000),
    rptSafe(rptYahooBtc(), 10000),
    rptSafe(cachedJSON('dram_spot_v1', 120000, () => dramSpot()), 15000),
    rptSafe(investingCalendar(), 15000),
    rptSafe(rptHeadlines(), 16000),
    rptSafe(rptUsFutures(env), 14000),
    rptSafe((type === 'pre' || type === 'usclose') ? rptNightKospiFut(env) : Promise.resolve(null), 18000),
    /* v1.9.25 · NXT 시장 전체 거래대금(코스피·코스닥) — 15:40 슬롯·08:25 슬롯 기준 구분용 */
    rptSafe(nxtMarket(), 10000),
  ]);

  const usDefs = [
    ['.DJI', '다우', 2, 'index'], ['.SPX', 'S&P500', 2, 'index'], ['.IXIC', '나스닥 종합', 2, 'index'], ['.NDX', '나스닥100', 2, 'index'],   /* v4.12.88 · 지수명 통일(앱 표기 '나스닥 종합') */
    ['.SOX', '필라델피아 반도체', 2, 'index'], ['.VIX', 'VIX', 2, 'index'], ['.N225', '닛케이225', 2, 'index'],
    ['NVDA', '엔비디아', 2, 'stock'], ['MU', '마이크론', 2, 'stock'], ['AAPL', '애플', 2, 'stock'],
    ['MSFT', '마이크로소프트', 2, 'stock'], ['TSLA', '테슬라', 2, 'stock'], ['TSM', 'TSMC', 2, 'stock'], ['AVGO', '브로드컴', 2, 'stock'],
    ['AMZN', '아마존', 2, 'stock'], ['META', '메타', 2, 'stock'], ['GOOGL', '알파벳', 2, 'stock'], ['AMD', 'AMD', 2, 'stock'],
  ];
  const us = [];
  for (const [sym, label, dp, kind] of usDefs) {
    const q = cn && cn[sym];
    if (!q) continue;
    us.push({ key: sym, label, v: q.p, c: q.c, pc: q.pc, dp, kind, t: q.t || 0, status: q.status || '', ext: q.ext || null, unch: !!q.unch });
  }
  await rptYahooPctFix(us);   /* v4.12.81 · P1-5 — CNBC 'UNCH' 지수(.SOX·.VIX·.DXY) 등락률 보정 */
  const idxOf = (code, label) => {
    const a = nvIdx && nvIdx.find((x) => x.code === code);
    return a ? { code, label, v: a.p, c: a.c, pc: a.pc, status: a.status, at: a.at || '', atMs: a.atMs || 0 } : null;
  };
  const stkOf = (code, label) => {
    const a = nvStk && nvStk.find((x) => x.code === code);
    return a ? { code, label, v: a.p, c: a.c, pc: a.pc, status: a.status, at: a.at || '', atMs: a.atMs || 0 } : null;
  };
  const kospi = idxOf('KOSPI', '코스피');
  const kosdaq = idxOf('KOSDAQ', '코스닥');
  /* v1.9.28 · 삼성전자·SK하이닉스는 KRX 정규장 종가(맵) 가 있으면 그 값을 쓴다 — 네이버 closePrice 는 NXT 최종가
     v1.9.32 · 단, 장중(open)에는 쓰지 않는다. 장중에 KRX 맵은 '전일 종가'라 현재가를 덮으면 방향이 반대로 보인다
     (12/22 13:30 국장 오후 리포트: 삼성전자 185,600원 +4.21% — 실제 장중 179,200원 -3.45%)
     → 장중에는 네이버 KRX 실시간 스냅샷(stkOf)을 그대로 현재가로 쓰고, 실시간가가 없으면 비운다(전일 종가를 현재가로 표기 금지). */
  const krxFixDom = async (o) => {
    if (!o) return o;
    if (marketPhase() === 'open') return o;
    try {
      const m = await krxCloseLoad(env);
      const e = m.map && m.map[o.code];
      if (!e || !(e.p > 0) || e.d < krxExpectedDate()) return o;
      const prev = num(e.prev) > 0 ? num(e.prev) : (num(o.v) - num(o.c));
      const c = prev > 0 ? e.p - prev : num(o.c);
      const pc = prev > 0 ? (e.p / prev - 1) * 100 : num(o.pc);
      return Object.assign({}, o, { v: e.p, c, pc });
    } catch (_) { return o; }
  };
  const samsung = await krxFixDom(stkOf('005930', '삼성전자'));
  const skhynix = await krxFixDom(stkOf('000660', 'SK하이닉스'));
  const fxQ = cn && cn['KRW='];
  let fx = fxQ ? { v: fxQ.p, c: fxQ.c, pc: fxQ.pc, t: fxQ.t || 0 } : null;
  /* v4.12.81 · P1-3 — 원/달러는 네이버 하나은행 고시(주말에도 갱신) 우선 */
  try {
    const nfx = await naverUsdkrw();
    if (nfx && nfx.value > 0 && (!fx || fxQ.unch || Math.abs(fx.v - nfx.value) > 0.05 || (Date.now() - (fx.t || 0) > 30 * 60e3))) {
      const prevV = isFinite(nfx.pct) ? nfx.value / (1 + nfx.pct / 100) : NaN;
      fx = { v: nfx.value, c: isFinite(prevV) ? Math.round((nfx.value - prevV) * 100) / 100 : NaN, pc: isFinite(nfx.pct) ? nfx.pct : NaN, t: nfx.ts || Date.now(), src: 'Naver' };
    }
  } catch (_) {}
  const u10 = cn && cn['US10Y'];
  const us10y = u10 ? { v: u10.p, c: u10.c, pc: u10.pc, t: u10.t || 0 } : null;
  const wtiQ = cn && cn['@CL.1'];
  const wti = wtiQ ? { v: wtiQ.p, c: wtiQ.c, pc: wtiQ.pc, t: wtiQ.t || 0 } : null;
  const dxyQ = cn && cn['.DXY'];
  const dxy = dxyQ ? { v: dxyQ.p, c: dxyQ.c, pc: dxyQ.pc, t: dxyQ.t || 0 } : null;

  const flowOf = (fl) => {
    if (!fl || !fl.ok || !Array.isArray(fl.rows) || !fl.rows.length) return null;
    /* 장전에는 오늘 날짜 행이 0(잠정치 없음)으로 들어온다 — 값이 있는 가장 최근 거래일 행을 쓴다 */
    const nz = fl.rows.find((r) => r && ((Math.abs(num(r.f)) + Math.abs(num(r.o)) + Math.abs(num(r.p))) > 0));
    const r = nz || fl.rows[0];
    if (!r) return null;
    return { date: r.d || fl.bizdate || '', personal: num(r.p), foreign: num(r.f), institution: num(r.o), unit: '억원' };
  };
  /* 선물 수급 — 네이버 FUT 최신값, 비면 KV fut_hist_v1 의 최신 일별로 폴백 */
  let flF = (flFraw && /^\d{8}$/.test(String(flFraw.d || ''))) ? flFraw : null;
  /* v1.9.37 · P0-2 — 장전에는 네이버 FUT 가 오늘 날짜(12/23)에 전부 0을 준다 → 0이면 오늘 행으로 쓰지 않고
     KV 의 직전 거래일(12/22) 확정치로 폴백한다(선물 수급 날짜가 하루 앞서던 문제) */
  if (flF && (Math.abs(num(flF.p)) + Math.abs(num(flF.f)) + Math.abs(num(flF.o))) === 0) flF = null;
  if (!flF) {
    try {
      const raw = await kvD1FirstJson(env, FUT_HIST_KEY, 0);
      const it = (raw && Array.isArray(raw.items) && raw.items.length)
        ? raw.items.slice().sort((a, b) => (a.d < b.d ? 1 : -1))[0] : null;
      if (it && /^\d{8}$/.test(String(it.d || ''))) flF = { d: it.d, p: it.p, f: it.f, o: it.o };
    } catch (_) {}
  }
  /* v4.12.43 · KV 폴백까지 0이면 선물 수급을 내보내지 않는다(0억 보합 오표기 금지 — '신규 거래일 미집계') */
  if (flF && (Math.abs(num(flF.p)) + Math.abs(num(flF.f)) + Math.abs(num(flF.o))) === 0) flF = null;
  /* v1.9.37 · P0-1 — 장전(국장 pre)에는 KRX 전일 종가와 NXT 프리마켓 현재가를 라벨 분리해 보여준다 */
  let nxtPre = null;
  if (type === 'pre' && marketPhase() === 'pre') {
    try {
      const [nS, nH] = await Promise.all([rptNxtPreQuote('005930'), rptNxtPreQuote('000660')]);
      if (nS || nH) nxtPre = { samsung: nS, skhynix: nH };
    } catch (_) {}
  }
  const flow = {
    kospi: flowOf(flK), kosdaq: flowOf(flQ),
    futures: (() => { const ff = flowOf(flF ? { ok: true, bizdate: flF.d, rows: [{ d: flF.d, p: flF.p, f: flF.f, o: flF.o }] } : null);
      return (ff && (Math.abs(ff.personal) + Math.abs(ff.foreign) + Math.abs(ff.institution)) > 0) ? ff : null; })(),
    /* v1.9.34 · 수급 출처·기준시각 명시 — 홈 선물 수급(네이버 FUT)과 같은 원천·같은 스냅샷 시각 */
    src: '네이버 금융·한투 KIS', at: rptKstLabel(Date.now(), Date.now()),
  };

  const futDay = fut && fut.ok ? {
    label: '코스피200 선물', v: fut.price, c: fut.change, pc: fut.changePct, night: !!fut.night,
  } : null;
  const futRec = ((type === 'pre' || type === 'usclose') && nightFut && nightFut.v > 0) ? nightFut : futDay;
  const usFut = Array.isArray(usFutRaw) ? usFutRaw.filter((x) => x && x.v > 0) : [];

  /* v4.12.22 · 모든 수치에 기준(basis)·기준 시각(tLabel) 부여 — 전일 종가인지 현재가인지 100% 명시 */
  const nowMs = Date.now();
  for (const x of us) {
    const isIdx = x.kind === 'index';
    const ub = rptUsQuoteBasis(x.t, nowMs, isIdx);
    /* 종가·마감류는 거래일(MM.DD), 실시간류는 시각(HH:MM KST) */
    rptAttachBasis(x, ub, ub.kind === 'live' ? rptKstLabel(x.t, nowMs) : rptDateMD(x.t, true));
    /* v4.12.88 · 시간외 호가가 정규장 마지막 체결보다 오래되면(휴장·조기마감으로 직전 세션 시간외가 남음)
       '애프터마켓'으로 싣지 않는다 — 정규장 마감 '뒤' 시간외가 아니므로 지운다. */
    if (x.ext && x.ext.t && x.t && x.ext.t < x.t) x.ext = null;
    if (x.ext) rptAttachBasis(x.ext, (x.ext.type === 'pre' ? RPT_B.pre() : RPT_B.post()), rptKstLabel(x.ext.t, nowMs));
  }
  const krPhase = marketPhase();
  /* v4.12.53 · 장전(pre) 지수 0.00% 평탄 보정 — 개장 전 네이버 지수 시세는 등락 0.00%(보합 code 3)로 들어와
     '전일 종가가 보합'처럼 보였다(방향 미상). 실제 직전 거래일 종가·등락률로 채운다.
     ① 직전 'close' 리포트(15:40 · closed 단계)가 KV(rpt_idx_close_v1)에 저장한 확정 종가로 먼저 채움(네트워크 0)
     ② 없을 때만 /api/index/{code}/price 직전 거래일 행을 한 개씩 차례로(재시도 1회) 조회 — 병렬 폭주·서브리퀘스트 한도로
        KOSDAQ 한 건이 조용히 실패하던 문제(2026-12-24 08:25 pre 코스닥 0.00%) 차단 */
  if (krPhase === 'pre') {
    let idxSaved = null;
    try { idxSaved = await kvD1FirstJson(env, 'rpt_idx_close_v1', 10 * 86400); } catch (_) {}
    const todayYmd = kstParts().ymd;
    const useSaved = (o, key) => {
      if (!o || num(o.pc) !== 0) return;
      const s = idxSaved && idxSaved[key];
      const sd = String((idxSaved && idxSaved.d) || '').replace(/[^0-9]/g, '');
      if (s && num(s.v) > 0 && /^\d{8}$/.test(sd) && sd < todayYmd && sd >= rptShiftYmd(todayYmd, -10)
          && (num(s.pc) !== 0 || num(s.c) !== 0)) {
        o.v = num(s.v); o.c = num(s.c); o.pc = num(s.pc);
      }
    };
    useSaved(kospi, 'kospi'); useSaved(kosdaq, 'kosdaq');
    for (const [o, code] of [[kospi, 'KOSPI'], [kosdaq, 'KOSDAQ']]) {
      if (!o || num(o.pc) !== 0) continue;
      for (let attempt = 0; attempt < 2; attempt++) {
        try {
          const arr = await naverJSON('/api/index/' + code + '/price?page=1&pageSize=5');
          const rows = Array.isArray(arr) ? arr : [];
          const r = rows.find((x) => String(x.localTradedAt || '').replace(/[^0-9]/g, '').slice(0, 8) < todayYmd) || rows[0];
          if (!r) throw new Error('no rows');
          const p2 = num(r.closePrice), pc2 = Math.abs(num(r.fluctuationsRatio));
          const c2 = Math.abs(num(r.compareToPreviousClosePrice));
          const sgn = String((r.compareToPreviousPrice && r.compareToPreviousPrice.code) || '');
          const dir = (sgn === '4' || sgn === '5') ? -1 : (sgn === '3' ? 0 : 1);
          if (p2 > 0 && dir !== 0) { o.v = p2; o.c = dir * c2; o.pc = dir * pc2; break; }
          if (p2 > 0 && dir === 0) break;   /* 보합이 실제 값이면 그대로 둔다 */
        } catch (_) {}
        await new Promise((res) => setTimeout(res, 150));
      }
    }
  } else if (krPhase === 'closed' && kospi && kosdaq && num(kospi.pc) !== 0 && num(kosdaq.pc) !== 0) {
    /* 15:40 'close' 리포트의 KRX 정규장 확정 종가를 저장 — 다음 거래일 장전(pre)의 0.00% 보정에 재사용(네트워크 0) */
    try {
      const idxCloseBody = {
        d: kstParts().ymd,
        kospi: { v: num(kospi.v), c: num(kospi.c), pc: num(kospi.pc) },
        kosdaq: { v: num(kosdaq.v), c: num(kosdaq.c), pc: num(kosdaq.pc) },
      };
      const oki = await d1kvPut(env, 'rpt_idx_close_v1', idxCloseBody, 10 * 86400);
      if (!oki && env.KIS_KV) await env.KIS_KV.put('rpt_idx_close_v1', JSON.stringify(idxCloseBody), { expirationTtl: 10 * 86400 });
    } catch (_) {}
  }
  /* v1.9.36 · 국내 '전일 마감' 라벨의 기준 거래일 — 장전·휴장에는 네이버 localTradedAt 이 오늘 스냅샷 시각(08:25 등)이라
     그대로 쓰면 '전일 마감 12.23'처럼 발행 당일이 찍혔다. 실제 직전 거래일(수급 확정일 → 직전 평일)을 쓴다. */
  const krPrevYmd = (() => {
    const ddC = rptCompact(ymd);
    const fk = flow.kospi && String(flow.kospi.date || '');
    const fq = flow.kosdaq && String(flow.kosdaq.date || '');
    if (/^\d{8}$/.test(fk) && fk < ddC) return fk;
    if (/^\d{8}$/.test(fq) && fq < ddC) return fq;
    return krxExpectedDate();
  })();
  const krPrevMd = krPrevYmd.slice(4, 6) + '.' + krPrevYmd.slice(6, 8);
  for (const o of [kospi, kosdaq, samsung, skhynix]) if (o) {
    const kb = rptKrBasis(krPhase);
    /* 장전·휴장(전일 마감)은 직전 거래일 날짜, 장중은 시각, 장 마감 후(정규장 마감)는 오늘 날짜 */
    const ktl = kb.kind === 'live' ? rptKstLabel(o.atMs, nowMs)
      : (krPhase === 'closed' ? rptDateMD(o.atMs, false) : krPrevMd);
    rptAttachBasis(o, kb, ktl);
  }
  for (const o of [fx, us10y, wti, dxy]) if (o) {
    const mb = rptMacroBasis(o.t, nowMs);
    /* v1.9.34 · 리포트 내부 기준시각 단일화 — 실시간(발행 시점) 매크로 값은 각 호가의 마지막 체결 시각 대신
       리포트 발행 시점(nowMs) 하나로 통일한다(예전엔 WTI 15:30 · 달러인덱스 15:40 이 섞였다 — 소라 마감 검수 P2) */
    rptAttachBasis(o, mb, mb.kind === 'live' ? rptKstLabel(nowMs, nowMs) : rptDateMD(o.t, true));
  }
  for (const x of usFut) {
    if (x.src === 'investing') rptAttachBasis(x, rptCfdBasis(x.t, nowMs), rptKstLabel(x.t, nowMs));
    else rptAttachBasis(x, rptBasis('CME 선물', 'CME 실물 선물', 'close'), rptKstLabel(x.t, nowMs));
  }
  if (futDay) rptAttachBasis(futDay, rptBasis('전일 마감', '전일 정규장 선물 종가', 'close'), rptDateMD(futDay.ts, false));
  if (futRec) {
    const fb = rptFutBasis(!!futRec.night, nowMs);
    const fts = futRec.ts || futRec.t || nowMs;
    const ft = fb.kind === 'live' ? rptKstLabel(nowMs, nowMs) : (futRec.night ? '06:00 KST' : '15:45 KST');
    rptAttachBasis(futRec, fb, ft);
  }

  const btcItem = up && up.ok && Array.isArray(up.items) ? up.items.find((x) => x.m === 'BTC') : null;
  let btc = null;
  if (btcItem) {
    const kimchi = (fx && yh) ? ((btcItem.p / fx.v / yh.p - 1) * 100) : null;
    btc = { krw: btcItem.p, pc: btcItem.pc, usd: yh ? yh.p : null, kimchi, t: num(btcItem.t) || 0 };
    const bb = (btc.t > 0 && nowMs - btc.t <= 15 * 60e3) ? RPT_B.live() : RPT_B.prev();
    rptAttachBasis(btc, bb, bb.kind === 'live' ? rptKstLabel(btc.t, nowMs) : rptDateMD(btc.t, true));
  }

  let dramOut = [];
  if (dram && dram.ok && Array.isArray(dram.sections)) {
    for (const sec of dram.sections) {
      const row = sec.rows && sec.rows[0];
      if (row) dramOut.push({ name: row.n, avg: row.avg, chg: row.chg || 0, date: sec.date || '', sec: sec.sec || '' });
      if (dramOut.length >= 2) break;
    }
  }

  const d1 = rptShiftYmd(ymd, 1);
  let evRaw = (cal && cal.ok && Array.isArray(cal.events)) ? cal.events : [];
  const shapeEv = (e) => ({
    date: e.date, time: e.time, country: e.country || e.currency || '', importance: e.importance,
    event: e.eventLong || e.event, previous: e.previous || '', forecast: e.forecast || '', actual: e.actual || '',
  });
  let events = evRaw.filter((e) => e && e.date === dash && e.imp >= 2).map(shapeEv);
  if (!events.length) events = evRaw.filter((e) => e && e.date === dash).map(shapeEv);
  /* 내일 이후 일정 — 캘린더가 보여 주는 앞으로 4일 안에서 중요도 높은 것부터 */
  const futRaw = evRaw.filter((e) => e && e.date > dash && e.date <= rptShiftYmd(ymd, 4)).sort((a, b) => (a.ts || 0) - (b.ts || 0));
  let nextEvents = futRaw.filter((e) => e.imp >= 2).map(shapeEv);
  if (!nextEvents.length) nextEvents = futRaw.map(shapeEv);
  events = events.sort((a, b) => String(a.time).localeCompare(String(b.time))).slice(0, 8);
  nextEvents = nextEvents.slice(0, 8);

  const y = +ymd.slice(0, 4), m = +ymd.slice(4, 6), d = +ymd.slice(6, 8);
  /* ═══ v1.9.25 · 거래대금(KRX / NXT / 통합) — facts.turnover ═══
     · KRX = 네이버 지수 polling accumulatedTradingValueRaw (당일 전체: 정규+시간외+KRX 애프터마켓)
     · NXT = refreshMarketData totalAccTrval (프리+메인+애프터 합산)
     · 15:50 마감 슬롯(close): 20:00 최종 마감 전 '진행 집계' — 기준 라벨을 중간값으로 명시
     · 08:25 장전 슬롯(pre): NXT 프리마켓(08:00~)이 이미 시작돼 당일 nowDd 가 KRX(전일 값)와 다르다
       → NXT 일별 확정 기록(전일, 프리+메인+애프터 총계 · 시장 구분 없음)으로 전일 최종 거래대금을 싣는다 */
  const tvOf = (code) => { const a = nvIdx && nvIdx.find((x) => x.code === code); return (a && a.tv > 0) ? a : null; };
  const tvK = tvOf('KOSPI'), tvQ = tvOf('KOSDAQ');
  const krxDay = (tvK && tvK.at ? String(tvK.at).slice(0, 10).replace(/-/g, '') : '') || (tvQ && tvQ.at ? String(tvQ.at).slice(0, 10).replace(/-/g, '') : '');
  const nxtNowOk = !!(nxtM && nxtM.ok && !nxtM.stale);
  let turnover = null;
  if (krxDay && nxtNowOk && nxtM.dd === krxDay) {
    const krK = tvK ? tvK.tv : null, krQ = tvQ ? tvQ.tv : null;
    const nxK = nxtM.kospi && nxtM.kospi.v > 0 ? nxtM.kospi.v : null, nxQ = nxtM.kosdaq && nxtM.kosdaq.v > 0 ? nxtM.kosdaq.v : null;
    const closeSlot = type === 'close';
    turnover = {
      slot: type, date: krxDay, basis: closeSlot ? 'close-1550' : (type === 'pre' ? 'prev-close' : 'live'),
      label: closeSlot ? '15:50 기준 · KRX(정규장 마감+시간외 진행)·NXT(프리+메인+애프터 진행) 중간 집계 — 최종 확정은 20:00 이후'
        : (type === 'pre' ? '전일(20:00) 마감 확정 — KRX(정규+시간외+애프터) · NXT(프리+메인+애프터)'
        : (type === 'noon' || type === 'pm' ? '장중 진행 집계 — KRX 정규장 · NXT 프리+메인' : '진행 집계 — KRX·NXT 같은 기준일')),
      kospi: { krx: krK, nxt: nxK, total: (krK != null && nxK != null) ? krK + nxK : null },
      kosdaq: { krx: krQ, nxt: nxQ, total: (krQ != null && nxQ != null) ? krQ + nxQ : null },
      nxtTotal: nxtM.total > 0 ? nxtM.total : ((nxK || 0) + (nxQ || 0)),
      total: ((krK || 0) + (krQ || 0) + ((nxK || 0) + (nxQ || 0))) || null,
      nxtSessions: null, stale: false,
    };
  } else if (krxDay) {
    const krK = tvK ? tvK.tv : null, krQ = tvQ ? tvQ.tv : null;
    const krxTotal = (krK || 0) + (krQ || 0);
    if (type === 'pre') {
      const dv = await rptSafe(nxtDaily(rptShiftYmd(ymd, -1)), 9000);
      if (dv && dv.ok && dv.total > 0 && dv.dd === krxDay) {
        turnover = {
          slot: 'pre', date: krxDay, basis: 'prev-close',
          label: '전일(20:00) 마감 확정 — KRX(정규+시간외+애프터) · NXT 전체(프리+메인+애프터, 코스피/코스닥 구분 없음)',
          kospi: { krx: krK, nxt: null, total: null },
          kosdaq: { krx: krQ, nxt: null, total: null },
          nxtTotal: dv.total, total: krxTotal > 0 ? krxTotal + dv.total : null,
          nxtSessions: { pre: dv.pre, main: dv.main, aft: dv.aft }, stale: false,
        };
      }
    }
    if (!turnover) {
      /* NXT 조회 실패 — 가짜 숫자 없이 KRX만(기준 라벨로 실패 명시) */
      turnover = {
        slot: type, date: krxDay, basis: type === 'pre' ? 'prev-close' : 'live',
        label: (type === 'pre' ? '전일 마감 확정 KRX 기준' : 'KRX 기준') + ' — NXT 거래대금은 잠시 불러오지 못했어요',
        kospi: { krx: krK, nxt: null, total: null },
        kosdaq: { krx: krQ, nxt: null, total: null },
        nxtTotal: null, total: null, nxtSessions: null, stale: true,
      };
    }
  }

  const facts = {
    date: dash, dateLabel: rptDateLabel(ymd), dow: RPT_DOW[rptDow(ymd)], type,
    typeLabel: rptTypeLabel(type), market: usMkt ? 'us' : 'kr',
    asOf: p.date.getUTCFullYear() + '-' + pad2(p.date.getUTCMonth() + 1) + '-' + pad2(p.date.getUTCDate()) + ' ' + pad2(p.date.getUTCHours()) + ':' + pad2(p.date.getUTCMinutes()) + ' KST',
    nyNow: (() => { const n = nyParts(); return n.ymd.slice(0, 4) + '-' + n.ymd.slice(4, 6) + '-' + n.ymd.slice(6, 8) + ' ' + n.hm + ' ET'; })(),
    marketPhase: marketPhase(),
    us, usFut, kospi, kosdaq, samsung, skhynix, fut: futRec, futDay: ((type === 'pre' || type === 'usclose') && futDay && futDay.night !== true) ? futDay : null,
    flow, fx, us10y, wti, dxy, btc, turnover, nxtPre,
    dram: dramOut, events, nextEvents,
    headlines: Array.isArray(heads) ? heads : [],
    coverage: {
      cnbc: !!cn, naverIdx: !!(nvIdx && nvIdx.length), naverStk: !!(nvStk && nvStk.length),
      flowK: !!(flK && flK.ok), flowQ: !!(flQ && flQ.ok), flowF: !!flow.futures, fut: !!futRec, futNight: !!(futRec && futRec.night), usFut: usFut.length > 0,
      ext: us.some((x) => !!x.ext), coin: !!btc,
      dram: dramOut.length > 0, cal: !!(cal && cal.ok), news: !!(heads && heads.length),
      nxt: nxtNowOk, turnover: !!turnover,
    },
  };
  return facts;
}

/* ══════════════════════════════════════════════════════════════════
   v4.12.22 · 📅 가격 기준(basis)·기준 시각(tLabel) — 모든 지표에 '전일 종가인지 현재가인지' 100% 표시
   ─ basis: 지표 카드 배지용 짧은 말 · blong: 본문·요약용 · tLabel: 'HH:MM KST' 또는 'MM/DD HH:MM KST'
   ─ kind: live(현재가·실시간) · ext(프리/애프터) · close(종가·마감) · ref(참고) — UI 색상 구분
   ══════════════════════════════════════════════════════════════════ */
function rptBasis(basis, blong, kind) { return { basis, blong: blong || basis, kind }; }
const RPT_B = {
  usPrev:    () => rptBasis('전일 종가', '전일 정규장 종가', 'close'),
  usClose:   () => rptBasis('정규장 마감', '정규장 마감', 'close'),
  usLive:    () => rptBasis('정규장 현재가', '정규장 현재가', 'live'),
  /* v4.12.22b · 미국 지수(현물 .DJI/.SPX/.IXIC/.NDX/.SOX/.VIX) — CFD·선물과 헷갈리지 않게 '현물' 명시 */
  idxPrev:   () => rptBasis('현물 전일 종가', '현물 전일 정규장 종가', 'close'),
  idxClose:  () => rptBasis('현물 마감', '현물 정규장 마감', 'close'),
  idxLive:   () => rptBasis('현물 현재가', '현물 정규장 현재가', 'live'),
  pre:       () => rptBasis('프리마켓', '프리마켓', 'ext'),
  post:      () => rptBasis('애프터마켓', '애프터마켓', 'ext'),
  cfdLive:   () => rptBasis('선물추종 (CFD)', '선물추종 (CFD)', 'live'),
  cfdClose:  () => rptBasis('선물추종 (CFD) 마감', '선물추종 (CFD) 마감', 'close'),
  nightLive: () => rptBasis('야간선물', '야간선물', 'live'),
  nightClose:() => rptBasis('야간 마감', '야간선물 마감', 'close'),
  futLive:   () => rptBasis('선물 현재가', '정규장 선물 현재가', 'live'),
  futClose:  () => rptBasis('선물 마감', '정규장 선물 마감', 'close'),
  krPrev:    () => rptBasis('전일 마감', '전일 종가', 'close'),
  krLive:    () => rptBasis('현재가', '현재가', 'live'),
  krClose:   () => rptBasis('정규장 마감', '정규장 마감', 'close'),
  live:      () => rptBasis('발행 시점', '발행 시점', 'live'),
  prev:      () => rptBasis('전일 종가', '전일 종가', 'close'),
  ref:       () => rptBasis('참고', '참고', 'ref'),
};
/* 기준 시각 — 오늘이면 'HH:MM KST', 다른 날이면 'MM/DD HH:MM KST' */
function rptKstLabel(ms, nowMs) {
  if (!(ms > 0)) return '';
  const d = new Date(ms + 9 * 3600e3), n = new Date((nowMs || Date.now()) + 9 * 3600e3);
  const hm = pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes());
  const same = d.getUTCFullYear() === n.getUTCFullYear() && d.getUTCMonth() === n.getUTCMonth() && d.getUTCDate() === n.getUTCDate();
  return (same ? hm : (pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' ' + hm)) + ' KST';
}
/* 기준 '거래일'만 — 'MM.DD' (미국 지수·종목은 뉴욕 날짜, 국내는 한국 날짜) */
function rptDateMD(ms, ny) {
  if (!(ms > 0)) return '';
  if (ny) { const n = nyPartsAt(ms); return n.ymd.slice(4, 6) + '.' + n.ymd.slice(6, 8); }
  const d = new Date(ms + 9 * 3600e3);
  return pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate());
}
function nyPartsAt(ms) {
  const o = {};
  for (const p of NY_FMT.formatToParts(new Date(ms))) o[p.type] = p.value;
  const h = (+o.hour) % 24;
  return { ymd: o.year + o.month + o.day, mins: h * 60 + (+o.minute), dow: NY_DOW[o.weekday] != null ? NY_DOW[o.weekday] : 0, hm: pad2(h) + ':' + o.minute };
}
function rptUsRegularOpen(nowMs) {
  const n = nyPartsAt(nowMs);
  return n.dow >= 1 && n.dow <= 5 && n.mins >= 9 * 60 + 30 && n.mins < 16 * 60;
}
/* 미국 정규장 지수·종목 — 뉴욕 시계와 마지막 체결 시각으로 판정:
   지금 정규장 중이면 '정규장 현재가'(실시간) · 방금 마감(90분 내)이면 '정규장 마감' · 그 밖엔 '전일 종가' */
function rptUsQuoteBasis(tMs, nowMs, isIdx) {
  if (!(tMs > 0)) return RPT_B.ref();
  if (rptUsRegularOpen(nowMs)) {
    return (nowMs - tMs <= 6 * 3600e3) ? (isIdx ? RPT_B.idxLive() : RPT_B.usLive()) : (isIdx ? RPT_B.idxPrev() : RPT_B.usPrev());
  }
  if (nowMs - tMs <= 90 * 60e3) return isIdx ? RPT_B.idxClose() : RPT_B.usClose();
  return isIdx ? RPT_B.idxPrev() : RPT_B.usPrev();
}
/* 환율·금리·달러인덱스·WTI — 최근 45분 내 호가면 실시간, 아니면 전일 종가 */
function rptMacroBasis(tMs, nowMs) {
  if (!(tMs > 0)) return RPT_B.ref();
  return (nowMs - tMs <= 45 * 60e3) ? RPT_B.live() : RPT_B.prev();
}
/* 국내 지수·종목 — 장중이면 현재가, 장 마감 후면 정규장 마감, 장전·주말이면 전일 종가 */
function rptKrBasis(phase) {
  if (phase === 'open') return RPT_B.krLive();
  if (phase === 'closed') return RPT_B.krClose();
  return RPT_B.krPrev();
}
/* 코스피200 선물 — 야간선물(18:00~06:00 KST)이면 진행/마감, 주간이면 현재가/마감 */
function rptFutBasis(night, nowMs) {
  const k = new Date(nowMs + 9 * 3600e3);
  const mins = k.getUTCHours() * 60 + k.getUTCMinutes();
  /* v4.12.43 · 야간선물 마감은 06:00 KST (05:00 으로 쓰던 것 정정 — 티커·futNightWindow 와 일치) */
  if (night) return (mins >= 18 * 60 || mins < 6 * 60) ? RPT_B.nightLive() : RPT_B.nightClose();
  const dow = k.getUTCDay();
  const open = dow >= 1 && dow <= 5 && mins >= 9 * 60 && mins <= 15 * 60 + 45;
  return open ? RPT_B.futLive() : RPT_B.futClose();
}
/* 선물추종 (CFD)(인베스팅닷컴) — 30분 내 시세면 선물추종 (CFD) */
function rptCfdBasis(tMs, nowMs) { return (tMs > 0 && nowMs - tMs <= 30 * 60e3) ? RPT_B.cfdLive() : RPT_B.cfdClose(); }
function rptAttachBasis(o, b, tLabel) { if (o && b) { o.basis = b.basis; o.blong = b.blong; o.bkind = b.kind; o.tLabel = tLabel || ''; } return o; }
/* v1.9.36 · 국장 장전(pre) 리포트의 '전일 마감' 라벨 날짜 — 이미 KV 에 저장된 리포트(발행 당일이 찍힌 것)도
   조회할 때 직전 거래일로 고친다. 우선순위: 수급 확정일(facts.flow) → 직전 평일. */
function rptPrePrevMd(rep) {
  const dd = String((rep && rep.date) || '').replace(/-/g, '');
  if (!/^\d{8}$/.test(dd)) return '';
  const f = rep.facts || {};
  const fk = String((f.flow && f.flow.kospi && f.flow.kospi.date) || '');
  const fq = String((f.flow && f.flow.kosdaq && f.flow.kosdaq.date) || '');
  let ymd = '';
  if (/^\d{8}$/.test(fk) && fk < dd) ymd = fk;
  else if (/^\d{8}$/.test(fq) && fq < dd) ymd = fq;
  else ymd = krxPrevWeekday(dd);
  return ymd.slice(4, 6) + '.' + ymd.slice(6, 8);
}
function rptFixPrePrevLabel(rep) {
  if (!rep || rep.type !== 'pre') return rep;
  const same = String(rep.date || '').slice(5).replace('-', '.');
  const md = rptPrePrevMd(rep);
  if (!md || md === same) return rep;
  const hit = (o) => o && o.basis === '전일 마감' && o.tLabel === same;
  if (Array.isArray(rep.metrics)) rep.metrics.forEach((m) => { if (hit(m)) m.tLabel = md; });
  if (rep.facts) ['kospi', 'kosdaq', 'samsung', 'skhynix'].forEach((k) => { if (hit(rep.facts[k])) rep.facts[k].tLabel = md; });
  if (typeof rep.shareText === 'string') rep.shareText = rep.shareText.split('전일 종가 ' + same).join('전일 종가 ' + md);
  return rep;
}

/* ── 지표 칩 (UI 상단 그리드용) — v4.8.5 · 타임(시장)별 우선순위로 정렬 ── */
function rptMetrics(f) {
  const M = [];
  const addIdx = (key, label, o, opts = {}) => {
    if (!o || !(o.v > 0)) return;
    const dp = opts.dp != null ? opts.dp : 2;
    const pctText = opts.pctText != null ? opts.pctText : rptPct(o.pc, opts.pdp != null ? opts.pdp : 2);
    const chgText = opts.chgText != null ? opts.chgText : (rptNum(o.c, opts.cdp != null ? opts.cdp : dp) + (opts.suffix || ''));
    /* v4.12.22 · 기준(basis) 배지 · 기준 시각(tLabel) · 색상 구분(bkind: live/ext/close/ref) */
    M.push({
      key, label, value: opts.value || (rptNum(o.v, dp) + (opts.unit || '')),
      chgText, pctText, pct: Number(o.pc), dir: rptDir(o.pc || o.c), sub: opts.sub || '',
      basis: opts.basis != null ? opts.basis : (o.basis || ''),
      blong: opts.blong != null ? opts.blong : (o.blong || ''),
      bkind: opts.bkind != null ? opts.bkind : (o.bkind || 'ref'),
      tLabel: opts.tLabel != null ? opts.tLabel : (o.tLabel || ''),
    });
  };
  const usMap = {}; (f.us || []).forEach((x) => { usMap[x.key] = x; });
  const usFutMap = {}; (f.usFut || []).forEach((x) => { usFutMap[x.key] = x; });
  const usType = f.market === 'us';

  /* 국장 — 기준(전일 종가·현재가·정규장 마감)은 rptCollect 가 붙인다 */
  addIdx('kospi', '코스피', f.kospi);
  addIdx('kosdaq', '코스닥', f.kosdaq);
  if (f.fut) addIdx('kospi200f', f.fut.night ? '코스피200 야간선물' : '코스피200 선물', f.fut);
  /* 미국 지수 */
  addIdx('dji', '다우', usMap['.DJI']);
  addIdx('spx', 'S&P500', usMap['.SPX']);
  addIdx('ixic', '나스닥 종합', usMap['.IXIC']);   /* v4.12.88 · 지수명 통일 */
  addIdx('ndx', '나스닥100', usMap['.NDX']);
  addIdx('sox', '필라델피아 반도체', usMap['.SOX']);
  addIdx('vix', 'VIX', usMap['.VIX'], { sub: '공포지수' });
  /* 미국 지수 선물추종 (CFD) — 인베스팅닷컴 선물추종 (CFD) + 기준 시각 */
  /* v4.12.66 · P1-22 — 리포트 스냅샷의 CFD 출처 표기를 앱 라이브(Ostium)와 충돌 없는 중립 표기로 */
  const cfdSub = (o) => o && o.src === 'investing' ? '선물추종 CFD' : '야후 CME';
  if (usFutMap['NQ=F']) addIdx('nqf', '나스닥100 선물추종 (US TECH 100·CFD)', usFutMap['NQ=F'], { sub: cfdSub(usFutMap['NQ=F']) });
  if (usFutMap['ES=F']) addIdx('esf', 'S&P500 선물추종 (US 500·CFD)', usFutMap['ES=F'], { sub: cfdSub(usFutMap['ES=F']) });
  /* 빅테크·반도체 */
  addIdx('nvda', '엔비디아', usMap['NVDA'], { cdp: 2 });
  addIdx('mu', '마이크론', usMap['MU'], { cdp: 2 });
  addIdx('tsla', '테슬라', usMap['TSLA'], { cdp: 2 });
  addIdx('aapl', '애플', usMap['AAPL'], { cdp: 2 });
  addIdx('msft', '마이크로소프트', usMap['MSFT'], { cdp: 2 });
  addIdx('amzn', '아마존', usMap['AMZN'], { cdp: 2 });
  addIdx('meta', '메타', usMap['META'], { cdp: 2 });
  addIdx('googl', '알파벳', usMap['GOOGL'], { cdp: 2 });
  addIdx('amd', 'AMD', usMap['AMD'], { cdp: 2 });
  addIdx('tsm', 'TSMC', usMap['TSM'], { cdp: 2 });
  /* 시간외(애프터/프리마켓) — 정규장 밖 흐름을 지표 칩으로 (기준 배지: 프리마켓/애프터마켓) */
  for (const sym of ['MU', 'NVDA', 'TSLA']) {
    const u = usMap[sym];
    if (u && u.ext && u.ext.p > 0) {
      const pre = u.ext.type === 'pre';
      addIdx(sym.toLowerCase() + '_ext', u.label + (pre ? ' 프리마켓' : ' 시간외'),
        { v: u.ext.p, c: u.ext.c, pc: u.ext.pc, basis: u.ext.basis, blong: u.ext.blong, bkind: u.ext.bkind, tLabel: u.ext.tLabel }, { cdp: 2 });
    }
  }
  /* 매크로 */
  if (f.fx) addIdx('usdkrw', '원/달러', f.fx, { unit: '원', cdp: 2 });
  if (f.us10y) addIdx('us10y', '미 10년물', f.us10y, { value: rptNum(f.us10y.v, 3) + '%', chgText: (f.us10y.c > 0 ? '+' : '') + rptNum(f.us10y.c, 3), pctText: '', pdp: 2 });
  if (f.dxy) addIdx('dxy', '달러인덱스', f.dxy, { value: rptNum(f.dxy.v, 3), chgText: (f.dxy.c > 0 ? '+' : '') + rptNum(f.dxy.c, 3), pdp: 2 });
  if (f.wti) addIdx('wti', 'WTI', f.wti, { value: '$' + rptNum(f.wti.v, 2), cdp: 2 });
  if (f.btc) addIdx('btc', '비트코인', { v: f.btc.krw, c: 0, pc: f.btc.pc, basis: f.btc.basis, blong: f.btc.blong, bkind: f.btc.bkind, tLabel: f.btc.tLabel }, { unit: '원', value: rptNum(f.btc.krw, 0) + '원', chgText: '', sub: f.btc.kimchi != null ? ('김프 ' + rptPct(f.btc.kimchi, 2)) : '' });
  addIdx('samsung', '삼성전자', f.samsung, { unit: '원', dp: 0, cdp: 0 });
  addIdx('skhynix', 'SK하이닉스', f.skhynix, { unit: '원', dp: 0, cdp: 0 });

  const order = usType
    ? ['ixic', 'spx', 'dji', 'ndx', 'sox', 'nqf', 'esf', 'vix', 'nvda', 'mu', 'mu_ext', 'nvda_ext', 'tsla', 'tsla_ext', 'aapl', 'msft', 'amzn', 'meta', 'googl', 'amd', 'tsm', 'us10y', 'dxy', 'usdkrw', 'wti', 'kospi200f', 'kospi', 'kosdaq', 'samsung', 'skhynix', 'btc']
    : ['kospi', 'kosdaq', 'kospi200f', 'nqf', 'esf', 'dji', 'spx', 'ixic', 'ndx', 'sox', 'vix', 'nvda', 'mu', 'mu_ext', 'nvda_ext', 'tsla_ext', 'usdkrw', 'us10y', 'dxy', 'wti', 'btc', 'samsung', 'skhynix', 'tsla', 'aapl', 'msft', 'amzn', 'meta', 'googl', 'amd', 'tsm'];
  const rank = (k) => { const i = order.indexOf(k); return i < 0 ? 900 : i; };
  M.sort((a, b) => rank(a.key) - rank(b.key));
  return M;
}

/* ── AI 프롬프트 ── */
/* 타임별 프롬프트 가이드 — 8타임이 같은 규칙·다른 초점을 쓰도록 */
function rptKindBrief(type) {
  switch (type) {
    case 'pre': return '국장 장전 리포트 — 간밤 미 증시 마감·미국 지수 선물추종 (CFD)(US 500·US TECH 100) 발행 시점 흐름·코스피200 야간선물·주요주 시간외를 중심으로, 오늘 국내 장에서 볼 포인트를 정리한다.';
    case 'noon': return '국장 오전 리포트 — 오늘 개장 뒤 오전장 현재가(코스피·코스닥·수급·주도 섹터·특징주)를 중심으로, 오후장에 이어질 흐름을 정리한다. 국내 지수·종목 수치는 전일 종가가 아니라 장중 현재가다.';
    case 'pm': return '국장 오후 리포트 — 오후장 현재 수급 변화·코스피200 선물·환율 흐름과 막판(종가 동시호가 전) 관전 포인트를 정리한다. 국내 수치는 장중 현재가다.';
    case 'close': return '국장 마감 리포트 — 오늘 국내 장 마감 결과(지수·수급·선물)를 중심으로, 밤사이 미 증시 일정과 시간외 흐름을 전망한다.';
    case 'usclose': return '미장 마감 리포트 — 방금 마감한 미국 정규장(나스닥·S&P500·다우·필라델피아 반도체)과 빅테크·반도체 마감, 애프터마켓, 미 10년물·달러·원달러, 코스피200 야간선물 마감을 정리하고 오늘 국장에 미칠 영향을 짚는다.';
    case 'uspre': return '미장 장전 리포트 — 개장을 앞둔 미국 프리마켓(빅테크·반도체 프리마켓 등락), 나스닥100 선물추종 (US TECH 100·CFD)·S&P500 선물추종 (US 500·CFD), 오늘 밤 미국 경제지표·실적 일정, 한국 야간장 결과를 정리한다.';
    case 'us1': return '미장 전반 리포트 — 미국 정규장 개장 2시간 뒤 장중 흐름(나스닥·S&P500·다우·필라델피아 반도체·빅테크 장중 변동)과 금리·달러를 정리한다. 미국 지수·종목 수치는 장중 현재가다.';
    case 'us2': return '미장 후반 리포트 — 미국 정규장 마감 2시간 전 시점의 후반 추세(지수·반도체·빅테크), 미 10년물 국채금리·달러·원자재, 막판 관전 포인트를 정리한다. 미국 수치는 장중 현재가다.';
    default: return '국장 급변 리포트 — 장중 급등·급락이 나온 시점의 지수·수급·주도 섹터와 남은 장 관전 포인트를 정리한다.';
  }
}
function rptSummaryGuide(type) {
  if (rptIsUs(type)) return [
    '· summary: 정확히 8개. 순서 고정 —',
    '  [1] 미국 4대 지수(나스닥·S&P500·다우·필라델피아 반도체) 등락률과 지수 — 괄호로 기준·기준 날짜까지: "나스닥 (전일 정규장 종가 12.19) 25,017.28 (+0.52%)", (거래일 날짜 뒤에 06:00 KST 를 붙이지 않는다 · 06:00 KST 는 그 다음 날 한국 시각이라 하루 어긋난다)',
    '  [2] 미국 지수 선물추종 (CFD)(나스닥100 선물추종 (US TECH 100·CFD)·S&P500 선물추종 (US 500·CFD), 선물추종 (CFD) 기준 · 기준시각) 발행 시점 등락률,',
    '  [3] 빅테크·반도체 대표주(엔비디아·마이크론·테슬라·애플 등)의 정규장 등락(기준: 전일 정규장 종가 등)과 프리/애프터마켓 등락(기준: 프리마켓·애프터마켓),',
    '  [4] 미 10년물 국채금리·달러인덱스·원/달러,',
    '  [5] 필라델피아 반도체지수와 DRAM 현물가 등 반도체 사이클 지표,',
    '  [6] WTI·비트코인/김치프리미엄,',
    '  [7] 코스피·코스닥(DATA 의 시장 상태에 맞춰 표기)과 코스피200 야간선물 — 한국 시장 영향,',
    '  [8] 오늘 밤(또는 오늘) 미국 주요 일정·실적 또는 핵심 헤드라인 한 줄. DATA 에 없는 항목만 건너뛴다.',
  ];
  return [
    '· summary: 정확히 8개. 순서 고정 —',
    '  [1] 간밤 미 증시 4대 지수(다우·S&P500·나스닥·필라델피아 반도체) 등락률과 지수(기준: 전일 정규장 종가 등 DATA의 기준),',
    '  [2] 미국 지수 선물추종 (CFD)(나스닥100 선물추종 (US TECH 100·CFD)·S&P500 선물추종 (US 500·CFD), 인베스팅닷컴 기준) 발행 시점 등락률,',
    '  [3] 코스피·코스닥과 코스피200 선물(장전이면 야간선물 마감, 장중이면 현재가, 장마감이면 마감가),',
    '  [4] 수급(코스피·코스닥·선물의 외국인·기관·개인, 억원),',
    '  [5] 반도체 대표주 — 엔비디아·마이크론·TSMC·브로드컴의 정규장 등락과 시간외(애프터/프리마켓) 등락, 삼성전자·SK하이닉스,',
    '  [6] 원/달러·미 10년물·달러인덱스,',
    '  [7] WTI·비트코인/김치프리미엄,',
    '  [8] DRAM 현물가 또는 핵심 헤드라인 한 줄. DATA 에 없는 항목만 건너뛴다.',
  ];
}
function rptSecGuide(type) {
  const secs = rptSecs(type);
  const out = [
    '· 각 섹션은 2~3개 문단, 각 문단은 2~3문장으로 쓴다. 문단마다 역할을 나눈다: (원인·배경) → (수치 비교) → (다음 타임·국장 영향 관전 포인트).',
    '  짧은 토막 문장 1~2개로 끝내지 말고, 수치와 뉴스 배경을 엮어 입체적으로 서술한다.',
  ];
  if (rptIsUs(type)) {
    out.push(
      '· sections[0] ' + secs[0][0] + ':',
      '  (1) 미국 4대 지수 등락과 그 배경(헤드라인에 원인이 있으면 인용),',
      '  (2) "나스닥100 선물추종 (US TECH 100·CFD) -0.83% / S&P500 선물추종 (US 500·CFD) -0.42%"처럼 미국 지수 선물추종 (CFD)의 발행 시점 흐름을 반드시 넣는다 — CME 실물 선물이 아니므로 \'선물\'이라는 말 하나만은 쓰지 않는다,',
      '  (3) 빅테크·반도체 대표주 흐름(정규장·프리마켓·애프터마켓을 구분),',
      '  (4) 미 10년물·달러인덱스·원/달러, 코스피200 야간선물을 엮어 오늘(또는 내일) 국장 출발에 미칠 영향을 한 문장으로 전망한다.',
      '· sections[1] ' + secs[1][0] + ':',
      '  (1) 필라델피아 반도체지수 등락,',
      '  (2) 엔비디아·마이크론·AMD·TSMC·브로드컴의 정규장 등락 — 프리/애프터마켓 수치가 있으면 "정규장 상승 마감 후 애프터마켓 하락"처럼 방향과 수치를 둘 다 쓴다,',
      '  (3) 마이크론 등 실적·가이던스·수출규제 헤드라인이 있으면 그 내용과 시간외 반응을 헤드라인 제목·요약 범위 안에서 설명,',
      '  (4) 애플·마이크로소프트·테슬라·아마존·메타·알파벳 등 빅테크 흐름과 DRAMeXchange 현물가(DDR5 이름·평균가·기준일)를 넣는다.',
      '· sections[2] ' + secs[2][0] + ':',
      '  (1) 미 10년물 금리, (2) 달러인덱스, (3) 원/달러 환율, (4) WTI 유가, (5) 비트코인·김치프리미엄 — 달러인덱스와 김치프리미엄을 반드시 넣고, 금리·달러 흐름이 기술주 밸류에이션에 주는 방향을 한 문장으로 해석한다.',
      '· sections[3] ' + secs[3][0] + ':',
      '  (1) 미국 주요 일정(시각·지표·이전/예상/실제, 한국시간 병기), (2) 빅테크 실적·발표 일정,',
      '  (3) 헤드라인 흐름 — 시장에 가장 중요한 3~5건을 골라 제목과 요약의 이유·배경을 1문장씩 풀어 쓴다. 미국 지수·반도체·실적 헤드라인과 국내 증시 헤드라인을 고르게 포함한다.',
      '  (4) 관전 포인트와 국장 영향. strategy 필드에는 한 줄 전략(관전 포인트) 한 문장.',
    );
  } else {
    out.push(
      '· sections[0] ' + secs[0][0] + ':',
      '  (1) 간밤 미 증시 4대 지수 등락과 그 배경(헤드라인에 원인이 있으면 인용),',
      '  (2) "발행 시점 나스닥100 선물추종 (US TECH 100·CFD) -0.83% / S&P500 선물추종 (US 500·CFD) -0.42%"처럼 미국 지수 선물추종 (CFD)의 발행 시점 흐름을 반드시 넣는다 — CME 실물 선물이 아니므로 \'선물\'이라는 말 하나만은 쓰지 않는다,',
      '  (3) 코스피200 선물 — 장전이면 야간선물 마감가와 전일 정규장 종가 비교, 장중이면 현재가, 장마감이면 마감가,',
      '  (4) 코스피·코스닥·선물(코스피200 선물)의 외국인·기관·개인 수급 숫자(예: 외국인 4,259억원 순매도). 지금 흐름을 헤드라인과 연결해 다음 타임(오후장·마감·다음 날) 전망을 한 문장으로 쓴다.',
      '· sections[1] ' + secs[1][0] + ':',
      '  (1) 필라델피아 반도체지수 등락,',
      '  (2) 엔비디아·마이크론·TSMC·브로드컴의 정규장 등락과 시간외 등락 — 시간외가 있으면 "정규장 상승 마감 후 애프터마켓 하락"처럼 방향과 수치를 둘 다 쓴다,',
      '  (3) 마이크론 등 실적·가이던스·수출규제 헤드라인이 있으면 그 내용과 시간외 반응을 헤드라인 제목·요약 범위 안에서 설명,',
      '  (4) 삼성전자·SK하이닉스와 DRAMeXchange 현물가(DDR5 이름·평균가·기준일) — DRAM 현물가를 반드시 넣는다.',
      '· sections[2] ' + secs[2][0] + ':',
      '  (1) 원/달러 환율, (2) 미 10년물 금리와 달러인덱스, (3) WTI 유가, (4) 비트코인·김치프리미엄 — 달러인덱스와 김치프리미엄을 반드시 넣고, 환율·금리 흐름이 국내 증시에 주는 방향을 한 문장으로 해석한다.',
      '· sections[3] ' + secs[3][0] + ':',
      '  (1) 오늘 주요 일정(시각·국가·지표·이전/예상/실제), (2) 다음 영업일 주요 일정,',
      '  (3) 헤드라인 흐름 — 12~15건 중 시장에 가장 중요한 3~5건을 골라 제목과 요약의 이유·배경을 1문장씩 풀어 쓴다. 국내 증시 시황(코스피·코스닥, 특징주) 헤드라인과 글로벌 반도체·실적·시간외 헤드라인을 반드시 고르게 포함한다.',
      '  (4) 관전 포인트. 일정이 비어 있으면 오늘 헤드라인과 오늘 일정만으로 쓴다. strategy 필드에는 한 줄 전략(관전 포인트) 한 문장.',
    );
  }
  return out;
}
function rptSystemPrompt(type) {
  const secs = rptSecs(type);
  return [
    '너는 한국 주식·증시 앱 "마켓라이브"의 시황 리포트 에디터다.',
    '사용자는 이 리포트를 카톡 단톡방에 공유한다. 하루에 국장 4번(장전·오전·오후·마감)과 미장 4번(장전·전반·후반·마감), 모두 8번 발행되는 짧은 타임 리포트다.',
    '독자는 2~3분 안에 "지금 시장이 어디로 가는지, 다음 타임에 무엇을 볼지"를 파악하려는 개인 투자자다.',
    '한지영·김영환 애널리스트의 모닝노트처럼 숫자만 나열하지 말고 "왜 그랬는지 → 무엇이 이어지는지 → 다음에 무엇을 볼지"를 연결해 읽을 맛 있게 쓴다.',
    '아래 DATA(JSON)에 들어 있는 실제 수치와 헤드라인(제목+요약)만 근거로 한국어 리포트를 쓴다.',
    '',
    '절대 규칙(위반 시 출력 폐기):',
    '1) DATA 에 없는 숫자·등락률·목표주가·컨퍼런스콜·발언·애널리스트 이름·날짜를 절대 지어내지 않는다. 모든 숫자는 DATA 에 적힌 표기(쉼표·소수 자리 포함)를 그대로 옮긴다. 새로 계산·반올림·추정하지 않는다.',
    '2) DATA 에 값이 없는 항목은 언급하지 않는다. "데이터 없음"이라고 적지 말고 그냥 빼라.',
    '3) 매수·매도·목표가·손절 추천 금지. 4번 섹션은 "관전 포인트"로만 쓴다.',
    '4) 헤드라인에 나온 사실(실적·가이던스·수출규제·시간외 반응·특징주 등)은 제목과 요약에 적힌 범위 안에서만 이유와 배경을 설명한다. 요약에 없는 원인을 추측해서 단정하지 않는다. "실적 발표 후 반등이 예상된다", "가이던스 상향이 기대된다" 같은 전망·추측 문장을 DATA 근거 없이 쓰지 않는다.',
    '5) 과장·밈·이모지 남발 금지. 종목·지수·수치는 한 문단에 한 번씩만 인용한다.',
    '6) 출력은 JSON 객체 하나만. 코드블록(```)이나 앞뒤 설명 문장 금지.',
    '',
    '[중복·반복 금지 — 반드시 지킨다]',
    '· 같은 문장·같은 수치 나열 문단을 두 번 쓰지 않는다. 앞 섹션에서 쓴 문장을 다른 섹션에 다시 쓰지 않는다.',
    '· "▸ 시간외 시장 (애프터마켓)" 같은 소제목은 리포트 전체에서 한 번만 쓰고, 종목은 그 아래 "• " 불릿으로 한 번에 모아 쓴다. 소제목을 문단마다 반복하지 않는다.',
    '· 시간외(애프터마켓·프리마켓) 종목은 섹션 1과 섹션 2 중 한 곳에만 쓴다. 두 섹션에 같은 종목의 정규장→시간외 수치를 겹쳐 쓰지 않는다.',
    '· "• 상승 마감했다.", "• 하락했다.", "• 마감했다." 처럼 주어와 수치가 없는 파편 불릿을 만들지 않는다. 모든 불릿은 "종목·지표 이름 + 수치 + 방향"을 갖춘 완전한 문장이어야 한다.',
    '· summary 8개와 본문에서 같은 문장을 복사해 쓰지 않는다.',
    '· 같은 종목을 여러 줄에 나눠 적지 않는다. 시간외가 있으면 "• 마이크론: 정규장 771.03 (-0.37%) → 애프터마켓 771.30 (+0.04%)" 한 줄로 합친다.',
    '',
    '[방향·사실 일치 — 반드시 지킨다]',
    '· 정규장 등락과 시간외 등락의 방향을 섞지 않는다. "정규장 -0.37% → 애프터마켓 +0.04%" 이면 시간외는 "상승"이며 절대 "하락했다"고 쓰지 않는다. 시간외 문장은 시간외 등락률(%)의 부호를 그대로 따라간다.',
    '· "+" 수치에는 상승·강세·반등, "-" 수치에는 하락·약세·조정만 쓴다. "0.00%"는 "보합"이다.',
    '· 같은 리포트 안에서 달러인덱스·금리·환율의 같은 방향(상승/하락)을 두고 한 곳에서 "긍정적"이라 하고 다른 곳에서 "부정적"이라고 쓰지 않는다. 한 가지 해석으로 통일하고, 다른 변수(예: 야간선물 상승)는 따로 구분해 쓴다.',
    '· 괄호는 한 겹만 쓴다. "선물추종 (CFD) 마감"처럼 이미 괄호가 든 말을 또 괄호로 감싸지 않는다 — 바깥 괄호 안에 넣을 때는 "(선물추종·CFD 마감 04:58 KST)"처럼 한 겹으로 평탄화한다.',
    '· DATA 에 없는 실적·가이던스·수출규제·컨퍼런스콜 내용을 추측하지 않는다. 헤드라인 제목·요약에 적힌 범위만 인용한다.',
    '· 지표를 나열할 때 같은 종목의 정규장과 시간외를 따로 두 줄로 중복 나열하지 않는다.',
    '',
    '출력 JSON 형식:',
    '{"summary":["핵심 요약 8개(각 한 문장, 핵심 숫자 포함)"],',
    ' "sections":[{"paras":["문단1","문단2","문단3"]},{"paras":["문단1","문단2","문단3"]},{"paras":["문단1","문단2"]},{"paras":["문단1","문단2","문단3"]}],',
    ' "strategy":"마켓라이브 한 줄 전략(관전 포인트)"}',
    'sections 는 반드시 4개, 순서는 ① ' + secs[0][0] + ' ② ' + secs[1][0] + ' ③ ' + secs[2][0] + ' ④ ' + secs[3][0] + '.',
    '',
    '[구성 — 반드시 지킨다]',
    ...rptSummaryGuide(type),
    ...rptSecGuide(type),
    '· 국내 지수·종목의 상태가 PREOPEN(장전)이면 반드시 "(전일 종가 12.22)" 처럼 전일 종가 기준이라고 밝히고 "거래되고 있습니다·거래 중·현재가" 같은 현재 거래 서술을 절대 쓰지 않는다. 장전에 NXT_프리마켓 수치가 DATA 에 있으면 "(NXT 프리마켓 HH:MM KST)" 라벨로 전일 종가와 분리해 따로 적는다. 시장상태가 "진행 중(장중)"이면 지수·종목 수치는 현재가이므로 "전일 종가"라고 쓰지 않는다.',
    '· 시간외(애프터마켓/프리마켓) 수치는 반드시 "정규장"과 "시간외"를 구분해서 쓴다.',
    '· 야간 코스피200 선물 마감 시각은 06:00 KST 다(05:00 이라고 쓰지 않는다).',
    '· 미국 정규장 마감은 한국 시간 다음 날 06:00 이지만, 지수·종목 종가의 날짜는 미국 거래일(예: 12.23)로만 적는다. "전일 정규장 종가 12/23 06:00 KST"처럼 거래일+06:00 KST 를 붙이면 하루 전 날짜가 돼 틀린다. 06:00 KST 는 야간 코스피200 선물 마감에만 쓴다.',
    '· 코스피·코스닥(한국 지수)의 종가는 15:30 KST 정규장 마감이다. 한국 지수에 "06:00 KST"를 절대 붙이지 않는다.',
    '· 투자자별 수급 합계는 개인·외국인·기관 3주체만 합산한 값이다(기타법인 제외) — 합계를 말할 때는 그대로 옮기고 임의로 재계산하지 않는다.',
    '· 이 리포트는 발행 시점의 고정 스냅샷이다. "실시간"이라는 표현을 쓰지 말고 DATA 의 "기준"(전일 정규장 종가·정규장 마감·정규장 현재가·프리마켓·애프터마켓·선물추종 (CFD)·야간선물·야간선물 마감·발행 시점 등)과 "기준시각"을 바로 뒤에 괄호로 붙여 쓴다. 예) "나스닥 (전일 정규장 종가 12.19) 25,017.28 (+0.52%)", "엔비디아 (프리마켓 12/21 22:15 KST) 141.60 (+0.11%)".',
    '· "전일 정규장 종가" 수치를 현재가·장중 시세처럼 쓰지 않는다. 마지막 체결이 전일 종가이면 반드시 "전일 정규장 종가"라고 밝힌다.',
    '[가독성 — 표·항목 정리. 반드시 지킨다]',
    '· 한 문단에 여러 수치를 콤마(,)로 길게 나열하지 않는다. 설명 문장은 2~3줄 이내로 짧게 끊어 쓴다.',
    '· 수치 목록은 첫 줄에 짧은 제목을 쓰고, 다음 줄부터 항목마다 "• " 로 한 줄씩 나눈다. 줄바꿈은 JSON 문자열 안의 \\n 이스케이프로 표기한다.',
    '  예) "주요 반도체주 정규장 마감\\n• 엔비디아 137.77 (+11.75%)\\n• 마이크론 859.81 (+7.24%)"',
    '· 시간외 흐름은 종목당 한 줄로 "• 마이크론: 정규장 859.81 (+7.24%) → 프리마켓 799.30 (-7.04%)" 형식으로 쓴다.',
    '· 수급은 "• 코스피: 외국인 2,582억원 순매도 · 기관 2,238억원 순매수 · 개인 37억원 순매수" 형식으로 한 줄에 정리한다. 코스피·코스닥에 이어 선물 수급도 "• 선물: 외국인 ... · 기관 ... · 개인 ..." 한 줄로 넣는다.',
    '· 일정은 "• 12:00 Japan 일본 금리결정 (예상 1.50%, 이전 1.25%)" 형식으로 나라 이름은 DATA 표기 그대로 두고 한 줄에 쓴다.',
    '· 헤드라인은 "• [언론사] 제목 — 요약" 형식으로 항목마다 한 줄씩 쓴다. 요약에는 DATA 의 요약을 그대로 쓰고 다른 내용을 지어 넣지 않는다.',
    '종류: ' + rptKindBrief(type),
    '문체: 담백한 증권사 모닝노트 톤. 존댓말. 문단 첫 줄은 "·" 기호로 시작하지 않는다(항목 나열 줄은 "• " 사용). 각 문단은 완전한 문장으로 끝낸다.',
  ].join('\n');
}
/* v4.8.4 · AI JSON 파서 — 코드펜스·제어문자·잘린 JSON(문자열/배열/객체 미닫힘)까지 복구 시도 */
function rptRepairJson(s0) {
  let out = '', stack = [], inStr = false, esc = false;
  for (const ch of s0) {
    out += ch;
    if (inStr) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === '"') inStr = false;
      continue;
    }
    if (ch === '"') inStr = true;
    else if (ch === '{' || ch === '[') stack.push(ch === '{' ? '}' : ']');
    else if (ch === '}' || ch === ']') stack.pop();
  }
  let fixed = out + (inStr ? '"' : '');
  fixed = fixed.replace(/[\s,]+$/, '');
  for (let k = 0; k < 8; k++) {
    const cand = fixed.replace(/[,:]\s*$/, '') + stack.slice().reverse().join('');
    try { return JSON.parse(cand); } catch (_) {}
    const idx = Math.max(fixed.lastIndexOf(','), fixed.lastIndexOf(':'));
    if (idx < 1) break;
    fixed = fixed.slice(0, idx);
  }
  return null;
}
function rptParseJson(text) {
  let t = String(text || '').trim();
  t = t.replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/i, '').trim();
  const a = t.indexOf('{'), b = t.lastIndexOf('}');
  if (a < 0) return null;
  const body = b > a ? t.slice(a, b + 1) : t.slice(a);
  try { return JSON.parse(body); } catch (_) {}
  const ctrl = body.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]+/g, ' ');
  if (ctrl !== body) { try { return JSON.parse(ctrl); } catch (_) {} }
  const rep = rptRepairJson(ctrl);
  if (rep) return rep;
  return rptRepairJson(body);
}
/* AI 출력의 모든 숫자가 DATA 안에 실제로 있는 숫자인지 전수 검사 — 없는 숫자가 하나라도 있으면 폐기 */
function rptNumberAudit(rep, facts, dataStr) {
  const text = [].concat(rep.summary || [], (rep.sections || []).flatMap((s) => s.paras || []), [rep.strategy || '']).join(' ');
  const toks = text.match(/\d[\d,]*(?:\.\d+)?/g) || [];
  const allowed = new Set();
  const addNums = (str) => { (String(str).match(/\d[\d,]*(?:\.\d+)?/g) || []).forEach((x) => allowed.add(x.replace(/,/g, ''))); };
  addNums(JSON.stringify(facts));
  addNums(JSON.stringify(rptMetrics(facts)));
  if (dataStr) addNums(dataStr);          // 프롬프트에 넘긴 표기 그대로(예: '$52.000')도 허용
  addNums(facts.date + ' ' + facts.date.replace(/-/g, '.') + ' ' + facts.date.replace(/-/g, '') + ' ' + facts.asOf);
  const bad = [];
  for (const tk of toks) {
    const clean = tk.replace(/,/g, '');
    if (/^\d{1,2}$/.test(clean) && +clean <= 12) continue;           // 문단 번호·순번
    if (/^(19|20)\d\d$/.test(clean)) continue;                        // 연도
    if (allowed.has(clean)) continue;
    bad.push(tk);
  }
  return bad;
}
/* ══════════════════════════════════════════════════════════════════
   v1.10.10 · 리포트 품질 가드 — rptSanitizeAi · rptDirectionAudit · rptServeReport
   ─ AI 출력(또는 KV에 남은 옛 리포트)의 중복 문장·파편 불릿·반복 소제목·
     이중 괄호·방향 불일치·근거 없는 추측·자기모순을 저장·조회 직전에 걷어낸다.
   ══════════════════════════════════════════════════════════════════ */
function rptSplitSentences(text) {
  const s = String(text == null ? '' : text).replace(/\r/g, '').trim();
  if (!s) return [];
  return s.replace(/([.!?。])\s+/g, '$1\u0001').split('\u0001').map((x) => x.trim()).filter(Boolean);
}
function rptSanFlattenParens(s) {
  let out = String(s == null ? '' : s), guard = 0;
  while (guard++ < 6) {
    const prev = out;
    out = out.replace(/\(([^()]*)\(([^()]*)\)([^()]*)\)/g, (m, a, b, c) => {
      const inner = String(b || '').trim();
      const left = String(a || '').replace(/\s+$/, '');
      const right = String(c || '').replace(/^\s+/, '');
      if (!inner) return '(' + left + (right ? ' ' + right : '') + ')';
      if (!left) return '(' + inner + (right ? ' ' + right : '') + ')';
      return '(' + left + '·' + inner + (right ? ' ' + right : '') + ')';
    });
    if (out === prev) break;
  }
  /* v1.10.12 · 바로 붙은 두 괄호 정리 — '(야간) (야간선물 마감 06:00 KST)' → '(야간선물 마감 06:00 KST)',
     '(CFD) (선물추종·CFD 08:38 KST)' → '(CFD · 08:38 KST)' (저장 전 요약·본문·공유문구 전부) */
  out = out.replace(/\s*\(([^()]*)\)\s*\(\s*선물추종\s*[·,]?\s*CFD\s*([^()]*)\)/g, (m, a, b) => {
    const tt = String(b || '').trim();
    return ' (' + String(a || '').trim().replace(/\s*[·,]\s*$/, '') + (tt ? ' · ' + tt : '') + ')';
  });
  out = out.replace(/\s*\(([^()]{1,12})\)\s*\((\1[^()]*)\)/g, (m, a, b) => ' (' + b + ')');
  return out;
}
function rptSanTidyText(s) {
  let t = String(s == null ? '' : s);
  t = t.replace(/\r\n?/g, '\n').replace(/[\u200B-\u200D\uFEFF]/g, '');
  t = rptSanFlattenParens(t);
  t = t.replace(/대니|danny/gi, '마켓라이브');
  t = t.replace(/[ \t]+/g, ' ').replace(/ *\n */g, '\n').replace(/\n{2,}/g, '\n').trim();
  return t;
}
function rptSanNormKey(s) {
  return String(s == null ? '' : s).replace(/^[\s•·▪▸▶►\-–]+/, '').replace(/[\s\p{P}\p{S}]/gu, '').toLowerCase().slice(0, 240);
}
/* "• 상승 마감했다." "• 하락했다." "• 마감했다." 같은 주어·수치 없는 파편 불릿 */
function rptIsFragmentLine(line) {
  const s = String(line == null ? '' : line).replace(/^[\s•·▪▸▶►\-–]+/, '').replace(/\s+/g, ' ').trim();
  if (!s) return true;
  if (/\d/.test(s)) return false;
  if (s.length > 28) return false;
  const DIR = '(?:상승|하락|보합|강세|약세|혼조|급등|급락|반등|조정|횡보|강보합|약보합|상승세|하락세|오름세|내림세)';
  const VERB = '(?:마감(?:했다|했습니다|하며|한)?|했다|마쳤(?:다|습니다)|거래를\\s*마쳤(?:다|습니다)|나타났(?:다|습니다)|보였(?:다|습니다)|기록했(?:다|습니다)|이어졌(?:다|습니다)|출발(?:했다|했습니다))';
  if (new RegExp('^' + DIR + '\\s*(?:를|으로|로|세|장|흐름)?\\s*' + VERB + '?\\.?$').test(s)) return true;
  if (/^(?:마감(?:했다|했습니다)|마쳤(?:다|습니다)|거래를\s*마쳤(?:다|습니다))\.?$/.test(s)) return true;
  return false;
}
/* ── 방향 감사용 사실 표 — 종목·지표 별칭 → 실제 등락 부호 ── */
function rptAuditSubjects(f) {
  const S = [];
  const numOr = (v) => (v === null || v === undefined || v === '' || !isFinite(Number(v))) ? null : Number(v);
  const add = (names, pc, extPc) => { const p = numOr(pc); if (p === null) return; S.push({ names: names.filter(Boolean), pc: p, extPc: numOr(extPc) }); };
  const usBy = {}; (f.us || []).forEach((x) => { if (x && x.key) usBy[x.key] = x; });
  const futBy = {}; (f.usFut || []).forEach((x) => { if (x && x.key) futBy[x.key] = x; });
  const u = (k) => usBy[k];
  const fu = (k) => futBy[k];
  if (fu('NQ=F')) add(['나스닥100 선물추종', '나스닥100선물추종', 'US TECH 100', '나스닥100 선물', '나스닥 선물'], fu('NQ=F').pc);
  if (fu('ES=F')) add(['S&P500 선물추종', 'S&P500선물추종', 'S&P 500 선물추종', 'US 500', 'S&P500 선물'], fu('ES=F').pc);
  if (fu('YM=F')) add(['다우 선물추종', 'US 30', '다우 선물'], fu('YM=F').pc);
  if (fu('RTY=F')) add(['러셀2000 선물추종', '러셀2000 선물', 'US 2000'], fu('RTY=F').pc);
  if (u('.NDX')) add(['나스닥100', '나스닥 100'], u('.NDX').pc);
  if (u('.IXIC')) add(['나스닥'], u('.IXIC').pc);
  if (u('.SPX')) add(['S&P500', 'S&P 500'], u('.SPX').pc);
  if (u('.DJI')) add(['다우'], u('.DJI').pc);
  if (u('.SOX')) add(['필라델피아 반도체지수', '필라델피아 반도체', '필라델피아반도체'], u('.SOX').pc);
  if (u('.VIX')) add(['VIX', '공포지수'], u('.VIX').pc);
  const stocks = [['NVDA', ['엔비디아', 'NVIDIA', 'Nvidia']], ['MU', ['마이크론', 'Micron']], ['TSLA', ['테슬라']], ['AAPL', ['애플']], ['MSFT', ['마이크로소프트']], ['AMZN', ['아마존']], ['META', ['메타']], ['GOOGL', ['알파벳', '구글']], ['AMD', ['AMD']], ['TSM', ['TSMC']], ['AVGO', ['브로드컴']]];
  for (const [k, names] of stocks) { const x = u(k); if (x) add(names, x.pc, x.ext ? x.ext.pc : null); }
  if (f.kospi) add(['코스피'], f.kospi.pc);
  if (f.kosdaq) add(['코스닥'], f.kosdaq.pc);
  if (f.fut) add([f.fut.label || '코스피200 선물', '코스피200 야간선물', '코스피200 선물', '코스피200선물'], f.fut.pc);
  if (f.samsung) add(['삼성전자'], f.samsung.pc);
  if (f.skhynix) add(['SK하이닉스', 'SK 하이닉스', '하이닉스'], f.skhynix.pc);
  if (f.fx) add(['원/달러 환율', '원/달러', '원달러', '원·달러'], f.fx.pc);
  if (f.us10y) add(['미 10년물', '미10년물', '미국 10년물', '국채금리', '10년물 금리'], f.us10y.c != null ? f.us10y.c : f.us10y.pc);
  if (f.dxy) add(['달러인덱스', '달러 인덱스'], f.dxy.c != null ? f.dxy.c : f.dxy.pc);
  if (f.wti) add(['WTI 유가', 'WTI', '원유'], f.wti.pc);
  if (f.btc) add(['비트코인', 'BTC'], f.btc.pc);
  if (f.btc) add(['가상자산 시장', '가상자산', '코인 시장'], f.btc.pc);
  return S.filter((x) => x.names.length);
}
function rptMatchSubjects(clause, subjects) {
  let text = ' ' + String(clause || '') + ' ';
  const flat = [];
  for (const s of subjects) for (const n of s.names) flat.push([n, s]);
  flat.sort((a, b) => b[0].length - a[0].length);
  const hits = [];
  for (const [name, subj] of flat) {
    if (!name) continue;
    let idx = text.toLowerCase().indexOf(name.toLowerCase());
    while (idx >= 0) {
      const before = text.slice(Math.max(0, idx - 10), idx);
      const after = text.slice(idx + name.length, idx + name.length + 12);
      const isExt = /애프터|프리마켓|시간외|프리\s*마켓/.test(after) || /애프터|프리마켓|시간외/.test(before);
      hits.push({ subj, idx, end: idx + name.length, isExt, name });
      text = text.slice(0, idx) + ' '.repeat(name.length) + text.slice(idx + name.length);
      idx = text.toLowerCase().indexOf(name.toLowerCase());
    }
  }
  hits.sort((a, b) => a.idx - b.idx);
  return hits;
}
const RPT_DIR_UP_RE = /(상승|급등|반등|강세|올랐|올라|오른|상승세|우상향|치솟|신고가|최고치)/g;
const RPT_DIR_DOWN_RE = /(하락|급락|약세|내렸|내려|내린|떨어|밀렸|밀림|후퇴|하락세|신저가|최저치)/g;
function rptDirTokens(clause) {
  const s = String(clause || '');
  const out = [];
  const scan = (re, sign) => {
    re.lastIndex = 0; let m;
    while ((m = re.exec(s))) {
      const tail = s.slice(m.index + m[0].length, m.index + m[0].length + 8);
      if (/^\s*(?:하지|못하|하진|치\s*못|할\s*수\s*없|되지는|되진)/.test(tail)) continue;
      out.push({ idx: m.index, sign, word: m[0] });
    }
  };
  scan(RPT_DIR_UP_RE, 1); scan(RPT_DIR_DOWN_RE, -1);
  out.sort((a, b) => a.idx - b.idx);
  return out;
}
function rptPctTokens(clause) {
  const s = String(clause || '');
  const out = [];
  const re = /\(([+-]\d[\d,.]*%?)\)|([+-]\d[\d,.]*%)/g;
  let m;
  while ((m = re.exec(s))) {
    const raw = (m[1] || m[2] || '').replace(/[,%]/g, '');
    const v = Number(raw);
    if (!isFinite(v)) continue;
    out.push({ idx: m.index, end: re.lastIndex, v, raw: m[0] });
  }
  return out;
}
/* 문장 하나의 방향 불일치 — 예: "마이크론 ... (+0.04%)로 하락했다", "마이크론의 애프터마켓 하락은 …" */
function rptDirectionIssuesOfSentence(sentence, subjects) {
  const issues = [];
  const s = String(sentence || '').trim();
  if (!s) return issues;
  const clauses = s.split(/,\s+|\s+·\s+|\s+\/\s+|\s+—\s+|\s+[–-]\s+/).map((x) => x.trim()).filter(Boolean);
  for (const c of clauses) {
    const dirs = rptDirTokens(c);
    if (!dirs.length) continue;
    const pcts = rptPctTokens(c);
    const hits = rptMatchSubjects(c, subjects);
    for (const d of dirs) {
      let best = null, bd = 1e9;
      for (const p of pcts) { const dist = d.idx >= p.end ? d.idx - p.end : (p.idx - d.idx); if (dist < bd) { bd = dist; best = p; } }
      const nearHits = hits.filter((h) => h.end <= d.idx && d.idx - h.end <= 30);
      const hit = nearHits.length ? nearHits[nearHits.length - 1] : null;
      let src = null;
      if (hit) {
        const hitsAfterPct = best ? hits.filter((h2) => h2.idx >= best.end && h2.end <= d.idx) : [];
        if (!best) {
          const vals = nearHits.map((h) => (h.isExt && h.subj.extPc != null) ? h.subj.extPc : h.subj.pc);
          const contrad = vals.every((v) => (v > 0 && d.sign < 0) || (v < 0 && d.sign > 0) || (v === 0 && d.sign !== 0));
          if (contrad) issues.push({ type: 'direction', text: c, detail: nearHits[0].name + ' ' + vals.join('/') + ' → ' + d.word });
        } else if (hit.idx >= best.idx || hitsAfterPct.length || bd > 12) {
          const h2 = hitsAfterPct.length ? hitsAfterPct[hitsAfterPct.length - 1] : hit;
          src = { v: (h2.isExt && h2.subj.extPc != null) ? h2.subj.extPc : h2.subj.pc, label: h2.name };
        } else src = { v: best.v, label: best.raw };
      } else if (best) src = { v: best.v, label: best.raw };
      if (!src) continue;
      if (src.v > 0 && d.sign < 0) issues.push({ type: 'direction', text: c, detail: src.label + ' → ' + d.word });
      else if (src.v < 0 && d.sign > 0) issues.push({ type: 'direction', text: c, detail: src.label + ' → ' + d.word });
      else if (src.v === 0 && d.sign !== 0) issues.push({ type: 'direction', text: c, detail: src.label + ' → ' + d.word });
    }
  }
  return issues;
}
/* 근거 없는 추측·환각 패턴 — 예: "실적 발표 후의 반등이 예상된다" */
const RPT_HALLU_RES = [
  /(?:실적|가이던스|컨퍼런스콜|어닝|수주|신제품|수출규제)\s*(?:발표|공개|상향|하향|조정|서프라이즈)?\s*(?:후|이후|여파로|덕분에|에\s*따른|기대감?으로)[^.\n]{0,16}(?:반등|재반등|상승\s*반전|급등|상승|하락|조정)[^.\n]{0,8}(?:이|을)?\s*(?:예상|전망|기대)/,
  /(?:반등|재반등|상승\s*반전)\s*(?:이|을)?\s*(?:예상|전망|기대)\s*(?:된다|됩니다|한다|하는\s*분위기)/,
  /(?:목표주가|투자의견|컨퍼런스콜에서)\s*(?:는|를|가)?\s*[^.\n]{0,12}(?:제시|상향|하향|밝혔|전망했|예상)/,
];
function rptHallucinationIssues(sentence, factsJson) {
  const s = String(sentence || '');
  const out = [];
  for (const re of RPT_HALLU_RES) {
    const m = re.exec(s);
    if (!m) continue;
    const hit = m[0].replace(/\s+/g, ' ').trim();
    const fj = String(factsJson || '');
    if (fj && (fj.indexOf(hit.toLowerCase()) >= 0 || fj.indexOf(hit.replace(/\s+/g, '').toLowerCase()) >= 0)) continue;
    out.push({ type: 'hallucination', text: hit });
  }
  return out;
}
/* 자기모순 — 같은 변수(달러인덱스·금리·원/달러)의 같은 방향을 두고 긍정↔부정을 번갈아 쓰는 경우 */
function rptPolarityClaims(sentence) {
  const s = String(sentence || '');
  const out = [];
  const drivers = [['달러인덱스', /달러인덱스|달러 인덱스/], ['금리', /미\s*10년물|국채금리|10년물/], ['원/달러', /원\/달러|원달러/]];
  for (const [k, re] of drivers) {
    if (!re.test(s)) continue;
    let dir = null;
    if (/상승|오르|올랐|강세/.test(s)) dir = 'up'; else if (/하락|내리|내렸|약세/.test(s)) dir = 'down';
    if (!dir) continue;
    let pol = null;
    if (/긍정|우호|호재|유리|도움/.test(s)) pol = 'pos'; else if (/부정|부담|악재|불리|위축|압박/.test(s)) pol = 'neg';
    if (pol) out.push({ driver: k, dir, pol });
  }
  return out;
}
/* 보고서 전체 방향 감사 — 비어 있으면 통과, 하나라도 있으면 AI 출력 폐기(재시도/결정형 폴백) */
function rptDirectionAudit(rep, facts) {
  const f = facts || (rep && rep.facts) || {};
  const subjects = rptAuditSubjects(f);
  let factsJson = '';
  try { factsJson = JSON.stringify(f).toLowerCase(); } catch (_) {}
  const issues = [];
  const polMap = new Map();
  const scanText = (text, opts) => {
    const o = opts || {};
    const lines = String(text || '').replace(/\r/g, '').split('\n').map((x) => x.trim()).filter(Boolean);
    for (const ln of lines) {
      const isHeadline = o.headline || /^[•·]?\s*\[[^\]]{1,24}\]/.test(ln);
      for (const sent of rptSplitSentences(ln.replace(/^[•·]\s*/, ''))) {
        for (const h of rptHallucinationIssues(sent, factsJson)) issues.push('[hallucination] ' + h.text.slice(0, 80));
        if (!isHeadline) {
          for (const d of rptDirectionIssuesOfSentence(sent, subjects)) issues.push('[direction] ' + d.text.slice(0, 90) + ' :: ' + d.detail);
          for (const p of rptPolarityClaims(sent)) {
            const key = p.driver + ':' + p.dir;
            const prev = polMap.get(key);
            if (prev && prev !== p.pol) issues.push('[contradiction] ' + key + ' ' + prev + ' ↔ ' + p.pol + ' :: ' + sent.slice(0, 70));
            if (!polMap.has(key)) polMap.set(key, p.pol);
          }
        }
      }
    }
  };
  (rep && rep.summary || []).forEach((s) => scanText(s));
  (rep && rep.sections || []).forEach((sec) => { (sec && sec.paras || []).forEach((p) => scanText(p)); });
  if (rep && rep.strategy) scanText(rep.strategy);
  return issues.slice(0, 12);
}
/* 저장·조회 직전 정제 — 원문을 파괴하지 않도록 얕은 복제 후 처리 */
/* v4.12.66 · P0-1 — AI 편집 리포트의 종가 시각 하루 어긋남 교정 + 한국 지수 06:00 KST 오표기 제거.
   · "전일 정규장 종가 12/23 06:00 KST" → "전일 정규장 종가 12.23" (미 정규장 마감은 KST 다음 날 06:00 이라 거래일+06:00 KST 는 하루 전 날짜가 된다)
   · "(전일 종가 12/22 06:00 KST)" 같은 괄호 안 종가 표기의 06:00 KST 제거(국장은 15:30 마감)
   · '야간선물 마감 06:00 KST'는 정상이라 건드리지 않는다. */
function rptFixCloseTimes(s) {
  if (typeof s !== 'string' || s.indexOf('06:00') < 0) return s;
  let t = s;
  t = t.replace(/((?:전일\s*)?(?:현물\s*)?(?:정규장|정규)\s*(?:종가|마감)\s*)(\d{1,2})[\/.](\d{1,2})\s*(?:06:00|6:00)\s*KST/g, (m, p, a, b) => p + String(a).padStart(2, '0') + '.' + String(b).padStart(2, '0'));
  t = t.replace(/(\((?:[^()]{0,48}?)(?:전일\s*종가|정규장\s*종가|정규장\s*마감|현물\s*종가)(?:[^()]{0,30}?))\s*(?:06:00|6:00)\s*KST(\s*\))/g, '$1$2');
  t = t.replace(/((?:코스피|코스닥)(?!\s*(?:200|선물))[^()\n]{0,24}?)\s*(?:06:00|6:00)\s*KST/g, (m, p, off, str) => {
    const ctx = String(str || '').slice(Math.max(0, off - 14), off + 24);
    return /야간|선물\s*마감/.test(ctx) ? m : p;
  });
  return t;
}
function rptFixCloseTimesDeep(rep) {
  if (!rep || typeof rep !== 'object') return rep;
  if (Array.isArray(rep.summary)) rep.summary = rep.summary.map((x) => rptFixCloseTimes(String(x == null ? '' : x)));
  if (Array.isArray(rep.sections)) rep.sections.forEach((se) => { if (se && Array.isArray(se.paras)) se.paras = se.paras.map((x) => rptFixCloseTimes(String(x == null ? '' : x))); });
  if (typeof rep.strategy === 'string') rep.strategy = rptFixCloseTimes(rep.strategy);
  if (typeof rep.preview === 'string') rep.preview = rptFixCloseTimes(rep.preview);
  return rep;
}
function rptSanitizeAi(rep, facts) {
  if (!rep || typeof rep !== 'object') return rep;
  const f = facts || rep.facts || {};
  const subjects = rptAuditSubjects(f);
  let factsJson = '';
  try { factsJson = JSON.stringify(f).toLowerCase(); } catch (_) {}
  const seenSent = new Set();
  const seenHead = new Set();
  const seenExt = new Set();
  const polMap = new Map();
  const extLabels = (f.us || []).filter((x) => x && x.ext && x.ext.p > 0 && x.label).map((x) => String(x.label));
  const extKeyOf = (sentence) => {
    if (!/(→|->)/.test(sentence) || !/정규장/.test(sentence)) return null;
    if (!/프리마켓|애프터마켓|시간외/.test(sentence)) return null;
    for (const lb of extLabels) { if (sentence.indexOf(lb) >= 0) return lb; }
    return null;
  };
  const rejectSentence = (sentence, isHeadline, trackExt, seenSet) => {
    if (rptHallucinationIssues(sentence, factsJson).length) return true;
    if (!isHeadline) {
      if (rptDirectionIssuesOfSentence(sentence, subjects).length) return true;
      const pols = rptPolarityClaims(sentence);
      for (const p of pols) {
        const prev = polMap.get(p.driver + ':' + p.dir);
        if (prev && prev !== p.pol) return true;
      }
      for (const p of pols) if (!polMap.has(p.driver + ':' + p.dir)) polMap.set(p.driver + ':' + p.dir, p.pol);
    }
    if (trackExt) {
      const ek = extKeyOf(sentence);
      if (ek) { if (seenExt.has(ek)) return true; seenExt.add(ek); }
    }
    const nk = rptSanNormKey(sentence);
    if (!nk) return true;
    if (seenSet.has(nk)) return true;
    seenSet.add(nk);
    return false;
  };
  const cleanPara = (para, seenSet) => {
    const txt = String(para == null ? '' : para).replace(/\r/g, '').trim();
    if (!txt) return '';
    const rawLines = txt.split('\n').map((x) => x.trim()).filter(Boolean);
    const out = [];   /* { line, heading } */
    for (let li = 0; li < rawLines.length; li++) {
      let line = rawLines[li];
      const isHeading = /^[▸▶►]/.test(line) || (!/^[•·]/.test(line) && li + 1 < rawLines.length && /^[•·]/.test(rawLines[li + 1]) && line.length <= 40 && !/[.!?]$/.test(line));
      line = rptSanTidyText(line);
      if (!line) continue;
      if (isHeading) {
        const hk = rptSanNormKey(line);
        if (!hk || seenHead.has(hk)) continue;          /* 반복 소제목은 첫 한 번만 */
        seenHead.add(hk);
        out.push({ line: line, heading: true });
        continue;
      }
      if (rptIsFragmentLine(line)) continue;
      const bullet = /^[•·]/.test(line);
      const body = line.replace(/^[•·]\s*/, '').trim();
      const isHeadline = bullet && /^\[[^\]]{1,24}\]/.test(body);
      const kept = [];
      for (const sent of rptSplitSentences(body)) {
        let s2 = sent.trim();
        if (!s2) continue;
        if (rejectSentence(s2, isHeadline, true, seenSet)) continue;
        kept.push(s2);
      }
      if (!kept.length) continue;
      out.push({ line: (bullet ? '• ' : '') + kept.join(' '), heading: false });
    }
    /* 소제목만 남고 뒤가 비었으면 소제목 제거 */
    while (out.length && out[out.length - 1].heading) out.pop();
    return out.map((x) => x.line).join('\n').trim();
  };
  /* 1) metrics — 같은 key 중복 제거 + 문자열 정리(이중 괄호 평탄화) */
  if (Array.isArray(rep.metrics)) {
    const mk = new Set();
    rep.metrics = rep.metrics.filter((m) => {
      if (!m || typeof m !== 'object') return false;
      if (m.key) { if (mk.has(m.key)) return false; mk.add(m.key); }
      ['label', 'basis', 'blong', 'sub', 'value', 'chgText', 'pctText'].forEach((k) => { if (typeof m[k] === 'string') m[k] = rptSanTidyText(m[k]).replace(/\n/g, ' ').trim(); });
      return true;
    });
  }
  /* 2) summary — 문장 중복·방향오류·환각 제거 (섹션과 별도 중복집합) */
  if (Array.isArray(rep.summary)) {
    const seenS = new Set();
    const out = [];
    for (const item of rep.summary) {
      const txt = rptSanTidyText(item);
      if (!txt) continue;
      const kept = [];
      for (const s of rptSplitSentences(txt)) {
        if (rejectSentence(s, false, false, seenS)) continue;
        kept.push(s);
      }
      const j = kept.join(' ').trim();
      if (!j) continue;
      if (out.some((x) => rptSanNormKey(x) === rptSanNormKey(j))) continue;
      out.push(j);
    }
    rep.summary = out.slice(0, 8);
  }
  /* 3) sections — 문단/불릿/소제목 정제 + 섹션 간 시간외 종목 중복 제거 */
  if (Array.isArray(rep.sections)) {
    for (const sec of rep.sections) {
      if (!sec || typeof sec !== 'object') continue;
      if (typeof sec.title === 'string') sec.title = rptSanTidyText(sec.title).replace(/\n/g, ' ');
      const paras = Array.isArray(sec.paras) ? sec.paras : [];
      const next = [];
      for (const p of paras) { const c = cleanPara(p, seenSent); if (c) next.push(c); }
      sec.paras = next.slice(0, 5);
    }
  }
  /* 4) strategy — 최대 2문장, 중복·방향·환각 제거 */
  if (typeof rep.strategy === 'string') {
    const st = rptSanTidyText(rep.strategy).replace(/\n/g, ' ');
    const kept = [];
    for (const s of rptSplitSentences(st)) {
      if (rejectSentence(s, false, false, seenSent)) continue;
      kept.push(s);
      if (kept.length >= 2) break;
    }
    rep.strategy = kept.join(' ').trim();
  }
  try { rptFixCloseTimesDeep(rep); } catch (_) {}
  return rep;
}
/* ══ v1.10.11 · 저장 리포트 정정(errata) — 12/23 KRX 종가 캐시 오염으로 장전 리포트가 SK하이닉스를
   NXT 애프터 최종가(1,187,000원 +0.42%)로 적었다 → 조회 시점에 KRX 정규장 종가(1,177,000원 -0.42%)로 교정한다.
   KV 원문은 그대로 두고 서빙 사본만 고친다(데이터 손실 0) · corrected[] 에 정정 내역을 남겨 화면에 '정정 안내' 배지. */
const RPT_ERRATA = [
  { date: '2026-12-24', types: ['pre'],
    note: 'SK하이닉스 1,187,000원 (+0.42%) → 1,177,000원 (-0.42%) · 12.23 KRX 정규장 종가 기준',
    subs: [['1,187,000원 (+0.42%)', '1,177,000원 (-0.42%)'], ['1,187,000', '1,177,000'], ['+0.42%', '-0.42%']],
    facts: [{ key: 'skhynix', from: 1187000, to: { v: 1177000, c: -5000, pc: -0.4230118443316444 } }],
    metrics: [{ key: 'skhynix', from: '1,187,000', to: '1,177,000', chgText: '-5,000', pctText: '-0.42%', pct: -0.4230118443316444, dir: 'down' }] },
  { date: '2026-12-23', types: ['pre'],
    note: '삼성전자 177,600원 (-4.31%) → 178,900원 (-3.61%) · SK하이닉스 1,175,000원 (-5.77%) → 1,182,000원 (-5.21%) · 12.22 KRX 정규장 종가 기준',
    subs: [['177,600원', '178,900원'], ['1,175,000원', '1,182,000원'], ['-4.31%', '-3.61%'], ['-5.77%', '-5.21%']],
    facts: [{ key: 'samsung', from: 177600, to: { v: 178900, c: -6700, pc: -3.609913793103448 } }, { key: 'skhynix', from: 1175000, to: { v: 1182000, c: -65000, pc: -5.212510024056936 } }],
    metrics: [{ key: 'samsung', from: '177,600', to: '178,900', chgText: '-6,700', pctText: '-3.61%', pct: -3.609913793103448, dir: 'down' },
              { key: 'skhynix', from: '1,175,000', to: '1,182,000', chgText: '-65,000', pctText: '-5.21%', pct: -5.212510024056936, dir: 'down' }] },
];
function rptErrata(rep) {
  if (!rep || !Array.isArray(RPT_ERRATA)) return rep;
  const hit = RPT_ERRATA.filter((e) => e.date === String(rep.date || '') && (e.types || []).indexOf(String(rep.type || '')) >= 0);
  if (!hit.length) return rep;
  let any = false;
  const fixStr = (s) => {
    let t = String(s);
    for (const e of hit) for (const p of (e.subs || [])) { if (p[0] && t.indexOf(p[0]) >= 0) { t = t.split(p[0]).join(p[1]); any = true; } }
    return t;
  };
  const walk = (o) => {
    if (Array.isArray(o)) { for (let i = 0; i < o.length; i++) { if (typeof o[i] === 'string') o[i] = fixStr(o[i]); else walk(o[i]); } return; }
    if (o && typeof o === 'object') { for (const k of Object.keys(o)) { if (typeof o[k] === 'string') o[k] = fixStr(o[k]); else walk(o[k]); } }
  };
  for (const e of hit) {
    for (const fx of (e.facts || [])) {
      const f = rep.facts && rep.facts[fx.key];
      if (f && num(f.v) === fx.from) { f.v = fx.to.v; f.c = fx.to.c; f.pc = fx.to.pc; f.dir = 'down'; any = true; }
    }
    for (const mx of (e.metrics || [])) {
      for (const m of (rep.metrics || [])) {
        if (!m || m.key !== mx.key) continue;
        if (String(m.value || '').indexOf(mx.from) >= 0 || num(String(m.value || '').replace(/[^0-9.-]/g, '')) === num(mx.from.replace(/,/g, ''))) {
          m.value = String(m.value || '').replace(mx.from, mx.to);
          m.chgText = mx.chgText; m.pctText = mx.pctText; m.pct = mx.pct; m.dir = mx.dir; any = true;
        }
      }
    }
  }
  walk(rep.summary); walk(rep.sections); walk(rep.strategy); walk(rep.preview); walk(rep.title); walk(rep.headlines);
  if (any) {
    rep.corrected = (Array.isArray(rep.corrected) ? rep.corrected : []).concat(hit.map((e) => ({ label: 'KRX 정규장 종가 정정', note: e.note })));
  }
  return rep;
}
/* v1.10.13 · 소라 P0-1 — 장중 스냅샷 리포트(저장분 포함)의 잘못된 마감 라벨 정정
   'KRX 정규장 종가' → 'HH:MM 현재가 (KRX 장중)' · '12.24 확정' → '12.24 잠정 (HH:MM 기준)' (facts.marketPhase === 'open' 일 때만) */
function rptFixPhaseLabels(rep) {
  if (!rep || typeof rep !== 'object') return rep;
  const f = rep.facts || {};
  const ph = String(f.marketPhase || rep.marketPhase || '');
  if (ph !== 'open') return rep;
  const m = String((f.flow && f.flow.at) || '').match(/(\d{1,2}:\d{2})/);
  const hm = m ? m[1] : '';
  const fixStr = (s) => {
    let t = String(s);
    if (t.indexOf('KRX 정규장 종가') >= 0) t = t.split('KRX 정규장 종가').join(hm ? hm + ' 현재가 (KRX 장중)' : 'KRX 장중 현재가');
    t = t.replace(/(\d{1,2}\.\d{1,2})([^\n]{0,8})확정(?!치)/g, (all, d, mid) => d + mid + '잠정' + (hm ? ' (' + hm + ' 기준)' : ''));
    /* 저장된 장중 리포트의 수급 문단 제목에도 '잠정'을 붙인다 — '투자자별 수급 (네이버 금융·한투 KIS · 13:30 KST 기준)' → '투자자별 수급 (잠정 · …)' */
    t = t.replace(/(^|[^\n])(투자자별 수급)\s*\(([^()]{0,80}기준)\)/g, (all, pre, head, inner) => (/잠정/.test(inner) ? all : pre + head + ' (잠정 · ' + inner + ')'));
    return t;
  };
  const walk = (o) => {
    if (Array.isArray(o)) { for (let i = 0; i < o.length; i++) { if (typeof o[i] === 'string') o[i] = fixStr(o[i]); else walk(o[i]); } return; }
    if (o && typeof o === 'object') { for (const k of Object.keys(o)) { if (typeof o[k] === 'string') o[k] = fixStr(o[k]); else walk(o[k]); } }
  };
  walk(rep.summary); walk(rep.sections); walk(rep.strategy); walk(rep.preview); walk(rep.title); walk(rep.headlines);
  return rep;
}
/* KV 에 이미 저장된 옛 리포트도 조회 시 가볍게 방어 — 복제본을 정제하고 공유문구를 새로 만든다 */
function rptServeReport(rep) {
  if (!rep || typeof rep !== 'object') return rep;
  let out;
  try { out = JSON.parse(JSON.stringify(rep)); } catch (_) { return rep; }
  try {
    if (typeof rptFixPrePrevLabel === 'function') rptFixPrePrevLabel(out);
    rptErrata(out);
    rptFixPhaseLabels(out);
    rptSanitizeAi(out, out.facts || {});
    out.shareText = rptShareText(out);
  } catch (_) {}
  return out;
}

/* AI 문단이 핵심 항목을 빠뜨렸으면 수집 수치로 만든 결정형 문단을 한 줄 덧붙인다 */
function rptEnsureSections(rep, f) {
  const textOf = (s) => (s.paras || []).join(' ');
  const flowS = (fl, nm) => fl ? `${nm} 수급(${String(fl.date).slice(4, 6)}/${String(fl.date).slice(6, 8)}): 외국인 ${rptSignedEok(fl.foreign)}, 기관 ${rptSignedEok(fl.institution)}, 개인 ${rptSignedEok(fl.personal)}.` : '';
  const tvS = rptTurnoverStr(f.turnover) ? `거래대금(${f.turnover.label}): ${rptTurnoverStr(f.turnover)}.` : '';
  const futS = f.fut ? `${f.fut.label} ${rptNum(f.fut.v, 2)} (${rptPct(f.fut.pc, 2)}).` : '';
  const usFutS = (f.usFut || []).length ? `미국 지수 선물추종 (CFD) · 인베스팅닷컴 기준${f.usFut[0].tLabel ? ' · ' + f.usFut[0].tLabel : ''}): ${f.usFut.map((x) => `${x.label} ${rptNum(x.v, 2)} (${rptPct(x.pc, 2)})`).join(' · ')}.` : '';
  const extS = (f.us || []).filter((x) => x.ext && x.ext.p > 0).map((x) => `${x.label} 정규장 ${rptNum(x.v, 2)} (${rptPct(x.pc, 2)}) → ${x.ext.type === 'pre' ? '프리마켓' : '애프터마켓'} ${rptNum(x.ext.p, 2)} (${rptPct(x.ext.pc, 2)})${x.ext.basis ? ` (${x.ext.blong || x.ext.basis}${x.ext.tLabel ? ' ' + x.ext.tLabel : ''})` : ''}`).join(' · ');
  const dramS = (f.dram || []).length ? `DRAMeXchange 현물가: ${f.dram.map((d) => `${d.name} 평균 $${rptNum(d.avg, 3)}${rptDramChgStr(d)} (${rptDramDateShort(d.date)})`).join(', ')}.` : '';
  const btcS = f.btc ? `비트코인 ${rptNum(f.btc.krw, 0)}원 (${rptPct(f.btc.pc, 2)})${f.btc.kimchi != null ? `, 김치프리미엄 ${rptPct(f.btc.kimchi, 2)}` : ''}.` : '';
  const evS = (f.events || []).length ? `오늘 일정: ${f.events.slice(0, 4).map((e) => `${e.time} ${e.country} ${e.event}${e.forecast ? ' (예상 ' + e.forecast + ')' : ''}${e.actual ? ' (실제 ' + e.actual + ')' : ''}`).join(' · ')}.` : '';
  const s0 = rep.sections[0], s1 = rep.sections[1], s2 = rep.sections[2], s3 = rep.sections[3];
  if (s0 && !/외국인|기관|개인/.test(textOf(s0))) { const add = [flowS(f.flow.kospi, '코스피'), flowS(f.flow.kosdaq, '코스닥'), flowS(f.flow.futures, '선물')].filter(Boolean); if (add.length) s0.paras.push(add.join(' ')); }
  if (s0 && f.flow.futures && !/선물[^\n]{0,30}(외국인|기관|개인)/.test(textOf(s0)) && !/(외국인|기관|개인)[^\n]{0,30}선물/.test(textOf(s0))) { const ff = flowS(f.flow.futures, '선물'); if (ff) s0.paras.push(ff); }
  if (s0 && tvS && !/거래대금/.test(textOf(s0))) {
    /* 4문단 상한에 잘리지 않게: 자리가 있으면 새 문단, 꽉 찼으면 마지막 문단 끝에 붙인다 */
    if (s0.paras.length < 4) s0.paras.push(tvS);
    else s0.paras[s0.paras.length - 1] = String(s0.paras[s0.paras.length - 1] || '').trim() + '\n' + tvS;
  }
  if (s0 && !/선물/.test(textOf(s0)) && futS) s0.paras.push(futS);
  if (s0 && f.fut && f.fut.night && !/야간/.test(textOf(s0)) && futS) s0.paras.push(futS);
  if (s0 && usFutS && !/나스닥100|S&P500|미국 지수 선물추종 (CFD)|CFD|미국 선물|미 선물/.test(textOf(s0))) s0.paras.push(usFutS);
  if (s1 && !/DRAM|DDR|현물가/i.test(textOf(s1)) && dramS) s1.paras.push(dramS);
  if (s1 && extS && !/시간외|애프터|프리마켓/.test(textOf(s1))) s1.paras.push(`시간외 흐름: ${extS}.`);
  if (s2 && !/비트코인|BTC|김치/.test(textOf(s2)) && btcS) s2.paras.push(btcS);
  if (s3 && !/일정|발표|GDP|CPI|FOMC/.test(textOf(s3)) && evS) s3.paras.push(evS);
  if (s3 && (f.headlines || []).length && !/헤드라인|보도|뉴스/.test(textOf(s3))) {
    const hs = f.headlines.slice(0, 4).map((h) => `${h.title}${h.desc ? ' — ' + h.desc : ''}`).join(' / ');
    s3.paras.push('주요 헤드라인: ' + hs.slice(0, 420));
  }
  rep.sections.forEach((s) => { s.paras = s.paras.slice(0, 4); });
  return rep;
}
async function rptAiGenerate(env, facts, metrics) {
  if (!env.AI) throw new Error('AI binding 없음');
  const dataForAi = {
    date: facts.date, dateLabel: facts.dateLabel, type: facts.typeLabel, asOf: facts.asOf, marketPhase: facts.marketPhase,
    시장상태: (facts.marketPhase === 'pre' || (facts.kospi && /PREOPEN/.test(facts.kospi.status))) ? '국내 정규장 개장 전 — 국내 지수·종목 수치는 전일 종가' : (facts.marketPhase === 'open' ? '국내 정규장 진행 중(장중) — 국내 지수·종목 수치는 현재가' : (facts.marketPhase === 'closed' ? '국내 정규장 마감' : '휴장')),
    기준_규칙: '모든 수치 옆에 (기준 기준시각)을 괄호로 붙여 쓴다. 예: "나스닥 (전일 정규장 종가 12.19)". 미 정규장 종가 날짜는 미국 거래일로만 적고 06:00 KST 를 붙이지 않는다(코스피·코스닥에는 06:00 KST 금지). 전일 종가를 현재가처럼 쓰지 않는다. 장중(시장상태=장중)에는 수급을 "잠정 (HH:MM 기준)"으로, 국내 주가는 "HH:MM 현재가 (KRX 장중)"으로 쓰고 "확정"·"KRX 정규장 종가" 같은 마감 표현을 쓰지 않는다.',
    us: facts.us.map((x) => {
      const o = { 종목: x.label, 값: rptNum(x.v, x.dp), 등락: rptNum(x.c, x.dp), 등락률: rptPct(x.pc, 2), 기준: x.blong || x.basis || '', 기준시각: x.tLabel || '' };
      if (x.ext && x.ext.p > 0) {
        o.시간외 = { 구분: x.ext.type === 'pre' ? '프리마켓' : '애프터마켓', 가격: '$' + rptNum(x.ext.p, 2), 등락: rptNum(x.ext.c, 2), 등락률: rptPct(x.ext.pc, 2), 기준: x.ext.blong || x.ext.basis || '', 기준시각: x.ext.tLabel || '' };
      }
      return o;
    }),
    미국_지수_CFD: (facts.usFut || []).map((x) => ({ 종목: x.label, 값: rptNum(x.v, 2), 등락: rptNum(x.c, 2), 등락률: rptPct(x.pc, 2), 기준: x.blong || x.basis || '선물추종 (CFD)', 기준시각: x.tLabel || '', 출처: x.src === 'investing' ? '인베스팅닷컴 CFD (CME 실물 선물 아님)' : '야후 CME 선물' })),
    kr: {
      코스피: facts.kospi ? { 값: rptNum(facts.kospi.v, 2), 등락률: rptPct(facts.kospi.pc, 2), 상태: /PREOPEN/i.test(facts.kospi.status) ? '개장 전(전일 종가)' : facts.kospi.status, 기준: facts.kospi.blong || facts.kospi.basis || '', 기준시각: facts.kospi.tLabel || '' } : null,
      코스닥: facts.kosdaq ? { 값: rptNum(facts.kosdaq.v, 2), 등락률: rptPct(facts.kosdaq.pc, 2), 상태: /PREOPEN/i.test(facts.kosdaq.status) ? '개장 전(전일 종가)' : facts.kosdaq.status, 기준: facts.kosdaq.blong || facts.kosdaq.basis || '', 기준시각: facts.kosdaq.tLabel || '' } : null,
      코스피200선물: facts.fut ? { 이름: facts.fut.label, 야간여부: facts.fut.night ? '야간선물' : '정규선물', 값: rptNum(facts.fut.v, 2), 등락: rptNum(facts.fut.c, 2), 등락률: rptPct(facts.fut.pc, 2), 기준: facts.fut.blong || facts.fut.basis || '', 기준시각: facts.fut.tLabel || '' } : null,
      코스피200_전일정규선물: (facts.futDay && facts.marketPhase === 'pre') ? { 값: rptNum(facts.futDay.v, 2), 등락률: rptPct(facts.futDay.pc, 2) } : null,
      코스피200_주간선물_현재: (facts.futDay && facts.marketPhase !== 'pre') ? { 값: rptNum(facts.futDay.v, 2), 등락률: rptPct(facts.futDay.pc, 2) } : null,
      삼성전자: facts.samsung ? { 값: rptNum(facts.samsung.v, 0) + '원', 등락률: rptPct(facts.samsung.pc, 2), 상태: /PREOPEN/i.test(facts.samsung.status) ? '개장 전(전일 종가)' : facts.samsung.status, 기준: facts.samsung.blong || facts.samsung.basis || '', 기준시각: facts.samsung.tLabel || '' } : null,
      SK하이닉스: facts.skhynix ? { 값: rptNum(facts.skhynix.v, 0) + '원', 등락률: rptPct(facts.skhynix.pc, 2), 상태: /PREOPEN/i.test(facts.skhynix.status) ? '개장 전(전일 종가)' : facts.skhynix.status, 기준: facts.skhynix.blong || facts.skhynix.basis || '', 기준시각: facts.skhynix.tLabel || '' } : null,
    },
    수급_억원: {
      출처: facts.flow.src || '', 기준시각: facts.flow.at || '',
      코스피: facts.flow.kospi ? { 기준일: facts.flow.kospi.date, 외국인: rptSignedEok(facts.flow.kospi.foreign), 기관: rptSignedEok(facts.flow.kospi.institution), 개인: rptSignedEok(facts.flow.kospi.personal) } : null,
      코스닥: facts.flow.kosdaq ? { 기준일: facts.flow.kosdaq.date, 외국인: rptSignedEok(facts.flow.kosdaq.foreign), 기관: rptSignedEok(facts.flow.kosdaq.institution), 개인: rptSignedEok(facts.flow.kosdaq.personal) } : null,
      선물: facts.flow.futures ? { 기준일: facts.flow.futures.date, 외국인: rptSignedEok(facts.flow.futures.foreign), 기관: rptSignedEok(facts.flow.futures.institution), 개인: rptSignedEok(facts.flow.futures.personal) } : null,
      합계_안내: '개인·외국인·기관 3주체만 합산하며 기타법인·세계인 등 기타 주체는 포함하지 않는다(합계가 코스피·코스닥 총계와 다를 수 있음)',
    },
    NXT_프리마켓: facts.nxtPre ? {
      안내: 'NXT(넥스트레이드) 프리마켓 현재가 — KRX 전일 종가와 별개다',
      삼성전자: facts.nxtPre.samsung ? { 값: rptNum(facts.nxtPre.samsung.p, 0) + '원', 등락률: rptPct(facts.nxtPre.samsung.pc, 2), 기준: 'NXT 프리마켓', 기준시각: rptKstLabel(facts.nxtPre.samsung.t, Date.now()) } : null,
      SK하이닉스: facts.nxtPre.skhynix ? { 값: rptNum(facts.nxtPre.skhynix.p, 0) + '원', 등락률: rptPct(facts.nxtPre.skhynix.pc, 2), 기준: 'NXT 프리마켓', 기준시각: rptKstLabel(facts.nxtPre.skhynix.t, Date.now()) } : null,
    } : null,
    거래대금_KRX_NXT_통합: facts.turnover ? {
      기준: facts.turnover.label, 기준일: facts.turnover.date, 한줄: rptTurnoverStr(facts.turnover),
      코스피: facts.turnover.kospi ? { KRX: rptJo(facts.turnover.kospi.krx) || '—', NXT: rptJo(facts.turnover.kospi.nxt) || '—', 통합: rptJo(facts.turnover.kospi.total) || '—' } : null,
      코스닥: facts.turnover.kosdaq ? { KRX: rptJo(facts.turnover.kosdaq.krx) || '—', NXT: rptJo(facts.turnover.kosdaq.nxt) || '—', 통합: rptJo(facts.turnover.kosdaq.total) || '—' } : null,
      NXT_전체: rptJo(facts.turnover.nxtTotal) || null,
      통합_전체: rptJo(facts.turnover.total) || null,
    } : null,
    환율_원달러: facts.fx ? { 값: rptNum(facts.fx.v, 2) + '원', 등락: rptNum(facts.fx.c, 2), 등락률: rptPct(facts.fx.pc, 2), 기준: facts.fx.blong || facts.fx.basis || '', 기준시각: facts.fx.tLabel || '' } : null,
    미10년물: facts.us10y ? { 값: rptNum(facts.us10y.v, 3) + '%', 등락: (facts.us10y.c > 0 ? '+' : '') + rptNum(facts.us10y.c, 3), 기준: facts.us10y.blong || facts.us10y.basis || '', 기준시각: facts.us10y.tLabel || '' } : null,
    WTI: facts.wti ? { 값: '$' + rptNum(facts.wti.v, 2), 등락률: rptPct(facts.wti.pc, 2), 기준: facts.wti.blong || facts.wti.basis || '', 기준시각: facts.wti.tLabel || '' } : null,
    달러인덱스: facts.dxy ? { 값: rptNum(facts.dxy.v, 3), 기준: facts.dxy.blong || facts.dxy.basis || '', 기준시각: facts.dxy.tLabel || '' } : null,
    비트코인: facts.btc ? { 원화: rptNum(facts.btc.krw, 0) + '원', 등락률: rptPct(facts.btc.pc, 2), 달러: facts.btc.usd ? '$' + rptNum(facts.btc.usd, 0) : null, 김치프리미엄: facts.btc.kimchi != null ? rptPct(facts.btc.kimchi, 2) : null, 기준: facts.btc.blong || facts.btc.basis || '', 기준시각: facts.btc.tLabel || '' } : null,
    DRAM현물가: (facts.dram || []).map((d) => ({ 품목: d.name, 평균가: '$' + rptNum(d.avg, 3), 등락: rptNum(d.chg, 3), 기준일: d.date })),
    오늘_일정: (facts.events || []).map((e) => ({ 시각: e.time, 국가: e.country, 중요도: e.importance, 지표: e.event, 이전: e.previous, 예상: e.forecast, 실제: e.actual })),
    내일_일정: (facts.nextEvents || []).map((e) => ({ 시각: e.time, 국가: e.country, 중요도: e.importance, 지표: e.event, 이전: e.previous, 예상: e.forecast })),
    헤드라인: (facts.headlines || []).map((h) => ({ 언론사: h.src, 제목: h.title, 요약: h.desc || '' })),
  };
  const dataStr = JSON.stringify(dataForAi);
  if (!dataStr || dataStr === '{}') throw new Error('DATA 없음');
  const messages = [
    { role: 'system', content: rptSystemPrompt(facts.type) },
    { role: 'user', content: 'DATA(JSON):\n' + dataStr.slice(0, 20000) + '\n\n위 DATA 만으로 JSON 리포트를 작성하라. 숫자는 DATA 표기 그대로만 인용한다.' },
  ];
  /* v4.8.5 · 리포트는 모델 2개만 시도한다 — 무료 뉴런 하루 10,000 안에서 8타임을 돌리려면
     실패 재시도 비용을 줄여야 한다. 한국어·JSON 안정성이 확인된 scout → mistral-small 순서. */
  const models = ['@cf/meta/llama-4-scout-17b-16e-instruct', '@cf/mistralai/mistral-small-3.1-24b-instruct'];
  const errs = [];
  for (const model of models) {
    let text = '';
    try {
      const r = await env.AI.run(model, { messages, max_tokens: 2800, temperature: 0.25 });
      text = aiText(r);
    } catch (e) {
      const msg = String((e && e.message) || e);
      errs.push(model.split('/').pop() + ':' + msg.slice(0, 70));
      if (/4006|neurons|allocation/i.test(msg)) break;   // 무료 뉴런 소진 — 다른 모델도 동일
      continue;
    }
    const j = rptParseJson(text);
    if (!j) { errs.push(model.split('/').pop() + ':json(' + text.length + ',' + text.slice(-50).replace(/\s+/g, ' ') + ')'); continue; }
    const summary = (Array.isArray(j.summary) ? j.summary : []).map((s) => String(s || '').replace(/[ \t]+/g, ' ').replace(/ *\n */g, ' ').trim()).filter(Boolean).slice(0, 8);
    const secsIn = Array.isArray(j.sections) ? j.sections : [];
    if (summary.length < 5 || secsIn.length < 4) { errs.push(model.split('/').pop() + ':shape'); continue; }
    const secDefs = rptSecs(facts.type);
    const cleanPara = (x) => String(x || '').replace(/\r/g, '').replace(/[ \t]+/g, ' ').replace(/ *\n */g, '\n').replace(/\n{2,}/g, '\n').trim();
    const sections = secDefs.map((def, i) => {
      const s = secsIn[i] || {};
      let paras = s.paras != null ? s.paras : s.paragraphs;
      if (typeof paras === 'string') paras = [paras];
      if (!Array.isArray(paras)) paras = [];
      paras = paras.map(cleanPara).filter(Boolean).slice(0, 4);
      return { no: i + 1, icon: def[1], title: (i + 1) + '. ' + def[0], paras };
    }).filter((s) => s.paras.length > 0);
    if (sections.length < 4) { errs.push(model.split('/').pop() + ':sections'); continue; }
    /* v4.8.4 · 품질 게이트 — 섹션마다 문단 2개+ · 150자+ 이어야 '알찬 리포트'로 인정(토막 리포트는 다음 모델/결정형) */
    const secLens = sections.map((x) => (x.paras || []).join(' ').length);
    if (sections.some((x) => (x.paras || []).length < 2) || secLens.some((n) => n < 150) || secLens.reduce((a, b) => a + b, 0) < 900) {
      errs.push(model.split('/').pop() + ':thin ' + secLens.join('/')); continue;
    }
    const cand = { summary, sections, strategy: String(j.strategy || '').replace(/\s+/g, ' ').trim().slice(0, 200) };
    const bad = rptNumberAudit(cand, facts, dataStr);
    if (bad.length) { errs.push(model.split('/').pop() + ':numbers ' + bad.slice(0, 6).join(',')); continue; }
    /* v1.10.10 · 방향 불일치·근거 없는 추측·자기모순이 하나라도 있으면 이 모델 출력은 폐기(다음 모델 → 결정형 폴백) */
    const badDir = rptDirectionAudit(cand, facts);
    if (badDir.length) { errs.push(model.split('/').pop() + ':direction ' + badDir.slice(0, 4).join(' / ')); continue; }
    rptEnsureSections(cand, facts);
    rptSanitizeAi(cand, facts);
    return { ok: true, model, summary, sections: cand.sections, strategy: cand.strategy, attempts: errs };
  }
  throw new Error('AI 리포트 실패 — ' + errs.join(' | ').slice(0, 320));
}

/* ── 결정형 리포트 (AI 실패·검증 탈락 시에도 반환 — v4.8.5 국장·미장 8타임 문구 분기) ── */
function rptDeterministic(f, metrics) {
  const u = {}; (f.us || []).forEach((x) => { u[x.key] = x; });
  /* v4.12.22 · 기준(basis) 문구 — 예: '전일 정규장 종가 12/19 06:00 KST' · '프리마켓 12/21 22:15 KST' */
  const bm = {}; (metrics || []).forEach((m) => { if (m && m.key) bm[m.key] = m; });
  const bt = (m) => { if (!m) return ''; const b = m.blong || m.basis || ''; if (!b) return ''; return b + (m.tLabel ? ' ' + m.tLabel : ''); };
  const tagOf = (k) => bt(bm[k]);
  const withT = (s, t) => (s ? (t ? `${s} (${t})` : s) : s);
  const lineUs = (sym) => { const x = u[sym]; return x ? `${x.label} ${rptNum(x.v, x.dp)} (${rptPct(x.pc, 2)})` : null; };
  const extLine = (sym) => {
    const x = u[sym];
    if (!x || !x.ext || !(x.ext.p > 0)) return null;
    return `${x.label} 정규장 ${rptNum(x.v, x.dp)} (${rptPct(x.pc, 2)}) → ${x.ext.type === 'pre' ? '프리마켓' : '애프터마켓'} ${rptNum(x.ext.p, x.dp)} (${rptPct(x.ext.pc, 2)})`;
  };
  const futSym = (sym) => { const x = (f.usFut || []).find((y) => y.key === sym); return x ? `${x.label} ${rptNum(x.v, 2)} (${rptPct(x.pc, 2)})` : null; };
  const kLabel = f.kospi ? `코스피 ${rptNum(f.kospi.v, 2)} (${rptPct(f.kospi.pc, 2)})` : null;
  const qLabel = f.kosdaq ? `코스닥 ${rptNum(f.kosdaq.v, 2)} (${rptPct(f.kosdaq.pc, 2)})` : null;
  const futLine = f.fut ? `${f.fut.label} ${rptNum(f.fut.v, 2)} (${rptPct(f.fut.pc, 2)})` : null;
  const flowLine = (fl, nm) => {
    if (!fl) return null;
    return `${nm} 외국인 ${rptSignedEok(fl.foreign)} · 기관 ${rptSignedEok(fl.institution)} · 개인 ${rptSignedEok(fl.personal)}`;
  };
  const usType = f.market === 'us';
  const intraday = (f.type === 'noon' || f.type === 'pm' || f.type === 'urgent');
  const bigTech = ['NVDA', 'MU', 'TSLA', 'AAPL', 'MSFT', 'AMZN', 'META', 'GOOGL', 'AMD', 'TSM'].map((s) => lineUs(s)).filter(Boolean);
  const extAll = ['MU', 'NVDA', 'TSLA', 'TSM', 'AAPL', 'AMD'].map(extLine).filter(Boolean);
  const flK = flowLine(f.flow.kospi, '코스피');
  const flQ = flowLine(f.flow.kosdaq, '코스닥');
  const flF = flowLine(f.flow.futures, '선물');
  /* v1.9.34 · 수급 출처·기준시각 표기 — 홈 수급 카드와 같은 원천(네이버 · 한투 KIS)·같은 스냅샷 시각 */
  const flowTag = (f.flow && f.flow.at) ? ` (${f.flow.src || '네이버 금융'} · ${f.flow.at} 기준)` : '';
  const usFutHead = [futSym('NQ=F'), futSym('ES=F')].filter(Boolean);
  const usHead = ['.DJI', '.SPX', '.IXIC', '.SOX'].map((s) => { const x = u[s]; return x ? `${x.label} ${rptPct(x.pc, 2)}` : null; }).filter(Boolean);
  /* v4.12.22b · 일정은 상대 날짜(오늘·내일) 대신 실제 날짜 12.22 06:00 형식 — 공유 카드가 며칠 뒤 돌아다녀도 안 헷갈리게 */
  const evFmt = (e) => `${e.date ? String(e.date).slice(5).replace('-', '.') + ' ' : ''}${e.time} ${e.country ? e.country + ' ' : ''}${e.event}${e.forecast ? ' (예상 ' + e.forecast + (e.previous ? ', 이전 ' + e.previous : '') + ')' : ''}${e.actual ? ' 실제 ' + e.actual : ''}`;

  /* 기준 문구 모음 */
  const usIdxTag = tagOf('ixic') || tagOf('spx') || tagOf('dji') || tagOf('sox');
  const extTag = tagOf('nvda_ext') || tagOf('mu_ext') || tagOf('tsla_ext') || ((f.us || []).map((x) => (x.ext && x.ext.p > 0 ? bt(x.ext) : '')).filter(Boolean)[0] || '');
  const cfdTag = (bm.nqf && bm.nqf.tLabel) ? (((bm.nqf.blong || bm.nqf.basis || '') + ' ' + bm.nqf.tLabel).trim()) : ((bm.esf && bm.esf.tLabel) ? (((bm.esf.blong || bm.esf.basis || '') + ' ' + bm.esf.tLabel).trim()) : '');
  const semiTag = tagOf('nvda') || tagOf('mu');
  const krTag = tagOf('kospi') || tagOf('kosdaq');
  const futTag = bt(f.fut);
  const krPart = () => {
    const out = [];
    if (kLabel) out.push(withT(kLabel, krTag));
    if (qLabel) out.push(withT(qLabel, tagOf('kosdaq') || krTag));
    /* v1.10.12 · futTag('야간선물 마감 06:00 KST')에 이미 '야간'이 있어 '(야간) (야간선물 마감…)' 이중 괄호가 됐다 → 별도 '(야간)' 접미 제거 */
    if (futLine) out.push(withT(futLine, futTag));
    return out;
  };

  /* summary 8개 — 미장 타임은 미 지수·빅테크·금리 우선 */
  const summary = [];
  if (usType) {
    if (usHead.length) summary.push(withT('미 증시', usIdxTag) + `: ${usHead.join(' · ')}`);
    if (usFutHead.length) summary.push(withT('미국 지수 선물추종 (CFD)', cfdTag) + `: ${usFutHead.join(' · ')}`);
    if (bigTech.length) summary.push(withT('빅테크·반도체', semiTag) + `: ${bigTech.slice(0, 5).join(' · ')}`);
    if (extAll.length) summary.push(withT('시간외', extTag) + `: ${extAll.slice(0, 3).join(' · ')}`);
    /* v4.12.88 · 기준일 혼재 해소 — 세 지표의 기준일(tLabel)이 다를 수 있어(예: 미 10년물 12.24 · 원/달러 12.25)
       한 괄호로 묶지 않고 지표마다 자기 기준을 붙인다. */
    const macro = [
      f.us10y ? withT(`미 10년물 ${rptNum(f.us10y.v, 3)}%`, bt(f.us10y)) : null,
      f.dxy ? withT(`달러인덱스 ${rptNum(f.dxy.v, 3)}`, bt(f.dxy)) : null,
      f.fx ? withT(`원/달러 ${rptNum(f.fx.v, 2)}원 (${rptPct(f.fx.pc, 2)})`, bt(f.fx)) : null,
    ].filter(Boolean);
    if (macro.length) summary.push(macro.join(' · '));
    if (u['.SOX']) summary.push(withT(`필라델피아 반도체 ${rptNum(u['.SOX'].v, 2)} (${rptPct(u['.SOX'].pc, 2)})`, tagOf('sox')));
    const kp = krPart();
    if (kp.length) summary.push(kp.join(' · '));
    if (f.wti) summary.push(withT(`WTI $${rptNum(f.wti.v, 2)} (${rptPct(f.wti.pc, 2)})`, bt(f.wti)));
    if (f.btc) summary.push(withT(`비트코인 ${rptNum(f.btc.krw, 0)}원 (${rptPct(f.btc.pc, 2)})${f.btc.kimchi != null ? ` · 김치프리미엄 ${rptPct(f.btc.kimchi, 2)}` : ''}`, bt(f.btc)));
    const evLine = (f.events || []).slice(0, 2).map(evFmt).join(' · ');
    if (evLine) summary.push(`오늘 일정: ${evLine}`);
  } else {
    if (usHead.length) summary.push(withT('간밤 미 증시', usIdxTag) + `: ${usHead.join(' · ')}`);
    if (usFutHead.length) summary.push(withT('미국 지수 선물추종 (CFD)', cfdTag) + `: ${usFutHead.join(' · ')}`);
    const kp = krPart();
    if (kp.length) summary.push(kp.join(' · '));
    if (flK) summary.push(flK);
    const semi = [lineUs('NVDA'), extLine('MU') || lineUs('MU'), f.samsung ? `삼성전자 ${rptNum(f.samsung.v, 0)}원 (${rptPct(f.samsung.pc, 2)})` : null, f.skhynix ? `SK하이닉스 ${rptNum(f.skhynix.v, 0)}원 (${rptPct(f.skhynix.pc, 2)})` : null].filter(Boolean);
    if (semi.length) summary.push(withT('반도체', semiTag) + `: ${semi.join(' · ')}`);
    /* v4.12.88 · 지표마다 자기 기준일을 괄호로 — 기준일 혼재(12.24 vs 12.25) 해소 */
    const fxRate = [
      f.fx ? withT(`원/달러 ${rptNum(f.fx.v, 2)}원 (${rptPct(f.fx.pc, 2)})`, bt(f.fx)) : null,
      f.us10y ? withT(`미 10년물 ${rptNum(f.us10y.v, 3)}%`, bt(f.us10y)) : null,
    ].filter(Boolean);
    if (fxRate.length) summary.push(fxRate.join(' · '));
    if (f.wti) summary.push(withT(`WTI $${rptNum(f.wti.v, 2)} (${rptPct(f.wti.pc, 2)})`, bt(f.wti)));
    if (f.dxy) summary.push(withT(`달러인덱스 ${rptNum(f.dxy.v, 3)}`, bt(f.dxy)));
    if (f.btc) summary.push(withT(`비트코인 ${rptNum(f.btc.krw, 0)}원 (${rptPct(f.btc.pc, 2)})${f.btc.kimchi != null ? ` · 김치프리미엄 ${rptPct(f.btc.kimchi, 2)}` : ''}`, bt(f.btc)));
    const dramLine = (f.dram || []).map((d) => `${d.name} $${rptNum(d.avg, 3)}${rptDramChgStr(d)}`).join(' · ');
    if (dramLine) summary.push(`DRAMeXchange 현물가: ${dramLine}`);
  }

  /* 1. 시장 한눈에 보기 — v4.8.6 줄글 대신 제목 + 불릿 줄바꿈 */
  const bullet = (head, items) => (items && items.length ? head + '\n' + items.map((x) => '• ' + x).join('\n') : '');
  /* v1.9.25 · 거래대금(KRX·NXT·통합) 불릿 — 국내 리포트에만 */
  const tvStr = rptTurnoverStr(f.turnover);
  const tvBullet = (!usType && tvStr && f.turnover) ? bullet('거래대금', [tvStr]) + (f.turnover.label ? '\n' + f.turnover.label : '') : '';
  const s1 = [];
  const usIdxItems = ['.DJI', '.SPX', '.IXIC', '.SOX'].map((s) => lineUs(s)).filter(Boolean);
  const usIdxShort = ['.DJI', '.SPX', '.IXIC'].map((s) => lineUs(s)).filter(Boolean);
  const futSuffix = futTag ? ` (${futTag} 기준)` : '';
  if (usType) {
    if (usIdxItems.length) {
      const ub = (bm.ixic && bm.ixic.basis) || '';
      const tense = (ub === '정규장 현재가') ? '정규장 장중입니다'
        : (ub === '정규장 마감' ? '정규장을 마감했습니다'
        : (ub === '전일 종가' ? '전일 정규장에서 마감했습니다'
        : (f.type === 'usclose' ? '마감했습니다' : (f.type === 'uspre' ? '전일 정규장에서 마감했습니다' : '장중입니다'))));
      s1.push(bullet(withT('미국 증시', usIdxTag), usIdxItems) + `\n미국 증시는 위 지수로 ${tense}. 필라델피아 반도체지수와 나스닥의 방향이 국내 반도체 대형주 심리에 그대로 이어지는 구간입니다.`);
    }
    if (usFutHead.length) s1.push(bullet(withT('미국 지수 선물추종 (CFD) · 인베스팅닷컴 기준', cfdTag), usFutHead) + '\n현물 지수와 선물추종 (CFD) 방향이 엇갈리는지가 다음 타임의 첫 단서입니다.');
    if (futLine) s1.push(`${f.fut.label}은 ${rptNum(f.fut.v, 2)} (${rptPct(f.fut.pc, 2)})입니다${futSuffix}.${f.futDay ? ` 전일 정규장 선물 종가는 ${rptNum(f.futDay.v, 2)} (${rptPct(f.futDay.pc, 2)})입니다.` : ''}`);
    if (kLabel || qLabel) s1.push(bullet(withT('한국 증시', krTag), [kLabel, qLabel].filter(Boolean)) + '\n미장 흐름이 다음 국장 출발에 어떻게 반영될지가 관건입니다.');
  } else if (intraday) {
    if (kLabel || qLabel) {
      let p = bullet(withT('지금 국내 증시', krTag), [kLabel, qLabel].filter(Boolean));
      if (futLine) p += `\n${f.fut.label}은 ${rptNum(f.fut.v, 2)} (${rptPct(f.fut.pc, 2)})입니다${futSuffix}.`;
      s1.push(p);
    } else if (futLine) s1.push(`${f.fut.label}은 ${rptNum(f.fut.v, 2)} (${rptPct(f.fut.pc, 2)})입니다${futSuffix}.`);
    /* v1.10.13 · 장중 수급은 잠정치 — 라벨을 '잠정'으로 통일(소라 P0-1) */
    if (flK || flQ || flF) s1.push(bullet((intraday ? '투자자별 수급 (잠정)' : '투자자별 수급') + flowTag, [flK, flQ, flF].filter(Boolean)) + (tvBullet ? '\n' + tvBullet : ''));
    if (usIdxItems.length) s1.push(bullet(withT('간밤 미 증시', usIdxTag), usIdxItems) + '\n간밤 미 증시는 위 수치로 마감했습니다.');
    if (usFutHead.length) s1.push(bullet(withT('미국 지수 선물추종 (CFD) · 인베스팅닷컴 기준', cfdTag), usFutHead) + '\n현재 미국 지수 선물추종 (CFD)는 위 수치로 거래 중입니다.');
  } else if (f.type === 'pre') {
    if (usIdxItems.length) s1.push(bullet(withT('간밤 뉴욕 증시', usIdxTag), usIdxItems) + '\n간밤 뉴욕 증시는 위 흐름으로 마감했습니다. 필라델피아 반도체지수가 이끄는 위험선호 흐름이 국내 반도체 대형주에 우호적인 출발 배경이 됩니다.');
    if (usFutHead.length) s1.push(bullet(withT('미국 지수 선물추종 (CFD) · 인베스팅닷컴 기준', cfdTag), usFutHead) + '\n간밤 현물 지수 강세와 선물추종 (CFD) 방향이 엇갈리는지 여부가 오늘 아침 국내 장의 출발 강도를 가늠할 첫 단서입니다.');
    if (futLine) s1.push(`${f.fut.label}은 ${rptNum(f.fut.v, 2)} (${rptPct(f.fut.pc, 2)})에 거래를 마쳤습니다${futSuffix}.${f.futDay ? ` 전일 정규장 선물 종가는 ${rptNum(f.futDay.v, 2)} (${rptPct(f.futDay.pc, 2)})입니다.` : ''}${f.kospi ? ` 코스피는 ${rptNum(f.kospi.v, 2)} (${rptPct(f.kospi.pc, 2)})입니다.` : ''}`);
    if (flK || flQ || flF) s1.push(bullet('전일 투자자별 수급' + flowTag, [flK, flQ, flF].filter(Boolean)) + (tvBullet ? '\n' + tvBullet : ''));
  } else {
    if (kLabel || qLabel) s1.push(bullet(withT('오늘 국내 증시 마감', krTag), [kLabel, qLabel].filter(Boolean)));
    if (flK || flQ || flF) s1.push(bullet('투자자별 수급' + flowTag, [flK, flQ, flF].filter(Boolean)) + (tvBullet ? '\n' + tvBullet : ''));
    const p3 = [];
    if (futLine) p3.push(`${f.fut.label}은 ${rptNum(f.fut.v, 2)} (${rptPct(f.fut.pc, 2)})에 마감했습니다${futSuffix}.`);
    if (usIdxShort.length) p3.push(bullet(withT('전일 미 증시', usIdxTag), usIdxShort));
    if (p3.length) s1.push(p3.join('\n'));
    if (usFutHead.length) s1.push(bullet(withT('미국 지수 선물추종 (CFD) · 인베스팅닷컴 기준', cfdTag), usFutHead) + '\n현재 시각 미국 지수 선물추종 (CFD)는 위 수치로 거래 중입니다.');
  }
  if (!s1.length) s1.push('오늘 시장 데이터를 일부만 불러왔습니다. 차트에서 최신 수치를 확인해 주세요.');

  /* 2. 반도체·섹터 / 빅테크 */
  const s2 = [];
  if (u['.SOX']) s2.push(`${withT('필라델피아 반도체지수', tagOf('sox'))}는 ${rptNum(u['.SOX'].v, 2)} (${rptPct(u['.SOX'].pc, 2)})를 기록했습니다.`);
  const usSemi = usType ? bigTech.slice(0, 6) : [lineUs('NVDA'), lineUs('MU'), lineUs('TSM'), lineUs('AVGO')].filter(Boolean);
  if (usSemi.length) s2.push(bullet(withT(usType ? '빅테크·반도체 주요 종목' : '주요 반도체주 정규장 마감', usType ? semiTag : (tagOf('nvda') || tagOf('mu'))), usSemi));
  if (extAll.length) {
    const extWord = extAll[0].includes('프리마켓') ? '프리마켓' : '애프터마켓';
    /* v4.12.53 · 정규장 ↔ 시간외 부호가 실제로 반대인 종목만 언급 — 모두 같으면 '같은 방향' 문장으로 분기 */
    const extRaw = ['MU', 'NVDA', 'TSLA', 'TSM', 'AAPL', 'AMD'].map((s) => u[s]).filter((x) => x && x.ext && x.ext.p > 0);
    const extOpp = extRaw.filter((x) => Number(x.pc) !== 0 && Number(x.ext.pc) !== 0 && (Number(x.pc) > 0) !== (Number(x.ext.pc) > 0)).map((x) => x.label);
    const extNote = extOpp.length
      ? `시간외 시장에서는 ${extOpp.join('·')}이(가) 정규장과 다른 방향이 나타났습니다. 정규장 마감 뒤 나온 실적·가이던스·수출규제 소식이 국내 반도체 대형주의 개장 심리에 영향을 줄 수 있습니다.`
      : '시간외에서도 정규장과 같은 방향이 이어졌습니다.';
    s2.push(bullet(withT(`시간외 시장 (정규장 → ${extWord})`, extTag), extAll) + '\n' + extNote);
  }
  const krSemi = [f.samsung ? `삼성전자 ${rptNum(f.samsung.v, 0)}원 (${rptPct(f.samsung.pc, 2)})` : null, f.skhynix ? `SK하이닉스 ${rptNum(f.skhynix.v, 0)}원 (${rptPct(f.skhynix.pc, 2)})` : null].filter(Boolean);
  const dramItems = (f.dram || []).map((d) => `${d.name} 평균가 $${rptNum(d.avg, 3)}${rptDramChgStr(d)} (${rptDramDateShort(d.date)})`);
  if (krSemi.length || dramItems.length) {
    let p = '';
    if (krSemi.length) p += bullet(withT('국내 반도체 대형주', tagOf('samsung') || tagOf('skhynix')), krSemi);
    if (dramItems.length) p += (p ? '\n' : '') + bullet('DRAMeXchange 현물가', dramItems);
    s2.push(p);
  }
  /* v1.9.37 · P0-1 — 장전에는 NXT 프리마켓 현재가를 KRX 전일 종가와 분리해 따로 적는다 */
  if (f.nxtPre && (f.nxtPre.samsung || f.nxtPre.skhynix)) {
    const nxtItems = [
      f.nxtPre.samsung ? `삼성전자 ${rptNum(f.nxtPre.samsung.p, 0)}원 (${rptPct(f.nxtPre.samsung.pc, 2)})` : null,
      f.nxtPre.skhynix ? `SK하이닉스 ${rptNum(f.nxtPre.skhynix.p, 0)}원 (${rptPct(f.nxtPre.skhynix.pc, 2)})` : null,
    ].filter(Boolean);
    const nt = [f.nxtPre.samsung, f.nxtPre.skhynix].filter(Boolean)[0];
    if (nxtItems.length) s2.push(bullet(withT('NXT 프리마켓 (현재가)', rptKstLabel(nt.t, Date.now()) + ' 기준'), nxtItems));
  }
  if (!s2.length) s2.push('반도체 지표를 불러오지 못했습니다. 반도체 탭에서 현물가와 지수를 확인해 주세요.');

  /* 3. 환율·금리·매크로 */
  const s3 = [];
  const sfx = (m) => (bt(m) ? ` (${bt(m)} 기준)` : '');
  if (f.fx) s3.push(`원/달러 환율은 ${rptNum(f.fx.v, 2)}원 (${rptNum(f.fx.c, 2)}, ${rptPct(f.fx.pc, 2)})입니다${sfx(f.fx)}.`);
  if (f.us10y) s3.push(`미국 10년물 국채금리는 ${rptNum(f.us10y.v, 3)}% (${(f.us10y.c > 0 ? '+' : '') + rptNum(f.us10y.c, 3)})입니다${sfx(f.us10y)}.${f.dxy ? ` 달러인덱스는 ${rptNum(f.dxy.v, 3)}입니다${sfx(f.dxy)}.` : ''}`);
  if (f.wti) s3.push(`WTI 원유는 배럴당 $${rptNum(f.wti.v, 2)} (${rptPct(f.wti.pc, 2)})입니다${sfx(f.wti)}.`);
  if (f.btc) s3.push(`비트코인은 ${rptNum(f.btc.krw, 0)}원 (${rptPct(f.btc.pc, 2)})이고${f.btc.kimchi != null ? ` 김치프리미엄은 ${rptPct(f.btc.kimchi, 2)}입니다${sfx(f.btc)}.` : `입니다${sfx(f.btc)}.`}`);
  if (!s3.length) s3.push('환율·금리 데이터를 불러오지 못했습니다.');

  /* 4. 일정 + 헤드라인 + 한 줄 전략 */
  const s4 = [];
  const evItems = (f.events || []).slice(0, 4).map(evFmt);
  if (evItems.length) s4.push(bullet('오늘 주요 일정', evItems));
  const nxItems = (f.nextEvents || []).slice(0, 4).map(evFmt);
  if (nxItems.length) s4.push(bullet(`${usType ? '다음' : '내일'} 주요 일정`, nxItems));
  const hs = (f.headlines || []).slice(0, 5);
  if (hs.length) s4.push(bullet('주요 헤드라인', hs.map((h) => `[${h.src}] ${String(h.title || '').replace(/(?:\.{2,}|…)+\s*$/, '').trim()}${h.desc ? ' — ' + String(h.desc).replace(/\s+/g, ' ').slice(0, 150) : ''}`)));
  if (!s4.length) s4.push('예정된 주요 경제지표 일정은 확인되지 않았습니다.');
  const upDown = [];
  if (f.fut) upDown.push(`코스피200 ${f.fut.night ? '야간' : ''}선물 ${rptPct(f.fut.pc, 2)}`);
  if (f.usFut && f.usFut[0]) upDown.push(`${f.usFut[0].label} ${rptPct(f.usFut[0].pc, 2)}`);
  if (u['.SOX']) upDown.push(`필라델피아 반도체 ${rptPct(u['.SOX'].pc, 2)}`);
  if (f.fx) upDown.push(`원/달러 ${rptNum(f.fx.v, 2)}원`);
  const tail = (() => {
    switch (f.type) {
      case 'pre': return '개장 직후 외국인·기관 수급과 반도체 대형주 방향, 시간외 약세 종목의 국내 반영 여부를 함께 확인하세요.';
      case 'noon': return '오후장에서 오전 강세 업종에 수급이 이어지는지, 선물·환율이 지수를 받쳐 주는지 확인하세요.';
      case 'pm': return '종가 동시호가 전 외국인·기관 순매수 방향과 코스피200 선물, 환율 흐름을 함께 확인하세요.';
      case 'close': return '다음 거래일 외국인 수급 지속 여부와 반도체·환율 흐름을 함께 확인하세요.';
      case 'uspre': return '개장 직후 빅테크·반도체 방향과 미 10년물·달러 흐름, 오늘 밤 지표 발표를 함께 확인하세요.';
      case 'us1': return '장 후반 빅테크·반도체로 수급이 이어지는지, 금리·달러가 기술주를 압박하는지 확인하세요.';
      case 'us2': return '마감까지 지수 방향과 미 10년물·달러, 애프터마켓 실적 반응을 함께 확인하세요.';
      case 'usclose': return '애프터마켓 반응과 코스피200 야간선물 마감을 함께 보며 오늘 국장 반도체·수출주 방향을 확인하세요.';
      default: return '급변 원인이 수급인지 재료인지 구분하고, 남은 장에서 되돌림 여부를 확인하세요.';
    }
  })();
  const strategy = (upDown.length ? upDown.join(', ') + ' 흐름을 기준으로 ' : '') + tail;

  return {
    summary: summary.slice(0, 8),
    sections: rptSecs(f.type).map((def, i) => ({
      no: i + 1, icon: def[1], title: (i + 1) + '. ' + def[0],
      paras: [s1, s2, s3, s4][i].slice(0, 4),
    })),
    strategy,
  };
}
/* ── 단톡방 복사용 텍스트 (v1.10.10 · facts·metrics 구조화 기반 8타임+urgent / 2,000자 이내 / 잘림 0%) ── */
const RPT_SHARE_SITE = 'https://marketlive.kr/?nav=report';
const RPT_SHARE_SEARCH = '🔍 구글·다음에서 "마켓라이브" 검색';
const RPT_SHARE_TITLE = {
  pre: '국장 장전 브리핑', noon: '국장 오전 브리핑', pm: '국장 오후 브리핑', close: '국장 마감 브리핑',
  uspre: '미장 장전 브리핑', us1: '미장 전반 브리핑', us2: '미장 후반 브리핑', usclose: '미장 마감 브리핑', urgent: '국장 급변 브리핑',
};
const RPT_SHARE_BASIS = {
  pre: '국장 개장 전 기준', noon: '오전장 기준', pm: '오후장 기준', close: '정규장 마감 기준',
  uspre: '미장 개장 전 기준', us1: '미장 전반 기준', us2: '미장 후반 기준', usclose: '정규장 마감 기준', urgent: '장중 급변 기준',
};
const RPT_SHARE_TAIL = {
  pre: '개장 직후 외국인·기관 수급과 반도체 대형주 방향, 시간외 약세 종목의 국내 반영 여부를 함께 확인하세요.',
  noon: '오후장에서 오전 강세 업종에 수급이 이어지는지, 선물·환율이 지수를 받쳐 주는지 확인하세요.',
  pm: '종가 동시호가 전 외국인·기관 순매수 방향과 코스피200 선물, 환율 흐름을 함께 확인하세요.',
  close: '다음 거래일 외국인 수급 지속 여부와 반도체·환율 흐름을 함께 확인하세요.',
  uspre: '개장 직후 빅테크·반도체 방향과 미 10년물·달러 흐름, 오늘 밤 지표 발표를 함께 확인하세요.',
  us1: '장 후반 빅테크·반도체로 수급이 이어지는지, 금리·달러가 기술주를 압박하는지 확인하세요.',
  us2: '마감까지 지수 방향과 미 10년물·달러, 애프터마켓 실적 반응을 함께 확인하세요.',
  usclose: '애프터마켓 반응과 코스피200 야간선물 마감을 함께 보며 오늘 국장 반도체·수출주 방향을 확인하세요.',
  urgent: '급변 원인이 수급인지 재료인지 구분하고, 남은 장에서 되돌림 여부를 확인하세요.',
};
function rptShareNumOr(v) { return (v === null || v === undefined || v === '' || !isFinite(Number(v))) ? null : Number(v); }
function rptShareAllowedNums(f, metrics) {
  const allowed = new Set();
  const add = (x) => { (String(x || '').match(/\d[\d,]*(?:\.\d+)?/g) || []).forEach((n) => allowed.add(n.replace(/,/g, ''))); };
  try { add(JSON.stringify(f || {})); } catch (_) {}
  try { add(JSON.stringify(metrics || [])); } catch (_) {}
  return allowed;
}
function rptShareTextHasForeignNumber(s, f, metrics) {
  const toks = String(s || '').match(/\d[\d,]*(?:\.\d+)?/g) || [];
  if (!toks.length) return false;
  const allowed = rptShareAllowedNums(f, metrics);
  addDate: for (const tk of toks) {
    const c = tk.replace(/,/g, '');
    if (/^\d{1,2}$/.test(c) && +c <= 12) continue;
    if (/^(19|20)\d\d$/.test(c)) continue;
    if (allowed.has(c)) continue;
    return true;
  }
  return false;
}
/* AI strategy 는 방향·환각·숫자 검증을 통과한 1~2문장만 사용, 실패하면 타임별 안전 문구 */
function rptShareSafeStrategy(rep, f) {
  const type = rep && rep.type;
  const tail = RPT_SHARE_TAIL[type] || RPT_SHARE_TAIL.pm;
  let s = rptSanTidyText(rep && rep.strategy);
  if (!s) return tail;
  s = s.replace(/\s+/g, ' ').trim();
  if (s.indexOf('…') >= 0) return tail;
  const subjects = rptAuditSubjects(f || {});
  let factsJson = '';
  try { factsJson = JSON.stringify(f || {}).toLowerCase(); } catch (_) {}
  const sents = rptSplitSentences(s).filter((x) => {
    if (rptHallucinationIssues(x, factsJson).length) return false;
    if (rptDirectionIssuesOfSentence(x, subjects).length) return false;
    if (rptShareTextHasForeignNumber(x, f, rep && rep.metrics)) return false;
    return true;
  });
  if (!sents.length) return tail;
  let out = '';
  for (const x of sents) {
    if (out && (out + ' ' + x).length > 150) break;
    out = out ? out + ' ' + x : x;
    if (out.length > 100) break;
  }
  out = out.trim();
  return out || tail;
}
function rptShareText(rep) {
  const type = rep && rep.type;
  const meta = rptMeta(type);
  const f = (rep && rep.facts) || {};
  const usType = meta.market === 'us';
  const mm = {};
  ((rep && rep.metrics) || []).forEach((m) => { if (m && m.key && !mm[m.key]) mm[m.key] = m; });
  const numOr = rptShareNumOr;
  const usBy = {}; (f.us || []).forEach((x) => { if (x && x.key) usBy[x.key] = x; });
  const futBy = {}; (f.usFut || []).forEach((x) => { if (x && x.key) futBy[x.key] = x; });
  const dateDot = String((rep && rep.date) || '').replace(/-/g, '.');
  const dow = (rep && rep.dow) || RPT_DOW[rptDow((rep && rep.date) || '')] || '';
  const title = RPT_SHARE_TITLE[type] || (meta.label + ' 브리핑');
  const basis = RPT_SHARE_BASIS[type] || '발행 시점 기준';
  const lineIdx = (label, v, pc, dp) => { const n = numOr(v); if (n === null) return null; return '· ' + label + ' ' + rptNum(n, dp == null ? 2 : dp) + ' (' + rptPct(pc, 2) + ')'; };
  const metricRow = (mk, label, unit) => {
    const m = mm[mk]; if (!m || !m.value) return null;
    return '· ' + (label || m.label) + ' ' + m.value + (m.pctText ? ' (' + m.pctText + ')' : (m.chgText && /^[+-]/.test(String(m.chgText)) ? ' (' + m.chgText + ')' : ''));
  };
  const idxRow = (sym, mk, label) => {
    const x = usBy[sym];
    if (x && numOr(x.v) !== null) return lineIdx(label || x.label, x.v, x.pc, 2);
    return metricRow(mk, label, '');
  };
  const showExt = !((type === 'us1' || type === 'us2'));
  const stockRow = (sym, mk, label) => {
    const x = usBy[sym];
    if (x && numOr(x.v) !== null) {
      const lb = label || x.label || sym;
      const base = rptNum(x.v, 2) + ' (' + rptPct(x.pc, 2) + ')';
      if (showExt && x.ext && numOr(x.ext.p) !== null) return '· ' + lb + ' ' + base + ' → ' + rptNum(x.ext.p, 2) + ' (' + rptPct(x.ext.pc, 2) + ')';
      return '· ' + lb + ' ' + base;
    }
    return metricRow(mk, label, '');
  };
  const krStockRow = (o, label) => (o && numOr(o.v) !== null) ? ('· ' + label + ' ' + rptNum(o.v, 0) + '원 (' + rptPct(o.pc, 2) + ')') : null;
  const macroLines = () => {
    const L = [];
    if (f.us10y && numOr(f.us10y.v) !== null) L.push('· 미 10년물 ' + rptNum(f.us10y.v, 3) + '% (' + (Number(f.us10y.c) > 0 ? '+' : '') + rptNum(f.us10y.c, 3) + ')');
    else if (mm.us10y && mm.us10y.value) L.push('· 미 10년물 ' + mm.us10y.value + (mm.us10y.chgText ? ' (' + mm.us10y.chgText + ')' : ''));
    if (f.dxy && numOr(f.dxy.v) !== null) L.push('· 달러인덱스 ' + rptNum(f.dxy.v, 3));
    else if (mm.dxy && mm.dxy.value) L.push('· 달러인덱스 ' + mm.dxy.value);
    if (f.fx && numOr(f.fx.v) !== null) L.push('· 원/달러 ' + rptNum(f.fx.v, 2) + '원 (' + rptPct(f.fx.pc, 2) + ')');
    else if (mm.usdkrw && mm.usdkrw.value) L.push('· 원/달러 ' + mm.usdkrw.value + (mm.usdkrw.pctText ? ' (' + mm.usdkrw.pctText + ')' : ''));
    if (f.wti && numOr(f.wti.v) !== null) L.push('· WTI 유가 $' + rptNum(f.wti.v, 2) + ' (' + rptPct(f.wti.pc, 2) + ')');
    else if (mm.wti && mm.wti.value) L.push('· WTI 유가 ' + mm.wti.value + (mm.wti.pctText ? ' (' + mm.wti.pctText + ')' : ''));
    if (f.btc && numOr(f.btc.krw) !== null) L.push('· 비트코인 ' + rptNum(f.btc.krw, 0) + '원 (' + rptPct(f.btc.pc, 2) + ')');
    else if (mm.btc && mm.btc.value) L.push('· 비트코인 ' + mm.btc.value + (mm.btc.pctText ? ' (' + mm.btc.pctText + ')' : ''));
    if (f.btc && numOr(f.btc.kimchi) !== null) L.push('· 김치프리미엄 ' + rptPct(f.btc.kimchi, 2));
    else if (mm.btc && mm.btc.sub && /김프/.test(mm.btc.sub)) L.push('· 김치프리미엄 ' + String(mm.btc.sub).replace(/김프\s*/, ''));
    return L;
  };
  const krCheck = () => {
    const L = [];
    const futName = () => (f.fut ? ((f.fut.night && !/야간/.test(String(f.fut.label || ''))) ? String(f.fut.label || '코스피200 선물').replace('선물', '야간선물') : (f.fut.label || '코스피200 야간선물')) : '코스피200 야간선물');
    const kfl = f.flow && f.flow.kospi;
    if (usType) {
      if (type === 'uspre') {
        if (f.kospi) L.push('· 코스피 ' + rptNum(f.kospi.v, 2) + ' (' + rptPct(f.kospi.pc, 2) + ')' + (f.kosdaq ? ' · 코스닥 ' + rptNum(f.kosdaq.v, 2) + ' (' + rptPct(f.kosdaq.pc, 2) + ')' : ''));
        if (f.fut) L.push('· ' + futName() + ' ' + rptNum(f.fut.v, 2) + ' (' + rptPct(f.fut.pc, 2) + ')');
        if (kfl) L.push('· 코스피 수급: 외국인 ' + rptSignedEok(kfl.foreign) + ' · 기관 ' + rptSignedEok(kfl.institution));
        return { heading: '🇰🇷 오늘 국장 마감', lines: L };
      }
      if (f.fut) L.push('· ' + futName() + ' ' + rptNum(f.fut.v, 2) + ' (' + rptPct(f.fut.pc, 2) + ')');
      if (f.kospi) L.push('· 코스피 ' + rptNum(f.kospi.v, 2) + ' (' + rptPct(f.kospi.pc, 2) + ')' + (f.kosdaq ? ' · 코스닥 ' + rptNum(f.kosdaq.v, 2) + ' (' + rptPct(f.kosdaq.pc, 2) + ')' : '') + ' (전일 종가' + (f.kospi.tLabel ? ' ' + f.kospi.tLabel : '') + ')');
      if (kfl) L.push('· 전일 수급: 코스피 외국인 ' + rptSignedEok(kfl.foreign) + ' · 기관 ' + rptSignedEok(kfl.institution));
      return { heading: '🇰🇷 국장 출발 체크', lines: L };
    }
    const flK = f.flow && f.flow.kospi, flQ = f.flow && f.flow.kosdaq;
    if (type === 'pre') {
      if (flK) L.push('· 전일 수급: 코스피 외국인 ' + rptSignedEok(flK.foreign) + ' · 기관 ' + rptSignedEok(flK.institution) + ' · 개인 ' + rptSignedEok(flK.personal));
      return { heading: '🇰🇷 오늘 국장 출발 체크', lines: L };
    }
    if (flK) L.push('· 코스피: 외국인 ' + rptSignedEok(flK.foreign) + ' · 기관 ' + rptSignedEok(flK.institution) + ' · 개인 ' + rptSignedEok(flK.personal));
    if (flQ) L.push('· 코스닥: 외국인 ' + rptSignedEok(flQ.foreign) + ' · 기관 ' + rptSignedEok(flQ.institution) + ' · 개인 ' + rptSignedEok(flQ.personal));
    const tv = (f.turnover && !f.turnover.stale) ? rptTurnoverStr(f.turnover) : '';
    if (tv && tv.length <= 120) L.push('· 거래대금: ' + tv);
    const hd = ({ noon: '🇰🇷 오전장 수급 체크', pm: '🇰🇷 오후장 수급 체크', close: '🇰🇷 국장 마감 수급', urgent: '🇰🇷 급변 수급 체크' })[type] || '🇰🇷 국내 수급 체크';
    return { heading: hd, lines: L };
  };
  const eventLine = () => {
    const raw = ((f.events && f.events.length) ? f.events : (f.nextEvents || [])).slice(0);
    const seen = [];
    const picked = [];
    for (const e of raw) {
      if (!e) continue;
      const nm = String(e.event || '').replace(/\s*\(MoM\)\s*/ig, '').trim();
      if (seen.some((x) => x && (nm === x || nm.indexOf(x) === 0 || x.indexOf(nm) === 0))) continue;
      seen.push(nm); picked.push(e);
      if (picked.length >= 2) break;
    }
    if (!picked.length) return null;
    const evStr = (e) => {
      if (!e) return '';
      const meta = e.forecast ? ' (예상 ' + e.forecast + (e.actual ? ', 실제 ' + e.actual : '') + ')' : (e.actual ? ' (실제 ' + e.actual + ')' : '');
      return (e.time ? e.time + ' ' : '') + (e.country ? e.country + ' ' : '') + (e.event || '') + meta;
    };
    const one = picked.map(evStr).filter(Boolean);
    if (!one.length) return null;
    let line = '· 일정: ' + one.join(' · ');
    if (line.length > 130) line = '· 일정: ' + one[0];
    return line;
  };
  const assemble = (opt) => {
    const o = Object.assign({ maxStock: 9, event: true }, opt || {});
    const L = [];
    L.push(meta.icon + ' [마켓라이브] ' + title);
    L.push(dateDot + ' (' + dow + ') · ' + basis);
    const block = (head, lines) => {
      const arr = lines.filter(Boolean);
      if (!arr.length) return;
      L.push(''); L.push(head);
      arr.forEach((x) => L.push(x));
    };
    if (!usType) {
      const krTop = [];
      if (f.kospi) krTop.push(lineIdx('코스피', f.kospi.v, f.kospi.pc, 2));
      if (f.kosdaq) krTop.push(lineIdx('코스닥', f.kosdaq.v, f.kosdaq.pc, 2));
      if (f.fut) krTop.push(lineIdx(f.fut.label || '코스피200 선물', f.fut.v, f.fut.pc, 2));
      if (!krTop.length) { krTop.push(metricRow('kospi', '코스피'), metricRow('kosdaq', '코스닥'), metricRow('kospi200f')); }
      block('📌 국내 증시', krTop);
    }
    block(usType ? '📌 4대 지수 · 공포지수' : '📌 간밤 미 증시 · 공포지수', [
      idxRow('.IXIC', 'ixic', '나스닥 종합'), idxRow('.SPX', 'spx', 'S&P500'), idxRow('.DJI', 'dji', '다우'),
      idxRow('.NDX', 'ndx', '나스닥100'), idxRow('.SOX', 'sox', '필라델피아 반도체'), idxRow('.VIX', 'vix', 'VIX'),
    ]);
    const cfdTime = (futBy['NQ=F'] && futBy['NQ=F'].tLabel) || (f.usFut && f.usFut[0] && f.usFut[0].tLabel) || (mm.nqf && mm.nqf.tLabel) || '';
    const cfdLines = [];
    [['NQ=F', 'nqf', '나스닥100'], ['ES=F', 'esf', 'S&P500']].forEach((p) => {
      const x = futBy[p[0]];
      if (x && numOr(x.v) !== null) cfdLines.push(lineIdx(p[2], x.v, x.pc, 2));
      else cfdLines.push(metricRow(p[1], p[2]));
    });
    block(cfdTime ? ('📈 지수 선물추종 (CFD · ' + cfdTime + ')') : '📈 지수 선물추종 (CFD)', cfdLines);
    const semiHead = (usType && (type === 'us1' || type === 'us2')) ? '💾 반도체 · 빅테크 (정규장 현재가)' : '💾 반도체 · 빅테크 (정규장 → 시간외)';
    const syms = usType
      ? [['NVDA', 'nvda', '엔비디아'], ['MU', 'mu', '마이크론'], ['AVGO', '', '브로드컴'], ['TSLA', 'tsla', '테슬라'], ['AAPL', 'aapl', '애플'], ['MSFT', 'msft', '마이크로소프트'], ['AMZN', 'amzn', '아마존'], ['META', 'meta', '메타'], ['GOOGL', 'googl', '알파벳'], ['AMD', 'amd', 'AMD'], ['TSM', 'tsm', 'TSMC']]
      : [['NVDA', 'nvda', '엔비디아'], ['MU', 'mu', '마이크론'], ['AVGO', '', '브로드컴'], ['TSM', 'tsm', 'TSMC'], ['AMD', 'amd', 'AMD'], ['AMZN', 'amzn', '아마존'], ['META', 'meta', '메타']];
    let semiLines = syms.map((p) => stockRow(p[0], p[1], p[2]));
    if (!usType) semiLines.push(krStockRow(f.samsung, '삼성전자'), krStockRow(f.skhynix, 'SK하이닉스'));
    semiLines = semiLines.filter(Boolean).slice(0, o.maxStock);
    for (const d of (f.dram || []).slice(0, 2)) {
      if (d.avg == null) continue;
      const nmShort = String(d.name || '').replace(/\s*\(.*$/, '').trim() || 'DRAM';
      semiLines.push('· ' + nmShort + ' 현물 $' + rptNum(d.avg, 3) + rptDramChgStr(d) + (d.date ? ' (' + rptDramDateShort(d.date) + ')' : ''));
    }
    block(semiHead, semiLines);
    block('🌍 금리 · 환율 · 원자재 · 코인', macroLines());
    const kc = krCheck();
    block(kc.heading, kc.lines);
    const watch = ['· ' + rptShareSafeStrategy(rep, f)];
    if (o.event) { const el = eventLine(); if (el) watch.push(el); }
    block('🎯 오늘 관전 포인트', watch);
    L.push('');
    L.push('👉 실시간 시세·차트·수급');
    L.push(RPT_SHARE_SITE);
    L.push(RPT_SHARE_SEARCH);
    return L.join('\n').replace(/\n{3,}/g, '\n\n');
  };
  const CAP = 2000;
  const tries = [
    { maxStock: 12, event: true }, { maxStock: 11, event: true }, { maxStock: 10, event: true }, { maxStock: 9, event: true }, { maxStock: 8, event: true },
    { maxStock: 8, event: false }, { maxStock: 7, event: false }, { maxStock: 6, event: false }, { maxStock: 5, event: false }, { maxStock: 4, event: false }, { maxStock: 3, event: false },
  ];
  let text = '';
  for (const t of tries) { text = assemble(t); if (text.length <= CAP) break; }
  /* 최종 안전장치 — '…' 잘림·브랜드 누출 0건. 길이는 줄 단위로만 줄인다 */
  text = text.replace(/…+/g, '').replace(/대니|danny/gi, '').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  if (text.length > CAP) {
    const footer = '👉 실시간 시세·차트·수급\n' + RPT_SHARE_SITE + '\n' + RPT_SHARE_SEARCH;
    const budget = CAP - footer.length - 2;
    const arr = text.split('\n');
    const out = []; let used = 0;
    for (const ln of arr) {
      if (/^👉|^https:\/\/marketlive|^🔍/.test(ln)) continue;
      if (used + ln.length + 1 > budget) break;
      out.push(ln); used += ln.length + 1;
    }
    while (out.length && (!out[out.length - 1].trim() || /^[\p{Extended_Pictographic}]/u.test(out[out.length - 1].trim()))) out.pop();
    text = out.join('\n').trim() + '\n\n' + footer;
  }
  return text;
}

function rptTitle(rep) {
  const meta = rptMeta(rep.type);
  return `${rep.date.slice(5).replace('-', '.')} (${rep.dow}) ${rep.typeLabel || meta.label} 리포트`;
}
function rptPreviewOf(rep) {
  const first = (rep.summary && rep.summary[0]) || (rep.sections && rep.sections[0] && rep.sections[0].paras && rep.sections[0].paras[0]) || rep.strategy || '';
  return String(first).replace(/\s+/g, ' ').slice(0, 110);
}

/* ── 리포트 생성 + KV 저장 (singleflight) ── */
async function rptBuild(env, type, ymd, opts = {}) {
  const dash = rptDash(ymd);
  const facts = await rptCollect(env, type, ymd);
  const metrics = rptMetrics(facts);
  const base = {
    ok: true, v: '1.8.6', type, typeLabel: rptTypeLabel(type), market: rptMeta(type).market,
    date: dash, dow: facts.dow, dateLabel: facts.dateLabel,
    generatedAt: new Date().toISOString(), generatedAtKST: facts.asOf, ts: Date.now(),
    marketPhase: facts.marketPhase, metrics, strategy: '', summary: [], sections: [],
    headlines: facts.headlines || [], events: facts.events || [], nextEvents: facts.nextEvents || [],
    facts, coverage: facts.coverage, model: '', source: 'deterministic', aiCheck: null,
  };
  let rep = null;
  try {
    const ai = await rptAiGenerate(env, facts, metrics);
    rep = Object.assign(base, {
      source: 'ai', model: ai.model, summary: ai.summary, sections: ai.sections, strategy: ai.strategy,
      aiCheck: { ok: true, model: ai.model, attempts: ai.attempts || [] },
    });
  } catch (e) {
    const det = rptDeterministic(facts, metrics);
    rep = Object.assign(base, {
      source: 'deterministic', model: '', summary: det.summary, sections: det.sections, strategy: det.strategy,
      aiCheck: { ok: false, error: String((e && e.message) || e).slice(0, 300) },
    });
  }
  /* v1.9.32 · 리포트는 발행 시점 고정 스냅샷이다 — AI 가 쓴 문장에 남은 '실시간'을 기준 표현으로 바꾼다
     (완료 기준: 리포트 내 '실시간' 문구 0건) */
  rep.summary = rptStripLive(rep.summary);
  rep.sections = rptStripLive(rep.sections);
  rep.strategy = rptStripLive(rep.strategy);
  /* v1.10.10 · KV 저장 직전 자동 정제 — 중복·파편·반복 소제목·이중 괄호·방향오류·환각 문장 제거 */
  rptSanitizeAi(rep, facts);
  rep.summary = rptStripLive(rep.summary);
  rep.sections = rptStripLive(rep.sections);
  rep.strategy = rptStripLive(rep.strategy);
  rep.title = rptTitle(rep);
  rep.preview = rptPreviewOf(rep);
  rep.shareText = rptShareText(rep);
  return rep;
}
/* v1.9.32 · '실시간' 문구 정리 — 고정 스냅샷 리포트용 */
function rptStripLive(v) {
  if (typeof v === 'string') {
    return v
      .replace(/CFD\s*실시간/g, '선물추종 (CFD)')
      /* v1.9.35 · AI 가 쓴 구 표기를 새 표기로 통일 — 'CFD 기준' → '선물추종 (CFD)', '미국 지수 CFD' → '미국 지수 선물추종 (CFD)' */
      .replace(/CFD\s*기준/g, '선물추종 (CFD)')
      .replace(/CFD\s*마감/g, '선물추종 (CFD) 마감')
      .replace(/미국 지수 CFD/g, '미국 지수 선물추종 (CFD)')
      .replace(/현물\s*실시간/g, '현물 현재가')
      .replace(/실시간\s*차트/g, '시세 차트')
      .replace(/실시간/g, '발행 시점');
  }
  if (Array.isArray(v)) return v.map(rptStripLive);
  if (v && typeof v === 'object') {
    const o = {};
    for (const k of Object.keys(v)) o[k] = rptStripLive(v[k]);
    return o;
  }
  return v;
}

async function rptSave(env, rep) {
  const dash = rep.date, type = rep.type;
  await rptKVPut(env, `daily_report:${dash}:${type}`, rep, RPT_TTL);
  await rptKVPut(env, `daily_report:latest:${type}`, rep, RPT_TTL);
  const recent = (await rptRecent(env)).filter((x) => !(x.date === dash && x.type === type));
  recent.push({
    date: dash, type, typeLabel: rep.typeLabel, market: rep.market || rptMeta(type).market,
    icon: rptMeta(type).icon, title: rep.title, preview: rep.preview,
    summary: rep.summary.slice(0, 2), ts: rep.ts, generatedAt: rep.generatedAt, source: rep.source,
  });
  /* v4.12.22 · 최근 이력은 저장 순서가 아니라 타임 순서(최신 타임이 앞)로 — 과거 리포트 refresh 가 순서를 흔들지 않게 */
  await rptKVPut(env, 'daily_report:recent', { items: rptSortRecent(recent).slice(0, RPT_RECENT_MAX) }, 0);
}

async function rptGetOrCreate(env, type, ymd, opts = {}) {
  const dash = rptDash(ymd);
  const key = `daily_report:${dash}:${type}`;
  const t0 = Date.now();
  /* dry=1 — 생성 스키마만 확인하고 KV 에는 쓰지 않는다 (테스트·미리보기) */
  if (opts.dry) {
    const rep0 = await rptBuild(env, type, dash, opts);
    return { ok: true, type, date: dash, dry: true, cached: false, tookMs: Date.now() - t0, report: rep0, shareText: rep0.shareText, recent: await rptRecent(env) };
  }
  if (!opts.refresh) {
    const hit = await rptKVGet(env, key);
    if (hit && hit.ok) { const sv = rptServeReport(hit); return { ok: true, type, date: dash, cached: true, tookMs: Date.now() - t0, recent: await rptRecent(env), report: sv, shareText: sv.shareText }; }
  }
  const fk = dash + ':' + type;
  if (RPT_FLIGHT.has(fk)) {
    /* 같은 isolate 의 진행 중 생성에 합류 — 단, 그 요청이 이미 끝나 promise 가 정착할 수 없으면 새로 만든다 */
    try {
      const rep = await RPT_FLIGHT.get(fk);
      if (rep && rep.ok) { const sv = rptServeReport(rep); return { ok: true, type, date: dash, cached: true, singleflight: true, tookMs: Date.now() - t0, recent: await rptRecent(env), report: sv, shareText: sv.shareText }; }
    } catch (_) {
      RPT_FLIGHT.delete(fk);
    }
  }
  const task = (async () => {
    if (!opts.refresh) {
      const hit2 = await rptKVGet(env, key);
      if (hit2 && hit2.ok) return hit2;
      /* 다른 isolate 가 먼저 생성을 시작했으면(KV 소프트 락) 잠깐 기다렸다가 결과를 다시 읽는다 */
      try {
        if (env.DB || env.KIS_KV) {
          const lockKey = 'daily_report_lock:' + fk;
          const lk = env.DB ? await d1kvGet(env, lockKey) : (env.KIS_KV ? await env.KIS_KV.get(lockKey) : null);
          if (lk && Date.now() - (num(lk) || 0) < 90e3) {
            for (let i = 0; i < 6; i++) {
              await new Promise((res) => setTimeout(res, 1200));
              const hit3 = await rptKVGet(env, key);
              if (hit3 && hit3.ok) return hit3;
            }
          }
          const lok = await d1kvPut(env, lockKey, String(Date.now()), 120);
          if (!lok && env.KIS_KV) await env.KIS_KV.put(lockKey, String(Date.now()), { expirationTtl: 120 });
        }
      } catch (_) {}
    }
    const rep = await rptBuild(env, type, dash, opts);
    await rptSave(env, rep);
    return rep;
  })();
  RPT_FLIGHT.set(fk, task);
  try {
    const rep = await task;
    return { ok: true, type, date: dash, cached: false, tookMs: Date.now() - t0, report: rep, shareText: rep.shareText, recent: await rptRecent(env) };
  } finally { RPT_FLIGHT.delete(fk); }
}

/* ── 실시간 스냅샷 (v4.8.5 · 리포트 상단 지표 실시간 연동) — 20초 메모 캐시 ── */
let RPT_LIVE_MEM = null;
async function rptLiveSnapshot(env) {
  if (RPT_LIVE_MEM && Date.now() - RPT_LIVE_MEM.t < 20000) return RPT_LIVE_MEM.d;
  const defs = [
    ['.DJI', '다우'], ['.SPX', 'S&P500'], ['.IXIC', '나스닥 종합'], ['.NDX', '나스닥100'], ['.SOX', '필라델피아 반도체'], ['.VIX', 'VIX'],
    ['NVDA', '엔비디아'], ['MU', '마이크론'], ['TSLA', '테슬라'], ['AAPL', '애플'], ['MSFT', '마이크로소프트'],
    ['AMZN', '아마존'], ['META', '메타'], ['GOOGL', '알파벳'], ['AMD', 'AMD'], ['TSM', 'TSMC'],
  ];
  const syms = defs.map((d) => d[0]).concat(['KRW=', 'US10Y', '.DXY', '@CL.1']);
  const [cn, nvIdx, fut, usFutRaw, up, yh] = await Promise.all([
    rptSafe(rptCnbcQuotes(syms), 13000),
    rptSafe(rptNaverQuotes('index', ['KOSPI', 'KOSDAQ']), 9000),
    rptSafe(priceOf(env, 'kospi200'), 12000),
    rptSafe(rptUsFutures(env), 14000),
    rptSafe(coinTickers('upbit'), 9000),
    rptSafe(rptYahooBtc(), 8000),
  ]);
  const us = [];
  for (const [sym, label] of defs) {
    const q = cn && cn[sym];
    if (q) us.push({ key: sym, label, v: q.p, c: q.c, pc: q.pc, dp: 2, kind: sym.charAt(0) === '.' ? 'index' : 'stock', t: q.t || 0, status: q.status || '', ext: q.ext || null, unch: !!q.unch });
  }
  await rptYahooPctFix(us);   /* v4.12.81 · P1-5 라이브 스냅샷에도 동일 보정 */
  const idx = (code, label) => {
    const a = nvIdx && nvIdx.find((x) => x.code === code);
    return a ? { code, label, v: a.p, c: a.c, pc: a.pc, status: a.status, atMs: a.atMs || 0 } : null;
  };
  const fxQ = cn && cn['KRW='];
  const u10 = cn && cn['US10Y'];
  const dxyQ = cn && cn['.DXY'];
  const wtiQ = cn && cn['@CL.1'];
  const btcItem = up && up.ok && Array.isArray(up.items) ? up.items.find((x) => x.m === 'BTC') : null;
  let btc = null;
  if (btcItem) {
    const kimchi = (fxQ && yh) ? ((btcItem.p / fxQ.p / yh.p - 1) * 100) : null;
    btc = { krw: btcItem.p, pc: btcItem.pc, usd: yh ? yh.p : null, kimchi, t: num(btcItem.t) || 0 };
  }
  /* v4.12.22 · 실시간 스냅샷에도 기준(basis)·기준 시각(tLabel) */
  const lnow = Date.now();
  for (const x of us) {
    const ub = rptUsQuoteBasis(x.t, lnow, x.kind === 'index');
    rptAttachBasis(x, ub, ub.kind === 'live' ? rptKstLabel(x.t, lnow) : rptDateMD(x.t, true));
    if (x.ext && x.ext.t && x.t && x.ext.t < x.t) x.ext = null;   /* v4.12.88 · 직전 세션 시간외 호가 제외 */
    if (x.ext) rptAttachBasis(x.ext, (x.ext.type === 'pre' ? RPT_B.pre() : RPT_B.post()), rptKstLabel(x.ext.t, lnow));
  }
  const lPhase = marketPhase();
  const kospiF = idx('KOSPI', '코스피'), kosdaqF = idx('KOSDAQ', '코스닥');
  /* v1.9.36 · 장전·휴장의 '전일 마감' 날짜 — 네이버 localTradedAt(오늘 스냅샷 시각) 대신 직전 평일 거래일 */
  const lPrevMd = (() => { const y = krxExpectedDate(); return y.slice(4, 6) + '.' + y.slice(6, 8); })();
  for (const o of [kospiF, kosdaqF]) if (o) {
    const kb = rptKrBasis(lPhase);
    rptAttachBasis(o, kb, kb.kind === 'live' ? rptKstLabel(o.atMs, lnow) : (lPhase === 'closed' ? rptDateMD(o.atMs, false) : lPrevMd));
  }
  const fxF = fxQ ? { v: fxQ.p, c: fxQ.c, pc: fxQ.pc, t: fxQ.t || 0 } : null;
  const u10F = u10 ? { v: u10.p, c: u10.c, pc: u10.pc, t: u10.t || 0 } : null;
  const dxyF = dxyQ ? { v: dxyQ.p, c: dxyQ.c, pc: dxyQ.pc, t: dxyQ.t || 0 } : null;
  const wtiF = wtiQ ? { v: wtiQ.p, c: wtiQ.c, pc: wtiQ.pc, t: wtiQ.t || 0 } : null;
  for (const o of [fxF, u10F, dxyF, wtiF]) if (o) { const mb = rptMacroBasis(o.t, lnow); rptAttachBasis(o, mb, mb.kind === 'live' ? rptKstLabel(lnow, lnow) : rptDateMD(o.t, true)); }   /* v1.9.34 · 발행 시점 시각으로 통일 */
  if (btc) { const bb = (btc.t > 0 && lnow - btc.t <= 15 * 60e3) ? RPT_B.live() : RPT_B.prev(); rptAttachBasis(btc, bb, bb.kind === 'live' ? rptKstLabel(btc.t, lnow) : rptDateMD(btc.t, true)); }
  const usFutF = Array.isArray(usFutRaw) ? usFutRaw.filter((x) => x && x.v > 0) : [];
  for (const x of usFutF) rptAttachBasis(x, x.src === 'investing' ? rptCfdBasis(x.t, lnow) : rptBasis('CME 선물', 'CME 실물 선물', 'close'), rptKstLabel(x.t, lnow));
  const futF = (fut && fut.ok) ? { label: '코스피200 선물', v: fut.price, c: fut.change, pc: fut.changePct, night: !!fut.night, ts: fut.ts } : null;
  if (futF) { const fb = rptFutBasis(!!fut.night, lnow); rptAttachBasis(futF, fb, fb.kind === 'live' ? rptKstLabel(lnow, lnow) : (fut.night ? '06:00 KST' : '15:45 KST')); }
  const facts = {
    type: '', market: 'kr',
    us,
    usFut: usFutF,
    kospi: kospiF,
    kosdaq: kosdaqF,
    samsung: null, skhynix: null,
    fut: futF,
    fx: fxF,
    us10y: u10F,
    dxy: dxyF,
    wti: wtiF,
    btc,
  };
  const p = kstParts();
  const ny = nyParts();
  const d = {
    ok: true, v: '1.8.6', ts: Date.now(),
    asOfKST: pad2(p.date.getUTCHours()) + ':' + pad2(p.date.getUTCMinutes()),
    asOfET: ny.hm, marketPhase: marketPhase(), night: nightNow(),
    items: rptMetrics(facts),
  };
  RPT_LIVE_MEM = { t: Date.now(), d };
  return d;
}

async function reportDaily(env, qType, qDate, refresh, dry) {
  const recent = await rptRecent(env);
  let typeIn = String(qType || 'latest').toLowerCase();
  if (!typeIn || typeIn === 'auto') typeIn = 'latest';
  const wantDate = rptCompact(qDate);

  /* 1) 최신 — 지금까지 발행된 8타임 중 가장 최근 리포트 */
  if (typeIn === 'latest') {
    if (!refresh && !dry) {
      const l = await rptLatestReport(env);
      if (l) { const sv = rptServeReport(l); return { ok: true, type: l.type, date: l.date, resolved: 'latest', cached: true, tookMs: 0, recent, report: sv, shareText: sv.shareText }; }
    }
    const g = rptGuessSlot();
    const out = await rptGetOrCreate(env, g.type, g.ymd, { refresh: true, source: 'latest', dry: !!dry });
    out.resolved = 'latest-new';
    return out;
  }

  const type = RPT_TYPES[typeIn] ? typeIn : rptGuessSlot().type;
  const meta = rptMeta(type);
  const slot = rptSlotDate(type);

  /* 2) 특정 날짜 — 저장된 리포트만 (refresh=1·dry=1 이면 즉석 생성) */
  if (wantDate) {
    const dash = rptDash(wantDate);
    if (!refresh && !dry) {
      const hit = await rptKVGet(env, `daily_report:${dash}:${type}`);
      if (hit && hit.ok) { const sv = rptServeReport(hit); return { ok: true, type, date: dash, resolved: 'date', cached: true, tookMs: 0, recent, report: sv, shareText: sv.shareText }; }
      return { ok: false, error: 'no report for date', type, date: dash, recent, report: null, status: 404 };
    }
    const out = await rptGetOrCreate(env, type, dash, { refresh: !!refresh, source: 'explicit', dry: !!dry });
    out.resolved = 'date';
    return out;
  }

  /* 3) 특정 타임의 최신 — KV 에 있으면 그대로, 없으면 그 타임의 최근 발행 시각으로 생성 */
  if (!refresh && !dry) {
    const latest = await rptKVGet(env, `daily_report:latest:${type}`);
    if (latest && latest.ok) {
      const sv = rptServeReport(latest);
      return {
        ok: true, type, date: latest.date, resolved: 'latest-type', cached: true, pending: slot.pending, tookMs: 0, recent,
        report: sv, shareText: sv.shareText,
        message: slot.pending ? `${meta.label} 리포트는 ${meta.at}에 자동 발행돼요. 지금은 가장 최근 리포트를 보시는 거예요.` : '',
      };
    }
  }
  /* v4.8.5 · 저장된 리포트가 없으면 지어내지 않는다 — Cron 이 만든 그 타임 리포트만 보여 주고,
     그 외에는 발행 예정 안내. (예외: refresh=1 은 운영·백필용 강제 생성) */
  if (!refresh && !dry) {
    return {
      ok: false, pending: true, type, date: rptDash(slot.ymd), recent, report: null, status: 200,
      message: `${meta.label} 리포트는 ${meta.at}에 자동 발행돼요. 아직 이 타임 리포트가 없어요.`,
    };
  }
  const out = await rptGetOrCreate(env, type, slot.ymd, { refresh: true, source: 'explicit', dry: !!dry });
  out.resolved = 'slot';
  return out;
}

/* v1.9.24 · 코인 시가총액(KRW) — 무료·키 없음 소스 3곳을 순서대로 시도해 symbol→시총만 추려 10분 Edge 캐시
   ① CoinMarketCap 공개 data-api(KRW 직접) ② CoinGecko(워커 IP 429 잦음) ③ Coinpaprika(워커 IP 402) */
async function coinCapsFetch(url) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 12000);
  try {
    return await fetch(url, {
      signal: ctl.signal,
      headers: { 'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1', accept: 'application/json' },
    });
  } finally { clearTimeout(timer); }
}
async function coinCaps() {
  const caps = {}; let src = '', err = '';
  const put = (sym, cap) => { sym = String(sym || '').toUpperCase(); if (sym && cap > 0 && !(caps[sym] >= cap)) caps[sym] = Math.round(cap); };
  /* ① CoinMarketCap data-api */
  try {
    const r = await coinCapsFetch('https://api.coinmarketcap.com/data-api/v3/cryptocurrency/listing?start=1&limit=500&sortBy=market_cap&sortType=desc&convert=KRW&cryptoType=all&tagType=all&audited=false');
    if (r.ok) {
      const j = await r.json();
      const L = j && j.data && j.data.cryptoCurrencyList;
      if (Array.isArray(L)) for (const it of L) { const q = (it.quotes || []).find((x) => x.name === 'KRW') || (it.quotes || [])[0]; put(it.symbol, num(q && q.marketCap)); }
      if (Object.keys(caps).length) src = 'cmc';
    } else err += ' cmc ' + r.status;
  } catch (e) { err += ' cmc err'; }
  /* ② CoinGecko (KRW · 250×2) */
  if (!src) {
    try {
      for (const pg of [1, 2]) {
        const r = await coinCapsFetch('https://api.coingecko.com/api/v3/coins/markets?vs_currency=krw&order=market_cap_desc&per_page=250&page=' + pg + '&sparkline=false');
        if (!r.ok) { err += ' cg ' + r.status; break; }
        const arr = await r.json();
        if (Array.isArray(arr)) for (const c of arr) put(c && c.symbol, num(c && c.market_cap));
      }
      if (Object.keys(caps).length) src = 'coingecko';
    } catch (e) { err += ' cg err'; }
  }
  /* ③ Coinpaprika (KRW) */
  if (!src) {
    try {
      const r = await coinCapsFetch('https://api.coinpaprika.com/v1/tickers?quotes=KRW');
      if (r.ok) {
        const arr = await r.json();
        if (Array.isArray(arr)) for (const t of arr) put(t && t.symbol, num(t && t.quotes && t.quotes.KRW && t.quotes.KRW.market_cap));
        if (Object.keys(caps).length) src = 'coinpaprika';
      } else err += ' cp ' + r.status;
    } catch (e) { err += ' cp err'; }
  }
  const n = Object.keys(caps).length;
  return n ? { ok: true, at: Date.now(), n, src, caps } : { ok: false, error: err.trim() || 'empty' };
}

/* ═══════════════════════════════════════════════════════════════
   v1.9.25 · 🤝 코스피·코스닥 NXT(넥스트레이드) 시장 전체 거래대금 — /nxt/market
   · 넥스트레이드 공식 사이트 내부 API POST refreshMarketData.do (scLanguageSe=kor)
     — 브라우저 User-Agent + Referer + X-Requested-With 필수(비브라우저 UA·GET 은 403)
   · 값: stkVO.totalAccTrval(코스피) · ksqVO.totalAccTrval(코스닥) · totalVO.totalAccTrval(합계) — 원 단위
     NXT 프리(08:00~08:50)+메인(09:00~15:20)+애프터(15:40~20:00) 합산 · "NXT 정규시장 체결기준"
   · Edge Cache 30초(장외 180초) + 직전 성공값 폴백(stale) · 실패 시 가짜 숫자 없이 { ok:false }
   ═══════════════════════════════════════════════════════════════ */
const NXT_UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36';
function nxtOpenNow() {
  const p = kstParts();
  const dow = p.date.getUTCDay();
  if (dow === 0 || dow === 6) return false;
  return p.mins >= 480 && p.mins < 1200;   /* 08:00~20:00 KST — 프리·메인·애프터 */
}
function nxtPost(path, body) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 9000);
  return fetch('https://www.nextrade.co.kr' + path, {
    method: 'POST', signal: ctl.signal,
    headers: {
      'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
      accept: 'application/json, text/javascript, */*; q=0.01',
      'user-agent': NXT_UA,
      referer: 'https://www.nextrade.co.kr/main.do',
      origin: 'https://www.nextrade.co.kr',
      'x-requested-with': 'XMLHttpRequest',
    },
    body,
  }).finally(() => clearTimeout(timer));
}
async function nxtFetchMarket() {
  let r;
  try { r = await nxtPost('/menu/refreshMarketData.do', 'scLanguageSe=kor'); }
  catch (e) { return { ok: false, error: 'nxt fetch ' + String((e && e.message) || e).slice(0, 80) }; }
  const txt = await r.text().catch(() => '');
  if (!r.ok) return { ok: false, error: 'nxt http ' + r.status, status: r.status };
  let j = null;
  try { j = JSON.parse(txt); } catch (_) { return { ok: false, error: 'nxt parse' }; }
  const stk = (j && j.stkVO) || {}, ksq = (j && j.ksqVO) || {}, tot = (j && j.totalVO) || {}, cf = (j && j.currentFluc) || {};
  const k = num(stk.totalAccTrval), q = num(ksq.totalAccTrval), t = num(tot.totalAccTrval);
  if (!isFinite(k) || !isFinite(q) || k < 0 || q < 0) return { ok: false, error: 'nxt fields' };
  const dd = String(stk.nowDd || tot.nowDd || '').replace(/[^0-9]/g, '').slice(0, 8);
  const hhmm = String(stk.nowTime || tot.nowTime || '').replace(/[^0-9]/g, '').padStart(4, '0').slice(0, 4);
  return {
    ok: true, src: 'nxt', ts: Date.now(),
    kospi: { v: k, isu: Math.round(num(stk.totalIsuCnt) || 0) },
    kosdaq: { v: q, isu: Math.round(num(ksq.totalIsuCnt) || 0) },
    total: (isFinite(t) && t > 0) ? t : (k + q),
    dd, time: hhmm,
    creTime: String(cf.creTime || '').replace(/[^0-9]/g, '').slice(0, 6),
    allDt: String(cf.allDt || ''),
  };
}
async function nxtMarket() {
  const key = 'nxt_market_v1';
  const ttl = nxtOpenNow() ? 30000 : 180000;
  const fresh = await edgeGetJson(key, ttl);
  if (fresh && fresh.ok) return fresh;
  const d = await nxtFetchMarket();
  if (d && d.ok) { await edgePutJson(key, d, 900); return d; }
  const last = await edgeGetJsonAny(key);
  if (last && last.ok) return Object.assign({}, last, { stale: true, err: (d && d.error) || 'nxt fail' });
  return { ok: false, error: (d && d.error) || 'nxt unavailable', ts: Date.now() };
}
/* v1.9.25 · NXT 일별 확정 기록(마감 후) — 08:25 장전 리포트에서 전일 마감 확정 거래대금(프리+메인+애프터)용.
   일별 페이지는 시장(코스피/코스닥) 구분 없는 전체 합계만 준다. */
async function nxtDaily(endYmd) {
  const end = rptCompact(endYmd) || kstParts().ymd;
  const begin = rptShiftYmd(end, -14);
  const ck = 'nxt_daily_v1_' + end;
  const hit = await edgeGetJson(ck, 30 * 60 * 1000);
  if (hit && hit.ok) return hit;
  let r;
  try { r = await nxtPost('/dailyInfo/dailyInfoList.do', 'pageIndex=1&pageUnit=10&scBeginDe=' + begin + '&scEndDe=' + end + '&scSecuGroup=STOCK'); }
  catch (e) { return { ok: false, error: 'nxt daily fetch ' + String((e && e.message) || e).slice(0, 80) }; }
  const txt = await r.text().catch(() => '');
  if (!r.ok) return { ok: false, error: 'nxt daily http ' + r.status };
  let j = null; try { j = JSON.parse(txt); } catch (_) { return { ok: false, error: 'nxt daily parse' }; }
  const lst = (j && Array.isArray(j.dailyInfoList)) ? j.dailyInfoList : [];
  const row = lst.find((x) => x && /^\d{8}$/.test(String(x.aggDd || '')));
  if (!row) return { ok: false, error: 'nxt daily empty' };
  const d = {
    ok: true, src: 'nxt-daily', ts: Date.now(), dd: String(row.aggDd),
    pre: num(row.preAccTrval), main: num(row.mainAccTrval), aft: num(row.aftAccTrval),
    total: num(row.totalAccTrval), isu: Math.round(num(row.totalIsuCnt) || 0),
  };
  if (d.total > 0) await edgePutJson(ck, d, 1800);
  return d;
}
/* v1.9.33 · site 4.12.30 · NXT 일별 확정 기록 여러 날(최근 20거래일) — 일별 거래대금 스택 막대 차트용.
   dailyInfoList.do 의 pageUnit 으로 최근 영업일 rows 를 받아 [{d, pre, main, aft, total}] 로 돌려준다.
   · 시장(코스피/코스닥) 구분 없는 NXT 전체(프리+메인+애프터) 합계 · Edge Cache 10분 · KV 0회 */
async function nxtDailyList(n) {
  const cnt = Math.max(5, Math.min(25, n || 20));
  const today = kstParts().ymd;
  const begin = rptShiftYmd(today, -45);
  const ck = 'nxt_daily_v2_' + today + '_' + cnt;
  const hit = await edgeGetJson(ck, 10 * 60 * 1000);
  if (hit && hit.ok) return hit;
  let r;
  try { r = await nxtPost('/dailyInfo/dailyInfoList.do', 'pageIndex=1&pageUnit=' + cnt + '&scBeginDe=' + begin + '&scEndDe=' + today + '&scSecuGroup=STOCK'); }
  catch (e) { return { ok: false, error: 'nxt daily list fetch ' + String((e && e.message) || e).slice(0, 80) }; }
  const txt = await r.text().catch(() => '');
  if (!r.ok) return { ok: false, error: 'nxt daily list http ' + r.status };
  let j = null; try { j = JSON.parse(txt); } catch (_) { return { ok: false, error: 'nxt daily list parse' }; }
  const lst = (j && Array.isArray(j.dailyInfoList)) ? j.dailyInfoList : [];
  const rows = lst.filter((x) => x && /^\d{8}$/.test(String(x.aggDd || ''))).map((x) => ({
    d: String(x.aggDd), pre: num(x.preAccTrval), main: num(x.mainAccTrval), aft: num(x.aftAccTrval),
    total: num(x.totalAccTrval), isu: Math.round(num(x.totalIsuCnt) || 0),
  })).filter((x) => x.total > 0).sort((a, b) => (a.d < b.d ? -1 : 1));
  if (!rows.length) return { ok: false, error: 'nxt daily list empty' };
  const d = { ok: true, src: 'nxt-daily-list', ts: Date.now(), rows };
  await edgePutJson(ck, d, 600);
  return d;
}
/* v1.9.33 · site 4.12.30 · KIS 국내지수 일별 시세 차트(거래대금 포함) — 일별 거래대금 차트의 KRX 원천.
   inquire-daily-indexchartprice(FHKST03010200) output2: stck_bsop_date · bstp_nmix_prpr · acml_vol · acml_tr_pbmn(백만원)
   iscd: KOSPI='0001' · KOSDAQ='1001' · Edge Cache 2분(호출부 cachedJSON) · 실패하면 빈 rows + err */
async function kisIndexDaily(env, iscd, fromYmd, toYmd) {
  /* TR 은 FHKUP03500100 (업종기간별시세) — FHKST03010200 은 당일 분봉 조회라 일별이 1건만 온다 */
  const r = await kisGet(env, '/uapi/domestic-stock/v1/quotations/inquire-daily-indexchartprice', {
    FID_COND_MRKT_DIV_CODE: 'U', FID_INPUT_ISCD: iscd,
    FID_INPUT_DATE_1: fromYmd, FID_INPUT_DATE_2: toYmd, FID_PERIOD_DIV_CODE: 'D',
  }, 'FHKUP03500100', 12000);
  if (!r || r.status !== 200 || !r.json) return { rows: [], err: (r && (r.text || '').slice(0, 120)) || 'kis index daily fail' };
  const list = Array.isArray(r.json.output2) ? r.json.output2 : (Array.isArray(r.json.output1) ? r.json.output1 : []);
  const rows = list.map((o) => {
    const tvRaw = num(o.acml_tr_pbmn);
    const c = num(o.bstp_nmix_prpr != null ? o.bstp_nmix_prpr : o.stck_prpr);
    return { d: String(o.stck_bsop_date || ''), c,
      tv: tvRaw > 0 ? Math.round(tvRaw * 1e6) : null, v: num(o.acml_vol) };
  }).filter((x) => /^\d{8}$/.test(x.d));
  rows.sort((a, b) => (a.d < b.d ? -1 : 1));
  return { rows, msg: r.json.msg1 || '', err: rows.length ? '' : ('idx empty ' + String(r.json.msg_cd || '') + ' ' + String(r.json.msg1 || '')) };
}
/* v1.9.33 · site 4.12.30 · 일별 거래대금(KRX + NXT) — 최근 10~20거래일 · 가장 오래된 날 → 최신 날 오름차순.
   · KRX: KIS 국내지수 일별 시세 차트의 acml_tr_pbmn(백만원 → 원) — 코스피(0001)·코스닥(1001) 각각
   · NXT: nxtDailyList 전체(코스피+코스닥 구분 없음) — 없으면 nxtOk:false 로 정직하게 표시하고 KRX 만 그린다 */
async function turnoverDaily(env, days) {
  const n = Math.max(10, Math.min(20, days || 15));
  const today = kstParts().ymd;
  const fromYmd = rptShiftYmd(today, -40);
  const [mk, mq, nd] = await Promise.all([
    kisIndexDaily(env, '0001', fromYmd, today).catch(() => null),
    kisIndexDaily(env, '1001', fromYmd, today).catch(() => null),
    nxtDailyList(20).catch(() => null),
  ]);
  const map = new Map();
  const putRow = (rows, key) => {
    for (const r of (rows || [])) {
      if (!/^\d{8}$/.test(r.d)) continue;
      if (!map.has(r.d)) map.set(r.d, { d: r.d });
      if (isFinite(r.tv) && r.tv > 0) map.get(r.d)[key] = r.tv;
    }
  };
  putRow(mk && mk.rows, 'krxK'); putRow(mq && mq.rows, 'krxQ');
  for (const r of ((nd && nd.ok && nd.rows) || [])) {
    if (!map.has(r.d)) map.set(r.d, { d: r.d });
    if (r.total > 0) map.get(r.d).nxt = r.total;
  }
  const all = Array.from(map.values()).filter((o) => o.krxK || o.krxQ || o.nxt).sort((a, b) => (a.d < b.d ? -1 : 1));
  const outDays = all.slice(-n).map((o) => ({ d: o.d, krxK: o.krxK || null, krxQ: o.krxQ || null, nxt: o.nxt || null }));
  const ok = outDays.some((x) => x.krxK || x.krxQ);
  return {
    ok, src: 'kis+nxt', ts: Date.now(), nxtOk: !!(nd && nd.ok), nxtRows: (nd && nd.ok) ? nd.rows.length : 0,
    days: outDays, note: ok ? '' : ((mk && mk.err) || (mq && mq.err) || 'turnover empty'),
  };
}

/* ── 고속 프록시 화이트리스트 ── */
const ALLOW = new Set([
  'm.stock.naver.com', 'api.stock.naver.com', 'polling.finance.naver.com',
  'ac.stock.naver.com',
  'query1.finance.yahoo.com', 'query2.finance.yahoo.com',
  'quote.cnbc.com', 'webapi.cnbc.com', 'ts-api.cnbc.com', 'news.google.com',
  'api.upbit.com', 'api.bithumb.com', 'kr.investing.com',
  'api.coingecko.com', 'api.coinmarketcap.com', 'api.coinpaprika.com',   /* v1.9.24 · 코인 시총(시총순 정렬 · 10분 캐시) */
]);

/* ═══════════════════════════════════════════════════════════════
   v4.8.16 · 조용한 방문자 집계 (화면 비노출 · POST /visit · GET /visit)
   v4.8.31b · KV 다이어트 — 방문마다 KV 2키를 넣던 것을 인메모리 버퍼에 모아
     VISIT_FLUSH_GAP(45분)마다 단일 키 visit_v2 에 한 번만 병합 · 저장한다.
     (하루 최대 ~32회 1키 쓰기 → 무료 한도 1,000건의 3% 대)
   ─ visit_v2 = { v:2, days:{ YYYYMMDD:{date,uv,pv,seen[]} }, total:{uv,pv,seen[]}, at } (최근 14일)
   ─ 구버전 키(visit_total_v1 · visit_stats_v1:{YYYYMMDD})가 있으면 읽기 시 자동으로 옮겨 읽는다.
   ─ clientId 원문은 저장하지 않는다(해시만). 봇 UA 제외. 같은 clientId 30분 내 재방문은
     isolate 메모리로 걸러 UV 중복을 막는다. ═══════════════════════════════════════════════ */
const VISIT_DAY_PREFIX = 'visit_stats_v1:';
const VISIT_TOTAL_KEY = 'visit_total_v1';
const VISIT_BUNDLE_KEY = 'visit_v2';
const VISIT_BUNDLE_DAYS = 14;
const VISIT_SEEN_MAX = 800;
const VISIT_TOTAL_SEEN_MAX = 4000;
const VISIT_DEDUP_MS = 30 * 60 * 1000;
const VISIT_FLUSH_GAP = 45 * 60 * 1000;
const visitMem = new Map();
/* 인메모리 버퍼(globalThis — warm isolate 요청 사이에 공유) */
const visitBuf = globalThis.__mlVisitBuf || (globalThis.__mlVisitBuf = {
  days: new Map(),        // ymd → { pv, uvSet:Set }
  total: null,            // { pv, uvSet:Set }
  seenDay: new Map(),     // hash → ymd (같은 isolate 안에서 하루 UV 중복 방지)
  lastFlush: 0,
  flushing: false,
  kvCache: null,          // { t, b } — KV 번들 30초 메모리 캐시
});
const VBOT_UA = /(bot|crawler|spider|crawl|slurp|googlebot|bingbot|yandex|baiduspider|duckduckbot|facebookexternalhit|kakaotalk-scrap|telegrambot|slackbot|discordbot|embedly|pinterest|whatsapp|preview|headless|curl\/|wget\/|python-requests|axios|node-fetch|go-http-client|okhttp|monitor|uptime|bytespider|gptbot|claudebot|ccbot|applebot)/i;
function visitHash(cid) {
  return hash32('a:' + cid) + hash32('b:' + cid);
}
function visitBufDay(ymd) {
  let d = visitBuf.days.get(ymd);
  if (!d) { d = { pv: 0, uvSet: new Set() }; visitBuf.days.set(ymd, d); }
  return d;
}
function visitBufTotal() {
  if (!visitBuf.total) visitBuf.total = { pv: 0, uvSet: new Set() };
  return visitBuf.total;
}
/* KV(visit_v2 번들) 읽기 — 없으면 구버전 키에서 오늘·어제·누적을 옮겨 읽는다 */
async function visitBundle(env) {
  let b = null;
  try { b = env.KIS_KV ? await env.KIS_KV.get(VISIT_BUNDLE_KEY, 'json') : null; } catch (_) {}
  if (b && typeof b === 'object' && b.days && typeof b.days === 'object') {
    return { v: 2, days: b.days, total: b.total && typeof b.total === 'object' ? b.total : { uv: 0, pv: 0, seen: [] }, at: num(b.at) };
  }
  const days = {};
  if (env.KIS_KV) {
    const today = kstParts().ymd;
    for (const ymd of [shiftYmd(today, -1), today]) {
      let st = null;
      try { st = await env.KIS_KV.get(VISIT_DAY_PREFIX + ymd, 'json'); } catch (_) {}
      if (st && typeof st === 'object') days[ymd] = { date: ymd, uv: num(st.uv), pv: num(st.pv), seen: Array.isArray(st.seen) ? st.seen.slice() : [] };
    }
  }
  let tot = null;
  try { tot = env.KIS_KV ? await env.KIS_KV.get(VISIT_TOTAL_KEY, 'json') : null; } catch (_) {}
  return { v: 2, days, total: { uv: num(tot && tot.uv), pv: num(tot && tot.pv), seen: Array.isArray(tot && tot.seen) ? tot.seen.slice() : [] }, at: 0 };
}
async function visitBundleCached(env) {
  const now = Date.now();
  if (visitBuf.kvCache && now - visitBuf.kvCache.t < 30000) return visitBuf.kvCache.b;
  const b = await visitBundle(env);
  visitBuf.kvCache = { t: now, b };
  return b;
}
/* 버퍼 → KV 단일 키 병합·저장 (45분 간격, 동시 1회만) */
async function visitFlush(env, force) {
  if (!env.KIS_KV) return false;
  const buf = visitBuf;
  const now = Date.now();
  if (buf.flushing) return false;
  if (!force && now - buf.lastFlush < VISIT_FLUSH_GAP) return false;
  const pendDays = buf.days;
  const pendTotSrc = buf.total;
  if (!pendDays.size && !(pendTotSrc && pendTotSrc.pv > 0)) return false;
  buf.flushing = true;
  /* 지금 쌓인 것은 즉시 떼어놓고(flush 중 새로 들어온 방문은 새 버퍼로) */
  buf.days = new Map();
  buf.total = { pv: 0, uvSet: new Set() };
  const pendTot = pendTotSrc ? { pv: num(pendTotSrc.pv), uvSet: new Set(pendTotSrc.uvSet) } : null;
  try {
    const b = await visitBundle(env);
    for (const [ymd, d] of pendDays) {
      const D = b.days[ymd] && typeof b.days[ymd] === 'object' ? b.days[ymd] : { date: ymd, uv: 0, pv: 0, seen: [] };
      if (!Array.isArray(D.seen)) D.seen = [];
      D.date = ymd;
      D.pv = num(D.pv) + num(d.pv);
      for (const h of d.uvSet) {
        if (D.seen.indexOf(h) < 0) { D.uv = num(D.uv) + 1; D.seen.push(h); }
      }
      if (D.seen.length > VISIT_SEEN_MAX) D.seen = D.seen.slice(-VISIT_SEEN_MAX);
      D.at = now;
      b.days[ymd] = D;
    }
    const T = b.total && typeof b.total === 'object' ? b.total : { uv: 0, pv: 0, seen: [] };
    if (!Array.isArray(T.seen)) T.seen = [];
    if (pendTot) {
      T.pv = num(T.pv) + pendTot.pv;
      for (const h of pendTot.uvSet) {
        if (T.seen.indexOf(h) < 0) { T.uv = num(T.uv) + 1; T.seen.push(h); }
      }
      if (T.seen.length > VISIT_TOTAL_SEEN_MAX) T.seen = T.seen.slice(-VISIT_TOTAL_SEEN_MAX);
      T.at = now;
    }
    b.total = T;
    const keys = Object.keys(b.days).sort();
    while (keys.length > VISIT_BUNDLE_DAYS) delete b.days[keys.shift()];
    b.v = 2; b.at = now;
    await env.KIS_KV.put(VISIT_BUNDLE_KEY, JSON.stringify(b));
    buf.lastFlush = now;
    buf.kvCache = null;
    return true;
  } catch (_) {
    /* 실패하면 버퍼로 되돌린다(다음 flush 때 다시 시도) */
    for (const [ymd, d] of pendDays) {
      const cur = visitBufDay(ymd);
      cur.pv += num(d.pv);
      for (const h of d.uvSet) cur.uvSet.add(h);
    }
    if (pendTot) {
      const curT = visitBufTotal();
      curT.pv += pendTot.pv;
      for (const h of pendTot.uvSet) curT.uvSet.add(h);
    }
    return false;
  } finally {
    buf.flushing = false;
  }
}
async function visitRecord(env, body, ua) {
  if (VBOT_UA.test(ua || '')) return { ok: true, counted: false, bot: true };
  if (!env.KIS_KV) return { ok: false, error: 'kv unavailable' };
  const cid = String((body && body.clientId) || '').slice(0, 128).trim();
  if (!cid) return { ok: false, error: 'clientId required' };
  const p = kstParts();
  const today = p.ymd;
  const h = visitHash(cid);
  const now = Date.now();
  const mk = today + ':' + h;
  const prev = visitMem.get(mk);
  if (prev && now - prev < VISIT_DEDUP_MS) return { ok: true, counted: false, dedup: true };
  if (visitMem.size > 4000) {
    for (const [k, t] of visitMem) { if (now - t > VISIT_DEDUP_MS) visitMem.delete(k); }
    if (visitMem.size > 4000) visitMem.clear();
  }
  visitMem.set(mk, now);
  const D = visitBufDay(today);
  D.pv += 1;
  const firstToday = visitBuf.seenDay.get(h) !== today;
  if (firstToday) { visitBuf.seenDay.set(h, today); D.uvSet.add(h); }
  const T = visitBufTotal();
  T.pv += 1;
  if (firstToday) T.uvSet.add(h);
  if (visitBuf.seenDay.size > 20000) visitBuf.seenDay.clear();
  /* 45분마다 한 번만 KV 쓰기 — 그 사이 방문은 메모리 버퍼에만 쌓인다 */
  let flushed = false;
  if (now - visitBuf.lastFlush >= VISIT_FLUSH_GAP) flushed = await visitFlush(env, false).catch(() => false);
  return { ok: true, counted: true, flushed, today: { date: today, pv: num(D.pv), uv: D.uvSet.size } };
}
async function visitSummary(env) {
  const today = kstParts().ymd;
  const yday = shiftYmd(today, -1);
  const days = [];
  for (let i = 6; i >= 0; i--) days.push(shiftYmd(today, -i));
  let b = { days: {}, total: { uv: 0, pv: 0, seen: [] } };
  try { if (env.KIS_KV) b = await visitBundleCached(env); } catch (_) {}
  const dayOut = (ymd) => {
    const D = b.days && b.days[ymd] ? b.days[ymd] : null;
    const pend = visitBuf.days.get(ymd);
    let uv = num(D && D.uv), pv = num(D && D.pv);
    if (pend) {
      pv += num(pend.pv);
      const seen = Array.isArray(D && D.seen) ? D.seen : [];
      for (const h of pend.uvSet) if (seen.indexOf(h) < 0) uv += 1;
    }
    return { date: ymd, uv, pv };
  };
  const got = days.map(dayOut);
  const todaySt = got[got.length - 1];
  const ySt = dayOut(yday);
  const T = b.total && typeof b.total === 'object' ? b.total : { uv: 0, pv: 0, seen: [] };
  let tuv = num(T.uv), tpv = num(T.pv);
  if (visitBuf.total) {
    tpv += num(visitBuf.total.pv);
    const seen = Array.isArray(T.seen) ? T.seen : [];
    for (const h of visitBuf.total.uvSet) if (seen.indexOf(h) < 0) tuv += 1;
  }
  return {
    ok: true, ts: Date.now(),
    today: todaySt,
    yesterday: ySt,
    total: { uv: tuv, pv: tpv },
    recent7d: got,
  };
}

/* ═══════════════════════════════════════════════════════════════
   v1.10.21 · site 4.12.79 · 👥 방문자 집계 D1 실시간 저장 (2026-12-26 사용자 확정)
   ─ 배경: 기존 visit_v2 KV 번들은 VISIT_FLUSH_GAP(45분) 인메모리 버퍼에 모았다가 저장 →
     워커 재배포·isolate 교체·다른 PoP 접속 시 버퍼 방문자가 증발하고 #admin 합산과 어긋났다.
   ─ 해결: 이미 연결된 D1(env.DB · 무료 쓰기 100,000건/일)에 요청 즉시 저장, GET /visit 은 D1 직접 조회.
   ─ 테이블
     visit_daily(ymd TEXT PK, uv INTEGER NOT NULL DEFAULT 0, pv INTEGER NOT NULL DEFAULT 0, updated_at INTEGER NOT NULL)
     visit_seen(ymd TEXT NOT NULL, h TEXT NOT NULL, last_ts INTEGER NOT NULL, PRIMARY KEY (ymd, h))   당일 UV 판정 + 30분 PV dedup · 14일 초과는 handleScheduled 정리
     visit_total_seen(h TEXT PRIMARY KEY, first_ymd TEXT NOT NULL)
     visit_meta(k TEXT PRIMARY KEY, v INTEGER NOT NULL)   total_uv · total_pv · migrated_from_kv · migrated_at · base_uv · base_pv · seed_*
   ─ 1회 멱등 무손실 이관: KV visit_v2(내용) + 배포 직전 GET /visit 스냅샷(VISIT_MIGRATE_SEED · 버퍼분 포함)을 합쳐 시드.
     migrated_from_kv=1 이 있으면 다시 하지 않는다. KV visit_v2 는 백업으로 남겨 둔다(삭제 금지).
   ─ 기존 KV 함수(visitBundle·visitFlush·visitSummary)는 env.DB 가 없을 때 폴백으로만 쓰인다. ═══════════════════════════════════════════════ */
/* 배포 직전 GET /visit 스냅샷 — { ymd: 20261226, todayUv, todayPv, totalUv, totalPv } (deploy 스크립트가 채운다) */
const VISIT_MIGRATE_SEED = /*__VISIT_MIGRATE_SEED__*/{"ymd": 20261226, "todayUv": 79, "todayPv": 98, "totalUv": 2349, "totalPv": 3524};
let VISIT_D1_READY = false;
const VISIT_DDL = [
  'CREATE TABLE IF NOT EXISTS visit_daily (ymd TEXT PRIMARY KEY, uv INTEGER NOT NULL DEFAULT 0, pv INTEGER NOT NULL DEFAULT 0, updated_at INTEGER NOT NULL)',
  'CREATE TABLE IF NOT EXISTS visit_seen (ymd TEXT NOT NULL, h TEXT NOT NULL, last_ts INTEGER NOT NULL, PRIMARY KEY (ymd, h))',
  'CREATE TABLE IF NOT EXISTS visit_total_seen (h TEXT PRIMARY KEY, first_ymd TEXT NOT NULL)',
  'CREATE TABLE IF NOT EXISTS visit_meta (k TEXT PRIMARY KEY, v INTEGER NOT NULL)',
];
function visitSqlStr(s) { return "'" + String(s == null ? '' : s).replace(/'/g, "''").slice(0, 80) + "'"; }
function visitMultiInsert(table, cols, rows) {
  if (!rows.length) return '';
  const step = 200;   /* 한 문장에 200행 — D1 SQL 문장 길이(100KB) 안전 */
  const out = [];
  for (let i = 0; i < rows.length; i += step) {
    const vals = rows.slice(i, i + step).map((r) => '(' + r.map((v) => (typeof v === 'number' && isFinite(v) ? String(Math.round(v)) : visitSqlStr(v))).join(',') + ')').join(',');
    out.push('INSERT OR IGNORE INTO ' + table + ' (' + cols.join(',') + ') VALUES ' + vals);
  }
  return out;
}
/* KV visit_v2 + 배포 직전 스냅샷 시드 → D1 로 1회 멱등 이관 */
async function visitMigrateKvToD1(env) {
  let b = null;
  try { b = env.KIS_KV ? await env.KIS_KV.get(VISIT_BUNDLE_KEY, 'json') : null; } catch (_) { b = null; }
  const days = (b && b.days && typeof b.days === 'object') ? b.days : {};
  const tot = (b && b.total && typeof b.total === 'object') ? b.total : { uv: 0, pv: 0, seen: [] };
  const totSeen = Array.isArray(tot.seen) ? tot.seen.map(String) : [];
  const seed = VISIT_MIGRATE_SEED || {};
  const seedYmd = String(seed.ymd || '');
  const now = Date.now();
  const kvDays = Object.keys(days).sort();
  const dayRows = [];
  for (const ymd of kvDays) {
    const D = days[ymd] || {};
    dayRows.push([String(ymd), num(D.uv), num(D.pv), num(D.at) || now]);
  }
  const todaySeenKv = (seedYmd && days[seedYmd] && Array.isArray(days[seedYmd].seen)) ? days[seedYmd].seen.map(String) : [];
  /* 배포 직전 GET /visit 스냅샷에는 45분 버퍼(아직 KV 에 안 쓰인 방문자)가 포함돼 있다 → 그 차이만큼 패딩 해시로 채워 '한 명도 줄지 않게' */
  const padTotal = Math.max(0, num(seed.totalUv) - totSeen.length);
  const pad = [];
  for (let i = 0; i < padTotal; i++) pad.push('p' + (seedYmd || 'seed') + '_' + i);
  const padToday = pad.slice(0, Math.max(0, num(seed.todayUv) - todaySeenKv.length));
  /* first_ymd 추정 — KV days 의 seen 에 처음 나타난 날 */
  const firstOf = new Map();
  for (const ymd of kvDays) {
    const seen = (days[ymd] && Array.isArray(days[ymd].seen)) ? days[ymd].seen : [];
    for (const h of seen) if (!firstOf.has(String(h))) firstOf.set(String(h), String(ymd));
  }
  const totalRows = totSeen.map((h) => [h, firstOf.get(h) || kvDays[0] || '00000000']);
  for (const h of pad) totalRows.push([h, seedYmd || '00000000']);
  const todayRows = [];
  const todaySet = new Set();
  for (const h of todaySeenKv) { if (!todaySet.has(h)) { todaySet.add(h); todayRows.push([seedYmd || shiftYmd(kstParts().ymd, 0), h, now]); } }
  for (const h of padToday) { if (!todaySet.has(h)) { todaySet.add(h); todayRows.push([seedYmd || shiftYmd(kstParts().ymd, 0), h, now]); } }
  const seedDayRow = seedYmd ? [seedYmd, num(seed.todayUv), num(seed.todayPv), now] : null;
  if (seedDayRow) {
    const i = dayRows.findIndex((r) => r[0] === seedYmd);
    if (i >= 0) dayRows[i] = seedDayRow; else dayRows.push(seedDayRow);
  }
  const stmts = [];
  /* daily — 교체(멱등) */
  if (dayRows.length) {
    stmts.push('INSERT OR REPLACE INTO visit_daily (ymd,uv,pv,updated_at) VALUES ' +
      dayRows.map((r) => '(' + visitSqlStr(r[0]) + ',' + Math.round(num(r[1])) + ',' + Math.round(num(r[2])) + ',' + Math.round(num(r[3])) + ')').join(','));
  }
  const seenSql = visitMultiInsert('visit_seen', ['ymd', 'h', 'last_ts'], todayRows);
  for (const s of seenSql) stmts.push(s);
  const totSql = visitMultiInsert('visit_total_seen', ['h', 'first_ymd'], totalRows);
  for (const s of totSql) stmts.push(s);
  const meta = [
    ['total_uv', Math.round(num(seed.totalUv) || totSeen.length)],
    ['total_pv', Math.round(num(seed.totalPv) || num(tot.pv))],
    ['base_uv', totSeen.length], ['base_pv', Math.round(num(tot.pv))],
    ['migrated_from_kv', 1], ['migrated_at', now],
    ['seed_ymd', Math.round(num(seedYmd))], ['seed_uv', Math.round(num(seed.totalUv))], ['seed_pv', Math.round(num(seed.totalPv))],
  ];
  stmts.push('INSERT OR REPLACE INTO visit_meta (k,v) VALUES ' + meta.map(([k, v]) => '(' + visitSqlStr(k) + ',' + Math.round(v) + ')').join(','));
  /* D1 무료 쿼리 한도(요청당 50) 안에 넉넉히 — 12~15문장을 batch 하나로 */
  await env.DB.batch(stmts.map((s) => env.DB.prepare(s)));
  return { days: dayRows.length, todaySeen: todayRows.length, totalSeen: totalRows.length, pad: pad.length };
}
async function visitD1Init(env) {
  if (!env.DB) return false;
  if (VISIT_D1_READY) return true;
  try {
    await env.DB.batch(VISIT_DDL.map((s) => env.DB.prepare(s)));
    const fl = await env.DB.prepare("SELECT v FROM visit_meta WHERE k='migrated_from_kv'").first();
    if (!fl) await visitMigrateKvToD1(env);
    VISIT_D1_READY = true;
    return true;
  } catch (_) { return false; }
}
/* POST /visit — 요청 즉시 D1 저장 (봇 UA 제외 · 같은 사람 30분 내 재방문은 PV dedup) */
async function visitRecordD1(env, body, ua) {
  if (VBOT_UA.test(ua || '')) return { ok: true, counted: false, bot: true };
  if (!env.DB) return visitRecord(env, body, ua);
  if (!(await visitD1Init(env))) return { ok: false, error: 'storage unavailable' };
  const cid = String((body && body.clientId) || '').slice(0, 128).trim();
  if (!cid) return { ok: false, error: 'clientId required' };
  const today = kstParts().ymd;
  const h = visitHash(cid);
  const now = Date.now();
  const prev = await env.DB.prepare('SELECT last_ts FROM visit_seen WHERE ymd=?1 AND h=?2').bind(today, h).first();
  if (prev && now - num(prev.last_ts) < VISIT_DEDUP_MS) return { ok: true, counted: false, dedup: true, store: 'd1' };
  const isNewDay = !prev;
  const totRow = await env.DB.prepare('SELECT h FROM visit_total_seen WHERE h=?1').bind(h).first();
  const isNewTotal = !totRow;
  const stmts = [
    env.DB.prepare('INSERT INTO visit_seen (ymd,h,last_ts) VALUES (?1,?2,?3) ON CONFLICT(ymd,h) DO UPDATE SET last_ts=?3').bind(today, h, now),
    env.DB.prepare('INSERT OR IGNORE INTO visit_total_seen (h,first_ymd) VALUES (?1,?2)').bind(h, today),
    env.DB.prepare('INSERT INTO visit_daily (ymd,uv,pv,updated_at) VALUES (?1,?2,?3,?4) ON CONFLICT(ymd) DO UPDATE SET uv=uv+?2, pv=pv+?3, updated_at=?4').bind(today, isNewDay ? 1 : 0, 1, now),
    env.DB.prepare("UPDATE visit_meta SET v=v+1 WHERE k='total_pv'"),
  ];
  if (isNewTotal) stmts.push(env.DB.prepare("UPDATE visit_meta SET v=v+1 WHERE k='total_uv'"));
  await env.DB.batch(stmts);
  return { ok: true, counted: true, store: 'd1', today: { date: today } };
}
/* GET /visit — D1 직접 조회 (기존 스키마 ok/ts/today/yesterday/total/recent7d 100% 유지 · #admin 호환 · src:'d1') */
async function visitSummaryD1(env) {
  if (!env.DB) return visitSummary(env);
  if (!(await visitD1Init(env))) return visitSummary(env);
  const today = kstParts().ymd;
  const yday = shiftYmd(today, -1);
  const days = [];
  for (let i = 6; i >= 0; i--) days.push(shiftYmd(today, -i));
  let rows = [], meta = [];
  try {
    const r1 = await env.DB.prepare('SELECT ymd, uv, pv FROM visit_daily WHERE ymd >= ?1').bind(days[0]).all();
    rows = (r1 && r1.results) || [];
    const r2 = await env.DB.prepare("SELECT k, v FROM visit_meta WHERE k IN ('total_uv','total_pv')").all();
    meta = (r2 && r2.results) || [];
  } catch (_) { return visitSummary(env); }
  const byDay = {};
  for (const r of rows) byDay[String(r.ymd)] = { uv: num(r.uv), pv: num(r.pv) };
  const got = days.map((d) => ({ date: d, uv: (byDay[d] && byDay[d].uv) || 0, pv: (byDay[d] && byDay[d].pv) || 0 }));
  const todaySt = got[got.length - 1];
  const ySt = byDay[yday] ? { date: yday, uv: byDay[yday].uv, pv: byDay[yday].pv } : { date: yday, uv: 0, pv: 0 };
  const mm = {};
  for (const r of meta) mm[String(r.k)] = num(r.v);
  return {
    ok: true, ts: Date.now(), src: 'd1',
    today: todaySt,
    yesterday: ySt,
    total: { uv: mm.total_uv || 0, pv: mm.total_pv || 0 },
    recent7d: got,
  };
}
/* handleScheduled — 14일 지난 visit_seen 정리 (visit_seen 은 당일 UV 판정·30분 dedup 전용) */
async function visitD1Cleanup(env) {
  if (!env.DB) return 0;
  try {
    const cutoff = shiftYmd(kstParts().ymd, -14);
    const r = await env.DB.prepare('DELETE FROM visit_seen WHERE ymd < ?1').bind(cutoff).run();
    return (r && r.meta && r.meta.changes) || 0;
  } catch (_) { return 0; }
}

/* ═══════════════════════════════════════════════════════════════
   v4.9.2 · 💥 BTC·ETH 4대 거래소 종합 청산맵 — GET /crypto/liq
   ─ 소스1: liquidation.lol 공개 API (Binance·OKX·Bybit·Bitget 공개 스트림 종합)
     · /api/stats           1h/4h/24h 4대 거래소 롱·숏 청산 총액·건수
     · /api/liq/latest      최근 강제청산 내역 (거래소별 최신 100건)
     · /api/history/treemap?window=1h|24h  코인별 롱·숏 금액
     · /api/history/table   코인별 1h/6h/24h 금액
     · /api/history?bucket=5m  최근 24h 5분 버킷 (롱·숏 금액 합산)
   ─ 소스2: OKX 5분 롱숏비율(long-short-account-ratio) · Bitget 미결제약정(open-interest)
   ─ 현재가: OKX SWAP ticker → Bitget ticker → Coinbase 현물 → 최근 청산 체결가 폴백
   ─ 가격대별 버킷: 실제 최근 강제청산을 현재가 기준 ±10% · 0.5% 구간으로 집계
   ─ 레버리지 추정: 현재가 + OKX 롱숏비율 + Bitget OI 로 10x/25x/50x/100x 롱·숏 추정
   ─ 캐시: 전부 Edge Cache + 전역 메모리 (5~10초, KV 쓰기 0) · 실패 시 직전 성공본
   ═══════════════════════════════════════════════════════════════ */
const LIQ_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';
const LIQ_SYMS = ['BTC', 'ETH'];
const LIQ_BUCKET = { rangePct: 10, stepPct: 0.5 };
/* 유지보수(MM) 0.5% 가정 · 레버리지별 OI 분포 가중치(가정) — 추정 구간은 참고값 */
const LIQ_EST = { mm: 0.005, weights: { 10: 0.15, 25: 0.25, 50: 0.30, 100: 0.30 } };

async function liqFetch(url, ms) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), ms || 8000);
  try {
    const r = await fetch(url, { signal: ctl.signal, headers: { 'user-agent': LIQ_UA, accept: 'application/json' } });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return await r.json();
  } finally { clearTimeout(timer); }
}
/* Edge Cache + 전역 메모리 캐시 — d.ts 기준 TTL, 실패하면 직전 성공본(stale) */
async function liqCache(key, ttlMs, keepSec, fn) {
  const hit = await edgeGetJson(key, ttlMs);
  if (hit != null) return hit;
  try {
    const d = await fn();
    if (d != null) {
      const out = Object.assign({ ts: Date.now() }, d);
      await edgePutJson(key, out, keepSec || 60);
      return out;
    }
  } catch (_) {
    const stale = await edgeGetJsonAny(key);
    if (stale != null) return Object.assign({}, stale, { stale: true });
  }
  return null;
}

function liqStats() {
  return liqCache('liq:stats:v1', 6000, 30, async () => {
    const j = await liqFetch('https://liquidation.lol/api/stats');
    if (!j || !j.ok || !j.data) throw new Error('stats empty');
    const d = j.data;
    const norm = (w) => (w ? { totalUsd: num(w.totalUsd), count: num(w.count), longs: num(w.longs), shorts: num(w.shorts), biggest: num(w.biggest) } : null);
    return { ok: true, lastUpdate: num(d.lastUpdate), src: String(d.source || ''), w1h: norm(d['1h']), w4h: norm(d['4h']), w24h: norm(d['24h']) };
  });
}

function liqLatest() {
  return liqCache('liq:latest:v1', 5000, 30, async () => {
    const j = await liqFetch('https://liquidation.lol/api/liq/latest');
    if (!j || !j.ok || !Array.isArray(j.data)) throw new Error('latest empty');
    const rows = [];
    for (const x of j.data) {
      const sym = String(x.symbol || '');
      let a = '';
      if (/^BTC/.test(sym) && !/^BTCDOM/i.test(sym)) a = 'BTC';
      else if (/^ETH/.test(sym) && !/^ETHDOM/i.test(sym)) a = 'ETH';
      if (!a) continue;
      const price = num(x.price), usd = num(x.usd);
      if (!(price > 0) || !(usd > 0)) continue;
      rows.push({
        id: String(x.id || ''), ex: String(x.exchange || ''), a, sym,
        side: String(x.side || '').toUpperCase() === 'SHORT' ? 'SHORT' : 'LONG',
        usd, price, qty: num(x.quantity), t: num(x.time),
      });
    }
    rows.sort((a, b) => b.t - a.t);
    return { ok: true, rows: rows.slice(0, 300) };
  });
}

function liqTreemap(win) {
  return liqCache('liq:treemap:' + win + ':v1', 60000, 120, async () => {
    const j = await liqFetch('https://liquidation.lol/api/history/treemap?window=' + win);
    if (!j || !j.ok || !Array.isArray(j.coins)) throw new Error('treemap empty');
    const coins = {};
    for (const c of j.coins) {
      const s = String(c.sym || '').toUpperCase();
      if (s === 'BTC' || s === 'ETH') coins[s] = { usd: num(c.usd), longUsd: num(c.long_usd), shortUsd: num(c.short_usd), cnt: num(c.cnt) };
    }
    return { ok: true, coins };
  });
}

function liqTable() {
  return liqCache('liq:table:v1', 120000, 300, async () => {
    const j = await liqFetch('https://liquidation.lol/api/history/table?top=12');
    if (!j || !j.ok || !Array.isArray(j.coins)) throw new Error('table empty');
    const coins = {};
    for (const c of j.coins) {
      const s = String(c.sym || '').toUpperCase();
      if (s === 'BTC' || s === 'ETH') coins[s] = { usd1h: num(c.usd_1h), usd6h: num(c.usd_6h), usd24h: num(c.usd_24h), usd30d: num(c.usd_30d) };
    }
    return { ok: true, coins };
  });
}

function liqHist5m() {
  return liqCache('liq:hist5m:v1', 30000, 120, async () => {
    const from = Date.now() - 24 * 3600 * 1000;
    const j = await liqFetch('https://liquidation.lol/api/history?bucket=5m&from=' + from);
    if (!j || !j.ok || !Array.isArray(j.data) || !j.data.length) throw new Error('hist empty');
    const rows = j.data.map((r) => ({ t: num(r.t), l: num(r.long_usd), s: num(r.short_usd), c: num(r.cnt) })).filter((r) => r.t > 0).sort((a, b) => a.t - b.t);
    const lastT = rows[rows.length - 1].t;
    const sum = (ms) => {
      let l = 0, s = 0, c = 0;
      for (const r of rows) if (r.t > lastT - ms) { l += r.l; s += r.s; c += r.c; }
      return { longUsd: l, shortUsd: s, totalUsd: l + s, count: c };
    };
    return { ok: true, lastT, w1h: sum(3600e3), w4h: sum(4 * 3600e3), w24h: sum(24 * 3600e3) };
  });
}

function okxRatio(sym) {
  return liqCache('liq:okxratio:' + sym + ':v1', 30000, 120, async () => {
    const j = await liqFetch('https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio?ccy=' + sym + '&period=5m');
    if (!j || String(j.code) !== '0' || !Array.isArray(j.data) || !j.data.length) throw new Error('okx ratio empty');
    const a = j.data[0] || [], b = j.data[1] || [];
    return { ok: true, v: num(a[1]), ts: num(a[0]), prev: num(b[1]), src: 'OKX', window: '5m' };
  });
}

/* 미결제약정(OI) — 1순위 Bitget USDT 무기한 · 2순위 OKX SWAP(oiCcy=기초자산, oiUsd=달러) */
function cryptoOI(sym) {
  return liqCache('liq:oi:' + sym + ':v1', 8000, 60, async () => {
    try {
      const j = await liqFetch('https://api.bitget.com/api/v2/mix/market/open-interest?symbol=' + sym + 'USDT&productType=usdt-futures');
      const row = j && j.data && j.data.openInterestList && j.data.openInterestList[0];
      if (String(j && j.code) === '00000' && row && num(row.size) > 0) {
        return { ok: true, contracts: num(row.size), usdDirect: 0, ts: num(j.data.ts) || Date.now(), src: 'Bitget' };
      }
    } catch (_) {}
    try {
      const j = await liqFetch('https://www.okx.com/api/v5/public/open-interest?instType=SWAP&instId=' + sym + '-USDT-SWAP');
      const d = j && j.data && j.data[0];
      if (String(j && j.code) === '0' && d && num(d.oiCcy) > 0) {
        return { ok: true, contracts: num(d.oiCcy), usdDirect: num(d.oiUsd) || 0, ts: num(d.ts) || Date.now(), src: 'OKX' };
      }
    } catch (_) {}
    throw new Error('oi empty');
  });
}

function cryptoPrice(sym) {
  return liqCache('liq:price:' + sym + ':v1', 5000, 30, async () => {
    /* 1순위 OKX SWAP 종가 */
    try {
      const j = await liqFetch('https://www.okx.com/api/v5/market/ticker?instId=' + sym + '-USDT-SWAP');
      const d = j && j.data && j.data[0];
      if (String(j && j.code) === '0' && d && num(d.last) > 0) {
        const last = num(d.last), open = num(d.open24h);
        return { ok: true, price: last, open24h: open, chg24h: open > 0 ? (last / open - 1) * 100 : null,
          high24h: num(d.high24h), low24h: num(d.low24h), ts: num(d.ts) || Date.now(), src: 'OKX' };
      }
    } catch (_) {}
    /* 2순위 Bitget USDT 무기한 ticker */
    try {
      const j = await liqFetch('https://api.bitget.com/api/v2/mix/market/ticker?symbol=' + sym + 'USDT&productType=usdt-futures');
      const d = j && j.data && j.data[0];
      if (String(j && j.code) === '00000' && d && num(d.lastPr) > 0) {
        const last = num(d.lastPr), open = num(d.open24h);
        return { ok: true, price: last, open24h: open, chg24h: open > 0 ? (last / open - 1) * 100 : num(d.change24h) * 100,
          high24h: num(d.high24h), low24h: num(d.low24h), ts: num(d.ts) || Date.now(), src: 'Bitget' };
      }
    } catch (_) {}
    /* 3순위 Coinbase 현물 USD 통계 */
    try {
      const j = await liqFetch('https://api.exchange.coinbase.com/products/' + sym + '-USD/stats');
      if (j && num(j.last) > 0) {
        const last = num(j.last), open = num(j.open);
        return { ok: true, price: last, open24h: open, chg24h: open > 0 ? (last / open - 1) * 100 : null,
          high24h: num(j.high), low24h: num(j.low), ts: Date.now(), src: 'Coinbase' };
      }
    } catch (_) {}
    throw new Error('price empty');
  });
}

/* 실제 최근 강제청산 → 현재가 기준 ±10% · 0.5% 가격 구간(버킷) 집계 */
function liqBuildBuckets(rows, price) {
  const rangePct = LIQ_BUCKET.rangePct, stepPct = LIQ_BUCKET.stepPct;
  const n = Math.round((rangePct * 2) / stepPct);
  const bins = [];
  for (let i = 0; i < n; i++) {
    const lo = -rangePct + i * stepPct, hi = lo + stepPct;
    const pLo = price * (1 + lo / 100), pHi = price * (1 + hi / 100);
    bins.push({
      i, loPct: +lo.toFixed(2), hiPct: +hi.toFixed(2), pct: +(lo + stepPct / 2).toFixed(2),
      from: +pLo.toFixed(2), to: +pHi.toFixed(2), mid: +((pLo + pHi) / 2).toFixed(2),
      longUsd: 0, shortUsd: 0, longCnt: 0, shortCnt: 0, usd: 0, count: 0, side: '',
    });
  }
  let used = 0, usedUsd = 0, minT = 0, maxT = 0;
  for (const r of rows) {
    const rel = ((r.price - price) / price) * 100;
    if (rel < -rangePct || rel >= rangePct) continue;
    const idx = Math.min(n - 1, Math.max(0, Math.floor((rel + rangePct) / stepPct)));
    const b = bins[idx];
    if (r.side === 'SHORT') { b.shortUsd += r.usd; b.shortCnt += 1; } else { b.longUsd += r.usd; b.longCnt += 1; }
    used += 1; usedUsd += r.usd;
    if (!minT || r.t < minT) minT = r.t;
    if (r.t > maxT) maxT = r.t;
  }
  for (const b of bins) {
    b.usd = +(b.longUsd + b.shortUsd).toFixed(2);
    b.count = b.longCnt + b.shortCnt;
    b.side = b.usd > 0 ? (b.shortUsd >= b.longUsd ? 'SHORT' : 'LONG') : '';
    b.longUsd = +b.longUsd.toFixed(2); b.shortUsd = +b.shortUsd.toFixed(2);
  }
  const top = bins.filter((b) => b.usd > 0).sort((a, b) => b.usd - a.usd).slice(0, 5)
    .map((b) => ({ i: b.i, loPct: b.loPct, hiPct: b.hiPct, from: b.from, to: b.to, side: b.side, usd: b.usd, count: b.count, longUsd: b.longUsd, shortUsd: b.shortUsd }));
  return { rangePct, stepPct, rows: bins, top, recent: { count: used, usd: +usedUsd.toFixed(2), fromTs: minT, toTs: maxT } };
}

/* 현재가 + 롱숏비율 + 미결제약정 → 레버리지별 추정 청산 구간 (참고값) */
function liqEstimate(price, oi, ratio) {
  const r = ratio && ratio.v > 0 ? ratio.v : null;
  const longShare = r != null ? r / (1 + r) : 0.5;
  const shortShare = 1 - longShare;
  const oiUsd = oi && oi.contracts > 0 ? oi.contracts * price : 0;
  const mm = LIQ_EST.mm;
  const rows = [100, 50, 25, 10].map((lev) => {
    const dist = (1 / lev) - mm;
    const w = LIQ_EST.weights[lev] || 0;
    return {
      lev, weight: w,
      longPct: +(-dist * 100).toFixed(2), longPx: +(price * (1 - dist)).toFixed(2),
      shortPct: +(dist * 100).toFixed(2), shortPx: +(price * (1 + dist)).toFixed(2),
      longUsd: Math.round(oiUsd * longShare * w), shortUsd: Math.round(oiUsd * shortShare * w),
    };
  });
  return { ok: oiUsd > 0, mm, weights: LIQ_EST.weights, ratio: r, longShare: +longShare.toFixed(4), shortShare: +shortShare.toFixed(4), oiUsd: Math.round(oiUsd), rows };
}

async function cryptoLiq() {
  const [stats, latest, hist, table, tm1h, tm24h, pxB, pxE, ratB, ratE, oiB, oiE] = await Promise.all([
    liqStats(), liqLatest(), liqHist5m(), liqTable(),
    liqTreemap('1h'), liqTreemap('24h'),
    cryptoPrice('BTC'), cryptoPrice('ETH'),
    okxRatio('BTC'), okxRatio('ETH'),
    cryptoOI('BTC'), cryptoOI('ETH'),
  ]);
  if (!stats && !latest) return { ok: false, error: 'liquidation sources unavailable', ts: Date.now() };
  const now = Date.now();
  const mkt = (st, hs) => {
    const x = st || {};
    return {
      totalUsd: num(x.totalUsd) || (hs ? hs.totalUsd : 0),
      count: num(x.count) || (hs ? hs.count : 0),
      longs: num(x.longs) || null, shorts: num(x.shorts) || null,
      biggest: num(x.biggest) || 0,
      longUsd: hs ? +hs.longUsd.toFixed(2) : null,
      shortUsd: hs ? +hs.shortUsd.toFixed(2) : null,
    };
  };
  const market = {
    lastUpdate: stats ? stats.lastUpdate : 0,
    w1h: mkt(stats && stats.w1h, hist && hist.w1h),
    w4h: mkt(stats && stats.w4h, hist && hist.w4h),
    w24h: mkt(stats && stats.w24h, hist && hist.w24h),
  };
  const allRows = (latest && latest.rows) || [];
  const prices = { BTC: pxB, ETH: pxE };
  const ratios = { BTC: ratB, ETH: ratE };
  const ois = { BTC: oiB, ETH: oiE };
  const assets = {};
  for (const sym of LIQ_SYMS) {
    const px = prices[sym];
    const own = allRows.filter((r) => r.a === sym);
    let price = px && px.price > 0 ? px.price : 0;
    let priceSrc = px ? px.src : '';
    if (!(price > 0) && own.length) {
      /* 최후 폴백: 최근 청산 체결가 중앙값(이상치 한 건에 흔들리지 않게) */
      const ps = own.slice(0, 21).map((r) => r.price).sort((a, b) => a - b);
      price = ps[Math.floor(ps.length / 2)];
      priceSrc = '최근 청산 체결가';
    }
    const buckets = price > 0 ? liqBuildBuckets(own, price) : { rangePct: LIQ_BUCKET.rangePct, stepPct: LIQ_BUCKET.stepPct, rows: [], top: [], recent: { count: 0, usd: 0 } };
    const oi = ois[sym], ratio = ratios[sym];
    const est = price > 0 ? liqEstimate(price, oi, ratio) : { ok: false, rows: [] };
    const t1 = tm1h && tm1h.coins && tm1h.coins[sym];
    const t24 = tm24h && tm24h.coins && tm24h.coins[sym];
    const tb = table && table.coins && table.coins[sym];
    assets[sym] = {
      sym, price: +Number(price).toFixed(2), priceSrc, priceStale: !!(px && px.stale),
      chg24h: px && px.chg24h != null ? +Number(px.chg24h).toFixed(2) : null,
      high24h: px ? px.high24h : null, low24h: px ? px.low24h : null,
      ratio: ratio ? { v: ratio.v, prev: ratio.prev, ts: ratio.ts, window: ratio.window, src: ratio.src } : null,
      oi: oi ? { contracts: oi.contracts, usd: Math.round(oi.usdDirect > 0 ? oi.usdDirect : oi.contracts * price), ts: oi.ts, src: oi.src } : null,
      win: {
        '1h': t1 ? { usd: t1.usd, longUsd: t1.longUsd, shortUsd: t1.shortUsd, cnt: t1.cnt }
          : (tb ? { usd: tb.usd1h, longUsd: null, shortUsd: null, cnt: null } : null),
        '6h': tb ? { usd: tb.usd6h } : null,
        '24h': t24 ? { usd: t24.usd, longUsd: t24.longUsd, shortUsd: t24.shortUsd, cnt: t24.cnt }
          : (tb ? { usd: tb.usd24h, longUsd: null, shortUsd: null, cnt: null } : null),
      },
      buckets, est,
      feed: own.slice(0, 60),
    };
  }
  return {
    ok: true, ts: now, v: '4.9.2',
    source: 'Binance·Bybit·OKX·Bitget 4대 거래소 공개 스트림 종합 (liquidation.lol)',
    market, assets,
    feed: allRows.slice(0, 80),
    stale: { stats: !!(stats && stats.stale), latest: !!(latest && latest.stale), hist: !!(hist && hist.stale) },
  };
}

/* ═══════════════════════════════════════════════════════════════
   v4.9.8 · 💥 코인글래스 스타일 청산 히트맵 — GET /crypto/liq-heatmap?sym=BTC|ETH&tf=24h|3d|7d|1d|1w|1m
   ─ v4.9.9m · 거래소 종합 청산맵: OKX · Gate · Bitget 3대 거래소 무기한 선물 캔들을 '병렬'로 받아(각 5초 타임아웃 · 실패한 거래소는 건너뜀)
       각 거래소 캔들 거래대금(USD)을 같은 시간 버킷에 합산한 '종합 거래대금'으로 160구간 매트릭스를 계산한다.
       기준 캔들(OHLC·차트 봉)은 OKX → Gate → Bitget 우선순위 · 셋 다 실패하면 Coinbase 폴백 · 응답 exchanges 에 실제 합산된 거래소 목록
   ─ 캔들: OKX 무기한 캔들(15m×96 / 30m×144 / 1H×168 / 1D×90 / 1W×52 / 1M×36) + Gate + Bitget → 합산(종합)
   ─ 히트맵: 시간 × 가격(160구간) 매트릭스. 과거→현재 캔들 순회
       1) sweep — 현재 캔들의 [저가, 고가] 안을 지나간 기존 청산 띠는 강하게 감쇠(×0.08)
       2) 현재 캔들 거래대금(volCcyQuote, USD) × 레버리지 가중치로 롱/숏 신규 포지션 추정 →
          청산가 long = p·(1 − 1/lev + mm), short = p·(1 + 1/lev − mm) 버킷에 가우시안(±2칸) 누적
       3) 실제 최근 강제청산(liqLatest)이 있으면 해당 시점·가격 버킷에 보정
       4) 0~255 루트 스케일(base64) 압축 — 프론트: 색=(byte/255), USD=maxUsd·(byte/255)²
   ─ v4.9.9f · 일봉(1d)·주봉(1w)·월봉(1m) 추가 + 세로 가격 구간 96 → 160버킷(약 1.7배 세분화)
       · 1d OKX bar=1D × 90봉(약 3개월) · Edge Cache 120초
       · 1w OKX bar=1W × 52봉(약 1년)   · Edge Cache 300초
       · 1m OKX bar=1M × 36봉(약 3년)   · Edge Cache 600초
       · 긴 봉은 반감기도 봉 길이에 맞춰 늘리고(1d 30일 · 1w 26주 · 1m 18개월),
         레버리지 티어를 100x/50x/25x/15x/10x/5x/3x 로 분산 — 1w·1m 은 낮은 레버리지(5x~25x)에 더 넓게
   ─ 캐시: liqCache(Edge Cache + 전역 메모리 · KV 쓰기 0) — 24h 30초 / 3d 60초 / 7d·1d 120초 / 1w 300초 / 1m 600초
   ─ v4.9.9p · 분봉/시간봉 추가 — 5m(5m×96 = 최근 8시간 · ttl 30초) · 15m(15m×96 = 최근 24시간 · ttl 30초)
       · 1h(1H×96 = 최근 4일 · ttl 60초) · 기존 거래소 종합 합산·실청산 보정·160구간 로직 그대로 재사용
   ─ v4.9.9q · 기도 시드 PRAYER_SEED_VER v499q — 날것 닉네임 60%↑ · 일상 잡담 글 50% 가까이
   ═══════════════════════════════════════════════════════════════ */
const LH_TF = {
  /* v4.12.80 · 종목 차트와 같은 분봉 드롭다운용 — 1분·3분·30분·120분·240분 추가 (기존 '1m'=월봉과 충돌 피해 별도 키) */
  '1min':  { bar: '1m',  bg: '1m',  gate: '1m',  cb: 60,   limit: 96,  stepMs: 60 * 1000,            ttl: 30000,  keep: 900  },
  '3min':  { bar: '3m',  bg: '3m',  gate: 0,     cb: 0,    limit: 96,  stepMs: 3 * 60 * 1000,        ttl: 30000,  keep: 900  },
  '5m':  { bar: '5m',  bg: '5m',  gate: '5m',  cb: 300,   limit: 96,  stepMs: 5 * 60 * 1000,         ttl: 30000,  keep: 900  },
  '15m': { bar: '15m', bg: '15m', gate: '15m', cb: 900,   limit: 96,  stepMs: 15 * 60 * 1000,        ttl: 30000,  keep: 900  },
  '30min': { bar: '30m', bg: '30m', gate: '30m', cb: 900,  limit: 96,  stepMs: 30 * 60 * 1000,       ttl: 30000,  keep: 900  },
  '1h':  { bar: '1H',  bg: '1H',  gate: '1h',  cb: 3600,  limit: 96,  stepMs: 60 * 60 * 1000,        ttl: 60000,  keep: 900  },
  '2h':  { bar: '2H',  bg: '2H',  gate: 0,     cb: 0,    limit: 96,  stepMs: 120 * 60 * 1000,       ttl: 60000,  keep: 900  },
  '4h':  { bar: '4H',  bg: '4H',  gate: '4h',  cb: 0,    limit: 96,  stepMs: 240 * 60 * 1000,       ttl: 60000,  keep: 900  },
  /* v4.12.85 · 360분(6h)·480분(8h) — 6h 는 OKX '6H' · Bitget '6H' · Gate '6h' 모두 지원.
     8h 는 OKX 에 없어(Parameter bar error) Gate '8h' 로 받는다 — Bitget 은 8H 미지원(400) */
  '6h':  { bar: '6H',  bg: '6H',  gate: '6h',  cb: 0,    limit: 96,  stepMs: 360 * 60 * 1000,       ttl: 60000,  keep: 900  },
  '8h':  { bar: '8H',  bg: 0,     gate: '8h',  cb: 0,    limit: 96,  stepMs: 480 * 60 * 1000,       ttl: 60000,  keep: 900  },
  '24h': { bar: '15m', bg: '15m', gate: '15m', cb: 900,   limit: 96,  stepMs: 15 * 60 * 1000,        ttl: 30000,  keep: 900  },
  '3d':  { bar: '30m', bg: '30m', gate: '30m', cb: 900,   limit: 144, stepMs: 30 * 60 * 1000,        ttl: 60000,  keep: 900  },
  '7d':  { bar: '1H',  bg: '1H',  gate: '1h',  cb: 3600,  limit: 168, stepMs: 60 * 60 * 1000,        ttl: 120000, keep: 1200 },
  '1d':  { bar: '1D',  bg: '1D',  gate: '1d',  cb: 86400, limit: 90,  stepMs: 24 * 3600 * 1000,      ttl: 120000, keep: 1200, half: 30 * 24 * 3600 * 1000,     lev: 'day'   },
  '1w':  { bar: '1W',  bg: '1W',  gate: '7d',  cb: 86400, limit: 52,  stepMs: 7 * 24 * 3600 * 1000,  ttl: 300000, keep: 1800, half: 26 * 7 * 24 * 3600 * 1000,  lev: 'week'  },
  '1m':  { bar: '1M',  bg: '1M',  gate: 0,     cb: 0,     limit: 36,  stepMs: 30 * 24 * 3600 * 1000, ttl: 600000, keep: 3600, half: 18 * 30 * 24 * 3600 * 1000, lev: 'month' },
};
const LH_BINS = 160;                 /* v4.9.9f · 96 → 160구간 (세로 가격 해상도 약 1.7배 — 가늘고 선명한 청산 밴드) */
const LH_MM = 0.005;                 /* 유지증거금 가정 */
const LH_LEV = [[100, 0.14], [50, 0.24], [25, 0.28], [10, 0.22], [5, 0.12]];   /* [레버리지, 가중치] — 24h/3d/7d 기존 유지 */
const LH_LEV_DAY   = [[100, 0.06], [50, 0.12], [25, 0.22], [15, 0.18], [10, 0.20], [5, 0.15], [3, 0.07]];  /* 일봉 — 7티어 분산 */
const LH_LEV_WEEK  = [[50, 0.05], [25, 0.17], [15, 0.21], [10, 0.24], [5, 0.24], [3, 0.09]];                /* 주봉 — 5x~25x 넓게 */
const LH_LEV_MONTH = [[25, 0.12], [15, 0.18], [10, 0.28], [5, 0.30], [3, 0.12]];                            /* 월봉 — 저배율 중심 */
function lhLev(tf) {
  const k = LH_TF[tf] && LH_TF[tf].lev;
  return k === 'day' ? LH_LEV_DAY : k === 'week' ? LH_LEV_WEEK : k === 'month' ? LH_LEV_MONTH : LH_LEV;
}
const LH_SWEEP = 0.08;               /* 캔들이 쓸고 지나간 청산 띠에 남는 잔존 비율 */
const LH_OPEN_FRAC = 0.08;           /* 캔들 거래대금 중 신규 포지션 개설로 보는 비율(가정) */
const LH_HALF_MS = 24 * 3600 * 1000; /* 시간 경과에 따른 포지션 이탈(청산 띠 감쇠) 반감기 24시간(단타 봉) */
const LH_KERNEL = [[-2, 0.0545], [-1, 0.2442], [0, 0.4026], [1, 0.2442], [2, 0.0545]];   /* σ≈1칸 가우시안 */
const LH_REAL_K = [[-1, 0.25], [0, 0.5], [1, 0.25]];

function lhSym(q) { return String(q || 'BTC').trim().toUpperCase() === 'ETH' ? 'ETH' : 'BTC'; }
function lhTf(q) { const s = String(q || '24h').trim().toLowerCase(); return LH_TF[s] ? s : '24h'; }

/* OKX 무기한 선물 캔들 — 최신이 먼저 오므로 시간순 정렬. [ts,o,h,l,c,vol,volCcy,volCcyQuote,confirm]
   v4.9.9m · host 인자(기본 www.okx.com) — Cloudflare 공유 IP 429 를 피해 openapi/us 호스트로도 시도 */
async function lhOkxCandles(sym, tf, host) {
  const d = LH_TF[tf];
  const j = await krOvFetchJSON((host || 'https://www.okx.com') + '/api/v5/market/candles?instId=' + sym + '-USDT-SWAP&bar=' + d.bar + '&limit=' + d.limit, 9000);
  if (!j || String(j.code) !== '0' || !Array.isArray(j.data)) throw new Error('okx ' + (j && j.code || 'empty'));
  const out = [];
  for (const r of j.data) {
    const t = num(r[0]), o = num(r[1]), h = num(r[2]), l = num(r[3]), c = num(r[4]);
    if (!(t > 0) || !(o > 0) || !(h > 0) || !(l > 0) || !(c > 0)) continue;
    const vq = num(r[7]) > 0 ? num(r[7]) : num(r[6]) * c;
    out.push({ t, o, h, l, c, v: vq > 0 ? vq : num(r[5]) * c });
  }
  out.sort((a, b) => a.t - b.t);
  if (out.length < Math.min(24, d.limit)) throw new Error('okx too few');
  return out.slice(-d.limit);
}

/* Bitget USDT 무기한 캔들 — [ts,o,h,l,c,baseVol,quoteVol] (오래된 순) */
async function lhBitgetCandles(sym, tf) {
  const d = LH_TF[tf];
  let rows = [];
  try {
    const j = await krOvFetchJSON('https://api.bitget.com/api/v2/mix/market/candles?symbol=' + sym + 'USDT&productType=usdt-futures&granularity=' + d.bg + '&limit=' + d.limit, 9000);
    if (j && String(j.code) === '00000' && Array.isArray(j.data)) rows = rows.concat(j.data);
  } catch (e) { if (tf !== '1m') throw e; }
  /* v4.9.9f · 월봉(1M)은 /candles 가 최근 4개월만 준다 — /history-candles(지난달까지)와 합쳐 36봉을 채운다 */
  if (tf === '1m') {
    try {
      const h = await krOvFetchJSON('https://api.bitget.com/api/v2/mix/market/history-candles?symbol=' + sym + 'USDT&productType=usdt-futures&granularity=' + d.bg + '&limit=' + d.limit, 9000);
      if (h && String(h.code) === '00000' && Array.isArray(h.data)) rows = rows.concat(h.data);
    } catch (_) {}
  }
  const seen = new Map();
  for (const r of rows) {
    const t = num(r[0]), o = num(r[1]), h = num(r[2]), l = num(r[3]), c = num(r[4]);
    if (!(t > 0) || !(o > 0) || !(h > 0) || !(l > 0) || !(c > 0)) continue;
    const vq = num(r[6]) > 0 ? num(r[6]) : num(r[5]) * c;
    seen.set(t, { t, o, h, l, c, v: vq > 0 ? vq : 0 });
  }
  const out = Array.from(seen.values()).sort((a, b) => a.t - b.t);
  if (out.length < Math.min(24, d.limit)) throw new Error('bitget too few');
  return out.slice(-d.limit);
}

/* Gate USDT 무기한 캔들 — [{t(초),o,h,l,c,v(계약),sum(USDT 거래대금)}] (오래된 순) */
async function lhGateCandles(sym, tf, host) {
  const d = LH_TF[tf];
  if (!d.gate) throw new Error('gate n/a');   /* v4.9.9f · Gate 30d(월봉)는 거래대금 0·평가 가격만 오는 깨진 데이터라 건너뛴다 */
  const j = await krOvFetchJSON((host || 'https://api.gateio.ws') + '/api/v4/futures/usdt/candlesticks?contract=' + sym + '_USDT&interval=' + d.gate + '&limit=' + d.limit, 9000);
  const arr = Array.isArray(j) ? j : [];
  const out = [];
  for (const x of arr) {
    const t = num(x.t) * 1000, o = num(x.o), h = num(x.h), l = num(x.l), c = num(x.c);
    if (!(t > 0) || !(o > 0) || !(h > 0) || !(l > 0) || !(c > 0)) continue;
    const vq = num(x.sum) > 0 ? num(x.sum) : num(x.v);
    out.push({ t, o, h, l, c, v: vq > 0 ? vq : 0 });
  }
  out.sort((a, b) => a.t - b.t);
  if (out.length < Math.min(24, d.limit)) throw new Error('gate too few');
  return out.slice(-d.limit);
}

/* 베이스 캔들 → 원하는 시간 간격으로 합치기(Coinbase 폴백용) */
function lhResample(cands, stepMs, limit) {
  const map = new Map();
  for (const c of cands) {
    const bt = Math.floor(c.t / stepMs) * stepMs;
    const g = map.get(bt);
    if (!g) map.set(bt, { t: bt, o: c.o, h: c.h, l: c.l, c: c.c, v: c.v });
    else { g.h = Math.max(g.h, c.h); g.l = Math.min(g.l, c.l); g.c = c.c; g.v += c.v; }
  }
  return Array.from(map.values()).sort((a, b) => a.t - b.t).slice(-limit);
}

/* Coinbase Exchange 현물 캔들 — [time(초), low, high, open, close, volume(기초자산)] */
async function lhCoinbaseCandles(sym, tf) {
  const d = LH_TF[tf];
  const gran = d.cb;
  if (!gran) throw new Error('coinbase n/a');   /* v4.9.9f · 월봉(1m)은 300일 한도로 부족해 Coinbase 폴백 생략 */
  const need = Math.min(300, Math.ceil((d.limit * d.stepMs) / (gran * 1000)) + 2);
  const end = Date.now(), start = end - need * gran * 1000;
  const j = await krOvFetchJSON('https://api.exchange.coinbase.com/products/' + sym + '-USD/candles?granularity=' + gran + '&start=' + encodeURIComponent(new Date(start).toISOString()) + '&end=' + encodeURIComponent(new Date(end).toISOString()), 9000);
  if (!Array.isArray(j)) throw new Error('coinbase empty');
  const out = [];
  for (const r of j) {
    const t = num(r[0]) * 1000, lo = num(r[1]), hi = num(r[2]), o = num(r[3]), c = num(r[4]), vol = num(r[5]);
    if (!(t > 0) || !(o > 0) || !(hi > 0) || !(lo > 0) || !(c > 0)) continue;
    out.push({ t, o, h: hi, l: lo, c, v: vol * c });
  }
  out.sort((a, b) => a.t - b.t);
  if (out.length < Math.min(24, d.limit)) throw new Error('coinbase too few');
  const stepped = gran * 1000 === d.stepMs ? out : lhResample(out, d.stepMs, d.limit);
  return stepped.slice(-d.limit);
}

/* 거래소 공용 API 는 Cloudflare 공유 IP 때문에 429·403 이 잦다 — 여러 거래소를 차례로 재시도하고
   한번 막힌 거래소는 45초 동안 건너뛴다 (성공본은 liqCache Edge Cache 에 최대 15~20분 보관) */
const LH_SRC_COOLDOWN = 45000;
/* v4.9.9m · 거래소 종합 청산맵 — OKX·Gate·Bitget 병렬 조회(각 5초 타임아웃) + 실제 강제청산 4대 거래소(liquidation.lol) */
const LH_ALL_TIMEOUT = 5000;
const LH_REAL_EX_ORDER = ['Binance', 'Bybit', 'OKX', 'Bitget'];
function lhRaceTimeout(p, ms, label) {
  let tm = 0;
  const guard = new Promise((_, rej) => { tm = setTimeout(() => rej(new Error(label + ' timeout')), ms); });
  return Promise.race([p, guard]).finally(() => clearTimeout(tm));
}
/* 거래소 하나를 5초 안에 — HTTP 429·403 처럼 빨리 돌아온 실패는 250ms 뒤 한 번 더 시도하고,
   그래도 안 되면 45초 쿨다운(기존 lhCandles 와 같은 규칙 · 'too few'/'n/a'/timeout 은 재시도 없음) */
async function lhOneEx(label, ck, fn) {
  if (Date.now() < num(gmemGet(ck, LH_SRC_COOLDOWN))) throw new Error(label + ' cooldown');
  let lastErr = null;
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const c = await lhRaceTimeout(fn(), LH_ALL_TIMEOUT, label);
      if (!c || !c.length) throw new Error(label + ' too few');
      return c;
    } catch (e) {
      lastErr = e;
      const m = String((e && e.message) || e);
      if (/too few|n\/a|timeout/i.test(m)) break;
      if (attempt === 0) await lhSleep(250);
    }
  }
  const m = String((lastErr && lastErr.message) || lastErr);
  if (!/too few|n\/a/i.test(m)) { try { gmemSet(ck, Date.now() + LH_SRC_COOLDOWN); } catch (_) {} }
  throw lastErr || new Error(label + ' fail');
}
/* OKX — www.okx.com 1순위 → openapi.okx.com · us.okx.com (같은 시세·다른 엣지 · Cloudflare 공유 IP 429 우회) */
async function lhOkxAny(sym, tf) {
  const hosts = [['lh_cd_okx', 'https://www.okx.com'], ['lh_cd_okx_open', 'https://openapi.okx.com'], ['lh_cd_okx_us', 'https://us.okx.com'], ['lh_cd_okx_eea', 'https://eea.okx.com']];
  const minN = Math.min(24, LH_TF[tf].limit);
  let lastErr = null;
  for (let round = 0; round < 2; round++) {
    for (const [ck, host] of hosts) {
      if (round === 0 && Date.now() < num(gmemGet(ck, LH_SRC_COOLDOWN))) { lastErr = new Error('okx cooldown'); continue; }
      try {
        const c = await lhRaceTimeout(lhOkxCandles(sym, tf, host), LH_ALL_TIMEOUT, 'okx');
        if (c && c.length >= minN) return c;
        lastErr = new Error('okx too few');
      } catch (e) {
        lastErr = e;
        const m = String((e && e.message) || e);
        if (!/too few/i.test(m)) { try { gmemSet(ck, Date.now() + LH_SRC_COOLDOWN); } catch (_) {} }
      }
    }
    if (round === 0) await lhSleep(250);
  }
  throw lastErr || new Error('okx fail');
}
/* Gate — api.gateio.ws 1순위, 실패하면 fx-api.gateio.ws (각 5초 · 호스트별 쿨다운) · 빨리 실패하면 250ms·500ms 뒤 최대 3번째 시도까지 */
async function lhGateAny(sym, tf) {
  const errs = [];
  const hosts = [['lh_cd_gate', 'https://api.gateio.ws'], ['lh_cd_gatefx', 'https://fx-api.gateio.ws']];
  for (let round = 0; round < 3; round++) {
    for (const [ck, host] of hosts) {
      if (round === 0 && Date.now() < num(gmemGet(ck, LH_SRC_COOLDOWN))) { errs.push('gate cooldown'); continue; }
      try {
        const c = await lhRaceTimeout(lhGateCandles(sym, tf, host), LH_ALL_TIMEOUT, 'gate');
        if (c && c.length) return c;
        errs.push('gate too few');
      } catch (e) {
        const m = String((e && e.message) || e);
        errs.push('gate ' + m);
        if (/n\/a/i.test(m)) throw new Error(errs.join(' | '));   /* 월봉(1m)은 Gate 미지원 — 다른 호스트·재시도 없음 */
        if (!/too few/i.test(m)) { try { gmemSet(ck, Date.now() + LH_SRC_COOLDOWN); } catch (_) {} }
      }
    }
    if (round < 2) await lhSleep(round === 0 ? 250 : 500);
  }
  throw new Error(errs.join(' | ') || 'gate fail');
}
/* 다른 거래소 캔들 거래대금(USD)을 기준 캔들(ref)의 시간 버킷에 합산한다.
   거래소마다 봉 시작 시각이 다르면(Gate 일봉 00:00 UTC vs OKX/Bitget 16:00 UTC · Gate 주봉 목요일 시작 등)
   시간 겹침 비율만큼 나눠 담아 왜곡을 막는다. 타임스탬프가 같은 15m·30m·1H·OKX/Bitget 일·주·월봉은 그대로 100% 합산. */
function lhSumVolumes(ref, others, stepMs, now) {
  const T = ref.length;
  const vol = new Array(T).fill(0);
  if (!T) return vol;
  for (let i = 0; i < T; i++) vol[i] = num(ref[i].v) || 0;
  if (!others || !others.length) return vol;
  const starts = ref.map((c) => c.t);
  const ends = ref.map((c, i) => (ref[i + 1] ? ref[i + 1].t : Math.min(c.t + stepMs, Math.max(now, c.t + 1))));
  for (const o of others) {
    for (const c of (o.candles || [])) {
      const v = num(c.v) || 0;
      if (!(v > 0)) continue;
      const a = c.t, b = Math.min(c.t + stepMs, now);   /* 진행 중인 봉은 지금까지 흐른 시간만큼 */
      if (!(b > a)) continue;
      let lo = 0, hi = T - 1, i0 = T;
      while (lo <= hi) { const m = (lo + hi) >> 1; if (ends[m] > a) { i0 = m; hi = m - 1; } else lo = m + 1; }
      for (let j = i0; j < T && starts[j] < b; j++) {
        const ov = Math.min(b, ends[j]) - Math.max(a, starts[j]);
        if (ov > 0) vol[j] += v * (ov / (b - a));
      }
    }
  }
  return vol;
}
/* v4.9.9m · 거래소 종합 캔들 — OKX·Gate·Bitget 병렬 조회, 기준 캔들(OHLC)은 OKX → Gate → Bitget 순.
   최소 1곳 이상 성공하면 동작하고, 셋 다 실패하면 기존 Coinbase 폴백. */
async function lhCandlesAll(sym, tf) {
  const d = LH_TF[tf];
  const minN = Math.min(24, d.limit);
  const [rOkx, rGate, rBit] = await Promise.allSettled([
    lhOkxAny(sym, tf),
    d.gate ? lhGateAny(sym, tf) : Promise.reject(new Error('gate n/a')),
    lhOneEx('bitget', 'lh_cd_bitget', () => lhBitgetCandles(sym, tf)),
  ]);
  const ok = [];
  if (rOkx.status === 'fulfilled' && rOkx.value.length >= minN) ok.push({ ex: 'OKX', candles: rOkx.value });
  if (rGate.status === 'fulfilled' && rGate.value.length >= minN) ok.push({ ex: 'Gate', candles: rGate.value });
  if (rBit.status === 'fulfilled' && rBit.value.length >= minN) ok.push({ ex: 'Bitget', candles: rBit.value });
  if (!ok.length && d.cb) {
    try { const c = await lhCoinbaseCandles(sym, tf); if (c && c.length >= minN) ok.push({ ex: 'Coinbase', candles: c }); } catch (_) {}
  }
  if (!ok.length) {
    const errs = [['OKX', rOkx], ['Gate', rGate], ['Bitget', rBit]].map(([n, r]) => n + ' ' + (r.status === 'fulfilled' ? 'too few' : String((r.reason && r.reason.message) || r.reason)));
    throw new Error(errs.join(' | ') || 'no candles');
  }
  const ref = ok[0];   /* OKX → Gate → Bitget 순으로 push 했으므로 ok[0] 이 기준 캔들 */
  const volumes = lhSumVolumes(ref.candles, ok.slice(1), d.stepMs, Date.now());
  const exchanges = ok.map((x) => x.ex);
  const src = '종합 (' + exchanges.join('·') + ')';
  return { exchanges: exchanges, ref: ref.ex, candles: ref.candles, volumes: volumes, src: src };
}
const lhSleep = (ms) => new Promise((res) => setTimeout(res, ms));
async function lhCandles(sym, tf) {
  const d = LH_TF[tf];
  const minN = Math.min(24, d.limit);
  const now = Date.now();
  const defs = [
    ['OKX', 'lh_cd_okx', () => lhOkxCandles(sym, tf)],
    ['Gate', 'lh_cd_gate', () => lhGateCandles(sym, tf, 'https://api.gateio.ws')],
    ['Gate', 'lh_cd_gatefx', () => lhGateCandles(sym, tf, 'https://fx-api.gateio.ws')],
    ['Bitget', 'lh_cd_bitget', () => lhBitgetCandles(sym, tf)],
    ['Coinbase', 'lh_cd_cb', () => lhCoinbaseCandles(sym, tf)],
  ].filter((x) => (x[0] !== 'Coinbase' || d.cb) && (x[0] !== 'Gate' || d.gate));
  const errs = [];
  for (let round = 0; round < 2; round++) {
    for (const [label, ck, fn] of defs) {
      if (round === 0 && now < num(gmemGet(ck, LH_SRC_COOLDOWN))) { errs.push(label + ' cooldown'); continue; }
      try {
        const c = await fn();
        if (c && c.length >= minN) return { src: label, candles: c };
        errs.push(label + ' too few');
      } catch (e) {
        const m = String((e && e.message) || e);
        errs.push(label + ' ' + m);
        if (/http|429|403|timeout|abort/i.test(m)) { try { gmemSet(ck, Date.now() + LH_SRC_COOLDOWN); } catch (_) {} }
      }
      if (round === 0) await lhSleep(120);
    }
    if (round === 0) await lhSleep(350);
  }
  throw new Error(errs.slice(-5).join(' | ') || 'no candles');
}

function lhAddGauss(arr, base, b0, amt, bins) {
  if (!(amt > 0)) return;
  for (const [k, w] of LH_KERNEL) {
    const b = b0 + k;
    if (b >= 0 && b < bins) arr[base + b] += amt * w;
  }
}

/* 청산 히트맵 매트릭스 계산 — 반환: { pMin, pMax, t0, t1, bins, matrix(base64), maxUsd, ... } */
function lhBuild(candles, tf, realRows, src) {
  const T = candles.length, bins = LH_BINS, stepMs = LH_TF[tf].stepMs;
  const levs = lhLev(tf);
  const t0 = candles[0].t;
  let lo = Infinity, hi = -Infinity;
  for (const c of candles) { if (c.l < lo) lo = c.l; if (c.h > hi) hi = c.h; }
  const pMin = lo * (1 - 0.035), pMax = hi * (1 + 0.035), span = pMax - pMin;
  const binOf = (p) => Math.max(0, Math.min(bins - 1, Math.floor(((p - pMin) / span) * bins)));

  const out = new Float64Array(T * bins);
  const cur = new Float64Array(bins);
  /* v4.9.9f · 봉이 길수록(일/주/월) 반감기도 늘려 과거 대기 물량이 차트 왼쪽까지 남도록 */
  const decay = Math.pow(0.5, stepMs / (LH_TF[tf].half || LH_HALF_MS));
  for (let i = 0; i < T; i++) {
    const c = candles[i];
    /* 0) 시간 경과 감쇠 — 오래된 포지션은 서서히 청산된다 */
    if (decay < 1) for (let b = 0; b < bins; b++) cur[b] *= decay;
    /* 1) sweep — 현재 캔들이 저가~고가로 쓸고 지나간 구간의 기존 청산 띠는 강하게 감쇠 */
    const bLo = binOf(c.l), bHi = binOf(c.h);
    for (let b = bLo; b <= bHi; b++) cur[b] *= LH_SWEEP;
    /* 2) 현재 캔들 거래대금으로 롱/숏 신규 포지션을 추정해 레버리지별 청산가 버킷에 누적 */
    const openUsd = (c.v > 0 ? c.v : 0) * LH_OPEN_FRAC;
    if (openUsd > 0) {
      const rng = Math.max(c.h - c.l, c.c * 1e-6);
      const dir = Math.max(-1, Math.min(1, (c.c - c.o) / rng));
      const longShare = 0.5 + 0.10 * dir;
      const p = (c.h + c.l + c.c) / 3;
      for (const [lev, w] of levs) {
        const d = 1 / lev - LH_MM;
        const amtL = openUsd * w * longShare, amtS = openUsd * w * (1 - longShare);
        const pxL = p * (1 - d), pxS = p * (1 + d);
        if (pxL >= pMin && pxL <= pMax) lhAddGauss(cur, 0, binOf(pxL), amtL, bins);
        if (pxS >= pMin && pxS <= pMax) lhAddGauss(cur, 0, binOf(pxS), amtS, bins);
      }
    }
    for (let b = 0; b < bins; b++) out[i * bins + b] = cur[b];
  }
  /* 3) 실제 최근 강제청산 보정 — 봉마다 길이가 다른 월봉도 맞도록 캔들 시각 기준 이분 탐색 */
  let realN = 0, realUsd = 0;
  const t1 = Math.max(t0 + T * stepMs, candles[T - 1].t + stepMs);
  for (const r of realRows || []) {
    if (!(r.price > 0) || !(r.usd > 0) || !(r.t > 0)) continue;
    if (r.t < t0 || r.t > t1 || r.price < pMin || r.price > pMax) continue;
    let lo2 = 0, hi2 = T - 1, i = 0;
    while (lo2 <= hi2) { const m = (lo2 + hi2) >> 1; if (candles[m].t <= r.t) { i = m; lo2 = m + 1; } else hi2 = m - 1; }
    const b0 = binOf(r.price), amt = r.usd * 1.5;
    for (const [k, w] of LH_REAL_K) {
      const b = b0 + k;
      if (b >= 0 && b < bins) out[i * bins + b] += amt * w;
    }
    realN++; realUsd += r.usd;
  }
  /* 4) max 대비 루트 스케일 0~255 → base64 */
  let maxUsd = 0;
  for (let k = 0; k < out.length; k++) { const v = out[k]; if (v > maxUsd) maxUsd = v; }
  const bytes = new Uint8Array(T * bins);
  if (maxUsd > 0) {
    const inv = 255 / Math.sqrt(maxUsd);
    for (let k = 0; k < out.length; k++) { const v = out[k]; if (v > 0) bytes[k] = Math.max(0, Math.min(255, Math.round(Math.sqrt(v) * inv))); }
  }
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  const matrix = btoa(bin);
  return {
    ok: true, v: '4.9.9q', sym: '', tf, src: src || 'OKX',
    bar: LH_TF[tf].bar, stepMs, limit: T, bins,
    t0, t1,
    pMin: +pMin.toFixed(2), pMax: +pMax.toFixed(2),
    price: +candles[T - 1].c.toFixed(2),
    candles: candles.map((c) => [c.t, +c.o.toFixed(2), +c.h.toFixed(2), +c.l.toFixed(2), +c.c.toFixed(2), Math.round(c.v)]),
    matrix, scale: 'sqrt', maxUsd: Math.round(maxUsd),
    real: { n: realN, usd: Math.round(realUsd) },
    levs: levs.map((x) => x[0]),
    note: '캔들 거래대금·레버리지 가중치 기반 추정치(참고용)',
  };
}

async function cryptoLiqHeat(symq, tfq) {
  const sym = lhSym(symq), tf = lhTf(tfq), d = LH_TF[tf];
  return liqCache('liq:heatmap:' + sym + ':' + tf + ':v4', d.ttl, d.keep, async () => {
    const got = await lhCandlesAll(sym, tf);
    const candles = got.candles.map((c, i) => ({ t: c.t, o: c.o, h: c.h, l: c.l, c: c.c, v: got.volumes[i] }));
    let realRows = [], realExchanges = [];
    try {
      const lj = await liqLatest();
      if (lj && Array.isArray(lj.rows)) {
        realRows = lj.rows.filter((r) => r.a === sym);
        const seen = new Set(lj.rows.map((r) => r.ex).filter(Boolean));
        realExchanges = LH_REAL_EX_ORDER.filter((e) => seen.has(e)).concat(Array.from(seen).filter((e) => LH_REAL_EX_ORDER.indexOf(e) < 0).sort());
      }
    } catch (_) {}
    const out = lhBuild(candles, tf, realRows, got.src);
    out.exchanges = got.exchanges;
    out.realExchanges = realExchanges;
    out.ref = got.ref;
    out.sym = sym; out.tf = tf;
    return out;
  });
}

/* ═══════════════════════════════════════════════════════════════
   v4.9.9h · 항셍 선물 참고 스파크라인 — Yahoo Finance ^HSI 1시간봉 5일
   ─ 사용자 지적: "항셍 선물은 그래프 없어?"
   ─ KIS 해외선물(/kis/hkfront)은 시세만 주고 OHLC 가 없어, 스파크 모양만
     Yahoo ^HSI(range=5d&interval=1h · 최근 32점)로 채운다. 가격·등락률은 KIS 그대로.
   ─ Edge Cache 5분 · KV 쓰기 0 · 실패 시 직전 성공본 폴백.
   ══════════════════════════════════════════════════════════════ */
async function hsiRefSpark() {
  const ck = 'hsi_spark_v1';
  try {
    const hit = await edgeGetJson(ck, 5 * 60 * 1000);
    if (hit && Array.isArray(hit.spark) && hit.spark.length > 2) return hit.spark;
  } catch (_) {}
  try {
    const j = await krOvFetchJSON('https://query1.finance.yahoo.com/v8/finance/chart/%5EHSI?range=5d&interval=1h&includePrePost=false', 9000);
    const r = j && j.chart && j.chart.result && j.chart.result[0];
    const closes = (((r && r.indicators && r.indicators.quote && r.indicators.quote[0]) || {}).close || [])
      .map((v) => num(v)).filter((v) => v > 0);
    if (closes.length < 3) throw new Error('hsi spark empty');
    const spark = closes.slice(-32).map((v) => Math.round(v * 100) / 100);            /* 최근 32점 — 가격은 KIS, 모양만 참고 */
    try { await edgePutJson(ck, { ts: Date.now(), spark }, 300); } catch (_) {}
    return spark;
  } catch (_) {
    try { const old = await edgeGetJsonAny(ck); if (old && Array.isArray(old.spark) && old.spark.length > 2) return old.spark; } catch (_) {}
    return null;
  }
}

/* ═══════════════════════════════════════════════════════════════
   v1.10.6 · 🏆 주간 모의투자 랭킹 (Cloudflare 무료 D1 `marketlive-db` · 테이블 `paper_rank`)
   ─ POST /paper/rank { uid, nick, returnPct, totalAsset, trades, bestSymbol } → 이번 주(KST ISO YYYY-Www) upsert
       · uid당 60초 쿨다운 · returnPct [-100, 1000] clamp · totalAsset [0, 11억] clamp · trades [0, 100000] clamp
       · nick 서버 2차 검증(2~10자 · 사칭/욕설 차단) · uid는 응답에 노출하지 않음
   ─ POST /paper/rank { uid, action:'delete' } → 익명 uid 본인 항목 삭제(검증 스크립트 정리용)
   ─ GET  /paper/rank?week=current&uid=... → TOP 30 + 전체 참가자 수 + 내 순위(me) · Edge Cache 30초
   ─ 주 기준: 매주 월요일 00:00 KST 초기화 (월요일 00:00 ~ 일요일 24:00)
   ═══════════════════════════════════════════════════════════════ */
const PAPER_RANK_TOP = 30;
const PAPER_RANK_COOLDOWN_MS = 60000;
const PAPER_RANK_BAD_NICK = ['관리자', '운영자', '어드민', 'admin', 'master', '마켓라이브', 'marketlive', '공식', '시스템', '운영팀', '개발자', '서버', '공지'];
const PAPER_RANK_BAD_WORDS = ['시발', '씨발', 'ㅅㅂ', '병신', 'ㅂㅅ', '존나', '좆', '개새끼', '엠창', '니미', '애미', '애비', 'fuck', 'shit', 'bitch', 'asshole', 'cunt', 'dick'];
let PAPER_RANK_READY = false;
function paperRankUid(v) {
  const s = String(v == null ? '' : v).trim();
  return /^[A-Za-z0-9_-]{8,64}$/.test(s) ? s : '';
}
function paperRankLabel(mon) {
  const mid = new Date(mon.getTime() + 3 * 86400000);   /* 목요일(주중) 날짜로 월·주차 표기 — 12/21~27 주는 12월 4주차 */
  const mm = mid.getUTCMonth() + 1, dd = mid.getUTCDate();
  return mid.getUTCFullYear() + '년 ' + mm + '월 ' + Math.ceil(dd / 7) + '주차';
}
/* week=current(또는 생략) → 지금 이 순간의 KST 주(월요일 기준) · YYYY-Www 지정도 허용 */
function paperRankWeek(param) {
  const q = String(param || '').trim();
  if (!q || q === 'current') {
    const d = new Date(Date.now() + 9 * 3600 * 1000);
    const date = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
    const dow = date.getUTCDay() || 7;                       /* 1=월 … 7=일 */
    const mon = new Date(date.getTime() - (dow - 1) * 86400000);   /* 이번 주 월요일 (KST 벽시계) */
    const thu = new Date(mon.getTime() + 3 * 86400000);
    const iy = thu.getUTCFullYear();
    const wk = Math.ceil(((thu.getTime() - Date.UTC(iy, 0, 1)) / 86400000 + 1) / 7);
    return { key: iy + '-W' + pad2(wk), label: paperRankLabel(mon), mon };
  }
  const m = /^(\d{4})-W(\d{2})$/.exec(q);
  if (!m) return null;
  const iy = +m[1], wk = +m[2];
  if (wk < 1 || wk > 53) return null;
  const jan4 = new Date(Date.UTC(iy, 0, 4));
  const dow = jan4.getUTCDay() || 7;
  const mon = new Date(jan4.getTime() - (dow - 1) * 86400000 + (wk - 1) * 7 * 86400000);
  return { key: iy + '-W' + pad2(wk), label: paperRankLabel(mon), mon };
}
function paperRankNick(raw) {
  const s = String(raw == null ? '' : raw).replace(/[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202f\ufeff]/g, ' ').replace(/[<>]/g, ' ').replace(/\s+/g, ' ').trim();
  const len = Array.from(s).length;
  if (len < 2 || len > 10) return { ok: false, message: '닉네임은 2~10자로 입력해 주세요.' };
  const flat = s.toLowerCase().replace(/\s+/g, '').replace(/[013457@$]/g, (c) => ('0' === c ? 'o' : '1' === c ? 'i' : '3' === c ? 'e' : '4' === c ? 'a' : '5' === c ? 's' : '7' === c ? 't' : '@' === c ? 'a' : 's'));
  const plain = s.toLowerCase().replace(/[^a-z가-힣]/g, '');   /* 숫자·기호 끼워넣기 우회(시1발) 차단용 */
  for (const w of PAPER_RANK_BAD_NICK) if (flat.indexOf(w) >= 0 || plain.indexOf(w) >= 0) return { ok: false, message: '운영진·공식 사칭으로 보이는 이름은 쓸 수 없어요.' };
  for (const w of PAPER_RANK_BAD_WORDS) if (flat.indexOf(w) >= 0 || plain.indexOf(w) >= 0) return { ok: false, message: '욕설·비속어가 들어간 이름은 쓸 수 없어요.' };
  return { ok: true, nick: s };
}
function paperRankClampPct(v) {
  let x = num(v);
  if (!isFinite(x)) x = 0;
  x = Math.round(x * 100) / 100;
  if (x > 1000) x = 1000;
  if (x < -100) x = -100;
  return x;
}
function paperRankBest(raw) {
  return String(raw == null ? '' : raw).replace(/[\u0000-\u001f\u007f<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, 20);
}
async function paperRankEnsure(env) {
  if (!env.DB) return false;
  if (PAPER_RANK_READY) return true;
  try {
    await env.DB.prepare('CREATE TABLE IF NOT EXISTS paper_rank (week TEXT NOT NULL, uid TEXT NOT NULL, nick TEXT NOT NULL, return_pct REAL NOT NULL DEFAULT 0, total_asset REAL NOT NULL DEFAULT 0, trades INTEGER NOT NULL DEFAULT 0, best_symbol TEXT NOT NULL DEFAULT \'\', created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL, PRIMARY KEY (week, uid))').run();
    try { await env.DB.prepare('CREATE INDEX IF NOT EXISTS idx_paper_rank_week ON paper_rank (week, return_pct DESC, total_asset DESC)').run(); } catch (_) {}
    PAPER_RANK_READY = true;
    return true;
  } catch (_) { return false; }
}
async function paperRankPayload(env, wk, uid) {
  const cnt = await env.DB.prepare('SELECT COUNT(*) AS n FROM paper_rank WHERE week=?1').bind(wk.key).first();
  const total = cnt ? Math.max(0, Math.round(num(cnt.n))) : 0;
  let sql = 'SELECT uid, nick, return_pct, total_asset, trades, best_symbol, rk FROM (' +
    'SELECT uid, nick, return_pct, total_asset, trades, best_symbol, ' +
    'ROW_NUMBER() OVER (ORDER BY return_pct DESC, total_asset DESC, updated_at ASC, uid ASC) AS rk ' +
    'FROM paper_rank WHERE week=?1) WHERE rk <= ?2';
  const args = [wk.key, PAPER_RANK_TOP];
  if (uid) { sql += ' OR uid = ?3'; args.push(uid); }
  sql += ' ORDER BY rk ASC';
  const res = await env.DB.prepare(sql).bind(...args).all();
  const rows = (res && res.results) || [];
  const top = [];
  let me = null;
  for (const r of rows) {
    const o = {
      rank: Math.max(1, Math.round(num(r.rk))), nick: String(r.nick || ''),
      returnPct: Math.round(num(r.return_pct) * 100) / 100, totalAsset: Math.round(num(r.total_asset)),
      trades: Math.max(0, Math.round(num(r.trades))), bestSymbol: String(r.best_symbol || ''),
    };
    if (o.rank <= PAPER_RANK_TOP) top.push(o);
    if (uid && r.uid === uid) me = o;
  }
  return { ok: true, week: wk.key, label: wk.label, total, top, me, ts: Date.now() };
}
async function paperRankCacheClear(weekKey, uid) {
  const keys = ['paper_rank:' + weekKey + ':' + (uid || '-'), 'paper_rank:' + weekKey + ':-'];
  for (const k of keys) { try { GMEM.delete(k); } catch (_) {} }
  const cache = edgeStore();
  if (!cache) return;
  for (const k of keys) { try { await cache.delete(edgeReq(k)); } catch (_) {} }
}


/* ══ v1.10.15 · site 4.12.59 — 🏢 기업·재무 합본 : /company/{kr|us}/{code} (0원 · Edge 6시간 캐시 · KV 쓰기 0)
   네이버 금융 공개 API는 CORS 헤더가 없어 브라우저에서 직접 호출이 막힌다 → 워커가 한 JSON으로 합쳐 준다.
   KR: finance/annual(+예상) · finance/quarter · integration(밸류·컨센서스·리서치·업종비교)
   US: basic(리우터스 코드 자동 해석: 티커+.O → 티커 → 티커+.N) · overview · integration(컨센서스만 추림) · finance/annual·quarter */
/* ══ v1.10.21 · site 4.12.79 — 🏠 국장 종목 공식 홈페이지 맵 (kr 공식 사이트 · 2026-12-26 실측 검증)
   ─ 네이버 금융 KR 통합 API 에는 홈페이지 필드가 없다(미장 overview 의 summaries.url 과 달리 빈칸).
   ─ 국장은 KIND corpList·FnGuide·DART OpenAPI 가 모두 API 키/차단에 걸려 0원 자동 수집이 불가 →
     상장사 공식 도메인을 검증해 맵으로 둔다. 맵에 없으면 빈 문자열 → 앱은 버튼 자체를 숨긴다(죽은 링크 0).
   ─ 추가 시 http/https 공식 도메인만. 링크는 앱 ml_company_info.js safeUrl 로 한 번 더 검증한다. */
const KR_SITE = {
  '005930': 'https://www.samsung.com/sec/',
  '000660': 'https://www.skhynix.com/',
  '373220': 'https://www.lgensol.com/',
  '207940': 'https://samsungbiologics.com/',
  '005380': 'https://www.hyundai.com/kr/ko',
  '000270': 'https://www.kia.com/kr',
  '068270': 'https://www.celltrion.com/',
  '005490': 'https://www.posco-inc.com/',
  '035420': 'https://www.navercorp.com/',
  '105560': 'https://www.kbfg.com/',
  '055550': 'https://www.shinhangroup.com/',
  '035720': 'https://www.kakaocorp.com/',
  '012330': 'https://www.mobis.co.kr/',
  '006400': 'https://www.samsungsdi.co.kr/',
  '086790': 'https://www.hanafn.com/',
  '009150': 'https://www.samsungsem.com/',
  '051910': 'https://www.lgchem.com/',
  '015760': 'https://www.kepco.co.kr/',
  '000810': 'https://www.samsungfire.com/',
  '032830': 'https://www.samsunglife.com/',
  '017670': 'https://www.sktelecom.com/',
  '030200': 'https://www.kt.com/',
  '033780': 'https://www.ktng.com/',
  '028260': 'https://www.samsungcnt.com/',
  '066570': 'https://www.lge.co.kr/',
  '003550': 'https://www.lgcorp.com/',
  '096770': 'https://www.skinnovation.co.kr/',
  '010130': 'https://www.koreazinc.co.kr/',
  '011200': 'https://www.hmm21.com/',
  '003670': 'https://www.poscofuturem.com/',
  '024110': 'https://www.ibk.co.kr/',
  '316140': 'https://www.woorifg.com/',
  '138040': 'https://www.meritzfin.com/',
  '088350': 'https://www.hanwhalife.com/',
  '000880': 'https://www.hanwhacorp.co.kr/',
  '012450': 'https://www.hanwhaaerospace.co.kr/',
  '064350': 'https://www.hyundai-rotem.co.kr/',
  '047810': 'https://www.koreaaero.com/',
  '042660': 'https://www.hanwhaocean.com/',
  '329180': 'https://www.hd-hhi.co.kr/',
  '009540': 'https://www.hd-ksoe.com/',
  '010140': 'https://www.samsungshi.com/',
  '034020': 'https://www.doosanenerbility.com/',
  '000150': 'https://www.doosan.com/',
  '011070': 'https://www.lginnotek.com/',
  '018260': 'https://www.samsungsds.com/',
  '036460': 'https://www.kogas.or.kr/',
  '032640': 'https://www.lguplus.com/',
  '090430': 'https://www.amorepacific.co.kr/',
  '004370': 'https://www.nongshim.com/',
  '097950': 'https://www.cj.co.kr/',
  '001040': 'https://www.cj.net/',
  '271560': 'https://www.orionworld.com/',
  '282330': 'https://www.bgfretail.com/',
  '139480': 'https://www.emart.com/',
  '023530': 'https://www.lotteshopping.com/',
  '004990': 'https://www.lotte.co.kr/',
  '021240': 'https://www.coway.co.kr/',
  '010950': 'https://www.s-oil.com/',
  '078930': 'https://www.gs.co.kr/',
  '006360': 'https://www.gsenc.com/',
  '001450': 'https://www.hi.co.kr/',
  '036570': 'https://www.ncsoft.com/',
  '259960': 'https://www.krafton.com/',
  '302440': 'https://www.skbioscience.co.kr/',
  '326030': 'https://www.skbiopharm.com/',
  '000100': 'https://www.yuhan.co.kr/',
  '128940': 'https://www.hanmi.co.kr/',
  '185750': 'https://www.ckdpharm.com/',
  '003490': 'https://www.koreanair.com/',
  '020560': 'https://flyasiana.com/',
  '035250': 'https://www.high1.com/',
  '034730': 'https://www.sk-inc.co.kr/',
  '402340': 'https://www.sksquare.com/',
  '361610': 'https://www.skit.co.kr/',
  '011170': 'https://www.lottechem.com/',
  '011790': 'https://www.skc.kr/',
  '014680': 'https://www.hansolchem.co.kr/',
  '004020': 'https://www.hyundai-steel.com/',
  '012750': 'https://www.s1.co.kr/',
  '000120': 'https://www.cjlogistics.com/',
  '005940': 'https://www.nhsec.com/',
  '006800': 'https://securities.miraeasset.com/',
  '016360': 'https://www.samsungpop.com/',
  '029780': 'https://www.samsungcard.com/',
  '005830': 'https://www.idbins.com/',
  '000720': 'https://www.hdec.kr/',
  '047040': 'https://www.daewooenc.com/',
  '375500': 'https://www.dlenc.co.kr/',
  '002380': 'https://www.kccworld.co.kr/',
  '000990': 'https://www.dbhitek.com/',
  '009830': 'https://www.hanwhasolutions.co.kr/',
  '018880': 'https://www.hanonsystems.com/',
  '204320': 'https://www.hl-mando.com/',
  '161390': 'https://www.hankooktire.com/',
  '011210': 'https://www.hyundai-wia.com/',
  '003620': 'https://www.kg-mobility.com/',
  '000080': 'https://www.hitejinro.com/',
  '069960': 'https://www.ehyundai.com/',
  '008770': 'https://www.shillahotels.com/',
  '034220': 'https://www.lgdisplay.com/',
  '357780': 'https://www.soulbrain.co.kr/',
  '017800': 'https://www.hyundaielevator.co.kr/',
  '272210': 'https://www.hanwhasystems.com/',
  '247540': 'https://www.ecoprobm.co.kr/',
  '086520': 'https://www.ecopro.co.kr/',
  '196170': 'https://www.alteogen.com/',
  '068760': 'https://www.celltrionpharm.com/',
  '058470': 'https://www.leeno.co.kr/',
  '000250': 'https://www.samchundang.com/',
  '263750': 'https://www.pearlabyss.com/',
  '112040': 'https://www.wemade.com/',
  '095340': 'https://www.isc.co.kr/',
  '403870': 'https://www.hpsp.co.kr/',
  '039030': 'https://www.eotechnics.co.kr/',
  '084370': 'https://www.eugenetech.co.kr/',
  '145720': 'https://www.dentium.com/',
  '214370': 'https://www.caregen.co.kr/',
  '237690': 'https://www.stpharm.co.kr/',
  '041510': 'https://www.smentertainment.com/',
  '035900': 'https://www.jype.com/',
  '122870': 'https://www.ygfamily.com/',
  '352820': 'https://www.hybecorp.com/',
  '039200': 'https://www.oscotec.com/',
  '140860': 'https://www.parkafm.com/',
  '277810': 'https://www.rainbow-robotics.com/',
  '108490': 'https://www.robotis.com/',
  '015750': 'https://www.swhitech.com/',
  '064260': 'https://www.danal.co.kr/',
  '067310': 'https://www.hanamicro.com/',
  '036540': 'https://www.sfasemi.com/',
  '064550': 'https://www.bioneer.com/',
  '005290': 'https://www.dongjin.com/',
  '082920': 'https://www.vitzrocell.com/',
  '293490': 'https://www.kakaogames.com/',
  '293480': 'https://www.dhflour.co.kr/',
};
function krSiteOf(code) {
  const c = String(code || '').trim();
  return Object.prototype.hasOwnProperty.call(KR_SITE, c) ? KR_SITE[c] : '';
}

const COMPANY_UA = 'Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36';
async function companyFetchJson(u) {
  try {
    const r = await fetch(u, { headers: { 'user-agent': COMPANY_UA, accept: 'application/json', referer: 'https://m.stock.naver.com/' } });
    if (!r.ok) return null;
    return await r.json();
  } catch (_) { return null; }
}
async function companyBundle(mkt, rawCode) {
  const market = String(mkt || '').toLowerCase();
  const code0 = (() => { try { return decodeURIComponent(String(rawCode || '')).trim(); } catch (_) { return String(rawCode || '').trim(); } })();
  if (market !== 'kr' && market !== 'us') return { status: 400, body: { ok: false, error: '지원하지 않는 시장' } };
  if (!/^[A-Za-z0-9.\-]{1,16}$/.test(code0)) return { status: 400, body: { ok: false, error: '종목 코드 오류' } };
  const cacheKey = 'company_v2_' + market + '_' + code0.toUpperCase();   /* v1.10.21 · website 필드 추가로 구 캐시(company_v1_) 폐기 */
  const out = await cachedJSON(cacheKey, 6 * 3600 * 1000, async () => {
    const ts = Date.now();
    if (market === 'kr') {
      const B = 'https://m.stock.naver.com/api/stock/' + encodeURIComponent(code0);
      const [annual, quarter, integration] = await Promise.all([
        companyFetchJson(B + '/finance/annual'), companyFetchJson(B + '/finance/quarter'), companyFetchJson(B + '/integration')]);
      if (!annual && !quarter && !integration) return { ok: false, market, code: code0, ts, error: '데이터 없음' };
      return { ok: true, market, code: code0, ts, fetchedAt: ts, annual, quarter, integration, website: krSiteOf(code0) };
    }
    const C = code0.toUpperCase();
    let rc = null, basic = null;
    for (const cand of [C + '.O', C, C + '.N']) {
      const b = await companyFetchJson('https://api.stock.naver.com/stock/' + encodeURIComponent(cand) + '/basic');
      if (b && b.reutersCode) { rc = b.reutersCode; basic = b; break; }
    }
    if (!rc) return { ok: false, market, code: C, ts, notFound: true, error: '종목 없음' };
    const B = 'https://api.stock.naver.com/stock/' + encodeURIComponent(rc);
    const [annual, quarter, overview, integration] = await Promise.all([
      companyFetchJson(B + '/finance/annual'), companyFetchJson(B + '/finance/quarter'),
      companyFetchJson(B + '/overview'), companyFetchJson(B + '/integration')]);
    const slim = integration ? { stockName: integration.stockName, consensusInfo: integration.consensusInfo || null, corporateOverview: integration.corporateOverview || '' } : null;
    return { ok: true, market, code: C, reutersCode: rc, ts, fetchedAt: ts, basic, annual, quarter, overview, integration: slim };
  });
  if (!out || !out.ok) {
    const st = (out && out.notFound) ? 404 : 502;
    return { status: st, body: out || { ok: false, error: '데이터 없음' } };
  }
  return { status: 200, body: out };
}

/* ══ v1.10.17 · site 4.12.69 — 🏛️ 연준 금리 확률 (GET /fedwatch) — 0원 · Edge Cache 5분 · KV 쓰기 0
   · 원천: CME 30일 연방기금선물(ZQ) 월물 시세(Yahoo query1 — 워커가 이미 쓰는 기존 패턴) +
     뉴욕연은 Markets API EFFR(키 없음 · https://markets.newyorkfed.org/api/rates/unsecured/effr/last/1.json — EFFR·목표범위 하한/상한·기준일 포함)
     + 연준 공식 FOMC 일정(calendar.json tag FED 와 동일 · 10월 전략회의 제외).
   · v1.10.18 — FRED fredgraph.csv 는 워커(클라우드플레어 IP)에서 연결이 막혀 늘 '마지막 확인값(FRED 연결 실패)'로 떨어졌다.
     뉴욕연은 API 는 JSON·키 없음·CORS 무관 — 한 번의 요청으로 EFFR 과 목표범위를 함께 받는다.
   · 계산: ZQ 가격 = 100 − 그 달 하루평균 EFFR(기대). 회의가 끼지 않은 다음 달(clean) 계약이 있으면
     그 달 내재 EFFR 이 곧 '회의 직후 EFFR'. 회의가 다음 달에도 있으면 회의월 계약을 일수로 un-blend:
       post = (월 일수 × 내재EFFR(회의월) − 결정일자 × pre) ÷ (월 일수 − 결정일자)
     이동 bp = (post − pre) × 100 · 확률 = min(1, |이동| ÷ 0.25) → 인상/동결/인하 3분류.
   · CME FedWatch 수치를 가져다 쓰지 않는다 — 우리가 계산한 시장 내재확률(±수%p 오차 가능)을 note 에 명시.
   · 뉴욕연은 API 가 응답하지 않으면 마지막 확인값(목표범위 4.00~4.25% · EFFR 4.14%)으로 폴백하고 basis.source 에 표기(가짜 확률은 만들지 않는다) */
const FEDWATCH_MEETINGS = [
  { meeting: '2027-01-27', kst: '2027-01-28T04:00:00+09:00' },
  { meeting: '2027-03-17', kst: '2027-03-18T03:00:00+09:00' },
  { meeting: '2027-04-28', kst: '2027-04-29T03:00:00+09:00' },
  { meeting: '2027-06-09', kst: '2027-06-10T03:00:00+09:00' },
  { meeting: '2027-07-28', kst: '2027-07-29T03:00:00+09:00' },
  { meeting: '2027-09-15', kst: '2027-09-16T03:00:00+09:00' },
  { meeting: '2027-11-17', kst: '2027-11-18T03:00:00+09:00' },
];
const ZQ_MONTH = ['F', 'G', 'H', 'J', 'K', 'M', 'N', 'Q', 'U', 'V', 'X', 'Z'];
function zqSym(y, m) { return 'ZQ' + ZQ_MONTH[m - 1] + String(y).slice(-2) + '.CBT'; }
function fedDaysInMonth(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }
async function fedYahooZQ(sym) {
  const ctl = new AbortController(); const timer = setTimeout(() => ctl.abort(), 9000);
  try {
    const r = await fetch('https://query1.finance.yahoo.com/v8/finance/chart/' + encodeURIComponent(sym) + '?interval=1d&range=5d', {
      signal: ctl.signal, headers: { 'user-agent': COMPANY_UA, accept: 'application/json' },
    });
    if (!r.ok) return null;
    const j = await r.json();
    const m = j && j.chart && j.chart.result && j.chart.result[0] && j.chart.result[0].meta;
    const p = num(m && m.regularMarketPrice);
    if (!(p > 0)) return null;
    return { sym, price: Math.round(p * 1000) / 1000, rate: Math.round((100 - p) * 1000) / 1000, t: num(m && m.regularMarketTime) * 1000 || 0 };
  } catch (_) { return null; } finally { clearTimeout(timer); }
}
async function fedNyFedEffr() {
  /* v1.10.18 · 뉴욕연은 Markets API — EFFR·목표범위(하한/상한)·기준일을 한 번에. 키 없음·JSON */
  const ctl = new AbortController(); const timer = setTimeout(() => ctl.abort(), 9000);
  try {
    const r = await fetch('https://markets.newyorkfed.org/api/rates/unsecured/effr/last/1.json', {
      signal: ctl.signal, headers: { 'user-agent': COMPANY_UA, accept: 'application/json' },
    });
    if (!r.ok) return null;
    const j = await r.json();
    const x = j && Array.isArray(j.refRates) && j.refRates[0];
    if (!x) return null;
    const effr = num(x.percentRate), up = num(x.targetRateTo), lo = num(x.targetRateFrom);
    if (!(effr > 0) || !(up > 0)) return null;
    return { effr: Math.round(effr * 100) / 100, lower: lo > 0 ? Math.round(lo * 100) / 100 : Math.round((up - 0.25) * 100) / 100,
      upper: Math.round(up * 100) / 100, date: String(x.effectiveDate || '') };
  } catch (_) { return null; } finally { clearTimeout(timer); }
}
async function fedwatchCompute(env) {
  const now = Date.now();
  const ny = await fedNyFedEffr();
  const effr = ny ? ny.effr : 4.14;
  const upper = ny ? ny.upper : 4.25;
  const lower = ny ? ny.lower : Math.round((upper - 0.25) * 100) / 100;
  const basisSrc = ny ? ('뉴욕연은 EFFR' + (ny.date ? ' ' + ny.date.slice(5).replace('-', '/') : '')) : '마지막 확인값(뉴욕연은 연결 실패)';
  /* 필요한 ZQ 월물 — 회의월의 다음 달에 또 회의가 있으면 '회의월 un-blend', 없으면 '다음 달 clean' */
  const plan = FEDWATCH_MEETINGS.map((mt) => {
    const [y, m, d] = mt.meeting.split('-').map(Number);
    const nm = m === 12 ? 1 : m + 1, ny = m === 12 ? y + 1 : y;
    const nextHas = FEDWATCH_MEETINGS.some((x) => { const [yy, mm] = x.meeting.split('-').map(Number); return yy === ny && mm === nm; });
    return Object.assign({}, mt, { y, m, d, clean: !nextHas, sym: nextHas ? zqSym(y, m) : zqSym(ny, nm), monthSym: zqSym(y, m), nextSym: zqSym(ny, nm) });
  });
  const syms = Array.from(new Set(plan.flatMap((x) => [x.sym, x.clean ? x.nextSym : x.monthSym])));
  const got = await Promise.all(syms.map((s) => fedYahooZQ(s).catch(() => null)));
  const zq = {};
  got.forEach((x) => { if (x) zq[x.sym] = x; });
  let pre = effr;
  const meetings = [];
  let lastQT = 0;
  for (const x of plan) {
    const c = zq[x.sym];
    if (!c) { meetings.push({ meeting: x.meeting, kst: x.kst, prob: null, missing: true }); continue; }
    const D = fedDaysInMonth(x.y, x.m);
    let post;
    if (x.clean) post = c.rate;
    else {
      const after = D - x.d;
      if (!(after > 0)) { meetings.push({ meeting: x.meeting, kst: x.kst, prob: null, missing: true }); continue; }
      post = (D * c.rate - x.d * pre) / after;
    }
    const diff = post - pre;
    const bp = diff * 100;
    let pr = Math.max(0, Math.min(1, Math.abs(diff) / 0.25));
    if (Math.abs(bp) < 1.5) pr = 0;               /* 1.5bp 미만 잡음은 동결로 */
    let hike = 0, cut = 0, hold = 0;
    if (bp >= 1.5) { hike = Math.round(pr * 100); hold = 100 - hike; }
    else if (bp <= -1.5) { cut = Math.round(pr * 100); hold = 100 - cut; }
    else { hold = 100; }
    const move = bp >= 1.5 ? 'hike' : bp <= -1.5 ? 'cut' : 'hold';
    meetings.push({
      meeting: x.meeting, kst: x.kst,
      prob: { cut, hold, hike }, move, sizeBp: 25,
      pricedFrom: x.clean ? 'clean' : 'un-blend', contract: x.sym.replace('.CBT', ''),
      moveBp: Math.round(bp * 10) / 10, pre: Math.round(pre * 1000) / 1000, post: Math.round(post * 1000) / 1000,
      contractPrice: c.price,
    });
    if (c.t > lastQT) lastQT = c.t;
    pre = post;
  }
  const upcoming = meetings.filter((m) => m.prob && Date.parse(m.kst) > now);
  const next = upcoming[0] || meetings.find((m) => m.prob) || null;
  if (!next) {
    return { ok: false, error: '연준 금리 선물(ZQ) 시세를 불러오지 못했어요', ts: now };
  }
  return {
    ok: true, ts: now, asOf: new Date(now).toISOString(),
    basis: { targetRange: [lower, upper], effr: Math.round(effr * 100) / 100, effrDate: ny ? ny.date : '', upperDate: ny ? ny.date : '', source: basisSrc },
    next,
    meetings,
    quoteTime: lastQT || 0,
    note: 'CME 30일 연방기금선물(ZQ) 가격으로 자체 계산한 시장 내재확률 · CME FedWatch 수치가 아님 · FOMC 일정 federalreserve.gov(공식 · 확정 전까지 예정) · 선물 시세 Yahoo 기준',
  };
}

/* ═══════════════════════════════════════════════════════════════════════════
   v4.12.94 · ☁️ 로그인 없는 PC ↔ 폰 자동 동기화 (익명 번들 · 개인정보 0건)
   ─ POST /sync/create  { syncKey?, payload?, updatedAt? } → { pairCode:'482-910', expiresAt, syncKey?, syncId, rev, updatedAt }
   ─ POST /sync/pair    { code:'482910' }                  → { syncKey, syncId, payload?, updatedAt, rev }
   ─ POST /sync/pull    { syncKey }                        → { payload?, updatedAt, rev, serverAt }
   ─ POST /sync/push    { syncKey, payload, updatedAt, baseRev } → { rev, updatedAt, serverAt } | 409 conflict
   ─ POST /sync/rotate  { syncKey }                        → { syncKey(새 키), syncId }
   · D1 테이블 2개: ml_sync_bundles(key_hash) · ml_sync_pairs(code_hash)
   · 서버가 아는 것 = 랜덤 키의 SHA-256 해시 + 시장 설정 JSON 뿐. 이메일·이름·IP 원문 저장 0.
   · 페어링 숫자 6자리 = 10분 만료 일회용 · 사용 즉시 key_sealed='' 로 지운다.
   · 용량 상한 256KB · 분당 요청 제한(메모리, isolate 단위) · 만료 행은 크론이 정리.
   ═══════════════════════════════════════════════════════════════════════════ */
const SYNC_MAX_BYTES = 256 * 1024;
const SYNC_PAIR_TTL_MS = 10 * 60 * 1000;
const SYNC_KEY_RE = /^[A-Za-z0-9_-]{32,64}$/;
const SYNC_RL = globalThis.__mlSyncRL || (globalThis.__mlSyncRL = new Map());
let SYNC_READY = false;

function syncBase64Url(bytes) {
  let bin = '';
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
function syncRandomKey() {
  const b = new Uint8Array(32); crypto.getRandomValues(b); return syncBase64Url(b);
}
function syncRandomCode() {
  /* 6자리 숫자 — 앞자리 0 허용(문자열 유지) */
  const b = new Uint32Array(1); crypto.getRandomValues(b);
  return String(b[0] % 1000000).padStart(6, '0');
}
async function syncSha256Hex(str) {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(String(str)));
  const u = new Uint8Array(buf);
  let out = '';
  for (let i = 0; i < u.length; i++) out += u[i].toString(16).padStart(2, '0');
  return out;
}
function syncFmtCode(code6) { return String(code6).slice(0, 3) + '-' + String(code6).slice(3); }
function syncNormCode(raw) {
  const s = String(raw == null ? '' : raw).replace(/[０-９]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0xFEE0)).replace(/\D/g, '');
  return s.length === 6 ? s : '';
}
function syncInt(v) { const n = Number(v); return (isFinite(n) && n > 0) ? Math.floor(n) : 0; }
async function syncEnsure(env) {
  if (!env.DB) return false;
  if (SYNC_READY) return true;
  try {
    await env.DB.prepare('CREATE TABLE IF NOT EXISTS ml_sync_bundles (sync_id TEXT PRIMARY KEY, key_hash TEXT NOT NULL UNIQUE, payload TEXT NOT NULL DEFAULT \'\', updated_at INTEGER NOT NULL DEFAULT 0, rev INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL, server_at INTEGER NOT NULL)').run();
    await env.DB.prepare('CREATE TABLE IF NOT EXISTS ml_sync_pairs (code_hash TEXT PRIMARY KEY, sync_id TEXT NOT NULL, key_sealed TEXT NOT NULL DEFAULT \'\', expires_at INTEGER NOT NULL, used_at INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL)').run();
    try { await env.DB.prepare('CREATE INDEX IF NOT EXISTS idx_ml_sync_pairs_sync ON ml_sync_pairs (sync_id, expires_at)').run(); } catch (_) {}
    try { await env.DB.prepare('CREATE INDEX IF NOT EXISTS idx_ml_sync_pairs_exp ON ml_sync_pairs (expires_at)').run(); } catch (_) {}
    SYNC_READY = true;
    return true;
  } catch (_) { return false; }
}
async function syncCleanup(env) {
  if (!env.DB) return;
  try { await env.DB.prepare('DELETE FROM ml_sync_pairs WHERE expires_at < ?1').bind(Date.now() - 86400000).run(); } catch (_) {}
}
/* 메모리 요청 제한 — isolate 단위 최선 노력(IP 원문은 저장하지 않는다) */
function syncRateOk(bucket, ip, limit, windowMs) {
  const now = Date.now();
  const k = bucket + '|' + (ip || 'anon');
  let a = SYNC_RL.get(k);
  if (!a || now - a.t > windowMs) { a = { t: now, n: 0 }; SYNC_RL.set(k, a); }
  a.n += 1;
  if (SYNC_RL.size > 4000) {
    for (const [kk, vv] of SYNC_RL) if (now - vv.t > 3600000) SYNC_RL.delete(kk);
    while (SYNC_RL.size > 4000) SYNC_RL.delete(SYNC_RL.keys().next().value);
  }
  return a.n <= limit;
}
function syncJsonErr(status, error, message, extra) {
  return jbody(Object.assign({ ok: false, error: error, message: message || '' }, extra || {}), status, { 'cache-control': 'no-store' });
}
function syncPayloadSize(payload) {
  try { return new TextEncoder().encode(JSON.stringify(payload)).length; } catch (_) { return Infinity; }
}
function syncParsePayload(txt) {
  if (!txt) return null;
  try { const v = JSON.parse(txt); return (v && typeof v === 'object' && !Array.isArray(v)) ? v : null; } catch (_) { return null; }
}
function syncValidUpdatedAt(v) {
  const n = Number(v);
  return (Number.isFinite(n) && n > 0 && n < 4102444800000) ? Math.round(n) : 0;
}

async function syncHandle(request, env, url, p) {
  if (request.method !== 'POST') return syncJsonErr(405, 'method', 'POST 로 불러 주세요.');
  if (!env.DB) return syncJsonErr(503, 'storage', '저장소를 준비 중이에요. 잠시 뒤 다시 해 주세요.');
  if (!(await syncEnsure(env))) return syncJsonErr(503, 'storage', '저장소를 준비 중이에요. 잠시 뒤 다시 해 주세요.');
  const ip = request.headers.get('cf-connecting-ip') || request.headers.get('x-real-ip') || 'anon';
  const clen = parseInt(request.headers.get('content-length') || '0', 10) || 0;
  if (clen > SYNC_MAX_BYTES + 4096) return syncJsonErr(413, 'too_large', '옮길 내용이 너무 커요(최대 256KB).');
  let raw = '';
  try { raw = await request.text(); } catch (_) { raw = ''; }
  if (raw.length > SYNC_MAX_BYTES + 4096) return syncJsonErr(413, 'too_large', '옮길 내용이 너무 커요(최대 256KB).');
  let body = null;
  try { body = raw ? JSON.parse(raw) : {}; } catch (_) { body = null; }
  if (!body || typeof body !== 'object' || Array.isArray(body)) return syncJsonErr(400, 'invalid_json', '요청을 읽지 못했어요.');

  /* ── /sync/create ── 새 번들 + 10분 일회용 6자리 코드 (이미 연결된 기기는 기존 번들에 기기를 추가) ── */
  if (p === '/sync/create') {
    if (!syncRateOk('create', ip, 20, 10 * 60 * 1000)) return syncJsonErr(429, 'rate', '너무 자주 만들었어요. 잠시 뒤 다시 해 주세요.', { retry: 60 });
    const now = Date.now();
    let syncKey = '', syncId = '', rev = 0, curUpdatedAt = 0, row = null;
    const givenKey = String(body.syncKey || '');
    if (givenKey) {
      if (!SYNC_KEY_RE.test(givenKey)) return syncJsonErr(400, 'invalid_key', '연결 정보가 올바르지 않아요.');
      const kh0 = await syncSha256Hex(givenKey);
      row = await env.DB.prepare('SELECT sync_id, rev, updated_at FROM ml_sync_bundles WHERE key_hash=?1').bind(kh0).first();
      if (!row) return syncJsonErr(401, 'invalid_key', '연결이 끊겼어요. 다시 연결해 주세요.');
      syncId = String(row.sync_id); rev = syncInt(row.rev); curUpdatedAt = Number(row.updated_at) || 0;
      syncKey = givenKey;
    } else {
      syncKey = syncRandomKey();
      syncId = syncRandomKey().slice(0, 22);
    }
    const kh = await syncSha256Hex(syncKey);
    let payloadRow = null;
    const atRaw = syncValidUpdatedAt(body.updatedAt) || now;
    let hasPayload = false;
    if (body.payload && typeof body.payload === 'object' && !Array.isArray(body.payload)) {
      const size = syncPayloadSize(body.payload);
      if (size > SYNC_MAX_BYTES) return syncJsonErr(413, 'too_large', '옮길 내용이 너무 커요(최대 256KB).');
      hasPayload = true;
      payloadRow = JSON.stringify(body.payload);
    }
    if (!row) {
      await env.DB.prepare('INSERT INTO ml_sync_bundles(sync_id,key_hash,payload,updated_at,rev,created_at,server_at) VALUES (?1,?2,?3,?4,?5,?6,?7)')
        .bind(syncId, kh, hasPayload ? payloadRow : '', hasPayload ? atRaw : 0, hasPayload ? 1 : 0, now, now).run();
      rev = hasPayload ? 1 : 0; curUpdatedAt = hasPayload ? atRaw : 0;
    } else if (hasPayload && atRaw > curUpdatedAt) {
      rev += 1;
      await env.DB.prepare('UPDATE ml_sync_bundles SET payload=?1, updated_at=?2, rev=?3, server_at=?4 WHERE sync_id=?5')
        .bind(payloadRow, atRaw, rev, now, syncId).run();
      curUpdatedAt = atRaw;
    }
    /* 이 번들의 옛 코드는 즉시 무효화 — 활성 코드는 항상 1개 */
    try { await env.DB.prepare('UPDATE ml_sync_pairs SET expires_at=?1, key_sealed=\'\' WHERE sync_id=?2 AND used_at=0').bind(now, syncId).run(); } catch (_) {}
    let code6 = '', codeHash = '', tries = 0;
    do {
      code6 = syncRandomCode();
      codeHash = await syncSha256Hex('mlsync-code:' + code6);
      const dup = await env.DB.prepare('SELECT 1 AS x FROM ml_sync_pairs WHERE code_hash=?1').bind(codeHash).first();
      if (!dup) break;
    } while (++tries < 5);
    const expiresAt = now + SYNC_PAIR_TTL_MS;
    await env.DB.prepare('INSERT INTO ml_sync_pairs(code_hash,sync_id,key_sealed,expires_at,used_at,created_at) VALUES (?1,?2,?3,?4,0,?5)')
      .bind(codeHash, syncId, syncKey, expiresAt, now).run();
    if (Math.random() < 0.2) { try { await syncCleanup(env); } catch (_) {} }
    const out = { ok: true, pairCode: syncFmtCode(code6), expiresAt: expiresAt, expiresInMs: SYNC_PAIR_TTL_MS, syncId: syncId, rev: rev, updatedAt: curUpdatedAt, reused: !!row };
    if (!givenKey) out.syncKey = syncKey;
    return jbody(out, 200, { 'cache-control': 'no-store' });
  }

  /* ── /sync/pair ── 6자리 코드(10분·일회용) → syncKey 교환 + 즉시 풀 동기화 ── */
  if (p === '/sync/pair') {
    if (!syncRateOk('pair', ip, 20, 10 * 60 * 1000)) return syncJsonErr(429, 'rate', '너무 많이 시도했어요. 잠시 뒤 다시 해 주세요.', { retry: 60 });
    const code6 = syncNormCode(body.code);
    if (!code6) return syncJsonErr(400, 'invalid_code', '숫자 6개를 넣어 주세요. 예) 482-910');
    const codeHash = await syncSha256Hex('mlsync-code:' + code6);
    const now = Date.now();
    const pair = await env.DB.prepare('SELECT sync_id, key_sealed, expires_at, used_at FROM ml_sync_pairs WHERE code_hash=?1').bind(codeHash).first();
    if (!pair) return syncJsonErr(404, 'invalid_code', '번호가 맞지 않아요. PC 화면의 숫자를 다시 확인해 주세요.');
    if (syncInt(pair.used_at) > 0) return syncJsonErr(410, 'used', '이미 한 번 쓴 번호예요. PC 화면에서 새 번호를 만들어 주세요.');
    if (Number(pair.expires_at) < now) {
      await env.DB.prepare('DELETE FROM ml_sync_pairs WHERE code_hash=?1').bind(codeHash).run();
      return syncJsonErr(410, 'expired', '10분이 지나 번호가 사라졌어요. PC 화면에서 번호를 다시 만들어 주세요.');
    }
    const syncKey = String(pair.key_sealed || '');
    if (!syncKey) return syncJsonErr(410, 'expired', '번호가 사라졌어요. PC 화면에서 번호를 다시 만들어 주세요.');
    /* 일회용 — 쓰는 즉시 키를 지운다 */
    await env.DB.prepare('UPDATE ml_sync_pairs SET used_at=?1, key_sealed=\'\' WHERE code_hash=?2').bind(now, codeHash).run();
    const b = await env.DB.prepare('SELECT sync_id, payload, updated_at, rev FROM ml_sync_bundles WHERE sync_id=?1').bind(String(pair.sync_id)).first();
    if (!b) return syncJsonErr(410, 'expired', '저장된 설정이 없어요. PC 화면에서 다시 시작해 주세요.');
    const out = { ok: true, syncKey: syncKey, syncId: String(b.sync_id), rev: syncInt(b.rev), updatedAt: Number(b.updated_at) || 0, serverAt: now, payload: syncParsePayload(b.payload) };
    return jbody(out, 200, { 'cache-control': 'no-store' });
  }

  /* ── /sync/pull · /sync/push · /sync/rotate ── 랜덤 syncKey(해시 일치)로만 접근 ── */
  const key = String(body.syncKey || '');
  if (!SYNC_KEY_RE.test(key)) return syncJsonErr(400, 'invalid_key', '연결 정보가 올바르지 않아요. 다시 연결해 주세요.');
  const keyHash = await syncSha256Hex(key);
  const b = await env.DB.prepare('SELECT sync_id, payload, updated_at, rev FROM ml_sync_bundles WHERE key_hash=?1').bind(keyHash).first();
  if (!b) return syncJsonErr(401, 'invalid_key', '연결이 끊겼어요. 다시 연결해 주세요.');
  const syncId = String(b.sync_id);
  const now = Date.now();
  const curRev = syncInt(b.rev);
  const curUpdatedAt = Number(b.updated_at) || 0;

  if (p === '/sync/pull') {
    if (!syncRateOk('pull|' + syncId, ip, 120, 60 * 1000)) return syncJsonErr(429, 'rate', '잠시 뒤 다시 시도해 주세요.', { retry: 10 });
    return jbody({ ok: true, syncId: syncId, rev: curRev, updatedAt: curUpdatedAt, serverAt: now, payload: syncParsePayload(b.payload) }, 200, { 'cache-control': 'no-store' });
  }

  if (p === '/sync/push') {
    if (!syncRateOk('push|' + syncId, ip, 60, 60 * 1000)) return syncJsonErr(429, 'rate', '잠시 뒤 다시 시도해 주세요.', { retry: 10 });
    if (!body.payload || typeof body.payload !== 'object' || Array.isArray(body.payload)) return syncJsonErr(400, 'invalid_payload', '저장할 내용이 비어 있어요.');
    const size = syncPayloadSize(body.payload);
    if (size > SYNC_MAX_BYTES) return syncJsonErr(413, 'too_large', '옮길 내용이 너무 커요(최대 256KB). 선(작도)을 조금 줄여 주세요.', { bytes: size });
    const at = syncValidUpdatedAt(body.updatedAt);
    if (!at) return syncJsonErr(400, 'invalid_time', '시간 값을 읽지 못했어요.');
    const hasBase = body.baseRev != null && body.baseRev !== '';
    const baseRev = parseInt(body.baseRev, 10) || 0;
    /* 낙관적 잠금 — 다른 기기가 먼저 저장했으면 최신 본을 돌려준다(덮어쓰기 방지) */
    if (hasBase && baseRev !== curRev) {
      return jbody({ ok: false, error: 'conflict', rev: curRev, updatedAt: curUpdatedAt, serverAt: now, payload: syncParsePayload(b.payload) }, 409, { 'cache-control': 'no-store' });
    }
    const nextRev = curRev + 1;
    await env.DB.prepare('UPDATE ml_sync_bundles SET payload=?1, updated_at=?2, rev=?3, server_at=?4 WHERE sync_id=?5')
      .bind(JSON.stringify(body.payload), at, nextRev, now, syncId).run();
    return jbody({ ok: true, syncId: syncId, rev: nextRev, updatedAt: at, serverAt: now }, 200, { 'cache-control': 'no-store' });
  }

  if (p === '/sync/rotate') {
    if (!syncRateOk('rotate|' + syncId, ip, 10, 60 * 60 * 1000)) return syncJsonErr(429, 'rate', '너무 자주 바꿨어요. 잠시 뒤 다시 해 주세요.', { retry: 60 });
    const newKey = syncRandomKey();
    const newHash = await syncSha256Hex(newKey);
    await env.DB.prepare('UPDATE ml_sync_bundles SET key_hash=?1, server_at=?2 WHERE sync_id=?3').bind(newHash, now, syncId).run();
    try { await env.DB.prepare('UPDATE ml_sync_pairs SET expires_at=?1, key_sealed=\'\' WHERE sync_id=?2').bind(now, syncId).run(); } catch (_) {}
    return jbody({ ok: true, rotated: true, syncKey: newKey, syncId: syncId, revokedAt: now, rev: curRev, updatedAt: curUpdatedAt }, 200, { 'cache-control': 'no-store' });
  }

  return syncJsonErr(404, 'not_found', '없는 기능이에요.');
}

export default {
  async fetch(request, env, ctx) {
    /* v1.10.19 · P0-1 — 요청마다 오리진을 계산해 AsyncLocalStorage 에 넣고 핸들러를 실행한다.
       같은 아이솔레이트에서 동시에 들어온 다른 오리진 요청이 하나도 섞이지 않는다. */
    const origin = request.headers.get('Origin') || '';
    const acao = (origin && originAllowed(origin)) ? origin : ACAO_FALLBACK;
    return ACAO_ALS.run({ acao }, () => handleFetch(request, env, ctx, origin, acao));
  },
  async scheduled(event, env, ctx) {
    return handleScheduled(event, env, ctx);
  },
};

async function handleFetch(request, env, ctx, origin, acao) {
    const url = new URL(request.url);
    const p = url.pathname;

    /* ── 오리진 잠금 ──
       Origin 헤더가 있는데 우리 사이트가 아니면 브라우저 요청이므로 즉시 403.
       (헤더가 없으면 curl·서버·워커 자체 호출 → 브라우저 차단과 무관하므로 통과)
       /health 는 상태 확인용이라 예외. */
    const isHealth = p === '/' || p === '/health';
    if (origin) {
      if (!originAllowed(origin)) {
        if (!isHealth) return jbody({ ok: false, error: 'origin not allowed', origin: origin.slice(0, 80) }, 403);
      }
    }
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: corsHeaders(acao) });
    try {
      if (p === '/' || p === '/health') {
        /* v1.10.28 · 공개 /health 에서 운영 정보(keyHint·gemini 키 개수·plazaAdmin 여부) 제거 — 상태 확인에 필요한 필드만 */
        return jbody({ ok: true, service: 'chartlive-proxy', v: WORKER_VERSION, site: SITE_VERSION, keys: !!env.KIS_APP_KEY && !!env.KIS_APP_SECRET,
          kv: !!env.KIS_KV, d1: !!env.DB, d1kv: true, ai: !!env.AI, aiModel: AI_OK_MODEL || '', aiPromptVer: AI_PROMPT_VER,
          feats: ['hangang', 'lotto', 'kr/overseas-ref', 'kr/overseas-candles', 'trend/futures', 'ranking/kr', 'ranking/us', 'sectors/kr', 'sectors/us', 'sectors/stocks', 'heatmap/kr', 'heatmap/us', 'heatmap/quotes', 'etf/kr', 'stocks/kr', 'poll', 'plaza/posts', 'plaza/react', 'prayer/list', 'prayer/add', 'prayer/amen', 'prayer/admin/delete', 'translate', 'ai/chat', 'ai/search', 'weather/kr', 'share', 'report/daily', 'report/live', 'report/list', 'visit', 'crypto/liq', 'crypto/liq-heatmap', 'investing/calendar', 'investing/futures', 'investing/candles', 'kis/trend/market', 'kis/trend/stock', 'nxt/market', 'turnover/daily', 'krx/close', 'short/root', 'short/top', 'short/stock', 'kr/market-funds', 'kr/credit-balance', 'supply/top', 'themes/kr', 'themes/kr/{no}', 'company/kr/{code}', 'company/us/{ticker}', 'paper/rank', 'lotto/log', 'lotto/hits', 'fedwatch', 'fx/usdkrw', 'fx/ref', 'source-flags', 'sync/create', 'sync/pair', 'sync/pull', 'sync/push', 'sync/rotate'],
          sameCred: !!env.KIS_APP_KEY && env.KIS_APP_KEY === env.KIS_APP_SECRET,
          flags: SOURCE_FLAGS, night: nightNow(), t: new Date().toISOString() });
      }

      if (p === '/fedwatch') {
        /* v4.12.69 · 🏛️ 연준 금리 확률 — Edge Cache 5분 · KV 쓰기 0 · v1.10.18 캐시 키 v2(FRED 시절 값 폐기) */
        let d = null;
        try { d = await edgeGetJson('fedwatch_v2', 300 * 1000); } catch (_) { d = null; }
        if (!d) {
          try { d = await fedwatchCompute(env); } catch (_) { d = null; }
          if (d && d.ok) { try { await edgePutJson('fedwatch_v2', d, 300); } catch (_) {} }
        }
        if (!d || !d.ok) {
          const last = await edgeGetJsonAny('fedwatch_v2_last').catch(() => null);
          if (last && last.ok) d = Object.assign({}, last, { stale: true });
        }
        if (!d) d = { ok: false, error: '연준 금리 확률 데이터를 불러오지 못했어요', ts: Date.now() };
        if (d && d.ok) { try { await edgePutJson('fedwatch_v2_last', d, 86400); } catch (_) {} }
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 300 : 60) });
      }

      /* v4.12.90 · /fx/ref — Frankfurter v2 일일 기준환율(참고·교차검증). 상업 이용 무료 · 출처: Exchange rates: Frankfurter (frankfurter.dev)
         Edge Cache 6시간 · 실시간 아님(각 중앙은행 하루 1회~수회 고시 블렌딩). */
      if (p === '/fx/ref') {
        if (!SOURCE_FLAGS.fxRef) return jbody({ ok: false, disabled: true, ts: Date.now() }, 200, { 'cache-control': 'public, max-age=60' });
        let d = null;
        try { d = await edgeGetJson('fx_ref_frankfurter_v1', 6 * 3600 * 1000); } catch (_) { d = null; }
        if (!d || !d.ok) {
          try { d = await fxRefFrankfurter(); if (d && d.ok) { try { await edgePutJson('fx_ref_frankfurter_v1', d, 6 * 3600); } catch (_) {} } } catch (_) { d = null; }
        }
        if (!d || !d.ok) d = { ok: false, error: 'fx ref unavailable', ts: Date.now() };
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 21600 : 300) });
      }

      /* v4.12.81 · P1-3 — 원/달러 주말·휴장 실시간(네이버 하나은행 고시). 앱이 CNBC KRW= 가 멈춘(UNCH/지연) 때만 호출 */
      if (p === '/fx/usdkrw') {
        let d = null;
        try { d = await edgeGetJson('fx_usdkrw_naver_v1', 30 * 1000); } catch (_) { d = null; }
        if (!d || !d.ok) {
          try {
            const n = await naverUsdkrw();
            if (n && n.value > 0) { d = { ok: true, value: n.value, pct: isFinite(n.pct) ? n.pct : null, ts: n.ts, at: n.at || '', src: 'Naver' }; try { await edgePutJson('fx_usdkrw_naver_v1', d, 30); } catch (_) {} }
          } catch (_) {}
        }
        if (!d || !d.ok) d = { ok: false, error: 'fx unavailable', ts: Date.now() };
        return jbody(d, 200, d.ok ? { 'cache-control': 'public, max-age=30' } : {});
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
        /* v4.9.9g · 마지막 거래 세션(야간장 마감가·주간장 마감)과 스파크라인을 붙인다 — Edge Cache(진행중 45초·마감 10분) */
        await Promise.all(out.map(async (r, i) => {
          if (!r || !r.ok) return;
          try { out[i] = await futDecorate(env, keys[i], r); } catch (_) { /* 실패해도 기존 시세 그대로 */ }
        }));
        const d = { ok: true, ts: now, night: nightNow(), items: out };
        memFut = { k: ids, t: now, d };
        return jbody(d, 200, { 'cache-control': 'public, max-age=2' });
      }

      /* 국내선물 현재가 : /kis/future?id=kospi200 또는 ?id=A01703&product=kospi200 */
      if (p === '/kis/future' || p === '/kis/price') {
        const id = url.searchParams.get('id') || 'kospi200';
        if (PRODUCTS[id]) return jbody(await priceOf(env, id), 200, { 'cache-control': 'public, max-age=2' });
        const prod = PRODUCTS[url.searchParams.get('product') || 'kospi200'];
        const r = await kisGet(env, '/uapi/domestic-futureoption/v1/quotations/inquire-price',
          { FID_COND_MRKT_DIV_CODE: prod.mkt, FID_INPUT_ISCD: id }, 'FHMIF10000000');
        if (r.status !== 200 || !r.json) return jbody({ ok: false, code: id, error: (r.text || '').slice(0, 160) }, 502, { 'cache-control': 'public, max-age=2' });
        return jbody(mapPrice(prod, prod.ko, id, r.json.output1 || {}), 200, { 'cache-control': 'public, max-age=2' });
      }

      if (p === '/kis/kospi200f') return jbody(await priceOf(env, 'kospi200'), 200, { 'cache-control': 'public, max-age=2' });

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
          /* v4.12.85 · 일봉 5개월 컷 제거 — 상장 초기 호가는 위의 거래량 1% 컷이 이미 걷어낸다(최대 봉 확보) */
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
        /* v4.8.23 · 선물 가격 상세 차트 세션 토글(주간 / 야간 / 전체)
           sess=day   → 주간(08:45~15:45) F 봉만 · sess=night → 야간(18:00~06:00) CM 봉만
           sess=all   → 직전 야간 세션 + 최근 주간 세션을 시간순으로 이어 붙인다
           지정이 없으면 기존처럼 지금 세션을 자동 선택한다. */
        const sessQ = String(url.searchParams.get('sess') || '').toLowerCase();
        const sessMode = ['day', 'night', 'all'].includes(sessQ) && prod.mkt !== 'CF' ? sessQ : '';
        /* 야간에는 야간선물(CM) 봉을 우선 — 지금 체결되는 세션을 보여준다 */
        const auto = prod.mkt === 'CF' ? 'CF' : (nightNow() ? 'CM' : 'F');
        const mkt = mktParam === 'AUTO' ? auto : mktParam;
        /* 한 세션을 조각내지 않고 다 담을 페이지 수 — 1분 기준 주간 5(420봉) · 야간 8(720봉) */
        const pagesFor = (winMin) => Math.max(2, Math.ceil(winMin / ((barSec / 60) * 102)));
        const plan = sessMode === 'night' ? [['CM', pagesFor(720)]]
          : sessMode === 'day' ? [['F', pagesFor(420)]]
          : sessMode === 'all' ? [['CM', pagesFor(720)], ['F', pagesFor(420)]]
          : [[mkt, barSec <= 60 ? (mkt === 'CM' ? 3 : 2) : barSec <= 300 ? 2 : 1]];
        const dayOnly = (b) => { const hm = String(b.t || '').slice(11, 16); return hm >= '08:45' && hm <= '15:45'; };
        /* v4.8.23 · 세션 필터 — 페이지가 이전 세션까지 넘어가므로 ‘최근 한 세션’만 남긴다 */
        const p0 = kstParts();
        const nSd = futNightSessionOf(p0), dSd = futDaySessionOf(p0);
        const nLo = ymdDash(nSd) + ' 18:00', nHi = ymdDash(shiftYmd(nSd, 1)) + ' 06:05';
        const dLo = ymdDash(dSd) + ' 08:45', dHi = ymdDash(dSd) + ' 15:45';
        const sessFilter = (mk, bs) => {
          if (sessMode === 'night' || sessMode === 'all') { if (mk === 'CM') bs = bs.filter((b) => b.t >= nLo && b.t <= nHi); }
          if (sessMode === 'day' || sessMode === 'all') { if (mk === 'F') bs = bs.filter((b) => b.t >= dLo && b.t <= dHi && dayOnly(b)); }
          return bs;
        };
        const fetchPart = async (mk, pg) => {
          const mkey = code + '|' + barSec + '|' + mk + '|' + pg;
          /* v4.8.23 · 15초 워밍 캐시 — 세션 토글을 빠르게 오가도 같은 KIS 페이지를 다시 받지 않는다 */
          const warm = lastMinute[mkey];
          if (warm && Date.now() - warm.t < 15000) {
            const bs0 = sessMode ? sessFilter(mk, warm.bars) : warm.bars;
            return { mk, bs: bs0, err: '', agg: '' };
          }
          let m = await minuteChart(env, code, mk, barSec, pg);
          if (!m.bars.length) {                                   // 첫 시도가 초당 제한에 걸리면 한 번 더
            await new Promise((r) => setTimeout(r, 400));
            m = await minuteChart(env, code, mk, barSec, pg);
          }
          if (m.bars.length) lastMinute[mkey] = { bars: m.bars, t: Date.now() };
          else {
            const c = lastMinute[mkey];
            if (c && Date.now() - c.t < 15 * 60 * 1000) m = { bars: c.bars, err: 'stale' };   // 직전 유효 봉 유지
          }
          let agg = '';
          if (!m.bars.length && barSec >= 120) {            // 2·4시간봉은 1시간봉을 묶는다
            const h = await minuteChart(env, code, mk, 3600, 2);
            m = { bars: h.bars, err: h.err };
            if (h.bars.length) agg = 'agg3600';
          }
          let bs = agg ? aggregate(m.bars, barSec / 3600) : m.bars;
          if (sessMode) bs = sessFilter(mk, bs);
          return { mk, bs, err: m.err || '', agg };
        };
        /* 전체(야간 + 주간)는 두 세션을 동시에 요청 — kisQueue(90ms 간격)가 제한을 지키며 응답 지연을 겹칩니다 */
        const gotParts = await Promise.all(plan.map(([mk, pg]) => fetchPart(mk, pg)));
        const parts = gotParts.map((g) => g.bs);
        const err = gotParts.map((g) => g.err).find(Boolean) || '';
        const note = gotParts.map((g) => g.agg).find(Boolean) || '';
        let outMkt = mkt;
        for (const g of gotParts) if (g.bs.length) outMkt = g.mk;
        /* 합치기(전체 = 야간 + 주간) — 같은 시각 봉은 하나만, 시간순 */
        const seenT = new Set();
        const bars = [].concat(...parts).filter((b) => (seenT.has(b.t) ? false : (seenT.add(b.t), true)))
          .sort((a, b) => (a.t < b.t ? -1 : a.t > b.t ? 1 : 0));
        return jbody({ ok: bars.length > 0, src: 'kis', id, code, expiry, interval: iv,
          mkt: sessMode === 'all' ? 'ALL' : (sessMode === 'night' ? 'CM' : (sessMode === 'day' ? 'F' : outMkt)),
          sess: sessMode || '', bars: bars.slice(-(sessMode ? 1300 : 500)), err, note },
          200, { 'cache-control': 'public, max-age=20' });
      }

      /* 홍콩 항셍 선물 최근월물 자동 : /kis/hkfront?id=HSI */
      if (p === '/kis/hkfront') {
        const base = url.searchParams.get('id') || 'HSI';
        const cands = hkSymbols(base, 3);
        const memKey = 'hk:' + base;
        /* v4.9.9h · 항셍 선물 참고 스파크(Yahoo ^HSI 1시간봉 32점) — 시세 조회와 동시에 받아 응답에 실어 준다 */
        const sparkP = (base === 'HSI') ? hsiRefSpark().catch(() => null) : Promise.resolve(null);
        for (const sym of cands) {
          try {
            const r = await overseasQuote(env, sym);
            if (r && r.ok) {
              const spark = await sparkP;
              const q = (spark && spark.length > 2) ? Object.assign({}, r, { spark }) : r;
              lastQuote[memKey] = { q: Object.assign({}, q, { id: 'hsif' }), t: Date.now(), night: true };
              return jbody(q, 200, { 'cache-control': 'public, max-age=2' });
            }
          } catch (_) { /* 다음 월물 시도 */ }
          await new Promise((res) => setTimeout(res, 300));
        }
        const c = lastQuote[memKey];
        if (c && Date.now() - c.t < 20 * 60 * 1000) {
          const spark = await sparkP;
          const q = (spark && spark.length > 2) ? Object.assign({}, c.q, { spark }) : c.q;
          return jbody(Object.assign({}, q, { stale: true }), 200, { 'cache-control': 'public, max-age=2' });
        }
        return jbody({ ok: false, id: base, symbols: cands, error: 'no quote' }, 200, { 'cache-control': 'public, max-age=2' });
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
        }, (r.status === 200 ? 200 : 502), { 'cache-control': 'public, max-age=5' });
      }

      /* v1.9.33 · site 4.12.30 · 일별 거래대금(KRX+NXT) 최근 10~20거래일 : /turnover/daily?days=15 (2분 Edge 캐시) */
      if (p === '/turnover/daily') {
        const days = Math.max(10, Math.min(20, parseInt(url.searchParams.get('days') || '15', 10) || 15));
        const d = await cachedJSON('turnover_daily_v2_' + days, 120000, () => turnoverDaily(env, days));
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 120 : 30) });
      }

      /* ── v1.9.25 · 🤝 코스피·코스닥 NXT 거래대금 : /nxt/market (30초 캐시 · 장외 180초 · 실패는 200 { ok:false })
         · ?daily=YYYYMMDD → nxtDaily(마감 후 일별 확정 기록: pre/main/aft/total · 시장 구분 없음) ── */
      if (p === '/nxt/market') {
        const dq = url.searchParams.get('daily');
        if (dq) {
          const dv = await nxtDaily(dq);
          return jbody(dv, 200, { 'cache-control': 'public, max-age=' + (dv && dv.ok ? 300 : 30) });
        }
        const d = await nxtMarket();
        const ttlS = (d && d.ok) ? (d.stale ? 5 : (nxtOpenNow() ? 30 : 180)) : 30;
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + ttlS });
      }

      /* 인베스팅닷컴 기준 지수 선물 4종 : /investing/futures */
      if (p === '/investing/futures') {
        if (!SOURCE_FLAGS.investing) return jbody({ ok: false, disabled: true, reason: 'investing scraping removed (v4.12.90) — HL hlq / CNBC 사용', ts: Date.now() }, 200, { 'cache-control': 'public, max-age=300' });
        const d = await investingFutures();
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 6 : 2) });
      }

      /* v1.9.21 · 인베스팅닷컴 지수 선물 차트 OHLC : /investing/candles?id=nqf&tf=pt15m&limit=500 */
      if (p === '/investing/candles') {
        if (!SOURCE_FLAGS.investing) return jbody({ ok: false, disabled: true, reason: 'investing scraping removed (v4.12.90) — HL candleSnapshot 사용', ts: Date.now() }, 200, { 'cache-control': 'public, max-age=300' });
        const d = await investingCandles(url.searchParams.get('id') || '', (url.searchParams.get('tf') || 'p1d').toLowerCase(), url.searchParams.get('limit'));
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 5 : 2) });
      }

      /* 인베스팅닷컴 실시간 경제 캘린더 : /investing/calendar (30초 캐시) */
      if (p === '/investing/calendar') {
        if (!SOURCE_FLAGS.investing) return jbody({ ok: false, disabled: true, events: [], reason: 'investing calendar removed (v4.12.90)', ts: Date.now() }, 200, { 'cache-control': 'public, max-age=300' });
        const d = await investingCalendar();
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 30 : 5) });
      }

      /* 업비트·빗썸 전체 코인 : /coin/tickers?ex=upbit|bithumb */
      if (p === '/coin/tickers') {
        const d = await coinTickers((url.searchParams.get('ex') || 'upbit').toLowerCase());
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 5 : 2) });
      }

      /* v1.9.24 · 코인 시총(KRW) symbol→시총 맵 : /coin/caps (10분 캐시 · 실패는 30초만 캐시) */
      if (p === '/coin/caps') {
        const d = await cachedJSONOk('coin_caps_v1', 10 * 60 * 1000, coinCaps);
        return jbody(d, d && d.ok ? 200 : 502, { 'cache-control': 'public, max-age=' + (d && d.ok ? 600 : 30) });
      }

      /* ── v4.9.2 · 💥 BTC·ETH 4대 거래소 종합 청산맵 : /crypto/liq (KV 쓰기 0 · Edge Cache 5~10초) ── */
      if (p === '/crypto/liq') {
        const d = await cryptoLiq();
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 5 : 2) });
      }

      /* ── v4.9.8 · 💥 코인글래스 스타일 청산 히트맵 : /crypto/liq-heatmap?sym=BTC|ETH&tf=5m|15m|1h|24h|3d|7d|1d|1w|1m (KV 쓰기 0) ── */
      if (p === '/crypto/liq-heatmap') {
        const tf = lhTf(url.searchParams.get('tf'));
        const sym = lhSym(url.searchParams.get('sym'));
        const d = await cryptoLiqHeat(sym, tf);
        if (url.searchParams.get('debug') === '1') {
          const errs = [];
          const dbg = [['OKX', () => lhOkxCandles(sym, tf)], ['OKXopen', () => lhOkxCandles(sym, tf, 'https://openapi.okx.com')], ['OKXus', () => lhOkxCandles(sym, tf, 'https://us.okx.com')], ['OKXeea', () => lhOkxCandles(sym, tf, 'https://eea.okx.com')], ['Gate', () => lhGateCandles(sym, tf, 'https://api.gateio.ws')], ['GateFx', () => lhGateCandles(sym, tf, 'https://fx-api.gateio.ws')], ['Bitget', () => lhBitgetCandles(sym, tf)], ['Coinbase', () => lhCoinbaseCandles(sym, tf)]].filter((x) => (x[0] !== 'Coinbase' || LH_TF[tf].cb) && (!/^Gate/.test(x[0]) || LH_TF[tf].gate));
          for (const [src, fn] of dbg) {
            try { const c = await fn(); errs.push(src + ' ok ' + c.length); } catch (e) { errs.push(src + ' ERR ' + String((e && e.message) || e)); }
          }
          if (d && d.ok) d.debug = errs.join(' | ');
          else return jbody({ ok: false, error: 'heatmap unavailable', detail: errs.join(' | ') }, 502, { 'cache-control': 'no-store' });
        }
        if (!d || !d.ok) return jbody({ ok: false, error: 'heatmap unavailable', detail: '' }, 502, { 'cache-control': 'no-store' });
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + Math.round(LH_TF[tf].ttl / 1000) });
      }

      /* ── v1.5.0 · 한투 KIS 투자자 매매동향 (1순위) + 네이버 폴백 · 20초 캐시 ──
         /kis/trend/market?market=KOSPI|KOSDAQ|FUT&days=30
         /kis/trend/stock?code=005930&days=120 */
      if (p === '/kis/trend/market') {
        const market = (url.searchParams.get('market') || 'KOSPI').toUpperCase();
        /* v4.8.23 · 해외선물 CFTC COT 포지션 — market=CFTC 로도 같은 경로에서 내려준다 */
        if (market === 'CFTC') {
          const d = await cachedJSON('cftc_m_v1', 30 * 60 * 1000, () => cftcCOT(env));
          return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 600 : 60) });
        }
        const days = Math.max(10, Math.min(160, parseInt(url.searchParams.get('days') || '30', 10) || 30));
        const ttl = days > 40 ? 120000 : 20000;
        const d = await cachedJSON('trend_m_' + market + '_' + days + (url.searchParams.get('intra') ? '_i' : ''), ttl, () => marketTrend(env, market, days, !!url.searchParams.get('intra')));
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + Math.round(ttl / 1000) });
      }
      if (p === '/kis/trend/stock') {
        const code = String(url.searchParams.get('code') || '').replace(/[^0-9A-Za-z]/g, '');
        if (!code) return jbody({ ok: false, error: 'code required' }, 400);
        const days = Math.max(12, Math.min(160, parseInt(url.searchParams.get('days') || '14', 10) || 14));
        const ttl = days > 40 ? 300000 : 20000;
        const d = await cachedJSON('trend_s_' + code + '_' + days, ttl, () => stockTrend(env, code, days));
        /* v1.9.28 · KIS 일별 종가를 KRX 정규장 종가 맵에도 넣어 둔다 */
        if (d && d.krxClose > 0 && d.krxDate && ctx && ctx.waitUntil) ctx.waitUntil(krxClosePut(env, code, d.krxClose, d.krxDate, d.krxPrevClose).catch(() => {}));
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + Math.round(ttl / 1000) });
      }

      /* ── v1.10.2 (site 4.12.40) · 📉 공매도 상위 30 + 종목별 일별 공매도 (KIS TR · Edge Cache 장중 120s / 마감 600s · KV 0) ── */
      if (p === '/short/top') {
        const mq = String(url.searchParams.get('mkt') || url.searchParams.get('market') || 'kospi').toLowerCase();
        const mkt = SHORT_MKT[mq] ? mq : 'kospi';
        const ttls = shortTtl();
        const d = await shortTop(env, mkt);
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + Math.round(ttls / 1000) });
      }
      if (p === '/short/stock') {
        const code = String(url.searchParams.get('code') || '').replace(/[^0-9A-Za-z]/g, '');
        if (!code) return jbody({ ok: false, error: 'code required' }, 400);
        const days = Math.max(5, Math.min(30, parseInt(url.searchParams.get('days') || '10', 10) || 10));
        const ttls = shortTtl();
        const d = await cachedJSON('short_stock_v1_' + code + '_' + days, ttls, () => shortStock(env, code, days));
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + Math.round(ttls / 1000) });
      }
      /* ── v1.10.2 · 🔥 수급주체별 상위 (네이버 trendForeignOrg · 외국인|기관 · ST만 · >100% 이상치 제외 · Edge Cache · KV 0) ── */
      /* v4.12.93 · ☁️ 로그인 없는 동기화 — /sync/create · /sync/pair · /sync/pull · /sync/push · /sync/rotate */
      if (p.indexOf('/sync/') === 0) return await syncHandle(request, env, url, p);
      /* ── v4.12.93 · 🌡️ 증시 체온계 — 금융위원회·금융투자협회 KOFIA 3종(예탁금·신용융자·반대매매·CMA) · 60영업일 ──
         메모리·Edge 6h + KIS_KV 6h 미러 · 실패 시 stale 7일 · 공공누리 제1유형(출처 표시) */
      if (p === '/kr/market-funds') {
        const d = await krMarketFunds(env);
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 21600 : 60) });
      }
      /* ── v4.12.93 · 📈 종목별 신용융자 잔고 추이 — 한투 KIS FHPST04760000 daily-credit-balance (기존 KIS 토큰 재사용) ──
         ?symbol=005930 (또는 ?code=005930) · ?days=40(5~120) · 장중 10분 / 마감 6시간 Edge + KIS_KV 1시간 미러 */
      if (p === '/kr/credit-balance') {
        const code = String(url.searchParams.get('symbol') || url.searchParams.get('code') || '').replace(/[^0-9A-Za-z]/g, '');
        if (!code) return jbody({ ok: false, error: 'symbol required' }, 400);
        const days = Math.max(5, Math.min(120, parseInt(url.searchParams.get('days') || '40', 10) || 40));
        const d = await krCreditBalance(env, code, days);
        const ttlMs = marketPhase() === 'open' ? 600000 : 21600000;
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? Math.round(ttlMs / 1000) : 60) });
      }
      if (p === '/supply/top') {
        const who = String(url.searchParams.get('who') || 'foreign').toLowerCase() === 'org' ? 'org' : 'foreign';
        const market = String(url.searchParams.get('market') || 'ALL').toUpperCase();
        const period = String(url.searchParams.get('period') || 'DAY').toUpperCase();
        const ttls = shortTtl();
        const d = await supplyTop(env, who, market, period);
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + Math.round(ttls / 1000) });
      }

      /* ── v1.5.0 · 뉴스 기사 상세/대표 이미지 프록시 (캔버스용 CORS) ── */
      if (p === '/news/article') {
        const target = url.searchParams.get('url') || '';
        if (!target) return jbody({ ok: false, error: 'url required' }, 400);
        if (!safeFetchUrl(target)) return jbody({ ok: false, error: 'bad url' }, 400);
        const key = 'art_v5_' + target;
        const d = await cachedJSON(key, 15 * 60 * 1000, () => newsArticle(target));
        return jbody(d, 200, { 'cache-control': 'public, max-age=60' });
      }
      if (p === '/news/img') {
        const target = url.searchParams.get('url') || '';
        const tu = safeFetchUrl(target);
        if (!tu) return jbody({ ok: false, error: 'bad url' }, 400);
        const ck = new Request('https://news-img.internal/' + encodeURIComponent(tu.toString()));
        const cache = caches.default;
        const hit = await cache.match(ck);
        if (hit) return new Response(hit.body, { status: 200, headers: { ...corsHeaders(), 'content-type': hit.headers.get('content-type') || 'image/jpeg', 'cache-control': 'public, max-age=86400', 'x-img': 'hit' } });
        const ctl = new AbortController();
        const timer = setTimeout(() => ctl.abort(), 12000);
        let r;
        try {
          r = await fetch(tu.toString(), {
            signal: ctl.signal,
            headers: {
              'user-agent': NAVER_UA, accept: 'image/avif,image/webp,image/*,*/*;q=0.8',
              referer: tu.origin + '/',
            },
          });
        } finally { clearTimeout(timer); }
        const ctype = r.headers.get('content-type') || '';
        if (!r.ok || !/^image\//.test(ctype)) return jbody({ ok: false, error: 'not image', status: r.status, ctype }, 502);
        const buf = await r.arrayBuffer();
        if (buf.byteLength > 6 * 1024 * 1024) return jbody({ ok: false, error: 'too large' }, 413);
        const res = new Response(buf, { status: 200, headers: { ...corsHeaders(), 'content-type': ctype, 'cache-control': 'public, max-age=86400' } });
        ctx.waitUntil(cache.put(ck, res.clone()));
        return res;
      }

      /* ── v1.5.0 · DRAMeXchange 현물가 + 과거 시계열 ── */
      if (p === '/dram/spot') {
        const d = await cachedJSON('dram_spot_v1', 120000, () => dramSpot());
        if (d && d.ok && d.sections) ctx.waitUntil(dramHistory(env, d.sections).catch(() => {}));
        return jbody(d, 200, { 'cache-control': 'public, max-age=60' });
      }
      if (p === '/dram/chart') {
        const key = url.searchParams.get('item') || '';
        const days = Math.max(7, Math.min(500, parseInt(url.searchParams.get('days') || '30', 10) || 30));
        let hist = gmemGet('dram_hist_v1', 5 * 60 * 1000);
        if (!hist) {
          try { hist = await kvD1FirstJson(env, 'dram_hist_v1', 0); } catch (_) {}
          if (hist) gmemSet('dram_hist_v1', hist);
        }
        const H = (hist && hist.items) || {};
        const it = key ? H[key] : null;
        if (!it) return jbody({ ok: false, item: key, days, error: 'no history yet', ts: Date.now() }, 200, { 'cache-control': 'public, max-age=30' });
        const from = shiftYmd(kstParts().ymd, -days).replace(/^(\d{4})(\d{2})(\d{2})$/, '$1-$2-$3');
        const pts = (it.pts || []).filter((x) => x[0] >= from);
        return jbody({ ok: pts.length > 0, item: key, name: it.n, sec: it.sec, days, src: 'kv-daily', pts, ts: Date.now() }, 200, { 'cache-control': 'public, max-age=300' });
      }

      if (p === '/kis/trend/debug') {
        const market = (url.searchParams.get('market') || 'KOSPI').toUpperCase();
        const M = MKT_KIS[market] || MKT_KIS.KOSPI;
        const today = kstParts().ymd;
        const out = { today };
        const code = url.searchParams.get('code');
        if (code) {
          out.stock = [];
          for (const back of [0, 1, 2]) {
            const rr = await kisGet(env, '/uapi/domestic-stock/v1/quotations/investor-trade-by-stock-daily', {
              FID_COND_MRKT_DIV_CODE: 'J', FID_INPUT_ISCD: code, FID_INPUT_DATE_1: shiftYmd(today, -back),
              FID_ORG_ADJ_PRC: '', FID_ETC_CLS_CODE: '',
            }, 'FHPTJ04160001', 15000);
            const a = rr.json ? investorRows(rr.json) : [];
            out.stock.push({ back, status: rr.status, msg: rr.json && (rr.json.msg1 || rr.json.msg_cd), n: a.length, first: a[0] || null, text: a.length ? '' : (rr.text || '').slice(0, 300) });
            await new Promise((res) => setTimeout(res, 400));
          }
          return jbody(out, 200, { 'cache-control': 'no-store' });
        }
        const r1 = await kisGet(env, '/uapi/domestic-stock/v1/quotations/inquire-investor-daily-by-market', {
          FID_COND_MRKT_DIV_CODE: 'U', FID_INPUT_ISCD: M.iscd, FID_INPUT_DATE_1: today,
          FID_INPUT_ISCD_1: M.mkt, FID_INPUT_DATE_2: today, FID_INPUT_ISCD_2: M.iscd,
        }, 'FHPTJ04040000', 15000);
        out.daily = { status: r1.status, text: (r1.text || '').slice(0, 2600) };
        if (r1.json) {
          const rowsArr = investorRows(r1.json);
          out.daily.count = rowsArr.length;
          out.daily.dates = rowsArr.slice(0, 3).map((x) => x.stck_bsop_date).concat(rowsArr.slice(-2).map((x) => x.stck_bsop_date));
          out.daily.sample = rowsArr[0];
        }
        const r2 = await kisGet(env, '/uapi/domestic-stock/v1/quotations/inquire-investor-time-by-market', {
          fid_input_iscd: M.mkt, fid_input_iscd_2: M.iscd,
        }, 'FHPTJ04030000', 12000);
        out.intra = { status: r2.status, text: (r2.text || '').slice(0, 2000) };
        if (r2.json) {
          const a = investorRows(r2.json);
          out.intra.count = a.length; out.intra.sample = a[0]; out.intra.keys = a[0] ? Object.keys(a[0]) : [];
        }
        const variants = [
          { FID_COND_MRKT_DIV_CODE: 'J', FID_INPUT_ISCD: '0001', FID_INPUT_ISCD_1: 'KSP', FID_INPUT_DATE_1: shiftYmd(today, -1) },
          { FID_COND_MRKT_DIV_CODE: 'J', FID_INPUT_ISCD: '0001', FID_INPUT_ISCD_1: 'KSP', FID_INPUT_DATE_1: shiftYmd(today, -1), FID_INPUT_HOUR_1: '153000' },
        ];
        out.tries = [];
        for (const vv of variants) {
          const rr = await kisGet(env, '/uapi/domestic-stock/v1/quotations/inquire-investor-time-by-market',
            Object.assign({}, vv, { FID_INPUT_HOUR_1: '153000' }), 'FHPPG04650201', 12000);
          const a = rr.json ? investorRows(rr.json) : [];
          out.tries.push({ p: vv, status: rr.status, msg: rr.json && (rr.json.msg1 || rr.json.msg_cd), n: a.length, sample: a[0] || null, text: (rr.text || '').slice(0, 1200) });
          await new Promise((res) => setTimeout(res, 400));
        }
        return jbody(out, 200, { 'cache-control': 'no-store' });
      }

      /* ── v4.12.92 · 🌙 주말·야간 24시간 해외가 (Hyperliquid xyz 무기한 선물 × 원/달러) ── */
      if (p === '/kr/overseas-ref') {
        const d = await krOverseasRefCached();
        return jbody(d, d && d.ok ? 200 : 502, { 'cache-control': 'public, max-age=' + (d && d.ok ? 10 : 5) });
      }
      /* ── v4.12.92 · 🌙 24시간 해외가 캔들 (Hyperliquid candleSnapshot, KV 쓰기 0) ── */
      if (p === '/kr/overseas-candles') {
        const idq = String(url.searchParams.get('id') || url.searchParams.get('code') || '').trim();
        const tfq = String(url.searchParams.get('tf') || '15m').trim();
        const d = await krOverseasCandlesCached(idq, tfq);
        const st = d && d.ok ? 200 : (d && d.status ? d.status : 502);
        return jbody(d, st, { 'cache-control': 'public, max-age=' + (d && d.ok ? 10 : 5) });
      }

      /* ── v1.6.0 · 한강 기온 (api.ivl.is · 5분 캐시) ── */
      if (p === '/hangang') {
        if (url.searchParams.get('dbg') === '1') {
          const dd = await hangangTemp(env, true);
          return jbody(dd, 200, { 'cache-control': 'no-store' });
        }
        const d = await cachedJSON('hangang_v2', 5 * 60 * 1000, () => hangangTemp(env));
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 60 : 20) });
      }
      /* ── v1.10.9 · 🎯 로또 "생성 번호 중 일치" — POST /lotto/log · GET /lotto/hits (기존 /lotto/stats HOT/COLD 와 분리) ── */
      if (p === '/lotto/log' || p === '/lotto/hits') {
        if (p === '/lotto/log') {
          if (request.method !== 'POST') return jbody({ ok: false, error: 'method not allowed' }, 405);
          const clen = parseInt(request.headers.get('content-length') || '0', 10) || 0;
          if (clen > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
          let body = null;
          try { const raw = await request.text(); if (raw.length > 4096) return jbody({ ok: false, error: 'payload too large' }, 413); body = raw ? JSON.parse(raw) : null; } catch (_) { body = null; }
          const ip = request.headers.get('cf-connecting-ip') || request.headers.get('x-forwarded-for') || '';
          const out = await lottoLogHandle(env, body, ip);
          return jbody(out.body, out.status, { 'cache-control': 'no-store' });
        }
        if (request.method !== 'GET') return jbody({ ok: false, error: 'method not allowed' }, 405);
        const cached = await edgeGetJson('lotto_hits_v1', 60000);
        if (cached && cached.ok) return jbody(cached, 200, { 'cache-control': 'public, max-age=60' });
        if (!env.DB) return jbody({ ok: false, error: 'storage unavailable' }, 503);
        try { await lottoHitsEnsure(env, 'lazy'); } catch (_) {}
        const d = await lottoHitsPayload(env);
        if (!d) return jbody({ ok: false, error: 'storage unavailable' }, 503);
        try { await edgePutJson('lotto_hits_v1', d, 90); } catch (_) {}
        return jbody(d, 200, { 'cache-control': 'public, max-age=60' });
      }
      /* ── v1.9.34 · 🎱 로또 6/45 (동행복권 공식 JSON 프록시 · Edge Cache · KV 0) ── */
      if (p === '/lotto' || p === '/lotto/latest' || p === '/lotto/stats') {
        if (p === '/lotto/stats') {
          const d = await cachedJSON('lotto_stats_v1', lottoCacheTtl(true), () => lottoStats());
          return jbody(d || { ok: false, error: 'stats failed' }, d && d.ok ? 200 : 502, { 'cache-control': 'public, max-age=' + (d && d.ok ? 3600 : 60) });
        }
        const rq = parseInt(url.searchParams.get('round') || '', 10);
        const wantRound = (p === '/lotto' && rq >= 1) ? rq : 0;
        const ttl = lottoCacheTtl(false);
        const key = wantRound ? ('lotto_r_v1_' + wantRound) : 'lotto_latest_v1';
        const d = await cachedJSON(key, ttl, () => lottoDetail(wantRound));
        const st = (d && d.ok) ? 200 : (wantRound && d && d.error === 'round not found' ? 404 : 502);
        return jbody(d || { ok: false, error: 'lotto failed' }, st, { 'cache-control': 'public, max-age=' + (d && d.ok ? Math.round(ttl / 1000) : 30) });
      }

      /* ── v4.8.16 · 조용한 방문자 집계 — POST /visit {clientId, path} · GET /visit ── */
      if (p === '/visit') {
        if (request.method === 'POST') {
          const clen = parseInt(request.headers.get('content-length') || '0', 10) || 0;
          if (clen > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
          let body = null;
          try { const raw = await request.text(); if (raw.length > 4096) return jbody({ ok: false, error: 'payload too large' }, 413); body = raw ? JSON.parse(raw) : {}; } catch (_) { body = null; }
          if (!body || typeof body !== 'object') return jbody({ ok: false, error: 'invalid json' }, 400);
          /* v1.10.21 · 요청 즉시 D1 저장 (D1 없으면 기존 KV 폴백) */
          const d = env.DB ? await visitRecordD1(env, body, request.headers.get('user-agent') || '') : await visitRecord(env, body, request.headers.get('user-agent') || '');
          return jbody(d, d.ok ? 200 : 503, { 'cache-control': 'no-store' });
        }
        const d = env.DB ? await visitSummaryD1(env) : await visitSummary(env);
        return jbody(d, 200, { 'cache-control': 'no-store' });
      }

      /* ── v1.6.0 · 선물 매매동향 + KV 일별 60거래일 누적 ── */
      if (p === '/trend/futures') {
        const d = await futuresTrend(env);
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d.ok ? 30 : 10) });
      }

      /* ── v4.8.23 · 해외선물 CFTC 공식 COT 포지션 (KV 6시간 캐시) ── */
      if (p === '/trend/cftc') {
        const d = await cachedJSON('cftc_m_v1', 30 * 60 * 1000, () => cftcCOT(env));
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 600 : 60) });
      }

      /* ── v1.6.0 · 국내 실시간 랭킹 : /ranking/kr?type=up|down|value&market=all|kospi|kosdaq ── */
      if (p === '/ranking/kr') {
        const tq0 = String(url.searchParams.get('type') || 'up').toLowerCase();
        const type = tq0 === 'value' ? 'value' : (tq0 === 'down' ? 'down' : 'up');
        const mkey = (url.searchParams.get('market') || 'all').toLowerCase();
        const market = RANK_MKT[mkey] != null ? RANK_MKT[mkey] : '';
        /* v4.8.26 · limit: 기본 10(홈 위젯) · 100위 모달은 limit=100 */
        const lim = rankLimit(url.searchParams.get('limit'), 10);
        /* v1.9.16 (사이트 v4.11.7) · 급등·거래대금 TOP 10 캐시 20초 → 15초 — 화면 라벨 `실시간 · 네이버·한투` */
        const d = await cachedJSON('rank_kr_' + type + '_' + (mkey || 'all') + '_' + lim, 15000, async () => {
          let list = null;
          let err = '';
          let prevDay = false;
          let fbUsed = false;
          try { list = await naverRanking(RANK_TYPES[type], market, lim); } catch (e) { err = String((e && e.message) || e); }
          if ((!list || !list.length) && type === 'up') {
            try { list = await naverUpFallback(market, lim); } catch (e2) { err += ' | ' + String((e2 && e2.message) || e2); }
          }
          /* v1.9.37 · 장전(09:00 전)에는 네이버 급등·급락 랭킹이 전 종목 0.00% 로 온다 —
             소라 P1-2: '급등TOP 전 종목 0.00%인데 실시간' → 0.00% 뿐이면 직전 거래일 기준(시총 상위 100)으로 대체하고 기준일을 붙인다.
             급락(down)은 네이버가 정렬을 무시해 급등 목록을 돌려주는 경우까지 걸러낸다(오름차순이 아니면 대체) */
          const pctOf = (it) => num((it.krx || it.nxt || {}).changeRate);
          const allZeroPct = (arr) => !arr || !arr.length || arr.every((it) => Math.abs(pctOf(it)) < 1e-9);
          const badDownOrder = type === 'down' && list && list.length > 1 && pctOf(list[0]) > pctOf(list[list.length - 1]);
          if ((type === 'up' || type === 'down') && (allZeroPct(list) || badDownOrder)) {
            try {
              const pv = await rankPrevFallback(env, market, lim, type);
              if (pv && Array.isArray(pv.list) && pv.list.length && (marketPhase() !== 'pre' || pv.list.some((it) => Math.abs(pctOf(it)) > 1e-9))) {
                list = pv.list; prevDay = !!pv.prevDay; fbUsed = true; err = '';
              }
            } catch (e3) { err += ' | ' + String((e3 && e3.message) || e3); }
          }
          /* v1.9.37 · 네이버 랭킹이 등락률을 반올림해서 살짝 뒤섞어 오는 경우가 있어(-12.07 다음 -12.13)
             표시값 기준 정렬을 한 번 더 보장한다 — 급등·급락·거래대금 모두. */
          if (Array.isArray(list) && list.length > 1) {
            const vOf = (it) => type === 'value' ? num((it.krx || it.nxt || {}).tradingValue) : pctOf(it);
            list = list.map((it, i) => ({ it, i, v: vOf(it) })).sort((a, b) => {
              const d = type === 'down' ? (a.v - b.v) : (b.v - a.v);
              return d || (a.i - b.i);
            }).map((x) => x.it);
          }
          const shaped = rankShape(list, type, mkey, lim);
          /* v1.10.13 · 소라 P2-6 — 급등·거래대금 TOP 에도 신규상장 배지(사유) 전파: 국내주식 목록의 listedAt 맵을 붙인다 */
          try {
            const sr = await stkKrRaw(env);
            const lm = {};
            (sr && sr.list || []).forEach((x) => { if (x && x.code && x.listedAt) lm[x.code] = x.listedAt; });
            shaped.rows = shaped.rows.map((r) => Object.assign({}, r, { listedAt: lm[r.code] || r.listedAt || '' }));
          } catch (_) {}
          const pDate = prevDay ? krxExpectedDate() : '';
          const dirTxt = type === 'down' ? '하락률' : '상승률';
          const note = prevDay ? ('장전이라 직전 거래일(' + pDate.slice(4, 6) + '.' + pDate.slice(6, 8) + ') 기준 ' + dirTxt + '이에요(시총 상위 종목)')
            : (fbUsed ? ('시총 상위 100종목 ' + dirTxt + ' 기준이에요') : (err ? String(err).slice(0, 120) : ''));
          return Object.assign({
            ok: shaped.rows.length > 0, src: list ? 'naver' : 'none', ts: Date.now(),
            phase: marketPhase(), today: kstParts().ymd, unit: '원', limit: lim, prevDay, prevDate: pDate, fbUsed,
          }, shaped, { note });
        });
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 15 : 5) });
      }

      /* ── v1.9.30 (site 4.12.25) · 미장 TOP 10 : /ranking/us?type=up|down|value&limit=10|100 ──
         foreignStock v2 — 한국어 종목명 · USD 거래대금 · 등락률 · 시간외(overMarketPriceInfo). KV 0회. */
      if (p === '/ranking/us') {
        const tq = String(url.searchParams.get('type') || 'up').toLowerCase();
        const type = tq === 'value' ? 'value' : (tq === 'down' ? 'down' : 'up');
        const lim = rankLimit(url.searchParams.get('limit'), 10);
        const ttl = heatTtlMs('us');
        const d = await cachedJSON('rank_us_v1_' + type + '_' + lim, ttl, async () => {
          let items = null, err = '';
          try { items = await usRankFetch(type); } catch (e) { err = String((e && e.message) || e); }
          const rows = usRankShape(items, type, lim);
          const ny = nyParts();
          const ph = usMarketPhase(ny);
          const out = {
            ok: rows.length > 0, src: items ? 'naver' : 'none', ts: Date.now(), type, limit: lim, unit: 'USD',
            phase: ph.phase, session: ph.session, today: kstParts().ymd, rows,
            note: err ? String(err).slice(0, 120) : '',
          };
          if (!out.ok) {
            try {
              const bak = await edgeGetJsonAny('rank_us_bak_v1_' + type);
              if (bak && Array.isArray(bak.rows) && bak.rows.length) return Object.assign({}, bak, { stale: true, note: out.note });
            } catch (_) {}
          } else {
            try { await edgePutJson('rank_us_bak_v1_' + type, out, 86400); } catch (_) {}
          }
          return out;
        });
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? Math.max(5, Math.round(ttl / 1000)) : 5) });
      }

      /* ── v1.9.30 (site 4.12.25) · 국장·미장 섹터별 강도 : /sectors/kr?sort=changeRate|tradingValue&limit=100 · /sectors/us?sort=… ── */
      if (p === '/sectors/kr' || p === '/sectors/us') {
        const mkt = p === '/sectors/kr' ? 'kr' : 'us';
        const sort = String(url.searchParams.get('sort') || 'changeRate').toLowerCase() === 'tradingvalue' ? 'tradingValue' : 'changeRate';
        const limRaw = parseInt(url.searchParams.get('limit') || '200', 10);
        const lim = Number.isFinite(limRaw) ? Math.max(1, Math.min(200, limRaw)) : 200;
        const ttl = heatTtlMs(mkt);
        const d = await cachedJSON('sectors_' + mkt + '_v1_' + sort, ttl, async () => {
          let raw = null, err = '';
          try {
            raw = mkt === 'kr'
              ? await cachedJSON('kr_sectors_raw_v1', ttl, krSectorsFetch)
              : await cachedJSON('us_sectors_raw_v1', ttl, usSectorsFetch);
          } catch (e) { err = String((e && e.message) || e); }
          const items = raw ? sectorShape(raw, mkt, sort, lim) : [];
          const out = {
            ok: items.length > 0, src: raw ? 'naver' : 'none', ts: Date.now(), market: mkt, sort, limit: lim,
            total: raw ? (mkt === 'kr' ? raw.filter((x) => String(x.code) !== '25').length : raw.length) : 0,
            mainMin: mkt === 'kr' ? SECTORS_MAIN_MIN_KR : SECTORS_MAIN_MIN_US,
            phase: mkt === 'kr' ? marketPhase() : usMarketPhase(nyParts()).phase,
            items, note: err ? String(err).slice(0, 120) : '',
          };
          if (!out.ok) {
            try {
              const bak = await edgeGetJsonAny('sectors_' + mkt + '_bak_v1_' + sort);
              if (bak && Array.isArray(bak.items) && bak.items.length) return Object.assign({}, bak, { stale: true, note: out.note });
            } catch (_) {}
          } else {
            try { await edgePutJson('sectors_' + mkt + '_bak_v1_' + sort, out, 86400); } catch (_) {}
          }
          return out;
        });
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? Math.max(5, Math.round(ttl / 1000)) : 5) });
      }

      /* ── v4.12.38 · 섹터 관련주 전체 : /sectors/stocks?mkt=kr|us&code=299 (섹터 클릭 모달용 · KV 0 · Edge Cache) ── */
      if (p === '/sectors/stocks') {
        const mkt = String(url.searchParams.get('mkt') || 'kr').toLowerCase() === 'us' ? 'us' : 'kr';
        const code = String(url.searchParams.get('code') || '').trim().slice(0, 24);
        if (!code) return jbody({ ok: false, error: 'code required' }, 400, { 'cache-control': 'public, max-age=30' });
        const ttl = Math.max(60e3, heatTtlMs(mkt));
        const d = await cachedJSON('sector_stocks_' + mkt + '_' + code + '_v1', ttl, async () => {
          let items = [];
          try { items = mkt === 'kr' ? await krSectorStocks(code) : await usSectorStocks(code); } catch (_) { items = []; }
          return {
            ok: items.length > 0, mkt, code, ts: Date.now(), count: items.length,
            phase: mkt === 'kr' ? marketPhase() : usMarketPhase(nyParts()).phase,
            items, note: items.length ? '' : 'sector stocks empty',
          };
        });
        let out = d;
        if (!out || !out.ok) {
          try { const bak = await edgeGetJsonAny('sector_stocks_' + mkt + '_' + code + '_bak_v1'); if (bak && bak.ok) out = Object.assign({}, bak, { stale: true }); } catch (_) {}
        } else {
          try { await edgePutJson('sector_stocks_' + mkt + '_' + code + '_bak_v1', out, 86400); } catch (_) {}
        }
        return jbody(out || { ok: false, mkt, code, count: 0, items: [] }, 200, { 'cache-control': 'public, max-age=' + (out && out.ok ? Math.max(30, Math.round(ttl / 1000)) : 15) });
      }

      /* ── v1.10.15 (site 4.12.59) · 🏢 기업·재무 합본 : /company/{kr|us}/{code} (0원 · Edge 6시간 · KV 0) ── */
      if (p.startsWith('/company/')) {
        const seg = p.split('/');
        const cr = await companyBundle(seg[2], seg.slice(3).join('/'));
        const d = cr.body;
        const cc = (cr.status === 200) ? 'public, max-age=' + (6 * 3600) : 'public, max-age=30';
        return jbody(d, cr.status, { 'cache-control': cc });
      }

      /* ── v1.10.3 (site 4.12.41) · 🔥 네이버 테마 264개(자동 확장) + 테마 구성종목·편입 사유 (0원 · Edge Cache · KV 0) ── */
      if (p === '/themes/kr') {
        const ttl = themeTtlMs('list');
        const d = await cachedJSON('themes_kr_list_v1', ttl, async () => {
          try {
            const items = themeShape(await krThemesFetch());
            const out = { ok: items.length > 0, src: 'naver', ts: Date.now(), market: 'kr', phase: marketPhase(),
              total: items.length, updatedAt: items.updatedAt || '', items: items.slice() };
            if (out.ok) { try { await edgePutJson('themes_kr_list_bak_v1', out, 86400); } catch (_) {} }
            return out;
          } catch (e) {
            const note = String((e && e.message) || e).slice(0, 120);
            try { const bak = await edgeGetJsonAny('themes_kr_list_bak_v1'); if (bak && bak.ok && Array.isArray(bak.items) && bak.items.length) return Object.assign({}, bak, { stale: true, note }); } catch (_) {}
            return { ok: false, src: 'none', ts: Date.now(), market: 'kr', phase: marketPhase(), total: 0, items: [], note };
          }
        });
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? Math.max(5, Math.round(ttl / 1000)) : 5) });
      }
      if (p.startsWith('/themes/kr/')) {
        const no = p.slice('/themes/kr/'.length).replace(/[^0-9]/g, '').slice(0, 8);
        if (!no) return jbody({ ok: false, error: 'theme no required' }, 400, { 'cache-control': 'public, max-age=30' });
        const ttl = themeTtlMs('detail');
        const d = await cachedJSON('themes_kr_item_v1_' + no, ttl, async () => {
          try {
            const det = await krThemeDetail(no);
            if (det.ok) { try { await edgePutJson('themes_kr_item_bak_v1_' + no, det, 86400); } catch (_) {} return det; }
            try { const bak = await edgeGetJsonAny('themes_kr_item_bak_v1_' + no); if (bak && bak.ok && Array.isArray(bak.stocks) && bak.stocks.length) return Object.assign({}, bak, { stale: true }); } catch (_) {}
            return det;
          } catch (e) {
            const note = String((e && e.message) || e).slice(0, 120);
            try { const bak = await edgeGetJsonAny('themes_kr_item_bak_v1_' + no); if (bak && bak.ok && Array.isArray(bak.stocks) && bak.stocks.length) return Object.assign({}, bak, { stale: true, note }); } catch (_) {}
            return { ok: false, no, src: 'none', ts: Date.now(), phase: marketPhase(), total: 0, stocks: [], note };
          }
        });
        return jbody(d || { ok: false, no, stocks: [] }, (d && d.ok) ? 200 : 404, { 'cache-control': 'public, max-age=' + (d && d.ok ? Math.max(5, Math.round(ttl / 1000)) : 15) });
      }

      /* ── v1.9.30 (site 4.12.25) · 국장·미장 세부 히트맵 : /heatmap/kr · /heatmap/us (12섹터 × 최대 12종목)
         v1.10.7 · 2트랙 — 구조(트랙 1) 캐시를 장중 15분 · 주말 6시간으로 늘리고, 가격·등락률은 /heatmap/quotes/{mkt}로 8초마다 덧칠 */
      if (p === '/heatmap/kr' || p === '/heatmap/us') {
        const mkt = p === '/heatmap/kr' ? 'kr' : 'us';
        const ttl = heatTtlMs(mkt);
        const d = await cachedJSON('heatmap_' + mkt + '_v2', ttl, async () => {
          try {
            const out = mkt === 'kr' ? await krHeatmapBuild() : await usHeatmapBuild();
            if (out && out.ok) { try { await edgePutJson('heatmap_' + mkt + '_bak_v1', out, 86400); } catch (_) {} }
            return out;
          } catch (e) {
            const msg = String((e && e.message) || e).slice(0, 120);
            try {
              const bak = await edgeGetJsonAny('heatmap_' + mkt + '_bak_v1');
              if (bak && bak.ok) return Object.assign({}, bak, { stale: true, note: msg });
            } catch (_) {}
            return { ok: false, src: 'none', ts: Date.now(), market: mkt, sectors: [], count: 0, note: msg };
          }
        });
        const out = d ? Object.assign({}, d, { track: 1, structTtlMs: ttl }) : d;
        return jbody(out, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? Math.max(5, Math.round(Math.min(ttl, 300000) / 1000)) : 5) });
      }

      /* ── v1.10.7 · 🗺️ 히트맵 트랙 2 — 가격·등락률 덧칠 (/heatmap/quotes/kr · /heatmap/quotes/us)
         Edge Cache 8초(장중) / 60초(장외) / 300초(주말) · KV 0 · 무거운 구조 캐시(heatmap_{mkt}_v2) 재사용 */
      if (p === '/heatmap/quotes/kr' || p === '/heatmap/quotes/us') {
        const mkt = p === '/heatmap/quotes/kr' ? 'kr' : 'us';
        const plan = heatQuotePlan(mkt);
        const struct = await cachedJSON('heatmap_' + mkt + '_v2', heatTtlMs(mkt), async () => {
          try {
            const out = mkt === 'kr' ? await krHeatmapBuild() : await usHeatmapBuild();
            if (out && out.ok) { try { await edgePutJson('heatmap_' + mkt + '_bak_v1', out, 86400); } catch (_) {} }
            return out;
          } catch (e) {
            const bak = await edgeGetJsonAny('heatmap_' + mkt + '_bak_v1');
            return (bak && bak.ok) ? Object.assign({}, bak, { stale: true }) : { ok: false, sectors: [] };
          }
        });
        const q = await cachedJSON('heatmap_quotes_' + mkt + '_v1', plan.ttl, async () => {
          try {
            const out = await heatQuotesBuild(mkt, struct);
            return out && out.ok ? Object.assign(out, { ok: true, market: mkt, ts: Date.now(), track: 2, live: plan.live, phase: plan.phase, ttl: plan.ttl }) : out;
          } catch (e) {
            return { ok: false, market: mkt, ts: Date.now(), error: String((e && e.message) || e).slice(0, 120), quotes: {} };
          }
        });
        if (q && q.ok) return jbody(q, 200, { 'cache-control': 'public, max-age=' + Math.max(4, Math.round(plan.ttl / 1000)) });
        return jbody(q || { ok: false, quotes: {} }, 503, { 'cache-control': 'no-store' });
      }

      /* ── v1.9.28 · KRX 정규장 종가 — /krx/close?codes=005930,000660 ──
         앱이 홈·관심종목의 국내주식에 쓴다. KV 맵에서 즉시 응답하고, 빈 종목은 뒤에서 KIS 일별로 채운다. */
      if (p === '/krx/close') {
        const codes = String(url.searchParams.get('codes') || '').split(',').map((s) => s.trim()).filter((s) => /^[0-9A-Za-z]{6}$/.test(s)).slice(0, 60);
        const mk = await krxCloseLoad(env);
        const map = {};
        for (const c of codes) { const e = mk.map[c]; if (e && e.p > 0) map[c] = { p: e.p, d: e.d, prev: e.prev || null }; }
        if (codes.length && ctx && ctx.waitUntil) ctx.waitUntil(krxCloseFill(env, codes).catch(() => {}));
        return jbody({ ok: true, exp: krxExpectedDate(), map, ts: Date.now() }, 200, { 'cache-control': 'public, max-age=20' });
      }

      /* ── v4.8.27 · 국내 상장 ETF : /etf/kr?sort=cap|value|up|down&tab=0~7&q=&limit=60 ── */
      if (p === '/etf/kr') {
        const sortQ = String(url.searchParams.get('sort') || 'cap').toLowerCase();
        const sort = ETF_SORTS.includes(sortQ) ? sortQ : 'cap';
        const tab = etfTabParam(url.searchParams.get('tab'));
        const q = String(url.searchParams.get('q') || '').trim().slice(0, 40);
        const lim = etfLimitParam(url.searchParams.get('limit'));
        try {
          const raw = await etfKrRaw(env);
          const shaped = etfKrShape(raw.list, sort, tab, q, lim);
          return jbody({
            ok: true, src: raw.src, ts: Date.now(), dataTs: raw.ts, unit: { val: '원', cap: '억원' },
            navDate: krxExpectedDate(),   /* v1.9.28 · NAV 기준일 */
            sort, tab, q, limit: lim, total: raw.list.length, matched: shaped.matched,
            counts: shaped.counts, items: shaped.items,
          }, 200, { 'cache-control': 'public, max-age=15' });
        } catch (e) {
          return jbody({ ok: false, error: String((e && e.message) || e).slice(0, 160) }, 502);
        }
      }

      /* ── v4.8.29 · 국내 주식 : /stocks/kr?sort=cap|value|up|down&tab=all|kospi|kosdaq|semi|…&q=&limit=60 ── */
      if (p === '/stocks/kr') {
        const sortQ = String(url.searchParams.get('sort') || 'cap').toLowerCase();
        const sort = STK_KR_SORTS.includes(sortQ) ? sortQ : 'cap';
        const tab = stkKrTabParam(url.searchParams.get('tab'));
        const q = String(url.searchParams.get('q') || '').trim().slice(0, 40);
        const lim = stkKrLimitParam(url.searchParams.get('limit'));
        try {
          const raw = await stkKrRaw(env);
          const shaped = stkKrShape(raw.list, sort, tab, q, lim);
          /* v1.9.28 · KRX 정규장 종가(있으면) 첨부 + 비어 있는 종목은 뒤에서 KIS 일별로 조금씩 채운다 */
          const mk = await krxCloseLoad(env);
          const items = shaped.items.map((x) => {
            const e = mk.map[x.code];
            return (e && e.p > 0) ? Object.assign({}, x, { krxClose: e.p, krxDate: e.d }) : x;
          });
          if (ctx && ctx.waitUntil) ctx.waitUntil(krxCloseFill(env, shaped.items.map((x) => x.code)).catch(() => {}));
          return jbody({
            ok: true, src: raw.src, ts: Date.now(), dataTs: raw.ts, unit: { price: '원', value: '원', cap: '원' },
            sort, tab, q, limit: lim, total: raw.list.length, matched: shaped.matched,
            counts: shaped.counts, items,
          }, 200, { 'cache-control': 'public, max-age=15' });
        } catch (e) {
          return jbody({ ok: false, error: String((e && e.message) || e).slice(0, 160) }, 502);
        }
      }

      /* ── v1.6.0 · 1일 1투표 + 한줄 의견 (GET 조회 / POST 투표) ── */
      if (p === '/poll') {
        const today = kstParts().ymd;
        const qcid = String(url.searchParams.get('clientId') || '').slice(0, 64);
        if (request.method === 'POST') {
          const ip = request.headers.get('cf-connecting-ip') || request.headers.get('x-forwarded-for') || '';
          if (!pollRateOk(ip) || !(await pollRateOkKV(env, ip))) {
            return jbody({ ok: false, error: 'too many requests', message: '너무 빠르게 여러 번 보냈어요. 잠시 뒤 다시 시도해 주세요.' }, 429);
          }
          const clen = parseInt(request.headers.get('content-length') || '0', 10) || 0;
          if (clen > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
          let body = null;
          try {
            const raw = await request.text();
            if (raw.length > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
            body = raw ? JSON.parse(raw) : {};
          } catch (_) { body = null; }
          if (!body || typeof body !== 'object') return jbody({ ok: false, error: 'invalid json' }, 400);
          const choice = String(body.choice || '').toLowerCase();
          if (choice !== 'up' && choice !== 'down') return jbody({ ok: false, error: "choice must be 'up' or 'down'" }, 400);
          /* clientId 가 없으면 IP 로 신원을 잡아 1일 1투표를 지킨다 */
          const cid = String(body.clientId || qcid || (ip ? 'ip:' + ip : '')).slice(0, 64);
          const st = await pollLoad(env, today);
          const idh = cid ? hash32(cid) : '';
          const nick = pollSanitize(body.nick, POLL_NICK_MAX) || '익명';
          if (idh && st.ids[idh]) {
            /* v4.8.0 — 이미 투표한 사용자라도 '한줄 의견'은 받는다.
               집계(up/down)는 절대 늘리지 않고, 그때 고른 choice 로 의견만 남긴다.
               스팸·링크·태그 검사(닉네임 포함)와 IP 레이트 리미트는 투표와 똑같이 적용된다. */
            if (pollSpammy(nick)) return jbody({ ok: false, error: '닉네임에 링크나 광고 문구는 쓸 수 없어요.' }, 400);
            let c2 = pollSanitize(body.comment, POLL_COMMENT_MAX);
            if (!c2) {
              return jbody(Object.assign(pollShape(st, today, cid), {
                saved: false, duplicate: true, message: '이미 투표했어요. 대신 한줄 의견은 남길 수 있어요.',
              }));
            }
            let cBlocked = false;
            if (pollSpammy(c2)) { c2 = ''; cBlocked = true; }
            let cSaved = false;
            if (c2) {
              /* 같은 사람이 같은 문구를 다시 보내면(재시도·대기줄) 한 번만 남긴다 */
              const dup = (st.comments || []).some((c) => c && c.comment === c2 && c.nick === nick);
              if (!dup) {
                const now2 = kstParts().date;
                st.comments.unshift({
                  nick, choice: st.ids[idh], comment: c2,
                  at: pad2(now2.getUTCHours()) + ':' + pad2(now2.getUTCMinutes()), ts: Date.now(),
                });
                st.comments = st.comments.slice(0, POLL_COMMENTS_KEEP);
                await pollSave(env, st);
              }
              cSaved = true;
            }
            return jbody(Object.assign(pollShape(st, today, cid), {
              saved: cSaved, duplicate: true, commentOnly: true, commentSaved: cSaved, commentBlocked: cBlocked,
              message: cBlocked
                ? '링크·광고 문구가 있어 의견은 저장하지 않았어요. (투표는 그대로 유지)'
                : '의견을 남겼어요. (투표 집계는 그대로)',
            }));
          }
          if (pollSpammy(nick)) return jbody({ ok: false, error: '닉네임에 링크나 광고 문구는 쓸 수 없어요.' }, 400);
          let comment = pollSanitize(body.comment, POLL_COMMENT_MAX);
          let commentBlocked = false;
          if (comment && pollSpammy(comment)) { comment = ''; commentBlocked = true; }
          if (choice === 'up') st.up += 1; else st.down += 1;
          if (idh) {
            st.ids[idh] = choice;
            const keys = Object.keys(st.ids);
            if (keys.length > POLL_IDS_MAX) for (const k of keys.slice(0, keys.length - POLL_IDS_MAX)) delete st.ids[k];
          }
          if (comment) {
            const now = kstParts().date;
            st.comments.unshift({
              nick, choice, comment,
              at: pad2(now.getUTCHours()) + ':' + pad2(now.getUTCMinutes()), ts: Date.now(),
            });
            st.comments = st.comments.slice(0, POLL_COMMENTS_KEEP);
          }
          await pollSave(env, st);
          return jbody(Object.assign(pollShape(st, today, cid), { saved: true, commentBlocked }));
        }
        const st = await pollLoad(env, today);
        return jbody(pollShape(st, today, qcid), 200, { 'cache-control': 'no-store' });
      }

      /* ── v4.8.28 · 🎡 개미 놀이터 : 실시간 한줄 대나무숲 (GET 목록 / POST 글 / POST 리액션) ── */
      if (p === '/plaza/posts' || p === '/plaza/react' || p === '/plaza/admin/verify' || p === '/plaza/admin/delete' || p === '/plaza/admin/pin') {
        const ip = request.headers.get('cf-connecting-ip') || request.headers.get('x-forwarded-for') || '';
        if (p.indexOf('/plaza/admin/') === 0 && request.method !== 'POST') return jbody({ ok: false, error: 'POST only' }, 405);
        if (request.method === 'POST') {
          const clen = parseInt(request.headers.get('content-length') || '0', 10) || 0;
          if (clen > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
          let body = null;
          try {
            const raw = await request.text();
            if (raw.length > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
            body = raw ? JSON.parse(raw) : {};
          } catch (_) { body = null; }
          if (!body || typeof body !== 'object') return jbody({ ok: false, error: 'invalid json' }, 400);
          const cid = String(body.clientId || url.searchParams.get('clientId') || '').slice(0, 64);
          const who = cid ? 'cid:' + cid : (ip ? 'ip:' + ip : '');
          /* ── v4.8.30 · 🛡️ 관리자 PIN 검증 → 서명 토큰 ── */
          if (p === '/plaza/admin/verify') {
            if (!env.PLAZA_ADMIN_PIN) return jbody({ ok: false, error: 'admin not configured', message: '관리자 비밀번호가 아직 설정되지 않았어요.' }, 503);
            const fails = await plazaAdminFail(env, ip, null);
            if (fails >= PLAZA_ADMIN_FAIL_MAX) return jbody({ ok: false, error: 'too many attempts', message: '잠시 뒤에 다시 시도해 주세요.' }, 429);
            if (!plazaPinEq(body.pin, env.PLAZA_ADMIN_PIN)) {
              await plazaAdminFail(env, ip, true);
              return jbody({ ok: false, error: 'invalid pin', message: '비밀번호가 맞지 않아요.' }, 401);
            }
            await plazaAdminFail(env, ip, false);
            const tk = await plazaAdminSign(env);
            if (!tk) return jbody({ ok: false, error: 'sign failed' }, 500);
            return jbody({ ok: true, token: tk.token, exp: tk.exp }, 200, { 'cache-control': 'no-store' });
          }
          const st = await plazaLoad(env);
          /* ── v4.8.30 · 🛡️ 관리자 글 삭제 / 공지 고정 ── */
          if (p === '/plaza/admin/delete' || p === '/plaza/admin/pin') {
            const token = String(body.token || request.headers.get('x-admin-token') || '');
            if (!(await plazaAdminCheck(env, token))) return jbody({ ok: false, error: 'invalid token' }, 401);
            const id = String(body.id || '').slice(0, 40);
            const idx = st.posts.findIndex((x) => x.id === id);
            if (idx < 0) return jbody({ ok: false, error: 'post not found' }, 404);
            if (p === '/plaza/admin/delete') {
              st.posts.splice(idx, 1);
              if (st.rx[id]) delete st.rx[id];
              await plazaSave(env, st);
              return jbody({ ok: true, id, deleted: true, count: st.posts.length }, 200, { 'cache-control': 'no-store' });
            }
            const post = st.posts[idx];
            post.pin = body.pinned === undefined ? !post.pin : !!body.pinned;
            await plazaSave(env, st);
            return jbody({ ok: true, id, pin: !!post.pin, count: st.posts.length }, 200, { 'cache-control': 'no-store' });
          }
          if (p === '/plaza/posts') {
            const wait = await plazaCooldown(env, ['ip:' + ip, cid ? 'cid:' + cid : ''], st);
            if (wait > 0) {
              return jbody({ ok: false, error: 'cooldown', retry: wait, message: '너무 빨라요! ' + wait + '초 뒤에 다시 남겨주세요.' }, 429);
            }
            const nick = plazaSanitize(body.nick, PLAZA_NICK_MAX) || '익명';
            let text = plazaSanitize(body.text, PLAZA_TEXT_MAX);
            if (!text) return jbody({ ok: false, error: 'text required', message: '한 줄 내용을 적어주세요.' }, 400);
            if (pollSpammy(nick)) return jbody({ ok: false, error: 'nick blocked', message: '닉네임에 링크·광고·태그는 쓸 수 없어요.' }, 400);
            if (pollSpammy(text)) return jbody({ ok: false, error: 'text blocked', message: '링크·광고·전화번호·태그가 들어간 글은 올릴 수 없어요.' }, 400);
            const post = { id: plazaId(), nick, text, ts: Date.now(), like: 0, lol: 0, cry: 0, fire: 0 };
            st.posts.unshift(post);
            await plazaStamp(env, ['ip:' + ip, cid ? 'cid:' + cid : ''], st);
            await plazaSave(env, st);
            return jbody({ ok: true, post: plazaPostOut(post, null), count: st.posts.length }, 200, { 'cache-control': 'no-store' });
          }
          /* /plaza/react — 4감정 독립 복수 토글 (v4.8.30 · like/lol/cry/fire 각각 따로 켜고 끈다) */
          const id = String(body.id || '').slice(0, 40);
          const type = PLAZA_RX.includes(String(body.type || '')) ? String(body.type) : '';
          if (!id || !type) return jbody({ ok: false, error: 'id and type(like|lol|cry|fire) required' }, 400);
          if (!who) return jbody({ ok: false, error: 'clientId required' }, 400);
          const post = st.posts.find((x) => x.id === id);
          if (!post) return jbody({ ok: false, error: 'post not found' }, 404);
          const ch = hash32(who);
          if (!st.rx[id] || typeof st.rx[id] !== 'object') st.rx[id] = {};
          const prevSet = {};
          for (const k of plazaMineOf(st.rx[id][ch])) prevSet[k] = true;
          let on = false;
          if (prevSet[type]) {
            delete prevSet[type];
            post[type] = Math.max(0, num(post[type]) - 1);
          } else {
            prevSet[type] = true;
            post[type] = num(post[type]) + 1;
            on = true;
          }
          const mine = PLAZA_RX.filter((k) => prevSet[k]);
          if (mine.length) st.rx[id][ch] = prevSet; else delete st.rx[id][ch];
          await plazaSave(env, st);
          return jbody({ ok: true, id, type, on, like: Math.max(0, num(post.like)), lol: Math.max(0, num(post.lol)),
            cry: Math.max(0, num(post.cry)), fire: Math.max(0, num(post.fire)), mine }, 200, { 'cache-control': 'no-store' });
        }
        /* GET /plaza/posts */
        const cid = String(url.searchParams.get('clientId') || '').slice(0, 64);
        const who = cid ? 'cid:' + cid : (ip ? 'ip:' + ip : '');
        const ch = who ? hash32(who) : '';
        const st = await plazaLoad(env);
        const sorted = st.posts.slice().sort((a, b) => ((b.pin ? 1 : 0) - (a.pin ? 1 : 0)) || (num(b.ts) - num(a.ts)));
        return jbody({
          ok: true, ts: Date.now(), count: st.posts.length,
          posts: sorted.map((x) => plazaPostOut(x, ch && st.rx[x.id] ? st.rx[x.id][ch] : null)),
        }, 200, { 'cache-control': 'no-store' });
      }

      /* ── v4.8.31b · 🕯️ 기도매매 전광판 — GET /prayer/list · POST /prayer/add · /prayer/amen · /prayer/admin/delete ── */
      if (p === '/prayer/list' || p === '/prayer/add' || p === '/prayer/amen' || p === '/prayer/admin/delete') {
        const ip = request.headers.get('cf-connecting-ip') || request.headers.get('x-forwarded-for') || '';
        if (p === '/prayer/admin/delete' && request.method !== 'POST') return jbody({ ok: false, error: 'POST only' }, 405);
        if (p === '/prayer/list') {
          if (request.method !== 'GET') return jbody({ ok: false, error: 'GET only' }, 405);
          const cid0 = String(url.searchParams.get('clientId') || '').slice(0, 64);
          const who0 = cid0 ? 'cid:' + cid0 : (ip ? 'ip:' + ip : '');
          const ch0 = who0 ? hash32(who0) : '';
          const st0 = await prayerLoad(env);
          const now0 = Date.now();
          const items0 = st0.items.slice().sort((a, b) => num(b.ts) - num(a.ts)).slice(0, PRAYER_MAX);
          let out0 = items0.map((x) => {
            const o1 = prayerOut(x, ch0 && st0.amens[x.id] ? st0.amens[x.id][ch0] : null);
            /* v4.9.5 · 실제 유저 글도 시간이 지나면 아멘이 1개씩 자연스럽게 붙는다(글마다 4~9 상한, 그 위는 사람 아멘) */
            const nat = prayerNaturalBonus(x.id, x.ts, now0);
            o1.real = Math.max(0, num(x.amen));
            o1.bonus = nat;
            o1.amen = o1.real + nat;
            return o1;
          });
          /* v4.9.4 · 최근 2시간 내 글이 없거나 목록이 5개 미만이면 15~45분 간격 시드 기도를 합쳐 썰렁하지 않게(KV 쓰기 0) */
          const recentReal = items0.filter((x) => now0 - num(x.ts) < 2 * 3600 * 1000).length;
          const seeded = items0.length < 5 || recentReal === 0;
          if (seeded) {
            const seeds0 = prayerSeedsNow(now0);
            for (let si = seeds0.length - 1; si >= 0; si--) {
              const sd = seeds0[si];
              if (now0 - sd.ts > PRAYER_SEED_MAX_AGE) continue;
              if (items0.some((r) => Math.abs(num(r.ts) - sd.ts) < 60 * 1000)) continue;
              const am = st0.amens[sd.id] && typeof st0.amens[sd.id] === 'object' ? st0.amens[sd.id] : null;
              const extra = am ? Object.keys(am).length : 0;
              out0.push({ id: sd.id, nick: sd.nick, text: sd.text, ts: sd.ts, amen: sd.amen + extra, mine: !!(am && ch0 && am[ch0]) });
            }
            out0 = out0.sort((a, b) => num(b.ts) - num(a.ts)).slice(0, PRAYER_MAX);
          }
          return jbody({
            ok: true, ts: now0, count: st0.items.length, seeded,
            items: out0,
          }, 200, { 'cache-control': 'no-store' });
        }
        if (request.method !== 'POST') return jbody({ ok: false, error: 'POST only' }, 405);
        const clen = parseInt(request.headers.get('content-length') || '0', 10) || 0;
        if (clen > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
        let body = null;
        try {
          const raw = await request.text();
          if (raw.length > 4096) return jbody({ ok: false, error: 'payload too large' }, 413);
          body = raw ? JSON.parse(raw) : {};
        } catch (_) { body = null; }
        if (!body || typeof body !== 'object') return jbody({ ok: false, error: 'invalid json' }, 400);
        const cid = String(body.clientId || url.searchParams.get('clientId') || '').slice(0, 64);
        const who = cid ? 'cid:' + cid : (ip ? 'ip:' + ip : '');
        const ch = who ? hash32(who) : '';
        const st = await prayerLoad(env);
        if (p === '/prayer/admin/delete') {
          const token = String(body.token || request.headers.get('x-admin-token') || '');
          if (!(await plazaAdminCheck(env, token))) return jbody({ ok: false, error: 'invalid token' }, 401);
          const id = String(body.id || '').slice(0, 40);
          const idx = st.items.findIndex((x) => x.id === id);
          if (idx < 0) return jbody({ ok: false, error: 'prayer not found' }, 404);
          st.items.splice(idx, 1);
          if (st.amens[id]) delete st.amens[id];
          await prayerSave(env, st);
          return jbody({ ok: true, id, deleted: true, count: st.items.length }, 200, { 'cache-control': 'no-store' });
        }
        if (p === '/prayer/add') {
          /* 15초 쿨타임 — IP(있을 때만)와 브라우저(clientId) 둘 다 검사 */
          const cdKeys = (ip ? ['ip:' + ip] : []).concat(cid ? ['cid:' + cid] : []);
          const wait = prayerCooldown(cdKeys, st);
          if (wait > 0) return jbody({ ok: false, error: 'cooldown', retry: wait, message: '너무 빨라요! ' + wait + '초 뒤에 다시 기도를 올려주세요.' }, 429);
          const nick = plazaSanitize(body.nick, PRAYER_NICK_MAX) || '익명의 개미';
          const text = plazaSanitize(body.text, PRAYER_TEXT_MAX);
          if (!text) return jbody({ ok: false, error: 'text required', message: '기도 내용을 적어주세요.' }, 400);
          if (pollSpammy(nick)) return jbody({ ok: false, error: 'nick blocked', message: '닉네임에 링크·광고·태그는 쓸 수 없어요.' }, 400);
          if (pollSpammy(text)) return jbody({ ok: false, error: 'text blocked', message: '링크·광고·전화번호·태그가 들어간 기도는 올릴 수 없어요.' }, 400);
          const item = { id: prayerId(), nick, text, ts: Date.now(), amen: 0 };
          st.items.unshift(item);
          prayerStamp(cdKeys, st);
          await prayerSave(env, st);
          return jbody({ ok: true, item: prayerOut(item, null), count: st.items.length }, 200, { 'cache-control': 'no-store' });
        }
        /* /prayer/amen — 🙏 아멘 토글 (사람마다 한 번, 다시 누르면 해제) */
        const id = String(body.id || '').slice(0, 40);
        if (!id) return jbody({ ok: false, error: 'id required' }, 400);
        if (!who) return jbody({ ok: false, error: 'clientId required' }, 400);
        const item = st.items.find((x) => x.id === id);
        if (!item) {
          /* v4.9.4 · 시드 기도에도 아멘 가능 — 경과 시간 성장 곡선(prayerSeedAmen) + st.amens 합계 */
          const sd = prayerSeedById(id, Date.now());
          if (!sd) return jbody({ ok: false, error: 'prayer not found' }, 404);
          if (!st.amens[id] || typeof st.amens[id] !== 'object') st.amens[id] = {};
          const bucket = st.amens[id];
          let onSeed = false;
          if (bucket[ch]) { delete bucket[ch]; onSeed = false; } else { bucket[ch] = 1; onSeed = true; }
          const nSeed = sd.amen + Object.keys(bucket).length;
          await prayerSave(env, st);
          return jbody({ ok: true, id, on: onSeed, amen: nSeed, mine: onSeed }, 200, { 'cache-control': 'no-store' });
        }
        if (!st.amens[id] || typeof st.amens[id] !== 'object') st.amens[id] = {};
        let on = false;
        if (st.amens[id][ch]) {
          delete st.amens[id][ch];
          item.amen = Math.max(0, num(item.amen) - 1);
        } else {
          st.amens[id][ch] = 1;
          item.amen = num(item.amen) + 1;
          on = true;
        }
        if (!Object.keys(st.amens[id]).length) delete st.amens[id];
        await prayerSave(env, st);
        const nat1 = prayerNaturalBonus(id, item.ts, Date.now());
        return jbody({ ok: true, id, on, amen: Math.max(0, num(item.amen)) + nat1, real: Math.max(0, num(item.amen)), bonus: nat1, mine: on }, 200, { 'cache-control': 'no-store' });
      }

      /* ── v1.6.0 · 해외 뉴스 한글 번역 (GET ?text= / POST {texts:[]} · 1시간 캐시) ── */
      if (p === '/translate') {
        const target = (url.searchParams.get('target') || 'ko').toLowerCase() === 'ko' ? 'ko' : 'ko';
        let texts = [];
        if (request.method === 'POST') {
          let body = null;
          try { const raw = await request.text(); body = raw ? JSON.parse(raw) : {}; } catch (_) { body = null; }
          if (!body || typeof body !== 'object') return jbody({ ok: false, error: 'invalid json' }, 400);
          if (Array.isArray(body.texts)) texts = body.texts.map((x) => String(x == null ? '' : x));
          else if (typeof body.text === 'string') texts = body.text.split('\n');
        } else {
          texts = url.searchParams.getAll('text');
          if (!texts.length) { const q = url.searchParams.get('q'); if (q) texts = q.split('\n'); }
        }
        texts = texts.map((t) => String(t == null ? '' : t).slice(0, 4000));
        if (texts.length > TR_MAX_ITEMS) texts = texts.slice(0, TR_MAX_ITEMS);
        if (!texts.length || !texts.some((t) => t.trim())) return jbody({ ok: false, error: 'texts required' }, 400);
        const key = 'tr3_' + target + '_' + texts.length + '_' + hash32(texts.join('\u0001'));
        /* v4.12.50 · D1 장기 캐시 먼저 — 이미 번역한 문단 묶음은 즉시(외부 호출 0) */
        try {
          const d1h = await trDbGet(env, key);
          if (d1h) return jbody(d1h, 200, { 'cache-control': 'public, max-age=3600' });
        } catch (_) {}
        const d = await cachedJSONOk(key, 3600 * 1000, async () => {
          try {
            const r = await translateTexts(texts, target, env);
            /* 영어 문단이 비어 있으면 부분 실패 — 앱이 '번역 실패' 를 알아챌 수 있게 ok 를 내린다 */
            const missing = r.inputs.filter((t, i) => t && mostlyLatin(t) && !r.translated[i]).length;
            const done = r.inputs.filter((t, i) => t && r.translated[i]).length;
            const out = {
              ok: missing === 0 && done > 0, partial: missing > 0 && done > 0,
              target, src: r.src, texts: r.inputs, translated: r.translated, missing,
              note: missing ? (r.errs || []).join(' | ') : '', ts: Date.now(),
            };
            if (out.ok) trDbSet(env, key, out);   /* v4.12.50 · 성공분만 D1 장기 캐시에 저장 */
            return out;
          } catch (e) {
            return {
              ok: false, target, src: '', texts, translated: texts.map(() => ''),
              error: String((e && e.message) || e).slice(0, 140), message: '번역을 지금은 할 수 없어요.', ts: Date.now(),
            };
          }
        });
        return jbody(d, 200, { 'cache-control': 'public, max-age=' + (d && d.ok ? 3600 : 10) });
      }

      /* ── v1.9.29 · 📰 실시간 뉴스 검색 (GET /ai/search?q=&days=14&limit=5) — Bing News RSS · Edge Cache 5분 · KV 0회 ── */
      if (p === '/ai/search') {
        const q = url.searchParams.get('q') || '';
        if (!q.trim()) return jbody({ ok: false, error: 'q required', items: [] }, 400);
        const d = await newsSearch(q, url.searchParams.get('days') || 14, url.searchParams.get('limit') || 5);
        return jbody(d, 200, { 'cache-control': 'public, max-age=300' });
      }
      /* ── v1.9.29 · 🌤️ 전국 9개 도시 현재 날씨 (GET /weather/kr) — Open-Meteo · Edge Cache 30분 · KV 0회 ── */
      if (p === '/weather/kr') {
        const w = await krWeather();
        return jbody(w, w.ok ? 200 : 502, { 'cache-control': 'public, max-age=600' });
      }
      /* ── v1.7.0 · 💬 AI 증시 비서 (POST {query, lang, contextData, history?, searchQ?}) ── */
      if (p === '/ai/chat') {
        if (request.method !== 'POST') return jbody({ ok: false, error: 'POST only' }, 405);
        if (!env.AI && !geminiKeys(env).length) return jbody({ ok: false, fallback: true, code: 'ai', error: 'AI binding 없음' });
        const ip = request.headers.get('cf-connecting-ip') || request.headers.get('x-real-ip') || 'anon';
        const wait = aiRateGate(ip);
        if (wait) return jbody({ ok: false, fallback: true, rate: true, retry: wait, code: 'rate', error: 'rate limit (10초)', message: '잠시만요! ' + wait + '초 뒤에 다시 물어봐 주세요.' }, 429);
        let body = null;
        try { const raw = await request.text(); body = raw ? JSON.parse(raw) : {}; } catch (_) { body = null; }
        if (!body || typeof body !== 'object') return jbody({ ok: false, fallback: true, error: 'invalid json' }, 400);
        const lang = ['ko', 'en', 'zh', 'ja'].includes(body.lang) ? body.lang : 'ko';
        const query = String(body.query || '').slice(0, 400);
        if (!query.trim()) return jbody({ ok: false, fallback: true, error: 'query required' }, 400);
        const hist = sanitizeHistory(body.history);
        const searchQ = String(body.searchQ || '').slice(0, 60);
        /* v1.9.18 · 프롬프트 버전을 캐시 키에 넣어 구 버전(거절) 응답이 재사용되지 않게 한다
           v1.9.29 · history 해시·검색어를 캐시 키에 포함 (같은 질문도 대화 맥락이 다르면 다른 답) */
        const key = 'ai_q_' + AI_PROMPT_VER + '_' + hash32(aiMarketClock().sig) + '_' + lang + '_' + hash32(query + '\u0001' + JSON.stringify(body.contextData || {}) + '\u0001' + JSON.stringify(hist) + '\u0001' + searchQ);
        const hit = AI_CACHE.get(key);
        if (hit && Date.now() - hit.t < 5 * 60e3) {
          return jbody({ ok: true, text: hit.text, model: hit.model, news: hit.news || [], cached: true, lang, pv: AI_PROMPT_VER }, 200, { 'cache-control': 'no-store' });
        }
        const t0 = Date.now();
        try {
          const got = await aiChat(env, query, lang, body.contextData, hist, searchQ);
          AI_CACHE.set(key, { t: Date.now(), text: got.text, model: got.model, news: got.news || [] });
          if (AI_CACHE.size > 200) AI_CACHE.delete(AI_CACHE.keys().next().value);
          return jbody({ ok: true, text: got.text, model: got.model, news: got.news || [], ms: Date.now() - t0, lang, pv: AI_PROMPT_VER, aiVersion: WORKER_VERSION, siteVersion: SITE_VERSION, noCache: '1' }, 200, { 'cache-control': 'no-store' });
        } catch (e) {
          const em = String((e && e.message) || e);
          const code = /429|RESOURCE_EXHAUSTED/i.test(em) ? 'rate' : (/abort|timeout|timed out/i.test(em) ? 'timeout' : 'ai');
          return jbody({ ok: false, fallback: true, code: code, error: em.slice(0, 400), ms: Date.now() - t0 }, 200, { 'cache-control': 'no-store' });
        }
      }

      /* ── v1.8.0 · 📰 마켓라이브 데일리 시황 리포트 (장전·장마감) ──
         GET /report/daily?type=pre|close|auto&date=YYYY-MM-DD&refresh=1 */
      if (p === '/report/daily') {
        const qType = (url.searchParams.get('type') || 'latest').toLowerCase();
        const qDate = url.searchParams.get('date') || '';
        const refresh = url.searchParams.get('refresh') === '1';
        const dry = url.searchParams.get('dry') === '1';
        const d = await reportDaily(env, qType, qDate, refresh, dry);
        const code = d && d.ok ? 200 : (d && d.status ? d.status : 500);
        return jbody(d, code, { 'cache-control': 'no-store' });
      }

      /* ── v1.8.5 · 8타임 목록 + 최근 발행 이력 (프론트 타임 전환 바용) ── */
      if (p === '/report/list') {
        const recent = await rptRecent(env);
        const p0 = kstParts();
        const ny = nyParts();
        return jbody({
          ok: true, v: '1.8.5',
          types: RPT_TYPE_ALL.map((t) => ({ type: t, label: rptMeta(t).label, icon: rptMeta(t).icon, market: rptMeta(t).market, at: rptMeta(t).at, section: rptMeta(t).kr != null ? 'kr' : (rptMeta(t).ny != null ? 'us' : 'ondemand') })),
          kst: p0.ymd + ' ' + pad2(p0.date.getUTCHours()) + ':' + pad2(p0.date.getUTCMinutes()),
          et: ny.ymd + ' ' + ny.hm, marketPhase: marketPhase(), recent,
        }, 200, { 'cache-control': 'no-store' });
      }

      /* ── v1.8.5 · 실시간 지표 스냅샷 (리포트 상단 8칸 실시간 연동) ── */
      if (p === '/report/live') {
        const d = await rptLiveSnapshot(env);
        return jbody(d, 200, { 'cache-control': 'public, max-age=15' });
      }

      /* ── v4.8.3 · 🔗 단축 링크 — POST /s {url,title,img,src} → 6자리 코드(KV short:{code} 30일) · GET /s/:code ── */
      if (p === '/s' && request.method === 'POST') {
        let body = null;
        try { const raw = await request.text(); if (raw.length > 8192) return jbody({ ok: false, error: 'payload too large' }, 413); body = raw ? JSON.parse(raw) : null; } catch (_) { body = null; }
        if (!body || typeof body !== 'object') return jbody({ ok: false, error: 'invalid json' }, 400);
        const d = await shortSave(env, body);
        return jbody(d, d.ok ? 200 : (d.error === 'bad url' ? 400 : 503), { 'cache-control': 'no-store' });
      }
      const shortMatch = p.match(/^\/s\/([A-Za-z0-9]{4,12})$/);
      if (shortMatch && (request.method === 'GET' || request.method === 'HEAD')) {
        return await shortLinkResponse(env, ctx, shortMatch[1].toLowerCase(), request);
      }

      /* ── v1.7.0 · 🔗 공유 미리보기 — 봇은 OG HTML, 사람은 앱 딥링크로 302 ── */
      if (p === '/s' || p === '/share') {
        const rawTarget = url.searchParams.get('u') || url.searchParams.get('url') || '';
        let appLink = SITE_URL + '?nav=news&article=' + encodeURIComponent(rawTarget);
        /* v4.12.80 · 자기참조 방지 — 대상이 우리 앱 내부 주소면 article= 없이 */
        try { const ru = new URL(rawTarget); if (/(^|\.)marketlive\.kr$/i.test(ru.hostname)) { const q = new URLSearchParams(ru.search); q.delete('article'); const qs2 = q.toString(); appLink = 'https://marketlive.kr' + (ru.pathname === '/' || !ru.pathname ? '/?nav=news' + (qs2 ? '&' + qs2 : '') : ru.pathname + (qs2 ? '?' + qs2 : '')); } } catch (_) {}
        const ua = request.headers.get('user-agent') || '';
        const isBot = BOT_UA.test(ua);
        const tu = safeFetchUrl(rawTarget);
        if (!tu) {
          return new Response(shareHtml({ title: '마켓라이브 · 실시간 증시', desc: brandDesc('국장·미장·선물·환율·코인·금리 한 화면에. 실시간 시세·수급·차트와 함께 보기'), image: SHARE_FALLBACK_IMG, link: SITE_URL, publisher: 'marketlive.kr' }),
            { status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=300' } });
        }
        /* 사람·일반 브라우저 → 앱으로 즉시 이동(봇에게는 절대 302 금지) */
        if (!isBot) return new Response(null, { status: 302, headers: { location: appLink, 'cache-control': 'no-store' } });
        const m = await shareMeta(tu.toString(), ctx);
        const title = (m.title || (m.publisher ? m.publisher + ' 뉴스' : '마켓라이브 뉴스')).slice(0, 120);
        const desc = brandDesc(m.desc || (m.title ? m.title : '실시간 시세·수급·차트와 함께 보기'));
        const html = shareHtml({
          title, desc, image: shareImg(m.image), link: appLink,
          publisher: m.publisher || tu.hostname.replace(/^www\./, ''),
        });
        return new Response(html, { status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=180', 'x-share': m.title ? 'meta' : 'fallback' } });
      }

      /* 고속 프록시 : /proxy?url=...&ct=20 */
      if (p === '/proxy') {
        const target = url.searchParams.get('url');
        if (!target) return jbody({ ok: false, error: 'url required' }, 400);
        let tu;
        try { tu = new URL(target); } catch (_) { return jbody({ ok: false, error: 'bad url' }, 400); }
        if (!ALLOW.has(tu.hostname) || !/^https?:$/.test(tu.protocol)) return jbody({ ok: false, error: 'host not allowed', host: tu.hostname }, 403);
        if (privateHost(tu.hostname)) return jbody({ ok: false, error: 'private host blocked', host: tu.hostname }, 403);
        /* v4.12.66 · ct=0 이 '0 || 20' 으로 20 이 되던 버그 수정 — ct=0 이면 캐시를 읽지도 쓰지도 않는다 */
        const ctRaw = url.searchParams.get('ct');
        const ctParsed = (ctRaw === null || ctRaw === '') ? 20 : parseInt(ctRaw, 10);
        const ct = Number.isFinite(ctParsed) ? Math.min(300, Math.max(0, ctParsed)) : 20;
        const ck = new Request('https://proxy-cache.internal/' + encodeURIComponent(tu.toString()));
        const cache = caches.default;
        const hit = ct > 0 ? await cache.match(ck) : null;
        if (hit) return new Response(hit.body, { status: 200, headers: { ...corsHeaders(), 'content-type': hit.headers.get('content-type') || 'application/json; charset=utf-8', 'x-proxy': 'hit', 'cache-control': 'public, max-age=' + ct } });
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
        return new Response(buf, { status: r.status, headers: { ...corsHeaders(), 'content-type': ctype, 'x-proxy': 'miss', 'cache-control': 'public, max-age=' + ct } });
      }

      /* ── v1.10.6 · 🏆 주간 모의투자 랭킹 (D1 paper_rank)
         GET  /paper/rank?week=current&uid=...  → TOP 30 + 참가자 수 + 내 순위 · Edge Cache 30초
         POST /paper/rank { uid, nick, returnPct, totalAsset, trades, bestSymbol } → 등록/갱신(60초 쿨다운 · upsert)
         POST /paper/rank { uid, action:'delete' } → 익명 uid 본인 항목 삭제 */
      if (p === '/paper/rank') {
        if (request.method !== 'GET' && request.method !== 'POST') return jbody({ ok: false, error: 'method not allowed' }, 405);
        const wk = paperRankWeek(url.searchParams.get('week'));
        if (!wk) return jbody({ ok: false, error: 'bad week' }, 400);
        if (request.method === 'GET') {
          const uid = paperRankUid(url.searchParams.get('uid'));
          const ck = 'paper_rank:' + wk.key + ':' + (uid || '-');
          const hit = await edgeGetJson(ck, 30000);
          if (hit && hit.ok) return jbody(Object.assign({}, hit, { cached: true }), 200, { 'cache-control': 'public, max-age=20' });
          if (!env.DB) return jbody({ ok: false, error: 'storage unavailable', message: '랭킹 저장소를 준비 중이에요.' }, 503);
          await paperRankEnsure(env);
          let d;
          try { d = await paperRankPayload(env, wk, uid); }
          catch (_) { return jbody({ ok: false, error: 'query failed', message: '랭킹을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.' }, 503); }
          d.cached = false;
          try { await edgePutJson(ck, d, 60); } catch (_) {}
          return jbody(d, 200, { 'cache-control': 'public, max-age=20' });
        }
        /* POST */
        const clen = parseInt(request.headers.get('content-length') || '0', 10) || 0;
        if (clen > 2048) return jbody({ ok: false, error: 'payload too large' }, 413);
        let body = null;
        try {
          const raw = await request.text();
          if (raw.length > 2048) return jbody({ ok: false, error: 'payload too large' }, 413);
          body = raw ? JSON.parse(raw) : {};
        } catch (_) { body = null; }
        if (!body || typeof body !== 'object') return jbody({ ok: false, error: 'invalid json' }, 400);
        const uid = paperRankUid(body.uid);
        if (!uid) return jbody({ ok: false, error: 'uid required', message: '브라우저 식별자를 만들지 못했어요.' }, 400);
        if (!env.DB) return jbody({ ok: false, error: 'storage unavailable', message: '랭킹 저장소를 준비 중이에요.' }, 503);
        await paperRankEnsure(env);
        const ck = 'paper_rank:' + wk.key + ':' + uid;
        /* 본인 삭제 — 익명 uid(응답에 노출되지 않는 UUID)를 가진 브라우저만 */
        if (body.action === 'delete') {
          let del = null;
          try { del = await env.DB.prepare('DELETE FROM paper_rank WHERE week=?1 AND uid=?2').bind(wk.key, uid).run(); } catch (_) { del = null; }
          await paperRankCacheClear(wk.key, uid);
          let d = null;
          try { d = await paperRankPayload(env, wk, uid); } catch (_) { d = null; }
          return jbody(Object.assign({ ok: true, deleted: (del && del.meta) ? Math.round(num(del.meta.changes)) : 0 }, d || {}), 200, { 'cache-control': 'no-store' });
        }
        const nick = paperRankNick(body.nick);
        if (!nick.ok) return jbody({ ok: false, error: 'nick', message: nick.message }, 200, { 'cache-control': 'no-store' });
        const now = Date.now();
        let prev = null;
        try { prev = await env.DB.prepare('SELECT updated_at FROM paper_rank WHERE week=?1 AND uid=?2').bind(wk.key, uid).first(); } catch (_) { prev = null; }
        if (prev && now - num(prev.updated_at) < PAPER_RANK_COOLDOWN_MS) {
          const wait = Math.max(1, Math.ceil((PAPER_RANK_COOLDOWN_MS - (now - num(prev.updated_at))) / 1000));
          return jbody({ ok: false, error: 'cooldown', retry: wait, message: wait + '초 뒤에 다시 갱신할 수 있어요.' }, 200, { 'cache-control': 'no-store' });
        }
        const ret = paperRankClampPct(body.returnPct);
        const asset = Math.max(0, Math.min(1100000000, Math.round(num(body.totalAsset) || 0)));
        const trades = Math.max(0, Math.min(100000, Math.floor(num(body.trades) || 0)));
        const best = paperRankBest(body.bestSymbol);
        try {
          await env.DB.prepare(
            'INSERT INTO paper_rank(week,uid,nick,return_pct,total_asset,trades,best_symbol,created_at,updated_at) VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?8) ' +
            'ON CONFLICT(week,uid) DO UPDATE SET nick=excluded.nick, return_pct=excluded.return_pct, total_asset=excluded.total_asset, trades=excluded.trades, best_symbol=excluded.best_symbol, updated_at=excluded.updated_at'
          ).bind(wk.key, uid, nick.nick, ret, asset, trades, best, now).run();
        } catch (_) {
          return jbody({ ok: false, error: 'write failed', message: '랭킹 등록에 실패했어요. 잠시 후 다시 시도해 주세요.' }, 503);
        }
        await paperRankCacheClear(wk.key, uid);
        let d;
        try { d = await paperRankPayload(env, wk, uid); }
        catch (_) { d = { ok: true, week: wk.key, label: wk.label, total: 1, top: [], me: null, ts: Date.now() }; }
        d.registered = true; d.cached = false;
        try { await edgePutJson(ck, d, 60); } catch (_) {}
        return jbody(d, 200, { 'cache-control': 'no-store' });
      }

      /* ── v4.12.22 · 루트 초단축 코드 — https://s.marketlive.kr/{6자리} · https://chartlive-proxy.chartlive.workers.dev/{6자리}
         v1.9.31 · 4자리 코드도 허용(예약어 제외 · KV 에 실제 레코드가 있을 때만) ── */
      const rootShort = p.match(/^\/([A-Za-z0-9]{4}|[A-Za-z0-9]{6})$/);
      if (rootShort && (request.method === 'GET' || request.method === 'HEAD')) {
        const rc = rootShort[1].toLowerCase();
        if (!(rc.length === 4 && SHORT_RESERVED.has(rc))) {
          const hit = await shortLookup(env, rc);
          if ((hit && hit.u) || url.hostname === 's.marketlive.kr') return await shortLinkResponse(env, ctx, rc, request);
        }
      }

      return jbody({ ok: false, error: 'not found', path: p }, 404);
    } catch (e) {
      return jbody({ ok: false, error: String((e && e.message) || e) }, 500);
    }
}

async function handleScheduled(event, env, ctx) {
  /* ── v1.8.5 · Cron Triggers — 국장 4타임 + 미장 4타임 = 8타임 자동 생성 ──
     단일 크론(*\/5 * * * *)만 등록하고, 실행될 때마다 KST·뉴욕 시계를 읽어
     발행 시각(±4분)이 된 타임만 생성한다. 뉴욕 시계를 읽으므로 서머타임도 자동 대응.
     · 국장: 평일 08:25 장전 · 11:30 오전 · 13:30 오후 · 15:50 마감 (KST)
     · 미장: 뉴욕 거래일 08:30 장전 · 11:30 전반 · 14:00 후반 · 16:15 마감 (ET)
     같은 날짜·타입이 이미 KV 에 있으면 건너뛴다. 실패해도 GET /report/daily 가 안전망. */
    const due = rptDueSlots();
    const job = (async () => {
      const p = kstParts();
      /* v1.10.9 · 🎯 로또 생성 번호 대조 — 토요일 추첨(20:45~) 뒤 자동 멱등 집계(일·월 새벽 재시도 창) */
      try { if (env.DB && lottoAggWindow(p)) await lottoHitsEnsure(env, 'cron'); } catch (_) {}
      /* v1.10.21 · 👥 방문자 visit_seen 14일 초과 행 정리 (하루 한 번 06:10~06:14 KST) */
      try { if (env.DB && p.mins >= 6 * 60 + 10 && p.mins < 6 * 60 + 15) await visitD1Cleanup(env); } catch (_) {}
      /* v4.12.93 · ☁️ 동기화 만료 페어링 코드 정리 (하루 한 번 06:15~06:19 KST) */
      try { if (env.DB && p.mins >= 6 * 60 + 15 && p.mins < 6 * 60 + 20) await syncCleanup(env); } catch (_) {}
      /* v4.8.16 · 선물 장중 5분 꺾은선 누적 — 크론마다 조용히 갱신(장중일 때만) */
      try {
        if (futIntraWindow(p) || futFinalWindow(p)) {
          const nvF = await naverMarketTrend('FUT');
          if (nvF) await futIntradayUpdate(env, nvF);
        }
      } catch (_) {}
      /* v4.8.23 · 야간선물 미결제(ΔOI) 수급 — 야간장(18:00~06:00 KST)이면 5분마다 누적 */
      try {
        if (futNightWindow(p).on) await futNightUpdate(env);
      } catch (_) {}
      /* v4.12.18 · 장중 5분 스냅샷 — 크론(5분)이 KOSPI·KOSDAQ 시간대별 누적 순매수를 전역 KV에 빠짐없이 누적 */
      try {
        if (marketPhase() === 'open' && p.mins < 15 * 60 + 30) {
          for (const mk of ['KOSPI', 'KOSDAQ']) {
            try { await intradaySnapshot(env, mk, null); } catch (_) {}
          }
        }
      } catch (_) {}
      /* v1.10.0 · 만료 단축링크 정리(하루 한 번 06:00~06:04 KST, 최대 500행) — expires_at 이 채워진 행만 지운다 */
      try {
        if (env.DB && p.mins >= 6 * 60 && p.mins < 6 * 60 + 5) {
          await env.DB.prepare('DELETE FROM short_links WHERE code IN (SELECT code FROM short_links WHERE expires_at IS NOT NULL AND expires_at < ?1 LIMIT 500)').bind(Date.now()).run();
        }
      } catch (_) {}
      /* v1.9.28 · KRX 정규장 종가 캐시 워밍 — 장 마감 후(15:35~)와 아침에 비어 있는 종목을 조금씩 채운다 */
      try {
        const cw = new Date(Date.UTC(+p.ymd.slice(0, 4), +p.ymd.slice(4, 6) - 1, +p.ymd.slice(6, 8))).getUTCDay();
        if ((p.mins >= 15 * 60 + 35 || p.mins < 8 * 60 + 50) && cw !== 0 && cw !== 6) {
          await krxCloseFill(env, await krxWarmCodes());
        }
      } catch (_) {}
      /* v4.8.22 · 장 마감 확정 구간(평일 15:30~16:10) — 코스피·코스닥 스냅샷 15:30 확정점을 크론이 한 번 더 보강 */
      try {
        if (closeFinalWindow(p) && p.mins <= 16 * 60 + 10) {
          for (const mk of ['KOSPI', 'KOSDAQ']) {
            try { await marketTrend(env, mk, 14, false); } catch (_) {}
          }
        }
      } catch (_) {}
      for (const d of due) {
        try {
          const have = await rptKVGet(env, `daily_report:${rptDash(d.ymd)}:${d.type}`);
          if (have && have.ok) continue;
          await rptGetOrCreate(env, d.type, d.ymd, { refresh: true, source: 'cron' });
        } catch (_) {}
      }
    })();
    if (ctx && ctx.waitUntil) ctx.waitUntil(job);
    else await job;
}

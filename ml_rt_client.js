/* ═══════════════════════════════════════════════════════════════════════════
 * ml_rt_client.js — v4.12.58 · ⚡ rt.marketlive.kr 2초 실시간 SSE 직결 클라이언트
 *   · 의존성 0 · 전역 하나(ML_RT)만 쓴다.
 *   · 연결: https://rt.marketlive.kr/stream?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us
 *   · 재연결: 지수 백오프 1s → 2s → 4s → 8s → 16s → 30s (그 뒤 60s) + Last-Event-ID 재생
 *   · 탭 숨김 20초 초과 → 연결 정리(배터리·대역폭 절약) · 화면 복귀 즉시 재연결(full 스냅샷으로 즉시 채움)
 *   · 채널별 최신성 추적(ok(ch)) — 신선한 채널만 app.js 가 기존 CF 폴링을 건너뛴다.
 *     늦거나 끊기면 ok() 가 즉시 false → 기존 Cloudflare 폴링이 그대로 돈다(무중단 자동 폴백).
 *   · 수신 메시지 반영은 app.js 가 ML_RT.attach({...}) 로 넘긴 브리지가 맡는다.
 *   · 끄기: localStorage['ml.rt'] = '0' + 새로고침 → 즉시 기존 CF 폴링 경로.
 * ═══════════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  if (typeof window === 'undefined') return;

  var VERSION = '1.0.0';
  var BASE = 'https://rt.marketlive.kr';
  /* coin 채널은 일부러 구독하지 않는다 — 앱은 업비트 WebSocket 으로 코인 시세를 직접 받고,
     릴레이 coin delta 는 한 번에 ~60KB(10초마다)라 모바일 대역폭에 손해가 크다(설계서 §5-3). */
  var CH = ['futures', 'inv', 'kr_stk', 'kr_idx', 'heat_kr', 'heat_us', 'us'];
  /* 채널별 '살아 있는 데이터' 기준(ms) — 이 시간 안에 이벤트가 왔을 때만 그 채널 CF 폴링을 생략한다. */
  var STALE = { futures: 15000, inv: 20000, kr_stk: 30000, kr_idx: 30000, heat_kr: 30000, heat_us: 30000, us: 35000 };
  var BACKOFF = [1000, 2000, 4000, 8000, 16000, 30000];   /* 1→2→4→8→16→30s */
  var SLOW_RETRY_MS = 60000;                              /* 6회 연속 실패 뒤엔 60초 간격으로만 */
  var HIDDEN_PAUSE_MS = 20000;                            /* 탭 숨김 20초 초과 → 연결 정리 */
  var SILENT_MS = 25000;                                  /* 서버 ping 15초 × 2 미수신 → 끊긴 것으로 판정 */

  var es = null, bridge = null;
  var mode = 'idle';        /* idle | sse | fallback | paused | off */
  var alive = false;        /* hello 받고 스트림이 살아 있다 */
  var paused = false, hiddenAt = 0;
  var tries = 0, nextAt = 0, lastAny = 0, lastCh = {}, seq = 0;
  var lastErr = '', lastUrl = '', lastFresh = false;
  var stats = { connects: 0, hellos: 0, pings: 0, frames: 0, applied: 0, applyErrs: 0, badJson: 0, errors: 0, paused: 0, slow: 0, hydrations: 0, replays: 0, byCh: {} };

  function store() { try { return window.localStorage; } catch (_) { return null; } }
  function manualMode() {
    var s = window.__ml;
    return !!(s && s.settings && s.settings.refresh === 0);
  }
  function on() {
    if (typeof EventSource === 'undefined') return false;
    if (navigator && navigator.onLine === false) return false;
    if (manualMode()) return false;
    var ls = store();
    try { if (ls && ls.getItem('ml.rt') === '0') return false; } catch (_) {}
    return true;
  }

  function dispatch(ch, msg) {
    if (!bridge) return;
    try {
      var fn = (ch === 'heat_kr' || ch === 'heat_us') ? bridge.heat : bridge[ch];
      if (typeof fn !== 'function') return;
      if (ch === 'heat_kr') fn('kr', msg);
      else if (ch === 'heat_us') fn('us', msg);
      else fn(msg);
      stats.applied++;
    } catch (e) {
      stats.applyErrs++;
      lastErr = 'apply ' + ch + ': ' + String((e && e.message) || e).slice(0, 120);
    }
  }

  function scheduleRetry() {
    tries++;
    stats.errors++;
    var wait = (tries <= BACKOFF.length) ? BACKOFF[tries - 1] : SLOW_RETRY_MS;
    if (tries > 3) stats.slow++;
    nextAt = Date.now() + wait;
    mode = 'fallback';
  }

  function closeEs() {
    if (es) { try { es.close(); } catch (_) {} }
    es = null; alive = false;
  }

  function connect(fresh) {
    if (!on()) { mode = 'off'; return false; }
    closeEs();
    var qs = 'ch=' + CH.join(',');
    if (!fresh && seq > 0) qs += '&lastEventId=' + seq;
    var url = BASE + '/stream?' + qs;
    lastUrl = url; lastFresh = !!fresh;
    stats.connects++;
    var src;
    try { src = new EventSource(url); }
    catch (e) {
      lastErr = 'EventSource: ' + String((e && e.message) || e).slice(0, 120);
      scheduleRetry();
      return false;
    }
    es = src;
    src.onopen = function () { if (es === src) stats.opens = (stats.opens || 0) + 1; };
    src.onerror = function () {
      if (es !== src) return;
      lastErr = 'EventSource error (readyState ' + src.readyState + ')';
      closeEs();
      if (document.hidden) { nextAt = Date.now() + 30000; mode = 'fallback'; }
      else scheduleRetry();
    };
    src.addEventListener('hello', function (e) {
      if (es !== src) return;
      alive = true; mode = 'sse'; tries = 0; nextAt = 0; lastAny = Date.now();
      stats.hellos++;
      if (fresh || !seq) stats.hydrations++; else stats.replays++;
    });
    src.addEventListener('ping', function () {
      if (es !== src) return;
      lastAny = Date.now();
      stats.pings++;
    });
    CH.forEach(function (ch) {
      src.addEventListener(ch, function (e) {
        if (es !== src) return;
        var msg;
        try { msg = JSON.parse(e.data); } catch (_) { stats.badJson++; return; }
        var now = Date.now();
        alive = true; lastAny = now; lastCh[ch] = now;
        if (msg && msg.seq) seq = msg.seq;
        stats.frames++; stats.byCh[ch] = (stats.byCh[ch] || 0) + 1;
        dispatch(ch, msg);
      });
    });
    return true;
  }

  function pause() {
    paused = true; mode = 'paused'; stats.paused++;
    closeEs();
  }

  function stop(reason) {
    closeEs();
    mode = 'off';
    if (reason) lastErr = String(reason).slice(0, 120);
  }

  function start() {
    if (!on()) { mode = 'off'; return false; }
    if (es && alive) return true;
    tries = 0; nextAt = 0;
    return connect(true);   /* 첫 연결·숨김 복귀는 full 스냅샷으로 즉시 채운다 */
  }

  /* 1초 워치독 — app.js 가 setInterval 로 부른다 */
  function tick() {
    var now = Date.now();
    if (!on()) { if (es || mode !== 'off') stop('off'); return; }
    if (document.hidden) {
      if (hiddenAt && !paused && now - hiddenAt > HIDDEN_PAUSE_MS) pause();
      return;
    }
    if (paused) paused = false;
    if (es && alive && now - lastAny > SILENT_MS) {
      lastErr = 'watchdog: ' + Math.round((now - lastAny) / 1000) + 's 무수신';
      closeEs();
      scheduleRetry();
      return;
    }
    if (!es && now >= nextAt) connect(false);
  }

  /* 채널 최신성 — 이 채널의 CF 폴링을 건너뛰어도 되는가 */
  function ok(ch, staleMs) {
    if (!alive || !es) return false;
    var now = Date.now();
    if (now - lastAny > SILENT_MS) return false;
    var t = lastCh[ch] || 0;
    var lim = staleMs || STALE[ch] || 15000;
    return !!t && (now - t) < lim;
  }

  function status() {
    var now = Date.now(), ages = {}, fresh = {};
    CH.forEach(function (c) { ages[c] = lastCh[c] ? now - lastCh[c] : null; fresh[c] = ok(c); });
    return {
      v: VERSION, mode: mode, alive: alive, on: on(), url: lastUrl, freshConnect: lastFresh,
      tries: tries, nextInMs: nextAt ? Math.max(0, nextAt - now) : 0,
      lastAnyAgeMs: lastAny ? now - lastAny : null, seq: seq, paused: paused, lastErr: lastErr,
      lastChAgeMs: ages, fresh: fresh, stats: JSON.parse(JSON.stringify(stats)),
    };
  }

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) { hiddenAt = Date.now(); return; }
    hiddenAt = 0;
    if (!on()) return;
    if (paused || !es) { paused = false; tries = 0; nextAt = 0; connect(true); }
  });
  window.addEventListener('online', function () {
    if (on()) { tries = 0; nextAt = 0; if (!es) connect(true); }
  });
  window.addEventListener('offline', function () { closeEs(); mode = 'fallback'; nextAt = Date.now() + 30000; });

  window.ML_RT = {
    version: VERSION, BASE: BASE, CH: CH, STALE: STALE,
    attach: function (b) { bridge = b || null; },
    on: on, start: start, stop: stop, tick: tick, ok: ok, status: status,
    get mode() { return mode; },
    get alive() { return alive; },
  };
})();

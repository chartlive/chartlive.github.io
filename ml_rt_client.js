/* ═══════════════════════════════════════════════════════════════════════════
 * ml_rt_client.js — v4.12.58 · ⚡ rt.marketlive.kr 2초 실시간 SSE 직결 클라이언트
 *   · v1.1.0 · v4.12.63 · Relay v2 uslive(Hyperliquid xyz 1.05초 미장 개별주) 선택 구독 —
 *     서버 /snapshot?ch=uslive 로 채널 지원을 먼저 확인하고, 없으면(구 릴레이) 기존 7채널로만 연결한다(무중단).
 *   · 의존성 0 · 전역 하나(ML_RT)만 쓴다.
 *   · 연결: https://rt.marketlive.kr/stream?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us[,uslive]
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

  var VERSION = '1.3.0';   /* v4.12.90 · hlq(xyz 42)·hlc(core 60) 추가 · inv·fx_live(Ostium) 구독 해제 */
  var BASE = 'https://rt.marketlive.kr';
  /* coin 채널은 v4.12.67 부터 선택 채널(OPT_CH) — ?codes=coin:BTC,ETH,… 필터로 화면 종목만 받는다(≤64 · 2초 delta).
     필터 없이 308종목 전체를 받으면 델타가 수십 KB라 위험 — app.js 가 항상 coin: 필터를 붙인다. */
  var CH_BASE = ['futures', 'kr_stk', 'kr_idx', 'heat_kr', 'heat_us', 'us'];   /* v4.12.90 · inv(인베스팅) 제거 */
  /* v1.2.0 · Relay v2.1/v2.2 선택 채널 — /snapshot 으로 존재하는 것만 구독한다(구 릴레이면 무시).
     fx_live(Ostium 1Hz FX·금·은) · fx_krw(CNBC 경량 17심볼 2초) · kw_us(키움 나스닥 토탈뷰 미장 체결) · uslive(HL 1.05초) · coin(업비트 2초 필터) */
  var OPT_CH = ['uslive', 'hlq', 'hlc', 'fx_krw', 'kw_us', 'coin'];   /* v4.12.90 · hlq·hlc 추가 · fx_live(Ostium) 제거 */
  var CH = CH_BASE.slice();
  var v2Probed = false, v2Probing = false, v2HasLive = false, v2ProbeAt = 0, v2Have = {}, v2Waiters = [];
  var v2Skip = {}, v2SkipAt = 0;   /* v4.12.66b · 구 Relay(v2.1)가 모르는 옵션 채널(400) — 지원 확인 전까지 프로브에서 빼고 5분에 한 번 재확인 */
  var codesQs = '';                                       /* v1.2.0 · 연결별 종목 필터(?codes=…) — 서버 미지원이면 무시된다 */
  /* 채널별 '살아 있는 데이터' 기준(ms) — 이 시간 안에 이벤트가 왔을 때만 그 채널 CF 폴링을 생략한다. */
  var STALE = { futures: 15000, inv: 20000, kr_stk: 30000, kr_idx: 30000, heat_kr: 30000, heat_us: 30000, us: 35000, uslive: 8000, hlq: 8000, hlc: 8000, fx_live: 8000, fx_krw: 6000, kw_us: 8000, coin: 15000 };
  var BACKOFF = [1000, 2000, 4000, 8000, 16000, 30000];   /* 1→2→4→8→16→30s */
  var SLOW_RETRY_MS = 60000;                              /* 6회 연속 실패 뒤엔 60초 간격으로만 */
  var HIDDEN_PAUSE_MS = 5000;                             /* 탭 숨김 5초 초과 → 연결 정리 */
  var SILENT_MS = 25000;                                  /* 서버 ping 15초 × 2 미수신 → 끊긴 것으로 판정 */
  /* 릴레이는 값이 바뀐 항목이 있을 때만 delta 를 보낸다 — 시장이 잠잠하거나 장 마감 뒤에는
     채널 이벤트가 오래 안 올 수 있다. 그래서 이벤트가 끊긴 채널은 /snapshot(릴레이 자체 HTTP · CF 0)으로
     그 채널이 서버에서 정상 폴링 중인지(ok:true · ageMs 작음) 확인한 뒤에만 CF 폴링 생략을 이어 간다.
     서버가 고장이면 ok:false · ageMs 급증 → 바로 CF 폴백. */
  var CONFIRM_CH = ['futures', 'kr_stk', 'kr_idx', 'us', 'fx_krw', 'hlq', 'hlc'];
  var CONFIRM_MS = 25000;
  var quiet = {};          /* ch -> { until, ageMs, pushSeq } */
  var confirmAt = 0, confirming = false;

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
    quiet = {};
  }

  /* Relay v2 선택 채널(uslive·fx_live·fx_krw·kw_us) 지원 확인 — 구 릴레이(400)면 기존 7채널만으로 연결한다 */
  function probeV2(cb) {
    if (v2Probed) { if (cb) cb(false); return; }
    if (v2Probing) { if (cb) v2Waiters.push(cb); return; }
    v2Probing = true; v2ProbeAt = Date.now();
    var done = function (has, changed) {
      v2Probing = false; v2Probed = true;
      if (has) {
        v2HasLive = true;
        CH = CH_BASE.concat(OPT_CH.filter(function (c) { return v2Have[c]; }));
      }
      var ws = v2Waiters.slice(); v2Waiters.length = 0;
      if (cb) ws.unshift(cb);
      for (var i = 0; i < ws.length; i++) { try { ws[i](!!changed); } catch (_) {} }
    };
    try {
      var ctl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
      var tmr = ctl ? setTimeout(function () { try { ctl.abort(); } catch (_) {} }, 6000) : 0;
      var prevCh = CH.join(',');
      /* v4.12.66b · Relay v2.2(kw_us) 배포 전 구버전은 모르는 채널이 섞이면 400 + {ok:false, channels:[지원 목록]} →
         그 목록과 교집합만 켠다(uslive·fx_live·fx_krw 는 바로 살고 kw_us 는 v2.2 배포 후 60초 재프로브에서 자동 합류). */
      var fullProbe = !Object.keys(v2Skip).length || (Date.now() - v2SkipAt > 300000);
      var probeCh = fullProbe ? OPT_CH : OPT_CH.filter(function (c) { return !v2Skip[c]; });
      if (!probeCh.length) probeCh = OPT_CH;
      fetch(BASE + '/snapshot?ch=' + probeCh.join(','), { mode: 'cors', cache: 'no-store', signal: ctl ? ctl.signal : undefined })
        .then(function (r) { return r.json().catch(function () { return null; }); })
        .then(function (j) {
          if (tmr) clearTimeout(tmr);
          var chs = (j && j.ok && j.channels && !Array.isArray(j.channels)) ? j.channels : null;
          var sup = (j && Array.isArray(j.channels)) ? j.channels : null;
          var has = false;
          if (chs) { for (var i = 0; i < OPT_CH.length; i++) { if (chs[OPT_CH[i]]) { v2Have[OPT_CH[i]] = true; delete v2Skip[OPT_CH[i]]; } } }
          else if (sup) {
            v2SkipAt = Date.now();
            for (var k = 0; k < OPT_CH.length; k++) {
              if (sup.indexOf(OPT_CH[k]) >= 0) { v2Have[OPT_CH[k]] = true; delete v2Skip[OPT_CH[k]]; }
              else v2Skip[OPT_CH[k]] = 1;
            }
          }
          for (var m = 0; m < OPT_CH.length; m++) { if (v2Have[OPT_CH[m]]) has = true; }
          done(has, CH.join(',') !== prevCh);
        })
        .catch(function () { if (tmr) clearTimeout(tmr); done(false, false); });
    } catch (_) { done(false, false); }
  }

  function connect(fresh) {
    if (!on()) { mode = 'off'; return false; }
    closeEs();
    var qs = 'ch=' + CH.join(',');
    if (codesQs) qs += '&codes=' + encodeURIComponent(codesQs);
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
        delete quiet[ch];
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
    if (!v2Probed) { probeV2(function () { connect(true); }); return true; }   /* 첫 연결·숨김 복귀는 full 스냅샷으로 즉시 채운다 */
    return connect(true);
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
    if (alive && !confirming && now >= confirmAt) {
      var sil = [];
      for (var i = 0; i < CONFIRM_CH.length; i++) {
        var c = CONFIRM_CH[i];
        if (!lastCh[c]) continue;   /* 첫 프레임도 아직 안 온 채널은 '잠잠'이 아니라 '대기' */
        if (now - lastCh[c] < (STALE[c] || 15000)) continue;
        var qn = quiet[c];
        if (qn && now < qn.until - 1500) continue;   /* 아직 유효한 확인이 남아 있음 */
        sil.push(c);
      }
      if (sil.length) confirmQuiet(sil);
    }
    if (!es && now >= nextAt) {
      if (!v2Probed) { if (!v2Probing) probeV2(function () { if (on() && !es && !document.hidden) { tries = 0; nextAt = 0; connect(true); } }); }
      else connect(false);
    }
    /* v1.2.0 · 아직 못 본 선택 채널이 있으면 60초마다 재확인 — 릴레이가 v2.1/v2.2 로 올라가면 자동으로 붙는다 */
    if (v2Probed && !v2Probing && alive && now - v2ProbeAt > 60000) {
      var missing = false;
      for (var mi = 0; mi < OPT_CH.length; mi++) { if (!v2Have[OPT_CH[mi]]) { missing = true; break; } }
      if (missing) {
        probeV2(function (changed) { if (changed && on() && !document.hidden) { tries = 0; nextAt = 0; connect(true); } });
      }
    }
  }

  /* 잠잠한 채널이 릴레이에서 정상 폴링 중인지 /snapshot 으로 확인(릴레이 자체 HTTP · CF 요청 0) */
  function confirmQuiet(list) {
    confirming = true; confirmAt = Date.now() + 5000;   /* 새로 잠자기는 채널은 5초 안에 바로 확인 */
    var done = false;
    var finish = function (okFetch, j) {
      if (done) return; done = true; confirming = false;
      var now = Date.now();
      var nq = {};
      for (var k in quiet) { if (quiet[k] && now < quiet[k].until) nq[k] = quiet[k]; }
      if (!okFetch || !j || !j.channels) { quiet = nq; lastErr = 'snapshot confirm 실패'; return; }
      for (var i = 0; i < list.length; i++) {
        var c = list[i], x = j.channels[c];
        if (!x || x.ok !== true) continue;
        var lim = Math.max(90000, (STALE[c] || 15000) * 4);
        if (typeof x.ageMs === 'number' && x.ageMs <= lim) nq[c] = { until: now + CONFIRM_MS + 8000, ageMs: x.ageMs, pushSeq: x.pushSeq };
      }
      quiet = nq;
      stats.confirms = (stats.confirms || 0) + 1;
    };
    try {
      var ctl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
      var tmr = ctl ? setTimeout(function () { try { ctl.abort(); } catch (_) {} }, 8000) : 0;
      fetch(BASE + '/snapshot?ch=' + list.join(','), { mode: 'cors', cache: 'no-store', signal: ctl ? ctl.signal : undefined })
        .then(function (r) { return r.json(); })
        .then(function (j) { if (tmr) clearTimeout(tmr); finish(true, j); })
        .catch(function () { if (tmr) clearTimeout(tmr); finish(false, null); });
    } catch (_) { finish(false, null); }
  }

  /* 채널 최신성 — 이 채널의 CF 폴링을 건너뛰어도 되는가 */
  function ok(ch, staleMs) {
    if (!alive || !es) return false;
    var now = Date.now();
    if (now - lastAny > SILENT_MS) return false;
    var t = lastCh[ch] || 0;
    var lim = staleMs || STALE[ch] || 15000;
    if (t && (now - t) < lim) return true;
    var q = quiet[ch];
    return !!(q && now < q.until);
  }

  function status() {
    var now = Date.now(), ages = {}, fresh = {}, recent = {}, quietNow = [];
    CH.forEach(function (c) {
      ages[c] = lastCh[c] ? now - lastCh[c] : null;
      fresh[c] = ok(c);
      recent[c] = !!lastCh[c] && (now - lastCh[c]) < (STALE[c] || 15000);
      if (quiet[c] && now < quiet[c].until) quietNow.push(c);
    });
    return {
      v: VERSION, mode: mode, alive: alive, on: on(), url: lastUrl, freshConnect: lastFresh, ch: CH.slice(), uslive: v2HasLive, have: JSON.parse(JSON.stringify(v2Have)),
      tries: tries, nextInMs: nextAt ? Math.max(0, nextAt - now) : 0,
      lastAnyAgeMs: lastAny ? now - lastAny : null, seq: seq, paused: paused, lastErr: lastErr,
      lastChAgeMs: ages, fresh: fresh, recent: recent, quiet: quietNow, stats: JSON.parse(JSON.stringify(stats)),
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

  function setCodes(qs) {
    var v = String(qs || '');
    if (v === codesQs) return;
    codesQs = v;
    if (es && alive && on() && !document.hidden) { tries = 0; nextAt = 0; connect(true); }
  }
  window.ML_RT = {
    version: VERSION, BASE: BASE, CH: CH, STALE: STALE,
    attach: function (b) { bridge = b || null; },
    on: on, start: start, stop: stop, tick: tick, ok: ok, status: status,
    probeV2: probeV2, setCodes: setCodes,
    get mode() { return mode; },
    get alive() { return alive; },
  };
})();

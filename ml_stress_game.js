/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 · 🥊 스트레스 풀기 — 10종 스트레스 해소 미니게임 합본 (v1.0.0)
   ─ 개미놀이터용 독립 모듈. 기존 파일(app.js·index.html·sw.js·worker)과
     충돌하지 않는 단일 파일 (CSS 자동 주입 · 외부 라이브러리 0).
   ─ 연동: <script src="ml_stress_game.js"></script> 한 줄 +
     버튼에서 window.MLStressGame.open()
   ─ 저장: localStorage 키 "ml_stress_game_v1"
       { v, muted, hits(총 해소 타격), totalScore, best:{g1..g10}, plays, played, lastGame }
   ─ 공개 API: window.MLStressGame
       { version, open, close, isOpen, openGame, backToHub,
         getState, resetState, buildShareCard(key, opts), GAMES, _test }
   ─ 구성: 10종 전부 실제 Canvas 물리·파편·콤보·점수·합성 SFX·진동·
     히트스톱·화면 흔들림 + 1080×1350 공유 카드(이미지 저장은 <a download>)
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  if (window.MLStressGame && window.MLStressGame.version) return;

  var VERSION = '1.0.0';
  var STORE_KEY = 'ml_stress_game_v1';
  var FONT = '"IBM Plex Sans KR","Pretendard Variable",Pretendard,"Noto Sans KR","Noto Sans CJK KR","Apple SD Gothic Neo","Malgun Gothic",sans-serif';
  var C = {
    bg: '#0D1528', panel: '#101A33', gold: '#EAC468', goldHi: '#FFE7B0', goldLo: '#C99436',
    blue: '#4D9BFF', blueHi: '#8FD3FF', red: '#FF5A5F', redHi: '#FFB3B5',
    text: '#F4ECD8', muted: '#8E9BB0', green: '#34D399', purple: '#8B5CF6'
  };
  var TAU = Math.PI * 2;

  /* ── 작은 도우미 ─────────────────────────────────────────────── */
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function rand(a, b) { if (b === undefined) { b = a; a = 0; } return a + Math.random() * (b - a); }
  function randi(a, b) { return Math.floor(rand(a, b + 1)); }
  function pick(a) { return a[Math.floor(Math.random() * a.length)]; }
  function easeOut(t) { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); }
  function easeOutBack(t) { t = clamp(t, 0, 1); var c = 1.70158; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); }
  function fmt(n) { return String(Math.max(0, Math.round(n))).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function hexA(hex, a) {
    hex = String(hex || '#fff').replace('#', '');
    if (hex.length === 3) hex = hex[0] + hex[0] + hex[1] + hex[1] + hex[2] + hex[2];
    var n = parseInt(hex, 16);
    if (isNaN(n)) return 'rgba(255,255,255,' + a + ')';
    return 'rgba(' + ((n >> 16) & 255) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + a + ')';
  }
  function rr(ctx, x, y, w, h, r) {
    r = Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2);
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }
  function setFont(ctx, size, weight) { ctx.font = (weight || 800) + ' ' + size + 'px ' + FONT; }
  function label(ctx, s, x, y, size, color, weight, align, strokeW, strokeCol) {
    setFont(ctx, size, weight);
    ctx.textAlign = align || 'center'; ctx.textBaseline = 'middle';
    if (strokeW) { ctx.lineWidth = strokeW; ctx.strokeStyle = strokeCol || 'rgba(4,8,18,.78)'; ctx.lineJoin = 'round'; ctx.strokeText(s, x, y); }
    ctx.fillStyle = color || '#fff'; ctx.fillText(s, x, y);
  }
  function emo(ctx, ch, x, y, size) { setFont(ctx, size, 400); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(ch, x, y); }
  function fitSize(ctx, s, maxW, size, weight) {
    setFont(ctx, size, weight || 900);
    var w = ctx.measureText(s).width;
    if (w > maxW) size = Math.max(10, size * maxW / w);
    return size;
  }
  function vibrate(p) { try { if (navigator.vibrate) navigator.vibrate(p); } catch (_) {} }

  /* ── 저장 상태 ───────────────────────────────────────────────── */
  var state = { v: 1, muted: false, hits: 0, totalScore: 0, best: {}, plays: {}, played: {}, lastGame: '' };
  function loadState() {
    try {
      var raw = localStorage.getItem(STORE_KEY); if (!raw) return;
      var o = JSON.parse(raw); if (!o || typeof o !== 'object') return;
      state.muted = !!o.muted;
      state.hits = Math.max(0, Number(o.hits) || 0);
      state.totalScore = Math.max(0, Number(o.totalScore) || 0);
      state.best = (o.best && typeof o.best === 'object') ? o.best : {};
      state.plays = (o.plays && typeof o.plays === 'object') ? o.plays : {};
      state.played = (o.played && typeof o.played === 'object') ? o.played : {};
      state.lastGame = typeof o.lastGame === 'string' ? o.lastGame : '';
    } catch (_) {}
  }
  function writeStore() { try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (_) {} }
  var saveT = 0;
  function scheduleSave() {
    if (saveT) return;
    saveT = setTimeout(function () { saveT = 0; writeStore(); }, 900);
  }
  function saveState() { if (saveT) { clearTimeout(saveT); saveT = 0; } writeStore(); }

  /* ══════════════════════════════════════════════════════════════
     AudioFX — Web Audio 합성 타격음 (외부 음원 0)
     ══════════════════════════════════════════════════════════════ */
  var AudioFX = (function () {
    var ac = null, master = null, noiseBuf = null, failed = false;

    function ensure() {
      if (ac || failed) return ac;
      try {
        var AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) { failed = true; return null; }
        ac = new AC();
        master = ac.createGain();
        master.gain.value = state.muted ? 0 : 0.62;
        master.connect(ac.destination);
        var len = Math.floor(ac.sampleRate * 1.4);
        noiseBuf = ac.createBuffer(1, len, ac.sampleRate);
        var d = noiseBuf.getChannelData(0);
        for (var i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      } catch (_) { failed = true; ac = null; }
      return ac;
    }
    function resume() { var c = ensure(); if (c && c.state === 'suspended') { try { c.resume().catch(function () {}); } catch (_) {} } }
    function setMuted(m) { if (master) { try { master.gain.setTargetAtTime(m ? 0 : 0.62, ac.currentTime, 0.02); } catch (_) { master.gain.value = m ? 0 : 0.62; } } }

    function tone(o) {
      var c = ensure(); if (!c || state.muted) return;
      try {
        var t0 = c.currentTime + (o.delay || 0), dur = o.dur || 0.15;
        var osc = c.createOscillator(), g = c.createGain();
        osc.type = o.type || 'sine';
        osc.frequency.setValueAtTime(Math.max(20, o.f || 440), t0);
        if (o.f2) osc.frequency.exponentialRampToValueAtTime(Math.max(20, o.f2), t0 + dur);
        var vol = Math.max(0.0002, o.vol || 0.3);
        g.gain.setValueAtTime(0.0001, t0);
        g.gain.exponentialRampToValueAtTime(vol, t0 + (o.atk || 0.006));
        g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
        osc.connect(g); g.connect(master);
        osc.start(t0); osc.stop(t0 + dur + 0.04);
      } catch (_) {}
    }
    function noise(o) {
      var c = ensure(); if (!c || state.muted || !noiseBuf) return;
      try {
        var t0 = c.currentTime + (o.delay || 0), dur = o.dur || 0.15;
        var src = c.createBufferSource(); src.buffer = noiseBuf; src.loop = true;
        var flt = c.createBiquadFilter(); flt.type = o.ft || 'bandpass';
        flt.frequency.setValueAtTime(Math.max(40, o.f || 1200), t0);
        if (o.f2) flt.frequency.exponentialRampToValueAtTime(Math.max(40, o.f2), t0 + dur);
        flt.Q.value = o.q || 0.9;
        var g = c.createGain();
        g.gain.setValueAtTime(0.0001, t0);
        g.gain.exponentialRampToValueAtTime(Math.max(0.0002, o.vol || 0.3), t0 + (o.atk || 0.005));
        g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
        src.connect(flt); flt.connect(g); g.connect(master);
        src.start(t0, Math.random() * 1.1); src.stop(t0 + dur + 0.05);
      } catch (_) {}
    }

    return {
      resume: resume, setMuted: setMuted,
      punch: function (k) { k = k || 1; tone({ f: 165 * k, f2: 48, dur: 0.15, type: 'sine', vol: 0.62 }); noise({ f: 950, f2: 260, dur: 0.07, vol: 0.4, ft: 'bandpass' }); },
      key: function (i) { var k = 1 + ((i || 3) % 7) * 0.07; tone({ f: 1500 * k, f2: 680 * k, dur: 0.05, type: 'square', vol: 0.17 }); noise({ f: 3400, f2: 1800, dur: 0.035, vol: 0.28, ft: 'highpass' }); },
      clack: function () { tone({ f: 540, f2: 180, dur: 0.06, type: 'triangle', vol: 0.34 }); noise({ f: 1500, f2: 600, dur: 0.05, vol: 0.24, ft: 'bandpass' }); },
      glassTick: function () { tone({ f: rand(2200, 3100), f2: rand(1100, 1600), dur: 0.09, type: 'triangle', vol: 0.24 }); noise({ f: 4200, f2: 2200, dur: 0.06, vol: 0.2, ft: 'highpass' }); },
      tinkle: function () { tone({ f: rand(2600, 4200), f2: rand(1400, 2000), dur: 0.09, type: 'triangle', vol: 0.18 }); },
      crackle: function () { noise({ f: 1700, f2: 650, dur: 0.1, vol: 0.34, ft: 'bandpass' }); tone({ f: 320, f2: 140, dur: 0.07, type: 'triangle', vol: 0.2 }); },
      shatter: function () {
        noise({ f: 5600, f2: 1700, dur: 0.5, vol: 0.5, ft: 'highpass', atk: 0.01 });
        for (var i = 0; i < 9; i++) tone({ f: rand(2300, 5600), f2: rand(1100, 2100), dur: rand(0.08, 0.24), type: 'triangle', vol: rand(0.07, 0.19), delay: rand(0, 0.14) });
      },
      rocket: function () { noise({ f: 380, f2: 2800, dur: 0.48, vol: 0.38, ft: 'bandpass' }); tone({ f: 170, f2: 920, dur: 0.42, type: 'sawtooth', vol: 0.16 }); },
      fanfare: function () {
        var ns = [523, 659, 784, 1047, 1319];
        for (var i = 0; i < ns.length; i++) tone({ f: ns[i], dur: 0.22, type: 'triangle', vol: 0.28, delay: i * 0.07 });
        tone({ f: 1568, dur: 0.42, type: 'sine', vol: 0.2, delay: 0.36 });
      },
      coin: function () { tone({ f: 988, dur: 0.08, type: 'square', vol: 0.16 }); tone({ f: 1319, dur: 0.14, type: 'square', vol: 0.16, delay: 0.07 }); },
      buzzer: function () { tone({ f: 170, f2: 88, dur: 0.32, type: 'square', vol: 0.3 }); tone({ f: 128, f2: 70, dur: 0.32, type: 'sawtooth', vol: 0.17 }); },
      pop: function (k) { k = k || 1; tone({ f: 430 * k, f2: 980 * k, dur: 0.06, type: 'sine', vol: 0.42 }); noise({ f: 2600, dur: 0.022, vol: 0.22, ft: 'highpass' }); },
      tear: function () { noise({ f: 900, f2: 3600, dur: 0.24, vol: 0.5, ft: 'bandpass', q: 1.3 }); noise({ f: 2700, f2: 1100, dur: 0.2, vol: 0.3, ft: 'highpass', delay: 0.06 }); },
      fire: function (d) { noise({ f: 620, f2: 170, dur: 0.42, vol: 0.3, ft: 'lowpass', delay: d || 0 }); },
      stamp: function (soft) { tone({ f: soft ? 140 : 120, f2: 44, dur: 0.16, type: 'sine', vol: soft ? 0.34 : 0.62 }); noise({ f: 850, f2: 250, dur: soft ? 0.06 : 0.1, vol: soft ? 0.2 : 0.42, ft: 'bandpass' }); },
      whoosh: function () { noise({ f: 480, f2: 2500, dur: 0.22, vol: 0.26, ft: 'bandpass' }); },
      suck: function (k) { k = k || 1; tone({ f: 180 * k, f2: 800 * k, dur: 0.09, type: 'sine', vol: 0.2 }); },
      boom: function () { tone({ f: 88, f2: 28, dur: 0.62, type: 'sine', vol: 0.66 }); noise({ f: 1300, f2: 110, dur: 0.62, vol: 0.5, ft: 'lowpass' }); },
      ding: function () { tone({ f: 1047, dur: 0.14, type: 'triangle', vol: 0.26 }); tone({ f: 1568, dur: 0.26, type: 'triangle', vol: 0.22, delay: 0.06 }); },
      thud: function () { tone({ f: 112, f2: 44, dur: 0.13, type: 'sine', vol: 0.52 }); noise({ f: 700, f2: 220, dur: 0.07, vol: 0.3, ft: 'bandpass' }); },
      bell: function () { tone({ f: 880, dur: 0.35, type: 'sine', vol: 0.3 }); tone({ f: 1760, dur: 0.45, type: 'sine', vol: 0.14, delay: 0.01 }); }
    };
  })();

  /* ══════════════════════════════════════════════════════════════
     Particles — 파편·불꽃·별·링·문구·키캡·색종이 공용 풀
     ══════════════════════════════════════════════════════════════ */
  function Particles() { this.a = []; }
  Particles.prototype = {
    add: function (p) {
      if (this.a.length > 460) this.a.splice(0, 70);
      p.age = 0; p.max = p.life || 0.6;
      if (p.rot === undefined) p.rot = 0;
      this.a.push(p);
      return p;
    },
    sparks: function (x, y, n, colors, opt) {
      opt = opt || {};
      for (var i = 0; i < n; i++) {
        var an = opt.dir !== undefined ? opt.dir + rand(-(opt.spread || 0.9), opt.spread || 0.9) : rand(0, TAU);
        var sp = rand(opt.min || 90, opt.max || 420);
        this.add({
          type: 'spark', x: x, y: y, vx: Math.cos(an) * sp, vy: Math.sin(an) * sp - (opt.up || 0),
          g: opt.g !== undefined ? opt.g : 520, drag: opt.drag || 1.5,
          life: rand(0.24, 0.55), size: rand(1.6, 3.4), color: pick(colors)
        });
      }
    },
    dots: function (x, y, n, colors, opt) {
      opt = opt || {};
      for (var i = 0; i < n; i++) {
        var an = opt.dir !== undefined ? opt.dir + rand(-(opt.spread || 1.0), opt.spread || 1.0) : rand(0, TAU), sp = rand(opt.min || 40, opt.max || 300);
        this.add({
          type: 'dot', x: x + rand(-6, 6), y: y + rand(-6, 6), vx: Math.cos(an) * sp + (opt.vx || 0), vy: Math.sin(an) * sp + (opt.vy || 0),
          g: opt.g !== undefined ? opt.g : 700, drag: opt.drag || 0.8,
          life: rand(opt.life || 0.3, (opt.life || 0.3) * 1.7), size: rand(opt.size || 2, (opt.size || 2) * 2.2), color: pick(colors)
        });
      }
    },
    shards: function (x, y, n, colors, opt) {
      opt = opt || {};
      for (var i = 0; i < n; i++) {
        var an = opt.dir !== undefined ? opt.dir + rand(-(opt.spread || 1.2), opt.spread || 1.2) : rand(0, TAU);
        var sp = rand(opt.min || 120, opt.max || 460);
        var w = rand(opt.wMin || 6, opt.wMax || 16), h = rand(opt.hMin || 10, opt.hMax || 28);
        this.add({
          type: 'shard', x: x + rand(-8, 8), y: y + rand(-8, 8),
          vx: Math.cos(an) * sp, vy: Math.sin(an) * sp - rand(60, opt.up || 200),
          g: opt.g !== undefined ? opt.g : 1400, life: rand(0.7, 1.35),
          verts: [[-w / 2, -h / 2], [w * 0.42, -h * 0.32], [w * 0.34, h / 2], [-w * 0.36, h * 0.38], [-w * 0.2, 0]],
          color: pick(colors), rot: rand(0, TAU), vr: rand(-10, 10), floor: opt.floor, bounce: opt.bounce || 0.34
        });
      }
    },
    text: function (x, y, str, color, size, opt) {
      opt = opt || {};
      return this.add({
        type: 'text', x: x, y: y, vx: opt.vx || 0, vy: opt.vy !== undefined ? opt.vy : -70, g: opt.g || 0,
        life: opt.life || 0.85, text: str, color: color || C.goldHi, size: size || 24, weight: opt.weight || 900,
        stroke: opt.stroke !== undefined ? opt.stroke : 5
      });
    },
    ring: function (x, y, color, maxR, life, width) {
      return this.add({ type: 'ring', x: x, y: y, r0: 8, maxR: maxR || 90, life: life || 0.36, color: color || C.goldHi, width: width || 5 });
    },
    flare: function (x, y, r, color, life) {
      return this.add({ type: 'flare', x: x, y: y, r: r || 60, life: life || 0.22, color: color || '#ffffff' });
    },
    cap: function (x, y, w, h, color, ch, vx, vy, floor) {
      return this.add({
        type: 'cap', x: x, y: y, w: w, h: h, color: color, ch: ch, vx: vx, vy: vy,
        g: 1900, life: rand(0.9, 1.5), rot: rand(-0.4, 0.4), vr: rand(-9, 9), floor: floor, bounce: 0.36
      });
    },
    confetti: function (x, y, n, colors, opt) {
      opt = opt || {};
      for (var i = 0; i < n; i++) {
        var an = rand(opt.dir !== undefined ? opt.dir - 1 : 0, opt.dir !== undefined ? opt.dir + 1 : TAU);
        var sp = rand(120, opt.max || 520);
        this.add({
          type: 'confetti', x: x, y: y, vx: Math.cos(an) * sp, vy: Math.sin(an) * sp - rand(80, 280),
          g: 620, drag: 1.1, life: rand(0.9, 1.6), w: rand(6, 11), h: rand(9, 16),
          color: pick(colors), rot: rand(0, TAU), vr: rand(-12, 12)
        });
      }
    },
    drops: function (x, y, n, colors, opt) {
      opt = opt || {};
      for (var i = 0; i < n; i++) {
        var an = opt.dir !== undefined ? opt.dir + rand(-0.7, 0.7) : rand(0, TAU);
        var sp = rand(opt.min || 120, opt.max || 360);
        this.add({
          type: 'drop', x: x, y: y, vx: Math.cos(an) * sp, vy: Math.sin(an) * sp - rand(20, 120),
          g: 900, drag: 0.3, life: rand(0.4, 0.8), size: rand(2.5, 4.5), color: pick(colors)
        });
      }
    },
    puff: function (x, y, n, color, opt) {
      opt = opt || {};
      for (var i = 0; i < n; i++) {
        this.add({
          type: 'puff', x: x + rand(-10, 10), y: y + rand(-10, 10), vx: rand(-50, 50) + (opt.vx || 0), vy: rand(-70, -10) + (opt.vy || 0),
          g: -40, drag: 1.6, life: rand(0.35, 0.7), size: rand(10, 22), color: color || 'rgba(200,215,240,.35)'
        });
      }
    },
    update: function (dt) {
      var a = this.a;
      for (var i = a.length - 1; i >= 0; i--) {
        var p = a[i];
        p.age += dt;
        if (p.age >= p.max) { a.splice(i, 1); continue; }
        if (p.type === 'text') { p.x += (p.vx || 0) * dt; p.y += (p.vy || 0) * dt; p.vy += (p.g || 0) * dt; continue; }
        if (p.type === 'ring' || p.type === 'flare') continue;
        p.vy += (p.g || 0) * dt;
        p.x += p.vx * dt; p.y += p.vy * dt;
        if (p.drag) { var d = Math.exp(-p.drag * dt); p.vx *= d; p.vy *= d; }
        if (p.vr) p.rot += p.vr * dt;
        if (p.floor !== undefined && p.y > p.floor - (p.h || 4) * 0.4) {
          p.y = p.floor - (p.h || 4) * 0.4;
          if (p.vy > 0) p.vy = -p.vy * (p.bounce || 0.34);
          p.vx *= 0.72; p.vr *= 0.55;
          if (Math.abs(p.vy) < 36) p.vy = 0;
        }
      }
    },
    draw: function (ctx) {
      var a = this.a;
      for (var i = 0; i < a.length; i++) {
        var p = a[i], t = p.age / p.max, al = 1 - t;
        ctx.save();
        if (p.type === 'spark') {
          ctx.globalAlpha = Math.min(1, al * 1.6);
          ctx.strokeStyle = p.color; ctx.lineWidth = p.size; ctx.lineCap = 'round';
          ctx.shadowColor = p.color; ctx.shadowBlur = 10;
          ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x - p.vx * 0.024, p.y - p.vy * 0.024); ctx.stroke();
        } else if (p.type === 'dot') {
          ctx.globalAlpha = Math.min(1, al * 1.5);
          ctx.fillStyle = p.color; ctx.beginPath(); ctx.arc(p.x, p.y, p.size * (0.5 + al * 0.6), 0, TAU); ctx.fill();
        } else if (p.type === 'drop') {
          ctx.globalAlpha = Math.min(1, al * 1.6);
          ctx.fillStyle = p.color; ctx.beginPath(); ctx.arc(p.x, p.y, p.size, 0, TAU); ctx.fill();
          ctx.beginPath(); ctx.arc(p.x - p.size * 0.35, p.y - p.size * 0.35, p.size * 0.32, 0, TAU); ctx.fillStyle = 'rgba(255,255,255,.75)'; ctx.fill();
        } else if (p.type === 'shard') {
          ctx.globalAlpha = Math.min(1, al * 2.2);
          ctx.translate(p.x, p.y); ctx.rotate(p.rot);
          ctx.fillStyle = p.color;
          ctx.beginPath(); ctx.moveTo(p.verts[0][0], p.verts[0][1]);
          for (var k = 1; k < p.verts.length; k++) ctx.lineTo(p.verts[k][0], p.verts[k][1]);
          ctx.closePath(); ctx.fill();
          ctx.strokeStyle = 'rgba(255,255,255,.6)'; ctx.lineWidth = 1; ctx.stroke();
        } else if (p.type === 'cap') {
          ctx.globalAlpha = Math.min(1, al * 2.5);
          ctx.translate(p.x, p.y); ctx.rotate(p.rot);
          rr(ctx, -p.w / 2, -p.h / 2 + 3, p.w, p.h, 4); ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.fill();
          rr(ctx, -p.w / 2, -p.h / 2, p.w, p.h, 4);
          var cg = ctx.createLinearGradient(0, -p.h / 2, 0, p.h / 2);
          cg.addColorStop(0, p.color); cg.addColorStop(1, 'rgba(0,0,0,.45)');
          ctx.fillStyle = cg; ctx.fill();
          ctx.strokeStyle = 'rgba(255,255,255,.45)'; ctx.lineWidth = 1; ctx.stroke();
          label(ctx, p.ch, 0, 0, Math.min(11, p.h * 0.52), 'rgba(255,255,255,.92)', 800, 'center');
        } else if (p.type === 'confetti') {
          ctx.globalAlpha = Math.min(1, al * 1.8);
          ctx.translate(p.x, p.y); ctx.rotate(p.rot);
          ctx.fillStyle = p.color; ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h * (0.4 + 0.6 * Math.abs(Math.cos(p.rot * 1.3))));
        } else if (p.type === 'puff') {
          ctx.globalAlpha = Math.min(1, al * 0.7);
          ctx.fillStyle = p.color; ctx.beginPath(); ctx.arc(p.x, p.y, p.size * (1 + t * 1.2), 0, TAU); ctx.fill();
        } else if (p.type === 'ring') {
          var e = easeOut(t), rad = lerp(p.r0, p.maxR, e);
          ctx.globalAlpha = Math.max(0, 1 - t) * 0.95;
          ctx.strokeStyle = p.color; ctx.lineWidth = Math.max(0.6, p.width * (1 - t));
          ctx.beginPath(); ctx.arc(p.x, p.y, rad, 0, TAU); ctx.stroke();
        } else if (p.type === 'flare') {
          var fr = p.r * (0.55 + 0.7 * t);
          var fg = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, fr);
          fg.addColorStop(0, 'rgba(255,255,255,' + (0.95 * al) + ')');
          fg.addColorStop(0.35, hexA(p.color, 0.55 * al));
          fg.addColorStop(1, hexA(p.color, 0));
          ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(p.x, p.y, fr, 0, TAU); ctx.fill();
        } else if (p.type === 'text') {
          var pop = t < 0.16 ? lerp(0.45, 1.12, easeOut(t / 0.16)) : (t < 0.28 ? lerp(1.12, 1, (t - 0.16) / 0.12) : 1);
          ctx.globalAlpha = t > 0.62 ? Math.max(0, (1 - t) / 0.38) : 1;
          ctx.translate(p.x, p.y); ctx.scale(pop, pop);
          var fsz = fitSize(ctx, p.text, 320, p.size, p.weight);
          label(ctx, p.text, 0, 0, fsz, p.color, p.weight, 'center', p.stroke, 'rgba(4,8,18,.8)');
        }
        ctx.restore();
      }
    }
  };

  /* ── 공용 배경 ───────────────────────────────────────────────── */
  function bgBase(ctx, W, H, accent) {
    var g = ctx.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, '#111c38'); g.addColorStop(0.5, '#0D1528'); g.addColorStop(1, '#070c18');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    var rg = ctx.createRadialGradient(W / 2, H * 0.08, 0, W / 2, H * 0.08, Math.max(W, H) * 0.72);
    rg.addColorStop(0, hexA(accent || C.gold, 0.13)); rg.addColorStop(1, hexA(accent || C.gold, 0));
    ctx.fillStyle = rg; ctx.fillRect(0, 0, W, H);
    ctx.save();
    ctx.strokeStyle = 'rgba(255,255,255,.035)'; ctx.lineWidth = 1;
    var step = Math.max(34, W / 10);
    ctx.beginPath();
    for (var x = step; x < W; x += step) { ctx.moveTo(x + 0.5, 0); ctx.lineTo(x + 0.5, H); }
    for (var y = step; y < H; y += step) { ctx.moveTo(0, y + 0.5); ctx.lineTo(W, y + 0.5); }
    ctx.stroke();
    ctx.restore();
  }
  function guidePill(ctx, W, H, text) {
    var size = fitSize(ctx, text, W - 76, 12.5, 750);
    setFont(ctx, size, 750);
    var tw = ctx.measureText(text).width;
    var pw = tw + 28, ph = 30, px = (W - pw) / 2, py = H - ph - 12;
    ctx.save();
    rr(ctx, px, py, pw, ph, 15); ctx.fillStyle = 'rgba(7,12,24,.78)'; ctx.fill();
    ctx.strokeStyle = 'rgba(234,196,104,.32)'; ctx.lineWidth = 1; ctx.stroke();
    label(ctx, text, W / 2, py + ph / 2 + 0.5, size, '#e9dfc4', 750, 'center');
    ctx.restore();
  }
  function glowDot(ctx, x, y, r, color, a) {
    var g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, hexA(color, a === undefined ? 0.85 : a)); g.addColorStop(1, hexA(color, 0));
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill();
  }
  function drawStar(ctx, x, y, r, n, rot) {
    ctx.beginPath();
    for (var i = 0; i < n * 2; i++) {
      var rr2 = i % 2 === 0 ? r : r * 0.46;
      var an = (rot || 0) + i * Math.PI / n;
      var px = x + Math.cos(an) * rr2, py = y + Math.sin(an) * rr2;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath();
  }

  /* ══════════════════════════════════════════════════════════════
     게임 레지스트리 & 엔진
     ══════════════════════════════════════════════════════════════ */
  var GAMES = [];
  function defineGame(g) {
    if (!g.move) g.move = function () {};
    if (!g.up) g.up = function () {};
    if (!g.resize) g.resize = function () {};
    GAMES.push(g);
  }
  function gameByKey(k) { for (var i = 0; i < GAMES.length; i++) if (GAMES[i].key === k) return GAMES[i]; return null; }
  function titleFor(key, score) {
    var g = gameByKey(key); if (!g) return '스트레스 해소왕';
    var th = g.tiers || [300, 1000];
    return score >= th[1] ? g.titles[2] : (score >= th[0] ? g.titles[1] : g.titles[0]);
  }

  var E = {
    canvas: null, ctx: null, W: 0, H: 0, dpr: 1,
    game: null, raf: 0, last: 0, running: false,
    t: 0, hitstop: 0, shake: 0, shakeX: 0, shakeY: 0, flash: 0, flashCol: '#fff', kickX: 0, kickY: 0,
    parts: new Particles(),
    score: 0, combo: 0, bestCombo: 0, hits: 0, comboIdle: 0, comboWindow: 2.4,
    duration: 0, timeLeft: 0, timerStarted: false, relax: false, ended: false, endT: 0,
    prevBest: 0, newRecord: false, lastDps: 0, runId: 0,
    pointers: {}
  };
  E.mult = function () { return 1 + Math.min(4, Math.floor(E.combo / 5) * 0.25); };
  E.regHit = function () {
    E.hits++; state.hits++; E.combo++; E.comboIdle = 0;
    if (E.combo > E.bestCombo) E.bestCombo = E.combo;
    scheduleSave();
  };
  E.breakCombo = function () { E.combo = 0; E.comboIdle = 0; };
  E.addScore = function (n) {
    n = Math.max(0, Math.round(n)); if (!n) return;
    E.score += n; state.totalScore += n;
    if (E.game) { var k = E.game.key; if (!state.best[k] || E.score > state.best[k]) { state.best[k] = E.score; } }
    scheduleSave();
  };
  E.hitstopFor = function (sec) { if (sec > E.hitstop) E.hitstop = sec; };
  E.shakeAdd = function (v) { E.shake = Math.min(20, Math.max(E.shake, v)); };
  /* 작용·반작용: (kx,ky) = 타격으로 물체가 날아가는 '작용' 방향 → 화면(카메라)은 반대 방향으로 '반작용' 반동 */
  E.recoil = function (kx, ky, force) {
    var m = Math.hypot(kx || 0, ky || 0) || 1; force = force || 3;
    E.kickX = clamp(E.kickX - (kx / m) * force, -18, 18);
    E.kickY = clamp(E.kickY - (ky / m) * force, -18, 18);
  };
  E.flashAdd = function (col, a) { E.flashCol = col || '#fff'; E.flash = Math.max(E.flash, a || 0.3); };
  E.startTimer = function () { if (E.duration > 0 && !E.relax && !E.timerStarted && !E.ended) E.timerStarted = true; };

  function engReset(key) {
    var g = gameByKey(key); if (!g) g = GAMES[0];
    var prevRelax = E.relax;
    E.game = g;
    E.score = 0; E.combo = 0; E.bestCombo = 0; E.hits = 0; E.comboIdle = 0;
    E.ended = false; E.endT = 0; E.timerStarted = false; E.t = 0;
    E.hitstop = 0; E.shake = 0; E.flash = 0; E.kickX = 0; E.kickY = 0; E.lastDps = 0; E.newRecord = false;
    E.parts = new Particles();
    E.duration = g.duration || 0;
    E.relax = g.modes ? prevRelax : false;
    E.timeLeft = E.duration;
    E.comboWindow = g.comboWindow || 2.4;
    E.prevBest = state.best[g.key] || 0;
    E.pointers = {};
    E.runId++;
    state.played[g.key] = true;
    state.plays[g.key] = (state.plays[g.key] || 0) + 1;
    state.lastGame = g.key;
    scheduleSave();
    g.init(E);
  }

  function endRound() {
    if (E.ended) return;
    E.ended = true; E.endT = 0;
    if (E.game.dpsMode) {
      var elapsed = E.duration > 0 ? E.duration : 30;
      E.lastDps = E.score / elapsed;
    }
    E.newRecord = E.score > E.prevBest && E.score > 0;
    if (E.score > (state.best[E.game.key] || 0)) state.best[E.game.key] = E.score;
    saveState();
    try { AudioFX.bell(); } catch (_) {}
    refreshHub();
  }

  function frame(ts) {
    if (!E.running) return;
    E.raf = requestAnimationFrame(frame);
    var now = ts / 1000;
    var rdt = E.last ? Math.min(0.05, Math.max(0.001, now - E.last)) : 0.016;
    E.last = now;
    var dt = rdt;
    if (E.hitstop > 0) { E.hitstop -= rdt; dt = rdt * 0.035; }
    E.t += dt;
    if (!E.ended) {
      if (E.timerStarted && E.duration > 0 && !E.relax) {
        E.timeLeft -= rdt;
        if (E.timeLeft <= 0) { E.timeLeft = 0; endRound(); }
      }
      if (E.combo > 0) {
        E.comboIdle += rdt;
        if (E.comboIdle > E.comboWindow) { E.combo = 0; E.comboIdle = 0; }
      }
      if (!E.ended) E.game.update(E, dt, rdt);
    } else {
      E.endT += rdt;
      if (E.game.updateEnd) E.game.updateEnd(E, dt, rdt);
    }
    if (E.shake > 0) E.shake = Math.max(0, E.shake - rdt * 34);
    if (E.kickX || E.kickY) { var kd = Math.exp(-11 * rdt); E.kickX *= kd; E.kickY *= kd; if (Math.abs(E.kickX) < 0.02) E.kickX = 0; if (Math.abs(E.kickY) < 0.02) E.kickY = 0; }
    if (E.flash > 0) E.flash = Math.max(0, E.flash - rdt * 3.0);
    E.parts.update(dt);
    drawFrame();
    syncHUD();
  }

  function startLoop() {
    if (E.running) return;
    E.running = true; E.last = 0;
    E.raf = requestAnimationFrame(frame);
  }
  function stopLoop() {
    E.running = false;
    if (E.raf) { try { cancelAnimationFrame(E.raf); } catch (_) {} }
    E.raf = 0;
  }

  function drawEndOverlay(ctx, W, H) {
    ctx.save();
    ctx.fillStyle = 'rgba(4,8,18,.62)'; ctx.fillRect(0, 0, W, H);
    var appear = easeOut(Math.min(1, E.endT / 0.25));
    var pw = Math.min(W - 44, 360), ph = 250, px = (W - pw) / 2, py = H * 0.5 - ph / 2 - 14 + (1 - appear) * 16;
    ctx.globalAlpha = appear;
    rr(ctx, px, py, pw, ph, 22);
    var bg = ctx.createLinearGradient(0, py, 0, py + ph);
    bg.addColorStop(0, '#182648'); bg.addColorStop(1, '#0c142a');
    ctx.fillStyle = bg; ctx.fill();
    ctx.strokeStyle = 'rgba(234,196,104,.6)'; ctx.lineWidth = 2; ctx.stroke();
    var g = E.game;
    var et = g.endTitle ? g.endTitle(E) : '⏰ 시간 종료!';
    var icon = g.dpsMode ? '🥊' : '⏰';
    label(ctx, et, W / 2, py + 42, 22, C.goldHi, 900, 'center', 4);
    label(ctx, fmt(E.score) + '점', W / 2, py + 104, 48, C.gold, 900, 'center', 6);
    var sub = g.endSub ? g.endSub(E) : ('최고 콤보 x' + E.bestCombo + ' · 해소 타격 ' + E.hits + '회');
    label(ctx, sub, W / 2, py + 152, 14, '#cfd8e8', 750, 'center');
    if (E.newRecord) {
      rr(ctx, W / 2 - 96, py + 172, 192, 30, 15); ctx.fillStyle = 'rgba(234,196,104,.2)'; ctx.fill();
      ctx.strokeStyle = 'rgba(234,196,104,.7)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '🏆 새 기록 갱신!', W / 2, py + 188, 13.5, C.goldHi, 850, 'center');
    } else {
      label(ctx, '최고 기록 ' + fmt(state.best[g.key] || 0) + '점', W / 2, py + 187, 12.5, C.muted, 750, 'center');
    }
    label(ctx, '↻ 다시 시작을 눌러 한 판 더!', W / 2, py + 224, 12, '#9aa7bd', 700, 'center');
    ctx.restore();
  }

  function drawFrame() {
    var ctx = E.ctx, W = E.W, H = E.H;
    if (!ctx || W < 4 || H < 4) return;
    ctx.setTransform(E.dpr, 0, 0, E.dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    bgBase(ctx, W, H, E.game ? E.game.accent : C.gold);
    ctx.save();
    if (E.shake > 0.05) ctx.translate(rand(-E.shake, E.shake), rand(-E.shake, E.shake));
    if (E.kickX || E.kickY) ctx.translate(E.kickX, E.kickY);
    if (E.game) E.game.draw(E, ctx);
    E.parts.draw(ctx);
    ctx.restore();
    if (E.flash > 0.01) {
      ctx.save(); ctx.globalAlpha = Math.min(0.8, E.flash * 0.55);
      ctx.fillStyle = E.flashCol; ctx.fillRect(0, 0, W, H); ctx.restore();
    }
    if (E.ended) drawEndOverlay(ctx, W, H);
  }

  function localXY(e) {
    var r = E.canvas.getBoundingClientRect();
    return { x: (e.clientX - r.left) * (E.W / (r.width || 1)), y: (e.clientY - r.top) * (E.H / (r.height || 1)) };
  }
  function onPointerDown(e) {
    if (!E.game || E.ended) return;
    if (e.button !== undefined && e.button !== 0) return;
    AudioFX.resume();
    var p = localXY(e);
    E.pointers[e.pointerId] = p;
    try { E.canvas.setPointerCapture(e.pointerId); } catch (_) {}
    if (E.duration > 0 && !E.relax && !E.timerStarted) E.startTimer();
    try { E.game.down(E, p.x, p.y, e.pointerId); } catch (err) { console.error(err); }
    e.preventDefault();
  }
  function onPointerMove(e) {
    if (!E.game || E.ended) return;
    var p = E.pointers[e.pointerId]; if (!p) return;
    var q = localXY(e);
    p.x = q.x; p.y = q.y;
    try { E.game.move(E, q.x, q.y, e.pointerId); } catch (err) { console.error(err); }
    e.preventDefault();
  }
  function onPointerUp(e) {
    if (!E.game) return;
    var p = E.pointers[e.pointerId]; if (!p) return;
    var q = localXY(e);
    delete E.pointers[e.pointerId];
    if (!E.ended) { try { E.game.up(E, q.x, q.y, e.pointerId); } catch (err) { console.error(err); } }
    e.preventDefault();
  }

  var resizeObs = null;
  function resizeCanvas() {
    if (!E.canvas) return;
    var w = E.canvas.clientWidth, h = E.canvas.clientHeight;
    if (w < 4 || h < 4) return;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    if (E.W === w && E.H === h && E.dpr === dpr) return;
    E.W = w; E.H = h; E.dpr = dpr;
    E.canvas.width = Math.round(w * dpr); E.canvas.height = Math.round(h * dpr);
    E.ctx = E.canvas.getContext('2d');
    if (E.game && E.game.resize) { try { E.game.resize(E); } catch (err) { console.error(err); } }
  }
  /* ══════════════════════════════════════════════════════════════
     1) 📉 파란봉 때려부수기
     ══════════════════════════════════════════════════════════════ */
  defineGame({
    key: 'g1', emoji: '📉', title: '파란봉 때려부수기', card: '하락 캔들 연타 박살 → 빨간 상한가!', accent: '#4D9BFF',
    duration: 30, modes: true, comboWindow: 2.8, tiers: [500, 1500],
    titles: ['파란봉 견습 주먹', '상한가 사냥꾼', '불장의 파괴왕'],
    init: function (E) {
      this.candles = []; this.rockets = []; this.spawnT = 0.3; this.wave = 0; this.layout(E);
      this.bg = [];
      for (var i = 0; i < 16; i++) this.bg.push({ h: rand(22, 72), up: Math.random() < 0.42 });
      for (var j = 0; j < 3; j++) this.spawn(E, true);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) { this.floor = E.H * 0.88; this.minX = E.W * 0.16; this.maxX = E.W * 0.84; },
    spawn: function (E, initial, quick) {
      this.layout(E);
      var W = E.W, H = E.H, w = rand(48, 74), h = rand(96, 150), x = rand(this.minX, this.maxX);
      for (var tries = 0; tries < 10; tries++) {
        var ok = true;
        for (var i = 0; i < this.candles.length; i++) {
          if (Math.abs(this.candles[i].x - x) < (this.candles[i].w + w) / 2 + 10) { ok = false; break; }
        }
        if (ok) break; x = rand(this.minX, this.maxX);
      }
      /* quick: 봉이 박살난 순간 0ms만에 다음 봉이 화면 안에 바로 등장(0.14s 팝인) — 기다림 0 */
      var y = initial ? rand(H * 0.24, H * 0.66) : (quick ? rand(H * 0.22, H * 0.6) : -h / 2 - rand(0, 30));
      var pct = '-' + rand(3.2, 9.8).toFixed(1) + '%';
      this.candles.push({
        x: x, cx: x, y: y, w: w, h: h, hp: 2 + (w > 62 ? 1 : 0), maxHp: 2 + (w > 62 ? 1 : 0),
        vy: initial ? rand(5, 12) : (quick ? rand(8, 16) : rand(36, 60)), phase: rand(0, 6.28), hitT: 0, pct: pct, seed: rand(0, 1),
        kx: 0, kvx: 0, tilt: 0, tiltV: 0, lastSide: 0, enter: quick ? 0 : 1
      });
    },
    down: function (E, x, y) {
      for (var i = this.candles.length - 1; i >= 0; i--) {
        var c = this.candles[i];
        if (Math.abs(x - c.cx) <= c.w / 2 + 16 && Math.abs(y - c.y) <= c.h / 2 + 36) {
          var m = E.mult();
          // 작용 방향: 봉의 왼쪽을 치면(hx<0) → 오른쪽(+x)으로 밀림 + 시계방향(+tilt), 오른쪽을 치면 반대. 정중앙은 아래로 압축만.
          var hx = (x - c.cx) / Math.max(1, c.w / 2);
          var side = hx < -0.2 ? 1 : (hx > 0.2 ? -1 : 0);
          var dirA = side > 0 ? 0 : (side < 0 ? Math.PI : Math.PI / 2);
          if (side !== 0) { c.kvx += side * 430; c.tiltV += side * 5.4; }
          else { c.tiltV += (Math.random() < 0.5 ? -1 : 1) * 0.9; }
          c.lastSide = side;
          E.regHit(); c.hp--; c.hitT = 0.2;
          E.addScore(10 * m);
          E.parts.sparks(x, y, 8, ['#8FD3FF', '#FFFFFF', '#4D9BFF'], { dir: dirA, spread: 0.95, max: 330 });
          E.parts.shards(x, y, 3, ['#8FD3FF', '#4D9BFF', '#BFE7FF'], { dir: dirA, spread: 1.0, max: 320, floor: this.floor, wMax: 10, hMax: 16 });
          E.parts.flare(x, y, 48, '#8FD3FF', 0.18);
          E.parts.ring(x, y, '#8FD3FF', 56, 0.22, 3);
          E.parts.text(x, y - 16, '+' + Math.round(10 * m), '#BFE7FF', 18, { life: 0.5, vy: -80, vx: side * 46 });
          E.hitstopFor(0.04); E.shakeAdd(5); if (side !== 0) E.recoil(side, 0, 3.2); AudioFX.glassTick(); vibrate(12);
          if (c.hp <= 0) { this.candles.splice(i, 1); this.destroy(E, c, x, y); }
          return;
        }
      }
      // 빈 곳을 치면 작은 불꽃만
      E.parts.sparks(x, y, 3, ['#8FD3FF', '#FFFFFF'], { max: 160 });
    },
    destroy: function (E, c, x, y) {
      var m = E.mult(); var bonus = Math.round(150 * m);
      var side = c.lastSide || 0; var dirA = side > 0 ? 0 : (side < 0 ? Math.PI : undefined);
      var bx = c.cx + c.kx;
      E.addScore(bonus);
      E.parts.shards(bx, c.y, 18, ['#8FD3FF', '#4D9BFF', '#2F6FE0', '#BFE7FF', '#FFFFFF'], { dir: dirA, spread: dirA === undefined ? undefined : 1.35, max: 540, floor: this.floor });
      E.parts.sparks(bx, c.y, 22, ['#8FD3FF', '#FFFFFF', '#4D9BFF', '#FFE7B0'], { dir: dirA, spread: dirA === undefined ? undefined : 1.35, max: 540 });
      E.parts.ring(bx, c.y, '#8FD3FF', 150, 0.42, 6);
      E.parts.flare(bx, c.y, 120, '#4D9BFF', 0.28);
      E.parts.text(bx, c.y - 34, '🚀 상한가! +' + bonus, '#FF9A9C', 26, { life: 1.05, vy: -62, vx: side * 40 });
      E.flashAdd('#4D9BFF', 0.2); E.shakeAdd(10); E.hitstopFor(0.07);
      E.recoil(side || (Math.random() < 0.5 ? 1 : -1), 0, 4.6);   // 로켓 발사(위 +y음수) 반동으로 카메라가 아래로 꽝
      E.recoil(0, -1, 3.2);
      AudioFX.shatter(); AudioFX.rocket(); AudioFX.coin(); vibrate([18, 30, 45]);
      this.rockets.push({ x: bx, y: c.y, vy: -640, t: 0 });
      this.wave++;
      this.spawnT = Math.min(this.spawnT, 0.24);
      /* 박살난 그 순간 다음 파란봉 즉시 등장(로켓·파편은 배경 파티클 레이어에서 계속 날아감) */
      if (this.candles.length < 5) this.spawn(E, false, true);
    },
    update: function (E, dt) {
      var H = E.H;
      for (var i = this.candles.length - 1; i >= 0; i--) {
        var c = this.candles[i];
        c.hitT = Math.max(0, c.hitT - dt);
        if (c.enter < 1) c.enter = Math.min(1, c.enter + dt / 0.14);
        c.kvx += (-170 * c.kx - 10.5 * c.kvx) * dt; c.kx = clamp(c.kx + c.kvx * dt, -54, 54);
        c.tiltV += (-200 * c.tilt - 9.5 * c.tiltV) * dt; c.tilt = clamp(c.tilt + c.tiltV * dt, -0.34, 0.34);
        c.y += c.vy * dt;
        c.cx = c.x + Math.sin(E.t * 1.4 + c.phase) * 6;
        if (c.y - c.h / 2 > H + 24) this.candles.splice(i, 1);
      }
      this.spawnT -= dt;
      if (this.candles.length < 4 && this.spawnT <= 0) { this.spawn(E, false, true); this.spawnT = rand(0.14, 0.3); }
      for (var r = this.rockets.length - 1; r >= 0; r--) {
        var k = this.rockets[r]; k.t += dt; k.y += k.vy * dt; k.vy *= 0.985;
        if (Math.random() < 0.8) E.parts.sparks(k.x + rand(-5, 5), k.y + 34, 1, ['#FFD166', '#FF7B5A', '#FFE7B0'], { dir: Math.PI / 2, spread: 0.5, min: 60, max: 180, g: -80 });
        if (k.t > 0.95) this.rockets.splice(r, 1);
      }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H;
      // 배경 차트(아주 흐리게)
      var base = H * 0.9, bw = (W - 30) / 16;
      for (var i = 0; i < 16; i++) {
        var b = this.bg[i], x = 16 + i * bw, col = b.up ? '#FF6B6B' : '#4D9BFF';
        ctx.save(); ctx.globalAlpha = 0.13;
        ctx.fillStyle = col; ctx.fillRect(x + bw * 0.2, base - b.h, bw * 0.6, b.h);
        ctx.fillRect(x + bw * 0.45, base - b.h - 12, 2, b.h + 24);
        ctx.restore();
      }
      // 캔들들
      for (var c = 0; c < this.candles.length; c++) {
        var cd = this.candles[c];
        var sq = cd.hitT > 0 ? cd.hitT / 0.2 : 0;
        var w = cd.w * (1 + 0.08 * sq), h = cd.h * (1 - 0.06 * sq);
        var x0 = cd.cx + cd.kx, y0 = cd.y;
        ctx.save();
        ctx.translate(x0, y0); ctx.rotate(cd.tilt); ctx.translate(-x0, -y0);
        if (cd.enter < 1) { var es = easeOutBack(clamp(cd.enter || 0, 0, 1)); ctx.translate(x0, y0); ctx.scale(lerp(0.78, 1, es), lerp(0.78, 1, es)); ctx.translate(-x0, -y0); }
        glowDot(ctx, x0, y0, w * 1.5, '#4D9BFF', 0.18);
        // 꼬리
        ctx.strokeStyle = '#6FB6FF'; ctx.lineWidth = 4; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(x0, y0 - h / 2 - 24); ctx.lineTo(x0, y0 + h / 2 + 24); ctx.stroke();
        // 몸통
        var g = ctx.createLinearGradient(x0 - w / 2, y0, x0 + w / 2, y0 + h / 2);
        g.addColorStop(0, '#57A9FF'); g.addColorStop(0.5, '#2A6FE8'); g.addColorStop(1, '#12388F');
        rr(ctx, x0 - w / 2, y0 - h / 2, w, h, 9); ctx.fillStyle = g; ctx.fill();
        ctx.strokeStyle = 'rgba(160,215,255,.85)'; ctx.lineWidth = 2; ctx.stroke();
        ctx.fillStyle = 'rgba(255,255,255,.22)'; rr(ctx, x0 - w / 2 + 5, y0 - h / 2 + 6, 6, h - 12, 3); ctx.fill();
        // 금 간 표시
        var dmg = cd.maxHp - cd.hp;
        if (dmg > 0) {
          ctx.strokeStyle = 'rgba(6,14,34,.75)'; ctx.lineWidth = 2;
          ctx.beginPath(); ctx.moveTo(x0 - w * 0.18, y0 - h * 0.32); ctx.lineTo(x0 + w * 0.05, y0 - h * 0.1); ctx.lineTo(x0 - w * 0.12, y0 + h * 0.06); ctx.lineTo(x0 + w * 0.16, y0 + h * 0.26); ctx.stroke();
          if (dmg > 1) { ctx.beginPath(); ctx.moveTo(x0 + w * 0.22, y0 - h * 0.24); ctx.lineTo(x0 + w * 0.02, y0 - h * 0.04); ctx.lineTo(x0 + w * 0.24, y0 + h * 0.2); ctx.stroke(); }
        }
        label(ctx, cd.pct, x0, y0 - h * 0.12, Math.min(15, w * 0.27), '#D7ECFF', 850, 'center', 3);
        label(ctx, '▼', x0, y0 + h * 0.2, Math.min(20, w * 0.34), '#9BD4FF', 900, 'center');
        ctx.restore();
      }
      // 빨간 상한가 로켓
      for (var r = 0; r < this.rockets.length; r++) this.drawRocket(ctx, this.rockets[r]);
      if (E.hits === 0) guidePill(ctx, W, H, '👆 파란봉을 연타로 때려부수고 빨간 상한가를 터뜨려!');
    },
    drawRocket: function (ctx, k) {
      var a = clamp(1 - Math.max(0, k.t - 0.6) / 0.35, 0, 1);
      ctx.save(); ctx.globalAlpha = a; ctx.translate(k.x, k.y);
      glowDot(ctx, 0, 0, 72, '#FF5A5F', 0.4);
      // 불꽃
      var fl = 34 + Math.sin(k.t * 40) * 10;
      var fg = ctx.createLinearGradient(0, 26, 0, 26 + fl);
      fg.addColorStop(0, '#FFF3C4'); fg.addColorStop(0.5, '#FFB03B'); fg.addColorStop(1, 'rgba(255,80,60,0)');
      ctx.fillStyle = fg; ctx.beginPath(); ctx.moveTo(-13, 24); ctx.quadraticCurveTo(0, 24 + fl * 1.2, 13, 24); ctx.closePath(); ctx.fill();
      // 몸통
      ctx.beginPath(); ctx.moveTo(0, -42); ctx.quadraticCurveTo(22, -16, 17, 16); ctx.lineTo(-17, 16); ctx.quadraticCurveTo(-22, -16, 0, -42); ctx.closePath();
      var bg = ctx.createLinearGradient(-18, 0, 18, 0); bg.addColorStop(0, '#FF8A8D'); bg.addColorStop(0.5, '#FF4D55'); bg.addColorStop(1, '#B91C2C');
      ctx.fillStyle = bg; ctx.fill(); ctx.strokeStyle = '#FFE7B0'; ctx.lineWidth = 2; ctx.stroke();
      // 날개
      ctx.fillStyle = '#FFD166';
      ctx.beginPath(); ctx.moveTo(-16, 4); ctx.lineTo(-30, 24); ctx.lineTo(-14, 20); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(16, 4); ctx.lineTo(30, 24); ctx.lineTo(14, 20); ctx.closePath(); ctx.fill();
      // 창문
      ctx.beginPath(); ctx.arc(0, -8, 8, 0, TAU); ctx.fillStyle = '#BFE7FF'; ctx.fill(); ctx.strokeStyle = '#1a3a6e'; ctx.lineWidth = 2; ctx.stroke();
      ctx.restore();
    }
  });

  /* ══════════════════════════════════════════════════════════════
     2) ⌨️ 책상·키보드 박살내기
     ══════════════════════════════════════════════════════════════ */
  defineGame({
    key: 'g2', emoji: '⌨️', title: '책상·키보드 박살내기', card: '키캡 와르르! 연타로 책상 완파', accent: '#EAC468',
    comboWindow: 2.2, tiers: [500, 1500],
    titles: ['키캡 수집가', '책상 파괴자', '사무실 최강의 주먹'],
    init: function (E) {
      this.maxHp = 100; this.hp = 100; this.cracks = []; this.monShake = 0; this.destroyed = false;
      this.respawnT = 0; this.enterT = 1; this.tilt = 0; this.tiltV = 0; this.lastDir = 1; this.monShakeDir = 1; this.layout(E); this.buildKeys(E);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) {
      var W = E.W, H = E.H;
      this.desk = { x: W * 0.045, y: H * 0.665, w: W * 0.91, h: H * 0.27 };
      this.mon = { x: W * 0.13, y: H * 0.085, w: W * 0.74, h: H * 0.295 };
      this.kb = { x: W * 0.06, y: H * 0.705, w: W * 0.68, h: H * 0.185 };
      this.mouse = { x: W * 0.80, y: H * 0.745, w: W * 0.13, h: H * 0.105 };
      this.floor = H * 0.915;
    },
    buildKeys: function (E) {
      this.keys = [];
      var kb = this.kb, cols = 11, rows = 4, gap = Math.max(2.5, kb.w * 0.012);
      var kw = (kb.w - gap * (cols - 1)) / cols, kh = (kb.h - gap * (rows - 1)) / rows;
      var pal = ['#22D3EE', '#A78BFA', '#F472B6', '#FBBF24', '#34D399', '#60A5FA', '#F87171', '#EAC468'];
      var chars = 'QWERTYUIOPASDFGHJKLZXCVBNM!?@$%';
      for (var r = 0; r < rows; r++) {
        for (var c = 0; c < cols; c++) {
          this.keys.push({
            x: kb.x + c * (kw + gap), y: kb.y + r * (kh + gap), w: kw, h: kh,
            color: pal[Math.floor(Math.random() * pal.length)], ch: chars[(r * cols + c) % chars.length], alive: true
          });
        }
      }
    },
    makeCrack: function (E, x, y) {
      var arms = [], n = randi(4, 6);
      for (var a = 0; a < n; a++) {
        var an = rand(0, TAU), len = rand(22, 62), pts = [[x, y]], px = x, py = y;
        for (var s = 0; s < 3; s++) {
          an += rand(-0.5, 0.5); var seg = len / 3 * rand(0.6, 1.2);
          px += Math.cos(an) * seg; py += Math.sin(an) * seg; pts.push([px, py]);
        }
        arms.push(pts);
      }
      return { x: x, y: y, arms: arms };
    },
    hitKey: function (x, y) {
      var best = null, bd = 1e9;
      for (var i = 0; i < this.keys.length; i++) {
        var k = this.keys[i]; if (!k.alive) continue;
        if (x >= k.x - 2 && x <= k.x + k.w + 2 && y >= k.y - 2 && y <= k.y + k.h + 2) return k;
        var d = Math.hypot(x - (k.x + k.w / 2), y - (k.y + k.h / 2));
        if (d < bd) { bd = d; best = k; }
      }
      return bd < 52 ? best : null;
    },
    knockKey: function (E, k, vx, vy, dir) {
      k.alive = false;
      var cp = E.parts.cap(k.x + k.w / 2, k.y + k.h / 2, k.w * 0.94, k.h * 0.94, k.color, k.ch, vx, vy, this.floor);
      if (dir) cp.vr = dir * rand(4.5, 10);
      return cp;
    },
    down: function (E, x, y) {
      /* 완파 직후 0ms 입력: 깨지는 그 순간에 또 때리면 새 책상이 이미 들어와 있고 그 타격이 바로 들어간다 */
      if (this.destroyed) {
        this.destroyed = false; this.respawnT = 0; this.hp = this.maxHp; this.cracks = []; this.tilt = 0; this.tiltV = 0; this.enterT = 0; this.buildKeys(E);
        AudioFX.ding();
      }
      var mon = this.mon, d = this.desk;
      var inMon = x >= mon.x - 10 && x <= mon.x + mon.w + 10 && y >= mon.y - 14 && y <= mon.y + mon.h + 40;
      var inDesk = x >= d.x - 8 && x <= d.x + d.w + 8 && y >= d.y - 14 && y <= E.H - 30;
      if (!inMon && !inDesk && y < E.H * 0.58) return;
      // 때린 좌표 보다 반대쪽(+x/-x)으로 튕김: 왼쪽을 때리면 오른쪽(+1), 오른쪽을 때리면 왼쪽(-1)
      var cxc = inMon ? mon.x + mon.w / 2 : this.kb.x + this.kb.w / 2;
      var dir = Math.abs(x - cxc) < 7 ? (Math.random() < 0.5 ? 1 : -1) : (x < cxc ? 1 : -1);
      this.lastDir = dir;
      this.tiltV += (x < cxc ? -1 : 1) * 2.7;    // 맞은 쪽이 먼저 내려앉음(왼쪽 타 → 왼쪽이 아래로 = 음의 회전)
      var m = E.mult(); E.regHit();
      this.hp = Math.max(0, this.hp - this.maxHp / 22);
      E.addScore(8 * m);
      E.parts.text(x, y - 16, '+' + Math.round(8 * m), '#FFE7B0', 17, { life: 0.45, vy: -72, vx: dir * 36 });
      E.parts.flare(x, y, 40, '#FFE7B0', 0.16);
      E.parts.ring(x, y, '#FFE7B0', 58, 0.22, 3);
      E.parts.sparks(x, y, 6, ['#FFE7B0', '#FFFFFF', '#EAC468'], { dir: dir > 0 ? 0 : Math.PI, spread: 1.0, max: 330 });
      E.hitstopFor(0.025); E.shakeAdd(3.6); E.recoil(dir, 0, 2.6); vibrate(10);
      if (inMon) {
        this.monShake = 0.18; this.monShakeDir = dir; AudioFX.clack();
        this.cracks.push(this.makeCrack(E, x, y));
        if (this.cracks.length > 16) this.cracks.splice(0, this.cracks.length - 16);
      } else {
        AudioFX.key(randi(1, 7));
        var k = this.hitKey(x, y);
        if (k) this.knockKey(E, k, dir * rand(200, 320) + rand(-40, 40), rand(-740, -430), dir);
      }
      if (this.hp <= 0) this.destroyAll(E, x, y);
    },
    destroyAll: function (E, x, y) {
      var m = E.mult(); var bonus = Math.round(400 * m); E.addScore(bonus);
      var kd = this.lastDir || 1;
      this.destroyed = true; this.respawnT = 0.16; this.hp = 0; this.cracks = []; this.tiltV += kd * 4.2;
      E.hitstopFor(0.09); E.shakeAdd(17); E.flashAdd('#FFE7B0', 0.36); E.recoil(kd, 0, 6.5);
      AudioFX.shatter(); AudioFX.boom(); vibrate([25, 40, 60]);
      E.parts.text(E.W / 2, E.H * 0.40, '💥 완파!! +' + bonus, '#FFE7B0', 34, { life: 1.1, vy: -42, vx: kd * 26 });
      var mon = this.mon;
      for (var i = 0; i < 26; i++) {
        var gx = rand(mon.x + 16, mon.x + mon.w - 16), gy = rand(mon.y + 16, mon.y + mon.h - 16);
        E.parts.shards(gx, gy, 1, ['#8FD3FF', '#4D9BFF', '#CFEFFF', '#FFFFFF'], { dir: kd > 0 ? 0 : Math.PI, spread: 1.25, max: 560, floor: this.floor, wMax: 16, hMax: 26 });
      }
      for (var k = 0; k < this.keys.length; k++) {
        var key = this.keys[k];
        if (key.alive) this.knockKey(E, key, kd * rand(240, 420) + rand(-50, 50), rand(-1020, -520), kd);
      }
      E.parts.confetti(x, y, 26, ['#EAC468', '#FFE7B0', '#8FD3FF', '#FF9A9C', '#FFFFFF'], { dir: kd > 0 ? 0 : Math.PI, max: 580 });
      E.parts.ring(E.W / 2, E.H * 0.45, '#FFE7B0', 250, 0.5, 8);
    },
    update: function (E, dt, rdt) {
      var rt = rdt || dt;
      this.monShake = Math.max(0, this.monShake - dt);
      this.tiltV += (-230 * this.tilt - 12 * this.tiltV) * dt; this.tilt = clamp(this.tilt + this.tiltV * dt, -0.085, 0.085);
      if (this.enterT < 1) this.enterT = Math.min(1, this.enterT + rt / 0.125);
      if (this.destroyed) {
        this.respawnT -= rt;
        if (this.respawnT <= 0) {
          this.hp = this.maxHp; this.cracks = []; this.destroyed = false; this.enterT = 0; this.tilt = 0; this.tiltV = 0; this.buildKeys(E);
          AudioFX.ding(); E.parts.text(E.W / 2, E.H * 0.42, '새 책상 도착! ✨', '#FFE7B0', 24, { life: 0.9 });
        }
      }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, d = this.desk;
      var dcx = d.x + d.w / 2, dcy = d.y + d.h * 0.35;
      ctx.save();
      ctx.translate(dcx, dcy + Math.abs(this.tilt) * 26); ctx.rotate(this.tilt); ctx.translate(-dcx, -dcy);
      var dg = ctx.createLinearGradient(0, d.y, 0, d.y + d.h);
      dg.addColorStop(0, '#2b3760'); dg.addColorStop(1, '#151d36');
      rr(ctx, d.x, d.y, d.w, d.h, 16); ctx.fillStyle = dg; ctx.fill();
      ctx.strokeStyle = 'rgba(234,196,104,.28)'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.fillStyle = 'rgba(255,255,255,.06)'; ctx.fillRect(d.x + 14, d.y + 3, d.w - 28, 3);
      if (!this.destroyed) {
        ctx.save(); ctx.globalAlpha = this.enterT;
        this.drawMonitor(E, ctx, false);
        this.drawMouse(E, ctx);
        this.drawKeyboard(E, ctx);
        ctx.restore();
      } else {
        this.drawMonitor(E, ctx, true);
        label(ctx, '화면 산산조각…', W / 2, this.mon.y + this.mon.h * 0.52, 17, '#8E9BB0', 800, 'center');
      }
      ctx.restore();
      // 내구도 바
      var bw = W * 0.6, bx = (W - bw) / 2, by = 14;
      rr(ctx, bx, by, bw, 14, 7); ctx.fillStyle = 'rgba(4,8,18,.72)'; ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,.14)'; ctx.lineWidth = 1; ctx.stroke();
      var pct = this.hp / this.maxHp;
      if (pct > 0) {
        rr(ctx, bx + 2, by + 2, Math.max(8, (bw - 4) * pct), 10, 5);
        var hg = ctx.createLinearGradient(bx, 0, bx + bw, 0);
        hg.addColorStop(0, '#EAC468'); hg.addColorStop(1, pct < 0.35 ? '#FF5A5F' : '#FFE7B0');
        ctx.fillStyle = hg; ctx.fill();
      }
      label(ctx, '책상 내구도 ' + Math.round(pct * 100) + '%', W / 2, by + 7.5, 10, '#fff', 800, 'center', 3);
      if (E.hits === 0) guidePill(ctx, W, H, '👆 키보드·모니터를 연타로 때려부수세요!');
    },
    drawMonitor: function (E, ctx, broken) {
      var mon = this.mon, sx = this.monShake > 0 ? this.monShakeDir * 3.2 * (this.monShake / 0.18) + rand(-1.2, 1.2) : 0, sy = this.monShake > 0 ? rand(-2.2, 2.2) : 0;
      var x = mon.x + sx, y = mon.y + sy, w = mon.w, h = mon.h;
      // 스탠드
      ctx.fillStyle = '#232d4c'; rr(ctx, x + w / 2 - 26, y + h + 8, 52, 20, 5); ctx.fill();
      rr(ctx, x + w / 2 - 54, y + h + 24, 108, 11, 6); ctx.fill();
      // 프레임
      rr(ctx, x - 10, y - 10, w + 20, h + 20, 18);
      var fg = ctx.createLinearGradient(0, y - 10, 0, y + h + 10); fg.addColorStop(0, '#33406a'); fg.addColorStop(1, '#141b33');
      ctx.fillStyle = fg; ctx.fill(); ctx.strokeStyle = '#4d5f96'; ctx.lineWidth = 1.5; ctx.stroke();
      // 화면
      rr(ctx, x, y, w, h, 10);
      var sg = ctx.createLinearGradient(0, y, 0, y + h); sg.addColorStop(0, '#11244e'); sg.addColorStop(1, '#081226');
      ctx.fillStyle = sg; ctx.fill();
      ctx.save(); rr(ctx, x, y, w, h, 10); ctx.clip();
      // 미니 차트
      ctx.strokeStyle = 'rgba(255,255,255,.06)'; ctx.lineWidth = 1;
      for (var gy = y + h * 0.3; gy < y + h; gy += h * 0.22) { ctx.beginPath(); ctx.moveTo(x, gy); ctx.lineTo(x + w, gy); ctx.stroke(); }
      ctx.beginPath(); ctx.moveTo(x + w * 0.05, y + h * 0.34);
      var pts = [[0.05, 0.34], [0.2, 0.3], [0.32, 0.48], [0.46, 0.42], [0.58, 0.62], [0.72, 0.58], [0.86, 0.78], [0.95, 0.84]];
      for (var i = 1; i < pts.length; i++) {
        var p0 = pts[i - 1], p1 = pts[i];
        ctx.quadraticCurveTo(x + w * (p0[0] + p1[0]) / 2, y + h * p0[1], x + w * p1[0], y + h * p1[1]);
      }
      ctx.strokeStyle = '#4D9BFF'; ctx.lineWidth = 3; ctx.lineJoin = 'round'; ctx.stroke();
      label(ctx, '📉 내 계좌', x + 12, y + 20, 13, '#BFE7FF', 800, 'left');
      label(ctx, '수익률  -18.4%', x + w - 12, y + 20, Math.min(13, w * 0.055), '#8FD3FF', 850, 'right');
      if (!broken) {
        for (var c = 0; c < this.cracks.length; c++) {
          var cr = this.cracks[c];
          ctx.save(); ctx.strokeStyle = 'rgba(235,246,255,.85)'; ctx.shadowColor = 'rgba(180,220,255,.9)'; ctx.shadowBlur = 5; ctx.lineWidth = 1.5;
          for (var a = 0; a < cr.arms.length; a++) {
            var arm = cr.arms[a]; ctx.beginPath(); ctx.moveTo(arm[0][0], arm[0][1]);
            for (var s = 1; s < arm.length; s++) ctx.lineTo(arm[s][0], arm[s][1]);
            ctx.stroke();
          }
          ctx.restore();
        }
      } else {
        // 뚫린 화면
        ctx.fillStyle = 'rgba(2,5,12,.72)'; ctx.beginPath(); ctx.arc(x + w * 0.5, y + h * 0.52, w * 0.3, 0, TAU); ctx.fill();
        ctx.strokeStyle = 'rgba(220,240,255,.85)'; ctx.lineWidth = 2;
        for (var k = 0; k < 10; k++) {
          var an = k / 10 * TAU + 0.2;
          ctx.beginPath(); ctx.moveTo(x + w * 0.5 + Math.cos(an) * w * 0.28, y + h * 0.52 + Math.sin(an) * h * 0.22);
          ctx.lineTo(x + w * 0.5 + Math.cos(an + 0.15) * w * 0.5, y + h * 0.52 + Math.sin(an + 0.15) * h * 0.48); ctx.stroke();
        }
      }
      ctx.restore();
    },
    drawKeyboard: function (E, ctx) {
      var kb = this.kb;
      rr(ctx, kb.x - 7, kb.y - 7, kb.w + 14, kb.h + 14, 11); ctx.fillStyle = '#1b2440'; ctx.fill();
      ctx.strokeStyle = '#3b4a76'; ctx.lineWidth = 1.5; ctx.stroke();
      for (var i = 0; i < this.keys.length; i++) {
        var k = this.keys[i]; if (!k.alive) continue;
        var sg = ctx.createLinearGradient(0, k.y, 0, k.y + k.h + 3);
        sg.addColorStop(0, hexA(k.color, 0.45)); sg.addColorStop(1, 'rgba(0,0,0,.35)');
        rr(ctx, k.x, k.y + 3, k.w, k.h, 4); ctx.fillStyle = 'rgba(0,0,0,.45)'; ctx.fill();
        rr(ctx, k.x, k.y, k.w, k.h, 4); ctx.fillStyle = k.color; ctx.fill();
        rr(ctx, k.x, k.y, k.w, k.h, 4); ctx.fillStyle = sg; ctx.fill();
        ctx.strokeStyle = 'rgba(255,255,255,.42)'; ctx.lineWidth = 1; ctx.stroke();
        ctx.fillStyle = 'rgba(255,255,255,.28)'; rr(ctx, k.x + 3, k.y + 2.5, k.w - 6, 2.5, 1.5); ctx.fill();
        label(ctx, k.ch, k.x + k.w / 2, k.y + k.h / 2 + 1, Math.min(10.5, k.h * 0.46), 'rgba(10,16,32,.82)', 850, 'center');
      }
    },
    drawMouse: function (E, ctx) {
      var m = this.mouse, cx = m.x + m.w / 2, cy = m.y + m.h / 2;
      ctx.save();
      ctx.strokeStyle = '#3b4a76'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(cx, m.y + 4); ctx.quadraticCurveTo(cx - 16, m.y - 16, cx - 2, this.desk.y + 8); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(cx, cy, m.w / 2, m.h / 2, 0, 0, TAU);
      var mg = ctx.createLinearGradient(0, m.y, 0, m.y + m.h); mg.addColorStop(0, '#3a4a7c'); mg.addColorStop(1, '#141c36');
      ctx.fillStyle = mg; ctx.fill(); ctx.strokeStyle = '#6376ad'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.beginPath(); ctx.moveTo(cx, m.y + 4); ctx.lineTo(cx, m.y + m.h * 0.42); ctx.strokeStyle = 'rgba(255,255,255,.16)'; ctx.lineWidth = 1.5; ctx.stroke();
      rr(ctx, cx - m.w * 0.09, m.y + m.h * 0.16, m.w * 0.18, m.h * 0.24, 3); ctx.fillStyle = '#EAC468'; ctx.fill();
      ctx.restore();
    }
  });

  /* ══════════════════════════════════════════════════════════════
     3) 🐳 공매도 고래 샌드백
     ══════════════════════════════════════════════════════════════ */
  defineGame({
    key: 'g3', emoji: '🐳', title: '공매도 고래 샌드백', card: '찰진 반동 펀치 + 30초 DPS 랭킹', accent: '#4DA6FF',
    duration: 30, dpsMode: true, comboWindow: 2.4, tiers: [220, 480],
    titles: ['고래 간지럼꾼', '공매도 헌터', '고래도 울고 가는 펀치왕'],
    init: function (E) {
      this.th = 0; this.om = 0; this.hitT = 0; this.squash = 0; this.squashSide = 1; this.punches = [];
      this.faceT = 0; this.blinkT = 0; this.sideFlash = { l: 0, r: 0 };
      this.layout(E);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) {
      this.px = E.W / 2; this.py = E.H * 0.105; this.L = E.H * 0.345;
      this.wr = Math.min(E.W * 0.27, E.H * 0.165);
      // 진자 최대 각도: 고래 몸통(wr*1.08)이 화면 밖으로 나가지 않는 선
      this.maxTh = Math.asin(clamp((E.W / 2 - this.wr * 1.08) / this.L, 0.12, 0.8));
    },
    down: function (E, x, y) {
      var wx = this.px + Math.sin(this.th) * this.L, wy = this.py + Math.cos(this.th) * this.L;
      // 화면 왼쪽(또는 '왼쪽 펀치' 버튼) 탭 → side=+1(왼쪽에서 출발) / 오른쪽 → side=-1(오른쪽에서 출발)
      var side = x < wx ? 1 : -1;
      var counter = (this.om * side < -0.35);
      var m = E.mult(); E.regHit();
      var dmg = Math.round(rand(9, 15) * m * (counter ? 1.35 : 1));
      E.addScore(dmg);
      var imp = counter ? 2.05 : 1.6;
      if (this.om * side < 0) imp *= 1.12;
      this.om += side * imp;
      this.hitT = 0.26; this.squash = 1; this.squashSide = side; this.faceT = 0; this.lastSide = side;
      this.sideFlash[side > 0 ? 'l' : 'r'] = 1;
      this.punches.push({ side: side, t: 0, dur: 0.34, y: wy + rand(-this.wr * 0.25, this.wr * 0.3) });
      var ix = wx - side * this.wr * 0.95, iy = wy;
      E.parts.sparks(ix, iy, 10, ['#FFE7B0', '#FF9A9C', '#FFFFFF', '#FF5A5F'], { dir: side > 0 ? 0 : Math.PI, spread: 0.85, max: 430 });
      E.parts.drops(wx + rand(-this.wr * 0.5, this.wr * 0.5), wy - this.wr * 0.55, 5, ['#8FD3FF', '#CFEFFF', '#FFFFFF'], { max: 300, dir: side > 0 ? 0 : Math.PI });
      var starBase = side > 0 ? 0 : Math.PI;
      for (var s = 0; s < 3; s++) {
        var a = starBase + rand(-1.0, 1.0);
        E.parts.add({ type: 'text', x: ix + Math.cos(a) * 34, y: iy + Math.sin(a) * 26, vx: Math.cos(a) * 105, vy: Math.sin(a) * 70 - rand(30, 90), life: 0.6, text: pick(['★', '✦', '✧']), color: '#FFE7B0', size: rand(18, 26), weight: 900 });
      }
      E.parts.flare(ix, iy, 74, '#FFB3B5', 0.2);
      E.parts.ring(ix, iy, '#FFE7B0', 70, 0.22, 3);
      if (counter) E.parts.text(wx + rand(-34, 34), wy - this.wr * 1.55 - rand(0, 26), '카운터! +' + dmg, '#FFE7B0', 22, { life: 0.72, vy: -78, vx: side * 38 });
      else E.parts.text(ix + side * rand(14, 44), iy - 30 - rand(0, 28), pick(['퍽!', '파웁!', '쾅!', 'POW!', '퍽퍽!']) + ' +' + dmg, '#FFFFFF', 22, { life: 0.6, vy: -90, vx: side * 44 });
      E.hitstopFor(0.05); E.shakeAdd(counter ? 9 : 6); E.recoil(side, 0, counter ? 5.2 : 3.6); AudioFX.punch(1 + rand(-0.12, 0.15)); AudioFX.whoosh(); vibrate(22);
    },
    update: function (E, dt) {
      this.hitT = Math.max(0, this.hitT - dt); this.squash = Math.max(0, this.squash - dt * 4.2); this.faceT += dt; this.blinkT += dt;
      if (this.blinkT > 3.2) this.blinkT = 0;
      var acc = -(1500 / this.L) * Math.sin(this.th) * 1.15 - this.om * 0.9;
      this.om += acc * dt; this.th += this.om * dt;
      var lim = this.maxTh || 1.0;
      if (Math.abs(this.th) > lim) { this.th = clamp(this.th, -lim, lim); this.om *= -0.4; }
      for (var i = this.punches.length - 1; i >= 0; i--) { var p = this.punches[i]; p.t += dt; if (p.t > p.dur) this.punches.splice(i, 1); }
      this.sideFlash.l = Math.max(0, this.sideFlash.l - dt * 3);
      this.sideFlash.r = Math.max(0, this.sideFlash.r - dt * 3);
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, th = this.th, L = this.L, px = this.px, py = this.py, r = this.wr;
      var wx = px + Math.sin(th) * L, wy = py + Math.cos(th) * L;
      // 천장 고리
      ctx.fillStyle = '#2a3558'; rr(ctx, px - 46, 0, 92, 16, 0); ctx.fill();
      ctx.fillStyle = '#EAC468'; ctx.beginPath(); ctx.arc(px, 16, 8, 0, TAU); ctx.fill();
      ctx.fillStyle = '#0a1122'; ctx.beginPath(); ctx.arc(px, 16, 3.2, 0, TAU); ctx.fill();
      // 줄 + 고래  ※ th>0 = 화면 오른쪽(+x)으로 쏠림 → 캔버스 rotate(+)는 시계방향(왼쪽으로 감)이라 부호 반대로 그린다
      ctx.save(); ctx.translate(px, py); ctx.rotate(-th);
      ctx.strokeStyle = '#b08a54'; ctx.lineWidth = 6; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, L - r * 0.86); ctx.stroke();
      ctx.strokeStyle = 'rgba(255,231,176,.4)'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(-1.5, 0); ctx.lineTo(-1.5, L - r * 0.86); ctx.stroke();
      ctx.translate(0, L);
      var sq = this.squash, sgn = this.squashSide;
      ctx.rotate(sgn * 0.12 * sq);
      ctx.translate(sgn * r * 0.07 * sq, 0);
      ctx.scale(1 - 0.14 * sq, 1 + 0.1 * sq);
      this.drawWhale(E, ctx, r);
      ctx.restore();
      // 글러브
      for (var i = 0; i < this.punches.length; i++) this.drawGlove(E, ctx, this.punches[i], wx, wy, r, W);
      // 좌우 안내
      var bl = 0.55 + 0.35 * Math.abs(Math.sin(E.t * 2.4));
      var lr = 1 - this.sideFlash.l, rr2 = 1 - this.sideFlash.r;
      ctx.save();
      ctx.globalAlpha = clamp(0.45 + this.sideFlash.l * 0.55, 0, 1);
      rr(ctx, 10, H - 56, 128, 40, 13); ctx.fillStyle = this.sideFlash.l > 0.2 ? 'rgba(255,90,95,.35)' : 'rgba(10,16,32,.55)'; ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,.14)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '👊 왼쪽 펀치', 74, H - 36, 12.5, '#FFE7B0', 800, 'center');
      ctx.globalAlpha = clamp(0.45 + this.sideFlash.r * 0.55, 0, 1);
      rr(ctx, W - 138, H - 56, 128, 40, 13); ctx.fillStyle = this.sideFlash.r > 0.2 ? 'rgba(255,90,95,.35)' : 'rgba(10,16,32,.55)'; ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,.14)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '오른쪽 펀치 👊', W - 74, H - 36, 12.5, '#FFE7B0', 800, 'center');
      ctx.restore();
      // 실시간 DPS / 총 데미지
      var el = E.timerStarted ? Math.max(0.5, E.duration - E.timeLeft) : 0;
      var dps = el > 0 ? E.score / el : 0;
      ctx.save();
      rr(ctx, 10, 12, 108, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.7)'; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, 'DPS ' + dps.toFixed(1), 64, 26.5, 12.5, '#FFE7B0', 850, 'center');
      rr(ctx, W - 118, 12, 108, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.7)'; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '데미지 ' + fmt(E.score), W - 64, 26.5, 12.5, '#FFE7B0', 850, 'center');
      ctx.restore();
      if (E.hits === 0) guidePill(ctx, W, H - 52, '👆 탭하면 30초 DPS 시작! 좌우 번갈아 치면 카운터!');
    },
    drawWhale: function (E, ctx, r) {
      // 꼬리
      ctx.fillStyle = '#2E78DB';
      ctx.beginPath(); ctx.moveTo(-r * 0.45, r * 0.55);
      ctx.quadraticCurveTo(-r * 1.15, r * 0.7, -r * 1.62, r * 0.38);
      ctx.quadraticCurveTo(-r * 1.42, r * 0.82, -r * 1.7, r * 1.05);
      ctx.quadraticCurveTo(-r * 1.05, r * 1.06, -r * 0.6, r * 0.86);
      ctx.closePath(); ctx.fill(); ctx.strokeStyle = '#6FB6FF'; ctx.lineWidth = 2; ctx.stroke();
      // 몸통
      ctx.beginPath(); ctx.ellipse(0, 0, r * 1.08, r * 0.94, 0, 0, TAU);
      var bg = ctx.createLinearGradient(0, -r, 0, r);
      bg.addColorStop(0, '#6EC1FF'); bg.addColorStop(0.55, '#3B8CF0'); bg.addColorStop(1, '#1B55B8');
      ctx.fillStyle = bg; ctx.fill(); ctx.strokeStyle = 'rgba(190,230,255,.85)'; ctx.lineWidth = 3; ctx.stroke();
      // 배
      ctx.save(); ctx.beginPath(); ctx.ellipse(0, 0, r * 1.02, r * 0.88, 0, 0, TAU); ctx.clip();
      ctx.beginPath(); ctx.ellipse(0, r * 0.44, r * 0.95, r * 0.62, 0, 0, TAU); ctx.fillStyle = '#D6EEFF'; ctx.fill();
      ctx.strokeStyle = 'rgba(110,170,235,.45)'; ctx.lineWidth = 2;
      for (var i = -2; i <= 2; i++) { ctx.beginPath(); ctx.moveTo(i * r * 0.28, r * 0.34); ctx.quadraticCurveTo(i * r * 0.3, r * 0.66, i * r * 0.26, r * 0.98); ctx.stroke(); }
      ctx.restore();
      // 옆 지느러미
      ctx.fillStyle = '#2568CC';
      ctx.beginPath(); ctx.moveTo(r * 0.62, r * 0.02); ctx.quadraticCurveTo(r * 1.3, r * 0.12, r * 1.34, r * 0.5); ctx.quadraticCurveTo(r * 1.02, r * 0.42, r * 0.74, r * 0.28); ctx.closePath(); ctx.fill();
      // 스트랩(줄 묶임)
      ctx.strokeStyle = '#b08a54'; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.arc(0, -r * 0.74, r * 0.36, Math.PI * 1.12, Math.PI * 1.88); ctx.stroke();
      // 선글라스
      var slip = this.hitT > 0.1 ? 4 : 0;
      var ly = -r * 0.2 + slip;
      ctx.fillStyle = '#0b1020'; ctx.strokeStyle = '#EAC468'; ctx.lineWidth = 2.5;
      rr(ctx, -r * 0.72, ly - r * 0.2, r * 0.62, r * 0.4, r * 0.14); ctx.fill(); ctx.stroke();
      rr(ctx, r * 0.1, ly - r * 0.2, r * 0.62, r * 0.4, r * 0.14); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-r * 0.12, ly - r * 0.04); ctx.quadraticCurveTo(0, ly - r * 0.12, r * 0.12, ly - r * 0.04); ctx.stroke();
      ctx.fillStyle = 'rgba(255,255,255,.55)';
      ctx.beginPath(); ctx.moveTo(-r * 0.6, ly - r * 0.1); ctx.lineTo(-r * 0.46, ly - r * 0.16); ctx.lineTo(-r * 0.54, ly + r * 0.04); ctx.lineTo(-r * 0.66, ly + r * 0.04); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(r * 0.22, ly - r * 0.1); ctx.lineTo(r * 0.36, ly - r * 0.16); ctx.lineTo(r * 0.28, ly + r * 0.04); ctx.lineTo(r * 0.16, ly + r * 0.04); ctx.closePath(); ctx.fill();
      // 볼터치
      ctx.fillStyle = 'rgba(255,150,170,.4)';
      ctx.beginPath(); ctx.ellipse(-r * 0.66, r * 0.18, r * 0.15, r * 0.09, 0, 0, TAU); ctx.fill();
      ctx.beginPath(); ctx.ellipse(r * 0.62, r * 0.18, r * 0.15, r * 0.09, 0, 0, TAU); ctx.fill();
      // 입
      if (this.hitT > 0.08) {
        ctx.fillStyle = '#7a1f3d'; ctx.beginPath(); ctx.ellipse(0, r * 0.3, r * 0.16, r * 0.13, 0, 0, TAU); ctx.fill();
        ctx.fillStyle = '#FF8FA3'; ctx.beginPath(); ctx.ellipse(0, r * 0.36, r * 0.1, r * 0.06, 0, 0, TAU); ctx.fill();
      } else {
        ctx.strokeStyle = '#14315f'; ctx.lineWidth = r * 0.07; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(-r * 0.2, r * 0.26); ctx.quadraticCurveTo(0, r * 0.42, r * 0.2, r * 0.26); ctx.stroke();
      }
      // 눈썹(맞으면 찡그림)
      if (this.hitT > 0.1) {
        ctx.strokeStyle = '#14315f'; ctx.lineWidth = 4; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(-r * 0.6, -r * 0.46); ctx.lineTo(-r * 0.22, -r * 0.36); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(r * 0.6, -r * 0.46); ctx.lineTo(r * 0.22, -r * 0.36); ctx.stroke();
      }
      // 땀방울
      if (this.hitT > 0.06) {
        ctx.fillStyle = '#BFE7FF';
        ctx.beginPath(); ctx.arc(r * 0.86, -r * 0.56, 5, 0, TAU); ctx.fill();
        ctx.beginPath(); ctx.arc(r * 0.98, -r * 0.36, 3.5, 0, TAU); ctx.fill();
      }
      // 맞은 순간 별
      if (this.hitT > 0.14) {
        ctx.fillStyle = '#FFE7B0';
        drawStar(ctx, -this.squashSide * r * 1.0, -r * 0.1, 12, 5, E.t * 6); ctx.fill();
      }
    },
    drawGlove: function (E, ctx, p, wx, wy, r, W) {
      var k = p.t / p.dur;
      var reach = k < 0.16 ? easeOut(k / 0.16) : (k < 0.42 ? 1 : 1 - easeOut((k - 0.42) / 0.58));
      var gr = r * 0.6;
      var fromX = wx - p.side * (W * 0.62 + gr * 2), hitX = wx - p.side * r * 0.86;
      var gx = lerp(fromX, hitX, reach), gy = p.y;
      ctx.save(); ctx.translate(gx, gy); ctx.rotate(p.side > 0 ? 0 : Math.PI);
      // 속도선
      if (reach > 0.45 && k < 0.5) {
        ctx.strokeStyle = 'rgba(255,255,255,.3)'; ctx.lineWidth = 3; ctx.lineCap = 'round';
        for (var i = -1; i <= 1; i++) { ctx.beginPath(); ctx.moveTo(-gr * 2.2, i * gr * 0.55); ctx.lineTo(-gr * 3.4, i * gr * 0.55); ctx.stroke(); }
      }
      // 커프스
      rr(ctx, -gr * 1.95, -gr * 0.72, gr * 0.78, gr * 1.44, gr * 0.18);
      var cg = ctx.createLinearGradient(0, -gr, 0, gr); cg.addColorStop(0, '#FFFFFF'); cg.addColorStop(1, '#C9D4E6');
      ctx.fillStyle = cg; ctx.fill(); ctx.strokeStyle = '#8FA2BF'; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = '#E63946'; ctx.fillRect(-gr * 1.74, -gr * 0.72, gr * 0.12, gr * 1.44);
      // 주먹
      ctx.beginPath(); ctx.ellipse(-gr * 0.32, 0, gr * 1.08, gr * 0.95, 0, 0, TAU);
      var fg = ctx.createRadialGradient(-gr * 0.6, -gr * 0.4, gr * 0.1, 0, 0, gr * 1.3);
      fg.addColorStop(0, '#FF7B7F'); fg.addColorStop(0.55, '#E63946'); fg.addColorStop(1, '#8E1622');
      ctx.fillStyle = fg; ctx.fill(); ctx.strokeStyle = '#FFD3D5'; ctx.lineWidth = 2.5; ctx.stroke();
      // 엄지
      ctx.beginPath(); ctx.ellipse(gr * 0.12, -gr * 0.82, gr * 0.5, gr * 0.36, -0.5, 0, TAU);
      ctx.fillStyle = '#F1525D'; ctx.fill(); ctx.strokeStyle = '#FFD3D5'; ctx.lineWidth = 2; ctx.stroke();
      // 손가락 홈
      ctx.strokeStyle = 'rgba(110,16,26,.55)'; ctx.lineWidth = 2.5; ctx.lineCap = 'round';
      for (var j = 0; j < 3; j++) { ctx.beginPath(); ctx.arc(gr * 0.46, -gr * 0.3 + j * gr * 0.32, gr * 0.2, -1.1, 1.1); ctx.stroke(); }
      // 하이라이트
      ctx.fillStyle = 'rgba(255,255,255,.32)'; ctx.beginPath(); ctx.ellipse(-gr * 0.62, -gr * 0.4, gr * 0.34, gr * 0.17, -0.5, 0, TAU); ctx.fill();
      ctx.restore();
    },
    endTitle: function (E) { return '🥊 DPS ' + E.lastDps.toFixed(1); },
    endSub: function (E) { return '총 데미지 ' + fmt(E.score) + ' · 최고 콤보 x' + E.bestCombo + ' · 타격 ' + E.hits + '회'; }
  });

  /* ══════════════════════════════════════════════════════════════
     4) 🔨 뇌동매매 두더지 잡기
     ══════════════════════════════════════════════════════════════ */
  defineGame({
    key: 'g4', emoji: '🔨', title: '뇌동매매 두더지 잡기', card: '추격매수·물타기 블록을 망치로 쾅!', accent: '#EAC468',
    duration: 30, comboWindow: 2.2, tiers: [800, 1800],
    titles: ['두더지 신입', '뇌동매매 킬러', '구멍가게 망치왕'],
    init: function (E) {
      this.blocks = []; this.hammer = null; this.spawnT = 0.1; this.goldCnt = 0; this.spawnSeq = 0;
      this.layout(E); this.spawn(E); this.spawn(E);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) {
      var W = E.W, H = E.H, size = Math.min(W * 0.9, H * 0.68);
      this.size = size; this.cell = size / 3; this.bx = (W - size) / 2; this.by = Math.max(H * 0.15, (H - size) / 2 - 6);
    },
    spawn: function (E) {
      var occ = {}; for (var i = 0; i < this.blocks.length; i++) occ[this.blocks[i].cell] = 1;
      var free = []; for (var c = 0; c < 9; c++) if (!occ[c]) free.push(c);
      if (!free.length) return;
      var cell = pick(free); this.spawnSeq++;
      var gold = false;
      /* 황금 코인은 동시에 1개만 — 3칸이 전부 황금이 돼서 때릴 블록이 사라지는 멍때림을 막는다 */
      var goldActive = false;
      for (var g0 = 0; g0 < this.blocks.length; g0++) { var gb = this.blocks[g0]; if (gb.gold && gb.state !== 'hit' && gb.state !== 'down') { goldActive = true; break; } }
      if (this.spawnSeq > 2 && !goldActive) { if (this.goldCnt >= 6 || Math.random() < 0.12) { gold = true; this.goldCnt = 0; } else this.goldCnt++; }
      var blkLabel = gold ? pick(['익절', '황금 코인', '수익 실현']) : pick(['추격매수', '물타기', '고점매수', '뇌동매매', '공매도']);
      this.blocks.push({ cell: cell, gold: gold, label: blkLabel, t: 0, rise: 0.12, upT: rand(1.5, 2.0), state: 'rising', riseP: 0, dropT: 0 });
    },
    down: function (E, x, y) {
      var col = Math.floor((x - this.bx) / this.cell), row = Math.floor((y - this.by) / this.cell);
      var inBoard = col >= 0 && col < 3 && row >= 0 && row < 3;
      this.hammer = { x: x, y: y, t: 0, dur: 0.26, hit: false };
      if (!inBoard) { AudioFX.whoosh(); return; }
      var idx = row * 3 + col;
      for (var i = 0; i < this.blocks.length; i++) {
        var b = this.blocks[i];
        if (b.cell !== idx || b.state === 'hit' || b.state === 'down') continue;
        var cx = this.bx + col * this.cell + this.cell / 2, cy = this.by + row * this.cell + this.cell / 2;
        this.hammer.hit = true;
        b.flyDir = (x < cx) ? 1 : -1;   // 망치가 왼쪽을 치면 → 블록은 오른쪽(+x)으로 날아간다
        if (b.gold) {
          E.breakCombo(); AudioFX.buzzer(); E.flashAdd('#FF5A5F', 0.3); E.shakeAdd(8); E.hitstopFor(0.04); E.recoil(b.flyDir, 0, 2.4); vibrate([15, 30, 15]);
          E.parts.text(cx, cy - this.cell * 0.36, '익절은 넘겨!!', '#FF9A9C', 21, { life: 0.95, vy: -64, vx: b.flyDir * 30 });
          E.parts.dots(cx, cy, 12, ['#EAC468', '#FFE7B0', '#FFFFFF'], { max: 280 });
          E.parts.ring(cx, cy, '#FF5A5F', 96, 0.35, 5);
          b.state = 'hit'; b.t = 0; b.goldHit = true;
        } else {
          E.regHit(); var pts = Math.round(80 * E.mult()); E.addScore(pts);
          E.parts.text(cx, cy - this.cell * 0.36, '쾅! +' + pts, '#FFE7B0', 22, { life: 0.7, vy: -82 });
          E.parts.shards(cx, cy, 10, ['#9CA3AF', '#6B7280', '#D1D5DB', '#4B5563'], { max: 400, wMax: 12, hMax: 18, floor: E.H });
          E.parts.sparks(cx, cy, 12, ['#FFE7B0', '#FFFFFF', '#EAC468'], { max: 430 });
          E.parts.puff(cx, cy + this.cell * 0.26, 6, 'rgba(200,215,240,.34)');   // 구멍(땅)에서 먼지가 방사형으로
          for (var st = 0; st < 3; st++) { var aa = rand(0, TAU); E.parts.add({ type: 'text', x: cx + Math.cos(aa) * 10, y: cy + Math.sin(aa) * 8, vx: Math.cos(aa) * 95, vy: Math.sin(aa) * 60 - 62, life: 0.5, text: '✦', color: '#FFE7B0', size: rand(14, 20), weight: 900 }); }
          E.parts.ring(cx, cy, '#FFE7B0', 104, 0.3, 5); E.parts.flare(cx, cy, 84, '#FFE7B0', 0.2);
          E.hitstopFor(0.05); E.shakeAdd(8); E.recoil(0, 1, 3.2); AudioFX.thud(); AudioFX.crackle(); vibrate(20);
          b.state = 'hit'; b.t = 0;
        }
        /* 때린 그 순간 다음 블록이 바로 솟아난다 — 영창을 기다리며 멍때리는 구간 0ms */
        var act = 0; for (var ac = 0; ac < this.blocks.length; ac++) { var stt = this.blocks[ac].state; if (stt === 'rising' || stt === 'up') act++; }
        var maxA = E.timeLeft < 15 ? 4 : 3;
        if (act < maxA) this.spawn(E);
        return;
      }
      // 빈 칸 헛스윙 — 망치가 내려찍은 그 좌표에서 먼지가 방사형으로 피어남
      AudioFX.clack(); E.parts.puff(x, y, 4, 'rgba(200,215,240,.3)'); E.shakeAdd(1.5); E.recoil(0, 1, 1.2);
    },
    update: function (E, dt) {
      var maxAct = E.timeLeft < 15 ? 4 : 3;
      var act = 0; for (var ai = 0; ai < this.blocks.length; ai++) { var ast = this.blocks[ai].state; if (ast === 'rising' || ast === 'up') act++; }
      this.spawnT -= dt;
      if (this.spawnT <= 0 && act < maxAct) {
        this.spawn(E);
        var prog = 1 - E.timeLeft / 30;
        this.spawnT = lerp(0.28, 0.18, clamp(prog, 0, 1));
      }
      for (var i = this.blocks.length - 1; i >= 0; i--) {
        var b = this.blocks[i]; b.t += dt;
        if (b.state === 'rising') { b.riseP = Math.min(1, b.t / b.rise); if (b.t >= b.rise) { b.state = 'up'; b.t = 0; b.riseP = 1; } }
        else if (b.state === 'up') { if (b.t >= b.upT) { b.state = 'down'; b.t = 0; } }
        else if (b.state === 'down') { if (b.t >= 0.14) { this.blocks.splice(i, 1); this.spawnT = Math.min(this.spawnT, 0.04); } }
        else if (b.state === 'hit') { b.dropT += dt; if (b.t >= 0.24) this.blocks.splice(i, 1); }
      }
      if (this.hammer) { this.hammer.t += dt; if (this.hammer.t > 0.32) this.hammer = null; }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, cell = this.cell, bx = this.bx, by = this.by;
      // 보드
      rr(ctx, bx - 8, by - 8, this.size + 16, this.size + 16, 20);
      var bgr = ctx.createLinearGradient(0, by, 0, by + this.size); bgr.addColorStop(0, '#1d2848'); bgr.addColorStop(1, '#0c1326');
      ctx.fillStyle = bgr; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.34)'; ctx.lineWidth = 2; ctx.stroke();
      // 칸 타일
      for (var i = 0; i < 9; i++) {
        var cx = bx + (i % 3) * cell, cy = by + Math.floor(i / 3) * cell;
        rr(ctx, cx + 4, cy + 4, cell - 8, cell - 8, 13);
        var tg = ctx.createLinearGradient(0, cy, 0, cy + cell); tg.addColorStop(0, '#1b2646'); tg.addColorStop(1, '#121a31');
        ctx.fillStyle = tg; ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,.07)'; ctx.lineWidth = 1; ctx.stroke();
        // 구멍
        var hx = cx + cell / 2, hy = cy + cell * 0.68;
        ctx.fillStyle = '#050912'; ctx.beginPath(); ctx.ellipse(hx, hy, cell * 0.32, cell * 0.125, 0, 0, TAU); ctx.fill();
        ctx.strokeStyle = 'rgba(255,255,255,.12)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.ellipse(hx, hy, cell * 0.32, cell * 0.125, 0, 0, Math.PI); ctx.stroke();
      }
      // 블록들 (구멍 위로 솟아오름)
      for (var b = 0; b < this.blocks.length; b++) {
        var bl = this.blocks[b];
        var c = bl.cell % 3, r = Math.floor(bl.cell / 3);
        var cx2 = bx + c * cell + cell / 2, cy2 = by + r * cell + cell / 2;
        var hy2 = cy2 + cell * 0.18;
        var e = bl.state === 'rising' ? easeOutBack(bl.riseP) : (bl.state === 'down' ? 1 - easeOut(bl.t / 0.14) : 1);
        if (bl.state === 'hit') e = 1;
        var w = cell * 0.68, h = cell * 0.6;
        var topY = cy2 - cell * 0.06 - h / 2, botY = hy2 + cell * 0.06 - h / 2;
        var yPos = lerp(botY, topY, e);
        ctx.save();
        // 구멍 위 부분만 보이게 클립
        ctx.beginPath(); ctx.rect(cx2 - cell / 2 + 2, cy2 - cell / 2 + 2, cell - 4, (hy2 - (cy2 - cell / 2 + 2)) + cell * 0.02); ctx.clip();
        ctx.translate(cx2, yPos + h / 2);
        if (bl.state === 'hit') {
          var kk = bl.t / 0.24;
          if (bl.goldHit) { var fd = bl.flyDir || 1; ctx.globalAlpha = 1 - kk; ctx.translate(fd * kk * 70, -kk * 70); ctx.rotate(fd * kk * 1.3); }
          else { ctx.scale(1 + 0.22 * kk, 1 - 0.62 * kk); ctx.translate(0, kk * 14); ctx.globalAlpha = 1 - kk * 0.55; }
        }
        if (bl.gold) {
          ctx.shadowColor = 'rgba(234,196,104,.85)'; ctx.shadowBlur = 18;
          rr(ctx, -w / 2, -h / 2, w, h, 12);
          var gg = ctx.createLinearGradient(0, -h / 2, 0, h / 2); gg.addColorStop(0, '#FFF3C4'); gg.addColorStop(0.5, '#EAC468'); gg.addColorStop(1, '#A9761E');
          ctx.fillStyle = gg; ctx.fill(); ctx.shadowBlur = 0;
          ctx.strokeStyle = '#FFF3C4'; ctx.lineWidth = 2.5; ctx.stroke();
          rr(ctx, -w / 2 + 5, -h / 2 + 5, w - 10, h - 10, 9); ctx.strokeStyle = 'rgba(120,76,8,.45)'; ctx.lineWidth = 1.5; ctx.stroke();
          label(ctx, bl.label, 0, 0, fitSize(ctx, bl.label, w - 16, cell * 0.17, 900), '#5b3708', 900, 'center');
          label(ctx, '★', w / 2 - 14, -h / 2 + 14, 13, '#7a4c08', 900, 'center');
        } else {
          rr(ctx, -w / 2, -h / 2, w, h, 12);
          var sg = ctx.createLinearGradient(0, -h / 2, 0, h / 2); sg.addColorStop(0, '#9AA4B6'); sg.addColorStop(0.5, '#5E6879'); sg.addColorStop(1, '#343B48');
          ctx.fillStyle = sg; ctx.fill(); ctx.strokeStyle = '#CBD5E1'; ctx.lineWidth = 2; ctx.stroke();
          // 돌 질감
          ctx.fillStyle = 'rgba(255,255,255,.14)'; ctx.fillRect(-w / 2 + 8, -h / 2 + 7, w * 0.34, 3);
          ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.beginPath(); ctx.arc(w * 0.22, h * 0.16, 7, 0, TAU); ctx.fill();
          ctx.beginPath(); ctx.arc(-w * 0.2, h * 0.2, 4, 0, TAU); ctx.fill();
          label(ctx, bl.label, 0, 0, fitSize(ctx, bl.label, w - 14, cell * 0.17, 900), '#F8FAFC', 900, 'center', 4);
        }
        ctx.restore();
        // 구멍 앞 입술 (블록 아래를 가림)
        ctx.fillStyle = '#050912'; ctx.beginPath(); ctx.ellipse(cx2, hy2 + 1, cell * 0.32, cell * 0.125, 0, 0, Math.PI); ctx.fill();
        ctx.strokeStyle = 'rgba(255,255,255,.1)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.ellipse(cx2, hy2 + 1, cell * 0.32, cell * 0.125, 0, 0, Math.PI); ctx.stroke();
      }
      // 망치
      if (this.hammer) this.drawHammer(ctx, this.hammer);
      // 안내 / 통계
      if (E.hits === 0) guidePill(ctx, W, H, '뇌동매매 블록은 쾅! 황금 익절 코인은 넘기세요!');
    },
    drawHammer: function (ctx, h) {
      var k = h.t / h.dur, swing = easeOut(Math.min(1, k * 2.6));
      var ang = lerp(-1.15, 0.28, swing);
      var lift = (1 - swing) * 34;
      ctx.save(); ctx.translate(h.x, h.y - lift); ctx.rotate(ang);
      // 손잡이
      var hg = ctx.createLinearGradient(0, -8, 0, 8); hg.addColorStop(0, '#C98B4A'); hg.addColorStop(1, '#7A4A1E');
      rr(ctx, 10, -7, 88, 14, 6); ctx.fillStyle = hg; ctx.fill(); ctx.strokeStyle = '#5A3412'; ctx.lineWidth = 1.5; ctx.stroke();
      // 머리
      ctx.shadowColor = 'rgba(234,196,104,.7)'; ctx.shadowBlur = 14;
      rr(ctx, -48, -30, 68, 60, 13);
      var mg = ctx.createLinearGradient(0, -30, 0, 30); mg.addColorStop(0, '#FFF0BE'); mg.addColorStop(0.5, '#EAC468'); mg.addColorStop(1, '#B07D22');
      ctx.fillStyle = mg; ctx.fill(); ctx.shadowBlur = 0;
      ctx.strokeStyle = '#FFF3C4'; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = 'rgba(120,76,8,.5)'; rr(ctx, -44, -26, 8, 52, 4); ctx.fill(); rr(ctx, 12, -26, 8, 52, 4); ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,.45)'; rr(ctx, -30, -23, 34, 5, 2.5); ctx.fill();
      ctx.restore();
      if (h.hit && k < 0.32) {
        var sz = 54 * (1 - k * 2.2);
        ctx.save(); ctx.strokeStyle = 'rgba(255,231,176,' + (0.9 - k * 2.2) + ')'; ctx.lineWidth = 3; ctx.lineCap = 'round';
        for (var i = 0; i < 8; i++) {
          var a = i / 8 * TAU + 0.25, r1 = sz * 0.55, r2 = sz;
          ctx.beginPath(); ctx.moveTo(h.x + Math.cos(a) * r1, h.y + Math.sin(a) * r1); ctx.lineTo(h.x + Math.cos(a) * r2, h.y + Math.sin(a) * r2); ctx.stroke();
        }
        ctx.restore();
      }
    }
  });

  /* ══════════════════════════════════════════════════════════════
     5) 💸 청산 영수증 찢어발기기
     ══════════════════════════════════════════════════════════════ */
  var RECEIPTS = [
    { name: '강제청산', pct: '-48.2%', sub: '반대매매 · 담보 부족' },
    { name: '반대매매', pct: '-32.7%', sub: '미수금 자동 정리' },
    { name: '마진콜', pct: '-91.4%', sub: '추가 증거금 0원' },
    { name: '숏스퀴즈', pct: '-77.0%', sub: '공매도 강제 청산' },
    { name: '스탑헌팅', pct: '-25.1%', sub: '손절 라인 털림' },
    { name: '추격매수', pct: '-66.6%', sub: '고점 물림 확정' },
    { name: '몰빵레버리지', pct: '-99.9%', sub: '계좌 녹음 완료' }
  ];
  function clipPoly(poly, a, b, c) {
    var out = [], n = poly.length;
    for (var i = 0; i < n; i++) {
      var A = poly[i], B = poly[(i + 1) % n];
      var da = a * A[0] + b * A[1] + c, db = a * B[0] + b * B[1] + c;
      if (da >= 0) out.push(A);
      if ((da >= 0) !== (db >= 0)) { var t = da / (da - db); out.push([A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t]); }
    }
    return out;
  }
  function polyCentroid(p) { var x = 0, y = 0; for (var i = 0; i < p.length; i++) { x += p[i][0]; y += p[i][1]; } return [x / Math.max(1, p.length), y / Math.max(1, p.length)]; }
  function receiptPath(ctx, w, h) {
    var hw = w / 2, hh = h / 2;
    ctx.beginPath();
    ctx.moveTo(-hw + 10, -hh); ctx.quadraticCurveTo(-hw, -hh, -hw, -hh + 10);
    ctx.lineTo(-hw, hh - 14);
    var n = 12, zw = w / n;
    for (var i = 0; i < n; i++) { ctx.lineTo(-hw + (i + 0.5) * zw, hh + (i % 2 === 0 ? 6 : -2)); ctx.lineTo(-hw + (i + 1) * zw, hh - 14); }
    ctx.lineTo(hw, -hh + 10); ctx.quadraticCurveTo(hw, -hh, hw - 10, -hh); ctx.closePath();
  }
  function receiptContent(ctx, w, h, d) {
    var hh = h / 2, hw = w / 2;
    var y0 = -hh;
    label(ctx, 'MARKETLIVE · 청산영수증', 0, y0 + h * 0.06, 10.5, '#8a8577', 750, 'center');
    ctx.save(); ctx.strokeStyle = '#c9c2b2'; ctx.lineWidth = 1; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(-hw + 18, y0 + h * 0.095); ctx.lineTo(hw - 18, y0 + h * 0.095); ctx.stroke(); ctx.restore();
    label(ctx, d.name, 0, y0 + h * 0.175, fitSize(ctx, d.name, w - 40, Math.min(36, w * 0.165), 900), '#D62828', 900, 'center');
    label(ctx, d.pct, 0, y0 + h * 0.315, fitSize(ctx, d.pct, w - 50, Math.min(58, w * 0.26), 900), '#D62828', 900, 'center');
    label(ctx, d.sub, 0, y0 + h * 0.425, 13, '#4a453c', 750, 'center');
    ctx.save(); ctx.strokeStyle = '#c9c2b2'; ctx.lineWidth = 1; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(-hw + 18, y0 + h * 0.475); ctx.lineTo(hw - 18, y0 + h * 0.475); ctx.stroke(); ctx.restore();
    var rows = [['청산금액', '-12,480,000원'], ['청산수량', '2,400주'], ['남은 잔고', '0원']];
    for (var i = 0; i < rows.length; i++) {
      var ry = y0 + h * (0.535 + i * 0.07);
      label(ctx, rows[i][0], -hw + 22, ry, 12.5, '#6b6558', 700, 'left');
      label(ctx, rows[i][1], hw - 22, ry, 12.5, i === 2 ? '#D62828' : '#2f2b24', 850, 'right');
    }
    ctx.save(); ctx.strokeStyle = '#c9c2b2'; ctx.lineWidth = 1; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(-hw + 18, y0 + h * 0.755); ctx.lineTo(hw - 18, y0 + h * 0.755); ctx.stroke(); ctx.restore();
    // 바코드
    ctx.fillStyle = '#2f2b24';
    var bx = -hw + 34, by = y0 + h * 0.80, bh = h * 0.075, seed = d.name.charCodeAt(0) + d.name.charCodeAt(d.name.length - 1);
    for (var b = 0; b < 34; b++) {
      seed = (seed * 1103515245 + 12345) & 0x7fffffff;
      var bw2 = 1.5 + (seed % 3) * 1.4;
      if (b % 2 === 0) ctx.fillRect(bx, by, bw2, bh);
      bx += bw2 + 1.6;
      if (bx > hw - 34) break;
    }
    label(ctx, '본 영수증은 스트레스 해소용입니다', 0, y0 + h * 0.92, 9, '#9a9486', 650, 'center');
  }
  function drawReceiptPaper(ctx, w, h, d, full) {
    receiptPath(ctx, w, h);
    var pg = ctx.createLinearGradient(0, -h / 2, 0, h / 2);
    pg.addColorStop(0, '#FCF8EE'); pg.addColorStop(1, '#ECE4D2');
    ctx.fillStyle = pg; ctx.fill();
    ctx.strokeStyle = 'rgba(40,30,10,.28)'; ctx.lineWidth = 1.5; ctx.stroke();
    receiptContent(ctx, w, h, d);
  }

  defineGame({
    key: 'g5', emoji: '💸', title: '청산 영수증 찢어발기기', card: '강제청산 영수증을 슥— 두 동강!', accent: '#FF6B6B',
    comboWindow: 3.2, tiers: [500, 1400],
    titles: ['영수증 첫 찢기', '청산 파쇄기', '영수증 슈레더 마스터'],
    init: function (E) {
      this.rc = null; this.pieces = []; this.trail = []; this.fadeTrail = []; this.fadeT = 0;
      this.dragging = false; this.start = null; this.moved = 0; this.count = 0; this.pending = 0; this.lastName = '';
      this.layout(E); this.spawnReceipt(E, true);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) {
      this.cx = E.W / 2; this.cy = E.H * 0.465;
      this.rw = Math.min(E.W * 0.70, 300); this.rh = Math.min(E.H * 0.56, 430);
    },
    spawnReceipt: function (E, first) {
      this.layout(E);
      var r = pick(RECEIPTS);
      if (this.lastName === r.name) r = pick(RECEIPTS);
      this.lastName = r.name;
      this.rc = { x: this.cx, y: this.cy + (first ? 0 : 44), baseRot: rand(-0.055, 0.055), rot: 0, w: this.rw, h: this.rh, d: r, enter: first ? 1 : 0, t: 0, gone: false };
      this.rc.rot = this.rc.baseRot;
    },
    down: function (E, x, y) {
      this.dragging = true; this.trail = [{ x: x, y: y }]; this.start = { x: x, y: y }; this.moved = 0; this.fadeTrail = []; this.fadeT = 0;
      AudioFX.whoosh();
    },
    move: function (E, x, y) {
      if (!this.dragging) return;
      var lp = this.trail[this.trail.length - 1];
      var dd = Math.hypot(x - lp.x, y - lp.y);
      if (dd < 5) return;
      this.moved += dd;
      this.trail.push({ x: x, y: y }); if (this.trail.length > 36) this.trail.shift();
      if (this.rc && !this.rc.gone) {
        var dx = x - this.start.x, dy = y - this.start.y, len = Math.hypot(dx, dy);
        if (len > this.rw * 0.48 || this.moved > this.rw * 0.62) { this.tear(E, dx, dy); this.dragging = false; }
      }
    },
    up: function (E, x, y) {
      if (this.dragging) { this.fadeTrail = this.trail.slice(); this.fadeT = 0.18; }
      this.dragging = false; this.start = null; this.trail = [];
    },
    tear: function (E, dx, dy) {
      var rc = this.rc; if (!rc || rc.gone) return;
      rc.gone = true;
      var len = Math.hypot(dx, dy) || 1, ux = dx / len, uy = dy / len;
      // 영수증 로컬 좌표로 회전
      var cr = Math.cos(-rc.rot), sr = Math.sin(-rc.rot);
      var ldx = ux * cr - uy * sr, ldy = ux * sr + uy * cr;
      var nx = -ldy, ny = ldx;
      var rect = [[-rc.w / 2, -rc.h / 2], [rc.w / 2, -rc.h / 2], [rc.w / 2, rc.h / 2], [-rc.w / 2, rc.h / 2]];
      var pA = clipPoly(rect, nx, ny, 0), pB = clipPoly(rect, -nx, -ny, 0);
      var nWx = -uy, nWy = ux;
      var cosR = Math.cos(rc.rot), sinR = Math.sin(rc.rot);
      var polys = [pA, pB];
      for (var i = 0; i < 2; i++) {
        var poly = polys[i]; if (poly.length < 3) continue;
        var cen = polyCentroid(poly);
        var cwx = cen[0] * cosR - cen[1] * sinR, cwy = cen[0] * sinR + cen[1] * cosR;
        var side = (cwx * nWx + cwy * nWy) >= 0 ? 1 : -1;
        var sp = rand(150, 230);
        this.pieces.push({
          poly: poly, x: rc.x, y: rc.y, ox: 0, oy: 0,
          vx: nWx * side * sp + ux * 70 + rand(-20, 20), vy: nWy * side * sp + uy * 50 + rand(20, 80),
          rot: rc.rot, vr: side * rand(2.4, 4.6), age: 0, life: 0.82, w: rc.w, h: rc.h, d: rc.d,
          cutN: [nx * side, ny * side], cutSide: side
        });
      }
      this.lastTear = { dx: dx, dy: dy, ux: ux, uy: uy };
      E.regHit();
      var m = E.mult(); var pts = Math.round(120 * m); E.addScore(pts); this.count++;
      E.parts.text(rc.x, rc.y - rc.h * 0.24, pick(['찢! +', '파사삭! +', '찰칵! +']) + pts, '#FFE7B0', 28, { life: 0.95, vy: -78 });
      if (E.combo >= 2) E.parts.text(rc.x, rc.y + 12, '연속 파쇄 x' + E.combo, '#FF9A9C', 24, { life: 0.85, vy: -56 });
      E.parts.ring(rc.x, rc.y, '#FFE7B0', 180, 0.42, 6);
      E.parts.sparks(rc.x, rc.y, 12, ['#FFFFFF', '#FFE7B0', '#FF9A9C'], { max: 460 });
      E.parts.confetti(rc.x, rc.y, 10, ['#F8F3E6', '#FFE7B0', '#FF9A9C'], { max: 380 });
      E.hitstopFor(0.05); E.shakeAdd(7); E.flashAdd('#FFFFFF', 0.13); E.recoil(ux, uy, 3.6); vibrate([12, 25, 18]);
      AudioFX.tear(); AudioFX.fire(0.08);
      this.pending = 0;
      /* 찢어진 그 순간 아래 대기 영수증이 즉시 올라온다(0.14s 슥— 올라오는 연출) — 찢은 조각은 옆/아래로 계속 낙하 */
      this.spawnReceipt(E, false);
    },
    update: function (E, dt) {
      if (this.rc && !this.rc.gone) {
        this.rc.t += dt; this.rc.enter = Math.min(1, this.rc.enter + dt / 0.14);
        this.rc.y = lerp(this.cy + 44, this.cy, easeOut(this.rc.enter));
        this.rc.rot = this.rc.baseRot + Math.sin(this.rc.t * 1.8) * 0.012;
      } else if (this.rc && this.rc.gone) {
        this.pending -= dt;
        if (this.pending <= 0) this.spawnReceipt(E, false);
      }
      if (this.fadeT > 0) this.fadeT = Math.max(0, this.fadeT - dt);
      for (var i = this.pieces.length - 1; i >= 0; i--) {
        var p = this.pieces[i]; p.age += dt;
        p.ox += p.vx * dt; p.oy += p.vy * dt; p.vy += 430 * dt; p.vx *= Math.max(0, 1 - 1.1 * dt); p.rot += p.vr * dt;
        if (p.age < 0.5 && Math.random() < 0.85) {
          var e1 = p.poly[randi(0, p.poly.length - 1)], e2 = p.poly[randi(0, p.poly.length - 1)], tt = Math.random();
          var lx = lerp(e1[0], e2[0], tt), ly = lerp(e1[1], e2[1], tt);
          var cs = Math.cos(p.rot), sn = Math.sin(p.rot);
          var cn = p.cutN || [0, 1];
          var wnx = cn[0] * cs - cn[1] * sn, wny = cn[0] * sn + cn[1] * cs;   // 조각이 밀려나는 바깥 방향
          var ks = rand(40, 150);
          E.parts.add({ type: 'dot', x: p.x + p.ox + lx * cs - ly * sn, y: p.y + p.oy + lx * sn + ly * cs, vx: wnx * ks + rand(-30, 30), vy: wny * ks + rand(-70, -10), g: -80, drag: 1.2, life: rand(0.25, 0.5), size: rand(2, 4.6), color: pick(['#FFD166', '#FF8A5B', '#FF5A5F', '#FFE7B0']) });
        }
        if (p.age >= p.life) this.pieces.splice(i, 1);
      }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H;
      // 붉은 압박 글로우
      glowDot(ctx, W / 2, H * 0.46, W * 0.62, '#FF5A5F', 0.14);
      if (this.rc && !this.rc.gone) {
        var rc = this.rc;
        ctx.save(); ctx.translate(rc.x, rc.y); ctx.rotate(rc.rot); ctx.globalAlpha = rc.enter;
        ctx.shadowColor = 'rgba(0,0,0,.6)'; ctx.shadowBlur = 28; ctx.shadowOffsetY = 14;
        drawReceiptPaper(ctx, rc.w, rc.h, rc.d, true);
        ctx.restore();
      }
      // 조각들
      for (var i = 0; i < this.pieces.length; i++) {
        var p = this.pieces[i];
        var fade = clamp((p.life - p.age) / 0.34, 0, 1);
        ctx.save(); ctx.globalAlpha = fade;
        ctx.translate(p.x + p.ox, p.y + p.oy); ctx.rotate(p.rot);
        ctx.beginPath(); ctx.moveTo(p.poly[0][0], p.poly[0][1]);
        for (var v = 1; v < p.poly.length; v++) ctx.lineTo(p.poly[v][0], p.poly[v][1]);
        ctx.closePath();
        ctx.save(); ctx.clip();
        var pg = ctx.createLinearGradient(0, -p.h / 2, 0, p.h / 2); pg.addColorStop(0, '#FCF8EE'); pg.addColorStop(1, '#ECE4D2');
        ctx.fillStyle = pg; ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
        receiptContent(ctx, p.w, p.h, p.d);
        // 탄 자국 — 찢긴 모서리(절단면) 쪽에서부터 타들어간 자국 (cutN = 조각이 밀려난 바깥 법선)
        if (p.cutN) {
          var na = Math.atan2(p.cutN[1], p.cutN[0]);
          ctx.save(); ctx.rotate(na);
          var cg = ctx.createLinearGradient(0, 0, 48, 0);
          cg.addColorStop(0, 'rgba(30,8,0,.62)'); cg.addColorStop(1, 'rgba(30,8,0,0)');
          ctx.fillStyle = cg; ctx.fillRect(0, -p.h * 1.2, 48, p.h * 2.4);
          ctx.restore();
        }
        ctx.restore();
        ctx.strokeStyle = 'rgba(255,250,235,.85)'; ctx.lineWidth = 2; ctx.stroke();
        ctx.restore();
      }
      // 찢는 궤적
      this.drawTrail(ctx, this.trail, 1, '#FFE7B0');
      if (this.fadeT > 0) this.drawTrail(ctx, this.fadeTrail, this.fadeT / 0.18, '#FFE7B0');
      // 오늘 청산 건수
      ctx.save();
      rr(ctx, W - 132, 12, 122, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.7)'; ctx.fill(); ctx.strokeStyle = 'rgba(255,90,95,.4)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '오늘 청산 ' + this.count + '건', W - 71, 26.5, 12, '#FFB3B5', 850, 'center');
      ctx.restore();
      if (E.hits === 0) guidePill(ctx, W, H, '👆 영수증을 손가락으로 슥— 그어 두 동강 내세요!');
    },
    drawTrail: function (ctx, pts, alpha, color) {
      if (!pts || pts.length < 2) return;
      ctx.save(); ctx.globalAlpha = alpha; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      ctx.shadowColor = color; ctx.shadowBlur = 16;
      ctx.strokeStyle = color; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y);
      for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
      ctx.stroke();
      ctx.shadowBlur = 0; ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 2.2; ctx.stroke();
      ctx.restore();
    }
  });
  function guidePillTop(ctx, W, text) {
    var size = fitSize(ctx, text, W - 76, 12.5, 750);
    setFont(ctx, size, 750);
    var tw = ctx.measureText(text).width;
    var pw = tw + 28, ph = 30, px = (W - pw) / 2, py = 50;
    ctx.save();
    rr(ctx, px, py, pw, ph, 15); ctx.fillStyle = 'rgba(7,12,24,.8)'; ctx.fill();
    ctx.strokeStyle = 'rgba(234,196,104,.32)'; ctx.lineWidth = 1; ctx.stroke();
    label(ctx, text, W / 2, py + ph / 2 + 0.5, size, '#e9dfc4', 750, 'center');
    ctx.restore();
  }

  /* ══════════════════════════════════════════════════════════════
     6) 🧱 하한가 유리창 깨기 — 겹겹이 다층 강화유리 · 끊김 0ms 무한 연속 파괴
     ══════════════════════════════════════════════════════════════ */
  var G6_LAYERS = [
    { label: '-30% 하한가', tint: ['rgba(143,211,255,.34)', 'rgba(77,155,255,.20)', 'rgba(10,30,70,.58)'], glow: '#8FD3FF' },
    { label: '-27% 강화유리', tint: ['rgba(120,190,255,.32)', 'rgba(64,140,240,.22)', 'rgba(8,24,64,.62)'], glow: '#6FC0FF' },
    { label: '-22% 방탄유리', tint: ['rgba(150,200,255,.30)', 'rgba(84,150,235,.22)', 'rgba(12,28,72,.66)'], glow: '#9AD4FF' },
    { label: '-18% 초강화', tint: ['rgba(130,205,255,.30)', 'rgba(72,148,238,.22)', 'rgba(10,26,68,.66)'], glow: '#7FC8FF' },
    { label: '-12% 이중유리', tint: ['rgba(160,213,255,.30)', 'rgba(90,162,245,.22)', 'rgba(12,32,78,.68)'], glow: '#A6DAFF' }
  ];
  defineGame({
    key: 'g6', emoji: '🧱', title: '하한가 유리창 깨기', card: '-30% 하한가 강화유리 겹겹이 와장창!', accent: '#8FD3FF',
    comboWindow: 2.8, tiers: [500, 1400],
    titles: ['유리 두드림', '하한가 브레이커', '와장창 장인'],
    init: function (E) {
      this.maxHits = 5; this.hitsOn = 0; this.broken = false; this.shatterT = 0; this.bat = null;
      this.destroyed = 0; this.breakStreak = 0; this.breakT = 0; this.frontEnter = 1;
      this.jagTop = [0.03, 0.055, 0.022, 0.05, 0.068, 0.028, 0.052, 0.03, 0.06, 0.034];
      this.jagBot = [0.04, 0.024, 0.06, 0.03, 0.05, 0.026, 0.066, 0.03, 0.048, 0.028];
      this.layout(E);
      this.stack = [];
      for (var i = 3; i >= 0; i--) this.stack.push(this.makePane(i));   // 0 = 맨 앞 유리, 1~3 = 뒤 유리 겹
      this.pane = this.stack[0];
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) {
      var W = E.W, H = E.H;
      this.pw = W * 0.82; this.ph = Math.min(H * 0.54, 430); this.px = (W - this.pw) / 2; this.py = H * 0.165;
    },
    makePane: function (idx) {
      var n = G6_LAYERS.length;
      var spec = G6_LAYERS[((idx % n) + n) % n];
      return { label: spec.label, spec: spec, cracks: [], stage: 0, enter: 0, seed: (idx * 37) % 100 / 100 };
    },
    /* 겹이 깨질수록 다음 겹은 조금 더 빨리 깨진다: 5 → 4 → 3 → 2 → 2 … (연속 탭의 손맛 가속) */
    needFor: function (destroyed) { return destroyed === 0 ? 5 : Math.max(2, 5 - destroyed); },
    makeCrack: function (lx, ly, stage) {
      var arms = [], n = 6 + Math.min(4, stage);
      for (var i = 0; i < n; i++) {
        var an = i / n * TAU + rand(-0.25, 0.25), len = rand(36, 70) + stage * 8, pts = [[lx, ly]], px = lx, py = ly;
        for (var s = 0; s < 4; s++) {
          an += rand(-0.35, 0.35); var seg = len / 4 * rand(0.7, 1.3);
          px += Math.cos(an) * seg; py += Math.sin(an) * seg; pts.push([px, py]);
          if (s < 2 && Math.random() < 0.4) {
            var ban = an + rand(-0.9, 0.9), blen = seg * rand(0.5, 1.1);
            pts.push([px + Math.cos(ban) * blen, py + Math.sin(ban) * blen]); pts.push([px, py]);
          }
        }
        arms.push(pts);
      }
      var rings = [];
      for (var r = 0; r < 2; r++) {
        var ring = [], rn = 10, rad = (r === 0 ? rand(20, 30) : rand(44, 62)) + stage * 3;
        for (var k = 0; k < rn; k++) { var a = k / rn * TAU; var rr3 = rad * rand(0.82, 1.18); ring.push([lx + Math.cos(a) * rr3, ly + Math.sin(a) * rr3]); }
        rings.push(ring);
      }
      return { x: lx, y: ly, arms: arms, rings: rings };
    },
    down: function (E, x, y) {
      if (!this.pane) return;   // 깨짐 연출 중에도 새 앞 유리는 이미 열려 있다 (0ms 입력)
      var inPane = x >= this.px - 6 && x <= this.px + this.pw + 6 && y >= this.py - 6 && y <= this.py + this.ph + 6;
      this.bat = { x: x, y: y, t: 0, hit: inPane };
      if (!inPane) { AudioFX.whoosh(); return; }
      var lx = x - this.px, ly = y - this.py;
      this.hitsOn++; this.pane.stage = this.hitsOn;
      this.pane.cracks.push(this.makeCrack(lx, ly, this.hitsOn));
      if (this.hitsOn >= this.maxHits) { this.shatter(E, x, y); return; }
      E.regHit(); var m = E.mult(); var pts = Math.round(12 * m); E.addScore(pts);
      E.hitstopFor(0.03); E.shakeAdd(5); vibrate(12);
      AudioFX.crackle(); AudioFX.tinkle();
      // 타격점에서 방사형으로 튀는 불꽃·유리 칩 + 충격 링
      E.parts.sparks(x, y, 8, ['#FFFFFF', '#BFE7FF', '#8FD3FF'], { max: 340 });
      E.parts.shards(x, y, 2, ['#CFEFFF', '#8FD3FF'], { max: 240, floor: E.H, wMax: 8, hMax: 14 });
      E.parts.flare(x, y, 54, '#BFE7FF', 0.18);
      E.parts.ring(x, y, '#BFE7FF', 74, 0.26, 3);
      E.parts.text(x, y - 28, pick(['쫙!', '금 갔어!', '파직!']) + ' ' + this.hitsOn + '/' + this.maxHits, '#D7F0FF', 19, { life: 0.6, vy: -82 });
    },
    shatter: function (E, x, y) {
      var layerNo = this.destroyed + 1;
      this.destroyed = layerNo;
      this.breakStreak = this.breakT > 0 ? this.breakStreak + 1 : 1;
      this.breakT = 0.95;
      E.regHit(); var m = E.mult(); var bonus = Math.round(300 * m); E.addScore(bonus);
      E.hitstopFor(0.09); E.shakeAdd(18); E.flashAdd('#BFE7FF', 0.4); E.recoil(0, 1, 3.6); vibrate([25, 40, 60]);
      AudioFX.shatter(); AudioFX.boom();
      E.parts.text(E.W / 2, this.py + this.ph * 0.42, '💥 와장창!! +' + bonus, '#EAF6FF', 34, { life: 1.15, vy: -44 });
      E.parts.text(E.W / 2, this.py + this.ph * 0.56, layerNo + '겹 파괴!' + (this.breakStreak >= 2 ? ' 연속 x' + this.breakStreak + ' 🔥' : ''), '#FFE7B0', 22, { life: 1.0, vy: -38 });
      for (var i = 0; i < 66; i++) {
        var sx = rand(this.px + 10, this.px + this.pw - 10), sy = rand(this.py + 10, this.py + this.ph - 10);
        var dist0 = Math.hypot(sx - x, sy - y);
        var ang = Math.atan2(sy - y, sx - x) + rand(-0.6, 0.6), sp = rand(120, 560) * (1.15 - Math.min(1, dist0 / (this.pw + this.ph)) * 0.45);
        var w = rand(7, 20), h = rand(10, 32);
        E.parts.add({
          type: 'shard', x: sx, y: sy, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp - rand(30, 180), g: 1500,
          life: rand(0.8, 1.5), verts: [[-w / 2, -h / 2], [w * 0.45, -h * 0.3], [w * 0.3, h / 2], [-w * 0.4, h * 0.35]],
          color: pick(['#CFEFFF', '#8FD3FF', '#5AB0FF', '#FFFFFF', '#4D9BFF']), rot: rand(0, TAU), vr: rand(-11, 11), floor: E.H, bounce: 0.3
        });
      }
      E.parts.sparks(x, y, 26, ['#FFFFFF', '#BFE7FF', '#8FD3FF'], { max: 620 });
      E.parts.ring(E.W / 2, this.py + this.ph / 2, '#BFE7FF', 270, 0.5, 8);
      E.parts.flare(E.W / 2, this.py + this.ph / 2, 220, '#BFE7FF', 0.35);
      E.parts.confetti(x, y, 16, ['#CFEFFF', '#8FD3FF', '#FFFFFF', '#EAC468'], { max: 560 });
      /* ★ 0ms 전면 전환 — 뒤 유리 겹이 즉시 새 앞 유리로 승격, 맨 뒤에 새 겹 보충.
         입력은 단 1ms도 막지 않는다: 깨지는 도중의 다음 탭은 곧바로 새 앞 유리에 균열을 낸다. */
      this.stack.shift();
      this.stack.push(this.makePane(this.destroyed + 3));
      this.pane = this.stack[0];
      this.hitsOn = 0; this.pane.stage = 0; this.pane.cracks = [];
      this.maxHits = this.needFor(this.destroyed);
      this.frontEnter = 0;                 // 0.17s 스프링 줌인(시각 전환) — 입력과 무관
      this.broken = true; this.shatterT = 0.18;   // 깨짐 잔상 연출 플래그(입력 차단 아님)
    },
    update: function (E, dt, rdt) {
      var rt = rdt || dt;
      if (this.frontEnter < 1) this.frontEnter = Math.min(1, this.frontEnter + rt / 0.17);
      if (this.pane && this.pane.enter < 1) this.pane.enter = Math.min(1, this.pane.enter + rt / 0.14);
      if (this.broken) { this.shatterT -= rt; if (this.shatterT <= 0) { this.broken = false; this.shatterT = 0; } }
      if (this.breakT > 0) { this.breakT -= rt; if (this.breakT <= 0) { this.breakT = 0; this.breakStreak = 0; } }
      if (this.bat) { this.bat.t += dt; if (this.bat.t > 0.24) this.bat = null; }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, x = this.px, y = this.py, w = this.pw, h = this.ph;
      // 강철 프레임
      rr(ctx, x - 12, y - 12, w + 24, h + 24, 16);
      var fg = ctx.createLinearGradient(0, y - 12, 0, y + h + 12); fg.addColorStop(0, '#3b4a76'); fg.addColorStop(1, '#141b33');
      ctx.fillStyle = fg; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.4)'; ctx.lineWidth = 2; ctx.stroke();
      var bolts = [[x - 2, y - 2], [x + w + 2, y - 2], [x - 2, y + h + 2], [x + w + 2, y + h + 2]];
      for (var b = 0; b < 4; b++) { ctx.fillStyle = '#8b98bd'; ctx.beginPath(); ctx.arc(bolts[b][0], bolts[b][1], 5, 0, TAU); ctx.fill(); ctx.fillStyle = '#1a2238'; ctx.beginPath(); ctx.arc(bolts[b][0], bolts[b][1], 2, 0, TAU); ctx.fill(); }
      if (this.stack) {
        // 뒤 유리 겹들 — 먼 겹(3) → 가까운 겹(1) 순으로 입체감 있게 먼저 그린다
        for (var li = this.stack.length - 1; li >= 1; li--) this.drawPane(E, ctx, this.stack[li], li, true);
        // 현재 앞 유리 — 승격 직후 0.17s 스프링 줌인으로 뒤에서 앞으로 미끄러져 온다
        var fe = easeOutBack(this.frontEnter);
        var cx = x + w / 2, cy = y + h / 2;
        ctx.save();
        ctx.translate(cx, cy + (1 - fe) * 22); ctx.scale(lerp(0.84, 1, fe), lerp(0.84, 1, fe)); ctx.translate(-cx, -cy);
        this.drawPane(E, ctx, this.stack[0], 0, false);
        ctx.restore();
        // 앞 유리가 깨진 직후 0.18s 잔상(뾰족한 파편 테두리) — 동시에 새 앞 유리는 이미 그려지고 입력 가능
        if (this.broken) {
          var bk = clamp(this.shatterT / 0.18, 0, 1);
          ctx.save(); ctx.globalAlpha = bk * 0.9;
          rr(ctx, x, y, w, h, 8); ctx.fillStyle = 'rgba(6,11,26,.42)'; ctx.fill(); ctx.clip();
          ctx.fillStyle = 'rgba(143,211,255,.5)';
          for (var i = 0; i < 10; i++) {
            var sx = x + i * w / 10, sw = w / 10;
            ctx.beginPath(); ctx.moveTo(sx, y); ctx.lineTo(sx + sw, y); ctx.lineTo(sx + sw * 0.5, y + this.jagTop[i] * h); ctx.closePath(); ctx.fill();
            ctx.beginPath(); ctx.moveTo(sx, y + h); ctx.lineTo(sx + sw, y + h); ctx.lineTo(sx + sw * 0.5, y + h - this.jagBot[i] * h); ctx.closePath(); ctx.fill();
          }
          ctx.restore();
        }
      }
      if (this.bat) this.drawBat(ctx, this.bat);
      // HUD — 현재 겹 + 누적 파괴 겹 수
      ctx.save();
      rr(ctx, 10, 12, 128, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.74)'; ctx.fill();
      ctx.strokeStyle = 'rgba(143,211,255,.45)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '🧱 ' + (this.destroyed + 1) + '겹째 유리', 74, 26.5, 12, '#D7F0FF', 850, 'center');
      rr(ctx, W - 144, 12, 134, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.74)'; ctx.fill();
      ctx.strokeStyle = 'rgba(234,196,104,.45)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '💥 누적 ' + this.destroyed + '겹 파괴', W - 77, 26.5, 12, '#FFE7B0', 850, 'center');
      ctx.restore();
      if (E.hits === 0) guidePill(ctx, W, H, '🧱 겹겹이 쌓인 유리창을 연타로 와장창— 끊김 없이 계속!');
    },
    drawPane: function (E, ctx, pane, depth, isBack) {
      var x = this.px, y = this.py, w = this.pw, h = this.ph, spec = pane.spec;
      ctx.save();
      if (isBack) {
        var bx = x + w / 2, by = y + h / 2;
        var sc = 1 - depth * 0.055;
        ctx.globalAlpha = clamp(0.92 - depth * 0.19, 0.26, 0.92);
        ctx.translate(bx, by + depth * 9); ctx.scale(sc, sc); ctx.translate(-bx, -by);
      } else {
        ctx.globalAlpha = clamp(pane.enter * 1.4, 0, 1);
      }
      rr(ctx, x, y, w, h, 8);
      var gg = ctx.createLinearGradient(x, y, x + w, y + h);
      gg.addColorStop(0, spec.tint[0]); gg.addColorStop(0.5, spec.tint[1]); gg.addColorStop(1, spec.tint[2]);
      ctx.fillStyle = gg; ctx.fill();
      if (isBack) { ctx.fillStyle = 'rgba(4,10,26,' + (0.16 + depth * 0.09) + ')'; ctx.fill(); }
      ctx.save(); rr(ctx, x, y, w, h, 8); ctx.clip();
      // 뒤에 비치는 폭락 차트
      ctx.strokeStyle = 'rgba(191,231,255,' + (isBack ? 0.2 : 0.26) + ')'; ctx.lineWidth = 3; ctx.lineJoin = 'round';
      ctx.beginPath();
      ctx.moveTo(x + w * 0.05, y + h * (0.3 + depth * 0.02));
      ctx.lineTo(x + w * 0.24, y + h * 0.26);
      ctx.lineTo(x + w * 0.4, y + h * 0.5);
      ctx.lineTo(x + w * 0.58, y + h * 0.44);
      ctx.lineTo(x + w * 0.78, y + h * 0.72);
      ctx.lineTo(x + w * 0.95, y + h * 0.86);
      ctx.stroke();
      // 반사광
      ctx.fillStyle = 'rgba(255,255,255,' + (isBack ? 0.07 : 0.1) + ')';
      ctx.beginPath(); ctx.moveTo(x + w * 0.1, y); ctx.lineTo(x + w * 0.3, y); ctx.lineTo(x + w * 0.02, y + h * 0.72); ctx.lineTo(x + w * 0.02, y + h * 0.35); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(x + w * 0.68, y); ctx.lineTo(x + w * 0.77, y); ctx.lineTo(x + w * 0.32, y + h); ctx.lineTo(x + w * 0.22, y + h); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,.34)'; ctx.lineWidth = 6; rr(ctx, x + 3, y + 3, w - 6, h - 6, 6); ctx.stroke();
      // 문구
      var ls = fitSize(ctx, pane.label, w * 0.8, Math.min(isBack ? 30 : 46, w * (isBack ? 0.1 : 0.14)), 900);
      if (!isBack) {
        label(ctx, pane.label, x + w / 2, y + h * 0.42, ls, '#FF8A8D', 900, 'center', 7, 'rgba(10,10,20,.78)');
        label(ctx, '강화유리 · ' + Math.max(0, this.maxHits - this.hitsOn) + '타 남음', x + w / 2, y + h * 0.42 + h * 0.14, 14, '#D7F0FF', 750, 'center', 4);
      } else {
        // 뒤 유리 겹은 아래쪽에 층별로 다른 높이로 살짝 보이게 — 앞 유리 문구와 겹치지 않는다
        var byy = y + h * (0.66 + (depth - 1) * 0.085);
        var tw = fitSize(ctx, '💠 ' + (depth + 1) + '겹 뒤 · ' + pane.label, w * 0.72, Math.min(17, w * 0.052), 850);
        setFont(ctx, tw, 850);
        var twd = ctx.measureText('💠 ' + (depth + 1) + '겹 뒤 · ' + pane.label).width;
        rr(ctx, x + w / 2 - twd / 2 - 12, byy - 13, twd + 24, 26, 13); ctx.fillStyle = 'rgba(6,12,28,.5)'; ctx.fill();
        ctx.strokeStyle = hexA(spec.glow, 0.55); ctx.lineWidth = 1; ctx.stroke();
        label(ctx, '💠 ' + (depth + 1) + '겹 뒤 · ' + pane.label, x + w / 2, byy + 0.5, tw, spec.glow, 850, 'center');
      }
      if (!isBack) {
        // 균열
        for (var c = 0; c < pane.cracks.length; c++) {
          var cr = pane.cracks[c];
          ctx.save(); ctx.translate(x, y);
          ctx.strokeStyle = 'rgba(240,250,255,.9)'; ctx.shadowColor = 'rgba(180,225,255,.95)'; ctx.shadowBlur = 6; ctx.lineWidth = 1.7; ctx.lineJoin = 'round';
          for (var a = 0; a < cr.arms.length; a++) {
            var arm = cr.arms[a]; ctx.beginPath(); ctx.moveTo(arm[0][0], arm[0][1]);
            for (var s = 1; s < arm.length; s++) ctx.lineTo(arm[s][0], arm[s][1]);
            ctx.stroke();
          }
          ctx.lineWidth = 1.2; ctx.strokeStyle = 'rgba(220,242,255,.7)';
          for (var r = 0; r < cr.rings.length; r++) {
            var ring = cr.rings[r]; ctx.beginPath(); ctx.moveTo(ring[0][0], ring[0][1]);
            for (var k = 1; k < ring.length; k++) ctx.lineTo(ring[k][0], ring[k][1]);
            ctx.closePath(); ctx.stroke();
          }
          ctx.restore();
        }
      }
      ctx.restore();
      ctx.strokeStyle = isBack ? hexA(spec.glow, 0.6) : 'rgba(210,240,255,.7)'; ctx.lineWidth = isBack ? 1.8 : 2.5; rr(ctx, x, y, w, h, 8); ctx.stroke();
      ctx.restore();
    },
    drawBat: function (ctx, b) {
      var k = b.t / 0.24, sw = easeOut(Math.min(1, k * 3));
      var ang = lerp(-1.25, 0.32, sw), lift = (1 - sw) * 36;
      ctx.save(); ctx.translate(b.x, b.y - lift); ctx.rotate(ang);
      // 배트(타격점이 배럴 끝)
      ctx.beginPath();
      ctx.moveTo(-78, -16); ctx.quadraticCurveTo(-82, 0, -78, 16); ctx.lineTo(-14, 12); ctx.quadraticCurveTo(6, 10, 8, 5.5);
      ctx.lineTo(52, 5.5); ctx.lineTo(52, -5.5); ctx.lineTo(8, -5.5); ctx.quadraticCurveTo(6, -10, -14, -12); ctx.closePath();
      var bg = ctx.createLinearGradient(0, -16, 0, 16); bg.addColorStop(0, '#F0D59B'); bg.addColorStop(0.5, '#C9995A'); bg.addColorStop(1, '#8A5D2A');
      ctx.fillStyle = bg; ctx.fill(); ctx.strokeStyle = '#5A3A16'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.fillStyle = 'rgba(255,255,255,.35)'; rr(ctx, -64, -9, 40, 4, 2); ctx.fill();
      rr(ctx, 22, -6, 30, 12, 4); ctx.fillStyle = '#3f2c1c'; ctx.fill();
      ctx.beginPath(); ctx.arc(54, 0, 7, 0, TAU); ctx.fillStyle = '#2e1f12'; ctx.fill();
      ctx.restore();
      if (b.hit && k < 0.34) {
        ctx.save(); ctx.strokeStyle = 'rgba(220,244,255,' + (0.95 - k * 2.4) + ')'; ctx.lineWidth = 3.5; ctx.lineCap = 'round';
        for (var i = 0; i < 8; i++) {
          var a = i / 8 * TAU + 0.3, r1 = 26 + k * 26, r2 = r1 + 22;
          ctx.beginPath(); ctx.moveTo(b.x + Math.cos(a) * r1, b.y + Math.sin(a) * r1); ctx.lineTo(b.x + Math.cos(a) * r2, b.y + Math.sin(a) * r2); ctx.stroke();
        }
        ctx.restore();
      }
    }
  });

  /* ══════════════════════════════════════════════════════════════
     7) 🫧 뽁뽁이 무한 터뜨리기
     ══════════════════════════════════════════════════════════════ */
  defineGame({
    key: 'g7', emoji: '🫧', title: '뽁뽁이 무한 터뜨리기', card: '뽁! 뽁! 무한 버블랩 + 황금 상한가', accent: '#5AB0FF',
    comboWindow: 0.95, tiers: [400, 1200],
    titles: ['뽁뽁이 입문', '버블팝 달인', '무한 뽁뽁이 신'],
    init: function (E) {
      this.cols = 5; this.rows = 6; this.pans = 0; this.left = 0; this.newT = 0; this.boardEnter = 1;
      this.layout(E); this.newBoard(E, true);
    },
    resize: function (E) { this.layout(E); this.relayout(); },
    layout: function (E) {
      var W = E.W, H = E.H;
      this.bw = Math.min(W * 0.92, 420); this.bh = Math.min(H * 0.72, this.bw * 1.24);
      this.bx = (W - this.bw) / 2; this.by = Math.max(58, (H - this.bh) / 2 + 8);
      this.cw = this.bw / this.cols; this.ch = this.bh / this.rows;
      this.br = Math.min(this.cw, this.ch) * 0.405;
    },
    relayout: function () {
      if (!this.bubbles) return;
      for (var i = 0; i < this.bubbles.length; i++) {
        var b = this.bubbles[i]; b.x = this.bx + (b.c + 0.5) * this.cw; b.y = this.by + (b.r + 0.5) * this.ch;
      }
    },
    newBoard: function (E, first) {
      this.layout(E);
      this.bubbles = [];
      var total = this.cols * this.rows, idx = [];
      for (var i = 0; i < total; i++) idx.push(i);
      shuffle(idx);
      var goldSet = {};
      for (var g = 0; g < 3; g++) goldSet[idx[g]] = true;
      for (var r = 0; r < this.rows; r++) {
        for (var c = 0; c < this.cols; c++) {
          var ii = r * this.cols + c;
          this.bubbles.push({ r: r, c: c, x: this.bx + (c + 0.5) * this.cw, y: this.by + (r + 0.5) * this.ch, popped: false, gold: !!goldSet[ii], popT: 0, rip: 0, ripX: 0, ripY: 0 });
        }
      }
      this.left = total; this.boardEnter = first ? 1 : 0;
    },
    down: function (E, x, y) { this.popAt(E, x, y); },
    move: function (E, x, y) { this.popAt(E, x, y); },
    popAt: function (E, x, y) {
      /* 한 판을 다 터뜨린 직후: 새 판 대기(newT 0.09s) 중에 손가락이 먼저 닿으면
         그 자리에서 새 판을 즉시 깔고 바로 터뜨린다 → 입력 끊김 0ms! */
      if (this.newT > 0) { this.newT = 0; this.newBoard(E, false); }
      for (var i = 0; i < this.bubbles.length; i++) {
        var b = this.bubbles[i]; if (b.popped) continue;
        if (Math.hypot(x - b.x, y - b.y) <= this.br * 1.04) this.popBubble(E, b);
      }
    },
    popBubble: function (E, b) {
      b.popped = true; b.popT = 0; this.left--;
      var m = E.mult(); E.regHit();
      if (b.gold) {
        var pts = Math.round(300 * m); E.addScore(pts);
        E.parts.text(b.x, b.y - 18, '황금 상한가! +' + pts, '#FFE7B0', 25, { life: 1.05, vy: -76 });
        E.parts.confetti(b.x, b.y, 26, ['#FFE7B0', '#EAC468', '#FF9A9C', '#FFFFFF', '#8FD3FF'], { max: 540 });
        E.parts.sparks(b.x, b.y, 22, ['#FFE7B0', '#FFFFFF', '#EAC468'], { max: 540 });
        E.parts.ring(b.x, b.y, '#FFE7B0', 112, 0.42, 6); E.parts.flare(b.x, b.y, 92, '#EAC468', 0.3);
        E.flashAdd('#EAC468', 0.24); E.shakeAdd(8); E.hitstopFor(0.05); vibrate([18, 30, 50]);
        AudioFX.fanfare(); AudioFX.pop(0.7);
      } else {
        var pts2 = Math.round(10 * m); E.addScore(pts2);
        AudioFX.pop(rand(0.82, 1.35) * (1 - b.r * 0.03));
        E.parts.ring(b.x, b.y, '#BFE7FF', this.br * 1.75, 0.24, 3.5);
        E.parts.dots(b.x, b.y, 3, ['#BFE7FF', '#FFFFFF', '#8FD3FF'], { max: 130, size: 1.5, life: 0.22 });
        vibrate(7);
      }
      // 주변 뽁뽁이 미세 잔물결 반동 — 터진 지점에서 바깥으로 밀려나며 짧게 울림
      for (var j = 0; j < this.bubbles.length; j++) {
        var nb = this.bubbles[j]; if (nb.popped || nb === b) continue;
        var dcc = Math.abs(nb.c - b.c), drr = Math.abs(nb.r - b.r), gdis = dcc + drr;
        if (gdis > 0 && gdis <= 3 && dcc <= 2 && drr <= 2) {
          var ddx = nb.x - b.x, ddy = nb.y - b.y, dl = Math.hypot(ddx, ddy) || 1;
          nb.rip = Math.max(nb.rip || 0, 1 - gdis / 4);
          nb.ripX = ddx / dl; nb.ripY = ddy / dl;
        }
      }
      if (this.left <= 0) this.panClear(E);
    },
    panClear: function (E) {
      E.addScore(500); this.pans++; this.newT = 0.09;   // 0.09s 뒤 새 시트 교체(시각 전환 0.14s 팝인) · 그 사이 탭하면 즉시 교체
      var cx = E.W / 2, cy = this.by + this.bh / 2;
      E.parts.text(cx, cy - 26, '새 판 갈기! +500', '#FFE7B0', 30, { life: 1.1, vy: -56 });
      E.parts.text(cx, cy + 18, '뽁뽁이 판 #' + (this.pans + 1) + ' 등장!', '#FFFFFF', 19, { life: 1.0 });
      E.parts.confetti(cx, cy, 34, ['#BFE7FF', '#8FD3FF', '#FFFFFF', '#FFE7B0'], { max: 600 });
      E.parts.ring(cx, cy, '#BFE7FF', 240, 0.5, 8);
      E.flashAdd('#BFE7FF', 0.26); E.shakeAdd(7); AudioFX.fanfare(); vibrate([16, 30, 40]);
    },
    update: function (E, dt) {
      this.boardEnter = Math.min(1, this.boardEnter + dt / 0.14);
      if (this.newT > 0) { this.newT -= dt; if (this.newT <= 0) this.newBoard(E, false); return; }
      for (var i = 0; i < this.bubbles.length; i++) { var b = this.bubbles[i]; if (b.popped && b.popT < 0.3) b.popT += dt; if (b.rip > 0) b.rip = Math.max(0, b.rip - dt * 4.2); }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, bx = this.bx, by = this.by, bw = this.bw, bh = this.bh, br = this.br;
      var en = easeOutBack(this.boardEnter);
      ctx.save();
      rr(ctx, bx - 8, by - 8, bw + 16, bh + 16, 18); ctx.fillStyle = 'rgba(9,16,34,.8)'; ctx.fill();
      ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 2; ctx.stroke();
      ctx.globalAlpha = clamp(this.boardEnter * 1.4, 0, 1);
      ctx.translate(bx + bw / 2, by + bh / 2); ctx.scale(0.92 + 0.08 * en, 0.92 + 0.08 * en); ctx.translate(-(bx + bw / 2), -(by + bh / 2));
      for (var i = 0; i < this.bubbles.length; i++) {
        var b = this.bubbles[i];
        if (!b.popped) this.drawBubble(ctx, b, br, E);
        else this.drawPopped(ctx, b, br);
      }
      ctx.restore();
      // 상단 정보
      rr(ctx, 10, 12, 122, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '🫧 뽁뽁이 판 #' + (this.pans + 1), 71, 26.5, 12, '#FFE7B0', 850, 'center');
      rr(ctx, W - 124, 12, 114, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '남은 버블 ' + this.left, W - 67, 26.5, 12, '#FFE7B0', 850, 'center');
      if (E.hits === 0) guidePill(ctx, W, H, '👆 탭하거나 쓸— 닦아서 뽁뽁이를 다 터뜨리세요!');
    },
    drawBubble: function (ctx, b, br, E) {
      var x = b.x, y = b.y;
      var rp = b.rip || 0, osc = rp > 0 ? Math.sin((E ? E.t : 0) * 46) * rp : 0;
      x += (b.ripX || 0) * osc * 4.4; y += (b.ripY || 0) * osc * 4.4;
      var rs = 1 + 0.07 * osc;
      ctx.save(); ctx.translate(x, y); ctx.scale(rs, 1 / rs); ctx.translate(-x, -y);
      ctx.fillStyle = 'rgba(0,0,0,.38)'; ctx.beginPath(); ctx.ellipse(x + 1, y + 3.5, br * 0.98, br * 0.94, 0, 0, TAU); ctx.fill();
      var g = ctx.createRadialGradient(x - br * 0.35, y - br * 0.4, br * 0.08, x, y, br * 1.05);
      if (b.gold) { g.addColorStop(0, '#FFFBE0'); g.addColorStop(0.35, '#FFE38A'); g.addColorStop(0.75, '#EAC468'); g.addColorStop(1, '#9C6A16'); }
      else { g.addColorStop(0, '#EAF8FF'); g.addColorStop(0.35, '#9EDBFF'); g.addColorStop(0.75, '#4D9BFF'); g.addColorStop(1, '#1E4DA8'); }
      ctx.beginPath(); ctx.arc(x, y, br, 0, TAU); ctx.fillStyle = g; ctx.fill();
      ctx.strokeStyle = b.gold ? 'rgba(255,243,196,.95)' : 'rgba(200,235,255,.55)'; ctx.lineWidth = b.gold ? 2.5 : 1.5; ctx.stroke();
      if (b.gold) {
        ctx.save(); ctx.shadowColor = 'rgba(234,196,104,.95)'; ctx.shadowBlur = 16; ctx.strokeStyle = 'rgba(255,231,176,.9)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, br, 0, TAU); ctx.stroke(); ctx.restore();
        label(ctx, '▲', x, y + 1, br * 0.72, '#7a4c08', 900, 'center');
      }
      ctx.fillStyle = 'rgba(255,255,255,.78)'; ctx.beginPath(); ctx.ellipse(x - br * 0.3, y - br * 0.38, br * 0.3, br * 0.17, -0.55, 0, TAU); ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,.42)'; ctx.beginPath(); ctx.arc(x + br * 0.36, y + br * 0.38, br * 0.1, 0, TAU); ctx.fill();
      ctx.restore();
    },
    drawPopped: function (ctx, b, br) {
      var x = b.x, y = b.y + br * 0.16;
      ctx.fillStyle = 'rgba(8,16,38,.6)'; ctx.beginPath(); ctx.ellipse(x, y, br * 0.92, br * 0.78, 0, 0, TAU); ctx.fill();
      ctx.strokeStyle = 'rgba(150,205,255,.28)'; ctx.lineWidth = 2; ctx.stroke();
      ctx.beginPath(); ctx.ellipse(x, y, br * 0.62, br * 0.5, 0, 0, TAU); ctx.strokeStyle = 'rgba(150,205,255,.18)'; ctx.lineWidth = 1.5; ctx.stroke();
      if (b.popT < 0.22) {
        var k = b.popT / 0.22;
        ctx.save(); ctx.globalAlpha = (1 - k) * 0.8; ctx.strokeStyle = '#BFE7FF'; ctx.lineWidth = 3 * (1 - k);
        ctx.beginPath(); ctx.arc(x, b.y, br * (1 + k * 1.2), 0, TAU); ctx.stroke(); ctx.restore();
      }
    }
  });

  /* ══════════════════════════════════════════════════════════════
     8) 🚀 저항선 슬링샷
     ══════════════════════════════════════════════════════════════ */
  defineGame({
    key: 'g8', emoji: '🚀', title: '저항선 슬링샷', card: '로켓을 당겼다 놓아 저항선·물량벽 돌파!', accent: '#FF9A5A',
    comboWindow: 2.4, tiers: [500, 1500],
    titles: ['로켓 조종사', '저항선 돌파자', '물량벽 정복왕'],
    init: function (E) {
      this.stage = 1; this.blocks = []; this.rocket = { x: 0, y: 0, vx: 0, vy: 0, active: false, r: 11 };
      this.aiming = false; this.aimStart = null; this.aimCur = null; this.clearT = 0; this.launched = 0; this.hintT = 0;
      this.layout(E); this.makeStage(E);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) { this.lx = E.W / 2; this.ly = E.H - 92; this.gravity = 680; },
    makeStage: function (E) {
      this.blocks = []; this.rocket.active = false; this.rocket.vx = 0; this.rocket.vy = 0;
      var W = E.W, H = E.H, cols = 5, rows = 3 + Math.min(2, this.stage - 1);
      var areaX = W * 0.06, areaW = W * 0.88, gap = 5;
      var bw = (areaW - gap * (cols - 1)) / cols, bh = Math.max(22, H * 0.045), top = H * 0.14, rgap = 8;
      for (var r = 0; r < rows; r++) {
        for (var c = 0; c < cols; c++) {
          if (c !== 2 && r < rows - 1 && Math.random() < 0.13) continue;
          var wall = (r === 0);
          this.blocks.push({ x: areaX + c * (bw + gap), y: top + r * (bh + rgap), w: bw, h: bh, hp: wall ? 2 : 1, maxHp: wall ? 2 : 1, wall: wall, hitT: 0 });
        }
      }
      this.rocket.x = this.lx; this.rocket.y = this.ly;
    },
    down: function (E, x, y) {
      /* 스테이지 클리어 직후: 다음 스테이지가 0.16s 뒤 뜨지만, 그 전에 터치하면 즉시 다음 스테이지 시작 */
      if (this.clearT > 0) {
        this.clearT = 0; this.stage++; this.makeStage(E);
        E.parts.text(E.W / 2, E.H * 0.44, '스테이지 ' + this.stage + ' 시작!', '#FFE7B0', 26, { life: 0.95, vy: -40 });
      }
      /* 로켓이 날아가는 중에 화면을 다시 누르면 그 즉시 착지시키고 바로 다음 조준 시작 — 멍때리는 대기 0ms */
      if (this.rocket.active) this.endShot(E);
      this.aiming = true; this.aimStart = { x: x, y: y }; this.aimCur = { x: x, y: y };
    },
    move: function (E, x, y) { if (!this.aiming) return; this.aimCur = { x: x, y: y }; },
    up: function (E, x, y) {
      if (!this.aiming) return;
      this.aiming = false;
      var dx = this.aimStart.x - x, dy = this.aimStart.y - y, len = Math.hypot(dx, dy);
      if (len < 18) { this.hintT = 0.9; return; }
      var k = 13, vx = dx * k, vy = dy * k, sp = Math.hypot(vx, vy);
      if (sp > 1500) { vx = vx / sp * 1500; vy = vy / sp * 1500; }
      // 작용·반작용: 발사 벡터 = -당긴 벡터(정반대). 당긴 벡터와 발사 벡터의 내적은 항상 음수.
      this.lastAim = { dx: x - this.aimStart.x, dy: y - this.aimStart.y, vx: vx, vy: vy };
      var r = this.rocket; r.x = this.lx; r.y = this.ly; r.vx = vx; r.vy = vy; r.active = true; this.launched++;
      this.aimStart = null; this.aimCur = null;
      AudioFX.whoosh(); AudioFX.rocket(); E.shakeAdd(2.5); E.recoil(vx, vy, 2.8); vibrate(10);
    },
    endShot: function (E) {
      var r = this.rocket; if (!r.active) return;
      r.active = false; r.vx = 0; r.vy = 0; r.x = this.lx; r.y = this.ly;
      E.parts.puff(r.x, r.y, 5, 'rgba(200,215,240,.3)');
    },
    update: function (E, dt, rdt) {
      this.hintT = Math.max(0, this.hintT - dt);
      for (var i = 0; i < this.blocks.length; i++) this.blocks[i].hitT = Math.max(0, this.blocks[i].hitT - dt);
      if (this.clearT > 0) {
        this.clearT -= (rdt || dt);
        if (this.clearT <= 0) {
          this.stage++; this.makeStage(E);
          E.parts.text(E.W / 2, E.H * 0.44, '스테이지 ' + this.stage + ' 시작!', '#FFE7B0', 26, { life: 0.95, vy: -40 });
        }
        return;
      }
      var r = this.rocket;
      if (r.active) {
        var steps = 3, h = dt / steps;
        for (var s = 0; s < steps && r.active; s++) this.stepRocket(E, h);
      }
    },
    stepRocket: function (E, h) {
      var r = this.rocket, W = E.W, H = E.H;
      r.vy += this.gravity * h; r.x += r.vx * h; r.y += r.vy * h;
      if (r.x < r.r) { r.x = r.r; r.vx = Math.abs(r.vx) * 0.9; }
      if (r.x > W - r.r) { r.x = W - r.r; r.vx = -Math.abs(r.vx) * 0.9; }
      if (r.y < r.r) { r.y = r.r; r.vy = Math.abs(r.vy) * 0.86; }
      if (r.y > H - 22 && r.vy > 0) { this.endShot(E); return; }
      if (Math.random() < 0.55) {
        E.parts.add({ type: 'dot', x: r.x, y: r.y, vx: rand(-20, 20) - r.vx * 0.05, vy: rand(-20, 20) - r.vy * 0.04, g: 0, drag: 2, life: rand(0.2, 0.42), size: rand(2, 4.4), color: pick(['#FFD166', '#FF9A5C', '#FFE7B0']) });
      }
      for (var i = 0; i < this.blocks.length; i++) {
        var b = this.blocks[i];
        var cx = clamp(r.x, b.x, b.x + b.w), cy = clamp(r.y, b.y, b.y + b.h);
        var dx = r.x - cx, dy = r.y - cy, d2 = dx * dx + dy * dy;
        if (d2 < r.r * r.r) {
          var nx, ny;
          if (d2 < 0.01) {
            // 블록 안쪽: 가장 가까운 면으로 밀어냄
            var dl = r.x - b.x, dr = b.x + b.w - r.x, dt2 = r.y - b.y, db = b.y + b.h - r.y;
            var mn = Math.min(dl, dr, dt2, db);
            if (mn === dl) { nx = -1; ny = 0; r.x = b.x - r.r - 1; }
            else if (mn === dr) { nx = 1; ny = 0; r.x = b.x + b.w + r.r + 1; }
            else if (mn === dt2) { nx = 0; ny = -1; r.y = b.y - r.r - 1; }
            else { nx = 0; ny = 1; r.y = b.y + b.h + r.r + 1; }
          } else {
            var d = Math.sqrt(d2); nx = dx / d; ny = dy / d;
            r.x = cx + nx * (r.r + 0.5); r.y = cy + ny * (r.r + 0.5);
          }
          var ivx = r.vx, ivy = r.vy;
          var vn = r.vx * nx + r.vy * ny;
          if (vn < 0) { r.vx -= 1.94 * vn * nx; r.vy -= 1.94 * vn * ny; }
          r.vx *= 0.94; r.vy *= 0.94;
          // 반사된(튕겨나가는) 속도 벡터 방향으로 파편이 비산
          var inAng = Math.atan2(ivy, ivx), outAng = Math.atan2(r.vy, r.vx), inSp = Math.hypot(ivx, ivy);
          this.lastBounce = { nx: nx, ny: ny, inAng: inAng, outAng: outAng, inSp: inSp };
          if (vn < 0) this.hitBlock(E, b, cx, cy, nx, ny, outAng, inSp);
          break;
        }
      }
      if (r.active && Math.hypot(r.vx, r.vy) < 36 && r.y > H * 0.55) this.endShot(E);
    },
    hitBlock: function (E, b, cx, cy, nx, ny, outAng, inSp) {
      var m = E.mult(); b.hp--; b.hitT = 0.2; b.hitX = nx; b.hitY = ny;
      if (outAng === undefined) outAng = Math.atan2(-ny, -nx);
      if (inSp === undefined) inSp = 300;
      if (b.hp > 0) {
        AudioFX.crackle(); E.shakeAdd(4);
        E.parts.sparks(cx, cy, 8, ['#FFE7B0', '#FFFFFF', '#FF9A5C'], { dir: outAng, spread: 0.95, max: 360 });
        E.parts.sparks(cx, cy, 3, ['#FFE7B0', '#FFFFFF', '#FF9A5C'], { dir: Math.atan2(ny, nx), spread: 0.5, max: 240 });
        E.parts.text(cx, cy - 14, '쫙!', '#FFE7B0', 18, { life: 0.45, vy: -70, vx: Math.cos(outAng) * 46 });
        E.hitstopFor(0.02); return;
      }
      var idx = this.blocks.indexOf(b); if (idx >= 0) this.blocks.splice(idx, 1);
      E.regHit();
      var pts = Math.round((b.wall ? 160 : 100) * m); E.addScore(pts);
      var cols = b.wall ? ['#FFE7B0', '#EAC468', '#FF9A5C', '#FFFFFF', '#FF5A5F'] : ['#CFEFFF', '#8FD3FF', '#5AB0FF', '#FFFFFF', '#4D9BFF'];
      E.parts.shards(b.x + b.w / 2, b.y + b.h / 2, 14, cols, { dir: outAng, spread: 1.15, max: 480, floor: E.H });
      E.parts.sparks(b.x + b.w / 2, b.y + b.h / 2, 12, cols, { dir: outAng, spread: 1.2, max: 460 });
      E.parts.flare(b.x + b.w / 2, b.y + b.h / 2, 82, b.wall ? '#EAC468' : '#8FD3FF', 0.22);
      E.parts.text(b.x + b.w / 2, b.y - 8, '+' + pts, '#FFE7B0', 22, { life: 0.72, vy: -78, vx: Math.cos(outAng) * 36 });
      E.hitstopFor(0.04); E.shakeAdd(6); E.recoil(Math.cos(outAng), Math.sin(outAng), Math.min(6, 1.6 + inSp / 240)); vibrate(12); AudioFX.crackle(); AudioFX.thud();
      if (this.blocks.length === 0) this.stageClear(E);
    },
    stageClear: function (E) {
      this.rocket.active = false; this.clearT = 0.16;   // 다음 스테이지 0.16s 전환(그 전에 터치하면 즉시 시작)
      var bonus = 500 * this.stage; E.addScore(bonus);
      E.parts.text(E.W / 2, E.H * 0.46, '🎉 저항선 돌파! +' + bonus, '#FFE7B0', 32, { life: 1.2, vy: -40 });
      E.parts.text(E.W / 2, E.H * 0.52, '스테이지 ' + this.stage + ' 클리어', '#FFFFFF', 20, { life: 1.1 });
      E.parts.confetti(E.W / 2, E.H * 0.42, 40, ['#FFE7B0', '#EAC468', '#8FD3FF', '#FF9A9C', '#FFFFFF'], { max: 620 });
      E.parts.ring(E.W / 2, E.H * 0.45, '#FFE7B0', 280, 0.55, 8);
      E.flashAdd('#EAC468', 0.3); E.shakeAdd(10); E.hitstopFor(0.08); AudioFX.fanfare(); AudioFX.boom(); vibrate([20, 40, 60]);
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, lx = this.lx, ly = this.ly;
      // 저항선 가이드
      var rows = 3 + Math.min(2, this.stage - 1), bh = Math.max(22, H * 0.045), top = H * 0.14, rgap = 8;
      ctx.save(); ctx.setLineDash([6, 6]); ctx.strokeStyle = 'rgba(234,196,104,.16)'; ctx.lineWidth = 1.2;
      for (var r = 0; r < rows; r++) { var gy = top + r * (bh + rgap) + bh / 2; ctx.beginPath(); ctx.moveTo(8, gy); ctx.lineTo(W - 8, gy); ctx.stroke(); }
      ctx.restore();
      // 블록
      for (var i = 0; i < this.blocks.length; i++) {
        var b = this.blocks[i], jj = b.hitT > 0 ? b.hitT / 0.2 : 0;
        ctx.save(); ctx.translate((b.hitX || 0) * jj * 3.4 + (jj ? rand(-0.7, 0.7) : 0), (b.hitY || 0) * jj * 3.4);
        rr(ctx, b.x, b.y, b.w, b.h, 7);
        var g;
        if (b.wall) { g = ctx.createLinearGradient(0, b.y, 0, b.y + b.h); g.addColorStop(0, '#FFE7B0'); g.addColorStop(0.5, '#EAC468'); g.addColorStop(1, '#B17F24'); }
        else { g = ctx.createLinearGradient(0, b.y, 0, b.y + b.h); g.addColorStop(0, '#CFEFFF'); g.addColorStop(0.5, '#6FB6FF'); g.addColorStop(1, '#2A6BD8'); }
        ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = b.wall ? '#FFF3C4' : 'rgba(230,245,255,.85)'; ctx.lineWidth = 1.5; ctx.stroke();
        ctx.fillStyle = 'rgba(255,255,255,.35)'; ctx.fillRect(b.x + 5, b.y + 3.5, b.w - 10, 2.5);
        var txt = b.wall ? '물량벽' : '저항선';
        label(ctx, txt, b.x + b.w / 2, b.y + b.h / 2 + 0.5, fitSize(ctx, txt, b.w - 10, Math.min(11.5, b.h * 0.46), 850), b.wall ? '#5a3a06' : '#0c2a63', 850, 'center');
        if (b.hp < b.maxHp) {
          ctx.strokeStyle = 'rgba(20,20,30,.65)'; ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.moveTo(b.x + b.w * 0.3, b.y + 3); ctx.lineTo(b.x + b.w * 0.45, b.y + b.h * 0.5); ctx.lineTo(b.x + b.w * 0.36, b.y + b.h - 3); ctx.moveTo(b.x + b.w * 0.45, b.y + b.h * 0.5); ctx.lineTo(b.x + b.w * 0.66, b.y + b.h * 0.66); ctx.stroke();
        }
        ctx.restore();
      }
      // 발사대
      ctx.save();
      ctx.fillStyle = '#3a4a7c'; rr(ctx, lx - 30, ly + 8, 12, 34, 5); ctx.fill(); rr(ctx, lx + 18, ly + 8, 12, 34, 5); ctx.fill();
      ctx.fillStyle = '#232d4c'; rr(ctx, lx - 40, ly + 38, 80, 12, 6); ctx.fill();
      // 고무줄 + 예고 로켓
      var r = this.rocket;
      if (this.aiming && this.aimStart && this.aimCur) {
        var pdx = this.aimCur.x - this.aimStart.x, pdy = this.aimCur.y - this.aimStart.y;
        var pl = Math.hypot(pdx, pdy);
        if (pl > 70) { pdx = pdx / pl * 70; pdy = pdy / pl * 70; }
        if (pdy > 40) pdy = 40; if (pdy < -70) pdy = -70;
        var rx = lx + pdx, ry = ly + pdy;
        ctx.strokeStyle = '#8a6a3a'; ctx.lineWidth = 5; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(lx - 24, ly + 14); ctx.lineTo(rx, ry); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(lx + 24, ly + 14); ctx.lineTo(rx, ry); ctx.stroke();
        this.drawRocketAt(ctx, rx, ry - 6, Math.PI + pdx * 0.01, 0.9, false);
        // 궤적 예고
        var dx = this.aimStart.x - this.aimCur.x, dy = this.aimStart.y - this.aimCur.y, k = 13;
        var vx = dx * k, vy = dy * k, sp = Math.hypot(vx, vy);
        if (sp > 1500) { vx = vx / sp * 1500; vy = vy / sp * 1500; }
        if (pl > 18) {
          for (var d = 1; d <= 13; d++) {
            var tt = d * 0.07, px2 = lx + vx * tt, py2 = ly + vy * tt + 0.5 * this.gravity * tt * tt;
            if (py2 > H || px2 < 4 || px2 > W - 4) break;
            ctx.globalAlpha = 0.7 * (1 - d / 15);
            ctx.fillStyle = '#FFE7B0'; ctx.beginPath(); ctx.arc(px2, py2, 3.2 - d * 0.12, 0, TAU); ctx.fill();
          }
          ctx.globalAlpha = 1;
        }
      } else if (!r.active) {
        this.drawRocketAt(ctx, lx, ly - 8, 0, 1, false);
      }
      ctx.restore();
      // 비행 중 로켓
      if (r.active) {
        var ang = Math.atan2(r.vy, r.vx) + Math.PI / 2;
        glowDot(ctx, r.x, r.y, 30, '#FF9A5C', 0.4);
        this.drawRocketAt(ctx, r.x, r.y, ang, 1, true);
      }
      // 안내
      ctx.save();
      rr(ctx, 10, 12, 118, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '🎯 스테이지 ' + this.stage, 69, 26.5, 12, '#FFE7B0', 850, 'center');
      rr(ctx, W - 124, 12, 114, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '남은 벽 ' + this.blocks.length, W - 67, 26.5, 12, '#FFE7B0', 850, 'center');
      ctx.restore();
      var hintA = 0.6 + 0.3 * Math.sin(E.t * 3);
      if (!r.active && !this.aiming && this.clearT <= 0) {
        ctx.save(); ctx.globalAlpha = this.hintT > 0 ? 1 : hintA;
        label(ctx, this.hintT > 0 ? '👇 더 길게 당겨서 놓아요!' : '👇 화면을 아래로 당겼다 놓기', lx, ly - 44, 13, '#FFE7B0', 800, 'center', 4);
        ctx.restore();
      }
      if (E.hits === 0) guidePillTop(ctx, W, '로켓을 당겨 쏴 저항선·물량벽을 모두 부수세요!');
    },
    drawRocketAt: function (ctx, x, y, ang, sc, flame) {
      ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(sc, sc);
      if (flame) {
        var fl = 22 + Math.sin(performance.now() * 0.04) * 7;
        var fg = ctx.createLinearGradient(0, 14, 0, 14 + fl); fg.addColorStop(0, '#FFF3C4'); fg.addColorStop(0.5, '#FFB03B'); fg.addColorStop(1, 'rgba(255,80,60,0)');
        ctx.fillStyle = fg; ctx.beginPath(); ctx.moveTo(-8, 13); ctx.quadraticCurveTo(0, 13 + fl, 8, 13); ctx.closePath(); ctx.fill();
      }
      // 날개
      ctx.fillStyle = '#FFD166';
      ctx.beginPath(); ctx.moveTo(-9, 4); ctx.lineTo(-17, 17); ctx.lineTo(-8, 12); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(9, 4); ctx.lineTo(17, 17); ctx.lineTo(8, 12); ctx.closePath(); ctx.fill();
      // 몸통
      ctx.beginPath(); ctx.moveTo(0, -24); ctx.quadraticCurveTo(13, -8, 10, 12); ctx.lineTo(-10, 12); ctx.quadraticCurveTo(-13, -8, 0, -24); ctx.closePath();
      var bg = ctx.createLinearGradient(-10, 0, 10, 0); bg.addColorStop(0, '#FFFFFF'); bg.addColorStop(0.5, '#DCE7F7'); bg.addColorStop(1, '#9FB2D0');
      ctx.fillStyle = bg; ctx.fill(); ctx.strokeStyle = '#FF7B5A'; ctx.lineWidth = 2; ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, -24); ctx.quadraticCurveTo(8, -15, 8.5, -9); ctx.lineTo(-8.5, -9); ctx.quadraticCurveTo(-8, -15, 0, -24); ctx.closePath(); ctx.fillStyle = '#FF5A5F'; ctx.fill();
      ctx.beginPath(); ctx.arc(0, 0, 5, 0, TAU); ctx.fillStyle = '#8FD3FF'; ctx.fill(); ctx.strokeStyle = '#1a3a6e'; ctx.lineWidth = 1.6; ctx.stroke();
      ctx.restore();
    }
  });

  /* ══════════════════════════════════════════════════════════════
     9) 🥊 기각! 빨간 도장 찍기
     ══════════════════════════════════════════════════════════════ */
  var BAD_DOCS = ['뇌동매매', '공매도', '야근', '반대매매', '손절', '물타기', '추격매수'];
  var GOOD_DOCS = ['배당금', '상한가', '월급날', '익절'];
  defineGame({
    key: 'g9', emoji: '🥊', title: '기각! 빨간 도장 찍기', card: '뇌동매매·야근 서류에 기각! 도장 쾅!', accent: '#FF5A5F',
    comboWindow: 2.6, tiers: [500, 1400],
    titles: ['도장 연습생', '기각! 사무관', '책상 위의 판사'],
    init: function (E) {
      this.papers = []; this.spawnT = 0.35; this.spawnSeq = 0; this.stamped = 0; this.missed = 0; this.ghosts = []; this.beltT = 0; this.stamps = [];
      this.layout(E); this.spawn(E, true); this.spawn(E, true);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) {
      var W = E.W, H = E.H;
      this.pw = Math.min(W * 0.34, 138); this.ph = this.pw * 1.12;
      this.laneTop = H * 0.22; this.laneBot = H * 0.56; this.beltY = H * 0.735;
    },
    spawn: function (E, initial, quick) {
      this.spawnSeq++;
      /* quick(도장 직후 즉시 보충)은 항상 기각 대상으로 — 다음 도장이 바로 들어오게 한다 */
      var good = this.spawnSeq > 2 && !quick && Math.random() < 0.22;
      var docTxt = good ? pick(GOOD_DOCS) : pick(BAD_DOCS);
      // quick: 도장 찍자마자 보이는 레인 안쪽에 즉시 등장(서류 날아감과 동시에 다음 서류 입력 가능)
      var x = initial ? rand(E.W * 0.16, E.W * 0.7) : (quick ? rand(E.W * 0.2, E.W * 0.44) : -this.pw * 0.55 - rand(0, 30));
      var y = rand(this.laneTop, this.laneBot);
      for (var tries = 0; tries < 8; tries++) {
        var ok = true;
        for (var i = 0; i < this.papers.length; i++) {
          if (Math.abs(this.papers[i].y0 - y) < this.ph * 0.55) { ok = false; break; }
        }
        if (ok) break;
        y = rand(this.laneTop, this.laneBot);
      }
      var sp = 80 + Math.min(80, this.stamped * 2.0);
      this.papers.push({
        x: x, y: y, y0: y, w: this.pw, h: this.ph, label: docTxt, good: good, vx: good ? sp * 0.95 : sp,
        phase: rand(0, 6.28), baseRot: rand(-0.06, 0.06), rot: rand(-0.06, 0.06), state: 'live', t: 0, sx: 0, sy: 0,
        stamp: pick(['기각!', '컷!', '각하!']), stampRot: rand(-0.32, 0.2)
      });
    },
    down: function (E, x, y) {
      var hit = null;
      for (var i = this.papers.length - 1; i >= 0; i--) {
        var p = this.papers[i]; if (p.state !== 'live') continue;
        if (x >= p.x - p.w / 2 - 6 && x <= p.x + p.w / 2 + 6 && y >= p.y - p.h / 2 - 6 && y <= p.y + p.h / 2 + 6) { hit = p; break; }
      }
      if (!hit) {
        this.ghosts.push({ x: x, y: y, t: 0, text: pick(['기각!', '컷!', '쾅!']), rot: rand(-0.35, 0.25) });
        this.stamps.push({ x: x, y: y, t: 0, hit: false });
        AudioFX.stamp(true); E.shakeAdd(2.5); E.recoil(0, 1, 1.8); vibrate(8);
        E.parts.ring(x, y, '#FF5A5F', 60, 0.25, 3); return;
      }
      if (hit.good) {
        E.breakCombo(); AudioFX.buzzer(); E.flashAdd('#FF5A5F', 0.3); E.shakeAdd(7); vibrate([15, 30, 15]);
        E.parts.text(hit.x, hit.y - hit.h / 2 - 14, '통과해야지! ✋', '#FF9A9C', 22, { life: 0.9, vy: -70 });
        hit.sx = 0.2; return;
      }
      E.regHit(); var m = E.mult(); var pts = Math.round(100 * m); E.addScore(pts); this.stamped++;
      hit.state = 'stamped'; hit.t = 0;
      hit.vx = rand(760, 980); hit.vy = rand(-720, -500); hit.vr = rand(9, 15) * (Math.random() < 0.5 ? -1 : 1);
      var liveNow = 0; for (var lc = 0; lc < this.papers.length; lc++) if (this.papers[lc].state === 'live') liveNow++;
      if (liveNow < 4) { this.spawn(E, false, true); this.spawnT = Math.max(this.spawnT, 0.22); }
      this.stamps.push({ x: x, y: y, t: 0, hit: true });
      E.parts.text(hit.x, hit.y - hit.h / 2 - 16, hit.stamp + ' +' + pts, '#FFE7B0', 26, { life: 0.88, vy: -84 });
      E.parts.dots(hit.x, hit.y, 12, ['#FF5A5F', '#D62828', '#FF9A9C'], { max: 340, size: 2.5, vy: 45 });
      E.parts.ring(hit.x, hit.y, '#FF5A5F', 150, 0.36, 6); E.parts.flare(hit.x, hit.y, 82, '#FF5A5F', 0.2);
      E.hitstopFor(0.055); E.shakeAdd(9); E.recoil(0, 1, 3.6); E.flashAdd('#FF5A5F', 0.16); vibrate(25);
      AudioFX.stamp(false); AudioFX.whoosh();
    },
    update: function (E, dt) {
      var W = E.W;
      this.beltT += dt;
      this.spawnT -= dt;
      var live = 0; for (var c = 0; c < this.papers.length; c++) if (this.papers[c].state === 'live') live++;
      if (this.spawnT <= 0 && live < 4) {
        this.spawn(E, false, false);
        this.spawnT = Math.max(0.14, 0.42 - this.stamped * 0.004);
      }
      for (var i = this.papers.length - 1; i >= 0; i--) {
        var p = this.papers[i]; p.t += dt;
        if (p.state === 'live') {
          p.x += p.vx * dt;
          p.y = p.y0 + Math.sin(E.t * 2.1 + p.phase) * 6;
          p.rot = p.baseRot + Math.sin(E.t * 1.7 + p.phase) * 0.03;
          if (p.sx > 0) p.sx = Math.max(0, p.sx - dt * 1.4);
          if (p.x - p.w / 2 > W + 12) {
            if (!p.good) { this.missed++; E.breakCombo(); E.shakeAdd(3); E.parts.text(W - 56, p.y, '놓침!', '#9AA7BD', 20, { life: 0.6, vy: -40 }); }
            this.papers.splice(i, 1);
            this.spawnT = Math.min(this.spawnT, 0.05);
          }
        } else {
          p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 950 * dt; p.vx *= Math.max(0, 1 - 0.9 * dt); p.rot += p.vr * dt;
          if (p.t > 0.75) this.papers.splice(i, 1);
        }
      }
      for (var g = this.ghosts.length - 1; g >= 0; g--) { this.ghosts[g].t += dt; if (this.ghosts[g].t > 0.55) this.ghosts.splice(g, 1); }
      for (var s = this.stamps.length - 1; s >= 0; s--) { this.stamps[s].t += dt; if (this.stamps[s].t > 0.34) this.stamps.splice(s, 1); }
    },
    drawPaper: function (ctx, p, w, h, docTxt, good, live) {
      var hw = w / 2, hh = h / 2;
      // 그림자
      ctx.save(); ctx.shadowColor = 'rgba(0,0,0,.5)'; ctx.shadowBlur = 16; ctx.shadowOffsetY = 8;
      rr(ctx, -hw, -hh, w, h, 9);
      var pg = ctx.createLinearGradient(0, -hh, 0, hh);
      if (good) { pg.addColorStop(0, '#FFF7DE'); pg.addColorStop(1, '#F0D189'); }
      else { pg.addColorStop(0, '#FBF8EF'); pg.addColorStop(1, '#E6DFCE'); }
      ctx.fillStyle = pg; ctx.fill(); ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
      ctx.strokeStyle = good ? 'rgba(190,140,40,.7)' : 'rgba(60,50,30,.28)'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.restore();
      // 상단 띠
      ctx.save(); rr(ctx, -hw, -hh, w, h, 9); ctx.clip();
      ctx.fillStyle = good ? '#EAC468' : '#243358'; ctx.fillRect(-hw, -hh, w, h * 0.17);
      label(ctx, good ? '★ 통과 대상 ★' : '검토 요청서', 0, -hh + h * 0.085, Math.min(11, w * 0.09), good ? '#4a2e04' : '#D7E4FF', 850, 'center');
      ctx.restore();
      // 제목
      var fs = fitSize(ctx, docTxt, w - 18, Math.min(25, w * 0.21), 900);
      label(ctx, docTxt, 0, -h * 0.08, fs, good ? '#5b3708' : '#1b1b1b', 900, 'center');
      // 본문 줄
      ctx.fillStyle = good ? 'rgba(120,90,30,.28)' : 'rgba(60,60,70,.22)';
      rr(ctx, -hw + 16, h * 0.08, w * 0.62, 5, 2.5); ctx.fill();
      rr(ctx, -hw + 16, h * 0.08 + 12, w * 0.46, 5, 2.5); ctx.fill();
      rr(ctx, -hw + 16, h * 0.08 + 24, w * 0.54, 5, 2.5); ctx.fill();
      // 도장 자리 / 결재란
      ctx.strokeStyle = good ? 'rgba(120,90,30,.4)' : 'rgba(60,60,70,.3)'; ctx.lineWidth = 1.2;
      rr(ctx, hw - w * 0.3, hh - h * 0.2, w * 0.22, h * 0.13, 4); ctx.stroke();
      label(ctx, good ? '통과' : '기각', hw - w * 0.19, hh - h * 0.134, Math.min(10, w * 0.085), good ? '#8a6418' : '#8a8a8a', 800, 'center');
    },
    drawStamp: function (ctx, st) {
      // 0~0.06s: 위에서 내려꿂음 → 0.06~0.13s: 바닥에 납작 압축 → 0.13~0.34s: 튕겨 올라가며 사라짐
      var t = st.t, dy, sc, rot = 0;
      if (t < 0.06) { var a = t / 0.06, e = easeOut(a); dy = lerp(-150, 0, e); sc = lerp(1.3, 0.94, a); rot = lerp(-0.28, 0, a); }
      else if (t < 0.13) { var b2 = (t - 0.06) / 0.07; dy = 0; sc = lerp(0.94, 0.86, Math.sin(b2 * Math.PI * 0.5)); rot = 0; }
      else { var c2 = (t - 0.13) / 0.21, e2 = easeOut(c2); dy = -92 * e2; sc = lerp(0.94, 1.14, e2); rot = lerp(0, 0.26, e2); }
      var al = t > 0.27 ? clamp(1 - (t - 0.27) / 0.07, 0, 1) : 1;
      ctx.save(); ctx.globalAlpha = al; ctx.translate(st.x, st.y + dy); ctx.rotate(rot); ctx.scale(sc, sc);
      // 손잡이
      var hg = ctx.createLinearGradient(-10, 0, 10, 0); hg.addColorStop(0, '#E0B477'); hg.addColorStop(0.5, '#B97F3C'); hg.addColorStop(1, '#7E4F1C');
      rr(ctx, -9, -82, 18, 48, 8); ctx.fillStyle = hg; ctx.fill(); ctx.strokeStyle = '#5A3412'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.beginPath(); ctx.ellipse(0, -80, 14, 12, 0, 0, TAU); ctx.fillStyle = '#C98B4A'; ctx.fill(); ctx.strokeStyle = '#5A3412'; ctx.stroke();
      // 머리(빨간 원통)
      var bg = ctx.createLinearGradient(0, -38, 0, -4); bg.addColorStop(0, '#FF7B7F'); bg.addColorStop(0.5, '#D62828'); bg.addColorStop(1, '#8E1622');
      rr(ctx, -34, -38, 68, 34, 8); ctx.fillStyle = bg; ctx.fill(); ctx.strokeStyle = '#FFB3B5'; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = 'rgba(255,255,255,.3)'; rr(ctx, -28, -34, 56, 5, 2.5); ctx.fill();
      // 도장 앞면(잉크 묻은 면)
      ctx.beginPath(); ctx.ellipse(0, -4, 34, 10, 0, 0, TAU); ctx.fillStyle = '#7a1018'; ctx.fill();
      ctx.strokeStyle = 'rgba(255,179,181,.8)'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.restore();
      // 찍힌 순간의 충격 선(방사형)
      if (t < 0.14) {
        var k = t / 0.14;
        ctx.save(); ctx.strokeStyle = 'rgba(255,90,95,' + (0.9 - k * 0.9) + ')'; ctx.lineWidth = 3; ctx.lineCap = 'round';
        for (var i = 0; i < 8; i++) { var ang = i / 8 * TAU + 0.3, r1 = 40 + k * 26, r2 = r1 + 20; ctx.beginPath(); ctx.moveTo(st.x + Math.cos(ang) * r1, st.y + Math.sin(ang) * r1); ctx.lineTo(st.x + Math.cos(ang) * r2, st.y + Math.sin(ang) * r2); ctx.stroke(); }
        ctx.restore();
      }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, by = this.beltY;
      // 컨베이어 벨트
      ctx.save();
      rr(ctx, W * 0.02, by, W * 0.96, 34, 17);
      var bgr = ctx.createLinearGradient(0, by, 0, by + 34); bgr.addColorStop(0, '#2a3558'); bgr.addColorStop(1, '#141b33');
      ctx.fillStyle = bgr; ctx.fill(); ctx.strokeStyle = 'rgba(234,196,104,.3)'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.save(); rr(ctx, W * 0.02, by, W * 0.96, 34, 17); ctx.clip();
      var off = (this.beltT * 90) % 42;
      ctx.strokeStyle = 'rgba(234,196,104,.22)'; ctx.lineWidth = 8;
      for (var sx = -60 + off; sx < W + 60; sx += 42) { ctx.beginPath(); ctx.moveTo(sx, by + 36); ctx.lineTo(sx + 22, by - 2); ctx.stroke(); }
      ctx.restore();
      ctx.fillStyle = '#0b1122'; ctx.beginPath(); ctx.arc(W * 0.075, by + 17, 9, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.arc(W * 0.925, by + 17, 9, 0, TAU); ctx.fill();
      label(ctx, '검토 라인  →', W / 2, by + 17.5, 11.5, '#FFE7B0', 850, 'center');
      ctx.restore();
      // 서류들
      for (var i = 0; i < this.papers.length; i++) {
        var p = this.papers[i];
        ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot);
        if (p.state === 'live') {
          if (p.sx > 0) { var ww = Math.sin(p.t * 60) * p.sx * 8; ctx.translate(ww, 0); }
          this.drawPaper(ctx, p, p.w, p.h, p.label, p.good, true);
        } else {
          // 종이 반동: 찍힌 순간 아래로(=도장 방향) 납작 압축 → 바로 탄성 복원 → 튕겨 나감
          var tt = p.t, sy, sx, oy;
          if (tt < 0.05) { var q1 = tt / 0.05; sy = lerp(1, 0.74, q1); sx = lerp(1, 1.14, q1); oy = 7 * q1; }
          else if (tt < 0.16) { var q2 = (tt - 0.05) / 0.11, e2 = easeOut(q2); sy = lerp(0.74, 1.08, e2); sx = lerp(1.14, 0.97, e2); oy = 7 * (1 - q2); }
          else { var q3 = Math.min(1, (tt - 0.16) / 0.14); sy = lerp(1.08, 1, q3); sx = lerp(0.97, 1, q3); oy = 0; }
          ctx.translate(0, oy); ctx.scale(sx, sy);
          this.drawPaper(ctx, p, p.w, p.h, p.label, false, false);
          // 빨간 도장
          var pop = p.t < 0.1 ? lerp(2.0, 1, easeOut(p.t / 0.1)) : 1;
          ctx.save(); ctx.rotate(p.stampRot); ctx.scale(pop, pop);
          var sr = p.w * 0.31;
          ctx.strokeStyle = 'rgba(214,40,40,.9)'; ctx.fillStyle = 'rgba(214,40,40,.08)';
          ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(0, 0, sr, 0, TAU); ctx.fill(); ctx.stroke();
          ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(0, 0, sr * 0.8, 0, TAU); ctx.stroke();
          label(ctx, p.stamp, 0, 1, fitSize(ctx, p.stamp, sr * 1.35, 23, 900), 'rgba(214,40,40,.95)', 900, 'center');
          ctx.restore();
        }
        ctx.restore();
      }
      // 도장 쾅 → 압축 → 튕겨오름 (실제 도장 손잡이?)
      for (var si = 0; si < this.stamps.length; si++) this.drawStamp(ctx, this.stamps[si]);
      // 빈 곳 도장 자국
      for (var g = 0; g < this.ghosts.length; g++) {
        var gh = this.ghosts[g], a = clamp(1 - gh.t / 0.55, 0, 1);
        ctx.save(); ctx.globalAlpha = a * 0.9; ctx.translate(gh.x, gh.y); ctx.rotate(gh.rot);
        var sc = gh.t < 0.08 ? lerp(1.9, 1, easeOut(gh.t / 0.08)) : 1; ctx.scale(sc, sc);
        ctx.strokeStyle = '#FF5A5F'; ctx.lineWidth = 3.5; ctx.beginPath(); ctx.arc(0, 0, 24, 0, TAU); ctx.stroke();
        label(ctx, gh.text, 0, 1, 15, '#FF5A5F', 900, 'center');
        ctx.restore();
      }
      // 상단 정보
      ctx.save();
      rr(ctx, 10, 12, 110, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(255,90,95,.4)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '기각 ' + this.stamped + '건', 65, 26.5, 12, '#FFB3B5', 850, 'center');
      rr(ctx, W - 110, 12, 100, 28, 14); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,.16)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '놓침 ' + this.missed + '건', W - 60, 26.5, 12, '#cfd8e8', 850, 'center');
      ctx.restore();
      if (E.hits === 0) guidePill(ctx, W, H, '빨간 도장은 기각! 배당금·상한가는 통과!');
    }
  });

  /* ══════════════════════════════════════════════════════════════
     10) 🌪️ 악재 블랙홀 청소
     ══════════════════════════════════════════════════════════════ */
  var BAD_ITEMS = [
    { t: '-12%', c: '#60A5FA' }, { t: '악재', c: '#F87171' }, { t: '루머', c: '#A78BFA' }, { t: '스팸', c: '#FBBF24' },
    { t: '폭락', c: '#60A5FA' }, { t: '상폐', c: '#F87171' }, { t: '공매도', c: '#A78BFA' }, { t: '손절', c: '#FB923C' },
    { t: '-7%', c: '#60A5FA' }, { t: '급락', c: '#60A5FA' }, { t: '물림', c: '#FB923C' }, { t: '악재', c: '#F87171' }
  ];
  defineGame({
    key: 'g10', emoji: '🌪️', title: '악재 블랙홀 청소', card: '블랙홀을 끌어 악재·스팸 싹 빨아들이기!', accent: '#8B5CF6',
    comboWindow: 1.4, tiers: [600, 1700],
    titles: ['먼지 청소부', '악재 흡입기', '블랙홀 청소 대장'],
    init: function (E) {
      this.layout(E);
      this.hole = { x: E.W / 2, y: E.H * 0.52, tx: E.W / 2, ty: E.H * 0.52, r: Math.min(36, E.W * 0.09), rot: 0 };
      this.items = []; this.gauge = 0; this.level = 1; this.burstT = 0; this.dragging = false; this.cleared = 0; this.blink = 0;
      this.spawnT = 0.4; this.pending = 0; this.itemSeq = 0;
      this.spawnWave(E);
    },
    resize: function (E) { this.layout(E); },
    layout: function (E) { this.R = Math.min(120, E.W * 0.3); },
    spawnWave: function (E) {
      var target = Math.min(30, 16 + this.level * 2), guard = 0;
      while (this.items.length < target && guard++ < 300) {
        var x = rand(36, E.W - 36), y = rand(E.H * 0.2, E.H - 70);
        if (Math.hypot(x - this.hole.x, y - this.hole.y) < 135) continue;
        this.items.push(this.makeItem(x, y));
      }
    },
    makeItem: function (x, y) {
      var d = pick(BAD_ITEMS), size = rand(13, 16);
      return { id: ++this.itemSeq, x: x, y: y, vx: rand(-55, 55), vy: rand(-55, 55), t: d.t, c: d.c, size: size, w: Math.max(46, d.t.length * size * 1.05 + 18), h: size * 2.25, rot: rand(-0.15, 0.15), vr: rand(-0.8, 0.8), age: 0 };
    },
    down: function (E, x, y) { this.dragging = true; this.hole.tx = x; this.hole.ty = y; },
    move: function (E, x, y) { if (!this.dragging) return; this.hole.tx = x; this.hole.ty = y; },
    up: function (E, x, y) { this.dragging = false; },
    consume: function (E, it, idx) {
      this.items.splice(idx, 1);
      E.regHit(); var pts = Math.round(20 * E.mult()); E.addScore(pts);
      this.gauge = Math.min(100, this.gauge + 100 / (16 + this.level * 2));
      AudioFX.suck(1 + Math.min(1.2, E.combo * 0.035));
      E.parts.ring(this.hole.x, this.hole.y, it.c, 46 + Math.random() * 18, 0.28, 3);
      E.parts.dots(it.x, it.y, 4, [it.c, '#FFFFFF'], { max: 120, size: 1.5, life: 0.22 });
      if (Math.random() < 0.4) E.parts.text(it.x, it.y - 12, '+' + pts, '#E9D5FF', 16, { life: 0.5, vy: -70 });
      vibrate(6);
      if (this.gauge >= 100) { this.burst(E); return true; }
      return false;
    },
    burst: function (E) {
      this.gauge = 100; this.burstT = 0.6; this.cleared++;
      var bonus = 500 * this.level; E.addScore(bonus);
      var W = E.W, H = E.H;
      E.parts.text(W / 2, H * 0.4, '💥 대폭발! +' + bonus, '#FFE7B0', 32, { life: 1.2, vy: -44 });
      E.parts.ring(W / 2, H * 0.5, '#FFE7B0', Math.max(W, H) * 0.75, 0.6, 10);
      E.parts.ring(W / 2, H * 0.5, '#A78BFA', Math.max(W, H) * 0.55, 0.5, 8);
      E.parts.confetti(W / 2, H * 0.5, 44, ['#FFE7B0', '#EAC468', '#A78BFA', '#8FD3FF', '#FFFFFF'], { max: 680 });
      E.parts.sparks(W / 2, H * 0.5, 34, ['#FFE7B0', '#FFFFFF', '#A78BFA'], { max: 680 });
      E.flashAdd('#FFE7B0', 0.45); E.shakeAdd(16); E.hitstopFor(0.09); AudioFX.boom(); AudioFX.fanfare(); vibrate([25, 45, 70]);
      for (var i = 0; i < this.items.length; i++) { var it = this.items[i]; E.parts.dots(it.x, it.y, 5, [it.c, '#FFFFFF'], { max: 260 }); }
      /* 대폭발 순간 0ms 다음 웨이브 — 쓸어버린 직후에도 빈 화면 없이 바로 다음 악재들이 흡입 대상으로 깔린다 */
      this.items = []; this.level++; this.gauge = 0; this.pending = 0;
      this.spawnWave(E);
    },
    update: function (E, dt) {
      var h = this.hole, W = E.W, H = E.H;
      h.rot += dt * 3.2; this.blink += dt;
      h.x += (h.tx - h.x) * Math.min(1, dt * 15); h.y += (h.ty - h.y) * Math.min(1, dt * 15);
      if (this.burstT > 0) this.burstT -= dt;
      if (this.pending > 0) { this.pending -= dt; if (this.pending <= 0) this.spawnWave(E); }
      else {
        this.spawnT -= dt;
        var target = Math.min(30, 16 + this.level * 2);
        if (this.spawnT <= 0 && this.items.length < target) {
          var sx = rand(36, W - 36), sy = rand(H * 0.2, H - 70);
          if (Math.hypot(sx - h.x, sy - h.y) > 140) { this.items.push(this.makeItem(sx, sy)); this.spawnT = rand(0.28, 0.72); }
        }
      }
      var R = this.R + Math.min(26, this.gauge * 0.25) + this.level * 3;
      for (var i = this.items.length - 1; i >= 0; i--) {
        var it = this.items[i]; it.age += dt;
        var dx = h.x - it.x, dy = h.y - it.y, d = Math.hypot(dx, dy) || 0.01;
        if (d < R) {
          var pull = 1 - d / R, acc = 1700 * pull * pull + 380, ux = dx / d, uy = dy / d;
          it.vx += (ux * acc - uy * acc * 0.62) * dt; it.vy += (uy * acc + ux * acc * 0.62) * dt;
        } else { it.vx *= (1 - 0.2 * dt); it.vy *= (1 - 0.2 * dt); }
        var sp = Math.hypot(it.vx, it.vy); if (sp > 900) { it.vx = it.vx / sp * 900; it.vy = it.vy / sp * 900; }
        it.x += it.vx * dt; it.y += it.vy * dt;
        var dx2 = h.x - it.x, dy2 = h.y - it.y, d2 = Math.hypot(dx2, dy2) || 0.01;
        var pullNow = d2 < R ? 1 - d2 / R : 0;
        if (d2 < R) {
          // 블랙홀 흡입: 바깥 방향 반경 속도는 즉시 제거(바깥 튕김 0), 접선(나선) 성분은 남기되 서서히 마찰로 줄여
          // 나선을 그리며 빨려 들어가도록 안쪽 반경 속도를 보장한다
          var ux3 = dx2 / d2, uy3 = dy2 / d2;
          var vrN = it.vx * ux3 + it.vy * uy3;
          var tvx = it.vx - ux3 * vrN, tvy = it.vy - uy3 * vrN;
          if (vrN < 0) vrN = 0;
          var dampT = Math.exp(-1.8 * dt); tvx *= dampT; tvy *= dampT;
          var minIn = 40 + 300 * pullNow;
          if (vrN < minIn) vrN = minIn;
          it.vx = ux3 * vrN + tvx; it.vy = uy3 * vrN + tvy;
          it.rot += (it.vr - pullNow * 9) * dt;   // 블랙홀 나선 방향으로 회전 가속
          it.scale = clamp(0.3 + 0.7 * (d2 - h.r * 0.72) / Math.max(1, R - h.r * 0.72), 0.3, 1);
          if (it.x < 20) it.x = 20; if (it.x > W - 20) it.x = W - 20;
          if (it.y < 60) it.y = 60; if (it.y > H - 22) it.y = H - 22;
        } else {
          it.rot += it.vr * dt; it.scale = 1;
          if (it.x < 24 && it.vx < 0) it.vx = Math.abs(it.vx);
          if (it.x > W - 24 && it.vx > 0) it.vx = -Math.abs(it.vx);
          if (it.y < 64 && it.vy < 0) it.vy = Math.abs(it.vy);
          if (it.y > H - 26 && it.vy > 0) it.vy = -Math.abs(it.vy);
        }
        if (d2 < h.r * 0.72) {
          if (this.consume(E, it, i)) break;   // 대폭발로 items가 새 배열로 교체된 경우 루프 종료
        }
      }
    },
    draw: function (E, ctx) {
      var W = E.W, H = E.H, h = this.hole;
      var R = this.R + Math.min(26, this.gauge * 0.25) + this.level * 3;
      // 흡입 반경 글로우
      glowDot(ctx, h.x, h.y, R * 1.05, '#8B5CF6', 0.16);
      ctx.save(); ctx.setLineDash([4, 8]); ctx.strokeStyle = 'rgba(167,139,250,.22)'; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(h.x, h.y, R, 0, TAU); ctx.stroke(); ctx.restore();
      // 악재 아이템들
      for (var i = 0; i < this.items.length; i++) {
        var it = this.items[i];
        var d = Math.hypot(h.x - it.x, h.y - it.y);
        var al = clamp((d - h.r * 0.5) / (h.r * 1.2), 0.15, 1);
        ctx.save(); ctx.globalAlpha = al;
        ctx.translate(it.x, it.y); ctx.rotate(it.rot + Math.sin(E.t * 2 + it.age * 3) * 0.06);
        var sc = it.scale === undefined ? 1 : it.scale;
        if (sc !== 1) ctx.scale(sc, sc);
        var w = it.w, hh = it.h;
        ctx.shadowColor = it.c; ctx.shadowBlur = 10;
        rr(ctx, -w / 2, -hh / 2, w, hh, hh / 2); ctx.fillStyle = 'rgba(10,14,30,.9)'; ctx.fill();
        ctx.shadowBlur = 0; ctx.strokeStyle = hexA(it.c, 0.85); ctx.lineWidth = 1.6; ctx.stroke();
        label(ctx, it.t, 0, 0.5, fitSize(ctx, it.t, w - 12, it.size, 850), it.c, 850, 'center');
        ctx.restore();
      }
      // 블랙홀 소용돌이
      ctx.save(); ctx.translate(h.x, h.y); ctx.rotate(h.rot);
      for (var k = 0; k < 4; k++) {
        var rad = h.r * (1.25 + k * 0.42), a0 = k * 0.9;
        ctx.strokeStyle = hexA(k % 2 ? '#A78BFA' : '#EAC468', 0.45 - k * 0.07);
        ctx.lineWidth = 4.5 - k * 0.6; ctx.lineCap = 'round';
        ctx.shadowColor = '#8B5CF6'; ctx.shadowBlur = 14;
        ctx.beginPath(); ctx.arc(0, 0, rad, a0, a0 + 1.55); ctx.stroke();
      }
      ctx.restore();
      // 블랙홀 코어
      var cg = ctx.createRadialGradient(h.x, h.y, 2, h.x, h.y, h.r);
      cg.addColorStop(0, '#000000'); cg.addColorStop(0.62, '#12071f'); cg.addColorStop(1, '#3b1d6e');
      ctx.beginPath(); ctx.arc(h.x, h.y, h.r, 0, TAU); ctx.fillStyle = cg; ctx.fill();
      ctx.save(); ctx.shadowColor = '#8B5CF6'; ctx.shadowBlur = 22;
      ctx.strokeStyle = 'rgba(167,139,250,.6)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(h.x, h.y, h.r + 10, 0, TAU); ctx.stroke(); ctx.restore();
      ctx.strokeStyle = 'rgba(234,196,104,.9)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(h.x, h.y, h.r + 2, 0, TAU); ctx.stroke();
      // 귀여운 눈
      var blink = (this.blink % 3.4) < 0.14;
      if (!blink) {
        ctx.fillStyle = '#FFE7B0';
        ctx.beginPath(); ctx.arc(h.x - h.r * 0.32, h.y - h.r * 0.06, h.r * 0.15, 0, TAU); ctx.fill();
        ctx.beginPath(); ctx.arc(h.x + h.r * 0.32, h.y - h.r * 0.06, h.r * 0.15, 0, TAU); ctx.fill();
      } else {
        ctx.strokeStyle = '#FFE7B0'; ctx.lineWidth = 2.5; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(h.x - h.r * 0.46, h.y - h.r * 0.06); ctx.lineTo(h.x - h.r * 0.18, h.y - h.r * 0.06); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(h.x + h.r * 0.18, h.y - h.r * 0.06); ctx.lineTo(h.x + h.r * 0.46, h.y - h.r * 0.06); ctx.stroke();
      }
      // 청소 게이지
      var gw = W * 0.6, gx = (W - gw) / 2, gy = 16, gh = 18;
      rr(ctx, gx - 3, gy - 3, gw + 6, gh + 6, 12); ctx.fillStyle = 'rgba(5,9,20,.8)'; ctx.fill();
      ctx.strokeStyle = 'rgba(167,139,250,.5)'; ctx.lineWidth = 1.5; ctx.stroke();
      if (this.gauge > 1) {
        var fw = Math.max(8, (gw) * this.gauge / 100);
        rr(ctx, gx, gy, fw, gh, 9);
        var gg = ctx.createLinearGradient(gx, 0, gx + gw, 0); gg.addColorStop(0, '#8B5CF6'); gg.addColorStop(0.6, '#C4B5FD'); gg.addColorStop(1, '#FFE7B0');
        ctx.fillStyle = gg; ctx.fill();
      }
      if (this.gauge >= 80) { ctx.save(); ctx.shadowColor = '#FFE7B0'; ctx.shadowBlur = 14; ctx.strokeStyle = 'rgba(255,231,176,.8)'; ctx.lineWidth = 2; rr(ctx, gx, gy, gw, gh, 9); ctx.stroke(); ctx.restore(); }
      label(ctx, '청소 게이지 ' + Math.round(this.gauge) + '%', W / 2, gy + gh / 2 + 0.5, 11.5, '#FFFFFF', 850, 'center', 3);
      // 좌우 정보
      ctx.save();
      rr(ctx, 10, 46, 78, 26, 13); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(167,139,250,.4)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, 'Lv.' + this.level, 49, 59.5, 12, '#E9D5FF', 850, 'center');
      rr(ctx, W - 102, 46, 92, 26, 13); ctx.fillStyle = 'rgba(7,12,24,.72)'; ctx.fill(); ctx.strokeStyle = 'rgba(167,139,250,.4)'; ctx.lineWidth = 1; ctx.stroke();
      label(ctx, '대청소 ' + this.cleared + '회', W - 56, 59.5, 12, '#E9D5FF', 850, 'center');
      ctx.restore();
      if (E.hits === 0) guidePill(ctx, W, H, '👆 손가락으로 블랙홀을 끌어 악재·스팸을 빨아들이세요!');
    }
  });
  /* ══════════════════════════════════════════════════════════════
     UI — 허브(2×5 그리드) · 플레이 스테이지 · 공유 카드 오버레이
     ══════════════════════════════════════════════════════════════ */
  var CSS = [
    '.mls-backdrop{position:fixed;inset:0;z-index:190;background:rgba(3,6,14,.76);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);opacity:0;pointer-events:none;transition:opacity .22s ease;}',
    '.mls-backdrop.on{opacity:1;pointer-events:auto;}',
    '.mls-wrap{position:fixed;inset:0;z-index:192;display:flex;align-items:center;justify-content:center;pointer-events:none;}',
    '.mls-wrap.on{pointer-events:auto;}',
    '.mls-panel{position:relative;width:100%;max-width:520px;height:100vh;height:100dvh;max-height:100vh;max-height:100dvh;display:flex;flex-direction:column;background:linear-gradient(180deg,#0f1933 0%,#0D1528 42%,#080e1c 100%);color:#f4ecd8;font-family:' + FONT + ';overflow:hidden;opacity:0;transform:translateY(16px) scale(.985);transition:transform .24s ease,opacity .2s ease;box-shadow:0 30px 80px rgba(0,0,0,.62);-webkit-font-smoothing:antialiased;}',
    '.mls-panel,.mls-panel *{box-sizing:border-box;}',
    '.mls-panel button{font-family:inherit;-webkit-tap-highlight-color:transparent;cursor:pointer;appearance:none;-webkit-appearance:none;}',
    '.mls-wrap.on .mls-panel{opacity:1;transform:none;}',
    '@media (min-width:640px) and (min-height:620px){.mls-wrap{padding:18px;}.mls-panel{height:min(92vh,920px);height:min(92dvh,920px);border-radius:24px;border:1px solid rgba(234,196,104,.3);}}',
    /* 헤더 */
    '.mls-hd{display:flex;align-items:center;gap:6px;padding:8px 10px;min-height:50px;flex:0 0 auto;border-bottom:1px solid rgba(255,255,255,.07);background:rgba(8,13,26,.72);}',
    '.mls-hd-title{flex:1 1 auto;display:flex;align-items:center;gap:6px;min-width:0;}',
    '.mls-hd-title span{font-size:18px;line-height:1;}',
    '.mls-hd-title b{font-size:15px;font-weight:850;color:#fff3d6;letter-spacing:-.4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mls-hd-acts{display:flex;gap:6px;flex:0 0 auto;}',
    '.mls-hbtn{height:34px;min-width:34px;padding:0 10px;border-radius:10px!important;border:1px solid rgba(255,255,255,.13)!important;background:rgba(255,255,255,.06)!important;color:#e8edf7!important;font-size:12.5px;font-weight:800;letter-spacing:-.2px;display:inline-flex;align-items:center;justify-content:center;gap:4px;line-height:1;white-space:nowrap;}',
    '.mls-hbtn:active{transform:scale(.95);}',
    '.mls-hbtn[hidden]{display:none!important;}',
    '.mls-hbtn.mls-off{opacity:.55;}',
    /* 허브 */
    '.mls-hub{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior:auto;padding:10px 12px 8px;-webkit-overflow-scrolling:touch;}',
    '.mls-hub[hidden]{display:none!important;}',
    '.mls-hub::-webkit-scrollbar{width:5px;}',
    '.mls-hub::-webkit-scrollbar-thumb{background:rgba(234,196,104,.3);border-radius:4px;}',
    '.mls-hero{position:relative;border-radius:16px;padding:11px 13px 10px;background:linear-gradient(135deg,rgba(234,196,104,.17),rgba(77,155,255,.09) 55%,rgba(255,255,255,.02));border:1px solid rgba(234,196,104,.34);margin-bottom:9px;overflow:hidden;}',
    '.mls-hero:after{content:"";position:absolute;right:-34px;top:-44px;width:150px;height:150px;border-radius:50%;background:radial-gradient(circle,rgba(234,196,104,.26),transparent 70%);pointer-events:none;}',
    '.mls-hero-badge{display:inline-flex;align-items:center;gap:5px;height:23px;padding:0 10px;border-radius:999px;background:linear-gradient(135deg,#ffe7b0,#EAC468);color:#1a1206;font-size:11px;font-weight:900;letter-spacing:-.2px;}',
    '.mls-hero h2{margin:7px 0 0;font-size:18px;line-height:1.26;font-weight:900;letter-spacing:-.65px;color:#fff6e2;}',
    '.mls-hero p{margin:4px 0 0;font-size:11px;font-weight:600;line-height:1.45;color:#a8b4c9;letter-spacing:-.25px;}',
    '.mls-hero-stats{display:flex;gap:6px;margin-top:8px;position:relative;z-index:1;}',
    '.mls-hero-stats>div{flex:1 1 0;border-radius:10px;background:rgba(6,10,20,.52);border:1px solid rgba(255,255,255,.07);padding:5px 4px 5px;text-align:center;min-width:0;}',
    '.mls-hero-stats b{display:block;font-size:15px;font-weight:900;color:#ffe7b0;font-variant-numeric:tabular-nums;line-height:1.15;}',
    '.mls-hero-stats span{display:block;margin-top:1px;font-size:9.5px;font-weight:700;color:#8e9bb0;letter-spacing:-.2px;white-space:nowrap;}',
    '.mls-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;}',
    '.mls-card{position:relative;display:flex;flex-direction:column;align-items:flex-start;text-align:left;min-height:98px;padding:8px 10px 8px 12px;border-radius:14px;background:linear-gradient(165deg,rgba(255,255,255,.08),rgba(255,255,255,.022));border:1px solid rgba(255,255,255,.1);overflow:hidden;transition:transform .1s ease,border-color .15s ease;color:#f4ecd8;}',
    '.mls-card:before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--acc,#EAC468);opacity:.9;pointer-events:none;}',
    '.mls-card:after{content:"";position:absolute;right:-34px;top:-34px;width:98px;height:98px;border-radius:50%;background:radial-gradient(circle,var(--acc,#EAC468) 0%,transparent 70%);opacity:.18;pointer-events:none;}',
    '.mls-card:hover{border-color:rgba(234,196,104,.48);}',
    '.mls-card:active{transform:scale(.972);}',
    '.mls-card:focus-visible{outline:2px solid #EAC468;outline-offset:2px;}',
    '.mls-card-top{display:flex;align-items:center;justify-content:space-between;gap:4px;width:100%;margin-bottom:4px;position:relative;z-index:1;}',
    '.mls-card-ico{font-size:24px;line-height:1;}',
    '.mls-card-best{font-size:9.5px;font-weight:800;letter-spacing:-.2px;color:#8E9BB0;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:999px;padding:2px 7px;white-space:nowrap;font-variant-numeric:tabular-nums;}',
    '.mls-card-best.has{color:#1a1206;background:linear-gradient(135deg,#FFE7B0,#EAC468);border-color:rgba(255,231,176,.7);}',
    '.mls-card-t{position:relative;z-index:1;font-size:13px;font-weight:850;letter-spacing:-.35px;color:#FFF6E2;line-height:1.25;white-space:nowrap;max-width:100%;overflow:hidden;text-overflow:ellipsis;}',
    '.mls-card-d{position:relative;z-index:1;margin-top:3px;font-size:10.5px;font-weight:600;line-height:1.4;color:#98a6be;letter-spacing:-.25px;word-break:keep-all;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;}',
    '.mls-foot{flex:0 0 auto;text-align:center;padding:11px 0 4px;}',
    '.mls-brand{font-size:13.5px;font-weight:900;color:#EAC468;letter-spacing:.2px;text-shadow:0 0 10px rgba(234,196,104,.28);}',
    '.mls-search{margin-top:2px;font-size:10.5px;font-weight:700;color:#98a6be;letter-spacing:-.2px;}',
    /* 스테이지 */
    '.mls-stage{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;}',
    '.mls-stage[hidden]{display:none!important;}',
    '.mls-hud{display:flex;gap:6px;padding:8px 10px 6px;flex:0 0 auto;}',
    '.mls-hcell{flex:1 1 0;min-width:0;border-radius:11px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.08);padding:4px 6px 5px;text-align:center;}',
    '.mls-hcell span{display:block;font-size:9.5px;font-weight:700;color:#8E9BB0;letter-spacing:-.1px;line-height:1.2;white-space:nowrap;}',
    '.mls-hcell b{display:block;margin-top:1px;font-size:16.5px;font-weight:900;color:#FFE7B0;line-height:1.15;font-variant-numeric:tabular-nums;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mls-combo.hot{border-color:rgba(255,154,156,.6);background:rgba(255,90,95,.12);animation:mlsPulse .5s ease-in-out infinite alternate;}',
    '.mls-combo.hot b{color:#FF9A9C;}',
    '.mls-time.warn{border-color:rgba(255,90,95,.6);}',
    '.mls-time.warn b{color:#FF5A5F;}',
    '@keyframes mlsPulse{from{transform:scale(1);}to{transform:scale(1.045);}}',
    '.mls-canvas-wrap{flex:1 1 auto;min-height:0;position:relative;background:#0a1020;overflow:hidden;}',
    '.mls-canvas{display:block;width:100%;height:100%;touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;cursor:crosshair;}',
    '.mls-toolbar{flex:0 0 auto;display:flex;gap:6px;padding:6px 10px calc(8px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(255,255,255,.07);background:rgba(8,13,26,.82);}',
    '.mls-tbtn{flex:1 1 0;height:40px;padding:0 8px;border-radius:12px!important;border:1px solid rgba(255,255,255,.12)!important;background:rgba(255,255,255,.055)!important;color:#dbe3f2!important;font-size:12.5px;font-weight:850;letter-spacing:-.3px;white-space:nowrap;display:inline-flex;align-items:center;justify-content:center;gap:4px;transition:transform .1s ease;}',
    '.mls-tbtn:active{transform:scale(.97);}',
    '.mls-tbtn[hidden]{display:none!important;}',
    '.mls-tbtn.mls-gold,.mls-tbtn.mls-on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#EAC468 55%,#d9a93a)!important;border-color:rgba(255,231,176,.7)!important;box-shadow:0 6px 16px rgba(234,196,104,.24);}',
    /* 공유 오버레이 */
    '.mls-share{position:absolute;inset:0;z-index:42;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.975),rgba(5,9,18,.995));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);padding:12px 14px calc(14px + env(safe-area-inset-bottom,0px));overflow:hidden;}',
    '.mls-share[hidden]{display:none!important;}',
    '.mls-share-hd{display:flex;align-items:center;gap:8px;flex:0 0 auto;padding:2px 2px 10px;}',
    '.mls-share-hd b{flex:1 1 auto;font-size:15px;font-weight:850;color:#fff3d6;letter-spacing:-.4px;}',
    '.mls-share-prev{flex:1 1 auto;min-height:0;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:2px 0;}',
    '.mls-share-prev img{max-width:100%;max-height:100%;width:auto;height:auto;border-radius:14px;box-shadow:0 18px 44px rgba(0,0,0,.55),0 0 0 1px rgba(234,196,104,.32);object-fit:contain;display:block;}',
    '.mls-share-meta{margin:8px 0 0;text-align:center;font-size:10.5px;font-weight:700;color:#8e9bb0;letter-spacing:-.15px;flex:0 0 auto;}',
    '.mls-share-acts{display:flex;flex-direction:column;gap:7px;margin-top:9px;flex:0 0 auto;}',
    '.mls-sbtn{height:46px;border-radius:13px;display:flex;align-items:center;justify-content:center;gap:5px;font-size:13.5px;font-weight:850;letter-spacing:-.3px;text-decoration:none!important;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.06);color:#dbe3f2!important;cursor:pointer;}',
    '.mls-sbtn.mls-gold{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#EAC468 55%,#d9a93a)!important;border-color:rgba(255,231,176,.72)!important;box-shadow:0 8px 22px rgba(234,196,104,.26);}',
    '.mls-sbtn:active{transform:scale(.98);}',
    '.mls-share-hint{margin:8px 0 0;text-align:center;font-size:10.5px;font-weight:650;color:#7d8aa0;line-height:1.5;flex:0 0 auto;}',
    '.mls-spin{width:34px;height:34px;border-radius:50%;border:3px solid rgba(234,196,104,.25);border-top-color:#EAC468;animation:mlsSpin .8s linear infinite;}',
    '@keyframes mlsSpin{to{transform:rotate(360deg);}}',
    /* 토스트 */
    '.mls-toast{position:absolute;left:50%;bottom:96px;z-index:45;transform:translate(-50%,10px);max-width:86%;padding:9px 14px;border-radius:12px;background:rgba(238,242,249,.96);color:#0b1120;font-size:12px;font-weight:750;letter-spacing:-.2px;text-align:center;opacity:0;pointer-events:none;transition:opacity .18s,transform .18s;box-shadow:0 10px 28px rgba(0,0,0,.45);}',
    '.mls-toast.on{opacity:1;transform:translate(-50%,0);}',
    '@media (prefers-reduced-motion: reduce){.mls-panel,.mls-panel *{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;}}',
    '@media (max-width:359px){.mls-hero h2{font-size:16px;}.mls-card-t{font-size:12px;}.mls-card-d{font-size:10px;}.mls-hbtn{padding:0 8px;}}'
  ].join('\n');

  var cssDone = false;
  function injectCSS() {
    if (cssDone) return; cssDone = true;
    try {
      if (document.getElementById('mls-style')) return;
      var s = document.createElement('style'); s.id = 'mls-style'; s.textContent = CSS;
      (document.head || document.documentElement).appendChild(s);
    } catch (_) {}
  }

  var els = {};
  var ui = { built: false, open: false, view: 'hub', shareOpen: false, lastFocus: null };
  var hudCache = {};
  var toastT = 0;

  function toast(msg) {
    if (!els.toast) return;
    els.toast.textContent = msg; els.toast.classList.add('on');
    if (toastT) clearTimeout(toastT);
    toastT = setTimeout(function () { els.toast.classList.remove('on'); toastT = 0; }, 1700);
  }

  function buildGrid() {
    var html = '';
    for (var i = 0; i < GAMES.length; i++) {
      var g = GAMES[i];
      html += '<button type="button" class="mls-card" data-key="' + g.key + '" style="--acc:' + g.accent + '">'
        + '<div class="mls-card-top"><span class="mls-card-ico">' + g.emoji + '</span><span class="mls-card-best" data-best="' + g.key + '">도전!</span></div>'
        + '<b class="mls-card-t">' + g.title + '</b>'
        + '<span class="mls-card-d">' + g.card + '</span>'
        + '</button>';
    }
    els.grid.innerHTML = html;
  }

  function refreshHub() {
    if (!ui.built) return;
    var played = 0;
    for (var i = 0; i < GAMES.length; i++) {
      var g = GAMES[i];
      if (state.played[g.key]) played++;
      var best = state.best[g.key] || 0;
      var chip = els.grid.querySelector('[data-best="' + g.key + '"]');
      if (chip) {
        chip.textContent = best > 0 ? '최고 ' + fmt(best) : '도전!';
        chip.classList.toggle('has', best > 0);
      }
    }
    els.totalHits.textContent = fmt(state.hits);
    els.playedCnt.textContent = played + '/' + GAMES.length;
    els.totalScore.textContent = fmt(state.totalScore);
  }

  function updateMuteBtn() {
    if (!els.mute) return;
    els.mute.textContent = state.muted ? '🔇' : '🔊';
    els.mute.classList.toggle('mls-off', state.muted);
    els.mute.setAttribute('aria-label', state.muted ? '음소거 해제' : '음소거');
  }

  function updateModeBtn() {
    if (!els.mode) return;
    var g = E.game;
    if (!g || !g.modes) { els.mode.hidden = true; return; }
    els.mode.hidden = false;
    els.mode.textContent = E.relax ? '♾ 무제한' : '⏱ 30초';
    els.mode.classList.toggle('mls-on', E.relax);
  }

  function setText(el, v) {
    if (!el) return;
    if (hudCache[el.id] !== v) { hudCache[el.id] = v; el.textContent = v; }
  }
  function syncHUD() {
    if (!ui.built || ui.view !== 'game' || !E.game) return;
    setText(els.score, fmt(E.score));
    setText(els.combo, 'x' + E.combo);
    if (els.comboBox) els.comboBox.classList.toggle('hot', E.combo >= 5);
    var tl = '최고 기록', tv = fmt(Math.max(state.best[E.game.key] || 0, E.score)), warn = false;
    if (E.duration > 0 && !E.relax) {
      tl = '남은 시간';
      if (E.timerStarted) { tv = Math.max(0, E.timeLeft).toFixed(1); warn = E.timeLeft <= 5 && !E.ended; }
      else tv = E.duration.toFixed(0) + '초';
    }
    setText(els.timeLabel, tl); setText(els.time, tv);
    if (els.timeBox) els.timeBox.classList.toggle('warn', warn);
  }

  function startGame(key) {
    var g = gameByKey(key); if (!g) return;
    ui.view = 'game';
    els.hub.hidden = true; els.stage.hidden = false;
    els.back.hidden = false;
    els.hdIcon.textContent = g.emoji; els.hdTitle.textContent = g.title;
    els.share.hidden = true; ui.shareOpen = false;
    hudCache = {};
    resizeCanvas();
    engReset(key);
    resizeCanvas();
    updateModeBtn();
    startLoop();
    syncHUD();
  }

  function goHub() {
    stopLoop();
    ui.view = 'hub';
    els.stage.hidden = true; els.hub.hidden = false;
    els.back.hidden = true;
    els.hdIcon.textContent = '🥊'; els.hdTitle.textContent = '스트레스 풀기';
    els.share.hidden = true; ui.shareOpen = false;
    saveState();
    refreshHub();
    try { els.hub.scrollTop = 0; } catch (_) {}
  }

  function open(opts) {
    buildUI();
    if (!ui.open) ui.lastFocus = document.activeElement;
    ui.open = true;
    els.backdrop.classList.add('on'); els.wrap.classList.add('on');
    AudioFX.resume();
    updateMuteBtn();
    refreshHub();
    if (opts && opts.game) startGame(opts.game); else goHub();
    try { els.close.focus({ preventScroll: true }); } catch (_) {}
  }
  function close() {
    if (!ui.open) return;
    stopLoop(); saveState();
    ui.open = false; ui.view = 'hub';
    els.backdrop.classList.remove('on'); els.wrap.classList.remove('on');
    els.share.hidden = true; ui.shareOpen = false;
    els.stage.hidden = true; els.hub.hidden = false; els.back.hidden = true;
    if (ui.lastFocus && ui.lastFocus.focus) { try { ui.lastFocus.focus({ preventScroll: true }); } catch (_) {} }
  }
  function isOpen() { return !!ui.open; }
  function openGame(key) {
    if (!ui.open) { open({ game: key }); return; }
    startGame(key);
  }
  function restartGame() { if (E.game) startGame(E.game.key); }
  function toggleMode() {
    if (!E.game || !E.game.modes) return;
    E.relax = !E.relax;
    startGame(E.game.key);
  }
  function toggleMute() {
    state.muted = !state.muted;
    AudioFX.setMuted(state.muted);
    updateMuteBtn(); saveState();
    toast(state.muted ? '🔇 소리를 껐어요' : '🔊 소리를 켰어요');
  }

  function openShare() {
    if (!ui.built) return;
    var key = (ui.view === 'game' && E.game) ? E.game.key : (state.lastGame || GAMES[0].key);
    var opts = (ui.view === 'game' && E.game) ? { score: E.score, combo: E.bestCombo, hits: E.hits } : {};
    ui.shareOpen = true;
    els.share.hidden = false;
    els.sharePrev.innerHTML = '<div class="mls-spin"></div>';
    els.shareMeta.textContent = '공유 카드를 만드는 중…';
    els.shareSave.style.pointerEvents = 'none'; els.shareSave.style.opacity = '.55';
    els.shareSave.setAttribute('href', '#'); els.shareSave.setAttribute('data-ready', '0');
    buildShareCard(key, opts).then(function (out) {
      if (!ui.shareOpen) return;
      els.sharePrev.innerHTML = '';
      var img = new Image(); img.alt = '스트레스 풀기 공유 카드'; img.src = out.dataUrl;
      els.sharePrev.appendChild(img);
      els.shareSave.setAttribute('href', out.dataUrl);
      els.shareSave.setAttribute('download', out.name);
      els.shareSave.style.pointerEvents = ''; els.shareSave.style.opacity = '';
      els.shareSave.setAttribute('data-ready', '1');
      els.shareMeta.textContent = '1080×1350 PNG · ' + out.gameTitle + ' · ' + fmt(out.score) + '점 · 칭호 "' + out.title + '"';
    }).catch(function (err) {
      console.error(err);
      els.shareMeta.textContent = '공유 카드를 만들지 못했어요. 다시 시도해 주세요.';
    });
  }
  function closeShare() { ui.shareOpen = false; els.share.hidden = true; els.shareSave.setAttribute('data-ready', '0'); }

  function onKeyDown(e) {
    if (!ui.open) return;
    if (e.key === 'Escape') {
      if (ui.shareOpen) { closeShare(); e.preventDefault(); }
      else if (ui.view === 'game') { goHub(); e.preventDefault(); }
      else { close(); e.preventDefault(); }
    }
  }

  function buildUI() {
    if (ui.built) return;
    injectCSS();
    var host = document.createElement('div');
    host.id = 'mlsRoot';
    host.innerHTML = [
      '<div class="mls-backdrop" id="mlsBackdrop"></div>',
      '<div class="mls-wrap" id="mlsWrap" role="dialog" aria-modal="true" aria-label="스트레스 풀기">',
        '<div class="mls-panel" id="mlsPanel">',
          '<header class="mls-hd">',
            '<button type="button" class="mls-hbtn" id="mlsBack" hidden>← 허브</button>',
            '<div class="mls-hd-title"><span id="mlsHdIcon">🥊</span><b id="mlsHdTitle">스트레스 풀기</b></div>',
            '<div class="mls-hd-acts">',
              '<button type="button" class="mls-hbtn" id="mlsMute" aria-label="음소거" title="음소거">🔊</button>',
              '<button type="button" class="mls-hbtn" id="mlsClose" aria-label="닫기" title="닫기">✕</button>',
            '</div>',
          '</header>',
          '<section class="mls-hub" id="mlsHub">',
            '<div class="mls-hero">',
              '<span class="mls-hero-badge">🥊 스트레스 풀기 · 10종</span>',
              '<h2>오늘의 스트레스,<br>여기서 다 부숴버려요!</h2>',
              '<p>주식·코인·직장 스트레스 사물만 모았어요. 안전하게, 찰지게!</p>',
              '<div class="mls-hero-stats">',
                '<div><b id="mlsTotalHits">0</b><span>총 해소 타격</span></div>',
                '<div><b id="mlsPlayedCnt">0/10</b><span>도전한 게임</span></div>',
                '<div><b id="mlsTotalScore">0</b><span>누적 점수</span></div>',
              '</div>',
            '</div>',
            '<div class="mls-grid" id="mlsGrid"></div>',
            '<footer class="mls-foot">',
              '<div class="mls-brand">marketlive.kr</div>',
              '<div class="mls-search">🔍 구글·다음에서 "마켓라이브" 검색</div>',
            '</footer>',
          '</section>',
          '<section class="mls-stage" id="mlsStage" hidden>',
            '<div class="mls-hud">',
              '<div class="mls-hcell"><span>점수</span><b id="mlsScore">0</b></div>',
              '<div class="mls-hcell mls-combo" id="mlsComboBox"><span>콤보</span><b id="mlsCombo">x0</b></div>',
              '<div class="mls-hcell mls-time" id="mlsTimeBox"><span id="mlsTimeLabel">남은 시간</span><b id="mlsTime">30.0</b></div>',
            '</div>',
            '<div class="mls-canvas-wrap"><canvas class="mls-canvas" id="mlsCanvas" aria-label="스트레스 해소 게임 화면"></canvas></div>',
            '<div class="mls-toolbar">',
              '<button type="button" class="mls-tbtn" id="mlsRestart">↻ 다시 시작</button>',
              '<button type="button" class="mls-tbtn" id="mlsMode" hidden>⏱ 30초</button>',
              '<button type="button" class="mls-tbtn mls-gold" id="mlsShareBtn">🖼 공유 카드</button>',
            '</div>',
          '</section>',
          '<div class="mls-share" id="mlsShare" hidden>',
            '<div class="mls-share-hd"><b>공유 카드 완성!</b><button type="button" class="mls-hbtn" id="mlsShareClose" aria-label="닫기">✕</button></div>',
            '<div class="mls-share-prev" id="mlsSharePrev"><div class="mls-spin"></div></div>',
            '<p class="mls-share-meta" id="mlsShareMeta">공유 카드를 만드는 중…</p>',
            '<div class="mls-share-acts">',
              '<a class="mls-sbtn mls-gold" id="mlsShareSave" download="marketlive-stress.png" href="#" data-ready="0">⬇ 이미지 저장</a>',
              '<button type="button" class="mls-sbtn" id="mlsShareAgain">← 돌아가기</button>',
            '</div>',
            '<p class="mls-share-hint">저장이 안 되면 미리보기 이미지를 길게 눌러 사진첩에 저장하세요.<br>1080×1350 PNG · marketlive.kr</p>',
          '</div>',
          '<div class="mls-toast" id="mlsToast"></div>',
        '</div>',
      '</div>'
    ].join('');
    document.body.appendChild(host);

    els.root = host;
    els.backdrop = document.getElementById('mlsBackdrop');
    els.wrap = document.getElementById('mlsWrap');
    els.panel = document.getElementById('mlsPanel');
    els.back = document.getElementById('mlsBack');
    els.hdIcon = document.getElementById('mlsHdIcon');
    els.hdTitle = document.getElementById('mlsHdTitle');
    els.mute = document.getElementById('mlsMute');
    els.close = document.getElementById('mlsClose');
    els.hub = document.getElementById('mlsHub');
    els.totalHits = document.getElementById('mlsTotalHits');
    els.playedCnt = document.getElementById('mlsPlayedCnt');
    els.totalScore = document.getElementById('mlsTotalScore');
    els.grid = document.getElementById('mlsGrid');
    els.stage = document.getElementById('mlsStage');
    els.score = document.getElementById('mlsScore');
    els.comboBox = document.getElementById('mlsComboBox');
    els.combo = document.getElementById('mlsCombo');
    els.timeBox = document.getElementById('mlsTimeBox');
    els.timeLabel = document.getElementById('mlsTimeLabel');
    els.time = document.getElementById('mlsTime');
    els.canvas = document.getElementById('mlsCanvas');
    els.restart = document.getElementById('mlsRestart');
    els.mode = document.getElementById('mlsMode');
    els.shareBtn = document.getElementById('mlsShareBtn');
    els.share = document.getElementById('mlsShare');
    els.sharePrev = document.getElementById('mlsSharePrev');
    els.shareMeta = document.getElementById('mlsShareMeta');
    els.shareSave = document.getElementById('mlsShareSave');
    els.shareClose = document.getElementById('mlsShareClose');
    els.shareAgain = document.getElementById('mlsShareAgain');
    els.toast = document.getElementById('mlsToast');

    E.canvas = els.canvas;
    E.ctx = els.canvas.getContext('2d');
    E.canvas.style.touchAction = 'none';
    E.canvas.addEventListener('pointerdown', onPointerDown, { passive: false });
    E.canvas.addEventListener('pointermove', onPointerMove, { passive: false });
    E.canvas.addEventListener('pointerup', onPointerUp, { passive: false });
    E.canvas.addEventListener('pointercancel', onPointerUp, { passive: false });
    E.canvas.addEventListener('contextmenu', function (e) { e.preventDefault(); });

    buildGrid();
    updateMuteBtn();

    els.backdrop.addEventListener('click', close);
    els.close.addEventListener('click', close);
    els.back.addEventListener('click', goHub);
    els.mute.addEventListener('click', toggleMute);
    els.restart.addEventListener('click', restartGame);
    els.mode.addEventListener('click', toggleMode);
    els.shareBtn.addEventListener('click', openShare);
    els.shareClose.addEventListener('click', closeShare);
    els.shareAgain.addEventListener('click', closeShare);
    els.grid.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('.mls-card') : null;
      if (b && b.getAttribute('data-key')) { AudioFX.resume(); startGame(b.getAttribute('data-key')); }
    });
    document.addEventListener('keydown', onKeyDown);

    if (typeof ResizeObserver !== 'undefined') {
      try { resizeObs = new ResizeObserver(function () { if (ui.view === 'game') resizeCanvas(); }); resizeObs.observe(els.canvas); } catch (_) {}
    }
    window.addEventListener('resize', function () { if (ui.view === 'game') resizeCanvas(); });

    ui.built = true;
    refreshHub();
  }

  /* ══════════════════════════════════════════════════════════════
     공유 카드 (1080×1350 PNG) — 저장은 <a download> 직접 다운로드
     ══════════════════════════════════════════════════════════════ */
  function renderShareCard(key, opts) {
    opts = opts || {};
    var g = gameByKey(key) || GAMES[0];
    var score = opts.score !== undefined ? Math.max(0, Math.round(Number(opts.score) || 0)) : Math.max(0, Math.round(state.best[g.key] || 0));
    var combo = opts.combo !== undefined ? Math.max(0, Math.round(Number(opts.combo) || 0)) : 0;
    var hits = opts.hits !== undefined ? Math.max(0, Math.round(Number(opts.hits) || 0)) : 0;
    var totalHits = state.hits;
    var title = titleFor(g.key, score);
    var acc = g.accent || C.gold;
    var cv = document.createElement('canvas'); cv.width = 1080; cv.height = 1350;
    var x = cv.getContext('2d');

    // 배경
    var bg = x.createLinearGradient(0, 0, 0, 1350);
    bg.addColorStop(0, '#101c3a'); bg.addColorStop(0.45, '#0D1528'); bg.addColorStop(1, '#070c18');
    x.fillStyle = bg; x.fillRect(0, 0, 1080, 1350);
    var rg = x.createRadialGradient(820, 170, 0, 820, 170, 580); rg.addColorStop(0, hexA(C.gold, 0.22)); rg.addColorStop(1, hexA(C.gold, 0)); x.fillStyle = rg; x.fillRect(0, 0, 1080, 1350);
    rg = x.createRadialGradient(140, 1140, 0, 140, 1140, 560); rg.addColorStop(0, hexA(acc, 0.22)); rg.addColorStop(1, hexA(acc, 0)); x.fillStyle = rg; x.fillRect(0, 0, 1080, 1350);
    // 은은한 캔들 패턴
    x.save();
    for (var i = 0; i < 23; i++) {
      var cx = 54 + i * 44, h1 = 30 + ((i * 37) % 96), h2 = 14 + ((i * 53) % 56), up = (i * 7) % 3 === 0;
      x.globalAlpha = 0.075; x.fillStyle = up ? '#FF5A5F' : '#4D9BFF';
      x.fillRect(cx, 1290 - h1, 13, h1); x.fillRect(cx + 5, 1290 - h1 - h2, 3, h2);
    }
    x.restore();
    // 프레임
    x.strokeStyle = 'rgba(234,196,104,.85)'; x.lineWidth = 6; rr(x, 34, 34, 1012, 1282, 34); x.stroke();
    x.strokeStyle = 'rgba(234,196,104,.3)'; x.lineWidth = 2; rr(x, 50, 50, 980, 1250, 24); x.stroke();
    // 모서리 장식
    x.strokeStyle = 'rgba(255,231,176,.95)'; x.lineWidth = 9; x.lineCap = 'round';
    var cor = [[34, 34, 1, 1], [1046, 34, -1, 1], [34, 1316, 1, -1], [1046, 1316, -1, -1]];
    for (var c = 0; c < 4; c++) {
      var cc = cor[c];
      x.beginPath(); x.moveTo(cc[0] + 46 * cc[2], cc[1]); x.lineTo(cc[0], cc[1]); x.lineTo(cc[0], cc[1] + 46 * cc[3]); x.stroke();
    }

    // 상단: 배지 + 사이트
    var badge = '🥊 스트레스 풀기';
    setFont(x, 32, 900);
    var bw = x.measureText(badge).width + 58, bh = 64, bx = 84, by = 88;
    rr(x, bx, by, bw, bh, 32);
    var bgr = x.createLinearGradient(bx, by, bx + bw, by + bh); bgr.addColorStop(0, '#FFF0C6'); bgr.addColorStop(0.55, '#EAC468'); bgr.addColorStop(1, '#D0A03A');
    x.fillStyle = bgr; x.fill();
    label(x, badge, bx + bw / 2, by + bh / 2 + 1, 32, '#1a1206', 900, 'center');
    label(x, 'marketlive.kr', 996, by + bh / 2 + 1, 38, '#EAC468', 900, 'right');

    // 게임 엠블럼
    var ex = 540, ey = 318, er = 132;
    x.save();
    x.shadowColor = hexA(acc, 0.75); x.shadowBlur = 46;
    x.beginPath(); x.arc(ex, ey, er, 0, TAU);
    var eg = x.createLinearGradient(0, ey - er, 0, ey + er); eg.addColorStop(0, '#22325e'); eg.addColorStop(1, '#0c1428');
    x.fillStyle = eg; x.fill(); x.restore();
    x.strokeStyle = acc; x.lineWidth = 8; x.beginPath(); x.arc(ex, ey, er, 0, TAU); x.stroke();
    x.strokeStyle = 'rgba(255,255,255,.14)'; x.lineWidth = 3; x.beginPath(); x.arc(ex, ey, er - 16, 0, TAU); x.stroke();
    emo(x, g.emoji, ex, ey + 6, 138);

    // 게임 이름 + 한 줄 소개
    var tsz = fitSize(x, g.title, 920, 72, 900);
    label(x, g.title, 540, 522, tsz, '#FFF6E2', 900, 'center', 10, 'rgba(4,8,18,.6)');
    var clsz = fitSize(x, g.card, 900, 29, 700);
    label(x, g.card, 540, 582, clsz, '#B9C7DF', 700, 'center');

    // 점수
    label(x, '이번 판 점수', 540, 652, 30, '#9aa7bd', 700, 'center');
    var ss = fmt(score) + '점';
    var ssz = fitSize(x, ss, 880, 150, 900);
    x.save();
    x.shadowColor = 'rgba(234,196,104,.55)'; x.shadowBlur = 34; x.shadowOffsetY = 8;
    setFont(x, ssz, 900); x.textAlign = 'center'; x.textBaseline = 'middle';
    var tg = x.createLinearGradient(0, 690, 0, 830); tg.addColorStop(0, '#FFF7E0'); tg.addColorStop(0.5, '#EAC468'); tg.addColorStop(1, '#C08E32');
    x.fillStyle = tg; x.fillText(ss, 540, 752); x.restore();

    // 통계 3칸
    var pills = [['최고 콤보', 'x' + combo], ['이번 판 타격', hits + '회'], ['총 해소 타격', fmt(totalHits) + '회']];
    var pw = 280, pgap = 24, px0 = (1080 - (pw * 3 + pgap * 2)) / 2, py0 = 842, ph = 104;
    for (var p = 0; p < 3; p++) {
      var px = px0 + p * (pw + pgap);
      rr(x, px, py0, pw, ph, 22); x.fillStyle = 'rgba(255,255,255,.055)'; x.fill();
      x.strokeStyle = 'rgba(234,196,104,.34)'; x.lineWidth = 2; x.stroke();
      label(x, pills[p][0], px + pw / 2, py0 + 33, 24, '#8E9BB0', 700, 'center');
      var vs = fitSize(x, pills[p][1], pw - 36, 42, 900);
      label(x, pills[p][1], px + pw / 2, py0 + 72, vs, '#FFE7B0', 900, 'center');
    }

    // 칭호 배너
    var tx = 140, ty = 966, tw = 800, th = 112;
    rr(x, tx, ty, tw, th, 24);
    var tbg = x.createLinearGradient(tx, ty, tx + tw, ty + th); tbg.addColorStop(0, 'rgba(234,196,104,.22)'); tbg.addColorStop(0.5, 'rgba(234,196,104,.1)'); tbg.addColorStop(1, 'rgba(234,196,104,.2)');
    x.fillStyle = tbg; x.fill(); x.strokeStyle = 'rgba(234,196,104,.62)'; x.lineWidth = 2.5; x.stroke();
    label(x, '오늘의 칭호', 540, ty + 31, 22, '#C9B27A', 750, 'center');
    var tlsz = fitSize(x, title, 720, 46, 900);
    label(x, title, 540, ty + 74, tlsz, '#FFE7B0', 900, 'center', 6, 'rgba(4,8,18,.55)');

    // 푸터
    var div = x.createLinearGradient(100, 0, 980, 0); div.addColorStop(0, 'rgba(234,196,104,0)'); div.addColorStop(0.5, 'rgba(234,196,104,.55)'); div.addColorStop(1, 'rgba(234,196,104,0)');
    x.fillStyle = div; x.fillRect(100, 1110, 880, 2);
    x.save(); x.shadowColor = 'rgba(234,196,104,.5)'; x.shadowBlur = 20;
    label(x, 'marketlive.kr', 540, 1164, 48, '#EAC468', 900, 'center');
    x.restore();
    label(x, '🔍 구글·다음에서 "마켓라이브" 검색', 540, 1228, 31, '#DCE5F2', 750, 'center');
    label(x, '🥊 파란봉부터 🌪️ 블랙홀까지 · 스트레스 해소 10종', 540, 1276, 22, '#7d8aa0', 650, 'center');

    var name = 'marketlive-stress-' + g.key + '.png';
    var text = '#마켓라이브 #스트레스풀기\n[' + g.title + '] ' + fmt(score) + '점 · 최고 콤보 x' + combo + ' · 칭호 "' + title + '"\nmarketlive.kr 에서 무료로!';
    return {
      canvas: cv, dataUrl: cv.toDataURL('image/png'), blob: null, name: name, text: text,
      title: title, score: score, combo: combo, hits: hits, gameTitle: g.title, gameKey: g.key, totalHits: totalHits
    };
  }

  function buildShareCard(key, opts) {
    return new Promise(function (resolve, reject) {
      var run = function () {
        try { resolve(renderShareCard(key, opts)); } catch (e) { reject(e); }
      };
      try {
        if (document.fonts && document.fonts.ready && document.fonts.ready.then) {
          document.fonts.ready.then(function () { setTimeout(run, 0); }).catch(run);
        } else setTimeout(run, 0);
      } catch (_) { run(); }
    });
  }

  /* ══════════════════════════════════════════════════════════════
     _test (검증용 — 상태·조준 좌표 조회)
     ══════════════════════════════════════════════════════════════ */
  var _test = {
    state: function () {
      var g = E.game;
      return {
        key: g ? g.key : null, score: E.score, combo: E.combo, bestCombo: E.bestCombo, hits: E.hits,
        timeLeft: E.timeLeft, timerStarted: E.timerStarted, relax: E.relax, ended: E.ended, lastDps: E.lastDps,
        W: E.W, H: E.H, gauge: g && g.gauge !== undefined ? g.gauge : null, hp: g && g.hp !== undefined ? g.hp : null,
        open: ui.open, view: ui.view, shareOpen: ui.shareOpen, percent: g && g.hp !== undefined ? Math.round(g.hp / g.maxHp * 100) : null
      };
    },
    targets: function () {
      var g = E.game; if (!g) return { targets: [] };
      var W = E.W, H = E.H, out = { key: g.key, targets: [] };
      if (g.key === 'g1') {
        for (var i = 0; i < g.candles.length; i++) out.targets.push({ x: Math.round(g.candles[i].cx), y: Math.round(g.candles[i].y), hp: g.candles[i].hp });
      } else if (g.key === 'g2') {
        out.destroyed = g.destroyed;
        out.targets.push({ x: Math.round(g.kb.x + g.kb.w / 2), y: Math.round(g.kb.y + g.kb.h / 2), what: 'keyboard' });
        out.targets.push({ x: Math.round(g.mon.x + g.mon.w / 2), y: Math.round(g.mon.y + g.mon.h / 2), what: 'monitor' });
      } else if (g.key === 'g3') {
        var th = g.th, L = g.L, wx = g.px + Math.sin(th) * L, wy = g.py + Math.cos(th) * L;
        out.whale = { x: Math.round(wx), y: Math.round(wy) };
        out.left = { x: Math.round(W * 0.16), y: Math.round(wy) };
        out.right = { x: Math.round(W * 0.84), y: Math.round(wy) };
        out.targets.push(out.left, out.right);
      } else if (g.key === 'g4') {
        for (var b = 0; b < g.blocks.length; b++) {
          var bl = g.blocks[b]; if (bl.state === 'hit' || bl.state === 'down') continue;
          var c = bl.cell % 3, r = Math.floor(bl.cell / 3);
          out.targets.push({ x: Math.round(g.bx + c * g.cell + g.cell / 2), y: Math.round(g.by + r * g.cell + g.cell / 2), gold: bl.gold, label: bl.label, cell: bl.cell });
        }
      } else if (g.key === 'g5') {
        if (g.rc && !g.rc.gone) out.targets.push({ x: Math.round(g.rc.x), y: Math.round(g.rc.y), w: Math.round(g.rc.w), h: Math.round(g.rc.h), ready: g.rc.enter >= 0.85, enter: Math.round(g.rc.enter * 100) / 100 });
      } else if (g.key === 'g6') {
        out.targets.push({ x: Math.round(g.px + g.pw / 2), y: Math.round(g.py + g.ph / 2), broken: g.broken, hitsOn: g.hitsOn, layers: g.stack ? g.stack.length : 0, destroyed: g.destroyed, frontEnter: Math.round((g.frontEnter || 0) * 100) / 100, need: g.maxHits });
      } else if (g.key === 'g7') {
        for (var k = 0; k < g.bubbles.length; k++) { var bb = g.bubbles[k]; if (!bb.popped) out.targets.push({ x: Math.round(bb.x), y: Math.round(bb.y), gold: bb.gold, r: Math.round(g.br) }); }
      } else if (g.key === 'g8') {
        out.launcher = { x: Math.round(g.lx), y: Math.round(g.ly) };
        out.dragFrom = { x: Math.round(W / 2), y: Math.round(H * 0.45) };
        out.dragTo = { x: Math.round(W / 2), y: Math.round(H * 0.45 + 128) };
        out.targets.push(out.dragFrom);
        if (g.blocks.length) { var b0 = g.blocks[0]; out.block0 = { x: Math.round(b0.x + b0.w / 2), y: Math.round(b0.y + b0.h / 2) }; }
      } else if (g.key === 'g9') {
        for (var p = 0; p < g.papers.length; p++) {
          var pp = g.papers[p]; if (pp.state !== 'live') continue;
          out.targets.push({ x: Math.round(pp.x), y: Math.round(pp.y), good: pp.good, label: pp.label });
        }
      } else if (g.key === 'g10') {
        out.hole = { x: Math.round(g.hole.x), y: Math.round(g.hole.y) };
        for (var it = 0; it < g.items.length; it++) out.targets.push({ x: Math.round(g.items[it].x), y: Math.round(g.items[it].y) });
      }
      return out;
    },
    /* 물리·방향 검증용 수치 프로브: 작용 방향(물체 변위·각도·파편 속도) + 반작용(카메라 kick) */
    physics: function () {
      var g = E.game; if (!g) return {};
      var r2 = function (v, n) { var p = Math.pow(10, n === undefined ? 2 : n); return Math.round(v * p) / p; };
      var out = { key: g.key, kickX: r2(E.kickX, 2), kickY: r2(E.kickY, 2) };
      if (g.key === 'g1') {
        out.candles = [];
        for (var i = 0; i < g.candles.length; i++) { var c = g.candles[i]; out.candles.push({ x: r2(c.cx + c.kx, 1), baseX: r2(c.cx, 1), y: r2(c.y, 1), w: r2(c.w, 1), h: r2(c.h, 1), kx: r2(c.kx, 2), tilt: r2(c.tilt, 4), hp: c.hp, lastSide: c.lastSide }); }
        var fxv = 0, fxn = 0; for (var fi = 0; fi < E.parts.a.length; fi++) { var fp = E.parts.a[fi]; if (fp.type === 'shard' || fp.type === 'spark') { fxv += fp.vx; fxn++; } }
        out.fx = { meanVx: fxn ? r2(fxv / fxn, 1) : 0, n: fxn }; out.spawnT = r2(g.spawnT || 0, 3); out.candleCount = g.candles.length;
      } else if (g.key === 'g2') {
        out.tilt = r2(g.tilt, 4); out.lastDir = g.lastDir; out.hp = g.hp; out.destroyed = g.destroyed;
        out.respawnT = r2(g.respawnT, 3); out.enterT = r2(g.enterT, 3);
        out.caps = [];
        for (var k = 0; k < E.parts.a.length; k++) { var cp = E.parts.a[k]; if (cp.type === 'cap') out.caps.push({ vx: r2(cp.vx, 0), vy: r2(cp.vy, 0), vr: r2(cp.vr, 2), x: r2(cp.x, 0) }); }
      } else if (g.key === 'g3') {
        var wx = g.px + Math.sin(g.th) * g.L, wy = g.py + Math.cos(g.th) * g.L;
        out.th = r2(g.th, 4); out.om = r2(g.om, 4); out.maxTh = r2(g.maxTh, 4);
        out.whale = { x: r2(wx, 1), y: r2(wy, 1) }; out.restX = r2(g.px, 1); out.dx = r2(wx - g.px, 1);
        out.squashSide = g.squashSide; out.lastSide = g.lastSide || 0; out.squash = r2(g.squash, 3);
        out.sideFlash = { l: r2(g.sideFlash.l, 2), r: r2(g.sideFlash.r, 2) };
        var last = g.punches.length ? g.punches[g.punches.length - 1] : null;
        if (last) {
          var gr = g.wr * 0.6, k2 = clamp(last.t / last.dur, 0, 1);
          var reach = k2 < 0.16 ? easeOut(k2 / 0.16) : (k2 < 0.42 ? 1 : 1 - easeOut((k2 - 0.42) / 0.58));
          var fromX = wx - last.side * (E.W * 0.62 + gr * 2), hitX = wx - last.side * g.wr * 0.86;
          out.glove = { side: last.side, fromX: r2(fromX, 0), hitX: r2(hitX, 0), gx: r2(lerp(fromX, hitX, reach), 0), reach: r2(reach, 3) };
        } else out.glove = null;
      } else if (g.key === 'g4') {
        out.hammer = g.hammer ? { x: r2(g.hammer.x, 0), y: r2(g.hammer.y, 0), t: r2(g.hammer.t, 3), hit: g.hammer.hit } : null;
        out.blocks = [];
        for (var b = 0; b < g.blocks.length; b++) { var bl = g.blocks[b]; out.blocks.push({ cell: bl.cell, state: bl.state, t: r2(bl.t, 3), flyDir: bl.flyDir || 0, gold: bl.gold }); }
        var sc = 0, pf = 0; for (var q = 0; q < E.parts.a.length; q++) { if (E.parts.a[q].type === 'text' && E.parts.a[q].text === '✦') sc++; if (E.parts.a[q].type === 'puff') pf++; }
        out.stars = sc; out.puffs = pf; out.spawnT = r2(g.spawnT || 0, 3);
      } else if (g.key === 'g5') {
        out.pending = r2(g.pending || 0, 3); out.enter = g.rc ? r2(g.rc.enter, 3) : null;
        out.pieces = [];
        for (var pp = 0; pp < g.pieces.length; pp++) { var pc = g.pieces[pp]; out.pieces.push({ vx: r2(pc.vx, 1), vy: r2(pc.vy, 1), vr: r2(pc.vr, 2), cutN: pc.cutN ? [r2(pc.cutN[0], 2), r2(pc.cutN[1], 2)] : null }); }
        out.lastTear = g.lastTear || null;
      } else if (g.key === 'g6') {
        out.hitsOn = g.hitsOn; out.broken = g.broken; out.maxHits = g.maxHits;
        out.destroyed = g.destroyed; out.layers = g.stack ? g.stack.length : 0;
        out.frontEnter = r2(g.frontEnter || 0, 3); out.breakStreak = g.breakStreak || 0; out.need = g.maxHits;
        out.shards = [];
        for (var s = 0; s < E.parts.a.length; s++) { var sp = E.parts.a[s]; if (sp.type === 'shard') out.shards.push({ x: r2(sp.x, 0), y: r2(sp.y, 0), vx: r2(sp.vx, 0), vy: r2(sp.vy, 0) }); }
        out.crackCount = g.pane ? g.pane.cracks.length : 0;
        out.cracks = g.pane ? g.pane.cracks.map(function (cr) { return { x: r2(cr.x, 0), y: r2(cr.y, 0) }; }) : [];
      } else if (g.key === 'g7') {
        out.left = g.left; out.newT = r2(g.newT || 0, 3); out.pans = g.pans; out.rips = [];
        for (var bb = 0; bb < g.bubbles.length; bb++) { var bub = g.bubbles[bb]; if (!bub.popped && bub.rip > 0) out.rips.push({ c: bub.c, r: bub.r, rip: r2(bub.rip, 2), dx: r2(bub.ripX, 2), dy: r2(bub.ripY, 2) }); }
      } else if (g.key === 'g8') {
        var rk = g.rocket;
        out.rocket = { x: r2(rk.x, 1), y: r2(rk.y, 1), vx: r2(rk.vx, 1), vy: r2(rk.vy, 1), active: !!rk.active };
        out.lastAim = g.lastAim || null; out.lastBounce = g.lastBounce || null;
        out.launcher = { x: g.lx, y: g.ly }; out.blocks = g.blocks.length; out.stage = g.stage;
        out.launched = g.launched || 0; out.clearT = r2(g.clearT || 0, 3); out.aiming = !!g.aiming;
        out.shards = [];
        for (var s8 = 0; s8 < E.parts.a.length; s8++) { var sp8 = E.parts.a[s8]; if (sp8.type === 'shard') out.shards.push({ vx: r2(sp8.vx, 0), vy: r2(sp8.vy, 0) }); }
      } else if (g.key === 'g9') {
        out.papers = [];
        for (var p2 = 0; p2 < g.papers.length; p2++) { var pp2 = g.papers[p2]; out.papers.push({ state: pp2.state, t: r2(pp2.t, 3), x: r2(pp2.x, 1), y: r2(pp2.y, 1), vx: r2(pp2.vx || 0, 0), vy: r2(pp2.vy || 0, 0) }); }
        out.stamps = [];
        for (var st = 0; st < g.stamps.length; st++) { var stp = g.stamps[st]; out.stamps.push({ x: stp.x, y: stp.y, t: r2(stp.t, 3), hit: stp.hit }); }
        out.stamped = g.stamped; out.missed = g.missed; out.spawnT = r2(g.spawnT || 0, 3);
      } else if (g.key === 'g10') {
        var h = g.hole, R = g.R + Math.min(26, g.gauge * 0.25) + g.level * 3;
        out.hole = { x: r2(h.x, 1), y: r2(h.y, 1), r: h.r }; out.R = r2(R, 1); out.gauge = r2(g.gauge, 1); out.level = g.level;
        out.pending = r2(g.pending || 0, 3); out.burstT = r2(g.burstT || 0, 3); out.cleared = g.cleared || 0;
        out.items = [];
        for (var t2 = 0; t2 < g.items.length; t2++) {
          var it = g.items[t2], ddx = h.x - it.x, ddy = h.y - it.y, dd = Math.hypot(ddx, ddy) || 0.01;
          out.items.push({ id: it.id, x: r2(it.x, 1), y: r2(it.y, 1), d: r2(dd, 1), rv: r2((ddx * it.vx + ddy * it.vy) / dd, 1), scale: r2(it.scale === undefined ? 1 : it.scale, 3), rot: r2(it.rot, 2), inR: dd < R });
        }
      }
      return out;
    }
  };

  /* ══════════════════════════════════════════════════════════════
     초기화 & 공개 API
     ══════════════════════════════════════════════════════════════ */
  loadState();
  AudioFX.setMuted(state.muted);

  window.MLStressGame = {
    version: VERSION,
    open: open, close: close, isOpen: isOpen, openGame: openGame, backToHub: goHub,
    /* v4.12.53 · LIFO 뒤로가기 스택 연동 — 공유 카드 → 플레이 → 허브 순서로 1단계씩 닫힘 */
    isShareOpen: function () { return !!(ui.open && ui.shareOpen); },
    closeShare: closeShare,
    isGameView: function () { return !!(ui.open && ui.view === 'game'); },
    getState: function () { return JSON.parse(JSON.stringify(state)); },
    resetState: function () {
      state = { v: 1, muted: false, hits: 0, totalScore: 0, best: {}, plays: {}, played: {}, lastGame: '' };
      AudioFX.setMuted(false); saveState();
      if (ui.built) { updateMuteBtn(); refreshHub(); }
    },
    buildShareCard: buildShareCard,
    GAMES: GAMES,
    _test: _test
  };
  window.openStressGame = open;
})();

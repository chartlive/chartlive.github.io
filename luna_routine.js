/*! =====================================================================
 *  work_luna_life/luna_routine.js  ·  v1.0.1  (2026-12-24 KST)
 *  ─ v1.0.1 · v4.12.61 · 자세 클리핑 교정 — tv base 0.266→0.50(쿠션 0.535 위에 엉덩이·부츠 전체) ·
 *            bed base 0.90→0.94(베개 상면 0.878 위 → 어깨·팔 잘림 0) · HEAD_Y.tv 1.80→2.03
 *  트레이딩룸 실사 루나 「생활 루틴」 상태머신 + 포즈 4종 크로스페이드
 *  ─────────────────────────────────────────────────────────────────────
 *  · 방 안의 실제 가구 좌표(침대·소파/TV·트레이딩 데스크·한강 통유리)를 돌며
 *    걷기(경로 lerp + 발걸음 바운스) → 자세 전환(크로스페이드) → 대사 말풍선 → 휴식
 *  · 가까이 오거나 탭하면 즉시 일어나 손 흔들며 인사(greet)
 *  · 의존성 0 — THREE 만 넘겨주면 됨. window.ML_LUNA_ROUTINE 으로 공개.
 *
 *  【좌표 기준 — v480_widgets.js 3D 트레이딩룸 실측】
 *    방: x,z ∈ [-8.5, 8.5], 바닥 y=0, 천장 4.4
 *    침대(킹): 중심 (-6.3,-1.2) · 매트리스 상면 y=0.68 · 이불 상면 0.78~0.84
 *              x∈[-7.61,-4.99] · z∈[-2.45,0.05] · 헤드보드 x=-7.60
 *    소파(L):  1인 좌석 3칸 x=5.20/6.17/7.14 · 쿠션 상면 y=0.535 · z 3.14~4.10
 *              등받이 상단 y=1.17 · TV 벽 z=-8.44 (x=5.35)
 *    데스크:   상판 상면 y=1.00 · x∈[-2.45,2.05] · z∈[3.35,4.50] · 모니터 y 1.95~2.72
 *              플레이어 의자 구역 (-0.1, 5.0) / 걷기 도착점 (-0.1, 5.55)
 *    한강 통유리: 뒤 z=-8.5 (x -8.5~2.2) · 왼쪽 x=-8.5 (z -8.5~-3.0)
 *              플레이어 창가 구역 (-4.4,-7.55) → 루나는 (-3.0,-7.55)
 *
 *  【키 보정 — 알파(alpha>10) 실측】
 *    기준: 사람 몸 높이(머리끝~발바닥) = 2.56 world units 로 통일
 *    · luna-tr-santa.webp      280×660   bbox h 638/660 (0.9667) · 몸 597px → planeH 2.830 (알파키 2.735)
 *    · luna-tr-santa-wave.webp 280×660   bbox h 637/660 (0.9652) · 몸 597px → planeH 2.830
 *    · luna-tr-suit.webp       420×1050  bbox h 1005/1050(0.9571) · 몸 1004px → planeH 2.677 (알파키 2.562)
 *    · luna-pose-window.webp   255×1000  bbox h 988/1000 (0.988)  · 몸 915px → planeH 2.798 · planeW 0.713
 *    · luna-pose-desk.webp     336×1040  bbox h 1027/1040(0.9875) · 몸 960px → planeH 2.773 · planeW 0.896
 *    · luna-pose-tv.webp       659×760   bbox h 744/760  (0.979)  · 좌면(엉덩이) 640/760 → planeH 1.704 · planeW 1.478
 *    · luna-pose-bed.webp      1000×430  bbox 986×416             · 몸길이 910px → planeW 2.703 · planeH 1.162
 * ===================================================================== */
(function (root) {
  'use strict';

  var VERSION = '1.0.1';

  /* ── 1. 스프라이트 정의 (world unit) ─────────────────────────────── */
  var POSES = {
    idle:   { file: 'assets/luna-tr-santa.webp',      w: 280,  h: 660,  planeH: 2.830, planeW: 1.2006, footGap: 7 / 660,  base: 'floor' },
    wave:   { file: 'assets/luna-tr-santa-wave.webp', w: 280,  h: 660,  planeH: 2.830, planeW: 1.2006, footGap: 7 / 660,  base: 'floor' },
    window: { file: 'assets/luna-pose-window.webp',   w: 255,  h: 1000, planeH: 2.798, planeW: 0.713,  footGap: 6 / 1000, base: 'floor' },
    desk:   { file: 'assets/luna-pose-desk.webp',     w: 336,  h: 1040, planeH: 2.773, planeW: 0.896,  footGap: 6 / 1040, base: 'floor' },
    /* v4.12.61 · tv: 쿠션 상면(0.535) 위로 스프라이트 불투명 최하단(부츠 끝)이 딱 닿도록 base 0.50
       (v4.12.60 은 base 0.266 — 엉덩이만 맞춰서 쿠션 앞면이 다리·부츠를 가로질러 잘랐다)
       plane 아래변 = 0.50 · 불투명 최하단 = 0.50 + (760-751)/760*1.704 = 0.520 (쿠션 상면 0.535 바로 위) */
    tv:     { file: 'assets/luna-pose-tv.webp',       w: 659,  h: 760,  planeH: 1.704, planeW: 1.478,  footGap: 0,        base: 0.50 },
    /* v4.12.61 · bed: 눕는 자세 — 바닥에 평평하게(rotation.x=-90°) 눕히는 별도 월드 메시. base = y 높이
       베개 상면(기울기 포함 최대 0.878) 엄격히 위 0.94 — v4.12.60 은 0.90 이라 베개 옆면이 왼쪽 어깨·팔을 가로질러 잘랐다 */
    bed:    { file: 'assets/luna-pose-bed.webp',      w: 1000, h: 430,  planeH: 1.162, planeW: 2.703,  flat: true, base: 0.94 },
  };

  /* ── 2. 방 안 실제 좌표 ────────────────────────────────────────── */
  var SPOTS = {
    window: { x: -3.00, z: -7.55, approach: { x: -3.00, z: -7.55 }, yaw: Math.PI, pose: 'window', dur: [12, 18], bubble: 2.62 },
    tv:     { x: 6.17,  z: 3.62,  approach: { x: 5.85,  z: 5.10 },  yaw: Math.PI, pose: 'tv',     dur: [14, 20], bubble: 2.45 },
    desk:   { x: 1.55,  z: 5.15,  approach: { x: 1.55,  z: 5.15 },  yaw: Math.PI, pose: 'desk',   dur: [12, 18], bubble: 2.62 },
    bed:    { x: -6.25, z: -1.35, approach: { x: -4.35, z: -1.20 }, yaw: 0,       pose: 'bed',    dur: [14, 20], bubble: 2.35 },
  };
  var HOME = { x: 3.62, z: 4.12 };              /* 방을 처음 열었을 때 홈(비서석) */
  var WALK_SPEED = 1.55;                        /* units/s — 기존 루나 보행 속도와 동일 */

  /* ── 3. 생활 대사 뱅크 — 날것·현실·라면 농담 (부드럽고 안전하게) ── */
  var LINES = {
    bed: [
      '라면 먹을까... 계좌 보니까 계란도 사치네',
      '침대 밖은 위험해. 특히 20배...',
      '아 좀만 더 누워 있을래~ 장 끝나면 일어남',
      '오늘도 버텼다, 나 자신 칭찬해',
    ],
    tv: [
      '아 또 나스닥 얘기뿐이네 ㅎ',
      'TV 켜놨는데 사실 멍 때리는 중',
      '치킨 시킬까 라면 끓일까 최대 고민',
      '넷플 틀려다가 차트 틀어 버림...',
    ],
    window: [
      '한강 야경 예쁘네... 편의점 라면 땡긴다',
      '밤바람 쐬면 마이너스도 좀 잊히겠지',
      '야경 맛집이다~ 라면 냄비 들고 올까?',
      '불빛 반짝이는 거 꼭 빨간불 같네',
    ],
    desk: [
      '음... 오늘은 안 보는 게 정신건강에 좋겠다',
      '수급 보고 있었는데 왜 잠이 오지',
      '차트 볼 땐 진지함 (사실 배고픔)',
      '이 버튼 누르면 물타기 취소되나?',
    ],
    greet: [
      '오! 왔어? 라면 끓여 줄까?',
      '드디어 나 찾아줬네~ 심심했어!',
      '뭐 봐? 설마 또 풀매수 하려는 거 아니지?',
      '안녕! 오늘 밥은 먹고 차트 보는 거야?',
    ],
  };
  var ACT_ORDER = ['window', 'tv', 'desk', 'bed'];

  /* ── 유틸 ─────────────────────────────────────────────────────── */
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function angDelta(a, b) { var d = (a - b) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return d; }
  function mulberry(seed) { var s = seed >>> 0 || 1; return function () { s = (s + 0x6D2B79F5) >>> 0; var t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

  function create(opts) {
    opts = opts || {};
    var THREE = opts.THREE;
    if (!THREE) throw new Error('ML_LUNA_ROUTINE.create: opts.THREE required');
    var scene = opts.scene || null;
    var luna = opts.luna || null;
    var S = opts.S || null;                       /* 트레이딩룸 공유 상태 (S.luna === LU === LST) */
    var camera = opts.camera || null;
    var findPath = typeof opts.findPath === 'function' ? opts.findPath : null;
    var blocked = typeof opts.blocked === 'function' ? opts.blocked : null;
    var assetV = opts.assetV ? ('?v=' + opts.assetV) : '';
    var assetBase = opts.assetBase || '';
    var rand = typeof opts.rng === 'function' ? opts.rng : Math.random;
    var reducedMotion = !!opts.reducedMotion;
    var outfitFn = typeof opts.outfit === 'function' ? opts.outfit : null;
    var sayFn = typeof opts.say === 'function' ? opts.say : null;
    var onSuspend = typeof opts.onSuspend === 'function' ? opts.onSuspend : null;
    var speed = opts.speed || WALK_SPEED;             /* units/s */
    var HEAD_Y = { idle: 2.72, wave: 2.72, window: 2.76, desk: 2.72, tv: 2.03, bed: 1.25 };   /* 포즈별 머리끝 world y — 이름표·말풍선 앵커 (tv 1.80→2.03 · v4.12.61 base 0.50 보정) */

    var LU = (S && S.luna) || opts.lunaState || (S ? (S.luna = {}) : {});
    if (typeof LU.x !== 'number') LU.x = HOME.x;
    if (typeof LU.z !== 'number') LU.z = HOME.z;
    if (typeof LU.dir !== 'number') LU.dir = -0.72;
    if (typeof LU.walk !== 'number') LU.walk = 0;
    if (typeof LU.moving !== 'boolean') LU.moving = false;

    /* ── 텍스처·메시 구축 ───────────────────────────────────────── */
    var poseG = new THREE.Group(); poseG.name = 'lunaPoseG';
    if (luna && luna.tilt) luna.tilt.add(poseG); else if (luna && luna.g) luna.g.add(poseG);
    var meshes = {};   /* key → { mesh, mat, tex, op, cfg, flat } */
    var loader = new THREE.TextureLoader();

    Object.keys(POSES).forEach(function (key) {
      var cfg = POSES[key];
      var tex = loader.load(assetBase + cfg.file + assetV, function (tx) { try { tx.needsUpdate = true; } catch (_) {} }, undefined, function () {});
      try { if (THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace; } catch (_) {}
      tex.minFilter = THREE.LinearFilter; tex.magFilter = THREE.LinearFilter; tex.generateMipmaps = false;
      tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
      var mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, alphaTest: 0.01 });
      mat.fog = false; try { mat.toneMapped = false; } catch (_) {}
      var geo = new THREE.PlaneGeometry(cfg.planeW, cfg.planeH);
      var mesh = new THREE.Mesh(geo, mat);
      mesh.renderOrder = 6; mesh.visible = false;
      if (cfg.flat) {
        /* 눕는 자세: 월드에 고정, 바닥과 평행(rotation.x = -π/2) → 이미지 왼쪽(머리)이 -x(헤드보드) 쪽 */
        mesh.position.set(SPOTS.bed.x, cfg.base, SPOTS.bed.z);
        mesh.rotation.x = -Math.PI / 2;
        if (scene) scene.add(mesh); else if (luna && luna.g) luna.g.add(mesh);
      } else {
        /* 서기/앉기 자세: luna.tilt 안 → 걷기 바운스·숨쉬기·좌우 기울기 상속. billboard yaw 는 luna.g 가 담당 */
        var bottom = (cfg.base === 'floor') ? (-cfg.footGap * cfg.planeH) : cfg.base;
        mesh.position.set(0, bottom + cfg.planeH / 2, 0);
        poseG.add(mesh);
      }
      meshes[key] = { mesh: mesh, mat: mat, tex: tex, op: 0, cfg: cfg, flat: !!cfg.flat };
    });

    /* ── 상태 ──────────────────────────────────────────────────── */
    var R = {
      enabled: true,
      mode: 'idle',            /* idle | walk | settle | action | greet */
      act: '',                 /* window | tv | desk | bed | '' */
      actStarted: 0,
      actEndsAt: 0,
      nextThinkAt: 0,          /* idle 에서 다음 행동 고르기 시각 */
      nextBubbleAt: 0,
      settle: null,            /* { spot, key, at, dur } */
      path: null, pathI: 0,
      lastAct: '',
      greetUntil: 0,
      greetAt: -999,
      greetPending: false,
      greetSrc: '',
      bubbleY: 2.62,
      suspended: false,
      want: 'idle',
      _t: 0,
      linesBag: {}, lastLine: {},
    };

    function rnd(a, b) { return a + rand() * (b - a); }
    function currentOutfit() { try { return outfitFn ? outfitFn() : 'santa'; } catch (_) { return 'santa'; } }
    function isSuit() { return currentOutfit() !== 'santa'; }

    function pickLine(act) {
      var bank = LINES[act] || [];
      if (!bank.length) return '';
      var bag = R.linesBag[act];
      if (!bag || !bag.length) {
        bag = bank.slice();
        for (var i = bag.length - 1; i > 0; i--) { var j = Math.floor(rand() * (i + 1)); var tmp = bag[i]; bag[i] = bag[j]; bag[j] = tmp; }
        if (bag.length > 1 && bag[bag.length - 1] === R.lastLine[act]) { var sw = bag[0]; bag[0] = bag[bag.length - 1]; bag[bag.length - 1] = sw; }
        R.linesBag[act] = bag;
      }
      var line = bag.pop();
      R.lastLine[act] = line;
      return line;
    }
    function say(text, sec) {
      if (!text) return;
      var t = R._t;
      if (sayFn) { try { sayFn(text, sec || 3.6); return; } catch (_) {} }
      LU.bub = String(text); LU.bubUntil = t + (sec || 3.6);
    }

    /* 플레이어가 그 가구를 쓰고 있으면 그 행동은 건너뛴다 */
    function playerBusy(act) {
      if (!S || !S.player) return false;
      var pl = S.player; var d;
      if (S.zone === act) return true;                   /* zone 이름: desk/bed/sofa(free 아님) — tv 는 sofa */
      if (act === 'tv' && S.zone === 'sofa') return true;
      if (act === 'window' && S.zone === 'window') return true;
      d = Math.hypot(pl.x - SPOTS[act].x, pl.z - SPOTS[act].z);
      if (act === 'bed') return d < 1.5 && S.zone === 'bed';
      return d < 1.1;
    }
    function canPick(act) {
      if (act === R.lastAct) return false;
      if (playerBusy(act)) return false;
      if (act === 'window' && S && S.outside) return false;   /* 창밖 뷰 카메라 중엔 창가를 비워둔다 */
      return true;
    }

    function planToward(spot) {
      var from = { x: LU.x, z: LU.z };
      var pts = null;
      if (findPath) { try { pts = findPath(from.x, from.z, spot.approach.x, spot.approach.z); } catch (_) { pts = null; } }
      if (!pts || !pts.length) {
        /* 폴백: 직선 웨이포인트(충돌 검사가 있으면 0.4 간격으로 쪼개며 막힌 점은 건너뛴다) */
        pts = [];
        var dx = spot.approach.x - from.x, dz = spot.approach.z - from.z, L = Math.hypot(dx, dz);
        var n = Math.max(1, Math.ceil(L / 0.4));
        for (var i = 1; i <= n; i++) {
          var px = from.x + dx * (i / n), pz = from.z + dz * (i / n);
          if (blocked && blocked(px, pz, 0.22)) continue;
          pts.push({ x: px, z: pz });
        }
        if (!pts.length) pts = [{ x: spot.approach.x, z: spot.approach.z }];
      }
      R.path = pts; R.pathI = 0;
    }

    function beginAction(act, t) {
      var spot = SPOTS[act];
      R.act = act; R.lastAct = act; R.mode = 'action';
      R.actStarted = t; R.actEndsAt = t + rnd(spot.dur[0], spot.dur[1]);
      R.nextBubbleAt = t + 0.45;
      R.bubbleY = spot.bubble;
      LU.x = spot.x; LU.z = spot.z; LU.moving = false;
      try { LU.routine = { act: act, mode: 'action' }; } catch (_) {}
    }
    function endAction(t, soft) {
      var act = R.act;
      if (!act) { R.mode = 'idle'; R.nextThinkAt = t + rnd(2.5, 5); return; }
      var spot = SPOTS[act];
      if (act === 'tv' || act === 'bed') {
        /* 자리에서 일어나 approach 지점(소파 뒤/침대 발치)으로 — 크로스페이드로 자연스럽게 */
        LU.x = spot.approach.x; LU.z = spot.approach.z;
      }
      R.act = ''; R.mode = 'idle';
      R.nextThinkAt = t + rnd(soft ? 1.2 : 2.0, soft ? 2.6 : 4.2);
      try { LU.routine = { act: '', mode: 'idle' }; } catch (_) {}
    }

    /* ── 외부 트리거: 인사 ─────────────────────────────────────── */
    function greet(src) {
      if (!R.enabled || R.suspended) return false;
      var t = R._t;
      if (t - R.greetAt < 1.2) return false;
      R.greetAt = t;
      /* 앉아/누워 있으면 즉시 일어서서 approach 지점으로 */
      if (R.mode === 'action' && (R.act === 'tv' || R.act === 'bed')) {
        var sp = SPOTS[R.act];
        LU.x = sp.approach.x; LU.z = sp.approach.z; LU.moving = false;
      }
      R.mode = 'greet'; R.act = ''; R.path = null; R.settle = null;
      R.greetUntil = t + 2.3;
      LU.act = 'greet'; LU.actAt = t; LU.actDur = 2.2;
      say(pickLine('greet'), 3.6);
      try { LU.routine = { act: 'greet', mode: 'greet', src: src || '' }; } catch (_) {}
      return true;
    }

    /* ── 매 프레임 ─────────────────────────────────────────────── */
    function update(t, dt) {
      dt = Math.min(0.05, Math.max(0, dt || 0.016));
      R._t = t;

      if (!R.enabled) { fadeAll(t, dt, null); return false; }
      if (isSuit()) {
        if (!R.suspended) { R.suspended = true; if (onSuspend) { try { onSuspend(); } catch (_) {} } }
        fadeAll(t, dt, null, true); return false;
      }
      R.suspended = false;
      /* 루틴이 구동하는 동안 원본 luna.meshes(santa/suit 빌보드)는 숨긴다 */
      if (luna && luna.meshes) { for (var mk in luna.meshes) { try { if (luna.meshes[mk].visible) luna.meshes[mk].visible = false; } catch (_) {} } }

      var open = !!(LU.open);
      var outside = !!(S && S.outside);
      var frozen = open || outside;             /* 시트 열림/창밖뷰 → 이동·일정 멈춤 */
      var pl = (S && S.player) || null;
      var distP = pl ? Math.hypot(pl.x - LU.x, pl.z - LU.z) : 99;

      /* 0) 인사 중 */
      if (R.mode === 'greet') {
        if (t >= R.greetUntil) {
          LU.act = ''; R.mode = 'idle';
          R.nextThinkAt = t + rnd(2.5, 4.5);
        }
      } else if (!frozen) {
        /* 1) 유휴 → 다음 행동 선택 */
        if (R.mode === 'idle') {
          LU.moving = false;
          if (t >= R.nextThinkAt) {
            if (reducedMotion) {
              /* 모션 최소화: 자동 순회는 하지 않고 홈에 정지 (탭/근접 인사만 반응) */
              R.nextThinkAt = t + 6;
            } else {
              var cands = [];
              for (var i = 0; i < ACT_ORDER.length; i++) if (canPick(ACT_ORDER[i])) cands.push(ACT_ORDER[i]);
              if (cands.length) {
                var act = cands[Math.floor(rand() * cands.length)] || cands[0];
                R.act = act;                        /* 목표 행동을 미리 표시(말풍선 X) */
                planToward(SPOTS[act]);
                R.mode = 'walk';
                try { LU.routine = { act: act, mode: 'walk' }; } catch (_) {}
              } else R.nextThinkAt = t + 3;
            }
          }
        } else if (R.mode === 'walk' || R.mode === 'settle' || R.mode === 'action') {
          if (R.mode === 'walk') {
            walkStep(t, dt);
          }
          if (R.mode === 'settle') {
            /* 크로스페이드 끝나는 시간에 스냅 → 행동 시작 (posing 시각적 스냅은 페이드로 가려짐) */
            if (t >= R.settle.at + R.settle.dur) { beginAction(R.settle.act, t); R.settle = null; }
          }
          if (R.mode === 'action') {
            if (t >= R.nextBubbleAt && t < R.actEndsAt - 1.6) {
              say(pickLine(R.act), 3.8);
              R.nextBubbleAt = t + rnd(5.2, 7.6);
            }
            if (t >= R.actEndsAt) endAction(t, false);
          }
        }
      } else {
        /* frozen 중에도 settle 종료 처리만 */
        if (R.mode === 'settle' && t >= R.settle.at + R.settle.dur) { beginAction(R.settle.act, t); R.settle = null; }
        if (R.mode === 'action' && (t >= R.actEndsAt || (open && R.act))) {
          /* 시트(대화창)가 열리면 일어나서 얌전히 서 있기 */
          if (R.mode === 'action' && (R.act === 'tv' || R.act === 'bed')) endAction(t, true);
        }
      }

      /* 3) 어떤 포즈를 보여줄지 */
      var a = LU.act || '';
      var talk = !!(LU.talkUntil && t < LU.talkUntil);
      var reacting = !!(a && (a === 'wave' || a === 'greet' || a === 'dance' || a === 'heart' || a === 'coin' || a === 'jump') && LU.actAt !== undefined && t - LU.actAt < (LU.actDur || 2));
      var want = 'idle';
      if (R.mode === 'greet') want = 'wave';
      else if (R.mode === 'settle' && R.settle) want = SPOTS[R.settle.act].pose;
      else if (R.mode === 'action' && (R.act === 'tv' || R.act === 'bed')) want = SPOTS[R.act].pose;
      else if (reacting || talk) want = 'wave';            /* 서 있는 동안 인사·손흔들기·말하기 반응 → santa-wave */
      else if (R.mode === 'action') want = POSES[R.act] ? SPOTS[R.act].pose : 'idle';
      R.want = want; R.bubbleY = (want === 'bed' || want === 'tv') ? 2.35 : 2.62;
      try { LU.headY = (isNum(HEAD_Y[want]) ? HEAD_Y[want] : 2.72); } catch (_) {}
      fadeAll(t, dt, want);

      /* 4) 그림자·링 보정 */
      if (luna) {
        var flatOrSeated = (want === 'bed' || want === 'tv');
        if (luna.ring) luna.ring.visible = !flatOrSeated;
        if (luna.shadow) {
          if (want === 'bed') { luna.shadow.scale.set(2.3, 1.3, 1); }
          else if (want === 'tv') { luna.shadow.scale.set(1.1, 0.9, 1); }
          else { var sh = 1; luna.shadow.scale.set(sh, sh, 1); }
        }
      }

      /* 5) LU 요약(디버그/검수) */
      LU.routine = { act: (R.mode === 'action' || R.mode === 'walk') ? R.act : '', mode: R.mode, want: want, posture: (want === 'bed' || want === 'tv') ? want : '' };
      return true;
    }

    function walkStep(t, dt) {
      if (!R.path || !R.path.length) { R.mode = 'idle'; return; }
      var wp = R.path[R.pathI];
      var dx = wp.x - LU.x, dz = wp.z - LU.z;
      var d = Math.hypot(dx, dz);
      var step = speed * dt;
      if (d <= step) {
        LU.x = wp.x; LU.z = wp.z; R.pathI++;
        if (R.pathI >= R.path.length) {
          /* 도착 */
          var act = R.act; var spot = SPOTS[act];
          if (spot.pose === 'tv' || spot.pose === 'bed') {
            R.mode = 'settle';
            R.settle = { act: act, at: t, dur: 0.34 };
          } else {
            beginAction(act, t);
          }
          return;
        }
      } else {
        var nx = LU.x + (dx / d) * step, nz = LU.z + (dz / d) * step;
        LU.x = nx; LU.z = nz;
        var want = Math.atan2(dx, dz);
        LU.dir += angDelta(want, LU.dir) * Math.min(1, dt * 5.5);
        LU.walk += dt * 7.2;
      }
      LU.moving = true;
    }

    function fadeAll(t, dt, wantKey, hideAll) {
      var kIn = 1 - Math.exp(-dt * 13);
      var kOut = 1 - Math.exp(-dt * 16);
      Object.keys(meshes).forEach(function (key) {
        var m = meshes[key];
        var target = (hideAll || wantKey === null) ? 0 : (key === wantKey ? 1 : 0);
        if (m.op < target) m.op = Math.min(target, m.op + (target - m.op) * kIn + dt * 0.6);
        else if (m.op > target) m.op = Math.max(target, m.op + (target - m.op) * kOut - dt * 0.3);
        if (m.op < 0.004) m.op = 0;
        if (m.mat.opacity !== m.op) m.mat.opacity = m.op;
        var vis = m.op > 0.01;
        if (m.mesh.visible !== vis) m.mesh.visible = vis;
      });
      /* 화면 밖에서도 flat(bed) 메시는 월드 고정이라 그대로 */
    }

    /* ── 공개 API ──────────────────────────────────────────────── */
    var api = {
      version: VERSION,
      update: update,
      greet: greet,
      POSES: POSES,
      SPOTS: SPOTS,
      LINES: LINES,
      setEnabled: function (v) { R.enabled = !!v; },
      isSuspended: function () { return R.suspended; },
      isPosture: function () { return (R.want === 'bed' || R.want === 'tv'); },
      isBed: function () { return R.want === 'bed'; },
      want: function () { return R.want; },
      forceAct: function (act, t) {
        t = (t === undefined) ? R._t : t;
        if (act === 'greet') return greet('force');
        if (act === 'home') { R.act = ''; R.mode = 'idle'; R.path = null; LU.x = HOME.x; LU.z = HOME.z; R.nextThinkAt = t + rnd(2, 4); return true; }
        if (!SPOTS[act]) return false;
        R.act = act; R.path = null; R.mode = 'idle';
        planToward(SPOTS[act]); R.mode = 'walk';
        if (findPath === null) { var s = SPOTS[act]; LU.x = s.approach.x; LU.z = s.approach.z; R.path = []; R.mode = 'settle'; R.settle = { act: act, at: t, dur: 0.01 }; }
        return true;
      },
      state: function () {
        return { version: VERSION, enabled: R.enabled, suspended: R.suspended, mode: R.mode, act: R.act, lastAct: R.lastAct,
          x: Math.round(LU.x * 100) / 100, z: Math.round(LU.z * 100) / 100, dir: Math.round(LU.dir * 1000) / 1000,
          moving: !!LU.moving, actEndsAt: Math.round(R.actEndsAt * 10) / 10, nextThinkAt: Math.round(R.nextThinkAt * 10) / 10,
          want: R.want, headY: isNum(LU.headY) ? LU.headY : HEAD_Y.idle,
          greetUntil: Math.round(R.greetUntil * 10) / 10, bubble: LU.bub || '', bubbleOn: !!(LU.bub && R._t < LU.bubUntil),
          op: Object.keys(meshes).reduce(function (o, k) { o[k] = Math.round(meshes[k].op * 100) / 100; return o; }, {}) };
      },
      dispose: function () {
        Object.keys(meshes).forEach(function (key) {
          var m = meshes[key];
          try { if (m.mesh.parent) m.mesh.parent.remove(m.mesh); } catch (_) {}
          try { m.mesh.geometry.dispose(); m.mat.dispose(); m.tex.dispose(); } catch (_) {}
        });
        try { if (poseG.parent) poseG.parent.remove(poseG); } catch (_) {}
      },
    };
    return api;
  }

  var EXPORT = { version: VERSION, create: create, POSES: POSES, SPOTS: SPOTS, LINES: LINES, HOME: HOME, WALK_SPEED: WALK_SPEED };
  root.ML_LUNA_ROUTINE = EXPORT;
  if (typeof module !== 'undefined' && module.exports) module.exports = EXPORT;
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this));

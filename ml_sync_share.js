/*! ml_sync_share.js — 마켓라이브 v4.12.94 『로그인 없는 동기화 · 작도 공유 링크 · 차트 프리셋』 독립 모듈 v1.0.0
 * ─ 로그인 0 · 이메일 0 · 개인정보 0 — 서버에는 무작위 syncKey 의 SHA-256 해시 + 시장 설정 JSON 만.
 * ─ 외부 CDN·라이브러리 0 — QR 코드도 순수 JS(Model 2, Version 2~6, ECC L/M) SVG 생성기 내장.
 * ─ 기존 파일 수정 0 · 의존성 0 (이 파일 하나만 얹으면 된다)
 * ─ 연동: index.html 에서 `ml_sync_share.js?v=4.12.94` 한 줄(defer) — 자세한 훅은 integration_guide.md
 * ─ 공개 API: window.MLSyncShare = { VERSION, sync, share, presets, qr, _test }
 *
 *   ① sync.init({ workerBase, getPayload, applyPayload, onChange?, debounceMs? })
 *      sync.startPairing()  → { ok, pairCode:'482-910', code6, qrSvg, qrText, expiresAt }
 *      sync.joinByCode('482-910') → syncKey 교환 + 즉시 풀 동기화
 *      sync.pushNow() / sync.schedulePush() (변경 후 3초 디바운스 · 256KB 검증 · updatedAt 충돌 방지)
 *      sync.pullNow() (앱 포커스/오픈 시 자동) · sync.rotateKey() · sync.disconnect()
 *      sync.openModal() — 초보자 10초 컷 사용법(3스텝 그림 카드 · 탭 2개 · FAQ 3줄) 내장
 *
 *   ② share.encodeChartState({ sym, tf, ind, indCfg, drawings }) → 'mlc1:...' (base64url)
 *      share.decodeChartState(encoded) → { ok:true, sym, tf, ind, indCfg, drawings, dropped }
 *      share.buildShareUrl(baseUrl, state) → https://marketlive.kr/?chart=mlc1%3A...
 *      share.openShareModal({ item, state }) · share.openReceivedModal(state, { onSave })
 *
 *   ③ presets.list() · presets.save({ name, ind, indCfg }) · presets.remove(id)
 *      presets.exportLink(preset|id) · presets.decodeLink(urlOrCode) · presets.openModal({ curInd, curCfg, onApply })
 *      기본 프리셋 4종: ⚡ 단타(EMA9/21+VWAP+거래량) · 🌊 스윙(MA5/20/60/120+볼린저+MACD)
 *                      🌙 야간선물(VWAP+스토캐스틱+이평) · ☁️ 구름대(일목균형표+RSI)
 *
 * ─ 테스트: node scratch_v41294/test_sync_share.mjs (100% PASS) · 문법: node --check
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(root);
  else root.MLSyncShare = factory(root);
})(typeof globalThis !== 'undefined' ? globalThis : this, function (root) {
  'use strict';

  var VERSION = '1.0.0';
  var DOC = (typeof document !== 'undefined') ? document : null;

  /* ═════════════════════════════ 공통 유틸 ═════════════════════════════ */
  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return c === '&' ? '&amp;' : c === '<' ? '&lt;' : c === '>' ? '&gt;' : c === '"' ? '&quot;' : '&#39;';
    });
  }
  function nowMs() { return Date.now(); }
  function kstParts(ts) {
    var d = new Date(ts + 9 * 3600000);
    return { y: d.getUTCFullYear(), m: d.getUTCMonth() + 1, d: d.getUTCDate(), hh: d.getUTCHours(), mi: d.getUTCMinutes() };
  }
  function fmtAgo(ts) {
    if (!ts) return '아직 없음';
    var diff = nowMs() - ts;
    if (diff < 0) diff = 0;
    if (diff < 10000) return '방금 전';
    if (diff < 60000) return Math.round(diff / 1000) + '초 전';
    if (diff < 3600000) return Math.floor(diff / 60000) + '분 전';
    if (diff < 86400000) return Math.floor(diff / 3600000) + '시간 전';
    var p = kstParts(ts);
    return p.y + '.' + pad2(p.m) + '.' + pad2(p.d) + ' ' + pad2(p.hh) + ':' + pad2(p.mi);
  }
  function fmtCountdown(ms) {
    if (!(ms > 0)) return '0:00';
    var s = Math.ceil(ms / 1000);
    return Math.floor(s / 60) + ':' + pad2(s % 60);
  }
  /* '482910' → '482-910' · '482-910' / '482 910' / '４８２９１０' → '482910' */
  function digitsOnly(raw) {
    return String(raw == null ? '' : raw)
      .replace(/[\uFF10-\uFF19]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); })
      .replace(/[^0-9]/g, '');
  }
  function normalizeCode(raw) { var d = digitsOnly(raw); return d.length === 6 ? d : ''; }
  function fmtCode(code6) { var d = digitsOnly(code6); return d.length === 6 ? d.slice(0, 3) + '-' + d.slice(3) : String(code6 == null ? '' : code6); }

  /* UTF-8 (TextEncoder 없이도 동작) */
  function utf8Bytes(str) {
    var s = String(str == null ? '' : str), out = [], i, c, c2;
    for (i = 0; i < s.length; i++) {
      c = s.charCodeAt(i);
      if (c >= 0xD800 && c <= 0xDBFF && i + 1 < s.length) {
        c2 = s.charCodeAt(i + 1);
        if (c2 >= 0xDC00 && c2 <= 0xDFFF) { c = 0x10000 + ((c - 0xD800) << 10) + (c2 - 0xDC00); i++; }
      }
      if (c < 0x80) out.push(c);
      else if (c < 0x800) out.push(0xC0 | (c >> 6), 0x80 | (c & 63));
      else if (c < 0x10000) out.push(0xE0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
      else out.push(0xF0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    }
    return out;
  }
  function utf8Decode(bytes) {
    if (typeof TextDecoder !== 'undefined') {
      return new TextDecoder('utf-8', { fatal: true }).decode(bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes));
    }
    var out = '', i = 0, c, b;
    while (i < bytes.length) {
      c = bytes[i++];
      if (c < 0x80) out += String.fromCharCode(c);
      else if (c >= 0xC2 && c < 0xE0) { out += String.fromCharCode(((c & 31) << 6) | (bytes[i++] & 63)); }
      else if (c >= 0xE0 && c < 0xF0) {
        b = ((c & 15) << 12) | ((bytes[i++] & 63) << 6) | (bytes[i++] & 63);
        out += String.fromCharCode(b);
      } else {
        b = ((c & 7) << 18) | ((bytes[i++] & 63) << 12) | ((bytes[i++] & 63) << 6) | (bytes[i++] & 63);
        b -= 0x10000;
        out += String.fromCharCode(0xD800 + (b >> 10), 0xDC00 + (b & 1023));
      }
    }
    return out;
  }
  function b64urlEncode(str) {
    var bytes = utf8Bytes(str), bin = '', i;
    for (i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    var b64;
    if (typeof btoa === 'function') b64 = btoa(bin);
    else if (typeof Buffer !== 'undefined') b64 = Buffer.from(bin, 'binary').toString('base64');
    else throw new Error('base64 unavailable');
    return b64.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function b64urlDecode(s) {
    var t = String(s).replace(/-/g, '+').replace(/_/g, '/');
    if (!/^[A-Za-z0-9+/]*={0,2}$/.test(t)) throw new Error('bad base64url');
    while (t.length % 4) t += '=';
    var bin;
    if (typeof atob === 'function') bin = atob(t);
    else if (typeof Buffer !== 'undefined') bin = Buffer.from(t, 'base64').toString('binary');
    else throw new Error('base64 unavailable');
    var bytes = new Uint8Array(bin.length), i;
    for (i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return utf8Decode(bytes);
  }
  /* 위험 키(__proto__ · constructor · prototype) 가 들어오면 즉시 거부 */
  function safeJsonParse(text, maxLen) {
    if (typeof text !== 'string') return { ok: false, error: 'bad_json' };
    if (text.length > (maxLen || 120000)) return { ok: false, error: 'too_long' };
    try {
      var bad = false;
      var value = JSON.parse(text, function (k, v) {
        if (k === '__proto__' || k === 'constructor' || k === 'prototype') { bad = true; }
        return v;
      });
      if (bad) return { ok: false, error: 'unsafe' };
      return { ok: true, value: value };
    } catch (_) { return { ok: false, error: 'bad_json' }; }
  }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }

  /* ═══════════════════════════════════════════════════════════════════════════
     QR 코드 — QR Code Model 2 · Version 2~6 · Error Correction L/M · Byte 모드
     (ISO/IEC 18004 · 외부 라이브러리 0 · GF(256)/Reed-Solomon 직접 구현)
     ═══════════════════════════════════════════════════════════════════════════ */
  var QR_GF_EXP = new Uint8Array(512), QR_GF_LOG = new Uint8Array(256);
  (function () {
    var x = 1, i;
    for (i = 0; i < 255; i++) { QR_GF_EXP[i] = x; QR_GF_LOG[x] = i; x <<= 1; if (x & 0x100) x ^= 0x11D; }
    for (i = 255; i < 512; i++) QR_GF_EXP[i] = QR_GF_EXP[i - 255];
  })();
  function gfMul(a, b) { return (a === 0 || b === 0) ? 0 : QR_GF_EXP[QR_GF_LOG[a] + QR_GF_LOG[b]]; }

  /* 바이트 모드 최대 글자 수 (Version 2~6) */
  var QR_CAP = {
    L: { 2: 32, 3: 53, 4: 78, 5: 106, 6: 134 },
    M: { 2: 26, 3: 42, 4: 62, 5: 84, 6: 106 }
  };
  /* [ecPerBlock, group1Count, group1DataCW, group2Count, group2DataCW] */
  var QR_BLOCKS = {
    '2L': [10, 1, 34, 0, 0], '2M': [16, 1, 28, 0, 0],
    '3L': [15, 1, 55, 0, 0], '3M': [26, 1, 44, 0, 0],
    '4L': [20, 1, 80, 0, 0], '4M': [18, 2, 32, 0, 0],
    '5L': [26, 1, 108, 0, 0], '5M': [24, 2, 43, 0, 0],
    '6L': [18, 2, 68, 0, 0], '6M': [16, 4, 27, 0, 0]
  };
  /* 정렬 패턴 중심 좌표 (Version 2~6) */
  var QR_ALIGN = { 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34] };
  var QR_ECL_BITS = { L: 1, M: 0, Q: 3, H: 2 };

  function rsDivisor(degree) {
    var result = new Array(degree), i, j, root = 1;
    for (i = 0; i < degree - 1; i++) result[i] = 0;
    result[degree - 1] = 1;
    for (i = 0; i < degree; i++) {
      for (j = 0; j < degree; j++) {
        result[j] = gfMul(result[j], root);
        if (j + 1 < degree) result[j] ^= result[j + 1];
      }
      root = gfMul(root, 2);
    }
    return result;
  }
  function rsRemainder(data, divisor) {
    var result = new Array(divisor.length), i, j, factor;
    for (i = 0; i < divisor.length; i++) result[i] = 0;
    for (i = 0; i < data.length; i++) {
      factor = data[i] ^ result.shift();
      result.push(0);
      for (j = 0; j < divisor.length; j++) result[j] ^= gfMul(divisor[j], factor);
    }
    return result;
  }

  function qrPick(text, opts) {
    opts = opts || {};
    var bytes = utf8Bytes(text);
    var levels = opts.ecl ? [String(opts.ecl).toUpperCase()] : ['M', 'L'];
    var minV = opts.version ? Number(opts.version) : (Number(opts.minVersion) || 2);
    var maxV = opts.version ? Number(opts.version) : (Number(opts.maxVersion) || 6);
    if (minV < 2) minV = 2;
    if (maxV > 6) maxV = 6;
    for (var li = 0; li < levels.length; li++) {
      var ecl = levels[li];
      if (ecl !== 'L' && ecl !== 'M') continue;
      for (var v = minV; v <= maxV; v++) {
        if (bytes.length <= QR_CAP[ecl][v]) return { bytes: bytes, version: v, ecl: ecl };
      }
    }
    return null;
  }

  function qrDataCodewords(bytes, version, ecl) {
    var blk = QR_BLOCKS[version + ecl];
    var totalData = blk[1] * blk[2] + blk[3] * blk[4];
    var bits = [], i, k, t, p, x;
    function push(val, len) { for (var b = len - 1; b >= 0; b--) bits.push((val >>> b) & 1); }
    push(0x4, 4);                 /* Byte mode 0100 */
    push(bytes.length, 8);        /* 버전 1~9 = 8비트 */
    for (i = 0; i < bytes.length; i++) push(bytes[i], 8);
    var capBits = totalData * 8;
    var term = Math.min(4, capBits - bits.length);
    for (t = 0; t < term; t++) bits.push(0);
    while (bits.length % 8 !== 0) bits.push(0);
    var cw = [];
    for (p = 0; p < bits.length; p += 8) {
      x = 0;
      for (k = 0; k < 8; k++) x = (x << 1) | bits[p + k];
      cw.push(x);
    }
    var pad = [0xEC, 0x11], pi = 0;
    while (cw.length < totalData) { cw.push(pad[pi & 1]); pi++; }
    return cw;
  }

  function qrFinalCodewords(bytes, version, ecl) {
    var blk = QR_BLOCKS[version + ecl];
    var ecLen = blk[0], g1n = blk[1], g1d = blk[2], g2n = blk[3], g2d = blk[4];
    var data = qrDataCodewords(bytes, version, ecl);
    var blocks = [], pos = 0, i, j;
    for (i = 0; i < g1n; i++) { blocks.push(data.slice(pos, pos + g1d)); pos += g1d; }
    for (i = 0; i < g2n; i++) { blocks.push(data.slice(pos, pos + g2d)); pos += g2d; }
    var divisor = rsDivisor(ecLen);
    var ecBlocks = [];
    for (i = 0; i < blocks.length; i++) ecBlocks.push(rsRemainder(blocks[i], divisor));
    var out = [];
    var maxLen = Math.max(g1d, g2d);
    for (i = 0; i < maxLen; i++) for (j = 0; j < blocks.length; j++) if (i < blocks[j].length) out.push(blocks[j][i]);
    for (i = 0; i < ecLen; i++) for (j = 0; j < blocks.length; j++) out.push(ecBlocks[j][i]);
    return out;
  }

  function formatBits(ecl, mask) {
    var data = (QR_ECL_BITS[ecl] << 3) | mask;
    var rem = data, i;
    for (i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
    return ((data << 10) | rem) ^ 0x5412;
  }
  /* bits 의 i번째 비트(LSB=0) — Nayuki 좌표계와 같은 (x=열, y=행) */
  function writeFormat(m, size, bits) {
    function b(i) { return ((bits >>> i) & 1) !== 0; }
    var i;
    for (i = 0; i <= 5; i++) m[i][8] = b(i);               /* (x=8, y=i) */
    m[7][8] = b(6);
    m[8][8] = b(7);
    m[8][7] = b(8);
    for (i = 9; i < 15; i++) m[8][14 - i] = b(i);          /* (x=14-i, y=8) */
    for (i = 0; i < 8; i++) m[8][size - 1 - i] = b(i);     /* (x=size-1-i, y=8) */
    for (i = 8; i < 15; i++) m[size - 15 + i][8] = b(i);   /* (x=8, y=size-15+i) */
    m[size - 8][8] = true;                                 /* 항상 검정 */
  }
  function reserveFormat(isFn, size) {
    var i;
    for (i = 0; i <= 5; i++) isFn[i][8] = true;
    isFn[7][8] = true; isFn[8][8] = true; isFn[8][7] = true;
    for (i = 9; i < 15; i++) isFn[8][14 - i] = true;
    for (i = 0; i < 8; i++) isFn[8][size - 1 - i] = true;
    for (i = 8; i < 15; i++) isFn[size - 15 + i][8] = true;
    isFn[size - 8][8] = true;
  }
  function qrMaskBit(mask, x, y) {
    switch (mask) {
      case 0: return (x + y) % 2 === 0;
      case 1: return y % 2 === 0;
      case 2: return x % 3 === 0;
      case 3: return (x + y) % 3 === 0;
      case 4: return (Math.floor(y / 2) + Math.floor(x / 3)) % 2 === 0;
      case 5: return (x * y) % 2 + (x * y) % 3 === 0;
      case 6: return ((x * y) % 2 + (x * y) % 3) % 2 === 0;
      case 7: return ((x + y) % 2 + (x * y) % 3) % 2 === 0;
    }
    return false;
  }
  function qrPenalty(m, size) {
    var p = 0, x, y, run, prev, c, dark = 0, total = size * size;
    /* 규칙 1 — 같은 색 5칸 이상 연속 */
    for (y = 0; y < size; y++) {
      run = 1; prev = m[y][0];
      for (x = 1; x < size; x++) {
        if (m[y][x] === prev) run++;
        else { if (run >= 5) p += 3 + (run - 5); prev = m[y][x]; run = 1; }
      }
      if (run >= 5) p += 3 + (run - 5);
    }
    for (x = 0; x < size; x++) {
      run = 1; prev = m[0][x];
      for (y = 1; y < size; y++) {
        if (m[y][x] === prev) run++;
        else { if (run >= 5) p += 3 + (run - 5); prev = m[y][x]; run = 1; }
      }
      if (run >= 5) p += 3 + (run - 5);
    }
    /* 규칙 2 — 2×2 같은 색 블록 */
    for (y = 0; y < size - 1; y++) for (x = 0; x < size - 1; x++) {
      c = m[y][x];
      if (c === m[y][x + 1] && c === m[y + 1][x] && c === m[y + 1][x + 1]) p += 3;
    }
    /* 규칙 3 — 파인더 비슷한 패턴(1:1:3:1:1 + 밝은 4칸) */
    var P1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0], P2 = [0, 0, 0, 0, 1, 0, 1, 1, 1, 0, 1];
    function hit(seq, idx, pat) {
      for (var k = 0; k < 11; k++) if (seq[idx + k] !== !!pat[k]) return false;
      return true;
    }
    var col = new Array(size), i;
    for (y = 0; y < size; y++) {
      for (x = 0; x <= size - 11; x++) if (hit(m[y], x, P1) || hit(m[y], x, P2)) p += 40;
    }
    for (x = 0; x < size; x++) {
      for (y = 0; y < size; y++) col[y] = m[y][x];
      for (y = 0; y <= size - 11; y++) if (hit(col, y, P1) || hit(col, y, P2)) p += 40;
    }
    /* 규칙 4 — 검정 비율 50% 편차 */
    for (y = 0; y < size; y++) for (x = 0; x < size; x++) if (m[y][x]) dark++;
    p += Math.floor(Math.abs(dark * 100 / total - 50) / 5) * 10;
    return p;
  }
  function qrBaseMatrix(codewords, version, ecl) {
    var size = 17 + 4 * version, x, y, i, j;
    var m = [], isFn = [];
    for (y = 0; y < size; y++) { m.push(new Array(size)); isFn.push(new Array(size)); for (x = 0; x < size; x++) { m[y][x] = false; isFn[y][x] = false; } }
    function setFn(xx, yy, dark) { if (xx < 0 || yy < 0 || xx >= size || yy >= size) return; m[yy][xx] = dark; isFn[yy][xx] = true; }
    function finder(cx, cy) {
      for (var dy = -4; dy <= 4; dy++) for (var dx = -4; dx <= 4; dx++) {
        var dist = Math.max(Math.abs(dx), Math.abs(dy));
        setFn(cx + dx, cy + dy, dist !== 2 && dist !== 4);
      }
    }
    finder(3, 3); finder(size - 4, 3); finder(3, size - 4);
    /* 타이밍 패턴 */
    for (i = 0; i < size; i++) {
      if (!isFn[6][i]) setFn(i, 6, i % 2 === 0);
      if (!isFn[i][6]) setFn(6, i, i % 2 === 0);
    }
    /* 정렬 패턴 */
    var pos = QR_ALIGN[version];
    for (i = 0; i < pos.length; i++) for (j = 0; j < pos.length; j++) {
      var px = pos[i], py = pos[j];
      if (isFn[py][px]) continue;
      for (var dy = -2; dy <= 2; dy++) for (var dx = -2; dx <= 2; dx++) {
        setFn(px + dx, py + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
      }
    }
    /* 형식 정보 자리 예약(더미 0) + 다크 모듈 */
    writeFormat(m, size, 0);
    reserveFormat(isFn, size);
    /* 데이터 배치 — 오른쪽 두 열씩 지그재그, 세로 타이밍 열(6) 건너뜀 */
    var bit = 0, totalBits = codewords.length * 8;
    for (var right = size - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;
      for (var vert = 0; vert < size; vert++) {
        for (j = 0; j < 2; j++) {
          x = right - j;
          var upward = ((right + 1) & 2) === 0;
          y = upward ? size - 1 - vert : vert;
          if (!isFn[y][x] && bit < totalBits) {
            m[y][x] = ((codewords[bit >>> 3] >>> (7 - (bit & 7))) & 1) !== 0;
            bit++;
          }
        }
      }
    }
    return { modules: m, isFn: isFn, size: size };
  }
  function qrEncode(text, opts) {
    opts = opts || {};
    var pick = qrPick(text, opts);
    if (!pick) return { ok: false, error: 'too_long' };
    var cw = qrFinalCodewords(pick.bytes, pick.version, pick.ecl);
    var base = qrBaseMatrix(cw, pick.version, pick.ecl);
    var size = base.size;
    var masks = (opts.mask != null && opts.mask !== '' && isFinite(Number(opts.mask))) ? [Number(opts.mask) | 0] : [0, 1, 2, 3, 4, 5, 6, 7];
    var best = null, bestMask = -1, bestPen = Infinity;
    for (var mi = 0; mi < masks.length; mi++) {
      var mask = masks[mi];
      if (mask < 0 || mask > 7) continue;
      var mm = [], x, y;
      for (y = 0; y < size; y++) mm.push(base.modules[y].slice());
      for (y = 0; y < size; y++) for (x = 0; x < size; x++) {
        if (!base.isFn[y][x] && qrMaskBit(mask, x, y)) mm[y][x] = !mm[y][x];
      }
      writeFormat(mm, size, formatBits(pick.ecl, mask));
      var pen = qrPenalty(mm, size);
      if (pen < bestPen) { bestPen = pen; bestMask = mask; best = mm; }
    }
    return { ok: true, version: pick.version, ecl: pick.ecl, mask: bestMask, size: size, modules: best, penalty: bestPen };
  }
  function qrSvg(text, opts) {
    opts = opts || {};
    var r = qrEncode(text, opts);
    if (!r.ok) return '';
    var margin = opts.margin != null ? Math.max(0, Math.min(12, Number(opts.margin) || 0)) : 4;
    var n = r.size + margin * 2;
    var dark = opts.dark || '#0b1220';
    var light = opts.light || '#ffffff';
    var path = '', x, y, run;
    for (y = 0; y < r.size; y++) {
      x = 0;
      while (x < r.size) {
        if (!r.modules[y][x]) { x++; continue; }
        run = 1;
        while (x + run < r.size && r.modules[y][x + run]) run++;
        path += 'M' + (x + margin) + ' ' + (y + margin) + 'h' + run + 'v1h-' + run + 'z';
        x += run;
      }
    }
    var px = opts.px ? ' width="' + (Number(opts.px) | 0) + '" height="' + (Number(opts.px) | 0) + '"' : '';
    var label = esc(opts.label || '기기 연결 QR 코드');
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + n + ' ' + n + '"' + px + ' shape-rendering="crispEdges" role="img" aria-label="' + label + '">' +
      '<rect width="' + n + '" height="' + n + '" fill="' + esc(light) + '"/>' +
      '<path d="' + path + '" fill="' + esc(dark) + '"/></svg>';
  }
  /* 테스트용 — 형식 정보(15비트) 읽기: { ecl, mask } 또는 null */
  function qrReadFormat(modules) {
    var bits = 0, i;
    for (i = 0; i <= 5; i++) if (modules[i][8]) bits |= (1 << i);
    if (modules[7][8]) bits |= (1 << 6);
    if (modules[8][8]) bits |= (1 << 7);
    if (modules[8][7]) bits |= (1 << 8);
    for (i = 9; i < 15; i++) if (modules[8][14 - i]) bits |= (1 << i);
    var raw = bits ^ 0x5412;
    var data = (raw >>> 10) & 31;
    var rem = raw & 1023;
    var chk = data;
    for (i = 0; i < 10; i++) chk = ((chk << 1) ^ ((chk >>> 9) * 0x537)) & 1023;
    if (chk !== rem) return null;
    var eclBits = (data >>> 3) & 3, mask = data & 7, ecl = null;
    for (var k in QR_ECL_BITS) if (QR_ECL_BITS[k] === eclBits) ecl = k;
    return { ecl: ecl, mask: mask };
  }

  /* ═══════════════════════════════════════════════════════════════════════════
     ② 작도 포함 실시간 차트 1초 공유 링크 — DB 0원 · base64url(mlc1:...)
     ═══════════════════════════════════════════════════════════════════════════ */
  var SHARE_PREFIX = 'mlc1:';
  var PRESET_PREFIX = 'mlp1:';
  var SHARE_MAX_DRAWINGS = 40;
  var SHARE_MAX_ENCODED = 5500;
  var SHARE_MAX_DECODE = 8000;
  var TF_ALLOWED = ['1m', '3m', '5m', '15m', '30m', '60m', '120m', '240m', '360m', '480m', 'D', 'W', 'MO', 'Y'];
  var TF_LABEL = { '1m': '1분', '3m': '3분', '5m': '5분', '15m': '15분', '30m': '30분', '60m': '1시간', '120m': '2시간', '240m': '4시간', '360m': '6시간', '480m': '8시간', D: '일봉', W: '주봉', MO: '월봉', Y: '년봉' };
  var IND_KEYS = ['vol', 'ma', 'ema', 'vwap', 'bb', 'rsi', 'macd', 'stoch', 'ichimoku', 'profile'];
  /* 라벨·아이콘은 v4.12.93 app.js IND_CHIPS 와 1:1 */
  var IND_META = {
    vol: { ko: '거래량', emoji: '📊' },
    ma: { ko: '이평선', emoji: '📈' },
    ema: { ko: 'EMA', emoji: '〰️' },
    vwap: { ko: 'VWAP', emoji: '⚖️' },
    bb: { ko: '볼린저', emoji: '🎯' },
    rsi: { ko: 'RSI', emoji: '⚡' },
    macd: { ko: 'MACD', emoji: '📊' },
    stoch: { ko: '스토캐스틱', emoji: '🌀' },
    ichimoku: { ko: '일목균형표', emoji: '☁️' },
    profile: { ko: '매물대', emoji: '📶' }
  };
  /* 작도 도구 = v4.12.93 app.js DRAW_TOOLS 와 1:1 (세 점 도형: longpos·shortpos·channel) */
  var DRAW_KINDS = ['trend', 'hline', 'vline', 'quarters', 'fib', 'ruler', 'longpos', 'shortpos', 'rect', 'channel'];
  var DRAW_NEED3 = { longpos: 1, shortpos: 1, channel: 1 };

  function tfLabel(tf) { return TF_LABEL[tf] || String(tf || ''); }

  function sanitizeSym(sym) {
    var s = String(sym == null ? '' : sym).trim();
    return /^[A-Za-z0-9._^=:-]{1,24}$/.test(s) ? s : '';
  }
  function roundPrice(v) {
    if (!isFinite(v)) return NaN;
    if (v === 0) return 0;
    var r = Number(v.toPrecision(9));
    return isFinite(r) ? r : v;
  }
  function sanitizeIndFlags(raw) {
    var out = {}, has = false, i, k;
    for (i = 0; i < IND_KEYS.length; i++) { k = IND_KEYS[i]; out[k] = false; }
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return { ok: true, ind: out, any: false };
    for (i = 0; i < IND_KEYS.length; i++) {
      k = IND_KEYS[i];
      if (raw[k] === true || raw[k] === 1 || raw[k] === '1' || raw[k] === 'true') { out[k] = true; has = true; }
    }
    return { ok: true, ind: out, any: has };
  }
  /* 숫자만 허용 — null·true·''·'abc' 를 0 으로 몰래 바꾸지 않는다 */
  function toNumStrict(x) {
    if (typeof x === 'number') return isFinite(x) ? x : NaN;
    if (typeof x === 'string' && x.trim() !== '') { var n = Number(x); return isFinite(n) ? n : NaN; }
    return NaN;
  }
  function intIn(v, lo, hi) {
    var n = toNumStrict(v);
    if (!isFinite(n)) return null;
    n = Math.round(n);
    return (n >= lo && n <= hi) ? n : null;
  }
  function numIn(v, lo, hi) {
    var n = toNumStrict(v);
    if (!isFinite(n)) return null;
    return (n >= lo && n <= hi) ? Math.round(n * 100) / 100 : null;
  }
  function intList(v, lo, hi, maxN, minN) {
    if (!Array.isArray(v)) return null;
    if (v.length < (minN || 1) || v.length > maxN) return null;
    var out = [], i, n;
    for (i = 0; i < v.length; i++) {
      n = intIn(v[i], lo, hi);
      if (n == null) return null;
      if (out.indexOf(n) < 0) out.push(n);
    }
    return out.length >= (minN || 1) ? out : null;
  }
  function sanitizeIndCfg(raw) {
    /* v4.12.93 app.js IND_DEF_CFG 와 같은 모양 —
       { ma:[..], ema:[..], bb:{len,mult}, rsi:{len}, macd:{fast,slow,sig}, stoch:{k,d,smooth},
         ichimoku:{tenkan,kijun,senkouB,disp}, vwap:{mode:'session'|'all'} }
       구형(배열·숫자)도 받아서 같은 모양으로 올려 준다. */
    var out = {};
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return { ok: true, cfg: out };
    var v, bp, bm, rl, mf, ms, mg, sk, sd, ss, it, ik, ib, id, vm;
    if (raw.ma != null) { v = intList(raw.ma, 2, 400, 4, 1); if (v) out.ma = v; }
    if (raw.ema != null) { v = intList(raw.ema, 2, 400, 4, 1); if (v) out.ema = v; }
    if (raw.bb != null) {
      if (Array.isArray(raw.bb)) { bp = intIn(raw.bb[0], 2, 200); bm = numIn(raw.bb[1], 0.5, 5); }
      else if (typeof raw.bb === 'object') { bp = intIn(raw.bb.len, 2, 200); bm = numIn(raw.bb.mult, 0.5, 5); }
      if (bp != null && bm != null) out.bb = { len: bp, mult: bm };
    }
    if (raw.rsi != null) {
      rl = (typeof raw.rsi === 'object' && !Array.isArray(raw.rsi)) ? intIn(raw.rsi.len, 2, 100) : intIn(raw.rsi, 2, 100);
      if (rl != null) out.rsi = { len: rl };
    }
    if (raw.macd != null) {
      if (Array.isArray(raw.macd)) { mf = intIn(raw.macd[0], 2, 100); ms = intIn(raw.macd[1], 3, 200); mg = intIn(raw.macd[2], 2, 100); }
      else if (typeof raw.macd === 'object') { mf = intIn(raw.macd.fast, 2, 100); ms = intIn(raw.macd.slow, 3, 200); mg = intIn(raw.macd.sig, 2, 100); }
      if (mf != null && ms != null && mg != null && ms > mf) out.macd = { fast: mf, slow: ms, sig: mg };
    }
    if (raw.stoch != null) {
      if (Array.isArray(raw.stoch)) { sk = intIn(raw.stoch[0], 2, 100); sd = intIn(raw.stoch[1], 1, 50); ss = intIn(raw.stoch[2], 1, 50); }
      else if (typeof raw.stoch === 'object') { sk = intIn(raw.stoch.k, 2, 100); sd = intIn(raw.stoch.d, 1, 50); ss = intIn(raw.stoch.smooth, 1, 50); }
      if (sk != null && sd != null && ss != null) out.stoch = { k: sk, d: sd, smooth: ss };
    }
    if (raw.ichimoku != null) {
      if (Array.isArray(raw.ichimoku)) { it = intIn(raw.ichimoku[0], 2, 400); ik = intIn(raw.ichimoku[1], 3, 400); ib = intIn(raw.ichimoku[2], 4, 400); id = 26; }
      else if (typeof raw.ichimoku === 'object') {
        it = intIn(raw.ichimoku.tenkan, 2, 400); ik = intIn(raw.ichimoku.kijun, 3, 400); ib = intIn(raw.ichimoku.senkouB, 4, 400);
        id = (raw.ichimoku.disp == null ? 26 : intIn(raw.ichimoku.disp, 1, 400));
      }
      if (it != null && ik != null && ib != null && id != null && ik > it && ib > ik) out.ichimoku = { tenkan: it, kijun: ik, senkouB: ib, disp: id };
    }
    if (raw.vwap != null) {
      vm = (typeof raw.vwap === 'string') ? raw.vwap : (typeof raw.vwap === 'object' && !Array.isArray(raw.vwap) ? raw.vwap.mode : null);
      if (typeof vm === 'string' && /^[a-z]{1,10}$/.test(vm)) out.vwap = { mode: vm };
    }
    return { ok: true, cfg: out };
  }
  function sanitizePoint(p) {
    if (!p || typeof p !== 'object' || Array.isArray(p)) return null;
    var t = toNumStrict(p.t), v = toNumStrict(p.v);
    if (!isFinite(t) || !isFinite(v)) return null;
    if (t < 0 || t > 4102444800000) return null;
    if (Math.abs(v) > 1e12) return null;
    var rv = roundPrice(v);
    if (!isFinite(rv)) return null;
    return { t: Math.round(t), v: rv };
  }
  function sanitizeDrawing(d) {
    if (!d || typeof d !== 'object' || Array.isArray(d)) return null;
    var k = String(d.k || '');
    if (DRAW_KINDS.indexOf(k) < 0) return null;
    if (k === 'hline') {
      var hv = toNumStrict(d.v);
      if (!isFinite(hv) || Math.abs(hv) > 1e12) return null;
      var rv = roundPrice(hv);
      return isFinite(rv) ? { k: 'hline', v: rv } : null;
    }
    if (k === 'vline') {
      var ht = toNumStrict(d.t);
      if (!isFinite(ht) || ht < 0 || ht > 4102444800000) return null;
      return { k: 'vline', t: Math.round(ht) };
    }
    var a = sanitizePoint(d.a), b = sanitizePoint(d.b);
    if (!a || !b) return null;
    var out = { k: k, a: a, b: b };
    if (DRAW_NEED3[k]) {
      var c = d.c != null ? sanitizePoint(d.c) : null;
      if (!c) return null;                     /* 롱/숏 손익비·평행채널은 세 점 필수 */
      out.c = c;
    }
    return out;
  }
  function drawingsToWire(list) {
    var out = [], i, d;
    for (i = 0; i < list.length; i++) {
      d = list[i];
      if (d.k === 'hline') out.push(['hline', d.v]);
      else if (d.k === 'vline') out.push(['vline', d.t]);
      else if (d.c) out.push([d.k, d.a.t, d.a.v, d.b.t, d.b.v, d.c.t, d.c.v]);
      else out.push([d.k, d.a.t, d.a.v, d.b.t, d.b.v]);
    }
    return out;
  }
  function drawingFromWire(arr) {
    if (!Array.isArray(arr) || arr.length < 2) return null;
    var k = String(arr[0] || '');
    if (DRAW_KINDS.indexOf(k) < 0) return null;
    if (k === 'hline') { return sanitizeDrawing({ k: 'hline', v: arr[1] }); }
    if (k === 'vline') { return sanitizeDrawing({ k: 'vline', t: arr[1] }); }
    if (arr.length !== 5 && arr.length !== 7) return null;
    var o = { k: k, a: { t: arr[1], v: arr[2] }, b: { t: arr[3], v: arr[4] } };
    if (arr.length === 7) o.c = { t: arr[5], v: arr[6] };
    return sanitizeDrawing(o);
  }

  /* 상태 정규화 — 알 수 없는 키는 버리고, 허용된 값만 복사(프로토타입 오염·XSS 0) */
  function normalizeShareState(state, opts) {
    opts = opts || {};
    if (!state || typeof state !== 'object' || Array.isArray(state)) return { ok: false, error: 'bad_format' };
    var sym = sanitizeSym(state.sym != null ? state.sym : (state.tk || state.key || ''));
    if (!sym) return { ok: false, error: 'bad_sym' };
    var tf = String(state.tf || 'D');
    if (TF_ALLOWED.indexOf(tf) < 0) return { ok: false, error: 'bad_tf' };
    var indRes = sanitizeIndFlags(state.ind);
    var cfgRes = sanitizeIndCfg(state.indCfg);
    var rawDraw = Array.isArray(state.drawings) ? state.drawings : (Array.isArray(state.drawList) ? state.drawList : []);
    var list = [], i, d;
    for (i = 0; i < rawDraw.length; i++) { d = sanitizeDrawing(rawDraw[i]); if (d) list.push(d); }
    var dropped = Math.max(0, rawDraw.length - list.length);
    var maxD = opts.maxDrawings != null ? Math.max(0, Math.min(SHARE_MAX_DRAWINGS, Number(opts.maxDrawings) || 0)) : SHARE_MAX_DRAWINGS;
    if (list.length > maxD) { dropped += list.length - maxD; list = list.slice(list.length - maxD); }
    function build() {
      var w = { v: 1, s: sym, f: tf };
      var enabled = [], j;
      for (j = 0; j < IND_KEYS.length; j++) if (indRes.ind[IND_KEYS[j]]) enabled.push(IND_KEYS[j]);
      if (enabled.length) w.i = enabled;
      var anyCfg = false, kk;
      for (kk in cfgRes.cfg) if (Object.prototype.hasOwnProperty.call(cfgRes.cfg, kk)) { anyCfg = true; break; }
      if (anyCfg) w.c = cfgRes.cfg;
      if (list.length) w.d = drawingsToWire(list);
      if (dropped > 0) w.x = dropped;
      return w;
    }
    return { ok: true, sym: sym, tf: tf, ind: indRes.ind, indCfg: cfgRes.cfg, drawings: list, dropped: dropped, build: build };
  }

  function encodeChartState(state, opts) {
    var norm = normalizeShareState(state, opts);
    if (!norm.ok) return '';
    var wire = norm.build();
    var enc = SHARE_PREFIX + b64urlEncode(JSON.stringify(wire));
    /* 너무 길면 오래된 선부터 양보하며 안전 상한(5,500자) 안으로 */
    while (enc.length > SHARE_MAX_ENCODED && norm.drawings.length > 0) {
      norm.drawings = norm.drawings.slice(1);
      norm.dropped += 1;
      wire = norm.build();
      enc = SHARE_PREFIX + b64urlEncode(JSON.stringify(wire));
    }
    if (enc.length > SHARE_MAX_ENCODED) return '';
    if (opts && opts.withMeta) return { encoded: enc, dropped: norm.dropped, drawings: norm.drawings.length };
    return enc;
  }
  function shareErrMsg(error) {
    return {
      bad_format: '공유 링크가 조금 이상해요. 링크를 다시 받아 주세요.',
      bad_version: '새 버전에서 만든 링크예요. 앱을 새로고침해 주세요.',
      bad_sym: '어떤 종목 차트인지 읽지 못했어요.',
      bad_tf: '차트 시간 단위를 읽지 못했어요.',
      too_long: '공유 링크가 너무 길어요.',
      too_many: '선이 너무 많아 열 수 없어요.',
      unsafe: '안전하지 않은 내용이 들어 있어 링크를 열지 않았어요.',
      bad_json: '공유 링크가 손상됐어요.',
      none: '공유 링크가 없어요.'
    }[error] || '공유 링크를 읽지 못했어요.';
  }
  function decodeChartState(encoded) {
    function bad(error) { return { ok: false, error: error || 'bad_format', message: shareErrMsg(error || 'bad_format') }; }
    if (typeof encoded !== 'string') return bad('bad_format');
    var s = encoded.trim();
    if (s.indexOf(SHARE_PREFIX) === 0) s = s.slice(SHARE_PREFIX.length);
    else return bad('bad_format');
    if (!s || s.length > SHARE_MAX_DECODE || !/^[A-Za-z0-9_-]+$/.test(s)) return bad('bad_format');
    var json;
    try { json = b64urlDecode(s); } catch (_) { return bad('bad_json'); }
    var pj = safeJsonParse(json, 100000);
    if (!pj.ok) return bad(pj.error);
    var w = pj.value;
    if (!w || typeof w !== 'object' || Array.isArray(w)) return bad('bad_format');
    if (w.v !== 1) return bad('bad_version');
    var sym = sanitizeSym(w.s);
    if (!sym) return bad('bad_sym');
    var tf = String(w.f || '');
    if (TF_ALLOWED.indexOf(tf) < 0) return bad('bad_tf');
    var ind = {}, i;
    for (i = 0; i < IND_KEYS.length; i++) ind[IND_KEYS[i]] = false;
    if (w.i != null) {
      if (!Array.isArray(w.i) || w.i.length > IND_KEYS.length) return bad('bad_format');
      for (i = 0; i < w.i.length; i++) {
        if (typeof w.i[i] === 'string' && IND_KEYS.indexOf(w.i[i]) >= 0) ind[w.i[i]] = true;
      }
    }
    var cfgRes = sanitizeIndCfg(w.c);
    var list = [];
    if (w.d != null) {
      if (!Array.isArray(w.d)) return bad('bad_format');
      if (w.d.length > SHARE_MAX_DRAWINGS) return bad('too_many');
      for (i = 0; i < w.d.length; i++) {
        var d = drawingFromWire(w.d[i]);
        if (d) list.push(d);
      }
    }
    var dropped = 0;
    if (w.x != null) {
      if (typeof w.x !== 'number' || !isFinite(w.x) || w.x < 0 || w.x > 100000) return bad('bad_format');
      dropped = Math.floor(w.x);
    }
    return { ok: true, v: 1, sym: sym, tf: tf, ind: ind, indCfg: cfgRes.cfg, drawings: list, dropped: dropped };
  }
  function buildShareUrl(baseUrl, stateOrEncoded) {
    var enc = (typeof stateOrEncoded === 'string') ? stateOrEncoded : encodeChartState(stateOrEncoded);
    if (!enc || enc.indexOf(SHARE_PREFIX) !== 0) return '';
    var base = String(baseUrl || 'https://marketlive.kr/');
    try {
      var u = new URL(base);
      u.searchParams.delete('chart');
      u.searchParams.delete('preset');
      u.hash = '';
      base = u.toString();
    } catch (_) {
      base = base.split('#')[0].replace(/([?&])chart=[^&]*/g, '$1').replace(/[?&]$/, '');
    }
    return base + (base.indexOf('?') >= 0 ? '&' : '?') + 'chart=' + encodeURIComponent(enc);
  }
  function readChartFromUrl(href) {
    var raw = '';
    try {
      var u = new URL(String(href || ''));
      raw = u.searchParams.get('chart') || '';
    } catch (_) {
      var m = /[?&]chart=([^&#]+)/.exec(String(href || ''));
      if (m) { try { raw = decodeURIComponent(m[1]); } catch (_) { raw = m[1]; } }
    }
    if (!raw) return { ok: false, error: 'none', message: shareErrMsg('none') };
    return decodeChartState(raw);
  }
  function defaultBaseUrl() {
    try {
      if (root && root.location && /^https?:$/.test(root.location.protocol)) return root.location.origin + '/';
    } catch (_) {}
    return 'https://marketlive.kr/';
  }
  function stateSummary(state) {
    var ind = state.ind || {}, names = [], i;
    for (i = 0; i < IND_KEYS.length; i++) if (ind[IND_KEYS[i]]) names.push(IND_META[IND_KEYS[i]].ko);
    var draws = (state.drawings || []).length;
    return { tf: tfLabel(state.tf), indNames: names, drawCount: draws };
  }

  /* ═══════════════════════════════════════════════════════════════════════════
     ③ 원클릭 차트 프리셋 (미니 Pine 대체) — 기본 4종 + 내 프리셋 · 링크 공유
     ═══════════════════════════════════════════════════════════════════════════ */
  var PRESET_KEY = 'ml_presets_v1';
  var PRESET_MAX = 20;
  var BUILTIN_PRESETS = [
    { id: 'builtin_scalp', name: '⚡ 단타', desc: 'EMA 9/21 + VWAP + 거래량', ind: { ema: true, vwap: true, vol: true }, indCfg: { ema: [9, 21], vwap: { mode: 'session' } }, builtin: true },
    { id: 'builtin_swing', name: '🌊 스윙', desc: 'MA 5/20/60/120 + 볼린저 + MACD', ind: { ma: true, bb: true, macd: true }, indCfg: { ma: [5, 20, 60, 120], bb: { len: 20, mult: 2 }, macd: { fast: 12, slow: 26, sig: 9 } }, builtin: true },
    { id: 'builtin_night', name: '🌙 야간선물', desc: 'VWAP + 스토캐스틱 + 이평선', ind: { vwap: true, stoch: true, ma: true }, indCfg: { ma: [5, 20], stoch: { k: 14, d: 3, smooth: 3 }, vwap: { mode: 'session' } }, builtin: true },
    { id: 'builtin_cloud', name: '☁️ 구름대', desc: '일목균형표 + RSI', ind: { ichimoku: true, rsi: true }, indCfg: { rsi: { len: 14 }, ichimoku: { tenkan: 9, kijun: 26, senkouB: 52, disp: 26 } }, builtin: true }
  ];
  var presetStore = (typeof root !== 'undefined' && root && root.localStorage) ? root.localStorage : null;
  function presetLsGet(key, def) {
    try { var v = presetStore ? presetStore.getItem(key) : null; return v ? JSON.parse(v) : def; } catch (_) { return def; }
  }
  function presetLsSet(key, val) {
    try { if (presetStore) presetStore.setItem(key, JSON.stringify(val)); } catch (_) {}
  }
  function presetCleanName(raw) {
    var s = String(raw == null ? '' : raw).replace(/[\u0000-\u001f\u007f<>]/g, ' ').replace(/\s+/g, ' ').trim();
    return s.length > 24 ? s.slice(0, 24) : s;
  }
  function presetNorm(raw) {
    if (!raw || typeof raw !== 'object') return null;
    var name = presetCleanName(raw.name);
    var indRes = sanitizeIndFlags(raw.ind);
    var cfgRes = sanitizeIndCfg(raw.indCfg);
    if (!name) return null;
    return { name: name, ind: indRes.ind, indCfg: cfgRes.cfg, any: indRes.any };
  }
  function loadUserPresets() {
    var arr = presetLsGet(PRESET_KEY, []);
    if (!Array.isArray(arr)) return [];
    var out = [], i, p, n;
    for (i = 0; i < arr.length && out.length < PRESET_MAX; i++) {
      if (!arr[i] || typeof arr[i] !== 'object') continue;
      n = presetNorm(arr[i]);
      if (!n || !n.any) continue;
      var id = String(arr[i].id || '');
      if (!/^u_[A-Za-z0-9_]{4,32}$/.test(id)) continue;
      out.push({ id: id, name: n.name, ind: n.ind, indCfg: n.indCfg, builtin: false, createdAt: Number(arr[i].createdAt) || 0 });
    }
    return out;
  }
  function saveUserPresets(arr) { presetLsSet(PRESET_KEY, arr); }
  function presetsList() {
    var out = [], i;
    for (i = 0; i < BUILTIN_PRESETS.length; i++) {
      var b = BUILTIN_PRESETS[i];
      /* 지표 플래그는 항상 10종 전체(false 포함) — 프리셋 적용 시 안 켜진 지표를 깔끔하게 끄기 위해 */
      out.push({ id: b.id, name: b.name, desc: b.desc, ind: sanitizeIndFlags(b.ind).ind, indCfg: clone(b.indCfg), builtin: true });
    }
    var user = loadUserPresets();
    for (i = 0; i < user.length; i++) out.push(user[i]);
    return out;
  }
  /* 동기화로 받은 내 프리셋 목록으로 통째로 교체 (applyPayload 안에서 호출 — 푸시는 안 함) */
  function presetsReplaceUser(list) {
    if (!Array.isArray(list)) return { ok: false, error: 'bad' };
    var out = [], i, n, seen = {}, now = nowMs();
    for (i = 0; i < list.length && out.length < PRESET_MAX; i++) {
      var raw = list[i];
      if (!raw || typeof raw !== 'object') continue;
      n = presetNorm(raw);
      if (!n || !n.any) continue;
      var id = String(raw.id || '');
      if (!/^u_[A-Za-z0-9_]{4,32}$/.test(id) || seen[id]) id = 'u_' + now.toString(36) + '_' + i.toString(36) + Math.floor(Math.random() * 1e6).toString(36);
      seen[id] = 1;
      out.push({ id: id, name: n.name, ind: n.ind, indCfg: n.indCfg, builtin: false, createdAt: Number(raw.createdAt) || now });
    }
    saveUserPresets(out);
    return { ok: true, count: out.length };
  }
  function maybeSyncPush() { try { if (S.cred && S.cred.syncKey) syncSchedulePush(); } catch (_) {} }
  function presetFind(id) {
    var all = presetsList(), i;
    for (i = 0; i < all.length; i++) if (all[i].id === id) return all[i];
    return null;
  }
  function presetsSave(raw) {
    raw = raw || {};
    var n = presetNorm(raw);
    if (!n) return { ok: false, error: 'name', message: '프리셋 이름을 1~24자로 적어 주세요.' };
    if (!n.any) return { ok: false, error: 'empty_ind', message: '켜 둔 지표가 없어요. 지표를 하나 이상 켠 뒤 저장해 주세요.' };
    var user = loadUserPresets();
    var id = String(raw.id || '');
    var now = nowMs(), i, found = -1;
    if (id) {
      if (id.indexOf('builtin_') === 0) return { ok: false, error: 'builtin', message: '기본 프리셋은 바꿀 수 없어요.' };
      for (i = 0; i < user.length; i++) if (user[i].id === id) { found = i; break; }
    }
    if (found >= 0) {
      user[found] = { id: user[found].id, name: n.name, ind: n.ind, indCfg: n.indCfg, builtin: false, createdAt: user[found].createdAt || now };
      saveUserPresets(user);
      maybeSyncPush();
      return { ok: true, preset: clone(user[found]) };
    }
    if (user.length >= PRESET_MAX) return { ok: false, error: 'limit', message: '프리셋은 최대 ' + PRESET_MAX + '개까지 저장할 수 있어요.' };
    var gen = 'u_' + now.toString(36) + '_' + Math.floor(Math.random() * 1e9).toString(36);
    var p = { id: gen, name: n.name, ind: n.ind, indCfg: n.indCfg, builtin: false, createdAt: now };
    user.push(p);
    saveUserPresets(user);
    maybeSyncPush();
    return { ok: true, preset: clone(p) };
  }
  function presetsRemove(id) {
    id = String(id || '');
    if (id.indexOf('builtin_') === 0) return { ok: false, error: 'builtin', message: '기본 프리셋은 지울 수 없어요.' };
    var user = loadUserPresets(), i, idx = -1;
    for (i = 0; i < user.length; i++) if (user[i].id === id) { idx = i; break; }
    if (idx < 0) return { ok: false, error: 'not_found', message: '이미 지운 프리셋이에요.' };
    user.splice(idx, 1);
    saveUserPresets(user);
    maybeSyncPush();
    return { ok: true, removed: id };
  }
  function presetWire(name, ind, indCfg) {
    var indRes = sanitizeIndFlags(ind), cfgRes = sanitizeIndCfg(indCfg);
    var w = { v: 1, n: presetCleanName(name) };
    var enabled = [], i;
    for (i = 0; i < IND_KEYS.length; i++) if (indRes.ind[IND_KEYS[i]]) enabled.push(IND_KEYS[i]);
    if (enabled.length) w.i = enabled;
    var any = false, k;
    for (k in cfgRes.cfg) if (Object.prototype.hasOwnProperty.call(cfgRes.cfg, k)) { any = true; break; }
    if (any) w.c = cfgRes.cfg;
    return w;
  }
  function presetsEncode(preset) {
    if (!preset || typeof preset !== 'object') return '';
    var n = presetNorm(preset);
    if (!n || !n.any) return '';
    return PRESET_PREFIX + b64urlEncode(JSON.stringify(presetWire(n.name, n.ind, n.indCfg)));
  }
  function presetsDecode(code) {
    function bad(error) { return { ok: false, error: error || 'bad_format', message: shareErrMsg(error || 'bad_format') }; }
    if (typeof code !== 'string') return bad('bad_format');
    var s = code.trim();
    if (s.indexOf(PRESET_PREFIX) === 0) s = s.slice(PRESET_PREFIX.length);
    else return bad('bad_format');
    if (!s || s.length > 4000 || !/^[A-Za-z0-9_-]+$/.test(s)) return bad('bad_format');
    var json;
    try { json = b64urlDecode(s); } catch (_) { return bad('bad_json'); }
    var pj = safeJsonParse(json, 8000);
    if (!pj.ok) return bad(pj.error);
    var w = pj.value;
    if (!w || typeof w !== 'object' || Array.isArray(w)) return bad('bad_format');
    if (w.v !== 1) return bad('bad_version');
    var name = presetCleanName(w.n);
    if (!name) return bad('bad_format');
    var ind = {}, i;
    for (i = 0; i < IND_KEYS.length; i++) ind[IND_KEYS[i]] = false;
    if (w.i != null) {
      if (!Array.isArray(w.i) || w.i.length > IND_KEYS.length) return bad('bad_format');
      for (i = 0; i < w.i.length; i++) if (typeof w.i[i] === 'string' && IND_KEYS.indexOf(w.i[i]) >= 0) ind[w.i[i]] = true;
    }
    var cfgRes = sanitizeIndCfg(w.c);
    return { ok: true, preset: { name: name, ind: ind, indCfg: cfgRes.cfg, builtin: false } };
  }
  function presetsExportLink(presetOrId, baseUrl) {
    var p = (typeof presetOrId === 'string') ? presetFind(presetOrId) : presetOrId;
    if (!p) return '';
    var enc = presetsEncode(p);
    if (!enc) return '';
    var base = String(baseUrl || defaultBaseUrl());
    try {
      var u = new URL(base);
      u.searchParams.delete('chart');
      u.searchParams.delete('preset');
      u.hash = '';
      base = u.toString();
    } catch (_) {
      base = base.split('#')[0].replace(/([?&])preset=[^&]*/g, '$1').replace(/[?&]$/, '');
    }
    return base + (base.indexOf('?') >= 0 ? '&' : '?') + 'preset=' + encodeURIComponent(enc);
  }
  function presetsDecodeLink(urlOrCode) {
    var s = String(urlOrCode || '').trim();
    if (!s) return { ok: false, error: 'bad_format', message: shareErrMsg('bad_format') };
    if (s.indexOf(PRESET_PREFIX) === 0) return presetsDecode(s);
    try {
      var u = new URL(s);
      var p = u.searchParams.get('preset');
      if (p) return presetsDecode(p);
    } catch (_) {
      var m = /[?&]preset=([^&#]+)/.exec(s);
      if (m) { try { return presetsDecode(decodeURIComponent(m[1])); } catch (_) {} }
    }
    return { ok: false, error: 'bad_format', message: shareErrMsg('bad_format') };
  }
  function indCfgChips(ind, indCfg) {
    var out = [], i, k, meta, cfg = indCfg || {}, v;
    for (i = 0; i < IND_KEYS.length; i++) {
      k = IND_KEYS[i];
      if (!ind || !ind[k]) continue;
      meta = IND_META[k];
      v = cfg[k];
      var extra = '', isObj = v && typeof v === 'object';
      if (k === 'ma' || k === 'ema') extra = ' ' + (Array.isArray(v) ? v.join('·') : '5·20·60');
      else if (k === 'bb') extra = ' ' + (isObj ? v.len + ',' + v.mult : '20,2');
      else if (k === 'rsi') extra = ' ' + (isObj ? v.len : (v || 14));
      else if (k === 'macd') extra = ' ' + (isObj ? v.fast + ',' + v.slow + ',' + v.sig : '12,26,9');
      else if (k === 'stoch') extra = ' ' + (isObj ? v.k + ',' + v.d + ',' + v.smooth : '14,3,3');
      else if (k === 'ichimoku') extra = ' ' + (isObj ? v.tenkan + '/' + v.kijun + '/' + v.senkouB : '9/26/52');
      out.push('<span class="mlss-chip">' + esc(meta.emoji + ' ' + meta.ko + extra) + '</span>');
    }
    return out.join('');
  }

  /* ═══════════════════════════════════════════════════════════════════════════
     ① ☁️ 로그인 없는 PC ↔ 폰 자동 동기화 (QR/6자리 페어링 + 랜덤 syncKey)
     ═══════════════════════════════════════════════════════════════════════════ */
  var SYNC_KEY_STORE = 'ml_sync_v1';
  var SYNC_MAX_BYTES = 256 * 1024;
  var SYNC_KEY_RE = /^[A-Za-z0-9_-]{32,64}$/;
  var SYNC_DEFAULT_WORKER = 'https://chartlive-proxy.chartlive.workers.dev';

  var S = {
    configured: false,
    workerBase: SYNC_DEFAULT_WORKER,
    getPayload: null,
    applyPayload: null,
    onChange: null,
    fetchImpl: null,
    storage: null,
    debounceMs: 3000,
    timeoutMs: 12000,
    pairUrlBase: '',
    nowFn: null,
    cred: { syncKey: '', syncId: '', lastSyncAt: 0, lastRev: 0, updatedAt: 0 },
    pendingTimer: 0,
    pushing: false,
    pulling: false,
    lastError: '',
    lastErrorAt: 0,
    autoBound: false
  };
  function sNow() { return S.nowFn ? Number(S.nowFn()) : nowMs(); }
  function sStorage() {
    if (S.storage) return S.storage;
    try { return (root && root.localStorage) ? root.localStorage : null; } catch (_) { return null; }
  }
  function sLoadCred() {
    var st = sStorage(), raw = null;
    try { raw = st ? st.getItem(SYNC_KEY_STORE) : null; } catch (_) { raw = null; }
    if (!raw) return;
    try {
      var d = JSON.parse(raw);
      if (d && typeof d === 'object' && typeof d.syncKey === 'string' && SYNC_KEY_RE.test(d.syncKey)) {
        S.cred = {
          syncKey: d.syncKey,
          syncId: typeof d.syncId === 'string' ? d.syncId.slice(0, 40) : '',
          lastSyncAt: Number(d.lastSyncAt) || 0,
          lastRev: Math.max(0, parseInt(d.lastRev, 10) || 0),
          updatedAt: Number(d.updatedAt) || 0
        };
      }
    } catch (_) {}
  }
  function sSaveCred() {
    var st = sStorage();
    try { if (st) st.setItem(SYNC_KEY_STORE, JSON.stringify(S.cred)); } catch (_) {}
  }
  function sEmit() {
    if (typeof S.onChange === 'function') { try { S.onChange(getSyncStatus()); } catch (_) {} }
  }
  function getSyncStatus() {
    var c = S.cred;
    return {
      connected: !!c.syncKey, syncId: c.syncId || '', lastSyncAt: c.lastSyncAt || 0, lastRev: c.lastRev || 0,
      updatedAt: c.updatedAt || 0, pending: !!S.pendingTimer, pushing: !!S.pushing, pulling: !!S.pulling,
      lastError: S.lastError || '', lastErrorAt: S.lastErrorAt || 0, workerBase: S.workerBase,
      keyTail: c.syncKey ? c.syncKey.slice(-4) : ''
    };
  }
  function syncErrText(err) {
    return {
      network: '인터넷 연결이 잘 안 돼요. 잠시 뒤 다시 해 주세요.',
      timeout: '응답이 너무 늦어요. 잠시 뒤 다시 해 주세요.',
      rate: '너무 자주 시도했어요. 1분 뒤에 다시 해 주세요.',
      too_large: '옮길 내용이 너무 커요(최대 256KB). 선(작도)을 조금 줄이고 다시 해 주세요.',
      storage: '저장소가 잠깐 쉬고 있어요. 잠시 뒤 다시 해 주세요.',
      invalid_key: '연결이 끊겼어요. 다시 연결해 주세요.',
      server: '잠깐 문제가 생겼어요. 다시 한 번 눌러 주세요.'
    }[err] || '잠깐 문제가 생겼어요. 다시 한 번 눌러 주세요.';
  }
  /* POST JSON — 서버가 없거나 오프라인이어도 절대 throw 하지 않는다 */
  function syncPost(path, body, opt) {
    var f = S.fetchImpl || (root && root.fetch);
    if (typeof f !== 'function') return Promise.resolve({ ok: false, status: 0, data: { ok: false, error: 'network' } });
    var url = String(S.workerBase || '').replace(/\/+$/, '') + path;
    var init = { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body || {}), cache: 'no-store' };
    var ctl = null, timer = 0;
    try { if (typeof AbortController !== 'undefined') { ctl = new AbortController(); init.signal = ctl.signal; } } catch (_) { ctl = null; }
    var p = Promise.resolve().then(function () { return f(url, init); }).then(function (res) {
      if (!res) return { ok: false, status: 0, data: { ok: false, error: 'network' } };
      var status = Number(res.status) || 0;
      var okHttp = (typeof res.ok === 'boolean') ? res.ok : (status >= 200 && status < 300);
      if (typeof res.text === 'function') {
        return res.text().then(function (t) {
          var d = null;
          try { d = t ? JSON.parse(t) : null; } catch (_) { d = null; }
          return { ok: okHttp, status: status, data: (d && typeof d === 'object') ? d : {} };
        }, function () { return { ok: okHttp, status: status, data: {} }; });
      }
      if (typeof res.json === 'function') {
        return res.json().then(function (d) { return { ok: okHttp, status: status, data: (d && typeof d === 'object') ? d : {} }; }, function () { return { ok: okHttp, status: status, data: {} }; });
      }
      return { ok: okHttp, status: status, data: {} };
    }).catch(function (e) {
      var name = (e && e.name) || '';
      return { ok: false, status: 0, data: { ok: false, error: name === 'AbortError' ? 'timeout' : 'network' } };
    });
    if (ctl) {
      timer = setTimeout(function () { try { ctl.abort(); } catch (_) {} }, (opt && opt.timeoutMs) || S.timeoutMs || 12000);
      p = p.then(function (r) { clearTimeout(timer); return r; }, function (e) { clearTimeout(timer); return { ok: false, status: 0, data: { ok: false, error: 'network' } }; });
    }
    return p;
  }
  function safePayload() {
    if (typeof S.getPayload !== 'function') return null;
    try {
      var p = S.getPayload();
      if (!p || typeof p !== 'object' || Array.isArray(p)) return null;
      return p;
    } catch (_) { return null; }
  }
  function payloadBytes(p) {
    try { return utf8Bytes(JSON.stringify(p)).length; } catch (_) { return Infinity; }
  }
  function syncHandleRevoked() {
    S.cred.syncKey = ''; S.cred.lastRev = 0;
    S.lastError = 'revoked'; S.lastErrorAt = sNow();
    sSaveCred(); sEmit();
  }
  function clearPendingTimer() {
    if (S.pendingTimer) { try { clearTimeout(S.pendingTimer); } catch (_) {} S.pendingTimer = 0; }
  }
  function bindAuto() {
    if (S.autoBound) return;
    S.autoBound = true;
    try {
      if (typeof document !== 'undefined' && document.addEventListener) {
        document.addEventListener('visibilitychange', function () {
          if (document.visibilityState === 'visible' && S.cred.syncKey) {
            if (sNow() - (S.cred.lastSyncAt || 0) > 15000) syncPullNow({ auto: true });
          }
        });
      }
    } catch (_) {}
    try {
      if (root && typeof root.addEventListener === 'function') {
        root.addEventListener('focus', function () {
          if (S.cred.syncKey && sNow() - (S.cred.lastSyncAt || 0) > 15000) syncPullNow({ auto: true });
        });
        root.addEventListener('online', function () {
          if (S.cred.syncKey) { if (S.pendingTimer) { clearPendingTimer(); syncPushNow(); } else syncPullNow({ auto: true }); }
        });
      }
    } catch (_) {}
  }

  function syncInit(opts) {
    opts = opts || {};
    if (opts.workerBase) S.workerBase = String(opts.workerBase).replace(/\/+$/, '');
    if (typeof opts.getPayload === 'function') S.getPayload = opts.getPayload;
    if (typeof opts.applyPayload === 'function') S.applyPayload = opts.applyPayload;
    if (typeof opts.onChange === 'function') S.onChange = opts.onChange;
    if (typeof opts.fetch === 'function') S.fetchImpl = opts.fetch;
    if (opts.storage) S.storage = opts.storage;
    if (opts.debounceMs != null) S.debounceMs = Math.max(0, Number(opts.debounceMs) || 0);
    if (opts.timeoutMs != null) S.timeoutMs = Math.max(200, Number(opts.timeoutMs) || 12000);
    if (opts.pairUrlBase) S.pairUrlBase = String(opts.pairUrlBase);
    if (typeof opts.now === 'function') S.nowFn = opts.now;
    S.configured = true;
    sLoadCred();
    bindAuto();
    return { ok: true, connected: !!S.cred.syncKey };
  }

  function defaultPairBase() {
    if (S.pairUrlBase) return S.pairUrlBase;
    try {
      if (root && root.location && /^https?:$/.test(root.location.protocol)) return root.location.origin + '/';
    } catch (_) {}
    return 'https://marketlive.kr/';
  }

  function syncStartPairing(opts) {
    opts = opts || {};
    var body = {};
    var cred = S.cred;
    if (cred.syncKey) {
      body.syncKey = cred.syncKey;
      body.updatedAt = sNow();
      var pl = safePayload();
      if (pl) body.payload = pl;
    } else {
      var pl2 = safePayload();
      if (pl2) { body.payload = pl2; body.updatedAt = sNow(); }
    }
    return syncPost('/sync/create', body).then(function (r) {
      var d = r.data || {};
      if (!r.ok || !d.ok) {
        var err = d.error || (r.status === 0 ? 'network' : 'server');
        if (err === 'invalid_key' && cred.syncKey) syncHandleRevoked();
        S.lastError = err; S.lastErrorAt = sNow(); sEmit();
        return { ok: false, error: err, message: d.message && err !== 'network' && err !== 'timeout' ? d.message : syncErrText(err) };
      }
      var code6 = digitsOnly(d.pairCode || d.code || '');
      if (code6.length !== 6) return { ok: false, error: 'server', message: syncErrText('server') };
      if (d.syncKey && SYNC_KEY_RE.test(String(d.syncKey))) cred.syncKey = String(d.syncKey);
      if (d.syncId) cred.syncId = String(d.syncId).slice(0, 40);
      if (d.rev != null) cred.lastRev = Math.max(0, parseInt(d.rev, 10) || 0);
      if (d.updatedAt) cred.updatedAt = Number(d.updatedAt) || cred.updatedAt;
      sSaveCred(); sEmit();
      var base = defaultPairBase();
      var sep = base.indexOf('?') >= 0 ? '&' : '?';
      var qrText = base + sep + 'sync_pair=' + code6;
      var qrSvg = qrSvgFor(qrText);
      return {
        ok: true, pairCode: fmtCode(code6), code6: code6, qrSvg: qrSvg, qrText: qrText,
        expiresAt: Number(d.expiresAt) || 0, syncId: d.syncId || cred.syncId,
        expiresInMs: Math.max(0, (Number(d.expiresAt) || 0) - sNow()), reused: !!d.reused
      };
    });
  }
  function qrSvgFor(text) {
    return qrSvg(text, { margin: 3, dark: '#0b1220', light: '#ffffff', label: '기기 연결 QR 코드' });
  }

  function syncJoinByCode(raw) {
    var code6 = normalizeCode(raw);
    if (!code6) return Promise.resolve({ ok: false, error: 'bad_code', message: '숫자 6개를 넣어 주세요. 예) 482-910' });
    return syncPost('/sync/pair', { code: code6 }).then(function (r) {
      var d = r.data || {};
      if (!r.ok || !d.ok) {
        var err = d.error || (r.status === 0 ? 'network' : 'server');
        var msg = {
          invalid_code: '번호가 맞지 않아요. PC 화면의 6자리 숫자를 다시 확인해 주세요.',
          expired: '10분이 지나 번호가 사라졌어요. PC 화면에서 [연결 시작하기]를 다시 눌러 주세요.',
          used: '이미 한 번 쓴 번호예요. PC 화면에서 새 번호를 만들어 주세요.',
          rate: '너무 많이 시도했어요. 1분 뒤에 다시 해 주세요.',
          network: syncErrText('network'), timeout: syncErrText('timeout'), storage: syncErrText('storage')
        }[err] || '연결하지 못했어요. 번호를 확인하고 다시 눌러 주세요.';
        S.lastError = err; S.lastErrorAt = sNow(); sEmit();
        return { ok: false, error: err, message: msg };
      }
      if (!d.syncKey || !SYNC_KEY_RE.test(String(d.syncKey))) return { ok: false, error: 'server', message: syncErrText('server') };
      S.cred.syncKey = String(d.syncKey);
      S.cred.syncId = String(d.syncId || '').slice(0, 40);
      S.cred.lastRev = Math.max(0, parseInt(d.rev, 10) || 0);
      S.cred.updatedAt = Number(d.updatedAt) || 0;
      S.cred.lastSyncAt = sNow();
      S.lastError = ''; S.lastErrorAt = 0;
      sSaveCred();
      var applied = false;
      if (d.payload && typeof d.payload === 'object' && !Array.isArray(d.payload) && typeof S.applyPayload === 'function') {
        try { S.applyPayload(d.payload); applied = true; } catch (_) { applied = false; }
      }
      sEmit();
      return { ok: true, connected: true, syncId: S.cred.syncId, applied: applied, updatedAt: S.cred.updatedAt, rev: S.cred.lastRev };
    });
  }

  function syncPushNow() {
    var cred = S.cred;
    if (!cred.syncKey) return Promise.resolve({ ok: false, error: 'not_connected', message: '아직 연결되지 않았어요.' });
    if (S.pushing) return Promise.resolve({ ok: false, error: 'busy', message: '지금 맞추는 중이에요.' });
    var payload = safePayload();
    if (!payload) return Promise.resolve({ ok: false, error: 'no_payload', message: '저장할 내용이 없어요.' });
    var size = payloadBytes(payload);
    if (size > SYNC_MAX_BYTES) {
      return Promise.resolve({ ok: false, error: 'too_large', message: syncErrText('too_large'), bytes: size });
    }
    S.pushing = true;
    var updatedAt = sNow();
    var baseRev = cred.lastRev || 0;
    var tries = 0;
    function step() {
      return syncPost('/sync/push', { syncKey: cred.syncKey, payload: payload, updatedAt: updatedAt, baseRev: baseRev }).then(function (r) {
        var d = r.data || {};
        if (r.ok && d.ok) {
          cred.lastRev = Number(d.rev) || baseRev + 1;
          cred.updatedAt = Number(d.updatedAt) || updatedAt;
          cred.lastSyncAt = sNow();
          S.lastError = ''; S.lastErrorAt = 0;
          sSaveCred(); sEmit();
          return { ok: true, rev: cred.lastRev, updatedAt: cred.updatedAt, bytes: size };
        }
        var err = d.error || (r.status === 0 ? 'network' : 'server');
        if (err === 'invalid_key' || r.status === 401) {
          syncHandleRevoked();
          return { ok: false, error: 'revoked', message: '다른 기기에서 새 키를 발급해 이 기기의 연결이 끊겼어요. 설정에서 다시 연결해 주세요.' };
        }
        if (err === 'conflict' && tries < 2) {
          tries++;
          var srvAt = Number(d.updatedAt) || 0;
          if (d.payload && typeof d.payload === 'object' && !Array.isArray(d.payload) && srvAt > updatedAt) {
            /* 서버 본이 더 최신 → 덮어쓰지 않고 서버 본을 받아들인다(updatedAt 충돌 방지) */
            if (typeof S.applyPayload === 'function') { try { S.applyPayload(d.payload); } catch (_) {} }
            cred.lastRev = Number(d.rev) || cred.lastRev;
            cred.updatedAt = srvAt; cred.lastSyncAt = sNow();
            S.lastError = ''; S.lastErrorAt = 0;
            sSaveCred(); sEmit();
            return { ok: true, conflict: 'server', applied: true, rev: cred.lastRev };
          }
          baseRev = Number(d.rev) || 0;
          return step();
        }
        S.lastError = err; S.lastErrorAt = sNow(); sEmit();
        return { ok: false, error: err, message: d.message && err !== 'network' && err !== 'timeout' ? d.message : syncErrText(err) };
      });
    }
    return step().then(function (res) { S.pushing = false; return res; }, function (e) { S.pushing = false; return { ok: false, error: 'network', message: syncErrText('network') }; });
  }

  function syncSchedulePush() {
    if (!S.cred.syncKey) return false;
    if (S.debounceMs <= 0) { syncPushNow(); return true; }
    clearPendingTimer();
    S.pendingTimer = setTimeout(function () {
      S.pendingTimer = 0;
      syncPushNow();
    }, S.debounceMs);
    return true;
  }

  function syncPullNow(opts) {
    opts = opts || {};
    var cred = S.cred;
    if (!cred.syncKey) return Promise.resolve({ ok: false, error: 'not_connected', message: '아직 연결되지 않았어요.' });
    if (S.pulling) return Promise.resolve({ ok: false, error: 'busy', message: '지금 맞추는 중이에요.' });
    S.pulling = true;
    return syncPost('/sync/pull', { syncKey: cred.syncKey }).then(function (r) {
      var d = r.data || {};
      if (r.ok && d.ok) {
        var rev = Number(d.rev) || 0;
        var changed = rev !== (cred.lastRev || 0);
        var applied = false;
        if (d.payload && typeof d.payload === 'object' && !Array.isArray(d.payload) && (changed || opts.force)) {
          if (typeof S.applyPayload === 'function') { try { S.applyPayload(d.payload); applied = true; } catch (_) { applied = false; } }
        }
        cred.lastRev = rev;
        if (d.updatedAt) cred.updatedAt = Number(d.updatedAt) || cred.updatedAt || 0;
        cred.lastSyncAt = sNow();
        S.lastError = ''; S.lastErrorAt = 0;
        sSaveCred(); sEmit();
        return { ok: true, rev: rev, applied: applied, updatedAt: cred.updatedAt };
      }
      var err = d.error || (r.status === 0 ? 'network' : 'server');
      if (err === 'invalid_key' || r.status === 401) {
        syncHandleRevoked();
        return { ok: false, error: 'revoked', message: '다른 기기에서 새 키를 발급해 이 기기의 연결이 끊겼어요. 다시 연결해 주세요.' };
      }
      S.lastError = err; S.lastErrorAt = sNow(); sEmit();
      return { ok: false, error: err, message: d.message && err !== 'network' && err !== 'timeout' ? d.message : syncErrText(err) };
    }).then(function (res) { S.pulling = false; return res; }, function () { S.pulling = false; return { ok: false, error: 'network', message: syncErrText('network') }; });
  }

  function syncNow() {
    if (!S.cred.syncKey) return Promise.resolve({ ok: false, error: 'not_connected', message: '아직 연결되지 않았어요.' });
    return syncPushNow().then(function (a) {
      if (a && a.error === 'revoked') return a;
      return syncPullNow({}).then(function (b) {
        if (a && a.ok) return { ok: true, push: a, pull: b };
        if (b && b.ok) return { ok: true, push: a, pull: b };
        return a || b;
      });
    });
  }

  function syncRotateKey() {
    var cred = S.cred;
    if (!cred.syncKey) return Promise.resolve({ ok: false, error: 'not_connected', message: '아직 연결되지 않았어요.' });
    return syncPost('/sync/rotate', { syncKey: cred.syncKey }).then(function (r) {
      var d = r.data || {};
      if (r.ok && d.ok && d.syncKey && SYNC_KEY_RE.test(String(d.syncKey))) {
        cred.syncKey = String(d.syncKey);
        cred.lastSyncAt = sNow();
        S.lastError = ''; S.lastErrorAt = 0;
        sSaveCred(); sEmit();
        return { ok: true, rotated: true };
      }
      var err = d.error || (r.status === 0 ? 'network' : 'server');
      if (err === 'invalid_key' || r.status === 401) {
        syncHandleRevoked();
        return { ok: false, error: 'revoked', message: '이미 연결이 끊긴 상태예요. 다시 연결해 주세요.' };
      }
      S.lastError = err; S.lastErrorAt = sNow(); sEmit();
      return { ok: false, error: err, message: d.message && err !== 'network' && err !== 'timeout' ? d.message : syncErrText(err) };
    });
  }

  function syncDisconnect() {
    clearPendingTimer();
    S.cred = { syncKey: '', syncId: '', lastSyncAt: 0, lastRev: 0, updatedAt: 0 };
    S.lastError = ''; S.lastErrorAt = 0;
    sSaveCred(); sEmit();
    return { ok: true, connected: false };
  }

  /* ═════════════════════════════ 모달 UI (네이비+골드 · 390px 터치) ═════════════════════════════ */
  var CSS_TEXT = [
    '.mlss-ov{position:fixed;inset:0;z-index:99990;background:rgba(3,7,15,.74);-webkit-backdrop-filter:blur(3px);backdrop-filter:blur(3px);display:flex;align-items:center;justify-content:center;padding:16px;font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;color:#eef2f9;text-align:left;line-height:1.45}',
    '.mlss-ov *{box-sizing:border-box}',
    '.mlss-sheet{width:min(440px,100%);max-height:min(90vh,820px);display:flex;flex-direction:column;background:linear-gradient(180deg,#131d33 0%,#0b1220 55%,#0a0f1b 100%);border:1.5px solid rgba(212,175,95,.48);border-radius:20px;box-shadow:0 24px 64px rgba(0,0,0,.65),inset 0 1px 0 rgba(255,235,180,.08);overflow:hidden}',
    '.mlss-head{flex:0 0 auto;display:flex;align-items:center;justify-content:space-between;gap:8px;padding:15px 16px 11px;border-bottom:1px solid rgba(212,175,95,.16)}',
    '.mlss-title{font-size:17px;font-weight:800;letter-spacing:-.3px;color:#fff;margin:0;display:flex;align-items:baseline;gap:7px;flex-wrap:wrap;min-width:0}',
    '.mlss-sub{font-size:11.5px;font-weight:600;color:#9fb0c8;letter-spacing:0}',
    '.mlss-x{flex:0 0 auto;width:38px;height:38px;border-radius:50%;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.05);color:#cfd8e6;font-size:15px;cursor:pointer;line-height:1;padding:0}',
    '.mlss-x:active{background:rgba(255,255,255,.12)}',
    '.mlss-body{flex:1 1 auto;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:12px 16px 18px}',
    '.mlss-lead{margin:2px 0 10px;font-size:14px;color:#cfd8e6;word-break:keep-all}',
    '.mlss-lead b{color:#f3d58c}',
    '.mlss-hint{margin:9px 2px 0;font-size:12px;color:#93a4bc;word-break:keep-all}',
    '.mlss-hint b{color:#d9c48f}',
    '.mlss-note{margin:12px 2px 0;font-size:11.5px;color:#8496ae;word-break:keep-all}',
    '.mlss-steps{display:flex;align-items:stretch;gap:4px;margin:2px 0 12px}',
    '.mlss-step{flex:1 1 0;min-width:0;background:rgba(212,175,95,.08);border:1px solid rgba(212,175,95,.24);border-radius:12px;padding:8px 4px 7px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:2px}',
    '.mlss-step-ico{font-size:19px;line-height:1.15}',
    '.mlss-step b{font-size:11.5px;color:#f6e3b0;font-weight:800;letter-spacing:-.3px;word-break:keep-all;line-height:1.25}',
    '.mlss-step span{font-size:10.5px;color:#9fb0c8;line-height:1.3;word-break:keep-all}',
    '.mlss-step-arrow{flex:0 0 auto;align-self:center;color:#d4af5f;font-size:13px;font-weight:900;padding:0 1px}',
    '.mlss-tabs{display:flex;gap:4px;padding:4px;margin:0 0 12px;background:rgba(255,255,255,.05);border-radius:12px}',
    '.mlss-tab{flex:1 1 0;min-height:42px;border-radius:9px;border:0;background:transparent;color:#9fb0c8;font-size:12.5px;font-weight:700;cursor:pointer;padding:4px 6px;line-height:1.25;word-break:keep-all}',
    '.mlss-tab.on{background:rgba(212,175,95,.2);color:#f6dc9c;box-shadow:inset 0 0 0 1px rgba(212,175,95,.55)}',
    '.mlss-btn{display:flex;align-items:center;justify-content:center;gap:6px;width:100%;min-height:48px;border-radius:12px;font-size:15px;font-weight:800;letter-spacing:-.2px;cursor:pointer;padding:6px 12px;border:1px solid transparent;font-family:inherit;word-break:keep-all}',
    '.mlss-btn.primary{background:linear-gradient(180deg,#efcf82,#d4af5f);color:#1b1305;box-shadow:0 6px 18px rgba(212,175,95,.25)}',
    '.mlss-btn.primary:active{filter:brightness(.94)}',
    '.mlss-btn.ghost{background:rgba(255,255,255,.04);border-color:rgba(212,175,95,.38);color:#e9d194}',
    '.mlss-btn.ghost.danger{border-color:rgba(255,122,134,.4);color:#ffa3ab}',
    '.mlss-btn.sm{min-height:40px;font-size:13px;border-radius:10px;padding:4px 10px}',
    '.mlss-btn[disabled]{opacity:.55;pointer-events:none}',
    '.mlss-row2{display:flex;gap:8px;margin-top:8px}',
    '.mlss-row2 .mlss-btn{flex:1 1 0;min-width:0}',
    '.mlss-panel{display:flex;flex-direction:column;gap:10px}',
    '.mlss-pair{display:flex;flex-direction:column;align-items:center;gap:8px}',
    '.mlss-qr{width:200px;max-width:62vw;aspect-ratio:1/1;background:#fff;border-radius:14px;padding:8px;box-shadow:0 8px 22px rgba(0,0,0,.4),0 0 0 1px rgba(212,175,95,.5)}',
    '.mlss-qr svg{display:block;width:100%;height:100%}',
    '.mlss-code{font-size:42px;font-weight:900;letter-spacing:4px;color:#f6dc9c;line-height:1.1;font-variant-numeric:tabular-nums;text-shadow:0 2px 10px rgba(212,175,95,.25)}',
    '.mlss-count{font-size:13px;color:#cfd8e6;font-variant-numeric:tabular-nums}',
    '.mlss-count b{color:#f3d58c;font-size:15px}',
    '.mlss-count.over{color:#ff9aa3}',
    '.mlss-code-in{width:100%;min-height:60px;border-radius:14px;border:1.5px solid rgba(212,175,95,.5);background:rgba(255,255,255,.05);color:#f6dc9c;font-size:30px;font-weight:900;text-align:center;letter-spacing:5px;font-variant-numeric:tabular-nums;font-family:inherit;outline:none}',
    '.mlss-code-in::placeholder{color:#5f718c;font-weight:700}',
    '.mlss-code-in:focus{border-color:#e9c87a;box-shadow:0 0 0 3px rgba(212,175,95,.18)}',
    '.mlss-msg{margin-top:2px;padding:10px 12px;border-radius:11px;font-size:12.5px;line-height:1.45;word-break:keep-all}',
    '.mlss-msg.err{background:rgba(255,122,134,.12);border:1px solid rgba(255,122,134,.36);color:#ffc3c9}',
    '.mlss-msg.info{background:rgba(212,175,95,.1);border:1px solid rgba(212,175,95,.3);color:#f0deb2}',
    '.mlss-ok{display:flex;flex-direction:column;align-items:center;gap:5px;padding:10px 0 12px}',
    '.mlss-ok-badge{display:inline-flex;align-items:center;gap:6px;padding:8px 18px;border-radius:999px;background:rgba(74,210,154,.14);border:1px solid rgba(74,210,154,.45);color:#7fe6bb;font-size:17px;font-weight:900;letter-spacing:-.2px}',
    '.mlss-ok-when{font-size:12.5px;color:#9fb0c8}',
    '.mlss-ok-when b{color:#f0deb2}',
    '.mlss-confirm{margin-top:10px;padding:12px;border-radius:13px;background:rgba(255,122,134,.09);border:1px solid rgba(255,122,134,.35)}',
    '.mlss-confirm p{margin:0 0 9px;font-size:13px;color:#ffd3d7;word-break:keep-all}',
    '.mlss-confirm .mlss-btn.ghost{border-color:rgba(212,175,95,.38);color:#e9d194}',
    '.mlss-faqs{margin-top:14px;border-top:1px solid rgba(212,175,95,.16);padding-top:8px;display:flex;flex-direction:column;gap:6px}',
    '.mlss-faqs details{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.07);border-radius:11px;padding:0 12px}',
    '.mlss-faqs summary{cursor:pointer;list-style:none;padding:10px 0;font-size:13px;font-weight:700;color:#dbe4f0;display:flex;align-items:center;justify-content:space-between;gap:6px;word-break:keep-all}',
    '.mlss-faqs summary::-webkit-details-marker{display:none}',
    '.mlss-faqs summary::after{content:"＋";color:#d4af5f;font-weight:900;font-size:14px}',
    '.mlss-faqs details[open] summary::after{content:"－"}',
    '.mlss-faqs details p{margin:0 0 11px;font-size:12.5px;color:#a9b8cc;line-height:1.55;word-break:keep-all}',
    '.mlss-sum{margin:0 0 10px;padding:12px 13px;border-radius:13px;background:rgba(212,175,95,.08);border:1px solid rgba(212,175,95,.28)}',
    '.mlss-sum-t{font-size:15px;font-weight:800;color:#fff;letter-spacing:-.2px;margin-bottom:3px;word-break:keep-all}',
    '.mlss-sum-s{font-size:12px;color:#a9b8cc;word-break:keep-all}',
    '.mlss-chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:7px}',
    '.mlss-chip{display:inline-flex;align-items:center;padding:3px 8px;border-radius:999px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);font-size:11px;color:#cfd8e6;white-space:nowrap}',
    '.mlss-url{width:100%;min-height:46px;border-radius:11px;border:1px solid rgba(212,175,95,.35);background:rgba(0,0,0,.28);color:#cfe0f5;font-size:12px;padding:8px 11px;font-family:inherit;outline:none;margin-bottom:9px}',
    '.mlss-guide{margin:10px 2px 0;padding:0;border:0;background:none;font-size:12px;font-weight:600;line-height:1.5;color:#c8b27a;text-align:center;word-break:keep-all}',
    '.mlss-save-row{display:flex;gap:7px;margin:2px 0 12px}',
    '.mlss-input{flex:1 1 auto;min-width:0;min-height:46px;border-radius:11px;border:1px solid rgba(212,175,95,.38);background:rgba(255,255,255,.05);color:#eef2f9;font-size:14px;padding:8px 12px;font-family:inherit;outline:none}',
    '.mlss-input::placeholder{color:#6c7e98}',
    '.mlss-input:focus{border-color:#e9c87a}',
    '.mlss-save-row .mlss-btn{flex:0 0 auto;width:auto;padding:0 14px;font-size:13.5px}',
    '.mlss-sec{font-size:12px;font-weight:800;color:#9fb0c8;letter-spacing:.2px;margin:2px 0 7px}',
    '.mlss-preset{margin-bottom:9px;padding:11px 12px;border-radius:13px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.09)}',
    '.mlss-preset.shared{border-color:rgba(212,175,95,.55);background:rgba(212,175,95,.1)}',
    '.mlss-preset-top{display:flex;align-items:center;gap:6px;flex-wrap:wrap}',
    '.mlss-preset-name{font-size:14.5px;font-weight:800;color:#fff;letter-spacing:-.2px}',
    '.mlss-preset-tag{font-size:10px;font-weight:800;padding:2px 7px;border-radius:999px;background:rgba(212,175,95,.18);color:#e9cd8a;border:1px solid rgba(212,175,95,.35)}',
    '.mlss-preset-desc{font-size:12px;color:#a9b8cc;margin-top:3px;word-break:keep-all}',
    '.mlss-preset-btns{display:flex;gap:6px;margin-top:9px}',
    '.mlss-preset-btns .mlss-btn{flex:1 1 0;min-width:0}',
    '.mlss-preset-btns .mlss-btn.danger{flex:0 0 auto;padding:0 12px}',
    '.mlss-toast{position:fixed;left:50%;bottom:calc(26px + env(safe-area-inset-bottom,0px));transform:translate(-50%,14px);z-index:99999;max-width:86vw;padding:11px 16px;border-radius:12px;background:#1b2740;border:1px solid rgba(212,175,95,.6);color:#f6e3b0;font-size:13px;font-weight:700;box-shadow:0 10px 28px rgba(0,0,0,.5);opacity:0;pointer-events:none;transition:opacity .18s,transform .18s;font-family:"Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;text-align:center;word-break:keep-all}',
    '.mlss-toast.on{opacity:1;transform:translate(-50%,0)}',
    '@media (max-width:560px){.mlss-ov{align-items:flex-end;padding:0}.mlss-sheet{width:100%;max-width:100%;max-height:92vh;border-radius:22px 22px 0 0;border-bottom:0}.mlss-body{padding-bottom:calc(20px + env(safe-area-inset-bottom,0px))}.mlss-code{font-size:38px}}'
  ].join('\n');

  function ensureCss() {
    if (!DOC) return;
    var old = DOC.getElementById('ml-sync-share-css');
    if (old) return;
    var st = DOC.createElement('style');
    st.id = 'ml-sync-share-css';
    st.textContent = CSS_TEXT;
    (DOC.head || DOC.documentElement).appendChild(st);
  }
  var toastTimer = 0;
  function toast(msg, ms) {
    if (!DOC) return;
    ensureCss();
    var t = DOC.getElementById('mlss-toast');
    if (!t) { t = DOC.createElement('div'); t.id = 'mlss-toast'; t.className = 'mlss-toast'; t.setAttribute('role', 'status'); DOC.body.appendChild(t); }
    t.textContent = String(msg == null ? '' : msg);
    t.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove('on'); }, ms || 2300);
  }
  function copyText(text) {
    text = String(text == null ? '' : text);
    try {
      if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) {
        var p = navigator.clipboard.writeText(text);
        if (p && typeof p.then === 'function') {
          return p.then(function () { return true; }, function () { return legacyCopy(text); });
        }
      }
    } catch (_) {}
    return Promise.resolve(legacyCopy(text));
  }
  function legacyCopy(text) {
    if (!DOC) return false;
    try {
      var ta = DOC.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
      DOC.body.appendChild(ta);
      ta.focus(); ta.select();
      var ok = DOC.execCommand ? DOC.execCommand('copy') : false;
      DOC.body.removeChild(ta);
      return !!ok;
    } catch (_) { return false; }
  }

  /* 공통 시트(모달 껍데기) */
  var sheet = { el: null, timers: [], timeouts: [], keyFn: null, cleanup: null };
  function closeSheet() {
    if (sheet.el && sheet.el.parentNode) sheet.el.parentNode.removeChild(sheet.el);
    sheet.el = null;
    var i;
    for (i = 0; i < sheet.timers.length; i++) clearInterval(sheet.timers[i]);
    for (i = 0; i < sheet.timeouts.length; i++) clearTimeout(sheet.timeouts[i]);
    sheet.timers = []; sheet.timeouts = [];
    if (sheet.keyFn && DOC) { DOC.removeEventListener('keydown', sheet.keyFn); sheet.keyFn = null; }
    if (sheet.cleanup) { try { sheet.cleanup(); } catch (_) {} sheet.cleanup = null; }
  }
  function addInterval(fn, ms) { var id = setInterval(fn, ms); sheet.timers.push(id); return id; }
  function addTimeout(fn, ms) { var id = setTimeout(fn, ms); sheet.timeouts.push(id); return id; }
  function openSheet(titleHtml, bodyHtml, onAction) {
    ensureCss();
    closeSheet();
    var ov = DOC.createElement('div');
    ov.className = 'mlss-ov';
    ov.id = 'mlss-ov';
    ov.setAttribute('role', 'dialog');
    ov.setAttribute('aria-modal', 'true');
    ov.innerHTML = '<div class="mlss-sheet" role="document">' +
      '<div class="mlss-head"><div class="mlss-title">' + titleHtml + '</div>' +
      '<button type="button" class="mlss-x" data-mlss="close" aria-label="닫기">✕</button></div>' +
      '<div class="mlss-body">' + bodyHtml + '</div></div>';
    DOC.body.appendChild(ov);
    ov.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t === ov) { closeSheet(); return; }
      var b = (t && t.closest) ? t.closest('[data-mlss]') : null;
      if (!b) return;
      var act = b.getAttribute('data-mlss');
      if (act === 'close') { closeSheet(); return; }
      if (onAction) onAction(act, b, ev);
    });
    sheet.el = ov;
    sheet.keyFn = function (ev) { if (ev.key === 'Escape' || ev.keyCode === 27) closeSheet(); };
    DOC.addEventListener('keydown', sheet.keyFn);
    return ov;
  }

  /* ── ☁️ 기기 연결 모달 ── */
  function openSyncModal() {
    if (!DOC) return { ok: false, error: 'no_dom' };
    ensureCss();
    var view = { tab: 'show', pair: null, confirm: '', msg: '', codeInput: '', busy: false, pairing: false };
    var ov = openSheet('☁️ 기기 연결 <span class="mlss-sub">PC·폰 자동 동기화</span>', '<div id="mlss-sync-body"></div>', onAction);
    var countId = 0;

    function bodyEl() { return ov ? ov.querySelector('#mlss-sync-body') : null; }
    function rerender() {
      var b = bodyEl();
      if (!b) return;
      var st = getSyncStatus();
      /* 코드를 보여 주는 중(방금 만든 코드·다른 기기 추가·미연결)이면 페어링 화면을 유지한다 */
      var showPair = !st.connected || view.pairing || !!view.pair;
      if (!showPair) b.innerHTML = renderConnected(st, view);
      else b.innerHTML = renderPairing(view);
      if (showPair) { var inp = ov.querySelector('#mlss-code-in'); if (inp && view.tab === 'join') { try { inp.value = view.codeInput || ''; } catch (_) {} } }
    }
    function stopCount() { if (countId) { clearInterval(countId); countId = 0; } }
    function startCount() {
      stopCount();
      if (!view.pair) return;
      countId = addInterval(function () {
        if (!view.pair || !sheet.el) { stopCount(); return; }
        var left = view.pair.expiresAt - sNow();
        var el = ov ? ov.querySelector('#mlss-count') : null;
        if (left <= 0) {
          stopCount();
          view.pair.expired = true;
          rerender();
          return;
        }
        if (el) { el.innerHTML = '⏳ 남은 시간 <b>' + fmtCountdown(left) + '</b>'; el.className = 'mlss-count'; }
      }, 1000);
    }
    function doStart() {
      if (view.busy) return;
      view.busy = true; view.msg = '';
      rerender();
      syncStartPairing().then(function (r) {
        view.busy = false;
        if (r && r.ok) { view.pair = r; view.pair.expired = false; view.msg = ''; rerender(); startCount(); }
        else { view.msg = (r && r.message) || syncErrText('server'); rerender(); }
      }, function () { view.busy = false; view.msg = syncErrText('network'); rerender(); });
    }
    function doJoin() {
      if (view.busy) return;
      var code6 = normalizeCode(view.codeInput);
      if (!code6) { view.msg = '숫자 6개를 넣어 주세요. 예) 482-910'; rerender(); return; }
      view.busy = true; view.msg = '';
      rerender();
      syncJoinByCode(code6).then(function (r) {
        view.busy = false;
        if (r && r.ok) {
          view.msg = ''; view.codeInput = ''; view.pairing = false; view.pair = null;
          stopCount();
          rerender();
          toast('연결 완료! 이제 자동으로 맞춰져요 ✓');
        } else { view.msg = (r && r.message) || syncErrText('server'); rerender(); }
      }, function () { view.busy = false; view.msg = syncErrText('network'); rerender(); });
    }
    function onAction(act, el) {
      if (act === 'tab') { view.tab = el.getAttribute('data-v') === 'join' ? 'join' : 'show'; view.msg = ''; rerender(); return; }
      if (act === 'start') { doStart(); return; }
      if (act === 'join') { doJoin(); return; }
      if (act === 'back') { view.pairing = false; view.pair = null; view.msg = ''; stopCount(); rerender(); return; }
      if (act === 'adddev') { view.pairing = true; view.tab = 'show'; view.pair = null; view.msg = ''; rerender(); doStart(); return; }
      if (act === 'syncnow') {
        if (view.busy) return;
        view.busy = true; view.msg = '';
        syncNow().then(function (r) {
          view.busy = false;
          if (r && r.ok) { toast('지금 맞췄어요 ✓'); rerender(); }
          else { view.msg = (r && r.message) || syncErrText('server'); rerender(); toast(view.msg); }
        });
        return;
      }
      if (act === 'rotate') { view.confirm = 'rotate'; view.msg = ''; rerender(); return; }
      if (act === 'rotate-yes') {
        view.confirm = ''; view.busy = true; rerender();
        syncRotateKey().then(function (r) {
          view.busy = false;
          if (r && r.ok) toast('새 키를 발급했어요. 옛 기기는 바로 차단됐어요 ✓');
          else toast((r && r.message) || syncErrText('server'));
          rerender();
        });
        return;
      }
      if (act === 'disconnect') { view.confirm = 'disconnect'; view.msg = ''; rerender(); return; }
      if (act === 'disconnect-yes') {
        view.confirm = ''; view.pairing = false; view.pair = null; view.tab = 'show'; stopCount();
        syncDisconnect();
        rerender();
        toast('이 기기의 연결을 끊었어요. 데이터는 그대로예요');
        return;
      }
      if (act === 'cancel') { view.confirm = ''; rerender(); return; }
    }
    ov.addEventListener('input', function (ev) {
      var t = ev.target;
      if (!t || t.id !== 'mlss-code-in') return;
      var d = digitsOnly(t.value).slice(0, 6);
      view.codeInput = d.length > 3 ? d.slice(0, 3) + '-' + d.slice(3) : d;
      try { t.value = view.codeInput; } catch (_) {}
    });
    ov.addEventListener('keydown', function (ev) {
      var t = ev.target;
      if (t && t.id === 'mlss-code-in' && (ev.key === 'Enter' || ev.keyCode === 13)) { ev.preventDefault(); doJoin(); }
    });
    sheet.cleanup = function () { stopCount(); };
    rerender();
    return { ok: true };
  }

  function renderSteps() {
    return '<div class="mlss-steps" aria-label="사용 순서">' +
      '<div class="mlss-step"><div class="mlss-step-ico">💻</div><b>1. PC에서 열기</b><span>☁️ 기기 연결 누르기</span></div>' +
      '<div class="mlss-step-arrow" aria-hidden="true">→</div>' +
      '<div class="mlss-step"><div class="mlss-step-ico">📱</div><b>2. 폰으로 QR 찍기</b><span>또는 숫자 6개 입력</span></div>' +
      '<div class="mlss-step-arrow" aria-hidden="true">→</div>' +
      '<div class="mlss-step"><div class="mlss-step-ico">✅</div><b>3. 끝!</b><span>앞으로 자동 맞춤</span></div>' +
      '</div>';
  }
  function renderFaqs() {
    return '<div class="mlss-faqs">' +
      '<details><summary>이메일·비번 없나요?</summary><p>없어요! 이름·전화번호·이메일 같은 개인정보를 하나도 저장하지 않아요. 무작위 열쇠와 차트 설정만 보관돼요.</p></details>' +
      '<details><summary>폰 바꾸면요?</summary><p>새 폰에서 [다른 기기 코드 입력하기]로 한 번만 연결하면 관심종목·선·프리셋이 그대로 돌아와요.</p></details>' +
      '<details><summary>남이 볼까봐요?</summary><p>이 숫자는 10분이 지나면 사라져요. [새 키 발급]을 누르면 옛 기기는 그 즉시 끊겨요.</p></details>' +
      '</div>';
  }
  function renderPairing(view) {
    var out = [renderSteps()];
    out.push('<div class="mlss-tabs" role="tablist">' +
      '<button type="button" role="tab" class="mlss-tab' + (view.tab === 'show' ? ' on' : '') + '" data-mlss="tab" data-v="show" aria-selected="' + (view.tab === 'show') + '">이 기기 코드 보여주기</button>' +
      '<button type="button" role="tab" class="mlss-tab' + (view.tab === 'join' ? ' on' : '') + '" data-mlss="tab" data-v="join" aria-selected="' + (view.tab === 'join') + '">다른 기기 코드 입력하기</button>' +
      '</div>');
    if (view.tab === 'show') {
      if (view.pair && !view.pair.expired) {
        out.push('<div class="mlss-pair">' +
          '<div class="mlss-qr">' + view.pair.qrSvg + '</div>' +
          '<div class="mlss-code" id="mlss-code">' + esc(view.pair.pairCode) + '</div>' +
          '<div class="mlss-count" id="mlss-count">⏳ 남은 시간 <b>' + fmtCountdown(view.pair.expiresAt - sNow()) + '</b></div>' +
          '<p class="mlss-hint">폰 카메라로 위 QR을 찍거나, 폰에서 <b>[다른 기기 코드 입력하기]</b>에 숫자 6개를 넣으세요.</p>' +
          '<div class="mlss-row2" style="width:100%">' +
          '<button type="button" class="mlss-btn ghost" data-mlss="start">🔄 새 번호 받기</button>' +
          (getSyncStatus().connected ? '<button type="button" class="mlss-btn ghost" data-mlss="back">← 연결됨 화면</button>' : '') +
          '</div></div>');
      } else if (view.pair && view.pair.expired) {
        out.push('<div class="mlss-panel"><div class="mlss-msg info">⌛ 시간이 다 됐어요. 번호는 10분 동안만 쓸 수 있어요.</div>' +
          (view.msg ? '<div class="mlss-msg err">' + esc(view.msg) + '</div>' : '') +
          '<button type="button" class="mlss-btn primary" data-mlss="start">' + (view.busy ? '⏳ 만드는 중…' : '🔄 새 번호 받기') + '</button>' +
          (getSyncStatus().connected ? '<button type="button" class="mlss-btn ghost" data-mlss="back">← 연결됨 화면</button>' : '') + '</div>');
      } else {
        out.push('<div class="mlss-panel">' +
          '<p class="mlss-lead">이 기기에 <b>번호와 QR</b>을 만들어 다른 기기(폰·PC)에 보여 주세요.</p>' +
          '<button type="button" class="mlss-btn primary" data-mlss="start">' + (view.busy ? '⏳ 만드는 중…' : '☁️ 연결 시작하기') + '</button>' +
          '<p class="mlss-hint">번호는 <b>10분 동안</b>만 쓸 수 있고, 한 번 쓰면 사라져요.</p>' +
          (view.msg ? '<div class="mlss-msg err">' + esc(view.msg) + '</div>' : '') +
          '</div>');
      }
    } else {
      out.push('<div class="mlss-panel">' +
        '<p class="mlss-lead">먼저 연결한 기기 화면에 보이는 <b>숫자 6개</b>를 넣어 주세요.</p>' +
        '<input class="mlss-code-in" id="mlss-code-in" type="text" inputmode="numeric" pattern="[0-9]*" autocomplete="one-time-code" maxlength="7" placeholder="482-910" aria-label="6자리 연결 번호" value="' + esc(view.codeInput || '') + '">' +
        '<button type="button" class="mlss-btn primary" data-mlss="join">' + (view.busy ? '⏳ 연결하는 중…' : '연결하기') + '</button>' +
        '<p class="mlss-hint">한 번 연결하면 관심종목·선·프리셋이 <b>그대로</b> 넘어와요.</p>' +
        (view.msg ? '<div class="mlss-msg err">' + esc(view.msg) + '</div>' : '') +
        '</div>');
    }
    out.push(renderFaqs());
    return out.join('');
  }
  function renderConnected(st, view) {
    var out = [];
    out.push('<div class="mlss-ok"><div class="mlss-ok-badge">연결됨 ✓</div>' +
      '<div class="mlss-ok-when">마지막 동기화: <b>' + esc(fmtAgo(st.lastSyncAt)) + '</b></div></div>');
    out.push('<button type="button" class="mlss-btn primary" data-mlss="syncnow">' + (view.busy ? '⏳ 맞추는 중…' : '🔄 지금 맞추기') + '</button>');
    out.push('<div class="mlss-row2">' +
      '<button type="button" class="mlss-btn ghost" data-mlss="adddev">➕ 다른 기기 추가</button>' +
      '<button type="button" class="mlss-btn ghost" data-mlss="rotate">🔑 새 키 발급</button>' +
      '</div>');
    out.push('<div class="mlss-row2"><button type="button" class="mlss-btn ghost danger" data-mlss="disconnect">🔓 연결 해제</button></div>');
    if (view.confirm === 'rotate') {
      out.push('<div class="mlss-confirm"><p>새 키를 발급하면 <b>지금까지 연결한 다른 기기는 바로 끊겨요.</b> 계속할까요?</p>' +
        '<div class="mlss-row2"><button type="button" class="mlss-btn primary sm" data-mlss="rotate-yes">발급하기</button>' +
        '<button type="button" class="mlss-btn ghost sm" data-mlss="cancel">취소</button></div></div>');
    }
    if (view.confirm === 'disconnect') {
      out.push('<div class="mlss-confirm"><p><b>이 기기의 연결만</b> 끊어요. 관심종목·선·프리셋은 이 기기에 그대로 남아요.</p>' +
        '<div class="mlss-row2"><button type="button" class="mlss-btn primary sm" data-mlss="disconnect-yes">연결 해제</button>' +
        '<button type="button" class="mlss-btn ghost sm" data-mlss="cancel">취소</button></div></div>');
    }
    if (view.msg) out.push('<div class="mlss-msg err" style="margin-top:10px">' + esc(view.msg) + '</div>');
    out.push('<p class="mlss-note">관심종목·차트 선·지표 설정·가격 알림·프리셋이 바뀌면 3초 뒤 자동으로 맞춰져요. 서버에는 무작위 열쇠와 설정만 보관되고 개인정보는 0개예요.</p>');
    out.push(renderFaqs());
    return out.join('');
  }

  /* ── 🔗 차트 공유 모달 ── */
  function openShareModal(o) {
    o = o || {};
    if (!DOC) return { ok: false, error: 'no_dom' };
    var state = o.state || {};
    if (!state.sym && o.item) {
      state = { sym: o.item.tk || o.item.key || o.item.id || state.sym || '', tf: state.tf || 'D', ind: state.ind || {}, indCfg: state.indCfg || {}, drawings: state.drawings || state.drawList || [] };
    }
    var enc = encodeChartState(state);
    if (!enc) { toast('공유할 차트 정보가 없어요'); return { ok: false, error: 'encode' }; }
    var dec = decodeChartState(enc);
    var base = o.baseUrl || defaultBaseUrl();
    var url = buildShareUrl(base, enc);
    var name = (o.item && (o.item.name || o.item.ko || o.item.label)) || state.sym;
    var sum = stateSummary(dec.ok ? dec : state);
    var html = [];
    html.push('<div class="mlss-sum"><div class="mlss-sum-t">' + esc(name) + ' <span class="mlss-sub">' + esc(dec.ok ? dec.sym : state.sym) + '</span></div>' +
      '<div class="mlss-sum-s">' + esc(sum.tf) + ' · 지표 ' + sum.indNames.length + '개 · 선 ' + sum.drawCount + '개</div>' +
      (sum.indNames.length ? '<div class="mlss-chips">' + sum.indNames.map(function (n) { return '<span class="mlss-chip">' + esc(n) + '</span>'; }).join('') + '</div>' : '') +
      '</div>');
    if (dec.ok && dec.dropped > 0) html.push('<div class="mlss-msg info">선이 많아 최근 ' + sum.drawCount + '개만 담았어요(나머지 ' + dec.dropped + '개는 뺐어요).</div>');
    html.push('<input class="mlss-url" id="mlss-share-url" type="text" readonly value="' + esc(url) + '" aria-label="공유 링크">');
    html.push('<button type="button" class="mlss-btn primary" data-mlss="copy">🔗 링크 복사</button>');
    html.push('<div class="mlss-row2">');
    if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
      html.push('<button type="button" class="mlss-btn ghost" data-mlss="native">📤 카톡·문자로 보내기</button>');
    }
    html.push('<button type="button" class="mlss-btn ghost" data-mlss="close">닫기</button></div>');
    html.push('<p class="mlss-guide">받는 사람도 로그인 없이 내 선 그대로 열린 실시간 차트를 봐요!</p>');
    html.push('<p class="mlss-note">링크에는 종목·봉주기·지표·선만 담겨요. 개인정보는 0개예요 · 서버 저장 0원!</p>');
    openSheet('🔗 차트 공유 <span class="mlss-sub">작도·지표 포함 1초 링크</span>', html.join(''), function (act) {
      if (act === 'copy') {
        copyText(url).then(function (ok) { toast(ok ? '링크를 복사했어요 ✓' : '복사가 안 돼요. 링크를 길게 눌러 복사해 주세요'); });
      } else if (act === 'native') {
        try { navigator.share({ title: '마켓라이브 차트', text: name + ' 차트 · ' + sum.tf + ' · 지표 ' + sum.indNames.length + '개', url: url }).catch(function () {}); } catch (_) {}
      }
    });
    return { ok: true, encoded: enc, url: url };
  }
  /* ── 받는 사람용: 공유받은 차트 저장 안내 ── */
  function openReceivedModal(state, opts) {
    opts = opts || {};
    if (!DOC) return { ok: false, error: 'no_dom' };
    var norm = normalizeShareState(state);
    if (!norm.ok) { toast(shareErrMsg(norm.error)); return { ok: false, error: norm.error }; }
    var sum = stateSummary(norm);
    var html = '<div class="mlss-sum"><div class="mlss-sum-t">🔗 공유받은 차트 <span class="mlss-sub">' + esc(norm.sym) + '</span></div>' +
      '<div class="mlss-sum-s">' + esc(sum.tf) + ' · 지표 ' + sum.indNames.length + '개 · 선 ' + sum.drawCount + '개</div>' +
      (sum.indNames.length ? '<div class="mlss-chips">' + sum.indNames.map(function (n) { return '<span class="mlss-chip">' + esc(n) + '</span>'; }).join('') + '</div>' : '') +
      '</div>' +
      '<p class="mlss-lead">보내 준 사람의 <b>선·지표 설정</b>이 그대로 열렸어요. 내 관심종목에는 아직 저장되지 않았어요.</p>' +
      '<button type="button" class="mlss-btn primary" data-mlss="save">💾 내 차트로 저장하기</button>' +
      '<div class="mlss-row2"><button type="button" class="mlss-btn ghost" data-mlss="close">그냥 보기</button></div>';
    openSheet('🔗 공유받은 차트', html, function (act) {
      if (act === 'save') {
        var res = null;
        if (typeof opts.onSave === 'function') { try { res = opts.onSave(clone(state)); } catch (_) {} }
        closeSheet();
        toast(res && res.ok === false ? '저장하지 못했어요' : '내 차트에 저장했어요 ✓');
      }
    });
    return { ok: true };
  }

  /* ── 🎯 프리셋 모달 ── */
  function openPresetsModal(o) {
    o = o || {};
    if (!DOC) return { ok: false, error: 'no_dom' };
    ensureCss();
    var curInd = o.curInd || {};
    var curCfg = o.curCfg || {};
    var shared = o.shared || null;
    var view = { delId: '', msg: '' };
    var html = [];
    html.push('<div id="mlss-preset-body"></div>');
    var ov = openSheet('🎯 차트 프리셋 <span class="mlss-sub">코딩 없이 원클릭</span>', html.join(''), onAction);
    function rerender() {
      var b = ov.querySelector('#mlss-preset-body');
      if (b) b.innerHTML = renderPresetsBody(view, curInd, curCfg, shared);
    }
    function findPreset(id) { var all = presetsList(), i; for (i = 0; i < all.length; i++) if (all[i].id === id) return all[i]; return null; }
    function onAction(act, el) {
      var id = el.getAttribute('data-v') || '';
      if (act === 'apply') {
        var p = findPreset(id);
        if (!p) return;
        if (typeof o.onApply === 'function') { try { o.onApply({ id: p.id, name: p.name, ind: clone(p.ind), indCfg: clone(p.indCfg) }); } catch (_) {} }
        closeSheet();
        toast('‘' + p.name + '’ 프리셋을 적용했어요');
        return;
      }
      if (act === 'share') {
        var p2 = findPreset(id);
        if (!p2) return;
        var url = presetsExportLink(p2, o.baseUrl || defaultBaseUrl());
        if (!url) { toast('공유 링크를 만들지 못했어요'); return; }
        copyText(url).then(function (ok) { toast(ok ? '프리셋 공유 링크를 복사했어요 ✓' : '복사가 안 돼요. 다시 눌러 주세요'); });
        return;
      }
      if (act === 'del') {
        if (view.delId !== id) {
          view.delId = id; view.msg = '';
          rerender();
          addTimeout(function () { if (view.delId === id && sheet.el) { view.delId = ''; rerender(); } }, 3500);
          return;
        }
        var r = presetsRemove(id);
        view.delId = '';
        toast(r.ok ? '프리셋을 지웠어요' : (r.message || '지우지 못했어요'));
        rerender();
        return;
      }
      if (act === 'save') {
        var inp = ov.querySelector('#mlss-preset-name');
        var name = inp ? inp.value : '';
        var res = presetsSave({ name: name, ind: curInd, indCfg: curCfg });
        if (!res.ok) { view.msg = res.message; rerender(); return; }
        view.msg = '';
        if (inp) inp.value = '';
        rerender();
        toast('프리셋을 저장했어요 ✓');
        return;
      }
      if (act === 'shared-apply') {
        if (shared && typeof o.onApply === 'function') { try { o.onApply({ name: shared.name, ind: clone(shared.ind), indCfg: clone(shared.indCfg) }); } catch (_) {} }
        closeSheet();
        toast('‘' + shared.name + '’ 프리셋을 적용했어요');
        return;
      }
      if (act === 'shared-save') {
        if (!shared) return;
        var rs = presetsSave({ name: shared.name, ind: shared.ind, indCfg: shared.indCfg });
        if (rs.ok) { shared = null; toast('내 프리셋에 저장했어요 ✓'); rerender(); }
        else { view.msg = rs.message; rerender(); }
        return;
      }
    }
    rerender();
    return { ok: true };
  }
  function renderPresetsBody(view, curInd, curCfg, shared) {
    var out = [], all = presetsList(), i, p;
    if (shared) {
      out.push('<div class="mlss-preset shared">' +
        '<div class="mlss-preset-top"><b class="mlss-preset-name">🔗 ' + esc(shared.name) + '</b><span class="mlss-preset-tag">공유받음</span></div>' +
        '<div class="mlss-chips">' + indCfgChips(shared.ind, shared.indCfg) + '</div>' +
        '<div class="mlss-preset-btns"><button type="button" class="mlss-btn primary sm" data-mlss="shared-apply">적용</button>' +
        '<button type="button" class="mlss-btn ghost sm" data-mlss="shared-save">💾 내 프리셋으로 저장</button></div></div>');
    }
    out.push('<div class="mlss-sum"><div class="mlss-sum-t">지금 차트 설정</div>' +
      '<div class="mlss-chips" style="margin-top:2px">' + (indCfgChips(curInd, curCfg) || '<span class="mlss-chip">켜진 지표 없음</span>') + '</div></div>');
    out.push('<div class="mlss-save-row">' +
      '<input class="mlss-input" id="mlss-preset-name" type="text" maxlength="24" placeholder="프리셋 이름 (예: 내 단타 세팅)" aria-label="프리셋 이름">' +
      '<button type="button" class="mlss-btn primary" data-mlss="save">💾 저장</button></div>');
    if (view.msg) out.push('<div class="mlss-msg err" style="margin-bottom:10px">' + esc(view.msg) + '</div>');
    out.push('<div class="mlss-sec">기본 프리셋 · 내 프리셋</div>');
    for (i = 0; i < all.length; i++) {
      p = all[i];
      out.push('<div class="mlss-preset">' +
        '<div class="mlss-preset-top"><b class="mlss-preset-name">' + esc(p.name) + '</b>' +
        '<span class="mlss-preset-tag">' + (p.builtin ? '기본' : '내 프리셋') + '</span></div>' +
        (p.desc ? '<div class="mlss-preset-desc">' + esc(p.desc) + '</div>' : '') +
        '<div class="mlss-chips">' + indCfgChips(p.ind, p.indCfg) + '</div>' +
        '<div class="mlss-preset-btns">' +
        '<button type="button" class="mlss-btn primary sm" data-mlss="apply" data-v="' + esc(p.id) + '">적용</button>' +
        '<button type="button" class="mlss-btn ghost sm" data-mlss="share" data-v="' + esc(p.id) + '">🔗 공유</button>' +
        (p.builtin ? '' : '<button type="button" class="mlss-btn ghost sm danger" data-mlss="del" data-v="' + esc(p.id) + '">' + (view.delId === p.id ? '정말 삭제?' : '삭제') + '</button>') +
        '</div></div>');
    }
    out.push('<p class="mlss-note">프리셋은 이 기기에만 저장돼요. [🔗 공유]를 누르면 링크 하나로 친구에게도 보낼 수 있어요.</p>');
    return out.join('');
  }

  /* ═════════════════════════════ 공개 API ═════════════════════════════ */
  var API = {
    VERSION: VERSION,
    sync: {
      init: syncInit,
      startPairing: syncStartPairing,
      joinByCode: syncJoinByCode,
      pushNow: syncPushNow,
      schedulePush: syncSchedulePush,
      pullNow: syncPullNow,
      syncNow: syncNow,
      rotateKey: syncRotateKey,
      disconnect: syncDisconnect,
      getStatus: getSyncStatus,
      normalizeCode: normalizeCode,
      fmtCode: fmtCode,
      openModal: openSyncModal,
      closeModal: closeSheet
    },
    share: {
      SHARE_PREFIX: SHARE_PREFIX,
      MAX_DRAWINGS: SHARE_MAX_DRAWINGS,
      TF_ALLOWED: TF_ALLOWED.slice(),
      IND_KEYS: IND_KEYS.slice(),
      DRAW_KINDS: DRAW_KINDS.slice(),
      encodeChartState: encodeChartState,
      decodeChartState: decodeChartState,
      normalizeShareState: normalizeShareState,
      buildShareUrl: buildShareUrl,
      readChartFromUrl: readChartFromUrl,
      stateSummary: stateSummary,
      tfLabel: tfLabel,
      openShareModal: openShareModal,
      openReceivedModal: openReceivedModal
    },
    presets: {
      BUILTIN: BUILTIN_PRESETS,
      list: presetsList,
      get: presetFind,
      save: presetsSave,
      remove: presetsRemove,
      replaceUser: presetsReplaceUser,
      encode: presetsEncode,
      decode: presetsDecode,
      exportLink: presetsExportLink,
      decodeLink: presetsDecodeLink,
      openModal: openPresetsModal
    },
    qr: { encode: qrEncode, svg: qrSvg, readFormat: qrReadFormat },
    _test: {
      utf8Bytes: utf8Bytes,
      utf8Decode: utf8Decode,
      b64urlEncode: b64urlEncode,
      b64urlDecode: b64urlDecode,
      safeJsonParse: safeJsonParse,
      sanitizeIndCfg: sanitizeIndCfg,
      sanitizeDrawing: sanitizeDrawing,
      sanitizeSym: sanitizeSym,
      normalizeCode: normalizeCode,
      fmtCode: fmtCode,
      esc: esc,
      formatBits: formatBits,
      maskBit: qrMaskBit,
      penalty: qrPenalty,
      rsDivisor: rsDivisor,
      rsRemainder: rsRemainder,
      drawingFromWire: drawingFromWire,
      drawingsToWire: drawingsToWire,
      indCfgChips: indCfgChips,
      stateSummary: stateSummary,
      CSS_TEXT: CSS_TEXT,
      syncInternal: S
    }
  };
  return API;
});

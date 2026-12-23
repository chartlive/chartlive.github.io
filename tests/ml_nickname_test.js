#!/usr/bin/env node
/* ══════════════════════════════════════════════════════════════════════
   ml_nickname.js 단위 테스트 — Node (외부 의존성 0)

     node tests/ml_nickname_test.js

   검증 범위: 자동 생성(익명개미XXXX) · 새로고침 유지 · 정리/2~10자 경계 ·
              사칭 금지어(우회 포함) · 욕설 차단(과탐 방지 포함) ·
              정상 변경/초기화 · CustomEvent('ml:nick-changed') 발송 ·
              손상된 저장값 복구 · localStorage 불가 폴백 · DOM 없는 환경 안전
   ══════════════════════════════════════════════════════════════════════ */
'use strict';

const assert = require('node:assert');
const path = require('node:path');

const MODULE_PATH = path.resolve(__dirname, '..', 'ml_nickname.js');
const DEFAULT_RE = /^익명개미\d{4}$/;

let PASS = 0;
let FAIL = 0;
const FAILED = [];

function check(name, fn) {
  try {
    fn();
    PASS++;
    console.log('  PASS  ' + name);
  } catch (e) {
    FAIL++;
    FAILED.push(name);
    const msg = (e && e.message ? e.message : String(e)).split('\n')[0];
    console.log('  FAIL  ' + name + '  —  ' + msg);
  }
}
function section(title) { console.log('\n── ' + title + ' ──'); }

/* ── 가짜 브라우저 (localStorage + window 이벤트) ── */
function makeStorage(init) {
  const map = Object.create(null);
  if (init) for (const k of Object.keys(init)) map[k] = String(init[k]);
  return {
    getItem(k) { return Object.prototype.hasOwnProperty.call(map, k) ? map[k] : null; },
    setItem(k, v) { map[k] = String(v); },
    removeItem(k) { delete map[k]; },
    clear() { for (const k of Object.keys(map)) delete map[k]; },
    _map: map
  };
}

function makeWindow(storage) {
  const listeners = Object.create(null);
  const w = {
    localStorage: storage,
    _events: [],
    _listeners: listeners,
    addEventListener(type, fn) { (listeners[type] = listeners[type] || []).push(fn); },
    removeEventListener(type, fn) { const a = listeners[type] || []; const i = a.indexOf(fn); if (i >= 0) a.splice(i, 1); },
    dispatchEvent(ev) { w._events.push(ev); (listeners[ev.type] || []).slice().forEach((fn) => fn(ev)); return true; }
  };
  return w;
}

function resetEnv() {
  delete globalThis.MLNick;
  delete require.cache[require.resolve(MODULE_PATH)];
  try { delete global.window; } catch (_) {}
  try { delete global.localStorage; } catch (_) {}
}

/* 모듈을 "새로고침" — 같은 저장소를 가진 새 창에서 다시 로드 */
function load(storage) {
  resetEnv();
  global.window = makeWindow(storage);
  global.localStorage = storage;
  return require(MODULE_PATH);
}

/* ══════════════════════════════════════════════════════════════════════
   A. 자동 생성 · 새로고침 유지
   ══════════════════════════════════════════════════════════════════════ */
section('A. 자동 생성 · 새로고침 유지');

check('A1. 빈 저장소 → get() 이 익명개미XXXX 4자리 자동 생성하고 localStorage[ml.nick] 에 저장', () => {
  const st = makeStorage();
  const M = load(st);
  assert.strictEqual(st.getItem('ml.nick'), null);
  const n = M.get();
  assert.match(n, DEFAULT_RE, '기본 닉네임 형식: ' + n);
  assert.strictEqual(n.length, 8, '익명개미(4) + 숫자 4자리 = 8자');
  assert.strictEqual(st.getItem('ml.nick'), n, '저장소에 같은 값이 저장돼야 한다');
});

check('A2. 같은 세션에서 get() 반복 호출은 항상 같은 값', () => {
  const st = makeStorage();
  const M = load(st);
  const a = M.get();
  for (let i = 0; i < 20; i++) assert.strictEqual(M.get(), a);
});

check('A3. 새로고침(모듈 재로드 · 같은 저장소) → 자동 생성된 닉네임 유지', () => {
  const st = makeStorage();
  const M1 = load(st);
  const first = M1.get();
  const M2 = load(st);                         // 새로고침 시뮬레이션
  assert.strictEqual(M2.get(), first);
  assert.strictEqual(st.getItem('ml.nick'), first);
});

check('A4. 사용자 지정 닉네임 → 새로고침 후에도 유지', () => {
  const st = makeStorage();
  const M1 = load(st);
  M1.get();
  const r = M1.set('불개미999');
  assert.strictEqual(r.ok, true);
  const M2 = load(st);
  assert.strictEqual(M2.get(), '불개미999');
});

check('A5. localStorage 를 아예 못 쓸 때(예외)도 get/set 이 세션 메모리로 동작', () => {
  resetEnv();
  global.window = {
    get localStorage() { throw new Error('SecurityError: denied'); },
    addEventListener() {},
    dispatchEvent() { return true; }
  };
  const M = require(MODULE_PATH);
  const a = M.get();
  assert.match(a, DEFAULT_RE);
  assert.strictEqual(M.get(), a);
  const r = M.set('메모리개미');
  assert.strictEqual(r.ok, true);
  assert.strictEqual(M.get(), '메모리개미');
  resetEnv();
});

check('A6. makeDefaultNick 300회 — 전부 익명개미 + 숫자 4자리(0000~9999)', () => {
  const st = makeStorage();
  const M = load(st);
  const seen = new Set();
  for (let i = 0; i < 300; i++) {
    const n = M._test.makeDefaultNick();
    assert.match(n, DEFAULT_RE, n);
    assert.strictEqual(n.length, 8);
    seen.add(n);
  }
  assert.ok(seen.size > 250, '랜덤이어야 한다 (서로 다른 값 ' + seen.size + '/300)');
});

check('A7. 자동 생성된 기본 닉네임은 validateNick 을 통과한다', () => {
  const M = load(makeStorage());
  for (let i = 0; i < 50; i++) {
    const n = M._test.makeDefaultNick();
    const v = M.validateNick(n);
    assert.strictEqual(v.ok, true, n + ' → ' + v.error);
  }
});

/* ══════════════════════════════════════════════════════════════════════
   B. 정리(sanitize)·검증 · 2~10자 경계
   ══════════════════════════════════════════════════════════════════════ */
section('B. 정리(sanitize) · 2~10자 경계');

const M0 = load(makeStorage());

check('B1. sanitizeNick — 앞뒤 공백 제거', () => {
  assert.strictEqual(M0.sanitizeNick('   불개미   '), '불개미');
  assert.strictEqual(M0.sanitizeNick('\u3000불개미\u3000'), '불개미');
});

check('B2. sanitizeNick — 줄바꿈·탭은 공백으로, 연속 공백은 1칸으로', () => {
  assert.strictEqual(M0.sanitizeNick('불\t개미'), '불 개미');
  assert.strictEqual(M0.sanitizeNick('불\n개미'), '불 개미');
  assert.strictEqual(M0.sanitizeNick('불   개미'), '불 개미');
  assert.strictEqual(M0.sanitizeNick('  불 \n  개미  '), '불 개미');
});

check('B3. sanitizeNick — 제어문자·제로폭·양방향 제어 제거', () => {
  assert.strictEqual(M0.sanitizeNick('개\u0007미\u0000왕'), '개미왕');
  assert.strictEqual(M0.sanitizeNick('개\u200B미\u200D왕\uFEFF'), '개미왕');
  assert.strictEqual(M0.sanitizeNick('개\u202E미\u2066왕'), '개미왕');
  assert.strictEqual(M0.sanitizeNick('\u0001\u0002\u0003'), '');
});

check('B4. NFC 정규화 — 자모 분리 입력도 한 글자로 합쳐진다', () => {
  const nfd = '\u1100\u1161\u1102\u1161';      // '가나' 를 자모로 풀어 쓴 것
  assert.strictEqual(M0.sanitizeNick(nfd), '가나');
  assert.strictEqual(M0.validateNick(nfd).nick, '가나');
});

check('B5. 길이 경계 — 1자 거부 / 2자 통과 / 10자 통과 / 11자 거부', () => {
  assert.strictEqual(M0.validateNick('개').ok, false);
  assert.strictEqual(M0.validateNick('개').error, M0._test.ERR.SHORT);
  assert.strictEqual(M0.validateNick('개미').ok, true);
  const ten = '가나다라마바사아자차';
  assert.strictEqual(ten.length, 10);
  assert.strictEqual(M0.validateNick(ten).ok, true, '10자 통과');
  const eleven = ten + '카';
  assert.strictEqual(M0.validateNick(eleven).ok, false, '11자 거부');
  assert.strictEqual(M0.validateNick(eleven).error, M0._test.ERR.LONG);
});

check('B6. 앞뒤 공백은 길이에서 빠진다 — "  가나다라마바사아자차  " 는 10자로 통과', () => {
  const r = M0.validateNick('  가나다라마바사아자차  ');
  assert.strictEqual(r.ok, true);
  assert.strictEqual(r.nick, '가나다라마바사아자차');
});

check('B7. 글자 수는 유니코드 코드포인트 기준 — 이모지 🐜 는 1자', () => {
  assert.strictEqual(M0._test.nickLen('🐜🐜'), 2);
  assert.strictEqual(M0.validateNick('🐜').ok, false, '1자');
  assert.strictEqual(M0.validateNick('🐜🐜').ok, true, '2자');
  assert.strictEqual(M0.validateNick('🐜'.repeat(10)).ok, true, '10자');
  assert.strictEqual(M0.validateNick('🐜'.repeat(11)).ok, false, '11자');
});

check('B8. 비어 있는 입력 — null / undefined / 공백만 → EMPTY 에러', () => {
  for (const raw of [null, undefined, '', '   ', '\n\t ']) {
    const r = M0.validateNick(raw);
    assert.strictEqual(r.ok, false);
    assert.strictEqual(r.error, M0._test.ERR.EMPTY);
  }
});

check('B9. validateNick 은 저장하지 않는다 · 성공 시 { ok:true, nick, error:null }', () => {
  const st = makeStorage();
  const M = load(st);
  const r = M.validateNick('불개미777');
  assert.deepStrictEqual(r, { ok: true, nick: '불개미777', error: null });
  assert.strictEqual(st.getItem('ml.nick'), null, 'validateNick 은 저장소를 건드리지 않아야 한다');
});

/* ══════════════════════════════════════════════════════════════════════
   C. 사칭 금지어 차단
   ══════════════════════════════════════════════════════════════════════ */
section('C. 사칭 금지어 차단');

check('C1. 지정 사칭 금지어 전부 차단 (관리자·운영자·어드민·admin·master·마켓라이브·공식·공식·시스템·운영팀·개발자)', () => {
  const banned = ['관리자', '운영자', '어드민', '운영팀', '개발자', 'admin', 'Admin', 'ADMIN', 'master', 'Master',
    '마켓라이브', 'marketlive', 'MarketLive', '공식', 'official', 'Official', '시스템', 'SYSTEM', 'system'];
  for (const w of banned) {
    const r = M0.validateNick(w);
    assert.strictEqual(r.ok, false, w + ' → 통과되면 안 된다');
    assert.ok(/사칭/.test(r.error), w + ' → 에러 메시지: ' + r.error);
  }
});

check('C2. 띄어쓰기·기호·숫자 치환 우회도 차단', () => {
  const evasions = ['a d m i n', 'adm1n', '4dmin', 'a-d-m-i-n', '관 리 자', '관리 자', '운 영 자',
    'm4rketlive', 'M@rketlive', '공 식', 's y s t e m', '0fficial', '마켓 라이브', '개발자님', 'admin123'];
  for (const w of evasions) {
    const r = M0.validateNick(w);
    assert.strictEqual(r.ok, false, w + ' → 우회가 뚫렸다');
  }
});

check('C3. 정상 닉네임은 막지 않는다', () => {
  const allowed = ['개미왕', '불개미', '개미지옥', '미친개미', '대니오빠', '헬로키티', '개미1234',
    '주식하는개미', '불개미999', '알개미'];
  for (const w of allowed) {
    const r = M0.validateNick(w);
    assert.strictEqual(r.ok, true, w + ' → 막히면 안 된다 (' + r.error + ')');
  }
});

/* ══════════════════════════════════════════════════════════════════════
   D. 욕설·비속어 차단 (과탐 방지 포함)
   ══════════════════════════════════════════════════════════════════════ */
section('D. 욕설·비속어 차단');

check('D1. 흔한 한국어 욕설 차단', () => {
  const bad = ['씨발', '시발년', '병신', '븅신', '개새끼', '좆같은', '좆나', '존나', '지랄', '닥쳐', '꺼져',
    '미친놈', 'ㅅㅂ', 'ㅂㅅ', '창녀', '강간', '야동', '섹스'];
  for (const w of bad) {
    const r = M0.validateNick(w);
    assert.strictEqual(r.ok, false, w + ' → 통과되면 안 된다');
    assert.ok(/욕설/.test(r.error), w + ' → 에러 메시지: ' + r.error);
  }
});

check('D2. 흔한 영어 욕설 차단 (대소문자·기호·숫자 치환 포함)', () => {
  const bad = ['fuck', 'FUCK', 'fuckyou', 'sh1t', 'bitch', 'Bitches', 'a$$hole', 'B4STARD', 'b1tch', 'whore', 'nigger'];
  for (const w of bad) {
    const r = M0.validateNick(w);
    assert.strictEqual(r.ok, false, w + ' → 통과되면 안 된다');
    assert.ok(/욕설/.test(r.error), w + ' → 에러 메시지: ' + r.error);
  }
});

check('D3. 욕설이 아닌 정상 낱말은 과탐으로 막지 않는다 (classic · assassin · grape · peacock · cocktail)', () => {
  const ok = ['classic', 'assassin', 'grape', 'peacock', 'cocktail', 'hello', 'vip개미'];
  for (const w of ok) {
    const r = M0.validateNick(w);
    assert.strictEqual(r.ok, true, w + ' → 과탐으로 막혔다 (' + r.error + ')');
  }
});

check('D4. 공백·기호를 끼워 넣은 영어 욕설 우회 차단 (f u c k, sh!t)', () => {
  assert.strictEqual(M0.validateNick('f u c k').ok, false);
  assert.strictEqual(M0.validateNick('sh!t').ok, false);
});

/* ══════════════════════════════════════════════════════════════════════
   E. set / reset / 이벤트 발송
   ══════════════════════════════════════════════════════════════════════ */
section('E. set · reset · 이벤트 발송');

check('E1. 정상 변경 — { ok:true, nick, error:null } · 저장 · get() 반영', () => {
  const st = makeStorage();
  const M = load(st);
  M.get();
  const r = M.set('불개미999');
  assert.deepStrictEqual(r, { ok: true, nick: '불개미999', error: null });
  assert.strictEqual(st.getItem('ml.nick'), '불개미999');
  assert.strictEqual(M.get(), '불개미999');
});

check('E2. set 은 정리된 값을 저장한다 — "  불  개미  " → "불 개미"', () => {
  const st = makeStorage();
  const M = load(st);
  const r = M.set('  불  개미  ');
  assert.strictEqual(r.ok, true);
  assert.strictEqual(r.nick, '불 개미');
  assert.strictEqual(st.getItem('ml.nick'), '불 개미');
});

check('E3. 실패한 set — ok:false · 기존 닉네임 유지 · 저장소 그대로 · error 메시지', () => {
  const st = makeStorage();
  const M = load(st);
  M.set('불개미999');
  const r = M.set('관리자');
  assert.strictEqual(r.ok, false);
  assert.strictEqual(r.nick, '불개미999', '실패 시 기존 닉네임을 돌려줘야 한다');
  assert.ok(typeof r.error === 'string' && r.error.length > 0);
  assert.strictEqual(st.getItem('ml.nick'), '불개미999');
  assert.strictEqual(M.get(), '불개미999');
});

check('E4. set 성공 → window 에 CustomEvent("ml:nick-changed") 1회, detail.nick = 저장된 닉네임', () => {
  const st = makeStorage();
  const M = load(st);
  M.get();
  const got = [];
  global.window.addEventListener('ml:nick-changed', (e) => got.push(e));
  const r = M.set('대니개미');
  assert.strictEqual(r.ok, true);
  assert.strictEqual(got.length, 1, '정확히 1회 발송');
  assert.strictEqual(got[0].type, 'ml:nick-changed');
  assert.strictEqual(got[0].detail.nick, '대니개미');
  assert.ok(global.window._events.some((e) => e.type === 'ml:nick-changed'), 'window.dispatchEvent 로 나가야 한다');
});

check('E5. set 실패 시 이벤트를 보내지 않는다', () => {
  const st = makeStorage();
  const M = load(st);
  M.set('불개미999');
  const got = [];
  global.window.addEventListener('ml:nick-changed', (e) => got.push(e));
  M.set('관리자');
  M.set('a');
  M.set('');
  assert.strictEqual(got.length, 0);
});

check('E6. set 성공 시 이벤트는 저장된(정리된) 닉네임으로 나간다', () => {
  const st = makeStorage();
  const M = load(st);
  const got = [];
  global.window.addEventListener('ml:nick-changed', (e) => got.push(e.detail.nick));
  M.set('   불  개미  ');
  assert.deepStrictEqual(got, ['불 개미']);
});

check('E7. reset() → 새 익명개미XXXX (이전과 다름) · 저장 · get() 반영 · 이벤트 발송', () => {
  const st = makeStorage();
  const M = load(st);
  M.set('불개미999');
  const got = [];
  global.window.addEventListener('ml:nick-changed', (e) => got.push(e.detail.nick));
  const r = M.reset();
  assert.strictEqual(r.ok, true);
  assert.match(r.nick, DEFAULT_RE);
  assert.notStrictEqual(r.nick, '불개미999');
  assert.strictEqual(st.getItem('ml.nick'), r.nick);
  assert.strictEqual(M.get(), r.nick);
  assert.deepStrictEqual(got, [r.nick], 'reset 도 ml:nick-changed 를 보낸다');
});

check('E8. reset() 를 연달아 → 직전 값과 겹치지 않는다 (10회)', () => {
  const st = makeStorage();
  const M = load(st);
  let prev = M.get();
  for (let i = 0; i < 10; i++) {
    const r = M.reset();
    assert.notStrictEqual(r.nick, prev, '연속 reset 값이 같으면 안 된다');
    prev = r.nick;
  }
});

/* ══════════════════════════════════════════════════════════════════════
   F. 손상된 저장값 복구 · 정규화
   ══════════════════════════════════════════════════════════════════════ */
section('F. 손상된 저장값 복구 · 정규화');

check('F1. 저장값이 사칭 금지어("관리자") → get() 이 새 익명개미XXXX 로 교체·저장', () => {
  const st = makeStorage({ 'ml.nick': '관리자' });
  const M = load(st);
  const n = M.get();
  assert.match(n, DEFAULT_RE);
  assert.strictEqual(st.getItem('ml.nick'), n);
});

check('F2. 저장값이 너무 짧음("a") → 새 익명개미XXXX 로 교체', () => {
  const st = makeStorage({ 'ml.nick': 'a' });
  const M = load(st);
  assert.match(M.get(), DEFAULT_RE);
});

check('F3. 저장값이 너무 김(11자) → 새 익명개미XXXX 로 교체', () => {
  const st = makeStorage({ 'ml.nick': '가나다라마바사아자차카' });
  const M = load(st);
  assert.match(M.get(), DEFAULT_RE);
});

check('F4. 저장값 앞뒤 공백("  불개미  ") → 정리된 "불개미" 로 복구·저장', () => {
  const st = makeStorage({ 'ml.nick': '  불개미  ' });
  const M = load(st);
  assert.strictEqual(M.get(), '불개미');
  assert.strictEqual(st.getItem('ml.nick'), '불개미');
});

check('F5. 저장값이 이미 익명개미XXXX → 그대로 유지 (불필요한 재발급 금지)', () => {
  const st = makeStorage({ 'ml.nick': '익명개미4821' });
  const M = load(st);
  for (let i = 0; i < 5; i++) assert.strictEqual(M.get(), '익명개미4821');
  assert.strictEqual(st.getItem('ml.nick'), '익명개미4821');
});

check('F6. 저장값이 빈 문자열/null → 새 익명개미XXXX 자동 생성', () => {
  const st = makeStorage({ 'ml.nick': '' });
  const M = load(st);
  const n = M.get();
  assert.match(n, DEFAULT_RE);
  assert.strictEqual(st.getItem('ml.nick'), n);
});

/* ══════════════════════════════════════════════════════════════════════
   G. API 형태 · DOM 없는 환경 · 중복 로드 가드
   ══════════════════════════════════════════════════════════════════════ */
section('G. API 형태 · DOM 없는 환경 · 중복 로드 가드');

check('G1. window.MLNick 공개 API — 요구 함수·상수 모두 존재', () => {
  const M = load(makeStorage());
  assert.strictEqual(typeof window.MLNick, 'object');
  assert.strictEqual(window.MLNick, M);
  assert.strictEqual(window.MLNick.version, '1.0.0');
  assert.strictEqual(window.MLNick.STORE_KEY, 'ml.nick');
  assert.strictEqual(window.MLNick.EVENT_NAME, 'ml:nick-changed');
  for (const fn of ['sanitizeNick', 'validateNick', 'get', 'set', 'reset', 'renderSettingsCard', 'openModal', 'closeModal']) {
    assert.strictEqual(typeof window.MLNick[fn], 'function', fn + ' 는 함수여야 한다');
  }
});

check('G2. DOM 이 없는 환경에서 UI 함수는 던지지 않고 null/false 를 돌려준다', () => {
  const M = load(makeStorage());
  assert.strictEqual(typeof document, 'undefined');
  assert.strictEqual(M.renderSettingsCard(null), null);
  assert.strictEqual(M.renderSettingsCard('#none'), null);
  assert.strictEqual(M.openModal(), null);
  assert.strictEqual(M.closeModal(), false);
});

check('G3. 중복 로드 가드 — 이미 로드된 뒤 다시 require 해도 같은 객체, 상태 유지', () => {
  const st = makeStorage();
  const M1 = load(st);
  M1.set('불개미999');
  delete require.cache[require.resolve(MODULE_PATH)];
  const M2 = require(MODULE_PATH);      // globalThis.MLNick 이 살아 있는 상태
  assert.strictEqual(M2, M1);
  assert.strictEqual(M2.get(), '불개미999');
});

check('G4. 이벤트 이름·상세 키는 "ml:nick-changed" / detail.nick 로 고정', () => {
  const M = load(makeStorage());
  assert.strictEqual(M.EVENT_NAME, 'ml:nick-changed');
  const got = [];
  global.window.addEventListener(M.EVENT_NAME, (e) => got.push(e.detail));
  M.set('불개미1');
  assert.strictEqual(got.length, 1);
  assert.deepStrictEqual(Object.keys(got[0]), ['nick']);
});

/* ══════════════════════════════════════════════════════════════════════
   결과
   ══════════════════════════════════════════════════════════════════════ */
resetEnv();
console.log('\n══════════════════════════════════════════════════');
console.log(' ml_nickname.js 단위 테스트  PASS ' + PASS + '  FAIL ' + FAIL);
if (FAIL) {
  console.log(' 실패: ' + FAILED.join(' | '));
  process.exit(1);
}
console.log(' 전체 PASS ✔');
process.exit(0);

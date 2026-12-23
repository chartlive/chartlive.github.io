/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 · 🍀 오늘의 투자 명언 뽑기 — 포켓몬 TCG 스타일 트레이딩 카드 (v2.0.0)
   ─ 개미놀이터용 미니게임. 기존 파일(app.js·index.html·sw.js·worker)과
     충돌하지 않는 단일 파일 모듈 (CSS 자동 주입 · 외부 라이브러리 0).
   ─ 연동: <script src="ml_quote_game.js"></script> 한 줄 + 버튼에서 window.openQuoteGame()
   ─ 저장: localStorage 키 "ml_quote_daily_v1"
       { v, daily:{date,id}, draws:{total,day,today}, pity, fav:[id…], lastId, sound }
   ─ 공개 API: window.openQuoteGame() / window.MLQuoteGame
       { version, open, close, isOpen, getState, resetState, QUOTES, GRADES,
         buildShareCard(id) → Promise<{canvas,name,text}>, _test }
   ─ v2.0.0 (2026-12-22): 카드 UI·공유 PNG(1080×1350 ×2 = 2160×2700)를
     포켓몬 TCG 문법으로 전면 리디자인 —
       · SSR(전설 황금 홀로그램 ★5) · SR(바이올렛/실버 메탈 ★4) · R(네이비/브론즈 ★3)
       · 상단 [등급 배지]+[작성자/역할] ↔ [No.001 / 060]+★
       · 중앙 홀로그램 일러스트 창(카테고리별 엠블럼 13종 + 추상 기하 아트)
       · 균형 줄바꿈 최적화(DP) 명언 · 하단 ✦ 효과(한 줄 해석) 박스
       · 메타 바(태그 ↔ 타입) · 푸터(날짜 ↔ marketlive.kr)
       · 모달 카드 3D 기울기 + 홀로그램 반사광 (prefers-reduced-motion 존중)
   ─ 명언 60선: 전설 거장 30(실제 발언·출처 확인) + 찐 개미 K-주식 30
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';
  if (window.MLQuoteGame && window.MLQuoteGame.version) return;

  var VERSION = '2.0.1';
  var STORE_KEY = 'ml_quote_daily_v1';
  var FONT = '"Pretendard Variable", Pretendard, -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", "Segoe UI", sans-serif';
  var PITY_MAX = 10;          /* 10회 연속 SSR 미출현이면 다음 뽑기 SSR 확정 */
  var KST_MS = 9 * 3600e3;

  function $(sel, root) { return (root || document).querySelector(sel); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function num(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function kstDate(ms) { return new Date((ms || Date.now()) + KST_MS); }
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function pad3(n) { n = Math.max(0, Math.floor(n)); return (n < 10 ? '00' : (n < 100 ? '0' : '')) + n; }
  function kstYmd(ms) { var d = kstDate(ms); return d.getUTCFullYear() + '-' + pad2(d.getUTCMonth() + 1) + '-' + pad2(d.getUTCDate()); }
  function kstYmdCompact(ms) { return kstYmd(ms).replace(/-/g, ''); }
  function kstYmdDot(ms) { return kstYmd(ms).replace(/-/g, '.'); }
  function kstHM(ms) { var d = kstDate(ms); return pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()); }
  function kstDayLabel(ymd) {
    var p = String(ymd || '').split('-');
    var d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
    var wd = ['일', '월', '화', '수', '목', '금', '토'][d.getUTCDay()];
    return (+p[1]) + '월 ' + (+p[2]) + '일 (' + wd + ')';
  }
  function kstStampShare() {
    var d = kstDate();
    var wd = ['일', '월', '화', '수', '목', '금', '토'][d.getUTCDay()];
    return d.getUTCFullYear() + '.' + pad2(d.getUTCMonth() + 1) + '.' + pad2(d.getUTCDate()) + ' (' + wd + ') ' + pad2(d.getUTCHours()) + ':' + pad2(d.getUTCMinutes()) + ' KST';
  }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function reduceMotion() {
    try { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (_) { return false; }
  }
  function repeatChar(ch, n) { var s = ''; for (var i = 0; i < n; i++) s += ch; return s; }
  /* v4.12.48 · 공유 카드 푸터에서 제작자 크레딧('by 닉네임') 제거 — 그 자리에 marketlive.kr 주소를 중앙 정렬 */
  function mLNick() {
    try { if (window.MLNick && typeof window.MLNick.get === 'function') return String(window.MLNick.get() || '').trim(); } catch (_) {}
    return '';
  }

  var CSS = [
    '.mlq-backdrop{position:fixed;inset:0;z-index:190;background:rgba(3,6,14,.72);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);opacity:0;transition:opacity .26s ease;}',
    '.mlq-backdrop.on{opacity:1;}',
    '.mlq-wrap{position:fixed;inset:0;z-index:192;display:flex;align-items:flex-end;justify-content:center;pointer-events:none;}',
    '.mlq-wrap[hidden],.mlq-backdrop[hidden],.mlq[hidden],.mlq [hidden]{display:none!important;}',
    'html.mlq-open,html.mlq-open body{overflow:hidden!important;}',
    '.mlq,.mlq *{box-sizing:border-box;}',
    '.mlq{pointer-events:auto;position:relative;display:flex;flex-direction:column;width:100%;max-width:560px;height:92dvh;max-height:820px;color:#eef2f9;background:radial-gradient(120% 60% at 50% 0%,#16233f 0%,rgba(13,20,38,0) 62%),linear-gradient(180deg,#0b1224 0%,#0a101f 55%,#070c17 100%);border:1px solid rgba(245,196,81,.3);border-bottom:0;border-radius:24px 24px 0 0;box-shadow:0 -24px 70px rgba(0,0,0,.65),inset 0 1px 0 rgba(255,255,255,.06);overflow:hidden;transform:translateY(104%);transition:transform .34s cubic-bezier(.2,.9,.25,1);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Noto Sans KR","Segoe UI",sans-serif;font-size:14px;line-height:1.4;letter-spacing:-.2px;text-align:left;color-scheme:dark;}',
    '.mlq.on{transform:translateY(0);}',
    '@media (min-width:760px){',
    '  .mlq-wrap{align-items:center;padding:24px;}',
    '  .mlq{width:476px;height:min(94dvh,860px);border:1px solid rgba(245,196,81,.3);border-radius:26px;box-shadow:0 36px 90px rgba(0,0,0,.68),inset 0 1px 0 rgba(255,255,255,.06);transform:scale(.95);opacity:0;transition:transform .24s cubic-bezier(.2,.9,.25,1),opacity .2s ease;}',
    '  .mlq.on{transform:none;opacity:1;}',
    '  .mlq-hd-t h2{font-size:18px;}',
    '  .mlq-hd-t p{font-size:12px;}',
    '  .mlq-tab{height:36px;font-size:13px;padding:0 14px;}',
                            '  .mlq-fav-q{font-size:15.5px;}',
    '  .mlq-btn{height:48px;font-size:14px;}',
    '}',
    '.mlq:focus{outline:none;}',
    '.mlq button:focus{outline:none;}',
    '.mlq button:focus-visible{outline:2px solid rgba(245,196,81,.8);outline-offset:2px;}',
    ':where(.mlq) button{font-family:inherit;letter-spacing:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent;margin:0;border:0;background:none;color:inherit;padding:0;}',
    ':where(.mlq) p{margin:0;}:where(.mlq) h2{margin:0;}:where(.mlq) ul{margin:0;padding:0;list-style:none;}',
    '.mlq-grab{display:none;}',
    '@media (max-width:759px){.mlq{padding-bottom:env(safe-area-inset-bottom,0px);}.mlq-grab{display:grid;place-items:center;height:20px;flex:0 0 auto;box-shadow:0 0 0 0 transparent;}.mlq-grab span{width:38px;height:4px;border-radius:2px;background:rgba(255,255,255,.16);}}',
    '@media (min-width:760px){.mlq-grab{display:none;}}',

    /* 헤더 */
    '.mlq-hd{display:flex;align-items:center;gap:10px;padding:12px 14px 8px 16px;flex:0 0 auto;}',
    '.mlq-hd-ic{flex:0 0 auto;width:40px;height:40px;border-radius:14px;display:grid;place-items:center;font-size:20px;background:radial-gradient(circle at 30% 25%,rgba(255,231,176,.38),rgba(245,196,81,.09) 62%,transparent);border:1px solid rgba(245,196,81,.42);box-shadow:0 0 20px rgba(245,196,81,.18);}',
    '.mlq-hd-t{flex:1 1 auto;min-width:0;}',
    '.mlq-hd-t h2{font-size:17px;font-weight:850;letter-spacing:-.5px;color:#fff3d6;line-height:1.22;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlq-hd-t p{margin-top:2px;font-size:11.5px;font-weight:650;color:#9aa7bd;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlq-icbtn{flex:0 0 auto;width:34px;height:34px;border-radius:11px;display:grid;place-items:center;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.1)!important;color:#b9c4d8!important;font-size:15px;line-height:1;}',
    '.mlq-icbtn:active{transform:scale(.93);}',

    /* 탭 */
    '.mlq-tabs{display:flex;align-items:center;gap:6px;padding:2px 14px 10px;flex:0 0 auto;min-width:0;}',
    '.mlq-tab{height:34px;padding:0 12px;border-radius:11px;font-size:12.5px;font-weight:800;letter-spacing:-.3px;color:#9aa7bd!important;background:rgba(255,255,255,.045)!important;border:1px solid rgba(255,255,255,.085)!important;display:inline-flex;align-items:center;gap:5px;white-space:nowrap;flex:0 0 auto;}',
    '.mlq-tab.on{color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border-color:rgba(255,231,176,.7)!important;box-shadow:0 6px 16px rgba(245,196,81,.24);}',
    '.mlq-cnt{font-style:normal;font-size:11px;font-weight:850;min-width:18px;height:18px;padding:0 5px;border-radius:999px;display:inline-grid;place-items:center;background:rgba(255,255,255,.12);color:inherit;line-height:1;}',
    '.mlq-tab.on .mlq-cnt{background:rgba(26,18,6,.16);}',
    '.mlq-count{margin-left:auto;flex:0 1 auto;min-width:0;font-size:11px;font-weight:750;color:#8e9bb0;letter-spacing:-.1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums;}',

    /* 본문 */
    '.mlq-body{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;overflow-y:auto;overflow-x:hidden;padding:0 14px 8px;-webkit-overflow-scrolling:touch;overscroll-behavior:auto;}',
    '.mlq-body::-webkit-scrollbar{width:0;height:0;display:none;}',
    '.mlq-view{width:100%;}',
    '.mlq-view[data-mlq-view="play"]{flex:1 1 auto;display:flex;}',
    '.mlq-stage{position:relative;flex:1 1 auto;width:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:4px 0;}',
    '.mlq-fx{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:6;}',
    '.mlq-flash{position:absolute;left:50%;top:46%;width:340px;height:340px;margin:-170px 0 0 -170px;border-radius:50%;pointer-events:none;opacity:0;z-index:2;background:radial-gradient(circle,rgba(255,246,220,.95) 0%,rgba(255,215,120,.55) 26%,rgba(245,196,81,.18) 48%,rgba(245,196,81,0) 70%);}',
    '.mlq-flash.go{animation:mlqFlash .62s ease-out forwards;}',
    '@keyframes mlqFlash{0%{opacity:0;transform:scale(.35);}18%{opacity:1;}100%{opacity:0;transform:scale(1.55);}}',
    '.mlq-talk{position:absolute;left:50%;top:40%;z-index:7;pointer-events:none;font-size:44px;font-weight:900;letter-spacing:-1px;color:#ffe7b0;text-shadow:0 0 22px rgba(245,196,81,.85),0 4px 10px rgba(0,0,0,.5);opacity:0;transform:translate(-50%,0) scale(.4);}',
    '.mlq-talk.go{animation:mlqTalk .72s cubic-bezier(.2,.9,.3,1) forwards;}',
    '@keyframes mlqTalk{0%{opacity:0;transform:translate(-50%,0) scale(.35) rotate(-10deg);}22%{opacity:1;transform:translate(-50%,-18px) scale(1.28) rotate(4deg);}60%{opacity:1;transform:translate(-50%,-44px) scale(1.05) rotate(0);}100%{opacity:0;transform:translate(-50%,-86px) scale(.9);}}',

    /* 쿠키(황금 캡슐) */
    '.mlq-cookie-zone{display:none;flex-direction:column;align-items:center;justify-content:center;width:100%;position:relative;z-index:3;padding:6px 0 2px;}',
    '.mlq-stage[data-mode="cookie"] .mlq-cookie-zone{display:flex;}',
    '.mlq-stage[data-mode="cookie"] .mlq-card-zone{display:none;}',
    '.mlq-card-zone{display:none;flex-direction:column;align-items:center;justify-content:center;width:100%;position:relative;z-index:4;}',
    '.mlq-stage[data-mode="card"] .mlq-card-zone{display:flex;}',
    '.mlq-halo{position:absolute;left:50%;top:44%;width:280px;height:280px;margin:-140px 0 0 -140px;border-radius:50%;pointer-events:none;background:radial-gradient(circle,rgba(245,196,81,.34) 0%,rgba(245,196,81,.12) 38%,rgba(245,196,81,0) 68%);animation:mlqHalo 2.4s ease-in-out infinite;}',
    '@keyframes mlqHalo{0%,100%{opacity:.72;transform:scale(.94);}50%{opacity:1;transform:scale(1.08);}}',
    '.mlq-float{animation:mlqFloat 3.1s ease-in-out infinite;will-change:transform;}',
    '@keyframes mlqFloat{0%,100%{transform:translateY(0);}50%{transform:translateY(-8px);}}',
    '.mlq-cookie{position:relative;display:block;width:174px;height:209px;background:none!important;border:0!important;padding:0!important;cursor:pointer;filter:drop-shadow(0 16px 22px rgba(0,0,0,.55)) drop-shadow(0 0 20px rgba(245,196,81,.3));transform-origin:50% 62%;}',
    '.mlq-cookie:active{transform:scale(.965);}',
    '.mlq-half{position:absolute;inset:0;display:block;pointer-events:none;will-change:transform,opacity;}',
    '.mlq-half svg{display:block;width:100%;height:100%;}',
    '.mlq-top{clip-path:polygon(0 0,100% 0,100% 60%,85.5% 60.8%,81% 59.6%,70% 63.3%,59% 59.6%,47.5% 63.3%,36% 59.6%,25% 63.3%,14.5% 59.6%,0 62.5%);}',
    '.mlq-bot{clip-path:polygon(0 62.5%,14.5% 59.6%,25% 63.3%,36% 59.6%,47.5% 63.3%,59% 59.6%,70% 63.3%,81% 59.6%,85.5% 60.8%,100% 60%,100% 100%,0 100%);}',
    '.mlq-cookie.mlq-shake{animation:mlqShake .44s cubic-bezier(.36,.07,.19,.97) both;}',
    '@keyframes mlqShake{0%{transform:rotate(0) scale(1);}14%{transform:rotate(-9deg) scale(1.03);}30%{transform:rotate(8deg) scale(1.05);}46%{transform:rotate(-7deg) scale(1.05);}62%{transform:rotate(6deg) scale(1.06);}78%{transform:rotate(-4deg) scale(1.07);}100%{transform:rotate(0) scale(1.1);}}',
    '.mlq-cookie.mlq-open{filter:none;}',
    '.mlq-cookie.mlq-open .mlq-top{animation:mlqTop .56s cubic-bezier(.2,.8,.3,1) forwards;}',
    '.mlq-cookie.mlq-open .mlq-bot{animation:mlqBot .56s cubic-bezier(.2,.8,.3,1) forwards;}',
    '.mlq-cookie.mlq-open .mlq-halo,.mlq-cookie.mlq-open + .mlq-halo{opacity:0;}',
    '@keyframes mlqTop{0%{transform:none;opacity:1;}32%{transform:translateY(-12px) rotate(-5deg);opacity:1;}100%{transform:translate(-40px,-86px) rotate(-34deg);opacity:0;}}',
    '@keyframes mlqBot{0%{transform:none;opacity:1;}32%{transform:translateY(5px) rotate(2deg);opacity:1;}100%{transform:translate(30px,58px) rotate(20deg);opacity:0;}}',
    '.mlq-tap{margin-top:2px;display:inline-flex;align-items:center;gap:5px;height:32px;padding:0 14px;border-radius:999px;background:rgba(245,196,81,.12);border:1px solid rgba(245,196,81,.46);color:#ffe7b0;font-size:12.5px;font-weight:850;letter-spacing:-.2px;animation:mlqTap 1.5s ease-in-out infinite;box-shadow:0 8px 20px rgba(0,0,0,.25);}',
    '@keyframes mlqTap{0%,100%{transform:translateY(0);}50%{transform:translateY(-3px);}}',
    '.mlq-cs{margin-top:8px;font-size:11.5px;font-weight:650;color:#8e9bb0;text-align:center;letter-spacing:-.2px;}',

    /* 결과 카드 — 포켓몬 TCG 트레이딩 카드 v2 */
    '.mlq-stage-cap{min-height:16px;margin:0 0 7px;font-size:12px;font-weight:800;letter-spacing:-.2px;color:#f0c35a;text-align:center;}',
    '.mlq-stage-cap.extra{color:#9aa7bd;}',
    '.mlq-card{position:relative;width:100%;max-width:420px;margin:0 auto;padding:0;border:0!important;border-radius:0;background:none!important;box-shadow:none!important;overflow:visible;text-align:left;perspective:900px;}',
    '.mlq-card.mlq-pop{animation:mlqPop .52s cubic-bezier(.2,1.25,.3,1) both;}',
    '@keyframes mlqPop{0%{opacity:0;transform:translateY(18px) scale(.62) rotate(-2.4deg);}55%{opacity:1;transform:translateY(-3px) scale(1.035) rotate(.6deg);}100%{opacity:1;transform:none;}}',
    '.mlq-tcg{position:relative;border-radius:20px;padding:9px;overflow:hidden;isolation:isolate;transform-style:preserve-3d;transition:transform .16s ease-out;will-change:transform;}',
    '.mlq-tcg.mlq-tilting{transition:transform .05s linear;}',
    '.mlq-tcg.mlq-g-ssr{background:linear-gradient(135deg,#fff8d8 0%,#f9d572 10%,#c08220 24%,#ffe8a2 40%,#e7b03c 56%,#9a6214 72%,#ffe7a4 86%,#c48524 100%);box-shadow:0 0 0 1px rgba(52,30,0,.85),0 18px 42px rgba(0,0,0,.55),0 0 36px rgba(245,196,81,.30),inset 0 1px 0 rgba(255,255,255,.85),inset 0 -2px 3px rgba(90,50,0,.55);}',
    '.mlq-tcg.mlq-g-sr{background:linear-gradient(135deg,#f7f4ff 0%,#cfc8f2 12%,#8a7bd0 28%,#efeaff 44%,#aa9ae4 60%,#6554b6 76%,#ded7fb 90%,#9c8bdb 100%);box-shadow:0 0 0 1px rgba(24,18,60,.85),0 18px 42px rgba(0,0,0,.55),0 0 28px rgba(150,130,255,.26),inset 0 1px 0 rgba(255,255,255,.8),inset 0 -2px 3px rgba(40,25,95,.5);}',
    '.mlq-tcg.mlq-g-r{background:linear-gradient(135deg,#34486e 0%,#1e2d4b 22%,#0f1a30 46%,#2a3b5d 68%,#0c1526 88%,#22314f 100%);box-shadow:0 0 0 1px rgba(0,0,0,.9),0 18px 40px rgba(0,0,0,.55),inset 0 1px 0 rgba(160,190,235,.28),inset 0 -2px 3px rgba(0,0,0,.6);}',
    '.mlq-tcg-in{position:relative;z-index:1;border-radius:12px;padding:8px 9px 6px;overflow:hidden;border:1px solid rgba(0,0,0,.6);background:linear-gradient(180deg,#131b36 0%,#0d1428 55%,#080d1b 100%);box-shadow:inset 0 1px 0 rgba(255,255,255,.10);}',
    '.mlq-tcg.mlq-g-ssr .mlq-tcg-in{background:radial-gradient(120% 50% at 50% 0%,rgba(245,196,81,.22) 0%,rgba(245,196,81,0) 55%),linear-gradient(180deg,#1b1b48 0%,#131636 46%,#0a0f22 100%);box-shadow:inset 0 0 0 1.5px rgba(255,231,176,.42),inset 0 1px 0 rgba(255,255,255,.16);}',
    '.mlq-tcg.mlq-g-sr .mlq-tcg-in{background:radial-gradient(120% 50% at 50% 0%,rgba(165,150,255,.20) 0%,rgba(165,150,255,0) 55%),linear-gradient(180deg,#191b45 0%,#111534 48%,#090d1f 100%);box-shadow:inset 0 0 0 1.5px rgba(200,192,255,.36),inset 0 1px 0 rgba(255,255,255,.14);}',
    '.mlq-tcg.mlq-g-r .mlq-tcg-in{background:radial-gradient(120% 50% at 50% 0%,rgba(201,151,90,.14) 0%,rgba(201,151,90,0) 55%),linear-gradient(180deg,#121b30 0%,#0d1526 52%,#080e1a 100%);box-shadow:inset 0 0 0 1.5px rgba(201,151,90,.45),inset 0 1px 0 rgba(255,255,255,.08);}',
    '.mlq-holo{position:absolute;inset:0;z-index:6;border-radius:20px;pointer-events:none;opacity:0;mix-blend-mode:screen;background-repeat:no-repeat;background-size:100% 100%,260% 260%;background-position:var(--mlq-mx,50%) var(--mlq-my,30%),var(--mlq-mx,50%) var(--mlq-my,30%);}',
    '.mlq-g-ssr .mlq-holo{opacity:.52;background-image:radial-gradient(circle at var(--mlq-mx,50%) var(--mlq-my,30%),rgba(255,255,255,.32) 0%,rgba(255,255,255,0) 38%),linear-gradient(112deg,rgba(255,255,255,0) 6%,rgba(255,110,180,.34) 16%,rgba(255,214,110,.30) 26%,rgba(110,240,200,.26) 36%,rgba(110,170,255,.32) 46%,rgba(200,140,255,.30) 56%,rgba(255,255,255,0) 68%);}',
    '.mlq-g-sr .mlq-holo{opacity:.30;background-image:radial-gradient(circle at var(--mlq-mx,50%) var(--mlq-my,30%),rgba(255,255,255,.26) 0%,rgba(255,255,255,0) 40%),linear-gradient(112deg,rgba(255,255,255,0) 8%,rgba(214,206,255,.30) 22%,rgba(150,190,255,.22) 40%,rgba(255,255,255,0) 60%);}',
    '.mlq-g-r .mlq-holo{display:none;}',
    '.mlq-card.mlq-pop .mlq-tcg::before{content:"";position:absolute;inset:0;z-index:8;pointer-events:none;background:linear-gradient(105deg,transparent 36%,rgba(255,255,255,.42) 47%,rgba(255,255,255,.12) 54%,transparent 64%) no-repeat;background-size:260% 100%;background-position:140% 0;animation:mlqSweep 1.15s ease-out .18s 1 both;}',
    '@keyframes mlqSweep{0%{background-position:140% 0;}100%{background-position:-40% 0;}}',
    '.mlq-tcg-hd{display:flex;align-items:center;gap:7px;position:relative;z-index:2;padding:1px 0 6px;}',
    '.mlq-tcg-badge{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;height:28px;padding:0 9px;border-radius:8px;font-size:12.5px;font-weight:900;letter-spacing:.4px;line-height:1;white-space:nowrap;}',
    '.mlq-tcg-badge.mlq-g-ssr{color:#2a1a04;background:linear-gradient(135deg,#fff6cf,#f5c451 55%,#d99a2b);box-shadow:0 0 12px rgba(245,196,81,.45),inset 0 1px 0 rgba(255,255,255,.8),inset 0 -1px 0 rgba(120,70,0,.35);text-shadow:0 1px 0 rgba(255,255,255,.45);}',
    '.mlq-tcg-badge.mlq-g-sr{color:#17123a;background:linear-gradient(135deg,#f1edff,#b7a8f0 55%,#8b7bd8);box-shadow:0 0 10px rgba(150,130,255,.35),inset 0 1px 0 rgba(255,255,255,.75),inset 0 -1px 0 rgba(50,35,120,.35);text-shadow:0 1px 0 rgba(255,255,255,.4);}',
    '.mlq-tcg-badge.mlq-g-r{color:#1a1207;background:linear-gradient(135deg,#e8d5b4,#c39a62 58%,#86602f);box-shadow:inset 0 1px 0 rgba(255,255,255,.5),inset 0 -1px 0 rgba(40,25,5,.4);}',
    '.mlq-tcg-name{flex:1 1 auto;min-width:0;text-align:left;}',
    '.mlq-tcg-name b{display:block;font-size:14.5px;font-weight:900;line-height:1.15;letter-spacing:-.3px;color:#fbf5e6;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlq-tcg-name span{display:block;margin-top:1px;font-size:9.5px;font-weight:650;line-height:1.25;letter-spacing:-.2px;color:#9aa7bd;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}',
    '.mlq-tcg-right{flex:0 0 auto;text-align:right;}',
    '.mlq-tcg-no{display:block;font-size:10.5px;font-weight:800;line-height:1.2;letter-spacing:.1px;font-variant-numeric:tabular-nums;color:#ffe7b0;white-space:nowrap;}',
    '.mlq-tcg-stars{display:block;margin-top:1px;font-size:10px;font-weight:900;line-height:1.15;letter-spacing:1.2px;color:#f7c955;text-shadow:0 0 8px rgba(245,196,81,.55);white-space:nowrap;}',
    '.mlq-g-sr .mlq-tcg-no{color:#e2ddff;}.mlq-g-sr .mlq-tcg-stars{color:#c7baff;text-shadow:0 0 8px rgba(165,150,255,.5);}',
    '.mlq-g-r .mlq-tcg-no{color:#d3dcea;}.mlq-g-r .mlq-tcg-stars{color:#d0a36a;text-shadow:none;}',
    '.mlq-tcg-sep{height:1px;margin:0 0 7px;background:linear-gradient(90deg,rgba(255,231,176,0),rgba(255,231,176,.45) 18%,rgba(255,231,176,.45) 82%,rgba(255,231,176,0));}',
    '.mlq-g-sr .mlq-tcg-sep{background:linear-gradient(90deg,rgba(210,200,255,0),rgba(200,190,255,.42) 18%,rgba(200,190,255,.42) 82%,rgba(210,200,255,0));}',
    '.mlq-g-r .mlq-tcg-sep{background:linear-gradient(90deg,rgba(201,151,90,0),rgba(201,151,90,.4) 18%,rgba(201,151,90,.4) 82%,rgba(201,151,90,0));}',
    '.mlq-tcg-art{position:relative;border-radius:11px;padding:3px;background:linear-gradient(135deg,#fff6cf,#f6cf68 20%,#a26c18 46%,#ffeaae 60%,#dc9f30 80%,#8a5510 100%);box-shadow:0 4px 12px rgba(0,0,0,.45);}',
    '.mlq-g-sr .mlq-tcg-art{background:linear-gradient(135deg,#f5f2ff,#c7bcf0 20%,#7462c4 46%,#efeaff 60%,#a190e0 80%,#5b49a8 100%);}',
    '.mlq-g-r .mlq-tcg-art{background:linear-gradient(135deg,#7d8aa6,#34486c 20%,#101b32 46%,#6e5838 62%,#9b7642 82%,#1a2742 100%);}',
    '.mlq-tcg-art canvas{display:block;width:100%;height:auto;border-radius:8px;}',
    '.mlq-tcg-art::after{content:"";position:absolute;inset:3px;border-radius:8px;pointer-events:none;box-shadow:inset 0 0 0 1px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,255,255,.25);}',
    '.mlq-tcg-quote{position:relative;z-index:2;padding:9px 2px 5px;text-align:center;overflow:hidden;}',
    '.mlq-quote{display:block;margin:0!important;padding:0;font-weight:900;line-height:1.28;letter-spacing:-.045em;color:#fffaf0;text-shadow:0 1px 0 rgba(0,0,0,.4);word-break:keep-all;}',
    '.mlq-quote .mlq-ql{display:block;white-space:nowrap;}',
    '.mlq-g-ssr .mlq-quote{color:#fffaf0;text-shadow:0 0 18px rgba(245,196,81,.20),0 1px 0 rgba(0,0,0,.45);}',
    '.mlq-orig{margin:4px 0 0!important;font-style:italic;font-weight:500;font-size:10px;line-height:1.35;color:#8c99b0;letter-spacing:0;text-align:center;}',
    '.mlq-orig .mlq-ql{display:block;white-space:nowrap;}',
    '.mlq-tcg-skill{position:relative;z-index:2;margin-top:5px;padding:8px 11px 9px 15px;border-radius:11px;text-align:left;background:linear-gradient(180deg,rgba(245,196,81,.10),rgba(245,196,81,.045));border:1px solid rgba(245,196,81,.30);}',
    '.mlq-g-sr .mlq-tcg-skill{background:linear-gradient(180deg,rgba(165,150,255,.11),rgba(165,150,255,.045));border-color:rgba(165,170,255,.32);}',
    '.mlq-g-r .mlq-tcg-skill{background:linear-gradient(180deg,rgba(201,151,90,.10),rgba(201,151,90,.04));border-color:rgba(201,151,90,.34);}',
    '.mlq-tcg-skill::before{content:"";position:absolute;left:6px;top:9px;bottom:9px;width:3px;border-radius:2px;background:linear-gradient(180deg,#fff3cf,#f5c451 50%,#d99a2b);}',
    '.mlq-g-sr .mlq-tcg-skill::before{background:linear-gradient(180deg,#f1edff,#b7a8f0 50%,#8b7bd8);}',
    '.mlq-g-r .mlq-tcg-skill::before{background:linear-gradient(180deg,#eed9bb,#c39a62 50%,#86602f);}',
    '.mlq-tcg-skill-h{font-size:10px;font-weight:900;letter-spacing:-.1px;color:#f0c35a;line-height:1.2;}',
    '.mlq-g-sr .mlq-tcg-skill-h{color:#c9bcff;}',
    '.mlq-g-r .mlq-tcg-skill-h{color:#d2a56c;}',
    '.mlq-tcg-skill-t{margin:3px 0 0!important;font-size:12px;font-weight:700;line-height:1.45;letter-spacing:-.3px;color:#f4ecd8;word-break:keep-all;overflow-wrap:anywhere;text-align:left;}',
    '.mlq-tcg-meta{position:relative;z-index:2;display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:7px;padding:0;min-width:0;}',
    '.mlq-tcg-tags{flex:1 1 auto;min-width:0;font-size:10.5px;font-weight:750;letter-spacing:-.2px;color:#d6c290;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:left;}',
    '.mlq-g-sr .mlq-tcg-tags{color:#cfc6f5;}.mlq-g-r .mlq-tcg-tags{color:#b8c6dd;}',
    '.mlq-tcg-tag-ic{display:inline-block;width:12px;height:12px;margin-right:3px;vertical-align:-1.5px;color:inherit;overflow:visible;}',
    '.mlq-tcg-type{flex:0 0 auto;font-size:10.5px;font-weight:750;color:#8e9bb0;white-space:nowrap;}',
    '.mlq-tcg-type b{font-weight:850;color:#ffe7b0;}',
    '.mlq-g-sr .mlq-tcg-type b{color:#e2ddff;}',
    '.mlq-g-r .mlq-tcg-type b{color:#d2a56c;}',
    '.mlq-tcg-ft{position:relative;z-index:2;display:flex;align-items:center;justify-content:space-between;gap:8px;margin-top:7px;padding:6px 0 1px;border-top:1px solid rgba(255,231,176,.24);font-size:9.5px;font-weight:650;letter-spacing:-.1px;color:#8e9bb0;font-variant-numeric:tabular-nums;}',
    '.mlq-g-sr .mlq-tcg-ft{border-top-color:rgba(200,190,255,.26);}',
    '.mlq-g-r .mlq-tcg-ft{border-top-color:rgba(201,151,90,.3);}',
    '.mlq-tcg-site{font-size:11px;font-weight:900;letter-spacing:-.2px;color:#f5c451;text-shadow:0 0 10px rgba(245,196,81,.28);}',
    '.mlq-g-sr .mlq-tcg-site{color:#d8cfff;text-shadow:0 0 10px rgba(165,150,255,.25);}',
    '.mlq-g-r .mlq-tcg-site{color:#d2a56c;text-shadow:none;}',
    '.mlq-fav-no{margin-left:auto;font-size:10px;font-weight:800;color:#8e9bb0;letter-spacing:.1px;font-variant-numeric:tabular-nums;}',
    '.mlq-backdaily{margin-top:10px;height:30px;padding:0 12px;border-radius:999px;font-size:11.5px;font-weight:800;color:#b9c4d8!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.1)!important;display:inline-flex;align-items:center;gap:4px;}',

    /* 하단 액션 */
    '.mlq-foot{flex:0 0 auto;padding:9px 14px calc(11px + env(safe-area-inset-bottom,0px));border-top:1px solid rgba(255,255,255,.075);background:linear-gradient(180deg,rgba(10,16,31,.55),rgba(8,13,25,.97));}',
    '.mlq-foot.mlq-fav-mode{padding-top:0;border-top:0;background:transparent;}',
    '.mlq-acts{display:flex;flex-direction:column;gap:8px;}',
    '.mlq-act-row{display:flex;gap:7px;align-items:stretch;}',
    '.mlq-btn{height:46px;padding:0 13px;border-radius:13px;display:inline-flex;align-items:center;justify-content:center;gap:5px;font-size:13.5px;font-weight:850;letter-spacing:-.3px;white-space:nowrap;transition:transform .1s ease,opacity .15s;flex:0 0 auto;}',
    '.mlq-btn:active{transform:scale(.975);}',
    '.mlq-btn.ghost{color:#dbe3f2!important;background:rgba(255,255,255,.055)!important;border:1px solid rgba(255,255,255,.11)!important;}',
    '.mlq-btn.ghost.mlq-on{color:#1a1206!important;background:linear-gradient(135deg,#fff0c6,#f5c451)!important;border-color:rgba(255,231,176,.7)!important;}',
    '.mlq-btn.primary{flex:1 1 auto;color:#1a1206!important;background:linear-gradient(135deg,#ffe7b0,#f5c451 55%,#e0a62e)!important;border:1px solid rgba(255,231,176,.72)!important;box-shadow:0 8px 22px rgba(245,196,81,.28);}',
    '.mlq-btn.block{width:100%;height:50px;font-size:14.5px;}',
    '.mlq-btn[disabled]{opacity:.55;pointer-events:none;}',
    '.mlq-note{margin-top:8px;font-size:10px;font-weight:650;line-height:1.45;color:#7d8aa0;text-align:center;letter-spacing:-.1px;word-break:keep-all;}',

    /* 보관함 */
    '.mlq-view[data-mlq-view="fav"]{flex:1 1 auto;padding-bottom:6px;}',
    '.mlq-fav{display:flex;flex-direction:column;gap:9px;}',
    '.mlq-fav-item{border-radius:16px;padding:12px 13px 11px;background:linear-gradient(170deg,rgba(255,255,255,.065),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.1);}',
    '.mlq-fav-item.mlq-g-ssr{border-color:rgba(245,196,81,.48);background:linear-gradient(170deg,rgba(245,196,81,.15),rgba(15,23,44,.72) 48%,rgba(10,16,30,.8));}',
    '.mlq-fav-item.mlq-g-sr{border-color:rgba(165,180,252,.42);}',
    '.mlq-fav-top{display:flex;align-items:center;gap:5px;margin-bottom:7px;}',
    '.mlq-fav-top .mlq-grade{height:23px;font-size:10.5px;padding:0 9px;}',
    '.mlq-fav-top .mlq-kind{height:23px;font-size:10.5px;padding:0 8px;}',
    '.mlq-fav-q{font-size:14.5px;font-weight:800;line-height:1.45;letter-spacing:-.45px;color:#fbf5e6;word-break:keep-all;overflow-wrap:anywhere;text-align:left;}',
    '.mlq-fav-a{margin-top:5px!important;font-size:12px;font-weight:800;color:#ffe7b0;text-align:left;}',
    '.mlq-fav-tip{margin-top:6px!important;font-size:11.5px;font-weight:650;line-height:1.5;color:#b7c2d6;text-align:left;word-break:keep-all;}',
    '.mlq-fav-acts{display:flex;gap:6px;margin-top:9px;}',
    '.mlq-fav-acts button{flex:1 1 0;height:34px;border-radius:10px;font-size:11.5px;font-weight:800;color:#dbe3f2!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.1)!important;display:inline-flex;align-items:center;justify-content:center;gap:4px;}',
    '.mlq-fav-acts button:active{transform:scale(.97);}',
    '.mlq-fav-empty{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;min-height:320px;padding:24px 16px;color:#9aa7bd;}',
    '.mlq-fav-empty-ic{width:64px;height:64px;border-radius:20px;display:grid;place-items:center;font-size:30px;background:rgba(245,196,81,.1);border:1px solid rgba(245,196,81,.35);margin-bottom:12px;}',
    '.mlq-fav-empty b{font-size:14.5px;font-weight:850;color:#f4ecd8;letter-spacing:-.3px;}',
    '.mlq-fav-empty p{margin-top:6px;font-size:12px;font-weight:650;line-height:1.6;color:#9aa7bd;}',

    /* 공유 오버레이 */
    '.mlq-share{position:absolute;inset:0;z-index:30;display:flex;flex-direction:column;background:linear-gradient(180deg,rgba(8,13,26,.97),rgba(6,10,20,.99));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);padding:12px 14px calc(14px + env(safe-area-inset-bottom,0px));overflow:hidden;}',
    '.mlq-share[hidden]{display:none!important;}',
    '.mlq-share-hd{display:flex;align-items:center;gap:8px;flex:0 0 auto;padding:2px 2px 10px;}',
    '.mlq-share-hd b{flex:1 1 auto;font-size:15px;font-weight:850;color:#fff3d6;letter-spacing:-.4px;}',
    '.mlq-share-prev{flex:1 1 auto;min-height:0;display:flex;align-items:center;justify-content:center;overflow:hidden;padding:2px 0;}',
    '.mlq-share-prev img{max-width:100%;max-height:100%;width:auto;height:auto;border-radius:14px;box-shadow:0 18px 44px rgba(0,0,0,.55),0 0 0 1px rgba(245,196,81,.3);object-fit:contain;display:block;}',
    '.mlq-share-meta{margin-top:8px!important;text-align:center;font-size:10.5px;font-weight:700;color:#8e9bb0;letter-spacing:-.1px;flex:0 0 auto;}',
    '.mlq-share-acts{display:flex;flex-direction:column;gap:7px;margin-top:9px;flex:0 0 auto;}',
    '.mlq-share-row{display:flex;gap:7px;}',
    '.mlq-share-row .mlq-btn{flex:1 1 0;height:42px;font-size:12.5px;}',
    '.mlq-share-hint{margin-top:7px!important;text-align:center;font-size:10.5px;font-weight:650;color:#7d8aa0;line-height:1.45;flex:0 0 auto;}',
    '.mlq-share-spin{width:34px;height:34px;border-radius:50%;border:3px solid rgba(245,196,81,.25);border-top-color:#f5c451;animation:mlqSpin .8s linear infinite;}',
    '@keyframes mlqSpin{to{transform:rotate(360deg);}}',

    /* 토스트 */
    '.mlq-toast{position:absolute;left:50%;bottom:96px;z-index:40;transform:translate(-50%,10px);max-width:86%;padding:9px 14px;border-radius:12px;background:rgba(238,242,249,.95);color:#0b1120;font-size:12px;font-weight:750;letter-spacing:-.2px;text-align:center;opacity:0;pointer-events:none;transition:opacity .18s,transform .18s;box-shadow:0 10px 28px rgba(0,0,0,.45);}',
    '.mlq-toast.on{opacity:1;transform:translate(-50%,0);}',

    /* 모션 최소화 */
    '@media (prefers-reduced-motion: reduce){',
    '  .mlq,.mlq *{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;}',
    '  .mlq-float,.mlq-halo,.mlq-tap{animation:none!important;}',
    '}',
    '@media (max-width:359px){',
    '  .mlq-hd-t h2{font-size:15.5px;}',
    '  .mlq-tab{padding:0 9px;font-size:11.5px;}',
    '  .mlq-btn{padding:0 9px;font-size:12.5px;}',
    '}'
  ].join('\n');



  var cssInjected = false;
  function injectCSS() {
    if (cssInjected) return;
    cssInjected = true;
    try {
      if (document.getElementById('mlq-style')) return;
      var s = document.createElement('style');
      s.id = 'mlq-style';
      s.textContent = CSS;
      (document.head || document.documentElement).appendChild(s);
    } catch (_) {}
  }

  /* ══════════════════════════════════════════════════════════════════════
     2) 명언 60선 — 전설 거장 30 (legend) + 찐 개미 K-주식 30 (ant)
        grade: SSR(황금) · SR(희귀) · R(일반)
     ══════════════════════════════════════════════════════════════════════ */
  var QUOTES = [
    /* ── 전설 거장 30 ─────────────────────────────────────────────── */
    { id: "l01", kind: "legend", grade: "SSR", text: "남들이 탐욕스러울 때 두려워하고, 남들이 두려워할 때 탐욕스러워져라.", orig: "Be fearful when others are greedy, and greedy when others are fearful.", author: "워런 버핏", role: "버크셔 해서웨이 회장 · 1986 주주서한", tags: ["역발상", "심리"], tip: "모두가 흥분할 때가 내가 가장 조심해야 할 순간이에요. 지금 내 마음이 어느 쪽인지 한 번만 확인해 보세요." },
    { id: "l02", kind: "legend", grade: "SSR", text: "가격은 지불하는 것이고, 가치는 얻는 것이다.", orig: "Price is what you pay. Value is what you get.", author: "워런 버핏", role: "버크셔 해서웨이 회장 · 2008 주주서한", tags: ["가치투자", "가격"], tip: "화면의 숫자(가격) 말고, 그 회사가 실제로 버는 돈(가치)을 같이 놓고 보세요." },
    { id: "l03", kind: "legend", grade: "SR", text: "물이 빠져야 누가 알몸으로 수영했는지 알 수 있다.", orig: "Only when the tide goes out do you discover who's been swimming naked.", author: "워런 버핏", role: "버크셔 해서웨이 회장 · 2001 주주서한", tags: ["위험", "하락장"], tip: "오를 때는 다들 멋져 보여요. 내려갈 때 내 계좌가 버틸 수 있는지 미리 점검해 두세요." },
    { id: "l04", kind: "legend", grade: "SR", text: "훌륭한 회사를 공정한 가격에 사는 게, 평범한 회사를 훌륭한 가격에 사는 것보다 훨씬 낫다.", orig: "It's far better to buy a wonderful company at a fair price than a fair company at a wonderful price.", author: "워런 버핏", role: "버크셔 해서웨이 회장 · 1989 주주서한", tags: ["퀄리티", "가격"], tip: "싸 보이는 이유부터 찾아보세요. 진짜 싼 건지, 그냥 문제 있는 건지." },
    { id: "l05", kind: "legend", grade: "R", text: "위험은 내가 무엇을 하는지 모르는 데서 온다.", orig: "Risk comes from not knowing what you're doing.", author: "워런 버핏", role: "버크셔 해서웨이 회장", tags: ["위험", "공부"], tip: "이름만 알고 산 종목이라면 그게 바로 리스크예요. 오늘 5분만 회사 설명을 찾아 읽어 보세요." },
    { id: "l06", kind: "legend", grade: "R", text: "우리가 가장 좋아하는 보유 기간은 영원이다.", orig: "Our favorite holding period is forever.", author: "워런 버핏", role: "버크셔 해서웨이 회장 · 1988 주주서한", tags: ["장투", "보유"], tip: "살 때 '언제 팔지'를 못 정했다면, 아직 살 준비가 안 된 거예요." },
    { id: "l07", kind: "legend", grade: "SSR", text: "큰돈은 사고파는 데서 나오지 않는다. 기다림에서 나온다.", orig: "The big money is not in the buying and selling, but in the waiting.", author: "찰리 멍거", role: "버크셔 해서웨이 부회장", tags: ["기다림", "장투"], tip: "수익은 내가 아는 만큼 오래 버틸 때 나와요. 오늘 매매 버튼을 한 번 덜 눌러 보세요." },
    { id: "l08", kind: "legend", grade: "SR", text: "쉬울 리 없다. 쉬운 것 같으면 그게 더 바보 같은 거다.", orig: "It's not supposed to be easy. Anyone who finds it easy is stupid.", author: "찰리 멍거", role: "버크셔 해서웨이 부회장", tags: ["마인드", "공부"], tip: "주식이 쉽게 느껴지는 날일수록 한 번 더 의심해 보세요." },
    { id: "l09", kind: "legend", grade: "R", text: "인센티브를 보여 달라. 그러면 결과를 보여주겠다.", orig: "Show me the incentive and I will show you the outcome.", author: "찰리 멍거", role: "버크셔 해서웨이 부회장", tags: ["인센티브", "행동경제"], tip: "누가 이 매매로 돈을 버는지 보면, 그 추천의 진심이 보여요." },
    { id: "l10", kind: "legend", grade: "R", text: "간단한 아이디어를 진지하게 받아들여라.", orig: "Take a simple idea and take it seriously.", author: "찰리 멍거", role: "버크셔 해서웨이 부회장", tags: ["원칙", "단순함"], tip: "'분할매수·분산·기록' 같은 뻔한 원칙을 끝까지 지키는 게 진짜 실력이에요." },
    { id: "l11", kind: "legend", grade: "R", text: "우리 같은 사람들이 '꾸준히 멍청하지 않으려고' 노력한 것만으로 이만큼 이점을 얻었다는 게 놀랍다.", orig: "It is remarkable how much long-term advantage people like us have gotten by trying to be consistently not stupid, instead of trying to be very intelligent.", author: "찰리 멍거", role: "웨스코 주주서한 · 1989", tags: ["원칙", "실수관리"], tip: "천재적인 한 방보다, 오늘 실수 한 번을 줄이는 게 계좌를 키워요." },
    { id: "l12", kind: "legend", grade: "SR", text: "내가 가진 것을 알고, 왜 갖고 있는지도 알아라.", orig: "Know what you own, and know why you own it.", author: "피터 린치", role: "피델리티 매지컬런 매니저", tags: ["보유이유", "공부"], tip: "'왜 샀는지'를 한 줄로 적어 두세요. 그 한 줄이 흔들릴 때의 기준이 돼요." },
    { id: "l13", kind: "legend", grade: "SR", text: "크레파스로 설명할 수 없는 아이디어에는 절대 투자하지 마라.", orig: "Never invest in any idea you can't illustrate with a crayon.", author: "피터 린치", role: "피델리티 매지컬런 매니저", tags: ["쉬운설명", "원칙"], tip: "종목을 한 문장으로 설명하지 못하면, 오늘은 사지 말고 내일 다시 설명해 보세요." },
    { id: "l14", kind: "legend", grade: "SR", text: "주식으로 돈 버는 데는 누구나 머리가 있다. 그러나 배짱은 누구나 있는 게 아니다.", orig: "Everyone has the brainpower to make money in stocks. Not everyone has the stomach.", author: "피터 린치", role: "피델리티 매지컬런 매니저", tags: ["배짱", "멘탈"], tip: "머리보다 위장이 먼저예요. 흔들려도 버틸 수 있는 비중으로만 담으세요." },
    { id: "l15", kind: "legend", grade: "R", text: "조정을 미리 맞히려다 잃는 돈이, 조정에서 실제로 잃는 돈보다 훨씬 많다.", orig: "Far more money has been lost by investors preparing for corrections, or trying to anticipate corrections, than has been lost in corrections themselves.", author: "피터 린치", role: "피델리티 매지컬런 매니저", tags: ["타이밍", "조정"], tip: "떨어질 것 같아서 미리 다 파는 것도 리스크예요. 비중 조절이 먼저예요." },
    { id: "l16", kind: "legend", grade: "R", text: "주식으로 돈 버는 핵심은 겁이 나서 팔아 버리지 않는 것이다.", orig: "The key to making money in stocks is not to get scared out of them.", author: "피터 린치", role: "피델리티 매지컬런 매니저", tags: ["멘탈", "인내"], tip: "팔고 싶은 충동이 올 때, '종목이 바뀐 게 있나?'부터 확인해 보세요." },
    { id: "l17", kind: "legend", grade: "SSR", text: "단기적으로 시장은 투표기계지만, 장기적으로는 저울이다.", orig: "In the short run, the market is a voting machine but in the long run, it is a weighing machine.", author: "벤저민 그레이엄", role: "현대 가치투자의 아버지 · 증권분석(1934)", tags: ["장기", "가치"], tip: "오늘의 등락은 인기 투표예요. 내가 산 회사가 결국 무게를 증명할지 보세요." },
    { id: "l18", kind: "legend", grade: "SR", text: "투자자의 가장 큰 문제, 어쩌면 최악의 적은 자기 자신이다.", orig: "The investor's chief problem — and even his worst enemy — is likely to be himself.", author: "벤저민 그레이엄", role: "현대 가치투자의 아버지 · 현명한 투자자", tags: ["심리", "자제"], tip: "계좌를 흔드는 건 시장이 아니라 내 손가락이에요. 누르기 전에 한 번만 더 생각하세요." },
    { id: "l19", kind: "legend", grade: "R", text: "안전마진은 언제나 지불한 가격에 달려 있다.", orig: "The margin of safety is always dependent on the price paid.", author: "벤저민 그레이엄", role: "현대 가치투자의 아버지 · 현명한 투자자", tags: ["안전마진", "가격"], tip: "좋은 회사도 비싸게 사면 손실이 나요. 내 매수가에 여유가 있는지 보세요." },
    { id: "l20", kind: "legend", grade: "R", text: "자기 감정을 다스리지 못하는 사람은 투자 과정에서 이익을 내기에 맞지 않는다.", orig: "Individuals who cannot master their emotions are ill-suited to profit from the investment process.", author: "벤저민 그레이엄", role: "현대 가치투자의 아버지 · 현명한 투자자", tags: ["감정", "원칙"], tip: "화가 났을 때, 조급할 때는 화면부터 끄세요. 그게 매매 전략이에요." },
    { id: "l21", kind: "legend", grade: "SSR", text: "시장은 결코 틀리지 않는다. 틀리는 건 의견이다.", orig: "The market is never wrong, but opinions are.", author: "제시 리버모어", role: "주식 오퍼레이터 · 회상록", tags: ["시장", "겸손"], tip: "내 예측이 틀렸을 때 '시장이 이상하다'보다 '내가 틀렸다'부터 떠올려 보세요." },
    { id: "l22", kind: "legend", grade: "R", text: "월스트리트에 새로운 건 없다. 투기는 산처럼 오래됐으니까.", orig: "There is nothing new in Wall Street. There can't be because speculation is as old as the hills.", author: "제시 리버모어", role: "주식 오퍼레이터 · 회상록", tags: ["역사", "투기"], tip: "이번만 다르다고 느껴질 때일수록 역사 속 같은 장면을 찾아보세요." },
    { id: "l23", kind: "legend", grade: "R", text: "큰돈은 작은 변동이 아니라 큰 추세에서 나온다.", orig: "The big money is not in the individual fluctuations but in the main movements.", author: "제시 리버모어", role: "주식 오퍼레이터 · 회상록", tags: ["추세", "큰흐름"], tip: "1분봉보다 큰 흐름을 한 번 보세요. 지금 내 매매가 어느 쪽인지 보여요." },
    { id: "l24", kind: "legend", grade: "SR", text: "전차와 주식은 절대 쫓아가면 안 된다. 인내심을 가져라. 다음 것은 반드시 온다.", orig: "Einer Straßenbahn und einer Aktie darf man nie nachlaufen. Nur Geduld: Die nächste kommt mit Sicherheit.", author: "앙드레 코스톨라니", role: "헝가리 출신 투자자 · 주식 세미나(1986)", tags: ["추격금지", "인내"], tip: "급등한 종목을 쫓는 대신 다음 차를 기다리세요. 시장엔 전차가 자주 옵니다." },
    { id: "l25", kind: "legend", grade: "SR", text: "주식으로 돈은 머리로 버는 게 아니라 엉덩이로 버는 거다. 그냥 앉아 있어라.", orig: "Das Geld macht man an der Börse nicht mit dem Kopf, sondern mit dem Hintern.", author: "앙드레 코스톨라니", role: "헝가리 출신 투자자", tags: ["인내", "앉아있기"], tip: "사고팔고 싶은 손을 참고 앉아 있는 것도 투자 실력이에요." },
    { id: "l26", kind: "legend", grade: "R", text: "고통 + 성찰 = 발전.", orig: "Pain + Reflection = Progress.", author: "레이 달리오", role: "브리지워터 창업자 · 원칙", tags: ["복기", "성장"], tip: "손실 난 거래일수록 5분만 복기해 보세요. 그게 내일의 기준이 됩니다." },
    { id: "l27", kind: "legend", grade: "R", text: "수정구슬에 기대 사는 사람은 깨진 유리 조각을 먹게 된다.", orig: "He who lives by the crystal ball will eat shattered glass.", author: "레이 달리오", role: "브리지워터 창업자 · 원칙", tags: ["예측", "리스크"], tip: "내일을 맞히는 데 베팅하지 말고, 틀려도 버틸 크기로 나눠서 베팅하세요." },
    { id: "l28", kind: "legend", grade: "R", text: "분산투자는 투자의 성배다.", orig: "Diversification is the holy grail of investing.", author: "레이 달리오", role: "브리지워터 창업자", tags: ["분산", "리스크"], tip: "한 종목에 내일을 다 걸지 마세요. 잘 나가는 것만 모아도 분산은 아니에요." },
    { id: "l29", kind: "legend", grade: "SR", text: "강세장은 비관 속에서 태어나 회의 속에서 자라고, 낙관 속에서 성숙해 환희 속에서 죽는다.", orig: "Bull markets are born on pessimism, grow on skepticism, mature on optimism, and die on euphoria.", author: "존 템플턴", role: "템플턴 그로스 창업자", tags: ["사이클", "역발상"], tip: "다들 '이번엔 다르다'며 환호할 때가 가장 차분해져야 할 자리예요." },
    { id: "l30", kind: "legend", grade: "R", text: "맞았는지 틀렸는지가 중요한 게 아니다. 맞을 때 얼마나 버는지, 틀릴 때 얼마나 잃는지가 중요하다.", orig: "It's not whether you're right or wrong that's important, but how much money you make when you're right and how much you lose when you're wrong.", author: "조지 소로스", role: "퀀텀펀드 매니저", tags: ["손익비", "리스크"], tip: "맞을 확률보다, 맞을 때 크게 벌고 틀릴 때 작게 잃는 구조를 만드세요." },

    /* ── 찐 개미 K-주식 현실 명언 30 ─────────────────────────────── */
    { id: "k01", kind: "ant", grade: "SSR", text: "내가 사면 고점, 내가 팔면 로켓. 오늘도 시장 유동성 공급에 감사드립니다.", author: "유동성공급책임자", role: "개미놀이터 찐 개미", tags: ["고점", "손절"], tip: "오늘 살 때는 '내가 팔면 로켓'인지 먼저 물어보세요. 그럴 것 같으면 절반만." },
    { id: "k02", kind: "ant", grade: "SSR", text: "물타기 3번 했더니 이 회사가 내 가족처럼 느껴집니다. 주총 도시락 받으러 갑니다.", author: "물타기장인", role: "개미놀이터 찐 개미", tags: ["물타기", "대주주"], tip: "주주총회 초대장 받기 전에, 물탈 총 한도부터 정해 두세요." },
    { id: "k03", kind: "ant", grade: "SSR", text: "10년 장투한다고 다짐한 지 3시간 만에 호가창 47번 새로고침했습니다.", author: "장투러", role: "개미놀이터 찐 개미", tags: ["장투", "중독"], tip: "장투의 적은 하락장이 아니라 내 엄지손가락. 알림만 켜고 앱을 닫아 보세요." },
    { id: "k04", kind: "ant", grade: "SSR", text: "안 팔면 손실이 아니라고 우기는 건, 체중계 안 올라가면 살 안 찐 거랑 똑같습니다.", author: "체중계거부자", role: "개미놀이터 찐 개미", tags: ["손절", "자기기만"], tip: "'본전' 대신 '지금 현금으로 이 종목 다시 살까?'를 대입해 보세요." },
    { id: "k05", kind: "ant", grade: "SSR", text: "배당 4% 받으려고 샀다가 주가가 -40% 맞아서 앞으로 10년간 강제 출석체크 중입니다.", author: "배당주명가", role: "개미놀이터 찐 개미", tags: ["배당", "현실자각"], tip: "배당률 숫자만 보지 말고, 배당락과 고점 대비 낙폭도 꼭 같이 보세요." },
    { id: "k06", kind: "ant", grade: "SR", text: "익절은 +3%에 벌벌 떨며 칼같이, 손절은 -30%에도 미련 가득. 국밥집 사장님도 이 마진이면 문 닫습니다.", author: "마진파괴자", role: "개미놀이터 찐 개미", tags: ["익절", "손절"], tip: "익절과 손절 기준을 살 때 같은 화면에서 같이 적어 두세요." },
    { id: "k07", kind: "ant", grade: "SR", text: "남이 사서 30% 먹은 건 내 계좌에 안 찍히는데, 내가 팔고 30% 오른 건 평생 기억납니다.", author: "기억력천재", role: "개미놀이터 찐 개미", tags: ["후회", "FOMO"], tip: "판 종목은 관심종목에서 지워야 내 멘탈이 오래갑니다." },
    { id: "k08", kind: "ant", grade: "SR", text: "분할매수 3번 했는데 1차 고점, 2차 더 높은 고점, 3차 상투. 이 정도면 예술입니다.", author: "고점수집가", role: "개미놀이터 찐 개미", tags: ["분할매수", "고점"], tip: "분할매수 간격은 기분이 아니라 가격(%)으로 미리 못 박아 두세요." },
    { id: "k09", kind: "ant", grade: "SR", text: "본전만 오면 진짜 뒤도 안 돌아보고 판다. (작년 5월·8월·11월에도 같은 말 함)", author: "본전탈출기원", role: "개미놀이터 찐 개미", tags: ["본전심리", "집념"], tip: "시장은 내 평단가를 전혀 모릅니다. 내 기준은 평단가가 아니라 지금 기업 가치." },
    { id: "k10", kind: "ant", grade: "SR", text: "주식 공부해서 10만 원 벌 때, 단톡방에서 남 말 듣고 300만 원 잃었습니다. 역시 집단지성!", author: "단톡방신도", role: "개미놀이터 찐 개미", tags: ["단톡방", "뇌동매매"], tip: "누가 추천해 줬든 매수 버튼을 누른 건 결국 나. 내 근거 한 줄은 필수!" },
    { id: "k11", kind: "ant", grade: "SR", text: "빨간불이면 '워런 버핏 빙의', 파란불이면 '존버는 승리한다'. 1계좌 2인격.", author: "양면적자아", role: "개미놀이터 찐 개미", tags: ["멘탈", "심리"], tip: "빨간불일 때 세워 둔 원칙이 파란불에서도 지켜져야 진짜 실력입니다." },
    { id: "k12", kind: "ant", grade: "SR", text: "단타로 치고 빠지려다 3년째 보유 중. 인생은 계획대로 안 되는데 물린 종목은 오래갑니다.", author: "비자발적장투", role: "개미놀이터 찐 개미", tags: ["단타", "장투"], tip: "단타로 들어간 종목은 손절 타이밍 놓치면 절대 장투로 이름 바꾸지 마세요." },
    { id: "k13", kind: "ant", grade: "SR", text: "AI한테 '이 종목 오를까요?' 물어보고 좋은 말 나올 때까지 질문 표현 바꿔서 5번 더 묻는다.", author: "답정너매매", role: "개미놀이터 찐 개미", tags: ["AI", "확증편향"], tip: "확신이 필요할 땐 오를 이유 말고 '하락할 이유 3가지'를 먼저 물어보세요." },
    { id: "k14", kind: "ant", grade: "R", text: "수익 났을 땐 내가 천재 같고, 손실 났을 땐 금리·환율·트럼프·연준 탓입니다.", author: "거시경제전문가", role: "개미놀이터 찐 개미", tags: ["멘탈", "핑계"], tip: "수익 날 때 한 번 더 겸손하면 큰 하락장에서 계좌가 살아남습니다." },
    { id: "k15", kind: "ant", grade: "R", text: "은행 적금은 이자가 서운하고, 주식은 원금이 서운합니다. 둘 중 덜 서운한 걸 고르세요.", author: "월급루팡개미", role: "개미놀이터 찐 개미", tags: ["자산배분", "현실자각"], tip: "현금도 훌륭한 종목입니다. 급할 때 쓸 돈은 계좌 밖에 두세요." },
    { id: "k16", kind: "ant", grade: "R", text: "1,000원짜리 쿠폰 받으려고 앱은 세 번 여는데, 손절 버튼은 평생 못 누른다.", author: "매수버튼고장남", role: "개미놀이터 찐 개미", tags: ["손절", "심리"], tip: "쿠폰 줍는 그 정성으로 손절 기준선도 한 번만 점검해 보세요." },
    { id: "k17", kind: "ant", grade: "R", text: "평단가 낮추려고 물타기 계산기 두드리는 정성으로 공부했으면 지금 서울대 갔습니다.", author: "고점수납기", role: "개미놀이터 찐 개미", tags: ["물타기", "복기"], tip: "추가 매수 전엔 계산기 대신 '왜 더 사는지' 3줄만 먼저 적어 보세요." },
    { id: "k18", kind: "ant", grade: "R", text: "나스닥이 23시간 열리다니. 이제 잘 때도 돈 잃을 수 있는 완벽한 글로벌 시대가 왔습니다.", author: "야간좀비예정", role: "개미놀이터 찐 개미", tags: ["미장", "23시간"], tip: "장이 23시간 열려도 내 체력은 하루 16시간. 밤엔 알람만 믿고 주무세요." },
    { id: "k19", kind: "ant", grade: "R", text: "하락장 땐 종토방이 제일 재밌습니다. 다들 시인·철학자·기도쟁이가 됩니다.", author: "종토방관전러", role: "개미놀이터 찐 개미", tags: ["종토방", "멘탈"], tip: "종토방 글이 절규로 바뀔 때가 공포의 절정. 단, 무조건 바닥은 아닙니다." },
    { id: "k20", kind: "ant", grade: "R", text: "월급날엔 '투자의 귀재'로 깨어나고, 그날 저녁엔 '현금 없는 직장인'으로 잠듭니다.", author: "월급스쳐지나감", role: "개미놀이터 찐 개미", tags: ["월급", "뇌동매매"], tip: "월급 들어온 당일엔 매수 금지! 하루만 묵혀 두고 보면 안 사도 될 게 보입니다." },
    { id: "k21", kind: "ant", grade: "R", text: "기관은 실적 보고 사고, 외인은 환율 보고 사고, 나는 느낌 오면 삽니다.", author: "육감트레이더", role: "개미놀이터 찐 개미", tags: ["수급", "외인"], tip: "느낌으로 살 땐 금액도 느낌만큼 소액으로!" },
    { id: "k22", kind: "ant", grade: "R", text: "친구랑 밥값 100원 더치페이로 따지는데, 주식 계좌에선 하루에 100만 원씩 쿨하게 태웁니다.", author: "더치페이장인", role: "개미놀이터 찐 개미", tags: ["손익감각", "현실자각"], tip: "계좌 속 숫자도 내 땀 흘린 진짜 현금. 1만 원의 무게를 잊지 마세요." },
    { id: "k23", kind: "ant", grade: "R", text: "수수료 0.015%, 세금 0.18%, 내 멘탈 100%. 오늘 열심히 돌렸는데 증권사만 부자 됐습니다.", author: "수수료기부천사", role: "개미놀이터 찐 개미", tags: ["단타", "세금"], tip: "단타 수익은 세금·수수료 떼고 계산해야 진짜 내 수익입니다." },
    { id: "k24", kind: "ant", grade: "R", text: "주말만 되면 차트 보면서 '월요일에 이렇게 가겠지' 행복회로 돌리다 시초가 갭하락 맞습니다.", author: "주말행복회로", role: "개미놀이터 찐 개미", tags: ["주말", "예측"], tip: "시장은 예상대로가 아니라 대응대로 갑니다. 상승·하락 시나리오 둘 다 준비!" },
    { id: "k25", kind: "ant", grade: "R", text: "상승장엔 누구나 주식 고수, 폭락장엔 다 같이 컵라면 동창회.", author: "컵라면동창회장", role: "개미놀이터 찐 개미", tags: ["상승장", "하락장"], tip: "잘 벌릴 때 현금 비중 20%만 챙겨 둬도 하락장이 기회가 됩니다." },
    { id: "k26", kind: "ant", grade: "R", text: "급등주 타는 건 롤러코스터 맨 앞자리랑 같습니다. 재밌긴 한데 지갑이 먼저 토합니다.", author: "롤코맨앞자리", role: "개미놀이터 찐 개미", tags: ["급등", "급락"], tip: "올라가는 속도만큼 내려가는 속도도 빠릅니다. 급등 추격은 소액·칼손절!" },
    { id: "k27", kind: "ant", grade: "R", text: "오늘 계좌 파란불 보고 저녁 메뉴가 소고기에서 삼각김밥으로 자동 다운그레이드 됐습니다.", author: "치킨값날림", role: "개미놀이터 찐 개미", tags: ["손실", "현실자각"], tip: "밥은 든든히 드셔야 멘탈도 버팁니다. 오늘은 앱 닫고 맛있는 거 드세요." },
    { id: "k28", kind: "ant", grade: "R", text: "유튜버가 '이 종목 무조건 갑니다' 하면, 보통 그 영상 올라온 날이 단기 고점입니다.", author: "썸네일피해자", role: "개미놀이터 찐 개미", tags: ["유튜브", "고점"], tip: "모두가 아는 호재는 이미 가격에 반영됐을 가능성이 높습니다." },
    { id: "k29", kind: "ant", grade: "R", text: "시드 작을 땐 10% 먹어도 아쉬운데, 시드 크면 1%만 빠져도 숨이 턱 막힙니다.", author: "비중의무게", role: "개미놀이터 찐 개미", tags: ["비중", "멘탈"], tip: "수익률(%)보다 밤에 푹 잘 수 있는 금액 크기를 찾는 게 핵심입니다." },
    { id: "k30", kind: "ant", grade: "R", text: "부업으로 주식 시작했는데, 본업보다 계좌를 더 열심히 봐서 조만간 주식이 본업 될 판입니다.", author: "화장실호가창", role: "개미놀이터 찐 개미", tags: ["직장인", "중독"], tip: "직장인 최고의 무기는 시간과 월급. 화면 덜 보는 전략이 더 잘 벌립니다." }
  ];

  /* 등급 메타 (확률 가중치: SSR 4% · SR 18% · R 78%) — TCG 등급별 별 수·프레임 테마 */
  var GRADES = {
    SSR: { key: 'SSR', label: 'SSR · 황금', badge: 'SSR · 황금', icon: '👑', weight: 4, stars: 5, c1: '#fff3cf', c2: '#f5c451', c3: '#d99a2b', tx: '#241604' },
    SR:  { key: 'SR',  label: 'SR · 희귀', badge: 'SR · 희귀',  icon: '💎', weight: 18, stars: 4, c1: '#e0e7ff', c2: '#a5b4fc', c3: '#7dd3fc', tx: '#0b1030' },
    R:   { key: 'R',   label: 'R · 일반', badge: 'R · 일반',   icon: '🌱', weight: 78, stars: 3, c1: '#e2e8f0', c2: '#9fb0cc', c3: '#7c8fb0', tx: '#0b1120' }
  };
  var DAILY_WEIGHT = { SSR: 10, SR: 35, R: 55 };   /* 오늘의 명언(날짜 고정)은 조금 더 후하게 */

  var QUOTE_BY_ID = {};
  var QUOTE_NO = {};
  var BY_GRADE = { SSR: [], SR: [], R: [] };
  QUOTES.forEach(function (q, i) { QUOTE_BY_ID[q.id] = q; QUOTE_NO[q.id] = i + 1; BY_GRADE[q.grade].push(q); });
  function quoteNoLabel(q) { return 'No.' + pad3(QUOTE_NO[q.id] || 1) + ' / ' + pad3(QUOTES.length); }
  function quoteNoShort(q) { return 'No.' + pad3(QUOTE_NO[q.id] || 1); }
  function gradeClassOf(q) { return 'mlq-g-' + q.grade.toLowerCase(); }
  function kindLabelOf(q) { return q.kind === 'legend' ? '전설 거장' : '찐 개미'; }


  /* ══════════════════════════════════════════════════════════════════════
     3) 저장 (localStorage: ml_quote_daily_v1) · 난수 · 오늘의 명언 고정
     ══════════════════════════════════════════════════════════════════════ */
  function freshState() {
    return { v: 1, daily: null, draws: { total: 0, day: '', today: 0 }, pity: 0, fav: [], lastId: null, sound: true };
  }
  function loadState() {
    var st = freshState();
    try {
      var raw = localStorage.getItem(STORE_KEY);
      if (!raw) return st;
      var o = JSON.parse(raw);
      if (!o || typeof o !== 'object') return st;
      if (o.daily && o.daily.date && QUOTE_BY_ID[o.daily.id]) st.daily = { date: String(o.daily.date), id: String(o.daily.id) };
      var d = (o.draws && typeof o.draws === 'object') ? o.draws : {};
      st.draws.total = Math.max(0, Math.floor(num(d.total)));
      st.draws.day = String(d.day || '');
      st.draws.today = Math.max(0, Math.floor(num(d.today)));
      st.pity = Math.max(0, Math.min(PITY_MAX, Math.floor(num(o.pity))));
      if (Array.isArray(o.fav)) {
        var seen = {};
        o.fav.forEach(function (id) { if (QUOTE_BY_ID[id] && !seen[id]) { seen[id] = 1; st.fav.push(String(id)); } });
      }
      st.lastId = QUOTE_BY_ID[o.lastId] ? String(o.lastId) : null;
      st.sound = o.sound !== false;
      return st;
    } catch (_) { return freshState(); }
  }
  function saveState(st) { try { localStorage.setItem(STORE_KEY, JSON.stringify(st)); } catch (_) {} }

  function hashStr(s) {
    var h = 2166136261 >>> 0;
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function gradeFromRoll(r, w) {
    if (r < w.SSR) return 'SSR';
    if (r < w.SSR + w.SR) return 'SR';
    return 'R';
  }
  /* 오늘의 명언 — 날짜 문자열로 고정된 결정적 추첨 (기기와 무관하게 같은 날 같은 명언) */
  function seededDailyId(dateStr) {
    var rnd = mulberry32(hashStr('mlq-v1-' + dateStr));
    var grade = gradeFromRoll(rnd() * 100, DAILY_WEIGHT);
    var pool = BY_GRADE[grade];
    return pool[Math.floor(rnd() * pool.length) % pool.length].id;
  }
  /* 하나 더 뽑기 — 가중 랜덤(SSR 4 · SR 18 · R 78) + 10회 연속 비-SSR 이면 SSR 확정(천장) */
  function drawExtraQuote(st) {
    var pity = Math.max(0, Math.floor(num(st.pity)));
    var grade;
    if (pity >= PITY_MAX - 1) grade = 'SSR';
    else grade = gradeFromRoll(Math.random() * 100, { SSR: GRADES.SSR.weight, SR: GRADES.SR.weight, R: GRADES.R.weight });
    var pool = BY_GRADE[grade].filter(function (q) { return q.id !== st.lastId; });
    if (!pool.length) pool = BY_GRADE[grade];
    return pool[Math.floor(Math.random() * pool.length) % pool.length];
  }


  /* ══════════════════════════════════════════════════════════════════════
     4) TCG 아트 — 카테고리 엠블럼 13종 + 추상 기하 아트 (Canvas · 외부 이미지 0)
        모달 카드(.mlq-tcg-art-cv)와 공유 PNG(buildShareCard)가 같은 drawArt() 사용
     ══════════════════════════════════════════════════════════════════════ */
  var ART_W = 920, ART_H = 340;

  var EMBLEM_TAG = {
    '고점': 'rocket', '급등': 'rocket', '급락': 'rocket', '상한가': 'rocket',
    '분산': 'diamond', '퀄리티': 'diamond',
    '세력': 'bolt', '징크스': 'bolt', '뇌동매매': 'bolt', '충동': 'bolt',
    '후회': 'hourglass',
    '익절': 'target', '본전심리': 'target', '인센티브': 'target', '보유이유': 'target', '예측': 'target',
    '손익비': 'scales', '가치': 'scales', '가격': 'scales', '가치투자': 'scales',
    '손절': 'shield', '위험': 'shield', '리스크': 'shield', '안전마진': 'shield',
    '기다림': 'moon', '인내': 'moon', '장투': 'moon', '앉아있기': 'moon', '보유': 'moon',
    '원칙': 'crown',
    '물타기': 'coin', '배당': 'coin', '적립식': 'coin', '자산배분': 'coin', '세금': 'coin', '손실': 'coin', '현실자각': 'coin',
    '심리': 'flame', '멘탈': 'flame', '감정': 'flame', '자제': 'flame', '배짱': 'flame', '마인드': 'flame', '복기': 'flame', '성장': 'flame', '자기최면': 'flame', '자기기만': 'flame', '손실회피': 'flame', '집념': 'flame', '중독': 'flame',
    '시장': 'chart', '사이클': 'chart', '추세': 'chart', '큰흐름': 'chart', '수급': 'chart', '타이밍': 'chart', '단타': 'chart', '조정': 'chart', '역사': 'chart', '분할매수': 'chart', '빨간불': 'chart', '손바뀜': 'chart',
    '단순함': 'compass', '쉬운설명': 'compass', '공부': 'compass'
  };
  var EMBLEM_PRIORITY = ['rocket', 'diamond', 'bolt', 'hourglass', 'target', 'scales', 'shield', 'moon', 'coin', 'flame', 'chart', 'compass', 'crown'];
  function emblemOf(q) {
    var tags = q.tags || [];
    for (var i = 0; i < EMBLEM_PRIORITY.length; i++) {
      var e = EMBLEM_PRIORITY[i];
      for (var j = 0; j < tags.length; j++) if (EMBLEM_TAG[tags[j]] === e) return e;
    }
    return q.kind === 'legend' ? 'crown' : 'chart';
  }

  var EP = {
    SSR: { hi: '#fff7d8', mid: '#f7c955', lo: '#b8791a', edge: '#6e4408', glow: 'rgba(255,205,90,.85)', fire: ['#fff3b0', '#ffb52e', '#ff5a1f'] },
    SR:  { hi: '#f6f4ff', mid: '#c3b8ff', lo: '#7a66d0', edge: '#3d3286', glow: 'rgba(165,145,255,.8)', fire: ['#f3efff', '#b7a2ff', '#6a4fe0'] },
    R:   { hi: '#f0e8d8', mid: '#caa26c', lo: '#8a6335', edge: '#4d361b', glow: 'rgba(190,150,90,.55)', fire: ['#ffe7c0', '#d9a25e', '#8f5a24'] }
  };

  function roundRect(g, x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    g.beginPath();
    g.moveTo(x + r, y);
    g.arcTo(x + w, y, x + w, y + h, r);
    g.arcTo(x + w, y + h, x, y + h, r);
    g.arcTo(x, y + h, x, y, r);
    g.arcTo(x, y, x + w, y, r);
    g.closePath();
  }
  function sparkle(g, x, y, r, col) {
    g.fillStyle = col;
    g.beginPath();
    g.moveTo(x, y - r);
    g.quadraticCurveTo(x + r * 0.18, y - r * 0.18, x + r, y);
    g.quadraticCurveTo(x + r * 0.18, y + r * 0.18, x, y + r);
    g.quadraticCurveTo(x - r * 0.18, y + r * 0.18, x - r, y);
    g.quadraticCurveTo(x - r * 0.18, y - r * 0.18, x, y - r);
    g.fill();
  }
  function star5Path(g, cx, cy, r1, r2) {
    g.beginPath();
    for (var i = 0; i < 10; i++) {
      var rr = i % 2 === 0 ? r1 : r2;
      var a = (Math.PI / 5) * i - Math.PI / 2;
      if (i === 0) g.moveTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr);
      else g.lineTo(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr);
    }
    g.closePath();
  }

  /* ── 엠블럼 13종 (좌표 기준 ±104) ─────────────────────────────────── */
  function iconCrown(g, p) {
    var gr = g.createLinearGradient(0, -88, 0, 86);
    gr.addColorStop(0, p.hi); gr.addColorStop(.45, p.mid); gr.addColorStop(1, p.lo);
    g.fillStyle = gr;
    g.beginPath();
    g.moveTo(-88, 46); g.lineTo(-106, -44); g.lineTo(-56, -6); g.lineTo(0, -88); g.lineTo(56, -6); g.lineTo(106, -44); g.lineTo(88, 46); g.closePath();
    g.fill();
    roundRect(g, -88, 42, 176, 38, 12); g.fillStyle = gr; g.fill();
    g.strokeStyle = 'rgba(0,0,0,.30)'; g.lineWidth = 3;
    g.beginPath(); g.moveTo(-84, 44); g.lineTo(84, 44); g.stroke();
    g.fillStyle = 'rgba(255,255,255,.35)';
    roundRect(g, -82, 47, 164, 5, 3); g.fill();
    var orbs = [[0, -88, 13], [-106, -44, 10], [106, -44, 10]];
    for (var i = 0; i < orbs.length; i++) {
      g.beginPath(); g.arc(orbs[i][0], orbs[i][1], orbs[i][2], 0, Math.PI * 2);
      g.fillStyle = p.hi; g.fill();
      g.strokeStyle = 'rgba(255,255,255,.8)'; g.lineWidth = 2; g.stroke();
    }
    g.fillStyle = '#ff7aa2'; g.beginPath(); g.moveTo(0, 51); g.lineTo(12, 61); g.lineTo(0, 71); g.lineTo(-12, 61); g.closePath(); g.fill();
    g.fillStyle = '#77d9ff'; g.beginPath(); g.arc(-52, 61, 6.5, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(52, 61, 6.5, 0, Math.PI * 2); g.fill();
    g.fillStyle = 'rgba(255,255,255,.28)';
    g.beginPath(); g.moveTo(-50, 36); g.lineTo(-8, -66); g.lineTo(4, -50); g.lineTo(-34, 36); g.closePath(); g.fill();
  }
  function iconRocket(g, p) {
    g.save(); g.rotate(-0.62);
    var fg = g.createLinearGradient(0, 50, 0, 136);
    fg.addColorStop(0, p.fire[0]); fg.addColorStop(.5, p.fire[1]); fg.addColorStop(1, p.fire[2]);
    g.fillStyle = fg;
    g.beginPath(); g.moveTo(-28, 50); g.quadraticCurveTo(-30, 104, 0, 134); g.quadraticCurveTo(30, 104, 28, 50); g.closePath(); g.fill();
    g.fillStyle = p.fire[0];
    g.beginPath(); g.moveTo(-13, 50); g.quadraticCurveTo(-12, 86, 0, 106); g.quadraticCurveTo(12, 86, 13, 50); g.closePath(); g.fill();
    g.fillStyle = p.lo;
    g.beginPath(); g.moveTo(-36, 20); g.lineTo(-86, 64); g.lineTo(-40, 54); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(36, 20); g.lineTo(86, 64); g.lineTo(40, 54); g.closePath(); g.fill();
    var bg = g.createLinearGradient(-46, 0, 46, 0);
    bg.addColorStop(0, p.lo); bg.addColorStop(.42, p.hi); bg.addColorStop(.62, p.mid); bg.addColorStop(1, p.lo);
    g.fillStyle = bg;
    g.beginPath();
    g.moveTo(0, -108);
    g.bezierCurveTo(42, -56, 46, 4, 36, 56);
    g.lineTo(-36, 56);
    g.bezierCurveTo(-46, 4, -42, -56, 0, -108);
    g.closePath(); g.fill();
    g.fillStyle = p.lo;
    g.beginPath(); g.moveTo(0, -108); g.bezierCurveTo(16, -84, 22, -66, 24, -52); g.lineTo(-24, -52); g.bezierCurveTo(-22, -66, -16, -84, 0, -108); g.closePath(); g.fill();
    g.fillStyle = '#0e1c3c'; g.beginPath(); g.arc(0, -16, 24, 0, Math.PI * 2); g.fill();
    g.strokeStyle = p.hi; g.lineWidth = 6; g.beginPath(); g.arc(0, -16, 24, 0, Math.PI * 2); g.stroke();
    g.fillStyle = 'rgba(255,255,255,.75)'; g.beginPath(); g.arc(-8, -24, 7, 0, Math.PI * 2); g.fill();
    g.fillStyle = 'rgba(0,0,0,.22)'; g.fillRect(-35, 30, 70, 8);
    g.fillStyle = 'rgba(255,255,255,.35)';
    g.beginPath(); g.moveTo(-18, -70); g.bezierCurveTo(-24, -40, -26, 0, -22, 40); g.lineTo(-30, 40); g.bezierCurveTo(-34, 0, -32, -40, -24, -72); g.closePath(); g.fill();
    g.strokeStyle = 'rgba(255,255,255,.42)'; g.lineWidth = 4; g.lineCap = 'round';
    g.beginPath(); g.moveTo(-56, 78); g.lineTo(-68, 108); g.stroke();
    g.beginPath(); g.moveTo(0, 92); g.lineTo(0, 122); g.stroke();
    g.beginPath(); g.moveTo(56, 78); g.lineTo(68, 108); g.stroke();
    g.restore();
  }
  function iconShield(g, p) {
    function shape() {
      g.beginPath();
      g.moveTo(0, -94);
      g.bezierCurveTo(34, -80, 62, -74, 80, -68);
      g.bezierCurveTo(80, -10, 66, 48, 0, 92);
      g.bezierCurveTo(-66, 48, -80, -10, -80, -68);
      g.bezierCurveTo(-62, -74, -34, -80, 0, -94);
      g.closePath();
    }
    var gr = g.createLinearGradient(-80, -92, 80, 92);
    gr.addColorStop(0, p.hi); gr.addColorStop(.45, p.mid); gr.addColorStop(1, p.lo);
    g.fillStyle = gr; shape(); g.fill();
    g.save(); g.scale(.68, .68); g.translate(0, 4);
    g.fillStyle = p.edge; g.globalAlpha = .8; shape(); g.fill(); g.globalAlpha = 1;
    g.restore();
    sparkle(g, 0, 0, 34, p.hi);
    sparkle(g, 0, 0, 19, p.mid);
    g.fillStyle = 'rgba(255,255,255,.28)';
    g.beginPath(); g.moveTo(-52, -62); g.bezierCurveTo(-40, -70, -22, -76, -8, -82); g.lineTo(-14, -58); g.lineTo(-46, -40); g.closePath(); g.fill();
  }
  function iconMoon(g, p) {
    try {
      var oc = document.createElement('canvas'); oc.width = 320; oc.height = 320;
      var o = oc.getContext('2d');
      if (o) {
        o.translate(160, 160);
        var gr = o.createLinearGradient(-90, -90, 80, 90);
        gr.addColorStop(0, p.hi); gr.addColorStop(.5, p.mid); gr.addColorStop(1, p.lo);
        o.fillStyle = gr; o.beginPath(); o.arc(-10, 0, 94, 0, Math.PI * 2); o.fill();
        o.globalCompositeOperation = 'destination-out';
        o.beginPath(); o.arc(46, -14, 78, 0, Math.PI * 2); o.fill();
        o.globalCompositeOperation = 'source-over';
        o.strokeStyle = 'rgba(255,255,255,.5)'; o.lineWidth = 6; o.lineCap = 'round';
        o.beginPath(); o.arc(-10, 0, 78, Math.PI * 0.62, Math.PI * 1.12); o.stroke();
        g.drawImage(oc, -160, -160);
      }
    } catch (_) {}
    sparkle(g, 56, -50, 22, p.hi);
    sparkle(g, 82, 8, 12, p.hi);
    sparkle(g, 40, 58, 9, p.mid);
  }
  function iconFlame(g, p) {
    var fg = g.createLinearGradient(0, -96, 0, 92);
    fg.addColorStop(0, p.fire[0]); fg.addColorStop(.45, p.fire[1]); fg.addColorStop(1, p.fire[2]);
    g.fillStyle = fg;
    g.beginPath();
    g.moveTo(2, 92);
    g.bezierCurveTo(-48, 88, -78, 46, -58, 8);
    g.bezierCurveTo(-44, -18, -40, -30, -18, -48);
    g.bezierCurveTo(-14, -68, -4, -84, 16, -100);
    g.bezierCurveTo(12, -66, 46, -48, 50, -8);
    g.bezierCurveTo(54, 20, 62, 44, 40, 68);
    g.bezierCurveTo(30, 80, 18, 90, 2, 92);
    g.closePath(); g.fill();
    g.fillStyle = p.fire[0];
    g.beginPath();
    g.moveTo(0, 74);
    g.bezierCurveTo(-24, 70, -34, 44, -20, 26);
    g.bezierCurveTo(-10, 12, -6, -8, 10, -44);
    g.bezierCurveTo(12, -12, 32, 4, 28, 34);
    g.bezierCurveTo(26, 54, 16, 70, 0, 74);
    g.closePath(); g.fill();
    sparkle(g, 66, -58, 14, p.hi);
  }
  function iconChart(g, p) {
    g.strokeStyle = 'rgba(255,255,255,.20)'; g.lineWidth = 2;
    for (var gy = -64; gy <= 64; gy += 42) { g.beginPath(); g.moveTo(-104, gy); g.lineTo(104, gy); g.stroke(); }
    var cs = [[-84, 12, 40, 20], [-44, -18, 46, 20], [-4, -46, 54, 20], [38, -30, 44, 18], [80, -70, 44, 18]];
    for (var i = 0; i < cs.length; i++) {
      var c = cs[i]; var up = i >= 2;
      g.strokeStyle = up ? p.hi : p.lo; g.lineWidth = 4; g.lineCap = 'round';
      g.beginPath(); g.moveTo(c[0], c[1] - c[3]); g.lineTo(c[0], c[1] + c[2] + c[3]); g.stroke();
      var cg = g.createLinearGradient(0, c[1], 0, c[1] + c[2]);
      if (up) { cg.addColorStop(0, p.hi); cg.addColorStop(1, p.mid); } else { cg.addColorStop(0, p.mid); cg.addColorStop(1, p.edge); }
      g.fillStyle = cg;
      roundRect(g, c[0] - c[3], c[1], c[3] * 2, c[2], 5); g.fill();
    }
    g.strokeStyle = p.hi; g.lineWidth = 8; g.lineJoin = 'round'; g.lineCap = 'round';
    g.beginPath(); g.moveTo(-104, 76); g.lineTo(-60, 30); g.lineTo(-20, 44); g.lineTo(30, -8); g.lineTo(84, -66); g.stroke();
    g.fillStyle = p.hi;
    g.beginPath(); g.moveTo(104, -88); g.lineTo(62, -76); g.lineTo(92, -52); g.closePath(); g.fill();
  }
  function iconScales(g, p) {
    var mg = g.createLinearGradient(-90, -80, 90, 80);
    mg.addColorStop(0, p.hi); mg.addColorStop(.5, p.mid); mg.addColorStop(1, p.lo);
    g.strokeStyle = mg; g.fillStyle = mg; g.lineCap = 'round'; g.lineJoin = 'round';
    g.lineWidth = 11; g.beginPath(); g.moveTo(0, -68); g.lineTo(0, 66); g.stroke();
    roundRect(g, -48, 64, 96, 20, 9); g.fill();
    g.beginPath(); g.arc(0, -78, 13, 0, Math.PI * 2); g.fill();
    g.lineWidth = 10; g.beginPath(); g.moveTo(-88, -50); g.lineTo(88, -50); g.stroke();
    function pan(cx) {
      g.strokeStyle = p.mid; g.lineWidth = 4;
      g.beginPath(); g.moveTo(cx, -50); g.lineTo(cx - 40, -2); g.stroke();
      g.beginPath(); g.moveTo(cx, -50); g.lineTo(cx + 40, -2); g.stroke();
      var pg = g.createLinearGradient(cx - 44, 0, cx + 44, 40);
      pg.addColorStop(0, p.hi); pg.addColorStop(.5, p.mid); pg.addColorStop(1, p.lo);
      g.fillStyle = pg;
      g.beginPath(); g.arc(cx, -2, 44, 0, Math.PI); g.closePath(); g.fill();
      g.fillStyle = 'rgba(255,255,255,.35)';
      g.beginPath(); g.ellipse(cx - 14, 8, 12, 5, -0.2, 0, Math.PI * 2); g.fill();
    }
    pan(-88); pan(88);
    g.fillStyle = p.hi; g.beginPath(); g.moveTo(0, -62); g.lineTo(11, -50); g.lineTo(0, -38); g.lineTo(-11, -50); g.closePath(); g.fill();
  }
  function iconCoin(g, p) {
    function flat(cx, cy, rx, ry, th) {
      var sg = g.createLinearGradient(0, cy - ry, 0, cy + th + ry);
      sg.addColorStop(0, p.mid); sg.addColorStop(1, p.lo);
      g.fillStyle = sg;
      g.beginPath(); g.ellipse(cx, cy + th, rx, ry, 0, 0, Math.PI * 2); g.fill();
      g.fillRect(cx - rx, cy, rx * 2, th);
      var tg = g.createLinearGradient(cx - rx, cy - ry, cx + rx, cy + ry);
      tg.addColorStop(0, p.hi); tg.addColorStop(.6, p.mid); tg.addColorStop(1, p.lo);
      g.fillStyle = tg;
      g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); g.fill();
      g.strokeStyle = 'rgba(0,0,0,.25)'; g.lineWidth = 3;
      g.beginPath(); g.ellipse(cx, cy, rx - 9, ry - 6, 0, 0, Math.PI * 2); g.stroke();
    }
    flat(0, 46, 74, 22, 12);
    flat(0, 14, 66, 20, 11);
    var cg = g.createRadialGradient(-16, -46, 6, 0, -28, 62);
    cg.addColorStop(0, p.hi); cg.addColorStop(.55, p.mid); cg.addColorStop(1, p.lo);
    g.fillStyle = cg; g.beginPath(); g.arc(0, -30, 52, 0, Math.PI * 2); g.fill();
    g.strokeStyle = 'rgba(0,0,0,.28)'; g.lineWidth = 4; g.beginPath(); g.arc(0, -30, 42, 0, Math.PI * 2); g.stroke();
    g.fillStyle = p.edge; g.font = '900 50px ' + FONT; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('₩', 0, -27);
    g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  }
  function iconCompass(g, p) {
    g.strokeStyle = p.mid; g.lineWidth = 12; g.beginPath(); g.arc(0, 0, 88, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = p.hi; g.lineWidth = 3; g.beginPath(); g.arc(0, 0, 96, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = 4;
    for (var i = 0; i < 8; i++) {
      var a = i * Math.PI / 4;
      g.beginPath(); g.moveTo(Math.cos(a) * 68, Math.sin(a) * 68); g.lineTo(Math.cos(a) * 78, Math.sin(a) * 78); g.stroke();
    }
    g.fillStyle = p.hi; g.beginPath(); g.moveTo(0, -78); g.lineTo(20, 0); g.lineTo(-20, 0); g.closePath(); g.fill();
    g.fillStyle = p.lo; g.beginPath(); g.moveTo(0, 78); g.lineTo(20, 0); g.lineTo(-20, 0); g.closePath(); g.fill();
    g.fillStyle = p.hi; g.beginPath(); g.arc(0, 0, 11, 0, Math.PI * 2); g.fill();
    g.strokeStyle = p.edge; g.lineWidth = 3; g.stroke();
  }
  function iconDiamond(g, p) {
    var pts = [[-62, -34], [-34, -84], [34, -84], [62, -34], [0, 90]];
    var gr = g.createLinearGradient(-60, -84, 60, 90);
    gr.addColorStop(0, p.hi); gr.addColorStop(.45, p.mid); gr.addColorStop(1, p.lo);
    g.fillStyle = gr;
    g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (var i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]); g.closePath(); g.fill();
    g.strokeStyle = 'rgba(0,0,0,.28)'; g.lineWidth = 3; g.lineJoin = 'round';
    g.beginPath();
    g.moveTo(-30, -34); g.lineTo(30, -34); g.lineTo(0, 90);
    g.moveTo(-30, -34); g.lineTo(-34, -84); g.moveTo(30, -34); g.lineTo(34, -84);
    g.moveTo(-62, -34); g.lineTo(62, -34);
    g.stroke();
    g.fillStyle = 'rgba(255,255,255,.45)';
    g.beginPath(); g.moveTo(-30, -34); g.lineTo(-34, -84); g.lineTo(-4, -84); g.lineTo(-8, -34); g.closePath(); g.fill();
    g.fillStyle = 'rgba(255,255,255,.22)';
    g.beginPath(); g.moveTo(30, -34); g.lineTo(34, -84); g.lineTo(58, -34); g.closePath(); g.fill();
    sparkle(g, 74, -70, 13, p.hi);
  }
  function iconBolt(g, p) {
    var gr = g.createLinearGradient(-50, -94, 50, 94);
    gr.addColorStop(0, p.hi); gr.addColorStop(.5, p.mid); gr.addColorStop(1, p.lo);
    g.fillStyle = gr;
    g.beginPath();
    g.moveTo(22, -96); g.lineTo(-56, 8); g.lineTo(-12, 8); g.lineTo(-26, 96); g.lineTo(58, -14); g.lineTo(12, -14); g.closePath();
    g.fill();
    g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 4; g.lineJoin = 'round';
    g.beginPath(); g.moveTo(14, -76); g.lineTo(-30, -2); g.lineTo(0, -2); g.stroke();
    sparkle(g, -66, -66, 13, p.hi);
    sparkle(g, 66, 60, 10, p.hi);
  }
  function iconHourglass(g, p) {
    var mg = g.createLinearGradient(-60, -96, 60, 96);
    mg.addColorStop(0, p.hi); mg.addColorStop(.5, p.mid); mg.addColorStop(1, p.lo);
    g.fillStyle = mg;
    roundRect(g, -66, -98, 132, 20, 9); g.fill();
    roundRect(g, -66, 78, 132, 20, 9); g.fill();
    g.strokeStyle = p.mid; g.lineWidth = 6; g.lineJoin = 'round';
    g.beginPath();
    g.moveTo(-48, -78); g.lineTo(48, -78);
    g.bezierCurveTo(48, -36, 10, -18, 10, 0);
    g.bezierCurveTo(10, 18, 48, 36, 48, 78);
    g.lineTo(-48, 78);
    g.bezierCurveTo(-48, 36, -10, 18, -10, 0);
    g.bezierCurveTo(-10, -18, -48, -36, -48, -78);
    g.closePath(); g.stroke();
    g.fillStyle = p.hi;
    g.beginPath(); g.moveTo(-36, -68); g.lineTo(36, -68); g.bezierCurveTo(34, -42, 8, -28, 0, -20); g.bezierCurveTo(-8, -28, -34, -42, -36, -68); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(-36, 68); g.bezierCurveTo(-22, 42, 22, 42, 36, 68); g.closePath(); g.fill();
    g.strokeStyle = p.hi; g.lineWidth = 5; g.lineCap = 'round';
    g.beginPath(); g.moveTo(0, -18); g.lineTo(0, 42); g.stroke();
    sparkle(g, 64, -66, 12, p.hi);
  }
  function iconTarget(g, p) {
    g.strokeStyle = p.mid; g.lineWidth = 17; g.beginPath(); g.arc(0, 0, 82, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = p.lo; g.lineWidth = 15; g.beginPath(); g.arc(0, 0, 50, 0, Math.PI * 2); g.stroke();
    g.fillStyle = p.hi; g.beginPath(); g.arc(0, 0, 17, 0, Math.PI * 2); g.fill();
    g.strokeStyle = p.hi; g.lineWidth = 9; g.lineCap = 'round';
    g.beginPath(); g.moveTo(94, -94); g.lineTo(14, -14); g.stroke();
    g.fillStyle = p.hi;
    g.beginPath(); g.moveTo(-4, -4); g.lineTo(30, -10); g.lineTo(10, -30); g.closePath(); g.fill();
    g.strokeStyle = p.mid; g.lineWidth = 8;
    g.beginPath(); g.moveTo(78, -104); g.lineTo(104, -78); g.stroke();
    g.beginPath(); g.moveTo(94, -114); g.lineTo(114, -94); g.stroke();
  }
  var EMBLEM_ICONS = {
    crown: iconCrown, rocket: iconRocket, shield: iconShield, moon: iconMoon, flame: iconFlame,
    chart: iconChart, scales: iconScales, coin: iconCoin, compass: iconCompass,
    diamond: iconDiamond, bolt: iconBolt, hourglass: iconHourglass, target: iconTarget
  };
  function drawEmblem(g, name, cx, cy, scale, grade) {
    var p = EP[grade] || EP.R;
    var fn = EMBLEM_ICONS[name] || iconCrown;
    g.save();
    g.translate(cx, cy);
    g.scale(scale, scale);
    try { fn(g, p); } catch (_) {}
    g.restore();
  }

  /* ── 일러스트 창 920×340 (모달 캔버스 + 공유 PNG 동일) ─────────────── */
  function drawArt(g, q) {
    var grade = q && q.grade ? q.grade : 'R';
    var pal = EP[grade] || EP.R;
    var cx = ART_W / 2, cy = ART_H / 2, i;
    g.save();
    g.beginPath();
    roundRect(g, 0, 0, ART_W, ART_H, 24); g.clip();

    /* 배경 — 등급별 그라데이션 */
    var bg = g.createLinearGradient(0, 0, ART_W, ART_H);
    if (grade === 'SSR') { bg.addColorStop(0, '#2c1668'); bg.addColorStop(.45, '#182c6e'); bg.addColorStop(1, '#551a66'); }
    else if (grade === 'SR') { bg.addColorStop(0, '#1d2566'); bg.addColorStop(.5, '#332475'); bg.addColorStop(1, '#11173a'); }
    else { bg.addColorStop(0, '#12203a'); bg.addColorStop(.5, '#1b3050'); bg.addColorStop(1, '#0b1526'); }
    g.fillStyle = bg; g.fillRect(0, 0, ART_W, ART_H);

    /* 대각선 홀로그램 빔 (SSR 프리즘 / SR 은은한 광택) */
    if (grade !== 'R') {
      var cols = grade === 'SSR'
        ? ['rgba(255,110,180,', 'rgba(255,214,110,', 'rgba(120,240,200,', 'rgba(120,175,255,', 'rgba(200,140,255,', 'rgba(255,160,120,']
        : ['rgba(210,200,255,', 'rgba(160,200,255,', 'rgba(190,160,255,'];
      var alpha = grade === 'SSR' ? 0.13 : 0.07;
      g.save(); g.translate(cx, cy); g.rotate(-0.42);
      for (var b = 0; b < cols.length; b++) {
        var bx = -700 + b * 150;
        g.fillStyle = cols[b] + alpha + ')';
        g.fillRect(bx, -520, 66 + (b % 2) * 30, 1040);
        g.fillStyle = 'rgba(255,255,255,' + (alpha * 0.5) + ')';
        g.fillRect(bx - 10, -520, 6, 1040);
      }
      g.restore();
    }

    /* 중앙 방사형 선버스트 */
    g.save(); g.translate(cx, cy);
    var rays = 28;
    for (i = 0; i < rays; i++) {
      var a1 = (i * 2 * Math.PI) / rays, a2 = a1 + (Math.PI / rays) * 0.55;
      g.fillStyle = 'rgba(255,255,255,' + (grade === 'SSR' ? 0.06 : 0.04) + ')';
      g.beginPath(); g.moveTo(0, 0);
      g.lineTo(Math.cos(a1) * 760, Math.sin(a1) * 760);
      g.lineTo(Math.cos(a2) * 760, Math.sin(a2) * 760);
      g.closePath(); g.fill();
    }
    g.restore();

    /* 중앙 글로우 */
    var rg = g.createRadialGradient(cx, cy, 20, cx, cy, 310);
    rg.addColorStop(0, grade === 'SSR' ? 'rgba(255,214,110,.44)' : (grade === 'SR' ? 'rgba(180,165,255,.36)' : 'rgba(200,160,100,.26)'));
    rg.addColorStop(.55, 'rgba(255,255,255,.05)');
    rg.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = rg; g.fillRect(0, 0, ART_W, ART_H);

    /* 기하 링 + 회전 사각형 */
    g.save(); g.translate(cx, cy);
    g.strokeStyle = 'rgba(255,255,255,.14)'; g.lineWidth = 2;
    g.beginPath(); g.arc(0, 0, 168, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = pal.mid; g.globalAlpha = .32; g.lineWidth = 3;
    g.beginPath(); g.arc(0, 0, 198, 0, Math.PI * 2); g.stroke();
    g.globalAlpha = .20; g.setLineDash([10, 14]);
    g.beginPath(); g.arc(0, 0, 240, 0, Math.PI * 2); g.stroke();
    g.setLineDash([]);
    g.globalAlpha = .18; g.strokeStyle = pal.hi; g.lineWidth = 2.5;
    g.save(); g.rotate(Math.PI / 4); g.strokeRect(-146, -146, 292, 292); g.restore();
    g.globalAlpha = .10; g.save(); g.rotate(-Math.PI / 6); g.strokeRect(-210, -210, 420, 420); g.restore();
    g.restore();

    /* 모서리 기하 셰이드 */
    g.save();
    g.fillStyle = 'rgba(255,255,255,.055)';
    g.beginPath(); g.moveTo(0, 0); g.lineTo(250, 0); g.lineTo(0, 190); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(ART_W, ART_H); g.lineTo(ART_W - 260, ART_H); g.lineTo(ART_W, ART_H - 200); g.closePath(); g.fill();
    if (grade === 'SSR') {
      g.fillStyle = 'rgba(255,214,110,.10)';
      g.beginPath(); g.moveTo(ART_W, 0); g.lineTo(ART_W - 190, 0); g.lineTo(ART_W, 150); g.closePath(); g.fill();
      g.beginPath(); g.moveTo(0, ART_H); g.lineTo(200, ART_H); g.lineTo(0, ART_H - 160); g.closePath(); g.fill();
    }
    g.restore();

    /* 별 반짝임 (시드 고정) */
    var rnd = mulberry32(hashStr('mlq-art-' + (q && q.id ? q.id : 'x')));
    for (i = 0; i < 24; i++) {
      var sx = 28 + rnd() * (ART_W - 56), sy = 22 + rnd() * (ART_H - 44);
      var sz = 2.5 + rnd() * 6.5, al = 0.22 + rnd() * 0.5;
      sparkle(g, sx, sy, sz, 'rgba(255,255,255,' + al.toFixed(2) + ')');
    }

    /* 메달리온 원판 + 메탈 링 */
    g.save(); g.translate(cx, cy);
    var glow = g.createRadialGradient(0, 0, 40, 0, 0, 176);
    glow.addColorStop(0, pal.glow); glow.addColorStop(1, 'rgba(0,0,0,0)');
    g.save(); g.globalAlpha = grade === 'SSR' ? .62 : .42; g.fillStyle = glow; g.beginPath(); g.arc(0, 0, 176, 0, Math.PI * 2); g.fill(); g.restore();
    var dg = g.createRadialGradient(-38, -46, 8, 0, 0, 128);
    dg.addColorStop(0, 'rgba(255,255,255,.22)'); dg.addColorStop(.36, 'rgba(18,22,58,.97)'); dg.addColorStop(1, 'rgba(6,9,26,.99)');
    g.fillStyle = dg; g.beginPath(); g.arc(0, 0, 116, 0, Math.PI * 2); g.fill();
    var mg = g.createLinearGradient(-116, -116, 116, 116);
    mg.addColorStop(0, pal.hi); mg.addColorStop(.35, pal.mid); mg.addColorStop(.6, pal.lo); mg.addColorStop(.82, pal.hi); mg.addColorStop(1, pal.mid);
    g.strokeStyle = mg; g.lineWidth = 11; g.beginPath(); g.arc(0, 0, 114, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = 'rgba(0,0,0,.45)'; g.lineWidth = 2; g.beginPath(); g.arc(0, 0, 107.5, 0, Math.PI * 2); g.stroke();
    g.strokeStyle = pal.hi; g.globalAlpha = .6; g.lineWidth = 1.5; g.beginPath(); g.arc(0, 0, 120.5, 0, Math.PI * 2); g.stroke(); g.globalAlpha = 1;
    g.strokeStyle = pal.mid; g.globalAlpha = .35; g.lineWidth = 2; g.setLineDash([4, 7]);
    g.beginPath(); g.arc(0, 0, 96, 0, Math.PI * 2); g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
    g.restore();

    /* 카테고리 엠블럼 */
    drawEmblem(g, emblemOf(q), cx, cy, 0.92, grade);

    /* 비네트 */
    var vg = g.createLinearGradient(0, 0, 0, ART_H);
    vg.addColorStop(0, 'rgba(0,0,0,.28)'); vg.addColorStop(.2, 'rgba(0,0,0,0)'); vg.addColorStop(.82, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,.32)');
    g.fillStyle = vg; g.fillRect(0, 0, ART_W, ART_H);

    /* ILLUS 크레딧 */
    g.font = '650 15px ' + FONT; g.textAlign = 'right'; g.textBaseline = 'alphabetic';
    g.fillStyle = 'rgba(255,255,255,.52)';
    g.fillText('ILLUS. marketlive.kr', ART_W - 18, ART_H - 15);
    g.textAlign = 'left';
    g.fillStyle = 'rgba(255,255,255,.42)';
    g.font = '700 13px ' + FONT;
    g.fillText('MARKETLIVE TCG', 18, ART_H - 16);
    g.restore();
  }

  /* ══════════════════════════════════════════════════════════════════════
     4-b) 텍스트 레이아웃 — 줄바꿈 균형 최적화(DP) · 측정
     ══════════════════════════════════════════════════════════════════════ */
  var _mctx = null;
  function mctx() {
    if (_mctx !== null) return _mctx;
    try { var c = document.createElement('canvas'); c.width = 8; c.height = 8; _mctx = c.getContext('2d'); } catch (_) { _mctx = false; }
    return _mctx;
  }
  function measureLine(str, font) {
    var m = mctx();
    if (!m) return String(str).length * (parseFloat(font.match(/(\d+(?:\.\d+)?)px/) ? font.match(/(\d+(?:\.\d+)?)px/)[1] : 14) * 0.95);
    m.font = font;
    return m.measureText(String(str)).width;
  }
  function maxLineWidth(lines, font) {
    var mx = 0;
    for (var i = 0; i < lines.length; i++) { var w = measureLine(lines[i], font); if (w > mx) mx = w; }
    return mx;
  }
  function wrapChars(s, maxW, font) {
    var out = [], cur = '';
    for (var i = 0; i < s.length; i++) {
      var t = cur + s[i];
      if (cur && measureLine(t, font) > maxW) { out.push(cur); cur = s[i]; }
      else cur = t;
    }
    if (cur) out.push(cur);
    return out;
  }
  function dpWrap(tokens, widths, n, L, maxW) {
    var INF = 1e30, dp = [], prv = [], l, i, j;
    for (l = 0; l <= L; l++) {
      dp[l] = []; prv[l] = [];
      for (j = 0; j <= n; j++) { dp[l][j] = INF; prv[l][j] = -1; }
    }
    dp[0][0] = 0;
    for (l = 1; l <= L; l++) {
      for (j = 1; j <= n; j++) {
        for (i = 0; i < j; i++) {
          if (dp[l - 1][i] >= INF) continue;
          var w = widths[i][j - 1];
          if (w > maxW + 0.01) continue;
          var slack = maxW - w;
          var c = slack * slack;
          if (l < L && w < maxW * 0.35) { var d1 = maxW * 0.35 - w; c += d1 * d1 * 2.5; }
          if (l === L && w < maxW * 0.32) { var d2 = maxW * 0.32 - w; c += d2 * d2 * 1.6; }
          if (l < L && j - i === 1) c += maxW * maxW * 0.08;
          if (l < L) {
            var lastTok = tokens[j - 1];
            if (/[.!?…]["'”’)]*$/.test(lastTok)) c *= 0.58;   /* 문장 끝에서 줄바꿈 선호 */
            else if (/^(다음|이|그|저|한|두|세|네|몇|모든|어떤|무슨|각|새|첫|더|덜|잘|못|안|늘|또|가장|매우|아주|너무|정말|진짜|단지|다만|혹시|만약)$/.test(lastTok)) c += maxW * maxW * 0.10;
          }
          if (dp[l - 1][i] + c < dp[l][j]) { dp[l][j] = dp[l - 1][i] + c; prv[l][j] = i; }
        }
      }
    }
    if (dp[L][n] >= INF) return null;
    var out = []; j = n;
    for (l = L; l >= 1; l--) {
      var p = prv[l][j];
      if (p < 0) return null;
      out.unshift(tokens.slice(p, j).join(' '));
      j = p;
    }
    return out;
  }
  /* 어절(단어) 경계 유지 + 줄 폭 균형 + 마지막 줄 꼬리 최소화 */
  function balanceLines(text, maxW, font) {
    var s = String(text == null ? '' : text).replace(/\s+/g, ' ').trim();
    if (!s) return [];
    var tokens = s.split(' ');
    var n = tokens.length;
    if (n === 1) return [s];
    var m = mctx();
    if (m) m.font = font;
    var spW = m ? m.measureText(' ').width : 6;
    var tw = [], i, j;
    for (i = 0; i < n; i++) tw[i] = measureLine(tokens[i], font);
    for (i = 0; i < n; i++) if (tw[i] > maxW) return wrapChars(s, maxW, font);
    var widths = [];
    for (i = 0; i < n; i++) {
      widths[i] = [];
      var w = 0;
      for (j = i; j < n; j++) { w += tw[j] + (j > i ? spW : 0); widths[i][j] = w; }
    }
    /* 그리디 최소 줄 수 */
    var minL = 1, idx = 0;
    while (idx < n) {
      var e = idx;
      while (e + 1 < n && widths[idx][e + 1] <= maxW) e++;
      idx = e + 1;
      if (idx < n) minL++;
    }
    minL = Math.max(1, minL);
    var best = null, bestScore = Infinity;
    for (var L = minL; L <= Math.min(n, minL + 1); L++) {
      var res = dpWrap(tokens, widths, n, L, maxW);
      if (!res) continue;
      var sum = 0, lw = [], k;
      for (k = 0; k < res.length; k++) { var v = measureLine(res[k], font); lw.push(v); sum += v; }
      var avg = sum / res.length, score = 0;
      for (k = 0; k < res.length; k++) { var d = lw[k] - avg; score += d * d; }
      var lastChars = res[res.length - 1].replace(/[\s.,;:!?'"“”‘’…·\-—()\[\]]/g, '').length;
      if (lastChars <= 2 || lw[res.length - 1] < maxW * 0.24) score += 1e12;
      if (score < bestScore) { bestScore = score; best = res; }
    }
    if (!best) return wrapChars(s, maxW, font);
    return best.slice();
  }
  function wrapPlain(text, maxW, font) {
    var s = String(text == null ? '' : text).replace(/\s+/g, ' ').trim();
    if (!s) return [];
    var m = mctx(); if (m) m.font = font;
    var words = s.split(' '), out = [], line = '';
    for (var i = 0; i < words.length; i++) {
      var t = line ? line + ' ' + words[i] : words[i];
      if (measureLine(t, font) <= maxW) { line = t; continue; }
      if (line) { out.push(line); line = ''; }
      if (measureLine(words[i], font) > maxW) {
        var ch = wrapChars(words[i], maxW, font);
        for (var c = 0; c < ch.length - 1; c++) out.push(ch[c]);
        line = ch[ch.length - 1] || '';
      } else line = words[i];
    }
    if (line) out.push(line);
    return out;
  }

  /* ══════════════════════════════════════════════════════════════════════
     5) 화면 (모달/바텀시트 · 황금 캡슐 · TCG 결과 카드 · 보관함)
     ══════════════════════════════════════════════════════════════════════ */
  var modalBuilt = false;
  var state = freshState();
  var ui = { open: false, tab: 'daily', mode: 'daily', showing: 'cookie', currentId: null, busy: false, shareOpen: false, lastFocus: null };
  var els = {};
  var shareData = null;   /* { id, canvas, blob, url, name, text } */

  function eggSvg(p) {
    var clover = '';
    for (var k = 0; k < 4; k++) {
      clover += '<g transform="rotate(' + (k * 90) + ' 100 112)">'
        + '<path d="M100 112 L91 103 L109 103 Z" fill="#2f9e63"/>'
        + '<circle cx="92.6" cy="97.6" r="9.4" fill="#2f9e63"/><circle cx="107.4" cy="97.6" r="9.4" fill="#2f9e63"/>'
        + '<circle cx="94" cy="95.4" r="2.5" fill="#7fe0aa" opacity="0.7"/>'
        + '</g>';
    }
    clover += '<path d="M100 112 C103 124 104 134 101 144" fill="none" stroke="#1f7a4a" stroke-width="3.6" stroke-linecap="round"/>';
    return '<svg viewBox="0 0 200 240" width="100%" height="100%" aria-hidden="true" focusable="false">'
      + '<defs>'
      + '<radialGradient id="mlqEgg_' + p + '" cx="38%" cy="26%" r="86%">'
      + '<stop offset="0" stop-color="#fff8dc"/><stop offset="0.3" stop-color="#ffd978"/><stop offset="0.66" stop-color="#f0b23c"/><stop offset="1" stop-color="#a56710"/>'
      + '</radialGradient>'
      + '<linearGradient id="mlqShade_' + p + '" x1="0" y1="0" x2="0" y2="1">'
      + '<stop offset="0.5" stop-color="#3a2200" stop-opacity="0"/><stop offset="1" stop-color="#3a2200" stop-opacity="0.5"/>'
      + '</linearGradient>'
      + '<radialGradient id="mlqHi_' + p + '" cx="50%" cy="50%" r="50%">'
      + '<stop offset="0" stop-color="#ffffff" stop-opacity="0.85"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/>'
      + '</radialGradient>'
      + '</defs>'
      + '<ellipse cx="100" cy="229" rx="56" ry="8" fill="#000" opacity="0.45"/>'
      + '<path d="M100 12 C142 12 172 84 172 138 C172 190 142 216 100 216 C58 216 28 190 28 138 C28 84 58 12 100 12 Z" fill="url(#mlqEgg_' + p + ')"/>'
      + '<path d="M100 12 C142 12 172 84 172 138 C172 190 142 216 100 216 C58 216 28 190 28 138 C28 84 58 12 100 12 Z" fill="url(#mlqShade_' + p + ')"/>'
      + '<ellipse cx="64" cy="62" rx="20" ry="34" transform="rotate(-24 64 62)" fill="url(#mlqHi_' + p + ')" opacity="0.75"/>'
      + '<path d="M29 176 C55 198 76 206 100 206 C124 206 145 198 171 176 L171 190 C145 212 124 214 100 214 C76 214 55 212 29 190 Z" fill="#0c1526" opacity="0.86"/>'
      + '<path d="M30 177 C55 199 76 207 100 207 C124 207 145 199 170 177" fill="none" stroke="#ffe7b0" stroke-width="2.2" opacity="0.7"/>'
      + '<circle cx="100" cy="112" r="33" fill="#0c1526" stroke="#ffe7b0" stroke-width="3"/>'
      + '<circle cx="100" cy="112" r="27.5" fill="none" stroke="#f5c451" stroke-width="1" opacity="0.55"/>'
      + clover
      + '<path d="M29 150 L50 143 L72 152 L95 143 L118 152 L140 143 L162 152 L171 146" fill="none" stroke="#7a4a08" stroke-width="3.2" stroke-linejoin="round" stroke-linecap="round" opacity="0.85"/>'
      + '<path d="M29 152 L50 145 L72 154 L95 145 L118 154 L140 145 L162 154 L171 148" fill="none" stroke="#fff3cf" stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round" opacity="0.45"/>'
      + '<g fill="#fff6d6" opacity="0.9"><path d="M46 68 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3z"/><path d="M156 84 l2 6 6 2 -6 2 -2 6 -2 -6 -6 -2 6 -2z" opacity="0.8"/><path d="M150 40 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2z" opacity="0.75"/></g>'
      + '</svg>';
  }

  function shareHtml() {
    return '<div class="mlq-share" id="mlqShare" hidden>'
      + '<div class="mlq-share-hd"><b>공유 카드가 완성됐어요</b><button type="button" class="mlq-icbtn" id="mlqShareClose" aria-label="닫기">✕</button></div>'
      + '<div class="mlq-share-prev" id="mlqSharePrev"><div class="mlq-share-spin" aria-hidden="true"></div></div>'
      + '<p class="mlq-share-meta" id="mlqShareMeta"></p>'
      + '<div class="mlq-share-acts">'
      +   '<button type="button" class="mlq-btn primary block" data-mlq-share="share" id="mlqShareBtn">📤 공유하기</button>'
      +   '<div class="mlq-share-row">'
      +     '<button type="button" class="mlq-btn ghost" data-mlq-share="copy" id="mlqShareCopy">📋 이미지 복사</button>'
      +     '<button type="button" class="mlq-btn ghost" data-mlq-share="save" id="mlqShareSave">⬇ 이미지 저장</button>'
      +   '</div>'
      + '</div>'
      + '<p class="mlq-share-hint">저장이 안 되면 미리보기 이미지를 길게 눌러 사진첩에 저장하세요.</p>'
      + '</div>';
  }

  function buildModal() {
    if (modalBuilt) return;
    modalBuilt = true;
    injectCSS();
    var back = document.createElement('div');
    back.className = 'mlq-backdrop'; back.id = 'mlqBack'; back.hidden = true;
    var wrap = document.createElement('div');
    wrap.className = 'mlq-wrap'; wrap.id = 'mlqWrap'; wrap.hidden = true;
    var m = document.createElement('section');
    m.className = 'mlq'; m.id = 'mlqModal'; m.hidden = true;
    m.setAttribute('role', 'dialog'); m.setAttribute('aria-modal', 'true'); m.setAttribute('aria-labelledby', 'mlqTitle');
    m.setAttribute('tabindex', '-1');
    m.innerHTML = ''
      + '<div class="mlq-grab" aria-hidden="true"><span></span></div>'
      + '<header class="mlq-hd">'
      +   '<span class="mlq-hd-ic" aria-hidden="true">🍀</span>'
      +   '<div class="mlq-hd-t"><h2 id="mlqTitle">오늘의 투자 명언 뽑기</h2><p>황금 캡슐을 톡! 열어서 명언 한 조각</p></div>'
      +   '<button type="button" class="mlq-icbtn" id="mlqSnd" aria-label="효과음 끄기" title="효과음">🔊</button>'
      +   '<button type="button" class="mlq-icbtn" id="mlqClose" aria-label="닫기" title="닫기">✕</button>'
      + '</header>'
      + '<nav class="mlq-tabs" role="tablist" aria-label="명언 뽑기 메뉴">'
      +   '<button type="button" class="mlq-tab on" role="tab" data-mlq-tab="daily" aria-selected="true">🍀 오늘의 명언</button>'
      +   '<button type="button" class="mlq-tab" role="tab" data-mlq-tab="fav" aria-selected="false">⭐ 보관함 <i class="mlq-cnt" id="mlqFavCnt">0</i></button>'
      +   '<span class="mlq-count" id="mlqCount"></span>'
      + '</nav>'
      + '<div class="mlq-body" id="mlqBody">'
      +   '<div class="mlq-view" data-mlq-view="play">'
      +     '<div class="mlq-stage" id="mlqStage" data-mode="cookie">'
      +       '<canvas class="mlq-fx" id="mlqFx" aria-hidden="true"></canvas>'
      +       '<div class="mlq-flash" id="mlqFlash" aria-hidden="true"></div>'
      +       '<div class="mlq-talk" id="mlqTalk" aria-hidden="true">톡!</div>'
      +       '<div class="mlq-cookie-zone" id="mlqCookieZone">'
      +         '<div class="mlq-halo" aria-hidden="true"></div>'
      +         '<div class="mlq-float">'
      +           '<button type="button" class="mlq-cookie" id="mlqCookie" aria-label="황금 캡슐 열기">'
      +             '<span class="mlq-half mlq-top">' + eggSvg('a') + '</span>'
      +             '<span class="mlq-half mlq-bot">' + eggSvg('b') + '</span>'
      +           '</button>'
      +         '</div>'
      +         '<div class="mlq-tap" aria-hidden="true">톡! 눌러서 열기</div>'
      +         '<p class="mlq-cs" id="mlqCookieSub">오늘의 명언은 하루에 한 번, 날짜 고정</p>'
      +       '</div>'
      +       '<div class="mlq-card-zone">'
      +         '<div class="mlq-stage-cap" id="mlqStageCap"></div>'
      +         '<article class="mlq-card" id="mlqCard" aria-live="polite"></article>'
      +         '<button type="button" class="mlq-backdaily" id="mlqBackDaily" hidden>← 오늘의 명언 보기</button>'
      +       '</div>'
      +     '</div>'
      +   '</div>'
      +   '<div class="mlq-view" data-mlq-view="fav" hidden>'
      +     '<ul class="mlq-fav" id="mlqFav"></ul>'
      +     '<div class="mlq-fav-empty" id="mlqFavEmpty" hidden>'
      +       '<div class="mlq-fav-empty-ic" aria-hidden="true">⭐</div>'
      +       '<b>아직 보관한 명언이 없어요</b>'
      +       '<p>뽑기 카드 아래 <b>☆ 보관</b>을 누르면<br>여기에 차곡차곡 모여요.</p>'
      +     '</div>'
      +   '</div>'
      + '</div>'
      + '<footer class="mlq-foot" id="mlqFoot">'
      +   '<div class="mlq-acts" id="mlqActs"></div>'
      +   '<p class="mlq-note" id="mlqNote">SSR 4% · SR 18% · R 78% · 10연속 일반·희귀면 SSR 확정 · 재미로 보는 오락</p>'
      + '</footer>'
      + shareHtml()
      + '<div class="mlq-toast" id="mlqToast" role="status" aria-live="polite"></div>';
    wrap.appendChild(m);
    document.body.appendChild(back);
    document.body.appendChild(wrap);
    els = {
      back: back, wrap: wrap, modal: m,
      body: $('#mlqBody', m), closeBtn: $('#mlqClose', m), snd: $('#mlqSnd', m),
      tabs: Array.prototype.slice.call(m.querySelectorAll('[data-mlq-tab]')),
      viewPlay: $('[data-mlq-view="play"]', m), viewFav: $('[data-mlq-view="fav"]', m),
      stage: $('#mlqStage', m), fx: $('#mlqFx', m), flash: $('#mlqFlash', m), talk: $('#mlqTalk', m),
      cookie: $('#mlqCookie', m), cookieSub: $('#mlqCookieSub', m), stageCap: $('#mlqStageCap', m),
      card: $('#mlqCard', m), backDaily: $('#mlqBackDaily', m),
      fav: $('#mlqFav', m), favEmpty: $('#mlqFavEmpty', m), favCnt: $('#mlqFavCnt', m), count: $('#mlqCount', m),
      foot: $('#mlqFoot', m), acts: $('#mlqActs', m), note: $('#mlqNote', m),
      share: $('#mlqShare', m), shareClose: $('#mlqShareClose', m), sharePrev: $('#mlqSharePrev', m),
      shareMeta: $('#mlqShareMeta', m), shareBtn: $('#mlqShareBtn', m), shareCopy: $('#mlqShareCopy', m), shareSave: $('#mlqShareSave', m),
      toast: $('#mlqToast', m)
    };
    bind();
  }

  function dailyRevealed() {
    var today = kstYmd();
    return !!(state.daily && state.daily.date === today && QUOTE_BY_ID[state.daily.id]);
  }

  function refreshCounters() {
    var today = kstYmd();
    var nToday = state.draws.day === today ? state.draws.today : 0;
    els.count.textContent = '오늘 ' + nToday + ' · 누적 ' + (state.draws.total || 0);
    els.favCnt.textContent = String((state.fav || []).length);
  }

  /* ── TCG 카드 렌더 (DOM) ─────────────────────────────────────────── */
  function renderCard(q) {
    if (!els.card) return;
    resetTilt();
    var gm = GRADES[q.grade];
    var stars = repeatChar('★', gm.stars || 3);
    var tagsTxt = q.tags.map(function (t) { return '#' + esc(t); }).join(' ');
    els.card.className = 'mlq-card ' + gradeClassOf(q);
    els.card.innerHTML = ''
      + '<div class="mlq-tcg ' + gradeClassOf(q) + '">'
      +   '<div class="mlq-tcg-in">'
      +     '<header class="mlq-tcg-hd">'
      +       '<span class="mlq-tcg-badge ' + gradeClassOf(q) + '" aria-label="등급 ' + q.grade + '">' + q.grade + '</span>'
      +       '<div class="mlq-tcg-name"><b class="mlq-author">' + esc(q.author) + '</b><span>' + esc(q.role) + '</span></div>'
      +       '<div class="mlq-tcg-right"><span class="mlq-tcg-no">' + quoteNoLabel(q) + '</span><span class="mlq-tcg-stars" aria-label="별 ' + gm.stars + '개">' + stars + '</span></div>'
      +     '</header>'
      +     '<div class="mlq-tcg-sep"></div>'
      +     '<div class="mlq-tcg-art"><canvas class="mlq-tcg-art-cv" width="1840" height="680" aria-hidden="true"></canvas></div>'
      +     '<div class="mlq-tcg-quote"><blockquote class="mlq-quote"></blockquote><p class="mlq-orig" hidden></p></div>'
      +     '<div class="mlq-tcg-skill"><div class="mlq-tcg-skill-h">✦ 효과 · 한 줄 해석</div><p class="mlq-tcg-skill-t">' + esc(q.tip) + '</p></div>'
      +     '<div class="mlq-tcg-meta"><span class="mlq-tcg-tags"><svg class="mlq-tcg-tag-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12.6 2.6A2 2 0 0 0 11.2 2H4a2 2 0 0 0-2 2v7.2a2 2 0 0 0 .6 1.4l8.7 8.7a2.4 2.4 0 0 0 3.4 0l6.6-6.6a2.4 2.4 0 0 0 0-3.4z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/><circle cx="7.6" cy="7.6" r="1.6" fill="currentColor"/></svg>' + tagsTxt + '</span><span class="mlq-tcg-type">타입: <b>' + kindLabelOf(q) + '</b></span></div>'
      +     '<footer class="mlq-tcg-ft"><span>' + kstYmdDot() + ' · KST</span><span class="mlq-tcg-site">marketlive.kr</span></footer>'
      +   '</div>'
      +   '<div class="mlq-holo" aria-hidden="true"></div>'
      + '</div>';
    /* 일러스트 창 그리기 (920×340 논리좌표 ×2) */
    try {
      var cv = $('.mlq-tcg-art-cv', els.card);
      if (cv) {
        var g = cv.getContext('2d');
        if (g) { g.setTransform(2, 0, 0, 2, 0, 0); drawArt(g, q); }
      }
    } catch (_) {}
    layoutDomQuote(q);
    resetTilt();
  }

  function layoutDomQuote(q) {
    if (!els.card) return;
    var quoteEl = $('.mlq-quote', els.card);
    var origEl = $('.mlq-orig', els.card);
    if (!quoteEl) return;
    var cardW = els.card.clientWidth || 340;
    var maxW = (quoteEl.clientWidth || Math.round(cardW - 40)) * 0.995;
    if (maxW < 80) maxW = 280;
    var maxFs = Math.max(17, Math.min(30, Math.round(cardW * 0.07)));
    var minFs = Math.max(13, Math.round(maxFs * 0.62));
    var lines = null, fs = minFs, s;
    for (s = maxFs; s >= minFs; s--) {
      var font = '900 ' + s + 'px ' + FONT;
      var ls = balanceLines(q.text, maxW, font);
      if (ls && ls.length && ls.length <= 4 && maxLineWidth(ls, font) <= maxW) { lines = ls; fs = s; break; }
    }
    if (!lines) { fs = minFs; lines = balanceLines(q.text, maxW, '900 ' + fs + 'px ' + FONT) || [q.text]; }
    quoteEl.style.fontSize = fs + 'px';
    quoteEl.innerHTML = lines.map(function (l) { return '<span class="mlq-ql">' + esc(l) + '</span>'; }).join('');
    if (origEl) {
      if (q.orig) {
        var ols = null, ofs = 10, sizes = [10, 9.5, 9];
        for (var oi = 0; oi < sizes.length && !ols; oi++) {
          var cand = balanceLines('“' + q.orig + '”', maxW, '500 ' + sizes[oi] + 'px ' + FONT);
          if (cand && cand.length <= 2) { ols = cand; ofs = sizes[oi]; }
        }
        if (ols) {
          origEl.hidden = false;
          origEl.style.fontSize = ofs + 'px';
          origEl.innerHTML = ols.map(function (l) { return '<span class="mlq-ql">' + esc(l) + '</span>'; }).join('');
        } else { origEl.hidden = true; origEl.innerHTML = ''; }
      } else { origEl.hidden = true; origEl.innerHTML = ''; }
    }
  }

  function renderActs() {
    if (!els.acts) return;
    if (ui.showing === 'cookie') {
      var isExtra = ui.mode === 'extra';
      var label = ui.busy ? '여는 중…' : (isExtra ? '🎲 캡슐 열기' : '🍀 오늘의 명언 열기');
      els.acts.innerHTML = '<button type="button" class="mlq-btn primary block" data-mlq-act="draw"' + (ui.busy ? ' disabled' : '') + '>' + label + '</button>';
      return;
    }
    var q = QUOTE_BY_ID[ui.currentId];
    var on = !!(q && state.fav.indexOf(q.id) >= 0);
    els.acts.innerHTML = '<div class="mlq-act-row">'
      + '<button type="button" class="mlq-btn ghost mlq-fav-toggle' + (on ? ' mlq-on' : '') + '" data-mlq-act="fav" aria-pressed="' + (on ? 'true' : 'false') + '">' + (on ? '★ 보관됨' : '☆ 보관') + '</button>'
      + '<button type="button" class="mlq-btn ghost" data-mlq-act="share">🖼 공유 카드</button>'
      + '<button type="button" class="mlq-btn primary" data-mlq-act="more"' + (ui.busy ? ' disabled' : '') + '>🎲 하나 더 뽑기</button>'
      + '</div>';
  }

  function renderFav() {
    var list = state.fav || [];
    els.favEmpty.hidden = list.length > 0;
    els.fav.hidden = list.length === 0;
    els.fav.innerHTML = list.map(function (id) {
      var q = QUOTE_BY_ID[id];
      if (!q) return '';
      var gm = GRADES[q.grade];
      return '<li class="mlq-fav-item ' + gradeClassOf(q) + '">'
        + '<div class="mlq-fav-top"><span class="mlq-grade ' + gradeClassOf(q) + '">' + gm.icon + ' ' + gm.label + '</span><span class="mlq-kind">' + kindLabelOf(q) + '</span><span class="mlq-fav-no">' + quoteNoShort(q) + ' · ' + repeatChar('★', gm.stars) + '</span></div>'
        + '<p class="mlq-fav-q">“' + esc(q.text) + '”</p>'
        + '<p class="mlq-fav-a">— ' + esc(q.author) + '</p>'
        + '<p class="mlq-fav-tip">💡 ' + esc(q.tip) + '</p>'
        + '<div class="mlq-fav-acts">'
        +   '<button type="button" data-mlq-f="share" data-mlq-id="' + q.id + '">🖼 공유 카드</button>'
        +   '<button type="button" data-mlq-f="unfav" data-mlq-id="' + q.id + '">★ 보관 빼기</button>'
        + '</div></li>';
    }).join('');
  }

  function syncUI(withPop) {
    if (!modalBuilt) return;
    var isFav = ui.tab === 'fav';
    els.tabs.forEach(function (b) {
      var on = b.getAttribute('data-mlq-tab') === ui.tab;
      b.classList.toggle('on', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    els.viewPlay.hidden = isFav;
    els.viewFav.hidden = !isFav;
    els.foot.classList.toggle('mlq-fav-mode', isFav);
    refreshCounters();
    els.snd.textContent = state.sound ? '🔊' : '🔇';
    els.snd.setAttribute('aria-label', state.sound ? '효과음 끄기' : '효과음 켜기');
    if (isFav) { renderFav(); els.acts.innerHTML = ''; els.note.hidden = true; return; }
    els.note.hidden = false;
    var stageMode = ui.showing === 'card' ? 'card' : 'cookie';
    els.stage.setAttribute('data-mode', stageMode);
    if (stageMode === 'cookie') {
      els.cookie.classList.remove('mlq-shake', 'mlq-open');
      els.stageCap.textContent = '';
      els.backDaily.hidden = true;
      els.cookieSub.textContent = ui.mode === 'extra' ? '황금 캡슐을 톡! 눌러서 한 조각 더' : '오늘의 명언은 하루에 한 번, 날짜 고정';
      renderActs();
      return;
    }
    var q = QUOTE_BY_ID[ui.currentId] || (state.daily && QUOTE_BY_ID[state.daily.id]) || QUOTES[0];
    var today = kstYmd();
    var nToday = state.draws.day === today ? state.draws.today : 0;
    els.stageCap.textContent = ui.mode === 'extra' ? ('🎲 추가 뽑기 · 오늘 ' + nToday + '번째') : ('🍀 오늘의 명언 · ' + kstDayLabel(today));
    els.stageCap.classList.toggle('extra', ui.mode === 'extra');
    renderCard(q);
    els.backDaily.hidden = !(ui.mode === 'extra' && dailyRevealed());
    if (withPop) {
      void els.card.offsetWidth;
      els.card.classList.add('mlq-pop');
    }
    renderActs();
  }

  function showDailyView() {
    ui.tab = 'daily';
    state = loadState();
    if (dailyRevealed()) { ui.mode = 'daily'; ui.currentId = state.daily.id; ui.showing = 'card'; }
    else { ui.mode = 'daily'; ui.currentId = null; ui.showing = 'cookie'; }
    syncUI(false);
  }

  function switchTab(tab) {
    if (ui.busy) return;
    if (tab === 'fav') { ui.tab = 'fav'; state = loadState(); syncUI(false); }
    else showDailyView();
  }

  function toggleFav(id) {
    if (!QUOTE_BY_ID[id]) return;
    var i = state.fav.indexOf(id);
    if (i >= 0) state.fav.splice(i, 1); else state.fav.unshift(id);
    saveState(state);
    refreshCounters();
    if (ui.tab === 'fav') renderFav();
    else if (ui.showing === 'card') renderActs();
    toast(i >= 0 ? '보관함에서 뺐어요' : '⭐ 보관함에 담았어요');
  }

  var toastTimer = 0;
  function toast(msg, ms) {
    if (!els.toast) return;
    els.toast.textContent = msg;
    els.toast.classList.add('on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { els.toast.classList.remove('on'); }, ms || 1900);
  }

  /* 뽑기 실행 — 흔들림 → 톡! 파편 → 카드 팡! */
  function startDraw(mode) {
    if (ui.busy) return;
    state = loadState();
    var today = kstYmd();
    var q;
    if (mode === 'daily') {
      if (dailyRevealed()) { showDailyView(); return; }
      q = QUOTE_BY_ID[seededDailyId(today)];
    } else {
      q = drawExtraQuote(state);
    }
    ui.busy = true;
    ui.tab = 'daily';
    ui.mode = mode;
    ui.currentId = q.id;
    ui.showing = 'cookie';
    syncUI(false);
    var reduce = reduceMotion();
    playFx(q.grade, reduce).then(function () {
      return wait(reduce ? 40 : 290);
    }).then(function () {
      if (mode === 'daily') state.daily = { date: today, id: q.id };
      if (state.draws.day !== today) { state.draws.day = today; state.draws.today = 0; }
      state.draws.total = (state.draws.total || 0) + 1;
      state.draws.today = (state.draws.today || 0) + 1;
      state.lastId = q.id;
      if (mode === 'extra') state.pity = q.grade === 'SSR' ? 0 : Math.min(PITY_MAX, (state.pity || 0) + 1);
      saveState(state);
      ui.busy = false;
      ui.showing = 'card';
      syncUI(true);
      sndReveal(q.grade);
      try { if (state.sound && navigator.vibrate) navigator.vibrate(q.grade === 'SSR' ? [14, 26, 22] : 12); } catch (_) {}
      try { els.body.scrollTop = 0; } catch (_) {}
    });
  }

  function toggleSound() {
    state.sound = !state.sound;
    saveState(state);
    els.snd.textContent = state.sound ? '🔊' : '🔇';
    els.snd.setAttribute('aria-label', state.sound ? '효과음 끄기' : '효과음 켜기');
    if (state.sound) tone(660, 0, 0.1, 'sine', 0.045);
  }

  function openModal() {
    buildModal();
    injectCSS();
    state = loadState();
    if (ui.open) { syncUI(false); return; }
    ui.open = true;
    ui.busy = false;
    ui.lastFocus = document.activeElement;
    try { document.documentElement.classList.add('mlq-open'); } catch (_) {}
    els.modal.hidden = false;
    els.back.hidden = false;
    els.wrap.hidden = false;
    void els.wrap.offsetWidth;
    requestAnimationFrame(function () {
      els.back.classList.add('on');
      els.modal.classList.add('on');
    });
    showDailyView();
    setTimeout(function () { try { els.modal.focus({ preventScroll: true }); } catch (_) {} }, 80);
  }

  function closeModal() {
    if (!ui.open || ui.busy) return;
    ui.open = false;
    if (ui.shareOpen) closeShare(true);
    cancelFx();
    els.modal.classList.remove('on');
    els.back.classList.remove('on');
    try { document.documentElement.classList.remove('mlq-open'); } catch (_) {}
    setTimeout(function () {
      if (ui.open) return;
      els.wrap.hidden = true;
      els.modal.hidden = true;
      els.back.hidden = true;
      var lf = ui.lastFocus; ui.lastFocus = null;
      try { if (lf && lf.focus) lf.focus({ preventScroll: true }); } catch (_) {}
    }, 320);
  }

  /* ── 카드 기울기 + 홀로그램 반사광 ─────────────────────────────────── */
  function applyTilt(e) {
    if (!els.card || reduceMotion()) return;
    var tcg = $('.mlq-tcg', els.card);
    if (!tcg) return;
    var r = els.card.getBoundingClientRect();
    if (r.width < 10 || r.height < 10) return;
    var px = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
    var py = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height));
    var rx = (0.5 - py) * 11;
    var ry = (px - 0.5) * 15;
    tcg.style.transform = 'rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg)';
    tcg.classList.add('mlq-tilting');
    els.card.style.setProperty('--mlq-mx', (px * 100).toFixed(1) + '%');
    els.card.style.setProperty('--mlq-my', (py * 100).toFixed(1) + '%');
  }
  function resetTilt() {
    if (!els.card) return;
    var tcg = $('.mlq-tcg', els.card);
    if (tcg) { tcg.style.transform = ''; tcg.classList.remove('mlq-tilting'); }
    els.card.style.setProperty('--mlq-mx', '50%');
    els.card.style.setProperty('--mlq-my', '30%');
  }

  function bind() {
    els.back.addEventListener('click', function () { closeModal(); });
    els.closeBtn.addEventListener('click', function () { closeModal(); });
    els.snd.addEventListener('click', toggleSound);
    els.tabs.forEach(function (b) {
      b.addEventListener('click', function () { switchTab(b.getAttribute('data-mlq-tab')); });
    });
    els.cookie.addEventListener('click', function () {
      if (ui.busy) return;
      if (ui.mode === 'extra') startDraw('extra'); else startDraw('daily');
    });
    els.acts.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-mlq-act]') : null;
      if (!b) return;
      var act = b.getAttribute('data-mlq-act');
      if (act === 'draw') startDraw(ui.mode === 'extra' ? 'extra' : 'daily');
      else if (act === 'more') { ui.mode = 'extra'; ui.showing = 'cookie'; startDraw('extra'); }
      else if (act === 'fav') { if (ui.currentId) toggleFav(ui.currentId); }
      else if (act === 'share') { if (ui.currentId) openShare(ui.currentId); }
    });
    els.backDaily.addEventListener('click', function () { showDailyView(); });
    els.fav.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-mlq-f]') : null;
      if (!b) return;
      var id = b.getAttribute('data-mlq-id');
      var f = b.getAttribute('data-mlq-f');
      if (f === 'share') openShare(id);
      else if (f === 'unfav') toggleFav(id);
    });
    els.share.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-mlq-share]') : null;
      if (!b) return;
      var a = b.getAttribute('data-mlq-share');
      if (a === 'share') shareCurrent();
      else if (a === 'save') saveCurrent();
      else if (a === 'copy') copyCurrent();
    });
    els.shareClose.addEventListener('click', function () { closeShare(); });
    if (els.flash) els.flash.addEventListener('animationend', function () { els.flash.classList.remove('go'); });
    document.addEventListener('keydown', function (e) {
      if (!ui.open) return;
      if (e.key === 'Escape' || e.key === 'Esc') {
        if (ui.shareOpen) closeShare(); else closeModal();
      }
    });
    /* 카드 기울기 (마우스·펜·터치) */
    els.card.addEventListener('pointermove', applyTilt);
    els.card.addEventListener('pointerdown', applyTilt);
    els.card.addEventListener('pointerleave', resetTilt);
    els.card.addEventListener('pointerup', resetTilt);
    els.card.addEventListener('pointercancel', resetTilt);
    /* 리사이즈 시 명언 줄바꿈 재계산 */
    var rzT = 0;
    window.addEventListener('resize', function () {
      if (!ui.open || ui.showing !== 'card') return;
      clearTimeout(rzT);
      rzT = setTimeout(function () {
        var q = QUOTE_BY_ID[ui.currentId];
        if (q && els.card && els.card.clientWidth) layoutDomQuote(q);
      }, 120);
    });
  }


  /* ══════════════════════════════════════════════════════════════════════
     5) 효과음 (WebAudio 합성 · 0파일) · 파티클 (Canvas rAF)
     ══════════════════════════════════════════════════════════════════════ */
  var AC = null;
  function audioCtx() {
    if (AC) return AC;
    var C = window.AudioContext || window.webkitAudioContext;
    if (!C) return null;
    try { AC = new C(); } catch (_) { AC = null; }
    return AC;
  }
  function tone(freq, t0, dur, type, vol, slideTo) {
    var ac = audioCtx();
    if (!ac) return;
    try {
      if (ac.state === 'suspended') ac.resume();
      var o = ac.createOscillator(), gn = ac.createGain();
      o.type = type || 'sine';
      var now = ac.currentTime + (t0 || 0);
      o.frequency.setValueAtTime(freq, now);
      if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, now + dur);
      gn.gain.setValueAtTime(0.0001, now);
      gn.gain.exponentialRampToValueAtTime(vol || 0.05, now + 0.012);
      gn.gain.exponentialRampToValueAtTime(0.0001, now + dur);
      o.connect(gn); gn.connect(ac.destination);
      o.start(now); o.stop(now + dur + 0.03);
    } catch (_) {}
  }
  function sndShake() {
    if (!state.sound) return;
    tone(190, 0, 0.07, 'triangle', 0.035, 140);
    tone(225, 0.1, 0.07, 'triangle', 0.03, 165);
    tone(205, 0.2, 0.07, 'triangle', 0.035, 150);
  }
  function sndCrack() {
    if (!state.sound) return;
    tone(520, 0, 0.09, 'square', 0.04, 130);
    tone(880, 0.01, 0.05, 'triangle', 0.045, 1400);
    var ac = audioCtx();
    if (!ac) return;
    try {
      var len = Math.floor(ac.sampleRate * 0.09);
      var buf = ac.createBuffer(1, len, ac.sampleRate);
      var d = buf.getChannelData(0);
      for (var i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.2);
      var src = ac.createBufferSource(), gn = ac.createGain();
      gn.gain.value = 0.085;
      src.buffer = buf; src.connect(gn); gn.connect(ac.destination); src.start();
    } catch (_) {}
  }
  function sndReveal(grade) {
    if (!state.sound) return;
    if (grade === 'SSR') {
      tone(659, 0.02, 0.16, 'sine', 0.055);
      tone(880, 0.11, 0.16, 'sine', 0.055);
      tone(1319, 0.2, 0.22, 'sine', 0.06);
      tone(1760, 0.3, 0.3, 'sine', 0.045);
    } else if (grade === 'SR') {
      tone(587, 0.02, 0.14, 'sine', 0.05);
      tone(880, 0.11, 0.2, 'sine', 0.05);
    } else {
      tone(523, 0.02, 0.16, 'sine', 0.045);
    }
  }

  var FX = { raf: 0 };
  var PAL = {
    SSR: ['#ffe7b0', '#f5c451', '#ffd24a', '#fff6dc', '#e0a62e', '#ffffff'],
    SR: ['#e0e7ff', '#a5b4fc', '#7dd3fc', '#c4b5fd', '#ffffff'],
    R: ['#cbd5e1', '#93c5fd', '#e2e8f0', '#ffffff']
  };
  function cancelFx() {
    if (FX.raf) { try { cancelAnimationFrame(FX.raf); } catch (_) {} FX.raf = 0; }
    try {
      if (els.fx) {
        var g = els.fx.getContext('2d');
        if (g) g.clearRect(0, 0, els.fx.width, els.fx.height);
      }
    } catch (_) {}
  }
  function drawStar(g, r1, r2, n) {
    g.beginPath();
    for (var i = 0; i < n * 2; i++) {
      var rr = i % 2 === 0 ? r1 : r2;
      var a = (Math.PI / n) * i - Math.PI / 2;
      if (i === 0) g.moveTo(Math.cos(a) * rr, Math.sin(a) * rr);
      else g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr);
    }
    g.closePath(); g.fill();
  }
  function burst(grade, reduce) {
    var cv = els.fx;
    if (!cv) return;
    var r = els.stage.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) return;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = Math.max(1, Math.round(r.width * dpr));
    cv.height = Math.max(1, Math.round(r.height * dpr));
    var g = cv.getContext('2d');
    if (!g) return;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (reduce) return;
    var cw = r.width, ch = r.height;
    var cx = cw / 2, cy = ch * 0.44;
    var P = PAL[grade] || PAL.R;
    var N = grade === 'SSR' ? 150 : (grade === 'SR' ? 104 : 70);
    var parts = [];
    for (var i = 0; i < N; i++) {
      var ang = Math.random() * Math.PI * 2;
      var sp = (0.55 + Math.random() * 1.25) * (grade === 'SSR' ? 9.2 : 7.2);
      parts.push({
        x: cx + (Math.random() - 0.5) * 18, y: cy + (Math.random() - 0.5) * 18,
        vx: Math.cos(ang) * sp * (0.55 + Math.random() * 0.75),
        vy: Math.sin(ang) * sp * 0.82 - 2.6 - Math.random() * 2.6,
        gr: 0.16 + Math.random() * 0.1,
        drag: 0.985,
        size: 2.4 + Math.random() * (grade === 'SSR' ? 7.2 : 5.2),
        rot: Math.random() * Math.PI, vr: (Math.random() - 0.5) * 0.38,
        shape: Math.random() < 0.56 ? 0 : (Math.random() < 0.5 ? 1 : 2),
        col: P[Math.floor(Math.random() * P.length)],
        life: 0, max: 680 + Math.random() * (grade === 'SSR' ? 880 : 480)
      });
    }
    var t0 = performance.now(), last = t0;
    if (FX.raf) { try { cancelAnimationFrame(FX.raf); } catch (_) {} }
    function frame(now) {
      var dt = Math.min(34, Math.max(0, now - last));
      last = now;
      var k = dt / 16.6667;
      g.clearRect(0, 0, cw, ch);
      var alive = 0;
      for (var j = 0; j < parts.length; j++) {
        var p = parts[j];
        p.life += dt;
        var lf = 1 - p.life / p.max;
        if (lf <= 0) continue;
        alive++;
        p.vy += p.gr * k;
        p.vx *= Math.pow(p.drag, k); p.vy *= Math.pow(p.drag, k);
        p.x += p.vx * k; p.y += p.vy * k; p.rot += p.vr * k;
        g.globalAlpha = Math.max(0, Math.min(1, lf * 1.7));
        g.fillStyle = p.col;
        var s = p.size * (0.5 + 0.5 * lf);
        g.save(); g.translate(p.x, p.y); g.rotate(p.rot);
        if (p.shape === 0) g.fillRect(-s, -s * 0.36, s * 2, s * 0.72);
        else if (p.shape === 1) { g.beginPath(); g.arc(0, 0, s * 0.6, 0, Math.PI * 2); g.fill(); }
        else drawStar(g, s, s * 0.42, 4);
        g.restore();
      }
      g.globalAlpha = 1;
      if (alive > 0) FX.raf = requestAnimationFrame(frame);
      else { FX.raf = 0; g.clearRect(0, 0, cw, ch); }
    }
    FX.raf = requestAnimationFrame(frame);
  }
  function playFx(grade, reduce) {
    return new Promise(function (resolve) {
      var cookie = els.cookie;
      cookie.classList.remove('mlq-shake', 'mlq-open');
      void cookie.offsetWidth;
      cookie.classList.add('mlq-shake');
      sndShake();
      var t1 = reduce ? 40 : 440;
      setTimeout(function () {
        cookie.classList.remove('mlq-shake');
        cookie.classList.add('mlq-open');
        var fl = els.flash;
        fl.classList.remove('go'); void fl.offsetWidth; fl.classList.add('go');
        var tk = els.talk;
        tk.classList.remove('go'); void tk.offsetWidth; tk.classList.add('go');
        tk.style.color = grade === 'SSR' ? '#ffe7b0' : (grade === 'SR' ? '#dfe4ff' : '#e2e8f0');
        burst(grade, reduce);
        sndCrack();
        resolve();
      }, t1);
    });
  }


  /* ══════════════════════════════════════════════════════════════════════
     6) 공유 카드 PNG — 포켓몬 TCG 카드 (1080×1350 논리 × 2배 = 2160×2700)
        모달 카드와 같은 문법: 헤더(등급+작성자 ↔ No.+★) · 홀로그램 아트 창
        · 균형 줄바꿈 명언 · ✦ 효과 박스 · 메타 바(태그 ↔ 타입) · 푸터
     ══════════════════════════════════════════════════════════════════════ */
  var ASSET = { fontsTried: false };

  function ensureFonts() {
    return new Promise(function (resolve) {
      if (ASSET.fontsTried || !document.fonts || !document.fonts.load) return resolve();
      ASSET.fontsTried = true;
      var pending = [], fams = ['"Pretendard Variable"', 'Pretendard'];
      var specs = ['500 30px', '650 30px', '700 30px', '750 30px', '800 30px', '850 30px', '900 30px'];
      fams.forEach(function (f) {
        specs.forEach(function (sp) {
          try { pending.push(document.fonts.load(sp + ' ' + f, '가나다 ABC 123').catch(function () {})); } catch (_) {}
        });
      });
      try { if (document.fonts.ready) pending.push(document.fonts.ready.catch(function () {})); } catch (_) {}
      var fin = false;
      function done() { if (!fin) { fin = true; resolve(); } }
      Promise.all(pending).then(done);
      setTimeout(done, 1600);
    });
  }

  function pngPalette(grade) { return EP[grade] || EP.R; }
  function pngAccentRgb(grade) { return grade === 'SSR' ? '245,196,81' : (grade === 'SR' ? '170,155,255' : '201,151,90'); }

  function drawPngBackdrop(g, W, H, grade, pal) {
    var bg = g.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, '#05070e'); bg.addColorStop(.5, '#080c18'); bg.addColorStop(1, '#05070e');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    var glow = g.createRadialGradient(W / 2, 60, 20, W / 2, 60, 760);
    glow.addColorStop(0, grade === 'SSR' ? 'rgba(245,196,81,.20)' : (grade === 'SR' ? 'rgba(150,130,255,.16)' : 'rgba(90,120,170,.10)'));
    glow.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = glow; g.fillRect(0, 0, W, H);
  }

  function drawHoloRibbons(g, x, y, w, h, r, grade) {
    if (grade === 'R') return;
    g.save();
    roundRect(g, x, y, w, h, r); g.clip();
    g.translate(x + w / 2, y + h / 2); g.rotate(-0.42);
    var cols = grade === 'SSR'
      ? ['255,110,180', '255,214,110', '120,240,200', '120,175,255', '200,140,255', '255,160,120']
      : ['210,200,255', '160,200,255', '190,160,255'];
    var n = cols.length, span = 2000;
    for (var i = 0; i < n; i++) {
      var bx = -span / 2 + (span / n) * i;
      g.fillStyle = 'rgba(' + cols[i] + ',' + (grade === 'SSR' ? 0.105 : 0.055) + ')';
      g.fillRect(bx, -1300, (span / n) * 0.56, 2600);
    }
    var lg = g.createLinearGradient(-700, -700, 700, 700);
    lg.addColorStop(0, 'rgba(255,255,255,0)'); lg.addColorStop(.42, 'rgba(255,255,255,.05)');
    lg.addColorStop(.52, 'rgba(255,255,255,' + (grade === 'SSR' ? .13 : .07) + ')'); lg.addColorStop(.64, 'rgba(255,255,255,0)');
    g.fillStyle = lg; g.fillRect(-1400, -1400, 2800, 2800);
    g.restore();
  }

  function drawPngFrame(g, W, H, grade, pal) {
    /* 금속 프레임 (SSR 리치 골드 베벨 / SR 바이올렛-실버 / R 다크 네이비) */
    var fg = g.createLinearGradient(20, 20, W - 20, H - 20);
    if (grade === 'SSR') {
      fg.addColorStop(0, '#fff6cd'); fg.addColorStop(.16, '#f8d266'); fg.addColorStop(.33, '#b9791c'); fg.addColorStop(.5, '#ffeaa4');
      fg.addColorStop(.68, '#e2a936'); fg.addColorStop(.84, '#9a6514'); fg.addColorStop(1, '#f2c657');
    } else if (grade === 'SR') {
      fg.addColorStop(0, '#f7f4ff'); fg.addColorStop(.18, '#cfc8f2'); fg.addColorStop(.38, '#8a7bd0'); fg.addColorStop(.56, '#efeaff');
      fg.addColorStop(.74, '#a99ae4'); fg.addColorStop(.9, '#6c5bb8'); fg.addColorStop(1, '#dcd5fb');
    } else {
      fg.addColorStop(0, '#3d5178'); fg.addColorStop(.25, '#22314f'); fg.addColorStop(.5, '#141f36'); fg.addColorStop(.75, '#2a3a5c'); fg.addColorStop(1, '#0e1729');
    }
    roundRect(g, 22, 22, W - 44, H - 44, 46); g.fillStyle = fg; g.fill();
    /* 베벨 — 바깥 하이라이트 / 안쪽 그림자 */
    roundRect(g, 24, 24, W - 48, H - 48, 44);
    g.strokeStyle = grade === 'R' ? 'rgba(170,200,240,.28)' : 'rgba(255,255,255,.42)'; g.lineWidth = 2; g.stroke();
    roundRect(g, 22, 22, W - 44, H - 44, 46); g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = 2; g.stroke();

    /* 내부 패널 */
    var ig = g.createLinearGradient(0, 50, 0, H - 50);
    if (grade === 'SSR') { ig.addColorStop(0, '#1b1c4b'); ig.addColorStop(.46, '#141836'); ig.addColorStop(1, '#0a0f22'); }
    else if (grade === 'SR') { ig.addColorStop(0, '#1a1c46'); ig.addColorStop(.46, '#111533'); ig.addColorStop(1, '#090d1f'); }
    else { ig.addColorStop(0, '#131c31'); ig.addColorStop(.46, '#0e1526'); ig.addColorStop(1, '#080e1a'); }
    roundRect(g, 50, 50, W - 100, H - 100, 28); g.fillStyle = ig; g.fill();
    /* 패널 상단 은은한 등급 광 */
    g.save(); roundRect(g, 50, 50, W - 100, H - 100, 28); g.clip();
    var pg = g.createRadialGradient(W / 2, 180, 10, W / 2, 180, 620);
    pg.addColorStop(0, grade === 'SSR' ? 'rgba(245,196,81,.18)' : (grade === 'SR' ? 'rgba(165,150,255,.16)' : 'rgba(201,151,90,.10)'));
    pg.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = pg; g.fillRect(50, 50, W - 100, H - 100);
    /* 별가루 (고정 시드) */
    var rnd = mulberry32(20261222);
    for (var i = 0; i < 46; i++) {
      var sx = 60 + rnd() * (W - 120), sy = 60 + rnd() * (H - 120), sr = 0.7 + rnd() * 1.8;
      g.globalAlpha = 0.08 + rnd() * 0.24; g.fillStyle = pal.hi;
      g.beginPath(); g.arc(sx, sy, sr, 0, Math.PI * 2); g.fill();
    }
    g.globalAlpha = 1;
    drawHoloRibbons(g, 50, 50, W - 100, H - 100, 28, grade);
    g.restore();
    /* 패널 테두리 */
    roundRect(g, 50, 50, W - 100, H - 100, 28);
    g.strokeStyle = 'rgba(0,0,0,.6)'; g.lineWidth = 3; g.stroke();
    roundRect(g, 54, 54, W - 108, H - 108, 24.5);
    g.strokeStyle = grade === 'SSR' ? 'rgba(255,231,176,.30)' : (grade === 'SR' ? 'rgba(200,192,255,.26)' : 'rgba(201,151,90,.56)');
    g.lineWidth = grade === 'R' ? 2.2 : 1.6; g.stroke();

    /* 코너 엠블럼 */
    var corners = [[68, 68], [W - 68, 68], [68, H - 68], [W - 68, H - 68]];
    for (var c = 0; c < corners.length; c++) {
      g.save(); g.translate(corners[c][0], corners[c][1]);
      g.strokeStyle = pal.mid; g.fillStyle = pal.mid;
      g.globalAlpha = grade === 'R' ? .65 : .9; g.lineWidth = 2;
      g.beginPath(); g.moveTo(0, -11); g.lineTo(11, 0); g.lineTo(0, 11); g.lineTo(-11, 0); g.closePath(); g.stroke();
      g.globalAlpha = .55; g.beginPath(); g.arc(0, 0, 3, 0, Math.PI * 2); g.fill();
      if (grade === 'SSR') { sparkle(g, 0, 0, 4.5, pal.hi); }
      g.restore();
    }
    g.globalAlpha = 1;
  }

  function drawArtBevel(g, x, y, w, h, r, grade, pal) {
    var bg = g.createLinearGradient(x, y, x + w, y + h);
    bg.addColorStop(0, pal.hi); bg.addColorStop(.3, pal.mid); bg.addColorStop(.55, pal.lo); bg.addColorStop(.78, pal.hi); bg.addColorStop(1, pal.mid);
    /* 바깥 어두운 테두리 */
    roundRect(g, x - 1, y - 1, w + 2, h + 2, r + 1); g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = 2.5; g.stroke();
    /* 두툼한 메탈 베벨 (inset 4.5 중앙선 → 9px 폭) */
    roundRect(g, x + 4.5, y + 4.5, w - 9, h - 9, r - 4.5); g.strokeStyle = bg; g.lineWidth = 9; g.stroke();
    /* 안쪽 하이라이트 */
    roundRect(g, x + 8.5, y + 8.5, w - 17, h - 17, r - 8); g.strokeStyle = 'rgba(255,255,255,.40)'; g.lineWidth = 1.6; g.stroke();
    roundRect(g, x + 10.5, y + 10.5, w - 21, h - 21, r - 9.5); g.strokeStyle = 'rgba(0,0,0,.42)'; g.lineWidth = 1.4; g.stroke();
  }

  function drawPngStars(g, rightX, cy, n, grade, pal) {
    var ss = 11.5, gap = 7.5, step = ss * 2 + gap;
    for (var i = 0; i < n; i++) {
      var scx = rightX - ss - (n - 1 - i) * step;
      if (grade === 'SSR') {
        g.save(); g.shadowColor = 'rgba(245,196,81,.75)'; g.shadowBlur = 10;
        star5Path(g, scx, cy, ss + 0.5, ss * 0.46); g.fillStyle = pal.mid; g.fill(); g.restore();
      }
      var sg = g.createLinearGradient(scx, cy - ss, scx, cy + ss);
      sg.addColorStop(0, pal.hi); sg.addColorStop(.55, pal.mid); sg.addColorStop(1, pal.lo);
      g.fillStyle = sg; star5Path(g, scx, cy, ss, ss * 0.45); g.fill();
      g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 1.1; g.stroke();
    }
    return n * step - gap;
  }

  async function buildShareCard(qOrId) {
    var q = typeof qOrId === 'string' ? QUOTE_BY_ID[qOrId] : qOrId;
    if (!q) throw new Error('unknown quote');
    await ensureFonts();
    var W = 1080, H = 1400, S = 2, PAD = 82;   /* v4.12.45 · 1350 → 1400(하단 검색 한 줄) */
    var cv = document.createElement('canvas');
    cv.width = W * S; cv.height = H * S;
    var g = cv.getContext('2d');
    g.scale(S, S);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    var grade = q.grade, gm = GRADES[grade], pal = pngPalette(grade);
    var L = PAD, Rr = W - PAD, innerW = Rr - L;
    var accent = pngAccentRgb(grade);

    drawPngBackdrop(g, W, H, grade, pal);
    drawPngFrame(g, W, H, grade, pal);

    /* ── 상단 헤더 바 : [등급 배지] + [작성자/역할]  ↔  [No.001 / 060] + ★ ── */
    var HY = 88, HB = 58;
    g.font = '900 36px ' + FONT;
    var bw = Math.round(g.measureText(grade).width) + 46;
    var bgr = g.createLinearGradient(L, HY, L + bw, HY + HB);
    bgr.addColorStop(0, gm.c1); bgr.addColorStop(.55, gm.c2); bgr.addColorStop(1, gm.c3);
    roundRect(g, L, HY, bw, HB, 12);
    g.save();
    if (grade === 'SSR') { g.shadowColor = 'rgba(245,196,81,.7)'; g.shadowBlur = 26; }
    g.fillStyle = bgr; g.fill();
    g.restore();
    roundRect(g, L + 2, HY + 2, bw - 4, HB - 4, 10); g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 1.6; g.stroke();
    roundRect(g, L + 2, HY + HB - 10, bw - 4, 8, 4); g.fillStyle = 'rgba(0,0,0,.18)'; g.fill();
    g.fillStyle = gm.tx; g.font = '900 36px ' + FONT; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(grade, L + bw / 2, HY + HB / 2 + 2);
    g.textAlign = 'left'; g.textBaseline = 'alphabetic';

    var nx = L + bw + 20;
    g.fillStyle = '#fffaf0'; g.font = '900 42px ' + FONT;
    /* 이름이 너무 길면 자동 축소 */
    var nameFs = 42;
    while (nameFs > 30 && measureLine(q.author, '900 ' + nameFs + 'px ' + FONT) > (Rr - 200 - nx)) nameFs -= 2;
    g.font = '900 ' + nameFs + 'px ' + FONT;
    g.fillText(q.author, nx, HY + 38);
    g.fillStyle = '#9aa7bd'; g.font = '650 21px ' + FONT;
    var roleTxt = q.role;
    var roleMaxW = Rr - 200 - nx;
    if (measureLine(roleTxt, '650 21px ' + FONT) > roleMaxW) {
      while (roleTxt.length > 4 && measureLine(roleTxt + '…', '650 21px ' + FONT) > roleMaxW) roleTxt = roleTxt.slice(0, -1);
      roleTxt += '…';
    }
    g.fillText(roleTxt, nx, HY + 70);

    /* 오른쪽 : 도감 번호 + 등급 별 */
    g.textAlign = 'right';
    g.fillStyle = grade === 'SSR' ? '#ffe7b0' : (grade === 'SR' ? '#e2ddff' : '#d3dcea');
    g.font = '800 29px ' + FONT;
    g.fillText(quoteNoLabel(q), Rr, HY + 34);
    drawPngStars(g, Rr, HY + 58, gm.stars, grade, pal);
    g.textAlign = 'left';

    /* 구분선 */
    var sepG = g.createLinearGradient(L, 0, Rr, 0);
    var sepCol = grade === 'SSR' ? '255,231,176' : (grade === 'SR' ? '200,190,255' : '201,151,90');
    sepG.addColorStop(0, 'rgba(' + sepCol + ',0)'); sepG.addColorStop(.16, 'rgba(' + sepCol + ',.45)');
    sepG.addColorStop(.84, 'rgba(' + sepCol + ',.45)'); sepG.addColorStop(1, 'rgba(' + sepCol + ',0)');
    g.fillStyle = sepG; g.fillRect(L, 186, innerW, 1.6);

    /* ── 중앙 홀로그램 일러스트 창 ───────────────────────────────────── */
    var AY = 202, AH = 340;
    g.save(); g.translate(L, AY); g.scale(innerW / ART_W, AH / ART_H); drawArt(g, q); g.restore();
    drawArtBevel(g, L, AY, innerW, AH, 24, grade, pal);

    /* ── 핵심 명언 (균형 줄바꿈 · 자동 글자 크기) ───────────────────── */
    var Q_TOP = 556, Q_BOT = 904;
    var qMaxW = innerW - 20;
    var qSize = 0, qLH = 0, qLines = null, oLines = null, oTotalH = 0;
    var qf, totQ;
    for (qf = 74; qf >= 44; qf -= 2) {
      var qfont = '900 ' + qf + 'px ' + FONT;
      var ls2 = balanceLines(q.text, qMaxW, qfont);
      if (!ls2.length || ls2.length > 4) continue;
      if (maxLineWidth(ls2, qfont) > qMaxW) continue;
      var lh2 = Math.round(qf * 1.30);
      var tot = ls2.length * lh2;
      var ols2 = null;
      if (q.orig) {
        var ofont = '500 22px ' + FONT;
        var oc = balanceLines('“' + q.orig + '”', qMaxW - 40, ofont);
        if (oc.length <= 2 && maxLineWidth(oc, ofont) <= qMaxW - 40) { ols2 = oc; tot += 14 + oc.length * 30; }
      }
      if (tot <= (Q_BOT - Q_TOP)) { qSize = qf; qLines = ls2; qLH = lh2; oLines = ols2; oTotalH = ols2 ? (14 + ols2.length * 30) : 0; break; }
    }
    if (!qLines) {
      qSize = 44; qLH = 58; oLines = null; oTotalH = 0;
      qLines = balanceLines(q.text, qMaxW, '900 44px ' + FONT);
    }
    var qTotalH = qLines.length * qLH + oTotalH;
    var qTop = Q_TOP + Math.max(0, (Q_BOT - Q_TOP - qTotalH) / 2);
    g.textAlign = 'center';
    g.fillStyle = '#fffaf0'; g.font = '900 ' + qSize + 'px ' + FONT;
    if (grade === 'SSR') { g.save(); g.shadowColor = 'rgba(245,196,81,.26)'; g.shadowBlur = 14; }
    for (var qi = 0; qi < qLines.length; qi++) {
      g.fillText(qLines[qi], W / 2, qTop + qi * qLH + Math.round(qLH * 0.5 + qSize * 0.35));
    }
    if (grade === 'SSR') g.restore();
    if (oLines) {
      var oyTop = qTop + qLines.length * qLH + 14;
      g.fillStyle = '#8c99b0'; g.font = '500 22px ' + FONT;
      for (var oi = 0; oi < oLines.length; oi++) g.fillText(oLines[oi], W / 2, oyTop + oi * 30 + 22);
    }
    g.textAlign = 'left';

    /* ── 하단 TCG 효과/스킬 박스 : ✦ 효과 · 한 줄 해석 ─────────────────── */
    var SK_Y = 920, SK_H = 174;
    roundRect(g, L, SK_Y, innerW, SK_H, 22);
    var skg = g.createLinearGradient(0, SK_Y, 0, SK_Y + SK_H);
    skg.addColorStop(0, 'rgba(' + accent + ',.13)'); skg.addColorStop(1, 'rgba(' + accent + ',.045)');
    g.fillStyle = skg; g.fill();
    g.strokeStyle = 'rgba(' + accent + ',.42)'; g.lineWidth = 1.8; g.stroke();
    var barG = g.createLinearGradient(0, SK_Y + 22, 0, SK_Y + SK_H - 22);
    barG.addColorStop(0, pal.hi); barG.addColorStop(.5, pal.mid); barG.addColorStop(1, pal.lo);
    roundRect(g, L + 22, SK_Y + 24, 6, SK_H - 48, 3); g.fillStyle = barG; g.fill();

    sparkle(g, L + 52, SK_Y + 43, 12, pal.hi);
    g.fillStyle = grade === 'SSR' ? '#f0c35a' : (grade === 'SR' ? '#c9bcff' : '#d2a56c');
    g.font = '800 27px ' + FONT;
    g.fillText('효과 · 한 줄 해석', L + 73, SK_Y + 53);

    var tipMaxW = innerW - 52 - 44;
    var tipSize = 31, tipLines = null, ts;
    for (ts = 32; ts >= 24; ts--) {
      var tfont = '700 ' + ts + 'px ' + FONT;
      var tl = balanceLines(q.tip, tipMaxW, tfont);
      if (tl.length && tl.length <= 2 && maxLineWidth(tl, tfont) <= tipMaxW) { tipSize = ts; tipLines = tl; break; }
    }
    if (!tipLines) { tipSize = 25; tipLines = wrapPlain(q.tip, tipMaxW, '700 25px ' + FONT).slice(0, 3); }
    var tipLH = Math.round(tipSize * 1.46);
    var tipTop = SK_Y + 72 + (tipLines.length === 1 ? 22 : 0);
    g.fillStyle = '#f4ecd8'; g.font = '700 ' + tipSize + 'px ' + FONT;
    for (var ti = 0; ti < tipLines.length; ti++) {
      g.fillText(tipLines[ti], L + 52, tipTop + ti * tipLH + Math.round(tipLH * 0.5 + tipSize * 0.34));
    }

    /* ── 메타 바 : 🏷 태그 ↔ 타입 ─────────────────────────────────────── */
    var MB = 1146;
    g.font = '750 27px ' + FONT;
    var metaCol = grade === 'SSR' ? '#d9c58f' : (grade === 'SR' ? '#cfc6f5' : '#b9c7de');
    g.fillStyle = metaCol;
    var tagTxt = q.tags.map(function (t) { return '#' + t; }).join('   ');
    g.save(); g.translate(L + 12, MB - 9); g.rotate(-Math.PI / 4);
    g.strokeStyle = metaCol; g.lineWidth = 2.8; g.lineJoin = 'round';
    roundRect(g, -11, -12, 22, 24, 4); g.stroke();
    g.fillStyle = metaCol; g.beginPath(); g.arc(0, -5, 2.5, 0, Math.PI * 2); g.fill();
    g.restore();
    g.fillText(tagTxt, L + 33, MB);
    g.textAlign = 'right';
    var typeVal = kindLabelOf(q);
    g.font = '850 27px ' + FONT;
    var tvw = g.measureText(typeVal).width;
    g.fillStyle = grade === 'SSR' ? '#ffe7b0' : (grade === 'SR' ? '#e2ddff' : '#d2a56c');
    g.fillText(typeVal, Rr, MB);
    g.font = '750 27px ' + FONT;
    g.fillStyle = '#8e9bb0';
    g.fillText('타입: ', Rr - tvw - 2, MB);
    g.textAlign = 'left';

    /* ── 맨 아래 푸터 바 : 날짜 ↔ marketlive.kr(중앙)  + 아래 검색 유도 한 줄 ───────────────────────────
       v4.12.48 · 'by 닉네임' 크레딧 제거 → 그 자리 중앙에 marketlive.kr 주소를 등급별 그라데이션으로 당겨 정렬 */
    var FLY = 1212;
    var fly = g.createLinearGradient(L, 0, Rr, 0);
    fly.addColorStop(0, 'rgba(' + accent + ',0)'); fly.addColorStop(.16, 'rgba(' + accent + ',.42)');
    fly.addColorStop(.84, 'rgba(' + accent + ',.42)'); fly.addColorStop(1, 'rgba(' + accent + ',0)');
    g.fillStyle = fly; g.fillRect(L, FLY, innerW, 1.5);
    var FY = 1274;
    g.textAlign = 'left'; g.fillStyle = '#8e9bb0'; g.font = '650 24px ' + FONT;
    g.fillText(kstYmdDot() + ' · KST', L, FY);
    /* v4.12.48 · 중앙 marketlive.kr — 예전 'by 닉네임' 자리 */
    g.textAlign = 'center';
    var mg2 = g.createLinearGradient(W / 2 - 120, 0, W / 2 + 120, 0);
    if (grade === 'SSR') { mg2.addColorStop(0, '#fff3cf'); mg2.addColorStop(.5, '#f5c451'); mg2.addColorStop(1, '#d99a2b'); }
    else if (grade === 'SR') { mg2.addColorStop(0, '#f1edff'); mg2.addColorStop(.5, '#c7baff'); mg2.addColorStop(1, '#8b7bd8'); }
    else { mg2.addColorStop(0, '#eed9bb'); mg2.addColorStop(.5, '#c39a62'); mg2.addColorStop(1, '#86602f'); }
    g.fillStyle = mg2; g.font = '900 31px ' + FONT;
    g.fillText('marketlive.kr', W / 2, FY);
    /* v4.12.45 · 구글·다음 검색 유도 한 줄 — 정중앙 */
    g.textAlign = 'center'; g.fillStyle = grade === 'SSR' ? '#e3c47e' : (grade === 'SR' ? '#cfc6f5' : '#c9b18a'); g.font = '800 23px ' + FONT;
    g.fillText('🔍 구글·다음에서 "마켓라이브" 검색', W / 2, FY + 44);
    g.textAlign = 'left';

    var name = 'marketlive-quote-' + grade.toLowerCase() + '-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png';
    var text = ['🍀 오늘의 투자 명언 · ' + gm.label, '"' + q.text + '" — ' + q.author, '💡 ' + q.tip, '— marketlive.kr'].join('\n');
    return { canvas: cv, name: name, text: text };
  }


  /* ── 공유 패널 (모듈 내장 · 앱 캡모달과 z-index 충돌 없음) ── */
  async function openShare(id) {
    var q = QUOTE_BY_ID[id];
    if (!q) return;
    ui.shareOpen = true;
    els.share.hidden = false;
    els.sharePrev.innerHTML = '<div class="mlq-share-spin" aria-hidden="true"></div>';
    els.shareMeta.textContent = '공유 카드를 만드는 중…';
    els.shareBtn.disabled = true;
    els.shareCopy.disabled = true;
    els.shareSave.disabled = true;
    if (shareData && shareData.url && shareData.url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(shareData.url); } catch (_) {} }
    shareData = null;
    var out = null;
    try { out = await buildShareCard(q); } catch (_) { out = null; }
    if (!ui.shareOpen) return;
    if (!out) {
      els.sharePrev.innerHTML = '';
      els.shareMeta.textContent = '카드를 만들지 못했어요. 다시 시도해 주세요.';
      return;
    }
    var blob = await new Promise(function (res) {
      try { out.canvas.toBlob(function (b) { res(b); }, 'image/png'); } catch (_) { res(null); }
    });
    if (!ui.shareOpen) return;
    var url = blob ? URL.createObjectURL(blob) : out.canvas.toDataURL('image/png');
    shareData = { id: q.id, canvas: out.canvas, blob: blob, url: url, name: out.name, text: out.text };
    els.sharePrev.innerHTML = '';
    var img = new Image();
    img.alt = '공유 카드 미리보기';
    img.draggable = false;
    img.src = url;
    els.sharePrev.appendChild(img);
    var kb = blob ? Math.max(1, Math.round(blob.size / 1024)) : 0;
    els.shareMeta.textContent = out.canvas.width + '×' + out.canvas.height + 'px · PNG' + (kb ? ' · ' + kb + 'KB' : '');
    els.shareBtn.disabled = false;
    els.shareCopy.disabled = !(navigator.clipboard && window.ClipboardItem && blob);
    els.shareSave.disabled = false;
    els.shareBtn.textContent = navigator.share ? '📤 공유하기' : '📋 텍스트 복사';
  }

  function closeShare(silent) {
    ui.shareOpen = false;
    els.share.hidden = true;
    if (shareData && shareData.url && shareData.url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(shareData.url); } catch (_) {} }
    shareData = null;
    if (!silent) { try { els.shareBtn.focus({ preventScroll: true }); } catch (_) {} }
  }

  async function shareCurrent() {
    if (!shareData) return;
    var d = shareData;
    var file = null;
    try { if (d.blob && typeof File !== 'undefined') file = new File([d.blob], d.name, { type: 'image/png' }); } catch (_) {}
    if (!navigator.share) {
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(d.text + '\nhttps://marketlive.kr/'); toast('공유 문구를 복사했어요'); return; }
      } catch (_) {}
      toast('이 브라우저는 공유를 지원하지 않아요 · 저장을 눌러주세요');
      return;
    }
    try {
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
        await navigator.share({ files: [file], title: '🍀 오늘의 투자 명언', text: d.text });
        toast('공유 창을 열었어요');
        return;
      }
      await navigator.share({ title: '🍀 오늘의 투자 명언', text: d.text + '\nhttps://marketlive.kr/' });
    } catch (e) {
      if (e && e.name === 'AbortError') return;
      toast('공유를 열지 못했어요 · 저장을 눌러주세요');
    }
  }
  function saveCurrent() {
    if (!shareData) return;
    try {
      var a = document.createElement('a');
      a.href = shareData.url;
      a.download = shareData.name;
      a.rel = 'noopener';
      document.body.appendChild(a);
      a.click();
      a.remove();
      toast('이미지를 저장했어요');
    } catch (_) { toast('저장하지 못했어요 · 이미지를 길게 눌러 저장해 주세요'); }
  }
  async function copyCurrent() {
    if (!shareData || !shareData.blob) return;
    try {
      if (!navigator.clipboard || !window.ClipboardItem) throw new Error('no clip');
      await navigator.clipboard.write([new ClipboardItem({ 'image/png': shareData.blob })]);
      toast('이미지를 복사했어요 · 카톡에 붙여넣기 하세요');
    } catch (_) { toast('복사가 안 돼요 · 이미지 저장을 눌러 주세요'); }
  }


  /* ══════════════════════════════════════════════════════════════════════
     7) 공개 API — window.openQuoteGame() / window.MLQuoteGame
     ══════════════════════════════════════════════════════════════════════ */
  function resetState() {
    state = freshState();
    try { localStorage.removeItem(STORE_KEY); } catch (_) {}
  }
  window.openQuoteGame = function () {
    openModal();
    return window.MLQuoteGame;
  };
  window.MLQuoteGame = {
    version: VERSION,
    open: openModal,
    close: closeModal,
    isOpen: function () { return ui.open; },
    isSubOpen: function () { return !!ui.shareOpen; },
    closeSub: function () { try { closeShare(); } catch (_) {} },
    getState: function () { return loadState(); },
    resetState: resetState,
    QUOTES: QUOTES,
    GRADES: GRADES,
    STORE_KEY: STORE_KEY,
    buildShareCard: function (id) { return buildShareCard(QUOTE_BY_ID[id] || QUOTES[0]); },
    _test: {
      seededDailyId: seededDailyId,
      drawExtraQuote: drawExtraQuote,
      dailyRevealed: dailyRevealed,
      state: function () { return state; },
      ui: function () { return ui; },
      emblemOf: emblemOf,
      quoteNoLabel: quoteNoLabel,
      balanceLines: balanceLines,
      font: FONT
    }
  };
})();

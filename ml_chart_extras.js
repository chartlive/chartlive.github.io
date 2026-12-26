/*!
 * ml_chart_extras.js — 마켓라이브 차트 프로 · 독립 모듈 B (v1.0.0)
 * CONTRACT.md §2 계약: window.MLChartExtras = { version, createReplay, openSplitChart, exportAnnotatedCard, alerts }
 *
 * · 0원 · 순수 JS/CSS (외부 CDN·라이브러리·서버 호출 0건)
 * · 네이비(#0b1220)+골드(#d4af5f) · 한국식 빨강 상승(#f6465d)/파랑 하락(#2f7cf6)
 *   (사이트 :root 의 --up / --down 색이 있으면 그 색을 따라가요 — data-colors="global" 호환)
 * · 스타일은 <style id="ml-chart-extras-css"> 한 번만 자동 주입
 * · 390px 모바일 터치 32~36px + env(safe-area-inset-bottom/top) 반영
 *
 * 코어 통합 예시 (projects/chartlive-site/app.js):
 *   const E = window.MLChartExtras;
 *   const replay = E.createReplay({ getCandles: () => CH.candles, onFrame: (cs) => { CH.candles = cs; drawChart(); }, onExit: () => { CH.candles = full; drawChart(); }, mountEl: $('#chartWrap') });
 *   replay.start(차트에서_고른_봉_인덱스);
 *   E.openSplitChart({ leftItem: CH.item, rightItem: 관심종목, fetchCandles: fetchChartCandles, fmtPrice: chartPrice, itemsList: chartItems, onClose: () => {} });
 *   const card = E.exportAnnotatedCard({ chartCanvas: $('#chartCanvas'), item: CH.item, priceText: chartPrice(CH.item, last.c), changeText: '▲ 1.23%', tf: CH.range, indLabels: ['MA 20', 'RSI 14'], drawCount: CH.drawList.length, srcLabel: '네이버금융' });
 *   card.openPreview();   // 공유/다운로드/닫기 모달 (card.download() 는 바로 저장)
 *   E.alerts.openModal({ item: CH.item, curPrice: last.c });   // 등록 후, 시세 갱신 때마다 E.alerts.checkQuotes({ [item.id]: price })
 *
 * 테스트: node scratch_chart_pro/test_extras.mjs  (100% PASS) · 구문 검사: node --check scratch_chart_pro/ml_chart_extras.js
 */
(function (root) {
  'use strict';

  const VERSION = '1.0.0';
  const STYLE_ID = 'ml-chart-extras-css';
  const ALERT_KEY = 'ml.alerts.1';

  const NAVY = '#0b1220';
  const NAVY_2 = '#101a2e';
  const NAVY_3 = '#0a101c';
  const GOLD = '#d4af5f';
  const GOLD_HI = '#f0d490';
  const UP_KR = '#f6465d';
  const DOWN_KR = '#2f7cf6';
  const TX = '#e8edf7';
  const TX_2 = '#a6b2c5';
  const TX_3 = '#7b8799';
  const FLAT = '#8b95a7';

  const UI_FONT = '"Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", -apple-system, BlinkMacSystemFont, sans-serif';
  const PANEL_FONT = 'Pretendard, -apple-system, sans-serif';
  const CARD_FONT = '"Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif';

  /* ──────────────────────────────────────────────────────────────
     0. 작은 도우미들
     ────────────────────────────────────────────────────────────── */
  function isFn(v) { return typeof v === 'function'; }
  function isNum(v) { return typeof v === 'number' && isFinite(v); }
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function pad2(n) { return n < 10 ? '0' + n : '' + n; }
  function docOrNull() { return (root.document && root.document.createElement) ? root.document : null; }
  function warn(msg, err) {
    try { if (root.console && isFn(root.console.warn)) root.console.warn('[MLChartExtras] ' + msg, err || ''); } catch (e) {}
  }
  function unref(t) { if (t && typeof t.unref === 'function') { try { t.unref(); } catch (e) {} } }

  function fmtNum(v, dp) {
    const n = Number(v);
    if (!isFinite(n)) return '–';
    const d = (dp == null) ? 4 : dp;
    try {
      return n.toLocaleString('ko-KR', { maximumFractionDigits: d, minimumFractionDigits: 0 });
    } catch (e) {
      const k = Math.round(n * Math.pow(10, d)) / Math.pow(10, d);
      return String(k).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    }
  }
  function fmtStamp(ts) {
    const d = new Date(ts);
    return d.getFullYear() + '.' + pad2(d.getMonth() + 1) + '.' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }
  function fmtMD(ts) { const d = new Date(ts); return pad2(d.getMonth() + 1) + '.' + pad2(d.getDate()); }
  function fmtHM(ts) { const d = new Date(ts); return pad2(d.getHours()) + ':' + pad2(d.getMinutes()); }
  function fmtMDHM(ts) { return fmtMD(ts) + ' ' + fmtHM(ts); }

  /* 종목(item)에서 이름·id 꺼내기 — 사이트 item 은 { id, ko, en, key ... } 형식 */
  function itemName(item) {
    if (item == null) return '';
    if (typeof item === 'string' || typeof item === 'number') return String(item);
    const v = item.ko || item.name || item.label || item.title || item.en || item.id || item.key || '';
    return String(v);
  }
  function itemId(item) {
    if (item == null) return '';
    if (typeof item === 'string' || typeof item === 'number') return String(item);
    const v = item.id != null ? item.id : (item.key != null ? item.key : (item.code != null ? item.code : (item.symbol != null ? item.symbol : (item.name != null ? item.name : item.ko))));
    return v == null ? '' : String(v);
  }

  function withAlpha(col, a) {
    const s = col == null ? '' : String(col).trim();
    if (s.charAt(0) === '#') {
      let h = s.slice(1);
      if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
      if (h.length >= 6) {
        const r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16);
        if (isFinite(r) && isFinite(g) && isFinite(b)) return 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')';
      }
    }
    if (s.indexOf('rgb') === 0) {
      const m = s.match(/^rgba?\(([^)]+)\)$/);
      if (m) { const p = m[1].split(','); return 'rgba(' + p[0].trim() + ',' + p[1].trim() + ',' + p[2].trim() + ',' + a + ')'; }
    }
    return s || ('rgba(255,255,255,' + a + ')');
  }

  function cssVar(name, fallback) {
    try {
      if (isFn(root.getComputedStyle) && root.document && root.document.documentElement) {
        const v = root.getComputedStyle(root.document.documentElement).getPropertyValue(name);
        if (v && String(v).trim()) return String(v).trim();
      }
    } catch (e) {}
    return fallback;
  }
  /* 그리기 팔레트 — 사이트 테마 색(--up/--down)을 따라간다 */
  function palette() {
    return {
      navy: NAVY, navy2: NAVY_2, navy3: NAVY_3, gold: GOLD, goldHi: GOLD_HI,
      up: cssVar('--up', UP_KR), down: cssVar('--down', DOWN_KR),
      flat: FLAT, tx: TX, tx2: TX_2, tx3: TX_3,
      grid: 'rgba(255,255,255,.055)', gridV: 'rgba(255,255,255,.04)'
    };
  }

  /* ──────────────────────────────────────────────────────────────
     1. CSS (한 번만 주입)
     ────────────────────────────────────────────────────────────── */
  const CSS = [
    /* ── ① 바 리플레이 바 ── */
    '.mlx-rp{position:absolute;left:50%;bottom:calc(10px + env(safe-area-inset-bottom));transform:translateX(-50%);z-index:100020;box-sizing:border-box;width:min(560px,calc(100% - 16px));display:flex;flex-direction:column;gap:7px;padding:8px 10px 10px;border-radius:16px;border:1px solid rgba(212,175,95,.55);background:linear-gradient(180deg,rgba(14,23,41,.97),rgba(9,15,28,.97));box-shadow:0 12px 34px rgba(0,0,0,.55),inset 0 1px 0 rgba(255,255,255,.04);color:#e8edf7;font-family:' + UI_FONT + ';user-select:none;-webkit-user-select:none;-webkit-tap-highlight-color:transparent}',
    '.mlx-rp.is-fixed{position:fixed}',
    '.mlx-rp *{box-sizing:border-box}',
    '.mlx-rp-row{display:flex;align-items:center;justify-content:center;gap:6px;flex-wrap:wrap}',
    '.mlx-rp button{font-family:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent;touch-action:manipulation;appearance:none;-webkit-appearance:none;margin:0}',
    '.mlx-rp-btn{height:36px;padding:0 12px;border-radius:10px;border:1px solid rgba(212,175,95,.34);background:rgba(212,175,95,.09);color:#f3e7cb;font-size:13.5px;font-weight:750;line-height:1;white-space:nowrap;letter-spacing:-.01em}',
    '.mlx-rp-btn:active{transform:scale(.96)}',
    '.mlx-rp-btn.mlx-rp-play{min-width:98px;border-color:#e6c678;background:linear-gradient(180deg,#eed28a,#cfa64e);color:#0b1220;font-weight:800}',
    '.mlx-rp-btn.mlx-rp-close{color:#ff9aa6;border-color:rgba(246,70,93,.45);background:rgba(246,70,93,.1)}',
    '.mlx-rp-sp{height:32px;min-width:46px;padding:0 10px;border-radius:9px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:#b9c4d6;font-size:12.5px;font-weight:800;line-height:1;font-variant-numeric:tabular-nums}',
    '.mlx-rp-sp.on{background:#d4af5f;border-color:#d4af5f;color:#0b1220}',
    '.mlx-rp-btn.mlx-rp-pick{height:32px;padding:0 10px;font-size:12.5px;border-radius:9px}',
    '.mlx-rp-btn.mlx-rp-pick.on{background:#d4af5f;border-color:#d4af5f;color:#0b1220}',
    '.mlx-rp-sl{flex-wrap:nowrap;gap:8px}',
    '.mlx-rp-pos{flex:none;min-width:76px;text-align:center;font-size:12.5px;font-weight:800;color:#e9cd8b;font-variant-numeric:tabular-nums;letter-spacing:.01em}',
    '.mlx-rp-range{flex:1;min-width:0;width:100%;height:32px;margin:0;accent-color:#d4af5f;background:transparent;cursor:pointer;touch-action:pan-x}',

    /* ── ② 2분할 멀티차트 ── */
    '.mlx-split{position:fixed;inset:0;z-index:100010;display:flex;flex-direction:column;background:#070c15;color:#e8edf7;font-family:' + UI_FONT + ';-webkit-tap-highlight-color:transparent}',
    '.mlx-split *{box-sizing:border-box}',
    '.mlx-split-top{flex:none;display:flex;align-items:center;gap:8px;padding:8px 10px;padding-top:calc(8px + env(safe-area-inset-top));background:#0b1220;border-bottom:1px solid rgba(212,175,95,.35)}',
    '.mlx-split-title{font-size:14.5px;font-weight:800;color:#f0d490;letter-spacing:-.01em;white-space:nowrap;margin-right:auto;overflow:hidden;text-overflow:ellipsis}',
    '.mlx-split-top button{font-family:inherit;cursor:pointer;appearance:none;-webkit-appearance:none;min-height:36px;padding:0 12px;border-radius:10px;border:1px solid rgba(212,175,95,.4);background:rgba(212,175,95,.1);color:#f3e7cb;font-size:13px;font-weight:800;line-height:1;white-space:nowrap;touch-action:manipulation;-webkit-tap-highlight-color:transparent}',
    '.mlx-split-sync.on{background:#d4af5f;border-color:#d4af5f;color:#0b1220}',
    '.mlx-split-top .mlx-split-close{color:#ff9aa6;border-color:rgba(246,70,93,.45);background:rgba(246,70,93,.1)}',
    '.mlx-split-tip{display:none;flex:none;padding:7px 12px;font-size:12.5px;font-weight:700;color:#f0d490;background:rgba(212,175,95,.09);border-bottom:1px solid rgba(212,175,95,.22);text-align:center;letter-spacing:-.01em}',
    '.mlx-split.is-vertical .mlx-split-tip{display:block}',
    '.mlx-split-grid{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:8px;padding-bottom:calc(8px + env(safe-area-inset-bottom))}',
    '.mlx-split.is-vertical .mlx-split-grid{grid-template-columns:1fr;grid-template-rows:1fr 1fr}',
    '.mlx-sp-panel{display:flex;flex-direction:column;min-width:0;min-height:0;background:#0b1220;border:1px solid rgba(212,175,95,.45);border-radius:12px;overflow:hidden;box-shadow:0 0 0 1px rgba(212,175,95,.06) inset}',
    '.mlx-sp-hd{flex:none;display:flex;align-items:center;gap:6px;padding:6px 8px;border-bottom:1px solid rgba(255,255,255,.06);min-height:46px}',
    '.mlx-sp-sel{flex:1;min-width:0;height:34px;padding:0 8px;border-radius:9px;border:1px solid rgba(212,175,95,.35);background:#111a2c;color:#eef2f9;font-family:inherit;font-size:13px;font-weight:750}',
    '.mlx-sp-tfs{flex:none;display:flex;gap:3px}',
    '.mlx-sp-tf{height:34px;min-width:38px;padding:0 7px;border-radius:8px;border:1px solid rgba(255,255,255,.1);background:rgba(255,255,255,.03);color:#a6b2c5;font-family:inherit;font-size:12px;font-weight:800;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent}',
    '.mlx-sp-tf.on{background:#d4af5f;border-color:#d4af5f;color:#0b1220}',
    '.mlx-sp-ohlc{flex:none;display:flex;align-items:center;gap:4px;padding:0 8px;height:24px;font-size:10.5px;font-weight:650;color:#8b97ab;white-space:nowrap;overflow:hidden;font-variant-numeric:tabular-nums;letter-spacing:-.01em}',
    '.mlx-sp-ohlc-l{flex:1;min-width:0;display:flex;align-items:center;gap:3px;overflow:hidden;white-space:nowrap}',
    '.mlx-sp-ohlc .mlx-o-l{color:#6f7b8f;font-weight:700}',
    '.mlx-sp-ohlc b{font-weight:750}',
    '.mlx-sp-px{flex:none;font-weight:800}',
    '.mlx-sp-ohlc .up,.mlx-sp-px.up{color:var(--up,#f6465d)}',
    '.mlx-sp-ohlc .down,.mlx-sp-px.down{color:var(--down,#2f7cf6)}',
    '.mlx-sp-ohlc .flat,.mlx-sp-px.flat{color:#a6b2c5}',
    '.mlx-sp-wrap{position:relative;flex:1;min-height:0;background:#0b1220}',
    '.mlx-sp-cv{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:crosshair}',
    '.mlx-sp-msg{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;padding:16px;text-align:center;font-size:13px;font-weight:700;color:#9aa6b8;background:rgba(11,18,32,.72)}',
    '.mlx-sp-msg[hidden]{display:none}',
    '.mlx-sp-retry{height:36px;padding:0 14px;border-radius:10px;border:1px solid #d4af5f;background:rgba(212,175,95,.15);color:#f0d490;font-family:inherit;font-weight:800;font-size:13px;cursor:pointer}',

    /* ── ④ 공통 오버레이(시트) · 알림 모달 ── */
    '.mlx-ov{position:fixed;inset:0;z-index:100040;display:flex;align-items:flex-end;justify-content:center;background:rgba(3,7,14,.72);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);font-family:' + UI_FONT + ';color:#e8edf7}',
    '.mlx-ov *{box-sizing:border-box}',
    '@media (min-width:560px){.mlx-ov{align-items:center;padding:20px}}',
    '.mlx-sheet{width:min(540px,100%);max-height:min(88vh,800px);display:flex;flex-direction:column;background:linear-gradient(180deg,#0e1729,#0b1220);border:1px solid rgba(212,175,95,.55);border-radius:20px 20px 0 0;box-shadow:0 -12px 40px rgba(0,0,0,.5);overflow:hidden;padding-bottom:env(safe-area-inset-bottom)}',
    '@media (min-width:560px){.mlx-sheet{border-radius:20px;padding-bottom:0}}',
    '.mlx-sh-hd{flex:none;display:flex;align-items:center;gap:8px;padding:12px 14px;border-bottom:1px solid rgba(212,175,95,.22)}',
    '.mlx-sh-title{font-size:16px;font-weight:800;color:#f0d490;letter-spacing:-.01em;margin-right:auto}',
    '.mlx-sh-count{font-size:12px;font-weight:800;color:#0b1220;background:#d4af5f;border-radius:99px;padding:2px 8px;font-variant-numeric:tabular-nums}',
    '.mlx-x{flex:none;width:36px;height:36px;border-radius:10px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.04);color:#c8d2e2;font-family:inherit;font-size:15px;font-weight:800;cursor:pointer;line-height:1;touch-action:manipulation}',
    '.mlx-sh-bd{flex:1;min-height:0;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:12px 14px 16px;display:flex;flex-direction:column;gap:10px}',
    '.mlx-note{font-size:12px;line-height:1.45;color:#93a0b4;background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:8px 10px}',
    '.mlx-perm{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12px;line-height:1.4;color:#c3cddd}',
    '.mlx-perm.ok{color:#e9cd8b}',
    '.mlx-perm-btn{height:34px;padding:0 12px;border-radius:9px;border:1px solid #d4af5f;background:rgba(212,175,95,.14);color:#f0d490;font-family:inherit;font-size:12.5px;font-weight:800;cursor:pointer;touch-action:manipulation}',
    '.mlx-form{display:flex;flex-direction:column;gap:8px;background:rgba(255,255,255,.03);border:1px solid rgba(212,175,95,.22);border-radius:14px;padding:12px}',
    '.mlx-form-hd{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}',
    '.mlx-form-name{font-size:14.5px;font-weight:800;color:#fff}',
    '.mlx-form-cur{font-size:12px;font-weight:700;color:#e9cd8b}',
    '.mlx-seg{display:flex;gap:6px}',
    '.mlx-dir{flex:1;height:38px;border-radius:10px;border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.03);color:#a6b2c5;font-family:inherit;font-size:13px;font-weight:800;cursor:pointer;touch-action:manipulation}',
    '.mlx-dir.on{background:#d4af5f;border-color:#d4af5f;color:#0b1220}',
    '.mlx-field{display:flex;flex-direction:column;gap:4px;font-size:12px;font-weight:700;color:#93a0b4}',
    '.mlx-inp{height:42px;padding:0 12px;border-radius:10px;border:1px solid rgba(255,255,255,.14);background:#0a101c;color:#eef2f9;font-family:inherit;font-size:15px;font-weight:650;width:100%;box-sizing:border-box;outline:none;-webkit-appearance:none;appearance:none}',
    '.mlx-inp:focus{border-color:#d4af5f;box-shadow:0 0 0 2px rgba(212,175,95,.2)}',
    '.mlx-inp::placeholder{color:#5f6c80}',
    '.mlx-err{font-size:12px;font-weight:750;color:#ff9aa6;line-height:1.4}',
    '.mlx-err:empty{display:none}',
    '.mlx-add{height:42px;border-radius:11px;border:1px solid #e6c678;background:linear-gradient(180deg,#eed28a,#cfa64e);color:#0b1220;font-family:inherit;font-size:14px;font-weight:800;cursor:pointer;touch-action:manipulation}',
    '.mlx-add:active{transform:scale(.985)}',
    '.mlx-list-hd{display:flex;align-items:center;gap:6px;font-size:12.5px;font-weight:800;color:#c3cddd;margin-top:2px}',
    '.mlx-list{display:flex;flex-direction:column;gap:8px}',
    '.mlx-empty{font-size:12.5px;line-height:1.5;color:#8b97ab;text-align:center;padding:14px 8px;border:1px dashed rgba(255,255,255,.12);border-radius:12px}',
    '.mlx-item{display:flex;align-items:center;gap:10px;padding:10px 10px;border-radius:12px;border:1px solid rgba(255,255,255,.08);background:rgba(255,255,255,.03)}',
    '.mlx-item.is-off{opacity:.72}',
    '.mlx-sw{flex:none;width:48px;height:32px;border-radius:99px;border:1px solid rgba(255,255,255,.16);background:rgba(255,255,255,.06);position:relative;cursor:pointer;padding:0;touch-action:manipulation}',
    '.mlx-sw-k{position:absolute;top:2px;left:2px;width:26px;height:26px;border-radius:50%;background:#7b8799;display:block;transition:left .15s,background .15s}',
    '.mlx-sw.on{background:rgba(212,175,95,.28);border-color:#d4af5f}',
    '.mlx-sw.on .mlx-sw-k{left:18px;background:#f0d490}',
    '.mlx-item-main{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}',
    '.mlx-item-top{display:flex;align-items:center;gap:6px;flex-wrap:wrap}',
    '.mlx-item-name{font-size:13.5px;font-weight:800;color:#eef2f9}',
    '.mlx-cond{font-size:12.5px;font-weight:800;font-variant-numeric:tabular-nums}',
    '.mlx-cond.up{color:var(--up,#f6465d)}',
    '.mlx-cond.down{color:var(--down,#2f7cf6)}',
    '.mlx-item-sub{font-size:11.5px;font-weight:650;color:#8b97ab;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}',
    '.mlx-del{flex:none;height:36px;padding:0 10px;border-radius:9px;border:1px solid rgba(246,70,93,.35);background:rgba(246,70,93,.08);color:#ff9aa6;font-family:inherit;font-size:12px;font-weight:800;cursor:pointer;touch-action:manipulation}',

    /* ── ③ 공유 카드 미리보기 ── */
    '.mlx-prev{width:min(560px,100%);max-height:92vh;display:flex;flex-direction:column;gap:10px;background:#0b1220;border:1px solid rgba(212,175,95,.55);border-radius:20px 20px 0 0;padding:12px 12px calc(12px + env(safe-area-inset-bottom));box-shadow:0 -12px 40px rgba(0,0,0,.5)}',
    '@media (min-width:560px){.mlx-prev{border-radius:20px;padding-bottom:12px}}',
    '.mlx-prev-hd{display:flex;align-items:center;gap:8px}',
    '.mlx-prev-title{font-size:15px;font-weight:800;color:#f0d490;margin-right:auto;letter-spacing:-.01em}',
    '.mlx-prev-img{display:block;width:100%;height:auto;max-height:58vh;object-fit:contain;border-radius:12px;border:1px solid rgba(212,175,95,.3);background:#070c15}',
    '.mlx-prev-hint{font-size:12px;color:#93a0b4;text-align:center;line-height:1.45}',
    '.mlx-prev-btns{display:flex;gap:8px}',
    '.mlx-prev-btns button{flex:1;height:44px;border-radius:12px;font-family:inherit;font-size:14px;font-weight:800;cursor:pointer;touch-action:manipulation}',
    '.mlx-prev-share{border:1px solid #e6c678;background:linear-gradient(180deg,#eed28a,#cfa64e);color:#0b1220}',
    '.mlx-prev-dl{border:1px solid rgba(212,175,95,.5);background:rgba(212,175,95,.12);color:#f3e7cb}',
    '.mlx-prev-close{border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.04);color:#c8d2e2}',

    /* ── 골드 토스트 ── */
    '.mlx-toast{position:fixed;left:50%;bottom:calc(20px + env(safe-area-inset-bottom));transform:translate(-50%,16px);z-index:100060;max-width:calc(100% - 24px);padding:11px 16px;border-radius:14px;border:1px solid #d4af5f;background:linear-gradient(180deg,#1c2740,#0e1729);color:#f6e6bb;font-size:13.5px;font-weight:750;line-height:1.4;box-shadow:0 14px 34px rgba(0,0,0,.55),0 0 0 1px rgba(212,175,95,.15);opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;font-family:' + UI_FONT + ';text-align:center;box-sizing:border-box}',
    '.mlx-toast.on{opacity:1;transform:translate(-50%,0)}'
  ].join('\n');

  function ensureCss() {
    const doc = docOrNull();
    if (!doc) return null;
    let s = null;
    try { s = doc.getElementById(STYLE_ID); } catch (e) {}
    if (s) return s;
    s = doc.createElement('style');
    s.id = STYLE_ID;
    s.textContent = CSS;
    const host = doc.head || doc.documentElement || doc.body;
    if (host) host.appendChild(s);
    return s;
  }

  /* ──────────────────────────────────────────────────────────────
     2. DOM 헬퍼 (가짜 DOM 테스트에서도 그대로 동작하도록 textContent 중심)
     ────────────────────────────────────────────────────────────── */
  function el(tag, props, kids) {
    const doc = root.document;
    const node = doc.createElement(tag);
    if (props) {
      for (const k in props) {
        if (!Object.prototype.hasOwnProperty.call(props, k)) continue;
        const v = props[k];
        if (v == null || v === false) continue;
        if (k === 'class') node.className = v;
        else if (k === 'text') node.textContent = v;
        else if (k === 'id') node.id = v;
        else if (k === 'dataset') { for (const dk in v) { if (v[dk] != null) node.dataset[dk] = v[dk]; } }
        else if (k === 'style' && typeof v === 'object') { for (const sk in v) node.style[sk] = v[sk]; }
        else if (k.slice(0, 2) === 'on' && isFn(v)) node.addEventListener(k.slice(2).toLowerCase(), v);
        else if (v === true) node.setAttribute(k, '');
        else node.setAttribute(k, String(v));
      }
    }
    if (kids != null) appendKids(node, kids);
    return node;
  }
  function appendKids(node, kids) {
    if (kids == null) return node;
    const arr = Array.isArray(kids) ? kids : [kids];
    for (let i = 0; i < arr.length; i++) {
      const k = arr[i];
      if (k == null || k === false) continue;
      node.appendChild((typeof k === 'string' || typeof k === 'number') ? root.document.createTextNode(String(k)) : k);
    }
    return node;
  }
  function clearChildren(node) {
    if (!node) return;
    while (node.firstChild) node.removeChild(node.firstChild);
  }
  function onKeyEscape(handler) {
    const doc = root.document;
    if (!doc || !isFn(doc.addEventListener)) return function () {};
    const fn = function (e) { if (e && (e.key === 'Escape' || e.key === 'Esc' || e.keyCode === 27)) { try { e.preventDefault(); } catch (_) {} handler(); } };
    doc.addEventListener('keydown', fn);
    return function () { try { doc.removeEventListener('keydown', fn); } catch (_) {} };
  }

  /* ──────────────────────────────────────────────────────────────
     3. 공용 토스트 (골드)
     ────────────────────────────────────────────────────────────── */
  let toastEl = null, toastTimer = null;
  function showToast(msg, ms) {
    const doc = docOrNull();
    if (!doc || !doc.body) return null;
    ensureCss();
    if (!toastEl || !toastEl.parentNode) {
      toastEl = el('div', { class: 'mlx-toast', id: 'mlx-toast', role: 'status', 'aria-live': 'polite' });
      doc.body.appendChild(toastEl);
    }
    toastEl.textContent = msg;
    if (toastEl.classList) toastEl.classList.add('on');
    if (toastTimer != null) { try { root.clearTimeout(toastTimer); } catch (e) {} }
    toastTimer = root.setTimeout(function () {
      toastTimer = null;
      try { if (toastEl && toastEl.classList) toastEl.classList.remove('on'); } catch (e) {}
    }, (isNum(ms) && ms > 0) ? ms : 3200);
    unref(toastTimer);
    return toastEl;
  }

  /* ──────────────────────────────────────────────────────────────
     4. ① 바 리플레이  createReplay({ getCandles, onFrame, onExit, mountEl })
     ────────────────────────────────────────────────────────────── */
  const REPLAY_BASE_MS = 600;      /* 1x = 600ms / 1봉 */
  const REPLAY_MIN_MS = 20;
  const REPLAY_MAX_MS = 60000;
  const REPLAY_SPEEDS = [
    { label: '0.5x', mult: 0.5 },
    { label: '1x', mult: 1 },
    { label: '2x', mult: 2 },
    { label: '4x', mult: 4 }
  ];
  function replaySpeedMs(mult) { return Math.round(REPLAY_BASE_MS / mult); }

  /* 시작점을 안 주면: 뒤쪽 30%(5~80봉)를 숨긴 자리에서 시작 */
  function defaultStart(total) {
    const hide = clamp(Math.round(total * 0.3), 5, 80);
    return Math.max(0, total - 1 - Math.min(hide, Math.max(0, total - 2)));
  }

  function createReplay(opts) {
    if (!opts || typeof opts !== 'object') throw new TypeError('createReplay: options 객체가 필요해요');
    if (!isFn(opts.getCandles)) throw new TypeError('createReplay: getCandles 함수가 필요해요');
    const getCandles = opts.getCandles;
    const onFrame = isFn(opts.onFrame) ? opts.onFrame : function () {};
    const onExit = isFn(opts.onExit) ? opts.onExit : null;
    const mountEl = opts.mountEl || null;
    const setT = isFn(opts.setTimeout) ? opts.setTimeout : function (fn, ms) { return root.setTimeout(fn, ms); };
    const clearT = isFn(opts.clearTimeout) ? opts.clearTimeout : function (id) { return root.clearTimeout(id); };

    const st = { active: false, playing: false, picking: false, ended: false, idx: 0, startIdx: 0, total: 0, speedMs: REPLAY_BASE_MS, candles: null };
    let bar = null, refs = null, timerId = null;

    function clearTimer() {
      if (timerId != null) { try { clearT(timerId); } catch (e) {} timerId = null; }
    }
    /* 지금까지의 봉만 잘라 onFrame 으로 넘긴다 — 미래 봉 누출 0 (매 프레임 새 배열) */
    function emit() {
      if (!st.candles) return;
      const vis = st.candles.slice(0, st.idx + 1);
      try { onFrame(vis, st.idx, st.total); } catch (err) { warn('replay onFrame 오류', err); }
    }

    function buildBar() {
      const speedBtns = REPLAY_SPEEDS.map(function (sp) {
        const b = el('button', { type: 'button', class: 'mlx-rp-sp', 'data-sp': sp.label, 'aria-pressed': 'false', text: sp.label });
        b.addEventListener('click', function () { setSpeed(replaySpeedMs(sp.mult)); });
        return b;
      });
      const back = el('button', { type: 'button', class: 'mlx-rp-btn mlx-rp-back', 'aria-label': '한 봉 뒤로', text: '◀ 1봉' });
      const playB = el('button', { type: 'button', class: 'mlx-rp-btn mlx-rp-play', 'aria-label': '재생', 'aria-pressed': 'false', text: '▶ 재생' });
      const fwd = el('button', { type: 'button', class: 'mlx-rp-btn mlx-rp-fwd', 'aria-label': '한 봉 앞으로', text: '1봉 ▶' });
      const closeB = el('button', { type: 'button', class: 'mlx-rp-btn mlx-rp-close', 'aria-label': '리플레이 종료', text: '종료' });
      const pickB = el('button', { type: 'button', class: 'mlx-rp-btn mlx-rp-pick', 'aria-label': '시작점 찍기', 'aria-pressed': 'false', text: '📍 시작점 찍기' });
      const pos = el('span', { class: 'mlx-rp-pos', text: '0 / 0' });
      const range = el('input', { type: 'range', class: 'mlx-rp-range', min: '0', max: '0', step: '1', 'aria-label': '재생 위치' });
      range.value = '0';
      const r1 = el('div', { class: 'mlx-rp-row' }, [back, playB, fwd, closeB]);
      const r2 = el('div', { class: 'mlx-rp-row' }, speedBtns.concat([pickB]));
      const r3 = el('div', { class: 'mlx-rp-row mlx-rp-sl' }, [pos, range]);
      const box = el('div', { class: 'mlx-rp' + (mountEl ? '' : ' is-fixed'), role: 'group', 'aria-label': '바 리플레이' }, [r1, r2, r3]);

      back.addEventListener('click', function () { step(-1); });
      fwd.addEventListener('click', function () { step(1); });
      playB.addEventListener('click', function () { if (st.playing) pause(); else play(); });
      closeB.addEventListener('click', function () { stop(); });
      pickB.addEventListener('click', function () { togglePick(); });
      range.addEventListener('input', onSlider);
      /* 바 위의 터치는 차트(십자선·작도)로 전파되지 않게 */
      box.addEventListener('pointerdown', function (e) { if (e && e.stopPropagation) e.stopPropagation(); });
      box.addEventListener('click', function (e) { if (e && e.stopPropagation) e.stopPropagation(); });

      refs = { bar: box, back: back, play: playB, fwd: fwd, close: closeB, pick: pickB, pos: pos, range: range, speeds: speedBtns };
      return box;
    }

    function attachBar() {
      const doc = docOrNull();
      if (!doc) return;
      ensureCss();
      if (mountEl && isFn(mountEl.appendChild)) {
        let pos = '';
        try { pos = isFn(root.getComputedStyle) ? root.getComputedStyle(mountEl).position : (mountEl.style ? mountEl.style.position : ''); } catch (e) {}
        if (!pos || pos === 'static') { try { mountEl.style.position = 'relative'; } catch (e) {} }
        mountEl.appendChild(bar);
      } else if (doc.body) {
        doc.body.appendChild(bar);
      }
    }

    function updateUI() {
      if (!bar || !refs) return;
      refs.play.textContent = st.playing ? '⏸ 일시정지' : '▶ 재생';
      refs.play.setAttribute('aria-pressed', st.playing ? 'true' : 'false');
      refs.play.setAttribute('aria-label', st.playing ? '일시정지' : '재생');
      for (let i = 0; i < refs.speeds.length; i++) {
        const sp = REPLAY_SPEEDS[i];
        const on = replaySpeedMs(sp.mult) === st.speedMs;
        const b = refs.speeds[i];
        if (on) { b.classList.add('on'); b.setAttribute('aria-pressed', 'true'); }
        else { b.classList.remove('on'); b.setAttribute('aria-pressed', 'false'); }
      }
      if (st.picking) { refs.pick.classList.add('on'); refs.pick.textContent = '✅ 여기서 시작'; refs.pick.setAttribute('aria-pressed', 'true'); }
      else { refs.pick.classList.remove('on'); refs.pick.textContent = '📍 시작점 찍기'; refs.pick.setAttribute('aria-pressed', 'false'); }
      const maxV = Math.max(0, st.total - 1);
      refs.range.setAttribute('min', '0');
      refs.range.setAttribute('max', String(maxV));
      refs.range.value = String(clamp(st.idx, 0, maxV));
      refs.pos.textContent = (st.picking ? '시작점 ' : '') + (st.idx + 1) + ' / ' + st.total;
    }

    function schedule() {
      clearTimer();
      const id = setT(tick, clamp(st.speedMs, REPLAY_MIN_MS, REPLAY_MAX_MS));
      timerId = (id === undefined) ? null : id;
      unref(id);
    }
    function tick() {
      timerId = null;
      if (!st.active || !st.playing) return;
      if (st.idx < st.total - 1) {
        st.idx += 1;
        st.ended = st.idx >= st.total - 1;
        emit();
        if (st.ended) { st.playing = false; updateUI(); return; }
        updateUI();
        schedule();
      } else {
        st.playing = false; st.ended = true; updateUI();
      }
    }

    /* start(startIdx) — startIdx 봉까지 보여주고 멈춘 상태로 리플레이 시작 */
    function start(startIdx) {
      let src = null;
      try { src = getCandles(); } catch (err) { warn('replay getCandles 오류', err); src = null; }
      const arr = Array.isArray(src) ? src.slice() : [];
      if (arr.length < 2) return false;
      st.candles = arr;
      st.total = arr.length;
      let s;
      if (startIdx === undefined || startIdx === null || startIdx === '') s = defaultStart(arr.length);
      else { const n = Number(startIdx); s = isFinite(n) ? n : defaultStart(arr.length); }
      s = Math.floor(clamp(s, 0, arr.length - 1));
      st.startIdx = s; st.idx = s; st.ended = (s >= arr.length - 1);
      st.active = true; st.playing = false; st.picking = false;
      clearTimer();
      if (!bar) { bar = buildBar(); attachBar(); }
      updateUI();
      emit();
      return true;
    }

    /* play() — 재생 시작. 이미 끝(마지막 봉)이면 false */
    function play() {
      if (!st.active) return false;
      if (st.picking) { st.picking = false; st.startIdx = st.idx; st.ended = st.idx >= st.total - 1; }
      if (st.idx >= st.total - 1) { st.playing = false; st.ended = true; updateUI(); return false; }
      st.ended = false;
      st.playing = true;
      schedule();
      updateUI();
      return true;
    }
    function pause() {
      clearTimer();
      if (st.playing) st.playing = false;
      updateUI();
      return getState();
    }

    /* step(n) — n봉 이동(기본 +1, 음수면 뒤로). 수동 이동은 재생을 멈춘다 */
    function step(n) {
      if (!st.active) return null;
      clearTimer(); st.playing = false;
      if (st.picking) { st.picking = false; st.startIdx = st.idx; }
      let d;
      if (n === undefined || n === null || n === '') d = 1;
      else { d = Math.trunc(Number(n)); if (!isFinite(d)) d = 1; }
      const next = clamp(st.idx + d, 0, st.total - 1);
      if (next !== st.idx) {
        st.idx = next;
        st.ended = st.idx >= st.total - 1;
        emit();
      }
      updateUI();
      return getState();
    }

    function setSpeed(ms) {
      let v = Number(ms);
      if (!isFinite(v) || v <= 0) v = REPLAY_BASE_MS;
      st.speedMs = clamp(Math.round(v), REPLAY_MIN_MS, REPLAY_MAX_MS);
      if (st.active && st.playing) schedule();
      updateUI();
      return getState();
    }

    function togglePick() {
      if (!st.active) return false;
      if (!st.picking) {
        clearTimer(); st.playing = false;
        st.picking = true;
      } else {
        st.picking = false;
        st.startIdx = st.idx;
        st.ended = st.idx >= st.total - 1;
      }
      updateUI();
      return st.picking;
    }

    function onSlider() {
      if (!st.active || !refs) return;
      const raw = Number(refs.range.value);
      if (!isFinite(raw)) return;
      const v = Math.round(clamp(raw, 0, st.total - 1));
      clearTimer(); st.playing = false;
      if (st.picking) st.startIdx = v;
      if (v !== st.idx) {
        st.idx = v;
        st.ended = st.idx >= st.total - 1;
        emit();
      }
      updateUI();
    }

    /* stop() — 종료. onExit 1회 호출 */
    function stop() {
      if (!st.active) return false;
      clearTimer();
      st.active = false; st.playing = false; st.picking = false;
      if (bar && bar.parentNode && isFn(bar.parentNode.removeChild)) bar.parentNode.removeChild(bar);
      bar = null; refs = null;
      st.candles = null;
      if (onExit) { try { onExit(); } catch (err) { warn('replay onExit 오류', err); } }
      return true;
    }

    function getState() {
      return {
        active: st.active, playing: st.playing, picking: st.picking, ended: st.ended,
        idx: st.idx, startIdx: st.startIdx, total: st.total, speedMs: st.speedMs,
        visible: Math.min(st.idx + 1, st.total)
      };
    }

    return {
      start: start,
      play: play,
      pause: pause,
      step: step,
      setSpeed: setSpeed,
      stop: stop,
      isActive: function () { return st.active; },
      getState: getState,
      /* 계약 외 편의(코어가 차트 탭으로 시작점을 고를 때 사용):
         replay.togglePick() 후 getState().picking 이 true 이면, 차트 탭 인덱스로 replay.start(i) 를 부르면 그 자리에서 리플레이가 시작돼요 */
      togglePick: togglePick,
      _bar: function () { return bar; }
    };
  }

  /* ──────────────────────────────────────────────────────────────
     5. 캔들 데이터 정리 · 가격 표기 도우미 (② 2분할 · ③ 카드 공용)
     ────────────────────────────────────────────────────────────── */
  function toTime(v) {
    if (typeof v === 'number') return isFinite(v) ? (v < 1e11 ? v * 1000 : v) : NaN;
    if (typeof v === 'string' && v.trim()) {
      const n = Number(v);
      if (isFinite(n)) return n < 1e11 ? n * 1000 : n;
      const d = Date.parse(v);
      if (isFinite(d)) return d;
    }
    return NaN;
  }
  /* fetchCandles 결과를 [{t,o,h,l,c,v}] 로 통일 (배열 · {candles|data|list|rows} · Promise 모두 허용) */
  function normCandles(res) {
    let arr = res;
    if (res && !Array.isArray(res)) arr = res.candles || res.data || res.list || res.rows || res.result || null;
    if (!Array.isArray(arr)) return [];
    const out = [];
    for (let i = 0; i < arr.length; i++) {
      const c = arr[i];
      if (!c) continue;
      const t = toTime(c.t != null ? c.t : (c.time != null ? c.time : c.ts));
      const o = Number(c.o != null ? c.o : c.open), h = Number(c.h != null ? c.h : c.high);
      const l = Number(c.l != null ? c.l : c.low), cl = Number(c.c != null ? c.c : c.close);
      const v = Number(c.v != null ? c.v : (c.vol != null ? c.vol : c.volume));
      if (isFinite(t) && isFinite(o) && isFinite(h) && isFinite(l) && isFinite(cl)) {
        out.push({ t: t, o: o, h: h, l: l, c: cl, v: isFinite(v) ? v : 0 });
      }
    }
    try { out.sort(function (a, b) { return a.t - b.t; }); } catch (e) {}
    return out;
  }

  /* fmtPrice(item, price) 형태(사이트 chartPrice) 또는 fmtPrice(price) 둘 다 받아준다 */
  function fmtP(fmtPrice, item, v) {
    if (!isNum(v)) return '–';
    if (isFn(fmtPrice)) {
      const tries = [[item, v], [v, item], [v]];
      for (let i = 0; i < tries.length; i++) {
        try {
          const s = fmtPrice.apply(null, tries[i]);
          if (typeof s === 'string' && s.trim() && !/NaN|undefined|null|\[object/i.test(s)) return s;
        } catch (e) {}
      }
    }
    const dp = (item && typeof item.dp === 'number' && isFinite(item.dp) && item.dp >= 0) ? Math.min(8, Math.round(item.dp)) : priceDp(null, v);
    return fmtNum(v, dp);
  }
  function priceDp(item, ref) {
    if (item && typeof item.dp === 'number' && isFinite(item.dp) && item.dp >= 0) return Math.min(8, Math.round(item.dp));
    const v = Math.abs(ref || 0);
    if (v >= 1000) return 0;
    if (v >= 1) return 2;
    if (v <= 0) return 4;
    /* 코인처럼 아주 작은 가격(0.000012 등)은 유효숫자가 보이게 소수 자릿수를 늘림 */
    return Math.min(8, Math.max(4, Math.ceil(-Math.log(v) / Math.LN10) + 2));
  }

  function niceTicks(lo, hi, count) {
    const out = [];
    if (!(hi > lo) || !isFinite(lo) || !isFinite(hi)) return out;
    const rough = (hi - lo) / Math.max(1, count || 4);
    const mag = Math.pow(10, Math.floor(Math.log(rough) / Math.LN10));
    const norm = rough / mag;
    const step = (norm < 1.5 ? 1 : (norm < 3 ? 2 : (norm < 7 ? 5 : 10))) * mag;
    let v = Math.ceil(lo / step - 1e-9) * step;
    for (let i = 0; i < 14 && v <= hi + step * 1e-6; i++) {
      out.push(Number(v.toPrecision(12)));
      v += step;
    }
    return out;
  }

  /* 캔버스 둥근 사각형 경로 (ctx.roundRect 미지원 브라우저 호환) */
  function rrect(ctx, x, y, w, h, r) {
    const rr = Math.max(0, Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2));
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }
  function textW(ctx, text, font) {
    if (font) ctx.font = font;
    try { const m = ctx.measureText(String(text)); return (m && isNum(m.width)) ? m.width : 0; } catch (e) { return 0; }
  }
  /* 글자가 maxW 를 넘으면 말줄임 */
  function cutText(ctx, text, maxW) {
    let s = String(text == null ? '' : text);
    if (textW(ctx, s) <= maxW) return s;
    while (s.length > 1 && textW(ctx, s + '…') > maxW) s = s.slice(0, -1);
    return s + '…';
  }
  function pill(ctx, x, cy, w, h, text, bg, fg, font, border) {
    ctx.save();
    rrect(ctx, x, cy - h / 2, w, h, 5);
    ctx.fillStyle = bg; ctx.fill();
    if (border) { ctx.strokeStyle = border; ctx.lineWidth = 1; ctx.stroke(); }
    ctx.fillStyle = fg; if (font) ctx.font = font;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(text, x + w / 2, cy + 0.5);
    ctx.restore();
  }

  /* ──────────────────────────────────────────────────────────────
     6. ② 2분할 멀티차트 · 캔들+거래량 패널 그리기
     ────────────────────────────────────────────────────────────── */
  const SPLIT_TFS = ['15m', '1H', '4H', 'D'];
  const SPLIT_TIP_TEXT = '가로로 돌리면 좌우로 넓게 보여요';

  /* 패널 캔버스 기하 — 그리기와 십자선 히트테스트가 같은 값을 쓴다 */
  function computeGeom(W, H, cs) {
    const padL = 8, padR = 62, padT = 8, padB = 22;
    const plotW = Math.max(20, W - padL - padR);
    const innerH = Math.max(40, H - padT - padB);
    const gap = 6;
    const volH = Math.max(26, Math.min(84, Math.round(innerH * 0.17)));
    const priceH = Math.max(30, innerH - volH - gap);
    const n = cs ? cs.length : 0;
    const maxBars = Math.max(16, Math.floor(plotW / 6));
    const count = Math.max(0, Math.min(n, maxBars));
    const i0 = n - count;
    const slot = count ? plotW / count : plotW;
    const bw = Math.max(1.5, Math.min(14, slot * 0.62));
    let lo = Infinity, hi = -Infinity, vmax = 0;
    for (let i = i0; i < n; i++) {
      const c = cs[i];
      if (c.l < lo) lo = c.l;
      if (c.h > hi) hi = c.h;
      if (c.v > vmax) vmax = c.v;
    }
    if (!isFinite(lo) || !isFinite(hi)) { lo = 0; hi = 1; }
    if (hi - lo < 1e-12) { const d = Math.abs(hi) * 0.002 || 1; hi += d; lo -= d; }
    const pv = (hi - lo) * 0.08; lo -= pv; hi += pv;
    const volTop = padT + priceH + gap;
    return { W: W, H: H, padL: padL, padR: padR, padT: padT, padB: padB, plotW: plotW, priceH: priceH, volH: volH, volTop: volTop, gap: gap, n: n, i0: i0, count: count, slot: slot, bw: bw, lo: lo, hi: hi, vmax: vmax };
  }

  function fmtAxisTime(t, dayMode, spanMs) {
    const d = new Date(t);
    if (!dayMode) {
      /* 26시간을 넘는 분/시간봉은 날짜까지 같이 보여줘야 헷갈리지 않아요 */
      if (spanMs > 26 * 3600000) return pad2(d.getMonth() + 1) + '.' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
      return pad2(d.getHours()) + ':' + pad2(d.getMinutes());
    }
    if (spanMs > 200 * 86400000) return String(d.getFullYear()).slice(2) + '.' + pad2(d.getMonth() + 1);
    return pad2(d.getMonth() + 1) + '.' + pad2(d.getDate());
  }
  function fmtAxisTimeLong(t) {
    const d = new Date(t);
    return (d.getMonth() + 1) + '.' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  /* 한 패널의 캔들+거래량+십자선 그리기 (CSS px 좌표계) */
  function drawPanel(ctx, W, H, o) {
    o = o || {};
    const C = o.colors || palette();
    const cs = o.candles || [];
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = NAVY; ctx.fillRect(0, 0, W, H);
    if (!cs.length) return;
    const g = computeGeom(W, H, cs);
    const xOf = function (i) { return g.padL + (i - g.i0 + 0.5) * g.slot; };
    const yOf = function (v) { return g.padT + (1 - (v - g.lo) / (g.hi - g.lo)) * g.priceH; };
    const dp = priceDp(o.item, g.hi);

    /* 가로 그리드 + 가격 눈금 */
    ctx.textBaseline = 'middle';
    ctx.font = '600 10px ' + PANEL_FONT;
    const ticks = niceTicks(g.lo, g.hi, Math.max(3, Math.round(g.priceH / 44)));
    for (let k = 0; k < ticks.length; k++) {
      const y = Math.round(yOf(ticks[k])) + 0.5;
      if (y < g.padT + 1 || y > g.padT + g.priceH) continue;
      ctx.strokeStyle = C.grid; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
      ctx.fillStyle = '#7b8799'; ctx.textAlign = 'left';
      ctx.fillText(fmtNum(ticks[k], dp), g.padL + g.plotW + 6, y);
    }

    /* 세로 그리드 + 시간 눈금 */
    const first = cs[g.i0], last = cs[g.n - 1];
    const spanMs = last.t - first.t;
    const dayMode = spanMs > 3 * 86400000;
    const tCount = Math.min(4, Math.max(3, Math.floor(g.plotW / 130)));
    for (let k = 0; k < tCount; k++) {
      const idx = g.i0 + Math.round(k * (g.count - 1) / (tCount - 1));
      const x = Math.round(xOf(idx)) + 0.5;
      ctx.strokeStyle = C.gridV; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, g.padT); ctx.lineTo(x, g.padT + g.priceH); ctx.stroke();
      ctx.fillStyle = '#6f7b8f';
      ctx.textAlign = (k === 0) ? 'left' : (k === tCount - 1 ? 'right' : 'center');
      ctx.fillText(fmtAxisTime(cs[idx].t, dayMode, spanMs), k === 0 ? x - 2 : (k === tCount - 1 ? x + 2 : x), H - g.padB / 2 - 1);
    }

    /* 거래량 */
    for (let i = g.i0; i < g.n; i++) {
      const c = cs[i];
      const vh = g.vmax > 0 ? Math.max(0, Math.min(1, c.v / g.vmax)) * g.volH : 0;
      if (!(vh > 0)) continue;
      const up = c.c >= c.o;
      ctx.fillStyle = withAlpha(up ? C.up : C.down, 0.5);
      ctx.fillRect(Math.round(xOf(i) - g.bw / 2), Math.round(g.volTop + g.volH - vh), Math.max(1, Math.round(g.bw)), Math.max(1, Math.round(vh)));
    }
    ctx.fillStyle = '#5f6c80'; ctx.font = '600 9.5px ' + PANEL_FONT; ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    ctx.fillText('거래량', g.padL + 2, g.volTop + 1);
    ctx.textBaseline = 'middle';

    /* 캔들 몸통 + 꼬리 (한국식 빨강 상승 / 파랑 하락) */
    for (let i = g.i0; i < g.n; i++) {
      const c = cs[i];
      const bx = Math.round(xOf(i) - g.bw / 2);
      const bwd = Math.max(1, Math.round(g.bw));
      const x = Math.round(xOf(i)) + 0.5;
      const up = c.c >= c.o;
      const col = up ? C.up : C.down;
      ctx.strokeStyle = col; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, Math.round(yOf(c.h)) + 0.5); ctx.lineTo(x, Math.round(yOf(c.l)) + 0.5); ctx.stroke();
      const yo = yOf(c.o), yc = yOf(c.c);
      const top = Math.min(yo, yc);
      const bh = Math.max(1, Math.abs(yc - yo));
      ctx.fillStyle = col;
      ctx.fillRect(bx, Math.round(top), bwd, Math.round(bh));
    }

    /* 현재가 점선 + 가격 알약 */
    const lastC = cs[g.n - 1];
    const yL = Math.round(yOf(lastC.c)) + 0.5;
    if (yL >= g.padT && yL <= g.padT + g.priceH) {
      ctx.save();
      ctx.strokeStyle = 'rgba(212,175,95,.6)'; ctx.lineWidth = 1; ctx.setLineDash([4, 3]);
      ctx.beginPath(); ctx.moveTo(g.padL, yL); ctx.lineTo(g.padL + g.plotW, yL); ctx.stroke();
      ctx.restore();
      pill(ctx, g.padL + g.plotW + 3, yL, W - 3 - (g.padL + g.plotW + 3), 18, fmtNum(lastC.c, dp), GOLD, NAVY, '800 10px ' + PANEL_FONT);
    }

    /* 십자선 + 가격/시간 알약 */
    const hv = o.hover;
    if (hv && hv.i >= g.i0 && hv.i < g.n) {
      const hc = cs[hv.i];
      const x = Math.round(xOf(hv.i)) + 0.5;
      const y = Math.round(clamp(hv.y, g.padT, g.padT + g.priceH)) + 0.5;
      ctx.save();
      ctx.strokeStyle = 'rgba(212,175,95,.8)'; ctx.lineWidth = 1; ctx.setLineDash([4, 3]);
      ctx.beginPath(); ctx.moveTo(x, g.padT); ctx.lineTo(x, g.volTop + g.volH); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(g.padL, y); ctx.lineTo(g.padL + g.plotW, y); ctx.stroke();
      ctx.restore();
      const hp = g.hi - ((y - g.padT) / g.priceH) * (g.hi - g.lo);
      pill(ctx, g.padL + g.plotW + 3, y, W - 3 - (g.padL + g.plotW + 3), 18, fmtNum(hp, dp), '#1b2740', GOLD_HI, '800 10px ' + PANEL_FONT, GOLD);
      const tl = fmtAxisTimeLong(hc.t);
      const tw = Math.max(70, Math.ceil(textW(ctx, tl, '800 10px ' + PANEL_FONT)) + 14);
      const tx = clamp(x - tw / 2, g.padL, Math.max(g.padL, g.padL + g.plotW - tw));
      pill(ctx, tx, H - g.padB / 2, tw, 18, tl, '#1b2740', GOLD_HI, '800 10px ' + PANEL_FONT, GOLD);
    }
  }

  function openSplitChart(opts) {
    opts = opts || {};
    const doc = docOrNull();
    if (!doc || !doc.body) throw new Error('openSplitChart: document가 필요해요');
    if (!isFn(opts.fetchCandles)) throw new TypeError('openSplitChart: fetchCandles(item, tf) 함수가 필요해요');
    const fetchCandles = opts.fetchCandles;
    const fmtPrice = isFn(opts.fmtPrice) ? opts.fmtPrice : null;
    const closeCb = isFn(opts.closeSheet) ? opts.closeSheet : null;
    const onClose = isFn(opts.onClose) ? opts.onClose : null;

    let listItems = isFn(opts.itemsList) ? opts.itemsList() : opts.itemsList;
    listItems = Array.isArray(listItems) ? listItems.slice() : [];

    let leftItem = opts.leftItem || null;
    let rightItem = opts.rightItem || null;
    if (!leftItem) leftItem = listItems[0] || null;
    if (!rightItem) rightItem = (listItems[1] && itemId(listItems[1]) !== itemId(leftItem)) ? listItems[1] : leftItem;
    if (!leftItem) throw new TypeError('openSplitChart: leftItem 이 필요해요');
    if (!rightItem) rightItem = leftItem;

    const itemById = {};
    const allItems = [];
    function addItem(it) {
      if (!it) return;
      const id = itemId(it);
      if (!id || itemById[id]) return;
      itemById[id] = it;
      allItems.push(it);
    }
    listItems.forEach(addItem);
    addItem(leftItem); addItem(rightItem);

    const state = { sync: (opts.sync !== undefined ? !!opts.sync : true), vertical: false, closed: false };
    const leftTf = opts.leftTF || opts.leftTf || opts.tf || 'D';
    const rightTf = opts.rightTF || opts.rightTf || opts.tf || leftTf;

    let ro = null;
    let offEsc = function () {};
    let syncBtn = null, ov = null, grid = null, left = null, right = null;

    function sizeOf(p) {
      const w = (p.wrap && p.wrap.clientWidth) || (p.cv && p.cv.clientWidth) || 0;
      const h = (p.wrap && p.wrap.clientHeight) || (p.cv && p.cv.clientHeight) || 0;
      return { w: w > 20 ? w : 520, h: h > 20 ? h : 320 };
    }

    function showMsg(p, text, canRetry) {
      p.msgText.textContent = text;
      if (canRetry) {
        if (!p.retryBtn) {
          p.retryBtn = el('button', { type: 'button', class: 'mlx-sp-retry', text: '다시 시도' });
          p.retryBtn.addEventListener('click', function () { loadPanel(p); });
          p.msg.appendChild(p.retryBtn);
        }
        p.retryBtn.hidden = false;
      } else if (p.retryBtn) {
        p.retryBtn.hidden = true;
      }
      p.msg.hidden = false;
    }
    function hideMsg(p) { p.msg.hidden = true; }

    function renderPanel(p, resize) {
      const sz = sizeOf(p);
      const dpr = Math.min(3, isNum(root.devicePixelRatio) && root.devicePixelRatio > 0 ? root.devicePixelRatio : 1);
      const bw = Math.max(1, Math.round(sz.w * dpr)), bh = Math.max(1, Math.round(sz.h * dpr));
      if (p.cv.width !== bw) p.cv.width = bw;
      if (p.cv.height !== bh) p.cv.height = bh;
      const ctx = isFn(p.cv.getContext) ? p.cv.getContext('2d') : null;
      if (!ctx) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      drawPanel(ctx, sz.w, sz.h, { candles: p.candles, hover: p.hover, colors: palette(), item: p.item, tf: p.tf });
    }

    function updateOhlc(p) {
      const cs = p.candles;
      clearChildren(p.ohlcL);
      if (!cs || !cs.length) { p.pxEl.textContent = ''; p.pxEl.className = 'mlx-sp-px'; return; }
      const idx = (p.hover && p.hover.i >= 0 && p.hover.i < cs.length) ? p.hover.i : cs.length - 1;
      const c = cs[idx];
      const cls = c.c > c.o ? 'up' : (c.c < c.o ? 'down' : 'flat');
      const parts = [['시', c.o], ['고', c.h], ['저', c.l], ['종', c.c]];
      for (let k = 0; k < parts.length; k++) {
        p.ohlcL.appendChild(el('span', { class: 'mlx-o-l', text: parts[k][0] }));
        p.ohlcL.appendChild(el('b', { class: cls, text: fmtP(p.fmtPrice, p.item, parts[k][1]) }));
      }
      const lastC = cs[cs.length - 1];
      const prev = cs.length > 1 ? cs[cs.length - 2].c : lastC.o;
      const pct = prev ? ((lastC.c - prev) / prev) * 100 : 0;
      const dirCls = lastC.c > prev ? 'up' : (lastC.c < prev ? 'down' : 'flat');
      p.pxEl.className = 'mlx-sp-px ' + dirCls;
      p.pxEl.textContent = fmtP(p.fmtPrice, p.item, lastC.c) + ' ' + (lastC.c >= prev ? '▲' : '▼') + ' ' + Math.abs(pct).toFixed(2) + '%';
    }

    function loadPanel(p) {
      if (state.closed || p.closed) return;
      const seq = ++p.reqSeq;
      p.loading = true; p.error = null;
      showMsg(p, '불러오는 중…', false);
      let res;
      try { res = fetchCandles(p.item, p.tf); }
      catch (err) { res = Promise.reject(err); }
      Promise.resolve(res).then(function (r) {
        if (state.closed || seq !== p.reqSeq) return;
        const cs = normCandles(r);
        p.loading = false; p.error = null; p.candles = cs; p.hover = null;
        if (!cs.length) showMsg(p, '표시할 봉 데이터가 없어요', false); else hideMsg(p);
        updateOhlc(p);
        renderPanel(p, true);
      }, function (err) {
        if (state.closed || seq !== p.reqSeq) return;
        p.loading = false;
        p.error = (err && err.message) ? err.message : '데이터를 불러오지 못했어요';
        p.candles = [];
        showMsg(p, '불러오지 못했어요 · 다시 시도', true);
        updateOhlc(p);
        renderPanel(p, true);
      });
    }

    function clearHover(p) {
      if (!p.hover) return;
      p.hover = null;
      updateOhlc(p);
      renderPanel(p, false);
    }
    function onHover(p, e) {
      if (!p.candles || !p.candles.length || !e) return;
      const r = isFn(p.cv.getBoundingClientRect) ? p.cv.getBoundingClientRect() : null;
      const sz = sizeOf(p);
      const rw = (r && r.width) || sz.w, rh = (r && r.height) || sz.h;
      const x = ((Number(e.clientX) || 0) - ((r && r.left) || 0)) * (sz.w / rw);
      const y = ((Number(e.clientY) || 0) - ((r && r.top) || 0)) * (sz.h / rh);
      const g = computeGeom(sz.w, sz.h, p.candles);
      const px = x - g.padL, py = y - g.padT;
      if (px < 0 || px > g.plotW || py < 0 || py > g.priceH) { clearHover(p); return; }
      const i = clamp(g.i0 + Math.floor(px / g.slot), g.i0, g.i0 + g.count - 1);
      if (p.hover && p.hover.i === i && p.hover.y === y) return;
      p.hover = { i: i, y: y };
      updateOhlc(p);
      renderPanel(p, false);
    }

    function paintTF(p) {
      for (let k = 0; k < SPLIT_TFS.length; k++) {
        const t = SPLIT_TFS[k];
        const b = p.tfs[t];
        if (t === p.tf) { b.classList.add('on'); b.setAttribute('aria-pressed', 'true'); }
        else { b.classList.remove('on'); b.setAttribute('aria-pressed', 'false'); }
      }
    }
    function setTF(p, tf) {
      if (SPLIT_TFS.indexOf(tf) < 0) return;
      if (p.tf === tf) return;
      p.tf = tf;
      paintTF(p);
      loadPanel(p);
      if (state.sync) {
        const o = (p === left) ? right : left;
        if (o && o.tf !== tf) { o.tf = tf; paintTF(o); loadPanel(o); }
      }
    }
    function paintSync() {
      if (!syncBtn) return;
      if (state.sync) {
        syncBtn.classList.add('on');
        syncBtn.setAttribute('aria-pressed', 'true');
        syncBtn.textContent = '🔗 TF 동기화 켬';
      } else {
        syncBtn.classList.remove('on');
        syncBtn.setAttribute('aria-pressed', 'false');
        syncBtn.textContent = '🔓 TF 동기화 끔';
      }
    }
    function setSync(v) {
      state.sync = !!v;
      if (state.sync && left && right && right.tf !== left.tf) {
        right.tf = left.tf; paintTF(right); loadPanel(right);
      }
      paintSync();
    }

    function buildPanel(side, item, tf) {
      const p = { side: side, item: item, tf: tf, fmtPrice: fmtPrice, candles: [], loading: false, error: null, hover: null, reqSeq: 0, closed: false, tfs: {} };
      p.sel = el('select', { class: 'mlx-sp-sel', 'aria-label': (side === 'left' ? '왼쪽' : '오른쪽') + ' 종목 선택' });
      for (let k = 0; k < allItems.length; k++) {
        const it = allItems[k];
        const id = itemId(it);
        p.sel.appendChild(el('option', { value: id, text: itemName(it) || id }));
      }
      p.sel.value = itemId(item);
      p.sel.addEventListener('change', function () {
        const ni = itemById[String(p.sel.value)];
        if (!ni || itemId(ni) === itemId(p.item)) return;
        p.item = ni;
        loadPanel(p);
      });
      p.tfWrap = el('div', { class: 'mlx-sp-tfs', role: 'group', 'aria-label': '타임프레임' });
      for (let k = 0; k < SPLIT_TFS.length; k++) {
        const t = SPLIT_TFS[k];
        const b = el('button', { type: 'button', class: 'mlx-sp-tf', 'data-tf': t, 'aria-pressed': 'false', text: t });
        b.addEventListener('click', function () { setTF(p, t); });
        p.tfs[t] = b;
        p.tfWrap.appendChild(b);
      }
      p.hd = el('div', { class: 'mlx-sp-hd' }, [p.sel, p.tfWrap]);
      p.ohlcL = el('div', { class: 'mlx-sp-ohlc-l' });
      p.pxEl = el('span', { class: 'mlx-sp-px' });
      p.ohlcEl = el('div', { class: 'mlx-sp-ohlc' }, [p.ohlcL, p.pxEl]);
      p.cv = el('canvas', { class: 'mlx-sp-cv', 'aria-label': itemName(item) + ' ' + tf + ' 차트' });
      p.msgText = el('span', { class: 'mlx-sp-msg-t' });
      p.msg = el('div', { class: 'mlx-sp-msg' }, [p.msgText]);
      p.msg.hidden = true;
      p.wrap = el('div', { class: 'mlx-sp-wrap' }, [p.cv, p.msg]);
      p.el = el('section', { class: 'mlx-sp-panel', 'data-side': side }, [p.hd, p.ohlcEl, p.wrap]);
      p.cv.addEventListener('pointermove', function (e) { onHover(p, e); });
      p.cv.addEventListener('pointerdown', function (e) { onHover(p, e); });
      p.cv.addEventListener('pointerleave', function () { clearHover(p); });
      p.cv.addEventListener('pointercancel', function () { clearHover(p); });
      paintTF(p);
      return p;
    }

    left = buildPanel('left', leftItem, leftTf);
    right = buildPanel('right', rightItem, rightTf);

    /* 좁은 세로 화면(<700px)은 위/아래 2분할 + 회전 팁 */
    function measure() {
      const w = root.innerWidth || (doc.documentElement && doc.documentElement.clientWidth) || 1024;
      const h = root.innerHeight || (doc.documentElement && doc.documentElement.clientHeight) || 768;
      const vertical = (w < 700) && (h >= w);
      state.vertical = vertical;
      if (vertical) ov.classList.add('is-vertical'); else ov.classList.remove('is-vertical');
    }
    function onResize() {
      if (state.closed) return;
      measure();
      renderPanel(left, true);
      renderPanel(right, true);
    }

    function close() {
      if (state.closed) return;
      state.closed = true;
      left.closed = true; right.closed = true;
      left.reqSeq++; right.reqSeq++;
      if (ov && ov.parentNode) ov.parentNode.removeChild(ov);
      try { offEsc(); } catch (e) {}
      try { if (isFn(root.removeEventListener)) root.removeEventListener('resize', onResize); } catch (e) {}
      try { if (ro && isFn(ro.disconnect)) ro.disconnect(); } catch (e) {}
      if (closeCb) { try { closeCb(); } catch (err) { warn('closeSheet 오류', err); } }
      if (onClose && onClose !== closeCb) { try { onClose(); } catch (err) { warn('onClose 오류', err); } }
    }

    syncBtn = el('button', { type: 'button', class: 'mlx-split-sync', 'aria-pressed': 'true' });
    syncBtn.addEventListener('click', function () { setSync(!state.sync); });
    const closeBtn = el('button', { type: 'button', class: 'mlx-split-close', 'aria-label': '2분할 차트 닫기', text: '✕ 닫기' });
    closeBtn.addEventListener('click', close);
    const top = el('div', { class: 'mlx-split-top' }, [el('span', { class: 'mlx-split-title', text: '🪟 2분할 차트' }), syncBtn, closeBtn]);
    const tip = el('div', { class: 'mlx-split-tip', text: SPLIT_TIP_TEXT });
    grid = el('div', { class: 'mlx-split-grid' }, [left.el, right.el]);
    ov = el('div', { class: 'mlx-split', role: 'dialog', 'aria-modal': 'true', 'aria-label': '2분할 차트 비교' }, [top, tip, grid]);

    ensureCss();
    doc.body.appendChild(ov);
    measure();
    paintSync();
    offEsc = onKeyEscape(close);
    try { if (isFn(root.addEventListener)) root.addEventListener('resize', onResize); } catch (e) {}
    try {
      if (isFn(root.ResizeObserver)) {
        ro = new root.ResizeObserver(function () { onResize(); });
        ro.observe(grid);
      }
    } catch (e) { ro = null; }
    loadPanel(left);
    loadPanel(right);

    function snap(p) {
      return { side: p.side, itemId: itemId(p.item), itemName: itemName(p.item), tf: p.tf, loading: p.loading, error: p.error, count: p.candles.length, hover: p.hover ? p.hover.i : null };
    }

    return {
      el: ov,
      left: left,
      right: right,
      tip: tip,
      close: close,
      setTF: function (side, tf) { setTF(side === 'right' ? right : left, tf); },
      setSync: setSync,
      refresh: function () { loadPanel(left); loadPanel(right); },
      getState: function () {
        return { closed: state.closed, sync: state.sync, vertical: state.vertical, left: snap(left), right: snap(right) };
      }
    };
  }

  /* ──────────────────────────────────────────────────────────────
     7. ③ 작도 포함 차트 1초 브랜드 공유 카드  exportAnnotatedCard(...)
     ────────────────────────────────────────────────────────────── */
  const CARD_FORMATS = {
    landscape: { W: 1200, H: 800, chartY: 176 },
    portrait: { W: 1080, H: 1350, chartY: 186 }
  };

  /* 카드 레이아웃 — 가로 1200×800 / 세로 1080×1350 */
  function cardLayout(kind) {
    const k = (kind === 'portrait') ? 'portrait' : 'landscape';
    const F = CARD_FORMATS[k];
    const W = F.W, H = F.H;
    const M = 56;
    const cx0 = M, cx1 = W - M, cw = cx1 - cx0;
    const frame = { outer: 14, inner: 26, r1: 22, r2: 16 };
    const brand = { x: cx0, yc: 76, markR: 20 };
    const nameY = 142, priceY = 126, changeY = 158;
    const chartY = F.chartY;
    const chipsH = 34;
    const bottomPad = 28;
    const discY = H - frame.inner - bottomPad;
    const infoY = discY - 28;
    const dividerY = infoY - 28;
    const chipsY = dividerY - 16 - chipsH;
    const chartH = chipsY - 16 - chartY;
    return {
      kind: k, W: W, H: H, M: M, cx0: cx0, cx1: cx1, cw: cw, frame: frame, brand: brand,
      nameY: nameY, priceY: priceY, changeY: changeY,
      chart: { x: cx0, y: chartY, w: cw, h: chartH },
      chips: { x: cx0, y: chipsY, h: chipsH },
      dividerY: dividerY, infoY: infoY, discY: discY
    };
  }

  const TF_LABEL = {
    '1m': '1분봉', '3m': '3분봉', '5m': '5분봉', '15m': '15분봉', '30m': '30분봉', '60m': '1시간봉',
    '1H': '1시간봉', '2H': '2시간봉', '4H': '4시간봉', '6H': '6시간봉', '240m': '4시간봉',
    'D': '일봉', '1D': '일봉', 'W': '주봉', '1W': '주봉', 'MO': '월봉', 'M': '월봉', '1M': '월봉'
  };
  function tfLabel(tf) {
    if (!tf) return '';
    const k = String(tf);
    return TF_LABEL[k] || TF_LABEL[k.toUpperCase()] || k;
  }

  function dirOfChange(txt, explicit) {
    if (explicit === 'up' || explicit === 'down') return explicit;
    const s = String(txt == null ? '' : txt);
    if (/[▲△↑]|\+|상승|급등|올랐/.test(s)) return 'up';
    if (/[▼▽↓]|[-−]|하락|급락|내렸/.test(s)) return 'down';
    return 'none';
  }
  function changeDisplay(txt, dir) {
    const s = String(txt == null ? '' : txt).trim();
    if (!s) return '';
    if (dir === 'up' && !/[▲△↑+]/.test(s)) return '▲ ' + s;
    if (dir === 'down' && !/[▼▽↓\-−]/.test(s)) return '▼ ' + s;
    return s;
  }

  function drawBrandMark(ctx, cx, cy, r) {
    ctx.save();
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(212,175,95,.16)'; ctx.fill();
    ctx.lineWidth = Math.max(1.6, r * 0.13); ctx.strokeStyle = GOLD; ctx.stroke();
    const bw = r * 0.2, gap = r * 0.1, base = cy + r * 0.5;
    const hs = [0.42, 0.74, 1.06];
    const total = bw * 3 + gap * 2;
    ctx.fillStyle = GOLD_HI;
    for (let i = 0; i < 3; i++) {
      const h = r * hs[i];
      ctx.fillRect(cx - total / 2 + i * (bw + gap), base - h, bw, h);
    }
    ctx.beginPath(); ctx.arc(cx + r * 0.78, cy - r * 0.78, r * 0.26, 0, Math.PI * 2);
    ctx.fillStyle = '#ff4d5f'; ctx.fill();
    ctx.restore();
  }

  function drawChip(ctx, x, y, w, h, txt, kind) {
    const fill = kind === 'draw' ? 'rgba(212,175,95,.24)' : (kind === 'more' ? 'rgba(255,255,255,.06)' : 'rgba(212,175,95,.10)');
    const border = kind === 'draw' ? GOLD : (kind === 'more' ? 'rgba(255,255,255,.2)' : 'rgba(212,175,95,.45)');
    const fg = kind === 'draw' ? '#f6e3b4' : (kind === 'more' ? '#a6b2c5' : '#edd9ad');
    rrect(ctx, x, y, w, h, 10);
    ctx.fillStyle = fill; ctx.fill();
    ctx.strokeStyle = border; ctx.lineWidth = 1.2; ctx.stroke();
    ctx.fillStyle = fg; ctx.font = '700 16px ' + CARD_FONT; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(txt, x + w / 2, y + h / 2 + 1);
  }

  /* 지표 칩(왼쪽) + '작도 N개' 칩(오른쪽 고정) — 넘치면 '+N개'로 접힘 */
  function drawChips(ctx, L, labels, drawCount) {
    const fontTxt = '700 16px ' + CARD_FONT;
    const y = L.chips.y, h = L.chips.h;
    const arr = [];
    if (Array.isArray(labels)) {
      for (let i = 0; i < labels.length && arr.length < 20; i++) {
        const s = String(labels[i] == null ? '' : labels[i]).trim();
        if (s) arr.push(s);
      }
    }
    const n = Math.max(0, Math.round(Number(drawCount) || 0));
    const drawTxt = '작도 ' + n + '개';
    ctx.font = fontTxt;
    const drawW = Math.ceil(textW(ctx, drawTxt, fontTxt)) + 28;
    const drawX = L.cx1 - drawW;
    const indLimit = drawX - 10;
    const avail = indLimit - L.cx0;

    /* 먼저 모든 지표 칩 폭을 재 두고, 다 안 들어가면 '+N개'가 들어갈 만큼만 남긴다 */
    const plan = [];
    for (let i = 0; i < arr.length; i++) {
      const txt = cutText(ctx, arr[i], 240);
      plan.push({ txt: txt, w: Math.ceil(textW(ctx, txt, fontTxt)) + 26 });
    }
    let showK = -1, moreW = 0, showAllLen = plan.length;
    let sumW = 0;
    for (let k = 0; k <= plan.length; k++) {
      const chipsW = k === 0 ? 0 : (sumW + 8 * (k - 1));
      let need = chipsW;
      let mw = 0;
      if (k < plan.length) {
        mw = Math.ceil(textW(ctx, '+' + (plan.length - k) + '개', fontTxt)) + 22;
        need += (k === 0 ? 0 : 8) + mw;
      }
      if (need <= avail) { showK = k; moreW = mw; }
      if (k < plan.length) sumW += plan[k].w;
    }
    if (showK < 0) showK = 0;
    let x = L.cx0;
    for (let i = 0; i < showK; i++) {
      drawChip(ctx, x, y, plan[i].w, h, plan[i].txt, 'ind');
      x += plan[i].w + 8;
    }
    if (showK < plan.length) {
      ctx.font = fontTxt;
      const moreTxt = '+' + (plan.length - showK) + '개';
      const mw = Math.ceil(textW(ctx, moreTxt, fontTxt)) + 22;
      if (mw <= avail || showK > 0) drawChip(ctx, x, y, mw, h, moreTxt, 'more');
    }
    drawChip(ctx, drawX, y, drawW, h, drawTxt, 'draw');
  }

  /* 카드 1장을 ctx 에 그대로 그린다 (순수 그리기 — 테스트에서 직접 호출 가능) */
  function drawCard(ctx, L, o) {
    o = o || {};
    const C = palette();
    const W = L.W, H = L.H;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, W, H);

    /* 배경 — 네이비 + 은은한 골드 글로우 */
    const bg = ctx.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, '#0e1729'); bg.addColorStop(0.55, NAVY); bg.addColorStop(1, NAVY_3);
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    try {
      const rg = ctx.createRadialGradient(W * 0.9, 20, 10, W * 0.9, 20, Math.max(W, H) * 0.5);
      rg.addColorStop(0, 'rgba(212,175,95,.10)'); rg.addColorStop(1, 'rgba(212,175,95,0)');
      ctx.fillStyle = rg; ctx.fillRect(0, 0, W, H);
    } catch (e) {}

    /* 곱드 이중 액자 */
    const fg = ctx.createLinearGradient(0, 0, W, H);
    fg.addColorStop(0, '#ecd392'); fg.addColorStop(0.45, GOLD); fg.addColorStop(1, '#9a7a3b');
    rrect(ctx, L.frame.outer, L.frame.outer, W - L.frame.outer * 2, H - L.frame.outer * 2, L.frame.r1);
    ctx.lineWidth = 2.5; ctx.strokeStyle = fg; ctx.stroke();
    rrect(ctx, L.frame.inner, L.frame.inner, W - L.frame.inner * 2, H - L.frame.inner * 2, L.frame.r2);
    ctx.lineWidth = 1; ctx.strokeStyle = 'rgba(212,175,95,.28)'; ctx.stroke();

    /* 상단: 로고 + 마켓라이브 */
    drawBrandMark(ctx, L.brand.x + L.brand.markR, L.brand.yc, L.brand.markR);
    ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    ctx.fillStyle = GOLD_HI; ctx.font = '800 24px ' + CARD_FONT;
    ctx.fillText('마켓라이브', L.brand.x + L.brand.markR * 2 + 14, L.brand.yc + 1);

    /* 종목명 + TF 뱃지 + 현재가/등락률 */
    const name = String(o.name || '');
    const tfTxt = tfLabel(o.tf);
    const dir = dirOfChange(o.changeText, o.dir);
    const chg = changeDisplay(o.changeText, dir);
    const priceTxt = String(o.priceText == null ? '' : o.priceText);
    const priceSize = 46, changeSize = 24;

    let priceW = 0, changeW = 0;
    if (priceTxt) priceW = textW(ctx, priceTxt, '800 ' + priceSize + 'px ' + CARD_FONT);
    if (chg) changeW = textW(ctx, chg, '700 ' + changeSize + 'px ' + CARD_FONT);
    const rightW = Math.max(priceW, changeW);
    const badgeEst = tfTxt ? Math.max(92, Math.ceil(15 * tfTxt.length * 1.05) + 22) : 0;
    const nameMaxW = Math.max(120, L.cw - rightW - 30 - badgeEst);
    let nameSize = 42;
    ctx.font = '800 ' + nameSize + 'px ' + CARD_FONT;
    while (nameSize > 24 && textW(ctx, name) > nameMaxW) {
      nameSize -= 2;
      ctx.font = '800 ' + nameSize + 'px ' + CARD_FONT;
    }
    ctx.font = '800 ' + nameSize + 'px ' + CARD_FONT;
    const nameShown = cutText(ctx, name, nameMaxW);
    ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = '#ffffff'; ctx.font = '800 ' + nameSize + 'px ' + CARD_FONT;
    ctx.fillText(nameShown, L.cx0, L.nameY);
    const nameW = textW(ctx, nameShown, '800 ' + nameSize + 'px ' + CARD_FONT);

    if (tfTxt) {
      ctx.font = '800 15px ' + CARD_FONT;
      const bw2 = Math.ceil(textW(ctx, tfTxt, '800 15px ' + CARD_FONT)) + 22, bh2 = 30;
      let bx2 = L.cx0 + nameW + 14;
      if (bx2 + bw2 > L.cx1 - rightW - 14) bx2 = Math.max(L.cx0, L.cx1 - rightW - 14 - bw2);
      const by2 = L.nameY - 30;
      rrect(ctx, bx2, by2, bw2, bh2, 9);
      ctx.fillStyle = 'rgba(212,175,95,.16)'; ctx.fill();
      ctx.strokeStyle = 'rgba(212,175,95,.65)'; ctx.lineWidth = 1.2; ctx.stroke();
      ctx.fillStyle = GOLD_HI; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(tfTxt, bx2 + bw2 / 2, by2 + bh2 / 2 + 1);
    }
    ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic';
    if (priceTxt) {
      ctx.fillStyle = dir === 'up' ? C.up : (dir === 'down' ? C.down : '#ffffff');
      ctx.font = '800 ' + priceSize + 'px ' + CARD_FONT;
      ctx.fillText(cutText(ctx, priceTxt, L.cw * 0.62), L.cx1, L.priceY);
    }
    if (chg) {
      ctx.fillStyle = dir === 'up' ? C.up : (dir === 'down' ? C.down : '#c8d2e2');
      ctx.font = '700 ' + changeSize + 'px ' + CARD_FONT;
      ctx.fillText(cutText(ctx, chg, L.cw * 0.5), L.cx1, L.changeY);
    }

    /* 중앙: chartCanvas 그대로 임베드 (비율 유지 · 중앙 정렬) */
    const bx = L.chart.x, by = L.chart.y, bwid = L.chart.w, bhei = L.chart.h;
    ctx.save();
    rrect(ctx, bx, by, bwid, bhei, 16);
    ctx.fillStyle = NAVY_3; ctx.fill();
    ctx.clip();
    const src = o.chartCanvas;
    let drawn = false;
    if (src && typeof src.width === 'number' && typeof src.height === 'number' && src.width > 0 && src.height > 0) {
      try {
        const sc = Math.min(bwid / src.width, bhei / src.height);
        const dw = src.width * sc, dh = src.height * sc;
        const dx = bx + (bwid - dw) / 2, dy = by + (bhei - dh) / 2;
        try { ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high'; } catch (e) {}
        ctx.drawImage(src, dx, dy, dw, dh);
        drawn = true;
      } catch (e) { drawn = false; }
    }
    if (!drawn) {
      ctx.fillStyle = '#7b8799'; ctx.font = '600 20px ' + CARD_FONT; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText('차트 이미지를 불러올 수 없어요', bx + bwid / 2, by + bhei / 2);
    }
    ctx.restore();
    rrect(ctx, bx, by, bwid, bhei, 16);
    ctx.lineWidth = 1.5; ctx.strokeStyle = 'rgba(212,175,95,.45)'; ctx.stroke();

    /* 하단: 지표 칩 + 작도 N개 */
    drawChips(ctx, L, o.indLabels, o.drawCount);

    /* 구분선 */
    ctx.strokeStyle = 'rgba(212,175,95,.22)'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(L.cx0, L.dividerY + 0.5); ctx.lineTo(L.cx1, L.dividerY + 0.5); ctx.stroke();

    /* 출처·기준 + marketlive.kr 워터마크 */
    const stamp = o.timeText || fmtStamp(isNum(o.now) ? o.now : Date.now());
    const srcTxt = o.srcLabel ? String(o.srcLabel) : '마켓라이브';
    const infoL = '기준 ' + stamp + ' KST · 출처 ' + srcTxt;
    ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    const wm = 'marketlive.kr';
    const wmW = textW(ctx, wm, '800 19px ' + CARD_FONT);
    ctx.fillStyle = GOLD_HI; ctx.font = '800 19px ' + CARD_FONT;
    ctx.fillText(wm, L.cx1 - wmW, L.infoY);
    ctx.fillStyle = '#97a3b6'; ctx.font = '600 15px ' + CARD_FONT;
    ctx.fillText(cutText(ctx, infoL, L.cw - wmW - 24), L.cx0, L.infoY);

    /* 참고용 면책 1줄 */
    ctx.fillStyle = '#7f8ca0'; ctx.font = '600 14px ' + CARD_FONT;
    ctx.fillText('본 이미지는 참고용 정보이며, 투자 판단과 책임은 투자자 본인에게 있습니다.', L.cx0, L.discY);
  }

  function dataUrlToBlob(dataUrl) {
    try {
      if (!dataUrl || String(dataUrl).indexOf(',') < 0) return null;
      const parts = String(dataUrl).split(',');
      const mime = (parts[0].match(/data:([^;]+)/) || [])[1] || 'image/png';
      const atobFn = root.atob || (typeof atob === 'function' ? atob : null);
      const BlobCtor = root.Blob || (typeof Blob === 'function' ? Blob : null);
      if (!atobFn || !BlobCtor) return null;
      const bin = atobFn(parts[1]);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      return new BlobCtor([bytes], { type: mime });
    } catch (e) { return null; }
  }

  function cardFileName(opts, kind) {
    const raw = itemName(opts.item || opts.name || '차트');
    const nm = raw.replace(/[\\/:*?"<>|\s]+/g, '').slice(0, 20) || '차트';
    const tf = tfLabel(opts.tf);
    return '마켓라이브_' + nm + (tf ? '_' + tf : '') + '_차트카드.png';
  }

  function downloadCard(dataUrl, blob, fileName) {
    const doc = docOrNull();
    if (!doc || !doc.body) return fileName;
    const a = doc.createElement('a');
    a.setAttribute('download', fileName);
    let href = dataUrl, objUrl = null;
    try {
      if (blob && root.URL && isFn(root.URL.createObjectURL)) { objUrl = root.URL.createObjectURL(blob); if (objUrl) href = objUrl; }
    } catch (e) {}
    a.setAttribute('href', href);
    if (a.style) a.style.display = 'none';
    doc.body.appendChild(a);
    try { a.click(); } catch (e) {}
    try { if (a.parentNode) a.parentNode.removeChild(a); } catch (e) {}
    if (objUrl) {
      try {
        const t = root.setTimeout(function () { try { if (root.URL && isFn(root.URL.revokeObjectURL)) root.URL.revokeObjectURL(objUrl); } catch (e) {} }, 2000);
        unref(t);
      } catch (e) {}
    }
    return fileName;
  }

  function exportAnnotatedCard(opts) {
    opts = opts || {};
    const doc = docOrNull();
    if (!doc) throw new Error('exportAnnotatedCard: document가 필요해요');
    const src = opts.chartCanvas || null;
    let kind = opts.format || opts.layout || 'auto';
    if (kind !== 'landscape' && kind !== 'portrait') {
      const sw = src && Number(src.width) || 0, sh = src && Number(src.height) || 0;
      /* 차트가 세로형이면 세로 카드(1080×1350), 가로형이면 가로 카드(1200×800) */
      kind = (sw > 0 && sh > 0 && (sw / sh) < 1.2) ? 'portrait' : 'landscape';
    }
    const L = cardLayout(kind);
    const cv = doc.createElement('canvas');
    cv.width = L.W; cv.height = L.H;
    const ctx = cv.getContext('2d');
    drawCard(ctx, L, {
      chartCanvas: src,
      name: itemName(opts.item || opts.name || ''),
      priceText: opts.priceText, changeText: opts.changeText, dir: opts.dir,
      tf: opts.tf, indLabels: opts.indLabels, drawCount: opts.drawCount, srcLabel: opts.srcLabel,
      timeText: opts.timeText, now: opts.now
    });
    const dataUrl = isFn(cv.toDataURL) ? (cv.toDataURL('image/png') || '') : '';
    const blob = dataUrlToBlob(dataUrl);
    const fileName = cardFileName(opts, kind);
    const card = { kind: kind, width: L.W, height: L.H, dataUrl: dataUrl, blob: blob, fileName: fileName };
    card.download = function () { return downloadCard(dataUrl, blob, fileName); };
    card.openPreview = function () { return openCardPreview(card, opts); };
    return card;
  }

  function openCardPreview(card) {
    const doc = docOrNull();
    if (!doc || !doc.body) return null;
    ensureCss();
    let offEsc = function () {};
    const ov = el('div', { class: 'mlx-ov mlx-prev-ov', role: 'dialog', 'aria-modal': 'true', 'aria-label': '작도 카드 공유' });
    const title = el('b', { class: 'mlx-prev-title', text: '📸 작도 카드 미리보기' });
    const xBtn = el('button', { type: 'button', class: 'mlx-x', 'aria-label': '미리보기 닫기', text: '✕' });
    const head = el('div', { class: 'mlx-prev-hd' }, [title, xBtn]);
    const img = el('img', { class: 'mlx-prev-img', src: card.dataUrl, alt: '마켓라이브 차트 작도 카드' });
    const hint = el('div', { class: 'mlx-prev-hint', text: '길게 눌러 저장하거나, 아래 버튼으로 공유·다운로드하세요 · marketlive.kr' });
    const shareBtn = el('button', { type: 'button', class: 'mlx-prev-share', text: '공유하기' });
    const dlBtn = el('button', { type: 'button', class: 'mlx-prev-dl', text: '다운로드' });
    const closeBtn = el('button', { type: 'button', class: 'mlx-prev-close', text: '닫기' });
    const btns = el('div', { class: 'mlx-prev-btns' }, [shareBtn, dlBtn, closeBtn]);
    const sheet = el('div', { class: 'mlx-prev' }, [head, img, hint, btns]);
    ov.appendChild(sheet);

    function close() {
      if (!ov.parentNode) return;
      ov.parentNode.removeChild(ov);
      try { offEsc(); } catch (e) {}
    }
    function share() {
      try {
        const nav = root.navigator;
        if (!nav || !isFn(nav.share)) { showToast('이 브라우저는 공유를 지원하지 않아요 · 다운로드를 이용해 주세요'); return false; }
        let payload;
        const FileCtor = root.File;
        if (card.blob && isFn(FileCtor)) {
          const file = new FileCtor([card.blob], card.fileName, { type: 'image/png' });
          if (isFn(nav.canShare) && !nav.canShare({ files: [file] })) { showToast('이 브라우저는 이미지 공유를 지원하지 않아요 · 다운로드를 이용해 주세요'); return false; }
          payload = { files: [file], title: '마켓라이브 차트 카드' };
        } else {
          payload = { title: '마켓라이브 차트 카드', text: 'marketlive.kr' };
        }
        const r = nav.share(payload);
        if (r && isFn(r.catch)) r.catch(function () {});
        return true;
      } catch (e) { return false; }
    }
    shareBtn.addEventListener('click', share);
    dlBtn.addEventListener('click', function () { card.download(); showToast('카드를 저장했어요 · ' + card.fileName); });
    closeBtn.addEventListener('click', close);
    xBtn.addEventListener('click', close);
    ov.addEventListener('click', function (e) { if (e && e.target === ov) close(); });
    doc.body.appendChild(ov);
    offEsc = onKeyEscape(close);
    return { el: ov, close: close, card: card };
  }

  /* ──────────────────────────────────────────────────────────────
     8. ④ 무제한 내 가격 알림 (localStorage 'ml.alerts.1')
     ────────────────────────────────────────────────────────────── */
  let alertsMemMode = false;
  let alertsMem = null;
  let modalRefresh = null, modalClose = null;

  function toPrice(v) {
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    if (typeof v === 'string') {
      const s = v.replace(/[,\s₩원$]/g, '');
      if (!s) return NaN;
      const n = Number(s);
      return isFinite(n) ? n : NaN;
    }
    return NaN;
  }
  function cloneAlert(a) {
    return {
      aid: a.aid, id: a.id, name: a.name, dir: a.dir, price: a.price, note: a.note, on: !!a.on,
      created: a.created, triggeredAt: a.triggeredAt == null ? null : a.triggeredAt, hitPrice: a.hitPrice == null ? null : a.hitPrice
    };
  }
  function sanitizeAlert(r) {
    if (!r || typeof r !== 'object') return null;
    const dir = (r.dir === 'above' || r.dir === 'below') ? r.dir : null;
    const price = toPrice(r.price);
    const id = r.id == null ? '' : String(r.id);
    const aid = r.aid == null ? '' : String(r.aid);
    if (!dir || !isFinite(price) || price <= 0 || !id || !aid) return null;
    const created = Number(r.created);
    const trig = Number(r.triggeredAt);
    const hit = Number(r.hitPrice);
    return {
      aid: aid, id: id, name: r.name == null ? '' : String(r.name), dir: dir, price: price,
      note: r.note == null ? '' : String(r.note).slice(0, 80),
      on: r.on !== false,
      created: isFinite(created) ? created : 0,
      triggeredAt: (r.triggeredAt != null && isFinite(trig)) ? trig : null,
      hitPrice: (r.hitPrice != null && isFinite(hit)) ? hit : null
    };
  }
  function getStorage() {
    try { const s = root.localStorage; return s ? s : null; } catch (e) { return null; }
  }
  function readAlerts() {
    if (alertsMemMode) return alertsMem ? alertsMem.map(cloneAlert) : [];
    const s = getStorage();
    if (!s) { alertsMemMode = true; alertsMem = alertsMem || []; return alertsMem.map(cloneAlert); }
    let raw;
    try { raw = s.getItem(ALERT_KEY); }
    catch (e) { alertsMemMode = true; alertsMem = alertsMem || []; return alertsMem.map(cloneAlert); }
    if (raw == null || raw === '') return [];
    let arr;
    try { arr = JSON.parse(raw); } catch (e) { return []; }
    if (!Array.isArray(arr)) return [];
    const out = [];
    for (let i = 0; i < arr.length; i++) {
      const a = sanitizeAlert(arr[i]);
      if (a) out.push(a);
    }
    return out;
  }
  function writeAlerts(arr) {
    if (alertsMemMode) { alertsMem = arr.map(cloneAlert); return false; }
    const s = getStorage();
    if (s) {
      try { s.setItem(ALERT_KEY, JSON.stringify(arr)); return true; }
      catch (e) { alertsMemMode = true; alertsMem = arr.map(cloneAlert); return false; }
    }
    alertsMemMode = true; alertsMem = arr.map(cloneAlert); return false;
  }
  function newAid(arr) {
    for (let t = 0; t < 20; t++) {
      const aid = 'al_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 7);
      let dup = false;
      for (let i = 0; i < arr.length; i++) if (arr[i] && arr[i].aid === aid) { dup = true; break; }
      if (!dup) return aid;
    }
    return 'al_' + Date.now().toString(36) + '_' + arr.length + '_' + Math.random().toString(36).slice(2, 7);
  }

  function alertCondText(a) { return a.dir === 'above' ? '이상' : '이하'; }
  function alertToastText(hits) {
    const a = hits[0];
    if (hits.length === 1) {
      return '🔔 ' + (a.name || '종목') + ' ' + fmtNum(a.price) + ' ' + alertCondText(a) + ' 도달! 지금 ' + fmtNum(a.hitPrice);
    }
    return '🔔 가격 알림 ' + hits.length + '건 도달 · ' + (a.name || '종목') + ' ' + fmtNum(a.price) + ' ' + alertCondText(a) + ' 외 ' + (hits.length - 1) + '건';
  }
  function nativeNotify(a) {
    try {
      const N = root.Notification;
      if (typeof N !== 'function' || N.permission !== 'granted') return false;
      let icon;
      try { if (root.location && root.location.origin && root.location.origin !== 'null') icon = root.location.origin + '/favicon.ico'; } catch (e) {}
      const opts = { body: (a.name || '종목') + ' ' + fmtNum(a.price) + ' ' + alertCondText(a) + ' 도달 · 현재 ' + fmtNum(a.hitPrice), tag: 'mlx-' + a.aid };
      if (icon) opts.icon = icon;
      const n = new N('🔔 마켓라이브 가격 알림', opts);
      try {
        const t = root.setTimeout(function () { try { if (n && isFn(n.close)) n.close(); } catch (e) {} }, 9000);
        unref(t);
      } catch (e) {}
      return true;
    } catch (e) { return false; }
  }
  function quoteOf(quotesMap, id) {
    if (!quotesMap || !id) return NaN;
    let q;
    if (isFn(quotesMap.get)) {
      q = quotesMap.get(id);
      if (q === undefined) q = quotesMap.get(String(id));
    } else if (Object.prototype.hasOwnProperty.call(quotesMap, id)) {
      q = quotesMap[id];
    } else if (Object.prototype.hasOwnProperty.call(quotesMap, String(id))) {
      q = quotesMap[String(id)];
    }
    if (q == null) return NaN;
    if (typeof q === 'number') return isFinite(q) ? q : NaN;
    if (typeof q === 'string') return toPrice(q);
    if (typeof q === 'object') {
      const ks = ['price', 'c', 'last', 'cur', 'close', 'value'];
      for (let i = 0; i < ks.length; i++) {
        if (q[ks[i]] != null) { const v = toPrice(q[ks[i]]); if (isFinite(v)) return v; }
      }
    }
    return NaN;
  }

  function clearNode(n) { clearChildren(n); }

  const alertsApi = {
    list: function () { return readAlerts().map(cloneAlert); },
    add: function (input) {
      input = input || {};
      const dir = (input.dir === 'below') ? 'below' : (input.dir === 'above' ? 'above' : null);
      const price = toPrice(input.price);
      const id = input.id == null ? '' : String(input.id);
      if (!dir || !isFinite(price) || price <= 0 || !id) return null;
      const arr = readAlerts();
      const rec = {
        aid: newAid(arr), id: id, name: input.name == null ? '' : String(input.name),
        dir: dir, price: price, note: input.note == null ? '' : String(input.note).slice(0, 80),
        on: input.on !== false, created: Date.now(), triggeredAt: null, hitPrice: null
      };
      arr.push(rec);
      writeAlerts(arr);
      if (modalRefresh) { try { modalRefresh(); } catch (e) {} }
      return cloneAlert(rec);
    },
    remove: function (alertId) {
      if (alertId == null) return false;
      const key = String(alertId);
      const arr = readAlerts();
      const next = arr.filter(function (a) { return a.aid !== key; });
      if (next.length === arr.length) return false;
      writeAlerts(next);
      if (modalRefresh) { try { modalRefresh(); } catch (e) {} }
      return true;
    },
    toggle: function (alertId) {
      if (alertId == null) return null;
      const key = String(alertId);
      const arr = readAlerts();
      let found = null;
      for (let i = 0; i < arr.length; i++) {
        if (arr[i].aid === key) {
          arr[i].on = !arr[i].on;
          if (arr[i].on) { arr[i].triggeredAt = null; arr[i].hitPrice = null; }
          found = arr[i];
          break;
        }
      }
      if (!found) return null;
      writeAlerts(arr);
      if (modalRefresh) { try { modalRefresh(); } catch (e) {} }
      return cloneAlert(found);
    },
    /* quotesMap: { [itemId]: number | '80,000' | {price|c|last} } 또는 Map — 도달한 알림을 1회만 발동(자동 비활성) */
    checkQuotes: function (quotesMap) {
      const arr = readAlerts();
      if (!arr.length) return [];
      const now = Date.now();
      const hits = [];
      for (let i = 0; i < arr.length; i++) {
        const a = arr[i];
        if (!a.on) continue;
        const cur = quoteOf(quotesMap, a.id);
        if (!isFinite(cur)) continue;
        const hit = (a.dir === 'above') ? (cur >= a.price) : (cur <= a.price);
        if (!hit) continue;
        a.on = false; a.triggeredAt = now; a.hitPrice = cur;
        hits.push(cloneAlert(a));
      }
      if (!hits.length) return [];
      writeAlerts(arr);
      for (let i = 0; i < hits.length; i++) nativeNotify(hits[i]);
      showToast(alertToastText(hits));
      if (modalRefresh) { try { modalRefresh(); } catch (e) {} }
      return hits;
    },
    openModal: function (opts) { return openAlertsModal(opts || {}); }
  };

  function openAlertsModal(opts) {
    const doc = docOrNull();
    if (!doc || !doc.body) return null;
    ensureCss();
    if (modalClose) { try { modalClose(); } catch (e) {} }
    const item = opts.item || null;
    const cur = toPrice(opts.curPrice);
    let dir = 'above';
    let offEsc = function () {};

    const ov = el('div', { class: 'mlx-ov mlx-alert-ov', role: 'dialog', 'aria-modal': 'true', 'aria-label': '가격 알림' });
    const countEl = el('span', { class: 'mlx-sh-count' });
    countEl.hidden = true;
    const xBtn = el('button', { type: 'button', class: 'mlx-x', 'aria-label': '가격 알림 닫기', text: '✕' });
    const head = el('div', { class: 'mlx-sh-hd' }, [el('span', { class: 'mlx-sh-title', text: '🔔 가격 알림' }), countEl, xBtn]);
    const body = el('div', { class: 'mlx-sh-bd' });
    const note = el('div', { class: 'mlx-note', text: 'ⓘ 앱을 열어 둔 동안 체크해요 · 앱이 꺼져 있으면 알림이 오지 않아요. 개수 제한 없이 등록할 수 있어요.' });
    const permEl = el('div', { class: 'mlx-perm' });
    body.appendChild(note);
    body.appendChild(permEl);

    let dirAbove = null, dirBelow = null, priceInp = null, noteInp = null, errEl = null, addBtn = null;

    function paintDir() {
      if (!dirAbove) return;
      if (dir === 'above') {
        dirAbove.classList.add('on'); dirBelow.classList.remove('on');
        dirAbove.setAttribute('aria-pressed', 'true'); dirBelow.setAttribute('aria-pressed', 'false');
      } else {
        dirBelow.classList.add('on'); dirAbove.classList.remove('on');
        dirBelow.setAttribute('aria-pressed', 'true'); dirAbove.setAttribute('aria-pressed', 'false');
      }
    }

    function onAdd() {
      if (!item) return;
      const price = toPrice(priceInp.value);
      const id = itemId(item);
      if (!(price > 0)) { errEl.textContent = '가격을 숫자로 입력해 주세요'; try { priceInp.focus(); } catch (e) {} return; }
      if (!id) { errEl.textContent = '종목 정보를 찾을 수 없어요'; return; }
      const dup = readAlerts().some(function (a) { return a.id === id && a.dir === dir && a.price === price && a.on; });
      if (dup) { errEl.textContent = '이미 같은 조건의 알림이 있어요'; return; }
      const rec = alertsApi.add({ id: id, name: itemName(item), dir: dir, price: price, note: noteInp.value });
      if (!rec) { errEl.textContent = '알림을 추가하지 못했어요'; return; }
      errEl.textContent = '';
      priceInp.value = ''; noteInp.value = '';
      refreshList();
      showToast('🔔 알림을 추가했어요 · ' + itemName(item) + ' ' + fmtNum(price) + (dir === 'above' ? ' 이상' : ' 이하'));
    }

    if (item) {
      dirAbove = el('button', { type: 'button', class: 'mlx-dir on', 'data-dir': 'above', 'aria-pressed': 'true', text: '▲ 이상일 때' });
      dirBelow = el('button', { type: 'button', class: 'mlx-dir', 'data-dir': 'below', 'aria-pressed': 'false', text: '▼ 이하일 때' });
      dirAbove.addEventListener('click', function () { dir = 'above'; paintDir(); });
      dirBelow.addEventListener('click', function () { dir = 'below'; paintDir(); });
      const seg = el('div', { class: 'mlx-seg' }, [dirAbove, dirBelow]);
      priceInp = el('input', { type: 'number', inputmode: 'decimal', class: 'mlx-inp', placeholder: (cur > 0 ? '예: ' + fmtNum(cur) : '목표 가격'), 'aria-label': '목표 가격' });
      noteInp = el('input', { type: 'text', maxlength: '40', class: 'mlx-inp', placeholder: '메모 (선택) · 예: 손절 라인', 'aria-label': '메모' });
      errEl = el('div', { class: 'mlx-err', role: 'alert' });
      addBtn = el('button', { type: 'button', class: 'mlx-add', text: '알림 추가' });
      addBtn.addEventListener('click', onAdd);
      const formHd = el('div', { class: 'mlx-form-hd' }, [
        el('span', { class: 'mlx-form-name', text: '📌 ' + itemName(item) }),
        el('span', { class: 'mlx-form-cur', text: cur > 0 ? '현재가 ' + fmtNum(cur) : '' })
      ]);
      const form = el('div', { class: 'mlx-form mlx-alert-form' }, [
        formHd, seg,
        el('label', { class: 'mlx-field' }, ['목표 가격', priceInp]),
        el('label', { class: 'mlx-field' }, ['메모', noteInp]),
        errEl, addBtn
      ]);
      body.appendChild(form);
    } else {
      body.appendChild(el('div', { class: 'mlx-note', text: '종목 차트에서 🔔 알림을 누르면 그 종목을 바로 등록할 수 있어요.' }));
    }

    const listHd = el('div', { class: 'mlx-list-hd', text: '내 알림' });
    const listEl = el('div', { class: 'mlx-list mlx-alert-list' });
    body.appendChild(listHd);
    body.appendChild(listEl);

    function rowEl(a) {
      const sw = el('button', { type: 'button', class: 'mlx-sw' + (a.on ? ' on' : ''), role: 'switch', 'aria-checked': a.on ? 'true' : 'false', 'aria-label': (a.on ? '알림 끄기' : '알림 켜기') + ' ' + (a.name || '') });
      sw.appendChild(el('span', { class: 'mlx-sw-k' }));
      sw.addEventListener('click', function () { alertsApi.toggle(a.aid); refreshList(); });
      const condCls = a.dir === 'above' ? 'up' : 'down';
      const cond = el('span', { class: 'mlx-cond ' + condCls, text: (a.dir === 'above' ? '▲ ' : '▼ ') + fmtNum(a.price) + (a.dir === 'above' ? ' 이상' : ' 이하') });
      const top = el('div', { class: 'mlx-item-top' }, [el('b', { class: 'mlx-item-name', text: a.name || '(이름 없음)' }), cond]);
      let subText;
      if (!a.on) subText = a.triggeredAt ? ('도달함 · ' + fmtMDHM(a.triggeredAt) + (a.hitPrice != null ? ' · ' + fmtNum(a.hitPrice) : '')) : '꺼짐';
      else subText = '지켜보는 중';
      if (a.note) subText = a.note + ' · ' + subText;
      const main = el('div', { class: 'mlx-item-main' }, [top, el('div', { class: 'mlx-item-sub', text: subText })]);
      const del = el('button', { type: 'button', class: 'mlx-del', 'aria-label': '알림 삭제', text: '삭제' });
      del.addEventListener('click', function () { alertsApi.remove(a.aid); refreshList(); });
      return el('div', { class: 'mlx-item' + (a.on ? '' : ' is-off'), 'data-aid': a.aid }, [sw, main, del]);
    }

    function refreshList() {
      const arr = alertsApi.list();
      countEl.textContent = arr.length ? String(arr.length) : '';
      countEl.hidden = !arr.length;
      clearNode(listEl);
      if (!arr.length) {
        listEl.appendChild(el('div', { class: 'mlx-empty', text: '아직 등록한 알림이 없어요 · 가격을 정해 두면 도달할 때 알려드려요' }));
        return;
      }
      const sorted = arr.slice().sort(function (a, b) { return (b.created || 0) - (a.created || 0); });
      for (let i = 0; i < sorted.length; i++) listEl.appendChild(rowEl(sorted[i]));
    }

    function renderPerm() {
      clearNode(permEl);
      permEl.className = 'mlx-perm';
      const N = root.Notification;
      if (typeof N !== 'function') {
        permEl.appendChild(el('span', { text: '이 브라우저는 브라우저 알림을 지원하지 않아요 · 앱 안 토스트로 알려드려요' }));
        return;
      }
      const p = N.permission;
      if (p === 'granted') {
        permEl.classList.add('ok');
        permEl.appendChild(el('span', { text: '🔔 브라우저 알림 켜짐 · 앱을 내려도 알림을 보여드려요' }));
      } else if (p === 'denied') {
        permEl.appendChild(el('span', { text: '⚠️ 브라우저 알림이 차단돼 있어요 · 앱 안 토스트로 알려드려요' }));
      } else {
        permEl.appendChild(el('span', { text: '앱 밖에서도 받으려면 브라우저 알림을 허용해 주세요' }));
        const pb = el('button', { type: 'button', class: 'mlx-perm-btn', text: '알림 허용' });
        pb.addEventListener('click', requestPerm);
        permEl.appendChild(pb);
      }
    }
    function requestPerm() {
      try {
        const N = root.Notification;
        if (!N || !isFn(N.requestPermission)) { renderPerm(); return; }
        const r = N.requestPermission();
        if (r && isFn(r.then)) r.then(renderPerm, renderPerm);
        else renderPerm();
      } catch (e) { renderPerm(); }
    }

    function close() {
      if (!ov.parentNode) return;
      ov.parentNode.removeChild(ov);
      try { offEsc(); } catch (e) {}
      if (modalClose === close) { modalClose = null; modalRefresh = null; }
    }

    xBtn.addEventListener('click', close);
    ov.addEventListener('click', function (e) { if (e && e.target === ov) close(); });

    const sheet = el('div', { class: 'mlx-sheet mlx-alerts' }, [head, body]);
    ov.appendChild(sheet);
    doc.body.appendChild(ov);
    offEsc = onKeyEscape(close);
    modalClose = close;
    modalRefresh = refreshList;
    renderPerm();
    refreshList();

    return { el: ov, close: close, refresh: refreshList };
  }

  /* ──────────────────────────────────────────────────────────────
     9. 내보내기
     ────────────────────────────────────────────────────────────── */
  const API = {
    version: VERSION,
    createReplay: createReplay,
    openSplitChart: openSplitChart,
    exportAnnotatedCard: exportAnnotatedCard,
    alerts: alertsApi,
    /* 계약 외 편의 */
    toast: showToast,
    injectCss: ensureCss,
    __test: {
      CSS: CSS, STYLE_ID: STYLE_ID, ALERT_KEY: ALERT_KEY,
      CARD_FORMATS: CARD_FORMATS, cardLayout: cardLayout, drawCard: drawCard, drawChips: drawChips,
      dirOfChange: dirOfChange, changeDisplay: changeDisplay, tfLabel: tfLabel,
      computeGeom: computeGeom, drawPanel: drawPanel, niceTicks: niceTicks,
      defaultStart: defaultStart, normCandles: normCandles, toPrice: toPrice, quoteOf: quoteOf,
      fmtP: fmtP, palette: palette, dataUrlToBlob: dataUrlToBlob, cardFileName: cardFileName,
      quoteAlertToast: alertToastText, withAlpha: withAlpha
    }
  };
  root.MLChartExtras = API;
})(typeof window !== 'undefined' ? window : globalThis);

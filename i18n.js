/* ═══════════════════════════════════════════════════════════
   마켓라이브 · 다국어 엔진 v4.4.0
   ─ 사전(i18n-data.js)은 '한국어 원문 → en/zh/ja' 표.
   ─ 앱 코드는 한국어 그대로 두고, 화면에 붙은 텍스트 노드와
     title·aria-label·placeholder·alt 속성을 MutationObserver 로 그 자리에서 번역한다.
   ─ 언어를 바꾸면 같은 화면(탭·상세)을 유지한 채 그 언어로 다시 그린다(location.replace).
   ═══════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  const D = window.ML_I18N_DATA || {};
  const LANGS = ['ko', 'en', 'zh', 'ja'];
  const NATIVE = { ko: '한국어', en: 'English', zh: '中文', ja: '日本語' };
  const SHORT = { ko: 'KO', en: 'EN', zh: '中', ja: '日' };
  const HTML_LANG = { ko: 'ko', en: 'en', zh: 'zh-CN', ja: 'ja' };
  const KEY = 'ml.lang';
  const HANGUL = /[\uAC00-\uD7A3\u3131-\u318E]/;
  const ATTRS = ['title', 'aria-label', 'placeholder', 'alt'];

  /* ── 언어 결정: URL ?lang= > localStorage > ko ──
     v4.11.1 · 한글이 메인이고 기본값 — 저장된 언어가 없으면 브라우저 언어와 무관하게 'ko'.
     /en/·/ja/·/zh/ 진입 페이지는 /?lang=en|ja|zh 로 들어오며, URL 의 ?lang= 은 저장해서 이어 쓴다. */
  function pickLang() {
    let v = '';
    try { v = (new URLSearchParams(location.search).get('lang') || '').toLowerCase(); } catch (_) {}
    if (LANGS.includes(v)) { try { localStorage.setItem(KEY, v); } catch (_) {} return v; }
    try { v = String(localStorage.getItem(KEY) || '').replace(/"/g, '').toLowerCase(); } catch (_) {}
    if (LANGS.includes(v)) return v;
    return 'ko';
  }
  let cur = pickLang();

  /* ── 사전 준비 ─────────────────────────────────────────── */
  const UI = { en: new Map(), zh: new Map(), ja: new Map() };
  for (const row of (D.ui || [])) {
    if (!Array.isArray(row) || row.length < 4 || !row[0]) continue;
    if (row[1]) UI.en.set(row[0], row[1]);
    if (row[2]) UI.zh.set(row[0], row[2]);
    if (row[3]) UI.ja.set(row[0], row[3]);
  }
  /* 부분 일치용(긴 문구 우선). 한 글자 키는 오역이 커서 제외한다 */
  const PARTS = { en: [], zh: [], ja: [] };
  for (const l of ['en', 'zh', 'ja']) {
    PARTS[l] = [...UI[l].entries()].filter(([k]) => k.length >= 2).sort((a, b) => b[0].length - a[0].length);
  }
  const PATS = { en: [], zh: [], ja: [] };
  for (const row of (D.pats || [])) {
    if (!Array.isArray(row) || !row[0]) continue;
    const re = new RegExp(row[0]);
    PATS.en.push([re, row[1] || '']); PATS.zh.push([re, row[2] || '']); PATS.ja.push([re, row[3] || '']);
  }
  const NAMES = { zh: Object.create(null), ja: Object.create(null) };
  for (const row of (D.names || [])) {
    if (!Array.isArray(row) || !row[0]) continue;
    if (row[1]) NAMES.zh[row[0]] = row[1];
    if (row[2]) NAMES.ja[row[0]] = row[2];
  }
  const DESC = { ko: Object.create(null), en: Object.create(null), zh: Object.create(null), ja: Object.create(null) };
  for (const row of (D.desc || [])) {
    if (!Array.isArray(row) || !row[0]) continue;
    if (row[1]) DESC.ko[row[0]] = row[1];
    if (row[2]) DESC.en[row[0]] = row[2];
    if (row[3]) DESC.zh[row[0]] = row[3];
    if (row[4]) DESC.ja[row[0]] = row[4];
  }

  /* ── 번역 ─────────────────────────────────────────────── */
  const memo = new Map();
  function t(s) {
    if (cur === 'ko' || s == null) return s;
    const raw = String(s);
    if (!HANGUL.test(raw)) return raw;
    let hit = memo.get(raw);
    if (hit === undefined) {
      hit = translate(raw);
      if (memo.size < 8000) memo.set(raw, hit);
    }
    return hit;
  }
  function translate(raw, depth) {
    const core = raw.trim();
    if (!core) return raw;
    let out = UI[cur].get(core);
    if (out == null) out = byPattern(core, depth || 0);
    if (out == null) out = byParts(core);
    if (out == null) return raw;
    const i = raw.indexOf(core);
    return raw.slice(0, i) + out + raw.slice(i + core.length);
  }
  function byPattern(core, depth) {
    for (const [re, tpl] of PATS[cur]) {
      const m = re.exec(core);
      if (!m) continue;
      if (m.length === 1) return tpl;
      return tpl.replace(/\$(\d)/g, (_, d) => {
        const g = m[+d];
        if (g == null) return '';
        const gt = g.trim();
        if (!gt) return '';
        if (depth < 2 && HANGUL.test(gt)) return translate(gt, depth + 1);
        return gt;
      });
    }
    return null;
  }
  function byParts(core) {
    let out = core, hit = false;
    for (const [ko, tr] of PARTS[cur]) {
      if (out.indexOf(ko) >= 0) { out = out.split(ko).join(tr); hit = true; }
    }
    return hit ? out : null;
  }

  /* ── DOM 번역 ─────────────────────────────────────────── */
  function skipEl(el) {
    const tag = el.tagName;
    if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'TEXTAREA' || tag === 'CANVAS' || tag === 'NOSCRIPT') return true;
    if (el.dataset && el.dataset.i18nSkip !== undefined) return true;
    if (el.id === 'modalText') return true;
    const c = el.classList;
    if (c && (c.contains('n-title') || c.contains('n-desc'))) return true;
    return false;
  }
  function inSkip(node) {
    let el = node && node.nodeType === 1 ? node : (node && node.parentElement);
    for (; el; el = el.parentElement) if (skipEl(el)) return true;
    return false;
  }
  const FILTER = {
    acceptNode(node) {
      if (node.nodeType === 1) return skipEl(node) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      return NodeFilter.FILTER_ACCEPT;
    },
  };
  function trText(node) {
    const v = node.nodeValue;
    if (!v || !HANGUL.test(v)) return;
    const out = t(v);
    if (out !== v) node.nodeValue = out;
  }
  function trAttrs(el) {
    if (!el || el.nodeType !== 1 || !el.hasAttribute) return;
    for (const a of ATTRS) {
      if (!el.hasAttribute(a)) continue;
      const v = el.getAttribute(a);
      if (!v || !HANGUL.test(v)) continue;
      const out = t(v);
      if (out !== v) el.setAttribute(a, out);
    }
  }
  function scan(root) {
    if (!root) return;
    if (root.nodeType === 3) { trText(root); return; }
    if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
    if (root.nodeType === 1) { if (inSkip(root)) return; trAttrs(root); }
    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, FILTER);
    let n;
    while ((n = w.nextNode())) {
      if (n.nodeType === 3) trText(n);
      else trAttrs(n);
    }
  }
  const MO = new MutationObserver((muts) => {
    if (cur === 'ko') return;
    for (const m of muts) {
      if (m.type === 'characterData') trText(m.target);
      else if (m.type === 'attributes') trAttrs(m.target);
      else if (m.addedNodes && m.addedNodes.length) {
        for (const n of m.addedNodes) scan(n);
      }
    }
  });

  /* ── 문서 머리말(제목·설명) ───────────────────────────── */
  const CHROME = D.chrome || {};
  function applyChrome() {
    const c = CHROME[cur] || CHROME.ko || {};
    document.documentElement.lang = HTML_LANG[cur];
    document.documentElement.dataset.lang = cur;
    if (c.title) document.title = c.title;
    const set = (sel, val) => { const el = document.querySelector(sel); if (el && val) el.setAttribute('content', val); };
    set('meta[name="description"]', c.desc);
    set('meta[property="og:title"]', c.title);
    set('meta[property="og:description"]', c.desc);
    set('meta[property="og:locale"]', { ko: 'ko_KR', en: 'en_US', zh: 'zh_CN', ja: 'ja_JP' }[cur]);
    set('meta[name="twitter:title"]', c.title);
    set('meta[name="twitter:description"]', c.desc);
    set('meta[name="application-name"]', c.app);
    set('meta[name="apple-mobile-web-app-title"]', c.app);
    const man = document.querySelector('link[rel="manifest"]');
    if (man && c.manifest) man.setAttribute('href', c.manifest);
  }

  /* ── 언어 전환 UI ─────────────────────────────────────── */
  function activeLabel() { return SHORT[cur]; }
  function markActive() {
    document.querySelectorAll('[data-lang]').forEach((b) => {
      const on = b.getAttribute('data-lang') === cur;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    const lbl = document.getElementById('langBtnLabel');
    if (lbl) lbl.textContent = activeLabel();
    const btn = document.getElementById('langBtn');
    if (btn) {
      btn.setAttribute('aria-label', {
        ko: '언어 변경', en: 'Change language', zh: '切换语言', ja: '言語を変更',
      }[cur]);
      btn.setAttribute('title', {
        ko: '언어 변경', en: 'Change language', zh: '切换语言', ja: '言語を変更',
      }[cur]);
    }
  }
  function keepURL(lang) {
    const p = new URLSearchParams(location.search);
    p.set('lang', lang);
    try {
      const s = window.__ml;
      if (s) {
        if (s.nav && s.nav !== 'market') p.set('nav', s.nav); else p.delete('nav');
        if (s.tab && s.tab !== 'idx') p.set('tab', s.tab); else p.delete('tab');
      }
      /* 열려 있는 상세 시트는 그대로 다시 열어 준다 */
      let openId = '';
      try { openId = (typeof sheetId !== 'undefined' && sheetId) ? String(sheetId) : ''; } catch (_) {}
      if (openId) p.set('open', openId); else p.delete('open');
    } catch (_) {}
    return location.pathname + '?' + p.toString();
  }
  function setLang(lang) {
    if (!LANGS.includes(lang)) return;
    try { localStorage.setItem(KEY, lang); } catch (_) {}
    if (lang === cur) { closeMenu(); return; }
    location.replace(keepURL(lang));
  }
  function closeMenu() {
    const menu = document.getElementById('langMenu');
    const btn = document.getElementById('langBtn');
    if (menu) menu.hidden = true;
    if (btn) btn.setAttribute('aria-expanded', 'false');
  }
  function bindUI() {
    const btn = document.getElementById('langBtn');
    const menu = document.getElementById('langMenu');
    if (btn && menu) {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const open = menu.hidden;
        menu.hidden = !open;
        btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      document.addEventListener('click', (e) => {
        if (menu.hidden) return;
        if (menu.contains(e.target) || btn.contains(e.target)) return;
        closeMenu();
      });
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !menu.hidden) closeMenu(); });
    }
    document.addEventListener('click', (e) => {
      /* v4.8.28 · <html data-lang> 까지 closest 로 잡혀 모든 클릭의 기본 동작(폼 제출 등)을 막던 문제 수정 —
         실제 언어 버튼(button[data-lang])만 처리한다 */
      const b = e.target && e.target.closest ? e.target.closest('button[data-lang]') : null;
      if (!b) return;
      e.preventDefault();
      setLang(b.getAttribute('data-lang'));
    });
    markActive();
  }

  /* ── 종목 이름·설명·계약월·차트 주기 (앱에서 부르는 표) ── */
  function itemName(it) {
    if (!it) return '';
    if (cur === 'ko') return it.ko || it.en || '';
    if (cur === 'en') return it.en || it.ko || '';
    return (NAMES[cur] && NAMES[cur][it.id]) || it.en || it.ko || '';
  }
  function itemDesc(it) {
    if (!it) return '';
    return (DESC[cur] && DESC[cur][it.id]) || '';
  }
  const MON = {
    en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
  };
  function contractMonth(m, y) {
    if (!m) return { label: '', title: '' };
    /* v4.12.43 · 계약 연도까지 화면 표기(예: 2027년 1월물) — 연도가 툴팁에만 있던 것 */
    if (cur === 'en') return { label: `${y ? y + ' ' : ''}${MON.en[m - 1] || String(m)}`, title: `${MON.en[m - 1] || m} ${y || ''}`.trim() };
    if (cur === 'zh') return { label: `${y || ''}年${m}月`.trim(), title: `${y || ''}年 ${m}月`.trim() };
    if (cur === 'ja') return { label: `${y ? y + '年' : ''}${m}月限`, title: `${y || ''}年${m}月限` };
    return { label: `${y ? y + '년 ' : ''}${m}월물`, title: `${y || ''}년 ${m}월물`.trim() };
  }
  const TF_LABEL = {
    /* v4.12.85 · 360분(6h)·480분(8h) 봉 추가 */
    ko: { '1m': '1분', '3m': '3분', '5m': '5분', '15m': '15분', '30m': '30분', '60m': '60분', '120m': '120분', '240m': '240분', '360m': '360분', '480m': '480분', D: '일봉', W: '주봉', MO: '월봉', Y: '년봉' },
    en: { '1m': '1m', '3m': '3m', '5m': '5m', '15m': '15m', '30m': '30m', '60m': '1h', '120m': '2h', '240m': '4h', '360m': '6h', '480m': '8h', D: '1D', W: '1W', MO: '1M', Y: '1Y' },
    zh: { '1m': '1分钟', '3m': '3分钟', '5m': '5分钟', '15m': '15分钟', '30m': '30分钟', '60m': '60分钟', '120m': '120分钟', '240m': '240分钟', '360m': '360分钟', '480m': '480分钟', D: '日线', W: '周线', MO: '月线', Y: '年线' },
    ja: { '1m': '1分', '3m': '3分', '5m': '5分', '15m': '15分', '30m': '30分', '60m': '60分', '120m': '120分', '240m': '240分', '360m': '360分', '480m': '480分', D: '日足', W: '週足', MO: '月足', Y: '年足' },
  };
  const TF_SHORT = {
    ko: { D: '일', W: '주', MO: '월', Y: '년' },
    en: { D: 'D', W: 'W', MO: 'M', Y: 'Y' },
    zh: { D: '日', W: '周', MO: '月', Y: '年' },
    ja: { D: '日', W: '週', MO: '月', Y: '年' },
  };
  function tfLabel(r) { return (TF_LABEL[cur] || TF_LABEL.ko)[r] || r; }
  function tfShort(r) { return (TF_SHORT[cur] || TF_SHORT.ko)[r] || r; }
  const BRAND = { ko: '마켓라이브', en: 'MarketLive', zh: 'MarketLive', ja: 'マーケットライブ' };
  /* 검색은 언어와 상관없이 어느 이름으로든 걸리게 — 모든 언어 이름을 돌려준다 */
  function itemNames(it) {
    if (!it) return [];
    const out = [it.ko, it.en, it.tk, it.id].filter(Boolean);
    if (NAMES.zh[it.id]) out.push(NAMES.zh[it.id]);
    if (NAMES.ja[it.id]) out.push(NAMES.ja[it.id]);
    return out;
  }
  function barsLabel(n) {
    if (cur === 'en') return `${n} bars`;
    if (cur === 'zh') return `${n}\u6839`;
    if (cur === 'ja') return `${n}\u672c`;
    return `${n}\ubd09`;
  }
  function listHead(n) {
    if (cur === 'ko') return `${n}\uc885\ubaa9`;
    return `${n} ${t('\uc885\ubaa9')}`;
  }

  /* 공개 API */
  window.ML = {
    lang: () => cur,
    langs: LANGS.slice(),
    native: (l) => NATIVE[l] || l,
    setLang,
    t,
    tr: t,
    brand: () => BRAND[cur] || BRAND.ko,
    itemName,
    itemDesc,
    itemNames,
    barsLabel,
    listHead,
    contractMonth,
    tfLabel,
    tfShort,
    scan,
    /* 재렌더 뒤 한 번 훑고 싶을 때 */
    sweep: () => { if (cur !== 'ko') scan(document.body); },
  };

  applyChrome();
  if (document.body) scan(document.body);
  if (cur !== 'ko') {
    MO.observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  }
  bindUI();
  document.addEventListener('DOMContentLoaded', () => {
    applyChrome();
    markActive();
    if (cur !== 'ko') scan(document.body);
  });
})();

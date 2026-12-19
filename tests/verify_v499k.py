#!/usr/bin/env python3
"""v4.9.9k 검수 — 🌙 주말·야간 해외 추정가 종목별 변동 기준(종가 · 09시 · 24h) 표기

  · 정적: 버전(4.9.9k — index ?v · sw ml-v4.9.9k · app.js · v480_widgets.js)
          · OV_SAY 4개국어 — tagClose/tagUtc0/tag24h · longClose/longUtc0/long24h · lgClose/lgUtc0/lg24h · legendTxt/legendAria
          · i18n-data.js 4개국어 — 09시 · 직전 국내 종가 대비 · 오늘 09시(UTC 0시) 대비 · 범례
          · ovBasisKey/ovBasisCls/ovBasisTag/ovBasisLong · 타일 .ov-basis(data-ovbasis) · 카드 부제 범례 ovLegendHtml
          · OKX 직결 applyOvOkx — basis 'close' 종목만 close 유지(2X ETF 등은 utc0/24h)
          · 캡처 캔버스 — 행마다 배지(btx) · 범례 줄 · noteH 76 · cardHeadR '추정가 · 등락률'
          · 상세 시트 — #ovsBasis 배지 + 정확한 기준 문구
          · CSS — .ov-basis(+utc0·h24) · .ov-legend · .ov-d .ov-basis{margin-left:auto} · .ovs-basis-row
  · 브라우저 라이브(390×844): 홈 🌙 해외 추정가 타일 12종 — 전부 기준 배지(종가/09시/24h) · 등락률 바로 왼쪽 ·
          같은 줄 · 겹침 0 · 줄바꿈 0 · 타일 넘침 0 · 높이 ≤ 118px · 스파크 12/12 유지
          · 카드 부제 범례 3개(종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전) · 부제에서 옛 기준 문구 제거
          · OKX 직결 단위 검증 — 005930 close · CSOPSAMSUNG2L(2X) utc0 · sod 없으면 24h · prevClose 없으면 utc0
          · 📷 캡처 카드 — 12행 전부 등락률 옆 배지 · 배지↔등락률·코드·스파크 겹침 0 · 범례 줄 · 헤더 '추정가 · 등락률'
          · 상세 시트 — 005930(종가·직전 국내 종가 대비) · QQQ(09시·오늘 09시(UTC 0시) 대비) · NAS100(24h·24시간 전 대비)
          · 국내 카테고리 — 삼성전자 2X·SK하이닉스 2X = 09시/24h(종가 아님)
          · 4개국어(en/zh/ja) 범례·배지·시트 문구 · PC 1440 넘침 0
          · JS 예외 0 · 사이트 콘솔 오류 0
      스크린샷: screenshots/v499k-{tag}-ov-tiles.png · v499k-{tag}-cap-ovref.png · v499k-{tag}-sheet-*.png

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499k.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v499k.py          # 라이브
"""
import argparse
import asyncio
import base64
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8879
VER = "4.9.9k"

PASS, FAIL = [], []
T0 = time.time()

TAG_OF = {"close": "종가", "utc0": "09시", "24h": "24h"}
CLS_OF = {"close": "close", "utc0": "utc0", "24h": "h24"}
LONG_OF = {"close": "직전 국내 종가 대비", "utc0": "오늘 09시(UTC 0시) 대비", "24h": "24시간 전 대비"}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:520]) if detail != "" else ""))
    return ok


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


# ══════════════════════════════════════════════════════════════════════
# A) 정적 검사
# ══════════════════════════════════════════════════════════════════════
def static_checks():
    def rd(name):
        with open(os.path.join(ROOT, name), "r", encoding="utf-8") as f:
            return f.read()
    a, css, i18n, ix, sw, wz = rd("app.js"), rd("styles.css"), rd("i18n-data.js"), rd("index.html"), rd("sw.js"), rd("v480_widgets.js")

    check("버전 — app.js 'v4.9.9k' · v480_widgets.js '4.9.9k' · sw.js 'ml-v4.9.9k'",
          "const VERSION = 'v4.9.9k';" in a and "const VERSION = '4.9.9k';" in wz
          and "const VERSION = 'ml-v4.9.9k';" in sw)
    check("버전 — index.html 전 ?v= 쿼리 4.9.9k (4.9.9j 잔존 0)",
          "?v=4.9.9k" in ix and "?v=4.9.9j" not in ix and ix.count("?v=4.9.9k") >= 15,
          [l.strip() for l in ix.splitlines() if "4.9.9j" in l][:3])
    check("sw.js — 변경 이력에 v4.9.9k 한 줄", "v4.9.9k:" in sw and "캐시 ml-v4.9.9k" in sw)

    # OV_SAY 4개국어
    keys = ["tagClose", "tagUtc0", "tag24h", "longClose", "longUtc0", "long24h",
            "lgClose", "lgUtc0", "lg24h", "legendTxt", "legendAria"]
    cnt = {k: len(re.findall(r"\b" + k + r":\s*'", a)) for k in keys}
    check("OV_SAY — 새 기준 키 11개가 4개국어(ko/en/zh/ja) 모두에 수록", all(v == 4 for v in cnt.values()), cnt)
    check("OV_SAY(ko) — 배지 '종가'·'09시'·'24h' · 상세 '직전 국내 종가 대비'·'오늘 09시(UTC 0시) 대비'·'24시간 전 대비'",
          "tagClose: '종가', tagUtc0: '09시', tag24h: '24h'," in a
          and "longClose: '직전 국내 종가 대비', longUtc0: '오늘 09시(UTC 0시) 대비', long24h: '24시간 전 대비'," in a)
    check("OV_SAY(ko) — 카드 부제 범례 '종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전'",
          "legendTxt: '종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전'" in a
          and "lgClose: '직전 종가', lgUtc0: '오늘 09시', lg24h: '24시간 전'," in a)
    check("OV_SAY — en/zh/ja 태그·범례 (Close/09:00 · 收盘/09点 · 終値/09時)",
          "tagClose: 'Close', tagUtc0: '09:00', tag24h: '24h'," in a
          and "tagClose: '收盘', tagUtc0: '09点', tag24h: '24h'," in a
          and "tagClose: '終値', tagUtc0: '09時', tag24h: '24h'," in a
          and "legendTxt: 'Close=prev close · 09:00=today 09:00 KST · 24h=24h ago'" in a
          and "legendTxt: '收盘=前收盘 · 09点=今日09:00 · 24h=24小时前'" in a
          and "legendTxt: '終値=前回終値 · 09時=本日09:00 · 24h=24時間前'" in a)
    check("i18n-data.js — 기준 배지·범례 4개국어 항목 수록",
          "['09시', '09:00', '09点', '09時']," in i18n
          and "['직전 국내 종가 대비', 'vs previous Korean close', '较前一国内收盘', '前回の国内終値比']," in i18n
          and "['오늘 09시(UTC 0시) 대비', 'vs today 09:00 KST (00:00 UTC)', '较今日09:00(UTC 0点)', '本日09時(UTC 0時)比']," in i18n
          and "['종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전'," in i18n
          and "['등락률 기준 안내', 'Change basis legend', '涨跌幅基准说明', '騰落率の基準案内']," in i18n)

    # 도우미
    check("프론트 — ovBasisKey/ovBasisCls/ovBasisTag/ovBasisLong + ovRowBasisLabel 이 상세 문구 반환",
          "function ovBasisKey(row)" in a and "function ovBasisCls(row)" in a and "function ovBasisTag(row)" in a
          and "function ovBasisLong(row)" in a
          and "function ovRowBasisLabel(row, ph) {\n  return ovBasisLong(row);\n}" in a)

    # 타일
    check("타일(ovTileHtml) — .ov-p 바로 왼쪽 .ov-basis(종가·09시·24h) 배지 · data-ovbasis · title에 정확한 기준 문구",
          "<span class=\"ov-basis ${bc}\" data-ovbasis=\"${bk}\">${escHtml(ovBasisTag(x))}</span><span class=\"ov-p ${cls}\">${ovPctTxt(x.pct)}</span>" in a
          and "const bk = ovBasisKey(x), bc = ovBasisCls(x);" in a
          and "const tip = ovName(x) + ' · ' + ovBasisLong(x) + ' ' + ovPctTxt(x.pct);" in a)

    # 카드 부제 범례
    check("카드 부제 — ovLegendHtml(배지 3 + 설명 3) · ovCardHtml 이 범례를 붙이고 부제에서 옛 basis 문구 제거",
          "function ovLegendHtml()" in a
          and "item('tagClose', 'close', 'lgClose') + item('tagUtc0', 'utc0', 'lgUtc0') + item('tag24h', 'h24', 'lg24h')" in a
          and "${n ? ovLegendHtml() : ''}" in a
          and "const sub = [n ? ovS('cnt', { n }) : '',\n    srcSum ? ovS('srcLbl', { s: srcSum }) : ''," in a)
    check("미니(접힌 카드) — 3종에도 기준 배지(<i class=\"ov-basis …\">) 표시",
          "<i class=\"ov-basis ${ovBasisCls(x)}\">${escHtml(ovBasisTag(x))}</i>" in a)

    # OKX 직결 basis
    check("OKX 직결 applyOvOkx — 워커가 'close'로 잰 종목만 종가 기준 유지(2X ETF 등은 e.sod → utc0 / e.open → 24h)",
          "if (isKr && row.basis === 'close' && prevRaw > 0) {" in a
          and "row.basis = 'utc0';" in a and "row.basis = '24h';" in a)
    check("워커 — /kr/overseas-ref 각 item 에 basis('close'|'utc0'|'24h') · ovParse 가 basis 보존",
          "basis: String(x.basis || 'close')," in a and "basis," in rd("worker/index.js"))

    # 캡처 캔버스
    check("캡처 캔버스 — 행마다 기준 배지(btx·btw·roundRect 12px) · 등락률 바로 왼쪽 · 스파크 끝점을 btx-8 로 제한",
          "const btag = ovBasisTag(r);" in a and "const btx = priceRight - plw - 6 - btw;" in a
          and "if (btx > PAD + 78) {" in a
          and "const sx = PAD + g.measureText(nf.text).width + 10, ex = Math.min(priceRight - pw - 10, btx - 8);" in a
          and "g.fillText(btag, btx + btw / 2, yT + 30.5);" in a)
    check("캡처 캔버스 — 기준 범례 줄(legendTxt) + noteH 76 · 헤더 '추정가 · 등락률' · 부제에서 옛 basis 제거",
          "const topH = 156, noteH = 76, footH = 46;" in a
          and "g.fillText(capFit(g, ovS('legendTxt'), inner, 8.9, 800, 7).text, PAD, noteY + 13);" in a
          and "cardHeadR: '추정가 · 등락률'," in a and "cardHeadR: 'Est. · Change'," in a
          and "cardHeadR: '推算价 · 涨跌幅'," in a and "cardHeadR: '推定価格 · 騰落率'," in a
          and "g.fillText(capFit(g, ovS('cardHeadR'), 250, 8.6, 800, 7).text, W - PAD, 149);" in a)

    # 상세 시트
    check("상세 시트 — #ovsBasis 행(배지 + 정확한 기준 문구) · 헤더 페인트에서 basis 갱신",
          '<div class=\"ovs-basis-row\" id=\"ovsBasis\"></div>' in a
          and "const bEl = $('#ovsBasis');" in a
          and "<span class=\"ovs-basis-t\">${escHtml(basisLbl)}</span>" in a)
    check("상세 시트 — 통계칸 라벨도 정확한 기준 문구(ovRowBasisLabel → ovBasisLong)", "add(basisLbl, `${ovPctTxt(V.pct)}${diffTxt}`, cls);" in a)

    # CSS
    check("CSS — .ov-basis(+utc0·h24) · .ov-legend · .ov-d .ov-basis{margin-left:auto} · 옛 .ov-d .ov-p{margin-left:auto} 제거",
          ".ov-basis{" in css and ".ov-basis.utc0{" in css and ".ov-basis.h24{" in css
          and ".ov-legend{" in css and ".ov-legend .ov-lg{" in css
          and ".ov-d .ov-basis{ margin-left:auto; }" in css and ".ov-d .ov-p{ margin-left:auto; }" not in css
          and "white-space:nowrap; }" in css and ".ov-u{ min-width:0; color:var(--tx-3); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }" in css)
    check("CSS — .ovs-basis-row / .ovs-basis-t · PC 미디어쿼리 .ov-basis·.ov-legend 확대",
          ".ovs-basis-row{" in css and ".ovs-basis-t{ font-size:10.5px; font-weight:800; color:var(--tx); letter-spacing:-.2px; }" in css
          and "  .ov-basis{ height:15px; padding:0 4.5px; font-size:8.5px; }" in css
          and "  .ov-legend{ padding:0 16px 11px; font-size:10.5px; }" in css)


# ══════════════════════════════════════════════════════════════════════
# B) 브라우저 검사
# ══════════════════════════════════════════════════════════════════════
async def wait_until(pg, js, timeout=20000, step=200):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def bust_routes(pg, ver=VER):
    async def bust(route):
        u = route.request.url.split("?")[0] + f"?v={ver}&t={int(time.time())}"
        await route.continue_(url=u)
    await pg.route(re.compile(r"(v480_widgets|v486_news_rank|v483_report|app)\.(js|css)(\?.*)?$"), bust)
    await pg.route(re.compile(r"sw\.js(\?.*)?$"), lambda r: r.continue_(url=r.request.url.split("?")[0] + f"?t={int(time.time())}"))


async def save_dataurl(url, name):
    p = os.path.join(OUT, name)
    with open(p, "wb") as f:
        f.write(base64.b64decode(url.split(",", 1)[1]))
    print(f"   shot -> screenshots/{name}")
    return p


TILES_JS = r"""() => {
  const card = document.querySelector('#hOvWrap .ovcard');
  const tiles = [...document.querySelectorAll('#hOvWrap .ov-t')];
  const rows = tiles.map(t => {
    const nmEl = t.querySelector('.ov-n b'), b = t.querySelector('.ov-basis'), p = t.querySelector('.ov-p'),
          u = t.querySelector('.ov-u'), d = t.querySelector('.ov-d'), sp = t.querySelector('.ov-sp');
    const tr = t.getBoundingClientRect(), br = b ? b.getBoundingClientRect() : null,
          pr = p.getBoundingClientRect(), ur = u.getBoundingClientRect();
    const code = t.getAttribute('data-ovopen');
    const row = (OV.items || []).find(x => x.code === code) || {};
    return {
      code, name: nmEl.textContent.trim(), tag: b ? b.textContent.trim() : '', cls: b ? b.className : '',
      db: b ? b.getAttribute('data-ovbasis') : '', title: t.getAttribute('title'), basis: row.basis,
      pct: p.textContent.trim(), tw: Math.round(tr.width), th: Math.round(tr.height),
      sw: t.scrollWidth, cw: t.clientWidth, dsw: d.scrollWidth, dcw: d.clientWidth,
      b: br ? { l: br.left, r: br.right, t: br.top, b: br.bottom, w: br.width, h: br.height } : null,
      p: { l: pr.left, r: pr.right, t: pr.top, b: pr.bottom, w: pr.width, h: pr.height },
      u: { l: ur.left, r: ur.right, t: ur.top, b: ur.bottom, w: ur.width, has: !!u.textContent.trim() },
      svg: !!(sp && sp.querySelector('svg')), spH: sp ? Math.round(sp.getBoundingClientRect().height) : 0,
      bcol: b ? getComputedStyle(b).color : '', bbg: b ? getComputedStyle(b).backgroundColor : '',
      bbw: b ? getComputedStyle(b).borderTopWidth : ''
    };
  });
  const l = document.querySelector('#hOvWrap .ov-legend');
  const lr = l ? l.getBoundingClientRect() : null;
  const lgs = [...(l ? l.querySelectorAll('.ov-lg') : [])].map(e => {
    const bb = e.querySelector('.ov-basis');
    const txt = e.textContent.trim();
    return {
      b: bb ? bb.textContent.trim() : '',
      rest: bb ? txt.slice(bb.textContent.length).trim() : txt,
      sw: e.scrollWidth, cw: e.clientWidth,
    };
  });
  const lcols = [...(l ? l.querySelectorAll('.ov-basis') : [])].map(x => ({ cls: x.className, col: getComputedStyle(x).color }));
  const sub = document.querySelector('#hOvWrap .ov-sub');
  const cr = card.getBoundingClientRect();
  return {
    n: tiles.length, rows, open: !!card && !card.classList.contains('closed'),
    legend: l ? { txt: l.innerText.replace(/\n/g, ' | '), title: l.getAttribute('title'), aria: l.getAttribute('aria-label'),
                   w: Math.round(lr.width), h: Math.round(lr.height), sw: l.scrollWidth, cw: l.clientWidth, lgs, lcols } : null,
    sub: sub ? sub.textContent : '', cardW: Math.round(cr.width), cardL: cr.left, cardR: cr.right,
    docSw: document.documentElement.scrollWidth, docCw: document.documentElement.clientWidth
  };
}"""

OKX_UNIT_JS = r"""() => {
  const saved = OV.items;
  const out = {};
  try {
    const clone = JSON.parse(JSON.stringify(saved));
    OV.items = JSON.parse(JSON.stringify(clone));
    const mp = new Map();
    for (const r of OV.items) {
      const code = String(r.code).toUpperCase();
      if (OV_GATE_ONLY.includes(code)) continue;
      mp.set(ovSymOf(code), { last: 100, sod: 95, open: 90 });
    }
    // QQQ: sodUtc0 없음 → open24h 만 → 24h
    mp.set('QQQ', { last: 100, sod: NaN, open: 90 });
    // 005930: 국내 종가 · prevClose 있음 → close (환율 환산 유지)
    // CSOPSAMSUNG2L: 워커 basis utc0 (국내 종가 없음) · prevClose(USD) 있음 → 여전히 utc0 (예전엔 close 로 덮였다)
    // 035420: 워커 basis close 인데 prevClose 가 사라진 경우 → utc0 로 폴백
    const nav = OV.items.find(r => r.code === '035420'); if (nav) nav.prevClose = NaN;
    const n = applyOvOkx(mp);
    for (const r of OV.items) out[r.code] = { basis: r.basis, prev: r.prevClose, pu: r.prevCloseUnit, pct: r.pct, ex: r.ex };
    out.__n = n;
  } finally { OV.items = saved; }
  return out;
}"""

CAP_JS = r"""(async () => {
  const list0 = ovCapItems().list.map(r => r.code);
  try { await Promise.race([ovEnsureSparks(list0), new Promise((res) => setTimeout(res, 6000))]); } catch (_) {}
  window.__ft = []; window.__sp = []; window.__rr = [];
  const P = CanvasRenderingContext2D.prototype;
  const of = P.fillText, orr = P.roundRect;
  window.__sp = [];
  const oc = window.capSpark;
  window.capSpark = function (ctx, vals, cls, T, x, y, w, h, opt) {
    window.__sp.push({ x: Math.round(x * 10) / 10, w: Math.round(w * 10) / 10, y: Math.round(y * 10) / 10, h: Math.round(h * 10) / 10, n: vals.length, cls: cls });
    return oc.apply(this, arguments);
  };
  P.fillText = function (t, x, y, mw) {
    try { window.__ft.push({ t: String(t), x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, align: this.textAlign, font: this.font, w: Math.round(this.measureText(String(t)).width * 10) / 10 }); } catch (_) {}
    return of.apply(this, arguments);
  };
  P.roundRect = function (x, y, w, h, r) {
    try { window.__rr.push({ x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, w: Math.round(w * 10) / 10, h: Math.round(h * 10) / 10 }); } catch (_) {}
    return orr.apply(this, arguments);
  };
  let out = null;
  try { out = ovCapCanvas(); } finally { P.fillText = of; P.roundRect = orr; window.capSpark = oc; }
  if (!out) return null;
  return { url: out.cv.toDataURL('image/png'), ft: window.__ft, sp: window.__sp, rr: window.__rr,
           list: list0, W: out.cv.width, H: out.cv.height, name: out.name, text: out.text,
           items: list0.map(c => { const r = (OV.items || []).find(x => x.code === c) || {}; return { code: c, basis: r.basis, tag: ovBasisTag(r), name: ovName(r), pct: ovPctTxt(r.pct) }; }),
           legendTxt: ovS('legendTxt'), headR: ovS('cardHeadR'), note1: ovS('cardNote1'), note2: ovS('cardNote2') };
})()"""


def audit_tiles(ov, tag, expect_tag=None, allow_missing=False):
    rows = ov["rows"]
    n_ok = 0
    bad = []
    for r in rows:
        b = r["basis"] or "close"
        b = b if b in TAG_OF else "close"
        tag_ok = (r["tag"] == (expect_tag or TAG_OF[b])) and (r["db"] == b) and (r["cls"].split(" ") == ["ov-basis", CLS_OF[b]])
        geo_ok = bool(r["b"]) and r["b"]["w"] >= 14 and 11 <= r["b"]["h"] <= 17
        line_ok = bool(r["b"]) and abs(r["b"]["t"] - r["p"]["t"]) <= 2.5 and r["b"]["b"] <= r["p"]["b"] + 1.5
        adj_ok = bool(r["b"]) and (r["p"]["l"] - r["b"]["r"]) <= 8 and r["b"]["r"] <= r["p"]["l"] + 0.5
        u_ok = (not r["u"]["has"]) or (r["u"]["r"] <= r["b"]["l"] + 0.5)
        tile_ok = (r["sw"] <= r["cw"] + 1) and (r["dsw"] <= r["dcw"] + 1) and r["th"] <= 118
        title_ok = ("·" in (r["title"] or "")) and (r["title"] or "").endswith(r["pct"])
        if tag_ok and geo_ok and line_ok and adj_ok and u_ok and tile_ok and title_ok:
            n_ok += 1
        else:
            bad.append({"name": r["name"], "tag": r["tag"], "db": r["db"], "cls": r["cls"], "basis": r["basis"],
                        "b": r["b"], "p": r["p"], "u": r["u"], "sw": [r["sw"], r["cw"]], "dsw": [r["dsw"], r["dcw"]],
                        "th": r["th"], "title": r["title"], "ok": [tag_ok, geo_ok, line_ok, adj_ok, u_ok, tile_ok, title_ok]})
    return n_ok, bad


async def mobile_run(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:240]))
    await bust_routes(pg)
    await pg.goto(base_url, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)

    ver = await pg.evaluate("() => ({ app: VERSION, w: window.ML_V480 && window.ML_V480.version })")
    check(f"[{tag}] 버전 — app v4.9.9k · 위젯 4.9.9k", ver["app"] == "v4.9.9k" and ver["w"] == "4.9.9k", ver)

    # ── 🌙 홈 해외 추정가 — 타일 12종 기준 배지 ──
    await pg.evaluate("() => setNav('home')")
    okov = await wait_until(pg, "() => (OV.items || []).length === 40 && document.querySelectorAll('#hOvWrap .ov-t').length >= 12", 30000)
    await wait_until(pg, "() => { const s = [...document.querySelectorAll('#hOvWrap .ov-t .ov-sp')]; return s.length >= 12 && s.filter(x => x.querySelector('svg')).length >= 12; }", 40000)
    await pg.wait_for_timeout(800)
    ov = await pg.evaluate(TILES_JS) if okov else None
    if ov:
        rows = ov["rows"]
        n_ok, bad = audit_tiles(ov, tag)
        tags = sorted(set(r["tag"] for r in rows))
        check(f"[{tag}] 🏠 타일 12종 — 전부 기준 배지(종가/09시/24h) · 종목 basis 와 일치 · 글자·색상 클래스 정확",
              ov["open"] and len(rows) == 12 and n_ok == 12, {"ok": n_ok, "tags": tags, "bad": bad[:3]})
        check(f"[{tag}] 타일 배지 — 등락률 바로 왼쪽({len(rows)}/12) · 같은 줄 · 겹침 0 · 칸 넘침 0 · 높이 ≤ 118px",
              all(bool(r["b"]) for r in rows) and all((r["p"]["l"] - r["b"]["r"]) <= 8 for r in rows)
              and all(r["sw"] <= r["cw"] + 1 and r["dsw"] <= r["dcw"] + 1 for r in rows)
              and max(r["th"] for r in rows) <= 118,
              {"heights": [r["th"] for r in rows], "gaps": [round(r["p"]["l"] - r["b"]["r"], 1) for r in rows]})
        check(f"[{tag}] 타일 스파크라인 그대로 — 12/12 · 높이 24px · 배지 추가로 사라진 스파크 0",
              sum(1 for r in rows if r["svg"]) == 12 and all(22 <= r["spH"] <= 28 for r in rows),
              {"svg": sum(1 for r in rows if r["svg"]), "spH": [r["spH"] for r in rows]})
        # 세 가지 기준이 실제로 다 보이는지(주말 저녁: 국내=종가 · OKX=09시 · Gate=24h)
        kinds = {r["db"] for r in rows}
        check(f"[{tag}] 기본 12종에 세 기준 모두 표시 — {sorted(kinds)} · 배지 색 구분(종가/09시/24h)",
              kinds == {"close", "utc0", "24h"}
              and len({r["bcol"] for r in rows if r["db"] == "close"}) == 1
              and len({r["bcol"] for r in rows if r["db"] == "utc0"}) == 1
              and len({r["bcol"] for r in rows if r["db"] == "24h"}) == 1
              and len({r["bcol"] for r in rows}) == 3,
              {k: next((r["bcol"] for r in rows if r["db"] == k), "") for k in kinds})
        # 카드 부제 범례
        lg = ov["legend"]
        check(f"[{tag}] 카드 부제 범례 — [종가] 직전 종가 · [09시] 오늘 09시 · [24h] 24시간 전 (3개 · 한 줄 · 넘침 0)",
              lg is not None and len(lg["lgs"]) == 3
              and lg["lgs"][0]["b"] == "종가" and lg["lgs"][0]["rest"] == "직전 종가"
              and lg["lgs"][1]["b"] == "09시" and lg["lgs"][1]["rest"] == "오늘 09시"
              and lg["lgs"][2]["b"] == "24h" and lg["lgs"][2]["rest"] == "24시간 전"
              and lg["sw"] <= lg["cw"] + 1 and lg["h"] <= 26 and all(x["sw"] <= x["cw"] + 1 for x in lg["lgs"])
              and lg["title"] == "종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전",
              lg)
        check(f"[{tag}] 범례 배지 모양이 타일 배지와 같음 — ov-basis close/utc0/h24 3종 · 색상 구분",
              [c["cls"] for c in lg["lcols"]] == ["ov-basis close", "ov-basis utc0", "ov-basis h24"]
              and len({c["col"] for c in lg["lcols"]}) == 3, lg["lcols"])
        check(f"[{tag}] 카드 부제에서 옛 기준 문구 제거 — '국내 종가 · 해외 UTC 0시/24h' 없음 · 부제 '{ov['sub'][:70]}'",
              "UTC 0시/24h" not in ov["sub"] and "국내 종가 ·" not in ov["sub"] and "40종" in ov["sub"] and "출처 OKX" in ov["sub"],
              ov["sub"])

        await pg.evaluate("() => { const el = document.querySelector('#hOvWrap'); if (el) el.scrollIntoView({ block: 'start' }); }")
        await pg.wait_for_timeout(400)
        shot = os.path.join(OUT, f"v499k-{tag}-ov-tiles.png")
        await pg.locator('#hOvWrap').screenshot(path=shot)
        print("SHOT=" + shot)

        # ── OKX 직결 basis 단위 검증 ──
        u = await pg.evaluate(OKX_UNIT_JS)
        check(f"[{tag}] OKX 직결 basis — 005930(국내 종가)=close · CSOPSAMSUNG2L(2X·국내 종가 없음)=utc0 · QQQ(sod 없음)=24h · 035420(prevClose 없음)=utc0",
              u.get("005930", {}).get("basis") == "close" and u.get("CSOPSAMSUNG2L", {}).get("basis") == "utc0"
              and u.get("QQQ", {}).get("basis") == "24h" and u.get("035420", {}).get("basis") == "utc0"
              and u.get("KR200", {}).get("basis") == "close" and u.get("EWY", {}).get("basis") == "close"
              and u.get("__n", 0) >= 30,
              {k: u.get(k) for k in ("005930", "CSOPSAMSUNG2L", "QQQ", "035420", "KR200", "EWY", "__n")})

        # ── 국내 카테고리: 2X ETF 는 종가가 아니라 09시/24h ──
        await pg.evaluate("() => { const c = document.querySelector('#hOvWrap .ov-cat[data-ovcat=\"kr\"]'); if (c) c.click(); }")
        okkr = await wait_until(pg, "() => document.querySelectorAll('#hOvWrap .ov-t').length === 10 && document.querySelectorAll('#hOvWrap .ov-t .ov-basis').length === 10", 15000)
        kr = await pg.evaluate(TILES_JS) if okkr else None
        if kr:
            nm = {r["name"]: r for r in kr["rows"]}
            check(f"[{tag}] 국내 카테고리 — 삼성전자=종가 · 삼성전자 2X·SK하이닉스 2X=종가 아님(09시/24h) · 10/10 배지",
                  len(kr["rows"]) == 10 and nm.get("삼성전자", {}).get("tag") == "종가"
                  and nm.get("삼성전자 2X", {}).get("tag") in ("09시", "24h") and nm.get("SK하이닉스 2X", {}).get("tag") in ("09시", "24h")
                  and nm.get("한국 ETF(EWY)", {}).get("tag") == "종가",
                  {r["name"]: r["tag"] for r in kr["rows"]})
            n2, bad2 = audit_tiles(kr, tag)
            check(f"[{tag}] 국내 카테고리 타일 10종 — 배지 정렬·겹침·넘침 0", n2 == 10, {"ok": n2, "bad": bad2[:2]})
            await pg.locator('#hOvWrap').screenshot(path=os.path.join(OUT, f"v499k-{tag}-ov-kr.png"))
        else:
            check(f"[{tag}] 국내 카테고리 타일 10종 기준 배지", False, "10종 로드 실패")
        await pg.evaluate("() => { const c = document.querySelector('#hOvWrap .ov-cat[data-ovcat=\"all\"]'); if (c) c.click(); }")
        await wait_until(pg, "() => document.querySelectorAll('#hOvWrap .ov-t').length === 12 && document.querySelectorAll('#hOvWrap .ov-t .ov-basis').length === 12", 15000)
        await pg.wait_for_timeout(500)

        # ── 📷 캡처 카드 — 행마다 배지 + 범례 ──
        cap = await pg.evaluate(CAP_JS)
        if cap:
            await save_dataurl(cap["url"], f"v499k-{tag}-cap-ovref.png")
            W, H = cap["W"], cap["H"]
            ft = cap["ft"]
            list_items = cap["items"]
            # 각 행 i: yT = 156 + i*40, 배지 baseline = yT + 30.5
            good = 0
            bad = []
            for i, it in enumerate(list_items):
                yT = 156 + i * 40
                calls = [t for t in ft if t["t"] == it["tag"] and t["align"] == "center" and abs(t["y"] - (yT + 30.5)) <= 0.6]
                if len(calls) != 1:
                    bad.append([it["code"], "tag calls", len(calls)]); continue
                tc = calls[0]
                bw2 = tc["w"] + 10
                bx0, bx1 = tc["x"] - bw2 / 2, tc["x"] + bw2 / 2
                by0, by1 = tc["y"] - 9, tc["y"] + 3
                # 등락률 줄(오른쪽 정렬, yT+31) — 같은 행의 마지막 right 정렬 pct
                plines = [t for t in ft if t["align"] == "right" and abs(t["y"] - (yT + 31)) <= 0.5 and t["t"].endswith("%")]
                price = [t for t in ft if t["align"] == "right" and abs(t["y"] - (yT + 17)) <= 0.5]
                code = [t for t in ft if t["align"] == "left" and abs(t["y"] - (yT + 31)) <= 0.5]
                name = [t for t in ft if t["align"] == "left" and abs(t["y"] - (yT + 17)) <= 0.5]
                if not plines:
                    bad.append([it["code"], "no pct line"]); continue
                pl = plines[-1]
                pl_left = pl["x"] - pl["w"]
                # 배지 ↔ 등락률: 배지 오른쪽이 등락률 왼쪽에 6px 왼쪽
                gap = pl_left - bx1
                ok_gap = 3 <= gap <= 8
                # 코드(왼쪽) ↔ 배지
                cd_right = max((c["x"] + c["w"] for c in code), default=0)
                ok_code = bx0 >= cd_right + 4
                # 이름(윗줄) ↔ 배지(아랫줄): 세로 분리
                nm_bottom = max((n["y"] + 3 for n in name), default=0)
                ok_name = by0 >= nm_bottom - 1.5
                # 스파크 ↔ 배지
                sps = [s for s in cap["sp"] if abs(s["y"] - (yT + 8)) <= 1.5]
                ok_sp = all(s["x"] + s["w"] <= bx0 - 3 for s in sps)
                # 배지 박스가 행 범위 안
                ok_row = by0 >= yT + 1 and by1 <= yT + 40 - 1 and bx0 > 22 and bx1 <= 342
                if ok_gap and ok_code and ok_name and ok_sp and ok_row:
                    good += 1
                else:
                    bad.append({"code": it["code"], "gap": round(gap, 2), "ok": [ok_gap, ok_code, ok_name, ok_sp, ok_row],
                                "bx": [bx0, bx1, by0, by1], "cd": cd_right, "sp": [(s["x"] + s["w"]) for s in sps]})
            check(f"[{tag}] 📷 캡처 카드 — 12행 전부 등락률 바로 왼쪽 기준 배지(종가/09시/24h) · 겹침 0(등락률·코드·이름·스파크)",
                  len(list_items) == 12 and good == 12 and W == 1080, {"ok": good, "bad": bad[:3], "W": W, "H": H})
            # 범례 줄 · 헤더
            lc = [t for t in ft if t["t"] == cap["legendTxt"]]
            hr = [t for t in ft if t["t"] == cap["headR"]]
            check(f"[{tag}] 📷 캡처 카드 — 기준 범례 줄 '{cap['legendTxt']}' (잘림 없음) · 헤더 '{cap['headR']}' · 안내 3줄",
                  len(lc) == 1 and len(hr) == 1 and "…" not in lc[0]["t"] and lc[0]["w"] <= 388
                  and abs(lc[0]["y"] - (156 + 12 * 40 + 20 + 13)) <= 0.5
                  and any(t["t"].endswith("환산.") for t in ft) and any(t["t"].endswith("아닙니다.") for t in ft)
                  and len([t for t in ft if t["align"] == "left" and 640 <= t["y"] <= 700 and t["font"].startswith(("600", "800"))]) >= 3,
                  {"lc": lc[:1], "hr": hr[:1], "H": H})
            check(f"[{tag}] 📷 캡처 카드 행 기준 — 목록 basis 와 일치(종가 {sum(1 for x in list_items if x['basis']=='close')} · 09시 {sum(1 for x in list_items if x['basis']=='utc0')} · 24h {sum(1 for x in list_items if x['basis']=='24h')})",
                  all(x["tag"] == TAG_OF.get(x["basis"], "종가") for x in list_items)
                  and all(any(t["t"] == x["tag"] for t in ft) for x in list_items),
                  [x["tag"] for x in list_items])
        else:
            check(f"[{tag}] 📷 캡처 카드 기준 배지", False, "ovCapCanvas() null")

        # ── 상세 시트 — 종목별 정확한 기준 문구 ──
        async def open_sheet(code):
            await pg.evaluate(f"() => {{ const t = document.querySelector('#hOvWrap .ov-t[data-ovopen=\"{code}\"]'); if (t) t.click(); }}")
            ok = await wait_until(pg, f"() => {{ const el = document.querySelector('#ovsBasis'); return !!(el && el.textContent.trim()) && CH.item && CH.item.key === '{code}'; }}", 15000)
            await pg.wait_for_timeout(700)
            info = await pg.evaluate("""() => {
              const el = document.querySelector('#ovsBasis'), b = el ? el.querySelector('.ov-basis') : null, t = el ? el.querySelector('.ovs-basis-t') : null;
              const top = document.querySelector('.ovs-top'); const tr = top ? top.getBoundingClientRect() : null, er = el ? el.getBoundingClientRect() : null;
              const st = document.querySelector('#ovsStats'); const stats = st ? st.innerText.replace(/\\n/g, ' | ') : '';
              return { badge: b ? b.textContent.trim() : '', cls: b ? b.className : '', db: b ? b.getAttribute('data-ovbasis') : '',
                       phrase: t ? t.textContent.trim() : '', txt: el ? el.innerText.replace(/\\n/g, ' | ') : '',
                       inTop: !!(er && tr && er.top >= tr.top - 1 && er.bottom <= tr.bottom + 1),
                       sw: el ? el.scrollWidth : 0, cw: el ? el.clientWidth : 0,
                       stats, meta: (document.querySelector('#ovsMeta') || {}).innerText || '' };
            }""")
            return ok, info

        ok1, inf1 = await open_sheet("005930")
        check(f"[{tag}] 상세 시트(삼성전자) — 상단 기준 행 [종가] 직전 국내 종가 대비 · 겹침/넘침 0 · 통계칸 라벨 일치",
              ok1 and inf1["badge"] == "종가" and inf1["phrase"] == "직전 국내 종가 대비" and inf1["cls"] == "ov-basis close"
              and inf1["db"] == "close" and inf1["inTop"] and inf1["sw"] <= inf1["cw"] + 1
              and "직전 국내 종가 대비" in inf1["stats"], inf1)
        await pg.screenshot(path=os.path.join(OUT, f"v499k-{tag}-sheet-close.png"))
        await pg.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }")
        await pg.wait_for_timeout(500)

        ok2, inf2 = await open_sheet("QQQ")
        check(f"[{tag}] 상세 시트(QQQ) — [09시] 오늘 09시(UTC 0시) 대비",
              ok2 and inf2["badge"] == "09시" and inf2["phrase"] == "오늘 09시(UTC 0시) 대비" and inf2["cls"] == "ov-basis utc0"
              and inf2["db"] == "utc0" and inf2["inTop"] and inf2["sw"] <= inf2["cw"] + 1
              and "오늘 09시(UTC 0시) 대비" in inf2["stats"], inf2)
        await pg.screenshot(path=os.path.join(OUT, f"v499k-{tag}-sheet-utc0.png"))
        await pg.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }")
        await pg.wait_for_timeout(500)

        ok3, inf3 = await open_sheet("NAS100")
        check(f"[{tag}] 상세 시트(나스닥100) — [24h] 24시간 전 대비",
              ok3 and inf3["badge"] == "24h" and inf3["phrase"] == "24시간 전 대비" and inf3["cls"] == "ov-basis h24"
              and inf3["db"] == "24h" and inf3["inTop"] and inf3["sw"] <= inf3["cw"] + 1
              and "24시간 전 대비" in inf3["stats"], inf3)
        await pg.screenshot(path=os.path.join(OUT, f"v499k-{tag}-sheet-24h.png"))
        await pg.evaluate("() => { const c = document.querySelector('#sheetClose'); if (c) c.click(); }")
        await pg.wait_for_timeout(400)

        # ── 접힌 카드 미니에도 기준 배지 ──
        await pg.evaluate("() => ovSetOpen(false)")
        await pg.wait_for_timeout(400)
        mini = await pg.evaluate("() => { const m = document.querySelector('#hOvWrap .ov-mini'); return m ? { n: m.querySelectorAll('.ov-basis').length, tags: [...m.querySelectorAll('.ov-basis')].map(x => x.textContent.trim()), sw: m.scrollWidth, cw: m.clientWidth } : null; }")
        check(f"[{tag}] 접힌 카드 미니 3종 — 기준 배지 3개 · 넘침 0",
              mini is not None and mini["n"] == 3 and all(t in ("종가", "09시", "24h") for t in mini["tags"]) and mini["sw"] <= mini["cw"] + 1, mini)
        await pg.locator('#hOvWrap').screenshot(path=os.path.join(OUT, f"v499k-{tag}-ov-closed.png"))
        await pg.evaluate("() => ovSetOpen(true)")
        await pg.wait_for_timeout(300)

        check(f"[{tag}] JS 페이지 예외 0", len(perr) == 0, perr[:3])
        serrs = [e for e in errs if "429" not in e and "upbit" not in e.lower() and "cors" not in e.lower() and "failed to load resource" not in e.lower()]
        check(f"[{tag}] 사이트 콘솔 오류 0(외부 429·CORS 제외)", len(serrs) == 0, serrs[:3])
    else:
        check(f"[{tag}] 🌙 해외 추정가 타일 기준 배지", False, "OV.items != 40 또는 타일 미달")
    await ctx.close()


LANG_EXPECT = {
    "en": {"tags": {"close": "Close", "utc0": "09:00", "24h": "24h"},
           "legend": "Close=prev close · 09:00=today 09:00 KST · 24h=24h ago",
           "lgs": [["Close", "prev close"], ["09:00", "today 09:00 KST"], ["24h", "24h ago"]],
           "sheet": ("Close", "vs previous Korean close")},
    "zh": {"tags": {"close": "收盘", "utc0": "09点", "24h": "24h"},
           "legend": "收盘=前收盘 · 09点=今日09:00 · 24h=24小时前",
           "lgs": [["收盘", "前收盘"], ["09点", "今日09:00"], ["24h", "24小时前"]],
           "sheet": ("收盘", "较前一国内收盘")},
    "ja": {"tags": {"close": "終値", "utc0": "09時", "24h": "24h"},
           "legend": "終値=前回終値 · 09時=本日09:00 · 24h=24時間前",
           "lgs": [["終値", "前回終値"], ["09時", "本日09時"], ["24h", "24時間前"]],
           "sheet": ("終値", "前回の国内終値比")},
}


async def lang_run(browser, base_url, tag, lang):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                    has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA, timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await bust_routes(pg)
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + "lang=" + lang, wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => setNav('home')")
    okov = await wait_until(pg, "() => (OV.items || []).length === 40 && document.querySelectorAll('#hOvWrap .ov-t').length >= 12 && document.querySelectorAll('#hOvWrap .ov-t .ov-basis').length >= 12", 30000)
    await pg.wait_for_timeout(600)
    ov = await pg.evaluate(TILES_JS) if okov else None
    exp = LANG_EXPECT[lang]
    if ov:
        n_ok, bad = audit_tiles(ov, tag, expect_tag=None)
        # 언어별 태그 기대값으로 다시 검사
        badl = []
        good = 0
        for r in ov["rows"]:
            b = r["basis"] if r["basis"] in exp["tags"] else "close"
            if r["tag"] == exp["tags"][b] and r["db"] == b and (r["p"]["l"] - r["b"]["r"]) <= 8 and r["sw"] <= r["cw"] + 1 and r["dsw"] <= r["dcw"] + 1:
                good += 1
            else:
                badl.append([r["name"], r["tag"], r["db"], r["sw"], r["cw"]])
        lg = ov["legend"]
        check(f"[{tag}/{lang}] 타일 12종 기준 배지 {list(exp['tags'].values())} · 겹침/넘침 0 ({good}/12)",
              good == 12 and len(ov["rows"]) == 12, badl[:3])
        check(f"[{tag}/{lang}] 카드 부제 범례 '{exp['legend']}' · 3개 한 줄 · 넘침 0",
              lg is not None and lg["title"] == exp["legend"] and lg["sw"] <= lg["cw"] + 1
              and [[x["b"], x["rest"]] for x in lg["lgs"]] == exp["lgs"], lg)
        await pg.evaluate("() => { const el = document.querySelector('#hOvWrap'); if (el) el.scrollIntoView({ block: 'start' }); }")
        await pg.wait_for_timeout(300)
        await pg.locator('#hOvWrap').screenshot(path=os.path.join(OUT, f"v499k-{tag}-ov-tiles-{lang}.png"))
        await pg.evaluate("() => { const t = document.querySelector('#hOvWrap .ov-t[data-ovopen=\"005930\"]'); if (t) t.click(); }")
        oks = await wait_until(pg, "() => { const el = document.querySelector('#ovsBasis'); return !!(el && el.textContent.trim()); }", 15000)
        inf = await pg.evaluate("() => { const el = document.querySelector('#ovsBasis'); const b = el ? el.querySelector('.ov-basis') : null; const t = el ? el.querySelector('.ovs-basis-t') : null; return { badge: b ? b.textContent.trim() : '', phrase: t ? t.textContent.trim() : '', sw: el ? el.scrollWidth : 0, cw: el ? el.clientWidth : 0 }; }") if oks else {}
        check(f"[{tag}/{lang}] 상세 시트 기준 '{inf.get('badge', '')} {inf.get('phrase', '')}'",
              oks and inf.get("badge") == exp["sheet"][0] and inf.get("phrase") == exp["sheet"][1] and inf.get("sw", 0) <= inf.get("cw", 0) + 1, inf)
        check(f"[{tag}/{lang}] JS 예외 0", len(perr) == 0, perr[:2])
    else:
        check(f"[{tag}/{lang}] 해외 추정가 타일 기준 배지", False, "로드 실패")
    await ctx.close()


async def pc_run(browser, base_url, tag):
    ctx = await browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1,
                                    has_touch=False, is_mobile=False, locale="ko-KR", timezone_id="Asia/Seoul")
    pg = await ctx.new_page()
    errs, perr = [], []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: perr.append(str(e)[:220]))
    await bust_routes(pg)
    sep = "&" if "?" in base_url else "?"
    await pg.goto(base_url + sep + "t=" + str(int(time.time())), wait_until="domcontentloaded")
    await pg.wait_for_function("typeof VERSION !== 'undefined' && typeof setNav === 'function'", timeout=30000)
    await pg.wait_for_timeout(800)
    await pg.evaluate("() => setNav('home')")
    okov = await wait_until(pg, "() => (OV.items || []).length === 40 && document.querySelectorAll('#hOvWrap .ov-t').length >= 12 && document.querySelectorAll('#hOvWrap .ov-t .ov-basis').length >= 12", 30000)
    await wait_until(pg, "() => { const s = [...document.querySelectorAll('#hOvWrap .ov-t .ov-sp')]; return s.length >= 12 && s.filter(x => x.querySelector('svg')).length >= 12; }", 40000)
    await pg.wait_for_timeout(600)
    ov = await pg.evaluate(TILES_JS) if okov else None
    if ov:
        n_ok, bad = audit_tiles(ov, tag)
        lg = ov["legend"]
        check(f"[{tag}] PC 1440 — 타일 12종 기준 배지({n_ok}/12) · 겹침/넘침 0 · 타일 높이 ≤ 118px",
              n_ok == 12 and len(ov["rows"]) == 12 and max(r["th"] for r in ov["rows"]) <= 118 and ov["docSw"] <= ov["docCw"], {"bad": bad[:2], "h": [r["th"] for r in ov["rows"][:3]]})
        check(f"[{tag}] PC 1440 — 카드 부제 범례 3개 · 넘침 0",
              lg is not None and len(lg["lgs"]) == 3 and lg["sw"] <= lg["cw"] + 1, lg)
        await pg.evaluate("() => { const el = document.querySelector('#hOvWrap'); if (el) el.scrollIntoView({ block: 'start' }); }")
        await pg.wait_for_timeout(300)
        await pg.locator('#hOvWrap').screenshot(path=os.path.join(OUT, f"v499k-{tag}-pc-ov-tiles.png"))
        check(f"[{tag}] JS 예외 0", len(perr) == 0, perr[:2])
    else:
        check(f"[{tag}] PC 1440 해외 추정가 기준 배지", False, "로드 실패")
    await ctx.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    try:
        if not args.skip_static:
            static_checks()
        base = LIVE
        if args.local:
            httpd = serve(args.dir)
            base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            b = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader"])
            try:
                if args.only in ("", "mobile"):
                    await mobile_run(b, base, tag)
                    for lg in ("en", "zh", "ja"):
                        await lang_run(b, base, tag, lg)
                if args.only in ("", "pc"):
                    await pc_run(b, base, tag)
            finally:
                await b.close()
    finally:
        if httpd:
            httpd.shutdown()
    rep = {"version": "v4.9.9k", "tag": tag, "pass": len(PASS), "fail": len(FAIL), "failed": FAIL,
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        with open(os.path.join(OUT, f"v499k-{tag}-report.json"), "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"\n=== PASS {len(PASS)} · FAIL {len(FAIL)} ===")
    if FAIL:
        print("FAILED: " + " | ".join(FAIL[:20]))
    sys.exit(0 if not FAIL else 1)


if __name__ == "__main__":
    asyncio.run(main())

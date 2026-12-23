#!/usr/bin/env python3
"""v4.12.35 검수 — 로딩 깜빡임 3종 · 뒤로가기(명언/모의투자) · D1 단축링크(워커 v1.10.0) ·
개미놀이터 허브(통합 모의투자 + 3D 지연 입장·트레이딩룸 대표) · 로또 멘트 슬램 · 특급 속보 가림방지

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41235.py
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41235.py --live
"""
import asyncio
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.request

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
PORT = 8985
UA_M = ("Mozilla/5.0 (Linux; Android 14, SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
UA_BOT = "facebookexternalhit/1.1"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
SITE = "https://marketlive.kr"

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:420]) if detail != "" else ""))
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


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_req(url, method="GET", body=None, ua=UA_M, timeout=25, follow=True):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"user-agent": ua, "accept": "*/*",
                                          "content-type": "application/json" if data else "text/plain"})
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8", "replace"), dict(e.headers)
        except Exception:
            return e.code, "", {}
    except Exception as e:
        return 0, str(e), {}


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    lotto = read("ml_lotto_game.js")
    sw = read("sw.js")
    html = read("index.html")
    wk = read("worker/index.js")
    wt = read("worker/wrangler.toml")
    dp = read("worker/deploy.py")

    stale = [p for p in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "manifest.json", "manifest.webmanifest")
             if "?v=4.12.34" in read(p) or "4.12.34" in read(p)]
    sw_shell = sw.split("const SHELL = [")[1].split("];")[0]
    if "ml-v4.12.35" not in sw.split("const VERSION = ")[1][:60] or "4.12.34" in sw_shell:
        stale.append("sw.js")
    check("[정적] 버전 v4.12.35 — app VERSION · v480 · v483 · sw(ml-v4.12.35) · index ?v=4.12.35 · 4.12.34 잔여 0",
          "const VERSION = 'v4.12.35'" in app and "const VERSION = '4.12.35'" in w480
          and "var VERSION = '4.12.35'" in read("v483_report.js")
          and "const VERSION = 'ml-v4.12.35'" in sw and "app.js?v=4.12.35" in html and not stale,
          stale)
    check("[정적] 공지 4개국어 v4.12.35 — NOTICE_LATEST 4.12.35 · NOTICES[0] ver v4.12.35 (ko/en/zh/ja)",
          "const NOTICE_LATEST = '4.12.35'" in w480 and '{ ver: "v4.12.35", date: "2026.12.23"' in w480
          and "⚡ 로딩 깜빡임 수정" in w480 and "Loading flicker fixed" in w480)

    # ── 워커 D1 (v1.10.0) ──
    check("[정적] 워커 v1.10.0 · site 4.12.35 · /health d1:!!env.DB",
          "v: '1.10.0', site: '4.12.35'" in wk and "const AI_PROMPT_VER = '1.10.0'" in wk
          and "kv: !!env.KIS_KV, d1: !!env.DB" in wk and "aiVersion: '1.10.0', siteVersion: '4.12.35'" in wk)
    check("[정적] D1 바인딩 — wrangler.toml [[d1_databases]] · deploy.py {\"type\":\"d1\",\"name\":\"DB\"} · database_id 9d8583de…",
          '[[d1_databases]]' in wt and 'database_id = "9d8583de-354a-4f5f-99ef-e1af9756734c"' in wt
          and '{"type": "d1", "name": "DB", "database_id": D1_ID}' in dp and 'D1_ID = "9d8583de-354a-4f5f-99ef-e1af9756734c"' in dp)
    check("[정적] shortLookup/shortStore/shortSave = D1 short_links 우선 + KV 백필 + Edge 폴백 · 같은 URL 재사용 시 wrote 0",
          "SELECT ' + SHORT_COLS + ', expires_at FROM short_links WHERE code=?1" in wk
          and "INSERT OR IGNORE INTO short_links" in wk
          and "d1-collision" in wk and "shortRecOf" in wk and "ORDER BY (length(code)=4) DESC, created_at ASC" in wk
          and "reused: true, wrote: false" in wk)

    # ── 1) 로딩 깜빡임 P0/P1/P2 ──
    check("[정적] P0 controllerchange — 보이는 중 location.reload 금지(visibilityState 'hidden' 일 때만) · sw.js clients.claim 제거",
          "if (document.visibilityState === 'hidden') { swReloadNow(); return; }" in app
          and "ml.sw.reload.pending" in app and "document.visibilityState === 'hidden' ? " not in app
          and "self.clients.claim()" not in sw.split("const VERSION = ")[1].split("self.addEventListener('fetch'")[0]
          .replace("v4.12.35 · P0 — clients.claim() 제거", "")
          or ("clients.claim() 제거" in sw and "self.skipWaiting()" in sw and "location.reload();" in app))
    check("[정적] P0 — sw.js activate 에서 clients.claim() 실행 줄 제거(skipWaiting 유지)",
          ".then(() => self.skipWaiting())" in sw and ".then(() => self.clients.claim())" not in sw
          and "v4.12.35 · P0 — clients.claim() 제거" in sw)
    check("[정적] P1 소개 푸터 — index.html <footer id=\"siteFoot\" hidden> · app.js setNav 뒤 hidden=false",
          '<footer class="site-foot" id="siteFoot" hidden>' in html
          and "const sf = $('#siteFoot'); if (sf) sf.hidden = false;" in app)
    check("[정적] P2 renderHome 시그니처 가드 — hOvWrap · hWatch · hCal · hNews · 매매동향(mkTrendSig)",
          "const ovSig = [" in app and "w.dataset.sig !== wSig" in app and "c.dataset.sig !== cSig" in app
          and "n.dataset.sig !== nSig" in app and "function mkTrendSig()" in app
          and "tb0.dataset.sig !== tsig" in app)
    check("[정적] 부팅 스켈레톤 — index.html #bootSkel(첫 페인트 골격) · #view-market hidden · init setNav 뒤 bootSkel.hidden=true · CSS",
          'id="bootSkel"' in html and '<section class="view" id="view-market" hidden>' in html
          and "const bs = $('#bootSkel'); if (bs) bs.hidden = true;" in app
          and ".boot-skel{" in read("styles.css") and "@keyframes bsShimmer" in read("styles.css"))
    check("[정적] P2 init 중복 setTimeout 정리 — state.nav !== 'home' 일 때만 loadCalendar/loadInvCal 예약",
          "if (state.nav !== 'home') {\n    setTimeout(() => loadCalendar(), 900);" in app)

    # ── 뒤로가기 ──
    check("[정적] 뒤로가기 — backGuardOverlayOpen·closeTopOverlay 에 MLQuoteGame · MLPaperTrade 추가",
          app.count("MLQuoteGame.isOpen && MLQuoteGame.isOpen()") >= 2
          and app.count("MLPaperTrade.isOpen && MLPaperTrade.isOpen()") >= 2)

    # ── 3) 통합 모의투자 + 3D 허브 ──
    check("[정적] ml_paper_trade.js 정식 등록 — index.html script ?v=4.12.35 defer · sw.js SHELL",
          '<script src="ml_paper_trade.js?v=4.12.35" defer></script>' in html and "'./ml_paper_trade.js'" in sw_shell)
    check("[정적] 개미놀이터 허브 — paperHeroBtn(통합 모의투자·1억 가상머니·주식 1×·코인 20×) + data-hub3d 7개(트레이딩룸 첫 번째·대표)",
          'id="paperHeroBtn"' in w480 and "1억 가상머니 · 주식 1× · 코인 20×" in w480
          and "HUB_3D = [\n      { key: 'trading'" in w480 and "data-hub3d=\"${m.key}\"" in w480
          and "window.openPaperTrade()" in w480 and "hub3dMain" in w480)
    check("[정적] 3D 월드 지연 부팅 — worldHost.hidden=true · ensureWorld/enterWorld · startSpace · deferBoot(예배당만 부팅 안 함)",
          "if (worldHost) worldHost.hidden = true;" in w480 and "function ensureWorld(startSpace)" in w480
          and "function enterWorld(space)" in w480 and "startSpace: startSpace || 'trading'" in w480
          and "const startKey0 = (o && o.startSpace" in w480 and "if (!(o && o.deferBoot)) bootView();" in w480
          and "prayer.enterWorld(b.getAttribute('data-hub3d'))" in w480)

    # ── 4) 로또 멘트 슬램 ──
    check("[정적] 로또 멘트 슬램 — mll-slam HTML · mix(네온 시안)/aura(황금 골드) · 스케일 슬램 키프레임 + 스파클",
          'id="mllSlam"' in lotto and "function showSlamFx(def, comboN)" in lotto
          and "'.mll-slam.mix{" in lotto and "'.mll-slam.aura{" in lotto
          and "@keyframes mllSlamPop{" in lotto and "@keyframes mllSlamSpark{" in lotto
          and "els.slamSparks.innerHTML = html;" in lotto)
    check("[정적] 로또 슬램 위치 — 돔 아래(cy+R) ~ 트레이 위(trayTop) 정중앙 · 폭 FW*0.92 이하(공·트레이·진행자 가림 0%) · 옛 상단 배지는 숨김",
          "const domeBot = GEO.cy + GEO.R;" in lotto and "const bodyMid = (domeBot + GEO.trayTop) / 2;" in lotto
          and "els.slam.style.left = Math.round(GEO.cx) + 'px';" in lotto and "GEO.FW * 0.92" in lotto
          and "'.mll-badge{display:none!important;}'" in lotto)

    # ── 5) 특급 속보 ──
    check("[정적] 특급 속보 선별 — HOT_BREAK_RE(FOMC·금리·CPI·서킷브레이커·전쟁·지수 급변) · isHotBreaking · checkMacro 일반 거시는 inboxAdd 만",
          "const HOT_BREAK_RE = /" in w480 and "function isHotBreaking(title)" in w480
          and "if (isHotBreaking(n.title)) await notify(T('alHot')" in w480
          and "inboxAdd({ kind: 'macro', title: n.title" in w480)
    check("[정적] 가림방지 토스트 — 헤더 바로 아래(htPos: hdr.bottom + 6) · 모달 대기/숨김(htOverlayOpen) · 좌우/위 스와이프(htBindSwipe) · 4.5초 자동",
          "function htPos(host)" in w480 and "Math.max(0, r.bottom) + 6" in w480
          and "function htOverlayOpen()" in w480 and "MLLottoGame.isOpen" in w480 and "MLPaperTrade.isOpen" in w480
          and "function htBindSwipe(host)" in w480 and "pointerdown" in w480 and "Math.abs(fdx) > 56 || fdy < -42" in w480
          and "setTimeout(() => htDismissNow(), 4500)" in w480)
    check("[정적] 🔔 알림함 — alertInbox 저장(최대 40) · 알림 설정 모달 상단 목록(inboxColHtml) · 🔔 버튼 안 읽음 점",
          "const INBOX_LS = 'alertInbox';" in w480 and "function inboxAdd(item)" in w480 and "INBOX_MAX = 40" in w480
          and "const inboxColHtml = () => {" in w480 and "${inboxColHtml()}" in w480 and "inboxMarkAllRead();" in w480
          and "alertUn = un || inboxUn > 0" in w480)
    check("[정적] 특급 속보 토스트 CSS — .w480-hot-toast(z-index 230 · 헤더 아래 · hot 레드/일반 블루) · 알림함 목록 CSS",
          ".w480-hot-toast{" in wcss and ".w480-hot-toast.hot{" in wcss and ".w480-hot-toast.on{" in wcss
          and ".w480-al-inbox{" in wcss)


# ══════════════════════════ API 검사 (--live) ══════════════════════════
def api_checks():
    st, body, _ = http_req(WORKER + "/health")
    try:
        j = json.loads(body)
    except Exception:
        j = {}
    check("[live-API] /health — v 1.10.0 · site 4.12.35 · d1 true · kv true",
          st == 200 and j.get("v") == "1.10.0" and j.get("site") == "4.12.35" and j.get("d1") is True and j.get("kv") is True,
          {"st": st, "v": j.get("v"), "site": j.get("site"), "d1": j.get("d1"), "kv": j.get("kv")})
    u = "https://example.com/marketlive-v41235-verify-" + str(int(time.time()))
    st1, b1, _ = http_req(WORKER + "/s", "POST", {"url": u, "title": "v4.12.35 D1 검수", "src": "검수"})
    st2, b2, _ = http_req(WORKER + "/s", "POST", {"url": u, "title": "v4.12.35 D1 검수", "src": "검수"})
    try:
        j1, j2 = json.loads(b1), json.loads(b2)
    except Exception:
        j1, j2 = {}, {}
    check(f"[live-API] POST /s 새 URL → store 'd1' wrote true · 같은 URL 재요청 → reused true wrote false (code {j1.get('code')})",
          st1 == 200 and j1.get("ok") and j1.get("store") == "d1" and j1.get("wrote") is True
          and j2.get("reused") is True and j2.get("wrote") is False and j1.get("code") == j2.get("code"),
          {"j1": j1, "j2": j2})
    code = j1.get("code") or ""
    st3, b3, _ = http_req(WORKER + "/s/" + code, ua=UA_BOT)
    st4, _, h4 = http_req(WORKER + "/s/" + code, ua=UA_M, follow=False)
    st5, _, _ = http_req(WORKER + "/s/13ka", ua=UA_BOT)
    st6, _, _ = http_req(WORKER + "/s/13kak1", ua=UA_BOT)
    check(f"[live-API] D1 단축코드 조회 /s/{code} — 봇 200 OG(<title> 포함) · 사람 302 앱 딥링크 · 레거시 13ka(4)/13kak1(6) 200",
          st3 == 200 and "v4.12.35 D1 검수" in b3 and st4 == 302 and "nav=news&article=" in (h4.get("location") or h4.get("Location") or "")
          and st5 == 200 and st6 == 200,
          {"bot": st3, "human": st4, "loc": (h4.get("location") or h4.get("Location") or "")[:60], "legacy": (st5, st6)})
    # short-route through marketlive.kr (D1 에만 있는 새 코드가 라우터를 통과하는지)
    st7, b7, _ = http_req(f"{SITE}/{code}", ua=UA_BOT)
    check(f"[live-API] marketlive.kr/{code} (short-route → D1) 봇 200 OG",
          st7 == 200 and "v4.12.35 D1 검수" in b7, {"st": st7, "len": len(b7)})
    return {"health": j, "code": code, "post1": j1, "post2": j2}


# ══════════════════════════ 브라우저 검사 ══════════════════════════
INIT_JS = """
window.__ls = 0; window.__lsBig = [];
try { new PerformanceObserver((l) => { for (const e of l.getEntries()) { if (!e.hadRecentInput) { window.__ls += e.value; if (e.value > 0.01) window.__lsBig.push({v: Math.round(e.value*1000)/1000, t: Math.round(e.startTime)}); } } }).observe({type:'layout-shift', buffered:true}); } catch(_) {}
try { window.__lcp = null; new PerformanceObserver((l) => { const e = l.getEntries(); const last = e[e.length-1]; if (last) window.__lcp = {t: Math.round(last.startTime), size: last.size, id: last.element ? (last.element.id || '') : '', tag: last.element ? last.element.tagName : '', parentId: last.element && last.element.parentElement ? (last.element.parentElement.id || '') : ''}; }).observe({type:'largest-contentful-paint', buffered:true}); } catch(_) {}
window.__footerAtDCL = null; window.__bootAtDCL = null;
document.addEventListener('DOMContentLoaded', () => { const f = document.getElementById('siteFoot'); window.__footerAtDCL = f ? f.hidden : null;
  const bs = document.getElementById('bootSkel'), vm = document.getElementById('view-market'), vh = document.getElementById('view-home');
  window.__bootAtDCL = { skel: bs ? bs.hidden : null, market: vm ? vm.hidden : null, home: vh ? vh.hidden : null }; }, true);
"""


async def dismiss_transient(pg):
    try:
        await pg.evaluate("() => { document.querySelectorAll('.w480-albanner,.toast.on').forEach(e => e.remove()); }")
    except Exception:
        pass


async def run_first_load(p, base, tag, shots=False):
    """첫 진입 깜빡임 실측 — 소개 푸터 hidden · CLS · LCP"""
    b = await p.chromium.launch(headless=True)
    res = {}
    for name, w, h, mobile in (("mobile", 390, 844, True), ("pc", 1280, 800, False)):
        kw = dict(viewport={"width": w, "height": h}, locale="ko-KR")
        if mobile:
            kw.update(device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA_M)
        ctx = await b.new_context(**kw)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.add_init_script(INIT_JS)
        await pg.goto(base + ("" if "?" not in base else "") + (("&" if "?" in base else "?") + "v=" + str(int(time.time()))), wait_until="load")
        await pg.wait_for_timeout(4200)
        r = await pg.evaluate("""() => ({ls: Math.round(window.__ls*10000)/10000, big: window.__lsBig, lcp: window.__lcp,
            footerAtDCL: window.__footerAtDCL, bootAtDCL: window.__bootAtDCL, footerNowHidden: document.getElementById('siteFoot').hidden,
            bootNow: document.getElementById('bootSkel').hidden,
            viewHome: document.getElementById('view-home').hidden, V: (typeof VERSION==='string'?VERSION:'')})""")
        res[name] = r
        res[name + "_errs"] = errs[:2]
        await ctx.close()
        if shots and name == "mobile":
            pass
    m, pc = res["mobile"], res["pc"]
    bm, bp = m.get("bootAtDCL") or {}, pc.get("bootAtDCL") or {}
    check(f"[{tag}·모바일 390] 첫 진입 — DCL: 스켈레톤 보임({bm.get('skel') is False})·홈/시장/푸터 숨김({bm.get('home')}/{bm.get('market')}/{m['footerAtDCL']}) → init 후 스켈레톤 숨김({m['bootNow']})·푸터 표시({m['footerNowHidden'] is False}) · CLS {m['ls']} · LCP {m['lcp'] and (m['lcp']['tag'])}",
          bm.get("skel") is False and bm.get("home") is True and bm.get("market") is True and m["footerAtDCL"] is True
          and m["bootNow"] is True and m["footerNowHidden"] is False and m["ls"] < 0.25
          and (m["lcp"] or {}).get("parentId") != "siteFoot" and not res["mobile_errs"], m)
    check(f"[{tag}·PC 1280] 첫 진입 — DCL: 스켈레톤({bp.get('skel') is False})·시장/푸터 숨김 → init 후 숨김({pc['bootNow']}) · CLS {pc['ls']} (기존 1.03 → 0.25 미만) · LCP 푸터 아님",
          bp.get("skel") is False and bp.get("market") is True and pc["footerAtDCL"] is True
          and pc["bootNow"] is True and pc["footerNowHidden"] is False and pc["ls"] < 0.25
          and (pc["lcp"] or {}).get("parentId") != "siteFoot" and not res["pc_errs"], pc)
    await b.close()
    return res


async def run_slow_boot_check(p, base, tag):
    """스크립트 응답을 일부러 2.5초 지연 — 그동안 '빈 화면/캡처·순서편집·소개 푸터' 대신 깔끔한 부팅 스켈레톤이 보이는지"""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    async def slow(route):
        await asyncio.sleep(2.5)
        await route.continue_()

    await pg.route("**/app.js*", slow)
    await pg.route("**/v480_widgets.js*", slow)
    await pg.route("**/ml_paper_trade.js*", slow)
    await pg.goto(base, wait_until="commit")
    await pg.wait_for_timeout(1400)   # 스크립트가 아직 오지 않은 시점(첫 페인트 후)
    mid = await pg.evaluate("""() => { const bs = document.getElementById('bootSkel'), vm = document.getElementById('view-market'), sf = document.getElementById('siteFoot');
      const bar = document.querySelector('.bs-note');
      return { skel: bs ? getComputedStyle(bs).display !== 'none' && bs.getBoundingClientRect().height > 40 : false,
        note: bar ? bar.textContent : '', marketShown: vm ? !vm.hidden : null, footShown: sf ? !sf.hidden : null,
        listBarVisible: (() => { const lb = document.getElementById('listBar'); if (!lb) return false; const r = lb.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !!(lb.offsetParent); })(),
        initDone: typeof window.__ml !== 'undefined' }; }""")
    if tag == "local":
        pass
    check(f"[{tag}] 느린 로딩(스크립트 2.5초 지연) 중간 화면 — 부팅 스켈레톤 표시({mid['skel']} · '{mid['note']}') · 시장 캡처/순서편집 버튼 노출 {mid['listBarVisible']} · 소개 푸터 노출 {mid['footShown']} · init 전({not mid['initDone']})",
          mid["skel"] is True and "시세를 불러오고 있어요" in mid["note"] and mid["listBarVisible"] is False
          and mid["footShown"] is False and mid["initDone"] is False, mid)
    os.makedirs(os.path.join(ROOT, ".tmp", "v41235"), exist_ok=True)
    await pg.screenshot(path=os.path.join(OUT, "v41235-live-00-boot-skeleton.png") if tag != "local" else os.path.join(ROOT, ".tmp", "v41235", "local-boot-skel.png"))
    await pg.wait_for_load_state("load", timeout=30000)
    await pg.wait_for_timeout(5000)
    end = await pg.evaluate("""() => { const bs = document.getElementById('bootSkel'); const vh = document.getElementById('view-home');
      return { skelHidden: bs ? bs.hidden : null, homeShown: vh ? !vh.hidden : null, V: (typeof VERSION==='string'?VERSION:''),
        cards: document.querySelectorAll('#hQuick .qc').length }; }""")
    check(f"[{tag}] 느린 로딩 후 — 스켈레톤 숨김({end['skelHidden']}) · 홈 표시({end['homeShown']}) · 홈 카드 {end['cards']}개 · JS 예외 0({len(errs)})",
          end["skelHidden"] is True and end["homeShown"] is True and end["cards"] > 0 and not errs, end)
    await ctx.close()
    await b.close()


async def run_arcade_checks(p, base, tag, shots=False):
    """개미놀이터 허브 · 3D 지연 입장 · 통합 모의투자 · 뒤로가기 · 로또 슬램 · 특급 속보"""
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs, bad, c3 = [], [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    # 외부 API(업비트 429·WebSocket 핸드셰이크 등) 콘솔 오류는 제외 — 자사 JS 예외만 errs 로 센다
    pg.on("console", lambda msg: c3.append(msg.text[:100]) if msg.type == "error" and
          ("upbit" in msg.text or "binance" in msg.text or "Failed to load resource" in msg.text or "WebSocket" in msg.text) else None)
    pg.on("response", lambda r: (bad.append((r.status, r.url[:100]))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "workers.dev" in r.url or "127.0.0.1" in r.url) else None)
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(3500)

    hub = await pg.evaluate("""() => {
      const h = document.querySelector('.w480-hub'), pb = document.querySelector('#paperHeroBtn');
      const btns = [...document.querySelectorAll('[data-hub3d]')];
      const w = document.querySelector('.w480-sp-world');
      return { ver: (window.ML_V480 && ML_V480.version) || '', hub: !!h, paper: pb ? pb.innerText.replace(/\\n/g, '|') : null,
        keys: btns.map(x => x.getAttribute('data-hub3d')), firstMain: btns[0] ? (btns[0].classList.contains('main') && btns[0].getAttribute('data-hub3d') === 'trading') : false,
        mainBadge: btns[0] ? btns[0].innerText.includes('대표') : false,
        worldHidden: w ? w.hidden : null, worldKids: w ? w.children.length : -1, spacesBefore: !!window.__ML_SPACES,
        overflow: document.documentElement.scrollWidth - window.innerWidth };
    }""")
    check(f"[{tag}] 🎮 개미놀이터 허브 — paperHeroBtn '{hub['paper']}' · 3D 버튼 {len(hub['keys'])}개 {hub['keys'][:3]}… (1번 트레이딩룸 대표={hub['firstMain']}/{hub['mainBadge']}) · 넘침 {hub['overflow']}px",
          hub["hub"] and hub["paper"] and "통합 모의투자" in hub["paper"] and "1억 가상머니" in hub["paper"]
          and "주식 1×" in hub["paper"] and "코인 20×" in hub["paper"]
          and hub["keys"] == ["trading", "church", "temple", "hangang", "hawaii", "mars", "street"]
          and hub["firstMain"] and hub["mainBadge"] and hub["overflow"] <= 0, hub)
    check(f"[{tag}] 3D 지연 부팅 — 페이지 열림 직후 worldHidden={hub['worldHidden']} · worldKids={hub['worldKids']} · __ML_SPACES 없음({hub['spacesBefore']})",
          hub["worldHidden"] is True and hub["worldKids"] == 0 and hub["spacesBefore"] is False)
    if shots:
        await dismiss_transient(pg)
        await pg.screenshot(path=os.path.join(OUT, "v41235-live-01-arcade-hub.png"))

    # ── 트레이딩룸 입장(대표 맵) ──
    await pg.click('[data-hub3d="trading"]')
    await pg.wait_for_timeout(2600)
    w1 = await pg.evaluate("""() => { const w = document.querySelector('.w480-sp-world'); const a = window.__ML_SPACES;
      return { hidden: w ? w.hidden : null, fs: w ? w.classList.contains('fs') : null, space: a ? a.space : null,
        tabs: a ? a.getState().tabs.map(t => t.key + (t.on ? '*' : '')) : [], kids: w ? w.children.length : -1 }; }""")
    check(f"[{tag}] 🖥️ 트레이딩룸 입장 — worldHidden={w1['hidden']} · 전체화면 fs={w1['fs']} · space={w1['space']} · 탭 {w1['tabs']}",
          w1["hidden"] is False and w1["fs"] is True and w1["space"] == "trading"
          and "trading*" in w1["tabs"] and w1["kids"] >= 2, w1)
    if shots:
        await pg.wait_for_timeout(600)
        await pg.screenshot(path=os.path.join(OUT, "v41235-live-01b-trading-3d.png"))
    # 뒤로가기 = 전체화면 닫기(3D 월드 유지)
    await pg.go_back(); await pg.wait_for_timeout(700)
    w2 = await pg.evaluate("() => ({fs: document.querySelector('.w480-sp-world')?.classList.contains('fs'), nav: window.__ml && window.__ml.nav, space: window.__ML_SPACES && __ML_SPACES.space})")
    check(f"[{tag}] ↩️ 뒤로가기 — 3D 전체화면만 닫힘(fs={w2['fs']}) · 개미놀이터 유지(nav={w2['nav']}) · space={w2['space']}",
          w2["fs"] is False and w2["nav"] == "extra", w2)

    # ── 통합 모의투자 모달 + 뒤로가기 ──
    await pg.click('#paperHeroBtn'); await pg.wait_for_timeout(1500)
    pt1 = await pg.evaluate("() => ({open: !!(window.MLPaperTrade && MLPaperTrade.isOpen()), modal: !!document.getElementById('mlpModal'), badge: (document.querySelector('#mlpModal') || {}).innerText ? document.querySelector('#mlpModal').innerText.includes('현금화 불가') : false})")
    check(f"[{tag}] 🎮 통합 모의투자 라이브 모달 — open={pt1['open']} · #mlpModal={pt1['modal']} · '현금화 불가' 배지={pt1['badge']}",
          pt1["open"] is True and pt1["modal"] is True, pt1)
    if shots:
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=os.path.join(OUT, "v41235-live-02-paper-trade.png"))
    await pg.go_back(); await pg.wait_for_timeout(700)
    pt2 = await pg.evaluate("() => ({open: !!(window.MLPaperTrade && MLPaperTrade.isOpen()), nav: window.__ml && window.__ml.nav})")
    check(f"[{tag}] ↩️ 뒤로가기 — 모의투자 모달만 닫힘(open={pt2['open']}) · 개미놀이터 유지(nav={pt2['nav']})",
          pt2["open"] is False and pt2["nav"] == "extra", pt2)

    # ── 명언 모달 + 뒤로가기 (기존 FAIL 수정) ──
    await pg.click('#mgQuoteBtn'); await pg.wait_for_timeout(900)
    q1 = await pg.evaluate("() => ({open: !!(window.MLQuoteGame && MLQuoteGame.isOpen()), nav: window.__ml.nav})")
    await pg.go_back(); await pg.wait_for_timeout(700)
    q2 = await pg.evaluate("() => ({open: !!(window.MLQuoteGame && MLQuoteGame.isOpen()), nav: window.__ml.nav})")
    check(f"[{tag}] ↩️ 뒤로가기 — 명언 모달만 닫힘(open {q1['open']}→{q2['open']}) · 개미놀이터 유지({q2['nav']})",
          q1["open"] is True and q2["open"] is False and q2["nav"] == "extra", {"q1": q1, "q2": q2})

    # ── 로또 멘트 슬램 ──
    await pg.click('#mgLottoBtn'); await pg.wait_for_timeout(900)
    await pg.click('#mllMix'); await pg.wait_for_timeout(240)
    s1 = await pg.evaluate("""() => { const s = document.getElementById('mllSlam'), cv = document.getElementById('mllCanvas'), g = MLLottoGame._test.geo();
      const r = s.getBoundingClientRect(), c = cv.getBoundingClientRect();
      const domeBot = c.top + g.cy + g.R, trayTop = c.top + g.trayTop, machLeft = c.left + g.FX;
      return { cls: s.className, txt: document.getElementById('mllSlamT').textContent, chip: document.getElementById('mllSlamChip').textContent,
        sparks: document.querySelectorAll('#mllSlamSparks i').length,
        top: Math.round(r.top), bot: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right),
        domeBot: Math.round(domeBot), trayTop: Math.round(trayTop), machLeft: Math.round(machLeft), cvRight: Math.round(c.right),
        oldBadgeDisplay: getComputedStyle(document.getElementById('mllBadge')).display }; }""")
    check(f"[{tag}] 🎲 섞기 → 기계 몸통 슬램(mix·네온 시안) — '{s1['txt']}' · chip '{s1['chip']}' · 스파클 {s1['sparks']} · 옛 상단 배지 {s1['oldBadgeDisplay']}",
          "mll-slam" in s1["cls"] and "mix" in s1["cls"] and "on" in s1["cls"] and len(s1["txt"]) >= 2
          and "섞기" in s1["chip"] and s1["sparks"] == 12 and s1["oldBadgeDisplay"] == "none", s1)
    check(f"[{tag}] 슬램 위치 — 돔 아래({s1['domeBot']}) < 슬램 상단({s1['top']}) · 슬램 하단({s1['bot']}) < 트레이 위({s1['trayTop']}) · 슬램 좌({s1['left']}) ≥ 기계 좌({s1['machLeft']}) (진행자·공·트레이 0% 가림)",
          s1["top"] >= s1["domeBot"] and s1["bot"] <= s1["trayTop"] and s1["left"] >= s1["machLeft"]
          and s1["right"] <= s1["cvRight"], s1)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41235-live-03-lotto-mix-slam.png"))
    await pg.wait_for_timeout(1700)
    await pg.click('#mllAuraBtn'); await pg.wait_for_timeout(240)
    s2 = await pg.evaluate("""() => ({ cls: document.getElementById('mllSlam').className, txt: document.getElementById('mllSlamT').textContent,
      chip: document.getElementById('mllSlamChip').textContent, sub: document.getElementById('mllSlamS').textContent })""")
    check(f"[{tag}] ✨ 기운 받기 → 기계 몸통 슬램(aura·황금 골드) — '{s2['txt']}' · chip '{s2['chip']}' · sub '{s2['sub']}'",
          "aura" in s2["cls"] and "on" in s2["cls"] and len(s2["txt"]) >= 2 and "기운 받기" in s2["chip"] and "기운 충전" in s2["sub"], s2)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41235-live-03b-lotto-aura-slam.png"))

    # ── 🔔 특급 속보 토스트: 모달 위에서 대기 → 닫힌 뒤 헤더 아래 표시 → 스와이프 닫기 ──
    await pg.evaluate("() => ML_V480.notify('특급 속보', '연준이 기준금리를 동결했습니다 · 검수', { kind: 'hot' })")
    await pg.wait_for_timeout(700)
    t1 = await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); return { exists: !!t, on: t ? t.classList.contains('on') : null }; }")
    check(f"[{tag}] 🔔 모달(로또) 열려 있을 때 특급 속보는 자동 대기 — 표시 안 함(exists={t1['exists']})",
          not t1["exists"] or t1["on"] is False, t1)
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(1300)
    t2 = await pg.evaluate("""() => { const t = document.getElementById('mlHotToast'); const h = document.getElementById('hdr').getBoundingClientRect();
      const r = t.getBoundingClientRect(); return { on: t.classList.contains('on'), top: Math.round(r.top), hdrBottom: Math.round(h.bottom),
        txt: t.querySelector('.ht-t').textContent, body: t.querySelector('.ht-b').textContent, hot: t.classList.contains('hot') }; }""")
    check(f"[{tag}] 🔔 특급 속보 토스트 — 헤더 바로 아래(top {t2['top']} ≥ 헤더 하단 {t2['hdrBottom']} · 겹침 0) · '{t2['txt']}' · 본문 '{t2['body'][:24]}…' · hot={t2['hot']}",
          t2["on"] is True and t2["top"] >= t2["hdrBottom"] and t2["txt"].count("특급 속보") == 1
          and "기준금리" in t2["body"] and t2["hot"] is True, t2)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41235-live-04-hot-toast.png"))
    bx = await pg.evaluate("() => { const r = document.getElementById('mlHotToast').getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; }")
    await pg.mouse.move(bx["x"], bx["y"]); await pg.mouse.down()
    await pg.mouse.move(bx["x"] - 40, bx["y"], steps=4); await pg.mouse.move(bx["x"] - 140, bx["y"], steps=4); await pg.mouse.up()
    await pg.wait_for_timeout(500)
    t3 = await pg.evaluate("() => { const t = document.getElementById('mlHotToast'); return { on: t.classList.contains('on'), op: getComputedStyle(t).opacity }; }")
    check(f"[{tag}] 🔔 좌우 스와이프로 즉시 닫기 — on={t3['on']} · opacity {t3['op']}",
          t3["on"] is False and float(t3["op"]) < 0.2, t3)

    # ── 일반 거시 기사는 알림함에만 조용히 저장(토스트 0) ──
    ib0 = await pg.evaluate("() => ({ n: ML_V480._test.inboxList().length, un: ML_V480._test.inboxUnread(), on: document.getElementById('mlHotToast').classList.contains('on') })")
    await pg.evaluate("() => ML_V480.notify('일반 거시 기사 — 미국 무역수지 발표', '연합뉴스 · 거시 속보', { kind: 'macro', silent: true })")
    await pg.wait_for_timeout(600)
    ib1 = await pg.evaluate("() => ({ n: ML_V480._test.inboxList().length, un: ML_V480._test.inboxUnread(), on: document.getElementById('mlHotToast').classList.contains('on'), dot: document.getElementById('alertDot') ? document.getElementById('alertDot').hidden : null })")
    check(f"[{tag}] 🔔 일반 거시 기사는 토스트 없이 알림함에만 저장 — inbox {ib0['n']}→{ib1['n']} · unread {ib1['un']} · 토스트 {ib1['on']} · 🔔 점 hidden={ib1['dot']}",
          ib1["n"] == ib0["n"] + 1 and ib1["on"] is False and ib1["un"] >= 1 and ib1["dot"] is False, {"ib0": ib0, "ib1": ib1})
    cls = await pg.evaluate("""() => { const f = ML_V480._test.isHotBreaking; return {
      hot1: f('[속보] 연준 FOMC 기준금리 동결'), hot2: f('코스피 3% 급락 · 서킷브레이커 발동'), hot3: f('러시아·우크라이나 전쟁 확전'),
      cold1: f('삼성전자 4분기 영업이익 발표'), cold2: f('연준 인사 "물가 둔화 조짐" 발언'), cold3: f('[특징주] OO 상한가') }; }""")
    check(f"[{tag}] 🔔 특급 속보 선별 단위 — FOMC/지수급락·서킷/전쟁 = hot · 일반 실적·인사발언·특징주 = 제외",
          cls["hot1"] and cls["hot2"] and cls["hot3"] and not cls["cold1"] and not cls["cold2"] and not cls["cold3"], cls)

    # ── 🔔 알림함(설정 모달) 확인 ──
    await pg.click('#alertBtn'); await pg.wait_for_timeout(700)
    am = await pg.evaluate("""() => { const b = document.getElementById('alertInboxBox'); const rows = b ? b.querySelectorAll('.w480-al-irow').length : 0;
      const un = ML_V480._test.inboxUnread(); return { box: !!b, rows: rows, unread: un }; }""")
    check(f"[{tag}] 🔔 알림함 — 설정 모달 상단 #alertInboxBox · 목록 {am['rows']}건 · 열면 안 읽음 {am['unread']}",
          am["box"] and am["rows"] >= 1 and am["unread"] == 0, am)
    if shots:
        await pg.screenshot(path=os.path.join(OUT, "v41235-live-05-alert-inbox.png"))
    await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)

    check(f"[{tag}] JS 예외 0 · 자사/워커 4xx·5xx 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:4]})
    await ctx.close()
    await b.close()


async def run_pc_checks(p, base, tag):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: (bad.append((r.status, r.url[:100]))) if r.status >= 400 and
          ("marketlive.kr" in r.url or "workers.dev" in r.url or "127.0.0.1" in r.url) else None)
    sep = "&" if "?" in base else "?"
    await pg.goto(base + sep + "nav=extra", wait_until="load")
    await pg.wait_for_timeout(3500)
    pc = await pg.evaluate("""() => { const btns = [...document.querySelectorAll('[data-hub3d]')];
      const grid = document.querySelector('.w480-hub3d-grid');
      return { n: btns.length, cols: grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').length : 0,
        overflow: document.documentElement.scrollWidth - window.innerWidth,
        worldHidden: document.querySelector('.w480-sp-world')?.hidden, paper: !!document.querySelector('#paperHeroBtn') }; }""")
    check(f"[{tag}] PC 1280 개미놀이터 허브 — 3D 버튼 {pc['n']}개(3열 그리드 {pc['cols']}) · 넘침 {pc['overflow']}px · 월드 지연 hidden={pc['worldHidden']}",
          pc["n"] == 7 and pc["cols"] == 3 and pc["overflow"] <= 0 and pc["worldHidden"] is True and pc["paper"], pc)
    check(f"[{tag}] PC JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:2], "bad": bad[:3]})
    await ctx.close()
    await b.close()


async def main():
    live = "--live" in sys.argv
    static_checks()
    api_res = None
    if live:
        api_res = api_checks()
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        await run_first_load(p, base, "local")
        await run_slow_boot_check(p, base, "local")
        await run_arcade_checks(p, base, "local", shots=False)
        await run_pc_checks(p, base, "local·PC")
        if live:
            lres = await run_first_load(p, "https://marketlive.kr/index.html", "live")
            await run_slow_boot_check(p, "https://marketlive.kr/index.html", "live")
            await run_arcade_checks(p, "https://marketlive.kr/index.html", "live", shots=True)
            await run_pc_checks(p, "https://marketlive.kr/index.html", "live·PC")
            st, swb, _ = http_req(SITE + "/sw.js?t=" + str(int(time.time())))
            check("[live] 라이브 sw.js VERSION = ml-v4.12.35 · clients.claim 없음",
                  st == 200 and "const VERSION = 'ml-v4.12.35'" in swb and "self.clients.claim()" not in swb, {"st": st, "head": swb[:80]})
    httpd.shutdown()
    print(f"\n===== v4.12.35 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    rep = os.path.join(OUT, "v41235-live-report.json" if live else "v41235-local-report.json")
    with open(rep, "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "mode": "live" if live else "local", "api": api_res}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

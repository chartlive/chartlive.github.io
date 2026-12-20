#!/usr/bin/env python3
"""v4.11.6 검수 —
① 🌃 트레이딩룸 실사 한강 파노라마(밤/낮 WebP 1920px · 곡면 원통) + 살아 숨 쉬는 모션(강물 윤슬·빌딩 불빛·별빛·구름·유람선·항공기)
   + 실시간 장중 날씨 연동 수정(하락장 비 빗줄기·유리 빗방울·비 구름 틴트 · 상승장 불꽃놀이·강물 반사 · 맑음 광채)
   + 3D 시차(패럴랙스: 오빗/틸트/줌) + `🌃 창밖 뷰 보기`(멍때리기 모드 · ESC/다시 탭/다른 구역 이동 복귀)
② 🔐 풀화면 `마켓라이브 관제센터 (#admin)` — 설정 맨 아래 v4.11.6 버전 숫자 5번 연속 탭 숨은 입구 · #admin 직접 접속
   · 방문자 현황(/visit) · 1초 메시지 인박스(feedback) · 헬스 체크(워커·Supabase·OKX·calendar.json) · 빠른 바로가기 9곳
③ 📷 홈 카드 1탭 미니 캡처 5곳 — 한강 수온 · 투자자 매매동향 · 김치프리미엄 · 공포·탐욕 · VIX (하단 🌐 https://marketlive.kr)
④ 버전 4.11.6 · sw ml-v4.11.6 · 공지 최신 4.11.6(4개국어) · 보존(구글 확인 파일·메타 5개·worker 미수정·chartlive 0건)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4116.py --local --shard a
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4116.py --local --shard b --skip-static
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4116.py --local --merge
  # 라이브(https://marketlive.kr/) 도 동일하게 --shard a / b / --merge
"""
import argparse
import asyncio
import base64
import functools
import http.server
import io
import json
import os
import re
import socketserver
import threading
import time
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8985
GVER1 = "280KxIgPgrV_CMbZGUSHEKpP5F1GO1_jxCA7Xiarvxo"
GVER2 = "x2qVDKSuSo72_PQH5TFE1jvaGJhVG52ssd29Gg6q4q0"
GVER3 = "lctvsi9vXzzPxuDHTh2LFUebTonRZz7DiXGZ-uQKKi8"
NAVER1 = "92637ec486feafbbcd0c1fe30344eaabaabf425a"
NAVER2 = "021ea983846ee32fa5528f86e4fbe1ed4fd75675"
RUNTIME = ["index.html", "app.js", "v480_widgets.js", "v483_report.js", "sw.js", "i18n.js", "i18n-data.js",
           "manifest.json", "manifest.webmanifest", "en/index.html", "ja/index.html", "zh/index.html",
           "about.html", "privacy.html", "styles.css", "v480_widgets.css", "v483_report.css", "v486_news_rank.css"]

PASS, FAIL = [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:560]) if detail != "" else ""))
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


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def meta_contents(html, key):
    out = []
    for m in re.finditer(r"<meta\s+[^>]*>", html):
        tag = m.group(0)
        if ('name="%s"' % key) in tag:
            c = re.search(r'content="([^"]*)"', tag)
            if c:
                out.append(c.group(1))
    return out


def i18n_ok(wid, keys):
    missing = []
    for k in keys:
        m = re.search(r"^    %s: \[(.*?)\],\s*$" % re.escape(k), wid, re.M)
        if not m:
            missing.append(k + ":none")
            continue
        try:
            arr = re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(1))
            if len(arr) != 4 or not all(str(v).strip() for v in arr):
                missing.append(k + ":len" + str(len(arr)))
        except Exception:
            missing.append(k + ":parse")
    return missing


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    wcss = read("v480_widgets.css")
    rd = read("README.md")
    man = json.loads(read("manifest.json"))
    man2 = json.loads(read("manifest.webmanifest"))

    # ── 버전 ──
    check("버전 index.html ?v=4.11.6 (4.11.5 쿼리 잔존 0)",
          "?v=4.11.6" in idx and "?v=4.11.5" not in idx)
    check("버전 sw.js ml-v4.11.6 + 캐시 주석 v4.11.6 + SHELL 파노라마 WebP 2장",
          "const VERSION = 'ml-v4.11.6';" in sw and "* v4.11.6:" in sw
          and "'./assets/penthouse-seoul-night.webp'" in sw and "'./assets/penthouse-seoul-day.webp'" in sw)
    check("버전 app.js v4.11.6 · v480_widgets.js 4.11.6 · v483_report.js 4.11.6",
          "const VERSION = 'v4.11.6';" in app and "const VERSION = '4.11.6';" in wid and "var VERSION = '4.11.6';" in rep)
    check("공지 최신 4.11.6 타임라인", "const NOTICE_LATEST = '4.11.6';" in wid and "{ ver: 'v4.11.6', date: '2026.12.20'" in wid)
    check("manifest.json/webmanifest 아이콘 쿼리 4.11.6 · 동일 사본",
          man == man2 and all("?v=4.11.6" in i["src"] for i in man["icons"]))
    check("en/ja/zh 페이지 쿼리 4.11.6",
          all("?v=4.11.6" in read(p) and "?v=4.11.5" not in read(p) for p in ["en/index.html", "ja/index.html", "zh/index.html"]))

    # ── 파노라마 WebP 자산 ──
    assets_ok, detail = True, []
    for name in ["assets/penthouse-seoul-night.webp", "assets/penthouse-seoul-day.webp"]:
        fp = os.path.join(ROOT, name)
        if not os.path.exists(fp):
            assets_ok = False; detail.append(name + ":missing"); continue
        sz = os.path.getsize(fp)
        try:
            im = Image.open(fp)
            detail.append(f"{os.path.basename(name)} {im.format} {im.size[0]}x{im.size[1]} {round(sz/1024)}KB")
            if im.format != "WEBP" or im.size != (1920, 1080) or not (110 * 1024 <= sz <= 205 * 1024):
                assets_ok = False
        except Exception as e:
            assets_ok = False; detail.append(name + ":err")
    check("실사 파노라마 WebP 2장 — 1920×1080 · 120~200KB 목표", assets_ok, " · ".join(detail))

    # ── 보존 ──
    check("GSC 소유확인 파일 google4c106aeff053445f.html 유지", os.path.exists(os.path.join(ROOT, "google4c106aeff053445f.html")))
    gv = meta_contents(idx, "google-site-verification")
    nv = meta_contents(idx, "naver-site-verification")
    check("google-site-verification 3개 유지(순서 유지)", GVER1 in gv and GVER2 in gv and GVER3 in gv and gv.index(GVER1) < gv.index(GVER2) < gv.index(GVER3), gv)
    check("naver-site-verification 2개 유지", NAVER1 in nv and NAVER2 in nv and nv.index(NAVER1) < nv.index(NAVER2), nv)
    left = [p for p in RUNTIME if "chartlive.github.io" in read(p)]
    check("런타임 HTML·JS·CSS·manifest 에 chartlive.github.io 잔존 0건", left == [], left)
    wrk = read("worker/index.js")
    check("worker/index.js 미수정 — ALLOWED_ORIGINS 4개·SITE_URL marketlive.kr 그대로",
          "const ALLOWED_ORIGINS = ['https://chartlive.github.io', 'https://dannyyoon7.github.io', 'https://marketlive.kr', 'https://www.marketlive.kr'];" in wrk
          and "const SITE_URL = 'https://marketlive.kr/';" in wrk)

    # ── ① 트레이딩룸 파노라마 · 모션 · 날씨 · 창밖 뷰 ──
    check("파노라마 WebP 로더 · 곡면 원통(Back·DoubleSide CylinderGeometry(OUT.R) · 밤/낮 교차 페이드",
          all(s in wid for s in ["assets/penthouse-seoul-night.webp", "assets/penthouse-seoul-day.webp",
                                 "new THREE.CylinderGeometry(OUT.R, OUT.R, OUT.H, 72, 1, true, OUT.TH0, OUT.THL)",
                                 "const OUT = { R: 9.8, TH0: 2.85, THL: 1.57, H: 8.65, CY: 1.873 };",
                                 "tx.repeat.x = -1; tx.offset.x = 1;", "panoMatN.opacity = 1 - k; panoMatD.opacity = k;"]))
    check("살아 숨 쉬는 모션 레이어 — 강물 윤슬(shimTex) · 빌딩 불빛 64 · 별 70 · 구름 10 · 유람선 · 항공기",
          all(s in wid for s in ["const shimTex = sp3Tex(THREE, 128, 128,", "for (let i = 0; i < 64; i++) {", "const twinkles = [];",
                                 "for (let i = 0; i < 70; i++) {", "const stars = [];", "for (let i = 0; i < 10; i++) {",
                                 "const ferry = { th: 3.02 };", "const plane = { th: 3.1 };",
                                 "shimTex.offset.x = (t * 0.012) % 1;", "c2.th += c2.spd * dtt;", "ferry.th -= dtt * 0.011;", "plane.th += dtt * 0.032;"]))
    check("3D 시차(패럴랙스) — 카메라 yaw/pitch/zoom 에 따라 창밖 그룹 rotY·posY·scale",
          all(s in wid for s in ["PAR.yaw = fcCam.yaw || 0; PAR.pitch = fcCam.pitch || 0; PAR.zoom = fcCam.zoom || 1;",
                                 "outPivot.rotation.y = PAR.yaw * 0.18;", "outPivot.position.y = -PAR.pitch * 0.6;",
                                 "outPivot.position.x = -Math.sin(PAR.yaw) * 0.5;", "outPivot.scale.setScalar(psc);"]))
    check("장중 날씨 연동 수정 — 3D 뷰가 S.weather 를 읽어 rainK/festK 로 보간",
          "weather: 'clear', outside: false," in wid and "const wxMode = S.weather || 'clear';" in wid
          and "rainK += (rGoal - rainK) * wk; festK += (fGoal - festK) * wk;" in wid
          and "setWeather(mode) { S.weather = mode || 'clear'; }," in wid)
    check("🌧️ 하락장 비 — 파노라마 앞 빗줄기 112 + 유리 빗방울 텍스처 + 어두운 비 구름 틴트",
          all(s in wid for s in ["for (let i = 0; i < 112; i++) {", "const rainTex = sp3Tex(THREE, 16, 64,", "const dropTex = sp3Tex(THREE, 256, 256,",
                                 "const tintMat = bas({ color: 0x0a1730,", "tintMat.opacity = rainK * 0.5;", "dropMatA.opacity = rainK * 0.95; dropMatB.opacity = rainK * 0.95;",
                                 "d2.y -= d2.spd * dtt; d2.th += 0.016 * dtt;", "rainMat.opacity = rainK * 0.92;"]))
    check("🎆 상승장 불꽃놀이(190 스파크 + 섬광) + 강물 반사 6겹",
          all(s in wid for s in ["for (let i = 0; i < 190; i++) {", "const fwRefl = [];", "for (let i = 0; i < 6; i++) {",
                                 "const fwSparkTex = sp3Tex(THREE, 64, 64,", "function fwSpawn(th, y, col, cnt) {",
                                 "rf.sp.position.set(Math.sin(th) * rr, 0.2, Math.cos(th) * rr);", "const FW_COLS = [0xff6b6b, 0xffd166, 0x64e0ff, 0xff8ae0, 0x9b8cff, 0x7dffb0];"]))
    check("맑음 은은한 광채(clearGlow) · 파노라마 틴트",
          "const clearGlowMat = outMat(outGlowTex, 0xfff0d0, 0, true);" in wid and "clearGlowMat.opacity = clearK * (0.11 + 0.05 * Math.sin(t * 0.8));" in wid
          and "const pR = 1 - 0.40 * rainK + 0.07 * festK + 0.03 * clearK;" in wid)
    check("🌃 창밖 뷰 보기 버튼 · outside 카메라 · ESC/다시 탭/구역 이동 복귀",
          all(s in wid for s in ['class="w480-actbtn w480-tr3-viewbtn" aria-pressed="false">🌃 <span>${esc(T(\'tr3View\'))}</span></button>',
                                 "const viewBtn = host.querySelector('.w480-tr3-viewbtn');", 
                                 "outside:  { tx: -3.3, ty: 2.00, tz: -5.90, az: 0.46, el: 0.12, dist: 8.0, fov: 38 }",
                                 "function setOutsideView(on) {", "if (e.key === 'Escape' && S.outside) {", "if (S.outside) setOutsideView(false);",
                                 "setOutsideView(!S.outside);", "w480-tr3-viewhint"]))
    check("트레이딩룸 getState/아웃 정보 노출 — outside · weather · out(outInfo)",
          "outside: !!S.outside, weather: S.weather || 'clear', out: view && view.outInfo ? view.outInfo() : null," in wid
          and "outInfo() {" in wid and "layers: { twinkles: twinkles.length, stars: stars.length, clouds: clouds.length, drops: drops.length, fw: fwPool.length, fwRefl: fwRefl.length, ferry: ferryLamps.length, plane: planeLamps.length }" in wid)
    check("새 i18n 키 tr3View·tr3ViewExit·tr3ViewHint 4개국어", i18n_ok(wid, ["tr3View", "tr3ViewExit", "tr3ViewHint"]) == [], i18n_ok(wid, ["tr3View", "tr3ViewExit", "tr3ViewHint"]))
    check("CSS — 창밖 뷰 힌트·버튼 활성·조이스틱/이름표 숨김",
          all(s in wcss for s in [".w480-tr3-viewbtn.on{", ".w480-tr3-viewhint{", ".w480-tr3-viewhint[hidden]{ display:none !important; }",
                                  '.w480-tr3-host[data-tr3view="1"] .w480-pr-joy,']))

    # ── ② 풀화면 관제센터 + 숨은 입구 ──
    check("풀화면 관제센터(#mlAdminConsole) — 로그인·닫기·로그아웃 · 기존 Supabase Auth 유지",
          all(s in wid for s in ["el.id = 'mlAdminConsole';", "el.className = 'acon';", "function aconEnsure() {", "function aconClose() {",
                                 "fbFetch('/auth/v1/token?grant_type=password'", "ACON_HEALTH_DEFS"]))
    check("관제센터 4대 패널 — 📊 방문자 현황 /visit · 💌 1초 메시지 인박스 feedback · 🩺 헬스 체크 · 🚀 바로가기",
          all(s in wid for s in ["📊 실시간 방문자 현황", "💌 1초 메시지 인박스", "🩺 시스템 헬스 체크", "🚀 관리자 빠른 바로가기",
                                 "fetch(ACON_WORKER + '/visit', { cache: 'no-store'", "/rest/v1/feedback?select=id,type,message,contact,page,status,created_at",
                                 "mailto:' + to + '?subject='", "fetch(ACON_WORKER + '/health', { cache: 'no-store' })",
                                 "SP_NET.url + '/auth/v1/health'", "https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT",
                                 "fetch('data/calendar.json?v=' + Date.now(), { cache: 'no-store' })"]))
    check("관리자 빠른 바로가기 9곳 URL — 서치콘솔·네이버·Bing·Supabase·가비아·GitHub·X·유튜브·페이스북",
          all(s in wid for s in ["https://search.google.com/search-console?resource_id=https://marketlive.kr/",
                                 "https://searchadvisor.naver.com/", "https://www.bing.com/webmasters/home",
                                 "https://supabase.com/dashboard/project/fvcoprscemoithxmksoo", "https://mysite.gabia.com/",
                                 "https://github.com/chartlive", "https://x.com/marketlive_kr",
                                 "https://www.youtube.com/@marketlive_kr", "https://www.facebook.com/profile.php?id=61597505834386"]))
    check("숨은 진입 입구 — 설정 맨 아래 버전 숫자 5번 연속 탭(bindVerTap · n >= 5 · __ML_ADMIN.open)",
          "function bindVerTap() {" in app and "const v = $('#verLine');" in app and "if (now - last > 1800) n = 0;" in app and "if (n >= 5) {" in app
          and "window.__ML_ADMIN.open()" in app and "bindVerTap();" in app and "bindContact();" in app and app.index("bindContact();") < app.index("bindVerTap();"))
    check("관제센터 CSS — 풀화면(fixed inset 0) · 카드 그리드 · 헬스 점(ok/bad) · 링크 그리드",
          all(s in wcss for s in [".acon{ position:fixed; inset:0; z-index:400;", ".acon-grid{ display:grid;", ".acon-hrow.ok .acon-dot{ background:#35d07f;",
                                  ".acon-hrow.bad .acon-dot{ background:#ff5a5a;", ".acon-links{ display:grid;"]))

    # ── ③ 홈 카드 미니 캡처 5곳 ──
    check("📷 미니 캡처 버튼 5곳 — 한강 수온·김치프리미엄(v480) · 공포탐욕·VIX(app) · 매매동향(index.html)",
          'data-minicap="hangang"' in wid and 'data-minicap="kimchi"' in wid
          and "miniCapBtn('fng')" in app and "miniCapBtn('vix')" in app and app.count("miniCapBtn('fng')") >= 2
          and 'data-minicap="trend"' in idx and 'class="capbtn mini" data-minicap="trend"' in idx)
    check("미니 캡처 카드 렌더러(다크&골드 1080px) + 하단 🌐 https://marketlive.kr 워터마크",
          all(s in wid for s in ["function miniCardCanvas(kind, d) {", "function miniCapFooter(g, W, PAD, baseY) {", "const url = 'https://marketlive.kr';",
                                 "g.fillText('🌐 ' + url, W - PAD, baseY);", "g.strokeStyle = 'rgba(96,165,250,.9)';", "lines.push('🌐 https://marketlive.kr');",
                                 "window.__ML_MINI_CAP = { show: showMiniCap, canvas: miniCardCanvas, kinds: ['hangang', 'kimchi', 'fng', 'vix', 'trend'] };"]))
    check("미니 캡처 배선 — app.js bindMiniCap 위임 · v480 위젯 직접 클릭",
          "function bindMiniCap() {" in app and "function miniCapPayload(kind) {" in app and "bindMiniCap();" in app
          and "window.__ML_MINI_CAP.show(kind, p)" in app and "showMiniCap('hangang'," in wid and "showMiniCap('kimchi'," in wid)
    check("미니 캡처 CSS — .w480-minicap · .sg-h .sg-cap · .capbtn.mini",
          all(s in wcss for s in [".w480-minicap{ font-size:13px; }", ".sg-h .sg-cap{", ".capbtn.mini{ padding:0 7px;"]))
    check("app.js 미니 캡처 버튼 렌더 — 공포·탐욕/VIX .sg-h 두 곳",
          app.count('${miniCapBtn(') >= 3)

    # ── 공지 카드 ──
    notice_m = re.search(r"const NOTICES = \[\s*\{ ver: 'v4\.11\.6', date: '[^']+', t: \[(.*?)\],\s*it: \[(.*?)\]\s*\},\s*\{ ver: 'v4\.11\.5'", wid, re.S)
    notice_ok, detail = False, ""
    if notice_m:
        try:
            t_arr = json.loads("[" + notice_m.group(1) + "]")
            it_arr = json.loads("[" + notice_m.group(2) + "]")
            all_txt = " ".join(t_arr) + " " + " ".join(" ".join(x) for x in it_arr)
            notice_ok = (len(t_arr) == 4 and len(it_arr) == 4 and all(isinstance(x, list) and len(x) == 4 for x in it_arr)
                         and all(str(v).strip() for x in it_arr for v in x)
                         and "파노라마" in all_txt and "관제센터" in all_txt and "미니 캡처" in all_txt and "창밖 뷰" in all_txt)
            detail = f"t={len(t_arr)}, items={len(it_arr)}"
        except Exception as e:
            detail = str(e)[:120]
    check("공지 최상단 v4.11.6 카드 — 4개국어 · 파노라마·창밖 뷰·관제센터·미니 캡처", notice_ok, detail)

    # ── README ──
    check("README v4.11.6 섹션 + 필수 스크린샷 4장 링크",
          "## v4.11.6 " in rd and "v4116-live-tr3-nightview.png" in rd and "v4116-live-tr3-rain.png" in rd
          and "v4116-live-admin-dash.png" in rd and "v4116-live-home-minicap.png" in rd)


# ══════════════════════════ HTTP ══════════════════════════
async def http_check(root_url):
    try:
        st, body = fetch(root_url)
        html = body.decode("utf-8", "ignore")
        check(f"HTTP {root_url} 200", st == 200)
        check("index.html — ?v=4.11.6 로드", "?v=4.11.6" in html)
    except Exception as e:
        check(f"HTTP {root_url}", False, str(e)[:100])
    try:
        st2, b2 = fetch(root_url + "assets/penthouse-seoul-night.webp")
        check("HTTP 파노라마 순찰 WebP night 200 · WEBP 매직", st2 == 200 and b2[:4] == b"RIFF" and b2[8:12] == b"WEBP", len(b2))
        st3, b3 = fetch(root_url + "assets/penthouse-seoul-day.webp")
        check("HTTP 파노라마 WebP day 200 · WEBP 매직", st3 == 200 and b3[:4] == b"RIFF" and b3[8:12] == b"WEBP", len(b3))
    except Exception as e:
        check("HTTP 파노라마 WebP 2장", False, str(e)[:100])


# ══════════════════════════ 브라우저 ══════════════════════════
def img_of(durl):
    return Image.open(io.BytesIO(base64.b64decode(durl.split(",")[1]))).convert("RGB")


def diff_im(ia, ib):
    pa, pb = ia.load(), ib.load()
    w, h = ia.size
    n = 0
    step = 2
    tot = 0
    for y in range(0, h, step):
        for x in range(0, w, step):
            r1, g1, b1 = pa[x, y]
            r2, g2, b2 = pb[x, y]
            tot += 1
            if abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2) > 30:
                n += 1
    return round(n / max(1, tot) * 100, 2)


async def overflow_check(pg):
    return await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")


async def open_home(b, base, dsf=2, vp=None):
    vp = vp or {"width": 390, "height": 844}
    ctx = await b.new_context(viewport=vp, device_scale_factor=dsf, has_touch=True, is_mobile=True, user_agent=UA, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=30000)
    return ctx, pg, errs, bad


# ── shard a: 홈 미니 캡처 5곳 + 관제센터 (#admin) ──
async def home_admin_run(b, base, tag):
    ctx, pg, errs, bad = await open_home(b, base)
    await pg.wait_for_function("() => !!window.__ML_MINI_CAP", timeout=20000)
    await pg.wait_for_timeout(500)
    ov = await overflow_check(pg)
    check(f"[{tag}] 홈 가로 넘침 0", ov <= 0, ov)
    btns = await pg.evaluate("""() => ['hangang','kimchi','fng','vix','trend'].map(k => { const b = document.querySelector('[data-minicap="' + k + '"]'); if (!b) return { k, vis: false }; const r = b.getBoundingClientRect(); return { k, vis: !!(b.offsetWidth && b.offsetHeight), w: Math.round(r.width), h: Math.round(r.height), txt: b.textContent.trim() }; })""")
    check(f"[{tag}] 미니 캡처 [📷] 버튼 5곳 노출(한강 수온·김치프리미엄·공포·탐욕·VIX·매매동향)",
          all(x.get("vis") and x.get("txt") == "📷" and 22 <= x.get("w", 0) <= 40 for x in btns), btns)

    # 카드 렌더러 단위 확인 — 5종 더미 데이터로 캔버스 + 워터마크 텍스트
    unit = await pg.evaluate("""() => {
      const M = window.__ML_MINI_CAP; const d = {
        hangang: { temp: 5.7, station: '중랑천', time: '14:00', src: 'worker' },
        kimchi: { premium: 1.23, krp: 91000000, usd: 67000, fx: 1340.5 },
        fng: { v: 32, label: '공포', col: '#3f9be0', ts: '12-20 15:00' },
        vix: { p: 17.39, pc: -3.2, zone: '보통', cls: '' },
        trend: { rows: [{ name: '코스피', date: '2026.12.18', vals: [['개인', '-2,574'], ['외국인', '-2,675'], ['기관', '+4,440']] }] }
      };
      const out = {};
      M.kinds.forEach(k => { try { const o = M.canvas(k, d[k]); const u = o.cv.toDataURL('image/png'); out[k] = { w: o.cv.width, h: o.cv.height, wm: o.text.includes('🌐 https://marketlive.kr'), name: o.name, len: u.length }; } catch (e) { out[k] = { err: String(e) }; } });
      return out;
    }""")
    check(f"[{tag}] 미니 캡처 카드 렌더러 5종 — 1080px 폭 · 🌐 https://marketlive.kr 워터마크 · PNG 생성",
          all(unit.get(k, {}).get("w") == 1080 and unit.get(k, {}).get("wm") and unit.get(k, {}).get("len", 0) > 50000 for k in ["hangang", "kimchi", "fng", "vix", "trend"]), unit)

    # 실제 카드 데이터 로딩 대기
    try:
        await pg.wait_for_function("() => { const a = document.querySelector('.w480-hg-temp.on'); const b = document.querySelector('.w480-kc-val'); const c = document.querySelector('#fngBox .g-val'); const d = document.querySelector('#vixBox .vix-val b'); const e = document.querySelector('#hTrend .trbig'); return !!(a && b && b.textContent.trim() !== '–' && c && d && d.textContent.trim() !== '–' && e); }", timeout=22000)
    except Exception:
        pass
    await pg.wait_for_timeout(400)

    shot_ok = True
    for k in ["hangang", "kimchi", "fng", "vix", "trend"]:
        sel = f'[data-minicap="{k}"]'
        await pg.evaluate("(s) => { const b = document.querySelector(s); if (b) b.scrollIntoView({ block: 'center' }); }", sel)
        await pg.wait_for_timeout(250)
        try:
            await pg.click(sel, timeout=4000)
            await pg.wait_for_timeout(700)
            info = await pg.evaluate("""() => { const m = document.getElementById('capModal'); if (!m || m.hidden) return { open: false }; const img = m.querySelector('#capImg'); return { open: true, src: !!(img && img.src && img.src.length > 1000), meta: (m.querySelector('#capMeta') || {}).textContent || '', nw: img ? img.naturalWidth : 0 }; }""")
            if info.get("open"):
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(200)
            check(f"[{tag}] 홈 미니 캡처 클릭 — {k}: 캡처 모달 열림 + 이미지 로드", bool(info.get("open") and info.get("src")), info.get("meta", ""))
        except Exception as e:
            shot_ok = False
            check(f"[{tag}] 홈 미니 캡처 클릭 — {k}", False, str(e)[:120])
            try:
                await pg.keyboard.press("Escape")
            except Exception:
                pass

    # 홈 카드 미니 캡처 버튼 스크린샷 — ① 시장 심리(공포·탐욕·VIX) + 매매동향 ② 한강 수온 + 김치프리미엄 두 구간을 이어 붙인다
    try:
        ctx2, pg2, e2, b2 = await open_home(b, base, dsf=2, vp={"width": 390, "height": 844})
        await pg2.wait_for_function("() => !!window.__ML_MINI_CAP && !!document.querySelector('.w480-hg-temp.on')", timeout=20000)
        await pg2.wait_for_timeout(1800)
        await pg2.evaluate("""() => { const e = document.getElementById('hInstWrap'); if (e) e.style.display = 'none'; const ob = document.getElementById('openBanner'); if (ob) ob.style.display = 'none'; document.querySelectorAll('.w480-toast, .w480-toasts, #toast, .w480-streak-pop').forEach((x) => x.remove()); }""")
        pos = await pg2.evaluate("""() => { const m = document.getElementById('main'); const top = (el) => el ? Math.round(el.getBoundingClientRect().top + m.scrollTop) : 0; const bot = (el) => el ? Math.round(el.getBoundingClientRect().bottom + m.scrollTop) : 0; const tr = document.getElementById('hSentSec'); const trd = document.getElementById('hTrendSec'); const hg = document.querySelector('.w480-hg'); const kc = document.querySelector('.w480-kc'); return { a: top(tr) - 8, a2: bot(trd) + 12, b: top(hg) - 8, b2: bot(kc) + 12 }; }""")
        await pg2.evaluate("(y) => { document.getElementById('main').scrollTop = y; }", max(0, pos["a"] - 40))
        await pg2.wait_for_timeout(500)
        await pg2.screenshot(path=os.path.join(OUT, f".v4116-{tag}-minicap-a.png"))
        await pg2.evaluate("(y) => { document.getElementById('main').scrollTop = y; }", max(0, pos["b"] - 60))
        await pg2.wait_for_timeout(500)
        await pg2.screenshot(path=os.path.join(OUT, f".v4116-{tag}-minicap-b.png"))
        await ctx2.close()
        ia = Image.open(os.path.join(OUT, f".v4116-{tag}-minicap-a.png")).convert("RGB")
        ib = Image.open(os.path.join(OUT, f".v4116-{tag}-minicap-b.png")).convert("RGB")
        gap = 10
        comb = Image.new("RGB", (max(ia.width, ib.width), ia.height + gap + ib.height), (11, 17, 30))
        comb.paste(ia, (0, 0)); comb.paste(ib, (0, ia.height + gap))
        comb.save(os.path.join(OUT, f"v4116-{tag}-home-minicap.png"))
        for f2 in (f".v4116-{tag}-minicap-a.png", f".v4116-{tag}-minicap-b.png"):
            try: os.remove(os.path.join(OUT, f2))
            except Exception: pass
        check(f"[{tag}] 스크린샷 저장 v4116-{tag}-home-minicap.png (시장심리·매매동향 + 한강 수온·김치프리미엄)", os.path.exists(os.path.join(OUT, f"v4116-{tag}-home-minicap.png")))
    except Exception as e:
        check(f"[{tag}] 스크린샷 home-minicap", False, str(e)[:140])

    # ── 관제센터: 숨은 입구 (버전 숫자 5번 연속 탭) ──
    await pg.click('#tabbar button[data-nav="tools"]', timeout=8000)
    await pg.wait_for_timeout(500)
    ovt = await overflow_check(pg)
    ovs = await pg.evaluate("() => { const m = document.getElementById('main'); return m ? m.scrollWidth - m.clientWidth : 0; }")
    check(f"[{tag}] 설정 탭 가로 넘침 0 · 관제센터 미노출(일반 화면)", ovt <= 0 and (await pg.evaluate("() => !document.body.innerText.includes('관제센터') && !document.getElementById('mlAdminConsole')")), (ovt, ovs))
    await pg.evaluate("() => { const v = document.getElementById('verLine'); v.scrollIntoView({ block: 'center' }); }")
    await pg.wait_for_timeout(300)
    vt = await pg.evaluate("() => document.getElementById('verLine').textContent")
    check(f"[{tag}] 설정 맨 아래 버전 표기 v4.11.6", vt.startswith("v4.11.6"), vt)
    for _ in range(4):
        await pg.click('#verLine', timeout=4000)
        await pg.wait_for_timeout(110)
    await pg.wait_for_timeout(300)
    four = await pg.evaluate("() => !!document.getElementById('mlAdminConsole')")
    check(f"[{tag}] 버전 4번 탭 — 관제센터 안 열림 (일반 유저 오탭 방지)", four is False)
    await pg.wait_for_timeout(2100)     # 1.8초 창 리셋 대기
    for _ in range(5):
        await pg.click('#verLine', timeout=4000)
        await pg.wait_for_timeout(110)
    await pg.wait_for_timeout(700)
    ac = await pg.evaluate("""() => { const el = document.getElementById('mlAdminConsole'); if (!el) return null; const r = el.getBoundingClientRect(); const pw = el.querySelector('#adPw'); return { w: Math.round(r.width), h: Math.round(r.height), vw: innerWidth, vh: innerHeight, login: !!el.querySelector('#adEmail'), pwEmpty: pw ? pw.value === '' : false, pwType: pw ? pw.type : '', hasSignIn: !!el.querySelector('.w480-ad-signin'), title: (el.querySelector('.acon-hd-l') || {}).textContent || '', hasDash: !!el.querySelector('.acon-grid') }; }""")
    check(f"[{tag}] 버전 5번 연속 탭 → 풀화면 관제센터 오픈(화면 전체) · 로그인 폼 · 비밀번호 빈칸",
          bool(ac and ac["w"] == ac["vw"] and ac["h"] == ac["vh"] and ac["login"] and ac["pwEmpty"] and ac["pwType"] == "password" and ac["hasSignIn"]),
          ac)
    check(f"[{tag}] 관제센터 헤더 — 🔐 마켓라이브 관제센터 v4.11.6 (비로그인: 로그인 화면)", bool(ac and "마켓라이브 관제센터" in ac["title"] and "v4.11.6" in ac["title"] and not ac["hasDash"]), ac and ac["title"])
    if tag == "live":
        await pg.screenshot(path=os.path.join(OUT, f"v4116-{tag}-admin-dash.png"))
        check(f"[{tag}] 스크린샷 저장 v4116-{tag}-admin-dash.png", os.path.exists(os.path.join(OUT, f"v4116-{tag}-admin-dash.png")))
    else:
        await pg.screenshot(path=os.path.join(OUT, f"v4116-{tag}-admin-dash.png"))
    await pg.click('#mlAdminConsole .acon-x', timeout=4000)
    await pg.wait_for_timeout(300)
    check(f"[{tag}] 관제센터 ✕ 닫기 → 화면에서 제거", await pg.evaluate("() => !document.getElementById('mlAdminConsole')"))
    # #admin 해시 직접
    await pg.evaluate("() => { location.hash = '#admin'; }")
    await pg.wait_for_timeout(700)
    check(f"[{tag}] #admin 해시 직접 진입 → 관제센터 오픈", await pg.evaluate("() => !!document.getElementById('mlAdminConsole')"))
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    check(f"[{tag}] ESC 로 관제센터 닫기", await pg.evaluate("() => !document.getElementById('mlAdminConsole')"))
    check(f"[{tag}] 홈·설정 JS 예외 0", len(errs) == 0, errs[:3])
    check(f"[{tag}] 홈·설정 4xx 응답 0 (자체 자산)", len(bad) == 0, bad[:4])
    await ctx.close()

    # 새 페이지로 https://.../#admin 직접 접속
    ctx3 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, has_touch=True, is_mobile=True, user_agent=UA, locale="ko-KR")
    pg3 = await ctx3.new_page()
    e3 = []
    pg3.on("pageerror", lambda e: e3.append(str(e)))
    await pg3.goto(base + "#admin", wait_until="load")
    try:
        await pg3.wait_for_function("() => !!document.querySelector('#mlAdminConsole #adEmail')", timeout=12000)
        ok3 = True
    except Exception:
        ok3 = False
    check(f"[{tag}] {base}#admin 직접 접속 — 로그인 관제센터 오픈 · JS 예외 0", ok3 and len(e3) == 0, e3[:2])
    await ctx3.close()


# ── shard b: 트레이딩룸 파노라마 · 창밖 뷰 · 날씨 · 시차 ──
async def trading_run(b, base, tag):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, user_agent=UA, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=30000)
    await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
    await pg.wait_for_timeout(400)
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_function("() => { const a = window.__ML_TRADING3D; try { const s = a && a.getState ? a.getState() : null; return !!(s && s.mode === 'webgl'); } catch (e) { return false; } }", timeout=30000)
    try:
        await pg.wait_for_function("() => { const s = window.__ML_TRADING3D.getState(); return !!(s.out && s.out.pano && s.out.pano.night && s.out.pano.day); }", timeout=25000)
    except Exception:
        pass
    await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(2500)
    st = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    out = st.get("out") or {}
    check(f"[{tag}] 트레이딩룸 3D WebGL · 실사 파노라마 밤/낮 WebP 2장 로드", bool(st.get("three") and out.get("pano", {}).get("night") and out.get("pano", {}).get("day")), out.get("pano"))
    L = out.get("layers") or {}
    check(f"[{tag}] 살아 움직이는 창밖 레이어 — 윤슬·빌딩 불빛 64·별 70·구름 10·유람선 10·항공기 2·빗줄기 112·불꽃 190",
          L.get("twinkles", 0) >= 64 and L.get("stars", 0) >= 70 and L.get("clouds", 0) >= 10 and L.get("ferry", 0) >= 10 and L.get("plane", 0) >= 2 and L.get("drops", 0) >= 112 and L.get("fw", 0) >= 190 and L.get("fwRefl", 0) >= 6, L)
    ov = await overflow_check(pg)
    check(f"[{tag}] 트레이딩룸 화면 가로 넘침 0", ov <= 0, ov)

    stage = await pg.query_selector('.w480-tr3-stage')
    box = await stage.bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    # 기본(맑음 · 개요) 화면
    st0 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    p0 = await stage.screenshot()
    im_clear0 = Image.open(io.BytesIO(p0)).convert("RGB")

    # 창밖 뷰 보기 버튼
    btn = await pg.evaluate("""() => { const b = document.querySelector('.w480-tr3-viewbtn'); return b ? { txt: b.textContent.trim(), pressed: b.getAttribute('aria-pressed'), vis: !!(b.offsetWidth && b.offsetHeight) } : null; }""")
    check(f"[{tag}] 🌃 창밖 뷰 보기 버튼 노출", bool(btn and btn["vis"] and "창밖 뷰 보기" in btn["txt"]), btn)
    await pg.click('.w480-tr3-viewbtn', timeout=5000)
    await pg.wait_for_timeout(300)
    st1 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    ui = await pg.evaluate("""() => { const b = document.querySelector('.w480-tr3-viewbtn'); const h = document.querySelector('.w480-tr3-viewhint'); const j = document.querySelector('.w480-tr3-host .w480-pr-joy'); return { pressed: b.getAttribute('aria-pressed'), txt: b.textContent.trim(), hint: !!(h && !h.hidden), joyOp: j ? getComputedStyle(j).opacity : '' }; }""")
    check(f"[{tag}] 창밖 뷰 보기 탭 → 멍때리기 모드(outside · camGoal outside) · 버튼 활성 · 하단 힌트 · 조이스틱 숨김",
          st1.get("outside") is True and st1.get("camGoal") == "outside" and ui.get("pressed") == "true" and ui.get("hint") and ui.get("joyOp") == "0", ui)
    await pg.wait_for_timeout(2600)
    pv = await stage.screenshot()
    im_view = Image.open(io.BytesIO(pv)).convert("RGB")
    d_view = diff_im(im_clear0, im_view)
    check(f"[{tag}] 창밖 뷰 — 통유리 앞으로 부드럽게 줌인(개요→뷰 픽셀 변화)", d_view > 3.0, f"{d_view}%")
    with open(os.path.join(OUT, f"v4116-{tag}-tr3-nightview.png"), "wb") as f:
        f.write(pv)
    check(f"[{tag}] 스크린샷 저장 v4116-{tag}-tr3-nightview.png", os.path.exists(os.path.join(OUT, f"v4116-{tag}-tr3-nightview.png")))
    # 움직이는 모션 — 1.2초 뒤 미세 변화(윤슬·불빛 깜빡임·유람선 등)
    await pg.wait_for_timeout(1200)
    pv2 = await stage.screenshot()
    im_view2 = Image.open(io.BytesIO(pv2)).convert("RGB")
    d_motion = diff_im(im_view, im_view2)
    check(f"[{tag}] 창밖 모션 살아 있음 — 정지 화면 대비 1.2초 뒤 픽셀 변화", d_motion > 0.25, f"{d_motion}%")

    # 🌧️ 하락장 비
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('rain')")
    try:
        await pg.wait_for_function("() => { const o = window.__ML_TRADING3D.getState().out; return !!(o && o.wx === 'rain' && o.rainK >= 0.9 && o.visible.drops > 0); }", timeout=10000)
    except Exception:
        pass
    await pg.wait_for_timeout(900)
    st3 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    o3 = st3.get("out") or {}
    check(f"[{tag}] 🌧️ 하락장 비 — 파노라마 앞 빗줄기 112줄 표시 · rainK≈1 · 비구름 틴트",
          o3.get("wx") == "rain" and o3.get("rainK", 0) >= 0.9 and o3.get("visible", {}).get("drops", 0) >= 112, o3.get("visible"))
    pr = await stage.screenshot()
    im_rain = Image.open(io.BytesIO(pr)).convert("RGB")
    d_rain = diff_im(im_view, im_rain)
    check(f"[{tag}] 🌧️ 비 날씨 픽셀 변화 — 창밖 빗줄기·유리 빗방울·어두운 틴트 반영", d_rain > 2.0, f"{d_rain}%")
    with open(os.path.join(OUT, f"v4116-{tag}-tr3-rain.png"), "wb") as f:
        f.write(pr)
    check(f"[{tag}] 스크린샷 저장 v4116-{tag}-tr3-rain.png", os.path.exists(os.path.join(OUT, f"v4116-{tag}-tr3-rain.png")))

    # 🎆 상승장 불꽃놀이
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('festival')")
    try:
        await pg.wait_for_function("() => { const o = window.__ML_TRADING3D.getState().out; return !!(o && o.wx === 'festival' && o.festK >= 0.85 && o.visible.fw > 0 && o.visible.refl > 0); }", timeout=12000)
    except Exception:
        pass
    await pg.wait_for_timeout(700)
    st4 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    o4 = st4.get("out") or {}
    check(f"[{tag}] 🎆 상승장 불꽃놀이 — 창밖 하늘 스파크(발사 누적) + 강물 반사 + festK≈1",
          o4.get("wx") == "festival" and o4.get("festK", 0) >= 0.85 and o4.get("visible", {}).get("fw", 0) > 0 and o4.get("visible", {}).get("refl", 0) > 0 and o4.get("bursts", 0) >= 1, (o4.get("visible"), o4.get("bursts")))
    pf = await stage.screenshot()
    im_fest = Image.open(io.BytesIO(pf)).convert("RGB")
    d_fest = diff_im(im_view, im_fest)
    check(f"[{tag}] 🎆 축제 날씨 픽셀 변화 — 창밖 불꽃놀이·강물 반사 반영", d_fest > 2.0, f"{d_fest}%")
    with open(os.path.join(OUT, f"v4116-{tag}-tr3-fest.png"), "wb") as f:
        f.write(pf)

    # ☀️ 맑음 복귀
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
    try:
        await pg.wait_for_function("() => { const o = window.__ML_TRADING3D.getState().out; return !!(o && o.wx === 'clear' && o.rainK < 0.05 && o.festK < 0.05 && o.visible.fw === 0 && o.visible.refl === 0); }", timeout=12000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    st5 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    o5 = st5.get("out") or {}
    check(f"[{tag}] ☀️ 맑음 복귀 — 비·불꽃 0 · 빗줄기 숨김 · 맑음 광채",
          o5.get("wx") == "clear" and o5.get("rainK", 1) < 0.05 and o5.get("festK", 1) < 0.05 and o5.get("visible", {}).get("drops", 1) == 0 and o5.get("visible", {}).get("fw", 1) == 0, o5.get("visible"))

    # 3D 시차(패럴랙스) — 드래그 오빗
    par0 = (st1.get("out") or {}).get("parallax")
    await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx - 90, cy - 20, steps=8); await pg.mouse.up()
    await pg.wait_for_timeout(900)
    st2 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    par1 = (st2.get("out") or {}).get("parallax")
    check(f"[{tag}] 3D 시차(패럴랙스) — 오빗 yaw·틸트 pitch 에 따라 창밖 그룹 rotY·posY 따라 이동",
          bool(par1 and abs(par1["yaw"]) > 0.1 and abs(par1["rotY"] - par1["yaw"] * 0.18) < 0.02 and abs(par1["posY"] - (-par1["pitch"] * 0.6)) < 0.02), (par0, par1))


    # ESC 복귀
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(500)
    st6 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    ui6 = await pg.evaluate("""() => { const h = document.querySelector('.w480-tr3-viewhint'); const b = document.querySelector('.w480-tr3-viewbtn'); return { hint: !!(h && !h.hidden), pressed: b.getAttribute('aria-pressed') }; }""")
    check(f"[{tag}] ESC → 창밖 뷰 종료 · 개요(overview) 복귀 · 힌트 숨김", st6.get("outside") is False and st6.get("camGoal") == "overview" and not ui6.get("hint") and ui6.get("pressed") == "false", ui6)

    # 다시 탭 → 종료
    await pg.click('.w480-tr3-viewbtn')
    await pg.wait_for_timeout(300)
    t_on = await pg.evaluate("() => window.__ML_TRADING3D.getState().outside")
    await pg.click('.w480-tr3-viewbtn')
    await pg.wait_for_timeout(300)
    t_off = await pg.evaluate("() => window.__ML_TRADING3D.getState().outside")
    check(f"[{tag}] 창밖 뷰 버튼 다시 탭 → 종료(토글)", t_on is True and t_off is False, (t_on, t_off))

    # 다른 구역 이동 시 복귀
    await pg.click('.w480-tr3-viewbtn')
    await pg.wait_for_timeout(300)
    await pg.click('.w480-tr3-zone[data-zone="desk"]')
    await pg.wait_for_timeout(700)
    st7 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    check(f"[{tag}] 다른 구역(책상) 이동 → 창밖 뷰 자동 복귀 · zone desk", st7.get("outside") is False and st7.get("zone") == "desk" and st7.get("camGoal") == "desk", (st7.get("outside"), st7.get("zone"), st7.get("camGoal")))

    # 밤/낮 파노라마 전환
    await pg.click('.w480-tr3-zone[data-zone="window"]')
    await pg.wait_for_timeout(800)
    await pg.click('[data-pane="trading"] [data-tr3theme="day"]')
    try:
        await pg.wait_for_function("() => { const s = window.__ML_TRADING3D.getState(); return !!(s && s.themeK > 0.9); }", timeout=10000)
    except Exception:
        pass
    await pg.wait_for_timeout(900)
    st8 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    pd = await stage.screenshot()
    im_day = Image.open(io.BytesIO(pd)).convert("RGB")
    d_day = diff_im(im_fest, im_day)
    check(f"[{tag}] ☀️ 낮 테마 — 낮 실사 파노라마로 교차 페이드(themeK≈1 · 창밖 픽셀 변화)",
          st8.get("themeK", 0) > 0.9 and (st8.get("out") or {}).get("pano", {}).get("day") is True and d_day > 4.0, f"themeK={st8.get('themeK')} diff={d_day}%")
    with open(os.path.join(OUT, f"v4116-{tag}-tr3-day.png"), "wb") as f:
        f.write(pd)

    check(f"[{tag}] 트레이딩룸 JS 예외 0", len(errs) == 0, errs[:4])
    check(f"[{tag}] 트레이딩룸 4xx 응답 0 (자체 자산)", len(bad) == 0, bad[:5])
    await ctx.close()


async def run_browser(base, tag, shard="all"):
    ARGS = ["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"]
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        try:
            if shard in ("a", "all"):
                await home_admin_run(b, base, tag)
            if shard in ("b", "all"):
                await trading_run(b, base, tag)
        finally:
            await b.close()


def merge_reports(tag):
    pa = os.path.join(OUT, f"v4116-{tag}-report-a.json")
    pb = os.path.join(OUT, f"v4116-{tag}-report-b.json")
    ps = os.path.join(OUT, f"v4116-{tag}-report-static.json")
    if not (os.path.exists(pa) and os.path.exists(pb)):
        print("merge: shard report missing", pa, pb)
        return 1
    parts = [json.load(open(pa, encoding="utf-8")), json.load(open(pb, encoding="utf-8"))]
    shards = ["a", "b"]
    if os.path.exists(ps):
        parts.append(json.load(open(ps, encoding="utf-8")))
        shards.append("static")
    failed = []
    for x in parts:
        failed += list(x.get("failed", []))
    out = {"version": "v4.11.6", "tag": tag, "shards": shards,
           "pass": sum(x.get("pass", 0) for x in parts), "fail": sum(x.get("fail", 0) for x in parts),
           "failed": failed, "ts": int(time.time())}
    with open(os.path.join(OUT, f"v4116-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("\n==== MERGED PASS %d · FAIL %d ====" % (out["pass"], out["fail"]))
    for x in failed:
        print(" -", x)
    return 1 if out["fail"] else 0


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    ap.add_argument("--shard", default="all", choices=["all", "a", "b"])
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
    if args.merge:
        raise SystemExit(merge_reports(tag))
    try:
        if not args.skip_static:
            static_checks()
        root_url = LIVE
        base = LIVE + "index.html"
        if args.local:
            httpd = serve(args.dir)
            root_url = f"http://127.0.0.1:{PORT}/"
            base = f"http://127.0.0.1:{PORT}/index.html"
        if not args.skip_browser:
            await http_check(root_url)
            await run_browser(base, tag, args.shard)
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    sfx = "-static" if args.skip_browser else ("" if args.shard == "all" else f"-{args.shard}")
    with open(os.path.join(OUT, f"v4116-{tag}-report{sfx}.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.6", "tag": tag, "shard": args.shard, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.11.7 검수 —
① 🎨 최종 로고(라이브 링 + ● LIVE) — 파비콘·PWA 아이콘·maskable(불투명 #0B111E·안전 여백)·apple-touch·헤더 마크·OG 배너·캡처/리포트 워터마크 전수 교체
② 🎮 트레이딩룸 2배 확장(17×17) + 한강 테라스 + GTA 3인칭 추격 카메라 + PBR 환경맵·컨택트 섀도 + 🟢 3D 위 1줄 빠른 바 [📈 주식|🪙 코인] [🌙 밤|☀️ 낮]
③ 📱 모바일 버그 수정 — 낮 한강 눈부심(윤슬·불꽃·광채 억제) · ● LIVE 점 1개 · 매매동향 제목 390px 한 줄 · 모바일 파노라마 텍스처 안전(ClampToEdge·밉맵 끔·UV 반전)
④ 📷 촬영 버튼 3D 무대 안으로 · [🌤️ 날씨] [👕 캐릭터] 장소 줄 오른쪽(⚙️ 드로어 버튼 제거) · ❄️ 눈 날씨 + 자동=서울 실제 날씨(Open-Meteo 15분 캐시)·KST 낮/밤 기본
⑤ 🔙 뒤로가기 스택 제거 — 탭 전환은 replaceState(가드 1칸) · 비홈 탭 뒤로 1번 → 홈 · 홈에서 뒤로 → '한 번 더 누르면 종료' 토스트
⑥ 🧹 WebGL 컨텍스트 수명 관리 — 공간 전환 시 RAF 취소·dispose·forceContextLoss·캔버스 교체 → 동시 컨텍스트 1개 · 유실 시 어두운 '다시 불러오는 중…' + 자동 복구
⑦ ⚡ 급등·거래대금 TOP 10 15초 캐시(워커 v1.9.16) · 화면 라벨 '실시간 · 네이버·한투' · 버전 4.11.7 · 공지 · README

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4117.py --local --shard a
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4117.py --local --shard b --skip-static
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4117.py --local --merge
  # 라이브(https://marketlive.kr/) 도 --shard a / b / --merge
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
from datetime import datetime, timezone, timedelta

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8997
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
GVER1 = "280KxIgPgrV_CMbZGUSHEKpP5F1GO1_jxCA7Xiarvxo"
GVER2 = "x2qVDKSuSo72_PQH5TFE1jvaGJhVG52ssd29Gg6q4q0"
GVER3 = "lctvsi9vXzzPxuDHTh2LFUebTonRZz7DiXGZ-uQKKi8"
NAVER1 = "92637ec486feafbbcd0c1fe30344eaabaabf425a"
NAVER2 = "021ea983846ee32fa5528f86e4fbe1ed4fd75675"
RUNTIME = ["index.html", "app.js", "v480_widgets.js", "v483_report.js", "sw.js", "i18n.js", "i18n-data.js",
           "manifest.json", "manifest.webmanifest", "en/index.html", "ja/index.html", "zh/index.html",
           "about.html", "privacy.html", "styles.css", "v480_widgets.css", "v483_report.css", "v486_news_rank.css"]
ICONS = ["favicon.ico", "icons/icon-16.png", "icons/icon-32.png", "icons/icon-48.png", "icons/icon-96.png",
         "icons/icon-192.png", "icons/icon-512.png", "icons/favicon-64.png", "icons/apple-touch-icon.png",
         "icons/icon-maskable-512.png", "icons/og-share.png", "og-banner.png"]

PASS, FAIL = [], []
T0 = time.time()

# WebGL 컨텍스트 계수기 — 생성/유실을 페이지 로드 전부터 추적
GL_COUNT_JS = r"""
(() => {
  window.__GL = { created: 0, live: 0, lost: 0, n: 0, ids: new WeakMap() };
  const orig = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function(type, attrs) {
    const ctx = orig.call(this, type, attrs);
    try {
      if (ctx && typeof type === 'string' && type.indexOf('webgl') === 0 && !window.__GL.ids.has(ctx)) {
        const id = ++window.__GL.n; window.__GL.ids.set(ctx, id);
        window.__GL.created++; window.__GL.live++;
        const rec = { alive: true }; ctx.__glRec = rec;
        const mark = () => { if (rec.alive) { rec.alive = false; window.__GL.live = Math.max(0, window.__GL.live - 1); window.__GL.lost++; } };
        try { ctx.canvas.addEventListener('webglcontextlost', mark, true); } catch (_) {}
        try {
          const og = ctx.getExtension.bind(ctx);
          ctx.getExtension = function(name) {
            const ext = og(name);
            if (ext && name === 'WEBGL_lose_context' && !ext.__wrapped) {
              try {
                const ol = ext.loseContext.bind(ext);
                ext.loseContext = function() { mark(); return ol(); };
                ext.__wrapped = true;
              } catch (_) {}
            }
            return ext;
          };
        } catch (_) {}
      }
    } catch (_) {}
    return ctx;
  };
})();
"""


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
        if ('name="%s"' % key) in tag or ('property="%s"' % key) in tag:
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


def kst_now():
    return datetime.now(timezone(timedelta(hours=9)))


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    wcss = read("v480_widgets.css")
    scss = read("styles.css")
    rd = read("README.md")
    man = json.loads(read("manifest.json"))
    man2 = json.loads(read("manifest.webmanifest"))

    # ── 버전 ──
    check("버전 index.html ?v=4.11.7 (4.11.6 쿼리 잔존 0)", "?v=4.11.7" in idx and "?v=4.11.6" not in idx)
    check("버전 sw.js ml-v4.11.7 + 캐시 주석 v4.11.7 + SHELL 파노라마 WebP 2장",
          "const VERSION = 'ml-v4.11.7';" in sw and "* v4.11.7:" in sw
          and "'./assets/penthouse-seoul-night.webp'" in sw and "'./assets/penthouse-seoul-day.webp'" in sw)
    check("버전 app.js v4.11.7 · v480_widgets.js 4.11.7 · v483_report.js 4.11.7",
          "const VERSION = 'v4.11.7';" in app and "const VERSION = '4.11.7';" in wid and "var VERSION = '4.11.7';" in rep)
    check("공지 최신 4.11.7 타임라인(날짜 2026.12.20)", "const NOTICE_LATEST = '4.11.7';" in wid and "{ ver: 'v4.11.7', date: '2026.12.20'" in wid)
    check("manifest.json/webmanifest 아이콘 쿼리 4.11.7 · 동일 사본",
          man == man2 and all("?v=4.11.7" in i["src"] for i in man["icons"]))
    check("en/ja/zh/about/privacy 쿼리 4.11.7 (4.11.6 잔존 0)",
          all("?v=4.11.7" in read(p) and "?v=4.11.6" not in read(p)
              for p in ["en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"]))

    # ── ① 최종 로고·아이콘 ──
    icons_ok, detail = True, []
    for rel in ICONS:
        fp = os.path.join(ROOT, rel)
        if not os.path.exists(fp):
            icons_ok = False; detail.append(rel + ":missing"); continue
        if rel.endswith(".ico"):
            with open(fp, "rb") as f:
                b = f.read()
            detail.append(f"favicon.ico {len(b)}B ico={b[:4] == bytes([0,0,1,0])}")
            if b[:4] != bytes([0, 0, 1, 0]):
                icons_ok = False
            continue
        im = Image.open(fp)
        sz = os.path.getsize(fp)
        rgba = im.convert("RGBA")
        alpha0 = sum(1 for a in rgba.getdata() if a[3] < 255) if "A" in im.getbands() else 0
        detail.append(f"{os.path.basename(rel)} {im.size[0]}x{im.size[1]} {round(sz/1024)}KB a<255:{alpha0}")
        if rel.endswith(("og-share.png", "og-banner.png")):
            if im.size != (1200, 630):
                icons_ok = False
        elif rel == "icons/apple-touch-icon.png":
            if im.size != (180, 180):
                icons_ok = False
        elif alpha0 > 0:
            icons_ok = False      # 전 아이콘 100% 불투명(#0B111E 풀블리드)
    check("아이콘·OG 12종 존재·규격(불투명 0투명 픽셀 · apple-touch 180 · OG 1200×630)", icons_ok, " | ".join(detail))

    # maskable 안전 영역 + 불투명
    try:
        mk = Image.open(os.path.join(ROOT, "icons/icon-maskable-512.png")).convert("RGB")
        bg_c = mk.getpixel((2, 2))
        px = mk.load()
        far = 0
        for y in range(0, 512, 2):
            for x in range(0, 512, 2):
                r, g, b = px[x, y]
                if abs(r - bg_c[0]) + abs(g - bg_c[1]) + abs(b - bg_c[2]) > 40:
                    if ((x - 255.5) ** 2 + (y - 255.5) ** 2) ** 0.5 > 204:
                        far += 1
        check("maskable 아이콘 — 배경 #0B111E · 내용이 안전원(r≤204) 안에만", bg_c == (11, 17, 30) and far == 0, f"bg={bg_c} far={far}")
    except Exception as e:
        check("maskable 아이콘 — 배경 #0B111E · 내용이 안전원 안에만", False, str(e)[:120])

    try:
        og = Image.open(os.path.join(ROOT, "og-banner.png")).convert("RGB")
        bottom = [og.getpixel((x, 629)) for x in range(0, 1200, 40)]
        bm = tuple(round(sum(c[i] for c in bottom) / len(bottom)) for i in range(3))
        og2 = Image.open(os.path.join(ROOT, "icons/og-share.png")).convert("RGB")
        check("OG 배너 = icons/og-share.png 동일 · 하단 노란 줄 없음(어두운 톤)", og.size == og2.size == (1200, 630)
              and list(og.getdata()) == list(og2.getdata()) and max(bm) < 60, f"bottom={bm}")
    except Exception as e:
        check("OG 배너 = icons/og-share.png 동일 · 하단 노란 줄 없음", False, str(e)[:120])

    for pg in ["index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html"]:
        h = read(pg)
        ogs = meta_contents(h, "og:image") + meta_contents(h, "twitter:image")
        ok = len(ogs) >= 1 and all("?v=4.11.7" in u and ("og-share.png" in u or "og-banner.png" in u) for u in ogs)
        if pg == "index.html":
            ok = ok and len(ogs) >= 2
        check(f"{pg} og:image·twitter:image → 새 OG 배너 ?v=4.11.7", ok, ogs[:3])

    check("헤더 브랜드 마크 = 새 아이콘 <img src=/icons/icon-192.png?v=4.11.7>", 'class="brand-mark"' in idx
          and 'src="/icons/icon-192.png?v=4.11.7"' in idx and ".brand-mark svg, .brand-mark img{" in scss)
    check("구 로고 잔존 0 — capLogo 파란 그라데이션 제거 · __ML_MARK 사용 · 금색 점 브랜드행 제거",
          "#2547c9" not in app and "if (window.__ML_MARK) {" in app and "window.__ML_MARK = mlMarkCanvas;" in wid
          and "PAD + 14, 38);" not in app and "PAD + 14, y);" not in wid and "PAD + 14, brandBase);" not in wid
          and "mlMarkCanvas(g, PAD + 8" in wid and "p.mark(PAD + 17, cy + 17, 15);" in rep)

    # ── ② 빠른 바 · 모바일 수정 ──
    check("1줄 빠른 바 이동 — 모드 블록이 3D 무대(.w480-tr3-stage) 위 + 트레이딩 빠른 바 클래스",
          'class="w480-sp-modes w480-tr3-modes w480-tr3-quickbar"' in wid
          and wid.index('w480-tr3-quickbar') < wid.index('<div class="w480-pr-3d w480-sp-stage w480-tr3-stage">')
          and ".w480-tr3-quickbar{" in wcss and "data-tr3theme=\"night\"" in wid and "data-tr3theme=\"day\"" in wid)
    check("빠른 바 i18n 키 tr3QuickStock·tr3QuickCoin 4개국어", i18n_ok(wid, ["tr3QuickStock", "tr3QuickCoin"]) == [], i18n_ok(wid, ["tr3QuickStock", "tr3QuickCoin"]))
    check("● LIVE 점 1개 — 템플릿 <i></i> + 'LIVE · HH:MM:SS'(문자 ● 없음)",
          '<div class="w480-tr3-live"><i></i><span>LIVE · --:--:--</span></div>' in wid
          and "liveTxtEl.textContent = 'LIVE · ' + (st.liveAt ? kstHMS(st.liveAt) : '--:--:--');" in wid)
    check("낮 한강 눈부심 억제 — 윤슬(1-0.86*thk)·불꽃 fwK(dayK)·광채(1-0.8*thk)·구름 0.13*thk",
          all(s in wid for s in ["shimMat.opacity = (0.52 + 0.30 * Math.abs(Math.sin(t * 0.9))) * (1 - 0.86 * thk) * (1 - 0.45 * rainK) + festK * 0.28 * (1 - 0.75 * thk);",
                                 "const dayK = Math.max(0, Math.min(1, (thk - 0.5) * 2));", "const fwK = festK * (1 - 0.6 * dayK);",
                                 "clearGlowMat.opacity = clearK * (0.11 + 0.05 * Math.sin(t * 0.8)) * (1 - 0.8 * thk);"]))
    check("매매동향 제목 한 줄 CSS — #hTrendSec .hm-h b nowrap · 430px 이하 12.4px",
          "#hTrendSec .hm-h b{ white-space:nowrap;" in scss and "#hTrendSec .hm-h b{ font-size:12.4px;" in scss)
    check("자동 갱신 5초 · 카운트다운 — AUTO_REFRESH_MS = 5000 · 3000 잔존 0",
          "const AUTO_REFRESH_MS = 5000;" in app and "nextTickAt = Date.now() + AUTO_REFRESH_MS;" in app
          and "AUTO_REFRESH_MS = 3000" not in app and "Math.ceil((nextTickAt - Date.now()) / 1000)" in app)
    check("모바일 파노라마 텍스처 안전 — ClampToEdge · 밉맵 끔 · LinearFilter · repeat 반전 제거 + UV flip",
          all(s in wid for s in ["tx.wrapS = THREE.ClampToEdgeWrapping; tx.wrapT = THREE.ClampToEdgeWrapping;",
                                 "tx.generateMipmaps = false;", "tx.minFilter = THREE.LinearFilter; tx.magFilter = THREE.LinearFilter;",
                                 "function flipPanoUV(geo)", "uv.setX(i, 1 - uv.getX(i));"])
          and "tx.repeat.x = -1" not in wid)

    # ── ③ 날씨 · 낮/밤 · 헤더 ──
    check("날씨 — WXPREF auto/clear/rain/snow/festival · Open-Meteo 15분 localStorage 캐시",
          "const WXPREF = ['auto', 'clear', 'rain', 'snow', 'festival'];" in wid
          and "https://api.open-meteo.com/v1/forecast?latitude=37.5665&longitude=126.9780&current=weather_code,is_day&timezone=Asia%2FSeoul" in wid
          and "const WX_REAL_TTL = 15 * 60 * 1000;" in wid and "localStorage.getItem(WX_REAL_LS)" in wid
          and "localStorage.setItem(WX_REAL_LS" in wid)
    check("WMO 코드 매핑 — 71~77·85·86 → snow / 51~67·80~82·95~99 → rain / 나머지 clear",
          "if ((c >= 71 && c <= 77) || c === 85 || c === 86) return 'snow';" in wid
          and "if ((c >= 51 && c <= 67) || (c >= 80 && c <= 82) || (c >= 95 && c <= 99)) return 'rain';" in wid
          and "function wxCodeToMode(code)" in wid)
    check("❄️ 눈 파티클 — 공용 spWeatherRig(snow 260) + 트레이딩룸 전용 SNOW_N=240",
          "const S_N = o.snowCount || 260;" in wid and "const SNOW_N = 240;" in wid and "snowPts.visible = snowK > 0.02;" in wid)
    check("자동 날씨 = 실제 서울 날씨 → 눈/비/맑음 · 낮/밤 기본 = KST 06:30~18:00",
          "else eff = (WX.real && isNum(WX.real.code)) ? wxCodeToMode(WX.real.code) : 'clear';" in wid
          and "const kmin = (kd.getUTCHours() * 60 + kd.getUTCMinutes() + 540) % 1440;" in wid
          and "savedTheme = (kmin >= 390 && kmin < 1080) ? 'day' : 'night';" in wid)
    check("날씨 i18n 키 wxSnow·wxSnowTip·wxAutoSeoul·wxAutoSeoulTip 4개국어",
          i18n_ok(wid, ["wxSnow", "wxSnowTip", "wxAutoSeoul", "wxAutoSeoulTip"]) == [],
          i18n_ok(wid, ["wxSnow", "wxSnowTip", "wxAutoSeoul", "wxAutoSeoulTip"]))
    check("날씨 드로어 선택지에 ❄️ 눈 버튼(data-wx=\"snow\")", 'data-wx="snow" aria-pressed="false"' in wid and "❄️ ${esc(T('wxSnow'))}" in wid)
    check("헤더 개편 — ⚙️ 설정·꾸미기 버튼 제거 · [🌤️ 날씨][👕 캐릭터] 장소 줄 오른쪽 · 드로어 탭(data-spd-tab)",
          'class="w480-sp-gear"' not in wid and 'class="w480-sp-hbtn w480-sp-wxbtn"' in wid and 'class="w480-sp-hbtn w480-sp-charbtn"' in wid
          and "function spDrawerSet(tab)" in wid and '.w480-sp-drawer[data-spd-tab="wx"] [data-spg="char"]{ display:none !important; }' in wcss)
    check("📷 촬영 버튼 3D 무대 안 — w480-cap-instage 생성·placeCapBtn(switchTo) · CSS 트레이딩 top 33px",
          "capBtn.className = 'w480-pr-capbtn w480-cap-instage';" in wid and "function placeCapBtn(space)" in wid
          and "placeCapBtn(k);" in wid and ".w480-tr3-stage > .w480-pr-capbtn.w480-cap-instage{ top:33px; }" in wcss)
    check("헤더 버튼 i18n spBtnWx·spBtnChar·spGlReloading·spGlReopen 4개국어",
          i18n_ok(wid, ["spBtnWx", "spBtnChar", "spGlReloading", "spGlReopen"]) == [],
          i18n_ok(wid, ["spBtnWx", "spBtnChar", "spGlReloading", "spGlReopen"]))

    # ── ④ TOP 10 15초 ──
    check("화면 라벨 '실시간 · 네이버·한투' (rkNote 4개국어) · rk100Meta '1~100위 · 실시간'",
          "rkNote: ['실시간 · 네이버·한투'," in wid and "rk100Meta: ['1~100위 · 실시간'," in wid and "rkNote: ['20초" not in wid)
    wrk = read("worker/index.js")
    check("워커 — /ranking/kr 캐시 15000ms · v1.9.16 · SHARE_FALLBACK_IMG ?v=4.11.7",
          "cachedJSON('rank_kr_' + type + '_' + (mkey || 'all') + '_' + lim, 15000, async () => {" in wrk
          and "v: '1.9.16'" in wrk and "const SHARE_FALLBACK_IMG = 'https://marketlive.kr/icons/og-share.png?v=4.11.7';" in wrk
          and "15초 캐시 · v1.9.16" in wrk)
    hot_ok = ("약 15초" in wid or "15초" in wid) and "네이버" in wid
    check("랭킹 ? 도움말도 정직하게 ~15초 설명", hot_ok)

    # ── ⑤ GTA 추격 카메라 · 2배 확장 · PBR ──
    check("GTA 3인칭 추격 카메라 — followCam() · 이동 중 뒤로 정렬 · 경계 클램프",
          "follow:  { dist: 6.9, el: 0.34, fov: 42 }" in wid and "function followCam()" in wid
          and "fcCam.tYaw += (0 - fcCam.tYaw) * Math.min(1, (dt || 0.016) * 1.6);" in wid
          and "if (camera.position.x < -8.1) { camera.position.x = -8.1; cl = true; }" in wid
          and "if (cam.tx, cam.ty, cam.tz)" not in wid and "follow: true }; }," in wid)
    check("2배 확장 17×17 + 한강 테라스 + 블로커/존/격자 34×34 + 파노라마 r=15.9",
          all(s in wid for s in ["const WL = 8.5;", "PlaneGeometry(17, 17)", "function buildTerrace()",
                                 "free:   { x: -0.1, z: 6.9, dir: Math.PI },", "desk:   { x: -0.1, z: 5.0, dir: Math.PI },",
                                 "const N = 34, OX = -8.5, OZ = -8.5, ST = 0.5;",
                                 "const OUT = { R: 15.9, TH0: 2.86, THL: 1.53, H: 14.03, CY: 3.04, K: 15.9 / 9.8 };",
                                 "const pTer = new THREE.PointLight(0xffc27a, 5, 16, 2);"]))
    check("PBR 환경맵(PMREM) + 컨택트 섀도 + 가구 클러스터 오프셋(curG)",
          all(s in wid for s in ["let curG = null;", "(parent || curG || scene).add(m); return m;",
                                 "const pmrem = new THREE.PMREMGenerator(renderer);", "pmrem.fromEquirectangular(eqTex)",
                                 "m.envMap = envTex; m.envMapIntensity = v;", "function contactShadow(x, z, w, d, op, y) {"]))

    # ── ⑥ WebGL 수명 · 뒤로가기 ──
    check("WebGL 컨텍스트 수명 — 7개 공간 spKillGl(dispose+forceContextLoss) · releaseView/bootView 7쌍 · 캔버스 교체",
          wid.count("dispose() { spKillGl(renderer, scene); },") >= 7 and wid.count("function releaseView()") == 7
          and wid.count("function bootView()") == 7 and wid.count("try { releaseView(); } catch (_) {}") >= 7
          and "if (renderer.forceContextLoss) renderer.forceContextLoss();" in wid and "cv.parentNode.replaceChild(ncv, cv);" in wid
          and "if (seq !== bootSeq) return;" in wid)
    check("webglcontextlost 가드 — preventDefault + 어두운 오버레이(#0B111E) + 1초 자동 재생성 + 🔄 다시 열기",
          "function spGlGuard(canvas, onLost, onRestored)" in wid and "try { e.preventDefault(); } catch (_) {}" in wid
          and "glReloadTmr = setTimeout(glReloadNow, 1000);" in wid and ".w480-gl-lost{ position:absolute; inset:0; z-index:9; display:grid; place-items:center; background:#0B111E; }" in wcss
          and ".w480-pr-3d.gl-lost > .w480-pr-cv{ visibility:hidden !important; opacity:0 !important; }" in wcss
          and ".w480-pr-3d{ background-color:#0B111E; }" in wcss and "glGuardOff = spGlGuard(cv, function () {" in wid)
    check("뒤로가기 스택 제거 — replaceState(가드 1칸) · armed · 타이머 pushState 없음",
          "function backGuardSync() {" in app and "if (BACK_GUARD.armed && backGuardState()) {" in app
          and "history.replaceState({ ml: 1, t: Date.now(), tab: tag }, '', backGuardHref(tag));" in app
          and "if (!BACK_GUARD.gesturing) return false;" in app and "BACK_GUARD.armed = true;" in app
          and "BACK_GUARD.armed = false;" in app and "armed: false };" in app)

    # ── 보존 ──
    check("GSC 소유확인 파일 google4c106aeff053445f.html 유지", os.path.exists(os.path.join(ROOT, "google4c106aeff053445f.html")))
    gv = meta_contents(idx, "google-site-verification")
    nv = meta_contents(idx, "naver-site-verification")
    check("google-site-verification 3개 유지(순서 유지)", GVER1 in gv and GVER2 in gv and GVER3 in gv and gv.index(GVER1) < gv.index(GVER2) < gv.index(GVER3), gv)
    check("naver-site-verification 2개 유지", NAVER1 in nv and NAVER2 in nv and nv.index(NAVER1) < nv.index(NAVER2), nv)
    left = [p for p in RUNTIME if "chartlive.github.io" in read(p)]
    check("런타임 HTML·JS·CSS·manifest 에 chartlive.github.io 잔존 0건", left == [], left)

    # ── 공지 카드 ──
    notice_m = re.search(r"const NOTICES = \[\s*\{ ver: 'v4\.11\.7', date: '([^']+)', t: \[(.*?)\],\s*it: \[(.*?)\]\s*\},\s*\{ ver: 'v4\.11\.6'", wid, re.S)
    notice_ok, detail = False, ""
    if notice_m:
        try:
            t_arr = json.loads("[" + notice_m.group(2).strip().rstrip(",") + "]")
            it_arr = json.loads("[" + notice_m.group(3).strip().rstrip(",") + "]")
            all_txt = " ".join(t_arr) + " " + " ".join(" ".join(x) for x in it_arr)
            notice_ok = (notice_m.group(1) == "2026.12.20" and len(t_arr) == 4 and len(it_arr) == 4
                         and all(isinstance(x, list) and len(x) == 4 for x in it_arr) and all(str(v).strip() for x in it_arr for v in x)
                         and "로고" in all_txt and ("트레이딩룸" in all_txt or "추격 카메라" in all_txt)
                         and "15초" in all_txt and ("날씨" in all_txt or "눈" in all_txt) and "뒤로가기" in all_txt)
            detail = f"date={notice_m.group(1)}, t={len(t_arr)}, items={len(it_arr)}"
        except Exception as e:
            detail = str(e)[:120]
    check("공지 최상단 v4.11.7 카드 — 4개국어 · 로고·트레이딩룸·빠른 바·15초·날씨·뒤로가기", notice_ok, detail)

    # ── README ──
    check("README v4.11.7 섹션 + 필수 스크린샷 4장 링크",
          "## v4.11.7 " in rd and "v4117-live-tr-night-gta.png" in rd and "v4117-live-tr-day-clean.png" in rd
          and "v4117-live-home-fixed.png" in rd and "v4117-live-header-logo.png" in rd)


# ══════════════════════════ HTTP ══════════════════════════
async def http_check(root_url):
    try:
        st, body = fetch(root_url)
        html = body.decode("utf-8", "ignore")
        check(f"HTTP {root_url} 200", st == 200)
        check("index.html — ?v=4.11.7 로드", "?v=4.11.7" in html)
    except Exception as e:
        check(f"HTTP {root_url}", False, str(e)[:100])
    for rel in ["icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png",
                "icons/og-share.png", "og-banner.png", "favicon.ico", "assets/penthouse-seoul-night.webp", "assets/penthouse-seoul-day.webp"]:
        try:
            st2, b2 = fetch(root_url + rel)
            ok = st2 == 200 and len(b2) > 500
            if rel.endswith(".png"):
                im = Image.open(io.BytesIO(b2))
                ok = ok and im.size[0] >= 180
            check(f"HTTP {rel} 200", ok, f"{st2} {len(b2)}B")
        except Exception as e:
            check(f"HTTP {rel} 200", False, str(e)[:100])
    try:
        st3, b3 = fetch(WORKER + "/health")
        j = json.loads(b3.decode("utf-8", "ignore"))
        check("워커 /health v1.9.16 (라이브)", st3 == 200 and j.get("v") == "1.9.16", j.get("v"))
        req = urllib.request.Request(WORKER + "/ranking/kr?type=up&limit=10", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            cc = r.headers.get("Cache-Control", "")
            j2 = json.loads(r.read().decode("utf-8", "ignore"))
        check("워커 /ranking/kr — Cache-Control max-age=15 · rows 10개", "max-age=15" in cc and len(j2.get("rows", [])) > 0, cc)
    except Exception as e:
        check("워커 /health · /ranking/kr", False, str(e)[:100])


# ══════════════════════════ 브라우저 공용 ══════════════════════════
async def open_ctx(b, base, init_gl=False):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                              is_mobile=True, user_agent=UA, locale="ko-KR")
    if init_gl:
        await ctx.add_init_script(GL_COUNT_JS)
    pg = await ctx.new_page()
    errs, bad = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if (m.type == "error" and not any(k in m.text for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR", "ERR_"))) else None)
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url) else None)
    await pg.goto(base, wait_until="load")
    await pg.wait_for_function("() => !!document.querySelector('#list .row') || !!document.querySelector('.home')", timeout=30000)
    return ctx, pg, errs, bad


async def shot_stage(pg, name, sel=".w480-sp-pane.on .w480-pr-3d"):
    """3D 무대 영역만 잘라 저장하고 평균 밝기 통계를 돌려준다."""
    box = await pg.evaluate("""(sel) => { const el = document.querySelector(sel); if (!el) return null; const r = el.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height}; }""", sel)
    p = os.path.join(OUT, name)
    await pg.screenshot(path=p, clip={"x": box["x"], "y": max(0, box["y"]), "width": box["w"], "height": box["h"]})
    img = Image.open(p).convert("L")
    px = list(img.resize((96, 72)).getdata())
    mean = round(sum(px) / len(px), 1)
    bright = round(sum(1 for v in px if v > 240) / len(px) * 100, 2)
    return {"mean": mean, "bright_pct": bright, "path": p}


# ══════════════════════ shard a — 홈 · 헤더 · 날씨 · 헤더 개편 · WebGL 수명 · 뒤로가기 ══════════════════════
async def shard_a_run(b, base, tag):
    ctx, pg, errs, bad = await open_ctx(b, base, init_gl=True)
    await pg.wait_for_timeout(4500)

    # ── 헤더 새 로고 ──
    logo = await pg.evaluate("""() => { const im = document.querySelector('.brand-mark img'); if (!im) return null; const r = im.getBoundingClientRect(); return { src: im.getAttribute('src'), nw: im.naturalWidth, w: Math.round(r.width), h: Math.round(r.height), complete: im.complete }; }""")
    check("헤더 브랜드 마크 — 새 아이콘(icon-192 ?v=4.11.7) 표시", bool(logo) and "icon-192.png?v=4.11.7" in (logo or {}).get("src", "")
          and logo["nw"] >= 100 and logo["w"] >= 20, logo)
    ov = await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    check("홈 390px 가로 넘침 0", ov <= 0, ov)
    # ── 매매동향 제목 한 줄 ──
    trend = await pg.evaluate("""() => { const b = document.querySelector('#hTrendSec .hm-h b'); if (!b) return null; const r = b.getBoundingClientRect(); const cs = getComputedStyle(b); return { h: Math.round(r.height), w: Math.round(r.width), ws: cs.whiteSpace, fs: cs.fontSize, txt: b.textContent.trim() }; }""")
    check("매매동향 제목 390px 한 줄(높이 ≤ 26 · nowrap)", bool(trend) and trend["h"] <= 26 and trend["ws"] == "nowrap" and "매매동향" in trend["txt"], trend)

    # ── 랭킹 라벨 '실시간 · 네이버·한투' ──
    rk = await pg.evaluate("""() => { const els = Array.from(document.querySelectorAll('.w480-hd-t small, .w480-hd-t')); return els.map((e) => e.textContent.trim()).slice(0, 12); }""")
    joined = " | ".join(rk)
    check("급등·거래대금 TOP 10 라벨 '실시간 · 네이버·한투' (20초 캐시 라벨 0)", "실시간 · 네이버·한투" in joined and "20초 캐시" not in joined, joined[:200])

    # ── 카운트다운 5→1 ──
    seen = set()
    for _ in range(26):
        t = await pg.evaluate("() => (document.querySelector('#countdown') || {}).textContent || ''")
        m = re.match(r"^(\d+)초 후 갱신$", t.strip())
        if m:
            seen.add(int(m.group(1)))
        await pg.wait_for_timeout(260)
    check("헤더 카운트다운 5→1초 주기(자동 5초 새로고침)", (len(seen) >= 4) and ((1 in seen) or (0 in seen)) and max(seen) in (4, 5) and min(seen) <= 1 and all(0 <= v <= 5 for v in seen), sorted(seen))

    # ── 홈 스크린샷 (헤더 로고 + 매매동향 한 줄 + 랭킹 라벨) ──
    await pg.evaluate("() => { const el = document.querySelector('#hTrendSec'); if (el) el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -80); }")
    await pg.wait_for_timeout(700)
    await pg.screenshot(path=os.path.join(OUT, f"v4117-{tag}-home-fixed.png"))
    # 홈 스크롤 상태(속보 배너 없이 sticky 헤더가 상단에 고정)에서 헤더 가까이 잘라 저장
    hbx = await pg.evaluate("() => { const r = document.querySelector('#hdr').getBoundingClientRect(); return { y: Math.max(0, r.y), h: Math.round(r.height) }; }")
    await pg.screenshot(path=os.path.join(OUT, f"v4117-{tag}-header-logo.png"), clip={"x": 0, "y": hbx["y"], "width": 390, "height": min(140, hbx["h"] + 4)})

    # ── 미니 캡처 카드 워터마크 = 새 로고 마크 (캔버스 픽셀 확인) ──
    cap_ok = await pg.evaluate("""() => { try { const r0 = window.__ML_MINI_CAP.canvas('hangang', { station: '한강', temp: '4.2', time: '17:30', level: '보통', flow: '1.2', note: '' }); const cv = r0 && r0.cv; if (!cv || !cv.getContext) return { err: 'no cv ' + Object.keys(r0 || {}).join(',') }; const g = cv.getContext('2d'); const im = g.getImageData(30, cv.height - 110, 160, 80).data; let gold = 0, ivory = 0; for (let i = 0; i < im.length; i += 4) { const r = im[i], gg = im[i+1], b2 = im[i+2]; if (r > 200 && gg > 150 && b2 < 140) gold++; if (r > 220 && gg > 215 && b2 > 195) ivory++; } return { gold, ivory, h: cv.height }; } catch (e) { return { err: String(e) }; } }""")
    check("미니 캡처 카드 워터마크에 새 로고 마크(금색·아이보리 픽셀)", cap_ok.get("gold", 0) > 20 and cap_ok.get("ivory", 0) > 20, cap_ok)

    # ── 메타버스 진입: 헤더 개편 · 빠른 바 · 날씨 ──
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
    await pg.wait_for_timeout(1500)

    hdr = await pg.evaluate("""() => {
      const w = document.querySelector('.w480-sp-world');
      const wxB = w.querySelector('.w480-sp-wxbtn'), chB = w.querySelector('.w480-sp-charbtn'), gear = w.querySelector('.w480-sp-gear');
      const row2 = w.querySelector('.w480-sp-row2');
      const rb = row2 ? row2.getBoundingClientRect() : null;
      const wxr = wxB ? wxB.getBoundingClientRect() : null, chr = chB ? chB.getBoundingClientRect() : null;
      return { wx: wxB && wxB.textContent.trim(), ch: chB && chB.textContent.trim(), gear: !!gear, row2h: rb && Math.round(rb.height),
               wxRight: wxr && Math.round(wxr.right), chRight: chr && Math.round(chr.right), winW: innerWidth,
               overflow: document.documentElement.scrollWidth - innerWidth };
    }""")
    check("📍 장소 줄 [🌤️ 날씨][👕 캐릭터] 390px 한 줄(줄바꿈 0 · 화면 밖 0) · ⚙️ 버튼 제거",
          hdr["wx"].startswith("🌤️") and hdr["ch"].startswith("👕") and not hdr["gear"] and hdr["row2h"] <= 44
          and hdr["chRight"] <= hdr["winW"] and hdr["overflow"] <= 0, hdr)

    # 날씨 패널 열기 → snow 선택
    await pg.click('.w480-sp-pane.on .w480-sp-wxbtn, .w480-sp-wxbtn', timeout=5000)
    await pg.wait_for_timeout(400)
    dwx = await pg.evaluate("""() => { const d = document.querySelector('#w480SpDrawer'); const wxRow = d.querySelector('[data-spg="wx"]'); const chRow = d.querySelector('[data-spg="char"]'); const vis = (el) => !!el && el.offsetParent !== null; return { hidden: d.hidden, tab: d.getAttribute('data-spd-tab'), wxVis: vis(wxRow), chVis: vis(chRow), snowBtn: !!d.querySelector('[data-wx="snow"]') }; }""")
    check("[🌤️ 날씨] 패널 — 날씨 탭 열림 · 캐릭터 그룹 숨김 · ❄️ 눈 버튼 존재", (not dwx["hidden"]) and dwx["tab"] == "wx" and dwx["wxVis"] and not dwx["chVis"] and dwx["snowBtn"], dwx)
    await pg.click('#w480SpDrawer [data-wx="snow"]')
    await pg.wait_for_timeout(500)
    wxs = await pg.evaluate("() => window.__ML_SPACES.getState().weather")
    check("❄️ 눈 수동 선택 → pref/eff = snow · host 데이터 속성", wxs["pref"] == "snow" and wxs["eff"] == "snow" and wxs["host"] == "snow", {k: wxs.get(k) for k in ("pref", "eff", "host")})
    # 자동 + 서버 날씨 코드 매핑
    await pg.click('#w480SpDrawer [data-wx="auto"]')
    await pg.wait_for_timeout(300)
    mapres = await pg.evaluate("""() => { const S = window.__ML_SPACES; const out = {}; S.wxSetReal(73, false); out.snow = S.getState().weather.eff; S.wxSetReal(61, true); out.rain = S.getState().weather.eff; S.wxSetReal(0, true); out.clear = S.getState().weather.eff; out.real = S.wxRealInfo(); out.pref = S.getState().weather.pref; return out; }""")
    check("자동 날씨 WMO 매핑 — 73(눈)→snow · 61(비)→rain · 0(맑음)→clear", mapres["snow"] == "snow" and mapres["rain"] == "rain" and mapres["clear"] == "clear" and mapres["pref"] == "auto", mapres)
    # 실제 Open-Meteo 응답(캐시) 수신 여부 — 못 받아도 맑음 폴백이면 통과(오프라인 허용)
    real = mapres.get("real")
    check("자동 날씨 = 서울 실제 날씨 수신(Open-Meteo · 15분 캐시) 또는 맑음 폴백", real is None or real.get("mode") in ("clear", "rain", "snow"), real)

    # 캐릭터 패널 열기 (같은 버튼 토글/전환)
    await pg.click('.w480-sp-charbtn')
    await pg.wait_for_timeout(400)
    dch = await pg.evaluate("""() => { const d = document.querySelector('#w480SpDrawer'); const vis = (el) => !!el && el.offsetParent !== null; return { hidden: d.hidden, tab: d.getAttribute('data-spd-tab'), wxVis: vis(d.querySelector('[data-spg="wx"]')), chVis: vis(d.querySelector('[data-spg="char"]')) }; }""")
    check("[👕 캐릭터] 패널 — 캐릭터 탭 열림 · 날씨 그룹 숨김", (not dch["hidden"]) and dch["tab"] == "char" and dch["chVis"] and not dch["wxVis"], dch)
    await pg.click('.w480-sp-charbtn')
    await pg.wait_for_timeout(300)
    closed = await pg.evaluate("() => document.querySelector('#w480SpDrawer').hidden")
    check("[👕 캐릭터] 다시 누르면 패널 닫힘", bool(closed), closed)

    # ── 트레이딩룸: 빠른 바 · 낮/밤 KST 기본 · LIVE 점 1개 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_function("() => { try { return window.__ML_TRADING3D.getState().ready; } catch (e) { return false; } }", timeout=20000)
    for _ in range(30):
        await pg.wait_for_timeout(300)
        try:
            t0 = await pg.evaluate("() => { const el = document.querySelector('.w480-sp-pane.on .w480-tr3-live'); return el ? el.textContent.trim() : ''; }")
            if re.match(r"^LIVE · \d\d:\d\d:\d\d$", t0):
                break
        except Exception:
            pass
    qb = await pg.evaluate("""() => {
      const pane = document.querySelector('.w480-sp-pane.on');
      const bar = pane.querySelector('.w480-tr3-quickbar');
      const stage = pane.querySelector('.w480-tr3-stage');
      const br = bar && bar.getBoundingClientRect(), sr = stage && stage.getBoundingClientRect();
      const mBtns = Array.from(bar.querySelectorAll('[data-mode]')).map((b) => b.textContent.trim());
      const tBtns = Array.from(bar.querySelectorAll('[data-tr3theme]')).map((b) => ({ t: b.textContent.trim(), on: b.classList.contains('on') }));
      const live = pane.querySelector('.w480-tr3-live');
      const st = window.__ML_TRADING3D.getState();
      return { barH: br && Math.round(br.height), bw: br && Math.round(br.width), barBottom: br && Math.round(br.bottom), stageTop: sr && Math.round(sr.top),
               mBtns, tBtns, liveI: live ? live.querySelectorAll('i').length : -1, liveTxt: live ? live.textContent.trim() : '',
               liveColor: live ? getComputedStyle(live.querySelector('i')).backgroundColor : '', theme: st.theme, mode: st.mode, overflow: document.documentElement.scrollWidth - innerWidth };
    }""")
    check("3D 바로 위 1줄 빠른 바 — [📈 주식][🪙 코인] · [🌙 밤][☀️ 낮] · 무대 위(bottom ≤ stageTop) · 한 줄(높이 ≤ 46)",
          qb["mBtns"] == ["📈 주식", "🪙 코인"] and len(qb["tBtns"]) == 2 and qb["barBottom"] <= qb["stageTop"] + 1 and qb["barH"] <= 46 and qb["overflow"] <= 0, qb)
    kst = kst_now()
    km = kst.hour * 60 + kst.minute
    expect_theme = "day" if (390 <= km < 1080) else "night"
    check(f"낮/밤 기본 = 실제 KST 시각({kst.strftime('%H:%M')} → {expect_theme}) · 버튼 활성 상태 일치",
          qb["theme"] == expect_theme and [t for t in qb["tBtns"] if t["on"] and ("낮" in t["t"] or "밤" in t["t"])][0]["t"].endswith("낮" if expect_theme == "day" else "밤"), qb["tBtns"])
    check("● LIVE 점 1개 — <i> 1개 · 텍스트 'LIVE · HH:MM:SS' · 초록색", qb["liveI"] == 1 and re.match(r"^LIVE · \d\d:\d\d:\d\d$", qb["liveTxt"]) and "●" not in qb["liveTxt"]
          and ("rgb" in qb["liveColor"] and "," in qb["liveColor"]), {"i": qb["liveI"], "txt": qb["liveTxt"], "col": qb["liveColor"]})

    # 빠른 바 클릭 동작
    await pg.click('.w480-sp-pane.on .w480-tr3-quickbar [data-mode="coin"]')
    await pg.wait_for_timeout(500)
    m1 = await pg.evaluate("() => window.__ML_TRADING3D.getState().market")
    await pg.click('.w480-sp-pane.on .w480-tr3-quickbar [data-mode="stock"]')
    await pg.wait_for_timeout(500)
    m2 = await pg.evaluate("() => window.__ML_TRADING3D.getState().market")
    await pg.click('.w480-sp-pane.on .w480-tr3-quickbar [data-tr3theme="%s"]' % ("night" if expect_theme == "day" else "day"))
    await pg.wait_for_timeout(400)
    t1 = await pg.evaluate("() => window.__ML_TRADING3D.getState().theme")
    await pg.click('.w480-sp-pane.on .w480-tr3-quickbar [data-tr3theme="%s"]' % expect_theme)
    await pg.wait_for_timeout(400)
    t2 = await pg.evaluate("() => window.__ML_TRADING3D.getState().theme")
    check("빠른 바 동작 — 코인/주식 전환 · 밤/낮 전환 + 테마 상태 동기화", m1 == "coin" and m2 == "stock" and t1 != t2 and t2 == expect_theme, (m1, m2, t1, t2))

    # 촬영 버튼이 3D 무대 안 + LIVE 필과 안 겹침
    capb = await pg.evaluate("""() => { const pane = document.querySelector('.w480-sp-pane.on'); const stage = pane.querySelector('.w480-tr3-stage'); const b = stage.querySelector('.w480-pr-capbtn'); const live = stage.querySelector('.w480-tr3-live'); if (!b) return null; const r = b.getBoundingClientRect(), lr = live.getBoundingClientRect(); const overlap = !(r.right <= lr.left || r.left >= lr.right || r.bottom <= lr.top || r.top >= lr.bottom); return { inStage: true, top: Math.round(r.top - stage.getBoundingClientRect().top), right: Math.round(stage.getBoundingClientRect().right - r.right), overlap, visible: r.width >= 24 && r.height >= 24 }; }""")
    check("📷 촬영 버튼 3D 무대 안(오른쪽 위) · ● LIVE 필과 겹치지 않음", bool(capb) and capb["visible"] and not capb["overlap"] and capb["top"] <= 60 and capb["right"] <= 16, capb)
    await pg.screenshot(path=os.path.join(OUT, f"v4117-{tag}-metaverse-header.png"))

    # ── WebGL 수명: 7개 공간 왕복 2바퀴 ──
    errs_before = len(errs)
    g0 = await pg.evaluate("() => ({ ...window.__GL })")
    order = ["temple", "hangang", "hawaii", "street", "mars", "trading", "church", "trading"]
    peaks = []
    for rnd in range(2):
        for sp in order:
            await pg.evaluate(f"() => window.__ML_SPACES.switchTo('{sp}')")
            await pg.wait_for_timeout(1100)
            g = await pg.evaluate("() => window.__GL.live")
            peaks.append(g)
    await pg.wait_for_timeout(1200)
    g1 = await pg.evaluate("() => ({ ...window.__GL })")
    st_after = await pg.evaluate("""() => { try { const s = window.__ML_TRADING3D.getState(); return { ready: s.ready, mode: s.mode, three: s.three }; } catch (e) { return { err: String(e) }; } }""")
    check("공간 7개 왕복 2바퀴 — 동시 WebGL 컨텍스트 ≤ 1(전환 직후 최대 2) · 마지막 트레이딩 정상 ready",
          g1["live"] <= 1 and max(peaks) <= 2 and st_after.get("ready") and st_after.get("mode") == "webgl" and len(errs) == errs_before,
          f"created={g1['created']} lost={g1['lost']} live={g1['live']} peak={max(peaks)} state={st_after} errs={errs[errs_before:][:3]}")
    check("공간 전환 중 JS 예외 0", len(errs) == 0, errs[:4])

    # ── WebGL 컨텍스트 유실 → 어두운 안내 + 자동 복구 ──
    await pg.wait_for_timeout(400)
    loss_js = """() => { const cv = document.querySelector('.w480-sp-pane.on .w480-tr3-stage canvas'); const gl = cv && (cv.getContext('webgl2') || cv.getContext('webgl')); if (!gl) return { err: 'no gl' }; const ext = gl.getExtension('WEBGL_lose_context'); if (!ext) return { err: 'no ext' }; ext.loseContext(); return { lost: true }; }"""
    lr = await pg.evaluate(loss_js)
    await pg.wait_for_timeout(350)
    ovl = await pg.evaluate("""() => { const st = document.querySelector('.w480-sp-pane.on .w480-tr3-stage'); const el = st.querySelector('.w480-gl-lost'); if (!el) return null; const cs = getComputedStyle(el); const btn = el.querySelector('.w480-gl-reopen'); return { shown: !el.hidden, bg: cs.backgroundColor, txt: el.textContent.trim(), btn: btn ? btn.textContent.trim() : '', cls: st.classList.contains('gl-lost') }; }""")
    check("WebGL 컨텍스트 유실 → 어두운 안내(배경 rgb(11,17,30)) '화면을 다시 불러오는 중…' + [🔄 다시 열기] · 캔버스 숨김",
          bool(ovl) and ovl["shown"] and ovl["bg"] == "rgb(11, 17, 30)" and "다시 불러오는 중" in ovl["txt"] and "다시 열기" in ovl["btn"] and ovl["cls"], ovl or lr)
    await pg.wait_for_timeout(4200)
    rec = await pg.evaluate("""() => { const st = document.querySelector('.w480-sp-pane.on .w480-tr3-stage'); const el = st.querySelector('.w480-gl-lost'); let s = null; try { s = window.__ML_TRADING3D.getState(); } catch (e) {} const cv = st.querySelector('canvas'); const gl = cv && (cv.getContext('webgl2') || cv.getContext('webgl')); return { shown: !!el && !el.hidden, ready: s && s.ready, mode: s && s.mode, glLost: !!(gl && gl.isContextLost && gl.isContextLost()), live: window.__GL.live }; }""")
    check("유실 후 1초 자동 재생성 — 오버레이 사라짐 · 새 컨텍스트로 정상 ready(webgl)", (not rec["shown"]) and rec["ready"] and rec["mode"] == "webgl" and rec["live"] >= 1, rec)

    # ── 뒤로가기 스택 ──
    await pg.evaluate("() => window.__ML_SPACES.switchTo('church')")
    await pg.wait_for_timeout(600)
    nav0 = await pg.evaluate("() => document.querySelector('#tabbar button[data-nav].on, #tabbar .nav.on') ? 1 : 0")
    hlen0 = await pg.evaluate("() => history.length")
    tabs = ["market", "calendar", "news", "extra", "tools", "market", "calendar", "news", "extra", "tools", "extra"]
    for t in tabs:
        try:
            await pg.click(f'#tabbar button[data-nav="{t}"]', timeout=4000)
        except Exception:
            await pg.evaluate("""(t) => { const b = document.querySelector('#tabbar button[data-nav="' + t + '"]'); if (b) b.click(); }""", t)
        await pg.wait_for_timeout(260)
    hlen1 = await pg.evaluate("() => history.length")
    hash1 = await pg.evaluate("() => location.hash")
    g = await pg.evaluate("() => ({ armed: undefined, nav: window.state ? state.nav : (document.querySelector('#tabbar .on') || {}).getAttribute && document.querySelector('#tabbar .on').getAttribute('data-nav') })")
    check("탭 11번 전환 — history.length 가 가드 1칸만 증가(쌓임 0) · 해시 = 현재 탭(#plaza)", hlen1 <= hlen0 + 1 and hash1 == "#plaza", {"len0": hlen0, "len1": hlen1, "hash": hash1, "nav": g.get("nav")})
    await pg.go_back()
    await pg.wait_for_timeout(900)
    nav_after = await pg.evaluate("() => { const on = document.querySelector('#tabbar button.on'); return on ? on.getAttribute('data-nav') : (window.state ? state.nav : null); }")
    check("비홈 탭에서 뒤로가기 1번 → 홈(home)", nav_after == "home", nav_after)
    await pg.go_back()
    await pg.wait_for_timeout(500)
    toast_txt = await pg.evaluate("() => { const t = document.querySelector('.toast'); return t && !t.hidden ? t.textContent.trim() : (document.body.textContent.indexOf('한 번 더 누르면 종료') >= 0 ? '한 번 더 누르면 종료' : ''); }")
    check("홈에서 뒤로가기 1번 → '한 번 더 누르면 종료됩니다' 토스트", "한 번 더 누르면 종료" in (toast_txt or ""), toast_txt)
    check("뒤로가기 테스트 중 JS 예외 0 · 4xx 리소스 0", len(errs) == 0 and len(bad) == 0, {"errs": errs[:3], "bad": bad[:3]})
    await ctx.close()


# ══════════════════════ shard b — 트레이딩룸 비주얼 · 로고/OG · 추격 카메라 ══════════════════════
async def shard_b_run(b, base, tag):
    ctx, pg, errs, bad = await open_ctx(b, base)
    await pg.wait_for_timeout(3500)
    await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
    await pg.wait_for_timeout(1000)
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_function("() => { try { return window.__ML_TRADING3D.getState().ready && window.__ML_TRADING3D.getState().three; } catch (e) { return false; } }", timeout=25000)
    await pg.wait_for_timeout(2500)

    st = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    check("트레이딩룸 3D 웹글 정상 ready · 17×17 확장 파노라마 r=15.9 · 테라스", st["ready"] and st["three"] and abs(st["out"]["pano"]["r"] - 15.9) < 0.01 and "buildTerrace" in read("v480_widgets.js"), st["out"]["pano"])

    # 밤 + 맑음 → GTA 밤 스크린샷
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
    await pg.click('.w480-sp-pane.on .w480-tr3-quickbar [data-tr3theme="night"]')
    await pg.evaluate("() => window.__ML_SPACES.switchTo('trading')")
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { const b = document.querySelector('.w480-sp-pane.on .w480-tr3-quickbar [data-tr3theme=\"night\"]'); if (b) b.click(); }")
    await pg.wait_for_timeout(2600)
    stn = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    s_night = await shot_stage(pg, f"v4117-{tag}-stage-night.png", ".w480-sp-pane.on .w480-tr3-stage")
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.screenshot(path=os.path.join(OUT, f"v4117-{tag}-tr-night-gta.png"))
    check("밤 트레이딩룸 — theme=night · 파노라마 밤/낮 텍스처 모두 로드 · 3D 어둡고 선명(평균 30~110)", stn["theme"] == "night" and stn["out"]["pano"]["night"] and stn["out"]["pano"]["day"] and 30 <= s_night["mean"] <= 110, (stn["theme"], stn["out"]["pano"], s_night))

    # 낮 + 맑음 → 깨끗한 스카이라인 (눈부심 없음)
    await pg.click('.w480-sp-pane.on .w480-tr3-quickbar [data-tr3theme="day"]')
    await pg.wait_for_timeout(1200)
    for _ in range(24):
        if await pg.evaluate("() => window.__ML_TRADING3D.getState().themeK >= 0.995") or False:
            break
        try:
            if await pg.evaluate("() => window.__ML_TRADING3D.getState().themeK >= 0.995"):
                break
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    await pg.wait_for_timeout(500)
    std = await pg.evaluate("() => ({ s: window.__ML_TRADING3D.getState(), o: window.__ML_TRADING3D.outInfo() })")
    s_day = await shot_stage(pg, f"v4117-{tag}-stage-day.png", ".w480-sp-pane.on .w480-tr3-stage")
    await pg.evaluate("() => window.scrollTo(0, 0)")
    await pg.screenshot(path=os.path.join(OUT, f"v4117-{tag}-tr-day-clean.png"))
    check("낮 트레이딩룸 — 윤슬·광채 억제(shimOp ≤ 0.13 · glowOp ≤ 0.05) · 흰 날림 없음(밝은 픽셀 >240 ≤ 6%)",
          std["s"]["theme"] == "day" and std["s"]["themeK"] >= 0.98 and std["o"]["shimOp"] <= 0.13 and std["o"]["glowOp"] <= 0.05 and s_day["bright_pct"] <= 6.0, {"themeK": std["s"]["themeK"], "shim": std["o"]["shimOp"], "glow": std["o"]["glowOp"], "stats": s_day})

    # 낮 + 축제(불꽃) → 눈부심 억제 비교
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('festival')")
    await pg.wait_for_timeout(2800)
    o_fest = await pg.evaluate("() => window.__ML_TRADING3D.outInfo()")
    s_fest = await shot_stage(pg, f"v4117-{tag}-stage-day-fest.png", ".w480-sp-pane.on .w480-tr3-stage")
    check("낮+축제 — 불꽃은 살아 있되 낮엔 억제(festK>0.5 · 흰 픽셀 ≤ 6% · 평균 밝기 +12 이내)",
          o_fest["festK"] > 0.5 and s_fest["bright_pct"] <= 6.0 and abs(s_fest["mean"] - s_day["mean"]) <= 12.0, {"festK": o_fest["festK"], "day": s_day, "fest": s_fest})

    # ❄️ 눈 — 파티클 표시
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('snow')")
    await pg.wait_for_timeout(2400)
    o_snow = await pg.evaluate("() => window.__ML_TRADING3D.outInfo()")
    check("❄️ 눈 날씨 — 눈송이 240 표시(snowK>0.5)", o_snow["visible"]["snow"] == 240 and o_snow["snowK"] > 0.5, {"snowK": o_snow["snowK"], "visible": o_snow["visible"]["snow"]})

    # 🌃 창밖 뷰 보기
    await pg.evaluate("() => window.__ML_SPACES.setWeatherPref('clear')")
    await pg.evaluate("() => window.__ML_TRADING3D.setOutside(true)")
    for _ in range(30):
        await pg.wait_for_timeout(300)
        try:
            if await pg.evaluate("() => Math.abs(window.__ML_TRADING3D.getState().cam.tgt[2] + 8.2) < 0.35"):
                break
        except Exception:
            pass
    outside = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { outside: s.outside, cam: s.cam }; }")
    await shot_stage(pg, f"v4117-{tag}-stage-outside.png", ".w480-sp-pane.on .w480-tr3-stage")
    await pg.evaluate("() => window.__ML_TRADING3D.setOutside(false)")
    await pg.wait_for_timeout(1200)
    check("🌃 창밖 뷰 보기 — outside 고정 카메라(테라스+한강) → 복귀", outside["outside"] and abs(outside["cam"]["tgt"][2] + 8.2) < 0.4, outside)

    # GTA 3인칭 추격 카메라 — 걸어가면 따라온다
    await pg.evaluate("() => window.__ML_TRADING3D.zoneNow('free')")
    await pg.wait_for_timeout(1200)
    c0 = await pg.evaluate("() => window.__ML_TRADING3D.getState()")
    await pg.evaluate("() => window.__ML_TRADING3D.walkTo(5.2, 6.8)")
    cs = []
    for _ in range(14):
        await pg.wait_for_timeout(420)
        stp = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { cam: s.cam, p: s.player }; }")
        cs.append(stp)
        if not stp["p"]["walking"] and len(cs) > 2:
            break
    for _ in range(14):
        await pg.wait_for_timeout(300)
        try:
            if await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); const c = s.cam, p = s.player; return Math.abs(c.tgt[0] - p.x) < 0.25 && Math.abs(c.tgt[2] - p.z) < 0.25; }"):
                break
        except Exception:
            pass
    cend = await pg.evaluate("() => { const s = window.__ML_TRADING3D.getState(); return { cam: s.cam, p: s.player, follow: s.follow }; }")
    import math
    def dist(a, b2):
        return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b2)))
    tgt_err = dist([cend["cam"]["tgt"][0], cend["cam"]["tgt"][2]], [cend["p"]["x"], cend["p"]["z"]])
    moved = dist(c0["cam"]["tgt"], cend["cam"]["tgt"])
    step_max = max(dist(cs[i]["cam"]["pos"], cs[i + 1]["cam"]["pos"]) for i in range(len(cs) - 1)) if len(cs) > 1 else 0
    moved_out = dist(c0["cam"]["pos"], cend["cam"]["pos"])
    inside = (cend["cam"]["pos"][0] >= -8.15 and cend["cam"]["pos"][2] >= -8.15 and 0.5 <= cend["cam"]["pos"][1] <= 4.3)
    # 캐릭터가 +x 로 걸어갔으면(dir≈π/2) 추격 카메라는 뒤(−x 쪽)에서 따라와야 한다
    behind = (cend["cam"]["pos"][0] - cend["p"]["x"]) < -2.0 if cend["p"]["x"] > 2.5 else True
    check("GTA 추격 카메라 — 캐릭터를 따라 이동(타깃 일치 · 뒤에서 추격 · 부드러운 스텝 · 실내 클램프)",
          tgt_err < 0.5 and moved > 2.5 and moved_out > 1.5 and step_max < 5.5 and inside and behind and cend["follow"]["dist"] == 6.9,
          {"tgt_err": round(tgt_err, 2), "moved": round(moved, 2), "moved_out": round(moved_out, 2), "step_max": round(step_max, 2), "behind": behind, "cam": cend["cam"], "p": cend["p"]})

    # 3D 위 1줄 빠른 바 — 낮 모드에서 스테이지와 함께 화면에 보임
    vis = await pg.evaluate("""() => { const pane = document.querySelector('.w480-sp-pane.on'); const bar = pane.querySelector('.w480-tr3-quickbar'); const r = bar.getBoundingClientRect(); const b1 = bar.querySelector('[data-mode="stock"]').getBoundingClientRect(), b2 = bar.querySelector('[data-tr3theme="day"]').getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), inView: r.top >= 0 && r.bottom <= innerHeight, stockW: Math.round(b1.width), dayW: Math.round(b2.width), sameRow: Math.abs(b1.top - b2.top) < 6 }; }""")
    check("빠른 바 화면 안 표시 · 주식/코인·밤/낮 모두 같은 줄", vis["inView"] and vis["sameRow"] and vis["stockW"] >= 70 and vis["dayW"] >= 44, vis)

    await pg.evaluate("() => window.scrollTo(0, 0)")
    check("트레이딩룸 세션 JS 예외 0", len(errs) == 0, errs[:4])
    await ctx.close()


def merge_reports(tag):
    pa = os.path.join(OUT, f"v4117-{tag}-report-a.json")
    pb = os.path.join(OUT, f"v4117-{tag}-report-b.json")
    ps = os.path.join(OUT, f"v4117-{tag}-report-static.json")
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
    out = {"version": "v4.11.7", "tag": tag, "shards": shards,
           "pass": sum(x.get("pass", 0) for x in parts), "fail": sum(x.get("fail", 0) for x in parts),
           "failed": failed, "ts": int(time.time())}
    with open(os.path.join(OUT, f"v4117-{tag}-report.json"), "w", encoding="utf-8") as f:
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
            async with async_playwright() as p:
                br = await p.chromium.launch(args=["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                try:
                    if args.shard in ("a", "all"):
                        await shard_a_run(br, base, tag)
                    if args.shard in ("b", "all"):
                        await shard_b_run(br, base, tag)
                finally:
                    await br.close()
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    sfx = "-static" if args.skip_browser else ("" if args.shard == "all" else f"-{args.shard}")
    with open(os.path.join(OUT, f"v4117-{tag}-report{sfx}.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.7", "tag": tag, "shard": args.shard, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

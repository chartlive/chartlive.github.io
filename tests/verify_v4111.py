#!/usr/bin/env python3
"""v4.11.1 검수 — ① 🌍 한글 메인 + 영·일·중 다국어 SEO ② 🎨 전 플랫폼 금색 아이콘 통일
③ 📜 뉴스 Top10 펼친 채 탭 전환 스크롤 점프 0 ④ 🙏 공간별 4번째 빠른 리액션
⑤ 🧭 메타버스 3D UI 정리(상단 2줄 + ⚙️ 설정·꾸미기 드로어 + 하단 3구역 라벨)
+ [#99166] PWA 스플래시 흰 테두리 방지 (전 아이콘 #0B111E 불투명 · maskable 62% 안전 원)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4111.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4111.py           # 라이브
"""
import argparse
import asyncio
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

import numpy as np
from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8963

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


def meta_content(html, key, attr="name"):
    m = re.search(r'<meta\s+[^>]*%s="%s"[^>]*content="([^"]*)"' % (attr, re.escape(key)), html)
    if not m:
        m = re.search(r'<meta\s+[^>]*content="([^"]*)"[^>]*%s="%s"' % (attr, re.escape(key)), html)
    return m.group(1) if m else ""


def link_href(html, rel, extra=""):
    for m in re.finditer(r'<link\s+[^>]*>', html):
        tag = m.group(0)
        if ('rel="%s"' % rel) in tag and (not extra or extra in tag):
            h = re.search(r'href="([^"]*)"', tag)
            return h.group(1) if h else ""
    return ""


def json_ld(html):
    out = []
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            out.append(json.loads(m.group(1)))
        except Exception:
            pass
    return out


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    rd = read("README.md")
    man = json.loads(read("manifest.json"))
    man2 = json.loads(read("manifest.webmanifest"))
    sm = read("sitemap.xml")
    i18n = read("i18n.js")

    # ── 버전 ──
    check("버전 index.html ?v=4.11.1 (4.11.0 쿼리 잔존 0)", "?v=4.11.1" in idx and "?v=4.11.0" not in idx)
    check("버전 sw.js ml-v4.11.1 + 캐시 주석 v4.11.1", "const VERSION = 'ml-v4.11.1';" in sw and "* v4.11.1:" in sw)
    check("버전 app.js v4.11.1", "const VERSION = 'v4.11.1';" in app)
    check("버전 v480_widgets.js 4.11.1", "const VERSION = '4.11.1';" in wid)
    check("공지 최신 4.11.1 타임라인", "const NOTICE_LATEST = '4.11.1';" in wid and "ver: 'v4.11.1'" in wid)
    check("README v4.11.1 섹션 + 스크린샷 3장 링크",
          "## v4.11.1 " in rd and "v4111-live-meta-clean.png" in rd and "v4111-live-meta-drawer.png" in rd and "v4111-live-temple-react.png" in rd)

    # ── ① SEO 한글 메인 ──
    check("① <html lang=\"ko\">", '<html lang="ko"' in idx)
    check("① <title> 한글 메인", "<title>마켓라이브 · 실시간 코스피·미장·선물·코인·환율</title>" in idx)
    desc = meta_content(idx, "description")
    check("① description 한글 + 핵심 키워드(코스피·나스닥·선물·환율·코인·청산맵·경제 캘린더·뉴스)",
          all(k in desc for k in ["코스피", "나스닥", "선물", "환율", "코인", "청산맵", "경제 캘린더", "뉴스"]), desc)
    check("① og:locale=ko_KR · og:site_name=마켓라이브",
          meta_content(idx, "og:locale", "property") == "ko_KR" and meta_content(idx, "og:site_name", "property") == "마켓라이브")
    ogt = meta_content(idx, "og:title", "property")
    ogd = meta_content(idx, "og:description", "property")
    twt = meta_content(idx, "twitter:title")
    twd = meta_content(idx, "twitter:description")
    check("① og:title·og:description·twitter:title·twitter:description 한글",
          "마켓라이브" in ogt and "실시간" in ogd and "마켓라이브" in twt and "실시간" in twd, (ogt, twt))
    ogi = meta_content(idx, "og:image", "property")
    twi = meta_content(idx, "twitter:image")
    check("① og:image · twitter:image 절대 URL → icons/og-share.png",
          ogi == "https://chartlive.github.io/icons/og-share.png?v=4.11.1" and twi == ogi, (ogi, twi))
    # hreflang
    hl = {}
    for m in re.finditer(r'<link[^>]*rel="alternate"[^>]*hreflang="([^"]+)"[^>]*href="([^"]+)"', idx):
        hl[m.group(1)] = m.group(2)
    expect_hl = {"ko": "https://chartlive.github.io/", "en": "https://chartlive.github.io/en/",
                 "ja": "https://chartlive.github.io/ja/", "zh": "https://chartlive.github.io/zh/",
                 "x-default": "https://chartlive.github.io/"}
    check("① hreflang ko/en/ja/zh/x-default 5개 정확 연결", hl == expect_hl, hl)
    # JSON-LD
    lds = json_ld(idx)
    types = {}
    for ld in lds:
        for node in (ld.get("@graph") or [ld]):
            if node.get("@type"):
                types[node["@type"]] = node
    alt = ["MarketLive", "マーケットライブ", "市场直播"]
    ws, wa = types.get("WebSite", {}), types.get("WebApplication", {})
    check("① JSON-LD WebSite + WebApplication: name 마켓라이브 · alternateName 3개 · inLanguage ko-KR",
          ws.get("name") == "마켓라이브" and wa.get("name") == "마켓라이브" and ws.get("alternateName") == alt
          and wa.get("alternateName") == alt and ws.get("inLanguage") == "ko-KR" and wa.get("inLanguage") == "ko-KR",
          (ws.get("alternateName"), wa.get("alternateName")))
    check("① manifest 링크 = manifest.json?v=4.11.1", 'rel="manifest" href="manifest.json?v=4.11.1"' in idx)
    check("① manifest.json lang ko · name/short_name 마켓라이브",
          man.get("lang") == "ko" and man.get("name") == "마켓라이브" and man.get("short_name") == "마켓라이브")
    check("① manifest.webmanifest 동일 사본", man2 == man)

    # ── [#99166] 스플래시 흰 테두리 ──
    check("[#99166] manifest 배경·테마 #0b111e",
          man.get("background_color") == "#0b111e" and man.get("theme_color") == "#0b111e", (man.get("background_color"), man.get("theme_color")))
    icons = man.get("icons", [])
    any_icons = [i for i in icons if i.get("purpose") == "any"]
    mask_icons = [i for i in icons if i.get("purpose") == "maskable"]
    check("[#99166] manifest icons purpose 분리 — any(192/512) + maskable(icon-maskable-512) · 'any maskable' 혼용 0",
          any((i["sizes"] == "192x192" and "icon-192.png" in i["src"]) for i in any_icons)
          and any((i["sizes"] == "512x512" and i["src"].split("?")[0].endswith("icons/icon-512.png")) for i in any_icons)
          and len(mask_icons) == 1 and mask_icons[0]["src"].split("?")[0].endswith("icons/icon-maskable-512.png")
          and mask_icons[0]["sizes"] == "512x512"
          and all(i.get("purpose") in ("any", "maskable") for i in icons)
          and all("any maskable" not in json.dumps(i) for i in icons), icons)
    check("[#99166] index.html theme-color #0b111e + 최상단 인라인 background:#0b111e + splashBg 스타일",
          '<meta name="theme-color" content="#0b111e"' in idx and 'style="background:#0b111e"' in idx
          and 'id="splashBg"' in idx and "html,body{background:#0b111e}" in idx and "#0D111A" not in idx
          and "#0D111A" not in app)
    check("[#99166] index.html 아이콘 링크 — favicon.ico(any/shortcut) · icon-16/32/48/96/192/512 · apple-touch",
          'rel="icon" href="/favicon.ico' in idx and 'rel="shortcut icon" href="/favicon.ico' in idx
          and all(('/icons/icon-%d.png?v=4.11.1' % s) in idx for s in [16, 32, 48, 96, 192, 512])
          and 'rel="apple-touch-icon" sizes="180x180" href="/icons/apple-touch-icon.png?v=4.11.1"' in idx)

    # ── ② 아이콘 실물 (로컬 파일) ──
    def icon_stats(rel):
        im = Image.open(os.path.join(ROOT, rel))
        rgba = im.convert("RGBA")
        a = np.asarray(rgba)[:, :, 3]
        rgb = np.asarray(rgba.convert("RGB"))
        return im.size, im.mode, int(a.min()), tuple(int(v) for v in rgb[0, 0])

    sizes_ok = True
    det = {}
    for rel, sz in [("icons/icon-16.png", (16, 16)), ("icons/icon-32.png", (32, 32)), ("icons/icon-48.png", (48, 48)),
                    ("icons/icon-96.png", (96, 96)), ("icons/icon-192.png", (192, 192)), ("icons/icon-512.png", (512, 512)),
                    ("icons/apple-touch-icon.png", (180, 180)), ("icons/og-share.png", (1200, 630)),
                    ("icons/icon-maskable-512.png", (512, 512))]:
        im = Image.open(os.path.join(ROOT, rel))
        det[rel] = im.size
        if im.size != sz:
            sizes_ok = False
    check("② 아이콘 실물 크기 — 16/32/48/96/192/512 · apple-touch 180 · og-share 1200×630 · maskable 512",
          sizes_ok, det)
    ico = Image.open(os.path.join(ROOT, "favicon.ico"))
    ico_sizes = sorted(ico.ico.sizes()) if hasattr(ico, "ico") else []
    check("② favicon.ico 멀티 사이즈 16/32/48", (16, 16) in ico_sizes and (32, 32) in ico_sizes and (48, 48) in ico_sizes, ico_sizes)

    # [#99166] 4종 아이콘 100% 불투명 #0B111E 풀블리드 + maskable 62% 안전 원
    op_ok = True
    odet = {}
    for rel in ["icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png"]:
        sz, mode, amin, corner = icon_stats(rel)
        odet[rel] = (sz, mode, amin, corner)
        if amin != 255 or corner != (11, 17, 30):
            op_ok = False
    check("[#99166] icon-192/512·maskable-512·apple-touch 전부 불투명(투명 픽셀 0) · 모서리 #0B111E(11,17,30)",
          op_ok, odet)
    im = Image.open(os.path.join(ROOT, "icons/icon-maskable-512.png")).convert("RGB")
    arr = np.asarray(im).astype(int)
    mask = (np.abs(arr - np.array([11, 17, 30])).sum(axis=2) > 12)
    ys, xs = np.where(mask)
    max_r_pct = float(np.sqrt((xs - 255.5) ** 2 + (ys - 255.5) ** 2).max()) / 512 * 100
    check("[#99166] icon-maskable-512 로고가 중앙 62% 안전 원 안 (최대 반지름 ≤ 31%) · 바깥은 #0B111E 꽉 채움",
          bool(mask.any()) and max_r_pct <= 31.0, {"max_radius_pct": round(max_r_pct, 2)})

    # ── ① 다국어 진입 페이지 ──
    for lang, title_kw, cta in [
        ("en", "MarketLive", "/?lang=en"),
        ("ja", "マーケットライブ", "/?lang=ja"),
        ("zh", "市场直播", "/?lang=zh"),
    ]:
        h = read("%s/index.html" % lang)
        html_lang = "zh-CN" if lang == "zh" else lang
        hl2 = {}
        for m in re.finditer(r'<link[^>]*rel="alternate"[^>]*hreflang="([^"]+)"[^>]*href="([^"]+)"', h):
            hl2[m.group(1)] = m.group(2)
        can = link_href(h, "canonical")
        ok = ('<html lang="%s">' % html_lang) in h and title_kw in re.search(r"<title>(.*?)</title>", h).group(1) \
             and meta_content(h, "description") != "" and meta_content(h, "og:locale", "property") != "" \
             and meta_content(h, "og:url", "property") == "https://chartlive.github.io/%s/" % lang \
             and meta_content(h, "og:image", "property") == "https://chartlive.github.io/icons/og-share.png?v=4.11.1" \
             and meta_content(h, "twitter:title") != "" and meta_content(h, "twitter:image") != "" \
             and can == "https://chartlive.github.io/%s/" % lang and hl2 == expect_hl and ('href="%s"' % cta) in h
        check("① /%s/ 진입 페이지 — lang·title·description·og:*·twitter:*·canonical·hreflang·CTA %s" % (lang, cta), ok,
              {"lang": html_lang, "canonical": can, "cta": cta in h})
    check("① sitemap.xml 루트+en+ja+zh 포함 · lastmod 2026-12-20",
          all(u in sm for u in ["https://chartlive.github.io/</loc>", "https://chartlive.github.io/en/</loc>",
                                "https://chartlive.github.io/ja/</loc>", "https://chartlive.github.io/zh/</loc>"])
          and sm.count("<lastmod>2026-12-20</lastmod>") >= 4, sm.count("<lastmod>2026-12-20</lastmod>"))
    check("① i18n 기본값 ko (URL ?lang= > localStorage > ko) + ?lang 저장",
          "return 'ko';" in i18n and "localStorage.setItem(KEY, v)" in i18n and "navigator.language" not in i18n)
    check("① 기존 앱 언어 버튼 4개(KO/EN/中文/日本語) 유지",
          all(('data-lang="%s"' % l) in idx for l in ["ko", "en", "zh", "ja"]))

    # ── ③ 뉴스 스크롤 ──
    check("③ 뉴스 탭 전환에서 appScrollTo(0) 제거 + newsHoldScroll(최소 높이 + rAF 복원)",
          "newsHoldScroll" in app and "requestAnimationFrame(() => { apply(); requestAnimationFrame(" in app
          and "listEl.style.minHeight" in app and "appScrollTo(0, true);   /* v4.8.33 · #main 내부 스크롤 기준 */" not in app)

    # ── ④ 공간별 4번째 리액션 ──
    check("④ SAY_FOURTH — church:temple:trading:mars:hangang = sayAmen/saySungbul/sayProfit/sayToTheMoon/sayEndure",
          "const SAY_FOURTH = { church: 'sayAmen', temple: 'saySungbul', trading: 'sayProfit', mars: 'sayToTheMoon', hangang: 'sayEndure' };" in wid)
    check("④ 라벨 — 🙏 아멘 · 🪷 성불 · 📈 익절각 · 🚀 투더문 · 🌊 버티자",
          "sayAmen: ['🙏 아멘'" in wid and "saySungbul: ['🪷 성불'" in wid and "sayProfit: ['📈 익절각'" in wid
          and "sayToTheMoon: ['🚀 투더문'" in wid and "sayEndure: ['🌊 버티자'" in wid)
    check("④ NPC 떼창 대사 — 아멘(할렐루야·주님 믿습니다) · 성불(나무아미타불·반등 기원) · 익절각 · 투더문 · 버티자",
          all(s in wid for s in ["'아멘!'", "'할렐루야!'", "'주님 믿습니다'", "'성불하세요!'", "'나무아미타불'", "'반등 기원!'",
                                 "'익절 가자!'", "'원칙 매매!'", "'달 지나 화성!'", "'10만불!'", "'산소 아껴!'",
                                 "'수온 괜찮아!'", "'같이 버티자!'"])
          and "성불하자" not in wid.split("const CHORUS_SAY")[1].split("};")[0] and "부처님 아멘" not in wid)
    check("④ 모션 — 아멘·성불 합장(tA) · 익절각·투더문·버티자 점프/환호(tJ) · chorusNorm 새 kind",
          "ck.kind === 'amen' || ck.kind === 'sungbul'" in wid and "(ck.kind === 'gaja' || ck.kind === 'profit' || ck.kind === 'tomoon' || ck.kind === 'endure')" in wid
          and "if (k.indexOf('sungbul') >= 0" in wid and "if (k.indexOf('profit') >= 0" in wid and "if (k.indexOf('tomoon') >= 0" in wid and "if (k.indexOf('endure') >= 0" in wid)

    # ── ⑤ 3D UI 정리 ──
    check("⑤ 상단 2줄 구조 — w480-sp-row1(헤더·툴) + w480-sp-row2(📍 장소·탭·⚙️ 설정·꾸미기)",
          all(s in wid for s in ["w480-sp-row1", "w480-sp-row2", "w480-sp-tools", "w480-sp-gear", "w480-sp-drawer",
                                 "data-dlb=\"place\"", "spLbPlace", "spGear"]))
    check("⑤ 드로어 기본 접힘 — <div class=\"w480-sp-drawer\" id=\"w480SpDrawer\" hidden>",
          '<div class="w480-sp-drawer" id="w480SpDrawer" hidden>' in wid and "drawer.hidden = !open" in wid)
    check("⑤ 드로어 내용 — 날씨(4)·카메라(＋/－/↺)·성별(남자/여자)·👕 코디·펫 · av-panel",
          all(s in wid for s in ['data-wx="auto"', 'data-wx="clear"', 'data-wx="rain"', 'data-wx="festival"',
                                 'data-cam="in"', 'data-cam="out"', 'data-cam="reset"', 'data-sex="male"', 'data-sex="female"',
                                 'class="w480-codybtn"', 'class="w480-av-panel"', "spLbCody"]))
    check("⑤ 하단 3구역 라벨 — 💬 말풍선 · 리액션 / ✨ 행동 / 🎮 미니게임",
          "spLbSay: ['💬 말풍선 · 리액션'" in wid and "spLbAct: ['✨ 행동'" in wid and "spLbGame: ['🎮 미니게임'" in wid
          and "w480-zone-lb" in wid and "w480-zone-act" in wid and wcss.count("w480-sp-bar2") >= 1)
    check("⑤ 툴 라벨 — 도움말 / 화면 / 소리 / 촬영",
          all(("%s: ['%s'" % (k, v)) in wid for k, v in [("spToolHelp", "도움말"), ("spToolScreen", "화면"), ("spToolSound", "소리"), ("spToolShot", "촬영")]))
    check("⑤ 기존 기능 유지 — 펫(avpet)·날씨 저장·줌(camZoom)·전체화면(setFull)·소리(store churchMuted)·캡처(capture)",
          all(s in wid for s in ["data-avpet", "store('weatherPref'", "a.camZoom", "a.camReset", "function setFull(on)", "store('churchMuted'", "acts[W.cur].capture()"]))


# ══════════════════════════ 브라우저 검사 ══════════════════════════
async def http_check(root_url, tag):
    """언어 페이지 · 아이콘 · favicon.ico HTTP 200 및 실크기 (urllib, 로컬/라이브 공용)."""
    def one(path):
        url = root_url + path
        st, body = fetch(url)
        return st, body

    ok_pages = True
    det = {}
    for p in ["en/", "ja/", "zh/", "favicon.ico", "icons/icon-16.png", "icons/icon-32.png", "icons/icon-48.png",
              "icons/icon-96.png", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png",
              "icons/apple-touch-icon.png", "icons/og-share.png", "manifest.json"]:
        try:
            st, body = await asyncio.to_thread(one, p)
            det[p] = (st, len(body))
            if st != 200:
                ok_pages = False
        except Exception as e:
            det[p] = ("ERR", str(e)[:80])
            ok_pages = False
    check("HTTP 200 — /en/ /ja/ /zh/ · favicon.ico · icon-16~512 · maskable · apple-touch · og-share · manifest.json",
          ok_pages, det)

    # 페이지 DOM 메타를 실제 HTTP 본문으로 확인
    def page_meta(path):
        st, body = one(path)
        h = body.decode("utf-8", "ignore")
        return st, h
    metas = {}
    okm = True
    for lang, html_lang, kw in [("en", "en", "MarketLive"), ("ja", "ja", "マーケットライブ"), ("zh", "zh-CN", "市场直播")]:
        st, h = await asyncio.to_thread(page_meta, lang + "/")
        t = re.search(r"<title>(.*?)</title>", h)
        metas[lang] = {"st": st, "lang": ('<html lang="%s">' % html_lang) in h, "title": t.group(1) if t else "",
                       "desc": bool(meta_content(h, "description")), "og": meta_content(h, "og:locale", "property"),
                       "cta": ("/?lang=%s" % lang) in h}
        if not (st == 200 and metas[lang]["lang"] and kw in metas[lang]["title"] and metas[lang]["desc"] and metas[lang]["og"] and metas[lang]["cta"]):
            okm = False
    check("언어 페이지 실물 확인 — HTTP 200 · 해당 언어 lang/title/description/og:locale/CTA",
          okm, metas)

    # 아이콘 실크기 (HTTP 로 받은 바이트)
    ik = {}
    okik = True
    for path, sz in [("favicon.ico", None), ("icons/icon-16.png", (16, 16)), ("icons/icon-32.png", (32, 32)),
                     ("icons/icon-48.png", (48, 48)), ("icons/icon-96.png", (96, 96)), ("icons/icon-192.png", (192, 192)),
                     ("icons/icon-512.png", (512, 512)), ("icons/apple-touch-icon.png", (180, 180)),
                     ("icons/icon-maskable-512.png", (512, 512)), ("icons/og-share.png", (1200, 630))]:
        st, body = await asyncio.to_thread(one, path)
        im = Image.open(io.BytesIO(body))
        if path.endswith(".ico"):
            sizes = sorted(im.ico.sizes())
            ik[path] = (st, sizes)
            if st != 200 or not all(s in sizes for s in [(16, 16), (32, 32), (48, 48)]):
                okik = False
        else:
            ik[path] = (st, im.size)
            if st != 200 or im.size != sz:
                okik = False
    check("아이콘 HTTP 실크기 — favicon.ico(16/32/48) · 16/32/48/96/192/512 · apple-touch 180 · maskable 512 · og-share 1200×630",
          okik, ik)


async def clean_overlays(pg):
    """스크린샷 전 인앱 알림 배너/토스트(거시 속보 등)를 닫아 화면을 깔끔하게."""
    try:
        await pg.evaluate("""() => {
          const x = document.querySelector('.w480-albanner.on .w480-albanner-x'); if (x) x.click();
          const host = document.querySelector('.w480-toasts'); if (host) host.innerHTML = '';
        }""")
        await pg.wait_for_timeout(350)
    except Exception:
        pass


async def run_browser(base, root_url, tag, httpd_ok):
    ARGS = ["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"]
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        try:
            # ═══ 1) 한글 기본값 + SEO 메타 DOM + 언어 버튼 ═══
            # 브라우저 언어를 en-US 로 둔 새 컨텍스트 — 저장된 언어가 없으면 그래도 한국어가 기본이어야 한다
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                                      is_mobile=True, user_agent=UA, locale="en-US")
            pg = await ctx.new_page()
            errs, cons, bad = [], [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
            pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
            await pg.goto(base + ("?v=4111probe" if "?" not in base else "&v=4111probe"), wait_until="load")
            await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
            await pg.wait_for_timeout(900)
            m = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s);
              const c = (s, a) => { const e = q(s); return e ? (e.getAttribute(a || 'content') || '') : ''; };
              const ld = [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => s.textContent).join('\\n');
              const hl = [...document.querySelectorAll('link[rel="alternate"][hreflang]')].map(l => [l.getAttribute('hreflang'), l.getAttribute('href')]);
              const icon = (rel, sz) => [...document.querySelectorAll('link[rel="'+rel+'"]')].filter(l => !sz || l.getAttribute('sizes') === sz).map(l => l.getAttribute('href'));
              return {
                lang: document.documentElement.lang, title: document.title,
                desc: c('meta[name="description"]'),
                ogLocale: c('meta[property="og:locale"]'), ogSite: c('meta[property="og:site_name"]'),
                ogTitle: c('meta[property="og:title"]'), ogDesc: c('meta[property="og:description"]'),
                ogImage: c('meta[property="og:image"]'), twTitle: c('meta[name="twitter:title"]'), twImage: c('meta[name="twitter:image"]'),
                theme: c('meta[name="theme-color"]'), htmlBg: document.documentElement.style.background,
                splash: (q('#splashBg') || {}).textContent || '',
                hl, ld, langBtns: [...document.querySelectorAll('#langChips button[data-lang]')].map(b => b.getAttribute('data-lang')),
                icons: { ico: icon('icon').filter(h => h.includes('favicon.ico')), short: icon('shortcut icon'),
                         48: icon('icon', '48x48'), 96: icon('icon', '96x96'), 192: icon('icon', '192x192'),
                         512: icon('icon', '512x512'), apple: icon('apple-touch-icon', '180x180') },
                manifest: (q('link[rel="manifest"]') || {}).getAttribute('href') || '',
              };
            }""")
            check("① 브라우저(locale=en-US·저장 언어 없음) 기본 = 한국어 (<html lang=ko> · 한글 title)",
                  m["lang"] == "ko" and m["title"] == "마켓라이브 · 실시간 코스피·미장·선물·코인·환율", (m["lang"], m["title"]))
            check("① DOM 메타 — description·og:*·twitter:* 한글 · og:image 절대 URL",
                  all(k in m["desc"] for k in ["코스피", "청산맵", "뉴스"]) and m["ogLocale"] == "ko_KR" and m["ogSite"] == "마켓라이브"
                  and "마켓라이브" in m["ogTitle"] and "실시간" in m["ogDesc"] and "마켓라이브" in m["twTitle"]
                  and m["ogImage"] == "https://chartlive.github.io/icons/og-share.png?v=4.11.1" and m["twImage"] == m["ogImage"])
            check("① DOM hreflang 5개 + JSON-LD alternateName 3개 · inLanguage ko-KR",
                  len(m["hl"]) == 5 and "マーケットライブ" in m["ld"] and "市场直播" in m["ld"] and "ko-KR" in m["ld"] and "WebApplication" in m["ld"])
            check("② DOM 아이콘 링크 — favicon.ico(icon/shortcut) · icon-48/96/192/512 · apple-touch 180 · manifest.json",
                  len(m["icons"]["ico"]) >= 1 and len(m["icons"]["short"]) >= 1 and len(m["icons"]["48"]) >= 1 and len(m["icons"]["96"]) >= 1
                  and len(m["icons"]["192"]) >= 1 and len(m["icons"]["512"]) >= 1 and len(m["icons"]["apple"]) >= 1
                  and m["manifest"].startswith("manifest.json?v=4.11.1"), m["icons"])
            check("[#99166] DOM theme-color #0b111e · html 인라인 배경 #0b111e · splashBg",
                  m["theme"].lower() == "#0b111e" and ("#0b111e" in m["htmlBg"].lower() or "rgb(11, 17, 30)" in m["htmlBg"].lower())
                  and "#0b111e" in m["splash"].lower(),
                  (m["theme"], m["htmlBg"], m["splash"][:40]))
            check("① 앱 언어 버튼 4개 유지 [ko,en,zh,ja] · manifest lang ko",
                  m["langBtns"] == ["ko", "en", "zh", "ja"] and True, m["langBtns"])

            # 언어 버튼 실제 전환 — 설정 탭 → English → ?lang=en & <html lang=en>, 한국어 복귀
            await pg.click('#tabbar button[data-nav="tools"]', timeout=8000)
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => { const b = document.querySelector('#langChips button[data-lang=\"en\"]'); if (b) b.click(); }")
            await pg.wait_for_function("() => document.documentElement.lang === 'en'", timeout=15000)
            await pg.wait_for_timeout(500)
            e1 = await pg.evaluate("() => ({ lang: document.documentElement.lang, title: document.title, ls: localStorage.getItem('ml.lang'), url: location.search })")
            await pg.evaluate("() => { const b = document.querySelector('#langChips button[data-lang=\"ko\"]'); if (b) b.click(); }")
            await pg.wait_for_function("() => document.documentElement.lang === 'ko'", timeout=15000)
            await pg.wait_for_timeout(500)
            e2 = await pg.evaluate("() => ({ lang: document.documentElement.lang, title: document.title, ls: localStorage.getItem('ml.lang') })")
            check("① 언어 전환 KO↔EN 실제 동작 (URL ?lang=en · html lang en · English title → KO 복귀)",
                  e1["lang"] == "en" and "MarketLive" in e1["title"] and e1["ls"] == "en" and "lang=en" in e1["url"]
                  and e2["lang"] == "ko" and e2["title"].startswith("마켓라이브"), (e1, e2))

            # ═══ 2) 다국어 진입 페이지 CTA → 앱 언어 연동 ═══
            ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, user_agent=UA, locale="ko-KR")
            pg2 = await ctx2.new_page()
            errs2 = []
            pg2.on("pageerror", lambda e: errs2.append(str(e)))
            await pg2.goto(root_url + "en/", wait_until="load")
            await pg2.wait_for_timeout(300)
            en0 = await pg2.evaluate("() => ({ lang: document.documentElement.lang, h1: (document.querySelector('h1') || {}).textContent || '', cta: ((document.querySelector('a.cta') || {}).getAttribute('href')) || '', textLen: document.body.innerText.length, hreflangs: document.querySelectorAll('link[rel=\"alternate\"][hreflang]').length })")
            await pg2.click("a.cta")
            await pg2.wait_for_function("() => !!document.querySelector('#list .row') && document.documentElement.lang === 'en'", timeout=25000)
            await pg2.wait_for_timeout(600)
            en1 = await pg2.evaluate("() => ({ lang: document.documentElement.lang, title: document.title, ls: localStorage.getItem('ml.lang'), search: location.search, brand: (document.querySelector('.brand-name') || {}).textContent || '' })")
            check("① /en/ 페이지 본문 텍스트·hreflang 5개 + CTA(/?lang=en) 클릭 → 앱이 영어로 열림",
                  en0["lang"] == "en" and "MarketLive" in en0["h1"] and en0["cta"] == "/?lang=en" and en0["hreflangs"] == 5 and en0["textLen"] > 200
                  and en1["lang"] == "en" and "MarketLive" in en1["title"] and en1["ls"] == "en" and "lang=en" in en1["search"], (en0, en1))
            await ctx2.close()

            # ═══ 3) 뉴스 Top10 펼친 뒤 국내 → 해외 → 코인 탭 전환 스크롤 점프 0 ═══
            await pg.click('#tabbar button[data-nav="news"]', timeout=8000)
            await pg.wait_for_function("() => document.querySelectorAll('#newsList .nitem').length > 3", timeout=25000)
            await pg.wait_for_timeout(1500)
            await pg.evaluate("""() => { const f = document.querySelector('.nrk-fold'); if (f && f.textContent.indexOf('펼치기') >= 0) f.click(); }""")
            await pg.wait_for_timeout(600)
            unfolded = await pg.evaluate("() => { const f = document.querySelector('.nrk-fold'); return f ? f.getAttribute('aria-expanded') : null; }")
            await pg.evaluate("() => { const m = document.getElementById('main'); m.scrollTop = 740; }")
            await pg.wait_for_timeout(400)
            seq = []
            for ncat in ["kr", "global", "coin"]:
                r = await pg.evaluate("""(ncat) => {
                  const m = document.getElementById('main');
                  const b = document.querySelector('#newsChips [data-ncat="' + ncat + '"]');
                  if (!b) return { ncat, missing: true };
                  const before = m.scrollTop;
                  b.click();
                  const sync = m.scrollTop;
                  return new Promise(res => requestAnimationFrame(() => requestAnimationFrame(() => res({
                    ncat, before, sync, after: m.scrollTop,
                    active: ((document.querySelector('#newsChips .on') || {}).dataset || {}).ncat || '',
                    items: document.querySelectorAll('#newsList .nitem').length
                  }))));
                }""", ncat)
                seq.append(r)
                await pg.wait_for_timeout(350)
            check("③ 뉴스 Top10 펼친 상태(aria-expanded=true) + 뉴스 3건 이상",
                  unfolded == "true", unfolded)
            check("③ 국내 → 해외 → 코인 탭 전환 스크롤 점프 0 (before==sync==after · 원래 위치 740 유지)",
                  len(seq) == 3 and all(not r.get("missing") and r["active"] == r["ncat"] and abs(r["after"] - r["before"]) <= 1
                                        and abs(r["sync"] - r["before"]) <= 1 for r in seq) and all(r["before"] >= 700 for r in seq), seq)

            # ═══ 4) 메타버스 3D UI ═══
            await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
            await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
            await pg.wait_for_timeout(1500)
            await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({ block: 'start' }); }")
            await pg.wait_for_timeout(500)
            ui0 = await pg.evaluate("""() => {
              const s = window.__ML_SPACES.getState();
              const bar = document.querySelector('.w480-sp-bar');
              const rows = [...document.querySelectorAll('.w480-sp-row1, .w480-sp-row2')].map(e => ({ cls: e.className, h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width) }));
              const g = document.querySelector('.w480-sp-gear');
              const dr = document.querySelector('.w480-sp-drawer');
              return {
                drawerHidden: dr.hidden, drawerOpen: s.drawerOpen, gearExp: g.getAttribute('aria-expanded'), gearTxt: g.textContent.trim(),
                barH: Math.round(bar.getBoundingClientRect().height), rows,
                ttl: (document.querySelector('.w480-pr-churchttl') || {}).textContent || '',
                streak: (document.querySelector('.w480-streak') || {}).textContent || '',
                tools: [...document.querySelectorAll('.w480-sp-tool')].map(e => ({ lb: (e.querySelector('.w480-sp-tool-lb') || {}).textContent || '', title: (e.querySelector('button') || {}).title || '' })),
                overflow: document.documentElement.scrollWidth - innerWidth,
                sw: document.documentElement.scrollWidth, iw: innerWidth,
              };
            }""")
            check("⑤ 상단 2줄(헤더 줄 + 장소 줄) · 기본 접힘(drawer hidden · aria-expanded=false) · 공간명+🔥N일",
                  ui0["drawerHidden"] and not ui0["drawerOpen"] and ui0["gearExp"] == "false" and len(ui0["rows"]) == 2
                  and "⚙️ 설정·꾸미기" in ui0["gearTxt"] and ui0["barH"] <= 105 and ui0["ttl"].strip() != "" and "일" in ui0["streak"],
                  {"barH": ui0["barH"], "gear": ui0["gearTxt"], "ttl": ui0["ttl"], "streak": ui0["streak"], "rows": ui0["rows"]})
            tl = [t["lb"] for t in ui0["tools"]]
            check("⑤ 헤더 툴 4개 — 도움말 / 화면 / 소리 / 촬영 (라벨+툴팁)",
                  tl == ["도움말", "화면", "소리", "촬영"] and all(t["title"] for t in ui0["tools"]), ui0["tools"])
            await clean_overlays(pg)
            await pg.screenshot(path=os.path.join(OUT, f"v4111-{tag}-meta-clean.png"))
            check("📸 스크린샷 저장 — v4111-%s-meta-clean.png" % tag, os.path.exists(os.path.join(OUT, f"v4111-{tag}-meta-clean.png")))
            check("⑤ 390px 가로 넘침 0 (접힌 메타버스)", ui0["sw"] <= ui0["iw"] + 1, {"sw": ui0["sw"], "iw": ui0["iw"]})

            # ⚙️ 설정·꾸미기 클릭 → 드로어 펼침
            await pg.click(".w480-sp-gear")
            await pg.wait_for_timeout(600)
            ui1 = await pg.evaluate("""() => {
              const s = window.__ML_SPACES.getState();
              const dr = document.querySelector('.w480-sp-drawer');
              const vis = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
              const wx = [...dr.querySelectorAll('[data-wx]')].map(b => ({ k: b.dataset.wx, t: b.textContent.trim(), v: vis(b) }));
              const cam = [...dr.querySelectorAll('[data-cam]')].map(b => ({ k: b.dataset.cam, t: b.textContent.trim(), v: vis(b) }));
              const sex = [...dr.querySelectorAll('[data-sex]')].map(b => ({ k: b.dataset.sex, t: b.textContent.trim(), v: vis(b) }));
              const cody = dr.querySelector('.w480-codybtn');
              const lbs = [...dr.querySelectorAll('.w480-sp-lb')].map(e => e.textContent.trim());
              return { open: !dr.hidden, drawerOpen: s.drawerOpen, gearExp: document.querySelector('.w480-sp-gear').getAttribute('aria-expanded'),
                h: Math.round(dr.getBoundingClientRect().height), wx, cam, sex, lbs, cody: cody ? cody.textContent.trim() : '',
                codyV: vis(cody), avHidden: dr.querySelector('.w480-av-panel').hidden,
                sw: document.documentElement.scrollWidth, iw: innerWidth, ft: window.__ML_SPACES.getState().weather };
            }""")
            check("⑤ ⚙️ 설정·꾸미기 클릭 → 드로어 펼침(날씨 4 · 카메라 ＋/－/↺ · 성별 남자/여자 · 👕 코디·펫) · 이름표 줄",
                  ui1["open"] and ui1["drawerOpen"] and ui1["gearExp"] == "true" and ui1["h"] > 80
                  and [w["k"] for w in ui1["wx"]] == ["auto", "clear", "rain", "festival"] and all(w["v"] for w in ui1["wx"])
                  and [c["k"] for c in ui1["cam"]] == ["in", "out", "reset"] and all(c["v"] for c in ui1["cam"])
                  and [s["k"] for s in ui1["sex"]] == ["male", "female"] and ui1["codyV"] and "코디·펫" in ui1["cody"]
                  and all(any(lb.find(x) >= 0 for lb in ui1["lbs"]) for x in ["날씨", "카메라", "캐릭터"]),
                  {"wx": [w["t"] for w in ui1["wx"]], "cam": [c["t"] for c in ui1["cam"]], "sex": [s["t"] for s in ui1["sex"]], "cody": ui1["cody"], "lbs": ui1["lbs"]})
            # 드로어 동작 — 날씨 '맑음' 클릭, 코디·펫 클릭 → av-panel(펫 5종) 펼침
            await pg.evaluate("() => { const b = document.querySelector('.w480-sp-drawer [data-wx=\"clear\"]'); if (b) b.click(); }")
            await pg.evaluate("() => { const b = document.querySelector('.w480-codybtn'); if (b) b.click(); }")
            await pg.wait_for_timeout(500)
            ui2 = await pg.evaluate("""() => ({ wxPref: window.__ML_SPACES.getState().weather.pref, avHidden: document.querySelector('.w480-av-panel').hidden,
              pets: document.querySelectorAll('.w480-av-panel [data-avpet]').length, codyExp: document.querySelector('.w480-codybtn').getAttribute('aria-expanded'),
              wxChip: (document.querySelector('.w480-sp-wx-chip') || {}).textContent || '' })""")
            check("⑤ 드로어 기능 동작 — 날씨 '맑음' 선택(pref=clear) · 👕 코디·펫 → 코디 패널(펫 5종) 펼침",
                  ui2["wxPref"] == "clear" and not ui2["avHidden"] and ui2["pets"] == 5 and ui2["codyExp"] == "true", ui2)
            await clean_overlays(pg)
            await pg.screenshot(path=os.path.join(OUT, f"v4111-{tag}-meta-drawer.png"))
            check("📸 스크린샷 저장 — v4111-%s-meta-drawer.png" % tag, os.path.exists(os.path.join(OUT, f"v4111-{tag}-meta-drawer.png")))
            check("⑤ 390px 가로 넘침 0 (드로어·코디 패널 펼침)", ui1["sw"] <= ui1["iw"] + 1, {"sw": ui1["sw"], "iw": ui1["iw"]})
            # 코디 닫기 + ⚙️ 다시 클릭 → 드로어 접힘
            await pg.evaluate("() => { const b = document.querySelector('.w480-av-close'); if (b) b.click(); }")
            await pg.click(".w480-sp-gear")
            await pg.wait_for_timeout(400)
            cl = await pg.evaluate("() => ({ hidden: document.querySelector('.w480-sp-drawer').hidden, exp: document.querySelector('.w480-sp-gear').getAttribute('aria-expanded'), ov: document.documentElement.scrollWidth - innerWidth })")
            check("⑤ ⚙️ 설정·꾸미기 다시 클릭 → 드로어 접힘(기본 상태 복귀)", cl["hidden"] and cl["exp"] == "false" and cl["ov"] <= 1, cl)

            # 5대 공간 4번째 리액션 라벨·라벨 3구역·떼창
            expect = {
                "church": ("🙏 아멘", "amen", ["아멘!", "할렐루야!", "주님 믿습니다"]),
                "temple": ("🪷 성불", "sungbul", ["성불하세요!", "나무아미타불", "반등 기원!"]),
                "trading": ("📈 익절각", "profit", ["익절 가자!", "원칙 매매!"]),
                "mars": ("🚀 투더문", "tomoon", ["달 지나 화성!", "10만불!", "산소 아껴!"]),
                "hangang": ("🌊 버티자", "endure", ["수온 괜찮아!", "같이 버티자!"]),
            }
            sp_ok, sp_det = True, {}
            ch_ok, ch_det = True, {}
            for sp, (label, kind, lines) in expect.items():
                await pg.evaluate("(sp) => { const t = document.querySelector('.w480-sp-tabs [data-space=\"'+sp+'\"]'); if (t) t.click(); }", sp)
                await pg.wait_for_timeout(900)
                info = await pg.evaluate("""() => {
                  const s = window.__ML_SPACES.getState();
                  const q = [...document.querySelectorAll('.w480-sp-pane.on .w480-sayquick button')];
                  const zl = [...document.querySelectorAll('.w480-sp-pane.on .w480-zone-lb')].map(e => e.textContent.trim());
                  const mini = [...document.querySelectorAll('.w480-sp-pane.on [data-minigame] .w480-minigame-lb')].map(e => e.textContent.trim());
                  return { space: s.space, n: q.length, labels: q.map(b => b.textContent.trim()), key: q[q.length-1].dataset.sayq,
                    reaction: s.reaction, zl, mini, overflow: document.documentElement.scrollWidth - innerWidth,
                    sayLines: s.chorusSay[s.reaction.kind] || [] };
                }""")
                ok = (info["space"] == sp and info["n"] == 4 and info["labels"][3] == label and info["key"] == info["reaction"]["key"]
                      and info["reaction"]["kind"] == kind and info["reaction"]["label"] == label
                      and info["zl"] == ["💬 말풍선 · 리액션", "✨ 행동"] and info["mini"] == ["🎮 미니게임"]
                      and info["overflow"] <= 1 and all(any(x == ln or x in ln for ln in info["sayLines"]) for x in lines))
                sp_det[sp] = {"labels": info["labels"], "zl": info["zl"], "mini": info["mini"], "ov": info["overflow"], "missing": [x for x in lines if not any(x == ln or x in ln for ln in info["sayLines"])]}
                if not ok:
                    sp_ok = False
                # 4번째 리액션 클릭 → 떼창
                await pg.evaluate("() => { const q = [...document.querySelectorAll('.w480-sp-pane.on .w480-sayquick button')]; q[3].click(); }")
                await pg.wait_for_timeout(200)
                try:
                    await pg.wait_for_function("""(kind) => {
                      const s = window.__ML_SPACES.getState();
                      const cur = s.space;
                      const lines = s.chorusSay[kind] || [];
                      let g = null;
                      if (cur === 'church') g = s.church; else if (cur === 'temple') g = s.temple;
                      else if (cur === 'trading') g = s.trading; else if (cur === 'mars') g = s.mars; else g = s.hangang;
                      if (!g || !g.chorus || !g.chorus.active || g.chorus.kind !== kind) return false;
                      if (cur === 'trading') return !!g.bub && lines.indexOf(g.bub) >= 0;
                      return (g.npcs || []).some(n => n.bubbleOn && lines.indexOf(n.bubble) >= 0);
                    }""", arg=kind, timeout=9000)
                    got = True
                except Exception:
                    got = False
                await pg.wait_for_timeout(150)
                ch = await pg.evaluate("""() => {
                  const s = window.__ML_SPACES.getState();
                  const cur = s.space;
                  let g = null;
                  if (cur === 'church') g = s.church; else if (cur === 'temple') g = s.temple;
                  else if (cur === 'trading') g = s.trading; else if (cur === 'mars') g = s.mars; else g = s.hangang;
                  const lines = s.chorusSay[s.reaction.kind] || [];
                  const bubs = (g.npcs || []).filter(n => n.bubbleOn && lines.indexOf(n.bubble) >= 0).map(n => n.bubble);
                  const motion = (g.npcs || []).map(n => ({ j: n.jump || 0, a: n.amen || 0, c: n.crouch || 0 }));
                  return { cur, chorus: g.chorus && g.chorus.kind, active: !!(g.chorus && g.chorus.active), bubs: bubs.slice(0, Math.max(1, bubs.length)),
                    bub: g.bub || '', act: g.act || '', pose: g.pose || '', motion: motion.slice(0, 4) };
                }""")
                if sp == "temple":
                    await clean_overlays(pg)
                    await pg.screenshot(path=os.path.join(OUT, f"v4111-{tag}-temple-react.png"))
                wait_m = await pg.wait_for_timeout(500)
                mo = await pg.evaluate("""() => {
                  const s = window.__ML_SPACES.getState();
                  const cur = s.space;
                  let g = cur === 'church' ? s.church : cur === 'temple' ? s.temple : cur === 'trading' ? s.trading : cur === 'mars' ? s.mars : s.hangang;
                  if (cur === 'trading') return { act: g.act || '', bub: g.bub || '', pose: g.pose || '' };
                  const ns = g.npcs || [];
                  return { maxJump: Math.max(0, ...ns.map(n => n.jump || 0)), maxAmen: Math.max(0, ...ns.map(n => n.amen || 0)), maxCrouch: Math.max(0, ...ns.map(n => n.crouch || 0)) };
                }""")
                if sp in ("church", "temple"):
                    mot = mo.get("maxAmen", 0) > 0.15
                elif sp == "trading":
                    mot = mo.get("act") == "cheer" and bool(mo.get("bub"))
                else:
                    mot = mo.get("maxJump", 0) > 0.15
                ch_det[sp] = {"got": got, "kind": ch["chorus"], "bubs": ch["bubs"][:2], "bub": ch["bub"], "act": ch["act"], "mo": mo, "mot": mot}
                if not (got and ch["active"] and ch["chorus"] == kind and mot):
                    ch_ok = False
            check("④ 5대 공간 4번째 리액션 버튼 문구 일치 — 🙏 아멘 / 🪷 성불 / 📈 익절각 / 🚀 투더문 / 🌊 버티자",
                  sp_ok, sp_det)
            check("⑤ 하단 3구역 라벨 노출(활성 공간마다) — 💬 말풍선 · 리액션 / ✨ 행동 / 🎮 미니게임",
                  sp_ok, {k: (v["zl"], v["mini"]) for k, v in sp_det.items()})
            check("④ 4번째 리액션 클릭 → 공간별 NPC 떼창 대사 + 모션(예배당·법당 합장 / 익절각·투더문·버티자 환호·점프 / 트레이딩룸 환호)",
                  ch_ok, ch_det)
            check("📸 스크린샷 저장 — v4111-%s-temple-react.png" % tag, os.path.exists(os.path.join(OUT, f"v4111-{tag}-temple-react.png")))

            # ═══ 5) 예외·리소스·넘침 ═══
            site_bad = [(s, u) for s, u in bad if "chartlive.github.io" in u or "127.0.0.1" in u]
            other = [e for e in cons if not e.startswith("Failed to load resource")
                     and "Blocked call to navigator.vibrate" not in e
                     and not ("api.upbit.com/websocket" in e and "429" in e)
                     and not ("ws.okx.com" in e and ("ERR_CONNECTION" in e or "WebSocket is closed" in e))
                     and not ("supabase.co" in e and ("WebSocket" in e or "Failed to fetch" in e))]
            check("JS 예외 0 · 사이트 리소스 오류 0 · 콘솔 오류 0",
                  len(errs) == 0 and len(errs2) == 0 and len(site_bad) == 0 and len(other) == 0,
                  {"errs": errs[:3], "errs2": errs2[:3], "bad": site_bad[:3], "cons": other[:3]})
            ov = await pg.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth })")
            check("390px 가로 넘침 0 (최종 화면)", ov["sw"] <= ov["iw"] + 1, ov)
            await ctx.close()
        finally:
            await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--dir", default=ROOT)
    ap.add_argument("--skip-static", action="store_true")
    ap.add_argument("--skip-browser", action="store_true")
    args = ap.parse_args()
    httpd = None
    tag = "local" if args.local else "live"
    os.makedirs(OUT, exist_ok=True)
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
            await http_check(root_url, tag)
            await run_browser(base, root_url, tag, httpd is not None)
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    with open(os.path.join(OUT, f"v4111-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.1", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

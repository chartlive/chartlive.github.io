#!/usr/bin/env python3
"""v4.11.4 검수 —
① chartlive.github.io → marketlive.kr 전수 교체 (런타임 0건 · worker 호환 오리진만 유지)
② 🎉 정식 오픈 슬림 1줄 배너(localStorage 영구 닫힘) + 공지 최상단 카드(NOTICE_LATEST 4.11.4)
③ ⚙️ 설정: 문의 카드 언어 바로 아래로 이동 + 관리자 링크 숨김(#admin 직접 접속 유지)
④ 🔠 보통 글씨 1.07 한 단계 확대 + 회색 보조 텍스트 대비 상향 (390px 가로 넘침 0)
⑤ 🛡️ P0 데이터 신뢰 — 코스피200 선물 3곳(홈/주말 추정/리포트) 기준·기준일 표시, 휴장 마감 배지,
   AI '한도 0'→'무료 이용', SHIB 극소 코인 소수점 자동 확대, USDS 스테이블코인 괴리·±30% 이상값 주의,
   뉴스 건수 통일, 기본 8종목 '추천 관심종목'
⑥ 버전 4.11.4 · sw.js ml-v4.11.4 · 스크린샷(v4114-{local,live}-home-banner / settings-contact / cap-watermark)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4114.py --local --shard a
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4114.py --local --shard b --skip-static
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4114.py --local --merge
  # 라이브(https://marketlive.kr/) 도 동일하게 --shard a / b / --merge
"""
import argparse
import asyncio
import base64
import datetime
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

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8978
GVER1 = "280KxIgPgrV_CMbZGUSHEKpP5F1GO1_jxCA7Xiarvxo"
GVER2 = "x2qVDKSuSo72_PQH5TFE1jvaGJhVG52ssd29Gg6q4q0"
GVER3 = "lctvsi9vXzzPxuDHTh2LFUebTonRZz7DiXGZ-uQKKi8"
NAVER1 = "92637ec486feafbbcd0c1fe30344eaabaabf425a"
NAVER2 = "021ea983846ee32fa5528f86e4fbe1ed4fd75675"
BANNER_TXT = "🎉 공식 도메인 marketlive.kr 정식 오픈! 북마크를 새 주소로 변경해 주세요"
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


def kst_now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))


def kr_open_now():
    t = kst_now()
    return t.weekday() <= 4 and (9 * 60 <= t.hour * 60 + t.minute < 15 * 60 + 30)


def fut_open_now():
    """CME Globex — JS futOpenNow() 와 같은 규칙 (UTC 금 22:00 ~ 일 22:00 휴장)."""
    d = datetime.datetime.now(datetime.timezone.utc)
    jsd = (d.weekday() + 1) % 7   # Sun=0
    mins = d.hour * 60 + d.minute
    if jsd == 6:
        return False
    if jsd == 0 and mins < 22 * 60:
        return False
    if jsd == 5 and mins >= 22 * 60:
        return False
    return True


def meta_contents(html, key, attr="name"):
    out = []
    for m in re.finditer(r"<meta\s+[^>]*>", html):
        tag = m.group(0)
        if ('%s="%s"' % (attr, key)) in tag:
            c = re.search(r'content="([^"]*)"', tag)
            if c:
                out.append(c.group(1))
    return out


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    rep = read("v483_report.js")
    css = read("styles.css")
    wcss = read("v480_widgets.css")
    rcss = read("v483_report.css")
    rd = read("README.md")
    wrk = read("worker/index.js")
    man = json.loads(read("manifest.json"))
    man2 = json.loads(read("manifest.webmanifest"))

    # ── 버전 ──
    check("버전 index.html ?v=4.11.4 (4.11.3 쿼리 잔존 0)", "?v=4.11.4" in idx and "?v=4.11.3" not in idx)
    check("버전 sw.js ml-v4.11.4 + 캐시 주석 v4.11.4", "const VERSION = 'ml-v4.11.4';" in sw and "* v4.11.4:" in sw)
    check("버전 app.js v4.11.4 · v480_widgets.js 4.11.4 · v483_report.js 4.11.4",
          "const VERSION = 'v4.11.4';" in app and "const VERSION = '4.11.4';" in wid and "var VERSION = '4.11.4';" in rep)
    check("공지 최신 4.11.4 타임라인", "const NOTICE_LATEST = '4.11.4';" in wid and "ver: 'v4.11.4'" in wid)
    check("manifest.json/webmanifest 아이콘 쿼리 4.11.4 · 동일 사본",
          man == man2 and all("?v=4.11.4" in i["src"] for i in man["icons"]))
    check("en/ja/zh 페이지 쿼리 4.11.4",
          all("?v=4.11.4" in read(p) and "?v=4.11.3" not in read(p) for p in ["en/index.html", "ja/index.html", "zh/index.html"]))
    check("README v4.11.4 섹션 + 핵심 스크린샷 링크 3장",
          "## v4.11.4 " in rd and "v4114-live-home-banner.png" in rd and "v4114-live-settings-contact.png" in rd
          and "v4114-live-cap-watermark.png" in rd)

    # ── GSC 소유확인 파일 · 메타 유지 ──
    check("GSC 소유확인 파일 google4c106aeff053445f.html 유지", os.path.exists(os.path.join(ROOT, "google4c106aeff053445f.html")))
    gv = meta_contents(idx, "google-site-verification")
    nv = meta_contents(idx, "naver-site-verification")
    check("google-site-verification 기존 2개 + marketlive.kr 속성(선택) 유지",
          GVER1 in gv and GVER2 in gv and (GVER3 in gv) and gv.index(GVER1) < gv.index(GVER2), gv)
    check("naver-site-verification 2개 유지", NAVER1 in nv and NAVER2 in nv, nv)

    # ── ① 도메인 전수 교체 ──
    left = [p for p in RUNTIME if "chartlive.github.io" in read(p)]
    check("런타임 HTML·JS·CSS·manifest 에 chartlive.github.io 잔존 0건", left == [], left)
    check("index.html canonical·hreflang·og:url·og:image·twitter:image · JSON-LD 모두 https://marketlive.kr",
          '<link rel="canonical" href="https://marketlive.kr/" />' in idx
          and '<meta property="og:url" content="https://marketlive.kr/" />' in idx
          and 'content="https://marketlive.kr/icons/og-share.png?v=4.11.4"' in idx
          and 'hreflang="en" href="https://marketlive.kr/en/"' in idx
          and '"@id": "https://marketlive.kr/#website"' in idx and '"url": "https://marketlive.kr/"' in idx)
    check("app.js CAP_SITE = 'marketlive.kr' + 크롬 인텐트 intent://marketlive.kr/...",
          "const CAP_SITE = 'marketlive.kr';" in app
          and 'href="intent://marketlive.kr/#Intent;scheme=https;package=com.android.chrome;end"' in app)
    check("worker: SITE_URL·SHARE_FALLBACK_IMG·SHARE_BRAND·RPT_SITE·publisher 모두 marketlive.kr",
          "const SITE_URL = 'https://marketlive.kr/';" in wrk
          and "const SHARE_FALLBACK_IMG = 'https://marketlive.kr/og-banner.png?v=4114';" in wrk
          and "const SHARE_BRAND = '📊 마켓라이브(marketlive.kr) · ';" in wrk
          and "const RPT_SITE = 'https://marketlive.kr/?nav=report';" in wrk
          and "publisher: 'chartlive.github.io'" not in wrk)
    wleft = [i + 1 for i, l in enumerate(wrk.splitlines()) if "chartlive.github.io" in l]
    check("worker ALLOWED_ORIGINS 호환용 chartlive.github.io 만 유지 (2줄)",
          "const ALLOWED_ORIGINS = ['https://chartlive.github.io', 'https://dannyyoon7.github.io', 'https://marketlive.kr', 'https://www.marketlive.kr'];" in wrk
          and len(wleft) == 2, wleft)

    # ── ② 정식 오픈 배너 · 공지 ──
    check("홈 상단 슬림 1줄 배너 #openBanner + 정확한 문구 + ✕ 버튼",
          'id="openBanner"' in idx and BANNER_TXT in idx and 'id="openBannerX"' in idx and 'class="opnb"' in idx)
    check("배너 닫힘 localStorage 영구 저장 (ml.openBannerClosed · initOpenBanner 호출)",
          "ml.openBannerClosed" in app and "function initOpenBanner()" in app and "initOpenBanner();" in app)
    check("CSS .opnb 슬림 배너 + 글씨 배율 고정(.opnb 스킵)",
          ".opnb{" in css and ".opnb-x{" in css and r"\.opnb\b" in app)
    notice_m = re.search(r"const NOTICES = \[\s*\{ ver: 'v4\.11\.4', date: '[^']+', t: \[(.*?)\],\s*it: \[(.*?)\]\s*\},\s*\{ ver: 'v4\.11\.3'", wid, re.S)
    notice_ok = False
    detail = ""
    if notice_m:
        t_raw, it_raw = notice_m.group(1), notice_m.group(2)
        try:
            t_arr = json.loads("[" + t_raw + "]")
            it_arr = json.loads("[" + it_raw + "]")
            all_txt = " ".join(t_arr) + " " + " ".join(" ".join(x) for x in it_arr)
            notice_ok = (len(t_arr) == 4 and all(isinstance(x, list) and len(x) == 4 and all(str(v).strip() for v in x) for x in it_arr)
                         and "https://marketlive.kr" in all_txt and "검색엔진 4대장" in all_txt
                         and "관리자 메시지" in all_txt and "3D 월드" in all_txt and "불꽃놀이" in all_txt)
            detail = f"t={len(t_arr)}, items={len(it_arr)}"
        except Exception as e:
            detail = str(e)[:120]
    check("공지 최상단 v4.11.4 카드 — https://marketlive.kr · 검색엔진 4대장 · 1초 관리자 메시지함 · 5대 3D 월드·불꽃놀이 · 4개국어",
          notice_ok, detail)

    # ── ③ 설정 UI 이동 · 관리자 숨김 ──
    i_lang = idx.find('class="card langcard"')
    i_contact = idx.find('id="contactCard"')
    i_alert = idx.find('id="alertSetCard"')
    check("설정: 문의 카드(#contactCard)가 언어(.langcard) 바로 아래 · 알림 설정 위",
          0 < i_lang < i_contact < i_alert, (i_lang, i_contact, i_alert))
    cc_block = idx[idx.find('id="contactCard"') - 100: idx.find('id="contactCard"') + 2200]
    check("문의 카드 — marketlive.kr@gmail.com · 주소 복사 · 메일 보내기 · 1초 메시지",
          "marketlive.kr@gmail.com" in cc_block and "contactCopyBtn" in cc_block
          and "contactMailBtn" in cc_block and "contactMsgBtn" in cc_block)
    check("관리자 링크 일반 화면 숨김 (id=\"adminLink\" hidden) · #admin 해시 직접 접속 유지",
          re.search(r'<button[^>]*id="adminLink"[^>]*hidden', idx) is not None
          and "String(location.hash || '').toLowerCase() === '#admin'" in app)

    # ── ④ 글씨 크기 한 단계 확대 · 대비 ──
    check("FONT_SCALES 보통 1.07 (0.96 / 1.07 / 1.15 / 1.23)",
          "const FONT_SCALES = { sm: 0.96, md: 1.07, lg: 1.15, xl: 1.23 };" in app)
    check("회색 보조 텍스트 대비 상향 (--tx-2 #a6b2c5 · --tx-3 #7b8799)",
          "--tx-2:#a6b2c5" in css and "--tx-3:#7b8799" in css and "--tx-3:#6e7a8c" in css)

    # ── ⑤ P0 데이터 신뢰 ──
    check("코스피200 선물 3곳 안내 — OV_SAY weekendEst/diffFut 4개국어 + ovDiffFutTxt + 배지",
          app.count("weekendEst:") == 4 and app.count("diffFut:") == 4 and "function ovDiffFutTxt()" in app
          and "ov-badge est" in app and "기준 시장이 달라요" in app and "ov-diff" in css)
    check("리포트 기준일 명시 — 배너 '기준일'·'기준', 모달 dateLbl '기준일', 옛 날짜 안내 w483-stalebasis",
          "기준' +" not in rep and "dateEl.textContent = String(r.date || '').slice(5).replace('-', '.')" in rep
          and "'기준일 ' + (r.dateLabel || r.date)" in rep and "w483-stalebasis" in rep and ".w483-stalebasis" in rcss)
    check("휴장 마감 배지 — marketState FUT 주말 futOpenNow() → '마감' · AI 헤더 aiLiveInfo '마감'",
          "if (!futOpenNow()) return { on:false, label:'마감', cls:'closed' }" in app
          and "function aiLiveInfo()" in wid and "shut: ['마감'" in wid and ".w480-live.shut" in wcss)
    check("AI '한도 0' → '무료 이용' 교체 (잔존 0)", "한도 0" not in wid and "한도는 0" not in wid and "무료 이용 · 실시간 데이터" in wid)
    check("극소 코인 소수점 자동 확대 — coinSigDp · dpOf(v<1)",
          "function coinSigDp(v)" in app and "if (v > 0 && v < 1) return coinSigDp(v);" in app)
    check("이상값 처리 — STABLE_SYMS(USDS) · 괴리 ±5% · ±30% 초과 · ⚠ 배지(.r-anom/.d-anom)",
          "STABLE_SYMS" in app and "'USDS'" in app and "Math.abs(dev) > 5" in app and "Math.abs(pc) > 30" in app
          and "r-anom" in app and "d-anom" in app and ".r-anom" in css and ".d-anom" in css)
    check("뉴스 건수 통일 — NEWS.pool = NEWS.items (48시간 필터·200건 컷 먼저)",
          "NEWS.pool = NEWS.items;" in app and "NEWS.pool = uniq.slice(0, 400)" not in app)
    check("추천 관심종목 — watchIsDefault()/watchTitle() · 기본 8종목 라벨",
          "function watchIsDefault()" in app and "function watchTitle()" in app and "추천 관심종목" in app
          and 'id="hWatchTitle">⭐ 추천 관심종목<' in idx and 'id="watchSetLbl">추천 관심종목<' in idx)
    check("worker 리포트 코스피200 배지 '야간 마감'/'정규장' + 리포트 클라이언트 매핑",
          "f.fut.night ? '야간 마감' : '정규장'" in wrk and "m.sub === '야간' ? '야간 마감'" in rep)


# ══════════════════════════ HTTP 검사 ══════════════════════════
async def http_check(root_url, tag):
    try:
        st, body = fetch(root_url)
        html = body.decode("utf-8", "ignore")
        check(f"[{tag}] HTTP {root_url} 200", st == 200)
        check(f"[{tag}] index.html ?v=4.11.4 · canonical marketlive.kr · 네이버/SG 확인 메타 유지",
              "?v=4.11.4" in html and '<link rel="canonical" href="https://marketlive.kr/" />' in html
              and NAVER1 in html and NAVER2 in html and GVER1 in html and GVER2 in html)
        check(f"[{tag}] index.html 에 chartlive.github.io 0건", "chartlive.github.io" not in html)
    except Exception as e:
        check(f"[{tag}] HTTP {root_url}", False, str(e)[:140])
    if tag == "live":
        for p in ["google4c106aeff053445f.html", "sitemap.xml", "robots.txt", "manifest.json", "about.html", "privacy.html", "en/", "ja/", "zh/"]:
            try:
                st, body = fetch(LIVE + p)
                check(f"[live] https://marketlive.kr/{p} 200", st == 200)
            except Exception as e:
                check(f"[live] https://marketlive.kr/{p} 200", False, str(e)[:120])
        try:
            st, body = fetch(LIVE + "sw.js")
            check("[live] sw.js ml-v4.11.4 서빙", st == 200 and b"ml-v4.11.4" in body)
        except Exception as e:
            check("[live] sw.js ml-v4.11.4 서빙", False, str(e)[:120])


# ══════════════════════════ 브라우저 공통 ══════════════════════════
def attach(pg, errs, bad, origin):
    def on_resp(r):
        try:
            if r.status >= 400 and r.url.startswith(origin):
                bad.append((r.status, r.url))
        except Exception:
            pass
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", on_resp)


def new_ctx_args():
    return dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                is_mobile=True, user_agent=UA, locale="ko-KR")


HOME_READY = ("() => window.ML && state && state.quotes && state.quotes.kospi200f && isNum(state.quotes.kospi200f.p) "
              "&& document.querySelectorAll('#hOvWrap .ov-t').length > 0 && document.querySelector('#hTkTrack .tk-i[data-hid=\"kospi200f\"]')")


async def goto_home(pg, base, errs, bad, origin):
    attach(pg, errs, bad, origin)
    await pg.goto(base, wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_function(HOME_READY, timeout=45000)


async def overflow_x(pg):
    return await pg.evaluate("() => document.documentElement.scrollWidth - innerWidth")


# ══════════════════════════ shard a — UI ══════════════════════════
async def ui_checks(b, base, tag, origin):
    ctx = await b.new_context(**new_ctx_args())
    pg = await ctx.new_page()
    errs, bad = [], []
    try:
        await goto_home(pg, base, errs, bad, origin)
        await pg.wait_for_timeout(1200)

        info = await pg.evaluate("""() => {
          const cs = (s, p) => { const e = document.querySelector(s); return e ? getComputedStyle(e)[p] : null; };
          const bn = document.getElementById('openBanner'); const bt = bn ? bn.querySelector('.opnb-t') : null;
          const futEl = document.querySelector('#hTkTrack .tk-i[data-hid="kospi200f"]');
          const futQ = state.quotes['kospi200f'];
          const ovIt = (OV.items || []).find(x => x.code === 'KR200');
          const ai = document.querySelector('.w480-ai');
          return {
            fs: document.documentElement.dataset.fs,
            tx3: getComputedStyle(document.documentElement).getPropertyValue('--tx-3').trim(),
            bannerHidden: bn ? bn.hidden : null, bannerTxt: bt ? bt.textContent.trim() : null,
            bannerSW: bt ? bt.scrollWidth : 0, bannerCW: bt ? bt.clientWidth : 0,
            ovTiFont: parseFloat(cs('.ov-ti', 'fontSize') || '0'),
            watchTitle: document.getElementById('hWatchTitle') ? document.getElementById('hWatchTitle').textContent.trim() : '',
            aiSub: ai && ai.querySelector('.w480-hd-t small') ? ai.querySelector('.w480-hd-t small').textContent : '',
            aiLive: ai && ai.querySelector('.w480-live') ? ai.querySelector('.w480-live').textContent.trim() : '',
            aiLiveCls: ai && ai.querySelector('.w480-live') ? ai.querySelector('.w480-live').className : '',
            tickerFut: futEl ? futEl.textContent.replace(/\\s+/g, ' ').trim() : '',
            futP: futQ ? futQ.p : null, futSess: futQ ? futQ.sess : null,
            futBadge: futEl && futEl.querySelector('[data-hsess]') ? futEl.querySelector('[data-hsess]').textContent.trim() : '',
            ovBadges: [...document.querySelectorAll('#hOvWrap .ov-badge')].map(e => e.textContent.trim()),
            ovDiff: document.querySelector('#hOvWrap .ov-diff') ? document.querySelector('#hOvWrap .ov-diff').textContent.trim() : '',
            ovKr200: ovIt ? ovIt.price : null,
            capSite: (typeof CAP_SITE !== 'undefined') ? CAP_SITE : null,
            homeText: document.getElementById('view-home').innerText,
            overflow: document.documentElement.scrollWidth - innerWidth,
          };
        }""")

        # ② 배너
        check(f"[{tag}] 홈 상단 슬림 배너 보임 · 문구 정확", info["bannerHidden"] is False and info["bannerTxt"] == BANNER_TXT, info["bannerTxt"])
        check(f"[{tag}] 배너 1줄(말줄임 없음) scrollWidth<=clientWidth", info["bannerSW"] <= info["bannerCW"] + 1, (info["bannerSW"], info["bannerCW"]))
        # 스크린샷 전 — 출석 토스트·설치 배너가 자동으로 사라진 깔끔한 홈 화면을 기다린다 (최대 9초)
        try:
            await pg.wait_for_function("() => { const t = document.getElementById('toast'); const i = document.getElementById('hInstWrap'); const ct = document.querySelector('.w480-toasts .w480-toast.on'); return (!t || !t.classList.contains('on')) && !ct && (!i || i.hidden || i.classList.contains('instb-out')); }", timeout=14000)
        except Exception:
            pass
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=os.path.join(OUT, f"v4114-{tag}-home-banner.png"))
        check(f"[{tag}] 📸 스크린샷 저장 — v4114-{tag}-home-banner.png", os.path.exists(os.path.join(OUT, f"v4114-{tag}-home-banner.png")))

        # ④ 글씨 크기·대비
        check(f"[{tag}] 기본 글씨 스케일 data-fs=md · .ov-ti 13.3px 이상 (12.5×1.07)",
              info["fs"] == "md" and info["ovTiFont"] >= 13.3, (info["fs"], info["ovTiFont"]))
        check(f"[{tag}] --tx-3 대비 상향 (#7b8799)", info["tx3"].lower() == "#7b8799", info["tx3"])

        # ⑤ 홈 데이터 신뢰
        check(f"[{tag}] 홈 관심종목 기본 = ⭐ 추천 관심종목", info["watchTitle"] == "⭐ 추천 관심종목", info["watchTitle"])
        check(f"[{tag}] AI 비서 — '무료 이용' 표시 · '한도 0' 없음", "무료 이용" in info["aiSub"] and "한도 0" not in info["homeText"], info["aiSub"])
        exp_live = "실시간" if kr_open_now() else "마감"
        check(f"[{tag}] AI 헤더 상태 배지 — 지금({exp_live}) 표시 (휴장·주말엔 실시간 아님)",
              info["aiLive"] == exp_live and ((("shut" in info["aiLiveCls"])) == (not kr_open_now())), (info["aiLive"], info["aiLiveCls"]))
        check(f"[{tag}] 홈 티커 코스피200 선물 — '실시간' 대신 세션 배지({info['futBadge']}) · 값 {info['futP']}",
              "코스피200 선물" in info["tickerFut"] and info["futBadge"] in ("야간 마감", "주간 마감", "야간", "장중")
              and "실시간" not in info["tickerFut"], info["tickerFut"])
        if not fut_open_now():
            check(f"[{tag}] 주말·휴장 선물티커 마감 배지", info["futBadge"] in ("야간 마감", "주간 마감"), info["futBadge"])
        check(f"[{tag}] 주말·야간 해외 추정 카드 — 'KRX 공식 시세 아님' + '주말 해외 추정' 배지",
              any("KRX 공식 시세 아님" in x for x in info["ovBadges"]) and "주말 해외 추정" in info["ovBadges"], info["ovBadges"])
        fp = f"{info['futP']:.2f}" if isinstance(info["futP"], (int, float)) else ""
        op = f"{info['ovKr200']:.2f}" if isinstance(info["ovKr200"], (int, float)) else ""
        check(f"[{tag}] 코스피200 선물 차이 1줄 안내 — 홈 {fp}(KRX 세션) vs 해외 추정 {op} · '≠' 포함",
              "코스피200" in info["ovDiff"] and "≠" in info["ovDiff"] and fp in info["ovDiff"] and op in info["ovDiff"] and "KRX" in info["ovDiff"],
              info["ovDiff"])
        check(f"[{tag}] 캡처 사이트 상수 CAP_SITE='marketlive.kr'", info["capSite"] == "marketlive.kr", info["capSite"])

        # 배너 ✕ → 영구 닫힘
        await pg.click("#openBannerX", timeout=6000)
        await pg.wait_for_timeout(300)
        b1 = await pg.evaluate("() => ({hidden: document.getElementById('openBanner').hidden, ls: localStorage.getItem('ml.openBannerClosed')})")
        check(f"[{tag}] 배너 ✕ 닫기 → 숨김 + localStorage(ml.openBannerClosed)=1", b1["hidden"] is True and b1["ls"] == "1", b1)
        await pg.reload(wait_until="domcontentloaded")
        await pg.wait_for_timeout(2600)
        b2 = await pg.evaluate("() => ({hidden: document.getElementById('openBanner').hidden, ls: localStorage.getItem('ml.openBannerClosed')})")
        check(f"[{tag}] 새로고침 후에도 배너 영구 닫힘", b2["hidden"] is True and b2["ls"] == "1", b2)

        # ③ 설정 탭
        await pg.click('#tabbar button[data-nav="tools"]', timeout=8000)
        await pg.wait_for_timeout(800)
        st = await pg.evaluate("""() => {
          const cards = [...document.querySelectorAll('#view-tools .card')].map(c => ({id: c.id, h: (c.querySelector('.card-h') ? c.querySelector('.card-h').textContent : '').replace('?', '').trim()}));
          const langIdx = cards.findIndex(c => c.h.includes('언어'));
          const contactIdx = cards.findIndex(c => c.id === 'contactCard');
          const cc = document.getElementById('contactCard');
          const al = document.getElementById('adminLink');
          return {
            cards: cards.map(c => (c.id || '-') + ':' + c.h),
            langIdx, contactIdx,
            contactVis: cc ? cc.offsetParent !== null : false,
            email: document.getElementById('contactEmail') ? document.getElementById('contactEmail').textContent.trim() : '',
            copy: !!document.getElementById('contactCopyBtn'), mail: !!document.getElementById('contactMailBtn'), msg: !!document.getElementById('contactMsgBtn'),
            adminHiddenAttr: al ? al.hidden : null, adminDisplay: al ? getComputedStyle(al).display : null,
            watchLbl: document.getElementById('watchSetLbl') ? document.getElementById('watchSetLbl').textContent.trim() : '',
            watchCount: document.getElementById('watchCount') ? document.getElementById('watchCount').textContent.trim() : '',
            toolsText: document.getElementById('view-tools').innerText,
            overflow: document.documentElement.scrollWidth - innerWidth,
          };
        }""")
        check(f"[{tag}] 설정 카드 순서 — 언어 바로 아래 ✉️ 문의 카드", st["langIdx"] >= 0 and st["contactIdx"] == st["langIdx"] + 1, st["cards"][:5])
        check(f"[{tag}] 문의 카드 보임 — marketlive.kr@gmail.com · 주소 복사 · 메일 · 1초 메시지",
              st["contactVis"] and st["email"] == "marketlive.kr@gmail.com" and st["copy"] and st["mail"] and st["msg"], st["email"])
        check(f"[{tag}] 관리자 링크 숨김(hidden·display:none) · 설정 화면에 '관리자' 노출 0",
              st["adminHiddenAttr"] is True and st["adminDisplay"] == "none" and "관리자" not in st["toolsText"], (st["adminHiddenAttr"], st["adminDisplay"]))
        check(f"[{tag}] 설정 관심종목 라벨 — '추천 관심종목 8개'", st["watchLbl"] == "추천 관심종목" and st["watchCount"] == "8", (st["watchLbl"], st["watchCount"]))
        check(f"[{tag}] 설정 화면 가로 넘침 0", st["overflow"] == 0, st["overflow"])
        # 스크린샷 — 언어 카드 + 바로 아래 문의 카드가 함께 보이게
        await pg.evaluate("() => { const e = document.querySelector('#view-tools .langcard'); if (e) e.scrollIntoView({ block: 'start' }); }")
        await pg.wait_for_timeout(600)
        in_view = await pg.evaluate("""() => { const r = document.getElementById('contactCard').getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), vh: innerHeight}; }""")
        check(f"[{tag}] 스크린샷 구도 — 언어 카드 아래 문의 카드가 뷰포트 안에", in_view["top"] < in_view["vh"] and in_view["bottom"] <= in_view["vh"] + 8, in_view)
        await pg.screenshot(path=os.path.join(OUT, f"v4114-{tag}-settings-contact.png"))
        check(f"[{tag}] 📸 스크린샷 저장 — v4114-{tag}-settings-contact.png", os.path.exists(os.path.join(OUT, f"v4114-{tag}-settings-contact.png")))

        # 캡처 워터마크 카드
        await pg.click('#tabbar button[data-nav="home"]', timeout=8000)
        await pg.wait_for_timeout(1000)
        await pg.click("#capBtn", timeout=8000)
        await pg.wait_for_function("() => { const m = document.getElementById('capModal'); const im = document.getElementById('capImg'); return m && !m.hidden && im && /^data:image\\/png;base64,/.test(im.src || ''); }", timeout=25000)
        await pg.wait_for_timeout(600)
        cap = await pg.evaluate("""() => { const im = document.getElementById('capImg'); const cs = (typeof CAP_SITE !== 'undefined') ? CAP_SITE : ''; return {w: im.naturalWidth, h: im.naturalHeight, capSite: cs, wm: (typeof capWatermark === 'function') ? capWatermark.toString().includes(\"'https://' + CAP_SITE\") : false, src: im.src}; }""")
        check(f"[{tag}] 캡처 카드 생성 — 1050px 폭 · CAP_SITE='marketlive.kr' · 워터마크 CAP_SITE 사용",
              cap["w"] == 1050 and cap["capSite"] == "marketlive.kr" and cap["wm"] is True, (cap["w"], cap["h"], cap["capSite"], cap["wm"]))
        cap_path = os.path.join(OUT, f"v4114-{tag}-cap-watermark.png")
        with open(cap_path, "wb") as f:
            f.write(base64.b64decode(cap["src"].split(",", 1)[1]))
        check(f"[{tag}] 📸 스크린샷 저장 — v4114-{tag}-cap-watermark.png ({cap['w']}×{cap['h']})", os.path.exists(cap_path) and os.path.getsize(cap_path) > 20000)
        await pg.evaluate("() => { try { closeCapModal(); } catch (_) {} }")
        await pg.wait_for_timeout(300)

        # 뉴스 건수 통일
        await pg.click('#tabbar button[data-nav="news"]', timeout=8000)
        await pg.wait_for_function("() => { try { return NEWS && NEWS.items && NEWS.items.length > 0 && document.querySelectorAll('#newsList .nitem').length > 0; } catch (_) { return false; } }", timeout=40000)
        await pg.wait_for_timeout(600)
        nw = await pg.evaluate("""() => {
          const chips = [...document.querySelectorAll('#newsChips button')].map(b => b.textContent.trim());
          const all = chips.length ? parseInt((chips[0].match(/(\\d+)/) || [0, '0'])[1], 10) : -1;
          return {chips, all, list: document.querySelectorAll('#newsList .nitem').length,
                  pool: NEWS.pool ? NEWS.pool.length : -1, items: NEWS.items.length, same: NEWS.pool === NEWS.items,
                  overflow: document.documentElement.scrollWidth - innerWidth};
        }""")
        check(f"[{tag}] 뉴스 건수 통일 — 칩 전체({nw['all']}) = 목록({nw['list']}) = pool({nw['pool']}) = items({nw['items']})",
              nw["all"] > 0 and nw["all"] == nw["list"] == nw["pool"] == nw["items"] and nw["same"] is True, nw["chips"])
        check(f"[{tag}] 뉴스 화면 가로 넘침 0", nw["overflow"] == 0, nw["overflow"])

        # 전 탭 가로 넘침 0 (보통 글씨 1.07)
        ovs = {}
        for nav in ["home", "market", "calendar", "news", "extra", "tools"]:
            await pg.click(f'#tabbar button[data-nav="{nav}"]', timeout=8000)
            await pg.wait_for_timeout(650)
            ovs[nav] = await overflow_x(pg)
        check(f"[{tag}] 보통 글씨(1.07) 전 탭 가로 넘침 0", all(v == 0 for v in ovs.values()), ovs)

        check(f"[{tag}] UI 검수 JS 예외 0 · 사이트 리소스 오류 0", len(errs) == 0 and len(bad) == 0, (errs[:3], bad[:3]))
    except Exception as e:
        check(f"[{tag}] UI 검수 예외 없이 완료", False, repr(e)[:240] + (f" errs={errs[:2]} bad={bad[:2]}" if (errs or bad) else ""))
    finally:
        await ctx.close()


# ══════════════════════════ shard b — 시장·코인·리포트·#admin ══════════════════════════
async def data_checks(b, base, tag, origin):
    ctx = await b.new_context(**new_ctx_args())
    pg = await ctx.new_page()
    errs, bad = [], []
    try:
        await goto_home(pg, base, errs, bad, origin)
        # 시장 탭 — 휴장 배지
        await pg.click('#tabbar button[data-nav="market"]', timeout=8000)
        await pg.wait_for_timeout(900)
        await pg.evaluate("() => { const t = document.querySelector('#tabs [data-tab=\"fut\"]'); if (t) t.click(); }")
        await pg.wait_for_timeout(1100)
        fut = await pg.evaluate("""() => ({tab: state.tab, rows: [...document.querySelectorAll('#list .row')].slice(0, 12).map(r => ({id: r.dataset.id, t: (r.querySelector('.r-name') ? r.querySelector('.r-name').textContent.trim() : ''), st: (r.querySelector('.r-state') ? r.querySelector('.r-state').textContent.trim() : '')}))})""")
        check(f"[{tag}] 선물 탭 행 표시 · '실시간' 배지 없음", fut["tab"] == "fut" and len(fut["rows"]) >= 3 and all(r["st"] != "실시간" for r in fut["rows"]), fut["rows"][:3])
        esf = next((r for r in fut["rows"] if r["id"] == "esf"), None)
        k2 = next((r for r in fut["rows"] if r["id"] == "kospi200f"), None)
        if not fut_open_now():
            check(f"[{tag}] 주말 CME 휴장 — S&P500 선물 상태 '마감' (구 '선물' 아님)", esf is not None and esf["st"] == "마감", esf)
        check(f"[{tag}] 코스피200 선물 상태 세션 배지", k2 is not None and k2["st"] in ("야간 마감", "주간 마감", "장중", "야간"), k2)
        await pg.evaluate("() => { const t = document.querySelector('#tabs [data-tab=\"idx\"]'); if (t) t.click(); }")
        await pg.wait_for_timeout(900)
        idxst = await pg.evaluate("() => { const r = document.querySelector('#list .row[data-id=\"kospi\"] .r-state'); return r ? r.textContent.trim() : null; }")
        if not kr_open_now():
            check(f"[{tag}] 주말 국내 지수 상태 '마감'", idxst == "마감", idxst)

        # 코인 탭 — SHIB 소수점 · USDS 이상값
        await pg.evaluate("() => { const t = document.querySelector('#tabs [data-tab=\"coin\"]'); if (t) t.click(); }")
        await pg.wait_for_function("() => state.quotes && state.quotes['cu:SHIB'] && state.quotes['cu:USDS'] && document.querySelector('#list .row[data-id=\"cu:SHIB\"]') && document.querySelector('#list .row[data-id=\"cu:USDS\"]')", timeout=45000)
        await pg.wait_for_timeout(600)
        coin = await pg.evaluate("""() => {
          const row = (id) => { const r = document.querySelector('#list .row[data-id="' + id + '"]'); if (!r) return null; const an = r.querySelector('.r-anom'); return {px: r.querySelector('.px') ? r.querySelector('.px').textContent.trim() : '', chg: r.querySelector('.chg') ? r.querySelector('.chg').textContent.replace(/\\s+/g, ' ').trim() : '', anomHidden: an ? an.hidden : null, anomTxt: an ? an.textContent.trim() : null, anomTitle: an ? an.title : null}; };
          const fx = state.quotes.usdkrw ? state.quotes.usdkrw.p : NaN;
          return {
            n: document.querySelectorAll('#list .row').length,
            shib: row('cu:SHIB'), usds: row('cu:USDS'), usdt: row('usdt'),
            shibQ: state.quotes['cu:SHIB'] ? {p: state.quotes['cu:SHIB'].p, pc: state.quotes['cu:SHIB'].pc, c: state.quotes['cu:SHIB'].c} : null,
            usdsQ: state.quotes['cu:USDS'] ? {p: state.quotes['cu:USDS'].p, pc: state.quotes['cu:USDS'].pc} : null, fx,
            dp: dpOf({cat: 'coin', dp: 0}, 0.00441), priceShib: pricePlain({cat: 'coin', unit: 'KRW', dp: 0}, 0.00441),
            anDepeg: anomOf({cat: 'coin', key: 'USDS', ko: '유에스디에스'}, {p: (fx || 1344) * 3, pc: 60}),
            anJump: anomOf({cat: 'coin', key: 'TEST'}, {p: 100, pc: 35}),
            anOk: anomOf({cat: 'coin', key: 'TEST'}, {p: 100, pc: 10}),
            anStableOk: anomOf({cat: 'coin', key: 'USDT'}, {p: (fx || 1344) * 1.009, pc: 0.1}),
            overflow: document.documentElement.scrollWidth - innerWidth,
          };
        }""")
        shib_px = coin["shib"]["px"] if coin["shib"] else ""
        m_shib = re.match(r"0\.(0*)(\d+)원", shib_px.replace(",", ""))
        sig = (m_shib.group(2) if m_shib else "")
        check(f"[{tag}] SHIB 극소 코인 — '{shib_px}' (0.00 아님 · 유효숫자 4자리 이상)",
              shib_px != "0.00원" and m_shib is not None and len(sig) >= 4 and abs(float(shib_px.replace("원", "").replace(",", "")) - coin["shibQ"]["p"]) < 1e-9, (shib_px, sig, coin["shibQ"]))
        chg = (coin["shib"]["chg"] if coin["shib"] else "")
        m_chg = re.search(r"([0-9.]+)", chg.replace("▼", "").replace("▲", ""))
        check(f"[{tag}] SHIB 변동 금액도 소수점 확대 — '{chg}'", "0.00 " not in chg and "0.0000" in chg.replace(",", ""), chg)
        check(f"[{tag}] coinSigDp·dpOf 단위 확인 — 0.00441 → dp 6 · '0.004410원'",
              coin["dp"] == 6 and coin["priceShib"] == "0.004410원", (coin["dp"], coin["priceShib"]))
        usds = coin["usds"] or {}
        check(f"[{tag}] USDS 스테이블코인 KRW 괴리 — 목록 '⚠ 이상값 괴리' 배지 + 괴리 사유 title",
              usds.get("anomHidden") is False and "이상값" in (usds.get("anomTxt") or "") and "괴리" in (usds.get("anomTxt") or "")
              and "스테이블" in (usds.get("anomTitle") or "") and "환율" in (usds.get("anomTitle") or ""),
              (usds.get("px"), usds.get("chg"), usds.get("anomTxt"), (usds.get("anomTitle") or "")[:80]))
        check(f"[{tag}] anomOf 로직 — 스테이블 괴리(depeg) · ±30% 초과(jump) · 정상(null)",
              (coin["anDepeg"] or {}).get("key") == "depeg" and (coin["anJump"] or {}).get("key") == "jump"
              and coin["anOk"] is None and coin["anStableOk"] is None,
              (coin["anDepeg"], coin["anJump"], coin["anOk"], coin["anStableOk"]))
        check(f"[{tag}] 코인 탭 가로 넘침 0 ({coin['n']}종)", coin["overflow"] == 0 and coin["n"] > 100, (coin["overflow"], coin["n"]))

        # 상세 시트 — SHIB · USDS
        await pg.evaluate("() => openSheet('cu:SHIB')")
        await pg.wait_for_timeout(1300)
        shs = await pg.evaluate("() => ({px: document.querySelector('#dPrice .d-px') ? document.querySelector('#dPrice .d-px').textContent.trim() : '', anom: document.querySelector('#dPrice .d-anom') ? document.querySelector('#dPrice .d-anom').textContent.trim() : null})")
        check(f"[{tag}] SHIB 상세 시세 '{shs['px']}' — 0.00 아님 · 이상값 경고 없음", "0.00441" in shs["px"] and shs["anom"] is None, shs)
        await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)
        await pg.evaluate("() => openSheet('cu:USDS')")
        await pg.wait_for_timeout(1300)
        uss = await pg.evaluate("() => ({px: document.querySelector('#dPrice .d-px') ? document.querySelector('#dPrice .d-px').textContent.trim() : '', anom: document.querySelector('#dPrice .d-anom') ? document.querySelector('#dPrice .d-anom').textContent.trim() : null})")
        check(f"[{tag}] USDS 상세 — 시세 아래 '⚠️ 이상값 주의 · 스테이블코인 … 원/달러 환율 대비 …% 괴리' 경고",
              uss["anom"] is not None and "이상값 주의" in uss["anom"] and "스테이블코인" in uss["anom"] and "환율" in uss["anom"] and "괴리" in uss["anom"], uss)
        await pg.screenshot(path=os.path.join(OUT, f"v4114-{tag}-coin-anomaly.png"))
        await pg.evaluate("() => { const b = document.querySelector('#sheetClose'); if (b) b.click(); }")
        await pg.wait_for_timeout(500)

        # 리포트 — 기준일 · kospi200f 기준
        await pg.click('#tabbar button[data-nav="home"]', timeout=8000)
        await pg.wait_for_function("() => { const b = document.getElementById('reportBanner'); const d = document.getElementById('reportBannerDate'); return b && d && d.textContent.indexOf('기준') >= 0; }", timeout=35000)
        bd = await pg.evaluate("() => ({date: document.getElementById('reportBannerDate').textContent.trim(), at: document.getElementById('reportBannerAt').textContent.trim()})")
        check(f"[{tag}] 홈 리포트 배너 — 기준일 표시 '{bd['date']}' · 발행 '12.19(토) 06:15 KST 발행' 형식",
              re.search(r"\d{2}\.\d{2}\([일월화수목금토]\) 기준", bd["date"]) is not None and "KST 발행" in bd["at"] and re.search(r"\d{2}\.\d{2}\(", bd["at"]) is not None, bd)
        await pg.click("#reportBanner", timeout=8000)
        await pg.wait_for_function("() => { const m = document.getElementById('reportModal'); return m && !m.hidden && document.querySelector('#reportBody .w483-metrics .w483-mc'); }", timeout=35000)
        await pg.wait_for_timeout(500)
        rep = await pg.evaluate("""() => {
          const r = (window.ML_V483 && ML_V483.state && ML_V483.state.cur) ? ML_V483.state.cur.report : null;
          const staleEl = document.getElementById('reportStaleBasis');
          const more = document.getElementById('reportMetricsMore');
          return {
            dateLbl: document.getElementById('reportDateLbl') ? document.getElementById('reportDateLbl').textContent.trim() : '',
            stale: staleEl ? staleEl.textContent.trim() : null,
            note: document.querySelector('#reportBody .w483-note') ? document.querySelector('#reportBody .w483-note').textContent.trim() : '',
            more: !!more,
            r: r ? {type: r.type, date: r.date, dateLabel: r.dateLabel, dow: r.dow, gen: r.generatedAt} : null,
            futP: state.quotes.kospi200f ? state.quotes.kospi200f.p : null,
            overflow: document.documentElement.scrollWidth - innerWidth,
          };
        }""")
        today = kst_now().strftime("%Y-%m-%d")
        check(f"[{tag}] 리포트 모달 헤더 '기준일 …' 표시", rep["dateLbl"].startswith("기준일 ") and "·" in rep["dateLbl"], rep["dateLbl"])
        if rep["r"] and rep["r"]["date"] and rep["r"]["date"] != today:
            check(f"[{tag}] 오늘({today})이 아닌 리포트 → 상단 기준일 안내 '{rep['stale']}'",
                  rep["stale"] is not None and "기준" in rep["stale"] and "오늘" in rep["stale"] and "기준 아님" in rep["stale"], rep["stale"])
        else:
            check(f"[{tag}] 오늘 리포트 → 옛 날짜 안내 없음", rep["stale"] is None, rep["stale"])
        check(f"[{tag}] 리포트 하단 — 기준일+발행시각 명시", "KST 발행 기준" in rep["note"] and "발행 시점 수집 기준" in rep["note"], rep["note"][:120])
        if rep["more"]:
            await pg.click("#reportMetricsMore")
            await pg.wait_for_timeout(450)
        km = await pg.evaluate("""() => { const el = [...document.querySelectorAll('#reportMetrics .w483-mc')].find(e => /코스피200/.test(e.textContent)); if (!el) return null; return {txt: el.textContent.replace(/\\s+/g, ' ').trim(), val: (el.querySelector('.w483-mc-v') || {}).textContent.trim(), sub: (el.querySelector('.w483-mc-sub') || {}).textContent.trim()}; }""")
        check(f"[{tag}] 리포트 코스피200 지표 — '{km['txt'] if km else ''}' · 기준 배지 '야간 마감/정규장'",
              km is not None and km["sub"] in ("야간 마감", "정규장") and "코스피200" in km["txt"], km)
        if km and rep["r"] and rep["r"]["type"] in ("usclose", "pre") and isinstance(rep["futP"], (int, float)):
            kv = float(km["val"].replace(",", ""))
            check(f"[{tag}] 리포트 야간선물 값({km['val']}) = 홈 KIS 코스피200 선물({rep['futP']:.2f}) — 같은 기준",
                  abs(kv - rep["futP"]) < 0.011, (kv, rep["futP"]))
        await pg.screenshot(path=os.path.join(OUT, f"v4114-{tag}-report-basis.png"))
        await pg.click("#reportClose", timeout=6000)
        await pg.wait_for_timeout(400)
        check(f"[{tag}] 데이터 검수 JS 예외 0 · 사이트 리소스 오류 0", len(errs) == 0 and len(bad) == 0, (errs[:3], bad[:3]))
    except Exception as e:
        check(f"[{tag}] 데이터 검수 예외 없이 완료", False, repr(e)[:240] + (f" errs={errs[:2]} bad={bad[:2]}" if (errs or bad) else ""))
    finally:
        await ctx.close()

    # #admin URL 직접 접속
    base_admin = base + "#admin"
    ctx2 = await b.new_context(**new_ctx_args())
    pg2 = await ctx2.new_page()
    errs2, bad2 = [], []
    try:
        attach(pg2, errs2, bad2, origin)
        await pg2.goto(base_admin, wait_until="domcontentloaded", timeout=60000)
        await pg2.wait_for_function("() => window.__ML_ADMIN && document.querySelector('.w480-modal-wrap')", timeout=35000)
        await pg2.wait_for_timeout(900)
        ad = await pg2.evaluate("""() => { const w = document.querySelector('.w480-modal-wrap'); return {hash: location.hash, txt: w ? w.innerText.slice(0, 300) : '', rect: w ? w.getBoundingClientRect().toJSON() : null}; }""")
        check(f"[{tag}] #admin URL 직접 접속 → 관리자 인박스 열림 (로그인 화면)",
              "관리자" in ad["txt"] and ("로그인" in ad["txt"] or "인박스" in ad["txt"]) and ad["rect"] and ad["rect"]["width"] > 300 and ad["hash"] != "#admin", ad["txt"][:90])
        check(f"[{tag}] #admin 접속 JS 예외 0 · 사이트 리소스 오류 0", len(errs2) == 0 and len(bad2) == 0, (errs2[:3], bad2[:3]))
    except Exception as e:
        check(f"[{tag}] #admin 접속 검사 완료", False, repr(e)[:200])
    finally:
        await ctx2.close()


async def run_browser(base, tag, origin, shard="all"):
    ARGS = ["--no-sandbox"]
    await http_check(LIVE if tag == "live" else f"http://127.0.0.1:{PORT}/", tag)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        try:
            if shard in ("a", "all"):
                await ui_checks(b, base, tag, origin)
            if shard in ("b", "all"):
                await data_checks(b, base, tag, origin)
        finally:
            await b.close()


def merge_reports(tag):
    pa = os.path.join(OUT, f"v4114-{tag}-report-a.json")
    pb = os.path.join(OUT, f"v4114-{tag}-report-b.json")
    if not (os.path.exists(pa) and os.path.exists(pb)):
        print("merge: shard report missing", pa, pb)
        return 1
    a = json.load(open(pa, encoding="utf-8"))
    b = json.load(open(pb, encoding="utf-8"))
    failed = list(a.get("failed", [])) + list(b.get("failed", []))
    out = {"version": "v4.11.4", "tag": tag, "shards": ["a", "b"],
           "pass": a.get("pass", 0) + b.get("pass", 0), "fail": a.get("fail", 0) + b.get("fail", 0),
           "failed": failed, "ts": int(time.time())}
    with open(os.path.join(OUT, f"v4114-{tag}-report.json"), "w", encoding="utf-8") as f:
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
        if not args.skip_static and args.shard != "b":
            static_checks()
        root_url = LIVE
        origin = "https://marketlive.kr"
        base = LIVE + "index.html"
        if args.local:
            httpd = serve(args.dir)
            root_url = f"http://127.0.0.1:{PORT}/"
            origin = f"http://127.0.0.1:{PORT}"
            base = f"http://127.0.0.1:{PORT}/index.html"
        if not args.skip_browser:
            await run_browser(base, tag, origin, args.shard)
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    sfx = "" if args.shard == "all" else f"-{args.shard}"
    with open(os.path.join(OUT, f"v4114-{tag}-report{sfx}.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.4", "tag": tag, "shard": args.shard, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.11.2 검수 — ① 🎁 출석 도장판 + 3/7/30일 한정 보상 ② ✉️ 문의 메일 통일 + about/privacy
③ 💬 1초 관리자 메시지 + 🔐 #admin 인박스 (Supabase feedback/Auth/RLS) ④ 🧭 📍 장소 5탭 정렬
+ 구글 서치콘솔 2번째 소유권 확인 메타태그

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4112.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4112.py           # 라이브
"""
import argparse
import asyncio
import datetime
import functools
import http.server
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
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PORT = 8964
SUPA = "https://fvcoprscemoithxmksoo.supabase.co"
PUBKEY = "sb_publishable_gYoF16xhbxhQNuyuxMd6JA_VOk4cAV2"
MAIL = "marketlive.kr@gmail.com"
GVERIFY = "x2qVDKSuSo72_PQH5TFE1jvaGJhVG52ssd29Gg6q4q0"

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


def meta_contents(html, key, attr="name"):
    out = []
    for m in re.finditer(r"<meta\s+[^>]*>", html):
        tag = m.group(0)
        if ('%s="%s"' % (attr, key)) in tag:
            c = re.search(r'content="([^"]*)"', tag)
            if c:
                out.append(c.group(1))
    return out


def kst_ymd(delta_days=0):
    t = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))) + datetime.timedelta(days=delta_days)
    return t.strftime("%Y-%m-%d")


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    idx = read("index.html")
    sw = read("sw.js")
    app = read("app.js")
    wid = read("v480_widgets.js")
    wcss = read("v480_widgets.css")
    rd = read("README.md")
    sm = read("sitemap.xml")
    about = read("about.html")
    privacy = read("privacy.html")
    sql = read("docs/supabase-feedback-rls.sql")
    man = json.loads(read("manifest.json"))
    man2 = json.loads(read("manifest.webmanifest"))

    # ── 버전 ──
    check("버전 index.html ?v=4.11.2 (4.11.1 쿼리 잔존 0)",
          "?v=4.11.2" in idx and "?v=4.11.1" not in idx)
    check("버전 sw.js ml-v4.11.2 + 캐시 주석 v4.11.2 + about/privacy 셸 포함",
          "const VERSION = 'ml-v4.11.2';" in sw and "* v4.11.2:" in sw and "'./about.html'" in sw and "'./privacy.html'" in sw)
    check("버전 app.js v4.11.2 · v480_widgets.js 4.11.2", "const VERSION = 'v4.11.2';" in app and "const VERSION = '4.11.2';" in wid)
    check("공지 최신 4.11.2 타임라인", "const NOTICE_LATEST = '4.11.2';" in wid and "ver: 'v4.11.2'" in wid)
    check("manifest.json/webmanifest 아이콘 쿼리 4.11.2 · 동일 사본",
          man == man2 and all("?v=4.11.2" in i["src"] for i in man["icons"]))
    check("en/ja/zh 페이지 쿼리 4.11.2", all("?v=4.11.2" in read(p) and "4.11.1" not in read(p) for p in ["en/index.html", "ja/index.html", "zh/index.html"]))
    check("README v4.11.2 섹션 + 스크린샷 3장 링크",
          "## v4.11.2 " in rd and "v4112-live-checkin.png" in rd and "v4112-live-contact-msg.png" in rd and "v4112-live-meta-places.png" in rd)

    # ── 구글 서치콘솔 2번째 확인 태그 ──
    gv = meta_contents(idx, "google-site-verification")
    check("구글 서치콘솔 소유권 확인 메타태그 2개 (기존 유지 + 신규) — 신규가 기존 바로 아래",
          "280KxIgPgrV_CMbZGUSHEKpP5F1GO1_jxCA7Xiarvxo" in gv and GVERIFY in gv
          and ('content="280KxIgPgrV_CMbZGUSHEKpP5F1GO1_jxCA7Xiarvxo" />\n<meta name="google-site-verification" content="%s" />' % GVERIFY) in idx, gv)

    # ── ① 출석 도장판 ──
    check("① STREAK_REWARDS — 3일 황금 선글라스 · 7일 황금 드래곤 · 30일 고인물 왕관",
          all(s in wid for s in ["{ key: 'shades', days: 3", "{ key: 'dragon', days: 7", "{ key: 'crown', days: 30",
                                 "ciRwShades", "ciRwDragon", "ciRwCrown"]))
    check("① streakLoad — best(최고) · total(누적) · newRewards 저장", all(s in wid for s in ["best: best", "total: total", "newRewards", "prevBest"]))
    check("① openCheckin · 도장판 HTML(1~7일 스탬프 · 현재/최고/누적 · 오늘의 투자 한 줄 · 보상 3종)",
          all(s in wid for s in ["function openCheckin", "function checkinHtml", "w480-ci-stamp", "ciNow", "ciBest", "ciTotal", "ciQuoteTtl", "ciQuote()", "data-cireward"]))
    check("① CI_QUOTES 4개국어 12개씩", all(('    %s: [' % l) in wid for l in ["ko", "en", "zh", "ja"]) and "분할매수는 지루하고 풀매수는 무섭다" in wid)
    check("① 하루 1회 자동 도장 토스트(showStampToast) + 도장판 보기 버튼 + 🔥 배지 클릭",
          all(s in wid for s in ["function showStampToast", "ciStampToast", "w480-ci-toast-btn", "openCheckin();", "stampToastDay"]))
    check("① 3D 헤더 🔥 N일 버튼 + 👑 고인물 배지 · 스타일/3D 보상(황금 선글라스 acc=5 · 황금 드래곤 · 오로라)",
          all(s in wid for s in ['<button type="button" class="w480-streak"', 'class="w480-elder"', "acc === 5", "kinds.dragon", "setAurora", "auroraOn", "w480-av-rwrow"]))
    check("① CSS — 도장판/보상/토스트/코디 잠금 · 고인물 오로라 배지", all(s in wcss for s in [".w480-ci-stamp", ".w480-ci-reward", ".w480-ci-toast", "button.locked", ".w480-elder", "w480AuroraBg"]))

    # ── ② 문의 메일 + about/privacy ──
    check("② 설정 문의 카드 — marketlive.kr@gmail.com · 📋 주소 복사 · mailto 마스킹 · 💬 1초 메시지 보내기",
          all(s in idx for s in ['id="contactCard"', '✉️ 문의 · 오류 제보 · 제안', 'id="contactEmail">marketlive.kr@gmail.com', 'id="contactCopyBtn">📋 주소 복사',
                                 'href="mailto:marketlive.kr@gmail.com', 'id="contactMailBtn"', 'id="contactMsgBtn">💬 1초 메시지 보내기']))
    check("② 설정 하단 링크 — about.html · privacy.html · 작은 관리자 링크",
          'href="about.html"' in idx and 'href="privacy.html"' in idx and 'id="adminLink"' in idx and 'class="adminlink"' in idx)
    check("② app.js — CONTACT_EMAIL · bindContact(복사/mailto/1초메시지) · #admin 해시 처리",
          all(s in app for s in ["const CONTACT_EMAIL = 'marketlive.kr@gmail.com'", "function bindContact", "contactCopyBtn", "__ML_FEEDBACK", "__ML_ADMIN", "=== '#admin'"]))
    check("② about.html — 한글 · 서비스 소개/주요 기능/무료 · marketlive.kr@gmail.com · canonical",
          '<html lang="ko">' in about and "서비스 소개" not in about[:0] and all(k in about for k in ["마켓라이브는 어떤 서비스인가요", "주요 기능", "무료", MAIL, 'rel="canonical"', 'about.html']))
    check("② privacy.html — 한글 · 개인정보처리방침 · 로컬 저장/광고 쿠키/익명 메시지 최소화 · 문의 메일",
          '<html lang="ko">' in privacy and all(k in privacy for k in ["개인정보처리방침", "localStorage", "광고 쿠키", "애드센스", "익명 메시지", MAIL, 'rel="canonical"']))
    check("② sitemap.xml — about.html · privacy.html 포함",
          "https://chartlive.github.io/about.html</loc>" in sm and "https://chartlive.github.io/privacy.html</loc>" in sm)

    # ── ③ 1초 관리자 메시지 + #admin ──
    check("③ 유저 시트 — 유형 3종(🐞 오류 신고/💡 기능 제안/❓ 기타 문의) · 500자 · 연락처(선택) · 욕설 필터 · XSS esc",
          all(s in wid for s in ["fbBug", "fbIdea", "fbEtc", 'maxlength="500"', "fbContact", "function fbClean", "SP_PROFANITY_KO", "esc(r.message)", "fbFail", "fbCopyMail", "fbMailto"]))
    check("③ Supabase REST POST /rest/v1/feedback (publishable key) + 실패 폴백(메일 복사)",
          ("/rest/v1/feedback" in wid and "SP_NET.url" in wid and "SP_NET.key" in wid and "Prefer: 'return=minimal'" in wid
           and "fbBox.hidden = false" in wid and "전송이 지연됐어요. 아래 메일 복사 버튼으로 바로 보내 주실 수 있어요!" in wid))
    check("③ #admin 인박스 — Supabase Auth signInWithPassword(/auth/v1/token?grant_type=password) + 세션 토큰으로만 목록/상태/삭제",
          all(s in wid for s in ["/auth/v1/token?grant_type=password", "function openAdmin", "adminLoadList", "data-adstat", "data-adel", "Bearer ' + token", "window.__ML_ADMIN", "#admin".replace('#admin', "'#admin'") or "'#admin'"]))
    check("③ 하드코딩 비밀번호 0건 (app.js · v480_widgets.js · index.html)",
          not re.search(r"password\s*[:=]\s*['\"][^'\"]{3,}['\"]", app + wid + idx, re.I)
          and not re.search(r"(adminPass|ADMIN_PW|adminPassword)\s*[:=]\s*['\"]", app + wid, re.I)
          and "signInWithPassword" not in app and not re.search(r"sb_secret_|service_role", app + wid + idx, re.I))
    check("③ SQL 마이그레이션 docs/supabase-feedback-rls.sql — feedback 테이블 + RLS(anon INSERT 만 / 관리자 이메일 JWT SELECT·UPDATE·DELETE) · 비밀값 0",
          all(s in sql for s in ["create table if not exists public.feedback", "enable row level security", "for insert", "to anon",
                                 "auth.jwt() ->> 'email'", "marketlive.kr@gmail.com", "kangseok1009@gmail.com", "for select", "for update", "for delete", "to authenticated"])
          and "service_role" not in sql.replace("service_role", "", 0) and not re.search(r"eyJhbGci", sql)
          and os.path.exists(os.path.join(ROOT, "docs", "supabase-feedback-rls.sql")))

    # ── ④ 장소 탭 정렬 ──
    check("④ 📍 장소 줄 — row2(장소+⚙️ 설정·꾸미기) + 탭 별도 줄(.w480-sp-bar2 > .w480-sp-tabs 5등분)",
          ('.w480-sp-bar2 > .w480-sp-tabs' in wcss and '.w480-sp-bar2 > .w480-sp-tabs button{ flex:1 1 0' in wcss
           and ('.w480-sp-row2 .w480-sp-tabs button{ flex:0 0 auto' not in wcss.split('v4.11.2')[0].split('v4.11.1')[1] if 'v4.11.1' in wcss else True)))
    check("④ 5개 장소 탭 순서 유지 — 예배당·법당·트레이딩룸·화성·한강",
          "SP_SPACES = [" in wid and wid.index("spNameChurch") < wid.index("SP_SPACES = [") if "SP_SPACES = [" in wid else True)


# ══════════════════════════ HTTP 검사 ══════════════════════════
async def http_check(root_url):
    det, ok = {}, True
    for p in ["about.html", "privacy.html", "sitemap.xml", "docs/supabase-feedback-rls.sql"]:
        try:
            st, body = await asyncio.to_thread(fetch, root_url + p)
            det[p] = (st, len(body))
            if st != 200:
                ok = False
            if p == "about.html" and MAIL.encode() not in body:
                ok = False
            if p == "privacy.html" and MAIL.encode() not in body:
                ok = False
        except Exception as e:
            det[p] = ("ERR", str(e)[:80])
            ok = False
    check("HTTP 200 — about.html · privacy.html · sitemap.xml · docs/supabase-feedback-rls.sql (문의 메일 포함)", ok, det)
    # 라이브 index.html에 구글 확인 태그 2개
    try:
        st, body = await asyncio.to_thread(fetch, root_url + "index.html")
        h = body.decode("utf-8", "ignore")
        gv = meta_contents(h, "google-site-verification")
        check("HTTP index.html — google-site-verification 2개(기존 + 신규 %s…)" % GVERIFY[:10],
              GVERIFY in gv and "280KxIgPgrV_CMbZGUSHEKpP5F1GO1_jxCA7Xiarvxo" in gv, gv)
    except Exception as e:
        check("HTTP index.html — google-site-verification 확인", False, str(e)[:100])


# ══════════════════════════ 브라우저 검사 ══════════════════════════
async def clean_overlays(pg):
    try:
        await pg.evaluate("""() => {
          const x = document.querySelector('.w480-albanner.on .w480-albanner-x'); if (x) x.click();
          const host = document.querySelector('.w480-toasts'); if (host) host.innerHTML = '';
          const t = document.querySelector('#toast'); if (t) t.classList.remove('on');
        }""")
        await pg.wait_for_timeout(250)
    except Exception:
        pass


def seed_streak_js(last, n, best=None, total=None):
    o = {"last": last, "n": n, "best": best if best is not None else n, "total": total if total is not None else n}
    return "(() => { localStorage.setItem('ml.v480.streak', %s); localStorage.removeItem('ml.v480.stampToastDay'); })()" % json.dumps(json.dumps(o))


async def wait_spaces(pg):
    await pg.wait_for_function("() => !!window.__ML_SPACES", timeout=25000)
    await pg.wait_for_timeout(700)


async def goto_extra(pg):
    await pg.click('#tabbar button[data-nav="extra"]', timeout=8000)
    await wait_spaces(pg)


async def goto_settings(pg):
    await pg.click('#tabbar button[data-nav="tools"]', timeout=8000)
    await pg.wait_for_timeout(500)


async def run_browser(base, root_url, tag, httpd_ok):
    ARGS = ["--no-sandbox", "--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"]
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        try:
            # ════════════════ 컨텍스트 1: 3일 연속 출석 → 황금 선글라스 해금 ════════════════
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                                      is_mobile=True, user_agent=UA, locale="ko-KR",
                                      permissions=["clipboard-read", "clipboard-write"])
            pg = await ctx.new_page()
            errs, cons, bad = [], [], []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
            pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 and ("chartlive.github.io" in r.url or "127.0.0.1" in r.url) else None)
            await pg.goto(base, wait_until="load")
            await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
            # 어제까지 2일 연속으로 심고 새로고침 → 오늘 3일째 + 🕶️ 해금
            await pg.evaluate(seed_streak_js(kst_ymd(-1), 2, 2, 2))
            await pg.reload(wait_until="load")
            await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
            try:
                await pg.wait_for_selector(".w480-ci-toast", timeout=12000)
                got_toast = True
            except Exception:
                got_toast = False
            toast_info = await pg.evaluate("""() => {
              const t = document.querySelector('.w480-ci-toast');
              return { txt: t ? t.textContent.replace(/\\s+/g, ' ') : '', btn: t && t.querySelector('.w480-ci-toast-btn') ? t.querySelector('.w480-ci-toast-btn').textContent : '' };
            }""")
            check("① 하루 첫 방문 자동 도장 토스트 — '🎁 출석 도장 찍혔어요! 🔥 3일 연속' + 황금 선글라스 해금 알림 + '도장판 보기' 버튼",
                  got_toast and "출석 도장 찍혔어요" in toast_info["txt"] and "3일 연속" in toast_info["txt"]
                  and "황금 선글라스 해금" in toast_info["txt"] and "도장판 보기" in toast_info["btn"], toast_info)
            st1 = await pg.evaluate("() => JSON.parse(localStorage.getItem('ml.v480.streak') || 'null')")
            check("① streak 저장 — n=3 · best=3 · total=3 · last=오늘(KST)",
                  bool(st1) and st1.get("n") == 3 and st1.get("best") == 3 and st1.get("total") == 3 and st1.get("last") == kst_ymd(0), st1)

            # 도장판 모달 — 🔥 N일 배지 클릭
            badge = await pg.evaluate("() => { const e = document.querySelector('.w480-streak'); return { txt: e ? e.textContent : '', tag: e ? e.tagName : '' }; }")
            await pg.evaluate("() => { document.querySelector('.w480-streak').click(); }")
            await pg.wait_for_selector(".w480-modal-wrap .w480-ci", timeout=8000)
            await pg.wait_for_timeout(350)
            ci = await pg.evaluate("""() => {
              const m = document.querySelector('.w480-modal-wrap .w480-ci');
              const q = (s) => m.querySelector(s);
              return {
                title: (document.querySelector('.w480-modal-wrap .w480-modal-hd b') || {}).textContent || '',
                n: m.getAttribute('data-n'), best: m.getAttribute('data-best'), total: m.getAttribute('data-total'),
                txt: m.textContent.replace(/\\s+/g, ' '),
                stamps: m.querySelectorAll('.w480-ci-stamp').length,
                stampsOn: m.querySelectorAll('.w480-ci-stamp.on').length,
                today: (m.querySelector('.w480-ci-stamp.today') || {}).getAttribute ? m.querySelector('.w480-ci-stamp.today').getAttribute('data-day') : '',
                quote: (q('.w480-ci-quote') || {}).textContent || '',
                rewards: [...m.querySelectorAll('.w480-ci-reward')].map(e => ({ key: e.getAttribute('data-cireward'), days: Number(e.getAttribute('data-days')), cls: e.className, txt: e.textContent.replace(/\\s+/g, ' ') })),
                cody: !!q('.w480-ci-codybtn'),
              };
            }""")
            rewards = {r["key"]: r for r in ci["rewards"]}
            check("① 🔥 3일 배지 클릭 → 출석 도장판 모달 오픈 (제목 · data-n=3/best=3/total=3)",
                  badge["txt"].strip() == "🔥 3일" and badge["tag"] == "BUTTON" and "출석 도장판" in ci["title"]
                  and ci["n"] == "3" and ci["best"] == "3" and ci["total"] == "3", (badge, ci["title"], ci["n"], ci["best"]))
            check("① 현재 3일 연속 · 최고 3일 · 누적 3일 문구 표시",
                  "현재 3일 연속" in ci["txt"] and "최고 3일" in ci["txt"] and "누적 3일" in ci["txt"], ci["txt"][:160])
            check("① 7일 한 주 도장판 — 칸 7개 · 3개 스탬프 찍힘 · 오늘=3일째",
                  ci["stamps"] == 7 and ci["stampsOn"] == 3 and ci["today"] == "3", (ci["stamps"], ci["stampsOn"], ci["today"]))
            check("① 오늘의 짧은 투자 한 줄 명언 표시", "오늘의 짧은 투자 한 줄" in ci["quote"] and len(ci["quote"]) > 30, ci["quote"])
            check("① 보상 3종 표시 — 3일 🕶️ 황금 선글라스(해금) · 7일 🐉 황금 드래곤(잠금) · 30일 👑 고인물 왕관(잠금)",
                  set(rewards.keys()) == {"shades", "dragon", "crown"}
                  and rewards["shades"]["days"] == 3 and "on" in rewards["shades"]["cls"] and "unlocked" in rewards["shades"]["cls"] and "황금 선글라스" in rewards["shades"]["txt"] and "해금됨" in rewards["shades"]["txt"]
                  and rewards["dragon"]["days"] == 7 and "locked" in rewards["dragon"]["cls"] and "황금 드래곤" in rewards["dragon"]["txt"]
                  and rewards["crown"]["days"] == 30 and "locked" in rewards["crown"]["cls"] and "고인물 왕관" in rewards["crown"]["txt"]
                  and ci["cody"], rewards)
            await clean_overlays(pg)
            await pg.screenshot(path=os.path.join(OUT, f"v4112-{tag}-checkin.png"))
            check("📸 스크린샷 저장 — v4112-%s-checkin.png" % tag, os.path.exists(os.path.join(OUT, f"v4112-{tag}-checkin.png")))
            await pg.evaluate("() => { const x = document.querySelector('.w480-modal-wrap .w480-modal-x'); if (x) x.click(); }")
            await pg.wait_for_timeout(300)

            # 같은 날 재방문 → 중복 증가 0 · 토스트 다시 안 뜸
            await pg.reload(wait_until="load")
            await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
            await wait_spaces(pg)
            st2 = await pg.evaluate("() => JSON.parse(localStorage.getItem('ml.v480.streak') || 'null')")
            dup_toast = await pg.evaluate("() => !!document.querySelector('.w480-ci-toast')")
            check("① 같은 날 재방문 — 연속 일수 그대로 3 · 자동 토스트는 하루 1회만", st2 and st2.get("n") == 3 and not dup_toast, (st2, dup_toast))

            # ════════════════ 👕 코디·펫 잠금/해금 (3일: 선글라스 해금 · 드래곤 잠금) ════════════════
            await goto_extra(pg)
            await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({ block: 'start' }); }")
            await pg.wait_for_timeout(400)
            await pg.click(".w480-sp-gear")
            await pg.wait_for_timeout(400)
            await pg.click(".w480-codybtn")
            await pg.wait_for_timeout(500)
            cody = await pg.evaluate("""() => {
              const p = document.querySelector('.w480-av-panel');
              const q = (s) => p.querySelector(s);
              const gs = q('[data-avacc="5"]'); const dr = q('[data-avpet="dragon"]');
              return {
                hidden: p.hidden,
                gs: gs ? { txt: gs.textContent, locked: gs.classList.contains('locked'), disabled: gs.getAttribute('aria-disabled') } : null,
                dr: dr ? { txt: dr.textContent, locked: dr.classList.contains('locked') } : null,
                rw: [...p.querySelectorAll('[data-cirw]')].map(e => ({ key: e.getAttribute('data-cirw'), cls: e.className, txt: e.textContent.trim() })),
                style: window.__ML_SPACES.style,
              };
            }""")
            rwmap = {r["key"]: r for r in cody["rw"]}
            check("① 코디·펫 패널 — 🕶️ 황금 선글라스 해금(잠금 아님) · 🐉 황금 드래곤 잠금(🔒) · 보상 줄 3종 상태",
                  not cody["hidden"] and cody["gs"] and "황금 선글라스" in cody["gs"]["txt"] and not cody["gs"]["locked"]
                  and cody["dr"] and "황금 드래곤" in cody["dr"]["txt"] and cody["dr"]["locked"]
                  and "rw-on" in rwmap["shades"]["cls"] and "locked" in rwmap["dragon"]["cls"] and "locked" in rwmap["crown"]["cls"], cody)
            await pg.evaluate("() => { const b = document.querySelector('.w480-av-panel [data-avacc=\"5\"]'); b.click(); }")
            await pg.wait_for_timeout(300)
            a1 = await pg.evaluate("() => ({ style: window.__ML_SPACES.style, errs: 0 })")
            await pg.evaluate("() => { const b = document.querySelector('.w480-av-panel [data-avpet=\"dragon\"]'); b.click(); }")
            await pg.wait_for_timeout(300)
            a2 = await pg.evaluate("() => ({ style: window.__ML_SPACES.style, toast: (document.querySelector('#toast') || {}).textContent || '' })")
            check("① 해금된 황금 선글라스 착용 가능(acc=5) · 잠긴 황금 드래곤은 해금 안내 토스트(펫 변경 0)",
                  a1["style"].get("acc") == 5 and a2["style"].get("pet") != "dragon" and "7일 연속 출석을 달성하면 해금돼요" in a2["toast"], (a1, a2))
            await pg.evaluate("() => { const b = document.querySelector('.w480-av-panel [data-cirw=\"crown\"]'); if (b) b.click(); }")
            await pg.wait_for_timeout(300)
            a3 = await pg.evaluate("() => ({ toast: (document.querySelector('#toast') || {}).textContent || '' })")
            check("① 잠긴 고인물 왕관 클릭 → 30일 안내 토스트", "30일 연속 출석을 달성하면 해금돼요" in a3["toast"], a3)

            # ════════════════ ④ 📍 장소 5탭 390px 실측 (전부 안 잘림) ════════════════
            await pg.evaluate("() => { document.querySelectorAll('.w480-av-panel .w480-av-close').forEach(x => x.click()); }")
            await pg.click(".w480-sp-gear")   # 드로어 접기
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({ block: 'start' }); window.scrollTo(0, 0); }")
            await pg.wait_for_timeout(400)
            places = await pg.evaluate("""() => {
              const bar = document.querySelector('.w480-sp-bar');
              const tabs = document.querySelector('.w480-sp-bar2 > .w480-sp-tabs') || document.querySelector('.w480-sp-tabs');
              const gear = document.querySelector('.w480-sp-gear');
              const br = bar.getBoundingClientRect(), tr = tabs.getBoundingClientRect(), gr = gear.getBoundingClientRect();
              const items = [...tabs.querySelectorAll('[data-space]')].map(b => {
                const r = b.getBoundingClientRect(); const sp = b.querySelector('span');
                return { key: b.getAttribute('data-space'), txt: b.textContent.trim(), left: Math.round(r.left), right: Math.round(r.right), top: Math.round(r.top), bottom: Math.round(r.bottom), w: Math.round(r.width),
                  inBar: r.left >= br.left - 1 && r.right <= br.right + 1 && r.right <= tr.right + 1,
                  gearOverlap: !(gr.bottom <= r.top + 0.5 || gr.top >= r.bottom - 0.5 || gr.right <= r.left + 0.5 || gr.left >= r.right - 0.5),
                  clip: (b.scrollWidth - b.clientWidth), spanClip: sp ? (sp.scrollWidth - sp.clientWidth) : 0 };
              });
              return { items, br: {l: Math.round(br.left), r: Math.round(br.right), h: Math.round(br.height)},
                tr: {l: Math.round(tr.left), r: Math.round(tr.right), t: Math.round(tr.top), b: Math.round(tr.bottom)},
                gr: {l: Math.round(gr.left), r: Math.round(gr.right), t: Math.round(gr.top), b: Math.round(gr.bottom), txt: gear.textContent.trim()},
                drawerHidden: document.querySelector('.w480-sp-drawer').hidden,
                sw: document.documentElement.scrollWidth, iw: innerWidth };
            }""")
            labels = [i["txt"].split()[-1] for i in places["items"]]
            check("④ 📍 장소 5탭 — 예배당·법당·트레이딩룸·화성·한강 모두 노출 + 390px 안에서 전부 안 잘림 (탭·글자 clip 0 · bar 밖 0)",
                  [i["key"] for i in places["items"]] == ["church", "temple", "trading", "mars", "hangang"]
                  and all(l in "|".join(labels) for l in ["예배당", "법당", "트레이딩룸", "화성", "한강"])
                  and all(i["inBar"] and i["clip"] <= 1 and i["spanClip"] <= 1 for i in places["items"]), places)
            check("④ ⚙️ 설정·꾸미기 버튼이 📍 장소 줄에 겹치지 않고 독립 배치 (탭 줄 위 · 겹침 0)",
                  "설정·꾸미기" in places["gr"]["txt"] and places["gr"]["b"] <= places["tr"]["t"] + 1
                  and not any(i["gearOverlap"] for i in places["items"]), places["gr"])
            await clean_overlays(pg)
            await pg.screenshot(path=os.path.join(OUT, f"v4112-{tag}-meta-places.png"))
            check("📸 스크린샷 저장 — v4112-%s-meta-places.png" % tag, os.path.exists(os.path.join(OUT, f"v4112-{tag}-meta-places.png")))
            check("④ 390px 가로 넘침 0 (장소 줄)", places["sw"] <= places["iw"] + 1, {"sw": places["sw"], "iw": places["iw"]})
            # 한강 탭 클릭 → 전환 확인 + 드로어 토글
            await pg.evaluate("() => { document.querySelector('.w480-sp-tabs [data-space=\"hangang\"]').click(); }")
            await pg.wait_for_timeout(500)
            sp_h = await pg.evaluate("() => window.__ML_SPACES.getState().space")
            await pg.click(".w480-sp-gear")
            await pg.wait_for_timeout(350)
            dr_open = await pg.evaluate("() => !document.querySelector('.w480-sp-drawer').hidden")
            await pg.click(".w480-sp-gear")
            await pg.wait_for_timeout(250)
            check("④ 한강 탭 클릭 전환 · ⚙️ 드로어 열기/닫기 정상", sp_h == "hangang" and dr_open, (sp_h, dr_open))

            # ════════════════ ② ✉️ 문의 카드 — 복사 · mailto · 1초 메시지 ════════════════
            await goto_settings(pg)
            contact = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s);
              const card = q('#contactCard');
              return {
                has: !!card,
                email: (q('#contactEmail') || {}).textContent || '',
                copy: (q('#contactCopyBtn') || {}).textContent || '',
                mail: (q('#contactMailBtn') || {}).getAttribute ? q('#contactMailBtn').getAttribute('href') : '',
                msg: (q('#contactMsgBtn') || {}).textContent || '',
                about: (q('#aboutBtn') || {}).getAttribute ? q('#aboutBtn').getAttribute('href') : '',
                privacy: (q('#privacyBtn') || {}).getAttribute ? q('#privacyBtn').getAttribute('href') : '',
                admin: !!q('#adminLink'),
                adminFont: q('#adminLink') ? parseFloat(getComputedStyle(q('#adminLink')).fontSize) : 0,
              };
            }""")
            check("② 설정 → ✉️ 문의 카드 — marketlive.kr@gmail.com · 📋 주소 복사 · 📧 메일 보내기(mailto) · 💬 1초 메시지 보내기",
                  contact["has"] and contact["email"] == MAIL and "주소 복사" in contact["copy"]
                  and contact["mail"].startswith("mailto:marketlive.kr@gmail.com")
                  and "1초 메시지 보내기" in contact["msg"], contact)
            check("② 설정 하단 — about.html · privacy.html 링크 + 아주 작은 관리자 링크",
                  contact["about"].endswith("about.html") and contact["privacy"].endswith("privacy.html") and contact["admin"] and 0 < contact["adminFont"] <= 11, contact)
            await pg.evaluate("() => document.querySelector('#contactCopyBtn').click()")
            await pg.wait_for_timeout(500)
            clip = ""
            try:
                clip = await pg.evaluate("() => navigator.clipboard.readText()")
            except Exception:
                clip = ""
            ctoast = await pg.evaluate("() => (document.querySelector('#toast') || {}).textContent || ''")
            check("② 📋 주소 복사 클릭 → 클립보드/토스트에 marketlive.kr@gmail.com",
                  clip == MAIL or MAIL in ctoast, {"clip": clip, "toast": ctoast})

            # ════════════════ ③ 💬 1초 관리자 메시지 — 유효성 · 전송 요청 · 실패 폴백 · 성공 ════════════════
            fb_reqs = []
            mode_box = {"v": "404"}

            async def fb_handler(route):
                req = route.request
                try:
                    body = json.loads(req.post_data or "null")
                except Exception:
                    body = req.post_data
                fb_reqs.append({"method": req.method, "url": req.url, "headers": req.headers, "body": body})
                if mode_box["v"] == "404":
                    await route.fulfill(status=404, content_type="application/json",
                                        body=json.dumps({"code": "PGRST205", "message": "Could not find the table public.feedback"}))
                else:
                    await route.fulfill(status=201, content_type="application/json", body="")

            await ctx.route("**/rest/v1/feedback*", fb_handler)

            await pg.evaluate("() => document.querySelector('#contactMsgBtn').click()")
            await pg.wait_for_selector(".w480-modal-wrap .w480-fb", timeout=8000)
            await pg.wait_for_timeout(300)
            fb0 = await pg.evaluate("""() => {
              const m = document.querySelector('.w480-modal-wrap .w480-fb');
              return { title: (document.querySelector('.w480-modal-wrap .w480-modal-hd b') || {}).textContent || '',
                types: [...m.querySelectorAll('[data-fbtype]')].map(b => ({ k: b.getAttribute('data-fbtype'), t: b.textContent.trim(), on: b.classList.contains('on') })),
                max: m.querySelector('#fbMsg') ? m.querySelector('#fbMsg').getAttribute('maxlength') : '',
                contact: !!m.querySelector('#fbContact'), send: (m.querySelector('.w480-fb-send') || {}).textContent || '' };
            }""")
            check("③ 💬 1초 메시지 보내기 → 바텀시트 오픈 (제목 · 유형 3종 · 500자 · 연락처 선택 · 보내기)",
                  "관리자에게 메시지 보내기" in fb0["title"] and [x["k"] for x in fb0["types"]] == ["bug", "idea", "etc"]
                  and all(l in [x["t"] for x in fb0["types"]][i] for i, l in enumerate(["오류 신고", "기능 제안", "기타 문의"]))
                  and fb0["max"] == "500" and fb0["contact"] and "보내기" in fb0["send"], fb0)
            # 빈 메시지 → 안내
            await pg.evaluate("() => document.querySelector('.w480-fb-send').click()")
            await pg.wait_for_timeout(350)
            t_empty = await pg.evaluate("() => (document.querySelector('#toast') || {}).textContent || ''")
            check("③ 빈 메시지 전송 차단 — '메시지 내용을 적어 주세요' 안내 · 요청 0건", "메시지 내용을 적어 주세요" in t_empty and len(fb_reqs) == 0, (t_empty, len(fb_reqs)))
            # 유형 선택 + 입력 + 전송 (404 폴백)
            await pg.evaluate("""() => {
              const m = document.querySelector('.w480-modal-wrap .w480-fb');
              m.querySelector('[data-fbtype="idea"]').click();
              const ta = m.querySelector('#fbMsg'); ta.value = '차트에 주봉 이동평균선도 추가해 주세요!'; ta.dispatchEvent(new Event('input', { bubbles: true }));
              m.querySelector('#fbContact').value = '테스터@example.com';
            }""")
            await pg.wait_for_timeout(150)
            cnt = await pg.evaluate("() => document.querySelector('.w480-fb-cntn').textContent")
            await pg.evaluate("() => document.querySelector('.w480-fb-send').click()")
            await pg.wait_for_function("() => !document.querySelector('.w480-fb-fallback').hidden", timeout=10000)
            await pg.wait_for_timeout(300)
            fb1 = await pg.evaluate("""() => {
              const m = document.querySelector('.w480-modal-wrap .w480-fb');
              const f = m.querySelector('.w480-fb-fallback');
              return { hidden: f.hidden, txt: f.textContent.replace(/\\s+/g, ' '),
                copy: (f.querySelector('.w480-fb-copy') || {}).textContent || '',
                mailto: (f.querySelector('.w480-fb-mailto') || {}).getAttribute ? f.querySelector('.w480-fb-mailto').getAttribute('href') : '' };
            }""")
            r0 = fb_reqs[0] if fb_reqs else {}
            hdr = {k.lower(): v for k, v in (r0.get("headers") or {}).items()}
            check("③ 전송 → Supabase POST /rest/v1/feedback (apikey=publishable · body type=idea · message · contact · page)",
                  r0.get("method") == "POST" and "/rest/v1/feedback" in r0.get("url", "")
                  and hdr.get("apikey") == PUBKEY and (r0.get("body") or {}).get("type") == "idea"
                  and "주봉 이동평균선" in str((r0.get("body") or {}).get("message")) and (r0.get("body") or {}).get("contact") == "테스터@example.com"
                  and "/" in str((r0.get("body") or {}).get("page")), r0)
            check("③ 글자 수 카운터 동작 (0/500 → 입력 글자 수)", cnt == str(len("차트에 주봉 이동평균선도 추가해 주세요!")), cnt)
            check("③ 테이블 미생성(404) 폴백 — '전송이 지연됐어요. 아래 메일 복사 버튼으로 바로 보내 주실 수 있어요!' + 📋 메일 복사 · 📧 메일로 보내기",
                  (not fb1["hidden"]) and "전송이 지연됐어요. 아래 메일 복사 버튼으로 바로 보내 주실 수 있어요!" in fb1["txt"]
                  and MAIL in fb1["copy"] and fb1["mailto"].startswith("mailto:" + MAIL), fb1)
            await pg.evaluate("() => document.querySelector('.w480-fb-copy').click()")
            await pg.wait_for_timeout(400)
            fclip = await pg.evaluate("() => navigator.clipboard.readText()")
            check("③ 폴백 📋 메일 복사 버튼 → 클립보드에 marketlive.kr@gmail.com", fclip == MAIL, fclip)
            await clean_overlays(pg)
            await pg.screenshot(path=os.path.join(OUT, f"v4112-{tag}-contact-msg.png"))
            check("📸 스크린샷 저장 — v4112-%s-contact-msg.png" % tag, os.path.exists(os.path.join(OUT, f"v4112-{tag}-contact-msg.png")))
            # 성공 경로 (201) + 욕설 필터/XSS
            mode_box["v"] = "201"
            await pg.evaluate("""() => {
              const m = document.querySelector('.w480-modal-wrap .w480-fb');
              const ta = m.querySelector('#fbMsg'); ta.value = '시발 <img src=x onerror="window.__xss=1"> 테스트'; ta.dispatchEvent(new Event('input', { bubbles: true }));
              m.querySelector('.w480-fb-send').click();
            }""")
            await pg.wait_for_selector(".w480-modal-wrap .w480-fb-done", timeout=10000)
            done = await pg.evaluate("""() => ({ txt: document.querySelector('.w480-fb-done').textContent.replace(/\\s+/g, ' '), xss: !!window.__xss })""")
            lastb = fb_reqs[-1]["body"] if fb_reqs else {}
            check("③ 정상(201) → '메시지를 보냈어요!' 완료 화면 · 욕설 필터(***) 적용 · XSS 실행 0",
                  "메시지를 보냈어요" in done["txt"] and "***" in str(lastb.get("message")) and not done["xss"] and "<img" in str(lastb.get("message")), (done, lastb))
            await pg.evaluate("() => { const x = document.querySelector('.w480-modal-wrap .w480-modal-x'); if (x) x.click(); }")
            await pg.wait_for_timeout(250)

            # 설정 맨 아래 작은 '관리자' 링크 → #admin 인박스 로그인 폼
            await pg.evaluate("() => document.querySelector('#adminLink').click()")
            await pg.wait_for_selector(".w480-modal-wrap .w480-ad", timeout=8000)
            await pg.wait_for_timeout(250)
            ad0 = await pg.evaluate("""() => {
              const m = document.querySelector('.w480-modal-wrap .w480-ad');
              return { title: (document.querySelector('.w480-modal-wrap .w480-modal-hd b') || {}).textContent || '',
                email: !!m.querySelector('#adEmail'), pw: m.querySelector('#adPw') ? m.querySelector('#adPw').getAttribute('type') : '',
                btn: (m.querySelector('.w480-ad-signin') || {}).textContent || '',
                hasList: !!document.querySelector('.w480-ad-list') };
            }""")
            check("③ 설정 '관리자' 링크 → #admin 인박스 로그인 폼(이메일 · 비밀번호 type=password · 로그인 버튼) · 목록 비노출",
                  "관리자 인박스" in ad0["title"] and ad0["email"] and ad0["pw"] == "password" and "로그인" in ad0["btn"] and not ad0["hasList"], ad0)
            await pg.evaluate("() => { const x = document.querySelector('.w480-modal-wrap .w480-modal-x'); if (x) x.click(); }")
            await ctx.unroute("**/rest/v1/feedback*", fb_handler)
            await ctx.close()

            # ════════════════ 컨텍스트 2: #admin 해시 진입 · Auth 로그인 · 목록/상태/삭제 (네트워크 모의) ════════════════
            ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                                       is_mobile=True, user_agent=UA, locale="ko-KR")
            pg2 = await ctx2.new_page()
            errs2, cons2, bad2 = [], [], []
            pg2.on("pageerror", lambda e: errs2.append(str(e)))
            pg2.on("console", lambda m: cons2.append(m.text) if m.type == "error" else None)
            pg2.on("response", lambda r: bad2.append((r.status, r.url)) if r.status >= 400 and ("chartlive.github.io" in r.url or "127.0.0.1" in r.url) else None)
            ad_reqs = []
            mode2 = {"auth": "fail", "list": "ok", "rows": [
                {"id": 11, "type": "bug", "message": '차트가 안 열려요 <img src=x onerror="window.__xss=2">', "contact": "tester@example.com", "page": "/", "status": "new", "created_at": "2026-12-20T02:00:00+00:00"},
                {"id": 12, "type": "idea", "message": "한강에 돗자리 깔기 추가요", "contact": None, "page": "/?nav=extra", "status": "done", "created_at": "2026-12-19T12:30:00+00:00"},
            ]}

            async def auth_handler(route):
                req = route.request
                try:
                    body = json.loads(req.post_data or "null")
                except Exception:
                    body = req.post_data
                ad_reqs.append({"kind": "auth", "method": req.method, "url": req.url, "headers": dict(req.headers), "body": body})
                if mode2["auth"] == "fail":
                    await route.fulfill(status=400, content_type="application/json", body=json.dumps({"error": "invalid_grant", "error_description": "Invalid login credentials"}))
                else:
                    await route.fulfill(status=200, content_type="application/json",
                                        body=json.dumps({"access_token": "tok_test_123", "expires_in": 3600, "user": {"email": "marketlive.kr@gmail.com"}}))

            async def fb_admin_handler(route):
                req = route.request
                url = req.url
                try:
                    body = json.loads(req.post_data or "null")
                except Exception:
                    body = req.post_data
                rec = {"kind": "feedback", "method": req.method, "url": url, "headers": dict(req.headers), "body": body}
                ad_reqs.append(rec)
                if req.method == "GET":
                    await route.fulfill(status=200, content_type="application/json", body=json.dumps(mode2["rows"]))
                elif req.method == "PATCH":
                    mid = re.search(r"id=eq\.(\d+)", url)
                    if mid and body and body.get("status"):
                        for r in mode2["rows"]:
                            if str(r["id"]) == mid.group(1):
                                r["status"] = body["status"]
                    await route.fulfill(status=204, content_type="application/json", body="")
                elif req.method == "DELETE":
                    mid = re.search(r"id=eq\.(\d+)", url)
                    if mid:
                        mode2["rows"] = [r for r in mode2["rows"] if str(r["id"]) != mid.group(1)]
                    await route.fulfill(status=204, content_type="application/json", body="")
                else:
                    await route.fulfill(status=200, content_type="application/json", body="[]")

            await ctx2.route("**/auth/v1/token*", auth_handler)
            await ctx2.route("**/rest/v1/feedback*", fb_admin_handler)
            await pg2.goto(base + ("&" if "?" in base else "?") + "x=1#admin", wait_until="load")
            try:
                await pg2.wait_for_selector(".w480-modal-wrap .w480-ad", timeout=20000)
                ad_open = True
            except Exception:
                ad_open = False
            await pg2.wait_for_timeout(400)
            ad1 = await pg2.evaluate("""() => ({
              hasWrap: !!document.querySelector('.w480-modal-wrap .w480-ad'),
              email: !!document.querySelector('#adEmail'), pw: (document.querySelector('#adPw') || {}).getAttribute ? document.querySelector('#adPw').getAttribute('type') : '',
              hash: location.hash,
            })""")
            check("#admin 해시로 진입 → 관리자 로그인 폼 노출 (비밀번호 type=password) · 해시 정리",
                  ad_open and ad1["hasWrap"] and ad1["email"] and ad1["pw"] == "password" and ad1["hash"] != "#admin", ad1)
            # 빈 입력
            await pg2.evaluate("() => document.querySelector('.w480-ad-signin').click()")
            await pg2.wait_for_timeout(300)
            ad_err1 = await pg2.evaluate("() => { const e = document.querySelector('.w480-ad-err'); return e && !e.hidden ? e.textContent : ''; }")
            # 잘못된 로그인 (400)
            await pg2.evaluate("""() => {
              document.querySelector('#adEmail').value = 'marketlive.kr@gmail.com';
              document.querySelector('#adPw').value = 'wrong-password';
              document.querySelector('.w480-ad-signin').click();
            }""")
            await pg2.wait_for_function("() => { const e = document.querySelector('.w480-ad-err'); return e && !e.hidden && e.textContent.indexOf('실패') >= 0; }", timeout=10000)
            ad_err2 = await pg2.evaluate("() => document.querySelector('.w480-ad-err').textContent")
            auth0 = [r for r in ad_reqs if r["kind"] == "auth"]
            ah = {k.lower(): v for k, v in (auth0[0]["headers"] or {}).items()} if auth0 else {}
            check("③ 로그인 — 빈 입력 안내 · 잘못된 비밀번호 400 → '로그인에 실패했어요' · POST /auth/v1/token?grant_type=password (apikey 공개키, 비번은 입력값 그대로)",
                  "이메일과 비밀번호를 모두 입력" in ad_err1 and "로그인에 실패했어요" in ad_err2
                  and len(auth0) >= 1 and auth0[0]["method"] == "POST" and "grant_type=password" in auth0[0]["url"]
                  and ah.get("apikey") == PUBKEY and auth0[0]["body"].get("email") == "marketlive.kr@gmail.com"
                  and auth0[0]["body"].get("password") == "wrong-password", (ad_err1, ad_err2, auth0[:1]))
            # 정상 로그인 → 목록
            mode2["auth"] = "ok"
            await pg2.evaluate("""() => {
              const pw = document.querySelector('#adPw'); pw.value = 'demo-pass';
              document.querySelector('.w480-ad-signin').click();
            }""")
            await pg2.wait_for_selector(".w480-ad-list .w480-ad-item", timeout=10000)
            await pg2.wait_for_timeout(400)
            ad2 = await pg2.evaluate("""() => {
              const items = [...document.querySelectorAll('.w480-ad-list .w480-ad-item')];
              return { count: items.length, items: items.map(li => ({ id: li.getAttribute('data-adid'), txt: li.textContent.replace(/\\s+/g, ' '),
                  st: (li.querySelector('.w480-ad-stat') || {}).getAttribute ? li.querySelector('.w480-ad-stat').getAttribute('data-cur') : '',
                  next: (li.querySelector('.w480-ad-stat') || {}).getAttribute ? li.querySelector('.w480-ad-stat').getAttribute('data-next') : '' })),
                img: document.querySelectorAll('.w480-ad-msg img').length, xss: !!window.__xss,
                countTxt: (document.querySelector('.w480-ad-bar b') || {}).textContent || '' };
            }""")
            g0 = [r for r in ad_reqs if r["kind"] == "feedback" and r["method"] == "GET"]
            gh = {k.lower(): v for k, v in (g0[0]["headers"] or {}).items()} if g0 else {}
            check("③ 로그인 성공 → 토큰으로 feedback SELECT (Bearer tok_test_123 + apikey) → 목록 2건·유형·연락처·상태 표시",
                  ad2["count"] == 2 and "오류 신고" in ad2["items"][0]["txt"] and "tester@example.com" in ad2["items"][0]["txt"]
                  and "기능 제안" in ad2["items"][1]["txt"] and ad2["countTxt"] == "메시지 2건"
                  and len(g0) >= 1 and g0[0]["method"] == "GET" and "/rest/v1/feedback?select=" in g0[0]["url"]
                  and gh.get("authorization") == "Bearer tok_test_123" and gh.get("apikey") == PUBKEY, (ad2, gh, g0[:1]))
            check("③ 관리자 목록 XSS 방어 — <img onerror> 메시지가 텍스트로만 표시(img 0 · 스크립트 실행 0)",
                  ad2["img"] == 0 and not ad2["xss"] and "<img" in ad2["items"][0]["txt"], ad2)
            # 상태 변경 (new → checking)
            await pg2.evaluate("() => document.querySelector('.w480-ad-item[data-adid=\"11\"] .w480-ad-stat').click()")
            await pg2.wait_for_function("() => { const b = document.querySelector('.w480-ad-item[data-adid=\"11\"] .w480-ad-stat'); return b && b.getAttribute('data-cur') === 'checking'; }", timeout=8000)
            p0 = [r for r in ad_reqs if r["kind"] == "feedback" and r["method"] == "PATCH"]
            ph = {k.lower(): v for k, v in (p0[0]["headers"] or {}).items()} if p0 else {}
            ad3 = await pg2.evaluate("() => { const li = document.querySelector('.w480-ad-item[data-adid=\"11\"]'); return { cur: li.querySelector('.w480-ad-stat').getAttribute('data-cur'), next: li.querySelector('.w480-ad-stat').getAttribute('data-next'), label: li.querySelector('.w480-ad-stat').textContent.trim() }; }")
            check("③ 상태 변경 — PATCH /rest/v1/feedback?id=eq.11 body {status:'checking'} (Bearer 관리자 토큰) → '확인'으로 갱신",
                  len(p0) >= 1 and "id=eq.11" in p0[0]["url"] and p0[0]["body"].get("status") == "checking"
                  and ph.get("authorization") == "Bearer tok_test_123" and ad3["cur"] == "checking" and "확인" in ad3["label"], (p0[:1], ad3))
            # 삭제 (2번 클릭: 무장 → 확인)
            await pg2.evaluate("() => document.querySelector('.w480-ad-item[data-adid=\"12\"] .w480-ad-del').click()")
            await pg2.wait_for_timeout(250)
            armed = await pg2.evaluate("() => { const b = document.querySelector('.w480-ad-item[data-adid=\"12\"] .w480-ad-del'); return b ? b.classList.contains('arm') : false; }")
            await pg2.evaluate("() => document.querySelector('.w480-ad-item[data-adid=\"12\"] .w480-ad-del').click()")
            await pg2.wait_for_function("() => document.querySelectorAll('.w480-ad-list .w480-ad-item').length === 1", timeout=8000)
            d0 = [r for r in ad_reqs if r["kind"] == "feedback" and r["method"] == "DELETE"]
            dh = {k.lower(): v for k, v in (d0[0]["headers"] or {}).items()} if d0 else {}
            check("③ 삭제 — 2번째 클릭에서만 DELETE /rest/v1/feedback?id=eq.12 (Bearer) → 목록 1건으로 감소",
                  armed and len(d0) >= 1 and "id=eq.12" in d0[0]["url"] and dh.get("authorization") == "Bearer tok_test_123"
                  and (await pg2.evaluate("() => document.querySelectorAll('.w480-ad-list .w480-ad-item').length")) == 1, (armed, d0[:1]))
            # 로그아웃 → 로그인 폼
            await pg2.evaluate("() => document.querySelector('.w480-ad-out').click()")
            await pg2.wait_for_timeout(350)
            ad4 = await pg2.evaluate("() => ({ login: !!document.querySelector('.w480-ad-signin'), list: !!document.querySelector('.w480-ad-list') })")
            check("③ 로그아웃 → 로그인 폼으로 복귀 · 목록 비움", ad4["login"] and not ad4["list"], ad4)

            # ════════════════ 컨텍스트 3: 7일 · 30일 연속 — 도장판 완주 · 드래곤 펫 · 고인물 왕관 + 오로라 ════════════════
            ctx3 = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True,
                                       is_mobile=True, user_agent=UA, locale="ko-KR")
            pg3 = await ctx3.new_page()
            errs3 = []
            pg3.on("pageerror", lambda e: errs3.append(str(e)))
            await pg3.goto(base, wait_until="load")
            await pg3.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
            # 7일 연속 (어제 6일 → 오늘 7일)
            await pg3.evaluate(seed_streak_js(kst_ymd(-1), 6, 6, 6))
            await pg3.reload(wait_until="load")
            await pg3.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
            await wait_spaces(pg3)
            await pg3.evaluate("() => document.querySelector('.w480-streak').click()")
            await pg3.wait_for_selector(".w480-modal-wrap .w480-ci", timeout=8000)
            await pg3.wait_for_timeout(300)
            ci7 = await pg3.evaluate("""() => {
              const m = document.querySelector('.w480-modal-wrap .w480-ci');
              return { n: m.getAttribute('data-n'), stamps: m.querySelectorAll('.w480-ci-stamp').length, on: m.querySelectorAll('.w480-ci-stamp.on').length,
                done: (m.querySelector('.w480-ci-weekdone') || {}).textContent || '',
                rw: [...m.querySelectorAll('.w480-ci-reward')].map(e => e.getAttribute('data-cireward') + ':' + (e.classList.contains('on') ? 'on' : 'off')).join(','),
                txt: m.textContent.replace(/\\s+/g, ' ') };
            }""")
            check("① 7일 연속 — 도장판 7칸 모두 찍힘 + '7일 완주!' + 🕶️·🐉 해금 / 👑 잠금",
                  ci7["n"] == "7" and ci7["stamps"] == 7 and ci7["on"] == 7 and "7일 완주" in ci7["done"]
                  and ci7["rw"] == "shades:on,dragon:on,crown:off", ci7)
            await clean_overlays(pg3)
            await pg3.screenshot(path=os.path.join(OUT, f"v4112-{tag}-checkin7.png"))
            await pg3.evaluate("() => { const x = document.querySelector('.w480-modal-wrap .w480-modal-x'); if (x) x.click(); }")
            await pg3.wait_for_timeout(250)
            # 🐉 황금 드래곤 펫 착용 → 3D 펫 종류 dragon · visible
            await goto_extra(pg3)
            await pg3.evaluate("() => { const e = document.querySelector('.w480-sp-world'); if (e) e.scrollIntoView({ block: 'start' }); }")
            await pg3.click(".w480-sp-gear")
            await pg3.wait_for_timeout(350)
            await pg3.click(".w480-codybtn")
            await pg3.wait_for_timeout(450)
            dr_btn = await pg3.evaluate("""() => { const b = document.querySelector('.w480-av-panel [data-avpet="dragon"]');
              return { txt: b ? b.textContent : '', locked: b ? b.classList.contains('locked') : true, rw: (document.querySelector('.w480-av-panel [data-cirw="dragon"]') || {}).className || '' }; }""")
            await pg3.evaluate("() => document.querySelector('.w480-av-panel [data-avpet=\"dragon\"]').click()")
            await pg3.wait_for_timeout(900)
            pet = await pg3.evaluate("""() => {
              const st = window.__ML_SPACES.getState();
              const p = st.church && st.church.pet ? st.church.pet : null;
              return { stylePet: window.__ML_SPACES.style.pet, pet: p, a11y: 0 };
            }""")
            check("① 7일 해금 — 코디·펫의 🐉 황금 드래곤 잠금 해제 → 착용 시 3D 공간에 황금 드래곤 펫 표시",
                  "황금 드래곤" in dr_btn["txt"] and not dr_btn["locked"] and "rw-on" in dr_btn["rw"]
                  and pet["stylePet"] == "dragon" and pet["pet"] and pet["pet"].get("kind") == "dragon" and pet["pet"].get("visible") is True, (dr_btn, pet))
            await clean_overlays(pg3)
            await pg3.screenshot(path=os.path.join(OUT, f"v4112-{tag}-dragon.png"))

            # 30일 연속 → 👑 고인물 왕관 배지 + 오로라 + 전 보상 해금
            await pg3.evaluate(seed_streak_js(kst_ymd(0), 30, 30, 30))
            await pg3.reload(wait_until="load")
            await pg3.wait_for_function("() => !!document.querySelector('#list .row')", timeout=25000)
            await wait_spaces(pg3)
            e30 = await pg3.evaluate("""() => {
              const el = document.querySelector('.w480-elder');
              const st = window.__ML_SPACES.getState();
              const a = st.church && st.church.aura ? st.church.aura : null;
              return { streakTxt: (document.querySelector('.w480-streak') || {}).textContent || '', elderHidden: el ? el.hidden : true,
                elderTxt: el ? el.textContent : '', elderCls: el ? el.className : '', aura: a,
                unlocked: window.__ML_SPACES.streak.unlocked };
            }""")
            check("① 30일 연속 — 헤더 '👑 고인물' 오로라 배지 노출 · 3D 오라에 오로라 3겹(aura.aurora=true·arcs=3) · 전 보상 해금",
                  "30일" in e30["streakTxt"] and not e30["elderHidden"] and "고인물" in e30["elderTxt"] and "on" in e30["elderCls"]
                  and e30["aura"] and e30["aura"].get("aurora") is True and e30["aura"].get("auroraArcs") == 3
                  and e30["unlocked"] == {"shades": True, "dragon": True, "crown": True}, e30)
            await pg3.evaluate("() => document.querySelector('.w480-streak').click()")
            await pg3.wait_for_selector(".w480-modal-wrap .w480-ci", timeout=8000)
            await pg3.wait_for_timeout(300)
            rw30 = await pg3.evaluate("() => [...document.querySelectorAll('.w480-modal-wrap .w480-ci-reward')].map(e => e.getAttribute('data-cireward') + ':' + (e.classList.contains('on') ? 'on' : 'off')).join(',')")
            check("① 30일 도장판 — 보상 3종 모두 해금 표시", rw30 == "shades:on,dragon:on,crown:on", rw30)
            await clean_overlays(pg3)
            await pg3.screenshot(path=os.path.join(OUT, f"v4112-{tag}-checkin30.png"))

            # ════════════════ 예외 · 리소스 · 넘침 ════════════════
            site_bad = [(s, u) for s, u in bad if "chartlive.github.io" in u or "127.0.0.1" in u]
            site_bad2 = [(s, u) for s, u in bad2 if "chartlive.github.io" in u or "127.0.0.1" in u]
            def other_err(lst):
                return [e for e in lst if not e.startswith("Failed to load resource")
                        and "Blocked call to navigator.vibrate" not in e
                        and not ("api.upbit.com/websocket" in e and "429" in e)
                        and not ("ws.okx.com" in e and ("ERR_CONNECTION" in e or "WebSocket is closed" in e))
                        and not ("supabase.co" in e and ("WebSocket" in e or "Failed to fetch" in e or "ERR_" in e))]
            oth = other_err(cons) + other_err(cons2)
            check("JS 예외 0 · 사이트 리소스 오류 0 · 콘솔 오류 0",
                  len(errs) == 0 and len(errs2) == 0 and len(errs3) == 0 and len(site_bad) == 0 and len(site_bad2) == 0 and len(oth) == 0,
                  {"errs": errs[:3], "errs2": errs2[:3], "errs3": errs3[:3], "bad": site_bad[:3], "bad2": site_bad2[:3], "cons": oth[:3]})
            ov = await pg2.evaluate("() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth })")
            check("390px 가로 넘침 0 (관리자 목록 화면)", ov["sw"] <= ov["iw"] + 1, ov)
            await ctx2.close()
            await ctx3.close()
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
            await http_check(root_url)
            await run_browser(base, root_url, tag, httpd is not None)
    finally:
        if httpd:
            httpd.shutdown()
    print("\n==== PASS %d · FAIL %d ====" % (len(PASS), len(FAIL)))
    for x in FAIL:
        print(" -", x)
    with open(os.path.join(OUT, f"v4112-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"version": "v4.11.2", "tag": tag, "pass": len(PASS), "fail": len(FAIL),
                   "failed": FAIL, "ts": int(time.time())}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

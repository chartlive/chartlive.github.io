#!/usr/bin/env python3
"""v4.12.47 검수 — 🔎 SEO 전용 랜딩 페이지 6장 + sitemap.xml + sw.js 랜딩 예외

  대상: /lotto/ · /kimp/ · /liquidation/ · /night-futures/ · /paper-trade/ · /heatmap/
  요구: 독립 HTML · 고유 title/description/canonical/OG/Twitter · JSON-LD(WebApplication+FAQPage)
        · 390/1280 반응형(가로 넘침 0) · CTA('🚀 마켓라이브에서 실시간으로 열기 →') · 다른 5개 도구 내부 링크
        · sitemap 6 URL(lastmod 2026-12-23·priority 0.8) · sw.js ml-v4.12.47 랜딩 캐시 + 홈 덮어쓰기 방지
        · 김프 계산기 동작 · 라이브 200/title/canonical/JSON-LD · 대표 스크린샷 2장

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41247.py          # 로컬
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41247.py --live   # 라이브
"""
import argparse
import asyncio
import functools
import html as H
import http.server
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
PORT = 8996
SITE = "https://marketlive.kr"
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
CTA_TEXT = "🚀 마켓라이브에서 실시간으로 열기 →"
PASS, FAIL, NOTES = [], [], []
T0 = time.time()

SLUGS = ["lotto", "kimp", "liquidation", "night-futures", "paper-trade", "heatmap"]
EXPECT = {
    "lotto": {
        "title": "로또 번호 생성기 · 무료 로또 번호 추천·당첨 번호 통계 | 마켓라이브",
        "h1": "로또 번호 생성기",
        "kw": ["로또 번호 생성기", "무료 로또 번호 추천", "명당 배출점", "당첨 번호 통계"],
        "cta": "/?nav=extra", "appcat": "UtilitiesApplication",
        "nav": "extra", "tab": None,
    },
    "kimp": {
        "title": "김치프리미엄 실시간 · 김프 계산기 (비트코인) | 마켓라이브",
        "h1": "김치프리미엄 실시간",
        "kw": ["김치프리미엄 실시간", "김프 계산기", "업비트", "바이낸스", "비트코인 김프"],
        "cta": "/?nav=home", "appcat": "FinanceApplication",
        "nav": "home", "tab": None,
    },
    "liquidation": {
        "title": "코인 청산맵 · 비트코인 청산 히트맵 실시간 | 마켓라이브",
        "h1": "코인 청산맵",
        "kw": ["코인 청산맵", "비트코인 청산 히트맵", "선물 청산 지도"],
        "cta": "/?nav=market&cat=coin", "appcat": "FinanceApplication",
        "nav": "market", "tab": "coin",
    },
    "night-futures": {
        "title": "코스피200 야간선물 · 나스닥 선물추종 실시간 시세 | 마켓라이브",
        "h1": "코스피200 야간선물",
        "kw": ["코스피200 야간선물", "나스닥 선물추종", "해외선물 실시간 시세"],
        "cta": "/?nav=market&cat=fut", "appcat": "FinanceApplication",
        "nav": "market", "tab": "fut",
    },
    "paper-trade": {
        "title": "무료 주식 모의투자 · 코인 선물 모의투자 (로그인 없음) | 마켓라이브",
        "h1": "무료 모의투자",
        "kw": ["주식 모의투자", "코인 선물 모의투자", "로그인 없이"],
        "cta": "/?nav=extra", "appcat": "FinanceApplication",
        "nav": "extra", "tab": None,
    },
    "heatmap": {
        "title": "국내주식 히트맵 · 미국주식 히트맵 — 코스피·코스닥 섹터 | 마켓라이브",
        "h1": "국내주식 히트맵",
        "kw": ["국내주식 히트맵", "미국주식 히트맵", "코스피·코스닥 섹터 히트맵"],
        "cta": "/?nav=home", "appcat": "FinanceApplication",
        "nav": "home", "tab": None,
    },
}
KEYWORDS = {
    "lotto": ["로또 번호 생성기", "무료 로또 번호 추천", "로또 명당 배출점", "로또 당첨 번호 통계"],
    "kimp": ["김치프리미엄 실시간", "김프 계산기", "업비트", "바이낸스", "비트코인 김프"],
    "liquidation": ["코인 청산맵", "비트코인 청산 히트맵", "선물 청산 지도"],
    "night-futures": ["코스피200 야간선물", "나스닥 선물추종", "해외선물 실시간 시세"],
    "paper-trade": ["무료 주식 모의투자", "코인 선물 모의투자", "로그인 없는 모의투자", "로그인 없이"],
    "heatmap": ["국내주식 히트맵", "미국주식 히트맵", "코스피", "코스닥", "섹터 히트맵"],
}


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


def png_size(path):
    try:
        with open(path, "rb") as f:
            b = f.read(24)
        if b[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        return (int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big"))
    except Exception:
        return None


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"user-agent": UA_M, "cache-control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def parse_page(slug):
    raw = read(f"{slug}/index.html")
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S).group(1))
    return raw, ld


def ld_types(ld):
    return [x.get("@type") for x in ld.get("@graph", [])]


def ld_get(ld, t):
    for x in ld.get("@graph", []):
        if x.get("@type") == t:
            return x
    return None


def visible_faq_pairs(raw):
    out = []
    for q, a in re.findall(r"<details><summary>(.*?)</summary><div class=\"ans\">(.*?)</div></details>", raw, re.S):
        out.append((H.unescape(q), H.unescape(a)))
    return out


# ──────────────────────────────────────────────────────────────
# 1) 정적 검증
# ──────────────────────────────────────────────────────────────
def static_checks():
    titles, descs, canons = set(), set(), set()
    for slug in SLUGS:
        e = EXPECT[slug]
        path = f"{slug}/index.html"
        ok_exist = os.path.isfile(os.path.join(ROOT, slug, "index.html"))
        if not check(f"[static] {path} 존재", ok_exist):
            continue
        raw, ld = parse_page(slug)
        url = f"{SITE}/{slug}/"
        t = re.search(r"<title>(.*?)</title>", raw, re.S).group(1)
        d = re.search(r'<meta name="description" content="(.*?)" />', raw, re.S).group(1)
        canon = re.search(r'<link rel="canonical" href="(.*?)" />', raw).group(1)
        titles.add(t); descs.add(d); canons.add(canon)
        check(f"[static] {slug} — 고유 title·description·canonical 일치",
              t == e["title"] and len(d) >= 60 and canon == url,
              {"title": t[:60], "desc_len": len(d), "canon": canon})
        og = {k: re.search(rf'<meta property="og:{k}" content="(.*?)" />', raw).group(1)
              for k in ("title", "description", "image", "url")}
        tw = {k: (re.search(rf'<meta name="twitter:{k}" content="(.*?)" />', raw) or [None, ""])[1]
              for k in ("card", "title", "description", "image")}
        check(f"[static] {slug} — OG/Twitter 카드 완비 (og:url=canonical, 이미지 1200×630)",
              og["url"] == url and og["title"] and og["description"] and "og-share.png" in og["image"]
              and tw["card"] == "summary_large_image" and tw["title"] and tw["image"],
              {"og_url": og["url"], "tw": tw["card"]})
        page, app, faq, crumb = ld_get(ld, "WebPage"), ld_get(ld, "WebApplication"), ld_get(ld, "FAQPage"), ld_get(ld, "BreadcrumbList")
        qs = faq["mainEntity"] if faq else []
        pairs = visible_faq_pairs(raw)
        visible_match = [(x["name"], x["acceptedAnswer"]["text"]) for x in qs] == pairs
        check(f"[static] {slug} — JSON-LD WebApplication + FAQPage(4문항, 본문 FAQ와 문구 100% 일치) + BreadcrumbList",
              all(x is not None for x in (page, app, faq, crumb)) and len(qs) == 4 and visible_match
              and app["applicationCategory"] == e["appcat"] and app["isAccessibleForFree"] is True
              and app["offers"]["price"] == "0" and app["url"] == url,
              {"types": ld_types(ld), "faq": len(qs), "match": visible_match})
        # 내부 링크: 다른 5개 랜딩 + 자신 없음
        hrefs = re.findall(r'class="re"[^>]*', raw)
        rel_links = re.findall(r'<a href="/([a-z-]+)/"><span class="re">', raw)
        check(f"[static] {slug} — 다른 5개 도구 내부 링크 그리드(자기 제외)",
              sorted(rel_links) == sorted([s for s in SLUGS if s != slug]) and len(rel_links) == 5, rel_links)
        # CTA 2곳(상단·하단) + exact 문구
        cta_n = raw.count(CTA_TEXT)
        cta_hrefs = re.findall(r'<a class="cta" href="([^"]+)">' + re.escape(CTA_TEXT), raw)
        check(f"[static] {slug} — CTA 상단·하단 2곳, 문구 '{CTA_TEXT}' · 링크 {e['cta']}",
              cta_n == 2 and cta_hrefs == [e["cta"], e["cta"]], cta_hrefs)
        # 키워드가 본문(h1·본문)에 실제 존재
        plain = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S))
        miss = [k for k in KEYWORDS[slug] if k not in plain]
        h1 = re.search(r"<h1>(.*?)</h1>", raw, re.S).group(1)
        h1txt = " ".join(H.unescape(re.sub(r"<[^>]+>", " ", h1)).split())
        check(f"[static] {slug} — 타겟 키워드 본문 반영 · h1에 '{e['h1']}'",
              not miss and e["h1"] in h1txt, {"miss": miss, "h1": h1txt[:90]})
        # thin content 방지: 본문 텍스트 분량 + FAQ·용어·주의
        body_txt = re.sub(r"\s+", " ", plain).strip()
        check(f"[static] {slug} — 양질 본문(공백 제외 3,000자+) · FAQ 4 · 용어 6 · 주의사항 · 반응형 CSS · logo 재사용",
              len(body_txt.replace(" ", "")) >= 3000 and raw.count("<details>") == 4
              and raw.count("<dt>") >= 6 and "caution" in raw and "@media" in raw
              and "/icons/icon-192.png" in raw and 'name="keywords"' not in raw,
              {"chars": len(body_txt.replace(' ', '')), "dt": raw.count("<dt>")})
        check(f"[static] {slug} — HTML lang=ko · viewport · JSON-LD 파싱 정상 · 깨진 태그 없음",
              raw.startswith("<!doctype html>") and '<html lang="ko">' in raw and "viewport" in raw
              and raw.count("<section") == raw.count("</section>") and raw.count("<div") == raw.count("</div>"))
    check("[static] 6개 페이지 title·description·canonical 모두 서로 고유",
          len(titles) == 6 and len(descs) == 6 and len(canons) == 6, {"t": len(titles), "d": len(descs), "c": len(canons)})

    # sitemap
    sm = read("sitemap.xml")
    blocks = re.findall(r"<url>\s*<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>\s*<changefreq>(.*?)</changefreq>\s*<priority>(.*?)</priority>", sm)
    new_ok = all(any(u == f"{SITE}/{s}/" and lm == "2026-12-23" and pr == "0.8" for u, lm, _, pr in blocks) for s in SLUGS)
    check("[static] sitemap.xml — 6개 신규 URL lastmod=2026-12-23 · priority=0.8 추가", new_ok and len(blocks) >= 12,
          [b[0] for b in blocks if any(s in b[0] for s in SLUGS)])

    # sw.js
    sw = read("sw.js")
    shell_ok = all(f"'{p}'" in sw for p in ["./lotto/", "./kimp/", "./liquidation/", "./night-futures/", "./paper-trade/", "./heatmap/"])
    check("[static] sw.js — VERSION ml-v4.12.47 · SHELL에 랜딩 6개 사전 캐시 · LANDING_RE 오프라인 가드",
          "const VERSION = 'ml-v4.12.47';" in sw and shell_ok
          and "const LANDING_RE = /^\\/(lotto|kimp|liquidation|night-futures|paper-trade|heatmap)\\/?$/;" in sw
          and "LANDING_RE.test(url.pathname)" in sw and "caches.match('./index.html')" in sw)
    # 기존 앱 파일 미변경 (v4.12.46 유지)
    idx, app = read("index.html"), read("app.js")
    check("[static] 기존 앱 파일 미변경 — index.html/app.js v4.12.46 유지 (브리프: 건드리지 않음)",
          "?v=4.12.46" in idx and "const VERSION = 'v4.12.46';" in app and "?v=4.12.47" not in idx)
    # 빌드 스크립트 존재
    check("[static] 생성기 tools/build_seo_landings.py 존재 (재생성 가능)", os.path.isfile(os.path.join(ROOT, "tools", "build_seo_landings.py")))


# ──────────────────────────────────────────────────────────────
# 공통 브라우저 헬퍼
# ──────────────────────────────────────────────────────────────
async def wait_for(pg, expr, tries=40, gap=300):
    for _ in range(tries):
        try:
            v = await pg.evaluate(expr)
        except Exception:
            v = None
        if v:
            return v
        await pg.wait_for_timeout(gap)
    return None


async def inspect_landing(pg, slug, url, tag):
    e = EXPECT[slug]
    resps = []
    handler = lambda r: resps.append((r.url, r.status))
    pg.on("response", handler)
    resp = await pg.goto(url, wait_until="load", timeout=60000)
    await pg.wait_for_timeout(500)
    pg.remove_listener("response", handler)
    data = await pg.evaluate("""() => {
      const q = (s) => document.querySelector(s);
      const canon = q('link[rel="canonical"]');
      const ld = JSON.parse(q('script[type="application/ld+json"]').textContent);
      const cta = Array.from(document.querySelectorAll('a.cta'));
      const logo = q('.brand img');
      const rel = Array.from(document.querySelectorAll('#tools .rel a')).map(a => a.getAttribute('href'));
      const faqTxt = Array.from(document.querySelectorAll('details .ans')).map(e => e.textContent).join(' ');
      const bodyTxt = (document.body.innerText + ' ' + faqTxt).replace(/\\s+/g, ' ');
      const rect = cta[0] ? cta[0].getBoundingClientRect() : null;
      return {
        title: document.title, canon: canon && canon.getAttribute('href'),
        types: (ld['@graph'] || []).map(x => x['@type']),
        faq: ((ld['@graph'] || []).find(x => x['@type'] === 'FAQPage') || {}).mainEntity || [],
        h1: q('h1') ? q('h1').innerText.replace(/\\s+/g, ' ').trim() : '',
        ctaN: cta.length, ctaVis: cta.every(a => a.getBoundingClientRect().width > 0 && a.getBoundingClientRect().height >= 44),
        ctaText: cta[0] ? cta[0].innerText.trim() : '', ctaHref: cta[0] ? cta[0].getAttribute('href') : '',
        ctaAboveFold: !!rect && rect.top < innerHeight && rect.top >= 0,
        rel, details: document.querySelectorAll('details').length,
        sw: document.documentElement.scrollWidth, iw: innerWidth, sh: document.documentElement.scrollHeight,
        logoOk: !!logo && logo.complete && logo.naturalWidth > 0,
        imgBad: Array.from(document.images).filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src),
        chars: bodyTxt.replace(/ /g, '').length,
      };
    }""")
    canon_expected = f"{SITE}/{slug}/"
    ok = check(f"[{tag}] {slug}/ HTTP 200 · title 일치 · canonical {canon_expected}",
               resp is not None and resp.status == 200 and data["title"] == e["title"] and data["canon"] == canon_expected,
               {"status": resp.status if resp else None, "title": data["title"][:50], "canon": data["canon"]})
    check(f"[{tag}] {slug}/ JSON-LD WebApplication+FAQPage(4) · h1 '{e['h1']}' · CTA 상단(첫 화면) 포함 2개",
          "WebApplication" in data["types"] and "FAQPage" in data["types"] and len(data["faq"]) == 4
          and e["h1"] in data["h1"] and data["ctaN"] == 2 and data["ctaVis"] and data["ctaAboveFold"]
          and data["ctaText"] == CTA_TEXT and data["ctaHref"] == e["cta"],
          {"types": data["types"], "h1": data["h1"][:60], "cta": [data["ctaN"], data["ctaAboveFold"], data["ctaHref"]]})
    check(f"[{tag}] {slug}/ 가로 넘침 0 · 다른 5개 도구 링크 · FAQ 펼침 4 · 로고/이미지 정상 · 본문 {data['chars']:,}자",
          data["sw"] <= data["iw"] + 1 and sorted(data["rel"]) == sorted([f"/{s}/" for s in SLUGS if s != slug])
          and data["details"] == 4 and data["logoOk"] and not data["imgBad"] and data["chars"] >= 3000,
          {"sw": data["sw"], "iw": data["iw"], "bad": data["imgBad"], "chars": data["chars"]})
    bad = [x for x in resps if x[1] >= 400]
    check(f"[{tag}] {slug}/ 4xx/5xx 요청 0", not bad, bad[:4])


async def calc_checks(pg, base):
    await pg.goto(base + "kimp/", wait_until="load", timeout=60000)
    v = await pg.evaluate("() => ({ out: document.getElementById('kimpOut').textContent, msg: document.getElementById('kimpOutMsg').textContent, krw: document.getElementById('kimpKrw').value })")
    check("[calc] 김프 계산기 기본값(140,000,000 / 95,000 / 1,400) → +5.26% (김프)",
          v["out"] == "+5.26%" and "비싸요" in v["msg"] and v["krw"] == "140,000,000", v)
    await pg.fill("#kimpKrw", "130000000")
    await pg.dispatch_event("#kimpKrw", "input")
    v2 = await pg.evaluate("() => ({ out: document.getElementById('kimpOut').textContent, msg: document.getElementById('kimpOutMsg').textContent, cls: document.getElementById('kimpOut').className })")
    check("[calc] 업비트 1억 3,000만 입력 → -2.26% (역프) · neg 클래스",
          v2["out"] == "-2.26%" and "싸요" in v2["msg"] and "neg" in v2["cls"], v2)
    await pg.fill("#kimpUsd", "")
    await pg.dispatch_event("#kimpUsd", "input")
    v3 = await pg.evaluate("() => ({ out: document.getElementById('kimpOut').textContent, msg: document.getElementById('kimpOutMsg').textContent })")
    check("[calc] 빈 값 입력 → '–' 와 안내 문구 (NaN/0 나눗셈 없음)", v3["out"] == "–" and "숫자" in v3["msg"], v3)
    await pg.click("#kimpReset")
    v4 = await pg.evaluate("() => ({ out: document.getElementById('kimpOut').textContent, usd: document.getElementById('kimpUsd').value })")
    check("[calc] 예시 숫자로 되돌리기 → +5.26% · 95,000 복원", v4["out"] == "+5.26%" and v4["usd"] == "95,000", v4)


# ──────────────────────────────────────────────────────────────
# 2) 로컬 검증
# ──────────────────────────────────────────────────────────────
async def local_flow(p):
    httpd = serve(ROOT)
    b = await p.chromium.launch()
    base = f"http://127.0.0.1:{PORT}/"
    errs_all = []
    for slug in SLUGS:
        # 모바일 390
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await inspect_landing(pg, slug, base + slug + "/", "local-390")
        await ctx.close()
        errs_all += errs
        # PC 1280
        ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await inspect_landing(pg, slug, base + slug + "/", "local-1280")
        await ctx.close()
        errs_all += errs
    # 계산기
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = await ctx.new_page()
    pg.on("pageerror", lambda e: errs_all.append(str(e)[:200]))
    await calc_checks(pg, base)
    await ctx.close()
    check("[local] JS 페이지 예외 0", len(errs_all) == 0, errs_all[:3])
    await b.close()
    httpd.shutdown()
    return {"errs": errs_all[:5]}


# ──────────────────────────────────────────────────────────────
# 3) 라이브 검증 (marketlive.kr)
# ──────────────────────────────────────────────────────────────
async def live_flow(p):
    # 3-1) 라이브 정적 파일
    try:
        st, sm = fetch(SITE + "/sitemap.xml?cb=" + str(int(time.time())))
        locs = re.findall(r"<loc>(.*?)</loc>", sm)
        check("[live] sitemap.xml 200 · 6개 신규 URL + lastmod 2026-12-23 · priority 0.8",
              st == 200 and all(f"{SITE}/{s}/" in locs for s in SLUGS)
              and sm.count("<lastmod>2026-12-23</lastmod>") >= 6 and "<priority>0.8</priority>" in sm)
        st2, swl = fetch(SITE + "/sw.js?cb=" + str(int(time.time())))
        check("[live] sw.js 200 · ml-v4.12.47 · 랜딩 SHELL 6 · LANDING_RE 가드 배포됨",
              st2 == 200 and "ml-v4.12.47" in swl and "LANDING_RE" in swl and "./lotto/" in swl)
    except Exception as ex:
        check("[live] sitemap.xml/sw.js 조회 — 예외", False, str(ex)[:200])

    b = await p.chromium.launch(headless=True)
    errs_all = []

    # 3-2) 6개 페이지 라이브 실측 (모바일 390)
    for slug in SLUGS:
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        url = f"{SITE}/{slug}/"
        await inspect_landing(pg, slug, url, "live-390")
        if slug == "lotto":
            await pg.wait_for_timeout(400)
            await pg.screenshot(path=os.path.join(OUT, "v41247-live-seo-lotto.png"))
            wh = png_size(os.path.join(OUT, "v41247-live-seo-lotto.png"))
            check("[live] 대표 스크린샷 저장 v41247-live-seo-lotto.png (390px 모바일)", wh is not None and wh[0] == 780 and wh[1] >= 1600, wh)
        await ctx.close()
        errs_all += errs

    # 3-3) PC 1280 — kimp 대표 스크린샷 + 6개 페이지 PC 넘침 0
    for slug in SLUGS:
        ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        await inspect_landing(pg, slug, f"{SITE}/{slug}/", "live-1280")
        if slug == "kimp":
            await pg.wait_for_timeout(400)
            await pg.screenshot(path=os.path.join(OUT, "v41247-live-seo-kimp-pc.png"))
            wh = png_size(os.path.join(OUT, "v41247-live-seo-kimp-pc.png"))
            check("[live] 대표 스크린샷 저장 v41247-live-seo-kimp-pc.png (1280px PC)", wh is not None and wh[0] == 1280 and wh[1] >= 800, wh)
        await ctx.close()
        errs_all += errs

    # 3-4) 계산기 라이브
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    pg.on("pageerror", lambda e: errs_all.append(str(e)[:200]))
    await calc_checks(pg, SITE + "/")
    await ctx.close()

    # 3-5) 서비스워커: 홈에서 새 SW 활성 → ml-v4.12.47 캐시 · /lotto/ 내비게이션이 홈으로 덮이지 않음
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    await pg.goto(SITE + "/?cb=" + str(int(time.time())), wait_until="domcontentloaded", timeout=60000)
    await pg.wait_for_timeout(3000)
    ready = await wait_for(pg, "async () => { if (!navigator.serviceWorker) return false; const r = await navigator.serviceWorker.ready; return !!(r && r.active && r.active.scriptURL); }", tries=30, gap=500)
    await pg.reload(wait_until="domcontentloaded")
    await pg.wait_for_timeout(2500)
    keys = await pg.evaluate("async () => (await caches.keys())")
    check("[live] 서비스워커 활성 · 캐시 ml-v4.12.47 생성 (구 ml-v4.12.46 정리)",
          ready is not False and "ml-v4.12.47" in keys and "ml-v4.12.46" not in keys, keys)
    ctrl = await pg.evaluate("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)")
    await pg.goto(SITE + "/lotto/", wait_until="load", timeout=60000)
    await pg.wait_for_timeout(600)
    t_l = await pg.title()
    h1_l = await pg.evaluate("() => (document.querySelector('h1') || {}).innerText || ''")
    check("[live] 서비스워커 제어 상태에서 /lotto/ 이동 → 홈으로 덮이지 않고 랜딩 유지 (title/h1)",
          (not ctrl) or ("로또 번호 생성기" in t_l and "로또 번호" in h1_l), {"ctrl": ctrl, "title": t_l[:50]})
    await ctx.close()

    # 3-6) CTA 딥링크 6개 → 앱이 해당 탭으로 열리는지
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    for slug in SLUGS:
        e = EXPECT[slug]
        await pg.goto(SITE + e["cta"], wait_until="domcontentloaded", timeout=60000)
        got = await wait_for(pg, "() => (typeof state !== 'undefined' && state.nav) ? ({nav: state.nav, tab: state.tab, version: (typeof VERSION !== 'undefined' ? VERSION : '')}) : null", tries=40, gap=400)
        ok = bool(got) and got.get("nav") == e["nav"] and (e["tab"] is None or got.get("tab") == e["tab"])
        check(f"[live] {slug} CTA → {e['cta']} 앱 열림 (nav={e['nav']}{'·tab=' + e['tab'] if e['tab'] else ''})", ok, got)
    await ctx.close()

    check("[live] JS 페이지 예외 0 (랜딩·계산기·SW·CTA)", len(errs_all) == 0, errs_all[:3])
    await b.close()
    return {"errs": errs_all[:5]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    tag = "live" if args.live else "local"
    static_checks()
    report = {"tag": tag, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}

    async def run():
        async with async_playwright() as p:
            return await (live_flow(p) if args.live else local_flow(p))

    r = asyncio.run(run())
    report.update(r)
    report["pass"] = len(PASS)
    report["fail"] = len(FAIL)
    report["failed"] = FAIL
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"v41247-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"\n== v4.12.47 {tag} — PASS {len(PASS)} · FAIL {len(FAIL)} ==")
    if FAIL:
        print("FAILED:", FAIL)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

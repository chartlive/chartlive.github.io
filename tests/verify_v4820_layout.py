#!/usr/bin/env python3
"""v4.8.20 검수 — 🧩 시장 심리 홈 이동 · 하단 탭 6칸(기타·설정) 개편 · 카톡 OG 배너 캐시 버스터.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4820_layout.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v4820_layout.py          # 라이브

검수 항목
  1) 버전 — app.js v4.8.20 · index.html ?v=4.8.20 · sw.js ml-v4.8.20 · manifest ?v=4.8.20
  2) 하단 탭바 6칸 — 홈 · 시장 · 캘린더 · 뉴스 · 기타(extra) · 설정(tools) — 390×844 에서
     6칸 균등(65px) · 라벨 줄바꿈/말줄임/넘침 0 (ko/en/zh/ja 4개국어)
  3) 시장 심리 홈 이동 — #fngBox·#vixBox 가 #view-home 안에 있고 #view-tools 안에는 없음,
     홈에서 공포·탕욕 게이지 · VIX 값 렌더링
  4) 설정 탭 — 중요 설정 순서(언어 → 알림 설정 → 표시 설정 → 자동 갱신 → 관심종목 → 탭 순서 →
     앱으로 설치 → 데이터 출처 → 안내), 알림 설정 버튼이 알림 모달 열기, 시장 심리 없음
  5) 기타 탭 — 부가 도구(물타기·평단가 계산기 + 60초 단타 챌린지) · 주요 경제 일정 · 내 포트폴리오 ·
     단톡방 공유 문구 복사
  6) OG 배너 캐시 버스터 — index.html og:image · twitter:image · JSON-LD image 와
     worker/index.js SHARE_FALLBACK_IMG = https://chartlive.github.io/og-banner.png?v=4820
  7) 브라우저 — JS 예외 0 · 콘솔 오류 0(사이트) · 실패 요청 0 · 라이브 SW 캐시 ml-v4.8.20
"""
import argparse, asyncio, functools, http.server, json, os, re, socketserver, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://chartlive.github.io/"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
PASS, FAIL = [], []
T0 = time.time()
R = {}

SET_ORDER = ["언어", "알림 설정", "표시 설정", "자동 갱신", "관심종목", "탭 순서", "앱으로 설치", "데이터 출처", "안내"]
TAB_KO = ["홈", "시장", "캘린더", "뉴스", "기타", "설정"]
TAB_NAV = ["home", "market", "calendar", "news", "extra", "tools"]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)[:280]) if detail != "" else ""))
    return ok


def static_checks():
    app_js = open(os.path.join(ROOT, "app.js"), encoding="utf-8").read()
    idx = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    sw = open(os.path.join(ROOT, "sw.js"), encoding="utf-8").read()
    wk = open(os.path.join(ROOT, "worker", "index.js"), encoding="utf-8").read()
    i18n = open(os.path.join(ROOT, "i18n-data.js"), encoding="utf-8").read()
    man = json.load(open(os.path.join(ROOT, "manifest.webmanifest"), encoding="utf-8"))

    check("app.js VERSION v4.8.20", "const VERSION = 'v4.8.20';" in app_js, "")
    check("index.html ?v=4.8.20 · 옛 ?v=4.8.19 없음",
          "app.js?v=4.8.20" in idx and "?v=4.8.19" not in idx, f"v4.8.20 x{idx.count('?v=4.8.20')}")
    check("sw.js VERSION ml-v4.8.20 · 변경 주석", "const VERSION = 'ml-v4.8.20';" in sw and "v4.8.20:" in sw, "")
    icons = man.get("icons", [])
    check("manifest icons[].src ?v=4.8.20 (3종)",
          len(icons) == 3 and all(i["src"].endswith(".png?v=4.8.20") for i in icons), [i["src"] for i in icons])

    # 하단 탭바 6칸 (주석 제거 후 검사 — 주석의 data-nav 안내 문구 제외)
    idx_nc = re.sub(r"<!--.*?-->", "", idx, flags=re.S)
    tabhtml = idx_nc.split('<nav class="tabbar"')[1].split("</nav>")[0]
    check("index.html 탭바 data-nav 순서 home·market·calendar·news·extra·tools",
          re.findall(r'data-nav="(\w+)"', tabhtml) == TAB_NAV,
          re.findall(r'data-nav="(\w+)"', tabhtml))
    check("index.html 탭 라벨 홈·시장·캘린더·뉴스·기타·설정 (도구 라벨 없음)",
          [s.strip() for s in re.findall(r"<span>([^<]+)</span>", tabhtml)] == TAB_KO
          and "<span>도구</span>" not in tabhtml,
          re.findall(r"<span>([^<]+)</span>", tabhtml))

    # 시장 심리 위치
    home_html = idx.split('<section class="view" id="view-home"')[1].split('<section class="view" id="view-market"')[0]
    tools_html = idx.split('<section class="view" id="view-tools"')[1].split("</main>")[0]
    extra_html = idx.split('<section class="view" id="view-extra"')[1].split('<section class="view" id="view-tools"')[0]
    check("시장 심리(#fngBox·#vixBox)가 홈(#view-home) 안에 있음",
          'id="fngBox"' in home_html and 'id="vixBox"' in home_html and "시장 심리" in home_html, "")
    check("#view-tools 안에 fngBox·vixBox·시장 심리 카드 없음",
          'id="fngBox"' not in tools_html and 'id="vixBox"' not in tools_html
          and '<h2 class="card-h">시장 심리</h2>' not in tools_html, "")
    check("홈 시장 심리는 글로벌 마켓(qgrid) 뒤 · 매매동향(hTrendSec) 앞",
          home_html.index("hQuick") < home_html.index("hSentSec") < home_html.index("hTrendSec"), "")
    check("기타(#view-extra)에 부가 도구 슬롯·경제 일정·포트폴리오·공유·단타/계산기",
          all(k in extra_html for k in ('id="v480ToolsSlot"', 'id="calList"', 'id="pfSum"', 'id="copyBtn"', 'id="calOpen"')), "")
    check("설정(#view-tools)에 알림 설정 카드(#alertSetBtn)·언어·표시·갱신·관심종목·탭 순서·설치·출처·안내",
          all(k in tools_html for k in ('id="alertSetBtn"', 'id="langChips"', 'data-seg="theme"', 'id="refreshOpts"',
                                        'id="resetWatch"', 'id="catOrder"', 'id="installCard"', 'id="verLine"',
                                        'id="privacyBtn"', 'id="disclaimerBtn"')), "")
    check("설정 카드 순서 = " + " → ".join(SET_ORDER),
          re.findall(r'<h2 class="card-h">([^<]+)</h2>', tools_html) == SET_ORDER,
          re.findall(r'<h2 class="card-h">([^<]+)</h2>', tools_html))

    # OG 배너 캐시 버스터
    OG = "https://chartlive.github.io/og-banner.png?v=4820"
    check("index.html og:image · twitter:image · JSON-LD image = og-banner.png?v=4820",
          f'<meta property="og:image" content="{OG}"' in idx
          and f'<meta name="twitter:image" content="{OG}"' in idx
          and f'"image": "{OG}"' in idx, "")
    check("worker/index.js SHARE_FALLBACK_IMG = og-banner.png?v=4820",
          f"const SHARE_FALLBACK_IMG = '{OG}';" in wk, "")

    # i18n 사전 4개국어
    check("i18n-data.js ['설정','Settings','设置','設定']", "['설정', 'Settings', '设置', '設定']" in i18n, "")
    check("i18n-data.js ['기타','Others','其他','その他']", "['기타', 'Others', '其他', 'その他']" in i18n, "")
    check("i18n-data.js 새 설정 문구 4개국어 (알림 설정·알림 설정 열기)",
          "['알림 설정', 'Alert settings', '通知设置', '通知設定']" in i18n
          and "['알림 설정 열기', 'Open alert settings', '打开通知设置', '通知設定を開く']" in i18n, "")


async def run_browser(url, tag, live):
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        for mode, vp, dsf, ua in (
            ("m", {"width": 390, "height": 844}, 3, UA),
            ("d", {"width": 1440, "height": 900}, 1, None),
        ):
            kw = dict(viewport=vp, device_scale_factor=dsf, locale="ko-KR")
            if ua:
                kw["user_agent"] = ua
            ctx = await br.new_context(**kw)
            pg = await ctx.new_page()
            errs, perr, failed, bad = [], [], [], []
            pg.on("console", lambda m: errs.append((m.text, (m.location or {}).get("url", ""))) if m.type == "error" else None)
            pg.on("pageerror", lambda e: perr.append(str(e)))
            pg.on("requestfailed", lambda r: failed.append(f"{r.url} :: {r.failure}"))
            pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
            await pg.goto(url, wait_until="domcontentloaded", timeout=45000)
            await pg.wait_for_timeout(3500)
            try:
                await pg.wait_for_function("window.ML && document.querySelector('#tabbar button') && window.ML_V480", timeout=15000)
            except Exception:
                pass
            await pg.wait_for_timeout(1500)

            info = await pg.evaluate("""() => {
              const tabs = [...document.querySelectorAll('#tabbar button')].map((b) => {
                const r = b.getBoundingClientRect();
                const sp = b.querySelector('span');
                const sr = sp ? sp.getBoundingClientRect() : null;
                const cs = sp ? getComputedStyle(sp) : null;
                return { nav: b.dataset.nav, text: sp ? sp.textContent.trim() : '', w: r.width, h: r.height,
                  x: r.x, y: r.y, sw: sp ? sp.scrollWidth : 0, cw: sp ? sp.clientWidth : 0,
                  spanH: sr ? sr.height : 0, fs: cs ? cs.fontSize : '', lh: cs ? cs.lineHeight : '' };
              });
              const home = document.querySelector('#view-home');
              const fng = document.querySelector('#fngBox');
              const vix = document.querySelector('#vixBox');
              const order = [...home.querySelectorAll('.hm-sec')].map((s) => s.id || '');
              const tabbar = document.querySelector('#tabbar');
              const tr = tabbar.getBoundingClientRect();
              return {
                nav: window.__ml && window.__ml.nav, ver: window.__ml ? null : null,
                tabs, tabbarX: tr.x, tabbarW: tr.width, tabbarH: tr.height,
                homeHidden: home.hidden,
                fngInHome: !!(fng && home.contains(fng)), vixInHome: !!(vix && home.contains(vix)),
                fngHasGauge: !!(fng && fng.querySelector('svg.gauge')), fngText: fng ? fng.innerText.replace(/\\s+/g, ' ').slice(0, 90) : '',
                vixText: vix ? vix.innerText.replace(/\\s+/g, ' ').slice(0, 90) : '',
                vixNum: (() => { const b = vix && vix.querySelector('.vix-val b'); return b ? b.textContent.trim() : ''; })(),
                order, hdrH: document.querySelector('.hdr')?.getBoundingClientRect().height,
                docLang: document.documentElement.lang,
              };
            }""")
            R[f"{tag}_{mode}"] = info

            # 하단 탭바 6칸
            tabs = info["tabs"]
            check(f"[{tag}·{mode}] 하단 탭바 6칸 — data-nav {TAB_NAV}", [t["nav"] for t in tabs] == TAB_NAV, [t["nav"] for t in tabs])
            check(f"[{tag}·{mode}] 탭 라벨 ko = 홈·시장·캘린더·뉴스·기타·설정",
                  [t["text"] for t in tabs] == TAB_KO, [t["text"] for t in tabs])
            exp_w = info["tabbarW"] / 6.0
            check(f"[{tag}·{mode}] 6칸 균등 폭 (탭바 {info['tabbarW']}px → 칸당 {exp_w:.1f}px)",
                  all(abs(t["w"] - exp_w) < 1.0 for t in tabs) and all(t["w"] >= 60 for t in tabs),
                  [round(t["w"], 1) for t in tabs])
            check(f"[{tag}·{mode}] 6칸 라벨 잘림·넘침 0 (scrollWidth ≤ clientWidth)",
                  all(t["sw"] <= t["cw"] for t in tabs), [(t["text"], t["sw"], t["cw"]) for t in tabs])
            check(f"[{tag}·{mode}] 6칸 라벨 한 줄 (줄바꿈 없음)",
                  all(0 < t["spanH"] <= 18 for t in tabs), [(t["text"], round(t["spanH"], 1)) for t in tabs])
            check(f"[{tag}·{mode}] 6칸 탭바가 화면 안에 (x 합·겹침 0)",
                  tabs[0]["x"] >= info["tabbarX"] - 0.5
                  and tabs[-1]["x"] + tabs[-1]["w"] <= info["tabbarX"] + info["tabbarW"] + 0.5
                  and all(tabs[i]["x"] + tabs[i]["w"] <= tabs[i + 1]["x"] + 0.5 for i in range(5)),
                  [(round(t["x"], 1), round(t["w"], 1)) for t in tabs])

            # 홈 — 시장 심리
            check(f"[{tag}·{mode}] 홈(#view-home) 표시 · 시장 심리 #fngBox·#vixBox 가 홈 안에",
                  info["homeHidden"] is False and info["fngInHome"] and info["vixInHome"], "")
            check(f"[{tag}·{mode}] 홈 시장 심리 렌더 — 공포·탐욕 게이지 SVG + 라벨",
                  info["fngHasGauge"] and "공포·탐욕" in info["fngText"], info["fngText"])
            check(f"[{tag}·{mode}] 홈 VIX 값 렌더 (숫자) · 증시 변동성 라벨",
                  bool(re.match(r"^\d+(\.\d+)?$", info["vixNum"])) and "VIX" in info["vixText"], info["vixText"])
            o = info["order"]
            ok_order = ("hSentSec" in o and "hTrendSec" in o and 0 < o.index("hSentSec") < o.index("hTrendSec"))
            check(f"[{tag}·{mode}] 홈 섹션 순서 — 글로벌 마켓 → 시장 심리 → 매매동향", ok_order, o)

            # 스크린샷 — 홈 시장 심리 위치까지 스크롤
            if mode == "m":
                await pg.screenshot(path=os.path.join(OUT, f"v4820-{tag}-m-home-top.png"))
            await pg.evaluate("document.querySelector('#hSentSec')?.scrollIntoView({block:'start'})")
            await pg.wait_for_timeout(400)
            await pg.screenshot(path=os.path.join(OUT, f"v4820-{tag}-{mode}-home-sent.png"))

            # 설정 탭 클릭
            await pg.click('#tabbar button[data-nav="tools"]')
            await pg.wait_for_timeout(900)
            st = await pg.evaluate("""() => {
              const v = document.querySelector('#view-tools');
              const cards = [...v.querySelectorAll('.card-h')].map((e) => e.textContent.trim());
              const top = v.querySelector('.card');
              return { nav: window.__ml.nav, hidden: v.hidden, cards,
                topCard: top ? top.querySelector('.card-h')?.textContent.trim() : '',
                hasFng: !!v.querySelector('#fngBox'), hasVix: !!v.querySelector('#vixBox'),
                hasTools: !!v.querySelector('#v480ToolsSlot'),
                alertBtn: !!v.querySelector('#alertSetBtn'),
                visible: v.offsetHeight > 200 };
            }""")
            R[f"{tag}_{mode}_settings"] = st
            check(f"[{tag}·{mode}] 설정 탭 클릭 → #view-tools 표시 · 탭 '설정' 활성",
                  st["hidden"] is False and st["nav"] == "tools"
                  and (await pg.get_attribute('#tabbar button[data-nav="tools"]', "class") or "").find("on") >= 0, st["nav"])
            check(f"[{tag}·{mode}] 설정 카드 순서(중요 설정 최상단 → 앱 설치 → 데이터 출처 → 안내)",
                  st["cards"] == SET_ORDER, st["cards"])
            check(f"[{tag}·{mode}] 설정 탭에 시장 심리·부가 도구 없음",
                  st["hasFng"] is False and st["hasVix"] is False and st["hasTools"] is False, "")

            # 알림 설정 모달
            if st["alertBtn"]:
                await pg.click('#alertSetBtn')
                await pg.wait_for_timeout(500)
                al = await pg.evaluate("""() => ({ open: !!document.querySelector('.w480-alset'), rows: document.querySelectorAll('.w480-al-row').length })""")
                R[f"{tag}_{mode}_alert"] = al
                check(f"[{tag}·{mode}] 알림 설정 열기 버튼 → 알림 모달(항목 5개) 열림",
                      al["open"] and al["rows"] == 5, al)
                # 닫기
                await pg.evaluate("""() => { const b = document.querySelector('.w480-alset')?.closest('.w480-modal-wrap')?.querySelector('.w480-x, [aria-label=\"닫기\"], button'); }""")
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(300)
                if await pg.evaluate("!!document.querySelector('.w480-alset')"):
                    await pg.evaluate("document.querySelector('.w480-alset')?.closest('.w480-modal-wrap')?.remove()")
            else:
                check(f"[{tag}·{mode}] 알림 설정 버튼 존재", False, "")

            await pg.evaluate("window.scrollTo(0,0)")
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=os.path.join(OUT, f"v4820-{tag}-{mode}-settings.png"))

            # 기타 탭 클릭
            await pg.click('#tabbar button[data-nav="extra"]')
            await pg.wait_for_timeout(1200)
            ex = await pg.evaluate("""() => {
              const v = document.querySelector('#view-extra');
              const txt = v.innerText;
              return { nav: window.__ml.nav, hidden: v.hidden,
                hasTools: !!v.querySelector('#v480ToolsSlot .w480-tools'),
                hasCalc: /물타기/.test(txt), hasGame: /60초 1억 단타/.test(txt),
                hasCal: !!v.querySelector('#calList') && v.querySelector('#calList').children.length > 0,
                hasPf: !!v.querySelector('#pfSum') && !!v.querySelector('#pfList'),
                hasCopy: !!v.querySelector('#copyBtn'),
                cards: [...v.querySelectorAll('.card-h')].map((e) => e.textContent.trim()),
                hd: v.querySelector('.extra-hd')?.innerText.replace(/\\s+/g, ' ') };
            }""")
            R[f"{tag}_{mode}_extra"] = ex
            check(f"[{tag}·{mode}] 기타 탭 클릭 → #view-extra 표시 · 부가 도구(계산기·60초 단타 챌린지) 렌더",
                  ex["hidden"] is False and ex["hasTools"] and ex["hasCalc"] and ex["hasGame"], ex["hd"])
            check(f"[{tag}·{mode}] 기타 탭 — 주요 경제 일정 · 내 포트폴리오 · 공유 문구 존재",
                  ex["hasCal"] and ex["hasPf"] and ex["hasCopy"] and "주요 경제 일정" in ex["cards"]
                  and "내 포트폴리오" in ex["cards"], ex["cards"])
            await pg.screenshot(path=os.path.join(OUT, f"v4820-{tag}-{mode}-extra.png"))

            # 모바일 4개국어 탭 라벨 (별도 컨텍스트)
            if mode == "m":
                for lg in ("en", "zh", "ja"):
                    c2 = await br.new_context(viewport=vp, device_scale_factor=1, locale="ko-KR", user_agent=ua)
                    p2 = await c2.new_page()
                    await p2.goto(url.split("?")[0] + f"?nav=home&lang={lg}", wait_until="domcontentloaded", timeout=45000)
                    await p2.wait_for_timeout(2200)
                    lt = await p2.evaluate("""() => [...document.querySelectorAll('#tabbar button')].map((b) => {
                      const sp = b.querySelector('span'); const r = b.getBoundingClientRect();
                      return { text: sp.textContent.trim(), sw: sp.scrollWidth, cw: sp.clientWidth, w: r.width };
                    })""")
                    R[f"{tag}_m_lang_{lg}"] = lt
                    check(f"[{tag}·m·{lg}] 하단 6칸 라벨 잘림·넘침 0 (번역 라벨)",
                          len(lt) == 6 and all(t["sw"] <= t["cw"] and t["text"] for t in lt),
                          [(t["text"], t["sw"], t["cw"]) for t in lt])
                    await c2.close()

            # 콘솔·요청 오류 — 같은 출처 실패는 0이어야 하고, 외부 API 실패는 횟수만 분리 기록
            ext = [e for e in errs if ("upbit.com" in e[0] or "upbit.com" in e[1] or "bithumb" in e[0].lower())]
            site_errs = [e for e in errs if e not in ext]
            same_bad = [b for b in bad if b[1].startswith(LIVE) or b[1].startswith("http://127.0.0.1")]
            ext_bad = [b for b in bad if b not in same_bad]
            same_failed = [f for f in failed if f.startswith(LIVE) or f.startswith("http://127.0.0.1")]
            ext_failed = [f for f in failed if f not in same_failed]
            check(f"[{tag}·{mode}] JS 예외 0 · 콘솔 오류 0(사이트) · 동일출처 실패·4xx 0",
                  len(perr) == 0 and len(site_errs) == 0 and len(same_failed) == 0 and len(same_bad) == 0,
                  f"pageerror={perr[:3]} console={site_errs[:3]} same_failed={same_failed[:3]} same_origin_4xx={same_bad[:3]} · ext_err x{len(ext)} ext_failed x{len(ext_failed)} ext4xx x{len(ext_bad)}")

            if live:
                await pg.wait_for_timeout(1500)
                swk = await pg.evaluate("async () => (await caches.keys()).join(',')")
                R[f"{tag}_{mode}_sw"] = swk
                check(f"[{tag}·{mode}] SW 캐시 ml-v4.8.20 활성", "ml-v4.8.20" in swk, swk)

            await ctx.close()
        await br.close()


def live_static():
    try:
        import urllib.request
        cb = str(int(time.time()))
        idx = urllib.request.urlopen(LIVE + "?cb=" + cb, timeout=20).read().decode("utf-8", "ignore")
        check("라이브 index.html ?v=4.8.20 · 탭 6칸(기타·설정) · og-banner.png?v=4820",
              "?v=4.8.20" in idx and 'data-nav="extra"' in idx and "<span>설정</span>" in idx
              and "og-banner.png?v=4820" in idx and "?v=4.8.19" not in idx, "")
        swt = urllib.request.urlopen(LIVE + "sw.js?cb=" + cb, timeout=20).read().decode("utf-8", "ignore")
        check("라이브 sw.js ml-v4.8.20", "const VERSION = 'ml-v4.8.20';" in swt, "")
        man = json.loads(urllib.request.urlopen(LIVE + "manifest.webmanifest?cb=" + cb, timeout=20).read().decode("utf-8"))
        check("라이브 manifest icons ?v=4.8.20",
              all(i["src"].endswith("?v=4.8.20") for i in man.get("icons", [])), man.get("name"))
        wk = urllib.request.urlopen("https://chartlive-proxy.chartlive.workers.dev/s?cb=" + cb, timeout=20).read().decode("utf-8", "ignore")
        check("라이브 워커 /s 미리보기 og:image = og-banner.png?v=4820",
              "https://chartlive.github.io/og-banner.png?v=4820" in wk, "")
    except Exception as e:
        check("라이브 정적 파일 확인", False, str(e)[:160])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8792)
    a = ap.parse_args()
    static_checks()
    if a.local:
        httpd = serve(a.port)
        url = f"http://127.0.0.1:{a.port}/index.html?nav=home"
        asyncio.run(run_browser(url, "local", False))
        httpd.shutdown()
    else:
        asyncio.run(run_browser(LIVE + "?nav=home", "live", True))
        live_static()

    print(f"\n==== {len(PASS)} PASS / {len(FAIL)} FAIL ====")
    if FAIL:
        print("FAILED:", FAIL)
    json.dump(R, open(os.path.join(OUT, "v4820-layout-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

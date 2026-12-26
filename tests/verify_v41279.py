#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.79 검수 (라이브) — 하단 6탭(홈·시장·관심·캘린더·뉴스·모의투자)+우상단 ☰ 전체메뉴 · 공식 홈페이지 버튼
   · 홈 대청소 · 방문자 집계 D1 실시간(무손실 이관) · 청산맵 PC 2열/캡처 범례 · 인기 종목명 말줄임 · 기사 제목 위계
   + v4.12.78 회귀(탭 7개·청산맵 A안 등) 골격 확인

실행:
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu python3 tests/verify_v41279.py --part=1
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu python3 tests/verify_v41279.py --part=2
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu python3 tests/verify_v41279.py --part=3
  (--local 을 붙이면 http://127.0.0.1:8992 로컬 서버 대상 · 스크린샷은 scratch_v41279/)
"""
import asyncio, functools, http.server, socketserver, threading, json, os, re, sys, base64, time, urllib.request, urllib.parse, concurrent.futures
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
SCR = "/workspace/scratch_v41279/verify"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
UA_BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1"
ARGS = sys.argv[1:]
PART = 1
LOCAL = "--local" in ARGS
BASE = "http://127.0.0.1:8992/" if LOCAL else "https://marketlive.kr/"
OUT = SCR if LOCAL else DL
PFX = "" if LOCAL else "v41279_"
RES = []
PORT = 8992
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
KV_NS = "e5acd2e015d64535a1ad4f42b4cee77f"
CF_ACCOUNT = "b3e93fad08edd19e10ed06a71700248a"

# 배포 직전 GET /visit 스냅샷(2026-12-26) — '한 명도 줄지 않았는지' 하한
BEFORE = {"today": {"uv": 79, "pv": 98}, "total": {"uv": 2349, "pv": 3524},
          "days": {"20261220": (440, 584), "20261221": (291, 425), "20261222": (272, 438),
                   "20261223": (358, 495), "20261224": (383, 524), "20261225": (357, 504)}}

TEXT_HOOK = """()=>{ window.__CAPTXT=[]; const P=CanvasRenderingContext2D.prototype; if(!P.__capHook){ P.__capHook=true; const of=P.fillText; P.fillText=function(t){ try{ if(this.canvas && this.canvas.width>=800) window.__CAPTXT.push(String(t)); }catch(_){} return of.apply(this, arguments); }; } window.__CAPTXT=[]; }"""


def ck(name, ok, info=''):
    RES.append({"name": name, "ok": bool(ok), "info": info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:900]})
    print(("  OK  " if ok else "  FAIL ") + name + (" -> " + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:420]) if info != '' else ""))
    return bool(ok)


def start_local():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def _bust(u):
    return u + ("&" if "?" in u else "?") + "_=" + str(int(time.time() * 1000))


def http_get(url, timeout=40, headers=None):
    h = {"user-agent": UA_BROWSER, "cache-control": "no-cache"}
    if headers: h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def http_get_raw(url, timeout=40, headers=None):
    h = {"user-agent": UA_BROWSER, "cache-control": "no-cache"}
    if headers: h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, dict(f.headers), f.read().decode("utf-8", "replace")


async def wait_for(pg, js, timeout=20.0, step=0.35):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        try:
            last = await pg.evaluate(js)
            if last:
                return last
        except Exception as e:
            last = str(e)
        await pg.wait_for_timeout(int(step * 1000))
    return last


def save_dataurl(url, path):
    if not url: return False
    try:
        open(path, 'wb').write(base64.b64decode(url.split(',', 1)[1]))
        return True
    except Exception:
        return False


def static_worker_checks():
    # ══ S. 정적 ════════════════════════════════════════════════
    st, ads = http_get(BASE + "ads.txt")
    ck("[S1] /ads.txt 200 · 내용 유지", st == 200 and ads.strip() == 'google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0', ads.strip()[:60])
    st, idx = http_get(_bust(BASE + "index.html"))
    ck("[S2] index ?v=4.12.79b 전면(30곳+) + app.js?v=4.12.79b 1곳 · 4.12.78 ?v= 잔존 0 (4시간 캐시 버스트)",
       idx.count('?v=4.12.79b') >= 30 and idx.count('app.js?v=4.12.79b') == 1 and '?v=4.12.78' not in idx,
       {'v79b': idx.count('?v=4.12.79b'), 'app': idx.count('app.js?v=4.12.79b'), 'old': idx.count('?v=4.12.78')})
    st, xmas = http_get(_bust(BASE + "ml_xmas.js"))
    ck("[S3] AdSense · naver-site-verification 2개 · 이용자 증가 배지(미답 항목) 미변경 보존",
       'ca-pub-6434460045873857' in idx and idx.count('name="naver-site-verification"') == 2 and '실시간 서버 업그레이드 중' in xmas,
       {'naver': idx.count('name="naver-site-verification"'), 'xmas': '실시간 서버 업그레이드 중' in xmas})
    # 하단 탭 6개
    tb0 = idx.index('class="tabbar"'); tb1 = idx.index('</nav>', tb0)
    tb = idx[tb0:tb1]
    tabs = re.findall(r'data-nav="([a-z]+)"', tb)
    ck("[S4] 하단 탭 6개 1줄 = 홈·시장·관심·캘린더·뉴스·모의투자 (extra·tools 없음 · tab2 2줄 제거)",
       tabs == ['home', 'market', 'watch', 'calendar', 'news', 'paper'] and 'tab2' not in tb and 'data-nav="extra"' not in tb and 'data-nav="tools"' not in tb, tabs)
    pc0 = idx.index('id="pcNav"'); pc1 = idx.index('</nav>', pc0)
    pcn = re.findall(r'data-nav="([a-z]+)"', idx[pc0:pc1])
    ck("[S5] PC 상단 내비도 같은 6개(홈·시장·관심·캘린더·뉴스·모의투자)", pcn == ['home', 'market', 'watch', 'calendar', 'news', 'paper'], pcn)
    ck("[S6] 헤더 — #refreshBtn 제거 · #menuBtn(☰) 신설 · ☰ 드로어(#mlMenu) 커뮤니티·도구 8 + 설정·채널 6",
       'id="refreshBtn"' not in idx and 'id="menuBtn"' in idx and 'id="mlMenu"' in idx and idx.count('data-mlmenu=') == 11
       and all(k in idx for k in ('개미놀이터', '청산맵', '김프', '테마', 'AI 증시비서', '로또', '명언', '사주', '설정', '공식 카카오톡 채널', '1:1 문의', 'marketlive.kr@gmail.com', '공지사항', '개인정보처리방침')),
       {'mlmenu': idx.count('data-mlmenu='), 'kakao': 'https://pf.kakao.com/_xoCCkX' in idx, 'privacy': 'privacy.html' in idx})
    ck("[S7] 홈 대청소(정적) — 점프칩 7개 · .hm-floor 0 · #homeTicker 제거 · #hNextOpen 존재",
       idx.count('class="hj-chip') == 7 and 'hm-floor' not in idx and 'id="homeTicker"' not in idx and 'id="hNextOpen"' in idx,
       {'chips': idx.count('class="hj-chip')})
    st, sw = http_get(_bust(BASE + "sw.js"))
    ck("[S8] sw.js ml-v4.12.79b · 셸 ?v=4.12.79b(app.js 포함) · 4.12.78 ?v= 없음",
       "const VERSION = 'ml-v4.12.79b'" in sw and "./app.js?v=4.12.79b" in sw and '?v=4.12.78' not in sw and sw.count('?v=4.12.79b') >= 24,
       {'v': sw.count('?v=4.12.79b')})
    st, appjs = http_get(_bust(BASE + "app.js"))
    st, wjs = http_get(_bust(BASE + "v480_widgets.js"))
    st, css = http_get(_bust(BASE + "styles.css"))
    st, i18n = http_get(_bust(BASE + "i18n-data.js"))
    st, mc = http_get(_bust(BASE + "ml_company_info.js"))
    ck("[S9] 버전 상수 — app v4.12.79 · v480 4.12.79 / ASSET_V / NOTICE_LATEST 4.12.79",
       "const VERSION = 'v4.12.79'" in appjs and "const VERSION = '4.12.79'" in wjs and "const ASSET_V = '4.12.79'" in wjs and "const NOTICE_LATEST = '4.12.79'" in wjs)
    m0 = re.search(r'const NOTICES = \[\s*(\{.*?\}),\n', wjs, re.S)
    n0 = json.loads(m0.group(1)) if m0 else {}
    ck("[S10] NOTICES 최상단 v4.12.79 · 제목 4개국어 + 본문 4개국어 · 키워드(6개·☰·공식 홈페이지·D1)",
       n0.get('ver') == 'v4.12.79' and len(n0.get('t', [])) == 4 and isinstance(n0.get('it', [None])[0], list) and len(n0['it'][0]) == 4
       and all(len(x) > 200 for x in n0['it'][0]) and all(k in n0['it'][0][0] for k in ('6개', '☰', '공식 홈페이지', 'D1')),
       {'ver': n0.get('ver'), 't0': (n0.get('t') or [''])[0][:60]})
    ck("[S11] app.js — openPaperTab/menuGo/bindMenu · applyOfficialSite(officialSiteUrl) · paintHomeNextOpen/krNextOpenInfo · setNav watch-mode · #mlMenu 오버레이 토큰 · refreshBtn 바인딩 제거",
       all(k in appjs for k in ('function openPaperTab', 'function menuGo', 'function bindMenu', 'function applyOfficialSite', 'function officialSiteUrl',
                                'function paintHomeNextOpen', 'function krNextOpenInfo', "hdr.classList.toggle('watch-mode', nav === 'watch')",
                                "add('menu', () => { try { closeMenu(); } catch (_) {} })", "a.id = 'siteBtn'", 'noopener noreferrer'))
       and "$('#refreshBtn').onclick" not in appjs and 'data-nav="extra"' not in appjs[idx.index('id="tabbar"'):idx.index('id="tabbar"') + 3200])
    ck("[S12] styles.css — text-size-adjust 100% · #artModal .art-title 위계 · #list .r-name.fit 말줄임+12.6px · .mlmenu/.mlm-item · .hnext · .sitebtn · .qc .q-ss 제거됨(q-sess 사용)",
       all(k in css for k in ('text-size-adjust:100%', '#artModal .art-title{ font-size:20px', '#list .r-name.fit{ font-size:12.6px', '.mlmenu{', '.mlm-item{', '.hnext{', '.sitebtn{',
                              '#hdr.watch-mode .tabs', 'overflow:hidden; text-overflow:ellipsis; white-space:nowrap; min-width:0'))
       and '.d-head{ position:sticky; top:0; z-index:3; background:var(--bg-elev); padding:2px 0 8px; display:flex; align-items:flex-start; flex-wrap:wrap;' in css)
    ck("[S13] v480_widgets — 청산맵 좌열 닫힘 복원 주석 · 캡처 범례 liqCapLegLong/Short · openThemeAll export",
       '누락됐던 w480-liq-left 닫힘' in wjs and "liqCapLegLong:" in wjs and "liqCapLegShort:" in wjs and 'openThemeAll,' in wjs)
    ck("[S14] i18n — ☰ 메뉴·관심·모의투자·공식 홈페이지·정규장 마감·24H 참고가·삼성전자 24H 4개국어",
       all(k in i18n for k in ("['전체메뉴', 'Menu'", "['커뮤니티 · 도구'", "['설정 · 채널'", "['관심', 'Watchlist'", "['모의투자', 'Paper trading'",
                               "['공식 홈페이지', 'Official website'", "['정규장 마감'", "['24H 참고가 · 정규장 종가와 다름'", "['삼성전자 24H'", "['SK하이닉스 24H'", "['엔비디아 24H'")))
    ck("[S15] ml_company_info — v1.0.4 · 캐시 v3 · buildKrModel website: safeUrl(bundle.website)",
       "var VERSION = '1.0.4'" in mc and "var CACHE_PREFIX = 'ml_company_v3:'" in mc and 'website: safeUrl(bundle.website)' in mc.split('function buildUsModel')[0])
    wsrc = open(os.path.join(ROOT, 'worker/index.js'), encoding='utf-8').read()
    ck("[S16] 워커 소스 — v1.10.21 · site 4.12.79 · visit D1 테이블 4종 · VISIT_MIGRATE_SEED · KR_SITE · P0 CORS AsyncLocalStorage 유지(let ACAO 전역 없음)",
       "v: '1.10.21', site: '4.12.79'" in wsrc and 'CREATE TABLE IF NOT EXISTS visit_daily' in wsrc and 'CREATE TABLE IF NOT EXISTS visit_seen' in wsrc
       and 'CREATE TABLE IF NOT EXISTS visit_total_seen' in wsrc and 'CREATE TABLE IF NOT EXISTS visit_meta' in wsrc and 'const KR_SITE = {' in wsrc
       and 'migrated_from_kv' in wsrc and 'ACAO_ALS' in wsrc and 'let ACAO =' not in wsrc and 'const VISIT_MIGRATE_SEED = /*__VISIT_MIGRATE_SEED__*/' in wsrc and '"totalUv": 2349' in wsrc)
    ck("[S17] 신규 코드에 개인정보(윤강석/대니/개인 메일·번호) 0",
       all(k not in idx[idx.index('id="mlMenu"'):idx.index('id="mlMenu"') + 4000] for k in ('윤강석', '대니', 'dannyyoon')))
    try:
        st, cj = http_get(BASE + "data/calendar.json")
        cj = json.loads(cj)
        ck("[S18] data/calendar.json 유지 — updatedAt 있고 events ≥ 100", bool(cj.get('updatedAt')) and len(cj.get('events', [])) >= 100, {'n': len(cj.get('events', []))})
    except Exception as e:
        ck("[S18] data/calendar.json", False, str(e)[:120])

    # ══ W. 워커 ════════════════════════════════════════════════
    try:
        st, hj = http_get(WORKER + "/health")
        hjj = json.loads(hj)
        ck("[W1] 워커 /health — v1.10.21 · site 4.12.79 · keys/kv/d1/ai 유지",
           hjj.get('v') == '1.10.21' and hjj.get('site') == '4.12.79' and hjj.get('ok') is True and hjj.get('d1') is True and hjj.get('kv') is True and hjj.get('ai') is True,
           {'v': hjj.get('v'), 'site': hjj.get('site'), 'd1': hjj.get('d1')})
    except Exception as e:
        ck("[W1] 워커 /health", False, str(e)[:120])
    try:
        st, vh, vj = http_get_raw(WORKER + "/visit")
        v = json.loads(vj)
        days = {d['date']: (d['uv'], d['pv']) for d in v.get('recent7d', [])}
        floor_ok = all(days.get(k, (0, 0))[0] >= a and days.get(k, (0, 0))[1] >= b for k, (a, b) in BEFORE['days'].items())
        ck("[W2] GET /visit — src:'d1' · total.uv ≥ 2349 · total.pv ≥ 3524 · recent7d(20261220~25) 한 명도 줄지 않음 · 스키마(ok/ts/today/yesterday/total/recent7d) 유지",
           v.get('ok') is True and v.get('src') == 'd1' and v['total']['uv'] >= BEFORE['total']['uv'] and v['total']['pv'] >= BEFORE['total']['pv'] and floor_ok
           and isinstance(v.get('ts'), int) and set(v.keys()) >= {'ok', 'ts', 'today', 'yesterday', 'total', 'recent7d'},
           {'src': v.get('src'), 'today': v.get('today'), 'total': v.get('total'), 'days': days})
        ck("[W3] GET /visit Cache-Control no-store", 'no-store' in (vh.get('Cache-Control') or ''), vh.get('Cache-Control'))
        # 봇 UA POST — 필터되고 수치 불변
        req = urllib.request.Request(WORKER + "/visit", data=json.dumps({"clientId": "v41279-verify-bot"}).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"})
        with urllib.request.urlopen(req, timeout=30) as f:
            br = json.loads(f.read().decode())
        st, v2j = http_get(WORKER + "/visit")
        v2 = json.loads(v2j)
        ck("[W4] POST /visit (봇 UA) — counted:false bot:true · 실운영 수치 불변", br.get('bot') is True and br.get('counted') is False
           and v2['total']['uv'] == v['total']['uv'] and v2['total']['pv'] == v['total']['pv'] and v2['today']['uv'] == v['today']['uv'], br)
    except Exception as e:
        ck("[W2~4] /visit", False, str(e)[:160])
    try:
        sites = {}
        for c in ('005930', '000660', '035420', '247540', '000640'):
            st, cj = http_get(WORKER + "/company/kr/" + c, timeout=60)
            jj = json.loads(cj)
            x = jj.get('data', jj)
            sites[c] = x.get('website')
        ck("[W5] /company/kr — 005930 samsung.com · 000660 skhynix.com · 035420 navercorp.com · 247540 ecoprobm · 000640 '' (죽은 링크 0)",
           sites.get('005930') == 'https://www.samsung.com/sec/' and 'skhynix.com' in (sites.get('000660') or '') and 'navercorp' in (sites.get('035420') or '')
           and 'ecoprobm' in (sites.get('247540') or '') and sites.get('000640') == '', sites)
    except Exception as e:
        ck("[W5] /company/kr website", False, str(e)[:160])
    # [W6] CORS 80 동시
    def _cors_one(i):
        org = 'https://marketlive.kr' if i % 2 == 0 else 'https://not-allowed.example'
        want = org if i % 2 == 0 else 'https://chartlive.github.io'
        try:
            stt, hd, body = http_get_raw(WORKER + "/health?cors=" + str(i), timeout=30, headers={'Origin': org})
            return (org, want, hd.get('Access-Control-Allow-Origin', ''), stt)
        except Exception as ex:
            return (org, want, 'ERR:' + str(ex)[:40], 0)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=40) as ex:
            rs = list(ex.map(_cors_one, range(80)))
        badc = [r for r in rs if r[2] != r[1]]
        ck("[W6] 워커 CORS 동시 80요청 — 오리진 오염 0/80 (P0-1 AsyncLocalStorage 유지)", len(badc) == 0 and all(r[3] == 200 for r in rs), {'bad': badc[:3], 'n': len(rs)})
    except Exception as e:
        ck("[W6] CORS 80", False, str(e)[:120])
    # [W7] KV visit_v2 원본 백업 유지 (삭제 금지)
    try:
        tok = os.environ.get("CLOUDFLARE_API_TOKEN", "")
        if tok:
            rq = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/storage/kv/namespaces/{KV_NS}/values/visit_v2",
                                        headers={"Authorization": "Bearer " + tok})
            with urllib.request.urlopen(rq, timeout=40) as f:
                kvj = json.loads(f.read().decode())
            ck("[W7] KV visit_v2 백업 키 보존(삭제 금지) — days·total.seen 존재",
               bool(kvj.get('days')) and isinstance((kvj.get('total') or {}).get('seen'), list) and len(kvj['total']['seen']) >= 2000,
               {'days': len(kvj.get('days') or {}), 'seen': len((kvj.get('total') or {}).get('seen') or []), 'total': kvj.get('total', {}).get('uv')})
        else:
            ck("[W7] KV visit_v2 백업", False, "CLOUDFLARE_API_TOKEN 없음")
    except Exception as e:
        ck("[W7] KV visit_v2 백업", False, str(e)[:160])


async def part1_mobile(b):
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                              user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
    pg = await ctx.new_page()
    pe, bad = [], []
    pg.on("pageerror", lambda e: pe.append(str(e)[:300]))
    pg.on("response", lambda x: bad.append((x.status, x.url[:140])) if x.status >= 400 and (x.url.startswith(BASE.rstrip('/')) or x.url.startswith(WORKER)) else None)
    await pg.goto(BASE + "?qa=v41279m-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state && document.getElementById('tabbar'))", 40)
    await pg.wait_for_timeout(4500)

    # [M1] 하단 6탭 1줄 · 잘림 0
    m1 = await pg.evaluate("""()=>{ const tb=document.getElementById('tabbar'); const bs=[...tb.querySelectorAll('button')];
      const r=bs.map(b=>({nav:b.dataset.nav,t:b.textContent.trim().replace(/\\s+/g,' '),l:Math.round(b.getBoundingClientRect().left),w:Math.round(b.getBoundingClientRect().width),rt:Math.round(b.getBoundingClientRect().right)}));
      const spans=[...tb.querySelectorAll('button span')].map(s=>({t:s.textContent, sw:s.scrollWidth, cw:s.clientWidth}));
      const b0=bs[0].getBoundingClientRect(), b5=bs[5].getBoundingClientRect();
      return {n:bs.length, r, spans, over: bs.some(b=>b.getBoundingClientRect().right>391.5 || b.getBoundingClientRect().left<-0.5),
        oneRow: Math.abs(b0.top-b5.top)<1, h:Math.round(tb.getBoundingClientRect().height), docW:document.documentElement.scrollWidth,
        on:(tb.querySelector('button.on')||{}).dataset?tb.querySelector('button.on').dataset.nav:''}; }""")
    ck("[M1] 하단 탭 6개 1줄 — 홈·시장·관심·캘린더·뉴스·모의투자 · 잘림 0(span scrollWidth≤clientWidth) · 화면 밖 0 · 가로넘침 0",
       m1['n'] == 6 and [x['nav'] for x in m1['r']] == ['home', 'market', 'watch', 'calendar', 'news', 'paper'] and m1['oneRow'] and not m1['over']
       and all(s['sw'] <= s['cw'] + 0.5 for s in m1['spans']) and m1['docW'] <= 390 and m1['on'] == 'home',
       {'spans': m1['spans'], 'h': m1['h'], 'oneRow': m1['oneRow'], 'over': m1['over']})
    try:
        await (await pg.query_selector('#tabbar')).screenshot(path=os.path.join(OUT, PFX + "tabs6_m390.png"))
    except Exception as e:
        print('  tabbar shot err', e)

    # [M2] 홈 대청소
    m2 = await pg.evaluate("""()=>{ const chips=[...document.querySelectorAll('#homeJump .hj-chip')].map(x=>x.textContent.trim());
      const nx=document.getElementById('hNextOpen'); const qss=[...document.querySelectorAll('#hQuick .q-sess')].map(x=>x.textContent);
      const names=[...document.querySelectorAll('.sb-ovn')].map(x=>x.textContent);
      return {chips, floors:document.querySelectorAll('.hm-floor').length, ticker:!!document.getElementById('homeTicker'), tickerTrack:!!document.getElementById('hTkTrack'),
        nxHidden:nx?nx.hidden:null, nxTxt:nx?nx.textContent.replace(/\\s+/g,' ').trim():'', qss, names,
        sbNote:(document.querySelector('.sb-bcap em')||{}).textContent||'', refreshBtn:!!document.getElementById('refreshBtn'), menuBtn:!!document.getElementById('menuBtn'),
        docW:document.documentElement.scrollWidth}; }""")
    ck("[M2] 홈 대청소 — 점프칩 7개 · 1~4층 라벨 0 · 전광판 0 · 새로고침 버튼 0 · ☰ 존재 · 가로넘침 0",
       m2['chips'] == ['📰 리포트', '💬 AI', '🌐 지수', '💰 수급', '⚡ 속보', '📅 일정', '🌙 24H'] and m2['floors'] == 0 and not m2['ticker'] and not m2['tickerTrack']
       and m2['refreshBtn'] is False and m2['menuBtn'] is True and m2['docW'] <= 390, {'chips': m2['chips'], 'floors': m2['floors']})
    ck("[M3] 휴장일 한 줄 안내 — '다음 개장 12/28(월) 09:00 KST' 표시 · 24H 보드 카드명에 24H 3곳 · 글로벌 마켓 카드에 '정규장 마감' 배지 · sbBoard 부제 '24H 참고가 · 정규장 종가와 다름'",
       m2['nxHidden'] is False and m2['nxTxt'] == '📅다음 개장 12/28(월) 09:00 KST' and all(any(n == s for n in m2['names']) for s in ('삼성전자 24H', 'SK하이닉스 24H', '엔비디아 24H'))
       and m2['qss'].count('정규장 마감') >= 4 and '24H 참고가 · 정규장 종가와 다름' in m2['sbNote'],
       {'nx': m2['nxTxt'], 'names': m2['names'], 'qss': m2['qss'], 'note': m2['sbNote']})
    await pg.screenshot(path=os.path.join(OUT, PFX + "home_m390_dark.png"))
    await pg.evaluate("()=>{ const el=document.getElementById('hMktSec'); const m=document.getElementById('main'); m.scrollTop = el.getBoundingClientRect().top - m.getBoundingClientRect().top + m.scrollTop - 50; }")
    await pg.wait_for_timeout(900)
    await pg.screenshot(path=os.path.join(OUT, PFX + "home_market_m390_dark.png"))

    # [M4] ☰ 전체메뉴
    await pg.evaluate("()=>document.getElementById('menuBtn').click()")
    await pg.wait_for_timeout(700)
    await pg.screenshot(path=os.path.join(OUT, PFX + "menu_m390.png"))
    m4 = await pg.evaluate("""()=>{ const el=document.getElementById('mlMenu'); const r=el.getBoundingClientRect();
      const items=[...el.querySelectorAll('[data-mlmenu]')].map(x=>x.dataset.mlmenu);
      const links=[...el.querySelectorAll('a.mlm-row')].map(x=>({h:x.getAttribute('href'), tgt:x.getAttribute('target'), rel:x.getAttribute('rel')}));
      const toks=mlOverlayTokens().map(x=>x.key);
      return {open:!el.hidden && el.classList.contains('open'), x:Math.round(r.x), w:Math.round(r.width), items,
        links, toks, vis: getComputedStyle(el).transform, sw:el.scrollWidth, cw:el.clientWidth, docW:document.documentElement.scrollWidth}; }""")
    ck("[M4] ☰ 전체메뉴 열림 — 커뮤니티·도구(개미놀이터·청산맵·김프·테마·AI 증시비서·로또·명언·사주) + 설정·채널(설정·카톡채널·1:1문의·이메일·공지·개인정보) · mlOverlayTokens 에 'menu' 등록 · 넘침 0",
       m4['open'] and m4['items'][:8] == ['plaza', 'liq', 'kimp', 'theme', 'ai', 'lotto', 'quote', 'fortune'] and m4['items'][8:] == ['settings', 'chat', 'notice']
       and any(l['h'] == 'https://pf.kakao.com/_xoCCkX' and l['tgt'] == '_blank' and 'noopener' in (l['rel'] or '') for l in m4['links'])
       and any(l['h'] == 'mailto:marketlive.kr@gmail.com' for l in m4['links']) and any(l['h'] == 'privacy.html' for l in m4['links'])
       and 'menu' in m4['toks'] and m4['docW'] <= 390, {'items': m4['items'], 'toks': m4['toks'], 'w': m4['w'], 'x': m4['x']})
    # 뒤로가기 LIFO — 토큰 close() 한 번에 닫힘
    m5 = await pg.evaluate("""()=>{ const t=mlOverlayTokens().find(x=>x.key==='menu'); if(!t) return {no:true}; t.close(); return {called:true}; }""")
    await pg.wait_for_timeout(500)
    m5b = await pg.evaluate("()=>({open:ML_MENU.open, hidden:document.getElementById('mlMenu').hidden})")
    ck("[M5] ☰ 메뉴 뒤로가기 LIFO 1회 닫힘 — 토큰 close() → ML_MENU.open=false · hidden", m5.get('called') and m5b['open'] is False and m5b['hidden'] is True, m5b)

    # [M6] 관심 탭
    await pg.evaluate("()=>document.querySelector('#tabbar button[data-nav=watch]').click()")
    await pg.wait_for_timeout(2500)
    m6 = await pg.evaluate("""()=>({nav:state.nav, tab:state.tab, rows:document.querySelectorAll('#list .row').length,
      tabsHidden:getComputedStyle(document.getElementById('tabs')).display, subHidden:getComputedStyle(document.getElementById('subTabs')).display,
      watchMode:document.getElementById('hdr').classList.contains('watch-mode'), manage:!!document.getElementById('watchMgrOpen'), order:!!document.getElementById('orderToggle'),
      onNav:(document.querySelector('#tabbar button.on')||{dataset:{}}).dataset.nav, head:(document.querySelector('#list .sec')||{}).textContent||'', docW:document.documentElement.scrollWidth})""")
    ck("[M6] 관심 탭 — 전용 관심종목 화면(nav=watch · state.tab=watch) · 시장 카테고리 탭 숨김(watch-mode) · 추천 관심종목 행 · ＋추가·관리 · 순서 편집 · 하단 탭 on=watch",
       m6['nav'] == 'watch' and m6['tab'] == 'watch' and m6['rows'] >= 5 and m6['tabsHidden'] == 'none' and m6['subHidden'] == 'none' and m6['watchMode']
       and m6['manage'] and m6['order'] and m6['onNav'] == 'watch' and m6['docW'] <= 390, m6)
    await pg.screenshot(path=os.path.join(OUT, PFX + "watch_m390.png"))
    # 관심종목 행 클릭 → 상세 시트
    await pg.evaluate("()=>{ const r=document.querySelector('#list .row'); if(r) r.click(); }")
    await pg.wait_for_timeout(1800)
    m7 = await pg.evaluate("()=>({sheet:!document.getElementById('sheet').hidden, name:(document.querySelector('#sheetScroll .d-name')||{}).textContent||''})")
    ck("[M7] 관심 탭 종목 클릭 → 상세 시트 열림", m7['sheet'] is True and len(m7['name'].strip()) > 0, m7)
    await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")
    await pg.wait_for_timeout(500)

    # [M8] 모의투자 탭 직결 + 닫으면 직전 탭 복귀
    await pg.evaluate("()=>document.querySelector('#tabbar button[data-nav=paper]').click()")
    okp = await wait_for(pg, "()=>!!(window.MLPaperTrade && MLPaperTrade.isOpen && MLPaperTrade.isOpen())", 25)
    await pg.wait_for_timeout(1200)
    m8 = await pg.evaluate("()=>({nav:state.nav, open:!!(window.MLPaperTrade && MLPaperTrade.isOpen()), onNav:(document.querySelector('#tabbar button.on')||{dataset:{}}).dataset.nav, title:(document.querySelector('.pt-title, #paperTradeTitle, .mlpt-hd b')||{}).textContent||''})")
    ck("[M8] 모의투자 탭 — 통합 모의투자 화면 직결(MLPaperTrade.isOpen) · 하단 탭 on=paper", m8['open'] is True and m8['nav'] == 'paper' and m8['onNav'] == 'paper', m8)
    await pg.screenshot(path=os.path.join(OUT, PFX + "paper_m390.png"))
    await pg.evaluate("()=>{ try{ MLPaperTrade.close(); }catch(_){} }")
    await pg.wait_for_timeout(1300)
    m9 = await pg.evaluate("()=>({nav:state.nav, open:!!(window.MLPaperTrade && MLPaperTrade.isOpen()), watchMode:document.getElementById('hdr').classList.contains('watch-mode')})")
    ck("[M9] 모의투자 닫기 → 직전 탭(관심) 복귀", m9['open'] is False and m9['nav'] == 'watch' and m9['watchMode'] is True, m9)

    # [M10] 인기 탭 종목명 말줄임 (나스닥100 US TECH 100)
    await pg.evaluate("()=>document.querySelector('#tabbar button[data-nav=market]').click()")
    await pg.wait_for_timeout(1500)
    await pg.evaluate("()=>{ try{ selectTab('pop'); }catch(_){} }")
    await wait_for(pg, "()=>state.tab==='pop' && document.querySelectorAll('#list .row').length>5", 20)
    await pg.wait_for_timeout(1200)
    m10 = await pg.evaluate("""()=>{ const rows=[...document.querySelectorAll('#list .row')].map(r=>{ const n=r.querySelector('.r-name span'), sp=r.querySelector('.r-spark');
        if(!n||!sp) return null; const nb=n.getBoundingClientRect(), sb=sp.getBoundingClientRect(); const cs=getComputedStyle(n);
        return {t:n.textContent, gap:Math.round(sb.left-nb.right), ell:cs.textOverflow, ov:cs.overflow, clip:n.scrollWidth>n.clientWidth+1, fs:cs.fontSize}; }).filter(Boolean);
        const tgt=rows.find(x=>/US TECH 100/.test(x.t));
        return {n:rows.length, bad:rows.filter(x=>x.gap<6 || (x.clip && x.ell!=='ellipsis')), tgt}; }""")
    ck("[M10] 인기 탭 — 모든 행 종목명↔스파크 간격 ≥6px · 넘치면 ellipsis · '나스닥100 (US TECH 100)' 간격 확보",
       m10['n'] >= 10 and len(m10['bad']) == 0 and m10['tgt'] and m10['tgt']['gap'] >= 6 and m10['tgt']['ell'] == 'ellipsis', {'tgt': m10['tgt'], 'bad': m10['bad'][:2]})
    await pg.screenshot(path=os.path.join(OUT, PFX + "pop_m390.png"))

    # [M11] 주식 → 삼성전자 상세 → 공식 홈페이지 버튼
    await pg.evaluate("()=>{ try{ selectTab('stk'); }catch(_){} }")
    await wait_for(pg, "()=>document.querySelectorAll('#list .row').length>10", 25)
    await pg.wait_for_timeout(800)
    await pg.evaluate("()=>{ const el=[...document.querySelectorAll('#list .row')].find(r=>/삼성전자/.test(r.textContent)); if(el) el.click(); }")
    ok11 = await wait_for(pg, "()=>{ const b=document.getElementById('siteBtn'); return b && b.getBoundingClientRect().width>0; }", 20)
    await pg.wait_for_timeout(600)
    m11 = await pg.evaluate("""()=>{ const b=document.getElementById('siteBtn'), j=document.getElementById('jongtoBtn'), nm=document.querySelector('#sheetScroll .d-name');
      if(!b) return {no:true, jong:!!j};
      const br=b.getBoundingClientRect(), jr=j?j.getBoundingClientRect():null, nr=nm?nm.getBoundingClientRect():null;
      return {href:b.getAttribute('href'), tgt:b.getAttribute('target'), rel:b.getAttribute('rel'), txt:b.textContent.trim(), x:Math.round(br.x), w:Math.round(br.width), h:Math.round(br.height),
        jongX: jr?Math.round(jr.x):null, sameRow: jr?Math.abs(jr.top-br.top)<2:null, nameW: nr?Math.round(nr.width):null, name:(nm||{}).textContent||'', docW:document.documentElement.scrollWidth}; }""")
    ck("[M11] 삼성전자 상세 — 공식 홈페이지 버튼(href samsung.com/sec · target _blank · rel noopener noreferrer) 종토방 왼쪽 같은 줄 · 종목명 60px+ 안 잘림",
       m11.get('href') == 'https://www.samsung.com/sec/' and m11.get('tgt') == '_blank' and m11.get('rel') == 'noopener noreferrer' and '공식 홈페이지' in m11.get('txt', '')
       and m11.get('sameRow') and m11.get('jongX', 0) > m11.get('x', 0) and m11.get('nameW', 0) >= 60 and m11.get('docW', 0) <= 390, m11)
    await pg.screenshot(path=os.path.join(OUT, PFX + "sheet_samsung_m390.png"))
    await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")
    await pg.wait_for_timeout(600)
    # 홈페이지 없는 종목(한미반도체 042700 — KR_SITE 맵 미등재) → 버튼 없음
    await pg.evaluate("()=>{ try{ openSheet('hmmi'); }catch(_){} }")
    await wait_for(pg, "()=>{ const s=document.getElementById('sheet'); return s && !s.hidden && document.querySelector('#sheetScroll .d-name') && /한미반도체/.test(document.querySelector('#sheetScroll .d-name').textContent||''); }", 15)
    await pg.wait_for_timeout(4500)
    m12 = await pg.evaluate("()=>({sheet:!document.getElementById('sheet').hidden, site:!!document.getElementById('siteBtn'), jong:!!document.getElementById('jongtoBtn'), name:(document.querySelector('#sheetScroll .d-name')||{}).textContent||''})")
    ck("[M12] 공식 홈페이지 없는 종목(한미반도체 · KR_SITE '') — 버튼 자체 없음(죽은 링크 0) · 종토방은 유지", m12['sheet'] and m12['site'] is False and '한미반도체' in m12['name'] and m12['jong'] is True, m12)
    await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")
    await pg.wait_for_timeout(400)

    # [M13] 뉴스 기사 제목 위계
    await pg.goto(BASE + "?nav=news&qa=v41279n-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state) && document.querySelectorAll('#newsList .n-item, #newsList [data-link], #newsList a').length>2", 35)
    await pg.wait_for_timeout(1500)
    await pg.evaluate("()=>{ const b=document.querySelector('#newsList .n-item, #newsList [data-link], #newsList button, #newsList a'); if(b) b.click(); }")
    okn = await wait_for(pg, "()=>{ const t=document.getElementById('artTitle'); return t && t.textContent.trim().length>5; }", 15)
    await pg.wait_for_timeout(600)
    m13 = await pg.evaluate("""()=>{ const t=document.getElementById('artTitle'); const p=document.querySelector('#artText p'); if(!t) return {no:true};
      return {fs:getComputedStyle(t).fontSize, fw:getComputedStyle(t).fontWeight, pfs:p?getComputedStyle(p).fontSize:null, len:t.textContent.trim().length}; }""")
    try:
        fs = float(m13.get('fs', '0px').replace('px', ''))
    except Exception:
        fs = 0
    ck("[M13] 뉴스 기사 제목 위계 — #artTitle 계산 크기 ≥ 20px(본문보다 큼) · 굵기 800+ (모바일 크롬 정규화 16.05px 동률 해소)",
       fs >= 20 and int(m13.get('fw', 0)) >= 800 and m13.get('pfs') and fs > float(str(m13.get('pfs')).replace('px', '')) + 2, m13)
    await pg.screenshot(path=os.path.join(OUT, PFX + "news_art_m390.png"))
    await pg.evaluate("()=>{ const b=document.getElementById('artClose')||document.querySelector('#artModal [data-close]'); if(b) b.click(); }")

    # [M14] 청산맵 모바일 (딥링크 ?nav=market&cat=coin)
    await pg.goto(BASE + "?nav=market&cat=coin&qa=v41279q-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state && state.tab==='coin')", 35)
    await wait_for(pg, "()=>{ const l=document.querySelector('.w480-liq'); return l && l.dataset.top5 && l.dataset.labels; }", 40)
    await pg.wait_for_timeout(1500)
    m14 = await pg.evaluate("""()=>{ const body=document.querySelector('.w480-liq-body'); const l=document.querySelector('.w480-liq');
      const kids=[...body.children].map(c=>c.className.split(' ').slice(-1)[0]);
      const right=document.querySelector('.w480-liq-right'), src=document.querySelector('.w480-liq-src');
      return {kids, right: !!right, src: !!src, labels:+l.dataset.labels, top5:l.dataset.top5, docW:document.documentElement.scrollWidth}; }""")
    ck("[M14] 청산맵 모바일 — 좌열 닫힘 복원으로 .w480-liq-right(실청산·추정)·liq-src 가 .w480-liq-body 의 형제로 존재 · TOP5 라벨 · 넘침 0",
       m14['right'] and m14['src'] and any('liq-right' in k for k in m14['kids']) and m14['labels'] >= 4 and m14['docW'] <= 390, m14)
    try:
        await (await pg.query_selector('.w480-liq-card')).screenshot(path=os.path.join(OUT, PFX + "liqmap_m390.png"))
    except Exception as e:
        print('  liq shot err', e)
    # 청산맵 캡처(공유 카드) — 롱/숏 청산 벽 범례 + OI 간격
    await pg.evaluate(TEXT_HOOK)
    await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq [data-liq-cap]'); if(b) b.click(); }")
    await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && window.CAP && CAP.items && CAP.items.length>0; }", 15)
    await pg.wait_for_timeout(700)
    capL = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; return {name:CAP.name, url: cv&&cv.toDataURL ? cv.toDataURL('image/png') : '', w: cv?cv.width:0, h:cv?cv.height:0, txt:(window.__CAPTXT||[])}; }""")
    save_dataurl(capL.get('url', ''), os.path.join(OUT, PFX + "cap_liqmap.png"))
    tx = capL.get('txt') or []
    oi_txt = [t for t in tx if 'OI' in t]
    ck("[M15] 청산맵 공유 캡처 — 하단 범례에 '롱 청산 벽 (아래)'·'숏 청산 벽 (위)' · 우상단 OI 표기 글자 간격('  OI  ') · 캔버스 w≥900",
       capL.get('w', 0) >= 900 and any('롱 청산 벽' in t for t in tx) and any('숏 청산 벽' in t for t in tx) and any('  OI  ' in t for t in oi_txt),
       {'name': capL.get('name'), 'w': capL.get('w'), 'h': capL.get('h'), 'leg': [t for t in tx if '벽' in t], 'oi': oi_txt})
    await pg.evaluate("()=>{ try{ closeCapModal(); }catch(_){} }")
    await pg.wait_for_timeout(300)

    # [M16] 4xx/콘솔 오류
    ck("[M16] 모바일 라이브 — pageerror 0 · 4xx/5xx(사이트·워커) 0", len(pe) == 0 and len(bad) == 0, {'pe': pe[:3], 'bad': bad[:5]})
    await ctx.close()


async def part2_desktop(b):
    ctx = await b.new_context(viewport={"width": 1440, "height": 900}, user_agent=UA_PC, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
    pg = await ctx.new_page()
    pe, bad = [], []
    pg.on("pageerror", lambda e: pe.append(str(e)[:300]))
    pg.on("response", lambda x: bad.append((x.status, x.url[:140])) if x.status >= 400 and (x.url.startswith(BASE.rstrip('/')) or x.url.startswith(WORKER)) else None)
    await pg.goto(BASE + "?qa=v41279pc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state && document.getElementById('pcNav'))", 40)
    await pg.wait_for_timeout(5000)
    d1 = await pg.evaluate("""()=>{ const nav=[...document.querySelectorAll('#pcNav button')].map(b=>b.textContent.trim().replace(/\\s+/g,' '));
      const tb=document.getElementById('tabbar'); const tbDisp=getComputedStyle(tb).display;
      const nx=document.getElementById('hNextOpen');
      const chips=[...document.querySelectorAll('#homeJump .hj-chip')].map(x=>x.textContent.trim());
      return {nav, tbDisp, refresh:!!document.getElementById('refreshBtn'), menu:!!document.getElementById('menuBtn'), nxHidden:nx?nx.hidden:null, nxTxt:nx?nx.textContent.replace(/\\s+/g,' ').trim():'',
        chips, floors:document.querySelectorAll('.hm-floor').length, ticker:!!document.getElementById('homeTicker'), docW:document.documentElement.scrollWidth,
        qss:[...document.querySelectorAll('#hQuick .q-sess')].map(x=>x.textContent), sbNote:(document.querySelector('.sb-bcap em')||{}).textContent||''}; }""")
    ck("[D1] PC 1440 헤더 — 상단 내비 6개(홈·시장·관심·캘린더·뉴스·모의투자) · 하단 탭바 숨김 · 새로고침 없음 · ☰ 존재 · 넘침 0",
       d1['nav'] == ['홈', '시장', '관심', '캘린더', '뉴스', '모의투자'] and d1['tbDisp'] == 'none' and d1['refresh'] is False and d1['menu'] is True and d1['docW'] <= 1440,
       {'nav': d1['nav'], 'docW': d1['docW']})
    ck("[D2] PC 홈 대청소 — 점프칩 7 · 층 라벨 0 · 전광판 0 · 다음 개장 배너 · 정규장 마감 배지 4+ · sbBoard 부제",
       d1['chips'] and len(d1['chips']) == 7 and d1['floors'] == 0 and not d1['ticker'] and d1['nxHidden'] is False and '다음 개장 12/28(월) 09:00 KST' in d1['nxTxt']
       and d1['qss'].count('정규장 마감') >= 4 and '24H 참고가 · 정규장 종가와 다름' in d1['sbNote'], {'nx': d1['nxTxt'], 'qss': d1['qss'][:5]})
    await pg.screenshot(path=os.path.join(OUT, PFX + "home_pc1440.png"))
    # ☰ 메뉴 (PC)
    await pg.evaluate("()=>document.getElementById('menuBtn').click()")
    await pg.wait_for_timeout(600)
    await pg.screenshot(path=os.path.join(OUT, PFX + "pc_menu.png"))
    d3 = await pg.evaluate("()=>({open:!document.getElementById('mlMenu').hidden, w:Math.round(document.getElementById('mlMenu').getBoundingClientRect().width)})")
    ck("[D3] PC ☰ 전체메뉴 열림 · 폭 360 안쪽 드로어", d3['open'] and 300 <= d3['w'] <= 380, d3)
    await pg.evaluate("()=>document.getElementById('mlMenuClose').click()")
    await pg.wait_for_timeout(400)
    # PC 관심 탭
    await pg.evaluate("()=>document.querySelector('#pcNav button[data-nav=watch]').click()")
    await pg.wait_for_timeout(2200)
    d4 = await pg.evaluate("""()=>({nav:state.nav, tab:state.tab, watchMode:document.getElementById('hdr').classList.contains('watch-mode'), tabsDisp:getComputedStyle(document.getElementById('tabs')).display,
      rows:document.querySelectorAll('#list .row').length, onNav:(document.querySelector('#pcNav button.on')||{dataset:{}}).dataset.nav})""")
    ck("[D4] PC 관심 탭 — 관심종목 화면 · 카테고리 탭 숨김 · 상단 내비 on=watch", d4['nav'] == 'watch' and d4['watchMode'] and d4['tabsDisp'] == 'none' and d4['rows'] >= 5 and d4['onNav'] == 'watch', d4)
    # PC 청산맵 2열
    await pg.goto(BASE + "?nav=market&cat=coin&qa=v41279pcl-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state && state.tab==='coin')", 35)
    await wait_for(pg, "()=>{ const l=document.querySelector('.w480-liq'); return l && l.dataset.top5 && l.dataset.labels; }", 40)
    await pg.wait_for_timeout(1800)
    d5 = await pg.evaluate("""()=>{ const body=document.querySelector('.w480-liq-body'); const left=document.querySelector('.w480-liq-left'), right=document.querySelector('.w480-liq-right');
      const cv=document.querySelector('.w480-liq-cv'), feed=document.querySelector('.w480-liq-feed'), est=document.querySelector('.w480-liq-est');
      const r=(e)=>{ if(!e) return null; const b=e.getBoundingClientRect(); return {x:Math.round(b.x), y:Math.round(b.y), w:Math.round(b.width), h:Math.round(b.height)}; };
      const gtc=getComputedStyle(body).gridTemplateColumns;
      return {body:r(body), left:r(left), right:r(right), cv:r(cv), feed:r(feed), est:r(est), gtc, docW:document.documentElement.scrollWidth}; }""")
    ok5 = (d5['left'] and d5['right'] and d5['right']['x'] >= d5['left']['x'] + d5['left']['w'] - 2 and d5['right']['w'] >= 450
           and d5['cv']['w'] >= 600 and d5['feed']['x'] >= d5['left']['x'] + d5['left']['w'] - 2 and d5['est']['x'] >= d5['left']['x'] + d5['left']['w'] - 2
           and 'px' in d5['gtc'] and len(d5['gtc'].split(' ')) == 2 and d5['right']['x'] + d5['right']['w'] >= 1380)
    ck("[D5] PC 1440 청산맵 2열 — 좌 차트(캔버스 ≥600px) | 우 실청산·추정 표(≥450px · 우측 끝까지 채움) 나란히 · 우측 빈 공간 0 · body 가 2열 grid",
       ok5, {'gtc': d5['gtc'], 'cv': d5['cv'], 'left': d5['left'], 'right': d5['right'], 'feed': d5['feed'], 'est': d5['est'], 'docW': d5['docW']})
    await pg.screenshot(path=os.path.join(OUT, PFX + "pc_liqmap.png"))
    # PC 공유 캡처(청산맵) — 동일 캡처 카드
    await pg.evaluate(TEXT_HOOK)
    await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq [data-liq-cap]'); if(b) b.click(); }")
    await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && window.CAP && CAP.items && CAP.items.length>0; }", 15)
    await pg.wait_for_timeout(700)
    capP = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; return {name:CAP.name, url: cv&&cv.toDataURL ? cv.toDataURL('image/png') : '', w: cv?cv.width:0, h:cv?cv.height:0, txt:(window.__CAPTXT||[])}; }""")
    save_dataurl(capP.get('url', ''), os.path.join(OUT, PFX + "cap_liqmap_pc.png"))
    ck("[D6] PC 청산맵 공유 캡처 — 좌/숏 청산 벽 범례 · OI 간격('  OI  ')",
       capP.get('w', 0) >= 900 and any('롱 청산 벽' in t for t in capP.get('txt', [])) and any('  OI  ' in t for t in capP.get('txt', []) if 'OI' in t),
       {'w': capP.get('w'), 'h': capP.get('h')})
    await pg.evaluate("()=>{ try{ closeCapModal(); }catch(_){} }")
    # PC 종목 상세 — 공식 홈페이지 버튼
    await pg.goto(BASE + "?nav=market&qa=v41279pcs-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state)", 30)
    await pg.wait_for_timeout(2000)
    await pg.evaluate("()=>{ try{ selectTab('stk'); }catch(_){} }")
    await wait_for(pg, "()=>document.querySelectorAll('#list .row').length>10", 25)
    await pg.wait_for_timeout(800)
    await pg.evaluate("()=>{ const el=[...document.querySelectorAll('#list .row')].find(r=>/삼성전자/.test(r.textContent)); if(el) el.click(); }")
    await wait_for(pg, "()=>{ const b=document.getElementById('siteBtn'); return b && b.getBoundingClientRect().width>0; }", 20)
    await pg.wait_for_timeout(700)
    d7 = await pg.evaluate("""()=>{ const b=document.getElementById('siteBtn'); if(!b) return {no:true}; const r=b.getBoundingClientRect();
      return {href:b.getAttribute('href'), w:Math.round(r.width), x:Math.round(r.x), sheetW:Math.round(document.getElementById('sheet').getBoundingClientRect().width)}; }""")
    ck("[D7] PC 종목 상세(삼성전자) — 공식 홈페이지 버튼 표시 · href samsung.com/sec · 우측 도킹/대형 시트(≥700px)",
       d7.get('href') == 'https://www.samsung.com/sec/' and d7.get('sheetW', 0) >= 700, d7)
    await pg.screenshot(path=os.path.join(OUT, PFX + "pc_sheet_samsung.png"))
    await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")

    # [D8] #admin 해시 — PIN 게이트 화면 캡처 (PIN 없이 콘솔 진입은 불가 → /visit 스키마 호환만 W2 로 확인)
    await pg.goto(BASE + "#admin", wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state)", 30)
    await pg.wait_for_timeout(2500)
    d8 = await pg.evaluate("""()=>{ const m=document.getElementById('adminModal')||document.querySelector('[id*=admin]'); return {has: !!m, txt: m?m.textContent.replace(/\\s+/g,' ').trim().slice(0,80):'', bodyHasPin: /PIN|비밀번호|암호/.test(document.body.textContent||'')}; }""")
    await pg.screenshot(path=os.path.join(OUT, PFX + "admin_gate.png"))
    ck("[D8] #admin 해시 → 관리자 PIN 게이트 표시(콘솔은 PLAZA_ADMIN_PIN 시크릿 전용 · 앱에 비밀번호 없음)",
       d8['has'] or d8['bodyHasPin'], d8)
    ck("[D9] PC 라이브 — pageerror 0 · 사이트/워커 4xx/5xx 0", len(pe) == 0 and len(bad) == 0, {'pe': pe[:3], 'bad': bad[:5]})
    await ctx.close()


async def part3_light_lang(b):
    # 라이트 테마 홈 + 4개국어 번역 잔존
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                              user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
    await ctx.add_init_script("try{ localStorage.setItem('ml.settings.3', JSON.stringify({colors:'us',theme:'light',refresh:5000,chartType:'candle'})); }catch(e){}")
    pg = await ctx.new_page()
    await pg.goto(BASE + "?qa=v41279lt-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>!!(window.state)", 40)
    await pg.wait_for_timeout(4500)
    lt = await pg.evaluate("()=>({theme:document.documentElement.dataset.theme, nx:(document.getElementById('hNextOpen')||{}).textContent||'', docW:document.documentElement.scrollWidth})")
    ck("[L1] 라이트 테마 홈 — theme=light · 다음 개장 배너 표시 · 넘침 0", lt['theme'] == 'light' and '다음 개장' in lt['nx'] and lt['docW'] <= 390, lt)
    await pg.screenshot(path=os.path.join(OUT, PFX + "home_m390_light.png"))
    await pg.evaluate("()=>document.getElementById('menuBtn').click()")
    await pg.wait_for_timeout(600)
    await pg.screenshot(path=os.path.join(OUT, PFX + "menu_m390_light.png"))
    lt2 = await pg.evaluate("()=>({open:!document.getElementById('mlMenu').hidden, docW:document.documentElement.scrollWidth})")
    ck("[L2] 라이트 ☰ 메뉴 열림 · 넘침 0", lt2['open'] and lt2['docW'] <= 390, lt2)
    await ctx.close()
    # 다국어 — en/zh/ja 에서 새 라벨이 번역되는지(한글 잔존 0)
    for lang in ('en', 'zh', 'ja'):
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg = await ctx.new_page()
        await pg.goto(BASE + lang + "/?qa=v41279" + lang + "-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
        okw = await wait_for(pg, "()=>!!(window.state)", 30)
        if not okw:
            await pg.goto(BASE + "?lang=" + lang + "&qa=x" + str(int(time.time())), wait_until="domcontentloaded", timeout=60000)
            await wait_for(pg, "()=>!!(window.state)", 30)
        await pg.wait_for_timeout(3500)
        await pg.evaluate("()=>document.getElementById('menuBtn').click()")
        await pg.wait_for_timeout(600)
        lg = await pg.evaluate("""()=>{ const el=document.getElementById('mlMenu'); const tb=document.getElementById('tabbar');
          const txt=(el.textContent+' '+tb.textContent).replace(/\\s+/g,' ');
          const hangul=(txt.match(/[가-힣]+/g)||[]);
          return {lang: (window.ML&&ML.lang)?ML.lang():document.documentElement.lang, hg:hangul.slice(0,8), n:hangul.length, tabs:[...tb.querySelectorAll('button')].map(b=>b.textContent.trim()),
            nx:(document.getElementById('hNextOpen')||{}).textContent||''}; }""")
        ck("[L3-%s] %s — ☰ 메뉴·하단 6탭·다음 개장 배너 번역(한글 잔존 %d개)" % (lang, lang, lg['n']), lg['n'] == 0, lg)
        if lang == 'en':
            await pg.screenshot(path=os.path.join(OUT, PFX + "menu_m390_en.png"))
        await ctx.close()


async def main():
    os.makedirs(SCR, exist_ok=True)
    os.makedirs(DL, exist_ok=True)
    global PART
    if '--part=2' in ARGS: PART = 2
    elif '--part=3' in ARGS: PART = 3
    httpd = start_local() if LOCAL else None
    print("BASE=%s OUT=%s PART=%d" % (BASE, OUT, PART))
    if PART == 1:
        static_worker_checks()
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        if PART == 1:
            await part1_mobile(b)
        elif PART == 2:
            await part2_desktop(b)
        elif PART == 3:
            await part3_light_lang(b)
        await b.close()
    ok = sum(1 for r in RES if r['ok'])
    print("\n=== v4.12.79 PART %d: %d/%d PASS ===" % (PART, ok, len(RES)))
    for r in RES:
        if not r['ok']:
            print("  FAILED:", r['name'], "->", r['info'][:300])
    json.dump(RES, open(os.path.join(SCR, "res_v41279_part%d.json" % PART), "w"), ensure_ascii=False, indent=1)

asyncio.run(main())

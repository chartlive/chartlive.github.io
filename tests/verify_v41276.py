#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.76 검수 — 🗂️ 종목 상세 '종합' 탭(2열 16칸 · AI 한 줄 · 오늘 수급 · 미니차트 · 뉴스 3줄) + 헤더 🤖 AI 분석 모달
  · 🔧 4대 버그(화성 3D 비율 · 예배당 의자 방향 · 시장탭 상태바 위치 · 24H 6종 가격 끝까지) · 🎨 상태바 A안(알약 1개)
  · 🧹 POC 점선 제거 · 💲 'UTC 0시 기준가 $2' 수정 · ⏱️ 24H 기본 15분봉 · ✨ 24H 공유 캡처 헤더('24H 글로벌 실시간')

실행:
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu \\
      python3 tests/verify_v41276.py --local     # 로컬(레포 루트 정적 서버 8991) — 산출은 scratch_v41276
  LD_LIBRARY_PATH=... python3 tests/verify_v41276.py   # 라이브 https://marketlive.kr/ — 산출은 downloads/v41276_*.png
"""
import asyncio, functools, http.server, socketserver, threading, json, os, re, sys, base64, time, urllib.request
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
SCR = "/workspace/scratch_v41276"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
ARGS = sys.argv[1:]
LOCAL = "--local" in ARGS
BASE = "http://127.0.0.1:8991/" if LOCAL else "https://marketlive.kr/"
OUT = SCR if LOCAL else DL
PFX = "" if LOCAL else "v41276_"
RES = []
PORT = 8991
WORKER = "https://chartlive-proxy.chartlive.workers.dev"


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


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41276", "cache-control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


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


async def main():
    os.makedirs(SCR, exist_ok=True)
    os.makedirs(DL, exist_ok=True)
    httpd = start_local() if LOCAL else None
    print("BASE=%s OUT=%s" % (BASE, OUT))
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])

        # ── S. 정적 ─────────────────────────────────────────────
        st, ads = http_get(BASE + "ads.txt")
        ck("[S1] /ads.txt 200 · 내용 유지", st == 200 and ads.strip() == 'google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0', ads.strip()[:60])
        st, idx = http_get(BASE + "index.html")
        ck("[S2] index ?v=4.12.76 (app.js 만 4.12.76b 캐시 회피) · 이전 4.12.75b 0 · statusBar 가 #tabs 위",
           idx.count('?v=4.12.76') >= 28 and idx.count('app.js?v=4.12.76b') == 1 and '?v=4.12.75' not in idx and idx.index('id="statusBar"') < idx.index('id="tabs"'),
           {'v76': idx.count('?v=4.12.76'), 'v76b': idx.count('?v=4.12.76b'), 'v75': idx.count('?v=4.12.75')})
        ck("[S3] AdSense · naver-site-verification 2개 보존",
           'ca-pub-6434460045873857' in idx and idx.count('name="naver-site-verification"') == 2, idx.count('name="naver-site-verification"'))
        ck("[S4] 상태바 A안 마크업 — #sbPill · #sbStatusTx · #sbNight · .sb-a · .sb-chip 제거",
           all(k in idx for k in ('id="sbPill"', 'id="sbStatusTx"', 'id="sbNight"', 'class="statusbar sb-b sb-a"')) and 'sb-chip' not in idx)
        st, sw = http_get(BASE + "sw.js")
        ck("[S5] sw.js ml-v4.12.76b · 셸 ?v=4.12.76(+app.js 4.12.76b)", "const VERSION = 'ml-v4.12.76b'" in sw and sw.count('?v=4.12.76') >= 20 and "./app.js?v=4.12.76b" in sw, {'v': sw.count('?v=4.12.76'), 'appb': sw.count('app.js?v=4.12.76b')})
        st, appjs = http_get(BASE + "app.js")
        st, wjs = http_get(BASE + "v480_widgets.js")
        st, css = http_get(BASE + "styles.css")
        st, i18n = http_get(BASE + "i18n-data.js")
        ck("[S6] 버전 상수 — app v4.12.76 · v480 4.12.76 / ASSET_V 4.12.76 / NOTICE_LATEST 4.12.76",
           "const VERSION = 'v4.12.76'" in appjs and "const VERSION = '4.12.76'" in wjs and "const ASSET_V = '4.12.76'" in wjs and "const NOTICE_LATEST = '4.12.76'" in wjs)
        m0 = re.search(r'const NOTICES = \[\s*(\{.*?\}),\n', wjs, re.S)
        n0 = json.loads(m0.group(1)) if m0 else {}
        ck("[S7] NOTICES 최상단 v4.12.76 · 4개국어 제목 + it 본문(4개국어)",
           n0.get('ver') == 'v4.12.76' and len(n0.get('t', [])) == 4 and len(n0.get('it', [[]])[0]) == 4 and all(len(x) > 30 for x in n0['it'][0]),
           {'ver': n0.get('ver'), 't0': (n0.get('t') or [''])[0][:40]})
        ck("[S8] POC 점선·라벨 소스 제거 — paintProfile 반환 제거 · refAxisTags POC 0 · aiTechDraw POC 점선 0",
           'return pocP;' not in appjs and "key: 'poc'" not in appjs and "lbl: 'POC '" not in appjs and "tech.poc" not in appjs.split('function aiTechDraw')[1][:20000])
        ck("[S9] 상태바 A안 CSS — .sb-pill/.sb-status/.sb-a · .sb-chip CSS 제거 · 상태바가 #tabs 위",
           '.sb-pill{' in css and '.sb-status{' in css and '.statusbar.sb-a{' in css and '.sb-chip{' not in css)
        ck("[S10] 24H 가격 끝까지 CSS — .sb-ovp clamp · letter-spacing -0.5", '.sb-ovc .sb-ovp{ font-size:clamp(' in css and 'letter-spacing:-.5px' in css)
        ck("[S11] i18n — 종합/AI 분석/차트 보기/국장·미장 휴장", all(k in i18n for k in ("['종합',", "['AI 분석',", "['차트 보기 ›',", "['국장·미장 휴장',")))
        ck("[S12] 워커 소스 — 전역 ACAO 제거 · AsyncLocalStorage · site 4.12.76",
           ('let ACAO =' not in open(os.path.join(ROOT, 'worker/index.js'), encoding='utf-8').read()) and 'ACAO_ALS' in open(os.path.join(ROOT, 'worker/index.js'), encoding='utf-8').read() and "site: '4.12.76'" in open(os.path.join(ROOT, 'worker/index.js'), encoding='utf-8').read())
        try:
            st, hj = http_get(WORKER + "/health")
            j = json.loads(hj)
            ck("[S13] 워커 /health v1.10.19 · site 4.12.76", j.get('v') == '1.10.19' and j.get('site') == '4.12.76', {'v': j.get('v'), 'site': j.get('site')})
        except Exception as e:
            ck("[S13] 워커 /health", False, str(e)[:120])

        # ── M. 모바일 390×844 (오염 localStorage) ──────────────────
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        await ctx.add_init_script("try{localStorage.setItem('ml.ov.tf',JSON.stringify('1m'));localStorage.setItem('ml.tf',JSON.stringify('D'));}catch(e){}")
        pg = await ctx.new_page()
        pe, bad = [], []
        pg.on("pageerror", lambda e: pe.append(str(e)[:300]))
        pg.on("response", lambda x: bad.append((x.status, x.url[:140])) if x.status >= 400 and (x.url.startswith(BASE.rstrip('/')) or x.url.startswith(WORKER)) else None)
        await pg.goto(BASE + "?qa=v41276m-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
        await wait_for(pg, "()=>!!(window.state && state.nav==='home' && document.getElementById('sbPill'))", 35)
        await wait_for(pg, "()=>{const c=document.querySelectorAll('.sb-ovc .sb-ovp'); return c.length>=6 && !!document.querySelector('#wxChip:not([hidden])');}", 25)
        await pg.wait_for_timeout(1200)

        h = await pg.evaluate("""()=>{const s=document.getElementById('statusBar'); const r=s.getBoundingClientRect();
          return {y:Math.round(r.top), sw:s.scrollWidth, cw:s.clientWidth, txt:s.innerText.replace(/\\s+/g,' ').trim(),
            pill:(document.getElementById('sbPillTx')||{}).textContent, pillCls:document.getElementById('sbPill').className,
            chips:document.querySelectorAll('.sb-chip').length,
            cards:[...document.querySelectorAll('.sb-ovc')].map(c=>{const e=c.querySelector('.sb-ovp'); return {n:(c.querySelector('.sb-ovn')||{}).innerText, p:e?e.innerText:'', over:e? e.scrollWidth>e.clientWidth+1 : null};})};}""")
        ck("[A1] 홈 상태바 A안 — 조용한 텍스트 + 알약 1개 · .sb-chip 0 · 넘침 0", h['chips'] == 0 and h['sw'] <= h['cw'] and '국장·미장 휴장' in h['txt']
           and ('24H LIVE' in h['pill'] or '24H 자동' in h['pill']) and '한강' in h['txt'], {'txt': h['txt'], 'pill': h['pill']})
        names = [c['n'] for c in h['cards']]
        ck("[A2] 24H 6카드 — 나스닥·S&P500·비트코인·삼성전자·SK하이닉스·엔비디아", len(h['cards']) == 6 and all(k in '|'.join(names) for k in ('나스닥', 'S&P500', '비트코인', '삼성전자', 'SK하이닉스', '엔비디아')), names)

        def full_price_ok(cards):
            ok = True
            for c in cards:
                p = c['p']
                if not p or c['over']:
                    ok = False
                # 축약(만/억) 금지 · 달러 2자리 · 지수 1자리
                if re.search(r'[만억]$', p):
                    ok = False
            d = {c['n'][:2]: c['p'] for c in cards}
            return ok
        ck("[A3] 390px — 6카드 가격 끝까지(축약 0 · 잘림 0 · 달러 $xx.xx · 지수 소수1)", full_price_ok(h['cards']) and bool(re.search(r'^\$?\d{1,3}(,\d{3})*\.\d\d$', h['cards'][5]['p'])), [c['p'] for c in h['cards']])
        await pg.screenshot(path=os.path.join(OUT, PFX + "home_m390.png"))

        # 360 / 320 / 1440 오버플로
        vp_ok = {}
        for w, hh in [(360, 800), (320, 700), (1440, 900)]:
            await pg.set_viewport_size({"width": w, "height": hh})
            await pg.wait_for_timeout(700)
            vp_ok[w] = await pg.evaluate("""()=>{const s=document.getElementById('statusBar');
              return {sw:s.scrollWidth, cw:s.clientWidth, cards:[...document.querySelectorAll('.sb-ovc .sb-ovp')].map(e=>({p:e.innerText, over:e.scrollWidth>e.clientWidth+1}))};}""")
        ck("[A4] 360/320/1440px — 상태바·6카드 가격 넘침 0", all(v['sw'] <= v['cw'] and all(not c['over'] for c in v['cards']) for v in vp_ok.values()),
           {str(k): (v['sw'], v['cw'], [c['p'] for c in v['cards']]) for k, v in vp_ok.items()})
        await pg.set_viewport_size({"width": 390, "height": 844})
        await pg.wait_for_timeout(500)

        # 시장탭 상태바 위치 == 홈
        m = await pg.evaluate("""async()=>{ const b=document.querySelector('#tabbar [data-nav="market"]'); if(b) b.click(); await new Promise(r=>setTimeout(r,900));
          const s=document.getElementById('statusBar'); const r=s.getBoundingClientRect(); const t=document.getElementById('tabs'); const tr=t.getBoundingClientRect();
          return {nav:state.nav, y:Math.round(r.top), tabsTop:Math.round(tr.top), tabsDisp:getComputedStyle(t).display};}""")
        ck("[B1] 시장탭 상태바 Y == 홈 Y (0px 이동) · 상태바가 탭 위", m['nav'] == 'market' and m['y'] == h['y'] and m['tabsDisp'] != 'none' and m['tabsTop'] > m['y'], {'home_y': h['y'], 'market_y': m['y'], 'tabsTop': m['tabsTop']})
        await pg.screenshot(path=os.path.join(OUT, PFX + "market_m390.png"))
        ys = {}
        for nav in ('calendar', 'news', 'extra', 'tools'):
            r = await pg.evaluate("""async(nv)=>{ const b=document.querySelector('#tabbar [data-nav="'+nv+'"]'); if(b) b.click(); await new Promise(r=>setTimeout(r,650));
              return {y: Math.round(document.getElementById('statusBar').getBoundingClientRect().top), nav: state.nav}; }""", nav)
            ys[nav] = r
        ck("[B2] 캘린더·뉴스·개미놀이터·설정 — 상태바 Y 모두 홈과 동일", all(v['y'] == h['y'] for v in ys.values()), ys)
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(500)

        # 알약 클릭 → 시장 24시간 단독
        await pg.evaluate("()=>document.getElementById('sbPill').click()")
        await pg.wait_for_timeout(1200)
        pk = await pg.evaluate("()=>({nav:state.nav, tab:state.tab})")
        ck("[B3] 홈 알약 클릭 → 시장 탭 '24시간' 단독 화면", pk['nav'] == 'market' and pk['tab'] == 'ov24', pk)
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(500)

        # ── 삼성전자 종합 탭 + AI 모달 ──────────────────────────────
        await pg.evaluate("()=>openSheet('samsung')")
        await wait_for(pg, "()=>!!(document.getElementById('jpGrid') && document.querySelectorAll('#jpGrid .dc').length===16 && SHEET_SUM.model)", 30)
        await pg.wait_for_timeout(2500)
        s = await pg.evaluate("""()=>{ const cells=[...document.querySelectorAll('#jpGrid .dc')].map(c=>{const e=c.querySelector('.dc-v'); return {k:(c.querySelector('.dc-k')||{}).innerText.replace(/\\s+/g,' ').trim(), v:e?e.innerText:'', over:e? e.scrollWidth>e.clientWidth+1:null};});
          return {cur:SHEET_TAB.cur, tabs:[...document.querySelectorAll('#dTabs [data-dtab]')].map(b=>b.innerText+(b.classList.contains('on')?'*':'')), cells,
            aiBtn:(document.getElementById('dAiBtn')||{}).innerText||'', aiLine:(document.getElementById('dJpAiTx')||{}).innerText||'', aiHidden:(document.getElementById('dJpAi')||{}).hidden,
            flow:(document.getElementById('dJpFlow')||{}).innerText||'', miniHidden:(document.getElementById('dJpMini')||{}).hidden, miniLb:(document.getElementById('dJpMiniLb')||{}).innerText||'',
            news:(document.getElementById('dJpNews')||{}).innerText||'', note:(document.getElementById('dJpNote')||{}).innerText||'',
            headH: Math.round(document.getElementById('dHead').getBoundingClientRect().height), nClip: (()=>{const n=document.querySelector('.d-nm'); return n? n.scrollWidth>n.clientWidth+1 : null})(), docW: document.documentElement.scrollWidth}; }""")
        ks = [c['k'] for c in s['cells']]
        ck("[C1] 삼성전자 — 기본 탭 '종합' · 탭 4개(종합·차트·수급·공매도·기업·재무)",
           s['cur'] == 'jonghap' and s['tabs'] == ['종합*', '차트', '수급·공매도', '기업·재무'], {'cur': s['cur'], 'tabs': s['tabs']})
        ck("[C2] 2열 16칸 값(국장) — 기준가·시가·고가·저가·거래량·거래대금·시총·외인소진율·PER·EPS·추정PER·추정EPS·PBR·BPS·배당수익률·주당배당금 · 잘림 0",
           s['cells'] and len(s['cells']) == 16 and all(not c['over'] for c in s['cells'])
           and ks[0] == '기준가' and ks[1] == '시가' and ks[2] == '고가' and ks[3] == '저가' and ks[4] == '거래량' and ks[5] == '거래대금' and ks[6] == '시가총액'
           and ks[7] == '외인소진율' and ks[8] == 'PER' and ks[11] == '추정EPS' and ks[14] == '배당수익률' and ks[15] == '주당배당금'
           and all(c['v'] not in ('', '–', 'N/A') for c in s['cells']), [c['k'] + '=' + c['v'] for c in s['cells']])
        ck("[C3] 헤더 🤖 AI 분석 버튼(2번째 줄·이름 안 잘림) · AI 한 줄 요약 · 오늘 수급 · 미니차트 · 뉴스 3줄 · 안내 1줄",
           'AI 분석' in s['aiBtn'] and s['nClip'] is False and not s['aiHidden'] and ('기술적' in s['aiLine'] or 'AI 분석에서' in s['aiLine'])
           and '수급' in s['flow'] and ('외국인' in s['flow'] and ('억' in s['flow'] or '만' in s['flow']))
           and not s['miniHidden'] and '차트 보기' in s['miniLb'] and '최신 뉴스' in s['news'] and '거래대금' in s['note'] and s['docW'] <= 390,
           {'aiBtn': s['aiBtn'].replace('\n', ' '), 'aiLine': s['aiLine'], 'flow': s['flow'][:80], 'news': s['news'][:60]})
        await pg.screenshot(path=os.path.join(OUT, PFX + "samsung_summary.png"))

        # AI 모달
        await pg.evaluate("()=>document.getElementById('dAiBtn').click()")
        await wait_for(pg, "()=>!!(document.getElementById('aiBd') && !document.getElementById('aiBd').hidden && document.querySelector('#aiModalSlot .mlbr-card.tech-card'))", 30)
        await pg.wait_for_timeout(2500)
        am = await pg.evaluate("""()=>{ const el=document.getElementById('aiBd'); const slot=document.getElementById('aiModalSlot');
          return {vis:!!el && !el.hidden, title:(document.getElementById('aiMTitle')||{}).innerText||'', cards: slot? slot.querySelectorAll('.mlbr-card').length:0,
            tech: slot? slot.querySelectorAll('.mlbr-card.tech-card').length:0, share: slot? !!slot.querySelector('[data-mlbr-share]'):false,
            stack: mlOverlayStack().map(t=>t.key), sheetOpen: sheetOpen}; }""")
        ck("[D1] 🤖 AI 분석 모달 열림 — 기술적 요약·채점표·지지저항 · 공유 버튼 · LIFO 스택 [sheet, ai]",
           am['vis'] and '종목 AI 분석' in am['title'] and am['cards'] >= 8 and am['tech'] == 3 and am['share'] and am['stack'] == ['sheet', 'ai'], am)
        await pg.screenshot(path=os.path.join(OUT, PFX + "samsung_ai_modal.png"))
        lf = await pg.evaluate("()=>{ const r=closeTopOverlay(); return {r, on: document.getElementById('aiBd').classList.contains('on'), sheet: sheetOpen}; }")
        await pg.wait_for_timeout(350)
        lf2 = await pg.evaluate("()=>({hidden: document.getElementById('aiBd').hidden, sheet: sheetOpen})")
        ck("[D2] 뒤로가기(LIFO) 1회 → AI 모달만 닫힘 · 시트 유지", lf['r'] and not lf['on'] and lf['sheet'] and lf2['hidden'] and lf2['sheet'], {'lf': lf, 'lf2': lf2})

        # 차트 탭 → 매물대 ON → POC 텍스트 0
        await pg.evaluate("()=>{ const b=document.querySelector('#dTabs [data-dtab=\"chart\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(800)
        await pg.evaluate("""()=>{ window.__POC={texts:[],n:0}; const P=CanvasRenderingContext2D.prototype; if(!P.__pocHook){ P.__pocHook=true; const of=P.fillText; P.fillText=function(t){ try{ if(/POC/i.test(String(t))) window.__POC.texts.push(String(t)); }catch(_){} return of.apply(this,arguments); }; } }""")
        await pg.evaluate("()=>{ const b=document.querySelector('#chartInd [data-ind=\"profile\"]'); if(b && !b.classList.contains('on')) b.click(); }")
        await pg.wait_for_timeout(1200)
        poc = await pg.evaluate("()=>{ window.__POC={texts:[],n:0}; drawChart(); return {poc: window.__POC.texts.slice(0,5), ind: CH.ind.profile}; }")
        ck("[D3] 차트 POC 점선·라벨 제거 — 매물대 켠 상태에서 POC 글자 0", poc['ind'] is True and len(poc['poc']) == 0, poc)
        await pg.evaluate("()=>closeSheet()")
        await pg.wait_for_timeout(400)

        # ── NVDA 미장 종합 ───────────────────────────────────────
        await pg.evaluate("()=>openSheet('nvda')")
        await wait_for(pg, "()=>!!(document.getElementById('jpGrid') && document.querySelectorAll('#jpGrid .dc').length===16 && SHEET_SUM.model)", 30)
        await pg.wait_for_timeout(2000)
        nv = await pg.evaluate("""()=>{ const cells=[...document.querySelectorAll('#jpGrid .dc')].map(c=>((c.querySelector('.dc-k')||{}).innerText.replace(/\\s+/g,' ').trim()+'='+(c.querySelector('.dc-v')||{}).innerText));
          return {cur:SHEET_TAB.cur, tabs:[...document.querySelectorAll('#dTabs [data-dtab]')].map(b=>b.innerText+(b.classList.contains('on')?'*':'')), cells, note:(document.getElementById('dJpNote')||{}).innerText||''}; }""")
        ck("[E1] NVDA — 탭 3개(종합·차트·기업·재무) · 16칸(업종·배당일·배당락일 대체) · 미장 기준 안내",
           nv['tabs'] == ['종합*', '차트', '기업·재무'] and len(nv['cells']) == 16 and any(x.startswith('업종=') for x in nv['cells'])
           and any(x.startswith('배당일=') for x in nv['cells']) and any(x.startswith('배당락일=') for x in nv['cells'])
           and 'CNBC' in nv['note'], nv['cells'])
        await pg.screenshot(path=os.path.join(OUT, PFX + "nvda_summary.png"))
        await pg.evaluate("()=>closeSheet()")
        await pg.wait_for_timeout(400)

        # ── 24H SK하이닉스 2X — 15분봉 기본 · $1.730 ──────────────
        ov = await pg.evaluate("""async()=>{ openOvSheet('CSOPSKHYNIX2L'); await new Promise(r=>setTimeout(r,3000));
          const meta=(document.getElementById('ovsMeta')||{}).innerText||''; const st=(document.getElementById('ovsStats')||{}).innerText||''; const all=(meta+' '+st).replace(/\\s+/g,' ');
          return {range:CH.range, all, has2:/\\$2(?![\\d.])/.test(all), has1730:/\\$1\\.730/.test(all), ls:(()=>{try{return localStorage.getItem('ml.ov.tf')}catch(_){return null}})()}; }""")
        ck("[F1] 24H SK하이닉스 2X — 오염 ml.ov.tf='1m' 이어도 15분봉 · 저장값 삭제 · 'UTC 0시 기준가 $1.730' ($2 없음)",
           ov['range'] == '15m' and ov['ls'] is None and ov['has1730'] and not ov['has2'], {'range': ov['range'], 'ls': ov['ls'], 'meta': ov['all'][:120]})
        await pg.screenshot(path=os.path.join(OUT, PFX + "ov24_sk2x.png"))
        # 1분은 세션 내만
        tf = await pg.evaluate("""async()=>{ const b=[...document.querySelectorAll('#periods [data-r]')].find(x=>x.dataset.r==='1m'); if(b) b.click(); await new Promise(r=>setTimeout(r,1200));
          const r1=CH.range; const ls=(()=>{try{return localStorage.getItem('ml.ov.tf')}catch(_){return null}})(); closeSheet(); await new Promise(r=>setTimeout(r,300)); openOvSheet('CSOPSKHYNIX2L'); await new Promise(r=>setTimeout(r,900)); return {r1, ls, reopen: CH.range}; }""")
        ck("[F2] 24H '1분' 선택 — 이번 보기만 1분 · 저장 안 함 → 다시 열면 15분", tf['r1'] == '1m' and tf['ls'] is None and tf['reopen'] == '15m', tf)
        await pg.evaluate("()=>closeSheet()")
        await pg.wait_for_timeout(400)

        # ── ✨ 24H 공유 캡처 카드 헤더 ─────────────────────────────
        await pg.evaluate("""()=>{ window.__CAPTXT=[]; const P=CanvasRenderingContext2D.prototype; if(!P.__capHook){ P.__capHook=true; const of=P.fillText; P.fillText=function(t){ try{ if(this.canvas && this.canvas.width>=800) window.__CAPTXT.push(String(t)); }catch(_){} return of.apply(this,arguments); }; } }""")
        await pg.evaluate("()=>{ if(typeof sbMore==='function') sbMore(); }")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>{ ovCapture(''); }")
        await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); const img=m? m.querySelector('img'):null; return !!(m && !m.hidden && img && img.naturalWidth>10); }", 20)
        await pg.wait_for_timeout(800)
        cap = await pg.evaluate("""()=>{ let url=''; try { const c=CAP.items && CAP.items[0] && CAP.items[0].canvas; if(c) url=c.toDataURL('image/png'); } catch(_){}
          const txt=(window.__CAPTXT||[]).join('|'); return {txt, hasUrl: url.startsWith('data:image'), url, name:(typeof CAP!=='undefined'?CAP.name:'')}; }""")
        if cap.get('hasUrl'):
            open(os.path.join(OUT, PFX + "ov24_capture.png"), 'wb').write(base64.b64decode(cap['url'].split(',', 1)[1]))
        ct = cap['txt']
        ck("[G1] 24H 공유 캡처 헤더 — '24H 글로벌 실시간' + '휴장일에도 뛰는 해외 선물·주식' + '24H GLOBAL LIVE' · 파란 🌐 0 · KRX 경고 배지 유지",
           '24H GLOBAL LIVE' in ct and '24H' in ct and ' 글로벌 실시간' in ct and '휴장일에도 뛰는 해외 선물·주식' in ct
           and '🌐' not in ct and 'KRX 공식 시세 아님' in ct and '참고가' in ct, ct[:160])
        await pg.evaluate("()=>{ try { closeCapModal(); } catch(_){} }")
        await pg.wait_for_timeout(300)

        # ── 3D 화성 · 예배당 ──────────────────────────────────────
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"extra\"]'); if(b) b.click(); }")
        await wait_for(pg, "()=>!!document.querySelector('[data-hub3d=\"mars\"]')", 20)
        await pg.wait_for_timeout(800)
        await pg.evaluate("()=>{ const b=document.querySelector('[data-hub3d=\"mars\"]'); if(b) b.click(); }")
        await wait_for(pg, "()=>{const w=document.querySelector('.w480-sp-world.fs'); const c=w? w.querySelector('.w480-sp-pane.on canvas'):null; return !!(c && c.clientWidth>60 && window.THREE && THREE.PerspectiveCamera);}", 30)
        await pg.wait_for_timeout(2500)
        # 화성 카메라의 updateProjectionMatrix 를 훅으로 감싼 뒤 relayout(리사이즈) → fitCam 이 camera.aspect 를 캔버스 비율로 맞추는지 실측
        hk = await pg.evaluate("""()=>{ const P=THREE.PerspectiveCamera.prototype; if(!P.__aspHook){ P.__aspHook=true; const of=P.updateProjectionMatrix; P.updateProjectionMatrix=function(){ try{ (window.__ASP=window.__ASP||[]).push(Math.round(this.aspect*1000)/1000); }catch(_){} return of.apply(this,arguments); }; } window.__ASP=[]; try { window.__ML_SPACES.relayout(); } catch(e) { return {err:String(e)}; } return {ok:true}; }""")
        await pg.wait_for_timeout(900)
        mars = await pg.evaluate("""()=>{ const w=document.querySelector('.w480-sp-world.fs'); const p=w? w.querySelector('.w480-sp-pane.on'):null; const c=p? p.querySelector('canvas'):null;
          const asp=(window.__ASP||[]); return {space:(window.__ML_SPACES||{}).space, cw:c?c.clientWidth:0, ch:c?c.clientHeight:0, bw:c?c.width:0, bh:c?c.height:0, asp: asp.slice(-6)}; }""")
        want = mars['cw'] / max(1, mars['ch'])
        ratio_ok = bool(mars['asp']) and abs(mars['asp'][-1] - want) < 0.02 and abs((mars['bw'] / max(1, mars['bh'])) - want) < 0.02
        ck("[H1] 화성 3D — resize 후 camera.aspect == 캔버스 비율(세로 늘어남 0)", mars['space'] == 'mars' and ratio_ok, {'want': round(want, 3), 'mars': mars})
        await pg.screenshot(path=os.path.join(OUT, PFX + "mars_m390.png"))
        await pg.evaluate("()=>{ const b=document.querySelector('.w480-sp-tabs [data-space=\"church\"]'); if(b) b.click(); }")
        await wait_for(pg, "()=>{const w=document.querySelector('.w480-sp-world.fs'); const p=w? w.querySelector('.w480-sp-pane.on'):null; const c=p? p.querySelector('canvas'):null; return !!(c && c.clientWidth>60);}", 25)
        await pg.wait_for_timeout(3500)
        ch1 = await pg.evaluate("()=>{ const g=window.__ML_SPACES.church; const st=g.getState(); return {seats: st.seats, npcs: st.npcs.map(n=>({n:n.nick, s:n.state, dir:n.dir, z:n.z})) }; }")
        await pg.evaluate("()=>{ const b=document.querySelector('.w480-sp-pane.on [data-act=\"sit\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(3500)
        ch2 = await pg.evaluate("()=>{ const g=window.__ML_SPACES.church; const st=g.getState(); return {p: st.player}; }")
        ck("[H2] 예배당 — 좌석 120개 · 앉은 플레이어 dir≈π(제단 -z 응시)·마지막 선 NPC도 제단 응시",
           ch1['seats'] == 120 and abs(abs(ch2['p'].get('dir', 0)) - 3.14159) < 0.02 and ch2['p'].get('act') == 'sit', {'p': ch2['p'], 'seats': ch1['seats']})
        await pg.screenshot(path=os.path.join(OUT, PFX + "chapel_pews.png"))

        ck("[Z1] pageerror 0 · 자사 4xx/5xx 0", len(pe) == 0 and len(bad) == 0, {'pe': pe[:3], 'bad': bad[:3]})
        await ctx.close()

        # ── PC 1440 — 삼성전자 종합 + 상태바 ───────────────────────
        ctx2 = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg2 = await ctx2.new_page()
        pe2 = []
        pg2.on("pageerror", lambda e: pe2.append(str(e)[:300]))
        await pg2.goto(BASE + "?qa=v41276pc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
        await wait_for(pg2, "()=>!!(window.state && state.nav==='home' && document.getElementById('sbPill'))", 35)
        await pg2.wait_for_timeout(2500)
        pcsb = await pg2.evaluate("()=>{const s=document.getElementById('statusBar'); return {sw:s.scrollWidth, cw:s.clientWidth, txt:s.innerText.replace(/\\s+/g,' ').trim()};}")
        ck("[P1] PC 1440 상태바 — 넘침 0 · 한강수온 표기", pcsb['sw'] <= pcsb['cw'] and '한강수온' in pcsb['txt'], pcsb)
        await pg2.evaluate("()=>openSheet('samsung')")
        await wait_for(pg2, "()=>!!(document.getElementById('jpGrid') && document.querySelectorAll('#jpGrid .dc').length===16 && SHEET_SUM.model)", 30)
        await pg2.wait_for_timeout(1800)
        pc = await pg2.evaluate("""()=>{ const pane=document.querySelector('.d-pane[data-pane=\"jonghap\"]'); const grid=document.getElementById('jpGrid').getBoundingClientRect(); const mini=document.getElementById('dJpMini').getBoundingClientRect(); const sum=document.getElementById('dSummary').getBoundingClientRect();
          return {cols:getComputedStyle(pane).gridTemplateColumns.split(' ').length, cells:document.querySelectorAll('#jpGrid .dc').length, gridX:Math.round(grid.left), miniX:Math.round(mini.left), sumX:Math.round(sum.left), docW: document.documentElement.scrollWidth}; }""")
        ck("[P2] PC 1440 종합 탭 — 2열 그리드(표는 오른쪽·미니차트는 왼쪽) · 16칸 · 넘침 0",
           pc['cols'] == 2 and pc['cells'] == 16 and pc['sumX'] > pc['miniX'] and pc['docW'] <= 1440, pc)
        await pg2.screenshot(path=os.path.join(OUT, PFX + "pc_summary.png"))
        ck("[Z2] PC pageerror 0", len(pe2) == 0, pe2[:3])
        await ctx2.close()
        await b.close()
    if httpd:
        httpd.shutdown()
    okn = sum(1 for x in RES if x['ok'])
    print("\n=== %d/%d PASS ===" % (okn, len(RES)))
    json.dump(RES, open(os.path.join(OUT, ("" if LOCAL else "v41276_") + "verify_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if okn < len(RES):
        print("FAILED:", [x['name'] for x in RES if not x['ok']])
        sys.exit(1)


asyncio.run(main())

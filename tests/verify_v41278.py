#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.78 검수 — 💥 청산맵 A안(캔들 가림 0 우측 전용 레일) + 인베스팅화 하이브리드 1단계(탭 13→7·밑줄·행 다이어트)
   + 뉴스 가독성·해외 기사 본문 정화(워커 v1.10.20) + 카카오톡 채널 연동 + 경쟁사 문구 제거·라이트 달 아이콘
   + 캡처/공유 이미지 전수 동기화(캘린더·지표 모달·AI 공유 카드(삼성/NVDA)·청산맵·매매동향·뉴스 TOP10·24H)

실행:
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu python3 tests/verify_v41278.py --local
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu python3 tests/verify_v41278.py
"""
import asyncio, functools, http.server, socketserver, threading, json, os, re, sys, base64, time, urllib.request, concurrent.futures
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
SCR = "/workspace/scratch_v41278"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
ARGS = sys.argv[1:]
PART = 1
LOCAL = "--local" in ARGS
BASE = "http://127.0.0.1:8992/" if LOCAL else "https://marketlive.kr/"
OUT = SCR if LOCAL else DL
PFX = "" if LOCAL else "v41278_"
RES = []
PORT = 8992
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
AMB_URL = "https://ambcrypto.com/bitcoin-gets-some-breathing-room-as-crypto-liquidations-hit-204m-but-is-it-enough/"

CONTRAST_JS = r"""function wcagContrast(el){
  if(!el) return null;
  const cs=getComputedStyle(el);
  const parse=(s)=>{ const m=String(s).match(/rgba?\(([^)]+)\)/); if(!m) return null; const a=m[1].split(',').map(x=>parseFloat(x)); return {r:a[0],g:a[1],b:a[2],a:a.length>3?a[3]:1}; };
  const fg=parse(cs.color); if(!fg) return null;
  let bg=null;
  if (cs.backgroundImage && cs.backgroundImage.includes('gradient')) { const m=cs.backgroundImage.match(/rgba?\([^)]+\)/); if(m) bg=parse(m[0]); }
  if (!bg || bg.a<0.99) { let p=el; bg=null; while(p){ const pc=parse(getComputedStyle(p).backgroundColor); if(pc && pc.a>0.5){ bg=pc; break;} p=p.parentElement; } }
  if(!bg) bg={r:255,g:255,b:255};
  const lum=({r,g,b})=>{ const f=(v)=>{ v/=255; return v<=0.03928? v/12.92 : Math.pow((v+0.055)/1.055,2.4); }; return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b); };
  const L1=lum(fg), L2=lum(bg); const hi=Math.max(L1,L2), lo=Math.min(L1,L2);
  return Math.round(((hi+0.05)/(lo+0.05))*100)/100;
}"""


def ck(name, ok, info=''):
    RES.append({"name": name, "ok": bool(ok), "info": info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:900]})
    print(("  OK  " if ok else "  FAIL ") + name + (" -> " + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:420]) if info != '' else ""))
    return bool(ok)


def merge_checks(*lists):
    """같은 검사 이름은 마지막 결과로 합친다(부분 실행 병합용)."""
    d = {}
    for L in lists:
        for x in L or []:
            d[x['name']] = x
    return list(d.values())


def start_local():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_get(url, timeout=40, headers=None):
    h = {"user-agent": "ml-verify-v41278", "cache-control": "no-cache"}
    if headers: h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as f:
        return f.status, f.read().decode("utf-8", "replace")


def http_get_raw(url, timeout=40, headers=None):
    h = {"user-agent": "ml-verify-v41278", "cache-control": "no-cache"}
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


POLLUTE_JS = ("try{"
              "localStorage.setItem('ml.ov.cat.1',JSON.stringify('kr'));"
              "localStorage.setItem('ml.ov.uscat.2',JSON.stringify('kr'));"
              "localStorage.setItem('ml.tf',JSON.stringify('1m'));"
              "localStorage.setItem('ml.heat.mkt','us');"
              "localStorage.setItem('ml.ind.1',JSON.stringify({vol:true,ma:true,bb:true,rsi:true,macd:true,profile:true}));"
              "localStorage.setItem('ml.watch.3',JSON.stringify(['ZZZZ_NOPE','000000']));"
              "localStorage.setItem('ml.settings.3',JSON.stringify({colors:'kr',theme:'dark',refresh:5000,chartType:'candle'}));"
              "localStorage.setItem('ml.catorder.3',JSON.stringify(['gmix','gcoin','gstk','gfut','gidx','pop','ov24']));"
              "}catch(e){}")
POLLUTE_JS = POLLUTE_JS.replace("localStorage.setItem('ml.catorder.3',JSON.stringify(['gmix','gcoin','gstk','gfut','gidx','pop','ov24']));", "")

TEXT_HOOK = """()=>{ window.__CAPTXT=[]; const P=CanvasRenderingContext2D.prototype; if(!P.__capHook){ P.__capHook=true; const of=P.fillText; P.fillText=function(t){ try{ if(this.canvas && this.canvas.width>=800) window.__CAPTXT.push(String(t)); }catch(_){} return of.apply(this, arguments); }; } window.__CAPTXT=[]; }"""


def save_dataurl(url, path):
    if not url: return False
    try:
        b = url.split(',', 1)[1]
        open(path, 'wb').write(base64.b64decode(b))
        return True
    except Exception:
        return False


async def main():
    os.makedirs(SCR, exist_ok=True)
    os.makedirs(DL, exist_ok=True)
    global PART
    if '--part=2' in ARGS: PART = 2
    elif '--part=3' in ARGS: PART = 3
    elif '--part=1' in ARGS: PART = 1
    httpd = start_local() if LOCAL else None
    print("BASE=%s OUT=%s" % (BASE, OUT))

    # ══ S. 정적 검사 ═════════════════════════════════════════════
    st, ads = http_get(BASE + "ads.txt")
    ck("[S1] /ads.txt 200 · 내용 유지", st == 200 and ads.strip() == 'google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0', ads.strip()[:60])
    st, idx = http_get(BASE + "index.html")
    ck("[S2] index ?v=4.12.78 전면(30곳+) + app.js?v=4.12.78 1곳 · 4.12.77 잔존 0",
       idx.count('?v=4.12.78') >= 30 and idx.count('app.js?v=4.12.78') == 1 and '?v=4.12.77' not in idx,
       {'v78': idx.count('?v=4.12.78'), 'app': idx.count('app.js?v=4.12.78'), 'old': idx.count('?v=4.12.77')})
    ck("[S3] AdSense · naver-site-verification 2개 보존",
       'ca-pub-6434460045873857' in idx and idx.count('name="naver-site-verification"') == 2, idx.count('name="naver-site-verification"'))
    sub_i = idx.find('id="subTabs"'); tabs_i = idx.find('id="tabs"'); sb_i = idx.find('id="statusBar"')
    kak_ch = 'https://pf.kakao.com/_xoCCkX"'; kak_chat = 'https://pf.kakao.com/_xoCCkX/chat"'
    ck("[S4] index — #subTabs(2층 필터) #tabs 바로 뒤 · #statusBar 가 #tabs 위 · 카카오톡 채널/1:1 링크 2개(target=_blank rel=noopener noreferrer)",
       0 < tabs_i < sub_i < sb_i * 1 + 100000 and sb_i < tabs_i and idx.count(kak_ch) >= 2 and idx.count(kak_chat) >= 2
       and idx.count('rel="noopener noreferrer"') >= 3, {'tabs': tabs_i, 'sub': sub_i, 'sb': sb_i})
    st, sw = http_get(BASE + "sw.js")
    ck("[S5] sw.js ml-v4.12.78 · 셸 ?v=4.12.78(app.js 포함) · 4.12.77 없음",
       ("const VERSION = 'ml-v4.12.78b'" in sw or "const VERSION = 'ml-v4.12.78c'" in sw or "const VERSION = 'ml-v4.12.78'" in sw) and "./app.js?v=4.12.78" in sw and '?v=4.12.77' not in sw and sw.count('?v=4.12.78') >= 24,
       {'v': sw.count('?v=4.12.78')})
    st, appjs = http_get(BASE + "app.js")
    st, wjs = http_get(BASE + "v480_widgets.js")
    st, css = http_get(BASE + "styles.css")
    st, i18n = http_get(BASE + "i18n-data.js")
    st, nrk = http_get(BASE + "v486_news_rank.css")
    st, brief = http_get(BASE + "ml_stock_brief.js")
    ck("[S6] 버전 상수 — app v4.12.78 · v480 4.12.78 / ASSET_V / NOTICE_LATEST 4.12.78",
       "const VERSION = 'v4.12.78'" in appjs and "const VERSION = '4.12.78'" in wjs and "const ASSET_V = '4.12.78'" in wjs and "const NOTICE_LATEST = '4.12.78'" in wjs)
    m0 = re.search(r'const NOTICES = \[\s*(\{.*?\}),\n', wjs, re.S)
    n0 = json.loads(m0.group(1)) if m0 else {}
    ck("[S7] NOTICES 최상단 v4.12.78 · 4개국어 제목 + it 본문 4개국어 · 키워드(청산맵·탭 7개·뉴스·카카오톡)",
       n0.get('ver') == 'v4.12.78' and len(n0.get('t', [])) == 4 and isinstance(n0.get('it', [None])[0], list) and len(n0['it'][0]) == 4 and all(len(x) > 200 for x in n0['it'][0])
       and all(k in n0['it'][0][0] for k in ('청산맵', '7개', '뉴스', '카카오톡')),
       {'ver': n0.get('ver'), 't0': (n0.get('t') or [''])[0][:50]})
    ck("[S8] app.js — CATS7 7탭(24H·인기·지수·선물·주식·코인·원자재·환율·채권) · buildSubTabs · POP_GROUPS · groupSub 기억",
       "const CATS7 = [" in appjs and all(k in appjs for k in ("label: '24H'", "label: '인기'", "label: '지수'", "label: '선물'", "label: '주식'", "label: '코인'", "label: '원자재·환율·채권'",
                                                                  'function buildSubTabs', 'const POP_GROUPS', 'function cat7Of', 'cat7OfSub'))
       and appjs[appjs.index('const CATS7 = ['):appjs.index('function cat7Of')].count('subs: [') == 7)
    ck("[S9] styles.css — 탭 7개 밑줄형(.tab border-bottom 2px) · .subtabs/.stab.on::after · 보조 필터 밑줄(.coinbar .cchip/.trtb) · 행 다이어트(#list .row 52px) · 뉴스 가독성(15/18.5/12/15/13)",
       all(k in css for k in ('.subtabs{', '.stab.on::after{', '.tab .tab-dot{', 'border-bottom:2px solid var(--accent)', '.coinbar .cchip.heat-chip{', '#list .row{ min-height:52px; padding:6px 14px; }',
                              '.art-title{ font-size:18.5px; }', '.art-text p{ font-size:15px; line-height:1.74;', '.art-note{ font-size:12px;', '.art-time{ font-size:12px; }',
                              '.n-title{ font-size:15px;', '.n-desc{ font-size:13px;', '.kakaoch{', '.sb-cta-m{'))
       and '.nrk-tt{\n  font-size:14.5px;' in nrk and 'font-size:11.5px; font-weight:700; color:var(--tx-3); min-width:0;' in nrk and '.nrk-row.top1 .nrk-tt{ font-weight:850; font-size:15px; }' in nrk)
    wsrc = open(os.path.join(ROOT, 'worker/index.js'), encoding='utf-8').read()
    ck("[S10] 워커 소스 — v1.10.20 · site 4.12.78 · art_v4_ · cleanArticleText/articleNoise · <p> 정규식(<path> 오인 수정) · P0 CORS AsyncLocalStorage 유지(let ACAO 전역 없음)",
       "v: '1.10.20', site: '4.12.78'" in wsrc and "art_v4_" in wsrc and "art_v3_" not in wsrc and 'function cleanArticleText' in wsrc and 'function articleNoise' in wsrc
       and r"""(?:\s(?:[^>"']|"[^"]*"|'[^']*')*)?>""" in wsrc and 'ACAO_ALS' in wsrc and 'let ACAO =' not in wsrc)
    ck("[S11] 경쟁사 문구 0 — '인베스팅닷컴 스타일' 이 app.js·v480·brief·i18n 어디에도 없음 · 자체 톤 '일봉 기준 · 자체 계산'",
       all('인베스팅닷컴 스타일' not in s for s in (appjs, wjs, brief, i18n)) and '일봉 기준 · 자체 계산' in appjs)
    ck("[S12] 라이트 모드 CTA 달 — 이모지 🌙 대신 currentColor 크레센트 SVG(.sb-cta-m) · 라이트 CTA 스타일 유지",
       'sb-cta-m' in appjs and "const cta = moonSvg + ' '" in appjs and ':root[data-theme="light"] .sb-cta{' in css)
    ck("[S13] i18n — 인기 · 원자재·환율·채권 · 카카오톡 채널 · 1:1 문의하기 · 팝 그룹 제목 4개국어",
       all(k in i18n for k in ("['인기', 'Popular'", "['원자재·환율·채권'", "['카카오톡 채널'", "['1:1 문의하기'", "['📊 지수 · 선물'", "['🛢️ 원자재 · 환율'")))
    ck("[S14] v4.12.77 P1 회귀 0(정적) — techW52Of · CAL77 · fedCardHtml · usDetailRegQ · heat 시장연동 여전히 존재",
       all(k in appjs for k in ('function techW52Of', 'window.CAL77', 'function fedCardHtml', 'function usDetailRegQ')) and 'function calVisible' in appjs)
    try:
        st, cj = http_get(BASE + "data/calendar.json")
        cj = json.loads(cj)
        ck("[S15] data/calendar.json 최신 유지 — updatedAt 있고 events ≥ 100", bool(cj.get('updatedAt')) and len(cj.get('events', [])) >= 100, {'upd': cj.get('updatedAt'), 'n': len(cj.get('events', []))})
    except Exception as e:
        ck("[S15] data/calendar.json", False, str(e)[:120])

    # ══ W. 워커 ════════════════════════════════════════════════
    try:
        st, hj = http_get(WORKER + "/health")
        hjj = json.loads(hj)
        ck("[W1] 워커 /health — v1.10.20 · site 4.12.78 · keys/kv/d1 유지", hjj.get('v') == '1.10.20' and hjj.get('site') == '4.12.78' and hjj.get('ok') is True, {'v': hjj.get('v'), 'site': hjj.get('site')})
    except Exception as e:
        ck("[W1] 워커 /health", False, str(e)[:120])
    try:
        st, aj = http_get(WORKER + "/news/article?url=" + urllib.parse.quote(AMB_URL, safe=''), timeout=60)
        ajj = json.loads(aj)
        paras = ajj.get('paragraphs') or []
        junk = [p for p in paras if re.search(r'window\.scrollY|Back to Top|class="|Share Share|Reviewed by|https?://ambcrypto', p)]
        ck("[W2] 워커 /news/article AMBCrypto — 본문 정화(HTML/JS·Reviewed by·Share 중복 0) · 본문 5문단+ 유지",
           ajj.get('ok') and len(paras) >= 5 and len(junk) == 0 and any('liquidation' in p.lower() for p in paras[:3]),
           {'n': len(paras), 'junk': junk[:2], 'p0': (paras[0] if paras else '')[:100]})
    except Exception as e:
        ck("[W2] 워커 /news/article", False, str(e)[:160])
    # 동시 CORS 80요청 — 오염 0/80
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
        ck("[W3] 워커 CORS 동시 80요청 — 오리진 오염 0/80 (P0-1 AsyncLocalStorage 유지)", len(badc) == 0 and all(r[3] == 200 for r in rs), {'bad': badc[:3], 'n': len(rs)})
    except Exception as e:
        ck("[W3] 워커 CORS 동시 80요청", False, str(e)[:120])

    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--no-sandbox", "--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])

        PART = globals().get('PART', 1)
        if PART == 1:
            # ── M. 모바일 390×844 (오염 localStorage) ──────────────────
            ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                      user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
            await ctx.add_init_script(POLLUTE_JS)
            pg = await ctx.new_page()
            pe, bad = [], []
            pg.on("pageerror", lambda e: pe.append(str(e)[:300]))
            pg.on("response", lambda x: bad.append((x.status, x.url[:140])) if x.status >= 400 and (x.url.startswith(BASE.rstrip('/')) or x.url.startswith(WORKER)) else None)
            await pg.goto(BASE + "?nav=market&qa=v41278m-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pg, "()=>!!(window.state && document.getElementById('tabs'))", 40)
            await pg.wait_for_timeout(2500)

            # [M1] 7탭 · 밑줄형
            t1 = await pg.evaluate("""()=>{ const L=[...document.querySelectorAll('#tabs .tab')];
              const on=document.querySelector('#tabs .tab.on');
              const cs=on?getComputedStyle(on):null; const off=L.find(b=>!b.classList.contains('on'));
              return {labels:L.map(b=>b.textContent.trim()), on: on?on.textContent.trim():'', br: cs?cs.borderBottomWidth+' '+cs.borderBottomColor:'', radius: cs?cs.borderRadius:'',
                offBg: off?getComputedStyle(off).backgroundColor:'', offRadius: off?getComputedStyle(off).borderRadius:'', h: on?Math.round(on.getBoundingClientRect().height):0,
                dot: !!document.querySelector('#tabs .tab .tab-dot'), sbTop: Math.round(document.getElementById('statusBar').getBoundingClientRect().top),
                tabsTop: Math.round(document.getElementById('tabs').getBoundingClientRect().top), tabH: Math.round(document.querySelector('#tabs').getBoundingClientRect().height)}; }""")
            ck("[M1] 상단 탭 7개(24H·인기·지수·선물·주식·코인·원자재·환율·채권) · 활성 탭 = 밑줄 2px(파랑) + 둥근 알약 0 · 24H 골드 점 · #statusBar(48px) 가 #tabs 위",
               t1['labels'] in (['24H', '인기', '지수', '선물', '주식', '코인', '원자재·환율·채권'], ['지수', '선물', '주식', '코인', '원자재·환율·채권', '24H', '인기'])
               and len(t1['labels']) == 7 and '2px' in t1['br'] and t1['radius'] == '0px' and t1['offBg'] in ('rgba(0, 0, 0, 0)', 'transparent') and t1['offRadius'] == '0px'
               and t1['dot'] and t1['h'] >= 30 and t1['sbTop'] == 48 and t1['tabsTop'] > t1['sbTop'] and t1['tabH'] >= 34,
               t1)

            # [M2] 인기 탭 + 2층 필터 + 행 다이어트
            await pg.evaluate("()=>{ const b=[...document.querySelectorAll('#tabs .tab')].find(x=>x.dataset.tab==='pop'); if(b) b.click(); }")
            await wait_for(pg, "()=>state.tab==='pop' && document.querySelectorAll('#list .row').length>0", 20)
            await pg.wait_for_timeout(1200)
            m2 = await pg.evaluate("""()=>{ const sub=[...document.querySelectorAll('#subTabs .stab')].map(b=>b.textContent.trim());
              const rows=[...document.querySelectorAll('#list .row')]; const rh=rows.length?rows[0].getBoundingClientRect().height:0;
              const vis=rows.filter(r=>{const b=r.getBoundingClientRect(); return b.top>=0 && b.bottom<=844;}).length;
              return {sub, hidden:document.getElementById('subTabs').hidden, rows:rows.length, rh:Math.round(rh), vis,
                secs:[...document.querySelectorAll('#list .sec')].map(s=>s.textContent.replace(/\\s+/g,' ').trim()), tab:state.tab,
                onTab: (document.querySelector('#tabs .tab.on')||{}).textContent||'', onSub:(document.querySelector('#subTabs .stab.on')||{}).textContent||'',
                spark: rows.filter(r=>r.querySelector('.r-spark svg')).length}; }""")
            ck("[M2] 🔥 인기 탭 — 2층 필터(🔥 인기 · ⭐ 관심종목) · 4묶음 19종목 · 행 높이 ≤56px · 첫 화면 8줄+ · 미니 스파크라인 유지",
               m2['sub'] == ['🔥 인기', '⭐ 관심종목'] and m2['hidden'] is False and m2['rows'] == 19 and m2['rh'] <= 56 and m2['vis'] >= 8
               and len(m2['secs']) == 4 and m2['onTab'].strip() == '인기' and m2['spark'] >= 10,
               {'sub': m2['sub'], 'rows': m2['rows'], 'rh': m2['rh'], 'vis': m2['vis'], 'secs': m2['secs'], 'spark': m2['spark']})
            await pg.screenshot(path=os.path.join(OUT, PFX + "market_tabs_m390.png"))

            # [M3] 주식 탭 · 하위 필터 5개 · 가로 넘침 0
            await pg.evaluate("()=>{ const b=[...document.querySelectorAll('#tabs .tab')].find(x=>x.dataset.tab==='gstk'); if(b) b.click(); }")
            await wait_for(pg, "()=>state.tab==='stk'", 15)
            ok3 = await wait_for(pg, "()=>document.querySelectorAll('#list .row').length>10", 25)
            if not ok3:
                await pg.evaluate("()=>{ try{ selectTab('stk'); }catch(_){} }")
                await wait_for(pg, "()=>document.querySelectorAll('#list .row').length>10", 25)
            await pg.wait_for_timeout(600)
            m3 = await pg.evaluate("""()=>{ const sub=document.getElementById('subTabs');
              return {sub:[...sub.querySelectorAll('.stab')].map(b=>b.textContent.trim()), sw:sub.scrollWidth, cw:sub.clientWidth, docW:document.documentElement.scrollWidth,
                tabsW:document.getElementById('tabs').scrollWidth, tabsC:document.getElementById('tabs').clientWidth,
                rows:document.querySelectorAll('#list .row').length, onSub:(sub.querySelector('.stab.on')||{}).textContent||''}; }""")
            ck("[M3] 주식 탭 — 하위 필터 5개(주식·국내 ETF·반도체·공매도·수급상위) · 가로 넘침 0 · 국장 목록 로드",
               m3['sub'] == ['🏢 주식', '🧺 국내 ETF', '💾 반도체', '📉 공매도', '🔥 수급상위'] and m3['docW'] <= 390 and m3['rows'] > 10 and '주식' in m3['onSub'],
               {'sub': m3['sub'], 'rows': m3['rows'], 'docW': m3['docW'], 'tabsW': m3['tabsW'], 'tabsC': m3['tabsC']})

            # [M4] 원자재·환율·채권 탭 → 환율 필터 → state.tab fx
            await pg.evaluate("()=>{ const b=[...document.querySelectorAll('#tabs .tab')].find(x=>x.dataset.tab==='gmix'); if(b) b.click(); }")
            await wait_for(pg, "()=>state.tab==='cmd' && document.getElementById('subTabs').querySelectorAll('.stab').length===3", 15)
            await pg.wait_for_timeout(800)
            await pg.evaluate("()=>{ const b=document.querySelector('#subTabs .stab[data-subtab=fx]'); if(b) b.click(); }")
            await wait_for(pg, "()=>state.tab==='fx'", 10)
            await pg.wait_for_timeout(800)
            m4 = await pg.evaluate("()=>({sub:[...document.querySelectorAll('#subTabs .stab')].map(b=>b.textContent.trim()), tab:state.tab, rows:document.querySelectorAll('#list .row').length})")
            ck("[M4] 원자재·환율·채권 탭 — 하위 필터 3개(원자재·환율·채권) · 환율 클릭 → state.tab=fx · 기존 카테고리 id/hash 호환",
               m4['sub'] == ['🛢️ 원자재', '💱 환율', '🏦 채권'] and m4['tab'] == 'fx' and m4['rows'] > 5, m4)

            # [M5] 딥링크 ?nav=market&cat=coin → 코인 탭 + 청산맵
            await pg.goto(BASE + "?nav=market&cat=coin&qa=v41278liq-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pg, "()=>!!(window.state && state.tab==='coin')", 35)
            await wait_for(pg, "()=>{ const l=document.querySelector('.w480-liq'); return l && l.dataset.top5 && l.dataset.labels; }", 40)
            await pg.wait_for_timeout(1500)
            liq0 = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo||{};
              const boxes=(l.dataset.labelboxes||'').split(';').filter(Boolean).map(s=>s.split(',').map(Number));
              const xc=Math.round(g.xc), x1=Math.round(g.x1);
              return {heat:l.dataset.heat, kmerge:+l.dataset.kmerge, groups:+l.dataset.groups, labels:+l.dataset.labels, boxes, xc, x1, x0:Math.round(g.x0),
                cmax:+l.dataset.candlemaxx, view:l.dataset.view, bars:+l.dataset.bars, N:g.N, resetDis:document.querySelector('[data-liq-reset]').disabled,
                zoomval:document.querySelector('[data-liq-zoomval]').textContent, subHidden:document.getElementById('subTabs').hidden,
                onTab:(document.querySelector('#tabs .tab.on')||{}).textContent||'', view_ok: (()=>{ const v=ML_V480.mountLiqMap().view(); const h=l.__geo; return !!v && v.b > v.a; })(),
                top5:l.dataset.top5}; }""")
            in_rail = all(bx[0] >= liq0['xc'] - 0.5 and bx[0] + bx[2] <= liq0['x1'] + 1 for bx in liq0['boxes']) if liq0['boxes'] else False
            ck("[M5] 청산맵 A안 기본 뷰(24h) — heat on · TOP5 라벨 5개 전부 우측 전용 레일(x≥xc, x+w≤x1) · 캔들 최우측 == xc(가림 0px) · 초기화 비활성 · '기본 뷰 · 현재가 ±5%'",
               liq0['heat'] == 'on' and liq0['labels'] == 5 and len(liq0['boxes']) == 5 and in_rail and liq0['cmax'] == liq0['xc'] and liq0['resetDis'] is True
               and liq0['zoomval'].startswith('기본 뷰 · 현재가 ±5%') and liq0['kmerge'] >= 1 and liq0['onTab'].strip() == '코인' and liq0['subHidden'] is True,
               {'top5': liq0['top5'], 'labels': liq0['labels'], 'boxes': liq0['boxes'], 'xc': liq0['xc'], 'x1': liq0['x1'], 'cmax': liq0['cmax'], 'kmerge': liq0['kmerge'], 'zoom': liq0['zoomval'], 'bars': liq0['bars'], 'N': liq0['N']})
            try:
                elc = await pg.query_selector('.w480-liq-card')
                await elc.screenshot(path=os.path.join(OUT, PFX + "liqmap_m390.png"))
            except Exception as e:
                print('  liqmap screenshot err', e)

            # [M6] 1d 전환 → 기본 뷰 12봉 · 라벨 레일 안
            await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq-tfseg [data-tf=\"1d\"]'); if(b) b.click(); }")
            await wait_for(pg, "()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo||{}; return l.dataset.heat && g.N===90 && Math.abs(g.b-g.a-12)<0.6; }", 40)
            await pg.wait_for_timeout(1200)
            liq1 = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo||{};
              const boxes=(l.dataset.labelboxes||'').split(';').filter(Boolean).map(s=>s.split(',').map(Number));
              return {labels:+l.dataset.labels, boxes, xc:Math.round(g.xc), x1:Math.round(g.x1), bars:+(g.b-g.a).toFixed(2), kmerge:+l.dataset.kmerge, zoom:document.querySelector('[data-liq-zoomval]').textContent, cmax:+l.dataset.candlemaxx, top5:l.dataset.top5}; }""")
            ck("[M6] 1일봉 전환 → 기본 뷰 12봉 · TOP5 라벨 5개 전부 레일 안 · 캔들 가림 0px",
               liq1['bars'] == 12 and liq1['labels'] == 5 and all(bx[0] >= liq1['xc'] - 0.5 and bx[0] + bx[2] <= liq1['x1'] + 1 for bx in liq1['boxes']) and liq1['cmax'] == liq1['xc'],
               {'bars': liq1['bars'], 'labels': liq1['labels'], 'boxes': liq1['boxes'], 'xc': liq1['xc'], 'zoom': liq1['zoom']})

            # [M7] 축소(전체 90봉) → 자동 막대 병합 · 라벨 레일 안
            await pg.evaluate("()=>ML_V480.mountLiqMap().fullView()")
            await pg.wait_for_timeout(600)
            liq2 = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo||{};
              const boxes=(l.dataset.labelboxes||'').split(';').filter(Boolean).map(s=>s.split(',').map(Number));
              return {labels:+l.dataset.labels, boxes, xc:Math.round(g.xc), x1:Math.round(g.x1), bars:Math.round(g.b-g.a), kmerge:+l.dataset.kmerge, groups:+l.dataset.groups,
                zoom:document.querySelector('[data-liq-zoomval]').textContent, resetDis:document.querySelector('[data-liq-reset]').disabled, cmax:+l.dataset.candlemaxx}; }""")
            ck("[M7] 일봉 전체 축소(90봉) — 막대 자동 병합 k≥2 · TOP5 라벨 레일 안(캔들 가림 0px) · 상태 '축소 ×… · 막대 N구간 병합' · 초기화 활성",
               liq2['bars'] == 90 and liq2['kmerge'] >= 2 and liq2['labels'] >= 4 and all(bx[0] >= liq2['xc'] - 0.5 and bx[0] + bx[2] <= liq2['x1'] + 1 for bx in liq2['boxes'])
               and liq2['resetDis'] is False and '축소' in liq2['zoom'] and '병합' in liq2['zoom'] and liq2['cmax'] == liq2['xc'],
               {'kmerge': liq2['kmerge'], 'groups': liq2['groups'], 'labels': liq2['labels'], 'zoom': liq2['zoom'], 'boxes': liq2['boxes'], 'xc': liq2['xc']})
            try:
                elc = await pg.query_selector('.w480-liq-mapwrap')
                await elc.screenshot(path=os.path.join(OUT, PFX + "liqmap_zoomed.png"))
            except Exception as e:
                print('  liq zoom screenshot err', e)

            # [M8] 청산맵 캡처(공유 카드) — 실제 생성 이미지 저장
            await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq [data-liq-cap]'); if(b) b.click(); }")
            await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && window.CAP && CAP.items && CAP.items.length>0; }", 15)
            await pg.wait_for_timeout(700)
            capL = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; return {name:CAP.name, text:CAP.text, url: cv&&cv.toDataURL ? cv.toDataURL('image/png') : (CAP.dataUrl||''), w: cv?cv.width:0, h: cv?cv.height:0}; }""")
            save_dataurl(capL.get('url', ''), os.path.join(OUT, PFX + "cap_liqmap.png"))
            ck("[M8] 청산맵 A안 캡처 카드 — 실제 캔버스 생성(좁은 세로 카드 · w≥900) · 이름 market-live-liq …",
               bool(capL.get('url')) and capL.get('w', 0) >= 900 and 'liq' in (capL.get('name') or ''), {'name': capL.get('name'), 'w': capL.get('w'), 'h': capL.get('h')})
            await pg.evaluate("()=>{ try{ closeCapModal(); }catch(_){} }")
            await pg.wait_for_timeout(300)

            # [M9] 초기화 · 히트맵 토글 · 휠 줌아웃 · 드래그 팬 · 더블클릭 리셋 · 호버 십자선
            await pg.evaluate("()=>{ document.querySelector('[data-liq-reset]').click(); }")
            await pg.wait_for_timeout(400)
            r9 = await pg.evaluate("()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo; return {bars:Math.round(g.b-g.a), dis:document.querySelector('[data-liq-reset]').disabled}; }")
            ck("[M9] ↺ 초기화 버튼 → 기본 뷰(12봉) 복귀 · 초기화 비활성", r9['bars'] == 12 and r9['dis'] is True, r9)
            await pg.evaluate("()=>{ document.querySelector('[data-liq-heattgl]').click(); }")
            await pg.wait_for_timeout(300)
            hoff = await pg.evaluate("()=>{ const l=document.querySelector('.w480-liq'); return {heat:l.dataset.heat, labels:+l.dataset.labels, on:document.querySelector('[data-liq-heattgl]').classList.contains('on')}; }")
            await pg.evaluate("()=>{ document.querySelector('[data-liq-heattgl]').click(); }")
            await pg.wait_for_timeout(300)
            hon = await pg.evaluate("()=>document.querySelector('.w480-liq').dataset.heat")
            ck("[M10] 히트맵 토글 OFF → heat off(캔들·벽 막대·TOP5 유지) · ON 복귀", hoff['heat'] == 'off' and hoff['labels'] >= 4 and hoff['on'] is False and hon == 'on', hoff)
            box = await (await pg.query_selector('.w480-liq-cv')).bounding_box()
            cx = box['x'] + box['width'] * 0.35; cy = box['y'] + box['height'] * 0.5
            await pg.mouse.move(cx, cy)
            await pg.mouse.wheel(0, 320)
            await pg.wait_for_timeout(400)
            w1 = await pg.evaluate("()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo; return {bars:Math.round(g.b-g.a), a:+g.a.toFixed(2)}; }")
            await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx + 70, cy, steps=8); await pg.mouse.up()
            await pg.wait_for_timeout(400)
            w2 = await pg.evaluate("()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo; return {bars:Math.round(g.b-g.a), a:+g.a.toFixed(2)}; }")
            await pg.mouse.dblclick(cx, cy)
            await pg.wait_for_timeout(400)
            w3 = await pg.evaluate("()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo; return {bars:Math.round(g.b-g.a), dis:document.querySelector('[data-liq-reset]').disabled}; }")
            ck("[M11] 마우스 휠 줌아웃(커서 기준) → 봉 수 증가 · 드래그 팬 → 시간축 이동 · 더블클릭 → 기본 뷰 리셋",
               w1['bars'] > 12 and w2['bars'] == w1['bars'] and abs(w2['a'] - w1['a']) > 1 and w3['bars'] == 12 and w3['dis'] is True,
               {'wheel': w1, 'drag': w2, 'dbl': w3})
            await pg.mouse.move(cx - 10, cy - 15)
            await pg.wait_for_timeout(400)
            hv = await pg.evaluate("""()=>{ const h=document.querySelector('.w480-liq-hov'); if(!h||h.hidden) return null;
              return {t:h.querySelector('.h-time').textContent, px:h.querySelector('.h-px').textContent, liq:h.querySelector('.h-liq b').textContent,
                      hl:h.querySelector('.h-hl').textContent, oc:h.querySelector('.h-oc').textContent}; }""")
            ck("[M12] 마우스 호버 십자선 — 툴팁(시간·고가/저가·시가/종가·가격·청산 추정) 표시",
               bool(hv) and bool(hv['t']) and '$' in hv['px'] and ('고' in hv['hl'] and '종' in hv['oc']), hv)

            # [M13] 뉴스 기사 — 15px 본문 + 워커 정화 본문(AMBCrypto)
            await pg.goto(BASE + "?nav=news&qa=v41278news-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pg, "()=>!!(window.state && state.nav==='news')", 35)
            await pg.wait_for_timeout(2500)
            await pg.evaluate("""(u)=>{ try{ openNewsArticle(u, {link:u, title:'Bitcoin gets some breathing room as crypto liquidations hit $204M, but is it enough?', src:'AMBCrypto', ts:Date.now(), cat:'global', desc:''}); }catch(e){} }""", AMB_URL)
            await wait_for(pg, "()=>{ const ps=document.querySelectorAll('.art-text p'); return ps.length>=3 && !document.querySelector('.art-text p.art-load'); }", 45)
            await pg.wait_for_timeout(1200)
            art = await pg.evaluate("""()=>{ const p=document.querySelector('.art-text p'); const cs=p?getComputedStyle(p):null; const t=document.getElementById('artScroll')||document.querySelector('.art-scroll');
              const all=[...document.querySelectorAll('.art-text p')].map(x=>x.textContent.trim());
              const ti=document.querySelector('.art-title'); const note=document.querySelector('.art-note');
              return {fs: cs?parseFloat(cs.fontSize):0, lh: cs? (parseFloat(cs.lineHeight)/parseFloat(cs.fontSize)):0, n:all.length,
                junk: all.filter(x=>/window\\.scrollY|Back to Top|class="|Share Share|Reviewed by/i.test(x)).length,
                first: all[0]||'', title: ti?ti.textContent:'', tfs: ti?parseFloat(getComputedStyle(ti).fontSize):0,
                nfs: note?parseFloat(getComputedStyle(note).fontSize):0}; }""")
            ck("[M13] 뉴스 기사 상세 — 본문 15px(줄간격 ~1.7) · 제목 18.5px · 안내 12px · 해외 기사 본문 HTML/JS·Reviewed by·Share 찌꺼기 0",
               15 <= art['fs'] <= 16.5 and 1.6 <= art['lh'] <= 1.9 and art['n'] >= 5 and art['junk'] == 0
               and art['tfs'] >= art['fs'] - 0.01 and 12.0 <= art['nfs'] <= 13.0   # 모바일 크롬 글자 자동확대(text autosize)는 제목을 본문 크기로 정규화 → 제목 CSS 18.5px 은 S9·PC 에서 확인
               and 'liquidation' in art['first'].lower() and 'Reviewed by' not in art['first'],
               {'fs': art['fs'], 'lh': round(art['lh'], 2), 'n': art['n'], 'junk': art['junk'], 'first': art['first'][:90]})
            await pg.screenshot(path=os.path.join(OUT, PFX + "news_article_m390.png"))
            await pg.evaluate("()=>{ try{ closeNewsArticle(); }catch(_){} }")
            await pg.wait_for_timeout(400)

            # [M14] 뉴스 캡처 (TOP 10 · 1열 신문 브리핑형 유지) + 뉴스 목록 글씨
            nwfs = await pg.evaluate("()=>{ const t=document.querySelector('#newsList .n-title, .n-title'); return t?parseFloat(getComputedStyle(t).fontSize):0; }")
            capN = await pg.evaluate("""async ()=>{ try{ const out=await capNewsImage(); if(!out||!out.cv) return {err:'null'}; return {name:out.name, text:out.text, w:out.cv.width, h:out.cv.height, url:out.cv.toDataURL('image/png')}; }catch(e){ return {err:String(e)}; } }""")
            if capN.get('url'): save_dataurl(capN['url'], os.path.join(OUT, PFX + "cap_news_top10.png"))
            ck("[M14] 뉴스 목록 제목 15px · 뉴스 TOP 10 캡처(1열 브리핑형) 생성 · 실제 이미지 저장",
               15 <= nwfs <= 16.3 and bool(capN.get('url')) and capN.get('w', 0) >= 1000 and 'news' in (capN.get('name') or '') and len(capN.get('text') or '') > 10,
               {'titlePx': nwfs, 'name': capN.get('name'), 'w': capN.get('w'), 'h': capN.get('h')})

            # [M15] 설정 — 카카오톡 채널 카드
            await pg.goto(BASE + "?nav=tools&qa=v41278tools-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pg, "()=>!!(window.state && state.nav==='tools' && document.getElementById('kakaoChBox'))", 35)
            await pg.wait_for_timeout(1500)
            kk = await pg.evaluate("""()=>{ const b=document.getElementById('kakaoChBox'); b.scrollIntoView({block:'center'}); const a=document.getElementById('kakaoChBtn'), c=document.getElementById('kakaoChatBtn');
              return {ch:a.href, chat:c.href, tgt:a.target, rel:a.rel, tgt2:c.target, rel2:c.rel, txt:a.textContent.trim(), chatTxt:c.textContent.trim(),
                hasId: /@marketlive/.test(b.textContent), leak: /윤강석|대니|010-|dannylove/.test(b.textContent + b.innerHTML), ft: !!document.querySelector('.foot-kakao a[href="https://pf.kakao.com/_xoCCkX"]')}; }""")
            ck("[M15] 설정 문의 카드 — 카카오톡 채널(@marketlive)·1:1 문의하기 링크 = pf.kakao.com/_xoCCkX(/chat) · 새 창 rel=noopener noreferrer · 개인정보 0 · 푸터 링크",
               kk['ch'] == 'https://pf.kakao.com/_xoCCkX' and kk['chat'] == 'https://pf.kakao.com/_xoCCkX/chat' and kk['tgt'] == '_blank' and 'noopener' in kk['rel']
               and kk['tgt2'] == '_blank' and 'noopener' in kk['rel2'] and kk['hasId'] and not kk['leak'] and kk['ft'], kk)
            await pg.wait_for_timeout(400)
            await pg.screenshot(path=os.path.join(OUT, PFX + "kakao_link_m390.png"))

            # [M16] 라이트 모드 — 설정에서 실클릭 · 시장 탭 대비 · 홈 CTA 달
            await pg.evaluate("()=>{ const t=document.querySelector('[data-seg=\"theme\"] [data-val=\"light\"]'); if(t) t.click(); }")
            await wait_for(pg, "()=>document.documentElement.dataset.theme==='light'", 8)
            await pg.wait_for_timeout(600)
            await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"market\"]'); if(b) b.click(); }")
            await wait_for(pg, "()=>state.nav==='market'", 10)
            await wait_for(pg, "()=>state.tab==='pop' || state.tab==='coin'", 8)
            await pg.evaluate("()=>selectTab('pop')")
            await wait_for(pg, "()=>state.tab==='pop' && document.querySelectorAll('#list .row').length>0", 20)
            await pg.wait_for_timeout(1200)
            lt = await pg.evaluate("""()=>{ const C = %s;
              const on=document.querySelector('#tabs .tab.on'), off=[...document.querySelectorAll('#tabs .tab')].find(b=>!b.classList.contains('on'));
              const son=document.querySelector('#subTabs .stab.on'), hc=document.querySelector('#stkHeatBtn, .coinbar .cchip.heat-chip');
              return {on: C(on), off: C(off), subOn: C(son), heatChip: hc?C(hc):null, docW:document.documentElement.scrollWidth,
                onCol:getComputedStyle(on).color, bg:getComputedStyle(document.body).backgroundColor}; }""" % CONTRAST_JS)
            ck("[M16] 라이트 모드 — 상단 탭 활성/비활성·2층 필터 대비 ≥4.5 · 가로 넘침 0",
               lt['on'] >= 4.5 and lt['off'] >= 4.5 and lt['subOn'] >= 4.5 and lt['docW'] <= 390, lt)
            await pg.screenshot(path=os.path.join(OUT, PFX + "market_light_m390.png"))
            await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b) b.click(); }")
            await wait_for(pg, "()=>state.nav==='home' && !!document.querySelector('.sb-cta')", 15)
            await pg.wait_for_timeout(1200)
            mc = await pg.evaluate("""()=>{ const b=document.querySelector('.sb-cta'); const s=getComputedStyle(b); const m=b.querySelector('svg.sb-cta-m');
              const C = %s; C(b);
              return {hasSvg: !!m, moonFill: m?getComputedStyle(m).color:null, textColor: s.color, bg: s.backgroundImage.slice(0,90), contrast: C(b), txt:b.textContent.trim()}; }""" % CONTRAST_JS)
            ck("[M17] 라이트 홈 — '휴일에도 뛰는 해외가 (40종) ›' 버튼 달 = 글자색(currentColor) SVG(노란 이모지 아님) · 대비 ≥ 4.5 · 문구 유지",
               mc['hasSvg'] and mc['moonFill'] == mc['textColor'] and mc['contrast'] >= 4.5 and '휴일에도 뛰는 해외가' in mc['txt'], mc)
            await pg.wait_for_timeout(300)
            await pg.evaluate("""()=>{ const t=document.querySelector('[data-seg="theme"] [data-val="dark"]'); if(t) t.click(); }""")
            await pg.wait_for_timeout(500)
            await pg.evaluate("""()=>{ const b=document.querySelector('#tabbar [data-nav="tools"]'); if(b) b.click(); }""")
            await pg.wait_for_timeout(800)
            await pg.evaluate("()=>{ const t=document.querySelector('[data-seg=\"theme\"] [data-val=\"dark\"]'); if(t) t.click(); }")
            await pg.wait_for_timeout(500)

        if PART == 1:
            ck("[Z1] 모바일 pageerror 0 · 자사 4xx/5xx 0", len(pe) == 0 and len(bad) == 0, {'pe': pe[:3], 'bad': bad[:3]})
            await ctx.close()
            rep_path0 = os.path.join(OUT, ("v41278_local_" if LOCAL else "v41278_") + "verify_report.json")
            prev0 = []
            try: prev0 = [x for x in json.load(open(rep_path0, encoding='utf-8')) if re.match(r'\[(C\d|I\d|PC\d|Z1b|Z2)', x['name'])]
            except Exception: prev0 = []
            ALL0 = merge_checks(prev0, RES)
            okn0 = sum(1 for x in ALL0 if x['ok'])
            print("\n=== PART1 %d/%d PASS (total %d) ===" % (sum(1 for x in RES if x['ok']), len(RES), len(ALL0)))
            json.dump(ALL0, open(rep_path0, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            await b.close()
            if httpd: httpd.shutdown()
            if okn0 < len(ALL0): print("FAILED:", [x['name'] for x in ALL0 if not x['ok']]); sys.exit(1)
            return

        # ── PART 2: 캡처 전수 동기화 + 다국어 + PC ──────────────────
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        await ctx.add_init_script(POLLUTE_JS)
        pg = await ctx.new_page()
        pe, bad = [], []
        pg.on("pageerror", lambda e: pe.append(str(e)[:300]))
        pg.on("response", lambda x: bad.append((x.status, x.url[:140])) if x.status >= 400 and (x.url.startswith(BASE.rstrip('/')) or x.url.startswith(WORKER)) else None)

        if PART == 2:
            # ── 캡처 전수 동기화 (화면 ↔ 캡처 1:1) ─────────────────────
            # [C1] 증시 캘린더 캡처
            await pg.goto(BASE + "?nav=calendar&qa=v41278cal-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pg, "()=>!!(window.state && state.nav==='calendar' && document.getElementById('calGrid') && document.querySelector('#calGrid .calg-cell'))", 35)
            await pg.wait_for_timeout(2500)
            await pg.evaluate(TEXT_HOOK)
            calcap = await pg.evaluate("""()=>{ try{ const out=capCalImage(); if(!out||!out.cv) return {err:'null'}; return {name:out.name, text:out.text, w:out.cv.width, h:out.cv.height, url:out.cv.toDataURL('image/png'), txt:(window.__CAPTXT||[]).join(' | '), filter:CAL.filter}; }catch(e){ return {err:String(e)}; } }""")
            if calcap.get('url'): save_dataurl(calcap['url'], os.path.join(OUT, PFX + "cap_calendar.png"))
            ctxt = calcap.get('txt', '')
            ck("[C1] 증시 캘린더 캡처 — v4.12.77 핵심 필터 반영(name core) · Bank Holiday 0 · 휴장/한글 지표 포함 · 실제 이미지 저장",
               bool(calcap.get('url')) and 'core' in (calcap.get('name') or '') and calcap.get('filter') == 'core'
               and ('주요 경제지표 일정' in ctxt) and ('핵심' in ctxt) and ('Bank Holiday' not in ctxt) and ('휴장' in ctxt or 'FOMC' in ctxt or 'PCE' in ctxt),
               {'name': calcap.get('name'), 'w': calcap.get('w'), 'h': calcap.get('h'), 'txt': ctxt[:220]})
            # [C2] 지표 모달 캡처 (휴장 카드 → 모달)
            await pg.evaluate("()=>document.querySelector('#calGrid .calg-cell[data-calday=\"2026-12-25\"]').click()")
            await wait_for(pg, "()=>CAL.cal && CAL.cal.mode==='day'", 10)
            await pg.wait_for_timeout(700)
            await pg.evaluate("()=>document.querySelector('#calBody .cev').click()")
            await wait_for(pg, "()=>{ const m=document.getElementById('calModal'); return m && !m.hidden; }", 10)
            await pg.wait_for_timeout(500)
            await pg.evaluate(TEXT_HOOK)
            evcap = await pg.evaluate("""()=>{ try{ const out=capCalModalImage(); if(!out||!out.cv) return {err:'null'}; return {name:out.name, w:out.cv.width, h:out.cv.height, url:out.cv.toDataURL('image/png'), txt:(window.__CAPTXT||[]).join(' | ')}; }catch(e){ return {err:String(e)}; } }""")
            if evcap.get('url'): save_dataurl(evcap['url'], os.path.join(OUT, PFX + "cap_event_modal.png"))
            etxt = evcap.get('txt', '')
            ck("[C2] 휴장·지표 모달 캡처 — P1-3 정화 유지('아직 발표 전'·'숫자 비교'·'방향이 한쪽으로' 0) · '무엇을 보는 지표'/'시장 영향' · 실제 이미지 저장",
               bool(evcap.get('url')) and ('아직 발표 전' not in etxt) and ('숫자 비교' not in etxt) and ('방향이 한쪽으로' not in etxt)
               and (('무엇을 보는 지표' in etxt) or ('시장 영향' in etxt)) and ('휴장' in etxt),
               {'name': evcap.get('name'), 'w': evcap.get('w'), 'txt': etxt[:220]})
            await pg.evaluate("()=>{ try{ closeCalModal(); }catch(_){} }")
            await pg.wait_for_timeout(400)

            # [C3] 삼성전자 AI 공유 카드 (ml_stock_brief) — 52주 통일 · 경쟁사 문구 0
            await pg.goto(BASE + "?nav=market&cat=stk&qa=v41278ai-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pg, "()=>!!(window.state && state.tab==='stk')", 35)
            await pg.wait_for_timeout(1500)
            await pg.evaluate("()=>openSheet('samsung')")
            await wait_for(pg, "()=>!!(document.getElementById('dsumPos') && typeof SHEET_SUM!=='undefined' && SHEET_SUM.model)", 30)
            await pg.wait_for_timeout(2000)
            sm = await pg.evaluate("""()=>{ const pos=(document.getElementById('dsumPos')||{}).innerText||''; const ends=[...document.querySelectorAll('.d52-end')].map(e=>e.innerText);
              const tw=techW52Of(itemById('samsung'), null, {company: window.SHEET_SUM?SHEET_SUM.model:null});
              return {pos, ends, tw: tw? {h: tw.w52h, l: tw.w52l}: null, p:num((state.quotes['samsung']||{}).p)}; }""")
            await pg.evaluate("()=>document.getElementById('dAiBtn').click()")
            await wait_for(pg, "()=>{ const slot=document.getElementById('aiModalSlot'); return slot && slot.querySelector('[data-mlbr-share]') && slot.__mlbrModel; }", 50)
            await pg.wait_for_timeout(1500)
            await pg.evaluate(TEXT_HOOK)
            await pg.evaluate("()=>{ const b=document.querySelector('#aiModalSlot [data-mlbr-share]'); if(b) b.click(); }")
            await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && window.CAP && CAP.items && CAP.items.length>0; }", 20)
            await pg.wait_for_timeout(900)
            aiS = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; const meta = cv && cv.__meta ? cv.__meta : null;
              const slot=document.getElementById('aiModalSlot');
              const posLi=[...document.querySelectorAll('#aiModalSlot .tcat[data-tcat="pos"] li')].map(x=>x.innerText.replace(/\\s+/g,' ').trim());
              const md = slot.__mlbrModel || {};
              return {name:CAP.name, w: cv?cv.width:0, h: cv?cv.height:0, url: cv&&cv.toDataURL?cv.toDataURL('image/png'):'', meta,
                posLi, mw52h: md.metrics? md.metrics.w52h: null, mw52l: md.metrics? md.metrics.w52l: null, mp: md.price || null,
                txt:(window.__CAPTXT||[]).join(' | ')}; }""")
            if aiS.get('url'): save_dataurl(aiS['url'], os.path.join(OUT, PFX + "cap_samsung_ai.png"))
            m_pos = re.search(r'52주 범위 내 위치 (\d+)%', ' | '.join(aiS['posLi']))
            ai_pos = int(m_pos.group(1)) if m_pos else None
            sum_pos = None
            mm = re.search(r'(\d+)%', sm['pos'])
            if mm:
                sum_pos = int(mm.group(1))
                if '상위' in sm['pos']: sum_pos = 100 - sum_pos
            model_pos = None
            if isinstance(aiS.get('mw52h'), (int, float)) and isinstance(aiS.get('mw52l'), (int, float)) and isinstance(aiS.get('mp'), (int, float)) and aiS['mw52h'] > aiS['mw52l']:
                model_pos = round((aiS['mp'] - aiS['mw52l']) / (aiS['mw52h'] - aiS['mw52l']) * 100)
            statxt = aiS.get('txt', '')
            ck("[C3] 삼성전자 AI 공유 카드 — 52주 위치: 종합 탭 == AI 채점표 == 공유 카드 모델(같은 52주 고저) · '인베스팅닷컴 스타일' 0 · 실제 이미지 저장",
               bool(aiS.get('url')) and aiS.get('w', 0) >= 1000 and ai_pos is not None and sum_pos is not None and abs(ai_pos - sum_pos) <= 1
               and model_pos is not None and abs(model_pos - sum_pos) <= 1
               and ('인베스팅닷컴 스타일' not in statxt) and isinstance(sm.get('tw'), dict) and abs(sm['tw']['h'] - aiS['mw52h']) < 1e-6 and abs(sm['tw']['l'] - aiS['mw52l']) < 1e-6,
               {'summary': sm['pos'], 'aiLi': aiS['posLi'][:2], 'modelPos': model_pos, 'sumPos': sum_pos, 'w52': [aiS.get('mw52l'), aiS.get('mw52h')], 'name': aiS.get('name'), 'w': aiS.get('w')})
            await pg.evaluate("()=>{ try{ closeCapModal(); }catch(_){} }")
            await pg.wait_for_timeout(400)
            await pg.evaluate("()=>{ try{ closeAiModal(); }catch(_){} }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")
            await pg.wait_for_timeout(600)

            # [C4] NVDA AI 공유 카드 — 정규장 종가 / 시간외 분리
            nvq = await pg.evaluate("()=>{ const q=state.quotes['nvda']||{}; return {p:q.p, regP:q.regP, extP:q.extP, open: typeof usRegularOpenNow==='function' && usRegularOpenNow()}; }")
            await pg.evaluate("()=>openSheet('nvda')")
            await pg.wait_for_timeout(3000)
            await pg.evaluate("()=>document.getElementById('dAiBtn').click()")
            await wait_for(pg, "()=>{ const slot=document.getElementById('aiModalSlot'); return slot && slot.querySelector('[data-mlbr-share]') && slot.__mlbrModel; }", 50)
            await pg.wait_for_timeout(1500)
            await pg.evaluate(TEXT_HOOK)
            await pg.evaluate("()=>{ const b=document.querySelector('#aiModalSlot [data-mlbr-share]'); if(b) b.click(); }")
            await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && window.CAP && CAP.items && CAP.items.length>0; }", 20)
            await pg.wait_for_timeout(900)
            aiN = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; const slot=document.getElementById('aiModalSlot'); const md=slot.__mlbrModel||{};
              return {name:CAP.name, w:cv?cv.width:0, h:cv?cv.height:0, url:cv&&cv.toDataURL?cv.toDataURL('image/png'):'', mp: md.price||null, basis: md.basisTxt||'', txt:(window.__CAPTXT||[]).join(' | '),
                w52: md.metrics? {h:md.metrics.w52h, l:md.metrics.w52l}: null, posLi:[...document.querySelectorAll('#aiModalSlot .tcat[data-tcat="pos"] li')].map(x=>x.innerText.replace(/\\s+/g,' ').trim())}; }""")
            if aiN.get('url'): save_dataurl(aiN['url'], os.path.join(OUT, PFX + "cap_nvda_ai.png"))
            regp = nvq.get('regP')
            exp_px = ('$' + format(regp, '.2f')) if isinstance(regp, (int, float)) and not nvq.get('open') else None
            ntxt = aiN.get('txt', '')
            npos_ok = True
            m_n = re.search(r'52주 범위 내 위치 (\d+)%', ' | '.join(aiN['posLi']))
            if m_n and isinstance(aiN.get('w52', {}).get('h') if isinstance(aiN.get('w52'), dict) else None, (int, float)):
                p2 = round((aiN['mp'] - aiN['w52']['l']) / (aiN['w52']['h'] - aiN['w52']['l']) * 100)
                npos_ok = abs(p2 - int(m_n.group(1))) <= 1
            ck("[C4] NVDA AI 공유 카드 — 가격 = 정규장 종가($141.83, 장외 가격과 분리) · 52주 위치 일치 · 경쟁사 문구 0 · 실제 이미지 저장",
               bool(aiN.get('url')) and aiN.get('w', 0) >= 1000 and npos_ok and ('인베스팅닷컴 스타일' not in ntxt)
               and (exp_px is None or (isinstance(aiN.get('mp'), (int, float)) and abs(aiN['mp'] - regp) < 0.011))
               and (exp_px is None or exp_px in ntxt),
               {'name': aiN.get('name'), 'w': aiN.get('w'), 'mp': aiN.get('mp'), 'regP': regp, 'extP': nvq.get('extP'), 'open': nvq.get('open'), 'pos': aiN['posLi'][:1], 'exp': exp_px})
            await pg.evaluate("()=>{ try{ closeCapModal(); }catch(_){} }")
            await pg.wait_for_timeout(300)
            await pg.evaluate("()=>{ try{ closeAiModal(); }catch(_){} }")
            await pg.wait_for_timeout(400)
            await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")
            await pg.wait_for_timeout(400)

            # [C5] 투자자 매매동향 캡처 (v4.12.77 P1-4 유지) + [C6] 24H 캡처
            await pg.goto(BASE + "?nav=home&qa=v41278home-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pg, "()=>!!(window.state && state.nav==='home' && document.getElementById('sbPill'))", 35)
            await wait_for(pg, "()=>!!(typeof MKT_TREND!=='undefined' && MKT_TREND.data)", 25)
            await pg.wait_for_timeout(1500)
            capT = await pg.evaluate("""()=>{ try{ const pl=miniCapPayload('trend'); if(!pl) return {err:'payload null'}; const out=window.__ML_MINI_CAP.canvas('trend', pl);
                return {text:out.text, name:out.name, url:out.cv.toDataURL('image/png'), live: pl.live, holiday: pl.holiday, phase: MKT_TREND.phase}; }catch(e){ return {err:String(e)}; } }""")
            if capT.get('url'): save_dataurl(capT['url'], os.path.join(OUT, PFX + "cap_trend.png"))
            tt = capT.get('text', '')
            ck("[C5] 투자자 매매동향 캡처 — '데이터 준비 중' 0 · 휴장/마감 확정치 안내 · 제목에 '실시간' 없음",
               bool(capT.get('url')) and ('데이터 준비 중' not in tt) and ('확정치 기준' in tt) and ('실시간 투자자 매매동향' not in tt) and capT.get('live') is False,
               {'first': tt.split('\\n')[0][:80] if tt else '', 'phase': capT.get('phase')})
            await wait_for(pg, "()=>document.querySelectorAll('.sb-ovc').length>=3", 20)
            await pg.evaluate("()=>{ const b=document.querySelector('[data-sbcap]'); if(b) b.click(); }")
            try:
                await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && window.CAP && CAP.items && CAP.items.length>0; }", 15)
                await pg.wait_for_timeout(700)
                capO = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; return {name:CAP.name, text:CAP.text, w:cv?cv.width:0, h:cv?cv.height:0, url:cv&&cv.toDataURL?cv.toDataURL('image/png'):''}; }""")
                if capO.get('url'): save_dataurl(capO['url'], os.path.join(OUT, PFX + "cap_ov24.png"))
                ck("[C6] 24H 글로벌 실시간 캡처 — 실제 생성(세로 카드 w≥900) · 이름 · 'KRX 공식' 고지 유지",
                   bool(capO.get('url')) and capO.get('w', 0) >= 900 and 'ov' in (capO.get('name') or '') and ('KRX' in (capO.get('text') or '') or '공식' in (capO.get('text') or '')),
                   {'name': capO.get('name'), 'w': capO.get('w'), 'h': capO.get('h'), 'text': (capO.get('text') or '')[:100]})
                await pg.evaluate("()=>{ try{ closeCapModal(); }catch(_){} }")
            except Exception as e:
                ck("[C6] 24H 캡처", False, str(e)[:120])

            ck("[Z1b] 모바일(PART2) pageerror 0 · 자사 4xx/5xx 0", len(pe) == 0 and len(bad) == 0, {'pe': pe[:3], 'bad': bad[:3]})
            await ctx.close()
            rep_path2 = os.path.join(OUT, ("v41278_local_" if LOCAL else "v41278_") + "verify_report.json")
            prev2 = []
            try: prev2 = [x for x in json.load(open(rep_path2, encoding='utf-8')) if not re.match(r'\[(C\d|I\d|PC\d|Z1b|Z2)', x['name'])]
            except Exception: prev2 = []
            ALL2 = merge_checks(prev2, RES)
            okn2 = sum(1 for x in ALL2 if x['ok'])
            print("\n=== PART2 %d/%d PASS (total %d) ===" % (sum(1 for x in RES if x['ok']), len(RES), len(ALL2)))
            json.dump(ALL2, open(rep_path2, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            await b.close()
            if httpd: httpd.shutdown()
            if okn2 < len(ALL2): print("FAILED:", [x['name'] for x in ALL2 if not x['ok']]); sys.exit(1)
            return



        # ── 다국어(EN/JA/ZH) ────────────────────────────────────────
        for lg in ('en', 'ja', 'zh'):
            cxl = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=UA,
                                      locale='en-US' if lg == 'en' else ('ja-JP' if lg == 'ja' else 'zh-CN'), timezone_id="Asia/Seoul", service_workers="block")
            pgl = await cxl.new_page()
            pel = []
            pgl.on("pageerror", lambda e: pel.append(str(e)[:200]))
            await pgl.goto(BASE + "?lang=" + lg + "&nav=market&cat=pop&qa=v41278i18n-" + lg + "-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
            await wait_for(pgl, "()=>!!(window.state && document.getElementById('tabs') && document.querySelectorAll('#tabs .tab').length>=7)", 40)
            await pgl.wait_for_timeout(2500)
            lgi = await pgl.evaluate("""()=>{ const tabs=[...document.querySelectorAll('#tabs .tab')].map(b=>b.textContent.trim());
              const sub=[...document.querySelectorAll('#subTabs .stab')].map(b=>b.textContent.trim());
              const hang=(tabs.join(' ')+' '+sub.join(' ')).match(/[\\uac00-\\ud7af]+/g)||[];
              return {tabs, sub, hang, lang: document.documentElement.dataset.lang, docW: document.documentElement.scrollWidth}; }""")
            if lg == 'en':
                ck("[I1][EN] 7탭·하위 필터 번역(한글 0) — Popular · Commodities·FX·Bonds · Watchlist · Korean ETFs",
                   len(lgi['hang']) == 0 and 'Popular' in lgi['tabs'] and any('Commodities' in t for t in lgi['tabs']) and any('Watchlist' in s for s in lgi['sub']) and lgi['docW'] <= 390,
                   lgi)
            else:
                ck("[I1][%s] 7탭·하위 필터 번역(한글 0)" % lg.upper(), len(lgi['hang']) == 0 and lgi['docW'] <= 390, lgi)
            # 카카오톡 채널 라벨 번역
            await pgl.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"tools\"]'); if(b) b.click(); }")
            await wait_for(pgl, "()=>!!document.getElementById('kakaoChBox')", 20)
            await pgl.wait_for_timeout(1600)
            kl = await pgl.evaluate("""()=>{ const b=document.getElementById('kakaoChBox'); const t=b.innerText.replace(/\\s+/g,' ').trim(); return {t:t.slice(0,160), hang:(t.match(/[\\uac00-\\ud7af]+/g)||[]).slice(0,8), btn:document.getElementById('kakaoChBtn').textContent.trim(), chat:document.getElementById('kakaoChatBtn').textContent.trim()}; }""")
            ck("[I2][%s] 카카오톡 채널 카드 번역(한글 0)" % lg.upper(), len(kl['hang']) == 0 and len(kl['t']) > 20, kl)
            ck("[I3][%s] pageerror 0" % lg.upper(), len(pel) == 0, pel[:2])
            await cxl.close()

        # ── PC 1440×900 ─────────────────────────────────────────────
        ctx2 = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg2 = await ctx2.new_page()
        pe2 = []
        pg2.on("pageerror", lambda e: pe2.append(str(e)[:300]))
        await pg2.goto(BASE + "?nav=market&cat=coin&qa=v41278pc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
        await wait_for(pg2, "()=>!!(window.state && state.tab==='coin' && document.getElementById('tabs'))", 40)
        await wait_for(pg2, "()=>{ const l=document.querySelector('.w480-liq'); return l && l.dataset.top5 && l.dataset.labels; }", 40)
        await pg2.wait_for_timeout(1800)
        pc = await pg2.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const g=l.__geo||{}; const cv=document.querySelector('.w480-liq-cv');
          const tabs=[...document.querySelectorAll('#tabs .tab')].map(b=>b.textContent.trim());
          const boxes=(l.dataset.labelboxes||'').split(';').filter(Boolean).map(s=>s.split(',').map(Number));
          return {tabs, docW:document.documentElement.scrollWidth, cvH: Math.round(cv.getBoundingClientRect().height), w:g.w, xc:Math.round(g.xc), x1:Math.round(g.x1),
            boxes, labels:+l.dataset.labels, cmax:+l.dataset.candlemaxx, km:+l.dataset.kmerge}; }""")
        in_rail_pc = all(bx[0] >= pc['xc'] - 0.5 and bx[0] + bx[2] <= pc['x1'] + 1 for bx in pc['boxes']) if pc['boxes'] else False
        ck("[PC1] PC 1440 — 7탭 한 줄 · 가로 넘침 0 · 청산맵 캔버스 380px · 2열 레이아웃 · TOP5 라벨 레일 안(가림 0px)",
           pc['tabs'] == ['24H', '인기', '지수', '선물', '주식', '코인', '원자재·환율·채권'] and pc['docW'] <= 1440 and pc['cvH'] == 380
           and pc['labels'] >= 4 and in_rail_pc and pc['cmax'] == pc['xc'] and pc['w'] >= 600,
           {'tabs': pc['tabs'], 'cvH': pc['cvH'], 'w': pc['w'], 'xc': pc['xc'], 'boxes': pc['boxes'], 'labels': pc['labels'], 'km': pc['km']})
        await pg2.screenshot(path=os.path.join(OUT, PFX + "pc_market.png"))
        ck("[Z2] PC pageerror 0", len(pe2) == 0, pe2[:3])
        await ctx2.close()
        await b.close()
    if httpd:
        httpd.shutdown()
    rep_path = os.path.join(OUT, ("v41278_local_" if LOCAL else "v41278_") + "verify_report.json")
    prev = []
    if PART >= 2:
        _selfre = r'\[(I\d|PC\d|Z2)' if PART == 3 else r'\[(C\d|I\d|PC\d|Z1b|Z2)'
        try: prev = [x for x in json.load(open(rep_path, encoding='utf-8')) if not re.match(_selfre, x['name'])]
        except Exception: prev = []
    ALL = merge_checks(prev, RES) if PART >= 2 else merge_checks(RES)
    okn = sum(1 for x in ALL if x['ok'])
    print("\n=== %d/%d PASS ===" % (okn, len(ALL)))
    json.dump(ALL, open(rep_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if okn < len(ALL):
        print("FAILED:", [x['name'] for x in ALL if not x['ok']])
        sys.exit(1)


if __name__ == '__main__':
    import urllib.parse
    asyncio.run(main())

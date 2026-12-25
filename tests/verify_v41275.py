#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.75 검수 — 📉 공매도 30거래일 넓은 줄그래프(% 단위) + 누적 공매도 거래 4칸 · 📊 매출·영업이익 2중 막대 + 영업이익률 꺾은선 · 🩺 재무 건강검진 4칸 · 기관 0만→0억

실행:
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu \
      python3 tests/verify_v41275.py --local     # 로컬(레포 루트 정적 서버 8991) — 산출은 scratch_v41275
  LD_LIBRARY_PATH=... python3 tests/verify_v41275.py   # 라이브 https://marketlive.kr/ — 산출은 downloads/v41275_*.png

검사 항목
  S  정적: 버전 v4.12.75 · index/sw · NOTICES(4개국어) · ads.txt · AdSense · naver 인증 2개 · 워커 /short/stock?days=30 실제 행 수
  U  단위: fmtEok(0)='0억' · CORE_ROWS(부채비율·유보율) · buildHealth · 15거래일 동적(누적 가중 비중·평단 수식)
  A  삼성전자 AI 분석 탭: 공매도 30거래일 줄그래프 SVG(단위: %) · 누적 공매도 거래 4칸 + 잔고 안내 1줄 · 재무 건강검진 4칸
  C  공유 카드: 삼성전자/아진엑스텍/NVDA — 2중 막대+영업이익률 꺾은선 · 30일 줄그래프 · 누적 4칸 · health 4칸 · 아진엑스텍 '기관 0억'(0만 0) · 푸터 겹침 0
  R  회귀: 24H A안 · 거래대금 3행 분리 · 미국채 keep-all · 지연 배지 0 · 공지 모달 v4.12.75 NEW · pageerror 0 · 자사 4xx 0
"""
import asyncio, functools, http.server, socketserver, threading, json, os, re, sys, base64, time, random
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
SCR = "/workspace/scratch_v41275"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
ARGS = sys.argv[1:]
LOCAL = "--local" in ARGS
BASE = "http://127.0.0.1:8991/" if LOCAL else "https://marketlive.kr/"
OUT = SCR if LOCAL else DL
PFX = "" if LOCAL else "v41275_"
RES = []
PORT = 8991 if LOCAL else 0
QV = '4.12.75b'
WORKER = "https://chartlive-proxy.chartlive.workers.dev"


def ck(name, ok, info=''):
    RES.append({"name": name, "ok": bool(ok), "info": info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:900]})
    print(("  OK  " if ok else "  FAIL ") + name + (" -> " + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:420]) if info != '' else ""))


def start_local():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def wait_for(pg, js, tries=60, gap=400):
    for _ in range(tries):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(gap)
    return False


async def cap_snapshot(pg):
    return await pg.evaluate("""()=>{
      const m=document.getElementById('capModal'); const img=m?m.querySelector('img'):null;
      let text='', name=''; try { text=(typeof CAP!=='undefined'&&CAP.text)||''; name=(typeof CAP!=='undefined'&&CAP.name)||''; } catch(_){}
      const cv = (typeof CAP!=='undefined' && CAP.items && CAP.items[0]) ? CAP.items[0].canvas : null;
      const bt = (id)=>{const b=document.getElementById(id); return b?{vis:!b.hidden, t:(b.innerText||'').trim()}:null;};
      return { vis: !!(m && !m.hidden && getComputedStyle(m).display!=='none'), name, text,
               imgW: img?img.naturalWidth:0, imgH: img?img.naturalHeight:0,
               cvW: cv?cv.width:0, cvH: cv?cv.height:0,
               btn: { share: bt('capShare'), copy: bt('capCopy'), save: bt('capSave') } };
    }""")


async def save_cap_canvas(pg, path):
    try:
        d = await pg.evaluate("()=>{try{return CAP.items[0].canvas?CAP.items[0].canvas.toDataURL('image/png'):(CAP.items[0].dataUrl||'');}catch(_){return '';}}")
        if d and d.startswith('data:image'):
            open(path, 'wb').write(base64.b64decode(d.split(',', 1)[1]))
            return True
    except Exception:
        pass
    return False


async def share_meta(pg):
    return await pg.evaluate("()=>{ try { const cv=CAP.items[0].canvas; return cv && cv.__mlShare ? cv.__mlShare : null; } catch(_){ return null; } }")


async def close_cap(pg):
    await pg.evaluate("()=>{const b=document.getElementById('capClose'); if(b && !document.getElementById('capModal').hidden) b.click();}")
    await pg.wait_for_timeout(500)


async def scroll_into_sheet(pg, sel):
    await pg.evaluate("""(sel) => { const sc=document.querySelector('#sheetScroll'); const t=document.querySelector(sel); const head=document.querySelector('#sheet .d-head');
        if (!sc || !t) return; t.scrollIntoView({block:'start'});
        const d = t.getBoundingClientRect().top - (head ? head.getBoundingClientRect().bottom : 0) - 10; sc.scrollTop += d; }""", sel)
    await pg.wait_for_timeout(500)


def footer_bands(path, dueY, urlY, srchY):
    """실제 PNG 픽셀로 푸터 3줄(기준 · 주소 · 검색) 사이 빈 행(겹침 0)을 잰다"""
    from PIL import Image
    im = Image.open(path).convert('L')
    W, H = im.size
    px = im.load()
    x0, x1 = 60, W - 60

    def bright_rows(y0, y1):
        rows = []
        for yy in range(max(0, y0), min(H, y1)):
            n = 0
            for xx in range(x0, x1, 2):
                if px[xx, yy] > 105:
                    n += 1
                    if n >= 3:
                        rows.append(yy); break
        return rows
    out = []
    for nm, cy, half in (('due', dueY, 18), ('url', urlY, 26), ('srch', srchY, 18)):
        rr = bright_rows(cy - half, cy + half)
        out.append((nm, min(rr) if rr else -1, max(rr) if rr else -1))
    gaps = []
    for i in range(2):
        gaps.append(out[i + 1][1] - out[i][2])
    last = out[-1][2]
    inner = H - 32
    mid_bright = bright_rows(last + 4, inner - 6)
    bottom_gap = inner - last
    return {'bands': out, 'gaps': gaps, 'bottom_gap': bottom_gap, 'stray_in_bottom': len(mid_bright)}


async def open_stock_and_wait(pg, sym, kind='list'):
    """kind='list' → 시장 탭 국장 목록에서 삼성전자 클릭 · kind='search' → 전역 검색에서 국내 종목 클릭(openKrx + prefetch 시세)"""
    if kind == 'list':
        await pg.evaluate("()=>setNav('market')")
        await pg.wait_for_timeout(900)
        await pg.evaluate("()=>{ const b=[...document.querySelectorAll('[data-tab]')].find(e=>e.getAttribute('data-tab')==='stk'); if(b)b.click(); }")
        await pg.wait_for_timeout(2500)
        await pg.evaluate("()=>{ try { stkView.market='KR'; renderList(); paint(); } catch(_){} }")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{ const r=[...document.querySelectorAll('#list [data-id]')].find(x=>/삼성전자/.test(x.innerText)); if(r)r.click(); }")
    else:
        await pg.evaluate("()=>{ try { const inp=document.getElementById('searchInput'); inp.value='아진엑스텍'; onSearchInput('아진엑스텍'); } catch(_){} }")
        await wait_for(pg, "()=>!!document.querySelector('#searchBody [data-krx=\"059120\"]')", 30, 400)
        await pg.wait_for_timeout(2600)   # prefetchKrx 시세 반영 대기
        await pg.evaluate("()=>{ const r=document.querySelector('#searchBody [data-krx=\"059120\"]'); if(r)r.click(); }")
        await pg.evaluate("()=>{ try { if (typeof closeSearch === 'function' && state.nav === 'search') closeSearch(); } catch(_){} }")
    await wait_for(pg, "()=>!!(document.querySelector('#mlBriefSlot .mlbr'))", 40, 400)
    await wait_for(pg, """(sym)=>{ const h=document.querySelector('#mlBriefSlot'); const m=h&&h.__mlbrModel; const t=h&&h.__mlbrTech;
        return !!(h && m && String(m.symbol)===sym && m.health && m.health.length===4 && m.short && m.short.days>10 && t && t.ok && h.querySelector('[data-mlbr-sec="score"]')); }""", 120, 500)
    await pg.wait_for_timeout(800)


async def main():
    if LOCAL:
        start_local()
        await asyncio.sleep(0.3)
    os.makedirs(SCR, exist_ok=True)
    os.makedirs(DL, exist_ok=True)
    print(f"BASE={BASE} OUT={OUT}")

    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=["--no-sandbox"])
        req = await pw.request.new_context()

        # ── S. 정적 ────────────────────────────────────────────
        PD = "?probe=%d" % random.randint(100000, 999999)
        r = await req.get(BASE + "ads.txt"); ads = (await r.text()).strip()
        ck("[S1] /ads.txt 200 · 내용 유지", r.status == 200 and ads == 'google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0', {'status': r.status, 'txt': ads[:60]})
        r = await req.get(BASE + "index.html" + PD); idx = await r.text()
        ck("[S2] index ?v=4.12.75b · 구버전 쿼리 0 · verLine v4.12.75 · AdSense · naver 인증 2개",
           idx.count('?v=' + QV) >= 25 and '?v=4.12.74' not in idx and '?v=4.12.75"' not in idx and 'id="verLine">v4.12.75' in idx and '(v4.12.75)</span>' in idx
           and 'ca-pub-6434460045873857' in idx and idx.count('name="naver-site-verification"') == 2,
           {'qv': idx.count('?v=' + QV), 'old': idx.count('4.12.74'), 'naver': idx.count('name="naver-site-verification"')})
        r = await req.get(BASE + "sw.js" + PD); sw = await r.text()
        ck("[S3] sw.js ml-v4.12.75b · 셸 ?v=4.12.75b", ("const VERSION = 'ml-v" + QV + "'") in sw and sw.count('?v=' + QV) >= 20 and '4.12.74' not in sw, {'qv': sw.count('?v=' + QV)})
        r = await req.get(BASE + "app.js" + PD); appjs = await r.text()
        r = await req.get(BASE + "v480_widgets.js" + PD); wjs = await r.text()
        r = await req.get(BASE + "ml_stock_brief.js" + PD); bjs = await r.text()
        r = await req.get(BASE + "ml_company_info.js" + PD); cjs = await r.text()
        ck("[S4] 버전 상수 4파일 (app 4.12.75 · widgets 4.12.75 · brief 1.3.0 · company 1.0.3)",
           "const VERSION = 'v4.12.75'" in appjs and "const VERSION = '4.12.75'" in wjs and "const ASSET_V = '4.12.75'" in wjs
           and "const NOTICE_LATEST = '4.12.75'" in wjs and "var VERSION = '1.3.0'" in bjs and "var VERSION = '1.0.3'" in cjs,
           {'app': "const VERSION = 'v4.12.75'" in appjs, 'w': "const VERSION = '4.12.75'" in wjs, 'b': "var VERSION = '1.3.0'" in bjs, 'c': "var VERSION = '1.0.3'" in cjs})
        ck("[S5] app.js 공매도 요청 days=30 (days=10 제거)",
           "&days=30" in appjs and "&days=10" not in appjs, {'d30': appjs.count('&days=30'), 'd10': appjs.count('&days=10')})
        m0 = re.search(r'const NOTICES = \[\s*(\{.*?\}),\n', wjs, re.S)
        n0 = json.loads(m0.group(1)) if m0 else {}
        ck("[S6] NOTICES 최상단 v4.12.75 · 4개국어 제목 + it 본문(4개국어)",
           n0.get('ver') == 'v4.12.75' and isinstance(n0.get('t'), list) and len(n0['t']) == 4
           and isinstance(n0.get('it'), list) and len(n0['it']) == 1 and len(n0['it'][0]) == 4
           and all(len(str(x)) > 30 for x in n0['it'][0])
           and all(k in n0['it'][0][0] for k in ['30거래일', '누적 공매도', '2중 막대', '재무 건강검진', '영업이익률']),
           {'ver': n0.get('ver'), 't0': (n0.get('t') or [''])[0][:50]})
        ck("[S7] ml_company_info — CORE_ROWS에 부채비율·유보율 · buildHealth 신설",
           "'부채비율'" in cjs and "'유보율'" in cjs and "CORE_ROWS = ['매출액', '영업이익', '당기순이익', '영업이익률', 'ROE', '부채비율', '유보율'" in cjs and 'function buildHealth(model)' in cjs,
           {'core': "CORE_ROWS = ['매출액', '영업이익', '당기순이익', '영업이익률', 'ROE', '부채비율', '유보율'" in cjs})
        ck("[S8] ml_stock_brief — 30거래일 줄그래프 · 누적 공매도 거래 · 2중 막대 · 재무 4칸 · 0억",
           'data-mlbr-shortline' in bjs and '(단위: %)' in bjs and 'function shortCumHtml(sh)' in bjs and '누적 공매도 거래' in bjs
           and '공매도 잔고(T+2)는 KRX 개방 후 추가' in bjs and 'function healthHtml(m)' in bjs
           and '최근 분기 매출액 · ' in bjs and 'EBIT 마진(%)' in bjs and "return '0억'" in bjs
           and '최근 분기 매출액 추이' not in bjs,
           {'line': 'data-mlbr-shortline' in bjs, 'cum': 'function shortCumHtml(sh)' in bjs, 'oldTitle': '최근 분기 매출액 추이' in bjs})
        # 워커 라이브: /short/stock?days=30 실제 행 수
        wk = {}
        for code in ('005930', '059120'):
            rr = await req.get(WORKER + f"/short/stock?code={code}&days=30")
            jj = await rr.json()
            wk[code] = len(jj.get('rows') or [])
        ck("[S9] 라이브 워커 /short/stock?days=30 — 005930 · 059120 모두 10행 초과(30거래일) 반환",
           wk.get('005930', 0) > 10 and wk.get('059120', 0) > 10 and wk.get('005930', 0) == wk.get('059120', 0),
           wk)
        await req.dispose()

        # ── 모바일 390 ────────────────────────────────────────
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg = await ctx.new_page()
        pe = []; bad = []
        pg.on("pageerror", lambda e: pe.append(str(e)))
        pg.on("response", lambda x: bad.append((x.status, x.url[:120])) if (x.status >= 400 and (x.url.startswith(BASE.rstrip('/')))) else None)
        await pg.goto(BASE + "?qa=v41275m", wait_until="domcontentloaded", timeout=90000)
        await pg.wait_for_timeout(12000)

        h = await pg.evaluate("()=>({ver:(document.getElementById('verLine')||{}).innerText||'', docW:document.documentElement.scrollWidth})")
        ck("[A0] 홈 로드 · v4.12.75 · 390px 넘침 0", 'v4.12.75' in h['ver'] and h['docW'] == 390, h)

        # ── R 회귀: 거래대금 3행 분리 + '지연' 배지 0 + 24H A안 ──
        tv = await pg.evaluate("""()=>{const e=document.getElementById('hTurnover'); if(!e) return null;
            const rows=[...e.querySelectorAll('.trt-row')].map(r=>({id:r.dataset.trt||'', m:(r.querySelector('.trt-m')||{}).innerText||'', v:(r.querySelector('.trt-v')||{}).innerText||''}));
            return {rows, txt:e.innerText.replace(/\\s+/g,' ')};}""")
        rk = next((r for r in tv['rows'] if r['id'] == 'kospi'), None) if tv else None
        rq = next((r for r in tv['rows'] if r['id'] == 'kosdaq'), None) if tv else None
        ra = next((r for r in tv['rows'] if r['id'] == 'all'), None) if tv else None
        nk = re.findall(r'[\d.]+조', rk['v']) if rk else []
        nq = re.findall(r'[\d.]+조', rq['v']) if rq else []
        ck("[R1] 거래대금 3행 분리(코스피·코스닥·전체) · 코스피 ≠ 코스닥",
           bool(tv) and rk and rq and ra and nk and nq and nk[0] != nq[0] and '전체 거래대금' in ra['m'],
           {'kospi': rk['v'].strip() if rk else '', 'kosdaq': rq['v'].strip() if rq else '', 'all': ra['v'].strip() if ra else ''})
        lag = await pg.evaluate("""()=>{const vis=e=>e.offsetParent!==null; const badge=[...document.querySelectorAll('.trbadge.lag, .d-lag, .ov-lag, [data-hlag]')].filter(e=>vis(e) && !e.hidden && /분 지연/.test(e.innerText||'')).map(e=>e.innerText.trim().slice(0,30));
            const leaves=[]; document.querySelectorAll('body *').forEach(e=>{ if(e.children.length===0 && vis(e)){ const t=(e.textContent||'').trim(); if(/^⏱\\s*\\d+분 지연$/.test(t)) leaves.push(t); } });
            return [...new Set([...badge, ...leaves])].slice(0, 10);}""")
        ck("[R2] 신규 '지연' 배지 0 (휴장일)", len(lag) == 0, lag)
        await pg.evaluate("()=>{const b=document.querySelector('#sbBoard [data-sbmore]'); if(b)b.click();}")
        await pg.wait_for_timeout(2600)
        s = await pg.evaluate("""()=>{const w=document.getElementById('ov24Card');
            return {nav:state.nav, tab:state.tab, tiles:w?w.querySelectorAll('.ov-t').length:0, secs:w?w.querySelectorAll('.ov-sec').length:0,
                    docW:document.documentElement.scrollWidth, viewHomeHidden:document.getElementById('view-home').hidden,
                    chipOn:[...w.querySelectorAll('.ov-cat.on')].map(c=>c.dataset.ovcat)};}""")
        ck("[R3] 24H A안 회귀 — 홈 CTA → 시장 탭 · 24시간 칩 · 40종·5섹션 · 넘침 0",
           s['nav'] == 'market' and s['tab'] == 'ov24' and s['tiles'] == 40 and s['secs'] == 5 and s['docW'] == 390 and s['viewHomeHidden'] and s['chipOn'] == ['all'], s)
        await pg.evaluate("()=>{const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(1200)

        # ── U. 단위 ────────────────────────────────────────────
        unit = await pg.evaluate("""async()=>{
          try { if (window.__MLLazyLoad) await window.__MLLazyLoad(['brief','company']); } catch(_){}
          const B=window.MLStockBrief, C=window.MLCompanyInfo;
          const fe = B && B._test ? B._test.fmtEok : null;
          const out = { verB: B&&B.version, verC: C&&C.version,
            e0: fe?fe(0):null, e68: fe?fe(6.8):null, em67: fe?fe(-6.7):null, eTiny: fe?fe(0.00001):null, eMan: fe?fe(0.004):null,
            core: C && C._test ? C._test.CORE_ROWS.join(',') : '' };
          /* 15거래일 합성 — 동적 일수 · 누적 가중 비중/평단 수식 */
          try {
            const rows=[]; for(let i=0;i<15;i++){ const q=100*(i+1), v=10000, a=q*1000; rows.push({d:'2026'+(11+Math.floor(i/30))+String(1+i).padStart(2,'0'),rlim:1+i*0.1,qty:q,vol:v,samt:a,se:a/1e8,avg:1000,c:5000}); }
            const item={id:'X',tk:'X',ko:'X',name:'X',cat:'stk',mk:'KR',src:'nstk',key:'X'};
            const m=B.buildBrief(item,{now:Date.now(),quote:{p:5000,pc:1,c:5000},short:{rows,pending:false},company:null,news:[],themes:[]});
            const sq=rows.reduce((s,r)=>s+r.qty,0), sv=rows.reduce((s,r)=>s+r.vol,0), sa=rows.reduce((s,r)=>s+r.samt,0);
            const html=B.renderHtml(m);
            out.d15={days:m.short.days, rlim:+m.short.cum.rlim.toFixed(6), expRlim:+(sq/sv*100).toFixed(6), avg:m.short.cum.avg, expAvg:sa/sq,
              comment:m.short.comment, has15: html.includes('15거래일'), line15: html.includes('data-mlbr-shortline="15"'), unitPct: html.includes('(단위: %)'),
              cumNote: html.includes('최근 15거래일 누적 거래 기준 · 공매도 잔고(T+2)는 KRX 개방 후 추가')};
            const cv=B.buildShareCanvas(m,{tech:null}); out.d15.meta=(cv&&cv.__mlShare)?{shortN:cv.__mlShare.shortN, shortCum:cv.__mlShare.shortCum}:null;
          } catch(e){ out.d15err=String(e&&e.stack||e); }
          return out;
        }""")
        ck("[U1] fmtEok — 0 → '0억'(0만 제거) · 0.00001억도 '0억' · +6.8억/-6.7억 유지 · 0.004억=+40만 유지",
           unit.get('e0') == '0억' and unit.get('e68') == '+6.8억' and unit.get('em67') == '-6.7억' and unit.get('eTiny') == '0억' and unit.get('eMan') == '+40만',
           {k: unit.get(k) for k in ('e0', 'e68', 'em67', 'eTiny', 'eMan')})
        ck("[U2] CORE_ROWS에 부채비율·유보율 포함 (영업이익률·ROE 포함 유지)",
           all(x in unit.get('core', '') for x in ['영업이익률', 'ROE', '부채비율', '유보율']), unit.get('core'))
        d15 = unit.get('d15') or {}
        ck("[U3] 15거래일 합성 — 동적 '15거래일' · 누적 가중 비중·가중 평단 수식 일치 · 누적 안내 1줄 · 공유 카드 meta",
           unit.get('d15err') is None and d15.get('days') == 15 and abs((d15.get('rlim') or 0) - (d15.get('expRlim') or -1)) < 1e-6
           and abs((d15.get('avg') or 0) - (d15.get('expAvg') or -1)) < 1e-6 and '15일 평균' in (d15.get('comment') or '')
           and d15.get('has15') and d15.get('line15') and d15.get('unitPct') and d15.get('cumNote')
           and (d15.get('meta') or {}).get('shortN') == 15,
           {'days': d15.get('days'), 'rlim': d15.get('rlim'), 'exp': d15.get('expRlim'), 'comment': d15.get('comment'), 'meta': d15.get('meta'), 'err': unit.get('d15err')})
        # buildHealth 단위 (삼성·NVDA 실응답)
        bh = await pg.evaluate("""async()=>{
          try {
            const C=window.MLCompanyInfo;
            const ms=await C.fetchCompany({cat:'stk',mk:'KR',tk:'005930',key:'005930',src:'nstk',ko:'삼성전자'});
            const mn=await C.fetchCompany({cat:'stk',mk:'US',tk:'NVDA',key:'NVDA',src:'ysym',ko:'엔비디아'});
            return { sam:(ms.health||[]).map(h=>h.label+' '+h.txt), nv:(mn.health||[]).map(h=>h.label+' '+h.txt), samSub:(ms.health||[]).map(h=>h.sub) };
          } catch(e){ return {err:String(e)}; }
        }""")
        ck("[U4] buildHealth 실데이터 — 삼성 영업이익률·ROE·부채비율·유보율 / NVDA EBIT마진·ROA·순이익률·PBR (숫자·기준일)",
           len(bh.get('sam') or []) == 4 and '영업이익률 55.03%' in bh['sam'] and 'ROE 42.26%' in bh['sam'] and '부채비율 28.94%' in bh['sam'] and '유보율 65,323.5%' in bh['sam']
           and all('2026.09' in x for x in (bh.get('samSub') or []))
           and len(bh.get('nv') or []) == 4 and '영업이익률(EBIT) 67.01%' in bh['nv'] and 'ROA 75.63%' in bh['nv'] and '순이익률 56.36%' in bh['nv'] and 'PBR 12.80배' in bh['nv'],
           bh)

        # ── A. 삼성전자 AI 분석 탭 ─────────────────────────────
        await open_stock_and_wait(pg, '005930', 'list')
        await pg.evaluate("()=>{ try { setSheetTab('ai'); } catch(_){} }")
        await pg.wait_for_timeout(900)
        ai = await pg.evaluate("""()=>{ const h=document.querySelector('#mlBriefSlot'); const m=h&&h.__mlbrModel; const t=h&&h.__mlbrTech;
          const sh=h.querySelector('[data-mlbr-sec="short"]'); const hl=h.querySelector('[data-mlbr-sec="health"]');
          const svg=sh?sh.querySelector('svg.mlbr-line'):null; const pl=svg?svg.querySelector('polyline'):null; const ci=svg?svg.querySelectorAll('circle').length:0;
          const cum=sh?[...sh.querySelectorAll('[data-mlbr-cum]')].map(e=>({k:e.dataset.mlbrCum, t:e.innerText.replace(/\\s+/g,' ')})):[];
          const cells=hl?[...hl.querySelectorAll('[data-mlbr-health]')].map(e=>({k:e.dataset.mlbrHealth, t:e.innerText.replace(/\\s+/g,' ')})):[];
          return { ok:!!(t&&t.ok), score:t&&t.score?t.score.total:null,
            shText: sh?sh.innerText.replace(/\\s+/g,' '):'', shortline: sh&&sh.querySelector('[data-mlbr-shortline]')?sh.querySelector('[data-mlbr-shortline]').dataset.mlbrShortline:'',
            pts: pl?pl.getAttribute('points').trim().split(/\\s+/).length:0, circles: ci, cum, cumNote: sh&&sh.querySelector('[data-mlbr-cum-note]')?sh.querySelector('[data-mlbr-cum-note]').innerText: '',
            health: cells, healthText: hl?hl.innerText.replace(/\\s+/g,' '):'' }; }""")
        ck("[A1] 삼성 AI 분석 탭 — 공매도 30거래일 줄그래프(SVG 30점·(단위: %)·30일 평균·최고/최신 % 라벨) + 10거래일 문구 0",
           ai['shortline'] == '30' and ai['pts'] == 30 and ai['circles'] >= 30
           and '최근 30거래일 공매도 비중' in ai['shText'] and '(단위: %)' in ai['shText'] and '30일 평균' in ai['shText'] and '최고 ' in ai['shText'] and '10거래일' not in ai['shText'],
           {'shortline': ai['shortline'], 'pts': ai['pts'], 'circles': ai['circles'], 'shText': ai['shText'][:150]})
        ck("[A2] 삼성 AI 탭 — 누적 공매도 거래 4칸(거래량·대금·누적비중·누적가중평단) + 잔고(T+2) 안내 1줄",
           len(ai['cum']) == 4 and all(x['k'] in ('qty', 'se', 'rlim', 'avg') for x in ai['cum'])
           and '누적 공매도 거래량' in ai['shText'] and '누적 공매도 거래대금' in ai['shText'] and '누적 비중' in ai['shText'] and '누적 가중 평단' in ai['shText']
           and ai['cumNote'] == '최근 30거래일 누적 거래 기준 · 공매도 잔고(T+2)는 KRX 개방 후 추가'
           and all('%' in x['t'] for x in ai['cum'] if x['k'] in ('rlim',)),
           {'cum': ai['cum'], 'note': ai['cumNote']})
        ck("[A3] 삼성 AI 탭 🩺 재무 건강검진 4칸 — 영업이익률 55.03% · ROE 42.26% · 부채비율 28.94% · 유보율 65,323.5% · 기준일 2026.09",
           len(ai['health']) == 4 and '영업이익률 55.03%' in ai['healthText'] and 'ROE 42.26%' in ai['healthText']
           and '부채비율 28.94%' in ai['healthText'] and '유보율 65,323.5%' in ai['healthText'] and '2026.09 분기' in ai['healthText'],
           {'health': ai['health']})
        await scroll_into_sheet(pg, '#mlBriefSlot [data-mlbr-sec="short"]')
        await pg.screenshot(path=f"{OUT}/{PFX}samsung_ai_tab.png")
        await scroll_into_sheet(pg, '#mlBriefSlot [data-mlbr-sec="health"]')
        await pg.screenshot(path=f"{SCR}/{'local_' if LOCAL else ''}samsung_ai_health.png")

        # ── C. 공유 카드 — 삼성전자 ─────────────────────────────
        await pg.evaluate("()=>{ window.__shareCalls=0; try { navigator.share = function(d){ window.__shareCalls++; return Promise.resolve(); }; navigator.canShare = function(){ return true; }; } catch(_){} }")
        try:
            await pg.locator('#mlBriefSlot [data-mlbr-share]').click(timeout=8000)
        except Exception:
            await pg.evaluate("()=>{ document.querySelector('#mlBriefSlot [data-mlbr-share]')?.click(); }")
        await pg.wait_for_timeout(1600)
        c5 = await cap_snapshot(pg)
        sm = await share_meta(pg) or {}
        ck("[C1] '이미지 공유' 실클릭 → 공통 #capModal · 3버튼(공유하기·이미지 복사·이미지 저장) · 1080×가변 · 파일명",
           c5['vis'] and (c5['btn']['share'] or {}).get('t') == '공유하기' and (c5['btn']['copy'] or {}).get('t') == '이미지 복사' and (c5['btn']['save'] or {}).get('t') == '이미지 저장'
           and c5['cvW'] == 1080 and 2000 <= c5['cvH'] <= 4000 and c5['name'] == 'market-live-brief-005930.png' and '삼성전자 (005930)' in c5['text'],
           {'vis': c5['vis'], 'w': c5['cvW'], 'h': c5['cvH'], 'name': c5['name'], 'btn': {k: (v or {}).get('t') for k, v in c5['btn'].items()}})
        if LOCAL:
            await save_cap_canvas(pg, f"{SCR}/local_samsung_share.png")
        else:
            await save_cap_canvas(pg, f"{DL}/v41275_samsung_share.png")
        await pg.screenshot(path=f"{SCR}/{'local_' if LOCAL else ''}samsung_share_modal.png")
        ck("[C2] 삼성 공유 카드 meta — 30거래일·누적 4칸 · 재무 4칸 · 실적 2중 막대 6분기 + 영업이익률 6점 · 채점표/기술 요약 유지",
           sm.get('shortN') == 30 and isinstance(sm.get('shortCum'), dict) and all(sm['shortCum'].get(k) for k in ('qty', 'se', 'rlim', 'avg'))
           and sm.get('healthN') == 4 and any('영업이익률 55.03%' in x for x in sm.get('health', [])) and any('유보율 65,323.5%' in x for x in sm.get('health', []))
           and sm.get('trendN') == 6 and sm.get('trendProfitKey') == '영업이익' and sm.get('trendProfitBars') == 6 and sm.get('trendMarginPts') == 6
           and sm.get('hasScore') and len(sm.get('cats', [])) == 5 and sm.get('verdict') in ('강력매도', '매도', '중립', '매수', '강력매수')
           and len(sm.get('comment', [])) == 3 and sm.get('pros') == 3 and '종가 기준' in (sm.get('due') or ''),
           {'shortN': sm.get('shortN'), 'shortCum': sm.get('shortCum'), 'health': sm.get('health'), 'trend': [sm.get('trendN'), sm.get('trendProfitBars'), sm.get('trendMarginPts'), sm.get('trendProfitKey')], 'score': sm.get('score'), 'due': sm.get('due')})
        share_path = f"{SCR}/local_samsung_share.png" if LOCAL else f"{DL}/v41275_samsung_share.png"
        try:
            fb = footer_bands(share_path, sm.get('dueY', 0), sm.get('urlY', 0), sm.get('srchY', 0))
        except Exception as e:
            fb = {'err': str(e)}
        ck("[C3] 삼성 공유 카드 하단 푸터 3줄(기준·marketlive.kr·검색) 겹침 0px 픽셀 실측",
           fb.get('err') is None and all(g >= 6 for g in fb.get('gaps', [])) and fb.get('bottom_gap', 0) >= 24 and fb.get('stray_in_bottom', 99) == 0,
           {'gaps': fb.get('gaps'), 'bands': fb.get('bands'), 'bottom_gap': fb.get('bottom_gap'), 'stray': fb.get('stray_in_bottom')})
        # 이미지 저장 실클릭 — <a download>
        dl_ok = False; dl_name = ''
        try:
            async with pg.expect_download(timeout=12000) as di:
                await pg.click('#capSave')
            dd = await di.value
            dl_name = dd.suggested_filename
            keep = f"{SCR}/dl_samsung_share.png"
            await dd.save_as(keep)
            dl_ok = os.path.exists(keep) and os.path.getsize(keep) > 60000
        except Exception as e:
            dl_name = 'ERR ' + str(e)[:80]
        ck("[C4] '이미지 저장' 실클릭 → <a download> 실제 파일 · navigator.share 0회",
           dl_ok and dl_name == 'market-live-brief-005930.png' and (await pg.evaluate("()=>window.__shareCalls||0")) == 0, {'file': dl_name, 'saved': dl_ok})
        await pg.click('#capShare'); await pg.wait_for_timeout(700)
        ck("[C5] '공유하기' 실클릭 → navigator.share 1회", (await pg.evaluate("()=>window.__shareCalls||0")) >= 1, await pg.evaluate("()=>window.__shareCalls||0"))
        await pg.go_back(); await pg.wait_for_timeout(900)
        bk = await pg.evaluate("()=>{ const cm=document.getElementById('capModal'), sh=document.getElementById('sheet'); return { capHidden: !!(cm&&cm.hidden), sheetOpen: !!(sh && !sh.hidden && sh.classList.contains('open')) }; }")
        ck("[C6] history.back() 1번 → 캡처 모달만 닫힘(LIFO) · 종목 시트 유지", bk['capHidden'] and bk['sheetOpen'], bk)
        if not bk['capHidden']:
            await close_cap(pg)
        await pg.evaluate("()=>{ try { closeSheet(); } catch(_){} }")
        await pg.wait_for_timeout(800)

        # ── C. 아진엑스텍 (059120) — 전역 검색에서 국내 종목 클릭 ──
        await open_stock_and_wait(pg, '059120', 'search')
        aj = await pg.evaluate("""()=>{ const h=document.querySelector('#mlBriefSlot');
          const fl=h.querySelector('[data-mlbr-sec="flow"]'); const stats=fl?[...fl.querySelectorAll('.mlbr-stat')].map(e=>e.innerText.replace(/\\s+/g,' ')):[];
          const m=h.__mlbrModel; const sh=h.querySelector('[data-mlbr-sec="short"]');
          return { flow: stats, shortText: sh?sh.innerText.replace(/\\s+/g,' '):'', mshort: m&&m.short?{days:m.short.days, cum:m.short.cum, cumZone:m.short.cumZone, avgN:m.short.avgN}:null,
            html: h.innerHTML.includes('0만'), health: (m&&m.health||[]).map(x=>x.label+' '+x.txt) }; }""")
        ck("[C7] 아진엑스텍 AI 탭 — 투자자 매매동향 '기관 0억' (0만 0) · 30거래일 · 누적 가중 평단 손실 구간 · 재무 4칸",
           any(x.startswith('기관') and '0억' in x for x in aj['flow']) and not any('0만' in x for x in aj['flow'])
           and (aj['mshort'] or {}).get('days') == 30 and abs((aj['mshort'] or {}).get('avgN', 0) - 2.7717) < 0.01
           and (aj['mshort'] or {}).get('cum', {}).get('rlim') and (aj['mshort'] or {}).get('cumZone') is not None
           and '20.98%' in ' '.join(aj['health']) and '13.08%' in ' '.join(aj['health']) and '11.55%' in ' '.join(aj['health']) and '375.8%' in ' '.join(aj['health']),
           {'flow': aj['flow'], 'days': (aj['mshort'] or {}).get('days'), 'avgN': (aj['mshort'] or {}).get('avgN'), 'health': aj['health']})
        await pg.evaluate("()=>{ document.querySelector('#mlBriefSlot [data-mlbr-share]')?.click(); }")
        await pg.wait_for_timeout(1600)
        c6 = await cap_snapshot(pg)
        am = await share_meta(pg) or {}
        if LOCAL:
            await save_cap_canvas(pg, f"{SCR}/local_ajin_share.png")
        else:
            await save_cap_canvas(pg, f"{DL}/v41275_ajin_share.png")
        ajin_path = f"{SCR}/local_ajin_share.png" if LOCAL else f"{DL}/v41275_ajin_share.png"
        try:
            fa = footer_bands(ajin_path, am.get('dueY', 0), am.get('urlY', 0), am.get('srchY', 0))
        except Exception as e:
            fa = {'err': str(e)}
        ck("[C8] 아진엑스텍 공유 카드 — 누적 공매도 거래 4칸 · '기관 0억'(0만 0) · 30일 줄그래프 · 2중 막대·영업이익률 · 재무 4칸 · 푸터 겹침 0",
           c6['vis'] and c6['cvW'] == 1080 and c6['name'] == 'market-live-brief-059120.png'
           and am.get('shortN') == 30 and (am.get('shortCum') or {}).get('qty') == '30.1만주' and (am.get('shortCum') or {}).get('se') == '22억원'
           and (am.get('shortCum') or {}).get('rlim') == '1.55%' and (am.get('shortCum') or {}).get('avg') == '7,212원'
           and am.get('healthN') == 4 and any('영업이익률 20.98%' in x for x in am.get('health', [])) and any('유보율 375.8%' in x for x in am.get('health', []))
           and am.get('trendN') == 5 and am.get('trendProfitBars') == 5 and am.get('trendMarginPts') == 5
           and any('기관 0억' in c for c in am.get('comment', [])) and not any('기관 0만' in c for c in am.get('comment', []))
           and fa.get('err') is None and all(g >= 6 for g in fa.get('gaps', [])) and fa.get('bottom_gap', 0) >= 24 and fa.get('stray_in_bottom', 99) == 0,
           {'h': c6['cvH'], 'cum': am.get('shortCum'), 'health': am.get('health'), 'comment': am.get('comment'), 'gaps': fa.get('gaps'), 'bottom_gap': fa.get('bottom_gap')})
        await close_cap(pg)
        await pg.evaluate("()=>{ try { closeSheet(); } catch(_){} }")
        await pg.wait_for_timeout(800)

        # ── C. NVDA (미장) — 미장 목록에서 클릭해 연다 ─────────────
        await pg.evaluate("()=>setNav('market')"); await pg.wait_for_timeout(900)
        await pg.evaluate("()=>{ const b=[...document.querySelectorAll('[data-tab]')].find(e=>e.getAttribute('data-tab')==='stk'); if(b)b.click(); }")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{ try { stkView.market='US'; renderList(); paint(); } catch(_){} }")
        await pg.wait_for_timeout(2400)
        await pg.evaluate("()=>{ const r=[...document.querySelectorAll('#list .row')].find(x=>/엔비디아|NVDA|NVIDIA/.test(x.innerText)); if(r)r.click(); }")
        await wait_for(pg, "()=>!!(document.querySelector('#mlBriefSlot .mlbr'))", 40, 400)
        await wait_for(pg, """()=>{ const h=document.querySelector('#mlBriefSlot'); const m=h&&h.__mlbrModel; const t=h&&h.__mlbrTech;
            return !!(h && m && m.market==='us' && String(m.symbol)==='NVDA' && m.health && m.health.length===4 && t && t.ok && h.querySelector('[data-mlbr-sec="score"]')); }""", 120, 500)
        await pg.wait_for_timeout(800)
        nv_ai = await pg.evaluate("""()=>{ const h=document.querySelector('#mlBriefSlot'); const m=h.__mlbrModel; const hl=h.querySelector('[data-mlbr-sec="health"]');
          return { market:m.market, health:(m.health||[]).map(x=>x.label+' '+x.txt), healthText:hl?hl.innerText.replace(/\\s+/g,' '):'', shortSec:!!h.querySelector('[data-mlbr-sec="short"]'), trendKey:m.financials&&m.financials.quarter?m.financials.quarter.profitKey:'' }; }""")
        ck("[C9] NVDA AI 탭 — 재무 4칸(영업이익률(EBIT)·ROA·순이익률·PBR) · 공매도 섹션 없음(미장) · profitKey EBIT",
           nv_ai['market'] == 'us' and nv_ai['health'] == ['영업이익률(EBIT) 67.01%', 'ROA 75.63%', '순이익률 56.36%', 'PBR 12.80배']
           and '2026.10' in nv_ai['healthText'] and not nv_ai['shortSec'] and nv_ai['trendKey'] == 'EBIT',
           nv_ai)
        await pg.evaluate("()=>{ document.querySelector('#mlBriefSlot [data-mlbr-share]')?.click(); }")
        await pg.wait_for_timeout(1600)
        c7 = await cap_snapshot(pg)
        nm = await share_meta(pg) or {}
        if LOCAL:
            await save_cap_canvas(pg, f"{SCR}/local_nvda_share.png")
        else:
            await save_cap_canvas(pg, f"{DL}/v41275_nvda_share.png")
        nvda_path = f"{SCR}/local_nvda_share.png" if LOCAL else f"{DL}/v41275_nvda_share.png"
        try:
            fn = footer_bands(nvda_path, nm.get('dueY', 0), nm.get('urlY', 0), nm.get('srchY', 0))
        except Exception as e:
            fn = {'err': str(e)}
        ck("[C10] NVDA 공유 카드 — 매출·EBIT 2중 막대 5분기 + EBIT 마진 5점 · health 4칸 · 1080×가변 · 푸터 겹침 0",
           c7['vis'] and c7['cvW'] == 1080 and c7['name'] == 'market-live-brief-NVDA.png'
           and nm.get('healthN') == 4 and any('영업이익률(EBIT) 67.01%' in x for x in nm.get('health', [])) and any('ROA 75.63%' in x for x in nm.get('health', []))
           and nm.get('trendN') == 5 and nm.get('trendProfitKey') == 'EBIT' and nm.get('trendProfitBars') == 5 and nm.get('trendMarginPts') == 5
           and nm.get('shortN') == 0 and nm.get('hasScore') and len(nm.get('cats', [])) == 5
           and fn.get('err') is None and all(g >= 6 for g in fn.get('gaps', [])) and fn.get('stray_in_bottom', 99) == 0,
           {'h': c7['cvH'], 'health': nm.get('health'), 'trend': [nm.get('trendN'), nm.get('trendProfitBars'), nm.get('trendMarginPts'), nm.get('trendProfitKey')], 'gaps': fn.get('gaps')})
        await close_cap(pg)
        await pg.evaluate("()=>{ try { closeSheet(); } catch(_){} }")
        await pg.wait_for_timeout(700)

        # ── R4. 미국채 10년 keep-all ─────────────────────────────
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"market\"]'); if(b)b.click(); }")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>{ const b=document.querySelector('#tabs [data-tab=\"bond\"]'); if(b)b.click(); }")
        await pg.wait_for_timeout(3200)
        await pg.evaluate("()=>{ const r=[...document.querySelectorAll('#list .row')].find(x=>/미국채 10년/.test(x.innerText)); if(r)r.click(); }")
        await pg.wait_for_timeout(8000)
        bd = await pg.evaluate("""()=>{const st=document.querySelector('#dStats .stat.keep'); if(!st) return null; const v=st.querySelector('.v'); const s=v.innerText; const cs=getComputedStyle(v);
            const tn=v.firstChild; let same=true; const ix=s.indexOf('기준'); if(tn && tn.nodeType===3 && ix>=0){ const r1=document.createRange(); r1.setStart(tn,ix); r1.setEnd(tn,ix+1); const r2=document.createRange(); r2.setStart(tn,ix+1); r2.setEnd(tn,ix+2); same=Math.abs(r1.getBoundingClientRect().top-r2.getBoundingClientRect().top)<1; }
            return {txt:s, wb:cs.wordBreak, sameLine:same};}""")
        ck("[R4] 미국채 10년 '시장 상태' keep-all · '기준' 한 단어로 줄바꿈(기/준 분리 0)",
           bd and bd['wb'] == 'keep-all' and bd['sameLine'] and '기준' in bd['txt'], bd)
        await pg.evaluate("()=>{ try{closeSheet()}catch(_){} }")
        await pg.wait_for_timeout(700)

        # ── R5. 공지 모달 v4.12.75 ────────────────────────────────
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"tools\"]'); if(b)b.click(); }")
        await pg.wait_for_timeout(1400)
        await pg.evaluate("()=>{ const n=document.getElementById('noticeRowBtn'); if(n)n.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("()=>{ const n=document.getElementById('noticeRowBtn'); if(n)n.click(); }")
        await pg.wait_for_timeout(1300)
        nt = await pg.evaluate("""()=>{const w=document.querySelector('.w480-modal-wrap'); if(!w) return null; const it=w.querySelector('.w480-nt-item.is-new');
            return {open:!!w, ver:(it?it.querySelector('.w480-nt-ver'):{}).innerText||'', nw:(it?it.querySelector('.w480-nt-new'):{}).innerText||'',
              ttl:(it?it.querySelector('.w480-nt-ttl'):{}).innerText||'', body:(it?it.innerText.replace(/\\s+/g,' '):'').slice(0,200), rowLbl:(document.getElementById('noticeRowTxt')||{}).innerText||''};}""")
        ck("[R5] 설정 → 공지사항 실클릭 → 모달 최상단 v4.12.75 NEW · 4개국어 제목 · '30거래일'·'재무 건강검진'",
           nt and nt['open'] and nt['ver'] == 'v4.12.75' and nt['nw'] == 'NEW' and '30거래일' in nt['ttl'] and '재무 건강검진' in nt['ttl']
           and 'v4.12.75' in nt['rowLbl'] and ('누적 공매도' in nt['body'] or '줄그래프' in nt['body']), nt)
        await pg.screenshot(path=f"{OUT}/{PFX}notice_modal.png")
        await pg.evaluate("()=>{ const x=document.querySelector('.w480-modal-x'); if(x)x.click(); }")
        await pg.wait_for_timeout(600)

        # ── R6. 오류·4xx ───────────────────────────────────────
        ck("[R6] pageerror 0 · 자사 4xx 0", len(pe) == 0 and len(bad) == 0, {'errs': pe[:3], 'bad': bad[:4]})
        await ctx.close()
        await b.close()

    ok = sum(1 for r in RES if r['ok'])
    print(f"\nPASS {ok}/{len(RES)}")
    out_json = f"{SCR}/verify_{'local' if LOCAL else 'live'}.json"
    json.dump(RES, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print("saved", out_json)
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    asyncio.run(main())

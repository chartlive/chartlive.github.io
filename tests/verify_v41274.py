#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.74 검수 — 📰 뉴스 캡처 A안(1열 신문 브리핑형·요약·번역·중복 묶기) + 🖼️ 종목 AI 분석 공유 카드 전면 개편

실행:
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu \
      python3 tests/verify_v41274.py --local     # 로컬(레포 루트 정적 서버 8991) — 산출은 scratch_v41274
  LD_LIBRARY_PATH=... python3 tests/verify_v41274.py   # 라이브 https://marketlive.kr/ — 산출은 downloads/v41274_*.png

검사 항목
  S  정적: 버전 v4.12.74 · index/sw · NOTICES(4개국어 제목 + it 4개국어) · ads.txt · AdSense · naver 인증 2개
  U  v486_news_rank.js 단위: 비트코인 5만달러 두 제목 → 1클러스터 · 다른 주체(삼성전자 vs SK하이닉스)/다른 가격(5만 vs 9만) → 분리
  N  뉴스 캡처 A안: 화면 TOP10 1:1(origTitle) · 영문 제목+요약 한글 번역 · desc 1줄 요약 실노출 · [속보] 접두사 제거 ·
     세로 압축(전 2450px 대비) · 다크/라이트 PNG · 모달·뉴스 탭 스크린샷 · 비트코인 중복 묶기(실피드)
  A  종목 AI 분석 공유 카드: 공통 #capModal(공유하기·이미지 복사·이미지 저장 3버튼) · #mlbrShareBd 0 · 이미지 저장=<a download> 다운로드 ·
     공유하기만 navigator.share · 뒤로가기 1번=LIFO 1회(캡처만 닫힘) · 100점 채점표·기술적 요약·3줄 코멘트·긍정3/주의2·매동·실적·공매도·뉴스 ·
     가변 높이 · 푸터 3줄 겹침 0px(픽셀 실측) · 시세 지연 가능 제거 · 삼성전자/NVDA PNG + 모달 스크린샷
  R  회귀: 24H A안 · 거래대금 3행 분리 · 미국채 10년 keep-all · 신규 '지연' 배지 0 · pageerror 0 · 자사 4xx 0 · 공지 모달 v4.12.74 NEW
"""
import asyncio, functools, http.server, socketserver, threading, json, os, re, sys, base64, time, random
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
SCR = "/workspace/scratch_v41274"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
ARGS = sys.argv[1:]
LOCAL = "--local" in ARGS
BASE = "http://127.0.0.1:8991/" if LOCAL else "https://marketlive.kr/"
OUT = SCR if LOCAL else DL
PFX = "" if LOCAL else "v41274_"
RES = []
PORT = 8991 if LOCAL else 0
OLD_NEWS_H = 2450   # v4.12.72 뉴스 캡처(1050×2450) 실측
QV = '4.12.74c'       # 자산 쿼리 버전 (CDN 캐시 키 = URL)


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


async def wait_for(pg, js, tries=50, gap=400):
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
               shareBd: !!(document.getElementById('mlbrShareBd') && !document.getElementById('mlbrShareBd').hidden),
               shareBdExists: !!document.getElementById('mlbrShareBd'),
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


async def close_cap(pg):
    await pg.evaluate("()=>{const b=document.getElementById('capClose'); if(b && !document.getElementById('capModal').hidden) b.click();}")
    await pg.wait_for_timeout(500)


def footer_bands(path, dueY, urlY, srchY):
    """실제 PNG 픽셀로 푸터 3줄(기준 · 주소 · 검색) 사이 빈 행(겹침 0)을 잰다 — 반환: (bands, gaps, bottom_gap)"""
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
    # 각 줄 주변 밴드에서 밝은 픽셀 행 범위를 잰다
    out = []
    for nm, cy, half in (('due', dueY, 18), ('url', urlY, 26), ('srch', srchY, 18)):
        rr = bright_rows(cy - half, cy + half)
        out.append((nm, min(rr) if rr else -1, max(rr) if rr else -1))
    gaps = []
    for i in range(2):
        gaps.append(out[i + 1][1] - out[i][2])
    # 마지막 줄 아래 ~ 안쪽 금색 테두리(H-64)까지 빈 공간
    last = out[-1][2]
    inner = H - 32          # 안쪽 금색 테두리(y = 32 + H-64 = H-32)
    mid_bright = bright_rows(last + 4, inner - 6)
    bottom_gap = inner - last
    return {'bands': out, 'gaps': gaps, 'bottom_gap': bottom_gap, 'stray_in_bottom': len(mid_bright)}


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
        PD = "?probe=%d" % random.randint(100000, 999999)   # 정적 검사는 캐시되지 않는 임의 쿼리로 읽는다(자산 ?v= 캐시 키를 건드리지 않게)
        r = await req.get(BASE + "ads.txt"); ads = (await r.text()).strip()
        ck("[S1] /ads.txt 200 · 내용 유지", r.status == 200 and ads == 'google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0', {'status': r.status, 'txt': ads[:60]})
        r = await req.get(BASE + "index.html" + PD); idx = await r.text()
        ck("[S2] index ?v=4.12.74c · 구버전 쿼리 0 · verLine v4.12.74 · 설정행 라벨 · AdSense · naver 인증 2개",
           idx.count('?v=' + QV) >= 25 and '?v=4.12.73' not in idx and '?v=4.12.74b' not in idx and '?v=4.12.74&' not in idx and 'id="verLine">v4.12.74' in idx and '(v4.12.74)</span>' in idx
           and 'ca-pub-6434460045873857' in idx and idx.count('name="naver-site-verification"') == 2,
           {'qv': idx.count('?v=' + QV), 'v73': idx.count('v4.12.73'), 'naver': idx.count('name="naver-site-verification"')})
        r = await req.get(BASE + "sw.js" + PD); sw = await r.text()
        ck("[S3] sw.js ml-v4.12.74c · 셸 ?v=4.12.74c", ("const VERSION = 'ml-v" + QV + "'") in sw and sw.count('?v=' + QV) >= 20 and '?v=4.12.73' not in sw, {'qv': sw.count('?v=' + QV)})
        r = await req.get(BASE + "app.js" + PD); appjs = await r.text()
        r = await req.get(BASE + "v480_widgets.js" + PD); wjs = await r.text()
        r = await req.get(BASE + "v483_report.js" + PD); rjs = await r.text()
        r = await req.get(BASE + "v486_news_rank.js" + PD); njs = await r.text()
        r = await req.get(BASE + "ml_stock_brief.js" + PD); bjs = await r.text()
        ck("[S4] 버전 상수 4파일 + 뉴스랭킹/공유카드 소스 반영",
           "const VERSION = 'v4.12.74'" in appjs and "const VERSION = '4.12.74'" in wjs and "const ASSET_V = '4.12.74'" in wjs
           and "const NOTICE_LATEST = '4.12.74'" in wjs and "var VERSION = '4.12.74'" in rjs
           and 'function capNewsCleanDesc' in appjs and 'function capNewsStripPrefix' in appjs and 'function capNewsDescLine' in appjs
           and 'function drawShareContent' in bjs and 'root.openCapModal(null, nm, text, cv)' in bjs and 'ensureShareModal' not in bjs)
        m0 = re.search(r'const NOTICES = \[\s*(\{.*?\}),\n', wjs, re.S)
        n0 = json.loads(m0.group(1)) if m0 else {}
        ck("[S5] NOTICES 최상단 v4.12.74 · 4개국어 제목 + it 본문(4개국어)",
           n0.get('ver') == 'v4.12.74' and isinstance(n0.get('t'), list) and len(n0['t']) == 4
           and isinstance(n0.get('it'), list) and len(n0['it']) == 1 and len(n0['it'][0]) == 4
           and all(len(str(x)) > 30 for x in n0['it'][0])
           and all(k in n0['it'][0][0] for k in ['신문 브리핑', '100점 채점표', '공통 캡처 모달', '24%']),
           {'ver': n0.get('ver'), 't0': (n0.get('t') or [''])[0][:50]})
        ck("[S6] 뉴스랭킹 — 마일스톤 '선' 정규화(5만달러선→5만달러) 소스 반영",
           "/선$/.test(w)" in njs and 'v4.12.74' in njs)
        ck("[S7] 뉴스 캡처 A안 — 화면 순위 그대로 필러 칩 제거 · 세션 중복 칩 제거 · 1열 브리핑 프레임",
           '화면 순위 그대로' not in appjs[appjs.index('async function capNewsImage'):appjs.index('function openCapModal')]
           and 'capNewsStripPrefix' in appjs and 'descN' in appjs and 'origTitle' in appjs)
        shseg = bjs[bjs.index('function shareLines'):] if 'function shareLines' in bjs else bjs
        ck("[S8] 공유 카드 — 시세 지연 가능 제거 · 종가 기준 문구 · __ML_MARK 로고 · 커스텀 모달 0",
           '시세 지연 가능' not in shseg and '종가 기준 · 투자 권유 아님' in bjs and 'root.__ML_MARK' in bjs
           and 'data-mlbr-shclose' not in bjs and 'mlbrShareSave' not in bjs and 'ensureShareModal' not in bjs)
        await req.dispose()

        # ── 모바일 390 ────────────────────────────────────────
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg = await ctx.new_page()
        pe = []; bad = []
        pg.on("pageerror", lambda e: pe.append(str(e)))
        pg.on("response", lambda x: bad.append((x.status, x.url[:120])) if (x.status >= 400 and (x.url.startswith(BASE.rstrip('/')))) else None)
        await pg.goto(BASE + "?qa=v41274m", wait_until="domcontentloaded", timeout=90000)
        await pg.wait_for_timeout(12000)

        h = await pg.evaluate("()=>({ver:(document.getElementById('verLine')||{}).innerText||'', docW:document.documentElement.scrollWidth})")
        ck("[A0] 홈 로드 · v4.12.74 · 390px 넘침 0", 'v4.12.74' in h['ver'] and h['docW'] == 390, h)

        # ── R. 회귀: 홈 거래대금 3행 분리 + 신규 '지연' 0 + 24H A안 ──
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
        ck("[R2] 신규 '지연' 배지 0 (휴장일 — 표시 중인 N분 지연 배지 없음)", len(lag) == 0, lag)

        # ── 24H A안 회귀 (홈 CTA 실클릭 → 시장 24시간 단독 40종) ──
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

        # ── U. v486_news_rank.js 단위 테스트 ─────────────────────
        unit = await pg.evaluate("""()=>{
          const R = window.MLNewsRank;
          const mk = (title, extra) => Object.assign({ title, link: 'https://x/' + Math.random(), src: '뉴시스', cat: 'kr', ts: Date.now() }, extra || {});
          const a1 = '“비트코인 5만달러 뚫었다” 의미 있는 반등⋯22일 만에 민(MIN) 밴드 돌파';
          const a2 = '[속보] 비트코인 5만달러선 돌파';
          const t1 = R.tokens(a1), t2 = R.tokens(a2);
          const cl = R.buildRanking([mk(a1, {cat:'coin', src:'블록미디어', ts: Date.now()-600e3}), mk(a2, {cat:'coin', src:'블록미디어', ts: Date.now()-900e3})], Date.now());
          const subj = R.buildRanking([mk('삼성전자 HBM4 양산 시작 엔비디아 공급'), mk('SK하이닉스 HBM4 양산 시작 엔비디아 공급')], Date.now());
          const px1 = R.buildRanking([mk('비트코인 5만달러 돌파', {cat:'coin'}), mk('비트코인 9만달러 돌파', {cat:'coin'})], Date.now());
          const px2 = R.buildRanking([mk(a1, {cat:'coin'}), mk('[속보] 비트코인 9만달러선 돌파', {cat:'coin'})], Date.now());
          /* 실피드 풀 — 비트코인 5만달러 두 기사가 실제로 1클러스터인지 */
          let poolHit = null;
          try {
            const pool = (NEWS.pool && NEWS.pool.length ? NEWS.pool : NEWS.items) || [];
            const cls = R.buildRanking(pool, Date.now());
            const hit = cls.filter(c => (c.items||[]).some(i => /비트코인 5만달러선 돌파/.test(i.title||'')) && (c.items||[]).some(i => /비트코인 5만달러 뚫었다/.test(i.title||'')));
            const sep = cls.filter(c => (c.items||[]).some(i => /비트코인 5만달러선 돌파/.test(i.title||'')));
            poolHit = { clustersWithA2: sep.length, mergedBoth: hit.length, size: hit[0] ? hit[0].size : 0, total: cls.length };
          } catch (e) { poolHit = { err: String(e) }; }
          const t0 = performance.now();
          R.buildRanking(Array.from({ length: 400 }, (_, i) => mk('테스트 반도체 기사 ' + i + ' 엔비디아 HBM')), Date.now());
          const ms = performance.now() - t0;
          return { t1, t2, sim: R.similar(t1, t2), mergedN: cl.length, mergedSize: cl[0] ? cl[0].size : 0,
                   subjN: subj.length, subjSim: R.similar(R.tokens('삼성전자 HBM4 양산 시작 엔비디아 공급'), R.tokens('SK하이닉스 HBM4 양산 시작 엔비디아 공급')),
                   px1N: px1.length, px1Sim: R.similar(R.tokens('비트코인 5만달러 돌파'), R.tokens('비트코인 9만달러 돌파')),
                   px2N: px2.length, px2Sim: R.similar(t1, R.tokens('[속보] 비트코인 9만달러선 돌파')),
                   ethSim: R.similar(R.tokens('이더리움 5만달러 뚫었다'), t2), poolHit, ms: Math.round(ms) };
        }""")
        ck("[U1] 비트코인 5만달러 두 제목(5만달러선 포함) → 1클러스터(2건 보도)",
           unit['sim'] and unit['mergedN'] == 1 and unit['mergedSize'] == 2 and '5만달러' in unit['t2'] and '5만달러선' not in unit['t2'],
           {'t1': unit['t1'], 't2': unit['t2'], 'mergedN': unit['mergedN'], 'size': unit['mergedSize']})
        ck("[U2] 다른 주체(삼성전자 vs SK하이닉스) → 분리(합치지 않음)",
           unit['subjSim'] is False and unit['subjN'] == 2, {'sim': unit['subjSim'], 'n': unit['subjN']})
        ck("[U3] 다른 가격(비트코인 5만 vs 9만 · 5만 뚫었다 vs 9만선) → 분리 · 이더리움 5만 vs 비트코인 5만 → 분리",
           unit['px1Sim'] is False and unit['px1N'] == 2 and unit['px2Sim'] is False and unit['px2N'] == 2 and unit['ethSim'] is False,
           {'px1': [unit['px1Sim'], unit['px1N']], 'px2': [unit['px2Sim'], unit['px2N']], 'eth': unit['ethSim']})
        ph = unit.get('poolHit') or {}
        ck("[U4] 실피드 풀 — 비트코인 5만달러 두 기사가 1클러스터로 묶임 · 두 기사가 따로 남은 클러스터 1개",
           ph.get('mergedBoth') == 1 and ph.get('clustersWithA2') == 1 and (ph.get('size') or 0) >= 2,
           ph)
        ck("[U5] 랭킹 계산 400건 < 250ms", unit['ms'] < 250, f"{unit['ms']}ms")

        # ── N. 뉴스 캡처 A안 ───────────────────────────────────
        await pg.evaluate("()=>{const b=document.querySelector('#tabbar [data-nav=\"news\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(13000)
        screen = await pg.evaluate("()=>[...document.querySelectorAll('#newsRank .nrk-row .nrk-tt')].map(e=>e.textContent)")
        await pg.screenshot(path=f"{OUT}/{PFX}news_tab.png")
        ck("[N0] 뉴스 탭 TOP 10 화면 렌더 · 스크린샷", len(screen) == 10, {'n': len(screen)})
        await pg.evaluate("()=>{const c=document.getElementById('capNews'); if(c)c.click();}")
        await pg.wait_for_timeout(9000)
        c4 = await cap_snapshot(pg)
        await pg.screenshot(path=f"{OUT}/{PFX}news_capture_modal.png")
        if LOCAL:
            await save_cap_canvas(pg, f"{SCR}/local_news_capture_img.png")
        else:
            await save_cap_canvas(pg, f"{DL}/v41274_news_capture_img.png")
        ck("[N1] #capNews 실클릭 → 공통 캡처 모달 · 1050px 폭 · '지금 핫한 뉴스 TOP 10'",
           c4['vis'] and c4['imgW'] == 1050 and '지금 핫한 뉴스 TOP 10' in c4['text'].split('\n')[0], {'w': c4['imgW'], 'h': c4['imgH'], 'first': c4['text'].split('\n')[0]})
        meta = await pg.evaluate("""async()=>{ try { const r = await capNewsImage(); return r.meta; } catch(e){ return {err:String(e)}; } }""")
        tops = meta.get('top', []) if meta else []
        ck("[N2] meta.top origTitle 10건 순서가 화면 #newsRank TOP10 과 1:1",
           len(tops) == 10 and [x.get('origTitle') for x in tops] == screen, {'meta_n': len(tops), 'screen_n': len(screen)})
        # 영문 기사 → 한글 번역 (제목 + 요약)
        en_rows = [i for i, t in enumerate(tops) if (not re.search(r'[가-힣]', t.get('origTitle', ''))) and len(re.findall(r'[A-Za-z]', t.get('origTitle', ''))) >= 12]
        en_ok = all(re.search(r'[가-힣]', tops[i]['title']) for i in en_rows) and all(tops[i].get('translated') for i in en_rows)
        en_desc = [i for i, t in enumerate(tops) if t.get('translated') and t.get('hasDesc') and re.search(r'[가-힣]', t.get('desc', '')) and not re.search(r'[A-Za-z]{12,}', t.get('desc', ''))]
        ck("[N3] 영문 기사 제목+요약 한글 번역 복원 (show 에 한글 포함 · 실패 시 정직 기록)",
           (len(en_rows) == 0 and '현재 피드에 영문 기사 없음') or (len(en_rows) > 0 and en_ok),
           {'enRows': en_rows, 'translated': [tops[i]['title'][:40] for i in en_rows], 'trN': meta.get('tr'), 'enDescOk': len(en_desc),
            'enOrig': [tops[i]['origTitle'][:40] for i in en_rows]})
        ck("[N4] 한글 번역 N 칩 · 다중 보도 칩 · 요약 칩(국내/해외/코인) 1줄 슬림 · 필러 칩 0",
           len(meta.get('chips', [])) <= 3 and meta['chips'][0].strip().startswith('국내 ') and all('화면 순위 그대로' not in c for c in meta['chips'])
           and all('휴장' not in c for c in meta['chips'])
           and ((meta.get('multi') or 0) == 0 or any('다중 보도' in c for c in meta['chips']))
           and ((meta.get('tr') or 0) == 0 or any('한글 번역' in c for c in meta['chips'])),
           meta.get('chips'))
        # desc 1줄 요약
        hasDesc = [t for t in tops if t.get('hasDesc')]
        bad_desc = [t['desc'] for t in hasDesc if (not t.get('desc')) or t['desc'].endswith('…') is False and len(t['desc']) < 4
                    or re.search(r'@|기자\s*=|뉴시스\s*k|후속기사|공감언론|\[.*기자\]|◀|▶|앵커', t.get('desc', ''))]
        ck("[N5] desc 1줄 요약 실노출 — 절반 이상 행에 깨끗한 요약(기자명·이메일·보일러플레이트 0)",
           meta.get('descN', 0) >= max(5, len(tops) // 2) and len(bad_desc) == 0 and meta.get('descN', 0) == len(hasDesc),
           {'descN': meta.get('descN'), 'total': meta.get('total'), 'samples': [(t['title'][:22], t['desc'][:44]) for t in hasDesc[:4]]})
        ck("[N6] 세로 압축 — 구 카드 2450px 대비 크게 짧아짐 (≤ 2080px)",
           c4['imgH'] <= 2080 and c4['imgH'] == meta.get('devH'),
           {'old': OLD_NEWS_H, 'new': c4['imgH'], 'ratio': round(1 - c4['imgH'] / OLD_NEWS_H, 3), 'hLogical': meta.get('h')})
        # [속보] 접두사 제거 + 원문 매핑 유지
        brk_strip_ok = True
        for t in tops:
            if t.get('brk'):
                if re.match(r'^\s*(?:\[|【)\s*(?:속보|긴급|breaking)', t['title']):
                    brk_strip_ok = False
        has_brk_pref = [t for t in tops if re.match(r'^\s*(?:\[|【)\s*속보', t.get('origTitle', ''))]
        ck("[N7] ⚡ 속보 행 제목 앞 [속보]·【속보】 접두사 제거(중복 표시 0) · 원문(origTitle)은 유지",
           brk_strip_ok and all(t['origTitle'] == s for t, s in zip(tops, screen)),
           {'brkRows': [(t['origTitle'][:26], '→', t['title'][:26]) for t in has_brk_pref]})
        # 비트코인 중복 묶기(화면 실데이터)
        bc = [t for t in tops if '비트코인 5만달러' in t.get('origTitle', '')]
        ck("[N8] 실화면 비트코인 5만달러 두 기사 → 한 행으로 묶임(🔥 N건 보도 ≥ 2)",
           (len(bc) == 1 and bc[0].get('cnt', 1) >= 2) if bc else (ph.get('mergedBoth') == 1),
           {'rows': [(t['title'][:28], t.get('cnt')) for t in bc]})
        # 라이트 테마 캡처
        lmeta = await pg.evaluate("""async()=>{ try { document.documentElement.dataset.theme='light'; const r = await capNewsImage(); return { meta: r.meta, url: r.cv.toDataURL('image/png') }; } catch(e){ return {err:String(e)}; } }""")
        if lmeta.get('url'):
            fn = (f"{SCR}/local_news_capture_light.png" if LOCAL else f"{DL}/v41274_news_capture_light.png")
            open(fn, 'wb').write(base64.b64decode(lmeta['url'].split(',', 1)[1]))
        await pg.evaluate("()=>{ try { document.documentElement.dataset.theme='dark'; } catch(_){} }")
        await pg.wait_for_timeout(200)
        ck("[N9] 라이트 테마 캡처 — 같은 10건·같은 높이·origTitle 1:1 · PNG 저장",
           bool(lmeta.get('meta')) and lmeta['meta'].get('total') == 10 and [x.get('origTitle') for x in lmeta['meta'].get('top', [])] == screen,
           {'w': lmeta.get('meta', {}).get('devW'), 'h': lmeta.get('meta', {}).get('devH')})
        await pg.evaluate("()=>{ try { document.documentElement.dataset.theme='dark'; } catch(_){} }")
        await close_cap(pg)

        # ── A. 종목 AI 분석 공유 카드 (삼성전자) ────────────────
        await pg.evaluate("()=>setNav('market')")
        await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{ const b=[...document.querySelectorAll('[data-tab]')].find(e=>e.getAttribute('data-tab')==='stk'); if(b)b.click(); }")
        await pg.wait_for_timeout(2600)
        await pg.evaluate("()=>{ try { stkView.market='KR'; renderList(); paint(); } catch(_){} }")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>{ const r=[...document.querySelectorAll('#list [data-id]')].find(x=>/삼성전자/.test(x.innerText)); if(r)r.click(); }")
        ok = await wait_for(pg, "()=>!!(document.querySelector('#mlBriefSlot .mlbr'))", 40, 400)
        await wait_for(pg, "()=>{ const h=document.querySelector('#mlBriefSlot'); return h && h.__mlbrTech && h.__mlbrTech.ok && h.querySelector('[data-mlbr-sec=\"score\"]'); }", 90, 500)
        await pg.wait_for_timeout(1500)
        ai = await pg.evaluate("""()=>{ const h=document.querySelector('#mlBriefSlot'); const t=h&&h.__mlbrTech; const ft=h?h.querySelector('.mlbr-foot'):null;
            return { ok: !!(t&&t.ok), total: t&&t.score?t.score.total:null, lastDate: t&&t.score?t.score.lastDate:'', n: t&&t.score?t.score.nBars:0,
                     foot: ft?ft.innerHTML:'', scoreCard: !!(h&&h.querySelector('[data-mlbr-sec="score"]')), techCard: !!(h&&h.querySelector('[data-mlbr-sec="tech"]')),
                     shareBtn: (h&&h.querySelector('[data-mlbr-share]')||{}).innerText||'' }; }""")
        ck("[A1] 삼성전자 AI 분석 탭 — 100점 채점표·기술적 요약 카드 · 공유 버튼 · 하단 '시세 지연 가능' 제거(종가 기준)",
           ai['ok'] and ai['scoreCard'] and ai['techCard'] and '이미지 공유' in ai['shareBtn']
           and '시세 지연 가능' not in ai['foot'] and ('종가 기준' in ai['foot'] or ai['lastDate'].replace('.', '') == time.strftime('%Y%m%d')),
           {'total': ai['total'], 'lastDate': ai['lastDate'], 'foot': re.sub(r'<[^>]+>', ' | ', ai['foot'])[:120]})
        # 이미지 저장이 navigator.share 를 부르지 않는지 감시용 스텁
        await pg.evaluate("()=>{ window.__shareCalls=0; window.__lastShare=null; try { navigator.share = function(d){ window.__shareCalls++; window.__lastShare = d && d.title ? d.title : ''; return Promise.resolve(); }; navigator.canShare = function(){ return true; }; } catch(_){} }")
        # 실제 사용자 클릭(Playwright 신뢰 이벤트) — 뒤로가기 가드 예약칸도 이 제스처 안에서 장전된다
        try:
            await pg.locator('#mlBriefSlot [data-mlbr-share]').click(timeout=8000)
        except Exception:
            await pg.evaluate("()=>{ document.querySelector('#mlBriefSlot [data-mlbr-share]')?.click(); }")
        await pg.wait_for_timeout(1500)
        c5 = await cap_snapshot(pg)
        smeta = await pg.evaluate("()=>{ try { const cv=CAP.items[0].canvas; return cv && cv.__mlShare ? cv.__mlShare : null; } catch(_){ return null; } }")
        ck("[A2] '이미지 공유' 실클릭 → 공통 #capModal 열림 (#mlbrShareBd 0) · 3버튼(공유하기·이미지 복사·이미지 저장)",
           c5['vis'] and not c5['shareBd'] and not c5['shareBdExists']
           and (c5['btn']['share'] or {}).get('t') == '공유하기' and (c5['btn']['copy'] or {}).get('t') == '이미지 복사' and (c5['btn']['save'] or {}).get('t') == '이미지 저장',
           {'vis': c5['vis'], 'shareBdExists': c5['shareBdExists'], 'btn': {k: (v or {}).get('t') for k, v in c5['btn'].items()}})
        ck("[A3] 공유 카드 1080×가변(1800~3000) · 파일명 market-live-brief-005930.png · 텍스트",
           c5['cvW'] == 1080 and 1800 <= c5['cvH'] <= 3000 and c5['name'] == 'market-live-brief-005930.png' and '삼성전자 (005930)' in c5['text'],
           {'w': c5['cvW'], 'h': c5['cvH'], 'name': c5['name'], 'text': c5['text'][:80]})
        if LOCAL:
            await save_cap_canvas(pg, f"{SCR}/local_stock_ai_share.png")
        else:
            await save_cap_canvas(pg, f"{DL}/v41274_stock_ai_share.png")
        await pg.screenshot(path=f"{OUT}/{PFX}stock_ai_modal.png")
        sm = smeta or {}
        ck("[A4] 픽셀·메타 — 🎯 100점 채점표(총점·5항목·등급) + 📐 기술적 요약(판정·신호 수·지표 6칸·지지/저항)",
           bool(smeta) and sm.get('hasScore') and isinstance(sm.get('score'), int) and 0 <= sm.get('score', -1) <= 100
           and len(sm.get('cats', [])) == 5 and sm.get('verdict') in ('강력매도', '매도', '중립', '매수', '강력매수')
           and (sm.get('buys', 0) + sm.get('sells', 0) + sm.get('neut', 0)) >= 5,
           {'score': sm.get('score'), 'cats': sm.get('cats'), 'verdict': sm.get('verdict'), 'signals': [sm.get('buys'), sm.get('sells'), sm.get('neut')]})
        ck("[A5] 홈리포트급 내용 — 3줄 코멘트 · 긍정 3/주의 ≤2 · 매동 · 실적 · 공매도 · 52주/목표가 · 뉴스 · 휴장 기준일 문구",
           len(sm.get('comment', [])) == 3 and sm.get('pros') == 3 and (sm.get('risks') or 0) <= 2
           and sm.get('flow') and sm.get('fin', 0) >= 2 and sm.get('short') and sm.get('w52') and sm.get('target') and sm.get('news', 0) >= 1
           and '종가 기준' in (sm.get('due') or '') and '지연' not in (sm.get('due') or ''),
           {'comment': sm.get('comment'), 'pros': sm.get('pros'), 'risks': sm.get('risks'), 'news': sm.get('news'), 'due': sm.get('due'), 'fin': sm.get('fin')})
        # 푸터 3줄 겹침 0px 픽셀 실측
        share_path = (f"{SCR}/local_stock_ai_share.png" if LOCAL else f"{DL}/v41274_stock_ai_share.png")
        try:
            fb = footer_bands(share_path, sm.get('dueY', 0), sm.get('urlY', 0), sm.get('srchY', 0))
        except Exception as e:
            fb = {'err': str(e)}
        ck("[A6] 하단 푸터 3줄(기준·marketlive.kr·검색) 겹침 0px 픽셀 실측 · 금색 테두리와 분리",
           fb.get('err') is None and all(g >= 6 for g in fb.get('gaps', [])) and fb.get('bottom_gap', 0) >= 24 and fb.get('stray_in_bottom', 99) == 0 and all(g >= 6 for g in fb.get('gaps', []))
           and all(bd[2] > bd[1] >= 0 for bd in fb.get('bands', [])),
           {'gaps': fb.get('gaps'), 'bands': fb.get('bands'), 'bottom_gap': fb.get('bottom_gap'), 'stray': fb.get('stray_in_bottom')})
        # 이미지 저장 — <a download> 실제 다운로드, navigator.share 0
        dl_ok = False; dl_name = ''
        try:
            async with pg.expect_download(timeout=12000) as di:
                await pg.click('#capSave')
            d = await di.value
            dl_name = d.suggested_filename
            keep = f"{SCR}/dl_stock_ai_share.png"
            await d.save_as(keep)
            dl_ok = os.path.exists(keep) and os.path.getsize(keep) > 60000
        except Exception as e:
            dl_name = 'ERR ' + str(e)[:80]
        calls_after_save = await pg.evaluate("()=>window.__shareCalls||0")
        ck("[A7] '이미지 저장' 실클릭 → <a download> 실제 파일 다운로드 · navigator.share 0회",
           dl_ok and dl_name == 'market-live-brief-005930.png' and calls_after_save == 0,
           {'file': dl_name, 'saved': dl_ok, 'shareCalls': calls_after_save})
        # 공유하기 — navigator.share 1회
        await pg.click('#capShare')
        await pg.wait_for_timeout(900)
        calls_after_share = await pg.evaluate("()=>window.__shareCalls||0")
        ck("[A8] '공유하기' 실클릭 → navigator.share 1회 호출 (공유 시트)", calls_after_share >= 1, {'shareCalls': calls_after_share})
        # 뒤로가기 1번 = 가장 위 캡처만 닫힘 (시트 유지)
        await pg.go_back()
        await pg.wait_for_timeout(900)
        bk = await pg.evaluate("""()=>{ const cm=document.getElementById('capModal'), sh=document.getElementById('sheet');
            return { capHidden: !!(cm && cm.hidden), sheetOpen: !!(sh && !sh.hidden && sh.classList.contains('open')) || (typeof sheetOpen!=='undefined' && sheetOpen),
                     bd: !!(document.getElementById('mlbrShareBd') && !document.getElementById('mlbrShareBd').hidden) }; }""")
        ck("[A9] history.back() 1번 → 공통 캡처 모달만 닫힘(LIFO 1회) · 종목 상세 시트는 그대로",
           bk['capHidden'] and bk['sheetOpen'] and not bk['bd'], bk)

        # ── A10. NVDA (미장) 공유 카드 ─────────────────────────
        await pg.evaluate("()=>{ try { closeSheet(); } catch(_){} }")
        await pg.wait_for_timeout(900)
        await pg.evaluate("()=>{ try { stkView.market='US'; renderList(); paint(); } catch(_){} }")
        await pg.wait_for_timeout(2400)
        await pg.evaluate("()=>{ const r=[...document.querySelectorAll('#list .row')].find(x=>/엔비디아|NVDA|NVIDIA/.test(x.innerText)); if(r)r.click(); }")
        await wait_for(pg, "()=>!!(document.querySelector('#mlBriefSlot .mlbr'))", 40, 400)
        await wait_for(pg, "()=>{ const h=document.querySelector('#mlBriefSlot'); return h && h.__mlbrTech && h.__mlbrTech.ok && h.querySelector('[data-mlbr-sec=\"score\"]'); }", 90, 500)
        await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{ document.querySelector('#mlBriefSlot [data-mlbr-share]')?.click(); }")
        await pg.wait_for_timeout(1500)
        c6 = await cap_snapshot(pg)
        nmeta = await pg.evaluate("()=>{ try { const cv=CAP.items[0].canvas; return cv && cv.__mlShare ? cv.__mlShare : null; } catch(_){ return null; } }")
        nv = nmeta or {}
        if LOCAL:
            await save_cap_canvas(pg, f"{SCR}/local_nvda_ai_share.png")
        else:
            await save_cap_canvas(pg, f"{DL}/v41274_nvda_ai_share.png")
        ck("[A10] NVDA(미장) 공유 카드 — #capModal · 1080×가변 · 채점표·기술 요약·뉴스 2줄 · 빈 판 0",
           c6['vis'] and not c6['shareBdExists'] and c6['cvW'] == 1080 and c6['name'] == 'market-live-brief-NVDA.png'
           and nv.get('hasScore') and len(nv.get('cats', [])) == 5 and nv.get('w52') and nv.get('target')
           and nv.get('news', 0) >= 1 and len(nv.get('comment', [])) >= 2 and '종가 기준' in (nv.get('due') or ''),
           {'h': c6['cvH'], 'score': nv.get('score'), 'cats': nv.get('cats'), 'comment': nv.get('comment'), 'news': nv.get('news'), 'due': nv.get('due')})
        await close_cap(pg)
        await pg.evaluate("()=>{ try { closeSheet(); } catch(_){} }")
        await pg.wait_for_timeout(800)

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

        # ── R5. 공지 모달 (설정 → 공지사항) ──────────────────────
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"tools\"]'); if(b)b.click(); }")
        await pg.wait_for_timeout(1400)
        await pg.evaluate("()=>{ const n=document.getElementById('noticeRowBtn'); if(n)n.scrollIntoView({block:'center'}); }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("()=>{ const n=document.getElementById('noticeRowBtn'); if(n)n.click(); }")
        await pg.wait_for_timeout(1300)
        nt = await pg.evaluate("""()=>{const w=document.querySelector('.w480-modal-wrap'); if(!w) return null; const it=w.querySelector('.w480-nt-item.is-new');
            return {open:!!w, ver:(it?it.querySelector('.w480-nt-ver'):{}).innerText||'', nw:(it?it.querySelector('.w480-nt-new'):{}).innerText||'',
              ttl:(it?it.querySelector('.w480-nt-ttl'):{}).innerText||'', body:(it?it.innerText.replace(/\\s+/g,' '):'').slice(0,160), rowLbl:(document.getElementById('noticeRowTxt')||{}).innerText||''};}""")
        ck("[R5] 설정 → 공지사항 실클릭 → 모달 최상단 v4.12.74 NEW · 4개국어 제목 · 본문",
           nt and nt['open'] and nt['ver'] == 'v4.12.74' and nt['nw'] == 'NEW' and len(nt['ttl']) > 5
           and '신문 브리핑' in nt['ttl'] and 'v4.12.74' in nt['rowLbl'], nt)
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

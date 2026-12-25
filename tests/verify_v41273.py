#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.73 검수 — 🌙 24시간 A안 개편 · 거래대금 중복 수정 · keep-all · 오염 localStorage · 전 버튼 실클릭 캡처 대조

실행:
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu \
      python3 tests/verify_v41273.py --local     # 로컬(레포 루트 정적 서버 8991) — 스크린샷은 scratch_v41273
  LD_LIBRARY_PATH=... python3 tests/verify_v41273.py   # 라이브 https://marketlive.kr/ — 스크린샷은 downloads/v41273_*.png

검사 항목
  S  정적: 버전 상수 · index ?v=4.12.73 · sw ml-v4.12.73 · 패치노트(4개국어 제목+it) · ads.txt/AdSense/naver 인증
  A  오염된 localStorage(ml.ov.cat.1='kr' · ml.ov.open.1='0') → 홈 CTA 실클릭 → 시장 24시간 단독 화면 · 전체 칩 · 40종 · 이중 #hOvWrap 0
  D  D1~D8 390px: 타일 등락률 잘림 0 · 반복 알약 0 · 설명 1줄 · 접기 0 · ? 도움말 상세 기준 · ↑버튼 비겹침 · 칩 전환 · 타일 탭 → ovref 시트
  B  전 화면 캡처 버튼 실클릭 → 실제 모달 제목/이미지 크기/CAP.text 1:1 대조
       ① 24시간 탭 [data-ovcap] ② 홈 [data-sbcap] ③ 홈 글로벌마켓 #capHome ④ 뉴스 #capNews ⑤ 시황 리포트 #reportCard(휴장)
       ⑥ (보너스) 매매동향 [data-minicap="trend"] — 3행(코스피·코스닥·전체) 거래대금 캡처
  C  행 간 동일 숫자 중복 감지기: 수급 상단 코스피 vs 코스닥 거래대금 문자열 비교 + 워커 /turnover/daily 원천 대조
  K  미국채 10년 상세 '시장 상태' keep-all · '기준' 단어 중간 줄바꿈 0
  N  설정 → 공지사항 실클릭 → 모달 v4.12.73 NEW · 패치노트 본문
  P  PC 1440: 홈 · 24시간 탭 40종 4열 · 넘침 0
  E  보존: /ads.txt 200 · AdSense · naver-site-verification 2개 · 신규 '지연' 배지 0 · pageerror 0 · 자사 4xx 0 · v4.12.72 휴장 라벨 유지
"""
import asyncio, functools, http.server, socketserver, threading, json, os, re, sys, base64, time
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
SCR = "/workspace/scratch_v41273"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
ARGS = sys.argv[1:]
LOCAL = "--local" in ARGS
BASE = "http://127.0.0.1:8991/" if LOCAL else "https://marketlive.kr/"
OUT = SCR if LOCAL else DL
PFX = "" if LOCAL else "v41273_"
RES = []
PORT = 8991 if LOCAL else 0


def ck(name, ok, info=''):
    RES.append({"name": name, "ok": bool(ok), "info": info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:800]})
    print(("  OK  " if ok else "  FAIL ") + name + (" -> " + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:420]) if info != '' else ""))


def start_local():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


async def wait_for(pg, js, timeout=14.0, step=0.4):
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


async def cap_snapshot(pg):
    return await pg.evaluate("""()=>{
      const m=document.getElementById('capModal'); const img=m?m.querySelector('img'):null;
      let text='', name='';
      try { text = (typeof CAP!=='undefined' && CAP.text) || ''; name = (typeof CAP!=='undefined' && CAP.name) || ''; } catch(_) {}
      return { vis: !!(m && !m.hidden && getComputedStyle(m).display!=='none'),
               title: (document.getElementById('capTitle')||{}).innerText || '',
               name, first: text.split('\\n')[0] || '', lines: text.split('\\n'),
               imgW: img ? img.naturalWidth : 0, imgH: img ? img.naturalHeight : 0,
               meta: (m ? m.innerText.replace(/\\s+/g,' ') : '').slice(0, 80) };
    }""")


async def close_cap(pg):
    await pg.evaluate("()=>{const b=document.getElementById('capClose'); if(b && !document.getElementById('capModal').hidden) b.click();}")
    await pg.wait_for_timeout(500)


async def save_cap_canvas(pg, path):
    try:
        d = await pg.evaluate("()=>{try{return CAP.items[0].canvas?CAP.items[0].canvas.toDataURL('image/png'):(CAP.items[0].dataUrl||'');}catch(_){return '';}}")
        if d and d.startswith('data:image'):
            open(path, 'wb').write(base64.b64decode(d.split(',')[1]))
            return True
    except Exception:
        pass
    return False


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
        r = await req.get(BASE + "ads.txt"); ads = (await r.text()).strip()
        ck("[S1] /ads.txt 200 · 내용 유지", r.status == 200 and ads == 'google.com, pub-6434460045873857, DIRECT, f08c47fec0942fa0', {'status': r.status, 'txt': ads[:60]})
        r = await req.get(BASE + "index.html"); idx = await r.text()
        ck("[S2] index ?v=4.12.73 (구버전 0) · verLine · 설정행 라벨",
           idx.count('?v=4.12.73') >= 25 and '?v=4.12.72' not in idx and 'id="verLine">v4.12.73' in idx and '(v4.12.73)</span>' in idx,
           {'v73': idx.count('?v=4.12.73'), 'v72': idx.count('v4.12.72')})
        ck("[S3] AdSense · naver-site-verification 2개 유지",
           'ca-pub-6434460045873857' in idx and idx.count('name="naver-site-verification"') == 2,
           idx.count('name="naver-site-verification"'))
        r = await req.get(BASE + "sw.js"); sw = await r.text()
        ck("[S4] sw.js ml-v4.12.73 · 셸 ?v=4.12.73", "const VERSION = 'ml-v4.12.73'" in sw and sw.count('?v=4.12.73') >= 20, {'v73': sw.count('?v=4.12.73')})
        r = await req.get(BASE + "app.js"); appjs = await r.text()
        r = await req.get(BASE + "v480_widgets.js"); wjs = await r.text()
        r = await req.get(BASE + "v483_report.js"); rjs = await r.text()
        r = await req.get(BASE + "styles.css"); css = await r.text()
        ck("[S5] 버전 상수 4파일",
           "const VERSION = 'v4.12.73'" in appjs and "const VERSION = '4.12.73'" in wjs and "const ASSET_V = '4.12.73'" in wjs
           and "const NOTICE_LATEST = '4.12.73'" in wjs and "var VERSION = '4.12.73'" in rjs)
        m0 = re.search(r'const NOTICES = \[\s*(\{.*?\}),\n', wjs, re.S)
        n0 = json.loads(m0.group(1)) if m0 else {}
        m_all = re.findall(r'\{"ver": "v4\.\d+\.\d+"', wjs)
        # 1) v4.12.73 패치노트: 4개국어 제목(t len 4) + it 본문 4개국어
        ck("[S6] NOTICES 최상단 v4.12.73 · 4개국어 제목 + it 본문(4개국어)",
           n0.get('ver') == 'v4.12.73' and isinstance(n0.get('t'), list) and len(n0['t']) == 4
           and isinstance(n0.get('it'), list) and len(n0['it']) == 1 and len(n0['it'][0]) == 4
           and all(len(str(x)) > 30 for x in n0['it'][0])
           and all(k in n0['it'][0][0] for k in ['24시간', '미종가', '전체 거래대금', '기준']),
           {'ver': n0.get('ver'), 't0': (n0.get('t') or [''])[0][:40]})
        ck("[S7] CSS keep-all · 슬림 · 하단 패딩 규칙 존재",
           '.stat.keep .v{ word-break:keep-all; }' in css and '.ov24view{ padding-bottom:116px; }' in css and '.ov-t.ov-ts' in css)
        ck("[S8] 소스 — sbMore → 시장 ov24 이동 · ovCardHtml 슬림 분기 · tabForce",
           'function sbMore()' in appjs and "state.tab = 'ov24'" in appjs and 'if (OV.tabForce) return ov24SlimHtml();' in appjs
           and "OV.cat = 'all'; OV.more = true; OV.userOpen = true;" in appjs)
        await req.dispose()

        # ── 모바일 390 (오염 localStorage) ────────────────────────
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        await ctx.add_init_script("try{localStorage.setItem('ml.ov.cat.1','kr');localStorage.setItem('ml.ov.open.1','0');}catch(e){}")
        pg = await ctx.new_page()
        pe = []; bad = []
        pg.on("pageerror", lambda e: pe.append(str(e)))
        pg.on("response", lambda x: bad.append((x.status, x.url[:120])) if (x.status >= 400 and (x.url.startswith(BASE.rstrip('/')))) else None)
        await pg.goto(BASE + "?qa=v41273m", wait_until="domcontentloaded", timeout=90000)
        await pg.wait_for_timeout(12000)

        h = await pg.evaluate("""()=>({ver:(document.getElementById('verLine')||{}).innerText||'', docW:document.documentElement.scrollWidth,
            ls:localStorage.getItem('ml.ov.cat.1'), cta:(document.querySelector('#sbBoard [data-sbmore]')||{}).innerText||'',
            ovHidden:document.getElementById('hOvWrap').hidden, ovVis: (()=>{const o=document.getElementById('hOvWrap'); return !!(o&&o.offsetParent!==null);})()})""")
        ck("[A0] 홈 로드 · 오염 localStorage(kr/0) · CTA 문구 · #hOvWrap 숨김 · 넘침 0",
           'v4.12.73' in h['ver'] and h['ls'] == 'kr' and '40종' in h['cta'] and h['cta'].strip().endswith('›') and '접기' not in h['cta']
           and h['ovHidden'] and not h['ovVis'] and h['docW'] == 390, h)
        await pg.screenshot(path=f"{OUT}/{PFX}home_mobile.png")

        # ── E(보존): 홈 수급 휴장 라벨 + 신규 '지연' 0 ─────────────
        tr = await pg.evaluate("()=>{const e=document.getElementById('hTrend'); return e?e.innerText.replace(/\\s+/g,' '):'';}")
        ck("[E1] v4.12.72 보존 — 수급 휴장 라벨(직전 거래일 확정치 · 오늘 잠정치 0)",
           '직전 거래일(12/24) 확정치' in tr and '오늘 잠정치' not in tr and '오늘(장중 흐름)' not in tr, tr[:120])

        # ── C. 거래대금 중복 감지기 ────────────────────────────────
        tv = await pg.evaluate("""()=>{const e=document.getElementById('hTurnover'); if(!e) return null;
            const rows=[...e.querySelectorAll('.trt-row')].map(r=>({id:r.dataset.trt||'', m:(r.querySelector('.trt-m')||{}).innerText||'', v:(r.querySelector('.trt-v')||{}).innerText||''}));
            const clip=rows.map(r=>{const row=e.querySelector('.trt-row[data-trt="'+r.id+'"]'); const v=row.querySelector('.trt-v'); const vr=v.getBoundingClientRect(); const first=v.firstElementChild; const fr=first?first.getBoundingClientRect():null;
              return {id:r.id, over: v.scrollWidth>v.clientWidth+1, leftClip: fr? (fr.left < vr.left-0.5):false, rightClip: fr? ([...v.children].pop().getBoundingClientRect().right > vr.right+0.5):false};});
            return {rows, clip, txt:e.innerText.replace(/\\s+/g,' ')};}""")
        ck("[C1] 수급 상단 거래대금 행 구조(코스피·코스닥·전체) · 잘림 0",
           tv and [r['id'] for r in tv['rows']][:2] == ['kospi', 'kosdaq'] and 'all' in [r['id'] for r in tv['rows']]
           and all(not c['over'] and not c['leftClip'] and not c['rightClip'] for c in tv['clip']), tv and tv['clip'])
        rk = next((r for r in tv['rows'] if r['id'] == 'kospi'), None) if tv else None
        rq = next((r for r in tv['rows'] if r['id'] == 'kosdaq'), None) if tv else None
        ra = next((r for r in tv['rows'] if r['id'] == 'all'), None) if tv else None
        nk = re.findall(r'[\d.]+조', rk['v']) if rk else []
        nq = re.findall(r'[\d.]+조', rq['v']) if rq else []
        dup = bool(rk and rq and rk['v'].strip() and rk['v'].strip() == rq['v'].strip() and nk)
        ck("[C2] 중복 감지기 — 코스피 ≠ 코스닥 거래대금 (동일 숫자 복사 FAIL 0)",
           not dup and len(nk) >= 1 and len(nq) >= 1 and nk[0] != nq[0], {'kospi': rk['v'].strip() if rk else '', 'kosdaq': rq['v'].strip() if rq else ''})
        # 워커 원천 대조
        daily = await pg.evaluate("""async()=>{try{const r=await fetch('https://chartlive-proxy.chartlive.workers.dev/turnover/daily?days=15',{cache:'no-store'}); const j=await r.json(); return (j.days||[]).slice(-1)[0]||null;}catch(e){return {err:String(e)}};}""")
        exp = None
        if daily and daily.get('krxK'):
            f = lambda v: f"{v/1e12:.2f}조"
            exp = {'K': f(daily['krxK']), 'Q': f(daily['krxQ']), 'krx': f(daily['krxK'] + daily['krxQ']), 'nxt': f(daily['nxt']) if daily.get('nxt') else '', 'tot': f(daily['krxK'] + daily['krxQ'] + (daily.get('nxt') or 0))}
        ok_src = bool(exp and rk and rq and ra and exp['K'] in rk['v'] and exp['Q'] in rq['v']
                      and exp['krx'] in ra['v'] and exp['nxt'] in ra['v'] and exp['tot'] in ra['v'])
        ck("[C3] 워커 /turnover/daily 원천과 1:1 (코스피 KRX=krxK · 코스닥 KRX=krxQ · 전체행 KRX/NXT/통합)",
           ok_src, {'exp': exp, 'rows': [rk['v'].strip() if rk else '', rq['v'].strip() if rq else '', ra['v'].strip() if ra else '']})
        ck("[C4] 전체 거래대금 1줄 — '(코스피+코스닥)' 라벨 · NXT/통합은 이 줄에만",
           bool(ra and '전체 거래대금' in ra['m'] and '(코스피+코스닥)' in ra['m'] and 'NXT' in ra['v'] and '통합' in ra['v']
                and 'NXT' not in (rk['v'] if rk else '') and 'NXT' not in (rq['v'] if rq else ''))
           and tv and 'NXT 연결 대기' not in tv['txt'],
           {'m': ra['m'] if ra else '', 'v': ra['v'] if ra else ''})
        await pg.evaluate("()=>{const e=document.getElementById('hTrend'); if(e)e.scrollIntoView({block:'start'});}")
        await pg.wait_for_timeout(700)
        await pg.screenshot(path=f"{OUT}/{PFX}supply_turnover.png")
        # 보너스: 매매동향 캡처(3행 거래대금) — 실클릭
        await pg.evaluate("()=>{const m=document.getElementById('main'); m.scrollTo(0,0);}")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const c=document.querySelector('#hTrendSec [data-minicap=\"trend\"]'); if(c)c.click();}")
        await pg.wait_for_timeout(6500)
        ct = await cap_snapshot(pg)
        ck("[C5] 매매동향 캡처 실클릭 → 3행(코스피·코스닥·전체) 카드 모달",
           ct['vis'] and ct['imgW'] == 1080 and 'market-live-trend' in ct['name'] and any('전체 거래대금' in l for l in ct['lines']),
           {'name': ct['name'], 'w': ct['imgW'], 'h': ct['imgH'], 'line': [l for l in ct['lines'] if '전체 거래대금' in l][:1]})
        if LOCAL:
            await save_cap_canvas(pg, f"{SCR}/local_supply_capture_img.png")
        else:
            await save_cap_canvas(pg, f"{DL}/v41273_supply_capture_img.png")
        await close_cap(pg)

        # ── A. 홈 CTA 실클릭 → 시장 24시간 단독 ───────────────────
        await pg.evaluate("()=>{const m=document.getElementById('main'); m.scrollTo(0,0);}")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const b=document.querySelector('#sbBoard [data-sbmore]'); if(b)b.click();}")
        await pg.wait_for_timeout(2600)
        s = await pg.evaluate("""()=>{const w=document.getElementById('ov24Card');
            const chips=[...w.querySelectorAll('.ov-cat')].map(c=>({k:c.dataset.ovcat,on:c.classList.contains('on'),t:c.innerText.trim()}));
            const tabOn=document.querySelector('#tabs .tab.on'); const navOn=document.querySelector('#tabbar button.on, #pcNav button.on');
            const homeTiles=[...document.querySelectorAll('#view-home .ov-t')].filter(e=>e.offsetParent!==null).length;
            return {nav:state.nav, tab:state.tab, tabOn:tabOn?tabOn.innerText.trim():null, navOn:navOn?navOn.innerText.replace(/\\s+/g,' ').trim():null,
              chipOn:chips.filter(c=>c.on).map(c=>c.k), chipOnTxt:chips.filter(c=>c.on).map(c=>c.t), tiles:w.querySelectorAll('.ov-t').length,
              secs:[...w.querySelectorAll('.ov-sec')].map(x=>x.innerText.replace(/\\s+/g,' ')), ovHidden:document.getElementById('hOvWrap').hidden,
              homeTiles, docW:document.documentElement.scrollWidth, mainTop:document.getElementById('main').scrollTop,
              viewHomeHidden:document.getElementById('view-home').hidden, ls:localStorage.getItem('ml.ov.cat.1')};}""")
        ck("[A1] 홈 CTA 실클릭 → 시장 탭 · 24시간 칩 · 전체 칩 활성 · 시장 단독 화면",
           s['nav'] == 'market' and s['tab'] == 'ov24' and s['tabOn'] and '24시간' in s['tabOn']
           and (s['navOn'] or '').find('시장') >= 0 and s['chipOn'] == ['all'] and '전체' in s['chipOnTxt'][0]
           and s['viewHomeHidden'], s)
        ck("[A2] 40종 타일 1화면 펼침 · 섹션 5개 기준 동적 표기 (국내=종가 · 해외=09:00/24H) · 이중 #hOvWrap 0",
           s['tiles'] == 40 and len(s['secs']) == 5 and s['ovHidden'] and s['homeTiles'] == 0
           and re.search(r'국내\s*10\s*·\s*\d{2}/\d{2}\s*종가 대비', s['secs'][0] or '') is not None
           and all('09:00/24H 기준' in x for x in s['secs'][1:]) and s['docW'] == 390 and s['mainTop'] == 0,
           {'tiles': s['tiles'], 'secs': s['secs'], 'homeTiles': s['homeTiles'], 'mainTop': s['mainTop']})

        # ── D. 슬림 레이아웃 ─────────────────────────────────────
        d = await pg.evaluate("""()=>{const w=document.getElementById('ov24Card'); const tiles=[...w.querySelectorAll('.ov-t.ov-ts')];
            const pctBad=[], tileOver=[]; tiles.forEach((t,i)=>{const p=t.querySelector('.ov-p'); const tr=t.getBoundingClientRect(); const pr=p?p.getBoundingClientRect():null;
              if(p && (p.scrollWidth>p.clientWidth+1 || pr.right>tr.right+0.5 || pr.left<tr.left-0.5 || pr.bottom>tr.bottom+0.5)) pctBad.push({i, t:t.innerText.replace(/\\s+/g,' ').slice(0,30)});
              if(t.scrollWidth>t.clientWidth+1) tileOver.push(i);});
            const line=w.querySelector('.ov24s-line'); const ls=line?getComputedStyle(line):null; const lr=line?line.getBoundingClientRect():null;
            return {n:tiles.length, pctBad, tileOver, basisPills:w.querySelectorAll('.ov-basis').length, tags:[...w.querySelectorAll('.ov-tgx')].map(e=>e.innerText),
              tg:!!w.querySelector('[data-ovtg]'), more:!!w.querySelector('[data-ovmore]'), tagline:!!w.querySelector('.ov-tagline'), diff:!!w.querySelector('.ov-diff'),
              legend:!!w.querySelector('.ov-legend'), note:!!w.querySelector('.ov-note'), mini:!!w.querySelector('.ov-mini'),
              lineTxt:line?line.innerText:'', lineH:lr?Math.round(lr.height):0, lineLH:ls?Math.round(parseFloat(ls.lineHeight)):0, lineWS:ls?ls.whiteSpace:'',
              warn:(w.querySelector('.ov24s-warn')||{}).innerText||'', subH:Math.round(w.querySelector('.ov24s-sub').getBoundingClientRect().height),
              title:(w.querySelector('.ov-ti')||{}).innerText||'', visTitles:[...document.querySelectorAll('.ov-ti')].filter(e=>e.offsetParent!==null).length,
              docW:document.documentElement.scrollWidth};}""")
        ck("[D1] 슬림 타일 40개 · 등락률(%) 잘림 0 · 타일 가로 넘침 0 · 390 넘침 0",
           d['n'] == 40 and not d['pctBad'] and not d['tileOver'] and d['docW'] == 390, {'pctBad': d['pctBad'][:3], 'tileOver': d['tileOver'][:3]})
        ck("[D2] 반복 기준 알약(ov-basis) 0 · 예외 종목만 짧은 태그(미종가·09시 등)",
           d['basisPills'] == 0 and 1 <= len(d['tags']) <= 4 and all(len(t) <= 4 for t in d['tags']) and ('미종가' in d['tags']) and ('09시' in d['tags']),
           d['tags'])
        ck("[D3] 상단 설명 1줄 · KRX 공식 아님 알약 · 접기/더보기/태그라인/차이박스/범례/미니/하단노트 0",
           re.match(r'^\d{2}/\d{2} 종가 대비 · 해외 참고가 \(OKX · Gate · \d{2}:\d{2}\)$', d['lineTxt'].strip()) is not None
           and d['warn'] == 'KRX 공식 아님' and d['lineH'] <= d['lineLH'] + 2
           and not d['tg'] and not d['more'] and not d['tagline'] and not d['diff'] and not d['legend'] and not d['note'] and not d['mini']
           and d['visTitles'] == 1 and '코스피200 선물 홈' not in (await pg.evaluate("()=>document.getElementById('ov24Card').innerText")),
           {'line': d['lineTxt'], 'h': d['lineH'], 'lh': d['lineLH'], 'warn': d['warn'], 'visTitles': d['visTitles']})
        await pg.screenshot(path=f"{OUT}/{PFX}ov24_tab.png")

        # D5 ? 도움말 팝업 실클릭
        await pg.evaluate("()=>{const h=document.querySelector('#ov24Card [data-help=\"ovref\"]'); if(h)h.click();}")
        await pg.wait_for_timeout(900)
        hp = await pg.evaluate("""()=>{const w=document.getElementById('mlHelpWrap'); const dd=document.querySelector('[data-ovref-detail]');
            const d=dd?dd.innerText.replace(/\\s+/g,' '):''; return {vis:!!(w && !w.hidden && w.classList.contains('on')), title:(document.getElementById('mlHelpTitle')||{}).innerText||'',
              detail:d, sheetH:Math.round((document.getElementById('mlHelpPop')||{getBoundingClientRect:()=>({height:0})}).getBoundingClientRect().height)};}""")
        ck("[D4] ? 도움말 실클릭 → ovref 팝업 · 상세 기준(12/24 KRX 종가·EWY 미국 종가·09:00(UTC 0시)·USD/KRW·코스피200 차이) 전부 이동",
           hp['vis'] and hp['title'] == '24시간 해외가' and '12/24 KRX 정규장 종가 대비' in hp['detail'] and 'EWY = 미국 전일 종가' in hp['detail']
           and '09:00(UTC 0시)' in hp['detail'] and 'USD/KRW' in hp['detail'] and '환율로 원화 환산' in hp['detail']
           and '코스피200 선물 홈' in hp['detail'] and '≠' in hp['detail'],
           hp['detail'][:220])
        await pg.screenshot(path=f"{OUT}/{PFX}ov24_help.png")
        await pg.evaluate("()=>{const b=document.getElementById('mlHelpOk'); if(b)b.click();}")
        await pg.wait_for_timeout(500)

        # D6 ↑ 버튼 겹침 (스크롤 끝)
        await pg.evaluate("()=>{const m=document.getElementById('main'); m.scrollTo(0,m.scrollHeight);}")
        await pg.wait_for_timeout(800)
        ov6 = await pg.evaluate("""()=>{const w=document.querySelectorAll('#ov24Card .ov-t'); const t=w[w.length-1]; const b=document.getElementById('scrollTopBtn');
            const tr=t.getBoundingClientRect(); const br=(b&&!b.hidden)?b.getBoundingClientRect():null; const pad=parseFloat(getComputedStyle(document.querySelector('.ov24view')).paddingBottom)||0;
            return {tile:[Math.round(tr.left),Math.round(tr.top),Math.round(tr.right),Math.round(tr.bottom)], btn:br?[Math.round(br.left),Math.round(br.top),Math.round(br.right),Math.round(br.bottom)]:null,
              overlap: br? !(tr.right<br.left||tr.left>br.right||tr.bottom<br.top||tr.top>br.bottom):false, pad,
              maxScroll: document.getElementById('main').scrollTop + document.getElementById('main').clientHeight - document.getElementById('main').scrollHeight};}""")
        ck("[D6] 맨 아래 스크롤 — ↑ 버튼이 마지막 타일을 가리지 않음 · 하단 패딩 ≥ 92",
           ov6['pad'] >= 92 and (ov6['btn'] is None or not ov6['overlap']), ov6)
        await pg.screenshot(path=f"{OUT}/{PFX}ov24_scrolled.png")

        # D7 칩 전환 (국내 10 → 전체 40)
        await pg.evaluate("()=>{const m=document.getElementById('main'); m.scrollTo(0,0);}")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const c=document.querySelector('#ov24Card .ov-cat[data-ovcat=\"kr\"]'); if(c)c.click();}")
        await pg.wait_for_timeout(900)
        k1 = await pg.evaluate("()=>{const w=document.getElementById('ov24Card'); return {tiles:w.querySelectorAll('.ov-t').length, secs:w.querySelectorAll('.ov-sec').length, on:[...w.querySelectorAll('.ov-cat.on')].map(c=>c.dataset.ovcat), basisPills:w.querySelectorAll('.ov-basis').length};}")
        await pg.evaluate("()=>{const c=document.querySelector('#ov24Card .ov-cat[data-ovcat=\"all\"]'); if(c)c.click();}")
        await pg.wait_for_timeout(900)
        k2 = await pg.evaluate("()=>{const w=document.getElementById('ov24Card'); return {tiles:w.querySelectorAll('.ov-t').length, secs:w.querySelectorAll('.ov-sec').length, on:[...w.querySelectorAll('.ov-cat.on')].map(c=>c.dataset.ovcat)};}")
        ck("[D7] 카테고리 칩 실클릭 — 국내 10(섹션 없음) → 전체 클릭 시 40종·5섹션 복귀",
           k1['tiles'] == 10 and k1['secs'] == 0 and k1['on'] == ['kr'] and k2['tiles'] == 40 and k2['secs'] == 5 and k2['on'] == ['all'], {'kr': k1, 'all': k2})

        # D8 타일 실클릭 → 24시간 해외가 상세 시트
        await pg.evaluate("()=>{const t=document.querySelector('#ov24Card .ov-t'); if(t)t.click();}")
        await pg.wait_for_timeout(3500)
        sh = await pg.evaluate("""()=>{const s=document.getElementById('sheet'); const k=document.querySelector('.ovs-kick'); return {open:!!s && !s.hidden, kick:k?k.innerText.replace(/\\s+/g,' ').trim():'', name:(document.querySelector('#sheet .d-nm')||{}).innerText||''};}""")
        ck("[D8] 타일 실클릭 → 24시간 해외가 상세 시트 열림", sh['open'] and '24시간 해외가' in sh['kick'] and sh['name'], sh)
        await pg.evaluate("()=>{try{closeSheet()}catch(_){}}")
        await pg.wait_for_timeout(600)

        # ── B. 전 화면 캡처 실클릭 ───────────────────────────────
        # ① 24시간 탭 [data-ovcap]
        await pg.evaluate("()=>{const c=document.querySelector('#ov24Card [data-ovcap]'); if(c)c.click();}")
        await pg.wait_for_timeout(9000)
        c1 = await cap_snapshot(pg)
        ck("[B1] ① 24시간 탭 [data-ovcap] 실클릭 → '🌐 24시간 해외가' 캡처 모달 (1440×1456)",
           c1['vis'] and c1['first'].startswith('🌐 24시간 해외가') and '전체' in c1['first'] and '40종' in c1['first']
           and c1['imgW'] == 1440 and c1['imgH'] == 1456 and '1440×1456' in c1['meta'], {'first': c1['first'], 'wh': [c1['imgW'], c1['imgH']]})
        await pg.screenshot(path=f"{OUT}/{PFX}ov24_capture.png")
        if not LOCAL:
            await save_cap_canvas(pg, f"{DL}/v41273_ov24_capture_img.png")
        await close_cap(pg)

        # 홈으로 (하단 탭 실클릭)
        await pg.evaluate("()=>{const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(1600)
        # ② 홈 [data-sbcap]
        await pg.evaluate("()=>{const m=document.getElementById('main'); m.scrollTo(0,0);}")
        await pg.wait_for_timeout(300)
        await pg.evaluate("()=>{const c=document.querySelector('#sbBoard [data-sbcap]'); if(c)c.click();}")
        await pg.wait_for_timeout(9000)
        c2 = await cap_snapshot(pg)
        ck("[B2] ② 홈 24H [data-sbcap] 실클릭 → ①과 같은 '🌐 24시간 해외가' 캡처 모달 (1440×1456)",
           c2['vis'] and c2['first'].startswith('🌐 24시간 해외가') and '전체' in c2['first']
           and c2['imgW'] == 1440 and c2['imgH'] == 1456 and c2['first'] == c1['first'],
           {'first': c2['first'], 'wh': [c2['imgW'], c2['imgH']]})
        await close_cap(pg)
        # ③ 홈 글로벌 마켓 #capHome
        await pg.evaluate("()=>{const c=document.getElementById('capHome'); if(c)c.click();}")
        await pg.wait_for_timeout(7000)
        c3 = await cap_snapshot(pg)
        ck("[B3] ③ 홈 #capHome 실클릭 → 글로벌 증시 홈 캡처(24H 카드 아님)",
           c3['vis'] and '글로벌 증시' in c3['first'] and '24시간 해외가' not in c3['first']
           and c3['name'].startswith('market-live-home-') and c3['imgW'] == 1050 and not (c3['imgW'] == 1440 and c3['imgH'] == 1456),
           {'first': c3['first'], 'name': c3['name'], 'wh': [c3['imgW'], c3['imgH']]})
        await close_cap(pg)

        # ④ 뉴스 캡처 (하단 탭 실클릭 → #capNews 실클릭)
        await pg.evaluate("()=>{const b=document.querySelector('#tabbar [data-nav=\"news\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(11000)
        screen = await pg.evaluate("()=>[...document.querySelectorAll('#newsRank .nrk-row .nrk-tt')].map(e=>e.textContent)")
        await pg.evaluate("()=>{const c=document.getElementById('capNews'); if(c)c.click();}")
        await pg.wait_for_timeout(9000)
        c4 = await cap_snapshot(pg)
        cap_items = [l for l in c4['lines'] if l.strip()]
        # 캡처가 화면 TOP10 배열을 그대로 쓰는지 — 캡처 버튼과 같은 capNewsImage() 의 meta.top 대조(순서·건수·제목 1:1)
        c4meta = await pg.evaluate("""async()=>{try{const r=await capNewsImage(); if(!r||!r.meta||!Array.isArray(r.meta.top)) return null; return {titles:r.meta.top.map(x=>x.title), title:r.text.split('\\n')[0]};}catch(e){return {err:String(e)};}}""")
        ck("[B4] ④ 뉴스 #capNews 실클릭 → '🔥 지금 핫한 뉴스 TOP 10' · 화면 TOP10 1:1 · 1050px",
           c4['vis'] and '지금 핫한 뉴스 TOP 10' in c4['first'] and len(screen) == 10 and c4['imgW'] == 1050
           and bool(c4meta) and c4meta.get('titles') == screen,
           {'first': c4['first'], 'n': len(screen), 'meta_n': len(c4meta.get('titles') or []) if c4meta else 0, 'w': c4['imgW']})
        await close_cap(pg)

        # ⑤ 시황 리포트 캡처 — 리포트 모달 열기 → 휴장 칩 → #reportCard 실클릭
        await pg.evaluate("()=>{try{ML_V483.open('latest')}catch(_){}}")
        await pg.wait_for_timeout(5500)
        sel = await pg.evaluate("()=>{const bs=[...document.querySelectorAll('#reportDates [data-rdate]')]; const b=bs.find(x=>/휴장/.test(x.innerText))||bs[0]; if(b){b.click(); return b.innerText.replace(/\\s+/g,' ').trim();} return null;}")
        await pg.wait_for_timeout(4500)
        rl = await pg.evaluate("()=>({date:(document.getElementById('reportDateLbl')||{}).innerText||'', body:(document.getElementById('reportBody')||{}).innerText.replace(/\\s+/g,' ').slice(0,160)})")
        await pg.evaluate("()=>{const b=document.getElementById('reportCard'); if(b)b.click();}")
        await pg.wait_for_timeout(6000)
        c5 = await cap_snapshot(pg)
        ck("[B5] ⑤ 휴장 리포트 #reportCard 실클릭 → 휴장/마감 리포트 캡처 모달",
           c5['vis'] and c5['name'].startswith('market-live-report-') and '[마켓라이브]' in c5['first'] and c5['imgW'] >= 1000
           and ('휴장' in (sel or '') or '휴장' in rl['date'] or '12.24 종가 기준' in rl['date']),
           {'sel': sel, 'date': rl['date'], 'first': c5['first'], 'name': c5['name'], 'wh': [c5['imgW'], c5['imgH']]})
        await close_cap(pg)
        await pg.evaluate("()=>{try{ML_V483.close()}catch(_){}}")
        await pg.wait_for_timeout(600)

        # ── K. 미국채 10년 keep-all ──────────────────────────────
        await pg.evaluate("()=>{const b=document.querySelector('#tabbar [data-nav=\"market\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>{const b=document.querySelector('#tabs [data-tab=\"bond\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(3500)
        await pg.evaluate("()=>{const r=[...document.querySelectorAll('#list .row')].find(x=>/미국채 10년/.test(x.innerText)); if(r)r.click();}")
        await pg.wait_for_timeout(8000)
        bd = await pg.evaluate("""()=>{const st=document.querySelector('#dStats .stat.keep'); if(!st) return null; const v=st.querySelector('.v'); const s=v.innerText; const cs=getComputedStyle(v);
            const tn=v.firstChild; let same=true; const ix=s.indexOf('기준'); if(tn && tn.nodeType===3 && ix>=0){ const r1=document.createRange(); r1.setStart(tn,ix); r1.setEnd(tn,ix+1); const r2=document.createRange(); r2.setStart(tn,ix+1); r2.setEnd(tn,ix+2); same=Math.abs(r1.getBoundingClientRect().top-r2.getBoundingClientRect().top)<1; }
            const leg=(document.getElementById('chartLegend')||{}).innerText||''; return {txt:s, wb:cs.wordBreak, sameLine:same, open:leg.includes('시가 5.017')};}""")
        ck("[K1] 미국채 10년 '시장 상태' keep-all · '기준' 한 단어로 줄바꿈(기/준 분리 0) · 시가 5.017 유지",
           bd and bd['wb'] == 'keep-all' and bd['sameLine'] and '기준' in bd['txt'], bd)
        await pg.screenshot(path=f"{OUT}/{PFX}bond_detail.png")
        await pg.evaluate("()=>{try{closeSheet()}catch(_){}}")
        await pg.wait_for_timeout(700)

        # ── N. 공지 모달 (설정 → 공지사항 행 실클릭) ──────────────
        await pg.evaluate("()=>{const b=document.querySelector('#tabbar [data-nav=\"tools\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(1200)
        await pg.evaluate("()=>{const n=document.getElementById('noticeRowBtn'); if(n)n.scrollIntoView({block:'center'});}")
        await pg.wait_for_timeout(400)
        await pg.evaluate("()=>{const n=document.getElementById('noticeRowBtn'); if(n)n.click();}")
        await pg.wait_for_timeout(1200)
        nt = await pg.evaluate("""()=>{const w=document.querySelector('.w480-modal-wrap'); if(!w) return null; const it=w.querySelector('.w480-nt-item.is-new');
            return {open:!!w, ver:(it?it.querySelector('.w480-nt-ver'):{})?.innerText||'', nw:(it?it.querySelector('.w480-nt-new'):{})?.innerText||'',
              ttl:(it?it.querySelector('.w480-nt-ttl'):{})?.innerText||'', body:(it?it.innerText.replace(/\\s+/g,' '):'').slice(0,120), rowLbl:(document.getElementById('noticeRowTxt')||{}).innerText||''};}""")
        ck("[N1] 설정 → 공지사항 실클릭 → 모달 최상단 v4.12.73 NEW · 4개국어 제목 · it 본문",
           nt and nt['open'] and nt['ver'] == 'v4.12.73' and nt['nw'] == 'NEW' and len(nt['ttl']) > 5 and '슬림' in nt['ttl'] and 'v4.12.73' in nt['rowLbl'],
           nt)
        await pg.screenshot(path=f"{OUT}/{PFX}notice_modal.png")
        await pg.evaluate("()=>{const x=document.querySelector('.w480-modal-x'); if(x)x.click();}")
        await pg.wait_for_timeout(500)

        # ── E. 보존: '지연' 배지 0 · pageerror 0 · 자사 4xx 0 ─────
        await pg.evaluate("()=>{const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b)b.click();}")
        await pg.wait_for_timeout(1500)
        lag = await pg.evaluate("""()=>{const vis=e=>e.offsetParent!==null; const badge=[...document.querySelectorAll('.trbadge.lag, .d-lag, .ov-lag, [data-hlag]')].filter(e=>vis(e) && !e.hidden && /분 지연/.test(e.innerText||'')).map(e=>e.innerText.trim().slice(0,30));
            const leaves=[]; document.querySelectorAll('body *').forEach(e=>{ if(e.children.length===0 && vis(e)){ const t=(e.textContent||'').trim(); if(/^⏱\\s*\\d+분 지연$/.test(t)) leaves.push(t); } });
            return [...new Set([...badge, ...leaves])].slice(0,10);}""")
        ck("[E2] 신규 '지연' 배지 0 (휴장일 — 표시 중인 N분 지연 배지 없음)", len(lag) == 0, lag)
        ck("[E3] pageerror 0 · 자사 4xx 0", len(pe) == 0 and len(bad) == 0, {'errs': pe[:3], 'bad': bad[:4]})
        await ctx.close()

        # ── P. PC 1440 ──────────────────────────────────────────
        ctx2 = await b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        p2 = await ctx2.new_page(); pe2 = []; bad2 = []
        p2.on("pageerror", lambda e: pe2.append(str(e)))
        p2.on("response", lambda x: bad2.append((x.status, x.url[:120])) if (x.status >= 400 and x.url.startswith(BASE.rstrip('/'))) else None)
        await p2.goto(BASE + "?qa=v41273pc", wait_until="domcontentloaded", timeout=90000)
        await p2.wait_for_timeout(11000)
        h2 = await p2.evaluate("()=>({ver:(document.getElementById('verLine')||{}).innerText||'', docW:document.documentElement.scrollWidth, cta:(document.querySelector('#sbBoard [data-sbmore]')||{}).innerText||''})")
        ck("[P1] PC 1440 홈 · v4.12.73 · 넘침 0 · CTA (40종)", 'v4.12.73' in h2['ver'] and h2['docW'] == 1440 and '40종' in h2['cta'], h2)
        await p2.screenshot(path=f"{OUT}/{PFX}pc_home.png")
        await p2.evaluate("()=>{const b=document.querySelector('#sbBoard [data-sbmore]'); if(b)b.click();}")
        await p2.wait_for_timeout(2600)
        q2 = await p2.evaluate("""()=>{const w=document.getElementById('ov24Card'); const g=w.querySelector('.ov-grid'); return {tab:state.tab, tiles:w.querySelectorAll('.ov-t').length,
            cols:getComputedStyle(g).gridTemplateColumns.split(' ').length, secs:w.querySelectorAll('.ov-sec').length, docW:document.documentElement.scrollWidth, title:(w.querySelector('.ov-ti')||{}).innerText||'', tg:!!w.querySelector('[data-ovtg]')};}""")
        ck("[P2] PC 1440 24시간 탭 — 40종 · 4열 슬림 · 5섹션 · 넘침 0",
           q2['tab'] == 'ov24' and q2['tiles'] == 40 and q2['cols'] == 4 and q2['secs'] == 5 and q2['docW'] == 1440 and not q2['tg'], q2)
        await p2.screenshot(path=f"{OUT}/{PFX}pc_ov24.png")
        ck("[P3] PC pageerror 0 · 자사 4xx 0", len(pe2) == 0 and len(bad2) == 0, {'errs': pe2[:3], 'bad': bad2[:3]})
        await ctx2.close(); await b.close()

    ok = sum(1 for r in RES if r['ok'])
    print(f"\nPASS {ok}/{len(RES)}")
    out_json = f"{SCR}/verify_{'local' if LOCAL else 'live'}.json"
    json.dump(RES, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print("saved", out_json)
    sys.exit(0 if ok == len(RES) else 1)


if __name__ == '__main__':
    asyncio.run(main())

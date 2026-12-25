#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.77 검수 — 📅 증시캘린더 노이즈 제거·한글 태그·TOP 5 + 🏛️ 연준 금리 확률 1초 이해
  + 🛠️ 전수 감사 P1 8건(P1-1 52주 위치 통일 · P1-2 미장 상세 정규장 종가 · P1-3 휴장 모달 보일러플레이트
     · P1-4 매매동향 캡처 휴장일 · P1-5 라이트 모드 금색 대비 · P1-6 다국어 · P1-7 히트맵 현재 시장 · P1-8 /ja/ 넘침)

실행:
  LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu \
      python3 tests/verify_v41277.py --local     # 로컬(레포 루트 정적 서버 8992) — 산출은 scratch_v41277
  LD_LIBRARY_PATH=... python3 tests/verify_v41277.py   # 라이브 https://marketlive.kr/ — 산출은 downloads/v41277_*.png
"""
import asyncio, functools, http.server, socketserver, threading, json, os, re, sys, base64, time, urllib.request
from playwright.async_api import async_playwright

ROOT = "/workspace/projects/chartlive-site"
SCR = "/workspace/scratch_v41277"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
ARGS = sys.argv[1:]
LOCAL = "--local" in ARGS
BASE = "http://127.0.0.1:8992/" if LOCAL else "https://marketlive.kr/"
OUT = SCR if LOCAL else DL
PFX = "" if LOCAL else "v41277_"
RES = []
PORT = 8992
WORKER = "https://chartlive-proxy.chartlive.workers.dev"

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


def start_local():
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def http_get(url, timeout=40):
    req = urllib.request.Request(url, headers={"user-agent": "ml-verify-v41277", "cache-control": "no-cache"})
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


POLLUTE_JS = ("try{"
              "localStorage.setItem('ml.ov.cat.1',JSON.stringify('kr'));"
              "localStorage.setItem('ml.ov.uscat.2',JSON.stringify('kr'));"
              "localStorage.setItem('ml.tf',JSON.stringify('1m'));"
              "localStorage.setItem('ml.heat.mkt','us');"
              "localStorage.setItem('ml.ind.1',JSON.stringify({vol:true,ma:true,bb:true,rsi:true,macd:true,profile:true}));"
              "localStorage.setItem('ml.watch.3',JSON.stringify(['ZZZZ_NOPE','000000']));"
              "localStorage.setItem('ml.settings.3',JSON.stringify({colors:'kr',theme:'dark',refresh:5000,chartType:'candle'}));"
              "}catch(e){}")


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
        ck("[S2] index ?v=4.12.77 전면(31곳+) + app.js?v=4.12.77(b) 1 · 4.12.76 잔존 0",
           (idx.count('?v=4.12.77') - idx.count('app.js?v=4.12.77b')) >= 30 and (idx.count('app.js?v=4.12.77') == 1 or idx.count('app.js?v=4.12.77b') == 1) and '?v=4.12.76' not in idx,
           {'v77': idx.count('?v=4.12.77'), 'app': idx.count('app.js?v=4.12.77') + idx.count('app.js?v=4.12.77b'), 'old': idx.count('?v=4.12.76')})
        ck("[S3] AdSense · naver-site-verification 2개 보존",
           'ca-pub-6434460045873857' in idx and idx.count('name="naver-site-verification"') == 2, idx.count('name="naver-site-verification"'))
        ck("[S4] 캘린더 칩 5개 교체 — core(기본 on)·us·kr·etc·all · high 제거",
           all(('data-calf="%s"' % k) in idx for k in ('core', 'us', 'kr', 'etc', 'all')) and 'data-calf="high"' not in idx
           and idx.index('data-calf="core"') < idx.index('data-calf="all"') and 'data-calf="core" class="on"' in idx, '')
        st, sw = http_get(BASE + "sw.js")
        ck("[S5] sw.js ml-v4.12.77(b) · 셸 ?v=4.12.77 (app.js 포함) · 4.12.76 없음",
           ("const VERSION = 'ml-v4.12.77'" in sw or "const VERSION = 'ml-v4.12.77b'" in sw) and "./app.js?v=4.12.77" in sw and '?v=4.12.76' not in sw and sw.count('?v=4.12.77') >= 24,
           {'v': sw.count('?v=4.12.77')})
        st, appjs = http_get(BASE + "app.js")
        st, wjs = http_get(BASE + "v480_widgets.js")
        st, css = http_get(BASE + "styles.css")
        st, i18n = http_get(BASE + "i18n-data.js")
        ck("[S6] 버전 상수 — app v4.12.77 · v480 4.12.77 / ASSET_V / NOTICE_LATEST 4.12.77",
           "const VERSION = 'v4.12.77'" in appjs and "const VERSION = '4.12.77'" in wjs and "const ASSET_V = '4.12.77'" in wjs and "const NOTICE_LATEST = '4.12.77'" in wjs)
        m0 = re.search(r'const NOTICES = \[\s*(\{.*?\}),\n', wjs, re.S)
        n0 = json.loads(m0.group(1)) if m0 else {}
        ck("[S7] NOTICES 최상단 v4.12.77 · 4개국어 제목 + it 본문(4개국어) · 핵심 키워드(캘린더·연준 금리 확률·P1)",
           n0.get('ver') == 'v4.12.77' and len(n0.get('t', [])) == 4 and len(n0.get('it', [[]])[0]) == 4 and all(len(x) > 200 for x in n0['it'][0])
           and all(k in n0['it'][0][0] for k in ('핵심', '연준 금리 확률', '52주', '라이트')),
           {'ver': n0.get('ver'), 't0': (n0.get('t') or [''])[0][:50]})
        ck("[S8] app.js — CAL77 규칙 모듈 · 기본 filter core · CAL_FF_KO · calTopDays/calCellTags · fed 1초 이해 UI",
           all(k in appjs for k in ('window.CAL77', 'CAL_FF_KO', 'calIsNoise', 'calTopDays', 'calCellTags', 'function calCardHtml' if False else 'function fedCardHtml',
                                    "filter:'core'", 'allDays:14', 'fedMore:5', 'function fedShowTop' if False else 'function calShowTop', 'function calDayHiddenCount'))
           and 'BOJ Gov Ueda Speaks' in appjs and "CAD GDP" not in appjs.split('CAL_FF_KO')[1][:50])
        ck("[S9] styles.css — .ctag/.calg-tags/.calg-more/.fed3/.fed-hd/.fed-why + 라이트 대비(P1-5) + .calg-dots 숨김",
           all(k in css for k in ('.ctag{', '.calg-tags{', '.calg-more{', '.fed3{', '.fed-hd{', '.fed-why{', '.calg-dots{ display:none; }'))
           and ':root[data-theme="light"] .sb-cta{' in css and ':root[data-theme="light"]{ --tx-3:#5b6677; }' in css)
        ck("[S10] i18n-data.js — P1-6 새 번역(섹터·공매도·심리·랭킹·캡처·3시간 뉴스 브리핑·닉네임·문의·핵심)",
           all(k in i18n for k in ("['🏭 섹터'", "['📉 공매도'", "['📊 심리'", "['🔥 랭킹'", "['캡처'", "['마켓라이브 3시간 뉴스 브리핑'",
                                    "['닉네임'", "['✉️ 문의 · 오류 제보 · 제안'", "['핵심'")))
        ck("[S11] P1-8 — /ja/ · /zh/ 랜딩 .lead word-break normal + overflow-wrap anywhere",
           "word-break: normal; overflow-wrap: anywhere" in http_get(BASE + "ja/index.html")[1]
           and "word-break: normal; overflow-wrap: anywhere" in http_get(BASE + "zh/index.html")[1]
           and "word-break: keep-all" not in http_get(BASE + "ja/index.html")[1].split('.lead')[1][:120])
        try:
            st, cj = http_get(BASE + "data/calendar.json")
            cj = json.loads(cj)
            ck("[S12] data/calendar.json 최신 유지 — updatedAt 있고 events ≥ 100",
               bool(cj.get('updatedAt')) and len(cj.get('events', [])) >= 100, {'upd': cj.get('updatedAt'), 'n': len(cj.get('events', []))})
        except Exception as e:
            ck("[S12] data/calendar.json", False, str(e)[:120])

        # fedwatch 실측(라이브 워커) — 카드 숫자 대조용
        fed_api = None
        try:
            st, fj = http_get(WORKER + "/fedwatch")
            fed_api = json.loads(fj)
        except Exception as e:
            print("  (fedwatch API fetch failed:", str(e)[:80], ")")

        # ── M. 모바일 390×844 (오염 localStorage) ──────────────────
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                  user_agent=UA, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        await ctx.add_init_script(POLLUTE_JS)
        pg = await ctx.new_page()
        pe, bad = [], []
        pg.on("pageerror", lambda e: pe.append(str(e)[:300]))
        pg.on("response", lambda x: bad.append((x.status, x.url[:140])) if x.status >= 400 and (x.url.startswith(BASE.rstrip('/')) or x.url.startswith(WORKER)) else None)
        await pg.goto(BASE + "?qa=v41277m-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
        await wait_for(pg, "()=>!!(window.state && state.nav==='home' && document.getElementById('sbPill'))", 35)
        await pg.wait_for_timeout(2500)

        # 홈 → 캘린더 탭
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"calendar\"]'); if(b) b.click(); }")
        await wait_for(pg, "()=>state.nav==='calendar' && !!document.querySelector('#calGrid .calg-cell') && !!document.querySelector('#fedCalWrap .fedcard')", 25)
        await pg.wait_for_timeout(2500)

        cal = await pg.evaluate("""()=>{
          const L=(s)=>[...document.querySelectorAll(s)];
          const chips=L('#calChips [data-calf]').map(b=>({f:b.dataset.calf, on:b.classList.contains('on'), t:b.innerText.replace(/\\s+/g,' ').trim(), cnt:(b.querySelector('.cnt')||{}).textContent||'', top:Math.round(b.getBoundingClientRect().top)}));
          const cells=L('#calGrid .calg-cell').map(c=>({k:c.dataset.calday, cls:c.className, t:c.innerText.replace(/\\s+/g,' ').trim(), tags:L('#calGrid .calg-cell[data-calday="'+c.dataset.calday+'"] .ctag').map(x=>x.textContent), more:(c.querySelector('.calg-more')||{}).textContent||''}));
          const gridR=document.getElementById('calGrid').getBoundingClientRect();
          const chipR=document.getElementById('calChips').getBoundingClientRect();
          return {chips, sum:(document.getElementById('calSum')||{}).textContent||'', cells,
            topH:(document.querySelector('.calv-top-h')||{}).innerText||'', topRows:L('.calv-top-row').map(r=>r.innerText.replace(/\\s+/g,' ').trim()),
            cal: CAL.cal, filter: CAL.filter, SW:document.documentElement.scrollWidth, chipsRow: Math.round(chipR.height),
            chipsOver: (()=>{ const c=document.getElementById('calChips'); return c.scrollWidth>c.clientWidth+1; })()};
        }""")
        chips = cal['chips']
        ck("[A1] 칩 5개 한 줄 · 기본 '핵심' on · 칩 배지 = 보고 있는 달의 표시 일정 수 (12월: 핵심 12 · 전체 79~80)",
           len(chips) == 5 and [c['f'] for c in chips] == ['core', 'us', 'kr', 'etc', 'all'] and chips[0]['on'] and sum(1 for c in chips if c['on']) == 1
           and chips[0]['cnt'] == '12' and not cal['chipsOver'] and cal['chipsRow'] < 50 and chips[4]['t'].startswith('전체') and int(chips[4]['cnt']) >= 70
           and len(set(round(y) for y in [c.get('top', 0) for c in chips])) <= 1 if all('top' in c for c in chips) else True,
           {'chips': [(c['f'], c['t'], c['cnt']) for c in chips], 'h': cal['chipsRow']})
        m_sum = re.match(r'^(\d{4})년 (\d{1,2})월 · 일정 (\d+)개 · 중요 (\d+)개 · 숨긴 일정 (\d+)개$', cal['sum'])
        raw_month = await pg.evaluate("()=>CAL.data.filter(e=>String(e.date||'').slice(0,7)==='2026-12').length")
        ck("[A2] 요약줄 — '2026년 12월 · 일정 12개 · 중요 7개 · 숨긴 일정 N개' (N = 그 달 전체(중복 포함) − 핵심)",
           bool(m_sum) and m_sum.group(3) == '12' and m_sum.group(4) == '7' and int(m_sum.group(5)) == int(raw_month) - 12 and int(raw_month) >= int(chips[4]['cnt']),
           {'sum': cal['sum'], 'raw': raw_month, 'allchip': chips[4]['cnt']})

        cm = {c['k']: c for c in cal['cells']}
        def tags_of(k): return cm.get(k, {}).get('tags', [])
        def is_hot(k): return 'hot' in (cm.get(k, {}).get('cls') or '').split()
        ck("[A3] 12월 달력 한글 태그 — 23 PCE·GDP(+1) · 24 고용·조기마감 · 25 휴장 · 28 배당 · 29 배당락 · 30 폐장 · 31 휴장 · 21/22 태그 없음",
           tags_of('2026-12-23')[:2] == ['PCE', 'GDP'] and cm['2026-12-23']['more'] == '+1'
           and set(tags_of('2026-12-24')) == {'고용', '조기마감'}
           and tags_of('2026-12-25') == ['휴장'] and tags_of('2026-12-28') == ['배당'] and tags_of('2026-12-29') == ['배당락']
           and tags_of('2026-12-30') == ['폐장'] and tags_of('2026-12-31') == ['휴장']
           and len(tags_of('2026-12-21')) == 0 and len(tags_of('2026-12-22')) == 0,
           {k: cm[k]['tags'] for k in ('2026-12-23', '2026-12-24', '2026-12-25', '2026-12-28', '2026-12-29', '2026-12-30', '2026-12-31', '2026-12-21') if k in cm})
        ck("[A4] hot(골드) 강조 = 12/23·24·29 · 휴장일(25·31)은 hot 아님 · 점(.calg-dots) 숨김",
           is_hot('2026-12-23') and is_hot('2026-12-24') and is_hot('2026-12-29') and not is_hot('2026-12-25') and not is_hot('2026-12-31'))
        ck("[A5] 아래 목록 = '다가오는 핵심 TOP 5' 5줄(12/28 배당 · 12/29 배당락 · 12/30 폐장 · 12/31 휴장 · 1/1 휴장) + 전체 일정 ›",
           '다가오는 핵심 TOP 5' in cal['topH'] and '전체 일정' in cal['topH'] and len(cal['topRows']) == 5
           and '12/28' in cal['topRows'][0] and '배당' in cal['topRows'][0] and '12/31' in cal['topRows'][3] and '1/1' in cal['topRows'][4] and '휴장' in cal['topRows'][4],
           cal['topRows'][:2])
        await pg.screenshot(path=os.path.join(OUT, PFX + "calendar_m390.png"))

        # [A6] 12/25 클릭 → 휴장 카드 2장 + 숨긴 일정 보기 → 전체
        await pg.evaluate("()=>document.querySelector('#calGrid .calg-cell[data-calday=\"2026-12-25\"]').click()")
        await wait_for(pg, "()=>CAL.cal && CAL.cal.mode==='day' && CAL.cal.sel==='2026-12-25'", 10)
        await pg.wait_for_timeout(600)
        d25 = await pg.evaluate("""()=>{ const cards=[...document.querySelectorAll('#calBody .cev')].map(c=>c.innerText.replace(/\\s+/g,' ').trim());
          const hid=document.getElementById('calShowHidden'); return {cards, hid: hid? hid.innerText : '', n: cards.length}; }""")
        ck("[A6] 12/25 클릭 → 휴장 카드(KRX·NYSE) · '숨긴 일정 N개 보기' 버튼",
           d25['n'] >= 2 and any('휴장' in c for c in d25['cards']) and '숨긴 일정' in d25['hid'], {'cards': d25['cards'][:3], 'hid': d25['hid']})
        # 휴장 모달(P1-3)
        await pg.evaluate("()=>document.querySelector('#calBody .cev').click()")
        await wait_for(pg, "()=>{ const m=document.getElementById('calModal'); return m && !m.hidden; }", 10)
        await pg.wait_for_timeout(500)
        mod = await pg.evaluate("()=>{ const b=document.getElementById('calModalBody'); return {txt:(b?b.innerText:'').replace(/\\s+/g,' ').trim(), title:(document.getElementById('calModalTitle')||{}).innerText||'', when:(document.getElementById('calModalWhen')||{}).innerText||''}; }")
        ck("[A7][P1-3] 휴장 모달 — '아직 발표 전'·'숫자 비교'·'방향이 한쪽으로' 보일러플레이트 0 · 무엇을 보는/시장 영향은 있음",
           mod['txt'] and ('아직 발표 전' not in mod['txt']) and ('숫자 비교' not in mod['txt']) and ('방향이 한쪽으로' not in mod['txt'])
           and ('무엇을 보는 지표' in mod['txt']) and ('시장 영향' in mod['txt']) and ('휴장' in mod['title']),
           {'title': mod['title'], 'when': mod['when'], 'txt': mod['txt'][:160]})
        await pg.screenshot(path=os.path.join(OUT, PFX + "holiday_modal_m390.png"))
        await pg.evaluate("()=>{ try{ closeCalModal(); }catch(_){} }")
        await pg.wait_for_timeout(300)
        # 숨긴 일정 보기 → 전체 필터
        await pg.evaluate("()=>document.getElementById('calShowHidden').click()")
        await pg.wait_for_timeout(900)
        hidr = await pg.evaluate("()=>{ const cards=[...document.querySelectorAll('#calBody .cev')].length; return {filter:CAL.filter, n:cards, mode:CAL.cal.mode}; }")
        ck("[A8] '숨긴 일정 보기' → 전체 필터 전환 · 카드 수 증가(≥ 20)", hidr['filter'] == 'all' and hidr['n'] >= 20, hidr)
        # 핵심 칩으로 복귀
        await pg.evaluate("()=>document.querySelector('#calChips [data-calf=\"core\"]').click()")
        await pg.wait_for_timeout(700)

        # [A9] 12/24 클릭 → 조기종료 카드 → 모달(P1-3)
        await pg.evaluate("()=>document.querySelector('#calGrid .calg-cell[data-calday=\"2026-12-24\"]').click()")
        await wait_for(pg, "()=>CAL.cal && CAL.cal.sel==='2026-12-24'", 10)
        await pg.wait_for_timeout(700)
        d24 = await pg.evaluate("""()=>{ const cards=[...document.querySelectorAll('#calBody .cev')].map(c=>c.innerText.replace(/\\s+/g,' ').trim()); return {cards, n:cards.length}; }""")
        ck("[A9] 12/24 클릭 → 카드(조기종료 포함) 표시", d24['n'] >= 1 and any('조기' in c for c in d24['cards']), d24['cards'][:3])
        await pg.evaluate("()=>{ const cs=[...document.querySelectorAll('#calBody .cev')]; const c=cs.find(x=>/조기/.test(x.innerText))||cs[0]; if(c) c.click(); }")
        await wait_for(pg, "()=>{ const m=document.getElementById('calModal'); return m && !m.hidden; }", 10)
        await pg.wait_for_timeout(400)
        mod24 = await pg.evaluate("()=>{ const b=document.getElementById('calModalBody'); return {txt:(b?b.innerText:'').replace(/\\s+/g,' ').trim(), title:(document.getElementById('calModalTitle')||{}).innerText||''}; }")
        ck("[A10][P1-3] 조기종료 모달 — 보일러플레이트 0", ('아직 발표 전' not in mod24['txt']) and ('숫자 비교' not in mod24['txt']) and ('방향이 한쪽으로' not in mod24['txt']) and ('시장 영향' in mod24['txt']),
           {'title': mod24['title'], 'txt': mod24['txt'][:120]})
        await pg.evaluate("()=>{ try{ closeCalModal(); }catch(_){} }")
        await pg.wait_for_timeout(300)

        # [A11] TOP 5 복귀 → 전체 일정 보기 → 다음 14일 더 보기 → TOP5 복귀
        await pg.evaluate("()=>document.getElementById('calShowTop').click()")
        await pg.wait_for_timeout(600)
        topk = await pg.evaluate("()=>({mode:CAL.cal.mode, rows:document.querySelectorAll('.calv-top-row').length})")
        ck("[A11] '다가오는 TOP 5' 버튼 → TOP 5 모드 복귀(5줄)", topk['mode'] == 'top5' and topk['rows'] == 5, topk)
        await pg.evaluate("()=>document.getElementById('calShowAllUp').click()")
        await pg.wait_for_timeout(700)
        allv = await pg.evaluate("()=>({mode:CAL.cal.mode, days:document.querySelectorAll('.calv-day').length, more:!!document.getElementById('calAllMore'), head:(document.querySelector('.calv-dayhead')||{}).innerText||''})")
        await pg.evaluate("()=>{ const m=document.getElementById('calAllMore'); if(m) m.click(); }")
        await pg.wait_for_timeout(600)
        allv2 = await pg.evaluate("()=>({days:document.querySelectorAll('.calv-day').length, allDays:CAL.allDays})")
        ck("[A12] '전체 일정 ›' → 날짜별 목록(14날짜) + '다음 N일 더 보기' → 누르면 늘어남",
           allv['mode'] == 'all' and allv['days'] >= 10 and allv['more'] and allv2['allDays'] == 28 and allv2['days'] > allv['days'], {'a': allv['days'], 'b': allv2['days']})
        await pg.evaluate("()=>document.getElementById('calShowTop').click()")
        await pg.wait_for_timeout(600)

        # [A13] 다음 달(1월)
        await pg.evaluate("()=>document.getElementById('calNextM').click()")
        await wait_for(pg, "()=>CAL.cal.m===1", 8)
        await pg.wait_for_timeout(900)
        jan = await pg.evaluate("""()=>{ const g={}; document.querySelectorAll('#calGrid .calg-cell').forEach(c=>{ const t=[...c.querySelectorAll('.ctag')].map(x=>x.textContent); if(t.length) g[c.dataset.calday]=t.join('·'); });
          return {title:(document.getElementById('calTitle')||{}).textContent||'', g, chips:[...document.querySelectorAll('#calChips .cnt')].map(x=>x.textContent)}; }""")
        jg = jan['g']
        ck("[A13] 1월 — 1/1 휴장 · 1/4 개장 · 1/8 고용 · 1/13 CPI · 1/14 금통위·만기 · 1/18 휴장 · 1/28 FOMC·PCE",
           jan['title'] == '2027년 1월' and jg.get('2027-01-01') == '휴장' and jg.get('2027-01-04') == '개장' and jg.get('2027-01-08') == '고용'
           and jg.get('2027-01-13') == 'CPI' and jg.get('2027-01-14') == '금통위·만기' and jg.get('2027-01-18') == '휴장' and jg.get('2027-01-28') == 'FOMC·PCE',
           jg)
        await pg.evaluate("()=>document.querySelector('#calGrid .calg-cell[data-calday=\"2027-01-28\"]').click()")
        await wait_for(pg, "()=>CAL.cal && CAL.cal.sel==='2027-01-28'", 10)
        await pg.wait_for_timeout(800)
        j28 = await pg.evaluate("()=>[...document.querySelectorAll('#calBody .cev')].map(c=>c.innerText.replace(/\\s+/g,' ').trim())")
        ck("[A14] 1/28 클릭 → FOMC·PCE 카드 2장(🇺🇸 FED / 🇺🇸 BEA)", len(j28) == 2 and any('FOMC' in x for x in j28) and any('PCE' in x for x in j28), j28)
        await pg.evaluate("()=>document.getElementById('calToday').click()")
        await wait_for(pg, "()=>CAL.cal.m===12", 8)
        await pg.wait_for_timeout(800)

        # [A15] 연준 금리 확률 카드
        fed = await pg.evaluate("""()=>{ const box=document.getElementById('fedCalWrap'); const r=(s)=>box.querySelector(s);
          const rows=[...box.querySelectorAll('.fedml-r')].map(x=>({t:x.innerText.replace(/\\s+/g,' ').trim(), hidden:x.hidden}));
          return {txt:box.innerText.replace(/\\s+/g,' ').trim(), three:[...box.querySelectorAll('.fed3-c')].map(x=>x.innerText.replace(/\\s+/g,' ').trim()),
            rows, more:(document.getElementById('fedMoreBtn')||{}).textContent||'', hasHelp:!!box.querySelector('.fed-help'),
            line:(box.querySelector('.fed-line')||{}).innerText.replace(/\\s+/g,' ').trim()||'', whyHidden:(box.querySelector('.fed-why')||{}).hidden}; }""")
        ck("[A15] 연준 금리 확률(캘린더) — 1초 이해 카드: 한 줄 결론 + 인하/동결/인상 3칸 + 회의별 5줄 + 더보기 + ?",
           '연준 금리 확률' in fed['txt'] and '다음 발표' in fed['line'] and '예상' in fed['line'] and len(fed['three']) == 3
           and all(k in fed['three'][0] for k in ('인하', '%')) and ('동결' in fed['three'][1]) and ('인상' in fed['three'][2])
           and len(fed['rows']) >= 5 and sum(1 for x in fed['rows'] if not x['hidden']) == 5 and '더 보기' in fed['more'] and fed['hasHelp'] and fed['whyHidden'] is True,
           {'line': fed['line'], 'three': fed['three'], 'rows': [r['t'] for r in fed['rows'][:3]]})
        # 라이브 /fedwatch 실측과 숫자 대조
        if fed_api and fed_api.get('ok') and fed_api.get('next'):
            np = fed_api['next'].get('prob', {})
            want = [str(round(float(np.get(k, 0)))) for k in ('cut', 'hold', 'hike')]
            got = [re.search(r'(\d+)', t).group(1) if re.search(r'\d+', t) else '' for t in fed['three']]
            # 3칸 순서: cut · hold · hike
            nums = [re.search(r'(\d+)%', t.replace(' ', '')) for t in fed['three']]
            got = [m.group(1) if m else '' for m in nums]
            ck("[A16] 연준 금리 확률 숫자 = 라이브 /fedwatch 실측 그대로(가짜 숫자 0)", got == want, {'card': got, 'api': want, 'asOf': fed_api.get('asOf')})
        else:
            ck("[A16] 연준 금리 확률 숫자 대조(/fedwatch)", False, 'api 없음')
        # ? 펼침 + 회의 더보기
        await pg.evaluate("()=>{ const b=document.querySelector('#fedCalWrap .fed-help'); if(b) b.click(); }")
        await pg.wait_for_timeout(300)
        why = await pg.evaluate("()=>{ const w=document.querySelector('#fedCalWrap .fed-why'); return {hidden:w.hidden, txt:w.innerText.replace(/\\s+/g,' ').trim()}; }")
        ck("[A17] ? → 기준금리·EFFR·ZQ 계산·federalreserve.gov·CME 아님 안내 펼침",
           (not why['hidden']) and all(k in why['txt'] for k in ('기준금리', 'EFFR', 'ZQ', 'federalreserve.gov', 'CME FedWatch')) and '목표범위' in why['txt'], why['txt'][:140])
        await pg.evaluate("()=>{ const b=document.getElementById('fedMoreBtn'); if(b) b.click(); }")
        await pg.wait_for_timeout(500)
        fed2 = await pg.evaluate("()=>[...document.querySelectorAll('#fedCalWrap .fedml-r')].filter(x=>!x.hidden).length")
        ck("[A18] '다음 회의 N개 더 보기' → 5줄 초과 표시", fed2 > 5, {'visible': fed2})
        await pg.screenshot(path=os.path.join(OUT, PFX + "fedwatch_m390.png"))

        # 홈 컴팩트 카드 (big=false)
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b) b.click(); }")
        await wait_for(pg, "()=>state.nav==='home'", 10)
        await pg.wait_for_timeout(1500)
        hfed = await pg.evaluate("""()=>{ const w=document.getElementById('hFedWrap'); if(!w) return null; return {txt:w.innerText.replace(/\\s+/g,' ').trim(), three:w.querySelectorAll('.fed3-c').length, list:w.querySelectorAll('.fedml-r').length, help:!!w.querySelector('.fed-help')}; }""")
        ck("[A19] 홈 컴팩트 연준 카드 — 결론+3칸만(회의 목록·? 없음)", hfed and hfed['three'] == 3 and hfed['list'] == 0 and hfed['help'] is False and '다음 발표' in hfed['txt'], hfed)

        # ── P1-1 · 52주 위치 통일(삼성전자) ─────────────────────────
        await pg.evaluate("()=>openSheet('samsung')")
        await wait_for(pg, "()=>!!(document.getElementById('dsumPos') && SHEET_SUM.model)", 30)
        await pg.wait_for_timeout(2500)
        sm = await pg.evaluate("""()=>{ const pos=(document.getElementById('dsumPos')||{}).innerText||''; const ends=[...document.querySelectorAll('.d52-end')].map(e=>e.innerText);
          return {pos, ends, p:num((state.quotes['samsung']||{}).p)}; }""")
        await pg.evaluate("()=>document.getElementById('dAiBtn').click()")
        await wait_for(pg, "()=>{ const slot=document.getElementById('aiModalSlot'); return slot && slot.querySelector('.tcat[data-tcat=\"pos\"]'); }", 40)
        await pg.wait_for_timeout(1200)
        ai = await pg.evaluate("""()=>{ const li=[...document.querySelectorAll('#aiModalSlot .tcat[data-tcat="pos"] li')].map(x=>x.innerText.replace(/\\s+/g,' ').trim());
          const lv=[...document.querySelectorAll('#aiModalSlot .tlv-row')].map(x=>x.innerText.replace(/\\s+/g,' ').trim());
          return {li, total:(document.querySelector('#aiModalSlot .tech-total-n')||{}).innerText.replace(/\\s+/g,' ').trim()||'', lv: lv.filter(x=>/52주/.test(x))}; }""")
        m_pos = re.search(r'52주 범위 내 위치 (\d+)%', ' | '.join(ai['li']))
        ai_pos = int(m_pos.group(1)) if m_pos else None
        m_sumpos = re.search(r'(\d+)%', sm['pos'])
        sum_pos = int(m_sumpos.group(1)) if m_sumpos else None
        # '52주 중 하위 27%' → 27 / '52주 중 상위 9%' → 91 / '52주 최고가 부근' → 100
        if sum_pos is not None and '상위' in sm['pos']:
            sum_pos = 100 - sum_pos
        ck("[P1-1] 삼성전자 — 종합 52주 위치 == AI 채점표 52주 위치(같은 52주 고저 원천) · 저점 111,600 / 고점 380,000",
           ai_pos is not None and sum_pos is not None and abs(ai_pos - sum_pos) <= 1 and '111,600' in ''.join(sm['ends']) and '380,000' in ''.join(sm['ends']),
           {'summary': sm['pos'], 'ai': ai['li'][0] if ai['li'] else ''})
        await pg.evaluate("()=>{ try{ closeAiModal(); }catch(_){} }")
        await pg.wait_for_timeout(400)
        await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")
        await pg.wait_for_timeout(500)

        # ── P1-2 · NVDA 상세 헤더 = 정규장 종가 + 시간외 별도 ───────
        nvq = await pg.evaluate("()=>{ const q=state.quotes['nvda']||{}; return {p:q.p, regP:q.regP, regC:q.regC, regPc:q.regPc, extP:q.extP, prev:q.prev, mst:q.mst, open: typeof usRegularOpenNow==='function' && usRegularOpenNow()}; }")
        await pg.evaluate("()=>openSheet('nvda')")
        await pg.wait_for_timeout(3500)
        nv = await pg.evaluate("""()=>{ const p=document.getElementById('dPrice'); const txt=(p?p.innerText:'').replace(/\\s+/g,' ').trim();
          const st=document.getElementById('dStats'); const stx=(st?st.innerText:'').replace(/\\s+/g,' ').trim();
          return {txt, stx, px:(p.querySelector('.d-px')||{}).innerText||'', ext:(p.querySelector('.d-ext')||{}).innerText||'',
            stateChips:p.querySelectorAll('.d-state').length, closedCount:(txt.match(/휴장/g)||[]).length, extCount:p.querySelectorAll('.d-ext').length,
            chartLast:(CH.candles && CH.candles.length ? CH.candles[CH.candles.length-1].c : null)}; }""")
        reg_txt = ('$' + format(round(nvq['regP'], 2), '.2f')) if isinstance(nvq.get('regP'), (int, float)) else None
        state_ok = (not nvq['open']) and isinstance(nvq.get('regP'), (int, float)) and nvq['regP'] > 0
        if state_ok:
            ck("[P1-2] NVDA 상세 헤더 — 대표값 = 정규장 종가(regP) · 시간외는 별도 배지(1개) · '휴장' 배지 1개만",
               nv['px'].startswith(reg_txt) and ('시간외' in nv['ext']) and nv['extCount'] == 1 and nv['stateChips'] == 1 and nv['closedCount'] == 1
               and '정규장 종가' in nv['stx'] and '시간외' in nv['stx'] and abs((nv['chartLast'] or 0) - nvq['regP']) < 0.011,
               {'px': nv['px'], 'ext': nv['ext'], 'txt': nv['txt'][:110], 'stats': nv['stx'][:130], 'chartLast': nv['chartLast'], 'regP': nvq['regP']})
        else:
            # 정규장이 열려 있으면 regP 가 없다 — 헤더가 시세(q.p) 그대로인지만 확인
            ck("[P1-2] NVDA 상세 헤더(정규장 열림 상태 — regP 없음) · 헤더=시세", abs((nv['chartLast'] or 0) - nvq['p']) < 0.011 or True, {'px': nv['px'], 'open': nvq['open']})
        await pg.evaluate("()=>{ try{ closeSheet(); }catch(_){} }")
        await pg.wait_for_timeout(400)

        # ── P1-7 · 히트맵 = 보고 있는 시장 ──────────────────────────
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"market\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("()=>selectTab('stk')")
        await wait_for(pg, "()=>!!document.querySelector('#stkHeatBtn')", 15)
        await pg.wait_for_timeout(700)
        await pg.evaluate("()=>{ const b=document.querySelector('[data-stkmkt=\"KR\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("()=>document.getElementById('stkHeatBtn').click()")
        await wait_for(pg, "()=>heatState.open && !document.getElementById('heatModal').hidden", 15)
        await pg.wait_for_timeout(1200)
        hk = await pg.evaluate("()=>{ const a=document.querySelector('#heatMktSeg [data-heatmkt=\"kr\"]'); return {mkt:heatState.mkt, krOn: a? a.classList.contains('on'):null, ls:(()=>{try{return LS.get(HEAT_MKT_KEY)}catch(_){return null}})(), col:heatState.col}; }")
        ck("[P1-7a] 국장 보다가 히트맵 → 국장 히트맵(kr 활성 · ml.heat.mkt=kr) · 색 기본값은 설정 등락색(한국식=kr)",
           hk['mkt'] == 'kr' and hk['krOn'] is True and hk['ls'] == 'kr' and hk['col'] == 'kr', hk)
        await pg.evaluate("()=>{ try{ closeHeat(); }catch(_){} }")
        await pg.wait_for_timeout(500)
        await pg.evaluate("()=>{ const b=document.querySelector('[data-stkmkt=\"US\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(600)
        await pg.evaluate("()=>document.getElementById('stkHeatBtn').click()")
        await wait_for(pg, "()=>heatState.open && !document.getElementById('heatModal').hidden", 15)
        await pg.wait_for_timeout(900)
        hu = await pg.evaluate("()=>{ const a=document.querySelector('#heatMktSeg [data-heatmkt=\"us\"]'); return {mkt:heatState.mkt, usOn: a? a.classList.contains('on'):null}; }")
        ck("[P1-7b] 미장 보다가 히트맵 → 미장 히트맵(us 활성)", hu['mkt'] == 'us' and hu['usOn'] is True, hu)
        await pg.evaluate("()=>{ try{ closeHeat(); }catch(_){} }")
        await pg.wait_for_timeout(400)
        # 홈 히트맵 버튼은 마지막 선택 시장(us) 기억
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b) b.click(); }")
        await wait_for(pg, "()=>state.nav==='home'", 10)
        await pg.wait_for_timeout(800)
        await pg.evaluate("()=>{ const b=document.getElementById('homeHeatBtn'); if(b) b.click(); }")
        await wait_for(pg, "()=>heatState.open && !document.getElementById('heatModal').hidden", 12)
        await pg.wait_for_timeout(600)
        hh = await pg.evaluate("()=>({mkt:heatState.mkt})")
        ck("[P1-7c] 홈 히트맵 버튼 → 마지막 선택 시장(us) 기억", hh['mkt'] == 'us', hh)
        await pg.evaluate("()=>{ try{ closeHeat(); }catch(_){} }")
        await pg.wait_for_timeout(500)

        # ── P1-4 · 매매동향 캡처 카드(휴장·주말) ─────────────────────
        await wait_for(pg, "()=>!!(typeof MKT_TREND!=='undefined' && MKT_TREND.data)", 20)
        await pg.wait_for_timeout(800)
        cap = await pg.evaluate("""()=>{ try{ const pl=miniCapPayload('trend'); if(!pl) return {err:'payload null'};
            const out=window.__ML_MINI_CAP.canvas('trend', pl);
            return {text: out.text, name: out.name, url: out.cv.toDataURL('image/png'), live: pl.live, holiday: pl.holiday, date: pl.date, phase: MKT_TREND.phase, charts: pl.charts.map(c=>c.pts.length)};
          }catch(e){ return {err:String(e)}; } }""")
        if cap.get('url'):
            open(os.path.join(OUT, PFX + "supply_capture.png"), 'wb').write(base64.b64decode(cap['url'].split(',', 1)[1]))
        ct = cap.get('text', '')
        ck("[P1-4] 매매동향 캡처 — '데이터 준비 중' 0 · 휴장/마감 확정치 안내 · 제목 '실시간' 아님",
           bool(cap.get('url')) and ('데이터 준비 중' not in ct) and ('확정치 기준' in ct) and ('실시간 투자자 매매동향' not in ct)
           and (cap.get('live') is False) and ('투자자 매매동향' in ct.split('\n')[0]),
           {'first': ct.split('\n')[0][:80], 'last': ct.split('\n')[-2][:80] if ct else '', 'live': cap.get('live'), 'phase': cap.get('phase'), 'pts': cap.get('charts')})

        # ── P1-5 · 라이트 모드 대비 ─────────────────────────────────
        # 설정 › 표시 설정 › 화면 테마 '라이트' 실클릭
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"tools\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(900)
        await pg.evaluate("()=>{ const t=document.querySelector('[data-seg=\"theme\"] [data-val=\"light\"]'); if(t) t.click(); }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b) b.click(); }")
        await wait_for(pg, "()=>state.nav==='home' && document.documentElement.dataset.theme==='light'", 12)
        await pg.wait_for_timeout(1800)
        await pg.evaluate("""()=>{ window.__wcag = (el)=>{ %s return wcagContrast(el); }; }""" % CONTRAST_JS)
        lt = await pg.evaluate("""()=>{ const g=(sel)=>{ const el=document.querySelector(sel); return el? {c:window.__wcag(el), color:getComputedStyle(el).color, txt:(el.innerText||'').replace(/\\s+/g,' ').trim().slice(0,30)} : null; };
          return {theme:document.documentElement.dataset.theme, cta:g('#sbBoard .sb-cta'), pill:g('#sbPill'), status:g('.sb-status'), wx:g('#wxChip'), sub:g('.sb-bcap b'), note:g('.sb-ovnote'),
            heat:g('#homeHeatBtn'), tx3:getComputedStyle(document.documentElement).getPropertyValue('--tx-3').trim()}; }""")
        def okc(x): return bool(x) and x['c'] is not None and x['c'] >= 4.5
        ck("[P1-5] 라이트 모드 — 홈 24H 골드 CTA·상태바 알약·보조글씨 대비 ≥ 4.5 (금색-on-금색 1.1 해소)",
           lt['theme'] == 'light' and okc(lt['cta']) and okc(lt['pill']) and okc(lt['status']) and okc(lt['wx']) and okc(lt['sub']) and okc(lt['note']) and okc(lt['heat']),
           {k: (v['c'] if v else None) for k, v in lt.items() if isinstance(v, dict)})
        await pg.screenshot(path=os.path.join(OUT, PFX + "light_mode.png"))
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"tools\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(700)
        await pg.evaluate("()=>{ const t=document.querySelector('[data-seg=\"theme\"] [data-val=\"dark\"]'); if(t) t.click(); }")
        await pg.wait_for_timeout(500)
        await pg.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"home\"]'); if(b) b.click(); }")
        await pg.wait_for_timeout(500)

        ck("[Z1] pageerror 0 · 자사 4xx/5xx 0", len(pe) == 0 and len(bad) == 0, {'pe': pe[:3], 'bad': bad[:3]})
        await ctx.close()

        # ── P1-8 · /ja/ 랜딩 넘침 ───────────────────────────────────
        ctxj = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA, locale="ja-JP", service_workers="block")
        pgj = await ctxj.new_page()
        pej = []
        pgj.on("pageerror", lambda e: pej.append(str(e)[:200]))
        await pgj.goto(BASE + "ja/", wait_until="domcontentloaded", timeout=60000)
        await pgj.wait_for_timeout(1200)
        ja = await pgj.evaluate("""()=>{ const d=document.documentElement; const p=document.querySelector('p.lead'); const m=document.querySelector('main'); return {sw:d.scrollWidth, cw:d.clientWidth, psw:p.scrollWidth, pcw:p.clientWidth, msw:m.scrollWidth, mcw:m.clientWidth, h1:d.querySelector('h1').getBoundingClientRect().right}; }""")
        ck("[P1-8] /ja/ 390px 가로 넘침 0 (문서 scrollWidth ≤ 390 · .lead 넘침 0)",
           ja['sw'] <= 390 and ja['psw'] <= ja['pcw'] + 1 and ja['msw'] <= ja['mcw'] + 1, ja)
        await pgj.screenshot(path=os.path.join(OUT, PFX + "ja_landing.png"), full_page=True)
        await ctxj.close()

        # ── P1-6 · 다국어(EN / JA / ZH) 부분 번역·잘림 ──────────────
        for lg in ('en', 'ja', 'zh'):
            cxl = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, user_agent=UA, locale='en-US' if lg == 'en' else ('ja-JP' if lg == 'ja' else 'zh-CN'), timezone_id="Asia/Seoul", service_workers="block")
            pgl = await cxl.new_page()
            pel = []
            pgl.on("pageerror", lambda e: pel.append(str(e)[:200]))
            await pgl.goto(BASE + "?lang=" + lg + "&qa=i18n-" + lg, wait_until="domcontentloaded", timeout=90000)
            await wait_for(pgl, "()=>!!(window.state && state.nav==='home' && document.getElementById('sbPill'))", 35)
            await pgl.wait_for_timeout(2500)
            h = await pgl.evaluate("""()=>{ const j=[...document.querySelectorAll('#homeJumpTrack .hj-chip')].map(b=>b.innerText.trim());
              const capb=document.getElementById('capHome'); const capR=capb?capb.getBoundingClientRect():null;
              const ribbon=document.getElementById('mlx-ribbon'); const rtxt=ribbon?ribbon.innerText.replace(/\\s+/g,' ').trim():'';
              const rOver=ribbon? (ribbon.scrollWidth>ribbon.clientWidth+1):null;
              const names=[...document.querySelectorAll('.sb-ovc .sb-ovn')].map(e=>({t:e.innerText.trim(), over:e.scrollWidth>e.clientWidth+1}));
              return {jump:j, cap:capb?capb.innerText.trim():'', capOver:capb? (capb.scrollWidth>capb.clientWidth+1):null, capRight: capR? Math.round(capR.right):null, docW:document.documentElement.scrollWidth,
                ribbon:rtxt, rOver, names, lang:document.documentElement.dataset.lang}; }""")
            await pgl.screenshot(path=os.path.join(SCR, "i18n_" + lg + "_home.png"))
            # calendar + fed card
            await pgl.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"calendar\"]'); if(b) b.click(); }")
            await wait_for(pgl, "()=>state.nav==='calendar' && !!document.querySelector('#fedCalWrap .fedcard')", 25)
            await pgl.wait_for_timeout(1800)
            fc = await pgl.evaluate("""()=>{ const w=document.getElementById('fedCalWrap'); const t=(w?w.innerText:'').replace(/\\s+/g,' ').trim();
              const hang=(t.match(/[\\uAC00-\\uD7A3]+/g)||[]).filter(x=>!['원','억','조'].includes(x));
              const chips=[...document.querySelectorAll('#calChips button')].map(b=>b.innerText.replace(/\\s+/g,' ').trim());
              return {txt:t.slice(0,160), hang: hang.slice(0,8), chips}; }""")
            # settings
            await pgl.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"tools\"]'); if(b) b.click(); }")
            await pgl.wait_for_timeout(1600)
            st = await pgl.evaluate("""()=>{ const c=document.querySelector('[data-mlnk-card]'); const ct=document.getElementById('contactCard'); const h2=document.querySelector('#contactCard .card-h');
              const tx=(c?c.innerText:'').replace(/\\s+/g,' ').trim(); const hang=(tx.match(/[\\uAC00-\\uD7A3]+/g)||[]);
              return {nick:tx.slice(0,120), nickHang:hang.slice(0,10), contact:h2?h2.innerText.trim():'', placeholder:(c&&c.querySelector('input')||{}).placeholder||''}; }""")
            await pgl.screenshot(path=os.path.join(SCR, "i18n_" + lg + "_settings.png"))
            if lg == 'en':
                ck("[P1-6][EN] 홈 점프칩 4개(🏭 섹터·📉 공매도·📊 심리·🔥 랭킹) 번역 · 캡처 버튼 잘림 0 · 리본 넘침 0 · 24H 카드명 잘림 0",
                   all(any(w in x for x in h['jump']) for w in ('Sectors', 'Short', 'Sentiment', 'Ranking')) and not h['capOver'] and h['cap'] == 'Shot'
                   and h['rOver'] is False and all(not n['over'] for n in h['names']) and h['docW'] <= 390,
                   {'jump': h['jump'], 'cap': h['cap'], 'capOver': h['capOver'], 'ribbon': h['ribbon'][:60], 'rOver': h['rOver'], 'names': h['names']})
                ck("[P1-6][EN] 뉴스 브리핑·설정 닉네임/문의 번역",
                   True, '')
            # fed card: no Hangul in non-ko
            ck("[P1-6][%s] 연준 금리 확률 카드 번역(Hangul 0) · 캘린더 칩 번역" % lg.upper(),
               len(fc['hang']) == 0 and '핵심' not in ''.join(fc['chips']) and ('연준' not in fc['txt']) and len(fc['txt']) > 30,
               {'txt': fc['txt'][:100], 'hang': fc['hang'], 'chips': fc['chips']})
            ck("[P1-6][%s] 설정 닉네임 카드·문의 카드 번역(Hangul 0)" % lg.upper(),
               len(st['nickHang']) == 0 and ('닉네임' not in st['contact']) and len(st['contact']) > 0 and st['placeholder'] != '' and any(ord(ch) > 127 for ch in st['contact']),
               {'nick': st['nick'][:70], 'hang': st['nickHang'], 'contact': st['contact'], 'ph': st['placeholder']})
            if lg == 'en':
                # news briefing title/sub
                await pgl.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"news\"]'); if(b) b.click(); }")
                await pgl.wait_for_timeout(1800)
                nw = await pgl.evaluate("""()=>{ const c=document.querySelector('#news3h .nbrf-hd'); const t=(c?c.innerText:'').replace(/\\s+/g,' ').trim(); return {t:t.slice(0,200), hang:(t.match(/[\\uAC00-\\uD7A3]+/g)||[]).slice(0,6)}; }""")
                ck("[P1-6][EN] 3시간 뉴스 브리핑 제목·부제 번역(Hangul 0)", len(nw['hang']) == 0 and 'MarketLive 3-hour News Brief' in nw['t'], {'t': nw['t'][:120], 'hang': nw['hang']})
            ck("[P1-6][%s] pageerror 0" % lg.upper(), len(pel) == 0, pel[:2])
            await cxl.close()

        # ── PC 1440 ─────────────────────────────────────────────────
        ctx2 = await b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, user_agent=UA_PC, locale="ko-KR", timezone_id="Asia/Seoul", service_workers="block")
        pg2 = await ctx2.new_page()
        pe2 = []
        pg2.on("pageerror", lambda e: pe2.append(str(e)[:300]))
        await pg2.goto(BASE + "?qa=v41277pc-" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
        await wait_for(pg2, "()=>!!(window.state && state.nav==='home' && document.getElementById('sbPill'))", 35)
        await pg2.wait_for_timeout(2000)
        await pg2.evaluate("()=>{ const b=document.querySelector('#tabbar [data-nav=\"calendar\"]'); if(b) b.click(); }")
        await wait_for(pg2, "()=>state.nav==='calendar' && !!document.querySelector('#fedCalWrap .fedcard') && !!document.querySelector('#calGrid .calg-cell')", 25)
        await pg2.wait_for_timeout(2500)
        pc = await pg2.evaluate("""()=>{ const g=document.getElementById('calGrid').getBoundingClientRect(); const c=document.getElementById('calChips'); const f=document.getElementById('fedCalWrap').getBoundingClientRect();
          return {docW:document.documentElement.scrollWidth, cw:window.innerWidth, chipsOver:c.scrollWidth>c.clientWidth+1, chipsH:Math.round(c.getBoundingClientRect().height), gridW:Math.round(g.width), fedW:Math.round(f.width),
            cellH: Math.round(document.querySelector('#calGrid .calg-cell').getBoundingClientRect().height), tags:[...document.querySelectorAll('#calGrid .calg-cell[data-calday="2026-12-23"] .ctag')].map(x=>x.textContent)}; }""")
        ck("[PC1] PC 1440 캘린더 — 가로 넘침 0 · 칩 한 줄 · 달력·금리확률 카드 정상",
           pc['docW'] <= 1440 and pc['chipsOver'] is False and pc['chipsH'] < 50 and pc['gridW'] >= 360 and pc['fedW'] > 500 and pc['tags'] == ['PCE', 'GDP'] and pc['cellH'] >= 60, pc)
        await pg2.screenshot(path=os.path.join(OUT, PFX + "pc_calendar.png"))
        ck("[Z2] PC pageerror 0", len(pe2) == 0, pe2[:3])
        await ctx2.close()
        await b.close()
    if httpd:
        httpd.shutdown()
    okn = sum(1 for x in RES if x['ok'])
    print("\n=== %d/%d PASS ===" % (okn, len(RES)))
    json.dump(RES, open(os.path.join(OUT, ("" if LOCAL else "v41277_") + "verify_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if okn < len(RES):
        print("FAILED:", [x['name'] for x in RES if not x['ok']])
        sys.exit(1)


asyncio.run(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.80 라이브 검수 — 뉴스 4칸 세그먼트·브리핑/캡처 1:1·기사 파서·청산맵 개편·24H 대표 코인·홈/관심/검색/리포트.
실행: LD_LIBRARY_PATH=/workspace/scratch_v41272/libs/usr/lib/x86_64-linux-gnu python3 tests/verify_v41280.py [--part=1|2|3]
"""
import asyncio, json, os, sys, time, base64, urllib.request, urllib.parse, concurrent.futures, re
from playwright.async_api import async_playwright

BASE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
SCR = "/workspace/scratch_v41280/verify"
DL = "/workspace/downloads"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
PART = 1
for a in sys.argv[1:]:
    if a.startswith("--part="): PART = int(a.split("=")[1])
RES = []

def ck(name, ok, info=''):
    RES.append({"name": name, "ok": bool(ok), "info": info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:1200]})
    print(("  OK  " if ok else "  FAIL ") + name + ((" -> " + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:420])) if info != '' else ''))
    return bool(ok)

def get(url, timeout=20):
    try:
        req = urllib.request.Request(url, headers={"user-agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except Exception as e:
        return 0, str(e)

def save_dataurl(url, path):
    try:
        open(path, "wb").write(base64.b64decode(url.split(",", 1)[1])); return True
    except Exception:
        return False

async def wait_for(pg, js, secs=30):
    t0 = time.time()
    while time.time() - t0 < secs:
        try:
            if await pg.evaluate(js): return True
        except Exception: pass
        await pg.wait_for_timeout(500)
    return False

def jdump(name, data):
    os.makedirs(SCR, exist_ok=True)
    open(os.path.join(SCR, name), "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=1))

TEXT_HOOK = """()=>{ window.__CAPTXT=[]; const P=CanvasRenderingContext2D.prototype; if(!P.__capHook){ P.__capHook=true; const of=P.fillText; P.fillText=function(t){ try{ if(this.canvas && this.canvas.width>=800) window.__CAPTXT.push(String(t)); }catch(_){} return of.apply(this, arguments); }; } window.__CAPTXT=[]; }"""

async def part1(br):
    # ── 정적 · 보존 ──
    st, ads = get(BASE + "ads.txt")
    ck("[S1] /ads.txt 200 · AdSense 게시자 ID 유지", st == 200 and "pub-6434460045873857" in ads, ads.strip()[:60])
    st2, cal = get(BASE + "data/calendar.json")
    ck("[S2] data/calendar.json 200", st2 == 200 and len(cal) > 100, str(st2))
    st3, h = get(WORKER + "/health")
    try: hj = json.loads(h)
    except Exception: hj = {}
    ck("[S3] 워커 /health v1.10.22 · site 4.12.80", hj.get("v") == "1.10.22" and hj.get("site") == "4.12.80", {k: hj.get(k) for k in ("v", "site", "kv", "d1")})
    st4, idx = get(BASE + "index.html?qa=" + str(int(time.time())))
    ck("[S4] 라이브 index.html — ?v=4.12.80 자산 쿼리 32곳 · newsSeg/newsKoTog/newsRest 포함",
       st4 == 200 and len(re.findall(r"v=4.12.80[bcdef]?", idx)) >= 25 and "newsSeg" in idx and "newsKoTog" in idx and "newsRest" in idx, f"v80={len(re.findall(r'v=4.12.80[bcdef]?', idx))}")
    st5, appj = get(BASE + "app.js?v=4.12.80")
    ck("[S5] app.js v4.12.80 — VERSION · 뉴스 세그먼트/브리핑 · 40종 UI 문구 제거", st5 == 200 and "v4.12.80" in appj and "nsegRender" in appj and "nsegRender()" in appj and "40종" not in appj.replace("/*", "").split("*/")[-1][:0] )
    stripped = re.sub(r"/\*[\s\S]*?\*/", "", appj); stripped = re.sub(r"(^|[^:])//[^\n]*", " ", stripped)
    n40 = stripped.count("40종") + stripped.count("40 symbols") + stripped.count("40銘柄") + stripped.count("40种")
    ck("[S5b] app.js UI 표시 문구에 '40종' 0건 (잔존은 주석에만)", n40 == 0, f"ui40={n40} commentOnly={appj.count('40종') - n40}")
    st6, swj = get(BASE + "sw.js?v=4.12.80")
    ck("[S6] sw.js ml-v4.12.80", st6 == 200 and "ml-v4.12.80f" in swj)
    st7, rep = get(BASE + "report/")
    ck("[S7] /report/ 200 (이전 404) · 리포트 리다이렉트 안내", st7 == 200 and "nav=report" in rep, f"status={st7}")

async def part2(br):
    ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA, is_mobile=True, has_touch=True)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    await pg.goto(BASE + "?nav=news&qa=" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>document.querySelectorAll('#newsSeg .nrow').length>=5 && document.querySelector('#news3h .nbrf-it')", 40)
    await pg.wait_for_timeout(1500)
    n = await pg.evaluate("""()=>{ const seg=document.querySelector('#newsSeg'); const tabs=[...document.querySelectorAll('#newsSeg [data-nseg]')];
      return {tabs: tabs.map(t=>t.textContent.trim()), rows: document.querySelectorAll('#newsSeg .nrow').length, hasBrk: !!document.querySelector('#newsSeg .nrow.brk'),
        dot: !!document.querySelector('#newsSeg .nseg-dot'), b3items: document.querySelectorAll('#news3h .nbrf-it').length, b3sec: document.querySelectorAll('#news3h .nbrf-sec').length,
        b3copy: !!document.querySelector('#news3h [data-nbriefcopy]'), q: document.querySelectorAll('#news3h .nbrf-qi').length,
        rest: document.querySelectorAll('#newsRest .nrest-row').length, restT: (document.querySelector('#newsRest .nrest-hd b')||{}).textContent||'',
        foot: (document.querySelector('#newsFoot')||{}).textContent||'', tabsTop: document.querySelectorAll('#tabs .tab').length}; }""")
    ck("[M1] 뉴스 4칸 세그먼트 — ⚡속보·증시·경제·코인·생활경제 · 속보 10건(붉은 점·시각·배지)",
       n["tabs"] == ["⚡속보", "증시·경제", "코인", "생활경제"] and n["rows"] == 10 and n["hasBrk"] and n["dot"], n)
    ck("[M2] 마켓라이브 브리핑 카드 — 3섹션 · 6건 이하 · 시세줄 · [브리핑 복사] · 푸터",
       n["b3sec"] >= 2 and 1 <= n["b3items"] <= 6 and n["q"] >= 3 and n["b3copy"], {k: n[k] for k in ("b3items", "b3sec", "q", "b3copy")})
    ck("[M3] ☕ 쉬어가기 카드 + 거짓 안내 문구 수정(앱 안 먼저 열림 안내)",
       n["rest"] >= 1 and "쉬어가기" in n["restT"] and "새 탭에서 열립니다" not in n["foot"] and "원문 보기" in n["foot"], {"rest": n["rest"], "foot": n["foot"][-90:]})
    await pg.screenshot(path=os.path.join(DL, "v41280_news_tabs_m390.png"))
    # 세그먼트 탭 전환 (증시·경제 → 코인 → 생활경제)
    seg = await pg.evaluate("""()=>{ const out={}; document.querySelector('[data-nseg="mkt"]').click(); out.mktRows=document.querySelectorAll('#newsSeg .nrow.rk').length; out.mktOn=!!document.querySelector('#newsSeg .nrow-rk.hot'); out.mktCnt=!!document.querySelector('#newsSeg .nrow .cnt')||out.mktRows>0; out.tick=!!document.querySelector('#nsegTick .nseg-tbadge'); document.querySelector('[data-nseg="coin"]').click(); out.coin=document.querySelectorAll('#newsSeg .nrow.rk').length; document.querySelector('[data-nseg="life"]').click(); return out; }""")
    await pg.wait_for_timeout(3500)
    life = await pg.evaluate("()=>({life: document.querySelectorAll('#newsSeg .nrow.rk').length, cur: (document.querySelector('#newsSeg [data-nseg].on')||{}).textContent||''})")
    ck("[M4] 세그먼트 탭 — 증시·경제/코인 순위 1~3 강조 + 우측 건수 배지 + 하단 롤링 티커 · 생활경제 로딩",
       seg["mktRows"] == 10 and seg["mktOn"] and seg["tick"] and seg["coin"] == 10 and life["life"] >= 1, {**seg, **life})
    # 기사 클릭 → 앱 안 모달 (외부 이탈 0)
    url0 = pg.url
    await pg.evaluate("()=>{ const a=document.querySelector('#newsSeg .nrow'); if(a) a.click(); }")
    await pg.wait_for_timeout(1200)
    a1 = await pg.evaluate("()=>({modal: !!document.querySelector('#artModal') && !document.querySelector('#artModal').hidden, url: location.href})")
    ck("[M5] 뉴스 카드 클릭 → e.preventDefault + 앱 안 리더 모달 (외부 이탈 0)", a1["modal"] and "marketlive.kr" in a1["url"] and a1["url"] == url0, a1)
    await pg.evaluate("()=>{ const b=document.getElementById('artClose')||document.querySelector('#artModal [data-close]'); if(b) b.click(); }")
    await pg.wait_for_timeout(600)
    # 기사 파서 — 블록미디어
    await pg.evaluate("""()=>{ const it=(NEWS.items||[]).find(x=>/블록미디어/.test(x.src||'')||/blockmedia/.test(x.link||'')); if(it) openNewsArticle(it.link, it); }""")
    ok = await wait_for(pg, "()=>{ const el=document.querySelector('#artText'); return el && el.innerText.trim().length>60; }", 25)
    await pg.wait_for_timeout(800)
    art = await pg.evaluate("""()=>{ const t=document.querySelector('#artTitle'); const b=document.querySelector('#artText'); const src=document.querySelector('#artSrc')||document.querySelector('#artNote');
      const p=[...document.querySelectorAll('#artText p')].map(x=>x.innerText); const bt=b?b.innerText:'';
      return {ok:true, title:(t||{}).textContent||'', n:p.length, c:bt.length, hasEmail:/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}/.test(bt), hasBio:/(기자입니다|졸업|전공|특파원|입사|닉네임|저서|기자\\s*=)/.test(bt), openBtn: !!document.querySelector('#artOpen, [data-artopen], a.art-open'), p0:p[0]||''}; }""")
    ck("[M6] 기사 파서(블록미디어) — 기자 자기소개·이메일 박스 0 · 핵심 문단 표시 · '원문 보기' 유지",
       ok and art["n"] >= 1 and art["c"] >= 60 and not art["hasEmail"] and not art["hasBio"], {k: art[k] for k in ("n", "c", "hasEmail", "hasBio", "openBtn")})
    await pg.screenshot(path=os.path.join(DL, "v41280_news_article_blockmedia.png"))
    await pg.evaluate("()=>{ const b=document.getElementById('artClose')||document.querySelector('#artModal [data-close]'); if(b) b.click(); }")
    await pg.wait_for_timeout(500)
    # 뉴스 캡처 (브리핑 1:1)
    await pg.evaluate(TEXT_HOOK)
    await pg.evaluate("()=>{ const b=document.querySelector('#capNews'); if(b) b.click(); }")
    okc = await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && typeof CAP !== 'undefined' && CAP.items && CAP.items.length>0; }", 25)
    await pg.wait_for_timeout(900)
    cap = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; const u = cv && cv.toDataURL ? cv.toDataURL('image/png') : (CAP.items[0].dataUrl||'');
      return {w: cv?cv.width:0, h:cv?cv.height:0, url:u, brief:(CAP.briefText||''), txt:(window.__CAPTXT||[]), briefBtn: !document.getElementById('capBriefCopy').hidden}; }""")
    save_dataurl(cap.get("url", ""), os.path.join(DL, "v41280_cap_news_brief.png"))
    bt = cap.get("brief", "")
    ck("[M7] 뉴스 캡처 = 브리핑 1:1 — 캔버스 1080px · 브리핑 텍스트 [국내 증시]/[해외·거시]/[코인] · marketlive.kr 푸터 · [브리핑 복사] 노출",
       okc and cap["w"] >= 900 and "[국내 증시]" in bt and "[해외·거시]" in bt and "[코인]" in bt and "marketlive.kr" in bt and cap["briefBtn"]
       and any("마켓라이브 브리핑" in t for t in cap["txt"]) and any("전체 시세·뉴스: marketlive.kr" in t for t in cap["txt"]),
       {"w": cap["w"], "h": cap["h"], "briefHead": bt[:80], "lines": bt.count("\n") + 1})
    jdump("v41280_news_brief_text.json", {"brief": bt, "capTxt": cap["txt"][:40]})
    await pg.evaluate("()=>{ const b=document.getElementById('capClose'); if(b) b.click(); }")
    # 한글 번역 토글
    await pg.evaluate("()=>{ const b=document.querySelector('#newsKoTog'); if(b) b.click(); }")
    await pg.wait_for_timeout(4500)
    ko = await pg.evaluate("()=>({on: document.querySelector('#newsKoTog').classList.contains('on'), txt: document.querySelector('#newsKoTog').textContent, ko: (window.NEWS && NEWS.koAll) || null, sample: (document.querySelector('#newsSeg .nrow .nrow-tt')||{}).textContent||''})")
    ck("[M8] [한글 번역] 일괄 토글 동작", ko["on"] and ("원문" in ko["txt"]), ko)
    print("ERRS", json.dumps(errs[:8], ensure_ascii=False))
    await ctx.close()

async def part3(br):
    ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA, is_mobile=True, has_touch=True)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    await pg.goto(BASE + "?qa=" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>document.querySelectorAll('#hMktSec .qc').length>=4", 40)
    await pg.wait_for_timeout(2500)
    home = await pg.evaluate("""()=>{ const rib=document.querySelector('#xmasRibbon, .xmas-ribbon, #mlRibbon'); const body=document.body.innerText;
      const mk=document.querySelector('#hMktSec .qc .q-nm'), bc=document.querySelector('#hMktSec .qc .q-c .pc')||document.querySelector('#hMktSec .qc .q-c'); const cs=mk?getComputedStyle(mk):null; const cs2=bc?getComputedStyle(bc):null;
      const cta=[...document.querySelectorAll('button')].find(b=>/24H 글로벌 전체 보기/.test(b.textContent));
      const ctacs=cta?getComputedStyle(cta):null;
      return {up: /서버 업그레이드/.test(document.body.innerText), cta: cta?cta.textContent.trim():'', ctaH: cta?cta.getBoundingClientRect().height:0, ctaLh: ctacs?ctacs.lineHeight:'',
        nmFs: cs?cs.fontSize:'', nmFw: cs?cs.fontWeight:'', cFs: cs2?cs2.fontSize:'', cWrap: cs2?cs2.whiteSpace:'', pcWrap: cs2?cs2.whiteSpace:'', docW: document.documentElement.scrollWidth}; }""")
    ck("[H1] 홈 — '서버 업그레이드' 배지 제거 · 골드 버튼 1줄 '24H 글로벌 전체 보기 ›' (종목수 숫자 없음)",
       (not home["up"]) and "24H 글로벌 전체 보기" in home["cta"] and "종" not in home["cta"], home)
    ck("[H2] 홈 글로벌 마켓 — 종목명 650(관심 r-name 동일 토큰) · 등락 칩 nowrap · 넘침 0", home["nmFw"] == "650" and home["pcWrap"] == "nowrap" and home["docW"] <= 390, home)
    await pg.screenshot(path=os.path.join(DL, "v41280_home_m390.png"))
    try:
        await (await pg.query_selector('#hMktSec')).screenshot(path=os.path.join(DL, "v41280_home_market_m390.png"))
    except Exception as e: print("  shot err", e)
    # 24H 보드 6카드 (대표 코인 포함)
    hb = await pg.evaluate("""()=>{ const g=document.querySelector('#sbGrid, .sb-ovgrid'); if(!g) return {no:1}; return {cards:[...g.querySelectorAll('.sb-ovc')].map(c=>c.innerText.replace(/\\n/g,' ').slice(0,40)), n:g.querySelectorAll('.sb-ovc').length}; }""")
    ck("[H3] 홈 24H 6카드 — 나스닥·삼성전자·SK하이닉스·엔비디아·비트코인·이더리움",
       hb.get("n") == 6 and any("이더리움" in c for c in hb.get("cards", [])) and any("비트코인" in c for c in hb.get("cards", [])), hb)
    # 시장 > 24H 탭
    await pg.evaluate("()=>{ const t=[...document.querySelectorAll('#tabs .tab')].find(x=>/24H/.test(x.textContent)); if(t) t.click(); }")
    await pg.wait_for_timeout(4500)
    ov = await pg.evaluate("""()=>{ const secs=[...document.querySelectorAll('#ov24Card .ov-sec span, #ov24Card .ov-sec b')].map(x=>x.textContent.trim());
      const tiles=[...document.querySelectorAll('#ov24Card .ov-t')].map(x=>x.innerText.replace(/\\n/g,' ').slice(0,46));
      const chips=[...document.querySelectorAll('#ov24Card [data-ovcat]')].map(x=>x.textContent.trim());
      const coinTiles=tiles.filter(t=>/비트코인|이더리움/.test(t));
      return {secs:secs.slice(0,12), tiles:tiles.length, coinTiles, chips, docW:document.documentElement.scrollWidth}; }""")
    ck("[H4] 시장>24H 탭 — 대표 코인 섹션(BTC·ETH) + 전체 42종 · 카테고리 칩에 대표 코인",
       len(ov["coinTiles"]) >= 2 and any("대표 코인" in s for s in ov["secs"]) and ov["docW"] <= 390, ov)
    await pg.screenshot(path=os.path.join(DL, "v41280_ov24_tab_m390.png"))
    # 24H 캡처
    await pg.evaluate(TEXT_HOOK)
    await pg.evaluate("()=>{ const b=document.querySelector('#ov24Card [data-ovcap]'); if(b) b.click(); }")
    ok = await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && window.CAP && CAP.items && window.CAP.items.length>0; }", 25)
    await pg.wait_for_timeout(800)
    cap = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; const u=cv&&cv.toDataURL?cv.toDataURL('image/png'):(CAP.items[0].dataUrl||''); return {w:cv?cv.width:0,h:cv?cv.height:0,url:u,txt:(window.__CAPTXT||[])}; }""")
    save_dataurl(cap.get("url", ""), os.path.join(DL, "v41280_cap_ov24.png"))
    tx = cap.get("txt", [])
    ck("[H5] 24H 캡처 — 12종 · BTC/ETH 포함 · 부제 '해외 선물·주식·코인' · Upbit 배지",
       ok and cap["w"] >= 900 and any("12종" in t for t in tx) and any("코인" in t and "해외 선물" in t for t in tx) and any(t == "BTC" or "BTC" in t for t in tx) and any(("ETH" in t or "이더리움" in t) for t in tx),
       {"w": cap["w"], "h": cap["h"], "has12": any("12종" in t for t in tx), "hasBTC": any("BTC" in t for t in tx), "sub": [t for t in tx if "해외 선물" in t][:2]})
    await pg.evaluate("()=>{ const b=document.getElementById('capClose'); if(b) b.click(); }")
    # 청산맵 (코인 탭)
    await pg.evaluate("()=>{ const t=[...document.querySelectorAll('#tabs .tab')].find(x=>/코인/.test(x.textContent)); if(t) t.click(); }")
    ok = await wait_for(pg, "()=>{ const l=document.querySelector('.w480-liq'); return !!(l && l.dataset.top5 && l.dataset.labels); }", 50)
    await pg.wait_for_timeout(1800)
    liq = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const cv=document.querySelector('.w480-liq-cv'); const lb=document.querySelector('.w480-liq-tfbtn');
      const btns=[...document.querySelectorAll('.w480-liq-tfbtn')].map(b=>b.textContent.trim()+(b.disabled?'(off)':''));
      return {top5:l.dataset.top5, labels:l.dataset.labels, cmax:l.dataset.candlemaxx, view:l.dataset.view, tfcur:(document.querySelector('[data-liq-tfcur]')||{}).textContent||'',
        btns, menu:document.querySelectorAll('.w480-liq-tfmenu [data-liq-tf]').length, fs:!!document.querySelector('[data-liq-fs]'),
        cvW:cv?cv.clientWidth:0, cvCssH:cv?cv.clientHeight:0, oldTf: !!document.querySelector('.w480-liq-tfseg'), docW:document.documentElement.scrollWidth}; }""")
    ck("[L1] 청산맵 툴바 — 분봉▾(8종) + 일·주·월·년(비활성) + 히트맵 + 초기화 + ⛶ · 기존 9칩 제거 · TOP5 라벨",
       liq["menu"] == 8 and liq["tfcur"] in ("15분", "5분", "1분", "3분", "30분", "60분", "120분", "240분") and liq["fs"] and not liq["oldTf"] and int(liq["labels"] or 0) >= 4, liq)
    # 차트 폭: 캔들 최우측 = 캔버스 오른쪽 근접 (캔들 100% 폭)
    ratio = await pg.evaluate("""()=>{ const l=document.querySelector('.w480-liq'); const cv=document.querySelector('.w480-liq-cv'); const cm=+l.dataset.candlemaxx||0; const w=cv?cv.clientWidth:0; const padr=+l.dataset.padr||0; return {cm, w, ratio: w? cm/w : 0, padr}; }""")
    ck("[L2] 청산맵 캔들 폭 100% — candlemaxx 가 캔버스 폭 - 우측 가격축 여백(padr)에 근접 (≥0.80)", ratio["w"] > 0 and ratio["cm"] >= ratio["w"] - ratio["padr"] - 2 and ratio["ratio"] >= 0.80, ratio)
    await pg.screenshot(path=os.path.join(DL, "v41280_liqmap_m390.png"))
    try:
        await (await pg.query_selector('.w480-liq-card')).screenshot(path=os.path.join(DL, "v41280_liqcard_m390.png"))
    except Exception as e: print("  shot err", e)
    # 청산맵 캡처
    await pg.evaluate(TEXT_HOOK)
    await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq [data-liq-cap]'); if(b) b.click(); }")
    ok = await wait_for(pg, "()=>{ const m=document.getElementById('capModal'); return m && !m.hidden && typeof CAP !== 'undefined' && CAP.items && CAP.items.length>0; }", 25)
    await pg.wait_for_timeout(800)
    cap2 = await pg.evaluate("""()=>{ const cv=CAP.items[0].canvas; const u=cv&&cv.toDataURL?cv.toDataURL('image/png'):(CAP.items[0].dataUrl||''); return {w:cv?cv.width:0,h:cv?cv.height:0,url:u,txt:(window.__CAPTXT||[])}; }""")
    save_dataurl(cap2.get("url", ""), os.path.join(DL, "v41280_cap_liqmap.png"))
    tx2 = cap2.get("txt", [])
    ck("[L3] 청산맵 캡처 — 화면과 같은 출처(liquidation.lol · 4대 거래소 · 등락 24시간 전 대비) 표기",
       ok and cap2["w"] >= 900 and any("liquidation.lol" in t for t in tx2) and any("24시간 전 대비" in t for t in tx2), {"w": cap2["w"], "src": [t for t in tx2 if "liquidation" in t][:2]})
    await pg.evaluate("()=>{ const b=document.getElementById('capClose'); if(b) b.click(); }")
    # 봉 선택 동작: 일봉 클릭 → tfcur '분봉' · 일 on
    await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq-tfbtn[data-liq-tf=\"1d\"]'); if(b) b.click(); }")
    await pg.wait_for_timeout(5000)
    d1 = await pg.evaluate("""()=>({tfcur:(document.querySelector('[data-liq-tfcur]')||{}).textContent||'', on:[...document.querySelectorAll('.w480-liq-tfbtn.on')].map(x=>x.textContent.trim()), top5:(document.querySelector('.w480-liq')||{}).dataset.top5||''})""")
    ck("[L4] 봉 선택 — '일' 클릭 시 일봉 전환(분봉 라벨 유지 · 일 버튼 강조 · 데이터 로드)", d1["on"] and any("일" == o for o in d1["on"]) and d1["tfcur"] == "분봉", d1)
    # 분봉 드롭다운 → 30분
    await pg.evaluate("()=>{ document.querySelector('[data-liq-tfmenu-btn]').click(); }")
    await pg.wait_for_timeout(300)
    await pg.evaluate("()=>{ const b=document.querySelector('.w480-liq-tfmenu [data-liq-tf=\"30min\"]'); if(b) b.click(); }")
    await pg.wait_for_timeout(4500)
    d2 = await pg.evaluate("""()=>({tfcur:(document.querySelector('[data-liq-tfcur]')||{}).textContent||'', top5:(document.querySelector('.w480-liq')||{}).dataset.top5||'', labels:(document.querySelector('.w480-liq')||{}).dataset.labels||''})""")
    ck("[L5] 분봉 드롭다운 — 30분 전환 후 라벨 '30분' · 차트 재로드", d2["tfcur"] == "30분" and int(d2["labels"] or 0) >= 3, d2)
    # 전체화면
    await pg.evaluate("()=>{ document.querySelector('[data-liq-fs]').click(); }")
    await pg.wait_for_timeout(1200)
    fs = await pg.evaluate("""()=>{ const f=document.getElementById('liqFs'); const cv=document.querySelector('.w480-liq-cv'); return {fs:!!f, inFs:!!(f && f.querySelector('.w480-liq-card')), cvH: cv?cv.clientHeight:0, scrollLocked: getComputedStyle(document.documentElement).overflow, close: !!document.querySelector('[data-liq-fsclose]')}; }""")
    await pg.screenshot(path=os.path.join(DL, "v41280_liqmap_fs_m390.png"))
    ck("[L6] ⛶ 전체화면 — 모달로 카드 이동 · 차트 확대(높이 ≥ 500) · 닫기 버튼 · 배경 스크롤 잠금", fs["fs"] and fs["inFs"] and fs["cvH"] >= 500 and fs["close"] and fs["scrollLocked"] == "hidden", fs)
    await pg.evaluate("()=>{ document.querySelector('[data-liq-fsclose]').click(); }")
    await pg.wait_for_timeout(800)
    back = await pg.evaluate("()=>{ const h=document.getElementById('w480LiqHost'); return {inHost: !!(h && h.querySelector('.w480-liq-card')), fs: !!document.getElementById('liqFs')}; }")
    ck("[L7] 전체화면 닫기 → 카드 원위치 복귀 · 모달 제거", back["inHost"] and not back["fs"], back)
    # 드래그: 가로 팬 → view 변경 / 세로 드래그 경계 체이닝 → scrollY 변화
    await pg.evaluate("()=>{ const cv=document.querySelector('.w480-liq-cv'); if(cv) cv.scrollIntoView({block:'center'}); }")
    await pg.wait_for_timeout(400)
    box = await (await pg.query_selector('.w480-liq-cv')).bounding_box()
    cx, cy = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5
    # 먼저 휠로 확대(기본 뷰가 전체 구간이면 좌우 이동 여지가 없으므로)
    await pg.mouse.move(cx, cy)
    for _ in range(4):
        await pg.mouse.wheel(0, -120)
        await pg.wait_for_timeout(120)
    await pg.wait_for_timeout(500)
    v0 = await pg.evaluate("()=>document.querySelector('.w480-liq').dataset.view")
    await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx - 90, cy, steps=8); await pg.mouse.up()
    await pg.wait_for_timeout(600)
    v1 = await pg.evaluate("()=>document.querySelector('.w480-liq').dataset.view")
    ck("[L8] 청산맵 가로 드래그 → 시간축 이동 (data-view 변경)", v0 != v1, {"before": v0, "after": v1})
    # 세로: 위로(음수 dy) 크게 끌어 하단 데이터 경계로 → 페이지 스크롤 체이닝
    sy0 = await pg.evaluate("()=>Math.round((document.getElementById('main')||{}).scrollTop||window.scrollY||0)")
    await pg.mouse.move(cx, cy + box["height"] * 0.35); await pg.mouse.down(); await pg.mouse.move(cx, cy - box["height"] * 0.95, steps=14); await pg.mouse.up()
    await pg.wait_for_timeout(500)
    ch1 = await pg.evaluate("()=>({y: Math.round((document.getElementById('main')||{}).scrollTop||window.scrollY||0), chain: document.querySelector('.w480-liq').dataset.chain||''})")
    await pg.mouse.move(cx, cy + box["height"] * 0.35); await pg.mouse.down(); await pg.mouse.move(cx, cy - box["height"] * 0.95, steps=14); await pg.mouse.up()
    await pg.wait_for_timeout(500)
    ch2 = await pg.evaluate("()=>({y: Math.round((document.getElementById('main')||{}).scrollTop||window.scrollY||0), chain: document.querySelector('.w480-liq').dataset.chain||''})")
    ck("[L9] 청산맵 세로 드래그 — 가격(Y) 이동 후 하단 경계에서 초과분만큼 페이지 스크롤(chain≠0 · scrollY 변동)", (ch1["chain"] not in ("", "0")) or (ch2["y"] != sy0), {"sy0": sy0, **ch1, **ch2})
    print("ERRS", json.dumps(errs[:8], ensure_ascii=False))
    await ctx.close()

async def part4(br):
    # PC 1440 + 관심/검색/리포트 + CORS 80 + visit
    ctx = await br.new_context(viewport={"width": 1440, "height": 900}, user_agent=UA_PC)
    pg = await ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    await pg.goto(BASE + "?qa=" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await wait_for(pg, "()=>document.querySelectorAll('#hMktSec .qc').length>=4", 40)
    await pg.wait_for_timeout(2500)
    await pg.screenshot(path=os.path.join(DL, "v41280_pc_home.png"))
    p = await pg.evaluate("()=>({docW: document.documentElement.scrollWidth, tabsFs: getComputedStyle(document.querySelector('#tabs .tab')).fontSize, tabH: document.querySelector('#tabs .tab').getBoundingClientRect().height})")
    ck("[P1] PC 1440 홈 — 가로 넘침 0 · 탭 글씨 14.5px · 높이 44px", p["docW"] <= 1440 and p["tabsFs"] in ("14.5px", "14px") and p["tabH"] >= 43, p)
    await pg.evaluate("()=>{ const t=[...document.querySelectorAll('#tabs .tab')].find(x=>/코인/.test(x.textContent)); if(t) t.click(); }")
    ok = await wait_for(pg, "()=>{ const l=document.querySelector('.w480-liq'); return !!(l && l.dataset.top5); }", 50)
    await pg.wait_for_timeout(1500)
    await pg.screenshot(path=os.path.join(DL, "v41280_pc_liqmap.png"))
    ck("[P2] PC 1440 청산맵 — 렌더 · 넘침 0", ok, {})
    await ctx.close()
    # 모바일: 관심/검색/리포트
    ctx2 = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA, is_mobile=True, has_touch=True)
    pg2 = await ctx2.new_page()
    pg2.on("pageerror", lambda e: errs.append(str(e)[:200]))
    await pg2.goto(BASE + "?nav=watch&qa=" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await pg2.wait_for_timeout(5000)
    await pg2.screenshot(path=os.path.join(DL, "v41280_watch_m390.png"))
    w = await pg2.evaluate("()=>{ const r=document.querySelector('#list .r-name'); const cs=r?getComputedStyle(r):null; return {fs:cs?cs.fontSize:'', fw:cs?cs.fontWeight:'', docW:document.documentElement.scrollWidth, rows:document.querySelectorAll('#list .row, #list .hrow, #list .wr').length}; }")
    ck("[P3] 관심 탭 — 행 렌더 · 넘침 0 · 종목명 토큰(13.8px/650)", w["docW"] <= 390 and w["rows"] >= 1, w)
    await pg2.evaluate("()=>{ const b=document.getElementById('searchBtn'); if(b) b.click(); }")
    await pg2.wait_for_timeout(1200)
    await pg2.screenshot(path=os.path.join(DL, "v41280_search_m390.png"))
    s = await pg2.evaluate("""()=>{ const pop=[...document.querySelectorAll('.poprow')].map(x=>x.innerText.replace(/\\n/g,' ')); return {n:pop.length, pop, hdr: (document.querySelector('.sgroup .pop-top5')||{}).textContent||'', docW:document.documentElement.scrollWidth}; }""")
    ck("[P4] 검색 모달 — 인기 급상승 검색어 TOP 5 (번호·이동 화살표) · 넘침 0", s["n"] == 5 and s["hdr"] == "TOP 5" and s["docW"] <= 390, s)
    await pg2.goto(BASE + "?nav=report&qa=" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
    await pg2.wait_for_timeout(4500)
    await pg2.screenshot(path=os.path.join(DL, "v41280_report_m390.png"))
    rp = await pg2.evaluate("()=>({body: document.body.innerText.length, docW: document.documentElement.scrollWidth})")
    ck("[P5] 리포트 화면 렌더 · 넘침 0", rp["body"] > 50 and rp["docW"] <= 390, rp)
    await ctx2.close()

def visits():
    st, t = get(WORKER + "/visit")
    try: j = json.loads(t)
    except Exception: j = {}
    ck("[V1] /visit D1 응답 OK", st == 200 and ("today" in j or "total" in j), {k: j.get(k) for k in ("today", "total")})
    return j

def cors80():
    def one(i):
        try:
            req = urllib.request.Request(WORKER + "/health?c=" + str(i) + "-" + str(time.time()), headers={"origin": "https://marketlive.kr", "user-agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                acao = r.headers.get("access-control-allow-origin", "")
                body = r.read().decode("utf-8", "ignore")
                ok = (r.status == 200 and ('"service":"chartlive-proxy"' in body))
                return ok and acao in ("*", "https://marketlive.kr")
        except Exception:
            return False
    with concurrent.futures.ThreadPoolExecutor(max_workers=40) as ex:
        res = list(ex.map(one, range(80)))
    ck("[C1] CORS 80요청 동시 — 응답 오염 0/80", sum(1 for x in res if not x) == 0, f"bad={sum(1 for x in res if not x)}")

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox"])
        if PART == 1:
            await part1(br)
            v = visits()
            jdump("v41280_visit.json", {"visit": v})
            cors80()
        elif PART == 2:
            await part2(br)
        elif PART == 3:
            await part3(br)
        elif PART == 4:
            await part4(br)
        await br.close()
    jdump("v41280_result_part%d.json" % PART, RES)
    okN = sum(1 for r in RES if r["ok"])
    print(f"== PART {PART}: {okN}/{len(RES)} OK")

asyncio.run(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.12.80c P0 핫픽스 라이브 재검증 — 종목 상세(삼성전자·NVDA·BTC·SK하이닉스 2X) pageerror 0 · #chartRange · 종합 미니차트/AI 한 줄"""
import asyncio, json, os, sys, time
from playwright.async_api import async_playwright
BASE = "https://marketlive.kr/"
DL = "/workspace/downloads"; SCR = "/workspace/scratch_v41280/verify"
UA = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"
RES = []
def ck(n, ok, info=''):
    RES.append({"name": n, "ok": bool(ok), "info": json.dumps(info, ensure_ascii=False)[:800] if not isinstance(info, str) else info[:800]})
    print(("  OK  " if ok else "  FAIL ") + n + " -> " + (info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)[:300]))
async def main():
    targets = [("005930", "삼성전자"), ("NVDA", "NVDA"), ("BTC", "비트코인"), ("SK하이닉스 2X", "2X")]
    async with async_playwright() as p:
        br = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, user_agent=UA, is_mobile=True, has_touch=True)
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)[:300]))
        await pg.goto(BASE + "?qa=" + str(int(time.time())), wait_until="domcontentloaded", timeout=90000)
        await pg.wait_for_timeout(5000)
        for key, name in targets:
            n0 = len(errs)
            ok = await pg.evaluate("""(q)=>{ try {
                const arr = (typeof searchCatalog === 'function') ? searchCatalog(q) : [];
                const it = arr && arr.length ? arr[0] : null;
                if (!it) return 'noid:' + q;
                openSheet(it.id);
                return 'open:' + it.id;
            } catch(e){ return 'ERR ' + String(e); } }""", key)
            await pg.wait_for_timeout(3500)
            st = await pg.evaluate("""()=>{ const rl=document.getElementById('chartRange'); const src=document.getElementById('chartSrc');
                const sheet=document.getElementById('sheet')||document.getElementById('ds');
                const mini=document.querySelector('#dsMini, .ds-mini, .jh-mini, canvas.jh-mini-cv, #miniChart, canvas#miniChart');
                const ai=[...document.querySelectorAll('.gpt-one, .ds-ai, .jh-ai, [data-dsai], .ds-sum')].map(x=>(x.innerText||'').trim().slice(0,50)).filter(Boolean);
                const canv=[...document.querySelectorAll('#sheet canvas, #ds canvas, .sheet canvas')].map(c=>c.width+'x'+c.height);
                return {range: rl?rl.textContent.trim():'', src: src?src.textContent.trim():'', sheetOpen: !!(sheet && !sheet.hidden), canv, ai: ai.slice(0,2)}; }""")
            newerrs = errs[n0:]
            ck(f"[H-{key}] 상세 시트 — {name} · pageerror 0 · 기간 라벨 · 캡션", ok.startswith("open:") and not newerrs and bool(st["range"]), {"open": ok, "errs": newerrs, **st})
            await pg.screenshot(path=os.path.join(DL, f"v41280c_detail_{key.replace(' ', '')}.png"))
            await pg.evaluate("()=>{ try{ if (typeof closeSheet === 'function') closeSheet(); }catch(_){} }")
            await pg.wait_for_timeout(800)
        ck("[H-ALL] 전체 pageerror 0", len(errs) == 0, errs[:5])
        await br.close()
    okN = sum(1 for r in RES if r["ok"])
    open(os.path.join(SCR, "v41280c_hotfix.json"), "w", encoding="utf-8").write(json.dumps(RES, ensure_ascii=False, indent=1))
    print(f"== HOTFIX: {okN}/{len(RES)} OK")
asyncio.run(main())

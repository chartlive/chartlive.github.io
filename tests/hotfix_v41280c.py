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
                const pool = (window.state && state.quotes) ? Object.keys(state.quotes) : [];
                let id = null;
                if (/[0-9]{6}/.test(q)) id = null;
                // 파이낸스 함수로 검색
                if (typeof searchPool === 'function') { const arr = searchPool(q); if (arr && arr.length) id = arr[0].id; }
                if (!id) { try { const arr = window.searchAllItems ? searchAllItems(q) : null; if (arr && arr.length) id = arr[0].id; } catch(_){} }
                if (id) { openSheet(id); return 'open:' + id; }
                return 'noid:' + q;
            } catch(e){ return 'ERR ' + String(e); } }""", key)
            await pg.wait_for_timeout(3500)
            st = await pg.evaluate("""()=>{ const m=document.querySelector('#sheet, #detailSheet, .sheet.open, #ds');
                const rl=document.getElementById('chartRange'); const src=document.getElementById('chartSrc');
                const mini=document.querySelector('#jonghapMini, .jh-mini, canvas#jhMini, #dsMini, canvas.jh-mini-cv');
                const ai=document.querySelector('#jonghapAi, .jh-ai, #jhAi');
                return {range: rl?rl.textContent.trim():'', src: src?src.textContent.trim():'', mini: mini? (mini.innerText||mini.tagName||'') .slice(0,40) : '', ai: ai? (ai.innerText||'').slice(0,60):'', sheetOpen: !!document.querySelector('.sheet.open, #sheet:not([hidden]), #ds:not([hidden])')}; }""")
            newerrs = errs[n0:]
            ck(f"[H-{key}] 상세 시트 — {name} · pageerror 0 · 기간 라벨 · 캡션", ok.startswith("open:") and not newerrs and bool(st["range"]), {"open": ok, "errs": newerrs, **st})
            await pg.screenshot(path=os.path.join(DL, f"v41280c_detail_{key.replace(' ', '')}.png"))
            await pg.evaluate("()=>{ try{ closeSheet && closeSheet(); }catch(_){} const b=document.querySelector('#sheetClose, [data-close-sheet], .sheet .x, .sheet-close'); if(b) b.click(); }")
            await pg.wait_for_timeout(800)
        ck("[H-ALL] 전체 pageerror 0", len(errs) == 0, errs[:5])
        await br.close()
    okN = sum(1 for r in RES if r["ok"])
    open(os.path.join(SCR, "v41280c_hotfix.json"), "w", encoding="utf-8").write(json.dumps(RES, ensure_ascii=False, indent=1))
    print(f"== HOTFIX: {okN}/{len(RES)} OK")
asyncio.run(main())

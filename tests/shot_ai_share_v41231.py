#!/usr/bin/env python3
"""v4.12.31 시안 캡처 — 종목 AI 종합 분석 공유 PNG에 📊 투자자별 매매동향 + 세부 다중 추세선 반영.

  로컬(실데이터)로 삼성전자(005930) · 이수페타시스(007660) AI 분석을 돌려
  capAiImage() 가 만든 2160px 공유 PNG 를 downloads/ 로 저장하고, 모달 화면도 캡처한다.
  (git commit/push 없음 — 사용자 컨펌용 시안)

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/shot_ai_share_v41231.py
"""
import asyncio
import base64
import functools
import http.server
import io
import json
import os
import socketserver
import threading
import time

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WS = os.path.abspath(os.path.join(ROOT, "..", ".."))
DL = os.path.join(WS, "downloads")
SHOTS = os.path.join(ROOT, "screenshots")
PORT = 8994
UA_M = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


STOCKS = [
    ("samsung", "삼성전자", "() => { selectTab('stk'); openSheet('samsung'); }",
     os.path.join(DL, "ai-share-with-investor-flow.png"),
     os.path.join(SHOTS, "v41231-local-ai-share-samsung.png"),
     os.path.join(SHOTS, "v41231-local-ai-chart-samsung.png")),
    ("isu", "이수페타시스",
     "() => { ensureKrItem('007660','이수페타시스','KOSDAQ',''); selectTab('stk'); openSheet('kr_007660'); }",
     os.path.join(DL, "ai-share-with-investor-flow-isu.png"),
     os.path.join(SHOTS, "v41231-local-ai-share-isu.png"),
     os.path.join(SHOTS, "v41231-local-ai-chart-isu.png")),
]


async def shoot(p, base, tag, label, setup_js, out_png, out_full, out_chart):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                              is_mobile=True, has_touch=True, locale="ko-KR", user_agent=UA_M)
    pg = await ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    await pg.goto(base, wait_until="load")
    await pg.wait_for_timeout(4000)
    await pg.evaluate(setup_js)
    await pg.wait_for_timeout(1500)
    await pg.evaluate("() => document.querySelector('#aiRun').click()")
    ok = False
    for _ in range(60):
        await pg.wait_for_timeout(1000)
        if await pg.evaluate("() => !!(typeof AI !== 'undefined' && AI.res && !AI.busy)"):
            ok = True
            break
    if not ok:
        print("  !! AI.res not ready:", await pg.evaluate("() => ({busy: (typeof AI!=='undefined'?AI.busy:null), out: (document.querySelector('#aiOut')||{}).innerText ? document.querySelector('#aiOut').innerText.slice(0,100) : '', err: (typeof state !== 'undefined' ? state.lastChartErr : '')})"))
    info = await pg.evaluate("""async () => {
      if (!(typeof AI !== 'undefined' && AI.res)) return { ok: false };
      try { await withTimeout(ensureStkFlow(AI.res.it), 4000, 'flow'); } catch (_) {}
      const t = AI.res.tech || {};
      const ser = (L) => L ? { i1: L.i1, i2: L.i2, k: +L.k.toFixed(2), span: L.span, broken: !!L.broken, breakI: L.breakI } : null;
      const flow = capFlowInfo(AI.res.it);
      return {
        ok: true, id: AI.res.it.id, name: nm(AI.res.it), overall: AI.res.overall,
        cap: aiTechCaption(t), count: aiTechLineCount(t),
        tech: { long: t.trendLong ? { hi: ser(t.trendLong.hi), lo: ser(t.trendLong.lo) } : null,
                mid: t.trendMid ? { hi: ser(t.trendMid.hi), lo: ser(t.trendMid.lo), useHi: t.trendMid.useHi, useLo: t.trendMid.useLo } : null,
                short: t.trendShort ? { hi: ser(t.trendShort.hi), lo: ser(t.trendShort.lo) } : null,
                key: t.trendKey ? { hi: ser(t.trendKey.hi), lo: ser(t.trendKey.lo) } : null },
        extra: (t.trendExtra || []).map((L) => ({ kind: L.kind, i1: L.i1, i2: L.i2, span: L.span, nT: L.nTouches, broken: !!L.broken, breakI: L.breakI })),
        flow: flow ? { status: flow.status, hold: flow.hold, last: flow.last, day5: flow.day5,
                       inv: flow.inv.map((x) => ({ k: x.k, label: x.label, val: x.val, streak: x.streak })) } : null,
        outTxt: (() => { const c = aiCoreComment(AI.res); return c.lines.map((l) => l.t); })(),
      };
    }""")
    print(f"[{tag}·{label}]", json.dumps(info, ensure_ascii=False)[:1800])
    if ok:
        res = await pg.evaluate("""() => { try { const o = capAiImage(); if (!o) return null;
          return { w: o.cv.width, h: o.cv.height, name: o.name, url: o.cv.toDataURL('image/png') }; } catch (e) { return { err: String(e) }; } }""")
        if res and res.get("url"):
            raw = base64.b64decode(res["url"].split(",", 1)[1])
            open(out_png, "wb").write(raw)
            im = Image.open(io.BytesIO(raw))
            print(f"  saved {out_png}  {im.size[0]}x{im.size[1]}  {len(raw)//1024}KB")
            im.save(out_full)
        else:
            print("  capAiImage failed:", res)
        # 모달의 AI 기술적 차트만 잘라 캡처 (화면 렌더 확인)
        try:
            await pg.evaluate("""() => { const out = document.querySelector('#aiOut'), sc = document.querySelector('#sheetScroll');
              const el = document.querySelector('#aiOut .ai-tech');
              const hd = document.querySelector('#sheetScroll .d-head');
              const hb = hd ? hd.getBoundingClientRect().bottom : 0;
              if (sc && el) sc.scrollTop = Math.max(0, sc.scrollTop + el.getBoundingClientRect().top - hb - 6);
              document.querySelectorAll('.w480-ci-toast,[id^="evb"],.evb,.w480-albanner,.w480-toasts').forEach(e => e.remove()); }""")
            await pg.wait_for_timeout(600)
            el = await pg.query_selector("#aiOut .ai-tech")
            if el:
                await el.screenshot(path=out_chart)
                print("  saved", out_chart)
        except Exception as e:
            print("  chart shot failed:", e)
    print("  pageerrors:", errs[:3])
    await ctx.close()
    await b.close()


async def main():
    os.makedirs(DL, exist_ok=True)
    httpd = serve(ROOT)
    base = f"http://127.0.0.1:{PORT}/index.html"
    async with async_playwright() as p:
        for sid, label, js, out_png, out_full, out_chart in STOCKS:
            await shoot(p, base, "local", label, js, out_png, out_full, out_chart)
    httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())

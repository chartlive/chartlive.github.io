#!/usr/bin/env python3
"""v4.12.38 · 실브라우저 Worker(chartlive-proxy) 호출 수 측정 — 폴링 다이어트 전/후 비교.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/measure_polling_v41238.py --tag before
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/measure_polling_v41238.py --tag after

  · PC Chrome(1440×900) 로 홈을 열고 65초 동안 발생한 chartlive-proxy.chartlive.workers.dev 요청을 센다.
  · 결과: screenshots/v41238-poll-{tag}.json (분당 환산·경로별 분포·4.12.38 여부)
"""
import argparse
import asyncio
import json
import os
import time
import urllib.parse

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA_PC = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
PROXY_HOST = "chartlive-proxy.chartlive.workers.dev"


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="now")
    ap.add_argument("--url", default="https://marketlive.kr/?cb=v41238-" + str(int(time.time())))
    ap.add_argument("--seconds", type=int, default=65)
    args = ap.parse_args()

    seen = []
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=True)
        ctx = await b.new_context(viewport={"width": 1440, "height": 900}, user_agent=UA_PC, locale="ko-KR")
        page = await ctx.new_page()
        page.on("request", lambda r: seen.append((time.time(), r.url)) if PROXY_HOST in r.url else None)

        t0 = time.time()
        await page.goto(args.url, wait_until="domcontentloaded", timeout=45000)
        await page.wait_for_timeout(4500)
        t_start = time.time()
        seen.clear()
        await page.wait_for_timeout(args.seconds * 1000)
        t_end = time.time()
        version = await page.evaluate("() => ({ app: (document.querySelector('script[src*=app]') || {}).src || '', title: document.title })")
        await b.close()

    dur = t_end - t_start
    rows = [u for (ts, u) in seen if t_start <= ts <= t_end]
    total = len(rows)
    per_min = round(total / dur * 60, 1)

    def bucket(u):
        p = urllib.parse.urlparse(u)
        path = p.path or "/"
        if path == "/proxy":
            q = urllib.parse.parse_qs(p.query)
            tgt = (q.get("url") or [""])[0]
            tp = urllib.parse.urlparse(tgt)
            host = tp.hostname or "?"
            return "proxy:" + host
        parts = path.split("/")
        if len(parts) > 2 and parts[1] in ("kis", "report", "ranking", "sectors", "coin", "prayer", "plaza"):
            return "/" + parts[1] + "/" + parts[2]
        return "/" + parts[1] if len(parts) > 1 else "/"

    dist = {}
    for u in rows:
        k = bucket(u)
        dist[k] = dist.get(k, 0) + 1
    dist = dict(sorted(dist.items(), key=lambda kv: -kv[1]))
    out = {
        "tag": args.tag, "url": args.url, "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "seconds": round(dur, 1), "total": total, "per_min": per_min,
        "version": version, "dist": dist,
    }
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "v41238-poll-%s.json" % args.tag)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())

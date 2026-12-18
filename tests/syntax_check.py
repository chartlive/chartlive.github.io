#!/usr/bin/env python3
"""빠른 문법 검사 — node 가 없는 환경에서 Chromium 으로 JS 를 파싱한다.

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/syntax_check.py
"""
import asyncio
import os
import sys

from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FILES = ["worker/index.js", "v480_widgets.js", "app.js"]


async def main():
    bad = 0
    async with async_playwright() as pw:
        br = await pw.chromium.launch()
        pg = await br.new_page()
        await pg.goto("about:blank")
        for rel in FILES:
            path = os.path.join(ROOT, rel)
            if not os.path.exists(path):
                continue
            src = open(path, encoding="utf-8").read()
            # 워커는 ES 모듈 — export default 를 떼고 함수 본문으로 감싸 파싱한다
            body = src.replace("export default", "const __default =")
            body = body.replace("import ", "// import ")
            err = await pg.evaluate(
                """(src) => { try { new Function(src); return ''; } catch (e) { return String(e && e.message || e); } }""",
                body,
            )
            print(("  OK  " if not err else "  !!  ") + rel + (("  -> " + err) if err else ""))
            if err:
                bad += 1
        await br.close()
    sys.exit(1 if bad else 0)


asyncio.run(main())

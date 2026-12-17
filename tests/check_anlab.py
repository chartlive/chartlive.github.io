"""안랩(053800) 상한가 표시 검증 — 네이버 등락 코드 1(UPPER_LIMIT) 부호 버그 회귀 테스트.

  python3 tests/check_anlab.py [url]
"""
import asyncio, json, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://chartlive.github.io/"

READ = """
() => {
  const rows = [...document.querySelectorAll('#list .row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim());
  const anlab = rows.find(t => t.includes('안랩')) || '';
  const q = (window.__ml && __ml.state && __ml.state.quotes && __ml.state.quotes['kx:053800']) || null;
  return { ver: (window.__ml && __ml.VERSION) || '', anlab, q };
}
"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  has_touch=True, is_mobile=True,
                                  user_agent="Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL, wait_until="load")
        await pg.wait_for_function("() => !!document.querySelector('#list .row')", timeout=20000)
        await pg.wait_for_timeout(600)
        # 검색 → 안랩
        await pg.evaluate("() => { document.querySelector('#searchBtn').click(); }")
        await pg.wait_for_timeout(300)
        await pg.fill('#searchInput', '안랩')
        await pg.wait_for_timeout(2500)
        rows = await pg.evaluate("() => [...document.querySelectorAll('#searchList .row, #slist .row, .srow')].map(r => r.innerText.replace(/\\s+/g,' ').trim())")
        print("search rows:", json.dumps(rows[:5], ensure_ascii=False))
        # 검색 결과 클릭
        clicked = await pg.evaluate("""() => {
          const el = [...document.querySelectorAll('*')].find(e => e.dataset && e.dataset.code === '053800');
          if (el) { el.click(); return true; }
          const r = [...document.querySelectorAll('.row')].find(e => e.innerText.includes('안랩'));
          if (r) { r.click(); return true; }
          return false;
        }""")
        print("clicked:", clicked)
        await pg.wait_for_timeout(3500)
        st = await pg.evaluate(READ)
        print(json.dumps(st, ensure_ascii=False, indent=1))
        sheet = await pg.evaluate("() => { const s=document.querySelector('#sheet'); return s && !s.hidden ? s.innerText.replace(/\\s+/g,' ').slice(0,300) : '(시트 닫힘)'; }")
        print("sheet:", sheet)
        print("pageerrors:", errs)
        await b.close()

asyncio.run(main())

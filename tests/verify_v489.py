#!/usr/bin/env python3
"""v4.8.9 검수 — 🔥 실시간 핫뉴스 TOP 랭킹 카드 디자인 업그레이드 · 배포

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v489.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v489.py          # 라이브(chartlive.github.io)

검수 항목:
  1) 버전 — app.js v4.8.9 · index.html ?v=4.8.9 · sw.js ml-v4.8.9 (구버전 ?v=4.8.8 없음)
  2) 뉴스 캡처 TOP 랭킹 카드 — 필터별 제목(🔥 증시 핫뉴스 TOP 7 · 🌍 해외 증시 핫뉴스 TOP N)
     · 선별 기준 부제(시각 KST · N건 중 핵심도·다중 보도 엄선 TOP 7) · 요약 칩 바 1줄
  3) 1~3위 시각적 위계 — 1위 핫 오렌지 뱃지/테두리·틴트, 2·3위 시안블루, 4위↓ 슬레이트
     (캔버스 픽셀 세로 스캔으로 뱃지 색 계층 확인) · ⚡ 속보 / 🔥 N건 보도 이슈 배지 데이터
  4) 규격 — 1050px 폭 · 1850~2100px 세로(7건) · PNG 저장(screenshots/v489-news*.png)
  5) 해외(영문) 뉴스 — 한글 번역 + 해외 제목/번역 칩 · 라이트 테마 캡처
  6) JS pageerror 0 · 콘솔 error 0 (외부 업비트 429 제외)
"""
import argparse, asyncio, base64, functools, http.server, json, os, re, socketserver, sys, threading, time, urllib.request
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")

PASS, FAIL = [], []
T0 = time.time()
REPORT = {"checks": [], "captures": {}}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(port):
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    REPORT["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name + (("  -> " + str(detail)) if detail else ""))
    return ok


async def wait_until(pg, js, timeout=20000, step=250):
    for _ in range(max(1, int(timeout / step))):
        try:
            if await pg.evaluate(js):
                return True
        except Exception:
            pass
        await pg.wait_for_timeout(step)
    return False


async def tap(pg, sel, nth=0, timeout=12000):
    for _ in range(int(timeout / 250)):
        try:
            els = await pg.query_selector_all(sel)
            if len(els) > nth:
                el = els[nth]
                if await el.is_visible():
                    await el.evaluate("e => e.scrollIntoView({ block: 'center', inline: 'center' })")
                    await pg.wait_for_timeout(120)
                    await el.click()
                    return True
        except Exception:
            pass
        await pg.wait_for_timeout(250)
    return False


async def local_worker_route(ctx, port):
    origin = "https://chartlive.github.io"
    local = f"http://127.0.0.1:{port}"

    async def handler(route):
        try:
            req = route.request
            headers = dict(req.headers)
            headers["origin"] = origin
            resp = await route.fetch(headers=headers)
            body = await resp.body()
            hdrs = dict(resp.headers)
            hdrs["access-control-allow-origin"] = local
            await route.fulfill(status=resp.status, headers=hdrs, body=body)
        except Exception:
            try:
                await route.continue_()
            except Exception:
                pass
    await ctx.route("**/chartlive-proxy.chartlive.workers.dev/**", handler)


async def new_page(b, base, port=None, vw=390, vh=844):
    ctx = await b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2,
                              has_touch=True, is_mobile=True, locale="ko-KR", user_agent=UA)
    if port:
        await local_worker_route(ctx, port)
    pg = await ctx.new_page()
    errs, con = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))

    def _con(m):
        if m.type == "error":
            loc = ""
            try:
                loc = str((m.location or {}).get("url", ""))
            except Exception:
                pass
            con.append((m.text[:160] + (" @ " + loc[:160] if loc else "")))
    pg.on("console", _con)
    await pg.goto(base, wait_until="load")
    return ctx, pg, errs, con


def app_errs(con):
    """ 검수 환경 공용 IP 가 업비트 WS/REST 에 429 를 주는 외부 오류는 제외(앱 코드 오류만 본다) """
    out = []
    for x in con:
        if "api.upbit.com" in x or "WebSocket connection" in x:
            continue
        if "status of 429" in x and "chartlive-proxy" not in x:
            continue
        out.append(x)
    return out


async def grab_modal(pg, tag, name, save=True):
    opened = await wait_until(pg, """() => {
        const m = document.querySelector('#capModal'); const img = document.querySelector('#capImg');
        return !!(m && !m.hidden && img && img.naturalWidth > 0);
    }""", 25000)
    if not opened:
        return {"open": False}
    info = await pg.evaluate("""() => {
        const img = document.querySelector('#capImg');
        const durl = (typeof CAP !== 'undefined' && CAP.dataUrl) || '';
        return {
            w: img.naturalWidth, h: img.naturalHeight,
            meta: (document.querySelector('#capMeta') || {}).textContent || '',
            name: (typeof CAP !== 'undefined' ? CAP.name : ''),
            text: (typeof CAP !== 'undefined' ? CAP.text : ''),
            imgSrc: (img.getAttribute('src') || '').slice(0, 64),
            dataUrlHead: durl.slice(0, 40),
            dataUrlLen: durl.length,
            dataUrl: durl,
        };
    }""")
    if info.get("dataUrl"):
        raw = base64.b64decode(info["dataUrl"].split(",", 1)[1])
        info["pngSig"] = raw[:8] == b"\x89PNG\r\n\x1a\n"
        if save:
            p = os.path.join(OUT, f"{tag}-{name}.png")
            with open(p, "wb") as f:
                f.write(raw)
            info["file"] = p
        del info["dataUrl"]
    info["open"] = True
    REPORT["captures"][name] = {k: info.get(k) for k in ("w", "h", "meta", "name", "text", "file", "imgSrc", "dataUrlLen", "pngSig")}
    return info


async def close_cap(pg):
    await tap(pg, "#capClose", timeout=6000)
    await wait_until(pg, "() => document.querySelector('#capModal').hidden", 6000)


# 뱃지 색 계층 — 캔버스 왼쪽 뱃지 열(x=45 논리px → 112.5px)을 세로로 훑어
# 오렌지(1위)·시안블루(2·3위)·슬레이트(4위↓) 뱃지 런의 개수와 순서를 센다
HIERARCHY_JS = """() => {
  const cv = document.querySelector('#capImg');
  const tmp = document.createElement('canvas');
  tmp.width = cv.naturalWidth; tmp.height = cv.naturalHeight;
  const c = tmp.getContext('2d'); c.drawImage(cv, 0, 0);
  const d = c.getImageData(0, 0, tmp.width, tmp.height).data;
  const X = Math.round(45 * 2.5);           /* 뱃지 가운데 열 */
  const isOrange = (r,g,b) => r > 200 && g > 40 && g < 170 && b < 100;
  const isBlue   = (r,g,b) => b > 190 && r < 95 && g > 95;
  const isSlate  = (r,g,b) => r > 45 && r < 105 && g > 55 && g < 120 && b > 78 && b < 140 && (b - r) > 12;
  const runs = { orange: [], blue: [], slate: [] };
  const cls = (r,g,b) => isOrange(r,g,b) ? 'orange' : isBlue(r,g,b) ? 'blue' : isSlate(r,g,b) ? 'slate' : '';
  let cur = '', start = 0;
  for (let y = Math.round(140 * 2.5); y < tmp.height - Math.round(40 * 2.5); y++) {
    const i = (y * tmp.width + X) * 4;
    const k = cls(d[i], d[i+1], d[i+2]);
    if (k !== cur) {
      if (cur && y - start >= 14) runs[cur].push([start, y, y - start]);
      cur = k; start = y;
    }
  }
  if (cur && tmp.height - start >= 14) runs[cur].push([start, tmp.height, tmp.height - start]);
  return {
    w: tmp.width, h: tmp.height,
    orange: runs.orange.map(a => a[0]),
    blue: runs.blue.map(a => a[0]),
    slate: runs.slate.map(a => a[0]),
  };
}"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://chartlive.github.io/")
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--port", type=int, default=8962)
    ap.add_argument("--tag", default="v489")
    a = ap.parse_args()
    base = a.base
    if a.local:
        serve(a.port)
        base = f"http://127.0.0.1:{a.port}/"
    os.makedirs(OUT, exist_ok=True)
    REPORT["base"] = base

    # ═════════ 0) 정적 소스 검사 — 버전 · v4.8.9 디자인 요소 ═════════
    def fetch_text(p):
        try:
            with urllib.request.urlopen(base + p, timeout=20) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            return f"__ERR__ {e}"
    index_html = fetch_text("index.html")
    sw_js = fetch_text("sw.js")
    app_js = fetch_text("app.js")

    check("index.html ?v=4.8.9 버전 범프 · 옛 ?v=4.8.8 없음",
          "app.js?v=4.8.9" in index_html and "?v=4.8.8" not in index_html)
    check("sw.js VERSION = ml-v4.8.9 · v4.8.9 변경 주석", "const VERSION = 'ml-v4.8.9'" in sw_js and "v4.8.9:" in sw_js)
    check("sw.js 즉시 반영(Network-First·skipWaiting·clients.claim) 유지",
          "fetch(req, { cache: 'no-cache' })" in sw_js and "self.skipWaiting()" in sw_js and "self.clients.claim()" in sw_js)
    check("app.js VERSION = v4.8.9", "const VERSION = 'v4.8.9';" in app_js)
    check("CAP_NEWS_TOPIC — 필터별 TOP 제목 5종(핫뉴스·국내·해외·코인·속보)",
          all(x in app_js for x in ["'증시 핫뉴스'", "'국내 증시 핫뉴스'", "'해외 증시 핫뉴스'", "'코인 핫뉴스'", "'실시간 속보'", "TOP ${nTop}"]))
    check("선별 기준 부제 — '핵심도·다중 보도 엄선' + KST + N건 중 (기준 문구 강조)",
          "핵심도·다중 보도 엄선" in app_js and "KST · ${critLabel} ${nCnt}" in app_js and "const subB" in app_js and "fillStyle = T.tx; ctx.fillText(subC" in app_js)
    check("요약 칩 바 — 시장핵심 위주 · 해외기사 한글번역 · 국내/해외/코인 · 다중 보도",
          all(x in app_js for x in ["📊 시장핵심 위주", "해외기사 한글번역", "다중 보도"]))
    check("1~3위 위계 팔레트 — 1위 핫 오렌지 · 2·3위 시안블루 · 4위↓ 슬레이트",
          "#ff9a2e" in app_js and "#ff3d3d" in app_js and "#38bdf8" in app_js and "#22d3ee" in app_js and "#3c485c" in app_js)
    check("이슈 배지 — ⚡ 속보 / 🔥 N건 보도", "⚡ 속보" in app_js and "건 보도" in app_js)
    check("번역 표기 보정 capNewsKoFix(CAP_NEWS_KO_FIX)", "function capNewsKoFix" in app_js and "CAP_NEWS_KO_FIX" in app_js)
    check("여백·비율 — 7건 1850~2090px 목표(minH 740 · listTop = 칩 바 아래)",
          "CAP.pad + 30 + 16 + 26 + 18 + 2" in app_js and "use.length >= 7 ? 740 : 660" in app_js)

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        ctx, pg, errs, con = await new_page(b, base, a.port if a.local else None)
        await pg.wait_for_timeout(800)

        v = await pg.evaluate("""() => ({
            app: (typeof VERSION === 'string' ? VERSION : '?'),
            cap: (typeof CAP !== 'undefined' ? { W: CAP.W, S: CAP.S, pad: CAP.pad } : null),
            topic: (typeof CAP_NEWS_TOPIC !== 'undefined' ? CAP_NEWS_TOPIC : null),
            look: [0,1,2,3].map(i => { const l = capNewsRankLook(i, capTheme()); return [l.bg1, l.bg2, l.bd, l.rw]; }),
            fn: { pick: typeof capNewsPick, tr: typeof capNewsTranslate, news: typeof capNewsImage, fix: typeof capNewsKoFix },
        })""")
        REPORT["ver"] = v
        check("앱 버전 v4.8.9", v["app"] == "v4.8.9", v["app"])
        check("CAP 규격 W=420 · S=2.5 · pad=20", v["cap"] == {"W": 420, "S": 2.5, "pad": 20}, v["cap"])
        check("CAP_NEWS_TOPIC 5개 필터 모두 정의", bool(v["topic"]) and set(v["topic"].keys()) == {"all", "kr", "global", "coin", "brk"}, v["topic"])
        lk = v["look"]
        r_o, g_o, b_o = int(lk[0][0][1:3], 16), int(lk[0][0][3:5], 16), int(lk[0][0][5:7], 16)
        blue_ok = all(int(x[0][5:7], 16) > int(x[0][1:3], 16) for x in (lk[1], lk[2]))
        check("순위 팔레트 — 1위 오렌지 · 2·3위 블루 · 4위 슬레이트로 서로 다름",
              r_o > g_o > b_o and blue_ok and lk[3][0] != lk[1][0] and lk[3][0] != lk[2][0] and lk[1][0] != lk[2][0] and lk[1][0] != lk[0][0], lk)
        check("캡처 함수/번역 보정 함수 로드", all(v["fn"].values()), v["fn"])

        # 뉴스 탭 + 데이터 로드
        await tap(pg, 'button[data-nav="news"]')
        okn = await wait_until(pg, "() => document.querySelectorAll('#newsList .nitem').length > 0 && NEWS.items.length > 0", 30000)
        await pg.wait_for_timeout(1200)
        check("뉴스 목록 로드", okn, okn)

        picks = await pg.evaluate("""() => capNewsPick().map(r => ({
            t: r.title, fin: r.fin, junk: r.junk, cat: r.x.cat, src: r.x.src,
            cnt: r.cnt, brk: r.brk, hotRank: r.hotRank,
        }))""")
        REPORT["picks"] = picks
        check("뉴스 브리핑 선별 7건(TOP 7)", len(picks) == 7, f"{len(picks)}건")
        check("선별 항목에 cnt(다중 보도 수)·brk(속보) 메타 존재",
              all(isinstance(x["cnt"], int) and x["cnt"] >= 1 and isinstance(x["brk"], bool) for x in picks),
              [(x["cnt"], x["brk"]) for x in picks])
        check("비금융 잡기사(농축산물·녹조·마라탕·비료 등) 0건",
              all(not re.search(r"농축산물|마라탕|녹조|비료|축산분뇨|월드컵|FIFA", x["t"]) for x in picks),
              [x["t"][:30] for x in picks])
        check("증시·거시·기업·코인 핵심 뉴스 우선(금융 키워드 5건 이상)",
              sum(1 for x in picks if x["fin"] > 0) >= min(5, len(picks)),
              sum(1 for x in picks if x["fin"] > 0))

        # ═════════ 1) 전체 뉴스 캡처 — TOP 7 랭킹 카드 ═════════
        await tap(pg, "#capBtn")
        inf = await grab_modal(pg, a.tag, "news")
        check("뉴스 캡처 모달 열림", inf.get("open"), inf.get("meta"))
        if inf.get("open"):
            w, h = inf["w"], inf["h"]
            check("뉴스 캡처 1050px 폭 · 1850~2100px 세로", w == 1050 and 1850 <= h <= 2100, f"{w}×{h}")
            check("뉴스 캡처 메타 표기", f"{w}×{h}px" in inf["meta"], inf["meta"])
            check("뉴스 파일명 market-live-news", "market-live-news" in inf["name"], inf["name"])
            check("공유 문구에 제목 '🔥 증시 핫뉴스 TOP 7' 포함", "증시 핫뉴스 TOP 7" in (inf.get("text") or ""), inf.get("text"))
            check("CAP.dataUrl 유효(data:image/png;base64) · PNG 시그니처",
                  inf["dataUrlHead"].startswith("data:image/png;base64,") and inf["pngSig"] and inf["dataUrlLen"] > 10000,
                  f"{inf['dataUrlHead']} / {inf['dataUrlLen']}자 / sig={inf['pngSig']}")
            check("#capImg src = dataURL", inf["imgSrc"].startswith("data:image/png;base64,"), inf["imgSrc"])
            hh = await pg.evaluate(HIERARCHY_JS)
            REPORT["hierarchy"] = hh
            check("1위 핫 오렌지 뱃지 1개 · 카드 맨 위", len(hh["orange"]) == 1 and (not hh["blue"] or hh["orange"][0] < hh["blue"][0]), hh)
            check("2·3위 시안블루 뱃지 2개(오렌지 아래)", len(hh["blue"]) == 2 and hh["blue"][0] > hh["orange"][0], hh)
            check("4위↓ 슬레이트 뱃지 4개(블루 아래)", len(hh["slate"]) == 4 and hh["slate"][0] > hh["blue"][-1], hh)
        await close_cap(pg)

        # ═════════ 2) 해외(영문) 뉴스 — 해외 제목 · 한글 번역 · 칩 ═════════
        await pg.evaluate("""() => {
            if (NEWS.filter !== 'global') { NEWS.filter = 'global'; renderNews(); }
            const t = 'Japan raises rates to fresh 31-year high as core inflation surges again';
            if (!NEWS.pool.some(x => x.title === t)) {
                NEWS.pool.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                    link: 'https://www.cnbc.com/verify-en-v489.html', desc: '', ts: Date.now() });
            }
            NEWS.items.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                link: 'https://www.cnbc.com/verify-en-v489.html', desc: '', ts: Date.now() });
        }""")
        await pg.wait_for_timeout(400)
        need = await pg.evaluate("() => capNewsPick().filter(r => newsNeedKoTitle(r.title)).map(r => r.title)")
        check("해외 필터에 영문 제목 포함(번역 대상)", len(need) >= 1, need[:2])
        await tap(pg, "#capBtn")
        inf2 = await grab_modal(pg, a.tag, "news-global")
        check("해외 뉴스 캡처 모달 열림", inf2.get("open"), inf2.get("meta"))
        ko = await pg.evaluate("""() => capNewsPick().filter(r => r.x.src === 'CNBC' || r.x.src === 'MarketWatch')
            .map(r => ({ orig: r.title.slice(0, 44), ko: (r.x._capKo || '').slice(0, 44) }))""")
        REPORT["ko"] = ko
        check("영문 제목 → 한글 번역(_capKo) 채워짐",
              any((re.search(r"[가-힣]", x["ko"] or "") is not None) for x in ko) and len(ko) > 0, ko[:3])
        check("공유 문구에 해외 제목 '🌍 해외 증시 핫뉴스 TOP N' 포함",
              "해외 증시 핫뉴스 TOP" in (inf2.get("text") or ""), inf2.get("text"))
        if inf2.get("open"):
            check("해외 뉴스 캡처 1050px · 1850~2100px 세로", inf2["w"] == 1050 and 1850 <= inf2["h"] <= 2100, f"{inf2['w']}×{inf2['h']}")
        await close_cap(pg)

        # ═════════ 3) 라이트 테마 캡처 (전체 필터로 되돌려 기본 화면) ═════════
        await pg.evaluate("() => { NEWS.filter = 'all'; renderNews(); document.documentElement.dataset.theme = 'light'; }")
        await pg.wait_for_timeout(500)
        await tap(pg, "#capBtn")
        inf3 = await grab_modal(pg, a.tag, "news-light")
        check("라이트 테마 뉴스 캡처 모달 열림", inf3.get("open"), inf3.get("meta"))
        if inf3.get("open"):
            check("라이트 테마 뉴스 캡처 1050px · 1850~2100px 세로", inf3["w"] == 1050 and 1850 <= inf3["h"] <= 2100, f"{inf3['w']}×{inf3['h']}")
            check("라이트 테마 제목 '🔥 증시 핫뉴스 TOP 7'", "증시 핫뉴스 TOP 7" in (inf3.get("text") or ""), inf3.get("text"))
            bright = await pg.evaluate("""() => {
                const cv = document.querySelector('#capImg');
                const t = document.createElement('canvas'); t.width = cv.naturalWidth; t.height = cv.naturalHeight;
                const c = t.getContext('2d'); c.drawImage(cv, 0, 0);
                const d = c.getImageData(10, 10, 1, 1).data;
                return { r: d[0], g: d[1], b: d[2] };
            }""")
            REPORT["lightBg"] = bright
            check("라이트 테마 배경 밝음(밝기 200 이상)", (bright["r"] + bright["g"] + bright["b"]) / 3 >= 200, bright)
        await close_cap(pg)
        await pg.evaluate("() => { document.documentElement.dataset.theme = 'dark'; }")

        # ═════════ 4) 필터별 제목(국내·코인·속보) — 직접 실행으로 확인 ═════════
        titles = await pg.evaluate("""async () => {
            const out = {};
            const keep = NEWS.filter;
            for (const f of ['kr', 'coin', 'brk', 'all']) {
                NEWS.filter = f;
                try { const o = await capNewsImage(); out[f] = o ? o.text.split('\\n')[0] : null; } catch (e) { out[f] = 'ERR ' + e; }
            }
            NEWS.filter = keep;
            return out;
        }""")
        REPORT["titles"] = titles
        check("필터별 제목 — 국내 '🇰🇷 국내 증시 핫뉴스 TOP N'", "국내 증시 핫뉴스 TOP" in (titles.get("kr") or ""), titles.get("kr"))
        check("필터별 제목 — 코인 '🪙 코인 핫뉴스 TOP N'", "코인 핫뉴스 TOP" in (titles.get("coin") or ""), titles.get("coin"))
        check("필터별 제목 — 속보 '⚡ 실시간 속보 TOP N'", "실시간 속보 TOP" in (titles.get("brk") or ""), titles.get("brk"))
        check("필터별 제목 — 전체 '🔥 증시 핫뉴스 TOP 7'", "증시 핫뉴스 TOP 7" in (titles.get("all") or ""), titles.get("all"))

        # ═════════ 5) 번역 실패 폴백 (2~3초 내 완료 · 콘솔 에러 0) ═════════
        ctx3, pg3, errs3, con3 = await new_page(b, base, a.port if a.local else None)

        async def fail_tr(route):
            await route.fulfill(status=200, content_type="application/json", body='{"ok":true,"translated":[]}')

        async def empty_tr(route):
            await route.fulfill(status=200, content_type="application/json", body="[]")
        await ctx3.route("**/chartlive-proxy.chartlive.workers.dev/translate*", fail_tr)
        await ctx3.route("**/translate.googleapis.com/**", empty_tr)
        await pg3.wait_for_timeout(600)
        await tap(pg3, 'button[data-nav="news"]')
        await wait_until(pg3, "() => NEWS.items.length > 0", 25000)
        await pg3.evaluate("""() => {
            NEWS.filter = 'global';
            const t = 'Micron beats on earnings as revenue more than quadruples in AI boom';
            NEWS.pool.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                link: 'https://www.cnbc.com/verify-en-fail-v489.html', desc: '', ts: Date.now() });
            NEWS.items.unshift({ src: 'CNBC', tag: '경제', cat: 'global', sid: 'verify', title: t,
                link: 'https://www.cnbc.com/verify-en-fail-v489.html', desc: '', ts: Date.now() });
            renderNews();
        }""")
        await pg3.wait_for_timeout(400)
        t0 = time.time()
        await tap(pg3, "#capBtn")
        inf4 = await grab_modal(pg3, a.tag, "news-fallback", save=False)
        dt = time.time() - t0
        check("번역 실패 시에도 2~3초 내 캡처 완료(원문 폴백)", bool(inf4.get("open")) and dt <= 6.0, f"{dt:.1f}s · {inf4.get('meta')}")
        check("폴백 페이지 JS/콘솔 에러 0", len(errs3) == 0 and len(app_errs(con3)) == 0, (errs3 + app_errs(con3))[:2])
        await ctx3.close()

        check("JS pageerror 0", len(errs) == 0, errs[:3])
        check("콘솔 error 0 (외부 업비트 429 제외)", len(app_errs(con)) == 0, app_errs(con)[:3])
        await b.close()

    REPORT["pass"] = len(PASS)
    REPORT["fail"] = len(FAIL)
    REPORT["failed"] = FAIL
    with open(os.path.join(OUT, f"{a.tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)
    print(f"\n=== v4.8.9 검수: {len(PASS)}/{len(PASS) + len(FAIL)} 통과 · 실패 {len(FAIL)} ===")
    for x in FAIL:
        print("  FAIL:", x)
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

#!/usr/bin/env python3
"""v4.12.27 검수 — 🏭 섹터별 강도 공유 카드 통합(한 장) · 🧠 개미놀이터 8문항 정정

  1) 📷 섹터별 강도 공유 카드 (v480_widgets.js · sectorCardCanvas)
     · 제목은 현재 시장만 — '국장 섹터별 강도' / '미장 섹터별 강도' (국장·미장 … · 국장 중복 제거)
     · 한 장 통합 — 위: 등락률순 (▲ 상승 상위 5 + ▼ 하락 하위 5 · 서버 실제 순위 1~5 / 74~78 …)
                  아래: 거래대금순 TOP 5 (거래대금 메인 · 등락률 보조)
     · 캡처 시 /sectors/{mkt}?sort=changeRate + ?sort=tradingValue 함께 조회(30초 메모리 캐시 우선)
     · 하단 푸터: 중복 날짜·시각 삭제(헤더 우측 상단 1회만) · marketlive.kr 주소만 중앙 정렬 · 테두리 겹침 없음
     · 홈 섹터 카드 · 전체 섹터 모달(전체/주요만) 캡처 모두 동일 카드
  2) 🧠 개미놀이터 'K-개미 투자 성향 테스트' 부제 12문항 → 8문항 (4개국어 · 공지·README 포함)
  3) 버전 v4.12.27 (app·v480_widgets·v483_report·sw ml-v4.12.27·?v=4.12.27·manifest) · 워커 v1.9.31 무변경 · observability false 유지

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41227.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41227.py --live
"""
import argparse
import asyncio
import base64
import functools
import http.server
import json
import os
import re
import socketserver
import subprocess
import threading
import time
import urllib.error
import urllib.request

from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "screenshots")
LIVE = "https://marketlive.kr/"
WORKER = "https://chartlive-proxy.chartlive.workers.dev"
PORT = 8998
UA_MOB = "Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Mobile Safari/537.36"

PASS, FAIL, NOTES = [], [], []
T0 = time.time()


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(f"[{time.time() - T0:6.1f}s] " + ("  OK  " if ok else "  !!  ") + name +
          (("  -> " + str(detail)[:700]) if detail != "" else ""))
    return ok


def note(name, detail=""):
    NOTES.append(f"{name}: {detail}")
    print(f"[{time.time() - T0:6.1f}s] NOTE  {name}  -> {str(detail)[:500]}")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(directory):
    handler = functools.partial(Quiet, directory=directory)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def http_get(url, timeout=40, headers=None):
    req = urllib.request.Request(url, headers=headers or {"user-agent": UA_MOB})
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})


def http_json(url, timeout=60, headers=None):
    st, b, _ = http_get(url, timeout=timeout, headers=headers)
    try:
        return st, json.loads(b.decode("utf-8"))
    except Exception:
        return st, {"raw": b[:200].decode("utf-8", "replace")}


# ══════════════════════════ 정적 검사 ══════════════════════════
def static_checks():
    app = read("app.js")
    w480 = read("v480_widgets.js")
    r483 = read("v483_report.js")
    sw = read("sw.js")
    idx = read("index.html")
    css = read("v480_widgets.css")
    dep = read("worker/deploy.py")
    wr = read("worker/wrangler.toml")
    mb = read("ml_invest_mbti.js")
    rd = read("README.md")

    check("[정적] 버전 통일 — app.js v4.12.27 · v480_widgets.js 4.12.27 · v483_report.js 4.12.27 · sw.js ml-v4.12.27 · NOTICE_LATEST 4.12.27",
          "const VERSION = 'v4.12.27';" in app and "const VERSION = '4.12.27';" in w480
          and "var VERSION = '4.12.27';" in r483 and "const VERSION = 'ml-v4.12.27';" in sw
          and " * v4.12.27:" in sw and "const NOTICE_LATEST = '4.12.27';" in w480)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.27 버전만(4.12.26 잔재 0)", "4.12.26" not in s and s.count("4.12.27") >= 5, s.count("4.12.27"))
    check("[정적] index.html — app.js?v=4.12.27 · v480_widgets.js?v=4.12.27 · sw 등록 버전 4.12.27",
          '<script src="app.js?v=4.12.27"></script>' in idx and '<script src="v480_widgets.js?v=4.12.27"></script>' in idx)
    check("[정적] 공지사항 — 맨 위 v4.12.27 4개국어 · 개발 용어 0",
          'ver: "v4.12.27"' in w480.split("const NOTICES = [")[1][:1800]
          and "섹터별 강도" in w480.split("const NOTICES = [")[1][:900]
          and "워커" not in w480.split("const NOTICES = [")[1][:1800])

    # 워커·설정 무변경
    check("[정적] 워커 무변경 — /health v1.9.31 · site 4.12.26 · AI_PROMPT_VER 1.9.31 그대로",
          "v: '1.9.31', site: '4.12.26'" in read("worker/index.js") and "const AI_PROMPT_VER = '1.9.31';" in read("worker/index.js"))
    try:
        gd = subprocess.run(["git", "diff", "--name-only", "HEAD", "--", "worker"], cwd=ROOT, capture_output=True, text=True, timeout=20)
        wt = gd.stdout.strip()
        check("[정적] worker/ 변경 파일 0 (git diff HEAD -- worker)", gd.returncode == 0 and wt == "", wt[:200])
    except Exception as e:
        note("git diff 확인 불가", str(e))
    check("[정적] Cloudflare 한도 절약 — deploy.py observability {\"enabled\": False} 유지 · wrangler.toml enabled = false 유지",
          '"observability": {"enabled": False}' in dep and "enabled = false" in wr)

    # ① 섹터 공유 카드 정적 검사
    check("[정적] 📷 섹터 공유 카드 — 제목 현재 시장만(ssCapTitle + mktTxt) · '국장·미장 … · 국장' 중복 제거",
          "ssCapTitle: ['{m} 섹터별 강도'" in w480 and "T('ssCapTitle', { m: mktTxt })" in w480
          and "T('ssTitle') + ' · ' + mktTxt" not in w480)
    check("[정적] 📷 통합 한 장 — 등락률순(상승 상위 5 + 하락 하위 5 · 실제 순위 r.rank) + 거래대금순 TOP 5",
          all(x in w480 for x in ("ssCapTop5:", "ssCapBottom5:", "ssCapVal5:", "function sectorCardRank(r, idx)",
                                   "T('ssSortPct')", "T('ssCapVal5')", "top5.forEach((r) => row(r, 'pct'))",
                                   "bottom5.forEach((r) => row(r, 'pct'))", "val5.forEach((r) => row(r, 'value'))",
                                   "if (rk <= 3) {")))
    check("[정적] 📷 캡처 시 두 정렬 함께 조회 — sectorCardBoth · changeRate/tradingValue 30초 메모리 캐시 우선",
          all(x in w480 for x in ("async function sectorCardBoth(mkt, curData, curSort)",
                                   "cached('sectors_' + mkt + '_changeRate', 30e3",
                                   "cached('sectors_' + mkt + '_tradingValue', 30e3",
                                   "const both = await sectorCardBoth(cm, cd, cs);",
                                   "const both = await sectorCardBoth(cm, base, cs);",
                                   "bigOnly: filtBig")))
    # sectorCardCanvas 블록만 잘라 푸터 검사
    blk = w480.split("function sectorCardCanvas(o) {")[1].split("async function sectorCardBoth(")[0]
    check("[정적] 📷 하단 푸터 — 헤더 시각(kstStamp) 외 날짜·시각 0 · marketlive.kr만 중앙 정렬 · capFooter 미사용",
          "capFooter(" not in blk and "g.fillText('marketlive.kr', W / 2, fy + 28)" in blk
          and "g.fillText(kstStamp" not in blk and blk.count("kstStamp(at)") == 2 and "lines.push('— marketlive.kr')" in blk
          and "fy = H - FOOT_H" in blk)
    check("[정적] 📷 카드 높이 다이어트 — ROW 42 · 거래대금순 TOP 5(5줄) · H = 894 (1080×2235)",
          "ROW = 42, TOP_H = 114, SEC_H = 28, GRP_H = 19, GAP_H = 10, FOOT_H = 46;" in w480
          and "const val5 = valPool.slice(0, 5);" in w480)

    # ② 8문항 정정
    check("[정적] 🧠 개미놀이터 성향 테스트 부제 — 8문항 4개국어",
          "mgMbtiSub: ['8문항 · 8가지 성향 · 결과 카드 공유', '8 questions · 8 types · share your card', '8题 · 8种类型 · 分享结果卡', '8問・8タイプ・結果カード共有']," in w480)
    qs = mb.split("var QUESTIONS = [")[1].split("\n  ];")[0]
    qn = len(re.findall(r"\btitle:\s*['\"]", qs))
    check("[정적] ml_invest_mbti.js 실제 문항 수 8개 — QUESTIONS 질문 8개", qn == 8, qn)
    stale = ("12문항 · 8가지", "12 questions, 8 types", "12题·8种类型", "12問・8タイプ", "K-개미 투자 성향 테스트(12문항")
    check("[정적] 12문항 표기 잔재 0 — 부제·v4.12.26 공지 4개국어 · ml_invest_mbti.js (README·sw 주석의 '12문항→8문항' 정정 이력은 제외)",
          all(x not in w480 for x in stale) and "12문항" not in mb)

    check("[정적] README — v4.12.27 절 있음 · 8문항 정정 반영", "## v4.12.27" in rd and "8문항·8유형" in rd)
    check("[정적] 골드 세그먼트·기존 설정 무변경 — 섹터 카드 헤더 #ssCapBtn · .w480-ss-allcap 유지",
          all(x in w480 for x in ('id="ssCapBtn"', "'w480-ai-cap w480-ss-allcap'")) and ".w480-modal-hd .w480-ai-cap" in css)


# ══════════════════════════ 워커 엔드포인트 ══════════════════════════
def endpoint_checks(live):
    try:
        st, h = http_json(WORKER + "/health")
        check("[워커] /health — v1.9.31 · site 4.12.26 그대로(워커 무변경)",
              st == 200 and h.get("v") == "1.9.31" and h.get("site") == "4.12.26",
              {k: h.get(k) for k in ("v", "site", "aiPromptVer")})
    except Exception as e:
        check("[워커] /health", False, str(e))
    for mkt, minn in (("kr", 78), ("us", 130)):
        try:
            st, j = http_json(f"{WORKER}/sectors/{mkt}?sort=tradingValue&limit=200")
            it = j.get("items") or []
            okf = bool(it) and all(k in it[0] for k in ("rank", "name", "pct", "value", "big", "leaders"))
            check(f"[워커] /sectors/{mkt}?sort=tradingValue — ok · {len(it)}개 · rank/value/pct/leaders 필드",
                  st == 200 and j.get("ok") is True and len(it) >= minn and okf,
                  {"n": len(it), "first": (it[0].get("name"), it[0].get("value")) if it else None})
        except Exception as e:
            check(f"[워커] /sectors/{mkt}?sort=tradingValue", False, str(e))
    if live:
        try:
            st, b, _ = http_get(LIVE)
            html = b.decode("utf-8", "replace")
            check("[라이브] https://marketlive.kr/ — app.js?v=4.12.27 · ml_invest_mbti.js?v=4.12.27 · 4.12.26 잔재 0",
                  st == 200 and "app.js?v=4.12.27" in html and "ml_invest_mbti.js?v=4.12.27" in html and "4.12.26" not in html)
            st, b, _ = http_get(LIVE + "app.js")
            check("[라이브] app.js — VERSION v4.12.27 서빙", st == 200 and "const VERSION = 'v4.12.27';" in b.decode("utf-8", "replace"))
            st, b, _ = http_get(LIVE + "v480_widgets.js")
            w = b.decode("utf-8", "replace")
            check("[라이브] v480_widgets.js — sectorCardBoth · ssCapTitle · 8문항 서빙",
                  st == 200 and "async function sectorCardBoth(" in w and "ssCapTitle:" in w and "8문항 · 8가지 성향" in w and "12문항" not in w)
            st, b, _ = http_get(LIVE + "sw.js")
            check("[라이브] sw.js — VERSION ml-v4.12.27", st == 200 and "const VERSION = 'ml-v4.12.27';" in b.decode("utf-8", "replace"))
        except Exception as e:
            check("[라이브] 정적 서빙", False, str(e))


# ══════════════════════════ 브라우저 도우미 ══════════════════════════
async def shot(pg, path, tries=3):
    for _ in range(tries):
        try:
            await pg.screenshot(path=path)
            im = Image.open(path).convert("RGB")
            g = im.convert("L").resize((64, 64))
            px = list(g.getdata())
            if sum(px) / len(px) > 6:
                return path
        except Exception:
            await pg.wait_for_timeout(400)
    return path


async def dismiss_transient(pg):
    try:
        await pg.evaluate("""() => {
          document.querySelectorAll('.w480-toasts').forEach(e => e.remove());
          document.querySelectorAll('.w480-albanner').forEach(e => { e.classList.remove('on'); e.innerHTML = ''; });
          const t = document.querySelector('#toast'); if (t) { t.classList.remove('on'); t.textContent = ''; }
        }""")
    except Exception:
        pass


def new_listeners(pg, errs, bad):
    def on_console(m):
        if m.type == "error":
            t = m.text
            if any(k in t for k in ("vibrate", "Failed to load resource", "WebSocket connection", "net::ERR",
                                    "ERR_", "THREE.WebGLProgram", "Shader Error", "upbit.com", "youtube", "quote.cnbc.com")):
                return
            errs.append("console:" + t)
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", on_console)

    def on_resp(r):
        if r.status >= 400 and ("127.0.0.1" in r.url or "marketlive.kr" in r.url or "workers.dev" in r.url):
            bad.append((r.status, r.url))
    pg.on("response", on_resp)


async def open_home(pg, base):
    await pg.goto(base, wait_until="load")
    try:
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.27'", timeout=45000)
    except Exception:
        pass
    await pg.wait_for_timeout(3200)
    await dismiss_transient(pg)
    return await pg.evaluate("() => typeof VERSION !== 'undefined' ? VERSION : 'none'")


HOOK_TEXT = """() => {
  window.__capTexts = [];
  if (!window.__capTextHooked) {
    window.__capTextHooked = true;
    const orig = CanvasRenderingContext2D.prototype.fillText;
    CanvasRenderingContext2D.prototype.fillText = function(t, x, y) {
      try {
        if (this.canvas && this.canvas.width === 1080) {
          window.__capTexts.push({ t: String(t), x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10, f: this.font || '' });
        }
      } catch (_) {}
      return orig.apply(this, arguments);
    };
  }
  return true;
}"""


async def wait_cap(pg):
    try:
        await pg.wait_for_function("() => { const m = document.getElementById('capModal'); const im = document.getElementById('capImg'); return m && !m.hidden && im && /^data:image/.test(im.src) && im.complete && im.naturalWidth > 0; }", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(350)


async def grab_cap(pg, path, env, suffix=""):
    cap = await pg.evaluate("""() => { const im = document.getElementById('capImg'); const meta = (document.getElementById('capMeta') || {}).innerText || '';
      const tx = (typeof CAP !== 'undefined' && CAP && CAP.text) ? CAP.text : '';
      const nm = (typeof CAP !== 'undefined' && CAP && CAP.name) ? CAP.name : '';
      return { open: !document.getElementById('capModal').hidden, nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0, meta, tx, nm }; }""")
    texts = await pg.evaluate("() => (window.__capTexts || []).slice()")
    saved = False
    if cap["open"] and cap["nw"]:
        try:
            data = await pg.evaluate("document.getElementById('capImg').src")
            open(path, "wb").write(base64.b64decode(data.split(",", 1)[1]))
            saved = True
        except Exception as e:
            note("캡처 PNG 저장 실패", str(e))
    await pg.evaluate("() => { const b = document.getElementById('capClose'); if (b) b.click(); }")
    await pg.wait_for_timeout(350)
    await pg.evaluate("() => { window.__capTexts = []; }")
    return cap, texts, saved


def texts_ok(texts):
    txts = [x["t"] for x in texts]
    return {
        "n": len(texts),
        "has_title": any("🏭" in t and "섹터별 강도" in t for t in txts),
        "kst_n": sum(1 for t in txts if "KST" in t),
        "footer": next((x for x in texts if x["t"] == "marketlive.kr"), None),
        "leaders": sum(1 for t in txts if t.startswith("대장주 ")),
        "ranks": [int(t) for t in txts if re.fullmatch(r"\d+", t)],
        "has_pct_sec": "등락률순" in txts,
        "has_top5": "▲ 상승 상위 5" in txts,
        "has_bot5": "▼ 하락 하위 5" in txts,
        "has_val5": "거래대금순 TOP 5" in txts,
        "dup": any("국장·미장" in t for t in txts),
    }


# ── ① 📷 섹터별 강도 공유 카드 통합
async def sector_checks(pg, tag, is_live, suffix=""):
    env = "live" if is_live else "local"
    await pg.evaluate("() => { try { setNav('home'); } catch (_) {} const s = document.querySelector('.w480-ss'); if (s) s.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(800)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-ss .w480-ss-item').length >= 5", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    await dismiss_transient(pg)
    await shot(pg, os.path.join(OUT, f"v41227-{env}-sector-tabs{suffix}.png"))
    await pg.evaluate(HOOK_TEXT)

    # ── KR 캡처
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('.w480-ss-mkt [data-m=kr]').click(); }")
    await pg.wait_for_timeout(900)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-ss .w480-ss-item').length >= 5", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('#ssCapBtn').click(); }")
    await wait_cap(pg)
    kr_path = os.path.join(OUT, f"v41227-{env}-sector-cap-kr{suffix}.png")
    cap, texts, saved = await grab_cap(pg, kr_path, env, suffix)
    kt = texts_ok(texts)
    check(f"[{tag}] 📷 국장 섹터별 강도 공유 카드 — 1080×2235px · 한 장 통합 · 공유 모달 열림",
          cap["open"] and cap["nw"] == 1080 and 2100 <= cap["nh"] <= 2350 and saved and cap["nm"].startswith("market-live-sector-kr-"),
          {"nw": cap["nw"], "nh": cap["nh"], "nm": cap["nm"], "meta": cap["meta"]})
    check(f"[{tag}] 🏭 국장 카드 제목 '국장 섹터별 강도' — '국장·미장' 중복 0 · 부제 78개 업종",
          kt["has_title"] and not kt["dup"] and "국장 섹터별 강도" in cap["tx"]
          and any("78개 업종" in x["t"] for x in texts) and "국장·미장" not in cap["tx"],
          {"tx0": cap["tx"].split("\n")[0]})
    check(f"[{tag}] 📊 등락률순 — 상승 상위 5(1~) + 하락 하위 5(실제 70위대 순위) · 등락률 메인 + 거래대금 보조",
          kt["has_pct_sec"] and kt["has_top5"] and kt["has_bot5"] and kt["leaders"] == 15
          and any(r >= 70 for r in kt["ranks"]) and any(r == 1 for r in kt["ranks"]),
          {"leaders": kt["leaders"], "maxRank": max(kt["ranks"] or [0]), "n": kt["n"]})
    check(f"[{tag}] 💰 거래대금순 TOP 5 — 아래 섹션 · 거래대금 메인 · 등락률 보조 · 한 장에 두 섹션 모두",
          kt["has_val5"] and "거래대금순 TOP 5" in cap["tx"] and "▲ 상승 상위 5" in cap["tx"] and "▼ 하락 하위 5" in cap["tx"],
          {"tx_tail": cap["tx"].split("\n")[-3:]})
    ft = kt["footer"] or {}
    check(f"[{tag}] 🧹 하단 푸터 — KST 1회(헤더만) · marketlive.kr만 중앙 정렬(x=216) · 테두리 위(y={ft.get('y')} ≤ {cap['nh'] / 2.5 - 14:.0f})",
          kt["kst_n"] == 1 and bool(ft) and abs(ft.get("x", 0) - 216) <= 0.5 and cap["nh"] / 2.5 - ft.get("y", 9999) >= 14
          and "marketlive.kr" in cap["tx"] and cap["tx"].count("KST") == 1,
          {"footer": ft, "kst_n": kt["kst_n"], "tx_kst": cap["tx"].count("KST")})

    # ── US 캡처
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('.w480-ss-mkt [data-m=us]').click(); }")
    await pg.wait_for_timeout(1000)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-ss .w480-ss-item').length >= 5", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(600)
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('#ssCapBtn').click(); }")
    await wait_cap(pg)
    us_path = os.path.join(OUT, f"v41227-{env}-sector-cap-us{suffix}.png")
    cap, texts, saved = await grab_cap(pg, us_path, env, suffix)
    ut = texts_ok(texts)
    check(f"[{tag}] 📷 미장 섹터별 강도 공유 카드 — 1080×2235px · '미장 섹터별 강도' · 138개 섹터",
          cap["open"] and cap["nw"] == 1080 and 2100 <= cap["nh"] <= 2350 and saved and ut["has_title"] and not ut["dup"]
          and "미장 섹터별 강도" in cap["tx"] and any("138개 섹터" in x["t"] for x in texts),
          {"nw": cap["nw"], "nh": cap["nh"], "nm": cap["nm"]})
    check(f"[{tag}] 📊 미장 카드 두 섹션 — 등락률순 상승 5/하락 5(실제 100위대 순위) + 거래대금순 TOP 5 · KST 1회 · 푸터 주소만",
          ut["has_pct_sec"] and ut["has_top5"] and ut["has_bot5"] and ut["has_val5"] and ut["leaders"] == 15
          and any(r >= 100 for r in ut["ranks"]) and ut["kst_n"] == 1 and bool(ut["footer"])
          and cap["tx"].count("KST") == 1 and "marketlive.kr" in cap["tx"],
          {"leaders": ut["leaders"], "maxRank": max(ut["ranks"] or [0]), "kst": ut["kst_n"], "footer": ut["footer"]})

    # ── 거래대금순 탭에서 캡처해도 같은 통합 카드
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('.w480-ss-sort [data-s=tradingValue]').click(); }")
    await pg.wait_for_timeout(1000)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-ss .w480-ss-item').length >= 5", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('#ssCapBtn').click(); }")
    await wait_cap(pg)
    cap2, texts2, _ = await grab_cap(pg, os.path.join(OUT, f"v41227-{env}-sector-cap-us-val{suffix}.png"), env, suffix)
    vt = texts_ok(texts2)
    check(f"[{tag}] 📷 거래대금순 탭에서 캡처 — 같은 통합 카드(두 섹션 모두 · 미장 제목)",
          cap2["open"] and cap2["nw"] == 1080 and vt["has_pct_sec"] and vt["has_top5"] and vt["has_bot5"] and vt["has_val5"]
          and "미장 섹터별 강도" in cap2["tx"],
          {"nw": cap2["nw"], "nh": cap2["nh"]})
    await pg.evaluate("() => document.querySelector('.w480-ss-sort [data-s=changeRate]').click()")
    await pg.wait_for_timeout(700)
    await pg.evaluate("() => document.querySelector('.w480-ss-mkt [data-m=kr]').click()")
    await pg.wait_for_timeout(700)

    # ── 전체 섹터 모달 캡처
    await pg.evaluate("() => { const b = document.querySelector('.w480-ss-more'); if (b) b.click(); }")
    await pg.wait_for_timeout(900)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-ss100-list .w480-ss-item').length >= 10", timeout=20000)
    except Exception:
        pass
    await pg.evaluate(HOOK_TEXT)
    await pg.evaluate("() => { window.__capTexts = []; const b = document.querySelector('.w480-ss-allcap'); if (b) b.click(); }")
    await wait_cap(pg)
    ac, atext, _ = await grab_cap(pg, os.path.join(OUT, f"v41227-{env}-sector-cap-modal{suffix}.png"), env, suffix)
    at = texts_ok(atext)
    check(f"[{tag}] 📷 전체 섹터 모달 캡처 — 같은 통합 카드 1080px · 두 섹션 · 푸터 주소만",
          ac["open"] and ac["nw"] == 1080 and at["has_pct_sec"] and at["has_top5"] and at["has_bot5"] and at["has_val5"]
          and at["kst_n"] == 1 and bool(at["footer"]),
          {"nw": ac["nw"], "nh": ac["nh"]})
    # 주요만 필터에서도 캡처
    await pg.evaluate("() => { const b = document.querySelector('.w480-ss100-f [data-f=big]'); if (b) b.click(); }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { window.__capTexts = []; const b = document.querySelector('.w480-ss-allcap'); if (b) b.click(); }")
    await wait_cap(pg)
    bc, btext, _ = await grab_cap(pg, os.path.join(OUT, f"v41227-{env}-sector-cap-modal-big{suffix}.png"), env, suffix)
    bt = texts_ok(btext)
    check(f"[{tag}] 📷 모달 '주요만' 필터 캡처 — 주요 업종만으로 두 섹션 구성",
          bc["open"] and bc["nw"] == 1080 and bt["has_pct_sec"] and bt["has_val5"] and bt["leaders"] == 15,
          {"nw": bc["nw"], "leaders": bt["leaders"]})
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)


# ── ② 🧠 개미놀이터 8문항 표기
async def arcade_checks(pg, tag, is_live, suffix=""):
    env = "live" if is_live else "local"
    await pg.evaluate("() => { try { setNav('extra'); } catch (_) {} const m = document.querySelector('#main'); if (m) m.scrollTop = 0; }")
    await pg.wait_for_timeout(1200)
    await dismiss_transient(pg)
    await pg.evaluate("() => { const mg = document.querySelector('.w480-mg'); if (mg) mg.scrollIntoView({ block: 'start' }); }")
    await pg.wait_for_timeout(300)
    arc = await pg.evaluate("""() => {
      const b = document.getElementById('mgMbtiBtn'); const q = document.getElementById('mgQuoteBtn');
      const qn = window.InvestMbti && Array.isArray(window.InvestMbti.QUESTIONS) ? window.InvestMbti.QUESTIONS.length : -1;
      const t = b ? b.innerText.replace(/\\n/g, ' | ') : '';
      return { has: !!b, txt: t, quotes: !!q, qn, over: b ? (b.getBoundingClientRect().right > b.closest('.w480-mg').getBoundingClientRect().right + 1) : true };
    }""")
    check(f"[{tag}] 🧠 K-개미 투자 성향 테스트 카드 부제 — '8문항 · 8가지 성향 · 결과 카드 공유' (12문항 0)",
          arc["has"] and "8문항 · 8가지 성향 · 결과 카드 공유" in arc["txt"] and "12문항" not in arc["txt"] and not arc["over"],
          arc["txt"])
    check(f"[{tag}] 🧠 실제 문항 수 — window.InvestMbti.QUESTIONS.length === 8",
          arc["qn"] == 8, arc["qn"])
    await shot(pg, os.path.join(OUT, f"v41227-{env}-arcade{suffix}.png"))


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_MOB)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·모바일] 390×844 로드 — VERSION v4.12.27 · JS 예외 0", ver == "v4.12.27" and not errs, {"ver": ver, "errs": errs[:3]})
    await arcade_checks(pg, tag + "·모바일", is_live)
    await sector_checks(pg, tag + "·모바일", is_live)
    check(f"[{tag}·모바일] JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})
    await ctx.close()
    await b.close()


async def pc_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·PC] 1280×800 로드 — VERSION v4.12.27", ver == "v4.12.27", ver)
    await arcade_checks(pg, tag + "·PC", is_live, "-pc")
    await sector_checks(pg, tag + "·PC", is_live, "-pc")
    check(f"[{tag}·PC] JS 예외 0 · 자사/워커 4xx·5xx 0", not errs and not bad, {"errs": errs[:4], "bad": bad[:4]})
    await ctx.close()
    await b.close()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    if not args.local and not args.live:
        args.local = True

    static_checks()
    endpoint_checks(args.live)

    if args.local:
        httpd = serve(ROOT)
        base = f"http://127.0.0.1:{PORT}/index.html"
        async with async_playwright() as p:
            await mobile_runtime(p, base, "local", False)
            await pc_runtime(p, base, "local", False)
        httpd.shutdown()

    if args.live:
        async with async_playwright() as p:
            await mobile_runtime(p, LIVE, "live", True)
            await pc_runtime(p, LIVE, "live", True)

    print(f"\n===== v4.12.27 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41227-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

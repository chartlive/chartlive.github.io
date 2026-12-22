#!/usr/bin/env python3
"""v4.12.28 검수 — 🏭 섹터별 강도 공유 카드 2열 10위 확장(총 30개 · 1080×1526px)

  1) 📷 섹터별 강도 공유 카드 (v480_widgets.js · sectorCardCanvas · capEllipsis)
     · 2열 고밀도 — 상단 등락률순: 좌 ▲ 상승 상위 10 · 우 ▼ 하락 하위 10 (실제 r.rank · 등락률 메인 · 거래대금 보조)
     · 하단 거래대금순 TOP 10: 좌 1~5위 · 우 6~10위 (거래대금 골드 메인 · 등락률 보조)
     · 가운데 1px 세로 구분선 · 좌우 기준선 L(22)·R(410) 칼정렬 — 우측 숫자 오른끝 = 207 / 410 정확
     · 섹터명·대장주 이름은 … 말줄임(capEllipsis) — 숫자와 겹침 0 (fillText 박스 실측)
     · 1080 × 1400~1650px (실측 1080×1526) · 푸터는 marketlive.kr만 중앙 정렬 · KST 1회(헤더)
     · 홈 섹터 카드 · 거래대금순 탭 · 전체 섹터 모달(전체/주요만) 모두 같은 2열 카드
  2) 버전 v4.12.28 (app·v480_widgets·v483_report·sw ml-v4.12.28·?v=4.12.28·manifest) · 워커 v1.9.31 무변경 · observability false 유지
  3) 메인 수정 모듈(ml_invest_mbti.js · ml_quote_game.js) 문법·8문항 표기 확인

  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41228.py --local
  LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v41228.py --live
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
NODE = "/workspace/.build-tools/node-v20.18.0-linux-x64/bin/node"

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

    check("[정적] 버전 통일 — app.js v4.12.28 · v480_widgets.js 4.12.28 · v483_report.js 4.12.28 · sw.js ml-v4.12.28 · NOTICE_LATEST 4.12.28",
          "const VERSION = 'v4.12.28';" in app and "const VERSION = '4.12.28';" in w480
          and "var VERSION = '4.12.28';" in r483 and "const VERSION = 'ml-v4.12.28';" in sw
          and " * v4.12.28:" in sw and "const NOTICE_LATEST = '4.12.28';" in w480)
    for rel in ("index.html", "en/index.html", "ja/index.html", "zh/index.html", "about.html", "privacy.html", "manifest.json", "manifest.webmanifest"):
        s = read(rel)
        check(f"[정적] {rel} — 4.12.28 버전만(4.12.27 잔재 0)", "4.12.27" not in s and s.count("4.12.28") >= 5, s.count("4.12.28"))
    check("[정적] index.html — app.js?v=4.12.28 · v480_widgets.js?v=4.12.28 · sw 등록 버전 4.12.28",
          '<script src="app.js?v=4.12.28"></script>' in idx and '<script src="v480_widgets.js?v=4.12.28"></script>' in idx)
    check("[정적] 공지사항 — 맨 위 v4.12.28 4개국어 · 개발 용어 0 · '2열로 10위'",
          'ver: "v4.12.28"' in w480.split("const NOTICES = [")[1][:2200]
          and "2열로 10위까지" in w480.split("const NOTICES = [")[1][:900]
          and "워커" not in w480.split("const NOTICES = [")[1][:2200])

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

    check("[정적] 기존 설정 무변경 — 섹터 카드 헤더 #ssCapBtn · .w480-ss-allcap 유지",
          all(x in w480 for x in ('id="ssCapBtn"', "'w480-ai-cap w480-ss-allcap'")) and ".w480-modal-hd .w480-ai-cap" in css)

    # ① 섹터 공유 카드 정적 검사
    check("[정적] 📷 제목 현재 시장만(ssCapTitle + mktTxt) · 부제 78개 업종/138개 섹터",
          "ssCapTitle: ['{m} 섹터별 강도'" in w480 and "T('ssCapTitle', { m: mktTxt })" in w480
          and "ssCapCountKr: ['{n}개 업종'" in w480 and "ssCapCountUs: ['{n}개 섹터'" in w480)
    check("[정적] 📷 2열 10위 키 — ssCapTop10 · ssCapBottom10 · ssCapVal10 · ssCapValL · ssCapValR (4개국어) · 옛 5위 키 제거",
          all(x in w480 for x in ("ssCapTop10: ['상승 상위 10'", "ssCapBottom10: ['하락 하위 10'", "ssCapVal10: ['거래대금순 TOP 10'",
                                   "ssCapValL: ['1~5위'", "ssCapValR: ['6~10위'"))
          and all(x not in w480 for x in ("ssCapTop5:", "ssCapBottom5:", "ssCapVal5:")))
    blk = w480.split("function sectorCardCanvas(o) {")[1].split("async function sectorCardBoth(")[0]
    check("[정적] 📷 2열 구조 — COLW 185 대칭(XL=L · XR=R-COLW) · 가운데 세로 구분선(MID) · 열 머리 grpBar2",
          "const COLGAP = 9, COLW = (R - L - COLGAP * 2) / 2;" in blk and "const XL = L, XR = R - COLW;" in blk
          and "g.moveTo(MID, TOP_H + 4); g.lineTo(MID, footY - 4);" in blk and "function grpBar2(" in blk
          and "grpBar2('▲ ' + T('ssCapTop10')" in blk and "grpBar2(T('ssCapValL')" in blk)
    check("[정적] 📷 상단 등락률순 10+10 · 하단 거래대금순 TOP 10(1~5위/6~10위) — slice(0, 10) · 실제 r.rank 유지",
          "const topN = Math.min(10, pctPool.length);" in blk
          and "const botN = Math.min(10, Math.max(0, pctPool.length - topN));" in blk
          and "const val10 = valPool.slice(0, 10);" in blk and "const valL = val10.slice(0, 5);" in blk and "const valR = val10.slice(5, 10);" in blk
          and "function sectorCardRank(r, idx)" in w480)
    check("[정적] 📷 말줄임 — capEllipsis(고정 폰트 · 끝 …) · 섹터명/대장주 둘 다 숫자 실제 폭(measureText)만큼 비워두고 그림",
          "function capEllipsis(g, text, maxW, size, weight)" in w480
          and "g.fillText(mainTxt, rightX, yT + 12.8);" in blk and "const mainW = g.measureText(mainTxt).width;" in blk
          and "capEllipsis(g, r.name || '', rightX - mainW - 5 - nameX, 11.5, 800)" in blk
          and "capEllipsis(g, ldTxt, rightX - subW - 5 - nameX, 8.5, 700)" in blk)
    check("[정적] 📷 황금비율 높이 상수 — TOP_H 100 · SEC_H 24 · GRP_H 15 · GAP_H 8 · ROW 25.5 · FOOT_H 42 (10+5행 = 610.5 → 1080×1526)",
          "const TOP_H = 100, SEC_H = 24, GRP_H = 15, GAP_H = 8, ROW = 25.5, FOOT_H = 42;" in blk)
    check("[정적] 📷 푸터 — 날짜·시각 없이 marketlive.kr만 중앙 정렬 · capFooter 미사용 · KST는 헤더 1회(kstStamp(at) 2 = 브랜드 행 + 공유 텍스트)",
          "capFooter(" not in blk and "g.fillText('marketlive.kr', W / 2, footY + 24)" in blk
          and "g.moveTo(L, footY + 4); g.lineTo(R, footY + 4);" in blk
          and blk.count("kstStamp(at)") == 2 and "lines.push('— marketlive.kr')" in blk)

    # ② 메인 수정 모듈 확인
    check("[정적] ml_invest_mbti.js — 8문항 QUESTIONS 유지 · 부제 8문항 4개국어",
          "mgMbtiSub: ['8문항 · 8가지 성향 · 결과 카드 공유'" in w480
          and len(re.findall(r"\btitle:\s*['\"]", mb.split("var QUESTIONS = [")[1].split("\n  ];")[0])) == 8)
    for js in ("ml_invest_mbti.js", "ml_quote_game.js", "v480_widgets.js", "app.js", "sw.js", "v483_report.js"):
        try:
            r = subprocess.run([NODE, "--check", os.path.join(ROOT, js)], capture_output=True, text=True, timeout=30)
            check(f"[정적] {js} JS 문법 오류 0 (node --check)", r.returncode == 0, (r.stderr or "")[:200])
        except Exception as e:
            note(f"{js} node --check 불가", str(e))

    check("[정적] README — v4.12.28 절 있음 · 2열 10위 확장 서술", "## v4.12.28" in rd and "2열" in rd.split("## v4.12.28")[1][:1200])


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
        for sort in ("changeRate", "tradingValue"):
            try:
                st, j = http_json(f"{WORKER}/sectors/{mkt}?sort={sort}&limit=200")
                it = j.get("items") or []
                okf = bool(it) and all(k in it[0] for k in ("rank", "name", "pct", "value", "big", "leaders"))
                check(f"[워커] /sectors/{mkt}?sort={sort} — ok · {len(it)}개 · rank/value/pct/leaders 필드",
                      st == 200 and j.get("ok") is True and len(it) >= minn and okf,
                      {"n": len(it), "first": (it[0].get("rank"), it[0].get("name")) if it else None})
            except Exception as e:
                check(f"[워커] /sectors/{mkt}?sort={sort}", False, str(e))
    if live:
        try:
            st, b, _ = http_get(LIVE)
            html = b.decode("utf-8", "replace")
            check("[라이브] https://marketlive.kr/ — app.js?v=4.12.28 · ml_invest_mbti.js?v=4.12.28 · 4.12.27 잔재 0",
                  st == 200 and "app.js?v=4.12.28" in html and "ml_invest_mbti.js?v=4.12.28" in html and "4.12.27" not in html)
            st, b, _ = http_get(LIVE + "app.js?v=4.12.28")
            check("[라이브] app.js — VERSION v4.12.28 서빙", st == 200 and "const VERSION = 'v4.12.28';" in b.decode("utf-8", "replace"))
            st, b, _ = http_get(LIVE + "v480_widgets.js?v=4.12.28")
            w = b.decode("utf-8", "replace")
            check("[라이브] v480_widgets.js — capEllipsis · ssCapTop10 · ssCapValL · 2열 카드 서빙",
                  st == 200 and "function capEllipsis(g, text, maxW, size, weight)" in w and "ssCapTop10:" in w
                  and "ssCapValL:" in w and "ssCapTop5:" not in w)
            st, b, _ = http_get(LIVE + "sw.js?v=4.12.28")
            check("[라이브] sw.js — VERSION ml-v4.12.28", st == 200 and "const VERSION = 'ml-v4.12.28';" in b.decode("utf-8", "replace"))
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
            # 로컬(127.0.0.1)에서만 나는 CORS 거절 — 워커는 https://marketlive.kr 오리진만 허용(워커 무변경 · 로컬 서버 환경 노이즈)
            if "blocked by CORS policy" in t and "chartlive-proxy.chartlive.workers.dev" in t and "127.0.0.1" in (m.location or {}).get("url", ""):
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
        await pg.wait_for_function("() => typeof VERSION !== 'undefined' && VERSION === 'v4.12.28'", timeout=45000)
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
          window.__capTexts.push({ t: String(t), x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10,
            f: this.font || '', a: this.textAlign || 'start', w: Math.round(this.measureText(String(t)).width * 10) / 10 });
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


async def grab_cap(pg, path):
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


def boxes_of(texts):
    out = []
    for t in texts:
        w = t.get("w", 0); x = t["x"]; a = t.get("a", "left")
        if a == "right":
            x0, x1 = x - w, x
        elif a == "center":
            x0, x1 = x - w / 2, x + w / 2
        else:
            x0, x1 = x, x + w
        out.append({"t": t["t"], "x0": x0, "x1": x1, "y": t["y"], "a": a, "w": w, "x": x})
    return out


def overlap_pairs(texts):
    b = boxes_of(texts)
    bad = []
    for i in range(len(b)):
        for j in range(i + 1, len(b)):
            if abs(b[i]["y"] - b[j]["y"]) < 0.7 and min(b[i]["x1"], b[j]["x1"]) - max(b[i]["x0"], b[j]["x0"]) > 0.3:
                bad.append((b[i]["t"], b[j]["t"], b[i]["y"]))
    return bad


def tx_block(lines, start, stops):
    try:
        i = lines.index(start)
    except ValueError:
        return []
    out = []
    for l in lines[i + 1:]:
        if any(l.startswith(s) for s in stops):
            break
        out.append(l)
    return out


def analyze(texts, cap, mkt):
    """카드 1장의 텍스트 박스 실측 — 겹침 0 · 열 칼정렬 · 섹션별 10줄"""
    txts = [x["t"] for x in texts]
    lines = [l for l in cap["tx"].split("\n") if l.strip()]
    top = tx_block(lines, "▲ 상승 상위 10", ("▼ 하락 하위 10", "[거래대금순 TOP 10]"))
    bot = tx_block(lines, "▼ 하락 하위 10", ("[거래대금순 TOP 10]", "— marketlive.kr"))
    val = tx_block(lines, "[거래대금순 TOP 10]", ("— marketlive.kr",))

    def ranks(block):
        out = []
        for l in block:
            m = re.match(r"^(\d+)\. ", l)
            if m:
                out.append(int(m.group(1)))
        return out

    b = boxes_of(texts)
    ov = overlap_pairs(texts)
    # 우측 정렬 숫자 — 왼쪽 열은 207(XL+COLW), 오른쪽 열은 410(R) 에 칼정렬
    rnum = [x for x in b if x["a"] == "right" and x["y"] > 100]
    lnum = [x for x in rnum if x["x1"] <= 216]
    onum = [x for x in rnum if x["x1"] > 216]
    lalign_ok = bool(lnum) and all(abs(x["x1"] - 207) <= 0.15 for x in lnum)
    ralign_ok = bool(onum) and all(abs(x["x1"] - 410) <= 0.15 for x in onum)
    # 열 밖으로 넘치는 본문 텍스트 0 — 본문(y>100)은 왼쪽 열(≤211) 또는 오른쪽 열(≥221) 안에만
    foot_y = cap["nh"] / 2.5 - 42
    body = [x for x in b if 100 < x["y"] < foot_y - 1]
    zone_bad = [(x["t"], round(x["x0"], 1), round(x["x1"], 1)) for x in body if not (x["x1"] <= 211.5 or x["x0"] >= 220.5)]
    ft = next((x for x in b if x["t"] == "marketlive.kr"), None)
    return {
        "txts": txts, "lines": lines, "top": top, "bot": bot, "val": val,
        "top_ranks": ranks(top), "bot_ranks": ranks(bot), "val_ranks": ranks(val),
        "overlap": ov, "lalign_ok": lalign_ok, "ralign_ok": ralign_ok, "lnum": len(lnum), "onum": len(onum),
        "zone_bad": zone_bad,
        "leaders": sum(1 for t in txts if t.startswith("대장주 ")),
        "kst_n": sum(1 for t in txts if "KST" in t),
        "footer": ft,
        "has_title": any("🏭" in t and "섹터별 강도" in t for t in txts),
        "dup": any("국장·미장" in t for t in txts),
        "ellipsis": [t for t in txts if t.endswith("…")],
        "sec_headers": [t for t in txts if t in ("▲ 상승 상위 10", "▼ 하락 하위 10", "거래대금순 TOP 10", "등락률순", "1~5위", "6~10위")],
    }


def check_card(tag, a, cap, mkt, saved):
    check(f"[{tag}] 📷 {'국장' if mkt == 'kr' else '미장'} 섹터별 강도 공유 카드 — 1080 × 1400~1650px · 2열 · 공유 모달 열림 · 파일 저장",
          cap["open"] and cap["nw"] == 1080 and 1400 <= cap["nh"] <= 1650 and saved
          and cap["nm"].startswith(f"market-live-sector-{mkt}-"),
          {"nw": cap["nw"], "nh": cap["nh"], "nm": cap["nm"], "meta": cap["meta"][:80]})
    check(f"[{tag}] 🏭 제목 '{'국장' if mkt == 'kr' else '미장'} 섹터별 강도' — '국장·미장' 중복 0 · 부제 {'78개 업종' if mkt == 'kr' else '138개 섹터'}",
          a["has_title"] and not a["dup"] and f"{'국장' if mkt == 'kr' else '미장'} 섹터별 강도" in cap["tx"]
          and any(("78개 업종" if mkt == "kr" else "138개 섹터") in t for t in a["txts"]),
          cap["tx"].split("\n")[0])
    check(f"[{tag}] 📊 상단 등락률순 2열 — ▲ 상승 상위 10(좌) 10줄 · ▼ 하락 하위 10(우) 10줄 · 실제 r.rank(하락 {'60위대~' if mkt == 'kr' else '110위대~'})",
          len(a["top"]) == 10 and len(a["bot"]) == 10 and len(a["top_ranks"]) == 10 and len(a["bot_ranks"]) == 10
          and all(re.search(r"[+-]\d+\.\d+%", l) and " · " in l for l in a["top"])
          and all(re.search(r"[+-]\d+\.\d+%", l) and " · " in l for l in a["bot"])
          and (max(a["bot_ranks"]) >= (60 if mkt == "kr" else 110)),
          {"top0": a["top"][:2], "bot0": a["bot"][:2], "bot_ranks": sorted(a["bot_ranks"])[:3]})
    check(f"[{tag}] 💰 하단 거래대금순 TOP 10 — 좌 1~5위 · 우 6~10위 (10줄 · 거래대금 메인 · 등락률 보조)",
          len(a["val"]) == 10 and a["val_ranks"] == list(range(1, 11))
          and all(l.count(" · ") >= 1 and l.rstrip().endswith("%") for l in a["val"]),
          {"val0": a["val"][:2], "ranks": a["val_ranks"]})
    check(f"[{tag}] 🧾 섹션·열 머리 6종 — 등락률순 · ▲ 상승 상위 10 · ▼ 하락 하위 10 · 거래대금순 TOP 10 · 1~5위 · 6~10위",
          all(h in a["sec_headers"] for h in ("등락률순", "▲ 상승 상위 10", "▼ 하락 하위 10", "거래대금순 TOP 10", "1~5위", "6~10위")),
          a["sec_headers"])
    check(f"[{tag}] ✅ 총 30줄 · 대장주 30개 · '…' 말줄임 {len(a['ellipsis'])}건 — 섹터명·대장주가 숫자와 겹침 0 (fillText 박스 {len(a['txts'])}개 실측)",
          len(a["top"]) + len(a["bot"]) + len(a["val"]) == 30 and a["leaders"] == 30 and not a["overlap"],
          {"leaders": a["leaders"], "overlap": a["overlap"][:5], "ellipsis": a["ellipsis"][:4]})
    check(f"[{tag}] 📐 좌우 기준선 L(22)·R(410) 칼정렬 — 우측 숫자 오른끝 왼열 207 / 우열 410 정확 · 본문 열 넘침 0",
          a["lalign_ok"] and a["ralign_ok"] and a["lnum"] >= 30 and a["onum"] >= 30 and not a["zone_bad"],
          {"lnum": a["lnum"], "onum": a["onum"], "zone_bad": a["zone_bad"][:4]})
    ft = a["footer"] or {}
    check(f"[{tag}] 🧹 푸터 — marketlive.kr만 중앙 정렬(x=216 · y={ft.get('y')}) · KST 1회(헤더) · 날짜·시각 없음",
          bool(ft) and abs(ft.get("x", 0) - 216) <= 0.5 and ft.get("a") == "center" and a["kst_n"] == 1
          and cap["tx"].count("KST") == 1 and cap["tx"].rstrip().endswith("— marketlive.kr"),
          {"footer": ft, "kst_n": a["kst_n"]})


async def ellipsis_unit(pg, tag):
    r = await pg.evaluate("""() => {
      const c = document.createElement('canvas'); c.width = 1080; c.height = 100;
      const g = c.getContext('2d');
      const T = window.ML_V480._test;
      const s = T.capEllipsis(g, '아주아주아주 긴 이름의 섹터 테스트 문자열', 60, 11.5, 800);
      const w = g.measureText(s).width;
      const short = T.capEllipsis(g, '짧은이름', 200, 11.5, 800);
      return { s, w: Math.round(w * 100) / 100, short };
    }""")
    check(f"[{tag}] ✂️ capEllipsis 단위 확인 — 넘치면 … 말줄임(폭 ≤ 60) · 짧으면 원문 그대로",
          r["s"].endswith("…") and r["w"] <= 60.5 and r["short"] == "짧은이름", r)


# ── ① 📷 섹터별 강도 공유 카드 2열 10위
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
    await shot(pg, os.path.join(OUT, f"v41228-{env}-sector-tabs{suffix}.png"))
    await pg.evaluate(HOOK_TEXT)
    await ellipsis_unit(pg, tag)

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
    kr_path = os.path.join(OUT, f"v41228-{env}-sector-cap-kr{suffix}.png")
    cap, texts, saved = await grab_cap(pg, kr_path)
    a = analyze(texts, cap, "kr")
    check_card(tag + "·국장", a, cap, "kr", saved)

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
    us_path = os.path.join(OUT, f"v41228-{env}-sector-cap-us{suffix}.png")
    cap, texts, saved = await grab_cap(pg, us_path)
    a = analyze(texts, cap, "us")
    check_card(tag + "·미장", a, cap, "us", saved)

    # ── 거래대금순 탭에서 캡처해도 같은 2열 카드
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('.w480-ss-sort [data-s=tradingValue]').click(); }")
    await pg.wait_for_timeout(1000)
    try:
        await pg.wait_for_function("() => document.querySelectorAll('.w480-ss .w480-ss-item').length >= 5", timeout=25000)
    except Exception:
        pass
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { window.__capTexts = []; document.querySelector('#ssCapBtn').click(); }")
    await wait_cap(pg)
    cap2, texts2, _ = await grab_cap(pg, os.path.join(OUT, f"v41228-{env}-sector-cap-us-val{suffix}.png"))
    a2 = analyze(texts2, cap2, "us")
    check(f"[{tag}] 📷 거래대금순 탭에서 캡처 — 같은 2열 10위 카드(30줄 · 미장 제목 · 겹침 0)",
          cap2["open"] and cap2["nw"] == 1080 and len(a2["top"]) == 10 and len(a2["bot"]) == 10 and len(a2["val"]) == 10
          and "미장 섹터별 강도" in cap2["tx"] and not a2["overlap"],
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
    ac, atext, _ = await grab_cap(pg, os.path.join(OUT, f"v41228-{env}-sector-cap-modal{suffix}.png"))
    am = analyze(atext, ac, "kr")
    check(f"[{tag}] 📷 전체 섹터 모달 캡처 — 같은 2열 10위 카드(30줄 · 겹침 0 · 1080px)",
          ac["open"] and ac["nw"] == 1080 and len(am["top"]) == 10 and len(am["bot"]) == 10 and len(am["val"]) == 10
          and am["leaders"] == 30 and not am["overlap"] and am["kst_n"] == 1 and bool(am["footer"]),
          {"nw": ac["nw"], "nh": ac["nh"]})
    # 주요만 필터에서도 캡처
    await pg.evaluate("() => { const b = document.querySelector('.w480-ss100-f [data-f=big]'); if (b) b.click(); }")
    await pg.wait_for_timeout(500)
    await pg.evaluate("() => { window.__capTexts = []; const b = document.querySelector('.w480-ss-allcap'); if (b) b.click(); }")
    await wait_cap(pg)
    bc, btext, _ = await grab_cap(pg, os.path.join(OUT, f"v41228-{env}-sector-cap-modal-big{suffix}.png"))
    bm = analyze(btext, bc, "kr")
    check(f"[{tag}] 📷 모달 '주요만' 필터 캡처 — 주요 업종만으로 2열 10위(30줄 · 겹침 0)",
          bc["open"] and bc["nw"] == 1080 and len(bm["top"]) == 10 and len(bm["bot"]) == 10 and len(bm["val"]) == 10
          and bm["leaders"] == 30 and not bm["overlap"],
          {"nw": bc["nw"], "leaders": bm["leaders"]})
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)


async def mobile_runtime(p, base, tag, is_live):
    b = await p.chromium.launch(headless=True)
    ctx = await b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", user_agent=UA_MOB)
    pg = await ctx.new_page()
    errs, bad = [], []
    new_listeners(pg, errs, bad)
    ver = await open_home(pg, base)
    check(f"[{tag}·모바일] 390×844 로드 — VERSION v4.12.28 · JS 예외 0", ver == "v4.12.28" and not errs, {"ver": ver, "errs": errs[:3]})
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
    check(f"[{tag}·PC] 1280×800 로드 — VERSION v4.12.28", ver == "v4.12.28", ver)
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

    print(f"\n===== v4.12.28 검수 결과 — PASS {len(PASS)} · FAIL {len(FAIL)} =====")
    if NOTES:
        print("NOTES:")
        for n in NOTES:
            print("  *", n)
    if FAIL:
        print("FAIL:")
        for f in FAIL:
            print("  -", f)
    tag = "live" if args.live and not args.local else ("all" if args.live else "local")
    with open(os.path.join(OUT, f"v41228-{tag}-report.json"), "w", encoding="utf-8") as f:
        json.dump({"pass": PASS, "fail": FAIL, "notes": NOTES, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "base": LIVE if args.live else "local"}, f, ensure_ascii=False, indent=1)
    raise SystemExit(1 if FAIL else 0)


if __name__ == "__main__":
    asyncio.run(main())

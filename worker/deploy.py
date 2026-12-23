#!/usr/bin/env python3
"""chartlive-proxy 워커 배포 스크립트 (Cloudflare Workers REST API).

  · 시크릿은 절대 출력/저장하지 않는다. KIS App Secret 은 os.environ, App Key 는 인자로 받은
    파일(기본: 이 핸드오프의 plan.md)에서 메모리로만 읽어 사용한다.
  · 사용: python3 worker/deploy.py [--plan path/to/plan.md] [--no-secrets] [--appkey-file path]
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid

ACCOUNT = "b3e93fad08edd19e10ed06a71700248a"
SCRIPT = "chartlive-proxy"
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PLAN = os.path.abspath(os.path.join(HERE, "..", "..", "..",
                                            "handoffs", "⚡-cloudflare-worker-한투-코스피200-선물-및-고속-차트", "plan.md"))
API = "https://api.cloudflare.com/client/v4"


def token():
    t = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not t:
        sys.exit("CLOUDFLARE_API_TOKEN missing")
    return t


def api(method, path, body=None, ctype="application/json"):
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=90) as f:
            return f.status, json.load(f)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except Exception:
            return e.code, {"raw": e.read()[:300].decode("utf-8", "replace")}


def app_key(plan_path):
    env_key = os.environ.get("KIS_APP_KEY")
    if env_key:
        return env_key.strip()
    txt = open(plan_path, encoding="utf-8").read()
    m = re.search(r"KIS App Key:\s*`([^`]+)`", txt)
    if not m:
        sys.exit("app key not found in plan")
    return m.group(1).strip()


def upload(source, metadata):
    boundary = "----cf" + uuid.uuid4().hex
    parts = []
    parts.append(("--" + boundary + "\r\n").encode())
    parts.append(b'Content-Disposition: form-data; name="metadata"\r\nContent-Type: application/json\r\n\r\n')
    parts.append(json.dumps(metadata).encode() + b"\r\n")
    parts.append(("--" + boundary + "\r\n").encode())
    parts.append(b'Content-Disposition: form-data; name="index.js"; filename="index.js"\r\n'
                 b"Content-Type: application/javascript+module\r\n\r\n")
    parts.append(open(source, "rb").read() + b"\r\n")
    parts.append(("--" + boundary + "--\r\n").encode())
    body = b"".join(parts)
    st, res = api("PUT", f"/accounts/{ACCOUNT}/workers/scripts/{SCRIPT}", body,
                  ctype="multipart/form-data; boundary=" + boundary)
    print("upload:", st, "success=", res.get("success"), "errors=", res.get("errors"))
    return st == 200 and res.get("success")


def put_secret(name, value):
    st, res = api("PUT", f"/accounts/{ACCOUNT}/workers/scripts/{SCRIPT}/secrets",
                  {"name": name, "text": value, "type": "secret_text"})
    print(f"secret {name}:", st, res.get("success"), res.get("errors"))
    return st == 200 and res.get("success")


def enable_subdomain():
    st, res = api("POST", f"/accounts/{ACCOUNT}/workers/scripts/{SCRIPT}/subdomain",
                  {"enabled": True, "previews_enabled": False})
    print("subdomain:", st, res.get("success"), str(res.get("result"))[:120], res.get("errors"))
    st2, res2 = api("GET", f"/accounts/{ACCOUNT}/workers/subdomain")
    print("subdomain name:", (res2.get("result") or {}).get("subdomain"))
    return res2.get("result") or {}


# v1.8.5 · 국장 4타임 + 미장 4타임(8타임) — 크론 1개(*/5)만 등록하고 워커가 KST·뉴욕 시계로 판별한다.
#  · 국장: 평일 08:25 · 11:30 · 13:30 · 15:40 (KST)
#  · 미장: 뉴욕 거래일 08:30 · 11:30 · 14:00 · 16:15 (ET — 서머타임 자동)
# 무료 플랜 크론 트리거 개수 제한을 피하려고 일정은 단일 크론에 담는다. 5분마다 실행돼도
# 발행 시각이 아니면 워커가 즉시 빠져나가고, 같은 날짜·타임 리포트가 이미 있으면 건너뛴다.
CRONS = ["*/5 * * * *"]


def put_schedules(crons=None):
    """v1.8.0 · Cloudflare Workers Cron Triggers 등록 (목록 전체를 덮어쓴다)."""
    body = [{"cron": c} for c in (crons or CRONS)]
    st, res = api("PUT", f"/accounts/{ACCOUNT}/workers/scripts/{SCRIPT}/schedules", body)
    print("schedules put:", st, "success=", res.get("success"), "errors=", res.get("errors"), str(res.get("result"))[:200])
    st2, res2 = api("GET", f"/accounts/{ACCOUNT}/workers/scripts/{SCRIPT}/schedules")
    got = [s.get("cron") for s in ((res2.get("result") or {}).get("schedules") or [])] if isinstance(res2.get("result"), dict) else res2.get("result")
    print("schedules now:", st2, got)
    return st == 200 and res.get("success")


def ensure_kv_namespace(title="chartlive-kis-token"):
    st, res = api("GET", f"/accounts/{ACCOUNT}/storage/kv/namespaces?per_page=100")
    if st == 200 and res.get("success"):
        for ns in (res.get("result") or []):
            if ns.get("title") == title:
                print("kv reused:", ns.get("id"))
                return ns.get("id")
    st2, res2 = api("POST", f"/accounts/{ACCOUNT}/storage/kv/namespaces", {"title": title})
    if st2 in (200, 201) and res2.get("success"):
        ns_id = (res2.get("result") or {}).get("id")
        print("kv created:", ns_id)
        return ns_id
    print("kv warn:", st2, res2.get("errors"))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=DEFAULT_PLAN)
    ap.add_argument("--source", default=os.path.join(HERE, "index.js"))
    ap.add_argument("--no-secrets", action="store_true")
    ap.add_argument("--no-ai", action="store_true")
    ap.add_argument("--no-schedules", action="store_true")
    # v4.8.28 · 무료 Gemini 백업 시크릿(GEMINI_KEY) — 키 파일에서 읽어 워커에만 넣고 절대 출력하지 않는다.
    #   GEMINI_KEY 환경변수가 있으면 그것을 우선한다. 파일/환경변수가 없으면 기존 시크릿을 그대로 둔다.
    ap.add_argument("--gemini-file", default=os.path.expanduser("~/.config/gemini_tts_keys4"),
                    help="GEMINI_KEY 시크릿에 넣을 무료 Gemini 키 파일(한 줄에 하나) · --no-gemini 면 건너뜀")
    ap.add_argument("--gemini-max", type=int, default=2, help="키 파일에서 앞에서 몇 개까지 쓸지(기본 2)")
    ap.add_argument("--no-gemini", action="store_true")
    # v4.8.30 · 대나무숲 관리자 PIN 시크릿 — 환경변수 PLAZA_ADMIN_PIN 으로만 받고 값은 출력하지 않는다
    ap.add_argument("--plaza-pin", default=os.environ.get("PLAZA_ADMIN_PIN", ""),
                    help="PLAZA_ADMIN_PIN 시크릿 등록(환경변수 PLAZA_ADMIN_PIN) — 비어 있으면 기존 시크릿 유지")
    ap.add_argument("--compat", default="2024-12-01")
    a = ap.parse_args()

    bindings = []
    kv_id = ensure_kv_namespace()
    if kv_id:
        bindings.append({"type": "kv_namespace", "name": "KIS_KV", "namespace_id": kv_id})
    # 번역 폴백용 Workers AI 바인딩 (키를 저장하지 않는다). 없으면 워커가 그냥 건너뛴다.
    if not a.no_ai:
        bindings.append({"type": "ai", "name": "AI"})
    # v1.10.0 · 단축 링크 D1 (marketlive-db) — REST metadata 의 d1 바인딩은 database_id 필드 사용(id 는 deprecated)
    D1_ID = "9d8583de-354a-4f5f-99ef-e1af9756734c"
    bindings.append({"type": "d1", "name": "DB", "database_id": D1_ID})

    # v1.9.30 (site 4.12.25) · Cloudflare 무료 한도 절약 — Observability(Workers Logs) 적재 중단.
    #   2026-12-22 아침 무료 한도 경고(Observability 75% · Workers 75% · KV 50%) 대응.
    #   질문마다 로그를 남기지 않고 /health 카운터만 쓴다. (worker/wrangler.toml 도 같은 설정)
    meta = {"main_module": "index.js", "compatibility_date": a.compat,
            "compatibility_flags": ["nodejs_compat"],
            "keep_bindings": ["secret_text"],
            "observability": {"enabled": False}}
    if bindings:
        meta["bindings"] = bindings
    ok = upload(a.source, meta)
    if not ok:
        sys.exit(1)
    if a.plaza_pin:
        put_secret("PLAZA_ADMIN_PIN", a.plaza_pin)
    # v1.8.5 · 8타임(국장 4·미장 4) 자동 생성 크론 — 단일 */5 크론 + 워커 내부 시각 판별
    if not a.no_schedules:
        if not put_schedules():
            print("warn: cron schedules registration failed — /report/daily 온디맨드 생성은 계속 동작")
    if not a.no_secrets:
        # 기존 Worker Secret 을 유지하려면 --no-secrets 로 실행한다 (KIS 토큰 재발급 방지)
        key = app_key(a.plan)
        sec = os.environ.get("KIS_APP_SECRET")
        if not sec:
            sys.exit("KIS_APP_SECRET missing")
        put_secret("KIS_APP_KEY", key)
        put_secret("KIS_APP_SECRET", sec)
    # v4.8.28 · GEMINI_KEY 시크릿 — --no-secrets 와 무관하게 키 파일이 있으면 등록(값은 출력하지 않는다)
    if not a.no_gemini:
        gk = os.environ.get("GEMINI_KEY", "").strip()
        if not gk and a.gemini_file and os.path.isfile(os.path.expanduser(a.gemini_file)):
            rows = [l.strip() for l in open(os.path.expanduser(a.gemini_file), encoding="utf-8")
                    if l.strip() and not l.strip().startswith("#")]
            gk = ",".join(rows[:max(1, a.gemini_max)])
        if gk:
            n = len([x for x in gk.replace(";", ",").split(",") if x.strip()])
            print("gemini keys:", n)
            put_secret("GEMINI_KEY", gk)
        else:
            print("gemini keys: none (GEMINI_KEY secret unchanged)")
    sub = enable_subdomain()
    name = sub.get("subdomain") or "chartlive"
    print("URL: https://%s.%s.workers.dev" % (SCRIPT, name))


if __name__ == "__main__":
    main()

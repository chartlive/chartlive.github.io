#!/usr/bin/env python3
"""🔗 기사 공유 초단축 주소 Pages 프로젝트('marketlive-short') 배포 스크립트 (Cloudflare Pages Direct Upload API).

  사용: python3 shortlink-pages/deploy.py [--domain s.marketlive.kr]
  · CLOUDFLARE_API_TOKEN(계정 토큰 · Pages Write) 필요. 시크릿은 출력하지 않는다.
  · 프로젝트 생성 → _worker.js 업로드(배포) → 커스텀 도메인(s.marketlive.kr) 연결(대기 상태)까지.
  · 가비아 DNS CNAME 1줄(s → marketlive-short.pages.dev)이 추가되면 Cloudflare 가 자동으로 인증서 발급·활성화한다.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import uuid

ACCOUNT = "b3e93fad08edd19e10ed06a71700248a"
PROJECT = "marketlive-short"
API = "https://api.cloudflare.com/client/v4"
HERE = os.path.dirname(os.path.abspath(__file__))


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


def ensure_project():
    st, res = api("POST", f"/accounts/{ACCOUNT}/pages/projects",
                  {"name": PROJECT, "production_branch": "main"})
    if st == 200 and res.get("success"):
        print("project created:", (res.get("result") or {}).get("subdomain"))
        return True
    st2, res2 = api("GET", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}")
    if st2 == 200 and res2.get("success"):
        print("project exists:", (res2.get("result") or {}).get("subdomain"))
        return True
    print("project error:", st, res.get("errors"))
    return False


def deploy_worker(src):
    code = open(src, "rb").read()
    boundary = "----cfpages" + uuid.uuid4().hex
    parts = []
    for name, val in (("branch", "main"), ("commit_message", "v4.12.22 short link front"), ("manifest", "{}")):
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n".encode())
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"_worker.js\"; filename=\"_worker.js\"\r\nContent-Type: application/javascript\r\n\r\n".encode())
    parts.append(code + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(parts)
    st, res = api("POST", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/deployments", body,
                  ctype="multipart/form-data; boundary=" + boundary)
    ok = st == 200 and res.get("success")
    r = (res.get("result") or {}) if isinstance(res, dict) else {}
    print("deployment:", st, "success=", res.get("success") if isinstance(res, dict) else None,
          "id=", r.get("id"), "url=", r.get("url"), "stage=", (r.get("latest_stage") or {}).get("status"),
          "errors=", res.get("errors") if isinstance(res, dict) else res)
    return ok


def add_domain(domain):
    st, res = api("POST", f"/accounts/{ACCOUNT}/pages/projects/{PROJECT}/domains", {"name": domain})
    print("domain add:", st, json.dumps(res, ensure_ascii=False)[:800])
    return st == 200 and res.get("success")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="s.marketlive.kr")
    ap.add_argument("--no-domain", action="store_true")
    ap.add_argument("--no-deploy", action="store_true")
    a = ap.parse_args()
    if not ensure_project():
        sys.exit(1)
    if not a.no_deploy and not deploy_worker(os.path.join(HERE, "_worker.js")):
        sys.exit(1)
    if not a.no_domain and a.domain:
        add_domain(a.domain)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""chartlive-proxy KIS 중계 점검 — 시세·차트·해외선물 매트릭스를 한 번에 확인한다."""
import json, sys, time, urllib.parse, urllib.request

B = "https://chartlive-proxy.chartlive.workers.dev"
UA = ("Mozilla/5.0 (Linux; Android 14; SM-S918N) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126 Mobile Safari/537.36")


def get(path, q=None, timeout=40):
    url = B + path + (("?" + urllib.parse.urlencode(q)) if q else "")
    req = urllib.request.Request(url, headers={"user-agent": UA, "accept": "*/*"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as f:
            return json.load(f), int((time.time() - t0) * 1000), f.status
    except urllib.error.HTTPError as e:
        try:
            return json.load(e), int((time.time() - t0) * 1000), e.code
        except Exception:
            return {"raw": e.read()[:200].decode("utf-8", "replace")}, 0, e.code


def main():
    ids = sys.argv[1] if len(sys.argv) > 1 else "kospi200,kosdaq150,usdfut,ktb3,ktb10,jpyfut,eurfut,gbpfut"
    h, ms, st = get("/health")
    print("health", st, ms, "ms", h)
    if h.get("sameCred"):
        print("!! App Key와 App Secret이 같은 값입니다 — 시세를 받을 수 없습니다.")
    f, ms, st = get("/kis/futures", {"ids": ids})
    print(f"futures {st} {ms}ms")
    for it in f.get("items", []):
        if it.get("ok"):
            print(f"  ✓ {it['id']:10s} {it.get('name','')[:14]:14s} code={it.get('code')} price={it.get('price')} "
                  f"chg={it.get('change')} ({it.get('changePct')}%) vol={it.get('volume')} exp={it.get('expiry')} night={it.get('night')}")
        else:
            print(f"  ✗ {it.get('id'):10s} code={it.get('code')} {it.get('error') or it.get('msg')}")
    for iv in ["D", "W", "M", "Y", "1", "3", "5", "15", "30", "60", "120", "240"]:
        c, ms, st = get("/kis/chart", {"id": "kospi200", "interval": iv})
        bars = c.get("bars") or []
        first = bars[0]["t"] if bars else ""
        last = bars[-1]["t"] if bars else ""
        print(f"  chart {iv:>3s} {st} {ms:>5}ms bars={len(bars):>3} {first} ~ {last} {c.get('err') or ''}")
    print("overseas:")
    for sym in ["HSIZ26", "FESXZ26", "FDAXZ26", "ESZ26", "NQZ26"]:
        o, ms, st = get("/kis/overseas", {"id": sym})
        print(f"  {sym:8s} {st} ok={o.get('ok')} price={o.get('price')} {o.get('msg_cd') or ''} {o.get('msg') or o.get('raw') or ''}")


if __name__ == "__main__":
    main()

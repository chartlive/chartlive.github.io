#!/usr/bin/env python3
"""Yahoo v8 chart 후보 심볼 테스트 (가격·OHLC·거래량 확인)."""
import json, sys, urllib.parse, urllib.request

SYMS = ' '.join(sys.argv[1:]).split() if len(sys.argv) > 1 else """
ES=F NQ=F YM=F RTY=F NIY=F FDAX=F FDXM=F FESX=F STX50=F HSI=F HSIQ=F K200=F KS200=F
6E=F 6J=F 6B=F 6A=F DX=F ZN=F ZB=F ZF=F ZT=F GE=F
GC=F SI=F PL=F PA=F HG=F CL=F BZ=F NG=F RB=F HO=F
ZC=F ZS=F ZW=F KE=F KC=F SB=F CT=F CC=F OJ=F LE=F HE=F GF=F LBS=F
^STOXX50E ^GDAXI ^HSI ^N225 ^KS200
""".split()

def probe(sym):
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=5d&interval=1d'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=15) as r:
        j = json.loads(r.read().decode('utf-8', 'replace'))
    res = (j.get('chart') or {}).get('result')
    if not res:
        e = (j.get('chart') or {}).get('error')
        return f"ERR {str(e)[:60]}"
    r0 = res[0]
    m = r0.get('meta') or {}
    ts = r0.get('timestamp') or []
    q = ((r0.get('indicators') or {}).get('quote') or [{}])[0]
    n = len(ts)
    nv = sum(1 for v in (q.get('volume') or []) if isinstance(v, (int, float)))
    return f"{m.get('symbol'):<10} px={m.get('regularMarketPrice')} prev={m.get('chartPreviousClose')} bars={n} vol={nv} cur={m.get('currency')} type={m.get('instrumentType')} name={str(m.get('shortName'))[:28]}"

for s in SYMS:
    try:
        print(f"{s:<12}", probe(s))
    except Exception as e:
        print(f"{s:<12} FAIL {str(e)[:70]}")

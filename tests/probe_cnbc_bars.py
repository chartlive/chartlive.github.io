#!/usr/bin/env python3
"""CNBC bars(OHLC 캔들) 후보 심볼 테스트 — 5분봉/일봉 개수·거래량 확인."""
import json, sys, urllib.parse, urllib.request, datetime

BAR_MS = {'1M': 60000, '5M': 300000, '30M': 1800000, '1H': 3600000, '1D': 86400000}
BASE = 'https://ts-api.cnbc.com/harmony/app/bars/'

SYMS = ' '.join(sys.argv[1:]).split() if len(sys.argv) > 1 else """
@SP.1 @ND.1 @DJ.1 @NK.1 @CL.1 @LCO.1 @NG.1 @GC.1 @SI.1 @HG.1 @PL.1 @PA.1 @RB.1 @HO.1
@C.1 @S.1 @W.1 @KW.1 @KC.1 @SB.1 @CT.1 @CC.1 @OJ.1 @LC.1 @LH.1 @FC.1 @LBR.1 @RR.1
@US.1 @TY.1 @FV.1 @TU.1 @DX.1 @URO.1 @JY.1 @BP.1
""".split()

def stamp(ms):
    d = datetime.datetime.utcfromtimestamp(ms / 1000)
    return d.strftime('%Y%m%d%H%M%S')

def bars(sym, bar, days):
    unit = BAR_MS[bar]
    now = int(datetime.datetime.now().timestamp() * 1000)
    s = (now - days * 86400e3) // unit * unit
    e = now // unit * unit
    url = f"{BASE}{urllib.parse.quote(sym, safe='@')}/{bar}/{stamp(s)}/{stamp(e)}/adjusted/UTC.json"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.loads(r.read().decode('utf-8', 'replace'))
    b = j.get('barData', {}).get('priceBars')
    return b or []

for s in SYMS:
    try:
        b5 = bars(s, '5M', 1.15)
        vol = sum(1 for x in b5 if x.get('volume') not in (None, '', '0'))
        bd = bars(s, '1D', 40)
        print(f"{s:<10} 5M={len(b5):<4} vol5={vol:<4} 1D={len(bd):<3} sample={str(b5[-1])[:120] if b5 else '-'}")
    except Exception as e:
        print(f"{s:<10} FAIL {str(e)[:80]}")

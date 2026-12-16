#!/usr/bin/env python3
"""CNBC quote 후보 심볼 대량 테스트 — 실제 값이 오는 심볼만 선별."""
import json, sys, urllib.parse, urllib.request

SYMS = ' '.join(sys.argv[1:]).split() or """
@ND.1 @SP.1 @DJ.1 @RTY.1 @NIY.1 @NK.1 @STX50.1 @STX.1 @FDX.1 @FDAX.1 @DAX.1 @HSI.1 @HSIQ.1 @K200.1 @KOSPI.1
@CL.1 @LCO.1 @NG.1 @GC.1 @SI.1 @HG.1 @PL.1 @PA.1 @RB.1 @HO.1
@C.1 @S.1 @W.1 @KW.1 @KC.1 @SB.1 @CT.1 @CC.1 @OJ.1 @LE.1 @HE.1
@US.1 @TY.1 @FV.1 @TU.1 @ED.1 @US10Y.1 @ZN.1 @ZB.1 @ZF.1 @ZT.1
@DX.1 @EC.1 @JY.1 @BP.1 @AD.1 @CD.1 @SF.1 @6E.1 @6J.1
""".split()

def fetch(syms):
    url = ('https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols='
           + urllib.parse.quote('|'.join(syms), safe='|@')
           + '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))

ok, bad = [], []
for i in range(0, len(SYMS), 20):
    chunk = SYMS[i:i+20]
    try:
        j = fetch(chunk)
    except Exception as e:
        print('CHUNK FAIL', chunk[:3], e); continue
    lst = j.get('FormattedQuoteResult', {}).get('FormattedQuote')
    if isinstance(lst, dict):
        lst = [lst]
    got = {}
    for q in lst or []:
        got[q.get('symbol')] = q
    for s in chunk:
        q = got.get(s)
        if not q:
            bad.append((s, 'no entry')); continue
        if q.get('code') != 0:
            bad.append((s, f"code={q.get('code')} {q.get('symbolName','')}")); continue
        if not q.get('last'):
            bad.append((s, 'no last')); continue
        ok.append((s, q.get('symbolName'), q.get('last'), q.get('change'), q.get('change_pct'), q.get('curmktstatus'), q.get('last_time'), q.get('realTime')))

print('=== OK', len(ok), '===')
for r in ok:
    print('%-12s | %-34s | %12s | %9s | %7s | %-10s | %s | rt=%s' % r)
print('=== BAD', len(bad), '===')
for r in bad:
    print('%-12s %s' % r)

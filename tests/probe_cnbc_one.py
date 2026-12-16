#!/usr/bin/env python3
"""CNBC 단일 심볼 원문 필드 확인 + 후보 2차 심볼 테스트."""
import json, sys, urllib.parse, urllib.request

def fetch_one(sym):
    url = ('https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols='
           + urllib.parse.quote(sym, safe='@|')
           + '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1')
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))

if __name__ == '__main__':
    for sym in sys.argv[1:] or ['@RTY.1']:
        try:
            j = fetch_one(sym)
            lst = j.get('FormattedQuoteResult', {}).get('FormattedQuote')
            q = lst[0] if isinstance(lst, list) and lst else lst
            print('---', sym)
            print(json.dumps(q, ensure_ascii=False, indent=1)[:1400])
        except Exception as e:
            print('---', sym, 'FAIL', e)

#!/usr/bin/env python3
"""IndexNow 핑 — 마켓라이브(marketlive.kr) 변경 URL을 Bing·Naver 등 IndexNow 파트너 엔진에 즉시 제출한다 (v4.12.8).

  사용: python3 tools/indexnow_ping.py            # 사이트맵의 정적 URL 6개 제출
        python3 tools/indexnow_ping.py URL ...    # 지정 URL만 제출

키 파일은 저장소 루트의 `{key}.txt` (https://marketlive.kr/{key}.txt 로 200 서빙) 이고,
배포(GitHub Pages 빌드 완료) 뒤에 실행해야 한다.
응답: api.indexnow.org 200/202 = 접수, 422 = URL/키 불일치, 403 = 키 파일 미확인.
"""
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

BASE = pathlib.Path(__file__).resolve().parent.parent
HOST = 'marketlive.kr'
ENDPOINT = 'https://api.indexnow.org/indexnow'


def find_key() -> str:
    for p in sorted(BASE.glob('*.txt')):
        t = p.read_text(encoding='utf-8').strip()
        if re.fullmatch(r'[0-9a-f]{32}', t) and p.name == t + '.txt':
            return t
    raise SystemExit('IndexNow 키 파일({32자리 hex}.txt)을 찾지 못했습니다.')


def sitemap_urls() -> list:
    xml = (BASE / 'sitemap.xml').read_text(encoding='utf-8')
    return re.findall(r'<loc>(.*?)</loc>', xml)


def main() -> int:
    key = find_key()
    urls = sys.argv[1:] or sitemap_urls()
    payload = {
        'host': HOST,
        'key': key,
        'keyLocation': f'https://{HOST}/{key}.txt',
        'urlList': urls,
    }
    req = urllib.request.Request(
        ENDPOINT,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json; charset=utf-8', 'User-Agent': 'Mozilla/5.0'},
        method='POST',
    )
    try:
        r = urllib.request.urlopen(req, timeout=30)
        print('IndexNow', r.status, '제출', len(urls), '개:')
    except urllib.error.HTTPError as e:
        print('IndexNow 실패', e.code, e.read()[:300])
        return 1
    for u in urls:
        print('  -', u)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

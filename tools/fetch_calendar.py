#!/usr/bin/env python3
"""data/calendar.json — 증시 캘린더 자동 수집 (표준 라이브러리만)

  · 출처: ForexFactory 공개 주간 일정 JSON
      https://nfs.faireconomy.media/ff_calendar_thisweek.json  (이번 주)
      https://nfs.faireconomy.media/ff_calendar_nextweek.json  (다음 주 · 응답할 때만)
    받은 그대로를 KST 로 바꿔 담는다(하드코딩 없음). 응답하지 않으면 이번 주만 쓴다.
  · data/official.json 의 공식 확인 일정(한국거래소·한국은행·연준·BLS)을 함께 병합한다.
  · GitHub Actions(.github/workflows/update-calendar.yml)가 하루 4회 실행하고,
    로컬에서도 `python3 tools/fetch_calendar.py` 로 그대로 돌릴 수 있다.

사용:
  python3 tools/fetch_calendar.py                 # 내려받아 data/calendar.json 갱신
  python3 tools/fetch_calendar.py --raw 파일.json  # 이미 받아 둔 FF 응답으로 생성(검증용)
  python3 tools/fetch_calendar.py --check         # 쓰지 않고 결과만 확인
"""
import argparse
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = pathlib.Path(__file__).resolve().parent.parent
OUT = BASE / 'data' / 'calendar.json'
OFFICIAL = BASE / 'data' / 'official.json'
NEXTWEEK_FALLBACK = BASE / 'data' / 'ff_nextweek.json'   # v4.10.1 · nextweek 피드가 404 로 응답하지 않을 때 쓰는 백업(FF 캘린더 페이지에서 추출)

FEEDS = [
    ('thisweek', 'https://nfs.faireconomy.media/ff_calendar_thisweek.json'),
    ('nextweek', 'https://nfs.faireconomy.media/ff_calendar_nextweek.json'),
]
KST = timezone(timedelta(hours=9))
UA = 'MarketLive-calendar/1.0 (+https://chartlive.github.io/)'


def get(url, tries=3, wait=4):
    """FF CDN 은 같은 IP 로 몰리면 429 를 준다 — 조금 쉬었다 다시 시도한다."""
    last = ''
    for i in range(tries):
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read().decode('utf-8', 'replace')
            if body.lstrip().startswith('['):
                return body
            last = 'not-json(%d bytes)' % len(body)
        except urllib.error.HTTPError as e:
            last = 'HTTP %d' % e.code
            if e.code not in (429, 500, 502, 503, 504):
                break
        except Exception as e:                       # timeout · dns · ssl
            last = type(e).__name__
        if i < tries - 1:
            time.sleep(wait * (i + 1))
    print('  · skip %s (%s)' % (url.rsplit('/', 1)[-1], last), file=sys.stderr)
    return ''


def kst_of(iso):
    """'2026-12-17T08:30:00-05:00' → KST datetime"""
    dt = datetime.fromisoformat(iso)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(KST)


HOLIDAY_RE = re.compile(r'bank holiday|증시 휴장|휴장', re.I)


def dedupe_holidays(events):
    """v4.12.29 · 같은 날 같은 통화(국가)의 휴장 일정은 한 줄로 — FF 가 국가별·시각별로 여러 번 내려준다.
    예) 12/25 EUR: Bank Holiday 15:00 + French 16:01 + German 16:02 + Italian 16:03 → 한 줄."""
    events = sorted(events, key=lambda e: (e.get('date') or '', e.get('time') or '00:00', e.get('country') or ''))
    out, seen = [], set()
    for e in events:
        if HOLIDAY_RE.search(str(e.get('title') or '')):
            key = (e.get('date'), e.get('country'))
            if key in seen:
                continue
            seen.add(key)
        out.append(e)
    return out


def norm_ff(raw):
    out = []
    for e in raw:
        if not isinstance(e, dict):
            continue
        title = str(e.get('title') or '').strip()
        iso = str(e.get('date') or '').strip()
        if not title or not iso:
            continue
        try:
            d = kst_of(iso)
        except ValueError:
            continue
        impact = str(e.get('impact') or 'Low').capitalize()
        if impact not in ('High', 'Medium', 'Low'):
            impact = 'Low'
        out.append({
            'date': d.strftime('%Y-%m-%d'),
            'time': d.strftime('%H:%M'),
            'kst': d.isoformat(),
            'country': str(e.get('country') or '').strip() or 'ALL',
            'title': title,
            'impact': impact,
            'previous': str(e.get('previous') or '').strip(),
            'forecast': str(e.get('forecast') or '').strip(),
            'actual': str(e.get('actual') or '').strip(),
        })
    return out


def norm_official(doc):
    out = []
    for e in doc.get('events', []):
        date = str(e.get('date') or '')
        time_s = str(e.get('time') or '')
        if not date:
            continue
        iso = '%sT%s:00+09:00' % (date, time_s or '00:00')
        out.append({
            'date': date,
            'time': time_s,
            'kst': iso,
            'country': e.get('country') or 'KR',
            'tag': e.get('tag') or '',
            'title': e.get('title') or {},
            'impact': e.get('impact') or 'High',
            'previous': '', 'forecast': '', 'actual': '',
            'allDay': bool(e.get('allDay')),
            'note': e.get('note') or {},
            'official': True,
            'source': e.get('source') or (doc.get('source') or ''),
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', help='이미 받아 둔 FF JSON 파일(검증용)')
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--check', action='store_true', help='파일을 쓰지 않고 결과만 출력')
    a = ap.parse_args()

    ff = []
    got_nextweek = 0
    used_fallback = False
    if a.raw:
        raw = json.loads(pathlib.Path(a.raw).read_text(encoding='utf-8'))
        ff += norm_ff(raw)
        print('  · raw %s → %d' % (pathlib.Path(a.raw).name, len(ff)), file=sys.stderr)
    else:
        for name, url in FEEDS:
            body = get(url)
            if not body:
                continue
            try:
                raw = json.loads(body)
            except json.JSONDecodeError:
                print('  · skip %s (bad json)' % name, file=sys.stderr)
                continue
            got = norm_ff(raw)
            print('  · %s → %d events' % (name, len(got)), file=sys.stderr)
            if name == 'nextweek':
                got_nextweek += len(got)
            ff += got
        # v4.10.1 · 다음 주(nextweek) 피드가 비었으면 로컬 백업을 병합
        if got_nextweek == 0 and NEXTWEEK_FALLBACK.exists():
            try:
                raw = json.loads(NEXTWEEK_FALLBACK.read_text(encoding='utf-8'))
                got = norm_ff(raw)
                print('  · nextweek fallback(%s) → %d events' % (NEXTWEEK_FALLBACK.name, len(got)), file=sys.stderr)
                ff += got
                used_fallback = len(got) > 0
            except Exception as e:
                print('  · skip nextweek fallback (%s)' % type(e).__name__, file=sys.stderr)

    if not ff and not a.raw:
        sys.exit('ForexFactory 응답이 없습니다(차단·점검). data/calendar.json 을 그대로 둡니다.')

    seen, events = set(), []
    for e in ff:
        key = (e['kst'], e['title'], e['country'])
        if key in seen:
            continue
        seen.add(key)
        events.append(e)
    events = dedupe_holidays(events)   # v4.12.29 · 같은 날 같은 국가의 휴장 중복 제거

    official = []
    if OFFICIAL.exists():
        official = norm_official(json.loads(OFFICIAL.read_text(encoding='utf-8')))
    events += official

    events.sort(key=lambda e: (e['date'], e['time'] or '00:00', 0 if e.get('official') else 1,
                               0 if e['impact'] == 'High' else 1 if e['impact'] == 'Medium' else 2))

    doc = {
        'updatedAt': datetime.now(KST).replace(microsecond=0).isoformat(),
        'source': 'ForexFactory 주간 일정 JSON(nfs.faireconomy.media) · KST 변환'
                  + (' · 다음 주 일정은 FF 캘린더 페이지 추출 백업(data/ff_nextweek.json)' if used_fallback else '')
                  + (' · 공식 확인 일정 %d건 병합(한국거래소·한국은행·연준·BLS·미장 휴장·선물옵션 만기)' % len(official) if official else ''),
        'counts': {
            'events': len(events),
            'high': sum(1 for e in events if e['impact'] == 'High'),
            'official': len(official),
        },
        'events': events,
    }
    body = json.dumps(doc, ensure_ascii=False)
    # 한 줄에 일정 하나씩 — 커밋 diff 를 읽을 수 있게
    body = body.replace('{"date":', '\n{"date":')

    print('  = %d events (%d High, %d official)' % (len(events), doc['counts']['high'], len(official)), file=sys.stderr)
    if a.check:
        print(body[:600])
        return
    pathlib.Path(a.out).write_text(body + '\n', encoding='utf-8')
    out = pathlib.Path(a.out)
    try:
        out = out.relative_to(BASE)
    except ValueError:
        pass
    print('  → %s' % out, file=sys.stderr)


if __name__ == '__main__':
    main()

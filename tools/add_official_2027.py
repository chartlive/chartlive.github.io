#!/usr/bin/env python3
"""data/official.json 에 2027년 1년치 증시·거시 핵심 일정을 보강한다 (v4.10.1).

기존 events(FOMC·금통위·CPI·NFP·PCE·KRX 개장/폐장)는 유지하고,
아래를 추가/수정한다:
  · 2027 FOMC 10월(10/28) → 전략회의(금리결정 없음) 로 정정
  · 한국거래소 휴장일 (2027)
  · 미국 NYSE 휴장일 (2027) + 조기마감
  · 한국 선물옵션 만기일 (2027 · 규칙 기반 도출 → 제목에 '(예정)')
  · 미국 쿼드러플 위칭 (2027 · 3·6·9·12월)
  · 한국은행 금융안정회의 (2027 · 예정)
  · 2026-12-28 배당 매수 마지막 날 (12/29 배당락 전날)
같은 (date, tag, ko title) 일정이 이미 있으면 중복으로 넣지 않는다.
"""
import json
import pathlib
from datetime import datetime, timedelta, timezone

BASE = pathlib.Path(__file__).resolve().parent.parent
OFFICIAL = BASE / 'data' / 'official.json'
KST = timezone(timedelta(hours=9))

SRC_KR_HOL = '우주항공청 2027 월력요항(공휴일) + KRX 업무규정(2026-12 보도자료)'
SRC_US_HOL = 'NYSE 2027 휴장일 공지'
SRC_KR_EXP = 'KRX 선물옵션 만기일 규칙(둘째 목요일 · 휴장일이면 앞당김)으로 도출'
SRC_US_WITCH = '미국 쿼드러플 위칭(3·6·9·12월 셋째 금요일)'
SRC_BOK_FS = '한국은행 2027 금융안정회의 일정(예정)'
SRC_FED_2027 = '연준 FOMC 2027 회의 일정(2026-11-12 발표 · 날짜 예정)'
SRC_DIV = '한국거래소 결산배당 배당락 기준(12/29 배당락 → 12/28 매수)'


def ev(date, time_s, all_day, country, tag, impact, ko, en, zh, ja, note_ko, source, note_en=None, note_zh=None, note_ja=None):
    return {
        'date': date, 'time': time_s, 'allDay': all_day, 'country': country, 'tag': tag,
        'impact': impact,
        'title': {'ko': ko, 'en': en, 'zh': zh, 'ja': ja},
        'note': {'ko': note_ko, 'en': note_en or note_ko, 'zh': note_zh or note_en or note_ko, 'ja': note_ja or note_en or note_ko},
        'source': source,
    }


ADD = []
# ── 2026-12-28 배당 매수 마지막 날 ──
ADD.append(ev('2026-12-28', '', True, 'KR', 'KRX', 'Medium',
              '12월 결산 배당 매수 마지막 날 (배당락 전날)',
              'Last day to buy for December dividends (day before ex-dividend)',
              '12月结算分红买入最后一天（除息前日）', '12月決算配当の買付最終日（配当落ち前日）',
              '12월 결산배당을 받으려면 오늘(12/28)까지 매수해야 해요. 내일(12/29)은 배당락일.',
              SRC_DIV,
              'To receive the December settlement dividend, buy by today (12/28). Tomorrow (12/29) is ex-dividend day.',
              '要领取12月结算股息，须在今日（12/28）前买入。明日（12/29）为除息日。',
              '12月決算配当を受け取るには本日(12/28)までに買付が必要です。明日(12/29)は配当落ち日です。'))

# ── 한국거래소 휴장일 2027 ──
KR_HOL_2027 = [
    ('2027-01-01', '신정 휴장 (한국거래소·넥스트레이드)', "New Year's Day holiday (KRX · Nextrade closed)", '元旦休市（韩国交易所·Nextrade）', '元日休場（韓国取引所・ネクストレード）', '신정 연휴로 국내 증시·파생 모두 휴장이에요.', 'KR'),
    ('2027-02-05', '설 연휴 휴장 (한국거래소·넥스트레이드)', 'Seollal holiday (KRX · Nextrade closed)', '春节连休休市（韩国交易所·Nextrade）', '旧正月連休休場（韓国取引所・ネクストレード）', '설 연휴 첫날로 국내 증시가 쉬어요. 설 당일은 2/6(토), 2/8(월) 대체휴일까지 휴장.', 'KR'),
    ('2027-02-08', '설 대체공휴일 휴장 (한국거래소·넥스트레이드)', 'Seollal substitute holiday (KRX · Nextrade closed)', '春节替代公休休市（韩国交易所·Nextrade）', '旧正月振替休日休場（韓国取引所・ネクストレード）', '설 연휴 대체공휴일이에요. 2/9(화)부터 정상 거래.', 'KR'),
    ('2027-03-01', '삼일절 휴장 (한국거래소·넥스트레이드)', 'Independence Movement Day holiday', '三一节休市（韩国交易所·Nextrade）', '三一節休場（韓国取引所・ネクストレード）', '삼일절 공휴일로 국내 증시 휴장이에요.', 'KR'),
    ('2027-05-03', '노동절 대체공휴일 휴장 (한국거래소·넥스트레이드)', 'Labor Day substitute holiday', '劳动节替代公休休市', '労働節振替休日休場', '5/1(토) 노동절의 대체공휴일이에요.', 'KR'),
    ('2027-05-05', '어린이날 휴장 (한국거래소·넥스트레이드)', "Children's Day holiday", '儿童节休市', 'こどもの日休場', '어린이날 공휴일로 국내 증시 휴장이에요.', 'KR'),
    ('2027-05-13', '부처님오신날 휴장 (한국거래소·넥스트레이드)', "Buddha's Birthday holiday", '佛诞节休市', '釈迦誕生日休場', '부처님오신날 공휴일 휴장. 선물옵션 만기도 하루 앞당겨져 5/12(수)에 열려요.', 'KR'),
    ('2027-08-16', '광복절 대체공휴일 휴장 (한국거래소·넥스트레이드)', 'Liberation Day substitute holiday', '光复节替代公休休市', '光復節振替休日休場', '8/15(일) 광복절의 대체공휴일이에요.', 'KR'),
    ('2027-09-14', '추석 연휴 휴장 (한국거래소·넥스트레이드)', 'Chuseok holiday (day 1)', '中秋连休休市（第1天）', '秋夕連休休場（1日目）', '추석 연휴 첫날로 국내 증시가 쉬어요(9/14~16).', 'KR'),
    ('2027-09-15', '추석 휴장 (한국거래소·넥스트레이드)', 'Chuseok holiday (Chuseok day)', '中秋休市（中秋当天）', '秋夕休場（秋夕当日）', '추석 당일이에요. 9/17(금)부터 정상 거래.', 'KR'),
    ('2027-09-16', '추석 연휴 휴장 (한국거래소·넥스트레이드)', 'Chuseok holiday (day 3)', '中秋连休休市（第3天）', '秋夕連休休場（3日目）', '추석 연휴 마지막 휴장일이에요.', 'KR'),
    ('2027-10-04', '개천절 대체공휴일 휴장 (한국거래소·넥스트레이드)', 'National Foundation Day substitute holiday', '开天节替代公休休市', '開天節振替休日休場', '10/3(일) 개천절의 대체공휴일이에요.', 'KR'),
    ('2027-10-11', '한글날 대체공휴일 휴장 (한국거래소·넥스트레이드)', 'Hangul Day substitute holiday', '韩文节替代公休休市', 'ハングルの日振替休日休場', '10/9(토) 한글날의 대체공휴일이에요.', 'KR'),
    ('2027-12-27', '성탄절 대체공휴일 휴장 (한국거래소·넥스트레이드)', 'Christmas substitute holiday', '圣诞节替代公休休市', 'クリスマス振替休日休場', '12/25(토) 성탄절의 대체공휴일이에요.', 'KR'),
    ('2027-12-31', '연말 휴장 (한국거래소·넥스트레이드)', 'Year-end holiday (KRX · Nextrade closed)', '年末休市（韩国交易所·Nextrade）', '年末休場（韓国取引所・ネクストレード）', '2027년 마지막 거래일은 12/30(목)이에요.', 'KR'),
]
for d, ko, en, zh, ja, note, c in KR_HOL_2027:
    ADD.append(ev(d, '', True, 'KR', 'KRX-휴장', 'High', ko, en, zh, ja, note, SRC_KR_HOL))

# ── 미국 NYSE 휴장일 2027 ──
US_HOL_2027 = [
    ('2027-01-01', "New Year's Day", '신정', '元旦', '元日', '미국 증시 휴장이에요.'),
    ('2027-01-18', 'Martin Luther King Jr. Day', '마틴 루터 킹 데이', '马丁·路德·金纪念日', 'キング牧師記念日', '미국 증시 휴장이에요.'),
    ('2027-02-15', "Presidents' Day", '대통령의 날', '总统日', '大統領の日', '미국 증시 휴장이에요.'),
    ('2027-03-26', 'Good Friday', '성금요일', '耶稣受难日', '聖金曜日', '미국 증시 휴장이에요.'),
    ('2027-05-31', 'Memorial Day', '메모리얼 데이', '阵亡将士纪念日', 'メモリアルデー', '미국 증시 휴장이에요.'),
    ('2027-06-18', 'Juneteenth (observed)', '준틴스 대체휴일', '六月节（补休）', 'ジューンティーンス（振替）', '6/19(토) 준틴스의 대체 휴장일이에요.'),
    ('2027-07-05', 'Independence Day (observed)', '독립기념일 대체휴일', '独立日（补休）', '独立記念日（振替）', '7/4(일) 독립기념일의 대체 휴장일이에요.'),
    ('2027-09-06', 'Labor Day', '노동절', '劳动节', 'レイバーデー', '미국 증시 휴장이에요.'),
    ('2027-11-25', 'Thanksgiving Day', '추수감사절', '感恩节', '感謝祭', '미국 증시 휴장이에요. 다음 날 11/26은 13:00 ET 조기 마감.'),
    ('2027-12-24', 'Christmas Day (observed)', '크리스마스 대체휴일', '圣诞节（补休）', 'クリスマス（振替）', '12/25(토) 크리스마스의 대체 휴장일이에요.'),
]
for d, ko, zh, ja, note in [(x[0], x[2], x[3], x[4], x[5]) for x in US_HOL_2027]:
    pass
for d, en, ko, zh, ja, note in US_HOL_2027:
    ADD.append(ev(d, '', True, 'US', 'NYSE-휴장', 'High', '미국 증시 휴장 · ' + ko, 'US market holiday · ' + en, '美股休市 · ' + zh, '米国株休場 · ' + ja, note, SRC_US_HOL))

# ── 미국 조기 마감 ──
ADD.append(ev('2027-11-26', '03:00', False, 'US', 'NYSE', 'Medium',
              '미국 증시 조기 마감 (13:00 ET · KST 03:00)',
              'US early close (1:00 PM ET · 03:00 KST)', '美股提前收盘（美东13:00）', '米国株短縮取引（ET 13:00）',
              '추수감사절 다음 날은 미 동부 13:00에 장이 마감해요.', SRC_US_HOL))

# ── 한국 선물옵션 만기일 2027 (규칙 도출 · 예정) ──
KR_EXP_2027 = [
    ('2027-01-14', False), ('2027-02-11', False), ('2027-03-11', True), ('2027-04-08', False),
    ('2027-05-12', False), ('2027-06-10', True), ('2027-07-08', False), ('2027-08-12', False),
    ('2027-09-09', True), ('2027-10-14', False), ('2027-11-11', False), ('2027-12-09', True),
]
for d, quad in KR_EXP_2027:
    t = ('선물옵션 동시만기일 (예정)' if quad else '선물옵션 만기일 (예정)')
    en = ('Futures & options quadruple witching (tentative)' if quad else 'KR futures & options expiry (tentative)')
    zh = ('期货期权同时到期日（预定）' if quad else '期货期权到期日（预定）')
    ja = ('先物オプション同時満期日（予定）' if quad else '先物オプション満期日（予定）')
    note = ('둘째 목요일 규칙으로 도출한 예정일이에요. 동시만기라 변동성이 커질 수 있어요.' if quad else '둘째 목요일 규칙으로 도출한 예정일이에요. 5월은 부처님오신날(5/13) 전날로 앞당겨졌어요.' if d == '2027-05-12' else '둘째 목요일 규칙으로 도출한 예정일이에요.')
    ADD.append(ev(d, '', True, 'KR', '만기', 'High', t, en, zh, ja, note, SRC_KR_EXP))

# ── 미국 쿼드러플 위칭 2027 ──
for d in ['2027-03-19', '2027-06-17', '2027-09-17', '2027-12-17']:
    ADD.append(ev(d, '', True, 'US', '위칭', 'High',
                  '미국 쿼드러플 위칭 (예정)', 'US quadruple witching (tentative)', '美股四巫日（预定）', '米国クアドラプル・ウィッチング（予定）',
                  '3·6·9·12월 셋째 금요일 규칙의 예정일이에요. 선물·옵션 동시만기로 변동성이 커질 수 있어요.', SRC_US_WITCH))

# ── 한국은행 금융안정회의 2027 (예정) ──
for d in ['2027-03-25', '2027-06-23', '2027-09-23', '2027-12-23']:
    ADD.append(ev(d, '10:00', False, 'KR', 'BOK', 'Medium',
                  '한국은행 금융안정회의 (예정)', 'BOK Financial Stability Meeting (tentative)', '韩国银行金融稳定会议（预定）', '韓国銀行 金融安定会議（予定）',
                  '금리 결정은 없는 금융안정 점검 회의예요(기준금리 결정은 금통위).', SRC_BOK_FS))


def main():
    doc = json.loads(OFFICIAL.read_text(encoding='utf-8'))
    evs = doc.get('events', [])
    # 1) FOMC 2027-10-28 → 전략회의(금리결정 없음)
    for e in evs:
        if e.get('date') == '2027-10-28' and e.get('tag') == 'FED':
            e['title']['ko'] = '미국 FOMC 전략회의 (금리결정 없음 · 예정)'
            e['title']['en'] = 'US FOMC strategy meeting (no rate decision · tentative)'
            e['title']['zh'] = '美联储FOMC战略会议（无利率决定·预定）'
            e['title']['ja'] = '米FOMC戦略会議（金利決定なし・予定）'
            nt = e.setdefault('note', {})
            nt['ko'] = '10월 회의는 금리결정 없이 전략만 논의하는 회의예요(연준 2027 일정).'
            for k in ('en', 'zh', 'ja'):
                nt.setdefault(k, nt['ko'])
            e['source'] = SRC_FED_2027
        elif e.get('date', '').startswith('2027') and e.get('tag') == 'FED':
            e['source'] = SRC_FED_2027
            e['title']['ko'] = e['title']['ko'].replace(' (예정)', '') + ' (예정)'
    # 2) 2027 FOMC 제목에 (예정) · 기존 이벤트에도 source
    for e in evs:
        if e.get('date', '').startswith('2027') and not e.get('source'):
            e['source'] = doc.get('source', '')
    # 3) 추가 일정 병합 (date+tag+ko 중복 방지)
    seen = {(e.get('date'), e.get('tag'), (e.get('title') or {}).get('ko') if isinstance(e.get('title'), dict) else str(e.get('title'))) for e in evs}
    base_keys = {(e.get('date'), e.get('tag'), (e.get('title') or {}).get('ko') if isinstance(e.get('title'), dict) else str(e.get('title'))) for e in evs}
    added = 0
    for e in ADD:
        key = (e['date'], e['tag'], e['title']['ko'])
        if key in seen or key in base_keys:
            continue
        # 같은 날짜·태그·비슷한 제목 중복 방지 (예: 2027-01-01 은 기존 KRX 신년 일정이 아닌 휴장일)
        evs.append(e)
        seen.add(key)
        added += 1
    evs.sort(key=lambda x: (x.get('date', ''), x.get('time') or '00:00'))
    doc['events'] = evs
    doc['updatedAt'] = datetime.now(KST).replace(microsecond=0).isoformat()
    doc['source'] = ('한국거래소 2026-12-17 보도자료(연말 시장운영·2027 개장일) · 넥스트레이드 · '
                     '한국은행 금통위·금융안정회의 2027 일정 · 연준 FOMC 2027 · BLS/BEA 2027 발표일정 · '
                     '2027 한국/미국 휴장일 · 선물옵션 만기일(규칙 도출·예정) · 2026-12-19 보강')
    OFFICIAL.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('official.json: +%d events → %d total' % (added, len(evs)))


if __name__ == '__main__':
    main()

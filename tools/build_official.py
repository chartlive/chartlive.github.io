#!/usr/bin/env python3
"""data/official.json — 공식 확인 일정(한국거래소·넥스트레이드·한국은행·연준·BLS)을 만든다.

표준 라이브러리만 쓴다. 근거(모두 공식 발표, 확인일 2026-12-17):
  · 한국거래소 「2026년 연말 시장운영 일정 및 2027년 연초 개장일(1.4) 매매거래시간 안내」 (2026-12-17 보도자료)
      - 2026-12-31 연말 휴장 → 증권·파생상품시장 마지막 거래일 2026-12-30 (결제일에서도 제외)
      - 12월 결산 배당락일 2026-12-29 (배당 받으려면 12-28까지 매수)
      - 2027-01-04 정규시장 10:00 개장(개장식, 1시간 순연) · 파생 09:45 · NXT 프리마켓 미운영
  · 넥스트레이드(NXT): 마지막 거래일 2026-12-30, 12-31 휴장, 2027-01-04 메인마켓 10:00:30 개장
  · 한국은행 금통위 2027 일정(2026-10-29 발표), 연준 FOMC 2027 일정(federalreserve.gov), BLS/OMB 2027 발표일정

실행: python3 tools/build_official.py   → data/official.json
"""
import json
import pathlib

BASE = pathlib.Path(__file__).resolve().parent.parent
OUT = BASE / 'data' / 'official.json'

# ── 한국거래소·넥스트레이드 연말·연초 (2026-12-17 보도자료로 확인) ──────────────
KRX = [
    {
        'date': '2026-12-29', 'time': '', 'allDay': True, 'country': 'KR', 'tag': 'KRX', 'impact': 'High',
        'title': {
            'ko': '배당락일 (12월 결산 법인)',
            'en': 'Ex-dividend day (December settlement)',
            'zh': '除息日（12月结算）',
            'ja': '配当落ち日（12月決算）',
        },
        'note': {
            'ko': '결산배당을 받으려면 12월 28일까지 매수해야 해요.',
            'en': 'Buy by Dec 28 to receive the December dividend.',
            'zh': '若要领取12月结算股息，须在12月28日前买入。',
            'ja': '12月決算の配当を受け取るには12月28日までの買付が必要です。',
        },
    },
    {
        'date': '2026-12-30', 'time': '15:30', 'allDay': False, 'country': 'KR', 'tag': 'KRX', 'impact': 'High',
        'title': {
            'ko': '증시 폐장 · 2026년 마지막 거래일',
            'en': 'Market close · last trading day of 2026',
            'zh': '股市封关 · 2026年最后一个交易日',
            'ja': '大納会 · 2026年最後の取引日',
        },
        'note': {
            'ko': '한국거래소·넥스트레이드 모두 30일이 올해 마지막 거래일이에요. 파생 야간거래(18:00)는 정상 운영.',
            'en': 'Both KRX and Nextrade close 2026 on Dec 30. Derivatives night session (18:00) runs as usual.',
            'zh': '韩国交易所与Nextrade均于30日结束今年交易。衍生品夜盘（18:00）照常运行。',
            'ja': '韓国取引所・ネクストレードとも30日が今年最後の取引日。デリバティブ夜間取引（18:00）は通常どおり。',
        },
    },
    {
        'date': '2026-12-31', 'time': '', 'allDay': True, 'country': 'KR', 'tag': 'KRX', 'impact': 'High',
        'title': {
            'ko': '연말 휴장 (한국거래소·넥스트레이드)',
            'en': 'Year-end holiday (KRX · Nextrade closed)',
            'zh': '年末休市（韩国交易所·Nextrade）',
            'ja': '年末休場（韓国取引所・ネクストレード）',
        },
        'note': {
            'ko': '31일은 휴장일이라 결제일에서도 빠져요. 18:00 파생 야간거래도 쉬어요.',
            'en': 'Market closed and excluded from settlement. Derivatives night session (18:00) also closed.',
            'zh': '31日休市，也不计入结算日。18:00衍生品夜盘亦休市。',
            'ja': '31日は休場日のため決済日からも除外。18:00のデリバティブ夜間取引も休みです。',
        },
    },
    {
        'date': '2027-01-04', 'time': '10:00', 'allDay': False, 'country': 'KR', 'tag': 'KRX', 'impact': 'High',
        'title': {
            'ko': '신년 개장 · 정규장 10시 개장',
            'en': 'New Year opening · regular session at 10:00',
            'zh': '新年开市 · 正场10点开盘',
            'ja': '新年大発会 · 前場は10時開始',
        },
        'note': {
            'ko': '개장식으로 정규장이 1시간 늦은 10:00에 열려요(마감 15:30 그대로). 파생 09:45, NXT는 프리마켓 없이 메인마켓 10:00:30 개장.',
            'en': 'Opening ceremony delays the regular session to 10:00 (close still 15:30). Derivatives 09:45; NXT main market 10:00:30 with no pre-market.',
            'zh': '开盘仪式使正场推迟1小时至10:00（收盘仍为15:30）。衍生品09:45，NXT无盘前、主市场10:00:30开盘。',
            'ja': '大発会のため前場は1時間遅れの10:00開始（引けは15:30）。デリバティブ09:45、NXTはプレマーケットなしでメイン市場10:00:30開始。',
        },
    },
]

# ── 한국은행 금통위 (2027) ─────────────────────────────────────────────────
BOK = ['2027-01-14', '2027-02-25', '2027-04-09', '2027-05-27',
       '2027-07-15', '2027-08-26', '2027-10-15', '2027-11-25']
# ── 연준 FOMC (2027, 둘째 날 14:00 ET = KST 03:00/04:00) ───────────────────
FOMC = [('2027-01-28', '04:00'), ('2027-03-18', '03:00'), ('2027-04-29', '03:00'), ('2027-06-10', '03:00'),
        ('2027-07-29', '03:00'), ('2027-09-16', '03:00'), ('2027-10-28', '03:00'), ('2027-11-18', '04:00')]
# ── BLS CPI · 고용보고서 · PCE (2027, 08:30 ET = KST 21:30/22:30) ─────────
CPI = [('2027-01-13', '22:30'), ('2027-02-11', '22:30'), ('2027-03-10', '22:30'), ('2027-04-13', '21:30'),
       ('2027-05-12', '21:30'), ('2027-06-10', '21:30'), ('2027-07-14', '21:30'), ('2027-08-11', '21:30'),
       ('2027-09-14', '21:30'), ('2027-10-14', '21:30'), ('2027-11-10', '22:30'), ('2027-12-10', '22:30')]
NFP = [('2027-01-08', '22:30'), ('2027-02-05', '22:30'), ('2027-03-05', '22:30'), ('2027-04-02', '21:30'),
       ('2027-05-07', '21:30'), ('2027-06-04', '21:30'), ('2027-07-02', '21:30'), ('2027-08-06', '21:30'),
       ('2027-09-03', '21:30'), ('2027-10-08', '21:30'), ('2027-11-05', '22:30'), ('2027-12-03', '22:30')]
PCE = [('2027-01-28', '22:30'), ('2027-02-25', '22:30'), ('2027-03-31', '21:30'), ('2027-04-29', '21:30'),
       ('2027-05-27', '21:30'), ('2027-06-25', '21:30'), ('2027-07-29', '21:30'), ('2027-08-25', '21:30'),
       ('2027-09-30', '21:30'), ('2027-10-28', '21:30'), ('2027-11-24', '22:30'), ('2027-12-22', '22:30')]

KIND = {
    'bok': ('KR', 'BOK', 'High', {
        'ko': '한국은행 금통위 · 기준금리 결정', 'en': 'Bank of Korea rate decision',
        'zh': '韩国银行金融货币委员会 · 基准利率决定', 'ja': '韓国銀行 金融通貨委員会 · 基準金利決定'}),
    'fomc': ('US', 'FED', 'High', {
        'ko': '미국 FOMC 금리결정', 'en': 'FOMC rate decision',
        'zh': '美联储FOMC利率决议', 'ja': 'FOMC 政策金利発表'}),
    'cpi': ('US', 'BLS', 'High', {
        'ko': '미국 소비자물가(CPI)', 'en': 'US CPI',
        'zh': '美国消费者物价指数(CPI)', 'ja': '米消費者物価指数(CPI)'}),
    'nfp': ('US', 'BLS', 'High', {
        'ko': '미국 고용보고서(비농업)', 'en': 'US non-farm payrolls',
        'zh': '美国非农就业报告', 'ja': '米雇用統計（非農業部門）'}),
    'pce': ('US', 'BEA', 'Medium', {
        'ko': '미국 PCE 물가', 'en': 'US PCE price index',
        'zh': '美国PCE物价指数', 'ja': '米PCE物価指数'}),
}


def ev(date, time, kind):
    country, tag, impact, title = KIND[kind]
    return {'date': date, 'time': time, 'allDay': not time, 'country': country, 'tag': tag,
            'impact': impact, 'title': dict(title)}


def main():
    events = list(KRX)
    events += [ev(d, '10:00', 'bok') for d in BOK]
    events += [ev(d, t, 'fomc') for d, t in FOMC]
    events += [ev(d, t, 'cpi') for d, t in CPI]
    events += [ev(d, t, 'nfp') for d, t in NFP]
    events += [ev(d, t, 'pce') for d, t in PCE]
    events.sort(key=lambda e: (e['date'], e['time'] or '00:00'))
    doc = {
        'updatedAt': '2026-12-17',
        'source': '한국거래소 2026-12-17 보도자료(연말 시장운영·2027 개장일) · 넥스트레이드 · 한국은행 금통위 2027 일정(2026-10-29) · 연준 FOMC 2027 · BLS/BEA 2027 발표일정',
        'events': events,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'{OUT.relative_to(BASE)} · {len(events)} events')


if __name__ == '__main__':
    main()

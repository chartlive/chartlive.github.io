/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 v4.8.28 · 알림·비서·투표·개미 놀이터 위젯 모듈
   ─ 독립 모듈: app.js / index.html / styles.css / sw.js / worker 를 건드리지 않는다.
   ─ 이 파일 하나로 7종 위젯을 만들고, 앱에서는 window.ML_V480 의 mount 함수만 부르면 된다.
   ─ index.html 에 이미 있는 #v480HomeTopSlot · #v480HomeBottomSlot · #v480PlazaSlot · #alertBtn
     슬롯에는 mountIntoSlots(ctx) 한 번이면 전부 붙는다(개별 mount 도 그대로 쓸 수 있다).

   [공개 API · window.ML_V480]
     mountAiAssistant(container, ctx)  → handle   💬 홈 AI 증시 비서
     mountFunWidgets(container, ctx)   → handle   🌊 한강 수온 + 🪙 김치프리미엄
     mountHotRanking(container, ctx)   → handle   🔥 급등·거래대금 TOP 10
     mountMarketPoll(container, ctx)   → handle   🗳️ 내일 증시 1초 투표
     mountPlaza(container, ctx)        → handle   🎡 개미 놀이터 묶음 (대나무숲 + 뇌동 브레이크 + 사주 투자운)
     mountBamboo(container, ctx)       → handle   🔥 실시간 한줄 대나무숲 (익명)
     mountBrake(container, ctx)        → handle   🧘 뇌동매매 브레이크 (10초 숨 고르기)
     mountSaju(container, ctx)         → handle   🔮 오늘의 주식 운세 · 사주 재물운
     mountIntoSlots(ctx)               → handles  index.html 의 v480 슬롯에 알아서 붙이기(선택)
     bindAlertButton(ctx)              → element  헤더 #alertBtn 을 깨우고 알림 설정 연결
     initAlerts(ctx)                   → handle   🔔 푸시 알림 5종 엔진
     openAlertSettings(ctx?)           → element  🔔 알림 설정 모달
     notify(title, body, opts)         → Promise<bool>   opts.inApp=true 일 때만 앱 토스트도 표시
     toast(msg, opts)                  → element|null  앱 토스트(#toast)가 있으면 그것만 띄운다
     setCtx(ctx) / version / _test

   handle = { el, refresh(force), destroy() }

   [ctx · 모두 선택. 없으면 모듈이 워커/공개 API에서 직접 읽는다]
     lang       'ko'|'en'|'zh'|'ja'  (없으면 window.ML.lang() → localStorage → ko)
     worker     워커 베이스 URL (기본 https://chartlive-proxy.chartlive.workers.dev)
     quotes     app.js state.quotes · { id:{p,c,pc} }  (있으면 시세 재요청 없이 사용)
     usd        app.js state.usd · { btc:{p,ch,pc} }
     news       속보 배열 [{title, link, at, source}]   (거시 속보 필터의 1순위)
     calendar   경제 캘린더 배열 [{kst,date,time,title,country,impact}] (없으면 data/calendar.json)
     hangang   {temp, station, time} 미리 받아둔 값
     openDetail(code)   종목 상세 열기 (랭킹·비서에서 호출)
     captureElement(el, name)  PNG 캡처 (계산기 결과 캡처에서 호출, 없으면 내장 렌더러)
     toast(msg)         앱 토스트 (있으면 이것만 쓰고, 없을 때만 모듈 토스트 .w480-toasts)

   [주의]
   · 다크 테마(#0b1120 계열)와 기존 CSS 변수(--card/--line/--tx…)를 그대로 쓴다.
     390px 모바일에서 가로 넘침이 없도록 모든 폭을 %/minmax 로 잡았다.
   · 라벨은 ko/en/zh/ja 4개국어를 파일 안에 내장했다(i18n 사전에 없어도 번역된다).
   · 네트워크가 막히면 각 위젯은 "다시 시도" 버튼이 있는 안내로 떨어지고, 앱은 멈추지 않는다.
   ══════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  const VERSION = '4.10.1';
  const DEFAULT_WORKER = 'https://chartlive-proxy.chartlive.workers.dev';

  /* ── 전역 ctx ─────────────────────────────────────────── */
  let CTX = {};
  function setCtx(ctx) { CTX = Object.assign({}, CTX, ctx || {}); return CTX; }
  function cval(k, d) { return CTX[k] === undefined || CTX[k] === null ? d : CTX[k]; }
  function worker() { return String(cval('worker', DEFAULT_WORKER)).replace(/\/+$/, ''); }

  /* ── 4개국어 사전 ────────────────────────────────────────
     [ko, en, zh, ja] 한 줄씩. 화면에 닿는 문구는 전부 여기를 거친다. */
  const L = {
    /* 공통 */
    brand: ['마켓라이브', 'MarketLive', 'MarketLive', 'マーケットライブ'],
    live: ['실시간', 'LIVE', '实时', 'リアルタイム'],
    free: ['무료', 'Free', '免费', '無料'],
    asof: ['기준', 'as of', '截至', '時点'],
    src: ['출처', 'source', '来源', '出典'],
    retry: ['다시 시도', 'Retry', '重试', '再試行'],
    loading: ['불러오는 중…', 'Loading…', '加载中…', '読み込み中…'],
    failNet: ['지금은 값을 못 받았어요', 'Could not load right now', '暂时无法获取数据', '今は取得できません'],
    close: ['닫기', 'Close', '关闭', '閉じる'],
    up: ['상승', 'Up', '上涨', '上昇'],
    down: ['하락', 'Down', '下跌', '下落'],
    flat: ['보합', 'Flat', '持平', '変わらず'],
    openDetail: ['상세 차트', 'Open chart', '查看图表', 'チャートを開く'],
    kwon: ['원', 'KRW', '韩元', 'ウォン'],
    eok: ['억원', '100M KRW', '亿韩元', '億ウォン'],

    /* 💬 AI 비서 */
    aiTitle: ['AI 증시 비서', 'AI Market Assistant', 'AI 行情助手', 'AI 相場アシスタント'],
    aiSub: ['무료 · 한도 0 · 실시간 데이터', 'Free · no quota · live data', '免费 · 无限额 · 实时数据', '無料・回数制限なし・実データ'],
    aiPh: ['안랩·모더나·코스피 수급·투자 질문 뭐든 물어보세요', 'AhnLab · Moderna · KOSPI flows · any investing question', '安랩·모더나·韩综指供需… 投资问题都可以问', 'アンラップ・モデルナ・コスピ需給… 投資の質問は何でも'],
    aiSend: ['전송', 'Send', '发送', '送信'],
    aiThink: ['분석 중…', 'Analyzing…', '分析中…', '分析中…'],
    aiScan: ['실시간 데이터 모으는 중…', 'Gathering live data…', '正在收集实时数据…', '実データを収集中…'],
    aiNoAi: ['AI 없이 실시간 팩트로 정리', 'Live facts (AI off)', '以实时数据整理', '実データで整理'],
    aiDown: ['AI가 잠깐 쉬는 중이라 실시간 팩트로만 답할게요.', 'AI is resting — here are the live facts.', 'AI 暂时休息，先看实时数据。', 'AIが休憩中 — 実データでお答えします。'],
    aiFacts: ['실시간 팩트', 'Live facts', '实时数据', '実データ'],
    aiSay: ['이렇게 물어보세요', 'Try asking', '可以这样问', 'こう聞いてください'],
    aiNo: ['지금은 그 종목의 실시간 값을 못 받았어요. 잠시 뒤 다시 물어봐 주세요.', 'Could not load live data for that one. Try again in a moment.', '暂时拿不到该股的实时数据，请稍后再问。', '今はその銘柄の実データを取得できません。少し後で再度お尋ねください。'],
    aiYou: ['나', 'You', '我', '私'],
    aiQ1: ['안랩 어때?', 'How is AhnLab?', '安랩怎么样？', 'アンラップはどう？'],
    aiQ2: ['코스피 수급 어때?', 'KOSPI investor flows?', '韩综指供需如何？', 'コスピの需給は？'],
    aiQ3: ['오늘 주요 일정', "Today's key events", '今日主要日程', '今日の主な予定'],
    aiQ4: ['한강 물 온도 몇도야?', 'Han river water temp?', '汉江水温多少？', '漢江の水温は？'],
    /* v4.8.1 · 추천 칩 확장 (12개) */
    aiQ5: ['🔥 오늘 급등 TOP 5', '🔥 Top 5 gainers', '🔥 今日涨幅 Top 5', '🔥 本日の上昇 Top 5'],
    aiQ6: ['💰 거래대금 TOP 5', '💰 Top 5 by turnover', '💰 成交额 Top 5', '💰 売買代金 Top 5'],
    aiQ7: ['🇺🇸 미증시·나스닥 어때?', '🇺🇸 US markets · Nasdaq?', '🇺🇸 美股·纳斯达克如何？', '🇺🇸 米国株・ナスダックは？'],
    aiQ8: ['🪙 비트코인·김프', '🪙 Bitcoin · Kimchi premium', '🪙 比特币·泡菜溢价', '🪙 ビットコイン・キムチプレミアム'],
    aiQ9: ['💵 환율 얼마야?', '💵 Exchange rates?', '💵 汇率多少？', '💵 為替は？'],
    aiQ10: ['💾 D램 현물가', '💾 DRAM spot price', '💾 DRAM现货价', '💾 DRAM現物価格'],
    aiQ11: ['📊 코스닥·선물 수급', '📊 KOSDAQ · futures flows', '📊 科斯达克·期货供需', '📊 コスダック・先物需給'],
    aiQ12: ['📰 오늘 주요 속보', "📰 Today's top news", '📰 今日主要快讯', '📰 今日の主要速報'],
    /* v4.8.1 · AI 비서 확장 명령 응답 */
    aiRkUpT: ['오늘 급등 TOP 5', 'Top 5 gainers today', '今日涨幅 Top 5', '本日の上昇 Top 5'],
    aiRkValT: ['오늘 거래대금 TOP 5', 'Top 5 by turnover today', '今日成交额 Top 5', '本日の売買代金 Top 5'],
    aiRkUpSay: ['오늘 가장 많이 오른 종목이에요. 추격 매수 전에 거래량과 재료를 꼭 확인하세요.', "Today's biggest gainers. Check volume and news before chasing.", '今日涨幅最大的个股。追高前请确认成交量与消息面。', '本日最も上昇した銘柄です。追い買い前に出来高と材料を確認しましょう。'],
    aiRkValSay: ['거래대금이 가장 큰 종목이에요. 돈이 몰리는 쪽이라 수급을 보기 좋아요.', 'Most-traded stocks by value. Money flows here — good for reading supply and demand.', '成交额最大的个股，资金聚集处，便于观察供需。', '売買代金が最も大きい銘柄です。資金が集まる所なので需給を見るのに良いです。'],
    aiLimitTag: ['상한가', 'limit-up', '涨停', 'ストップ高'],
    aiUsT: ['🇺🇸 미증시', '🇺🇸 US markets', '🇺🇸 美股', '🇺🇸 米国株'],
    aiUsSay: ['전일 미국 증시 마감 기준이에요. 지수 등락과 함께 방향을 봐 주세요.', 'Levels from the latest US close. Watch the index moves together.', '以上一交易日美股收盘为准，请结合指数涨跌观察方向。', '直近の米国市場終値ベースです。指数の変動と合わせて方向を見てください。'],
    aiFxT: ['💵 환율', '💵 Exchange rates', '💵 汇率', '💵 為替'],
    aiFxSay: ['원/달러는 브라우저 실시간, 나머지는 앱 시세 기준이에요.', 'USD/KRW is live from the browser; the rest come from the app quotes.', '美元/韩元为浏览器实时报价，其余为应用行情。', 'ドル/ウォンはブラウザのリアルタイム、他はアプリの相場基準です。'],
    aiDramT: ['💾 D램 현물가', '💾 DRAM spot price', '💾 DRAM现货价', '💾 DRAM現物価格'],
    aiDramFlash: ['낸드 플래시', 'NAND flash', 'NAND闪存', 'NANDフラッシュ'],
    aiDramSay: ['DRAMeXchange 공개 현물가(달러)예요. 등락률은 전일 대비예요.', 'Public DRAMeXchange spot prices (USD). Change is vs the prior day.', 'DRAMeXchange公开现货价（美元），涨跌幅为较前一交易日。', 'DRAMeXchangeの公開現物価格（ドル）です。騰落率は前日比です。'],
    aiNewsT: ['📰 오늘 주요 속보', "📰 Today's top news", '📰 今日主要快讯', '📰 今日の主要速報'],
    aiNewsSay: ['최신 순으로 핵심 기사만 추렸어요. 제목을 누르면 원문으로 이동해요.', 'Latest headlines only — tap a title to open the original.', '按最新排序精选核心报道，点击标题可打开原文。', '最新順に主要記事のみ。タイトルを押すと原文が開きます。'],
    aiNewsNone: ['최근 기사를 못 불러왔어요. 잠시 뒤 다시 물어봐 주세요.', 'Could not load recent news. Try again shortly.', '暂时无法获取最新新闻，请稍后再问。', '最新ニュースを取得できません。しばらくして再度お尋ねください。'],
    aiHelpT: ['이렇게 물어볼 수 있어요', 'What you can ask', '可以这样问', 'こんなことを聞けます'],
    aiHelpSay: ['종목명·지수·코인 이름이나 위 명령어를 그대로 입력해 보세요. 한도는 0이에요.', 'Type a stock, index or coin name — or any command above. No quota used.', '输入个股、指数或币种名称，或直接用上面的命令。不消耗额度。', '銘柄名・指数・コイン名、または上のコマンドをそのまま入力してください。回数制限なしです。'],
    aiHelp1: ['종목·지수·코인', 'Stocks · indices · coins', '个股·指数·币种', '銘柄・指数・コイン'],
    aiHelp2: ['수급 (코스피·코스닥·선물)', 'Flows (KOSPI · KOSDAQ · futures)', '供需（韩综指·科斯达克·期货）', '需給（コスピ・コスダック・先物）'],
    aiHelp3: ['급등주 · 거래대금 순위', 'Top gainers · turnover ranking', '涨幅榜·成交额榜', '値上がり・売買代金ランキング'],
    aiHelp4: ['일정 · 한강 · 뉴스 속보', 'Calendar · Han river · news', '日程·汉江·新闻快讯', '日程・漢江・ニュース速報'],
    aiFut: ['코스피200 선물', 'KOSPI 200 futures', '韩综指200期货', 'コスピ200先物'],
    aiCoinsT: ['🪙 주요 코인', '🪙 Top coins', '🪙 主要币种', '🪙 主要コイン'],
    aiCoinsSay: ['업비트 원화 시세예요. 김치프리미엄은 "김프"라고 물어보세요.', 'Upbit KRW prices. Ask "kimchi premium" for the Korea premium.', 'Upbit 韩元报价。想问泡菜溢价请问“泡菜溢价”。', 'Upbit ウォン相場です。キムチプレミアムは「キムチプレミアム」と聞いてください。'],
    qPrice: ['현재가', 'Last', '现价', '現在値'],
    qRsi: ['RSI(14)', 'RSI(14)', 'RSI(14)', 'RSI(14)'],
    qMa20: ['20일선', '20-day MA', '20日均线', '20日線'],
    qMa60: ['60일선', '60-day MA', '60日均线', '60日線'],
    qAbove: ['위', 'above', '上方', '上'],
    qBelow: ['아래', 'below', '下方', '下'],
    qOver: ['과열', 'Overheated', '过热', '過熱'],
    qNeutral: ['중립', 'Neutral', '中性', '中立'],
    qCold: ['침체', 'Oversold', '超跌', '売られすぎ'],
    qUp: ['정배열 상승 추세', 'Uptrend, aligned', '多头排列上升', '上昇トレンド'],
    qDown: ['역배열 하락 추세', 'Downtrend, aligned', '空头排列下跌', '下落トレンド'],
    qMix: ['방향 혼조', 'Mixed', '方向不明', '方向感なし'],
    qUpSay: ['20일선 위에서 60일선도 함께 올라요. 눌림에서 분할로 담는 쪽이 유리해 보입니다.', 'Price sits above both averages with the 20-day rising. Buying dips in parts looks better.', '价格站上两条均线且20日线上行，分批回踩买入更有利。', '20日線の上で60日線も上向き。押し目を分割で拾う方が良さそうです。'],
    qDownSay: ['두 평균선 아래로 내려온 역배열이에요. 반등은 분할 대응, 추격 매수는 피하는 편이 낫습니다.', 'Price is below both averages. Treat rallies as partial exits rather than chasing.', '已跌破两条均线，反弹宜分批处理，不宜追高。', '両均線を下回る逆配列。戻りは分割対応、追い買いは避けるのが無難です。'],
    qMixSay: ['평균선이 엇갈려 방향이 아직 없어요. 거래량이 붙는 쪽으로 붙는 게 낫습니다.', 'The averages disagree, so direction is unclear. Wait for volume to pick a side.', '均线方向不一致，方向未定，等量能选择方向。', '移動平均線が交差気味で方向感なし。出来高が付く側を見た方が良いです。'],
    qOverSay: ['RSI가 70을 넘어 과열권이에요. 추격 매수보다는 분할 차익실현 구간으로 봅니다.', 'RSI is above 70. This looks like a partial profit zone, not a chase.', 'RSI超过70进入过热区，更像是分批止盈区间。', 'RSIが70超の過熱圏。追い買いより分割利確の場面です。'],
    qColdSay: ['RSI가 30 아래로 떨어졌어요. 반등 시도는 나올 수 있지만 추세 확인이 먼저입니다.', 'RSI is under 30. A bounce is possible, but wait for trend confirmation.', 'RSI跌破30，可能出现反弹，但先确认趋势更稳妥。', 'RSIが30割れ。反発はあり得ますがトレンド確認が先です。'],
    flowTitle: ['수급 (억원)', 'Investor flows (100M KRW)', '供需（亿韩元）', '需給（億ウォン）'],
    flowF: ['외국인', 'Foreign', '外资', '外国人'],
    flowO: ['기관', 'Institution', '机构', '機関'],
    flowP: ['개인', 'Retail', '个人', '個人'],
    flowD: ['거래일', 'session', '交易日', '取引日'],
    flowSayBuy: ['외국인과 기관이 같이 담았어요. 지수보다 수급이 강한 날입니다.', 'Foreign and institutional money bought together — flows are stronger than the index.', '外资与机构同时买入，供需强于指数。', '外国人と機関が同時に買い。指数以上に需給が強い日です。'],
    flowSayMix: ['외국인 매도를 기관이 받아냈어요. 대형주 중심 방어가 나온 날입니다.', 'Institutions absorbed foreign selling — large caps held up.', '机构承接了外资卖出，大盘股获得支撑。', '外国人売りを機関が吸収。大型株中心の下支えです。'],
    flowSayOut: ['외국인·기관이 함께 팔았어요. 다음 거래일 반등 확인이 필요합니다.', 'Both foreign and institutional investors sold. Watch for a rebound next session.', '外资与机构同时卖出，需要确认下一交易日反弹。', '外国人・機関が同時に売り。翌営業日の反発確認が必要です。'],
    flowSaySell: ['외국인은 사고 기관은 팔았어요. 수급이 엇갈린 장입니다.', 'Foreigners bought while institutions sold — mixed flows.', '外资买、机构卖，供需分歧。', '外国人買い・機関売りで需給が交錯。'],
    calTitle: ['오늘 주요 일정', "Today's key events", '今日主要日程', '今日の主な予定'],
    calNone: ['오늘 남은 주요 일정이 없어요.', 'No key events left today.', '今天没有剩余的重要日程。', '今日の残りの重要予定はありません。'],
    calAllDay: ['종일', 'All day', '全天', '終日'],
    calFive: ['5분 뒤 발표', 'in 5 min', '5分钟后公布', '5分後に発表'],
    calSoon: ['다음 일정', 'Next up', '接下来的日程', '次の予定'],

    /* 🌊 한강 · 🪙 김프 */
    hgTitle: ['한강 수온', 'Han river temp', '汉江水温', '漢江の水温'],
    hgStation: ['측정 지점', 'Station', '观测点', '観測地点'],
    hgLine: ['지금 한강물 온도 {v}°C', 'Han river is {v}°C now', '汉江水温 {v}°C', '漢江の水温は {v}°C'],
    hgFail: ['수온을 못 읽었어요', 'No reading yet', '暂时读不到水温', '水温を取得できません'],
    kcTitle: ['김치프리미엄', 'Kimchi premium', '泡菜溢价', 'キムチプレミアム'],
    kcUpbit: ['업비트 BTC', 'Upbit BTC', 'Upbit BTC', 'Upbit BTC'],
    kcGlobal: ['글로벌 BTC', 'Global BTC', '全球 BTC', 'グローバル BTC'],
    kcFx: ['원/달러', 'USD/KRW', '美元/韩元', 'ドル/ウォン'],
    kcPrem: ['김프', 'Premium', '溢价', 'プレミアム'],
    kcRev: ['역프', 'Discount', '折价', 'ディスカウント'],
    kcPar: ['보합', 'Parity', '持平', 'パリティ'],
    kcNote: ['업비트 원화가 ÷ 환율 ÷ 글로벌가', 'Upbit KRW ÷ FX ÷ global price', 'Upbit 韩元价 ÷ 汇率 ÷ 全球价', 'Upbit ウォン価格 ÷ 為替 ÷ グローバル価格'],
    refresh: ['새로고침', 'Refresh', '刷新', '更新'],
    /* v4.9.9q · ↻ 새로고침 버튼 피드백 */
    refreshed: ['새로 불러왔어요', 'Refreshed', '已刷新', '更新しました'],
    refreshFail: ['불러오지 못했어요', 'Could not refresh', '刷新失败', '更新できませんでした'],

    /* 🔥 랭킹 */
    rkTitle: ['오늘의 급등·거래대금 TOP 10', "Today's top movers & value", '今日涨幅·成交额 TOP 10', '本日の上昇・売買代金 TOP 10'],
    rkUp: ['급등', 'Gainers', '涨幅', '上昇率'],
    rkValue: ['거래대금', 'Turnover', '成交额', '売買代金'],
    rkEmpty: ['순위를 못 받았어요', 'No ranking right now', '暂时没有排名', 'ランキングを取得できません'],
    rkValueCol: ['거래대금', 'Turnover', '成交额', '売買代金'],
    rkApprox: ['서버 순위 준비 전 — 시총 상위 종목으로 근사했어요', 'Server ranking not live yet — approximated from top caps', '服务器榜单未就绪，按市值近似', 'サーバー順位準備中 — 時価総額上位で近似'],
    rkNote: ['20초 캐시 · 네이버·한투', '20 s cache · Naver/KIS', '20秒缓存 · Naver/KIS', '20秒キャッシュ · Naver/KIS'],
    /* v4.8.26 · 100위 더보기 모달 */
    rkMore: ['더보기 (100위까지 보기) →', 'See all 100 →', '查看全部 100 名 →', '100位まで見る →'],
    rk100Title: ['급등·거래대금 100위', 'Top 100 movers & turnover', '涨幅·成交额 100 强', '上昇率・売買代金 100位'],
    rk100Up: ['급등률', 'Gain %', '涨幅', '上昇率'],
    rk100All: ['전체', 'All', '全部', '全体'],
    rk100Kospi: ['코스피', 'KOSPI', '韩综指', 'コスピ'],
    rk100Kosdaq: ['코스닥', 'KOSDAQ', '科斯达克', 'コスダック'],
    rk100Ph: ['종목명·코드 검색', 'Search name or code', '搜索名称·代码', '銘柄名・コード検索'],
    rk100Meta: ['1~100위 · 20초 캐시', 'Ranks 1–100 · 20 s cache', '1~100名 · 20秒缓存', '1〜100位 · 20秒キャッシュ'],
    rk100No: ['검색 결과가 없어요', 'No matches', '没有搜索结果', '該当なし'],
    rk100Vol: ['거래대금', 'Turnover', '成交额', '売買代金'],

    /* 🗳️ 투표 */
    plTitle: ['내일 증시 1초 투표', 'One-tap vote', '明日行情一键投票', '明日相場ワンタップ投票'],
    plQ: ['내일 코스피, 오를까요?', 'KOSPI tomorrow — up or down?', '明天韩综指会涨吗？', '明日のコスピは上がる？'],
    plUp: ['오른다', 'Up', '上涨', '上がる'],
    plDown: ['내린다', 'Down', '下跌', '下がる'],
    plJoin: ['{n}명 참여', '{n} votes', '{n}人参与', '{n}人が参加'],
    plMine: ['내 선택', 'Your pick', '我的选择', '自分の選択'],
    plComment: ['한줄 의견 (80자)', 'One-line comment (80)', '一句话意见（80字）', 'ひとこと意見（80字）'],
    plSend: ['등록', 'Post', '发布', '投稿'],
    plEmpty: ['첫 의견을 남겨보세요', 'Be the first to comment', '来留下第一条意见', '最初の意見を書いてみて'],
    plLocal: ['서버 연결 전 — 내 표는 이 기기에만 저장됩니다', 'Server not reachable — your vote is saved on this device', '服务器未连接 — 投票仅保存在本机', 'サーバー未接続 — 投票は端末にのみ保存'],
    plVoted: ['투표 완료', 'Vote counted', '投票完成', '投票完了'],
    plFail: ['등록에 실패했어요. 잠시 뒤 다시 시도해 주세요.', 'Could not submit. Try again shortly.', '提交失败，请稍后再试。', '登録に失敗しました。しばらくして再試行してください。'],
    plNeed: ['오른다/내린다를 먼저 골라 주세요', 'Pick up or down first', '请先选择涨或跌', 'まず「上がる/下がる」を選んでください'],
    plNick: ['익명', 'Anon', '匿名', '匿名'],
    plChange: ['다시 투표', 'Change vote', '重新投票', '投票し直す'],
    plPending: ['의견을 기기에 담아뒀어요 · 서버가 받으면 자동으로 올라갑니다', 'Comment saved on this device — it will post once the server accepts it', '意见已暂存在本机，服务器接受后自动发布', '意見を端末に保存しました。サーバーが受ければ自動で投稿します'],
    plWaiting: ['전송 대기', 'pending', '待发送', '送信待ち'],

    /* 🎡 개미 놀이터 (v4.8.28) */
    pzTitle: ['개미 놀이터', 'Retail playground', '散户游乐场', '個人投資家の広場'],
    bmTitle: ['실시간 한줄 대나무숲', 'Live one-line bamboo grove', '实时一句话树洞', 'リアルタイム一行広場'],
    bmSub: ['회원가입 없이 한 줄 수다 · 머리 식히는 익명 광장', 'One-line chat, no sign-up — an anonymous place to cool off', '无需注册的一句话闲聊 · 冷却头脑的匿名广场', '登録不要のひとこと雑談・頭を冷やす匿名広場'],
    bmNick: ['닉네임', 'Nickname', '昵称', 'ニックネーム'],
    bmNickPh: ['닉네임 (수정 가능)', 'Nickname (editable)', '昵称（可修改）', 'ニックネーム（変更可）'],
    bmDice: ['랜덤 닉네임', 'Random nickname', '随机昵称', 'ランダム名'],
    bmPh: ['한 줄로 수다 떨어보세요 (최대 120자)', 'Leave a one-line thought (max 120)', '来一句闲聊吧（最多120字）', 'ひとこと書いてみよう（120字まで）'],
    bmSend: ['올리기', 'Post', '发布', '投稿'],
    bmCoolBtn: ['{s}초 뒤', '{s}s', '{s}秒后', '{s}秒後'],
    bmEmpty: ['아직 글이 없어요. 첫 한 줄 남겨보세요!', 'No posts yet — write the first line!', '还没有内容，来写第一条吧！', 'まだ投稿なし。最初のひとことを！'],
    bmLoadFail: ['대나무숲을 불러오지 못했어요', 'Could not load the grove', '无法加载树洞', '広場を読み込めません'],
    bmNeed: ['한 줄 내용을 적어주세요', 'Write something first', '请写一句话', 'ひとこと入力してください'],
    bmCool: ['{s}초 뒤에 다시 남길 수 있어요', 'You can post again in {s}s', '{s}秒后可再次发布', '{s}秒後に再投稿できます'],
    bmSent: ['대나무숲에 올렸어요', 'Posted to the grove', '已发布到树洞', '広場に投稿しました'],
    bmFail: ['등록에 실패했어요. 잠시 뒤 다시 시도해 주세요', 'Could not post. Try again shortly', '提交失败，请稍后再试', '投稿に失敗しました。後で再試行してください'],
    bmLike: ['좋아요', 'Like', '赞', 'いいね'],
    bmLol: ['ㅋㅋ', 'LOL', '哈哈', 'ｗｗ'],
    bmCry: ['ㅠ', 'T_T', '呜呜', '涙'],
    bmFire: ['가즈아', "Let's go", '冲', '行くぞ'],
    bmNote: ['링크·광고·전화번호·HTML 태그는 올릴 수 없어요 · 15초에 한 번 · 최근 30개', 'No links, ads, phone numbers or HTML · once per 15s · latest 30', '不能发链接、广告、电话或HTML标签 · 每15秒一次 · 最近30条', 'リンク・広告・電話番号・HTMLタグ禁止・15秒に1回・最新30件'],
    bmNow: ['방금 전', 'just now', '刚刚', 'たった今'],
    bmMin: ['{n}분 전', '{n}m ago', '{n}分钟前', '{n}分前'],
    bmHour: ['{n}시간 전', '{n}h ago', '{n}小时前', '{n}時間前'],
    /* v4.8.30 · 🛡️ 대나무숲 관리자 모드 */
    bmAdmin: ['관리자', 'Admin', '管理员', '管理者'],
    bmAdminOn: ['관리자 ON', 'Admin ON', '管理员 ON', '管理者 ON'],
    bmAdminOut: ['로그아웃', 'Sign out', '退出登录', 'ログアウト'],
    bmAdminAsk: ['관리자 비밀번호를 입력해 주세요', 'Enter the admin passcode', '请输入管理员密码', '管理者パスワードを入力してください'],
    bmAdminPh: ['비밀번호', 'Passcode', '密码', 'パスワード'],
    bmAdminLogin: ['로그인', 'Sign in', '登录', 'ログイン'],
    bmAdminWrong: ['비밀번호가 맞지 않아요', 'Wrong passcode', '密码不正确', 'パスワードが違います'],
    bmAdminNoCfg: ['관리자 비밀번호가 아직 설정되지 않았어요', 'Admin passcode is not configured yet', '管理员密码尚未设置', '管理者パスワードが未設定です'],
    bmAdminWelcome: ['🛡️ 관리자 모드 ON — 글마다 삭제 버튼이 생겼어요', '🛡️ Admin mode ON — delete buttons are shown', '🛡️ 管理员模式 ON — 每条都有删除按钮', '🛡️ 管理者モード ON — 各投稿に削除ボタンが出ます'],
    bmAdminExpired: ['관리자 인증이 만료됐어요. 다시 로그인해 주세요', 'Admin session expired — sign in again', '管理员登录已过期，请重新登录', '管理者の認証が切れました。再度ログインしてください'],
    bmDelete: ['삭제', 'Delete', '删除', '削除'],
    bmDeleteConfirm: ['이 글을 삭제할까요? 되돌릴 수 없어요.', 'Delete this post? This cannot be undone.', '要删除这条吗？无法恢复。', 'この投稿を削除しますか？元に戻せません。'],
    bmDeleted: ['글을 삭제했어요', 'Post deleted', '已删除', '投稿を削除しました'],
    bmPin: ['공지 고정', 'Pin', '置顶', '固定'],
    bmUnpin: ['고정 해제', 'Unpin', '取消置顶', '固定解除'],
    bmPinDone: ['공지로 고정했어요', 'Pinned', '已置顶', '固定しました'],
    bmUnpinDone: ['공지 고정을 해제했어요', 'Unpinned', '已取消置顶', '固定を解除しました'],
    bmPinned: ['공지', 'NOTICE', '公告', 'お知らせ'],
    /* v4.8.31b · 🕯️ 기도매매 전광판 */
    prTitle: ['기도매매 전광판', 'Prayer Trading Board', '祈祷交易灯牌', '祈りトレード掲示板'],
    prSub: ['개미들의 간절한 기도를 촛불 삼아 하늘로', 'Lift your prayer like a candle to the sky', '把诚挚的祈祷化作烛光升向天空', '切実な祈りを灯火にして空へ'],
    prTickerEmpty: ['첫 기도를 올리면 이 전광판으로 흐릅니다', 'Your first prayer will flow across this board', '第一个祈祷会在这里滚动', '最初の祈りがここを流れます'],
    prNick: ['닉네임', 'Nickname', '昵称', 'ニックネーム'],
    prNickPh: ['닉네임 (수정 가능)', 'Nickname (editable)', '昵称（可修改）', 'ニックネーム（変更可）'],
    prDice: ['랜덤 닉네임', 'Random nickname', '随机昵称', 'ランダム名'],
    prPh: ['기도 제목을 적어주세요 (최대 120자)', 'Write your prayer (max 120)', '写下你的祈祷（最多120字）', '祈りを書いてください（120字まで）'],
    prSend: ['기도 올리기', 'Light a prayer', '点亮祈祷', '祈りを灯す'],
    prCoolBtn: ['{s}초 뒤', '{s}s', '{s}秒后', '{s}秒後'],
    prEmpty: ['아직 올라온 기도가 없어요. 첫 촛불을 밝혀보세요 🕯️', 'No prayers yet — light the first candle 🕯️', '还没有祈祷，点亮第一支蜡烛吧 🕯️', 'まだ祈りはありません。最初の灯火を灯しましょう 🕯️'],
    prLoadFail: ['기도 전광판을 불러오지 못했어요', 'Could not load the prayer board', '无法加载祈祷灯牌', '祈り掲示板を読み込めません'],
    prNeed: ['기도 내용을 적어주세요', 'Write your prayer first', '请写下祈祷内容', '祈りの内容を入力してください'],
    prCool: ['{s}초 뒤에 다시 기도를 올릴 수 있어요', 'You can lift another prayer in {s}s', '{s}秒后可再次祈祷', '{s}秒後にまた祈れます'],
    prSent: ['🕯️ 기도가 하늘로 올라갔어요', '🕯️ Your prayer rose to the sky', '🕯️ 祈祷已升向天空', '🕯️ 祈りが空へ昇りました'],
    prFail: ['기도를 올리지 못했어요. 잠시 뒤 다시 시도해 주세요', 'Could not post your prayer. Try again shortly', '祈祷发布失败，请稍后再试', '祈りを投稿できませんでした。後で再試行してください'],
    prAmen: ['함께 기도', 'Pray together', '一起祈祷', '共に祈る'],
    prAmenFail: ['함께 기도를 누르지 못했어요', 'Could not save your prayer', '一起祈祷保存失败', '共に祈るを保存できませんでした'],
    prNote: ['링크·광고·전화번호·HTML 태그는 올릴 수 없어요 · 15초에 한 번 · 최근 30개', 'No links, ads, phone numbers or HTML · once per 15s · latest 30', '不能发链接、广告、电话或HTML标签 · 每15秒一次 · 最近30条', 'リンク・広告・電話番号・HTMLタグ禁止・15秒に1回・最新30件'],
    /* v4.9.1 · ⛪ 기도성전 + 조이스틱 + AI 동료 개미 → v4.9.3b · 개신교 교회 예배당(기도예배당) */
    chTitle: ['기도예배당', 'Prayer Chapel', '祈祷礼拜堂', '祈り礼拝堂'],
    chSub: ['조이스틱으로 예배당을 거닐고 강단 앞에서 기도해요', 'Walk the chapel with the joystick and pray at the pulpit', '用摇杆在礼拜堂中漫步，在讲台前祈祷', 'スティックで礼拝堂を歩き、講壇の前で祈ろう'],
    chFull: ['전체화면', 'Fullscreen', '全屏', '全画面'],
    chClose: ['닫기', 'Close', '关闭', '閉じる'],
    chHint: ['🕹 조이스틱 · WASD/방향키', '🕹 Joystick · WASD/Arrows', '🕹 摇杆 · WASD/方向键', '🕹 スティック・WASD/矢印'],
    chJoy: ['이동 조이스틱', 'Move joystick', '移动摇杆', '移動スティック'],
    chLoading: ['예배당을 준비하는 중…', 'Preparing the chapel…', '正在准备礼拜堂…', '礼拝堂を準備中…'],
    chFail: ['3D 예배당을 불러오지 못했어요', 'Could not load the chapel', '无法加载礼拜堂', '礼拝堂を読み込めませんでした'],
    chMe: ['나', 'Me', '我', '私'],
    /* v4.9.3b · 내 캐릭터 동작 3종 + 캡처/공유 + 교회 예배당 캡처 카드 */
    capBtn: ['캡처', 'Capture', '截图', 'キャプチャ'],
    capAria: ['캡처해서 공유', 'Capture & share', '截图分享', 'キャプチャして共有'],
    capFail: ['캡처 이미지를 만들지 못했어요', 'Could not create the capture', '无法生成截图', 'キャプチャ画像を作れませんでした'],
    chCtl: ['캐릭터 동작', 'Character actions', '角色动作', 'キャラクター動作'],
    chSit: ['의자에 앉기', 'Sit on pew', '坐在长椅', '椅子に座る'],
    chKneel: ['무릎 꿇기', 'Kneel & pray', '跪下祈祷', 'ひざまずく'],
    chPraise: ['할렐루야', 'Hallelujah', '哈利路亚', 'ハレルヤ'],
    /* v4.9.4 · 🎵 찬양 · 🕊️ 성령강림 · 🔔 아멘 종 · 🔊 음소거 */
    chSing: ['찬양', 'Sing', '赞美', '賛美'],
    chHoly: ['성령강림', 'Holy Spirit', '圣灵降临', '聖霊降臨'],
    chBell: ['아멘 종', 'Amen bell', '阿们钟', 'アーメン鐘'],
    chSingBub: ['♪ 찬양해요', '♪ Singing praise', '♪ 赞美主', '♪ 賛美します'],
    chMute: ['예배당 소리 끄기', 'Mute chapel sound', '关闭礼拜堂声音', '礼拝堂の音を消す'],
    chUnmute: ['예배당 소리 켜기', 'Unmute chapel sound', '开启礼拜堂声音', '礼拝堂の音を出す'],
    /* v4.9.4 · 📜 오늘의 말씀 뽑기 */
    vsTitle: ['오늘의 말씀 뽑기', "Today's verse draw", '抽取今日经文', '今日のみことば引き'],
    vsSub: ['버튼을 누르면 마음에 힘이 될 말씀이 뽑혀요', 'Tap to draw a verse for today', '点击抽取给你力量的经文', '押すと今日の力をくれるみことばを引きます'],
    vsBadge: ['말씀', 'VERSE', '经文', 'みことば'],
    vsDraw: ['오늘의 말씀 뽑기', 'Draw a verse', '抽取今日经文', '今日のみことばを引く'],
    vsAgain: ['다시 뽑기', 'Draw again', '再抽一次', 'もう一度引く'],
    vsCap: ['말씀 카드 저장/공유', 'Save / share card', '保存/分享经文卡', 'カード保存/共有'],
    vsEmpty: ['버튼을 눌러 오늘의 말씀을 뽑아보세요', "Press the button to draw today's verse", '点击按钮抽取今日经文', 'ボタンを押して今日のみことばを引きましょう'],
    vsMed: ['묵상', 'Reflect', '默想', '黙想'],
    vsCapTitle: ['오늘의 말씀', "Today's verse", '今日经文', '今日のみことば'],
    /* v4.9.4 · ⏳ 뇌동매매 브레이크 4상황 + 방어 배지 */
    brPick: ['지금 내 상황을 골라요', 'Pick your situation', '选择你现在的处境', '今の状況を選ぼう'],
    brSitRush: ['급등 추격매수', 'Chasing a surge', '追涨买入', '急騰の追い買い'],
    brSitPanic: ['패닉 손절', 'Panic selling', '恐慌割肉', 'パニック損切り'],
    brSitAvg: ['본전 물타기', 'Averaging down', '补仓摊平', 'ナンピン'],
    brSitRevenge: ['복수매매', 'Revenge trade', '报复交易', 'リベンジトレード'],
    brDefTitle: ['오늘의 뇌동 방어', "Today's defense", '今日防冲动', '今日の衝動防止'],
    brDefNone: ['아직 방어 기록 없음 — 오늘 첫 방어에 도전해봐요', 'No defense yet — try your first today', '还没有防守记录 — 挑战今天第一次', 'まだ防衛記録なし — 今日の1回目に挑戦'],
    brDefCount: ['오늘 {n}회 방어', '{n} defended today', '今日防守 {n} 次', '今日 {n} 回防衛'],
    brDefTotal: ['누적 {n}회', '{n} total', '累计 {n} 次', '累計 {n} 回'],
    brGradeLbl: ['멘탈 등급', 'Mental grade', '心态等级', 'メンタル等級'],
    brDone: ['방어 성공!', 'Defense complete!', '防守成功！', '防衛成功！'],
    brDoneSub: ['10초 참았어요 — 오늘 뇌동 방어 +1', 'You held 10s — defense +1 today', '撑过10秒 — 今日防守 +1', '10秒耐えました — 今日の防衛 +1'],
    brBadgeCap: ['배지 카드 공유', 'Share badge card', '分享徽章卡', 'バッジカード共有'],
    brOther: ['다른 상황 고르기', 'Pick another', '选择其他处境', '別の状況を選ぶ'],
    brGrade0: ['아직 시작 전', 'Not started', '尚未开始', 'まだこれから'],
    brGrade1: ['냉정 입문', 'Calm starter', '冷静入门', '冷静入門'],
    brGrade2: ['참을 줄 아는 개미', 'Patient ant', '懂得忍耐的蚂蚁', '我慢できるアリ'],
    brGrade3: ['멘탈 강철개미', 'Iron-mind ant', '钢铁心态蚂蚁', '鋼のメンタルアリ'],
    brGrade4: ['흔들림 없는 현자', 'Unshaken sage', '不动如山的智者', '揺るがぬ賢者'],
    brGrade5: ['뇌동 브레이크 마스터', 'Brake master', '刹车大师', 'ブレーキマスター'],
    brNext: ['다음 등급까지 {n}회', '{n} more to next grade', '距下一级还差 {n} 次', '次の等級まであと {n} 回'],
    brMaxGrade: ['최고 등급 달성!', 'Top grade reached!', '已达最高等级！', '最高等級に到達！'],
    brBadgeT: ['오늘의 뇌동 방어 배지', 'Defense badge', '今日防冲动徽章', '今日の衝動防止バッジ'],
    brBadgeSit: ['이 상황을 10초 참았어요', 'Held 10s through this moment', '在这个处境撑过了10秒', 'この場面を10秒耐えました'],
    brBadgeQuote: ['충동이 지나간 자리에 이성이 남습니다.', 'Where impulse passes, reason remains.', '冲动过去，理性留下。', '衝動が過ぎた後に理性が残ります。'],
    brBadgeBest: ['오늘 최고 {n}회 · 누적 {t}회', 'Best {n} today · {t} total', '今日最高 {n} 次 · 累计 {t} 次', '今日最高 {n} 回・累計 {t} 回'],
    chCapMyPray: ['나의 기도', 'My prayer', '我的祈祷', '私の祈り'],
    chCapNoPray: ['오늘도 평안한 마음으로 🙏', 'In peace today 🙏', '今天也怀着平安的心 🙏', '今日も平安な心で 🙏'],
    chCapBadge: ['교회 예배당', 'Church chapel', '教会礼拜堂', '教会礼拝堂'],
    /* v4.9.5 · 🏛 4대 성지 메타버스 — 공간 스위처 · 법당 · 트레이딩룸 · 한강 */
    spTabs: ['공간 이동', 'Move space', '切换空间', '空間移動'],
    spChurch: ['예배당', 'Chapel', '礼拜堂', '礼拝堂'],
    spTemple: ['법당', 'Temple', '佛堂', '仏堂'],
    spTrading: ['트레이딩룸', 'Trading room', '交易室', 'トレードルーム'],
    spHangang: ['한강', 'Han River', '汉江', '漢江'],
    spTempleTtl: ['☸️ 법당', '☸️ Temple', '☸️ 佛堂', '☸️ 仏堂'],
    spTempleSub: ['연등 아래 108배, 목탁 소리에 마음을 놓아요', '108 bows under the lanterns', '在灯笼下108拜，听木鱼声放下心', '提灯の下で108拝、木魚の音で心を静める'],
    spTradingTtl: ['🖥️ 개인 트레이딩룸', '🖥️ Private trading room', '🖥️ 个人交易室', '🖥️ 個人トレードルーム'],
    spTradingSub: ['모니터 6대에 실시간 시세를 띄워 놓은 나만의 방', 'Six monitors of live quotes', '六块屏幕上的实时行情', '6台のモニターにリアルタイム相場'],
    spHangangTtl: ['🌉 한강', '🌉 Han River', '🌉 汉江', '🌉 漢江'],
    spHangangSub: ['다리 전광판에 실시간 한강 수온이 흐르는 밤', 'Water temp runs across the bridge board', '大桥电子牌上流淌着汉江水温', '橋の電光掲示板に漢江の水温が流れる夜'],
    /* v4.9.6 · 👨 남자 / 👩 여자 내 캐릭터 선택 */
    spSex: ['내 캐릭터', 'My character', '我的角色', '自分のキャラ'],
    spMale: ['남자', 'Male', '男', '男性'],
    spFemale: ['여자', 'Female', '女', '女性'],
    spCapBadge: ['마켓라이브 · 메타버스', 'MarketLive · metaverse', 'MarketLive · 元宇宙', 'MarketLive · メタバース'],
    /* ☸️ 법당 */
    tpHint: ['🙏 한 번 누를 때마다 한 배', '🙏 One tap, one bow', '🙏 一次一拜', '🙏 1タップ1拝'],
    tpLoading: ['법당을 준비하는 중…', 'Preparing the temple…', '正在准备佛堂…', '仏堂を準備中…'],
    tpFail: ['3D 법당을 불러오지 못했어요', 'Could not load the temple', '无法加载佛堂', '仏堂を読み込めませんでした'],
    tpBow: ['108배', '108 bows', '108拜', '108拝'],
    tpBowCnt: ['108배 {n}/108', '{n}/108 bows', '108拜 {n}/108', '108拝 {n}/108'],
    tpBowStep: ['{n}배 — 호흡이 깊어집니다', '{n} bows — the breath deepens', '{n}拜 — 呼吸更深了', '{n}拝 — 呼吸が深くなる'],
    tpBowDone: ['108배 완성 🙏 마음이 한결 가벼워졌어요', '108 bows complete 🙏', '108拜完成 🙏', '108拝 完了 🙏'],
    tpBowReset: ['108배를 마쳤어요. 다시 처음부터 🙏', 'Finished. Starting again 🙏', '完成了，重新开始 🙏', '終わりました。また最初から 🙏'],
    tpMoktak: ['목탁', 'Wooden block', '木鱼', '木魚'],
    tpMeditate: ['좌선 명상', 'Zen sitting', '坐禅冥想', '坐禅瞑想'],
    tpMeditateOn: ['좌선 중 — 숨만 세고 있어요', 'Sitting — just counting breaths', '坐禅中 — 只数呼吸', '坐禅中 — 呼吸だけ数える'],
    tpMeditateOff: ['천천히 눈을 떴어요', 'Slowly opened my eyes', '慢慢睁开眼', 'ゆっくり目を開けた'],
    tpLantern: ['연등 밝히기', 'Light a lantern', '点亮灯笼', '提灯を灯す'],
    tpLanternOn: ['연등 {n}개를 밝혔어요 🪷', '{n} lanterns lit 🪷', '点亮了 {n} 盏灯笼 🪷', '提灯を {n} 個 灯しました 🪷'],
    tpLanternCnt: ['연등 {n}/6', '{n}/6 lanterns', '灯笼 {n}/6', '提灯 {n}/6'],
    tpLanternMax: ['연등이 모두 밝혀졌어요 🪷', 'All lanterns are lit 🪷', '灯笼全部点亮 🪷', '提灯が全部灯りました 🪷'],
    tpTap: ['탁 — 마음이 맑아집니다', 'Tok — the mind clears', '笃 — 心静了', '托 — 心が澄む'],
    tpCapFoot: ['연등 아래 108배 — 법당', '108 bows under the lanterns — temple', '灯笼下的108拜 — 佛堂', '提灯の下の108拝 — 仏堂'],
    /* 🖥️ 트레이딩룸 */
    trStock: ['📈 주식 모드', '📈 Stocks', '📈 股票模式', '📈 株式モード'],
    trCoin: ['🪙 코인 모드', '🪙 Coins', '🪙 币圈模式', '🪙 コインモード'],
    trSit: ['의자 앉기', 'Sit down', '坐下', '椅子に座る'],
    trBuy: ['풀매수!', 'All in!', '满仓！', '全力買い！'],
    trSell: ['손절!', 'Cut it!', '止损！', '損切り！'],
    trRamen: ['라면먹기', 'Eat ramen', '吃泡面', 'ラーメン'],
    trCoffee: ['커피', 'Coffee', '咖啡', 'コーヒー'],
    trSleep: ['잠자기', 'Sleep', '睡觉', '寝る'],
    trDrink: ['한잔하기', 'Have a drink', '喝一杯', '一杯やる'],
    trBuyBub: ['아 몰라 풀매수!!', 'Screw it, ALL IN!!', '不管了满仓！！', 'もう知らん全力買い！！'],
    trSellBub: ['손절… 내일 다시 산다 ㅠ', 'Cut loss… back in tomorrow', '止损…明天再买', '損切り…明日また買う'],
    trRamenBub: ['라면 먹고 정신 차려야지 ㅠ', 'Ramen first, then I think straight', '吃完泡面清醒一下', 'ラーメン食って正気に戻る'],
    trCoffeeBub: ['커피 없으면 계좌 못 봄', 'No coffee, no account', '没咖啡看不了账户', 'コーヒーなしじゃ口座見られない'],
    trSleepBub: ['Zzz... 내일은 오른다', 'Zzz... green tomorrow', 'Zzz... 明天会涨', 'Zzz... 明日は上がる'],
    trDrinkBub: ['한 잔 걸치고 본전 뽑자', 'One drink, then break even', '喝一杯再把本捞回来', '一杯やって元本取り戻そう'],
    trModeStock: ['주식', 'Stocks', '股票', '株式'],
    trModeCoin: ['코인', 'Coins', '币', 'コイン'],
    trNote: ['실시간 시세 · 참고용', 'Live quotes · reference', '实时行情 · 仅供参考', 'リアルタイム · 参考'],
    trCapFoot: ['모니터 6대 · 실시간 시세 참고용', 'Six monitors · quotes for reference', '六块屏幕 · 行情仅供参考', '6台のモニター · 相場は参考'],
    /* v4.10.0 · 🏰 3D 초호화 펜트하우스 트레이딩룸 */
    tr3Desk: ['책상 앉기', 'Desk', '坐书桌', 'デスクに座る'],
    tr3Bed: ['침대 눕기', 'Bed', '躺床', 'ベッドに寝る'],
    tr3Sofa: ['소파·TV', 'Sofa·TV', '沙发·TV', 'ソファ・TV'],
    tr3Bar: ['미니바', 'Mini bar', '迷你吧', 'ミニバー'],
    tr3Window: ['창가 뷰', 'Window view', '窗边风景', '窓辺ビュー'],
    tr3Day: ['낮', 'Day', '白天', '昼'],
    tr3Night: ['밤', 'Night', '夜晚', '夜'],
    tr3Buy: ['풀매수!', 'ALL IN!', '满仓！', '全力買い！'],
    tr3Sell: ['손절!', 'Cut loss!', '止损！', '損切り！'],
    tr3Ramen: ['라면먹기', 'Ramen', '吃泡面', 'ラーメン'],
    tr3Coffee: ['커피', 'Coffee', '咖啡', 'コーヒー'],
    tr3Stand: ['일어나기', 'Stand up', '起身', '立ち上がる'],
    tr3TvOn: ['TV 켜기', 'TV On', '打开TV', 'TVオン'],
    tr3TvOff: ['TV 끄기', 'TV Off', '关闭TV', 'TVオフ'],
    tr3BarRamen: ['컵라면', 'Cup ramen', '杯面', 'カップ麺'],
    tr3BarEsp: ['에스프레소', 'Espresso', '浓缩咖啡', 'エスプレッソ'],
    tr3BarBeer: ['맥주 한잔', 'Beer', '一杯啤酒', 'ビール一杯'],
    tr3Hint: ['바닥 탭 이동 · 드래그 회전', 'Tap floor to walk · drag to rotate', '点地板移动 · 拖动旋转', '床タップで移動・ドラッグ回転'],
    tr3Loading: ['3D 펜트하우스를 준비하는 중…', 'Preparing the 3D penthouse…', '正在准备3D顶层豪宅…', '3Dペントハウスを準備中…'],
    tr3Fail: ['3D 트레이딩룸을 불러오지 못했어요', 'Could not load the 3D trading room', '无法加载3D交易室', '3Dトレードルームを読み込めませんでした'],
    tr3ChipStock: ['주식 · 실시간 시세', 'Stocks · live quotes', '股票 · 实时行情', '株式 · リアルタイム'],
    tr3ChipCoin: ['코인 · 실시간 시세', 'Coins · live quotes', '币圈 · 实时行情', 'コイン · リアルタイム'],
    tr3BuyBub: ['아 몰라 풀매수!!! 🔥', 'Screw it, ALL IN!!! 🔥', '不管了满仓！！！🔥', 'もう知らん全力買い！！！🔥'],
    tr3SellBub: ['손절… 눈물난다 ㅠ', 'Cut loss… tears fall ㅠ', '止损…眼泪掉下来ㅠ', '損切り…涙が出るㅠ'],
    tr3RamenBub: ['후루룩! 라면 최고 🍜', 'Slurp! Ramen is the best 🍜', '吸溜！泡面最棒🍜', 'すすれ！ラーメン最高🍜'],
    tr3CoffeeBub: ['커피 한 모금… ☕', 'One sip of coffee… ☕', '喝一口咖啡…☕', 'コーヒーひと口…☕'],
    tr3SleepBub: ['Zzz… 꿈에서 대박', 'Zzz… jackpot in my dreams', 'Zzz…梦里暴富', 'Zzz…夢で大当たり'],
    tr3SofaBub: ['소파가 천국이네 🛋️', 'The sofa is heaven 🛋️', '沙发是天堂🛋️', 'ソファは天国🛋️'],
    tr3TvOnBub: ['TV 켜짐 📺', 'TV on 📺', '电视已开📺', 'TVオン📺'],
    tr3TvOffBub: ['TV 끔 — 편히 쉬자', 'TV off — rest easy', '电视关闭——休息吧', 'TVオフ——ゆっくり休もう'],
    tr3BarBub: ['한강 뷰에 한 그릇~ 🍜', 'A bowl with the Han River view~ 🍜', '汉江风景配一碗面~🍜', '漢江ビューで一杯〜🍜'],
    tr3WindowBub: ['한강 뷰 진짜 좋다… ✨', 'The Han River view is amazing… ✨', '汉江风景真好…✨', '漢江ビュー最高…✨'],
    tr3DayBub: ['☀️ 화이트&골드 노을 스위트', '☀️ White & gold sunset suite', '☀️ 白金落日套房', '☀️ ホワイト&ゴールドの夕焼け'],
    tr3NightBub: ['🌙 한강 야경 네온 나이트', '🌙 Han River neon night', '🌙 汉江夜景霓虹之夜', '🌙 漢江夜景ネオン'],
    tr3TvCoinBub: ['📺 TV — 코인 채널', '📺 TV — coin channel', '📺 电视——币圈频道', '📺 TV——コインチャンネル'],
    tr3TvStockBub: ['📺 TV — 주식 채널', '📺 TV — stock channel', '📺 电视——股票频道', '📺 TV——株式チャンネル'],
    tr3EspBub: ['에스프레소 한 잔 ☕ 발그레', 'A shot of espresso ☕ blush', '一杯浓缩咖啡☕脸颊红红', 'エスプレッソ一杯☕ほんのり赤面'],
    tr3BeerBub: ['짠! 한강 야경에 한 잔 🍺', 'Cheers! A beer with the view 🍺', '干杯！配夜景一杯🍺', '乾杯！夜景にビール一杯🍺'],
    /* 🌉 한강 */
    hgLoading: ['한강을 준비하는 중…', 'Preparing the Han River…', '正在准备汉江…', '漢江を準備中…'],
    hgFail: ['3D 한강을 불러오지 못했어요', 'Could not load the Han River', '无法加载汉江', '漢江を読み込めませんでした'],
    hgRamen: ['한강 라면', 'Han River ramen', '汉江泡面', '漢江ラーメン'],
    hgTemp: ['물 온도 확인', 'Check water temp', '查看水温', '水温を確認'],
    hgStare: ['멍때리기', 'Zone out', '发呆', 'ぼんやり'],
    hgUp: ['내일은 양전!', 'Green tomorrow!', '明天翻红！', '明日はプラス！'],
    hgRail: ['난간 서보기', 'Lean at the rail', '倚栏远望', '欄干に立つ'],
    hgDrink: ['한잔하기', 'Have a drink', '喝一杯', '一杯やる'],
    hgBillboard: ['한강 수온', 'HAN RIVER TEMP', '汉江水温', '漢江水温'],
    hgTempNow: ['한강 수온 {t}℃ · {where}', 'Han River {t}°C · {where}', '汉江水温 {t}℃ · {where}', '漢江水温 {t}℃ · {where}'],
    hgTempFail: ['지금은 수온을 못 받았어요', 'Water temp unavailable', '暂时无法获取水温', '水温を取得できません'],
    hgTempBub: ['{t}℃래… 발만 담가도 되겠다', '{t}°C… just toes, maybe', '{t}℃… 只能泡泡脚', '{t}℃… 足だけなら'],
    hgRamenBub: ['한강 라면은 이 맛이지', 'Han River ramen hits different', '汉江泡面就是这个味', '漢江ラーメンはこれ'],
    hgStareBub: ['……', '……', '……', '……'],
    hgUpBub: ['내일은 상한가 가자!', 'Limit up tomorrow!', '明天涨停吧！', '明日はストップ高！'],
    hgDrinkBub: ['노을에 한 잔', 'A drink at sunset', '夕阳下一杯', '夕景に一杯'],
    hgAngel: ['천사', 'Angel', '天使', '天使'],
    hgMonk: ['동자승', 'Little monk', '小沙弥', '小僧'],
    hgNet: ['안전매트', 'Safety mat', '安全垫', '安全マット'],
    hgRailOff: ['난간에서 내려와 돗자리로 돌아왔어요', 'Back to the mat', '回到垫子上', 'マットに戻りました'],
    hgCapLine: ['한강 라면 · 멍때리기 · 내일은 양전', 'Ramen, zoning out, green tomorrow', '泡面 · 发呆 · 明天翻红', 'ラーメン・ぼんやり・明日はプラス'],
    hgCapFoot: ['한강 야경 · 실시간 수온', 'Han River night · live water temp', '汉江夜景 · 实时水温', '漢江夜景 · 水温リアルタイム'],
    rgSay: ['내일 상한가 갈 수도 있는데 어딜 가!', 'Limit-up tomorrow — where are you going!', '明天可能涨停，你去哪！', '明日ストップ高かもしれないのに、どこ行く！'],
    rgTag: ['🌉 난간 서보기 — 천사·동자승이 안전하게 모셔왔습니다', '🌉 Rail moment — angel and monk brought you back safely', '🌉 倚栏 — 天使与小沙弥安全带回', '🌉 欄干 — 天使と小僧が安全に連れ戻しました'],
    /* 🍻 한잔하기 팝업 */
    drTitle: ['뭐 마실까요?', 'What will it be?', '喝点什么？', '何を飲む？'],
    drSoju: ['🥃 소주', '🥃 Soju', '🥃 烧酒', '🥃 焼酎'],
    drBeer: ['🍺 맥주', '🍺 Beer', '🍺 啤酒', '🍺 ビール'],
    drSomaek: ['🍻 소맥', '🍻 Soju + beer', '🍻 烧啤', '🍻 ソメク'],
    drCola: ['🥤 콜라', '🥤 Cola', '🥤 可乐', '🥤 コーラ'],
    drZero: ['🖤 제로콜라', '🖤 Zero cola', '🖤 无糖可乐', '🖤 ゼロコーラ'],
    drCancel: ['그만', 'Not now', '算了', 'やめる'],
    brTitle: ['뇌동매매 브레이크', 'Anti-FOMO brake', '防冲动交易刹车', '衝動売買ブレーキ'],
    brSub: ['추격매수 충동이 올 때 10초만 숨 고르기', 'Ten seconds to breathe before chasing a stock', '想追高时先深呼吸10秒', '追い買いの衝動が来たら10秒だけ深呼吸'],
    brLede: ['"지금 추격매수 마렵다" 싶으면 눌러요. 10초 동안 냉정한 한마디를 보며 정말 살지 다시 생각해요.', 'Tap it when the urge to chase hits. Read one cold truth for 10 seconds, then decide again.', '“现在好想追高”时按一下，10秒内看一句冷静的话再想想。', '「今すぐ追い買いしたい」と思ったら押す。10秒間シビアな一言を読んで、もう一度考えよう。'],
    brGo: ['지금 추격매수 마렵다', 'I want to chase a buy right now', '现在好想追高', '今すぐ追い買いしたい'],
    /* v4.9.5 · 어색한 '참을게요' 문구 → 진짜 쓰는 말(이번엔 참았어요 / 10초 더 숨 고르기) */
    brStop: ['⏳ 10초 더 숨 고르기', '⏳ 10 more seconds', '⏳ 再喘10秒', '⏳ あと10秒'],
    brHold: ['🙏 이번엔 참았어요', '🙏 I held back this time', '🙏 这次先忍住', '🙏 今回は我慢した'],
    brHeld: ['참았어요! 사기 전에 딱 하나만 적어보세요 — "내가 사는 이유"와 "틀렸을 때 팔 가격". 못 적겠으면 오늘은 안 사는 게 맞아요.', 'You held back! Before buying, write two things: why you are buying, and where you would sell if wrong. If you cannot, do not buy today.', '忍住了！买之前只写两件事：“买入理由”和“错了在哪卖”。写不出来，今天就先别买。', '我慢できました！買う前に「買う理由」と「間違ったら売る価格」を書いてみて。書けなければ今日は見送りで正解です。'],
    brHeldSub: ['충동을 이겨냈어요 — 오늘 뇌동 방어 +1', 'Impulse beaten — defense +1 today', '战胜了冲动 — 今日防守 +1', '衝動に勝ちました — 今日の防衛 +1'],
    brMore: ['10초 더 숨 고르는 중…', 'Ten more seconds of breathing…', '再深呼吸10秒…', 'あと10秒呼吸中…'],
    brAgain: ['다시 10초', 'Another 10 seconds', '再来10秒', 'もう10秒'],
    brIdle: ['10초를 다 버텼어요. 충동이 지나갔다면 성공이에요.', 'You held on for 10 seconds. If the impulse passed, it worked.', '撑过了10秒，冲动过去了就是成功。', '10秒耐えました。衝動が去ったなら成功です。'],
    brVerdict: ['10초 버텼어요! 지금 사기 전에 딱 하나만 적어보세요 — "내가 사는 이유"와 "틀렸을 때 팔 가격". 못 적겠으면, 오늘은 안 사는 게 맞아요.', 'You held 10 seconds! Before buying, write just two things: why you are buying, and the price where you would sell if wrong. If you cannot, do not buy today.', '撑过10秒了！买之前只写两件事：“买入理由”和“如果错了在哪卖”。写不出来，今天就先别买。', '10秒耐えました！買う前に「買う理由」と「間違ったら売る価格」だけ書いてみて。書けなければ今日は見送りで正解です。'],
    sjTitle: ['오늘의 주식 운세 · 사주 재물운', "Today's stock fortune · Saju wealth luck", '今日股票运势 · 四柱财运', '今日の株運勢・四柱財運'],
    sjSub: ['무료 만세력 · 양력 생년월일로 보는 오늘의 투자운', "Free Saju chart · today's investing luck from your birth date", '免费万年历 · 用阳历生日看今日投资运', '無料暦・陽暦の生年月日で見る今日の投資運'],
    sjBirth: ['생년월일', 'Birth date', '出生日期', '生年月日'],
    sjTime: ['태어난 시간', 'Birth time', '出生时间', '生まれた時間'],
    sjUnknown: ['시간 모름', 'Time unknown', '时间不详', '時間不明'],
    sjSex: ['성별', 'Gender', '性别', '性別'],
    sjMale: ['남', 'Male', '男', '男性'],
    sjFemale: ['여', 'Female', '女', '女性'],
    sjGo: ['오늘의 운세 보기', "See today's fortune", '查看今日运势', '今日の運勢を見る'],
    sjPillars: ['사주 팔자', 'Saju pillars', '四柱八字', '四柱八字'],
    sjYear: ['년주', 'Year', '年柱', '年柱'],
    sjMonth: ['월주', 'Month', '月柱', '月柱'],
    sjDay: ['일주', 'Day', '日柱', '日柱'],
    sjHour: ['시주', 'Hour', '时柱', '時柱'],
    sjHourUnknown: ['시 모름', 'hour unknown', '时辰未知', '时辰不明'],
    sjElemTitle: ['오행 분포', 'Five elements', '五行分布', '五行バランス'],
    sjToday: ['오늘 일진', "Today's day pillar", '今日干支', '今日の干支'],
    sjScore: ['오늘의 투자운', "Today's investing luck", '今日投资运', '今日の投資運'],
    sjScoreUnit: ['점', 'pts', '分', '点'],
    sjSectors: ['잘 맞는 섹터', 'Lucky sectors', '合拍板块', '相性の良いセクター'],
    sjHabit: ['조심할 습관', 'Habit to watch', '要当心的习惯', '気をつけたい癖'],
    sjCopy: ['단톡방 공유 복사', 'Copy for group chat', '复制到群聊', 'グループ共有用コピー'],
    sjCopied: ['단톡방 공유 문구를 복사했어요', 'Copied for your group chat', '已复制群聊分享文', 'グループ共有文をコピーしました'],
    sjCopyFail: ['복사가 안 되면 화면의 글을 길게 눌러 복사해 주세요', 'If copying fails, long-press the text to copy', '复制失败时请长按文字复制', 'コピーできない場合は文章を長押ししてコピーしてください'],
    sjNeed: ['생년월일을 먼저 넣어주세요', 'Enter your birth date first', '请先输入出生日期', 'まず生年月日を入れてください'],
    sjNote: ['재미로 보는 참고용이에요 — 투자 판단의 책임은 본인에게 있습니다.', 'Just for fun — investing decisions are your own responsibility.', '仅供娱乐参考 — 投资判断由自己负责。', '娯楽用の参考です — 投資判断は自己責任でお願いします。'],
    sjShareTitle: ['오늘의 사주 투자운', "Today's Saju investing luck", '今日四柱投资运', '今日の四柱投資運'],
    sjCap: ['운세 카드 캡처', 'Save fortune card', '保存运势卡', '運勢カード保存'],
    sjCapTitle: ['운세 카드 저장', 'Fortune card', '运势卡保存', '運勢カード'],
    sjRead: ['오늘의 사주 풀이', "Today's Saju reading", '今日四柱解读', '今日の四柱読み解き'],
    sjReset: ['초기화', 'Reset', '重置', 'リセット'],
    sjResetDone: ['사주 입력과 결과를 초기화했어요', 'Saju input and result cleared', '已重置四柱输入和结果', '四柱の入力と結果をリセットしました'],
    sjGHigh: ['강한 상승 기운 — 기회가 보여요', 'Strong bullish energy — opportunity is visible', '上升气势强 — 机会显现', '強い上昇気 — チャンスが見えます'],
    sjGGood: ['무난한 흐름 — 분할 매매가 유리해요', 'Solid flow — scaled entries work better', '走势平稳 — 分批买卖更有利', 'まずまずの流れ — 分割売買が有利'],
    sjGMid: ['중립 — 관망하며 기다려요', 'Neutral — watch and wait', '中性 — 观望等待', '中立 — 様子を見て待つ'],
    sjGLow: ['변동 주의 — 현금 비중을 높여요', 'Watch volatility — raise your cash share', '注意波动 — 提高现金比重', '変動注意 — 現金比率を高めに'],
    sjChung: ['일지 충(沖) — 급한 매매 금지', 'Day clash — avoid rushed trades', '日支相冲 — 忌急躁交易', '日支の衝 — 慌てた売買は禁物'],
    sjHapGood: ['일지 합(合) — 흐름이 순해요', 'Day harmony — smooth flow', '日支相合 — 走势顺畅', '日支の合 — 流れが穏やか'],
    sjSame: ['같은 기운 — 익숙한 종목이 잘 맞아요', 'Same energy — familiar names feel right', '同气相求 — 熟悉的股票更合拍', '同じ気 — 馴染みの銘柄が合います'],
    sjNeutral: ['무난한 하루 — 기준 지키며 매매해요', 'An ordinary day — stick to your rules', '平稳一天 — 按标准操作', '普通の一日 — ルールを守って売買'],
    /* 🧮 계산기 */
    clTitle: ['물타기 · 평단가 계산기', 'Averaging-down calculator', '补仓・均价计算器', 'ナンピン・平均単価計算'],
    clMode: ['추가 방식', 'Add by', '加仓方式', '追加方法'],
    clAvg: ['현재 평단가', 'Current avg', '当前均价', '現在の平均単価'],
    clQty: ['보유 수량', 'Holding qty', '持有数量', '保有数量'],
    clAddP: ['추가 매수 단가', 'Add buy price', '加仓价格', '追加買い単価'],
    clModeA: ['금액으로', 'By amount', '按金额', '金額で'],
    clModeQ: ['수량으로', 'By quantity', '按数量', '数量で'],
    clAddA: ['추가 금액', 'Add amount', '加仓金额', '追加金額'],
    clAddQ: ['추가 수량', 'Add qty', '加仓数量', '追加数量'],
    clCur: ['현재가 (선택)', 'Last price (opt.)', '现价（选填）', '現在値（任意）'],
    clTarget: ['목표 매도가', 'Target sell price', '目标卖出价', '目標売却価格'],
    clRes: ['계산 결과', 'Result', '计算结果', '計算結果'],
    clNewAvg: ['새 평단가', 'New average', '新均价', '新しい平均単価'],
    clTotalQty: ['총 수량', 'Total qty', '总数量', '合計数量'],
    clInvested: ['총 투자금', 'Total invested', '总投入', '総投資額'],
    clDown: ['평단 변화', 'Avg change', '均价变化', '平均単価の変化'],
    clBreak: ['본전까지 필요 수익률', 'Gain needed to break even', '回本所需涨幅', '元本までの必要上昇率'],
    clBreakOk: ['이미 본전 위', 'Already above break-even', '已在回本之上', 'すでに元本超え'],
    clTargetPct: ['목표 수익률', 'Target return', '目标收益率', '目標リターン'],
    clProfit: ['목표 수익금', 'Profit at target', '目标收益', '目標利益'],
    clCap: ['결과 캡처', 'Save as image', '保存为图片', '画像で保存'],
    clReset: ['초기화', 'Reset', '重置', 'リセット'],
    clNote: ['세금·수수료 제외 · 입력값은 이 기기에만 저장', 'Excl. fees & taxes · inputs stay on device', '不含税费 · 输入仅存本机', '税・手数料除く・入力は端末のみ'],
    clEmpty: ['값을 입력하면 바로 계산됩니다', 'Enter values to calculate', '输入数值即刻计算', '数値を入れるとすぐ計算します'],
    clNeed: ['평단가와 수량을 먼저 넣어 주세요', 'Enter average price and quantity first', '请先输入均价和数量', '平均単価と数量を先に入力してください'],
    clSaved: ['이미지가 준비됐어요', 'Image ready', '图片已生成', '画像を用意しました'],
    clDownload: ['저장', 'Download', '保存', '保存'],
    clShare: ['공유', 'Share', '分享', '共有'],

    /* 🔔 알림 */
    alTitle: ['알림 설정', 'Alert settings', '通知设置', '通知設定'],
    alPerm: ['브라우저 알림 권한', 'Notification permission', '浏览器通知权限', 'ブラウザ通知の権限'],
    alGranted: ['허용됨', 'Granted', '已允许', '許可済み'],
    alDenied: ['차단됨 — 브라우저 설정에서 허용해 주세요', 'Blocked — allow it in browser settings', '已阻止 — 请在浏览器设置中允许', 'ブロック中 — ブラウザ設定で許可してください'],
    /* v4.9.9a · '아직 허용 안 됨' → '허용 전 (버튼을 눌러 켜세요)' — 미지원/차단과 헷갈리지 않게 */
    alDefault: ['허용 전 (버튼을 눌러 켜세요)', 'Not enabled yet (tap to allow)', '尚未开启（点击允许）', '未設定（タップして許可）'],
    alAsking: ['요청 중…', 'Asking…', '请求中…', '確認中…'],
    alDefaultToast: ['브라우저가 알림 창을 열지 않았어요. 아래 3단계 안내대로 사이트 알림을 켜 주세요.', 'The browser did not open the permission prompt. Follow the 3 steps below to turn on site notifications.', '浏览器没有弹出通知授权窗口。请按下方3步开启网站通知。', 'ブラウザが通知の許可ダイアログを開きませんでした。下の3ステップでサイト通知をオンにしてください。'],
    alAsk: ['알림 허용', 'Allow alerts', '允许通知', '通知を許可'],
    alTest: ['테스트 알림', 'Send test', '发送测试', 'テスト通知'],
    alTestSide: ['사이드카 드립 테스트', 'Sidecar drip test', '熔断梗测试', 'サーキットブレイク梗テスト'],
    alA1: ['매수·매도 사이드카', 'Buy/sell sidecar', '买·卖熔断', '買い・売りサーキット'],
    alA1d: ['선물 ±5% 감지 시 한강 수온 드립', 'Futures ±5% → Han river drip', '期货±5%时播报汉江水温', '先物±5%で漢江水温ネタ'],
    alA2: ['핵심 거시 속보', 'Macro headlines', '核心宏观快讯', '主要マクロ速報'],
    alA2d: ['FOMC·금리·CPI·고용만 골라서', 'Only FOMC, rates, CPI, jobs', '仅筛选FOMC、利率、CPI、就业', 'FOMC・金利・CPI・雇用のみ'],
    alA3: ['관심 종목 목표가', 'Watchlist target price', '自选股目标价', 'ウォッチ目標価格'],
    alA3d: ['목표가에 닿으면 바로 알림', 'Ping when the target is hit', '触及目标价立即提醒', '目標価格に到達で通知'],
    alA4: ['경제지표 5분 전', '5 min before data', '经济数据前5分钟', '経済指標5分前'],
    alA4d: ['중요 지표 발표를 미리 알림', 'Warn before high-impact releases', '重要数据提前提醒', '重要指標の発表前に通知'],
    alA5: ['장마감 시황 브리핑', 'Closing briefing', '收盘行情简报', '大引け相場ブリーフィング'],
    alA5d: ['15:35~15:45 코스피·수급 요약 + 한줄 코멘트', '15:35–15:45 KOSPI & flows + a line of comment', '15:35~15:45 韩综指与供需 + 一句话点评', '15:35〜15:45 コスピ・需給要約＋ひとこと'],
    alAdd: ['추가', 'Add', '添加', '追加'],
    alCode: ['종목코드', 'Code', '代码', 'コード'],
    alName: ['종목명', 'Name', '名称', '銘柄名'],
    alTPrice: ['목표가', 'Target', '目标价', '目標価格'],
    alDel: ['삭제', 'Delete', '删除', '削除'],
    alNoTarget: ['목표가를 추가해 보세요 (예: 005930 · 200,000)', 'Add a target (e.g. 005930 · 200,000)', '请添加目标价（例：005930 · 200,000）', '目標価格を追加（例：005930 · 200,000）'],
    alPwa: ['설치한 앱처럼 홈 화면에서 바로 열 수 있어요.', 'Open it right from your home screen like an installed app.', '像已安装的应用一样从主屏幕直接打开。', 'インストールしたアプリのようにホーム画面からすぐ開けます。'],
    alOn: ['켜짐', 'On', '开', 'オン'],
    alOff: ['꺼짐', 'Off', '关', 'オフ'],
    alSaved: ['저장했어요', 'Saved', '已保存', '保存しました'],
    alTestSent: ['테스트 알림을 보냈어요', 'Test alert sent', '测试通知已发送', 'テスト通知を送りました'],
    alNeedPerm: ['브라우저 알림이 꺼져 있어 앱 안에서만 표시됩니다', 'Browser alerts are off — showing in-app only', '浏览器通知未开，仅在应用内显示', 'ブラウザ通知がオフのためアプリ内のみ表示'],
    /* v4.8.26 · 알림 안내 카드·해결 3단계·인앱 배너 */
    alGuideT: ['화면이 켜져 있는 동안 급등락·지표·목표가를 실시간으로 알려드려요.', 'While your screen is on, we alert you in real time on big moves, indicators and target prices.', '屏幕开启期间，实时提醒暴涨暴跌·指标·目标价。', '画面が点いている間、急騰急落・指標・目標価格をリアルタイムでお知らせします。'],
    alGuideB: ['브라우저 알림이 꺼져 있어도 화면 상단 알림 배너와 진동은 바로 작동해요!', 'Even if browser alerts are off, the top alert banner and vibration work right away!', '即使浏览器通知未开，屏幕顶部的提醒横幅和震动也会立刻生效！', 'ブラウザ通知がオフでも、画面上部のアラートバナーと振動はすぐに動きます！'],
    alFixT: ['알림 켜는 방법 (안드로이드 크롬 · 삼성 인터넷)', 'How to turn alerts on (Android Chrome · Samsung Internet)', '开启通知的方法（安卓 Chrome · 三星浏览器）', '通知をオンにする方法（Android Chrome・Samsung Internet）'],
    alFix1: ['1) 주소창 왼쪽 아이콘(🔒 또는 ⚙)을 탭하세요', '1) Tap the icon left of the address bar (🔒 or ⚙)', '1) 点击地址栏左侧图标（🔒 或 ⚙）', '1) アドレスバー左のアイコン（🔒 または ⚙）をタップ'],
    alFix2: ['2) 「권한」 또는 「사이트 설정」 → 「알림」을 찾아요', '2) Open “Permissions” or “Site settings” → “Notifications”', '2) 打开“权限”或“网站设置” → “通知”', '2) 「権限」または「サイト設定」→「通知」を開く'],
    alFix3: ['3) 「알림 허용」으로 바꾸면 끝! (삼성 인터넷: ☰ → 설정 → 사이트 권한 → 알림)', '3) Set it to “Allow” — done! (Samsung Internet: ☰ → Settings → Site permissions → Notifications)', '3) 改为“允许通知”即可！（三星浏览器：☰ → 设置 → 网站权限 → 通知）', '3) 「通知を許可」に変えれば完了！（Samsung Internet: ☰ → 設定 → サイト権限 → 通知）'],
    alFix4: ['카톡 안에서 열었다면 오른쪽 위 ⋯ → 다른 브라우저로 열기(크롬)를 눌러 주세요.', 'If you opened this inside an in-app browser, tap ⋯ → Open in browser (Chrome).', '如果在应用内浏览器中打开，请点右上角 ⋯ → 在浏览器中打开（Chrome）。', 'アプリ内ブラウザで開いた場合は、右上の ⋯ → ブラウザで開く（Chrome）をタップ。'],
    /* v4.8.23 · 알림 허용 버튼 반응 없는 문제 — 결과별 토스트·미지원 상태 */
    alUnsup: ['지원 안 됨 — 이 브라우저에서는 알림을 쓸 수 없어요', 'Not supported — alerts cannot be used in this browser', '不支持 — 此浏览器无法使用通知', '非対応 — このブラウザでは通知を使えません'],
    alOkToast: ['🔔 알림이 허용됐어요!', '🔔 Notifications allowed!', '🔔 已允许通知！', '🔔 通知が許可されました！'],
    alDeniedToast: ['브라우저 설정(주소창 왼쪽 아이콘 → 권한 → 알림)에서 알림을 허용해 주세요.', 'Allow notifications in browser settings (icon left of the address bar → Permissions → Notifications).', '请在浏览器设置（地址栏左侧图标 → 权限 → 通知）中允许通知。', 'ブラウザ設定（アドレスバー左のアイコン → 権限 → 通知）で通知を許可してください。'],
    alUnsupToast: ['현재 브라우저(카톡 인앱 등)에서는 알림이 지원되지 않아요. 크롬 또는 설치한 앱에서 열어주세요.', 'Notifications are not supported in this browser (e.g., in-app browsers). Open in Chrome or the installed app.', '当前浏览器（如应用内浏览器）不支持通知。请用Chrome或已安装的应用打开。', '現在のブラウザ（アプリ内ブラウザ等）では通知がサポートされていません。Chromeまたはインストールしたアプリで開いてください。'],
    alReadyTitle: ['알림 테스트 · 마켓라이브', 'Notification test · MarketLive', '通知测试 · MarketLive', '通知テスト・マーケットライブ'],
    alReadyBody: ['알림이 정상적으로 도착했어요!', 'Your notification arrived successfully!', '通知已正常送达！', '通知が正常に届きました！'],

    /* 알림 문구 */
    scSell: ['매도사이드카 발생!!!', 'Sell sidecar triggered!!!', '触发卖出熔断！！！', '売りサーキット発生！！！'],
    scBuy: ['매수사이드카 발생!!!', 'Buy sidecar triggered!!!', '触发买入熔断！！！', '買いサーキット発生！！！'],
    scLine: ['현재 한강물 온도 {v}°C 입니다.', 'Han river is {v}°C right now.', '目前汉江水温 {v}°C。', '現在の漢江水温は {v}°C です。'],
    scNoTemp: ['한강 수온을 못 읽었어요.', 'No Han river reading.', '读不到汉江水温。', '漢江水温を取得できません。'],
    alMacro: ['거시 속보', 'Macro alert', '宏观快讯', 'マクロ速報'],
    alTargetHit: ['목표가 도달 · {n}', 'Target hit · {n}', '触及目标价 · {n}', '目標価格到達 · {n}'],
    alTargetBody: ['{p} (목표 {t})', '{p} (target {t})', '{p}（目标 {t}）', '{p}（目標 {t}）'],
    alCalBody: ['{t} · {c} 발표 5분 전', '{t} · {c} in 5 min', '{t} · {c} 5分钟后公布', '{t} · {c} 発表5分前'],
    alBriefTitle: ['장마감 브리핑 · {d}', 'Closing briefing · {d}', '收盘简报 · {d}', '大引けブリーフィング · {d}'],
    alBriefBody: ['코스피 {k} ({kc}) · 코스닥 {q} ({qc}) · 외인 {f} / 기관 {o}억', 'KOSPI {k} ({kc}) · KOSDAQ {q} ({qc}) · Foreign {f} / Inst {o} (100M KRW)', '韩综指 {k} ({kc}) · 科斯达克 {q} ({qc}) · 外资 {f} / 机构 {o}亿', 'コスピ {k} ({kc}) · コスダック {q} ({qc}) · 外国人 {f} / 機関 {o}億'],
    alLoopOn: ['알림 감시를 켰어요', 'Alert watcher on', '通知监视已开启', '通知監視を開始'],

    /* ⏱️ 단타 챌린지 · 도구 */
    gmTitle: ['60초 1억 단타 챌린지', '60-second 100M scalp', '60秒一亿短线挑战', '60秒1億スキャルプ'],
    gmSub: ['가상 자본 1억 · 10배 레버리지 · 60초', 'Virtual 100M KRW · 10x · 60 s', '虚拟资金1亿 · 10倍杠杆 · 60秒', '仮想資金1億 · 10倍レバレッジ · 60秒'],
    gmEquity: ['순자산', 'Equity', '净资产', '純資産'],
    gmPnl: ['평가손익', 'P&L', '浮动盈亏', '評価損益'],
    gmLeft: ['남은 시간', 'Time left', '剩余时间', '残り時間'],
    gmLong: ['풀매수 (10x 롱)', 'Full long (10x)', '满仓做多 (10x)', 'フル買い (10x)'],
    gmShort: ['공매도 (10x 숏)', 'Short (10x)', '做空 (10x)', '空売り (10x)'],
    gmClose: ['익절/손절(청산)', 'Take profit / close', '止盈/止损（平仓）', '利確/損切（決済）'],
    gmStart: ['시작', 'Start', '开始', 'スタート'],
    gmReady: ['시작을 누르면 60초가 흐릅니다', 'Press start — 60 seconds on the clock', '点击开始，60秒开始计时', 'スタートで60秒開始'],
    gmNote: ['오락용 가상 게임 — 실제 주문·투자와 무관합니다', 'Just a game — no real orders or money', '仅为娱乐游戏，与真实交易无关', '娯楽用の仮想ゲーム — 実際の取引とは無関係'],
    gmBoom: ['💥 강제 청산! 0원 엔딩!', '💥 Liquidated! Zero ending!', '💥 强制平仓！归零结局！', '💥 強制決済！ゼロ円エンディング！'],
    gmLiquidated: ['증거금 소진 — 강제 청산', 'Margin wiped out — liquidated', '保证金耗尽 — 强制平仓', '証拠金消滅 — 強制決済'],
    gmDone: ['60초 종료', 'Time is up', '60秒结束', '60秒終了'],
    gmBest: ['최고 기록', 'Best record', '最高记录', '最高記録'],
    gmStartCap: ['시작 자본', 'Starting capital', '起始资金', '開始資金'],
    gmShare: ['결과 카드 공유', 'Share result card', '分享结果卡', '結果カードを共有'],
    gmAgain: ['다시 하기', 'Play again', '再来一次', 'もう一度'],
    gmFinal: ['최종 자산', 'Final equity', '最终资产', '最終資産'],
    gmReturn: ['수익률', 'Return', '收益率', 'リターン'],
    toolsTitle: ['부가 도구', 'Extra tools', '附加工具', '便利ツール'],
    toolsSub: ['물타기 계산기 · 60초 단타 챌린지', 'Averaging calculator · 60 s scalp game', '补仓计算器 · 60秒短线游戏', 'ナンピン計算・60秒スキャルプ'],
    /* 💥 v4.9.2 · BTC·ETH 4대 거래소 종합 청산맵 → v4.9.8 청산 히트맵 → v4.9.9m 거래소 종합 청산맵(OKX·Gate·Bitget 캔들 합산 + Binance·Bybit·OKX·Bitget 실청산 보정) */
    liqTitle: ['거래소 종합 청산맵', 'All-exchange liq map', '交易所综合清算图', '取引所総合清算マップ'],
    liqSub: ['청산 추정', 'Liq estimate', '清算估算', '清算推定'],
    liqExAll: ['거래소 종합', 'All exchanges', '交易所综合', '取引所総合'],
    liqAsOf: ['갱신', 'Updated', '更新', '更新'],
    liqFold: ['접기', 'Fold', '收起', '折りたたむ'],
    liqUnfold: ['펼치기', 'Open', '展开', '開く'],
    /* v4.9.9p · 분봉(5m·15m)·시간봉(1h) + 가로 시간축 확대·축소(줌) */
    liqTf5m: ['5분', '5m', '5分钟', '5分'],
    liqTf15m: ['15분', '15m', '15分钟', '15分'],
    liqTf1h: ['1시간', '1h', '1小时', '1時間'],
    liqZoomIn: ['확대', 'Zoom in', '放大', '拡大'],
    liqZoomOut: ['축소', 'Zoom out', '缩小', '縮小'],
    liqZoomReset: ['원래 크기(1×)', 'Reset zoom (1×)', '还原(1×)', 'リセット(1×)'],
    liqZoomLeft: ['왼쪽(과거)', 'Left (past)', '左(过去)', '左(過去)'],
    liqZoomRight: ['오른쪽(최근)', 'Right (recent)', '右(最近)', '右(最近)'],
    liqZoomState: ['확대 {z}× · 보이는 봉 {v}/{n}', 'Zoom {z}× · {v}/{n} bars visible', '放大 {z}× · 可见 {v}/{n} 根', '拡大 {z}×・表示 {v}/{n}本'],
    liqZoomHint: ['핀치·휠로 확대/축소 · ←→로 이동 · 두 번 탭하면 1×', 'Pinch or wheel to zoom · ←→ to pan · double-tap for 1×', '双指/滚轮缩放 · ←→ 移动 · 双击还原 1×', 'ピンチ・ホイールで拡大縮小・←→で移動・ダブルタップで1×'],
    liqTf24: ['24시간', '24h', '24小时', '24時間'],
    liqTf3d: ['3일', '3d', '3天', '3日'],
    liqTf7d: ['1주', '1w', '1周', '1週'],
    /* v4.9.9f · 일봉(1d)·주봉(1w)·월봉(1m) + ❓ 보는 법 가이드 */
    liqTf1d: ['일봉', '1D', '日线', '日足'],
    liqTf1w: ['주봉', '1W', '周线', '週足'],
    liqTf1m: ['월봉', '1M', '月线', '月足'],
    liqHelpBtn: ['보는 법', 'How to read', '怎么看', '見方'],
    helpAria: ['도움말', 'Help', '帮助', 'ヘルプ'],
    liqHelpTitle: ['거래소 종합 청산맵 보는 법', 'How to read the all-exchange map', '交易所综合清算图怎么看', '取引所総合清算マップの見方'],
    /* v4.9.9m · 📊 데이터 출처 — 모델(캔들 거래대금 합산) 거래소 · 실청산(liquidation.lol) 거래소 */
    liqSrcT: ['데이터 출처', 'Data source', '数据来源', 'データ出典'],
    liqSrcModel: ['모델 {ex}', 'Model {ex}', '模型 {ex}', 'モデル {ex}'],
    liqSrcReal: ['실청산 {ex}', 'Real liqs {ex}', '实清算 {ex}', '実清算 {ex}'],
    /* v4.9.9j · ❓ 보는 법 — 2동그라미 심플판: 배지 라벨 2개 + 2줄 설명 */
    liqExN1: ['① 옛날 물량(청산됨)', '① Old volume (closed)', '① 以前的量(已清算)', '① 昔の量(清算済み)'],
    liqExN2: ['② 지금 남은 물량', '② Volume left now', '② 现在剩下的量', '② 今残っている量'],
    liqExCur: ['현재가', 'Last', '现价', '現在値'],
    liqExPast: ['과거', 'past', '过去', '過去'],
    liqExNow: ['현재', 'now', '现在', '現在'],
    liqExWarn: ['※ 거래소 종합 추정 모델이라 참고 가격대로 보세요.', '※ It is an aggregated-exchange estimate, so read it as reference price levels.', '※ 这是交易所综合估算模型，请当作参考价位。', '※ 取引所の総合推定モデルなので、参考価格帯として見てください。'],
    liqHelpL1K: ['① 왼쪽 밝은 띠', '① Left bright band', '① 左侧亮带', '① 左の明るい帯'],
    liqHelpL1: ['옛날에 쌓여 있던 물량', 'Volume that piled up back then', '以前累积的量', '昔積み上がっていた量'],
    liqHelpL1P: ['(그 뒤 캔들이 뚫었으면 이미 청산됨!)', '(if candles broke through it, it is already closed!)', '（后来K线突破后，就已清算！）', '（その後ローソクが突破していれば清算済み！）'],
    liqHelpL2K: ['② 맨 오른쪽 밝은 띠', '② Far-right bright band', '② 最右侧亮带', '② 一番右の明るい帯'],
    liqHelpL2: ['지금도 남아 있는 물량', 'Volume still sitting there now', '现在仍然剩下的量', '今も残っている量'],
    liqHelpL2P: ['(앞으로 닿으면 터질 곳!)', '(if price reaches it, that is where it pops!)', '（以后触及就会爆！）', '（これから届けば弾ける場所！）'],
    liqWin1h: ['1시간', '1h', '1小时', '1時間'],
    liqWin4h: ['4시간', '4h', '4小时', '4時間'],
    liqWin24h: ['24시간', '24h', '24小时', '24時間'],
    liqCntUnit: ['{n}건', '{n} fills', '{n}笔', '{n}件'],
    liqLong: ['롱', 'Long', '多', 'ロング'],
    liqShort: ['숏', 'Short', '空', 'ショート'],
    liqGaugeAll: ['4대 거래소 전체(모든 코인) 기준 · 롱/숏 비율은 청산 금액 기준', 'All coins on the 4 exchanges · long/short share by USD liquidated', '四大交易所全部币种 · 多空比例为清算金额占比', '4大取引所の全コイン・ロング/ショート比率は清算額ベース'],
    liqMapT: ['청산 히트맵', 'Liquidation heatmap', '清算热力图', '清算ヒートマップ'],
    liqMapS: ['시간 × 가격({n}구간) · 청산 추정량(USD)', 'Time × price ({n} bins) · estimated liq (USD)', '时间×价格({n}区间) · 清算估算量(USD)', '時間×価格({n}区分)・清算推定量(USD)'],
    liqLegendHeat: ['낮음~높음 청산 추정', 'Low→High liq estimate', '低→高 清算估算', '低〜高 清算推定'],
    liqLegendCandle: ['캔들 ({src})', 'Candles ({src})', 'K线 ({src})', 'ローソク ({src})'],
    liqLegendNote: ['추정치 · 참고용', 'Estimate · reference', '估算 · 仅供参考', '推定値・参考用'],
    liqOhlcO: ['시', 'O', '开', '始'],
    liqOhlcH: ['고', 'H', '高', '高'],
    liqOhlcL: ['저', 'L', '低', '安'],
    liqOhlcC: ['종', 'C', '收', '終'],
    liqHoverLiq: ['청산 추정', 'Est. liq', '清算估算', '清算推定'],
    liqHeatWait: ['히트맵 불러오는 중…', 'Loading heatmap…', '正在加载热力图…', 'ヒートマップ読み込み中…'],
    liqHeatErr: ['히트맵을 못 불러왔어요', 'Heatmap unavailable', '无法加载热力图', 'ヒートマップを取得できません'],
    liqLegendShort: ['숏 청산 (현재가 위 · 초록)', 'Short liq (above price · green)', '空头清算（现价上方·绿）', 'ショート清算（現在値の上・緑）'],
    liqLegendLong: ['롱 청산 (현재가 아래 · 빨강)', 'Long liq (below price · red)', '多头清算（现价下方·红）', 'ロング清算（現在値の下・赤）'],
    liqLegendCum: ['누적 청산 곡선', 'Cumulative liq curve', '累计清算曲线', '累積清算カーブ'],
    liqCardLegLong: ['롱 청산 (아래)', 'Long (below)', '多（下方）', 'ロング（下）'],
    liqCardLegShort: ['숏 청산 (위)', 'Short (above)', '空（上方）', 'ショート（上）'],
    liqCum: ['누적', 'cum.', '累计', '累積'],
    liqLegendEst: ['레버리지 추정', 'Leverage estimate', '杠杆估算', 'レバレッジ推定'],
    liqCur: ['현재가', 'Last', '现价', '現在値'],
    liqTapHint: ['히트맵을 누르거나 움직이면 시간·가격 상세가 표시돼요', 'Tap or drag on the heatmap for time and price details', '点击或拖动热力图查看时间与价格明细', 'ヒートマップをタップ・なぞると時間と価格の詳細を表示'],
    liqNone: ['최근 청산 없음', 'no recent liquidations', '近期无清算', '直近の清算なし'],
    liqEstT: ['레버리지 추정 청산 구간', 'Estimated liquidation zones by leverage', '杠杆估算清算区', 'レバレッジ別 推定清算ゾーン'],
    liqEstS: ['OI · OKX 롱숏비율 기반 추정 (참고값)', 'Estimated from OI · OKX long/short ratio (reference)', '基于 OI · OKX 多空比估算（参考）', 'OI・OKX ロングショート比から推定（参考値）'],
    liqLev: ['레버리지', 'Leverage', '杠杆', 'レバレッジ'],
    liqEstLong: ['롱 청산 추정', 'Est. long liq', '多头估算', 'ロング推定'],
    liqEstShort: ['숏 청산 추정', 'Est. short liq', '空头估算', 'ショート推定'],
    liqEstNa: ['추정 데이터 없음', 'No estimate', '无估算数据', '推定データなし'],
    liqFeedT: ['실시간 4대 거래소 강제청산', 'Live forced liquidations', '实时四大交易所强制清算', 'リアルタイム強制清算'],
    liqFeedS: ['{n}건 · {m}', '{n} fills · {m}', '{n}笔 · {m}', '{n}件・{m}'],
    liqMin: ['분', 'min', '分钟', '分'],
    liqFeedEmpty: ['최근 청산 내역이 없어요', 'No recent liquidations', '暂无近期清算', '直近の清算はありません'],
    liqRatio: ['OKX 롱숏비율', 'OKX L/S ratio', 'OKX 多空比', 'OKX L/S比'],
    liqOi: ['미결제약정 OI', 'Open interest', '未平仓合约 OI', '建玉 OI'],
    liqWin1: ['1h 청산', '1h liq', '1h清算', '1h清算'],
    liqWin24: ['24h 청산', '24h liq', '24h清算', '24h清算'],
    liqFail: ['청산 데이터를 못 불러왔어요', 'Could not load liquidation data', '无法加载清算数据', '清算データを取得できません'],
    liqSrc: ['출처: 실시간 청산·롱숏비율·미결제약정은 Binance·Bybit·OKX·Bitget 4대 거래소 공개 스트림(liquidation.lol) · OKX 5분 롱숏비율 · Bitget/OKX 미결제약정. 청산 히트맵은 {m} 무기한 선물 캔들 거래대금을 시간대별로 합산한 종합 거래대금에 레버리지 가중치(3~100x)·유지증거금 0.5% 가정을 적용하고 {r} 실제 강제청산으로 보정한 추정치(참고용)이며 실제 청산 규모와 다를 수 있습니다.', 'Sources: live liquidations, long/short ratio and open interest from the Binance·Bybit·OKX·Bitget public streams (liquidation.lol) · OKX 5m long/short ratio · Bitget/OKX open interest. The heatmap is an estimate built from aggregated {m} perpetual candle turnover by time bucket, with leverage weights (3–100x) and a 0.5% maintenance-margin assumption, corrected with real forced liquidations from {r}; for reference only.', '来源：实时清算、多空比与未平仓合约来自 Binance·Bybit·OKX·Bitget 四大交易所公开数据 (liquidation.lol) · OKX 5分钟多空比 · Bitget/OKX 未平仓合约。清算热力图按时间区段汇总 {m} 永续K线成交额，再按杠杆权重(3–100x)与0.5%维持保证金估算，并用 {r} 实际强制清算进行修正，仅供参考。', '出典: リアルタイム清算・ロングショート比・建玉は Binance・Bybit・OKX・Bitget 4大取引所の公開ストリーム (liquidation.lol)・OKX 5分ロングショート比・Bitget/OKX 建玉。清算ヒートマップは {m} 無期限先物のローソク足売買代金を時間帯ごとに合算した総合売買代金に、レバレッジ比重(3〜100x)・維持証拠金0.5%前提を適用し、{r} の実際の強制清算で補正した推定値（参考用）です。'],
    dDay: ['일', 'Sun', '日', '日'], dMon: ['월', 'Mon', '一', '月'], dTue: ['화', 'Tue', '二', '火'],
    dWed: ['수', 'Wed', '三', '水'], dThu: ['목', 'Thu', '四', '木'], dFri: ['금', 'Fri', '五', '金'], dSat: ['토', 'Sat', '六', '土'],
    /* ═══ v4.10.1 · 🌌 5대 3D 월드 리마스터 · 화성 · 미니게임 · 실시간 날씨 · 황금 말씀 함 ═══ */
    spMars: ['화성', 'Mars', '火星', '火星'],
    spMarsTtl: ['🚀 화성 가즈아 기지', '🚀 Mars Gazua Base', '🚀 火星加油基地', '🚀 火星ガズア基地'],
    spMarsSub: ['붉은 화성에서 로켓 발사·저중력 산책, BTC 홀로그램 차트', 'Rocket launch and low-gravity walk on red Mars, BTC hologram chart', '在红色火星发射火箭、低重力漫步，BTC全息图表', '赤い火星でロケット発射・低重力散歩、BTCホログラムチャート'],
    /* 날씨 토글 */
    wxLabel: ['날씨', 'Weather', '天气', '天気'],
    wxAuto: ['자동', 'Auto', '自动', '自動'],
    wxClear: ['맑음', 'Clear', '晴', '晴れ'],
    wxRain: ['비', 'Rain', '雨', '雨'],
    wxFest: ['축제', 'Festival', '庆典', '祭り'],
    wxAutoLive: ['자동 · {src} {pct}', 'Auto · {src} {pct}', '自动 · {src} {pct}', '自動 · {src} {pct}'],
    wxAutoFail: ['자동 · 시세 대기', 'Auto · waiting', '自动 · 等待行情', '自動 · 相場待ち'],
    wxClearTip: ['☀️/🌙 맑음 — 기본 하늘', '☀️/🌙 Clear — default sky', '☀️/🌙 晴 — 默认天空', '☀️/🌙 晴れ — 通常の空'],
    wxRainTip: ['🌧️ 비 — 빗방울 + 어두운 톤', '🌧️ Rain — raindrops and dimmer tones', '🌧️ 雨 — 雨滴与暗色调', '🌧️ 雨 — 雨粒と暗いトーン'],
    wxFestTip: ['🎉 축제 — 불꽃놀이 + 골드 파티클', '🎉 Festival — fireworks and gold particles', '🎉 庆典 — 烟花与金色粒子', '🎉 祭り — 花火と金色パーティクル'],
    /* ⛪ 예배당 리마스터 + 황금 말씀 함 */
    chCandle: ['촛불 켜기', 'Light candles', '点燃蜡烛', 'ろうそくを灯す'],
    chOrgan: ['파이프오르간', 'Pipe organ', '管风琴', 'パイプオルガン'],
    chVerseBox: ['황금 말씀 함', 'Golden Word box', '黄金圣言盒', '黄金みことば箱'],
    chVerseOpen: ['📜 황금 말씀 함 열기', '📜 Open the Golden Word box', '📜 打开黄金圣言盒', '📜 黄金みことば箱を開ける'],
    chCandleBub: ['촛불이 환하게 켜졌어요 🕯️', 'The candles glow brightly 🕯️', '蜡烛亮起来了🕯️', 'ろうそくが明るく灯りました🕯️'],
    chOrganBub: ['♪ 파이프오르간 선율', '♪ Pipe organ melody', '♪ 管风琴旋律', '♪ パイプオルガンの旋律'],
    vboxTitle: ['📜 황금 말씀 함', '📜 Golden Word box', '📜 黄金圣言盒', '📜 黄金みことば箱'],
    vboxSub: ['제단 옆 황금 말씀 함에서 오늘의 말씀을 꺼내요', 'Take today’s verse from the golden box by the altar', '从祭坛旁的黄金圣言盒取出今日圣言', '祭壇の横の黄金みことば箱から今日のみことばを'],
    vboxOpening: ['함이 열리는 중…', 'Opening the box…', '盒子正在打开…', '箱を開けています…'],
    vboxRefLabel: ['오늘의 말씀', 'Verse of the day', '今日圣言', '今日のみことば'],
    vboxCopy: ['📋 복사', '📋 Copy', '📋 复制', '📋 コピー'],
    vboxCopied: ['말씀을 복사했어요', 'Verse copied', '已复制圣言', 'みことばをコピーしました'],
    vboxAgain: ['🎲 다시 뽑기', '🎲 Draw again', '🎲 再抽一次', '🎲 もう一度引く'],
    vboxSave: ['📷 저장', '📷 Save', '📷 保存', '📷 保存'],
    vboxClose: ['닫기', 'Close', '关闭', '閉じる'],
    vboxBub: ['오늘의 말씀이네요 📜', 'Here is today’s verse 📜', '是今天的圣言呢📜', '今日のみことばですね📜'],
    vboxMed: ['묵상', 'Reflection', '默想', '黙想'],
    /* ☸️ 법당 리마스터 + 목탁 리듬 챌린지 */
    tpIncense: ['향 피우기', 'Light incense', '上香', 'お香を焚く'],
    tpBowl: ['싱잉볼', 'Singing bowl', '颂钵', 'シンギングボウル'],
    tpFloat: ['연등 날리기', 'Float a lantern', '放飞灯笼', '提灯を飛ばす'],
    tpPalms: ['합장', 'Join palms', '合掌', '合掌'],
    tpIncenseBub: ['향 연기가 모락모락 🪔', 'Incense smoke curls up 🪔', '香烟袅袅🪔', 'お香の煙がゆらり🪔'],
    tpBowlBub: ['싱잉볼이 은은하게 울려요 🎵', 'The singing bowl rings softly 🎵', '颂钵悠悠回响🎵', 'シンギングボウルが優しく響く🎵'],
    tpFloatBub: ['연등을 하늘로 띄웠어요 🪷', 'A lantern floats up to the sky 🪷', '灯笼飞向天空🪷', '提灯を空へ浮かべました🪷'],
    tpPalmsBub: ['합장 — 마음을 가다듬어요 🙏', 'Palms joined — settling the mind 🙏', '合掌——静下心来🙏', '合掌——心を整えます🙏'],
    tpRhythm: ['🥁 목탁 리듬 챌린지', '🥁 Moktak rhythm challenge', '🥁 木鱼节奏挑战', '🥁 木魚リズム挑戦'],
    tpRhythmTtl: ['🥁 목탁 리듬 챌린지', '🥁 Moktak rhythm challenge', '🥁 木鱼节奏挑战', '🥁 木魚リズム挑戦'],
    tpRhythmSub: ['낙하하는 황금 연꽃에 맞춰 터치! 콤보 10·30·108에서 연등이 밝아져요', 'Tap as golden lotus flowers fall! Combos at 10·30·108 light the lanterns', '金色莲花落下时点击！10·30·108连击点亮灯笼', '落ちる金の蓮に合わせてタップ！10・30・108コンボで提灯が灯る'],
    tpRhythmHit: ['🥁 치기', '🥁 Hit', '🥁 敲', '🥁 叩く'],
    tpRhythmStart: ['시작!', 'Start!', '开始！', 'スタート！'],
    tpRhythmAgain: ['다시 도전', 'Again', '再来一次', 'もう一度'],
    tpRhythmClose: ['닫기', 'Close', '关闭', '閉じる'],
    tpRhythmCombo: ['콤보 {n}', 'Combo {n}', '连击 {n}', 'コンボ {n}'],
    tpRhythmScore: ['점수 {n} · 콤보 {c} · 최고 {b}', 'Score {n} · combo {c} · best {b}', '得分 {n} · 连击 {c} · 最高 {b}', 'スコア {n} · コンボ {c} · 最高 {b}'],
    tpRhythmPerfect: ['PERFECT!', 'PERFECT!', 'PERFECT!', 'PERFECT!'],
    tpRhythmGood: ['GOOD', 'GOOD', 'GOOD', 'GOOD'],
    tpRhythmMiss: ['MISS', 'MISS', 'MISS', 'MISS'],
    tpRhythmM10: ['10콤보! 연등이 밝아져요 🪷', '10 combo! Lanterns light up 🪷', '10连击！灯笼亮起🪷', '10コンボ！提灯が灯る🪷'],
    tpRhythmM30: ['30콤보!! 싱잉볼이 울려요 🎵', '30 combo!! The singing bowl rings 🎵', '30连击！！颂钵响起🎵', '30コンボ！！シンギングボウルが鳴る🎵'],
    tpRhythmM108: ['108콤보!!! 108배 완성 🙏', '108 combo!!! 108 bows complete 🙏', '108连击！！！108拜完成🙏', '108コンボ！！！108拝達成🙏'],
    /* 🌉 한강 리마스터 + 황금 라면 */
    hgVending: ['자판기 캔커피', 'Vending coffee', '自动售货机咖啡', '自販機コーヒー'],
    hgBoat: ['소원 종이배', 'Wish paper boat', '心愿纸船', '願いの紙舟'],
    hgFireworks: ['불꽃놀이', 'Fireworks', '烟花', '花火'],
    hgVendingBub: ['캔커피 덜그럭~ ☕', 'Can coffee clunk~ ☕', '罐装咖啡咣当~☕', '缶コーヒーがガタッと☕'],
    hgBoatBub: ['소원을 담아 종이배를 띄워요 🚤', 'Sending a wish on a paper boat 🚤', '带着心愿放下纸船🚤', '願いを込めて紙舟を浮かべます🚤'],
    hgFwBub: ['불꽃놀이 펑펑! 🎆', 'Fireworks burst! 🎆', '烟花绽放！🎆', '花火がドーン！🎆'],
    hgRamenGame: ['🍜 황금 라면 끓이기', '🍜 Golden Han River ramen', '🍜 黄金汉江拉面', '🍜 黄金漢江ラーメン'],
    hgRamenGameTtl: ['🍜 황금 한강 라면 끓이기', '🍜 Golden Han River ramen', '🍜 黄金汉江拉面', '🍜 黄金漢江ラーメン'],
    hgRamenGameSub: ['게이지가 황금 존(꼬들꼬들!)에 올 때 터치!', 'Tap when the gauge hits the golden zone (just right!)', '指针到黄金区（劲道！）时点击！', 'ゲージが黄金ゾーン（ちょうどいい！）に来たらタッチ！'],
    hgRamenTap: ['🔥 지금!', '🔥 Now!', '🔥 现在！', '🔥 今！'],
    hgRamenAgain: ['다시 끓이기', 'Cook again', '再煮一次', 'もう一度茹でる'],
    hgRamenClose: ['닫기', 'Close', '关闭', '閉じる'],
    hgRamenSSS: ['SSS급 계란라면 🥚', 'SSS-grade egg ramen 🥚', 'SSS级鸡蛋拉面🥚', 'SSS級 卵ラーメン🥚'],
    hgRamenSSSSub: ['꼬들꼬들 완벽한 타이밍! 계란까지 톡', 'Perfect chewy timing — with an egg on top', '劲道完美时机！再加个鸡蛋', 'ちょうどいい食感！卵ものせて'],
    hgRamenGood: ['꼬들꼬들 라면 🍜', 'Chewy ramen 🍜', '劲道拉面🍜', 'ちょうどいい食感🍜'],
    hgRamenGoodSub: ['먹을 만해요. 황금 존에 한 발짝', 'Good enough — a step from the golden zone', '还不错，离黄金区一步', 'まあまあ。黄金ゾーンまであと少し'],
    hgRamenRaw: ['설익은 라면 😬', 'Undercooked ramen 😬', '夹生拉面😬', '生煮えラーメン😬'],
    hgRamenRawSub: ['면이 좀 뻣뻣해요. 조금 더 기다려요', 'The noodles are a bit stiff — wait a little longer', '面条有点硬，再等一会儿', '麺が少し硬い。もう少し待とう'],
    hgRamenBurn: ['불은 라면 🔥', 'Burnt ramen 🔥', '糊掉的面🔥', '焦げたラーメン🔥'],
    hgRamenBurnSub: ['탄 냄새… 물을 끓이고 다시!', 'Smells burnt… boil again!', '有糊味……重新煮！', '焦げ臭い…お湯を沸かし直し！'],
    hgRamenPot: ['냄비 온도', 'Pot heat', '锅温', '鍋の温度'],
    /* 🖥️ 트레이딩룸 미니게임 */
    tr3Guess: ['📈 5초 급등/급락 찍기', '📈 5-second up or down', '📈 5秒涨跌竞猜', '📈 5秒 上昇/下落当て'],
    tr3GuessTtl: ['📈 5초 급등/급락 찍기', '📈 5-second up or down', '📈 5秒涨跌竞猜', '📈 5秒 上昇/下落当て'],
    tr3GuessSub: ['5초 뒤 차트가 빨강(상승)일까 파랑(하락)일까?', 'In 5 seconds will the chart be red (up) or blue (down)?', '5秒后图表是红（涨）还是蓝（跌）？', '5秒後、チャートは赤（上昇）か青（下落）か？'],
    tr3GuessUp: ['🔴 빨강 · 상승', '🔴 Red · Up', '🔴 红 · 上涨', '🔴 赤 · 上昇'],
    tr3GuessDown: ['🔵 파랑 · 하락', '🔵 Blue · Down', '🔵 蓝 · 下跌', '🔵 青 · 下落'],
    tr3GuessWait: ['{s}초 뒤 공개…', 'Reveal in {s}s…', '{s}秒后揭晓…', '{s}秒後に公開…'],
    tr3GuessPick: ['빨강? 파랑? 골라요!', 'Red or blue? Pick one!', '红还是蓝？选吧！', '赤か青か、選ぼう！'],
    tr3GuessWin: ['정답! {d} {pct}', 'Correct! {d} {pct}', '答对了！{d} {pct}', '正解！{d} {pct}'],
    tr3GuessLose: ['땡! {d} {pct}', 'Miss! {d} {pct}', '错了！{d} {pct}', 'ハズレ！{d} {pct}'],
    tr3GuessStreak: ['🔥 {n}연승', '🔥 {n} in a row', '🔥 {n}连胜', '🔥 {n}連勝'],
    tr3GuessAgain: ['다음 판', 'Next round', '下一局', '次のラウンド'],
    tr3GuessClose: ['닫기', 'Close', '关闭', '閉じる'],
    tr3GuessStart: ['시작', 'Start', '开始', 'スタート'],
    tr3TrophyBub: ['🏆 연승 트로피 등장!', '🏆 Win-streak trophy unlocked!', '🏆 连胜奖杯登场！', '🏆 連勝トロフィー登場！'],
    /* 🚀 화성 가즈아 기지 */
    marsLoading: ['화성 기지를 준비하는 중…', 'Preparing the Mars base…', '正在准备火星基地…', '火星基地を準備中…'],
    marsFail: ['3D 화성 기지를 불러오지 못했어요', 'Could not load the 3D Mars base', '无法加载3D火星基地', '3D火星基地を読み込めませんでした'],
    marsHint: ['바닥 탭 이동 · 드래그 회전', 'Tap floor to walk · drag to rotate', '点地板移动 · 拖动旋转', '床タップで移動・ドラッグで回転'],
    marsChip: ['🚀 BTC 차트 홀로그램 · 실시간', '🚀 BTC chart hologram · live', '🚀 BTC图表全息 · 实时', '🚀 BTCチャートホログラム · リアルタイム'],
    marsJump: ['저중력 점프', 'Low-G jump', '低重力跳跃', '低重力ジャンプ'],
    marsRover: ['로버 구경', 'See the rover', '看探测车', 'ローバーを見る'],
    marsChute: ['🪂 낙하산 탈출', '🪂 Parachute escape', '🪂 降落伞逃生', '🪂 パラシュート脱出'],
    marsRest: ['돔 휴식', 'Dome rest', '圆顶休息', 'ドームで休憩'],
    marsLaunch: ['🚀 로켓 발사', '🚀 Launch rocket', '🚀 火箭发射', '🚀 ロケット発射'],
    marsJumpBub: ['중력이 약해요! 한 번에 높이 뛴다 🚀', 'Low gravity! Huge leaps 🚀', '重力很弱！轻轻一跳就很高🚀', '重力が弱い！大きく跳べる🚀'],
    marsRoverBub: ['화성 탐사 로버다… 귀엽네 🤖', 'The Mars rover… cute 🤖', '火星探测车……好可爱🤖', '火星探査ローバー…かわいい🤖'],
    marsChuteBub: ['으아아 떡락 탈출 🪂', 'Whoa, bailing out 🪂', '啊啊啊 暴跌逃生🪂', 'うわああ 暴落脱出🪂'],
    marsRestBub: ['유리 돔 안은 따뜻하다… 🌱', 'The glass dome is warm… 🌱', '玻璃圆顶里很温暖……🌱', 'ガラスドームは暖かい…🌱'],
    marsOrbit: ['화성 궤도 도달 ×100배! 🚀', 'Mars orbit reached ×100! 🚀', '抵达火星轨道 ×100倍！🚀', '火星軌道到達 ×100倍！🚀'],
    marsOrbitSub: ['완벽한 점화 타이밍! 로켓이 하늘로 솟구쳤어요', 'Perfect ignition timing! The rocket soared', '点火时机完美！火箭冲上天空', '完璧な点火タイミング！ロケットが舞い上がった'],
    marsCrash: ['5m 추락 (낙하산!) 🪂', 'Crashed at 5m (parachute!) 🪂', '5米坠落（降落伞！）🪂', '5m墜落（パラシュート！）🪂'],
    marsCrashSub: ['엔진 출력이 어긋났어요. 다시 도전!', 'Engine power off — try again!', '引擎推力没对上，再来一次！', 'エンジン出力がずれた。再挑戦！'],
    marsGameTtl: ['🚀 로켓 발사 타이밍 게임', '🚀 Rocket launch timing game', '🚀 火箭发射时机游戏', '🚀 ロケット発射タイミングゲーム'],
    marsGameSub: ['3·2·1 카운트다운 뒤 엔진 출력 게이지가 초록 존에 올 때 점화!', 'After 3·2·1, ignition when the engine gauge hits the green zone!', '3·2·1倒数后，推力指针到绿色区时点火！', '3・2・1カウントダウン後、出力ゲージが緑ゾーンに来たら点火！'],
    marsGameTap: ['🔥 점화!', '🔥 Ignite!', '🔥 点火！', '🔥 点火！'],
    marsGameAgain: ['다시 발사', 'Launch again', '再次发射', 'もう一度発射'],
    marsGameClose: ['닫기', 'Close', '关闭', '閉じる'],
    marsCount: ['T-{n}', 'T-{n}', 'T-{n}', 'T-{n}'],
    marsFuel: ['엔진 출력', 'Engine power', '引擎推力', 'エンジン出力'],
    marsGo: ['발사!!', 'Liftoff!', '发射！！', '発射！！'],
    marsRocketBub: ['3…2…1… 발사! 🚀', '3…2…1… liftoff! 🚀', '3…2…1… 发射！🚀', '3…2…1… 発射！🚀'],
    /* ═══ v4.10.1 추가 · 코디 · 자유카메라 · 조이스틱 · 근접 배지 ═══ */
    avCody: ['코디', 'Style', '穿搭', 'コーデ'],
    avOutfit: ['의상', 'Outfit', '服装', '衣装'],
    avHair: ['머리색', 'Hair', '发色', '髪色'],
    avAcc: ['액세서리', 'Accessory', '配饰', 'アクセサリー'],
    avClose: ['닫기', 'Close', '关闭', '閉じる'],
    avOf0: ['기본 후드/가디건', 'Default', '默认', '基本'],
    avOf1: ['정장', 'Suit', '正装', 'スーツ'],
    avOf2: ['불장 레드', 'Bull Red', '牛市红', '強気レッド'],
    avOf3: ['떡락 블루', 'Bear Blue', '暴跌蓝', '暴落ブルー'],
    avOf4: ['홈웨어', 'Homewear', '家居服', '部屋着'],
    avOf5: ['럭셔리 골드', 'Luxury Gold', '奢华金', 'ラグジュアリーゴールド'],
    avHair0: ['다크브라운', 'Dark brown', '深棕', 'ダークブラウン'],
    avHair1: ['블랙', 'Black', '黑', 'ブラック'],
    avHair2: ['애쉬브라운', 'Ash brown', '灰棕', 'アッシュブラウン'],
    avHair3: ['금발', 'Blonde', '金发', '金髪'],
    avHair4: ['와인', 'Wine', '酒红', 'ワイン'],
    avHair5: ['실버', 'Silver', '银', 'シルバー'],
    avAcc0: ['헤드셋', 'Headset', '耳机', 'ヘッドセット'],
    avAcc1: ['안경', 'Glasses', '眼镜', 'メガネ'],
    avAcc2: ['선글라스', 'Sunglasses', '墨镜', 'サングラス'],
    avAcc3: ['황금 왕관', 'Gold crown', '黄金王冠', '黄金の王冠'],
    avAcc4: ['없음', 'None', '无', 'なし'],
    avSaved: ['코디 저장됨', 'Style saved', '穿搭已保存', 'コーデを保存'],
    camIn: ['확대', 'Zoom in', '放大', '拡大'],
    camOut: ['축소', 'Zoom out', '缩小', '縮小'],
    camReset: ['카메라 리셋', 'Reset camera', '重置视角', 'カメラリセット'],
    envBell: ['🔔 아멘 종 치기', '🔔 Ring the bell', '🔔 敲阿门钟', '🔔 アーメンの鐘を鳴らす'],
    envOrgan: ['🎹 파이프오르간 연주', '🎹 Play pipe organ', '🎹 演奏管风琴', '🎹 パイプオルガンを弾く'],
    envCandle: ['🕯️ 촛불 켜기', '🕯️ Light candles', '🕯️ 点燃蜡烛', '🕯️ ろうそくを灯す'],
    envVerse: ['📜 말씀 뽑기', '📜 Draw a verse', '📜 抽取圣言', '📜 みことばを引く'],
    envMoktak: ['🥁 목탁 치기', '🥁 Strike moktak', '🥁 敲木鱼', '🥁 木魚を鳴らす'],
    envBowl: ['🔔 싱잉볼 울리기', '🔔 Ring singing bowl', '🔔 敲颂钵', '🔔 シンギングボウル'],
    envIncense: ['🪔 향 피우기', '🪔 Light incense', '🪔 点香', '🪔 お香を焚く'],
    envBow: ['🙏 108배 절', '🙏 108 bows', '🙏 108拜', '🙏 108礼拝'],
    envRamen: ['🍜 라면 끓이기', '🍜 Cook ramyeon', '🍜 煮拉面', '🍜 ラーメンを作る'],
    envVending: ['🥤 자판기 캔커피', '🥤 Vending coffee', '🥤 自动贩卖机咖啡', '🥤 自販機コーヒー'],
    envBoat: ['⛵ 소원 종이배', '⛵ Wish paper boat', '⛵ 许愿纸船', '⛵ 願いの紙舟'],
    envFw: ['🎆 불꽃놀이', '🎆 Fireworks', '🎆 烟花', '🎆 花火'],
    envDesk: ['🖥️ 책상 앉기', '🖥️ Sit at desk', '🖥️ 坐在书桌', '🖥️ デスクに座る'],
    envBed: ['🛏️ 침대 눕기', '🛏️ Lie on bed', '🛏️ 躺床上', '🛏️ ベッドで寝る'],
    envSofa: ['🛋️ 소파·TV 보기', '🛋️ Sofa & TV', '🛋️ 沙发·TV', '🛋️ ソファ・TV'],
    envBar: ['🍜 미니바', '🍜 Mini bar', '🍜 迷你吧', '🍜 ミニバー'],
    envWindow: ['🪟 창가 구경', '🪟 Window view', '🪟 窗边', '🪟 窓辺'],
    envLaunch: ['🚀 로켓 발사', '🚀 Launch rocket', '🚀 火箭发射', '🚀 ロケット発射'],
    envRover: ['🤖 로버 구경', '🤖 View rover', '🤖 看探测车', '🤖 ローバーを見る'],
    envDome: ['🌱 돔 휴식', '🌱 Dome rest', '🌱 圆顶休息', '🌱 ドームで休憩'],
    envGuess: ['📈 5초 급등급락 찍기', '📈 5s up/down guess', '📈 5秒涨跌竞猜', '📈 5秒騰落当て'],
    envChute: ['🪂 낙하산 탈출', '🪂 Parachute escape', '🪂 降落伞逃生', '🪂 パラシュート脱出'],
  };

  /* ── 언어 ─────────────────────────────────────────────── */
  const LANGS = ['ko', 'en', 'zh', 'ja'];
  function detectLang() {
    const given = typeof CTX.lang === 'function' ? CTX.lang() : CTX.lang;
    if (LANGS.includes(given)) return given;
    try {
      if (window.ML && typeof window.ML.lang === 'function') {
        const v = window.ML.lang();
        if (LANGS.includes(v)) return v;
      }
    } catch (_) {}
    try {
      const v = String(localStorage.getItem('ml.lang') || '').replace(/"/g, '');
      if (LANGS.includes(v)) return v;
    } catch (_) {}
    return 'ko';
  }
  let LANG = detectLang();
  const LI = () => Math.max(0, LANGS.indexOf(LANG));
  function T(k, vars) {
    const row = L[k];
    let s = row ? (row[LI()] || row[0]) : k;
    if (vars) s = s.replace(/\{(\w+)\}/g, (m, g) => (vars[g] === undefined ? m : String(vars[g])));
    return s;
  }
  /** 앱 언어가 바뀌면(새로고침 없이) 다시 그린다 */
  function syncLang() {
    const v = detectLang();
    if (v !== LANG) { LANG = v; return true; }
    return false;
  }

  /* ── 유틸 ─────────────────────────────────────────────── */
  const isEl = (v) => !!(v && typeof v === 'object' && v.nodeType === 1);
  function box(container) {
    if (isEl(container)) return container;
    if (typeof container === 'string') { const n = document.querySelector(container); if (n) return n; }
    return document.body;
  }
  function h(tag, cls, txt) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt !== undefined) n.textContent = txt;
    return n;
  }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function num(v) {
    if (typeof v === 'number') return Number.isFinite(v) ? v : NaN;
    if (v == null) return NaN;
    const s = String(v).replace(/[,\s원₩$%]/g, '');
    if (!s || s === '-' || s === 'N/A') return NaN;
    const n = Number(s);
    return Number.isFinite(n) ? n : NaN;
  }
  const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
  function fmt(v, dp) {
    if (!isNum(v)) return '–';
    const d = dp === undefined ? (Math.abs(v) >= 1000 ? 0 : Math.abs(v) >= 10 ? 1 : 2) : dp;
    return v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function fmtSigned(v, dp) {
    if (!isNum(v)) return '–';
    return (v > 0 ? '+' : v < 0 ? '-' : '') + fmt(Math.abs(v), dp);
  }
  /** 금액 표기 — 한국어는 '원', 그 밖은 KRW(단위명) */
  function money(v, dp) {
    if (!isNum(v)) return '–';
    const d = dp === undefined ? (v >= 1000 ? 0 : 2) : dp;
    return fmt(v, d) + (LANG === 'ko' ? '원' : ' ' + T('kwon'));
  }
  function moneySigned(v, dp) {
    if (!isNum(v)) return '–';
    return (v > 0 ? '+' : v < 0 ? '-' : '') + money(Math.abs(v), dp);
  }
  function won(v) {
    if (!isNum(v)) return '–';
    const a = Math.abs(v);
    if (LANG === 'ko') {
      if (a >= 1e8) return (v / 1e8).toFixed(2) + '억';
      if (a >= 1e4) return fmt(v / 1e4, 0) + '만';
      return fmt(v, 0);
    }
    if (LANG === 'zh') {
      if (a >= 1e8) return (v / 1e8).toFixed(2) + '亿';
      if (a >= 1e4) return fmt(v / 1e4, 0) + '万';
      return fmt(v, 0);
    }
    if (LANG === 'ja') {
      if (a >= 1e8) return (v / 1e8).toFixed(2) + '億';
      if (a >= 1e4) return fmt(v / 1e4, 0) + '万';
      return fmt(v, 0);
    }
    if (a >= 1e9) return (v / 1e9).toFixed(2) + 'B';
    if (a >= 1e6) return (v / 1e6).toFixed(1) + 'M';
    if (a >= 1e3) return fmt(v / 1e3, 0) + 'K';
    return fmt(v, 0);
  }
  function fmtPct(v) {
    if (!isNum(v)) return '–';
    return (v > 0 ? '+' : v < 0 ? '-' : '') + fmt(Math.abs(v), 2) + '%';
  }
  function dirOf(v) { return !isNum(v) ? 'flat' : v > 0 ? 'up' : v < 0 ? 'down' : 'flat'; }
  function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }
  function trimNum(v, dp) {
    if (!isNum(v)) return '';
    const s = v.toFixed(dp === undefined ? 4 : dp).replace(/\.?0+$/, '');
    return s;
  }
  /** KST(UTC+9, 서머타임 없음) — Date 객체를 UTC 필드로 읽는다 */
  function kst(t) { return new Date((t === undefined ? Date.now() : t) + 9 * 3600e3); }
  function kstYmd(t) { return kst(t).toISOString().slice(0, 10); }
  function kstYmdCompact(t) { return kstYmd(t).replace(/-/g, ''); }
  function kstHM(t) { const d = kst(t); return String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0'); }
  function kstMins(t) { const d = kst(t); return d.getUTCHours() * 60 + d.getUTCMinutes(); }
  function kstWeekday(t) { return kst(t).getUTCDay(); }
  function isWeekend(t) { const d = kstWeekday(t); return d === 0 || d === 6; }
  const DAYKEY = ['dSun', 'dMon', 'dTue', 'dWed', 'dThu', 'dFri', 'dSat'];
  function dayName(t) { return T(DAYKEY[kstWeekday(t)]); }
  function relTime(at) {
    const s = Math.max(0, Math.round((Date.now() - at) / 1000));
    if (s < 60) return s + 's';
    if (s < 3600) return Math.round(s / 60) + 'm';
    return Math.round(s / 3600) + 'h';
  }
  function store(key, val) {
    try {
      if (val === undefined) { const v = localStorage.getItem('ml.v480.' + key); return v ? JSON.parse(v) : null; }
      localStorage.setItem('ml.v480.' + key, JSON.stringify(val));
      return val;
    } catch (_) { return null; }
  }
  function uid() {
    try { if (crypto && crypto.randomUUID) return crypto.randomUUID().replace(/-/g, '').slice(0, 16); } catch (_) {}
    return Math.random().toString(36).slice(2, 12) + Date.now().toString(36).slice(-4);
  }
  function onVisible(fn) {
    const run = () => { if (document.visibilityState !== 'hidden') fn(); };
    document.addEventListener('visibilitychange', run);
    return () => document.removeEventListener('visibilitychange', run);
  }
  function debounce(fn, ms) {
    let t = 0;
    return function () { clearTimeout(t); const a = arguments; t = setTimeout(() => fn.apply(null, a), ms); };
  }
  function whenClick(node, fn) {
    node.addEventListener('click', (e) => { e.preventDefault(); fn(e); });
    return node;
  }
  function meter(pct, cls) {
    const w = clamp(isNum(pct) ? pct : 0, 0, 100);
    return `<span class="w480-meter ${cls || ''}"><i style="width:${w.toFixed(1)}%"></i></span>`;
  }
  /* ── 네트워크 · 데이터 ─────────────────────────────────── */
  const NET = { fail: {}, lastErr: '' };

  async function jget(url, ms) {
    const ctl = new AbortController();
    const to = setTimeout(() => ctl.abort(), ms || 12000);
    try {
      const r = await fetch(url, { signal: ctl.signal, cache: 'no-store' });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const txt = await r.text();
      const i = txt.search(/[[{]/);
      if (i < 0) throw new Error('빈 응답');
      return JSON.parse(txt.slice(i));
    } finally { clearTimeout(to); }
  }
  async function jpost(url, body, ms) {
    const ctl = new AbortController();
    const to = setTimeout(() => ctl.abort(), ms || 12000);
    try {
      const r = await fetch(url, {
        method: 'POST', signal: ctl.signal,
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(body), cache: 'no-store',
      });
      const txt = await r.text();
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const i = txt.search(/[[{]/);
      return i < 0 ? null : JSON.parse(txt.slice(i));
    } finally { clearTimeout(to); }
  }
  const wurl = (path) => worker() + path;
  const viaProxy = (u, ct) => worker() + '/proxy?url=' + encodeURIComponent(u) + '&ct=' + (ct === undefined ? 20 : ct);

  const mem = new Map();
  async function cached(key, ttl, fn) {
    const c = mem.get(key);
    if (c && Date.now() - c.t < ttl) return c.v;
    const v = await fn();
    if (v !== undefined && v !== null) mem.set(key, { t: Date.now(), v });
    return v;
  }

  /* 🌊 한강 수온 — 워커 /hangang 1순위, 없으면 api.ivl.is 직접(CORS 열려 있음) */
  async function hangang() {
    const pre = cval('hangang', null);
    if (pre && isNum(num(pre.temp)) && Date.now() - (pre.at || 0) < 120000) {
      return { temp: num(pre.temp), station: pre.station || '', time: pre.time || '', at: pre.at || Date.now(), src: 'ctx' };
    }
    try {
      const j = await jget(wurl('/hangang'), 9000);
      const d = (j && (j.data || j.poll || j)) || {};
      const temp = num(d.temp !== undefined ? d.temp : (d.temperature !== undefined ? d.temperature : d.waterTemp));
      if (isNum(temp)) return { temp, station: d.station || d.location || d.place || '', time: d.time || d.observedAt || '', at: Date.now(), src: 'worker' };
    } catch (_) {}
    const j = await jget('https://api.ivl.is/hangangtemp/', 9000);
    const temp = num(j.temperature !== undefined ? j.temperature : j.temp);
    if (!isNum(temp)) throw new Error('수온 없음');
    return { temp, station: j.location || '', time: j.time || '', at: Date.now(), src: 'ivl' };
  }

  /* 네이버 실시간 시세 (지수/종목) — 프록시 경유 */
  function signedBy(cmp, raw) {
    const v = num(raw);
    if (!isNum(v)) return NaN;
    const code = String((cmp && cmp.code) || '');
    const name = String((cmp && cmp.name) || '').toUpperCase();
    if (code === '4' || code === '5' || name === 'LOWER_LIMIT' || name === 'FALLING' || name === 'FLAT_LOWER') return -Math.abs(v);
    if (code === '1' || code === '2' || name === 'UPPER_LIMIT' || name === 'RISING') return Math.abs(v);
    return 0;
  }
  async function naverPolling(kind, codes, ct) {
    const list = (Array.isArray(codes) ? codes : [codes]).map(String).filter(Boolean);
    if (!list.length) return [];
    const u = 'https://polling.finance.naver.com/api/realtime/domestic/' + kind + '/' + list.map(encodeURIComponent).join(',');
    const j = await jget(viaProxy(u, ct === undefined ? 5 : ct), 11000);
    const arr = (j && j.datas) || [];
    return arr.map((d) => {
      const p = num(d.closePrice);
      const cRaw = num(d.compareToPreviousClosePrice);
      const c = signedBy(d.compareToPreviousPrice, cRaw);
      const rRaw = Math.abs(num(d.fluctuationsRatio));
      const pc = isNum(rRaw) ? (c < 0 ? -rRaw : rRaw) : NaN;
      return {
        code: d.itemCode, name: d.stockName || '', p, c, pc,
        prev: isNum(p) && isNum(c) ? p - c : NaN,
        status: d.marketStatus || '', at: d.localTradedAt || '', src: '네이버',
      };
    });
  }
  async function naverStockQuote(code) {
    const a = await naverPolling('stock', code);
    return a[0] || null;
  }
  async function naverIndexQuote(code) {
    const a = await naverPolling('index', code);
    return a[0] || null;
  }

  /* 업비트 · 야후 · CNBC */
  async function upbitTicker(market) {
    const j = await jget(viaProxy('https://api.upbit.com/v1/ticker?markets=' + encodeURIComponent(market), 5), 11000);
    const d = Array.isArray(j) ? j[0] : null;
    if (!d) throw new Error('업비트 응답 없음');
    return { p: num(d.trade_price), pc: num(d.signed_change_rate) * 100, prev: num(d.prev_closing_price), at: d.trade_timestamp || Date.now(), src: '업비트' };
  }
  /* v4.9.9q · 여러 마켓 한 번에 — 트레이딩룸 4초 갱신용(ct 로 워커 캐시 초 제어) */
  async function upbitTickers(markets, ct) {
    const list = (Array.isArray(markets) ? markets : [markets]).map(String).filter(Boolean);
    if (!list.length) return {};
    const u = 'https://api.upbit.com/v1/ticker?markets=' + encodeURIComponent(list.join(','));
    const j = await jget(viaProxy(u, ct === undefined ? 5 : ct), 11000);
    const out = {};
    (Array.isArray(j) ? j : []).forEach((d) => {
      const p = num(d && d.trade_price);
      if (!(p > 0)) return;
      out[String(d.market || '')] = { p, pc: num(d.signed_change_rate) * 100, prev: num(d.prev_closing_price), at: d.trade_timestamp || Date.now(), src: '업비트' };
    });
    return out;
  }
  async function upbitCandles(market, count) {
    const j = await jget(viaProxy('https://api.upbit.com/v1/candles/days?market=' + encodeURIComponent(market) + '&count=' + (count || 120), 60), 14000);
    const arr = Array.isArray(j) ? j.slice() : [];
    return arr.reverse().map((d) => ({ t: d.candle_date_time_kst, c: num(d.trade_price) })).filter((x) => isNum(x.c));
  }
  async function yahooChart(sym, range, interval) {
    const u = 'https://query1.finance.yahoo.com/v8/finance/chart/' + encodeURIComponent(sym) +
      '?range=' + (range || '1d') + '&interval=' + (interval || '5m') + '&includePrePost=false';
    const j = await jget(viaProxy(u, 20), 13000);
    const r = j && j.chart && j.chart.result && j.chart.result[0];
    if (!r) throw new Error('야후 응답 없음');
    const meta = r.meta || {};
    const closes = ((r.indicators && r.indicators.quote && r.indicators.quote[0] && r.indicators.quote[0].close) || []).filter(isNum);
    return { meta, closes };
  }
  async function yahooQuote(sym) {
    const { meta, closes } = await yahooChart(sym, '1d', '5m');
    const p = num(meta.regularMarketPrice);
    const prev = num(meta.chartPreviousClose !== undefined ? meta.chartPreviousClose : meta.previousClose);
    if (!isNum(p)) throw new Error('시세 없음');
    return { p, prev, pc: isNum(prev) && prev ? (p / prev - 1) * 100 : num(meta.regularMarketChangePercent), src: 'Yahoo' };
  }
  async function cnbcQuote(sym) {
    const u = 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
      encodeURIComponent(sym) + '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';
    const j = await jget(viaProxy(u, 15), 12000);
    const q = j && j.FormattedQuoteResult && j.FormattedQuoteResult.FormattedQuote;
    const d = Array.isArray(q) ? q[0] : null;
    if (!d) throw new Error('CNBC 응답 없음');
    const p = num(d.last);
    const prev = num(d.previous_day_closing);
    return { p, prev, pc: isNum(prev) && prev ? (p / prev - 1) * 100 : num(String(d.change_pct || '').replace('%', '')), src: 'CNBC' };
  }
  async function usdkrw() {
    const q = await cnbcQuote('KRW=');
    if (!isNum(q.p)) throw new Error('환율 없음');
    return q;
  }

  /* 🪙 김치프리미엄 = 업비트 원화가 ÷ 환율 ÷ 글로벌 달러가 - 1 */
  async function kimchi() {
    const ctxUsd = cval('usd', null);
    const [kr, us, fx] = await Promise.all([
      upbitTicker('KRW-BTC').catch(() => null),
      (ctxUsd && ctxUsd.btc && isNum(num(ctxUsd.btc.p)))
        ? Promise.resolve({ p: num(ctxUsd.btc.p), pc: num(ctxUsd.btc.pc), src: '앱' })
        : yahooQuote('BTC-USD'),
      usdkrw(),
    ]);
    if (!kr || !isNum(kr.p) || !isNum(us.p) || !isNum(fx.p)) throw new Error('김프 계산 불가');
    const premium = (kr.p / fx.p / us.p - 1) * 100;
    return { kr, us, fx, premium, at: Date.now() };
  }

  /* 🔥 랭킹 — 워커 /ranking/kr 1순위, 없으면 네이버 */
  function normRank(x) {
    if (!x || typeof x !== 'object') return null;
    const code = String(x.code || x.itemCode || x.symbol || x.ticker || '').trim();
    const name = String(x.name || x.stockName || x.nm || '').trim();
    if (!code && !name) return null;
    const p = num(x.price !== undefined ? x.price : (x.closePrice !== undefined ? x.closePrice : x.p));
    const pc = num(x.pct !== undefined ? x.pct : (x.fluctuationsRatio !== undefined ? x.fluctuationsRatio : x.changePct));
    const val = num(x.value !== undefined ? x.value : (x.accumulatedTradingValue !== undefined ? x.accumulatedTradingValue : x.tradeValue));
    const cRaw = num(x.change);
    let pct = pc;
    if (isNum(cRaw) && isNum(pc)) pct = cRaw < 0 ? -Math.abs(pc) : Math.abs(pc);
    return {
      code, name, p, pct,
      value: val,
      valueText: x.valueText || x.accumulatedTradingValueKrwHangeul || '',
      market: x.market || x.sosok || (x.stockExchangeType && x.stockExchangeType.code) || '',
    };
  }
  async function naverRankList(path) {
    const u = 'https://m.stock.naver.com/api/stocks/' + path + '?page=1&pageSize=40';
    const j = await jget(viaProxy(u, 20), 12000);
    return ((j && j.stocks) || []).map(normRank).filter(Boolean);
  }
  async function ranking(type) {
    const want = type === 'value' ? 'value' : 'up';
    try {
      const j = await jget(wurl('/ranking/kr?type=' + want), 12000);
      const arr = (j && (j.items || j.list || j.rows || j.data)) || (Array.isArray(j) ? j : null);
      if (Array.isArray(arr) && arr.length) {
        const items = arr.map(normRank).filter(Boolean);
        if (items.length) return { items: items.slice(0, 10), src: 'worker', type: want, approx: false };
      }
    } catch (_) {}
    if (want === 'up') {
      const [a, b] = await Promise.all([
        naverRankList('up/KOSPI').catch(() => []),
        naverRankList('up/KOSDAQ').catch(() => []),
      ]);
      const items = a.concat(b).sort((x, y) => (isNum(y.pct) ? y.pct : -999) - (isNum(x.pct) ? x.pct : -999)).slice(0, 10);
      if (!items.length) throw new Error('랭킹 없음');
      return { items, src: 'naver', type: 'up', approx: false };
    }
    /* 거래대금: 워커 순위가 준비되기 전엔 시총 상위 종목의 거래대금으로 근사한다 */
    const [a, b] = await Promise.all([
      naverRankList('marketValue/KOSPI').catch(() => []),
      naverRankList('marketValue/KOSDAQ').catch(() => []),
    ]);
    const items = a.concat(b).filter((x) => isNum(x.value)).sort((x, y) => y.value - x.value).slice(0, 10);
    if (!items.length) throw new Error('랭킹 없음');
    return { items, src: 'naver', type: 'value', approx: true };
  }
  /* v4.8.26 · 100위 모달 — 워커 /ranking/kr?limit=100 (전체/코스피/코스닥 × 급등률/거래대금) */
  async function rankingList(type, market) {
    const want = type === 'value' ? 'value' : 'up';
    const mk = (market === 'kospi' || market === 'kosdaq') ? market : 'all';
    const j = await jget(wurl('/ranking/kr?type=' + want + '&market=' + mk + '&limit=100'), 14000);
    const arr = (j && (j.items || j.list || j.rows || j.data)) || (Array.isArray(j) ? j : null);
    if (!Array.isArray(arr) || !arr.length) throw new Error('랭킹 없음');
    const items = arr.map(normRank).filter(Boolean).slice(0, 100);
    if (!items.length) throw new Error('랭킹 없음');
    return { items, src: 'worker', type: want, market: mk, approx: false };
  }

  /* 🗳️ 투표 */
  function normPoll(j) {
    const r = (j && (j.poll || j.result || j.data || j)) || {};
    const comments = (Array.isArray(r.comments) ? r.comments : []).map((c) => {
      /* 워커는 at("01:31" 문자열)과 ts(밀리초)를 같이 준다 — 숫자인 쪽을 쓴다 */
      const atNum = num(c.ts);
      const atAny = num(c.at);
      return {
        nick: String(c.nick || c.name || T('plNick')),
        choice: (c.choice === 'down' ? 'down' : 'up'),
        comment: String(c.comment || c.text || ''),
        at: isNum(atNum) && atNum > 1e11 ? atNum : (isNum(atAny) && atAny > 1e11 ? atAny : 0),
        atText: typeof c.at === 'string' && /^\d{1,2}:\d{2}$/.test(c.at) ? c.at : '',
      };
    });
    return {
      date: String(r.date || kstYmd()),
      up: Math.max(0, Math.round(num(r.up !== undefined ? r.up : (r.upCount || r.upVotes)) || 0)),
      down: Math.max(0, Math.round(num(r.down !== undefined ? r.down : (r.downCount || r.downVotes)) || 0)),
      comments,
      server: true,
    };
  }
  async function pollGet() {
    const j = await jget(wurl('/poll'), 10000);
    const p = normPoll(j);
    if (!isNum(p.up) && !isNum(p.down)) throw new Error('투표 응답 형식');
    return p;
  }
  async function pollPost(body) {
    const j = await jpost(wurl('/poll'), body, 12000);
    return normPoll(j);
  }
  /** POST 응답이 부분값이거나 다른 기기와 엇갈릴 수 있어, 같은 날짜면 큰 쪽·많은 코멘트로 합친다 */
  function mergePoll(a, b) {
    if (!a) return b || null;
    if (!b) return a;
    if (a.date && b.date && a.date !== b.date) return a;
    const seen = new Set();
    const cms = [];
    ((a.comments || []).concat(b.comments || [])).forEach((c) => {
      const k = c.nick + '|' + c.comment + '|' + (c.at || 0);
      if (seen.has(k)) return;
      seen.add(k); cms.push(c);
    });
    cms.sort((x, y) => (y.at || 0) - (x.at || 0));
    return {
      date: a.date || b.date,
      up: Math.max(a.up || 0, b.up || 0),
      down: Math.max(a.down || 0, b.down || 0),
      comments: cms.slice(0, 30),
      server: !!(a.server || b.server),
    };
  }
  const POLL_LS = 'pollLocal';
  function pollLocalGet() {
    const d = store(POLL_LS) || {};
    if (d.date !== kstYmd()) return { date: kstYmd(), up: 0, down: 0, comments: [], server: false };
    return { date: d.date, up: d.up || 0, down: d.down || 0, comments: d.comments || [], server: false };
  }
  function pollLocalVote(choice, comment, nick) {
    const d = pollLocalGet();
    d[choice] = (d[choice] || 0) + 1;
    if (comment) {
      d.comments.unshift({ nick, choice, comment, at: Date.now() });
      d.comments = d.comments.slice(0, 30);
    }
    store(POLL_LS, d);
    return d;
  }

  /* 📅 경제 캘린더 — ctx 우선, 없으면 data/calendar.json */
  let CAL_FAIL = 0;
  function kstIsoFromTs(ts) {
    return new Date(ts + 9 * 3600e3).toISOString().slice(0, 19) + '+09:00';
  }
  async function calendarList() {
    const given = cval('calendar', null);
    if (Array.isArray(given) && given.length) return given.map(calNorm).filter((e) => e.kst);
    if (CAL_FAIL && Date.now() - CAL_FAIL < 60e3) return [];
    try {
      return await cached('cal', 6 * 3600e3, async () => {
        /* 1순위: 정적 data/calendar.json (앱과 같은 파일) */
        try {
          let url;
          try { url = new URL('data/calendar.json', location.href).href; } catch (_) { url = 'data/calendar.json'; }
          const r = await fetch(url, { cache: 'no-cache' });
          if (r.ok) {
            const j = await r.json();
            const arr = ((j && j.events) || []).map(calNorm).filter((e) => e.kst);
            if (arr.length) return arr;
          }
        } catch (_) {}
        /* 2순위: 워커가 방금 긁은 인베스팅 캘린더 */
        const j = await jget(wurl('/investing/calendar'), 14000);
        const arr = ((j && j.events) || []).map(calNorm).filter((e) => e.kst);
        if (!arr.length) throw new Error('일정 없음');
        return arr;
      });
    } catch (_) {
      CAL_FAIL = Date.now();
      return [];
    }
  }
  function calNorm(e) {
    if (!e || typeof e !== 'object') return { kst: '', title: '', country: '', impact: '' };
    const title = typeof e.title === 'string' ? e.title
      : (e.title && (e.title[LANG] || e.title.ko || e.title.en)) || String(e.event || e.eventLong || '');
    const ts = num(e.ts);
    const kstRaw = e.kst
      || (isNum(ts) && ts > 1e11 ? kstIsoFromTs(ts) : '')
      || (e.date ? e.date + 'T' + (e.time && /^\d{2}:\d{2}$/.test(e.time) ? e.time : '00:00') + ':00+09:00' : '');
    const imp = num(e.imp);
    const impact = e.impact || (isNum(imp) ? (imp >= 3 ? 'High' : imp === 2 ? 'Medium' : 'Low') : '');
    return {
      kst: kstRaw, date: e.date || '', time: e.time || '', title,
      country: e.currency || e.country || e.tag || '', impact,
      allDay: !!e.allDay || !e.time,
    };
  }
  function highImpact(e) { return /high/i.test(String(e.impact || '')); }
  function todayEvents(list, now) {
    const ymd = kstYmd(now);
    return list.filter((e) => String(e.kst).slice(0, 10) === ymd).sort((a, b) => String(a.kst).localeCompare(String(b.kst)));
  }
  function upcomingEvents(list, now, limit) {
    const t = now === undefined ? Date.now() : now;
    return list
      .map((e) => ({ e, t: Date.parse(e.kst) }))
      .filter((x) => Number.isFinite(x.t) && x.t >= t - 60000)
      .sort((a, b) => a.t - b.t)
      .slice(0, limit || 5)
      .map((x) => x.e);
  }

  /* 📊 수급 · 선물 */
  async function trendMarket(market) {
    const m = String(market || 'KOSPI').toUpperCase();
    return cached('trend_' + m, 60e3, async () => {
      const j = await jget(wurl('/kis/trend/market?market=' + m + '&days=8'), 16000);
      if (!j || j.ok === false) throw new Error('수급 응답 없음');
      return j;
    });
  }
  async function futuresQuote() {
    const q = cval('quotes', null);
    if (q && q.kospi200f && isNum(num(q.kospi200f.pc))) {
      return [
        { id: 'kospi200', ok: true, price: num(q.kospi200f.p), changePct: num(q.kospi200f.pc), src: '앱' },
        ...(q.kosdaq150f && isNum(num(q.kosdaq150f.pc)) ? [{ id: 'kosdaq150', ok: true, price: num(q.kosdaq150f.p), changePct: num(q.kosdaq150f.pc), src: '앱' }] : []),
      ];
    }
    return cached('fut', 20e3, async () => {
      const j = await jget(wurl('/kis/futures?ids=kospi200,kosdaq150'), 12000);
      const items = (j && j.items) || [];
      return items.filter((x) => x && x.ok !== false);
    });
  }

  /* 차트용 종가 시계열 */
  async function naverSeries(kind, code, days) {
    return cached('ser_' + kind + '_' + code, 10 * 60e3, async () => {
      const end = kstYmdCompact();
      const start = kstYmdCompact(Date.now() - (days || 180) * 86400e3);
      const u = 'https://api.stock.naver.com/chart/domestic/' + kind + '/' + encodeURIComponent(code) +
        '/day?startDateTime=' + start + '&endDateTime=' + end;
      const arr = await jget(viaProxy(u, 60), 14000);
      return (Array.isArray(arr) ? arr : []).map((d) => ({ t: d.localDate, c: num(d.closePrice) })).filter((x) => isNum(x.c));
    });
  }
  async function yahooSeries(sym, days) {
    return cached('yser_' + sym, 10 * 60e3, async () => {
      const { closes, meta } = await yahooChart(sym, '6mo', '1d');
      const arr = closes.slice();
      if (isNum(num(meta.regularMarketPrice))) arr.push(num(meta.regularMarketPrice));
      return arr.map((c) => ({ c }));
    });
  }

  /* 📰 거시 속보 후보 — ctx.news 1순위, 없으면 네이버 종목 뉴스 */
  async function newsList(ctx) {
    const given = cval('news', null);
    if (Array.isArray(given) && given.length) return given.map(normNews).filter((n) => n.title);
    const codes = ['005930', '000660', '005380', '105560', '035420'];
    const got = await Promise.all(codes.map((c) => cached('news_' + c, 5 * 60e3, async () => {
      const u = 'https://m.stock.naver.com/api/news/stock/' + c + '?pageSize=20';
      const j = await jget(viaProxy(u, 60), 12000);
      const arr = (Array.isArray(j) && j[0] && j[0].items) || [];
      return arr.map((a) => normNews({
        title: decodeEntities(a.title),
        link: a.id ? 'https://n.news.naver.com/mnews/article/' + a.officeId + '/' + a.articleId : '',
        at: a.datetime && a.datetime.length >= 12
          ? Date.parse(a.datetime.slice(0, 4) + '-' + a.datetime.slice(4, 6) + '-' + a.datetime.slice(6, 8) + 'T' +
            a.datetime.slice(8, 10) + ':' + a.datetime.slice(10, 12) + ':00+09:00')
          : 0,
        source: a.officeName || '네이버',
        body: a.body || '',
      })).filter((n) => n.title);
    })));
    const flat = got.flat();
    const seen = new Set();
    return flat.filter((n) => { const k = n.title.replace(/\s+/g, ''); if (seen.has(k)) return false; seen.add(k); return true; });
  }
  function normNews(n) {
    if (!n || typeof n !== 'object') return { title: '', link: '', at: 0, source: '' };
    return {
      title: String(n.title || n.headline || '').trim(),
      link: String(n.link || n.url || ''),
      at: num(n.at !== undefined ? n.at : (n.time || n.pubDate)) || 0,
      source: String(n.source || n.office || ''),
      body: String(n.body || n.summary || ''),
    };
  }
  function decodeEntities(s) {
    return String(s || '').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&apos;/g, "'")
      .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
  }
  const MACRO_RE = /(FOMC|연준|파월|기준금리|금통위|한국은행|금리\s*(인상|인하|동결)|CPI|소비자물가|PCE|비농업|고용보고서|실업률|GDP|연방공개시장|국채\s*금리|Fed\b|rate\s*(hike|cut)|inflation|payroll)/i;

  /* ── 지표 ─────────────────────────────────────────────── */
  function sma(arr, n) {
    const a = arr.filter(isNum);
    if (a.length < n || n <= 0) return NaN;
    let s = 0;
    for (let i = a.length - n; i < a.length; i++) s += a[i];
    return s / n;
  }
  /** Wilder RSI(14) */
  function rsi(closes, n) {
    const a = (closes || []).filter(isNum);
    const per = n || 14;
    if (a.length < per + 1) return NaN;
    let gain = 0, loss = 0;
    for (let i = 1; i <= per; i++) {
      const d = a[i] - a[i - 1];
      if (d >= 0) gain += d; else loss -= d;
    }
    let ag = gain / per, al = loss / per;
    for (let i = per + 1; i < a.length; i++) {
      const d = a[i] - a[i - 1];
      ag = (ag * (per - 1) + Math.max(0, d)) / per;
      al = (al * (per - 1) + Math.max(0, -d)) / per;
    }
    if (al === 0) return ag === 0 ? 50 : 100;
    const rs = ag / al;
    return 100 - 100 / (1 + rs);
  }
  function statsOf(closes) {
    const a = (closes || []).filter(isNum);
    const last = a[a.length - 1];
    const m20 = sma(a, 20), m60 = sma(a, 60);
    return {
      n: a.length,
      last,
      m20, m60,
      d20: isNum(m20) && m20 ? (last / m20 - 1) * 100 : NaN,
      d60: isNum(m60) && m60 ? (last / m60 - 1) * 100 : NaN,
      rsi: rsi(a, 14),
      trend: isNum(m20) && isNum(m60)
        ? (last > m20 && m20 > m60 ? 'up' : last < m20 && m20 < m60 ? 'down' : 'mix')
        : 'mix',
    };
  }
  /* ══════════════════════════════════════════════════════════════════
     1. 💬 홈 AI 증시 비서
     ══════════════════════════════════════════════════════════════════ */
  const TARGETS = [
    { key: 'samsung', id: 'samsung', re: /(삼성전자|삼전|samsung)/i, kind: 'item', code: '005930', names: ['삼성전자', 'Samsung Electronics', '三星电子', 'サムスン電子'] },
    { key: 'hynix', id: 'hynix', re: /(하이닉스|하닉|hynix)/i, kind: 'item', code: '000660', names: ['SK하이닉스', 'SK hynix', 'SK海力士', 'SKハイニックス'] },
    { key: 'kospi', id: 'kospi', re: /(코스피|kospi)/i, kind: 'index', code: 'KOSPI', names: ['코스피', 'KOSPI', '韩国综合股价指数', 'コスピ'] },
    { key: 'kosdaq', id: 'kosdaq', re: /(코스닥|kosdaq)/i, kind: 'index', code: 'KOSDAQ', names: ['코스닥', 'KOSDAQ', '科斯达克', 'コスダック'] },
    { key: 'btc', id: 'btc', re: /(비트코인|비트|btc|bitcoin)/i, kind: 'coin', code: 'BTC', names: ['비트코인', 'Bitcoin', '比特币', 'ビットコイン'] },
    { key: 'eth', id: 'eth', re: /(이더리움|이더|ethereum|\beth\b)/i, kind: 'coin', code: 'ETH', names: ['이더리움', 'Ethereum', '以太坊', 'イーサリアム'] },
    { key: 'fx', id: 'usdkrw', re: /(환율|원달러|원\/달러|달러원|usdkrw)/i, kind: 'fx', code: 'KRW=', names: ['원/달러', 'USD/KRW', '美元/韩元', 'ドル/ウォン'] },
    { key: 'nasdaq', id: 'ixic', re: /(나스닥|nasdaq|ixic)/i, kind: 'us', code: '^IXIC', names: ['나스닥', 'NASDAQ', '纳斯达克', 'ナスダック'] },
    { key: 'spx', id: 'spx', re: /(s&p|에스앤피|스탠다드|spx|\bsp500\b)/i, kind: 'us', code: '^GSPC', names: ['S&P 500', 'S&P 500', '标普500', 'S&P500'] },
    { key: 'nvda', id: 'nvda', re: /(엔비디아|nvidia|nvda)/i, kind: 'us', code: 'NVDA', names: ['엔비디아', 'NVIDIA', '英伟达', 'エヌビディア'] },
    { key: 'tsla', id: 'tsla', re: /(테슬라|tesla|tsla)/i, kind: 'us', code: 'TSLA', names: ['테슬라', 'Tesla', '特斯拉', 'テスラ'] },
    { key: 'gold', id: 'gold', re: /(금값|금\s*시세|금선물|골드|gold)/i, kind: 'us', code: 'GC=F', names: ['금', 'Gold', '黄金', '金'] },
    { key: 'dji', id: 'dji', re: /(다우|dow\s*jones|\bdji\b)/i, kind: 'us', code: '^DJI', names: ['다우존스', 'Dow Jones', '道琼斯', 'ダウ'] },
    { key: 'aapl', id: 'aapl', re: /(애플|apple|aapl)/i, kind: 'us', code: 'AAPL', names: ['애플', 'Apple', '苹果', 'アップル'] },
    { key: 'ndx', id: 'ndx', re: /(나스닥\s*100|ndx)/i, kind: 'us', code: '^NDX', names: ['나스닥 100', 'Nasdaq 100', '纳斯达克100', 'ナスダック100'] },
  ];
  function targetName(t) { return t.names[LI()] || t.names[0]; }
  function matchTarget(q) {
    const s = String(q || '');
    const code = (s.match(/(\d{6})/) || [])[1];
    if (code) return { key: 'code', kind: 'item', code, names: [code, code, code, code] };
    for (const t of TARGETS) if (t.re.test(s)) return t;
    return null;
  }
  function priceText(kind, v) {
    if (!isNum(v)) return '–';
    if (kind === 'item' || kind === 'coin' || kind === 'fx') return money(v, kind === 'fx' ? 2 : 0);
    if (kind === 'index') return fmt(v, 2);
    return '$' + fmt(v, 2);
  }
  /** 앱이 이미 받아둔 시세(state.quotes)가 있으면 그걸 먼저 쓴다 — 중복 요청·값 불일치 방지 */
  function ctxQuote(t) {
    const q = cval('quotes', null);
    if (!q || !t.id) return null;
    const v = q[t.id];
    if (!v || !isNum(num(v.p))) return null;
    return { p: num(v.p), c: num(v.c), pc: num(v.pc), prev: num(v.prev), at: '', src: '앱' };
  }
  async function quoteOf(t) {
    const fromCtx = ctxQuote(t);
    if (fromCtx) return fromCtx;
    if (t.kind === 'item') { const q = await naverStockQuote(t.code); if (!q) throw new Error('시세 없음'); return q; }
    if (t.kind === 'index') { const q = await naverIndexQuote(t.code); if (!q) throw new Error('시세 없음'); return q; }
    if (t.kind === 'coin') return upbitTicker('KRW-' + t.code);
    if (t.kind === 'fx') return cnbcQuote('KRW=');
    return yahooQuote(t.code);
  }
  async function seriesOf(t) {
    if (t.kind === 'item') return naverSeries('item', t.code, 220);
    if (t.kind === 'index') return naverSeries('index', t.code, 220);
    if (t.kind === 'coin') return upbitCandles('KRW-' + t.code, 200);
    return yahooSeries(t.code, 180);
  }
  function judgeOf(s) {
    if (isNum(s.rsi) && s.rsi >= 70) return ['qOver', 'qOverSay'];
    if (isNum(s.rsi) && s.rsi <= 30) return ['qCold', 'qColdSay'];
    if (s.trend === 'up') return ['qUp', 'qUpSay'];
    if (s.trend === 'down') return ['qDown', 'qDownSay'];
    return ['qMix', 'qMixSay'];
  }
  function rsiWord(v) {
    if (!isNum(v)) return '';
    return v >= 70 ? T('qOver') : v <= 30 ? T('qCold') : T('qNeutral');
  }
  async function answerQuote(t) {
    const [q, ser] = await Promise.all([quoteOf(t), seriesOf(t).catch(() => [])]);
    const closes = (ser || []).map((x) => x.c);
    if (isNum(q.p)) closes.push(q.p);
    const s = statsOf(closes);
    const [jk, js] = judgeOf(s);
    const cls = dirOf(q.pc);
    const rows = [];
    if (isNum(s.rsi)) {
      rows.push(`<div class="w480-kv"><span>${esc(T('qRsi'))}</span><b>${fmt(s.rsi, 1)}</b>${meter(s.rsi, s.rsi >= 70 ? 'hot' : s.rsi <= 30 ? 'cold' : '')}<em>${esc(rsiWord(s.rsi))}</em></div>`);
    }
    if (isNum(s.d20)) {
      rows.push(`<div class="w480-kv"><span>${esc(T('qMa20'))}</span><b class="${dirOf(s.d20)}">${fmtPct(s.d20)}</b><em>${esc(s.d20 >= 0 ? T('qAbove') : T('qBelow'))}</em></div>`);
    }
    if (isNum(s.d60)) {
      rows.push(`<div class="w480-kv"><span>${esc(T('qMa60'))}</span><b class="${dirOf(s.d60)}">${fmtPct(s.d60)}</b><em>${esc(s.d60 >= 0 ? T('qAbove') : T('qBelow'))}</em></div>`);
    }
    const foot = `${esc(q.src || '네이버')}${q.at ? ' · ' + esc(String(q.at).replace('T', ' ').slice(0, 16)) : ''}`;
    return {
      html: `<div class="w480-a-top"><b>${esc(targetName(t))}</b><em>${esc(t.code)}</em>${isNum(s.rsi) ? `<span class="w480-a-tag">${esc(T(jk))}</span>` : ''}</div>
        <div class="w480-a-px"><b>${priceText(t.kind, q.p)}</b><span class="${cls}">${fmtPct(q.pc)}</span></div>
        <div class="w480-a-kvs">${rows.join('')}</div>
        <p class="w480-a-say">${esc(T(js))}</p>`,
      foot,
      code: t.kind === 'item' ? t.code : '',
    };
  }
  function flowSayKey(f, o) {
    let k = 'flowSayMix';
    if (isNum(f) && isNum(o)) k = f > 0 && o > 0 ? 'flowSayBuy' : (f < 0 && o > 0 ? 'flowSayMix' : (f > 0 && o < 0 ? 'flowSaySell' : 'flowSayOut'));
    return k;
  }
  /* v4.8.1 · 코스피 / 코스닥 / 코스피200 선물 수급 — 여러 시장을 물으면 한 답변에 나란히 */
  async function answerFlow(q) {
    const s = String(q || '');
    const markets = [];
    if (/(코스닥|kosdaq|科斯达克|コスダック)/i.test(s)) markets.push('KOSDAQ');
    if (/(선물|futures?|kospi\s*200|期货|先物)/i.test(s)) markets.push('FUT');
    if (!markets.length) markets.push('KOSPI');
    const got = await Promise.all(markets.map(async (m) => {
      try { return { m, j: await trendMarket(m) }; } catch (_) { return { m, j: null }; }
    }));
    const ok = got.filter((x) => x.j && x.j.ok !== false && ((x.j.rows || []).length || isNum(num(x.j.foreignValue))));
    if (!ok.length) throw new Error('수급 응답 없음');
    const blocks = ok.map(({ m, j }) => {
      const rows = (j.rows || []).slice(0, 5);
      const last = rows[0] || {};
      const f = num(j.foreignValue !== undefined ? j.foreignValue : last.f);
      const o = num(j.institutionalValue !== undefined ? j.institutionalValue : last.o);
      const p = num(j.personalValue !== undefined ? j.personalValue : last.p);
      const sum = (k) => rows.reduce((a, r) => a + (isNum(num(r[k])) ? num(r[k]) : 0), 0);
      const name = m === 'FUT' ? T('aiFut') : m;
      const d = String(last.d || j.bizdate || '').replace(/(\d{4})(\d{2})(\d{2})/, '$1-$2-$3');
      const html = `<div class="w480-a-top"><b>${esc(name)} ${esc(T('flowTitle'))}</b><em>${esc(d)}</em></div>
        <div class="w480-flow">
          <div><span>${esc(T('flowF'))}</span><b class="${dirOf(f)}">${fmtSigned(f, 0)}</b></div>
          <div><span>${esc(T('flowO'))}</span><b class="${dirOf(o)}">${fmtSigned(o, 0)}</b></div>
          <div><span>${esc(T('flowP'))}</span><b class="${dirOf(p)}">${fmtSigned(p, 0)}</b></div>
        </div>
        <div class="w480-a-kvs">
          <div class="w480-kv"><span>5${esc(T('flowD'))}</span><b class="${dirOf(sum('f'))}">${fmtSigned(sum('f'), 0)}</b><b class="${dirOf(sum('o'))}">${fmtSigned(sum('o'), 0)}</b><em>${esc(T('flowF'))} · ${esc(T('flowO'))}</em></div>
        </div>`;
      return { name, f, o, p, say: flowSayKey(f, o), html };
    });
    const first = blocks[0];
    const html = (blocks.length === 1 ? first.html : blocks.map((b, i) => `<div class="w480-fblk${i ? ' sep' : ''}">${b.html}</div>`).join(''))
      + `<p class="w480-a-say">${esc(T(first.say))}</p>`;
    return { html, foot: 'KIS · ' + blocks.map((b) => b.name).join(' · '), code: '' };
  }
  async function answerCalendar() {
    const list = await calendarList();
    const now = Date.now();
    const today = todayEvents(list, now).filter(highImpact);
    const use = today.length ? today.slice(0, 5) : upcomingEvents(list, now, 3);
    if (!use.length) {
      const soft = CAL_FAIL && Date.now() - CAL_FAIL < 180e3 ? `<p class="w480-note">${esc(T('failNet'))}</p>` : '';
      return { html: `<p class="w480-a-say">${esc(T('calNone'))}</p>${soft}`, foot: '', code: '' };
    }
    const rows = use.map((e) => {
      const t = e.allDay || !e.time ? T('calAllDay') : String(e.time).slice(0, 5);
      return `<div class="w480-ev"><b>${esc(t)}</b><span>${esc(e.country)}</span><i>${esc(e.title)}</i></div>`;
    }).join('');
    return {
      html: `<div class="w480-a-top"><b>${esc(T('calTitle'))}</b><em>${esc(kstYmd(now).slice(5))} (${esc(dayName(now))})</em></div>
        <div class="w480-evs">${rows}</div>`,
      foot: 'ForexFactory · KST',
      code: '',
    };
  }
  async function answerHangang() {
    const g = await hangang();
    return {
      html: `<div class="w480-a-top"><b>${esc(T('hgTitle'))}</b><em>${esc(g.station || '')}</em></div>
        <div class="w480-a-px"><b>${fmt(g.temp, 1)}°C</b><span class="flat">${esc(g.time || kstHM())}</span></div>
        <p class="w480-a-say">${esc(T('hgLine', { v: fmt(g.temp, 1) }))}</p>`,
      foot: (g.src === 'ivl' ? 'ivl.is' : '마켓라이브 워커') + ' · ' + (g.time || kstHM()),
      code: '',
    };
  }
  async function answerKimchi() {
    const k = await kimchi();
    const up = k.premium >= 0;
    return {
      html: `<div class="w480-a-top"><b>${esc(T('kcTitle'))}</b><em>${esc(T(up ? 'kcPrem' : 'kcRev'))}</em></div>
        <div class="w480-a-px"><b class="${dirOf(k.premium)}">${fmtPct(k.premium)}</b><span class="flat">${fmt(k.fx.p, 2)}원</span></div>
        <div class="w480-a-kvs">
          <div class="w480-kv"><span>${esc(T('kcUpbit'))}</span><b>${fmt(k.kr.p, 0)}원</b></div>
          <div class="w480-kv"><span>${esc(T('kcGlobal'))}</span><b>$${fmt(k.us.p, 0)}</b></div>
        </div>
        <p class="w480-a-say">${esc(T('kcNote'))}</p>`,
      foot: '업비트 · Yahoo · CNBC',
      code: '',
    };
  }
  /* ══ v4.8.1 · AI 비서 명령 확장 — 랭킹·미증시·환율·D램·뉴스·도움말 ══ */
  function ctxQ(id) {
    const q = cval('quotes', null);
    const v = q && q[id];
    if (!v || !isNum(num(v.p))) return null;
    return { p: num(v.p), c: num(v.c), pc: num(v.pc), src: '앱' };
  }
  async function answerRanking(type) {
    const d = await cached('rank_' + type, 25e3, () => ranking(type));
    const items = (d.items || []).slice(0, 5);
    if (!items.length) throw new Error('랭킹 없음');
    const valTxt = (r) => (LANG === 'ko'
      ? (r.valueText || (isNum(r.value) ? fmt(r.value, 0) + '원' : '–'))
      : (isNum(r.value) ? won(r.value) : (r.valueText || '–')));
    const rows = items.map((r, i) => {
      const pct = isNum(r.pct) ? r.pct : NaN;
      const limit = type === 'up' && isNum(pct) && pct >= 29;
      const mid = type === 'value'
        ? `<b>${esc(valTxt(r))}</b>`
        : `<b>${isNum(r.p) ? money(r.p, Math.abs(r.p) >= 1000 ? 0 : 2) : '–'}</b>`;
      return `<div class="w480-row"><i>${i + 1}</i><span>${esc(r.name)}<small>${esc(r.code)}${limit ? ' · ' + esc(T('aiLimitTag')) : ''}</small></span>${mid}<em class="${dirOf(pct)}">${esc(fmtPct(pct))}</em></div>`;
    }).join('');
    return {
      html: `<div class="w480-a-top"><b>${esc(T(type === 'value' ? 'aiRkValT' : 'aiRkUpT'))}</b><em>${esc(kstYmd().slice(5))}</em></div>
        <div class="w480-rows">${rows}</div>
        <p class="w480-a-say">${esc(T(type === 'value' ? 'aiRkValSay' : 'aiRkUpSay'))}</p>`,
      foot: (d.src === 'worker' ? '한투 · 네이버' : '네이버') + (d.approx ? ' · ' + T('rkApprox') : ''),
      code: '',
    };
  }
  const US_LIST = [
    ['dji', '.DJI', ['다우존스', 'Dow Jones', '道琼斯', 'ダウ']],
    ['spx', '.SPX', ['S&P 500', 'S&P 500', '标普500', 'S&P 500']],
    ['ixic', '.IXIC', ['나스닥', 'NASDAQ', '纳斯达克', 'ナスダック']],
    ['sox', '.SOX', ['필라델피아 반도체', 'PHLX Semi', '费城半导体', 'フィラデルフィア半導体']],
    ['vix', '.VIX', ['VIX 공포지수', 'VIX', 'VIX恐慌指数', 'VIX恐怖指数']],
  ];
  async function answerUS() {
    const rows = await Promise.all(US_LIST.map(async ([id, sym, names]) => {
      let q = ctxQ(id);
      if (!q) { try { q = await cnbcQuote(sym); } catch (_) { q = null; } }
      return { id, name: names[LI()] || names[0], q };
    }));
    const use = rows.filter((r) => r.q && isNum(r.q.p));
    if (!use.length) throw new Error('미증시 시세 없음');
    return {
      html: `<div class="w480-a-top"><b>${esc(T('aiUsT'))}</b><em>${esc(kstYmd().slice(2).replace(/-/g, '.'))}</em></div>
        <div class="w480-rows">${use.map((r) => `<div class="w480-row"><span>${esc(r.name)}</span><b>${fmt(r.q.p, 2)}</b><em class="${dirOf(r.q.pc)}">${esc(fmtPct(r.q.pc))}</em></div>`).join('')}</div>
        <p class="w480-a-say">${esc(T('aiUsSay'))}</p>`,
      foot: 'CNBC · ' + use.length + ' indices',
      code: '',
    };
  }
  const FX_LIST = [
    ['usdkrw', 'KRW=', ['원/달러', 'USD/KRW', '美元/韩元', 'ドル/ウォン'], 2, 1],
    ['jpy100', '', ['100엔/원', '100 JPY/KRW', '100日元/韩元', '100円/ウォン'], 2, 1],
    ['eurkrw', '', ['유로/원', 'EUR/KRW', '欧元/韩元', 'ユーロ/ウォン'], 2, 1],
    ['cnykrw', '', ['위안/원', 'CNY/KRW', '人民币/韩元', '人民元/ウォン'], 2, 1],
    ['dxy', '.DXY', ['달러인덱스', 'Dollar Index', '美元指数', 'ドル指数'], 3, 0],
    ['usdjpy', 'JPY=', ['달러/엔', 'USD/JPY', '美元/日元', 'ドル/円'], 2, 0],
    ['eurusd', 'EUR=', ['유로/달러', 'EUR/USD', '欧元/美元', 'ユーロ/ドル'], 4, 0],
    ['gbpkrw', '', ['파운드/원', 'GBP/KRW', '英镑/韩元', 'ポンド/ウォン'], 2, 1],
  ];
  async function answerFx(q) {
    const s = String(q || '');
    let pick = FX_LIST.slice(0, 5);
    if (/(엔|yen|jpy|円|日元)/i.test(s)) pick = pick.concat(FX_LIST.filter((x) => x[0] === 'usdjpy'));
    if (/(유로|euro|eur|欧元|ユーロ)/i.test(s)) pick = pick.concat(FX_LIST.filter((x) => x[0] === 'eurusd'));
    if (/(파운드|pound|gbp|英镑|ポンド)/i.test(s)) pick = pick.concat(FX_LIST.filter((x) => x[0] === 'gbpkrw'));
    if (/(전체|모두|all|全部|すべて)/i.test(s)) pick = FX_LIST.slice();
    pick = pick.filter((x, i, a) => a.findIndex((y) => y[0] === x[0]) === i);
    const rows = await Promise.all(pick.map(async ([id, sym, names, dp, money0]) => {
      let qq = ctxQ(id);
      if (!qq && sym) { try { qq = await cnbcQuote(sym); } catch (_) { qq = null; } }
      return { id, name: names[LI()] || names[0], q: qq, dp, money0 };
    }));
    const use = rows.filter((r) => r.q && isNum(r.q.p));
    if (!use.length) throw new Error('환율 없음');
    return {
      html: `<div class="w480-a-top"><b>${esc(T('aiFxT'))}</b><em>${esc(kstHM())}</em></div>
        <div class="w480-rows">${use.map((r) => `<div class="w480-row"><span>${esc(r.name)}</span><b>${r.money0 ? money(r.q.p, r.dp) : fmt(r.q.p, r.dp)}</b><em class="${dirOf(r.q.pc)}">${esc(fmtPct(r.q.pc))}</em></div>`).join('')}</div>
        <p class="w480-a-say">${esc(T('aiFxSay'))}</p>`,
      foot: '앱 시세 · CNBC',
      code: '',
    };
  }
  async function dramSpot() {
    return cached('dram_spot', 5 * 60e3, async () => {
      const j = await jget(wurl('/dram/spot'), 16000);
      if (!j || j.ok === false || !Array.isArray(j.sections)) throw new Error('dram 없음');
      return j;
    });
  }
  async function answerDram(q) {
    const s = String(q || '');
    const j = await dramSpot();
    const secs = (j.sections || []).filter((x) => x.rows && x.rows.length);
    const flash = /(낸드|nand|flash|闪存|フラッシュ)/i.test(s);
    let use = flash ? secs.filter((x) => x.sec === 'flash' || x.sec === 'wafer') : secs.filter((x) => x.sec === 'dram' || x.sec === 'module');
    if (!use.length) use = secs;
    use = use.slice(0, flash ? 2 : 1);
    const rows = [];
    use.forEach((sec) => sec.rows.slice(0, 6).forEach((r) => rows.push(r)));
    if (!rows.length) throw new Error('dram 없음');
    return {
      html: `<div class="w480-a-top"><b>${esc(flash ? T('aiDramFlash') : T('aiDramT'))}</b><em>${esc(use[0].date || '')}</em></div>
        <div class="w480-rows">${rows.map((r) => {
          const dp = r.avg >= 100 ? 1 : r.avg >= 10 ? 2 : 3;
          return `<div class="w480-row"><span>${esc(r.n)}</span><b>$${fmt(r.avg, dp)}</b><em class="${dirOf(r.chg)}">${r.chg ? (r.chg > 0 ? '▲' : '▼') + ' ' + fmt(Math.abs(r.chg), 2) + '%' : '–'}</em></div>`;
        }).join('')}</div>
        <p class="w480-a-say">${esc(T('aiDramSay'))}</p>`,
      foot: 'DRAMeXchange · ' + (use[0].date || ''),
      code: '',
    };
  }
  async function answerNews() {
    let list = [];
    try { list = await newsList(); } catch (_) {}
    const items = (list || []).slice().sort((a, b) => (b.at || 0) - (a.at || 0)).slice(0, 4);
    if (!items.length) return { html: `<p class="w480-a-say">${esc(T('aiNewsNone'))}</p>`, foot: '', code: '' };
    return {
      html: `<div class="w480-a-top"><b>${esc(T('aiNewsT'))}</b><em>${esc(kstHM())}</em></div>
        <div class="w480-rows w480-news">${items.map((n) => `<a class="w480-row" href="${esc(n.link || '#')}" target="_blank" rel="noopener noreferrer"><span>${esc(n.title)}</span><i>${esc(n.source || '')}${n.at ? ' · ' + esc(relTime(n.at)) : ''}</i></a>`).join('')}</div>
        <p class="w480-a-say">${esc(T('aiNewsSay'))}</p>`,
      foot: '네이버 · CNBC · 연합',
      code: '',
    };
  }
  async function answerHelp() {
    const lines = [
      ['aiHelp1', ['aiQ1', 'aiQ7', 'aiQ8', 'aiQ9', 'aiQ10']],
      ['aiHelp2', ['aiQ2', 'aiQ11']],
      ['aiHelp3', ['aiQ5', 'aiQ6']],
      ['aiHelp4', ['aiQ3', 'aiQ4', 'aiQ12']],
    ];
    return {
      html: `<div class="w480-a-top"><b>${esc(T('aiHelpT'))}</b><em>${esc(T('aiSub'))}</em></div>
        <div class="w480-hhelp">${lines.map(([k, cs]) => `<div class="w480-hrow"><b>${esc(T(k))}</b><span>${esc(cs.map((c) => T(c)).join(' · '))}</span></div>`).join('')}</div>
        <p class="w480-a-say">${esc(T('aiHelpSay'))}</p>`,
      foot: '한도 0 · 실시간 데이터',
      code: '',
    };
  }
  const COIN_LIST = [
    ['btc', ['비트코인', 'Bitcoin', '比特币', 'ビットコイン']],
    ['eth', ['이더리움', 'Ethereum', '以太坊', 'イーサリアム']],
    ['xrp', ['리플', 'XRP', '瑞波币', 'リップル']],
    ['sol', ['솔라나', 'Solana', '索拉纳', 'ソラナ']],
    ['doge', ['도지코인', 'Dogecoin', '狗狗币', 'ドージコイン']],
  ];
  async function answerCoins() {
    const rows = await Promise.all(COIN_LIST.map(async ([id, names]) => {
      let q = ctxQ(id);
      if (!q) { try { q = await upbitTicker('KRW-' + id.toUpperCase()); } catch (_) { q = null; } }
      return { id, name: names[LI()] || names[0], q };
    }));
    const use = rows.filter((r) => r.q && isNum(r.q.p));
    if (!use.length) throw new Error('코인 시세 없음');
    return {
      html: `<div class="w480-a-top"><b>${esc(T('aiCoinsT'))}</b><em>${esc(kstHM())}</em></div>
        <div class="w480-rows">${use.map((r) => `<div class="w480-row"><span>${esc(r.name)}</span><b>${money(r.q.p, r.q.p >= 1000 ? 0 : 2)}</b><em class="${dirOf(r.q.pc)}">${esc(fmtPct(r.q.pc))}</em></div>`).join('')}</div>
        <p class="w480-a-say">${esc(T('aiCoinsSay'))}</p>`,
      foot: '업비트 · KRW',
      code: '',
    };
  }
  /* ══════════════════════════════════════════════════════════════════
     v4.8.2 · 🔎 전종목·전코인 동적 탐색 + Workers AI 두뇌
     ─ 기존 15개 TARGETS 는 '빠른 길'로만 남긴다. 못 찾으면
       ① 지금 보고 있는 상세 종목 → ② 앱에 이미 로드된 전 종목(ctx.items)
       → ③ 네이버 자동완성(국내·해외 전 종목) → ④ 업비트 원화마켓 순으로 찾는다.
     ─ 찾은 종목/시장의 실시간 팩트만 모아 워커 POST /ai/chat 에 넘기고,
       AI 가 죽으면 같은 팩트로 카드라도 반드시 답한다(무응답 금지).
     ══════════════════════════════════════════════════════════════════ */
  /* 조사·어미·일반어 — 검색어에서 떼어낸다 */
  const ASK_STOP = new Set(('지금 현재 오늘 내일 어제 방금 요즘 최근 이거 그거 저거 여기 저기 이것 그것 저것 종목 코인 주식 시장 지수 증시 현황 상황 동향 흐름 추세 차트 가격 시세 주가 얼마 어때 어떄 어떰 어떻게 어떤 왜 무슨 뭔 뭐 분석 수급 뉴스 속보 목표가 목표 매수 매도 사도 팔아 살까 팔까 알려 알려줘 보여 보여줘 궁금 관련 전망 실적 호재 악재 의견 생각 정보 대해 대해서 비교 영향 반응 투자 매매 단타 장기 단기 오를 떨어질 올라 떨어 내려 상승 하락 등락 좋아 좋을까 괜찮 있나 있어 되나 될까 할까 줄래 줘 좀 이야 임 입니다 인가요 가요 나요 하고 그리고 vs 해 해줘 어디 얼마나 몇').split(/\s+/));
  const PARTICLE_RE = /(으로서|으로써|에서는|에게서|이라고|라고|에서|에게|한테|부터|까지|보다|처럼|이라|으로|이랑|랑|과|와|은|는|이|가|을|를|의|에|도|만|로)$/;
  function cleanAsk(q) {
    return String(q || '').toLowerCase()
      .replace(/[?!.,~"'“”‘’`()\[\]{}<>·…:;/]+/g, ' ')
      .replace(/\s+/g, ' ').trim();
  }
  function stripParticle(w) {
    const s = String(w || '');
    const t = s.replace(PARTICLE_RE, '');
    return t.length >= 2 ? t : s;
  }
  function askCandidates(q) {
    const s = cleanAsk(q);
    const out = [];
    const add = (w) => {
      const v = String(w || '').trim();
      if (v.length < 2 || ASK_STOP.has(v)) return;
      if (!out.some((x) => x === v)) out.push(v);
    };
    for (const tok of s.split(' ')) { add(tok); add(stripParticle(tok)); }
    return out.sort((a, b) => b.length - a.length);   /* 긴 후보 먼저 */
  }

  /* ② 앱에 이미 로드된 전 종목 — 이름·티커·코드·별칭 */
  let ITEM_IDX = null;
  function itemIndex() {
    const items = cval('items', null);
    if (!Array.isArray(items) || !items.length) return null;
    if (ITEM_IDX && ITEM_IDX.src === items) return ITEM_IDX;
    const rows = [];
    for (const it of items) {
      const names = [];
      [it.ko, it.en, it.tk, it.key].forEach((v) => { if (v) names.push(String(v).toLowerCase()); });
      (Array.isArray(it.al) ? it.al : []).forEach((v) => { if (v) names.push(String(v).toLowerCase()); });
      for (const n of names) if (n.length >= 2) rows.push({ n, it });
    }
    rows.sort((a, b) => b.n.length - a.n.length);
    ITEM_IDX = { src: items, rows };
    return ITEM_IDX;
  }
  function matchCtxItem(q) {
    const idx = itemIndex();
    if (!idx) return null;
    const s = cleanAsk(q);
    for (const r of idx.rows) {
      if (s === r.n) return r.it;
      if (s.includes(r.n) && (r.n.length >= 3 || /[가-힣]/.test(r.n))) return r.it;
    }
    return null;
  }
  function ctxItemTarget(it) {
    const cat = String(it.cat || '');
    const tk = String(it.tk || '');
    const key = String(it.key || '');
    const base = {
      id: it.id, name: (LANG === 'ko' ? it.ko : it.en) || it.ko || it.en || tk || key,
      code: tk || key, market: it.badge || '', typeName: it.badge || '',
    };
    if (cat === 'idx' && /^(KOSPI|KOSDAQ|KPI200|KPI100|KPI50)$/i.test(key)) return Object.assign(base, { kind: 'index', code: key.toUpperCase() });
    if (cat === 'coin') return Object.assign(base, { kind: 'coin', code: (key.split('-').pop() || tk).toUpperCase(), market: '업비트' });
    if ((cat === 'stk' || cat === 'semi') && /^\d{6}$/.test(key)) return Object.assign(base, { kind: 'item', code: key, market: it.badge || 'KOSPI' });
    return Object.assign(base, { kind: 'ctx', code: key });
  }

  /* ③ 네이버 자동완성 — 국내·해외 전 종목·ETF·지수 */
  async function naverAc(q) {
    const u = 'https://ac.stock.naver.com/ac?q=' + encodeURIComponent(q) + '&target=stock,worldstock,etf,index';
    const j = await jget(viaProxy(u, 300), 9000);
    return ((j && j.items) || []).filter((x) => x && x.code && x.name);
  }
  function acToTarget(it, q) {
    const tc = String(it.typeCode || '').toUpperCase();
    const nation = String(it.nationName || '');
    const code = String(it.code || '');
    const name = String(it.name || '');
    const reuters = String(it.reutersCode || '');
    const same = (() => {
      const a = cleanAsk(q), b = cleanAsk(name);
      if (!a || !b) return 0;
      if (a === b) return 3;
      if (b.startsWith(a) || a.startsWith(b)) return 2;
      return 0;
    })();
    if (tc === 'INDEX') return { kind: 'index', code: /^[A-Z0-9]{3,10}$/.test(reuters) ? reuters : code, name, market: it.typeName || '', typeName: it.typeName || '', hit: same };
    if (nation === '대한민국' || /^(KOSPI|KOSDAQ|KONEX)$/.test(tc) || /^\d{6}$/.test(code)) {
      return { kind: 'item', code, name, market: it.typeName || tc, typeName: it.typeName || tc, hit: same };
    }
    return { kind: 'world', code: code || reuters.split('.')[0], reuters: reuters || code, name, market: it.typeName || nation, typeName: it.typeName || nation, hit: same };
  }

  /* ④ 업비트 원화마켓 — 코인 한글·영문 이름 */
  async function upbitMarkets() {
    return cached('upbit_markets', 6 * 3600e3, async () => {
      const j = await jget(viaProxy('https://api.upbit.com/v1/market/all', 600), 12000);
      return (Array.isArray(j) ? j : []).filter((x) => x && /^KRW-/.test(x.market));
    });
  }
  async function coinTarget(q) {
    try {
      const list = await upbitMarkets();
      const s = cleanAsk(q);
      const cands = askCandidates(q);
      let best = null;
      for (const m of list) {
        const tick = m.market.split('-')[1];
        const names = [String(m.korean_name || '').toLowerCase(), String(m.english_name || '').toLowerCase(), tick.toLowerCase()];
        for (const n of names) {
          if (!n || n.length < 2) continue;
          const hit = s.includes(n) ? (cands.some((c) => c === n) ? 3 : 2) : 0;
          if (hit && (!best || hit > best.hit || (hit === best.hit && n.length > best.n.length))) {
            best = { hit, n, tick, ko: m.korean_name || tick };
          }
        }
      }
      if (!best) return null;
      return { kind: 'coin', code: best.tick, name: best.ko, market: '업비트 원화', typeName: '업비트 원화' };
    } catch (_) { return null; }
  }

  /** 종목/코인/지수 찾기 — 못 찾으면 null (그때는 시장 전체 질문으로 본다) */
  async function resolveDynamicTarget(q) {
    const s = String(q || '');
    if (!s.trim()) return null;
    /* ① 지금 보고 있는 상세 종목 — "이거", "이 종목", "여기" */
    if (/(이거|이\s*종목|이거야|여기|지금\s*보는|이\s*차트|얘|이놈)/.test(s)) {
      const curId = typeof cval('current', null) === 'function' ? cval('current', null)() : '';
      if (curId) {
        const items = cval('items', null);
        const it = Array.isArray(items) ? items.find((x) => x && x.id === curId) : null;
        if (it) return ctxItemTarget(it);
      }
    }
    /* 빠른 길 — 15개 단축 별칭 */
    const quick = matchTarget(s);
    if (quick && quick.key !== 'code') return quick;
    /* ② 앱 목록 */
    const hit = matchCtxItem(s);
    if (hit) return ctxItemTarget(hit);
    /* 6자리 코드만 입력 */
    if (quick && quick.key === 'code') return Object.assign({}, quick, { name: quick.code, market: '국내' });
    /* ③ 네이버 자동완성 — 후보 검색어마다 */
    for (const c of askCandidates(s)) {
      try {
        const list = await naverAc(c);
        if (!list.length) continue;
        const mapped = list.map((x) => acToTarget(x, c));
        mapped.sort((a, b) => b.hit - a.hit);
        const best = mapped[0];
        if (best && best.hit >= 2) return best;
        /* 이름이 겹치지 않아도 자동완성이 1건뿐이고 후보가 2자 이상이면 그 종목으로 본다 */
        if (best && list.length === 1) return best;
      } catch (_) {}
    }
    /* ④ 코인 */
    return await coinTarget(s);
  }

  /* ── 실시간 팩트 수집 ─────────────────────────────────── */
  function kvOf(arr, code) {
    const row = (Array.isArray(arr) ? arr : []).find((x) => x && x.code === code);
    return row ? String(row.value || '') : '';
  }
  async function naverIntegration(code) {
    return cached('intg_' + code, 5 * 60e3, async () => {
      const j = await jget(viaProxy('https://m.stock.naver.com/api/stock/' + encodeURIComponent(code) + '/integration', 120), 12000);
      return j && typeof j === 'object' ? j : null;
    });
  }
  function intFacts(j) {
    const out = { val: {}, flows: [], research: [] };
    const ti = j.totalInfos || [];
    const put = (k, code) => { const v = kvOf(ti, code); if (v && v !== 'N/A' && v !== '-') out.val[k] = v.replace(/배$/, '배'); };
    put('시가총액', 'marketValue'); put('PER', 'per'); put('PBR', 'pbr');
    put('EPS', 'eps'); put('BPS', 'bps'); put('배당수익률', 'dividendYieldRatio');
    put('52주 최고', 'highPriceOf52Weeks'); put('52주 최저', 'lowPriceOf52Weeks');
    put('외국인 보유율', 'foreignRate'); put('추정PER', 'cnsPer');
    out.flows = (j.dealTrendInfos || []).slice(0, 5).map((r) => ({
      date: String(r.bizdate || '').replace(/(\d{4})(\d{2})(\d{2})/, '$1-$2-$3'),
      foreign: num(r.foreignerPureBuyQuant), inst: num(r.organPureBuyQuant), personal: num(r.individualPureBuyQuant),
      close: num(r.closePrice), ratio: num(r.fluctuationsRatio !== undefined ? r.fluctuationsRatio : NaN),
    })).filter((r) => isNum(r.foreign) || isNum(r.inst));
    out.research = (j.researches || []).slice(0, 2).map((r) => ({ broker: r.bnm || '', title: r.tit || '', date: String(r.wdt || '').replace(/(\d{4})(\d{2})(\d{2})/, '$1-$2-$3') }));
    return out;
  }
  async function worldBasic(reuters) {
    if (!reuters) return null;
    return cached('wbasic_' + reuters, 5 * 60e3, async () => {
      try {
        const j = await jget(viaProxy('https://api.stock.naver.com/stock/' + encodeURIComponent(reuters) + '/basic', 300), 12000);
        return j && typeof j === 'object' ? j : null;
      } catch (_) { return null; }
    });
  }
  function worldVal(j) {
    const v = {};
    const ti = j.stockItemTotalInfos || [];
    const g = (code) => kvOf(ti, code);
    if (g('per')) v['PER'] = g('per');
    if (g('pbr')) v['PBR'] = g('pbr');
    const cap = num(j.marketValueFullRaw);
    if (isNum(cap) && cap > 0) v['시가총액'] = cap >= 1e12 ? fmt(cap / 1e12, 2) + '조' : fmt(cap / 1e8, 0) + '억';
    const cur = (j.currencyType && j.currencyType.code) || '';
    if (cur) v['통화'] = cur;
    return v;
  }
  async function stockNews(code) {
    const key = 'snews_' + code;
    return cached(key, 5 * 60e3, async () => {
      try {
        const u = 'https://m.stock.naver.com/api/news/stock/' + encodeURIComponent(code) + '?pageSize=12';
        const j = await jget(viaProxy(u, 120), 11000);
        const arr = (Array.isArray(j) && j[0] && j[0].items) || [];
        return arr.map((a) => ({
          title: decodeEntities(a.titleFull || a.title || ''),
          link: a.mobileNewsUrl || (a.officeId && a.articleId ? 'https://n.news.naver.com/mnews/article/' + a.officeId + '/' + a.articleId : ''),
          source: a.officeName || '',
          at: a.datetime && a.datetime.length >= 12 ? Date.parse(a.datetime.slice(0, 4) + '-' + a.datetime.slice(4, 6) + '-' + a.datetime.slice(6, 8) + 'T' + a.datetime.slice(8, 10) + ':' + a.datetime.slice(10, 12) + ':00+09:00') : 0,
        })).filter((n) => n.title).slice(0, 5);
      } catch (_) { return []; }
    });
  }
  async function naverResearch(code) {
    return cached('res_' + code, 30 * 60e3, async () => {
      try {
        const j = await jget(viaProxy('https://m.stock.naver.com/api/research/stock/' + encodeURIComponent(code) + '?pageSize=3', 600), 11000);
        return (Array.isArray(j) ? j : []).slice(0, 2).map((r) => ({ broker: r.brokerName || '', title: r.title || '', date: r.writeDate || '' }));
      } catch (_) { return []; }
    });
  }

  function pricePlain(t, v) {
    if (!isNum(v)) return '';
    const dp = Math.abs(v) >= 1000 ? 0 : Math.abs(v) >= 10 ? 2 : v >= 1 ? 2 : 4;
    if (t.kind === 'item' || t.kind === 'coin') return fmt(v, dp) + '원';
    if (t.kind === 'index') return fmt(v, 2) + 'pt';
    if (t.kind === 'fx') return fmt(v, 2) + '원';
    if (t.kind === 'world') return '$' + fmt(v, 2);
    const u = String(t.typeName || t.market || '');
    return fmt(v, dp) + (u && u.length <= 6 ? ' ' + u : '');
  }
  async function gatherFactsForTarget(t) {
    const f = { t, name: t.name || t.code, code: t.code || '', market: t.typeName || t.market || '', quote: null, stats: null, val: {}, flows: [], research: [], news: [], ok: false };
    const jobs = [];
    jobs.push(quoteOf(t).then((q) => { if (q && isNum(q.p)) f.quote = q; }).catch(() => {}));
    jobs.push(seriesOf(t).then((ser) => {
      const closes = (ser || []).map((x) => x.c);
      if (f.quote && isNum(f.quote.p)) closes.push(f.quote.p);
      if (closes.length > 15) f.stats = statsOf(closes);
    }).catch(() => {}));
    if (t.kind === 'item' && /^\d{6}$/.test(t.code)) {
      jobs.push(naverIntegration(t.code).then((j) => { if (j) { const x = intFacts(j); f.val = x.val; f.flows = x.flows; f.research = x.research; } }).catch(() => {}));
      jobs.push(stockNews(t.code).then((n) => { f.news = n || []; }).catch(() => {}));
      if (!f.research || !f.research.length) jobs.push(naverResearch(t.code).then((r) => { if (r && r.length) f.research = r; }).catch(() => {}));
    }
    if (t.kind === 'world') {
      jobs.push(worldBasic(t.reuters || t.code).then((j) => { if (j) f.val = worldVal(j); }).catch(() => {}));
    }
    /* v4.8.2 · 국내 지수 — '왜 올라?'에 답하려면 그날 수급이 필요하다 */
    if (t.kind === 'index' && /^(KOSPI|KOSDAQ)$/i.test(t.code || '')) {
      jobs.push(trendMarket(t.code.toUpperCase()).then((j) => {
        const rows = (j && j.rows) || [];
        /* 장 시작 전에는 오늘 행이 0으로 비어 있다 — 값이 있는 가장 최근 거래일을 쓴다 */
        const last = rows.find((r) => num(r.f) !== 0 || num(r.o) !== 0 || num(r.p) !== 0) || rows[0] || {};
        const fv = num(j && j.foreignValue !== undefined && j.foreignValue !== 0 ? j.foreignValue : last.f);
        const ov = num(j && j.institutionalValue !== undefined && j.institutionalValue !== 0 ? j.institutionalValue : last.o);
        const pv = num(j && j.personalValue !== undefined && j.personalValue !== 0 ? j.personalValue : last.p);
        if ((isNum(fv) && fv !== 0) || (isNum(ov) && ov !== 0)) {
          f.indexFlow = { foreign: fv, inst: ov, personal: pv, date: String(last.d || (j && j.bizdate) || '') };
        }
      }).catch(() => {}));
    }
    await Promise.all(jobs);
    if (t.kind === 'item' && !f.research.length) { try { f.research = await naverResearch(t.code); } catch (_) {} }
    f.ok = !!(f.quote || Object.keys(f.val).length);
    f.ai = aiContextOf(f);
    return f;
  }
  /** AI 에 넘길 팩트 시트 — 있는 값만, 단위까지 붙여서 */
  function aiContextOf(f) {
    const t = f.t, q = f.quote || {};
    const out = {};
    const 종목 = { '이름': f.name, '코드': f.code };
    if (f.market) 종목['시장'] = f.market;
    out['종목'] = 종목;
    const px = {};
    if (isNum(q.p)) px['현재가'] = pricePlain(t, q.p);
    if (isNum(q.c) && q.c !== 0) px['전일대비'] = (q.c > 0 ? '+' : '-') + pricePlain(t, Math.abs(q.c));
    if (isNum(q.pc) && q.pc !== 0) px['등락률'] = fmtPct(q.pc);
    if (q.at) px['기준시각'] = String(q.at).replace('T', ' ').slice(0, 16);
    else px['기준'] = kstYmd() + ' ' + kstHM() + ' KST';
    if (q.src) px['출처'] = q.src;
    if (Object.keys(px).length) out['시세'] = px;
    if (f.stats) {
      const s = f.stats, st = {};
      if (isNum(s.rsi)) st['RSI(14)'] = fmt(s.rsi, 1) + (s.rsi >= 70 ? ' (과열)' : s.rsi <= 30 ? ' (침체)' : '');
      if (isNum(s.d20)) st['20일선 대비'] = fmtPct(s.d20);
      if (isNum(s.d60)) st['60일선 대비'] = fmtPct(s.d60);
      if (s.trend) st['추세'] = s.trend === 'up' ? '정배열 상승' : s.trend === 'down' ? '역배열 하락' : '혼조';
      if (Object.keys(st).length) out['기술적 지표'] = st;
    }
    if (f.val && Object.keys(f.val).length) out['밸류에이션'] = f.val;
    if (f.indexFlow) {
      const x = f.indexFlow;
      out['지수 수급(억원)'] = {
        '외국인': isNum(x.foreign) ? fmtSigned(x.foreign, 0) : '',
        '기관': isNum(x.inst) ? fmtSigned(x.inst, 0) : '',
        '개인': isNum(x.personal) ? fmtSigned(x.personal, 0) : '',
        '거래일': x.date,
      };
    }
    if (f.flows && f.flows.length) {
      out['수급(최근 거래일)'] = f.flows.slice(0, 3).map((r) => ({
        '날짜': r.date,
        '외국인': isNum(r.foreign) ? (r.foreign > 0 ? '+' : '') + fmt(r.foreign, 0) + '주' : '',
        '기관': isNum(r.inst) ? (r.inst > 0 ? '+' : '') + fmt(r.inst, 0) + '주' : '',
        '개인': isNum(r.personal) ? (r.personal > 0 ? '+' : '') + fmt(r.personal, 0) + '주' : '',
        '종가': isNum(r.close) ? fmt(r.close, 0) : '',
      }));
    }
    if (f.research && f.research.length) out['증권사 리포트'] = f.research.map((r) => ({ '증권사': r.broker, '제목': r.title, '날짜': r.date }));
    if (f.news && f.news.length) out['최근 뉴스'] = f.news.slice(0, 4).map((n) => ({ '제목': n.title, '언론사': n.source }));
    return out;
  }

  /* ── AI 호출 (워커 /ai/chat) ─────────────────────────── */
  async function aiChat(query, contextData) {
    const j = await jpost(wurl('/ai/chat'), { query: String(query || '').slice(0, 300), lang: LANG, contextData: contextData || {} }, 26000);
    if (!j || j.ok !== true || !String(j.text || '').trim()) {
      throw new Error((j && (j.error || (j.rate ? 'rate' : ''))) || 'AI 응답 없음');
    }
    return String(j.text).trim();
  }
  /** AI 문장 → 안전한 HTML (줄바꿈 유지, 굵게·이모지 그대로) */
  function aiTextHtml(text) {
    const t = String(text || '')
      .replace(/\r/g, '')
      .replace(/^#{1,6}\s*/gm, '')
      .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
      .replace(/^\s*[-•]\s*/gm, '· ')
      .trim();
    return `<p class="w480-a-ai">${esc(t)}</p>`;
  }
  /** 종목 팩트 카드 — AI 가 죽어도 이건 항상 나온다 */
  function factsCardHtml(f) {
    const t = f.t, q = f.quote || {};
    const rows = [];
    const kv = (k, v, cls) => { if (v) rows.push(`<div class="w480-kv"><span>${esc(k)}</span><b class="${cls || ''}">${esc(v)}</b><em></em></div>`); };
    if (f.stats && isNum(f.stats.rsi)) rows.push(`<div class="w480-kv"><span>RSI(14)</span><b>${fmt(f.stats.rsi, 1)}</b>${meter(f.stats.rsi, f.stats.rsi >= 70 ? 'hot' : f.stats.rsi <= 30 ? 'cold' : '')}<em>${esc(rsiWord(f.stats.rsi))}</em></div>`);
    if (f.stats && isNum(f.stats.d20)) kv('20일선', fmtPct(f.stats.d20), dirOf(f.stats.d20));
    if (f.stats && isNum(f.stats.d60)) kv('60일선', fmtPct(f.stats.d60), dirOf(f.stats.d60));
    const v = f.val || {};
    ['시가총액', 'PER', 'PBR', '52주 최고', '52주 최저', '배당수익률'].forEach((k) => kv(k, v[k]));
    if (f.indexFlow) {
      const x = f.indexFlow;
      const box = [['외국인', x.foreign], ['기관', x.inst], ['개인', x.personal]]
        .map(([k, n]) => `<div><span>${esc(k)}</span><b class="${dirOf(n)}">${isNum(n) ? (n > 0 ? '+' : '') + fmt(n, 0) : '–'}</b></div>`).join('');
      rows.push(`<div class="w480-flow">${box}</div>`);
    }
    const fl = (f.flows || [])[0];
    if (fl) {
      const box = [['외국인', fl.foreign], ['기관', fl.inst], ['개인', fl.personal]]
        .map(([k, n]) => `<div><span>${esc(k)}</span><b class="${dirOf(n)}">${isNum(n) ? (n > 0 ? '+' : '') + fmt(n, 0) : '–'}</b></div>`).join('');
      rows.push(`<div class="w480-flow">${box}</div>`);
    }
    const news = (f.news || []).slice(0, 3).map((n) => `<a class="w480-row" href="${esc(n.link || '#')}" target="_blank" rel="noopener noreferrer"><span>${esc(n.title)}</span><i>${esc(n.source || '')}</i></a>`).join('');
    const res = (f.research || []).slice(0, 1).map((r) => `<div class="w480-kv"><span>${esc(r.broker || '리포트')}</span><b style="font-weight:700">${esc(r.title || '')}</b><em></em></div>`).join('');
    const px = isNum(q.p) ? `<div class="w480-a-px"><b>${esc(pricePlain(t, q.p))}</b><span class="${dirOf(q.pc)}">${esc(fmtPct(q.pc))}</span></div>` : '<p class="w480-a-say">지금 시세를 못 받았어요.</p>';
    const tag = f.stats && isNum(f.stats.rsi) ? `<span class="w480-a-tag">${esc(T(judgeOf(f.stats)[0]))}</span>` : '';
    return `<div class="w480-a-top"><b>${esc(f.name)}</b><em>${esc(f.code)}${f.market ? ' · ' + esc(f.market) : ''}</em>${tag}</div>`
      + px
      + (rows.length ? `<div class="w480-a-kvs">${rows.join('')}${res}</div>` : '')
      + (news ? `<div class="w480-rows w480-news" style="margin-top:8px">${news}</div>` : '');
  }
  /** 종목 질문 → AI 자연어 + 팩트 카드 */
  async function answerTargetAi(t, q) {
    const f = await gatherFactsForTarget(t);
    let text = '';
    try { text = await aiChat(q, f.ai); } catch (e) { NET.lastErr = String((e && e.message) || e); }
    const card = factsCardHtml(f);
    const html = text ? aiTextHtml(text) : '';
    return {
      html: (html ? html : '') + (f.ok ? card : `<p class="w480-a-say">${esc(T('aiNo'))}</p>`),
      foot: [f.quote && f.quote.src, f.kind === 'world' ? '네이버 해외' : '', text ? 'AI' : T('aiNoAi')].filter(Boolean).join(' · '),
      code: t.kind === 'item' && /^\d{6}$/.test(t.code || '') ? t.code : '',
      detailName: f.name || '',
    };
  }

  /* ── 시장 전체 질문 — 의도별 실시간 팩트를 모아 AI 에 넘긴다 ── */
  function askIntent(s) {
    const q = String(s || '');
    if (/(도움말|뭐\s*물어|무엇을\s*물어|뭘\s*물어|help|帮助|ヘルプ|使い方)/i.test(q)) return 'help';
    if (/(한강|수온|물\s*온도|water\s*temp|hangang)/i.test(q)) return 'hangang';
    if (/(김프|김치\s*프리미엄|kimchi|premium)/i.test(q)) return 'kimchi';
    if (/(d램|dram|낸드|nand|현물가|메모리\s*가격)/i.test(q)) return 'dram';
    if (/(거래대금|turnover|成交额|売買代金)/i.test(q)) return 'value';
    if (/(급등|상한가|랭킹|top\s*\d|gainers?|涨幅|値上がり|상승률)/i.test(q)) return 'gainers';
    if (/(환율|달러|엔화|유로|위안|파운드|usdkrw|jpy|eur|汇率|為替|ドル)/i.test(q)) return 'fx';
    if (/(미증시|미국\s*증시|미장|us\s*market|나스닥|다우|s&p|sox|필라델피아|美股|米国株)/i.test(q)) return 'us';
    if (/(수급|외국인|기관|매매동향|flows?|선물|futures?|供需|需給|先物)/i.test(q)) return 'flow';
    if (/(일정|캘린더|경제지표|발표|calendar|events?|日程|日历)/i.test(q)) return 'calendar';
    if (/(뉴스|속보|headline|news|快讯|新闻|速報)/i.test(q)) return 'news';
    if (/(코인|비트|이더|리플|업비트|알트|coin|crypto|加密货币)/i.test(q)) return 'coins';
    if (/(시황|장세|증시|코스피|코스닥|지수|오늘\s*장|마감|개장|market|指数)/i.test(q)) return 'market';
    return 'general';
  }
  async function gatherMarketFacts(intent, q) {
    const out = { '기준': kstYmd() + ' ' + kstHM() + ' KST' };
    const idxRow = async (id, sym, name) => {
      let x = ctxQ(id);
      if (!x && sym) { try { x = await cnbcQuote(sym); } catch (_) { x = null; } }
      return x && isNum(x.p) ? { '지수': name, '값': fmt(x.p, 2), '등락률': fmtPct(x.pc) } : null;
    };
    if (intent === 'gainers' || intent === 'value') {
      try {
        let d = null;
        for (let a = 0; a < 2 && !d; a++) {
          if (a) await new Promise((r) => setTimeout(r, 600));
          try { d = await ranking(intent === 'value' ? 'value' : 'up'); } catch (e) { d = null; }
        }
        if (!d) d = await ranking(intent === 'value' ? 'up' : 'value');
        out[intent === 'value' ? '거래대금 상위' : '급등 상위'] = (d.items || []).slice(0, 5).map((r, i) => ({
          '순위': i + 1, '종목': r.name, '코드': r.code,
          '현재가': isNum(r.p) ? money(r.p, 0) : '', '등락률': fmtPct(r.pct),
          ...(intent === 'value' ? { '거래대금': r.valueText || (isNum(r.value) ? fmt(r.value / 1e8, 0) + '억원' : '') } : {}),
        }));
        out['출처'] = d.src === 'worker' ? '한국투자증권·네이버' : '네이버';
      } catch (_) {}
    }
    if (intent === 'market' || intent === 'flow') {
      const rows = await Promise.all([
        idxRow('kospi', '.KS11', '코스피'), idxRow('kosdaq', '.KQ11', '코스닥'),
      ]);
      const use = rows.filter(Boolean);
      if (use.length) out['국내 지수'] = use;
      try {
        const t = await trendMarket('KOSPI');
        const last = (t.rows || [])[0] || {};
        const f = num(t.foreignValue !== undefined ? t.foreignValue : last.f);
        const o = num(t.institutionalValue !== undefined ? t.institutionalValue : last.o);
        const p = num(t.personalValue !== undefined ? t.personalValue : last.p);
        if (isNum(f) || isNum(o)) out['코스피 수급(억원)'] = { '외국인': fmtSigned(f, 0), '기관': fmtSigned(o, 0), '개인': fmtSigned(p, 0), '거래일': String(last.d || t.bizdate || '') };
      } catch (_) {}
      if (intent === 'market') {
        try {
          const d = await ranking('up');
          const up = (d.items || []).filter((r) => isNum(r.pct) && r.pct > 0).length;
          out['상위 종목 흐름'] = (d.items || []).slice(0, 3).map((r) => r.name + ' ' + fmtPct(r.pct));
        } catch (_) {}
      }
    }
    if (intent === 'us') {
      const rows = await Promise.all(US_LIST.map(([id, sym, names]) => idxRow(id, sym, names[LI()] || names[0])));
      const use = rows.filter(Boolean);
      if (use.length) out['미국 지수'] = use;
    }
    if (intent === 'fx') {
      const rows = await Promise.all(FX_LIST.slice(0, 4).map(async ([id, sym, names, dp, money0]) => {
        let x = ctxQ(id);
        if (!x && sym) { try { x = await cnbcQuote(sym); } catch (_) { x = null; } }
        return x && isNum(x.p) ? { '환율': names[LI()] || names[0], '값': fmt(x.p, dp), '등락률': fmtPct(x.pc) } : null;
      }));
      const use = rows.filter(Boolean);
      if (use.length) out['환율'] = use;
    }
    if (intent === 'dram') {
      try {
        const j = await dramSpot();
        const secs = (j.sections || []).filter((x) => x.rows && x.rows.length).slice(0, 1);
        if (secs.length) {
          out['D램 현물가(달러)'] = secs[0].rows.slice(0, 6).map((r) => ({ '품목': r.n, '가격': '$' + fmt(r.avg, r.avg >= 10 ? 2 : 3), '등락률': isNum(r.chg) ? (r.chg > 0 ? '+' : '') + fmt(r.chg, 2) + '%' : '' }));
          out['기준일'] = secs[0].date || '';
        }
      } catch (_) {}
    }
    if (intent === 'calendar') {
      try {
        const list = await calendarList();
        const now = Date.now();
        const today = todayEvents(list, now).filter(highImpact);
        const use = (today.length ? today : upcomingEvents(list, now, 4)).slice(0, 5);
        if (use.length) out['오늘 일정'] = use.map((e) => ({ '시각': e.allDay || !e.time ? '종일' : String(e.time).slice(0, 5), '국가': e.country, '지표': e.title, '중요도': e.impact }));
      } catch (_) {}
    }
    if (intent === 'news') {
      try {
        const list = await newsList();
        const items = (list || []).slice().sort((a, b) => (b.at || 0) - (a.at || 0)).slice(0, 5);
        if (items.length) out['최근 속보'] = items.map((n) => ({ '제목': n.title, '출처': n.source }));
      } catch (_) {}
    }
    if (intent === 'coins') {
      const rows = await Promise.all(COIN_LIST.map(async ([id, names]) => {
        let x = ctxQ(id);
        if (!x) { try { x = await upbitTicker('KRW-' + id.toUpperCase()); } catch (_) { x = null; } }
        return x && isNum(x.p) ? { '코인': names[LI()] || names[0], '가격': money(x.p, x.p >= 1000 ? 0 : 2), '등락률': fmtPct(x.pc) } : null;
      }));
      const use = rows.filter(Boolean);
      if (use.length) out['주요 코인'] = use;
      try { const k = await kimchi(); out['김치프리미엄'] = fmtPct(k.premium); } catch (_) {}
    }
    if (intent === 'general') {
      /* 일반 투자 질문 — 시장 분위기만 살짝 붙인다 */
      const rows = await Promise.all([idxRow('kospi', '.KS11', '코스피'), idxRow('ixic', '.IXIC', '나스닥')]);
      const use = rows.filter(Boolean);
      if (use.length) out['오늘 시장'] = use;
    }
    return out;
  }
  /* AI 가 죽었을 때 쓰는 결정형 카드 (기존 함수 재사용) */
  const LOCAL_ANSWER = {
    gainers: () => answerRanking('up'),
    value: () => answerRanking('value'),
    us: () => answerUS(),
    fx: (q) => answerFx(q),
    dram: (q) => answerDram(q),
    flow: (q) => answerFlow(q),
    calendar: () => answerCalendar(),
    news: () => answerNews(),
    coins: () => answerCoins(),
  };
  async function answerMarketAi(intent, q) {
    const ctx = await gatherMarketFacts(intent, q).catch(() => ({}));
    let text = '';
    try { text = await aiChat(q, ctx); } catch (e) { NET.lastErr = String((e && e.message) || e); }
    if (text) {
      const local = LOCAL_ANSWER[intent] && intent !== 'general'
        ? LOCAL_ANSWER[intent](q).catch(() => null)
        : Promise.resolve(null);
      const card = await local;
      return {
        html: aiTextHtml(text) + (card && card.html ? `<div style="margin-top:9px;padding-top:8px;border-top:1px solid var(--w480-line)">${card.html}</div>` : ''),
        foot: ['AI · 실시간 데이터', card && card.foot].filter(Boolean).join(' · '),
        code: (card && card.code) || '',
      };
    }
    /* AI 실패 → 기존 결정형 카드로 반드시 답한다 */
    if (LOCAL_ANSWER[intent]) {
      try {
        const card = await LOCAL_ANSWER[intent](q);
        if (card && card.html) return card;
      } catch (_) {}
    }
    return null;
  }
  async function answerAsk(q) {
    const s = String(q || '').trim();
    if (!s) return null;
    const intent = askIntent(s);
    if (intent === 'help') return answerHelp();
    if (intent === 'hangang') return answerHangang();
    if (intent === 'kimchi') return answerKimchi();
    /* 목록·지표 질문은 종목 탐색보다 시장 데이터가 우선이다 */
    const listOnly = /(급등|상한가|거래대금|랭킹|top\s*\d|일정|캘린더|속보|도움말|전체|목록|리스트|환율|미증시|d램|dram)/i.test(s);
    let t = null;
    if (!listOnly) { try { t = await resolveDynamicTarget(s); } catch (_) { t = null; } }
    /* 종목을 찾았으면 그 종목의 실시간 팩트 + AI */
    if (t && (intent === 'general' || intent === 'market' || intent === 'coins' || intent === 'us' || (intent === 'flow' && t.kind === 'item'))) {
      return answerTargetAi(t, s);
    }
    /* 시장 전체 질문 — 실시간 데이터를 모아 AI */
    const a = await answerMarketAi(intent, s);
    if (a) return a;
    if (t) return answerTargetAi(t, s);
    const g = await answerMarketAi('general', s);
    if (g) return g;
    /* 정말 아무것도 안 되면 도움말 카드 (무응답 금지) */
    const h = await answerHelp();
    return { html: aiTextHtml(T('aiDown')) + h.html, foot: h.foot, code: '' };
  }
  function mountAiAssistant(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('div', 'w480 w480-card w480-ai');
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">💬</span>
        <div class="w480-hd-t"><b>${esc(T('aiTitle'))}</b><small>${esc(T('aiSub'))}</small></div>
        <span class="w480-live"><i></i>${esc(T('live'))}</span>
      </div>
      <div class="w480-log" role="log" aria-live="polite"></div>
      <div class="w480-chips"></div>
      <form class="w480-form">
        <input type="search" inputmode="search" autocomplete="off" aria-label="${esc(T('aiTitle'))}" placeholder="${esc(T('aiPh'))}">
        <button type="submit">${esc(T('aiSend'))}</button>
      </form>`;
    const log = root.querySelector('.w480-log');
    const chips = root.querySelector('.w480-chips');
    const form = root.querySelector('form');
    const input = form.querySelector('input');

    /* v4.8.1 · 추천 칩 12개 — 한 줄로 가로 스크롤(390px 에서도 높이를 차지하지 않는다) */
    ['aiQ1', 'aiQ2', 'aiQ3', 'aiQ4', 'aiQ5', 'aiQ6', 'aiQ7', 'aiQ8', 'aiQ9', 'aiQ10', 'aiQ11', 'aiQ12'].forEach((k) => {
      const b = h('button', 'w480-chip', T(k));
      b.type = 'button';
      b.addEventListener('click', () => { input.value = T(k); ask(T(k)); });
      chips.appendChild(b);
    });

    let seq = 0;
    function bubble(cls, html) {
      const b = document.createElement('div');
      b.className = 'w480-bub ' + cls;
      if (html) b.innerHTML = html;
      log.appendChild(b);
      log.scrollTop = log.scrollHeight;
      return b;
    }
    async function ask(q) {
      const text = String(q || '').trim();
      if (!text) return;
      const my = ++seq;
      bubble('me', `<span>${esc(text)}</span>`);
      /* v4.8.2 · 타이핑 인디케이터 — 2.5초가 넘으면 문구가 '실시간 데이터 모으는 중'으로 바뀐다 */
      const wait = bubble('ai on', `<span class="w480-dots"><i></i><i></i><i></i></span><em>${esc(T('aiThink'))}</em>`);
      const slow = setTimeout(() => {
        if (my !== seq) return;
        const em = wait.querySelector('em');
        if (em) em.textContent = T('aiScan');
      }, 2500);
      let ans = null;
      try { ans = await answerAsk(text); } catch (e) { NET.lastErr = String((e && e.message) || e); ans = null; }
      clearTimeout(slow);
      if (my !== seq) return;
      if (!ans) {
        wait.classList.remove('on');
        wait.innerHTML = `<p class="w480-a-say">${esc(T('aiNo'))}</p>`;
        return;
      }
      wait.classList.remove('on');
      const label = ans.detailName ? `${ans.detailName} ${T('openDetail')}` : T('openDetail');
      const btn = ans.code
        ? `<button type="button" class="w480-link" data-code="${esc(ans.code)}">📊 ${esc(label)} →</button>`
        : '';
      wait.innerHTML = ans.html + `<div class="w480-a-foot"><span>${esc(ans.foot || '')}</span>${btn}</div>`;
      const d = wait.querySelector('[data-code]');
      if (d) d.addEventListener('click', () => openDetail(d.getAttribute('data-code')));
      log.scrollTop = log.scrollHeight;
      input.value = '';
    }
    form.addEventListener('submit', (e) => { e.preventDefault(); ask(input.value); });
    /* 일부 웹뷰(PWA·인앱 브라우저)는 폼 기본 제출을 막는다 — 버튼·엔터를 직접 받아둔다 */
    form.querySelector('button').addEventListener('click', (e) => { e.preventDefault(); ask(input.value); });
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); ask(input.value); } });

    const host = box(container);
    host.appendChild(root);
    return {
      el: root,
      ask,
      refresh() { syncLang(); },
      destroy() { root.remove(); },
    };
  }

  function openDetail(code) {
    const f = cval('openDetail', null);
    if (typeof f === 'function' && code) { try { f(code); return; } catch (_) {} }
    try { window.dispatchEvent(new CustomEvent('ml:open-detail', { detail: { code } })); } catch (_) {}
  }

  /* ══════════════════════════════════════════════════════════════════
     2. 🌊 한강 수온 + 🪙 김치프리미엄
     ══════════════════════════════════════════════════════════════════ */
  function mountFunWidgets(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('div', 'w480 w480-funs');

    /* 한강 */
    const hg = document.createElement('section');
    hg.className = 'w480-card w480-hg';
    hg.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">🌊</span>
        <div class="w480-hd-t"><b>${esc(T('hgTitle'))}</b><small class="w480-hg-sub">${esc(T('asof'))} —</small></div>
        <button type="button" class="w480-mini" aria-label="${esc(T('refresh'))}">↻</button>
      </div>
      <div class="w480-hg-body">
        <b class="w480-hg-temp">–</b>
        <div class="w480-hg-meta"><span class="w480-hg-st">${esc(T('hgStation'))} —</span><em>${esc(T('loading'))}</em></div>
      </div>`;
    root.appendChild(hg);

    /* 김프 */
    const kc = document.createElement('section');
    kc.className = 'w480-card w480-kc';
    kc.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">🪙</span>
        <div class="w480-hd-t"><div class="w480-hd-b"><b>${esc(T('kcTitle'))}</b><button type="button" class="ml-help-btn" data-help="kimchi" aria-label="${esc(T('helpAria'))}">?</button></div><small>${esc(T('kcNote'))}</small></div>
        <span class="w480-badge w480-kc-badge">—</span>
      </div>
      <div class="w480-kc-body">
        <b class="w480-kc-val">–</b>
        <div class="w480-kc-rows">
          <div><span>${esc(T('kcUpbit'))}</span><b class="w480-kc-upbit">–</b></div>
          <div><span>${esc(T('kcGlobal'))}</span><b class="w480-kc-global">–</b></div>
          <div><span>${esc(T('kcFx'))}</span><b class="w480-kc-fx">–</b></div>
        </div>
      </div>`;

    const hgTemp = hg.querySelector('.w480-hg-temp');
    const hgSt = hg.querySelector('.w480-hg-st');
    const hgSub = hg.querySelector('.w480-hg-sub');
    const kcVal = kc.querySelector('.w480-kc-val');
    const kcBadge = kc.querySelector('.w480-kc-badge');
    const kcUpbit = kc.querySelector('.w480-kc-upbit');
    const kcGlobal = kc.querySelector('.w480-kc-global');
    const kcFx = kc.querySelector('.w480-kc-fx');

    let alive = true;
    async function loadHg(force) {
      if (force) mem.delete('hg');
      try {
        const g = await cached('hg', 120e3, hangang);
        if (!alive) return;
        hgTemp.textContent = fmt(g.temp, 1) + '°C';
        hgTemp.classList.add('on');
        hgSt.textContent = g.station || T('hgStation');
        hgSub.textContent = T('asof') + ' ' + (g.time || kstHM());
        const em = hg.querySelector('.w480-hg-meta em');
        if (em) { em.textContent = g.src === 'ivl' ? 'ivl.is' : T('live'); }
        hg.classList.remove('err');
      } catch (_) {
        if (!alive) return;
        hg.classList.add('err');
        hgSub.textContent = T('hgFail');
      }
    }
    async function loadKc(force) {
      if (force) mem.delete('kc');
      try {
        const k = await cached('kc', 60e3, kimchi);
        if (!alive) return;
        const up = k.premium >= 0;
        kcVal.textContent = fmtPct(k.premium);
        kcVal.className = 'w480-kc-val ' + dirOf(k.premium);
        kcBadge.textContent = T(Math.abs(k.premium) < 0.05 ? 'kcPar' : up ? 'kcPrem' : 'kcRev');
        kcBadge.className = 'w480-badge w480-kc-badge ' + (Math.abs(k.premium) < 0.05 ? '' : dirOf(k.premium));
        kcUpbit.textContent = money(k.kr.p, 0);
        kcGlobal.textContent = '$' + fmt(k.us.p, 0);
        kcFx.textContent = money(k.fx.p, 2);
        kc.classList.remove('err');
      } catch (_) {
        if (!alive) return;
        kc.classList.add('err');
        kcVal.textContent = '—';
        kcBadge.textContent = T('failNet');
        kcBadge.className = 'w480-badge w480-kc-badge';
      }
    }
    const all = (f) => { loadHg(f); loadKc(f); };
    root.appendChild(kc);
    hg.querySelector('.w480-mini').addEventListener('click', () => all(true));
    const kcRefresh = h('button', 'w480-mini', '↻');
    kc.querySelector('.w480-badge').before(kcRefresh);
    kcRefresh.setAttribute('aria-label', T('refresh'));
    kcRefresh.addEventListener('click', () => all(true));
    all(false);
    const timer = setInterval(() => all(false), 60e3);
    const offVis = onVisible(() => all(false));

    const host = box(container);
    host.appendChild(root);
    return {
      el: root,
      refresh() { all(true); },
      destroy() { alive = false; clearInterval(timer); offVis(); root.remove(); },
    };
  }

  /* ══════════════════════════════════════════════════════════════════
     3. 🔥 오늘의 급등·거래대금 TOP 10
     ══════════════════════════════════════════════════════════════════ */
  function mountHotRanking(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('section', 'w480 w480-card w480-rank');
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">🔥</span>
        <div class="w480-hd-t"><b>${esc(T('rkTitle'))}</b><small>${esc(T('rkNote'))}</small></div>
        <button type="button" class="w480-mini" aria-label="${esc(T('refresh'))}">↻</button>
      </div>
      <div class="w480-seg" role="tablist">
        <button type="button" role="tab" data-t="up" class="on">${esc(T('rkUp'))}</button>
        <button type="button" role="tab" data-t="value">${esc(T('rkValue'))}</button>
      </div>
      <div class="w480-rk-list"></div>
      <p class="w480-note w480-rk-note"></p>
      <button type="button" class="w480-rk-more" data-more="1">${esc(T('rkMore'))}</button>`;
    const list = root.querySelector('.w480-rk-list');
    const note = root.querySelector('.w480-rk-note');
    let type = 'up';
    let alive = true;

    function row(r, i) {
      const pct = isNum(r.pct) ? r.pct : NaN;
      const valTxt = LANG === 'ko'
        ? (r.valueText || (isNum(r.value) ? fmt(r.value, 0) : '–'))
        : (isNum(r.value) ? won(r.value) : (r.valueText || '–'));
      const right = type === 'value'
        ? `<b>${esc(valTxt)}</b><span class="flat">${esc(T('rkValueCol'))}</span>`
        : `<b>${isNum(r.p) ? money(r.p, Math.abs(r.p) >= 1000 ? 0 : 2) : '–'}</b><span class="${dirOf(pct)}">${fmtPct(pct)}</span>`;
      const mk = /^(1|KOSDAQ)$/i.test(String(r.market)) ? 'KOSDAQ'
        : (/^(0|KOSPI)$/i.test(String(r.market)) ? 'KOSPI' : '');
      return `<button type="button" class="w480-rk" data-code="${esc(r.code)}">
        <em class="w480-rk-no">${i + 1}</em>
        <span class="w480-rk-nm">${esc(r.name)}<i>${esc(r.code)}${mk ? ' · ' + mk : ''}</i></span>
        <span class="w480-rk-px">${right}</span>
      </button>`;
    }
    async function load(force) {
      if (force) mem.delete('rank_' + type);
      list.innerHTML = `<div class="w480-empty">${esc(T('loading'))}</div>`;
      note.textContent = ' ';
      try {
        const d = await cached('rank_' + type, 25e3, () => ranking(type));
        if (!alive) return;
        if (!d.items.length) throw new Error('empty');
        list.innerHTML = d.items.map(row).join('');
        note.textContent = d.approx ? T('rkApprox') : '';
        list.querySelectorAll('[data-code]').forEach((b) => {
          b.addEventListener('click', () => openDetail(b.getAttribute('data-code')));
        });
      } catch (_) {
        if (!alive) return;
        list.innerHTML = `<div class="w480-empty">${esc(T('rkEmpty'))}<button type="button" class="w480-link" data-retry="1">${esc(T('retry'))}</button></div>`;
        const r = list.querySelector('[data-retry]');
        if (r) r.addEventListener('click', () => load(true));
      }
    }
    root.querySelectorAll('.w480-seg [data-t]').forEach((b) => {
      b.addEventListener('click', () => {
        const t = b.getAttribute('data-t');
        if (t === type) return;
        type = t;
        root.querySelectorAll('.w480-seg [data-t]').forEach((x) => x.classList.toggle('on', x === b));
        load(false);
      });
    });
    root.querySelector('.w480-mini').addEventListener('click', () => load(true));
    root.querySelector('.w480-rk-more').addEventListener('click', () => openRank100(type));
    load(false);
    const timer = setInterval(() => load(false), 30e3);

    box(container).appendChild(root);
    return {
      el: root, type: () => type,
      refresh() { load(true); },
      destroy() { alive = false; clearInterval(timer); root.remove(); },
    };
  }
  /* ══════════════════════════════════════════════════════════════════
     v4.8.26 · 🔎 급등·거래대금 100위 모달 (전체/코스피/코스닥 × 급등률/거래대금 + 검색)
     ══════════════════════════════════════════════════════════════════ */
  function openRank100(initType) {
    const body = `
      <div class="w480-rk100">
        <div class="w480-rk100-top">
          <div class="w480-seg sm w480-rk100-t" role="tablist">
            <button type="button" data-rt="up" class="on">${esc(T('rk100Up'))}</button>
            <button type="button" data-rt="value">${esc(T('rkValue'))}</button>
          </div>
          <div class="w480-seg sm w480-rk100-m" role="tablist">
            <button type="button" data-rm="all" class="on">${esc(T('rk100All'))}</button>
            <button type="button" data-rm="kospi">${esc(T('rk100Kospi'))}</button>
            <button type="button" data-rm="kosdaq">${esc(T('rk100Kosdaq'))}</button>
          </div>
        </div>
        <div class="w480-rk100-search">
          <input type="search" autocomplete="off" enterkeyhint="search" placeholder="${esc(T('rk100Ph'))}" aria-label="${esc(T('rk100Ph'))}">
        </div>
        <div class="w480-rk100-cols"><span>${esc(T('rk100Meta'))}</span><span>${esc(T('rk100Vol'))}</span></div>
        <div class="w480-rk100-list"></div>
      </div>`;
    const m = modal(body, { title: T('rk100Title') });
    m.el.classList.add('w480-rk100-wrap');
    const root = m.el.querySelector('.w480-rk100');
    const listEl = root.querySelector('.w480-rk100-list');
    const input = root.querySelector('.w480-rk100-search input');
    /* v4.9.3b · 📷 캡처 버튼 — 모달 헤더 ✕ 왼쪽 (현재 보는 랭킹 상위 25종목을 1080px 카드로) */
    const rkHd = m.el.querySelector('.w480-modal-hd');
    if (rkHd) {
      const capBtn = document.createElement('button');
      capBtn.type = 'button'; capBtn.className = 'w480-capbtn w480-rk100-cap';
      capBtn.innerHTML = '📷 ' + esc(T('capBtn'));
      capBtn.setAttribute('aria-label', T('capAria'));
      capBtn.title = T('capAria');
      rkHd.insertBefore(capBtn, rkHd.querySelector('.w480-modal-x'));
      capBtn.addEventListener('click', () => {
        const q = rQuery.trim().toLowerCase();
        const all = (data && data.items) || [];
        const rows = [];
        all.forEach((r, i) => {
          if (q && !(String(r.name).toLowerCase().includes(q) || String(r.code).toLowerCase().includes(q))) return;
          rows.push({ rank: i + 1, name: r.name, code: r.code, market: r.market, p: r.p, pct: r.pct, value: r.value, valueText: r.valueText });
        });
        if (!rows.length) { toast(T('rkEmpty')); return; }
        const top = rows.slice(0, 25);
        const out = rk100CardCanvas({ rows: top, type: rType, market: rMarket });
        const typeLabel = rType === 'value' ? T('rkValue') : T('rk100Up');
        const mktLabel = rMarket === 'kospi' ? T('rk100Kospi') : rMarket === 'kosdaq' ? T('rk100Kosdaq') : T('rk100All');
        const lines = ['📊 ' + T('rk100Title') + ' · ' + typeLabel + ' TOP ' + top.length + ' (' + mktLabel + ')'];
        top.slice(0, 10).forEach((r, i) => {
          const valTxt = LANG === 'ko' ? (r.valueText || (isNum(r.value) ? fmt(r.value, 0) : '–')) : (isNum(r.value) ? won(r.value) : (r.valueText || '–'));
          lines.push((i + 1) + '. ' + r.name + ' ' + (isNum(r.p) ? money(r.p, Math.abs(r.p) >= 1000 ? 0 : 2) : '–') + ' ' + fmtPct(r.pct) + ' · ' + valTxt);
        });
        lines.push('— ' + T('brand') + ' · https://chartlive.github.io/');
        openWidgetCap(out.cv, out.name, lines.join('\n'));
      });
    }
    let rType = initType === 'value' ? 'value' : 'up';
    let rMarket = 'all';
    let rQuery = '';
    let data = null;
    let seq = 0;
    root.querySelectorAll('.w480-rk100-t [data-rt]').forEach((b) => {
      b.classList.toggle('on', b.getAttribute('data-rt') === rType);
      b.addEventListener('click', () => {
        const t = b.getAttribute('data-rt');
        if (t === rType) return;
        rType = t;
        root.querySelectorAll('.w480-rk100-t [data-rt]').forEach((x) => x.classList.toggle('on', x === b));
        load();
      });
    });

    function row100(r, rank) {
      const pct = isNum(r.pct) ? r.pct : NaN;
      const valTxt = LANG === 'ko'
        ? (r.valueText || (isNum(r.value) ? fmt(r.value, 0) : '–'))
        : (isNum(r.value) ? won(r.value) : (r.valueText || '–'));
      const mk = /^(1|KOSDAQ)$/i.test(String(r.market)) ? 'KOSDAQ'
        : (/^(0|KOSPI)$/i.test(String(r.market)) ? 'KOSPI' : '');
      return `<button type="button" class="w480-rk100-row" data-code="${esc(r.code)}">
        <em class="w480-rk100-no">${rank}</em>
        <span class="w480-rk100-nm">${esc(r.name)}<i>${esc(r.code)}${mk ? ' · ' + mk : ''}</i></span>
        <span class="w480-rk100-px"><b>${isNum(r.p) ? money(r.p, Math.abs(r.p) >= 1000 ? 0 : 2) : '–'}</b><span class="${dirOf(pct)}">${fmtPct(pct)}</span></span>
        <span class="w480-rk100-val">${esc(valTxt)}</span>
      </button>`;
    }
    function paint() {
      const q = rQuery.trim().toLowerCase();
      const all = (data && data.items) || [];
      const shown = [];
      all.forEach((r, i) => {
        if (q && !(String(r.name).toLowerCase().includes(q) || String(r.code).toLowerCase().includes(q))) return;
        shown.push(row100(r, i + 1));
      });
      if (!shown.length) {
        listEl.innerHTML = `<div class="w480-empty">${esc(q ? T('rk100No') : T('rkEmpty'))}</div>`;
        return;
      }
      listEl.innerHTML = shown.join('');
      listEl.querySelectorAll('[data-code]').forEach((b) => b.addEventListener('click', () => {
        const code = b.getAttribute('data-code');
        m.close();
        /* v4.8.26 · 모달을 닫고 바로 상세 차트 시트로 — 닫힘 애니메이션과 시트가 겹치지 않게 한 틱 뒤 */
        setTimeout(() => openDetail(code), 30);
      }));
    }
    async function load(force) {
      const my = ++seq;
      data = null;
      listEl.innerHTML = `<div class="w480-empty">${esc(T('loading'))}</div>`;
      try {
        const key = 'rank100_' + rType + '_' + rMarket;
        const d = force ? await rankingList(rType, rMarket) : await cached(key, 20e3, () => rankingList(rType, rMarket));
        if (my !== seq || !document.body.contains(m.el)) return;
        data = d;
        paint();
      } catch (_) {
        if (my !== seq || !document.body.contains(m.el)) return;
        listEl.innerHTML = `<div class="w480-empty">${esc(T('rkEmpty'))}<button type="button" class="w480-link" data-retry="1">${esc(T('retry'))}</button></div>`;
        const r = listEl.querySelector('[data-retry]');
        if (r) r.addEventListener('click', () => load(true));
      }
    }
    root.querySelectorAll('.w480-rk100-m [data-rm]').forEach((b) => {
      b.addEventListener('click', () => {
        const k = b.getAttribute('data-rm');
        if (k === rMarket) return;
        rMarket = k;
        root.querySelectorAll('.w480-rk100-m [data-rm]').forEach((x) => x.classList.toggle('on', x === b));
        load();
      });
    });
    input.addEventListener('input', debounce(() => { rQuery = input.value || ''; paint(); }, 90));
    load();
    return m;
  }
  /* ══════════════════════════════════════════════════════════════════
     4. 🗳️ 내일 증시 1초 투표 + 한줄 의견
     ══════════════════════════════════════════════════════════════════ */
  function mountMarketPoll(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('section', 'w480 w480-card w480-poll');
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">🗳️</span>
        <div class="w480-hd-t"><b>${esc(T('plTitle'))}</b><small class="w480-pl-join">—</small></div>
        <span class="w480-badge w480-pl-mine" hidden></span>
      </div>
      <p class="w480-pl-q">${esc(T('plQ'))}</p>
      <div class="w480-pl-btns">
        <button type="button" class="w480-pl-up" data-c="up"><b>📈</b><span>${esc(T('plUp'))}</span><em>—</em></button>
        <button type="button" class="w480-pl-down" data-c="down"><b>📉</b><span>${esc(T('plDown'))}</span><em>—</em></button>
      </div>
      <div class="w480-gauge" aria-hidden="true"><i class="up" style="width:50%"></i><i class="down" style="width:50%"></i></div>
      <p class="w480-note w480-pl-note" hidden>${esc(T('plLocal'))}</p>
      <form class="w480-pl-form">
        <input type="text" maxlength="80" autocomplete="off" aria-label="${esc(T('plComment'))}" placeholder="${esc(T('plComment'))}">
        <button type="submit">${esc(T('plSend'))}</button>
      </form>
      <ul class="w480-pl-list"></ul>`;
    const join = root.querySelector('.w480-pl-join');
    const mine = root.querySelector('.w480-pl-mine');
    const bUp = root.querySelector('[data-c="up"]');
    const bDown = root.querySelector('[data-c="down"]');
    const gauge = root.querySelector('.w480-gauge');
    const note = root.querySelector('.w480-pl-note');
    const form = root.querySelector('form');
    const input = form.querySelector('input');
    const ul = root.querySelector('.w480-pl-list');

    const CID_KEY = 'cid';
    const VOTE_KEY = 'vote';
    let clientId = store(CID_KEY);
    if (!clientId || typeof clientId !== 'string') { clientId = uid(); store(CID_KEY, clientId); }
    let nick = store('nick');
    if (!nick || typeof nick !== 'string') { nick = T('plNick') + Math.floor(1000 + Math.random() * 9000); store('nick', nick); }

    let data = null;      /* {up, down, comments, server} */
    let myVote = null;    /* 'up' | 'down' */
    let busy = false;
    let cBusy = false;
    let alive = true;
    const PEN_LS = 'pollPending';
    const v = store(VOTE_KEY);
    if (v && v.date === kstYmd() && (v.choice === 'up' || v.choice === 'down')) myVote = v.choice;

    /* 워커가 '이미 투표한 clientId 의 의견'을 거절할 때를 대비한 대기줄 — 받아들여지면 자동으로 지운다 */
    function pendList() {
      const a = store(PEN_LS);
      return Array.isArray(a) ? a.filter((x) => x && x.date === kstYmd()) : [];
    }
    function pendSave(a) { store(PEN_LS, a.filter((x) => x && x.date === kstYmd()).slice(-20)); }
    function pendEntries() {
      return pendList().map((p) => ({ nick, choice: p.choice, comment: p.comment, at: p.at, pending: true }));
    }
    async function flushPending() {
      const list = pendList();
      if (!list.length) return;
      const left = [];
      for (const p of list) {
        let ok = false;
        try {
          const r = await pollPost({ choice: p.choice, comment: p.comment, nick, clientId });
          ok = !!(r && r.server && r.comments.some((c) => c.comment === p.comment && !c.pending));
          if (ok && alive) data = mergePoll(r, data);
        } catch (_) { ok = false; }
        if (!ok) left.push(p);
        if (ok) break;      /* 하나가 받아들여지면 나머지도 같은 조건 — 다음 주기에 마저 시도 */
      }
      pendSave(left);
      if (alive) render();
    }

    function total() { return data ? data.up + data.down : 0; }
    /** 화면용 의견 목록 — 전송 대기(기기 저장)를 먼저, 서버 목록을 뒤에. 같은 문구는 한 번만. */
    function viewComments() {
      const out = [];
      const seen = new Set();
      pendEntries().forEach((c) => {
        const k = c.comment.trim();
        if (seen.has(k)) return;
        seen.add(k); out.push(c);
      });
      ((data && data.comments) || []).forEach((c) => {
        if (c.pending) return;
        const k = String(c.comment || '').trim();
        if (k && seen.has(k)) return;
        out.push(c);
      });
      return out;
    }
    function pctOf(c) { const t = total(); return t ? (c / t) * 100 : 0; }
    function render() {
      if (!data) return;
      const t = total();
      const pu = pctOf(data.up), pd = total() ? 100 - pu : 50;
      join.textContent = T('plJoin', { n: fmt(t, 0) });
      bUp.querySelector('em').textContent = fmt(pu, 1) + '%';
      bDown.querySelector('em').textContent = fmt(pd, 1) + '%';
      gauge.querySelector('.up').style.width = (t ? pu : 50).toFixed(1) + '%';
      gauge.querySelector('.down').style.width = (t ? pd : 50).toFixed(1) + '%';
      root.querySelector('.w480-pl-up').classList.toggle('sel', myVote === 'up');
      root.querySelector('.w480-pl-down').classList.toggle('sel', myVote === 'down');
      mine.hidden = !myVote;
      if (myVote) mine.textContent = T('plMine') + ' ' + T(myVote === 'up' ? 'plUp' : 'plDown');
      note.hidden = !!data.server;
      const list = viewComments();
      ul.innerHTML = list.length
        ? list.slice(0, 8).map((c) => {
            const when = c.pending ? T('plWaiting') : (c.atText || (c.at ? kstHM(c.at) : ''));
            return `<li${c.pending ? ' class="pend"' : ''}><span class="w480-pl-nick">${esc(c.nick)}</span><em class="w480-pl-c ${c.choice}">${c.choice === 'up' ? '📈' : '📉'}</em><p>${esc(c.comment)}</p><i>${esc(when)}</i></li>`;
          }).join('')
        : `<li class="w480-empty">${esc(T('plEmpty'))}</li>`;
      [bUp, bDown].forEach((b) => b.classList.toggle('disabled', !!myVote));
    }
    async function load() {
      try { const d = await pollGet(); if (alive) data = d; }
      catch (_) { if (alive) data = data || pollLocalGet(); }
      if (alive) render();
      flushPending().catch(() => {});
    }
    async function vote(choice) {
      if (busy) return;
      if (myVote) { toast(T('plVoted')); return; }
      busy = true;
      const before = data || pollLocalGet();
      data = Object.assign({}, before, { [choice]: before[choice] + 1 });
      render();
      let saved = null;
      try {
        const typed = String(input.value || '').trim().slice(0, 80);
        saved = await pollPost(typed ? { choice, clientId, nick, comment: typed } : { choice, clientId, nick });
        if (typed) input.value = '';
      } catch (_) { saved = null; }
      if (!alive) { busy = false; return; }
      if (saved && saved.server) {
        data = mergePoll(saved, before);
        /* 워커 집계를 한 번 더 확인 — KV 반영 지연·다중 기기 투표를 따라잡는다 */
        pollGet().then((fresh) => { if (alive && fresh) { data = mergePoll(fresh, data); render(); } }).catch(() => {});
      } else {
        data = pollLocalVote(choice, '', nick);
        data.server = false;
      }
      myVote = choice;
      store(VOTE_KEY, { date: kstYmd(), choice });
      busy = false;
      render();
      if (myVote) toast(T('plVoted'));
    }
    async function comment(text) {
      const body = String(text || '').trim().slice(0, 80);
      if (!body) return;
      if (!myVote) { toast(T('plNeed')); return; }
      if (cBusy) return;
      if (pendList().some((p) => p.comment === body)) return;
      cBusy = true;
      const before = data || pollLocalGet();
      const mine = { nick, choice: myVote, comment: body, at: Date.now(), pending: true };
      data = Object.assign({}, before, { comments: [mine].concat(before.comments || []).slice(0, 30) });
      render();
      input.value = '';
      let saved = null;
      try { saved = await pollPost({ choice: myVote, comment: body, nick, clientId }); } catch (_) { saved = null; }
      if (!alive) { cBusy = false; return; }
      const ok = !!(saved && saved.server && saved.comments.some((c) => c.comment === body && !c.pending));
      if (ok) {
        data = mergePoll(saved, data);
        data.comments = (data.comments || []).filter((c) => !(c.pending && c.comment === body));
        pollGet().then((fresh) => { if (alive && fresh) { data = mergePoll(fresh, data); render(); } }).catch(() => {});
      } else {
        /* 서버가 받지 않았어도 화면에서 지우지 않고 기기에 담아뒀다가 다시 시도한다 */
        const list = pendList();
        list.push({ date: kstYmd(), choice: myVote, comment: body, at: mine.at });
        pendSave(list);
        data = mergePoll(pollLocalVote(myVote, '', nick), data);
        toast(T('plPending'), { ms: 4200 });
      }
      cBusy = false;
      render();
    }
    bUp.addEventListener('click', () => vote('up'));
    bDown.addEventListener('click', () => vote('down'));
    form.addEventListener('submit', (e) => { e.preventDefault(); comment(input.value); });
    form.querySelector('button').addEventListener('click', (e) => { e.preventDefault(); comment(input.value); });
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); comment(input.value); } });
    load();
    const timer = setInterval(load, 60e3);

    box(container).appendChild(root);
    return {
      el: root,
      refresh() { load(); },
      destroy() { alive = false; clearInterval(timer); root.remove(); },
    };
  }

  /* ══════════════════════════════════════════════════════════════════
     공용 · 결과 이미지 카드 (ctx.captureElement 가 없을 때 쓰는 내장 렌더러)
     ══════════════════════════════════════════════════════════════════ */
  const FONT = '"Pretendard", "Pretendard Variable", -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Noto Sans KR", "Segoe UI", sans-serif';
  function drawCard(opts) {
    const W = 720, PAD = 44, ROW = 46;
    const rows = opts.rows || [];
    const H = 208 + rows.length * ROW + 84;
    const cv = document.createElement('canvas');
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = W * dpr; cv.height = H * dpr;
    const g = cv.getContext('2d');
    g.scale(dpr, dpr);
    const bg = g.createLinearGradient(0, 0, W, H);
    bg.addColorStop(0, '#0b1120'); bg.addColorStop(1, '#111a2b');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    g.fillStyle = 'rgba(79,124,255,.16)';
    g.beginPath(); g.arc(W - 40, -20, 170, 0, Math.PI * 2); g.fill();
    g.fillStyle = 'rgba(255,255,255,.05)';
    g.beginPath(); g.arc(24, H - 10, 120, 0, Math.PI * 2); g.fill();

    g.fillStyle = '#8fa0bf'; g.font = '700 20px ' + FONT;
    g.fillText(opts.brand || T('brand'), PAD, 62);
    g.fillStyle = '#eef2f9'; g.font = '800 40px ' + FONT;
    g.fillText(opts.title || '', PAD, 118);
    if (opts.sub) { g.fillStyle = '#98a3b6'; g.font = '600 20px ' + FONT; g.fillText(opts.sub, PAD, 154); }
    g.strokeStyle = 'rgba(255,255,255,.12)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(PAD, 178); g.lineTo(W - PAD, 178); g.stroke();

    let y = 212;
    rows.forEach((r) => {
      g.fillStyle = '#98a3b6'; g.font = '600 22px ' + FONT;
      g.fillText(String(r[0]), PAD, y);
      const val = String(r[1]);
      g.textAlign = 'right';
      g.fillStyle = r[2] === 'up' ? '#f6465d' : r[2] === 'down' ? '#2f7cf6' : r[2] === 'accent' ? '#4f7cff' : '#eef2f9';
      g.font = r[3] ? '800 30px ' + FONT : '700 24px ' + FONT;
      g.fillText(val, W - PAD, y);
      g.textAlign = 'left';
      y += ROW;
    });
    if (opts.foot) {
      g.fillStyle = '#66717f'; g.font = '600 18px ' + FONT;
      g.fillText(opts.foot, PAD, H - 34);
    }
    return cv;
  }
  function captureModal(cv) {
    /* v4.8.8 · dataURL 을 이미지 src·다운로드 링크에 함께 쓴다 — blob: 다운로드가 막히는
       인앱·PWA 에서도 이미지를 길게 눌러 저장할 수 있도록 안내를 붙인다. */
    const url = cv.toDataURL('image/png');
    const m = modal(`
      <div class="w480-cap">
        <img alt="${esc(T('clSaved'))}" src="${url}" draggable="false">
        <p class="w480-cap-hint">저장이 안 되면 위 이미지를 길게 눌러 사진첩에 저장해 주세요.</p>
        <div class="w480-cap-acts">
          <a class="w480-btn" download="marketlive-${Date.now()}.png" href="${url}">${esc(T('clDownload'))}</a>
          <button type="button" class="w480-btn ghost" data-close="1">${esc(T('close'))}</button>
        </div>
      </div>`, { title: T('clSaved') });
    return m;
  }
  /* ══════════════════════════════════════════════════════════════════
     v4.9.3b · 📷 캡처·공유 공용 도구 (랭킹100 · 기도예배당 · 청산맵)
     ─ 앱의 캡처/공유 모달(#capModal : 공유하기·저장·복사)이 있으면 그것을 쓰고,
       없으면 내장 captureModal 로 연다.
     ══════════════════════════════════════════════════════════════════ */
  function openWidgetCap(cv, name, text) {
    const open = (typeof window.openCapModal === 'function' ? window.openCapModal : null)
      || (typeof openCapModal === 'function' ? openCapModal : null);
    const fb = () => { try { captureModal(cv); } catch (_) {} };
    if (!open || !document.getElementById('capModal')) { fb(); return; }
    try {
      if (typeof cv.toBlob !== 'function') { fb(); return; }
      cv.toBlob((blob) => {
        if (!blob) { fb(); return; }
        try { open(blob, name, text, cv); } catch (_) { fb(); }
      }, 'image/png');
    } catch (_) { fb(); }
  }
  const CAP_UP = '#ff5d6c', CAP_DOWN = '#5b9dff';
  function capRound(g, x, y, w, h, r) { liqRoundRect(g, x, y, w, h, r); }
  function capBase(W, H) {
    const S = 2.5;
    const cv = document.createElement('canvas');
    cv.width = Math.round(W * S); cv.height = Math.round(H * S);
    const g = cv.getContext('2d');
    g.scale(S, S);
    g.textBaseline = 'alphabetic';
    const bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#0c0906'); bg.addColorStop(0.5, '#151006'); bg.addColorStop(1, '#0a0806');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    const gl = g.createRadialGradient(W - 24, 8, 8, W - 24, 8, 300);
    gl.addColorStop(0, 'rgba(245,196,81,0.20)'); gl.addColorStop(1, 'rgba(245,196,81,0)');
    g.fillStyle = gl; g.fillRect(0, 0, W, H);
    const gl2 = g.createRadialGradient(10, H - 10, 8, 10, H - 10, 260);
    gl2.addColorStop(0, 'rgba(245,196,81,0.10)'); gl2.addColorStop(1, 'rgba(245,196,81,0)');
    g.fillStyle = gl2; g.fillRect(0, 0, W, H);
    capRound(g, 9, 9, W - 18, H - 18, 22); g.strokeStyle = 'rgba(245,196,81,0.42)'; g.lineWidth = 1.2; g.stroke();
    capRound(g, 15, 15, W - 30, H - 30, 17); g.strokeStyle = 'rgba(245,196,81,0.13)'; g.lineWidth = 0.8; g.stroke();
    return { cv, g, S };
  }
  function capBrandRow(g, W, PAD, y, rightTxt) {
    g.beginPath(); g.arc(PAD + 5, y - 4.5, 4, 0, Math.PI * 2); g.fillStyle = '#f2c45c'; g.fill();
    g.textAlign = 'left'; g.fillStyle = '#f2c45c'; g.font = '850 12.5px ' + FONT;
    g.fillText(T('brand'), PAD + 14, y);
    g.fillStyle = '#b9a982'; g.font = '700 11px ' + FONT; g.textAlign = 'right';
    g.fillText(String(rightTxt || ''), W - PAD, y);
    g.textAlign = 'left';
  }
  function capGoldTitle(g, text, x, y, size, maxW) {
    const tf = sjFit(g, text, maxW, size, 900, 14);
    const tg = g.createLinearGradient(x, y - tf.size, x + 260, y + 4);
    tg.addColorStop(0, '#fff4d6'); tg.addColorStop(0.55, '#f5c451'); tg.addColorStop(1, '#d99a2b');
    g.fillStyle = tg; g.font = '900 ' + tf.size + 'px ' + FONT; g.textAlign = 'left';
    g.fillText(tf.text, x, y);
    return tf.size;
  }
  function capFooter(g, W, PAD, baseY) {
    g.strokeStyle = 'rgba(245,196,81,0.18)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(PAD, baseY - 20); g.lineTo(W - PAD, baseY - 20); g.stroke();
    g.textAlign = 'center';
    const bf = sjFit(g, T('brand') + ' · https://chartlive.github.io', W - PAD * 2, 13, 850, 9.5);
    g.fillStyle = '#f0c35a'; g.font = '850 ' + bf.size + 'px ' + FONT;
    g.fillText(bf.text, W / 2, baseY);
    g.fillStyle = '#8a7a57'; g.font = '600 8.8px ' + FONT;
    g.fillText(kstYmd() + ' ' + kstHM() + ' KST', W / 2, baseY + 14);
    g.textAlign = 'left';
  }

  /* 📊 랭킹 100위 캡처 카드 — 1080px 폭 · 다크&골드 · 상위 25종목 */
  function rk100CardCanvas(o) {
    const rows = (o.rows || []).slice(0, 25);
    const W = 432, PAD = 22, inner = W - PAD * 2, ROW = 40;
    const topH = 132, H = topH + rows.length * ROW + 62;
    const { cv, g } = capBase(W, H);
    const typeLabel = o.type === 'value' ? T('rkValue') : T('rk100Up');
    const mktLabel = o.market === 'kospi' ? T('rk100Kospi') : o.market === 'kosdaq' ? T('rk100Kosdaq') : T('rk100All');
    const at = o.at || Date.now();
    capBrandRow(g, W, PAD, 38, kstYmd(at) + ' ' + kstHM(at) + ' KST');
    capGoldTitle(g, '📊 ' + typeLabel + ' TOP ' + rows.length, PAD, 76, 24, inner - 20);
    g.fillStyle = '#b9a982'; g.font = '700 10.5px ' + FONT; g.textAlign = 'left';
    g.fillText(mktLabel + ' · ' + T('rk100Title') + ' · ' + T('asof') + ' ' + kstHM(at), PAD, 96);
    /* 컬럼 헤더 */
    g.strokeStyle = 'rgba(245,196,81,0.22)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(PAD, 110); g.lineTo(W - PAD, 110); g.stroke();
    g.fillStyle = '#8a7a57'; g.font = '800 8.8px ' + FONT; g.textAlign = 'left';
    g.fillText(T('rk100Title'), PAD + 26, 124);
    g.textAlign = 'right';
    g.fillText(T('qPrice') + ' · ' + typeLabel, 320, 124);
    g.fillText(T('rk100Vol'), W - PAD, 124);
    g.textAlign = 'left';
    const y0 = topH;
    rows.forEach((r, i) => {
      const yT = y0 + i * ROW;
      const pct = isNum(r.pct) ? r.pct : NaN;
      const dir = dirOf(pct);
      const valTxt = LANG === 'ko'
        ? (r.valueText || (isNum(r.value) ? fmt(r.value, 0) : '–'))
        : (isNum(r.value) ? won(r.value) : (r.valueText || '–'));
      const mk = /^(1|KOSDAQ)$/i.test(String(r.market)) ? 'KOSDAQ' : (/^(0|KOSPI)$/i.test(String(r.market)) ? 'KOSPI' : '');
      if (i % 2 === 0) { capRound(g, PAD - 7, yT + 1, inner + 14, ROW - 2, 8); g.fillStyle = 'rgba(245,196,81,0.035)'; g.fill(); }
      /* 순위 */
      if (i < 3) {
        g.beginPath(); g.arc(PAD + 9, yT + 20, 10, 0, Math.PI * 2);
        g.fillStyle = i === 0 ? 'rgba(245,196,81,0.95)' : i === 1 ? 'rgba(211,214,222,0.9)' : 'rgba(201,140,84,0.9)'; g.fill();
        g.fillStyle = '#1a1206'; g.font = '900 11px ' + FONT; g.textAlign = 'center';
        g.fillText(String(i + 1), PAD + 9, yT + 24);
      } else {
        g.fillStyle = '#8a7a57'; g.font = '800 11px ' + FONT; g.textAlign = 'center';
        g.fillText(String(i + 1), PAD + 9, yT + 24);
      }
      /* 종목명 · 코드 */
      g.textAlign = 'left'; g.fillStyle = '#f6eedc'; g.font = '750 13px ' + FONT;
      const nm = sjFit(g, String(r.name || ''), 142, 13, 750, 9);
      g.fillText(nm.text, PAD + 26, yT + 18);
      g.fillStyle = '#8a7a57'; g.font = '700 8.6px ' + FONT;
      g.fillText(String(r.code || '') + (mk ? ' · ' + mk : ''), PAD + 26, yT + 32);
      /* 현재가 · 등락률 (우측 2줄 — 화면 목록과 같은 배열) */
      g.textAlign = 'right'; g.fillStyle = '#e9dec2'; g.font = '750 11px ' + FONT;
      g.fillText(isNum(r.p) ? money(r.p, Math.abs(r.p) >= 1000 ? 0 : 2) : '–', 320, yT + 16);
      g.fillStyle = dir === 'up' ? CAP_UP : dir === 'down' ? CAP_DOWN : '#98a3b6'; g.font = '800 11px ' + FONT;
      g.fillText(fmtPct(pct), 320, yT + 31);
      /* 거래대금 */
      const vf = sjFit(g, valTxt, 86, o.type === 'value' ? 11.5 : 10, o.type === 'value' ? 800 : 700, 7.5);
      g.fillStyle = o.type === 'value' ? '#ffe7b0' : '#b9a982'; g.font = (o.type === 'value' ? '800 ' : '700 ') + vf.size + 'px ' + FONT;
      g.fillText(vf.text, W - PAD, yT + 24);
    });
    capFooter(g, W, PAD, H - 24);
    return { cv, name: 'market-live-rank100-' + (o.type === 'value' ? 'value' : 'up') + '-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png' };
  }

  /* 💥 청산 히트맵 캡처 카드 — 1080px 폭 · 다크&골드 (v4.9.8: 히트맵 + 기간 + 현재가 + 브랜딩) */
  function liqCardCanvas(d, sym, mapCv, info) {
    const W = 432, PAD = 20, inner = W - PAD * 2;
    const a = (d && d.assets && d.assets[sym]) || {};
    const m = (d && d.market) || {};
    const ts = (d && d.ts) || Date.now();
    const inf = info || {};
    const tfLabel = inf.tfLabel || T('liqTf24');
    const mapAspect = (mapCv && mapCv.width && mapCv.height) ? (mapCv.height / mapCv.width) : (320 / 344);
    const mapH = Math.round((inner - 12) * mapAspect);
    const wTop = 160, wH = 84;
    const mapHeadTop = wTop + wH + 16;
    const mapTop = mapHeadTop + 20;
    const panelH = mapH + 12;
    const legendY = mapTop + panelH + 14;
    const H = Math.round(legendY + 58);
    const { cv, g } = capBase(W, H);
    capBrandRow(g, W, PAD, 38, T('liqAsOf') + ' ' + kstHMS(ts));
    capGoldTitle(g, '💥 ' + T('liqTitle'), PAD, 76, 22, inner - 12);
    g.fillStyle = '#b9a982'; g.font = '800 10.5px ' + FONT; g.textAlign = 'left';
    g.fillText(sym + '/USDT · ' + tfLabel + ' · ' + T('liqSub'), PAD, 96);
    /* 현재가 · 등락률 · 출처 */
    g.fillStyle = '#fff4d6'; g.font = '900 30px ' + FONT; g.textAlign = 'left';
    const pxStr = pxTxt(a.price);
    g.fillText(pxStr, PAD, 130);
    const pxW = g.measureText(pxStr).width;
    const chg = isNum(a.chg24h) ? a.chg24h : NaN;
    g.fillStyle = !isNum(chg) ? '#98a3b6' : chg > 0 ? CAP_UP : chg < 0 ? CAP_DOWN : '#98a3b6';
    g.font = '800 13px ' + FONT;
    g.fillText(fmtPct(chg), PAD + pxW + 8, 129);
    const cw = g.measureText(fmtPct(chg)).width;
    if (a.priceSrc) {
      g.fillStyle = '#8a7a57'; g.font = '800 8.6px ' + FONT;
      capRound(g, PAD + pxW + cw + 16, 115, g.measureText(String(a.priceSrc)).width + 10, 16, 5);
      g.fillStyle = 'rgba(245,196,81,0.12)'; g.fill();
      g.fillStyle = '#c9b382'; g.fillText(String(a.priceSrc), PAD + pxW + cw + 21, 126);
    }
    /* 우측 메타 — OKX 롱숏비율 · OI (두 줄로 겹침 없이) */
    const ratioTxt = T('liqRatio') + ' ' + (a.ratio && isNum(a.ratio.v) ? fmt(a.ratio.v, 2) : '–');
    const oiSrc = (a.oi && a.oi.src) || 'Bitget';
    const oiTxt = oiSrc + ' OI ' + (a.oi && isNum(a.oi.usd) ? usdShort(a.oi.usd) : '–');
    g.textAlign = 'right';
    g.fillStyle = '#b9a982'; g.font = '700 9.8px ' + FONT;
    g.fillText(ratioTxt, W - PAD, 114);
    g.fillStyle = '#f6eedc'; g.font = '800 10.5px ' + FONT;
    g.fillText(oiTxt, W - PAD, 130);
    g.textAlign = 'left';
    /* 1h / 4h / 24h 청산 카드 */
    const wGap = 6, wW = (inner - wGap * 2) / 3;
    LIQ_WIN_KEYS.forEach(([k, tk], i) => {
      const w = m[k] || {};
      const x = PAD + i * (wW + wGap);
      capRound(g, x, wTop, wW, wH, 10);
      g.fillStyle = 'rgba(245,196,81,0.055)'; g.fill();
      g.strokeStyle = 'rgba(245,196,81,0.22)'; g.lineWidth = 1; g.stroke();
      g.fillStyle = '#b9a982'; g.font = '800 9.5px ' + FONT; g.textAlign = 'left';
      g.fillText(T(tk), x + 9, wTop + 16);
      g.fillStyle = '#fff4d6'; g.font = '850 15px ' + FONT;
      g.fillText(usdShort(w.totalUsd), x + 9, wTop + 36);
      g.fillStyle = '#8a7a57'; g.font = '700 8.6px ' + FONT;
      g.fillText(T('liqCntUnit', { n: fmt(num(w.count) || 0, 0) }), x + 9, wTop + 50);
      const lp = liqGaugeOf(w);
      const pct = lp == null ? 50 : clamp(lp, 0, 100);
      const bx = x + 9, bw = wW - 18, by = wTop + 56;
      capRound(g, bx, by, bw, 5, 2.5); g.fillStyle = '#2a2114'; g.fill();
      if (pct > 0) { capRound(g, bx, by, Math.max(2, bw * pct / 100), 5, 2.5); g.fillStyle = '#ef4444'; g.fill(); }
      if (pct < 100) { capRound(g, bx + bw * pct / 100, by, Math.max(2, bw * (100 - pct) / 100), 5, 2.5); g.fillStyle = '#22c55e'; g.fill(); }
      g.fillStyle = '#b9a982'; g.font = '700 8px ' + FONT;
      g.fillText(T('liqLong') + ' ' + Math.round(pct) + '% · ' + T('liqShort') + ' ' + (100 - Math.round(pct)) + '%', x + 9, wTop + 75);
    });
    /* 히트맵 제목 — 코인/기간 + 스케일 */
    g.textAlign = 'left'; g.fillStyle = '#f5c451'; g.font = '850 12px ' + FONT;
    const mTitle = sym + '/USDT · ' + tfLabel + ' · ' + T('liqMapT');
    g.fillText(mTitle, PAD, mapHeadTop + 12);
    if (inf.maxUsd > 0) {
      g.fillStyle = '#8a7a57'; g.font = '800 8.8px ' + FONT; g.textAlign = 'right';
      g.fillText(T('liqLegendNote') + ' · max ' + usdShort(inf.maxUsd), W - PAD, mapHeadTop + 12);
      g.textAlign = 'left';
    }
    /* 히트맵 캔버스 이미지 */
    capRound(g, PAD, mapTop, inner, panelH, 12);
    g.fillStyle = 'rgba(245,196,81,0.035)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.22)'; g.lineWidth = 1; g.stroke();
    if (mapCv && mapCv.width && mapCv.height) {
      g.save(); capRound(g, PAD + 6, mapTop + 6, inner - 12, mapH, 8); g.clip();
      g.drawImage(mapCv, 0, 0, mapCv.width, mapCv.height, PAD + 6, mapTop + 6, inner - 12, mapH);
      g.restore();
    }
    /* 범례 — 컬러 미니 바(낮음→높음 청산 추정) + 캔들(OKX) + 추정치·참고용 배지 */
    let lx = PAD;
    const gradW = 56, gradH = 7;
    const gr = g.createLinearGradient(lx, 0, lx + gradW, 0);
    for (let i = 0; i <= 10; i++) gr.addColorStop(i / 10, lhColorCss(i / 10));
    capRound(g, lx, legendY - 7, gradW, gradH, 3); g.fillStyle = gr; g.fill();
    lx += gradW + 6;
    g.fillStyle = '#b9a982'; g.font = '700 9px ' + FONT; g.textAlign = 'left';
    g.fillText(T('liqLegendHeat'), lx, legendY);
    lx += g.measureText(T('liqLegendHeat')).width + 12;
    g.fillStyle = '#22c55e'; capRound(g, lx, legendY - 8, 4, 9, 1); g.fill();
    g.fillStyle = '#ef4444'; capRound(g, lx + 5, legendY - 6, 4, 7, 1); g.fill();
    lx += 13;
    g.fillStyle = '#b9a982'; g.font = '700 9px ' + FONT;
    g.fillText(T('liqLegendCandle', { src: inf.src || T('liqExAll') }), lx, legendY);
    capFooter(g, W, PAD, H - 24);
    return { cv, name: 'market-live-liq-' + sym.toLowerCase() + '-' + (inf.tfKey || '24h') + '-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png' };
  }
  function liqShareText(d, sym, tfLabel) {
    const a = (d && d.assets && d.assets[sym]) || {};
    const m = (d && d.market) || {};
    const lines = ['💥 ' + T('liqTitle') + ' · ' + sym + '/USDT' + (tfLabel ? ' · ' + tfLabel : ''), pxTxt(a.price) + ' (' + fmtPct(isNum(a.chg24h) ? a.chg24h : NaN) + ')']; 
    lines.push(T('liqRatio') + ' ' + (a.ratio && isNum(a.ratio.v) ? fmt(a.ratio.v, 2) : '–') + ' · ' + T('liqOi') + ' ' + (a.oi && isNum(a.oi.usd) ? usdShort(a.oi.usd) : '–'));
    LIQ_WIN_KEYS.forEach(([k, tk]) => {
      const w = m[k] || {};
      const lp = liqGaugeOf(w);
      const pct = lp == null ? 50 : Math.round(clamp(lp, 0, 100));
      lines.push(T(tk) + ' ' + usdShort(w.totalUsd) + ' (' + T('liqLong') + ' ' + pct + '% · ' + T('liqShort') + ' ' + (100 - pct) + '%)');
    });
    lines.push('— ' + T('brand') + ' · https://chartlive.github.io/');
    return lines.join('\n');
  }

  /* ⛪ 기도예배당 캡처 카드 — 3D/2D 예배당 화면 + 배지 + 닉네임/기도문 + 푸터 */
  function churchCardCanvas(snap, info) {
    const W = 432, PAD = 20, inner = W - PAD * 2;
    const sw = Math.max(1, snap.width || 1), sh = Math.max(1, snap.height || 1);
    const imgTop = 92;
    const imgH = Math.round(inner * sh / sw);
    const mcv = document.createElement('canvas').getContext('2d');
    mcv.font = '700 12.5px ' + FONT;
    const prayTxt = String(info.prayer || '').trim() || T('chCapNoPray');
    const pLines = sjWrap(mcv, prayTxt, inner - 30).slice(0, 3);
    const boxTop = imgTop + imgH + 14;
    const boxH = 34 + pLines.length * 18 + 8;
    const footBase = boxTop + boxH + 34;
    const H = Math.round(footBase + 44);
    const { cv, g } = capBase(W, H);
    capBrandRow(g, W, PAD, 38, kstYmd() + ' ' + kstHM() + ' KST');
    /* ⛪ 기도예배당 배지 */
    const badge = '⛪ ' + T('chTitle');
    g.font = '850 13px ' + FONT;
    const bw = g.measureText(badge).width + 26;
    capRound(g, PAD, 52, bw, 28, 14);
    g.fillStyle = 'rgba(245,196,81,0.14)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.55)'; g.lineWidth = 1.1; g.stroke();
    g.fillStyle = '#ffe7b0'; g.font = '850 13px ' + FONT; g.textAlign = 'center';
    g.fillText(badge, PAD + bw / 2, 71);
    g.textAlign = 'left';
    g.fillStyle = '#b9a982'; g.font = '700 10px ' + FONT; g.textAlign = 'right';
    const subF = sjFit(g, T('chSub'), inner - bw - 14, 10, 700, 7.5);
    g.fillText(subF.text, W - PAD, 70);
    g.textAlign = 'left';
    /* 3D/2D 화면 */
    g.save(); capRound(g, PAD, imgTop, inner, imgH, 14); g.clip();
    try { g.drawImage(snap, 0, 0, sw, sh, PAD, imgTop, inner, imgH); } catch (_) {}
    g.restore();
    capRound(g, PAD, imgTop, inner, imgH, 14); g.strokeStyle = 'rgba(245,196,81,0.5)'; g.lineWidth = 1.2; g.stroke();
    /* 기도문 박스 */
    capRound(g, PAD, boxTop, inner, boxH, 12);
    g.fillStyle = 'rgba(245,196,81,0.06)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.26)'; g.lineWidth = 1; g.stroke();
    capRound(g, PAD, boxTop, 4, boxH, 2); g.fillStyle = '#f0c35a'; g.fill();
    g.fillStyle = '#ffe7b0'; g.font = '800 12px ' + FONT; g.textAlign = 'left';
    const nick = String(info.nick || T('chMe')).slice(0, 18);
    g.fillText('🙏 ' + nick + ' · ' + T('chCapMyPray'), PAD + 14, boxTop + 22);
    g.fillStyle = '#f4ecd9'; g.font = '700 12.2px ' + FONT;
    pLines.forEach((ln, i) => g.fillText(ln, PAD + 14, boxTop + 42 + i * 18));
    capFooter(g, W, PAD, footBase);
    const name = 'market-live-chapel-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png';
    const text = ['⛪ ' + T('chTitle') + ' · ' + T('brand'), '🙏 ' + nick + ' · ' + T('chCapMyPray') + ' — ' + prayTxt, '— https://chartlive.github.io/'].join('\n');
    return { cv, name, text };
  }
  function modal(innerHTML, opts) {
    const opt = opts || {};
    const wrap = document.createElement('div');
    wrap.className = 'w480-modal-wrap';
    wrap.innerHTML = `
      <div class="w480-modal-bd" data-close="1"></div>
      <div class="w480-modal" role="dialog" aria-modal="true">
        <div class="w480-modal-hd"><b>${esc(opt.title || '')}</b><button type="button" class="w480-modal-x" data-close="1" aria-label="${esc(T('close'))}">✕</button></div>
        <div class="w480-modal-body"></div>
      </div>`;
    wrap.querySelector('.w480-modal-body').innerHTML = innerHTML;
    document.body.appendChild(wrap);
    const close = () => {
      wrap.remove();
      document.removeEventListener('keydown', onKey);
    };
    const onKey = (e) => { if (e.key === 'Escape') close(); };
    document.addEventListener('keydown', onKey);
    wrap.addEventListener('click', (e) => {
      const t = e.target;
      if (t && t.closest && t.closest('[data-close]')) close();
    });
    return { el: wrap, close };
  }
  function toast(msg, opts) {
    const o = opts || {};
    /* v4.8.1 · 토스트는 하나만 — 앱 토스트(#toast)가 있으면 그것만 쓰고,
       없을 때만 모듈 토스트(.w480-toasts)를 직접 띄운다(두 개가 겹쳐 뜨던 문제). */
    if (typeof CTX.toast === 'function') {
      try { CTX.toast(o.title ? (o.title + ' · ' + msg) : msg, o.ms); return null; } catch (_) {}
    }
    let host = document.querySelector('.w480-toasts');
    if (!host) { host = h('div', 'w480-toasts'); document.body.appendChild(host); }
    const t = h('div', 'w480-toast ' + (o.kind || ''));
    t.innerHTML = `<b>${esc(o.title || '')}</b>${o.title ? '<br>' : ''}${esc(msg)}`;
    host.appendChild(t);
    requestAnimationFrame(() => t.classList.add('on'));
    setTimeout(() => { t.classList.remove('on'); setTimeout(() => t.remove(), 260); }, o.ms || 3600);
    return t;
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.8.28 · 🎡 개미 놀이터 (기타 탭) — 대나무숲 · 뇌동 브레이크 · 사주 투자운
     ══════════════════════════════════════════════════════════════════ */

  /* 🔥 실시간 한줄 대나무숲 — 워커 /plaza/posts(/react) + 로컬 닉네임·반응 기억 */
  const PLAZA_NICKS = {
    ko: ['손절못하는병걸림', '한강물온도체크중', '제육볶음전문가', '99층주민', '치킨값날림', '세력다나와', '매수버튼고장남', 'ㅇㅇ(118.235)', '전세금올인함', 'xX존버맨Xx', '물타기장인', '내계좌파란불', '내일은양전이지', '떡상가즈아', '고점판독기', '공매도저격수', '오늘도라면각', '월급루팡개미', '적금깨고옴', '삼성전자노예', '계좌가결혼함', '모니터끄는남자', '모니터끄는여자', '장마감이두렵다', '고점수납기', '물타기무한반복', '손절타이밍놓침', '오늘도뇌동매매', '하락방어회장', '상투의신', '떡락전문가', '내계좌개미지옥', '비트코인노예', '한강물안들어감', '월급날이좋아', '존버는승리한다', '전업투자꿈나무', '진짜마지막매수', '계속이러다망함', '팔수없는몸이야'],
    en: ['CantCutLossDisease', 'HanRiverTempChecker', 'SpicyPorkExpert', 'Floor99Resident', 'ChickenMoneyGone', 'WhaleComeOut', 'BuyButtonBroken', 'Anonymous(118.235)', 'AllInJeonse', 'xXHodlManXx', 'AveragingDownMaster', 'MyAccountIsBlue', 'GreenTomorrowMaybe', 'ToTheMoonGaza', 'TopPicker', 'ShortSellerHunter', 'RamenAgainToday', 'SalarySlackerAnt', 'BrokeTheSavings', 'SamsungSlave', 'AccountGotMarried', 'TopCollector'],
    zh: ['不会止损病', '汉江水温度中', '辣炒猪肉专家', '99层住户', '炸鸡钱飞了', '庄家出来', '买入键坏了', 'ㅇㅇ(118.235)', '全租押上了', 'xX死扛哥Xx', '补仓大师', '我账户是绿的', '明天一定红', '涨停冲啊', '高点探测器', '空头狙击手', '今天又吃面', '摸鱼小散', '存款取出来了', '三星电子奴', '账户结婚了', '高点收纳器'],
    ja: ['損切りできない病', '漢江水温チェック中', '豚肉炒め専門家', '99階住民', 'チキン代消えた', '仕手よ出てこい', '買いボタン故障中', 'ㅇㅇ(118.235)', '全財産オルイン', 'xX塩漬けマンXx', 'ナンピンの達人', '私の口座は青信号', '明日は上がる', 'ストップ高行け', '高値探知機', '空売り狙撃手', '今日もラーメン', '給料泥棒アリ', '貯金崩しました', 'サムスン電子奴隷', '口座が結婚した', '高値回収器'],
  };
  /* v4.8.29 · 대나무숲 리액션 4종 — 👍 좋아요 · 😂 ㅋㅋ · 😭 ㅠ · 🔥 가즈아 (워커 /plaza/react 와 같은 키) */
  const PLAZA_RX = ['like', 'lol', 'cry', 'fire'];
  const PLAZA_RX_EMO = { like: '👍', lol: '😂', cry: '😭', fire: '🔥' };
  const PLAZA_RX_TXT = { like: 'bmLike', lol: 'bmLol', cry: 'bmCry', fire: 'bmFire' };
  function plazaNick() {
    const pool = PLAZA_NICKS[LANG] || PLAZA_NICKS.ko;
    return pool[Math.floor(Math.random() * pool.length)];
  }
  function plazaCid() {
    let cid = store('cid');
    if (!cid || typeof cid !== 'string') { cid = uid(); store('cid', cid); }
    return cid;
  }
  async function plazaReq(method, path, body, ms) {
    const ctl = new AbortController();
    const to = setTimeout(() => ctl.abort(), ms || 12000);
    try {
      const r = await fetch(wurl(path), {
        method, signal: ctl.signal, cache: 'no-store',
        headers: body ? { 'content-type': 'application/json' } : undefined,
        body: body ? JSON.stringify(body) : undefined,
      });
      let j = null; try { j = await r.json(); } catch (_) {}
      return { ok: r.ok, status: r.status, j: j || {} };
    } finally { clearTimeout(to); }
  }
  function pzWhen(ts) {
    const s = Math.max(0, Math.floor((Date.now() - (isNum(ts) ? ts : Date.now())) / 1000));
    if (s < 60) return T('bmNow');
    if (s < 3600) return T('bmMin', { n: Math.floor(s / 60) });
    if (s < 86400) return T('bmHour', { n: Math.floor(s / 3600) });
    return kstYmd(ts).slice(5).replace('-', '.') + ' ' + kstHM(ts);
  }

  /* v4.8.31b · 🛡️ 관리자 토큰 공유 허브 — 대나무숲·기도매매가 같은 localStorage('ml.plazaAdminToken') 를 쓰고
     한쪽에서 로그인/로그아웃하면 다른 쪽도 즉시 따라간다. PIN 은 서버(PLAZA_ADMIN_PIN)에서만 검증. */
  const adminTokenSubs = new Set();
  function adminTokenGet() { try { return localStorage.getItem('ml.plazaAdminToken') || ''; } catch (_) { return ''; } }
  function adminTokenSet(tk) {
    const v = tk || '';
    try { if (v) localStorage.setItem('ml.plazaAdminToken', v); else localStorage.removeItem('ml.plazaAdminToken'); } catch (_) {}
    adminTokenSubs.forEach((fn) => { try { fn(v); } catch (_) {} });
  }
  function adminTokenSub(fn) { adminTokenSubs.add(fn); return () => adminTokenSubs.delete(fn); }

  /* 🕯️ 기도매매 랜덤 닉네임 */
  const PRAYER_NICKS = {
    ko: ['촛불대신계좌', '기도중손절', '아멘대신풀매수', '손절못하는병걸림', '한강물온도체크중', '제육볶음전문가', '99층주민', '치킨값날림', '세력다나와', '매수버튼고장남', 'ㅇㅇ(118.235)', '전세금올인함', 'xX존버맨Xx', '물타기장인', '내계좌파란불', '내일은양전이지', '떡상가즈아', '고점판독기', '공매도저격수', '오늘도라면각', '월급루팡개미', '적금깨고옴', '삼성전자노예', '계좌가결혼함', '모니터끄는남자', '모니터끄는여자', '장마감이두렵다', '고점수납기', '물타기무한반복', '손절타이밍놓침', '오늘도뇌동매매', '하락방어회장', '상투의신', '떡락전문가', '내계좌개미지옥', '비트코인노예', '한강물안들어감', '월급날이좋아', '존버는승리한다', '전업투자꿈나무', '진짜마지막매수', '계속이러다망함', '팔수없는몸이야', '주님손절은어려워', '아멘하고물렸다', '기도보다매수', '천국보다본전', '계좌에촛불켬', '손절은다음생에', '매도버튼없음', '올인원계좌', '계좌지켜주세요', '28478', '1234', '3736618283', '0000', '7777', '9910', '4821', '55', '1', '8282', '0912', '3939', '1010', '2002', '7474', '33', '990', '1212', '5566', '123', 'Dhshsjdjs', 'asdfgh', 'qwer82', 'dkssud', 'zxcv', 'kkk', 'test123', 'aaa', 'hello99', 'jkl', 'werty', 'asdf', 'qwerty', 'hmm', 'okok', '규ㅗ너런', 'ㅁㄴㅇㄹ', 'ㅅㄷㄴㅅ', 'ㅇㅇ', 'ㄱㄱ', 'ㅂㅂ', 'ㄴㄴ', 'ㅎㅎ', 'ㅋㅋㅋ', '오호', '음', 'ㅏㅏ', 'ㄷㄷ', 'ㅠㅠ', '김', '이', '박', '밥먹자', '배고파', '잠온다', '치킨', '제육', '고양이', '민초', '칼퇴', '비옴', '추워', '졸림', '커피', '라면'],
    en: ['CandleIsMyAccount', 'CutLossWhilePraying', 'AmenThenAllIn', 'CantCutLossDisease', 'HanRiverTempChecker', 'SpicyPorkExpert', 'Floor99Resident', 'ChickenMoneyGone', 'WhaleComeOut', 'BuyButtonBroken', 'Anonymous(118.235)', 'AllInJeonse', 'xXHodlManXx', 'AveragingDownMaster', 'MyAccountIsBlue', 'GreenTomorrowMaybe', 'ToTheMoonGaza', 'TopPicker', 'ShortSellerHunter', 'RamenAgainToday', 'SalarySlackerAnt', 'BrokeTheSavings', 'LordCutLossIsHard', 'AmenAndUnderwater', 'PrayLessBuyMore', 'RevengeBeforeHeaven', 'CandleOnMyAccount', '28478','1234','asdfgh','qqq','ㅇㅇ','ㅋㅋㅋ','kkk','test1'],
    zh: ['蜡烛不如账户', '祈祷中割肉', '阿们后满仓', '不会止损病', '汉江水温度中', '辣炒猪肉专家', '99层住户', '炸鸡钱飞了', '庄家出来', '买入键坏了', 'ㅇㅇ(118.235)', '全租押上了', 'xX死扛哥Xx', '补仓大师', '我账户是绿的', '明天一定红', '涨停冲啊', '高点探测器', '空头狙击手', '今天又吃面', '摸鱼小散', '存款取出来了', '主啊止损好难', '阿们完就被套', '祈祷不如买入', '本钱比天堂重要', '账户点蜡烛了', '28478','1234','ㅇㅇ','ㅋㅋㅋ','aaa','123','1' ],
    ja: ['ロウソクより口座', '祈りながら損切り', 'アーメンで全力買い', '損切りできない病', '漢江水温チェック中', '豚肉炒め専門家', '99階住民', 'チキン代消えた', '仕手よ出てこい', '買いボタン故障中', 'ㅇㅇ(118.235)', '全財産オルイン', 'xX塩漬けマンXx', 'ナンピンの達人', '私の口座は青信号', '明日は上がる', 'ストップ高行け', '高値探知機', '空売り狙撃手', '今日もラーメン', '給料泥棒アリ', '貯金崩しました', '神様損切りは辛い', 'アーメンで塩漬け', '祈りより買い', '天国より元本', '口座にロウソク', '28478','1234','ㅇㅇ','ㅋㅋㅋ','jjj','555','0' ],
  };
  function prayerNick() {
    const pool = PRAYER_NICKS[LANG] || PRAYER_NICKS.ko;
    return pool[Math.floor(Math.random() * pool.length)];
  }

  function mountBamboo(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('section', 'w480 w480-card w480-bamboo');
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">🔥</span>
        <div class="w480-hd-t"><b>${esc(T('bmTitle'))}</b><small>${esc(T('bmSub'))}</small></div>
        <span class="w480-live"><i></i>LIVE</span>
        <button type="button" class="w480-mini w480-bm-refresh" aria-label="${esc(T('refresh'))}">↻</button>
        <button type="button" class="w480-mini w480-bm-adminbtn" aria-label="${esc(T('bmAdmin'))}" title="${esc(T('bmAdmin'))}">🛡️</button>
      </div>
      <div class="w480-bm-adminbar" hidden>
        <span class="w480-bm-adminon">🛡️ ${esc(T('bmAdminOn'))}</span>
        <button type="button" class="w480-bm-adminout">${esc(T('bmAdminOut'))}</button>
      </div>
      <div class="w480-bm-write">
        <div class="w480-bm-nickrow">
          <span class="w480-bm-nicklb">${esc(T('bmNick'))}</span>
          <input class="w480-bm-nick" type="text" maxlength="14" autocomplete="off" placeholder="${esc(T('bmNickPh'))}" aria-label="${esc(T('bmNick'))}">
          <button type="button" class="w480-bm-dice" aria-label="${esc(T('bmDice'))}" title="${esc(T('bmDice'))}">🎲</button>
        </div>
        <form class="w480-bm-form">
          <input class="w480-bm-text" type="text" maxlength="120" autocomplete="off" enterkeyhint="send" placeholder="${esc(T('bmPh'))}" aria-label="${esc(T('bmPh'))}">
          <span class="w480-bm-cnt">0/120</span>
          <button type="submit" class="w480-bm-send">${esc(T('bmSend'))}</button>
        </form>
      </div>
      <ul class="w480-bm-list"></ul>
      <p class="w480-note w480-bm-note"></p>`;
    const nickEl = root.querySelector('.w480-bm-nick');
    const textEl = root.querySelector('.w480-bm-text');
    const cntEl = root.querySelector('.w480-bm-cnt');
    const form = root.querySelector('.w480-bm-form');
    const sendBtn = root.querySelector('.w480-bm-send');
    const listEl = root.querySelector('.w480-bm-list');
    const noteEl = root.querySelector('.w480-bm-note');
    const refreshBtn = root.querySelector('.w480-bm-refresh');
    const diceBtn = root.querySelector('.w480-bm-dice');
    const adminBtn = root.querySelector('.w480-bm-adminbtn');
    const adminBar = root.querySelector('.w480-bm-adminbar');
    const adminOut = root.querySelector('.w480-bm-adminout');
    /* v4.8.30 · 🛡️ 관리자 토큰 — PIN 은 서버(PLAZA_ADMIN_PIN)에서만 검증하고 여기엔 서명 토큰만 둔다
       v4.8.31b · 공유 허브(adminTokenGet/Set/Sub)로 기도매매 전광판과 즉시 동기화 */
    let adminToken = adminTokenGet();
    function syncAdmin() {
      const on = !!adminToken;
      if (adminBtn) adminBtn.classList.toggle('on', on);
      if (adminBar) adminBar.hidden = !on;
    }
    function setAdmin(tk) {
      adminToken = tk || '';
      adminTokenSet(adminToken);
      syncAdmin();
    }
    const offAdminSub = adminTokenSub((tk) => { adminToken = tk || ''; syncAdmin(); if (alive) paint(); });
    /* v4.8.30 · 내가 누른 감정 — 배열 · 문자열(구버전) · 맵 모두 배열로 */
    function mineArrOf(v) {
      if (!v) return [];
      if (Array.isArray(v)) return PLAZA_RX.filter((k) => v.indexOf(k) >= 0);
      if (typeof v === 'string') return PLAZA_RX.indexOf(v) >= 0 ? [v] : [];
      if (typeof v === 'object') return PLAZA_RX.filter((k) => !!v[k]);
      return [];
    }

    let nick = store('plazaNick');
    if (!nick || typeof nick !== 'string') { nick = plazaNick(); store('plazaNick', nick); }
    nickEl.value = nick;
    let mineMap = store('plazaMine');
    if (!mineMap || typeof mineMap !== 'object') mineMap = {};
    let posts = [];
    let loaded = false;
    let alive = true;
    let busy = false;
    let coolUntil = 0;
    let coolTimer = 0;

    function saveNick() {
      const v = String(nickEl.value || '').replace(/[<>&]/g, '').replace(/\s+/g, ' ').trim().slice(0, 14) || plazaNick();
      nickEl.value = v; nick = v; store('plazaNick', v);
    }
    function syncCool() {
      const left = Math.max(0, Math.ceil((coolUntil - Date.now()) / 1000));
      sendBtn.disabled = busy || left > 0;
      sendBtn.textContent = left > 0 ? T('bmCoolBtn', { s: left }) : T('bmSend');
      if (left > 0 && !coolTimer) {
        coolTimer = setInterval(() => {
          if (!alive || Date.now() >= coolUntil) { clearInterval(coolTimer); coolTimer = 0; }
          if (alive) syncCool();
        }, 500);
      }
    }
    function paint() {
      if (!posts.length) {
        listEl.innerHTML = loaded
          ? `<li class="w480-empty">${esc(T('bmEmpty'))}</li>`
          : `<li class="w480-empty">${esc(T('loading'))}</li>`;
        return;
      }
      const admOn = !!adminToken;
      listEl.innerHTML = posts.map((p) => {
        const mine = mineArrOf(mineMap[p.id] != null ? mineMap[p.id] : p.mine);
        const adm = admOn ? `<span class="w480-bm-adminacts"><button type="button" class="w480-bm-pinbtn${p.pin ? ' on' : ''}" data-admin="pin" data-id="${esc(p.id)}" aria-label="${esc(T(p.pin ? 'bmUnpin' : 'bmPin'))}">📌 ${esc(T(p.pin ? 'bmUnpin' : 'bmPin'))}</button><button type="button" class="w480-bm-delbtn" data-admin="del" data-id="${esc(p.id)}" aria-label="${esc(T('bmDelete'))}">🗑️ ${esc(T('bmDelete'))}</button></span>` : '';
        return `<li class="w480-bm-post${p.pin ? ' pinned' : ''}" data-id="${esc(p.id)}">
          <div class="w480-bm-meta"><b>${p.pin ? `<span class="w480-bm-pinbadge">📌 ${esc(T('bmPinned'))}</span> ` : ''}${esc(p.nick)}</b><span class="w480-bm-metar"><i>${esc(pzWhen(p.ts))}</i>${adm}</span></div>
          <p class="w480-bm-msg">${esc(p.text)}</p>
          <div class="w480-bm-acts">
            ${PLAZA_RX.map((k) => { const on = mine.indexOf(k) >= 0; return `<button type="button" class="w480-bm-react${on ? ' on' : ''}" data-rx="${k}" aria-pressed="${on ? 'true' : 'false'}">${PLAZA_RX_EMO[k]} <span>${esc(T(PLAZA_RX_TXT[k]))}</span> <em>${fmt(num(p[k]) || 0, 0)}</em></button>`; }).join('')}
          </div>
        </li>`;
      }).join('');
    }
    async function load() {
      try {
        const r = await plazaReq('GET', '/plaza/posts?clientId=' + encodeURIComponent(plazaCid()));
        if (!alive) return false;
        if (!r.ok || !r.j.ok) throw new Error('bad');
        posts = Array.isArray(r.j.posts) ? r.j.posts : [];
        posts.forEach((p) => { const mm = mineArrOf(p.mine); if (mm.length) mineMap[p.id] = mm; else delete mineMap[p.id]; });
        store('plazaMine', mineMap);
        loaded = true;
        noteEl.textContent = T('bmNote');
        paint();
        return true;
      } catch (_) {
        if (!alive) return false;
        if (!posts.length) {
          listEl.innerHTML = `<li class="w480-empty">${esc(T('bmLoadFail'))}<button type="button" class="w480-link" data-retry="1">${esc(T('retry'))}</button></li>`;
        }
        return false;
      }
    }
    /* v4.9.9q · ↻ 새로고침 피드백 — 0.6초 회전 + 결과 토스트(4개국어) */
    let refreshing = false;
    async function manualRefresh() {
      if (refreshing) return;
      refreshing = true;
      refreshBtn.classList.remove('spinning'); void refreshBtn.offsetWidth; refreshBtn.classList.add('spinning');
      setTimeout(() => { try { refreshBtn.classList.remove('spinning'); } catch (_) {} }, 600);
      try {
        const ok = await load();
        if (alive) toast(T(ok ? 'refreshed' : 'refreshFail'));
      } finally { refreshing = false; }
    }
    const rxBusy = {};
    async function react(id, type) {
      if (rxBusy[id]) return;            /* 응답 오기 전 연타 — 요청이 엇갈려 카운트가 꼬이지 않게 */
      rxBusy[id] = true;
      try { await reactOnce(id, type); } finally { delete rxBusy[id]; }
    }
    async function reactOnce(id, type) {
      const p = posts.find((x) => x.id === id);
      if (!p || !PLAZA_RX.includes(type)) return;
      const cur = mineArrOf(mineMap[id] != null ? mineMap[id] : p.mine);
      const was = cur.indexOf(type) >= 0;
      const next = was ? cur.filter((k) => k !== type) : cur.concat([type]);   /* 4감정 각각 독립 토글 (v4.8.30) */
      const before = { mine: cur.slice() };
      PLAZA_RX.forEach((k) => { before[k] = num(p[k]) || 0; });
      if (was) p[type] = Math.max(0, (num(p[type]) || 0) - 1);
      else p[type] = (num(p[type]) || 0) + 1;
      if (next.length) mineMap[id] = next; else delete mineMap[id];
      store('plazaMine', mineMap);
      paint();
      const rollback = () => {
        PLAZA_RX.forEach((k) => { p[k] = before[k]; });
        if (before.mine.length) mineMap[id] = before.mine; else delete mineMap[id];
      };
      try {
        const r = await plazaReq('POST', '/plaza/react', { id, type, clientId: plazaCid() });
        if (!alive) return;
        if (r.ok && r.j.ok) {
          PLAZA_RX.forEach((k) => { p[k] = num(r.j[k]) || 0; });
          const mm = mineArrOf(r.j.mine);
          if (mm.length) mineMap[id] = mm; else delete mineMap[id];
        } else {
          rollback();
          toast(T('bmFail'));
        }
      } catch (_) {
        rollback();
        toast(T('bmFail'));
      }
      store('plazaMine', mineMap);
      if (alive) paint();
    }
    async function send() {
      if (busy) return;
      const left = Math.ceil((coolUntil - Date.now()) / 1000);
      if (left > 0) { toast(T('bmCool', { s: left })); return; }
      const text = String(textEl.value || '').replace(/\s+/g, ' ').trim().slice(0, 120);
      if (!text) { toast(T('bmNeed')); return; }
      saveNick();
      busy = true; syncCool();
      try {
        const r = await plazaReq('POST', '/plaza/posts', { text, nick, clientId: plazaCid() });
        if (!alive) return;
        if (r.ok && r.j.ok && r.j.post) {
          posts.unshift(r.j.post); posts = posts.slice(0, 30);
          textEl.value = ''; cntEl.textContent = '0/120';
          coolUntil = Date.now() + 15000;
          toast(T('bmSent'));
          paint();
        } else if (r.status === 429) {
          const retry = num(r.j.retry) || 15;
          coolUntil = Date.now() + retry * 1000;
          toast(LANG === 'ko' && r.j.message ? r.j.message : T('bmCool', { s: retry }));
        } else {
          toast(LANG === 'ko' && r.j.message ? r.j.message : T('bmFail'));
        }
      } catch (_) {
        if (alive) toast(T('bmFail'));
      } finally {
        busy = false; if (alive) syncCool();
      }
    }
    /* v4.8.30 · 🛡️ 관리자 로그인(PIN → 서명 토큰) · 글 삭제 · 공지 고정 */
    function openAdminLogin() {
      if (typeof modal !== 'function') { toast(T('bmAdmin')); return; }
      const m = modal(`
        <div class="w480-adm">
          <p class="w480-adm-t">${esc(T('bmAdminAsk'))}</p>
          <input class="w480-adm-pin" type="password" inputmode="numeric" autocomplete="off" maxlength="16" placeholder="${esc(T('bmAdminPh'))}" aria-label="${esc(T('bmAdminPh'))}">
          <p class="w480-adm-err" hidden></p>
          <div class="w480-adm-acts">
            <button type="button" class="w480-btn ghost" data-close="1">${esc(T('close'))}</button>
            <button type="button" class="w480-btn w480-adm-ok">${esc(T('bmAdminLogin'))}</button>
          </div>
        </div>`, { title: '🛡️ ' + T('bmAdmin') });
      const wrap = m.el;
      const inp = wrap.querySelector('.w480-adm-pin');
      const errEl = wrap.querySelector('.w480-adm-err');
      const okBtn = wrap.querySelector('.w480-adm-ok');
      let trying = false;
      const fail = (msg) => { errEl.textContent = msg; errEl.hidden = false; };
      const submit = async () => {
        if (trying) return;
        const pin = String(inp.value || '').trim();
        if (!pin) { fail(T('bmAdminWrong')); try { inp.focus(); } catch (_) {} return; }
        trying = true; okBtn.disabled = true;
        try {
          const r = await plazaReq('POST', '/plaza/admin/verify', { pin });
          if (r.ok && r.j && r.j.ok && r.j.token) {
            setAdmin(r.j.token);
            m.close();
            toast(T('bmAdminWelcome'));
            if (alive) paint();
          } else if (r.status === 503) {
            fail(T('bmAdminNoCfg'));
          } else {
            fail(LANG === 'ko' && r.j && r.j.message ? r.j.message : T('bmAdminWrong'));
            inp.value = ''; try { inp.focus(); } catch (_) {}
          }
        } catch (_) { fail(T('bmFail')); }
        finally { trying = false; okBtn.disabled = false; }
      };
      okBtn.addEventListener('click', submit);
      inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); submit(); } });
      setTimeout(() => { try { inp.focus(); } catch (_) {} }, 60);
    }
    async function adminPost(path, body) {
      const r = await plazaReq('POST', path, Object.assign({ token: adminToken }, body));
      if (r.status === 401) {
        setAdmin('');
        toast(T('bmAdminExpired'), { ms: 4200 });
        if (alive) paint();
        return null;
      }
      return r;
    }
    async function adminDelete(id) {
      if (!id) return;
      let okGo = true;
      try { okGo = window.confirm(T('bmDeleteConfirm')); } catch (_) {}
      if (!okGo) return;
      try {
        const r = await adminPost('/plaza/admin/delete', { id });
        if (!r) return;
        if (r.ok && r.j && r.j.ok) {
          posts = posts.filter((x) => x.id !== id);
          delete mineMap[id]; store('plazaMine', mineMap);
          toast(T('bmDeleted'));
          if (alive) paint();
        } else { toast(LANG === 'ko' && r.j && r.j.message ? r.j.message : T('bmFail')); }
      } catch (_) { toast(T('bmFail')); }
    }
    async function adminPin(id) {
      const p = posts.find((x) => x.id === id);
      if (!p) return;
      const want = !p.pin;
      try {
        const r = await adminPost('/plaza/admin/pin', { id, pinned: want });
        if (!r) return;
        if (r.ok && r.j && r.j.ok) {
          p.pin = !!r.j.pin;
          posts.sort((a, b) => ((b.pin ? 1 : 0) - (a.pin ? 1 : 0)) || (num(b.ts) - num(a.ts)));
          toast(T(p.pin ? 'bmPinDone' : 'bmUnpinDone'));
          if (alive) paint();
        } else { toast(T('bmFail')); }
      } catch (_) { toast(T('bmFail')); }
    }
    if (adminBtn) adminBtn.addEventListener('click', () => {
      if (adminToken) { setAdmin(''); toast(T('bmAdminOut')); if (alive) paint(); }
      else openAdminLogin();
    });
    if (adminOut) adminOut.addEventListener('click', () => { setAdmin(''); toast(T('bmAdminOut')); if (alive) paint(); });
    syncAdmin();
    nickEl.addEventListener('change', saveNick);
    nickEl.addEventListener('blur', saveNick);
    diceBtn.addEventListener('click', () => { nickEl.value = plazaNick(); saveNick(); });
    textEl.addEventListener('input', () => { cntEl.textContent = textEl.value.length + '/120'; });
    form.addEventListener('submit', (e) => { e.preventDefault(); send(); });
    listEl.addEventListener('click', (e) => {
      const t = e.target && e.target.closest ? e.target : null; if (!t) return;
      const ab = t.closest('[data-admin]');
      if (ab) {
        const id = ab.getAttribute('data-id');
        if (ab.getAttribute('data-admin') === 'del') adminDelete(id); else adminPin(id);
        return;
      }
      const rb = t.closest('[data-rx]');
      if (rb) { const li = rb.closest('[data-id]'); if (li) react(li.getAttribute('data-id'), rb.getAttribute('data-rx')); return; }
      if (t.closest('[data-retry]')) load();
    });
    refreshBtn.addEventListener('click', manualRefresh);
    load();
    const timer = setInterval(() => { if (document.visibilityState !== 'hidden') load(); }, 25000);
    const offVis = onVisible(() => load());

    box(container).appendChild(root);
    return {
      el: root,
      refresh() { syncLang(); load(); },
      destroy() { alive = false; clearInterval(timer); clearInterval(coolTimer); offVis(); offAdminSub(); root.remove(); },
    };
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.8.31b · 🕯️ 기도매매 전광판 — 십자가·촛불·스테인드글라스 다크 골드 톤
     워커 /prayer/list · /prayer/add · /prayer/amen · /prayer/admin/delete
     ══════════════════════════════════════════════════════════════════ */
  /* ✨ 기도 올리기 이펙트 — 촛불·별빛·십자가가 화면 위로 피어오르는 Canvas (약 1.9초) */
  function prayerBurst(originEl) {
    if (typeof document === 'undefined' || !document.body) return;
    let reduced = false;
    try { reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (_) {}
    const W = Math.max(1, window.innerWidth), H = Math.max(1, window.innerHeight);
    const canvas = document.createElement('canvas');
    canvas.className = 'w480-pr-fx';
    canvas.setAttribute('aria-hidden', 'true');
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    document.body.appendChild(canvas);
    const ctx = canvas.getContext('2d');
    if (!ctx) { try { canvas.remove(); } catch (_) {} return; }
    ctx.scale(dpr, dpr);
    let rect = null;
    try { rect = originEl && originEl.getBoundingClientRect ? originEl.getBoundingClientRect() : null; } catch (_) {}
    const ox = rect && rect.width ? Math.min(W - 24, Math.max(24, rect.left + rect.width / 2)) : W / 2;
    const oy = rect && rect.height ? Math.min(H - 24, Math.max(24, rect.top + rect.height / 2)) : H * 0.72;
    const DUR = reduced ? 650 : 1950;
    const t0 = performance.now();
    const rnd = (a, b) => a + Math.random() * (b - a);
    const parts = [];
    const N = reduced ? 20 : 96;
    for (let i = 0; i < N; i++) {
      const k = Math.random();
      const kind = k < 0.5 ? 'flame' : (k < 0.84 ? 'star' : 'cross');
      parts.push({
        kind, x: ox + rnd(-26, 26), y: oy + rnd(-8, 8),
        vx: rnd(-70, 70), vy: -rnd(150, 430),
        r: kind === 'flame' ? rnd(2.4, 5.6) : rnd(1.2, 2.8),
        ph: rnd(0, Math.PI * 2), sw: rnd(1.2, 2.8), amp: rnd(6, 22),
        delay: rnd(0, 0.18), len: rnd(0.62, 1),
      });
    }
    let raf = 0;
    function frame(now) {
      const el = Math.max(0, now - t0);
      const t = Math.min(1, el / DUR);
      ctx.clearRect(0, 0, W, H);
      const fade = Math.max(0, 1 - t);
      const ease = 1 - Math.pow(1 - t, 2.4);
      /* 1) 경건한 빛무리 — 폼 자리에서 사방으로 퍼지는 따뜻한 금빛 */
      const hr = 26 + ease * Math.max(W, H) * 0.62;
      const hg = ctx.createRadialGradient(ox, oy, 0, ox, oy, hr);
      hg.addColorStop(0, 'rgba(255,228,160,' + (0.46 * fade) + ')');
      hg.addColorStop(0.42, 'rgba(255,196,92,' + (0.2 * fade) + ')');
      hg.addColorStop(1, 'rgba(255,196,92,0)');
      ctx.fillStyle = hg;
      ctx.beginPath(); ctx.arc(ox, oy, hr, 0, Math.PI * 2); ctx.fill();
      /* 2) 하늘로 솟는 빛기둥 (촛불 불빛) */
      const bh = H * (0.28 + ease * 0.85);
      const bw = 20 + ease * 34;
      const bg = ctx.createLinearGradient(0, oy, 0, oy - bh);
      bg.addColorStop(0, 'rgba(255,230,170,' + (0.42 * fade) + ')');
      bg.addColorStop(0.55, 'rgba(255,200,100,' + (0.16 * fade) + ')');
      bg.addColorStop(1, 'rgba(255,200,100,0)');
      ctx.fillStyle = bg;
      ctx.beginPath();
      ctx.moveTo(ox - bw * 0.5, oy);
      ctx.quadraticCurveTo(ox - bw * 0.16, oy - bh * 0.5, ox, oy - bh);
      ctx.quadraticCurveTo(ox + bw * 0.16, oy - bh * 0.5, ox + bw * 0.5, oy);
      ctx.closePath(); ctx.fill();
      /* 3) 십자가 — 위로 천천히 피어오르며 빛남 */
      const cy = oy - ease * H * 0.34;
      const ca = Math.sin(Math.PI * Math.min(1, t * 1.12)) * (reduced ? 0.5 : 0.92);
      if (ca > 0.01) {
        const cw = 6.5 + ease * 3, ch = 56 + ease * 16, bar = 32 + ease * 8;
        ctx.save();
        ctx.globalAlpha = Math.max(0, ca);
        ctx.shadowColor = 'rgba(255,214,120,.95)'; ctx.shadowBlur = 22;
        ctx.fillStyle = 'rgba(255,236,186,.92)';
        ctx.fillRect(ox - cw / 2, cy - ch, cw, ch);
        ctx.fillRect(ox - bar / 2, cy - ch * 0.72, bar, cw);
        ctx.restore();
      }
      /* 4) 촛불 불꽃 · 별빛 · 작은 십자가 파티클 */
      const sec = el / 1000;
      for (const p of parts) {
        const lp = Math.max(0, Math.min(1, (t - p.delay) / p.len));
        if (lp <= 0) continue;
        const x = p.x + p.vx * sec + Math.sin(p.ph + sec * p.sw * 3) * p.amp * lp;
        const y = p.y + p.vy * sec;
        const a = (1 - lp) * Math.max(0, 1 - t * 0.35);
        if (a <= 0.01) continue;
        if (p.kind === 'flame') {
          const r = p.r * (1 - lp * 0.35);
          const fg = ctx.createRadialGradient(x, y, 0, x, y, r * 3.2);
          fg.addColorStop(0, 'rgba(255,248,214,' + (0.95 * a) + ')');
          fg.addColorStop(0.35, 'rgba(255,205,110,' + (0.62 * a) + ')');
          fg.addColorStop(1, 'rgba(255,150,60,0)');
          ctx.fillStyle = fg;
          ctx.beginPath(); ctx.arc(x, y, r * 3.2, 0, Math.PI * 2); ctx.fill();
          ctx.fillStyle = 'rgba(255,216,128,' + (0.5 * a) + ')';
          ctx.beginPath();
          ctx.moveTo(x - r * 0.7, y);
          ctx.quadraticCurveTo(x, y - r * 3.1, x + r * 0.7, y);
          ctx.closePath(); ctx.fill();
        } else if (p.kind === 'star') {
          const r = p.r * (0.8 + 0.4 * Math.sin(p.ph + sec * 6));
          ctx.fillStyle = 'rgba(255,240,196,' + (0.9 * a) + ')';
          ctx.shadowColor = 'rgba(255,220,140,.9)'; ctx.shadowBlur = 8;
          ctx.beginPath();
          ctx.moveTo(x, y - r * 3); ctx.quadraticCurveTo(x, y, x + r * 3, y);
          ctx.quadraticCurveTo(x, y, x, y + r * 3);
          ctx.quadraticCurveTo(x, y, x - r * 3, y);
          ctx.quadraticCurveTo(x, y, x, y - r * 3);
          ctx.fill();
          ctx.shadowBlur = 0;
        } else {
          const s = p.r * 1.9;
          ctx.fillStyle = 'rgba(255,232,172,' + (0.85 * a) + ')';
          ctx.fillRect(x - s * 0.16, y - s * 1.3, s * 0.32, s * 2.6);
          ctx.fillRect(x - s * 0.8, y - s * 0.5, s * 1.6, s * 0.32);
        }
      }
      if (t < 1) raf = requestAnimationFrame(frame);
      else { try { canvas.remove(); } catch (_) {} }
    }
    raf = requestAnimationFrame(frame);
    setTimeout(() => { if (raf) { try { cancelAnimationFrame(raf); } catch (_) {} } try { canvas.remove(); } catch (_) {} }, DUR + 450);
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.9.1 · ⛪ 3D 예배당 — Three.js 3D 예배당(실패 시 2D 캔버스 폴백) → v4.9.3b · 개신교 교회 예배당
     + 가상 조이스틱(터치·마우스 드래그 · PC WASD/방향키) + 전체화면
     + 🤖 AI 동료 개미 신도 NPC (자연스러운 산책·기도·말풍선)
     ══════════════════════════════════════════════════════════════════ */
  /* ── v4.9.6 · 고퀄리티 Web Audio 효과음 엔진 (0원 · 사용자 제스처 뒤에만 AudioContext 생성) ──
     공용 컨볼버 리버브(생성된 Impulse Response) + 배음/하모닉스 + 밴드패스/로우패스 필터 + ADSR 엔벨로프.
     🔊/🔇 음소거 토글(store('churchMuted') · chMuted()) 100% 연동 — 음소거 중에는 소리를 만들지 않는다. */
  let CH_AC = null, CH_MASTER = null, CH_DRY = null, CH_REV = null;
  function chAudio() {
    try {
      const C = window.AudioContext || window.webkitAudioContext;
      if (!C) return null;
      if (!CH_AC) {
        CH_AC = new C();
        CH_MASTER = CH_AC.createGain(); CH_MASTER.gain.value = 1; CH_MASTER.connect(CH_AC.destination);
        CH_DRY = CH_AC.createGain(); CH_DRY.gain.value = 1; CH_DRY.connect(CH_MASTER);
        /* 컨볼버 리버브 — 생성된 임펄스 응답(지수 감쇠 노이즈 2.4초 · 스테레오 · 살짝 어두운 잔향) */
        try {
          const sr = CH_AC.sampleRate, len = Math.floor(sr * 2.4);
          const ir = CH_AC.createBuffer(2, len, sr);
          for (let ch = 0; ch < 2; ch++) {
            const d = ir.getChannelData(ch);
            let lp = 0;
            for (let i = 0; i < len; i++) {
              const env = Math.pow(1 - i / len, 2.6);
              const n = Math.random() * 2 - 1;
              lp += (n - lp) * 0.35;
              d[i] = lp * env;
            }
          }
          CH_REV = CH_AC.createConvolver(); CH_REV.buffer = ir;
          const revOut = CH_AC.createGain(); revOut.gain.value = 0.6;
          CH_REV.connect(revOut); revOut.connect(CH_MASTER);
        } catch (_) { CH_REV = null; }
      }
      if (CH_AC.state === 'suspended') { try { CH_AC.resume(); } catch (_) {} }
      try { if (CH_MASTER && CH_MASTER.gain.value < 0.01 && !chMuted()) CH_MASTER.gain.value = 1; } catch (_) {}
      return CH_AC;
    } catch (_) { return null; }
  }
  function chMuted() { return store('churchMuted') === true; }
  function chStopAudio() {
    /* 음소거 — 마스터 버스 페이드아웃 후 컨텍스트 정지(다음 클릭 때 chAudio 가 다시 깨운다) */
    try {
      if (CH_AC && CH_MASTER) {
        const t = CH_AC.currentTime;
        CH_MASTER.gain.cancelScheduledValues(t);
        CH_MASTER.gain.setTargetAtTime(0.0001, t, 0.035);
        setTimeout(() => {
          try { if (CH_AC && CH_AC.state === 'running' && chMuted()) CH_AC.suspend(); } catch (_) {}
          try { if (CH_MASTER) CH_MASTER.gain.value = chMuted() ? 0.0001 : 1; } catch (_) {}
        }, 280);
      }
    } catch (_) {}
  }
  /* 효과음 출력 버스 — 드라이 + 선택적 리버브 센드 */
  function spFxOut(ac, rev) {
    const inp = ac.createGain(); inp.gain.value = 1;
    if (CH_DRY) inp.connect(CH_DRY); else inp.connect(ac.destination);
    if (CH_REV && rev) { const send = ac.createGain(); send.gain.value = rev; inp.connect(send); send.connect(CH_REV); }
    return inp;
  }
  function spFxReady() { if (chMuted()) return null; return chAudio(); }
  /* 배음 1개 — 필터(밴드패스/로우패스) · 슬라이드 · 비브라토 · ADSR 엔벨로프 */
  function spFxTone(ac, out, o) {
    try {
      const t0 = (o.at === undefined ? ac.currentTime : o.at) + (o.delay || 0.005);
      const dur = Math.max(0.03, o.dur || 0.3);
      const a = Math.min(o.a === undefined ? 0.01 : o.a, dur * 0.85);
      const osc = ac.createOscillator(); osc.type = o.type || 'sine';
      osc.frequency.setValueAtTime(Math.max(20, o.freq), t0);
      if (o.slideTo) { try { osc.frequency.exponentialRampToValueAtTime(Math.max(20, o.slideTo), t0 + dur); } catch (_) {} }
      if (o.detune) osc.detune.value = o.detune;
      if (o.vib) {
        const lfo = ac.createOscillator(); lfo.frequency.value = o.vib.rate || 5;
        const lg = ac.createGain(); lg.gain.value = o.vib.depth || 2;
        lfo.connect(lg); lg.connect(osc.frequency); lfo.start(t0); lfo.stop(t0 + dur + 0.12);
      }
      const g = ac.createGain();
      const peak = Math.max(0.0002, o.gain === undefined ? 0.1 : o.gain);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(peak, t0 + Math.max(0.004, a));
      if (o.hold) g.gain.setValueAtTime(peak, t0 + a + o.hold);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      if (o.filt) {
        const f = ac.createBiquadFilter(); f.type = o.filt.type || 'bandpass';
        f.frequency.setValueAtTime(o.filt.freq || 800, t0);
        if (o.filt.to) { try { f.frequency.exponentialRampToValueAtTime(o.filt.to, t0 + dur); } catch (_) {} }
        f.Q.value = o.filt.q === undefined ? 1 : o.filt.q;
        osc.connect(f); f.connect(g);
      } else osc.connect(g);
      g.connect(out);
      osc.start(t0); osc.stop(t0 + dur + 0.1);
    } catch (_) {}
  }
  /* 노이즈 버스트 — 필터 스윕 + 엔벨로프 (타격·호로록·숨소리·글라스 어택) */
  function spFxNoise(ac, out, o) {
    try {
      const t0 = (o.at === undefined ? ac.currentTime : o.at) + (o.delay || 0.005);
      const dur = Math.max(0.03, o.dur || 0.1), a = Math.min(o.a === undefined ? 0.006 : o.a, dur * 0.8);
      const len = dur + 0.08;
      const buf = ac.createBuffer(1, Math.floor(ac.sampleRate * len), ac.sampleRate);
      const d = buf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      const src = ac.createBufferSource(); src.buffer = buf;
      const f = ac.createBiquadFilter(); f.type = o.type || 'bandpass';
      f.frequency.setValueAtTime(o.freq || 1000, t0);
      if (o.to) { try { f.frequency.exponentialRampToValueAtTime(o.to, t0 + dur); } catch (_) {} }
      f.Q.value = o.q === undefined ? 1 : o.q;
      const g = ac.createGain();
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(Math.max(0.0002, o.gain === undefined ? 0.1 : o.gain), t0 + Math.max(0.003, a));
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      src.connect(f); f.connect(g); g.connect(out);
      src.start(t0); src.stop(t0 + len);
    } catch (_) {}
  }
  /* 🔔 종소리 — 비화성 배음(0.5·1·2·2.76·4.07·5.4배) + 디튠 + 어택 노이즈 + 긴 리버브 */
  function spFxBellTone(base, o) {
    const ac = spFxReady(); if (!ac) return false;
    const p = o || {};
    const out = spFxOut(ac, p.rev === undefined ? 0.75 : p.rev);
    const gain = p.gain === undefined ? 1 : p.gain;
    const parts = p.parts || [[0.5, 0.14, 4.6], [1, 0.32, 3.6], [2.0, 0.19, 2.8], [2.76, 0.12, 2.1], [4.07, 0.08, 1.6], [5.4, 0.05, 1.2]];
    const dur = p.dur || 4.2;
    parts.forEach(([r, a, d], i) => {
      spFxTone(ac, out, { freq: base * r, type: 'sine', gain: a * gain, a: 0.006, dur: Math.min(d, dur) + i * 0.05, detune: i % 2 ? 4 : -3, delay: 0.008 + i * 0.004 });
    });
    spFxNoise(ac, out, { freq: 3200, type: 'bandpass', q: 1.2, gain: 0.045 * gain, a: 0.004, dur: 0.09, delay: 0.006 });
    return true;
  }
  /* 🕊️ 성령강림 — 따뜻한 파이프오르간 화음 + 천상 쉼머 패드 (~5.4초) */
  function chPlayOrgan() {
    const ac = spFxReady(); if (!ac) return false;
    try {
      const out = spFxOut(ac, 0.62);
      const freqs = [130.81, 196.00, 261.63, 329.63, 392.00, 523.25];
      freqs.forEach((f, i) => {
        [[1, 0.2, 'sine'], [2, 0.085, 'triangle'], [3, 0.028, 'sine']].forEach(([mult, amp, type]) => {
          spFxTone(ac, out, {
            freq: f * mult, type, gain: amp / (1 + i * 0.35), a: 0.55 + i * 0.05, hold: 2.0, dur: 5.4,
            delay: 0.03 + i * 0.04, vib: mult === 1 ? { rate: 4.2 + i * 0.33, depth: 1.4 } : { rate: 4.2, depth: 2.4 },
            filt: { type: 'lowpass', freq: 2600, q: 0.5 },
          });
        });
      });
      /* 천상 쉼머 패드 — 높은 배음이 반짝이며 차례로 떠오름 */
      [1046.5, 1318.5, 1568.0, 2093.0].forEach((f, i) => {
        spFxTone(ac, out, { freq: f, type: 'sine', gain: 0.032, a: 1.3, hold: 0.5, dur: 4.6, delay: 0.9 + i * 0.42, vib: { rate: 5.5, depth: 3.5 } });
      });
      return true;
    } catch (_) { return false; }
  }
  /* 🔔 아멘 종 — 다중 배음 + 긴 리버브 종소리 */
  function chPlayBell() {
    return spFxBellTone(523.25, { rev: 0.82, gain: 1.0, dur: 4.6 });
  }
  /* 🎵 찬양 — 따뜻한 피아노/패드 화음 아르페지오 */
  function spFxWorship() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    [261.63, 329.63, 392.00, 523.25, 659.25, 783.99, 659.25, 523.25].forEach((f, i) => {
      spFxTone(ac, out, { freq: f, type: 'triangle', gain: 0.11, a: 0.012, hold: 0.06, dur: 1.15, delay: 0.02 + i * 0.17, filt: { type: 'lowpass', freq: 2400, q: 0.4 } });
      spFxTone(ac, out, { freq: f * 2, type: 'sine', gain: 0.035, a: 0.01, dur: 0.8, delay: 0.02 + i * 0.17 });
    });
    [130.81, 196.00, 261.63].forEach((f) => spFxTone(ac, out, { freq: f, type: 'sine', gain: 0.05, a: 0.7, hold: 0.8, dur: 2.8, delay: 0.05, vib: { rate: 4.6, depth: 1.2 } }));
    return true;
  }
  /* 🙌 할렐루야 — 밝은 메이저 팡파르 화음 */
  function spFxFanfare() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.5);
    [[523.25, 0.0], [659.25, 0.12], [783.99, 0.24], [1046.5, 0.36]].forEach(([f, d]) => {
      spFxTone(ac, out, { freq: f, type: 'sawtooth', gain: 0.06, a: 0.015, hold: 0.09, dur: 0.75, delay: 0.02 + d, filt: { type: 'lowpass', freq: 2400, q: 0.8 } });
      spFxTone(ac, out, { freq: f, type: 'triangle', gain: 0.09, a: 0.015, dur: 0.8, delay: 0.02 + d });
    });
    [523.25, 659.25, 783.99, 1046.5].forEach((f) => spFxTone(ac, out, { freq: f * 0.5, type: 'triangle', gain: 0.05, a: 0.04, hold: 0.2, dur: 1.3, delay: 0.4 }));
    return true;
  }
  /* 🙏 무릎 / 🪑 의자 — 부드러운 톡·착석음 */
  function spFxSoftThud(freq, gain) {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.18);
    const f = freq || 110, g0 = gain || 0.1;
    spFxTone(ac, out, { freq: f, type: 'sine', gain: g0, a: 0.008, dur: 0.24, slideTo: f * 0.62 });
    spFxNoise(ac, out, { freq: 420, type: 'lowpass', q: 0.8, gain: g0 * 0.5, a: 0.006, dur: 0.12 });
    return true;
  }
  /* 🪵 목탁 — 밴드패스 공명 필터 + 나무 타격 어택 + 잔향 */
  function spMoktakSound() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.34);
    spFxNoise(ac, out, { freq: 1320, type: 'bandpass', q: 2.6, gain: 0.22, a: 0.003, dur: 0.075 });
    spFxNoise(ac, out, { freq: 640, type: 'bandpass', q: 3.2, gain: 0.12, a: 0.004, dur: 0.12, delay: 0.006 });
    spFxTone(ac, out, { freq: 196, type: 'triangle', gain: 0.16, a: 0.006, dur: 0.55, slideTo: 150, filt: { type: 'bandpass', freq: 420, q: 5.0 } });
    spFxTone(ac, out, { freq: 392, type: 'sine', gain: 0.05, a: 0.006, dur: 0.34, delay: 0.004 });
    spFxTone(ac, out, { freq: 262, type: 'triangle', gain: 0.05, a: 0.005, dur: 0.18, slideTo: 210, delay: 0.11, filt: { type: 'bandpass', freq: 560, q: 4.0 } });
    return true;
  }
  /* 🪷 연등 — 맑은 싱잉볼/범종 울림 */
  function spLanternChime() {
    return spFxBellTone(784, { rev: 0.85, gain: 0.75, dur: 3.0, parts: [[1, 0.16, 2.8], [2.0, 0.11, 2.2], [2.76, 0.07, 1.7], [4.07, 0.04, 1.2], [5.4, 0.025, 0.9]] });
  }
  /* 🙏 108배 — 차분한 목탁/경쇠 1타 */
  function spTpBowSound() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.4);
    spFxNoise(ac, out, { freq: 900, type: 'bandpass', q: 2.2, gain: 0.08, a: 0.004, dur: 0.08 });
    spFxTone(ac, out, { freq: 293.66, type: 'triangle', gain: 0.1, a: 0.005, dur: 0.42, slideTo: 230, filt: { type: 'bandpass', freq: 520, q: 4.2 } });
    spFxTone(ac, out, { freq: 1174.66, type: 'sine', gain: 0.05, a: 0.004, dur: 1.1, delay: 0.01 });
    spFxTone(ac, out, { freq: 1760, type: 'sine', gain: 0.025, a: 0.004, dur: 0.8, delay: 0.02 });
    return true;
  }
  /* 🧘 좌선 — 깊은 명상 옴 + 낮은 싱잉볼 */
  function spTpMeditate(on) {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.6);
    if (on) {
      spFxTone(ac, out, { freq: 130.81, type: 'sine', gain: 0.12, a: 0.35, hold: 0.7, dur: 2.6, slideTo: 123.47, vib: { rate: 4.0, depth: 1.8 } });
      spFxTone(ac, out, { freq: 196.0, type: 'sine', gain: 0.06, a: 0.5, hold: 0.6, dur: 2.4, delay: 0.1 });
      spFxTone(ac, out, { freq: 392.0, type: 'sine', gain: 0.03, a: 0.6, dur: 2.0, delay: 0.2 });
      spFxBellTone(262, { rev: 0.8, gain: 0.45, dur: 3.2, parts: [[1, 0.1, 3.0], [2.0, 0.06, 2.2], [3.0, 0.03, 1.6]] });
    } else {
      spFxTone(ac, out, { freq: 440, type: 'sine', gain: 0.04, a: 0.02, dur: 0.7, slideTo: 392 });
      spFxTone(ac, out, { freq: 660, type: 'sine', gain: 0.025, a: 0.02, dur: 0.6, slideTo: 587, delay: 0.08 });
    }
    return true;
  }
  /* 📈 풀매수! — 경쾌한 상승 체결 띠링~ 화음 */
  function spFxBuy() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.4);
    [523.25, 659.25, 783.99, 1046.5, 1318.5].forEach((f, i) => {
      spFxTone(ac, out, { freq: f, type: 'triangle', gain: 0.11, a: 0.008, hold: 0.05, dur: 0.5, delay: 0.02 + i * 0.055 });
      spFxTone(ac, out, { freq: f * 2, type: 'sine', gain: 0.04, a: 0.006, dur: 0.4, delay: 0.02 + i * 0.055 });
    });
    [0, 0.07, 0.14].forEach((d) => spFxNoise(ac, out, { freq: 4200, type: 'bandpass', q: 2.5, gain: 0.06, a: 0.004, dur: 0.05, delay: 0.02 + d }));
    spFxTone(ac, out, { freq: 2093, type: 'sine', gain: 0.04, a: 0.01, dur: 0.9, delay: 0.3 });
    return true;
  }
  /* 📉 손절! — 유쾌한 하강 슬라이드 */
  function spFxSell() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.35);
    spFxTone(ac, out, { freq: 587.33, type: 'triangle', gain: 0.12, a: 0.012, hold: 0.06, dur: 0.85, slideTo: 146.83, filt: { type: 'lowpass', freq: 2200, q: 1.2 } });
    spFxTone(ac, out, { freq: 293.66, type: 'square', gain: 0.035, a: 0.012, dur: 0.85, slideTo: 73.4, filt: { type: 'lowpass', freq: 700, q: 0.7 } });
    spFxTone(ac, out, { freq: 196, type: 'sine', gain: 0.1, a: 0.02, dur: 0.4, delay: 0.55, slideTo: 130 });
    return true;
  }
  /* 🍜 라면 — 보글보글 + 호로록 필터 스윕 */
  function spFxRamen() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.25);
    [0, 0.42].forEach((d) => spFxNoise(ac, out, { freq: 520, to: 1900, type: 'bandpass', q: 3.4, gain: 0.12, a: 0.05, dur: 0.34, delay: 0.05 + d }));
    for (let i = 0; i < 5; i++) {
      const f = 160 + i * 22;
      spFxTone(ac, out, { freq: f, type: 'sine', gain: 0.05, a: 0.02, dur: 0.14, slideTo: f * 1.6, delay: 0.05 + i * 0.11 });
    }
    return true;
  }
  /* ☕ 커피 — 따뜻한 컵 놓기 + 마시기 */
  function spFxCoffee() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.3);
    spFxNoise(ac, out, { freq: 1400, type: 'bandpass', q: 2.0, gain: 0.09, a: 0.004, dur: 0.07 });
    spFxTone(ac, out, { freq: 320, type: 'triangle', gain: 0.08, a: 0.006, dur: 0.22, slideTo: 210 });
    spFxNoise(ac, out, { freq: 780, to: 520, type: 'bandpass', q: 2.4, gain: 0.06, a: 0.12, dur: 0.55, delay: 0.18 });
    spFxTone(ac, out, { freq: 392, type: 'sine', gain: 0.035, a: 0.08, dur: 0.5, delay: 0.22 });
    return true;
  }
  /* 😴 잠자기 — 잔잔한 자장가 2음 */
  function spFxSleep() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    [[392.0, 0], [329.63, 0.38], [261.63, 0.92], [329.63, 1.5]].forEach(([f, d]) => {
      spFxTone(ac, out, { freq: f, type: 'sine', gain: 0.09, a: 0.05, hold: 0.12, dur: 1.25, delay: 0.03 + d });
      spFxTone(ac, out, { freq: f * 2, type: 'sine', gain: 0.025, a: 0.06, dur: 0.9, delay: 0.03 + d });
    });
    spFxNoise(ac, out, { freq: 500, type: 'lowpass', q: 0.5, gain: 0.02, a: 0.5, dur: 1.6 });
    return true;
  }
  /* 🍻 한잔하기 — 유리잔 부딪히는 맑은 '쨍~!' 건배음 */
  function spFxClink() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    [[2093, 1.3, 0.09], [2637, 1.0, 0.07], [3136, 0.8, 0.05], [4186, 0.55, 0.035], [5274, 0.35, 0.02]].forEach(([f, d, a], i) => {
      spFxTone(ac, out, { freq: f, type: 'sine', gain: a, a: 0.003, dur: d, delay: 0.004 + i * 0.003, detune: i % 2 ? 6 : -5 });
    });
    spFxNoise(ac, out, { freq: 5200, type: 'bandpass', q: 2.2, gain: 0.07, a: 0.002, dur: 0.045 });
    spFxTone(ac, out, { freq: 1046.5, type: 'sine', gain: 0.05, a: 0.006, dur: 0.55, delay: 0.01 });
    return true;
  }
  /* 🌉 난간 서보기 — 짧은 알림 삐용 → 천사+동자승 맑은 하프 아르페지오 */
  function spFxRail() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    spFxTone(ac, out, { freq: 880, type: 'triangle', gain: 0.07, a: 0.01, dur: 0.16, delay: 0.02 });
    spFxTone(ac, out, { freq: 1318.5, type: 'triangle', gain: 0.06, a: 0.01, dur: 0.22, delay: 0.16 });
    [523.25, 659.25, 783.99, 1046.5, 1318.5, 1568.0, 2093.0].forEach((f, i) => {
      spFxTone(ac, out, { freq: f, type: 'triangle', gain: 0.085, a: 0.008, hold: 0.03, dur: 1.0, delay: 0.62 + i * 0.085 });
      spFxTone(ac, out, { freq: f * 2, type: 'sine', gain: 0.03, a: 0.008, dur: 0.7, delay: 0.62 + i * 0.085 });
    });
    spFxNoise(ac, out, { freq: 900, to: 3200, type: 'bandpass', q: 1.2, gain: 0.03, a: 0.25, dur: 0.7, delay: 0.5 });
    return true;
  }
  /* 🌡️ 물 온도 확인 — 물방울 퐁~ */
  function spFxDrip() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.5);
    spFxTone(ac, out, { freq: 520, type: 'sine', gain: 0.12, a: 0.006, dur: 0.2, slideTo: 1180, delay: 0.02 });
    spFxTone(ac, out, { freq: 1480, type: 'sine', gain: 0.05, a: 0.004, dur: 0.16, slideTo: 2100, delay: 0.2 });
    spFxTone(ac, out, { freq: 1660, type: 'sine', gain: 0.03, a: 0.004, dur: 0.22, delay: 0.24 });
    return true;
  }
  /* 💪 내일은 양전! — 힘찬 상승 팡파르 */
  function spFxUp() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.45);
    [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5].forEach((f, i) => {
      spFxTone(ac, out, { freq: f, type: 'triangle', gain: 0.1, a: 0.012, hold: 0.04, dur: 0.55, delay: 0.02 + i * 0.07 });
      spFxTone(ac, out, { freq: f, type: 'sawtooth', gain: 0.028, a: 0.012, dur: 0.4, delay: 0.02 + i * 0.07, filt: { type: 'lowpass', freq: 2000, q: 0.7 } });
    });
    [523.25, 659.25, 783.99, 1046.5].forEach((f) => spFxTone(ac, out, { freq: f, type: 'triangle', gain: 0.06, a: 0.03, hold: 0.25, dur: 1.1, delay: 0.5 }));
    return true;
  }
  /* ══════════ v4.10.1 · 추가 Web Audio 효과음 (예배당 촛불·오르간 / 법당 향·싱잉볼 / 한강 자판기·종이배·불꽃 / 화성 로켓·트로피) ══════════ */
  function spFxCandle() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.38);
    spFxNoise(ac, out, { freq: 2800, type: 'bandpass', q: 1.4, gain: 0.08, a: 0.004, dur: 0.07 });
    spFxNoise(ac, out, { freq: 600, to: 1500, type: 'bandpass', q: 1.0, gain: 0.055, a: 0.05, dur: 0.34, delay: 0.07 });
    [523.25, 659.25, 783.99].forEach((f, i) => spFxTone(ac, out, { freq: f, type: 'sine', gain: 0.03, a: 0.09, dur: 0.95, delay: 0.2 + i * 0.08 }));
    return true;
  }
  function spFxOrgan() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.66);
    const chord = [130.81, 164.81, 196.00, 261.63, 329.63, 392.00, 523.25];
    chord.forEach((f, i) => {
      [[1, 0.13, 'sine'], [2, 0.055, 'triangle'], [3, 0.022, 'sine']].forEach(([m, amp, type]) => spFxTone(ac, out, {
        freq: f * m, type, gain: amp / (1 + i * 0.22), a: 0.16 + i * 0.025, hold: 1.0, dur: 2.8 + i * 0.12,
        delay: 0.02 + i * 0.05, vib: { rate: 4.3 + i * 0.2, depth: 1.4 }, filt: { type: 'lowpass', freq: 2500, q: 0.5 },
      }));
    });
    [1046.5, 1318.5, 1568.0, 2093.0].forEach((f, i) => spFxTone(ac, out, { freq: f, type: 'sine', gain: 0.028, a: 0.8, dur: 2.2, delay: 0.55 + i * 0.3, vib: { rate: 5.2, depth: 3.2 } }));
    return true;
  }
  function spFxIncense() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.5);
    spFxNoise(ac, out, { freq: 420, to: 1100, type: 'bandpass', q: 0.8, gain: 0.06, a: 0.22, dur: 1.1 });
    spFxTone(ac, out, { freq: 293.66, type: 'sine', gain: 0.045, a: 0.2, dur: 1.5, delay: 0.1 });
    spFxTone(ac, out, { freq: 440, type: 'sine', gain: 0.03, a: 0.3, dur: 1.4, delay: 0.25 });
    return true;
  }
  function spFxSingingBowl() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.92);
    [[196, 0.22, 4.8], [392, 0.1, 4.0], [533.1, 0.055, 3.4], [803.6, 0.03, 2.6], [1076, 0.018, 2.0]].forEach(([f, g2, d], i) => {
      spFxTone(ac, out, { freq: f, type: 'sine', gain: g2, a: 0.02, hold: 0.7, dur: d, detune: i % 2 ? 4 : -3, vib: { rate: 0.8 + i * 0.25, depth: 1.8 }, delay: 0.01 + i * 0.006 });
    });
    spFxNoise(ac, out, { freq: 2400, type: 'bandpass', q: 1.5, gain: 0.03, a: 0.02, dur: 0.12 });
    return true;
  }
  function spFxVending() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.3);
    spFxNoise(ac, out, { freq: 900, type: 'bandpass', q: 2.0, gain: 0.1, a: 0.004, dur: 0.06 });
    spFxTone(ac, out, { freq: 1568, type: 'triangle', gain: 0.06, a: 0.003, dur: 0.14, delay: 0.05 });
    spFxTone(ac, out, { freq: 1174, type: 'triangle', gain: 0.05, a: 0.003, dur: 0.16, delay: 0.13 });
    spFxNoise(ac, out, { freq: 420, to: 700, type: 'lowpass', q: 0.9, gain: 0.05, a: 0.08, dur: 0.5, delay: 0.3 });
    spFxTone(ac, out, { freq: 220, type: 'triangle', gain: 0.1, a: 0.006, dur: 0.22, slideTo: 150, delay: 0.85 });
    spFxNoise(ac, out, { freq: 1800, type: 'bandpass', q: 2.4, gain: 0.09, a: 0.003, dur: 0.09, delay: 0.9 });
    spFxTone(ac, out, { freq: 2637, type: 'sine', gain: 0.04, a: 0.004, dur: 0.35, delay: 0.94 });
    return true;
  }
  function spFxBoat() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    spFxNoise(ac, out, { freq: 800, to: 400, type: 'bandpass', q: 1.6, gain: 0.06, a: 0.02, dur: 0.22 });
    spFxTone(ac, out, { freq: 520, type: 'sine', gain: 0.09, a: 0.005, dur: 0.22, slideTo: 1040, delay: 0.04 });
    [659.25, 783.99, 987.77, 1318.5].forEach((f, i) => spFxTone(ac, out, { freq: f, type: 'sine', gain: 0.045, a: 0.02, dur: 1.4, delay: 0.35 + i * 0.11 }));
    return true;
  }
  function spFxFirework() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    spFxTone(ac, out, { freq: 480, type: 'sine', gain: 0.05, a: 0.06, dur: 0.55, slideTo: 1500, delay: 0.02 });
    spFxNoise(ac, out, { freq: 900, to: 160, type: 'lowpass', q: 0.7, gain: 0.26, a: 0.006, dur: 0.55, delay: 0.6 });
    spFxTone(ac, out, { freq: 90, type: 'sine', gain: 0.22, a: 0.006, dur: 0.5, slideTo: 45, delay: 0.6 });
    for (let i = 0; i < 8; i++) spFxNoise(ac, out, { freq: 2200 + (i % 3) * 900, type: 'bandpass', q: 2.0, gain: 0.05, a: 0.003, dur: 0.07, delay: 0.85 + i * 0.075 });
    return true;
  }
  function spFxRocketGo() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    spFxNoise(ac, out, { freq: 140, to: 640, type: 'lowpass', q: 0.6, gain: 0.24, a: 0.35, dur: 2.6, delay: 0.02 });
    spFxTone(ac, out, { freq: 55, type: 'sawtooth', gain: 0.18, a: 0.4, dur: 2.8, slideTo: 130, filt: { type: 'lowpass', freq: 420, q: 0.8 }, delay: 0.02 });
    spFxTone(ac, out, { freq: 110, type: 'sine', gain: 0.1, a: 0.5, dur: 2.4, slideTo: 220, delay: 0.1 });
    spFxNoise(ac, out, { freq: 3200, type: 'bandpass', q: 1.0, gain: 0.035, a: 0.6, dur: 2.4, delay: 0.3 });
    return true;
  }
  function spFxCrash() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.4);
    spFxTone(ac, out, { freq: 392, type: 'triangle', gain: 0.11, a: 0.02, dur: 1.2, slideTo: 98 });
    spFxNoise(ac, out, { freq: 320, to: 160, type: 'lowpass', q: 0.8, gain: 0.2, a: 0.004, dur: 0.5, delay: 1.15 });
    spFxTone(ac, out, { freq: 70, type: 'sine', gain: 0.18, a: 0.006, dur: 0.45, slideTo: 40, delay: 1.15 });
    return true;
  }
  function spFxTrophy() {
    const ac = spFxReady(); if (!ac) return false;
    const out = spFxOut(ac, 0.55);
    [659.25, 830.61, 987.77, 1318.5, 1661.2].forEach((f, i) => {
      spFxTone(ac, out, { freq: f, type: 'triangle', gain: 0.1, a: 0.01, hold: 0.05, dur: 0.6, delay: 0.02 + i * 0.075 });
      spFxTone(ac, out, { freq: f * 2, type: 'sine', gain: 0.035, a: 0.008, dur: 0.5, delay: 0.02 + i * 0.075 });
    });
    return true;
  }
  /* 🌧️ 빗소리 앰비언스 (날씨=비일 때 루프 · 음소거면 무음) */
  let SP_RAIN = null;
  function spRainAmbience(on) {
    if (!on) {
      if (SP_RAIN) {
        try { const a = SP_RAIN; a.g.gain.setTargetAtTime(0.0001, a.ac.currentTime, 0.12); a.src.stop(a.ac.currentTime + 0.55); } catch (_) {}
        SP_RAIN = null;
      }
      return false;
    }
    if (chMuted()) return false;
    const ac = chAudio(); if (!ac) return false;
    if (SP_RAIN) return true;
    try {
      const len = Math.floor(ac.sampleRate * 2.4);
      const buf = ac.createBuffer(1, len, ac.sampleRate);
      const d = buf.getChannelData(0);
      let lp = 0;
      for (let i = 0; i < len; i++) { const n = Math.random() * 2 - 1; lp += (n - lp) * 0.42; d[i] = lp; }
      const src = ac.createBufferSource(); src.buffer = buf; src.loop = true;
      const f = ac.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = 1450; f.Q.value = 0.55;
      const g2 = ac.createGain(); g2.gain.value = 0.0001;
      src.connect(f); f.connect(g2); g2.connect(CH_MASTER || ac.destination);
      src.start();
      g2.gain.setTargetAtTime(0.05, ac.currentTime, 0.4);
      SP_RAIN = { ac, src, g: g2, f };
      return true;
    } catch (_) { return false; }
  }
  /* 🌤️ v4.10.1 · 3D 공간 공통 실시간 날씨 리그 — 비(빗방울·어두운 톤) / 축제(불꽃놀이·골드 파티클) / 맑음 */
  function spWeatherRig(THREE, scene, opt) {
    const o = opt || {};
    const getMode = o.getMode || (function () { return 'clear'; });
    const glowT = sp3GlowTex(THREE);
    const bg0 = scene.background && scene.background.isColor ? scene.background.clone() : null;
    const fogCol0 = scene.fog && scene.fog.color ? scene.fog.color.clone() : null;
    const fogDen0 = scene.fog && scene.fog.density ? scene.fog.density : 0;
    const exp0 = o.exposure === undefined ? 1 : o.exposure;
    let cur = 'clear';
    let sd = 2026101;
    const rnd = function () { sd = (sd * 1103515245 + 12345) & 0x7fffffff; return sd / 0x7fffffff; };
    /* 빗방울 */
    const rBox = o.rainBox || { x0: -9, x1: 9, y0: 7, y1: 14, z0: -10, z1: 9 };
    const R_N = o.rainCount || 430;
    const rPos = new Float32Array(R_N * 3); const rSp = new Float32Array(R_N);
    for (let i = 0; i < R_N; i++) {
      rPos[i * 3] = rBox.x0 + rnd() * (rBox.x1 - rBox.x0);
      rPos[i * 3 + 1] = rBox.y0 + rnd() * (rBox.y1 - rBox.y0);
      rPos[i * 3 + 2] = rBox.z0 + rnd() * (rBox.z1 - rBox.z0);
      rSp[i] = 11 + rnd() * 9;
    }
    const rGeo = new THREE.BufferGeometry(); rGeo.setAttribute('position', new THREE.BufferAttribute(rPos, 3));
    const rainTex = sp3Tex(THREE, 8, 32, function (x) {
      const g = x.createLinearGradient(0, 0, 0, 32);
      g.addColorStop(0, 'rgba(190,220,255,0)'); g.addColorStop(0.5, 'rgba(210,232,255,.95)'); g.addColorStop(1, 'rgba(170,205,255,.15)');
      x.fillStyle = g; x.fillRect(2, 0, 4, 32);
    });
    const rMat = new THREE.PointsMaterial({ map: rainTex, color: 0xcfe2ff, size: 0.52, transparent: true, opacity: 0, depthWrite: false, sizeAttenuation: true });
    const rain = new THREE.Points(rGeo, rMat); rain.frustumCulled = false; rain.visible = false; scene.add(rain);
    /* 불꽃놀이·골드 파티클 */
    const F_N = o.fwCount || 440;
    const fPos = new Float32Array(F_N * 3); const fCol = new Float32Array(F_N * 3); const fVel = new Float32Array(F_N * 3);
    const fLife = new Float32Array(F_N); const fMax = new Float32Array(F_N);
    for (let i = 0; i < F_N; i++) fPos[i * 3 + 1] = -999;
    const fGeo = new THREE.BufferGeometry(); fGeo.setAttribute('position', new THREE.BufferAttribute(fPos, 3)); fGeo.setAttribute('color', new THREE.BufferAttribute(fCol, 3));
    const fMat = new THREE.PointsMaterial({ map: glowT, vertexColors: true, size: 0.5, transparent: true, opacity: 0.95, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
    const fw = new THREE.Points(fGeo, fMat); fw.frustumCulled = false; fw.visible = false; scene.add(fw);
    const PAL = [[1, 0.8, 0.36], [1, 0.42, 0.55], [0.5, 0.82, 1], [0.72, 0.5, 1], [0.5, 1, 0.76], [1, 0.95, 0.72]];
    let fCursor = 0;
    function burst(x, y, z, n, colIdx) {
      const n2 = n || 46;
      const col = PAL[colIdx === undefined ? Math.floor(Math.random() * PAL.length) : colIdx % PAL.length];
      for (let k = 0; k < n2; k++) {
        const i = fCursor; fCursor = (fCursor + 1) % F_N;
        const a = Math.random() * Math.PI * 2, b = Math.acos(Math.random() * 2 - 1), sp = 2.0 + Math.random() * 3.6;
        fPos[i * 3] = x; fPos[i * 3 + 1] = y; fPos[i * 3 + 2] = z;
        fVel[i * 3] = Math.sin(b) * Math.cos(a) * sp; fVel[i * 3 + 1] = Math.cos(b) * sp; fVel[i * 3 + 2] = Math.sin(b) * Math.sin(a) * sp;
        fCol[i * 3] = col[0]; fCol[i * 3 + 1] = col[1]; fCol[i * 3 + 2] = col[2];
        fMax[i] = 0.9 + Math.random() * 0.85; fLife[i] = fMax[i];
      }
    }
    let acc = 0, rainK = 0, festK = 0;
    const fb = o.fwBox || { x0: -5, x1: 5, y0: 5.5, y1: 9.5, z0: -8, z1: 2 };
    const api = {
      burst: burst,
      get mode() { return cur; },
      update: function (dt, t) {
        const mode = getMode() || 'clear';
        cur = mode;
        const rT = mode === 'rain' ? 1 : 0, fT = mode === 'festival' ? 1 : 0;
        rainK += (rT - rainK) * Math.min(1, dt * 2.4);
        festK += (fT - festK) * Math.min(1, dt * 2.4);
        if (bg0 && scene.background && scene.background.isColor) scene.background.copy(bg0).multiplyScalar(1 - 0.44 * rainK + 0.06 * festK);
        if (fogCol0 && scene.fog && scene.fog.color) {
          scene.fog.color.copy(fogCol0).multiplyScalar(1 - 0.4 * rainK);
          if (scene.fog.density && fogDen0) scene.fog.density = fogDen0 * (1 + 0.5 * rainK);
        }
        if (o.renderer) o.renderer.toneMappingExposure = exp0 * (1 - 0.27 * rainK + 0.08 * festK);
        rain.visible = rainK > 0.02;
        if (rain.visible) {
          for (let i = 0; i < R_N; i++) {
            let y = rPos[i * 3 + 1] - rSp[i] * dt * (1 + 0.3 * rainK);
            if (y < rBox.y0) { y = rBox.y1; rPos[i * 3] = rBox.x0 + Math.random() * (rBox.x1 - rBox.x0); rPos[i * 3 + 2] = rBox.z0 + Math.random() * (rBox.z1 - rBox.z0); }
            rPos[i * 3 + 1] = y; rPos[i * 3] -= dt * 1.6;
          }
          rGeo.attributes.position.needsUpdate = true;
          rMat.opacity = 0.66 * rainK;
        }
        fw.visible = festK > 0.02;
        if (fw.visible) {
          acc += dt;
          if (acc > 0.72) { acc = 0; burst(fb.x0 + Math.random() * (fb.x1 - fb.x0), fb.y0 + Math.random() * (fb.y1 - fb.y0), fb.z0 + Math.random() * (fb.z1 - fb.z0), 48); }
          for (let i = 0; i < F_N; i++) {
            if (fLife[i] <= 0) { fPos[i * 3 + 1] = -999; continue; }
            fLife[i] -= dt;
            fVel[i * 3 + 1] -= 3.2 * dt;
            fPos[i * 3] += fVel[i * 3] * dt; fPos[i * 3 + 1] += fVel[i * 3 + 1] * dt; fPos[i * 3 + 2] += fVel[i * 3 + 2] * dt;
          }
          fGeo.attributes.position.needsUpdate = true;
          fMat.opacity = 0.95 * festK;
          fMat.size = 0.42 + 0.12 * Math.sin(t * 5);
        }
        return mode;
      },
    };
    return api;
  }
  /* v4.9.4 · NPC 말풍선 — 진짜 사람처럼 짧고 담백한 한 마디 (예배당 전체에서 한 번에 한 명만) */
  /* v4.9.7 · 찐 개미 NPC 말풍선 — 점잖은 인사말 다 버리고 종토방 날것 톤 (한 번에 한 명만 · 12~25초) */
  const CH_SHORT_SAY = [
    '아 본전 오면 진짜 판다', '모니터 끄면 수익임', '세력 뭐하냐 일 안하고', '점심 제육 땡기네',
    '물 한번 더 타?', '아 손가락 묶어놔야지', '라면이나 먹자 ㅠ', '내일 상한가 꿈꿨다',
    '아멘인데 계좌는 파란불', '주님 이거 맞나요', '기관들 도망갔냐', '오늘도 손절 참았습니다',
    '이거 왜 들고 있지', '본전만 오면 성실히 살겠습니다', '치킨값 아깝다 진짜', '아까 팔걸',
    '외인들 밥 먹었어?', '상한가 한 번만', '손이 자꾸 매수 버튼으로', '누가 물량 던졌냐',
    '저 분 옆자리 앉고 싶다', '집중력 3초', '계좌가 내 일기장이야', '오늘도 멘탈 지켰다',
    '물타기 각인가', '주말이 제일 무서워', '매도 버튼 어디 있냐', '숨 고르고 다시 본다',
    '고점에서 샀지만 아멘', '내 손가락을 누가 잡아줘', '저놈들 또 파냐', '작두 탈 준비 됐다',
    '적금 깨야 하나', '아 몰라 존버한다', '기뻐하고 감사하자', '오늘 밥은 라면이다',
    '배고프다 뭐먹지', '아 월요일 오지마', '커피 3잔째', '잠이 안 온다', '누구 있음?',
  ];
  let THREE_PROMISE = null;
  function loadThreeOnce() {
    if (typeof window === 'undefined') return Promise.resolve(null);
    if (window.THREE && window.THREE.WebGLRenderer) return Promise.resolve(window.THREE);
    if (THREE_PROMISE) return THREE_PROMISE;
    THREE_PROMISE = new Promise((resolve) => {
      let done = false;
      const finish = (v) => { if (done) return; done = true; resolve(v || null); };
      try {
        const s = document.createElement('script');
        s.src = 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js';
        s.async = true;
        s.onload = () => finish(window.THREE && window.THREE.WebGLRenderer ? window.THREE : null);
        s.onerror = () => finish(null);
        document.head.appendChild(s);
        setTimeout(() => finish(window.THREE && window.THREE.WebGLRenderer ? window.THREE : null), 9000);
      } catch (_) { finish(null); }
    });
    return THREE_PROMISE;
  }
  function webglOk() {
    try {
      const c = document.createElement('canvas');
      return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl') || c.getContext('experimental-webgl')));
    } catch (_) { return false; }
  }

  /* 예배당 월드 좌표 — x 좌우(-6..6) · z 앞뒤(강단 -6.35 .. 입구 10.4) · y 높이 */
  const CH_BOUNDS = { xMin: -6.0, xMax: 6.0, zMin: -6.35, zMax: 10.4 };
  const CH_PRAY_ZONE = { x: 0, z: -5.55, r: 1.75 };
  const CH_PRAY_SPOT = { x: 0, z: -5.95 };
  /* v4.10.1 · 3D 황금 말씀 함 — 제당 왼쪽 단상 · 캐릭터가 서는 자리 */
  const CH_VBOX = { x: -3.05, z: -8.3, spotX: -2.9, spotZ: -5.95, faceX: -3.05, faceZ: -8.3 };
  const CH_PEW_ROWS = [-3.2, -1.0, 1.2, 3.4, 5.6];
  const CH_PEWS = [];
  CH_PEW_ROWS.forEach((z) => {
    CH_PEWS.push({ x0: -4.95, x1: -1.25, z0: z - 0.42, z1: z + 0.42 });
    CH_PEWS.push({ x0: 1.25, x1: 4.95, z0: z - 0.42, z1: z + 0.42 });
  });
  const CH_PEW_CX = 3.1, CH_PEW_W = 3.6;
  const CH_NPC_SPOTS = [{ x: -1.55, z: -5.85 }, { x: 0, z: -5.5 }, { x: 1.55, z: -5.85 }];
  /* v4.9.3b · 장의자 자리 — 2열 × 5줄 × 3좌석 = 30석 (내 캐릭터 앉기 + NPC 착석용) */
  const CH_SEATS = [];
  CH_PEW_ROWS.forEach((z, ri) => {
    [-1, 1].forEach((side) => {
      const cx = side * CH_PEW_CX;
      [-1.15, 0, 1.15].forEach((dx, k) => {
        CH_SEATS.push({
          id: ri + '-' + side + '-' + k, x: cx + dx, z: z - 0.06, zh: z,
          aisleX: side * 0.72, standZ: z, dir: 0,
        });
      });
    });
  });
  /* v4.9.3b · AI 동료 개미 5명 — 역할별 자연스러운 행동
     (강단 앞에 오래 머물기 · 장의자에 앉아 쉬기 · 천천히 걷다 오래 멈추기 · 할렐루야 찬양) */
  const CH_NPC_DEFS = [
    { nick: '손절못하는병걸림', outfit: 0x3f6fd8, sex: 'male', x0: -1.6, z0: -4.3, role: 'altar', state: 'pray', dir: Math.PI },
    { nick: '제육볶음전문가', outfit: 0x2f9e6e, sex: 'female', x0: 3.1, z0: 1.14, role: 'pew', state: 'sit', seat: '2-1-1' },
    { nick: '28478', outfit: 0xc2662e, sex: 'male', x0: 0, z0: 7.2, role: 'walker', state: 'walk', walkTo: { x: 0, z: 3.1 }, dir: Math.PI },
    { nick: 'Dhshsjdjs', outfit: 0x8a58cf, sex: 'male', x0: 1.5, z0: -4.3, role: 'prayer', state: 'idle', dir: Math.PI },
    { nick: '규ㅗ너런', outfit: 0xb83f60, sex: 'female', x0: 0, z0: 5.4, role: 'praiser', state: 'praise', dir: Math.PI },
  ];
  /* NPC 말풍선 폴백 — 기도 목록이 비었을 때 쓰는 기독교+개미 감성 기도 */
  const CH_FALLBACK_PRAYERS = [
    '아 본전 오면 진짜 판다', '모니터 끄면 수익임', '세력 뭐하냐 일 안하고',
    '라면이나 먹자 ㅠ', '내일 상한가 꿈꿨다', '주님 이거 맞나요',
    '기관들 도망갔냐', '오늘도 멘탈 지켰다', '아까 팔걸',
    '손이 자꾸 매수 버튼으로', '적금 깨야 하나', '계좌가 내 일기장이야',
  ];

  function chAngleDelta(to, from) {
    let d = (to - from) % (Math.PI * 2);
    if (d > Math.PI) d -= Math.PI * 2;
    if (d < -Math.PI) d += Math.PI * 2;
    return d;
  }
  /* 예배당 경계·장의자 충돌 검사 */
  function chCollides(x, z) {
    if (x < CH_BOUNDS.xMin || x > CH_BOUNDS.xMax || z < CH_BOUNDS.zMin || z > CH_BOUNDS.zMax) return true;
    const r = 0.3;
    for (let i = 0; i < CH_PEWS.length; i++) {
      const p = CH_PEWS[i];
      if (x > p.x0 - r && x < p.x1 + r && z > p.z0 - r && z < p.z1 + r) return true;
    }
    return false;
  }
  /* 중앙 통로를 거쳐 가는 2구간 경로 — NPC 가 장의자를 뚫고 지나가지 않게 */
  function chPath(from, to) {
    const pts = [];
    const fromAisle = Math.abs(from.x) < 0.95;
    const toAisle = Math.abs(to.x) < 0.95;
    if (!fromAisle) pts.push({ x: 0, z: from.z });
    if (!toAisle) pts.push({ x: 0, z: to.z });
    else if (!fromAisle) pts.push({ x: 0, z: to.z });
    pts.push({ x: to.x, z: to.z });
    return pts;
  }

  /* ── 2D 폴백용 간이 투영(Three.js 로드 실패 시) ─────────────────── */
  function chProj2D(x, y, z, w, h) {
    const depth = Math.max(0, Math.min(1.35, (z + 13) / 24));
    const scale = 0.55 + depth * 0.62;
    const px = w / 2 + x * (w / 16) * scale * 1.2;
    const floorY = h * 0.33 + depth * h * 0.55;
    const py = floorY - y * (h / 16) * scale;
    return { x: px, y: py, s: scale, visible: true };
  }
  function create2DView(canvas, W) {
    const ctx = canvas.getContext('2d');
    if (!ctx) return null;
    const D = { w: 320, h: 240 };
    let dpr = 1;
    /* v4.9.3b · 따뜻한 개신교 예배당 팔레트 (원색 스테인드글라스/장미창 제거) */
    const WARM = ['#fff3d4', '#ffe6ae', '#f7d288', '#ffdda0', '#fff7e6'];
    function P(x, y, z) { return chProj2D(x, y, z, D.w, D.h); }
    function quad(a, b, c, d, fill) {
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.lineTo(c.x, c.y); ctx.lineTo(d.x, d.y); ctx.closePath();
      ctx.fillStyle = fill; ctx.fill();
    }
    function rectProj(x0, y0, z0, x1, y1, z1, fill) {
      const a = P(x0, y0, z0), b = P(x1, y0, z0), c = P(x1, y1, z1), d = P(x0, y1, z1);
      quad(a, b, c, d, fill);
    }
    function box2(x0, x1, y0, y1, zf, zb, cFront, cTop) {
      /* zf = 가까운 면, zb = 먼 면 */
      quad(P(x0, y0, zf), P(x1, y0, zf), P(x1, y1, zf), P(x0, y1, zf), cFront);
      quad(P(x0, y1, zf), P(x1, y1, zf), P(x1, y1, zb), P(x0, y1, zb), cTop);
    }
    function drawChar(c, outfit, isMe) {
      const k = Math.max(0, Math.min(1, c.pray || 0)), kk = k * k * (3 - 2 * k);
      const s = Math.max(0, Math.min(1, c.sit || 0)), ss = s * s * (3 - 2 * s);
      const pr = Math.max(0, Math.min(1, c.praise || 0)), pp = pr * pr * (3 - 2 * pr);
      const sg0 = Math.max(0, Math.min(1, c.sing || 0)), sg = sg0 * sg0 * (3 - 2 * sg0);
      const t = W.time, ph = c.ph || 0;
      const base = P(c.x, 0, c.z), u = (D.w / 16) * base.s;
      const moving = !!c.moving && kk < 0.1 && ss < 0.1 && pp < 0.1 && sg < 0.1;
      const sw = moving ? Math.sin(c.walk) * 0.55 : 0;
      /* v4.9.3b · 가만히 서 있는 캐릭터도 숨쉬는 느낌 */
      const idleAmt = 1 - Math.min(1, kk + pp * 0.7 + ss * 0.5 + sg * 0.7 + (moving ? 1 : 0));
      const breath = Math.sin(t * 1.6 + ph) * 0.014 * u * idleAmt;
      const bob = (moving ? Math.abs(Math.sin(c.walk)) * 0.05 * u : 0) + breath;
      const hgt = (1.72 - 0.55 * kk - 0.38 * ss) * u;
      const bx = base.x + Math.sin(t * 2.6 + ph) * u * 0.09 * sg, by = base.y - bob - Math.abs(Math.sin(t * 4.2 + ph)) * u * 0.05 * sg - ss * u * 0.22;
      if (isMe) {
        ctx.save(); ctx.strokeStyle = 'rgba(255,214,130,.85)'; ctx.lineWidth = Math.max(1.5, u * 0.06);
        ctx.shadowColor = 'rgba(255,200,90,.9)'; ctx.shadowBlur = 10;
        ctx.beginPath(); ctx.ellipse(base.x, base.y, u * 0.62 * (1 - ss * 0.25), u * 0.2, 0, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
      }
      /* 다리 */
      ctx.strokeStyle = '#3a2616'; ctx.lineWidth = Math.max(1.6, u * 0.12); ctx.lineCap = 'round';
      const legLen = u * (0.38 - 0.2 * kk);
      const lx = Math.sin(sw) * u * 0.22 * (1 - kk), rx2 = -lx;
      const legY = by - legLen * 0.15;
      if (ss > 0.5) {
        /* 앉은 자세 — 무릎 굽혀 앞으로 */
        ctx.beginPath(); ctx.moveTo(bx - u * 0.15, legY); ctx.lineTo(bx - u * 0.15, legY + u * 0.04); ctx.lineTo(bx - u * 0.15 + u * 0.32, legY + u * 0.04); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + u * 0.15, legY); ctx.lineTo(bx + u * 0.15, legY + u * 0.04); ctx.lineTo(bx + u * 0.15 + u * 0.32, legY + u * 0.04); ctx.stroke();
      } else {
        ctx.beginPath(); ctx.moveTo(bx - u * 0.15, legY); ctx.lineTo(bx - u * 0.15 + (kk > 0.5 ? -u * 0.26 : lx), by); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + u * 0.15, legY); ctx.lineTo(bx + u * 0.15 + (kk > 0.5 ? u * 0.26 : rx2), by); ctx.stroke();
      }
      /* 몸통 */
      const bodyH = u * 0.62 * (1 - 0.18 * kk) * (1 - 0.10 * ss);
      const bodyW = u * 0.62;
      const bodyTop = by - bodyH - u * 0.34;
      ctx.fillStyle = '#' + ('000000' + outfit.toString(16)).slice(-6);
      ctx.beginPath();
      const r = bodyW * 0.36;
      ctx.moveTo(bx - bodyW / 2 + r, bodyTop);
      ctx.lineTo(bx + bodyW / 2 - r, bodyTop);
      ctx.quadraticCurveTo(bx + bodyW / 2, bodyTop, bx + bodyW / 2, bodyTop + r);
      ctx.lineTo(bx + bodyW / 2, by - legLen * 0.15 - 0);
      ctx.lineTo(bx - bodyW / 2, by - legLen * 0.15);
      ctx.lineTo(bx - bodyW / 2, bodyTop + r);
      ctx.quadraticCurveTo(bx - bodyW / 2, bodyTop, bx - bodyW / 2 + r, bodyTop);
      ctx.fill();
      /* 팔 */
      ctx.strokeStyle = '#' + ('000000' + outfit.toString(16)).slice(-6); ctx.lineWidth = Math.max(1.6, u * 0.13);
      const singWave = Math.sin(t * 4.2 + ph);
      if (sg > 0.4) {
        /* v4.9.4 · 🎵 찬양 — 리듬 타며 양팔 번갈아 흔들기 */
        const shY = bodyTop + u * 0.16;
        ctx.beginPath(); ctx.moveTo(bx - u * 0.3, shY); ctx.lineTo(bx - u * 0.52, bodyTop - u * (0.26 + 0.34 * singWave) * sg); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + u * 0.3, shY); ctx.lineTo(bx + u * 0.52, bodyTop - u * (0.26 - 0.34 * singWave) * sg); ctx.stroke();
      } else if (pp > 0.4) {
        /* 🙌 할렐루야 — 양팔 높이 들어 좌우로 살짝 흔들기 */
        const sway = Math.sin(t * 3.2 + ph) * u * 0.10 * pp;
        const shY = bodyTop + u * 0.16;
        ctx.beginPath(); ctx.moveTo(bx - u * 0.3, shY); ctx.lineTo(bx - u * 0.5 + sway, bodyTop - u * 0.55); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + u * 0.3, shY); ctx.lineTo(bx + u * 0.5 + sway, bodyTop - u * 0.55); ctx.stroke();
      } else if (kk > 0.4) {
        /* 🙏 무릎 꿇고 두 손 모으기 */
        ctx.beginPath(); ctx.moveTo(bx - u * 0.3, bodyTop + u * 0.16); ctx.lineTo(bx, bodyTop + u * 0.34); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + u * 0.3, bodyTop + u * 0.16); ctx.lineTo(bx, bodyTop + u * 0.34); ctx.stroke();
      } else if (ss > 0.4) {
        /* 🪑 앉아서 무릎 위에 손 */
        ctx.beginPath(); ctx.moveTo(bx - u * 0.3, bodyTop + u * 0.16); ctx.lineTo(bx - u * 0.24, bodyTop + u * 0.5); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + u * 0.3, bodyTop + u * 0.16); ctx.lineTo(bx + u * 0.24, bodyTop + u * 0.5); ctx.stroke();
      } else {
        ctx.beginPath(); ctx.moveTo(bx - u * 0.3, bodyTop + u * 0.14); ctx.lineTo(bx - u * 0.42 - sw * u * 0.2, bodyTop + u * 0.5); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + u * 0.3, bodyTop + u * 0.14); ctx.lineTo(bx + u * 0.42 + sw * u * 0.2, bodyTop + u * 0.5); ctx.stroke();
      }
      /* 머리 */
      const hr = u * 0.3;
      const hy = bodyTop - hr * 0.8 + kk * u * 0.12 - pp * u * 0.05 + singWave * u * 0.035 * sg;
      ctx.fillStyle = '#ffd7ae'; ctx.beginPath(); ctx.arc(bx, hy, hr, 0, Math.PI * 2); ctx.fill();
      /* 눈 — 기도/찬양에선 감은 듯한 표정 */
      ctx.fillStyle = '#2a1c12';
      if (kk > 0.5) {
        ctx.lineWidth = Math.max(1, u * 0.05); ctx.strokeStyle = '#2a1c12';
        ctx.beginPath(); ctx.moveTo(bx - hr * 0.5, hy + hr * 0.05); ctx.lineTo(bx - hr * 0.18, hy + hr * 0.05); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(bx + hr * 0.18, hy + hr * 0.05); ctx.lineTo(bx + hr * 0.5, hy + hr * 0.05); ctx.stroke();
      } else {
        ctx.beginPath(); ctx.arc(bx - hr * 0.34, hy + hr * 0.05, Math.max(1, u * 0.045), 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(bx + hr * 0.34, hy + hr * 0.05, Math.max(1, u * 0.045), 0, Math.PI * 2); ctx.fill();
      }
      /* 더듬이 */
      ctx.strokeStyle = '#2a1c12'; ctx.lineWidth = Math.max(1, u * 0.06);
      ctx.beginPath(); ctx.moveTo(bx - hr * 0.3, hy - hr * 0.8); ctx.lineTo(bx - hr * 0.7, hy - hr * 1.5); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(bx + hr * 0.3, hy - hr * 0.8); ctx.lineTo(bx + hr * 0.7, hy - hr * 1.5); ctx.stroke();
      /* v4.9.4 · 🕊️ 성령강림 — 머리 위 따뜻한 금빛 불꽃(성령의 불꽃) */
      if (W.holy > 0.05) {
        const fx = bx, fy = hy - hr * 1.9;
        const fr = hr * (0.62 + 0.12 * Math.sin(t * 12 + ph));
        ctx.save(); ctx.globalAlpha = Math.min(1, W.holy); ctx.globalCompositeOperation = 'lighter';
        const fg = ctx.createRadialGradient(fx, fy + fr * 0.1, 0, fx, fy + fr * 0.1, fr * 2.3);
        fg.addColorStop(0, 'rgba(255,246,200,.95)'); fg.addColorStop(0.45, 'rgba(255,178,60,.62)'); fg.addColorStop(1, 'rgba(255,140,30,0)');
        ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(fx, fy + fr * 0.1, fr * 2.3, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = 'rgba(255,168,46,.96)';
        ctx.beginPath(); ctx.moveTo(fx - fr * 0.5, fy + fr * 0.45); ctx.quadraticCurveTo(fx - fr * 0.22, fy + fr * 0.05, fx + Math.sin(t * 9 + ph) * fr * 0.12, fy - fr * 1.25); ctx.quadraticCurveTo(fx + fr * 0.22, fy + fr * 0.05, fx + fr * 0.5, fy + fr * 0.45); ctx.closePath(); ctx.fill();
        ctx.fillStyle = 'rgba(255,249,214,.96)';
        ctx.beginPath(); ctx.moveTo(fx - fr * 0.24, fy + fr * 0.38); ctx.quadraticCurveTo(fx - fr * 0.08, fy + fr * 0.08, fx, fy - fr * 0.68); ctx.quadraticCurveTo(fx + fr * 0.08, fy + fr * 0.08, fx + fr * 0.24, fy + fr * 0.38); ctx.closePath(); ctx.fill();
        ctx.restore();
      }
      if (hgt < 0) return;
    }
    const api = {
      mode: '2d',
      dispose() {},
      resize(w, h) {
        D.w = w; D.h = h;
        dpr = Math.min(2, window.devicePixelRatio || 1);
        canvas.width = Math.max(1, Math.round(w * dpr)); canvas.height = Math.max(1, Math.round(h * dpr));
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      },
      project(x, y, z) {
        const p = chProj2D(x, y, z, D.w, D.h);
        return { x: p.x, y: p.y, visible: p.x > -60 && p.x < D.w + 60 };
      },
      snap() { try { api.render(); } catch (_) {} return canvas; },
      render() {
        const w = D.w, h = D.h, t = W.time, boost = W.candleBoost;
        const g = ctx.createLinearGradient(0, 0, 0, h);
        g.addColorStop(0, '#2a1e12'); g.addColorStop(0.5, '#1a1209'); g.addColorStop(1, '#0c0805');
        ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
        /* 은은한 금빛 빛줄기 */
        ctx.save(); ctx.globalCompositeOperation = 'lighter';
        for (let i = 0; i < 5; i++) {
          const bx = -2.9 + i * 1.45;
          const a = P(bx * 0.55, 10.5, -9.5), b = P(bx * 0.55 + 0.7, 10.5, -9.5), c = P(bx + 0.9, 1.2, -8.6), d = P(bx - 0.9, 1.2, -8.6);
          const bg = ctx.createLinearGradient(a.x, a.y, (c.x + d.x) / 2, (c.y + d.y) / 2);
          const al = 0.16 + 0.05 * Math.sin(t * 0.7 + i) + 0.08 * boost;
          bg.addColorStop(0, 'rgba(255,226,150,' + al.toFixed(3) + ')'); bg.addColorStop(1, 'rgba(255,200,90,0)');
          ctx.fillStyle = bg; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.lineTo(c.x, c.y); ctx.lineTo(d.x, d.y); ctx.closePath(); ctx.fill();
        }
        ctx.restore();
        /* 뒤벽 · 옆벽 · 바닥 — 따뜻한 원목 톤 */
        quad(P(-7.4, 0, -12.7), P(7.4, 0, -12.7), P(7.4, 10.5, -12.7), P(-7.4, 10.5, -12.7), '#30241a');
        quad(P(-7.4, 0, 11.5), P(-7.4, 0, -12.7), P(-7.4, 10.5, -12.7), P(-7.4, 10.5, 11.5), '#2a1e15');
        quad(P(7.4, 0, 11.5), P(7.4, 0, -12.7), P(7.4, 10.5, -12.7), P(7.4, 10.5, 11.5), '#2a1e15');
        quad(P(-7.4, 0, 11.5), P(7.4, 0, 11.5), P(7.4, 0, -12.7), P(-7.4, 0, -12.7), '#1c140d');
        quad(P(-0.9, 0.01, 11.4), P(0.9, 0.01, 11.4), P(0.9, 0.01, -7.0), P(-0.9, 0.01, -7.0), '#5e1626');
        /* v4.9.3b · 따뜻한 우드 프레임 교회 창문 (양옆) — 원색 스테인드글라스 제거, 은은한 아이보리/골드 빛 */
        const WZ = [-8.6, -4.2, 0.2, 4.6, 8.6];
        for (let si = 0; si < 2; si++) {
          const sx = si ? 7.30 : -7.30;
          WZ.forEach((z) => {
            const y0 = 1.95, y1 = 5.9, z0 = z - 0.9, z1 = z + 0.9;
            /* 우드 프레임 */
            quad(P(sx, y0 - 0.12, z0 - 0.1), P(sx, y0 - 0.12, z1 + 0.1), P(sx, y1 + 0.12, z1 + 0.1), P(sx, y1 + 0.12, z0 - 0.1), '#6b4526');
            /* 아이보리/골드 빛 유리 */
            const wa = P(sx, y0, z0), wb = P(sx, y0, z1), wc = P(sx, y1, z1), wd = P(sx, y1, z0);
            const wg = ctx.createLinearGradient(0, wc.y, 0, wa.y);
            wg.addColorStop(0, 'rgba(255,247,225,0.96)'); wg.addColorStop(0.55, 'rgba(255,232,178,0.9)'); wg.addColorStop(1, 'rgba(240,196,116,0.84)');
            quad(wa, wb, wc, wd, wg);
            /* 창살 — 세로 1줄 · 가로 3줄 */
            ctx.strokeStyle = 'rgba(93,59,34,0.95)'; ctx.lineWidth = Math.max(1, Math.abs(wb.x - wa.x) * 0.07);
            const wm0 = P(sx, y0, z), wm1 = P(sx, y1, z);
            ctx.beginPath(); ctx.moveTo(wm0.x, wm0.y); ctx.lineTo(wm1.x, wm1.y); ctx.stroke();
            for (let r = 1; r <= 3; r++) {
              const yy = y0 + (y1 - y0) * r / 4;
              const l = P(sx, yy, z0), rr = P(sx, yy, z1);
              ctx.beginPath(); ctx.moveTo(l.x, l.y); ctx.lineTo(rr.x, rr.y); ctx.stroke();
            }
          });
        }
        ctx.globalAlpha = 1;
        /* v4.9.3b · 십자가 뒤 은은한 금빛 후광 (아치형) — 원형 장미창 제거 */
        const hc = P(0, 5.4, -12.55), hr = Math.abs(P(3.7, 5.4, -12.55).x - hc.x);
        ctx.save();
        const hg = ctx.createRadialGradient(hc.x, hc.y, hr * 0.05, hc.x, hc.y, hr);
        hg.addColorStop(0, 'rgba(255,236,180,' + (0.82 + 0.12 * boost).toFixed(2) + ')');
        hg.addColorStop(0.45, 'rgba(255,208,120,' + (0.32 + 0.1 * boost).toFixed(2) + ')');
        hg.addColorStop(1, 'rgba(255,190,90,0)');
        ctx.fillStyle = hg; ctx.beginPath(); ctx.arc(hc.x, hc.y, hr, 0, Math.PI * 2); ctx.fill();
        const ahT = P(0, 8.5, -12.5), ahB = P(0, 2.2, -12.5);
        const aw = Math.abs(P(1.75, 5.2, -12.5).x - P(0, 5.2, -12.5).x);
        ctx.strokeStyle = 'rgba(255,226,160,' + (0.38 + 0.2 * boost).toFixed(2) + ')'; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(ahT.x - aw, ahB.y); ctx.lineTo(ahT.x - aw, ahT.y + aw * 0.95);
        ctx.arc(ahT.x, ahT.y + aw * 0.95, aw, Math.PI, 0); ctx.lineTo(ahT.x + aw, ahB.y); ctx.stroke();
        ctx.restore();
        /* 큰 금빛 십자가 */
        ctx.save();
        ctx.shadowColor = 'rgba(255,206,110,' + (0.85 + 0.25 * boost).toFixed(2) + ')'; ctx.shadowBlur = 26;
        const cg = ctx.createLinearGradient(0, P(0, 7.0, -12.4).y, 0, P(0, 2.6, -12.4).y);
        cg.addColorStop(0, '#fff0b8'); cg.addColorStop(0.5, '#ffd070'); cg.addColorStop(1, '#d99a36');
        ctx.fillStyle = cg;
        rectProj(-0.27, 2.6, -12.32, 0.27, 7.0, -12.32, cg);
        rectProj(-1.3, 5.4, -12.34, 1.3, 5.95, -12.34, cg);
        ctx.restore();
        /* v4.9.3b · 강단 단상 + 원목 강대상(설교대) + 펼친 성경책 + 따뜻한 스포트라이트 (제단·촛불 제거) */
        box2(-3.8, 3.8, 0, 0.5, -7.1, -10.7, '#4a3320', '#5d4028');
        box2(-2.1, 2.1, 0.04, 0.58, -6.55, -7.05, '#3a2817', '#4a3320');
        const pc = P(0, 2.0, -8.9), pr = Math.abs(P(2.5, 2.0, -8.9).x - pc.x);
        ctx.save();
        const pgl = ctx.createRadialGradient(pc.x, pc.y, 2, pc.x, pc.y, pr);
        pgl.addColorStop(0, 'rgba(255,226,166,' + (0.34 + 0.26 * boost).toFixed(2) + ')'); pgl.addColorStop(1, 'rgba(255,200,110,0)');
        ctx.fillStyle = pgl; ctx.beginPath(); ctx.ellipse(pc.x, pc.y, pr, pr * 0.55, 0, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
        box2(-0.62, 0.62, 0.5, 0.66, -8.55, -9.2, '#6b4526', '#7c5330');
        box2(-0.52, 0.52, 0.66, 1.42, -8.7, -9.25, '#8a5a2e', '#a06a36');
        quad(P(-0.8, 1.5, -8.5), P(0.8, 1.5, -8.5), P(0.8, 1.72, -8.95), P(-0.8, 1.72, -8.95), '#9b6534');
        quad(P(-0.8, 1.44, -8.48), P(0.8, 1.44, -8.48), P(0.8, 1.5, -8.5), P(-0.8, 1.5, -8.5), '#d9a84e');
        /* 펼친 성경책 — 양쪽 페이지 */
        box2(-0.44, 0.44, 1.56, 1.62, -8.62, -8.9, '#5a1a1a', '#6b221f');
        quad(P(-0.42, 1.62, -8.56), P(-0.02, 1.62, -8.56), P(-0.02, 1.7, -8.9), P(-0.42, 1.7, -8.9), '#fff4dc');
        quad(P(0.02, 1.62, -8.56), P(0.42, 1.62, -8.56), P(0.42, 1.7, -8.9), P(0.02, 1.7, -8.9), '#fff4dc');
        ctx.strokeStyle = 'rgba(120,84,42,0.75)'; ctx.lineWidth = 1;
        const bk0 = P(0, 1.61, -8.56), bk1 = P(0, 1.69, -8.9);
        ctx.beginPath(); ctx.moveTo(bk0.x, bk0.y); ctx.lineTo(bk1.x, bk1.y); ctx.stroke();
        /* 장의자 2열 × 5줄 (뒤 → 앞) */
        for (let ri = CH_PEW_ROWS.length - 1; ri >= 0; ri--) {
          const z = CH_PEW_ROWS[ri];
          for (let si = 0; si < 2; si++) {
            const cx = si ? CH_PEW_CX : -CH_PEW_CX;
            const x0 = cx - CH_PEW_W / 2, x1 = cx + CH_PEW_W / 2;
            box2(x0, x1, 0, 0.62, z + 0.33, z - 0.33, '#6b4527', '#7c5330');
            box2(x0, x1, 0.62, 1.46, z - 0.34, z - 0.46, '#70492a', '#c99a48');
          }
        }
        /* 제단 앞 빛나는 기도 존 */
        const zp = P(CH_PRAY_ZONE.x, 0.02, CH_PRAY_ZONE.z), zr = Math.abs(P(CH_PRAY_ZONE.r, 0.02, CH_PRAY_ZONE.z).x - zp.x);
        ctx.save(); ctx.strokeStyle = 'rgba(255,214,130,' + (0.4 + 0.35 * boost).toFixed(2) + ')'; ctx.lineWidth = 2;
        ctx.shadowColor = 'rgba(255,200,90,.85)'; ctx.shadowBlur = 10 + 8 * boost;
        ctx.beginPath(); ctx.ellipse(zp.x, zp.y, zr, zr * 0.28, 0, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
        /* v4.9.4 · 🕊️ 성령강림 — 천장→강단·성도 위로 쏟아지는 환한 금빛·백색 빛기둥 + 바닥 빛무리 */
        if (W.holy > 0.01) {
          ctx.save(); ctx.globalCompositeOperation = 'lighter';
          const hTop = P(0, 10.6, -6.2), hTopW = Math.abs(P(2.4, 10.6, -6.2).x - hTop.x);
          const hBot = P(0, 0, -3.9), hBotW = Math.abs(P(4.1, 0, -3.9).x - hBot.x);
          const hg = ctx.createLinearGradient(0, hTop.y, 0, hBot.y);
          hg.addColorStop(0, 'rgba(255,248,222,' + (0.48 * W.holy).toFixed(3) + ')');
          hg.addColorStop(0.5, 'rgba(255,238,196,' + (0.26 * W.holy).toFixed(3) + ')');
          hg.addColorStop(1, 'rgba(255,226,160,' + (0.06 * W.holy).toFixed(3) + ')');
          ctx.fillStyle = hg;
          ctx.beginPath(); ctx.moveTo(hTop.x - hTopW, hTop.y); ctx.lineTo(hTop.x + hTopW, hTop.y); ctx.lineTo(hBot.x + hBotW, hBot.y); ctx.lineTo(hBot.x - hBotW, hBot.y); ctx.closePath(); ctx.fill();
          const cg = ctx.createLinearGradient(0, hTop.y, 0, hBot.y);
          cg.addColorStop(0, 'rgba(255,255,255,' + (0.32 * W.holy).toFixed(3) + ')'); cg.addColorStop(1, 'rgba(255,248,220,0.02)');
          ctx.fillStyle = cg;
          ctx.beginPath(); ctx.moveTo(hTop.x - hTopW * 0.34, hTop.y); ctx.lineTo(hTop.x + hTopW * 0.34, hTop.y); ctx.lineTo(hBot.x + hBotW * 0.34, hBot.y); ctx.lineTo(hBot.x - hBotW * 0.34, hBot.y); ctx.closePath(); ctx.fill();
          const gc2 = P(0, 0.02, -4.4), gr2 = Math.abs(P(4.2, 0.02, -4.4).x - gc2.x);
          const ggr = ctx.createRadialGradient(gc2.x, gc2.y, 1, gc2.x, gc2.y, gr2);
          ggr.addColorStop(0, 'rgba(255,240,190,' + (0.42 * W.holy).toFixed(3) + ')'); ggr.addColorStop(1, 'rgba(255,200,90,0)');
          ctx.fillStyle = ggr; ctx.beginPath(); ctx.ellipse(gc2.x, gc2.y, gr2, gr2 * 0.3, 0, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        }
        /* 캐릭터 — 먼 것부터 */
        const chars = [];
        W.npcs.forEach((n) => chars.push({ c: n, outfit: n.outfit, me: false }));
        chars.push({ c: W.player, outfit: 0x2f6fd8, me: true });
        chars.sort((a, b) => b.c.z - a.c.z);
        chars.forEach((ch) => drawChar(ch.c, ch.outfit, ch.me));
        /* v4.9.4 · 🕊️ 하얀 비둘기(빛을 타고 내려와 머묾) · 🔔 아멘 종 바닥 금빛 파동 */
        if (W.holy > 0.02) {
          const prog = Math.min(1, (W.holyT || 0) / 4.8);
          const ease = 1 - Math.pow(1 - prog, 3);
          const dvY = 10.3 - 6.8 * ease + Math.sin(t * 2.2) * 0.12 + (1 - W.holy) * 2.2;
          const dp = P(Math.sin(t * 0.7) * 0.55, dvY, 1.1 + Math.sin(t * 0.8) * 0.45);
          const du = Math.max(7, (D.w / 16) * dp.s * 1.15);
          const flap = Math.sin(t * 9) * 0.55;
          ctx.save(); ctx.globalAlpha = Math.min(1, W.holy);
          const dg = ctx.createRadialGradient(dp.x, dp.y, 1, dp.x, dp.y, du * 1.9);
          dg.addColorStop(0, 'rgba(255,250,230,.9)'); dg.addColorStop(0.5, 'rgba(255,224,150,.32)'); dg.addColorStop(1, 'rgba(255,224,150,0)');
          ctx.fillStyle = dg; ctx.beginPath(); ctx.arc(dp.x, dp.y, du * 1.9, 0, Math.PI * 2); ctx.fill();
          ctx.fillStyle = '#ffffff';
          ctx.beginPath(); ctx.moveTo(dp.x - du * 0.08, dp.y - du * 0.04); ctx.quadraticCurveTo(dp.x - du * 0.62, dp.y - du * (0.55 + flap), dp.x - du * 1.12, dp.y - du * (0.28 + flap * 0.8)); ctx.quadraticCurveTo(dp.x - du * 0.55, dp.y + du * 0.08, dp.x - du * 0.12, dp.y + du * 0.14); ctx.closePath(); ctx.fill();
          ctx.beginPath(); ctx.moveTo(dp.x + du * 0.08, dp.y - du * 0.04); ctx.quadraticCurveTo(dp.x + du * 0.62, dp.y - du * (0.55 + flap), dp.x + du * 1.12, dp.y - du * (0.28 + flap * 0.8)); ctx.quadraticCurveTo(dp.x + du * 0.55, dp.y + du * 0.08, dp.x + du * 0.12, dp.y + du * 0.14); ctx.closePath(); ctx.fill();
          ctx.beginPath(); ctx.ellipse(dp.x, dp.y, du * 0.30, du * 0.19, 0, 0, Math.PI * 2); ctx.fill();
          ctx.beginPath(); ctx.arc(dp.x, dp.y - du * 0.20, du * 0.135, 0, Math.PI * 2); ctx.fill();
          ctx.beginPath(); ctx.moveTo(dp.x - du * 0.26, dp.y + du * 0.02); ctx.lineTo(dp.x - du * 0.62, dp.y + du * 0.2); ctx.lineTo(dp.x - du * 0.24, dp.y + du * 0.14); ctx.closePath(); ctx.fill();
          ctx.fillStyle = '#f2a93b'; ctx.beginPath(); ctx.moveTo(dp.x + du * 0.09, dp.y - du * 0.23); ctx.lineTo(dp.x + du * 0.27, dp.y - du * 0.18); ctx.lineTo(dp.x + du * 0.09, dp.y - du * 0.13); ctx.closePath(); ctx.fill();
          ctx.restore();
        }
        if (W.bellT >= 0) {
          const bAge = t - W.bellT;
          if (bAge >= 0 && bAge < 2.0) {
            ctx.save(); ctx.globalCompositeOperation = 'lighter';
            for (let ri = 0; ri < 2; ri++) {
              const ag = bAge - ri * 0.28; if (ag < 0) continue;
              const rr = 0.5 + ag * 3.4, al = Math.max(0, 1 - ag / 1.7);
              const bc = P(0, 0.02, -4.5), br = Math.abs(P(rr, 0.02, -4.5).x - bc.x);
              ctx.strokeStyle = 'rgba(255,214,120,' + (0.8 * al).toFixed(3) + ')'; ctx.lineWidth = Math.max(1.4, 3.2 * al);
              ctx.beginPath(); ctx.ellipse(bc.x, bc.y, br, br * 0.3, 0, 0, Math.PI * 2); ctx.stroke();
            }
            ctx.restore();
          }
        }
        /* 금빛 파티클 */
        ctx.save(); ctx.globalCompositeOperation = 'lighter';
        for (let i = 0; i < W.particles.length; i++) {
          const q = W.particles[i], p = P(q.x, q.y, q.z);
          const al = Math.max(0, Math.min(1, q.life / q.max));
          ctx.fillStyle = 'rgba(255,220,140,' + (0.85 * al).toFixed(3) + ')';
          ctx.beginPath(); ctx.arc(p.x, p.y, Math.max(1, 2.6 * p.s * (0.6 + 0.4 * al)), 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();
        api._ctx = ctx;
      },
    };
    return api;
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.9.6 · 3D 공통 도구 — 개미 캐릭터 3D 리그(예배당·법당·한강 공유) · CanvasTexture 유틸
     + 👨 남자 / 👩 여자 내 캐릭터 성별 외형 (localStorage 'charSex' · 기본 male)
     ══════════════════════════════════════════════════════════════════ */
  let SP_SEX = null;
  function spSex() {
    if (SP_SEX === 'male' || SP_SEX === 'female') return SP_SEX;
    let v = 'male';
    try { const s = store('charSex'); if (s === 'female' || s === 'male') v = s; } catch (_) {}
    SP_SEX = v; return v;
  }
  function spSetSex(v) {
    if (v !== 'female' && v !== 'male') v = 'male';
    SP_SEX = v;
    try { store('charSex', v); } catch (_) {}
    return v;
  }
  /* 2D 캐릭터 outfit 색 — 여자는 화사한 로즈/라벤더 */
  function spMeColor(maleHex) { return spSex() === 'female' ? '#c77ab8' : (maleHex || '#2f6fd8'); }
  function sp3Tex(THREE, w, h, draw) {
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    draw(c.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(c);
    try { if (THREE.SRGBColorSpace) t.colorSpace = THREE.SRGBColorSpace; } catch (_) {}
    return t;
  }
  function sp3GlowTex(THREE) {
    return sp3Tex(THREE, 128, 128, (x) => {
      const g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
      g.addColorStop(0, 'rgba(255,236,180,.95)'); g.addColorStop(0.35, 'rgba(255,208,120,.45)'); g.addColorStop(1, 'rgba(255,190,90,0)');
      x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    });
  }
  /* 성별 외형 적용 — 남: 짧은 머리 / 여: 단발·긴 머리(옆·뒷머리 볼륨) + 원피스 스커트 */
  function spApplySex(rig, sex) {
    if (!rig) return;
    const fem = sex === 'female';
    if (rig.hairM) rig.hairM.visible = !fem;
    if (rig.hairF) rig.hairF.visible = fem;
    if (rig.dress) rig.dress.visible = fem;
    if (rig.cloth && rig.maleCol !== undefined && rig.femaleCol !== undefined) {
      try { rig.cloth.color.setHex(fem ? rig.femaleCol : rig.maleCol); } catch (_) {}
    }
  }
  /* 개미 캐릭터 3D 리그 — v4.9.1 예배당 buildRig 를 공용으로 추출해 예배당·법당·한강 3D 가 함께 쓴다.
     g(위치·방향) > body(앞으로 숙이기용) > torso · head(머리·머리카락·더듬이·눈) · armL/R(gripL/R 손 소품 앵커) · legL/R */
  function spBuildAntRig(THREE, scene, o) {
    const opt = o || {};
    const isMe = !!opt.isMe;
    const SP = (r, a, b) => new THREE.SphereGeometry(r, a || 16, b || 12);
    const C = (rt, rb, h, seg) => new THREE.CylinderGeometry(rt, rb, h, seg || 12);
    const g = new THREE.Group();
    const body = new THREE.Group(); g.add(body);
    const cloth = opt.cloth || new THREE.MeshStandardMaterial({ color: opt.outfit === undefined ? 0x2f6fd8 : opt.outfit, roughness: 0.58 });
    const gold = new THREE.MeshStandardMaterial({ color: 0xffd27a, emissive: 0xffb845, emissiveIntensity: isMe ? 1.0 : 0.35, metalness: 0.6, roughness: 0.3 });
    const skin = opt.skin || new THREE.MeshStandardMaterial({ color: 0xffd7ae, roughness: 0.62 });
    const dark = opt.dark || new THREE.MeshStandardMaterial({ color: 0x2a1c12, roughness: 0.7 });
    const hairMat = opt.hair || new THREE.MeshStandardMaterial({ color: 0x2a1c12, roughness: 0.72 });
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.3, 0.34, 4, 10), cloth); torso.position.y = 0.78; body.add(torso);
    const belt = new THREE.Mesh(new THREE.CylinderGeometry(0.305, 0.305, 0.08, 12), gold); belt.position.y = 0.62; body.add(belt);
    const head = new THREE.Mesh(SP(0.31, 20, 16), skin); head.position.y = 1.36; body.add(head);
    /* 더듬이 — 개미 감성 */
    [-1, 1].forEach((s) => {
      const a = new THREE.Mesh(C(0.022, 0.022, 0.3, 6), dark);
      a.position.set(s * 0.13, 1.72, 0.02); a.rotation.z = s * 0.32; body.add(a);
      const tip = new THREE.Mesh(SP(0.055, 8, 6), gold); tip.position.set(s * 0.2, 1.87, 0.02); body.add(tip);
    });
    /* 눈 */
    [-1, 1].forEach((s) => {
      const e = new THREE.Mesh(SP(0.045, 8, 6), dark);
      e.position.set(s * 0.11, 1.4, 0.275); body.add(e);
    });
    /* v4.9.6 · 남자 — 짧은 머리 */
    const hairM = new THREE.Group();
    const capM = new THREE.Mesh(SP(0.325, 16, 12), hairMat); capM.position.set(0, 1.47, -0.04); capM.scale.set(1, 0.62, 1.0); hairM.add(capM);
    const fringe = new THREE.Mesh(SP(0.2, 12, 8), hairMat); fringe.position.set(0, 1.55, 0.17); fringe.scale.set(1.15, 0.4, 0.55); hairM.add(fringe);
    body.add(hairM);
    /* v4.9.6 · 여자 — 귀여운 단발·긴 머리 (옆·뒷머리 볼륨) + 리본 */
    const hairF = new THREE.Group();
    const capF = new THREE.Mesh(SP(0.33, 16, 12), hairMat); capF.position.set(0, 1.46, -0.03); capF.scale.set(1, 0.7, 1.04); hairF.add(capF);
    const backF = new THREE.Mesh(SP(0.3, 14, 12), hairMat); backF.position.set(0, 1.16, -0.2); backF.scale.set(1.08, 1.5, 0.62); hairF.add(backF);
    [-1, 1].forEach((s) => {
      const lock = new THREE.Mesh(new THREE.CapsuleGeometry(0.09, 0.34, 4, 8), hairMat);
      lock.position.set(s * 0.29, 1.14, 0.02); lock.rotation.z = s * 0.12; hairF.add(lock);
    });
    const bowMat = new THREE.MeshStandardMaterial({ color: 0xf08ab8, roughness: 0.55, emissive: 0x5a1e3a, emissiveIntensity: 0.35 });
    [-0.1, 0.1].forEach((dx) => { const bw = new THREE.Mesh(SP(0.085, 10, 8), bowMat); bw.position.set(0.2 + dx, 1.68, 0.04); bw.scale.set(1.15, 0.8, 0.55); hairF.add(bw); });
    body.add(hairF);
    /* v4.9.6 · 여자 원피스 스커트 */
    const dress = new THREE.Mesh(C(0.31, 0.48, 0.46, 16), cloth); dress.position.y = 0.4; body.add(dress);
    /* 팔 — 어깨 피벗 + 손 소품 앵커 */
    const armL = new THREE.Group(); armL.position.set(-0.36, 1.04, 0);
    const armLm = new THREE.Mesh(new THREE.CapsuleGeometry(0.085, 0.26, 4, 8), cloth); armLm.position.y = -0.2; armL.add(armLm);
    const handL = new THREE.Mesh(SP(0.09, 8, 6), skin); handL.position.y = -0.4; armL.add(handL);
    const gripL = new THREE.Group(); gripL.position.y = -0.44; armL.add(gripL); body.add(armL);
    const armR = new THREE.Group(); armR.position.set(0.36, 1.04, 0);
    const armRm = new THREE.Mesh(new THREE.CapsuleGeometry(0.085, 0.26, 4, 8), cloth); armRm.position.y = -0.2; armR.add(armRm);
    const handR = new THREE.Mesh(SP(0.09, 8, 6), skin); handR.position.y = -0.4; armR.add(handR);
    const gripR = new THREE.Group(); gripR.position.y = -0.44; armR.add(gripR); body.add(armR);
    /* 다리 — 엉덩이 피벗 */
    const legL = new THREE.Group(); legL.position.set(-0.16, 0.5, 0);
    const legLm = new THREE.Mesh(new THREE.CapsuleGeometry(0.1, 0.24, 4, 8), dark); legLm.position.y = -0.22; legL.add(legLm); body.add(legL);
    const legR = new THREE.Group(); legR.position.set(0.16, 0.5, 0);
    const legRm = new THREE.Mesh(new THREE.CapsuleGeometry(0.1, 0.24, 4, 8), dark); legRm.position.y = -0.22; legR.add(legRm); body.add(legR);
    if (isMe) {
      const ring = new THREE.Mesh(new THREE.RingGeometry(0.46, 0.6, 28), new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: 0.7, side: THREE.DoubleSide }));
      ring.rotation.x = -Math.PI / 2; ring.position.y = 0.04; g.add(ring);
    }
    /* v4.10.1 · 액세서리 — 헤드셋 / 안경 / 선글라스 / 황금 왕관 */
    const addA = (geo, mat, x, y, z, rx, ry, rz, par) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz; par.add(m); return m; };
    const acc = {};
    const accHeadset = new THREE.Group(); body.add(accHeadset);
    addA(new THREE.TorusGeometry(0.33, 0.03, 8, 22), new THREE.MeshStandardMaterial({ color: 0x3c3d47, roughness: 0.45, metalness: 0.4 }), 0, 1.5, -0.02, Math.PI / 2, 0, 0, accHeadset);
    [-1, 1].forEach((s) => { addA(new THREE.SphereGeometry(0.085, 10, 8), new THREE.MeshStandardMaterial({ color: 0x3c3d47, roughness: 0.45, metalness: 0.4 }), s * 0.32, 1.36, 0.01, 0, 0, 0, accHeadset); });
    acc.headset = accHeadset;
    const accGlasses = new THREE.Group(); body.add(accGlasses);
    const glF = new THREE.MeshStandardMaterial({ color: 0xffd76a, roughness: 0.35, metalness: 0.6 });
    [-1, 1].forEach((s) => { addA(new THREE.TorusGeometry(0.075, 0.013, 6, 18), glF, s * 0.11, 1.4, 0.295, 0, 0, 0, accGlasses); addA(new THREE.CircleGeometry(0.07, 18), new THREE.MeshBasicMaterial({ color: 0xcfe8ff, transparent: true, opacity: 0.26, depthWrite: false }), s * 0.11, 1.4, 0.292, 0, 0, 0, accGlasses); });
    addA(new THREE.BoxGeometry(0.07, 0.016, 0.016), glF, 0, 1.415, 0.302, 0, 0, 0, accGlasses);
    accGlasses.visible = false; acc.glasses = accGlasses;
    const accSun = new THREE.Group(); body.add(accSun);
    const sunSp = new THREE.MeshStandardMaterial({ color: 0x0b0b10, roughness: 0.25, metalness: 0.5 });
    [-1, 1].forEach((s) => { addA(new THREE.SphereGeometry(0.085, 12, 8), sunSp, s * 0.11, 1.4, 0.29, 0, 0, 0, accSun).scale.set(1.1, 0.8, 0.4); });
    addA(new THREE.BoxGeometry(0.08, 0.02, 0.03), sunSp, 0, 1.415, 0.31, 0, 0, 0, accSun);
    accSun.visible = false; acc.sun = accSun;
    const accCrown = new THREE.Group(); body.add(accCrown);
    const crG = new THREE.MeshStandardMaterial({ color: 0xffd76a, metalness: 0.85, roughness: 0.25, emissive: 0x7a5208, emissiveIntensity: 0.6 });
    addA(new THREE.CylinderGeometry(0.22, 0.2, 0.11, 16, 1, true), crG, 0, 1.8, -0.02, 0, 0, 0, accCrown);
    for (let i = 0; i < 4; i++) { const a2 = (i / 4) * Math.PI * 2 + 0.4; addA(new THREE.ConeGeometry(0.05, 0.12, 8), crG, Math.sin(a2) * 0.2, 1.9, -0.02 + Math.cos(a2) * 0.2, 0, 0, 0, accCrown); }
    accCrown.visible = false; acc.crown = accCrown;
    g.scale.setScalar(isMe ? 1.08 : 1.0);
    scene.add(g);
    const outfit = opt.outfit === undefined ? 0x2f6fd8 : opt.outfit;
    const maleCol = isMe ? (opt.maleCol === undefined ? 0x2f6fd8 : opt.maleCol) : outfit;
    const femaleCol = isMe ? (opt.femaleCol === undefined ? 0xc77ab8 : opt.femaleCol) : outfit;
    const rig = { g, body, torso, head, armL, armR, legL, legR, gripL, gripR, cloth, gold, skin, dark, hairM, hairF, dress, maleCol, femaleCol, hairMat: hairMat, acc: acc, styleMe: isMe };
    spApplySex(rig, opt.sex || (isMe ? spSex() : 'male'));
    avApplyStyleSp(rig, (opt.style && typeof opt.style === 'object') ? opt.style : (isMe ? avLoadStyle() : { outfit: null, hair: 0, acc: 0 }));
    return rig;
  }

  /* ── Three.js 3D 예배당 ─────────────────────────────────────────── */
  function createThreeView(THREE, canvas, W) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
    renderer.setClearColor(0x0a0705, 1);
    try { if (THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace; } catch (_) {}
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.32;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0a0705);
    scene.fog = new THREE.FogExp2(0x0c0906, 0.013);
    const camera = new THREE.PerspectiveCamera(50, 1.3, 0.1, 160);
    const D = { w: 320, h: 240 };

    /* v4.9.3b · 따뜻하고 깔끔한 개신교 교회 예배당 팔레트 */
    const M = {
      wall: new THREE.MeshStandardMaterial({ color: 0x3a2a1e, roughness: 0.9, metalness: 0.04 }),
      wall2: new THREE.MeshStandardMaterial({ color: 0x4c3725, roughness: 0.82, metalness: 0.06 }),
      floor: new THREE.MeshStandardMaterial({ color: 0x2a1e14, roughness: 0.9 }),
      carpet: new THREE.MeshStandardMaterial({ color: 0x6b1d28, roughness: 0.95 }),
      marble: new THREE.MeshStandardMaterial({ color: 0xf0e2c4, roughness: 0.55 }),
      marbleDark: new THREE.MeshStandardMaterial({ color: 0x5a4530, roughness: 0.7 }),
      wood: new THREE.MeshStandardMaterial({ color: 0x6b4423, roughness: 0.68 }),   /* v4.10.1 · 월넛 신자석 */
      woodDark: new THREE.MeshStandardMaterial({ color: 0x41290f, roughness: 0.8 }),
      gold: new THREE.MeshStandardMaterial({ color: 0xffe08c, emissive: 0xffbf52, emissiveIntensity: 1.1, metalness: 0.6, roughness: 0.26 }),
      goldDim: new THREE.MeshStandardMaterial({ color: 0xd9a84e, emissive: 0x8a5c1c, emissiveIntensity: 0.35, metalness: 0.6, roughness: 0.36 }),
      cloth: new THREE.MeshStandardMaterial({ color: 0x7a1f43, roughness: 0.8 }),
      paper: new THREE.MeshStandardMaterial({ color: 0xfff6e2, emissive: 0xffe6b8, emissiveIntensity: 0.35, roughness: 0.85 }),
      ink: new THREE.MeshStandardMaterial({ color: 0x5a3d22, roughness: 0.9 }),
      skin: new THREE.MeshStandardMaterial({ color: 0xffd7ae, roughness: 0.62 }),
      dark: new THREE.MeshStandardMaterial({ color: 0x2a1c12, roughness: 0.7 }),
    };

    const add = (geo, mat, x, y, z, rx, ry, rz) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z);
      if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz;
      scene.add(m); return m;
    };
    const B = (w, h, d) => new THREE.BoxGeometry(w, h, d);
    const C = (rt, rb, h, seg) => new THREE.CylinderGeometry(rt, rb, h, seg || 12);
    const SP = (r, a, b) => new THREE.SphereGeometry(r, a || 16, b || 12);
    const CN = (r, h, seg) => new THREE.ConeGeometry(r, h, seg || 8);

    const texCanvas = (w, h, draw) => {
      const c = document.createElement('canvas'); c.width = w; c.height = h;
      draw(c.getContext('2d'), w, h);
      const t = new THREE.CanvasTexture(c);
      try { if (THREE.SRGBColorSpace) t.colorSpace = THREE.SRGBColorSpace; } catch (_) {}
      return t;
    };
    /* v4.9.3b · 개신교 교회 창문 — 우드 프레임 아치 + 은은한 아이보리/골드 빛 (원색 스테인드글라스 제거) */
    function archShape(x, x0, y0, w, h) {
      const r = w / 2;
      x.beginPath();
      x.moveTo(x0, y0 + h);
      x.lineTo(x0, y0 + r);
      x.arc(x0 + r, y0 + r, r, Math.PI, 0);
      x.lineTo(x0 + w, y0 + h);
      x.closePath();
    }
    function churchWinTex(seed) {
      return texCanvas(128, 256, (x) => {
        x.clearRect(0, 0, 128, 256);
        /* 우드 프레임 아치 */
        archShape(x, 8, 6, 112, 244); x.fillStyle = '#6b4526'; x.fill();
        archShape(x, 10, 8, 108, 244); x.lineWidth = 4; x.strokeStyle = '#3f2814'; x.stroke();
        /* 은은한 아이보리·골드 빛 유리 */
        archShape(x, 21, 19, 86, 222);
        const g = x.createLinearGradient(0, 19, 0, 241);
        g.addColorStop(0, '#fffaf0'); g.addColorStop(0.45, '#ffefc6'); g.addColorStop(1, '#f2c777');
        x.fillStyle = g; x.fill();
        /* 은은한 빛줄기 */
        x.save(); archShape(x, 21, 19, 86, 222); x.clip();
        x.globalAlpha = 0.32; x.fillStyle = '#ffffff';
        const sh = 12 + ((seed * 37) % 28);
        x.beginPath(); x.moveTo(20 + sh, 0); x.lineTo(66 + sh, 0); x.lineTo(42 + sh, 256); x.lineTo(0 + sh, 256); x.closePath(); x.fill();
        x.restore();
        /* 창살 — 세로 1줄 · 가로 3줄 (따뜻한 나무) */
        x.strokeStyle = '#6b4526'; x.lineWidth = 6; x.lineCap = 'butt';
        x.beginPath(); x.moveTo(64, 19); x.lineTo(64, 241); x.stroke();
        for (let i = 1; i <= 3; i++) { const yy = 19 + (222 * i) / 4; x.beginPath(); x.moveTo(21, yy); x.lineTo(107, yy); x.stroke(); }
        x.lineWidth = 4; x.beginPath(); x.moveTo(31, 56); x.lineTo(64, 78); x.lineTo(97, 56); x.stroke();
        x.lineWidth = 5; archShape(x, 21, 19, 86, 222); x.stroke();
      });
    }
    /* 십자가 뒤 은은한 금빛 후광 — 아치형 간접조명 (원형 장미창 완전 제거) */
    function archHaloTex() {
      return texCanvas(256, 384, (x) => {
        x.clearRect(0, 0, 256, 384);
        const g = x.createRadialGradient(128, 220, 6, 128, 220, 190);
        g.addColorStop(0, 'rgba(255,238,190,0.95)');
        g.addColorStop(0.42, 'rgba(255,212,128,0.42)');
        g.addColorStop(1, 'rgba(255,190,90,0)');
        x.fillStyle = g; x.fillRect(0, 0, 256, 384);
        x.lineWidth = 7; x.strokeStyle = 'rgba(255,228,164,0.5)'; archShape(x, 46, 34, 164, 320); x.stroke();
        x.lineWidth = 2; x.strokeStyle = 'rgba(255,228,164,0.22)'; archShape(x, 60, 50, 136, 296); x.stroke();
      });
    }
    function beamTex() {
      return texCanvas(64, 256, (x) => {
        const g = x.createLinearGradient(0, 0, 0, 256);
        g.addColorStop(0, 'rgba(255,228,150,.95)'); g.addColorStop(0.55, 'rgba(255,205,110,.36)'); g.addColorStop(1, 'rgba(255,190,90,0)');
        x.fillStyle = g; x.fillRect(0, 0, 64, 256);
        const e = x.createLinearGradient(0, 0, 64, 0);
        e.addColorStop(0, 'rgba(0,0,0,1)'); e.addColorStop(0.5, 'rgba(0,0,0,0)'); e.addColorStop(1, 'rgba(0,0,0,1)');
        x.globalCompositeOperation = 'destination-out'; x.fillStyle = e; x.fillRect(0, 0, 64, 256);
      });
    }
    function glowTex() {
      return texCanvas(128, 128, (x) => {
        const g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
        g.addColorStop(0, 'rgba(255,236,180,.95)'); g.addColorStop(0.35, 'rgba(255,208,120,.45)'); g.addColorStop(1, 'rgba(255,190,90,0)');
        x.fillStyle = g; x.fillRect(0, 0, 128, 128);
      });
    }

    /* 바닥 · 복도 카펫 */
    add(B(15.2, 0.3, 26), M.floor, 0, -0.15, -0.2);
    add(B(1.8, 0.04, 18.4), M.carpet, 0, 0.02, 2.3);
    add(B(0.07, 0.05, 18.4), M.goldDim, -0.9, 0.022, 2.3);
    add(B(0.07, 0.05, 18.4), M.goldDim, 0.9, 0.022, 2.3);
    /* 벽 */
    add(B(15.2, 10.5, 0.4), M.wall, 0, 5.25, -12.7);
    add(B(0.4, 10.5, 25.6), M.wall, -7.4, 5.25, -0.1);
    add(B(0.4, 10.5, 25.6), M.wall, 7.4, 5.25, -0.1);
    [-10, -5, 0, 5, 10].forEach((z) => {
      add(B(0.55, 8.2, 0.55), M.wall2, -7.05, 4.1, z);
      add(B(0.55, 8.2, 0.55), M.wall2, 7.05, 4.1, z);
    });
    /* 강단(단상) — 따뜻한 원목 단상 + 금빛 라인 */
    add(B(7.6, 0.5, 3.6), M.woodDark, 0, 0.25, -8.9);
    add(B(7.6, 0.07, 0.12), M.goldDim, 0, 0.5, -7.08);
    add(B(4.2, 0.24, 0.8), M.woodDark, 0, 0.12, -6.95);
    /* v4.9.3b · 원목 강대상(설교대) + 펼쳐진 성경책 — 제단·촛불 제거 */
    add(B(1.5, 0.14, 1.0), M.woodDark, 0, 0.57, -8.9);
    add(B(1.12, 0.84, 0.68), M.wood, 0, 1.06, -8.9);
    add(B(1.2, 0.07, 0.74), M.goldDim, 0, 1.5, -8.9);
    add(B(0.9, 0.5, 0.05), M.woodDark, 0, 1.06, -8.55);
    add(B(1.74, 0.09, 0.9), M.wood, 0, 1.62, -8.78, 0.3);
    const bible = new THREE.Group();
    bible.position.set(0, 1.72, -8.76); bible.rotation.x = 0.3; scene.add(bible);
    const bCover = new THREE.Mesh(B(1.0, 0.05, 0.5), M.cloth); bible.add(bCover);
    [-1, 1].forEach((s) => {
      const pg = new THREE.Mesh(B(0.46, 0.035, 0.44), M.paper);
      pg.position.set(s * 0.235, 0.045, 0); pg.rotation.z = -s * 0.08; bible.add(pg);
      for (let l = 0; l < 3; l++) {
        const ln = new THREE.Mesh(B(0.32, 0.008, 0.022), M.ink);
        ln.position.set(s * 0.235, 0.068, -0.12 + l * 0.1); ln.rotation.z = -s * 0.08; bible.add(ln);
      }
    });
    /* 빛나는 금빛 대형 십자가 */
    add(B(0.58, 4.8, 0.32), M.gold, 0, 4.9, -12.25);
    add(B(2.95, 0.58, 0.32), M.gold, 0, 5.95, -12.25);
    /* ══ v4.10.1 · 예배당 3D 리마스터 ══ — 장미 스테인드글라스 · 황금 제단 십자가 · 고딕 아치 · 장미 빛 · 촛불대 · 황동 아멘 종 · 3D 황금 말씀 함 */
    function roseTex() {
      return texCanvas(256, 256, (x) => {
        x.clearRect(0, 0, 256, 256);
        const cx = 128, cy = 128, R = 122;
        x.beginPath(); x.arc(cx, cy, R, 0, Math.PI * 2); x.fillStyle = '#1a0f24'; x.fill();
        const cols = ['#ff4f8b', '#ff8a3d', '#ffd45e', '#7ce07a', '#4fc3ff', '#8a6cff', '#ff5ec4', '#66e6d4', '#ffbf5a', '#b48bff', '#ff7a8a', '#6bd2ff'];
        for (let i = 0; i < 12; i++) {
          const a0 = (i / 12) * Math.PI * 2, a1 = ((i + 1) / 12) * Math.PI * 2;
          x.beginPath(); x.moveTo(cx + Math.cos(a0) * 36, cy + Math.sin(a0) * 36);
          x.lineTo(cx + Math.cos(a0) * 106, cy + Math.sin(a0) * 106);
          x.arc(cx, cy, 106, a0, a1); x.closePath();
          x.fillStyle = cols[i]; x.globalAlpha = 0.9; x.fill(); x.globalAlpha = 1;
          x.beginPath(); x.moveTo(cx + Math.cos(a0 + 0.05) * 52, cy + Math.sin(a0 + 0.05) * 52);
          x.lineTo(cx + Math.cos(a0 + 0.05) * 76, cy + Math.sin(a0 + 0.05) * 76);
          x.arc(cx, cy, 76, a0 + 0.05, a1 - 0.05); x.closePath();
          x.fillStyle = '#fff0b8'; x.globalAlpha = 0.55; x.fill(); x.globalAlpha = 1;
          x.strokeStyle = 'rgba(30,16,36,.85)'; x.lineWidth = 3;
          x.beginPath(); x.moveTo(cx + Math.cos(a0) * 32, cy + Math.sin(a0) * 32); x.lineTo(cx + Math.cos(a0) * 118, cy + Math.sin(a0) * 118); x.stroke();
        }
        x.beginPath(); x.arc(cx, cy, 34, 0, Math.PI * 2); x.fillStyle = '#ffe89a'; x.fill();
        x.strokeStyle = '#2a1632'; x.lineWidth = 5; x.stroke();
        x.beginPath(); x.arc(cx, cy, 60, 0, Math.PI * 2); x.strokeStyle = 'rgba(30,16,36,.9)'; x.lineWidth = 4; x.stroke();
        x.beginPath(); x.arc(cx, cy, R - 3, 0, Math.PI * 2); x.strokeStyle = '#6b4a2a'; x.lineWidth = 10; x.stroke();
      });
    }
    /* 장미 스테인드글라스 — 뒷벽 십자가 위 (황동 테두리 + 빛무리 + 컬러 포인트라이트) */
    const rose = new THREE.Mesh(new THREE.CircleGeometry(2.05, 48), new THREE.MeshBasicMaterial({ map: roseTex(), transparent: true, alphaTest: 0.05 }));
    rose.position.set(0, 8.42, -12.48); scene.add(rose);
    add(new THREE.TorusGeometry(2.1, 0.13, 10, 48), M.woodDark, 0, 8.42, -12.42);
    const roseGlowMat = new THREE.SpriteMaterial({ map: glowTex(), color: 0xffb6dc, transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending });
    const roseGlow = new THREE.Sprite(roseGlowMat); roseGlow.scale.set(8.4, 8.4, 1); roseGlow.position.set(0, 8.42, -12.2); scene.add(roseGlow);
    const roseLight = new THREE.PointLight(0xff9ad8, 20, 24, 2); roseLight.position.set(0, 8.3, -10.4); scene.add(roseLight);
    /* 고딕 아치 — 창문 위 반원 아치 몰딩(양쪽 벽 5베이) + 상단 뾰족 아치 리브 */
    const archGeo = new THREE.TorusGeometry(1.08, 0.09, 6, 18, Math.PI);
    [-8.6, -4.2, 0.2, 4.6, 8.6].forEach((z) => {
      [-1, 1].forEach((side) => {
        const am = new THREE.Mesh(archGeo, M.woodDark);
        am.position.set(side * 7.06, 5.9, z); am.rotation.y = side > 0 ? -Math.PI / 2 : Math.PI / 2; am.rotation.z = 0;
        am.scale.set(1, 1.5, 1); scene.add(am);
      });
    });
    [-9.2, -4.4, 0.4, 5.2, 9.2].forEach((z) => {
      const rib = new THREE.Mesh(new THREE.TorusGeometry(2.4, 0.14, 8, 22, Math.PI * 0.72), M.wall2);
      rib.position.set(0, 9.6, z); rib.rotation.set(0, 0, Math.PI * 0.14); rib.scale.set(2.9, 1.25, 1); scene.add(rib);
    });
    /* 황금 제단 십자가 — 제단 위 작은 십자가 (은은한 금빛 발광) */
    add(B(0.16, 1.05, 0.1), M.gold, 0, 2.15, -8.86);
    add(B(0.62, 0.16, 0.1), M.gold, 0, 2.34, -8.86);
    const altarCrossGlowMat = new THREE.SpriteMaterial({ map: glowTex(), color: 0xffe08a, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending });
    const altarCrossGlow = new THREE.Sprite(altarCrossGlowMat); altarCrossGlow.scale.set(2.4, 2.4, 1); altarCrossGlow.position.set(0, 2.3, -8.7); scene.add(altarCrossGlow);
    /* 십자가 뒤 은은한 금빛 후광 (아치형) — 원형 장미창 완전 제거 */
    const halo = add(new THREE.PlaneGeometry(5.6, 8.0), new THREE.MeshBasicMaterial({ map: archHaloTex(), transparent: true, opacity: 0.66, depthWrite: false, blending: THREE.AdditiveBlending }), 0, 5.1, -12.46);
    /* 양쪽 따뜻한 우드 프레임 교회 창문 (은은한 아이보리/골드 빛) */
    const winTex = [churchWinTex(1), churchWinTex(2), churchWinTex(3)];
    const winMat = winTex.map((t) => new THREE.MeshBasicMaterial({ map: t, transparent: true, alphaTest: 0.05 }));
    const WZ = [-8.6, -4.2, 0.2, 4.6, 8.6];
    WZ.forEach((z, zi) => {
      [-1, 1].forEach((side) => {
        const mat = winMat[(zi + (side > 0 ? 1 : 0)) % winMat.length];
        const m = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 3.9), mat);
        m.position.set(side * 7.16, 3.92, z);
        m.rotation.y = side > 0 ? -Math.PI / 2 : Math.PI / 2;
        scene.add(m);
        add(B(0.16, 4.16, 0.16), M.woodDark, side * 7.06, 3.92, z - 0.96);
        add(B(0.16, 4.16, 0.16), M.woodDark, side * 7.06, 3.92, z + 0.96);
        add(B(0.16, 0.16, 2.08), M.woodDark, side * 7.06, 5.92, z);
        add(B(0.16, 0.16, 2.08), M.woodDark, side * 7.06, 1.92, z);
      });
    });
    /* 나무 장의자 2열 × 5줄 */
    CH_PEW_ROWS.forEach((z) => {
      [-1, 1].forEach((side) => {
        const cx = side * CH_PEW_CX;
        add(B(CH_PEW_W, 0.18, 0.66), M.wood, cx, 0.62, z);
        add(B(CH_PEW_W, 0.92, 0.14), M.wood, cx, 1.02, z - 0.34);
        add(B(CH_PEW_W, 0.06, 0.17), M.goldDim, cx, 1.5, z - 0.34);
        add(B(0.14, 0.62, 0.56), M.woodDark, cx - 1.6, 0.31, z);
        add(B(0.14, 0.62, 0.56), M.woodDark, cx + 1.6, 0.31, z);
        add(B(CH_PEW_W, 0.1, 0.1), M.woodDark, cx, 0.36, z + 0.42);
        /* v4.10.1 · 월넛 신자석 붉은 방석 */
        add(B(CH_PEW_W - 0.1, 0.055, 0.52), M.carpet, cx, 0.735, z + 0.02);
      });
    });
    /* 하늘에서 내려오는 은은한 금빛 빛줄기 */
    const beamTexture = beamTex();
    const beams = [];
    for (let i = 0; i < 5; i++) {
      const bm = new THREE.MeshBasicMaterial({ map: beamTexture, transparent: true, opacity: 0.27, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 13.5), bm);
      mesh.position.set(-2.9 + i * 1.45, 5.3, -6.6);
      mesh.rotation.x = -0.16; mesh.rotation.z = (i - 2) * 0.035; mesh.rotation.y = (i - 2) * 0.08;
      scene.add(mesh);
      beams.push({ mesh, mat: bm, ph: i * 1.1, rz: mesh.rotation.z });
    }
    /* ══ v4.10.1 · 장미창 컬러 빛쭐기 + 바닥 컬러 빛무리 ══ */
    const roseCols = [0xff5ea8, 0xffb45e, 0xfff07a, 0x6ee08a, 0x5ec8ff, 0x9a7bff];
    const roseBeams = [];
    for (let i = 0; i < 6; i++) {
      const rbm = new THREE.MeshBasicMaterial({ map: beamTexture, color: roseCols[i], transparent: true, opacity: 0.2, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
      const rmesh = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 12.6), rbm);
      rmesh.position.set(-2.5 + i * 1.0, 5.1, -7.3 - (i % 2) * 0.25);
      rmesh.rotation.x = -0.34; rmesh.rotation.z = (i - 2.5) * 0.055; rmesh.rotation.y = (i - 2.5) * 0.06;
      scene.add(rmesh); roseBeams.push({ mesh: rmesh, mat: rbm, rz: rmesh.rotation.z, ph: i * 0.9 });
    }
    const floorLightMat = [];
    [[-2.8, -4.4, 0xff5ea8], [-1.5, -3.4, 0xffb45e], [-0.1, -4.4, 0xfff07a], [1.5, -3.5, 0x6ee08a], [2.8, -4.5, 0x5ec8ff], [0.9, -1.6, 0x9a7bff]].forEach((fx) => {
      const fm = new THREE.MeshBasicMaterial({ map: glowTex(), color: fx[2], transparent: true, opacity: 0.32, depthWrite: false, blending: THREE.AdditiveBlending });
      const disc = new THREE.Mesh(new THREE.CircleGeometry(1.15, 28), fm);
      disc.rotation.x = -Math.PI / 2; disc.position.set(fx[0], 0.029, fx[1]); disc.scale.set(1.25, 0.9, 1); scene.add(disc);
      floorLightMat.push(fm);
    });
    /* ══ v4.10.1 · 황동 아멘 종 (제단 오른쪽) ══ */
    const bellG = new THREE.Group(); bellG.position.set(3.15, 0.5, -8.5); scene.add(bellG);
    [-0.42, 0.42].forEach((bx) => { const fr = new THREE.Mesh(B(0.14, 1.9, 0.14), M.woodDark); fr.position.set(bx, 0.95, 0); bellG.add(fr); });
    const bellTop = new THREE.Mesh(B(1.1, 0.14, 0.2), M.woodDark); bellTop.position.set(0, 1.9, 0); bellG.add(bellTop);
    const brassMat = new THREE.MeshStandardMaterial({ color: 0xd9a13a, metalness: 0.85, roughness: 0.28, emissive: 0x5a3a08, emissiveIntensity: 0.45 });
    const bellPivot = new THREE.Group(); bellPivot.position.set(0, 1.86, 0); bellG.add(bellPivot);
    const bellBody = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.36, 0.52, 20), brassMat); bellBody.position.y = -0.42; bellPivot.add(bellBody);
    const bellSkirt = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.05, 8, 22), brassMat); bellSkirt.rotation.x = Math.PI / 2; bellSkirt.position.y = -0.68; bellPivot.add(bellSkirt);
    const bellCap = new THREE.Mesh(SP(0.17, 12, 8), brassMat); bellCap.position.y = -0.14; bellPivot.add(bellCap);
    const bellClap = new THREE.Mesh(SP(0.075, 8, 6), M.goldDim); bellClap.position.y = -0.74; bellPivot.add(bellClap);
    const bellCord = new THREE.Mesh(C(0.02, 0.02, 0.55, 6), M.carpet); bellCord.position.y = -1.0; bellPivot.add(bellCord);
    /* ══ v4.10.1 · 촛불대 (왼쪽 벽 쪽 3단 촛불 선반) ══ */
    const candleRack = new THREE.Group(); candleRack.position.set(-5.55, 0, -3.3); scene.add(candleRack);
    const crBack = new THREE.Mesh(B(0.1, 1.5, 1.7), M.woodDark); crBack.position.set(-0.2, 0.75, 0); candleRack.add(crBack);
    const candles = [];
    [0.5, 0.95, 1.4].forEach((ty, ti) => {
      const shelf = new THREE.Mesh(B(0.34, 0.06, 1.6), M.wood); shelf.position.set(0, ty, 0); candleRack.add(shelf);
      for (let k = 0; k < 6; k++) {
        const wz = -0.62 + k * 0.25;
        const cnd = new THREE.Mesh(C(0.035, 0.04, 0.2 + ((k + ti) % 3) * 0.05, 8), M.paper); cnd.position.set(0.03, ty + 0.13, wz); candleRack.add(cnd);
        const fl = new THREE.Mesh(CN(0.035, 0.12, 6), new THREE.MeshBasicMaterial({ color: 0xffc65a, transparent: true, opacity: 0 })); fl.position.set(0.03, ty + 0.3, wz); candleRack.add(fl);
        const fg = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex(), color: 0xffc46a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); fg.scale.set(0.55, 0.55, 1); fg.position.set(0.03, ty + 0.3, wz); candleRack.add(fg);
        candles.push({ fl: fl, fg: fg, ph: k * 0.7 + ti });
      }
    });
    const candleLight = new THREE.PointLight(0xffb45a, 0, 9, 2); candleLight.position.set(-5.2, 1.7, -3.3); scene.add(candleLight);
    /* ══ v4.10.1 · 3D 황금 말씀 함 (제단 왼쪽 · 열리면 빛쭐기 + 두루마리) ══ */
    const vboxG = new THREE.Group(); vboxG.position.set(CH_VBOX.x, 0.5, CH_VBOX.z); scene.add(vboxG);
    const vbGoldMat = new THREE.MeshStandardMaterial({ color: 0xffd77a, emissive: 0xffb23c, emissiveIntensity: 0.7, metalness: 0.75, roughness: 0.25 });
    const vbBase = new THREE.Mesh(B(1.08, 0.62, 0.76), vbGoldMat); vbBase.position.y = 0.31; vboxG.add(vbBase);
    const vbTrim = new THREE.Mesh(B(1.16, 0.08, 0.84), M.woodDark); vbTrim.position.y = 0.04; vboxG.add(vbTrim);
    const vbBand = new THREE.Mesh(B(1.1, 0.09, 0.78), M.goldDim); vbBand.position.y = 0.62; vboxG.add(vbBand);
    const vbEmblem = new THREE.Mesh(B(0.07, 0.24, 0.03), M.paper); vbEmblem.position.set(0, 0.38, 0.39); vboxG.add(vbEmblem);
    const vbEmblem2 = new THREE.Mesh(B(0.17, 0.07, 0.03), M.paper); vbEmblem2.position.set(0, 0.43, 0.39); vboxG.add(vbEmblem2);
    const vbLid = new THREE.Group(); vbLid.position.set(0, 0.66, -0.38); vboxG.add(vbLid);
    const vbLidMesh = new THREE.Mesh(B(1.1, 0.14, 0.78), vbGoldMat); vbLidMesh.position.set(0, 0.07, 0.38); vbLid.add(vbLidMesh);
    const vbLidGem = new THREE.Mesh(SP(0.09, 10, 8), M.paper); vbLidGem.position.set(0, 0.16, 0.38); vbLid.add(vbLidGem);
    const vbScroll = new THREE.Mesh(C(0.085, 0.085, 0.72, 12), M.paper); vbScroll.rotation.z = Math.PI / 2; vbScroll.position.set(0, 0.5, 0); vbScroll.visible = false; vboxG.add(vbScroll);
    const vbBeamMat = new THREE.MeshBasicMaterial({ map: beamTexture, color: 0xffe38c, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const vbBeam = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.62, 4.4, 20, 1, true), vbBeamMat); vbBeam.position.set(0, 2.4, 0); vbBeam.visible = false; vboxG.add(vbBeam);
    const vbGlowMat = new THREE.SpriteMaterial({ map: glowTex(), color: 0xffe089, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const vbGlow = new THREE.Sprite(vbGlowMat); vbGlow.scale.set(2.8, 2.8, 1); vbGlow.position.set(0, 0.7, 0.1); vboxG.add(vbGlow);
    const vbLight = new THREE.PointLight(0xffdf8a, 0, 8, 2); vbLight.position.set(0, 1.2, 0.3); vboxG.add(vbLight);
    /* 🌤️ v4.10.1 · 공용 실시간 날씨 리그 (비·축제) */
    const wRig = spWeatherRig(THREE, scene, { getMode: function () { return W.weather || 'clear'; }, renderer: renderer, exposure: renderer.toneMappingExposure, rainBox: { x0: -7.4, x1: 7.4, y0: 0.8, y1: 13, z0: -12, z1: 10 }, fwBox: { x0: -5, x1: 5, y0: 5.5, y1: 9.5, z0: -11, z1: -1 } });
    /* 제단 앞 빛나는 기도 존 — 금빛 링 + 은은한 빛무리 */
    const zoneMat = new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending });
    const zoneRing = new THREE.Mesh(new THREE.RingGeometry(1.6, 1.78, 48), zoneMat);
    zoneRing.rotation.x = -Math.PI / 2; zoneRing.position.set(CH_PRAY_ZONE.x, 0.04, CH_PRAY_ZONE.z); scene.add(zoneRing);
    const zoneDisc = new THREE.Mesh(new THREE.CircleGeometry(1.6, 48), new THREE.MeshBasicMaterial({ map: glowTex(), transparent: true, opacity: 0.2, depthWrite: false, blending: THREE.AdditiveBlending }));
    zoneDisc.rotation.x = -Math.PI / 2; zoneDisc.position.set(CH_PRAY_ZONE.x, 0.035, CH_PRAY_ZONE.z); scene.add(zoneDisc);
    /* 조명 — 따뜻한 교회 조명 + 강단 스포트라이트 */
    scene.add(new THREE.AmbientLight(0xb09a80, 1.5));
    scene.add(new THREE.HemisphereLight(0xffe9c4, 0x2a1c12, 1.25));
    const sun = new THREE.DirectionalLight(0xffe8cc, 2.8); sun.position.set(2, 14, 8); scene.add(sun);
    const altarLight = new THREE.PointLight(0xffd9a0, 34, 26, 2); altarLight.position.set(0, 3.4, -8.2); scene.add(altarLight);
    const crossLight = new THREE.PointLight(0xffd27a, 34, 22, 2); crossLight.position.set(0, 5.4, -10.8); scene.add(crossLight);
    const pulpitSpot = new THREE.SpotLight(0xffe6b8, 60, 34, 0.62, 0.7, 1.3);
    pulpitSpot.position.set(0, 12, -4.5); pulpitSpot.target.position.set(0, 1.6, -8.7); scene.add(pulpitSpot); scene.add(pulpitSpot.target);

    /* v4.9.4 · 🕊️ 성령강림 — 천장에서 강단·성도 위로 쏟아지는 환한 금빛·백색 빛기둥 + 하얀 비둘기 + 🔔 아멘 종 바닥 파동 */
    const holyPillarMat = new THREE.MeshBasicMaterial({ map: beamTexture, color: 0xffe2a0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const holyPillar = new THREE.Mesh(new THREE.CylinderGeometry(1.9, 5.0, 11.4, 28, 1, true), holyPillarMat);
    holyPillar.position.set(0, 5.4, -3.0); scene.add(holyPillar);
    const holyCoreMat = new THREE.MeshBasicMaterial({ color: 0xfff2cc, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const holyCore = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 1.3, 11.4, 20, 1, true), holyCoreMat);
    holyCore.position.set(0, 5.4, -3.0); scene.add(holyCore);
    const holyFloorMat = new THREE.MeshBasicMaterial({ map: glowTex(), color: 0xffe6a8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const holyFloor = new THREE.Mesh(new THREE.CircleGeometry(4.6, 48), holyFloorMat);
    holyFloor.rotation.x = -Math.PI / 2; holyFloor.position.set(0, 0.045, -4.2); scene.add(holyFloor);
    const holyLight = new THREE.PointLight(0xfff2cc, 0, 30, 2); holyLight.position.set(0, 5.2, -4.0); scene.add(holyLight);
    /* 하얀 비둘기 — 빛을 타고 하늘에서 내려와 머문다 */
    const dove = new THREE.Group(); dove.visible = false; scene.add(dove);
    const doveWhite = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff4d6, emissiveIntensity: 0.85, roughness: 0.4, transparent: true, opacity: 1 });
    const doveBody = new THREE.Mesh(SP(0.28, 16, 12), doveWhite); doveBody.scale.set(1, 0.85, 1.5); dove.add(doveBody);
    const doveHead = new THREE.Mesh(SP(0.15, 12, 10), doveWhite); doveHead.position.set(0, 0.17, 0.32); dove.add(doveHead);
    const doveBeak = new THREE.Mesh(CN(0.045, 0.16, 6), new THREE.MeshStandardMaterial({ color: 0xf2a93b, emissive: 0xd98a1c, emissiveIntensity: 0.6 }));
    doveBeak.rotation.x = Math.PI / 2; doveBeak.position.set(0, 0.15, 0.5); dove.add(doveBeak);
    const doveTail = new THREE.Mesh(CN(0.17, 0.32, 5), doveWhite); doveTail.rotation.x = -Math.PI / 2; doveTail.position.set(0, 0.02, -0.42); dove.add(doveTail);
    const doveWingMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 1, side: THREE.DoubleSide });
    const doveWingL = new THREE.Mesh(new THREE.PlaneGeometry(0.88, 0.42), doveWingMat); doveWingL.position.set(-0.43, 0.06, 0); dove.add(doveWingL);
    const doveWingR = new THREE.Mesh(new THREE.PlaneGeometry(0.88, 0.42), doveWingMat); doveWingR.position.set(0.43, 0.06, 0); dove.add(doveWingR);
    const doveGlowMat = new THREE.SpriteMaterial({ map: glowTex(), color: 0xfff0c4, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending });
    const doveGlow = new THREE.Sprite(doveGlowMat); doveGlow.scale.set(3.0, 3.0, 1); dove.add(doveGlow);
    /* 🔔 아멘 종 바닥 금빛 파동 링 2겹 */
    const bellRings = [];
    for (let bi = 0; bi < 2; bi++) {
      const br = new THREE.Mesh(new THREE.RingGeometry(0.94, 1.0, 56), new THREE.MeshBasicMaterial({ color: 0xffd66e, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
      br.rotation.x = -Math.PI / 2; br.position.set(0, 0.06, -4.5); br.visible = false; scene.add(br); bellRings.push(br);
    }

    /* ── 캐릭터 리그 — v4.9.6 · 공용 spBuildAntRig(예배당·법당·한강 공유 · 남/여 외형) + 예배당 전용 성령의 불꽃 ── */
    const rigs = [];
    function buildRig(outfit, isMe, sex, style) {
      const rig = spBuildAntRig(THREE, scene, {
        outfit, isMe, sex: sex || (isMe ? spSex() : 'male'),
        skin: M.skin, dark: M.dark,
        maleCol: 0x2f6fd8, femaleCol: 0xc77ab8,
        style: style || undefined,
      });
      const g = rig.g;
      /* v4.9.4 · 🕊️ 성령의 불꽃 — 머리 위 금빛 불꽃 (성령강림 때 점등) */
      const flame = new THREE.Group(); flame.position.set(0, 2.06, 0.02); flame.visible = false;
      const flOuterMat = new THREE.MeshBasicMaterial({ color: 0xff9d2e, transparent: true, opacity: 0.9, depthWrite: false, blending: THREE.AdditiveBlending });
      const flOuter = new THREE.Mesh(CN(0.10, 0.30, 8), flOuterMat); flOuter.position.y = 0.13; flame.add(flOuter);
      const flInnerMat = new THREE.MeshBasicMaterial({ color: 0xfff3b0, transparent: true, opacity: 0.95, depthWrite: false, blending: THREE.AdditiveBlending });
      const flInner = new THREE.Mesh(CN(0.05, 0.19, 8), flInnerMat); flInner.position.y = 0.09; flame.add(flInner);
      const flGlowMat = new THREE.SpriteMaterial({ map: glowTex(), color: 0xffc46a, transparent: true, opacity: 0.7, depthWrite: false, blending: THREE.AdditiveBlending });
      const flGlow = new THREE.Sprite(flGlowMat); flGlow.scale.set(0.8, 0.8, 1); flGlow.position.y = 0.1; flame.add(flGlow);
      rig.body.add(flame);
      rig.flame = flame; rig.flOuterMat = flOuterMat; rig.flInnerMat = flInnerMat; rig.flGlowMat = flGlowMat;
      return rig;
    }
    rigs.push(buildRig(0x2f6fd8, true));
    W.npcs.forEach((n, i) => rigs.push(buildRig(n.outfit, false, n.sex, avRandNpcStyle(i + 1))));

    /* 금빛 파티클 (하늘로 솟구침) */
    const P_MAX = 170;
    const pPos = new Float32Array(P_MAX * 3);
    for (let i = 0; i < P_MAX; i++) pPos[i * 3 + 1] = -100;
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
    const pMat = new THREE.PointsMaterial({ color: 0xffd98a, size: 0.2, transparent: true, opacity: 0.95, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
    const points = new THREE.Points(pGeo, pMat);
    points.frustumCulled = false;
    scene.add(points);

    function poseRig(rig, c) {
      const k = Math.max(0, Math.min(1, c.pray || 0));
      const kk = k * k * (3 - 2 * k);
      const s = Math.max(0, Math.min(1, c.sit || 0));
      const ss = s * s * (3 - 2 * s);
      const pr = Math.max(0, Math.min(1, c.praise || 0));
      const pp = pr * pr * (3 - 2 * pr);
      const sg0 = Math.max(0, Math.min(1, c.sing || 0));
      const sg = sg0 * sg0 * (3 - 2 * sg0);
      const t = W.time, ph = c.ph || 0;
      const singWave = Math.sin(t * 4.2 + ph);
      const moving = !!c.moving && kk < 0.08 && ss < 0.1 && pp < 0.1 && sg < 0.1;
      const sw = moving ? Math.sin(c.walk) * 0.55 : 0;
      /* v4.9.3b · 가만히 서 있는 캐릭터 — 숨쉬기 + 고개 살짝 움직이기 */
      const idleAmt = 1 - Math.min(1, kk + pp * 0.7 + ss * 0.5 + sg * 0.7 + (moving ? 1 : 0));
      const breath = Math.sin(t * 1.6 + ph) * 0.018 * idleAmt;
      const bob = (moving ? Math.abs(Math.sin(c.walk)) * 0.05 : 0) + breath;
      rig.g.position.set(c.x, -0.3 * kk + bob + 0.22 * ss + Math.abs(singWave) * 0.06 * sg, c.z);
      rig.g.rotation.y = c.dir;
      rig.g.rotation.z = Math.sin(t * 2.3 + ph) * 0.045 * pp + Math.sin(t * 2.6 + ph) * 0.12 * sg;
      const legSwing = sw * (1 - kk) * (1 - ss) * (1 - pp) * (1 - sg);
      rig.legL.rotation.x = legSwing + 1.3 * kk - (Math.PI / 2) * ss;
      rig.legR.rotation.x = -legSwing + 1.3 * kk - (Math.PI / 2) * ss;
      /* 🙏 무릎 꿇기(-1.4) · 🪑 앉기(무릎 위 -0.55) · 🙌 할렐루야(양팔 높이 -π + 좌우 흔들) · 🎵 찬양(리듬 타며 번갈아 흔들기) */
      const praiseWave = Math.sin(t * 3.2 + ph) * 0.26 * pp;
      const armBase = -sw * 0.85 * (1 - kk) * (1 - ss) * (1 - pp) * (1 - sg) - 1.4 * kk - 0.55 * ss - (Math.PI * 0.96) * pp + praiseWave;
      const singL = (0.7 + 0.42 * singWave) * sg, singR = (0.7 - 0.42 * singWave) * sg;
      rig.armL.rotation.x = armBase - singL;
      rig.armR.rotation.x = armBase - praiseWave * 0.5 - singR;
      rig.armL.rotation.z = ((0.1 + 0.72 * kk) * (1 - pp) + (-0.18 + Math.sin(t * 3.2 + ph) * 0.22) * pp) * (1 - sg) - 0.5 * sg;
      rig.armR.rotation.z = ((-0.1 - 0.72 * kk) * (1 - pp) + (0.18 + Math.sin(t * 3.2 + ph) * 0.22) * pp) * (1 - sg) + 0.5 * sg;
      rig.head.rotation.x = 0.34 * kk + 0.06 * ss - 0.28 * pp + Math.sin(t * 1.25 + ph) * 0.045 * idleAmt + singWave * 0.085 * sg;
      rig.head.rotation.y = Math.sin(t * 0.62 + ph) * 0.24 * idleAmt + Math.sin(t * 2.6 + ph) * 0.1 * sg;
      rig.torso.scale.y = 1 - 0.08 * kk - 0.03 * ss + breath * 1.2;
    }

    function project(x, y, z) {
      const v = new THREE.Vector3(x, y, z).project(camera);
      return { x: (v.x * 0.5 + 0.5) * D.w, y: (-v.y * 0.5 + 0.5) * D.h, visible: v.z > -1 && v.z < 1 };
    }

    /* v4.10.1 · 자유 카메라 (360° 회전 · 틸트 · 줌) */
    const fcCam = spFreeCam(THREE, canvas, { minAbs: 3.2, maxAbs: 42 });
    const camBase = new THREE.Vector3(); const camTarget = new THREE.Vector3();
    function fit() {
      const a = D.w / Math.max(1, D.h);
      camera.aspect = a;
      if (a >= 1.25) { camera.fov = 46; camera.position.set(0, 8.2, 19.5); camTarget.set(0, 2.6, -4.5); }
      else if (a >= 0.85) { camera.fov = 50; camera.position.set(0, 10.2, 23.5); camTarget.set(0, 2.2, -4.3); }
      else { camera.fov = 54; camera.position.set(0, 12.6, 27.5); camTarget.set(0, 1.8, -4.0); }
      camBase.copy(camera.position); camera.lookAt(camTarget);
      camera.updateProjectionMatrix();
    }

    const api = {
      mode: 'webgl', gl: renderer.getContext(),
      resize(w, h) {
        D.w = Math.max(1, w); D.h = Math.max(1, h);
        renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
        renderer.setSize(D.w, D.h, false);
        fit();
      },
      project,
      setSex(sex) { spApplySex(rigs[0], sex); },
      setStyle(st) { try { avApplyStyleSp(rigs[0], st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { const r = rigs[0]; return { cloth: r.cloth.color.getHexString(), hair: r.hairMat ? r.hairMat.color.getHexString() : '', acc: r.acc ? { headset: r.acc.headset.visible, glasses: r.acc.glasses.visible, sun: r.acc.sun.visible, crown: r.acc.crown.visible } : null }; },
      camZoom(f) { fcCam.zoomBy(f); },
      camReset() { fcCam.reset(); },
      camState() { return { yaw: Math.round(fcCam.yaw * 100) / 100, pitch: Math.round(fcCam.pitch * 100) / 100, zoom: Math.round(fcCam.zoom * 100) / 100 }; },
      getYaw() { return fcCam.getYaw(); },
      get camera() { return camera; },
      dispose() { try { renderer.dispose(); } catch (_) {} },
      /* v4.9.3b · 캡처 직전 같은 프레임에서 renderer.render 재호출 — WebGL 버퍼가 검게 나오지 않게 */
      snap() { try { api.render(); } catch (_) {} return canvas; },
      render(dt) {
        const t = W.time, boost = W.candleBoost, wdt = dt || 0.016;
        /* 캐릭터 포즈 */
        poseRig(rigs[0], W.player);
        for (let i = 0; i < W.npcs.length; i++) if (rigs[i + 1]) poseRig(rigs[i + 1], W.npcs[i]);
        /* v4.9.3b · 강단 스포트라이트 일렁임 + 기도/찬양 시 밝아짐 (촛불 제거) */
        zoneMat.opacity = 0.28 + 0.14 * Math.sin(t * 2.2) + 0.34 * boost;
        zoneDisc.material.opacity = 0.16 + 0.08 * Math.sin(t * 2.2) + 0.26 * boost;
        altarLight.intensity = 24 + 56 * boost + 4 * Math.sin(t * 2.1);
        pulpitSpot.intensity = 52 + 46 * boost + 4 * Math.sin(t * 1.7);
        crossLight.intensity = 30 + 8 * Math.sin(t * 1.8) + 14 * boost;
        M.gold.emissiveIntensity = 1.0 + 0.2 * Math.sin(t * 2.2) + 0.35 * boost;
        halo.material.opacity = 0.72 + 0.1 * Math.sin(t * 1.6) + 0.24 * boost;
        for (let i = 0; i < beams.length; i++) {
          const b = beams[i];
          b.mat.opacity = 0.24 + 0.06 * Math.sin(t * 0.7 + b.ph) + 0.12 * boost;
          b.mesh.rotation.z = b.rz + Math.sin(t * 0.25 + b.ph) * 0.02;
        }
        /* v4.9.4 · 🕊️ 성령강림 — 금빛·백색 빛기둥 + 하얀 비둘기 + 성령의 불꽃 · 🔔 아멘 종 바닥 금빛 파동 */
        const holy = Math.max(0, Math.min(1, W.holy || 0));
        const hb = holy * (0.92 + 0.08 * Math.sin(t * 5.1));
        holyPillarMat.opacity = 0.19 * hb;
        holyPillar.rotation.y = t * 0.25;
        holyPillar.scale.set(1 + 0.04 * Math.sin(t * 2.2), 1, 1 + 0.04 * Math.sin(t * 2.2));
        holyCoreMat.opacity = 0.24 * hb;
        holyCore.scale.set(1, 1, 1 + 0.06 * Math.sin(t * 3.1));
        holyFloorMat.opacity = 0.4 * hb;
        holyFloor.scale.setScalar(1 + 0.05 * Math.sin(t * 2.4));
        holyLight.intensity = 40 * hb;
        const doveShow = holy > 0.02;
        dove.visible = doveShow;
        if (doveShow) {
          const hprog = Math.min(1, (W.holyT || 0) / 4.8);
          const hease = 1 - Math.pow(1 - hprog, 3);
          const dvy = 10.3 - 6.8 * hease + Math.sin(t * 2.2) * 0.12 + (1 - holy) * 2.2;
          dove.position.set(Math.sin(t * 0.7) * 0.55, dvy, 1.1 + Math.sin(t * 0.8) * 0.45);
          dove.rotation.y = Math.sin(t * 1.3) * 0.35;
          dove.rotation.x = 0.16 + Math.sin(t * 2.4) * 0.05;
          const dflap = Math.sin(t * 9) * 0.72;
          doveWingL.rotation.z = 0.22 + dflap;
          doveWingR.rotation.z = -0.22 - dflap;
          doveWingMat.opacity = Math.min(1, holy * 1.1);
          doveWhite.opacity = Math.min(1, holy * 1.1);
          doveGlowMat.opacity = 0.8 * Math.min(1, holy * 1.1);
          dove.scale.setScalar(1.12 + 0.34 * Math.min(1, holy * 1.2));
        }
        for (let i = 0; i < rigs.length; i++) {
          const rg = rigs[i];
          if (!rg.flame) continue;
          rg.flame.visible = holy > 0.05;
          if (!rg.flame.visible) continue;
          const fk = 0.86 + 0.16 * Math.sin(t * 12 + i * 1.8);
          rg.flame.scale.set(0.9 + 0.1 * Math.sin(t * 9 + i), fk, 0.9);
          rg.flame.rotation.y = t * 2.4 + i;
          rg.flOuterMat.opacity = 0.92 * holy;
          rg.flInnerMat.opacity = 0.96 * holy;
          rg.flGlowMat.opacity = 0.72 * holy;
        }
        if (W.bellT >= 0) {
          const bAge = t - W.bellT;
          for (let bi = 0; bi < bellRings.length; bi++) {
            const br = bellRings[bi];
            const ag = bAge - bi * 0.28;
            if (ag < 0 || ag > 1.75) { br.visible = false; continue; }
            br.visible = true;
            const rr = 0.55 + ag * 3.6;
            br.scale.set(rr, rr, 1);
            br.material.opacity = Math.max(0, 0.85 * (1 - ag / 1.75));
          }
        } else {
          for (let bi = 0; bi < bellRings.length; bi++) bellRings[bi].visible = false;
        }
        /* 파티클 */
        const n = Math.min(P_MAX, W.particles.length);
        for (let i = 0; i < P_MAX; i++) {
          if (i < n) { const q = W.particles[i]; pPos[i * 3] = q.x; pPos[i * 3 + 1] = q.y; pPos[i * 3 + 2] = q.z; }
          else pPos[i * 3 + 1] = -100;
        }
        pGeo.attributes.position.needsUpdate = true;
        pMat.size = 0.17 + 0.05 * Math.sin(t * 7) + 0.06 * boost;
        /* ══ v4.10.1 · 예배당 리마스터 — 장미창 빛 · 촛불 · 황동 아멘 종 · 3D 황금 말씀 함 ══ */
        roseGlowMat.opacity = 0.42 + 0.12 * Math.sin(t * 1.3);
        roseLight.intensity = 16 + 6 * Math.sin(t * 1.7);
        for (let i = 0; i < roseBeams.length; i++) {
          const rb = roseBeams[i]; rb.mat.opacity = 0.16 + 0.07 * Math.sin(t * 0.8 + rb.ph) + 0.05 * boost;
          rb.mesh.rotation.z = rb.rz + Math.sin(t * 0.3 + rb.ph) * 0.012;
        }
        for (let i = 0; i < floorLightMat.length; i++) floorLightMat[i].opacity = 0.26 + 0.1 * Math.sin(t * 0.9 + i * 1.3) + 0.06 * boost;
        const ck = Math.max(0, Math.min(1, W.candles || 0));
        for (let i = 0; i < candles.length; i++) {
          const cd = candles[i]; const fl2 = 0.78 + 0.22 * Math.sin(t * 9 + cd.ph * 3.1) * Math.sin(t * 3.7 + cd.ph);
          cd.fl.material.opacity = ck * 0.95; cd.fg.material.opacity = ck * 0.55 * fl2;
          cd.fl.scale.set(1, 0.85 + 0.25 * fl2, 1);
        }
        candleLight.intensity = (2 + 30 * ck) * (0.9 + 0.1 * Math.sin(t * 8.2));
        const bAge = (W.bellT >= 0) ? (t - W.bellT) : -1;
        bellPivot.rotation.z = (bAge >= 0 && bAge < 4) ? Math.sin(bAge * 8.5) * Math.exp(-bAge * 1.15) * 0.6 : 0;
        altarCrossGlowMat.opacity = 0.4 + 0.18 * Math.sin(t * 2.2) + 0.2 * boost;
        const vbS = W.vbox || { open: 0 };
        const vk = Math.max(0, Math.min(1, vbS.open || 0)); const ve = vk * vk * (3 - 2 * vk);
        vbLid.rotation.x = -1.95 * ve;
        vbLidGem.scale.setScalar(1 + 0.25 * ve * (0.5 + 0.5 * Math.sin(t * 7)));
        vbScroll.visible = ve > 0.04;
        if (vbScroll.visible) { vbScroll.position.y = 0.5 + 1.05 * ve + Math.sin(t * 2.2) * 0.07; vbScroll.rotation.y = t * 0.9; }
        vbBeam.visible = ve > 0.03; vbBeamMat.opacity = 0.42 * ve * (0.72 + 0.28 * Math.sin(t * 3.4));
        vbBeam.scale.set(0.55 + 0.45 * ve, 0.35 + 0.65 * ve, 0.55 + 0.45 * ve);
        vbGlowMat.opacity = 0.7 * ve * (0.85 + 0.15 * Math.sin(t * 4.2));
        vbLight.intensity = 44 * ve;
        vbGoldMat.emissiveIntensity = 0.6 + 0.22 * Math.sin(t * 2.0) + 0.55 * ve;
        wRig.update(wdt, t);
        fcCam.update(wdt); fcCam.apply(camera, camBase, camTarget);
        renderer.render(scene, camera);
      },
    };
    return api;
  }

  /* ── ⛪ 기도예배당 컨트롤러 — DOM 오버레이(라벨·말풍선·조이스틱·전체화면) + 월드 스텝 ── */
  function mountPrayerChurch(host, opts) {
    const o = opts || {};
    host.classList.add('w480-pr-church');
    if (o.flat) host.classList.add('w480-pr-church-flat');
    host.innerHTML = `
      <div class="w480-pr-churchbar">
        <b class="w480-pr-churchttl">⛪ ${esc(T('chTitle'))}</b>
        <span class="w480-pr-churchsub">${esc(T('chSub'))}</span>
        <button type="button" class="w480-pr-mutebtn" aria-label="${esc(T('chMute'))}" title="${esc(T('chMute'))}" aria-pressed="false">🔊</button>
        <button type="button" class="w480-pr-capbtn" aria-label="${esc(T('capAria'))}" title="${esc(T('capAria'))}">📷</button>
        <button type="button" class="w480-pr-fsbtn" aria-pressed="false">⛶ ${esc(T('chFull'))}</button>
      </div>
      <div class="w480-pr-3d">
        <canvas class="w480-pr-cv" aria-label="${esc(T('chTitle'))}"></canvas>
        <div class="w480-pr-tags"></div>
        <div class="w480-vbox-card" hidden>
          <div class="w480-vbox-hd"><b>📜 <span class="w480-vbox-ttl"></span></b><button type="button" class="w480-vbox-x" aria-label="${esc(T('vboxClose'))}">✕</button></div>
          <div class="w480-vbox-ref"></div>
          <p class="w480-vbox-text"></p>
          <p class="w480-vbox-med"></p>
          <div class="w480-vbox-acts">
            <button type="button" class="w480-vbox-copy">${esc(T('vboxCopy'))}</button>
            <button type="button" class="w480-vbox-again">${esc(T('vboxAgain'))}</button>
            <button type="button" class="w480-vbox-save">${esc(T('vboxSave'))}</button>
          </div>
        </div>
        <div class="w480-pr-joy" role="application" aria-label="${esc(T('chJoy'))}"><span class="w480-pr-joy-base" aria-hidden="true"></span><div class="w480-pr-joy-knob"></div></div>
        <div class="w480-pr-3dhint">${esc(T('chHint'))}</div>
        <div class="w480-pr-3dload">${esc(T('chLoading'))}</div>
      </div>
      <div class="w480-pr-ctl" role="group" aria-label="${esc(T('chCtl'))}">
        <button type="button" class="w480-actbtn" data-act="kneel" aria-pressed="false">🙏 <span>${esc(T('chKneel'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="candle" aria-pressed="false">🕯️ <span>${esc(T('chCandle'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="organ" aria-pressed="false">🎹 <span>${esc(T('chOrgan'))}</span></button>
        <button type="button" class="w480-actbtn w480-act-bell" data-act="bell" aria-pressed="false">🔔 <span>${esc(T('chBell'))}</span></button>
        <button type="button" class="w480-actbtn w480-act-vbox" data-act="verse" aria-pressed="false">📜 <span>${esc(T('chVerseBox'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="sit" aria-pressed="false">🪑 <span>${esc(T('chSit'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="praise" aria-pressed="false">🙌 <span>${esc(T('chPraise'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="sing" aria-pressed="false">🎵 <span>${esc(T('chSing'))}</span></button>
        <button type="button" class="w480-actbtn w480-act-holy" data-act="holy" aria-pressed="false">🕊️ <span>${esc(T('chHoly'))}</span></button>
      </div>`;
    if (o.flat) { const bh = host.querySelector('.w480-pr-churchbar'); if (bh) bh.remove(); }
    const stageEl = host.querySelector('.w480-pr-3d');
    const cv = host.querySelector('.w480-pr-cv');
    const tagsEl = host.querySelector('.w480-pr-tags');
    const joyEl = host.querySelector('.w480-pr-joy');
    const knobEl = host.querySelector('.w480-pr-joy-knob');
    const loadEl = host.querySelector('.w480-pr-3dload');
    const fsBtn = host.querySelector('.w480-pr-fsbtn');
    const capBtn = host.querySelector('.w480-pr-capbtn');
    const muteBtn = host.querySelector('.w480-pr-mutebtn');
    const ttlEl = host.querySelector('.w480-pr-churchttl');
    const subEl = host.querySelector('.w480-pr-churchsub');
    const hintEl = host.querySelector('.w480-pr-3dhint');
    /* v4.10.1 · 3D 황금 말씀 함 플로팅 카드 */
    const vboxCard = host.querySelector('.w480-vbox-card');
    const vboxTtl = host.querySelector('.w480-vbox-ttl');
    const vboxRefEl = host.querySelector('.w480-vbox-ref');
    const vboxTextEl = host.querySelector('.w480-vbox-text');
    const vboxMedEl = host.querySelector('.w480-vbox-med');
    const vboxCopyBtn = host.querySelector('.w480-vbox-copy');
    const vboxAgainBtn = host.querySelector('.w480-vbox-again');
    const vboxSaveBtn = host.querySelector('.w480-vbox-save');
    const vboxXBtn = host.querySelector('.w480-vbox-x');

    let alive = true, isFull = false, view = null, raf = 0, lastNow = 0, visible = true, ro = null, io = null;
    let fsParent = null, fsNext = null;
    const dims = { w: 320, h: 240 };

    const W = {
      time: 0, praying: false, prayT: 0, prayDur: 0, candleBoost: 0, zoneCool: 0, wasInZone: false, prayAcc: 0,
      /* v4.10.1 · 날씨 · 촛불 · 오르간 · 황금 말씀 함 */
      weather: 'clear', candles: 0, organT: -99,
      vbox: { open: 0, goal: 0, walk: false, card: false, i: -1, drawT: 0, redrawT: 0, snd: false, t: 0 },
      joy: { dx: 0, dy: 0, on: false },
      keys: { up: false, down: false, left: false, right: false },
      particles: [],
      /* v4.9.4 · 🕊️ 성령강림(빛기둥·비둘기·불꽃) · 🔔 아멘 종 파동 · NPC 말풍선은 한 번에 한 명만 */
      holy: 0, holyOn: false, holyT: 0, holyDur: 9.5, holyUntil: 0, holyAcc: 0,
      bellT: -1,
      bubbleNext: 1.8, bubbleShownAt: -99,
      /* v4.9.3b · player.act: '' | 'sit' | 'kneel' | 'praise' | 'sing' — pos blend(0..1)으로 3D/2D 자세 전환 */
      player: { x: 0, z: 7.4, dir: Math.PI, moving: false, walk: 0, pray: 0, praise: 0, sing: 0, sit: 0, act: '', seat: null, ph: 0.7 },
      npcs: CH_NPC_DEFS.map((d, i) => {
        const n = {
          nick: d.nick, outfit: d.outfit, sex: d.sex || 'male', x: d.x0, z: d.z0, dir: d.dir === undefined ? 0 : d.dir, state: d.state || 'walk', path: [],
          walk: Math.random() * 6, ph: i * 1.37 + 0.45, role: d.role || 'walker',
          pray: 0, praise: 0, sit: 0, prayT: 0, praiseT: 0, sitT: 0, moving: false, waitT: 2.5 + Math.random() * 4,
          bubble: '', bubbleOn: false, bubbleUntil: 0, seat: null, lastSeat: '',
        };
        if (n.state === 'sit' && d.seat) {
          const st = CH_SEATS.find((s) => s.id === d.seat);
          if (st) { n.seat = st; n.x = st.x; n.z = st.z; n.dir = st.dir; n.sit = 1; n.sitT = 12 + Math.random() * 10; }
        }
        if (n.state === 'pray') { n.pray = 1; n.prayT = 5 + Math.random() * 4; n.dir = Math.PI; }
        if (n.state === 'praise') { n.praise = 1; n.praiseT = 6 + Math.random() * 4; n.dir = Math.PI; }
        if (n.state === 'walk') { n.path = chPath({ x: n.x, z: n.z }, d.walkTo || { x: 0, z: 3.1 }); n.dir = Math.PI; }
        return n;
      }),
    };
    const player = W.player;

    /* 🏷️ 라벨·말풍선 DOM */
    const mkTag = (cls, html) => { const d = document.createElement('div'); d.className = 'w480-pr-tag' + (cls ? ' ' + cls : ''); d.innerHTML = html; tagsEl.appendChild(d); return d; };
    const playerTag = mkTag('w480-pr-tag-me', '<span></span>');
    const playerTagTxt = playerTag.querySelector('span');
    playerTagTxt.textContent = (o.getNick && o.getNick()) || T('chMe');
    const npcTags = [], npcBubs = [];
    W.npcs.forEach((n) => {
      npcTags.push(mkTag('', '<span>' + esc(n.nick) + '</span>'));
      const b = document.createElement('div'); b.className = 'w480-pr-bub'; tagsEl.appendChild(b);
      npcBubs.push(b);
    });

    function pickBubbleText(exclude) {
      const pool = (o.getPool && o.getPool()) || [];
      const cands = [];
      for (let i = 0; i < pool.length && i < 16; i++) {
        const tx = String(pool[i].text || '').trim();
        if (tx && tx !== exclude) cands.push(tx);
      }
      const src = cands.length ? cands : CH_FALLBACK_PRAYERS;
      return String(src[Math.floor(Math.random() * src.length)]).slice(0, 48);
    }
    /* v4.9.4 · NPC 말풍선 — 예배당 전체에서 한 번에 최대 1명 · 12~25초에 한 번만 · 진짜 사람처럼 짧고 담백하게 */
    let lastSay = '';
    function sayOne(n) {
      let pick = CH_SHORT_SAY[Math.floor(Math.random() * CH_SHORT_SAY.length)];
      if (pick === lastSay && CH_SHORT_SAY.length > 1) pick = CH_SHORT_SAY[(CH_SHORT_SAY.indexOf(pick) + 1 + Math.floor(Math.random() * (CH_SHORT_SAY.length - 1))) % CH_SHORT_SAY.length];
      lastSay = pick;
      n.bubble = pick; n.bubbleOn = true;
      n.bubbleUntil = W.time + 2.6 + Math.random() * 1.4;
      W.bubbleShownAt = W.time;
      W.bubbleNext = n.bubbleUntil + 9.4 + Math.random() * 11.2;   /* 시작 간격 약 12~25초 */
    }
    function maybeNpcBubble() {
      for (let i = 0; i < W.npcs.length; i++) {
        const n = W.npcs[i];
        if (n.bubbleOn && W.time >= n.bubbleUntil) n.bubbleOn = false;
        if (n.bubbleOn) return;               /* 한 번에 한 명만 */
      }
      if (W.time < W.bubbleNext) return;
      const cands = [];
      for (let i = 0; i < W.npcs.length; i++) {
        const st = W.npcs[i].state;
        if (st === 'pray' || st === 'praise' || st === 'idle' || st === 'sit') cands.push(i);
      }
      const who = cands.length ? cands[Math.floor(Math.random() * cands.length)] : Math.floor(Math.random() * W.npcs.length);
      if (W.npcs[who]) sayOne(W.npcs[who]);
    }
    const singBub = document.createElement('div');
    singBub.className = 'w480-pr-bub w480-pr-bub-sing'; tagsEl.appendChild(singBub);
    /* v4.10.1 · 내 캐릭터 말풍선 — singBub 재사용 */
    function say(txt, sec) { W.sayTxt = txt; W.sayUntil = W.time + (sec || 3.0); }
    function spawnParticles(n, x, z, big) {
      for (let i = 0; i < n; i++) {
        if (W.particles.length >= 168) break;
        const a = Math.random() * Math.PI * 2, r = Math.random() * (big ? 1.5 : 0.5);
        const life = 1.3 + Math.random() * 1.5;
        W.particles.push({
          x: x + Math.cos(a) * r, y: (big ? 1.55 : 1.05) + Math.random() * 0.9, z: z + Math.sin(a) * r * 0.6,
          vx: (Math.random() - 0.5) * 0.9, vy: 1.2 + Math.random() * 1.9, vz: (Math.random() - 0.5) * 0.5,
          g: 0.32, life: life, max: life, ph: Math.random() * 6.28,
        });
      }
    }
    function spawnBurst(n) {
      for (let i = 0; i < n; i++) {
        if (W.particles.length >= 168) break;
        const life = 1.5 + Math.random() * 1.5;
        W.particles.push({
          x: (Math.random() * 2 - 1) * 1.5, y: 1.7 + Math.random() * 0.7, z: -9.1 + (Math.random() - 0.5) * 0.7,
          vx: (Math.random() - 0.5) * 0.8, vy: 1.4 + Math.random() * 1.9, vz: (Math.random() - 0.5) * 0.6,
          g: 0.22, life: life, max: life, ph: Math.random() * 6.28,
        });
      }
    }

    /* ── v4.9.3b · 내 캐릭터 동작 3종(앉기·무릎 꿇기·할렐루야) → v4.9.4 · 🎵 찬양 · 🕊️ 성령강림 · 🔔 아멘 종 ── */
    const actBtns = Array.prototype.slice.call(host.querySelectorAll('.w480-actbtn'));
    function syncActBtns() {
      actBtns.forEach((b) => {
        const k = b.getAttribute('data-act');
        let on = false;
        if (k === 'holy') on = !!W.holyOn;
        else if (k === 'bell') on = W.bellT >= 0 && (W.time - W.bellT) < 1.6;
        else if (k === 'candle') on = W.candles > 0.5;
        else if (k === 'organ') on = (W.time - W.organT) < 2.4;
        else if (k === 'verse') on = !!(W.vbox && (W.vbox.card || W.vbox.walk));
        else on = player.act === k;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    function freeSeatFor(x, z, forNpc) {
      const used = {};
      W.npcs.forEach((m) => { if (m && (m.state === 'sit' || m.state === 'toSeat') && m.seat) used[m.seat.id] = 1; });
      if (player.act === 'sit' && player.seat) used[player.seat.id] = 1;
      let best = null, bd = 1e9;
      CH_SEATS.forEach((s) => {
        if (used[s.id]) return;
        if (forNpc && forNpc.lastSeat === s.id) return;
        const d = Math.hypot(s.x - x, s.z - z);
        if (d < bd) { bd = d; best = s; }
      });
      return best;
    }
    function standUpFromSit() {
      const st = player.seat;
      if (st) { player.x = st.aisleX; player.z = st.standZ; }
      player.seat = null;
    }
    function toggleAct(kind) {
      if (!alive) return;
      const p = player;
      if (kind === 'sit') {
        if (p.act === 'sit') { standUpFromSit(); p.act = ''; spFxSoftThud(150, 0.05); }
        else {
          const st = freeSeatFor(p.x, p.z, null);
          if (!st) return;
          W.praying = false; p.act = 'sit'; p.seat = st;
          spFxSoftThud(120, 0.08);
        }
      } else if (kind === 'kneel') {
        if (p.act === 'kneel') { p.act = ''; spFxSoftThud(140, 0.05); }
        else {
          if (p.act === 'sit') standUpFromSit();
          W.praying = false; p.act = 'kneel'; p.seat = null;
          spFxSoftThud(96, 0.10);
        }
      } else if (kind === 'praise') {
        if (p.act === 'praise') p.act = '';
        else {
          if (p.act === 'sit') standUpFromSit();
          W.praying = false; p.act = 'praise'; p.seat = null;
          spFxFanfare();
        }
      } else if (kind === 'sing') {
        /* v4.9.4 · 🎵 찬양 — 리듬 타며 몸·팔을 흔들고 머리 위 '♪ 찬양해요' 말풍선 */
        if (p.act === 'sing') p.act = '';
        else {
          if (p.act === 'sit') standUpFromSit();
          W.praying = false; p.act = 'sing'; p.seat = null;
          spFxWorship();
        }
      }
      syncActBtns();
    }
    /* v4.9.4 · 🕊️ 성령강림 — 천장의 금빛·백색 빛기둥, 하얀 비둘기, 머리 위 성령의 불꽃, 금빛 입자, 파이프오르간 화음 */
    function startPentecost() {
      if (!alive) return;
      W.holyOn = true; W.holyT = 0; W.holyUntil = W.time + W.holyDur;
      W.praying = false;
      spawnBurst(70);
      chPlayOrgan();
      syncActBtns();
      setTimeout(() => { if (alive) syncActBtns(); }, 300);
    }
    /* v4.9.4 · 🔔 아멘 종 — 은은한 종소리 + 예배당 바닥 금빛 파동 */
    function ringBell() {
      if (!alive) return;
      W.bellT = W.time;
      chPlayBell();
      spawnParticles(20, 0, -4.5, true);
      syncActBtns();
      setTimeout(() => { if (alive) syncActBtns(); }, 1700);
    }
    /* ══ v4.10.1 · 📜 3D 황금 말씀 함 — 제단 옆 황금 함으로 합친 오늘의 말씀 뽑기 ══ */
    function pickVerse(exclude) {
      let i = Math.floor(Math.random() * VERSES.length);
      if (VERSES.length > 1 && (i === exclude || i === W.vbox.i)) i = (i + 1 + Math.floor(Math.random() * (VERSES.length - 1))) % VERSES.length;
      return i;
    }
    function hideVboxCard() { if (vboxCard) { vboxCard.hidden = true; vboxCard.classList.remove('show'); } }
    function showVboxCard() {
      const v = VERSES[W.vbox.i] || VERSES[0];
      if (!vboxCard || !v) return;
      if (vboxTtl) vboxTtl.textContent = T('vboxRefLabel');
      if (vboxRefEl) vboxRefEl.textContent = v.ref;
      if (vboxTextEl) vboxTextEl.textContent = '“' + v.text + '”';
      if (vboxMedEl) vboxMedEl.textContent = '💡 ' + T('vboxMed') + ' · ' + v.med;
      vboxCard.hidden = false;
      vboxCard.classList.remove('show'); void vboxCard.offsetWidth; vboxCard.classList.add('show');
      try { store('verse.last', { day: kstYmd(), i: W.vbox.i }); } catch (_) {}
    }
    function triggerVboxOpen() {
      W.vbox.redrawT = 0; W.vbox.goal = 1; W.vbox.t = W.time; W.vbox.drawT = W.time + 0.55; W.vbox.snd = false;
    }
    function openVerseBox() {
      if (!alive) return;
      const vb = W.vbox;
      if (W.praying) W.praying = false;
      if (player.act === 'sit') standUpFromSit();
      player.act = '';
      hideVboxCard(); vb.card = false;
      vb.i = pickVerse(-1);
      const near = Math.hypot(player.x - CH_VBOX.spotX, player.z - CH_VBOX.spotZ) <= 0.55;
      if (near) triggerVboxOpen();
      else { vb.walk = true; vb.goal = 0; vb.open = 0; }
      say(T('vboxOpening'), 2.4);
      syncActBtns();
    }
    function redrawVerse() {
      if (!alive) return;
      const vb = W.vbox;
      hideVboxCard(); vb.card = false;
      vb.i = pickVerse(vb.i);
      vb.goal = 0; vb.redrawT = W.time + 0.22;
    }
    function copyVerse() {
      const v = VERSES[W.vbox.i] || VERSES[0];
      const txt = '“' + v.text + '” — ' + v.ref;
      try { if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).catch(function () {}); } catch (_) {}
      try {
        const ta = document.createElement('textarea'); ta.value = txt; ta.style.position = 'fixed'; ta.style.opacity = '0';
        document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); } catch (_) {} ta.remove();
      } catch (_) {}
      toast(T('vboxCopied'));
    }
    function saveVerse() {
      const v = VERSES[W.vbox.i] || VERSES[0];
      let out = null;
      try { out = verseCardCanvas(v); } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return; }
      openWidgetCap(out.cv, out.name, out.text);
    }
    function closeVerseBox() {
      hideVboxCard(); W.vbox.card = false; W.vbox.goal = 0; W.vbox.walk = false; syncActBtns();
    }
    function stepVbox(dt) {
      const vb = W.vbox;
      vb.open += ((vb.goal || 0) - vb.open) * Math.min(1, dt * 4.4);
      if (vb.redrawT > 0 && W.time >= vb.redrawT) triggerVboxOpen();
      if (vb.drawT > 0 && W.time >= vb.drawT - 0.35 && !vb.snd) {
        vb.snd = true;
        spFxBellTone(659.25, { rev: 0.8, gain: 0.65, dur: 2.6 });
        spFxSoftThud(120, 0.06);
        spawnParticles(26, CH_VBOX.x, CH_VBOX.z, true);
      }
      if (vb.drawT > 0 && W.time >= vb.drawT) { vb.drawT = 0; if (!vb.card) { vb.card = true; showVboxCard(); } }
    }
    if (vboxCopyBtn) vboxCopyBtn.addEventListener('click', copyVerse);
    if (vboxAgainBtn) vboxAgainBtn.addEventListener('click', redrawVerse);
    if (vboxSaveBtn) vboxSaveBtn.addEventListener('click', saveVerse);
    if (vboxXBtn) vboxXBtn.addEventListener('click', closeVerseBox);

    actBtns.forEach((b) => b.addEventListener('click', () => {
      const k = b.getAttribute('data-act');
      if (k === 'holy') { startPentecost(); return; }
      if (k === 'bell') { ringBell(); return; }
      if (k === 'candle') {
        W.candles = W.candles > 0.5 ? 0 : 1;
        if (W.candles > 0.5) { spFxCandle(); say(T('chCandleBub'), 3); spawnParticles(16, -5.2, -3.3, false); }
        else spFxSoftThud(140, 0.05);
        syncActBtns(); return;
      }
      if (k === 'organ') {
        W.organT = W.time; spFxOrgan(); say(T('chOrganBub'), 3.4); syncActBtns();
        setTimeout(() => { if (alive) syncActBtns(); }, 2500); return;
      }
      if (k === 'verse') { openVerseBox(); return; }
      toggleAct(k);
    }));

    function startPray(dur, src) {
      if (player.act === 'sit') standUpFromSit();
      player.act = ''; syncActBtns();
      W.praying = true; W.prayT = dur; W.prayDur = dur; W.praySrc = src || 'btn';
      W.wasInZone = true;
      spawnBurst(64);
    }
    function ceremony() { if (alive) startPray(4.8, 'btn'); }

    /* ── 월드 스텝 ── */
    function movePlayer(dx, dz) {
      if (dx) { const nx = player.x + dx; if (!chCollides(nx, player.z)) player.x = nx; }
      if (dz) { const nz = player.z + dz; if (!chCollides(player.x, nz)) player.z = nz; }
    }
    function stepPlayer(dt) {
      const p = player;
      /* v4.10.1 · 📜 황금 말씀 함으로 걸어가기 */
      if (W.vbox.walk) {
        const vtx = CH_VBOX.spotX, vtz = CH_VBOX.spotZ;
        const vdx = vtx - p.x, vdz = vtz - p.z, vd = Math.hypot(vdx, vdz);
        if (vd > 0.05) {
          const vsp = Math.min(vd, 3.8 * dt);
          p.x += (vdx / vd) * vsp; p.z += (vdz / vd) * vsp;
          p.dir += chAngleDelta(Math.atan2(vdx, vdz), p.dir) * Math.min(1, dt * 10);
          p.moving = true; p.walk += dt * 9.5;
        } else {
          p.x = vtx; p.z = vtz; W.vbox.walk = false; triggerVboxOpen();
          p.dir += chAngleDelta(Math.PI, p.dir) * Math.min(1, dt * 9);
          p.moving = false;
        }
        p.pray += (0 - p.pray) * Math.min(1, dt * 8);
        p.praise += (0 - p.praise) * Math.min(1, dt * 6);
        p.sit += (0 - p.sit) * Math.min(1, dt * 6);
        p.sing += (0 - p.sing) * Math.min(1, dt * 6);
        W.candleBoost += (0.4 - W.candleBoost) * Math.min(1, dt * 2.4);
        stepVbox(dt);
        for (let i = W.particles.length - 1; i >= 0; i--) {
          const q = W.particles[i]; q.life -= dt;
          if (q.life <= 0) { W.particles.splice(i, 1); continue; }
          q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; q.vy -= q.g * dt;
        }
        return;
      }
      if (W.praying) {
        W.prayT -= dt;
        p.x += (CH_PRAY_SPOT.x - p.x) * Math.min(1, dt * 7);
        p.z += (CH_PRAY_SPOT.z - p.z) * Math.min(1, dt * 7);
        p.dir += chAngleDelta(Math.PI, p.dir) * Math.min(1, dt * 9);
        p.moving = false; p.pray += (1 - p.pray) * Math.min(1, dt * 8);
        W.prayAcc += dt * 26;
        while (W.prayAcc >= 1 && W.particles.length < 168) {
          W.prayAcc -= 1;
          const life = 1.4 + Math.random() * 1.4;
          W.particles.push({
            x: (Math.random() * 2 - 1) * 1.5, y: 1.6 + Math.random() * 0.8, z: -9.1 + (Math.random() - 0.5) * 0.7,
            vx: (Math.random() - 0.5) * 0.7, vy: 1.3 + Math.random() * 1.8, vz: (Math.random() - 0.5) * 0.4,
            g: 0.2, life: life, max: life, ph: Math.random() * 6.28,
          });
        }
        if (W.prayAcc > 40) W.prayAcc = 0;
        if (W.prayT <= 0) { W.praying = false; W.zoneCool = W.time + 3.0; }
      } else {
        p.pray += ((p.act === 'kneel' ? 1 : 0) - p.pray) * Math.min(1, dt * 8);
        let ix = (W.joy.on ? W.joy.dx : 0) + (W.keys.right ? 1 : 0) - (W.keys.left ? 1 : 0);
        let iz = (W.joy.on ? W.joy.dy : 0) + (W.keys.down ? 1 : 0) - (W.keys.up ? 1 : 0);
        const m = Math.hypot(ix, iz);
        if (m > 0.1) {
          /* 조이스틱/WASD 로 움직이면 앉기·무릎 꿇기·할렐루야 자동 해제하고 일어서서 걷기 */
          if (p.act) { if (p.act === 'sit') standUpFromSit(); p.act = ''; p.seat = null; syncActBtns(); }
          const k = Math.min(1, m) / m;
          ix *= k; iz *= k;
          /* v4.10.1 · 카메라 수평 기준으로 조이스틱 방향 변환 */
          const cyaw = (view && view.getYaw) ? view.getYaw() : 0;
          const iw = spJoyToWorld(ix, iz, cyaw);
          movePlayer(iw.x * 3.3 * dt, iw.z * 3.3 * dt);
          p.dir += chAngleDelta(Math.atan2(iw.x, iw.z), p.dir) * Math.min(1, dt * 11);
          p.moving = true; p.walk += dt * 9.5 * Math.max(0.45, Math.min(1, m));
        } else if (p.act === 'sit') {
          /* 가장 가까운 장의자 자리로 자연스럽게 이동해 착석 */
          const st = p.seat;
          if (st) {
            p.x += (st.x - p.x) * Math.min(1, dt * 4.5);
            p.z += (st.z - p.z) * Math.min(1, dt * 4.5);
            p.dir += chAngleDelta(st.dir, p.dir) * Math.min(1, dt * 8);
          }
          p.moving = false;
        } else { p.moving = false; }
        const inZone = Math.hypot(p.x - CH_PRAY_ZONE.x, p.z - CH_PRAY_ZONE.z) < CH_PRAY_ZONE.r;
        if (inZone && !W.wasInZone && W.time >= W.zoneCool && !p.act) startPray(4.4, 'zone');
        W.wasInZone = inZone;
      }
      p.praise += ((p.act === 'praise' ? 1 : 0) - p.praise) * Math.min(1, dt * 6);
      p.sit += ((p.act === 'sit' ? 1 : 0) - p.sit) * Math.min(1, dt * 6);
      p.sing += ((p.act === 'sing' ? 1 : 0) - p.sing) * Math.min(1, dt * 6);
      /* v4.9.4 · 🕊️ 성령강림 지속·페이드 + 하늘에서 내리는 금빛 입자 */
      if (W.holyOn) {
        W.holyT += dt;
        W.holy += (1 - W.holy) * Math.min(1, dt * 2.4);
        if (W.time >= W.holyUntil) { W.holyOn = false; syncActBtns(); }
        W.holyAcc += dt * 22;
        while (W.holyAcc >= 1 && W.particles.length < 168) {
          W.holyAcc -= 1;
          const life = 2.0 + Math.random() * 1.6;
          W.particles.push({
            x: (Math.random() * 2 - 1) * 3.4, y: 7.6 + Math.random() * 2.4, z: -6.8 + Math.random() * 8.6,
            vx: (Math.random() - 0.5) * 0.5, vy: -1.6 - Math.random() * 1.4, vz: (Math.random() - 0.5) * 0.4,
            g: 0.0, life: life, max: life, ph: Math.random() * 6.28,
          });
        }
        if (W.holyAcc > 60) W.holyAcc = 0;
      } else {
        W.holy += (0 - W.holy) * Math.min(1, dt * 1.5);
      }
      const target = (W.praying || p.act === 'kneel' || p.act === 'praise' || p.act === 'sing' || p.act === 'sit' || W.holy > 0.25) ? 1 : 0;
      W.candleBoost += (target - W.candleBoost) * Math.min(1, dt * 2.8);
      stepVbox(dt);
      for (let i = W.particles.length - 1; i >= 0; i--) {
        const q = W.particles[i];
        q.life -= dt;
        if (q.life <= 0) { W.particles.splice(i, 1); continue; }
        q.x += q.vx * dt + Math.sin(W.time * 3 + q.ph) * 0.18 * dt;
        q.y += q.vy * dt; q.z += q.vz * dt; q.vy -= q.g * dt;
      }
      if (W.particles.length > 168) W.particles.splice(0, W.particles.length - 168);
    }
    /* ── v4.9.3b · NPC 행동 — 앉아 쉬기 · 가만히 서 있기 · 무릎 꿇고 기도 · 할렐루야 찬양 · 천천히 걷다 오래 멈추기 ──
       v4.9.4 · 말풍선은 상태가 바뀔 때마다 띄우지 않는다 — maybeNpcBubble() 이 12~25초에 한 번, 한 명만. */
    function npcGoIdle(n, min, max) {
      const a = min === undefined ? 4 : min, b = max === undefined ? 10 : max;
      n.state = 'idle'; n.moving = false; n.waitT = a + Math.random() * Math.max(0, b - a);
    }
    function npcStartPray(n, dur) {
      n.state = 'pray'; n.prayT = dur || (5 + Math.random() * 6); n.dir = Math.PI;
      spawnParticles(14, n.x, n.z, false);
    }
    function npcStartPraise(n, dur) {
      n.state = 'praise'; n.praiseT = dur || (5 + Math.random() * 6); n.dir = Math.PI;
    }
    function npcGoSeat(n) {
      const st = freeSeatFor(n.x, n.z, n);
      if (!st) return false;
      n.seat = st; n.lastSeat = st.id;
      n.state = 'toSeat'; n.path = chPath(n, { x: st.x, z: st.z });
      return true;
    }
    function npcWalkTo(n, t) { n.state = 'walk'; n.path = chPath(n, t); }
    function npcWanderTarget(n) {
      const r = Math.random();
      if (n.role === 'altar' || n.role === 'prayer') return { x: (Math.random() * 2 - 1) * 1.9, z: -4.95 + Math.random() * 1.3 };
      if (r < 0.4) return { x: 0, z: -4.6 + Math.random() * 4.6 };
      if (r < 0.65) return { x: (Math.random() * 2 - 1) * 2.0, z: -5.0 + Math.random() * 1.1 };
      if (r < 0.86) return { x: 0, z: 4.2 + Math.random() * 3.4 };
      return { x: (Math.random() * 2 - 1) * 1.2, z: 7.2 + Math.random() * 1.6 };
    }
    function npcChooseNext(n) {
      const r = Math.random();
      if (n.role === 'altar') {
        /* 강단 앞에 오래 머무는 신도 — 무릎 꿇고 기도 · 가만히 서 있기 · 가끔 할렐루야 */
        if (r < 0.42) { npcStartPray(n, 7 + Math.random() * 7); return; }
        if (r < 0.70) { npcGoIdle(n, 6, 14); return; }
        if (r < 0.84) { npcStartPraise(n, 5 + Math.random() * 4); return; }
        npcWalkTo(n, npcWanderTarget(n)); return;
      }
      if (n.role === 'prayer') {
        if (r < 0.48) { npcStartPray(n, 6 + Math.random() * 6); return; }
        if (r < 0.72) { npcGoIdle(n, 5, 12); return; }
        if (r < 0.85) { npcStartPraise(n, 5 + Math.random() * 5); return; }
        npcWalkTo(n, npcWanderTarget(n)); return;
      }
      if (n.role === 'pew') {
        /* 장의자에 앉아 쉬는 신도 — 빈 자리를 찾아 가서 길게 앉아 있기 */
        if (r < 0.72 && npcGoSeat(n)) return;
        if (r < 0.86) { npcGoIdle(n, 4, 8); return; }
        npcWalkTo(n, npcWanderTarget(n)); return;
      }
      if (n.role === 'praiser') {
        /* 할렐루야 찬양을 자주 하는 신도 */
        if (r < 0.42) { npcStartPraise(n, 6 + Math.random() * 6); return; }
        if (r < 0.64) { npcGoIdle(n, 5, 10); return; }
        if (r < 0.80) { npcWalkTo(n, npcWanderTarget(n)); return; }
        npcStartPray(n, 5 + Math.random() * 4); return;
      }
      /* walker — 천천히 걷다가 4~10초 멈춰 서 있고, 가끔 앉거나 찬양 */
      if (r < 0.56) { npcWalkTo(n, npcWanderTarget(n)); return; }
      if (r < 0.76) { npcGoIdle(n, 4, 10); return; }
      if (r < 0.88 && npcGoSeat(n)) return;
      if (r < 0.95) { npcStartPraise(n, 5 + Math.random() * 4); return; }
      npcStartPray(n, 5 + Math.random() * 4); return;
    }
    function stepNpc(n, dt) {
      const prayTarget = n.state === 'pray' ? 1 : 0;
      const praiseTarget = n.state === 'praise' ? 1 : 0;
      const sitTarget = n.state === 'sit' ? 1 : 0;
      n.pray += (prayTarget - n.pray) * Math.min(1, dt * 7);
      n.praise += (praiseTarget - n.praise) * Math.min(1, dt * 6);
      n.sit += (sitTarget - n.sit) * Math.min(1, dt * 6);
      if (n.bubbleOn && W.time >= n.bubbleUntil) n.bubbleOn = false;
      if (n.state === 'pray') {
        n.prayT -= dt; n.moving = false;
        if (n.prayT <= 0) npcGoIdle(n, 3, 8);
        return;
      }
      if (n.state === 'praise') {
        n.praiseT -= dt; n.moving = false;
        if (n.praiseT <= 0) npcGoIdle(n, 3, 8);
        return;
      }
      if (n.state === 'sit') {
        n.sitT -= dt; n.moving = false;
        if (n.sitT <= 0) {
          const st = n.seat; n.seat = null;
          if (st) { n.x = st.aisleX; n.z = st.standZ; }
          npcGoIdle(n, 2.5, 5);
        }
        return;
      }
      if (n.state === 'idle') {
        n.waitT -= dt; n.moving = false;
        if (n.waitT <= 0) npcChooseNext(n);
        return;
      }
      n.moving = true;
      let step = (n.role === 'walker' ? 1.12 : 1.28) * dt;
      while (step > 0 && n.path.length) {
        const t = n.path[0];
        const dx = t.x - n.x, dz = t.z - n.z, d = Math.hypot(dx, dz);
        if (d < 0.03) { n.path.shift(); continue; }
        const use = Math.min(step, d);
        n.x += (dx / d) * use; n.z += (dz / d) * use;
        n.dir += chAngleDelta(Math.atan2(dx, dz), n.dir) * Math.min(1, dt * 10);
        step -= use;
        if (use >= d - 1e-6) n.path.shift(); else break;
      }
      n.walk += dt * 7.6;
      if (!n.path.length) {
        if (n.state === 'toAltar') { npcStartPray(n, 5 + Math.random() * 4); }
        else if (n.state === 'toSeat') {
          n.state = 'sit'; n.sitT = 12 + Math.random() * 14; n.moving = false;
          if (n.seat) { n.x = n.seat.x; n.z = n.seat.z; n.dir = n.seat.dir; }
        } else {
          npcGoIdle(n, 4, 10);
        }
      }
    }

    /* ── 라벨·말풍선 위치 갱신 ── */
    function placeEl(el, p, vis) {
      if (!vis || p.x < -40 || p.x > dims.w + 40 || p.y < -20 || p.y > dims.h + 60) {
        if (el.style.visibility !== 'hidden') el.style.visibility = 'hidden';
        return;
      }
      if (el.style.visibility === 'hidden') el.style.visibility = 'visible';
      el.style.transform = 'translate3d(' + p.x.toFixed(1) + 'px,' + p.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
    }
    function updateLabels() {
      if (!view || !view.project) return;
      placeEl(playerTag, view.project(player.x, 2.06, player.z), true);
      try { poi.update(player.x, player.z, view); } catch (_) {}
      for (let i = 0; i < W.npcs.length; i++) {
        const n = W.npcs[i];
        const tp = view.project(n.x, 2.02, n.z);
        placeEl(npcTags[i], tp, true);
        const b = npcBubs[i];
        const show = n.bubbleOn && n.bubble && W.time < n.bubbleUntil;
        if (show) {
          if (b.textContent !== n.bubble) b.textContent = n.bubble;
          const bp = view.project(n.x, 2.36, n.z);
          const lim = Math.min(86, dims.w / 2); bp.x = Math.max(lim, Math.min(dims.w - lim, bp.x));
          b.style.transform = 'translate3d(' + bp.x.toFixed(1) + 'px,' + bp.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
          if (!b.classList.contains('on')) b.classList.add('on');
        } else if (b.classList.contains('on')) b.classList.remove('on');
      }
      /* v4.9.4 · 🎵 찬양 중 내 캐릭터 머리 위 '♪ 찬양해요' 말풍선 (v4.10.1 · say() 말풍선 겸용) */
      const sayOn = !!(W.sayTxt && W.time < W.sayUntil && !W.praying);
      const showSing = sayOn || (player.act === 'sing' && !W.praying);
      if (showSing) {
        const sbTxt = sayOn ? W.sayTxt : T('chSingBub');
        if (singBub.textContent !== sbTxt) singBub.textContent = sbTxt;
        const sp = view.project(player.x, 2.42, player.z);
        singBub.style.transform = 'translate3d(' + sp.x.toFixed(1) + 'px,' + sp.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
        if (!singBub.classList.contains('on')) singBub.classList.add('on');
      } else if (singBub.classList.contains('on')) singBub.classList.remove('on');
    }

    /* ── 조이스틱 (터치·마우스 포인터 드래그) ── */
    let joyPid = null;
    function joyMove(e) {
      const r = joyEl.getBoundingClientRect();
      const cx0 = r.left + r.width / 2, cy0 = r.top + r.height / 2;
      let dx = (e.clientX - cx0) / (r.width * 0.5), dy = (e.clientY - cy0) / (r.height * 0.5);
      const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
      W.joy.dx = dx; W.joy.dy = dy; W.joy.on = true;
      const maxR = r.width * 0.3;
      knobEl.style.transform = 'translate(' + (dx * maxR).toFixed(1) + 'px,' + (dy * maxR).toFixed(1) + 'px)';
    }
    function joyDown(e) {
      if (joyPid !== null) return;
      joyPid = e.pointerId;
      try { joyEl.setPointerCapture(joyPid); } catch (_) {}
      joyEl.classList.add('on');
      try { joyMove(e); } catch (_) {}
      try { e.preventDefault(); } catch (_) {}
    }
    function joyMoveEv(e) { if (joyPid === e.pointerId) { try { joyMove(e); } catch (_) {} try { e.preventDefault(); } catch (_) {} } }
    function joyEnd(e) {
      if (joyPid === null || (e && e.pointerId !== undefined && e.pointerId !== joyPid)) return;
      joyPid = null; W.joy.on = false; W.joy.dx = 0; W.joy.dy = 0;
      joyEl.classList.remove('on'); knobEl.style.transform = '';
    }
    joyEl.addEventListener('pointerdown', joyDown);
    joyEl.addEventListener('pointermove', joyMoveEv);
    joyEl.addEventListener('pointerup', joyEnd);
    joyEl.addEventListener('pointercancel', joyEnd);
    joyEl.addEventListener('lostpointercapture', joyEnd);

    /* ── 키보드 WASD/방향키 (입력칸 타이핑 중·화면 밖에선 무시) ── */
    const KEY_CODE = { KeyW: 'up', KeyS: 'down', KeyA: 'left', KeyD: 'right', ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };
    function isTyping(e) {
      const t = e && e.target; if (!t || !t.tagName) return false;
      const tag = t.tagName.toLowerCase();
      return tag === 'input' || tag === 'textarea' || tag === 'select' || t.isContentEditable;
    }
    function nearViewport() {
      try { const r = stageEl.getBoundingClientRect(); return r.bottom > 70 && r.top < window.innerHeight - 70; } catch (_) { return false; }
    }
    function onKeyDown(e) {
      if (!alive) return;
      if (e.key === 'Escape' && isFull) { setFull(false); return; }
      if (isTyping(e)) return;
      const k = KEY_CODE[e.code]; if (!k) return;
      if (!isFull && !nearViewport()) return;
      W.keys[k] = true;
      if (e.code.indexOf('Arrow') === 0) { try { e.preventDefault(); } catch (_) {} }
    }
    function onKeyUp(e) { const k = KEY_CODE[e.code]; if (k) W.keys[k] = false; }
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);

    /* ── ⛶ 전체화면 토글 (CSS 고정 오버레이 + body로 잠깐 옮겨 어떤 컨테이너에도 안 갇히게) ── */
    function setFull(on) {
      on = !!on;
      if (on === isFull) return;
      isFull = on;
      try {
        if (isFull) {
          fsParent = host.parentNode; fsNext = host.nextSibling;
          document.body.appendChild(host);
          host.classList.add('fs');
          document.documentElement.classList.add('w480-pr-fslock');
        } else {
          host.classList.remove('fs');
          document.documentElement.classList.remove('w480-pr-fslock');
          if (fsParent) { try { fsParent.insertBefore(host, fsNext); } catch (_) { try { fsParent.appendChild(host); } catch (_) {} } }
          fsParent = null; fsNext = null;
        }
      } catch (_) {}
      if (fsBtn) {
        fsBtn.innerHTML = isFull ? '✕ ' + esc(T('chClose')) : '⛶ ' + esc(T('chFull'));
        fsBtn.setAttribute('aria-pressed', isFull ? 'true' : 'false');
      }
      joyEnd();
      requestAnimationFrame(() => resize());
      setTimeout(resize, 160);
      setTimeout(resize, 420);
    }
    if (fsBtn) fsBtn.addEventListener('click', () => setFull(!isFull));

    /* ── 크기·가시성 ── */
    function resize() {
      if (!alive) return;
      const r = stageEl.getBoundingClientRect();
      const w = Math.max(120, Math.round(r.width)), h = Math.max(120, Math.round(r.height));
      dims.w = w; dims.h = h;
      if (view && view.resize) { try { view.resize(w, h); } catch (_) {} }
    }

    /* v4.10.1 · 근접 상호작용 플로팅 배지 (예배당) */
    const poi = spMakePois(tagsEl);
    function poiClick(act) { const b = host.querySelector('.w480-actbtn[data-act="' + act + '"]'); if (b) b.click(); }
    poi.set([
      { id: 'vbox', x: CH_VBOX.x, z: CH_VBOX.z, y: 2.05, r: 2.65, label: function () { return T('envVerse'); }, run: function () { poiClick('verse'); } },
      { id: 'bell', x: 3.15, z: -8.5, y: 1.75, r: 2.9, label: function () { return T('envBell'); }, run: function () { poiClick('bell'); } },
      { id: 'candle', x: -5.55, z: -3.3, y: 1.8, r: 2.2, label: function () { return T('envCandle'); }, run: function () { poiClick('candle'); } },
      { id: 'organ', x: 0.0, z: -6.4, y: 2.0, r: 1.9, label: function () { return T('envOrgan'); }, run: function () { poiClick('organ'); } },
    ]);
    /* ── 프레임 루프 ── */
    function loop(now) {
      if (!alive) return;
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
      lastNow = now;
      if (document.visibilityState === 'hidden') return;
      if (!visible && !isFull) return;
      W.time += dt;
      stepPlayer(dt);
      for (let i = 0; i < W.npcs.length; i++) stepNpc(W.npcs[i], dt);
      maybeNpcBubble();
      if (view) { try { view.render(dt); } catch (_) {} }
      updateLabels();
    }

    /* ── 초기화 — Three.js 로드 → 실패/WebGL 불가 시 2D 캔버스 폴백 ── */
    loadThreeOnce().then((T3) => {
      if (!alive) return;
      if (T3 && webglOk()) {
        try { view = createThreeView(T3, cv, W); } catch (_) { view = null; }
      }
      if (!view) { try { view = create2DView(cv, W); } catch (_) { view = null; } }
      if (!view) { if (loadEl) { loadEl.textContent = T('chFail'); loadEl.classList.remove('off'); } return; }
      if (loadEl) loadEl.classList.add('off');
      resize();
      try { if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(() => resize()); ro.observe(stageEl); } } catch (_) {}
      try {
        if (typeof IntersectionObserver !== 'undefined') {
          io = new IntersectionObserver((es) => { visible = !!(es[0] && es[0].isIntersecting); if (visible) resize(); }, { threshold: 0.02 });
          io.observe(stageEl);
        }
      } catch (_) {}
      window.addEventListener('resize', resize);
      window.addEventListener('orientationchange', resize);
      lastNow = performance.now();
      raf = requestAnimationFrame(loop);
    });

    /* v4.9.3b · 📷 기도예배당 캡처 — 같은 프레임 render 재호출 뒤 3D/2D 화면 + 배지 + 내 닉네임/기도문 카드 */
    function captureChurch() {
      if (!view) { toast(T('chFail')); return null; }
      let snap = null;
      try { snap = view.snap ? view.snap() : null; } catch (_) { snap = null; }
      if (!snap || !snap.width || !snap.height) { toast(T('capFail')); return null; }
      const pool = (o.getPool && o.getPool()) || [];
      const nick = String((o.getNick && o.getNick()) || T('chMe')).trim() || T('chMe');
      let prayer = '';
      for (let i = 0; i < pool.length; i++) if (String(pool[i].nick) === nick) { prayer = String(pool[i].text || ''); break; }
      let out = null;
      try { out = churchCardCanvas(snap, { nick, prayer }); } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return null; }
      openWidgetCap(out.cv, out.name, out.text);
      return { cv: out.cv, name: out.name, text: out.text };
    }
    if (capBtn) capBtn.addEventListener('click', () => { captureChurch(); });
    /* v4.9.4 · 🔊/🔇 예배당 소리 토글 (store('churchMuted') 저장) */
    function syncMuteBtn() {
      if (!muteBtn) return;
      const m = chMuted();
      muteBtn.textContent = m ? '🔇' : '🔊';
      muteBtn.setAttribute('aria-pressed', m ? 'true' : 'false');
      muteBtn.setAttribute('aria-label', T(m ? 'chUnmute' : 'chMute'));
      muteBtn.title = T(m ? 'chUnmute' : 'chMute');
    }
    if (muteBtn) muteBtn.addEventListener('click', () => {
      const next = !chMuted();
      store('churchMuted', next);
      if (next) chStopAudio();
      syncMuteBtn();
    });
    syncMuteBtn();

    const api = {
      getState() {
        return {
          ready: !!view, mode: view ? view.mode : 'none', weather: W.weather, three: !!(view && view.mode === 'webgl'),
          candles: W.candles, organAge: W.time - W.organT,
          vbox: { open: Math.round(W.vbox.open * 100) / 100, goal: W.vbox.goal, walk: !!W.vbox.walk, card: !!W.vbox.card, i: W.vbox.i, ref: (VERSES[W.vbox.i] || {}).ref || '', text: (VERSES[W.vbox.i] || {}).text || '' },
          isFull, praying: W.praying, candleBoost: Math.round(W.candleBoost * 100) / 100, prayT: Math.round(W.prayT * 100) / 100,
          time: Math.round(W.time * 10) / 10, particles: W.particles.length, joyOn: W.joy.on,
          holy: Math.round(W.holy * 100) / 100, holyOn: !!W.holyOn, holyT: Math.round(W.holyT * 10) / 10,
          bellAge: W.bellT >= 0 ? Math.round((W.time - W.bellT) * 10) / 10 : -1,
          muted: chMuted(), sing: Math.round(W.player.sing * 100) / 100,
          bubbleNext: Math.round(W.bubbleNext * 10) / 10, bubbleShownAt: Math.round(W.bubbleShownAt * 10) / 10,
          player: {
            x: Math.round(W.player.x * 100) / 100, z: Math.round(W.player.z * 100) / 100, pray: Math.round(W.player.pray * 100) / 100,
            praise: Math.round(W.player.praise * 100) / 100, sing: Math.round(W.player.sing * 100) / 100, sit: Math.round(W.player.sit * 100) / 100, act: W.player.act || '',
            dir: Math.round(W.player.dir * 100) / 100, seat: W.player.seat ? W.player.seat.id : '',
          },
          npcs: W.npcs.map((n) => ({
            nick: n.nick, role: n.role, x: Math.round(n.x * 100) / 100, z: Math.round(n.z * 100) / 100, state: n.state,
            pray: Math.round(n.pray * 100) / 100, praise: Math.round(n.praise * 100) / 100, sit: Math.round(n.sit * 100) / 100,
            waitT: Math.round((n.waitT || 0) * 10) / 10, seat: n.seat ? n.seat.id : '', bubble: n.bubble, bubbleOn: !!(n.bubbleOn && W.time < n.bubbleUntil),
          })),
          bubblesOn: W.npcs.filter((n) => n.bubbleOn && W.time < n.bubbleUntil).length,
          zone: CH_PRAY_ZONE, spot: CH_PRAY_SPOT, seats: CH_SEATS.length,
          cam: (view && view.camState) ? view.camState() : null, poi: poi.active,
          style: avLoadStyle(),
        };
      },
      project(x, y, z) { return view && view.project ? view.project(x, y, z) : null; },
      setNick(nick) { try { playerTagTxt.textContent = String(nick || '').trim() || T('chMe'); } catch (_) {} },
      setSex(sex) { try { if (view && view.setSex) view.setSex(sex); } catch (_) {} },
      resize() { try { resize(); } catch (_) {} },
      setFull,
      ceremony,
      toggleAct,
      startPentecost,
      ringBell,
      openVerseBox, closeVerseBox, redrawVerse, copyVerse,
      setWeather(mode) { W.weather = mode || 'clear'; },
      setStyle(st) { try { if (view && view.setStyle) view.setStyle(st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { try { return (view && view.avatarInfo) ? view.avatarInfo() : null; } catch (_) { return null; } },
      camZoom(f) { try { if (view && view.camZoom) view.camZoom(f); } catch (_) {} },
      camReset() { try { if (view && view.camReset) view.camReset(); } catch (_) {} },
      getCam() { return (view && view.camState) ? view.camState() : null; },
      getPoi() { return poi.active; },
      capture: captureChurch,
      refresh() {
        try {
          if (ttlEl) ttlEl.textContent = '⛪ ' + T('chTitle');
          if (subEl) subEl.textContent = T('chSub');
          if (hintEl) hintEl.textContent = T('chHint');
          if (fsBtn) fsBtn.innerHTML = isFull ? '✕ ' + esc(T('chClose')) : '⛶ ' + esc(T('chFull'));
          if (capBtn) { capBtn.setAttribute('aria-label', T('capAria')); capBtn.title = T('capAria'); }
          const aKeys = { sit: 'chSit', kneel: 'chKneel', praise: 'chPraise', sing: 'chSing', holy: 'chHoly', bell: 'chBell', candle: 'chCandle', organ: 'chOrgan', verse: 'chVerseBox' };
          actBtns.forEach((b) => { const k = b.getAttribute('data-act'); const sp = b.querySelector('span'); if (sp && aKeys[k]) sp.textContent = T(aKeys[k]); });
          if (vboxTtl) vboxTtl.textContent = T('vboxRefLabel');
          if (vboxCopyBtn) vboxCopyBtn.textContent = T('vboxCopy');
          if (vboxAgainBtn) vboxAgainBtn.textContent = T('vboxAgain');
          if (vboxSaveBtn) vboxSaveBtn.textContent = T('vboxSave');
          syncMuteBtn();
        } catch (_) {}
      },
      destroy() {
        alive = false;
        try { cancelAnimationFrame(raf); } catch (_) {}
        try { if (ro) ro.disconnect(); } catch (_) {}
        try { if (io) io.disconnect(); } catch (_) {}
        window.removeEventListener('keydown', onKeyDown);
        window.removeEventListener('keyup', onKeyUp);
        window.removeEventListener('resize', resize);
        window.removeEventListener('orientationchange', resize);
        try { joyEl.removeEventListener('pointerdown', joyDown); joyEl.removeEventListener('pointermove', joyMoveEv); joyEl.removeEventListener('pointerup', joyEnd); joyEl.removeEventListener('pointercancel', joyEnd); joyEl.removeEventListener('lostpointercapture', joyEnd); } catch (_) {}
        try {
          if (isFull) {
            host.classList.remove('fs');
            document.documentElement.classList.remove('w480-pr-fslock');
            if (fsParent) { try { fsParent.insertBefore(host, fsNext); } catch (_) {} }
          }
        } catch (_) {}
        try { if (view && view.dispose) view.dispose(); } catch (_) {}
        try { chStopAudio(); } catch (_) {}
        try { host.innerHTML = ''; } catch (_) {}
        if (window.__ML_PRAYER3D === api) { try { delete window.__ML_PRAYER3D; } catch (_) { window.__ML_PRAYER3D = null; } }
      },
    };
    try { window.__ML_PRAYER3D = api; } catch (_) {}
    return api;
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.9.5 · 🏛 4대 성지 메타버스 — ⛪ 예배당 · ☸️ 법당 · 🖥️ 트레이딩룸 · 🌉 한강
     ─ 예배당(3D/2D)은 기존 mountPrayerChurch 를 그대로 쓰고, 나머지 세 공간은
       이 파일 안에서 직접 그린다(외부 라이브러리 0 · 서버 비용 0).
     ─ 공통: 상단 공간 스위처 · ⛶ 전체화면 · 📷 캡처 · 🔊/🔇,
       캔버스 1장 + 한 개의 프레임 루프, 화면 밖 공간은 그리지 않는다(배터리 절약).
     ══════════════════════════════════════════════════════════════════ */
  const SP_SPACES = [
    { key: 'church', ic: '⛪', ttl: 'spChurch', ttlLong: 'chTitle' },
    { key: 'temple', ic: '☸️', ttl: 'spTemple', ttlLong: 'spTempleTtl' },
    { key: 'trading', ic: '🖥️', ttl: 'spTrading', ttlLong: 'spTradingTtl' },
    { key: 'hangang', ic: '🌉', ttl: 'spHangang', ttlLong: 'spHangangTtl' },
    { key: 'mars', ic: '🚀', ttl: 'spMars', ttlLong: 'spMarsTtl' },   /* v4.10.1 · 5번째 공간 */
  ];
  function spShade(hex, k) {
    const h = String(hex || '#2f6fd8').replace('#', '');
    const n = h.length === 3 ? h.split('').map((c) => c + c).join('') : h;
    const r = clamp(Math.round(parseInt(n.slice(0, 2), 16) * (1 + k)), 0, 255);
    const g2 = clamp(Math.round(parseInt(n.slice(2, 4), 16) * (1 + k)), 0, 255);
    const b = clamp(Math.round(parseInt(n.slice(4, 6), 16) * (1 + k)), 0, 255);
    return 'rgb(' + r + ',' + g2 + ',' + b + ')';
  }
  function spRound(g, x, y, w, h, r) {
    const rr = Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2);
    g.beginPath();
    g.moveTo(x + rr, y);
    g.lineTo(x + w - rr, y); g.quadraticCurveTo(x + w, y, x + w, y + rr);
    g.lineTo(x + w, y + h - rr); g.quadraticCurveTo(x + w, y + h, x + w - rr, y + h);
    g.lineTo(x + rr, y + h); g.quadraticCurveTo(x, y + h, x, y + h - rr);
    g.lineTo(x, y + rr); g.quadraticCurveTo(x, y, x + rr, y);
    g.closePath();
  }
  /* ── 🔊 공간 소리 (Web Audio · 사용자가 누른 뒤에만 생성 · 음소거 공유) ── */
  let SP_NOISE = null;
  function spNoise(ac) {
    if (SP_NOISE) return SP_NOISE;
    const len = Math.floor(ac.sampleRate * 0.12);
    const buf = ac.createBuffer(1, len, ac.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) * (1 - i / len);
    SP_NOISE = buf;
    return buf;
  }
  function spTone(freq, dur, type, gain, slideTo) {
    if (chMuted()) return false;
    const ac = chAudio(); if (!ac) return false;
    try {
      const t0 = ac.currentTime + 0.01;
      const o = ac.createOscillator(); o.type = type || 'sine';
      o.frequency.setValueAtTime(freq, t0);
      if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t0 + dur);
      const g2 = ac.createGain();
      g2.gain.setValueAtTime(0.0001, t0);
      g2.gain.exponentialRampToValueAtTime(gain || 0.12, t0 + 0.012);
      g2.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(g2); g2.connect(ac.destination);
      o.start(t0); o.stop(t0 + dur + 0.02);
      return true;
    } catch (_) { return false; }
  }
  function spClack(gain) {
    if (chMuted()) return false;
    const ac = chAudio(); if (!ac) return false;
    try {
      const t0 = ac.currentTime + 0.005;
      const src = ac.createBufferSource(); src.buffer = spNoise(ac);
      const bp = ac.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 1250; bp.Q.value = 1.4;
      const g2 = ac.createGain(); g2.gain.value = gain || 0.16;
      src.connect(bp); bp.connect(g2); g2.connect(ac.destination);
      src.start(t0);
      return true;
    } catch (_) { return false; }
  }
  /* v4.9.6 · 목탁(spMoktakSound)·연등(spLanternChime)은 상단 고퀄리티 Web Audio 엔진으로 이동 — 아래는 이름 호환 래퍼 */
  function spThump() { return spFxSoftThud(110, 0.08); }
  function spKeyClack() { return spClack(0.10); }
  function spGlug() { return spFxDrip(); }

  /* ── 🖼️ 공간 캔버스 — DPR·리사이즈·일시정지·스냅샷 공통 ── */
  function spCanvasRig(canvas, draw) {
    const g = canvas.getContext('2d');
    const S = { w: 0, h: 0, dpr: 1, t: 0, dt: 0, alive: true, paused: false, raf: 0, last: 0 };
    function resize() {
      const r = canvas.getBoundingClientRect();
      const w = Math.max(160, Math.round(r.width || 360));
      const h = Math.max(120, Math.round(r.height || Math.round(w * 0.75)));
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      S.w = w; S.h = h; S.dpr = dpr;
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      try { draw(g, S, 0); } catch (_) {}
    }
    function frame(now) {
      if (!S.alive) return;
      S.raf = requestAnimationFrame(frame);
      const dt = Math.min(0.05, Math.max(0.001, (now - S.last) / 1000));
      S.last = now;
      if (document.visibilityState === 'hidden' || S.paused || !S.w) return;
      S.t += dt; S.dt = dt;
      try { draw(g, S, dt); } catch (_) {}
    }
    let ro = null;
    resize();
    S.last = performance.now();
    S.raf = requestAnimationFrame(frame);
    try { if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(() => resize()); ro.observe(canvas); } } catch (_) {}
    window.addEventListener('resize', resize);
    return {
      S, g,
      resize,
      snap() { try { draw(g, S, 0); } catch (_) {} return canvas; },
      pause(v) { S.paused = !!v; if (!v) S.last = performance.now(); },
      destroy() { S.alive = false; try { cancelAnimationFrame(S.raf); } catch (_) {} try { if (ro) ro.disconnect(); } catch (_) {} window.removeEventListener('resize', resize); },
    };
  }

  /* ── 🐜 사람 캐릭터 (2D) — 포즈: stand · walk · bow · sit · type · kneel · lie · drink · eat · cheer · slump ── */
  function spAnt(g, cx, baseY, u, o) {
    const p = o || {};
    const t = p.t || 0, ph = p.ph || 0;
    const outfit = p.outfit || '#2f6fd8';
    const skin = '#ffd7ae', hair = '#2a1c12', dark = '#3a2616';
    const pose = p.pose || 'stand';
    const fem = (p.sex || 'male') === 'female';   /* v4.9.6 · 👩 여자 — 단발·긴 머리 + 원피스 */
    const bow = clamp(p.bow || 0, 0, 1);
    const bob = Math.sin(t * 1.7 + ph) * 0.02 * u;
    const sit = pose === 'sit' || pose === 'type' || pose === 'kneel';
    const hipY = baseY - u * (sit ? 0.50 : 0.96) + (sit ? 0 : bob);
    const bH = u * 0.66, bW = u * 0.58;
    const shY = hipY - bH;
    const headR = u * 0.29;
    const line = (x1, y1, x2, y2, w, col) => {
      g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round';
      g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
    };
    /* 그림자 */
    g.save(); g.globalAlpha = 0.3; g.fillStyle = '#000';
    g.beginPath(); g.ellipse(cx, baseY + u * 0.03, u * 0.4, u * 0.09, 0, 0, Math.PI * 2); g.fill();
    g.restore();
    if (pose === 'lie') {
      /* 소파에 누운 자세 — 발밑 기준 오른쪽으로 90° */
      g.save();
      g.translate(cx - u * 0.55, baseY - u * 0.22);
      g.rotate(Math.PI / 2);
      /* 몸통 */
      const bg2 = g.createLinearGradient(-bW / 2, -bH, bW / 2, 0);
      bg2.addColorStop(0, spShade(outfit, 0.06)); bg2.addColorStop(1, spShade(outfit, -0.22));
      g.fillStyle = bg2; spRound(g, -bW / 2, -bH, bW, bH, u * 0.16); g.fill();
      /* 머리 */
      g.fillStyle = skin; g.beginPath(); g.arc(0, -bH - headR * 0.86, headR, 0, Math.PI * 2); g.fill();
      g.fillStyle = hair; g.beginPath(); g.arc(0, -bH - headR * 1.02, headR * 1.02, Math.PI * 1.02, Math.PI * 1.98); g.fill();
      g.strokeStyle = hair; g.lineWidth = u * 0.06; g.lineCap = 'round';
      g.beginPath(); g.moveTo(-headR * 0.3, -bH - headR * 1.7); g.lineTo(-headR * 0.8, -bH - headR * 2.25); g.stroke();
      g.beginPath(); g.moveTo(headR * 0.3, -bH - headR * 1.7); g.lineTo(headR * 0.8, -bH - headR * 2.25); g.stroke();
      /* 감은 눈 */
      g.strokeStyle = hair; g.lineWidth = Math.max(1, u * 0.045);
      g.beginPath(); g.moveTo(-headR * 0.5, -bH - headR * 0.9); g.lineTo(-headR * 0.18, -bH - headR * 0.9); g.stroke();
      g.beginPath(); g.moveTo(headR * 0.18, -bH - headR * 0.9); g.lineTo(headR * 0.5, -bH - headR * 0.9); g.stroke();
      /* 베개 */
      g.fillStyle = '#e8eefb';
      spRound(g, -headR * 1.5, -bH - headR * 1.55, headR * 2.6, headR * 1.5, headR * 0.5); g.fill();
      /* 담요 */
      g.fillStyle = 'rgba(120,150,220,.6)';
      spRound(g, -bW * 0.62, -bH * 1.02, bW * 1.24, bH * 0.78, u * 0.1); g.fill();
      g.strokeStyle = 'rgba(160,190,245,.45)'; g.lineWidth = Math.max(1, u * 0.03);
      spRound(g, -bW * 0.62, -bH * 1.02, bW * 1.24, bH * 0.78, u * 0.1); g.stroke();
      /* 이불 위로 나온 팔 */
      g.strokeStyle = spShade(outfit, -0.06); g.lineWidth = u * 0.11; g.lineCap = 'round';
      g.beginPath(); g.moveTo(-bW * 0.12, -bH * 0.86); g.lineTo(bW * 0.30, -bH * 1.02); g.stroke();
      g.fillStyle = skin; g.beginPath(); g.arc(bW * 0.32, -bH * 1.03, u * 0.075, 0, Math.PI * 2); g.fill();
      g.restore();
      /* Zzz */
      for (let i = 0; i < 3; i++) {
        const k = (t * 0.55 + i * 0.5) % 1.5;
        g.globalAlpha = Math.max(0, 1 - k / 1.5) * 0.85;
        g.fillStyle = '#cfe3ff'; g.font = '800 ' + (u * (0.22 + k * 0.14)).toFixed(1) + 'px ' + FONT;
        g.fillText('Z', cx + u * 0.35 + k * u * 0.5, baseY - u * 0.9 - k * u * 0.8);
      }
      g.globalAlpha = 1;
      return;
    }
    /* 다리 */
    if (sit) {
      const kx = u * 0.30, ky = baseY - u * 0.06;
      line(cx - u * 0.11, hipY + u * 0.04, cx - kx, ky, u * 0.13, dark);
      line(cx + u * 0.11, hipY + u * 0.04, cx + kx, ky, u * 0.13, dark);
      line(cx - kx, ky, cx - kx * 0.55, ky + u * 0.02, u * 0.12, dark);
      line(cx + kx, ky, cx + kx * 0.55, ky + u * 0.02, u * 0.12, dark);
    } else {
      const step = pose === 'walk' ? Math.sin(t * 6.2 + ph) * u * 0.20 : 0;
      line(cx - u * 0.11, hipY, cx - u * 0.12 - step, baseY - u * 0.02, u * 0.13, dark);
      line(cx + u * 0.11, hipY, cx + u * 0.12 + step, baseY - u * 0.02, u * 0.13, dark);
    }
    /* 상체(어깨 기준 회전) + 머리 */
    g.save();
    g.translate(cx, hipY);
    g.rotate(bow * 1.05);
    const bg2 = g.createLinearGradient(-bW / 2, -bH, bW / 2, 0);
    bg2.addColorStop(0, spShade(outfit, 0.10)); bg2.addColorStop(0.55, outfit); bg2.addColorStop(1, spShade(outfit, -0.24));
    g.fillStyle = bg2; spRound(g, -bW / 2, -bH, bW, bH, u * 0.15); g.fill();
    if (fem) {
      /* v4.9.6 · 여자 원피스 스커트 — 허리에서 화사하게 퍼짐 */
      const sk = g.createLinearGradient(0, 0, 0, u * 0.48);
      sk.addColorStop(0, spShade(outfit, 0.14)); sk.addColorStop(1, spShade(outfit, -0.1));
      g.fillStyle = sk;
      g.beginPath();
      g.moveTo(-bW * 0.5, 0); g.lineTo(bW * 0.5, 0); g.lineTo(bW * 0.88, u * 0.48); g.lineTo(-bW * 0.88, u * 0.48); g.closePath(); g.fill();
      g.strokeStyle = 'rgba(255,255,255,.3)'; g.lineWidth = Math.max(1, u * 0.02);
      g.beginPath(); g.moveTo(-bW * 0.88, u * 0.48); g.lineTo(bW * 0.88, u * 0.48); g.stroke();
    }
    /* 팔 */
    const armY = -bH + u * 0.14;
    const sw = Math.sin(t * 2.2 + ph) * u * 0.03;
    if (pose === 'cheer') {
      line(-bW * 0.5, armY, -bW * 0.95, -bH - u * 0.42, u * 0.11, spShade(outfit, -0.08));
      line(bW * 0.5, armY, bW * 0.95, -bH - u * 0.42, u * 0.11, spShade(outfit, -0.08));
    } else if (pose === 'type') {
      const tap = Math.sin(t * 14) * u * 0.02;
      line(-bW * 0.45, armY, -bW * 0.25, armY + u * 0.30 + tap, u * 0.10, spShade(outfit, -0.05));
      line(bW * 0.45, armY, bW * 0.25, armY + u * 0.30 - tap, u * 0.10, spShade(outfit, -0.05));
    } else if (pose === 'eat') {
      line(-bW * 0.45, armY, -bW * 0.12, armY - u * 0.30, u * 0.10, spShade(outfit, -0.05));
      line(bW * 0.45, armY, bW * 0.16, armY - u * 0.34, u * 0.10, spShade(outfit, -0.05));
    } else if (pose === 'drink') {
      line(bW * 0.45, armY, bW * 0.36, armY - u * 0.52, u * 0.10, spShade(outfit, -0.05));
      line(-bW * 0.45, armY, -bW * 0.55, armY + u * 0.34, u * 0.10, spShade(outfit, -0.05));
    } else if (pose === 'slump') {
      line(-bW * 0.45, armY, -bW * 0.52, armY + u * 0.52, u * 0.10, spShade(outfit, -0.05));
      line(bW * 0.45, armY, bW * 0.52, armY + u * 0.52, u * 0.10, spShade(outfit, -0.05));
    } else if (sit) {
      line(-bW * 0.48, armY, -bW * 0.62, -u * 0.10, u * 0.10, spShade(outfit, -0.05));
      line(bW * 0.48, armY, bW * 0.62, -u * 0.10, u * 0.10, spShade(outfit, -0.05));
    } else {
      line(-bW * 0.48, armY, -bW * 0.62 - sw, hipY * 0 + (-u * 0.10), u * 0.10, spShade(outfit, -0.05));
      line(bW * 0.48, armY, bW * 0.62 + sw, -u * 0.10, u * 0.10, spShade(outfit, -0.05));
    }
    /* 머리 */
    const hy = -bH - headR * 0.92;
    const tilt = pose === 'drink' ? -0.22 : (pose === 'slump' ? 0.26 : Math.sin(t * 0.9 + ph) * 0.03);
    g.save();
    g.translate(0, hy);
    g.rotate(tilt);
    if (fem) {
      /* v4.9.6 · 여자 — 단발·긴 머리(옆·뒷머리 볼륨) */
      g.fillStyle = hair;
      g.beginPath(); g.ellipse(0, headR * 0.5, headR * 1.22, headR * 1.46, 0, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(-headR * 0.94, headR * 0.22, headR * 0.34, headR * 0.98, 0.12, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(headR * 0.94, headR * 0.22, headR * 0.34, headR * 0.98, -0.12, 0, Math.PI * 2); g.fill();
    }
    g.fillStyle = skin; g.beginPath(); g.arc(0, 0, headR, 0, Math.PI * 2); g.fill();
    /* 머리카락 */
    g.fillStyle = hair; g.beginPath(); g.arc(0, -headR * 0.16, headR * 1.02, Math.PI * 1.03, Math.PI * 1.97); g.fill();
    if (fem) {
      /* 앞머리 + 리본 */
      g.beginPath(); g.arc(0, -headR * 0.24, headR * 1.0, Math.PI * 1.06, Math.PI * 1.94); g.fill();
      g.fillStyle = '#f08ab8';
      g.beginPath(); g.arc(headR * 0.76, -headR * 0.86, headR * 0.2, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.arc(headR * 1.0, -headR * 0.86, headR * 0.16, 0, Math.PI * 2); g.fill();
      g.fillStyle = hair;
    }
    /* 더듬이 */
    g.strokeStyle = hair; g.lineWidth = Math.max(1, u * 0.045); g.lineCap = 'round';
    g.beginPath(); g.moveTo(-headR * 0.34, -headR * 0.92); g.lineTo(-headR * 0.9, -headR * 1.55); g.stroke();
    g.beginPath(); g.moveTo(headR * 0.34, -headR * 0.92); g.lineTo(headR * 0.9, -headR * 1.55); g.stroke();
    /* 눈 */
    const closed = sit || pose === 'slump' || bow > 0.55;
    g.fillStyle = '#2a1c12'; g.strokeStyle = '#2a1c12'; g.lineWidth = Math.max(1, u * 0.035);
    if (closed) {
      g.beginPath(); g.moveTo(-headR * 0.46, 0); g.lineTo(-headR * 0.16, 0); g.stroke();
      g.beginPath(); g.moveTo(headR * 0.16, 0); g.lineTo(headR * 0.46, 0); g.stroke();
    } else {
      g.beginPath(); g.arc(-headR * 0.32, -headR * 0.02, Math.max(1, u * 0.042), 0, Math.PI * 2); g.fill();
      g.beginPath(); g.arc(headR * 0.32, -headR * 0.02, Math.max(1, u * 0.042), 0, Math.PI * 2); g.fill();
    }
    /* 입 */
    g.strokeStyle = '#b4654a'; g.lineWidth = Math.max(1, u * 0.03);
    g.beginPath();
    if (pose === 'cheer' || pose === 'eat' || pose === 'drink') g.arc(0, headR * 0.34, headR * 0.2, 0, Math.PI);
    else g.arc(0, headR * 0.26, headR * 0.16, 0.25 * Math.PI, 0.75 * Math.PI);
    g.stroke();
    g.restore();
    g.restore();
  }
  /* 🌑 비네트 — 화면 가장자리를 살짝 어둡게 해 깊이감 (모든 공간 공통) */
  function spVignette(g, w, h, a) {
    try {
      const vg = g.createRadialGradient(w * 0.5, h * 0.46, Math.min(w, h) * 0.32, w * 0.5, h * 0.5, Math.max(w, h) * 0.80);
      vg.addColorStop(0, 'rgba(0,0,0,0)'); vg.addColorStop(1, 'rgba(0,0,0,' + (a || 0.4).toFixed(2) + ')');
      g.fillStyle = vg; g.fillRect(0, 0, w, h);
    } catch (_) {}
  }
  /* 💬 캔버스 말풍선 */
  function spBubble(g, x, y, text, o) {
    const p = o || {};
    const size = p.size || 10;
    const maxW = p.maxW || 150;
    g.save();
    g.font = '800 ' + size + 'px ' + FONT;
    const words = String(text || '').split(' ');
    const lines = [];
    let cur = '';
    for (const wd of words) {
      const nxt = cur ? cur + ' ' + wd : wd;
      if (g.measureText(nxt).width > maxW && cur) { lines.push(cur); cur = wd; } else cur = nxt;
    }
    if (cur) lines.push(cur);
    let tw = 0;
    for (const l of lines) tw = Math.max(tw, g.measureText(l).width);
    const lh = size * 1.34;
    const bw = Math.min(maxW + 18, tw + 20), bh = lines.length * lh + 14;
    const vw = p.w || (g.canvas.width / Math.min(2, window.devicePixelRatio || 1));
    const bx = clamp(x - bw / 2, 4, Math.max(4, vw - bw - 4));
    const by = y - bh;
    spRound(g, bx, by, bw, bh, 9);
    const bg = g.createLinearGradient(bx, by, bx, by + bh);
    bg.addColorStop(0, 'rgba(44,34,20,.96)'); bg.addColorStop(1, 'rgba(24,18,10,.96)');
    g.fillStyle = bg; g.fill();
    g.strokeStyle = p.line || 'rgba(255,214,130,.72)'; g.lineWidth = 1.1; g.stroke();
    /* 꼬리 */
    const tx = clamp(x, bx + 12, bx + bw - 12);
    g.beginPath(); g.moveTo(tx - 5, by + bh - 1); g.lineTo(tx + 5, by + bh - 1); g.lineTo(tx, by + bh + 6); g.closePath();
    g.fillStyle = 'rgba(24,18,10,.96)'; g.fill();
    g.fillStyle = p.color || '#ffe9bd'; g.font = '800 ' + size + 'px ' + FONT; g.textAlign = 'center';
    lines.forEach((l, i) => g.fillText(l, bx + bw / 2, by + 12 + size * 0.92 + i * lh));
    g.textAlign = 'left';
    g.restore();
  }
  /* 🕊️ 천사 (한강 반전 콤보) */
  function spAngel(g, x, baseY, u, o) {
    const t = (o && o.t) || 0;
    const flap = Math.sin(t * 7) * 0.35;
    g.save();
    /* 날개 */
    for (const s of [-1, 1]) {
      g.save();
      g.translate(x + s * u * 0.32, baseY - u * 1.52);
      g.rotate(s * (0.42 + flap * 0.42));
      const wg = g.createLinearGradient(0, 0, s * u * 1.2, -u * 0.55);
      wg.addColorStop(0, 'rgba(255,255,255,.99)'); wg.addColorStop(0.6, 'rgba(247,250,255,.92)'); wg.addColorStop(1, 'rgba(214,230,255,.6)');
      g.fillStyle = wg;
      g.beginPath(); g.moveTo(0, 0);
      g.quadraticCurveTo(s * u * 1.2, -u * 0.9, s * u * 1.5, -u * 0.12);
      g.quadraticCurveTo(s * u * 1.0, u * 0.2, 0, u * 0.14);
      g.closePath(); g.fill();
      g.strokeStyle = 'rgba(190,210,240,.55)'; g.lineWidth = Math.max(1, u * 0.016);
      for (let k = 1; k <= 3; k++) {
        g.beginPath();
        g.moveTo(s * u * 0.22 * k, u * 0.06);
        g.quadraticCurveTo(s * u * (0.62 + 0.14 * k), -u * 0.16 * k, s * u * (0.9 + 0.1 * k), -u * 0.08 - u * 0.14 * k);
        g.stroke();
      }
      g.restore();
    }
    /* 옷 */
    const rg = g.createLinearGradient(x, baseY - u * 2, x, baseY);
    rg.addColorStop(0, '#fffdf4'); rg.addColorStop(1, '#dfe8ff');
    g.fillStyle = rg;
    g.beginPath(); g.moveTo(x - u * 0.42, baseY);
    g.lineTo(x - u * 0.30, baseY - u * 1.28);
    g.quadraticCurveTo(x, baseY - u * 1.62, x + u * 0.30, baseY - u * 1.28);
    g.lineTo(x + u * 0.42, baseY); g.closePath(); g.fill();
    /* 머리 + 후광 */
    g.fillStyle = '#ffe0bd'; g.beginPath(); g.arc(x, baseY - u * 1.78, u * 0.27, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#4a3520'; g.beginPath(); g.arc(x, baseY - u * 1.86, u * 0.27, Math.PI, Math.PI * 2); g.fill();
    g.strokeStyle = 'rgba(255,232,150,.95)'; g.lineWidth = Math.max(1.4, u * 0.06);
    g.beginPath(); g.ellipse(x, baseY - u * 2.22, u * 0.33, u * 0.1, 0, 0, Math.PI * 2); g.stroke();
    g.fillStyle = '#2a1c12';
    g.beginPath(); g.arc(x - u * 0.09, baseY - u * 1.78, Math.max(1, u * 0.035), 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(x + u * 0.09, baseY - u * 1.78, Math.max(1, u * 0.035), 0, Math.PI * 2); g.fill();
    g.restore();
  }
  /* 🧒 동자승 */
  function spMonk(g, x, baseY, u, o) {
    const t = (o && o.t) || 0;
    const bounce = Math.abs(Math.sin(t * 5.2)) * u * 0.05;
    const by = baseY - bounce;
    g.save();
    /* 승복 */
    const rg = g.createLinearGradient(x, by - u * 1.3, x, by);
    rg.addColorStop(0, '#c98a4b'); rg.addColorStop(1, '#8a5222');
    g.fillStyle = rg;
    g.beginPath(); g.moveTo(x - u * 0.36, by);
    g.lineTo(x - u * 0.26, by - u * 1.02);
    g.quadraticCurveTo(x, by - u * 1.24, x + u * 0.26, by - u * 1.02);
    g.lineTo(x + u * 0.36, by); g.closePath(); g.fill();
    /* 목걸이 염주 */
    g.strokeStyle = 'rgba(90,50,20,.9)'; g.lineWidth = Math.max(1, u * 0.03);
    g.beginPath(); g.arc(x, by - u * 0.92, u * 0.17, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke();
    /* 삭발한 머리 */
    g.fillStyle = '#ffdcb8'; g.beginPath(); g.arc(x, by - u * 1.42, u * 0.30, 0, Math.PI * 2); g.fill();
    g.fillStyle = 'rgba(255,220,184,.55)'; g.beginPath(); g.arc(x, by - u * 1.44, u * 0.30, Math.PI * 1.05, Math.PI * 1.95); g.fill();
    /* 눈웃음 */
    g.strokeStyle = '#5a3a20'; g.lineWidth = Math.max(1, u * 0.035);
    g.beginPath(); g.arc(x - u * 0.10, by - u * 1.44, u * 0.055, Math.PI * 1.1, Math.PI * 1.9); g.stroke();
    g.beginPath(); g.arc(x + u * 0.10, by - u * 1.44, u * 0.055, Math.PI * 1.1, Math.PI * 1.9); g.stroke();
    /* 합장한 손 */
    g.fillStyle = '#ffdcb8';
    g.beginPath(); g.ellipse(x, by - u * 0.80, u * 0.11, u * 0.16, 0, 0, Math.PI * 2); g.fill();
    g.restore();
  }

  /* ── 공간 캡처 카드 (1080px 다크&골드) ── */
  function spaceCardCanvas(snap, info) {
    const W = 432, PAD = 24, inner = W - PAD * 2, H = 640;
    const { cv, g } = capBase(W, H);
    capBrandRow(g, W, PAD, 38, kstYmd() + ' ' + kstHM() + ' KST');
    capGoldTitle(g, info.title || '', PAD, 78, 21, inner);
    const badge = String(info.badge || T('spCapBadge'));
    g.font = '850 10.5px ' + FONT;
    const bw = Math.min(inner, g.measureText(badge).width + 24);
    capRound(g, PAD, 90, bw, 24, 12);
    g.fillStyle = 'rgba(245,196,81,0.13)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.5)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = '#ffe7b0'; g.textAlign = 'left'; g.textBaseline = 'middle';
    g.fillText(badge, PAD + 12, 102);
    g.textBaseline = 'alphabetic';
    /* 장면 */
    const iw = inner, ih = Math.round(inner * 0.75), iy = 128;
    if (snap && snap.width) {
      g.save();
      spRound(g, PAD, iy, iw, ih, 14); g.clip();
      g.drawImage(snap, PAD, iy, iw, ih);
      g.restore();
      spRound(g, PAD, iy, iw, ih, 14);
      g.strokeStyle = 'rgba(245,196,81,0.42)'; g.lineWidth = 1.2; g.stroke();
    }
    /* 설명 */
    let y = iy + ih + 34;
    (info.lines || []).slice(0, 3).forEach((ln) => {
      const f = sjFit(g, String(ln), inner - 10, 13, 800, 10);
      g.fillStyle = '#f0e2c2'; g.font = '800 ' + f.size + 'px ' + FONT; g.textAlign = 'left';
      g.fillText(f.text, PAD + 2, y);
      y += 24;
    });
    if (info.foot) {
      g.fillStyle = '#a08e68'; g.font = '700 10px ' + FONT;
      g.fillText(String(info.foot).slice(0, 64), PAD + 2, H - 74);
    }
    capFooter(g, W, PAD, H - 44);
    return { cv, name: info.name || 'market-live-space.png', text: info.text || info.title || '' };
  }

  /* ══════════════════════════════════════════════════════════════════
     ☸️ 법당 — 한옥 목재 법당 · 연등 · 금빛 불상 · 향로 · 108배 · 목탁 · 좌선
     ══════════════════════════════════════════════════════════════════ */
  function drawTemple(g, S, st) {
    const w = S.w, h = S.h, t = S.t;
    const u = Math.min(w / 360, h / 270) * 56;
    const cx = w * 0.5;
    /* 배경 */
    const bg = g.createLinearGradient(0, 0, 0, h);
    bg.addColorStop(0, '#170f07'); bg.addColorStop(0.42, '#26180a'); bg.addColorStop(1, '#0d0804');
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    /* 벽 */
    g.fillStyle = '#3a2a19'; g.fillRect(0, h * 0.14, w, h * 0.64);
    const wallG = g.createLinearGradient(0, h * 0.14, 0, h * 0.78);
    wallG.addColorStop(0, 'rgba(132,96,54,.34)'); wallG.addColorStop(1, 'rgba(40,26,12,.62)');
    g.fillStyle = wallG; g.fillRect(0, h * 0.14, w, h * 0.64);
    /* 창호지 문 (좌우) */
    [0.045, 0.775].forEach((fx) => {
      const x = w * fx, ww = w * 0.18, y = h * 0.22, hh = h * 0.40;
      const wl = g.createLinearGradient(x, y, x, y + hh);
      wl.addColorStop(0, 'rgba(255,236,190,.16)'); wl.addColorStop(1, 'rgba(255,214,150,.06)');
      g.fillStyle = wl; g.fillRect(x, y, ww, hh);
      g.strokeStyle = 'rgba(122,86,48,.95)'; g.lineWidth = Math.max(1, u * 0.02);
      g.strokeRect(x, y, ww, hh);
      for (let i = 1; i < 4; i++) { g.beginPath(); g.moveTo(x + (ww / 4) * i, y); g.lineTo(x + (ww / 4) * i, y + hh); g.stroke(); }
      for (let i = 1; i < 5; i++) { g.beginPath(); g.moveTo(x, y + (hh / 5) * i); g.lineTo(x + ww, y + (hh / 5) * i); g.stroke(); }
    });
    /* 기둥 */
    [0.012, 0.952].forEach((fx) => {
      const x = w * fx, ww = w * 0.036;
      const cg = g.createLinearGradient(x, 0, x + ww, 0);
      cg.addColorStop(0, '#4a2f1a'); cg.addColorStop(0.42, '#70492a'); cg.addColorStop(1, '#33200f');
      g.fillStyle = cg; g.fillRect(x, h * 0.05, ww, h * 0.83);
    });
    /* 들보 + 단청 */
    g.fillStyle = '#4a2f1a'; g.fillRect(0, h * 0.09, w, h * 0.07);
    for (let i = 0; i < 7; i++) {
      const bx = w * (0.06 + i * 0.132);
      g.globalAlpha = 0.62;
      g.fillStyle = ['#8a3232', '#2c5a6b', '#7a6a24'][i % 3];
      spRound(g, bx, h * 0.103, w * 0.036, h * 0.03, 3); g.fill();
      g.globalAlpha = 1;
    }
    /* 벽 족자 — 연꽃 그림 두 폭 */
    [0.075, 0.845].forEach((fx, si) => {
      const x = w * fx, ww = w * 0.08, y = h * 0.25, hh = h * 0.17;
      g.fillStyle = 'rgba(246,232,200,.90)'; g.fillRect(x, y, ww, hh);
      g.strokeStyle = 'rgba(90,64,34,.9)'; g.lineWidth = Math.max(1, u * 0.018); g.strokeRect(x, y, ww, hh);
      g.fillStyle = 'rgba(120,54,52,.75)';
      for (let k = 0; k < 4; k++) {
        g.beginPath();
        g.ellipse(x + ww / 2 + (k - 1.5) * ww * 0.16, y + hh * 0.48, ww * 0.10, hh * 0.20, (k - 1.5) * 0.4, 0, Math.PI * 2);
        g.fill();
      }
      g.fillStyle = 'rgba(70,110,60,.7)';
      g.beginPath(); g.ellipse(x + ww * 0.5, y + hh * 0.82, ww * 0.26, hh * 0.07, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = 'rgba(60,40,20,.55)'; g.font = '700 ' + (u * 0.075).toFixed(1) + 'px ' + FONT;
      g.fillText(si ? '念佛' : '安心', x + ww * 0.16, y + hh * 0.16);
    });
    /* 불단 */
    const altY = h * 0.555;
    const wood = g.createLinearGradient(0, altY, 0, h * 0.72);
    wood.addColorStop(0, '#5f3c22'); wood.addColorStop(1, '#241507');
    g.fillStyle = wood; g.fillRect(w * 0.245, altY, w * 0.51, h * 0.155);
    g.strokeStyle = 'rgba(255,206,120,.28)'; g.lineWidth = Math.max(1, u * 0.022);
    g.beginPath(); g.moveTo(w * 0.245, altY); g.lineTo(w * 0.755, altY); g.stroke();
    /* 불단 보자기 */
    const cg2 = g.createLinearGradient(w * 0.30, altY, w * 0.70, h * 0.70);
    cg2.addColorStop(0, 'rgba(142,46,54,.92)'); cg2.addColorStop(1, 'rgba(86,22,30,.95)');
    g.fillStyle = cg2;
    g.beginPath();
    g.moveTo(w * 0.315, altY + h * 0.004);
    g.lineTo(w * 0.685, altY + h * 0.004);
    g.lineTo(w * 0.672, altY + h * 0.115);
    g.quadraticCurveTo(cx, altY + h * 0.135, w * 0.328, altY + h * 0.115);
    g.closePath(); g.fill();
    g.strokeStyle = 'rgba(255,214,130,.6)'; g.lineWidth = Math.max(1, u * 0.02);
    g.beginPath(); g.moveTo(w * 0.328, altY + h * 0.112); g.quadraticCurveTo(cx, altY + h * 0.132, w * 0.672, altY + h * 0.112); g.stroke();
    /* 후광 */
    const hc = { x: cx, y: h * 0.315 };
    const hr = w * 0.145;
    const hg = g.createRadialGradient(hc.x, hc.y, hr * 0.06, hc.x, hc.y, hr);
    hg.addColorStop(0, 'rgba(255,238,176,.62)'); hg.addColorStop(0.5, 'rgba(255,196,96,.24)'); hg.addColorStop(1, 'rgba(255,180,70,0)');
    g.fillStyle = hg; g.beginPath(); g.arc(hc.x, hc.y, hr, 0, Math.PI * 2); g.fill();
    g.strokeStyle = 'rgba(255,214,120,.55)'; g.lineWidth = Math.max(1.2, u * 0.03);
    g.beginPath(); g.arc(hc.x, hc.y, hr * 0.74, 0, Math.PI * 2); g.stroke();
    /* 금빛 불상 — 연꽃대 위 좌상 */
    const bxx = cx, byy = altY + h * 0.006, bu = u * 1.18;
    g.fillStyle = '#c98a4b';
    for (let i = -2; i <= 2; i++) {
      g.beginPath();
      g.ellipse(bxx + i * bu * 0.16, byy + bu * 0.02, bu * 0.12, bu * 0.06, i * 0.32, 0, Math.PI * 2);
      g.fill();
    }
    const gold = g.createLinearGradient(bxx - bu * 0.3, byy - bu * 0.9, bxx + bu * 0.3, byy);
    gold.addColorStop(0, '#fff0bc'); gold.addColorStop(0.5, '#e8ac42'); gold.addColorStop(1, '#8a5c18');
    g.fillStyle = gold;
    g.beginPath();
    g.moveTo(bxx - bu * 0.36, byy);
    g.quadraticCurveTo(bxx - bu * 0.32, byy - bu * 0.62, bxx - bu * 0.13, byy - bu * 0.68);
    g.lineTo(bxx + bu * 0.13, byy - bu * 0.68);
    g.quadraticCurveTo(bxx + bu * 0.32, byy - bu * 0.62, bxx + bu * 0.36, byy);
    g.closePath(); g.fill();
    g.strokeStyle = '#d9a441'; g.lineWidth = bu * 0.10; g.lineCap = 'round';
    g.beginPath(); g.moveTo(bxx - bu * 0.28, byy - bu * 0.50); g.lineTo(bxx - bu * 0.11, byy - bu * 0.22); g.stroke();
    g.beginPath(); g.moveTo(bxx + bu * 0.28, byy - bu * 0.50); g.lineTo(bxx + bu * 0.11, byy - bu * 0.22); g.stroke();
    g.fillStyle = '#f0c56a'; g.beginPath(); g.ellipse(bxx, byy - bu * 0.20, bu * 0.11, bu * 0.065, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = gold; g.beginPath(); g.arc(bxx, byy - bu * 0.84, bu * 0.22, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#e8be62'; g.beginPath(); g.arc(bxx, byy - bu * 1.04, bu * 0.075, 0, Math.PI * 2); g.fill();
    g.strokeStyle = 'rgba(96,64,22,.78)'; g.lineWidth = Math.max(1, bu * 0.022);
    g.beginPath(); g.arc(bxx - bu * 0.08, byy - bu * 0.86, bu * 0.04, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
    g.beginPath(); g.arc(bxx + bu * 0.08, byy - bu * 0.86, bu * 0.04, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
    g.beginPath(); g.arc(bxx, byy - bu * 0.76, bu * 0.055, 0.2 * Math.PI, 0.8 * Math.PI); g.stroke();
    /* 촛대 두 개 */
    [0.335, 0.665].forEach((fx) => {
      const sx2 = w * fx, sy2 = altY + h * 0.005;
      g.fillStyle = '#b07a3a';
      g.fillRect(sx2 - u * 0.03, sy2 - u * 0.30, u * 0.06, u * 0.30);
      g.beginPath(); g.ellipse(sx2, sy2, u * 0.10, u * 0.035, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#fff1c8';
      g.fillRect(sx2 - u * 0.022, sy2 - u * 0.46, u * 0.044, u * 0.17);
      const fl = 0.30 + 0.10 * Math.sin(t * 6 + fx * 10);
      const fgd = g.createRadialGradient(sx2, sy2 - u * 0.50, 0, sx2, sy2 - u * 0.50, u * 0.14);
      fgd.addColorStop(0, 'rgba(255,236,168,.95)'); fgd.addColorStop(1, 'rgba(255,170,60,0)');
      g.fillStyle = fgd; g.beginPath(); g.arc(sx2, sy2 - u * 0.50, u * 0.14, 0, Math.PI * 2); g.fill();
      g.fillStyle = 'rgba(255,208,110,' + fl.toFixed(2) + ')';
      g.beginPath(); g.ellipse(sx2, sy2 - u * 0.50, u * 0.028, u * 0.062, 0, 0, Math.PI * 2); g.fill();
    });
    /* 향로 + 연기 */
    const incX = w * 0.78, incY = altY + h * 0.012;
    g.fillStyle = '#5a3820';
    g.beginPath(); g.ellipse(incX, incY + u * 0.16, u * 0.12, u * 0.05, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#6b4526';
    g.beginPath(); g.ellipse(incX, incY, u * 0.22, u * 0.11, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#8a5a2e'; g.fillRect(incX - u * 0.10, incY, u * 0.20, u * 0.16);
    g.fillStyle = '#c98a4b'; g.beginPath(); g.ellipse(incX, incY, u * 0.22, u * 0.06, 0, 0, Math.PI * 2); g.fill();
    g.save(); g.globalCompositeOperation = 'lighter';
    for (let s2 = 0; s2 < 5; s2++) {
      g.strokeStyle = 'rgba(224,218,204,' + (0.10 - s2 * 0.015).toFixed(3) + ')';
      g.lineWidth = Math.max(1, u * 0.03);
      g.beginPath();
      for (let k = 0; k <= 12; k++) {
        const yy = incY - k * u * 0.16 - s2 * u * 0.3;
        const xx = incX + Math.sin(t * 0.8 + k * 0.6 + s2) * u * (0.05 + k * 0.02);
        if (k === 0) g.moveTo(xx, yy); else g.lineTo(xx, yy);
      }
      g.stroke();
    }
    g.restore();
    /* 연등 줄 */
    const lanY = h * 0.125;
    g.strokeStyle = 'rgba(180,120,60,.55)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(w * 0.05, lanY); g.lineTo(w * 0.95, lanY); g.stroke();
    for (let i = 0; i < 6; i++) {
      const lx = w * (0.145 + i * 0.142);
      const lit = i < st.lit;
      const sway = Math.sin(t * 0.9 + i * 0.7) * u * 0.024;
      const ly = lanY + u * (0.09 + (i % 2) * 0.035);
      g.strokeStyle = 'rgba(180,120,60,.6)';
      g.beginPath(); g.moveTo(lx, lanY); g.lineTo(lx + sway, ly); g.stroke();
      if (lit) {
        const gl = g.createRadialGradient(lx + sway, ly + u * 0.18, 1, lx + sway, ly + u * 0.18, u * 0.46);
        gl.addColorStop(0, 'rgba(255,210,130,.62)'); gl.addColorStop(1, 'rgba(255,170,70,0)');
        g.fillStyle = gl; g.beginPath(); g.arc(lx + sway, ly + u * 0.18, u * 0.46, 0, Math.PI * 2); g.fill();
      }
      const lg2 = g.createLinearGradient(lx + sway - u * 0.15, ly, lx + sway + u * 0.15, ly + u * 0.36);
      if (lit) { lg2.addColorStop(0, '#ff8a5c'); lg2.addColorStop(1, '#c8341f'); }
      else { lg2.addColorStop(0, 'rgba(104,70,50,.95)'); lg2.addColorStop(1, 'rgba(64,42,30,.95)'); }
      g.fillStyle = lg2;
      spRound(g, lx + sway - u * 0.15, ly, u * 0.30, u * 0.36, u * 0.10); g.fill();
      g.strokeStyle = lit ? 'rgba(255,224,160,.9)' : 'rgba(120,90,60,.7)';
      g.lineWidth = Math.max(0.8, u * 0.018);
      spRound(g, lx + sway - u * 0.15, ly, u * 0.30, u * 0.36, u * 0.10); g.stroke();
      g.beginPath(); g.moveTo(lx + sway, ly + u * 0.36); g.lineTo(lx + sway, ly + u * 0.50); g.stroke();
      if (lit) {
        g.fillStyle = 'rgba(255,240,190,.95)';
        g.beginPath(); g.arc(lx + sway, ly + u * 0.18, u * 0.045, 0, Math.PI * 2); g.fill();
      }
    }
    /* 바닥 */
    const fl = g.createLinearGradient(0, h * 0.72, 0, h);
    fl.addColorStop(0, '#32200f'); fl.addColorStop(1, '#140d06');
    g.fillStyle = fl; g.fillRect(0, h * 0.72, w, h * 0.28);
    g.strokeStyle = 'rgba(122,88,50,.32)'; g.lineWidth = 1;
    for (let i = 0; i < 7; i++) { g.beginPath(); g.moveTo(0, h * 0.735 + i * h * 0.04); g.lineTo(w, h * 0.735 + i * h * 0.04); g.stroke(); }
    /* 긴 예불석 */
    const runG = g.createLinearGradient(0, h * 0.79, 0, h * 0.95);
    runG.addColorStop(0, 'rgba(96,32,36,.62)'); runG.addColorStop(1, 'rgba(58,18,22,.7)');
    g.fillStyle = runG;
    g.beginPath();
    g.moveTo(w * 0.30, h * 0.79); g.lineTo(w * 0.70, h * 0.79);
    g.lineTo(w * 0.80, h * 0.97); g.lineTo(w * 0.20, h * 0.97); g.closePath(); g.fill();
    g.strokeStyle = 'rgba(255,206,120,.35)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(w * 0.30, h * 0.79); g.lineTo(w * 0.70, h * 0.79); g.stroke();
    /* 방석 5개 */
    for (let i = -2; i <= 2; i++) {
      const px = cx + i * u * 0.62, py = h * 0.845;
      g.fillStyle = i === 0 ? 'rgba(148,52,54,.85)' : 'rgba(78,64,46,.8)';
      g.beginPath(); g.ellipse(px, py, u * 0.38, u * 0.11, 0, 0, Math.PI * 2); g.fill();
      g.strokeStyle = 'rgba(255,206,120,.28)'; g.lineWidth = 1; g.stroke();
    }
    /* 목탁 파동 */
    if (st.mokAge >= 0 && st.mokAge < 1.1) {
      const al = 1 - st.mokAge / 1.1;
      g.save(); g.globalCompositeOperation = 'lighter';
      for (let r = 0; r < 2; r++) {
        const rr = (st.mokAge + r * 0.25) * u * 1.1;
        g.strokeStyle = 'rgba(255,214,120,' + (0.42 * al * (1 - r * 0.4)).toFixed(3) + ')';
        g.lineWidth = Math.max(1, u * 0.03);
        g.beginPath(); g.ellipse(w * 0.285, h * 0.875, rr, rr * 0.34, 0, 0, Math.PI * 2); g.stroke();
      }
      g.restore();
    }
    /* 목탁 */
    g.fillStyle = '#5a3820';
    g.beginPath(); g.ellipse(w * 0.245, h * 0.895, u * 0.17, u * 0.09, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#8a5a2e';
    g.beginPath(); g.ellipse(w * 0.245, h * 0.885, u * 0.15, u * 0.075, 0, 0, Math.PI * 2); g.fill();
    g.strokeStyle = '#c99a58'; g.lineWidth = Math.max(1, u * 0.03);
    g.beginPath(); g.moveTo(w * 0.245, h * 0.885); g.lineTo(w * 0.30, h * 0.83); g.stroke();
    /* 사람 */
    const py2 = h * 0.965;
    const bowK = st.bowP;
    const pose = st.med ? 'sit' : (bowK > 0.02 ? 'bow' : 'stand');
    spAnt(g, cx, py2, u * 0.82, { t, ph: 0.6, pose, bow: bowK, outfit: spMeColor('#7b5cc4'), sex: spSex() });
    spVignette(g, w, h, 0.42);
    /* 칩 */
    g.font = '800 ' + (u * 0.17).toFixed(1) + 'px ' + FONT;
    const chipTxt = '🙏 ' + st.bows + ' / 108';
    const cw = Math.max(u * 0.9, g.measureText(chipTxt).width + u * 0.22);
    spRound(g, w * 0.035, h * 0.04, cw, u * 0.30, u * 0.10);
    g.fillStyle = 'rgba(12,8,16,.62)'; g.fill();
    g.strokeStyle = 'rgba(255,214,130,.45)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = '#ffe6b0'; g.fillText(chipTxt, w * 0.035 + u * 0.11, h * 0.04 + u * 0.215);
    const lTxt = '🪷 ' + st.lit + ' / 6';
    g.font = '800 ' + (u * 0.17).toFixed(1) + 'px ' + FONT;
    const lw = g.measureText(lTxt).width + u * 0.22;
    spRound(g, w - w * 0.035 - lw, h * 0.04, lw, u * 0.30, u * 0.10);
    g.fillStyle = 'rgba(12,8,16,.62)'; g.fill();
    g.strokeStyle = 'rgba(255,214,130,.45)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = '#ffe6b0'; g.fillText(lTxt, w - w * 0.035 - lw + u * 0.11, h * 0.04 + u * 0.215);
    /* 금빛 입자 */
    g.save(); g.globalCompositeOperation = 'lighter';
    for (const q of st.parts) {
      const al2 = Math.max(0, Math.min(1, q.life / q.max));
      g.fillStyle = 'rgba(255,224,150,' + (0.75 * al2).toFixed(3) + ')';
      g.beginPath(); g.arc(q.x, q.y, Math.max(1, u * 0.032 * (0.5 + al2)), 0, Math.PI * 2); g.fill();
    }
    g.restore();
    /* 말풍선 */
    if (st.bub && t < st.bubUntil) spBubble(g, w * 0.5, h * 0.665, st.bub, { size: Math.max(9, u * 0.155), maxW: w * 0.42, w });
  }
  /* ══════════════════════════════════════════════════════════════════
     ☸️ 법당 — v4.9.6 · Three.js 3D 법당 (한옥 목재 기둥·마루·붉은 단청 들보·양쪽 창호지 벽·
     좌선 방석 5·연등 6(PointLight)·향로 연기·금빛 3D 불상(연화좌+후광+스포트라이트))
     + 조이스틱/WASD 자유 이동 · NPC 4명 · 108배(3D 절 모션)·목탁·좌선 명상·연등 밝히기
     + WebGL 불가 시 기존 2D 폴백(drawTemple) 유지
     ══════════════════════════════════════════════════════════════════ */
  const TP_BOUNDS = { xMin: -5.5, xMax: 5.5, zMin: -4.0, zMax: 7.2 };
  const TP_CUSHIONS = [
    { id: 'c0', x: -2.8, z: 1.6 }, { id: 'c1', x: -1.4, z: 1.6 }, { id: 'c2', x: 0, z: 1.6 }, { id: 'c3', x: 1.4, z: 1.6 }, { id: 'c4', x: 2.8, z: 1.6 },
  ];
  const TP_START = { x: 0, z: 6.6, dir: Math.PI };
  const TP_MOKTAK = { x: 3.7, z: 0.2 };
  const TP_LANTERNS = [
    { x: -3.9, z: -3.5 }, { x: -2.35, z: -3.5 }, { x: -0.8, z: -3.5 }, { x: 0.8, z: -3.5 }, { x: 2.35, z: -3.5 }, { x: 3.9, z: -3.5 },
  ];
  /* v4.9.7 · 법당 NPC — 뻔한 법명 대신 종토방 이상한 닉네임 + 날것 말풍선 */
  const TP_NPC_DEFS = [
    { nick: '99층주민', outfit: 0x2f9e6e, sex: 'female', x: -2.8, z: 1.6, dir: Math.PI, state: 'sit' },
    { nick: '1234', outfit: 0xb83f60, sex: 'female', x: 2.8, z: 1.6, dir: Math.PI, state: 'sit' },
    { nick: 'ㅁㄴㅇㄹ', outfit: 0x8a58cf, sex: 'male', x: 2.5, z: -2.9, dir: Math.PI, state: 'stand' },
    { nick: '3736618283', outfit: 0xc2662e, sex: 'male', x: -1.4, z: 4.3, dir: Math.PI / 2, state: 'walk' },
  ];
  /* v4.9.7 · 법당 NPC 말풍선 — 108배·목탁·연등 사이로 튀어나오는 찐 개미 한 마디 (한 번에 한 명만) */
  const TP_SHORT_SAY = [
    '아 본전 오면 진짜 판다', '연등 밝히는 돈으로 주식 샀다', '108배 해도 손실은 안 사라짐', '목탁 소리에 계좌가 흔들린다',
    '세력 뭐하냐 일 안하고', '부처님 이거 맞나요', '마음이 비면 계좌도 비네', '라면이나 먹자 ㅠ',
    '아 손가락 묶어놔야지', '물 한번 더 타?', '오늘 상한가 각인가요', '108배 하니까 배가 고프다',
    '손절은 마음의 평화다', '고점에서 샀습니다 저도 절합니다', '내일 상한가 꿈꿨다', '아까 팔걸',
    '저놈들 또 파냐', '기관들 도망갔냐', '숨만 쉬어도 계좌가 조여온다', '연등 끄러 갑니다',
    '주식이 수행이다', '매도 버튼 어디 있냐', '내 계좌 좀 보시면 안 될까요', '떡상 가즈아',
    '한강물 온도 궁금하네', '오늘도 멘탈 지켰다', '집중력 3초', '적금 깨야 하나',
    '밖 개추움', '점심 제육', '아 심심해', '화장실 가고싶다',
  ];
  function tpCollides(x, z) {
    if (x < TP_BOUNDS.xMin || x > TP_BOUNDS.xMax || z < TP_BOUNDS.zMin || z > TP_BOUNDS.zMax) return true;
    if (Math.hypot(x - TP_MOKTAK.x, z - TP_MOKTAK.z) < 0.62) return true;
    return false;
  }

  function createTempleView(THREE, canvas, W) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
    renderer.setClearColor(0x120b05, 1);
    try { if (THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace; } catch (_) {}
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.3;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x120b05);
    scene.fog = new THREE.FogExp2(0x150d06, 0.014);
    const camera = new THREE.PerspectiveCamera(52, 1.3, 0.1, 180);
    const D = { w: 320, h: 240 };

    const add = (geo, mat, x, y, z, rx, ry, rz) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z);
      if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz;
      scene.add(m); return m;
    };
    const B = (w, h, d) => new THREE.BoxGeometry(w, h, d);
    const C = (rt, rb, h, seg) => new THREE.CylinderGeometry(rt, rb, h, seg || 12);
    const SP = (r, a, b) => new THREE.SphereGeometry(r, a || 16, b || 12);
    const CN = (r, h, seg) => new THREE.ConeGeometry(r, h, seg || 8);
    const glowT = sp3GlowTex(THREE);

    function hanjiTex() {
      return sp3Tex(THREE, 256, 256, (x) => {
        const g = x.createLinearGradient(0, 0, 0, 256);
        g.addColorStop(0, '#fff3d6'); g.addColorStop(0.55, '#ffe7b6'); g.addColorStop(1, '#f2cf90');
        x.fillStyle = g; x.fillRect(0, 0, 256, 256);
        x.globalAlpha = 0.08; x.fillStyle = '#7a5a30';
        for (let i = 0; i < 60; i++) x.fillRect((i * 53) % 256, (i * 97) % 256, 20 + (i % 5) * 8, 1.5);
        x.globalAlpha = 1;
        x.strokeStyle = '#5a3a1c'; x.lineWidth = 8; x.lineCap = 'butt';
        for (let i = 0; i <= 4; i++) { const px = (256 / 4) * i; x.beginPath(); x.moveTo(px, 0); x.lineTo(px, 256); x.stroke(); }
        for (let i = 0; i <= 5; i++) { const py = (256 / 5) * i; x.beginPath(); x.moveTo(0, py); x.lineTo(256, py); x.stroke(); }
        x.lineWidth = 16; x.strokeRect(0, 0, 256, 256);
      });
    }
    function floorTex() {
      const t = sp3Tex(THREE, 256, 256, (x) => {
        x.fillStyle = '#4a2f18'; x.fillRect(0, 0, 256, 256);
        for (let i = 0; i < 8; i++) {
          const y = i * 32;
          x.fillStyle = i % 2 ? '#523520' : '#442a15'; x.fillRect(0, y, 256, 32);
          x.strokeStyle = 'rgba(20,10,4,.55)'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, y); x.lineTo(256, y); x.stroke();
          x.strokeStyle = 'rgba(255,210,150,.06)'; x.lineWidth = 1; x.beginPath(); x.moveTo(0, y + 2); x.lineTo(256, y + 2); x.stroke();
        }
      });
      t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(3, 4);
      return t;
    }

    const M = {
      floor: new THREE.MeshStandardMaterial({ map: floorTex(), color: 0xffffff, roughness: 0.82, metalness: 0.05 }),
      wood: new THREE.MeshStandardMaterial({ color: 0x7a4f2a, roughness: 0.72 }),
      woodDark: new THREE.MeshStandardMaterial({ color: 0x4a2e16, roughness: 0.82 }),
      red: new THREE.MeshStandardMaterial({ color: 0x8e2c28, roughness: 0.68, metalness: 0.05 }),
      jade: new THREE.MeshStandardMaterial({ color: 0x2f6a63, roughness: 0.62, metalness: 0.15 }),
      gold: new THREE.MeshStandardMaterial({ color: 0xffd77a, emissive: 0xffb23c, emissiveIntensity: 0.55, metalness: 0.82, roughness: 0.28 }),
      goldDim: new THREE.MeshStandardMaterial({ color: 0xd9a84e, emissive: 0x8a5c1c, emissiveIntensity: 0.35, metalness: 0.6, roughness: 0.36 }),
      ink: new THREE.MeshStandardMaterial({ color: 0x5a3a18, roughness: 0.8 }),
      stone: new THREE.MeshStandardMaterial({ color: 0x8a8378, roughness: 0.9 }),
      wall: new THREE.MeshStandardMaterial({ color: 0x3a2716, roughness: 0.9 }),
      paper: new THREE.MeshBasicMaterial({ map: hanjiTex() }),
      lotus: new THREE.MeshStandardMaterial({ color: 0xf0a9a0, emissive: 0x8a3a3a, emissiveIntensity: 0.35, roughness: 0.5 }),
      bronze: new THREE.MeshStandardMaterial({ color: 0x8a6a3a, metalness: 0.8, roughness: 0.35, emissive: 0x2a1c08, emissiveIntensity: 0.4 }),
      cushionRed: new THREE.MeshStandardMaterial({ color: 0x9a3440, roughness: 0.92 }),
      cushion: new THREE.MeshStandardMaterial({ color: 0x6a5240, roughness: 0.92 }),
      carpet: new THREE.MeshStandardMaterial({ color: 0x5c1e26, roughness: 0.95 }),
      skin: new THREE.MeshStandardMaterial({ color: 0xffd7ae, roughness: 0.62 }),
      dark: new THREE.MeshStandardMaterial({ color: 0x2a1c12, roughness: 0.7 }),
    };

    /* ── 한옥 마루·예불석·벽·기둥·들보 ── */
    add(B(15.2, 0.3, 19.6), M.floor, 0, -0.15, -0.4);
    add(B(6.8, 0.035, 2.4), M.carpet, 0, 0.018, 1.6);
    add(B(6.8, 0.04, 0.08), M.goldDim, 0, 0.022, 0.4);
    add(B(6.8, 0.04, 0.08), M.goldDim, 0, 0.022, 2.8);
    add(B(15.2, 8.6, 0.4), M.wall, 0, 4.3, -9.4);
    add(B(0.3, 6.0, 19.6), M.wall, -6.95, 3.0, -0.4);
    add(B(0.3, 6.0, 19.6), M.wall, 6.95, 3.0, -0.4);
    [-6.6, -2.2, 2.2, 6.6].forEach((z) => {
      [-1, 1].forEach((side) => {
        const pm = new THREE.Mesh(new THREE.PlaneGeometry(3.9, 3.7), M.paper);
        pm.position.set(side * 6.78, 3.15, z);
        pm.rotation.y = side > 0 ? -Math.PI / 2 : Math.PI / 2;
        scene.add(pm);
        add(B(0.12, 0.16, 4.1), M.woodDark, side * 6.76, 5.08, z);
        add(B(0.12, 0.16, 4.1), M.woodDark, side * 6.76, 1.22, z);
      });
    });
    const PILLAR_Z = [-8.8, -4.4, 0, 4.4, 8.4];
    PILLAR_Z.forEach((z) => {
      [-1, 1].forEach((side) => {
        add(C(0.26, 0.28, 6.2, 14), M.wood, side * 6.25, 3.1, z);
        add(C(0.42, 0.46, 0.26, 16), M.stone, side * 6.25, 0.13, z);
      });
    });
    /* 붉은 단청 들보 — 불상·연등을 가리지 않게 앞쪽(z=4.4·8.4) 들보는 생략 */
    [-8.8, -4.4, 0].forEach((z) => {
      add(B(14.7, 0.44, 0.44), M.red, 0, 6.3, z);
      for (let i = -5; i <= 5; i++) add(B(0.52, 0.24, 0.05), i % 2 ? M.jade : M.goldDim, i * 1.25, 6.3, z + 0.235);
    });
    [-1, 1].forEach((side) => {
      add(B(0.44, 0.44, 19.2), M.red, side * 6.25, 6.3, -0.2);
      for (let i = -6; i <= 6; i++) add(B(0.05, 0.24, 0.5), i % 2 ? M.jade : M.goldDim, side * 6.02, 6.3, i * 1.4);
    });

    /* ── 불단 · 연화좌 · 금빛 3D 불상 · 후광 · 스포트라이트 ── */
    add(B(8.6, 0.6, 3.5), M.woodDark, 0, 0.3, -7.05);
    add(B(8.6, 0.07, 0.1), M.goldDim, 0, 0.63, -5.28);
    add(B(4.4, 0.5, 1.25), M.wood, 0, 0.85, -6.15);
    add(B(3.7, 0.46, 0.06), M.red, 0, 0.85, -5.5);
    add(B(3.7, 0.06, 0.08), M.goldDim, 0, 1.09, -5.5);

    const lotus = new THREE.Group(); lotus.position.set(0, 1.1, -6.5); lotus.scale.setScalar(1.15); scene.add(lotus);
    const lotBase = new THREE.Mesh(C(0.92, 1.05, 0.22, 20), M.lotus); lotBase.position.y = 0.11; lotus.add(lotBase);
    for (let ring = 0; ring < 2; ring++) {
      const n = ring === 0 ? 12 : 9, rad = ring === 0 ? 0.98 : 0.62, py = ring === 0 ? 0.2 : 0.42, sc = ring === 0 ? 1 : 0.82;
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2 + ring * 0.3;
        const pet = new THREE.Mesh(SP(0.34, 10, 8), M.lotus);
        pet.scale.set(0.55 * sc, 1.15 * sc, 0.26 * sc);
        pet.position.set(Math.cos(a) * rad, py + 0.16 * sc, Math.sin(a) * rad);
        pet.rotation.y = Math.PI / 2 - a;
        pet.rotation.x = 0.55;
        lotus.add(pet);
      }
    }

    const buddha = new THREE.Group(); buddha.position.set(0, 1.52, -6.5); buddha.scale.setScalar(1.3); scene.add(buddha);
    const bmLeg = new THREE.Mesh(SP(1, 20, 14), M.gold); bmLeg.scale.set(0.92, 0.3, 0.55); bmLeg.position.y = 0.3; buddha.add(bmLeg);
    [-1, 1].forEach((s) => {
      const kn = new THREE.Mesh(SP(0.32, 14, 10), M.gold); kn.position.set(s * 0.6, 0.3, 0.12); kn.scale.set(1, 0.62, 1); buddha.add(kn);
      const arm = new THREE.Mesh(new THREE.CapsuleGeometry(0.13, 0.52, 4, 8), M.gold);
      arm.position.set(s * 0.44, 0.86, 0.16); arm.rotation.z = s * 0.62; arm.rotation.x = 0.35; buddha.add(arm);
      const hand = new THREE.Mesh(SP(0.14, 10, 8), M.gold); hand.position.set(s * 0.13, 0.62, 0.46); buddha.add(hand);
      const ear = new THREE.Mesh(new THREE.CapsuleGeometry(0.05, 0.26, 3, 6), M.gold); ear.position.set(s * 0.37, 2.0, 0); buddha.add(ear);
      const eye = new THREE.Mesh(SP(0.045, 8, 6), M.ink); eye.position.set(s * 0.13, 2.18, 0.33); eye.scale.set(1.5, 0.5, 0.5); buddha.add(eye);
    });
    const bmTorso = new THREE.Mesh(SP(0.62, 18, 14), M.gold); bmTorso.scale.set(1, 1.22, 0.78); bmTorso.position.y = 1.08; buddha.add(bmTorso);
    const bmHead = new THREE.Mesh(SP(0.36, 18, 14), M.gold); bmHead.position.y = 2.12; bmHead.scale.set(1, 1.08, 0.96); buddha.add(bmHead);
    const bmTop = new THREE.Mesh(SP(0.16, 12, 10), M.gold); bmTop.position.y = 2.56; buddha.add(bmTop);

    const haloGlow = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 4.6), new THREE.MeshBasicMaterial({ map: glowT, color: 0xffd98a, transparent: true, opacity: 0.85, depthWrite: false, blending: THREE.AdditiveBlending }));
    haloGlow.position.set(0, 4.2, -8.62); haloGlow.scale.setScalar(1.3); scene.add(haloGlow);
    const haloRing = new THREE.Mesh(new THREE.TorusGeometry(1.45, 0.07, 12, 48), M.gold); haloRing.position.set(0, 4.24, -8.2); scene.add(haloRing);
    const haloRing2 = new THREE.Mesh(new THREE.TorusGeometry(1.98, 0.04, 10, 56), M.goldDim); haloRing2.position.set(0, 4.05, -8.36); scene.add(haloRing2);

    scene.add(new THREE.AmbientLight(0xa88a62, 1.15));
    scene.add(new THREE.HemisphereLight(0xffe2b4, 0x2a180c, 1.0));
    const sun = new THREE.DirectionalLight(0xffe8c8, 1.7); sun.position.set(3, 12, 9); scene.add(sun);
    const spot = new THREE.SpotLight(0xffe2a8, 90, 32, 0.5, 0.65, 1.3);
    spot.position.set(0, 8.8, -0.8); spot.target.position.set(0, 3.2, -6.5); scene.add(spot); scene.add(spot.target);
    const buddhaLight = new THREE.PointLight(0xffcf70, 30, 22, 2); buddhaLight.position.set(0, 4.4, -5.0); scene.add(buddhaLight);

    /* ── 향로 + 연기 파티클 ── */
    const inc = new THREE.Group(); inc.position.set(2.9, 0.6, -5.8); scene.add(inc);
    const incBowl = new THREE.Mesh(C(0.3, 0.2, 0.3, 16), M.bronze); incBowl.position.y = 0.15; inc.add(incBowl);
    const incRim = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.045, 8, 20), M.bronze); incRim.rotation.x = Math.PI / 2; incRim.position.y = 0.3; inc.add(incRim);
    for (let i = 0; i < 3; i++) {
      const stk = new THREE.Mesh(C(0.012, 0.012, 0.56, 5), M.woodDark);
      stk.position.set((i - 1) * 0.09, 0.52, (i === 1 ? -0.05 : 0.04)); stk.rotation.x = (i - 1) * 0.12; inc.add(stk);
      const tip = new THREE.Mesh(SP(0.026, 6, 5), new THREE.MeshBasicMaterial({ color: 0xff8a3a })); tip.position.set((i - 1) * 0.09, 0.81, (i - 1) * 0.02); inc.add(tip);
    }
    const SMOKE_N = 36;
    const smPos = new Float32Array(SMOKE_N * 3);
    const smPh = [];
    for (let i = 0; i < SMOKE_N; i++) { smPh.push({ ph: i / SMOKE_N, dx: (i % 3 - 1) * 0.05 }); smPos[i * 3 + 1] = -100; }
    const smGeo = new THREE.BufferGeometry(); smGeo.setAttribute('position', new THREE.BufferAttribute(smPos, 3));
    const smTex = sp3Tex(THREE, 64, 64, (x) => {
      const g = x.createRadialGradient(32, 32, 2, 32, 32, 30);
      g.addColorStop(0, 'rgba(232,226,212,.75)'); g.addColorStop(0.55, 'rgba(210,204,190,.28)'); g.addColorStop(1, 'rgba(200,194,180,0)');
      x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    });
    const smMat = new THREE.PointsMaterial({ map: smTex, color: 0xe0dac8, size: 0.42, transparent: true, opacity: 0.55, depthWrite: false, sizeAttenuation: true });
    const smoke = new THREE.Points(smGeo, smMat); smoke.frustumCulled = false; scene.add(smoke);

    /* ── 연등 6개 — 천장 들보에 매달린 홍등 + PointLight(밝히기 연동) ── */
    const lanterns = [];
    TP_LANTERNS.forEach((L, i) => {
      const piv = new THREE.Group(); piv.position.set(L.x, 6.4, L.z); scene.add(piv);
      const cord = new THREE.Mesh(C(0.018, 0.018, 0.9, 6), M.woodDark); cord.position.y = -0.45; piv.add(cord);
      const lmat = new THREE.MeshStandardMaterial({ color: 0xc8341f, emissive: 0xff5a2a, emissiveIntensity: 0.1, roughness: 0.6 });
      const lbody = new THREE.Mesh(SP(0.36, 16, 12), lmat); lbody.scale.set(1, 1.12, 1); lbody.position.y = -1.14; piv.add(lbody);
      const capT = new THREE.Mesh(C(0.17, 0.17, 0.07, 12), M.goldDim); capT.position.y = -0.72; piv.add(capT);
      const capB = new THREE.Mesh(C(0.15, 0.15, 0.06, 12), M.goldDim); capB.position.y = -1.55; piv.add(capB);
      const tassel = new THREE.Mesh(C(0.03, 0.05, 0.3, 6), lmat); tassel.position.y = -1.74; piv.add(tassel);
      const glowMat = new THREE.SpriteMaterial({ map: glowT, color: 0xffb060, transparent: true, opacity: 0.05, depthWrite: false, blending: THREE.AdditiveBlending });
      const glow = new THREE.Sprite(glowMat); glow.scale.set(2.6, 2.6, 1); glow.position.y = -1.14; piv.add(glow);
      const light = new THREE.PointLight(0xffa860, 0, 15, 2); light.position.set(0, -1.14, 0.2); piv.add(light);
      lanterns.push({ piv, mat: lmat, glowMat, light, f: 0, ph: i * 0.9 });
    });

    /* ── 좌선 방석 5개 · 목탁 · 파동 링 ── */
    TP_CUSHIONS.forEach((c, i) => {
      const cm = i === 2 ? M.cushionRed : M.cushion;
      const cu = new THREE.Mesh(C(0.56, 0.64, 0.16, 22), cm); cu.position.set(c.x, 0.08, c.z); scene.add(cu);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.022, 6, 28), M.goldDim); rim.rotation.x = Math.PI / 2; rim.position.set(c.x, 0.165, c.z); scene.add(rim);
    });
    const mk = new THREE.Group(); mk.position.set(TP_MOKTAK.x, 0, TP_MOKTAK.z); scene.add(mk);
    const mkPillow = new THREE.Mesh(C(0.5, 0.56, 0.14, 18), M.cushionRed); mkPillow.position.y = 0.07; mk.add(mkPillow);
    const mkBody = new THREE.Mesh(SP(0.4, 16, 12), M.wood); mkBody.scale.set(1, 0.74, 0.72); mkBody.position.y = 0.36; mk.add(mkBody);
    const mkMallet = new THREE.Mesh(C(0.03, 0.035, 0.62, 8), M.woodDark); mkMallet.position.set(0.42, 0.52, 0.1); mkMallet.rotation.z = -0.72; mk.add(mkMallet);
    const mkHead = new THREE.Mesh(SP(0.1, 10, 8), M.woodDark); mkHead.position.set(0.64, 0.76, 0.1); mk.add(mkHead);
    const mokRings = [];
    for (let i = 0; i < 2; i++) {
      const r = new THREE.Mesh(new THREE.RingGeometry(0.9, 0.98, 48), new THREE.MeshBasicMaterial({ color: 0xffd66e, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
      r.rotation.x = -Math.PI / 2; r.position.set(TP_MOKTAK.x, 0.045, TP_MOKTAK.z); r.visible = false; scene.add(r); mokRings.push(r);
    }

    /* ══ v4.10.1 · 법당 3D 리마스터 — 단청 처마 · 기와 지붕 · 색색 공중 연등 · 싱잉볼 · 연등 날리기 · 날씨 리그 ══ */
    function dancheongTex() {
      return sp3Tex(THREE, 128, 128, (x) => {
        x.fillStyle = '#1f5f4f'; x.fillRect(0, 0, 128, 128);
        for (let i = 0; i < 4; i++) {
          const y = i * 32;
          x.fillStyle = i % 2 ? '#2f7a5f' : '#1d6a52'; x.fillRect(0, y, 128, 32);
          x.fillStyle = '#b8362c'; x.fillRect(0, y + 24, 128, 8);
          x.fillStyle = '#f2c14e';
          for (let k = 0; k < 6; k++) { x.beginPath(); x.arc(10 + k * 22 + (i % 2) * 11, y + 12, 5, 0, Math.PI * 2); x.fill(); }
          x.strokeStyle = '#7fe0c0'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, y + 3); x.lineTo(128, y + 3); x.stroke();
        }
      });
    }
    const dMat = new THREE.MeshStandardMaterial({ map: dancheongTex(), roughness: 0.8 });
    add(B(0.5, 0.5, 19.2), dMat, 6.25, 6.34, -0.2);
    add(B(0.5, 0.5, 19.2), dMat, -6.25, 6.34, -0.2);
    const tileMat = new THREE.MeshStandardMaterial({ color: 0x25303a, roughness: 0.8, metalness: 0.1 });
    add(B(2.4, 0.26, 20.4), tileMat, -7.5, 7.15, -0.3, 0, 0, -0.34);
    add(B(2.4, 0.26, 20.4), tileMat, 7.5, 7.15, -0.3, 0, 0, 0.34);
    add(B(16.8, 0.26, 2.2), tileMat, 0, 7.15, -10.4, 0.32, 0, 0);
    [-8.2, -4.4, -0.4, 3.7, 7.9].forEach((z) => { add(SP(0.16, 8, 6), M.goldDim, -8.45, 6.72, z); add(SP(0.16, 8, 6), M.goldDim, 8.45, 6.72, z); });
    /* 색색 공중 연등 — 처마 아래 옹기종기 매달린 연등 28개 */
    const decoLanterns = [];
    const DL_COLS = [0xff6fa8, 0x7fe08a, 0xffd45e, 0xff9a4e, 0x6fd6ff, 0xc08cff];
    [-6.2, -1.8, 2.4, 6.4].forEach((z, row) => {
      for (let i = 0; i < 7; i++) {
        const lx = -5.4 + i * 1.8 + (row % 2) * 0.4;
        const col = DL_COLS[(i + row * 2) % DL_COLS.length];
        const lm = new THREE.MeshStandardMaterial({ color: col, emissive: col, emissiveIntensity: 0.85, roughness: 0.55 });
        const piv = new THREE.Group(); piv.position.set(lx, 6.2, z); scene.add(piv);
        const cord = new THREE.Mesh(C(0.012, 0.012, 0.5, 5), M.woodDark); cord.position.y = -0.25; piv.add(cord);
        const lb = new THREE.Mesh(SP(0.24, 12, 10), lm); lb.scale.set(1, 1.15, 1); lb.position.y = -0.72; piv.add(lb);
        const cap = new THREE.Mesh(C(0.1, 0.1, 0.05, 8), M.goldDim); cap.position.y = -0.45; piv.add(cap);
        const ts = new THREE.Mesh(C(0.02, 0.03, 0.2, 5), lm); ts.position.y = -1.02; piv.add(ts);
        const gm = new THREE.SpriteMaterial({ map: glowT, color: col, transparent: true, opacity: 0.45, depthWrite: false, blending: THREE.AdditiveBlending });
        const gs = new THREE.Sprite(gm); gs.scale.set(1.5, 1.5, 1); gs.position.y = -0.72; piv.add(gs);
        decoLanterns.push({ piv: piv, mat: lm, gm: gm, ph: i * 0.6 + row });
      }
    });
    /* 싱잉볼 — 오른쪽 방석 위 청동 발우 + 망치 + 파동 링 */
    const bowlG = new THREE.Group(); bowlG.position.set(4.4, 0, -4.2); scene.add(bowlG);
    const bowlCush = new THREE.Mesh(C(0.5, 0.56, 0.14, 16), M.cushion); bowlCush.position.y = 0.07; bowlG.add(bowlCush);
    const bowlBody = new THREE.Mesh(SP(0.44, 18, 12), M.bronze); bowlBody.scale.set(1, 0.72, 1); bowlBody.position.y = 0.35; bowlG.add(bowlBody);
    const bowlRim = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.05, 8, 22), M.goldDim); bowlRim.rotation.x = Math.PI / 2; bowlRim.position.y = 0.6; bowlG.add(bowlRim);
    const bowlStick = new THREE.Mesh(C(0.03, 0.035, 0.7, 8), M.woodDark); bowlStick.position.set(0.5, 0.5, 0.1); bowlStick.rotation.z = -0.8; bowlG.add(bowlStick);
    const bowlGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0xffe2a0, transparent: true, opacity: 0.15, depthWrite: false, blending: THREE.AdditiveBlending });
    const bowlGlow = new THREE.Sprite(bowlGlowMat); bowlGlow.scale.set(2, 2, 1); bowlGlow.position.set(4.4, 0.7, -4.2); scene.add(bowlGlow);
    const bowlRings = [];
    for (let i = 0; i < 3; i++) { const r = new THREE.Mesh(new THREE.RingGeometry(0.9, 0.98, 48), new THREE.MeshBasicMaterial({ color: 0x9be8ff, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })); r.rotation.x = -Math.PI / 2; r.position.set(4.4, 0.05, -4.2); r.visible = false; scene.add(r); bowlRings.push(r); }
    /* 연등 날리기 — 하늘로 떠오르는 연등 */
    const floatG = new THREE.Group(); floatG.position.set(0, 1.6, 2.0); floatG.visible = false; scene.add(floatG);
    const flMat = new THREE.MeshStandardMaterial({ color: 0xffb0d0, emissive: 0xff6aa8, emissiveIntensity: 1.3, roughness: 0.5 });
    const flBody = new THREE.Mesh(SP(0.36, 14, 10), flMat); flBody.scale.set(1, 1.2, 1); floatG.add(flBody);
    const flBase = new THREE.Mesh(C(0.34, 0.4, 0.1, 12), M.goldDim); flBase.position.y = -0.4; floatG.add(flBase);
    const flGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0xffc0da, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending });
    const flGlow = new THREE.Sprite(flGlowMat); flGlow.scale.set(2.4, 2.4, 1); floatG.add(flGlow);
    const wRig = spWeatherRig(THREE, scene, { getMode: function () { return W.weather || 'clear'; }, renderer: renderer, exposure: renderer.toneMappingExposure, rainBox: { x0: -7, x1: 7, y0: 1, y1: 12.5, z0: -9, z1: 9 }, fwBox: { x0: -4.5, x1: 4.5, y0: 4.5, y1: 8, z0: -8, z1: 1 } });
    /* ── 금빛 입자 버스트 ── */
    const P_MAX = 120;
    const pPos = new Float32Array(P_MAX * 3); for (let i = 0; i < P_MAX; i++) pPos[i * 3 + 1] = -100;
    const pGeo = new THREE.BufferGeometry(); pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
    const pMat = new THREE.PointsMaterial({ map: glowT, color: 0xffd98a, size: 0.3, transparent: true, opacity: 0.95, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
    const parts = [];
    const points = new THREE.Points(pGeo, pMat); points.frustumCulled = false; scene.add(points);
    function burst(x, y, z, n) {
      for (let i = 0; i < n; i++) {
        if (parts.length >= P_MAX) break;
        const a = Math.random() * Math.PI * 2, r = Math.random() * 0.6, life = 1.1 + Math.random() * 1.2;
        parts.push({ x: x + Math.cos(a) * r, y: y + Math.random() * 0.5, z: z + Math.sin(a) * r * 0.6, vx: (Math.random() - 0.5) * 0.8, vy: 0.9 + Math.random() * 1.6, vz: (Math.random() - 0.5) * 0.5, life, max: life });
      }
    }

    /* ── 캐릭터 리그 (공용 spBuildAntRig · 내 캐릭터 보라 승복) ── */
    const rigs = [];
    rigs.push(spBuildAntRig(THREE, scene, { outfit: 0x7b5cc4, isMe: true, maleCol: 0x3f66c8, femaleCol: 0xd478b8, skin: M.skin, dark: M.dark }));
    W.npcs.forEach((n, i) => rigs.push(spBuildAntRig(THREE, scene, { outfit: n.outfit, isMe: false, sex: n.sex, skin: M.skin, dark: M.dark, style: avRandNpcStyle(i + 21) })));

    function poseRig(rig, c) {
      const t = W.time, ph = c.ph || 0;
      const bow = Math.max(0, Math.min(1, c.bow || 0));
      const bb = bow * bow * (3 - 2 * bow);
      const s = Math.max(0, Math.min(1, c.sit || 0));
      const ss = s * s * (3 - 2 * s);
      const mkp = Math.max(0, Math.min(1, c.mok || 0));
      const moving = !!c.moving && bb < 0.05 && ss < 0.1;
      const sw = moving ? Math.sin(c.walk) * 0.55 : 0;
      const idle = 1 - Math.min(1, bb + ss + (moving ? 1 : 0) + mkp);
      const breath = Math.sin(t * 1.6 + ph) * 0.018 * idle;
      const bob = (moving ? Math.abs(Math.sin(c.walk)) * 0.05 : 0) + breath;
      rig.g.position.set(c.x, -0.26 * ss - 0.14 * bb + bob, c.z);
      rig.g.rotation.y = c.dir;
      rig.g.rotation.z = 0;
      /* 108배 — 몸 전체를 앞으로 깊숙이 숙였다 일어나는 절 모션 */
      rig.body.rotation.x = bb * 1.05;
      rig.torso.scale.y = 1 - 0.12 * bb - 0.03 * ss + breath * 1.2;
      rig.legL.rotation.x = sw * (1 - bb) * (1 - ss) + 0.32 * bb - 1.45 * ss;
      rig.legR.rotation.x = -sw * (1 - bb) * (1 - ss) + 0.32 * bb - 1.45 * ss;
      rig.legL.rotation.z = 0.82 * ss;
      rig.legR.rotation.z = -0.82 * ss;
      const swing = -sw * 0.8 * (1 - bb) * (1 - ss);
      const bowArm = -1.25 * bb;
      const sitArm = -0.62 * ss;
      const mokSwing = mkp > 0 ? (-0.4 - Math.sin(mkp * Math.PI) * 1.15) : 0;
      rig.armL.rotation.x = (swing + bowArm + sitArm) * (1 - mkp);
      rig.armR.rotation.x = (swing + bowArm + sitArm) * (1 - mkp) + mokSwing;
      rig.armL.rotation.z = (0.08 + 0.32 * bb + 0.34 * ss) * (1 - mkp);
      rig.armR.rotation.z = (-0.08 - 0.32 * bb - 0.34 * ss) * (1 - mkp) + (mkp > 0 ? -0.12 * mkp : 0);
      rig.head.rotation.x = 0.42 * bb + 0.14 * ss + Math.sin(t * 1.25 + ph) * 0.04 * idle;
      rig.head.rotation.y = Math.sin(t * 0.62 + ph) * 0.2 * idle;
      rig.head.rotation.z = 0;
      const plm = Math.max(0, Math.min(1, c.palms || 0)); const pp2 = plm * plm * (3 - 2 * plm);
      if (pp2 > 0.001) {
        rig.armL.rotation.x = rig.armL.rotation.x * (1 - pp2) - 1.2 * pp2;
        rig.armR.rotation.x = rig.armR.rotation.x * (1 - pp2) - 1.2 * pp2;
        rig.armL.rotation.z = rig.armL.rotation.z * (1 - pp2) + 0.5 * pp2;
        rig.armR.rotation.z = rig.armR.rotation.z * (1 - pp2) - 0.5 * pp2;
      }
    }

    /* v4.10.1 · 자유 카메라 */
    const fcCam = spFreeCam(THREE, canvas, { minAbs: 3.2, maxAbs: 40 });
    const camBase = new THREE.Vector3(); const camTarget = new THREE.Vector3();
    function fit() {
      const a = D.w / Math.max(1, D.h);
      camera.aspect = a;
      if (a >= 1.25) { camera.fov = 46; camera.position.set(0, 8.0, 17.5); camTarget.set(0, 2.8, -3.2); }
      else if (a >= 0.85) { camera.fov = 50; camera.position.set(0, 9.6, 20.5); camTarget.set(0, 2.6, -3.2); }
      else { camera.fov = 54; camera.position.set(0, 11.4, 24.0); camTarget.set(0, 2.3, -3.0); }
      camBase.copy(camera.position); camera.lookAt(camTarget);
      camera.updateProjectionMatrix();
    }

    const api = {
      mode: 'webgl', gl: renderer.getContext(),
      resize(w, h) {
        D.w = Math.max(1, w); D.h = Math.max(1, h);
        renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
        renderer.setSize(D.w, D.h, false);
        fit();
      },
      project(x, y, z) { const v = new THREE.Vector3(x, y, z).project(camera); return { x: (v.x * 0.5 + 0.5) * D.w, y: (-v.y * 0.5 + 0.5) * D.h, visible: v.z > -1 && v.z < 1 }; },
      burst,
      setSex(sex) { spApplySex(rigs[0], sex); },
      setStyle(st) { try { avApplyStyleSp(rigs[0], st || avLoadStyle()); } catch (_) {} },
      camZoom(f) { fcCam.zoomBy(f); },
      camReset() { fcCam.reset(); },
      camState() { return { yaw: Math.round(fcCam.yaw * 100) / 100, pitch: Math.round(fcCam.pitch * 100) / 100, zoom: Math.round(fcCam.zoom * 100) / 100 }; },
      getYaw() { return fcCam.getYaw(); },
      dispose() { try { renderer.dispose(); } catch (_) {} },
      snap() { try { api.render(0.016); } catch (_) {} return canvas; },
      render(dt) {
        const t = W.time, d = dt || 0.016;
        poseRig(rigs[0], W.player);
        for (let i = 0; i < W.npcs.length; i++) if (rigs[i + 1]) poseRig(rigs[i + 1], W.npcs[i]);
        /* 연등 — lit 개수만큼 하나씩 밝아짐 */
        for (let i = 0; i < lanterns.length; i++) {
          const L = lanterns[i];
          const tgt = i < W.lit ? 1 : 0;
          L.f += (tgt - L.f) * Math.min(1, 0.1 + d * 3.4);
          const fl = 0.9 + 0.1 * Math.sin(t * 5.2 + L.ph);
          L.mat.emissiveIntensity = 0.1 + 1.35 * L.f * fl;
          L.glowMat.opacity = 0.04 + 0.72 * L.f;
          L.light.intensity = 16 * L.f * fl;
          L.piv.rotation.z = Math.sin(t * 0.8 + L.ph) * 0.055;
          L.piv.rotation.x = Math.sin(t * 0.6 + L.ph * 1.3) * 0.03;
        }
        haloGlow.material.opacity = 0.78 + 0.12 * Math.sin(t * 1.5);
        M.gold.emissiveIntensity = 0.5 + 0.16 * Math.sin(t * 1.8);
        spot.intensity = 82 + 10 * Math.sin(t * 1.4);
        /* 향로 연기 */
        for (let i = 0; i < SMOKE_N; i++) {
          const q = smPh[i];
          const prog = (t * 0.16 + q.ph) % 1;
          smPos[i * 3] = 2.9 + q.dx + Math.sin(t * 0.7 + q.ph * 20) * 0.26 * prog;
          smPos[i * 3 + 1] = 1.5 + prog * 2.8;
          smPos[i * 3 + 2] = -5.8 + Math.cos(t * 0.5 + q.ph * 14) * 0.12 * prog;
        }
        smGeo.attributes.position.needsUpdate = true;
        smMat.opacity = 0.42 + 0.12 * Math.sin(t * 1.1);
        /* 목탁 바닥 금빛 파동 링 */
        if (W.mokAge >= 0 && W.mokAge < 1.15) {
          for (let i = 0; i < mokRings.length; i++) {
            const ag = W.mokAge - i * 0.22;
            if (ag < 0) { mokRings[i].visible = false; continue; }
            mokRings[i].visible = true;
            const rr = 0.35 + ag * 2.5;
            mokRings[i].scale.set(rr, rr, 1);
            mokRings[i].material.opacity = Math.max(0, 0.85 * (1 - ag / 1.05));
          }
        } else { for (let i = 0; i < mokRings.length; i++) mokRings[i].visible = false; }
        /* 금빛 입자 */
        for (let i = parts.length - 1; i >= 0; i--) {
          const q = parts[i]; q.life -= d;
          if (q.life <= 0) { parts.splice(i, 1); continue; }
          q.vy -= 1.6 * d; q.x += q.vx * d; q.y += q.vy * d; q.z += q.vz * d;
        }
        for (let i = 0; i < P_MAX; i++) {
          if (i < parts.length) { const q = parts[i]; pPos[i * 3] = q.x; pPos[i * 3 + 1] = q.y; pPos[i * 3 + 2] = q.z; }
          else pPos[i * 3 + 1] = -100;
        }
        pGeo.attributes.position.needsUpdate = true;
        pMat.size = 0.26 + 0.06 * Math.sin(t * 7);
        /* ══ v4.10.1 · 법당 리마스터 — 공중 연등 · 싱잉볼 · 연등 날리기 · 향 연기 · 날씨 ══ */
        for (let i = 0; i < decoLanterns.length; i++) {
          const dl = decoLanterns[i];
          dl.piv.rotation.z = Math.sin(t * 0.9 + dl.ph) * 0.07; dl.piv.rotation.x = Math.sin(t * 0.7 + dl.ph * 1.2) * 0.04;
          dl.mat.emissiveIntensity = 0.65 + 0.28 * Math.sin(t * 2.4 + dl.ph); dl.gm.opacity = 0.34 + 0.14 * Math.sin(t * 2.1 + dl.ph);
        }
        const bowlAge = (W.bowlT !== undefined && W.bowlT >= 0) ? (t - W.bowlT) : -1;
        bowlGlowMat.opacity = 0.12 + (bowlAge >= 0 && bowlAge < 4 ? 0.6 * Math.exp(-bowlAge * 0.9) : 0.05) + 0.04 * Math.sin(t * 2.2);
        for (let i = 0; i < bowlRings.length; i++) {
          const ag = bowlAge - i * 0.32;
          if (ag < 0 || ag > 2.4) { bowlRings[i].visible = false; continue; }
          bowlRings[i].visible = true; const rr = 0.4 + ag * 2.1; bowlRings[i].scale.set(rr, rr, 1); bowlRings[i].material.opacity = Math.max(0, 0.7 * (1 - ag / 2.4));
        }
        const flAge = (W.floatT !== undefined && W.floatT >= 0) ? (t - W.floatT) : -1;
        floatG.visible = flAge >= 0 && flAge < 5.5;
        if (floatG.visible) { const fk = flAge / 5.5; floatG.position.set(Math.sin(t * 0.8) * 0.7, 1.6 + fk * 7.2, 2.0 - fk * 1.5); floatG.rotation.y = t * 1.1; flGlowMat.opacity = 0.85 * Math.min(1, (1 - fk) * 2.2); }
        const incB = (W.incenseT !== undefined && W.incenseT >= 0) ? Math.max(0, 1 - (t - W.incenseT) / 1.8) : 0;
        smMat.size = 0.42 + 0.3 * incB; smMat.opacity = 0.42 + 0.12 * Math.sin(t * 1.1) + 0.42 * incB;
        wRig.update(d, t);
        fcCam.update(d); fcCam.apply(camera, camBase, camTarget);
        renderer.render(scene, camera);
      },
    };
    return api;
  }

  /* ── ☸️ 법당 2D 폴백 뷰 (Three.js 로드 실패 · WebGL 불가 시 기존 drawTemple 그대로) ── */
  function createTemple2DView(canvas, W) {
    const g = canvas.getContext('2d'); if (!g) return null;
    const D = { w: 320, h: 240, dpr: 1 };
    const st2 = { bows: 0, bowP: 0, med: false, lit: 0, mokAge: -1, parts: [], bub: '', bubUntil: -1, t: 0 };
    function project(x, y, z) {
      const px = D.w * 0.5 + x * (D.w / 13) * 0.92;
      const py = D.h * 0.76 + ((clamp(z, -4.5, 7.5) + 4.5) / 12) * D.h * 0.19;
      return { x: px, y: py - y * (D.h / 15), visible: true };
    }
    return {
      mode: '2d',
      resize(w, h) { D.w = w; D.h = h; D.dpr = Math.min(2, window.devicePixelRatio || 1); canvas.width = Math.round(w * D.dpr); canvas.height = Math.round(h * D.dpr); },
      project,
      burst(x, y, z, n) {
        const p = project(x, y, z);
        for (let i = 0; i < n; i++) {
          if (st2.parts.length > 90) break;
          const life = 1.2 + Math.random() * 1.4;
          st2.parts.push({ x: p.x + (Math.random() - 0.5) * 20, y: p.y + (Math.random() - 0.5) * 14, vy: -(18 + Math.random() * 40), vx: (Math.random() - 0.5) * 20, life, max: life });
        }
      },
      setSex() {},
      render(dt) {
        st2.bows = W.bows; st2.bowP = W.player.bow; st2.med = W.med; st2.lit = W.lit; st2.mokAge = W.mokAge; st2.bub = W.bub; st2.bubUntil = W.bubUntil; st2.t = W.time;
        if (dt) for (let i = st2.parts.length - 1; i >= 0; i--) { const q = st2.parts[i]; q.life -= dt; q.y += q.vy * dt; q.x += q.vx * dt; q.vy += 14 * dt; if (q.life <= 0) st2.parts.splice(i, 1); }
        g.setTransform(D.dpr, 0, 0, D.dpr, 0, 0);
        drawTemple(g, { w: D.w, h: D.h, t: W.time }, st2);
      },
      snap() { try { this.render(0); } catch (_) {} return canvas; },
      dispose() {},
    };
  }

  function mountTemple(host, opts) {
    const o = opts || {};
    host.classList.add('w480-sp-scene');
    host.innerHTML = `
      <div class="w480-pr-3d w480-sp-stage">
        <canvas class="w480-pr-cv" aria-label="${esc(T('spTempleTtl'))}"></canvas>
        <div class="w480-pr-tags"></div>
        <div class="w480-game w480-rhythm" hidden>
          <div class="w480-game-hd"><b>🥁 <span class="w480-rhythm-ttl"></span></b><button type="button" class="w480-game-x w480-rhythm-x" aria-label="${esc(T('tpRhythmClose'))}">✕</button></div>
          <p class="w480-game-sub w480-rhythm-sub"></p>
          <div class="w480-rhythm-track"><div class="w480-rhythm-line"></div><div class="w480-rhythm-notes"></div><div class="w480-rhythm-judge"></div></div>
          <div class="w480-rhythm-foot"><span class="w480-rhythm-score"></span><button type="button" class="w480-rhythm-hit">${esc(T('tpRhythmHit'))}</button></div>
          <div class="w480-rhythm-res" hidden><b></b><p></p><div class="w480-rhythm-res-act"><button type="button" class="w480-rhythm-again">${esc(T('tpRhythmAgain'))}</button><button type="button" class="w480-rhythm-close">${esc(T('tpRhythmClose'))}</button></div></div>
        </div>
        <div class="w480-pr-joy" role="application" aria-label="${esc(T('chJoy'))}"><span class="w480-pr-joy-base" aria-hidden="true"></span><div class="w480-pr-joy-knob"></div></div>
        <div class="w480-pr-3dhint">${esc(T('chHint'))}</div>
        <div class="w480-pr-3dload">${esc(T('tpLoading'))}</div>
      </div>
      <div class="w480-sp-ctl">
        <button type="button" class="w480-actbtn" data-tp="bow">🙏 <span>${esc(T('tpBow'))}</span></button>
        <button type="button" class="w480-actbtn" data-tp="moktak">🪵 <span>${esc(T('tpMoktak'))}</span></button>
        <button type="button" class="w480-actbtn" data-tp="med">🧘 <span>${esc(T('tpMeditate'))}</span></button>
        <button type="button" class="w480-actbtn" data-tp="lantern">🪷 <span>${esc(T('tpLantern'))}</span></button>
        <button type="button" class="w480-actbtn" data-tp="incense">🪔 <span>${esc(T('tpIncense'))}</span></button>
        <button type="button" class="w480-actbtn" data-tp="bowl">🔔 <span>${esc(T('tpBowl'))}</span></button>
        <button type="button" class="w480-actbtn" data-tp="float">🎐 <span>${esc(T('tpFloat'))}</span></button>
        <button type="button" class="w480-actbtn" data-tp="palms">🤲 <span>${esc(T('tpPalms'))}</span></button>
        <button type="button" class="w480-actbtn w480-act-rhythm" data-tp="rhythm">🥁 <span>${esc(T('tpRhythm'))}</span></button>
      </div>`;
    const stageEl = host.querySelector('.w480-pr-3d');
    const cv = host.querySelector('canvas');
    const tagsEl = host.querySelector('.w480-pr-tags');
    const joyEl = host.querySelector('.w480-pr-joy');
    const knobEl = host.querySelector('.w480-pr-joy-knob');
    const loadEl = host.querySelector('.w480-pr-3dload');
    const hintEl = host.querySelector('.w480-pr-3dhint');
    const actBtns = Array.prototype.slice.call(host.querySelectorAll('.w480-actbtn'));

    let alive = true, view = null, raf = 0, lastNow = 0, visible = true, active = false, ro = null, io = null;
    const dims = { w: 320, h: 240 };

    const W = {
      time: 0, dt: 0.016,
      joy: { dx: 0, dy: 0, on: false },
      keys: { up: false, down: false, left: false, right: false },
      player: { x: TP_START.x, z: TP_START.z, dir: TP_START.dir, moving: false, walk: 0, bow: 0, sit: 0, mok: 0, palms: 0, palmsGoal: 0, ph: 0.5 },
      npcs: TP_NPC_DEFS.map((d, i) => ({
        nick: d.nick, outfit: d.outfit, sex: d.sex, x: d.x, z: d.z, dir: d.dir, state: d.state,
        walk: Math.random() * 6, ph: i * 1.37 + 0.4, moving: false, bow: 0, sit: d.state === 'sit' ? 1 : 0, mok: 0,
        waitT: 1 + Math.random() * 3, stepDir: i % 2 ? 1 : -1,
        bubble: '', bubbleOn: false, bubbleUntil: 0,
      })),
      bubbleNext: 2.2, bubbleShownAt: -99,
      bows: 0, bowT: -1, bowDur: 0.95,
      med: false, medSeat: null,
      lit: 0,
      mokAge: -1,
      bub: '', bubUntil: -1,
      /* v4.10.1 · 향 · 싱잉볼 · 연등 날리기 · 합장 · 날씨 */
      weather: 'clear', incenseT: -99, bowlT: -99, floatT: -99,
    };
    const st = W;   /* v4.9.5 getState 호환 — st.bows · st.lit · st.med · st.bub */
    function say(txt, sec) { st.bub = txt; st.bubUntil = W.time + (sec || 3.2); }

    /* 🏷️ 라벨·말풍선 DOM */
    const mkTag = (cls, html) => { const d = document.createElement('div'); d.className = 'w480-pr-tag' + (cls ? ' ' + cls : ''); d.innerHTML = html; tagsEl.appendChild(d); return d; };
    const playerTag = mkTag('w480-pr-tag-me', '<span></span>');
    const playerTagTxt = playerTag.querySelector('span');
    playerTagTxt.textContent = (o.getNick && o.getNick()) || T('chMe');
    const npcTags = W.npcs.map((n) => mkTag('', '<span>' + esc(n.nick) + '</span>'));
    const npcBubs = W.npcs.map(() => { const d = document.createElement('div'); d.className = 'w480-pr-bub'; tagsEl.appendChild(d); return d; });
    const playerBub = document.createElement('div'); playerBub.className = 'w480-pr-bub'; tagsEl.appendChild(playerBub);
    /* v4.9.7 · 법당 NPC 말풍선 — 예배당과 같은 규칙(한 번에 한 명만 · 12~25초 간격) */
    let lastNpcSay = '';
    function sayNpc(n) {
      let pick = TP_SHORT_SAY[Math.floor(Math.random() * TP_SHORT_SAY.length)];
      if (pick === lastNpcSay && TP_SHORT_SAY.length > 1) pick = TP_SHORT_SAY[(TP_SHORT_SAY.indexOf(pick) + 1 + Math.floor(Math.random() * (TP_SHORT_SAY.length - 1))) % TP_SHORT_SAY.length];
      lastNpcSay = pick;
      n.bubble = pick; n.bubbleOn = true;
      n.bubbleUntil = W.time + 2.6 + Math.random() * 1.4;
      W.bubbleShownAt = W.time;
      W.bubbleNext = n.bubbleUntil + 9.4 + Math.random() * 11.2;
    }
    function maybeNpcBubble() {
      for (let i = 0; i < W.npcs.length; i++) {
        const n = W.npcs[i];
        if (n.bubbleOn && W.time >= n.bubbleUntil) n.bubbleOn = false;
        if (n.bubbleOn) return;
      }
      if (W.time < W.bubbleNext) return;
      const who = Math.floor(Math.random() * W.npcs.length);
      if (W.npcs[who]) sayNpc(W.npcs[who]);
    }

    function syncActBtns() {
      actBtns.forEach((b) => {
        const k = b.getAttribute('data-tp');
        const on = (k === 'med' && W.med) || (k === 'lantern' && W.lit >= 6) ||
          (k === 'incense' && (W.time - W.incenseT) < 2.2) || (k === 'bowl' && (W.time - W.bowlT) < 2.4) ||
          (k === 'float' && (W.time - W.floatT) < 4.5) || (k === 'palms' && W.player.palmsGoal === 1) ||
          (k === 'rhythm' && RHY.running);
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    /* ══ v4.10.1 · 🥁 목탁 리듬 챌린지 — 3D 뷰 위 낙하하는 황금 연꽃을 타이밍에 맞춰 터치 ══ */
    const rhEl = host.querySelector('.w480-rhythm');
    const rhTrack = host.querySelector('.w480-rhythm-track');
    const rhNotes = host.querySelector('.w480-rhythm-notes');
    const rhJudge = host.querySelector('.w480-rhythm-judge');
    const rhScore = host.querySelector('.w480-rhythm-score');
    const rhHitBtn = host.querySelector('.w480-rhythm-hit');
    const RHY = { on: false, running: false, notes: [], score: 0, combo: 0, best: 0, hits: 0, misses: 0, spawnT: 0, judgeT: -9, judgeTxt: '' };
    const RH_HIT = 0.84, RH_SPD = 1 / 1.75;
    function rhJudgeWord(txt, cls) {
      RHY.judgeTxt = txt; RHY.judgeT = W.time;
      if (rhJudge) { rhJudge.textContent = txt; rhJudge.className = 'w480-rhythm-judge' + (cls ? ' ' + cls : '') + (txt ? ' show' : ''); }
    }
    function rhPaintScore() { if (rhScore) rhScore.textContent = T('tpRhythmScore', { n: RHY.score, c: RHY.combo, b: RHY.best }); }
    function rhClearNotes() { RHY.notes.forEach((n) => { try { n.el.remove(); } catch (_) {} }); RHY.notes = []; }
    function rhSpawn() {
      const el = document.createElement('div'); el.className = 'w480-rnote'; el.textContent = '🪷';
      if (rhNotes) rhNotes.appendChild(el);
      RHY.notes.push({ el: el, y: 0, hit: false });
    }
    function rhHits(add) {
      RHY.hits += 1; RHY.combo += 1;
      if (RHY.combo > RHY.best) RHY.best = RHY.combo;
      RHY.score += add + Math.min(20, Math.floor(RHY.combo / 10) * 2);
      if (RHY.combo === 10) { W.lit = Math.max(W.lit, 2); toast(T('tpRhythmM10')); spLanternChime(); syncActBtns(); }
      else if (RHY.combo === 30) { W.lit = Math.max(W.lit, 4); toast(T('tpRhythmM30')); spFxSingingBowl(); syncActBtns(); }
      else if (RHY.combo === 108) { W.lit = 6; toast(T('tpRhythmM108'), { ms: 3200 }); spFxFanfare(); syncActBtns(); if (view) { try { view.burst(0, 2.4, 0, 80); } catch (_) {} } }
    }
    function rhHit() {
      if (!RHY.running) return;
      let bestN = null, bd = 9;
      for (let i = 0; i < RHY.notes.length; i++) {
        const n = RHY.notes[i]; if (n.hit) continue;
        const d = Math.abs(n.y - RH_HIT); if (d < bd) { bd = d; bestN = n; }
      }
      W.mokAge = 0; spMoktakSound();
      if (view) { try { view.burst(TP_MOKTAK.x, 0.5, TP_MOKTAK.z, 10); } catch (_) {} }
      if (bestN && bd <= 0.075) { bestN.hit = true; rhHits(10); rhJudgeWord(T('tpRhythmPerfect'), 'perfect'); }
      else if (bestN && bd <= 0.16) { bestN.hit = true; rhHits(5); rhJudgeWord(T('tpRhythmGood'), 'good'); }
      else { RHY.combo = 0; RHY.misses += 1; rhJudgeWord(T('tpRhythmMiss'), 'miss'); }
      rhPaintScore();
    }
    function rhStart() {
      if (RHY.running) return;
      RHY.running = true; RHY.on = true; RHY.score = 0; RHY.combo = 0; RHY.hits = 0; RHY.misses = 0; RHY.spawnT = W.time + 0.35;
      rhClearNotes();
      if (rhEl) rhEl.hidden = false;
      const rt1 = host.querySelector('.w480-rhythm-ttl'); if (rt1) rt1.textContent = T('tpRhythmTtl');
      const rt2 = host.querySelector('.w480-rhythm-sub'); if (rt2) rt2.textContent = T('tpRhythmSub');
      if (rhHitBtn) rhHitBtn.textContent = T('tpRhythmHit');
      rhPaintScore(); rhJudgeWord('', '');
      syncActBtns();
    }
    function rhClose() {
      RHY.running = false; RHY.on = false; rhClearNotes();
      if (rhEl) rhEl.hidden = true;
      if (rhJudge) rhJudge.className = 'w480-rhythm-judge';
      syncActBtns();
    }
    function stepRhythm(dt) {
      if (!RHY.running) return;
      if (W.time >= RHY.spawnT) { rhSpawn(); RHY.spawnT = W.time + 0.78; }
      for (let i = RHY.notes.length - 1; i >= 0; i--) {
        const n = RHY.notes[i];
        if (n.hit) { n.y += dt * RH_SPD * 1.6; if (n.y > 1.15) { try { n.el.remove(); } catch (_) {} RHY.notes.splice(i, 1); } else n.el.style.top = (n.y * 100).toFixed(1) + '%'; continue; }
        n.y += dt * RH_SPD;
        if (n.y > 1.06) { try { n.el.remove(); } catch (_) {} RHY.notes.splice(i, 1); RHY.combo = 0; RHY.misses += 1; rhJudgeWord(T('tpRhythmMiss'), 'miss'); rhPaintScore(); continue; }
        n.el.style.top = (n.y * 100).toFixed(1) + '%';
      }
      if (RHY.judgeTxt && W.time - RHY.judgeT > 0.6) { rhJudgeWord('', ''); RHY.judgeTxt = ''; }
    }
    if (rhHitBtn) rhHitBtn.addEventListener('click', rhHit);
    if (rhTrack) rhTrack.addEventListener('pointerdown', function (e) { try { e.preventDefault(); } catch (_) {} rhHit(); });
    if (rhEl) {
      const rx1 = rhEl.querySelector('.w480-rhythm-x'); if (rx1) rx1.addEventListener('click', rhClose);
      const rx2 = rhEl.querySelector('.w480-rhythm-close'); if (rx2) rx2.addEventListener('click', rhClose);
      const rag = rhEl.querySelector('.w480-rhythm-again'); if (rag) rag.addEventListener('click', function () { RHY.running = false; rhStart(); });
    }
    function nearestCushion(x, z) {
      let best = null, bd = 1e9;
      TP_CUSHIONS.forEach((c) => { const d = Math.hypot(c.x - x, c.z - z); if (d < bd) { bd = d; best = c; } });
      return best;
    }
    function startMed() {
      W.med = true; W.medSeat = nearestCushion(W.player.x, W.player.z);
      W.bowT = -1; W.player.bow = 0;
      say(T('tpMeditateOn'), 3);
      spTpMeditate(true);
      syncActBtns();
    }
    function stopMed(silent) {
      if (!W.med) return;
      W.med = false;
      if (!silent) say(T('tpMeditateOff'), 3);
      spTpMeditate(false);
      syncActBtns();
    }
    actBtns.forEach((b) => b.addEventListener('click', () => {
      if (!alive) return;
      const k = b.getAttribute('data-tp');
      b.classList.add('tap'); setTimeout(() => b.classList.remove('tap'), 180);
      if (k === 'bow') {
        if (W.bows >= 108) { W.bows = 0; say(T('tpBowReset'), 3); spFxSoftThud(110, 0.08); syncActBtns(); return; }
        if (W.med) stopMed(true);
        W.bows += 1; W.bowT = 0; W.player.bow = 0;
        spTpBowSound();
        if (W.bows >= 108) {
          if (view) { try { view.burst(W.player.x, 1.4, W.player.z, 46); } catch (_) {} }
          say(T('tpBowDone'), 4.5);
          spFxBellTone(523.25, { rev: 0.8, gain: 0.8, dur: 3.2 });
          toast(T('tpBowDone'), { ms: 3200 });
        } else if (W.bows % 27 === 0) say(T('tpBowStep', { n: W.bows }), 2.6);
      } else if (k === 'moktak') {
        W.mokAge = 0; spMoktakSound(); say(T('tpTap'), 2.2);
        if (view) { try { view.burst(TP_MOKTAK.x, 0.5, TP_MOKTAK.z, 10); } catch (_) {} }
      } else if (k === 'med') {
        if (W.med) stopMed(); else startMed();
      } else if (k === 'lantern') {
        if (W.lit >= 6) { say(T('tpLanternMax'), 3); return; }
        W.lit += 1; spLanternChime();
        const L = TP_LANTERNS[W.lit - 1];
        if (view && L) { try { view.burst(L.x, 4.4, L.z, 14); } catch (_) {} }
        say(T('tpLanternOn', { n: W.lit }), 3);
        syncActBtns();
      } else if (k === 'incense') {
        W.incenseT = W.time; spFxIncense(); say(T('tpIncenseBub'), 3); syncActBtns();
      } else if (k === 'bowl') {
        W.bowlT = W.time; spFxSingingBowl(); say(T('tpBowlBub'), 3.4); syncActBtns();
        setTimeout(() => { if (alive) syncActBtns(); }, 2500);
      } else if (k === 'float') {
        W.floatT = W.time; spLanternChime(); say(T('tpFloatBub'), 3.4);
        if (view) { try { view.burst(0, 2.0, 2.0, 26); } catch (_) {} }
        syncActBtns();
      } else if (k === 'palms') {
        W.player.palmsGoal = W.player.palmsGoal ? 0 : 1;
        if (W.player.palmsGoal) { spFxSoftThud(90, 0.08); say(T('tpPalmsBub'), 3); } else spFxSoftThud(140, 0.05);
        syncActBtns();
      } else if (k === 'rhythm') {
        if (RHY.running) rhClose(); else rhStart();
      }
    }));

    /* ── 월드 스텝 ── */
    function movePlayer(dx, dz) {
      if (dx) { const nx = W.player.x + dx; if (!tpCollides(nx, W.player.z)) W.player.x = nx; }
      if (dz) { const nz = W.player.z + dz; if (!tpCollides(W.player.x, nz)) W.player.z = nz; }
    }
    function stepPlayer(dt) {
      const p = W.player;
      const ix = (W.joy.on ? W.joy.dx : 0) + (W.keys.right ? 1 : 0) - (W.keys.left ? 1 : 0);
      const iz = (W.joy.on ? W.joy.dy : 0) + (W.keys.down ? 1 : 0) - (W.keys.up ? 1 : 0);
      const m = Math.hypot(ix, iz);
      const wantMove = m > 0.15;
      if (wantMove && W.med) stopMed(true);
      if (W.med && W.medSeat) {
        /* 가장 가까운 방석으로 이동해 가부좌 */
        p.x += (W.medSeat.x - p.x) * Math.min(1, dt * 5);
        p.z += (W.medSeat.z - p.z) * Math.min(1, dt * 5);
        p.dir += chAngleDelta(Math.PI, p.dir) * Math.min(1, dt * 8);
        p.moving = false;
      } else if (wantMove) {
        const k = Math.min(1, m) / m;
        const cyaw = (view && view.getYaw) ? view.getYaw() : 0;
        const iw = spJoyToWorld(ix * k, iz * k, cyaw);
        movePlayer(iw.x * 3.2 * dt, iw.z * 3.2 * dt);
        p.dir += chAngleDelta(Math.atan2(iw.x, iw.z), p.dir) * Math.min(1, dt * 11);
        p.moving = true; p.walk += dt * 9.5 * Math.max(0.45, Math.min(1, m));
      } else { p.moving = false; }
      /* 108배 — 한 번 누를 때마다 깊이 숙였다 일어나는 모션 */
      if (W.bowT >= 0) {
        W.bowT += dt;
        const k = W.bowT / W.bowDur;
        if (k >= 1) { W.bowT = -1; p.bow = 0; }
        else {
          const lin = k < 0.4 ? (k / 0.4) : (1 - (k - 0.4) / 0.6);
          p.bow = lin * lin * (3 - 2 * lin);
        }
      }
      /* 목탁 — 손 움직임(0.8초) */
      if (W.mokAge >= 0) { W.mokAge += dt; if (W.mokAge > 1.15) W.mokAge = -1; }
      p.mok = (W.mokAge >= 0 && W.mokAge < 0.8) ? Math.sin((W.mokAge / 0.8) * Math.PI) : 0;
      p.sit += ((W.med ? 1 : 0) - p.sit) * Math.min(1, dt * 6);
      p.palms += ((p.palmsGoal ? 1 : 0) - p.palms) * Math.min(1, dt * 6);
      if (W.bub && W.time > W.bubUntil) W.bub = '';
    }
    function stepNpc(n, dt) {
      if (n.state === 'sit') { n.sit += (1 - n.sit) * Math.min(1, dt * 5); n.moving = false; return; }
      if (n.state === 'stand') {
        n.moving = false; n.sit += (0 - n.sit) * Math.min(1, dt * 5);
        n.dir += chAngleDelta(Math.PI, n.dir) * Math.min(1, dt * 3);
        return;
      }
      /* 천천히 걷다 잠깐 멈추기를 반복 */
      n.sit += (0 - n.sit) * Math.min(1, dt * 5);
      if (n.waitT > 0) { n.waitT -= dt; n.moving = false; return; }
      const tx = n.x + n.stepDir * 0.6;
      if (tx < -2.6 || tx > 2.6) { n.stepDir *= -1; n.waitT = 1.6 + Math.random() * 2.4; return; }
      n.x += n.stepDir * 0.85 * dt;
      n.dir += chAngleDelta(n.stepDir > 0 ? Math.PI / 2 : -Math.PI / 2, n.dir) * Math.min(1, dt * 6);
      n.moving = true; n.walk += dt * 6.5;
      if (Math.random() < dt * 0.22) n.waitT = 1.4 + Math.random() * 2.6;
    }

    /* ── 라벨·말풍선 위치 갱신 ── */
    function placeEl(el, p, vis) {
      if (!vis || !p || p.x < -40 || p.x > dims.w + 40 || p.y < -20 || p.y > dims.h + 60) {
        if (el.style.visibility !== 'hidden') el.style.visibility = 'hidden';
        return;
      }
      if (el.style.visibility === 'hidden') el.style.visibility = 'visible';
      el.style.transform = 'translate3d(' + p.x.toFixed(1) + 'px,' + p.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
    }
    function updateLabels() {
      if (!view || !view.project) return;
      placeEl(playerTag, view.project(W.player.x, 2.06 - 0.2 * W.player.sit, W.player.z), true);
      for (let i = 0; i < W.npcs.length; i++) {
        const n = W.npcs[i];
        placeEl(npcTags[i], view.project(n.x, 2.02 - 0.2 * n.sit, n.z), true);
        const nb = npcBubs[i];
        const show = n.bubbleOn && n.bubble && W.time < n.bubbleUntil;
        if (show) {
          if (nb.textContent !== n.bubble) nb.textContent = n.bubble;
          const np = view.project(n.x, 2.42 - 0.2 * n.sit, n.z);
          const lim = Math.min(86, dims.w / 2); np.x = Math.max(lim, Math.min(dims.w - lim, np.x));
          nb.style.transform = 'translate3d(' + np.x.toFixed(1) + 'px,' + np.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
          if (!nb.classList.contains('on')) nb.classList.add('on');
        } else if (nb.classList.contains('on')) nb.classList.remove('on');
      }
      const showBub = W.bub && W.time < W.bubUntil;
      if (showBub && view.mode === 'webgl') {
        if (playerBub.textContent !== W.bub) playerBub.textContent = W.bub;
        const bp = view.project(W.player.x, 2.46 - 0.24 * W.player.sit, W.player.z);
        playerBub.style.transform = 'translate3d(' + bp.x.toFixed(1) + 'px,' + bp.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
        if (!playerBub.classList.contains('on')) playerBub.classList.add('on');
      } else if (playerBub.classList.contains('on')) playerBub.classList.remove('on');
    }

    /* ── 조이스틱 ── */
    let joyPid = null;
    function joyMove(e) {
      const r = joyEl.getBoundingClientRect();
      const cx0 = r.left + r.width / 2, cy0 = r.top + r.height / 2;
      let dx = (e.clientX - cx0) / (r.width * 0.5), dy = (e.clientY - cy0) / (r.height * 0.5);
      const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
      W.joy.dx = dx; W.joy.dy = dy; W.joy.on = true;
      const maxR = r.width * 0.3;
      knobEl.style.transform = 'translate(' + (dx * maxR).toFixed(1) + 'px,' + (dy * maxR).toFixed(1) + 'px)';
    }
    function joyDown(e) {
      if (joyPid !== null) return;
      joyPid = e.pointerId;
      try { joyEl.setPointerCapture(joyPid); } catch (_) {}
      joyEl.classList.add('on');
      try { joyMove(e); } catch (_) {}
      try { e.preventDefault(); } catch (_) {}
    }
    function joyMoveEv(e) { if (joyPid === e.pointerId) { try { joyMove(e); } catch (_) {} try { e.preventDefault(); } catch (_) {} } }
    function joyEnd(e) {
      if (joyPid === null || (e && e.pointerId !== undefined && e.pointerId !== joyPid)) return;
      joyPid = null; W.joy.on = false; W.joy.dx = 0; W.joy.dy = 0;
      joyEl.classList.remove('on'); knobEl.style.transform = '';
    }
    joyEl.addEventListener('pointerdown', joyDown);
    joyEl.addEventListener('pointermove', joyMoveEv);
    joyEl.addEventListener('pointerup', joyEnd);
    joyEl.addEventListener('pointercancel', joyEnd);
    joyEl.addEventListener('lostpointercapture', joyEnd);

    /* ── 키보드 WASD/방향키 ── */
    const KEY_CODE = { KeyW: 'up', KeyS: 'down', KeyA: 'left', KeyD: 'right', ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };
    function isTyping(e) {
      const t = e && e.target; if (!t || !t.tagName) return false;
      const tag = t.tagName.toLowerCase();
      return tag === 'input' || tag === 'textarea' || tag === 'select' || t.isContentEditable;
    }
    function nearViewport() {
      try { const r = stageEl.getBoundingClientRect(); return r.bottom > 70 && r.top < window.innerHeight - 70; } catch (_) { return false; }
    }
    function onKeyDown(e) {
      if (!alive || !active) return;
      if (isTyping(e)) return;
      const k = KEY_CODE[e.code]; if (!k) return;
      if (!nearViewport()) return;
      W.keys[k] = true;
      if (e.code.indexOf('Arrow') === 0) { try { e.preventDefault(); } catch (_) {} }
    }
    function onKeyUp(e) { const k = KEY_CODE[e.code]; if (k) W.keys[k] = false; }
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);

    function resize() {
      if (!alive) return;
      const r = stageEl.getBoundingClientRect();
      const w = Math.max(120, Math.round(r.width)), h = Math.max(120, Math.round(r.height));
      dims.w = w; dims.h = h;
      if (view && view.resize) { try { view.resize(w, h); } catch (_) {} }
    }

    /* v4.10.1 · 근접 상호작용 플로팅 배지 (법당) */
    const poi = spMakePois(tagsEl);
    function poiTp(k) { const b = host.querySelector('.w480-actbtn[data-tp="' + k + '"]'); if (b) b.click(); }
    poi.set([
      { id: 'moktak', x: TP_MOKTAK.x, z: TP_MOKTAK.z, y: 1.6, r: 1.9, label: function () { return T('envMoktak'); }, run: function () { poiTp('moktak'); } },
      { id: 'bowl', x: 4.4, z: -4.2, y: 1.5, r: 2.2, label: function () { return T('envBowl'); }, run: function () { poiTp('bowl'); } },
      { id: 'incense', x: 2.9, z: -5.8, y: 1.6, r: 2.3, label: function () { return T('envIncense'); }, run: function () { poiTp('incense'); } },
      { id: 'bow', x: 0, z: 1.6, y: 1.7, r: 1.7, label: function () { return T('envBow'); }, run: function () { poiTp('bow'); } },
    ]);
    function loop(now) {
      if (!alive) return;
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
      lastNow = now;
      if (document.visibilityState === 'hidden') return;
      if (!active || !visible) return;
      W.time += dt; W.dt = dt;
      stepPlayer(dt);
      stepRhythm(dt);
      for (let i = 0; i < W.npcs.length; i++) stepNpc(W.npcs[i], dt);
      if (view) { try { view.render(dt); } catch (_) {} }
      maybeNpcBubble();
      updateLabels();
      try { poi.update(W.player.x, W.player.z, view); } catch (_) {}
    }

    loadThreeOnce().then((T3) => {
      if (!alive) return;
      if (T3 && webglOk()) { try { view = createTempleView(T3, cv, W); } catch (_) { view = null; } }
      if (!view) { try { view = createTemple2DView(cv, W); } catch (_) { view = null; } }
      if (!view) { if (loadEl) { loadEl.textContent = T('tpFail'); loadEl.classList.remove('off'); } return; }
      if (loadEl) loadEl.classList.add('off');
      resize();
      try { if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(() => resize()); ro.observe(stageEl); } } catch (_) {}
      try {
        if (typeof IntersectionObserver !== 'undefined') {
          io = new IntersectionObserver((es) => { visible = !!(es[0] && es[0].isIntersecting); if (visible) resize(); }, { threshold: 0.02 });
          io.observe(stageEl);
        }
      } catch (_) {}
      window.addEventListener('resize', resize);
      window.addEventListener('orientationchange', resize);
      lastNow = performance.now();
      raf = requestAnimationFrame(loop);
    });

    /* 📷 캡처 — renderer.render 동기 호출로 검은 화면 없이 1080px 다크&골드 카드 */
    function capture() {
      if (!view) { toast(T('tpFail')); return null; }
      let snap = null;
      try { snap = view.snap ? view.snap() : null; } catch (_) { snap = null; }
      if (!snap || !snap.width || !snap.height) { toast(T('capFail')); return null; }
      let out = null;
      try {
        out = spaceCardCanvas(snap, {
          title: T('spTempleTtl'), badge: T('spCapBadge'),
          lines: [T('tpBowCnt', { n: W.bows }), T('tpLanternCnt', { n: W.lit })],
          foot: T('tpCapFoot'),
          name: 'market-live-temple-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png',
          text: T('spTempleTtl') + ' · ' + T('tpBowCnt', { n: W.bows }) + '\n— https://chartlive.github.io/',
        });
      } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return null; }
      openWidgetCap(out.cv, out.name, out.text);
      return out;
    }

    const api = {
      el: host, st,
      getState() {
        return {
          ready: !!view, mode: view ? view.mode : 'none', weather: W.weather, three: !!(view && view.mode === 'webgl'),
          bows: W.bows, lit: W.lit, med: W.med, bub: W.bub, bubOn: !!(W.bub && W.time < W.bubUntil),
          bowT: Math.round(W.bowT * 100) / 100, bowP: Math.round(W.player.bow * 100) / 100,
          mokAge: Math.round(W.mokAge * 100) / 100, palms: Math.round(W.player.palms * 100) / 100,
          incenseAge: W.time - W.incenseT, bowlAge: W.time - W.bowlT, floatAge: W.time - W.floatT,
          rhythm: { on: !!RHY.running, score: RHY.score, combo: RHY.combo, best: RHY.best, hits: RHY.hits, misses: RHY.misses, notes: RHY.notes.length, judge: RHY.judgeTxt, near: RHY.notes.some((n) => !n.hit && Math.abs(n.y - RH_HIT) < 0.075) },
          player: { x: Math.round(W.player.x * 100) / 100, z: Math.round(W.player.z * 100) / 100, dir: Math.round(W.player.dir * 100) / 100, bow: Math.round(W.player.bow * 100) / 100, sit: Math.round(W.player.sit * 100) / 100, moving: !!W.player.moving, seat: W.medSeat ? W.medSeat.id : '' },
          npcs: W.npcs.map((n) => ({ nick: n.nick, sex: n.sex, state: n.state, x: Math.round(n.x * 100) / 100, z: Math.round(n.z * 100) / 100, sit: Math.round(n.sit * 100) / 100, bubble: n.bubble, bubbleOn: !!(n.bubbleOn && W.time < n.bubbleUntil) })),
          bubblesOn: W.npcs.filter((n) => n.bubbleOn && W.time < n.bubbleUntil).length,
          seats: TP_CUSHIONS.length, lanterns: TP_LANTERNS.length, sex: spSex(),
          cam: (view && view.camState) ? view.camState() : null, poi: poi.active, style: avLoadStyle(),
        };
      },
      project(x, y, z) { return view && view.project ? view.project(x, y, z) : null; },
      resize() { try { resize(); } catch (_) {} },
      activate() { active = true; try { resize(); } catch (_) {} },
      deactivate() { active = false; try { joyEnd(); } catch (_) {} W.keys.up = W.keys.down = W.keys.left = W.keys.right = false; },
      setSex(sex) { try { if (view && view.setSex) view.setSex(sex); } catch (_) {} },
      setWeather(mode) { W.weather = mode || 'clear'; },
      setStyle(st) { try { if (view && view.setStyle) view.setStyle(st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { try { return (view && view.avatarInfo) ? view.avatarInfo() : null; } catch (_) { return null; } },
      camZoom(f) { try { if (view && view.camZoom) view.camZoom(f); } catch (_) {} },
      camReset() { try { if (view && view.camReset) view.camReset(); } catch (_) {} },
      getCam() { return (view && view.camState) ? view.camState() : null; },
      getPoi() { return poi.active; },
      openRhythm() { rhStart(); },
      rhythmHit() { rhHit(); },
      closeRhythm() { rhClose(); },
      refresh() {
        const tKeys = { bow: 'tpBow', moktak: 'tpMoktak', med: 'tpMeditate', lantern: 'tpLantern', incense: 'tpIncense', bowl: 'tpBowl', float: 'tpFloat', palms: 'tpPalms', rhythm: 'tpRhythm' };
        actBtns.forEach((b) => { const k = b.getAttribute('data-tp'); const sp2 = b.querySelector('span'); if (sp2 && tKeys[k]) sp2.textContent = T(tKeys[k]); });
        if (host.querySelector('.w480-rhythm-ttl')) host.querySelector('.w480-rhythm-ttl').textContent = T('tpRhythmTtl');
        if (host.querySelector('.w480-rhythm-sub')) host.querySelector('.w480-rhythm-sub').textContent = T('tpRhythmSub');
        if (rhHitBtn) rhHitBtn.textContent = T('tpRhythmHit');
        rhPaintScore();
        if (hintEl) hintEl.textContent = T('chHint');
        if (loadEl) loadEl.textContent = T('tpLoading');
        try { resize(); } catch (_) {}
      },
      capture,
      destroy() {
        alive = false;
        try { cancelAnimationFrame(raf); } catch (_) {}
        try { if (ro) ro.disconnect(); } catch (_) {}
        try { if (io) io.disconnect(); } catch (_) {}
        window.removeEventListener('keydown', onKeyDown);
        window.removeEventListener('keyup', onKeyUp);
        window.removeEventListener('resize', resize);
        window.removeEventListener('orientationchange', resize);
        try { joyEl.removeEventListener('pointerdown', joyDown); joyEl.removeEventListener('pointermove', joyMoveEv); joyEl.removeEventListener('pointerup', joyEnd); joyEl.removeEventListener('pointercancel', joyEnd); joyEl.removeEventListener('lostpointercapture', joyEnd); } catch (_) {}
        try { if (view && view.dispose) view.dispose(); } catch (_) {}
        try { host.innerHTML = ''; } catch (_) {}
        if (window.__ML_TEMPLE3D === api) { try { delete window.__ML_TEMPLE3D; } catch (_) { window.__ML_TEMPLE3D = null; } }
      },
    };
    try { window.__ML_TEMPLE3D = api; } catch (_) {}
    return api;
  }
  /* ══════════════════════════════════════════════════════════════════
     🖥️ 트레이딩룸 — 어두운 방 · 모니터 6대(실시간 시세·차트) · 주식/코인 모드
     · 의자 앉기 · 풀매수! · 손절! · 라면 · 커피 · 잠자기 · 한잔하기
     ══════════════════════════════════════════════════════════════════ */
  const SP_DRINKS = [
    { key: 'soju', ic: '🥃', k: 'drSoju', col: '#8fd14f' },
    { key: 'beer', ic: '🍺', k: 'drBeer', col: '#f0b429' },
    { key: 'somaek', ic: '🍻', k: 'drSomaek', col: '#e2c275' },
    { key: 'cola', ic: '🥤', k: 'drCola', col: '#a0522d' },
    { key: 'zero', ic: '🖤', k: 'drZero', col: '#9aa4b2' },
  ];
  function mountDrinkPop(stage, onPick) {
    const el = h('div', 'w480-sp-pop');
    el.hidden = true;
    el.innerHTML = `<div class="w480-sp-popbox"><b>${esc(T('drTitle'))}</b>
      <div class="w480-sp-drinks">${SP_DRINKS.map((d) => `<button type="button" data-drink="${d.key}">${esc(T(d.k))}</button>`).join('')}</div>
      <button type="button" class="w480-sp-popx" data-drink="">${esc(T('drCancel'))}</button></div>`;
    stage.appendChild(el);
    el.addEventListener('click', (e) => {
      if (e.target === el) { el.hidden = true; return; }
      const b = e.target && e.target.closest ? e.target.closest('[data-drink]') : null;
      if (!b) return;
      const k = b.getAttribute('data-drink') || '';
      el.hidden = true;
      if (!k) return;
      const d = SP_DRINKS.find((x) => x.key === k);
      if (d) onPick(d);
    });
    return {
      el,
      open() { el.hidden = false; },
      close() { el.hidden = true; },
      refresh() {
        const b = el.querySelector('b'); if (b) b.textContent = T('drTitle');
        Array.prototype.forEach.call(el.querySelectorAll('[data-drink]'), (n) => {
          const k = n.getAttribute('data-drink');
          const d = SP_DRINKS.find((x) => x.key === k);
          n.textContent = d ? T(d.k) : T('drCancel');
        });
      },
    };
  }
  const SP_LIVE_MS = 4000;   /* v4.9.9q · 트레이딩룸 6모니터 실시간 시세 갱신 주기(ms) */
  /* v4.9.9q · 트레이딩룸 6모니터 — 주식: 코스피·코스닥·삼성전자·SK하이닉스·나스닥100·원/달러
     코인: BTC·ETH·SOL·XRP·DOGE·김치프리미엄. 4초마다 spTradeQuotes 로 시세만 가볍게 다시 받는다.
     · id = 앱 state.quotes 키(실패 시 보완용 · 코인은 업비트 WebSocket 실시간이 1순위)
     · s = 미니 차트용 일봉 시리즈(위젯 mem 캐시 10분) — 새 시세는 꼬리에 이어 붙어 선이 살아 움직인다 */
  const SP_TRADE_DEFS = {
    stock: [
      { key: 'kospi', id: 'kospi', name: '코스피', sub: 'KOSPI', kind: 'pt', s: () => naverSeries('index', 'KOSPI', 60) },
      { key: 'kosdaq', id: 'kosdaq', name: '코스닥', sub: 'KOSDAQ', kind: 'pt', s: () => naverSeries('index', 'KOSDAQ', 60) },
      { key: 'samsung', id: 'samsung', name: '삼성전자', sub: '005930', kind: 'krw', s: () => naverSeries('item', '005930', 60) },
      { key: 'hynix', id: 'hynix', name: 'SK하이닉스', sub: '000660', kind: 'krw', s: () => naverSeries('item', '000660', 60) },
      { key: 'ndx', id: 'ndx', name: '나스닥100', sub: 'NDX', kind: 'pt', s: () => yahooSeries('^NDX', 60) },
      { key: 'usdkrw', id: 'usdkrw', name: '원/달러', sub: 'FX', kind: 'won', s: null },
    ],
    coin: [
      { key: 'btc', id: 'btc', name: '비트코인', sub: 'BTC', kind: 'krw', s: () => upbitCandles('KRW-BTC', 60) },
      { key: 'eth', id: 'eth', name: '이더리움', sub: 'ETH', kind: 'krw', s: () => upbitCandles('KRW-ETH', 60) },
      { key: 'sol', id: 'sol', name: '솔라나', sub: 'SOL', kind: 'krw', s: () => upbitCandles('KRW-SOL', 60) },
      { key: 'xrp', id: 'xrp', name: '리플', sub: 'XRP', kind: 'krw', s: () => upbitCandles('KRW-XRP', 60) },
      { key: 'doge', id: 'doge', name: '도지코인', sub: 'DOGE', kind: 'krw', s: () => upbitCandles('KRW-DOGE', 60) },
      { key: 'kimchi', id: '', name: '김치프리미엄', sub: 'KIMP', kind: 'pct', s: null },
    ],
  };
  /* CNBC 여러 심볼 한 번에 — 워커 프록시 캐시 ct 초(기본 3초) */
  async function spCnbcBatch(syms, ct) {
    const list = (Array.isArray(syms) ? syms : [syms]).filter(Boolean);
    if (!list.length) return {};
    const u = 'https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=' +
      encodeURIComponent(list.join('|')) +
      '&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1';
    const j = await jget(viaProxy(u, ct === undefined ? 3 : ct), 9000);
    const q = j && j.FormattedQuoteResult && j.FormattedQuoteResult.FormattedQuote;
    const arr = Array.isArray(q) ? q : (q ? [q] : []);
    const out = {};
    arr.forEach((d) => {
      if (!d || d.code !== 0) return;
      const p = num(d.last);
      if (!(p > 0)) return;
      const c = num(d.change);
      const prev = isNum(c) ? p - c : num(d.previous_day_closing);
      out[String(d.symbol || '').toUpperCase()] = { p, pc: num(d.change_pct), prev, src: 'CNBC' };
    });
    return out;
  }
  /* v4.9.9q · 6모니터 최신 시세만 가볍게 — 4초마다 호출(주식: 네이버 2콜 + CNBC 1콜 · 코인: 앱 WS 실시간 우선, 없으면 업비트 1콜) */
  async function spTradeQuotes(mode) {
    const out = {};
    const qs = cval('quotes', null) || {};
    const put = (key, q) => { if (q && isNum(num(q.p)) && num(q.p) > 0) out[key] = { p: num(q.p), pc: num(q.pc) }; };
    if (mode === 'coin') {
      /* 1) 앱 state.quotes — 업비트 WebSocket 실시간(1초 이내). 최근 60초 안 받은 값만 신뢰 */
      const defs = [['btc', 'KRW-BTC'], ['eth', 'KRW-ETH'], ['sol', 'KRW-SOL'], ['xrp', 'KRW-XRP'], ['doge', 'KRW-DOGE']];
      const missing = [];
      defs.forEach(([id, market]) => {
        const q = qs[id];
        const fresh = q && isNum(num(q.p)) && num(q.p) > 0 && isNum(num(q.ts)) && Math.abs(Date.now() - num(q.ts)) < 60000;
        if (fresh) out[id] = { p: num(q.p), pc: num(q.pc) };
        else missing.push([id, market]);
      });
      /* 2) 앱 시세가 없거나 오래됐으면 업비트 공개 API 한 번에 */
      if (missing.length) {
        const t = await upbitTickers(missing.map((m) => m[1]), 3).catch(() => ({}));
        missing.forEach(([id, market]) => {
          const d = t[market];
          if (d && isNum(d.p)) out[id] = { p: d.p, pc: d.pc };
          else put(id, qs[id]);
        });
      }
      /* 3) 김치프리미엄 = 업비트 BTC ÷ 원/달러 ÷ 글로벌 BTC - 1 */
      let kr = out.btc ? out.btc.p : NaN;
      const usdCtx = cval('usd', null) || {};
      let us = num(usdCtx.btc && usdCtx.btc.p);
      let fx = NaN;
      const fq = qs.usdkrw;
      if (fq && isNum(num(fq.p)) && num(fq.p) > 0 && isNum(num(fq.ts)) && Math.abs(Date.now() - num(fq.ts)) < 180000) fx = num(fq.p);
      if (!(fx > 0)) {
        const c = await spCnbcBatch(['KRW='], 3).catch(() => ({}));
        fx = c['KRW='] ? c['KRW='].p : NaN;
      }
      if (!(us > 0)) {
        const y = await yahooQuote('BTC-USD').catch(() => null);
        us = y ? y.p : NaN;
      }
      if (isNum(kr) && kr > 0 && isNum(us) && us > 0 && isNum(fx) && fx > 0) {
        const prem = (kr / fx / us - 1) * 100;
        out.kimchi = { p: prem, pc: prem };
      } else {
        const k = await kimchi().catch(() => null);
        if (k && isNum(k.premium)) out.kimchi = { p: k.premium, pc: k.premium };
      }
      return out;
    }
    /* 주식 모드 — 네이버(지수 2·종목 2) + CNBC(나스닥100·원/달러) 를 동시에 한 번씩 */
    const got = await Promise.all([
      naverPolling('index', ['KOSPI', 'KOSDAQ'], 3).catch(() => []),
      naverPolling('stock', ['005930', '000660'], 3).catch(() => []),
      spCnbcBatch(['.NDX', 'KRW='], 3).catch(() => ({})),
    ]);
    const idx = got[0] || [], stk = got[1] || [], cn = got[2] || {};
    idx.forEach((q) => {
      const c = String((q && q.code) || '').toUpperCase();
      if (c === 'KOSPI') put('kospi', q);
      else if (c === 'KOSDAQ') put('kosdaq', q);
    });
    stk.forEach((q) => {
      const c = String((q && q.code) || '');
      if (c === '005930') put('samsung', q);
      else if (c === '000660') put('hynix', q);
    });
    put('ndx', cn['.NDX'] || cn['NDX']);
    put('usdkrw', cn['KRW=']);
    /* 직접 조회가 비었으면 앱 state.quotes 로 보완 */
    [['kospi', 'kospi'], ['kosdaq', 'kosdaq'], ['samsung', 'samsung'], ['hynix', 'hynix'], ['ndx', 'ndx'], ['usdkrw', 'usdkrw']].forEach(([key, id]) => {
      if (out[key]) return;
      put(key, qs[id]);
    });
    return out;
  }
  async function spTradeRows(mode) {
    const defs = SP_TRADE_DEFS[mode] || SP_TRADE_DEFS.stock;
    const qm = await spTradeQuotes(mode).catch(() => ({}));
    return Promise.all(defs.map(async (d) => {
      const ser = d.s ? await d.s().catch(() => []) : [];
      const series = (ser || []).map((x) => num(x && x.c)).filter((v) => isNum(v)).slice(-40);
      const q = qm[d.key];
      return {
        key: d.key, name: d.name, sub: d.sub, kind: d.kind,
        p: q ? num(q.p) : NaN, pc: q ? num(q.pc) : NaN, series,
      };
    }));
  }
  function spPriceText(row) {
    if (!row || !isNum(row.p)) return '—';
    if (row.kind === 'krw') return row.p >= 1000 ? fmt(row.p, 0) + (LANG === 'ko' ? '원' : '') : fmt(row.p, row.p < 10 ? 3 : 1);
    if (row.kind === 'usd') return '$' + fmt(row.p, 2);
    if (row.kind === 'pct') return (row.p > 0 ? '+' : '') + fmt(row.p, 2) + '%';
    if (row.kind === 'won') return fmt(row.p, 2);
    return fmt(row.p, 2);
  }
  function spSpark(g, x, y, w, h, series, col) {
    if (!series || series.length < 2) {
      g.strokeStyle = 'rgba(120,150,190,.22)'; g.lineWidth = 1; g.setLineDash([2, 3]);
      g.beginPath(); g.moveTo(x, y + h * 0.6); g.lineTo(x + w, y + h * 0.6); g.stroke();
      g.setLineDash([]);
      return;
    }
    let mn = Infinity, mx = -Infinity;
    for (const v of series) { if (v < mn) mn = v; if (v > mx) mx = v; }
    const rng = mx - mn || 1;
    const pt = (i, v) => [x + (i / (series.length - 1)) * w, y + h - ((v - mn) / rng) * h];
    const grad = g.createLinearGradient(x, y, x, y + h);
    grad.addColorStop(0, col + '55'); grad.addColorStop(1, col + '00');
    g.beginPath();
    g.moveTo(x, y + h);
    series.forEach((v, i) => { const p = pt(i, v); g.lineTo(p[0], p[1]); });
    g.lineTo(x + w, y + h); g.closePath();
    g.fillStyle = grad; g.fill();
    g.beginPath();
    series.forEach((v, i) => { const p = pt(i, v); if (i) g.lineTo(p[0], p[1]); else g.moveTo(p[0], p[1]); });
    g.strokeStyle = col; g.lineWidth = Math.max(1.2, h * 0.06); g.lineJoin = 'round'; g.stroke();
  }
  function spScreen(g, x, y, w, h, row, t, glow) {
    g.fillStyle = '#080c13'; spRound(g, x, y, w, h, Math.max(2, w * 0.035)); g.fill();
    g.strokeStyle = glow > 0 ? 'rgba(120,220,170,.5)' : 'rgba(120,150,190,.26)';
    g.lineWidth = glow > 0 ? 1.4 : 1; g.stroke();
    const sx = x + w * 0.055, sy = y + h * 0.07, sw = w * 0.89, sh = h * 0.78;
    const sg = g.createLinearGradient(sx, sy, sx, sy + sh);
    sg.addColorStop(0, glow < 0 ? '#2a0d12' : (glow > 0 ? '#0a2018' : '#08111d'));
    sg.addColorStop(1, glow < 0 ? '#18070a' : (glow > 0 ? '#06130e' : '#0a1a2a'));
    g.fillStyle = sg; spRound(g, sx, sy, sw, sh, 1.5); g.fill();
    if (!row) {
      g.fillStyle = 'rgba(150,175,205,.6)'; g.font = '800 ' + (w * 0.1).toFixed(1) + 'px ' + FONT;
      g.fillText('···', sx + sw * 0.08, sy + sh * 0.55);
      return;
    }
    const has = isNum(row.p);
    const up = isNum(row.pc) ? row.pc > 0 : null;
    const col = row.kind === 'pct' ? (row.p >= 0 ? '#ff8a5c' : '#5b9dff') : (up === null ? '#8fa0bf' : up ? '#ff5d6c' : '#5b9dff');
    g.fillStyle = '#b9cbe2'; g.font = '800 ' + Math.max(5.5, w * 0.082).toFixed(1) + 'px ' + FONT;
    g.fillText(String(row.name).slice(0, 8), sx + sw * 0.05, sy + sh * 0.24);
    g.fillStyle = has ? '#eef4ff' : '#5f708a';
    g.font = '850 ' + Math.max(6.5, w * 0.105).toFixed(1) + 'px ' + FONT;
    g.fillText(spPriceText(row), sx + sw * 0.05, sy + sh * 0.50);
    if (isNum(row.pc)) {
      g.fillStyle = col; g.font = '800 ' + Math.max(5.5, w * 0.082).toFixed(1) + 'px ' + FONT;
      g.fillText((row.pc > 0 ? '+' : '') + fmt(row.pc, 2) + '%', sx + sw * 0.05, sy + sh * 0.68);
    }
    spSpark(g, sx + sw * 0.04, sy + sh * 0.72, sw * 0.92, sh * 0.24, row.series, col);
  }
  function drawTrading(g, S, st) {
    const w = S.w, h = S.h, t = S.t;
    const u = Math.min(w / 360, h / 270) * 56;   /* 디자인 단위(≈56) — 모든 크기가 이 단위의 배수 */
    /* 방 */
    const bg = g.createLinearGradient(0, 0, 0, h);
    bg.addColorStop(0, '#0a0d14'); bg.addColorStop(0.55, '#0e131c'); bg.addColorStop(1, '#06080c');
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    /* 벽 패널 */
    g.strokeStyle = 'rgba(70,90,120,.13)'; g.lineWidth = 1;
    for (let i = 1; i < 7; i++) { g.beginPath(); g.moveTo(w * (i / 7), 0); g.lineTo(w * (i / 7), h * 0.66); g.stroke(); }
    /* 창문(오른쪽) — 밤 도시 */
    const wx = w * 0.79, wy = h * 0.14, ww = w * 0.18, wh = h * 0.24;
    g.fillStyle = '#0b1730'; g.fillRect(wx, wy, ww, wh);
    for (let i = 0; i < 14; i++) {
      const bx = wx + ((i * 37) % (ww - 8)) + 2, bh = wh * (0.2 + ((i * 53) % 60) / 100);
      g.fillStyle = i % 3 === 0 ? 'rgba(255,214,140,.55)' : 'rgba(120,160,220,.35)';
      g.fillRect(bx, wy + wh - bh, 5, bh);
    }
    g.strokeStyle = 'rgba(120,150,190,.5)'; g.lineWidth = Math.max(1, u * 0.025);
    g.strokeRect(wx, wy, ww, wh);
    g.beginPath(); g.moveTo(wx + ww / 2, wy); g.lineTo(wx + ww / 2, wy + wh); g.stroke();
    /* LED 스트립 */
    const ledA = 0.5 + 0.2 * Math.sin(t * 1.4);
    const lg = g.createLinearGradient(0, h * 0.055, w, h * 0.055);
    lg.addColorStop(0, 'rgba(60,220,255,' + (0.20 * ledA).toFixed(3) + ')');
    lg.addColorStop(0.6, 'rgba(120,120,255,' + (0.18 * ledA).toFixed(3) + ')');
    lg.addColorStop(1, 'rgba(255,120,200,' + (0.14 * ledA).toFixed(3) + ')');
    g.fillStyle = lg; g.fillRect(0, h * 0.05, w, Math.max(2, u * 0.03));
    /* 모니터 6대 — 3열 × 2행 */
    const cols = 3, rows = 2;
    const gx = w * 0.035, gy = h * 0.05, gw = w * 0.93, gh = h * 0.46;
    const gapX = w * 0.012, gapY = h * 0.018;
    const mw = (gw - gapX * (cols - 1)) / cols;
    const mh = (gh - gapY * (rows - 1)) / rows;
    const flash = st.flashT > 0 ? st.flash : 0;
    const glow = st.flashT > 0 ? (st.flash === 'up' ? 1 : -1) * Math.min(1, st.flashT) : 0;
    for (let i = 0; i < 6; i++) {
      const cx2 = gx + (i % cols) * (mw + gapX);
      const cy2 = gy + Math.floor(i / cols) * (mh + gapY);
      spScreen(g, cx2, cy2, mw, mh, st.rows[i], t, glow);
      /* 화면 발광 */
      if (i < st.rows.length) {
        g.save(); g.globalCompositeOperation = 'lighter';
        const eg = g.createRadialGradient(cx2 + mw / 2, cy2 + mh / 2, 1, cx2 + mw / 2, cy2 + mh / 2, mw * 0.8);
        const ac = flash > 0 ? (st.flash === 'up' ? '80,255,170' : '255,90,90') : '110,160,255';
        eg.addColorStop(0, 'rgba(' + ac + ',0.055)'); eg.addColorStop(1, 'rgba(' + ac + ',0)');
        g.fillStyle = eg; g.fillRect(cx2 - mw * 0.2, cy2 - mh * 0.2, mw * 1.4, mh * 1.4);
        g.restore();
      }
    }
    /* 책상 */
    const dY = h * 0.575;
    const dg = g.createLinearGradient(0, dY, 0, dY + h * 0.14);
    dg.addColorStop(0, '#232b38'); dg.addColorStop(1, '#11161f');
    g.fillStyle = dg; g.fillRect(0, dY, w, h * 0.12);
    g.strokeStyle = 'rgba(140,170,210,.22)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(0, dY); g.lineTo(w, dY); g.stroke();
    /* 책상 위 — 서류 · 에너지드링크 */
    g.fillStyle = 'rgba(210,220,235,.16)';
    spRound(g, w * 0.41, dY + h * 0.012, w * 0.10, h * 0.030, 2); g.fill();
    spRound(g, w * 0.42, dY + h * 0.026, w * 0.10, h * 0.030, 2); g.fill();
    g.fillStyle = 'rgba(90,220,160,.7)';
    spRound(g, w * 0.545, dY + h * 0.012, w * 0.018, h * 0.045, 2); g.fill();
    g.fillStyle = 'rgba(255,180,80,.65)';
    spRound(g, w * 0.575, dY + h * 0.018, w * 0.016, h * 0.038, 2); g.fill();
    /* 컵라면 + 김 */
    if (st.ramenT > 0) {
      const rx = w * 0.16, ry = dY + h * 0.005;
      g.fillStyle = '#e8e2d2';
      g.beginPath(); g.moveTo(rx - u * 0.13, ry); g.lineTo(rx + u * 0.13, ry); g.lineTo(rx + u * 0.10, ry + u * 0.24); g.lineTo(rx - u * 0.10, ry + u * 0.24); g.closePath(); g.fill();
      g.fillStyle = '#c8452f'; g.fillRect(rx - u * 0.126, ry + u * 0.045, u * 0.252, u * 0.065);
      g.save(); g.globalCompositeOperation = 'lighter';
      for (let s2 = 0; s2 < 3; s2++) {
        g.strokeStyle = 'rgba(255,255,255,' + (0.12 - s2 * 0.03).toFixed(3) + ')';
        g.lineWidth = Math.max(1, u * 0.03);
        g.beginPath();
        for (let k = 0; k <= 10; k++) {
          const yy = ry - k * u * 0.07 - s2 * u * 0.1;
          const xx = rx + Math.sin(t * 1.6 + k * 0.8 + s2) * u * 0.04;
          if (k === 0) g.moveTo(xx, yy); else g.lineTo(xx, yy);
        }
        g.stroke();
      }
      g.restore();
    }
    if (st.coffeeT > 0) {
      const cx3 = w * 0.60, cy3 = dY + h * 0.01;
      g.fillStyle = '#f2ece0'; spRound(g, cx3 - u * 0.09, cy3, u * 0.18, u * 0.16, u * 0.02); g.fill();
      g.fillStyle = '#6b4526'; g.fillRect(cx3 - u * 0.08, cy3 + u * 0.02, u * 0.16, u * 0.03);
    }
    /* 바닥 · 러그 · 소품 */
    const fy2 = h * 0.655;
    const fg2 = g.createLinearGradient(0, fy2, 0, h);
    fg2.addColorStop(0, '#1a2230'); fg2.addColorStop(0.55, '#141a25'); fg2.addColorStop(1, '#0b0f16');
    g.fillStyle = fg2; g.fillRect(0, fy2, w, h - fy2);
    g.strokeStyle = 'rgba(120,150,200,.10)'; g.lineWidth = 1;
    for (let i = 1; i < 5; i++) { g.beginPath(); g.moveTo(0, fy2 + (h - fy2) * i / 5); g.lineTo(w, fy2 + (h - fy2) * i / 5); g.stroke(); }
    const rg3 = g.createRadialGradient(w * 0.5, h * 0.90, 4, w * 0.5, h * 0.90, w * 0.34);
    rg3.addColorStop(0, 'rgba(74,104,152,.62)'); rg3.addColorStop(1, 'rgba(40,58,90,.35)');
    g.fillStyle = rg3;
    g.beginPath(); g.ellipse(w * 0.5, h * 0.90, w * 0.33, h * 0.13, 0, 0, Math.PI * 2); g.fill();
    g.strokeStyle = 'rgba(140,185,250,.30)'; g.lineWidth = Math.max(1, u * 0.02); g.stroke();
    /* 책상 앞 스티커 */
    g.save(); g.translate(w * 0.16, dY + h * 0.07); g.rotate(-0.05);
    g.fillStyle = 'rgba(255,214,120,.12)'; spRound(g, -w * 0.058, -h * 0.022, w * 0.116, h * 0.045, 3); g.fill();
    g.strokeStyle = 'rgba(255,214,120,.38)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = 'rgba(255,232,168,.85)'; g.font = '900 ' + (u * 0.115).toFixed(1) + 'px ' + FONT; g.textAlign = 'center';
    g.fillText('HOLD OR DIE', 0, u * 0.045); g.textAlign = 'left'; g.restore();
    /* 쓰레기통 · 구겨진 종이 · 화분 */
    g.fillStyle = '#1f2836'; spRound(g, w * 0.885, h * 0.80, w * 0.075, h * 0.12, u * 0.025); g.fill();
    g.strokeStyle = 'rgba(130,170,220,.28)'; g.lineWidth = 1; g.stroke();
    [[0.855, 0.90], [0.90, 0.93], [0.85, 0.95]].forEach(([bx, by]) => {
      g.fillStyle = 'rgba(215,225,240,.42)';
      g.beginPath(); g.arc(w * bx, h * by, Math.max(1.6, u * 0.035), 0, Math.PI * 2); g.fill();
    });
    g.fillStyle = '#24402f'; spRound(g, w * 0.055, h * 0.82, w * 0.06, h * 0.075, u * 0.02); g.fill();
    g.fillStyle = '#3a7d55';
    g.beginPath(); g.ellipse(w * 0.085, h * 0.805, w * 0.036, h * 0.032, -0.3, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.ellipse(w * 0.068, h * 0.822, w * 0.028, h * 0.026, 0.5, 0, Math.PI * 2); g.fill();
    /* 의자 + 사람 */
    const sleep = st.sleepOn;
    if (!sleep) {
      /* 사장님 의자 — 등받이 + 머리받침 */
      g.fillStyle = '#161d29';
      spRound(g, w * 0.405, h * 0.705, w * 0.19, h * 0.20, u * 0.07); g.fill();
      g.fillStyle = '#202b3c';
      spRound(g, w * 0.425, h * 0.715, w * 0.15, h * 0.18, u * 0.06); g.fill();
      g.fillStyle = '#18202c';
      spRound(g, w * 0.445, h * 0.672, w * 0.11, h * 0.062, u * 0.035); g.fill();
      g.strokeStyle = 'rgba(120,160,210,.18)'; g.lineWidth = Math.max(1, u * 0.02);
      g.beginPath(); g.moveTo(w * 0.5, h * 0.735); g.lineTo(w * 0.5, h * 0.88); g.stroke();
      const chX = w * 0.5, chY = h * 0.995;
      const pose = st.actT > 0 ? st.act : (st.sit ? 'type' : 'stand');
      spAnt(g, chX, chY, u * 0.98, { t, ph: 1.2, pose, outfit: spMeColor('#2f6fd8'), sex: spSex() });
      g.strokeStyle = '#2b3850'; g.lineWidth = Math.max(1.4, u * 0.05);
      g.beginPath(); g.moveTo(w * 0.36, h * 0.84); g.lineTo(w * 0.36, h * 0.95); g.stroke();
      g.beginPath(); g.moveTo(w * 0.64, h * 0.84); g.lineTo(w * 0.64, h * 0.95); g.stroke();
    } else {
      /* 구석 소파 + 누운 캐릭터 */
      const sx = w * 0.14, sy = h * 0.845, sw = w * 0.5, sh = h * 0.15;
      g.fillStyle = '#1d2637'; spRound(g, sx, sy, sw, sh, u * 0.05); g.fill();
      g.fillStyle = '#26334a'; spRound(g, sx, sy - sh * 0.42, sw, sh * 0.46, u * 0.045); g.fill();
      g.fillStyle = '#1a2233'; spRound(g, sx - w * 0.02, sy + sh * 0.1, w * 0.05, sh * 0.9, u * 0.03); g.fill();
      spAnt(g, sx + sw * 0.46, sy + sh * 0.5, u * 0.86, { t, ph: 2.1, pose: 'lie', outfit: spMeColor('#2f6fd8'), sex: spSex() });
    }
    /* 앞쪽 책상 모서리 — 아래 빈 공간을 채우는 전경 */
    const fdg = g.createLinearGradient(0, h * 0.925, 0, h);
    fdg.addColorStop(0, '#1d2532'); fdg.addColorStop(0.35, '#141b26'); fdg.addColorStop(1, '#0a0e15');
    g.fillStyle = fdg;
    g.beginPath();
    g.moveTo(-2, h * 0.985); g.lineTo(w + 2, h * 0.985);
    g.lineTo(w + 2, h * 0.928); g.quadraticCurveTo(w * 0.5, h * 0.905, -2, h * 0.928);
    g.closePath(); g.fill();
    g.strokeStyle = 'rgba(140,180,235,.22)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(-2, h * 0.928); g.quadraticCurveTo(w * 0.5, h * 0.905, w + 2, h * 0.928); g.stroke();
    /* 전경 소품 — 키보드 · 머그 · 휴대폰 */
    g.fillStyle = '#0f151f';
    spRound(g, w * 0.325, h * 0.952, w * 0.35, h * 0.038, u * 0.02); g.fill();
    g.strokeStyle = 'rgba(120,160,220,.26)'; g.lineWidth = 1; g.stroke();
    for (let i = 0; i < 14; i++) {
      g.fillStyle = 'rgba(150,185,230,.20)';
      g.fillRect(w * 0.335 + i * w * 0.0245, h * 0.958, w * 0.018, h * 0.014);
    }
    g.fillStyle = '#e7dfd0'; spRound(g, w * 0.755, h * 0.928, w * 0.062, h * 0.056, u * 0.03); g.fill();
    g.strokeStyle = '#e7dfd0'; g.lineWidth = Math.max(1.4, u * 0.03);
    g.beginPath(); g.arc(w * 0.825, h * 0.952, w * 0.020, -1.2, 1.2); g.stroke();
    g.fillStyle = '#3a2a18'; g.fillRect(w * 0.762, h * 0.936, w * 0.048, h * 0.010);
    g.fillStyle = '#101722'; spRound(g, w * 0.06, h * 0.94, w * 0.12, h * 0.048, u * 0.02); g.fill();
    g.fillStyle = 'rgba(120,200,255,.35)'; spRound(g, w * 0.070, h * 0.946, w * 0.10, h * 0.036, u * 0.012); g.fill();

    /* 손절/풀매수 자막 */
    if (st.actT > 0 && st.bub && t < st.bubUntil) {
      spBubble(g, w * 0.5, h * 0.545, st.bub, { size: Math.max(9, u * 0.15), maxW: w * 0.34, w });
    }
    spVignette(g, w, h, 0.5);
    /* 상단 칩 — 모드 라벨(왼쪽) + LIVE · HH:MM:SS 갱신 시각(오른쪽 · v4.9.9q) */
    g.font = '800 ' + (u * 0.16).toFixed(1) + 'px ' + FONT;
    const lbl = (st.mode === 'coin' ? '🪙 ' : '📈 ') + T(st.mode === 'coin' ? 'trModeCoin' : 'trModeStock') + ' · ' + T('trNote');
    const lw = g.measureText(lbl).width + u * 0.16;
    spRound(g, w * 0.04, h * 0.015, lw, u * 0.19, u * 0.09);
    g.fillStyle = 'rgba(6,10,18,.72)'; g.fill();
    g.strokeStyle = 'rgba(140,180,230,.32)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = '#cfe0f5'; g.fillText(lbl, w * 0.04 + u * 0.08, h * 0.015 + u * 0.135);
    if (st.liveAt) {
      const dot = 0.45 + 0.55 * Math.abs(Math.sin(t * 2.2));
      const liveTxt = '● LIVE · ' + kstHMS(st.liveAt);
      g.font = '850 ' + Math.max(7, u * 0.14).toFixed(1) + 'px ' + FONT;
      const l2 = g.measureText(liveTxt).width + u * 0.16;
      const rx = w * 0.96 - l2;
      spRound(g, rx, h * 0.015, l2, u * 0.19, u * 0.09);
      g.fillStyle = 'rgba(6,14,10,.78)'; g.fill();
      g.strokeStyle = 'rgba(90,230,150,.42)'; g.lineWidth = 1; g.stroke();
      g.fillStyle = 'rgba(125,255,176,' + dot.toFixed(3) + ')';
      g.fillText(liveTxt, rx + u * 0.08, h * 0.015 + u * 0.135);
    }
  }
  /* ══════════════════════════════════════════════════════════════════
     v4.10.0 · 🏰 3D 초호화 펜트하우스 트레이딩룸
     낮/밤 전환(한강 야경 ↔ 화이트&골드 노을) · 6모니터 실시간 시세 CanvasTexture
     남/녀 치비 3D 아바타 · 바닥 탭 이동(A* 경로) · 구역 액션(책상·침대·소파·미니바·창가)
     ══════════════════════════════════════════════════════════════════ */
  const TR3_ZONE = {
    free:   { x: 0.2, z: 4.62, dir: Math.PI },
    desk:   { x: 0.2, z: 3.7, dir: Math.PI },
    bed:    { x: -3.38, z: -0.82, dir: 0 },
    sofa:   { x: 3.15, z: 2.05, dir: Math.PI },
    bar:    { x: 0.55, z: -2.5, dir: Math.PI },
    window: { x: -2.9, z: -5.15, dir: Math.PI },
  };
  const TR3_WALK = {
    free:   { x: 0.2, z: 4.62 },
    desk:   { x: 0.2, z: 4.2 },
    bed:    { x: -2.45, z: -0.82 },
    sofa:   { x: 3.15, z: 3.6 },
    bar:    { x: 0.55, z: -1.95 },
    window: { x: -2.9, z: -5.15 },
  };
  const TR3_CAM = {
    overview: { tx: 0.15, ty: 1.15, tz: 0.35, az: 0.66, el: 0.60, dist: 24.6, fov: 30 },
    desk:     { tx: 0.26, ty: 1.98, tz: 2.9, az: 0.16, el: 0.50, dist: 5.1, fov: 42 },
    bed:      { tx: -4.1, ty: 0.85, tz: -0.9, az: 0.56, el: 0.59, dist: 4.75, fov: 44 },
    sofa:     { tx: 3.35, ty: 1.42, tz: -0.7, az: 0.74, el: 0.50, dist: 12.4, fov: 32 },
    bar:      { tx: 0.55, ty: 1.28, tz: -3.3, az: 0.40, el: 0.46, dist: 9.4, fov: 34 },
    window:   { tx: -2.5, ty: 1.90, tz: -3.85, az: 0.55, el: 0.42, dist: 11.2, fov: 34 },
  };
  const TR3_BLOCKERS = [
    { x0: -5.9, x1: -3.0, z0: -2.2, z1: 0.55 },     /* 킹사이즈 침대 */
    { x0: -2.25, x1: 3.15, z0: 1.95, z1: 3.28 },    /* L자 트레이딩 데스크 */
    { x0: 1.85, x1: 5.15, z0: 1.55, z1: 3.1 },      /* L자 소파 */
    { x0: 2.6, x1: 4.6, z0: 0.45, z1: 1.45 },       /* 거실 테이블 */
    { x0: -0.85, x1: 1.95, z0: -4.5, z1: -3.1 },    /* 미니바 아일랜드 */
    { x0: 1.75, x1: 5.7, z0: -6.0, z1: -5.3 },      /* TV 콘솔 */
    { x0: 1.95, x1: 2.75, z0: -4.35, z1: -3.55 },   /* 미니 냉장고 */
  ];
  function tr3Blocked(x, z, pad) {
    const p = pad === undefined ? 0.2 : pad;
    if (x < -5.45 || x > 5.45 || z < -5.45 || z > 5.45) return true;
    for (let i = 0; i < TR3_BLOCKERS.length; i++) {
      const b = TR3_BLOCKERS[i];
      if (x > b.x0 - p && x < b.x1 + p && z > b.z0 - p && z < b.z1 + p) return true;
    }
    return false;
  }
  /* A* (격자 BFS) — 가구를 피해 걸어가는 경로. 격자 0.5칸 */
  function tr3FindPath(x0, z0, x1, z1) {
    const N = 22, OX = -5.5, OZ = -5.5, ST = 0.5;
    const ci = (x) => Math.max(0, Math.min(N - 1, Math.floor((x - OX) / ST)));
    const cc = (i) => OX + (i + 0.5) * ST;
    const blockedGrid = (i, j) => tr3Blocked(cc(i), cc(j), 0.16);
    const si = ci(x0), sj = ci(z0), gi = ci(x1), gj = ci(z1);
    let start = [si, sj], goal = [gi, gj];
    if (blockedGrid(si, sj)) {   /* 시작 칸이 막혀 있으면 주변 빈 칸으로 */
      let found = null;
      for (let r = 1; r <= 3 && !found; r++) for (let di = -r; di <= r && !found; di++) for (let dj = -r; dj <= r && !found; dj++) {
        const a = si + di, b = sj + dj;
        if (a < 0 || a >= N || b < 0 || b >= N) continue;
        if (!blockedGrid(a, b)) found = [a, b];
      }
      if (found) start = found;
    }
    if (blockedGrid(goal[0], goal[1])) {
      let found = null;
      for (let r = 1; r <= 2 && !found; r++) for (let di = -r; di <= r && !found; di++) for (let dj = -r; dj <= r && !found; dj++) {
        const a = gi + di, b = gj + dj;
        if (a < 0 || a >= N || b < 0 || b >= N) continue;
        if (!blockedGrid(a, b) && !(di && dj && blockedGrid(a, gj) && blockedGrid(gi, b))) found = [a, b];
      }
      if (found) goal = found;
    }
    const key = (i, j) => i * N + j;
    const prev = new Map(); const q = [start]; prev.set(key(start[0], start[1]), -1);
    let hit = false;
    for (let qi = 0; qi < q.length && !hit; qi++) {
      const [i, j] = q[qi];
      if (i === goal[0] && j === goal[1]) { hit = true; break; }
      const nb = [[1, 0], [-1, 0], [0, 1], [0, -1]];
      for (let k = 0; k < 4; k++) {
        const a = i + nb[k][0], b = j + nb[k][1];
        if (a < 0 || a >= N || b < 0 || b >= N) continue;
        if (blockedGrid(a, b)) continue;
        if (nb[k][0] && nb[k][1]) continue;
        const kk = key(a, b);
        if (prev.has(kk)) continue;
        prev.set(kk, key(i, j)); q.push([a, b]);
      }
    }
    const pts = [];
    if (prev.has(key(goal[0], goal[1]))) {
      let cur = key(goal[0], goal[1]);
      while (cur !== -1) { const i = Math.floor(cur / N), j = cur % N; pts.unshift({ x: cc(i), z: cc(j) }); cur = prev.get(cur); }
      pts.shift();
    }
    pts.push({ x: x1, z: z1 });
    /* 중간 점 간소화 — 같은 방향으로 이어지는 점은 합친다 */
    const out = []; let lastDx = 99, lastDz = 99;
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i]; const n = pts[i + 1];
      if (!n) { out.push(p); break; }
      const dx = Math.round((n.x - p.x) * 2), dz = Math.round((n.z - p.z) * 2);
      if (i === 0 || dx !== lastDx || dz !== lastDz) out.push(p);
      lastDx = dx; lastDz = dz;
    }
    return out.length ? out : [{ x: x1, z: z1 }];
  }

  /* ── v4.10.0 · 트레이딩룸 3D 텍스처 — 헤링본 우드 · 슬랫 월 · 패널 · 러그 ── */
  function tr3WoodTex(THREE, day) {
    const pal = day ? ['#d9ac72', '#d2a367', '#dfb57d', '#cb9b5d', '#d6a76c'] : ['#4b3626', '#41301f', '#553e2b', '#38281b', '#4f3927'];
    const t = sp3Tex(THREE, 512, 512, (x, w, h) => {
      x.fillStyle = pal[0]; x.fillRect(0, 0, w, h);
      x.save(); x.translate(w / 2, h / 2); x.rotate(Math.PI / 4);
      const bw = 96, bh = 48;
      for (let gy = -12; gy <= 12; gy++) {
        for (let gx = -10; gx <= 10; gx++) {
          const ox = (gy & 1) ? bw / 2 : 0;
          const px = gx * bw + ox, py = gy * bh;
          const ci = Math.abs(gx * 7 + gy * 13 + (gy & 1) * 3) % pal.length;
          x.fillStyle = pal[ci];
          x.fillRect(px + 1, py + 1, bw - 2, bh - 2);
          x.strokeStyle = 'rgba(0,0,0,.18)'; x.lineWidth = 1.5;
          x.strokeRect(px + 1, py + 1, bw - 2, bh - 2);
          x.strokeStyle = day ? 'rgba(255,255,255,.10)' : 'rgba(255,210,150,.06)';
          x.beginPath(); x.moveTo(px + 8, py + bh * 0.35); x.lineTo(px + bw - 8, py + bh * 0.35); x.stroke();
        }
      }
      x.restore();
    });
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(2.4, 2.4);
    return t;
  }
  function tr3SlatTex(THREE, day) {
    const t = sp3Tex(THREE, 256, 256, (x, w, h) => {
      for (let i = 0; i < 16; i++) {
        x.fillStyle = day ? (i % 2 ? '#c3935f' : '#d3a674') : (i % 2 ? '#2b1f17' : '#221811');
        x.fillRect(i * 16, 0, 16, h);
        x.fillStyle = 'rgba(0,0,0,.32)'; x.fillRect(i * 16, 0, 2, h);
        x.fillStyle = day ? 'rgba(255,240,210,.22)' : 'rgba(255,200,140,.08)'; x.fillRect(i * 16 + 3, 0, 1.5, h);
      }
    });
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    return t;
  }
  function tr3PanelTex(THREE, day) {
    const t = sp3Tex(THREE, 256, 256, (x, w, h) => {
      x.fillStyle = day ? '#efe4d2' : '#2a2a3c'; x.fillRect(0, 0, w, h);
      for (let i = 0; i < 8; i++) {
        x.fillStyle = day ? 'rgba(150,120,86,.16)' : 'rgba(120,120,180,.14)'; x.fillRect(i * 32, 0, 2, h);
        x.fillStyle = day ? 'rgba(255,255,255,.20)' : 'rgba(180,180,255,.06)'; x.fillRect(i * 32 + 2, 0, 1.2, h);
      }
    });
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    return t;
  }
  function tr3RugTex(THREE, day) {
    return sp3Tex(THREE, 256, 256, (x, w, h) => {
      x.fillStyle = day ? '#e7dcc8' : '#3a3550'; x.fillRect(0, 0, w, h);
      x.strokeStyle = day ? 'rgba(160,130,90,.38)' : 'rgba(160,150,220,.26)'; x.lineWidth = 6; x.strokeRect(10, 10, w - 20, h - 20);
      x.strokeStyle = day ? 'rgba(160,130,90,.2)' : 'rgba(160,150,220,.13)'; x.lineWidth = 2;
      for (let i = 0; i < 8; i++) { x.beginPath(); x.moveTo(26, 34 + i * 27); x.lineTo(w - 26, 34 + i * 27); x.stroke(); }
    });
  }
  /* 한강 · 남산타워 · 스카이라인 배경 — 밤(네온 야경) / 낮(골든아워 노을) */
  function tr3SkyTex(THREE, day, variant) {
    return sp3Tex(THREE, 1024, 512, (x, w, h) => {
      const hor = h * 0.56;
      let seed = variant === 'left' ? 91237 : 42193;
      const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
      const sky = x.createLinearGradient(0, 0, 0, hor);
      if (!day) { sky.addColorStop(0, '#04050f'); sky.addColorStop(0.45, '#10123a'); sky.addColorStop(0.8, '#2e2560'); sky.addColorStop(1, '#7a3d7c'); }
      else { sky.addColorStop(0, '#ffcf94'); sky.addColorStop(0.32, '#ffb070'); sky.addColorStop(0.7, '#ff8a5e'); sky.addColorStop(1, '#ffc98e'); }
      x.fillStyle = sky; x.fillRect(0, 0, w, hor + 4);
      if (!day) {
        for (let i = 0; i < 110; i++) { x.fillStyle = 'rgba(220,232,255,' + (0.22 + rnd() * 0.55).toFixed(2) + ')'; x.fillRect(rnd() * w, rnd() * hor * 0.7, 1.5, 1.5); }
        const mx = variant === 'left' ? w * 0.8 : w * 0.2, my = hor * 0.2;
        const mg = x.createRadialGradient(mx, my, 2, mx, my, 64); mg.addColorStop(0, 'rgba(255,246,214,.55)'); mg.addColorStop(1, 'rgba(255,240,190,0)');
        x.fillStyle = mg; x.beginPath(); x.arc(mx, my, 64, 0, 7); x.fill();
        x.fillStyle = '#fff6d8'; x.beginPath(); x.arc(mx, my, 13, 0, 7); x.fill();
      } else {
        const sx2 = variant === 'left' ? w * 0.62 : w * 0.74, sy2 = hor * 0.8;
        const sg = x.createRadialGradient(sx2, sy2, 4, sx2, sy2, 190); sg.addColorStop(0, 'rgba(255,250,225,.95)'); sg.addColorStop(0.25, 'rgba(255,214,150,.55)'); sg.addColorStop(1, 'rgba(255,180,110,0)');
        x.fillStyle = sg; x.beginPath(); x.arc(sx2, sy2, 190, 0, 7); x.fill();
        x.fillStyle = '#fff7e0'; x.beginPath(); x.arc(sx2, sy2, 21, 0, 7); x.fill();
        /* 노을 구름 */
        x.fillStyle = 'rgba(255,236,210,.35)';
        for (let i = 0; i < 5; i++) { x.beginPath(); x.ellipse(w * (0.12 + i * 0.2), hor * (0.3 + (i % 2) * 0.16), 70, 9, 0, 0, 7); x.fill(); }
      }
      /* 남산 + N서울타워 */
      const tx = variant === 'left' ? w * 0.28 : w * 0.63;
      x.fillStyle = day ? 'rgba(72,44,46,.92)' : 'rgba(13,15,42,.96)';
      x.beginPath(); x.moveTo(tx - 220, hor + 2); x.quadraticCurveTo(tx - 70, hor - 30, tx, hor - 34); x.quadraticCurveTo(tx + 80, hor - 30, tx + 230, hor + 2); x.closePath(); x.fill();
      x.fillStyle = day ? 'rgba(246,234,220,.94)' : '#d3daf6';
      x.beginPath(); x.moveTo(tx - 3.2, hor - 32); x.lineTo(tx - 1.6, hor - 52); x.lineTo(tx + 1.6, hor - 52); x.lineTo(tx + 3.2, hor - 32); x.closePath(); x.fill();
      x.fillStyle = day ? '#fbf1e2' : '#eef1ff'; x.fillRect(tx - 6, hor - 57, 12, 6);
      x.fillStyle = day ? '#e6d3ba' : '#c2cbf0'; x.fillRect(tx - 3, hor - 63, 6, 6);
      x.fillStyle = day ? '#dcc6aa' : '#aeb8e6'; x.fillRect(tx - 1, hor - 76, 2, 13);
      x.fillStyle = day ? 'rgba(255,255,255,.9)' : 'rgba(255,92,92,.96)'; x.beginPath(); x.arc(tx, hor - 77, 2.4, 0, 7); x.fill();
      if (!day) { x.fillStyle = 'rgba(255,120,120,.55)'; x.beginPath(); x.arc(tx, hor - 60, 5, 0, 7); x.fill(); }
      /* 도시 스카이라인 2겹 */
      const layers = day ? [
        { n: 44, hmin: 12, hmax: 40, col: 'rgba(150,96,86,.72)', win: 'rgba(255,242,224,.4)' },
        { n: 34, hmin: 16, hmax: 58, col: 'rgba(84,52,58,.93)', win: 'rgba(255,236,206,.62)' },
      ] : [
        { n: 44, hmin: 12, hmax: 42, col: 'rgba(22,24,62,.92)', win: 'rgba(140,170,255,.45)' },
        { n: 34, hmin: 16, hmax: 60, col: 'rgba(10,12,34,.98)', win: 'rgba(255,214,140,.92)' },
      ];
      layers.forEach((ly) => {
        let px = -20;
        while (px < w + 20) {
          const bw = 18 + rnd() * 34, bh = ly.hmin + rnd() * (ly.hmax - ly.hmin);
          const near = Math.abs(px + bw / 2 - tx) < 130 ? 0.5 : 1;
          const bh2 = bh * near;
          x.fillStyle = ly.col; x.fillRect(px, hor - bh2, bw, bh2 + 2);
          if (rnd() > 0.72) x.fillRect(px + bw * 0.3, hor - bh2 - 5 - rnd() * 7, bw * 0.32, 10);
          const cols = Math.max(2, Math.floor(bw / 7)), rows = Math.max(2, Math.floor(bh2 / 8));
          for (let r = 0; r < rows; r++) {
            for (let c = 0; c < cols; c++) {
              if (rnd() > (day ? 0.44 : 0.4)) continue;
              x.fillStyle = day ? ly.win : (rnd() > 0.3 ? ly.win : 'rgba(150,200,255,.62)');
              x.fillRect(px + 3 + c * 6, hor - bh2 + 3 + r * 8, 3.4, 4);
            }
          }
          px += bw + 3 + rnd() * 8;
        }
      });
      /* 한강 */
      const wy = hor + 5;
      const wg = x.createLinearGradient(0, wy, 0, h);
      if (!day) { wg.addColorStop(0, '#1a2550'); wg.addColorStop(0.4, '#0e1738'); wg.addColorStop(1, '#050816'); }
      else { wg.addColorStop(0, '#ffd7a2'); wg.addColorStop(0.45, '#f2a877'); wg.addColorStop(1, '#b97862'); }
      x.fillStyle = wg; x.fillRect(0, wy, w, h - wy);
      x.fillStyle = day ? 'rgba(255,230,180,.35)' : 'rgba(255,196,120,.22)'; x.fillRect(0, wy, w, 6);
      /* 다리 */
      const by = wy + 24;
      x.strokeStyle = day ? 'rgba(120,80,70,.9)' : 'rgba(130,150,230,.85)'; x.lineWidth = 4.5;
      x.beginPath(); x.moveTo(w * 0.02, by + 12); x.quadraticCurveTo(w * 0.2, by - 24, w * 0.38, by + 12); x.stroke();
      x.beginPath(); x.moveTo(w * 0.38, by + 12); x.quadraticCurveTo(w * 0.56, by - 24, w * 0.74, by + 12); x.stroke();
      x.beginPath(); x.moveTo(w * 0.74, by + 12); x.quadraticCurveTo(w * 0.86, by - 18, w * 0.98, by + 12); x.stroke();
      x.fillStyle = day ? 'rgba(110,74,64,.95)' : 'rgba(20,26,60,.98)'; x.fillRect(0, by + 11, w, 6);
      for (let i = 0; i < 22; i++) {
        const lx = w * (0.02 + i * 0.045);
        x.fillStyle = day ? 'rgba(255,244,214,.9)' : 'rgba(255,224,150,' + (0.65 + 0.35 * rnd()).toFixed(2) + ')';
        x.beginPath(); x.arc(lx, by + 8, 2.4, 0, 7); x.fill();
      }
      /* 물 반짝임 */
      for (let i = 0; i < 76; i++) {
        const rx = rnd() * w, ry = wy + 9 + rnd() * (h - wy - 12);
        const len = 8 + rnd() * 46, dep = (ry - wy) / (h - wy);
        if (!day) {
          const cc = i % 4 === 0 ? '255,210,140' : (i % 5 === 0 ? '255,120,180' : (i % 3 === 0 ? '120,220,255' : '200,220,255'));
          x.fillStyle = 'rgba(' + cc + ',' + (0.10 + (1 - dep) * 0.24 + rnd() * 0.1).toFixed(2) + ')';
        } else {
          x.fillStyle = i % 3 === 0 ? 'rgba(255,248,220,' + (0.18 + rnd() * 0.3).toFixed(2) + ')' : 'rgba(255,236,200,' + (0.10 + rnd() * 0.2).toFixed(2) + ')';
        }
        x.fillRect(rx, ry, len * (0.4 + dep), 2.2);
      }
      const cx2 = day ? (variant === 'left' ? w * 0.62 : w * 0.74) : (variant === 'left' ? w * 0.8 : w * 0.2);
      for (let i = 0; i < 26; i++) {
        const ry = wy + 8 + i * ((h - wy) / 26), ww = 14 + i * 3.2;
        x.fillStyle = day ? 'rgba(255,246,214,.16)' : 'rgba(220,232,255,.14)';
        x.fillRect(cx2 - ww / 2 + Math.sin(i * 1.7) * 10, ry, ww, 3);
      }
    });
  }

  /* ── v4.10.0 · 6모니터 · 대형 TV 실시간 시세 화면 (CanvasTexture) ── */
  function tr3FitFont(g, text, maxW, size, weight) {
    let s = size;
    g.font = weight + ' ' + s + 'px ' + FONT;
    while (s > 11 && g.measureText(text).width > maxW) { s -= 2; g.font = weight + ' ' + s + 'px ' + FONT; }
    return s;
  }
  function tr3DrawMonitor(m, row, i, mode) {
    const g = m.g, w = m.cv.width, h = m.cv.height, k = w / 512;
    const sig = [row ? row.key : '', row ? row.p : '', row ? row.pc : '', row && row.series ? row.series.length + ':' + (row.series[row.series.length - 1] || '') : '', LANG, mode].join('|');
    if (sig === m.sig) return false;
    m.sig = sig;
    g.clearRect(0, 0, w, h);
    const bg = g.createLinearGradient(0, 0, 0, h);
    bg.addColorStop(0, '#081226'); bg.addColorStop(0.55, '#060d1a'); bg.addColorStop(1, '#040811');
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    /* 은은한 격자 */
    g.strokeStyle = 'rgba(90,140,210,.08)'; g.lineWidth = 1 * k;
    for (let gy = 1; gy < 8; gy++) { g.beginPath(); g.moveTo(0, h * gy / 8); g.lineTo(w, h * gy / 8); g.stroke(); }
    for (let gx = 1; gx < 10; gx++) { g.beginPath(); g.moveTo(w * gx / 10, 0); g.lineTo(w * gx / 10, h); g.stroke(); }
    if (!row) {
      g.fillStyle = 'rgba(150,175,205,.7)'; g.font = '800 ' + Math.round(46 * k) + 'px ' + FONT;
      g.fillText('···', w * 0.44, h * 0.58);
      m.tex.needsUpdate = true; return true;
    }
    const has = isNum(row.p);
    const up = isNum(row.pc) ? row.pc > 0 : null;
    const col = row.kind === 'pct' ? (row.p >= 0 ? '#ff6b78' : '#5b9dff') : (up === null ? '#8fa0bf' : up ? '#ff5d6c' : '#5b9dff');
    /* 상단 바 */
    g.fillStyle = 'rgba(80,130,210,.16)'; g.fillRect(0, 0, w, h * 0.155);
    g.fillStyle = col; g.fillRect(0, 0, 5 * k, h * 0.155);
    g.fillStyle = '#9fd0ff'; g.font = '900 ' + Math.round(19 * k) + 'px ' + FONT;
    g.fillText('M' + (i + 1), 14 * k, h * 0.108);
    const nm = String(row.name || '');
    tr3FitFont(g, nm, w * 0.56, Math.round(37 * k), '900');
    g.fillStyle = '#e8f1ff'; g.fillText(nm, 52 * k, h * 0.115);
    g.font = '800 ' + Math.round(20 * k) + 'px ' + FONT; g.fillStyle = '#6f95c4'; g.textAlign = 'right';
    g.fillText(String(row.sub || (mode === 'coin' ? 'UPBIT' : 'LIVE')), w - 14 * k, h * 0.108); g.textAlign = 'left';
    /* 가격 */
    const ptxt = spPriceText(row);
    tr3FitFont(g, ptxt, w * 0.9, Math.round(74 * k), '900');
    g.fillStyle = has ? '#f4f8ff' : '#5f708a';
    g.fillText(ptxt, 16 * k, h * 0.46);
    /* 등락률 */
    if (isNum(row.pc)) {
      g.font = '900 ' + Math.round(34 * k) + 'px ' + FONT; g.fillStyle = col;
      g.fillText((row.pc > 0 ? '▲ ' : row.pc < 0 ? '▼ ' : '· ') + (row.pc > 0 ? '+' : '') + fmt(row.pc, 2) + '%', 18 * k, h * 0.60);
    }
    /* 스파크라인 */
    const sx = 16 * k, sy = h * 0.645, sw = w - 32 * k, sh = h * 0.32;
    const ser = (row.series || []).filter((v) => isNum(v));
    if (ser.length >= 2) {
      let mn = Infinity, mx = -Infinity;
      for (let j = 0; j < ser.length; j++) { const v = ser[j]; if (v < mn) mn = v; if (v > mx) mx = v; }
      const rng = (mx - mn) || 1;
      const px = (j) => sx + (j / (ser.length - 1)) * sw;
      const py = (v) => sy + sh - ((v - mn) / rng) * sh;
      const gr = g.createLinearGradient(0, sy, 0, sy + sh);
      gr.addColorStop(0, col + '66'); gr.addColorStop(1, col + '00');
      g.beginPath(); g.moveTo(sx, sy + sh);
      for (let j = 0; j < ser.length; j++) g.lineTo(px(j), py(ser[j]));
      g.lineTo(sx + sw, sy + sh); g.closePath(); g.fillStyle = gr; g.fill();
      g.beginPath();
      for (let j = 0; j < ser.length; j++) { if (j) g.lineTo(px(j), py(ser[j])); else g.moveTo(px(j), py(ser[j])); }
      g.strokeStyle = col; g.lineWidth = Math.max(2, 3.4 * k); g.lineJoin = 'round'; g.stroke();
      const lx = px(ser.length - 1), ly = py(ser[ser.length - 1]);
      g.fillStyle = col; g.beginPath(); g.arc(lx, ly, 5 * k, 0, 7); g.fill();
      g.fillStyle = '#ffffff'; g.beginPath(); g.arc(lx, ly, 2.2 * k, 0, 7); g.fill();
    } else {
      g.strokeStyle = 'rgba(120,150,190,.3)'; g.lineWidth = 1.5 * k; g.setLineDash([5 * k, 5 * k]);
      g.beginPath(); g.moveTo(sx, sy + sh * 0.6); g.lineTo(sx + sw, sy + sh * 0.6); g.stroke(); g.setLineDash([]);
    }
    /* LIVE 점 */
    g.fillStyle = '#5bff9d'; g.beginPath(); g.arc(w - 26 * k, h * 0.60, 5.5 * k, 0, 7); g.fill();
    g.font = '900 ' + Math.round(16 * k) + 'px ' + FONT; g.fillStyle = '#7dffb0'; g.textAlign = 'right';
    g.fillText('LIVE', w - 38 * k, h * 0.612); g.textAlign = 'left';
    m.tex.needsUpdate = true;
    return true;
  }
  function tr3DrawTV(m, rows, mode, tvOn, liveAt, lang) {
    const g = m.g, w = m.cv.width, h = m.cv.height, k = w / 768;
    const sig = [tvOn ? 'on' : 'off', mode, lang, tvOn ? rows.map((r) => r.key + ':' + r.p + ':' + r.pc + ':' + (r.series ? r.series.length : 0)).join(',') + ':' + Math.floor((liveAt || 0) / 1000) : ''].join('|');
    if (sig === m.sig) return false;
    m.sig = sig;
    g.clearRect(0, 0, w, h);
    if (!tvOn) {
      const og = g.createLinearGradient(0, 0, w, h);
      og.addColorStop(0, '#06070c'); og.addColorStop(1, '#0d0e16');
      g.fillStyle = og; g.fillRect(0, 0, w, h);
      g.fillStyle = 'rgba(140,150,190,.16)'; g.font = '900 ' + Math.round(40 * k) + 'px ' + FONT; g.textAlign = 'center';
      g.fillText('TV OFF', w / 2, h / 2 + 10 * k); g.textAlign = 'left';
      m.tex.needsUpdate = true; return true;
    }
    const bg = g.createLinearGradient(0, 0, 0, h);
    bg.addColorStop(0, '#0a1430'); bg.addColorStop(1, '#050912');
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    /* 헤더 */
    g.fillStyle = 'rgba(90,140,230,.2)'; g.fillRect(0, 0, w, h * 0.115);
    g.fillStyle = '#ffd27a'; g.font = '900 ' + Math.round(28 * k) + 'px ' + FONT;
    g.fillText((mode === 'coin' ? '🪙 ' : '📈 ') + T(mode === 'coin' ? 'trModeCoin' : 'trModeStock') + ' · ' + T('spTradingTtl').replace('🖥️ ', ''), 20 * k, h * 0.08);
    g.fillStyle = '#7dffb0'; g.font = '900 ' + Math.round(24 * k) + 'px ' + FONT; g.textAlign = 'right';
    g.fillText('● LIVE ' + (liveAt ? kstHMS(liveAt) : '--:--:--'), w - 20 * k, h * 0.08); g.textAlign = 'left';
    /* 왼쪽 — 1번 종목 큰 차트 */
    const r0 = rows[0];
    const cx0 = 20 * k, cy0 = h * 0.15, cw = w * 0.58, ch = h * 0.70;
    g.fillStyle = 'rgba(8,16,32,.85)'; g.fillRect(cx0, cy0, cw, ch);
    g.strokeStyle = 'rgba(90,140,210,.35)'; g.lineWidth = 1.5 * k; g.strokeRect(cx0, cy0, cw, ch);
    if (r0) {
      const up = isNum(r0.pc) ? r0.pc > 0 : true;
      const col = up ? '#ff5d6c' : '#5b9dff';
      g.fillStyle = '#cfe0ff'; g.font = '900 ' + Math.round(30 * k) + 'px ' + FONT; g.fillText(String(r0.name || ''), cx0 + 14 * k, cy0 + 36 * k);
      tr3FitFont(g, spPriceText(r0), cw * 0.52, Math.round(44 * k), '900'); g.fillStyle = '#ffffff'; g.fillText(spPriceText(r0), cx0 + 14 * k, cy0 + 86 * k);
      if (isNum(r0.pc)) { g.font = '900 ' + Math.round(26 * k) + 'px ' + FONT; g.fillStyle = col; g.fillText((r0.pc > 0 ? '+' : '') + fmt(r0.pc, 2) + '%', cx0 + 14 * k, cy0 + 122 * k); }
      const ser = (r0.series || []).filter((v) => isNum(v));
      if (ser.length >= 2) {
        let mn = Infinity, mx = -Infinity;
        for (let j = 0; j < ser.length; j++) { const v = ser[j]; if (v < mn) mn = v; if (v > mx) mx = v; }
        const rng = (mx - mn) || 1; const gx = cx0 + 12 * k, gy = cy0 + 132 * k, gw = cw - 24 * k, gh = ch - 144 * k;
        g.strokeStyle = 'rgba(100,150,220,.14)'; g.lineWidth = 1 * k;
        for (let i = 1; i < 5; i++) { g.beginPath(); g.moveTo(gx, gy + gh * i / 5); g.lineTo(gx + gw, gy + gh * i / 5); g.stroke(); }
        const gr = g.createLinearGradient(0, gy, 0, gy + gh); gr.addColorStop(0, col + '55'); gr.addColorStop(1, col + '00');
        g.beginPath(); g.moveTo(gx, gy + gh);
        for (let j = 0; j < ser.length; j++) g.lineTo(gx + (j / (ser.length - 1)) * gw, gy + gh - ((ser[j] - mn) / rng) * gh);
        g.lineTo(gx + gw, gy + gh); g.closePath(); g.fillStyle = gr; g.fill();
        g.beginPath();
        for (let j = 0; j < ser.length; j++) { const xx = gx + (j / (ser.length - 1)) * gw, yy = gy + gh - ((ser[j] - mn) / rng) * gh; if (j) g.lineTo(xx, yy); else g.moveTo(xx, yy); }
        g.strokeStyle = col; g.lineWidth = 3.4 * k; g.lineJoin = 'round'; g.stroke();
      }
    }
    /* 오른쪽 — 6종목 리스트 */
    const lx0 = cx0 + cw + 14 * k, lw = w - lx0 - 20 * k;
    for (let i = 0; i < 6; i++) {
      const r = rows[i]; const ry = cy0 + i * (ch / 6);
      g.fillStyle = i % 2 ? 'rgba(20,34,64,.55)' : 'rgba(14,26,50,.55)'; g.fillRect(lx0, ry + 2 * k, lw, ch / 6 - 4 * k);
      if (!r) continue;
      const up = isNum(r.pc) ? r.pc > 0 : null;
      const col = up === null ? '#9fb3d6' : up ? '#ff5d6c' : '#5b9dff';
      g.fillStyle = '#cfe0ff'; g.font = '800 ' + Math.round(21 * k) + 'px ' + FONT; g.fillText(String(r.name || ''), lx0 + 10 * k, ry + ch / 6 * 0.42);
      g.fillStyle = col; g.font = '900 ' + Math.round(21 * k) + 'px ' + FONT; g.textAlign = 'right';
      g.fillText((isNum(r.pc) ? (r.pc > 0 ? '+' : '') + fmt(r.pc, 2) + '%' : ''), lx0 + lw - 10 * k, ry + ch / 6 * 0.42);
      g.fillStyle = '#f2f7ff'; g.font = '900 ' + Math.round(23 * k) + 'px ' + FONT;
      g.fillText(spPriceText(r), lx0 + lw - 10 * k, ry + ch / 6 * 0.86); g.textAlign = 'left';
    }
    /* 하단 티커 */
    g.fillStyle = 'rgba(90,140,230,.14)'; g.fillRect(0, h * 0.88, w, h * 0.12);
    const tk = rows.map((r) => r.name + ' ' + spPriceText(r) + (isNum(r.pc) ? ' ' + (r.pc > 0 ? '+' : '') + fmt(r.pc, 2) + '%' : '')).join('   ·   ');
    g.fillStyle = '#9fc4f4'; g.font = '800 ' + Math.round(20 * k) + 'px ' + FONT;
    g.fillText(tk.slice(0, 120), 20 * k, h * 0.955);
    m.tex.needsUpdate = true;
    return true;
  }

  /* ── v4.10.0 · 고퀄리티 치비 3D 아바타 (남/여) ─────────────────────────
     승인 컨셉: 2.5등신 · 큰 반짝이는 눈(깜빡임) · 웨이브 다크브라운 헤어 ·
     목에 건 헤드셋 · 흰 스니커즈 · 남=차콜 후드+골드 지퍼+블랙 조거 / 여=크림 니트 카디건+다크 플리츠 스커트 */
  /* ══════════════════════════════════════════════════════════════════
     v4.10.1 · 공통 3D 컨트롤 — 코디(의상·머리색·액세서리) · 자유카메라(오빗/틸트/줌) · 가상 조이스틱 · 근접 POI 배지
     ══════════════════════════════════════════════════════════════════ */
  const AV_OUTFITS = [
    { k: 'avOf0', male: [0x464650, 0x2c2c34], female: [0xf1e4c9, 0xdccbab], skirt: [0x3b4059, 0x2c3044], accent: 0xe9c169 },
    { k: 'avOf1', male: [0x1f2a44, 0x121a2e], female: [0xe8e6f0, 0xcac6d8], skirt: [0x242a3c, 0x171c2a], accent: 0xc8343a },
    { k: 'avOf2', male: [0xc2262e, 0x8e1a22], female: [0xd83a44, 0xa62a34], skirt: [0x4a1a22, 0x33121a], accent: 0xffd76a },
    { k: 'avOf3', male: [0x2a6fd6, 0x1c4fa0], female: [0x4a8fe8, 0x2f6fc0], skirt: [0x25406e, 0x1a2f58], accent: 0xbfe2ff },
    { k: 'avOf4', male: [0xd9b78a, 0xb89868], female: [0xf2d8c4, 0xdcc0a8], skirt: [0xc9a084, 0xb88f72], accent: 0xfff2d8 },
    { k: 'avOf5', male: [0xf5f0e6, 0xdccfb0], female: [0xfff6dc, 0xe8d9b0], skirt: [0x3a2c20, 0x2a2018], accent: 0xffd76a },
  ];
  const AV_HAIRS = [
    { k: 'avHair0', c: 0x47301f, hi: 0x5e3f2b },
    { k: 'avHair1', c: 0x1c1a1a, hi: 0x34312f },
    { k: 'avHair2', c: 0x7a6a58, hi: 0x9a8874 },
    { k: 'avHair3', c: 0xd9b45a, hi: 0xf0d488 },
    { k: 'avHair4', c: 0x6e2230, hi: 0x8e3446 },
    { k: 'avHair5', c: 0xb8bcc4, hi: 0xdde0e6 },
  ];
  const AV_ACCS = ['avAcc0', 'avAcc1', 'avAcc2', 'avAcc3', 'avAcc4'];
  let AV_STYLE = null;
  function avInt(v, d, max) { v = Number(v); return isFinite(v) ? Math.max(0, Math.min(max, Math.round(v))) : d; }
  function avLoadStyle() {
    if (AV_STYLE) return AV_STYLE;
    let s = null; try { s = store('avatarStyle'); } catch (_) {}
    s = (s && typeof s === 'object') ? s : {};
    AV_STYLE = { outfit: avInt(s.outfit, 0, AV_OUTFITS.length - 1), hair: avInt(s.hair, 0, AV_HAIRS.length - 1), acc: avInt(s.acc, 0, AV_ACCS.length - 1) };
    return AV_STYLE;
  }
  function avSaveStyle() { try { store('avatarStyle', AV_STYLE); } catch (_) {} }
  function avSetStyle(patch) {
    const s = avLoadStyle();
    if (patch && patch.outfit !== undefined) s.outfit = avInt(patch.outfit, s.outfit, AV_OUTFITS.length - 1);
    if (patch && patch.hair !== undefined) s.hair = avInt(patch.hair, s.hair, AV_HAIRS.length - 1);
    if (patch && patch.acc !== undefined) s.acc = avInt(patch.acc, s.acc, AV_ACCS.length - 1);
    avSaveStyle();
    try { if (window.__ML_SPACES && window.__ML_SPACES.applyStyle) window.__ML_SPACES.applyStyle(s); } catch (_) {}
    return s;
  }
  function avRandNpcStyle(seed) {
    let x = (Math.imul(seed + 1, 2654435761) >>> 0) || 1;
    const r = () => { x ^= (x << 13); x >>>= 0; x ^= (x >>> 17); x ^= (x << 5); x >>>= 0; return x / 4294967296; };
    return { hair: Math.floor(r() * AV_HAIRS.length), acc: Math.floor(r() * AV_ACCS.length), outfit: null };
  }
  /* tr3BuildAvatar 리그에 코디 적용 */
  function avApplyStyle3(rig, st) {
    if (!rig || !rig._mats) return;
    st = st || avLoadStyle();
    const of = AV_OUTFITS[st.outfit] || AV_OUTFITS[0];
    const hr = AV_HAIRS[st.hair] || AV_HAIRS[0];
    const m = rig._mats;
    const set = (mat, hex) => { try { if (mat && mat.color) mat.color.setHex(hex); } catch (_) {} };
    set(m.hair, hr.c); set(m.hairHi, hr.hi); set(m.brow, hr.c);
    set(m.charcoal, of.male[0]); set(m.charcoalD, of.male[1]);
    set(m.cream, of.female[0]); set(m.creamD, of.female[1]);
    set(m.navyL, of.skirt[0]); set(m.navy, of.skirt[1]);
    set(m.gold, of.accent);
    const acc = avInt(st.acc, 0, AV_ACCS.length - 1);
    if (rig.accHeadset) rig.accHeadset.visible = acc === 0;
    if (rig.accGlasses) rig.accGlasses.visible = acc === 1;
    if (rig.accSun) rig.accSun.visible = acc === 2;
    if (rig.accCrown) rig.accCrown.visible = acc === 3;
    rig._style = { outfit: st.outfit, hair: st.hair, acc: acc };
  }
  /* spBuildAntRig 리그(예배당·법당·한강)에 코디 적용 — 내 캐릭터만 의상 색 변경, NPC는 머리색·액세서리만 */
  function avApplyStyleSp(rig, st) {
    if (!rig) return;
    st = st || avLoadStyle();
    const hr = AV_HAIRS[avInt(st.hair, 0, AV_HAIRS.length - 1)] || AV_HAIRS[0];
    try { if (rig.hairMat && rig.hairMat.color) rig.hairMat.color.setHex(hr.c); } catch (_) {}
    if (rig.styleMe && st.outfit !== null && st.outfit !== undefined) {
      const of = AV_OUTFITS[avInt(st.outfit, 0, AV_OUTFITS.length - 1)] || AV_OUTFITS[0];
      rig.maleCol = of.male[0]; rig.femaleCol = of.female[0];
      try { rig.cloth.color.setHex(spSex() === 'female' ? rig.femaleCol : rig.maleCol); } catch (_) {}
      try { if (rig.gold) rig.gold.color.setHex(of.accent); } catch (_) {}
    }
    const acc = avInt(st.acc, 0, AV_ACCS.length - 1);
    if (rig.acc) {
      if (rig.acc.headset) rig.acc.headset.visible = acc === 0;
      if (rig.acc.glasses) rig.acc.glasses.visible = acc === 1;
      if (rig.acc.sun) rig.acc.sun.visible = acc === 2;
      if (rig.acc.crown) rig.acc.crown.visible = acc === 3;
    }
    rig._style = { outfit: st.outfit, hair: st.hair, acc: acc };
  }
  /* 자유 카메라 — 좌우 360° · 상하 틸트(polar 0.25~1.38rad) · 휠/핀치 줌 · 더블탭 리셋 */
  function spFreeCam(THREE, canvas, opt) {
    const o = opt || {};
    const st = {
      yaw: 0, pitch: 0, zoom: 1, tYaw: 0, tPitch: 0, tZoom: 1,
      minPolar: 0.25, maxPolar: 1.38, minAbs: o.minAbs || 3.2, maxAbs: o.maxAbs || 0, smoothing: o.smoothing || 8,
      drag: null, ptrs: {}, nPtr: 0, pinchD: 0, lastTap: 0, lastTapX: 0, lastTapY: 0, moved: 0,
    };
    function ptrList() { return Object.keys(st.ptrs).map((k) => st.ptrs[k]); }
    canvas.addEventListener('pointerdown', (e) => {
      if (!st.ptrs[e.pointerId]) st.nPtr += 1;
      st.ptrs[e.pointerId] = { x: e.clientX, y: e.clientY };
      if (st.nPtr === 1) { st.drag = { x: e.clientX, y: e.clientY, moved: 0 }; st.pinchD = 0; }
      else if (st.nPtr === 2) { const p = ptrList(); st.pinchD = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y); st.drag = null; }
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!st.ptrs[e.pointerId]) return;
      /* 마우스 버튼이 이미 떨어졌으면(캔버스 밖에서 up) 드래그 상태 청소 */
      if (e.pointerType === 'mouse' && e.buttons === 0) { delete st.ptrs[e.pointerId]; st.nPtr = Math.max(0, st.nPtr - 1); if (st.nPtr === 0) st.drag = null; return; }
      st.ptrs[e.pointerId] = { x: e.clientX, y: e.clientY };
      if (st.nPtr === 2) {
        const p = ptrList(); const d = Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y);
        if (st.pinchD > 0 && d > 0) st.tZoom = clamp(st.tZoom * (st.pinchD / d), 0.12, 4);
        st.pinchD = d; return;
      }
      if (!st.drag) return;
      const dx = e.clientX - st.drag.x, dy = e.clientY - st.drag.y;
      st.drag.x = e.clientX; st.drag.y = e.clientY; st.drag.moved += Math.abs(dx) + Math.abs(dy);
      if (st.drag.moved > 6) {
        st.tYaw -= dx * 0.0075;
        st.tPitch = clamp(st.tPitch + dy * 0.005, -1.15, 1.15);
        st.yaw = st.tYaw; st.pitch = st.tPitch;
      }
    });
    const upF = (e) => {
      if (!st.ptrs[e.pointerId]) return;
      const wasSingle = st.nPtr === 1;
      const d0 = st.drag;
      delete st.ptrs[e.pointerId]; st.nPtr = Math.max(0, st.nPtr - 1);
      if (st.nPtr < 2) st.pinchD = 0;
      if (st.nPtr === 0) st.drag = null;
      if (wasSingle && d0 && d0.moved < 8 && e.type === 'pointerup') {
        const now = performance.now();
        if (now - st.lastTap < 320 && Math.hypot(e.clientX - st.lastTapX, e.clientY - st.lastTapY) < 42) {
          st.reset(); st.lastTap = 0;
        } else { st.lastTap = now; st.lastTapX = e.clientX; st.lastTapY = e.clientY; }
      }
    };
    canvas.addEventListener('pointerup', upF);
    canvas.addEventListener('pointercancel', upF);
    try { window.addEventListener('pointerup', upF); window.addEventListener('pointercancel', upF); } catch (_) {}
    canvas.addEventListener('wheel', (e) => { try { e.preventDefault(); } catch (_) {} st.tZoom = clamp(st.tZoom * Math.exp((e.deltaY || 0) * 0.0011), 0.12, 4); }, { passive: false });
    st.reset = function () { st.tYaw = 0; st.tPitch = 0; st.tZoom = 1; };
    st.zoomBy = function (f) { st.tZoom = clamp(st.tZoom * f, 0.12, 4); };
    st.update = function (dt) {
      const k = 1 - Math.exp(-(dt || 0.016) * st.smoothing);
      st.yaw += (st.tYaw - st.yaw) * k; st.pitch += (st.tPitch - st.pitch) * k; st.zoom += (st.tZoom - st.zoom) * k;
    };
    st.apply = function (camera, basePos, baseTarget) {
      const vx = basePos.x - baseTarget.x, vy = basePos.y - baseTarget.y, vz = basePos.z - baseTarget.z;
      const r0 = Math.hypot(vx, vy, vz) || 10;
      const az0 = Math.atan2(vx, vz), el0 = Math.asin(clamp(vy / r0, -1, 1));
      const az = az0 + st.yaw;
      const minEl = Math.PI / 2 - st.maxPolar, maxEl = Math.PI / 2 - st.minPolar;
      const el = clamp(el0 + st.pitch, minEl, maxEl);
      let r = r0 * st.zoom;
      const rMax = Math.max(st.maxAbs || 0, r0 * 1.12);
      r = clamp(r, Math.min(st.minAbs, r0 * 0.95), rMax);
      camera.position.set(baseTarget.x + Math.cos(el) * Math.sin(az) * r, baseTarget.y + Math.sin(el) * r, baseTarget.z + Math.cos(el) * Math.cos(az) * r);
      camera.lookAt(baseTarget.x, baseTarget.y, baseTarget.z);
      return { az: az, r: r };
    };
    st.getYaw = function () { return st.yaw; };
    try { canvas.style.touchAction = 'none'; } catch (_) {}
    return st;
  }
  /* 가상 조이스틱 바인딩 (3D 캔버스 좌하단 .w480-pr-joy) */
  function spBindJoy(el) {
    const st = { on: false, dx: 0, dy: 0, pid: null };
    if (!el) return st;
    const knob = el.querySelector('.w480-pr-joy-knob');
    function setFrom(e) {
      const r = el.getBoundingClientRect();
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      let dx = (e.clientX - cx) / (r.width / 2), dy = (e.clientY - cy) / (r.height / 2);
      const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
      st.dx = dx; st.dy = dy;
      if (knob) knob.style.transform = 'translate(' + (dx * r.width * 0.28).toFixed(1) + 'px,' + (dy * r.height * 0.28).toFixed(1) + 'px)';
    }
    el.addEventListener('pointerdown', (e) => { st.on = true; st.pid = e.pointerId; try { el.setPointerCapture(e.pointerId); } catch (_) {} el.classList.add('on'); setFrom(e); try { e.preventDefault(); } catch (_) {} });
    el.addEventListener('pointermove', (e) => { if (!st.on || (st.pid !== null && e.pointerId !== st.pid)) return; setFrom(e); });
    const end = (e) => { if (st.pid !== null && e && e.pointerId !== undefined && e.pointerId !== st.pid) return; st.on = false; st.pid = null; st.dx = 0; st.dy = 0; el.classList.remove('on'); if (knob) knob.style.transform = ''; };
    el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end); el.addEventListener('lostpointercapture', end);
    return st;
  }
  /* 카메라 수평 기준 입력 회전: (ix: 좌우, iz: 상하) → 월드 (wx, wz) */
  function spJoyToWorld(ix, iz, yaw) {
    const c = Math.cos(yaw || 0), s = Math.sin(yaw || 0);
    return { x: ix * c + iz * s, z: -ix * s + iz * c };
  }
  /* 근접 상호작용 플로팅 배지 (RPG/동물의 숲 스타일) */
  function spMakePois(tagsEl) {
    const el = document.createElement('button');
    el.type = 'button'; el.className = 'w480-poi'; el.hidden = true;
    tagsEl.appendChild(el);
    let cur = null, items = [];
    el.addEventListener('click', (e) => { try { e.stopPropagation(); e.preventDefault(); } catch (_) {} if (cur && typeof cur.run === 'function') { try { cur.run(); } catch (_) {} } });
    return {
      el: el,
      set(list) { items = list || []; },
      update(px, pz, view) {
        let best = null, bd = 1e9;
        for (let i = 0; i < items.length; i++) {
          const it = items[i]; if (!it || (it.off && it.off())) continue;
          const d = Math.hypot(px - it.x, pz - it.z);
          if (d <= (it.r || 2.0) && d < bd) { bd = d; best = it; }
        }
        cur = best;
        if (!best) { if (!el.hidden) el.hidden = true; return; }
        el.hidden = false;
        const txt = (typeof best.label === 'function') ? best.label() : best.label;
        if (el.textContent !== txt) el.textContent = txt;
        el.setAttribute('data-poi', best.id || '');
        if (view && view.project) {
          const p = view.project(best.x, best.y === undefined ? 1.9 : best.y, best.z);
          if (p) el.style.transform = 'translate3d(' + p.x.toFixed(1) + 'px,' + p.y.toFixed(1) + 'px,0) translate(-50%,-115%)';
        }
      },
      hide() { if (!el.hidden) el.hidden = true; cur = null; },
      get active() { return cur ? (cur.id || true) : ''; },
    };
  }

  function tr3BuildAvatar(THREE, parent, opt) {
    const o2 = opt || {};
    const isMe = !!o2.isMe;
    const SP = (r, a, b) => new THREE.SphereGeometry(r, a || 18, b || 12);
    const C = (rt, rb, h, seg) => new THREE.CylinderGeometry(rt, rb, h, seg || 16);
    const B = (w, h, d) => new THREE.BoxGeometry(w, h, d);
    const g = new THREE.Group();
    const body = new THREE.Group(); body.position.y = 0.56; g.add(body);
    const M = {
      skin: new THREE.MeshStandardMaterial({ color: 0xffd8b8, roughness: 0.62, emissive: 0x3a2010, emissiveIntensity: 0.55 }),
      skinD: new THREE.MeshStandardMaterial({ color: 0xf2bb96, roughness: 0.7, emissive: 0x2a160a, emissiveIntensity: 0.45 }),
      hair: new THREE.MeshStandardMaterial({ color: 0x47301f, roughness: 0.5 }),
      hairHi: new THREE.MeshStandardMaterial({ color: 0x5e3f2b, roughness: 0.45 }),
      charcoal: new THREE.MeshStandardMaterial({ color: 0x464650, roughness: 0.78 }),
      charcoalD: new THREE.MeshStandardMaterial({ color: 0x2c2c34, roughness: 0.82 }),
      gold: new THREE.MeshStandardMaterial({ color: 0xe9c169, metalness: 0.7, roughness: 0.3, emissive: 0x5a3e10, emissiveIntensity: 0.45 }),
      cream: new THREE.MeshStandardMaterial({ color: 0xf1e4c9, roughness: 0.88 }),
      creamD: new THREE.MeshStandardMaterial({ color: 0xdccbab, roughness: 0.88 }),
      navy: new THREE.MeshStandardMaterial({ color: 0x2c3044, roughness: 0.8 }),
      navyL: new THREE.MeshStandardMaterial({ color: 0x3b4059, roughness: 0.8 }),
      white: new THREE.MeshStandardMaterial({ color: 0xf7f5f0, roughness: 0.55 }),
      sock: new THREE.MeshStandardMaterial({ color: 0xf4f2ec, roughness: 0.85 }),
      headset: new THREE.MeshStandardMaterial({ color: 0x3c3d47, roughness: 0.45, metalness: 0.4 }),
      eyeW: new THREE.MeshBasicMaterial({ color: 0xffffff }),
      iris: new THREE.MeshBasicMaterial({ color: 0x6b3d1c }),
      irisD: new THREE.MeshBasicMaterial({ color: 0x2e1a0c }),
      pupil: new THREE.MeshBasicMaterial({ color: 0x140a05 }),
      brow: new THREE.MeshBasicMaterial({ color: 0x4a2f1e }),
      mouth: new THREE.MeshBasicMaterial({ color: 0x94493d }),
      blush: new THREE.MeshBasicMaterial({ color: 0xff9a9a, transparent: true, opacity: 0.45, depthWrite: false }),
      lash: new THREE.MeshBasicMaterial({ color: 0x24140c }),
    };
    const maleOnly = [], femaleOnly = [];
    const mk = (geo, mat, x, y, z, rx, ry, rz, par) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z);
      if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz;
      (par || body).add(m); return m;
    };

    /* ── 다리 (엉덩이 피벗 y=0.56) ── */
    function buildLeg(side) {
      const leg = new THREE.Group(); leg.position.set(side * 0.145, 0.56, 0); g.add(leg);
      /* 남 — 블랙 조거 */
      const mTh = new THREE.Mesh(new THREE.CapsuleGeometry(0.115, 0.26, 4, 10), M.charcoalD); mTh.position.y = -0.2; leg.add(mTh);
      const mCuff = new THREE.Mesh(C(0.088, 0.088, 0.07, 12), M.charcoalD); mCuff.position.y = -0.4; leg.add(mCuff);
      maleOnly.push(mTh, mCuff);
      /* 여 — 맨다리 + 흰 양말 */
      const fTh = new THREE.Mesh(new THREE.CapsuleGeometry(0.092, 0.25, 4, 10), M.skin); fTh.position.y = -0.2; leg.add(fTh);
      const fSock = new THREE.Mesh(C(0.098, 0.102, 0.13, 12), M.sock); fSock.position.y = -0.4; leg.add(fSock);
      femaleOnly.push(fTh, fSock);
      /* 흰 스니커즈 (공용) */
      const shoe = new THREE.Mesh(new THREE.CapsuleGeometry(0.1, 0.14, 4, 10), M.white); shoe.rotation.x = Math.PI / 2; shoe.position.set(0, -0.5, 0.07); shoe.scale.set(1.0, 1.0, 0.85); leg.add(shoe);
      const sole = new THREE.Mesh(B(0.21, 0.055, 0.34), M.white); sole.position.set(0, -0.545, 0.07); leg.add(sole);
      const stripe = new THREE.Mesh(B(0.215, 0.02, 0.1), M.creamD); stripe.position.set(0, -0.5, 0.1); leg.add(stripe);
      return leg;
    }
    const legL = buildLeg(-1), legR = buildLeg(1);

    /* ── 몸통: 남 후드 / 여 니트 카디건 ── */
    /* 남 — 차콜 오버핏 후드 + 골드 지퍼 */
    const hoodie = new THREE.Group(); body.add(hoodie); maleOnly.push(hoodie);
    const hMain = new THREE.Mesh(new THREE.CapsuleGeometry(0.285, 0.2, 4, 14), M.charcoal); hMain.position.set(0, 0.20, 0); hMain.scale.set(1.08, 1, 0.86); hoodie.add(hMain);
    const hHem = new THREE.Mesh(C(0.305, 0.3, 0.12, 16), M.charcoalD); hHem.position.set(0, 0.02, 0); hHem.scale.set(1.05, 1, 0.85); hoodie.add(hHem);
    const hHood = new THREE.Mesh(SP(0.19, 14, 10), M.charcoalD); hHood.position.set(0, 0.38, -0.17); hHood.scale.set(1.35, 0.62, 0.9); hoodie.add(hHood);
    const hPocket = new THREE.Mesh(B(0.32, 0.13, 0.06), M.charcoalD); hPocket.position.set(0, 0.11, 0.225); hoodie.add(hPocket);
    const hZip = new THREE.Mesh(B(0.026, 0.3, 0.02), M.gold); hZip.position.set(0, 0.21, 0.248); hoodie.add(hZip);
    const hCollar = new THREE.Mesh(SP(0.1, 12, 8), M.white); hCollar.position.set(0, 0.36, 0.1); hCollar.scale.set(1.5, 0.4, 0.8); hoodie.add(hCollar);
    [-1, 1].forEach((s) => {
      const ds = new THREE.Mesh(C(0.012, 0.012, 0.14, 6), M.white); ds.position.set(s * 0.055, 0.32, 0.235); ds.rotation.z = s * 0.12; hoodie.add(ds);
      const dt = new THREE.Mesh(SP(0.016, 6, 6), M.gold); dt.position.set(s * 0.062, 0.26, 0.24); hoodie.add(dt);
    });
    /* 여 — 크림 니트 크롭 카디건 + 다크 플리츠 스커트 */
    const cardigan = new THREE.Group(); body.add(cardigan); femaleOnly.push(cardigan);
    const cMain = new THREE.Mesh(new THREE.CapsuleGeometry(0.262, 0.16, 4, 14), M.cream); cMain.position.set(0, 0.22, 0); cMain.scale.set(1.02, 1, 0.84); cardigan.add(cMain);
    const cHem = new THREE.Mesh(C(0.272, 0.278, 0.075, 16), M.creamD); cHem.position.set(0, 0.07, 0); cHem.scale.set(1.02, 1, 0.84); cardigan.add(cHem);
    const cInner = new THREE.Mesh(SP(0.12, 12, 8), M.white); cInner.position.set(0, 0.36, 0.1); cInner.scale.set(1.1, 0.5, 0.7); cardigan.add(cInner);
    [-1, 1].forEach((s) => {
      const col = new THREE.Mesh(B(0.07, 0.26, 0.03), M.creamD); col.position.set(s * 0.085, 0.31, 0.205); col.rotation.z = s * 0.34; cardigan.add(col);
    });
    for (let i = 0; i < 3; i++) { const bt = new THREE.Mesh(C(0.022, 0.022, 0.02, 10), M.gold); bt.rotation.x = Math.PI / 2; bt.position.set(0, 0.27 - i * 0.08, 0.229); cardigan.add(bt); }
    /* 플리츠 스커트 */
    const skirt = new THREE.Group(); body.add(skirt); femaleOnly.push(skirt);
    const sk1 = new THREE.Mesh(C(0.235, 0.4, 0.31, 24), M.navyL); sk1.position.set(0, -0.07, 0); skirt.add(sk1);
    const sk2 = new THREE.Mesh(C(0.402, 0.41, 0.045, 24), M.navy); sk2.position.set(0, -0.235, 0); skirt.add(sk2);
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * Math.PI * 2;
      const pl = new THREE.Mesh(B(0.018, 0.33, 0.02), M.navy); pl.position.set(Math.sin(a) * 0.33, -0.075, Math.cos(a) * 0.33);
      pl.rotation.y = a; pl.rotation.x = 0.16; skirt.add(pl);
    }

    /* ── 목에 건 헤드셋 (몸통 공용) — v4.10.1 액세서리 그룹 ── */
    const accHeadset = new THREE.Group(); body.add(accHeadset);
    const hsBand = new THREE.Mesh(new THREE.TorusGeometry(0.21, 0.032, 8, 22), M.headset); hsBand.rotation.x = Math.PI / 2; hsBand.position.set(0, 0.44, 0.0); hsBand.scale.set(1, 1, 0.86); accHeadset.add(hsBand);
    [-1, 1].forEach((s) => {
      const cup = new THREE.Mesh(C(0.1, 0.1, 0.06, 16), M.headset); cup.position.set(s * 0.17, 0.37, 0.2); cup.rotation.x = 1.2; cup.rotation.z = s * 0.3; accHeadset.add(cup);
      const ring = new THREE.Mesh(new THREE.TorusGeometry(0.046, 0.011, 6, 18), M.gold); ring.position.set(s * 0.177, 0.375, 0.232); ring.rotation.x = 0.28; accHeadset.add(ring);
    });

    /* ── 팔 (어깨 피벗 y=0.98 → body 기준 0.42) ── */
    function buildArm(side) {
      const arm = new THREE.Group(); arm.position.set(side * 0.33, 0.42, 0); body.add(arm);
      const mSl = new THREE.Mesh(new THREE.CapsuleGeometry(0.112, 0.2, 4, 10), M.charcoal); mSl.position.y = -0.17; arm.add(mSl);
      const mCu = new THREE.Mesh(C(0.085, 0.085, 0.055, 12), M.charcoalD); mCu.position.y = -0.33; arm.add(mCu);
      maleOnly.push(mSl, mCu);
      const fSl = new THREE.Mesh(new THREE.CapsuleGeometry(0.1, 0.2, 4, 10), M.cream); fSl.position.y = -0.17; arm.add(fSl);
      const fCu = new THREE.Mesh(C(0.078, 0.078, 0.055, 12), M.creamD); fCu.position.y = -0.33; arm.add(fCu);
      femaleOnly.push(fSl, fCu);
      const hand = new THREE.Mesh(SP(0.085, 12, 10), M.skin); hand.position.y = -0.4; arm.add(hand);
      const grip = new THREE.Group(); grip.position.y = -0.43; arm.add(grip);
      return { arm, grip, hand };
    }
    const AL = buildArm(-1), AR = buildArm(1);

    /* ── 머리 (목 피벗 y=0.5 → world 1.06) ── */
    const head = new THREE.Group(); head.position.set(0, 0.5, 0); body.add(head);
    /* v4.10.1 · 액세서리 — 안경 / 선글라스 / 황금 왕관 (머리 위) */
    const accGlasses = new THREE.Group(); head.add(accGlasses);
    const glMat = new THREE.MeshStandardMaterial({ color: 0x2b2b33, roughness: 0.4, metalness: 0.4 });
    const glLens = new THREE.MeshBasicMaterial({ color: 0xcfe8ff, transparent: true, opacity: 0.24, depthWrite: false });
    [-1, 1].forEach((s) => {
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.105, 0.014, 6, 20), glMat); rim.position.set(s * 0.138, 0.295, 0.338); rim.rotation.y = s * 0.3; accGlasses.add(rim);
      const lens = new THREE.Mesh(new THREE.CircleGeometry(0.096, 20), glLens); lens.position.set(s * 0.138, 0.295, 0.334); lens.rotation.y = s * 0.3; accGlasses.add(lens);
      const tpl = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.02, 0.26), glMat); tpl.position.set(s * 0.305, 0.31, 0.19); tpl.rotation.y = s * -0.55; accGlasses.add(tpl);
    });
    const glBridge = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.02, 0.02), glMat); glBridge.position.set(0, 0.315, 0.355); accGlasses.add(glBridge);
    accGlasses.visible = false;
    const accSun = new THREE.Group(); head.add(accSun);
    const sunMat = new THREE.MeshStandardMaterial({ color: 0x0b0b10, roughness: 0.25, metalness: 0.5 });
    [-1, 1].forEach((s) => {
      const sl = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.115, 0.035), sunMat); sl.position.set(s * 0.145, 0.298, 0.338); sl.rotation.y = s * 0.32; accSun.add(sl);
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.02, 0.26), sunMat); arm.position.set(s * 0.31, 0.31, 0.19); arm.rotation.y = s * -0.55; accSun.add(arm);
    });
    const sunBr = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.025, 0.03), sunMat); sunBr.position.set(0, 0.318, 0.36); accSun.add(sunBr);
    accSun.visible = false;
    const accCrown = new THREE.Group(); head.add(accCrown);
    const crMat = new THREE.MeshStandardMaterial({ color: 0xffd76a, metalness: 0.85, roughness: 0.25, emissive: 0x7a5208, emissiveIntensity: 0.6 });
    const crBand = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.28, 0.13, 20, 1, true), crMat); crBand.position.set(0, 0.68, 0); accCrown.add(crBand);
    for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2; const sp2 = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.14, 8), crMat); sp2.position.set(Math.sin(a) * 0.29, 0.8, Math.cos(a) * 0.29); accCrown.add(sp2); }
    const crGem = new THREE.Mesh(new THREE.SphereGeometry(0.05, 10, 8), new THREE.MeshStandardMaterial({ color: 0xff4a5a, roughness: 0.2, metalness: 0.3, emissive: 0x8a1020, emissiveIntensity: 0.7 })); crGem.position.set(0, 0.68, 0.295); accCrown.add(crGem);
    accCrown.visible = false;
    const skull = new THREE.Mesh(SP(0.345, 26, 20), M.skin); skull.position.set(0, 0.27, 0); skull.scale.set(1.02, 0.98, 0.96); head.add(skull);
    [-1, 1].forEach((s) => { const ear = new THREE.Mesh(SP(0.068, 10, 8), M.skinD); ear.position.set(s * 0.335, 0.26, 0.0); ear.scale.set(0.5, 1, 0.85); head.add(ear); });
    /* 큰 반짝이는 눈 — 흰자·갈색 홍채·동공·하이라이트 2개 */
    const eyes = [];
    [-1, 1].forEach((s) => {
      const eg = new THREE.Group(); eg.position.set(s * 0.138, 0.295, 0.305); eg.rotation.y = s * 0.3; head.add(eg);
      const W = new THREE.Mesh(new THREE.CircleGeometry(0.092, 24), M.eyeW); W.scale.set(1, 1.14, 1); eg.add(W);
      const ir2 = new THREE.Mesh(new THREE.CircleGeometry(0.07, 22), M.iris); ir2.position.z = 0.005; ir2.scale.set(1, 1.12, 1); eg.add(ir2);
      const irD = new THREE.Mesh(new THREE.CircleGeometry(0.042, 18), M.irisD); irD.position.set(0, -0.008, 0.009); eg.add(irD);
      const pu = new THREE.Mesh(new THREE.CircleGeometry(0.026, 16), M.pupil); pu.position.set(0, -0.008, 0.012); eg.add(pu);
      const sh1 = new THREE.Mesh(new THREE.CircleGeometry(0.022, 12), M.eyeW); sh1.position.set(0.026, 0.036, 0.016); eg.add(sh1);
      const sh2 = new THREE.Mesh(new THREE.CircleGeometry(0.011, 10), M.eyeW); sh2.position.set(-0.022, -0.026, 0.016); eg.add(sh2);
      eyes.push(eg);
      /* 속눈썹 라인(여) · 눈썹 */
      const lash = new THREE.Mesh(B(0.17, 0.026, 0.02), M.lash); lash.position.set(s * 0.142, 0.405, 0.297); lash.rotation.y = s * 0.3; lash.rotation.z = -s * 0.1; head.add(lash); femaleOnly.push(lash);
      const brow = new THREE.Mesh(B(0.066, 0.013, 0.014), M.brow); brow.position.set(s * 0.142, 0.418, 0.292); brow.rotation.y = s * 0.3; brow.rotation.z = -s * 0.12; head.add(brow);
    });
    /* 코 · 입(웃는 미소) · 볼터치 */
    const nose = new THREE.Mesh(SP(0.026, 8, 8), M.skinD); nose.position.set(0, 0.205, 0.335); head.add(nose);
    const mouth = new THREE.Mesh(new THREE.TorusGeometry(0.046, 0.013, 6, 16, Math.PI * 0.82), M.mouth);
    mouth.position.set(0, 0.165, 0.322); mouth.rotation.z = Math.PI * 1.09; head.add(mouth);
    const blushes = [];
    [-1, 1].forEach((s) => { const bl = new THREE.Mesh(new THREE.CircleGeometry(0.052, 16), M.blush); bl.position.set(s * 0.238, 0.185, 0.243); bl.rotation.y = s * 0.62; head.add(bl); blushes.push(bl); });

    /* ── 머리카락: 남 (웨이브 짧은 머리) / 여 (긴 웨이브 다크브라운) ── */
    const hairM = new THREE.Group(); head.add(hairM); maleOnly.push(hairM);
    const hmCap = new THREE.Mesh(SP(0.368, 20, 14), M.hair); hmCap.position.set(0, 0.35, -0.075); hmCap.scale.set(1.03, 0.9, 0.98); hairM.add(hmCap);
    const hmBack = new THREE.Mesh(SP(0.31, 16, 12), M.hair); hmBack.position.set(0, 0.25, -0.15); hmBack.scale.set(1.05, 0.9, 0.8); hairM.add(hmBack);
    const hmTopCap = new THREE.Mesh(SP(0.332, 18, 12), M.hair); hmTopCap.position.set(0, 0.49, -0.02); hmTopCap.scale.set(1.05, 0.64, 1.02); hairM.add(hmTopCap);
    [[-0.2, 0.52, 0.17, -0.35, 0.11], [-0.07, 0.55, 0.2, -0.12, 0.12], [0.08, 0.55, 0.2, 0.18, 0.12], [0.21, 0.525, 0.17, 0.42, 0.11]].forEach((a, i) => {
      const b = new THREE.Mesh(SP(a[4], 12, 10), i % 2 ? M.hairHi : M.hair); b.position.set(a[0], a[1], a[2]); b.scale.set(1.05, 0.7, 0.58); b.rotation.z = a[3]; hairM.add(b);
    });
    const hmTop = new THREE.Mesh(SP(0.17, 14, 10), M.hairHi); hmTop.position.set(0.04, 0.62, 0.03); hmTop.scale.set(1.5, 0.62, 1.05); hmTop.rotation.z = -0.18; hairM.add(hmTop);
    const hmTop2 = new THREE.Mesh(SP(0.12, 12, 8), M.hair); hmTop2.position.set(-0.14, 0.6, 0.05); hmTop2.scale.set(1.1, 0.55, 0.9); hmTop2.rotation.z = 0.32; hairM.add(hmTop2);
    [-1, 1].forEach((s) => { const t = new THREE.Mesh(SP(0.105, 10, 8), M.hair); t.position.set(s * 0.325, 0.42, 0.07); t.scale.set(0.62, 1.0, 0.9); hairM.add(t); });

    const hairF = new THREE.Group(); head.add(hairF); femaleOnly.push(hairF);
    const hfCap = new THREE.Mesh(SP(0.378, 20, 14), M.hair); hfCap.position.set(0, 0.345, -0.08); hfCap.scale.set(1.05, 0.94, 0.96); hairF.add(hfCap);
    const hfBack = new THREE.Mesh(SP(0.33, 18, 14), M.hair); hfBack.position.set(0, 0.02, -0.19); hfBack.scale.set(1.2, 1.64, 0.7); hairF.add(hfBack);
    const hfTopCap = new THREE.Mesh(SP(0.348, 18, 12), M.hair); hfTopCap.position.set(0, 0.5, -0.03); hfTopCap.scale.set(1.08, 0.64, 1.04); hairF.add(hfTopCap);
    /* 앞머리 — 가운데 갈라진 웨이브 뱅 */
    [[-0.12, 0.535, 0.185, 0.28, 0.13], [0.12, 0.535, 0.185, -0.28, 0.13], [-0.24, 0.49, 0.115, 0.5, 0.115], [0.24, 0.49, 0.115, -0.5, 0.115], [0, 0.565, 0.165, 0, 0.12]].forEach((a, i) => {
      const b = new THREE.Mesh(SP(a[4], 12, 10), i % 2 ? M.hairHi : M.hair); b.position.set(a[0], a[1], a[2]); b.scale.set(1.05, 0.78, 0.6); b.rotation.z = a[3]; hairF.add(b);
    });
    /* 옆머리 — 볼 옆으로 살짝 흐르는 웨이브 (얼굴을 가리지 않게 뒤쪽으로) */
    [-1, 1].forEach((s) => {
      const sw = new THREE.Mesh(SP(0.11, 12, 10), M.hairHi); sw.position.set(s * 0.31, 0.42, 0.02); sw.scale.set(0.6, 1.1, 0.85); sw.rotation.z = s * 0.1; hairF.add(sw);
    });
    /* 긴 웨이브 옆·뒷머리 */
    [-1, 1].forEach((s) => {
      const l1 = new THREE.Mesh(new THREE.CapsuleGeometry(0.098, 0.42, 4, 10), M.hair); l1.position.set(s * 0.335, -0.02, 0.0); l1.rotation.z = s * 0.08; hairF.add(l1);
      const l2 = new THREE.Mesh(new THREE.CapsuleGeometry(0.088, 0.32, 4, 10), M.hairHi); l2.position.set(s * 0.355, -0.33, -0.02); l2.rotation.z = -s * 0.1; hairF.add(l2);
      const l3 = new THREE.Mesh(SP(0.085, 10, 8), M.hair); l3.position.set(s * 0.32, -0.5, -0.02); l3.scale.set(1, 1.1, 0.9); hairF.add(l3);
      const wv = new THREE.Mesh(SP(0.13, 12, 10), M.hair); wv.position.set(s * 0.22, -0.2, -0.12); wv.scale.set(1.0, 1.15, 0.8); hairF.add(wv);
    });
    const hfTip = new THREE.Mesh(SP(0.17, 14, 10), M.hairHi); hfTip.position.set(0, -0.42, -0.16); hfTip.scale.set(1.55, 0.8, 0.7); hairF.add(hfTip);

    /* ── 그림자 · 내 캐릭터 링 ── */
    const shadowTex = sp3Tex(THREE, 64, 64, (x) => {
      const gr = x.createRadialGradient(32, 32, 2, 32, 32, 32);
      gr.addColorStop(0, 'rgba(0,0,0,.55)'); gr.addColorStop(0.6, 'rgba(0,0,0,.28)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
      x.fillStyle = gr; x.fillRect(0, 0, 64, 64);
    });
    const shadow = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 1.0), new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false }));
    shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.015; g.add(shadow);
    let ring = null;
    if (isMe) {
      ring = new THREE.Mesh(new THREE.RingGeometry(0.44, 0.54, 32), new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthWrite: false }));
      ring.rotation.x = -Math.PI / 2; ring.position.y = 0.02; g.add(ring);
    }
    parent.add(g);
    const rig = {
      g, body, head, eyes, mouth, blushes, blushMat: M.blush,
      armL: AL.arm, armR: AR.arm, gripL: AL.grip, gripR: AR.grip,
      legL, legR, hairM, hairF, hoodie, cardigan, skirt, shadow, ring,
      maleOnly, femaleOnly, isMe, sex: 'male',
      _mats: M, accHeadset: accHeadset, accGlasses: accGlasses, accSun: accSun, accCrown: accCrown,
      _a: { lean: 0, headX: 0, headY: 0, aLx: 0, aLz: 0, aRx: 0, aRz: 0, lLx: 0, lLz: 0, lRx: 0, lRz: 0, rotZ: 0, y: 0, eye: 1, blush: 0, bodyY: 0, bob: 0 },
    };
    tr3SetSex(rig, o2.sex || 'male');
    avApplyStyle3(rig, (o2.style && typeof o2.style === 'object') ? o2.style : (isMe ? avLoadStyle() : { outfit: 0, hair: 0, acc: 0 }));
    return rig;
  }
  function tr3SetSex(rig, sex) {
    if (!rig) return;
    const fem = sex === 'female';
    rig.sex = fem ? 'female' : 'male';
    for (let i = 0; i < rig.maleOnly.length; i++) rig.maleOnly[i].visible = !fem;
    for (let i = 0; i < rig.femaleOnly.length; i++) rig.femaleOnly[i].visible = fem;
    if (rig._mats && rig._style) avApplyStyle3(rig, rig._style);
  }

  /* ── v4.10.0 · 3D 펜트하우스 트레이딩룸 — Three.js 뷰 (장면·카메라·아바타·파티클) ── */
  function createTrading3DView(THREE, canvas, S) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
    renderer.setClearColor(0x0c0a1c, 1);
    try { if (THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace; } catch (_) {}
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.1;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0c0a1c);
    scene.fog = new THREE.Fog(0x0c0a1c, 38, 82);
    const camera = new THREE.PerspectiveCamera(30, 1.33, 0.1, 220);
    const D = { w: 320, h: 240 };

    const Bg = (w, h, d) => new THREE.BoxGeometry(w, h, d);
    const Cg = (rt, rb, h, seg) => new THREE.CylinderGeometry(rt, rb, h, seg || 14);
    const Sg = (r, a, b) => new THREE.SphereGeometry(r, a || 16, b || 12);
    const addM = (geo, mat, x, y, z, rx, ry, rz, parent) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z);
      if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz;
      (parent || scene).add(m); return m;
    };
    const box = (w, h, d, mat, x, y, z, parent) => addM(Bg(w, h, d), mat, x, y, z, 0, 0, 0, parent);
    const cyl = (rt, rb, h, mat, x, y, z, seg, parent) => addM(Cg(rt, rb, h, seg), mat, x, y, z, 0, 0, 0, parent);
    const sph = (r, mat, x, y, z, sx, sy, sz, parent) => { const m = addM(Sg(r), mat, x, y, z, 0, 0, 0, parent); if (sx) m.scale.set(sx, sy, sz); return m; };

    /* ── 재질 · 테마 등록 (밤 0 ↔ 낮 1 색 보간) ── */
    const TM = [];
    const regC = (mat, prop, nHex, dHex, dim) => { TM.push({ mat, prop, n: new THREE.Color(nHex), d: new THREE.Color(dHex), c: true, dim: !!dim }); return mat; };
    const regN = (mat, prop, n, d, dim) => { TM.push({ mat, prop, n, d, c: false, dim: !!dim }); return mat; };
    const std = (o) => new THREE.MeshStandardMaterial(o);
    const bas = (o) => new THREE.MeshBasicMaterial(o);
    const texWood = [tr3WoodTex(THREE, false), tr3WoodTex(THREE, true)];
    const texSlat = [tr3SlatTex(THREE, false), tr3SlatTex(THREE, true)];
    const texPanel = [tr3PanelTex(THREE, false), tr3PanelTex(THREE, true)];
    const texRug = [tr3RugTex(THREE, false), tr3RugTex(THREE, true)];

    const M = {
      wall:   regC(std({ color: 0x2a2b3e, roughness: 0.92 }), 'color', 0x2a2b3e, 0xefe6d7),
      frame:  regC(std({ color: 0x171826, roughness: 0.5, metalness: 0.25 }), 'color', 0x171826, 0x8d7a62),
      floor:  std({ map: texWood[0], roughness: 0.62, metalness: 0.05 }),
      slat:   std({ map: texSlat[0], roughness: 0.78 }),
      panel:  std({ map: texPanel[0], roughness: 0.9 }),
      slab:   regC(std({ color: 0x12111f, roughness: 0.85 }), 'color', 0x12111f, 0xd9c7ab),
      wood:   regC(std({ color: 0x4a3626, roughness: 0.7 }), 'color', 0x4a3626, 0xc59560),
      woodD:  regC(std({ color: 0x2a1e15, roughness: 0.8 }), 'color', 0x2a1e15, 0x9d7550),
      marble: regC(std({ color: 0xcfd3e2, roughness: 0.34, metalness: 0.08 }), 'color', 0xcfd3e2, 0xf7f2e8),
      desk:   regC(std({ color: 0x20283a, roughness: 0.42, metalness: 0.2 }), 'color', 0x20283a, 0xf1eadc),
      deskD:  regC(std({ color: 0x121826, roughness: 0.6 }), 'color', 0x121826, 0xbfb29c),
      chair:  regC(std({ color: 0x1a1c28, roughness: 0.55, metalness: 0.15 }), 'color', 0x1a1c28, 0xece6da),
      chairD: regC(std({ color: 0x2b2e40, roughness: 0.5, metalness: 0.25 }), 'color', 0x2b2e40, 0xcfc6b6),
      sofa:   regC(std({ color: 0x30324c, roughness: 0.84 }), 'color', 0x30324c, 0xebe1d2),
      sofaD:  regC(std({ color: 0x232438, roughness: 0.84 }), 'color', 0x232438, 0xd9ccb8),
      mattr:  regC(std({ color: 0xd2cbc0, roughness: 0.9 }), 'color', 0xd2cbc0, 0xf8f1e4),
      duvet:  regC(std({ color: 0x605c7a, roughness: 0.92 }), 'color', 0x605c7a, 0xdfcbab),
      pillow: regC(std({ color: 0xe0dad0, roughness: 0.9 }), 'color', 0xe0dad0, 0xfbf6ec),
      headb:  regC(std({ color: 0x2f2c42, roughness: 0.85 }), 'color', 0x2f2c42, 0xe8dac3),
      bedF:   regC(std({ color: 0x2a2532, roughness: 0.7 }), 'color', 0x2a2532, 0xcbb895),
      curtain:regC(std({ color: 0x3b3752, roughness: 0.95 }), 'color', 0x3b3752, 0xede1cc),
      plant:  regC(std({ color: 0x2f7a4f, roughness: 0.8 }), 'color', 0x2f7a4f, 0x4f9e62),
      plantD: regC(std({ color: 0x245f3e, roughness: 0.8 }), 'color', 0x245f3e, 0x3d8a52),
      pot:    regC(std({ color: 0xd8d2c8, roughness: 0.6 }), 'color', 0xd8d2c8, 0xf1ebe0),
      metal:  regC(std({ color: 0x8b90a2, roughness: 0.3, metalness: 0.75 }), 'color', 0x8b90a2, 0xe8e2d6),
      gold:   regC(std({ color: 0xe8c06a, roughness: 0.3, metalness: 0.7, emissive: 0x4a3208, emissiveIntensity: 0.4 }), 'color', 0xe8c06a, 0xf0cd82),
      glass:  regC(bas({ color: 0x8fc8ff, transparent: true, opacity: 0.09, depthWrite: false, side: THREE.FrontSide }), 'color', 0x8fc8ff, 0xfff0d0),
      ledA:   regC(bas({ color: 0xffc56e }), 'color', 0xffc56e, 0xfff0c8, true),   /* 골드 트림 */
      ledB:   regC(bas({ color: 0x9a63ff }), 'color', 0x9a63ff, 0xffc27a, true),   /* 보라 → 골드 */
      ledC:   regC(bas({ color: 0x4ed9ff }), 'color', 0x4ed9ff, 0xffd28a, true),   /* 시안 → 웜 */
      lamp:   regC(bas({ color: 0xffd9a0 }), 'color', 0xffd9a0, 0xfff1d6, true),
      lampS:  regC(std({ color: 0xfff0d0, emissive: 0xffc27a, emissiveIntensity: 1.6, roughness: 0.6 }), 'color', 0xfff0d0, 0xfffaf0),
      screenB:std({ color: 0x0b0d14, roughness: 0.4, metalness: 0.4 }),
      cup:    std({ color: 0xf0e8d8, roughness: 0.6 }),
      cupR:   std({ color: 0xc8452f, roughness: 0.6 }),
      mugs:   std({ color: 0xf2ece0, roughness: 0.5 }),
      beer:   new THREE.MeshStandardMaterial({ color: 0xf0a936, roughness: 0.25, transparent: true, opacity: 0.88, emissive: 0x4a2a04, emissiveIntensity: 0.5 }),
      foam:   std({ color: 0xfffbf0, roughness: 0.8 }),
      fridge: regC(bas({ color: 0x2b6cff, transparent: true, opacity: 0.72 }), 'color', 0x2b6cff, 0xbfe4ff, true),
    };
    regN(M.lampS, 'emissiveIntensity', 1.9, 0.75, true);

    /* ── 조명 ── */
    const amb = new THREE.AmbientLight(0x4a4f80, 1.05); scene.add(amb);
    const hemi = new THREE.HemisphereLight(0x8d86ff, 0x1a1328, 0.75); scene.add(hemi);
    const sun = new THREE.DirectionalLight(0x9db4ff, 1.3); sun.position.set(9, 14, 10); scene.add(sun);
    const pDesk = new THREE.PointLight(0x63d8ff, 11, 9, 2); pDesk.position.set(0.3, 2.1, 2.7); scene.add(pDesk);
    const pTv = new THREE.PointLight(0xa066ff, 9, 10, 2); pTv.position.set(3.65, 2.2, -4.5); scene.add(pTv);
    const pBed = new THREE.PointLight(0xffc879, 7, 8, 2); pBed.position.set(-5.25, 1.25, -2.5); scene.add(pBed);
    const pBar = new THREE.PointLight(0xffd18a, 8, 8, 2); pBar.position.set(0.55, 2.4, -3.7); scene.add(pBar);
    const pChar = new THREE.PointLight(0xffe0c2, 4.2, 5.0, 2); scene.add(pChar);   /* 캐릭터 웜 키라이트 — 밤에도 피부·의상 색이 살게 */
    const COL = {
      bgN: new THREE.Color(0x0c0a1c), bgD: new THREE.Color(0xf1e2cc),
      fogN: new THREE.Color(0x0c0a1c), fogD: new THREE.Color(0xf1e2cc),
      ambN: new THREE.Color(0x565b90), ambD: new THREE.Color(0xfff2de),
      hemiSN: new THREE.Color(0x8d86ff), hemiSD: new THREE.Color(0xfff4dc),
      hemiGN: new THREE.Color(0x1a1328), hemiGD: new THREE.Color(0xd8b88a),
      sunN: new THREE.Color(0x9db4ff), sunD: new THREE.Color(0xffd6a6),
      pDeskN: new THREE.Color(0x63d8ff), pDeskD: new THREE.Color(0xffe2b8),
      pTvN: new THREE.Color(0xa066ff), pTvD: new THREE.Color(0xffc27a),
      pBedN: new THREE.Color(0xffc879), pBedD: new THREE.Color(0xffe4b8),
      pBarN: new THREE.Color(0xffd18a), pBarD: new THREE.Color(0xffe8c2),
      flashUp: new THREE.Color(0xff6b5a), flashDown: new THREE.Color(0x5aa0ff),
    };
    let texSwap = -1;
    function applyTheme(k, dim) {
      const dm = 1 - 0.6 * dim;
      for (let i = 0; i < TM.length; i++) {
        const r = TM[i];
        if (r.c) {
          if (r.prop === 'color') {
            r.mat.color.copy(r.n).lerp(r.d, k);
            if (r.dim) r.mat.color.multiplyScalar(0.35 + 0.65 * (1 - dim * 0.75));
          } else r.mat[r.prop].copy(r.n).lerp(r.d, k);
        } else {
          let v = r.n + (r.d - r.n) * k;
          if (r.dim) v *= dm;
          r.mat[r.prop] = v;
        }
      }
      scene.background.copy(COL.bgN).lerp(COL.bgD, k).multiplyScalar(1 - 0.35 * dim);
      scene.fog.color.copy(COL.fogN).lerp(COL.fogD, k).multiplyScalar(1 - 0.35 * dim);
      amb.color.copy(COL.ambN).lerp(COL.ambD, k); amb.intensity = (1.02 + 0.2 * k) * dm;
      hemi.color.copy(COL.hemiSN).lerp(COL.hemiSD, k); hemi.groundColor.copy(COL.hemiGN).lerp(COL.hemiGD, k); hemi.intensity = (0.9 + 0.18 * k) * dm;
      sun.color.copy(COL.sunN).lerp(COL.sunD, k); sun.intensity = (1.5 + 1.15 * k) * dm;
      pDesk.color.copy(COL.pDeskN).lerp(COL.pDeskD, k);
      if (S.flash > 0.02 && S.flashDir) pDesk.color.lerp(S.flashDir > 0 ? COL.flashUp : COL.flashDown, Math.min(1, S.flash));
      pDesk.intensity = (13 - 4 * k) * dm;
      pTv.color.copy(COL.pTvN).lerp(COL.pTvD, k); pTv.intensity = (S.tvOn ? (11 - 4 * k) : 0.5) * dm;
      pBed.color.copy(COL.pBedN).lerp(COL.pBedD, k); pBed.intensity = (8 - 2 * k) * dm;
      pBar.color.copy(COL.pBarN).lerp(COL.pBarD, k); pBar.intensity = (10 - 3.5 * k) * dm;
      const th = k > 0.5 ? 1 : 0;
      if (th !== texSwap) {
        texSwap = th;
        M.floor.map = texWood[th]; M.slat.map = texSlat[th]; M.panel.map = texPanel[th];
        M.floor.needsUpdate = true; M.slat.needsUpdate = true; M.panel.needsUpdate = true;
        bedRugMat.map = texRug[th]; bedRugMat.needsUpdate = true;
      }
      M.glass.opacity = 0.07 + 0.05 * k;
      skyNMat.opacity = 1 - k; skyDMat.opacity = k; skyLNMat.opacity = 1 - k; skyLDMat.opacity = k;
      skyNMat.visible = k < 0.99; skyDMat.visible = k > 0.01; skyLNMat.visible = k < 0.99; skyLDMat.visible = k > 0.01;
      tvBackMat.color.setHex(0).copy(COL.pTvN).lerp(COL.pTvD, k);
      tvBackMat.opacity = S.tvOn ? (0.62 + 0.2 * k) : 0.08;
      if (rugNMat) { rugNMat.opacity = 1 - k; rugDMat.opacity = k; }
      bedRugMat.opacity = Math.max(0.001, 1);
      // glints color
      glintMatN.color.copy(COL.pBarN); glintMatD.color.copy(COL.pDeskD);
    }

    let rugNMat = null, rugDMat = null;
    const bedRugMat = bas({ map: texRug[0], transparent: true, opacity: 1, depthWrite: false });
    /* ══════════ 바닥 · 디오라마 베이스 ══════════ */
    const floor = addM(new THREE.PlaneGeometry(12, 12), M.floor, 0, 0, 0, -Math.PI / 2);
    box(12.6, 0.46, 12.6, M.slab, 0, -0.24, 0);
    /* 앞쪽 컷 단면 LED 트림 */
    box(12.6, 0.055, 0.07, M.ledA, 0, -0.03, 6.31);
    box(0.07, 0.055, 12.6, M.ledB, 6.31, -0.03, 0);
    box(12.2, 0.03, 0.03, M.ledC, 0, -0.46, 6.28);

    /* ══════════ 벽 · 통유리 · 스카이라인 ══════════ */
    /* 왼쪽 벽(x=-6): z -2.2..6 패널 벽 · z -6..-2.2 통유리 */
    const wlSolid = addM(new THREE.PlaneGeometry(8.2, 4.4), M.panel, -6, 2.2, 1.9, 0, Math.PI / 2);
    texPanel[0].repeat.set(3, 2); texPanel[1].repeat.set(3, 2);
    /* 뒤쪽 벽(z=-6): x -6..1.3 통유리 · x 1.3..6 TV 슬랫 월 */
    const wbTv = addM(new THREE.PlaneGeometry(4.7, 4.4), M.slat, 3.65, 2.2, -6, 0, 0);
    texSlat[0].repeat.set(2, 1); texSlat[1].repeat.set(2, 1);
    /* 벽 상단 두께 캡 */
    box(0.22, 0.14, 8.2, M.frame, -6.05, 4.4, 1.9);
    box(4.7, 0.14, 0.22, M.frame, 3.65, 4.4, -6.05);
    box(0.3, 4.4, 0.3, M.frame, -6.0, 2.2, -2.2);   /* 패널-유리 경계 기둥 */
    box(0.3, 4.4, 0.3, M.frame, 1.3, 2.2, -6.0);    /* 유리-TW벽 경계 기둥 */
    box(0.3, 4.4, 0.3, M.frame, 6.0, 2.2, -6.0);
    box(0.3, 4.4, 0.3, M.frame, -6.0, 2.2, 6.0);
    /* 통유리 */
    addM(new THREE.PlaneGeometry(7.3, 4.4), M.glass, -2.35, 2.2, -5.98, 0, 0);
    addM(new THREE.PlaneGeometry(3.8, 4.4), M.glass, -5.98, 2.2, -4.1, 0, Math.PI / 2);
    /* 창틀 머리언 (층고 가득) */
    [-6.0, -4.55, -3.1, -1.65, -0.2, 1.3].forEach((x) => box(0.1, 4.4, 0.16, M.frame, x, 2.2, -6.0));
    [-6.0, -4.1, -2.2].forEach((z) => box(0.16, 4.4, 0.1, M.frame, -6.0, 2.2, z));
    box(7.3, 0.1, 0.16, M.frame, -2.35, 4.34, -6.0);
    box(7.3, 0.12, 0.2, M.frame, -2.35, 0.06, -6.0);
    box(0.16, 0.1, 3.8, M.frame, -6.0, 4.34, -4.1);
    box(0.2, 0.12, 3.8, M.frame, -6.0, 0.06, -4.1);
    /* 벽 상단 · 바닥 간접 LED 트림 (천장 프레임 포함) */
    box(12, 0.05, 0.06, M.ledA, 0, 4.33, -5.93);
    box(0.06, 0.05, 12, M.ledA, -5.93, 4.33, 0);
    box(0.05, 0.045, 8.2, M.ledB, -5.94, 0.07, 1.9);
    box(7.3, 0.045, 0.05, M.ledC, -2.35, 0.07, -5.94);
    box(0.05, 0.045, 3.8, M.ledC, -5.94, 0.07, -4.1);
    /* 커튼 (유리·TV벽 경계) */
    [0.78, 0.98, 1.17].forEach((x, i) => cyl(0.115, 0.13, 4.25, M.curtain, x, 2.13, -5.82, 10));

    /* 스카이라인 백드롭 — 밤/낮 2장씩 교차 페이드 */
    const skyNB = tr3SkyTex(THREE, false, 'back'), skyDB = tr3SkyTex(THREE, true, 'back');
    const skyNL = tr3SkyTex(THREE, false, 'left'), skyDL = tr3SkyTex(THREE, true, 'left');
    const skyNMat = bas({ map: skyNB, transparent: true, opacity: 1, depthWrite: false }); skyNMat.fog = false;
    const skyDMat = bas({ map: skyDB, transparent: true, opacity: 0, depthWrite: false }); skyDMat.fog = false;
    const skyLNMat = bas({ map: skyNL, transparent: true, opacity: 1, depthWrite: false }); skyLNMat.fog = false;
    const skyLDMat = bas({ map: skyDL, transparent: true, opacity: 0, depthWrite: false }); skyLDMat.fog = false;
    addM(new THREE.PlaneGeometry(26, 13), skyNMat, -1.5, 3.2, -10.6, 0, 0);
    addM(new THREE.PlaneGeometry(26, 13), skyDMat, -1.5, 3.2, -10.5, 0, 0);
    addM(new THREE.PlaneGeometry(26, 13), skyLNMat, -10.6, 3.2, 0.5, 0, Math.PI / 2);
    addM(new THREE.PlaneGeometry(26, 13), skyLDMat, -10.5, 3.2, 0.5, 0, Math.PI / 2);
    /* 한강 물빛 반짝임 (애니메이션 글린트) */
    const glintMatN = bas({ color: 0xffd18a, transparent: true, opacity: 0.7, blending: THREE.AdditiveBlending, depthWrite: false });
    const glintMatD = bas({ color: 0xffe2b8, transparent: true, opacity: 0.7, blending: THREE.AdditiveBlending, depthWrite: false });
    const glints = [];
    let gseed = 777;
    const grnd = () => { gseed = (gseed * 1103515245 + 12345) & 0x7fffffff; return gseed / 0x7fffffff; };
    for (let i = 0; i < 12; i++) {
      const gx = -5.6 + grnd() * 6.6, gy = 0.75 + grnd() * 1.6;
      const gm1 = glintMatN.clone(), gm2 = glintMatD.clone();
      const m1 = addM(new THREE.PlaneGeometry(0.55 + grnd() * 0.5, 0.08), gm1, gx, gy, -8.7);
      const m2 = addM(new THREE.PlaneGeometry(0.55 + grnd() * 0.5, 0.08), gm2, gx, gy, -8.65);
      glints.push({ a: m1, b: m2, ma: gm1, mb: gm2, x: gx, y: gy, ph: grnd() * 6.3, sp: 1.2 + grnd() * 2.2, base: 0.5 + grnd() * 0.5 });
    }
    for (let i = 0; i < 10; i++) {
      const gz = -5.8 + grnd() * 5.4, gy = 0.75 + grnd() * 1.6;
      const gm1 = glintMatN.clone(), gm2 = glintMatD.clone();
      const m1 = addM(new THREE.PlaneGeometry(0.55 + grnd() * 0.5, 0.08), gm1, -8.7, gy, gz, 0, Math.PI / 2);
      const m2 = addM(new THREE.PlaneGeometry(0.55 + grnd() * 0.5, 0.08), gm2, -8.65, gy, gz, 0, Math.PI / 2);
      glints.push({ a: m1, b: m2, ma: gm1, mb: gm2, x: gz, y: gy, ph: grnd() * 6.3, sp: 1.2 + grnd() * 2.2, base: 0.5 + grnd() * 0.5, left: true });
    }

    /* ══════════ 킹사이즈 침대 (왼쪽) ══════════ */
    (function buildBed() {
      const bx = -4.38, bz = -0.82;
      box(2.62, 0.24, 2.5, M.bedF, bx, 0.3, bz);                       /* 프레임 */
      box(2.7, 0.07, 2.56, M.chairD, bx, 0.17, bz);
      box(2.42, 0.26, 2.32, M.mattr, bx, 0.55, bz);                    /* 매트리스 top 0.68 */
      box(1.38, 0.12, 2.38, M.duvet, bx + 0.58, 0.72, bz);             /* 이불 */
      box(0.5, 0.1, 2.34, M.duvet, bx + 0.2, 0.79, bz);                /* 이불 접은 단 */
      /* 베개 3개 */
      const pf = (x, z, rz, w) => { const m = box(w, 0.16, 0.78, M.pillow, x, 0.78, z); m.rotation.z = rz || 0; };
      pf(-5.22, -1.42, 0.05, 0.72); pf(-5.22, -0.22, -0.05, 0.72); pf(-5.08, -0.82, 0.02, 0.56);
      box(0.14, 1.34, 2.64, M.headb, -5.68, 0.98, bz);                 /* 헤드보드 */
      box(0.16, 0.06, 2.66, M.gold, -5.66, 1.66, bz);
      /* 침대 하단 간접 LED 언더글로우 */
      box(2.56, 0.05, 0.05, M.ledB, bx, 0.06, bz + 1.29);
      box(2.56, 0.05, 0.05, M.ledB, bx, 0.06, bz - 1.29);
      box(0.05, 0.05, 2.56, M.ledB, bx + 1.31, 0.06, bz);
      /* 협탁 2개 + 무드등 */
      [[-5.45, -2.5], [-5.45, 0.9]].forEach(([nx, nz]) => {
        box(0.62, 0.46, 0.62, M.woodD, nx, 0.33, nz);
        box(0.66, 0.04, 0.66, M.marble, nx, 0.58, nz);
        cyl(0.05, 0.07, 0.16, M.gold, nx, 0.68, nz, 10);
        cyl(0.13, 0.17, 0.2, M.lampS, nx, 0.86, nz, 14);
        box(0.3, 0.05, 0.02, M.gold, nx, 0.36, nz + 0.32);
      });
      /* 침대 러그 */
      addM(new THREE.PlaneGeometry(3.4, 3.3), bedRugMat, -4.0, 0.012, -0.82, -Math.PI / 2);
    })();

    /* ══════════ 6모니터 L자 트레이딩 데스크 ══════════ */
    const monCv = [], monTex = [];
    (function buildDesk() {
      /* 상판 */
      box(4.5, 0.08, 1.15, M.desk, 0.1, 0.96, 2.625);                  /* 메인 */
      box(0.8, 0.08, 2.3, M.desk, 2.75, 0.96, 2.05);                   /* L 리턴 */
      box(4.5, 0.02, 1.15, M.deskD, 0.1, 0.91, 2.625);
      /* 다리·모디스티 패널 */
      box(0.1, 0.92, 1.05, M.deskD, -2.05, 0.46, 2.625);
      box(0.1, 0.92, 2.2, M.deskD, 3.08, 0.46, 2.05);
      box(4.4, 0.42, 0.06, M.deskD, 0.1, 0.7, 2.1);
      box(0.06, 0.42, 2.2, M.deskD, 2.78, 0.7, 2.05);
      /* 엣지 LED */
      box(4.5, 0.035, 0.035, M.ledC, 0.1, 0.925, 3.21);
      box(0.035, 0.035, 2.3, M.ledC, 3.16, 0.925, 2.05);
      /* 키보드 · 마우스 · 패드 */
      box(0.52, 0.035, 0.18, M.screenB, 0.2, 1.02, 3.03);
      for (let i = 0; i < 11; i++) box(0.03, 0.012, 0.03, M.ledC, 0.2 - 0.225 + i * 0.045, 1.042, 3.0);
      box(0.2, 0.01, 0.22, M.chairD, 0.63, 1.005, 3.02);
      const mouse = sph(0.07, M.chair, 0.63, 1.03, 3.02, 0.8, 0.5, 1.2); mouse.rotation.y = 0.15;
      /* 데스크 위 컵라면 · 커피 머그 · 스탠드 조명 · 메모 */
      cyl(0.115, 0.09, 0.22, M.cup, -1.5, 1.11, 2.98, 14);
      cyl(0.118, 0.112, 0.07, M.cupR, -1.5, 1.15, 2.98, 14);
      cyl(0.12, 0.12, 0.015, M.cup, -1.5, 1.228, 2.98, 14);
      cyl(0.085, 0.08, 0.14, M.mugs, 1.72, 1.07, 2.95, 14);
      const mh = addM(new THREE.TorusGeometry(0.05, 0.014, 6, 12), M.mugs, 1.81, 1.07, 2.95, 0, 0, 0); mh.rotation.y = 0.2;
      box(0.3, 0.02, 0.2, M.pan || M.slat, -0.63, 1.01, 2.98);
      /* 작은 스탠드 조명 */
      cyl(0.1, 0.12, 0.03, M.chairD, 2.55, 1.015, 2.8, 14);
      const apole = cyl(0.018, 0.018, 0.42, M.metal, 2.55, 1.23, 2.82, 8); apole.rotation.x = 0.2;
      const shade = addM(new THREE.ConeGeometry(0.1, 0.16, 14, 1, true), M.lampS, 2.55, 1.44, 2.74, 0.5);
      box(0.03, 0.02, 0.03, M.lampS, 2.55, 1.40, 2.76);
      /* 인체공학 게이밍 체어 */
      box(0.74, 0.12, 0.7, M.chair, 0.2, 0.54, 3.74);
      box(0.7, 0.1, 0.64, M.chairD, 0.2, 0.62, 3.74);
      const back = box(0.74, 0.7, 0.13, M.chair, 0.2, 0.93, 4.14); back.rotation.x = -0.1;
      box(0.5, 0.05, 0.14, M.gold, 0.2, 1.04, 4.19);
      const hrest = box(0.36, 0.16, 0.1, M.chairD, 0.2, 1.34, 4.2); hrest.rotation.x = -0.1;
      [-1, 1].forEach((s) => {
        box(0.07, 0.2, 0.07, M.chairD, 0.2 + s * 0.42, 0.72, 3.86);
        box(0.09, 0.06, 0.5, M.chair, 0.2 + s * 0.42, 0.84, 3.84);
      });
      cyl(0.05, 0.06, 0.4, M.metal, 0.2, 0.3, 3.76, 10);
      cyl(0.34, 0.38, 0.05, M.chairD, 0.2, 0.06, 3.76, 14);
      /* 6모니터 — 실제 실시간 시세 CanvasTexture */
      for (let i = 0; i < 6; i++) {
        const cv = document.createElement('canvas'); cv.width = 512; cv.height = 320;
        const g2 = cv.getContext('2d');
        const tex = new THREE.CanvasTexture(cv);
        try { if (THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace; } catch (_) {}
        tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
        monCv.push(cv); monTex.push({ cv, g: g2, tex, sig: '' });
      }
      const MDEF = [
        /* top row: left, center, right */
        { x: -0.94, y: 2.72, z: 2.32, ry: 0.46, rx: -0.12, i: 0 },
        { x: 0.2, y: 2.72, z: 2.16, ry: 0, rx: -0.14, i: 1 },
        { x: 1.34, y: 2.72, z: 2.32, ry: -0.46, rx: -0.12, i: 2 },
        { x: -0.94, y: 1.95, z: 2.44, ry: 0.46, rx: 0, i: 3 },
        { x: 0.2, y: 1.95, z: 2.28, ry: 0, rx: 0, i: 4 },
        { x: 1.34, y: 1.95, z: 2.44, ry: -0.46, rx: 0, i: 5 },
      ];
      const monMat = monTex.map((m) => bas({ map: m.tex }));
      MDEF.forEach((d) => {
        const grp = new THREE.Group(); grp.position.set(d.x, d.y, d.z); grp.rotation.set(d.rx, d.ry, 0); scene.add(grp);
        box(1.14, 0.77, 0.06, M.screenB, 0, 0, 0, grp);
        box(1.15, 0.025, 0.065, M.ledC, 0, -0.39, 0.001, grp);
        const sc = addM(new THREE.PlaneGeometry(1.05, 0.68), monMat[d.i], 0, 0, 0.036, 0, 0, 0, grp);
        sc.userData.mon = d.i;
        /* 스탠드 기둥 */
        const poleH = d.y > 2.4 ? 2.3 : 0.62;
        cyl(0.035, 0.045, poleH, M.chairD, d.x, d.y - 0.4 - poleH / 2 + 0.02, d.z - 0.08, 8);
      });
    })();

    /* ══════════ 소파 · 거실 테이블 · 벽걸이 TV ══════════ */
    const tvCv = document.createElement('canvas'); tvCv.width = 768; tvCv.height = 432;
    const tvTex = new THREE.CanvasTexture(tvCv);
    try { if (THREE.SRGBColorSpace) tvTex.colorSpace = THREE.SRGBColorSpace; } catch (_) {}
    tvTex.minFilter = THREE.LinearFilter; tvTex.generateMipmaps = false;
    const tvM = { cv: tvCv, g: tvCv.getContext('2d'), tex: tvTex, sig: '' };
    const tvScreenMat = bas({ map: tvTex });
    const tvBackMat = bas({ map: sp3GlowTex(THREE), transparent: true, opacity: 0.75, blending: THREE.AdditiveBlending, depthWrite: false, color: 0xa066ff });
    (function buildLiving() {
      /* 소파 (L자) */
      box(2.95, 0.2, 1.25, M.sofaD, 3.47, 0.3, 2.32);
      [2.5, 3.47, 4.44].forEach((sx) => box(0.94, 0.15, 1.12, M.sofa, sx, 0.46, 2.3));
      box(2.95, 0.78, 0.28, M.sofaD, 3.47, 0.78, 2.96);
      [2.5, 3.47, 4.44].forEach((sx) => box(0.92, 0.5, 0.16, M.sofa, sx, 0.84, 2.78));
      box(0.24, 0.54, 1.3, M.sofaD, 1.98, 0.5, 2.3);
      /* 챠이즈 (오른쪽, TV 쪽으로 길게) */
      box(1.0, 0.2, 1.3, M.sofaD, 4.45, 0.3, 1.05);
      box(0.94, 0.15, 1.22, M.sofa, 4.45, 0.46, 1.05);
      box(0.24, 0.54, 2.6, M.sofaD, 5.03, 0.5, 1.65);
      /* 쿠션 */
      const c1 = box(0.42, 0.42, 0.14, M.pillow, 2.55, 0.74, 2.62); c1.rotation.z = 0.2;
      const c2 = box(0.42, 0.42, 0.14, M.sofa, 4.15, 0.74, 2.62); c2.rotation.z = -0.18;
      const c3 = box(0.42, 0.42, 0.14, M.pillow, 4.78, 0.72, 1.3); c3.rotation.y = 1.4; c3.rotation.z = 0.2;
      /* 러그 (밤/낮 교차 페이드) */
      rugNMat = bas({ map: texRug[0], transparent: true, opacity: 1, depthWrite: false });
      rugDMat = bas({ map: texRug[1], transparent: true, opacity: 0, depthWrite: false });
      addM(new THREE.PlaneGeometry(4.9, 3.7), rugNMat, 3.55, 0.013, 1.55, -Math.PI / 2);
      addM(new THREE.PlaneGeometry(4.9, 3.7), rugDMat, 3.55, 0.016, 1.55, -Math.PI / 2);
      /* 거실 테이블 */
      box(1.3, 0.05, 0.8, M.marble, 3.6, 0.4, 0.95);
      box(1.1, 0.03, 0.62, M.chairD, 3.6, 0.36, 0.95);
      [[-0.55, -0.3], [0.55, -0.3], [-0.55, 0.3], [0.55, 0.3]].forEach(([dx, dz]) => cyl(0.025, 0.025, 0.36, M.gold, 3.6 + dx, 0.18, 0.95 + dz, 8));
      box(0.5, 0.025, 0.34, M.gold, 3.4, 0.435, 0.95);
      cyl(0.06, 0.05, 0.09, M.mugs, 3.85, 0.47, 0.9, 12);
      box(0.16, 0.03, 0.06, M.screenB, 3.45, 0.46, 1.02);
      /* 벽걸이 TV + 보라/골드 백라이트 */
      addM(new THREE.PlaneGeometry(4.6, 3.0), tvBackMat, 3.65, 2.36, -5.96, 0, 0);
      box(3.64, 2.1, 0.09, M.screenB, 3.65, 2.36, -5.9);
      addM(new THREE.PlaneGeometry(3.42, 1.92), tvScreenMat, 3.65, 2.36, -5.85, 0, 0);
      /* TV 콘솔 */
      box(3.8, 0.46, 0.55, M.woodD, 3.65, 0.3, -5.66);
      box(3.84, 0.04, 0.58, M.marble, 3.65, 0.55, -5.66);
      box(1.7, 0.1, 0.16, M.screenB, 3.65, 0.62, -5.62);
      cyl(0.07, 0.1, 0.24, M.pot, 2.05, 0.7, -5.66, 12);
      sph(0.12, M.plant, 2.05, 0.9, -5.66, 1, 0.9, 1);
      box(0.22, 0.3, 0.18, M.chairD, 5.2, 0.73, -5.66);
    })();

    /* ══════════ 미니바 아일랜드 (중앙 안쪽) ══════════ */
    (function buildBar() {
      box(2.3, 1.0, 1.1, M.wood, 0.55, 0.5, -3.8);
      box(2.46, 0.08, 1.26, M.marble, 0.55, 1.04, -3.8);
      box(2.34, 0.04, 0.04, M.ledB, 0.55, 0.12, -3.23);
      box(2.34, 0.035, 0.035, M.ledC, 0.55, 0.985, -3.24);
      /* 바 스툴 2개 */
      [[0.55, -2.52], [1.38, -2.52]].forEach(([sx, sz]) => {
        cyl(0.22, 0.22, 0.09, M.chair, sx, 0.68, sz, 16);
        cyl(0.03, 0.03, 0.62, M.gold, sx, 0.33, sz, 8);
        cyl(0.2, 0.24, 0.05, M.chairD, sx, 0.03, sz, 14);
      });
      /* 에스프레소 머신 */
      box(0.44, 0.36, 0.36, M.metal, 1.38, 1.27, -3.96);
      box(0.48, 0.06, 0.4, M.chairD, 1.38, 1.47, -3.96);
      box(0.2, 0.06, 0.18, M.gold, 1.38, 1.08, -3.74);
      cyl(0.05, 0.045, 0.08, M.cup, 1.38, 1.13, -3.74, 10);
      /* 컵라면 진열 선반 (2단 × 3개) */
      box(0.04, 0.62, 0.3, M.woodD, -0.42, 1.39, -4.04); box(0.04, 0.62, 0.3, M.woodD, 0.36, 1.39, -4.04);
      box(0.86, 0.03, 0.3, M.woodD, -0.03, 1.3, -4.04); box(0.86, 0.03, 0.3, M.woodD, -0.03, 1.62, -4.04);
      const cc = [M.cupR, M.cup, M.cupR, M.gold, M.cupR, M.cup];
      for (let i = 0; i < 6; i++) {
        const cx = -0.3 + (i % 3) * 0.27, cy = i < 3 ? 1.39 : 1.71;
        cyl(0.075, 0.06, 0.15, cc[i], cx, cy, -4.02, 12);
        cyl(0.078, 0.074, 0.045, i % 2 ? M.cupR : M.gold, cx, cy + 0.025, -4.02, 12);
      }
      /* 미니 냉장고 (LED 유리문) */
      box(0.72, 1.25, 0.72, M.chairD, 2.35, 0.62, -3.95);
      addM(new THREE.PlaneGeometry(0.56, 0.95), M.fridge, 2.35, 0.66, -3.58, 0, 0);
      box(0.04, 0.4, 0.04, M.gold, 2.62, 0.66, -3.55);
      /* 펜던트 조명 3개 */
      [-0.15, 0.55, 1.25].forEach((px) => {
        cyl(0.012, 0.012, 1.6, M.frame, px, 3.5, -3.8, 6);
        cyl(0.06, 0.17, 0.2, M.lampS, px, 2.75, -3.8, 14);
        sph(0.055, M.lamp, px, 2.64, -3.8);
      });
    })();

    /* ══════════ 화분 · 소품 ══════════ */
    (function buildDecor() {
      const plant = (px, pz, s) => {
        const gg = new THREE.Group(); gg.position.set(px, 0, pz); gg.scale.setScalar(s || 1); scene.add(gg);
        cyl(0.2, 0.15, 0.34, M.pot, 0, 0.17, 0, 14, gg);
        for (let i = 0; i < 7; i++) {
          const a = (i / 7) * Math.PI * 2;
          const leaf = addM(new THREE.SphereGeometry(0.14, 8, 6), i % 2 ? M.plant : M.plantD, Math.sin(a) * 0.2, 0.62 + (i % 3) * 0.12, Math.cos(a) * 0.2, 0, 0, 0, gg);
          leaf.scale.set(0.55, 1.7, 0.16); leaf.rotation.y = a; leaf.rotation.z = 0.42 * Math.sin(a);
        }
        const trunk = cyl(0.035, 0.05, 0.5, M.woodD, 0, 0.55, 0, 8, gg);
      };
      plant(-2.15, -5.25, 1.15); plant(1.5, -5.05, 0.82); plant(5.45, 4.72, 1.05); plant(-5.35, 4.95, 0.95); plant(-5.5, -2.32, 0.72);
      /* 바닥 조명 (소파 옆) */
      cyl(0.18, 0.22, 0.04, M.chairD, 5.35, 0.03, 3.9, 14);
      cyl(0.025, 0.025, 1.5, M.gold, 5.35, 0.8, 3.9, 8);
      const sh = addM(new THREE.ConeGeometry(0.22, 0.3, 16, 1, true), M.lampS, 5.35, 1.66, 3.9, 0);
      /* 벽 아트 (TV 반대쪽 패널 벽) */
      box(0.03, 0.9, 1.3, M.gold, -5.93, 2.6, 2.4);
      box(0.045, 0.78, 1.18, M.slat, -5.92, 2.6, 2.4);
    })();

    /* ══════════ 아바타 (내 캐릭터 — 남/여 공유) ══════════ */
    const avatar = tr3BuildAvatar(THREE, scene, { isMe: true, sex: 'male' });
    /* 손에 드는 소품 4종 (컵라면 · 커피 머그 · 에스프레소 · 맥주) */
    const cupG = new THREE.Group(); scene.add(cupG);
    const cupRamen = new THREE.Group(); cupRamen.visible = false; cupG.add(cupRamen);
    cyl(0.115, 0.09, 0.2, M.cup, 0, 0.1, 0, 14, cupRamen);
    cyl(0.119, 0.112, 0.065, M.cupR, 0, 0.13, 0, 14, cupRamen);
    cyl(0.115, 0.115, 0.02, M.gold, 0, 0.205, 0, 14, cupRamen);
    sph(0.095, M.gold, 0, 0.2, 0, 1, 0.22, 1, cupRamen);
    const cupMug = new THREE.Group(); cupMug.visible = false; cupG.add(cupMug);
    cyl(0.08, 0.075, 0.13, M.mugs, 0, 0.065, 0, 14, cupMug);
    addM(new THREE.TorusGeometry(0.045, 0.013, 6, 12), M.mugs, 0.085, 0.065, 0, 0, 0, 0, cupMug);
    cyl(0.07, 0.07, 0.012, M.woodD, 0, 0.125, 0, 12, cupMug);
    const cupEsp = new THREE.Group(); cupEsp.visible = false; cupG.add(cupEsp);
    cyl(0.06, 0.045, 0.08, M.mugs, 0, 0.04, 0, 12, cupEsp);
    cyl(0.062, 0.062, 0.012, M.woodD, 0, 0.075, 0, 12, cupEsp);
    addM(new THREE.TorusGeometry(0.03, 0.01, 6, 10), M.mugs, 0.066, 0.045, 0, 0, 0, 0, cupEsp);
    const cupBeer = new THREE.Group(); cupBeer.visible = false; cupG.add(cupBeer);
    cyl(0.075, 0.065, 0.2, M.beer, 0, 0.1, 0, 14, cupBeer);
    sph(0.078, M.foam, 0, 0.21, 0, 1, 0.42, 1, cupBeer);
    addM(new THREE.TorusGeometry(0.06, 0.012, 6, 12), M.mugs, 0.085, 0.1, 0, 0, 0, 0, cupBeer);
    /* 젓가락 2개 */
    const chopG = new THREE.Group(); chopG.visible = false; scene.add(chopG);
    [-0.02, 0.02].forEach((dx) => { const c = cyl(0.008, 0.006, 0.3, M.woodD, dx, 0, 0, 6, chopG); c.rotation.x = Math.PI / 2 - 0.3; });
    /* 이불 덮개 (잘 때 몸 위로) */
    const blanket = box(1.08, 0.11, 2.36, M.duvet, -3.62, 0.87, -0.82); blanket.visible = false;
    /* Zzz */
    const zzTex = sp3Tex(THREE, 128, 128, (x) => {
      x.clearRect(0, 0, 128, 128);
      x.font = '900 96px ' + FONT; x.textAlign = 'center'; x.textBaseline = 'middle';
      x.lineWidth = 10; x.strokeStyle = 'rgba(20,24,60,.85)'; x.strokeText('Z', 64, 66);
      x.fillStyle = '#eaf2ff'; x.fillText('Z', 64, 66);
    });
    const zzMat = bas({ map: zzTex, transparent: true, opacity: 0.9, depthWrite: false });
    const zzz = [];
    for (let i = 0; i < 4; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: zzTex, transparent: true, depthWrite: false })); s.visible = false; s.scale.set(0.32, 0.32, 1); scene.add(s); zzz.push(s); }
    /* ══ v4.10.1 · 연승 황금 트로피 (책상 위 · S.trophy > 0 일 때 등장) ══ */
    const trophyG = new THREE.Group(); trophyG.position.set(1.72, 1.0, 2.42); trophyG.visible = false; scene.add(trophyG);
    const troGold = new THREE.MeshStandardMaterial({ color: 0xffd76a, metalness: 0.85, roughness: 0.22, emissive: 0x7a5208, emissiveIntensity: 0.7 });
    cyl(0.14, 0.17, 0.06, M.woodD, 0, 0.03, 0, 14, trophyG);
    cyl(0.045, 0.06, 0.14, troGold, 0, 0.13, 0, 12, trophyG);
    sph(0.16, troGold, 0, 0.34, 0, 1, 0.9, 0.55, trophyG);
    addM(new THREE.TorusGeometry(0.13, 0.022, 6, 14), troGold, -0.16, 0.36, 0, 0, 0, 0.4, trophyG);
    addM(new THREE.TorusGeometry(0.13, 0.022, 6, 14), troGold, 0.16, 0.36, 0, 0, 0, -0.4, trophyG);
    cyl(0.03, 0.06, 0.12, troGold, 0, 0.52, 0, 10, trophyG);
    const troGlowMat = bas({ map: sp3GlowTex(THREE), color: 0xffe08a, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false });
    addM(new THREE.PlaneGeometry(1.1, 1.1), troGlowMat, 0, 0.36, 0, 0, 0, 0, trophyG);

    /* ══════════ 파티클 — 풀매수 상승 화살표·불꽃 / 손절 눈물 / 김 모락모락 ══════════ */
    const arrMat = bas({ color: 0xff6a5a }), arrMatG = bas({ color: 0x5bffa0 });
    const arrows = [];
    for (let i = 0; i < 10; i++) {
      const ag = new THREE.Group();
      const cone = addM(new THREE.ConeGeometry(0.09, 0.2, 4), i % 3 ? arrMat : arrMatG, 0, 0.1, 0, 0, 0, 0, ag);
      addM(Bg(0.055, 0.2, 0.055), i % 3 ? arrMat : arrMatG, 0, -0.1, 0, 0, 0, 0, ag);
      ag.visible = false; scene.add(ag); arrows.push(ag);
    }
    const flameMat = bas({ map: sp3GlowTex(THREE), color: 0xff9a3c, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false });
    const flames = [];
    for (let i = 0; i < 12; i++) { const f = addM(new THREE.PlaneGeometry(0.34, 0.34), flameMat, 0, 0, 0); f.visible = false; flames.push(f); }
    const tearMat = bas({ color: 0x7fc8ff, transparent: true, opacity: 0.9 });
    const tears = [];
    for (let i = 0; i < 7; i++) { const t2 = sph(0.05, tearMat, 0, -10, 0, 0.8, 1.3, 0.8); t2.visible = false; tears.push(t2); }
    const steamMat = bas({ map: sp3GlowTex(THREE), color: 0xffffff, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false });
    const steam = [];
    for (let i = 0; i < 10; i++) { const s = addM(new THREE.PlaneGeometry(0.32, 0.32), steamMat, 0, -10, 0); s.visible = false; steam.push(s); }

    /* ══════════ 카메라 ══════════ */
    const cam = Object.assign({}, TR3_CAM.overview);
    const orbit = { az: 0, el: 0, tAz: 0, tEl: 0 };
    let lastGoal = '';
    let qaCam = null;
    function fitCam() {
      const c = TR3_CAM[lastGoal] || TR3_CAM.overview;
      const a = D.w / Math.max(1, D.h);
      const base = 1.333;
      let dist = c.dist;
      if (a < base) dist *= Math.min(2.3, base / a);
      return { tx: c.tx, ty: c.ty, tz: c.tz, az: c.az + orbit.az, el: clamp(c.el + orbit.el, 0.1, 1.3), dist, fov: c.fov };
    }
    /* v4.10.1 · 자유 카메라 (360° 회전·틸트·줌) — 기존 드래그 오빗 대체 */
    const fcCam = spFreeCam(THREE, canvas, { minAbs: 3.2, maxAbs: 32 });
    const fbPos = new THREE.Vector3(); const fbTgt = new THREE.Vector3();
    function applyCam() {
      const d = { x: Math.sin(cam.az) * Math.cos(cam.el), y: Math.sin(cam.el), z: Math.cos(cam.az) * Math.cos(cam.el) };
      camera.position.set(cam.tx + d.x * cam.dist, cam.ty + d.y * cam.dist, cam.tz + d.z * cam.dist);
      camera.lookAt(cam.tx, cam.ty, cam.tz);
      fbPos.copy(camera.position); fbTgt.set(cam.tx, cam.ty, cam.tz);
      if (camera.fov !== cam.fov) camera.fov = cam.fov;
      camera.aspect = D.w / Math.max(1, D.h);
      camera.updateProjectionMatrix();
    }
    /* 바닥 탭 이동 (회전·줌은 spFreeCam 이 처리) */
    let drag = null;
    const ray = new THREE.Raycaster(); const ndc = new THREE.Vector2();
    canvas.addEventListener('pointerdown', (e) => {
      drag = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, moved: 0, t: performance.now(), pid: e.pointerId };
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.pid) return;
      const dx = e.clientX - drag.lx, dy = e.clientY - drag.ly;
      drag.lx = e.clientX; drag.ly = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
    });
    const endDrag = (e) => {
      if (!drag || (e && e.pointerId !== undefined && e.pointerId !== drag.pid)) return;
      const moved = drag.moved, dur = performance.now() - drag.t; drag = null;
      if (moved < 9 && dur < 600 && e) {
        try {
          const r = canvas.getBoundingClientRect();
          ndc.x = ((e.clientX - r.left) / r.width) * 2 - 1; ndc.y = -((e.clientY - r.top) / r.height) * 2 + 1;
          ray.setFromCamera(ndc, camera);
          const o = ray.ray.origin, dir = ray.ray.direction;
          if (dir.y < -0.001) {
            const tt = -o.y / dir.y; const wx = o.x + dir.x * tt, wz = o.z + dir.z * tt;
            if (wx > -5.4 && wx < 5.4 && wz > -5.4 && wz < 5.4 && typeof S.onFloorTap === 'function') S.onFloorTap(wx, wz);
          }
        } catch (_) {}
      }
    };
    canvas.addEventListener('pointerup', endDrag);
    canvas.addEventListener('pointercancel', () => { drag = null; });

    /* ══════════ 아바타 포즈 ══════════ */
    function poseAvatar(dt) {
      const t = S.time, pl = S.player, pose = pl.pose;
      const a = avatar._a;
      const blinkPh = (t * 0.71 + 1.3) % 3.9;
      const blink = blinkPh < 0.11 ? 0.08 : 1;
      const T2 = { lean: 0, headX: 0, headY: Math.sin(t * 0.55) * 0.16, aLx: Math.sin(t * 1.2) * 0.05, aLz: 0.1, aRx: -Math.sin(t * 1.2) * 0.05, aRz: -0.1, lLx: 0, lLz: 0.02, lRx: 0, lRz: -0.02, rotZ: 0, y: 0, eye: blink, blush: 0, bob: 0 };
      let lying = false;
      if (pose === 'walk') {
        const sw = Math.sin(pl.walk);
        T2.lLx = sw * 0.62; T2.lRx = -sw * 0.62; T2.aLx = -sw * 0.5; T2.aRx = sw * 0.5;
        T2.bob = Math.abs(Math.sin(pl.walk)) * 0.055; T2.lean = 0.07; T2.headY = 0;
      } else if (pose === 'sit' || pose === 'buy' || pose === 'sell' || pose === 'ramen' || pose === 'coffee') {
        T2.y = 0.02; T2.lLx = -1.52; T2.lRx = -1.52; T2.lLz = 0.1; T2.lRz = -0.1;
        if (pose === 'sit') {
          T2.lean = 0.06 + Math.sin(t * 1.4) * 0.012;
          T2.aLx = -1.12 + Math.sin(t * 9.5) * 0.08; T2.aRx = -1.12 + Math.sin(t * 9.5 + 1.4) * 0.08;
          T2.aLz = 0.3; T2.aRz = -0.3; T2.headX = 0.05 + Math.sin(t * 0.8) * 0.025; T2.headY = Math.sin(t * 0.42) * 0.16;
        } else if (pose === 'buy') {
          T2.lean = 0.15; T2.aLx = -1.28 + Math.sin(t * 27) * 0.26; T2.aRx = -1.28 + Math.sin(t * 27 + 2.1) * 0.26;
          T2.aLz = 0.28; T2.aRz = -0.28; T2.headX = 0.08 + Math.sin(t * 13.5) * 0.05; T2.headY = Math.sin(t * 7) * 0.1; T2.eye = 1;
        } else if (pose === 'sell') {
          T2.lean = 0.66 + Math.sin(t * 12) * 0.025; T2.headX = 0.48 + Math.sin(t * 12) * 0.04; T2.headY = Math.sin(t * 6) * 0.08;
          T2.aLx = -1.38; T2.aRx = -1.38; T2.aLz = 0.44; T2.aRz = -0.44; T2.eye = 0;
        } else if (pose === 'ramen') {
          T2.lean = 0.05; T2.headX = 0.1 + 0.05 * Math.sin(t * 4.2); T2.aLx = -1.12; T2.aLz = 0.3;
          T2.aRx = -1.62 + 0.24 * Math.sin(t * 4.2); T2.aRz = -0.24; T2.eye = 0.55 + 0.2 * Math.abs(Math.sin(t * 2.1));
        } else if (pose === 'coffee') {
          const c = (t % 3.4) / 3.4;
          const up2 = c < 0.12 ? 0 : (c < 0.34 ? (c - 0.12) / 0.22 : (c < 0.56 ? 1 : (c < 0.78 ? 1 - (c - 0.56) / 0.22 : 0)));
          T2.aRx = -1.1 - 0.85 * up2; T2.aRz = -0.22 - 0.12 * up2; T2.aLx = -1.05; T2.aLz = 0.3;
          T2.headX = -0.14 * up2 + 0.04; T2.lean = 0.05;
        }
      } else if (pose === 'sofa') {
        T2.y = -0.05; T2.lLx = -1.42; T2.lRx = -1.42; T2.lLz = 0.14; T2.lRz = -0.14;
        T2.lean = -0.1; T2.aLx = -0.52; T2.aRx = -0.52; T2.aLz = 0.16; T2.aRz = -0.16;
        T2.headY = Math.sin(t * 0.36) * 0.28; T2.headX = 0.02;
        if (!S.tvOn) { T2.eye = blink; T2.headX = 0.16; T2.lean = -0.16; }
      } else if (pose === 'bar') {
        T2.y = 0.12; T2.lLx = -1.3; T2.lRx = -1.3; T2.lLz = 0.26; T2.lRz = -0.26;
        T2.lean = 0.05 + Math.sin(t * 1.5) * 0.02; T2.headX = 0.08 + Math.sin(t * 0.9) * 0.03; T2.headY = Math.sin(t * 0.5) * 0.26;
        T2.blush = 1; T2.aLx = -1.06; T2.aLz = 0.3;
        if (pl.cup === 'ramen') { T2.aRx = -1.58 + 0.22 * Math.sin(t * 4.2); T2.aRz = -0.24; T2.headX += 0.04; T2.eye = 0.6 + 0.2 * Math.abs(Math.sin(t * 2.1)); }
        else if (pl.cup === 'espresso') {
          const c2 = (t % 3.8) / 3.8;
          const up = c2 < 0.15 ? 0 : (c2 < 0.36 ? (c2 - 0.15) / 0.21 : (c2 < 0.56 ? 1 : (c2 < 0.77 ? 1 - (c2 - 0.56) / 0.21 : 0)));
          T2.aRx = -1.05 - 0.82 * up; T2.aRz = -0.22 - 0.1 * up; T2.headX += -0.12 * up;
        } else { T2.aRx = -1.2 + 0.1 * Math.sin(t * 3.2); T2.aRz = -0.26; T2.headX -= 0.05; }
      } else if (pose === 'bed') {
        lying = true; T2.rotZ = Math.PI / 2; T2.eye = 0; T2.lean = 0.02 + Math.sin(t * 1.25) * 0.025; T2.aLx = -0.3; T2.aRx = -0.3; T2.aLz = 0.22; T2.aRz = -0.22;
        T2.headX = 0.06; T2.headY = 0.04; T2.lLx = 0.04; T2.lRx = -0.04;
      } else if (pose === 'window') {
        T2.aLx = 0.34; T2.aRx = 0.34; T2.aLz = 0.12; T2.aRz = -0.12; T2.headX = -0.14 + Math.sin(t * 0.7) * 0.03; T2.headY = Math.sin(t * 0.34) * 0.42; T2.lean = -0.04 + Math.sin(t * 0.9) * 0.015;
      }
      const k = Math.min(1, dt * 10);
      for (const key in T2) a[key] += (T2[key] - a[key]) * (key === 'rotZ' ? Math.min(1, dt * 7) : k);
      const g = avatar.g;
      g.position.set(pl.x, (lying ? 0.86 : 0) + a.y + a.bob, pl.z);
      pChar.position.set(pl.x + Math.sin(pl.dir) * 1.15 + Math.cos(pl.dir) * 0.55, (lying ? 0.86 : 0) + 2.15 + a.y, pl.z + Math.cos(pl.dir) * 1.15 - Math.sin(pl.dir) * 0.55);
      pChar.intensity = 4.2 * (1 - 0.45 * S.dimK);
      g.rotation.y = pl.dir;
      g.rotation.z = a.rotZ;
      avatar.body.rotation.x = a.lean;
      avatar.body.position.y = 0.56;
      avatar.head.rotation.x = a.headX; avatar.head.rotation.y = a.headY;
      avatar.armL.rotation.x = a.aLx; avatar.armL.rotation.z = a.aLz;
      avatar.armR.rotation.x = a.aRx; avatar.armR.rotation.z = a.aRz;
      avatar.legL.rotation.x = a.lLx; avatar.legL.rotation.z = a.lLz;
      avatar.legR.rotation.x = a.lRx; avatar.legR.rotation.z = a.lRz;
      for (let i = 0; i < avatar.eyes.length; i++) avatar.eyes[i].scale.y = Math.max(0.07, a.eye);
      avatar.blushMat.opacity = 0.13 + 0.6 * a.blush;
      avatar.shadow.visible = !lying;
      if (avatar.ring) { avatar.ring.visible = !lying; avatar.ring.material.opacity = 0.35 + 0.25 * Math.abs(Math.sin(t * 2.2)); }
      blanket.visible = lying;
      if (lying) blanket.position.y = 0.86 + Math.sin(t * 1.25) * 0.012;
    }
    function localPt(lx, ly, lz) {
      const pl = S.player, d = pl.dir, c = Math.cos(d), s = Math.sin(d);
      return { x: pl.x + lx * c + lz * s, y: ly, z: pl.z - lx * s + lz * c };
    }

    /* ══════════ 화면(모니터·TV) 갱신 ══════════ */
    let scrRows = [], scrMode = 'stock', scrLive = 0;
    function updateScreens(rows, mode, liveAt) {
      scrRows = rows || []; scrMode = mode || 'stock'; scrLive = liveAt || 0;
      for (let i = 0; i < 6; i++) tr3DrawMonitor(monTex[i], scrRows[i], i, scrMode);
      tr3DrawTV(tvM, scrRows, scrMode, S.tvOn, scrLive, LANG);
    }
    function refreshTV() { tr3DrawTV(tvM, scrRows, scrMode, S.tvOn, scrLive, LANG); }

    /* ══════════ 렌더 ══════════ */
    function render(dt) {
      const t = S.time;
      S.themeK += (S.themeGoal - S.themeK) * Math.min(1, dt * 3.0);
      S.dimK += (S.dimGoal - S.dimK) * Math.min(1, dt * 2.4);
      applyTheme(S.themeK, S.dimK);
      /* 카메라 — 목표로 부드럽게 */
      if (lastGoal !== S.camGoal) { lastGoal = S.camGoal; orbit.az = orbit.el = orbit.tAz = orbit.tEl = 0; }
      orbit.az += (orbit.tAz - orbit.az) * Math.min(1, dt * 7); orbit.el += (orbit.tEl - orbit.el) * Math.min(1, dt * 7);
      const tg = qaCam ? { tx: qaCam.tx, ty: qaCam.ty, tz: qaCam.tz, az: qaCam.az, el: qaCam.el, dist: qaCam.dist, fov: qaCam.fov || 30 } : fitCam(), kc = 1 - Math.exp(-dt * 3.2);
      cam.tx += (tg.tx - cam.tx) * kc; cam.ty += (tg.ty - cam.ty) * kc; cam.tz += (tg.tz - cam.tz) * kc;
      cam.az += (tg.az - cam.az) * kc; cam.el += (tg.el - cam.el) * kc; cam.dist += (tg.dist - cam.dist) * kc; cam.fov += (tg.fov - cam.fov) * kc;
      applyCam();
      poseAvatar(dt);
      /* 소품 — 손에 든 컵/젓가락 */
      const pl = S.player, pose = pl.pose;
      const showCup = (pose === 'ramen' || pose === 'coffee' || pose === 'bar');
      cupG.visible = showCup;
      cupRamen.visible = showCup && ((pose === 'ramen') || (pose === 'bar' && pl.cup === 'ramen'));
      cupMug.visible = showCup && pose === 'coffee';
      cupEsp.visible = showCup && pose === 'bar' && pl.cup === 'espresso';
      cupBeer.visible = showCup && pose === 'bar' && pl.cup === 'beer';
      chopG.visible = showCup && ((pose === 'ramen') || (pose === 'bar' && pl.cup === 'ramen'));
      let cupPt = null;
      if (showCup) {
        if (pose === 'ramen' || pose === 'bar') cupPt = localPt(pose === 'bar' ? -0.36 : -0.44, (pose === 'bar' ? 1.52 : 1.5) + Math.sin(t * 4.2) * 0.02, 0.2);
        else {
          const c3 = (t % 3.4) / 3.4;
          const up3 = c3 < 0.12 ? 0 : (c3 < 0.34 ? (c3 - 0.12) / 0.22 : (c3 < 0.56 ? 1 : (c3 < 0.78 ? 1 - (c3 - 0.56) / 0.22 : 0)));
          cupPt = localPt(0.44, 1.32 + up3 * 0.5, 0.22 - up3 * 0.06);
        }
        cupG.position.set(cupPt.x, cupPt.y - 0.2, cupPt.z);
        cupG.rotation.y = pl.dir;
        const cp = localPt(0.42, 1.6 + Math.sin(t * 4.2) * 0.07, 0.24);
        chopG.position.set(cp.x, cp.y, cp.z); chopG.rotation.y = pl.dir;
      }
      /* Zzz (침대) */
      const sleepOn = pose === 'bed';
      for (let i = 0; i < zzz.length; i++) {
        const s = zzz[i];
        if (!sleepOn) { s.visible = false; continue; }
        const k = ((t * 0.42 + i * 0.25) % 1);
        s.visible = true;
        const hx = pl.x - 1.05 + k * 0.75, hy = 1.22 + k * 1.05, hz = pl.z + 0.32 + Math.sin(k * 5 + i) * 0.14;
        s.position.set(hx, hy, hz);
        const sc = 0.3 + k * 0.5; s.scale.set(sc, sc, 1);
        s.material.opacity = Math.max(0, (1 - k * 0.92)) * 0.95;
      }
      /* 🔥 풀매수 / 📉 손절 파티클 */
      const buyOn = pose === 'buy', sellOn = pose === 'sell';
      S.flash += ((buyOn ? 1 : sellOn ? 1 : 0) - S.flash) * Math.min(1, dt * 6);
      if (buyOn) S.flashDir = 1; else if (sellOn) S.flashDir = -1;
      for (let i = 0; i < arrows.length; i++) {
        const ag = arrows[i];
        if (!buyOn) { ag.visible = false; continue; }
        const k = ((t * 0.9 + i * 0.13) % 1);
        ag.visible = true;
        const ax = pl.x + (i - 4.5) * 0.26 + Math.sin(t * 3 + i) * 0.06;
        ag.position.set(ax, 1.25 + k * 1.55, 2.25 + (i % 3) * 0.14);
        const sc = Math.max(0.05, 1.15 - k * 0.9); ag.scale.setScalar(sc * 1.1);
        ag.rotation.y = Math.sin(t * 2 + i) * 0.5;
      }
      for (let i = 0; i < flames.length; i++) {
        const f = flames[i];
        if (!buyOn) { f.visible = false; continue; }
        const k = ((t * 1.1 + i * 0.09) % 1);
        f.visible = true;
        f.position.set(pl.x + Math.sin(i * 2.4) * 1.35, 1.9 + k * 0.9, 2.2 + Math.cos(i * 1.7) * 0.25);
        const sc = 0.5 + k * 0.9; f.scale.set(sc, sc, 1); f.material.opacity = 0.9;
        f.lookAt(camera.position);
      }
      for (let i = 0; i < tears.length; i++) {
        const tr2 = tears[i];
        if (!sellOn) { tr2.visible = false; continue; }
        const k = ((t * 1.15 + i * 0.14) % 1);
        tr2.visible = true;
        const tp = localPt((i % 2 ? 0.13 : -0.13), 1.66 - k * 0.75, 0.5 + k * 0.15);
        tr2.position.set(tp.x, tp.y, tp.z);
        tr2.scale.set(0.8, 1.4, 0.8);
      }
      /* 💨 김 모락모락 (라면·커피·에스프레소) */
      const steamOn = showCup && (pose === 'ramen' || pose === 'coffee' || (pose === 'bar' && pl.cup !== 'beer'));
      for (let i = 0; i < steam.length; i++) {
        const s = steam[i];
        if (!steamOn || !cupPt) { s.visible = false; continue; }
        const k = ((t * 0.55 + i * 0.12) % 1);
        s.visible = true;
        s.position.set(cupPt.x + Math.sin(t * 1.8 + i * 1.3) * 0.07 * (0.3 + k), cupPt.y + 0.12 + k * 0.7, cupPt.z + Math.cos(t * 1.4 + i) * 0.05);
        const sc = 0.26 + k * 0.46; s.scale.set(sc, sc, 1); s.material.opacity = (1 - k) * 0.55;
        s.lookAt(camera.position);
      }
      /* 글린트 반짝임 */
      for (let i = 0; i < glints.length; i++) {
        const g2 = glints[i];
        const a2 = 0.25 + 0.65 * Math.abs(Math.sin(t * g2.sp + g2.ph));
        const sc = 0.7 + 0.5 * a2;
        if (g2.left) { g2.a.scale.set(sc, 1, 1); g2.b.scale.set(sc, 1, 1); }
        else { g2.a.scale.set(sc, 1, 1); g2.b.scale.set(sc, 1, 1); }
        g2.ma.opacity = Math.min(1, a2 * g2.base); g2.mb.opacity = Math.min(1, a2 * g2.base);
        g2.ma.color.copy(glintMatN.color); g2.mb.color.copy(glintMatD.color);
        g2.a.visible = S.themeK < 0.98; g2.b.visible = S.themeK > 0.02;
      }
      /* TV 화면 — 행 갱신/켜짐 상태가 바뀌면 다시 */
      tr3DrawTV(tvM, scrRows, scrMode, S.tvOn, scrLive, LANG);
      tvScreenMat.color.setScalar(S.tvOn ? 1 : 0.55);
      /* v4.10.1 · 연승 트로피 */
      trophyG.visible = (S.trophy || 0) > 0;
      if (trophyG.visible) { trophyG.rotation.y = t * 1.2; trophyG.position.y = 1.0 + Math.sin(t * 2.4) * 0.03; troGlowMat.opacity = 0.5 + 0.25 * Math.sin(t * 3); }
      fcCam.update(dt || 0.016); fcCam.apply(camera, fbPos, fbTgt);
      renderer.render(scene, camera);
    }

    const api = {
      mode: 'webgl', gl: renderer.getContext(),
      resize(w, h) {
        D.w = Math.max(1, w); D.h = Math.max(1, h);
        renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
        renderer.setSize(D.w, D.h, false);
      },
      project(x, y, z) { const v = new THREE.Vector3(x, y, z).project(camera); return { x: (v.x * 0.5 + 0.5) * D.w, y: (-v.y * 0.5 + 0.5) * D.h, visible: v.z > -1 && v.z < 1 }; },
      setSex(sex) { tr3SetSex(avatar, sex); },
      setStyle(st) { try { avApplyStyle3(avatar, st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { const m = avatar._mats; return { cloth: m.charcoal.color.getHexString(), cream: m.cream.color.getHexString(), hair: m.hair.color.getHexString(), gold: m.gold.color.getHexString(), acc: { headset: avatar.accHeadset.visible, glasses: avatar.accGlasses.visible, sun: avatar.accSun.visible, crown: avatar.accCrown.visible } }; },
      camZoom(f) { fcCam.zoomBy(f); },
      camReset() { fcCam.reset(); },
      camState() { return { yaw: Math.round(fcCam.yaw * 100) / 100, pitch: Math.round(fcCam.pitch * 100) / 100, zoom: Math.round(fcCam.zoom * 100) / 100 }; },
      getYaw() { return fcCam.getYaw(); },
      updateScreens, refreshTV,
      onZone() {},
      dispose() { try { renderer.dispose(); } catch (_) {} },
      snap() { try { api.render(0.016); } catch (_) {} return canvas; },
      render,
      camInfo() { return { goal: S.camGoal, dist: cam.dist, fov: cam.fov, pos: camera.position.toArray() }; },
      qa(o) { qaCam = o ? Object.assign({}, o) : null; },
      /* v4.10.1 */
      getYaw() { return fcCam.getYaw(); },
      camState() { return { yaw: Math.round(fcCam.yaw * 100) / 100, pitch: Math.round(fcCam.pitch * 100) / 100, zoom: Math.round(fcCam.zoom * 100) / 100 }; },
      monSig() { return { mons: monTex.map((m) => m.sig), tv: tvM.sig, tvOn: !!S.tvOn }; },
      dbg() { const v = new THREE.Vector3(); avatar.head.getWorldPosition(v); return { g: avatar.g.position.toArray().map((x) => Math.round(x * 100) / 100), rot: [avatar.g.rotation.x, avatar.g.rotation.y, avatar.g.rotation.z].map((x) => Math.round(x * 100) / 100), head: v.toArray().map((x) => Math.round(x * 100) / 100), a: Object.fromEntries(Object.keys(avatar._a).map((k) => [k, Math.round(avatar._a[k] * 100) / 100])) }; },
    };
    return api;
  }

  /* ── 🖥️ 트레이딩룸 2D 폴백 (Three.js 로드 실패 · WebGL 불가 시 기존 drawTrading 유지) ── */
  function createTrading2DView(canvas, S) {
    const g = canvas.getContext('2d'); if (!g) return null;
    const D = { w: 320, h: 240, dpr: 1 };
    const st2 = { mode: 'stock', rows: [], loaded: false, loading: false, sit: true, act: '', actT: 0, bub: '', bubUntil: -1, flash: '', flashT: 0, ramenT: 0, coffeeT: 0, sleepOn: false, drink: null, t: 0, liveAt: 0, liveN: 0, liveErr: 0 };
    return {
      mode: '2d',
      resize(w, h) { D.w = w; D.h = h; D.dpr = Math.min(2, window.devicePixelRatio || 1); canvas.width = Math.round(w * D.dpr); canvas.height = Math.round(h * D.dpr); },
      project() { return null; },
      setSex() {},
      updateScreens(rows, mode, liveAt) { st2.rows = rows || []; st2.mode = mode || 'stock'; st2.liveAt = liveAt || 0; st2.loaded = true; },
      refreshTV() {},
      onZone() {},
      render(dt) {
        st2.t = (S.time || 0); st2.sit = S.zone === 'desk'; st2.sleepOn = S.zone === 'bed';
        st2.act = S.player.pose === 'buy' ? 'cheer' : S.player.pose === 'sell' ? 'slump' : S.player.pose === 'ramen' ? 'eat' : S.player.pose === 'coffee' ? 'drink' : '';
        g.setTransform(D.dpr, 0, 0, D.dpr, 0, 0);
        drawTrading(g, { w: D.w, h: D.h, t: S.time || 0 }, st2);
      },
      snap() { try { this.render(0.016); } catch (_) {} return canvas; },
      dispose() {},
      camInfo() { return { goal: S.camGoal, mode: '2d' }; },
    };
  }

  function mountTrading(host, opts) {
    const o = opts || {};
    host.classList.add('w480-sp-scene', 'w480-tr3-host');
    host.dataset.tr3zone = 'free';
    let savedTheme = 'night';
    try { const th = store('tr3Theme'); if (th === 'day' || th === 'night') savedTheme = th; } catch (_) {}
    host.innerHTML = `
      <div class="w480-pr-3d w480-sp-stage w480-tr3-stage">
        <canvas class="w480-pr-cv" aria-label="${esc(T('spTradingTtl'))}"></canvas>
        <div class="w480-pr-tags">
          <div class="w480-pr-tag w480-pr-tag-me w480-tr3-tag"><span></span></div>
          <div class="w480-pr-bub w480-tr3-bub"></div>
        </div>
        <div class="w480-tr3-chip"><span></span></div>
        <div class="w480-tr3-live"><i></i><span>● LIVE · --:--:--</span></div>
        <div class="w480-pr-joy" role="application" aria-label="${esc(T('chJoy'))}"><span class="w480-pr-joy-base" aria-hidden="true"></span><div class="w480-pr-joy-knob"></div></div>
        <div class="w480-pr-3dhint">${esc(T('tr3Hint'))}</div>
        <div class="w480-pr-3dload">${esc(T('tr3Loading'))}</div>
        <div class="w480-game w480-guess" hidden>
          <div class="w480-game-hd"><b>📈 <span class="w480-guess-ttl"></span></b><button type="button" class="w480-game-x w480-guess-x" aria-label="${esc(T('tr3GuessClose'))}">✕</button></div>
          <p class="w480-game-sub w480-guess-sub"></p>
          <canvas class="w480-guess-cv" width="320" height="110"></canvas>
          <div class="w480-guess-status"><span class="w480-guess-msg"></span><span class="w480-guess-streak"></span></div>
          <div class="w480-guess-acts">
            <button type="button" class="w480-guess-up" data-guess="1">${esc(T('tr3GuessUp'))}</button>
            <button type="button" class="w480-guess-down" data-guess="-1">${esc(T('tr3GuessDown'))}</button>
          </div>
          <div class="w480-guess-foot"><button type="button" class="w480-guess-again" hidden>${esc(T('tr3GuessAgain'))}</button></div>
        </div>
      </div>
      <div class="w480-sp-modes w480-tr3-modes">
        <button type="button" class="w480-sp-mode on" data-mode="stock">${esc(T('trStock'))}</button>
        <button type="button" class="w480-sp-mode" data-mode="coin">${esc(T('trCoin'))}</button>
        <span class="w480-tr3-gap"></span>
        <button type="button" class="w480-sp-mode w480-tr3-theme on" data-tr3theme="night" aria-pressed="true">🌙 <span>${esc(T('tr3Night'))}</span></button>
        <button type="button" class="w480-sp-mode w480-tr3-theme" data-tr3theme="day" aria-pressed="false">☀️ <span>${esc(T('tr3Day'))}</span></button>
      </div>
      <div class="w480-sp-ctl w480-tr3-zones">
        <button type="button" class="w480-actbtn w480-tr3-zone" data-zone="desk" data-tr="sit">🖥️ <span>${esc(T('tr3Desk'))}</span></button>
        <button type="button" class="w480-actbtn w480-tr3-zone" data-zone="bed" data-tr="sleep">🛏️ <span>${esc(T('tr3Bed'))}</span></button>
        <button type="button" class="w480-actbtn w480-tr3-zone" data-zone="sofa">🛋️ <span>${esc(T('tr3Sofa'))}</span></button>
        <button type="button" class="w480-actbtn w480-tr3-zone" data-zone="bar">🍜 <span>${esc(T('tr3Bar'))}</span></button>
        <button type="button" class="w480-actbtn w480-tr3-zone" data-zone="window">🪟 <span>${esc(T('tr3Window'))}</span></button>
      </div>
      <div class="w480-sp-ctl w480-tr3-ctx" hidden>
        <button type="button" class="w480-actbtn" data-act="buy" data-tr="buy" data-for="desk">📈 <span>${esc(T('tr3Buy'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="sell" data-tr="sell" data-for="desk">📉 <span>${esc(T('tr3Sell'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="ramen" data-tr="ramen" data-for="desk">🍜 <span>${esc(T('tr3Ramen'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="coffee" data-tr="coffee" data-for="desk">☕ <span>${esc(T('tr3Coffee'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="tvpow" data-for="sofa">📺 <span>${esc(T('tr3TvOff'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="tvstock" data-for="sofa">📈 <span>${esc(T('trModeStock'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="tvcoin" data-for="sofa">🪙 <span>${esc(T('trModeCoin'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="bramen" data-for="bar">🍜 <span>${esc(T('tr3BarRamen'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="besp" data-for="bar">☕ <span>${esc(T('tr3BarEsp'))}</span></button>
        <button type="button" class="w480-actbtn" data-act="bbeer" data-tr="drink" data-for="bar">🍺 <span>${esc(T('tr3BarBeer'))}</span></button>
        <button type="button" class="w480-actbtn w480-tr3-stand" data-act="stand" data-for="desk bed sofa bar window">🚶 <span>${esc(T('tr3Stand'))}</span></button>
      </div>
      <div class="w480-sp-ctl w480-tr3-extra">
        <button type="button" class="w480-actbtn w480-tr3-guessbtn w480-guess-open">📈 <span>${esc(T('tr3Guess'))}</span></button>
      </div>`;
    const stageEl = host.querySelector('.w480-tr3-stage');
    const cv = host.querySelector('canvas');
    const tagsEl = host.querySelector('.w480-pr-tags');
    const joyEl = host.querySelector('.w480-tr3-stage .w480-pr-joy');
    const joy = spBindJoy(joyEl);
    const k3 = { up: false, down: false, left: false, right: false };
    const K3C = { KeyW: 'up', KeyS: 'down', KeyA: 'left', KeyD: 'right', ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };
    function k3IsTyping(e) { const t = e && e.target; if (!t || !t.tagName) return false; const tag = t.tagName.toLowerCase(); return tag === 'input' || tag === 'textarea' || tag === 'select' || t.isContentEditable; }
    function k3Down(e) { if (!alive || !active || k3IsTyping(e)) return; const k = K3C[e.code]; if (!k) return; k3[k] = true; if (String(e.code).indexOf('Arrow') === 0) { try { e.preventDefault(); } catch (_) {} } }
    function k3Up(e) { const k = K3C[e.code]; if (k) k3[k] = false; }
    window.addEventListener('keydown', k3Down); window.addEventListener('keyup', k3Up);
    const tagEl = host.querySelector('.w480-tr3-tag');
    const tagTxt = tagEl.querySelector('span');
    const bubEl = host.querySelector('.w480-tr3-bub');
    const chipEl = host.querySelector('.w480-tr3-chip span');
    const liveTxtEl = host.querySelector('.w480-tr3-live span');
    const loadEl = host.querySelector('.w480-pr-3dload');
    const hintEl = host.querySelector('.w480-pr-3dhint');
    const modeBtns = Array.prototype.slice.call(host.querySelectorAll('[data-mode]'));
    const themeBtns = Array.prototype.slice.call(host.querySelectorAll('[data-tr3theme]'));
    const zoneBtns = Array.prototype.slice.call(host.querySelectorAll('.w480-tr3-zone[data-zone]'));
    const ctxWrap = host.querySelector('.w480-tr3-ctx');
    const ctxBtns = Array.prototype.slice.call(host.querySelectorAll('.w480-tr3-ctx [data-act]'));
    const gsEl = host.querySelector('.w480-guess');
    const gsCv = host.querySelector('.w480-guess-cv');
    const gsMsg = host.querySelector('.w480-guess-msg');
    const gsStreak = host.querySelector('.w480-guess-streak');
    const gsUp = host.querySelector('.w480-guess-up');
    const gsDown = host.querySelector('.w480-guess-down');
    const gsAgain = host.querySelector('.w480-guess-again');
    const gsOpenBtn = host.querySelector('.w480-guess-open');
    tagTxt.textContent = (o.getNick && o.getNick()) || T('chMe');
    let alive = true, view = null, raf = 0, lastNow = 0, visible = true, active = false, paused = true, ro = null, io = null, tmr = 0, lastSec = -1;
    const dims = { w: 320, h: 240 };

    const st = {
      mode: 'stock', rows: [], cache: { stock: [], coin: [] }, loaded: false, loading: false,
      sit: false, sleepOn: false, act: '', ramenT: 0, coffeeT: 0,
      liveAt: 0, liveN: 0, liveErr: 0, t: 0,
      bub: '', bubUntil: -1, theme: savedTheme, zone: 'free', tvOn: true, actKey: '',
      trophy: 0,
    };
    const S = {
      time: 0, dt: 0.016,
      themeK: savedTheme === 'day' ? 1 : 0, themeGoal: savedTheme === 'day' ? 1 : 0, dimK: 0, dimGoal: 0,
      zone: 'free', camGoal: 'overview', tvOn: true, tvCh: 'stock', mode: 'stock',
      player: { x: TR3_ZONE.free.x, z: TR3_ZONE.free.z, dir: TR3_ZONE.free.dir, pose: 'idle', moving: false, walk: 0, path: null, nextZone: '', actKey: '', actT: 0, cup: '' },
      rows: [], liveAt: 0, flash: 0, flashDir: 0, onFloorTap: null, trophy: 0,
    };
    /* v4.9.5 getState 호환 — 구역과 무관한 표시 상태 갱신 */
    function syncCompat() {
      const p = S.player;
      st.sit = S.zone === 'desk' && p.pose !== 'walk';
      st.sleepOn = S.zone === 'bed' && p.pose === 'bed';
      st.act = p.pose === 'buy' ? 'cheer' : p.pose === 'sell' ? 'slump' : (p.pose === 'ramen' || (p.pose === 'bar' && p.cup === 'ramen')) ? 'eat' : (p.pose === 'coffee' || (p.pose === 'bar' && p.cup === 'beer')) ? 'drink' : '';
      if (p.pose === 'ramen') st.ramenT = Math.max(st.ramenT, 0.5);
      if (S.zone === 'bar' && p.pose === 'bar' && p.cup === 'ramen') st.ramenT = Math.max(st.ramenT, 0.5);
      if (p.pose === 'coffee') st.coffeeT = Math.max(st.coffeeT, 0.5);
      if (S.zone === 'bar' && p.pose === 'bar' && p.cup === 'espresso') st.coffeeT = Math.max(st.coffeeT, 0.5);
    }
    function say(txt, sec) { st.bub = txt; st.bubUntil = S.time + (sec || 3.2); }

    /* ── 실시간 시세 (v4.9.9q 그대로 — 4초 갱신) ── */
    function syncChip() {
      if (chipEl) chipEl.textContent = (st.mode === 'coin' ? '🪙 ' : '📈 ') + T(st.mode === 'coin' ? 'tr3ChipCoin' : 'tr3ChipStock');
    }
    function pushRows() {
      S.rows = st.rows; S.liveAt = st.liveAt;
      try { if (view && view.updateScreens) view.updateScreens(st.rows, st.mode, st.liveAt); } catch (_) {}
      syncChip();
    }
    async function load(mode) {
      if (st.loading) return false;
      st.loading = true;
      const rows = await spTradeRows(mode).catch(() => []);
      if (!alive) { st.loading = false; return false; }
      st.loading = false;
      if (rows && rows.length) {
        const prev = st.cache[mode] || [];
        st.cache[mode] = rows.map((nr) => {
          const old = prev.find((x) => x.key === nr.key);
          if (old && old.series && old.series.length) nr.series = old.series;
          return nr;
        });
        if (st.mode === mode) {
          st.rows = st.cache[mode]; st.loaded = true; st.liveAt = Date.now(); st.liveN++;
          pushRows();
        }
        return true;
      }
      return false;
    }
    async function refreshQuotes() {
      const mode = st.mode;
      const qm = await spTradeQuotes(mode).catch(() => null);
      if (!alive || st.mode !== mode || !qm) return false;
      const rows = st.cache[mode] || st.rows;
      let any = false;
      for (let i = 0; i < rows.length; i++) {
        const r = rows[i]; const q = qm[r.key];
        if (!q || !isNum(num(q.p))) continue;
        any = true; r.p = num(q.p);
        if (isNum(num(q.pc))) r.pc = num(q.pc);
        r.series = (r.series || []).concat(r.p).slice(-40);
      }
      if (any) { st.liveAt = Date.now(); st.liveN++; st.liveErr = 0; pushRows(); } else st.liveErr++;
      return any;
    }
    function setMode(m) {
      if (m !== 'stock' && m !== 'coin') m = 'stock';
      st.mode = m; S.mode = m; S.tvCh = m;
      modeBtns.forEach((b) => b.classList.toggle('on', b.getAttribute('data-mode') === m));
      st.rows = st.cache[m] || []; st.loaded = st.rows.length > 0;
      pushRows();
      if (!st.loaded && !st.loading) load(m);
      try { if (view && view.refreshTV) view.refreshTV(); } catch (_) {}
    }

    /* ── 구역 · 액션 상태 ── */
    function clearAct() { const p = S.player; p.actKey = ''; p.actT = 0; p.cup = ''; st.ramenT = 0; st.coffeeT = 0; }
    function syncCtx() {
      host.dataset.tr3zone = S.zone;
      const p = S.player;
      const on = (p.pose !== 'walk') && S.zone !== 'free';
      ctxWrap.hidden = !on;
      ctxBtns.forEach((b) => {
        const forz = (b.getAttribute('data-for') || '').split(' ');
        b.hidden = !(on && forz.indexOf(S.zone) >= 0);
        if (b.getAttribute('data-act') === 'tvpow') { const sp = b.querySelector('span'); if (sp) sp.textContent = T(S.tvOn ? 'tr3TvOff' : 'tr3TvOn'); }
        const act = b.getAttribute('data-act');
        b.classList.toggle('on', (act === 'tvpow' && !S.tvOn) || (act === 'tvstock' && S.tvOn && st.mode === 'stock') || (act === 'tvcoin' && S.tvOn && st.mode === 'coin') || ((act === 'buy') && p.pose === 'buy') || ((act === 'sell') && p.pose === 'sell'));
      });
      try {
        const keys = ['tr3Desk', 'tr3Bed', 'tr3Sofa', 'tr3Bar', 'tr3Window'];
        zoneBtns.forEach((b, i) => {
          const z = b.getAttribute('data-zone');
          const onz = S.zone === z && p.pose !== 'walk';
          b.classList.toggle('on', onz); b.setAttribute('aria-pressed', onz ? 'true' : 'false');
          const sp = b.querySelector('span'); if (sp && keys[i]) sp.textContent = T(keys[i]);
        });
      } catch (_) {}
    }
    function applyZone(zone) {
      const z = TR3_ZONE[zone] || TR3_ZONE.free, p = S.player;
      p.x = z.x; p.z = z.z; p.dir = z.dir; p.path = null; p.nextZone = ''; p.moving = false; p.pose = 'idle';
      S.zone = st.zone = (TR3_ZONE[zone] ? zone : 'free');
      S.camGoal = S.zone === 'free' ? 'overview' : S.zone;
      S.dimGoal = S.zone === 'bed' ? 1 : 0;
      clearAct();
      if (S.zone === 'desk') { p.pose = 'sit'; spFxSoftThud(120, 0.06); }
      else if (S.zone === 'bed') { p.pose = 'bed'; spFxSleep(); say(T('tr3SleepBub'), 4.5); }
      else if (S.zone === 'sofa') { p.pose = 'sofa'; spFxSoftThud(130, 0.06); say(S.tvOn ? T('tr3SofaBub') : T('tr3TvOffBub'), 3.2); }
      else if (S.zone === 'bar') { p.pose = 'bar'; p.cup = 'ramen'; st.ramenT = 9; spFxRamen(); say(T('tr3BarBub'), 3.4); }
      else if (S.zone === 'window') { p.pose = 'window'; say(T('tr3WindowBub'), 3.6); }
      syncCtx(); syncCompat();
      try { if (view) view.onZone(); } catch (_) {}
    }
    function goZone(zone) {
      const p = S.player;
      if (!TR3_ZONE[zone]) zone = 'free';
      if (S.zone === zone && zone !== 'free' && p.pose !== 'walk') { applyZone(zone); return; }
      if (p.pose !== 'walk' && S.zone !== 'free' && S.zone !== zone) { const wa = TR3_WALK[S.zone]; if (wa) { p.x = wa.x; p.z = wa.z; } }
      const wk = TR3_WALK[zone] || TR3_WALK.free;
      p.path = tr3FindPath(p.x, p.z, wk.x, wk.z); p.nextZone = zone;
      S.zone = st.zone = zone;
      S.camGoal = zone === 'free' ? 'overview' : zone;
      S.dimGoal = zone === 'bed' ? 1 : 0;
      clearAct();
      p.pose = 'walk'; p.moving = true; p.walk = p.walk || 0;
      syncCtx(); syncCompat();
    }
    S.onFloorTap = (wx, wz) => {
      if (!alive || paused) return;
      if (S.player.pose === 'walk') return;
      const p = S.player;
      if (S.zone !== 'free') { const wa = TR3_WALK[S.zone]; if (wa) { p.x = wa.x; p.z = wa.z; } }
      if (tr3Blocked(wx, wz, 0.3)) return;
      p.path = tr3FindPath(p.x, p.z, wx, wz); p.nextZone = 'freeTap';
      S.zone = st.zone = 'free'; S.camGoal = 'overview'; S.dimGoal = 0;
      clearAct(); p.pose = 'walk'; p.moving = true;
      syncCtx(); syncCompat();
    };

    /* ══ v4.10.1 · 📈 5초 급등/급락 찍기 + 연승 황금 트로피 ══ */
    const GS = { on: false, phase: 'idle', pick: 0, dir: 0, startP: 0, curP: 0, hist: [], t0: 0, result: '', streak: 0, acc: 0 };
    function gsRow() {
      const rows = st.rows || [];
      return rows.find((r) => r.key === 'BTC' || /BTC/.test(String(r.key || ''))) || rows.find((r) => String(r.key || '').toLowerCase() === 'kospi') || rows[0] || null;
    }
    function gsDraw() {
      if (!gsCv) return;
      const g = gsCv.getContext('2d'); if (!g) return;
      const W2 = gsCv.width, H2 = gsCv.height;
      g.clearRect(0, 0, W2, H2);
      g.fillStyle = 'rgba(8,10,22,.68)'; g.fillRect(0, 0, W2, H2);
      g.strokeStyle = 'rgba(120,150,220,.18)'; g.lineWidth = 1;
      for (let i = 1; i < 4; i++) { g.beginPath(); g.moveTo(0, (H2 * i) / 4); g.lineTo(W2, (H2 * i) / 4); g.stroke(); }
      g.fillStyle = 'rgba(230,235,255,.6)'; g.font = '700 10px ' + FONT; g.fillText(T('tr3GuessTtl'), 8, 13);
      const h = GS.hist;
      if (!h || h.length < 2) return;
      let mn = h[0], mx = h[0];
      for (let i = 0; i < h.length; i++) { if (h[i] < mn) mn = h[i]; if (h[i] > mx) mx = h[i]; }
      if (mx - mn < 1e-9) { mx += 1; mn -= 1; }
      const col = GS.phase === 'result' ? (GS.dir >= 0 ? '#ff5a5a' : '#4f9bff') : '#ffd27a';
      g.strokeStyle = col; g.lineWidth = 2.4; g.beginPath();
      for (let i = 0; i < h.length; i++) {
        const xx = (i / (h.length - 1)) * (W2 - 16) + 8;
        const yy = H2 - 10 - ((h[i] - mn) / (mx - mn)) * (H2 - 24);
        if (i === 0) g.moveTo(xx, yy); else g.lineTo(xx, yy);
      }
      g.stroke();
      const lx = W2 - 8, ly = H2 - 10 - ((h[h.length - 1] - mn) / (mx - mn)) * (H2 - 24);
      g.fillStyle = col; g.beginPath(); g.arc(lx, ly, 4, 0, Math.PI * 2); g.fill();
    }
    function gsPaint() {
      if (gsStreak) gsStreak.textContent = GS.streak > 0 ? T('tr3GuessStreak', { n: GS.streak }) : '';
      if (gsUp) { gsUp.hidden = GS.phase !== 'pick'; gsUp.classList.toggle('on', GS.phase === 'run' && GS.pick === 1); }
      if (gsDown) { gsDown.hidden = GS.phase !== 'pick'; gsDown.classList.toggle('on', GS.phase === 'run' && GS.pick === -1); }
      if (gsAgain) gsAgain.hidden = GS.phase !== 'result';
    }
    function gsStart() {
      const row = gsRow();
      let p0 = row && isNum(num(row.p)) ? num(row.p) : 0;
      if (!(p0 > 0)) p0 = 100 + Math.random() * 50;
      GS.phase = 'pick'; GS.pick = 0; GS.dir = 0; GS.startP = p0; GS.curP = p0; GS.hist = [p0]; GS.result = ''; GS.acc = 0; GS.t0 = S.time;
      if (gsMsg) gsMsg.textContent = T('tr3GuessPick');
      if (gsEl) {
        const t1 = gsEl.querySelector('.w480-guess-ttl'), t2 = gsEl.querySelector('.w480-guess-sub');
        if (t1) t1.textContent = T('tr3GuessTtl'); if (t2) t2.textContent = T('tr3GuessSub');
      }
      gsPaint(); gsDraw();
    }
    function gsOpen() { GS.on = true; if (gsEl) gsEl.hidden = false; gsStart(); }
    function gsClose() { GS.on = false; GS.phase = 'idle'; if (gsEl) gsEl.hidden = true; }
    function gsPick(d) {
      if (GS.phase !== 'pick') return;
      GS.pick = d > 0 ? 1 : -1; GS.phase = 'run'; GS.t0 = S.time; GS.acc = 0;
      if (gsMsg) gsMsg.textContent = T('tr3GuessWait', { s: '5' });
      spClack(0.08); gsPaint(); gsDraw();
    }
    function gsFinish() {
      GS.dir = GS.curP >= GS.startP ? 1 : -1;
      const pct = GS.startP ? ((GS.curP / GS.startP - 1) * 100) : 0;
      const ok = GS.dir === GS.pick;
      GS.result = ok ? 'win' : 'lose';
      if (ok) { GS.streak += 1; spFxBuy(); } else { GS.streak = 0; spFxSell(); }
      if (GS.streak >= 3) {
        st.trophy = 1; S.trophy = 1; spFxTrophy(); toast(T('tr3TrophyBub'), { ms: 3000 }); say(T('tr3TrophyBub'), 4);
      }
      const arrow = GS.dir > 0 ? '🔴▲' : '🔵▼';
      if (gsMsg) gsMsg.textContent = T(ok ? 'tr3GuessWin' : 'tr3GuessLose', { d: arrow, pct: (pct > 0 ? '+' : '') + pct.toFixed(3) + '%' });
      GS.phase = 'result';
      gsPaint(); gsDraw();
    }
    function gsStep(dt) {
      if (!GS.on) return;
      if (GS.phase === 'run') {
        const el = S.time - GS.t0;
        const rem = Math.max(0, Math.ceil(5 - el));
        if (gsMsg) gsMsg.textContent = T('tr3GuessWait', { s: String(rem) });
        GS.acc += dt;
        if (GS.acc > 0.18) {
          GS.acc = 0;
          const row = gsRow();
          const live = row && isNum(num(row.p)) ? num(row.p) : NaN;
          if (isNum(live) && live > 0 && Math.abs(live - GS.curP) > 1e-9) GS.curP = live;
          else GS.curP = GS.curP * (1 + (Math.random() - 0.5) * 0.0014);
          GS.hist.push(GS.curP);
          gsDraw();
        }
        if (el >= 5) gsFinish();
      }
    }
    if (gsUp) gsUp.addEventListener('click', function () { gsPick(1); });
    if (gsDown) gsDown.addEventListener('click', function () { gsPick(-1); });
    if (gsAgain) gsAgain.addEventListener('click', function () { gsStart(); });
    if (gsEl) { const gx = gsEl.querySelector('.w480-guess-x'); if (gx) gx.addEventListener('click', gsClose); }
    if (gsOpenBtn) gsOpenBtn.addEventListener('click', function () { if (GS.on) gsClose(); else gsOpen(); });

    host.addEventListener('click', (e) => {
      if (!alive) return;
      const el = e.target && e.target.closest ? e.target : null; if (!el) return;
      const mb = el.closest('[data-mode]');
      if (mb) {
        const m = mb.getAttribute('data-mode');
        if (m !== st.mode) { setMode(m); spClack(0.08); }
        return;
      }
      const tb = el.closest('[data-tr3theme]');
      if (tb) {
        const th = tb.getAttribute('data-tr3theme') === 'day' ? 'day' : 'night';
        st.theme = th; S.themeGoal = th === 'day' ? 1 : 0;
        try { store('tr3Theme', th); } catch (_) {}
        themeBtns.forEach((b) => { const on = b.getAttribute('data-tr3theme') === th; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
        tb.classList.add('tap'); setTimeout(() => tb.classList.remove('tap'), 180);
        spClack(0.07);
        say(T(th === 'day' ? 'tr3DayBub' : 'tr3NightBub'), 2.6);
        return;
      }
      const zb = el.closest('.w480-tr3-zone[data-zone]');
      if (zb) {
        zb.classList.add('tap'); setTimeout(() => zb.classList.remove('tap'), 180);
        goZone(zb.getAttribute('data-zone'));
        return;
      }
      const ab = el.closest('.w480-tr3-ctx [data-act]');
      if (ab) {
        ab.classList.add('tap'); setTimeout(() => ab.classList.remove('tap'), 180);
        doAct(ab.getAttribute('data-act'));
      }
    });

    function doAct(k) {
      const p = S.player;
      if (p.pose === 'walk') return;
      if (k === 'stand') { goZone('free'); spFxSoftThud(150, 0.06); return; }
      if (k === 'tvpow') {
        S.tvOn = st.tvOn = !S.tvOn;
        try { if (view) view.refreshTV(); } catch (_) {}
        spClack(0.1); say(T(S.tvOn ? 'tr3TvOnBub' : 'tr3TvOffBub'), 2.8); syncCtx();
        return;
      }
      if (k === 'tvstock' || k === 'tvcoin') {
        const m = k === 'tvcoin' ? 'coin' : 'stock';
        S.tvOn = st.tvOn = true;
        if (st.mode !== m) setMode(m);
        try { if (view) view.refreshTV(); } catch (_) {}
        spClack(0.09); say(T(m === 'coin' ? 'tr3TvCoinBub' : 'tr3TvStockBub'), 2.8); syncCtx();
        return;
      }
      if (S.zone === 'desk') {
        if (k === 'buy') {
          p.pose = 'buy'; p.actKey = 'buy'; p.actT = 3.4; S.flashDir = 1; st.actKey = 'buy';
          spFxBuy(); say(T('tr3BuyBub'), 3.2); syncCompat(); return;
        }
        if (k === 'sell') {
          p.pose = 'sell'; p.actKey = 'sell'; p.actT = 3.8; S.flashDir = -1; st.actKey = 'sell';
          spFxSell(); say(T('tr3SellBub'), 3.4); syncCompat(); return;
        }
        if (k === 'ramen') {
          p.pose = 'ramen'; p.actKey = 'ramen'; p.actT = 8.5; st.ramenT = 8.5;
          spFxRamen(); say(T('tr3RamenBub'), 3.4); toast('🍜 ' + T('tr3RamenBub')); syncCompat(); return;
        }
        if (k === 'coffee') {
          p.pose = 'coffee'; p.actKey = 'coffee'; p.actT = 6.2; st.coffeeT = 6.2;
          spFxCoffee(); say(T('tr3CoffeeBub'), 3.2); syncCompat(); return;
        }
      }
      if (S.zone === 'bar') {
        if (k === 'bramen') { p.cup = 'ramen'; p.pose = 'bar'; st.ramenT = 9; spFxRamen(); say(T('tr3BarBub'), 3.2); syncCompat(); return; }
        if (k === 'besp') { p.cup = 'espresso'; p.pose = 'bar'; st.coffeeT = 7; spFxCoffee(); say(T('tr3EspBub'), 3.0); syncCompat(); return; }
        if (k === 'bbeer') { p.cup = 'beer'; p.pose = 'bar'; spFxClink(); say(T('tr3BeerBub'), 3.2); syncCompat(); return; }
      }
      syncCtx();
    }

    function step(dt) {
      const p = S.player;
      /* v4.10.1 · 가상 조이스틱·WASD 자유 이동 (카메라 수평 기준 · 충돌 클램프) */
      const jx = (joy.on ? joy.dx : 0) + (k3.right ? 1 : 0) - (k3.left ? 1 : 0);
      const jy = (joy.on ? joy.dy : 0) + (k3.down ? 1 : 0) - (k3.up ? 1 : 0);
      const jm = Math.hypot(jx, jy);
      if (jm > 0.18) {
        if (S.zone !== 'free') { const wa = TR3_WALK[S.zone]; if (wa) { p.x = wa.x; p.z = wa.z; } S.zone = st.zone = 'free'; S.camGoal = 'overview'; S.dimGoal = 0; clearAct(); }
        const yaw = (view && view.getYaw) ? view.getYaw() : 0;
        const iw = spJoyToWorld(jx / jm, jy / jm, yaw);
        const sp2 = 3.4 * dt * Math.min(1, jm);
        const nx = p.x + iw.x * sp2, nz2 = p.z + iw.z * sp2;
        if (!tr3Blocked(nx, p.z, 0.2)) p.x = nx;
        if (!tr3Blocked(p.x, nz2, 0.2)) p.z = nz2;
        p.dir += chAngleDelta(Math.atan2(iw.x, iw.z), p.dir) * Math.min(1, dt * 11);
        p.walk += dt * 10; p.moving = true; p.pose = 'walk'; p.path = []; p.nextZone = '';
      }
      if (p.path && p.path.length) {
        const tgt = p.path[0];
        const dx = tgt.x - p.x, dz = tgt.z - p.z, d = Math.hypot(dx, dz);
        if (d < 0.08) {
          p.x = tgt.x; p.z = tgt.z; p.path.shift();
          if (!p.path.length) {
            const nz = p.nextZone || 'free'; p.nextZone = ''; p.moving = false;
            if (nz === 'freeTap') { p.pose = 'idle'; S.zone = st.zone = 'free'; clearAct(); syncCtx(); syncCompat(); }
            else applyZone(nz);
          }
        } else {
          const sp = 3.4 * dt, k = Math.min(1, sp / d);
          const nx = p.x + dx * k, nz2 = p.z + dz * k;
          if (!tr3Blocked(nx, p.z, 0.02)) p.x = nx;
          if (!tr3Blocked(p.x, nz2, 0.02)) p.z = nz2;
          p.dir += chAngleDelta(Math.atan2(dx, dz), p.dir) * Math.min(1, dt * 11);
          p.walk += dt * 10; p.moving = true;
        }
      }
      if (p.actKey && p.actT > 0) {
        p.actT = Math.max(0, p.actT - dt);
        if (p.actT === 0) {
          p.actKey = ''; st.actKey = '';
          if (S.zone === 'desk') { p.pose = 'sit'; st.ramenT = 0; st.coffeeT = 0; }
          syncCompat();
        }
      }
      if (st.ramenT > 0) st.ramenT = Math.max(0, st.ramenT - dt);
      if (st.coffeeT > 0) st.coffeeT = Math.max(0, st.coffeeT - dt);
      syncCompat();
    }

    function resize() {
      if (!alive) return;
      const r = stageEl.getBoundingClientRect();
      const w = Math.max(120, Math.round(r.width)), h = Math.max(120, Math.round(r.height));
      dims.w = w; dims.h = h;
      if (view && view.resize) { try { view.resize(w, h); } catch (_) {} }
    }
    /* v4.10.1 · 근접 상호작용 플로팅 배지 (트레이딩룸) */
    const poi = spMakePois(tagsEl);
    poi.set([
      { id: 'desk', x: TR3_ZONE.desk.x, z: TR3_ZONE.desk.z, y: 1.45, r: 1.9, label: function () { return T('envDesk'); }, run: function () { goZone('desk'); }, off: function () { return S.zone === 'desk' && S.player.pose !== 'walk'; } },
      { id: 'bed', x: TR3_ZONE.bed.x, z: TR3_ZONE.bed.z, y: 1.35, r: 1.9, label: function () { return T('envBed'); }, run: function () { goZone('bed'); }, off: function () { return S.zone === 'bed' && S.player.pose !== 'walk'; } },
      { id: 'sofa', x: TR3_ZONE.sofa.x, z: TR3_ZONE.sofa.z, y: 1.45, r: 1.9, label: function () { return T('envSofa'); }, run: function () { goZone('sofa'); }, off: function () { return S.zone === 'sofa' && S.player.pose !== 'walk'; } },
      { id: 'bar', x: TR3_ZONE.bar.x, z: TR3_ZONE.bar.z, y: 1.45, r: 1.8, label: function () { return T('envBar'); }, run: function () { goZone('bar'); }, off: function () { return S.zone === 'bar' && S.player.pose !== 'walk'; } },
      { id: 'window', x: TR3_ZONE.window.x, z: TR3_ZONE.window.z, y: 1.7, r: 1.9, label: function () { return T('envWindow'); }, run: function () { goZone('window'); }, off: function () { return S.zone === 'window' && S.player.pose !== 'walk'; } },
    ]);
    function updateLabels() {
      if (!view || !view.project) { return; }
      const p = S.player;
      const headX = p.pose === 'bed' ? p.x - 1.05 : p.x;
      const headY = p.pose === 'bed' ? 1.52 : (p.pose === 'sofa' ? 1.72 : (p.pose === 'bar' ? 1.95 : 2.02));
      const tp = view.project(headX, headY, p.z);
      if (tp) {
        tagEl.style.visibility = 'visible';
        tagEl.style.transform = 'translate3d(' + tp.x.toFixed(1) + 'px,' + tp.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
        const show = st.bub && S.time < st.bubUntil;
        if (show) {
          if (bubEl.textContent !== st.bub) bubEl.textContent = st.bub;
          const bp = view.project(headX, headY + (p.pose === 'bed' ? 0.62 : 0.34), p.z);
          const lim = Math.min(92, dims.w / 2);
          const bx = Math.max(lim, Math.min(dims.w - lim, bp ? bp.x : tp.x));
          bubEl.style.transform = 'translate3d(' + bx.toFixed(1) + 'px,' + ((bp ? bp.y : tp.y - 30)).toFixed(1) + 'px,0) translate(-50%,-100%)';
          if (!bubEl.classList.contains('on')) bubEl.classList.add('on');
        } else if (bubEl.classList.contains('on')) bubEl.classList.remove('on');
      }
    }

    function loop(now) {
      if (!alive) return;
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
      lastNow = now;
      if (document.visibilityState === 'hidden') return;
      if (!active || !visible || paused) return;
      S.time += dt; S.dt = dt; st.t = S.time;
      step(dt);
      gsStep(dt);
      if (view) { try { view.render(dt); } catch (_) {} }
      updateLabels();
      try { poi.update(S.player.x, S.player.z, view); } catch (_) {}
      const sec = Math.floor(st.liveAt / 1000);
      if (sec !== lastSec) {
        lastSec = sec;
        if (liveTxtEl) liveTxtEl.textContent = '● LIVE · ' + (st.liveAt ? kstHMS(st.liveAt) : '--:--:--');
        if (st.bub && S.time >= st.bubUntil) st.bub = '';
      }
    }

    loadThreeOnce().then((T3) => {
      if (!alive) return;
      if (T3 && webglOk()) { try { view = createTrading3DView(T3, cv, S); } catch (err) { view = null; } }
      if (!view) { try { view = createTrading2DView(cv, S); } catch (_) { view = null; } }
      if (!view) { if (loadEl) { loadEl.textContent = T('tr3Fail'); loadEl.classList.remove('off'); } return; }
      if (loadEl) loadEl.classList.add('off');
      resize();
      try { if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(() => resize()); ro.observe(stageEl); } } catch (_) {}
      try {
        if (typeof IntersectionObserver !== 'undefined') {
          io = new IntersectionObserver((es) => { visible = !!(es[0] && es[0].isIntersecting); if (visible) resize(); }, { threshold: 0.02 });
          io.observe(stageEl);
        }
      } catch (_) {}
      window.addEventListener('resize', resize);
      window.addEventListener('orientationchange', resize);
      pushRows();
      try { if (view.setSex) view.setSex(spSex()); } catch (_) {}
      lastNow = performance.now();
      raf = requestAnimationFrame(loop);
    });

    /* 📷 캡처 — renderer.render 동기 호출로 검은 화면 없이 1080px 다크&골드 카드 */
    function capture() {
      if (!view) { toast(T('tr3Fail')); return null; }
      let snap = null;
      try { snap = view.snap ? view.snap() : null; } catch (_) { snap = null; }
      if (!snap || !snap.width || !snap.height) { toast(T('capFail')); return null; }
      const top = st.rows.slice(0, 3).map((r) => r.name + ' ' + spPriceText(r) + (isNum(r.pc) ? ' ' + (r.pc > 0 ? '+' : '') + fmt(r.pc, 2) + '%' : '')).join(' · ');
      let out = null;
      try {
        out = spaceCardCanvas(snap, {
          title: '🖥️ ' + T('spTradingTtl'), badge: T('spCapBadge'),
          lines: [T(st.mode === 'coin' ? 'trCoin' : 'trStock') + ' · ' + T('trNote'), top],
          foot: T('trCapFoot'),
          name: 'market-live-trading-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png',
          text: '🖥️ ' + T('spTradingTtl') + '\n' + top + '\n— https://chartlive.github.io/',
        });
      } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return null; }
      openWidgetCap(out.cv, out.name, out.text);
      return out;
    }

    const rig = {
      resize() { try { resize(); } catch (_) {} },
      pause(p2) { paused = !!p2; if (!paused) { lastNow = performance.now(); try { resize(); } catch (_) {} } },
      S: { get paused() { return paused; } },
      snap() { return view ? view.snap() : null; },
      destroy() { try { if (view && view.dispose) view.dispose(); } catch (_) {} },
    };

    const api = {
      el: host, st, rig,
      getState() {
        const p = S.player;
        return {
          ready: !!view, mode: view ? view.mode : 'none', market: st.mode, three: !!(view && view.mode === 'webgl'),
          loaded: st.loaded, loading: st.loading, liveAt: st.liveAt, liveN: st.liveN,
          rows: st.rows.map((r) => ({ key: r.key, name: r.name, p: r.p, pc: r.pc, n: (r.series || []).length, last: (r.series || []).length ? r.series[r.series.length - 1] : null })),
          zone: S.zone, camGoal: S.camGoal, pose: p.pose, act: st.act, theme: st.theme, themeK: Math.round(S.themeK * 100) / 100,
          tvOn: S.tvOn, tvCh: S.tvCh, tvPower: st.tvOn, sleep: st.sleepOn, sit: st.sit,
          bub: st.bub, bubOn: !!(st.bub && S.time < st.bubUntil),
          player: { x: Math.round(p.x * 100) / 100, z: Math.round(p.z * 100) / 100, dir: Math.round(p.dir * 100) / 100, pose: p.pose, cup: p.cup, moving: !!p.moving, walking: !!(p.path && p.path.length) },
          dim: Math.round(S.dimK * 100) / 100, flash: Math.round(S.flash * 100) / 100,
          sex: spSex(), cam: view && view.camInfo ? view.camInfo() : null,
          buf: view ? view.mode : 'none', dbg: view && view.dbg ? view.dbg() : null, mon: view && view.monSig ? view.monSig() : null,
          trophy: S.trophy || 0,
          guess: { on: !!GS.on, phase: GS.phase, pick: GS.pick, dir: GS.dir, streak: GS.streak, result: GS.result, startP: GS.startP, curP: GS.curP, n: GS.hist.length, msg: gsMsg ? gsMsg.textContent : '' },
          cam: (view && view.camState) ? view.camState() : null, poi: poi.active, style: avLoadStyle(),
        };
      },
      openGuess() { gsOpen(); },
      closeGuess() { gsClose(); },
      guessPick(d) { gsPick(d); },
      guessSetCur(v) { if (GS.phase === 'run') GS.curP = Number(v) || GS.curP; },
      guessFinishNow() { if (GS.phase === 'run') gsFinish(); },
      guessState() { return { on: GS.on, phase: GS.phase, pick: GS.pick, dir: GS.dir, streak: GS.streak, result: GS.result, trophy: st.trophy || 0 }; },
      setWeather(mode) { S.weather = mode || 'clear'; },
      setStyle(st) { try { if (view && view.setStyle) view.setStyle(st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { try { return (view && view.avatarInfo) ? view.avatarInfo() : null; } catch (_) { return null; } },
      camZoom(f) { try { if (view && view.camZoom) view.camZoom(f); } catch (_) {} },
      camReset() { try { if (view && view.camReset) view.camReset(); } catch (_) {} },
      getCam() { return (view && view.camState) ? view.camState() : null; },
      getPoi() { return poi.active; },
      resize() { try { resize(); } catch (_) {} },
      activate() {
        active = true; paused = false;
        if (!st.loaded && !st.loading) load(st.mode);
        try { resize(); } catch (_) {}
        try {
          if (!tmr) tmr = setInterval(() => {
            if (!alive || document.hidden || paused) return;
            if (!st.loaded) { if (!st.loading) load(st.mode); return; }
            refreshQuotes();
          }, SP_LIVE_MS);
        } catch (_) {}
      },
      deactivate() { active = false; paused = true; },
      setSex(sex) { try { if (view && view.setSex) view.setSex(sex); } catch (_) {} },
      qa(o) { try { if (view && view.qa) view.qa(o); } catch (_) {} },
      refresh() {
        syncChip();
        modeBtns.forEach((b) => { b.textContent = T(b.getAttribute('data-mode') === 'coin' ? 'trCoin' : 'trStock'); });
        themeBtns.forEach((b) => { const on = b.getAttribute('data-tr3theme') === st.theme; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); const sp = b.querySelector('span'); if (sp) sp.textContent = T(b.getAttribute('data-tr3theme') === 'day' ? 'tr3Day' : 'tr3Night'); });
        const ctxKeys = { buy: 'tr3Buy', sell: 'tr3Sell', ramen: 'tr3Ramen', coffee: 'tr3Coffee', tvstock: 'trModeStock', tvcoin: 'trModeCoin', bramen: 'tr3BarRamen', besp: 'tr3BarEsp', bbeer: 'tr3BarBeer', stand: 'tr3Stand' };
        ctxBtns.forEach((b) => {
          const k = b.getAttribute('data-act'); const sp = b.querySelector('span'); if (!sp) return;
          if (k === 'tvpow') sp.textContent = T(S.tvOn ? 'tr3TvOff' : 'tr3TvOn');
          else if (ctxKeys[k]) sp.textContent = T(ctxKeys[k]);
        });
        if (hintEl) hintEl.textContent = T('tr3Hint');
        if (loadEl) loadEl.textContent = T('tr3Loading');
        if (gsOpenBtn) { const sp3 = gsOpenBtn.querySelector('span'); if (sp3) sp3.textContent = T('tr3Guess'); }
        if (gsUp) gsUp.textContent = T('tr3GuessUp');
        if (gsDown) gsDown.textContent = T('tr3GuessDown');
        if (gsAgain) gsAgain.textContent = T('tr3GuessAgain');
        if (gsEl) { const t1 = gsEl.querySelector('.w480-guess-ttl'), t2 = gsEl.querySelector('.w480-guess-sub'); if (t1) t1.textContent = T('tr3GuessTtl'); if (t2) t2.textContent = T('tr3GuessSub'); }
        tagTxt.textContent = (o.getNick && o.getNick()) || T('chMe');
        if (st.bub) st.bub = '';
        syncCtx();
        try { resize(); } catch (_) {}
      },
      capture,
      destroy() {
        alive = false;
        try { cancelAnimationFrame(raf); } catch (_) {}
        try { if (ro) ro.disconnect(); } catch (_) {}
        try { if (io) io.disconnect(); } catch (_) {}
        try { clearInterval(tmr); } catch (_) {}
        window.removeEventListener('resize', resize);
        window.removeEventListener('orientationchange', resize);
        window.removeEventListener('keydown', k3Down); window.removeEventListener('keyup', k3Up);
        try { if (view && view.dispose) view.dispose(); } catch (_) {}
        try { host.innerHTML = ''; } catch (_) {}
      },
    };
    try { window.__ML_TRADING3D = api; } catch (_) {}
    return api;
  }

  /* ══════════════════════════════════════════════════════════════════
     🌉 한강 — 야경 · 다리 전광판 실시간 수온 · 라면 · 난간 서보기 반전
     ══════════════════════════════════════════════════════════════════ */
  function hgStars(st, w, h) {
    if (st.stars) return st.stars;
    st.stars = [];
    let seed = 20251219;
    const rnd = () => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
    for (let i = 0; i < 90; i++) st.stars.push({ x: rnd() * w, y: rnd() * h * 0.42, r: 0.4 + rnd() * 1.1, a: 0.25 + rnd() * 0.6, sp: 0.4 + rnd() * 1.6 });
    return st.stars;
  }
  function hgSkyline(g, x0, x1, baseY, seed, lit) {
    let s = seed;
    const rnd = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
    let x = x0;
    while (x < x1) {
      const bw = 10 + rnd() * 22, bh = 14 + rnd() * 52;
      g.fillStyle = 'rgba(10,16,32,.92)';
      g.fillRect(x, baseY - bh, bw, bh);
      if (lit) {
        for (let i = 0; i < 6; i++) {
          if (rnd() > 0.55) continue;
          g.fillStyle = rnd() > 0.24 ? 'rgba(255,220,150,.85)' : 'rgba(165,205,255,.7)';
          g.fillRect(x + 2 + (i % 3) * (bw / 3), baseY - bh + 4 + Math.floor(i / 3) * 7, Math.max(1, bw / 6), 2.4);
        }
      }
      x += bw + 2 + rnd() * 4;
    }
  }
  function drawHangang(g, S, st) {
    const w = S.w, h = S.h, t = S.t;
    const u = Math.min(w / 360, h / 270) * 56;   /* 디자인 단위(≈56) — 모든 크기가 이 단위의 배수 */
    /* 밤하늘 */
    const sky = g.createLinearGradient(0, 0, 0, h * 0.56);
    sky.addColorStop(0, '#050a1c'); sky.addColorStop(0.55, '#0d1a3a'); sky.addColorStop(1, '#26375e');
    g.fillStyle = sky; g.fillRect(0, 0, w, h * 0.56);
    /* 별 */
    hgStars(st, w, h).forEach((s2) => {
      const tw = 0.55 + 0.45 * Math.sin(t * s2.sp + s2.x);
      g.fillStyle = 'rgba(230,240,255,' + (s2.a * tw).toFixed(3) + ')';
      g.beginPath(); g.arc(s2.x, s2.y, s2.r, 0, Math.PI * 2); g.fill();
    });
    /* 달 */
    const mx = w * 0.83, my = h * 0.13, mr = u * 0.34;
    const mg = g.createRadialGradient(mx, my, mr * 0.2, mx, my, mr * 3.4);
    mg.addColorStop(0, 'rgba(255,246,214,.42)'); mg.addColorStop(1, 'rgba(255,240,190,0)');
    g.fillStyle = mg; g.beginPath(); g.arc(mx, my, mr * 3.4, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#fff6d8'; g.beginPath(); g.arc(mx, my, mr, 0, Math.PI * 2); g.fill();
    g.fillStyle = 'rgba(240,228,190,.55)';
    g.beginPath(); g.arc(mx - mr * 0.3, my - mr * 0.2, mr * 0.16, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(mx + mr * 0.25, my + mr * 0.3, mr * 0.11, 0, Math.PI * 2); g.fill();
    /* 구름 */
    g.save(); g.globalAlpha = 0.14; g.fillStyle = '#9fb6e0';
    for (let i = 0; i < 3; i++) {
      const cxx = ((t * 4 + i * w * 0.45) % (w * 1.4)) - w * 0.2;
      g.beginPath(); g.ellipse(cxx, h * (0.10 + i * 0.06), w * 0.16, h * 0.016, 0, 0, Math.PI * 2); g.fill();
    }
    g.restore();
    /* 도시 스카이라인 (양쪽) */
    hgSkyline(g, 0, w * 0.30, h * 0.55, 7, true);
    hgSkyline(g, w * 0.70, w, h * 0.55, 31, true);
    hgSkyline(g, 0, w, h * 0.50, 91, false);
    /* 다리 */
    const dy = h * 0.40;
    const dkg = g.createLinearGradient(0, dy, 0, dy + h * 0.05);
    dkg.addColorStop(0, '#4a5c85'); dkg.addColorStop(0.35, '#33415f'); dkg.addColorStop(1, '#1e2740');
    g.fillStyle = dkg; g.fillRect(0, dy, w, h * 0.05);
    g.fillStyle = '#6b80ad'; g.fillRect(0, dy, w, Math.max(1, u * 0.018));
    /* 아치 */
    g.strokeStyle = 'rgba(150,185,240,.75)'; g.lineWidth = Math.max(1.2, u * 0.035);
    for (let i = 0; i < 3; i++) {
      const ax = w * (0.06 + i * 0.33), aw = w * 0.27;
      g.beginPath(); g.moveTo(ax, dy + h * 0.035); g.quadraticCurveTo(ax + aw / 2, dy - h * 0.055, ax + aw, dy + h * 0.035); g.stroke();
    }
    /* 교각 */
    g.fillStyle = 'rgba(34,44,68,.95)';
    [0.12, 0.45, 0.78].forEach((fx) => { g.fillRect(w * fx, dy + h * 0.03, Math.max(2, u * 0.035), h * 0.12); });
    /* 케이블 + 조명 */
    g.strokeStyle = 'rgba(180,205,245,.28)'; g.lineWidth = 1;
    for (let i = 0; i <= 12; i++) {
      const cx2 = w * (i / 12);
      g.beginPath(); g.moveTo(cx2, dy); g.lineTo(w * 0.45, dy - h * 0.09); g.stroke();
    }
    for (let i = 0; i < 16; i++) {
      const lx = w * (0.03 + i * 0.06);
      const a = 0.65 + 0.35 * Math.sin(t * 2 + i);
      g.fillStyle = 'rgba(255,226,160,' + (0.85 * a).toFixed(3) + ')';
      g.beginPath(); g.arc(lx, dy + h * 0.018, Math.max(0.8, u * 0.014), 0, Math.PI * 2); g.fill();
    }
    /* 전광판 — 실시간 한강 수온 */
    const bw = w * 0.50, bh = h * 0.135, bx = w * 0.5 - bw / 2, by = dy - h * 0.195;
    g.fillStyle = '#0a0d14'; spRound(g, bx, by, bw, bh, u * 0.025); g.fill();
    g.strokeStyle = 'rgba(255,214,120,.55)'; g.lineWidth = Math.max(1, u * 0.02); g.stroke();
    const pulse = st.tempPulseT > 0 ? Math.min(1, st.tempPulseT) : 0;
    g.save(); g.globalCompositeOperation = 'lighter';
    const bg2 = g.createLinearGradient(bx, by, bx, by + bh);
    bg2.addColorStop(0, 'rgba(255,190,90,' + (0.10 + 0.2 * pulse).toFixed(3) + ')');
    bg2.addColorStop(1, 'rgba(255,190,90,0.02)');
    g.fillStyle = bg2; spRound(g, bx + 1, by + 1, bw - 2, bh - 2, u * 0.02); g.fill();
    g.restore();
    g.fillStyle = 'rgba(255,90,90,' + (0.55 + 0.45 * Math.sin(t * 3)).toFixed(3) + ')';
    g.beginPath(); g.arc(bx + u * 0.09, by + u * 0.10, Math.max(1.4, u * 0.035), 0, Math.PI * 2); g.fill();
    g.fillStyle = '#ffd98a'; g.font = '800 ' + (u * 0.15).toFixed(1) + 'px ' + FONT;
    g.fillText('LIVE · ' + T('hgBillboard'), bx + u * 0.17, by + u * 0.16);
    const tempTxt = isNum(st.temp) ? (st.temp.toFixed(1) + '℃') : '—';
    g.fillStyle = '#fff2c8'; g.font = '900 ' + Math.min(bh * 0.60, u * 0.44).toFixed(1) + 'px ' + FONT;
    g.fillText(tempTxt, bx + u * 0.12, by + bh - u * 0.10);
    if (st.tempWhere) {
      g.fillStyle = 'rgba(240,220,180,.72)'; g.font = '700 ' + (u * 0.13).toFixed(1) + 'px ' + FONT;
      g.fillText(String(st.tempWhere).slice(0, 22), bx + bw * 0.46, by + bh - u * 0.10);
    }
    /* 강물 */
    const wy = h * 0.53;
    const wg2 = g.createLinearGradient(0, wy, 0, h);
    wg2.addColorStop(0, '#1a3055'); wg2.addColorStop(0.5, '#101d38'); wg2.addColorStop(1, '#080f1e');
    g.fillStyle = wg2; g.fillRect(0, wy, w, h - wy);
    /* 지평선 도시 불빛 띠 */
    const hb = g.createLinearGradient(0, wy - h * 0.02, 0, wy + h * 0.03);
    hb.addColorStop(0, 'rgba(255,196,120,0)'); hb.addColorStop(0.5, 'rgba(255,196,120,.16)'); hb.addColorStop(1, 'rgba(255,196,120,0)');
    g.fillStyle = hb; g.fillRect(0, wy - h * 0.02, w, h * 0.05);
    /* 물결 반사 */
    g.save(); g.globalCompositeOperation = 'lighter';
    for (let i = 0; i < 54; i++) {
      const yy = wy + (i / 54) * (h - wy - h * 0.10);
      const dep = (yy - wy) / (h - wy);
      const xx = (Math.sin(t * 0.5 + i * 1.7) * 0.5 + 0.5) * w;
      const ww2 = w * (0.03 + (i % 7) * 0.012);
      const al = (0.07 + 0.13 * (i % 3) / 3) * (1 - dep * 0.5);
      const hue = i % 5 === 0 ? '255,214,140' : (i % 7 === 0 ? '255,150,120' : '150,190,255');
      g.fillStyle = 'rgba(' + hue + ',' + al.toFixed(3) + ')';
      g.fillRect(xx - ww2 / 2, yy, ww2, Math.max(0.8, u * 0.012));
    }
    /* 다리 조명 반사 */
    for (let i = 0; i < 9; i++) {
      const lx = w * (0.05 + i * 0.105) + Math.sin(t * 0.6 + i) * u * 0.05;
      const len = h * (0.12 + (i % 3) * 0.03);
      const rg2 = g.createLinearGradient(lx, wy, lx, wy + len);
      rg2.addColorStop(0, 'rgba(255,214,140,.13)'); rg2.addColorStop(0.5, 'rgba(255,214,140,.05)'); rg2.addColorStop(1, 'rgba(255,214,140,0)');
      g.fillStyle = rg2;
      g.beginPath(); g.ellipse(lx, wy + len * 0.4, u * 0.09, len * 0.55, 0, 0, Math.PI * 2); g.fill();
    }
    g.restore();
    /* 강변 길 */
    const py = h * 0.86;
    const pg = g.createLinearGradient(0, py, 0, h);
    pg.addColorStop(0, '#1b2130'); pg.addColorStop(1, '#0d1019');
    g.fillStyle = pg; g.fillRect(0, py, w, h - py);
    g.strokeStyle = 'rgba(120,140,180,.18)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(0, py); g.lineTo(w, py); g.stroke();
    /* 난간 */
    g.strokeStyle = 'rgba(170,195,235,.5)'; g.lineWidth = Math.max(1.2, u * 0.026);
    g.beginPath(); g.moveTo(0, py - h * 0.055); g.lineTo(w, py - h * 0.055); g.stroke();
    for (let i = 0; i < 12; i++) {
      const px = w * (0.02 + i * 0.088);
      g.beginPath(); g.moveTo(px, py - h * 0.055); g.lineTo(px, py); g.stroke();
    }
    /* 돗자리 + 소품 */
    const matW = w * 0.34, matX = w * 0.5 - matW / 2, matY = py + h * 0.035;
    g.fillStyle = 'rgba(60,86,140,.5)';
    spRound(g, matX, matY, matW, h * 0.055, u * 0.02); g.fill();
    g.strokeStyle = 'rgba(150,190,250,.28)'; g.stroke();
    /* 라면 */
    if (st.ramenT > 0 || st.railOn) {
      const rx = matX + matW * 0.72, ry = matY - u * 0.02;
      g.fillStyle = '#efe8d6';
      g.beginPath(); g.moveTo(rx - u * 0.13, ry); g.lineTo(rx + u * 0.13, ry); g.lineTo(rx + u * 0.10, ry + u * 0.24); g.lineTo(rx - u * 0.10, ry + u * 0.24); g.closePath(); g.fill();
      g.fillStyle = '#c8452f'; g.fillRect(rx - u * 0.126, ry + u * 0.045, u * 0.252, u * 0.065);
      g.save(); g.globalCompositeOperation = 'lighter';
      for (let s2 = 0; s2 < 3; s2++) {
        g.strokeStyle = 'rgba(255,255,255,' + (0.13 - s2 * 0.03).toFixed(3) + ')';
        g.lineWidth = Math.max(1, u * 0.026);
        g.beginPath();
        for (let k = 0; k <= 10; k++) {
          const yy = ry - k * u * 0.06 - s2 * u * 0.09;
          const xx = rx + Math.sin(t * 1.7 + k * 0.7 + s2) * u * 0.035;
          if (k === 0) g.moveTo(xx, yy); else g.lineTo(xx, yy);
        }
        g.stroke();
      }
      g.restore();
    }
    /* 사람 */
    const walkT = st.railOn ? Math.min(1, (t - st.railT) / 0.9) : 0;
    const px = w * (0.44 + 0.07 * walkT);
    const pose = st.railOn ? (t - st.railT > 1.7 ? 'sit' : 'walk') : (st.act || 'stand');
    spAnt(g, px, py + h * 0.075, u * 0.72, { t, ph: 0.4, pose, outfit: spMeColor('#3b6fd8'), sex: spSex(), walking: pose === 'walk' });
    /* 멍때리기 … */
    if (st.act === 'stare' && !st.railOn) {
      for (let i = 0; i < 3; i++) {
        const k = (t * 0.5 + i * 0.5) % 1.6;
        g.globalAlpha = Math.max(0, 1 - k / 1.6) * 0.8;
        g.fillStyle = '#dbe8ff'; g.font = '800 ' + (u * (0.14 + k * 0.1)).toFixed(1) + 'px ' + FONT;
        g.fillText('·', px + u * 0.4 + k * u * 0.35, py - u * 1.9 - k * u * 0.7);
      }
      g.globalAlpha = 1;
    }
    /* 양전 응원 */
    if (st.act === 'cheer' && !st.railOn) {
      g.save(); g.globalCompositeOperation = 'lighter';
      for (let i = 0; i < 8; i++) {
        const k = (t * 0.7 + i * 0.25) % 1.4;
        const ax = w * (0.2 + i * 0.09);
        const ay = py - k * h * 0.4;
        g.fillStyle = 'rgba(120,240,170,' + Math.max(0, 0.7 - k * 0.5).toFixed(3) + ')';
        g.beginPath();
        g.moveTo(ax, ay - u * 0.10); g.lineTo(ax - u * 0.07, ay); g.lineTo(ax + u * 0.07, ay);
        g.closePath(); g.fill();
      }
      g.restore();
    }
    /* 난간 서보기 — 천사 + 동자승 반전 */
    if (st.railOn) {
      const rr = t - st.railT;
      const ease = (v) => 1 - Math.pow(1 - clamp(v, 0, 1), 3);
      const inA = ease((rr - 0.55) / 0.7), inM = ease((rr - 0.55) / 0.7);
      const ax = px / w - 0.205, mx2 = px / w + 0.175;
      if (inA > 0) spAngel(g, w * (-0.25 + (ax + 0.25) * inA), py + h * 0.015, u * 0.58, { t });
      if (inM > 0) spMonk(g, w * (1.25 - (1.25 - mx2) * inM), py + h * 0.085, u * 0.62, { t });
      /* 안전매트 */
      if (rr > 1.0) {
        const mk = ease((rr - 1.0) / 0.4);
        g.save();
        g.globalAlpha = mk;
        const mg2 = g.createLinearGradient(0, matY, 0, matY + h * 0.10);
        mg2.addColorStop(0, '#ffe27a'); mg2.addColorStop(1, '#d9a422');
        g.fillStyle = mg2;
        spRound(g, matX - matW * 0.16, matY + h * 0.035 * (1 - mk) + h * 0.012, matW * 1.32, h * 0.075, u * 0.10); g.fill();
        g.strokeStyle = 'rgba(120,80,10,.55)'; g.lineWidth = Math.max(1, u * 0.02);
        spRound(g, matX - matW * 0.16, matY + h * 0.035 * (1 - mk) + h * 0.012, matW * 1.32, h * 0.075, u * 0.10); g.stroke();
        g.strokeStyle = 'rgba(255,255,255,.45)'; g.lineWidth = Math.max(1, u * 0.02);
        for (let i = 1; i < 3; i++) {
          g.beginPath();
          g.moveTo(matX - matW * 0.14, matY + h * 0.012 + h * 0.025 * i);
          g.lineTo(matX + matW * 1.14, matY + h * 0.012 + h * 0.025 * i);
          g.stroke();
        }
        g.restore();
      }
      if (rr > 1.25) spBubble(g, px, py - u * 1.85, T('rgSay'), { size: Math.max(9, u * 0.16), maxW: w * 0.46, w, line: 'rgba(255,170,120,.9)' });
      /* 안전 안내 칩 */
      if (rr > 1.0) {
        g.font = '800 ' + (u * 0.14).toFixed(1) + 'px ' + FONT;
        const tag = '🛟 ' + T('hgNet') + ' · ' + T('hgAngel') + ' + ' + T('hgMonk');
        const tw2 = Math.min(w * 0.92, g.measureText(tag).width + u * 0.22);
        spRound(g, w * 0.035, h * 0.04, tw2, u * 0.30, u * 0.10);
        g.fillStyle = 'rgba(10,14,22,.78)'; g.fill();
        g.strokeStyle = 'rgba(120,240,180,.5)'; g.lineWidth = 1; g.stroke();
        g.fillStyle = '#c8ffe4'; g.fillText(tag, w * 0.035 + u * 0.11, h * 0.04 + u * 0.215);
      }
    }
    spVignette(g, w, h, 0.44);
    /* 수온 칩 */
    if (!st.railOn) {
      g.font = '800 ' + (u * 0.16).toFixed(1) + 'px ' + FONT;
      const tag = '🌡 ' + (isNum(st.temp) ? st.temp.toFixed(1) + '℃' : '—');
      const tw2 = g.measureText(tag).width + u * 0.22;
      spRound(g, w * 0.035, h * 0.04, tw2, u * 0.30, u * 0.10);
      g.fillStyle = 'rgba(8,12,22,.7)'; g.fill();
      g.strokeStyle = 'rgba(150,190,255,.4)'; g.lineWidth = 1; g.stroke();
      g.fillStyle = '#d8e8ff'; g.fillText(tag, w * 0.035 + u * 0.11, h * 0.04 + u * 0.215);
    }
    /* 말풍선 */
    if (st.bub && t < st.bubUntil && !st.railOn) spBubble(g, px, py - u * 1.95, st.bub, { size: Math.max(9, u * 0.17), maxW: w * 0.44, w });
    if (st.drink && st.act === 'drink') {
      /* 손에 든 병 */
      g.fillStyle = st.drink.col;
      spRound(g, px + u * 0.42, py - u * 1.30, u * 0.16, u * 0.40, u * 0.04); g.fill();
      g.fillStyle = '#e8e2d2'; g.fillRect(px + u * 0.445, py - u * 1.40, u * 0.11, u * 0.11);
    }
  }
  /* ══════════════════════════════════════════════════════════════════
     🌉 한강 — v4.9.6 · Three.js 3D 한강 (밤하늘 달·별 · 살아 움직이는 3D 물결·물빛 반사 ·
     다리 아치·난간·가로등 불빛 · 다리 위 3D 전광판(실시간 한강 수온 CanvasTexture) · 벤치/라면 테이블)
     + 조이스틱/WASD 산책 · NPC 3명 · 6액션(라면·물 온도·멍때리기·양전·한잔·난간 서보기 반전 3D 천사/동자승)
     + WebGL 불가 시 기존 2D 폴백(drawHangang) 유지
     ══════════════════════════════════════════════════════════════════ */
  const HG_BOUNDS = { xMin: -6.8, xMax: 6.8, zMin: -0.5, zMax: 3.5 };
  const HG_START = { x: 0, z: 2.3, dir: Math.PI };
  const HG_RAIL_Z = -0.5;
  const HG_BENCH = { x: 4.4, z: 2.6 };
  const HG_TABLE = { x: -4.4, z: 2.5 };
  /* v4.9.7 · 한강 NPC — 이상한 닉네임 + 날것 말풍선 */
  const HG_NPC_DEFS = [
    { nick: '8282', outfit: 0x3f8f6e, sex: 'female', x: -3.4, z: -0.45, dir: Math.PI, state: 'rail' },
    { nick: '치킨값날림', outfit: 0xb85a2e, sex: 'male', x: 4.4, z: 2.62, dir: Math.PI, state: 'bench' },
    { nick: '졸리다', outfit: 0x8a58cf, sex: 'female', x: -1.5, z: 1.3, dir: Math.PI / 2, state: 'walk' },
  ];
  /* v4.9.7 · 한강 NPC 말풍선 — 라면·수온·야경 사이로 튀어나오는 찐 개미 한 마디 (한 번에 한 명만) */
  const HG_SHORT_SAY = [
    '아 본전 오면 진짜 판다', '한강 바람 맞으면 손실 잊힌다', '물 한번 더 타?', '모니터 끄면 수익임',
    '내일 상한가 꿈꿨다', '라면이나 먹자 ㅠ', '세력 뭐하냐 일 안하고', '물온도보다 내 계좌가 차갑다',
    '여기 들어가면 안 되는데', '아 손가락 묶어놔야지', '점심 제육 땡기네', '다리 전광판에 내 수익률 띄워줘',
    '고점에서 샀습니다', '치킨값 아깝다 진짜', '아까 팔걸', '외인들 밥 먹었어?',
    '적금 깨야 하나', '오늘도 멘탈 지켰다', '아 몰라 존버한다', '물온도 재러 왔습니다',
    '라면 사리 하나만 더', '기관들 도망갔냐', '내 계좌 좀 보시면 안 될까요', '여기 물 진짜 차갑네',
    '상한가 한 번만', '저놈들 또 파냐', '집중력 3초', '떡상 가즈아',
    '치킨 시킬까 말까', '오늘 저녁 삼겹살', '졸리다 집에가고싶다', '테스트',
  ];
  function hgCollides(x, z) {
    if (x < HG_BOUNDS.xMin || x > HG_BOUNDS.xMax || z < HG_BOUNDS.zMin || z > HG_BOUNDS.zMax) return true;
    if (Math.hypot(x - HG_TABLE.x, z - HG_TABLE.z) < 0.85) return true;
    if (x > 3.1 && x < 5.7 && z > 2.15 && z < 3.1) return true;   /* 벤치 */
    return false;
  }

  function createHangangView(THREE, canvas, W) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
    renderer.setClearColor(0x050a1c, 1);
    try { if (THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace; } catch (_) {}
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.25;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x050a1c);
    scene.fog = new THREE.FogExp2(0x0a142c, 0.0072);
    const camera = new THREE.PerspectiveCamera(54, 1.3, 0.1, 260);
    const D = { w: 320, h: 240 };

    const add = (geo, mat, x, y, z, rx, ry, rz) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z);
      if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz;
      scene.add(m); return m;
    };
    const B = (w, h, d) => new THREE.BoxGeometry(w, h, d);
    const C = (rt, rb, h, seg) => new THREE.CylinderGeometry(rt, rb, h, seg || 12);
    const SP = (r, a, b) => new THREE.SphereGeometry(r, a || 16, b || 12);
    const CN = (r, h, seg) => new THREE.ConeGeometry(r, h, seg || 8);
    const glowT = sp3GlowTex(THREE);

    let sd = 20251219;
    const srnd = () => { sd = (sd * 1103515245 + 12345) & 0x7fffffff; return sd / 0x7fffffff; };

    function hgDeckTex() {
      const tx = sp3Tex(THREE, 256, 256, (x) => {
        x.fillStyle = '#5e4228'; x.fillRect(0, 0, 256, 256);
        for (let i = 0; i < 8; i++) {
          const y = i * 32;
          x.fillStyle = i % 2 ? '#6a4a2e' : '#5a3e24'; x.fillRect(0, y, 256, 30);
          x.strokeStyle = 'rgba(20,10,4,.55)'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, y + 30); x.lineTo(256, y + 30); x.stroke();
          x.fillStyle = 'rgba(20,10,4,.5)'; x.fillRect((i * 83) % 256, y, 2, 30);
        }
      });
      tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.repeat.set(3, 1);
      return tx;
    }
    const M = {
      deck: new THREE.MeshStandardMaterial({ map: hgDeckTex(), color: 0xe0c8a8, roughness: 0.84, metalness: 0.04 }),
      deckDark: new THREE.MeshStandardMaterial({ color: 0x3a2816, roughness: 0.9 }),
      warn: new THREE.MeshStandardMaterial({ color: 0xd9b23a, roughness: 0.7, emissive: 0x3a2c08, emissiveIntensity: 0.5 }),
      rail: new THREE.MeshStandardMaterial({ color: 0x8fa4c8, metalness: 0.65, roughness: 0.35 }),
      steel: new THREE.MeshStandardMaterial({ color: 0x7d96d0, metalness: 0.65, roughness: 0.4, emissive: 0x223a66, emissiveIntensity: 0.5 }),
      wood: new THREE.MeshStandardMaterial({ color: 0x6a4a2e, roughness: 0.75 }),
      woodDark: new THREE.MeshStandardMaterial({ color: 0x3e2a18, roughness: 0.85 }),
      post: new THREE.MeshStandardMaterial({ color: 0x39445c, metalness: 0.55, roughness: 0.45 }),
      boardFrame: new THREE.MeshStandardMaterial({ color: 0x1a2236, roughness: 0.6, metalness: 0.4 }),
      bulb: new THREE.MeshBasicMaterial({ color: 0xffe2a0 }),
      archBulb: new THREE.MeshBasicMaterial({ color: 0xcfe2ff }),
      moon: new THREE.MeshBasicMaterial({ color: 0xfff6d8 }),
      cup: new THREE.MeshStandardMaterial({ color: 0xf2ead8, roughness: 0.7, emissive: 0x2a2620, emissiveIntensity: 0.3 }),
      cupBand: new THREE.MeshStandardMaterial({ color: 0xc8452f, roughness: 0.65 }),
      lid: new THREE.MeshStandardMaterial({ color: 0xe8e0cc, roughness: 0.5, metalness: 0.3 }),
      matY: new THREE.MeshStandardMaterial({ color: 0xffe27a, roughness: 0.7, emissive: 0x4a3608, emissiveIntensity: 0.45 }),
      matW: new THREE.MeshBasicMaterial({ color: 0xffffff }),
      arrow: new THREE.MeshBasicMaterial({ color: 0x66f0a0 }),
      dot: new THREE.MeshBasicMaterial({ color: 0xdbe8ff }),
      skin: new THREE.MeshStandardMaterial({ color: 0xffd7ae, roughness: 0.62 }),
      dark: new THREE.MeshStandardMaterial({ color: 0x2a1c12, roughness: 0.7 }),
    };

    /* ── 밤하늘 · 별 · 달 ── */
    const SN = 260;
    const sPos = new Float32Array(SN * 3);
    for (let i = 0; i < SN; i++) {
      sPos[i * 3] = (srnd() * 2 - 1) * 70; sPos[i * 3 + 1] = 5 + srnd() * 42; sPos[i * 3 + 2] = -92 + srnd() * 56;
    }
    const sGeo = new THREE.BufferGeometry(); sGeo.setAttribute('position', new THREE.BufferAttribute(sPos, 3));
    const sMat = new THREE.PointsMaterial({ color: 0xdfe9ff, size: 0.5, transparent: true, opacity: 0.85, depthWrite: false, sizeAttenuation: true });
    const stars = new THREE.Points(sGeo, sMat); stars.frustumCulled = false; scene.add(stars);

    const moon = new THREE.Mesh(SP(2.6, 24, 18), M.moon); moon.position.set(16, 17, -55); scene.add(moon);
    const moonGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0xfff0c0, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending });
    const moonGlow = new THREE.Sprite(moonGlowMat); moonGlow.scale.set(15, 15, 1); moonGlow.position.set(16, 17, -55); scene.add(moonGlow);
    [[-0.8, 0.6], [0.7, -0.5], [0.2, 1.1]].forEach(([dx, dy]) => {
      const cr = new THREE.Mesh(SP(0.42, 10, 8), new THREE.MeshBasicMaterial({ color: 0xe9dcc0 })); cr.position.set(16 + dx, 17 + dy, -52.6); scene.add(cr);
    });

    /* ── 도시 스카이라인 (원경) ── */
    function bldTex(seed) {
      return sp3Tex(THREE, 64, 128, (x) => {
        x.fillStyle = '#0a1226'; x.fillRect(0, 0, 64, 128);
        let s = seed * 7919 + 13;
        const rnd = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
        for (let r = 0; r < 12; r++) for (let c = 0; c < 5; c++) {
          if (rnd() < 0.52) { x.fillStyle = rnd() > 0.25 ? 'rgba(255,220,150,.9)' : 'rgba(165,205,255,.75)'; x.fillRect(4 + c * 12, 4 + r * 10, 7, 4); }
        }
      });
    }
    const bldMats = [bldTex(3), bldTex(7), bldTex(11)].map((t) => new THREE.MeshBasicMaterial({ map: t }));
    let bx = -36, bi = 0;
    while (bx < 36) {
      const bw = 2.4 + srnd() * 2.6, bh = 5 + srnd() * 10, bd = 2.2 + srnd() * 1.5;
      const bm = new THREE.Mesh(B(bw, bh, bd), bldMats[bi % 3]);
      bm.position.set(bx + bw / 2, bh / 2 - 1.8, -30 - srnd() * 6);
      scene.add(bm); bx += bw + 0.5 + srnd() * 1.4; bi++;
    }

    /* ══ v4.10.1 · 한강 3D 리마스터 — 남산타워 · 무지개 분수 대교 ══ */
    const namsan = new THREE.Group(); namsan.position.set(5.5, 0, -38); scene.add(namsan);
    const nHill = new THREE.Mesh(CN(7.5, 4.2, 18), new THREE.MeshStandardMaterial({ color: 0x14301f, roughness: 0.95 })); nHill.position.y = 0.4; namsan.add(nHill);
    const nShaft = new THREE.Mesh(C(0.55, 0.95, 10.5, 14), new THREE.MeshStandardMaterial({ color: 0xcfd8e8, roughness: 0.5, metalness: 0.2, emissive: 0x2a3550, emissiveIntensity: 0.6 })); nShaft.position.y = 7.2; namsan.add(nShaft);
    const nDeck1 = new THREE.Mesh(C(1.5, 1.3, 1.25, 16), new THREE.MeshStandardMaterial({ color: 0xbfe0e8, roughness: 0.4, emissive: 0x3a7a8a, emissiveIntensity: 0.8 })); nDeck1.position.y = 11.0; namsan.add(nDeck1);
    const nDeck2 = new THREE.Mesh(C(1.1, 1.3, 0.5, 16), new THREE.MeshStandardMaterial({ color: 0xdff4f8, roughness: 0.4, emissive: 0x5a9aac, emissiveIntensity: 0.8 })); nDeck2.position.y = 13.0; namsan.add(nDeck2);
    const nAnt = new THREE.Mesh(C(0.06, 0.12, 4.6, 8), new THREE.MeshStandardMaterial({ color: 0xd8e0ec, roughness: 0.5 })); nAnt.position.y = 16.0; namsan.add(nAnt);
    const nTip = new THREE.Mesh(SP(0.16, 8, 6), new THREE.MeshBasicMaterial({ color: 0xff5040 })); nTip.position.y = 18.4; namsan.add(nTip);
    const nTipGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0xff6a50, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending });
    const nTipGlow = new THREE.Sprite(nTipGlowMat); nTipGlow.scale.set(2.2, 2.2, 1); nTipGlow.position.y = 18.4; namsan.add(nTipGlow);
    const hgBridgeG = new THREE.Group(); scene.add(hgBridgeG);
    const brDeckMat = new THREE.MeshStandardMaterial({ color: 0x5d7099, roughness: 0.5, metalness: 0.3, emissive: 0x1c2a4a, emissiveIntensity: 0.7 });
    const brDeck = new THREE.Mesh(B(84, 0.75, 3.4), brDeckMat); brDeck.position.set(0, 2.35, -9.4); hgBridgeG.add(brDeck);
    const brRail1 = new THREE.Mesh(B(84, 0.16, 0.16), new THREE.MeshBasicMaterial({ color: 0xffe2a0 })); brRail1.position.set(0, 3.0, -7.75); hgBridgeG.add(brRail1);
    const brRail2 = new THREE.Mesh(B(84, 0.14, 0.16), new THREE.MeshBasicMaterial({ color: 0x9fd0ff })); brRail2.position.set(0, 3.0, -11.05); hgBridgeG.add(brRail2);
    [-30, -18, -6, 6, 18, 30].forEach((px) => { const pil = new THREE.Mesh(C(0.55, 0.75, 4.4, 12), new THREE.MeshStandardMaterial({ color: 0x48587a, roughness: 0.6, metalness: 0.2 })); pil.position.set(px, 0.1, -9.4); hgBridgeG.add(pil); });
    for (let i = 0; i < 26; i++) { const dl2 = new THREE.Mesh(SP(0.09, 6, 5), new THREE.MeshBasicMaterial({ color: i % 2 ? 0xffe0a0 : 0xa8d4ff })); dl2.position.set(-39 + i * 3.1, 3.14, -8.4 - (i % 2) * 0.4); hgBridgeG.add(dl2); }
    function rainbowJetTex() {
      return sp3Tex(THREE, 48, 128, (x) => {
        const g = x.createLinearGradient(0, 0, 0, 128);
        g.addColorStop(0, 'rgba(255,255,255,.15)'); g.addColorStop(0.35, 'rgba(255,255,255,.95)'); g.addColorStop(0.8, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
        x.fillStyle = g; x.fillRect(10, 0, 28, 128);
        x.globalCompositeOperation = 'destination-out';
        const e = x.createLinearGradient(0, 0, 48, 0); e.addColorStop(0, 'rgba(0,0,0,1)'); e.addColorStop(0.3, 'rgba(0,0,0,0)'); e.addColorStop(0.7, 'rgba(0,0,0,0)'); e.addColorStop(1, 'rgba(0,0,0,1)');
        x.fillStyle = e; x.fillRect(0, 0, 48, 128);
      });
    }
    const jetTex = rainbowJetTex();
    const JET_COLS = [0x63f0ff, 0x6fa8ff, 0x9a86ff, 0xd07cff, 0xff7ec8, 0xff8f86, 0xffb86a, 0xffe66e, 0x8cffa8];
    const jets = [];
    for (let i = 0; i < 9; i++) {
      const jx = -16 + i * 4;
      const jm = new THREE.MeshBasicMaterial({ map: jetTex, color: JET_COLS[i], transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
      const jet = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 7.6), jm);
      jet.position.set(jx, -0.2, -8.6); jet.rotation.x = -0.38; hgBridgeG.add(jet);
      const jgMat = new THREE.SpriteMaterial({ map: glowT, color: JET_COLS[i], transparent: true, opacity: 0.7, depthWrite: false, blending: THREE.AdditiveBlending });
      const jg = new THREE.Sprite(jgMat); jg.scale.set(2.6, 1.6, 1); jg.position.set(jx, -1.55, -6.4); hgBridgeG.add(jg);
      jets.push({ jet: jet, jm: jm, jgMat: jgMat, ph: i * 0.7, base: jet.rotation.x });
    }

    /* ── 3D 한강 물결 — 정점 파도 + 스크롤 물빛 텍스처 + 반짝이는 반사 포인트 ── */
    function waterTex() {
      const t = sp3Tex(THREE, 256, 256, (x) => {
        const g = x.createLinearGradient(0, 0, 0, 256);
        g.addColorStop(0, '#1b3a66'); g.addColorStop(0.5, '#10254a'); g.addColorStop(1, '#0a1730');
        x.fillStyle = g; x.fillRect(0, 0, 256, 256);
        for (let i = 0; i < 90; i++) {
          const yy = (i * 37) % 256, xx = (i * 91) % 256, ww = 16 + (i % 5) * 12;
          x.fillStyle = i % 6 === 0 ? 'rgba(255,214,140,.35)' : (i % 4 === 0 ? 'rgba(255,150,120,.22)' : 'rgba(150,195,255,.30)');
          x.fillRect(xx, yy, ww, 2 + (i % 3));
        }
      });
      t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(4, 3);
      return t;
    }
    const wTex = waterTex();
    const wGeo = new THREE.PlaneGeometry(90, 44, 36, 16);
    const wBase = Float32Array.from(wGeo.attributes.position.array);
    const wMat = new THREE.MeshStandardMaterial({ map: wTex, color: 0xc4dcff, roughness: 0.22, metalness: 0.45, emissive: 0x1e4a86, emissiveIntensity: 1.15 });
    const water = new THREE.Mesh(wGeo, wMat);
    water.rotation.x = -Math.PI / 2; water.position.set(0, -1.8, -17); scene.add(water);

    function mkSparkles(n, color, y0, seed) {
      const geo = new THREE.BufferGeometry(); const pos = new Float32Array(n * 3); const base = [];
      let s = seed;
      const rnd = () => { s = (s * 1103515245 + 12345) & 0x7fffffff; return s / 0x7fffffff; };
      for (let i = 0; i < n; i++) {
        const b = { x: (rnd() * 2 - 1) * 24, z: -2.5 - rnd() * 22, y: y0, ph: rnd() * 6.28, sp: 0.5 + rnd() * 1.4 };
        base.push(b); pos[i * 3] = b.x; pos[i * 3 + 1] = b.y; pos[i * 3 + 2] = b.z;
      }
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      const mat = new THREE.PointsMaterial({ map: glowT, color, size: 0.8, transparent: true, opacity: 0.9, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
      const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; scene.add(pts);
      return { pts, geo, pos, base, mat };
    }
    const sparkCool = mkSparkles(56, 0xbfd8ff, -1.72, 77);
    const sparkWarm = mkSparkles(26, 0xffd28a, -1.70, 31);

    /* ── 다리 산책로(데크) · 난간 · 아치 · 가로등 ── */
    add(B(16.4, 0.3, 5.6), M.deck, 0, -0.15, 1.75);
    add(B(16.4, 0.06, 0.18), M.warn, 0, 0.005, -0.82);
    for (let i = 0; i <= 12; i++) {
      const px = -7.2 + i * 1.2;
      add(B(0.08, 1.0, 0.08), M.rail, px, 0.5, -0.95);
      if (i % 2 === 0) add(SP(0.07, 8, 6), M.bulb, px, 1.06, -0.95);
    }
    add(B(15.2, 0.075, 0.1), M.rail, 0, 1.0, -0.95);
    add(B(15.2, 0.05, 0.06), M.rail, 0, 0.55, -0.95);
    add(B(15.2, 0.26, 0.16), M.deckDark, 0, 0.13, -0.95);

    const archG = new THREE.TorusGeometry(3.0, 0.14, 8, 36, Math.PI);
    [-6, 0, 6].forEach((cx) => {
      const a = new THREE.Mesh(archG, M.steel); a.position.set(cx, 0.15, -1.22); scene.add(a);
      for (let i = 1; i < 8; i++) {
        const ang = (i / 8) * Math.PI;
        add(SP(0.075, 8, 6), M.archBulb, cx + Math.cos(ang) * 3.0, 0.15 + Math.sin(ang) * 3.0, -1.16);
      }
    });
    [-6, -2, 2, 6].forEach((lx, i) => {
      add(C(0.07, 0.09, 3.5, 8), M.post, lx, 1.75, 3.75);
      add(B(0.9, 0.07, 0.07), M.post, lx - 0.35, 3.5, 3.55, 0, 0, 0.12);
      add(SP(0.16, 10, 8), M.bulb, lx - 0.72, 3.44, 3.36);
      const gm = new THREE.SpriteMaterial({ map: glowT, color: 0xffd9a0, transparent: true, opacity: 0.6, depthWrite: false, blending: THREE.AdditiveBlending });
      const gs = new THREE.Sprite(gm); gs.scale.set(2.6, 2.6, 1); gs.position.set(lx - 0.72, 3.44, 3.36); scene.add(gs);
      if (i === 1 || i === 2) { const pl = new THREE.PointLight(0xffd9a0, 12, 13, 2); pl.position.set(lx - 0.5, 3.2, 3.2); scene.add(pl); }
    });

    /* ── 다리 위 3D 전광판 — CanvasTexture 실시간 한강 수온 ── */
    const boardCanvas = document.createElement('canvas'); boardCanvas.width = 640; boardCanvas.height = 160;
    const boardCtx = boardCanvas.getContext('2d');
    const boardTex = new THREE.CanvasTexture(boardCanvas);
    try { if (THREE.SRGBColorSpace) boardTex.colorSpace = THREE.SRGBColorSpace; } catch (_) {}
    const boardMat = new THREE.MeshBasicMaterial({ map: boardTex, side: THREE.DoubleSide });
    const board = new THREE.Mesh(new THREE.PlaneGeometry(5.8, 1.45), boardMat); board.position.set(0, 4.45, -1.3); scene.add(board);
    add(B(6.0, 1.65, 0.14), M.boardFrame, 0, 4.45, -1.42);
    [-2.1, 2.1].forEach((x) => add(B(0.14, 4.5, 0.14), M.steel, x, 2.25, -1.42));
    let boardSig = '';
    function drawBoard(pulse) {
      const x = boardCtx, w = 640, h = 160;
      x.clearRect(0, 0, w, h);
      x.fillStyle = '#0a0d14'; x.fillRect(0, 0, w, h);
      x.strokeStyle = 'rgba(255,214,120,' + (0.55 + 0.4 * pulse).toFixed(3) + ')'; x.lineWidth = 6; x.strokeRect(3, 3, w - 6, h - 6);
      if (pulse > 0.01) { x.fillStyle = 'rgba(255,196,90,' + (0.3 * pulse).toFixed(3) + ')'; x.fillRect(4, 4, w - 8, h - 8); }
      x.fillStyle = 'rgba(255,90,90,' + (0.55 + 0.45 * Math.sin(W.time * 3)).toFixed(3) + ')';
      x.beginPath(); x.arc(34, 38, 9, 0, Math.PI * 2); x.fill();
      x.fillStyle = '#ffd98a'; x.font = '800 26px ' + FONT; x.textAlign = 'left'; x.textBaseline = 'middle';
      x.fillText('LIVE · ' + T('hgBillboard'), 54, 40);
      const tempTxt = isNum(W.temp) ? (W.temp.toFixed(1) + '℃') : '—';
      x.fillStyle = '#fff2c8'; x.font = '900 88px ' + FONT; x.textBaseline = 'alphabetic';
      x.fillText(tempTxt, 28, 138);
      if (W.tempWhere) {
        x.fillStyle = 'rgba(240,220,180,.78)'; x.font = '700 24px ' + FONT; x.textAlign = 'right';
        x.fillText(String(W.tempWhere).slice(0, 24), w - 22, 128);
      }
      x.textAlign = 'left'; x.textBaseline = 'alphabetic';
      boardTex.needsUpdate = true;
    }

    /* ── 벤치 · 라면 테이블 ── */
    const bench = new THREE.Group(); bench.position.set(HG_BENCH.x, 0, HG_BENCH.z); scene.add(bench);
    const bSeat = new THREE.Mesh(B(2.0, 0.12, 0.6), M.wood); bSeat.position.y = 0.52; bench.add(bSeat);
    const bBack = new THREE.Mesh(B(2.0, 0.55, 0.1), M.wood); bBack.position.set(0, 0.86, 0.3); bench.add(bBack);
    [-0.85, 0.85].forEach((dx) => { const leg = new THREE.Mesh(B(0.1, 0.5, 0.55), M.woodDark); leg.position.set(dx, 0.25, 0); bench.add(leg); });
    const table = new THREE.Group(); table.position.set(HG_TABLE.x, 0, HG_TABLE.z); scene.add(table);
    const tTop = new THREE.Mesh(C(0.58, 0.58, 0.06, 20), M.wood); tTop.position.y = 0.78; table.add(tTop);
    const tLeg = new THREE.Mesh(C(0.06, 0.08, 0.76, 10), M.woodDark); tLeg.position.y = 0.39; table.add(tLeg);
    const tBase = new THREE.Mesh(C(0.3, 0.34, 0.05, 16), M.woodDark); tBase.position.y = 0.025; table.add(tBase);
    const tCup = new THREE.Mesh(C(0.13, 0.1, 0.24, 12), M.cup); tCup.position.set(0.15, 0.93, 0.05); table.add(tCup);
    const tBand = new THREE.Mesh(C(0.135, 0.12, 0.07, 12), M.cupBand); tBand.position.set(0.15, 0.94, 0.05); table.add(tBand);

    /* ══ v4.10.1 · 자판기 · 라면 포트 · 전구 스트링 · 종이배 · 날씨 리그 ══ */
    function vendTex() {
      return sp3Tex(THREE, 128, 256, (x) => {
        x.fillStyle = '#122030'; x.fillRect(0, 0, 128, 256);
        x.fillStyle = '#1f3a58'; x.fillRect(6, 12, 116, 170);
        const cols = ['#ff6a5a', '#ffc24a', '#6fe08a', '#5ac8ff', '#c98cff', '#ff9ad0'];
        for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) {
          x.fillStyle = cols[(r * 4 + c) % cols.length]; x.fillRect(14 + c * 27, 22 + r * 40, 18, 30);
          x.fillStyle = 'rgba(255,255,255,.75)'; x.fillRect(17 + c * 27, 26 + r * 40, 12, 4);
        }
        x.fillStyle = '#0e1620'; x.fillRect(14, 198, 100, 44);
        x.fillStyle = '#7fe0ff'; x.font = '700 15px ' + FONT; x.fillText('COFFEE', 22, 226);
      });
    }
    const vendG = new THREE.Group(); vendG.position.set(5.9, 0, 0.35); scene.add(vendG);
    const vendBody = new THREE.Mesh(B(1.1, 2.0, 0.72), new THREE.MeshStandardMaterial({ color: 0x2a4a7a, roughness: 0.45, metalness: 0.25, emissive: 0x0e2244, emissiveIntensity: 0.5 })); vendBody.position.y = 1.0; vendG.add(vendBody);
    const vendFace = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 1.86), new THREE.MeshBasicMaterial({ map: vendTex() })); vendFace.position.set(0, 1.0, 0.365); vendG.add(vendFace);
    const vendGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0x9fe0ff, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending });
    const vendGlow = new THREE.Sprite(vendGlowMat); vendGlow.scale.set(2.8, 2.8, 1); vendGlow.position.set(5.9, 1.3, 0.8); scene.add(vendGlow);
    const vendLight = new THREE.PointLight(0x9fe0ff, 10, 8, 2); vendLight.position.set(5.7, 1.5, 1.1); scene.add(vendLight);
    const potG = new THREE.Group(); potG.position.set(HG_TABLE.x + 0.02, 0.82, HG_TABLE.z - 0.05); scene.add(potG);
    const potBody = new THREE.Mesh(C(0.3, 0.26, 0.24, 16), new THREE.MeshStandardMaterial({ color: 0xc8ccd4, metalness: 0.7, roughness: 0.3 })); potBody.position.y = 0.12; potG.add(potBody);
    const potHandle = new THREE.Mesh(C(0.035, 0.035, 0.5, 8), M.woodDark); potHandle.position.set(0, 0.16, 0.36); potHandle.rotation.x = Math.PI / 2; potG.add(potHandle);
    const potBurner = new THREE.Mesh(C(0.24, 0.28, 0.05, 14), new THREE.MeshBasicMaterial({ color: 0xff8a3a, transparent: true, opacity: 0.85 })); potBurner.position.y = 0.01; potG.add(potBurner);
    const strBulbs = [];
    for (let i = 0; i < 18; i++) {
      const k = i / 17, sx = -6.4 + k * 12.8;
      const sy = 3.35 - Math.sin(k * Math.PI) * 0.5;
      const bm2 = new THREE.MeshBasicMaterial({ color: i % 3 === 0 ? 0xffd27a : i % 3 === 1 ? 0xffe9b0 : 0xffc06a });
      const b2 = new THREE.Mesh(SP(0.075, 8, 6), bm2); b2.position.set(sx, sy, 3.55); scene.add(b2);
      const gs2 = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowT, color: 0xffd9a0, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending })); gs2.scale.set(0.9, 0.9, 1); gs2.position.set(sx, sy, 3.55); scene.add(gs2);
      strBulbs.push({ b: b2, gs: gs2, ph: i * 0.5 });
    }
    const boatG = new THREE.Group(); boatG.visible = false; scene.add(boatG);
    const paperMat = new THREE.MeshStandardMaterial({ color: 0xfff6e6, emissive: 0xffe6b0, emissiveIntensity: 0.5, roughness: 0.7, side: THREE.DoubleSide });
    const boatHull = new THREE.Mesh(CN(0.26, 0.34, 4), paperMat); boatHull.rotation.x = Math.PI; boatHull.scale.set(1.5, 1, 0.62); boatHull.position.y = 0.12; boatG.add(boatHull);
    const boatSail = new THREE.Mesh(CN(0.18, 0.36, 4), paperMat); boatSail.scale.set(1.4, 1, 0.1); boatSail.position.y = 0.42; boatG.add(boatSail);
    const boatGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0xfff0c0, transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending });
    const boatGlow = new THREE.Sprite(boatGlowMat); boatGlow.scale.set(1.5, 1.5, 1); boatGlow.position.y = 0.3; boatG.add(boatGlow);
    const wRig = spWeatherRig(THREE, scene, { getMode: function () { return W.weather || 'clear'; }, renderer: renderer, exposure: renderer.toneMappingExposure, rainBox: { x0: -8, x1: 8, y0: 1, y1: 13, z0: -8, z1: 4 }, fwBox: { x0: -5.5, x1: 5.5, y0: 6, y1: 10, z0: -6, z1: -1 }, rainCount: 380, fwCount: 380 });

    /* ── 3D 천사 · 3D 동자승 (난간 서보기 반전) · 안전매트 ── */
    const angelMats = {
      white: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff4d6, emissiveIntensity: 0.6, roughness: 0.5 }),
      wing: new THREE.MeshBasicMaterial({ color: 0xf7fbff, side: THREE.DoubleSide }),
      skin: new THREE.MeshStandardMaterial({ color: 0xffe0bd, roughness: 0.6 }),
      hair: new THREE.MeshStandardMaterial({ color: 0x4a3520, roughness: 0.7 }),
      halo: new THREE.MeshBasicMaterial({ color: 0xffe896 }),
      dark: new THREE.MeshStandardMaterial({ color: 0x2a1c12, roughness: 0.7 }),
    };
    function spAngel3D() {
      const g = new THREE.Group();
      const robe = new THREE.Mesh(C(0.16, 0.5, 1.3, 14), angelMats.white); robe.position.y = 0.65; g.add(robe);
      const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.3, 4, 10), angelMats.white); torso.position.y = 1.4; g.add(torso);
      const head = new THREE.Mesh(SP(0.26, 16, 12), angelMats.skin); head.position.y = 1.92; g.add(head);
      const hair = new THREE.Mesh(SP(0.27, 14, 10), angelMats.hair); hair.position.set(0, 2.0, -0.05); hair.scale.set(1, 0.82, 1); g.add(hair);
      [-1, 1].forEach((s) => { const e = new THREE.Mesh(SP(0.035, 8, 6), angelMats.dark); e.position.set(s * 0.09, 1.94, 0.235); g.add(e); });
      const wingL = new THREE.Group(); wingL.position.set(-0.24, 1.5, -0.1);
      const wingR = new THREE.Group(); wingR.position.set(0.24, 1.5, -0.1);
      [[wingL, -1], [wingR, 1]].forEach(([wg, s]) => {
        const w1 = new THREE.Mesh(SP(0.5, 14, 10), angelMats.wing); w1.scale.set(1.5, 0.3, 0.08); w1.position.set(s * 0.62, 0.16, 0); w1.rotation.z = s * 0.28; wg.add(w1);
        const w2 = new THREE.Mesh(SP(0.4, 12, 8), angelMats.wing); w2.scale.set(1.25, 0.24, 0.06); w2.position.set(s * 0.5, -0.06, -0.04); w2.rotation.z = s * 0.55; wg.add(w2);
        g.add(wg);
      });
      const halo = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.045, 8, 28), angelMats.halo); halo.rotation.x = Math.PI / 2; halo.position.y = 2.32; g.add(halo);
      const glowMat = new THREE.SpriteMaterial({ map: glowT, color: 0xfff0c4, transparent: true, opacity: 0.75, depthWrite: false, blending: THREE.AdditiveBlending });
      const glow = new THREE.Sprite(glowMat); glow.scale.set(2.8, 2.8, 1); glow.position.y = 1.5; g.add(glow);
      g.visible = false; scene.add(g);
      return { g, wingL, wingR };
    }
    function spMonk3D() {
      const g = new THREE.Group();
      const robeMat = new THREE.MeshStandardMaterial({ color: 0xc27a35, roughness: 0.8, emissive: 0x3a1e08, emissiveIntensity: 0.35 });
      const robe = new THREE.Mesh(C(0.2, 0.44, 0.86, 14), robeMat); robe.position.y = 0.45; g.add(robe);
      const head = new THREE.Mesh(SP(0.27, 16, 12), angelMats.skin); head.position.y = 1.14; g.add(head);
      [-1, 1].forEach((s) => {
        const ear = new THREE.Mesh(SP(0.05, 6, 5), angelMats.skin); ear.position.set(s * 0.26, 1.13, 0); g.add(ear);
        const e = new THREE.Mesh(SP(0.03, 8, 6), angelMats.dark); e.position.set(s * 0.09, 1.18, 0.25); g.add(e);
      });
      const hands = new THREE.Mesh(SP(0.1, 10, 8), angelMats.skin); hands.scale.set(0.8, 1.5, 0.7); hands.position.set(0, 0.74, 0.34); g.add(hands);
      const beads = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.028, 6, 16), new THREE.MeshStandardMaterial({ color: 0x5a3a1c, roughness: 0.7 })); beads.rotation.x = 1.15; beads.position.set(0, 0.84, 0.16); g.add(beads);
      g.visible = false; scene.add(g);
      return { g };
    }
    const angel = spAngel3D();
    const monk = spMonk3D();

    const mat = new THREE.Group(); mat.visible = false; scene.add(mat);
    const matBody = new THREE.Mesh(B(3.1, 0.08, 1.7), M.matY); matBody.position.y = 0.05; mat.add(matBody);
    for (let i = 0; i < 3; i++) { const stp = new THREE.Mesh(B(3.0, 0.012, 0.14), M.matW); stp.position.set(0, 0.095, -0.45 + i * 0.45); mat.add(stp); }
    const matCup = new THREE.Mesh(C(0.16, 0.115, 0.3, 12), M.cup); matCup.position.set(0.85, 0.25, 0.15); mat.add(matCup);
    const matBand = new THREE.Mesh(C(0.163, 0.14, 0.085, 12), M.cupBand); matBand.position.set(0.85, 0.27, 0.15); mat.add(matBand);

    /* ── 소품 — 컵라면 · 김 파티클 · 한잔 잔 · 양전 화살표 · 멍때리기 점 ── */
    const cupRamen = new THREE.Group();
    const cupBody = new THREE.Mesh(C(0.16, 0.115, 0.3, 14), M.cup); cupBody.position.y = 0.15; cupRamen.add(cupBody);
    const cupBand2 = new THREE.Mesh(C(0.163, 0.14, 0.085, 14), M.cupBand); cupBand2.position.y = 0.17; cupRamen.add(cupBand2);
    const cupLid = new THREE.Mesh(C(0.17, 0.17, 0.025, 14), M.lid); cupLid.position.y = 0.31; cupRamen.add(cupLid);
    [-0.03, 0.03].forEach((dx) => { const cs = new THREE.Mesh(C(0.012, 0.012, 0.44, 5), M.wood); cs.position.set(dx, 0.38, 0.02); cs.rotation.z = dx * 3; cupRamen.add(cs); });
    cupRamen.visible = false; scene.add(cupRamen);

    const STEAM_N = 18;
    const stPos = new Float32Array(STEAM_N * 3);
    const steamPh = [];
    for (let i = 0; i < STEAM_N; i++) { steamPh.push({ ph: i / STEAM_N, dx: ((i % 3) - 1) * 0.08, dz: ((i % 2) ? 1 : -1) * 0.03 }); stPos[i * 3 + 1] = -100; }
    const stGeo = new THREE.BufferGeometry(); stGeo.setAttribute('position', new THREE.BufferAttribute(stPos, 3));
    const steamTex = sp3Tex(THREE, 64, 64, (x) => {
      const g = x.createRadialGradient(32, 32, 2, 32, 32, 30);
      g.addColorStop(0, 'rgba(255,250,240,.8)'); g.addColorStop(0.55, 'rgba(240,236,226,.3)'); g.addColorStop(1, 'rgba(230,226,216,0)');
      x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    });
    const steamMat = new THREE.PointsMaterial({ map: steamTex, color: 0xffffff, size: 0.26, transparent: true, opacity: 0.65, depthWrite: false, sizeAttenuation: true });
    const steam = new THREE.Points(stGeo, steamMat); steam.frustumCulled = false; steam.visible = false; scene.add(steam);

    const glassMat = new THREE.MeshStandardMaterial({ color: 0x8fd14f, roughness: 0.18, metalness: 0.2, emissive: 0x223a10, emissiveIntensity: 0.5 });
    const glassG = new THREE.Group();
    const gBody = new THREE.Mesh(C(0.078, 0.06, 0.26, 12), glassMat); gBody.position.y = 0.13; glassG.add(gBody);
    const gNeck = new THREE.Mesh(C(0.032, 0.036, 0.11, 10), glassMat); gNeck.position.y = 0.31; glassG.add(gNeck);
    const gCap = new THREE.Mesh(C(0.038, 0.038, 0.03, 10), M.matW); gCap.position.y = 0.38; glassG.add(gCap);
    glassG.visible = false; scene.add(glassG);

    const arrows = [];
    for (let i = 0; i < 8; i++) {
      const ag = new THREE.Group();
      const cone = new THREE.Mesh(CN(0.14, 0.3, 4), M.arrow); cone.position.y = 0.12; ag.add(cone);
      const stem = new THREE.Mesh(B(0.08, 0.26, 0.08), M.arrow); stem.position.y = -0.14; ag.add(stem);
      ag.visible = false; scene.add(ag); arrows.push(ag);
    }
    const dots = [];
    for (let i = 0; i < 3; i++) { const d = new THREE.Mesh(SP(0.07, 8, 6), M.dot); d.visible = false; scene.add(d); dots.push(d); }

    /* ── 조명 ── */
    scene.add(new THREE.AmbientLight(0x5a6c94, 1.15));
    scene.add(new THREE.HemisphereLight(0x8fb0e6, 0x0a1020, 0.95));
    const moonLight = new THREE.DirectionalLight(0xbfd4ff, 1.0); moonLight.position.set(10, 18, -30); scene.add(moonLight);
    const walkLight = new THREE.PointLight(0xbfd8ff, 14, 22, 2); walkLight.position.set(0, 5.5, 5.5); scene.add(walkLight);

    /* ── 캐릭터 리그 (공용 spBuildAntRig · 내 캐릭터) ── */
    const rigs = [];
    rigs.push(spBuildAntRig(THREE, scene, { outfit: 0x3b6fd8, isMe: true, maleCol: 0x3b6fd8, femaleCol: 0xc77ad6, skin: M.skin, dark: M.dark }));
    W.npcs.forEach((n, i) => rigs.push(spBuildAntRig(THREE, scene, { outfit: n.outfit, isMe: false, sex: n.sex, skin: M.skin, dark: M.dark, style: avRandNpcStyle(i + 41) })));

    function playerLocal(lx, ly, lz) {
      const d = W.player.dir, c = Math.cos(d), s = Math.sin(d);
      return { x: W.player.x + lx * c + lz * s, y: ly, z: W.player.z - lx * s + lz * c };
    }

    function poseRig(rig, c, isMe) {
      const t = W.time, ph = c.ph || 0;
      const s = Math.max(0, Math.min(1, c.sit || 0)); const ss = s * s * (3 - 2 * s);
      const ch = Math.max(0, Math.min(1, c.cheer || 0)); const cc = ch * ch * (3 - 2 * ch);
      const drink = Math.max(0, Math.min(1, c.drink || 0)), dr = drink * drink * (3 - 2 * drink);
      const eat = Math.max(0, Math.min(1, c.eat || 0)), et = eat * eat * (3 - 2 * eat);
      const moving = !!c.moving && ss < 0.1 && cc < 0.1 && dr < 0.1 && et < 0.1;
      const sw = moving ? Math.sin(c.walk) * 0.55 : 0;
      const idle = 1 - Math.min(1, ss + cc + dr + et + (moving ? 1 : 0));
      const breath = Math.sin(t * 1.6 + ph) * 0.018 * idle;
      const bob = (moving ? Math.abs(Math.sin(c.walk)) * 0.05 : 0) + breath;
      const jump = cc * Math.abs(Math.sin(t * 6.2)) * 0.16;
      const baseY = c.bench ? 0.17 * ss : -0.26 * ss;
      rig.g.position.set(c.x, baseY + bob + jump, c.z);
      rig.g.rotation.y = c.dir;
      rig.body.rotation.x = 0;
      rig.body.position.y = 0;
      rig.torso.scale.y = 1 - 0.03 * ss + breath * 1.2;
      const legSwing = sw * (1 - ss) * (1 - cc) * (1 - et);
      rig.legL.rotation.x = legSwing - 1.45 * ss;
      rig.legR.rotation.x = -legSwing - 1.45 * ss;
      rig.legL.rotation.z = 0.82 * ss;
      rig.legR.rotation.z = -0.82 * ss;
      const armSwing = -sw * 0.8 * (1 - ss) * (1 - cc) * (1 - dr) * (1 - et);
      const cheerL = -Math.PI * 0.92 * cc + Math.sin(t * 6.2 + 0.4) * 0.22 * cc;
      const cheerR = -Math.PI * 0.92 * cc + Math.sin(t * 6.2 + 1.2) * 0.22 * cc;
      const eatArm = -1.22 * et;
      const drArm = -1.5 * dr + Math.sin(t * 5.2) * 0.22 * dr;
      rig.armL.rotation.x = armSwing + cheerL + eatArm - 0.62 * ss - 1.45 * dr;
      rig.armR.rotation.x = armSwing + cheerR + eatArm - 0.62 * ss + drArm;
      rig.armL.rotation.z = 0.08 + 0.5 * cc + 0.34 * ss + 0.25 * et - 0.05 * dr;
      rig.armR.rotation.z = -0.08 - 0.5 * cc - 0.34 * ss - 0.25 * et + 0.22 * dr;
      rig.head.rotation.x = 0.1 * ss + (isMe && W.act === 'stare' && !W.railOn ? -0.22 : 0) + Math.sin(t * 1.25 + ph) * 0.04 * idle + 0.16 * et * (0.5 + 0.5 * Math.sin(t * 3.2));
      rig.head.rotation.y = Math.sin(t * 0.62 + ph) * 0.2 * idle;
      if (isMe && W.railOn) {
        const rr = W.time - W.railT;
        const rk = Math.min(1, Math.max(0, (rr - 0.35) / 0.5));
        rig.armL.rotation.x = -1.28 * rk + armSwing * (1 - rk);
        rig.armR.rotation.x = -1.28 * rk + armSwing * (1 - rk);
        rig.armL.rotation.z = 0.16 * rk; rig.armR.rotation.z = -0.16 * rk;
        rig.body.rotation.x = 0.16 * rk;
        rig.head.rotation.x = -0.12 * rk;
        rig.head.rotation.y = Math.sin(t * 0.7) * 0.16 * rk;
      }
    }

    /* v4.10.1 · 자유 카메라 */
    const fcCam = spFreeCam(THREE, canvas, { minAbs: 3.2, maxAbs: 40 });
    const camBase = new THREE.Vector3(); const camTarget = new THREE.Vector3();
    function fit() {
      const a = D.w / Math.max(1, D.h);
      camera.aspect = a;
      if (a >= 1.25) { camera.fov = 46; camera.position.set(0, 4.8, 12.0); camTarget.set(0, 2.3, -4.5); }
      else if (a >= 0.85) { camera.fov = 50; camera.position.set(0, 5.8, 14.0); camTarget.set(0, 2.2, -4.5); }
      else { camera.fov = 54; camera.position.set(0, 7.0, 16.5); camTarget.set(0, 2.1, -4.0); }
      camBase.copy(camera.position); camera.lookAt(camTarget);
      camera.updateProjectionMatrix();
    }

    const api = {
      mode: 'webgl', gl: renderer.getContext(),
      resize(w, h) {
        D.w = Math.max(1, w); D.h = Math.max(1, h);
        renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
        renderer.setSize(D.w, D.h, false);
        fit();
      },
      project(x, y, z) { const v = new THREE.Vector3(x, y, z).project(camera); return { x: (v.x * 0.5 + 0.5) * D.w, y: (-v.y * 0.5 + 0.5) * D.h, visible: v.z > -1 && v.z < 1 }; },
      setSex(sex) { spApplySex(rigs[0], sex); },
      setStyle(st) { try { avApplyStyleSp(rigs[0], st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { const r = rigs[0]; return { cloth: r.cloth.color.getHexString(), hair: r.hairMat ? r.hairMat.color.getHexString() : '', acc: r.acc ? { headset: r.acc.headset.visible, glasses: r.acc.glasses.visible, sun: r.acc.sun.visible, crown: r.acc.crown.visible } : null }; },
      camZoom(f) { fcCam.zoomBy(f); },
      camReset() { fcCam.reset(); },
      camState() { return { yaw: Math.round(fcCam.yaw * 100) / 100, pitch: Math.round(fcCam.pitch * 100) / 100, zoom: Math.round(fcCam.zoom * 100) / 100 }; },
      getYaw() { return fcCam.getYaw(); },
      dispose() { try { renderer.dispose(); } catch (_) {} },
      snap() { try { api.render(0.016); } catch (_) {} return canvas; },
      firework() { try { wRig.burst(-2.5 + Math.random() * 5, 6.4 + Math.random() * 2.6, -4.4 + Math.random() * 2.2, 70); wRig.burst(2.5 - Math.random() * 5, 7 + Math.random() * 2, -4.5, 60); } catch (_) {} },
      get weatherMode() { return wRig.mode; },
      render(dt) {
        const t = W.time;
        /* 캐릭터 포즈 */
        poseRig(rigs[0], W.player, true);
        for (let i = 0; i < W.npcs.length; i++) if (rigs[i + 1]) poseRig(rigs[i + 1], W.npcs[i], false);
        /* 물결 — 정점 파도 + 스크롤 텍스처 + 반짝이는 물빛 */
        const pa = wGeo.attributes.position.array;
        for (let i = 0; i < pa.length; i += 3) {
          const vx = wBase[i], vy = wBase[i + 1];
          pa[i + 2] = Math.sin(vx * 0.28 + t * 1.3) * 0.16 + Math.sin(vy * 0.42 + t * 0.9) * 0.12;
        }
        wGeo.attributes.position.needsUpdate = true;
        wTex.offset.x = (t * 0.018) % 1; wTex.offset.y = Math.sin(t * 0.3) * 0.01;
        [sparkCool, sparkWarm].forEach((sk, si) => {
          for (let i = 0; i < sk.base.length; i++) {
            const b = sk.base[i];
            sk.pos[i * 3] = b.x + Math.sin(t * 0.35 * b.sp + b.ph) * 1.4;
            sk.pos[i * 3 + 1] = b.y + Math.sin(t * b.sp + b.ph) * 0.05;
            sk.pos[i * 3 + 2] = b.z;
          }
          sk.geo.attributes.position.needsUpdate = true;
          sk.mat.opacity = 0.68 + 0.28 * Math.sin(t * 1.6 + si * 1.7);
        });
        sMat.opacity = 0.72 + 0.14 * Math.sin(t * 1.7);
        moonGlowMat.opacity = 0.5 + 0.08 * Math.sin(t * 0.9);
        /* 전광판 — 실시간 한강 수온 · 펄스 */
        const pulseK = W.tempPulseT > 0 ? Math.min(1, W.tempPulseT) : 0;
        const blink = Math.floor(t * 2.5);
        const sig = (isNum(W.temp) ? W.temp.toFixed(1) : '-') + '|' + (W.tempWhere || '') + '|' + LANG + '|' + blink + '|' + Math.round(pulseK * 8);
        if (sig !== boardSig) { boardSig = sig; drawBoard(pulseK); }
        board.scale.setScalar(1 + 0.06 * pulseK * Math.abs(Math.sin(t * 10)));
        boardMat.color.setRGB(1 + 0.35 * pulseK, 1 + 0.35 * pulseK, 1 + 0.28 * pulseK);
        /* 🍜 한강 라면 — 캐릭터 앞 3D 컵라면 + 모락모락 김 */
        const rm = W.ramenT > 0 && !W.railOn;
        cupRamen.visible = rm;
        steam.visible = rm;
        if (rm) {
          const cp = playerLocal(0, 1.08 + Math.sin(t * 3) * 0.012, 0.48);
          cupRamen.position.set(cp.x, cp.y, cp.z); cupRamen.rotation.y = W.player.dir;
          const sp = playerLocal(0, 1.46, 0.48);
          for (let i = 0; i < STEAM_N; i++) {
            const q = steamPh[i]; const prog = (t * 0.55 + q.ph) % 1;
            stPos[i * 3] = sp.x + q.dx + Math.sin(t * 1.6 + q.ph * 12) * 0.09 * prog;
            stPos[i * 3 + 1] = sp.y + prog * 0.95;
            stPos[i * 3 + 2] = sp.z + q.dz + Math.cos(t * 1.2 + q.ph * 9) * 0.06 * prog;
          }
          stGeo.attributes.position.needsUpdate = true;
          steamMat.size = 0.24 + 0.08 * Math.sin(t * 3.3);
        }
        /* 🍻 한잔 — 손에 든 잔(병) */
        const dk = W.act === 'drink' && W.drink;
        glassG.visible = !!dk;
        if (dk) {
          try { glassMat.color.set(W.drink.col); glassMat.emissive.set(W.drink.col); } catch (_) {}
          const gp = playerLocal(0.36, 1.42 + Math.sin(t * 6) * 0.07, 0.2);
          glassG.position.set(gp.x, gp.y, gp.z); glassG.rotation.y = W.player.dir; glassG.rotation.z = Math.sin(t * 6) * 0.16;
        }
        /* 💪 양전 화살표 */
        const upOn = W.act === 'cheer' && !W.railOn;
        for (let i = 0; i < arrows.length; i++) {
          const ag = arrows[i];
          if (!upOn) { ag.visible = false; continue; }
          const k = (t * 0.72 + i * 0.25) % 1.4;
          ag.visible = true;
          ag.position.set(W.player.x + (i - 3.5) * 0.42 + Math.sin(t * 2 + i) * 0.12, 0.8 + k * 1.7, W.player.z + 0.15 + (i % 2) * 0.2);
          const sc = Math.max(0.05, 1 - k / 1.7); ag.scale.setScalar(sc);
        }
        /* 😶 멍때리기 점 */
        const stOn = W.act === 'stare' && !W.railOn;
        for (let i = 0; i < dots.length; i++) {
          const d = dots[i];
          if (!stOn) { d.visible = false; continue; }
          const k = (t * 0.5 + i * 0.5) % 1.6;
          d.visible = true;
          const dp = playerLocal(0.15 + i * 0.16, 1.7 + k * 0.7, 0.15);
          d.position.set(dp.x, dp.y, dp.z);
          const scl = 0.6 + k * 0.45; d.scale.setScalar(scl);
        }
        /* 🕊️ 천사 + 🧒 동자승 + 안전매트 (난간 서보기 반전 · 추락/위험 연출 0%) */
        if (W.railOn) {
          const rr = t - W.railT;
          const ease = (v) => 1 - Math.pow(1 - clamp(v, 0, 1), 3);
          const inK = ease((rr - 0.55) / 0.72);
          if (inK > 0.001) {
            angel.g.visible = true;
            angel.g.position.set(W.player.x - 1.0 - 5.5 * (1 - inK), 0.32 + Math.sin(t * 3.1) * 0.12, W.player.z - 0.28 + Math.cos(t * 2.2) * 0.1);
            angel.g.rotation.y = 0.35;
            const flap = Math.sin(t * 7.2) * 0.42;
            angel.wingL.rotation.z = 0.12 + flap; angel.wingR.rotation.z = -0.12 - flap;
            monk.g.visible = true;
            monk.g.position.set(W.player.x + 1.0 + 5.5 * (1 - inK), 0.18 + Math.abs(Math.sin(t * 5.2)) * 0.16, W.player.z - 0.22);
            monk.g.rotation.y = -0.35;
          } else { angel.g.visible = false; monk.g.visible = false; }
          if (rr > 1.0) {
            const mk2 = ease((rr - 1.0) / 0.4);
            mat.visible = true;
            mat.position.set(W.player.x, 0.02, W.player.z + 0.35);
            mat.scale.set(0.5 + 0.5 * mk2, 0.4 + 0.6 * mk2, 0.4 + 0.6 * mk2);
          } else mat.visible = false;
        } else { angel.g.visible = false; monk.g.visible = false; mat.visible = false; }
        /* ══ v4.10.1 · 한강 리마스터 — 무지개 분수·남산타워·자판기·라면 포트·전구 스트링·종이배·날씨 ══ */
        for (let i = 0; i < jets.length; i++) {
          const jj = jets[i];
          jj.jm.opacity = 0.62 + 0.24 * Math.sin(t * 2.2 + jj.ph) + 0.08 * Math.sin(t * 7 + jj.ph * 3);
          jj.jet.scale.x = 1 + 0.16 * Math.sin(t * 3 + jj.ph);
          jj.jet.rotation.x = jj.base + Math.sin(t * 1.3 + jj.ph) * 0.02;
          jj.jgMat.opacity = 0.5 + 0.25 * Math.sin(t * 2.6 + jj.ph);
        }
        nTipGlowMat.opacity = 0.55 + 0.4 * Math.abs(Math.sin(t * 2.4));
        nTip.scale.setScalar(1 + 0.25 * Math.abs(Math.sin(t * 2.4)));
        vendGlowMat.opacity = 0.42 + 0.12 * Math.sin(t * 2.0);
        potBurner.material.opacity = 0.6 + 0.35 * Math.abs(Math.sin(t * 9.5));
        for (let i = 0; i < strBulbs.length; i++) { const sb = strBulbs[i]; sb.gs.material.opacity = 0.4 + 0.3 * Math.abs(Math.sin(t * 1.8 + sb.ph)); sb.b.scale.setScalar(0.9 + 0.2 * Math.abs(Math.sin(t * 1.8 + sb.ph))); }
        const boatAge = (W.boatT !== undefined && W.boatT >= 0) ? (t - W.boatT) : -1;
        boatG.visible = boatAge >= 0 && boatAge < 9;
        if (boatG.visible) { boatG.position.set(1.2 - boatAge * 1.15 + Math.sin(t * 0.9) * 0.2, -1.64 + Math.sin(t * 1.8) * 0.04, -2.4 - boatAge * 0.85); boatG.rotation.y = boatAge * 0.25; boatG.rotation.z = Math.sin(t * 1.7) * 0.1; boatGlowMat.opacity = 0.5 * Math.min(1, boatAge * 3) * Math.max(0, Math.min(1, (9 - boatAge))); }
        wRig.update(dt || 0.016, t);
        fcCam.update(dt || 0.016); fcCam.apply(camera, camBase, camTarget);
        renderer.render(scene, camera);
      },
    };
    return api;
  }

  /* ── 🌉 한강 2D 폴백 뷰 (Three.js 로드 실패 · WebGL 불가 시 기존 drawHangang 그대로) ── */
  function createHangang2DView(canvas, W) {
    const g = canvas.getContext('2d'); if (!g) return null;
    const D = { w: 320, h: 240, dpr: 1 };
    const st2 = { temp: NaN, tempWhere: '', tempStale: false, tempPulseT: 0, act: '', actT: 0, bub: '', bubUntil: -1, ramenT: 0, drink: null, railOn: false, railT: 0, t: 0, stars: null };
    function project(x, y, z) {
      const px = D.w * 0.5 + x * (D.w / 14) * 0.85;
      const py = D.h * 0.80 + (-z) * (D.h / 16) - y * (D.h / 16);
      return { x: px, y: py, visible: true };
    }
    return {
      mode: '2d',
      resize(w, h) { D.w = w; D.h = h; D.dpr = Math.min(2, window.devicePixelRatio || 1); canvas.width = Math.round(w * D.dpr); canvas.height = Math.round(h * D.dpr); },
      project,
      setSex() {},
      render(dt) {
        st2.temp = W.temp; st2.tempWhere = W.tempWhere; st2.tempStale = W.tempStale; st2.tempPulseT = W.tempPulseT;
        st2.act = W.act; st2.actT = W.actT; st2.bub = W.bub; st2.bubUntil = W.bubUntil; st2.ramenT = W.ramenT; st2.drink = W.drink;
        st2.railOn = W.railOn; st2.railT = W.railT; st2.t = W.time;
        g.setTransform(D.dpr, 0, 0, D.dpr, 0, 0);
        drawHangang(g, { w: D.w, h: D.h, t: W.time }, st2);
      },
      snap() { try { this.render(0); } catch (_) {} return canvas; },
      dispose() {},
    };
  }

  function mountHangang(host, opts) {
    const o = opts || {};
    host.classList.add('w480-sp-scene');
    host.innerHTML = `
      <div class="w480-pr-3d w480-sp-stage">
        <canvas class="w480-pr-cv" aria-label="${esc(T('spHangangTtl'))}"></canvas>
        <div class="w480-pr-tags"></div>
        <div class="w480-game w480-ramen" hidden>
          <div class="w480-game-hd"><b>🍜 <span class="w480-ramen-ttl"></span></b><button type="button" class="w480-game-x w480-ramen-x" aria-label="${esc(T('hgRamenClose'))}">✕</button></div>
          <p class="w480-game-sub w480-ramen-sub"></p>
          <div class="w480-ramen-gauge"><div class="w480-ramen-zone"></div><div class="w480-ramen-ptr"></div><span class="w480-ramen-glabel">${esc(T('hgRamenPot'))}</span></div>
          <div class="w480-ramen-foot"><button type="button" class="w480-ramen-tap">${esc(T('hgRamenTap'))}</button></div>
          <div class="w480-ramen-res" hidden><b></b><p></p><div class="w480-ramen-res-act"><button type="button" class="w480-ramen-again">${esc(T('hgRamenAgain'))}</button><button type="button" class="w480-ramen-close">${esc(T('hgRamenClose'))}</button></div></div>
        </div>
        <div class="w480-pr-joy" role="application" aria-label="${esc(T('chJoy'))}"><span class="w480-pr-joy-base" aria-hidden="true"></span><div class="w480-pr-joy-knob"></div></div>
        <div class="w480-pr-3dhint">${esc(T('chHint'))}</div>
        <div class="w480-pr-3dload">${esc(T('hgLoading'))}</div>
      </div>
      <div class="w480-sp-ctl">
        <button type="button" class="w480-actbtn" data-hg="ramen">🍜 <span>${esc(T('hgRamen'))}</span></button>
        <button type="button" class="w480-actbtn" data-hg="temp">🌡️ <span>${esc(T('hgTemp'))}</span></button>
        <button type="button" class="w480-actbtn" data-hg="stare">😶 <span>${esc(T('hgStare'))}</span></button>
        <button type="button" class="w480-actbtn" data-hg="up">💪 <span>${esc(T('hgUp'))}</span></button>
        <button type="button" class="w480-actbtn" data-hg="drink">🍻 <span>${esc(T('hgDrink'))}</span></button>
        <button type="button" class="w480-actbtn w480-act-rail" data-hg="rail">🌉 <span>${esc(T('hgRail'))}</span></button>
        <button type="button" class="w480-actbtn" data-hg="vending">🥤 <span>${esc(T('hgVending'))}</span></button>
        <button type="button" class="w480-actbtn" data-hg="boat">⛵ <span>${esc(T('hgBoat'))}</span></button>
        <button type="button" class="w480-actbtn" data-hg="fw">🎆 <span>${esc(T('hgFireworks'))}</span></button>
        <button type="button" class="w480-actbtn w480-act-ramegame" data-hg="ramegame">🍜 <span>${esc(T('hgRamenGame'))}</span></button>
      </div>`;
    const stageEl = host.querySelector('.w480-pr-3d');
    const cv = host.querySelector('canvas');
    const tagsEl = host.querySelector('.w480-pr-tags');
    const joyEl = host.querySelector('.w480-pr-joy');
    const knobEl = host.querySelector('.w480-pr-joy-knob');
    const loadEl = host.querySelector('.w480-pr-3dload');
    const hintEl = host.querySelector('.w480-pr-3dhint');
    const hangBtns = Array.prototype.slice.call(host.querySelectorAll('[data-hg]'));

    let alive = true, view = null, raf = 0, lastNow = 0, visible = true, active = false, ro = null, io = null, loadTried = false;
    const dims = { w: 320, h: 240 };

    const W = {
      time: 0, dt: 0.016,
      joy: { dx: 0, dy: 0, on: false },
      keys: { up: false, down: false, left: false, right: false },
      player: { x: HG_START.x, z: HG_START.z, dir: HG_START.dir, moving: false, walk: 0, sit: 0, cheer: 0, eat: 0, drink: 0, ph: 0.4 },
      npcs: HG_NPC_DEFS.map((d, i) => ({
        nick: d.nick, outfit: d.outfit, sex: d.sex, x: d.x, z: d.z, dir: d.dir, state: d.state, bench: d.state === 'bench',
        walk: Math.random() * 6, ph: i * 1.3 + 0.3, moving: false, sit: d.state === 'bench' ? 1 : 0, cheer: 0, eat: 0, drink: 0,
        waitT: 1 + Math.random() * 2, stepDir: i % 2 ? 1 : -1,
        bubble: '', bubbleOn: false, bubbleUntil: 0,
      })),
      bubbleNext: 2.4, bubbleShownAt: -99,
      temp: NaN, tempWhere: '', tempStale: false, tempPulseT: 0,
      act: '', actT: 0, bub: '', bubUntil: -1, ramenT: 0, drink: null,
      railOn: false, railT: 0,
      /* v4.10.1 · 자판기 · 종이배 · 불꽃놀이 · 날씨 */
      weather: 'clear', boatT: -99, fwT: -99,
    };
    const st = W;   /* v4.9.5 getState 호환 — st.temp · st.tempWhere · st.railOn · st.act · st.ramenT */
    function say(txt, sec) { st.bub = txt; st.bubUntil = W.time + (sec || 3.2); }

    /* 🏷️ 라벨·말풍선 DOM */
    const mkTag = (cls, html) => { const d = document.createElement('div'); d.className = 'w480-pr-tag' + (cls ? ' ' + cls : ''); d.innerHTML = html; tagsEl.appendChild(d); return d; };
    const playerTag = mkTag('w480-pr-tag-me', '<span></span>');
    const playerTagTxt = playerTag.querySelector('span');
    playerTagTxt.textContent = (o.getNick && o.getNick()) || T('chMe');
    const npcTags = W.npcs.map((n) => mkTag('', '<span>' + esc(n.nick) + '</span>'));
    const npcBubs = W.npcs.map(() => { const d = document.createElement('div'); d.className = 'w480-pr-bub'; tagsEl.appendChild(d); return d; });
    const playerBub = document.createElement('div'); playerBub.className = 'w480-pr-bub'; tagsEl.appendChild(playerBub);
    /* v4.9.7 · 한강 NPC 말풍선 — 예배당과 같은 규칙(한 번에 한 명만 · 12~25초 간격) */
    let lastNpcSay = '';
    function sayNpc(n) {
      let pick = HG_SHORT_SAY[Math.floor(Math.random() * HG_SHORT_SAY.length)];
      if (pick === lastNpcSay && HG_SHORT_SAY.length > 1) pick = HG_SHORT_SAY[(HG_SHORT_SAY.indexOf(pick) + 1 + Math.floor(Math.random() * (HG_SHORT_SAY.length - 1))) % HG_SHORT_SAY.length];
      lastNpcSay = pick;
      n.bubble = pick; n.bubbleOn = true;
      n.bubbleUntil = W.time + 2.6 + Math.random() * 1.4;
      W.bubbleShownAt = W.time;
      W.bubbleNext = n.bubbleUntil + 9.4 + Math.random() * 11.2;
    }
    function maybeNpcBubble() {
      for (let i = 0; i < W.npcs.length; i++) {
        const n = W.npcs[i];
        if (n.bubbleOn && W.time >= n.bubbleUntil) n.bubbleOn = false;
        if (n.bubbleOn) return;
      }
      if (W.time < W.bubbleNext) return;
      const who = Math.floor(Math.random() * W.npcs.length);
      if (W.npcs[who]) sayNpc(W.npcs[who]);
    }
    const railChip = document.createElement('div'); railChip.className = 'w480-pr-tag w480-pr-railchip'; tagsEl.appendChild(railChip);
    railChip.style.display = 'none';

    const drink = mountDrinkPop(stageEl, (d) => {
      st.drink = d; st.act = 'drink'; st.actT = 3.6; st.railOn = false;
      say(d.ic + ' ' + T(d.k) + ' · ' + T('hgDrinkBub'), 3.6);
      spFxClink();
      syncHangBtns();
    });

    function syncHangBtns() {
      hangBtns.forEach((b) => {
        const on = b.getAttribute('data-hg') === 'rail' && !!st.railOn;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    let tempAcc = 0;
    async function loadTemp(force) {
      try {
        const r = await hangang();
        if (!alive) return;
        if (isNum(num(r.temp))) {
          st.temp = num(r.temp);
          st.tempWhere = [r.station, r.time].filter(Boolean).join(' ');
          st.tempStale = !!r.stale;
        }
      } catch (_) {}
      try { if (view) resize(); } catch (_) {}
    }
    /* ══ v4.10.1 · 🍜 황금 한강 라면 끓이기 — 3D 뷰 안 냄비 게이지가 황금 존에 올 때 터치 ══ */
    const ramEl = host.querySelector('.w480-ramen');
    const ramPtr = host.querySelector('.w480-ramen-ptr');
    const ramRes = host.querySelector('.w480-ramen-res');
    const ramTtl = host.querySelector('.w480-ramen-ttl');
    const ramSub = host.querySelector('.w480-ramen-sub');
    const ramTapBtn = host.querySelector('.w480-ramen-tap');
    const RAME = { on: false, running: false, t0: 0, ptr: 0, done: false, resultKey: '', score: 0 };
    function ramPtrAt() {
      const ph = ((W.time - RAME.t0) * 0.82) % 2;
      return ph < 1 ? ph : 2 - ph;
    }
    function ramPaint() {
      RAME.ptr = ramPtrAt();
      if (ramPtr) ramPtr.style.left = (RAME.ptr * 100).toFixed(2) + '%';
    }
    function ramShowResult(key, subKey) {
      RAME.done = true; RAME.resultKey = key;
      if (ramRes) {
        const b = ramRes.querySelector('b'), p2 = ramRes.querySelector('p');
        if (b) b.textContent = T(key);
        if (p2) p2.textContent = T(subKey);
        ramRes.hidden = false;
      }
      toast(T(key), { ms: 3000 });
      if (key === 'hgRamenSSS' || key === 'hgRamenGood') {
        st.ramenT = 9; st.act = 'eat'; st.actT = 8; st.railOn = false;
        say(T(key), 3.6); spFxRamen();
        if (key === 'hgRamenSSS') { spFxFanfare(); if (view) { try { view.burst(HG_TABLE.x, 1.1, HG_TABLE.z, 30); } catch (_) {} } }
      } else if (key === 'hgRamenBurn') { spFxSell(); say(T(key), 3.2); }
      else { spFxSoftThud(120, 0.1); say(T(key), 3.2); }
      syncHangBtns();
    }
    function ramJudge(ptr) {
      if (!RAME.running || RAME.done) return;
      const p = ramPtr !== undefined && ptr !== undefined ? ptr : ramPtrAt();
      RAME.ptr = p;
      if (p >= 0.78 && p <= 0.92) { RAME.score = 100; ramShowResult('hgRamenSSS', 'hgRamenSSSSub'); }
      else if ((p >= 0.64 && p < 0.78) || (p > 0.92 && p <= 0.965)) { RAME.score = 60; ramShowResult('hgRamenGood', 'hgRamenGoodSub'); }
      else if (p < 0.64) { RAME.score = 10; ramShowResult('hgRamenRaw', 'hgRamenRawSub'); }
      else { RAME.score = 0; ramShowResult('hgRamenBurn', 'hgRamenBurnSub'); }
    }
    function ramOpen() {
      if (RAME.running) return;
      RAME.running = true; RAME.on = true; RAME.done = false; RAME.t0 = W.time; RAME.ptr = 0; RAME.resultKey = ''; RAME.score = 0;
      if (ramEl) {
        ramEl.hidden = false;
        if (ramTtl) ramTtl.textContent = T('hgRamenGameTtl');
        if (ramSub) ramSub.textContent = T('hgRamenGameSub');
        if (ramTapBtn) ramTapBtn.textContent = T('hgRamenTap');
        const rg1 = ramEl.querySelector('.w480-ramen-again'); if (rg1) rg1.textContent = T('hgRamenAgain');
        const rg2 = ramEl.querySelector('.w480-ramen-close'); if (rg2) rg2.textContent = T('hgRamenClose');
      }
      if (ramRes) ramRes.hidden = true;
      ramPaint();
      syncHangBtns();
    }
    function ramClose() {
      RAME.running = false; RAME.on = false;
      if (ramEl) ramEl.hidden = true;
      syncHangBtns();
    }
    function stepRam(dt) {
      if (!RAME.running) return;
      if (!RAME.done) ramPaint();
    }
    if (ramTapBtn) ramTapBtn.addEventListener('click', function (e) { try { e.stopPropagation(); } catch (_) {} ramJudge(); });
    if (ramEl) {
      const rx = ramEl.querySelector('.w480-ramen-x'); if (rx) rx.addEventListener('click', ramClose);
      const rc = ramEl.querySelector('.w480-ramen-close'); if (rc) rc.addEventListener('click', ramClose);
      const ra = ramEl.querySelector('.w480-ramen-again'); if (ra) ra.addEventListener('click', function () { RAME.running = false; ramOpen(); });
    }

    host.addEventListener('click', (e) => {
      const b = e.target && e.target.closest ? e.target.closest('[data-hg]') : null;
      if (!b || !alive) return;
      const k = b.getAttribute('data-hg');
      b.classList.add('tap'); setTimeout(() => b.classList.remove('tap'), 180);
      if (k === 'ramen') {
        st.ramenT = 9; st.act = 'eat'; st.actT = 8; st.railOn = false;
        say(T('hgRamenBub'), 3.6);
        toast('🍜 ' + T('hgRamenBub'));
        spFxRamen();
        syncHangBtns();
      } else if (k === 'temp') {
        loadTemp(true);
        st.tempPulseT = 1.6;
        spFxDrip();
        if (isNum(st.temp)) toast('🌡 ' + T('hgTempNow', { t: st.temp.toFixed(1), where: st.tempWhere || '한강' }));
        else toast(T('hgTempFail'));
        say(isNum(st.temp) ? T('hgTempBub', { t: st.temp.toFixed(1) }) : T('hgTempFail'), 3.4);
      } else if (k === 'stare') {
        st.act = 'stare'; st.actT = 6; st.railOn = false;
        say(T('hgStareBub'), 5);
        syncHangBtns();
      } else if (k === 'up') {
        st.act = 'cheer'; st.actT = 3.4; st.railOn = false;
        say(T('hgUpBub'), 3.4);
        spFxUp();
        syncHangBtns();
      } else if (k === 'drink') {
        drink.open();
      } else if (k === 'rail') {
        if (st.railOn) {
          st.railOn = false; st.act = ''; st.actT = 0;
          toast(T('hgRailOff'));
          spFxSoftThud(150, 0.06);
        } else {
          st.railOn = true; st.railT = W.time; st.act = ''; st.actT = 0;
          st.ramenT = 9;
          spFxRail();
          toast(T('rgTag'), { ms: 3600 });
        }
        syncHangBtns();
      } else if (k === 'vending') {
        st.act = 'drink'; st.actT = 3.6; st.railOn = false; st.drink = SP_DRINKS[3]; st.drinkCan = W.time;
        spFxVending(); say(T('hgVendingBub'), 3.4); toast('🥤 ' + T('hgVendingBub')); syncHangBtns();
      } else if (k === 'boat') {
        W.boatT = W.time; st.actT = 0; spFxBoat(); say(T('hgBoatBub'), 3.6); syncHangBtns();
      } else if (k === 'fw') {
        W.fwT = W.time; spFxFirework(); say(T('hgFwBub'), 3.4);
        if (view && view.firework) { try { view.firework(); } catch (_) {} }
        syncHangBtns();
      } else if (k === 'ramegame') {
        ramOpen();
      }
      try { if (view) resize(); } catch (_) {}
    });

    /* ── 월드 스텝 ── */
    function stepPlayer(dt) {
      const p = W.player;
      if (W.actT > 0) { W.actT = Math.max(0, W.actT - dt); if (W.actT === 0 && W.act && W.act !== 'stare') W.act = ''; }
      if (W.ramenT > 0) W.ramenT = Math.max(0, W.ramenT - dt);
      if (W.tempPulseT > 0) W.tempPulseT = Math.max(0, W.tempPulseT - dt);
      if (W.bub && W.time > W.bubUntil) W.bub = '';
      const ix = (W.joy.on ? W.joy.dx : 0) + (W.keys.right ? 1 : 0) - (W.keys.left ? 1 : 0);
      const iz = (W.joy.on ? W.joy.dy : 0) + (W.keys.down ? 1 : 0) - (W.keys.up ? 1 : 0);
      const m = Math.hypot(ix, iz);
      const wantMove = m > 0.15;
      if (wantMove && W.railOn) { W.railOn = false; syncHangBtns(); }
      if (wantMove && W.act === 'stare') { W.act = ''; W.actT = 0; }
      if (W.railOn) {
        /* 난간 앞으로 걸어가 손을 얹고 서기 */
        p.x += (clamp(p.x, -6.2, 6.2) - p.x) * Math.min(1, dt * 4);
        p.z += (HG_RAIL_Z - p.z) * Math.min(1, dt * 4.5);
        p.dir += chAngleDelta(Math.PI, p.dir) * Math.min(1, dt * 8);
        p.moving = Math.abs(HG_RAIL_Z - p.z) > 0.04;
        if (p.moving) p.walk += dt * 8;
      } else if (wantMove) {
        const k = Math.min(1, m) / m;
        const cyaw = (view && view.getYaw) ? view.getYaw() : 0;
        const iw = spJoyToWorld(ix * k, iz * k, cyaw);
        const dx = iw.x * 3.1 * dt, dz = iw.z * 3.1 * dt;
        if (dx) { const nx = p.x + dx; if (!hgCollides(nx, p.z)) p.x = nx; }
        if (dz) { const nz = p.z + dz; if (!hgCollides(p.x, nz)) p.z = nz; }
        p.dir += chAngleDelta(Math.atan2(iw.x, iw.z), p.dir) * Math.min(1, dt * 11);
        p.moving = true; p.walk += dt * 9.5 * Math.max(0.45, Math.min(1, m));
      } else { p.moving = false; }
      p.sit += ((W.act === 'stare' ? 1 : 0) - p.sit) * Math.min(1, dt * 6);
      p.cheer += ((W.act === 'cheer' ? 1 : 0) - p.cheer) * Math.min(1, dt * 7);
      p.eat += ((W.ramenT > 0 ? 1 : 0) - p.eat) * Math.min(1, dt * 7);
      p.drink += ((W.act === 'drink' ? 1 : 0) - p.drink) * Math.min(1, dt * 7);
    }
    function stepNpc(n, dt) {
      if (n.state === 'rail') { n.moving = false; n.dir += chAngleDelta(Math.PI, n.dir) * Math.min(1, dt * 3); return; }
      if (n.state === 'bench') { n.sit += (1 - n.sit) * Math.min(1, dt * 5); n.moving = false; return; }
      n.sit += (0 - n.sit) * Math.min(1, dt * 5);
      if (n.waitT > 0) { n.waitT -= dt; n.moving = false; return; }
      const tx = n.x + n.stepDir * 0.6;
      if (tx < -5.2 || tx > 2.0) { n.stepDir *= -1; n.waitT = 1.2 + Math.random() * 2.2; return; }
      n.x += n.stepDir * 0.95 * dt;
      n.dir += chAngleDelta(n.stepDir > 0 ? Math.PI / 2 : -Math.PI / 2, n.dir) * Math.min(1, dt * 6);
      n.moving = true; n.walk += dt * 6.5;
      if (Math.random() < dt * 0.2) n.waitT = 1.2 + Math.random() * 2.2;
    }

    /* ── 라벨·말풍선 위치 갱신 ── */
    function placeEl(el, p, vis) {
      if (!vis || !p || p.x < -40 || p.x > dims.w + 40 || p.y < -20 || p.y > dims.h + 60) {
        if (el.style.visibility !== 'hidden') el.style.visibility = 'hidden';
        return;
      }
      if (el.style.visibility === 'hidden') el.style.visibility = 'visible';
      el.style.transform = 'translate3d(' + p.x.toFixed(1) + 'px,' + p.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
    }
    function updateLabels() {
      if (!view || !view.project) return;
      placeEl(playerTag, view.project(W.player.x, 2.06 - 0.2 * W.player.sit, W.player.z), true);
      for (let i = 0; i < W.npcs.length; i++) {
        const n = W.npcs[i];
        placeEl(npcTags[i], view.project(n.x, 2.02 - 0.2 * n.sit, n.z), true);
        const nb = npcBubs[i];
        const show = n.bubbleOn && n.bubble && W.time < n.bubbleUntil;
        if (show) {
          if (nb.textContent !== n.bubble) nb.textContent = n.bubble;
          const np = view.project(n.x, 2.44 - 0.2 * n.sit, n.z);
          const lim = Math.min(86, dims.w / 2); np.x = Math.max(lim, Math.min(dims.w - lim, np.x));
          nb.style.transform = 'translate3d(' + np.x.toFixed(1) + 'px,' + np.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
          if (!nb.classList.contains('on')) nb.classList.add('on');
        } else if (nb.classList.contains('on')) nb.classList.remove('on');
      }
      const webgl = view.mode === 'webgl';
      /* 말풍선 — 난간 서보기 중에는 rgSay, 평소에는 st.bub */
      let bubTxt = '';
      if (st.railOn) { if (W.time - st.railT > 1.25) bubTxt = T('rgSay'); }
      else if (W.bub && W.time < W.bubUntil) bubTxt = W.bub;
      if (bubTxt && webgl) {
        if (playerBub.textContent !== bubTxt) playerBub.textContent = bubTxt;
        const bp = view.project(W.player.x, 2.5 - 0.2 * W.player.sit, W.player.z);
        playerBub.style.transform = 'translate3d(' + bp.x.toFixed(1) + 'px,' + bp.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
        if (!playerBub.classList.contains('on')) playerBub.classList.add('on');
      } else if (playerBub.classList.contains('on')) playerBub.classList.remove('on');
      /* 안전 안내 칩 */
      const showChip = st.railOn && (W.time - st.railT > 1.0) && webgl;
      if (showChip) {
        const chipTxt = '🛟 ' + T('hgNet') + ' · ' + T('hgAngel') + ' + ' + T('hgMonk');
        if (railChip.textContent !== chipTxt) railChip.textContent = chipTxt;
        railChip.style.display = '';
        railChip.style.visibility = 'visible';
        railChip.style.transform = 'translate3d(10px, 8px, 0)';
      } else if (railChip.style.display !== 'none') railChip.style.display = 'none';
    }

    /* ── 조이스틱 ── */
    let joyPid = null;
    function joyMove(e) {
      const r = joyEl.getBoundingClientRect();
      const cx0 = r.left + r.width / 2, cy0 = r.top + r.height / 2;
      let dx = (e.clientX - cx0) / (r.width * 0.5), dy = (e.clientY - cy0) / (r.height * 0.5);
      const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; }
      W.joy.dx = dx; W.joy.dy = dy; W.joy.on = true;
      const maxR = r.width * 0.3;
      knobEl.style.transform = 'translate(' + (dx * maxR).toFixed(1) + 'px,' + (dy * maxR).toFixed(1) + 'px)';
    }
    function joyDown(e) {
      if (joyPid !== null) return;
      joyPid = e.pointerId;
      try { joyEl.setPointerCapture(joyPid); } catch (_) {}
      joyEl.classList.add('on');
      try { joyMove(e); } catch (_) {}
      try { e.preventDefault(); } catch (_) {}
    }
    function joyMoveEv(e) { if (joyPid === e.pointerId) { try { joyMove(e); } catch (_) {} try { e.preventDefault(); } catch (_) {} } }
    function joyEnd(e) {
      if (joyPid === null || (e && e.pointerId !== undefined && e.pointerId !== joyPid)) return;
      joyPid = null; W.joy.on = false; W.joy.dx = 0; W.joy.dy = 0;
      joyEl.classList.remove('on'); knobEl.style.transform = '';
    }
    joyEl.addEventListener('pointerdown', joyDown);
    joyEl.addEventListener('pointermove', joyMoveEv);
    joyEl.addEventListener('pointerup', joyEnd);
    joyEl.addEventListener('pointercancel', joyEnd);
    joyEl.addEventListener('lostpointercapture', joyEnd);

    /* ── 키보드 WASD/방향키 ── */
    const KEY_CODE = { KeyW: 'up', KeyS: 'down', KeyA: 'left', KeyD: 'right', ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };
    function isTyping(e) {
      const t = e && e.target; if (!t || !t.tagName) return false;
      const tag = t.tagName.toLowerCase();
      return tag === 'input' || tag === 'textarea' || tag === 'select' || t.isContentEditable;
    }
    function nearViewport() {
      try { const r = stageEl.getBoundingClientRect(); return r.bottom > 70 && r.top < window.innerHeight - 70; } catch (_) { return false; }
    }
    function onKeyDown(e) {
      if (!alive || !active) return;
      if (isTyping(e)) return;
      const k = KEY_CODE[e.code]; if (!k) return;
      if (!nearViewport()) return;
      W.keys[k] = true;
      if (e.code.indexOf('Arrow') === 0) { try { e.preventDefault(); } catch (_) {} }
    }
    function onKeyUp(e) { const k = KEY_CODE[e.code]; if (k) W.keys[k] = false; }
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);

    function resize() {
      if (!alive) return;
      const r = stageEl.getBoundingClientRect();
      const w = Math.max(120, Math.round(r.width)), h = Math.max(120, Math.round(r.height));
      dims.w = w; dims.h = h;
      if (view && view.resize) { try { view.resize(w, h); } catch (_) {} }
    }

    /* v4.10.1 · 근접 상호작용 플로팅 배지 (한강) */
    const poi = spMakePois(tagsEl);
    function poiHg(k) { if (k === 'ramen') { ramOpen(); return; } const b = host.querySelector('[data-hg="' + k + '"]'); if (b) b.click(); }
    poi.set([
      { id: 'ramen', x: HG_TABLE.x, z: HG_TABLE.z, y: 1.5, r: 2.0, label: function () { return T('envRamen'); }, run: function () { poiHg('ramen'); } },
      { id: 'vending', x: 5.9, z: 0.35, y: 2.05, r: 1.9, label: function () { return T('envVending'); }, run: function () { poiHg('vending'); } },
      { id: 'boat', x: 0, z: -0.3, y: 1.4, r: 1.7, label: function () { return T('envBoat'); }, run: function () { poiHg('boat'); } },
      { id: 'fw', x: 1.8, z: 2.0, y: 1.6, r: 1.6, label: function () { return T('envFw'); }, run: function () { poiHg('fw'); } },
    ]);
    function loop(now) {
      if (!alive) return;
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
      lastNow = now;
      if (document.visibilityState === 'hidden') return;
      if (!active || !visible) return;
      W.time += dt; W.dt = dt;
      stepPlayer(dt);
      stepRam(dt);
      for (let i = 0; i < W.npcs.length; i++) stepNpc(W.npcs[i], dt);
      if (view) { try { view.render(dt); } catch (_) {} }
      maybeNpcBubble();
      updateLabels();
      try { poi.update(W.player.x, W.player.z, view); } catch (_) {}
      /* 수온 자동 갱신 — 3분마다(전광판 실시간) */
      tempAcc += dt;
      if (tempAcc > 180) { tempAcc = 0; loadTemp(false); }
    }

    loadThreeOnce().then((T3) => {
      if (!alive) return;
      if (T3 && webglOk()) { try { view = createHangangView(T3, cv, W); } catch (_) { view = null; } }
      if (!view) { try { view = createHangang2DView(cv, W); } catch (_) { view = null; } }
      if (!view) { if (loadEl) { loadEl.textContent = T('hgFail'); loadEl.classList.remove('off'); } return; }
      if (loadEl) loadEl.classList.add('off');
      resize();
      try { if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(() => resize()); ro.observe(stageEl); } } catch (_) {}
      try {
        if (typeof IntersectionObserver !== 'undefined') {
          io = new IntersectionObserver((es) => { visible = !!(es[0] && es[0].isIntersecting); if (visible) resize(); }, { threshold: 0.02 });
          io.observe(stageEl);
        }
      } catch (_) {}
      window.addEventListener('resize', resize);
      window.addEventListener('orientationchange', resize);
      if (active && !loadTried) { loadTried = true; loadTemp(true); }
      lastNow = performance.now();
      raf = requestAnimationFrame(loop);
    });

    /* 📷 캡처 — renderer.render 동기 호출로 검은 화면 없이 1080px 다크&골드 카드 */
    function capture() {
      if (!view) { toast(T('hgFail')); return null; }
      let snap = null;
      try { snap = view.snap ? view.snap() : null; } catch (_) { snap = null; }
      if (!snap || !snap.width || !snap.height) { toast(T('capFail')); return null; }
      let out = null;
      try {
        out = spaceCardCanvas(snap, {
          title: T('spHangangTtl'), badge: T('spCapBadge'),
          lines: [
            isNum(st.temp) ? T('hgTempNow', { t: st.temp.toFixed(1), where: st.tempWhere || '한강' }) : T('hgTempFail'),
            st.railOn ? T('rgTag') : T('hgCapLine'),
          ],
          foot: T('hgCapFoot'),
          name: 'market-live-hangang-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png',
          text: T('spHangangTtl') + (isNum(st.temp) ? ' · ' + st.temp.toFixed(1) + '℃' : '') + '\n— https://chartlive.github.io/',
        });
      } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return null; }
      openWidgetCap(out.cv, out.name, out.text);
      return out;
    }

    const api = {
      el: host, st,
      getState() {
        return {
          ready: !!view, mode: view ? view.mode : 'none', weather: W.weather, three: !!(view && view.mode === 'webgl'),
          temp: st.temp, where: st.tempWhere, stale: !!st.tempStale, tempPulseT: Math.round(W.tempPulseT * 100) / 100,
          rail: !!st.railOn, railAge: st.railOn ? Math.round((W.time - st.railT) * 10) / 10 : -1,
          act: st.act, bub: st.bub, ramen: st.ramenT > 0, ramenT: Math.round(W.ramenT * 10) / 10, drink: st.drink ? st.drink.key : '',
          boatAge: W.time - W.boatT, fwAge: W.time - W.fwT,
          ramenGame: { on: !!RAME.running, running: !!RAME.running, done: RAME.done, ptr: Math.round(RAME.ptr * 1000) / 1000, result: RAME.resultKey, score: RAME.score },
          weatherMode: (view && view.weatherMode) || 'clear',
          player: { x: Math.round(W.player.x * 100) / 100, z: Math.round(W.player.z * 100) / 100, dir: Math.round(W.player.dir * 100) / 100, sit: Math.round(W.player.sit * 100) / 100, moving: !!W.player.moving },
          npcs: W.npcs.map((n) => ({ nick: n.nick, sex: n.sex, state: n.state, x: Math.round(n.x * 100) / 100, z: Math.round(n.z * 100) / 100, bubble: n.bubble, bubbleOn: !!(n.bubbleOn && W.time < n.bubbleUntil) })),
          bubblesOn: W.npcs.filter((n) => n.bubbleOn && W.time < n.bubbleUntil).length,
          billboard: isNum(st.temp) ? st.temp.toFixed(1) + '℃' : '—', sex: spSex(),
          cam: (view && view.camState) ? view.camState() : null, poi: poi.active, style: avLoadStyle(),
        };
      },
      project(x, y, z) { return view && view.project ? view.project(x, y, z) : null; },
      resize() { try { resize(); } catch (_) {} },
      activate() {
        active = true;
        if (!loadTried) { loadTried = true; loadTemp(true); }
        try { resize(); } catch (_) {}
      },
      deactivate() { active = false; try { joyEnd(); } catch (_) {} W.keys.up = W.keys.down = W.keys.left = W.keys.right = false; },
      setSex(sex) { try { if (view && view.setSex) view.setSex(sex); } catch (_) {} },
      setWeather(mode) { W.weather = mode || 'clear'; },
      setStyle(st) { try { if (view && view.setStyle) view.setStyle(st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { try { return (view && view.avatarInfo) ? view.avatarInfo() : null; } catch (_) { return null; } },
      camZoom(f) { try { if (view && view.camZoom) view.camZoom(f); } catch (_) {} },
      camReset() { try { if (view && view.camReset) view.camReset(); } catch (_) {} },
      getCam() { return (view && view.camState) ? view.camState() : null; },
      getPoi() { return poi.active; },
      openRamenGame() { ramOpen(); },
      ramenTap() { ramJudge(); },
      ramenTapAt(v) { if (RAME.running && !RAME.done) ramJudge(clamp(num(v), 0, 1)); },
      closeRamenGame() { ramClose(); },
      refresh() {
        drink.refresh();
        const hKeys = { ramen: 'hgRamen', temp: 'hgTemp', stare: 'hgStare', up: 'hgUp', drink: 'hgDrink', rail: 'hgRail', vending: 'hgVending', boat: 'hgBoat', fw: 'hgFireworks', ramegame: 'hgRamenGame' };
        hangBtns.forEach((b) => { const sp = b.querySelector('span'); const kk = b.getAttribute('data-hg'); if (sp && hKeys[kk]) sp.textContent = T(hKeys[kk]); });
        if (ramTtl) ramTtl.textContent = T('hgRamenGameTtl');
        if (ramSub) ramSub.textContent = T('hgRamenGameSub');
        if (ramTapBtn) ramTapBtn.textContent = T('hgRamenTap');
        if (hintEl) hintEl.textContent = T('chHint');
        if (loadEl) loadEl.textContent = T('hgLoading');
        try { resize(); } catch (_) {}
      },
      capture,
      destroy() {
        alive = false;
        try { cancelAnimationFrame(raf); } catch (_) {}
        try { if (ro) ro.disconnect(); } catch (_) {}
        try { if (io) io.disconnect(); } catch (_) {}
        window.removeEventListener('keydown', onKeyDown);
        window.removeEventListener('keyup', onKeyUp);
        window.removeEventListener('resize', resize);
        window.removeEventListener('orientationchange', resize);
        try { joyEl.removeEventListener('pointerdown', joyDown); joyEl.removeEventListener('pointermove', joyMoveEv); joyEl.removeEventListener('pointerup', joyEnd); joyEl.removeEventListener('pointercancel', joyEnd); joyEl.removeEventListener('lostpointercapture', joyEnd); } catch (_) {}
        try { drink.close(); } catch (_) {}
        try { if (view && view.dispose) view.dispose(); } catch (_) {}
        try { host.innerHTML = ''; } catch (_) {}
        if (window.__ML_HANGANG3D === api) { try { delete window.__ML_HANGANG3D; } catch (_) { window.__ML_HANGANG3D = null; } }
      },
    };
    try { window.__ML_HANGANG3D = api; } catch (_) {}
    return api;
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.10.1 · 🚀 화성 가즈아 기지 — 붉은 화성 크레이터 지형 · 유리 지오데식 돔 · 대형 3D 로켓 & 발사대
     · 화성 탐사 로버 · 녹색 상승 차트 홀로그램(BTC 실시간) · 멀리 우주에 지구 · 로켓 발사 타이밍 게임
     ══════════════════════════════════════════════════════════════════ */
  const MARS_BOUNDS = { xMin: -4.6, xMax: 4.6, zMin: -3.3, zMax: 4.6 };
  const MARS_START = { x: 0.3, z: 3.1, dir: Math.PI };
  const MARS_SPOT = { rover: { x: -1.55, z: 3.6 }, rest: { x: -1.25, z: -1.95 }, pad: { x: 2.2, z: 1.15 }, home: { x: 0.3, z: 3.1 } };
  function marsCollides(x, z) {
    if (x < MARS_BOUNDS.xMin || x > MARS_BOUNDS.xMax || z < MARS_BOUNDS.zMin || z > MARS_BOUNDS.zMax) return true;
    if (Math.hypot(x + 3.4, z + 2.4) < 2.15) return true;                 /* 유리 돔 */
    if (x > 1.55 && x < 4.65 && z > -2.95 && z < 0.35) return true;      /* 로켓 발사대 */
    if (Math.hypot(x + 1.6, z - 2.2) < 0.85) return true;                /* 화성 로버 */
    return false;
  }
  function createMars2DView(canvas, S) {
    const g = canvas.getContext('2d'); if (!g) return null;
    const D = { w: 320, h: 240, dpr: 1 };
    return {
      mode: '2d',
      resize(w, h) { D.w = w; D.h = h; D.dpr = Math.min(2, window.devicePixelRatio || 1); canvas.width = Math.round(w * D.dpr); canvas.height = Math.round(h * D.dpr); },
      project() { return null; },
      setSex() {}, dispose() {},
      snap() { try { this.render(0); } catch (_) {} return canvas; },
      updateChart() {}, setCam() {},
      render(dt) {
        const t = (S && S.time) || 0;
        g.setTransform(D.dpr, 0, 0, D.dpr, 0, 0);
        const w = D.w, h = D.h;
        const sky = g.createLinearGradient(0, 0, 0, h); sky.addColorStop(0, '#05040d'); sky.addColorStop(0.55, '#1a0a12'); sky.addColorStop(1, '#5a2414');
        g.fillStyle = sky; g.fillRect(0, 0, w, h);
        g.fillStyle = '#c8562e'; g.beginPath(); g.ellipse(w / 2, h * 0.9, w * 0.7, h * 0.24, 0, 0, Math.PI * 2); g.fill();
        g.fillStyle = '#e8e2da'; g.fillRect(w * 0.62, h * 0.28, w * 0.06, h * 0.32);
        g.fillStyle = '#ff8a3c'; g.beginPath(); g.moveTo(w * 0.62, h * 0.28); g.lineTo(w * 0.65, h * 0.2); g.lineTo(w * 0.68, h * 0.28); g.fill();
        g.fillStyle = '#ffb04a'; g.beginPath(); g.moveTo(w * 0.62, h * 0.6); g.lineTo(w * 0.68, h * 0.6); g.lineTo(w * 0.65, h * 0.72 + Math.sin(t * 14) * 4); g.fill();
        g.fillStyle = '#8fd8ff'; g.globalAlpha = 0.35; g.beginPath(); g.arc(w * 0.26, h * 0.62, w * 0.16, Math.PI, 0); g.fill(); g.globalAlpha = 1;
        g.fillStyle = '#62ffb0'; g.font = '800 13px ' + FONT; g.fillText('🚀 MARS', 10, 20);
      },
    };
  }
  function createMars3DView(THREE, canvas, S) {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
    renderer.setClearColor(0x05040d, 1);
    try { if (THREE.SRGBColorSpace) renderer.outputColorSpace = THREE.SRGBColorSpace; } catch (_) {}
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.18;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x05040d);
    scene.fog = new THREE.FogExp2(0x1a0a12, 0.006);
    const camera = new THREE.PerspectiveCamera(32, 1.3, 0.1, 400);
    const D = { w: 320, h: 240 };
    const Bg = (w, h, d) => new THREE.BoxGeometry(w, h, d);
    const Cg = (rt, rb, h, seg) => new THREE.CylinderGeometry(rt, rb, h, seg || 14);
    const Sg = (r, a, b) => new THREE.SphereGeometry(r, a || 18, b || 12);
    const addM = (geo, mat, x, y, z, rx, ry, rz, parent) => {
      const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z);
      if (rx) m.rotation.x = rx; if (ry) m.rotation.y = ry; if (rz) m.rotation.z = rz;
      (parent || scene).add(m); return m;
    };
    const box = (w, h, d, mat, x, y, z, parent) => addM(Bg(w, h, d), mat, x, y, z, 0, 0, 0, parent);
    const cyl = (rt, rb, h, mat, x, y, z, seg, parent) => addM(Cg(rt, rb, h, seg), mat, x, y, z, 0, 0, 0, parent);
    const sph = (r, mat, x, y, z, sx, sy, sz, parent) => { const m = addM(Sg(r), mat, x, y, z, 0, 0, 0, parent); if (sx) m.scale.set(sx, sy, sz); return m; };
    const std = (o) => new THREE.MeshStandardMaterial(o);
    const bas = (o) => new THREE.MeshBasicMaterial(o);
    const glowT = sp3GlowTex(THREE);

    /* ── 별밤 우주 + 지구 ── */
    let sd = 20261011;
    const rnd = () => { sd = (sd * 1103515245 + 12345) & 0x7fffffff; return sd / 0x7fffffff; };
    const SN = 520; const sPos = new Float32Array(SN * 3);
    for (let i = 0; i < SN; i++) {
      const a = rnd() * Math.PI * 2, ph = Math.acos(rnd() * 2 - 1), r = 70 + rnd() * 40;
      sPos[i * 3] = Math.sin(ph) * Math.cos(a) * r; sPos[i * 3 + 1] = Math.abs(Math.cos(ph)) * r * 0.75 + 2; sPos[i * 3 + 2] = Math.sin(ph) * Math.sin(a) * r;
    }
    const sGeo = new THREE.BufferGeometry(); sGeo.setAttribute('position', new THREE.BufferAttribute(sPos, 3));
    const sMat = new THREE.PointsMaterial({ color: 0xdfe6ff, size: 0.55, transparent: true, opacity: 0.85, depthWrite: false, sizeAttenuation: true });
    const stars = new THREE.Points(sGeo, sMat); stars.frustumCulled = false; scene.add(stars);
    function earthTex() {
      return sp3Tex(THREE, 256, 128, (x) => {
        const g = x.createLinearGradient(0, 0, 0, 128); g.addColorStop(0, '#1e5ab8'); g.addColorStop(0.5, '#2f7fdc'); g.addColorStop(1, '#1b4c9c');
        x.fillStyle = g; x.fillRect(0, 0, 256, 128);
        const blobs = [[40, 40, 26, 14, '#3f9a52'], [70, 72, 20, 18, '#4aa85c'], [150, 46, 30, 12, '#c8b070'], [190, 84, 22, 14, '#3f9a52'], [120, 92, 18, 10, '#d8c888']];
        blobs.forEach((b) => { x.fillStyle = b[4]; x.beginPath(); x.ellipse(b[0], b[1], b[2], b[3], 0.3, 0, Math.PI * 2); x.fill(); });
        x.fillStyle = 'rgba(255,255,255,.55)';
        for (let i = 0; i < 12; i++) { x.beginPath(); x.ellipse((i * 53) % 256, 20 + (i * 29) % 90, 30, 6, 0.4, 0, Math.PI * 2); x.fill(); }
      });
    }
    const earth = new THREE.Mesh(Sg(2.6, 28, 20), new THREE.MeshStandardMaterial({ map: earthTex(), roughness: 0.7, emissive: 0x1a3a7a, emissiveIntensity: 0.55 }));
    earth.position.set(-8.2, 8.8, -22); scene.add(earth);
    const earthGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0x6fb0ff, transparent: true, opacity: 0.65, depthWrite: false, blending: THREE.AdditiveBlending });
    const earthGlow = new THREE.Sprite(earthGlowMat); earthGlow.scale.set(9, 9, 1); earthGlow.position.copy(earth.position); scene.add(earthGlow);
    /* ── 붉은 화성 크레이터 지형 ── */
    const tGeo = new THREE.BoxGeometry(15.4, 1.5, 13.4, 18, 1, 16);
    const tPos = tGeo.attributes.position;
    for (let i = 0; i < tPos.count; i++) {
      if (tPos.getY(i) > 0.3) tPos.setY(i, tPos.getY(i) + 0.13 * Math.sin(tPos.getX(i) * 0.8) * Math.cos(tPos.getZ(i) * 0.7) + 0.07 * Math.sin(tPos.getX(i) * 1.9 + tPos.getZ(i) * 1.4));
    }
    tGeo.computeVertexNormals();
    const ground = new THREE.Mesh(tGeo, std({ color: 0xb04a2a, roughness: 0.95, metalness: 0.02 }));
    ground.position.set(0, -0.75, 0); scene.add(ground);
    const groundBase = box(15.8, 0.5, 13.8, std({ color: 0x7a2e18, roughness: 0.95 }), 0, -1.55, 0);
    /* 크레이터 3개 */
    [[2.9, 3.4, 1.15], [-3.2, 2.7, 0.95], [0.2, -3.0, 0.8]].forEach((c) => {
      const cr = new THREE.Mesh(new THREE.TorusGeometry(c[2], 0.16, 8, 22), std({ color: 0x8a3a20, roughness: 0.95 })); cr.rotation.x = Math.PI / 2; cr.position.set(c[0], 0.04, c[1]); scene.add(cr);
      const cd = new THREE.Mesh(new THREE.CircleGeometry(c[2] * 0.95, 22), std({ color: 0x7a2c16, roughness: 0.98 })); cd.rotation.x = -Math.PI / 2; cd.position.set(c[0], 0.015, c[1]); scene.add(cd);
    });
    /* 바위들 */
    const rockMat = std({ color: 0x8f3a1e, roughness: 0.95 });
    for (let i = 0; i < 14; i++) {
      const rx = -4.2 + rnd() * 8.4, rz = -3 + rnd() * 7.2;
      if (Math.hypot(rx + 3.4, rz + 2.4) < 2.4 || (rx > 1.3 && rz < 0.6 && rz > -3.1)) continue;
      const rk = new THREE.Mesh(new THREE.IcosahedronGeometry(0.12 + rnd() * 0.2, 0), rockMat); rk.position.set(rx, 0.08, rz); rk.rotation.set(rnd() * 3, rnd() * 3, 0); rk.scale.y = 0.7; scene.add(rk);
    }
    /* ── 유리 지오데식 돔 ── */
    const domeG = new THREE.Group(); domeG.position.set(-3.4, 0, -2.4); scene.add(domeG);
    cyl(1.98, 2.05, 0.28, std({ color: 0x9aa0ac, roughness: 0.6, metalness: 0.3 }), 0, 0.14, 0, 28, domeG);
    const domeGlass = addM(Sg(1.88, 26, 18), std({ color: 0xa8dcff, transparent: true, opacity: 0.24, roughness: 0.12, metalness: 0.25, depthWrite: false }), 0, 0.95, 0, 0, 0, 0, domeG);
    const domeFrame = addM(new THREE.IcosahedronGeometry(1.9, 1), bas({ color: 0xcfeaff, wireframe: true, transparent: true, opacity: 0.55 }), 0, 0.95, 0, 0, 0, 0, domeG);
    const domeLight = new THREE.PointLight(0xffd08a, 22, 10, 2); domeLight.position.set(0, 1.3, 0); domeG.add(domeLight);
    /* 돔 속 나무·집 */
    [[-0.6, 0.5], [0.45, 0.3], [0.1, -0.5]].forEach((tr, i) => {
      const trunk = new THREE.Mesh(Cg(0.05, 0.07, 0.4, 8), std({ color: 0x6a4a2a, roughness: 0.9 })); trunk.position.set(tr[0], 0.5, tr[1]); domeG.add(trunk);
      const leaf = new THREE.Mesh(Sg(0.32, 12, 10), std({ color: 0x3fa55b, emissive: 0x1b5a2e, emissiveIntensity: 0.5, roughness: 0.75 })); leaf.position.set(tr[0], 0.86 + (i % 2) * 0.08, tr[1]); domeG.add(leaf);
    });
    box(0.6, 0.42, 0.5, std({ color: 0xe8e2d6, roughness: 0.7 }), 0.9, 0.21, -0.5, domeG);
    box(0.64, 0.06, 0.56, std({ color: 0xd97a3a, roughness: 0.6 }), 0.9, 0.45, -0.5, domeG);
    /* ── 대형 3D 로켓 & 발사대 ── */
    const padG = new THREE.Group(); padG.position.set(3.1, 0, -1.4); scene.add(padG);
    const metalD = std({ color: 0x3c4250, roughness: 0.45, metalness: 0.55 });
    box(2.7, 0.26, 2.7, metalD, 0, 0.13, 0, padG);
    box(2.9, 0.08, 0.5, std({ color: 0xd9a23a, roughness: 0.6, metalness: 0.4 }), 0, 0.3, 1.1, padG);
    box(2.9, 0.08, 0.5, std({ color: 0xd9a23a, roughness: 0.6, metalness: 0.4 }), 0, 0.3, -1.1, padG);
    const rocketWhite = std({ color: 0xf2f2f4, roughness: 0.4, metalness: 0.25, emissive: 0x30303a, emissiveIntensity: 0.25 });
    const rocketOrange = std({ color: 0xf07a2e, roughness: 0.5, metalness: 0.15, emissive: 0x5a2608, emissiveIntensity: 0.4 });
    const rocketDark = std({ color: 0x2b303a, roughness: 0.5, metalness: 0.5 });
    const rocketG = new THREE.Group(); rocketG.position.set(0, 0.35, 0); padG.add(rocketG);
    cyl(0.58, 0.64, 2.9, rocketWhite, 0, 1.9, 0, 20, rocketG);
    cyl(0.61, 0.61, 0.34, rocketOrange, 0, 1.05, 0, 20, rocketG);
    cyl(0.6, 0.6, 0.12, rocketOrange, 0, 2.5, 0, 20, rocketG);
    addM(new THREE.ConeGeometry(0.58, 1.0, 20), rocketOrange, 0, 3.85, 0, 0, 0, 0, rocketG);
    addM(new THREE.ConeGeometry(0.33, 0.42, 14), rocketDark, 0, 0.32, 0, Math.PI, 0, 0, rocketG);
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * Math.PI * 2 + Math.PI / 4;
      const fin = addM(Bg(0.07, 0.72, 0.42), rocketOrange, Math.sin(a) * 0.6, 0.62, Math.cos(a) * 0.6, 0, a, 0, rocketG);
      fin.rotation.z = 0;
    }
    [-0.78, 0.78].forEach((bx) => {
      cyl(0.2, 0.22, 1.75, rocketWhite, bx, 1.35, 0, 14, rocketG);
      addM(new THREE.ConeGeometry(0.2, 0.42, 12), rocketOrange, bx, 2.42, 0, 0, 0, 0, rocketG);
    });
    /* 발사대 타워 */
    const towX = 1.5;
    [[-0.28, -0.28], [-0.28, 0.28], [0.28, -0.28], [0.28, 0.28]].forEach((p) => cyl(0.06, 0.06, 5.0, metalD, towX + p[0], 2.5, p[1], 8, padG));
    for (let i = 1; i <= 5; i++) box(0.64, 0.06, 0.64, metalD, towX, i * 0.95, 0, padG);
    box(0.8, 0.14, 0.7, metalD, towX - 0.2, 4.55, 0, padG);
    box(0.9, 0.08, 0.12, metalD, towX - 0.72, 3.3, 0, padG);
    sph(0.1, bas({ color: 0xff5040 }), towX, 5.25, 0, 1, 1, 1, padG);
    cyl(0.03, 0.05, 0.55, metalD, towX, 5.0, 0, 6, padG);
    /* 발사 불꽃·연기 */
    const flameMat = bas({ color: 0xffa040, transparent: true, opacity: 0.95, blending: THREE.AdditiveBlending, depthWrite: false });
    const flameCone = addM(new THREE.ConeGeometry(0.45, 1.5, 14), flameMat, 0, 0.35, 0, Math.PI, 0, 0, rocketG); flameCone.visible = false;
    const flameCore = addM(new THREE.ConeGeometry(0.22, 0.9, 12), bas({ color: 0xfff2c0, transparent: true, opacity: 0.95, blending: THREE.AdditiveBlending, depthWrite: false }), 0, 0.42, 0, Math.PI, 0, 0, rocketG); flameCore.visible = false;
    const smokeMat = bas({ map: glowT, color: 0xe8e2dc, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false });
    const smokes = [];
    for (let i = 0; i < 10; i++) { const sm = addM(new THREE.PlaneGeometry(1.1, 1.1), smokeMat.clone(), 0, 0.4, 0, 0, 0, 0, padG); sm.visible = false; smokes.push({ m: sm, ph: i * 0.37, a: (i / 10) * Math.PI * 2 }); }
    /* 낙하산 (실패 연출) */
    const chuteG = new THREE.Group(); chuteG.visible = false; scene.add(chuteG);
    const chuteCanopy = addM(new THREE.SphereGeometry(1.15, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), std({ color: 0xff8a4a, roughness: 0.7, emissive: 0x5a2408, emissiveIntensity: 0.4, side: THREE.DoubleSide }), 0, 1.6, 0, 0, 0, 0, chuteG);
    chuteCanopy.scale.set(1, 0.55, 1);
    for (let i = 0; i < 4; i++) { const a = (i / 4) * Math.PI * 2; const ln = addM(Cg(0.015, 0.015, 1.55, 4), bas({ color: 0xeee8de }), Math.cos(a) * 0.5, 0.8, Math.sin(a) * 0.5, 0, 0, 0, chuteG); ln.rotation.z = Math.cos(a) * 0.45; ln.rotation.x = -Math.sin(a) * 0.45; }
    /* ── 화성 탐사 로버 ── */
    const roverG = new THREE.Group(); roverG.position.set(-1.6, 0, 2.2); roverG.rotation.y = 0.5; scene.add(roverG);
    box(0.9, 0.3, 1.25, std({ color: 0xe6e2d8, roughness: 0.5, metalness: 0.2 }), 0, 0.42, 0, roverG);
    box(0.98, 0.08, 1.3, std({ color: 0xc8c2b4, roughness: 0.6 }), 0, 0.6, 0, roverG);
    box(0.5, 0.05, 0.55, std({ color: 0x2a4a9a, roughness: 0.3, metalness: 0.4, emissive: 0x1a2c5a, emissiveIntensity: 0.4 }), 0, 0.68, -0.25, roverG);
    [-0.55, 0, 0.55].forEach((wz) => { [-0.54, 0.54].forEach((wx) => { const wh = cyl(0.18, 0.18, 0.14, std({ color: 0x22242a, roughness: 0.7 }), wx, 0.18, wz, 14, roverG); wh.rotation.z = Math.PI / 2; }); });
    cyl(0.035, 0.04, 0.8, rocketDark, 0, 0.98, 0.38, 8, roverG);
    box(0.22, 0.14, 0.18, std({ color: 0xd9d4c8, roughness: 0.5 }), 0, 1.42, 0.38, roverG);
    sph(0.06, bas({ color: 0x9fe0ff }), 0, 1.42, 0.49, 1, 1, 0.5, roverG);
    /* ── 녹색 상승 차트 홀로그램 (BTC 실시간) ── */
    const holoCv = document.createElement('canvas'); holoCv.width = 320; holoCv.height = 200;
    const holoCtx = holoCv.getContext('2d');
    const holoTex = new THREE.CanvasTexture(holoCv);
    try { if (THREE.SRGBColorSpace) holoTex.colorSpace = THREE.SRGBColorSpace; } catch (_) {}
    const holoMat = bas({ map: holoTex, transparent: true, opacity: 0.95, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
    const holoPos = { x: -2.55, y: 2.9, z: -0.75 };
    const holo = addM(new THREE.PlaneGeometry(2.9, 1.8), holoMat, holoPos.x, holoPos.y, holoPos.z, 0, 0.52, 0);
    const holoFrameMat = new THREE.LineBasicMaterial({ color: 0x6bffb0, transparent: true, opacity: 0.85 });
    const holoFrame = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(3.0, 1.9, 0.04)), holoFrameMat);
    holoFrame.position.copy(holo.position); holoFrame.rotation.y = holo.rotation.y; scene.add(holoFrame);
    const holoGlowMat = new THREE.SpriteMaterial({ map: glowT, color: 0x5cffb0, transparent: true, opacity: 0.35, depthWrite: false, blending: THREE.AdditiveBlending });
    const holoGlow = new THREE.Sprite(holoGlowMat); holoGlow.scale.set(5.2, 3.6, 1); holoGlow.position.copy(holo.position); scene.add(holoGlow);
    let holoSig = '';
    function drawHolo() {
      const x = holoCtx, w = 320, h = 200;
      x.clearRect(0, 0, w, h);
      x.fillStyle = 'rgba(3,24,14,.6)'; x.fillRect(0, 0, w, h);
      x.strokeStyle = 'rgba(90,255,170,.24)'; x.lineWidth = 1;
      for (let i = 0; i <= 8; i++) { x.beginPath(); x.moveTo((i * w) / 8, 0); x.lineTo((i * w) / 8, h); x.stroke(); }
      for (let i = 0; i <= 5; i++) { x.beginPath(); x.moveTo(0, (i * h) / 5); x.lineTo(w, (i * h) / 5); x.stroke(); }
      const ch = (S && S.chart) || {}; const hist = (ch.hist && ch.hist.length >= 2) ? ch.hist.slice(-48) : [1, 1.25, 1.1, 1.5, 1.42, 1.9, 2.05, 2.5, 2.85, 3.2, 3.6];
      let mn = Math.min.apply(null, hist), mx = Math.max.apply(null, hist); if (mx - mn < 1e-9) mx = mn + 1;
      const grad = x.createLinearGradient(0, h - 40, 0, 20); grad.addColorStop(0, 'rgba(98,255,176,0)'); grad.addColorStop(1, 'rgba(98,255,176,.35)');
      x.strokeStyle = '#62ffb0'; x.lineWidth = 4; x.lineJoin = 'round'; x.beginPath();
      hist.forEach((v, i) => { const px = 12 + (i / (hist.length - 1)) * (w - 24); const py = h - 44 - ((v - mn) / (mx - mn)) * (h - 78); if (i === 0) x.moveTo(px, py); else x.lineTo(px, py); });
      x.stroke();
      x.lineTo(w - 12, h - 32); x.lineTo(12, h - 32); x.closePath(); x.fillStyle = grad; x.fill();
      /* 상승 화살표 */
      x.strokeStyle = '#b8ffda'; x.lineWidth = 3; x.beginPath(); x.moveTo(w - 60, 58); x.lineTo(w - 24, 24); x.lineTo(w - 24, 46); x.moveTo(w - 24, 24); x.lineTo(w - 46, 24); x.stroke();
      x.fillStyle = '#c8ffe4'; x.font = '800 17px ' + FONT; x.textAlign = 'left';
      const pr = Number(ch.price);
      x.fillText(isFinite(pr) && pr > 0 ? ('BTC ₩' + Math.round(pr).toLocaleString()) : 'BTC', 12, 27);
      const pc = Number(ch.pc);
      if (isFinite(pc)) { x.fillStyle = pc >= 0 ? '#8dffb6' : '#ff8a8a'; x.font = '900 20px ' + FONT; x.textAlign = 'right'; x.fillText((pc > 0 ? '+' : '') + pc.toFixed(2) + '%', w - 12, 28); }
      x.fillStyle = 'rgba(150,255,205,.85)'; x.font = '700 12px ' + FONT; x.textAlign = 'left'; x.fillText('▲ MARS ORBIT', 12, h - 10);
      holoTex.needsUpdate = true;
    }
    drawHolo();
    /* ── 조명 ── */
    const amb = new THREE.AmbientLight(0x7680b4, 1.0); scene.add(amb);
    const hemi = new THREE.HemisphereLight(0x9a8ad0, 0x2a1008, 0.85); scene.add(hemi);
    const sun = new THREE.DirectionalLight(0xffb488, 1.9); sun.position.set(-8, 13, 6); scene.add(sun);
    const padL = new THREE.PointLight(0xffa25a, 16, 12, 2); padL.position.set(3.1, 1.6, 0.8); scene.add(padL);
    const domeL2 = new THREE.PointLight(0x9fd8ff, 8, 9, 2); domeL2.position.set(-2.1, 1.6, -1.2); scene.add(domeL2);
    const pChar = new THREE.PointLight(0xffe0c2, 4.5, 6.0, 2); scene.add(pChar);
    /* ── 아바타 (tr3BuildAvatar + 우주 헬멧) ── */
    const avatar = tr3BuildAvatar(THREE, scene, { isMe: true, sex: 'male' });
    const helmet = addM(Sg(0.46, 22, 16), std({ color: 0xcfeaff, transparent: true, opacity: 0.2, roughness: 0.12, metalness: 0.3, depthWrite: false }), 0, 0.3, 0, 0, 0, 0, avatar.head);
    const helmetRing = addM(new THREE.TorusGeometry(0.24, 0.05, 8, 20), std({ color: 0xc8ccd6, roughness: 0.35, metalness: 0.6 }), 0, -0.1, 0, Math.PI / 2, 0, 0, avatar.head);
    const pack = box(0.42, 0.5, 0.22, std({ color: 0xdfe3ea, roughness: 0.45, metalness: 0.25 }), 0, 0.3, -0.34, avatar.body);
    const packLight = box(0.16, 0.08, 0.03, bas({ color: 0x7fe0ff }), 0, 0.42, -0.46, avatar.body);
    /* v4.10.1 · 화성 NPC 2명 — 각자 랜덤 코디(의상·머리색·액세서리) */
    const marsNpcs = [{ x: 0.9, z: -0.7, dir: 2.4, sex: 'male' }, { x: -1.9, z: 1.0, dir: -0.6, sex: 'female' }].map((d, i) => {
      const r = tr3BuildAvatar(THREE, scene, { isMe: false, sex: d.sex, style: avRandNpcStyle(i + 71) });
      r.g.position.set(d.x, 0, d.z); r.g.rotation.y = d.dir;
      const hel = addM(Sg(0.45, 20, 14), std({ color: 0xcfeaff, transparent: true, opacity: 0.18, roughness: 0.12, metalness: 0.3, depthWrite: false }), 0, 0.3, 0, 0, 0, 0, r.head);
      return { rig: r, ph: i * 1.7 + 0.4 };
    });
    /* 낙하산 덮개 (캐릭터용) */
    const meChute = new THREE.Group(); meChute.visible = false; scene.add(meChute);
    const meChuteCanopy = addM(new THREE.SphereGeometry(0.95, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), std({ color: 0xffd06a, roughness: 0.7, emissive: 0x6a4a10, emissiveIntensity: 0.4, side: THREE.DoubleSide }), 0, 0.9, 0, 0, 0, 0, meChute);
    meChuteCanopy.scale.set(1, 0.55, 1);
    /* ── 날씨 리그 ── */
    const wRig = spWeatherRig(THREE, scene, { getMode: function () { return S.weather || 'clear'; }, renderer: renderer, exposure: renderer.toneMappingExposure, rainBox: { x0: -7, x1: 7, y0: 0.5, y1: 12, z0: -6, z1: 6 }, fwBox: { x0: -4.5, x1: 4.5, y0: 5.5, y1: 9.5, z0: -4, z1: 3 } });
    /* ── 카메라 (구역 줌인 + v4.10.1 자유 카메라 fcCam) ── */
    const CAM = {
      overview: { tx: 0.15, ty: 2.2, tz: 0.35, az: 0.62, el: 0.56, dist: 20.5, fov: 32 },
      pad: { tx: 2.7, ty: 2.6, tz: -1.1, az: 0.48, el: 0.36, dist: 11.0, fov: 34 },
      dome: { tx: -2.8, ty: 1.3, tz: -1.8, az: 0.5, el: 0.48, dist: 10.6, fov: 34 },
      rover: { tx: -1.5, ty: 0.8, tz: 2.2, az: 0.3, el: 0.5, dist: 8.6, fov: 34 },
    };
    const cam = Object.assign({}, CAM.overview);
    let lastGoal = '';
    const fcCam = spFreeCam(THREE, canvas, { minAbs: 3.2, maxAbs: 32 });
    const fbPos = new THREE.Vector3(); const fbTgt = new THREE.Vector3();
    function fitCam() {
      const c = CAM[lastGoal] || CAM.overview;
      const a = D.w / Math.max(1, D.h);
      let dist = c.dist;
      if (a < 1.333) dist *= Math.min(2.1, 1.333 / a);
      return { tx: c.tx, ty: c.ty, tz: c.tz, az: c.az, el: clamp(c.el, 0.12, 1.25), dist: dist, fov: c.fov };
    }
    function applyCam() {
      const d = { x: Math.sin(cam.az) * Math.cos(cam.el), y: Math.sin(cam.el), z: Math.cos(cam.az) * Math.cos(cam.el) };
      camera.position.set(cam.tx + d.x * cam.dist, cam.ty + d.y * cam.dist, cam.tz + d.z * cam.dist);
      camera.lookAt(cam.tx, cam.ty, cam.tz);
      fbPos.copy(camera.position); fbTgt.set(cam.tx, cam.ty, cam.tz);
      if (camera.fov !== cam.fov) camera.fov = cam.fov;
      camera.aspect = D.w / Math.max(1, D.h);
      camera.updateProjectionMatrix();
    }
    /* 바닥 탭 이동 (회전·틸트·줌은 spFreeCam 이 처리) */
    let drag = null;
    const ray = new THREE.Raycaster(); const ndc = new THREE.Vector2();
    canvas.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, moved: 0, t: performance.now(), pid: e.pointerId }; });
    canvas.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.pid) return;
      const dx = e.clientX - drag.lx, dy = e.clientY - drag.ly;
      drag.lx = e.clientX; drag.ly = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
    });
    const endDrag = (e) => {
      if (!drag || (e && e.pointerId !== undefined && e.pointerId !== drag.pid)) return;
      const moved = drag.moved, dur = performance.now() - drag.t; drag = null;
      if (moved < 9 && dur < 600 && e) {
        try {
          const r = canvas.getBoundingClientRect();
          ndc.x = ((e.clientX - r.left) / r.width) * 2 - 1; ndc.y = -((e.clientY - r.top) / r.height) * 2 + 1;
          ray.setFromCamera(ndc, camera);
          const o2 = ray.ray.origin, dir = ray.ray.direction;
          if (dir.y < -0.001) {
            const tt = -o2.y / dir.y; const wx = o2.x + dir.x * tt, wz = o2.z + dir.z * tt;
            if (wx > -4.6 && wx < 4.6 && wz > -3.3 && wz < 4.6 && typeof S.onFloorTap === 'function') S.onFloorTap(wx, wz);
          }
        } catch (_) {}
      }
    };
    canvas.addEventListener('pointerup', endDrag);
    canvas.addEventListener('pointercancel', () => { drag = null; });
    /* ── 아바타 포즈 ── */
    function poseAvatar(dt) {
      const t = S.time, pl = S.player, pose = pl.pose;
      const a = avatar._a;
      const blink = ((t * 0.71 + 1.3) % 3.9) < 0.11 ? 0.08 : 1;
      const T2 = { lean: 0, headX: 0, headY: Math.sin(t * 0.55) * 0.15, aLx: Math.sin(t * 1.2) * 0.05, aLz: 0.1, aRx: -Math.sin(t * 1.2) * 0.05, aRz: -0.1, lLx: 0, lLz: 0.02, lRx: 0, lRz: -0.02, rotZ: 0, y: 0, eye: blink, blush: 0, bob: 0 };
      let yOff = 0;
      const lowG = !!S.lowG;
      if (pl.moving) {
        const sw = Math.sin(pl.walk);
        T2.lLx = sw * 0.6; T2.lRx = -sw * 0.6; T2.aLx = -sw * 0.5; T2.aRx = sw * 0.5; T2.lean = 0.07; T2.headY = 0;
        if (lowG) { T2.bob = Math.abs(Math.sin(pl.walk * 0.75)) * 0.22; yOff = Math.abs(Math.sin(pl.walk * 0.75)) * 0.42; }
        else T2.bob = Math.abs(Math.sin(pl.walk)) * 0.05;
      }
      if (pose === 'jump') { T2.aLx = -1.15 + Math.sin(t * 6) * 0.4; T2.aRx = -1.15 - Math.sin(t * 6) * 0.4; T2.lLx = -0.45; T2.lRx = 0.3; T2.lean = -0.04; yOff = Math.abs(Math.sin(t * 3.1)) * 0.55; T2.eye = 1; }
      else if (pose === 'rest') { T2.lLx = -1.45; T2.lRx = -1.45; T2.lLz = 0.1; T2.lRz = -0.1; T2.y = -0.32; T2.aLx = -0.42; T2.aRx = -0.42; T2.headX = 0.12; T2.eye = 0.35 + 0.25 * Math.abs(Math.sin(t * 0.8)); }
      else if (pose === 'watch') { T2.headX = 0.12; T2.lean = 0.08; T2.aLx = -0.35; T2.aRx = -0.35; }
      /* 낙하산 강하 */
      const chAge = (S.chuteT !== undefined && S.chuteT >= 0) ? (t - S.chuteT) : -1;
      if (chAge >= 0 && chAge < 3.0) { const ck = 1 - chAge / 3.0; yOff += 6.2 * ck * ck; T2.aLx = -2.75; T2.aRx = -2.75; T2.aLz = 0.2; T2.aRz = -0.2; T2.lLx = Math.sin(t * 5) * 0.4; T2.lRx = -Math.sin(t * 5) * 0.4; }
      const k = Math.min(1, dt * 10);
      for (const key in T2) a[key] += (T2[key] - a[key]) * (key === 'rotZ' ? Math.min(1, dt * 7) : k);
      const g = avatar.g;
      g.position.set(pl.x, yOff + a.y + a.bob, pl.z);
      pChar.position.set(pl.x + Math.sin(pl.dir) * 1.15 + Math.cos(pl.dir) * 0.55, yOff + 2.15 + a.y, pl.z + Math.cos(pl.dir) * 1.15 - Math.sin(pl.dir) * 0.55);
      g.rotation.y = pl.dir; g.rotation.z = a.rotZ;
      avatar.body.rotation.x = a.lean; avatar.body.position.y = 0.56;
      avatar.head.rotation.x = a.headX; avatar.head.rotation.y = a.headY;
      avatar.armL.rotation.x = a.aLx; avatar.armL.rotation.z = a.aLz; avatar.armR.rotation.x = a.aRx; avatar.armR.rotation.z = a.aRz;
      avatar.legL.rotation.x = a.lLx; avatar.legL.rotation.z = a.lLz; avatar.legR.rotation.x = a.lRx; avatar.legR.rotation.z = a.lRz;
      for (let i = 0; i < avatar.eyes.length; i++) avatar.eyes[i].scale.y = Math.max(0.07, a.eye);
      avatar.shadow.visible = true;
      pChar.intensity = 4.5;
      meChute.visible = chAge >= 0 && chAge < 3.0;
      if (meChute.visible) { meChute.position.set(pl.x, yOff + 2.9, pl.z); meChute.rotation.y = pl.dir; }
    }
    const api = {
      mode: 'webgl', gl: renderer.getContext(),
      resize(w, h) { D.w = Math.max(1, w); D.h = Math.max(1, h); renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1)); renderer.setSize(D.w, D.h, false); },
      project(x, y, z) { const v = new THREE.Vector3(x, y, z).project(camera); return { x: (v.x * 0.5 + 0.5) * D.w, y: (-v.y * 0.5 + 0.5) * D.h, visible: v.z > -1 && v.z < 1 }; },
      setSex(sex) { tr3SetSex(avatar, sex); },
      setStyle(st) { try { avApplyStyle3(avatar, st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { const m = avatar._mats; return { cloth: m.charcoal.color.getHexString(), cream: m.cream.color.getHexString(), hair: m.hair.color.getHexString(), gold: m.gold.color.getHexString(), acc: { headset: avatar.accHeadset.visible, glasses: avatar.accGlasses.visible, sun: avatar.accSun.visible, crown: avatar.accCrown.visible } }; },
      camZoom(f) { fcCam.zoomBy(f); },
      camReset() { fcCam.reset(); },
      camState() { return { yaw: Math.round(fcCam.yaw * 100) / 100, pitch: Math.round(fcCam.pitch * 100) / 100, zoom: Math.round(fcCam.zoom * 100) / 100 }; },
      getYaw() { return fcCam.getYaw(); },
      dispose() { try { renderer.dispose(); } catch (_) {} },
      snap() { try { api.render(0.016); } catch (_) {} return canvas; },
      setCam(g) { if (CAM[g]) S.camGoal = g; },
      dbg() { return { g: avatar.g.position.toArray().map((x) => Math.round(x * 100) / 100), cam: { dist: Math.round(cam.dist * 10) / 10, az: Math.round(cam.az * 100) / 100 }, npcs: marsNpcs.length, npcStyles: marsNpcs.map((n) => n.rig._style) }; },
      get weatherMode() { return wRig.mode; },
      render(dt) {
        const t = S.time, d = dt || 0.016;
        if (lastGoal !== S.camGoal) { lastGoal = S.camGoal; }
        const tg = fitCam(), kc = 1 - Math.exp(-d * 3.0);
        cam.tx += (tg.tx - cam.tx) * kc; cam.ty += (tg.ty - cam.ty) * kc; cam.tz += (tg.tz - cam.tz) * kc;
        cam.az += (tg.az - cam.az) * kc; cam.el += (tg.el - cam.el) * kc; cam.dist += (tg.dist - cam.dist) * kc; cam.fov += (tg.fov - cam.fov) * kc;
        applyCam();
        fcCam.update(d);
        poseAvatar(d);
        /* 화성 NPC들 — 살랑살랑 대기 모션 */
        for (let i = 0; i < marsNpcs.length; i++) {
          const np = marsNpcs[i], rr = np.rig;
          rr.g.position.y = Math.abs(Math.sin(t * 1.3 + np.ph)) * 0.03;
          rr.head.rotation.y = Math.sin(t * 0.55 + np.ph) * 0.38;
          rr.head.rotation.x = 0.04 * Math.sin(t * 0.9 + np.ph);
          rr.armL.rotation.x = Math.sin(t * 1.05 + np.ph) * 0.14; rr.armR.rotation.x = -Math.sin(t * 1.05 + np.ph) * 0.14;
        }
        earth.rotation.y = t * 0.04; earthGlowMat.opacity = 0.55 + 0.08 * Math.sin(t * 1.1);
        /* 홀로그램 — 실시간 BTC 차트 */
        const ch = S.chart || {}; const sig = (ch.price || 0) + '|' + (ch.pc || 0) + '|' + ((ch.hist && ch.hist.length) || 0) + '|' + Math.round(t * 2);
        if (sig !== holoSig) { holoSig = sig; drawHolo(); }
        holo.position.y = holoPos.y + Math.sin(t * 1.4) * 0.08; holoFrame.position.y = holo.position.y; holoGlow.position.y = holo.position.y;
        holoMat.opacity = 0.82 + 0.16 * Math.sin(t * 3.1); holoFrameMat.opacity = 0.65 + 0.3 * Math.sin(t * 2.4);
        holoGlowMat.opacity = 0.26 + 0.12 * Math.sin(t * 2.2);
        /* 로버 — 구경 오면 살짝 인사 */
        roverG.rotation.y = 0.5 + ((S.roverT !== undefined && S.roverT >= 0 && t - S.roverT < 3) ? Math.sin((t - S.roverT) * 3.4) * 0.25 : 0);
        const rvG = (S.player.pose === 'watch') ? Math.sin(t * 4.9) * 0.05 : 0; roverG.position.y = rvG;
        /* 로켓 발사 / 추락 */
        const lAge = (S.launchT !== undefined && S.launchT >= 0) ? (t - S.launchT) : -1;
        const cAge = (S.crashT !== undefined && S.crashT >= 0) ? (t - S.crashT) : -1;
        let rY = 0.35, rTilt = 0;
        const flying = lAge >= 0 && lAge < 12;
        if (lAge >= 0) {
          if (lAge < 12) { const u = lAge; rY = 0.35 + Math.max(0, u - 0.35) * (1.6 + u * 1.7); rTilt = Math.min(0.22, u * 0.04); }
        }
        if (cAge >= 0 && cAge < 6) {
          rTilt = cAge < 1.2 ? cAge * 0.45 : 0.5 * Math.exp(-(cAge - 1.2) * 1.4);
          rY = 0.35 - Math.min(0.35, Math.max(0, cAge - 0.4) * 0.35);
        }
        rocketG.position.y = rY; rocketG.rotation.z = rTilt;
        const showFlame = flying && lAge > 0.25 && lAge < 6;
        flameCone.visible = showFlame; flameCore.visible = showFlame;
        if (showFlame) { const fk = 1 + 0.25 * Math.sin(t * 18); flameCone.scale.set(1 + 0.1 * Math.sin(t * 13), fk, 1 + 0.1 * Math.cos(t * 15)); flameCore.scale.set(1, 0.9 + 0.2 * Math.sin(t * 21), 1); }
        for (let i = 0; i < smokes.length; i++) {
          const sm = smokes[i];
          if (!(flying && lAge > 0.2 && lAge < 5)) { sm.m.visible = false; continue; }
          const k2 = ((lAge * 0.5 + sm.ph) % 1);
          sm.m.visible = true; sm.m.position.set(Math.cos(sm.a) * (0.6 + k2 * 1.8), 0.35 + k2 * 1.5, Math.sin(sm.a) * (0.6 + k2 * 1.8));
          const sc = 0.8 + k2 * 2.0; sm.m.scale.set(sc, sc, 1); sm.m.material.opacity = (1 - k2) * 0.55; sm.m.lookAt(camera.position);
        }
        const chGOn = cAge >= 0 && cAge < 6;
        chuteG.visible = chGOn;
        if (chGOn) { chuteG.position.set(3.1 + Math.sin(cAge * 1.4) * 0.5, 0.35 + rY + 2.2 + Math.sin(t * 2.2) * 0.1, -1.4 + Math.cos(cAge * 1.1) * 0.4); chuteG.rotation.z = Math.sin(t * 1.8) * 0.12; }
        padL.intensity = 14 + 8 * Math.sin(t * 2.1) + (flying ? 40 : 0);
        domeL2.intensity = 7 + 2 * Math.sin(t * 1.7);
        wRig.update(d, t);
        fcCam.apply(camera, fbPos, fbTgt);
        renderer.render(scene, camera);
      },
    };
    return api;
  }

  function mountMars(host, opts) {
    const o = opts || {};
    host.classList.add('w480-sp-scene', 'w480-mars-host');
    host.innerHTML = `
      <div class="w480-pr-3d w480-sp-stage w480-mars-stage">
        <canvas class="w480-pr-cv" aria-label="${esc(T('spMarsTtl'))}"></canvas>
        <div class="w480-pr-tags">
          <div class="w480-pr-tag w480-pr-tag-me w480-mars-tag"><span></span></div>
          <div class="w480-pr-bub w480-mars-bub"></div>
        </div>
        <div class="w480-mars-chip"><span>${esc(T('marsChip'))}</span></div>
        <div class="w480-pr-joy" role="application" aria-label="${esc(T('chJoy'))}"><span class="w480-pr-joy-base" aria-hidden="true"></span><div class="w480-pr-joy-knob"></div></div>
        <div class="w480-pr-3dhint">${esc(T('marsHint'))}</div>
        <div class="w480-pr-3dload">${esc(T('marsLoading'))}</div>
        <div class="w480-game w480-rocket" hidden>
          <div class="w480-game-hd"><b>🚀 <span class="w480-rocket-ttl"></span></b><button type="button" class="w480-game-x w480-rocket-x" aria-label="${esc(T('marsGameClose'))}">✕</button></div>
          <p class="w480-game-sub w480-rocket-sub"></p>
          <div class="w480-rocket-count">T-3</div>
          <div class="w480-rocket-gauge"><div class="w480-rocket-zone"></div><div class="w480-rocket-ptr"></div><span class="w480-rocket-lbl">${esc(T('marsFuel'))}</span></div>
          <div class="w480-rocket-foot"><button type="button" class="w480-rocket-tap">${esc(T('marsGameTap'))}</button></div>
          <div class="w480-rocket-res" hidden><b></b><p></p><div class="w480-rocket-res-act"><button type="button" class="w480-rocket-again">${esc(T('marsGameAgain'))}</button><button type="button" class="w480-rocket-close">${esc(T('marsGameClose'))}</button></div></div>
        </div>
      </div>
      <div class="w480-sp-ctl w480-mars-ctl">
        <button type="button" class="w480-actbtn" data-mars="jump">🦘 <span>${esc(T('marsJump'))}</span></button>
        <button type="button" class="w480-actbtn" data-mars="rover">🤖 <span>${esc(T('marsRover'))}</span></button>
        <button type="button" class="w480-actbtn" data-mars="chute">🪂 <span>${esc(T('marsChute'))}</span></button>
        <button type="button" class="w480-actbtn" data-mars="rest">🌱 <span>${esc(T('marsRest'))}</span></button>
        <button type="button" class="w480-actbtn w480-mars-launchbtn" data-mars="launch">🚀 <span>${esc(T('marsLaunch'))}</span></button>
      </div>`;
    const stageEl = host.querySelector('.w480-mars-stage');
    const cv = host.querySelector('canvas');
    const tagEl = host.querySelector('.w480-mars-tag');
    const tagTxt = tagEl.querySelector('span');
    const bubEl = host.querySelector('.w480-mars-bub');
    const loadEl = host.querySelector('.w480-pr-3dload');
    const hintEl = host.querySelector('.w480-pr-3dhint');
    const mBtns = Array.prototype.slice.call(host.querySelectorAll('[data-mars]'));
    const joyEl = host.querySelector('.w480-mars-stage .w480-pr-joy');
    const joy = spBindJoy(joyEl);
    tagTxt.textContent = (o.getNick && o.getNick()) || T('chMe');
    let alive = true, view = null, raf = 0, lastNow = 0, visible = true, active = false, ro = null, io = null, chartTmr = 0, chartAcc = 0;
    const dims = { w: 320, h: 240 };
    const S = {
      time: 0, dt: 0.016, weather: 'clear', lowG: false,
      joy: { dx: 0, dy: 0, on: false }, keys: { up: false, down: false, left: false, right: false },
      act: '', actT: 0, pending: '', bub: '', bubUntil: -1,
      launchT: -1, crashT: -1, chuteT: -1, roverT: -1,
      chart: { price: NaN, pc: NaN, hist: [] },
      camGoal: 'overview', onFloorTap: null,
      player: { x: MARS_START.x, z: MARS_START.z, dir: MARS_START.dir, moving: false, walk: 0, pose: 'idle', path: [] },
    };
    function say(t) { S.bub = t; S.bubUntil = S.time + 3.4; }
    function mSyncBtns() {
      mBtns.forEach((b) => {
        const k = b.getAttribute('data-mars');
        let on = false;
        if (k === 'jump') on = S.act === 'jump';
        else if (k === 'rover') on = S.act === 'watch';
        else if (k === 'chute') on = S.chuteT >= 0 && (S.time - S.chuteT) < 3.0;
        else if (k === 'rest') on = S.player.pose === 'rest';
        else if (k === 'launch') on = RK.on;
        b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    /* ══ 🚀 로켓 발사 타이밍 게임 ══ */
    const rkEl = host.querySelector('.w480-rocket');
    const rkCountEl = host.querySelector('.w480-rocket-count');
    const rkPtrEl = host.querySelector('.w480-rocket-ptr');
    const rkRes = host.querySelector('.w480-rocket-res');
    const rkTtl = host.querySelector('.w480-rocket-ttl');
    const rkSub = host.querySelector('.w480-rocket-sub');
    const rkTapBtn = host.querySelector('.w480-rocket-tap');
    const RK = { on: false, phase: 'idle', t0: 0, ptr: 0, resultKey: '', score: 0 };
    function rkPtrAt() { const ph = ((S.time - RK.t0) * 1.05) % 2; return ph < 1 ? ph : 2 - ph; }
    function rkOpen() {
      if (RK.on) return;
      RK.on = true; RK.phase = 'count'; RK.t0 = S.time; RK.resultKey = ''; RK.score = 0;
      S.camGoal = 'pad';
      if (rkEl) {
        rkEl.hidden = false;
        if (rkTtl) rkTtl.textContent = T('marsGameTtl');
        if (rkSub) rkSub.textContent = T('marsGameSub');
        if (rkTapBtn) rkTapBtn.textContent = T('marsGameTap');
        const r1 = rkEl.querySelector('.w480-rocket-again'); if (r1) r1.textContent = T('marsGameAgain');
        const r2 = rkEl.querySelector('.w480-rocket-close'); if (r2) r2.textContent = T('marsGameClose');
      }
      if (rkRes) rkRes.hidden = true;
      if (rkCountEl) rkCountEl.hidden = false;
      say(T('marsRocketBub'));
      mSyncBtns();
    }
    function rkClose() { RK.on = false; RK.phase = 'idle'; if (rkEl) rkEl.hidden = true; S.camGoal = 'overview'; mSyncBtns(); }
    function rkJudge(v) {
      if (RK.phase !== 'gauge') return;
      const p2 = v === undefined ? rkPtrAt() : clamp(num(v), 0, 1);
      RK.ptr = p2;
      if (p2 >= 0.68 && p2 <= 0.86) {
        RK.resultKey = 'marsOrbit'; RK.score = 100;
        S.launchT = S.time; S.crashT = -1; spFxRocketGo(); toast(T('marsOrbit'), { ms: 3200 }); say(T('marsOrbitSub'));
        if (rkRes) { rkRes.querySelector('b').textContent = T('marsOrbit'); rkRes.querySelector('p').textContent = T('marsOrbitSub'); rkRes.hidden = false; }
      } else {
        RK.resultKey = 'marsCrash'; RK.score = 0;
        S.crashT = S.time; S.launchT = -1; spFxCrash(); toast(T('marsCrash'), { ms: 3000 }); say(T('marsCrashSub'));
        if (rkRes) { rkRes.querySelector('b').textContent = T('marsCrash'); rkRes.querySelector('p').textContent = T('marsCrashSub'); rkRes.hidden = false; }
      }
      RK.phase = 'result';
      if (rkCountEl) rkCountEl.hidden = true;
      mSyncBtns();
    }
    function rkStep(dt) {
      if (!RK.on) return;
      if (RK.phase === 'count') {
        const el = S.time - RK.t0, rem = Math.ceil(3 - el);
        if (rkCountEl) rkCountEl.textContent = rem > 0 ? T('marsCount', { n: rem }) : T('marsGo');
        if (el >= 3.15) { RK.phase = 'gauge'; RK.t0 = S.time; }
      } else if (RK.phase === 'gauge') {
        RK.ptr = rkPtrAt();
        if (rkPtrEl) rkPtrEl.style.left = (RK.ptr * 100).toFixed(2) + '%';
        if (S.time - RK.t0 > 7.5) rkJudge(0);
      }
    }
    if (rkTapBtn) rkTapBtn.addEventListener('click', function () { rkJudge(); });
    if (rkEl) {
      const rx = rkEl.querySelector('.w480-rocket-x'); if (rx) rx.addEventListener('click', rkClose);
      const rc = rkEl.querySelector('.w480-rocket-close'); if (rc) rc.addEventListener('click', rkClose);
      const ra = rkEl.querySelector('.w480-rocket-again'); if (ra) ra.addEventListener('click', function () { RK.on = false; rkOpen(); });
    }
    /* ── 액션 버튼 ── */
    function goSpot(key, pending) {
      const sp2 = MARS_SPOT[key]; if (!sp2) return;
      S.player.path = [{ x: sp2.x, z: sp2.z }]; S.pending = pending; S.player.pose = 'walk'; S.player.moving = true;
      S.act = ''; S.lowG = false; S.actT = 0;
    }
    mBtns.forEach((b) => b.addEventListener('click', () => {
      if (!alive) return;
      const k = b.getAttribute('data-mars');
      b.classList.add('tap'); setTimeout(() => b.classList.remove('tap'), 180);
      if (k === 'jump') {
        if (S.act === 'jump') { S.act = ''; S.lowG = false; S.player.pose = 'idle'; mSyncBtns(); return; }
        S.act = 'jump'; S.actT = 4.5; S.lowG = true; S.player.pose = 'jump'; S.player.path = []; S.pending = '';
        spFxSoftThud(210, 0.07); say(T('marsJumpBub')); S.camGoal = 'overview'; mSyncBtns(); return;
      }
      if (k === 'rover') {
        if (S.act === 'watch') { S.act = ''; S.player.pose = 'idle'; S.camGoal = 'overview'; mSyncBtns(); return; }
        goSpot('rover', 'rover'); S.camGoal = 'rover'; spFxSoftThud(150, 0.05); mSyncBtns(); return;
      }
      if (k === 'chute') {
        if (S.chuteT >= 0 && (S.time - S.chuteT) < 3.0) return;
        S.chuteT = S.time; S.act = 'chute'; S.actT = 3.0; S.lowG = false; S.player.path = []; S.pending = '';
        S.player.pose = 'idle'; spFxSoftThud(160, 0.08); say(T('marsChuteBub')); S.camGoal = 'overview'; mSyncBtns(); return;
      }
      if (k === 'rest') {
        if (S.player.pose === 'rest') { S.player.pose = 'idle'; S.act = ''; S.camGoal = 'overview'; mSyncBtns(); return; }
        goSpot('rest', 'rest'); S.camGoal = 'dome'; spFxSoftThud(140, 0.05); mSyncBtns(); return;
      }
      if (k === 'launch') { if (RK.on) rkClose(); else rkOpen(); return; }
    }));
    S.onFloorTap = (wx, wz) => {
      if (!alive || !active) return;
      if (marsCollides(wx, wz)) return;
      S.player.path = [{ x: clamp(wx, MARS_BOUNDS.xMin + 0.2, MARS_BOUNDS.xMax - 0.2), z: clamp(wz, MARS_BOUNDS.zMin + 0.2, MARS_BOUNDS.zMax - 0.2) }];
      S.pending = ''; S.act = ''; S.lowG = false; S.player.pose = 'walk'; S.player.moving = true; S.camGoal = 'overview';
      mSyncBtns();
    };
    /* ── 걸음 ── */
    function step(dt) {
      const p = S.player;
      if (S.actT > 0) { S.actT = Math.max(0, S.actT - dt); if (S.actT === 0 && S.act) { S.act = ''; S.lowG = false; if (p.pose === 'jump' || p.pose === 'chute') p.pose = 'idle'; mSyncBtns(); } }
      if (S.chuteT >= 0 && S.time - S.chuteT >= 3.0) { S.chuteT = -1; if (p.pose === 'idle') p.pose = 'idle'; }
      const ix = (joy.on ? joy.dx : 0) + (S.joy.on ? S.joy.dx : 0) + (S.keys.right ? 1 : 0) - (S.keys.left ? 1 : 0);
      const iz = (joy.on ? joy.dy : 0) + (S.joy.on ? S.joy.dy : 0) + (S.keys.down ? 1 : 0) - (S.keys.up ? 1 : 0);
      const m = Math.hypot(ix, iz);
      if (p.path && p.path.length) {
        const tg = p.path[0]; const dx = tg.x - p.x, dz = tg.z - p.z, d = Math.hypot(dx, dz);
        const sp3 = 2.8 * dt * (S.lowG ? 1.3 : 1);
        if (d <= sp3 + 0.02) {
          p.x = tg.x; p.z = tg.z; p.path.shift();
          if (!p.path.length) {
            p.moving = false;
            if (S.pending === 'rover') { S.pending = ''; S.act = 'watch'; S.player.pose = 'watch'; S.roverT = S.time; say(T('marsRoverBub')); spClack(0.06); }
            else if (S.pending === 'rest') { S.pending = ''; S.act = 'rest'; S.player.pose = 'rest'; say(T('marsRestBub')); spFxSoftThud(110, 0.06); }
            else p.pose = 'idle';
            mSyncBtns();
          }
        } else {
          p.x += (dx / d) * sp3; p.z += (dz / d) * sp3;
          p.dir += chAngleDelta(Math.atan2(dx, dz), p.dir) * Math.min(1, dt * 11);
          p.walk += dt * (S.lowG ? 7 : 9.5); p.moving = true;
        }
      } else if (m > 0.15 && p.pose !== 'rest' && S.act !== 'chute') {
        const k = Math.min(1, m) / m;
        const cyaw = (view && view.getYaw) ? view.getYaw() : 0;
        const iw = spJoyToWorld(ix * k, iz * k, cyaw);
        const dx = iw.x * (S.lowG ? 3.5 : 2.8) * dt, dz = iw.z * (S.lowG ? 3.5 : 2.8) * dt;
        if (!marsCollides(p.x + dx, p.z)) p.x += dx;
        if (!marsCollides(p.x, p.z + dz)) p.z += dz;
        p.dir += chAngleDelta(Math.atan2(iw.x, iw.z), p.dir) * Math.min(1, dt * 11);
        p.walk += dt * (S.lowG ? 7 : 9.5); p.moving = true;
        if (S.act === 'jump') { S.player.pose = 'jump'; } else if (p.pose !== 'jump') p.pose = 'walk';
      } else { p.moving = false; if (p.pose === 'walk') p.pose = 'idle'; }
      if (S.bub && S.time > S.bubUntil) S.bub = '';
    }
    /* ── BTC 실시간 차트 (홀로그램) ── */
    async function loadChart() {
      try {
        const q = await upbitTicker('KRW-BTC');
        if (!alive || !q) return;
        if (isNum(q.p)) {
          S.chart.price = q.p; if (isNum(q.pc)) S.chart.pc = q.pc;
          S.chart.hist.push(q.p); if (S.chart.hist.length > 60) S.chart.hist.shift();
        }
      } catch (_) {}
    }
    /* ── 키보드 (WASD/방향키) ── */
    const KEY_CODE = { KeyW: 'up', KeyS: 'down', KeyA: 'left', KeyD: 'right', ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };
    function isTyping(e) { const t = e && e.target; if (!t || !t.tagName) return false; const tag = t.tagName.toLowerCase(); return tag === 'input' || tag === 'textarea' || tag === 'select' || t.isContentEditable; }
    function onKeyDown(e) { if (!alive || !active || isTyping(e)) return; const k = KEY_CODE[e.code]; if (!k) return; S.keys[k] = true; if (e.code.indexOf('Arrow') === 0) { try { e.preventDefault(); } catch (_) {} } }
    function onKeyUp(e) { const k = KEY_CODE[e.code]; if (k) S.keys[k] = false; }
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    function resize() { if (!alive) return; const r = stageEl.getBoundingClientRect(); const w = Math.max(120, Math.round(r.width)), h = Math.max(120, Math.round(r.height)); dims.w = w; dims.h = h; if (view && view.resize) { try { view.resize(w, h); } catch (_) {} } }
    function updateLabels() {
      if (!view || !view.project) return;
      const p = S.player;
      const tp = view.project(p.x, 2.02, p.z);
      if (tp) {
        tagEl.style.visibility = 'visible';
        tagEl.style.transform = 'translate3d(' + tp.x.toFixed(1) + 'px,' + tp.y.toFixed(1) + 'px,0) translate(-50%,-100%)';
        const show = S.bub && S.time < S.bubUntil;
        if (show) {
          if (bubEl.textContent !== S.bub) bubEl.textContent = S.bub;
          const bp = view.project(p.x, 2.4, p.z);
          const lim = Math.min(92, dims.w / 2);
          const bx = Math.max(lim, Math.min(dims.w - lim, bp ? bp.x : tp.x));
          bubEl.style.transform = 'translate3d(' + bx.toFixed(1) + 'px,' + ((bp ? bp.y : tp.y - 30)).toFixed(1) + 'px,0) translate(-50%,-100%)';
          if (!bubEl.classList.contains('on')) bubEl.classList.add('on');
        } else if (bubEl.classList.contains('on')) bubEl.classList.remove('on');
      }
    }
    /* v4.10.1 · 근접 상호작용 플로팅 배지 (화성) */
    const poi = spMakePois(host.querySelector('.w480-pr-tags'));
    poi.set([
      { id: 'launch', x: 3.1, z: 1.25, y: 2.5, r: 2.2, label: function () { return T('envLaunch'); }, run: function () { rkOpen(); }, off: function () { return RK.on; } },
      { id: 'rover', x: -1.6, z: 2.2, y: 1.5, r: 2.0, label: function () { return T('envRover'); }, run: function () { if (S.act === 'watch') { S.act = ''; S.player.pose = 'idle'; S.camGoal = 'overview'; mSyncBtns(); } else { S.act = 'watch'; S.player.pose = 'watch'; S.roverT = S.time; say(T('marsRoverBub')); spClack(0.06); mSyncBtns(); } } },
      { id: 'dome', x: -1.25, z: -1.95, y: 1.7, r: 1.9, label: function () { return T('envDome'); }, run: function () { if (S.player.pose === 'rest') { S.player.pose = 'idle'; S.act = ''; S.camGoal = 'overview'; mSyncBtns(); } else { S.act = 'rest'; S.player.pose = 'rest'; S.player.path = []; S.pending = ''; S.camGoal = 'dome'; say(T('marsRestBub')); spFxSoftThud(110, 0.06); mSyncBtns(); } } },
    ]);
    function loop(now) {
      if (!alive) return;
      raf = requestAnimationFrame(loop);
      const dt = Math.min(0.05, Math.max(0.001, (now - lastNow) / 1000));
      lastNow = now;
      if (document.visibilityState === 'hidden') return;
      if (!active || !visible) return;
      S.time += dt; S.dt = dt;
      step(dt); rkStep(dt);
      if (view) { try { view.render(dt); } catch (_) {} }
      updateLabels();
      try { poi.update(S.player.x, S.player.z, view); } catch (_) {}
      chartAcc += dt; if (chartAcc > 5) { chartAcc = 0; loadChart(); }
    }
    loadThreeOnce().then((T3) => {
      if (!alive) return;
      if (T3 && webglOk()) { try { view = createMars3DView(T3, cv, S); } catch (err) { view = null; try { console.error('mars3d init fail: ' + (err && err.stack ? err.stack : err)); } catch (_) {} } }
      if (!view) { try { view = createMars2DView(cv, S); } catch (_) { view = null; } }
      if (!view) { if (loadEl) { loadEl.textContent = T('marsFail'); loadEl.classList.remove('off'); } return; }
      if (loadEl) loadEl.classList.add('off');
      resize();
      try { if (typeof ResizeObserver !== 'undefined') { ro = new ResizeObserver(() => resize()); ro.observe(stageEl); } } catch (_) {}
      try { if (typeof IntersectionObserver !== 'undefined') { io = new IntersectionObserver((es) => { visible = !!(es[0] && es[0].isIntersecting); if (visible) resize(); }, { threshold: 0.02 }); io.observe(stageEl); } } catch (_) {}
      window.addEventListener('resize', resize); window.addEventListener('orientationchange', resize);
      try { if (view.setSex) view.setSex(spSex()); } catch (_) {}
      lastNow = performance.now();
      raf = requestAnimationFrame(loop);
    });
    function capture() {
      if (!view) { toast(T('marsFail')); return null; }
      let snap = null; try { snap = view.snap ? view.snap() : null; } catch (_) { snap = null; }
      if (!snap || !snap.width || !snap.height) { toast(T('capFail')); return null; }
      let out = null;
      try {
        out = spaceCardCanvas(snap, {
          title: '🚀 ' + T('spMarsTtl'), badge: T('spCapBadge'),
          lines: [T('marsJump'), '· ' + T('marsLaunch')], foot: T('spMarsSub'),
          name: 'market-live-mars-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png',
          text: '🚀 ' + T('spMarsTtl') + '\n— https://chartlive.github.io/',
        });
      } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return null; }
      openWidgetCap(out.cv, out.name, out.text);
      return out;
    }
    const api = {
      el: host,
      getState() {
        const p = S.player;
        return {
          ready: !!view, mode: view ? view.mode : 'none', weather: S.weather, three: !!(view && view.mode === 'webgl'),
          act: S.act, actT: Math.round(S.actT * 10) / 10, lowG: !!S.lowG, bub: S.bub, bubOn: !!(S.bub && S.time < S.bubUntil),
          pose: p.pose, moving: !!p.moving, camGoal: S.camGoal,
          player: { x: Math.round(p.x * 100) / 100, z: Math.round(p.z * 100) / 100, dir: Math.round(p.dir * 100) / 100, pose: p.pose },
          chart: { price: S.chart.price, pc: S.chart.pc, n: S.chart.hist.length },
          launchAge: S.launchT >= 0 ? Math.round((S.time - S.launchT) * 10) / 10 : -1,
          crashAge: S.crashT >= 0 ? Math.round((S.time - S.crashT) * 10) / 10 : -1,
          chuteAge: S.chuteT >= 0 ? Math.round((S.time - S.chuteT) * 10) / 10 : -1,
          roverAge: S.roverT >= 0 ? Math.round((S.time - S.roverT) * 10) / 10 : -1,
          rocket: { on: !!RK.on, phase: RK.phase, ptr: Math.round(RK.ptr * 1000) / 1000, result: RK.resultKey, score: RK.score },
          dbg: view && view.dbg ? view.dbg() : null, weatherMode: (view && view.weatherMode) || 'clear', sex: spSex(),
          cam: (view && view.camState) ? view.camState() : null, poi: poi.active, style: avLoadStyle(),
        };
      },
      project(x, y, z) { return view && view.project ? view.project(x, y, z) : null; },
      resize() { try { resize(); } catch (_) {} },
      activate() { active = true; try { resize(); } catch (_) {} loadChart(); },
      deactivate() { active = false; S.keys.up = S.keys.down = S.keys.left = S.keys.right = false; },
      setSex(sex) { try { if (view && view.setSex) view.setSex(sex); } catch (_) {} },
      setWeather(mode) { S.weather = mode || 'clear'; },
      setStyle(st) { try { if (view && view.setStyle) view.setStyle(st || avLoadStyle()); } catch (_) {} },
      avatarInfo() { try { return (view && view.avatarInfo) ? view.avatarInfo() : null; } catch (_) { return null; } },
      camZoom(f) { try { if (view && view.camZoom) view.camZoom(f); } catch (_) {} },
      camReset() { try { if (view && view.camReset) view.camReset(); } catch (_) {} },
      getCam() { return (view && view.camState) ? view.camState() : null; },
      getPoi() { return poi.active; },
      setCam(g) { S.camGoal = g || 'overview'; try { if (view && view.setCam) view.setCam(S.camGoal); } catch (_) {} },
      openRocket() { rkOpen(); }, closeRocket() { rkClose(); }, rocketTap(v) { rkJudge(v); },
      refresh() {
        const mKeys = { jump: 'marsJump', rover: 'marsRover', chute: 'marsChute', rest: 'marsRest', launch: 'marsLaunch' };
        mBtns.forEach((b) => { const sp2 = b.querySelector('span'); const k = b.getAttribute('data-mars'); if (sp2 && mKeys[k]) sp2.textContent = T(mKeys[k]); });
        if (hintEl) hintEl.textContent = T('marsHint');
        if (loadEl) loadEl.textContent = T('marsLoading');
        const csp = host.querySelector('.w480-mars-chip span'); if (csp) csp.textContent = T('marsChip');
        if (rkTtl) rkTtl.textContent = T('marsGameTtl'); if (rkSub) rkSub.textContent = T('marsGameSub');
        if (rkTapBtn) rkTapBtn.textContent = T('marsGameTap');
        tagTxt.textContent = (o.getNick && o.getNick()) || T('chMe');
        try { resize(); } catch (_) {}
      },
      capture,
      destroy() {
        alive = false;
        try { cancelAnimationFrame(raf); } catch (_) {}
        try { if (ro) ro.disconnect(); } catch (_) {}
        try { if (io) io.disconnect(); } catch (_) {}
        window.removeEventListener('keydown', onKeyDown); window.removeEventListener('keyup', onKeyUp);
        window.removeEventListener('resize', resize); window.removeEventListener('orientationchange', resize);
        try { if (view && view.dispose) view.dispose(); } catch (_) {}
        try { host.innerHTML = ''; } catch (_) {}
        if (window.__ML_MARS3D === api) { try { delete window.__ML_MARS3D; } catch (_) { window.__ML_MARS3D = null; } }
      },
    };
    try { window.__ML_MARS3D = api; } catch (_) {}
    return api;
  }
  /* ══════════════════════════════════════════════════════════════════
     🏛 공간 스위처 — ⛪ 예배당 · ☸️ 법당 · 🖥️ 트레이딩룸 · 🌉 한강
     + ⛶ 전체화면 · 📷 캡처 · 🔊/🔇 공통 바
     ══════════════════════════════════════════════════════════════════ */
  function mountWorld(host, opts) {
    const o = opts || {};
    host.classList.add('w480-sp-world');
    const tabsHtml = SP_SPACES.map((s) => `<button type="button" role="tab" data-space="${s.key}" aria-selected="false">${s.ic} <span>${esc(T(s.ttl))}</span></button>`).join('');
    host.innerHTML = `
      <div class="w480-pr-churchbar w480-sp-bar">
        <b class="w480-pr-churchttl"></b>
        <span class="w480-pr-churchsub"></span>
        <button type="button" class="w480-pr-fsbtn" aria-pressed="false"></button>
        <button type="button" class="w480-pr-mutebtn" aria-label="${esc(T('chMute'))}" title="${esc(T('chMute'))}" aria-pressed="false">🔊</button>
        <button type="button" class="w480-pr-capbtn" aria-label="${esc(T('capAria'))}" title="${esc(T('capAria'))}">📷</button>
        <div class="w480-sp-tabs" role="tablist" aria-label="${esc(T('spTabs'))}">${tabsHtml}</div>
        <div class="w480-sp-wx" role="group" aria-label="${esc(T('wxLabel'))}">
          <span class="w480-sp-wx-chip"></span>
          <button type="button" data-wx="auto" aria-pressed="true">${esc(T('wxAuto'))}</button>
          <button type="button" data-wx="clear" aria-pressed="false">☀️ ${esc(T('wxClear'))}</button>
          <button type="button" data-wx="rain" aria-pressed="false">🌧️ ${esc(T('wxRain'))}</button>
          <button type="button" data-wx="festival" aria-pressed="false">🎉 ${esc(T('wxFest'))}</button>
          <span class="w480-camgrp" role="group" aria-label="${esc(T('camReset'))}">
            <button type="button" class="w480-cam-btn" data-cam="in" aria-label="${esc(T('camIn'))}" title="${esc(T('camIn'))}">＋</button>
            <button type="button" class="w480-cam-btn" data-cam="out" aria-label="${esc(T('camOut'))}" title="${esc(T('camOut'))}">－</button>
            <button type="button" class="w480-cam-btn" data-cam="reset" aria-label="${esc(T('camReset'))}" title="${esc(T('camReset'))}">↺</button>
          </span>
        </div>
        <div class="w480-sp-sex" role="group" aria-label="${esc(T('spSex'))}">
          <button type="button" data-sex="male" aria-pressed="true">👨<span>${esc(T('spMale'))}</span></button>
          <button type="button" data-sex="female" aria-pressed="false">👩<span>${esc(T('spFemale'))}</span></button>
          <button type="button" class="w480-codybtn" aria-expanded="false">👕 <span>${esc(T('avCody'))}</span></button>
        </div>
        <div class="w480-av-panel" hidden></div>
      </div>
      <div class="w480-sp-panes">
        <div class="w480-sp-pane" data-pane="church"><div class="w480-pr-church w480-pr-church-flat"></div></div>
        <div class="w480-sp-pane" data-pane="temple"></div>
        <div class="w480-sp-pane" data-pane="trading"></div>
        <div class="w480-sp-pane" data-pane="hangang"></div>
        <div class="w480-sp-pane" data-pane="mars"></div>
      </div>`;
    const ttlEl = host.querySelector('.w480-pr-churchttl');
    const subEl = host.querySelector('.w480-pr-churchsub');
    const muteBtn = host.querySelector('.w480-pr-mutebtn');
    const capBtn = host.querySelector('.w480-pr-capbtn');
    const fsBtn = host.querySelector('.w480-pr-fsbtn');
    const tabEls = Array.prototype.slice.call(host.querySelectorAll('.w480-sp-tabs [data-space]'));
    const sexEls = Array.prototype.slice.call(host.querySelectorAll('.w480-sp-sex [data-sex]'));
    const paneEls = Array.prototype.slice.call(host.querySelectorAll('.w480-sp-pane'));
    const wxEls = Array.prototype.slice.call(host.querySelectorAll('.w480-sp-wx [data-wx]'));
    const wxChip = host.querySelector('.w480-sp-wx-chip');
    const camEls = Array.prototype.slice.call(host.querySelectorAll('.w480-sp-wx [data-cam]'));
    const codyBtn = host.querySelector('.w480-codybtn');
    const avPanel = host.querySelector('.w480-av-panel');
    const acts = {};
    acts.church = mountPrayerChurch(host.querySelector('[data-pane="church"] .w480-pr-church'), Object.assign({}, o, { flat: true }));
    /* v4.10.1 · 📜 오늘의 말씀은 예배당 아래 독립 박스에서 메타버스 안 3D 황금 말씀 함으로 통합 (mountPrayerChurch 내부) */
    acts.temple = mountTemple(host.querySelector('[data-pane="temple"]'), o);
    acts.trading = mountTrading(host.querySelector('[data-pane="trading"]'), o);
    acts.hangang = mountHangang(host.querySelector('[data-pane="hangang"]'), o);
    acts.mars = mountMars(host.querySelector('[data-pane="mars"]'), o);
    const W = { cur: 'church', full: false, alive: true };
    const SP_SUB = { church: 'chSub', temple: 'spTempleSub', trading: 'spTradingSub', hangang: 'spHangangSub', mars: 'spMarsSub' };
    const SP_TTL = { church: 'chTitle', temple: 'spTempleTtl', trading: 'spTradingTtl', hangang: 'spHangangTtl', mars: 'spMarsTtl' };
    /* ══ v4.10.1 · 🌤️ 실시간 장중 날씨 — KOSPI/BTC ±2% → 축제 / 비 / 맑음 · [자동|맑음|비|축제] 토글 ══ */
    const WXPREF = ['auto', 'clear', 'rain', 'festival'];
    let wPref = 'auto';
    try { const p0 = store('weatherPref'); if (WXPREF.indexOf(p0) >= 0) wPref = p0; } catch (_) {}
    const WX = { pref: wPref, eff: 'clear', kospi: null, btc: null, src: '', pct: null, busy: false, at: 0 };
    let wxTmr = 0;
    function computeWx() {
      let eff = 'clear';
      if (WX.pref !== 'auto') eff = WX.pref;
      else if (WX.pct !== null) eff = WX.pct >= 2 ? 'festival' : WX.pct <= -2 ? 'rain' : 'clear';
      WX.eff = eff;
      host.dataset.weather = eff;
      Object.keys(acts).forEach((k) => { try { if (acts[k] && acts[k].setWeather) acts[k].setWeather(eff); } catch (_) {} });
      wxEls.forEach((b) => { const on = b.getAttribute('data-wx') === WX.pref; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      if (wxChip) {
        const pcTxt = WX.pct === null ? '' : ((WX.pct > 0 ? '+' : '') + WX.pct.toFixed(2) + '%');
        if (WX.pref === 'auto') {
          wxChip.textContent = (WX.pct === null) ? T('wxAutoFail') : (WX.src + ' ' + pcTxt);
          wxChip.title = T('wxAutoLive', { src: WX.src, pct: pcTxt });
        } else {
          wxChip.textContent = T(eff === 'festival' ? 'wxFest' : eff === 'rain' ? 'wxRain' : 'wxClear');
          wxChip.title = T(eff === 'festival' ? 'wxFestTip' : eff === 'rain' ? 'wxRainTip' : 'wxClearTip');
        }
      }
      try { spRainAmbience(eff === 'rain' && !chMuted()); } catch (_) {}
    }
    async function loadWx(force) {
      if (WX.busy) return;
      if (!force && WX.at && Date.now() - WX.at < 55000) return;
      WX.busy = true;
      try {
        const res = await Promise.all([naverIndexQuote('KOSPI').catch(() => null), upbitTicker('KRW-BTC').catch(() => null)]);
        const kq = res[0], bq = res[1];
        if (kq && isNum(kq.pc)) WX.kospi = kq.pc;
        if (bq && isNum(bq.pc)) WX.btc = bq.pc;
        if (WX.kospi !== null && WX.btc !== null) {
          if (Math.abs(WX.btc) > Math.abs(WX.kospi)) { WX.pct = WX.btc; WX.src = 'BTC'; } else { WX.pct = WX.kospi; WX.src = 'KOSPI'; }
        } else if (WX.kospi !== null) { WX.pct = WX.kospi; WX.src = 'KOSPI'; }
        else if (WX.btc !== null) { WX.pct = WX.btc; WX.src = 'BTC'; }
        WX.at = Date.now();
      } catch (_) {}
      WX.busy = false;
      computeWx();
    }
    wxEls.forEach((b) => b.addEventListener('click', () => {
      const p = b.getAttribute('data-wx');
      if (WXPREF.indexOf(p) < 0) return;
      WX.pref = p;
      try { store('weatherPref', p); } catch (_) {}
      computeWx(); spClack(0.06);
    }));
    /* v4.10.1 · ＋/－/↺ 자유 카메라 버튼 */
    camEls.forEach((b) => b.addEventListener('click', () => {
      const a = acts[W.cur]; if (!a) return;
      const k = b.getAttribute('data-cam');
      try {
        if (k === 'in' && a.camZoom) a.camZoom(0.82);
        else if (k === 'out' && a.camZoom) a.camZoom(1.22);
        else if (k === 'reset' && a.camReset) a.camReset();
      } catch (_) {}
      spClack(0.06);
    }));
    /* v4.10.1 · 👕 코디 패널 (의상 6 · 머리색 6 · 액세서리 5) */
    function avPaintPanel() {
      if (!avPanel) return;
      const s2 = avLoadStyle();
      Array.prototype.forEach.call(avPanel.querySelectorAll('[data-avof]'), (b) => { const on = Number(b.getAttribute('data-avof')) === s2.outfit; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      Array.prototype.forEach.call(avPanel.querySelectorAll('[data-avhair]'), (b) => { const on = Number(b.getAttribute('data-avhair')) === s2.hair; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
      Array.prototype.forEach.call(avPanel.querySelectorAll('[data-avacc]'), (b) => { const on = Number(b.getAttribute('data-avacc')) === s2.acc; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    }
    function avBuildPanel() {
      if (!avPanel) return;
      const swc = ['#464650', '#1f2a44', '#c2262e', '#2a6fd6', '#d9b78a', '#f5f0e6'];
      const hsc = ['#47301f', '#1c1a1a', '#7a6a58', '#d9b45a', '#6e2230', '#b8bcc4'];
      avPanel.innerHTML = '<div class="w480-av-hd"><span>👕 ' + esc(T('avCody')) + '</span><button type="button" class="w480-av-close">' + esc(T('avClose')) + '</button></div>' +
        '<div class="w480-av-row"><span class="w480-av-lbl">' + esc(T('avOutfit')) + '</span>' + AV_OUTFITS.map((of, i) => '<button type="button" data-avof="' + i + '"><span class="w480-av-sw" style="background:' + swc[i] + '"></span>' + esc(T(of.k)) + '</button>').join('') + '</div>' +
        '<div class="w480-av-row"><span class="w480-av-lbl">' + esc(T('avHair')) + '</span>' + AV_HAIRS.map((h, i) => '<button type="button" data-avhair="' + i + '"><span class="w480-av-sw" style="background:' + hsc[i] + '"></span>' + esc(T(h.k)) + '</button>').join('') + '</div>' +
        '<div class="w480-av-row"><span class="w480-av-lbl">' + esc(T('avAcc')) + '</span>' + AV_ACCS.map((a, i) => '<button type="button" data-avacc="' + i + '">' + esc(T(a)) + '</button>').join('') + '</div>';
      const cl = avPanel.querySelector('.w480-av-close'); if (cl) cl.addEventListener('click', () => { avPanel.hidden = true; if (codyBtn) codyBtn.setAttribute('aria-expanded', 'false'); });
      Array.prototype.forEach.call(avPanel.querySelectorAll('[data-avof]'), (b) => b.addEventListener('click', () => { avSetStyle({ outfit: Number(b.getAttribute('data-avof')) }); spClack(0.06); }));
      Array.prototype.forEach.call(avPanel.querySelectorAll('[data-avhair]'), (b) => b.addEventListener('click', () => { avSetStyle({ hair: Number(b.getAttribute('data-avhair')) }); spClack(0.06); }));
      Array.prototype.forEach.call(avPanel.querySelectorAll('[data-avacc]'), (b) => b.addEventListener('click', () => { avSetStyle({ acc: Number(b.getAttribute('data-avacc')) }); spClack(0.06); }));
      avPaintPanel();
    }
    function applyStyle(st) {
      st = st || avLoadStyle();
      Object.keys(acts).forEach((k) => { try { if (acts[k] && acts[k].setStyle) acts[k].setStyle(st); } catch (_) {} });
      avPaintPanel();
    }
    avBuildPanel();
    if (codyBtn) codyBtn.addEventListener('click', () => {
      if (!avPanel) return;
      const open = avPanel.hidden;
      avPanel.hidden = !open;
      codyBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) { try { applyStyle(); } catch (_) {} }
      spClack(0.06);
    });
    function relayout() {
      Object.keys(acts).forEach((k) => { try { if (acts[k].resize) acts[k].resize(); } catch (_) {} });
      try { if (acts[W.cur] && acts[W.cur].rig) acts[W.cur].rig.resize(); } catch (_) {}
    }
    function paintBar() {
      ttlEl.textContent = T(SP_TTL[W.cur]);
      subEl.textContent = T(SP_SUB[W.cur]);
      tabEls.forEach((b) => {
        const on = b.getAttribute('data-space') === W.cur;
        b.classList.toggle('on', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
        const sp = b.querySelector('span');
        const meta = SP_SPACES.find((s) => s.key === b.getAttribute('data-space'));
        if (sp && meta) sp.textContent = T(meta.ttl);
      });
      if (codyBtn) { const cs = codyBtn.querySelector('span'); if (cs) cs.textContent = T('avCody'); }
      fsBtn.innerHTML = W.full ? '✕' : '⛶';
      fsBtn.setAttribute('aria-label', W.full ? T('chClose') : T('chFull'));
      fsBtn.title = W.full ? T('chClose') : T('chFull');
      fsBtn.setAttribute('aria-pressed', W.full ? 'true' : 'false');
      const curSex = spSex();
      sexEls.forEach((b) => {
        const on = b.getAttribute('data-sex') === curSex;
        b.classList.toggle('on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        const sp = b.querySelector('span');
        if (sp) sp.textContent = T(b.getAttribute('data-sex') === 'female' ? 'spFemale' : 'spMale');
      });
      syncMute();
    }
    function switchTo(k) {
      if (!acts[k] || k === W.cur) { if (acts[k]) { try { if (acts[k].activate) acts[k].activate(); } catch (_) {} } return; }
      W.cur = k;
      paneEls.forEach((p) => p.classList.toggle('on', p.getAttribute('data-pane') === k));
      Object.keys(acts).forEach((kk) => { try { if (kk !== k && acts[kk].deactivate) acts[kk].deactivate(); } catch (_) {} });
      try { if (acts[k].activate) acts[k].activate(); } catch (_) {}
      paintBar();
      requestAnimationFrame(relayout);
      setTimeout(relayout, 120);
      setTimeout(relayout, 420);
    }
    function setFull(on) {
      on = !!on;
      if (on === W.full) return;
      W.full = on;
      host.classList.toggle('fs', on);
      try { document.documentElement.classList.toggle('w480-pr-fslock', on); } catch (_) {}
      paintBar();
      requestAnimationFrame(relayout);
      setTimeout(relayout, 160);
      setTimeout(relayout, 460);
    }
    function syncMute() {
      const m = chMuted();
      muteBtn.textContent = m ? '🔇' : '🔊';
      muteBtn.setAttribute('aria-pressed', m ? 'true' : 'false');
      muteBtn.setAttribute('aria-label', T(m ? 'chUnmute' : 'chMute'));
      muteBtn.title = T(m ? 'chUnmute' : 'chMute');
    }
    muteBtn.addEventListener('click', () => {
      const next = !chMuted();
      store('churchMuted', next);
      if (next) chStopAudio();
      syncMute();
      try { computeWx(); } catch (_) {}
    });
    capBtn.addEventListener('click', () => { try { acts[W.cur].capture(); } catch (_) {} });
    fsBtn.addEventListener('click', () => setFull(!W.full));
    tabEls.forEach((b) => b.addEventListener('click', () => {
      switchTo(b.getAttribute('data-space'));
      spClack(0.06);
    }));
    /* v4.9.6 · 👨 남자 / 👩 여자 내 캐릭터 선택 — 즉시 모든 공간 3D/2D 리그에 반영 */
    sexEls.forEach((b) => b.addEventListener('click', () => {
      const v = spSetSex(b.getAttribute('data-sex'));
      paintBar();
      spClack(0.06);
      Object.keys(acts).forEach((k) => { try { if (acts[k].setSex) acts[k].setSex(v); } catch (_) {} });
    }));
    function onKey(e) {
      if (!W.alive) return;
      if (e.key === 'Escape' && W.full) { setFull(false); }
    }
    window.addEventListener('keydown', onKey);
    /* 처음엔 예배당 — 나머지 공간은 숨긴 채 멈춰 둔다 */
    paneEls.forEach((p) => p.classList.toggle('on', p.getAttribute('data-pane') === 'church'));
    Object.keys(acts).forEach((k) => { if (k !== 'church') { try { acts[k].deactivate(); } catch (_) {} } });
    computeWx();
    loadWx(true);
    try { wxTmr = setInterval(() => { if (W.alive && !document.hidden) loadWx(false); }, 60000); } catch (_) {}
    paintBar();
    requestAnimationFrame(relayout);
    const api = {
      el: host,
      get space() { return W.cur; },
      get full() { return W.full; },
      switchTo, setFull,
      get church() { return acts.church; },
      get verse() { return acts.church; },
      get mars3d() { return acts.mars && acts.mars.getState ? acts.mars.getState() : null; },
      get weather() { return { pref: WX.pref, eff: WX.eff, kospi: WX.kospi, btc: WX.btc, pct: WX.pct, src: WX.src }; },
      setWeatherPref(p) { if (WXPREF.indexOf(p) >= 0) { WX.pref = p; try { store('weatherPref', p); } catch (_) {} computeWx(); } return WX; },
      loadWeather(force) { return loadWx(force !== false); },
      setNick(nick) { try { acts.church.setNick(nick); } catch (_) {} },
      setSex(v) {
        const sx = spSetSex(v);
        paintBar();
        Object.keys(acts).forEach((k) => { try { if (acts[k].setSex) acts[k].setSex(sx); } catch (_) {} });
        return sx;
      },
      sex() { return spSex(); },
      get temple3d() { return acts.temple.getState ? acts.temple.getState() : null; },
      get hangang3d() { return acts.hangang.getState ? acts.hangang.getState() : null; },
      ceremony() { switchTo('church'); setTimeout(() => { try { acts.church.ceremony(); } catch (_) {} }, 60); },
      capture() { return acts[W.cur].capture(); },
      relayout,
      refresh() {
        paintBar();
        Object.keys(acts).forEach((k) => { try { acts[k].refresh && acts[k].refresh(); } catch (_) {} });
        try { computeWx(); } catch (_) {}
        try { avBuildPanel(); } catch (_) {}
        setTimeout(relayout, 80);
      },
      applyStyle: applyStyle,
      openStyle(on) { if (avPanel) { avPanel.hidden = !on; if (codyBtn) codyBtn.setAttribute('aria-expanded', on ? 'true' : 'false'); } },
      get style() { return avLoadStyle(); },
      getState() {
        const church = (() => { try { return acts.church.getState(); } catch (_) { return null; } })();
        return {
          space: W.cur, full: W.full,
          weather: { pref: WX.pref, eff: WX.eff, kospi: WX.kospi, btc: WX.btc, pct: WX.pct, src: WX.src, host: host.dataset.weather || '' },
          spaces: SP_SPACES.map((s) => s.key),
          tabs: tabEls.map((b) => ({ key: b.getAttribute('data-space'), on: b.classList.contains('on'), txt: b.textContent.trim() })),
          church,
          temple: (() => { const g = (acts.temple.getState ? acts.temple.getState() : null) || { bows: acts.temple.st.bows, lit: acts.temple.st.lit, med: acts.temple.st.med, bub: acts.temple.st.bub }; return Object.assign({}, g, { bows: acts.temple.st.bows, lit: acts.temple.st.lit, med: acts.temple.st.med, bub: acts.temple.st.bub }); })(),
          trading: { mode: acts.trading.st.mode, rows: acts.trading.st.rows.map((r) => ({ key: r.key, name: r.name, p: r.p, pc: r.pc, n: r.series.length, last: r.series.length ? r.series[r.series.length - 1] : null })), sit: acts.trading.st.sit, sleep: acts.trading.st.sleepOn, act: acts.trading.st.act, ramen: acts.trading.st.ramenT > 0, coffee: acts.trading.st.coffeeT > 0, liveAt: acts.trading.st.liveAt, liveN: acts.trading.st.liveN, loaded: acts.trading.st.loaded, loading: acts.trading.st.loading },
          hangang: (() => { const g = (acts.hangang.getState ? acts.hangang.getState() : null) || { temp: acts.hangang.st.temp, where: acts.hangang.st.tempWhere, rail: acts.hangang.st.railOn, act: acts.hangang.st.act, ramen: acts.hangang.st.ramenT > 0 }; g.where = acts.hangang.st.tempWhere; g.rail = !!acts.hangang.st.railOn; g.act = acts.hangang.st.act; g.ramen = acts.hangang.st.ramenT > 0; return g; })(),
          mars: (() => { try { return acts.mars.getState ? acts.mars.getState() : null; } catch (_) { return null; } })(),
        };
      },
      destroy() {
        W.alive = false;
        try { clearInterval(wxTmr); } catch (_) {}
        try { spRainAmbience(false); } catch (_) {}
        try { window.removeEventListener('keydown', onKey); } catch (_) {}
        Object.keys(acts).forEach((k) => { try { acts[k].destroy && acts[k].destroy(); } catch (_) {} });
        try { host.innerHTML = ''; } catch (_) {}
      },
    };
    try { window.__ML_SPACES = api; } catch (_) {}
    return api;
  }


  function mountPrayer(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('section', 'w480 w480-card w480-pr');
    root.innerHTML = `
      <div class="w480-pr-glow" aria-hidden="true"></div>
      <div class="w480-hd">
        <span class="w480-ic w480-pr-ic">🕯️</span>
        <div class="w480-hd-t"><b>${esc(T('prTitle'))}</b><small>${esc(T('prSub'))}</small></div>
        <span class="w480-badge w480-pr-badge">🕯️ PRAY</span>
        <button type="button" class="w480-mini w480-pr-refresh" aria-label="${esc(T('refresh'))}">↻</button>
        <button type="button" class="w480-mini w480-pr-adminbtn" aria-label="${esc(T('bmAdmin'))}" title="${esc(T('bmAdmin'))}">🛡️</button>
      </div>
      <div class="w480-pr-adminbar" hidden>
        <span class="w480-pr-adminon">🛡️ ${esc(T('bmAdminOn'))}</span>
        <button type="button" class="w480-pr-adminout">${esc(T('bmAdminOut'))}</button>
      </div>
      <div class="w480-sp-world"></div>
      <div class="w480-pr-ticker">
        <span class="w480-pr-cross" aria-hidden="true">🕯️</span>
        <div class="w480-pr-vp"><div class="w480-pr-track"></div></div>
      </div>
      <div class="w480-pr-write">
        <div class="w480-pr-nickrow">
          <span class="w480-pr-nicklb">${esc(T('prNick'))}</span>
          <input class="w480-pr-nick" type="text" maxlength="14" autocomplete="off" placeholder="${esc(T('prNickPh'))}" aria-label="${esc(T('prNick'))}">
          <button type="button" class="w480-pr-dice" aria-label="${esc(T('prDice'))}" title="${esc(T('prDice'))}">🎲</button>
        </div>
        <form class="w480-pr-form">
          <input class="w480-pr-text" type="text" maxlength="120" autocomplete="off" enterkeyhint="send" placeholder="${esc(T('prPh'))}" aria-label="${esc(T('prPh'))}">
          <span class="w480-pr-cnt">0/120</span>
          <button type="submit" class="w480-pr-send">🕯️ ${esc(T('prSend'))}</button>
        </form>
      </div>
      <ul class="w480-pr-list"></ul>
      <p class="w480-note w480-pr-note"></p>`;
    const nickEl = root.querySelector('.w480-pr-nick');
    const textEl = root.querySelector('.w480-pr-text');
    const cntEl = root.querySelector('.w480-pr-cnt');
    const form = root.querySelector('.w480-pr-form');
    const sendBtn = root.querySelector('.w480-pr-send');
    const listEl = root.querySelector('.w480-pr-list');
    const noteEl = root.querySelector('.w480-pr-note');
    const refreshBtn = root.querySelector('.w480-pr-refresh');
    const diceBtn = root.querySelector('.w480-pr-dice');
    const adminBtn = root.querySelector('.w480-pr-adminbtn');
    const adminBar = root.querySelector('.w480-pr-adminbar');
    const adminOut = root.querySelector('.w480-pr-adminout');
    const tickerEl = root.querySelector('.w480-pr-ticker');
    const trackEl = root.querySelector('.w480-pr-track');

    let items = [];
    let loaded = false;
    let alive = true;
    let busy = false;
    let coolUntil = 0;
    let coolTimer = 0;
    let freshId = '';
    const amBusy = {};

    let church = null;
    let nick = store('prayerNick');
    if (!nick || typeof nick !== 'string') { nick = prayerNick(); store('prayerNick', nick); }
    nickEl.value = nick;
    /* v4.9.5 · 4대 성지 — 예배당 + 법당 + 트레이딩룸 + 한강(공통 스위처·전체화면·캡처) */
    church = mountWorld(root.querySelector('.w480-sp-world'), { getPool: () => items, getNick: () => nick });
    function saveNick() {
      const v = String(nickEl.value || '').replace(/[<>&]/g, '').replace(/\s+/g, ' ').trim().slice(0, 14) || prayerNick();
      nickEl.value = v; nick = v; store('prayerNick', v);
      if (church) church.setNick(v);
    }

    /* 🛡️ 관리자 토큰 — 대나무숲과 공유(adminTokenHub) */
    let adminToken = adminTokenGet();
    function syncAdmin() {
      const on = !!adminToken;
      if (adminBtn) adminBtn.classList.toggle('on', on);
      if (adminBar) adminBar.hidden = !on;
    }
    function setAdmin(tk) { adminToken = tk || ''; adminTokenSet(adminToken); syncAdmin(); }
    const offAdminSub = adminTokenSub((tk) => { adminToken = tk || ''; syncAdmin(); if (alive) paint(); });

    function syncCool() {
      const left = Math.max(0, Math.ceil((coolUntil - Date.now()) / 1000));
      sendBtn.disabled = busy || left > 0;
      sendBtn.textContent = left > 0 ? T('prCoolBtn', { s: left }) : '🕯️ ' + T('prSend');
      if (left > 0 && !coolTimer) {
        coolTimer = setInterval(() => {
          if (!alive || Date.now() >= coolUntil) { clearInterval(coolTimer); coolTimer = 0; }
          if (alive) syncCool();
        }, 500);
      }
    }

    function paintTicker() {
      if (!trackEl) return;
      if (!items.length) {
        trackEl.classList.remove('run');
        trackEl.style.animationDuration = '';
        trackEl.innerHTML = `<span class="w480-pr-tk empty">${esc(T('prTickerEmpty'))}</span>`;
        return;
      }
      const cells = items.slice(0, 15).map((p) => {
        const msg = String(p.text || '').slice(0, 60);
        return `<span class="w480-pr-tk"><i aria-hidden="true">🕯️</i> <b>${esc(p.nick)}</b> <em>·</em> ${esc(msg)}${num(p.amen) > 0 ? ` <u>🙏 ${fmt(num(p.amen), 0)}</u>` : ''}</span>`;
      }).join('');
      trackEl.innerHTML = `<span class="w480-pr-half">${cells}</span><span class="w480-pr-half" aria-hidden="true">${cells}</span>`;
      const len = items.reduce((a, p) => a + String(p.text || '').length + String(p.nick || '').length + 10, 0);
      trackEl.style.animationDuration = Math.max(18, Math.min(70, Math.round(len * 0.42))) + 's';
      trackEl.classList.add('run');
    }

    function paint() {
      paintTicker();
      if (!items.length) {
        listEl.innerHTML = loaded
          ? `<li class="w480-empty">${esc(T('prEmpty'))}</li>`
          : `<li class="w480-empty">${esc(T('loading'))}</li>`;
        return;
      }
      const admOn = !!adminToken;
      listEl.innerHTML = items.map((p) => {
        const on = !!p.mine;
        const adm = admOn ? `<button type="button" class="w480-pr-del" data-admin="del" data-id="${esc(p.id)}" aria-label="${esc(T('bmDelete'))}">🗑️ ${esc(T('bmDelete'))}</button>` : '';
        return `<li class="w480-pr-item${p.id === freshId ? ' new' : ''}" data-id="${esc(p.id)}">
          <div class="w480-pr-meta"><b><span class="w480-pr-mc" aria-hidden="true">🕯️</span> ${esc(p.nick)}</b><span class="w480-pr-metar"><i>${esc(pzWhen(p.ts))}</i>${adm}</span></div>
          <p class="w480-pr-msg">${esc(p.text)}</p>
          <div class="w480-pr-acts"><button type="button" class="w480-pr-amen${on ? ' on' : ''}" data-amen="${esc(p.id)}" aria-pressed="${on ? 'true' : 'false'}">🙏 <span>${esc(T('prAmen'))}</span> <em>${fmt(num(p.amen) || 0, 0)}</em></button></div>
        </li>`;
      }).join('');
      freshId = '';
    }

    async function load() {
      try {
        const r = await plazaReq('GET', '/prayer/list?clientId=' + encodeURIComponent(plazaCid()));
        if (!alive) return false;
        if (!r.ok || !r.j || !r.j.ok) throw new Error('bad');
        items = Array.isArray(r.j.items) ? r.j.items : [];
        loaded = true;
        noteEl.textContent = T('prNote');
        paint();
        return true;
      } catch (_) {
        if (!alive) return false;
        if (!items.length) {
          listEl.innerHTML = `<li class="w480-empty">${esc(T('prLoadFail'))}<button type="button" class="w480-link" data-retry="1">${esc(T('retry'))}</button></li>`;
        }
        return false;
      }
    }
    /* v4.9.9q · ↻ 새로고침 피드백 — 0.6초 회전 + 결과 토스트(4개국어) */
    let refreshing = false;
    async function manualRefresh() {
      if (refreshing) return;
      refreshing = true;
      refreshBtn.classList.remove('spinning'); void refreshBtn.offsetWidth; refreshBtn.classList.add('spinning');
      setTimeout(() => { try { refreshBtn.classList.remove('spinning'); } catch (_) {} }, 600);
      try {
        const ok = await load();
        if (alive) toast(T(ok ? 'refreshed' : 'refreshFail'));
      } finally { refreshing = false; }
    }

    async function amen(id) {
      if (amBusy[id]) return;
      const p = items.find((x) => x.id === id);
      if (!p) return;
      amBusy[id] = true;
      const was = !!p.mine, before = num(p.amen) || 0;
      p.mine = !was;
      p.amen = Math.max(0, before + (was ? -1 : 1));
      paint();
      const rollback = () => { p.mine = was; p.amen = before; };
      try {
        const r = await plazaReq('POST', '/prayer/amen', { id, clientId: plazaCid() });
        if (!alive) return;
        if (r.ok && r.j && r.j.ok) {
          p.amen = num(r.j.amen) || 0;
          p.mine = !!r.j.on;
        } else { rollback(); toast(T('prAmenFail')); }
      } catch (_) { rollback(); toast(T('prAmenFail')); }
      finally { delete amBusy[id]; if (alive) paint(); }
    }

    async function send() {
      if (busy) return;
      const left = Math.ceil((coolUntil - Date.now()) / 1000);
      if (left > 0) { toast(T('prCool', { s: left })); return; }
      const text = String(textEl.value || '').replace(/\s+/g, ' ').trim().slice(0, 120);
      if (!text) { toast(T('prNeed')); return; }
      saveNick();
      busy = true; syncCool();
      try {
        const r = await plazaReq('POST', '/prayer/add', { text, nick, clientId: plazaCid() });
        if (!alive) return;
        if (r.ok && r.j && r.j.ok && r.j.item) {
          items.unshift(r.j.item); items = items.slice(0, 30);
          freshId = r.j.item.id;
          textEl.value = ''; cntEl.textContent = '0/120';
          coolUntil = Date.now() + 15000;
          prayerBurst(sendBtn);
          if (church) church.ceremony();
          if (tickerEl) {
            tickerEl.classList.remove('flash'); void tickerEl.offsetWidth; tickerEl.classList.add('flash');
            setTimeout(() => { try { tickerEl.classList.remove('flash'); } catch (_) {} }, 1800);
          }
          toast(T('prSent'));
          paint();
        } else if (r.status === 429) {
          const retry = num(r.j.retry) || 15;
          coolUntil = Date.now() + retry * 1000;
          toast(LANG === 'ko' && r.j.message ? r.j.message : T('prCool', { s: retry }));
        } else {
          toast(LANG === 'ko' && r.j.message ? r.j.message : T('prFail'));
        }
      } catch (_) {
        if (alive) toast(T('prFail'));
      } finally {
        busy = false; if (alive) syncCool();
      }
    }

    /* 🛡️ 관리자 로그인(PIN → 서명 토큰) · 삭제 — 대나무숲과 같은 서버 시크릿 PLAZA_ADMIN_PIN */
    function openAdminLogin() {
      if (typeof modal !== 'function') { toast(T('bmAdmin')); return; }
      const m = modal(`
        <div class="w480-adm">
          <p class="w480-adm-t">${esc(T('bmAdminAsk'))}</p>
          <input class="w480-adm-pin" type="password" inputmode="numeric" autocomplete="off" maxlength="16" placeholder="${esc(T('bmAdminPh'))}" aria-label="${esc(T('bmAdminPh'))}">
          <p class="w480-adm-err" hidden></p>
          <div class="w480-adm-acts">
            <button type="button" class="w480-btn ghost" data-close="1">${esc(T('close'))}</button>
            <button type="button" class="w480-btn w480-adm-ok">${esc(T('bmAdminLogin'))}</button>
          </div>
        </div>`, { title: '🛡️ ' + T('bmAdmin') });
      const wrap = m.el;
      const inp = wrap.querySelector('.w480-adm-pin');
      const errEl = wrap.querySelector('.w480-adm-err');
      const okBtn = wrap.querySelector('.w480-adm-ok');
      let trying = false;
      const fail = (msg) => { errEl.textContent = msg; errEl.hidden = false; };
      const submit = async () => {
        if (trying) return;
        const pin = String(inp.value || '').trim();
        if (!pin) { fail(T('bmAdminWrong')); try { inp.focus(); } catch (_) {} return; }
        trying = true; okBtn.disabled = true;
        try {
          const r = await plazaReq('POST', '/plaza/admin/verify', { pin });
          if (r.ok && r.j && r.j.ok && r.j.token) {
            setAdmin(r.j.token);
            m.close();
            toast(T('bmAdminWelcome'));
            if (alive) paint();
          } else if (r.status === 503) {
            fail(T('bmAdminNoCfg'));
          } else {
            fail(LANG === 'ko' && r.j && r.j.message ? r.j.message : T('bmAdminWrong'));
            inp.value = ''; try { inp.focus(); } catch (_) {}
          }
        } catch (_) { fail(T('bmFail')); }
        finally { trying = false; okBtn.disabled = false; }
      };
      okBtn.addEventListener('click', submit);
      inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); submit(); } });
      setTimeout(() => { try { inp.focus(); } catch (_) {} }, 60);
    }
    async function adminPost(path, body) {
      const r = await plazaReq('POST', path, Object.assign({ token: adminToken }, body));
      if (r.status === 401) {
        setAdmin('');
        toast(T('bmAdminExpired'), { ms: 4200 });
        if (alive) paint();
        return null;
      }
      return r;
    }
    async function adminDelete(id) {
      if (!id) return;
      let okGo = true;
      try { okGo = window.confirm(T('bmDeleteConfirm')); } catch (_) {}
      if (!okGo) return;
      try {
        const r = await adminPost('/prayer/admin/delete', { id });
        if (!r) return;
        if (r.ok && r.j && r.j.ok) {
          items = items.filter((x) => x.id !== id);
          toast(T('bmDeleted'));
          if (alive) paint();
        } else { toast(LANG === 'ko' && r.j && r.j.message ? r.j.message : T('prFail')); }
      } catch (_) { toast(T('prFail')); }
    }

    if (adminBtn) adminBtn.addEventListener('click', () => {
      if (adminToken) { setAdmin(''); toast(T('bmAdminOut')); if (alive) paint(); }
      else openAdminLogin();
    });
    if (adminOut) adminOut.addEventListener('click', () => { setAdmin(''); toast(T('bmAdminOut')); if (alive) paint(); });
    syncAdmin();
    nickEl.addEventListener('change', saveNick);
    nickEl.addEventListener('blur', saveNick);
    diceBtn.addEventListener('click', () => { nickEl.value = prayerNick(); saveNick(); });
    textEl.addEventListener('input', () => { cntEl.textContent = textEl.value.length + '/120'; });
    form.addEventListener('submit', (e) => { e.preventDefault(); send(); });
    listEl.addEventListener('click', (e) => {
      const t = e.target && e.target.closest ? e.target : null; if (!t) return;
      const ab = t.closest('[data-admin]');
      if (ab) { adminDelete(ab.getAttribute('data-id')); return; }
      const am = t.closest('[data-amen]');
      if (am) { amen(am.getAttribute('data-amen')); return; }
      if (t.closest('[data-retry]')) load();
    });
    refreshBtn.addEventListener('click', manualRefresh);
    load();
    const timer = setInterval(() => { if (document.visibilityState !== 'hidden') load(); }, 25000);
    const offVis = onVisible(() => load());

    box(container).appendChild(root);
    return {
      el: root,
      get church() { return church; },
      get world() { return church; },
      refresh() { syncLang(); load(); if (church) church.refresh(); },
      destroy() { alive = false; clearInterval(timer); clearInterval(coolTimer); offVis(); offAdminSub(); if (church) church.destroy(); root.remove(); },
    };
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.9.4 · 📜 오늘의 말씀 뽑기 — 정통 개신교 성경 구절 30선+ · 금빛 말씀 카드 · 1080px PNG 저장/공유
     ══════════════════════════════════════════════════════════════════ */
  const VERSES = [
    { ref: '시편 23:1', text: '여호와는 나의 목자시니 내게 부족함이 없으리로다', med: '부족함이 없다는 고백이 계좌보다 먼저입니다.' },
    { ref: '빌립보서 4:6-7', text: '아무것도 염려하지 말고 다만 모든 일에 기도와 간구로, 너희 구할 것을 감사함으로 하나님께 아뢰라. 그리하면 모든 지각에 뛰어난 하나님의 평강이 그리스도 예수 안에서 너희 마음과 생각을 지키시리라', med: '염려 대신 기도로 마음을 채우면, 평강이 생각을 지켜줍니다.' },
    { ref: '마태복음 6:33', text: '너희는 먼저 그의 나라와 그의 의를 구하라 그리하면 이 모든 것을 너희에게 더하시리라', med: '순서를 바꾸면 불안이 줄어듭니다. 먼저 구할 것을 먼저 구하세요.' },
    { ref: '잠언 3:5-6', text: '너는 마음을 다하여 여호와를 의뢰하고 네 명철을 의지하지 말라. 너는 범사에 그를 인정하라 그리하면 네 길을 지도하시리라', med: '차트보다 먼저 마음을 맡기면, 판단이 차분해집니다.' },
    { ref: '잠언 13:11', text: '망령되이 얻은 재물은 줄어가고 손으로 모은 것은 늘어가느니라', med: '빠른 수익보다 꾸준히 모은 돈이 오래갑니다.' },
    { ref: '잠언 21:5', text: '부지런한 자의 경영은 풍부함에 이를 것이나 조급한 자는 궁핍함에 이를 따름이니라', med: '조급함은 비용입니다. 오늘은 속도보다 꾸준함을 고르세요.' },
    { ref: '전도서 5:10', text: '은을 사랑하는 자는 은으로 만족하지 못하고 풍부를 사랑하는 자는 소득으로 만족하지 못하느니라', med: '수익의 크기보다 만족할 줄 아는 마음이 먼저입니다.' },
    { ref: '마태복음 6:24', text: '너희가 두 주인을 섬기지 못할 것이니 하나님과 재물을 겸하여 섬기지 못하느니라', med: '돈이 내 삶의 주인이 되지 않게 마음을 살피세요.' },
    { ref: '디모데전서 6:6', text: '그러나 자족하는 마음이 있으면 경건은 큰 이익이 되느니라', med: '지금 있는 것으로 만족하는 마음도 큰 자산입니다.' },
    { ref: '디모데전서 6:10', text: '돈을 사랑함이 일만 악의 뿌리가 되나니 이것을 사모하는 자들이 미혹을 받아 믿음에서 떠나 많은 근심으로써 자기를 찔렀도다', med: '돈을 사랑하는 마음이 흔들릴 때가 가장 위험한 매매 순간입니다.' },
    { ref: '히브리서 13:5', text: '너희 돈을 사랑함이 없이 하고 현재 있는 데로 만족하라 이는 그가 친히 말씀하시기를 내가 결코 너희를 버리지 아니하고 너희를 떠나지 아니하리라 하셨느니라', med: '가진 것으로 만족할 때 마음이 흔들리지 않습니다.' },
    { ref: '이사야 41:10', text: '두려워하지 말라 내가 너와 함께 함이라 놀라지 말라 나는 네 하나님이 됨이라 내가 너를 굳세게 하리라 참으로 너를 도와 주리라', med: '장이 흔들려도 마음의 중심을 잡으세요.' },
    { ref: '여호수아 1:9', text: '내가 네게 명령한 것이 아니냐 강하고 담대하라 두려워하지 말며 놀라지 말라 네가 어디로 가든지 네 하나님 여호와가 너와 함께 하느니라', med: '흔들리는 날일수록 담대함은 마음의 태도입니다.' },
    { ref: '시편 46:1', text: '하나님은 우리의 피난처시요 힘이시니 환난 중에 만날 큰 도움이시라', med: '내려가는 날에도 기댈 곳이 있다는 것, 그것이 평안입니다.' },
    { ref: '시편 37:5', text: '너의 길을 여호와께 맡기라 그를 의지하면 그가 이루시고', med: '계획을 맡기고 결과는 기다리세요.' },
    { ref: '잠언 16:3', text: '너의 행사를 여호와께 맡기라 그리하면 너의 경영하는 것이 이루리라', med: '매매 전 계획을 세우고, 그 계획을 맡기세요.' },
    { ref: '잠언 16:9', text: '사람이 마음으로 자기의 길을 계획할지라도 그의 걸음을 인도하시는 이는 여호와시니라', med: '계획은 내가, 방향은 주님이 인도하십니다.' },
    { ref: '잠언 11:24-25', text: '흩어 구제하여도 더욱 부하게 되는 일이 있나니 과도히 아껴도 가난하게 될 뿐이니라. 구제를 좋아하는 자는 풍족하여질 것이요 남을 윤택하게 하는 자는 자기도 윤택하여지리라', med: '나눌 줄 아는 손이 오히려 복을 담습니다.' },
    { ref: '갈라디아서 6:9', text: '우리가 선을 행하되 낙심하지 말지니 포기하지 아니하면 때가 이르매 거두리라', med: '적립식처럼, 꾸준함은 때가 되면 결실을 냅니다.' },
    { ref: '로마서 8:28', text: '우리가 알거니와 하나님을 사랑하는 자 곧 그의 뜻대로 부르심을 입은 자들에게는 모든 것이 합력하여 선을 이루느니라', med: '지금의 손실까지도 유익으로 바꾸시는 분을 신뢰합니다.' },
    { ref: '로마서 12:12', text: '소망 중에 즐거워하며 환난 중에 참으며 기도에 항상 힘쓰며', med: '기쁨, 인내, 기도 — 오늘의 마음 자세입니다.' },
    { ref: '로마서 15:13', text: '소망의 하나님이 모든 기쁨과 평강을 믿음 안에서 너희에게 충만하게 하사 성령의 능력으로 소망이 넘치게 하시기를 원하노라', med: '소망이 넘치는 하루를 빕니다.' },
    { ref: '마태복음 11:28', text: '수고하고 무거운 짐 진 자들아 다 내게로 오라 내가 너희를 쉬게 하리라', med: '손실의 짐도 주님 앞에 내려놓고 쉬어가세요.' },
    { ref: '베드로전서 5:7', text: '너희 염려를 다 주께 맡기라 이는 그가 너희를 돌보심이라', med: '계좌 걱정을 잠시 내려놓고 마음을 쉬게 하세요.' },
    { ref: '예레미야 29:11', text: '여호와의 말씀이니라 너희를 향한 나의 생각을 내가 알지니 평안이요 재앙이 아니니라 너희에게 미래와 희망을 주는 것이니라', med: '미래는 내 계획보다 큰 분의 손에 있습니다.' },
    { ref: '신명기 8:18', text: '네 하나님 여호와를 기억하라 그가 네게 재물 얻을 능력을 주셨음이라', med: '수익이 나도 감사로 돌아가는 마음, 잊지 마세요.' },
    { ref: '역대상 29:11', text: '여호와여 위대하심과 권능과 영광과 승리와 위엄이 다 주께 속하였사오니 천지에 있는 것이 다 주의 것이로소이다', med: '내 손에 쥔 것도 다 잠시 맡은 것임을 기억하세요.' },
    { ref: '시편 1:3', text: '그는 시냇가에 심은 나무가 철을 따라 열매를 맺으며 그 잎사귀가 마르지 아니함 같으니 그가 하는 모든 일이 다 형통하리로다', med: '시냇가에 심은 나무처럼, 서두르지 않고 철을 기다리세요.' },
    { ref: '잠언 22:7', text: '부자는 가난한 자를 주관하고 빚진 자는 채주의 종이 되느니라', med: '빚과 레버리지의 무게를 가볍게 여기지 마세요.' },
    { ref: '누가복음 16:10', text: '지극히 작은 것에 충성된 자는 큰 것에도 충성되고 지극히 작은 것에 불의한 자는 큰 것에도 불의하니라', med: '작은 금액도 원칙대로 매매하는 습관이 큰 계좌를 지킵니다.' },
    { ref: '고린도후서 9:7', text: '각각 그 마음에 정한 대로 할 것이요 인색함으로나 억지로 하지 말지니 하나님은 즐겨 내는 자를 사랑하시느니라', med: '기쁘게 내는 마음으로 나누세요.' },
    { ref: '잠언 27:1', text: '너는 내일 일을 자랑하지 말라 하루 동안에 무슨 일이 일어날는지 네가 알 수 없음이니라', med: '예측보다 대비가 먼저입니다.' },
    { ref: '시편 118:24', text: '이 날은 여호와께서 정하신 것이라 이 날에 우리가 즐거워하고 기뻐하리로다', med: '계좌와 무관하게 오늘 하루도 감사로 시작해요.' },
    { ref: '데살로니가전서 5:16-18', text: '항상 기뻐하라 쉬지 말고 기도하라 범사에 감사하라 이는 그리스도 예수 안에서 너희를 향하신 하나님의 뜻이니라', med: '수익이든 손실이든 범사에 감사하는 연습.' },
    { ref: '잠언 4:23', text: '모든 지킬 만한 것 중에 더욱 네 마음을 지키라 생명의 근원이 이에서 남이니라', med: '차트보다 머니보다 먼저 지켜야 할 건 마음입니다.' },
    { ref: '마태복음 7:7', text: '구하라 그리하면 너희에게 주실 것이요 찾으라 그리하면 찾아낼 것이요 문을 두드리라 그리하면 너희에게 열릴 것이니', med: '지혜와 분별력을 구하세요. 답이 열립니다.' },
    { ref: '이사야 26:3', text: '심지가 견고한 자를 평강하고 평강하도록 지키시리니 이는 그가 주를 신뢰함이니이다', med: '마음이 주를 신뢰할 때 흔들리지 않는 평안이 옵니다.' },
  ];

  /* 📜 말씀 카드 — 1080px 다크&골드 PNG (capBase 432×2.5) */
  function verseCardCanvas(v) {
    const W = 432, PAD = 28, inner = W - PAD * 2;
    const mcv = document.createElement('canvas').getContext('2d');
    mcv.font = '800 17px ' + FONT;
    const tlines = sjWrap(mcv, v.text, inner - 8).slice(0, 11);
    mcv.font = '700 12px ' + FONT;
    const mlines = sjWrap(mcv, '💡 ' + T('vsMed') + ' · ' + v.med, inner - 30).slice(0, 4);
    const textTop = 172, textH = tlines.length * 27;
    const refY = textTop + textH + 16;
    const medTop = refY + 18;
    const medH = 30 + mlines.length * 19;
    const footBase = medTop + medH + 40;
    const H = Math.round(footBase + 44);
    const { cv, g } = capBase(W, H);
    capBrandRow(g, W, PAD, 38, kstYmd() + ' ' + kstHM() + ' KST');
    /* 📜 오늘의 말씀 배지 */
    g.font = '850 13px ' + FONT;
    const badge = '📜 ' + T('vsCapTitle');
    const bw = g.measureText(badge).width + 28;
    capRound(g, (W - bw) / 2, 54, bw, 30, 15);
    g.fillStyle = 'rgba(245,196,81,0.14)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.6)'; g.lineWidth = 1.1; g.stroke();
    g.fillStyle = '#ffe7b0'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(badge, W / 2, 70);
    g.textBaseline = 'alphabetic';
    /* 큰 따옴표 장식 */
    g.fillStyle = 'rgba(245,196,81,0.30)'; g.font = '900 96px ' + FONT; g.textAlign = 'left';
    g.fillText('“', PAD - 6, 164);
    g.textAlign = 'right'; g.fillText('”', W - PAD + 4, textTop + textH - 4);
    /* 본문 */
    g.fillStyle = '#f7efdd'; g.font = '800 17px ' + FONT; g.textAlign = 'left';
    tlines.forEach((ln, i) => g.fillText(ln, PAD + 4, textTop + i * 27));
    /* 장절 */
    g.fillStyle = '#f5c451'; g.font = '850 14px ' + FONT; g.textAlign = 'right';
    g.fillText('— ' + v.ref, W - PAD, refY);
    /* 묵상 박스 */
    capRound(g, PAD, medTop, inner, medH, 12);
    g.fillStyle = 'rgba(245,196,81,0.07)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.26)'; g.lineWidth = 1; g.stroke();
    capRound(g, PAD, medTop, 4, medH, 2); g.fillStyle = '#f0c35a'; g.fill();
    g.fillStyle = '#ffe7b0'; g.font = '700 12px ' + FONT; g.textAlign = 'left';
    mlines.forEach((ln, i) => g.fillText(ln, PAD + 16, medTop + 24 + i * 19));
    capFooter(g, W, PAD, footBase);
    const name = 'market-live-verse-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png';
    const text = ['📜 ' + T('vsCapTitle') + ' · ' + T('brand'), '“' + v.text + '” — ' + v.ref, '💡 ' + T('vsMed') + ' · ' + v.med, '— https://chartlive.github.io/'].join('\n');
    return { cv, name, text };
  }

  function mountVerse(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('section', 'w480 w480-card w480-vs');
    root.innerHTML = `
      <div class="w480-vs-glow" aria-hidden="true"></div>
      <div class="w480-hd">
        <span class="w480-ic w480-vs-ic">📜</span>
        <div class="w480-hd-t"><b>${esc(T('vsTitle'))}</b><small>${esc(T('vsSub'))}</small></div>
        <span class="w480-badge w480-vs-badge">✦ ${esc(T('vsBadge'))}</span>
      </div>
      <div class="w480-vs-empty">
        <button type="button" class="w480-vs-draw">📜 ${esc(T('vsDraw'))}</button>
        <p>${esc(T('vsEmpty'))}</p>
      </div>
      <div class="w480-vs-card" hidden>
        <div class="w480-vs-ref"></div>
        <p class="w480-vs-text"></p>
        <p class="w480-vs-med"></p>
        <div class="w480-vs-acts">
          <button type="button" class="w480-vs-again">🎲 ${esc(T('vsAgain'))}</button>
          <button type="button" class="w480-vs-cap">📷 ${esc(T('vsCap'))}</button>
        </div>
      </div>`;
    const emptyEl = root.querySelector('.w480-vs-empty');
    const cardEl = root.querySelector('.w480-vs-card');
    const refEl = root.querySelector('.w480-vs-ref');
    const textEl = root.querySelector('.w480-vs-text');
    const medEl = root.querySelector('.w480-vs-med');
    const drawBtn = root.querySelector('.w480-vs-draw');
    const againBtn = root.querySelector('.w480-vs-again');
    const capBtn = root.querySelector('.w480-vs-cap');
    let cur = -1;

    function show(i, reveal) {
      const v = VERSES[i]; if (!v) return;
      cur = i;
      refEl.textContent = v.ref;
      textEl.textContent = '“' + v.text + '”';
      medEl.textContent = '💡 ' + T('vsMed') + ' · ' + v.med;
      emptyEl.hidden = true;
      cardEl.hidden = false;
      if (reveal) { cardEl.classList.remove('show'); void cardEl.offsetWidth; cardEl.classList.add('show'); }
      try { store('verse.last', { day: kstYmd(), i }); } catch (_) {}
    }
    function draw() {
      let i = Math.floor(Math.random() * VERSES.length);
      if (VERSES.length > 1 && i === cur) i = (i + 1 + Math.floor(Math.random() * (VERSES.length - 1))) % VERSES.length;
      show(i, true);
      return VERSES[i];
    }
    function capture() {
      if (cur < 0) draw();
      const v = VERSES[cur] || VERSES[0];
      let out = null;
      try { out = verseCardCanvas(v); } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return; }
      openWidgetCap(out.cv, out.name, out.text);
    }
    drawBtn.addEventListener('click', draw);
    againBtn.addEventListener('click', draw);
    capBtn.addEventListener('click', capture);
    try {
      const last = store('verse.last');
      if (last && last.day === kstYmd() && VERSES[last.i]) show(last.i, false);
    } catch (_) {}
    box(container).appendChild(root);
    return {
      el: root, draw, capture,
      get current() { return cur >= 0 ? Object.assign({ i: cur }, VERSES[cur]) : null; },
      refresh() {
        syncLang();
        try {
          const tb = root.querySelector('.w480-hd-t b'); if (tb) tb.textContent = T('vsTitle');
          const sm = root.querySelector('.w480-hd-t small'); if (sm) sm.textContent = T('vsSub');
          const bg = root.querySelector('.w480-vs-badge'); if (bg) bg.textContent = '✦ ' + T('vsBadge');
          drawBtn.innerHTML = '📜 ' + esc(T('vsDraw'));
          againBtn.innerHTML = '🎲 ' + esc(T('vsAgain'));
          capBtn.innerHTML = '📷 ' + esc(T('vsCap'));
          if (cur >= 0) show(cur, false);
        } catch (_) {}
      },
      destroy() { root.remove(); },
    };
  }

  /* 🧘 뇌동매매 브레이크 — "지금 추격매수 마렵다" → 10초 카운트다운 + 냉정 멘트 */
  const BRAKE_MSGS = [
    ['남의 수익 인증은 남의 계좌예요. 지금 설레는 마음은 내 계좌가 아닙니다.', "Someone else's profit screenshot is their account — not yours.", '别人的收益截图是别人的账户，不是你的。', '他人の利益スクショは他人の口座。今の高ぶりは自分のものではありません。'],
    ['지금 누르고 싶은 이유가 "오를 것 같아서"라면, 대개 이미 다 올라 있습니다.', 'If the reason to tap buy is "it looks like it will rise", it usually already has.', '想按买入的理由若是“感觉要涨”，那通常已经涨完了。', '「上がりそう」が買いたい理由なら、たいていもう上がり切っています。'],
    ['급등 뒤에는 긴 횡보·조정이 옵니다. 오늘 못 산 종목은 내일도 세상에 넘칩니다.', 'After a surge come long sideway moves and corrections. There will be plenty of stocks tomorrow too.', '暴涨之后是漫长的横盘与调整，今天没买的股票明天也遍地都是。', '急騰の後には長い横ばい・調整が来ます。買えなかった銘柄は明日もいくらでもあります。'],
    ['뉴스가 유튜브·커뮤니티까지 돌았다면, 그 재료는 이미 모두가 알고 있습니다.', 'If the news reached YouTube and forums, everyone already knows it.', '新闻都传到视频网站和论坛了，说明所有人都已经知道了。', 'ニュースが YouTube や掲示板まで回っているなら、その材料はすでに周知です。'],
    ['손절 가격을 지금 못 정하겠다면, 그건 매수가 아니라 도박입니다.', "If you cannot name your stop-loss price now, that's not an entry — it's gambling.", '现在说不出止损价的话，那不是买入而是赌博。', '今すぐ損切り価格を決められないなら、それは投資ではなく賭けです。'],
    ['FOMO는 기대수익률이 아니라 조바심의 다른 이름이에요.', 'FOMO is not expected return — it is just impatience.', 'FOMO 不是预期收益率，而是焦躁的另一个名字。', 'FOMO は期待リターンではなく、焦りの別名です。'],
    ['몰빵해서 맞으면 교만, 틀리면 원망뿐입니다. 오늘은 10주만.', 'All-in wins bring arrogance; losses bring only blame. Ten shares is enough today.', '梭哈赢了只剩骄傲，输了只剩埋怨。今天先买10股吧。', '全力投資は当たれば傲慢、外せば恨みだけ。今日は10株だけにしましょう。'],
    ['지금 사면 물릴 확률이 조금 더 높습니다. 10초 뒤에도 같은 생각인지 확인해 보세요.', 'Buying now has a slightly higher chance of getting stuck. Check in 10 seconds if you still feel the same.', '现在买入被套的概率略高，10秒后再确认是否还这么想。', '今買うと含み損になる確率が少し高い。10秒後に同じ考えか確かめましょう。'],
    ['남들 수익률 화면을 끄면, 갑자기 사고 싶은 마음의 절반이 사라집니다.', 'Close the profit screenshots — half the urge disappears at once.', '关掉别人的收益截图，想买的心就少了一半。', '他人の利益画面を閉じると、買いたい気持ちの半分は消えます。'],
    ['차트 너머의 뉴스·실적·수급을 확인하셨나요? 확인 전엔 사지 않습니다.', 'Did you check the news, earnings and flows behind the chart? Not before that.', '看过图表背后的新闻、业绩和资金流了吗？没看就不买。', 'チャートの裏のニュース・業績・需給は確認しましたか？確認前は買いません。'],
    ['추격매수는 그럴듯한데 손절은 늘 뒤늦습니다. 기준이 없으면 안 사는 게 기술이에요.', 'Chasing always sounds smart, but stop-losses come late. Not buying without a rule is a skill.', '追高总显得有理，止损却总是晚一步。没有标准就不买，也是本事。', '追い買いはもっともらしいのに損切りはいつも遅い。基準がないなら買わないのも技術です。'],
    ['시장은 열기가 식은 뒤에도 계속 문을 엽니다. 오늘 못 사도 내일 기회는 있어요.', 'The market stays open after the heat fades. There is another chance tomorrow.', '热度退去后市场依然开门，今天买不到明天还有机会。', '熱が冷めた後も市場は開いています。今日買えなくても明日もあります。'],
    ['오늘 가장 비싼 것은 주식이 아니라 후회입니다. 10초만 더 버텨요.', 'The most expensive thing today is not the stock — it is regret. Hold on 10 more seconds.', '今天最贵的不是股票，而是后悔。再撑10秒。', '今日いちばん高いのは株ではなく後悔です。あと10秒だけ耐えましょう。'],
  ];
  /* v4.9.4 · ⏳ 뇌동매매 브레이크 업그레이드 — 4가지 상황별 촌철살인 팩트 폭격 + 10초 심호흡 + 오늘의 방어 배지 */
  const BRAKE_SITS = [
    { key: 'rush', ic: '🚀', lbl: 'brSitRush', msgs: [
      ['급등 +20%는 남이 이미 먹은 수익이에요. 지금 사면 그분의 익절 상대가 됩니다.', 'A +20% surge is profit someone else already made. Buying now makes you their exit.', '暴涨20%是别人已经赚到的钱，现在买你就是他们的接盘方。', '急騰+20%は誰かがもう稼いだ利益。今買えばその人の利確の相手になります。'],
      ['거래량 터진 급등주는 뉴스가 늦게 온 개미를 위한 함정이에요. 오늘 못 사도 내일 종목은 넘칩니다.', 'A volume spike after the news is a trap for late ants. Skip it today; tomorrow has plenty.', '新闻晚到、成交量爆出的暴涨股，是给后知后觉者的陷阱。今天不买，明天股票多得是。', 'ニュースが遅れて届いた急騰株は、遅れたアリのための罠です。今日逃しても明日も銘柄はいくらでもあります。'],
      ['누르기 전에 손절가를 말해보세요. 못 말하면 그건 매수가 아니라 도박이에요.', 'Name your stop-loss before tapping. If you cannot, that is gambling, not investing.', '按买入前先说止损价。说不出来，那不是投资而是赌博。', '押す前に損切り価格を言ってみてください。言えなければ投資ではなく賭けです。'],
      ['지금 설렘은 수익 기대가 아니라 조바심이에요. 10초 버티면 절반은 사라집니다.', 'That thrill is impatience, not expected return. Hold 10 seconds and half of it fades.', '现在的兴奋不是收益期待，而是焦躁。撑过10秒，一半就消失了。', '今の高ぶりは期待リターンではなく焦りです。10秒耐えれば半分は消えます。'],
      ['급등 뒤엔 긴 횡보가 옵니다. 오늘 안 사도 계좌는 멀쩡합니다.', 'After a surge come long sideways days. Not buying today keeps your account intact.', '暴涨之后是漫长的横盘。今天不买，账户安然无恙。', '急騰の後には長い横ばいが来ます。今日買わなくても口座は無事です。'],
    ] },
    { key: 'panic', ic: '😭', lbl: 'brSitPanic', msgs: [
      ['지금 파는 가격은 공포 가격이지 가치 가격이 아니에요. -7%에서 던진 사람은 대개 +3%에서 후회합니다.', 'This sell price is a fear price, not a value price. Most who dump at -7% regret it at +3%.', '现在卖出的价格是恐惧价，不是价值价。在-7%割掉的人常在+3%时后悔。', '今の売り値は恐怖値であり、価値ではありません。-7%で投げた人は+3%で後悔します。'],
      ['손절은 "미리 정한" 가격에서 하는 거예요. 지금 마음이 정하는 건 손절이 아니라 패닉이에요.', 'A stop-loss is taken at a price set in advance. What your heart decides now is panic.', '止损是提前定好的价格。现在心情决定的不是止损而是恐慌。', '損切りは「あらかじめ決めた」価格でするものです。今の気持ちが決めるのは損切りではなくパニックです。'],
      ['빨간 화면에서 누르는 매도는 대부분 바닥 근처예요. 10초만 숨 쉬고 지수부터 보세요.', 'Most sells pressed on a red screen land near the bottom. Breathe 10 seconds and look at the index.', '在满屏红色时按下卖出，大多在底部附近。先深呼吸10秒，看一眼指数。', '真っ赤な画面で押す売りは、たいてい底値付近です。10秒呼吸して指数から見てみましょう。'],
      ['하락장에도 거래소는 문을 닫지 않아요. 오늘 다 팔지 않아도 내일 결정할 수 있습니다.', 'The exchange does not close in a falling market. You can decide tomorrow without selling everything today.', '下跌时交易所也不会关门。今天不必全卖，明天还可以决定。', '下落相場でも取引所は閉まりません。今日全部売らなくても明日決められます。'],
      ['패닉에 팔면 그 돈은 누군가의 저가 매수가 됩니다. 그 사람이 나일 수도 있어요.', 'When you sell in panic, someone gets a bargain. That someone could be you.', '恐慌卖出，那笔钱就成了别人的低价买入。那个人也可能是你。', 'パニックで売ると、そのお金は誰かの安値拾いになります。その誰かがあなたかもしれません。'],
    ] },
    { key: 'avg', ic: '🔥', lbl: 'brSitAvg', msgs: [
      ['본전이 그리워서 물타기하면 물타기가 아니라 평단 자책이 돼요. 왜 떨어졌는지부터 답하세요.', 'Averaging down just to get back to even becomes self-punishment. Answer why it fell first.', '只想回本就补仓，不是补仓而是自责。先回答它为什么跌。', '元本を取り戻したくてナンピンすると、ナンピンではなく自責になります。なぜ下がったのか先に答えましょう。'],
      ['떨어지는 칼날에 알몸으로 손대지 마세요. 분할 매수는 5%·10% 간격, 계획된 금액만.', 'Do not grab a falling knife barehanded. Scale in at 5% and 10% steps, only with planned money.', '别徒手去接下跌的刀。分批买入按5%·10%间隔，只用计划内的钱。', '落ちる刃に素手で触らないでください。分割買いは5%・10%刻み、計画した金額だけ。'],
      ['물타기 후 총 투자금이 늘면 다시 떨어질 때 손실도 커져요. 총 손실 한도를 먼저 정하세요.', 'After averaging down, a further drop costs more. Set your total loss limit first.', '补仓后总投入变大，再跌时亏损也更大。先定好总亏损上限。', 'ナンピンで総投資額が増えると、また下がったときの損失も大きくなります。先に総損失の上限を決めましょう。'],
      ['본전은 시장이 정해주는 게 아니에요. 그 주식이 오를 이유가 아직 있나요?', 'The market does not owe you break-even. Does this stock still have a reason to rise?', '回本不是市场欠你的。这只股票还有上涨的理由吗？', '元本は市場が決めてくれるものではありません。その株にまだ上がる理由がありますか？'],
      ['지금 넣는 돈은 본전 깎기가 아니라 새로운 투자예요. 처음 사는 마음으로 다시 판단하세요.', 'Money added now is a new investment, not a break-even fix. Judge it as if buying for the first time.', '现在投进去的钱不是摊平成本，而是一笔新的投资。用第一次买的心态重新判断。', '今入れるお金は元本を下げるためではなく新しい投資です。初めて買う気持ちで判断し直しましょう。'],
    ] },
    { key: 'revenge', ic: '⚡', lbl: 'brSitRevenge', msgs: [
      ['방금 손실을 만회하려는 매매는 시장에 대한 복수가 아니라 내 계좌에 대한 복수예요.', 'Trading to win back a fresh loss is not revenge on the market — it is revenge on your account.', '为了挽回刚才的亏损而交易，不是向市场复仇，而是向自己的账户复仇。', 'さっきの損失を取り返すための取引は、市場への復讐ではなく自分の口座への復讐です。'],
      ['손절한 뒤 10분 만에 다시 들어가면 같은 종목에 두 번 물릴 확률이 높아요.', 'Jumping back in 10 minutes after a stop-loss often means getting caught twice by the same stock.', '止损后10分钟又进场，很可能被同一只股票套两次。', '損切りして10分でまた入ると、同じ銘柄に二度捕まる確率が高いです。'],
      ['오늘 두 번 틀렸다면 세 번째는 더 커집니다. 화면을 끄고 산책이 제일 좋은 매매예요.', 'If you were wrong twice today, the third size grows. Turning off the screen and walking is the best trade.', '今天错两次，第三次会更大。关掉屏幕去散步才是最好的交易。', '今日二度間違えたなら三度目はもっと大きくなります。画面を消して散歩が一番の取引です。'],
      ['복수매매는 이익을 노리는 게 아니라 수치심을 지우려는 거예요. 오늘은 장을 닫으세요.', 'Revenge trading is not about profit — it is about erasing shame. Close the market for today.', '报复交易不是为了盈利，而是为了抹掉羞耻感。今天就收盘吧。', 'リベンジトレードは利益を狙うのではなく、恥ずかしさを消すためのものです。今日はもう閉めましょう。'],
      ['한 번의 손실로 멘탈이 흔들릴 때는 24시간 휴식이 최고의 수익률이에요.', 'When one loss shakes your mind, a 24-hour rest is the best return.', '一次亏损动摇了心态时，24小时休息是最好的收益率。', '一度の損失でメンタルが揺れたときは、24時間の休憩が最高のリターンです。'],
    ] },
  ];
  const BRAKE_GRADES = [
    { min: 0, key: 'brGrade0', ic: '🌱', col: '#94a3b8' },
    { min: 1, key: 'brGrade1', ic: '🥉', col: '#c98c54' },
    { min: 3, key: 'brGrade2', ic: '🥈', col: '#cbd5e1' },
    { min: 5, key: 'brGrade3', ic: '🥇', col: '#f5c451' },
    { min: 8, key: 'brGrade4', ic: '💎', col: '#6ee7f9' },
    { min: 12, key: 'brGrade5', ic: '👑', col: '#ffe7b0' },
  ];
  function brakeSitOf(key) {
    for (let i = 0; i < BRAKE_SITS.length; i++) if (BRAKE_SITS[i].key === key) return BRAKE_SITS[i];
    return null;
  }
  function brakeGradeOf(count) {
    let idx = 0;
    for (let i = 0; i < BRAKE_GRADES.length; i++) if (count >= BRAKE_GRADES[i].min) idx = i;
    const gr = BRAKE_GRADES[idx];
    return { idx: idx, key: gr.key, ic: gr.ic, col: gr.col, next: idx < BRAKE_GRADES.length - 1 ? BRAKE_GRADES[idx + 1] : null };
  }
  function brakeStats() {
    const today = kstYmd();
    const s = store('brake.stats');
    const o = s && typeof s === 'object' ? s : {};
    const same = o.day === today;
    return {
      day: today,
      count: same ? Math.max(0, Math.floor(num(o.count) || 0)) : 0,
      total: Math.max(0, Math.floor(num(o.total) || 0)),
      best: same ? Math.max(0, Math.floor(num(o.best) || 0)) : 0,
    };
  }
  /* 📷 방어 배지 카드 — 1080px 다크&골드 PNG */
  function brakeBadgeCanvas(info) {
    const W = 432, PAD = 24, inner = W - PAD * 2, H = 620;
    const { cv, g } = capBase(W, H);
    capBrandRow(g, W, PAD, 38, kstYmd() + ' ' + kstHM() + ' KST');
    const head = '🛡️ ' + T('brBadgeT');
    g.font = '850 13px ' + FONT;
    const hw = g.measureText(head).width + 28;
    capRound(g, (W - hw) / 2, 54, hw, 30, 15);
    g.fillStyle = 'rgba(245,196,81,0.14)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.6)'; g.lineWidth = 1.1; g.stroke();
    g.fillStyle = '#ffe7b0'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(head, W / 2, 70);
    g.textBaseline = 'alphabetic';
    /* 메달 */
    const cx = W / 2, cy = 188, r = 78;
    const mg = g.createRadialGradient(cx - 20, cy - 30, 8, cx, cy, r);
    mg.addColorStop(0, 'rgba(255,246,205,0.30)'); mg.addColorStop(1, 'rgba(245,196,81,0.06)');
    g.fillStyle = mg; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fill();
    g.strokeStyle = info.col || '#f5c451'; g.lineWidth = 3.5; g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.stroke();
    g.setLineDash([3, 4]); g.strokeStyle = 'rgba(245,196,81,0.5)'; g.lineWidth = 1.2; g.beginPath(); g.arc(cx, cy, r - 9, 0, Math.PI * 2); g.stroke(); g.setLineDash([]);
    g.font = '900 78px ' + FONT; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff4d6';
    g.fillText('🛡️', cx, cy + 6);
    g.textBaseline = 'alphabetic';
    /* 등급 */
    const gf = sjFit(g, (info.ic || '') + ' ' + T(info.gradeKey || 'brGrade0'), inner - 16, 25, 900, 15);
    g.fillStyle = '#ffe7b0'; g.font = '900 ' + gf.size + 'px ' + FONT; g.textAlign = 'center';
    g.fillText(gf.text, cx, 314);
    g.fillStyle = '#b9a982'; g.font = '800 10.5px ' + FONT;
    g.fillText(T('brGradeLbl'), cx, 334);
    /* 오늘 방어 횟수 */
    g.fillStyle = '#fff4d6'; g.font = '900 44px ' + FONT;
    g.fillText(String(info.count || 0) + (LANG === 'ko' ? '회' : ''), cx, 398);
    g.fillStyle = '#f5c451'; g.font = '800 13px ' + FONT;
    g.fillText(T('brDefCount', { n: info.count || 0 }), cx, 420);
    /* 이번에 참은 상황 */
    const sit = brakeSitOf(info.sitKey || '');
    if (sit) {
      const sf = sjFit(g, sit.ic + ' ' + T(sit.lbl) + ' — ' + T('brBadgeSit'), inner - 20, 12.5, 800, 8.5);
      capRound(g, PAD, 442, inner, 44, 12);
      g.fillStyle = 'rgba(245,196,81,0.07)'; g.fill();
      g.strokeStyle = 'rgba(245,196,81,0.26)'; g.lineWidth = 1; g.stroke();
      g.fillStyle = '#ffe7b0'; g.font = '800 ' + sf.size + 'px ' + FONT; g.textAlign = 'center';
      g.fillText(sf.text, cx, 470);
    }
    g.fillStyle = '#b9a982'; g.font = '700 11.5px ' + FONT; g.textAlign = 'center';
    g.fillText(T('brBadgeQuote'), cx, 514);
    g.fillStyle = '#8a7a57'; g.font = '700 9.5px' + ' ' + FONT;
    g.fillText(T('brBadgeBest', { n: info.best || 0, t: info.total || 0 }), cx, 536);
    capFooter(g, W, PAD, H - 46);
    const name = 'market-live-brake-badge-' + kstYmdCompact() + '-' + kstHM().replace(':', '') + '.png';
    const lines = [
      '🛡️ ' + T('brBadgeT') + ' · ' + T('brand'),
      (info.ic || '') + ' ' + T(info.gradeKey || 'brGrade0') + ' · ' + T('brDefCount', { n: info.count || 0 }),
      sit ? (sit.ic + ' ' + T(sit.lbl) + ' — ' + T('brBadgeSit')) : '',
      '“' + T('brBadgeQuote') + '”',
      '— https://chartlive.github.io/',
    ].filter(Boolean);
    return { cv, name, text: lines.join('\n') };
  }
  function mountBrake(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('section', 'w480 w480-card w480-brake');
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">⏳</span>
        <div class="w480-hd-t"><b>${esc(T('brTitle'))}</b><small>${esc(T('brSub'))}</small></div>
        <span class="w480-badge">10s</span>
      </div>
      <p class="w480-br-lede">${esc(T('brLede'))}</p>
      <div class="w480-br-def"></div>
      <p class="w480-br-pick">${esc(T('brPick'))}</p>
      <div class="w480-br-sits">
        ${BRAKE_SITS.map((s) => `<button type="button" class="w480-br-sit" data-sit="${s.key}"><i aria-hidden="true">${s.ic}</i> <span>${esc(T(s.lbl))}</span></button>`).join('')}
      </div>
      <div class="w480-br-stage" hidden>
        <div class="w480-br-sitbadge"></div>
        <div class="w480-br-ring" style="--p:100"><b>10</b><span>s</span></div>
        <p class="w480-br-msg"></p>
        <div class="w480-br-acts"></div>
      </div>`;
    const defEl = root.querySelector('.w480-br-def');
    const pickEl = root.querySelector('.w480-br-pick');
    const sitsEl = root.querySelector('.w480-br-sits');
    const stage = root.querySelector('.w480-br-stage');
    const sitBadgeEl = root.querySelector('.w480-br-sitbadge');
    const ring = root.querySelector('.w480-br-ring');
    const ringN = ring.querySelector('b');
    const msgEl = root.querySelector('.w480-br-msg');
    const acts = root.querySelector('.w480-br-acts');
    let timer = 0, alive = true, state = 'idle', left = 0, curSit = null, used = [], lastInfo = null;

    function paintDef() {
      const st = brakeStats();
      const gr = brakeGradeOf(st.count);
      const nextTxt = gr.next ? T('brNext', { n: Math.max(0, gr.next.min - st.count) }) : T('brMaxGrade');
      if (st.count > 0) {
        defEl.innerHTML = `<span class="w480-br-defem" style="color:${gr.col}">${gr.ic}</span>
          <div class="w480-br-deftx"><b>🛡️ ${esc(T('brDefTitle'))} · ${esc(T('brDefCount', { n: st.count }))}</b>
          <small>${esc(T('brGradeLbl'))} ${esc(T(gr.key))} · ${esc(nextTxt)} · ${esc(T('brDefTotal', { n: st.total }))}</small></div>`;
      } else {
        defEl.innerHTML = `<span class="w480-br-defem">🌱</span><div class="w480-br-deftx"><b>🛡️ ${esc(T('brDefTitle'))}</b><small>${esc(T('brDefNone'))}</small></div>`;
      }
      defEl.dataset.count = String(st.count);
      defEl.dataset.grade = String(gr.idx);
    }
    function recordDefense() {
      const st = brakeStats();
      st.count += 1; st.total += 1; st.best = Math.max(st.best, st.count);
      try { store('brake.stats', { day: st.day, count: st.count, total: st.total, best: st.best }); } catch (_) {}
      return st;
    }
    function pickMsg() {
      const msgs = curSit ? curSit.msgs : BRAKE_MSGS;
      if (used.length >= msgs.length - 1) used = [];
      let i = 0;
      do { i = Math.floor(Math.random() * msgs.length); } while (used.indexOf(i) >= 0);
      used.push(i);
      const row = msgs[i];
      return row[LI()] || row[0];
    }
    function draw() {
      const p = Math.max(0, Math.min(100, Math.round((left / 10) * 100)));
      ring.style.setProperty('--p', String(p));
      ringN.textContent = state === 'done' ? '✓' : String(left);
    }
    function stop() {
      clearInterval(timer); timer = 0; state = 'idle';
      stage.hidden = true; pickEl.hidden = false; sitsEl.hidden = false;
      acts.innerHTML = ''; sitBadgeEl.innerHTML = '';
    }
    function backToPick() {
      clearInterval(timer); timer = 0; state = 'idle';
      stage.hidden = true; pickEl.hidden = false; sitsEl.hidden = false;
      acts.innerHTML = ''; sitBadgeEl.innerHTML = ''; msgEl.textContent = '';
      ring.classList.remove('done');
    }
    function finish(early) {
      clearInterval(timer); timer = 0; state = 'done'; left = 0;
      ring.classList.add('done');
      draw();
      const st = recordDefense();
      const gr = brakeGradeOf(st.count);
      lastInfo = { count: st.count, total: st.total, best: st.best, sitKey: curSit ? curSit.key : '', gradeKey: gr.key, ic: gr.ic, col: gr.col };
      paintDef();
      sitBadgeEl.innerHTML = `<b>🛡️ ${esc(T('brDone'))}</b> <span>${esc(early ? T('brHeldSub') : T('brDoneSub'))} · ${esc(T('brDefCount', { n: st.count }))}</span>`;
      msgEl.textContent = early ? T('brHeld') : T('brVerdict');
      acts.innerHTML = `<button type="button" class="w480-br-badgebtn" data-a="badge">📷 ${esc(T('brBadgeCap'))}</button><button type="button" class="w480-btn sm" data-a="again">${esc(T('brAgain'))}</button><button type="button" class="w480-br-pickbtn" data-a="pick">${esc(T('brOther'))}</button>`;
    }
    function start(sitKey) {
      clearInterval(timer);
      const sk = typeof sitKey === 'string' ? sitKey : (curSit ? curSit.key : 'rush');
      curSit = brakeSitOf(sk) || BRAKE_SITS[0];
      used = [];
      state = 'run'; left = 10;
      ring.classList.remove('done');
      pickEl.hidden = true; sitsEl.hidden = true; stage.hidden = false;
      sitBadgeEl.innerHTML = `<i aria-hidden="true">${curSit.ic}</i> <b>${esc(T(curSit.lbl))}</b>`;
      msgEl.textContent = pickMsg();
      acts.innerHTML = `<button type="button" class="w480-br-hold" data-a="hold">${esc(T('brHold'))}</button><button type="button" class="w480-br-more" data-a="more">${esc(T('brStop'))}</button>`;
      draw();
      timer = setInterval(() => {
        if (!alive) return;
        left -= 1;
        if (left <= 0) { finish(false); return; }
        if (left === 5) msgEl.textContent = pickMsg();
        draw();
      }, 1000);
    }
    function moreTime() {
      if (state !== 'run') return;
      left = Math.min(30, left + 10);
      msgEl.textContent = pickMsg();
      toast(T('brMore'));
      draw();
    }
    function captureBadge() {
      let info = lastInfo;
      if (!info) {
        const st = brakeStats(); const gr = brakeGradeOf(st.count);
        info = { count: st.count, total: st.total, best: st.best, sitKey: curSit ? curSit.key : '', gradeKey: gr.key, ic: gr.ic, col: gr.col };
      }
      let out = null;
      try { out = brakeBadgeCanvas(info); } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return; }
      openWidgetCap(out.cv, out.name, out.text);
    }
    sitsEl.addEventListener('click', (e) => {
      const b = e.target && e.target.closest ? e.target.closest('[data-sit]') : null; if (!b) return;
      start(b.getAttribute('data-sit'));
    });
    acts.addEventListener('click', (e) => {
      const b = e.target && e.target.closest ? e.target.closest('button') : null; if (!b) return;
      if (b.getAttribute('data-a') === 'hold') { finish(true); }
      else if (b.getAttribute('data-a') === 'more') moreTime();
      else if (b.getAttribute('data-a') === 'again') start(curSit ? curSit.key : 'rush');
      else if (b.getAttribute('data-a') === 'pick') backToPick();
      else if (b.getAttribute('data-a') === 'badge') captureBadge();
    });
    paintDef();
    box(container).appendChild(root);
    return {
      el: root, start, stop, captureBadge,
      get state() { return state; },
      get sit() { return curSit ? curSit.key : ''; },
      get stats() { return brakeStats(); },
      refresh() {
        syncLang();
        try {
          const b = root.querySelector('.w480-hd-t b'); if (b) b.textContent = T('brTitle');
          const sm = root.querySelector('.w480-hd-t small'); if (sm) sm.textContent = T('brSub');
          const ld = root.querySelector('.w480-br-lede'); if (ld) ld.textContent = T('brLede');
          pickEl.textContent = T('brPick');
          Array.prototype.forEach.call(sitsEl.querySelectorAll('[data-sit]'), (btn) => {
            const s = brakeSitOf(btn.getAttribute('data-sit')); const sp = btn.querySelector('span');
            if (s && sp) sp.textContent = T(s.lbl);
          });
          paintDef();
          if (state === 'run' && curSit) { const sb = sitBadgeEl.querySelector('b'); if (sb) sb.textContent = T(curSit.lbl); }
        } catch (_) {}
      },
      destroy() { alive = false; clearInterval(timer); root.remove(); },
    };
  }

  /* ── 🔮 사주 만세력 (무료 · 클라이언트 계산 · 양력 기준) ───────── */
  const STEMS = ['갑', '을', '병', '정', '무', '기', '경', '신', '임', '계'];
  const STEMS_H = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸'];
  const BRANCHES = ['자', '축', '인', '묘', '진', '사', '오', '미', '신', '유', '술', '해'];
  const BRANCHES_H = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];
  const STEM_EL = [0, 0, 1, 1, 2, 2, 3, 3, 4, 4];      /* 0 목 1 화 2 토 3 금 4 수 */
  const BRANCH_EL = [4, 2, 0, 0, 2, 1, 1, 2, 3, 3, 2, 4];
  const ELEM_H = ['木', '火', '土', '金', '水'];
  const ELEM_NAMES = [['목', 'Wood', '木', '木'], ['화', 'Fire', '火', '火'], ['토', 'Earth', '土', '土'], ['금', 'Metal', '金', '金'], ['수', 'Water', '水', '水']];
  function elemName(i) { return (ELEM_NAMES[i] || ELEM_NAMES[0])[LI()] || ELEM_NAMES[i][0]; }
  const SUPPORTED_SECTORS = [
    [['바이오·제약', '2차전지 소재', '화학', '교육·엔터'], ['Bio · Pharma', 'Battery materials', 'Chemicals', 'Education · Ent.'], ['生物·制药', '二次电池材料', '化工', '教育·娱乐'], ['バイオ・製薬', '二次電池材料', '化学', '教育・エンタメ']],
    [['반도체·AI', '전기전자', '통신', '방산'], ['Semis · AI', 'Electronics', 'Telecom', 'Defense'], ['半导体·AI', '电子电气', '通信', '国防'], ['半導体・AI', '電機・電子', '通信', '防衛']],
    [['건설·시멘트', '리츠·부동산', '식품·농업', '보험'], ['Construction', 'REITs · Real estate', 'Food · Agri', 'Insurance'], ['建设·水泥', 'REITs·房地产', '食品·农业', '保险'], ['建設・セメント', 'リート・不動産', '食品・農業', '保険']],
    [['은행·증권', '철강·금속', '자동차', '기계·조선'], ['Banks · Brokers', 'Steel · Metals', 'Autos', 'Machinery · Shipbuilding'], ['银行·证券', '钢铁·金属', '汽车', '机械·造船'], ['銀行・証券', '鉄鋼・金属', '自動車', '機械・造船']],
    [['해운·항공', '물류·유통', '정유·가스', '게임·미디어'], ['Shipping · Airlines', 'Logistics · Retail', 'Oil · Gas', 'Games · Media'], ['海运·航空', '物流·流通', '炼油·燃气', '游戏·媒体'], ['海運・航空', '物流・流通', '精油・ガス', 'ゲーム・メディア']],
  ];
  const SAJU_HABITS = [
    ['장 시작 직후 추격매수', 'Chasing right after the open', '开盘后立刻追高', '寄り付き直後の追い買い'],
    ['SNS 수익 인증 보고 따라 사기', 'Buying after seeing profit screenshots', '看到晒收益就跟买', 'SNSの利益報告を見て飛びつく'],
    ['손절선 없이 물타기', 'Averaging down with no stop-loss', '没有止损线就补仓', '損切り線なしのナンピン'],
    ['급등 뉴스 보고 늦게 진입하기', 'Entering late after the surge news', '看到暴涨新闻才追进', '急騰ニュースを見てから遅れて参入'],
    ['커뮤니티 루머에 흔들려 매매하기', 'Trading on community rumors', '被论坛传闻牵着走', '掲示板の噂に揺れて売買'],
    ['장 마감 직전 충동 청산', 'Impulsive selling just before the close', '收盘前冲动清仓', '大引け直前の衝動的な手仕舞い'],
    ['한 종목 몰빵', 'All-in on one stock', '单吊一只股票', '1銘柄に全力投入'],
    ['수익 조금 났을 때 조급한 익절', 'Rushing to take a small profit', '刚赚一点就着急止盈', '少し利益が出ただけで慌てて利確'],
    ['체결가 확인 없이 시장가 연타', 'Mashing market orders without checking the price', '不看成交价就连敲市价单', '価格を確認せず成行を連打'],
    ['남의 목표가를 내 목표가로 착각하기', "Mistaking someone else's target for yours", '把别人的目标价当成自己的', '他人の目標株価を自分のものと勘違い'],
  ];
  function pzHash(s) {
    let h = 2166136261;
    const t = String(s);
    for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function jdnOf(y, m, d) {
    const a = Math.floor((14 - m) / 12), yy = y + 4800 - a, mm = m + 12 * a - 3;
    return d + Math.floor((153 * mm + 2) / 5) + 365 * yy + Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400) - 32045;
  }
  /* 절기(월 경계) 양력 근사 — [월, 일, 지지idx, 월순번(1=인월)] */
  const SAJU_TERMS = [[1, 6, 1, 12], [2, 4, 2, 1], [3, 6, 3, 2], [4, 5, 4, 3], [5, 6, 5, 4], [6, 6, 6, 5], [7, 7, 7, 6], [8, 8, 8, 7], [9, 8, 9, 8], [10, 8, 10, 9], [11, 7, 11, 10], [12, 7, 0, 11]];
  function sajuPillars(y, m, d, hour) {
    /* 연주 — 입춘(2/4) 전이면 전년 */
    const sy = (m < 2 || (m === 2 && d < 4)) ? y - 1 : y;
    const yS = ((sy - 4) % 10 + 10) % 10, yB = ((sy - 4) % 12 + 12) % 12;
    /* 월주 — 마지막으로 지난 절기의 지지·월순번 */
    let mB = 0, mo = 11;
    for (const t of SAJU_TERMS) if (m > t[0] || (m === t[0] && d >= t[1])) { mB = t[2]; mo = t[3]; }
    const mS = ((yS % 5) * 2 + 2 + (mo - 1)) % 10;
    /* 일주 — JDN 기준(2000-01-01 = 무오 戊午 · 60갑자 54번 위치) */
    const dIdx = (jdnOf(y, m, d) + 49) % 60;
    const dS = dIdx % 10, dB = dIdx % 12;
    /* 시주 — 시간을 모르면 null */
    let hourP = null;
    if (isNum(hour) && hour >= 0 && hour <= 23) {
      const hB = Math.floor(((hour + 1) % 24) / 2);
      const hS = (dS * 2 + hB) % 10;
      hourP = { s: hS, b: hB };
    }
    const cols = [{ s: yS, b: yB }, { s: mS, b: mB }, { s: dS, b: dB }].concat(hourP ? [hourP] : []);
    const elems = [0, 0, 0, 0, 0];
    cols.forEach((c) => { elems[STEM_EL[c.s]] += 1; elems[BRANCH_EL[c.b]] += 1; });
    return { year: { s: yS, b: yB }, month: { s: mS, b: mB }, day: { s: dS, b: dB }, hour: hourP, elems, dayIdx: dIdx, sy };
  }
  function sajuToday(now) {
    const t = kst(now === undefined ? Date.now() : now);
    const y = t.getUTCFullYear(), m = t.getUTCMonth() + 1, d = t.getUTCDate();
    const idx = (jdnOf(y, m, d) + 49) % 60;
    return { y, m, d, idx, s: idx % 10, b: idx % 12, ymd: y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0') };
  }
  function sajuFortune(pil, today, sex) {
    const el = pil.elems;
    let dom = 0, weak = 0;
    for (let i = 1; i < 5; i++) { if (el[i] > el[dom]) dom = i; if (el[i] < el[weak]) weak = i; }
    const ts = STEM_EL[today.s], tb = BRANCH_EL[today.b];
    let score = 52;
    if (ts === weak || tb === weak) score += 14;        /* 부족한 오행을 오늘 일진이 채워준다 */
    if (ts === dom) score -= 10;                        /* 이미 넘치는 기운 — 욕심·과열 주의 */
    if (today.s === pil.day.s) score += 2;
    const db = pil.day.b;
    const diff = Math.min((today.b - db + 12) % 12, (db - today.b + 12) % 12);
    let rel = 'neutral';
    if (diff === 6) { score -= 12; rel = 'chung'; }
    else if (diff === 0) { score += 4; rel = 'same'; }
    else if ((db === 0 && today.b === 1) || (db === 1 && today.b === 0) ||
             (db === 2 && today.b === 11) || (db === 11 && today.b === 2) ||
             (db === 3 && today.b === 10) || (db === 10 && today.b === 3) ||
             (db === 4 && today.b === 9) || (db === 9 && today.b === 4) ||
             (db === 5 && today.b === 8) || (db === 8 && today.b === 5) ||
             (db === 6 && today.b === 7) || (db === 7 && today.b === 6)) { score += 10; rel = 'hap'; }
    const seed = pzHash(today.ymd + '|' + pil.dayIdx + '|' + String(sex || '') + '|' + today.idx);
    score += (seed % 13) - 6;
    score = Math.max(12, Math.min(98, Math.round(score)));
    /* 잘 맞는 섹터 — 부족한 오행(보완)에서 2개 + 오늘 일진 오행에서 1개 */
    const sec = SUPPORTED_SECTORS[weak][LI()] || SUPPORTED_SECTORS[weak][0];
    const secT = SUPPORTED_SECTORS[ts][LI()] || SUPPORTED_SECTORS[ts][0];
    const sectors = [];
    const k1 = seed % sec.length;
    sectors.push(sec[k1], sec[(k1 + 1) % sec.length]);
    const extra = secT[(seed >>> 3) % secT.length];
    if (sectors.indexOf(extra) < 0) sectors.push(extra);
    const habit = SAJU_HABITS[(seed >>> 4) % SAJU_HABITS.length][LI()] || SAJU_HABITS[(seed >>> 4) % SAJU_HABITS.length][0];
    return { score, dom, weak, todayStemEl: ts, todayBranchEl: tb, lucky: weak, sectors, habit, seed, rel };
  }
  /* ── v4.8.30 · 사주 풀이 — 일간(천간) 기본 투자 기질 + 오늘 일진 십신(비겁·식상·재성·관성·인성) + 매매 전략·주의 ── */
  const SAJU_DAY_MASTER = [
    '일간이 갑(甲)목인 당신은 큰 나무처럼 곧고 성장 지향형이라, 실적이 받쳐주는 우량주를 골라 길게 들고 가는 정공법이 잘 맞아요 — 다만 내 고집이 과신으로 번지면 손절이 늦어질 수 있어요.',
    '일간이 을(乙)목인 당신은 풀·덩굴처럼 유연하게 흐름에 적응하는 타입이라, 추세 추종과 눌림목 매매에 강해요 — 다만 남의 말에 휩쓸리면 매매가 잦아지니 기준 가격을 메모해 두세요.',
    '일간이 병(丙)화인 당신은 태양처럼 밝고 과감해 주도주를 먼저 알아보는 눈이 있어요 — 다만 기대감이 커진 테마에서 흥분해 추격매수하는 순간이 가장 위험해요.',
    '일간이 정(丁)화인 당신은 촛불처럼 섬세하고 통찰력이 좋아 뉴스·수급의 작은 변화를 잘 읽어요 — 다만 불안에 흔들려 잦은 매매를 반복하지 않게 오늘의 매매 횟수를 정해 두세요.',
    '일간이 무(戊)토인 당신은 산처럼 듬직하고 안정 지향형이라, 배당주·우량주를 묵묵히 모으는 데 강해요 — 다만 기회비용을 놓치지 않도록 분할 매수 기준을 미리 정해 두세요.',
    '일간이 기(己)토인 당신은 밭처럼 묵묵히 일궈 쌓는 저축형이라, 적립식 분할매수에 강하고 변동성이 큰 종목보다 꾸준한 현금 흐름이 있는 종목이 잘 맞아요 — 조급한 일시 매수만 피하세요.',
    '일간이 경(庚)금인 당신은 칼처럼 결단이 빠르고 승부 기질이 있어요 — 다만 레버리지·단타에 과열되면 손실도 커지니 손절선을 산 날에 바로 정해 두세요.',
    '일간이 신(辛)금인 당신은 보석처럼 정밀하고 기준이 까다로워 저평가 가치주를 잘 골라내요 — 다만 완벽한 자리만 기다리다 타이밍을 놓치지 않게 분할 진입을 아껴 두세요.',
    '일간이 임(壬)수인 당신은 바다처럼 유동적이고 스케일이 커서 수급과 유동성을 읽는 감각이 좋아요 — 다만 손익 변동이 커질 수 있으니 투자 비중을 일정하게 유지하세요.',
    '일간이 계(癸)수인 당신은 이슬·비처럼 섬세하고 감지력이 뛰어나 정보 수집과 심리 읽기에 강해요 — 다만 소문·루머에 민감하니 확인되지 않은 재료로는 매매하지 마세요.',
  ];
  /* 일간(나) → 오늘 천간(일진)의 십신: 0 비겁 · 1 식상 · 2 재성 · 3 관성 · 4 인성 */
  function sajuTenGod(dayStem, otherStem) {
    const me = STEM_EL[dayStem], you = STEM_EL[otherStem];
    const samePol = (dayStem % 2) === (otherStem % 2);
    const off = (you - me + 5) % 5;
    const grp = ['비겁', '식상', '재성', '관성', '인성'][off];
    const name = [
      samePol ? '비견' : '겁재',
      samePol ? '식신' : '상관',
      samePol ? '편재' : '정재',
      samePol ? '편관' : '정관',
      samePol ? '편인' : '정인',
    ][off];
    return { grp, name, off };
  }
  const SAJU_TENGOD = {
    비겁: [
      '오늘은 나와 같은 기운인 {name}(비겁)이 들어와 자기 확신이 커지는 날이니, 분산과 소액 테스트로만 접근하고 한 종목 몰빵은 피하세요.',
      '오늘은 나와 같은 기운인 {name}(비겁)이 들어와 자신감이 오르는 대신 남의 수익 인증에 자극받기 쉬우니, 이미 오른 종목을 따라 사지 말고 내 기준 가격만 지키세요.',
    ],
    식상: [
      '오늘은 내 기운이 밖으로 뻗는 {name}(식상)의 날이라 아이디어와 정보로 새 기회를 찾기 좋지만, 말과 매매가 함께 과해지지 않게 즉흥 추격매수는 줄이세요.',
      '오늘은 표현과 실행의 기운인 {name}(식상)이 활발한 날이라 준비해 둔 시나리오대로 움직이면 좋은 결과를 얻기 쉬우니, 화제가 된 뒤 뒤따라 들어가는 매수만 조심하세요.',
    ],
    재성: [
      '오늘은 내가 재물을 잡는 {name}(재성)의 날이라 실적·배당·현금 흐름에 눈이 가고 수익 기회가 보일 수 있으니, 익절 가격을 미리 정해 두고 분할로만 접근하세요.',
      '오늘은 재물과 결과를 뜻하는 {name}(재성)이 들어온 날이라 봐 둔 종목의 가치가 확인될 수 있으니, 계획했던 수량만큼만 분할로 사고 과한 레버리지는 피하세요.',
    ],
    관성: [
      '오늘은 나를 누르는 {name}(관성)의 날이라 리스크·규제·뉴스가 매매를 제약하니, 신규 매수보다 보유 종목의 손절선을 다시 확인하는 방어가 우선이에요.',
      '오늘은 규율과 책임을 뜻하는 {name}(관성)이 강한 날이라 시장이 보수적으로 흐르기 쉬우니, 현금 비중을 지키고 계획에 없던 종목은 참는 게 상책이에요.',
    ],
    인성: [
      '오늘은 나를 채워주는 {name}(인성)의 날이라 리서치·공부·조언이 잘 통해 차분히 기준을 세우기 좋지만, 생각만 길어지지 않게 기준 가격에 오면 소액 분할로 들어가세요.',
      '오늘은 배움과 도움의 기운인 {name}(인성)이 들어온 날이라 공시와 전문가 의견을 꼼꼼히 읽어 보기 좋으니, 고민만 하다 타이밍을 놓치지 않게 체크 포인트를 정해 두세요.',
    ],
  };
  /* 풀이 문단 — [일간 기질, 오늘 십신, 점수·관계·전략, 조심할 습관] 4문장 */
  function sajuReading(pil, today, f) {
    const tg = sajuTenGod(pil.day.s, today.s);
    const dm = SAJU_DAY_MASTER[pil.day.s] || SAJU_DAY_MASTER[0];
    const pool = SAJU_TENGOD[tg.grp] || SAJU_TENGOD.비겁;
    const tgLine = pool[(f.seed >>> 2) % pool.length].replace('{name}', tg.name);
    const band = f.score >= 80 ? '기운이 우호적이니 준비해 둔 계획대로 단계적으로 실행해 볼 만해요'
      : f.score >= 65 ? '무난한 흐름이니 욕심보다 원칙을 지키는 쪽이 남는 장사예요'
      : f.score >= 50 ? '오르내림이 번갈아 올 수 있으니 관망하거나 소액으로만 테스트해 보세요'
      : '기운이 약한 날이니 현금 비중을 지키고 지켜보는 게 최선이에요';
    let relC = '.';
    if (f.rel === 'chung') relC = ' — 일지와 일진이 충(冲)이라 급변동에 대비해 손절선을 꼭 챙기세요.';
    else if (f.rel === 'hap') relC = ' — 일지와 일진이 합(合)을 이뤄 거래가 순조로울 수 있어요.';
    else if (f.rel === 'same') relC = ' — 일지와 같은 기운이라 과신만 피하면 무난해요.';
    const s3 = '오늘 투자운은 ' + f.score + '점으로 ' + band + relC;
    const s4 = '가장 조심할 습관은 "' + f.habit + '"이에요 — 이 버릇만 참아도 오늘 손실을 크게 줄일 수 있어요.';
    return [dm, tgLine, s3, s4];
  }
  function sajuShareText(pil, today, f, opt) {
    const o = opt || {};
    const jar = (c) => STEMS_H[c.s] + BRANCHES_H[c.b];
    const pTxt = [jar(pil.year), jar(pil.month), jar(pil.day)].join(' ') + ' ' + (pil.hour ? jar(pil.hour) : T('sjHourUnknown'));
    const elTxt = ELEM_H.map((e, i) => e + pil.elems[i]).join(' ');
    const tTxt = STEMS_H[today.s] + BRANCHES_H[today.b] + (LANG === 'ko' ? '일' : '');
    const hourTxt = (o.hour === undefined || o.hour === null || o.hour < 0) ? T('sjUnknown') : String(o.hour).padStart(2, '0') + ':00';
    return [
      '🔮 ' + T('sjShareTitle') + ' · ' + today.ymd.replace(/-/g, '.'),
      T('sjBirth') + ' ' + (o.date || '') + ' (' + hourTxt + ')' + (o.sexLabel ? ' · ' + o.sexLabel : ''),
      T('sjPillars') + ' ' + pTxt,
      T('sjElemTitle') + ' ' + elTxt,
      T('sjToday') + ' ' + tTxt + ' (' + ELEM_H[f.todayStemEl] + ') · ' + T('sjScore') + ' ' + f.score + T('sjScoreUnit'),
      T('sjSectors') + ': ' + f.sectors.join(', '),
      T('sjHabit') + ': ' + f.habit,
      T('sjRead') + ': ' + sajuReading(pil, today, f).join(' '),
      '— ' + T('brand') + ' · ' + T('pzTitle'),
    ].join('\n');
  }

  /* ── v4.8.29 · 🖼️ 사주 '오늘의 투자 운세' 카드 — 다크&골드 1050px 세로 PNG ── */
  const SJ_CARD_EL = ['#4ecb7a', '#ff6b5e', '#e0b84a', '#d7dbe4', '#5a94ff'];
  function sjRound(g, x, y, w, h, r) {
    const rr = Math.max(0, Math.min(r, w / 2, h / 2));
    g.beginPath();
    g.moveTo(x + rr, y);
    g.arcTo(x + w, y, x + w, y + h, rr);
    g.arcTo(x + w, y + h, x, y + h, rr);
    g.arcTo(x, y + h, x, y, rr);
    g.arcTo(x, y, x + w, y, rr);
    g.closePath();
  }
  function sjWrap(g, text, maxW) {
    const out = [];
    const words = String(text == null ? '' : text).split(/\s+/).filter(Boolean);
    let cur = '';
    const byChar = (w) => {
      for (const ch of Array.from(w)) {
        if (cur && g.measureText(cur + ch).width > maxW) { out.push(cur); cur = ''; }
        cur += ch;
      }
    };
    for (const w of words) {
      const cand = cur ? cur + ' ' + w : w;
      if (g.measureText(cand).width <= maxW) { cur = cand; continue; }
      if (cur) { out.push(cur); cur = ''; }
      if (g.measureText(w).width <= maxW) cur = w; else byChar(w);
    }
    if (cur) out.push(cur);
    return out;
  }
  function sjFit(g, text, maxW, size, weight, min) {
    let s = size;
    const str = String(text == null ? '' : text);
    while (s > (min || 8)) {
      g.font = weight + ' ' + s + 'px ' + FONT;
      if (g.measureText(str).width <= maxW) break;
      s -= 0.5;
    }
    g.font = weight + ' ' + s + 'px ' + FONT;
    return { text: str, size: s };
  }
  function sajuCardText(last) {
    const pil = last.pil, td = last.today, f = last.f;
    const jar = (c) => STEMS_H[c.s] + BRANCHES_H[c.b];
    const pTxt = [jar(pil.year), jar(pil.month), jar(pil.day)].join(' ') + ' ' + (pil.hour ? jar(pil.hour) : T('sjHourUnknown'));
    const elTxt = ELEM_H.map((e, i) => e + pil.elems[i]).join(' ');
    return [
      '🔮 ' + T('sjShareTitle') + ' · ' + td.ymd.replace(/-/g, '.'),
      T('sjToday') + ' ' + STEMS_H[td.s] + BRANCHES_H[td.b] + (LANG === 'ko' ? '일' : '') + ' (' + ELEM_H[STEM_EL[td.s]] + ') · ' + T('sjScore') + ' ' + f.score + T('sjScoreUnit'),
      T('sjPillars') + ' ' + pTxt,
      T('sjElemTitle') + ' ' + elTxt,
      T('sjSectors') + ': ' + f.sectors.join(', '),
      T('sjHabit') + ': ' + f.habit,
      T('sjRead') + ': ' + sajuReading(pil, td, f).join(' '),
      '— ' + T('brand') + ' · https://chartlive.github.io/',
    ].join('\n');
  }
  function sajuCardCanvas(last) {
    const S = 2.5, W = 420, PAD = 24, inner = W - PAD * 2;
    const pil = last.pil, td = last.today, f = last.f;
    const grade = f.score >= 80 ? T('sjGHigh') : f.score >= 65 ? T('sjGGood') : f.score >= 50 ? T('sjGMid') : T('sjGLow');
    const relTxt = f.rel === 'chung' ? T('sjChung') : f.rel === 'hap' ? T('sjHapGood') : f.rel === 'same' ? T('sjSame') : T('sjNeutral');
    const wd = T(DAYKEY[new Date(Date.UTC(td.y, td.m - 1, td.d)).getUTCDay()]);
    const dateTxt = td.ymd.replace(/-/g, '.') + ' (' + wd + ')';
    const dayTxt = STEMS_H[td.s] + BRANCHES_H[td.b] + (LANG === 'ko' ? '일' : '');
    const dayElTxt = ELEM_H[STEM_EL[td.s]] + (LANG === 'ko' ? ' ' + elemName(STEM_EL[td.s]) : '');

    /* 측정용 — 줄 수를 먼저 잡아 카드 높이를 정한다 */
    const mcv = document.createElement('canvas').getContext('2d');
    const mf = (sz, wt) => { mcv.font = wt + ' ' + sz + 'px ' + FONT; };
    mf(12.5, 850);
    const gradeLines = sjWrap(mcv, grade, inner - 168).slice(0, 2);
    mf(12.2, 750);
    const habitLines = sjWrap(mcv, '⚠️ ' + f.habit, inner - 32).slice(0, 2);
    /* v4.8.30 · 사주 풀이 — 일간 기질·오늘 십신·전략 문단 */
    const reading = sajuReading(pil, td, f).join(' ');
    mf(11, 700);
    const readLines = sjWrap(mcv, reading, inner - 34).slice(0, 12);
    mf(8.8, 600);
    const noteLines = sjWrap(mcv, T('sjNote'), inner).slice(0, 2);
    mf(11.5, 800);
    const chipRows = [];
    let row = [], rowW = 0;
    f.sectors.forEach((s) => {
      const w = mcv.measureText(s).width + 22;
      if (row.length && rowW + 6 + w > inner) { chipRows.push(row); row = []; rowW = 0; }
      row.push({ t: s, w });
      rowW += (row.length > 1 ? 6 : 0) + w;
    });
    if (row.length) chipRows.push(row);
    if (!chipRows.length) chipRows.push([]);

    /* 레이아웃 (논리 px · 420×S) */
    const brandBase = 42, titleBase = 86, pillTop = 100;
    const scoreTop = 140, scoreH = 96;
    const pillarsHead = scoreTop + scoreH + 22, pillarsTop = pillarsHead + 10, pillarsH = 90;
    const elemsHead = pillarsTop + pillarsH + 22, elemsTop = elemsHead + 10, elemsH = 5 * 20;
    const readHead = elemsTop + elemsH + 20, readTop = readHead + 10;
    const readLH = 15.5, readH = Math.max(46, readLines.length * readLH + 22);
    const sectorsHead = readTop + readH + 20, chipsTop = sectorsHead + 10;
    const chipH = 26, chipRowH = 32;
    const chipsBottom = chipsTop + chipRows.length * chipRowH - 6;
    const habitHead = chipsBottom + 24, habitTop = habitHead + 10;
    const habitH = habitLines.length <= 1 ? 36 : 54;
    const habitBottom = habitTop + habitH;
    const divY = habitBottom + 16, brandBase2 = divY + 26, noteBase = brandBase2 + 17;
    const H = Math.round(noteBase + (noteLines.length - 1) * 12 + 20);

    const cv = document.createElement('canvas');
    cv.width = Math.round(W * S);
    cv.height = Math.round(H * S);
    const g = cv.getContext('2d');
    g.scale(S, S);
    g.textBaseline = 'alphabetic';

    /* 배경 — 다크 + 골드 글로우 */
    const bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#0c0906'); bg.addColorStop(0.5, '#151006'); bg.addColorStop(1, '#0a0806');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    const gl = g.createRadialGradient(W - 20, 10, 8, W - 20, 10, 250);
    gl.addColorStop(0, 'rgba(245,196,81,0.22)'); gl.addColorStop(1, 'rgba(245,196,81,0)');
    g.fillStyle = gl; g.fillRect(0, 0, W, H);
    const gl2 = g.createRadialGradient(10, H - 10, 8, 10, H - 10, 230);
    gl2.addColorStop(0, 'rgba(245,196,81,0.12)'); gl2.addColorStop(1, 'rgba(245,196,81,0)');
    g.fillStyle = gl2; g.fillRect(0, 0, W, H);
    sjRound(g, 9, 9, W - 18, H - 18, 22); g.strokeStyle = 'rgba(245,196,81,0.42)'; g.lineWidth = 1.2; g.stroke();
    sjRound(g, 15, 15, W - 30, H - 30, 17); g.strokeStyle = 'rgba(245,196,81,0.13)'; g.lineWidth = 0.8; g.stroke();

    /* 헤더 — 브랜드 · 날짜 */
    g.beginPath(); g.arc(PAD + 5, brandBase - 4.5, 4, 0, Math.PI * 2); g.fillStyle = '#f2c45c'; g.fill();
    g.textAlign = 'left'; g.fillStyle = '#f2c45c'; g.font = '850 12.5px ' + FONT;
    g.fillText(T('brand'), PAD + 14, brandBase);
    g.fillStyle = '#b9a982'; g.font = '700 11.5px ' + FONT; g.textAlign = 'right';
    g.fillText(dateTxt, W - PAD, brandBase);
    const tf = sjFit(g, T('sjShareTitle'), inner - 34, 30, 900, 18);
    const tg = g.createLinearGradient(PAD, titleBase - 26, PAD + 240, titleBase + 4);
    tg.addColorStop(0, '#fff4d6'); tg.addColorStop(0.55, '#f5c451'); tg.addColorStop(1, '#d99a2b');
    g.fillStyle = tg; g.font = '900 ' + tf.size + 'px ' + FONT; g.textAlign = 'left';
    g.fillText(tf.text, PAD, titleBase);
    g.fillStyle = 'rgba(245,196,81,0.8)'; g.font = '800 15px ' + FONT;
    g.fillText('✦', W - PAD - 12, titleBase - 20);

    /* 날짜 · 일진 필 */
    const pillTxt = T('sjToday') + ' ' + dayTxt + ' · ' + dayElTxt;
    let pfs = 11.5;
    while (pfs > 8.5) { g.font = '800 ' + pfs + 'px ' + FONT; if (g.measureText(pillTxt).width + 24 <= inner) break; pfs -= 0.5; }
    const pw = Math.min(inner, g.measureText(pillTxt).width + 24);
    sjRound(g, PAD, pillTop, pw, 26, 13);
    g.fillStyle = 'rgba(245,196,81,0.10)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.40)'; g.lineWidth = 1; g.stroke();
    g.fillStyle = '#ffe4a8'; g.font = '800 ' + pfs + 'px ' + FONT; g.textAlign = 'left';
    g.fillText(pillTxt, PAD + 12, pillTop + 17.5);

    /* 투자운 점수 */
    sjRound(g, PAD, scoreTop, inner, scoreH, 16);
    const sg = g.createLinearGradient(PAD, scoreTop, W - PAD, scoreTop + scoreH);
    sg.addColorStop(0, 'rgba(245,196,81,0.14)'); sg.addColorStop(1, 'rgba(245,196,81,0.04)');
    g.fillStyle = sg; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.30)'; g.lineWidth = 1; g.stroke();
    g.textAlign = 'left'; g.fillStyle = '#c7b384'; g.font = '800 11.5px ' + FONT;
    g.fillText(T('sjScore'), PAD + 16, scoreTop + 25);
    const numTxt = String(f.score);
    g.font = '900 46px ' + FONT;
    const nw = g.measureText(numTxt).width;
    const ng = g.createLinearGradient(PAD + 16, scoreTop + 38, PAD + 16 + nw, scoreTop + 76);
    ng.addColorStop(0, '#fff1c9'); ng.addColorStop(1, '#f0b93e');
    g.fillStyle = ng; g.fillText(numTxt, PAD + 16, scoreTop + 76);
    g.fillStyle = '#b9a982'; g.font = '800 13px ' + FONT;
    g.fillText(T('sjScoreUnit'), PAD + 16 + nw + 6, scoreTop + 76);
    g.textAlign = 'right'; g.fillStyle = '#f6eedc'; g.font = '800 12.5px ' + FONT;
    gradeLines.forEach((ln, i) => g.fillText(ln, W - PAD - 16, scoreTop + 36 + i * 17));
    g.fillStyle = '#c7b384'; g.font = '700 10.5px ' + FONT;
    g.fillText(relTxt, W - PAD - 16, scoreTop + 70);
    const gx = PAD + 16, gw = inner - 32, gy = scoreTop + 82, gh = 6;
    sjRound(g, gx, gy, gw, gh, 3); g.fillStyle = 'rgba(245,196,81,0.14)'; g.fill();
    const fw = Math.max(8, gw * Math.max(0, Math.min(100, f.score)) / 100);
    const gg = g.createLinearGradient(gx, 0, gx + gw, 0);
    gg.addColorStop(0, '#ffe59a'); gg.addColorStop(1, '#e0a233');
    sjRound(g, gx, gy, fw, gh, 3); g.fillStyle = gg; g.fill();

    const head = (txt, baseY) => {
      g.textAlign = 'left'; g.fillStyle = '#f0c35a'; g.font = '850 12px ' + FONT;
      g.fillText(txt, PAD, baseY);
      const tw = g.measureText(txt).width;
      g.strokeStyle = 'rgba(245,196,81,0.18)'; g.lineWidth = 1;
      g.beginPath(); g.moveTo(PAD + tw + 10, baseY - 4); g.lineTo(W - PAD, baseY - 4); g.stroke();
    };

    /* 4주 팔자 */
    head(T('sjPillars'), pillarsHead);
    const pgap = 7, cw = (inner - pgap * 3) / 4;
    const pilDefs = [[T('sjYear'), pil.year], [T('sjMonth'), pil.month], [T('sjDay'), pil.day], [T('sjHour'), pil.hour]];
    pilDefs.forEach((d, i) => {
      const x = PAD + i * (cw + pgap), cx = x + cw / 2, top = pillarsTop;
      sjRound(g, x, top, cw, pillarsH, 12);
      g.fillStyle = 'rgba(245,196,81,0.055)'; g.fill();
      g.strokeStyle = 'rgba(245,196,81,0.24)'; g.lineWidth = 1; g.stroke();
      g.textAlign = 'center'; g.fillStyle = '#b9a982'; g.font = '800 9.5px ' + FONT;
      g.fillText(d[0], cx, top + 18);
      const c = d[1];
      if (c) {
        const se = STEM_EL[c.s], be = BRANCH_EL[c.b];
        const ch1 = STEMS_H[c.s], ch2 = BRANCHES_H[c.b];
        g.font = '850 25px ' + FONT;
        const w1 = g.measureText(ch1).width, w2 = g.measureText(ch2).width;
        const sx = cx - (w1 + 2 + w2) / 2;
        g.textAlign = 'left';
        g.fillStyle = SJ_CARD_EL[se]; g.fillText(ch1, sx, top + 54);
        g.fillStyle = SJ_CARD_EL[be]; g.fillText(ch2, sx + w1 + 2, top + 54);
        g.font = '700 8.6px ' + FONT;
        const e1 = elemName(se), e2 = elemName(be), dot = '·';
        const ew1 = g.measureText(e1).width, ew2 = g.measureText(e2).width, dw = g.measureText(dot).width;
        const ex = cx - (ew1 + dw + ew2 + 4) / 2;
        g.fillStyle = SJ_CARD_EL[se]; g.fillText(e1, ex, top + 76);
        g.fillStyle = '#8a7a57'; g.fillText(dot, ex + ew1 + 2, top + 76);
        g.fillStyle = SJ_CARD_EL[be]; g.fillText(e2, ex + ew1 + 2 + dw + 2, top + 76);
      } else {
        g.textAlign = 'center'; g.fillStyle = '#6f5f42'; g.font = '800 25px ' + FONT;
        g.fillText('–', cx, top + 54);
        g.fillStyle = '#8a7a57'; g.font = '700 8.6px ' + FONT;
        g.fillText(T('sjHourUnknown'), cx, top + 76);
      }
      g.textAlign = 'left';
    });

    /* 오행 막대 */
    head(T('sjElemTitle'), elemsHead);
    const emax = Math.max.apply(null, pil.elems.concat([1]));
    pil.elems.forEach((n, i) => {
      const ry = elemsTop + i * 20;
      g.textAlign = 'left'; g.fillStyle = SJ_CARD_EL[i]; g.font = '800 11.5px ' + FONT;
      g.fillText(ELEM_H[i] + ' ' + elemName(i), PAD, ry + 12);
      const bx = PAD + 70, bw = inner - 70 - 26, bh = 7, by = ry + 5;
      sjRound(g, bx, by, bw, bh, 3.5); g.fillStyle = 'rgba(245,196,81,0.10)'; g.fill();
      const wv = Math.max(n > 0 ? 8 : 0, bw * n / emax);
      if (wv > 0) { sjRound(g, bx, by, wv, bh, 3.5); g.fillStyle = SJ_CARD_EL[i]; g.fill(); }
      g.textAlign = 'right'; g.fillStyle = '#f6eedc'; g.font = '800 11.5px ' + FONT;
      g.fillText(String(n), W - PAD, ry + 12);
      g.textAlign = 'left';
    });

    /* 사주 풀이 (v4.8.30) */
    head(T('sjRead'), readHead);
    sjRound(g, PAD, readTop, inner, readH, 12);
    g.fillStyle = 'rgba(245,196,81,0.055)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.26)'; g.lineWidth = 1; g.stroke();
    sjRound(g, PAD, readTop, 4, readH, 2); g.fillStyle = '#f0c35a'; g.fill();
    g.fillStyle = '#f4ecd9'; g.font = '700 11px ' + FONT; g.textAlign = 'left';
    readLines.forEach((ln, i) => g.fillText(ln, PAD + 16, readTop + 21 + i * readLH));

    /* 잘 맞는 섹터 */
    head(T('sjSectors'), sectorsHead);
    chipRows.forEach((r, ri) => {
      let cx = PAD;
      const cy = chipsTop + ri * chipRowH;
      r.forEach((c) => {
        sjRound(g, cx, cy, c.w, chipH, chipH / 2);
        g.fillStyle = 'rgba(245,196,81,0.09)'; g.fill();
        g.strokeStyle = 'rgba(245,196,81,0.34)'; g.lineWidth = 1; g.stroke();
        g.fillStyle = '#ffe7b0'; g.font = '800 11.5px ' + FONT; g.textAlign = 'left';
        g.fillText(c.t, cx + 11, cy + 17.5);
        cx += c.w + 6;
      });
    });

    /* 조심할 습관 */
    head(T('sjHabit'), habitHead);
    sjRound(g, PAD, habitTop, inner, habitH, 12);
    g.fillStyle = 'rgba(245,196,81,0.06)'; g.fill();
    g.strokeStyle = 'rgba(245,196,81,0.26)'; g.lineWidth = 1; g.stroke();
    sjRound(g, PAD, habitTop, 4, habitH, 2); g.fillStyle = '#f0c35a'; g.fill();
    g.fillStyle = '#f6eedc'; g.font = '750 12.2px ' + FONT; g.textAlign = 'left';
    habitLines.forEach((ln, i) => g.fillText(ln, PAD + 16, habitTop + 23 + i * 18));

    /* 푸터 — 마켓라이브 · https://chartlive.github.io */
    g.strokeStyle = 'rgba(245,196,81,0.18)'; g.lineWidth = 1;
    g.beginPath(); g.moveTo(PAD, divY); g.lineTo(W - PAD, divY); g.stroke();
    g.textAlign = 'center';
    const bf = sjFit(g, T('brand') + ' · https://chartlive.github.io', inner, 13, 850, 9.5);
    g.fillStyle = '#f0c35a'; g.font = '850 ' + bf.size + 'px ' + FONT;
    g.fillText(bf.text, W / 2, brandBase2);
    g.fillStyle = '#8a7a57'; g.font = '600 8.8px ' + FONT;
    noteLines.forEach((ln, i) => g.fillText(ln, W / 2, noteBase + i * 12));
    g.textAlign = 'left';

    return { cv, name: 'market-live-saju-' + td.ymd.replace(/-/g, '') + '-' + kstHM().replace(':', '') + '.png', text: sajuCardText(last) };
  }
  function openSajuCapModal(cv, name, text) {
    const open = (typeof window.openCapModal === 'function' ? window.openCapModal : null)
      || (typeof openCapModal === 'function' ? openCapModal : null);
    const fb = () => { try { captureModal(cv); } catch (_) {} };
    if (!open || !document.getElementById('capModal')) { fb(); return; }
    try {
      if (typeof cv.toBlob !== 'function') { fb(); return; }
      cv.toBlob((blob) => {
        if (!blob) { fb(); return; }
        try { open(blob, name, text, cv); } catch (_) { fb(); }
      }, 'image/png');
    } catch (_) { fb(); }
  }
  function mountSaju(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('section', 'w480 w480-card w480-saju');
    const tk = sajuToday();
    const maxYmd = tk.ymd;
    let hourOpts = '';
    for (let h = 0; h < 24; h++) hourOpts += `<option value="${h}">${String(h).padStart(2, '0')}:00 (${BRANCHES[Math.floor(((h + 1) % 24) / 2)]})</option>`;
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">🔮</span>
        <div class="w480-hd-t"><b>${esc(T('sjTitle'))}</b><small>${esc(T('sjSub'))}</small></div>
        <span class="w480-badge">FREE</span>
      </div>
      <form class="w480-sj-form" novalidate>
        <label class="w480-sj-lab w480-sj-birth"><span>${esc(T('sjBirth'))}</span><input type="date" name="date" min="1920-01-01" max="${esc(maxYmd)}"></label>
        <label class="w480-sj-lab"><span>${esc(T('sjTime'))}</span><select name="hour"><option value="-1">${esc(T('sjUnknown'))}</option>${hourOpts}</select></label>
        <div class="w480-sj-lab"><span>${esc(T('sjSex'))}</span><div class="w480-sj-sex" role="group" aria-label="${esc(T('sjSex'))}"><button type="button" data-sex="M">${esc(T('sjMale'))}</button><button type="button" data-sex="F">${esc(T('sjFemale'))}</button></div></div>
        <div class="w480-sj-btns">
          <button type="button" class="w480-btn ghost w480-sj-reset">🔄 ${esc(T('sjReset'))}</button>
          <button type="submit" class="w480-btn w480-sj-go">${esc(T('sjGo'))}</button>
        </div>
      </form>
      <div class="w480-sj-out" hidden></div>
      <p class="w480-note w480-sj-note">${esc(T('sjNote'))}</p>`;
    const form = root.querySelector('form');
    const dateEl = form.querySelector('input[name="date"]');
    const hourEl = form.querySelector('select[name="hour"]');
    const sexBtns = Array.prototype.slice.call(form.querySelectorAll('[data-sex]'));
    const outEl = root.querySelector('.w480-sj-out');
    const saved = store('saju') || {};
    let sex = saved.sex === 'F' ? 'F' : 'M';
    if (saved.date) dateEl.value = saved.date;
    if (saved.hour !== undefined && saved.hour !== null) hourEl.value = String(saved.hour);
    function paintSex() { sexBtns.forEach((b) => b.classList.toggle('on', b.getAttribute('data-sex') === sex)); }
    paintSex();
    sexBtns.forEach((b) => b.addEventListener('click', () => { sex = b.getAttribute('data-sex') === 'F' ? 'F' : 'M'; paintSex(); }));
    let last = null;
    function pillarHtml(label, c) {
      if (!c) return `<div class="w480-sj-pil off"><span>${esc(label)}</span><b>–</b><em>${esc(T('sjHourUnknown'))}</em></div>`;
      const se = STEM_EL[c.s], be = BRANCH_EL[c.b];
      return `<div class="w480-sj-pil"><span>${esc(label)}</span><b><i class="el${se}">${STEMS_H[c.s]}</i><i class="el${be}">${BRANCHES_H[c.b]}</i></b><em><i class="el${se}">${esc(elemName(se))}</i>·<i class="el${be}">${esc(elemName(be))}</i></em></div>`;
    }
    function renderOut() {
      if (!last) { outEl.hidden = true; return; }
      const pil = last.pil, f = last.f, td = last.today;
      const max = Math.max.apply(null, pil.elems.concat([1]));
      const grade = f.score >= 80 ? T('sjGHigh') : f.score >= 65 ? T('sjGGood') : f.score >= 50 ? T('sjGMid') : T('sjGLow');
      const gcls = f.score >= 65 ? 'up' : f.score < 50 ? 'down' : '';
      const elemRows = pil.elems.map((n, i) => `<div class="w480-sj-el"><span class="el${i}">${ELEM_H[i]} ${esc(elemName(i))}</span><i><b class="bg${i}" style="width:${Math.round((n / max) * 100)}%"></b></i><em>${n}</em></div>`).join('');
      const relTxt = f.rel === 'chung' ? T('sjChung') : f.rel === 'hap' ? T('sjHapGood') : f.rel === 'same' ? T('sjSame') : T('sjNeutral');
      const reading = sajuReading(pil, td, f).join(' ');
      outEl.innerHTML = `
        <div class="w480-sj-hero">
          <div class="w480-sj-score"><span>${esc(T('sjScore'))}</span><b class="${gcls}">${f.score}</b><em>${esc(T('sjScoreUnit'))}</em></div>
          <div class="w480-sj-gauge"><i class="${gcls}" style="width:${f.score}%"></i></div>
          <p class="w480-sj-grade">${esc(grade)}</p>
        </div>
        <div class="w480-sj-pils">${pillarHtml(T('sjYear'), pil.year)}${pillarHtml(T('sjMonth'), pil.month)}${pillarHtml(T('sjDay'), pil.day)}${pillarHtml(T('sjHour'), pil.hour)}</div>
        <div class="w480-sj-elems"><h4>${esc(T('sjElemTitle'))}</h4>${elemRows}</div>
        <div class="w480-sj-today">
          <div class="w480-sj-today-l"><span>${esc(T('sjToday'))}</span><b><i class="el${STEM_EL[td.s]}">${STEMS_H[td.s]}</i><i class="el${BRANCH_EL[td.b]}">${BRANCHES_H[td.b]}</i>${LANG === 'ko' ? '일' : ''}</b><em>${ELEM_H[STEM_EL[td.s]]} · ${td.m}.${td.d}</em></div>
          <span class="w480-sj-tag ${f.rel === 'chung' ? 'bad' : f.rel === 'hap' ? 'good' : ''}">${esc(relTxt)}</span>
        </div>
        <div class="w480-sj-block w480-sj-read"><h4>🔮 ${esc(T('sjRead'))}</h4><p class="w480-sj-readp">${esc(reading)}</p></div>
        <div class="w480-sj-block"><h4>${esc(T('sjSectors'))}</h4><div class="w480-sj-chips">${f.sectors.map((s) => `<span>${esc(s)}</span>`).join('')}</div></div>
        <div class="w480-sj-block"><h4>${esc(T('sjHabit'))}</h4><p class="w480-sj-habit">⚠️ ${esc(f.habit)}</p></div>
        <div class="w480-sj-acts">
          <button type="button" class="w480-btn ghost w480-sj-copy">📋 ${esc(T('sjCopy'))}</button>
          <button type="button" class="w480-btn w480-sj-cap">🖼️ ${esc(T('sjCap'))}</button>
        </div>`;
      outEl.hidden = false;
      const cb = outEl.querySelector('.w480-sj-copy');
      if (cb) cb.addEventListener('click', copyShare);
      const capb = outEl.querySelector('.w480-sj-cap');
      if (capb) capb.addEventListener('click', openCard);
    }
    async function copyShare() {
      if (!last) return;
      const txt = sajuShareText(last.pil, last.today, last.f, { date: last.dv, hour: last.hour, sexLabel: last.sexLabel });
      let ok = false;
      try { if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(txt); ok = true; } } catch (_) {}
      if (!ok) {
        try {
          const ta = document.createElement('textarea');
          ta.value = txt; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
          document.body.appendChild(ta); ta.select(); ok = document.execCommand('copy'); ta.remove();
        } catch (_) { ok = false; }
      }
      toast(ok ? T('sjCopied') : T('sjCopyFail'), ok ? undefined : { ms: 4200 });
      return txt;
    }
    async function openCard() {
      if (!last) return;
      let out = null;
      try { out = sajuCardCanvas(last); } catch (_) { out = null; }
      if (!out || !out.cv) { toast(T('bmFail')); return; }
      openSajuCapModal(out.cv, out.name, out.text);
    }
    function calc(showToast) {
      const dv = String(dateEl.value || '').trim();
      const mt = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dv);
      if (!mt) { if (showToast) toast(T('sjNeed')); return null; }
      const y = +mt[1], m = +mt[2], d = +mt[3];
      if (y < 1900 || y > 2100 || m < 1 || m > 12 || d < 1 || d > 31) { if (showToast) toast(T('sjNeed')); return null; }
      const hour = parseInt(hourEl.value, 10);
      const pil = sajuPillars(y, m, d, hour);
      const today = sajuToday();
      const f = sajuFortune(pil, today, sex);
      const sexLabel = sex === 'F' ? T('sjFemale') : T('sjMale');
      last = { y, m, d, dv, hour, sex, sexLabel, pil, today, f };
      store('saju', { date: dv, hour, sex });
      renderOut();
      return last;
    }
    form.addEventListener('submit', (e) => { e.preventDefault(); calc(true); });
    /* 일부 웹뷰·전역 클릭 처리와 무관하게 버튼 클릭을 직접 받는다 */
    const sjGo = form.querySelector('.w480-sj-go');
    if (sjGo) sjGo.addEventListener('click', (e) => { e.preventDefault(); calc(true); });
    /* v4.8.30 · 🔄 초기화 — 저장된 사주 입력 삭제 · 폼 초기값 · 결과 즉시 숨김 */
    function resetAll(quiet) {
      last = null;
      try { localStorage.removeItem('ml.v480.saju'); } catch (_) {}
      dateEl.value = '';
      hourEl.value = '-1';
      sex = 'M'; paintSex();
      outEl.hidden = true; outEl.innerHTML = '';
      if (!quiet) toast(T('sjResetDone'));
    }
    const sjReset = form.querySelector('.w480-sj-reset');
    if (sjReset) sjReset.addEventListener('click', (e) => { e.preventDefault(); resetAll(false); });
    if (saved.date) calc(false);
    box(container).appendChild(root);
    return {
      el: root, calc, copyShare, reset: resetAll, get last() { return last; },
      refresh() { syncLang(); },
      destroy() { root.remove(); },
    };
  }

  /* 🎡 개미 놀이터 묶음 — v4.9.3b: 대나무숲 UI 제거 · ⛪ 기도예배당(기도공간)을 맨 위 메인으로 → 뇌동 브레이크 → 사주 투자운
     v4.9.5c · 📜 오늘의 말씀 뽑기는 독립 카드에서 ⛪ 예배당 공간 안으로 이동(mountWorld 안에서 마운트) */
  function mountPlaza(container, ctx) {
    if (ctx) setCtx(ctx);
    dropExtraCalCard();
    /* v4.9.3b · 개미놀이터 머리말 안내문에서 '대나무숲' 문구를 기도예배당으로 교체 (index.html 은 건드리지 않는다) */
    try {
      const eh = document.querySelector('#view-extra .extra-hd small');
      if (eh && /대나무숲|bamboo/i.test(eh.textContent || '')) eh.textContent = '기도예배당 · 뇌동 브레이크 · 사주 투자운';
    } catch (_) {}
    const root = h('div', 'w480 w480-plaza');
    const kids = [mountPrayer(root, ctx), mountBrake(root, ctx), mountSaju(root, ctx)];
    box(container).appendChild(root);
    return {
      el: root, children: kids,
      refresh() { kids.forEach((k) => k.refresh && k.refresh()); },
      destroy() { kids.forEach((k) => k.destroy && k.destroy()); root.remove(); },
    };
  }

  /* ══════════════════════════════════════════════════════════════════
     6. 🔔 푸시 알림 5종 엔진
     ══════════════════════════════════════════════════════════════════ */
  const AL_LS = 'alerts';
  const AL_DEFAULT = { on: { sidecar: true, macro: true, target: true, calendar: true, brief: true }, targets: [] };
  let AL_HANDLE = null;
  let AL_TIMER = 0;

  function alertsState() {
    const s = store(AL_LS) || {};
    const d = JSON.parse(JSON.stringify(AL_DEFAULT));
    if (s && typeof s === 'object') {
      if (s.on && typeof s.on === 'object') Object.keys(d.on).forEach((k) => { if (s.on[k] !== undefined) d.on[k] = !!s.on[k]; });
      if (Array.isArray(s.targets)) {
        d.targets = s.targets.filter((t) => t && t.code).map((t) => ({
          code: String(t.code).replace(/[^0-9A-Za-z]/g, '').slice(0, 12),
          name: String(t.name || ''),
          target: num(t.target),
          armed: t.armed !== false,
        })).filter((t) => t.code);
      }
    }
    return d;
  }
  function saveAlerts(s) { store(AL_LS, s); return s; }

  function alLog() {
    const l = store('alertLog') || {};
    const day = kstYmd();
    if (l.day !== day) return { day, keys: {}, news: 0 };
    return { day: l.day, keys: l.keys || {}, news: l.news || 0 };
  }
  function alSent(key) { return !!alLog().keys[key]; }
  function alMark(key) { const l = alLog(); l.keys[key] = Date.now(); store('alertLog', l); }

  function permission() {
    try { return typeof Notification === 'undefined' ? 'unsupported' : Notification.permission; }
    catch (_) { return 'unsupported'; }
  }
  /* v4.9.9a · 삼성 인터넷·구형 안드로이드 웹뷰는 Notification.requestPermission() 이
     Promise 를 안 돌려주거나 응답 없이 멈춘다 — 콜백·Promise 동시 호환 + 3초 타임아웃.
     반환: 'granted' | 'denied' | 'default'(무시·창 안 열림) | 'unsupported' */
  async function requestPermission() {
    if (permission() === 'unsupported') return 'unsupported';
    let N = null;
    try { N = (typeof Notification !== 'undefined') ? Notification : null; } catch (_) { N = null; }
    if (!N || typeof N.requestPermission !== 'function') return 'unsupported';
    return await new Promise((resolve) => {
      let done = false;
      let tmr = 0;
      const finish = (v) => {
        if (done) return;
        done = true;
        clearTimeout(tmr);
        resolve(v === 'granted' ? 'granted' : v === 'denied' ? 'denied' : 'default');
      };
      tmr = setTimeout(() => finish('default'), 3000);
      try {
        let ret = null;
        try { ret = N.requestPermission((v) => finish(v)); }
        catch (_) { ret = N.requestPermission(); }
        if (ret && typeof ret.then === 'function') ret.then((v) => finish(v), () => finish('denied'));
        else if (typeof ret === 'string') finish(ret);
      } catch (_) { finish('denied'); }
    });
  }
  /* v4.8.26 · 인앱 알림 배너 + 진동 — OS Notification 권한과 무관하게 모달(.w480-modal-wrap 120·.toast 220) 위 최상단(z-index 230) */
  let AL_BANNER_TIMER = 0;
  function vibrateAlert() {
    try { if (navigator && typeof navigator.vibrate === 'function') navigator.vibrate([100, 50, 100]); } catch (_) {}
  }
  function alertBanner(title, body, opts) {
    const o = opts || {};
    let host = document.querySelector('.w480-albanner');
    if (!host) {
      host = h('div', 'w480-albanner');
      host.setAttribute('role', 'alert');
      document.body.appendChild(host);
    }
    host.innerHTML = `<button type="button" class="w480-albanner-x" aria-label="${esc(T('close'))}">✕</button>
      <b class="w480-albanner-t">🔔 ${esc(title || T('alTitle'))}</b>
      <span class="w480-albanner-b">${esc(body || '')}</span>`;
    host.classList.toggle('hot', o.kind === 'hot');
    host.classList.add('on');
    const x = host.querySelector('.w480-albanner-x');
    if (x) x.addEventListener('click', () => host.classList.remove('on'));
    clearTimeout(AL_BANNER_TIMER);
    AL_BANNER_TIMER = setTimeout(() => host.classList.remove('on'), o.ms || 6000);
    return host;
  }
  async function notify(title, body, opts) {
    const o = opts || {};
    let shown = false;
    try {
      if (permission() === 'granted') {
        let reg = null;
        if (navigator.serviceWorker) {
          try { reg = await navigator.serviceWorker.getRegistration(); } catch (_) {}
        }
        if (reg && typeof reg.showNotification === 'function') {
          await reg.showNotification(title, {
            body, tag: o.tag || 'ml480', renotify: true,
            icon: './icons/icon-192.png', badge: './icons/icon-192.png',
            data: { url: o.url || './' },
          });
          shown = true;
        } else {
          new Notification(title, { body, tag: o.tag || 'ml480', icon: './icons/icon-192.png' });
          shown = true;
        }
      }
    } catch (_) {}
    /* v4.8.26 · OS 알림 권한 여부와 무관하게 화면 상단 인앱 배너 + 진동은 항상 작동.
       (이전의 하단 토스트는 상단 배너로 대체 — 모달 위에서도 가장 눈에 띄게) */
    alertBanner(title, body, { kind: o.kind, ms: o.ms || 6000 });
    vibrateAlert();
    return shown;
  }
  const inKrSession = () => !isWeekend() && kstMins() >= 535 && kstMins() <= 936;   // 08:55~15:36

  async function checkSidecar(force) {
    const s = alertsState();
    if (!s.on.sidecar) return null;
    if (!force && !inKrSession()) return null;
    const items = await futuresQuote();
    const f = items.filter((x) => x && (x.id === 'kospi200' || x.id === 'kosdaq150'))
      .map((x) => ({ id: x.id, pct: num(x.changePct), price: num(x.price) }))
      .filter((x) => isNum(x.pct));
    if (!f.length) return null;
    const worst = f.reduce((a, b) => (Math.abs(b.pct) > Math.abs(a.pct) ? b : a), f[0]);
    if (Math.abs(worst.pct) < 5) return null;
    const kind = worst.pct > 0 ? 'buy' : 'sell';
    const key = 'sidecar_' + kstYmd() + '_' + kind;
    if (!force && alSent(key)) return null;
    alMark(key);
    const g = await hangang().catch(() => null);
    const body = g && isNum(g.temp) ? T('scLine', { v: fmt(g.temp, 1) }) : T('scNoTemp');
    await notify(T(kind === 'sell' ? 'scSell' : 'scBuy'), body, { tag: 'ml480-sidecar', kind: 'hot' });
    return { kind, pct: worst.pct };
  }

  let MACRO_AT = 0;
  async function checkMacro(force) {
    const s = alertsState();
    if (!s.on.macro) return null;
    /* 30초마다 뉴스 3건을 다시 긁지 않도록 3분에 한 번만 */
    if (!force && Date.now() - MACRO_AT < 180e3) return null;
    MACRO_AT = Date.now();
    const log = alLog();
    if (log.news >= 8) return null;
    let list = [];
    try { list = await newsList(); } catch (_) { return null; }
    const fresh = list
      .filter((n) => MACRO_RE.test(n.title) && !alSent('news_' + n.title.slice(0, 28)))
      .sort((a, b) => (b.at || 0) - (a.at || 0));
    if (!fresh.length) return null;
    const take = fresh.slice(0, 2);
    for (const n of take) {
      alMark('news_' + n.title.slice(0, 28));
      const l = alLog(); l.news = (l.news || 0) + 1; store('alertLog', l);
      await notify(T('alMacro'), n.title + (n.source ? ' · ' + n.source : ''), { tag: 'ml480-macro' });
    }
    return take.length;
  }

  async function checkTargets(force) {
    const s = alertsState();
    if (!s.on.target || !s.targets.length) return null;
    if (!force && !inKrSession()) return null;
    const codes = Array.from(new Set(s.targets.map((t) => t.code)));
    let quotes = [];
    try { quotes = await naverPolling('stock', codes); } catch (_) { return null; }
    const hit = [];
    for (const t of s.targets) {
      const q = quotes.find((x) => String(x.code) === t.code);
      if (!q || !isNum(q.p) || !isNum(t.target)) continue;
      const key = 'tgt_' + t.code + '_' + kstYmd();
      if (q.p >= t.target && !alSent(key)) {
        alMark(key);
        const nm = t.name || q.name || t.code;
        await notify(T('alTargetHit', { n: nm }), T('alTargetBody', { p: money(q.p, 0), t: money(t.target, 0) }), { tag: 'ml480-target' });
        hit.push(t.code);
      }
    }
    return hit;
  }

  async function checkCalendar(force) {
    const s = alertsState();
    if (!s.on.calendar) return null;
    let list = [];
    try { list = await calendarList(); } catch (_) { return null; }
    const now = Date.now();
    const due = list.filter((e) => {
      if (!highImpact(e)) return false;
      const t = Date.parse(e.kst);
      if (!Number.isFinite(t)) return false;
      const diff = t - now;
      return diff > 0 && diff <= 5 * 60e3 + 30000;
    });
    for (const e of due) {
      const key = 'cal_' + e.kst + '_' + e.title.slice(0, 16);
      if (alSent(key)) continue;
      alMark(key);
      await notify(T('calFive') + ' · ' + e.country, T('alCalBody', { t: e.title, c: e.country }), { tag: 'ml480-cal' });
    }
    return due.length;
  }

  async function checkBrief(force) {
    const s = alertsState();
    if (!s.on.brief) return null;
    const mins = kstMins();
    if (!force && (isWeekend() || mins < 935 || mins > 945)) return null;
    const key = 'brief_' + kstYmd();
    if (!force && alSent(key)) return null;
    alMark(key);
    const [kq, qq, tr] = await Promise.all([
      naverIndexQuote('KOSPI').catch(() => null),
      naverIndexQuote('KOSDAQ').catch(() => null),
      trendMarket('KOSPI').catch(() => null),
    ]);
    if (!kq && !qq) return null;
    const f = tr ? num(tr.foreignValue) : NaN;
    const o = tr ? num(tr.institutionalValue) : NaN;
    let sayKey = 'flowSayMix';
    if (isNum(f) && isNum(o)) sayKey = f > 0 && o > 0 ? 'flowSayBuy' : (f < 0 && o > 0 ? 'flowSayMix' : (f > 0 && o < 0 ? 'flowSaySell' : 'flowSayOut'));
    const body = T('alBriefBody', {
      k: kq ? fmt(kq.p, 2) : '–', kc: kq ? fmtPct(kq.pc) : '–',
      q: qq ? fmt(qq.p, 2) : '–', qc: qq ? fmtPct(qq.pc) : '–',
      f: isNum(f) ? fmtSigned(f, 0) : '–', o: isNum(o) ? fmtSigned(o, 0) : '–',
    });
    await notify(T('alBriefTitle', { d: kstYmd().slice(5) }), body + '\n' + T(sayKey), { tag: 'ml480-brief', ms: 8000 });
    return true;
  }

  async function runChecks(force) {
    /* 화면이 꺼져 있고 브라우저 알림도 없으면 아무도 못 본다 — 통신만 아끼자 */
    if (!force && document.visibilityState === 'hidden' && permission() !== 'granted') return {};
    const out = {};
    const jobs = [['sidecar', checkSidecar], ['macro', checkMacro], ['target', checkTargets], ['calendar', checkCalendar], ['brief', checkBrief]];
    for (const [k, fn] of jobs) {
      try { const r = await fn(!!force); if (r) out[k] = r; } catch (_) {}
    }
    return out;
  }

  async function testAlert(kind) {
    /* v4.8.1 · 테스트 버튼은 사용자가 직접 누른 것 — 시스템 알림 + 앱 토스트를 같이 보여준다(inApp) */
    if (kind === 'sidecar') {
      const g = await hangang().catch(() => null);
      const body = g && isNum(g.temp) ? T('scLine', { v: fmt(g.temp, 1) }) : T('scNoTemp');
      await notify(T('scSell'), body, { tag: 'ml480-test', kind: 'hot', inApp: true });
      return true;
    }
    const kq = await naverIndexQuote('KOSPI').catch(() => null);
    const body = T('alBriefBody', {
      k: kq ? fmt(kq.p, 2) : '5,153.66', kc: kq ? fmtPct(kq.pc) : '+2.26%',
      q: '–', qc: '–', f: '–', o: '–',
    });
    await notify(T('alTest'), body, { tag: 'ml480-test', inApp: true });
    return true;
  }

  function initAlerts(ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    if (AL_HANDLE) return AL_HANDLE;
    let stopped = false;
    const loop = async () => {
      if (stopped) return;
      try { await runChecks(false); } catch (_) {}
      AL_TIMER = setTimeout(loop, 30e3);
    };
    AL_TIMER = setTimeout(loop, 3500);
    const offVis = onVisible(() => runChecks(false).catch(() => {}));
    AL_HANDLE = {
      state: alertsState,
      permission, requestPermission, notify, toast,
      test: testAlert,
      tick: runChecks,
      openSettings: (c) => openAlertSettings(c || ctx),
      stop() {
        stopped = true;
        clearTimeout(AL_TIMER);
        offVis();
        AL_HANDLE = null;
      },
    };
    return AL_HANDLE;
  }

  function openAlertSettings(ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    if (document.querySelector('.w480-alset')) return document.querySelector('.w480-alset');
    const st = alertsState();
    const items = [
      ['sidecar', 'alA1', 'alA1d'],
      ['macro', 'alA2', 'alA2d'],
      ['target', 'alA3', 'alA3d'],
      ['calendar', 'alA4', 'alA4d'],
      ['brief', 'alA5', 'alA5d'],
    ];
    const body = `
      <div class="w480-alset">
        <div class="w480-al-guide">
          <b>🔔 ${esc(T('alGuideT'))}</b>
          <p>${esc(T('alGuideB'))}</p>
        </div>
        <div class="w480-al-perm">
          <div><span>${esc(T('alPerm'))}</span><b class="w480-al-pstat">—</b></div>
          <button type="button" class="w480-btn sm" data-perm="1">${esc(T('alAsk'))}</button>
        </div>
        <div class="w480-al-fix" hidden>
          <b>🛠 ${esc(T('alFixT'))}</b>
          <ol>
            <li>${esc(T('alFix1'))}</li>
            <li>${esc(T('alFix2'))}</li>
            <li>${esc(T('alFix3'))}</li>
          </ol>
          <small>${esc(T('alFix4'))}</small>
        </div>
        ${items.map(([k, t, d]) => `
          <div class="w480-al-row">
            <div class="w480-al-tx"><b>${esc(T(t))}</b><small>${esc(T(d))}</small></div>
            <button type="button" class="w480-sw ${st.on[k] ? 'on' : ''}" role="switch" aria-checked="${st.on[k] ? 'true' : 'false'}" data-k="${k}"><i></i></button>
          </div>`).join('')}
        <div class="w480-al-targets">
          <p class="w480-al-sub">${esc(T('alA3'))}</p>
          <div class="w480-al-tlist"></div>
          <form class="w480-al-tform">
            <input data-t="code" inputmode="numeric" maxlength="8" placeholder="${esc(T('alCode'))}" aria-label="${esc(T('alCode'))}">
            <input data-t="name" maxlength="24" placeholder="${esc(T('alName'))}" aria-label="${esc(T('alName'))}">
            <input data-t="target" inputmode="decimal" maxlength="12" placeholder="${esc(T('alTPrice'))}" aria-label="${esc(T('alTPrice'))}">
            <button type="submit" data-addt="1">${esc(T('alAdd'))}</button>
          </form>
        </div>
        <div class="w480-al-acts">
          <button type="button" class="w480-btn" data-test="1">${esc(T('alTest'))}</button>
          <button type="button" class="w480-btn ghost" data-test="sidecar">${esc(T('alTestSide'))}</button>
        </div>
      </div>`;
    const m = modal(body, { title: T('alTitle') });
    m.el.classList.add('w480-alset-wrap');
    const root = m.el.querySelector('.w480-alset');
    const pstat = root.querySelector('.w480-al-pstat');

    function paintPerm() {
      const p = permission();
      pstat.textContent = p === 'granted' ? T('alGranted') : p === 'denied' ? T('alDenied') : p === 'unsupported' ? T('alUnsup') : T('alDefault');
      pstat.className = 'w480-al-pstat ' + (p === 'granted' ? 'ok' : (p === 'denied' || p === 'unsupported') ? 'no' : '');
      const btn = root.querySelector('[data-perm]');
      /* v4.8.23 · 허용된 뒤에만 버튼을 숨긴다 — 차단·미지원 상태에서도 누르면 해결 안내 토스트를 받을 수 있게 */
      btn.hidden = p === 'granted';
      /* v4.8.26 · 차단됨·지원 안 됨일 때만 안드로이드 크롬·삼성 인터넷 3단계 해결 안내를 펼친다 */
      const fix = root.querySelector('.w480-al-fix');
      if (fix) fix.hidden = !(p === 'denied' || p === 'unsupported');
    }
    paintPerm();

    function paintTargets() {
      const s = alertsState();
      const list = root.querySelector('.w480-al-tlist');
      list.innerHTML = s.targets.length
        ? s.targets.map((t, i) => `<div class="w480-al-trow"><span>${esc(t.name || t.code)}<i>${esc(t.code)}</i></span><b>${isNum(t.target) ? money(t.target, 0) : '–'}</b><button type="button" data-del="${i}" aria-label="${esc(T('alDel'))}">✕</button></div>`).join('')
        : `<p class="w480-empty">${esc(T('alNoTarget'))}</p>`;
      list.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', () => {
        const i = Number(b.getAttribute('data-del'));
        const next = alertsState();
        next.targets.splice(i, 1);
        saveAlerts(next);
        paintTargets();
        toast(T('alSaved'));
      }));
    }
    paintTargets();

    root.querySelector('[data-perm]').addEventListener('click', async () => {
      const pbtn = root.querySelector('[data-perm]');
      if (pbtn && pbtn.dataset.busy === '1') return;
      /* v4.9.9a · 누름감 — 요청 중 잠시 비활성화 + '요청 중…' */
      if (pbtn) { pbtn.dataset.busy = '1'; pbtn.disabled = true; pbtn.textContent = T('alAsking'); }
      let r = 'default';
      try { r = await requestPermission(); } catch (_) { r = 'default'; }
      if (pbtn) { pbtn.dataset.busy = ''; pbtn.disabled = false; pbtn.textContent = T('alAsk'); }
      paintPerm();
      /* v4.9.9a · 결과별 분기 — granted / denied / default(무시·창 안 열림→3단계 안내 펼침+토스트) / unsupported */
      if (r === 'granted') {
        toast(T('alOkToast'));
        try { await notify(T('alReadyTitle'), T('alReadyBody'), { tag: 'ml480-test' }); } catch (_) {}
      } else if (r === 'denied') {
        toast(T('alDeniedToast'), { ms: 6000 });
      } else if (r === 'unsupported') {
        toast(T('alUnsupToast'), { ms: 6000 });
      } else {
        const fix = root.querySelector('.w480-al-fix');
        if (fix) fix.hidden = false;
        toast(T('alDefaultToast'), { ms: 6000 });
      }
    });
    root.querySelectorAll('.w480-sw').forEach((sw) => sw.addEventListener('click', () => {
      const k = sw.getAttribute('data-k');
      const next = alertsState();
      next.on[k] = !next.on[k];
      saveAlerts(next);
      sw.classList.toggle('on', next.on[k]);
      sw.setAttribute('aria-checked', next.on[k] ? 'true' : 'false');
    }));
    function addTarget() {
      const code = String(root.querySelector('[data-t="code"]').value || '').replace(/[^0-9A-Za-z]/g, '');
      const name = String(root.querySelector('[data-t="name"]').value || '').trim();
      const price = num(root.querySelector('[data-t="target"]').value);
      if (!code || !isNum(price)) { toast(T('alNoTarget')); return; }
      const next = alertsState();
      if (next.targets.some((t) => t.code === code)) next.targets = next.targets.filter((t) => t.code !== code);
      next.targets.push({ code, name, target: price, armed: true });
      saveAlerts(next);
      root.querySelector('[data-t="code"]').value = '';
      root.querySelector('[data-t="name"]').value = '';
      root.querySelector('[data-t="target"]').value = '';
      paintTargets();
      toast(T('alSaved'));
    }
    root.querySelector('.w480-al-tform').addEventListener('submit', (e) => { e.preventDefault(); addTarget(); });
    /* 웹뷰·PWA에서 폼 제출이 막히는 경우를 대비해 버튼 클릭도 직접 받는다 */
    root.querySelector('[data-addt]').addEventListener('click', (e) => { e.preventDefault(); addTarget(); });
    root.querySelectorAll('.w480-al-tform input').forEach((n) => n.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); addTarget(); }
    }));
    root.querySelectorAll('[data-test]').forEach((b) => b.addEventListener('click', async () => {
      await testAlert(b.getAttribute('data-test') === 'sidecar' ? 'sidecar' : 'test');
    }));
    return m.el;
  }

  /* ══════════════════════════════════════════════════════════════════
     v4.9.8 · 💥 코인글래스 스타일 청산 히트맵 (시장 > 암호화폐 탭)
     ─ 워커 GET /crypto/liq : 4대 거래소 청산 통계·롱숏비율·OI·실시간 피드
     ─ 워커 GET /crypto/liq-heatmap?sym=BTC|ETH&tf=24h|3d|7d :
       OKX·Gate·Bitget·Coinbase 캔들 + 시간×가격(96구간) 청산 히트맵(0~255 base64)
     ─ 캔버스: 보라→청록→라임→형광노랑 컬러맵 위 캔들스틱 (워터마크 없음)
       · 왼쪽 컬러바(0~maxUsd) · 오른쪽 가격축+현재가 배지 · 아래 KST 시간축
       · 호버/드래그 크로스헤어 + 툴팁(시간·OHLC·청산 추정 USD)
     ─ app.js / index.html / styles.css 를 건드리지 않는다.
       #view-market 안(#list 바로 위)에 호스트를 꽂고, #tabs 의 .tab.on 이
       coin 일 때만 보여준다(MutationObserver). 코인 탭을 벗어나면 숨김.
     ══════════════════════════════════════════════════════════════════ */
  let LIQ = null;
  const LIQ_FONT = "'Pretendard', -apple-system, 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif";
  const LIQ_COL = { short: '#22c55e', long: '#ef4444', amber: '#f59e0b' };
  const LIQ_WIN_KEYS = [['w1h', 'liqWin1h'], ['w4h', 'liqWin4h'], ['w24h', 'liqWin24h']];
  /* v4.9.8 · 코인글래스/Viridis 스타일 컬러맵 정지점 — 0(딥 퍼플) → 1(형광 옐로우) */
  const LH_STOPS = [[0.00, [40, 9, 70]], [0.18, [61, 33, 115]], [0.38, [40, 96, 142]], [0.58, [33, 158, 140]], [0.80, [103, 209, 95]], [1.00, [253, 231, 37]]];
  const LH_GAMMA = 1.6;   /* byte/255 → 컬러 위치 (어두운 배경에 밝은 띠가 도드라지게 파워 매핑) */
  let LH_LUT = null;
  function lhLut() {
    if (LH_LUT) return LH_LUT;
    const lut = new Uint8Array(256 * 3);
    const S = LH_STOPS;
    for (let i = 0; i < 256; i++) {
      const t = i / 255;
      let a = S[0], b = S[S.length - 1];
      for (let k = 0; k < S.length - 1; k++) { if (t <= S[k + 1][0]) { a = S[k]; b = S[k + 1]; break; } }
      const f = b[0] === a[0] ? 0 : Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0])));
      lut[i * 3] = Math.round(a[1][0] + (b[1][0] - a[1][0]) * f);
      lut[i * 3 + 1] = Math.round(a[1][1] + (b[1][1] - a[1][1]) * f);
      lut[i * 3 + 2] = Math.round(a[1][2] + (b[1][2] - a[1][2]) * f);
    }
    LH_LUT = lut;
    return lut;
  }
  /* f = 0..1 (값 비율, 루트 스케일 byte/255 기준) → 같은 감마를 적용한 CSS 색 */
  function lhColorCss(f) {
    const lut = lhLut();
    const t = Math.pow(Math.max(0, Math.min(1, f)), LH_GAMMA);
    const li = Math.round(t * 255) * 3;
    return 'rgb(' + lut[li] + ',' + lut[li + 1] + ',' + lut[li + 2] + ')';
  }
  function lhDecode(h) {
    const n = (h && h.limit ? h.limit : 0) * (h && h.bins ? h.bins : 0);
    const out = new Uint8Array(n);
    try {
      const bin = atob(String((h && h.matrix) || ''));
      const m = Math.min(n, bin.length);
      for (let i = 0; i < m; i++) out[i] = bin.charCodeAt(i);
    } catch (_) {}
    return out;
  }
  /* 시간×가격 바이트 매트릭스를 T×bins 픽셀 캔버스로 (위=고가, 아래=저가) */
  function lhHeatCanvas(h) {
    const T = h.limit, bins = h.bins;
    const cv = document.createElement('canvas');
    cv.width = T; cv.height = bins;
    const ctx = cv.getContext('2d');
    if (!ctx) return cv;
    const img = ctx.createImageData(T, bins);
    const d = img.data, lut = lhLut(), bytes = h._bytes || [];
    for (let i = 0; i < T; i++) {
      for (let b = 0; b < bins; b++) {
        const v = bytes[i * bins + b] || 0;
        const o = ((bins - 1 - b) * T + i) * 4;
        if (v <= 0) { d[o] = 40; d[o + 1] = 9; d[o + 2] = 70; d[o + 3] = 255; continue; }
        const li = Math.round(Math.pow(v / 255, LH_GAMMA) * 255) * 3;
        d[o] = lut[li]; d[o + 1] = lut[li + 1]; d[o + 2] = lut[li + 2]; d[o + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    return cv;
  }
  function lhNiceStep(raw) {
    if (!(raw > 0)) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(raw)));
    const m = raw / p;
    const k = m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10;
    return k * p;
  }
  function lhAxisPx(v) {
    if (!isNum(v)) return '–';
    if (Math.abs(v) >= 100000) return '$' + fmt(v / 1000, 0) + 'K';
    if (Math.abs(v) >= 1000) return '$' + fmt(v, 0);
    return '$' + fmt(v, 2);
  }
  /* v4.9.9f · Y축 눈금 — span 을 10~14개 라벨로 나누는 '예밋 간격'을 고른다 (1·1.5·2·2.5·3·4·5·6·8·10 × 10^n) */
  function lhAxisTicks(pMin, pMax, maxN, minN) {
    const span = pMax - pMin;
    if (!(span > 0)) return null;
    const base = Math.pow(10, Math.floor(Math.log10(span / Math.max(2, maxN))));
    const mults = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
    for (let e = 0; e <= 3; e++) {
      for (let j = 0; j < mults.length; j++) {
        const step = mults[j] * base * Math.pow(10, e);
        const k0 = Math.ceil(pMin / step - 1e-9), k1 = Math.floor(pMax / step + 1e-9);
        const n = k1 - k0 + 1;
        if (n >= minN && n <= maxN) return { step: step, k0: k0, k1: k1 };
      }
    }
    return null;
  }
  /* 봉 시각 — 월봉처럼 간격이 들쭉날쭉해도 정확한 캔들 타임스탬프 사용 */
  function lhColTime(hdat, i) {
    const c = hdat && hdat.candles && hdat.candles[i];
    return (c && c[0] > 0) ? c[0] : (hdat.t0 + i * hdat.stepMs);
  }
  /* X축·툴팁 시간 포맷 — 일봉 MM/DD · 주/월봉 YY.MM(툴팁은 연도 포함) · 단타 MM-DD HH:MM */
  function lhTimeFmt(t, tfk, hover) {
    const d = kst(t), p2 = (n) => String(n).padStart(2, '0');
    const yyyy = String(d.getUTCFullYear()), yy = yyyy.slice(2), mm = p2(d.getUTCMonth() + 1), dd = p2(d.getUTCDate());
    if (tfk === '1m') return hover ? (yyyy + '.' + mm) : (yy + '.' + mm);
    if (tfk === '1w') return hover ? (yyyy + '.' + mm + '.' + dd) : (yy + '.' + mm);
    if (tfk === '1d') return hover ? (yyyy + '.' + mm + '.' + dd) : (mm + '/' + dd);
    return mm + '-' + dd + ' ' + p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes());
  }
  function usdShort(v) {
    if (!isNum(v)) return '–';
    const a = Math.abs(v);
    if (a >= 1e9) return '$' + (v / 1e9).toFixed(2) + 'B';
    if (a >= 1e6) return '$' + (v / 1e6).toFixed(1) + 'M';
    if (a >= 1e3) return '$' + fmt(v / 1e3, 1) + 'K';
    return '$' + fmt(v, a < 100 ? 1 : 0);
  }
  function pxTxt(v) {
    if (!isNum(v) || !(v > 0)) return '–';
    const d = v >= 10000 ? 0 : v >= 100 ? 1 : 2;
    return '$' + fmt(v, d);
  }
  function kstHMS(t) {
    const d = kst(t);
    return String(d.getUTCHours()).padStart(2, '0') + ':' + String(d.getUTCMinutes()).padStart(2, '0') + ':' + String(d.getUTCSeconds()).padStart(2, '0');
  }
  function isCoinTabActive() {
    const view = document.getElementById('view-market');
    if (!view || view.hidden) return false;
    const on = document.querySelector('#tabs .tab.on');
    if (on) return on.getAttribute('data-tab') === 'coin';
    const sec = document.querySelector('#list .sec span');
    return !!(sec && /암호화폐|crypto/i.test(sec.textContent || ''));
  }
  async function fetchLiq(force) {
    if (force) mem.delete('liq');
    return cached('liq', 7000, async () => {
      const j = await jget(wurl('/crypto/liq'), 9000);
      if (!j || !j.ok) throw new Error((j && j.error) || 'liq fail');
      return j;
    });
  }
  /* v4.9.8 · 청산 히트맵 — 워커 Edge Cache(5m·15m·24h 30초 / 3d 60초 / 1h 60초 / 7d·1d 120초 / 1w 300초 / 1m 600초)를 존중하는 클라이언트 캐시 */
  const LH_HEAT_TTL = { '5m': 25000, '15m': 25000, '1h': 50000, '24h': 25000, '3d': 50000, '7d': 110000, '1d': 110000, '1w': 280000, '1m': 560000 };
  async function fetchLiqHeat(s, t, force) {
    const k = 'liqh:' + s + ':' + t;
    if (force) mem.delete(k);
    const ttl = LH_HEAT_TTL[t] || 110000;
    return cached(k, ttl, async () => {
      const j = await jget(wurl('/crypto/liq-heatmap?sym=' + encodeURIComponent(s) + '&tf=' + encodeURIComponent(t)), 16000);
      if (!j || !j.ok || !j.matrix || !j.candles) throw new Error((j && j.error) || 'heatmap fail');
      return j;
    });
  }
  function liqRoundRect(g, x, y, w, h, r) {
    const rr = Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2);
    g.beginPath();
    g.moveTo(x + rr, y);
    g.arcTo(x + w, y, x + w, y + h, rr);
    g.arcTo(x + w, y + h, x, y + h, rr);
    g.arcTo(x, y + h, x, y, rr);
    g.arcTo(x, y, x + w, y, rr);
    g.closePath();
  }
  /* v4.9.3b · 청산 롱 비율(%) — 캡처 카드·공유문에서도 쓴다 */
  function liqGaugeOf(w) {
    if (w && isNum(w.longUsd) && isNum(w.shortUsd) && (w.longUsd + w.shortUsd) > 0) return w.longUsd / (w.longUsd + w.shortUsd) * 100;
    if (w && isNum(w.longs) && isNum(w.shorts) && (w.longs + w.shorts) > 0) return w.longs / (w.longs + w.shorts) * 100;
    return null;
  }

  function mountLiqMap(container, ctx) {
    if (ctx) setCtx(ctx);
    if (LIQ) return LIQ;
    const view = document.getElementById('view-market');
    const list = document.getElementById('list');
    if (!view || !list) return null;
    syncLang();

    const host = document.createElement('div');
    host.className = 'w480-liq-host';
    host.id = 'w480LiqHost';
    /* v4.9.9j · ❓ 보는 법 2동그라미 예시 그림 — 글자 폭을 언어별로 계산(한글·한자·원숫자 1.0em · 라틴 0.56em) */
    const exTw = (s, fs) => Math.round([].slice.call(String(s)).reduce((n, ch) =>
      n + (/[\u2460-\u24ff\u3000-\u9fff\uac00-\ud7af\uff00-\uff60]/.test(ch) ? fs : fs * 0.56), 0));
    const exCur = T('liqExCur');
    const exCurW = Math.max(28, exTw(exCur, 6.8) + 12);
    const exN1 = T('liqExN1'), exN2 = T('liqExN2');
    const exP1W = exTw(exN1, 9) + 18, exP1X = 8;
    const exP2W = exTw(exN2, 9) + 18, exP2X = 312 - exP2W;
    const exRing1 = { cx: 64, cy: 51, rx: 46, ry: 20 };
    const exRing2 = { cx: 273, cy: 76, rx: 40, ry: 31 };
    const exArcY = (r, x) => { const dx = Math.max(-r.rx * 0.96, Math.min(r.rx * 0.96, x - r.cx)); return +(r.cy - r.ry * Math.sqrt(1 - (dx / r.rx) * (dx / r.rx))).toFixed(1); };
    const exCandles = [[28, 104, 112, 100, 115, 1], [45, 94, 104, 90, 107, 1], [62, 80, 94, 76, 97, 1],
      [79, 58, 80, 54, 83, 1], [96, 40, 58, 34, 61, 1], [113, 30, 40, 26, 44, 1],
      [130, 34, 48, 30, 52, 0], [147, 46, 62, 42, 66, 0], [164, 58, 76, 54, 80, 0], [181, 68, 80, 64, 84, 0],
      [198, 72, 84, 68, 88, 0], [215, 72, 80, 68, 86, 1]].map((c) => {
      const col = c[5] ? '#22c55e' : '#ef4444';
      return '<line x1="' + c[0] + '" y1="' + c[3] + '" x2="' + c[0] + '" y2="' + c[4] + '" stroke="' + col + '" stroke-width="1.3"/>' +
        '<rect x="' + (c[0] - 3.5) + '" y="' + c[1] + '" width="7" height="' + (c[2] - c[1]) + '" rx="1" fill="' + col + '"/>';
    }).join('');
    const root = h('section', 'w480 w480-liq');
    root.innerHTML = `
      <div class="w480-card w480-liq-card">
        <div class="w480-hd">
          <span class="w480-ic">💥</span>
          <div class="w480-hd-t">
            <div class="w480-hd-b"><b>${esc(T('liqTitle'))}</b><button type="button" class="ml-help-btn" data-help="liqmap" aria-label="${esc(T('helpAria'))}">?</button></div>
            <small><span class="w480-liq-pair">BTC/USDT</span> · ${esc(T('liqSub'))} · <span class="w480-liq-asof">—</span></small>
          </div>
          <span class="w480-live"><i></i>LIVE</span>
          <button type="button" class="w480-mini w480-liq-capbtn" data-liq-cap aria-label="${esc(T('capAria'))}" title="${esc(T('capAria'))}">📷</button>
          <button type="button" class="w480-mini" data-liq-refresh aria-label="${esc(T('refresh'))}">↻</button>
        </div>
        <div class="w480-liq-tools">
          <div class="w480-seg w480-liq-seg" role="tablist">
            <button type="button" role="tab" data-sym="BTC" class="on">🟠 BTC</button>
            <button type="button" role="tab" data-sym="ETH">🔷 ETH</button>
          </div>
          <button type="button" class="w480-liq-helpbtn" data-liq-help aria-expanded="false" aria-controls="w480LiqHelp">${esc(T('liqHelpBtn'))} ▾</button>
          <button type="button" class="w480-liq-fold" data-liq-fold>${esc(T('liqFold'))} ▴</button>
          <div class="w480-seg w480-liq-tfseg" role="tablist">
            <button type="button" role="tab" data-tf="5m">${esc(T('liqTf5m'))}</button>
            <button type="button" role="tab" data-tf="15m">${esc(T('liqTf15m'))}</button>
            <button type="button" role="tab" data-tf="1h">${esc(T('liqTf1h'))}</button>
            <button type="button" role="tab" data-tf="24h" class="on">${esc(T('liqTf24'))}</button>
            <button type="button" role="tab" data-tf="3d">${esc(T('liqTf3d'))}</button>
            <button type="button" role="tab" data-tf="7d">${esc(T('liqTf7d'))}</button>
            <button type="button" role="tab" data-tf="1d">${esc(T('liqTf1d'))}</button>
            <button type="button" role="tab" data-tf="1w">${esc(T('liqTf1w'))}</button>
            <button type="button" role="tab" data-tf="1m">${esc(T('liqTf1m'))}</button>
          </div>
        </div>
        <div class="w480-liq-body">
          <div class="w480-liq-help" id="w480LiqHelp" hidden>
            <b>${esc(T('liqHelpTitle'))}</b>
            <div class="w480-liq-help-ex">
              <svg class="w480-liq-help-svg" viewBox="0 0 320 140" role="img" aria-label="${esc(T('liqHelpTitle'))}">
                <defs>
                  <linearGradient id="hlY" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#67d15f"/><stop offset="0.45" stop-color="#fde725"/><stop offset="1" stop-color="#fde725"/></linearGradient>
                  <linearGradient id="hlBg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#270a48"/><stop offset="1" stop-color="#18052e"/></linearGradient>
                </defs>
                <rect x="0.5" y="0.5" width="319" height="139" rx="9" fill="url(#hlBg)" stroke="rgba(190,150,255,.30)"/>
                <g fill="#2ee6c8" opacity=".16"><rect x="128" y="12" width="38" height="4" rx="2"/><rect x="152" y="102" width="46" height="4" rx="2"/><rect x="24" y="76" width="34" height="4" rx="2"/></g>
                <rect x="22" y="44" width="74" height="7" rx="2" fill="url(#hlY)"/>
                <rect x="242" y="58" width="62" height="8" rx="2" fill="url(#hlY)"/>
                <rect x="242" y="86" width="62" height="8" rx="2" fill="url(#hlY)"/>
                ${exCandles}
                <line x1="14" y1="76" x2="232" y2="76" stroke="#fde047" stroke-width="1" stroke-dasharray="4 3"/>
                <rect x="${304 - exCurW}" y="70.5" width="${exCurW}" height="11" rx="3" fill="#fde047"/>
                <text class="lbl" x="${304 - exCurW / 2}" y="78.3" text-anchor="middle" font-size="6.8" font-weight="900" fill="#3a2a00">${esc(exCur)}</text>
                <ellipse class="ring" cx="${exRing1.cx}" cy="${exRing1.cy}" rx="${exRing1.rx}" ry="${exRing1.ry}" fill="rgba(253,224,71,.08)" stroke="#fde047" stroke-width="1.8" stroke-dasharray="5 3"/>
                <ellipse class="ring" cx="${exRing2.cx}" cy="${exRing2.cy}" rx="${exRing2.rx}" ry="${exRing2.ry}" fill="rgba(253,224,71,.08)" stroke="#fde047" stroke-width="1.8" stroke-dasharray="5 3"/>
                <line x1="${exP1X + exP1W / 2}" y1="22" x2="${exP1X + exP1W / 2}" y2="${exArcY(exRing1, exP1X + exP1W / 2)}" stroke="#fde047" stroke-width="1.2" stroke-dasharray="2 2" opacity=".8"/>
                <line x1="${exP2X + exP2W / 2}" y1="22" x2="${exP2X + exP2W / 2}" y2="${exArcY(exRing2, exP2X + exP2W / 2)}" stroke="#fde047" stroke-width="1.2" stroke-dasharray="2 2" opacity=".8"/>
                <rect x="${exP1X}" y="6" width="${exP1W}" height="16" rx="8" fill="#fde047"/>
                <text class="lbl" x="${exP1X + exP1W / 2}" y="17.2" text-anchor="middle" font-size="9" font-weight="850" fill="#3a2a00">${esc(exN1)}</text>
                <rect x="${exP2X}" y="6" width="${exP2W}" height="16" rx="8" fill="#fde047"/>
                <text class="lbl" x="${exP2X + exP2W / 2}" y="17.2" text-anchor="middle" font-size="9" font-weight="850" fill="#3a2a00">${esc(exN2)}</text>
                <line x1="14" y1="125" x2="290" y2="125" stroke="rgba(196,181,253,.55)" stroke-width="1.1"/>
                <path d="M290 121.6 L300 125 L290 128.4 Z" fill="rgba(196,181,253,.75)"/>
                <text x="14" y="136.8" font-size="7.6" font-weight="800" fill="#c4b5fd">${esc(T('liqExPast'))}</text>
                <text x="300" y="136.8" text-anchor="end" font-size="7.6" font-weight="900" fill="#fde047">${esc(T('liqExNow'))}</text>
              </svg>
            </div>
            <p class="hl-old"><b class="k">${esc(T('liqHelpL1K'))}</b><span>${esc(T('liqHelpL1'))} <em>${esc(T('liqHelpL1P'))}</em></span></p>
            <p class="hl-now"><b class="k">${esc(T('liqHelpL2K'))}</b><span>${esc(T('liqHelpL2'))} <em>${esc(T('liqHelpL2P'))}</em></span></p>
            <p class="w480-liq-help-warn">${esc(T('liqExWarn'))}</p>
          </div>
          <div class="w480-liq-col w480-liq-left">
            <div class="w480-liq-top">
              <div class="w480-liq-pxline">
                <b class="w480-liq-price">—</b>
                <span class="w480-liq-chg flat">—</span>
                <em class="w480-liq-pxsrc"></em>
              </div>
              <div class="w480-liq-meta">
                <span class="w480-liq-m1">—</span>
                <span class="w480-liq-m2">—</span>
              </div>
            </div>
            <div class="w480-liq-awin"></div>
            <div class="w480-liq-wins"></div>
            <p class="w480-liq-cap">${esc(T('liqGaugeAll'))}</p>
            <div class="w480-liq-sub"><b>${esc(T('liqMapT'))}</b><span class="w480-liq-mapdesc">${esc(T('liqMapS', { n: 160 }))}</span></div>
            <div class="w480-liq-mapwrap">
              <div class="w480-liq-zoombar" role="group" aria-label="${esc(T('liqZoomIn'))}/${esc(T('liqZoomOut'))}">
                <div class="w480-liq-zgrp">
                  <button type="button" class="w480-liq-zbtn" data-liq-zdir="-1" aria-label="${esc(T('liqZoomLeft'))}" title="${esc(T('liqZoomLeft'))}">←</button>
                  <button type="button" class="w480-liq-zbtn" data-liq-zdir="1" aria-label="${esc(T('liqZoomRight'))}" title="${esc(T('liqZoomRight'))}">→</button>
                </div>
                <div class="w480-liq-zgrp">
                  <button type="button" class="w480-liq-zbtn" data-liq-zact="out" aria-label="${esc(T('liqZoomOut'))}" title="${esc(T('liqZoomOut'))}">−</button>
                  <span class="w480-liq-zval" data-liq-zval aria-live="polite">1.0×</span>
                  <button type="button" class="w480-liq-zbtn" data-liq-zact="in" aria-label="${esc(T('liqZoomIn'))}" title="${esc(T('liqZoomIn'))}">＋</button>
                  <button type="button" class="w480-liq-zbtn" data-liq-zact="reset" aria-label="${esc(T('liqZoomReset'))}" title="${esc(T('liqZoomReset'))}">↺</button>
                </div>
              </div>
              <canvas class="w480-liq-cv" role="img" aria-label="${esc(T('liqTitle'))} ${esc(T('liqMapT'))}"></canvas>
              <div class="w480-liq-hov" hidden>
                <div class="h-time"></div>
                <div class="h-hl"></div>
                <div class="h-oc"></div>
                <div class="h-liq"><i class="h-px">—</i><span>${esc(T('liqHoverLiq'))}</span> <b>—</b></div>
              </div>
            </div>
            <div class="w480-liq-legend">
              <span class="heat"><i class="w480-liq-grad"></i>${esc(T('liqLegendHeat'))}</span>
              <span class="candle"><i></i><em class="w480-liq-candleTxt">${esc(T('liqLegendCandle', { src: T('liqExAll') }))}</em></span>
              <span class="note">${esc(T('liqLegendNote'))}</span>
            </div>
            <p class="w480-liq-tip">${esc(T('liqTapHint'))}</p>
            <p class="w480-liq-zoomhint" data-liq-zoomhint hidden></p>
          </div>
          <div class="w480-liq-col w480-liq-right">
            <div class="w480-liq-sub"><b>${esc(T('liqEstT'))}</b><span>${esc(T('liqEstS'))}</span></div>
            <table class="w480-liq-est">
              <thead><tr><th>${esc(T('liqLev'))}</th><th class="long">${esc(T('liqEstLong'))}</th><th class="short">${esc(T('liqEstShort'))}</th></tr></thead>
              <tbody class="w480-liq-est-rows"></tbody>
            </table>
            <div class="w480-liq-sub"><b>${esc(T('liqFeedT'))}</b><span class="w480-liq-feedmeta"></span></div>
            <div class="w480-liq-feed"></div>
          </div>
          <p class="w480-note w480-liq-src">${esc(T('liqSrc'))}</p>
        </div>
      </div>`;
    host.appendChild(root);
    list.parentNode.insertBefore(host, list);

    const q = (sel) => root.querySelector(sel);
    const pairEl = q('.w480-liq-pair');
    const asOfEl = q('.w480-liq-asof');
    const priceEl = q('.w480-liq-price');
    const chgEl = q('.w480-liq-chg');
    const pxSrcEl = q('.w480-liq-pxsrc');
    const meta1El = q('.w480-liq-m1');
    const meta2El = q('.w480-liq-m2');
    const awinEl = q('.w480-liq-awin');
    const winsEl = q('.w480-liq-wins');
    const estRowsEl = q('.w480-liq-est-rows');
    const feedEl = q('.w480-liq-feed');
    const feedMetaEl = q('.w480-liq-feedmeta');
    const foldBtn = q('[data-liq-fold]');
    const segBtns = Array.prototype.slice.call(root.querySelectorAll('.w480-liq-seg [data-sym]'));
    const tfBtns = Array.prototype.slice.call(root.querySelectorAll('.w480-liq-tfseg [data-tf]'));
    const cvEl = q('.w480-liq-cv');
    const hovEl = q('.w480-liq-hov');
    const wrapEl = q('.w480-liq-mapwrap');
    const candleTxtEl = q('.w480-liq-candleTxt');
    const zvalEl = q('[data-liq-zval]');
    const zoomHintEl = q('[data-liq-zoomhint]');
    const zdirBtns = Array.prototype.slice.call(root.querySelectorAll('[data-liq-zdir]'));
    const zactBtns = Array.prototype.slice.call(root.querySelectorAll('[data-liq-zact]'));
    const helpBtn = q('[data-liq-help]');
    const helpEl = q('#w480LiqHelp');
    const mapDescEl = q('.w480-liq-mapdesc');
    const hsrcMEl = q('.w480-liq-hsrc-m');
    const hsrcREl = q('.w480-liq-hsrc-r');
    const srcNoteEl = q('.w480-liq-src');

    /* v4.9.9p · 분봉(5m·15m)·시간봉(1h) 추가 — 가로 시간축 칩 9종 */
    const TF_KEYS = ['5m', '15m', '1h', '24h', '3d', '7d', '1d', '1w', '1m'];
    const TF_T = { '5m': 'liqTf5m', '15m': 'liqTf15m', '1h': 'liqTf1h', '24h': 'liqTf24', '3d': 'liqTf3d', '7d': 'liqTf7d', '1d': 'liqTf1d', '1w': 'liqTf1w', '1m': 'liqTf1m' };
    const TF_LONG = { '1d': true, '1w': true, '1m': true };
    let helpOpen = false;
    let sym = store('liq.sym') === 'ETH' ? 'ETH' : 'BTC';
    const tfSaved = store('liq.tf');
    let tf = TF_KEYS.indexOf(tfSaved) >= 0 ? tfSaved : '24h';
    /* v4.9.9p · 가로(시간축) 확대·축소 — zoomZ 1×~4× · zoomL = 보이는 구간 왼쪽 인덱스(소수) */
    const ZMAX = 4;
    let zoomZ = 1, zoomL = 0;
    /* v4.9.4 · 기본 접힘 — 사용자가 명시적으로 펼침(false) 선택한 경우만 기억 */
    let fold = store('liq.fold') !== false;
    let data = null, fetchedAt = 0, loading = false, alive = true;
    let hov = null, geo = null, heatErr = '', heatLoading = '';
    const heatByKey = {};   /* 'BTC|24h' → { j, at } (디코드·픽셀 캔버스 포함) */
    let rafDraw = 0, dragging = false;

    function curKey() { return sym + '|' + tf; }
    function curHeat() { const r = heatByKey[curKey()]; return r ? r.j : null; }
    /* v4.9.9m · 거래소 종합 청산맵 — 거래소 이름은 ❓ 보는 법 안 데이터 출처 한 줄에만. 차트 범례는 '거래소 종합'(1곳만 성공하면 그 거래소명) */
    const DEF_MODEL_EX = ['OKX', 'Gate', 'Bitget'];
    const DEF_REAL_EX = ['Binance', 'Bybit', 'OKX', 'Bitget'];
    try { window.ML_LIQ_SRC = { model: DEF_MODEL_EX.slice(), real: DEF_REAL_EX.slice() }; } catch (_) {}
    function exNameOf(h) {
      const ex = (h && Array.isArray(h.exchanges)) ? h.exchanges : [];
      return ex.length > 1 ? T('liqExAll') : (ex[0] || T('liqExAll'));
    }
    function paintSrc() {
      const h = curHeat();
      const m = (h && Array.isArray(h.exchanges) && h.exchanges.length) ? h.exchanges : DEF_MODEL_EX;
      const r = (h && Array.isArray(h.realExchanges) && h.realExchanges.length) ? h.realExchanges : DEF_REAL_EX;
      /* v4.9.9n · 제목 옆 ? 팝오버(#mlHelpPop)가 읽는 실제 데이터 출처 — 응답의 exchanges/realExchanges 동적 반영 */
      try { window.ML_LIQ_SRC = { model: m.slice(), real: r.slice() }; } catch (_) {}
      if (hsrcMEl) hsrcMEl.textContent = T('liqSrcModel', { ex: m.join(' · ') });
      if (hsrcREl) hsrcREl.textContent = T('liqSrcReal', { ex: r.join(' · ') });
      if (srcNoteEl) srcNoteEl.textContent = T('liqSrc', { m: m.join('·'), r: r.join('·') });
    }
    function scheduleDraw() {
      if (rafDraw) return;
      rafDraw = requestAnimationFrame(() => { rafDraw = 0; drawMap(); });
    }

    function applyFold() {
      root.classList.toggle('fold', fold);
      foldBtn.textContent = fold ? (T('liqUnfold') + ' ▾') : (T('liqFold') + ' ▴');
      foldBtn.setAttribute('aria-expanded', fold ? 'false' : 'true');
    }
    /* v4.9.9f · ❓ 보는 법 — 기본 접힘, 누르면 카드를 펼치면서 4줄 가이드 표시 */
    function applyHelp() {
      if (!helpEl || !helpBtn) return;
      helpEl.hidden = !helpOpen;
      helpBtn.classList.toggle('on', helpOpen);
      helpBtn.setAttribute('aria-expanded', helpOpen ? 'true' : 'false');
      helpBtn.innerHTML = esc(T('liqHelpBtn')) + (helpOpen ? ' ▴' : ' ▾');
    }
    function paintTfBtns() {
      tfBtns.forEach((b) => {
        const on = b.getAttribute('data-tf') === tf;
        b.classList.toggle('on', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    }
    /* v4.9.9p · 모바일 가로 스크롤 칩 줄 — 선택된 칩이 보이도록 스크롤 위치 보정 */
    function ensureTfChipVisible() {
      const seg = tfBtns[0] && tfBtns[0].parentNode;
      if (!seg || !(seg.scrollWidth > seg.clientWidth)) return;
      const b = tfBtns.find((x) => x.getAttribute('data-tf') === tf);
      if (!b) return;
      const l = b.offsetLeft, r = l + b.offsetWidth;
      if (l < seg.scrollLeft) seg.scrollLeft = Math.max(0, l - 4);
      else if (r > seg.scrollLeft + seg.clientWidth) seg.scrollLeft = r - seg.clientWidth + 4;
    }

    function gaugeOf(w) {
      if (w && isNum(w.longUsd) && isNum(w.shortUsd) && (w.longUsd + w.shortUsd) > 0) return w.longUsd / (w.longUsd + w.shortUsd) * 100;
      if (w && isNum(w.longs) && isNum(w.shorts) && (w.longs + w.shorts) > 0) return w.longs / (w.longs + w.shorts) * 100;
      return null;
    }

    function paintWins() {
      const m = (data && data.market) || {};
      winsEl.innerHTML = LIQ_WIN_KEYS.map(([k, tk]) => {
        const w = m[k] || {};
        const lp = gaugeOf(w);
        const pct = lp == null ? 50 : lp;
        const lpR = Math.round(pct), spR = 100 - lpR;
        return `<div class="w480-liq-win">
          <em>${esc(T(tk))}</em>
          <b class="w480-liq-wusd">${usdShort(w.totalUsd)}</b>
          <span class="w480-liq-wcnt">${esc(T('liqCntUnit', { n: fmt(num(w.count) || 0, 0) }))}</span>
          <div class="w480-liq-gauge" role="img" aria-label="long ${lpR}% short ${spR}%"><i class="long" style="width:${pct.toFixed(1)}%"></i><i class="short" style="width:${(100 - pct).toFixed(1)}%"></i></div>
          <small><span class="long">${esc(T('liqLong'))} ${lpR}%</span> · <span class="short">${esc(T('liqShort'))} ${spR}%</span></small>
        </div>`;
      }).join('');
    }

    function paintEst(a) {
      const est = a && a.est;
      if (!est || !est.ok || !Array.isArray(est.rows) || !est.rows.length) {
        estRowsEl.innerHTML = `<tr><td colspan="3" class="w480-liq-estna">${esc(T('liqEstNa'))}</td></tr>`;
        return;
      }
      estRowsEl.innerHTML = est.rows.map((r) => `<tr>
        <th>${r.lev}x</th>
        <td class="long"><b>${esc(pxTxt(r.longPx))}</b><small>${fmtSigned(r.longPct, 1)}% · ${usdShort(r.longUsd)}</small></td>
        <td class="short"><b>${esc(pxTxt(r.shortPx))}</b><small>${fmtSigned(r.shortPct, 1)}% · ${usdShort(r.shortUsd)}</small></td>
      </tr>`).join('');
    }

    function paintFeed(a) {
      const rows = (a && a.feed ? a.feed : []).slice(0, 60);
      if (!rows.length) {
        feedEl.innerHTML = `<div class="w480-empty">${esc(T('liqFeedEmpty'))}</div>`;
        feedMetaEl.textContent = '';
        return;
      }
      const spanMs = Math.max(0, rows[0].t - rows[rows.length - 1].t);
      const mins = Math.max(1, Math.round(spanMs / 60000));
      feedMetaEl.textContent = T('liqFeedS', { n: rows.length, m: mins + T('liqMin') });
      feedEl.innerHTML = rows.map((r) => {
        const short = r.side === 'SHORT';
        return `<div class="w480-liq-fr">
          <span class="w480-liq-ex ex-${esc(String(r.ex || '').toLowerCase())}">${esc(r.ex || '')}</span>
          <span class="w480-liq-side ${short ? 'short' : 'long'}">${esc(short ? T('liqShort') : T('liqLong'))}</span>
          <b class="w480-liq-fpx">${esc(pxTxt(r.price))}</b>
          <b class="w480-liq-fusd ${short ? 'short' : 'long'}">${usdShort(r.usd)}</b>
          <em class="w480-liq-ftime">${kstHMS(r.t)}</em>
        </div>`;
      }).join('');
    }

    function paintAll() {
      if (!data || !data.assets) return;
      const a = data.assets[sym];
      if (!a) return;
      if (pairEl) pairEl.textContent = sym + '/USDT';
      asOfEl.textContent = kstHMS(data.ts || Date.now());   /* v4.9.9m · 헤더는 시간만 — 부제 한 줄에 4개국어 모두 들어오게(캡처 카드는 liqAsOf 그대로) */
      segBtns.forEach((b) => {
        const on = b.getAttribute('data-sym') === sym;
        b.classList.toggle('on', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      paintTfBtns();
      priceEl.textContent = pxTxt(a.price);
      chgEl.textContent = isNum(a.chg24h) ? fmtPct(a.chg24h) : '—';
      chgEl.className = 'w480-liq-chg ' + (isNum(a.chg24h) ? (a.chg24h > 0 ? 'up' : a.chg24h < 0 ? 'down' : 'flat') : 'flat');
      pxSrcEl.textContent = a.priceSrc || '';
      meta1El.innerHTML = `${esc(T('liqRatio'))} <b>${a.ratio ? fmt(a.ratio.v, 2) : '–'}</b>`;
      meta2El.innerHTML = `${esc((a.oi && a.oi.src ? a.oi.src : 'Bitget') + ' OI')} <b>${a.oi ? usdShort(a.oi.usd) : '–'}</b><button type="button" class="ml-help-btn" data-help="liqoi" aria-label="${esc(T('helpAria'))}">?</button>`;
      const w1 = a.win && a.win['1h'], w24 = a.win && a.win['24h'];
      let aw = '';
      if (w1 && isNum(w1.usd)) aw += `<span>${esc(sym)} ${esc(T('liqWin1'))} <b>${usdShort(w1.usd)}</b></span>`;
      if (w24 && isNum(w24.usd)) {
        let mix = '';
        if (isNum(w24.longUsd) && isNum(w24.shortUsd) && (w24.longUsd + w24.shortUsd) > 0) {
          const lp = Math.round(w24.longUsd / (w24.longUsd + w24.shortUsd) * 100);
          mix = ` <small>${esc(T('liqLong'))} ${lp}% · ${esc(T('liqShort'))} ${100 - lp}%</small>`;
        }
        aw += `<span>${esc(sym)} ${esc(T('liqWin24'))} <b>${usdShort(w24.usd)}</b>${mix}</span>`;
      }
      awinEl.innerHTML = aw;
      paintWins();
      paintEst(a);
      paintFeed(a);
      loadHeat(false);
      scheduleDraw();
    }

    /* ── v4.9.9p · 가로(시간축) 확대·축소 헬퍼 — 1×~4× · 보이는 구간 [zoomL, zoomL+NT/zoomZ) ── */
    function zoomLabel() { return zoomZ.toFixed(1) + '×'; }
    function zoomVisN() { const h = curHeat(); return h ? Math.max(1, Math.round(h.limit / zoomZ)) : 0; }
    function updateZoomUi() {
      const h = curHeat();
      const NT = h ? h.limit : 0;
      const on = zoomZ > 1.0001 && NT > 0;
      if (zvalEl) zvalEl.textContent = zoomLabel();
      root.dataset.zoom = zoomZ.toFixed(2);
      root.dataset.zooml = zoomL.toFixed(2);
      root.dataset.zoomvis = String(on ? Math.round(NT / zoomZ) : NT);
      root.classList.toggle('zoomed', on);
      if (zoomHintEl) {
        zoomHintEl.hidden = !on;
        zoomHintEl.textContent = on ? (T('liqZoomState', { z: zoomZ.toFixed(1), v: String(Math.round(NT / zoomZ)), n: String(NT) }) + ' · ' + T('liqZoomHint')) : '';
      }
      zdirBtns.forEach((b) => {
        const dir = b.getAttribute('data-liq-zdir') === '1' ? 1 : -1;
        const lim = NT ? NT - NT / zoomZ : 0;
        b.disabled = !on || (dir < 0 ? zoomL <= 0.001 : zoomL >= lim - 0.001);
      });
      zactBtns.forEach((b) => {
        const act = b.getAttribute('data-liq-zact');
        b.disabled = act === 'in' ? (on && zoomZ >= ZMAX - 0.001) : act === 'out' ? !on : !on;
      });
    }
    function setZoomTo(nz, anchorX) {
      const h = curHeat();
      if (!h || !geo || !(geo.pw > 0)) return;
      const NT = h.limit;
      nz = Math.max(1, Math.min(ZMAX, nz));
      const z0 = zoomZ;
      if (Math.abs(nz - z0) < 1e-3) return;
      const span0 = NT / z0;
      const ax = (anchorX == null) ? (geo.x0 + geo.pw / 2) : Math.max(geo.x0, Math.min(geo.x1, anchorX));
      const frac = (ax - geo.x0) / geo.pw;
      const idxA = zoomL + frac * span0;   /* 확대 기준점에 있던 시간 인덱스 */
      const span1 = NT / nz;
      zoomZ = nz;
      if (nz <= 1.0001) { zoomZ = 1; zoomL = 0; }
      else zoomL = Math.max(0, Math.min(NT - span1, idxA - frac * span1));
      if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
      updateZoomUi();
      scheduleDraw();
    }
    function resetZoom() {
      if (zoomZ === 1 && zoomL === 0) return;
      zoomZ = 1; zoomL = 0;
      if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
      updateZoomUi();
      scheduleDraw();
    }
    function panBy(frac) {
      if (zoomZ <= 1.0001) return;
      const h = curHeat();
      if (!h) return;
      const NT = h.limit, span = NT / zoomZ;
      zoomL = Math.max(0, Math.min(NT - span, zoomL + frac * span));
      if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
      updateZoomUi();
      scheduleDraw();
    }

    /* ── v4.9.8 · 코인글래스 스타일 청산 히트맵 캔버스 ─────────────────── */
    function drawMap() {
      if (!cvEl) return;
      paintSrc();
      const wrap = wrapEl || cvEl.parentNode;
      const cw = wrap && wrap.clientWidth ? wrap.clientWidth : 0;
      if (cw < 80) return;   /* 접힘·숨김 상태 */
      const w = Math.max(240, Math.floor(cw - 12));
      const h = Math.max(220, Math.floor(cvEl.clientHeight || 320));
      const dpr = Math.min(2.5, window.devicePixelRatio || 1);
      if (cvEl.width !== Math.round(w * dpr) || cvEl.height !== Math.round(h * dpr)) {
        cvEl.width = Math.round(w * dpr); cvEl.height = Math.round(h * dpr);
      }
      const g = cvEl.getContext('2d');
      if (!g) return;
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.clearRect(0, 0, w, h);
      g.fillStyle = '#23073f'; g.fillRect(0, 0, w, h);
      g.imageSmoothingEnabled = true;

      const hdat = curHeat();
      if (!hdat || !hdat._cv) {
        geo = null;
        root.dataset.heat = '';
        g.fillStyle = 'rgba(216,198,246,0.85)'; g.font = '700 10.5px ' + LIQ_FONT;
        g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText(heatErr === curKey() ? T('liqHeatErr') : T('liqHeatWait'), w / 2, h / 2);
        g.textAlign = 'left'; g.textBaseline = 'alphabetic';
        return;
      }
      const NT = hdat.limit, bins = hdat.bins;
      const tfk = hdat.tf || tf;
      root.dataset.heat = (hdat.sym || sym) + '|' + tfk + '|' + (hdat.src || '');
      /* v4.9.9p · 가로 줌 창 [f0,f1) — 1×면 전체, 확대 시 NT/zoomZ 봉만 보인다 */
      if (zoomZ < 1) zoomZ = 1;
      const spanIdx = NT / zoomZ;
      zoomL = Math.max(0, Math.min(NT - spanIdx, zoomL));
      const f0 = zoomL, f1 = Math.min(NT, f0 + spanIdx);
      const visN = f1 - f0;
      const iA = Math.max(0, Math.floor(f0)), iB = Math.min(NT - 1, Math.ceil(f1) - 1);
      const candles = hdat.candles || [];
      /* 확대 상태에서는 보이는 봉들의 고가·저가로 세로 가격 범위를 다시 잡아 우측 Y축도 자연스럽게 맞춘다 */
      let pMin = hdat.pMin, pMax = hdat.pMax;
      if (zoomZ > 1.0001) {
        let vLo = Infinity, vHi = -Infinity;
        for (let i = iA; i <= iB; i++) { const c = candles[i]; if (!c) continue; if (c[3] < vLo) vLo = c[3]; if (c[2] > vHi) vHi = c[2]; }
        if (vLo < Infinity && vHi > vLo) {
          const padV = (vHi - vLo) * 0.07;
          pMin = Math.max(hdat.pMin, vLo - padV);
          pMax = Math.min(hdat.pMax, vHi + padV);
        }
      }
      const span = (pMax - pMin) || 1;
      const compact = w < 480;
      const curP = hdat.price > 0 ? hdat.price : (hdat.candles[NT - 1] ? hdat.candles[NT - 1][4] : 0);
      if (mapDescEl) mapDescEl.textContent = T('liqMapS', { n: bins });
      /* v4.9.9f · 오른쪽 가격축·현재가 배지 폭을 글자 폭에 맞춰 넉넉히 — $104,998 같은 6~7자리도 절대 안 잘리게 */
      const fTick = '700 ' + (compact ? 7.4 : 8.8) + 'px ' + LIQ_FONT;
      const fCur = '850 ' + (compact ? 8 : 9) + 'px ' + LIQ_FONT;
      const curTxt = pxTxt(curP);
      g.font = fCur; const curTw = curP > 0 ? g.measureText(curTxt).width : 0;
      g.font = fTick;
      const tickTw = Math.max(g.measureText(lhAxisPx(pMax)).width, g.measureText(lhAxisPx(pMin)).width, g.measureText(lhAxisPx(curP > 0 ? curP : pMax)).width);
      const padL = compact ? 22 : 28, padT = compact ? 18 : 20, padB = compact ? 24 : 26;
      const padR = Math.max(compact ? 50 : 62, Math.ceil(Math.max(curTw + 14, tickTw + 12)));
      const x0 = padL, x1 = w - padR, y0 = padT, y1 = h - padB;
      const pw = x1 - x0, ph = y1 - y0;
      const bh2 = compact ? 14 : 16;
      const colW = pw / visN;
      geo = { x0: x0, x1: x1, y0: y0, y1: y1, pw: pw, ph: ph, T: NT, bins: bins, pMin: pMin, pMax: pMax, f0: f0, f1: f1, iA: iA, iB: iB, colW: colW };
      const yOf = (p) => y0 + ((pMax - p) / span) * ph;
      const xOf = (i) => x0 + (i - f0) * colW;   /* i번 봉의 왼쪽 가장자리 */
      const yCur = yOf(curP);
      const byBadge = clamp(yCur - bh2 / 2, y0, y1 - bh2);
      const curInView = curP > 0 && yCur >= y0 - 0.5 && yCur <= y1 + 0.5;
      if (candleTxtEl) candleTxtEl.textContent = T('liqLegendCandle', { src: exNameOf(hdat) });

      /* 1) 히트맵 픽셀 (시간×가격) — 원본 160구간 매트릭스에서 보이는 [f0,f1)×[pMin,pMax]만 잘라 그린다 */
      g.imageSmoothingEnabled = false;
      const fullSpan = (hdat.pMax - hdat.pMin) || 1;
      const srcY = Math.max(0, Math.min(bins, ((hdat.pMax - pMax) / fullSpan) * bins));
      const srcH = Math.max(0.01, Math.min(bins - srcY, ((pMax - pMin) / fullSpan) * bins));
      g.drawImage(hdat._cv, f0, srcY, Math.min(NT - f0, visN), srcH, x0, y0, pw, ph);
      g.imageSmoothingEnabled = true;
      g.strokeStyle = 'rgba(190,150,255,0.24)'; g.lineWidth = 1;
      g.strokeRect(Math.round(x0) + 0.5, Math.round(y0) + 0.5, Math.round(pw) - 1, Math.round(ph) - 1);

      /* 2) 오른쪽 Y축 — 가격 눈금 10~14개 + 은은한 가로 점선 격자 (v4.9.9f 세분화) */
      const ticks = lhAxisTicks(pMin, pMax, compact ? 13 : 14, 10) || lhAxisTicks(pMin, pMax, compact ? 13 : 14, 5) || lhAxisTicks(pMin, pMax, compact ? 13 : 14, 2);
      g.textBaseline = 'middle'; g.textAlign = 'left';
      g.font = fTick;
      let yDrawn = 0;
      if (ticks) {
        for (let k = ticks.k0; k <= ticks.k1; k++) {
          const v = k * ticks.step;
          const y = yOf(v);
          if (y < y0 + 4 || y > y1 - 4) continue;
          if (curP > 0 && y > byBadge - 6 && y < byBadge + bh2 + 6) continue;   /* 현재가 배지와 겹치는 눈금 라벨은 비움 */
          g.save();
          g.setLineDash([2, 3]); g.strokeStyle = 'rgba(255,255,255,0.06)'; g.lineWidth = 1;
          g.beginPath(); g.moveTo(x0, Math.round(y) + 0.5); g.lineTo(x1, Math.round(y) + 0.5); g.stroke();
          g.restore();
          g.fillStyle = 'rgba(206,188,240,0.92)';
          g.fillText(lhAxisPx(v), x1 + 5, y);
          yDrawn++;
        }
      }
      root.dataset.yticks = String(yDrawn);
      root.dataset.padr = String(Math.round(padR));
      root.dataset.curtw = curTw.toFixed(1);

      /* 3) 캔들스틱 오버레이 (양봉 초록 · 음봉 빨강 · 심지 포함 / 워터마크 없음) — 보이는 구간 [iA,iB]만 */
      const bw = Math.max(1.2, colW * 0.62), halfBw = bw / 2;
      g.save();
      g.beginPath(); g.rect(x0, y0, pw, ph); g.clip();
      for (let i = iA; i <= iB && i < candles.length; i++) {
        const c = candles[i];
        const up = c[4] >= c[1];
        const col = up ? '#22c55e' : '#ef4444';
        const cx = xOf(i) + colW / 2;
        const yH = yOf(c[2]), yL = yOf(c[3]), yO = yOf(c[1]), yC = yOf(c[4]);
        g.strokeStyle = col; g.lineWidth = Math.max(1, Math.min(1.4, colW * 0.28));
        g.beginPath();
        g.moveTo(Math.round(cx) + 0.5, clamp(Math.min(yH, yL), y0, y1));
        g.lineTo(Math.round(cx) + 0.5, clamp(Math.max(yH, yL), y0, y1));
        g.stroke();
        const top = Math.min(yO, yC), bh = Math.max(1, Math.abs(yO - yC));
        g.fillStyle = col;
        g.fillRect(cx - halfBw, top, bw, bh);
        g.strokeStyle = 'rgba(18,6,36,0.55)'; g.lineWidth = 0.6;
        g.strokeRect(cx - halfBw, top, bw, bh);
      }
      g.restore();

      /* 4) 현재가 점선 + 오른쪽 가격 배지 (확대 구간에 현재가가 안 보이면 생략) */
      if (curInView && yCur >= y0 - 1 && yCur <= y1 + 1) {
        g.save();
        g.setLineDash([3, 3]); g.strokeStyle = 'rgba(253,224,71,0.78)'; g.lineWidth = 1;
        g.beginPath(); g.moveTo(x0, Math.round(yCur) + 0.5); g.lineTo(x1, Math.round(yCur) + 0.5); g.stroke();
        g.restore();
      }
      if (curP > 0 && curInView) {
        g.font = fCur;
        const bw2 = Math.min(padR - 4, Math.max(curTw + 10, bh2 + 10));
        const bx = x1 + 2;
        liqRoundRect(g, bx, byBadge, bw2, bh2, 3.5); g.fillStyle = '#fbbf24'; g.fill();
        g.fillStyle = '#21103d'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText(curTxt, bx + bw2 / 2, byBadge + bh2 / 2 + 0.4);
        root.dataset.badge = [Math.round(bx), Math.round(bw2), w, Math.round(bx + bw2)].join(',');
      } else {
        delete root.dataset.badge;
      }

      /* 5) 아래 X축 — KST 시간 라벨 (겹치지 않게 자동 간격 · 일/주/월봉은 날짜 포맷 자동 전환) */
      const stepMs = hdat.stepMs;
      const gapPx = compact ? 58 : 86;
      g.font = '700 ' + (compact ? 7.2 : 8.4) + 'px ' + LIQ_FONT;
      g.textBaseline = 'top'; g.textAlign = 'center';
      let xDrawn = 0;
      const drawXLab = (xx, lab) => {
        const tw = g.measureText(lab).width;
        if (xx < x0 + tw / 2 || xx > x1 - tw / 2) return;
        g.strokeStyle = 'rgba(206,188,240,0.45)'; g.lineWidth = 1;
        g.beginPath(); g.moveTo(Math.round(xx) + 0.5, y1); g.lineTo(Math.round(xx) + 0.5, y1 + 3); g.stroke();
        g.fillStyle = 'rgba(206,188,240,0.88)';
        g.fillText(lab, xx, y1 + 5);
        xDrawn++;
      };
      if (TF_LONG[tfk]) {
        /* v4.9.9f · 일봉 MM/DD(90봉) · 주봉/월봉 YY.MM(52/36봉) — 봉 시각 기준 균등 간격 */
        const every = Math.max(1, Math.ceil(gapPx / Math.max(0.5, colW)));
        for (let i = iB; i >= iA; i -= every) {
          drawXLab(xOf(i) + colW / 2, lhTimeFmt(lhColTime(hdat, i), tfk, false));
        }
      } else {
        const candSteps = [stepMs, 15 * 60e3, 30 * 60e3, 3600e3, 2 * 3600e3, 3 * 3600e3, 6 * 3600e3, 12 * 3600e3, 24 * 3600e3, 2 * 86400e3, 3 * 86400e3, 5 * 86400e3, 7 * 86400e3];
        let labStep = candSteps[candSteps.length - 1];
        for (let k = 0; k < candSteps.length; k++) {
          const s = candSteps[k];
          if (s < stepMs) continue;
          if ((s / stepMs) * colW >= gapPx) { labStep = s; break; }
        }
        const offK = 9 * 3600e3;
        const tLo = hdat.t0 + f0 * stepMs, tHi = hdat.t0 + f1 * stepMs;
        let firstT = Math.ceil((tLo + offK) / labStep) * labStep - offK;
        if (firstT < tLo) firstT += labStep;
        for (let t = firstT; t <= tHi; t += labStep) {
          const xx = x0 + ((((t - hdat.t0) / stepMs) - f0) * colW);
          drawXLab(xx, lhTimeFmt(t, 'intra', false));
        }
      }
      root.dataset.xticks = String(xDrawn);

      /* 6) 왼쪽 세로 컬러바 스케일 (0 ~ maxUsd) */
      const cbX = 3, cbW = 7;
      const grad = g.createLinearGradient(0, y1, 0, y0);
      for (let k = 0; k <= 24; k++) grad.addColorStop(k / 24, lhColorCss(k / 24));
      liqRoundRect(g, cbX, y0, cbW, ph, 3); g.fillStyle = grad; g.fill();
      g.strokeStyle = 'rgba(190,150,255,0.25)'; g.lineWidth = 0.8; g.stroke();
      g.textAlign = 'left'; g.textBaseline = 'bottom';
      g.font = '850 ' + (compact ? 7 : 8) + 'px ' + LIQ_FONT;
      g.fillStyle = '#fde68a';
      g.fillText(usdShort(hdat.maxUsd || 0), cbX, y0 - 4);
      g.textBaseline = 'top'; g.fillStyle = 'rgba(206,188,240,0.9)';
      g.fillText('0', cbX, y1 + 5);

      /* 7) 호버 크로스헤어 + 셀 강조 (터치·마우스) — 보이는 구간/보이는 가격 기준으로 정렬 */
      if (hov && hov.i >= iA && hov.i <= iB && hov.i < NT && hov.b >= 0 && hov.b < bins) {
        const i = hov.i, b = hov.b;
        const cx = xOf(i) + colW / 2;
        const cy = y0 + (1 - (b + 0.5) / bins) * ph;
        g.strokeStyle = 'rgba(255,255,255,0.55)'; g.lineWidth = 1;
        g.strokeRect(xOf(i), y0 + (1 - (b + 1) / bins) * ph, colW, ph / bins);
        g.save();
        g.setLineDash([2, 3]); g.strokeStyle = 'rgba(255,255,255,0.5)'; g.lineWidth = 1;
        g.beginPath(); g.moveTo(Math.round(cx) + 0.5, y0); g.lineTo(Math.round(cx) + 0.5, y1); g.stroke();
        g.beginPath(); g.moveTo(x0, Math.round(cy) + 0.5); g.lineTo(x1, Math.round(cy) + 0.5); g.stroke();
        g.restore();
        const hp = pMin + ((b + 0.5) / bins) * span;
        const htxt = lhAxisPx(hp);
        g.font = '850 ' + (compact ? 7.4 : 8.6) + 'px ' + LIQ_FONT;
        const htw = g.measureText(htxt).width;
        const hbh = compact ? 14 : 16;
        const hbw = Math.min(padR - 4, Math.max(htw + 10, hbh + 10));
        const hbx = x1 + 2, hby = clamp(cy - hbh / 2, y0, y1 - hbh);
        liqRoundRect(g, hbx, hby, hbw, hbh, 3.5); g.fillStyle = 'rgba(59,29,110,0.96)'; g.fill();
        g.strokeStyle = 'rgba(216,198,246,0.6)'; g.lineWidth = 0.8; g.stroke();
        g.fillStyle = '#f3e8ff'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText(htxt, hbx + hbw / 2, hby + hbh / 2 + 0.4);
      }
      g.textAlign = 'left'; g.textBaseline = 'alphabetic';
      updateZoomUi();
    }

    function clearHover() {
      if (!hov && (!hovEl || hovEl.hidden)) return;
      hov = null;
      if (hovEl) hovEl.hidden = true;
      scheduleDraw();
    }
    function setHoverFromEvent(ev) {
      const hdat = curHeat();
      if (!hdat || !geo || !cvEl || !hovEl) return;
      const rect = cvEl.getBoundingClientRect();
      const px = ev.clientX - rect.left, py = ev.clientY - rect.top;
      const G = geo;
      if (px < G.x0 || px > G.x1 || py < G.y0 || py > G.y1) { clearHover(); return; }
      const i = clamp(Math.floor(G.f0 + ((px - G.x0) / G.pw) * (G.f1 - G.f0)), Math.max(0, G.iA), Math.min(G.T - 1, G.iB));
      const b = clamp(Math.floor((1 - (py - G.y0) / G.ph) * G.bins), 0, G.bins - 1);
      hov = { i: i, b: b };
      const colW = G.pw / (G.f1 - G.f0);
      const cx = G.x0 + (i - G.f0 + 0.5) * colW;
      const cy = G.y0 + (1 - (b + 0.5) / G.bins) * G.ph;
      const c = (hdat.candles && hdat.candles[i]) || [0, 0, 0, 0, 0];
      const dtxt = lhTimeFmt(lhColTime(hdat, i), hdat.tf || tf, true);
      /* 보이는 가격 구간의 b → 원본 데이터 160버킷 인덱스로 환산(1×면 그대로) */
      const hpx = G.pMin + ((b + 0.5) / G.bins) * (G.pMax - G.pMin);
      const fullSpan = (hdat.pMax - hdat.pMin) || 1;
      const bOrig = clamp(Math.floor(((hpx - hdat.pMin) / fullSpan) * hdat.bins), 0, hdat.bins - 1);
      const byte = (hdat._bytes && hdat._bytes[i * hdat.bins + bOrig]) || 0;
      const usd = (hdat.maxUsd || 0) * Math.pow(byte / 255, 2);
      const et = hovEl.querySelector('.h-time'), ehl = hovEl.querySelector('.h-hl'), eoc = hovEl.querySelector('.h-oc'), elq = hovEl.querySelector('.h-liq b'), epx = hovEl.querySelector('.h-px');
      if (et) et.textContent = dtxt;
      if (epx) epx.textContent = lhAxisPx(hpx);
      if (ehl) ehl.innerHTML = `<em>${esc(T('liqOhlcH'))}</em> ${esc(pxTxt(c[2]))} · <em>${esc(T('liqOhlcL'))}</em> ${esc(pxTxt(c[3]))}`;
      if (eoc) eoc.innerHTML = `<em>${esc(T('liqOhlcO'))}</em> ${esc(pxTxt(c[1]))} · <em>${esc(T('liqOhlcC'))}</em> ${esc(pxTxt(c[4]))}`;
      if (elq) elq.textContent = byte > 0 ? usdShort(usd) : '–';
      hovEl.hidden = false;
      const ww = wrapEl.clientWidth, wh = wrapEl.clientHeight;
      const tw = hovEl.offsetWidth || 150, th = hovEl.offsetHeight || 56;
      const ox = cvEl.offsetLeft || 0, oy = cvEl.offsetTop || 0;
      let left = ox + cx + 12;
      if (left + tw > ww - 4) left = ox + cx - tw - 12;
      left = clamp(left, 4, Math.max(4, ww - tw - 4));
      let top = oy + cy + 12;
      if (top + th > wh - 4) top = oy + cy - th - 12;
      top = clamp(top, 4, Math.max(4, wh - th - 4));
      hovEl.style.left = Math.round(left) + 'px';
      hovEl.style.top = Math.round(top) + 'px';
      scheduleDraw();
    }

    async function loadHeat(force) {
      if (!alive) return;
      const s = sym, t = tf, key = s + '|' + t;
      const rec = heatByKey[key];
      const ttl = ({ '5m': 26000, '15m': 26000, '1h': 52000, '24h': 26000, '3d': 52000, '7d': 115000, '1d': 115000, '1w': 290000, '1m': 580000 })[t] || 115000;
      if (!force && rec && Date.now() - rec.at < ttl) return;
      if (heatLoading === key) return;
      heatLoading = key;
      try {
        const j = await fetchLiqHeat(s, t, force);
        if (!alive) return;
        if (j && j.ok && j.matrix && j.candles && j.candles.length) {
          j._bytes = lhDecode(j);
          j._cv = lhHeatCanvas(j);
          heatByKey[key] = { j: j, at: Date.now() };
          if (heatErr === key) heatErr = '';
          if (key === curKey()) {
            if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
            root.classList.remove('heat-err');
            scheduleDraw();
          }
        } else throw new Error('bad heat');
      } catch (_) {
        if (!alive) return;
        if (key === curKey()) {
          heatErr = key;
          root.classList.add('heat-err');
          scheduleDraw();
        }
        setTimeout(() => { if (alive && key === curKey() && host.classList.contains('on')) loadHeat(true); }, 15000);
      } finally {
        if (heatLoading === key) heatLoading = '';
      }
    }

    async function load(force) {
      if (loading || !alive) return;
      loading = true;
      try {
        const j = await fetchLiq(force);
        if (!alive) return;
        if (!j || !j.ok) throw new Error('liq fail');
        data = j;
        fetchedAt = Date.now();
        root.classList.remove('err');
        paintAll();
      } catch (_) {
        if (!alive) return;
        if (!data) {
          root.classList.add('err');
          asOfEl.textContent = T('liqFail');
          feedEl.innerHTML = `<div class="w480-empty">${esc(T('liqFail'))}<button type="button" class="w480-link" data-liq-retry="1">${esc(T('retry'))}</button></div>`;
          const rb = feedEl.querySelector('[data-liq-retry]');
          if (rb) rb.addEventListener('click', () => load(true));
        }
      } finally { loading = false; }
    }

    function syncVisible() {
      const on = isCoinTabActive();
      const was = host.classList.contains('on');
      host.classList.toggle('on', on);
      if (!on) return;
      if (!data) load(false);
      else if (Date.now() - fetchedAt > 7000) load(false);
      loadHeat(false);
      if (!was) scheduleDraw();
    }

    segBtns.forEach((b) => b.addEventListener('click', () => {
      const s = b.getAttribute('data-sym') === 'ETH' ? 'ETH' : 'BTC';
      if (s === sym) return;
      sym = s;
      store('liq.sym', sym);
      if (zoomZ !== 1 || zoomL !== 0) { zoomZ = 1; zoomL = 0; updateZoomUi(); }
      if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
      if (data) paintAll(); else load(false);
      scheduleDraw();
      loadHeat(false);
    }));
    tfBtns.forEach((b) => b.addEventListener('click', () => {
      const t = b.getAttribute('data-tf');
      if (TF_KEYS.indexOf(t) < 0 || t === tf) return;
      tf = t;
      store('liq.tf', tf);
      if (zoomZ !== 1 || zoomL !== 0) { zoomZ = 1; zoomL = 0; }
      if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
      paintTfBtns();
      ensureTfChipVisible();
      updateZoomUi();
      scheduleDraw();
      loadHeat(false);
    }));
    /* v4.9.9p · 가로 확대·축소 버튼 — ＋/－(1.5배씩) · ↺ 1× 리셋 · ←/→ 보이는 구간의 30%씩 이동 */
    zactBtns.forEach((b) => b.addEventListener('click', () => {
      const act = b.getAttribute('data-liq-zact');
      if (act === 'in') setZoomTo(zoomZ * 1.5);
      else if (act === 'out') setZoomTo(zoomZ / 1.5);
      else resetZoom();
    }));
    zdirBtns.forEach((b) => b.addEventListener('click', () => {
      panBy(b.getAttribute('data-liq-zdir') === '1' ? 0.3 : -0.3);
    }));
    foldBtn.addEventListener('click', () => {
      fold = !fold;
      store('liq.fold', fold);
      applyFold();
      if (!fold) scheduleDraw();
    });
    /* v4.9.9f · ❓ 보는 법 — 누르면 카드를 펼치면서 가이드 박스 표시(기본 접힘) */
    if (helpBtn && helpEl) helpBtn.addEventListener('click', () => {
      helpOpen = !helpOpen;
      if (helpOpen && fold) { fold = false; store('liq.fold', fold); applyFold(); scheduleDraw(); }
      applyHelp();
    });
    q('[data-liq-refresh]').addEventListener('click', () => { load(true); loadHeat(true); });
    /* v4.9.3b · 📷 청산 히트맵 캡처 — 현재 선택 코인·기간 + 가격·통계 + 히트맵 캔버스를 다크&골드 카드로 */
    const liqCapBtn = q('[data-liq-cap]');
    if (liqCapBtn) liqCapBtn.addEventListener('click', () => {
      const a = data && data.assets && data.assets[sym];
      if (!a) { toast(T('liqFail')); return; }
      try { drawMap(); } catch (_) {}
      const tfLabel = T(TF_T[tf]);
      const zTxt = zoomZ > 1.0001 ? (' · ' + zoomZ.toFixed(1) + '×') : '';
      const hdat = curHeat();
      let out = null;
      try { out = liqCardCanvas(data, sym, cvEl, { tfKey: tf, tfLabel: tfLabel + zTxt, maxUsd: hdat ? hdat.maxUsd : 0, src: hdat ? exNameOf(hdat) : T('liqExAll') }); } catch (_) { out = null; }
      if (!out) { toast(T('capFail')); return; }
      openWidgetCap(out.cv, out.name, liqShareText(data, sym, tfLabel + zTxt));
    });
    /* 호버/드래그 — 마우스는 이동만으로, 터치는 누르거나 끌어서 상세 표시
       v4.9.9o · 십자가 드래그 중 페이지 스크롤 잠금 — 캔버스에 touch-action:none(CSS) +
       포인터/터치 이벤트에서 preventDefault·stopPropagation 으로 스크롤·Pull-to-Refresh·탭 스와이프 차단
       v4.9.9p · 가로 시간축 확대·축소 — 두 손가락 핀치(1×~4×)·두 손가락 이동 팬·마우스 휠·더블탭/더블클릭 1× 리셋
                확대 상태에서는 한 손가락 가로 드래그 = 가로 팬(과거↔최근) · 1×에서는 기존 십자가 드래그 그대로 */
    let activePtr = null;
    const ptrs = new Map();   /* 터치 포인터 id → {x,y} — 2개 이상이면 핀치 줌 */
    let pinch = null;         /* { d0, z0, idxA } */
    let panDrag = null;       /* { id, x0, y0, l0, colW, moved } — 확대 상태 한 손가락 가로 팬 */
    let lastTap = { t: 0, x: 0, y: 0 };
    const ptrList = () => Array.from(ptrs.values());
    function startPinch() {
      const arr = ptrList();
      const G = geo, hdat = curHeat();
      if (arr.length < 2 || !G || !hdat) return;
      const a = arr[0], b = arr[1];
      const mid = (a.x + b.x) / 2;
      pinch = {
        d0: Math.max(14, Math.hypot(a.x - b.x, a.y - b.y)),
        z0: zoomZ, l0: zoomL, NT: hdat.limit,
        idxA: zoomL + ((mid - G.x0) / G.pw) * (G.f1 - G.f0),
      };
      panDrag = null; dragging = false; lastTap.t = 0;
      if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
    }
    function movePinch() {
      const arr = ptrList();
      if (!pinch || arr.length < 2) return;
      const G = geo, hdat = curHeat();
      if (!G || !hdat) return;
      const a = arr[0], b = arr[1];
      const dist = Math.max(10, Math.hypot(a.x - b.x, a.y - b.y));
      const mid = (a.x + b.x) / 2;
      const NT = hdat.limit;
      const nz = Math.max(1, Math.min(ZMAX, pinch.z0 * (dist / pinch.d0)));
      const span = NT / nz;
      const colW1 = G.pw / span;
      const nl = pinch.idxA - ((mid - G.x0) / colW1);   /* 손가락 사이 중앙이 가리키던 시간 유지 */
      zoomZ = nz;
      zoomL = Math.max(0, Math.min(NT - span, nl));
      updateZoomUi();
      scheduleDraw();
    }
    cvEl.addEventListener('pointerdown', (e) => {
      if (e.cancelable) e.preventDefault();
      e.stopPropagation();
      if (e.pointerType === 'mouse') {
        activePtr = e.pointerId;
        dragging = true;
        try { cvEl.setPointerCapture(e.pointerId); } catch (_) {}
        setHoverFromEvent(e);
        return;
      }
      ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      try { cvEl.setPointerCapture(e.pointerId); } catch (_) {}
      if (ptrs.size >= 2) { startPinch(); return; }
      activePtr = e.pointerId;
      dragging = true;
      if (zoomZ > 1.0001 && geo && curHeat()) {
        panDrag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, l0: zoomL, colW: geo.pw / Math.max(0.001, geo.f1 - geo.f0), moved: false };
      } else panDrag = null;
      setHoverFromEvent(e);
    });
    cvEl.addEventListener('pointermove', (e) => {
      if (e.cancelable) e.preventDefault();
      e.stopPropagation();
      if (e.pointerType === 'mouse') {
        setHoverFromEvent(e);
        return;
      }
      if (!ptrs.has(e.pointerId)) return;
      ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (ptrs.size >= 2 && pinch) { movePinch(); return; }
      if (activePtr === e.pointerId && dragging) {
        /* 확대 상태: 한 손가락 가로 드래그 = 가로 시간축 팬(오른쪽으로 끌면 과거, 왼쪽으로 끌면 최근) */
        if (panDrag && panDrag.id === e.pointerId && zoomZ > 1.0001) {
          const dx = e.clientX - panDrag.x0, dy = e.clientY - panDrag.y0;
          if (!panDrag.moved && Math.abs(dx) > 5 && Math.abs(dx) > Math.abs(dy)) panDrag.moved = true;
          if (panDrag.moved) {
            const hdat = curHeat();
            const NT = hdat ? hdat.limit : 0;
            if (NT) {
              const span = NT / zoomZ;
              zoomL = Math.max(0, Math.min(NT - span, panDrag.l0 - dx / Math.max(0.001, panDrag.colW)));
              if (hov) { hov = null; if (hovEl) hovEl.hidden = true; }
              updateZoomUi();
              scheduleDraw();
              return;
            }
          }
        }
        setHoverFromEvent(e);
      }
    });
    const endDrag = (e) => {
      const id = e && e.pointerId;
      if (id !== undefined && e.pointerType && e.pointerType !== 'mouse') {
        if (!ptrs.has(id)) return;
        ptrs.delete(id);
        try { if (cvEl.hasPointerCapture && cvEl.hasPointerCapture(id)) cvEl.releasePointerCapture(id); } catch (_) {}
        if (pinch) {
          if (ptrs.size < 2) pinch = null;
          if (ptrs.size === 1) {
            /* 한 손가락이 남았다 — 남은 손가락으로 이어서 팬/십자가 가능하게 */
            const rest = Array.from(ptrs.entries())[0];
            activePtr = rest[0]; dragging = true;
            panDrag = (zoomZ > 1.0001 && geo && curHeat())
              ? { id: rest[0], x0: rest[1].x, y0: rest[1].y, l0: zoomL, colW: geo.pw / Math.max(0.001, geo.f1 - geo.f0), moved: true }
              : null;
          } else if (ptrs.size === 0) { activePtr = null; dragging = false; panDrag = null; }
          return;
        }
        const wasPan = !!(panDrag && panDrag.moved);
        if (activePtr === id) { activePtr = null; dragging = false; panDrag = null; }
        /* v4.9.9p · 더블탭 = 1× 리셋 (확대 상태에서만 · 팬 드래그 뒤에는 제외) */
        if (e.type === 'pointerup' && !wasPan && zoomZ > 1.0001) {
          const now = Date.now();
          if (now - lastTap.t < 330 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 30) {
            lastTap.t = 0; resetZoom();
          } else { lastTap.t = now; lastTap.x = e.clientX; lastTap.y = e.clientY; }
        }
        return;
      }
      if (id !== undefined && activePtr !== null && id !== activePtr) return;
      dragging = false;
      activePtr = null;
      panDrag = null;
      if (id !== undefined) {
        try { if (cvEl.hasPointerCapture && cvEl.hasPointerCapture(id)) cvEl.releasePointerCapture(id); } catch (_) {}
      }
    };
    cvEl.addEventListener('pointerup', endDrag);
    cvEl.addEventListener('pointercancel', endDrag);
    cvEl.addEventListener('lostpointercapture', endDrag);
    cvEl.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse' && !dragging) clearHover(); });
    /* v4.9.9p · PC 마우스 휠 = 가로 시간축 확대/축소(커서 위치 기준) · 더블클릭 = 1× 리셋 */
    cvEl.addEventListener('wheel', (e) => {
      if (!curHeat() || !geo) return;
      if (e.cancelable) e.preventDefault();
      e.stopPropagation();
      const rect = cvEl.getBoundingClientRect();
      const ax = e.clientX - rect.left;
      const dy = Math.max(-180, Math.min(180, e.deltaY));
      if (!dy) return;
      const factor = Math.exp(-dy * 0.0016);   /* 휠 위(음수) = 확대 */
      setZoomTo(zoomZ * factor, ax);
    }, { passive: false });
    cvEl.addEventListener('dblclick', (e) => {
      if (e.cancelable) e.preventDefault();
      resetZoom();
    });
    /* 터치 기본 동작(세로 스크롤·당겨서 새로고침·시장 탭 가로 스와이프)을 캔버스 안에서 차단 */
    const blockTouch = (e) => {
      if (e.cancelable) e.preventDefault();
      e.stopPropagation();
    };
    cvEl.addEventListener('touchstart', blockTouch, { passive: false });
    cvEl.addEventListener('touchmove', blockTouch, { passive: false });
    cvEl.addEventListener('touchend', (e) => { e.stopPropagation(); }, { passive: true });
    cvEl.addEventListener('touchcancel', (e) => { e.stopPropagation(); }, { passive: true });

    let mo = null;
    if (window.MutationObserver) {
      mo = new MutationObserver(debounce(syncVisible, 50));
      const tabs = document.getElementById('tabs');
      if (tabs) mo.observe(tabs, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
      mo.observe(view, { attributes: true, attributeFilter: ['hidden', 'class'] });
      mo.observe(list, { childList: true });
    }
    let ro = null;
    if (window.ResizeObserver) {
      ro = new ResizeObserver(debounce(() => { if (host.classList.contains('on')) scheduleDraw(); }, 100));
      try { ro.observe(wrapEl); } catch (_) {}
    }
    const onResize = debounce(() => { if (host.classList.contains('on')) scheduleDraw(); }, 150);
    window.addEventListener('resize', onResize);
    const timer = setInterval(() => {
      if (!alive || document.visibilityState === 'hidden') return;
      if (host.classList.contains('on')) { load(false); loadHeat(false); }
    }, 10000);
    const offVis = onVisible(() => { if (host.classList.contains('on')) { load(false); loadHeat(false); } });

    applyFold();
    applyHelp();
    paintTfBtns();
    updateZoomUi();
    ensureTfChipVisible();
    syncVisible();
    setTimeout(syncVisible, 600);

    LIQ = {
      el: root, host,
      refresh() { return Promise.all([load(true), loadHeat(true)]); },
      sync: syncVisible,
      sym: () => sym,
      tf: () => tf,
      data: () => data,
      heat: () => curHeat(),
      setTf(t) { if (TF_KEYS.indexOf(t) >= 0 && t !== tf) { tf = t; store('liq.tf', tf); zoomZ = 1; zoomL = 0; if (hov) { hov = null; if (hovEl) hovEl.hidden = true; } paintTfBtns(); ensureTfChipVisible(); updateZoomUi(); scheduleDraw(); loadHeat(false); } },
      setSym(s) { if ((s === 'BTC' || s === 'ETH') && s !== sym) { sym = s; store('liq.sym', sym); zoomZ = 1; zoomL = 0; paintTfBtns(); updateZoomUi(); if (data) paintAll(); scheduleDraw(); loadHeat(false); } },
      hoverAt(i, b) { hov = { i: i, b: b }; scheduleDraw(); },
      clearHover: clearHover,
      zoom() { const h = curHeat(); return { z: zoomZ, left: zoomL, visible: h ? h.limit / zoomZ : 0, total: h ? h.limit : 0 }; },
      setZoom(z) { setZoomTo(z); return zoomZ; },
      pan(f) { panBy(f); return zoomL; },
      resetZoom: resetZoom,
      help(open) { helpOpen = open === undefined ? !helpOpen : !!open; if (helpOpen && fold) { fold = false; store('liq.fold', fold); applyFold(); scheduleDraw(); } applyHelp(); return helpOpen; },
      destroy() {
        alive = false;
        if (mo) { try { mo.disconnect(); } catch (_) {} }
        if (ro) { try { ro.disconnect(); } catch (_) {} }
        clearInterval(timer);
        offVis();
        window.removeEventListener('resize', onResize);
        host.remove();
        LIQ = null;
      },
    };
    return LIQ;
  }

  /* ══════════════════════════════════════════════════════════════════
     index.html 슬롯 연결 (선택) — 통합 담당이 개별 mount 를 써도 되고 이걸 불러도 된다.
     ══════════════════════════════════════════════════════════════════ */
  function bindAlertButton(ctx) {
    if (ctx) setCtx(ctx);
    const btn = document.getElementById('alertBtn');
    if (!btn || btn.dataset.w480 === '1') return btn || null;
    btn.dataset.w480 = '1';
    btn.hidden = false;
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      openAlertSettings();
    });
    return btn;
  }

  /* v4.8.29 · 개미 놀이터(기타 탭)의 '주요 경제 일정 / 오늘 주요 일정' 카드 제거 — 📅 캘린더 탭과 중복 */
  function dropExtraCalCard() {
    const view = document.getElementById('view-extra');
    if (!view) return;
    Array.prototype.slice.call(view.querySelectorAll('section.card, .w480-card')).forEach((c) => {
      if (c.closest('#v480PlazaSlot') || c.closest('.w480-plaza')) return;
      const cal = c.querySelector('#calList, #calOpen');
      const hd = c.querySelector('.card-h, .w480-hd-t b, h2, h3');
      const txt = hd ? String(hd.textContent || '') : '';
      if (cal || /주요\s*경제\s*일정|오늘\s*주요\s*일정|key\s*events|主要经济|主要経済|主な予定/i.test(txt)) c.remove();
    });
  }

  function mountIntoSlots(ctx) {
    if (ctx) setCtx(ctx);
    dropExtraCalCard();
    const out = {};
    const top = document.getElementById('v480HomeTopSlot');
    const bottom = document.getElementById('v480HomeBottomSlot');
    if (top && !top.dataset.w480) { top.dataset.w480 = '1'; out.ai = mountAiAssistant(top, ctx); }
    if (bottom && !bottom.dataset.w480) {
      bottom.dataset.w480 = '1';
      out.fun = mountFunWidgets(bottom, ctx);
      out.rank = mountHotRanking(bottom, ctx);
      /* v4.8.29b · '내일 증시 1초 투표' 카드는 홈 하단에서 제거 (사용자 요청) — mountMarketPoll 은 API 로만 남겨 둔다 */
    }
    /* v4.8.28 · 🎡 개미 놀이터 (기타 탭) — 대나무숲 · 뇌동 브레이크 · 사주 투자운 */
    const plaza = document.getElementById('v480PlazaSlot');
    if (plaza && !plaza.dataset.w480) { plaza.dataset.w480 = '1'; out.plaza = mountPlaza(plaza, ctx); }
    /* v4.9.2 · 💥 BTC·ETH 4대 거래소 종합 청산맵 — 시장 > 암호화폐 탭 (호스트를 #list 바로 위에 꽂는다) */
    if (!LIQ) { try { out.liq = mountLiqMap(null, ctx); } catch (_) {} }
    out.alertBtn = bindAlertButton(ctx);
    out.alerts = initAlerts(ctx);
    return out;
  }

  /* 슬롯이 있는 화면이라면 스크립트만 넣어도 알림 버튼·감시가 살아나게 (mount 전에 불려도 안전) */
  function autoBind() {
    try { bindAlertButton(); } catch (_) {}
    try { if (document.getElementById('alertBtn')) initAlerts(); } catch (_) {}
    /* v4.9.2 · 청산맵 호스트 — app.js 가 mountV480 을 부르기 전에도 #view-market 에 미리 꽂아 둔다 */
    setTimeout(() => { try { if (!LIQ) mountLiqMap(null); } catch (_) {} }, 500);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', autoBind, { once: true });
  else setTimeout(autoBind, 0);

  /* ══════════════════════════════════════════════════════════════════
     공개 API
     ══════════════════════════════════════════════════════════════════ */
  window.ML_V480 = {
    version: VERSION,
    setCtx,
    mountAiAssistant,
    mountFunWidgets,
    mountHotRanking,
    mountMarketPoll,
    mountPlaza,
    mountBamboo,
    mountPrayer,
    mountVerse,
    mountBrake,
    mountSaju,
    mountLiqMap,
    mountIntoSlots,
    bindAlertButton,
    initAlerts,
    openAlertSettings,
    notify,
    toast,
    /* 데이터 (앱에서 미리 받아 쓰거나 테스트할 때) */
    data: { hangang, kimchi, ranking, pollGet, pollPost, calendarList, trendMarket, futuresQuote, newsList, naverStockQuote, naverIndexQuote, cryptoLiq: () => fetchLiq(false) },
    lang: () => LANG,
    /* 자체 단위 테스트용 */
    _test: {
      L, T: (k, v) => T(k, v), rsi, sma, statsOf, normRank, normPoll, normPollJson: normPoll,
      sajuPillars, sajuToday, sajuFortune, sajuShareText, jdnOf, SUPPORTED_SECTORS, BRAKE_MSGS, BRAKE_SITS, BRAKE_GRADES, brakeGradeOf, VERSES, verseCardCanvas, brakeBadgeCanvas,
      lhAxisTicks, lhTimeFmt, lhColTime,
      signedBy, fmt, fmtPct, fmtSigned, trimNum, num, dirOf, matchTarget, macroRe: MACRO_RE,
      kstYmd, kstMins, kstHM, dayName, highImpact, todayEvents, upcomingEvents, calNorm,
      won, esc, detectLang, setLang: (l) => { if (LANGS.includes(l)) LANG = l; return LANG; },
      KEYS: Object.keys(L),
    },
  };
})();

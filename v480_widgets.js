/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 v4.8.1 · 알림·비서·투표 위젯 모듈
   ─ 독립 모듈: app.js / index.html / styles.css / sw.js / worker 를 건드리지 않는다.
   ─ 이 파일 하나로 7종 위젯을 만들고, 앱에서는 window.ML_V480 의 mount 함수만 부르면 된다.
   ─ index.html 에 이미 있는 #v480HomeTopSlot · #v480HomeBottomSlot · #v480ToolsSlot · #alertBtn
     슬롯에는 mountIntoSlots(ctx) 한 번이면 전부 붙는다(개별 mount 도 그대로 쓸 수 있다).

   [공개 API · window.ML_V480]
     mountAiAssistant(container, ctx)  → handle   💬 홈 AI 증시 비서
     mountFunWidgets(container, ctx)   → handle   🌊 한강 수온 + 🪙 김치프리미엄
     mountHotRanking(container, ctx)   → handle   🔥 급등·거래대금 TOP 10
     mountMarketPoll(container, ctx)   → handle   🗳️ 내일 증시 1초 투표
     mountAvgCalc(container, ctx)      → handle   🧮 물타기·평단가 계산기
     mountScalpingGame(container, ctx) → handle   ⏱️ 60초 1억 단타 챌린지
     mountTools(container, ctx)        → handle   도구 탭 묶음(계산기 + 단타 게임)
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

  const VERSION = '4.8.2';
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
    alDefault: ['아직 허용 안 됨', 'Not granted yet', '尚未允许', '未許可'],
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
    dDay: ['일', 'Sun', '日', '日'], dMon: ['월', 'Mon', '一', '月'], dTue: ['화', 'Tue', '二', '火'],
    dWed: ['수', 'Wed', '三', '水'], dThu: ['목', 'Thu', '四', '木'], dFri: ['금', 'Fri', '五', '金'], dSat: ['토', 'Sat', '六', '土'],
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
  async function naverPolling(kind, codes) {
    const list = (Array.isArray(codes) ? codes : [codes]).map(String).filter(Boolean);
    if (!list.length) return [];
    const u = 'https://polling.finance.naver.com/api/realtime/domestic/' + kind + '/' + list.map(encodeURIComponent).join(',');
    const j = await jget(viaProxy(u, 5), 11000);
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
        <div class="w480-hd-t"><b>${esc(T('kcTitle'))}</b><small>${esc(T('kcNote'))}</small></div>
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
     5. 🧮 물타기 · 평단가 & 목표수익률 계산기
     ══════════════════════════════════════════════════════════════════ */
  const CALC_LS = 'calc';
  function computeAvgCalc(inp) {
    const avg = num(inp.avg), qty = num(inp.qty), addP = num(inp.addP);
    const mode = inp.mode === 'qty' ? 'qty' : 'amount';
    const addQty = mode === 'qty' ? num(inp.addQty) : (isNum(addP) && addP > 0 ? num(inp.addAmount) / addP : NaN);
    const cur = num(inp.cur), target = num(inp.target);
    if (!isNum(avg) || !isNum(qty) || !isNum(addP) || !isNum(addQty) || addQty < 0 || qty < 0) return null;
    const newQty = qty + addQty;
    if (!(newQty > 0)) return null;
    const invested = avg * qty + addP * addQty;
    const newAvg = invested / newQty;
    return {
      avg, qty, addP, addQty, newQty, invested, newAvg,
      avgChange: avg > 0 ? (newAvg / avg - 1) * 100 : NaN,
      breakeven: isNum(cur) && cur > 0 ? (newAvg / cur - 1) * 100 : NaN,
      targetPct: isNum(target) && target > 0 ? (target / newAvg - 1) * 100 : NaN,
      profit: isNum(target) && target > 0 ? (target - newAvg) * newQty : NaN,
    };
  }
  function mountAvgCalc(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const saved = store(CALC_LS) || {};
    const root = h('section', 'w480 w480-card w480-calc');
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">🧮</span>
        <div class="w480-hd-t"><b>${esc(T('clTitle'))}</b><small>${esc(T('clNote'))}</small></div>
        <button type="button" class="w480-mini" aria-label="${esc(T('clReset'))}">↺</button>
      </div>
      <div class="w480-cgrid">
        <label><span>${esc(T('clAvg'))}</span><input data-f="avg" inputmode="decimal" value="${esc(saved.avg || '')}" placeholder="0"></label>
        <label><span>${esc(T('clQty'))}</span><input data-f="qty" inputmode="decimal" value="${esc(saved.qty || '')}" placeholder="0"></label>
        <label><span>${esc(T('clAddP'))}</span><input data-f="addP" inputmode="decimal" value="${esc(saved.addP || '')}" placeholder="0"></label>
        <label class="w480-cmode"><span>${esc(T('clMode'))}</span>
          <span class="w480-seg sm">
            <button type="button" data-m="amount" class="on">${esc(T('clModeA'))}</button>
            <button type="button" data-m="qty">${esc(T('clModeQ'))}</button>
          </span>
        </label>
        <label data-add="amount"><span>${esc(T('clAddA'))}</span><input data-f="addAmount" inputmode="decimal" value="${esc(saved.addAmount || '')}" placeholder="0"></label>
        <label data-add="qty" hidden><span>${esc(T('clAddQ'))}</span><input data-f="addQty" inputmode="decimal" value="${esc(saved.addQty || '')}" placeholder="0"></label>
        <label><span>${esc(T('clCur'))}</span><input data-f="cur" inputmode="decimal" value="${esc(saved.cur || '')}" placeholder="0"></label>
        <label><span>${esc(T('clTarget'))}</span><input data-f="target" inputmode="decimal" value="${esc(saved.target || '')}" placeholder="0"></label>
      </div>
      <div class="w480-cres">
        <p class="w480-empty w480-cres-empty">${esc(T('clEmpty'))}</p>
        <div class="w480-cres-rows" hidden></div>
      </div>
      <div class="w480-cact">
        <button type="button" class="w480-btn" data-cap="1">📷 ${esc(T('clCap'))}</button>
      </div>`;

    const inputs = {};
    root.querySelectorAll('[data-f]').forEach((n) => { inputs[n.getAttribute('data-f')] = n; });
    let mode = saved.mode === 'qty' ? 'qty' : 'amount';
    const resBox = root.querySelector('.w480-cres-rows');
    const empty = root.querySelector('.w480-cres-empty');
    const seg = root.querySelector('.w480-seg.sm');
    function applyMode() {
      root.querySelectorAll('[data-add]').forEach((n) => { n.hidden = n.getAttribute('data-add') !== mode; });
      seg.querySelectorAll('[data-m]').forEach((b) => b.classList.toggle('on', b.getAttribute('data-m') === mode));
    }
    seg.querySelectorAll('[data-m]').forEach((b) => b.addEventListener('click', () => {
      mode = b.getAttribute('data-m');
      applyMode(); calc(true);
    }));
    applyMode();

    let last = null;
    function values() {
      const v = { mode };
      Object.keys(inputs).forEach((k) => { v[k] = inputs[k].value; });
      return v;
    }
    function calc(persist) {
      const v = values();
      const r = computeAvgCalc(v);
      last = r;
      if (persist) store(CALC_LS, v);
      if (!r) { empty.hidden = false; resBox.hidden = true; return r; }
      empty.hidden = true; resBox.hidden = false;
      const rows = [
        ['clNewAvg', money(r.newAvg, r.newAvg >= 1000 ? 0 : 2), 'accent', true],
        ['clDown', fmtPct(r.avgChange), r.avgChange < 0 ? 'down' : r.avgChange > 0 ? 'up' : ''],
        ['clTotalQty', trimNum(r.newQty, 4), ''],
        ['clInvested', money(r.invested, 0), ''],
      ];
      if (isNum(r.breakeven)) rows.push(['clBreak', r.breakeven <= 0 ? T('clBreakOk') : fmtPct(r.breakeven), r.breakeven <= 0 ? 'down' : 'up']);
      if (isNum(r.targetPct)) rows.push(['clTargetPct', fmtPct(r.targetPct), dirOf(r.targetPct)]);
      if (isNum(r.profit)) rows.push(['clProfit', moneySigned(r.profit, 0), dirOf(r.profit)]);
      resBox.innerHTML = rows.map(([k, val, cls, big]) =>
        `<div class="w480-crow${big ? ' big' : ''}"><span>${esc(T(k))}</span><b class="${cls || ''}">${esc(val)}</b></div>`).join('');
      return r;
    }
    const deb = debounce(() => calc(true), 180);
    /* 입력칸은 읽기 쉽게 3자리 콤마로 보여주고, 계산할 때는 콤마를 걷어낸다 */
    const tidy = (n) => {
      const raw = String(n.value || '').trim();
      if (!raw) return;
      const v = num(raw);
      if (!isNum(v)) return;
      if (String(raw).includes('.') && v % 1 !== 0) n.value = fmt(v, 2).replace(/\.00$/, '');
      else n.value = fmt(v, 0);
    };
    Object.keys(inputs).forEach((k) => {
      inputs[k].addEventListener('input', deb);
      inputs[k].addEventListener('change', () => calc(true));
      inputs[k].addEventListener('blur', () => { tidy(inputs[k]); calc(true); });
    });
    root.querySelector('.w480-mini').addEventListener('click', () => {
      Object.keys(inputs).forEach((k) => { inputs[k].value = ''; });
      store(CALC_LS, null);
      calc(false);
    });
    root.querySelector('[data-cap]').addEventListener('click', async () => {
      const r = last || calc(false);
      if (!r) { toast(T('clNeed')); return; }
      const rows = [
        [T('clAvg'), money(r.avg, r.avg >= 1000 ? 0 : 2)],
        [T('clNewAvg'), money(r.newAvg, r.newAvg >= 1000 ? 0 : 2), 'accent', true],
        [T('clDown'), fmtPct(r.avgChange), r.avgChange < 0 ? 'down' : 'up'],
        [T('clTotalQty'), trimNum(r.newQty, 4)],
        [T('clInvested'), money(r.invested, 0)],
      ];
      if (isNum(r.breakeven)) rows.push([T('clBreak'), r.breakeven <= 0 ? T('clBreakOk') : fmtPct(r.breakeven), r.breakeven <= 0 ? 'down' : 'up']);
      if (isNum(r.profit)) rows.push([T('clProfit'), moneySigned(r.profit, 0), dirOf(r.profit)]);
      const f = cval('captureElement', null);
      if (typeof f === 'function') {
        try {
          const out = await f(resBox, 'marketlive-avg-' + kstYmdCompact());
          if (out) { toast(T('clSaved')); return; }
        } catch (_) {}
      }
      captureModal(drawCard({ title: T('clTitle'), sub: T('clNote'), rows, foot: kstYmd() + ' ' + kstHM() }));
    });
    calc(false);

    box(container).appendChild(root);
    return {
      el: root,
      get value() { return last; },
      refresh() { syncLang(); calc(false); },
      destroy() { root.remove(); },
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
  async function requestPermission() {
    if (permission() === 'unsupported') return 'unsupported';
    try { return await Notification.requestPermission(); }
    catch (_) { return 'denied'; }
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
      const r = await requestPermission();
      paintPerm();
      /* v4.8.23 · 결과가 조용히 끝나 ‘무반응’으로 느껴지지 않게 — granted 는 토스트+테스트 알림,
         denied/unsupported 는 해결 방법을 토스트로 안내한다 */
      if (r === 'granted') {
        toast(T('alOkToast'));
        try { await notify(T('alReadyTitle'), T('alReadyBody'), { tag: 'ml480-test' }); } catch (_) {}
      } else if (r === 'denied') {
        toast(T('alDeniedToast'), { ms: 6000 });
      } else {
        toast(T('alUnsupToast'), { ms: 6000 });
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
     7. ⏱️ 60초 1억 단타 챌린지 (미니게임)
     ══════════════════════════════════════════════════════════════════ */
  const GAME = { CAP: 1e8, LEV: 10, SEC: 60 };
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
  function mountScalpingGame(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const best = store('gameBest') || null;
    const root = h('section', 'w480 w480-card w480-game');
    root.innerHTML = `
      <div class="w480-hd">
        <span class="w480-ic">⏱️</span>
        <div class="w480-hd-t"><b>${esc(T('gmTitle'))}</b><small>${esc(T('gmSub'))}</small></div>
        <span class="w480-badge w480-g-best"${best ? '' : ' hidden'}>${best ? '👑 ' + won(best.equity) : ''}</span>
      </div>
      <div class="w480-g-stage">
        <canvas class="w480-g-canvas" height="132"></canvas>
        <div class="w480-g-hud">
          <div><span>${esc(T('gmEquity'))}</span><b class="w480-g-eq">1.00억</b></div>
          <div><span>${esc(T('gmPnl'))}</span><b class="w480-g-pnl flat">0.00%</b></div>
          <div><span>${esc(T('gmLeft'))}</span><b class="w480-g-left">60s</b></div>
        </div>
        <div class="w480-g-bar"><i style="width:100%"></i></div>
      </div>
      <div class="w480-g-btns">
        <button type="button" class="w480-g-long" data-a="long" disabled><b>🔥</b><span>${esc(T('gmLong'))}</span></button>
        <button type="button" class="w480-g-short" data-a="short" disabled><b>📉</b><span>${esc(T('gmShort'))}</span></button>
        <button type="button" class="w480-g-close" data-a="close" disabled><b>💰</b><span>${esc(T('gmClose'))}</span></button>
      </div>
      <button type="button" class="w480-btn w480-g-start" data-a="start">${esc(T('gmStart'))}</button>
      <div class="w480-g-over" hidden></div>
      <p class="w480-note">${esc(T('gmNote'))}</p>`;

    const cv = root.querySelector('.w480-g-canvas');
    const eqEl = root.querySelector('.w480-g-eq');
    const pnlEl = root.querySelector('.w480-g-pnl');
    const leftEl = root.querySelector('.w480-g-left');
    const barEl = root.querySelector('.w480-g-bar i');
    const overEl = root.querySelector('.w480-g-over');
    const startBtn = root.querySelector('[data-a="start"]');
    const bLong = root.querySelector('[data-a="long"]');
    const bShort = root.querySelector('[data-a="short"]');
    const bClose = root.querySelector('[data-a="close"]');
    const bestEl = root.querySelector('.w480-g-best');

    const G = {
      state: 'idle', prices: [100], t0: 0, left: GAME.SEC, equity: GAME.CAP,
      pos: null, ev: null, timer: 0, peak: GAME.CAP, alive: true, forced: false,
    };
    function lastP() { return G.prices[G.prices.length - 1]; }
    function equityAt(p) {
      if (!G.pos) return G.equity;
      const move = (p / G.pos.entry - 1) * (G.pos.side === 'long' ? 1 : -1) * GAME.LEV;
      return Math.max(0, G.pos.margin * (1 + move));
    }
    function cssVar(name, fb) {
      try { const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim(); return v || fb; } catch (_) { return fb; }
    }
    function paint() {
      const w = cv.clientWidth || 320, hgt = 132;
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(hgt * dpr)) {
        cv.width = Math.round(w * dpr); cv.height = Math.round(hgt * dpr);
      }
      cv.style.height = hgt + 'px';
      const g = cv.getContext('2d');
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.clearRect(0, 0, w, hgt);
      const pts = G.prices.slice(-90);
      if (pts.length < 2) {
        g.strokeStyle = 'rgba(128,140,160,.28)'; g.setLineDash([5, 5]); g.lineWidth = 1;
        g.beginPath(); g.moveTo(8, hgt / 2); g.lineTo(w - 8, hgt / 2); g.stroke();
        g.setLineDash([]);
        if (G.state !== 'run') {
          g.fillStyle = 'rgba(152,163,182,.6)';
          g.font = '600 12px ' + FONT;
          g.textAlign = 'center';
          g.fillText(T('gmReady'), w / 2, hgt / 2 - 12);
          g.textAlign = 'left';
        }
        return;
      }
      const hi = Math.max(...pts), lo = Math.min(...pts);
      const span = Math.max(1e-6, hi - lo);
      const PAD = 8;
      const X = (i) => PAD + (i / Math.max(1, pts.length - 1)) * (w - PAD * 2);
      const Y = (v) => PAD + (1 - (v - lo) / span) * (hgt - PAD * 2);
      g.strokeStyle = 'rgba(128,140,160,.18)'; g.lineWidth = 1;
      for (let i = 1; i <= 3; i++) {
        const y = (hgt / 4) * i;
        g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
      }
      const rising = pts[pts.length - 1] >= pts[0];
      const col = rising ? cssVar('--up', '#f6465d') : cssVar('--down', '#2f7cf6');
      const grad = g.createLinearGradient(0, 0, 0, hgt);
      grad.addColorStop(0, rising ? 'rgba(246,70,93,.30)' : 'rgba(47,124,246,.30)');
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      g.beginPath();
      pts.forEach((p, i) => { if (i === 0) g.moveTo(X(i), Y(p)); else g.lineTo(X(i), Y(p)); });
      g.strokeStyle = col; g.lineWidth = 2.2; g.lineJoin = 'round'; g.stroke();
      g.lineTo(X(pts.length - 1), hgt); g.lineTo(X(0), hgt); g.closePath();
      g.fillStyle = grad; g.fill();
      if (G.pos) {
        g.beginPath(); g.setLineDash([4, 4]);
        g.moveTo(0, Y(G.pos.entry)); g.lineTo(w, Y(G.pos.entry));
        g.strokeStyle = 'rgba(240,185,11,.85)'; g.lineWidth = 1.4; g.stroke();
        g.setLineDash([]);
      }
      const lx = X(pts.length - 1), ly = Y(pts[pts.length - 1]);
      g.beginPath(); g.arc(lx, ly, 3.2, 0, Math.PI * 2); g.fillStyle = col; g.fill();
    }
    function hud() {
      const p = lastP();
      const eq = equityAt(p);
      eqEl.textContent = won(eq);
      const ret = (eq / GAME.CAP - 1) * 100;
      pnlEl.textContent = fmtPct(ret);
      pnlEl.className = 'w480-g-pnl ' + dirOf(ret);
      const sec = Math.max(0, Math.ceil(G.left));
      leftEl.textContent = sec + 's';
      barEl.style.width = (G.left / GAME.SEC * 100).toFixed(1) + '%';
      barEl.className = G.left <= 10 ? 'hot' : '';
      const running = G.state === 'run';
      bLong.disabled = !running || !!G.pos;
      bShort.disabled = !running || !!G.pos;
      bClose.disabled = !running || !G.pos;
      startBtn.hidden = running;
      bLong.classList.toggle('on', !!G.pos && G.pos.side === 'long');
      bShort.classList.toggle('on', !!G.pos && G.pos.side === 'short');
    }
    function step() {
      if (!G.alive || G.state !== 'run') return;
      const now = Date.now();
      const el = (now - G.t0) / 1000;
      if (el >= GAME.SEC) { finish(false); return; }
      if (!G.ev && Math.random() < 0.055) {
        const r = Math.random();
        G.ev = r < 0.36 ? { left: 3 + Math.floor(Math.random() * 4), drift: 0.008, vol: 0.0045 }
          : r < 0.72 ? { left: 3 + Math.floor(Math.random() * 4), drift: -0.008, vol: 0.0045 }
            : { left: 4, drift: 0, vol: 0.0012 };
      }
      const drift = G.ev ? G.ev.drift : 0;
      const vol = G.ev ? G.ev.vol : 0.0032;
      const prev = lastP();
      let p = prev * (1 + drift + (Math.random() - 0.5) * vol * 2);
      p = Math.max(1, p);
      G.prices.push(p);
      if (G.prices.length > 600) G.prices.shift();
      if (G.ev) { G.ev.left--; if (G.ev.left <= 0) G.ev = null; }
      G.left = Math.max(0, GAME.SEC - el);
      if (G.pos) {
        const eq = equityAt(p);
        G.peak = Math.max(G.peak, eq);
        if (eq <= 1) {
          G.equity = 0;
          G.pos = null;
          G.forced = true;
          paint(); hud();
          flash();
          finish(true);
          return;
        }
      }
      paint(); hud();
      G.timer = setTimeout(step, 340 + Math.random() * 160);
    }
    function flash() {
      const f = h('div', 'w480-g-flash', T('gmBoom'));
      root.appendChild(f);
      setTimeout(() => f.classList.add('on'), 16);
      setTimeout(() => { f.classList.remove('on'); setTimeout(() => f.remove(), 320); }, 1500);
    }
    function finish(forced) {
      G.state = 'over';
      clearTimeout(G.timer);
      if (G.pos) { G.equity = equityAt(lastP()); G.pos = null; }
      const eq = forced ? 0 : Math.max(0, G.equity);
      const ret = (eq / GAME.CAP - 1) * 100;
      const b = store('gameBest') || null;
      if (!b || eq > num(b.equity)) {
        store('gameBest', { equity: eq, ret, at: Date.now() });
        bestEl.textContent = '👑 ' + won(eq);
        bestEl.hidden = false;
      }
      const bestNow = store('gameBest') || { equity: eq, ret };
      overEl.hidden = false;
      overEl.innerHTML = `
        <div class="w480-g-res">
          ${forced ? `<p class="w480-g-boom">${esc(T('gmBoom'))}</p>` : ''}
          <p class="w480-g-rt">${esc(forced ? T('gmLiquidated') : T('gmDone'))}</p>
          <b class="w480-g-final ${dirOf(ret)}">${won(eq)}</b>
          <span class="w480-g-ret ${dirOf(ret)}">${fmtPct(ret)}</span>
          <div class="w480-g-rows">
            <div><span>${esc(T('gmBest'))}</span><b>${won(num(bestNow.equity))}</b></div>
            <div><span>${esc(T('gmStartCap'))}</span><b>${won(GAME.CAP)}</b></div>
          </div>
          <div class="w480-g-acts">
            <button type="button" class="w480-btn" data-a="share">${esc(T('gmShare'))}</button>
            <button type="button" class="w480-btn ghost" data-a="again">${esc(T('gmAgain'))}</button>
          </div>
        </div>`;
      overEl.querySelector('[data-a="again"]').addEventListener('click', start);
      overEl.querySelector('[data-a="share"]').addEventListener('click', async () => {
        const rows = [
          [T('gmFinal'), won(eq), dirOf(ret), true],
          [T('gmReturn'), fmtPct(ret), dirOf(ret)],
          [T('gmBest'), won(num(bestNow.equity))],
        ];
        const f = cval('captureElement', null);
        if (typeof f === 'function') {
          try { const out = await f(overEl, 'marketlive-scalp-' + kstYmdCompact()); if (out) return; } catch (_) {}
        }
        captureModal(drawCard({ title: T('gmTitle'), sub: T('gmSub'), rows, foot: kstYmd() + ' ' + kstHM() }));
      });
      hud();
    }
    function start() {
      clearTimeout(G.timer);
      G.state = 'run';
      G.prices = [100];
      G.t0 = Date.now();
      G.left = GAME.SEC;
      G.equity = GAME.CAP;
      G.pos = null; G.ev = null; G.peak = GAME.CAP; G.forced = false;
      overEl.hidden = true;
      paint(); hud();
      G.timer = setTimeout(step, 260);
    }
    function open(side) {
      if (G.state !== 'run' || G.pos) return;
      const p = lastP();
      G.pos = { side, entry: p, margin: equityAt(p) };
      hud();
    }
    function closePos(kind) {
      if (!G.pos) return;
      G.equity = equityAt(lastP());
      G.pos = null;
      hud();
      if (typeof kind === 'string' && G.equity <= 1) finish(true);
    }
    bLong.addEventListener('click', () => open('long'));
    bShort.addEventListener('click', () => open('short'));
    bClose.addEventListener('click', () => closePos());
    startBtn.addEventListener('click', start);
    window.addEventListener('resize', () => { if (G.alive) paint(); });
    paint(); hud();

    box(container).appendChild(root);
    return {
      el: root,
      start,
      get state() { return G.state; },
      refresh() { syncLang(); paint(); hud(); },
      destroy() { G.alive = false; clearTimeout(G.timer); root.remove(); },
    };
  }

  /* ══════════════════════════════════════════════════════════════════
     도구 탭 묶음 — 계산기 + 단타 챌린지
     ══════════════════════════════════════════════════════════════════ */
  function mountTools(container, ctx) {
    if (ctx) setCtx(ctx);
    syncLang();
    const root = h('div', 'w480 w480-tools');
    const hd = h('div', 'w480-tools-hd');
    hd.innerHTML = `<b>${esc(T('toolsTitle'))}</b><small>${esc(T('toolsSub'))}</small>`;
    root.appendChild(hd);
    const a = mountAvgCalc(root, ctx);
    const g = mountScalpingGame(root, ctx);
    box(container).appendChild(root);
    return {
      el: root, calc: a, game: g,
      refresh() { a.refresh(); g.refresh(); },
      destroy() { a.destroy(); g.destroy(); root.remove(); },
    };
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

  function mountIntoSlots(ctx) {
    if (ctx) setCtx(ctx);
    const out = {};
    const top = document.getElementById('v480HomeTopSlot');
    const bottom = document.getElementById('v480HomeBottomSlot');
    const tools = document.getElementById('v480ToolsSlot');
    if (top && !top.dataset.w480) { top.dataset.w480 = '1'; out.ai = mountAiAssistant(top, ctx); }
    if (bottom && !bottom.dataset.w480) {
      bottom.dataset.w480 = '1';
      out.fun = mountFunWidgets(bottom, ctx);
      out.rank = mountHotRanking(bottom, ctx);
      out.poll = mountMarketPoll(bottom, ctx);
    }
    if (tools && !tools.dataset.w480) { tools.dataset.w480 = '1'; out.tools = mountTools(tools, ctx); }
    out.alertBtn = bindAlertButton(ctx);
    out.alerts = initAlerts(ctx);
    return out;
  }

  /* 슬롯이 있는 화면이라면 스크립트만 넣어도 알림 버튼·감시가 살아나게 (mount 전에 불려도 안전) */
  function autoBind() {
    try { bindAlertButton(); } catch (_) {}
    try { if (document.getElementById('alertBtn')) initAlerts(); } catch (_) {}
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
    mountAvgCalc,
    mountScalpingGame,
    mountTools,
    mountIntoSlots,
    bindAlertButton,
    initAlerts,
    openAlertSettings,
    notify,
    toast,
    /* 데이터 (앱에서 미리 받아 쓰거나 테스트할 때) */
    data: { hangang, kimchi, ranking, pollGet, pollPost, calendarList, trendMarket, futuresQuote, newsList, naverStockQuote, naverIndexQuote },
    lang: () => LANG,
    /* 자체 단위 테스트용 */
    _test: {
      L, T: (k, v) => T(k, v), rsi, sma, statsOf, computeAvgCalc, normRank, normPoll, normPollJson: normPoll,
      signedBy, fmt, fmtPct, fmtSigned, trimNum, num, dirOf, matchTarget, macroRe: MACRO_RE,
      kstYmd, kstMins, kstHM, dayName, highImpact, todayEvents, upcomingEvents, calNorm,
      won, esc, detectLang, setLang: (l) => { if (LANGS.includes(l)) LANG = l; return LANG; },
      KEYS: Object.keys(L),
    },
  };
})();

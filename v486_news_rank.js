/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 v4.8.6 · 🔥 섹터별 핫뉴스 랭킹 (AI 뉴런 0% — 순수 규칙 기반)

   뉴스 탭 상단에 `🔥 지금 핫한 뉴스 TOP 10` 보드를 붙인다.
   · 섹터 칩: 전체 / 💾 반도체·AI / 🔋 2차전지·자동차 / 🧬 바이오·제약 /
              🏦 금융·거시 / US 미장 / coin 코인·크립토
   · 화제도 점수 = ① 같은 이슈를 다룬 기사 수(클러스터) ② 속보·임팩트 키워드
                    ③ 최신성 감쇠 ④ 매체 다양성 ⑤ 우리 사이트 내 열람·공유 수(경량)
   · 같은 사건 기사 도배 방지: 제목 토큰 유사도로 묶어 1건만 노출하고 `관련 보도 N건` 배지
   · AI·유료 API 호출 없음 → 무료 한도와 무관하게 항상 1~10위가 채워진다.

   이 파일은 app.js 보다 먼저 로드되며, DOM 은 app.js 가 넘겨준 데이터로만 그린다.
   (Node·브라우저 테스트에서 require / window.MLNewsRank 로 엔진만 따로 검증할 수 있다.)
   ══════════════════════════════════════════════════════════════════════ */
(function (root) {
  'use strict';

  const VERSION = '4.8.6';
  const TOPN = 10;
  const LS_SEC = 'ml.nrk.sec';
  const LS_FOLD = 'ml.nrk.fold';
  const LS_SEEN = 'ml.nrkv.1';

  /* ── 섹터 정의 ───────────────────────────────────────────────── */
  const SECTORS = [
    { id: 'all',  label: '전체',           icon: '🔥' },
    { id: 'semi', label: '반도체·AI',      icon: '💾' },
    { id: 'batt', label: '2차전지·자동차', icon: '🔋' },
    { id: 'bio',  label: '바이오·제약',    icon: '🧬' },
    { id: 'fin',  label: '금융·거시',      icon: '🏦' },
    { id: 'us',   label: '미장',           icon: '🌃' },
    { id: 'coin', label: '코인·크립토',    icon: '💰' },
  ];
  const SEC = {};
  SECTORS.forEach((s) => { SEC[s.id] = s; });
  /* 동점일 때 우선순위 — 사건 성격이 뚜렷한 섹터를 먼저 고른다 */
  const PRIO = ['semi', 'batt', 'bio', 'coin', 'us', 'fin'];

  /* ── 섹터 분류 규칙 (제목 키워드 가중치) ───────────────────────
     분류는 제목으로만 한다. 요약문은 'S&P' 같은 남의 시장 이름이 섞여
     엉뚱한 섹터로 끌고 가기 때문. (요약문은 화제도 키워드에만 쓴다) */
  const RULES = {
    semi: [
      [/(반도체|시스템반도체|파운드리|소부장|반도체\s*장비)/, 3],
      [/(HBM|D램|DRAM|낸드|NAND|웨이퍼|EUV|메모리\s*반도체)/, 3],
      [/(엔비디아|NVIDIA|SK하이닉스|하이닉스|마이크론|Micron|TSMC|ASML|브로드컴|Broadcom|퀄컴|Qualcomm|AMD|인텔|Intel)/i, 3],
      [/(삼성전자)/, 3],
      [/(인공지능|생성형|딥러닝|GPU|NPU|데이터센터|AI\s*칩|AI\s*반도체)/, 2],
      [/(OpenAI|오픈AI|Anthropic|앤트로픽|ChatGPT|챗GPT)/i, 2],
      [/(\bAI\b|빅테크|기술주|테크주)/, 2],
      [/(반도체주|삼전|닉스)/, 2],
    ],
    batt: [
      [/(2차전지|이차전지|배터리)/, 3],
      [/(전기차|전동화|완성차|자동차|테슬라|Tesla|현대차|기아\b|로보택시|자율주행)/i, 3],
      [/(LG에너지솔루션|LG엔솔|삼성SDI|SK온|포스코퓨처엠|에코프로|CATL|파나소닉)/i, 3],
      [/(리튬|니켈|양극재|음극재|분리막|전해액|전고체|희토류)/, 2],
      [/(충전소|충전\s*인프라|수소차|수소\s*(충전|모빌리티)|배터리\s*공장|전기차\s*보조금)/, 2],
      [/(상용차|타이어|자동차\s*부품|모빌리티|중국차|중국車)/, 1],
    ],
    bio: [
      [/(바이오|제약|신약|임상|FDA|식약처|품목\s*허가)/i, 3],
      [/(항암|백신|유전자|세포치료|mRNA|CDMO|위탁생산|파이프라인)/i, 2],
      [/(삼성바이오로직스|셀트리온|유한양행|알테오젠|HLB|한미약품|종근당|보령|대웅제약|제테마)/i, 3],
      [/(비만\s*치료제|GLP-1|당뇨|항체|임상\s*3상)/, 2],
      [/(drug|vaccine|trial|biotech|pharma|obesity|clinical)/i, 2],
      [/(의료|진료|병원|건강보험|의약품)/, 1],
    ],
    fin: [
      [/(금리|기준금리|금통위|FOMC|연준|한국은행|한은|파월|Powell|Fed\b)/i, 3],
      [/(CPI|PCE|물가|인플레이션|소비자물가|생산자물가)/i, 2],
      [/(환율|원·달러|원달러|달러인덱스|국채|채권|10년물|수익률)/, 2],
      [/(GDP|고용|실업|비농업|관세|재정|예산|디폴트|신용등급|IMF)/i, 2],
      [/(KB금융|신한지주|하나금융|우리금융|미래에셋|키움증권|삼성증권|금융지주)/, 3],
      [/(은행|증권사|보험|금융당국|금감원|대출|예금|가계부채)/, 2],
      [/(금융|부채|재정|세수|유동성|자금\s*시장|환율)/, 2],
      [/(자사주|유상증자|무상증자|전환사채|회사채|공모주|IPO|신규\s*상장|배당|액면분할)/i, 2],
      [/(interest rate|rate cut|rate hike|inflation|Treasury|yield|tariff|recession)/i, 2],
    ],
    us: [
      [/(나스닥|NASDAQ|Nasdaq|S&P\s?500|S&P|다우|Dow|월가|Wall Street|뉴욕증시|미국\s*증시|미\s*증시)/i, 3],
      [/(stock|share|market|investor|earnings|IPO|rally|sell-?off|Nasdaq|NYSE|ticker)/i, 2],
      [/(company|companies|CEO|billionaire|startup|economy|export|trade|tariff|jobs|retail|tech)/i, 1],
    ],
    coin: [
      [/(비트코인|이더리움|리플|솔라나|도지코인|알트코인|가상자산|가상화폐|스테이블코인)/, 3],
      [/(코인|크립토|블록체인|업비트|빗썸|반감기|채굴)/, 2],
      [/(bitcoin|ethereum|crypto|blockchain|stablecoin|altcoin|BTC|ETH|XRP|Solana)/i, 3],
    ],
  };

  /* ── 속보·임팩트 키워드 (기사 1건 가산점) ─────────────────────── */
  const HOT = [
    [/\[?\s*속보\s*\]?|breaking/i, 26],
    [/\[?\s*단독\s*\]?|exclusive/i, 20],
    [/특징주/, 12],
    [/(급등|폭등|상한가|surge|soar|jump|rally)/i, 10],
    [/(급락|폭락|하한가|plunge|crash|sell-?off|tumble|slump)/i, 10],
    [/(사상\s*최고|사상\s*최저|record\s*high|record\s*low|all-time)/i, 8],
    [/(상장폐지|파산|부도|법정관리|회생|delisting|bankrupt)/i, 9],
    [/(M&A|인수|합병|acquisition|merger)/i, 7],
    [/(수주|수출\s*계약|공급\s*계약|deal\s*worth)/i, 7],
    [/(FDA|임상\s*3상|품목\s*허가|승인)/, 6],
    [/(FOMC|기준금리|금통위|rate\s*cut|rate\s*hike)/i, 6],
    [/(어닝\s*서프라이즈|실적\s*발표|beats|misses|earnings)/i, 4],
    [/(관세|제재|수출\s*규제|tariff|sanction)/i, 4],
    [/(최대|최초|사상|역대)/, 2],
  ];

  /* 랭킹에 올릴 가치가 없는 기사 — 인사·부고·칼럼·행사·홍보성·기부·모집 */
  const EXCL = /(?:\[|【)?\s*(?:인사|부고|동정|포토|화보|칼럼|사설|기고|기자수첩|특집|기획|만화|사진|포럼)\s*(?:\]|】)|인터뷰|기부|봉사|캠페인|공모전|공모|전시(?:회)?|할인|프로모션|이벤트|모집|수상|체결식|업무협약|MOU|위촉|간담회|세미나|컨퍼런스|박람회|페스티벌|축제|특강|설명회|나눔|후원|기탁|성금|맞손|기자의|행간|논설|만평|취재수첩|사회공헌|개소(?:식|했|한)?|기증/i;

  /* ── 클러스터링용 불용어 (흔해서 '같은 사건'을 만들지 않는 말) ── */
  const STOP = new Set([
    '속보', '단독', '특징주', '종합', '종합2보', '2보', '1보', '3보', '긴급', '포토', '영상',
    '기자', '특파원', '뉴시스', '연합뉴스', 'cnbc', 'marketwatch', 'reuters', 'bloomberg',
    '오늘', '내일', '어제', '이번', '지난', '올해', '내년', '현재', '최근', '관련', '대한',
    '실적', '발표', '전망', '예상', '분석', '공개', '공시', '확대', '강화', '추진', '검토',
    '논의', '결정', '예정', '가능', '우려', '기대', '영향', '대응', '상황', '정부', '우리',
    '시장', '주가', '주식', '종목', '투자', '투자자', '매수', '매도',
    '기업', '회사', '그룹', '대표', '사장', '회장', '관계자', '업계', '업체', '현지',
    '사상', '최고', '최저', '최대', '최초', '역대', '기록', '돌파', '넘어', '위해', '대해',
    '판매', '매출', '증가', '감소', '확정', '계획', '개최', '참석', '조사', '결과', '논란',
    '비판', '반발', '주장', '강조', '협약', '체결', '방문', '회동', '선임', '임명', '사임',
    '사퇴', '선정', '수주', '공급', '수혜', '부각', '관심', '집중', '상승', '하락', '보합',
    '강세', '약세', '반등', '전환', '출발', '개장', '마감', '장초반', '장중', '혼조',
    'the', 'a', 'an', 'of', 'to', 'in', 'on', 'for', 'and', 'or', 'is', 'are', 'as', 'at',
    'by', 'with', 'from', 'its', 'it', 'this', 'that', 'will', 'has', 'have', 'be', 'after',
    'over', 'new', 'says', 'said', 'why', 'what', 'how', 'up', 'down', 'here', 'now', 'could',
    'may', 'might', 'more', 'most', 'than', 'just', 'about', 'into', 'out', 'not', 'but', 'you',
  ]);

  /* '같은 사건' 판단의 기준이 되는 주체(회사·자산·기관) — 주체가 다르면 합치지 않는다 */
  const SUBJECT = new Set([
    '삼성전자', '삼성', 'sk하이닉스', '하이닉스', '마이크론', '엔비디아', 'tsmc', '인텔', 'amd',
    '퀄컴', '브로드컴', 'asml', '삼성sdi', 'lg에너지솔루션', 'lg엔솔', 'sk온', '포스코퓨처엠',
    '에코프로', '테슬라', '현대차', '현대자동차', '기아', '제네시스', 'catl', 'byd', '도요타',
    '애플', '마이크로소프트', '구글', '알파벳', '메타', '아마존', '넷플릭스', '오픈ai', '앤트로픽',
    '셀트리온', '삼성바이오로직스', '유한양행', '한미약품', '알테오젠', 'hlb', '대웅제약',
    '종근당', '보령', '녹십자', 'sk바이오팜', '노바티스', '노보노디스크', '일라이릴리', '화이자',
    '모더나', '머크', '아스트라제네카', '로슈', '비트코인', '이더리움', '리플', '솔라나',
    '바이낸스', '코인베이스', '업비트', '빗썸', '두나무', '카카오', '네이버', '엔씨', '넥슨',
    '크래프톤', '한화', '롯데', '신세계', '이마트', '쿠팡', '토스', '미래에셋', '포스코', '효성',
    '두산', 'gs', 'cj', '만도', '한온시스템', '삼성물산', '현대건설', 'dl이앤씨', '대우건설',
    'nvidia', 'micron', 'intel', 'apple', 'microsoft', 'google', 'alphabet', 'meta', 'amazon',
    'netflix', 'openai', 'anthropic', 'tesla', 'toyota', 'hyundai', 'kia', 'ford', 'gm',
    'rivian', 'lucid', 'bitcoin', 'ethereum', 'solana', 'ripple', 'coinbase', 'binance', 'samsung',
    'boeing', 'nike', 'disney', 'starbucks', 'walmart', 'jpmorgan', 'goldman', 'fed',
    '연준', '한국은행', '한은', 'fomc', 'sec', 'fda', '식약처', '금감원', '공정위',
  ]);
  /* 오늘의 시황 기사 묶음 — 코스피·나스닥 같은 지수 이야기는 하루 단위 '한 사건'으로 본다 */
  const MKT_IDX = /(코스피|코스닥|나스닥|s&p|다우|상하이|닛케이|코스피200|nyse)/i;
  const MKT_TONE = /(시황|출발|마감|개장|장초|장중|종가|전환|보합|반등|급락|급등|혼조|약세|강세|상승|하락|랠리)/i;

  const isSnip = (t) => /^\d+$/.test(t) || /^\d+(분기|월|일|년|%|조|억|만)$/.test(t);

  function normTitle(s) {
    let t = String(s == null ? '' : s);
    t = t.replace(/<[^>]*>/g, ' ');
    t = t.replace(/\[[^\]]{1,14}\]/g, ' ');          // [속보] [단독] [종합]
    t = t.replace(/\([^)]{0,30}\)/g, ' ');           // (종합) (사진)
    t = t.replace(/[“”"'’‘<>《》〈〉·…—–\-|:;,.!?~`^]/g, ' ');
    t = t.replace(/\s+/g, ' ').trim();
    return t.toLowerCase();
  }
  /* 한글 조사 꼬리 제거 — '삼성전자가' '반도체는' 이 '삼성전자' '반도체' 로 모이게 */
  function stem(t) {
    if (t.length < 4 || !/[가-힣]$/.test(t)) return t;
    return t.replace(/(이|가|은|는|을|를|의|에|에서|에게|으로|로|와|과|도|만|까지|부터|보다|라고|라는|이라|며|고)$/, '');
  }
  /* 영어 복수·과거형·진행형 꼬리 제거 — rates/rate, beats/beat */
  function stemEn(t) {
    if (!/^[a-z]{4,}$/.test(t)) return t;
    return t.replace(/ies$/, 'y').replace(/(ing|ed)$/, '').replace(/s$/, '');
  }
  function tokens(title) {
    const out = [];
    const seen = new Set();
    for (let w of normTitle(title).split(/[^0-9a-z가-힣]+/)) {
      if (!w || w.length < 2) continue;
      w = stemEn(stem(w));
      /* v4.12.74 · 가격 마일스톤 꼬리 '선' 정규화 — '5만달러선' → '5만달러' (같은 사건 묶기 전용 · 숫자 토큰만) */
      if (w.length > 2 && /[0-9]/.test(w) && /선$/.test(w)) w = w.slice(0, -1);
      if (w.length < 2 || STOP.has(w) || isSnip(w)) continue;
      if (seen.has(w)) continue;
      seen.add(w);
      out.push(w);
    }
    return out;
  }
  /* 제목 두 개가 '같은 사건'인지 — 주체가 다르면 합치지 않고, 핵심 토큰이 충분히 겹칠 때만 묶는다 */
  function similar(a, b) {
    if (!a || !b || !a.length || !b.length) return false;
    const subA = a.filter((t) => SUBJECT.has(t));
    const subB = b.filter((t) => SUBJECT.has(t));
    /* 제목 맨 앞에 나오는 주체(회사·자산)가 다르면 다른 사건으로 본다 */
    if (subA.length && subB.length && subA[0] !== subB[0]) return false;
    const setB = new Set(b);
    let shared = 0;
    for (const t of a) if (setB.has(t)) shared++;
    if (shared < 2) return false;
    /* 같은 주체 + 핵심어 2개 이상이면 같은 사건 — [속보]와 (종합)처럼 표현만 다른 경우 */
    if (subA.length && subA[0] === subB[0]) return true;
    const uni = new Set(a.concat(b)).size;
    const jac = shared / Math.max(1, uni);
    if (shared >= 3 && jac >= 0.28) return true;
    if (jac >= 0.5) return true;
    if (shared >= 2 && jac >= 0.33) return true;
    return false;
  }

  /* ── 섹터 분류 ────────────────────────────────────────────────── */
  const US_SRC = /^(CNBC|MarketWatch|Bitcoin\.com|AMBCrypto)$/i;
  function isUSSource(src) { return US_SRC.test(String(src || '')); }

  function sectorScores(it) {
    const title = String((it && it.title) || '');
    const out = { semi: 0, batt: 0, bio: 0, fin: 0, us: 0, coin: 0 };
    for (const k of PRIO) {
      let v = 0;
      for (const [re, w] of RULES[k]) if (re.test(title)) v += w;
      out[k] = Math.min(v, 10);
    }
    if (it && it.cat === 'coin') out.coin += 5;   /* 코인 피드에서 온 기사 */
    return out;
  }
  function sectorOf(it) {
    const s = sectorScores(it);
    let best = '', bv = 0;
    for (const k of PRIO) if (s[k] > bv) { bv = s[k]; best = k; }
    if (bv >= 2) return best;          /* 섹터가 분명한 기사만 섹터에 넣는다 */
    return null;
  }

  /* ── 화제도 점수 구성 ─────────────────────────────────────────── */
  function hotScore(it) {
    const text = String((it && it.title) || '') + ' ' + String((it && it.desc) || '');
    let v = 0;
    for (const [re, w] of HOT) if (re.test(text)) v += w;
    return Math.min(v, 45);
  }
  function recency(it, now) {
    if (!it || !it.ts) return 0;
    const age = Math.max(0, (now || Date.now()) - it.ts);
    return 42 * Math.exp(-age / (10 * 3600e3));
  }
  /* 화제도 랭킹 후보 — 섹터가 분명하거나, 속보·급등 같은 임팩트 신호가 있는 기사만 */
  function isNewsworthy(it) {
    if (!it || !it.title || !it.link) return false;
    if (EXCL.test(String(it.title))) return false;
    if (sectorOf(it)) return true;
    return hotScore(it) >= 8;
  }
  function maxScore(it) {
    const s = sectorScores(it);
    let m = 0;
    for (const k of PRIO) if (s[k] > m) m = s[k];
    return m;
  }

  /* ── 사이트 내 반응(열람·공유) 경량 카운트 ───────────────────── */
  const seenCache = { map: null, at: 0 };
  function seenMap() {
    if (seenCache.map && Date.now() - seenCache.at < 15000) return seenCache.map;
    let m = {};
    try {
      const raw = root.localStorage && root.localStorage.getItem(LS_SEEN);
      if (raw) m = JSON.parse(raw) || {};
    } catch (_) { m = {}; }
    seenCache.map = m; seenCache.at = Date.now();
    return m;
  }
  function seenSave(m) {
    try {
      const keys = Object.keys(m);
      if (keys.length > 400) {
        keys.sort((a, b) => (m[b].t || 0) - (m[a].t || 0));
        keys.slice(400).forEach((k) => { delete m[k]; });
      }
      root.localStorage && root.localStorage.setItem(LS_SEEN, JSON.stringify(m));
    } catch (_) {}
    seenCache.map = m; seenCache.at = Date.now();
  }
  function bump(link, kind) {
    if (!link || !root.localStorage) return;
    const m = seenMap();
    const cur = m[link] || { v: 0, s: 0, t: 0 };
    if (kind === 'v') cur.v = Math.min(30, (cur.v || 0) + 1);
    else cur.s = Math.min(20, (cur.s || 0) + 1);
    cur.t = Date.now();
    m[link] = cur;
    seenSave(m);
  }
  function markView(link) { bump(link, 'v'); }
  function markShare(link) { bump(link, 's'); }
  function internalBoost(link) {
    const cur = seenMap()[link];
    if (!cur) return 0;
    return Math.min(40, (cur.v || 0) * 4 + (cur.s || 0) * 10);
  }

  /* ── 섹터 보강 뉴스 — 네이버 금융 종목 뉴스(워커 프록시 경유) ─────
     RSS 만으로는 국내 2차전지·바이오·금융 섹터 기사가 모자란다.
     대표 종목별 뉴스에는 여러 언론사가 같은 이슈를 다룬 기사가 함께 와서
     '관련 보도 N건' 클러스터링도 실제로 동작한다. (AI 뉴런 0, 워커 프록시만) */
  const PROXY = 'https://chartlive-proxy.chartlive.workers.dev';
  const SEC_STOCKS = [
    '005930',   /* 삼성전자 — 반도체 */
    '000660',   /* SK하이닉스 */
    '373220',   /* LG에너지솔루션 — 2차전지 */
    '006400',   /* 삼성SDI */
    '003670',   /* 포스코퓨처엠 — 배터리 소재 */
    '086520',   /* 에코프로 */
    '005380',   /* 현대차 — 자동차 */
    '000270',   /* 기아 */
    '207940',   /* 삼성바이오로직스 — 바이오 */
    '068270',   /* 셀트리온 */
    '105560',   /* KB금융 — 금융 */
    '055550',   /* 신한지주 */
    '086790',   /* 하나금융지주 */
  ];
  const SEC_TTL = 5 * 60e3;          /* 뉴스 탭을 보는 동안 5분마다 갱신 */
  const SEC_KEEP = 12 * 3600e3;      /* 저장해 둔 종목 뉴스는 12시간까지만 재사용 */
  const LS_SECTOR = 'ml.nrk.sn.1';

  function cleanText(s) {
    let t = String(s == null ? '' : s);
    if (/<[a-z!/]/i.test(t) && typeof document !== 'undefined') {
      try { const d = document.createElement('div'); d.innerHTML = t; t = d.textContent || ''; } catch (_) {}
    }
    if (/&[a-zA-Z#0-9]+;/.test(t) && typeof document !== 'undefined') {
      try { const d = document.createElement('textarea'); d.innerHTML = t; t = d.value; } catch (_) {}
    }
    return t.replace(/\s+/g, ' ').trim();
  }
  function naverItem(it, code) {
    if (!it) return null;
    const dt = String(it.datetime || '');
    const ts = dt.length >= 12
      ? (Date.parse(dt.slice(0, 4) + '-' + dt.slice(4, 6) + '-' + dt.slice(6, 8) + 'T' + dt.slice(8, 10) + ':' + dt.slice(10, 12) + ':00+09:00') || 0)
      : 0;
    const title = cleanText(it.title || it.titleFull || '');
    const link = String(it.mobileNewsUrl || '');
    if (!title || !/^https?:\/\//.test(link)) return null;
    return {
      src: cleanText(it.officeName || '네이버금융'), tag: '종목뉴스', cat: 'kr', sid: 'nv-' + code,
      title, desc: cleanText(it.body || '').slice(0, 140), link, ts,
    };
  }
  async function fetchStockNews(code) {
    const target = 'https://m.stock.naver.com/api/news/stock/' + code + '?pageSize=14';
    const ctl = new AbortController();
    const tmr = setTimeout(() => { try { ctl.abort(); } catch (_) {} }, 12000);
    try {
      const r = await fetch(PROXY + '/proxy?url=' + encodeURIComponent(target), { cache: 'no-store', mode: 'cors', signal: ctl.signal });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const j = await r.json();
      const blocks = Array.isArray(j) ? j : [j];
      const out = [];
      for (const b of blocks) for (const it of ((b && b.items) || [])) {
        const x = naverItem(it, code);
        if (x) out.push(x);
      }
      return out;
    } finally { clearTimeout(tmr); }
  }

  /* ── 클러스터링 + 랭킹 산출 ──────────────────────────────────── */
  function buildRanking(items, now) {
    const t0 = now || Date.now();
    /* 약한 키워드(1점)만 걸린 기사도 섹터 빈자리 채우기용으로만 데리고 간다 */
    const live = (items || []).filter((it) => it && it.title && it.link
      && !EXCL.test(String(it.title)) && (isNewsworthy(it) || maxScore(it) >= 1));
    const rows = live.map((it) => {
      const title = String(it.title || '');
      return {
        it,
        news: isNewsworthy(it),
        scores: sectorScores(it),
        sector: sectorOf(it),
        tk: tokens(it.title),
        kw: hotScore(it) + recency(it, t0),
        mkt: MKT_IDX.test(title) && MKT_TONE.test(title) && !tokens(it.title).some((x) => SUBJECT.has(x)),
        idx: (title.match(MKT_IDX) || [''])[0].toLowerCase(),
      };
    });
    rows.sort((a, b) => b.kw - a.kw || (b.it.ts || 0) - (a.it.ts || 0));

    const clusters = [];
    for (const r of rows) {
      let hit = null;
      for (const c of clusters) {
        /* 오늘의 시황 기사(코스피·나스닥 등 지수 이야기)는 같은 지수끼리 한 사건으로 묶는다 */
        if (r.mkt && c.mkt && r.idx && c.idx && r.idx === c.idx) { hit = c; break; }
        if (similar(c.tk, r.tk)) { hit = c; break; }
      }
      if (hit) {
        hit.items.push(r.it);
        hit.srcs.add(r.it.src || '');
        if (r.news) hit.news = true;
        if (r.kw > hit.kw + 6) { hit.rep = r.it; hit.tk = r.tk; hit.kw = r.kw; hit.scores = r.scores; }
      } else {
        clusters.push({
          rep: r.it, tk: r.tk, kw: r.kw, mkt: r.mkt, idx: r.idx, news: r.news, scores: r.scores,
          items: [r.it], srcs: new Set([r.it.src || '']),
        });
      }
    }

    for (const c of clusters) {
      const n = c.items.length;
      const srcN = c.srcs.size;
      const multi = Math.min(100, (n - 1) * 20);
      const div = Math.min(24, Math.max(0, srcN - 1) * 5);
      const mv = internalBoost(c.rep.link);
      const kw = Math.min(45, hotScore(c.rep));
      const rec = recency(c.rep, t0);
      c.size = n; c.outlets = srcN;
      c.parts = { multi, kw, rec, div, mv };
      c.score = multi + kw + rec + div + mv;
      c.sector = sectorOf(c.rep);
      c.ts = c.rep.ts || 0;
    }
    clusters.sort((a, b) => b.score - a.score || b.ts - a.ts);
    return clusters;
  }

  function topFor(clusters, secId, n, now) {
    const lim = n || TOPN;
    const t0 = now || Date.now();
    const FRESH = 72 * 3600e3;
    const isFresh = (c) => !c.ts || t0 - c.ts <= FRESH;
    const all = clusters.filter((c) => c.news);
    if (!secId || secId === 'all') {
      return all.filter(isFresh).concat(all.filter((c) => !isFresh(c))).slice(0, lim);
    }
    const strict = all.filter((c) => c.sector === secId);
    /* 빈자리 채우기 — 그 섹터 키워드가 걸린 기사 중 섹터 판정이 안 된 것을 점수순으로 */
    const weak = clusters
      .filter((c) => !c.news && c.scores && (c.scores[secId] || 0) >= 1)
      .sort((x, y) => (y.scores[secId] - x.scores[secId]) || (y.score - x.score));
    const out = strict.filter(isFresh).concat(strict.filter((c) => !isFresh(c)));
    if (out.length < lim) out.push(...weak.slice(0, lim - out.length));
    return out.slice(0, lim);
  }

  /* ── 화면 그리기 ─────────────────────────────────────────────── */
  const ctx = { host: null, getItems: null, getRev: null, getAt: null, onOpen: null, ago: null, onUpdate: null };
  let state = {
    sec: 'all', fold: false, rev: '', clusters: null, at: 0, painted: false,
    sectorItems: [], secAt: 0, secBusy: false, kb: false, cacheLoaded: false,
    /* v4.12.72 · 소라 P1-1 — 마지막으로 화면에 그린 TOP10 배열(순서·건수 그대로 뉴스 캡처에 쓴다) */
    rows: [], rowsSec: 'all', rowsAt: 0, rowsIssueN: 0, rowsPoolN: 0,
  };

  function lsGet(k, d) { try { const v = root.localStorage && root.localStorage.getItem(k); return v == null ? d : v; } catch (_) { return d; } }
  function lsSet(k, v) { try { root.localStorage && root.localStorage.setItem(k, v); } catch (_) {} }

  function loadSectorCache() {
    let c = null;
    try { c = JSON.parse(lsGet(LS_SECTOR, 'null')); } catch (_) { c = null; }
    if (!c || !Array.isArray(c.items) || !c.items.length) return;
    if (Date.now() - (c.at || 0) > SEC_KEEP) return;
    state.sectorItems = c.items.filter((x) => x && x.title && x.link);
    state.secAt = c.at || 0;
  }
  function saveSectorCache() {
    try {
      root.localStorage && root.localStorage.setItem(LS_SECTOR, JSON.stringify({ at: state.secAt, items: state.sectorItems }));
    } catch (_) {}
  }

  function init(opts) {
    if (!opts) return;
    if (opts.host) ctx.host = opts.host;
    if (opts.getItems) ctx.getItems = opts.getItems;
    if (opts.getRev) ctx.getRev = opts.getRev;
    if (opts.getAt) ctx.getAt = opts.getAt;
    if (opts.onOpen) ctx.onOpen = opts.onOpen;
    if (opts.ago) ctx.ago = opts.ago;
    if (opts.onUpdate) ctx.onUpdate = opts.onUpdate;
    if (!state.cacheLoaded && typeof root.localStorage !== 'undefined') {
      state.cacheLoaded = true;
      loadSectorCache();
    }
    if (!state.kb) {
      state.sec = lsGet(LS_SEC, 'all');
      if (!SEC[state.sec]) state.sec = 'all';
      state.fold = lsGet(LS_FOLD, '0') === '1';
      state.kb = true;
    }
  }

  function poolItems() {
    const base = (ctx.getItems && ctx.getItems()) || [];
    if (!state.sectorItems.length) return base;
    const seen = new Set();
    const out = [];
    for (const it of base.concat(state.sectorItems)) {
      if (!it || !it.link || !it.title) continue;
      const k = String(it.link).split('#')[0];
      if (seen.has(k)) continue;
      seen.add(k);
      out.push(it);
    }
    return out;
  }

  /* 5분에 한 번, 뉴스 탭이 보일 때만 종목 뉴스를 모은다 */
  function pump() {
    if (state.secBusy) return;
    if (Date.now() - (state.secAt || 0) < SEC_TTL) return;
    if (typeof document !== 'undefined' && document.visibilityState !== 'visible') return;
    if (ctx.host && ctx.host.hidden) return;
    state.secBusy = true;
    Promise.all(SEC_STOCKS.map(async (code) => {
      try { return await fetchStockNews(code); } catch (_) { return []; }
    })).then((arrs) => {
      const flat = [].concat.apply([], arrs);
      if (flat.length) {
        const seen = new Set();
        state.sectorItems = flat.filter((x) => {
          const k = x.link.split('#')[0];
          if (seen.has(k)) return false;
          seen.add(k);
          return true;
        });
        state.secAt = Date.now();
        saveSectorCache();
      } else {
        state.secAt = Date.now() - SEC_TTL + 60e3;   /* 1분 뒤 한 번 더 시도 */
      }
    }).catch(() => {}).then(() => {
      state.secBusy = false;
      if (ctx.onUpdate) ctx.onUpdate();
    });
  }

  function el(tag, cls, txt) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  }
  function clockText(ms) {
    if (!ms) return '';
    const d = new Date(ms + 9 * 3600e3);
    const p = (n) => String(n).padStart(2, '0');
    return p(d.getUTCHours()) + ':' + p(d.getUTCMinutes());
  }
  /* v4.12.57 · 소라 P2-1 — 기준시각 + 60초 이상 경과 시 '⏱ N분 지연' */
  function clockFull(ms) {
    if (!ms) return '';
    const lag = Math.floor((Date.now() - ms) / 60000);
    return clockText(ms) + ' 기준' + (lag >= 1 ? ' · ⏱ ' + lag + '분 지연' : '');
  }

  function render(force) {
    const host = ctx.host || (typeof document !== 'undefined' && document.getElementById('newsRank'));
    if (!host) return;
    ctx.host = host;
    const items = poolItems();
    const rev = (state.sectorItems.length ? state.secAt : 0) + ':' + (ctx.getRev ? ctx.getRev() : items.length) + ':' + items.length;
    if (force || !state.clusters || state.rev !== rev) {
      state.clusters = buildRanking(items, Date.now());
      state.rev = rev;
      state.at = Date.now();
    }
    paint(host, items);
    pump();          /* 종목 뉴스는 5분에 한 번만 */
  }

  function paint(host, items) {
    host.textContent = '';
    const card = el('div', 'nrk-card' + (state.fold ? ' fold' : ''));

    /* 헤드 */
    const head = el('div', 'nrk-head');
    const ttl = el('div', 'nrk-ttl');
    ttl.appendChild(el('span', 'nrk-fire', '🔥'));
    ttl.appendChild(el('b', null, '지금 핫한 뉴스'));
    ttl.appendChild(el('span', 'nrk-ten', 'TOP 10'));
    /* v4.12.43 · 건수 의미 명확화 — 기사 N건을 같은 사건으로 묶은 이슈 M건(랭킹은 상위 10이슈)
       v4.12.57 · 소라 P2-1 — 핫이슈 보드의 기사 수는 뉴스 목록(48시간)보다 넓은 풀(종목 뉴스 포함)이라 범위를 명시 */
    const nIssue = state.clusters.filter((c) => c.news).length;
    const listN = (ctx.getItems && ctx.getItems() ? ctx.getItems().length : 0);
    /* v4.12.67 · P2-4 — 건수 기준을 한 줄에 명확히: 뉴스 목록 N건 + 종목 뉴스 M건 = 기사 K건 */
    const otherN = Math.max(0, (items || []).length - listN);
    const cntEl = el('span', 'nrk-cnt', '이슈 ' + nIssue + '건 · 기사 ' + (items || []).length + '건 (뉴스목록 ' + listN + '건 + 종목뉴스 ' + otherN + '건)');
    cntEl.title = '핫이슈 보드는 뉴스 목록 ' + listN + '건(48시간) + 종목별 뉴스 ' + Math.max(0, (items || []).length - listN) + '건을 합친 풀에서 묶어요 (뉴스 목록 ' + listN + '건과 집계 범위가 달라요)';
    ttl.appendChild(cntEl);
    head.appendChild(ttl);
    const when = (ctx.getAt && ctx.getAt()) || state.at;
    const ckEl = el('span', 'nrk-clock', when ? clockFull(when) : '');
    if (when) ckEl.dataset.when = String(when);
    head.appendChild(ckEl);
    const fold = el('button', 'nrk-fold', state.fold ? '펼치기 ▾' : '접기 ▴');
    fold.type = 'button';
    fold.setAttribute('aria-expanded', String(!state.fold));
    fold.addEventListener('click', () => {
      state.fold = !state.fold;
      lsSet(LS_FOLD, state.fold ? '1' : '0');
      paint(host, items);
    });
    head.appendChild(fold);
    card.appendChild(head);

    /* 섹터 칩 */
    const chips = el('div', 'nrk-chips');
    chips.setAttribute('role', 'group');
    chips.setAttribute('aria-label', '뉴스 섹터');
    for (const s of SECTORS) {
      const n = s.id === 'all'
        ? state.clusters.filter((c) => c.news).length
        : state.clusters.filter((c) => c.news && c.sector === s.id).length;
      const b = el('button', 'nrk-chip' + (state.sec === s.id ? ' on' : ''), s.icon + ' ' + s.label);
      b.type = 'button';
      b.dataset.sec = s.id;
      b.setAttribute('aria-pressed', String(state.sec === s.id));
      b.title = s.label + ' 이슈 ' + n + '건 (핫이슈 풀 기사 ' + (items || []).length + '건을 같은 사건끼리 묶은 수 · 뉴스 목록 ' + ((ctx.getItems && ctx.getItems() ? ctx.getItems().length : 0)) + '건과 범위 다름)';
      b.addEventListener('click', () => {
        if (state.sec === s.id) return;
        state.sec = s.id;
        lsSet(LS_SEC, s.id);
        paint(host, items);
      });
      chips.appendChild(b);
    }
    card.appendChild(chips);

    /* 목록 */
    const list = el('div', 'nrk-list');
    const rows = topFor(state.clusters, state.sec, TOPN);
    /* v4.12.72 · 화면에 실제로 그린 배열을 그대로 보관 — 캡처(capNewsPick)가 이걸 그대로 쓴다 */
    state.rows = rows.slice(); state.rowsSec = state.sec;
    state.rowsAt = (ctx.getAt && ctx.getAt()) || state.at || Date.now();
    state.rowsIssueN = state.clusters.filter((c) => c.news).length;
    state.rowsPoolN = (items || []).length;
    if (!rows.length) {
      list.appendChild(el('div', 'nrk-empty', items && items.length ? '이 섹터에 최근 이슈가 아직 없어요' : '뉴스를 모으는 중…'));
    }
    rows.forEach((c, i) => {
      const it = c.rep;
      const row = el('button', 'nrk-row' + (i < 3 ? ' top' + (i + 1) : ''));
      row.type = 'button';
      row.dataset.link = it.link;
      row.dataset.ts = String(it.ts || 0);
      row.appendChild(el('span', 'nrk-rk' + (i < 3 ? ' m' + (i + 1) : ''), String(i + 1)));
      const bd = el('span', 'nrk-bd');
      bd.appendChild(el('span', 'nrk-tt', it.title || '제목 없음'));
      const mt = el('span', 'nrk-mt');
      if (c.size >= 2) mt.appendChild(el('span', 'nrk-badge', '관련 보도 ' + c.size + '건'));
      if (state.sec === 'all') {
        const s = SEC[c.sector];
        if (s) mt.appendChild(el('span', 'nrk-sec', s.icon + ' ' + s.label));
      }
      mt.appendChild(el('span', 'nrk-src', it.src || ''));
      mt.appendChild(el('span', 'nrk-tm', ctx.ago ? ctx.ago(it.ts) : ''));
      bd.appendChild(mt);
      row.appendChild(bd);
      row.addEventListener('click', () => {
        if (ctx.onOpen) ctx.onOpen(it);   /* 열람 카운트는 openNewsArticle 한 곳에서만 센다 */
      });
      list.appendChild(row);
    });
    card.appendChild(list);

    card.appendChild(el('div', 'nrk-note', '같은 이슈를 다룬 기사가 많을수록·최근일수록 위로 와요 · 관련 보도 N건은 같은 사건 기사 수'));

    host.appendChild(card);
    state.painted = true;
  }

  /* 상대 시간만 갱신 — 목록을 다시 그리지 않아 스크롤이 튀지 않는다 */
  function tick() {
    const host = ctx.host;
    if (!host || !state.painted) return;
    const ck = host.querySelector('.nrk-clock[data-when]');
    if (ck) ck.textContent = clockFull(+ck.dataset.when || 0);   /* v4.12.57 · 지연 배지 갱신 */
    host.querySelectorAll('.nrk-row').forEach((row) => {
      const ts = +row.dataset.ts || 0;
      const t = row.querySelector('.nrk-tm');
      if (t && ctx.ago) t.textContent = ctx.ago(ts);
    });
  }

  /* v4.12.72 · 소라 P1-1 — 뉴스 핫이슈 캡처가 화면 TOP10 과 1:1 이 되게 마지막 렌더 배열을 돌려준다 */
  function currentRows() {
    return { rows: state.rows || [], sec: state.rowsSec || state.sec || 'all', at: state.rowsAt || state.at || 0,
      issueN: state.rowsIssueN || 0, poolN: state.rowsPoolN || 0 };
  }
  const API = {
    VERSION, TOPN, SECTORS, SEC,
    tokens, similar, sectorScores, sectorOf, hotScore, isNewsworthy, buildRanking, topFor, SUBJECT, STOP,
    init, render, tick, markView, markShare, pump, currentRows,
    _state: state,
  };
  root.MLNewsRank = API;
  if (typeof module !== 'undefined' && module.exports) module.exports = API;
})(typeof globalThis !== 'undefined' ? globalThis : this);

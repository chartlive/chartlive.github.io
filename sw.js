/* 마켓라이브 서비스워커 — 앱 셸 오프라인 캐시
 * 정책: 같은 출처 GET은 네트워크 우선(항상 최신 앱), 실패 시 캐시.
 *       아이콘·매니페스트 등 정적 자원은 캐시 우선.
 * v4.8.0: v480_widgets.js/css 를 셸에 포함, 알림 클릭(notificationclick) 시 앱 포커스.
 * v4.8.1: 자동 알림은 시스템 알림만(앱 토스트 제거) · 우측하단 맨 위로 버튼.
 * v4.8.2: AI 증시 비서 전면 개편(전종목 동적검색·Workers AI) · 기사 공유 미리보기(/s) · 뒤로가기 2회 가드 수정.
 * v4.8.3: 📰 마켓라이브 데일리 시황 리포트(장전·장마감) — v483_report.js/css 셸 포함 · 속보 필터 · 설치 안내 개선.
 * v4.8.4: 📰 데일리 리포트 전면 보강 — 야간선물(CM)·미국 선물(NQ=F·ES=F·YM=F)·주요주 시간외·뉴스 요약 12~15건·AI 2~3문단·카드 전체 문단 렌더링.
 * v4.8.5: 📰 국장 4타임 + 미장 4타임(총 8타임) 리포트 — 뉴욕 시계 기반 서머타임 자동, 타임 전환 바, 상단 지표 실시간 연동(/report/live).
 * v4.8.6: 🔥 섹터별 핫뉴스 랭킹(v486_news_rank.js/css) — 규칙 기반 화제도·이슈 클러스터링(AI 뉴런 0), 섹터 칩 7개, 관련 보도 N건 배지.
 * v4.8.7: 📱 캡처 이미지 세로모드 리디자인 — W420·2.5배(1050px)·최소 4:5 세로 카드, 차트 시세 요약 2×2·1열 카드 리스트·2줄 일정·줄 수 자동 뉴스, 미리보기 60vh.
 * v4.8.8: 📰 실시간 뉴스 브리핑 카드형 개편 + 영문 제목 한글 번역 + 비금융 기사 필터 ·
 *         앱 핵심 파일 Network-First(HTTP 캐시도 no-cache 재검증) · skipWaiting/clients.claim 즉시 반영 ·
 *         캡처 저장(dataURL·꾹 눌러 저장·인앱 공유 시트) 보강.
 * v4.8.9: 🔥 뉴스 캡처 TOP 랭킹 카드 — 필터별 제목(증시 핫뉴스 TOP 7 등)·선별 기준 부제·요약 칩 바,
 *         1~3위 위계 뱃지(1위 핫 오렌지·2·3위 시안블루)·🔥 N건 보도/⚡ 속보 이슈 배지, 번역 표기 정리.
 * v4.8.10: 🖼️ 시황 리포트 카드 고화질 분할 공유 — 1/N 요약·전략 + 2/N~ 상세 표·일정(장당 1080×1920px 이내),
 *          미리보기 모달 다중 장 표시(총 N장·고화질) · 모든 장 한 번에 공유/순차 저장 · 기존 단일 캡처 호환.
 * v4.8.11: 🖼️ 시황 리포트 카드 단 1장 고화질 2단 대시보드(1440×1900px 이하) — 헤더·핵심 지표 4×2·
 *          좌우 2단(요약/국내 증시·수급/미 증시·선물 · 반도체·시간외/환율·금리·코인/일정·헤드라인)·전략·푸터,
 *          단일 PNG 모달(1440×… · 1장 고화질) · 1장 바로 공유.
 * v4.8.12: ✨ 확정 골드 심볼마크를 앱 아이콘·파비콘으로 교체(512·192·180 apple-touch·maskable·64 파비콘) —
 *          정적 셸 목록에 파비콘·마스커블 추가, 캐시 ml-v4.8.12 로 즉시 갱신.
 * v4.8.13: 🖼️ 확정 2번 큰 글씨 OG 배너(1200×630) — 공유 미리보기를 아이콘에서 배너로 교체
 *          (og:image·twitter:image summary_large_image), 정적 셸 목록에 og-banner.png 추가, 캐시 ml-v4.8.13.
 * v4.8.14: ✨ 최종 확정 4번 VIP 배너(1200×630 · 골드 버튼 "실시간 증시 한눈에 보기")로 og-banner.png 교체,
 *          전 ?v= 쿼리 4.8.14 · 캐시 ml-v4.8.14 즉시 갱신(워커 SHARE_FALLBACK_IMG 도 같은 배너).
 * v4.8.15: 🔍 검색엔진 등록(SEO) — robots.txt·sitemap.xml 신규, description·keywords·JSON-LD(WebSite+WebApplication),
 *          구글 서치콘솔·네이버 서치어드바이저 소유 확인 메타태그, 전 ?v= 쿼리 4.8.15 · 캐시 ml-v4.8.15.
 * v4.8.16: 📈 선물 장중 실시간 꺾은선(5분 KV 누적) · 조용한 방문자 집계(/visit) · 고검색 SEO 보강 —
 *          전 ?v= 쿼리 4.8.16 · 캐시 ml-v4.8.16.
 * v4.8.17: 🔍 네이버 서치어드바이저 소유 확인 메타태그(naver-site-verification) 추가 —
 *          전 ?v= 쿼리 4.8.17 · 캐시 ml-v4.8.17.
 * v4.8.18: 📊 시황 리포트 '투자자별 수급' 표에 코스피200 선물(FUT) 행 추가 —
 *          워커 리포트 팩트·AI 프롬프트·결정형 문단 + 4열 표 파서(선물)·공유 카드 3행까지,
 *          전 ?v= 쿼리 4.8.18 · 캐시 ml-v4.8.18.
 * v4.8.19: ✨ 상단 헤더 로고(.brand)를 구 파란 SVG → 확정 다크&골드 심볼마크(ml_mark_7) 벡터로 교체 —
 *          앱 아이콘·manifest·파비콘·apple-touch 링크에 ?v=4.8.19 캐시 버스터, manifest name 최신화,
 *          OG 배너 og-banner.png를 좌우 안전 여백 확대본(ml_og_vip13_4)으로 교체 — 전 ?v= 쿼리 4.8.19 · 캐시 ml-v4.8.19.
 * v4.8.20: 🧩 시장 심리(공포·탐욕·VIX)를 설정(도구) 탭 → 홈으로 이동 · 하단 탭바 6칸(홈·시장·캘린더·뉴스·기타·설정),
 *          '도구' 탭 이름을 '설정'으로 바꾸고 언어·알림·표시·갱신·관심종목·탭순서·설치·출처·안내 순으로 재정렬,
 *          잡다한 부가 기능(계산기·60초 단타 챌린지·경제 일정·포트폴리오·공유 문구)은 새 '기타' 탭으로 분리,
 *          og:image·twitter:image·워커 SHARE_FALLBACK_IMG 에 ?v=4820 캐시 버스터 — 전 ?v= 쿼리 4.8.20 · 캐시 ml-v4.8.20.
 * v4.8.21: 🪙 코인 업비트 단독 통일(빗썸 폴백·cb: 종목·거래소 필터 제거) · 기준가/등락률 널뛰기 수정 —
 *          WS가 살아 있으면(wsHealthy) REST는 state.quotes 를 덮어쓰지 않고 USD만 갱신, applyWsTicker는
 *          prev_closing_price 누락·0 메시지를 무시(기존 기준가 보존), 업비트 429는 지수 백오프로 재시도하며
 *          기존 캐시 시세 유지 — 전 ?v= 쿼리 4.8.21 · 캐시 ml-v4.8.21.
 * v4.8.22: 📈 매매동향·선물 장 마감 확정치 끝까지 반영 — 워커 장 마감 확정 구간(코스피·코스닥 15:30~18:10 ·
 *          선물 15:45~17:30)에 스냅샷 마지막 점을 15:30/15:45 확정치로 갱신(값 변경 시에만·60초 간격 KV 쓰기),
 *          매 5분 크론도 15:30~16:10 확정치를 보강 · 화면은 장 마감 뒤 상단 3칸·꺾은선 끝점을 확정치와 맞추고
 *          라벨을 `15:30 장마감` / `15:45 장마감` 으로 표기 — 전 ?v= 쿼리 4.8.22 · 캐시 ml-v4.8.22.
 * v4.8.23: 🌙 선물 주간/야간/해외 탭 — 야간선물(18:00~06:00) 5분 가격·미결제(ΔOI) 수급 4국면 ·
 *          해외선물 CFTC 공식 COT(나스닥100·S&P500·비트코인 최근 12주) · 선물 가격 차트 주간/야간/전체 세션 토글 ·
 *          알림 허용 버튼 결과 토스트(granted/denied/unsupported) · 앱 아이콘 테두리 제거·확대 — 전 ?v= 쿼리 4.8.23 · 캐시 ml-v4.8.23.
 * v4.8.24: ✂️ 기사 공유 문구에서 홍보 한 줄 제거 — `📰 제목` + 짧은 링크 2줄만 공유 · 전 ?v= 쿼리 4.8.24 · 캐시 ml-v4.8.24.
 * v4.8.25: 🔔 앱 토스트(.toast) z-index 80 → 220 — 알림 설정 모달(.w480-modal-wrap 120) 등 모든 모달 위에 표시 · 전 ?v= 쿼리 4.8.25 · 캐시 ml-v4.8.25.
 * v4.8.26: 🔥 급등·거래대금 `더보기 (100위까지 보기)` → 전체/코스피/코스닥 × 급등률/거래대금 × 종목 검색 1~100위 모달
 *          (종목 클릭 시 상세 차트) · 📱 manifest background/theme #0D111A 통일(아이콘 풀블리드 배경과 일치 · 흰 테두리 방지) ·
 *          🔗 기사 공유 og:image — 단축링크에 사진이 비어 있어도 원문 og:image(기사 사진) 우선, 둘 다 없을 때만 og-banner ·
 *          🔔 알림 안내 카드(화면 켜진 동안 실시간 · 브라우저 알림 꺼져도 상단 배너·진동) + 차단/미지원 3단계 해결 안내 +
 *          모달 위 최상단(z-index 230) 인앱 알림 배너·진동 — 전 ?v= 쿼리 4.8.26 · 캐시 ml-v4.8.26.
 * v4.8.27: 🧺 국내 ETF 탭 — 워커 /etf/kr(네이버 금융 ETF 전체 ~1,200종 · 20초 KV 캐시 · 시총순/거래대금/상승률/하락률 ·
 *          국내지수/업종·테마/파생·레버/해외/채권 · 이름·코드 검색 · limit 60) + NAV·3개월 · 거래대금·시총 행,
 *          클릭 시 기존 상세 차트 시트(분봉~년봉 · AI 분석 · 캡처 · ⭐ 즐겨찾기) — 전 ?v= 쿼리 4.8.27 · 캐시 ml-v4.8.27.
 * v4.8.28: 🎡 종토방·개미 놀이터·AI 24시간 백업 —
 *          [N] 종토방 버튼(상세 시트 상단 ☆ 왼쪽 · 국내 주식·ETF + 미국 주요 종목) · 📷 캡처 버튼을 차트 첫 줄 오른쪽 끝으로 이동 ·
 *          기타 탭 → 개미 놀이터(물타기·포트폴리오·단타게임 삭제 · 익명 광장 /plaza/* · 뇌동매매 브레이크 · 사주 투자운) ·
 *          워커 AI 비서 Workers AI 4006 시 무료 Gemini(GEMINI_KEY) 자동 폴백 — 전 ?v= 쿼리 4.8.28 · 캐시 ml-v4.8.28.
 * v4.8.29: 🏢 주식 탭 국장·미장 개편(워커 /stocks/kr · 시총/거래대금/상승/하락 · 섹터 · 검색 · 미국주식 59종 추가) ·
 *          📅 캘린더 월간 달력 그리드(날짜 클릭 → 그날 일정 · ◀ ▶ 월 이동 · 오늘) · 넥스트레이드 08:00~20:05 분봉 ·
 *          ⚙️ 설정 글씨 크기(작게/보통/크게/아주 크게 · ml.fontScale) · 하단 탭 '개미놀이터' · 기타 탭 중복 일정 카드 제거
 *          — 전 ?v= 쿼리 4.8.29 · 캐시 ml-v4.8.29.
 * v4.8.30: 🎡 개미 놀이터 — 익명 광장 4감정 독립 복수 토글(👍·😂·😭·🔥 각각 켜고 끄기) · 🛡️ 관리자 모드(PIN 검증→서명 토큰 · 글 삭제 · 공지 고정) ·
 *          🔮 사주 풀이 문단(일간 기질·오늘 십신·매매 전략) 화면+운세 카드 반영 · 🔄 사주 초기화 버튼 ·
 *          📈 NXT 분봉 마지막 봉 20:00 마감 시각 보정 + 실제 NXT 마감 확정가 일치 — 전 ?v= 쿼리 4.8.30 · 캐시 ml-v4.8.30.
 * v4.8.31: ↩️ 뒤로가기 가드 재작성 — 크로미움 History Manipulation Intervention 대응(pushState 는 실제 사용자 제스처 핸들러 안에서만 · popstate 뒤 재장착 금지 —
 *          한 번에 앱 종료되던 원인 제거) · popstate 시 최상단 모달만 닫기 / 다른 탭이면 홈으로 / 홈이면 2회 안내 토스트 ·
 *          스크롤 시 뜨던 ↑ 맨 위로 플로팅 버튼(#scrollTopBtn) 제거 — 전 ?v= 쿼리 4.8.31 · 캐시 ml-v4.8.31.
 * v4.8.32: ↩️ v4.8.31a 에서 잘못 지운 우측 하단 ↑ 맨 위로 플로팅 버튼(#scrollTopBtn · .scrolltop · @keyframes scrolltopIn ·
 *          bindScrollTop/updateScrollTop/overlayOpen) 원상복구(스크롤 y>240 · 모달 열림 시 숨김 · 클릭 시 smooth 맨 위로).
 *          v4.8.31a 뒤로가기 가드 재작성은 그대로 유지 — 전 ?v= 쿼리 4.8.32 · 캐시 ml-v4.8.32.
 * v4.8.33: 📜 내부 스크롤 컨테이너 방식 — 삼성 인터넷이 하단 가운데에 띄우는 '맨 위로 가기(⌅)' 버튼 방지.
 *          html·body 바깥 스크롤 잠금(height:100% · overflow:hidden · overscroll-behavior-y:none) · body 세로 flex ·
 *          #main 만 flex:1·min-height:0·overflow-y:auto 로 스크롤 · 헤더(.hdr) 고정 · 탭바(.tabbar) fixed ·
 *          .sec/.searchwrap/.news-head sticky top:0 · window.scrollY/scrollTo/scrollBy → #main 컨테이너 기준
 *          (appScrollTop/appScrollTo/appScrollBy · 탭 전환 시 scrollTop=0 · #scrollTopBtn 표시·클릭도 컨테이너 기준)
 *          — 전 ?v= 쿼리 4.8.33 · 캐시 ml-v4.8.33.
 * v4.9.0: 💻 PC(>=1024px) 와이드 대시보드 — 상단 가로 내비게이션(#pcNav·하단 탭바 숨김) · 최대 1440px 중앙 정렬 ·
 *          홈 2~3단 대시보드(시황 리포트|AI 비서 → 글로벌 마켓|시장 심리 → 매매동향|관심종목 → 일정|속보 → 하단 위젯 3열) ·
 *          시장 2열 고밀도 그리드 + 종목 클릭 시 우측 도킹 마스터-디테일(>=1280px · 좌 목록/우 차트·수급) · 상세 시트 2단 ·
 *          캘린더 좌 월간달력+우 일정 · 뉴스 좌 핫뉴스 TOP+우 2열 카드 · 개미놀이터·설정 2단 ·
 *          📊 매매동향 툴팁 헤더 `단위: 억원` 우측 정렬 · Y축 금액 눈금 + 가로 점선 가이드라인(봉·꺾은선·누적 공용)
 *          — 전 ?v= 쿼리 4.9.0 · 캐시 ml-v4.9.0.
 * v4.9.2: 🗺️ 미장 시총별 섹터 히트맵(Finviz 스타일 Squarified Treemap) — S&P500·나스닥 대표 44종·6섹터,
 *          타일 면적 = 시가총액(CNBC 실시간 mktcap) · 색 = 등락률(미국식 초록↑/빨강↓ ↔ 한국식 빨강↑/파랑↓ 토글) ·
 *          글자 크기 면적 비례 자동 스케일 · 타일 클릭 → 상세 차트(openSheet) · 홈 글로벌 마켓·주식(미장) 상단 열기 버튼 ·
 *          BRK.B 추가 — 전 ?v= 쿼리 4.9.2 · 캐시 ml-v4.9.2.
 * v4.9.3: 📷 새창·모달 캡처 버튼 — 🗺️ 미장 히트맵(#heatModal 1440×1020 가로형 2160×1530 PNG · 6섹터 44종 ·
 *          미국식/한국식 색상 테마 그대로) + 💾 D램 현물가(#dramModal 추이 차트·같은 섹션 시세) +
 *          📅 경제지표(#calModal 이전/예상/실제·시장 영향) + 📰 기사(#artModal 헤더 📷 → 기사 카드) —
 *          각 모달 헤더 ✕ 왼쪽 📷 → openCapModal() 공유·복사·저장 — 전 ?v= 쿼리 4.9.3 · 캐시 ml-v4.9.3.
 * v4.9.4: 🧹 잔여 문구 정리 + 버전업 — index.html 메타·시맨틱 요약·개미놀이터 머리말, app.js 투자 유의 안내,
 *          i18n 사전의 익명 광장 정적 카피 → ⛪ 기도예배당(기도예배당 · 뇌동매매 브레이크 · 사주 투자운) —
 *          전 ?v= 쿼리 4.9.4 · 캐시 ml-v4.9.4.
 * v4.9.5: 🌙 주말·야간 해외 참고가(추정) — 홈(글로벌 마켓 위)·🏢 주식 > 🇰🇷 국장 상단 카드,
 *          Gate·OKX·KuCoin 24시간 무기한 선물가 × 원/달러 환산(워커 /kr/overseas-ref) · '추정치 · KRX 공식 시세 아님' 배지 ·
 *          주말·야간 펼침 강조 / 정규장 접힘 보조 · 📷 1080px 다크&골드 캡처 카드 · ☸️🖥️🌉 4대 성지 메타버스 · 리얼 아멘 —
 *          전 ?v= 쿼리 4.9.5 · 캐시 ml-v4.9.5.
 * v4.9.6: ☸️ 법당·🌉 한강 Three.js 3D 전환(예배당 buildRig 공용화 · 108배 3D 절 모션 · 3D 불상·연등·물결·전광판·천사·동자승)
 *          + 고퀄리티 Web Audio 효과음 엔진(컨볼버 리버브·배음·밴드패스·엔벨로프) + 👨 남자/👩 여자 캐릭터 선택 —
 *          전 ?v= 쿼리 4.9.6 · 캐시 ml-v4.9.6.
 * v4.9.7: 🤪 찐 개미 말투·이상한 닉네임 전면 개편 — 기도 시드 90종(분노·엉뚱·현타·절박 · AI 티 제거) + 이상한 닉네임 풀 ·
 *          예배당·법당·한강 NPC 이름·날것 말풍선(트레이딩룸 액션 말풍선 포함) — 전 ?v= 쿼리 4.9.7 · 캐시 ml-v4.9.7.
 * v4.9.8: 💥 코인글래스 스타일 청산 히트맵 — 워커 /crypto/liq-heatmap (OKX·Gate·Bitget·Coinbase 캔들 · 96구간 매트릭스 · Edge Cache) +
 *          보라→청록→라임→형광노랑 컬러맵 위 캔들스틱 · 컬러바 · 가격/시간 축 · 호버 크로스헤어 툴팁 · 기간(24h/3d/7d) — 전 ?v= 쿼리 4.9.8 · 캐시 ml-v4.9.8.
 * v4.9.8a: 🙏 기도 목록 공용 문구 종교 중립화 — '아멘 · 함께 기도' → '함께 기도'(ko/en/zh/ja) · 토스트·투자 유의 문구의 아멘 제거,
 *          v480_widgets.js·app.js·i18n-data.js ?v= 4.9.8a · 캐시 ml-v4.9.8a.
 * v4.9.8b: 🕯️ 기도 목록 십자가 중립화 — 카드 상단 배지 '✝ AMEN' → '🕯️ PRAY' · 전광판·닉네임 앞 '✝' → '🕯️',
 *          v480_widgets.js ?v= 4.9.8b · 캐시 ml-v4.9.8b.
 * v4.9.9: 🌙 주말·야간 해외 추정가 40종 대확장 — 카테고리 칩(전체·국내·지수·ETF·원자재·미장·환율) ·
 *          워커 /kr/overseas-ref · /kr/overseas-candles 전 종목(지수·원자재·환율·미국 인기주) · 캡처 카드 카테고리 —
 *          전 ?v= 쿼리 4.9.9 · 캐시 ml-v4.9.9.
 * v4.9.9a: 🔌 OKX 브라우저 직결(해외 추정가 시세·캔들 1순위, 실패 시 워커 폴백 · 출처 표기 OKX/Gate) ·
 *          📲 홈 상단 앱 설치 배너(네이티브 설치창·10초 가이드 모달·7일 닫기 쿨다운) ·
 *          🔔 알림 권한 요청 콜백·Promise 호환+3초 타임아웃 · 문구 '허용 전 (버튼을 눌러 켜세요)' —
 *          전 ?v= 쿼리 4.9.9a · 캐시 ml-v4.9.9a.
 * v4.9.9b: 📲 홈 상단 앱 설치 배너 상시 노출(설치된 PWA standalone 에서도 표시 · ✕ 7일 쿨다운만 숨김) ·
 *          설치 안내 모달 — 미니 애니메이션 플레이어(폰 목업 3단계 자동 반복·펄스 링+탭 포인터·진행바·⏸/▶·1·2·3 이동) ·
 *          standalone '이미 설치되어 실행 중' 배지 · 인앱(카톡·네이버 등) 경고 배너 · UA 기본 탭 자동 선택 · 4개국어 —
 *          전 ?v= 쿼리 4.9.9b · 캐시 ml-v4.9.9b.
 * v4.9.9c: 💬 설치 안내 모달에 카톡 전용 탭(3단계 미니 장면 — 하단 ⋮ → [다른 브라우저로 열기] → 열린 브라우저 [홈 화면에 추가 / 앱 설치]) ·
 *          KAKAOTALK UA 기본 탭 카톡 자동 선택 · 탭 4종 · 상단 ✕ 버튼과 초록/주황 배지 겹침 수정 · 4개국어 —
 *          전 ?v= 쿼리 4.9.9c · 캐시 ml-v4.9.9c.
 * v4.9.9d: 📊 매매동향 막대 그래프 수치 라벨 — 1,000 = 1K(1.5K · 0.5K · -1.2K), |v|<50 생략 ·
 *          막대 위(양수)/아래(음수) 4px · 주체 색 · 좁은 칸은 큰 값부터 겹침 회피(자동 건너뜀) · 억원 막대만(꺾은선·종목·CFTC 제외) —
 *          전 ?v= 쿼리 4.9.9d · 캐시 ml-v4.9.9d.
 * v4.9.9e: 🧹 시장 탭 구버전 #installBar(파란 앱 설치 줄) 제거 — index.html·app.js·styles.css 참조 정리 ·
 *          홈 상단 5초 설치 배너(#hInstWrap)와 설정 탭 설치 카드(#installCard/#installBtn)는 그대로 —
 *          전 ?v= 쿼리 4.9.9e · 캐시 ml-v4.9.9e.
 * v4.9.9g: 🌙 코스피200·코스닥150 선물 야간장 마감가 반영 — 주말·장외(06:00~08:45)엔 직전 야간장 마감가(791.60,
 *          등락 기준 직전 주간장 마감 782.55) · 국채·달러선물은 주간장 마감 유지 · 세션 배지(야간 마감/주간 마감),
 *          /kis/futures 스파크라인(5분봉 32점) · 해외 추정가 캡처 카드 스파크라인 —
 *          전 ?v= 쿼리 4.9.9g · 캐시 ml-v4.9.9g.
 * v4.9.9h: 🌙 해외 추정가 화면 타일 미니 스파크라인(가격 아래 24~26px · 그라데이션+끝점 도트 · OKX 직결/Gate 폴백 ·
 *          동시 4개 · 5분 메모리 캐시) · 항셍 선물(hsif) 참고 스파크라인 — 워커 /kis/hkfront 가 Yahoo ^HSI
 *          1시간봉 5일(최근 32점)을 실어 준다(가격·등락률은 KIS 22,055 유지) —
 *          전 ?v= 쿼리 4.9.9h · 캐시 ml-v4.9.9h.
 * v4.9.9i: 💥 청산 히트맵 ❓ 보는 법 리뉴얼 — 미니 예시 그림에 시간축(과거 → 현재) 추가 · 뚫리면 꺼짐(노랑 띠→
 *          점선 꺼짐 띠) · 현재가 위 두꺼운 숏 대기 띠 / 아래 얇은 띠 · 설명을 색깔·가로축·실전 팁 3줄로 —
 *          전 ?v= 쿼리 4.9.9i · 캐시 ml-v4.9.9i.
 * v4.9.9j: 💥 청산 히트맵 ❓ 보는 법 2동그라미 심플판 — 예시 그림(320×140) 위 점선 동그라미 2개
 *          (① 왼쪽 밝은 띠 = 옛날 물량(청산됨) · ② 맨 오른쪽 밝은 띠 = 지금 남은 물량) ·
 *          꺼짐/대기·③ 라벨·색깔/가로축/실전 팁 긴 문구 정리 · 2줄 설명 + 주의문 — 4개국어 ·
 *          전 ?v= 쿼리 4.9.9j · 캐시 ml-v4.9.9j.
 * v4.9.9k: 🏷️ 🌙 해외 추정가 종목별 변동 기준 표기 — 타일·캡처 카드 행·상세 시트에 작은 기준 배지(종가 / 09시 / 24h) ·
 *          카드 부제 기준 범례(종가=직전 종가 · 09시=오늘 09시 · 24h=24시간 전) · 상세 시트 정확한 기준 문구 ·
 *          OKX 직결 갱신 때 basis(close/utc0/24h) 정확히 유지(2X ETF 등 국내 종가 없는 종목은 utc0/24h) · 4개국어 —
 *          전 ?v= 쿼리 4.9.9k · 캐시 ml-v4.9.9k.
 * v4.9.9m: 💥 '거래소 종합 청산맵' — OKX·Gate·Bitget 무기한 선물 캔들 거래대금을 시간 버킷별로 합산한 종합 모델
 *          + Binance·Bybit·OKX·Bitget 실강제청산(liquidation.lol) 보정 · 카드/캡처 제목 '거래소 종합 청산맵' ·
 *          거래소 이름은 ❓ 보는 법 안 '📊 데이터 출처' 한 줄에만(모델·실청산) · 4개국어 —
 *          전 ?v= 쿼리 4.9.9m · 캐시 ml-v4.9.9m.
 * v4.9.9n: ❓ 초보자용 도움말 팝오버 — 주요 지표·기능 제목 옆 작은 동그라미 ?(.ml-help-btn) + 공용 바텀시트(#mlHelpPop,
 *          초보자 눈높이 ① 한 줄 뜻 ② 오르면/내리면? ③ 실전 팁 · 바깥 탭·✕·ESC 닫기) · 4개국어(ko/en/zh/ja) ·
 *          공포·탐욕 · VIX · 투자자 매매동향 · 선물 야간/주간 마감 · 해외 추정가 · 미장 히트맵 · D램 현물가 ·
 *          김치프리미엄 · OKX 롱숏비율·OI · 거래소 종합 청산맵(모델/실청산 데이터 출처 동적) · 채권(국채 금리) —
 *          청산맵 '보는 법' 버튼 ❓ 제거(데이터 출처는 제목 옆 ? 팝오버로 이동) ·
 *          전 ?v= 쿼리 4.9.9n · 캐시 ml-v4.9.9n.
 * v4.9.9o: ✋ 청산 히트맵 십자가 드래그 중 페이지 스크롤 잠금 — 캔버스 touch-action:none +
 *          pointerdown/pointermove·touchstart/touchmove preventDefault·stopPropagation(스크롤·Pull-to-Refresh·탭 좌우 스와이프 차단) ·
 *          setPointerCapture/releasePointerCapture 안전 해제 · 히트맵 바깥 영역은 기존처럼 위아래 스크롤 —
 *          전 ?v= 쿼리 4.9.9o · 캐시 ml-v4.9.9o.
 * v4.9.9p: 🔍 거래소 종합 청산맵 분봉·확대축소 — 워커 /crypto/liq-heatmap 에 5m(5분×96=8시간)·15m(15분×96=24시간)·1h(1H×96=4일)
 *          워커 v1.9.11 · 타임프레임 칩 9종(5분·15분·1시간·24시간·3일·1주·일봉·주봉·월봉 · 모바일 가로 스크롤) ·
 *          가로 시간축 확대·축소 1×~4× — ＋/－/↺/←/→ 버튼 · 핀치 줌 · 마우스 휠 · 더블탭/더블클릭 1× 리셋 ·
 *          확대 시 한 손가락 가로 드래그/두 손가락 이동으로 팬 · 보이는 가격대로 Y축 재스케일 · 캔들·히트맵·툴팁 정렬 ·
 *          캡처 카드에 선택 기간·배율 반영 · 십자가 드래그 스크롤 잠금 유지 —
 *          전 ?v= 쿼리 4.9.9p · 캐시 ml-v4.9.9p.
 * v4.9.9q: 🤪 기도매매 전광판·익명 광장 새로고침 ↻ 피드백 — 클릭 시 0.6초 회전(.spinning) + '새로 불러왔어요' 토스트(실패 시 '불러오지 못했어요' · 4개국어) ·
 *          워커 v1.9.12 · PRAYER_SEED_VER v499q — 날것 닉네임(숫자·영문 막침·자모·일상 단어) 60%↑ · 일상 잡담·아무 말 글 50% 가까이 섞은 시드 풀(150닉·200글) ·
 *          4대 성지 NPC 닉네임·말풍선에 날것·일상 감성 반영 ·
 *          🖥️ 트레이딩룸 6모니터 실시간 시세 — 4초마다 자동 갱신(네이버 지수·종목 · CNBC 나스닥100·환율 · 업비트 실시간/공개 API · 김프) ·
 *          미니 차트 라이브 꼬리 · LIVE · HH:MM:SS 갱신 시각 표시 ·
 *          전 ?v= 쿼리 4.9.9q · 캐시 ml-v4.9.9q.
 * v4.10.0: 🏰 3D 초호화 펜트하우스 트레이딩룸 — 기존 2D 트레이딩룸 캔버스를 Three.js 3D 디오라마로 전면 교체(예배당·법당·한강·트레이딩룸 4대 성지 모두 3D 완성) ·
 *          밤(한강 야경 네온)↔낮(화이트&골드 노을) 전환(localStorage) · 양면 통유리 + 한강·남산타워·스카이라인 백드롭 ·
 *          6모니터 L자 커브드 데스크(실시간 시세 CanvasTexture 6장 · 4초 갱신 유지) · 킹사이즈 침대(LED 언더글로우·협탁 무드등) ·
 *          L자 소파·러그·거실 테이블·대형 벽걸이 TV(주식/코인/OFF 채널) · 미니바 아일랜드(에스프레소 머신·컵라면 선반·미니 냉장고·스툴 2) ·
 *          남/녀 치비 3D 아바타(목 헤드셋·흰 스니커즈·큰 눈 깜빡임) · 바닥 탭/구역 버튼으로 A* 경로 걸어 이동 ·
 *          책상(풀매수·손절·라면·커피·일어나기) · 침대(눕기+Zzz+디밍) · 소파·TV · 미니바(컵라면·에스프레소·맥주) · 창가 뷰 ·
 *          WebGL 불가 시 기존 2D 폴백 유지 · LIVE · HH:MM:SS 배지 유지 · 전 ?v= 쿼리 4.10.0 · 캐시 ml-v4.10.0.
 */
const VERSION = 'ml-v4.10.1';
const SHELL = [
  './',
  './index.html',
  './styles.css',
  './app.js',
  './v480_widgets.js',
  './v480_widgets.css',
  './v483_report.js',
  './v483_report.css',
  './v486_news_rank.js',
  './v486_news_rank.css',
  './data/calendar.json',
  './i18n.js',
  './i18n-data.js',
  './manifest.webmanifest',
  './og-banner.png',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-64.png',
  './icons/icon-maskable-512.png',
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(VERSION)
      /* v4.8.8 · 셸을 받을 때도 HTTP 캐시가 아니라 서버에서 새로 받는다 */
      .then((c) => Promise.all(SHELL.map((u) => c.add(new Request(u, { cache: 'reload' })).catch(() => {}))))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())      /* 새 워커가 열린 창을 바로 장악 */
      .then(() => self.clients.matchAll({ type: 'window' }).then((cs) => cs.forEach((c) => {
        try { c.postMessage({ type: 'SW_ACTIVATED', version: VERSION }); } catch (_) {}
      })))
  );
});

/* 앱이 새 워커를 바로 활성화하고 싶을 때 보내는 신호 */
self.addEventListener('message', (e) => {
  if (e.data && e.data.type === 'SKIP_WAITING') { try { self.skipWaiting(); } catch (_) {} }
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;      // 외부 시세 API는 건드리지 않음

  const isStatic = /\.(png|jpg|jpeg|svg|webp|ico|woff2?)$/i.test(url.pathname);
  if (isStatic) {
    e.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => caches.match('./icons/icon-192.png')))
    );
    return;
  }

  /* v4.8.8 · index.html·app.js·styles.css·위젯/리포트/랭킹 스크립트·data/calendar.json 등
     앱 핵심 파일은 모두 Network-First — no-cache 로 서버에 재검증해 새 배포를 즉시 받는다.
     네트워크가 실패할 때만 캐시로 떨어진다. */
  e.respondWith(
    fetch(req, { cache: 'no-cache' })
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(VERSION).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() => caches.match(req).then((hit) => hit || (req.mode === 'navigate' ? caches.match('./index.html') : undefined)))
  );
});

/* v4.8.0 · 알림(사이드카·거시 속보·목표가·경제지표·장마감)을 누르면 앱으로 돌아온다.
   앱이 이미 열려 있으면 그 창을 포커스하고, 없으면 새로 연다. */
self.addEventListener('notificationclick', (e) => {
  const n = e.notification || {};
  const data = (n.data && typeof n.data === 'object') ? n.data : {};
  try { n.close(); } catch (_) {}
  const target = data.url || './?nav=home';
  e.waitUntil((async () => {
    const all = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    for (const c of all) {
      try {
        if ('focus' in c) {
          await c.focus();
          if (c.navigate && new URL(c.url).search !== new URL(target, self.location.origin).search) {
            try { await c.navigate(target); } catch (_) {}
          }
          return;
        }
      } catch (_) {}
    }
    if (self.clients.openWindow) await self.clients.openWindow(target);
  })());
});

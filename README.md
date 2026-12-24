# 마켓라이브 · 실시간 시세

인베스팅닷컴 모바일 앱 스타일의 **실시간 금융 시세 앱**입니다.
**지수·선물 42종·국내/미국 주식·국내 상장 ETF 전체(약 1,200종)·원자재·환율·채권**에 더해 **업비트 원화마켓 전체 코인(307)** 을 한 화면에서 보고, 종목을 검색해 분봉부터 년봉까지 상세 차트를 열 수 있습니다.
서버 없이 브라우저에서 공개 API를 직접 호출하며, **홈 화면에 추가하면 standalone 앱**으로 실행됩니다.

- 라이브: **https://marketlive.kr/** (공식 도메인 · GitHub Pages 저장소 `chartlive/chartlive.github.io`)
  - 2026-12-20 이전: `https://dannyyoon7.github.io/market-live/` → `https://chartlive.github.io/` → `https://marketlive.kr/` (전 주소 301)
- 모바일 미리보기(390×844): `tests/shot.html`

![선물](screenshots/v412-futures-390x844.png)
![NXT·원화 환율](screenshots/v421-nxt-390x844.png)
![환율 중요도 정렬](screenshots/v422-fx-live-390x844.png)
![차트 세로 확대](screenshots/v422-portrait-full-stock-390x844.png)
![RSI·MACD](screenshots/v42-rsi-macd-390x844.png)
![경제 뉴스](screenshots/v42-news-390x844.png)
![캡처 — 메인 목록(1080px PNG)](screenshots/v423-cap-main.png)
![캡처 — 상세 차트(1080px PNG)](screenshots/v423-cap-chart.png)
![캡처 공유 모달](screenshots/v423-modal-390x844.png)

![v4.12.33 라이브 — 개미놀이터 미니게임 2장(오늘의 투자 명언 뽑기 · 로또 번호 뽑기) 2열 균형 · 성향 테스트 삭제](screenshots/v41233-live-arcade.png)
![v4.12.33 라이브 — 국장 장전 리포트 공유 카드 '국내 반도체 대형주' 삼성전자·SK하이닉스 '전일 마감 12.22'](screenshots/v41233-live-report-card.png)

![v4.12.34 라이브 — 홈 상단 점프 칩 바(11개 · 골드 활성) · 스파크라인(모바일 390)](screenshots/v41234-live-01-home-jump-top.png)
![v4.12.34 라이브 — 하단 탭 2줄 '모의투자 / 개미놀이터' 아이콘 밀착(모바일 390)](screenshots/v41234-live-02c-tab-extra.png)
![v4.12.34 라이브 — 급등 · 급락 · 거래대금 TOP 10 2열 1장 통합 공유 카드(1080px)](screenshots/v41234-live-03-top10-card.png)
![v4.12.34 라이브 — WTI 1분봉 ↔ 헤더 현재가 일치(같은 CNBC 분봉 기준)](screenshots/v41234-live-04-wti-sheet.png)
![v4.12.34 라이브 — 코인 청산맵 상단 무잘림(현재가까지 가격축 자동 확장)](screenshots/v41234-live-05-liqmap-top.png)

![v4.12.35 라이브 — 개미놀이터 허브(통합 모의투자 대표 버튼 + 3D 입장 버튼 · 트레이딩룸 대표 · 모바일 390)](screenshots/v41235-live-01-arcade-hub.png)
![v4.12.35 라이브 — 통합 모의투자 라이브 모달(1억 가상머니 · 주식 1× · 코인 20×)](screenshots/v41235-live-02-paper-trade.png)
![v4.12.35 라이브 — 로또 섞기 기계 몸통 멘트 슬램(네온 시안)](screenshots/v41235-live-03-lotto-mix-slam.png)
![v4.12.35 라이브 — 로또 기운 받기 기계 몸통 멘트 슬램(황금 골드)](screenshots/v41235-live-03b-lotto-aura-slam.png)
![v4.12.35 라이브 — 특급 속보 토스트(헤더 바로 아래 · 겹침 0%)](screenshots/v41235-live-04-hot-toast.png)
![v4.12.35 라이브 — 🔔 알림함(일반 거시 기사는 여기에만 조용히 저장)](screenshots/v41235-live-05-alert-inbox.png)

![v4.12.36 라이브 — 보유 종목 미니 칩 바 + 지정가 입력창(현물 삼성전자 · 롱 비트코인)](screenshots/v41236-live-01-chips-limit.png)
![v4.12.36 라이브 — 내 계좌 미체결 주문(지정매수 · 취소 버튼) + 보유 3건](screenshots/v41236-live-02-pending-acct.png)
![v4.12.36 라이브 — 개미놀이터(기도매매 전광판 카드 제거 · 통합 모의투자 · 3D 입장 · 미니게임)](screenshots/v41236-live-arcade-hub.png)
![v4.12.36 로컬 — 보유 칩 바 + 지정가 입력창(390×844)](screenshots/v41236-paper-chips-limit.png)
![v4.12.36 로컬 — 미체결 주문 · 내 계좌(390×844)](screenshots/v41236-paper-pending-acct.png)

![v4.12.37 라이브 — 홈 풀페이지(카드 간격 12px · 테두리 1px · 모서리 16px 전면 통일)](screenshots/v41237-live-home-full.png)
![v4.12.37 라이브 — 홈 상단(리포트 배너 · AI 증시비서 · 24시간 해외가 테두리 통일)](screenshots/v41237-live-home-top.png)
![v4.12.37 라이브 — 개미놀이터 허브(중복 이모지 제거 · 골드 포인트 2곳 · 미니게임 2열 정렬)](screenshots/v41237-live-arcade-hub.png)
![v4.12.37 라이브 — 통합 모의투자 보유 칩 바 가로 버전(종합 1줄 요약 + 2줄 가로 스크롤 칩)](screenshots/v41237-live-paper-holdbar.png)
![v4.12.37 로컬 — 홈 풀페이지(390×844 · 간격 12px 실측)](screenshots/v41237-local-home-full.png)
![v4.12.37 로컬 — 개미놀이터 허브(390×844)](screenshots/v41237-local-arcade-hub.png)
![v4.12.37 로컬 — 통합 모의투자 보유 칩 바 가로 버전(390×844)](screenshots/v41237-local-paper-holdbar.png)

![v4.12.39 라이브 — 통합 모의투자 '🔍 종목 검색' 버튼이 선택 종목·현재가 카드 오른쪽에(칩 바 100% 폭 · 390×844 전체화면)](screenshots/v41239-live-paper-search-btn.png)
![v4.12.38 라이브 — 설정 탭 전역 닉네임 카드(익명개미XXXX · 저장/랜덤)](screenshots/v41238-live-settings-nick.png)
![v4.12.38 라이브 — 통합 모의투자 ⛶ 전체화면 모드(100vw×100dvh · 헤더 ⛶·📷 슬림 버튼)](screenshots/v41238-live-paper-fullscreen.png)
![v4.12.38 라이브 — 📷 차트 캡처 공유 카드(Netflix, Inc. · 캔들/MA5·MA20/거래량 · 보유 손익 · 테스트개미의 모의투자 차트 캡처 · marketlive.kr)](screenshots/v41238-live-paper-chart-share.png)
![v4.12.38 라이브 — 통합 모의투자 🔍 전 종목 검색(국장 4,345종 · 초성/종목명/코드)](screenshots/v41238-live-paper-search.png)
![v4.12.38 라이브 — 섹터별 강도 → 관련주 전체 모달(등락률순/거래대금순 토글 · 종목 탭 → 차트)](screenshots/v41238-live-sector-stocks.png)
![v4.12.38 라이브 — 3D 예배당 기도 작성 시트(작성자=전역 닉네임 · 변경 버튼 · 🕯️ 기도 독 버튼)](screenshots/v41238-live-arcade.png)

![v4.12.40 라이브 — 홈 📉 공매도 상위 TOP 5 + 점프 칩 '📉 공매도' (390×844)](screenshots/v41240-live-home-short.png)
![v4.12.40 라이브 — 시장 탭 📉 공매도 상위 30 (코스피·비중 막대·거래량순/비중순)](screenshots/v41240-live-market-short.png)
![v4.12.40 라이브 — 시장 탭 🔥 수급주체별 상위 (외국인|기관 · 오늘|1주|1개월 · 기준일 라벨)](screenshots/v41240-live-market-flow-top.png)
![v4.12.40 라이브 — 종목 상세 수급 금액(억) 누적 선그래프 · 추정 평단 · 쌍끌이 + 📉 공매도 현황 (이수페타시스 007660 · 390×1850)](screenshots/v41240-live-stock-flow-short.png)

![v4.12.41 라이브 — 홈 🏭 국장·미장 섹터별 강도 [🏭 업종 78 | 🔥 테마 (264)] → ⭐ 인기 20 테마 목록 (390×2000)](screenshots/v41241-live-themes-list.png)
![v4.12.41 라이브 — 🔥 테마 검색 '원전' → 원자력발전소 해체 · 핵융합에너지 · 원자력발전 3개 (390×844)](screenshots/v41241-live-theme-search.png)
![v4.12.41 라이브 — 테마 상세 모달: 구성 종목 전체 + 현재가·등락률·거래대금 + 편입 사유 1~2줄 (원자력발전소 해체 15종목)](screenshots/v41241-live-theme-stocks.png)
![v4.12.41 라이브 — 🎅 크리스마스 산타룩 로또 MC 루나 (로또 번호 뽑기 모달 · 390×844)](screenshots/v41241-live-lotto-santa.png)
![v4.12.41 라이브 — 🖥️ PC 1280×800 상단 탭 이름 통일 '모의투자 · 개미놀이터' (1줄)](screenshots/v41241-live-pc-nav.png)
![v4.12.41 라이브 — 📉 공매도 상위 30: 게이지 절대 스케일(0~100%) · 3단 색 · 범례 · 정렬 3종(대금순 기본)](screenshots/v41241-live-short-tab.png)
![v4.12.41 라이브 — 📷 캡처 버튼 보강: 홈 공매도 TOP 5 · 공매도 상위 30 · 수급주체별 상위 · 종목 공매도 현황 · 테마 목록 · 테마/섹터 관련주 모달 → 1080px 공유 카드](screenshots/v41241-live-cap-short-tab.png)
![v4.12.41 라이브 — ⛶ 테마 관련주 모달 전체화면 (PC 1280×800)](screenshots/v41241-live-pc-fs-modal.png)

![v4.12.42 라이브 — 🎮 통합 모의투자 코인 탭 P0 복구: 레버리지 6 · 코인 칩 5 · 현재가 헤더+🔍 종목 검색 · 타임프레임 10종 · 현재가 수평 점선+배지 · 실세 업비트 (390×844)](screenshots/v41242-live-paper-coin-fixed.png)
![v4.12.42 라이브 — 타임프레임 10종(1분|5분|15분|1시간|2시간|4시간|일봉|주봉|월봉|년봉) + 현재가 수평 점선·가격축 배지 (일봉 · 390×844)](screenshots/v41242-live-paper-tf10.png)
![v4.12.42 라이브 — 십자가 드래그 → 시·고·저·종·등락률·거래량 툴팁 + 십자가 가격이 지정가 입력칸에 자동 입력 (390×844)](screenshots/v41242-live-paper-crosshair-limit.png)
![v4.12.42 라이브 — 🎅 홈 AI 증시비서 산타룩 루나 (키잉 알파구멍 수정본 · 가슴·퍼 껌뻑임 0 · 390×844)](screenshots/v41242-live-home-santa.png)
![v4.12.42 로컬 — 업비트·바이낸스·워커·WS 전부 차단(강제 429) 모의: DEMO 0 · '시세 재연결 중' 오버레이 · 가짜 손익 보호](screenshots/v41242-local-coin-reconnect.png)

## v4.12.65 🔄 트레이딩룸 정장 루나 16방향 360° 턴테이블 + 홈 지수 카드 정리(원/달러 기준 박스 제거 · 지연 배지 ≥10분 · 스파크라인 겹침 0) + 시가총액 '1,075조' 콤마 + 미장 장전 리포트 공유 카드 좌우 균형 (2026-12-24 · 워커 v1.10.15 유지 · sw ml-v4.12.65)

![v4.12.65 라이브 — 트레이딩룸 정장 루나 0° 정면(16방향 아틀라스 프레임 0 · UV 0, 0.75 · 몸 높이 2.56 · 힐 바닥 y=0) (390×844)](screenshots/v41265-live-luna-turn-0.png)
![v4.12.65 라이브 — 정장 루나 90° 좌측면 프로필(프레임 4 · UV 0, 0.5) — 카메라를 돌리면 실사 사진처럼 16방향으로 돈다](screenshots/v41265-live-luna-turn-90.png)
![v4.12.65 라이브 — 정장 루나 180° 뒷모습(프레임 8 · UV 0, 0.25)](screenshots/v41265-live-luna-turn-180.png)
![v4.12.65 라이브 — 정장 루나 270° 우측면(프레임 12 · UV 0, 0) — 평면 빌보드는 카메라 쪽을 향하고 프레임만 camAz−L.dir 로 고른다](screenshots/v41265-live-luna-turn-270.png)
![v4.12.65 라이브 — 산타 기본값 회귀: 12/24~25 은 기존 산타 루나(생활 루틴 소파 TV 포즈 · 16방향 suit 아님 · 빌보드 유지). 12/26 자동 정장 전환 때부터 16방향](screenshots/v41265-live-luna-santa-ok.png)
![v4.12.65 라이브 — 홈 지수 카드 정리: 3줄 '💱 원/달러 등락 기준…' 박스 0 · '⏱ 1분 지연' 배지 0 · 원/달러 스파크라인 위 겹침 0 (390×844)](screenshots/v41265-live-home-grid-clean.png)
![v4.12.65 라이브 — 원/달러 상세 노트: '💱 원/달러 등락 기준: 전일 종가 1,337.55원 대비 · 기준가 = CNBC 전일 종가(서울외국환 고시와 ±1원 차이 가능) · 12/24 23:04 기준' 한 줄로 이동](screenshots/v41265-live-fx-detail-note.png)
![v4.12.65 라이브 — 삼성전자 핵심 요약 카드: 시가총액 '1,075조 1,306억'(천 단위 콤마) · 가격 헤더 아래 1줄 하이라이트·목록 시총도 동일 (390×844)](screenshots/v41265-live-samsung-cap-comma.png)
![v4.12.65 라이브 — 12.24 (목) 미장 장전 리포트 공유 카드(1440×1936): 좌우 칼럼 끝 높이 1593 ↔ 1598(차이 5px) · 지난 '12.24 00:00 신규 주택판매' 일정 제거 · '📰 주요 헤드라인 TOP 3' 가 왼쪽 아래 공백을 메운다](screenshots/v41265-live-report-balanced.png)

- **① 실사 루나 16방향 360° 턴테이블(정장)** — `work_luna_turntable/` 산출물 **`assets/luna_turn16_ivory.webp`**(441,762 B · 1280×2560 · 4×4 아틀라스 320×640 셀 ×16방향 · 22.5° 간격 · RGBA WebP q95) + `assets/luna_turn16_ivory.json` 규격을 편입. **새 로더 0 · GLTF 0 · 번들 증가 0**(three r160 `TextureLoader` 1개 · 기존 `mats.suit` 재사용 · 메시·드로우콜 추가 0).
  - `v480_widgets.js`: `T16 = { url: 'assets/luna_turn16_ivory.webp?v=' + ASSET_V, step: Math.PI/8, planeH: 2.7307, anchorY: 0.48906 }` → `t16.repeat.set(0.25, 0.25)` · `t16.offset.set(0, 0.75)` · `PlaneGeometry(1.3654, 2.7307)` · `mesh.position.y = 1.33548` → 머리끝~힐 **2.56 world** · 힐 바닥 **y = 0**(기존 키 보정 유지) · LinearFilter·mipmap 끔·anisotropy 4 · ClampToEdge.
  - `poseLuna()` 빌보드 회전 줄 → `luna.turn16(L, camera, lunaCur.yaw, spin)`. **평면 빌보드 자체는 기존처럼 항상 카메라를 향하고(`rotation.y = billYaw + spin`), 16방향 프레임은 `camAz − L.dir`(루나가 보는 방향 · 댄스 스핀 포함) 차이로 UV offset 만 바꾼다** → `i = round((camAz − face)/22.5°) mod 16` · `offset((i%4)/4, 0.75 − ⌊i/4⌋/4)`.
    - ※ 통합 문서 원안은 `rotation.y = L.dir` 이었지만 그러면 카메라가 옆(90°/270°)일 때 평면이 엣지온이 되어 루나가 사라졌다(스모크 실측 확인) → 평면은 카메라 쪽 빌보드로 두고 프레임만 돌리는 표준 방식으로 수정. 0° 정면 · 90° 좌측면 · 180° 뒷모습 · 270° 우측면 모두 실사 사진처럼 보인다.
  - 검수용 `luna.turn16Info()`(idx·deg·UV·크기·loaded) → `lunaInfo().turn`. `disposeLunaChar` 에서 `t16.dispose()`. `sw.js` SHELL 에 `./assets/luna_turn16_ivory.webp?v=4.12.65` 추가.
  - **공존**: 산타 기간(12/1~12/25)엔 기존 산타 빌보드(`billYaw + spin`) 그대로 — **12/26 자동 정장 전환 때부터** 16방향 아틀라스 자동. 생활 포즈 4종(`luna-pose-{tv,bed,desk,window}` · `luna_routine.js`)은 그대로(정장 기간엔 루틴 양보 → 아틀라스 복귀). 미리 보기: `localStorage.setItem('ml.v480.lunaOutfit', JSON.stringify('suit'))` 후 새로고침(값은 JSON 문자열 `"suit"` — 평문 `suit` 는 JSON.parse 실패로 무시된다).
  - 검증 실측: 카메라를 루나 중심으로 0°/90°/180°/270° → 프레임 **0/4/8/12** · UV **(0,0.75)/(0,0.5)/(0,0.25)/(0,0)** · `billYawErr` 0.018~0.028 rad · `outfit suit` · sprite key `suit` · planeH 2.7307 · planeW 1.3654 · meshY 1.33548. 산타 기본값은 `outfit santa` · `turn.suit false` · 생활 루틴(tv 포즈) 유지.
- **② 홈 지수 카드 정리(사용자 지시)**
  - **3줄 `💱 원/달러 등락 기준…` 박스 제거**: 홈 '🌐 글로벌 마켓' 그리드 아래 `#hFxBasis`(index.html + `paintHome` 페인트) 삭제 → 같은 문구를 **`원/달러` 상세 시트 노트(`#dNote`) 첫 줄**로 이동(환율 탭 상단 `.fxbasis` 는 유지).
  - **지연 배지 ≥ 10분**(사용자 "1분지연 그런거 빼자…"): 홈 카드 `[data-hlag]` · 24H 해외가 `ovLagHtml/ovPaintLive` · 매매동향 `trLagSpan/trBigCaption/trMarketHtml` · 랭킹 `rkSubTxt` · `fxBasisText` 모두 **10분 이상 얼었을 때만** 표시(1~9분 정상 피드 간격은 숨김). `us2000`(rtyf) 지연은 상세 시트 부제(`cfdSubSrcTxt` · `인베스팅 CFD · HH:MM:SS · 지연 N분`)에 그대로 honest.
  - **스파크라인 겹침 0**: `.qc .q-lag` 절대 위치(top:2px; right:4px) → `.q-c` 등락줄 **아래 흐름 배치**(`align-self:flex-start; margin-top:3px`) · 템플릿에서 `.q-c` 다음 줄로 이동.
- **③ 시가총액 조 콤마** — `wonCommaTxt()`: `1075조 1,306억` → **`1,075조 1,306억`**(조 숫자에도 천 단위 콤마 · 표시 전용 보정 — 워커 무변경). `sumCapTxt`(요약 카드 · 가격 헤더 아래 1줄 · AI 카드 `liveCap`) · `sumValTxt` · `krValTxt` · 목록 시총 · 공유 카드 일괄 적용 · `wonEokTxt` 조 숫자 `fmt(jo, 0)`. `ml_company_info.js` **v1.0.2** · `ml_stock_brief.js` **v1.1.2**: 조 금액 `toLocaleString('en-US', {minimumFractionDigits:1, maximumFractionDigits:1})`.
- **④ 미장 장전 리포트 공유 카드 좌우 칼럼 균형(사용자 지시)** — `v483_report.js` `plan()`: 왼쪽(한눈에 보기 · 국내 증시 & 수급 · 미 증시)과 오른쪽(반도체 & 시간외 · 환율·금리·원자재·코인)의 끝 높이를 잰 뒤 `📅 주요 일정 & 헤드라인` 을 **R(오른쪽 한 덩어리) / splitRL(일정 왼쪽 · 헤드라인 오른쪽) / splitLR(헤드라인 왼쪽 · 일정 오른쪽) / L(왼쪽 한 덩어리)** 중 **끝 높이 차가 가장 작은** 배치로 그린다(차이 8px 이내면 기존 R 우선). 분할 시 각자 제목(`📅 주요 일정` · `📰 주요 헤드라인 TOP N`).
  - `eventsFor()`: 발행 시점보다 20분 넘게 지난 오늘 일정은 빼고 뒤 일정으로 채운다. **장전 리포트(`pre`·`uspre`)는 지난 오늘 일정을 다시 채우지 않음** → 12/24 22:30 미장 장전 리포트의 `12.24 00:00 신규 주택판매 · (MoM)` 이 빠지고 일정 칸 생략.
  - 실측: `12.24 (목) 미장 장전 리포트` 카드 **1440×1936 · leftEnd 1593 / rightEnd 1598 → 차이 5px** (직전 1950px · 차이 382px 의 왼쪽 아래 빈 공간 제거).
- **⑤ 패치노트 v4.12.65(4개국어 · 금지어 0) · NOTICE_LATEST 4.12.65.**
- **버전** — 사이트 **v4.12.65**(`index.html ?v=4.12.65` · `sw.js ml-v4.12.65` · `app.js` VERSION v4.12.65 · `v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.65` · `ml_company_info.js` v1.0.2 · `ml_stock_brief.js` v1.1.2 · `verLine v4.12.65`) · 워커 **v1.10.15 유지**(`worker/` 무변경) · CF no-script 라우트 **58 그대로**(`marketlive.kr/assets/*` 가 새 webp/json 도 처리 · 새 라우트 0) · 새 JS 파일 없음.
- **검증** — 정적 **15/15 PASS** + CF 라우트 58 + 로컬 **32/32 PASS**(정적 15 + CF 라우트 + 로컬 16) · 라이브 **21/21 PASS**(FAIL 0, `tests/verify_v41265.py`): SSE `mode sse · uslive` · CF **2.0건/분**(홈 60초) · `assets/luna_turn16_ivory.webp` 200 · 441,762 B · json 200 · JS 예외 0 · 자사 4xx 0 · 홈 지수 카드 `#hFxBasis` 0 · 보이는 지연 배지 0(10분 미만 0) · 원/달러 상세 노트 · 삼성전자 시가총액 `1,075조 1,306억` · 정장 루나 0/90/180/270 프레임 0/4/8/12 · UV (0,0.75)/(0,0.5)/(0,0.25)/(0,0) · 키 보정(2.7307/1.3654/1.33548) · 산타 회귀 · 리포트 카드 차이 5px(1440×1936). 리포트 `v41265-live-report.json` · `v41265-local-report.json`.
- **알아둘 점** — ① `work_oracle_relay/` · VM · `worker/` · `ml_xmas.js` 상단 리본 문구는 건드리지 않았다. ② `ml_company_info.js`·`ml_stock_brief.js` 는 콤마 보정만(버전 1.0.2 · 1.1.2). ③ `luna_turn16_ivory.json` 은 규격 문서(런타임 로드 0) — 앱은 webp 만 읽는다. ④ 12/25 성탄절까지는 기본이 산타다(사용자 요청대로 크리스마스는 그대로) — 정장 16방향은 12/26 자동 전환부터.

## v4.12.64 📑 종목 핵심 요약 카드(52주 게이지 · 2열 지표 · 목표가 괴리 · 배당 계산) + 용어 ⓘ 팝오버 + 4탭 상세(차트|AI 분석|수급·공매도|기업·재무) + 반도체 현물가 차트 · 원/달러 1분봉 유령 꼬리 제거 (2026-12-24 · 워커 v1.10.15 유지 · sw ml-v4.12.64)

![v4.12.64 라이브 — 삼성전자 차트 탭: 고정 4탭(차트|AI 분석|수급·공매도|기업·재무) + 52주 위치 게이지(52주 중 하위 27% · 저점 111,600원 ~ 380,000원 고점) + 2열 핵심 지표(PER 5.78배 2026.09 기준 · 추정PER 4.06배 · PBR 1.98배 · BPS 92,903원 · EPS 31,809원 · 추정EPS 45,205원) (390×844)](screenshots/v41264-live-samsung-chart-tab.png)
![v4.12.64 라이브 — PER ⓘ 팝오버: '지금 삼성전자 PER 5.78배 → 약 5.8년 만에 투자 원금을 뽑는 가격이에요' (그 종목 실제 숫자 · 2026.09 실적 기준) · 바깥 탭/Escape/✕ 닫기](screenshots/v41264-live-samsung-tooltip.png)
![v4.12.64 라이브 — AI 분석 탭: AI 카드 가격 183,900원 ▲ +1.71% == 헤더 · 시가총액 목록 신선값 1075조 1,306억](screenshots/v41264-live-samsung-ai-tab.png)
![v4.12.64 라이브 — 수급·공매도 탭: 투자자별 매매동향(누적 추세) + 추정 평단 + 공매도 현황(캔버스 실제 폭으로 재그리기)](screenshots/v41264-live-samsung-flow-tab.png)
![v4.12.64 라이브 — 기업·재무 탭: 기업 개요·재무제표 · 연간/분기 · (E) 예상 · 목표주가 460,000원 (+150.1%) · 차트 재그리기](screenshots/v41264-live-samsung-company-tab.png)
![v4.12.64 라이브 — NVDA 미장 3탭(수급 탭 자동 숨김): 배당일 2026.12.23 · 배당락일 2026.12.02 · 액면분할 1:10 분할 · 업종 반도체 · 목표가 $225.29 (+60.6%) · $1,000 투자 시 연 약 $7.40 · 헤더 $140.30 == AI 카드 $140.30](screenshots/v41264-live-nvda-3tabs.png)
![v4.12.64 라이브 — 반도체 현물가 DDR4 16Gb 1년: 현재가 $64.875 점 옆 알약 · 고점 $93.500 (26.09.04) · 저점 $58.238 마커 · 1줄 요약 '고점 $93.500 (26.09.04) · 저점 $58.238 · 고점 대비 -30.6%'](screenshots/v41264-live-dram-chart.png)
![v4.12.64 라이브 — 원/달러 1분봉(전체화면): 15분마다 1,336.79 로 솟던 유령 꼬리 0 · 전체화면 헤더 한 줄(원/달러 1,333.73 ▼ -0.29% · 24시간 · ✕) · 중복 📷 0(차트 상단 줄에 캡처 1개)](screenshots/v41264-live-usdkrw-1m.png)
![v4.12.64 라이브 — PC 1440×900 도킹 상세: 차트 | 요약 카드 2열(52주 게이지 337px · 차트 448px) · 탭바 고정](screenshots/v41264-live-pc-detail.png)

- **① 핵심 요약 카드(가격 헤더 아래 1줄 + 차트 탭 요약표)** — 새 API 0개: 기존 `/company/kr/:code`(`integration.totalInfos`) · `/company/us/:code`(`basic.stockItemTotalInfos`) 응답을 `MLCompanyInfo.mountInline` 의 같은 프라미스로 받아 그린다.
  - **가격 헤더 아래 1줄 하이라이트** `#dKeyStrip`: `시총 · PER · 배당률` (PER·배당률 칩은 누르면 ⓘ 설명).
  - **52주 위치 게이지**: `저점 111,600원 ━━━●───── 380,000원 고점` + 알약 `52주 중 하위 27%`(≤30 파랑 · ≥70 빨강) · 종목 현재가 라이브 틱에 따라 점이 움직인다(`syncSummaryLive`).
  - **2열 지표 그리드**(11칸 · 홀수면 마지막 wide): KR `시가총액 · 거래대금 · PER · 추정PER · PBR · BPS · EPS · 추정EPS · 배당수익률 · 주당배당금 · 외인소진율(보유율 미니 바)` · US `시가총액 · 거래대금 · PER · PBR · EPS · BPS · 배당수익률 · 주당배당금 · 배당일 · 배당락일 · 업종 · 액면분할`. **기준 연월은 `valueDesc` 그대로** (`2026.09 기준`, `2025.12 기준`) — KR `배당락일/배당일` 은 만들지 않는다(무료 API에 없음).
  - **직관 해석 2줄**: `🎯 목표주가 460,000원 ⓘ · 현재가 대비 +150.1%` (컨센서스) · `💰 배당률 3.27% → 100만 원 투자 시 연 약 32,700원 (세전)` (US `$1,000 → $7.40`).
  - 로딩 중엔 스켈레톤(‘자료 없음’ 깜빡임 0) · 코인·FX·지수·선물·CFD 등 주식이 아니면 요약 카드·하이라이트 모두 숨김.
  - **시총 목록값 우선**: 목록 `/stocks/kr` 의 20초 갱신 `capText`(1075조 1,306억)가 `/company` 값(1,073조 9,614억)보다 신선 → 요약 카드·AI 카드 칩(`ctx.liveCap`) 모두 목록값으로 통일.
- **② 초보자 용어 ⓘ 팝오버(`#termPop`)** — `PER · 추정PER · PBR · EPS · 추정EPS · BPS · 배당수익률 · 주당배당금 · 배당일 · 배당락일 · 외인소진율 · 목표주가 · 52주 위치` 13용어.
  - 평소엔 작은 `ⓘ`(15px · 회색)만 — 누르면 어두운 팝오버: 쉬운 한 문장 + **그 종목 실제 숫자 예시**(예: `지금 삼성전자 PER 5.78배 → 약 5.8년 만에 투자 원금을 뽑는 가격이에요 (2026.09 실적 기준)`).
  - 모바일 터치·PC 클릭 모두 · 화면 안으로 자동 고정(위/아래 반전·좌우 클램프) · 바깥 탭 · `Escape`(시트는 유지) · `✕` · 스크롤 시 닫힘.
- **③ 개별종목 상세 4탭** — 가격 헤더 아래 고정(sticky) 1줄 탭바(`--dhead-h` = 헤더 실측 높이 · ResizeObserver) · 390px·320px 잘림 0.
  - **국장 주식**: `차트 | AI 분석 | 수급·공매도 | 기업·재무` · **미장 주식**: `차트 | AI 분석 | 기업·재무`(수급 탭 자동 숨김) · 코스피200 선물 `차트|수급` · ETF(국내) `차트|수급·공매도` · 코인·지수·환율·원자재 등은 **탭바 없이 차트만**.
  - 기본 탭 = `차트`(종목 바꾸면 다시 `차트`) · 탭 안 구성: 차트 = 차트카드 + 요약 카드 + 시세 통계 + 주의문 / AI 분석 = `🤖 종목 AI 분석` / 수급·공매도 = 매매동향 + 공매도 / 기업·재무 = `🏢 기업·재무`.
  - **탭 전환 캔버스 재그리기**: 숨김 탭에선 폭이 0이라 못 그린다 → `sheetTabPaint` — 차트 복귀 `syncChartHeight+drawChart` · 수급 `loadStockTrend/loadShortSheet`(캐시) · 기업 `MLCompanyInfo.repaint()`(차트 340 고정 → 실제 폭).
  - PC(≥1024px) 차트 탭은 `차트 | 요약 카드+통계` 2열 그리드 · AI/수급/기업 탭은 880px 중앙 정렬.
- **④ AI 카드 가격 헤더 동기화** — `ml_stock_brief.js` **v1.1.1**: `pxHtml(m)` 로 헤더 블록을 한 함수에서 그리고, `MLStockBrief.syncQuote(host, item, q)` 가 `updateSheet` 틱마다 가격·등락률·`현재가 대비`만 패치(재렌더 0). 라이브 NVDA `$140.30 ▼ -0.37%` == 헤더 `$140.30 -0.37%`(v4.12.63 3센트 드리프트 해소).
- **⑤ 반도체 현물가(`DRAMeXchange`) 차트** — `drawDramChart` 재작성: `padR` 8→**54px** 로 오른쪽에 가격 알약 자리 확보 · 현재가 `$64.875` 를 **오른쪽 점 세로 위치(`yOf(last)`, `[top+9, top+plotH-4]` 클램프)에 밀착** · **기간 고점(빨강)·저점(초록) 마커 + 가격 라벨**(가장자리 클램프·몸통 위/아래 자동) · 캔버스 아래 1줄 요약 `고점 $93.500 (26.09.04) · 저점 $58.238 · 고점 대비 -30.6%`(`#dramSum` · 라이트/다크 색 대응).
- **⑥ (긴급 추가) 원/달러 1분봉 유령 꼬리 제거** — 원인: CNBC `KRW=` 피드가 **15분마다 같은 값(1,336.79)을 high 또는 low 에만** 꽂아 시세와 무관한 수직 빗살(1,336.80)이 생김(시가·종가는 정상, 5분·30분·1시간 봉에도 포함). 실측 하루 1분봉 1,177개 중 48봉이 이 값 — 가격이 1,335 아래면 high·위면 low 로 뒤집혀 꽂히는 유령 틱.
  - **`fxFixPhantomWicks(sym, bars)`** (`cnbcRawBars` 직후 · FX 통화 13종만): ① 3봉 이상 똑같이 등장하고 ② 그 절반 이상이 몸통 밖 1.5×중앙봉폭 밖이며 ③ 종가로는 거의 안 찍히는 값 → 그 봉의 꼬리만 몸통 끝으로 되돌린다. `KRW=` 은 새 유령 값이 처음 나타난 1봉도 이웃 8봉 종가 밖 2.5×중앙봉폭 초과면 함께 보정. **진짜 변동은 유지**(거래소·다른 FX 유로/엔/파운드/호주달러/위안 등은 같은 반복 값 0건 — 실측).
  - 라이브 원/달러 1분봉 1,178개: 유령 값 0 · 1.5 초과 꼬리 0 · 고점 1,339.75 / 저점 1,333.00(실제 변동 폭 그대로).
- **⑦ (긴급 추가) 전체화면 차트 헤더 중복 📷 제거** — `updateFsHead()` 가 그리던 `.fs-cap`(헤더 오른쪽 끝)이 좁은 폭에서 두 번째 줄로 떨어져 ✕ 아래에 떠 있던 것 → 제거(차트 상단 줄의 캡처 버튼 1개만). 전체화면 헤더 한 줄(`h=36px`) · `✕`와 겹침 0.
- **버전** — 사이트 **v4.12.64**(`index.html ?v=4.12.64` · `sw.js ml-v4.12.64` · `app.js` VERSION v4.12.64 · `v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.64` · `ml_stock_brief.js` v1.1.1 · `ml_company_info.js` v1.0.1 · `verLine v4.12.64`) · 워커 **v1.10.15 유지**(`worker/` 무변경) · 새 JS 파일 없음(CF no-script 라우트 58 그대로).
- **검증** — 정적 **17/17 PASS** + CF 라우트 58(`tests/verify_v41264.py`) · 로컬 **47/47 PASS**(정적 17 + CF 라우트 + 로컬 스위트 29) · 라이브 **34/34 PASS**(FAIL 0): SSE `mode sse` · CF **3.0건/분** · JS 예외 0 · 자사 4xx 0 · 삼성전자 4탭(기본 차트) · 요약(52주 중 하위 27% · 저점 111,600원 ~ 380,000원 고점 · PER 5.78배 · 추정PER 4.06배 · PBR 1.98배 · BPS 92,903원 · EPS 31,809원 · 추정EPS 45,205원 · 배당수익률 3.27% · 주당배당금 5,913원 · 외인소진율 45.56% · 목표주가 460,000원 +150.1% · 100만 원 투자 시 연 약 32,700원) · PER ⓘ 실제 숫자(5.78배→5.8년) · 바깥 탭/Esc/✕ 닫기 · 탭 전환(AI 카드 가격==헤더 · 수급·기업 캔버스 재그리기 · 차트 복귀 픽셀 그려짐) · NVDA 3탭 · 배당일 2026.12.23 · 배당락일 2026.12.02 · 액면분할 1:10 · 헤더 $140.30 == AI $140.30 · DRAM 요약줄 1줄 · 원/달러 1분봉 유령 꼬리 0 · 전체화면 중복 📷 0 · PC 2열. 리포트 `v41264-live-report.json` · `v41264-local-report.json`.

## v4.12.63 🤖 종목 AI 분석 통일(왜 움직였나 삭제 · 공매도 현황 내장 · 빈 주의할 점 숨김) + 전수검사 P0 + Relay v2 직결 (2026-12-24 · 워커 v1.10.15 유지 · sw ml-v4.12.63b)

![v4.12.63 라이브 — 삼성전자 상세 '🤖 종목 AI 분석' (점수 없이 핵심 사실만 · 한눈에 요약) · 왜 움직였나 0 (390×844)](screenshots/v41263-live-samsung-ai.png)
![v4.12.63 라이브 — 📉 공매도 현황이 종목 AI 분석 안에 통합: 당일 비중 0.75% · 거래량 9.1만주 · 대금 168억원 · 평단 183,789원 vs 현재가 +0.06% (손실 구간) · 전일 2.09% → 0.75% (-1.34%p) · 10일 평균(1.48%) 하회 · 10거래일 막대](screenshots/v41263-live-samsung-short.png)
![v4.12.63 라이브 — 삼성전자 공유 이미지(1080×1350): 제목 '삼성전자 (005930) 183,900원 ▲ +1.71%' · 공매도 현황 내장 · 빈 '주의할 점' 0 · '제습기' 테마 0](screenshots/v41263-live-samsung-share.png)
![v4.12.63 라이브 — NVDA 프리마켓 실제 확장시간 가격 $140.16 ▼ -0.66 -0.47% (ExtendedMktQuote + uslive 1초 · 기준 = 직전 정규장 종가 140.81)](screenshots/v41263-live-nvda-premarket.png)
![v4.12.63 라이브 — AI 증시비서 답변 복사 버튼 '📋 복사' (copyBtn 원문 키 0)](screenshots/v41263-live-ai-assistant.png)
![v4.12.63 라이브 — 선물 탭 푸터: US 500·US TECH 100·US 30은 Ostium 실시간, US 2000은 인베스팅닷컴 CFD 기준](screenshots/v41263-live-futures-footer.png)
![v4.12.63 라이브 — rtyf(US 2000) 부제 'US 2000 · 인베스팅 CFD · 21:38:49 · 지연 6분' (중복 없음)](screenshots/v41263-live-rtyf-sub.png)
![v4.12.63 라이브 — 12/25 성탄절 휴장 가드(시계 모의): 상단 상태 필 'LIVE · 휴장' · 국장·국내선물 '휴장'](screenshots/v41263-live-holiday.png)

- **① 🤖 종목 AI 분석 통일(사용자 #115183/#115195/#115206/#115218/#115226/#115229)**
  - **이름 복구**: `ml_stock_brief.js` v1.1.0 — 카드 머리 `🤖 종목 AI 분석` + 부제 `점수 없이 핵심 사실만 · 한눈에 요약`(상세 카드·1080×1350 공유 이미지 동일). 요약 복사문도 `🤖 {종목} ({코드}) 종목 AI 분석`으로.
  - **'왜 움직였나' 완전 제거**: `mountSheetModules`에서 `MLWhyMoved.renderCard` 마운트 삭제 · `ml_stock_brief.js`의 카드 버튼(`mlbr-why`)·요약문·공유 캔버스 박스 모두 제거 · `ml_why_moved.js`는 호환용으로만 남김(호출 0 · CF 라우트 유지) · `ml_xmas.js` v1.2.2 리본 안내 모달의 기능 목록에서도 제거(상단 리본 문구는 그대로).
  - **빈 '주의할 점' 숨김 · 소형 테마 필터**: 화면 카드와 공유 캔버스 모두 `긍정 근거`/`주의할 점`은 내용이 있을 때만 제목을 그린다. 테마는 **상위 1~15위이면서 종목 수 10개 이상**만 표시(`THEME_TOP_RANK=15 · THEME_MIN_TOTAL=10`) → 삼성전자의 `제습기`(8종목·27위)·`뉴로모픽 반도체`(7종목)·`NFT` 등 0.
  - **📉 공매도 현황 내장**: `shortOf()`가 최근 10거래일(최신순)에서 당일 비중·거래량·전체 거래량·거래대금·평단(avg)·전일 비중·10일 평균·증감(%p)을 계산 → **화면 카드(`data-mlbr-sec="short"`)와 공유 이미지에 함께 렌더**. `공매도 평단 183,789원 · 현재가 대비 +0.06% · 공매도 손실 구간`(현재가 ≥ 평단이면 손실/미만이면 이익), `전일 2.09% → 0.75% (-1.34%p) · 10일 평균(1.48%) 하회`, 최근 10거래일 미니 막대(값·날짜), 출처 `한국거래소(KRX) · 공매도 거래 기준`(KIS 표기 0). 공유 이미지 제목은 `삼성전자 (005930)` + `183,900원 ▲ +1.71%`, 지표 상자 `당일 공매도 비중 / 공매도 거래량(전체 1,222.3만주) / 공매도 거래대금(12.24 기준)`.
  - **상세 시트 `#dShortSec`**: 표·미니 차트는 유지하되 **`data-trcap="stockShort"` 📷 캡처 버튼 삭제**(별도 캡처 0) · 문구 `한국거래소(KRX) · 공매도 거래 기준` · 공매도 캡처 카드 자막도 KRX 표기.
  - **버튼**: `📋 요약 복사` · `🖼️ 이미지 공유`(깔끔하게) · 모달 제목 `종목 AI 분석 공유 카드`.
- **② 전수검사 P0 수정(`downloads/marketlive_oracle_full_audit_2026-12-24.md`)**
  - **copyBtn 원문 키 제거**: `v480_widgets.js` `L.copyBtn = ['복사','Copy','复制','コピー']` 추가 + `T('copyBtn')`가 키를 그대로 돌려주면 `T('복사')`로 폴백 → AI 증시비서 답변 `📋 복사`(원문 키 0).
  - **옛 푸터 정리**: 선물 탭 `…미국 지수 선물추종(CFD) US 500·US TECH 100·US 30은 Ostium 실시간, US 2000은 인베스팅닷컴 CFD 기준이에요.` · 원자재 탭 `…금·은 현물은 CNBC(XAU=·XAG=) 기준이에요.` · `rtyf` 부제 `US 2000 · 인베스팅 CFD · 시각 · 지연 N분`(`cfdSubSrcTxt` · 중복 0).
  - **KR/US 휴장일 가드**: `KR_HOLIDAYS = 2026-12-25 · 2026-12-31 · 2027-01-01`, `US_HOLIDAYS = 2026-12-25 · 2027-01-01` — `marketState(KR/KRX/US)` · `futOpenNow`(CME) · `krStockOpen` · `krStatusSession` · `usExtBadge` · `nxtLive`에 반영 → 12/25 10:00 KST 모의 시 국장·국내선물 `휴장`, 상태 필 `LIVE · 휴장`.
  - **fastTick CNBC 중복 폴링 차단**: `rtOk('us')`가 참이면(SSE `us` 139심볼이 신선) CF 프록시 CNBC 직접 폴링을 건너뛴다(끊기면 즉시 기존 폴링 폴백). 라이브 60초 CF **2.0건/분** · CNBC 프록시 **0건**.
- **③ Oracle Relay v2 직결(`work_oracle_relay/RELAY_V2_SCHEMA.md` · v2.0.0 라이브)**
  - **`us` ExtendedMktQuote**: `applyCnbcList`가 `curmktstatus` `PRE_MKT/AFTER_MKT`이고 `ExtendedMktQuote.last>0`이면 그 가격을 현재가로, **등락 기준은 직전 정규장 종가(top-level `last`)**로 계산(`prevOut=regClose`, `ext=1`). ⚠️ `last − change`는 그 전전 거래일 종가이고 `previous_day_closing`은 종종 `last`와 같아 둘 다 쓰지 않는다 — NVDA top 140.81(변화 +5.88) · ext 140.43 → **140.43 ▼ -0.27%**(CNBC `ext.change_pct`와 일치). 프리마켓 high/low(0.00)는 지어내지 않고 `–`.
  - **`uslive`(Hyperliquid HIP-3 xyz 28종목 ≈1.05초)**: `ml_rt_client.js` v1.1.0이 `/snapshot?ch=uslive`로 채널 지원을 먼저 확인하고(구 릴레이면 기존 7채널로 자동 폴백) `us,uslive`를 구독. `rtApplyUsLive` → `overlayUsLive`가 8초 안 신선한 `mid`를 덮고 **등락률은 CNBC 공식 전일가(`q.prev`)** 대비로만 계산. PRE/AFTER면 `q.prev = top.last`(직전 정규장 종가), REG_MKT면 `top.last − top.change`(전전 거래일 종가). `STALE.uslive=8000` · `CONFIRM_CH`에 `us` 추가.
  - 실측 라이브 NVDA: top 140.81 / ext 140.16 / uslive 140.155 → 앱 `$140.16 ▼ -0.66 -0.47%` + `프리마켓` 배지.
- **④ 패치노트 v4.12.63(4개국어 중첩 it 배열 · 금지어 0) · i18n 새 문구 16종 4개국어.**
- **버전** — 사이트 **v4.12.63 / v4.12.63b**(`index.html ?v=4.12.63` · `ml_stock_brief.js?v=4.12.63b` · `sw.js ml-v4.12.63b` · `app.js` VERSION v4.12.63 · `v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.63` · `ml_rt_client.js` v1.1.0 · `ml_xmas.js` v1.2.2 · `ml_stock_brief.js` v1.1.0 · `verLine v4.12.63`) · 워커 **v1.10.15 유지**(`worker/` 무변경) · 새 JS 파일 없음(CF no-script 라우트 58 그대로).
- **검증** — 정적 **16/16 PASS** + CF 라우트 58(`tests/verify_v41263.py`) · 라이브 **22/22 PASS**(FAIL 0): SSE `mode sse` · Relay v2 `uslive` 구독·프레임(14/6초) · CF **2.0건/분** · CNBC 프록시 0건 · JS 예외 0 · 자사 4xx 0 · 삼성전자 제목 `종목 AI 분석` · `왜 움직였나` 0 · stockShort 캡처 0 · 공매도 현황 내장(0.75% · 9.1만주 · 168억원 · 평단 183,789원 +0.06% 손실 구간 · 전일 2.09% → 0.75% -1.34%p · 10일 평균 1.48% 하회 · 막대 10) · 빈 `주의할 점` 0 · `제습기` 0 · 공유 PNG 1080×1350 · NVDA 프리마켓 `140.16 ▼ -0.47%`(prev 140.81) · AI 답변 `📋 복사` · 선물/원자재 푸터 · rtyf 부제 · 12/25 휴장 모의 `LIVE · 휴장`. 리포트 `v41263-live-report.json` · `v41263-local-report.json`.
- **알아둘 점** — ① `fx_live`(Ostium FX·금·은 9종) 채널은 이번에 구독하지 않았다: 금·은(XAU=·XAG=)·FX는 이미 CNBC 1초 피드이고 Ostium과 0.03~0.05% 차이라, 숫자를 조용히 바꾸지 않기 위해(감사 §1.7) 기존 CNBC를 유지. ② 12/25 휴장 가드는 앱 내장 목록(2026-12-25·12-31·2027-01-01)이며 이후 연도 휴장일은 목록에 추가. ③ `ml_xmas.js`는 안내 모달 목록만 바꿨고 상단 리본 문구는 그대로.

## v4.12.62 📈 미국 지수선물 차트를 Ostium 실시간 봉으로 통일(인베스팅 혼기 제거 · 현재가↔봉 간격 0) + 상세 제목/설명 교정 + 기업·재무 '불러오는 중' (2026-12-24 · 워커 v1.10.15 유지 · sw ml-v4.12.62)

![v4.12.62 라이브 — 나스닥100 1분봉 — Ostium 실시간 오라클 (CFD) · 1분 · 현재가 점선↔마지막 봉 간격 0pt (390×844)](screenshots/v41262-live-nqf-1m.png)
![v4.12.62 라이브 — 나스닥100 일봉 — Ostium 실시간 오라클 (CFD) · 일봉 · 581개 (25.02.13 ~ 26.12.24) · 간격 0pt](screenshots/v41262-live-nqf-1d.png)
![v4.12.62 라이브 — S&P500 1분봉 — 제목 'S&P500 선물추종' 잘림 0 · 설명 한 줄 · Ostium 봉](screenshots/v41262-live-esf-1m.png)
![v4.12.62 라이브 — 러셀2000(US 2000) — Ostium 에 없어 인베스팅 봉 유지(출처 중복 없이 한 번만)](screenshots/v41262-live-rtyf-fallback.png)
![v4.12.62 라이브 — 삼성전자 상세 — 기업·재무 응답 전 '불러오는 중…' 스피너('자료 없음' 플래시 제거)](screenshots/v41262-live-samsung-loading.png)
![v4.12.62 라이브 — 삼성전자 상세 — 응답 뒤 기업 개요·재무(매출액·영업이익·목표주가) 로드 완료](screenshots/v41262-live-samsung-company.png)

- **① 미국 지수선물 3종(esf·nqf·ymf) 차트를 Ostium 실시간 봉으로 통일** — `POST https://builder.prod.bedrock.ostium.io/v1/ohlc`(marketlive.kr 직접 CORS · 무료 · 키 없음)를 `ostiumCandles()` 로 호출. 페어 `esf→SPX-USD · nqf→NDX-USD · ymf→DJI-USD`, 주기 `1m/5m/15m/30m/60m/120m/240m → 1/5/15/30/60/120/240`, `D/W/MO → 1D/1W/1M`, `3m` 은 1분봉을 3개씩 병합(`aggTo`), `Y` 는 월봉을 KST 해 단위로 병합. 한 번에 600봉(일·주·월은 이력 전체 — Ostium 은 2025-02~ · NDX 일봉 581봉) · 1회 10,000봉 한도 안쪽 · 정렬·중복 제거(`mkCandles`) · OHLC 유효성 검사 · `bucketMode:'upbit'` 로 UTC 정렬(현재가 점선과 마지막 봉이 같은 버킷). `chartData` 의 `inv` 분기는 Ostium 시세가 살아 있으면(`cfdOstium(q)`) Ostium 봉을 1순위로 시도하고, 실패·빈 응답이면 기존 인베스팅 차트로 조용히 폴백(`qsrc:'inv' · fallback`). `maybeLiveTick` 은 `CH.qsrc==='ost'` 면 Ostium 시세로만 마지막 봉의 `close/high/low` 를 갱신하고, 인베스팅 폴백 봉에는 Ostium 현재가를 덮지 않는다.
- **② 차트 캡션·안내문의 '인베스팅닷컴' 혼기 제거** — Ostium 봉이면 부제·캡션이 **`Ostium 실시간 오라클 (CFD) · {주기}`**(예: `Ostium 실시간 오라클 (CFD) · 1분 · 600개 · 20:53:20`)로 통일(시세·캡션·안내문 어디에도 '인베스팅닷컴' 0). 폴백일 때만 `인베스팅 봉 · {주기} · N개 · 현재가 Ostium · HH:MM:SS` + 설명 '시세는 Ostium 실시간 오라클, 차트는 인베스팅 봉이에요'. 상세 한 줄 설명은 `시세·차트 모두 Ostium 기준 · CME 실물 선물과 달라요`(4개국어 · 390px 한 줄), 안내문은 '시세·차트 모두 Ostium 실시간 오라클(현물지수 기반 CFD) 기준…'. `rtyf(US 2000)` 는 Ostium 에 없어 늘 인베스팅 봉이고, 캡션의 출처 중복을 정리해 `인베스팅닷컴 선물추종 (CFD) · 1분 · 500개 · HH:MM:SS · 실시간/지연 N분` 형태로 표기.
- **③ 상세 제목 잘림·설명 고아줄 교정(390px)** — CFD 상세 제목에서 꼬리 괄호(`(US TECH 100·CFD)` 등 — 바로 아래 부제에 그대로 있음)를 덜어 **`나스닥100 선물추종` · `S&P500 선물추종` · `다우 선물추종` · `러셀2000 선물추종`** 이 잘리지 않고 온전히 읽힌다(`nmTitle`). `.d-desc` 에 `text-wrap:balance` 를 더해 긴 설명이 한 글자('요')만 다음 줄로 떨어지던 고아줄을 없앴다(새 설명은 390px 에서 한 줄).
- **④ 기업·재무 '자료 없음' 플래시 제거** — 원인은 `ml_stock_brief.js` 가 `/company/{kr|us}/{code}` 응답 전(1차 렌더)에 곧바로 '기업 개요·재무 자료가 없는 종목이에요'를 그리던 것. `app.js` `mountStockBrief` 가 `ctx.companyLoading = true` 로 1차 렌더 → `MLCompanyInfo.fetchCompany` 뒤 `false`. `ml_stock_brief.js` v1.0.1 은 응답 전 **'기업 개요·재무 불러오는 중…' · '실적 요약 불러오는 중…'(스피너 `.mlbr-loading`)** 을 보여 주고 '자료 없음'은 응답이 끝난 뒤에만 표시한다(`#dCompany` 쪽 `ml_company_info.js` 스켈레톤은 기존 그대로).
- **⑤ 패치노트 v4.12.62(4개국어 중첩 it 배열 · 금지어 '2초'·개통·검수·워커·Cloudflare·대니·오라클 0)** · `i18n-data.js` 새 문구 9종 4개국어.
- **버전** — 사이트 **v4.12.62**(`index.html` ?v=4.12.62 · `sw.js ml-v4.12.62` · `app.js` VERSION v4.12.62 · `v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.62` · `ml_stock_brief.js` v1.0.1 · `verLine v4.12.62`) · 워커 **v1.10.15 유지**(`worker/index.js`·`ml_rt_client.js`·`ml_xmas.js` 무변경 — 상단 리본 문구 그대로) · 새 JS 파일 없음(CF no-script 라우트 58 그대로).
- **검증** — 정적 **15/15 PASS** + CF 라우트 58(`tests/verify_v41262.py`) · 라이브 **24/24 PASS**(FAIL 0): SSE `mode sse` · CF **2.0건/분** · JS 예외 0 · 자사 4xx 0 · nqf 1분봉/일봉 = Ostium 봉(`CH.qsrc 'ost'` · 캡션·안내문 '인베스팅닷컴' 0 · 600개/581개) · 현재가 점선↔마지막 봉 종가 간격 **0pt** · 제목 `나스닥100 선물추종`(nmW 146=nmC 146) · 설명 한 줄(고아줄 0) · esf/ymf 도 Ostium 봉·간격 0pt·제목 잘림 0 · rtyf 인베스팅 봉 유지 · 삼성전자 로딩(응답 2.4초 지연 중 '불러오는 중…'·'자료 없음' 0) → 매출액·영업이익·목표주가 로드. 리포트 `v41262-live-report.json`·`v41262-local-report.json`.
- **알아둘 점** — Ostium OHLC 이력은 2025-02~ 라서 일봉 581개·주봉 98개·월봉 23개·년봉 2개가 최대다(그보다 긴 주기는 봉 수가 적게 보임). Ostium 이 9초 안에 응답하지 않으면 인베스팅 차트로 자동 폴백하며, 그때는 부제·캡션에 `인베스팅 봉` · `현재가 Ostium` 이라고 정직하게 나온다. `rtyf` 캡션의 시각·지연 문구는 이제 `cfdTimeTxt()`(출처 중복 제거)를 쓴다.

## v4.12.61 🧹 종목목록 '왜 움직였나?' pill 제거 + 루나 소파 TV·침대 클리핑 교정 + 미국 지수선물 실시간 Ostium 라벨(US 2000 인베스팅 CFD · VIX 실시간) + 홈 AI 칩 '🌙 오늘 야간선물 어때?' (2026-12-24 · 워커 v1.10.15 유지 · sw ml-v4.12.61)

![v4.12.61 라이브 — 선물 탭 목록 깔끔(왜 움직였나 pill 0) · 미국 지수선물 실시간 · Ostium / 러셀2000 인베스팅 CFD (390×844)](screenshots/v41261-live-us-ostium.png)
![v4.12.61 라이브 — 목록 pill 0 (선물 탭 42행 · 틱 5초 뒤에도 0)](screenshots/v41261-live-list-clean.png)
![v4.12.61 라이브 — 삼성전자 상세 '왜 움직였나' 카드 유지(테마 · 19:35 기준 · 타임라인 클릭)](screenshots/v41261-live-detail-why.png)
![v4.12.61 라이브 — 루나 소파 TV 포즈 — 쿠션 위에 치마·부츠까지 온전히(base 0.266→0.50)](screenshots/v41261-live-luna-pose-tv.png)
![v4.12.61 라이브 — 루나 침대 눕기 포즈 — 베개가 어깨·팔을 가로지르지 않음(base 0.90→0.94)](screenshots/v41261-live-luna-pose-bed.png)
![v4.12.61 라이브 — 홈 AI 추천칩 '🌙 오늘 야간선물 어때?' ('한강 물 온도' 칩 제거)](screenshots/v41261-live-home-chips.png)

- **① Block 1 · 목록 '왜 움직였나?' pill 제거(사용자 #114804)** — 시세 틱마다 목록이 깜빡이던 원인은 `ml_why_moved.js` 의 `decorate()` 가 `[data-id]` 행마다 `.mlwm-rowslot`·`.mlwm-pill` 을 부착·갱신한 것. `app.js` `mlWhyAfterList/mlWhyDecorateSoon` 을 no-op 으로, `rowHtml` 의 `<span class="mlwm-rowslot">` 삽입 제거, `ml_why_moved.js` v1.0.1 의 `decorate()` 를 `return 0` no-op 으로(호환 API 유지 · `.mlwm-rowslot` CSS 삭제). **상세 시트 안 '왜 움직였나' 카드(`renderCard`)와 타임라인(`openTimeline`)** 은 그대로 — 삼성전자 상세에서 카드·pill·클릭 타임라인 정상.
- **② Block 2 · 루나 포즈 클리핑 교정(`luna_routine.js` v1.0.1 · `work_luna_life/luna_routine.js` 동일)** — **소파 TV** `base 0.266→0.50`(쿠션 상면 0.535 위로 불투명 최하단 0.520 — 쿠션 앞면이 다리·부츠를 가로지르던 것 해소) · `HEAD_Y.tv 1.80→2.03`(이름표·말풍선 앵커) · **침대** `base 0.90→0.94`(베개 상면 기울기 포함 0.878 엄격히 위 — 베개 옆면이 왼쪽 어깨·팔을 가로지르던 것 해소). SPOTS 좌표·다른 포즈·상태머신 로직 변경 0 · QuickJS `work_luna_life/run_tests.py` 27/27 PASS.
- **③ Block 3 · 미국 지수선물 실시간 Ostium(source ostium · realtime) / US 2000 인베스팅 CFD · VIX 실시간** — `applyInvestingItems` 가 `d.source`/`d.realtime` 을 `q.source`/`q.realtime` 으로 보존하고 `src` 를 `Ostium`|`인베스팅` 으로 구분. `cfdOstium(q)` 로 ① 목록 상태 라벨 `실시간 · Ostium` (US 2000 은 `인베스팅 CFD`) ② 상세 부제·기준 행 `Ostium 실시간 오라클 · CFD 기준 · HH:MM:SS` ③ 안내문·AI 컨텍스트·공유 카드(`실시간 · Ostium CFD`) 분기. `source` 가 없으면(폴백 포함) 자동으로 인베스팅 라벨로 복귀 · `esf/nqf/ymf` desc 에서 '인베스팅닷컴' 문구 제거(rtyf 유지) · i18n 4개국어 추가 · **.VIX** 는 실시간(`q.live`)일 때 `실시간 · CBOE·CNBC` 표기 + 홈 힌트 갱신.
- **④ Block 4 · 홈 AI 추천칩** — `aiQ4` '한강 물 온도 몇도야?' → **'🌙 오늘 야간선물 어때?'** (4개국어 · `야간\s*선물` → 수급 카드 의도 매칭) · 홈 문구에서 '한강 물 온도' 0.
- **⑤ 패치노트 v4.12.61(4개국어 중첩 it 배열)** · 금지어('2초'·개통·검수·워커·Cloudflare·대니·오라클) 0 · `data/calendar.json` 정기 갱신분(169건) 동봉.
- **버전** — 사이트 **v4.12.61**(`index.html` ?v=4.12.61 · `luna_routine.js?v=4.12.61` · `sw.js ml-v4.12.61` · `app.js` VERSION v4.12.61 · `v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.61` · `verLine v4.12.61`) · 워커 **v1.10.15 유지**(`worker/index.js`·`ml_rt_client.js`·`ml_xmas.js` 무변경 — 상단 리본 문구 그대로) · 새 JS 파일 없음(CF no-script 라우트 58 그대로).
- **검증** — 정적 **15/15 PASS** + CF 라우트 58(`tests/verify_v41261.py`) · 라이브 **14/14 PASS**(FAIL 0): SSE `mode sse` · CF **2.0건/분** · JS 예외 0 · 자사 4xx 0 · 관심·선물·주식 목록 `.mlwm-rowslot` 0 · `.mlwm-pill` 0(틱 5초 뒤에도) · esf/nqf/ymf `실시간 · Ostium`(source ostium · realtime) · rtyf `인베스팅 CFD` · 넘침 0 · esf 상세 `Ostium 실시간 오라클 · CFD 기준` · 삼성전자 상세 '왜 움직였나' 카드 · tv `op 1`/headY 2.03/링 숨김 · bed `op 1`/headY 1.25/링 숨김 · 홈 칩 13개(`🌙 오늘 야간선물 어때?` · '한강 물' 0). 리포트 `v41261-live-report.json`·`v41261-local-report.json`.
- **알아둘 점** — Ostium 라벨은 실시간 서버가 `inv` 채널에 `source:'ostium'` 을 던질 때만 켜지고, 폴백(CF 인베스팅)이면 자동으로 '인베스팅 CFD' 로 돌아간다. `ml_why_moved.js` 의 `decorate()` 는 호환용 no-op 으로 남겼다(목록 pill 되돌리려면 이 함수와 `mlWhyAfterList` 만 되돌리면 됨).

## v4.12.60 🧍‍♀️ 트레이딩룸 실사 루나 키 확대(몸 높이 2.56) + 생활 포즈 4종 · 생활 루틴(침대·소파 TV·한강 창가·데스크 + 인사 대사) + 뉴스 점·AI 증시비서 헤더 다듬기 (2026-12-24 · 워커 v1.10.15 유지 · sw ml-v4.12.60c)

![v4.12.60 라이브 — 트레이딩룸 실사 루나 확대(몸 높이 2.56 · 발밑 시안 링 · 390×844)](screenshots/v41260-live-luna-standing.png)
![v4.12.60 라이브 — 생활 포즈 '소파 TV' — 다리 접고 쿠션(0.535)에 앉아 '넷플 틀려다가 차트 틀어 버림...'](screenshots/v41260-live-luna-pose-tv.png)
![v4.12.60 라이브 — 생활 포즈 '침대 눕기' — y 0.90 평평히 '라면 먹을까... 계좌 보니까 계란도 사치네'](screenshots/v41260-live-luna-pose-bed.png)
![v4.12.60 라이브 — 생활 포즈 '한강 창가' — 등 3/4 뷰로 야경 보기 '한강 야경 예쁘네... 편의점 라면 땡긴다'](screenshots/v41260-live-luna-pose-window.png)
![v4.12.60 라이브 — PC 1440×900 트레이딩룸 실사 루나 확대(planeH 2.83)](screenshots/v41260-live-luna-pc.png)
![v4.12.60 라이브 — 뉴스 탭 '3분 자동 갱신 · 18:50 업데이트' 옆 점 7×7 정원(dot on)](screenshots/v41260-live-news-dot.png)
![v4.12.60 라이브 — 홈 AI 증시비서 헤더 'AI 증시비서 루나'·'무료 · 실시간 데이터' 잘림 0(gap 5px)](screenshots/v41260-live-home-header.png)

- **① Block 1 · 실사 루나 키 확대** — `LUNA_SPR` planeH santa 1.90→**2.830** · suit 1.934→**2.677**(사람 몸 높이 = 2.56 world units로 통일 · 알파 bbox 실측 · 뿔 제외 눈높이 동일) · suit footGap 9/350→**22/1050**(발바닥 y=0 밀착) · 탭 판정 구 0.95/1.85 · `lunaPoi` y 2.70(r 2.60) · 이름표·말풍선 앵커는 루틴이 주는 `LST.headY`(포즈별 머리끝).
- **② Block 2 · 생활 포즈 4종** — `assets/luna-pose-{window,tv,desk,bed}.webp`(45~60KB · 투명 크로마 컷아웃 · 알파 스필 0): 한강 창가(등 3/4 뷰) · 소파 TV(다리 접고 앉기 · 엉덩이 쿠션 0.535) · 데스크(태블릿 들고 모니터 체크) · 침대 눕기(평면 데칼 `rotation.x=-π/2` · **y 0.90** — 0.86에선 베개 상면(0.86)이 얼굴을 가려서 0.04 올림). 저각 추격 카메라에서 `-1.25rad` 기울기와 비교 후 평평히 유지(기울이면 오히려 눌려 보임).
- **③ Block 3 · 생활 루틴 `luna_routine.js`(v1.0.0 · 의존성 0 · 25.6KB)** — `window.ML_LUNA_ROUTINE`: 유휴 → 4곳 중 직전 제외 랜덤 순회 → `tr3FindPath` 경로 1.55u/s → (tv·bed) 0.34s 크로스페이드 → 체류 12~20s → 말풍선 4줄 순환(라면·장 농담 · 위험 문구 0) → 유휴. 탭/근접 인사는 소파·침대에서 **즉시 일어나** `wave` + greet 대사. 플레이어가 쓰는 가구는 회피 · `prefers-reduced-motion` 자동 순회 0 · 12/26 정장 전환 시 자동 양보(`onSuspend` → 기존 정장 스프라이트·산책) · QuickJS 상태머신 테스트 **27/27 PASS**.
  - `sw.js` SHELL `./luna_routine.js?v=4.12.60c` + 포즈 4종 · Cloudflare **no-script 라우트 1줄 `marketlive.kr/luna_routine.js*`** 추가(총 **58** = no-script 57 + `marketlive.kr/*` 1 → 새 루트 파일이 워커 요청 0).
  - `work_luna_life/INTEGRATION_luna_life.md` 의 `lunaRT` 스코프 오류 교정: `lunaRT` 는 `createTrading3DView` 안에서 생성 → **view 훅**(`lunaGreet/lunaRoutine/lunaRoutineForce`) 추가 + `mountTrading` api 는 view 로 위임 + view `dispose()` 에서 `lunaRT.dispose()`.
- **④ Block 4 · 뉴스 점 · AI 증시비서 헤더 다듬기** — `newsStatus()` 점을 `dot live`→**`dot on`**(전역 `.live` 칩의 padding 6px 이 상속돼 11×5 타원이 되던 것) + `.news-status .dot` **7×7**(padding 0 · flex-shrink 0 · border-radius 50% · box-sizing border-box) · `.w480-ai > .w480-hd` gap 9→**5px** + 헤더 부제 전용 `aiSubS`('무료 · 실시간 데이터') → 390px 에서 'AI 증시비서 루나'(96px/102px)·부제(89.6px/102px) 잘림 0.
- **⑤ 패치노트 v4.12.60(4개국어)** — 상단 리본·공지와 별개로 설정 공지에 v4.12.60 추가 · v4.12.59 항목 `it` 평면 배열 → 4개국어 중첩 배열로 교정(글자 1개씩 표시되던 문제) · 금지어('2초'·개통·검수·워커·Cloudflare) 0.
- **버전** — 사이트 **v4.12.60**(`index.html` ?v=4.12.60 · `luna_routine.js?v=4.12.60c` · `sw.js ml-v4.12.60c` · `app.js` VERSION v4.12.60 · `v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.60` · `verLine v4.12.60`) · 워커 **v1.10.15 유지**(`worker/index.js`·`ml_rt_client.js`·`ml_xmas.js` 무변경 — 상단 리본 문구 그대로).
- **검증** — 정적 **15/15 PASS** + CF 라우트 58(`tests/verify_v41260.py`) · 라이브 **22/22 PASS**(FAIL 0): SSE `mode sse` · CF 2~4건/분 · JS 예외 0 · 자사 4xx 0 · 루나 planeH 2.83/planeW 1.20/footY 1.38 · 포즈 tv·bed·window·desk `op=1` + headY + 대사 뱅크 + 링 숨김 · 탭 인사 즉시 기상(greet→wave · 침대 발치) · PC 1440×900. 리포트 `v41260-live-report.json`·`v41260-local-report.json`.
- **알아둘 점** — 빌드 중 먼저 찍힌 404(`luna_routine.js?v=4.12.60`)가 Cloudflare 엣지에 4h 캐시돼 `?v=4.12.60b` 로 분리 → 침대 y 수정 때 내용이 바뀌어 **`?v=4.12.60c`**. 포즈 4종은 산타 룩(12/25까지)이며 12/26 정장 전환 시 루틴은 자동 양보(수트 포즈 4종은 후속).

## v4.12.59 🚀 신기능 4종(왜 움직였나 · 내 포트폴리오 · 기업·재무(E) · 점수 없는 AI 브리핑) + 산타 모자 맞춤 로고 + ● LIVE · 장 상태 칩 + 뉴스 3분 갱신 + 소라 16:20 마감 검수 7건 전수 수정 (2026-12-24 · 워커 v1.10.15 · sw ml-v4.12.59g)

![v4.12.59 라이브 — 홈 머리: 산타 모자 맞춤 로고 · ● LIVE · 국장 마감(초록 점) · 상단 리본 '🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요' (390×844)](screenshots/v41259-live-home-header.png)
![v4.12.59 라이브 — 리본 탭 → '🔧 실시간 서버 교체 진행 중 · 잠시 불안정할 수 있어요' 안내 모달(새 기능 5개 요약)](screenshots/v41259-live-modal-notice.png)
![v4.12.59 라이브 — 삼성전자 기업·재무(E): 뭐 하는 회사·지표·증권사 컨센서스(목표주가 460,000원)·재무제표 연간|분기 + (E) 예상](screenshots/v41259-live-company-info.png)
![v4.12.59 라이브 — 삼성전자 점수 없는 AI 브리핑: 왜 움직였나 한 줄(-958억) · 뭐 하는 회사·밸류 · 실적 요약(연간·분기+예상)](screenshots/v41259-live-stock-brief.png)
![v4.12.59 라이브 — 💼 내 포트폴리오(로컬 저장 · 실시간 평가손익 · 비중 막대)](screenshots/v41259-live-portfolio-list.png)
![v4.12.59 라이브 — 포트폴리오 공유 카드(금액 숨김) — 하단 박스 '3종목 · 비트코인 74.0% · 비트코인 +62.36%' 중복 접두 제거](screenshots/v41259-live-portfolio.png)
![v4.12.59 라이브 — VIX 카드 0.00% 제거: 실시간이면 실제 등락률(-0.45% · 17:40 기준), 전일 종가 스냅샷이면 실제 전일 대비(-9.63% · 12.23 전일 종가) 또는 등락률 숨김](screenshots/v41259-live-vix-fixed.png)
![v4.12.59 라이브 — 뉴스 탭 '3분 자동 갱신 · 17:46 업데이트' (초 카운터 없음)](screenshots/v41259-live-news-3min.png)

- **① Block 1 · 신기능 4종 통합** — `work_v41258/` 독립 모듈 4종(`ml_why_moved.js` · `ml_portfolio.js` · `ml_company_info.js` · `ml_stock_brief.js`) 편입 + 워커 **`/company/:mkt/:code`**(KR·US 네이버 금융 연간/분기/종합 · US 리우터스 코드 자동 해석 · 6시간 Edge Cache · KV 쓰기 0 · CORS `https://marketlive.kr`) → **v1.10.15** · 공개 라우트 no-script 4줄 추가(총 57 = no-script 56 + `marketlive.kr/*` 1) · 종목 상세: 상단 `💬 왜 움직였나` 카드 + `🏢 기업·재무` + `🤖 점수 없는 AI 브리핑`(옛 `/100` 점수 카드 대체) + 목록 행 `왜 움직였나` 한 줄 pill + 홈 `💼 내 포트폴리오`(기기 localStorage만 · 서버 전송 0) · 공유 카드 하단 박스 중복 접두(`최대 비중 비트코인 50.7%` → **`비트코인 50.7%`** / `최고 수익률 SK하이닉스 +20.51%` → **`SK하이닉스 +20.51%`**) 수정.
- **② Block 2 · 상단 리본 = 실시간 서버 교체 안내** — **`🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요`**(정정 이력: '개통 완료!' → 사용자 지시로 금지 → 이전 문구 그대로 복원 · 공개 문구에 '2초'·내부 이름 없음) · 닫기 키 `mlx.ribbonDismissed.srv2` → **`.srv3`** · 리본 탭 → **`🔧 실시간 서버 교체 진행 중 · 잠시 불안정할 수 있어요`** 안내 모달(빠른 실시간 시세 · 왜 움직였나 · 내 포트폴리오 · 기업·재무 (E) · 점수 없는 AI 브리핑 5개) · 오른쪽 ❄️/🎵/✕ 유지 · 320px 글자↔도크 겹침 0(padding 75px).
- **③ Block 3 · 산타 모자 맞춤 로고** — `downloads/logo-santa-hat-fitted-v1.png` → `assets/logo-santa-2026.webp`(192×192 · 5.1KB) · 기울어진 떠 있는 `.mlx-hat` SVG·스파클 제거 → 헤더 브랜드 `<img>` src 교체(12/24~12/31 23:59:59 KST · 1/1 00:00 자동 원복 · `data-mlx-orig` 보관).
- **④ Block 4 · 좌측 상단 상태 필** — `● HH:MM:SS 갱신 · 자동` 중복 시계 제거 → **`● LIVE · 국장 마감`**(초록 점 · SSE `mode==='sse'`일 때만) / 폴백이면 호박 점 **`자동 · 국장 마감`**(연결 안 됐으면 LIVE 표기 안 함) · 세션 판정 `krStatusSession()`(09:00~15:30 국장 장중 · 18:00~06:30 야간·미장 · 주말/공휴일 휴장 · 그 외 국장 마감) · 1초마다 반영.
- **⑤ Block 5 · 뉴스 3분 자동 갱신** — `NEWS_AUTO 60000` → **`180000`** · `N초 전`·`60초마다 자동 갱신` 카운터 제거 → **`3분 자동 갱신 · 17:46 업데이트`**(HH:MM 정적 · 출처 오류만 표시).
- **⑥ Block 6 · 소라 16:20 마감 검수 7건(P1×3 + P2×4) 전수 수정**
  | # | 항목 | 수정 | 라이브 실측 |
  |---|---|---|---|
  | P1-1 | 반도체 값-배지 불일치 | `nxtPxMatch(it)` — 표시가(q.p)가 NXT 체결가(q.nx.p, ±0.5)일 때만 `NXT 애프터/프리` 배지, 다르면 `KRX 종가`(marketState·krBasisChipOf·krStkRowHtml·stkPaintQuotes·krSearchTag·캡처 배지) | 삼성전자 183,800원 `NXT 애프터`(q.p=nx.p=183,800) · 하이닉스 1,178,000원 · 한미반도체 164,900원 — 불일치 0 |
  | P1-2 | 수급 확정/잠정 단일화 | `mlFlowConfirmed()`(장 마감 + KIS 값 5분 안정 `trFinalSettled` 둘 다) · `mlFlowSnap()`(홈과 같은 KIS 스냅샷) · 홈 캡션·배지 `장마감 · 잠정 (17:39 기준)` · `v483_report.js` `flowStateOf/flowTagOf/applyLiveFlow` — 리포트 표 캡션·요약 불릿·본문 수치를 같은 스냅샷으로 치환, 확정 아니면 `12.24 잠정 (HH:MM 기준)` | 홈 `장마감 · 잠정 (17:39 기준)` = 리포트 `투자자별 수급 · 12.24 잠정 (17:39 기준)` 코스피 -4,097 / +15,420 / -11,797 · 요약 불릿 `코스피 외국인 4,097억원 순매도 · 기관 15,420억원 순매수 · 개인 11,797억원 순매도` · '확정' 0건 |
  | P1-3 | VIX `0.00%` 3회차 | CNBC `change='UNCH'` → `q.unch` 플래그(보합 아님 = 직전 정규장 종가 스냅샷) → `vixView` live 제외 → CNBC 일봉(직전 두 거래일 종가)으로 **실제 전일 대비 등락률** 계산(`VIX_PREV_KEY` 캐시 · 라벨 날짜는 실제 마지막 봉 날짜) · 못 구하면 `vixShowPct`가 `%` 통째로 숨김(비실시간 0.00% 금지) | 실시간: `15.61 · -0.45% · 12/24 17:40 기준` · UNCH 스냅샷: `15.68 · -9.63% · 12.23 전일 종가` — 두 상태 모두 `0.00%` 0건 |
  | P2-4 | ETF NAV 기준일 모순 | `navBasisTxt(navDate)` — 오늘 KST면 `당일 NAV(12/24)`, 아니면 `전일 NAV(MM/DD)` (행 칩·툴팁·상세 통계) | KODEX 200 `괴리율(당일 NAV(12/24) 기준) -0.02%` · 툴팁 `시세 vs 당일 NAV(12/24)` |
  | P2-5 | 마감 후 '실시간' 라벨 | 홈 섹션 제목 `#hTrendTitle` 세션 연동(`📊 투자자 매매동향 · 마감 기준`) · 랭킹 부제 `rkNoteClosed`(`마감 기준 · 네이버·한투`) — 해외/코인 실시간 라벨 유지 | `📊 투자자 매매동향 · 마감 기준` · `마감 기준 · 네이버·한투 · 17:39 기준` · '실시간 투자자 매매동향' 0건 |
  | P2-6 | 미장 상세 헤더 시간외 배지 | `usExtBadge(it, q)` — 미국 정규장(09:30~16:00 ET) 밖이면 가격 옆 `.d-ext` 배지(`프리마켓`/`시간외`/`24H`/`휴장` · CNBC `curmktstatus` 우선, ET 시계 폴백) + 상태 칩도 같은 라벨 | 엔비디아 `$140.81 달러 [프리마켓] ▲ 5.88 +4.36% · 프리마켓` |
  | P2-7 | US TECH 100 홈 카드 형식 | `HOME_BOARD`에 `nqf` 추가(`esf` 바로 뒤 · 11장) — US 500과 같은 `선물추종·CFD` 부제·⏱ 지연 배지 | `US TECH 100 · 선물추종·CFD 27,915.10 ▲ 50.10 +0.18% ⏱ 1분 지연` = US 500과 같은 형식 |
- **⑦ v4.12.58 요약(같은 날 오전)** — 실시간 SSE 직결(7채널 · CF 폴링 자동 절감 — 라이브 60초 창 **1~2건/분** · `<= 5건/분`) · 가격 변동 플래시 0.35초 · VIX 전일 종가 단일 라벨 · 리포트 원/달러 % 표기 · 워커 v1.10.14.
- **버전** — 워커 **v1.10.15**(`/health`: `v 1.10.15 · site 4.12.59 · d1 true · keys true`) · 사이트 **v4.12.59**(`index.html` ?v=4.12.59 · `app.js?v=4.12.59d` · `ml_xmas.js?v=4.12.59e` · `sw.js ml-v4.12.59g` · `app.js` VERSION · `v480 VERSION/ASSET_V/NOTICE_LATEST 4.12.59` · `v483 4.12.59`) · 패치노트 최상단 v4.12.59(4개국어 · '교체 진행 중' 문구 · '2초'·내부 이름 없음).
- **검증** — 정적 **13/13 PASS**(`tests/verify_v41259.py`) · 라이브 **29/29 PASS**(FAIL 0 · SSE `mode sse` · CF 1~2건/분 · JS 예외 0 · 자사 4xx 0) · 포트 정보 `v41259-live-report.json`.
- **실시간 동작 확인(17:37~17:39 KST)** — SSE `kr_stk` 37프레임/90초: 삼성전자 183,800↔183,900 · SK하이닉스 1,178,000↔1,179,000(NXT 애프터 · 상세 헤더 `#dPrice` 실시간 갱신 확인) · US TECH 100·US 500 CFD 1~2분 간격 갱신 · 국내 지수(코스피) 마감·국내 선물 주간장 15:45 마감 후 18:00 야간 개장 전까지 정지(정상).

## v4.12.58 ⚡ rt.marketlive.kr 2초 실시간 SSE 직결 + CF 폴링 자동 절감 + 가격 변동 플래시 0.35초 + VIX 전일 종가 단일 라벨 · 리포트 원/달러 % + v4.12.58b 상단 리본(서버 교체 안내) (2026-12-24 · 워커 v1.10.14 · sw ml-v4.12.58b)

![v4.12.58 라이브 — ⚡ rt.marketlive.kr SSE 직결 + 상단 리본 '이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요'(390×844)](screenshots/v41258-live-sse-home.png)
![v4.12.58 라이브 — ML_RT sse 상태 증명 오버레이(frames/byCh · fresh/quiet · CF 60초 2.0 req/min · 폴백 24.0 대비 −91.7%)](screenshots/v41258-live-sse-console.png)
![v4.12.58 라이브 — VIX 카드 '12.23 전일 종가' 단일 라벨(중복 제거)](screenshots/v41258-live-vix-fixed.png)

- **① ⚡ 2초 실시간 SSE 직결 (`ml_rt_client.js` 신규 · 의존성 0 · 전역 `ML_RT`)**
  - `https://rt.marketlive.kr/stream?ch=futures,inv,kr_stk,kr_idx,heat_kr,heat_us,us` 구독(coin 채널은 제외 — 업비트 WebSocket 직결이 우선이고 delta가 60KB/10초라 모바일 대역폭에 손해, 설계서 §5-3).
  - 재연결 지수 백오프 **1→2→4→8→16→30초**(그 뒤 60초) + `Last-Event-ID`(재연결 시 놓친 delta 재생) · 서버 `ping` 15초 × 2 미수신(25초) 워치독 · `document.hidden` **20초 초과 시 연결 정리**(배터리·대역폭 절약) → 화면 복귀 즉시 재연결(full 스냅샷으로 즉시 채움).
  - 채널별 최신성 `ML_RT.ok(ch)` — 신선한 채널만 기존 CF 폴링을 생략. 값이 안 바뀌어 이벤트가 잠잠한 채널은 릴레이 자체 `/snapshot`(CF 요청 0)으로 `ok:true·ageMs`를 확인한 뒤에만 생략을 이어 가고, 서버가 고장이면 즉시 CF 폴백. 끄기: `localStorage['ml.rt']='0'` + 새로고침.
- **② app.js 연동(최소 diff · 기존 파서 재사용 · 자동 폴백)**
  - `rtApplyFutures/Inv/Naver(×2)/Heat/Us` 6종이 기존 `applyKisFutItems`·`applyInvestingItems`·`applyNaver`·`heatMergeQuotes`·`applyCnbcList`를 그대로 호출해 상태에 병합.
  - `tick()` — SSE `inv` 신선하면 `/investing/futures` 생략 · `loadKisAll(force)` SSE `futures` 신선하면 국내선물 CF 생략(hkfront만) · 네이버 `kr_stk`/`kr_idx` 는 SSE가 실제로 실어 준 코드만 CF 폴링에서 제외(나머지 코드·강제 새로고침은 그대로).
  - `fastTick()` — SSE `futures` 신선하면 5초 CF 폴링을 끄고 세션 표기·스파크 보강용 **120초 metaOnly 1회**만 · 국내주식 상세 5초 폴링도 SSE가 그 종목을 실어 주면 생략 · 히트맵 `heat_kr/heat_us` 신선하면 8초 CF quotes 폴링 생략.
  - `applyCnbcList` 에 로컬 수신 시각(`_rx`)·SSE 표시(`_rt`) 스탬프 → relay `us`가 더 신선한 직접 CNBC 값(22초 이내)을 덮지 않음.
- **③ 가격 변동 플래시 0.35초** — 홈 퀵카드·전광판·관심·목록·상세 가격 칸이 **실제 숫자가 바뀔 때** 한국 색감(빨강↑/파랑↓)으로 0.35초 은은하게 반짝(`flUp/flDown` keyframes `var(--up)`/`var(--down)` · `flashEl` 380ms 정리 · `prefers-reduced-motion` 존중).
- **④ v4.12.57 눈검수 2건** — VIX 카드 캡션 `전일 종가 · 12.23 전일 종가` 중복 제거 → 단일 **`12.23 전일 종가`**(굵게) · 리포트 요약 불릿 원/달러 등락 `(-1.83)` → **`(-0.14%)`**(워커 `rptPct(f.fx.pc,2)` + `v483 normalizeReport`가 저장분도 렌더 전 치환).
- **⑤ v4.12.58b 🔧 상단 리본(사용자 긴급 지시 15:59 KST)** — `🔧 이용자 증가로 실시간 서버 교체 중 · 잠시 불안정할 수 있어요` · 오른쪽 ❄️/🎵 버튼 그대로 · 닫기 키 `mlx.ribbonDismissed` → **`mlx.ribbonDismissed.srv1`**(오늘 이미 닫은 사용자에게도 새 공지 노출) · 모바일 320~430px 에서 도크와 겹침 0·말줄임 0 이 되게 여백/글씨 미세 조정 · `ml_xmas.js?v=4.12.58b` · sw `ml-v4.12.58b`.
- **⑥ 워커 v1.10.14** — 리포트 요약 원/달러 % 통일 · `/health` `v 1.10.14 · site 4.12.58` · Cloudflare no-script 라우트 `marketlive.kr/ml_rt_client.js*` 추가(총 **53개** = no-script 52 + `marketlive.kr/*` 1).
- **⑦ 릴레이 Caddy 수정(서버 코드 무변경 · 1줄)** — `encode zstd gzip` 이 `text/event-stream` 을 zstd로 버퍼링해 **브라우저 EventSource에 이벤트가 전달되지 않던 문제**(실측: `--compressed` 스트림 0바이트) → Caddyfile에서 `/stream` 만 압축 제외(`@noenc not path /stream`). `/health`·`/snapshot` JSON 압축은 유지 · VM `/etc/caddy/Caddyfile` 반영 후 `caddy validate` OK·reload.
- **검증** — `tests/verify_v41258.py` — 로컬 **32/32 PASS**(정적 17 · CF 라우트 1 · 로컬 모의 SSE/폴백 14) · 라이브 **22/22 PASS**(FAIL 0).
  - 로컬 모의 SSE(실데이터 스냅샷 기반 HTTPS SSE): 연결·7채널 full + futures/kr_stk/heat_kr/us delta 병합 · **플래시 fl-up 발동** · 12초 창 네이버 0·investing 0·`/kis/futures`≤1(metaOnly 1회) · 29초 창 `/kis/futures`≤1 유지 + `/snapshot` 확인 · SSE 차단 시 CF 자동 폴백(15초 창 `/kis/futures`·네이버·investing 재개) · 리본 겹침 0/말줄임 0/닫기 키 srv1 · VIX 단일 라벨 · 리포트 `(-0.14%)`.
  - 라이브(390×844): EventSource `https://rt.marketlive.kr/stream` **mode sse · alive · hello** · **15초 동안 12프레임**(kr_stk 7 · inv 1~2 · us 2 · heat_kr 1 · futures 0~1) · 7채널 full 모두 수신 · applyErrs 0 · **홈 CF 워커 요청 60초 실측 2.0건/분**(`/kis/hkfront` 1 + `/coin/tickers` 1) vs **같은 시각 SSE 차단 폴백 24.0건/분**(proxy 12 + investing 6 + kis/futures 4 + 2) → **−91.7%** · v4.12.56 실측 33.0건/분 대비 **−93.9%** · 잠잠 확인 `/snapshot` 4회로 futures·kr_idx fresh 유지 · **JS 예외 0 · 자사 4xx 0 · 빈 카드 0**.
  - 스크린샷: `screenshots/v41258-live-sse-home.png` · `v41258-live-sse-console.png` · `v41258-live-vix-fixed.png` · 리포트 `v41258-local-report.json` · `v41258-live-report.json`.
- **배포** — 워커 **v1.10.14**(`/health`: `v 1.10.14 · site 4.12.58 · d1 true`) · 사이트 **v4.12.58 / v4.12.58b~e**(`index.html` ?v=4.12.58 · `ml_rt_client.js?v=4.12.58e` · `ml_xmas.js?v=4.12.58b` · `sw.js ml-v4.12.58b` · `app.js` VERSION · `v480 VERSION/ASSET_V` · `v483 4.12.58`).
- **남은 것** — `rt.marketlive.kr` SSE 완전 안정 확인 뒤 v4.12.59에서 상단 리본을 `⚡ 2초 실시간 서버 개통 완료!`로 교체(4개 신규 모듈과 함께) · 릴레이 `futures` 에 `sess/lastTradeAt/spark` 가 없어 120초 metaOnly CF 보강으로 유지 중(서버 코드는 건드리지 않음).

## v4.12.57 🔥 인기 테마 TOP 20 공유 카드 2열 + 소라 14:00 장중 검수 13건 전수 수정 + 2열 목록 캡처 좌우 대칭 (2026-12-24 · 워커 v1.10.13 · sw ml-v4.12.57)

![v4.12.57 라이브 — 🔥 인기 테마 TOP 20 공유 카드(좌 1~10 · 우 11~20 · 1440×1706)](screenshots/v41257-live-cap-theme-top20.png)
![v4.12.57 라이브 — 급등률 TOP 30 캡처(좌 1~15 · 우 16~30 · 547원 정수 · 신규상장 배지 · 1440×1798)](screenshots/v41257-live-cap-rank-2col.png)
![v4.12.57 라이브 — 국장오후(13:30) 리포트: 수급 '잠정 (13:30 기준)' · 국내 반도체 '13:30 현재가 (KRX 장중)' · SOX KPI=상세 9,831.26 (PC 1280)](screenshots/v41257-live-report-intraday.png)
![v4.12.57 라이브 — VIX '12.23 전일 종가' + 원/달러 기준가 단일 스냅샷 (390)](screenshots/v41257-live-home-vix-fx.png)
![v4.12.57 라이브 — 캘린더 12/24 미국 증시 조기 종료(13:00 ET = 12/25 03:00 KST) (390×844)](screenshots/v41257-live-calendar-xmas.png)
![v4.12.57 라이브 — 패치노트 최상단 v4.12.57 (390×844)](screenshots/v41257-live-patchnotes.png)
![v4.12.57 라이브 — 코인 USDS·SKY '검증 중' 격리 + 근거 배지 (390×844)](screenshots/v41257-live-coin-quarantine.png)
![v4.12.57 라이브 — 수급주체별 상위 캡처 2열(초 1~15 · 우 16~30 · 1440×1856)](screenshots/v41257-live-cap-flow-2col.png)

- **① 인기 테마 공유 카드 (오빠 직접 제보)** — `v480_widgets.js` `themeListCardCanvas`
  - `slice(0,12)` → **최대 20개 전부** · 13개 이상이면 **좌 1~10 · 우 11~20 대칭 2열**(W 640 · S 2.25 → **1440px** · 4:5~). 12개 이하 1열(1080px) 유지.
  - 제목: `o.label` 선두 🔥/⭐/공백 제거 후 인기 → **`🔥 인기 테마 TOP 20`**, 그 외 `🔥 {이름} 테마 TOP {n}`(20 미만은 `🔥 {이름} 테마 ({n})`).
  - 부제: **`표시 20 / 전체 20개 테마 · 등락률순 · 14:53 기준`** — 표시 수 = 실제 그린 행 수. 공유 문구도 20행 전부.
- **② 소라 P0-1 국장오후 리포트 라벨 모순** — `v483_report.js` `rptPhase(rep)` + 워커 `rptFixPhaseLabels`
  - 장중(`facts.marketPhase==='open'`)이면 수급 **`12.24 잠정 (13:30 기준)`**, 국내 반도체 **`13:30 현재가 (KRX 장중)`** — 마감(`closed`) 뒤에만 `확정`·`KRX 정규장 종가`.
  - SOX KPI와 상세가 같은 `metrics.value` 문자열을 그대로 사용 → `9,831.26` vs `9,831.27` 불일치 제거.
  - 홈 수급 캡션도 장중 `HH:MM 장중 잠정`. 워커: `rptFixPhaseLabels`가 **저장된 13:30 리포트**(조회 시) 문장의 `확정`/`KRX 정규장 종가`/`투자자별 수급 (…)`를 잠정 라벨로 정정 · AI 프롬프트에 장중 라벨 규칙 추가. 라이브 재현: `투자자별 수급 (잠정 · 네이버 금융·한투 KIS · 13:30 KST 기준)` · `확정` 0건.
- **③ P1-1 VIX 전일 종가** — `vixBasisTxt(q)` · 미니 캡처 `at: q.ts||0 + qdate`
  - 홈 VIX 카드: `-9.63% · 전일 종가 · 12.23 전일 종가 · CBOE·CNBC · 0~40 구간` — 실시간 ts(5분 이내)일 때만 `HH:MM 기준`. 캡처 카드도 캡처 시각(Date.now())을 기준처럼 쓰지 않음 · `index.html` 안내문 수정.
- **④ P1-2 홈 핵심 카드 4~5분 stale**
  - 원인: 워커 `intradaySnapshot()`의 **4분 스로틀**(`Date.now()-st.at > 4*60*1000`) + 클라 수급 타이머 120초 → `14:00 기준` 고정. → **워커 60초 샘플 + 클라 60초**(화면 볼 때만)로 복구.
  - **지연 배지**: `trLagSpan(hm)` — 수급 배지·시장 카드·요약 캡션에 `⏱ N분 지연`, 홈 퀵보드 타일에 `⏱ N분 지연`(장중 + 시세 ts 60초↑), 24H `ovLagMin` 임계 120초→**60초**.
  - 첫 로딩 빈값 `–` → **`집계 중`**(퀵보드·티커).
- **⑤ P1-3 원/달러 단일 스냅샷** — `fxSnap()`/`fxBasisText()` · 홈 `#hFxBasis`
  - 홈·환율·관심·김프가 **같은 `state.quotes.usdkrw`**(값·기준가·기준시각·출처) 사용. 기준가 정의 명시: `기준가 = CNBC 전일 종가(서울외국환 고시와 ±1원 차이 가능)` + 기준시각 + 지연. 환율 탭 기존 배너도 같은 문구.
  - 김프 위젯: 글로벌 입력을 **홈 BTC 카드와 같은 OKX BTC/USDT**(없으면 Coinbase → Yahoo)로 통일 + `글로벌 OKX BTC/USDT · HH:MM 기준` 출처 줄 · 캡처 카드에도 출처.
- **⑥ P1-4 코인 USDS·SKY 격리** — `COIN_VERIFY_HOLD` + `anomOf hold`
  - 기본 목록 0건 · 접힘 `⚠ 가격 검증 중 142종`에 포함 · **`⚠ 검증 중`** 배지 + 근거: `교차가격 검증 보류 · OKX USDS와 동일 자산 여부 확인 전 + 업비트 투자주의(가격 급변·입금 급증) · 가격 검증 중`(SKY: 입금 급증).
- **⑦ P1-5 CFD 출처** — `cfdSrcTxt(q)` · `listFootSrc()`
  - 탭별 푸터: 선물 탭 `…미국 지수 선물추종(CFD US 500·US TECH 100·US 30)은 인베스팅닷컴 CFD 기준이에요.` (기존 '해외는 CNBC' 오표기 제거) · 기준 줄 `인베스팅닷컴 CFD · HH:MM:SS · 실시간/지연 N분` · 캡처 배지 `인베스팅닷컴 CFD · 실시간` · US 500/US TECH 100 이름·선물추종(CFD) 유지, 선물/계약월 표기 없음.
- **⑧ P2 6건**
  - **P2-1 뉴스**: 상태줄 `60초마다 자동 갱신(뉴스 탭 보는 동안) · 마지막 갱신 HH:MM:SS KST · N초 전`(+`⏱ N분 지연`) · 핫이슈 `이슈 135건 · 기사 290건(종목 뉴스 포함)` + title `핫이슈 보드는 뉴스 목록 161건(48시간) + 종목별 뉴스 126건을 합친 풀…` · 랭킹 시계도 `⏱ N분 지연`.
  - **P2-2 캘린더**: `data/official.json` + `data/calendar.json`에 **2026-12-24 `미국 증시 조기 종료 (13:00 ET = 12/25 03:00 KST)`**(NYSE-조기종료 · ★★☆ · 크리스마스 이브 13:00 ET · 애프터 17:00 ET) — `fetch_calendar.py` 재실행에도 official 병합으로 유지.
  - **P2-3 채권**: 실제 CNBC 피드 갱신(90분 이내)이면 **`실시간`**, 휴장/지연이면 마감. 행에 `12/24 00:15 ET 기준` 병기 · 상세에 시장 상태·기준일.
  - **P2-4 패치노트**: `NOTICE_LATEST = '4.12.57'` · 최상단 v4.12.57 · v4.12.42~57 항목 12건 추가(4개국어).
  - **P2-5**: 공매도 `공매도 12.23 거래일 기준` + `현재가 등락` 분리 · `거래대금(KRX 단독)`(NXT 제외 title) · DRAM `DDR5 모듈/낸드 2026-12-14 · ⏱ 10일 지연`(헤더 `항목별 발표 기준일`) · 리포트 문단도 `12.14 · 10일 지연 발표`.
  - **P2-6**: 워커 `/ranking/kr` rows에 `listedAt`(stkKrRaw 맵) 주입 → 홈 랭킹 위젯 `신규상장` 배지 · 급등률 캡처 `0158J0 · KOSDAQ · 신규상장` · 김프 출처 통일 · 24H 60초 지연 배지.
- **스티어링(2열 캡처 전면 전환)** — `rk100CardCanvas`(상한 30=15+15 · 25개면 24=12+12 · W 640→1440 · KRW 정수 `547원`) · `capListCard`(더보기 목록 상한 30 · 좌우 대칭 · wide 640/S2.25 · `capShell(H,title,sub,{W,S,pad})`) · `capFlowTabImage`(30행 → 2열 15+15). **2열 캡처 전수 감사**:

| 캡처 카드 | 열 | 최대 행 | 상한 | 비고 |
|---|---|---|---|---|
| 테마 목록 `themeListCardCanvas` | 2 (≤12개 1열) | 10+10 | 20 | 인기 20 → 20 전부 · 1440px |
| 급등/급락/거래대금 `rk100CardCanvas` | 2 (≤12개 1열) | 15+15 | 30 | 25개면 24(12+12) · 1440px |
| 주식/ETF/코인/공매도 더보기 `capListCard` | 2 (≤6개 1열) | 15+15 | 30 | 1440px · 짝수 보정 |
| 수급주체별 상위 `capFlowTabImage` | 2 (≤12행 1열) | 15+15 | 30 | 1440px |
| 뉴스(10)·캘린더(≤12)·시장/코인 1열 등 | 1 | ≤12 | — | 대상 아님 |
| 섹터/테마 관련주 `stocksCardCanvas`·`sectorCardCanvas`·`rankCardCanvas` | 2 | 5~10+ | 유지 | 이미 대칭 |

- **배포** — 워커 **v1.10.13**(`/health`: `v 1.10.13 · site 4.12.57 · d1 true`) · 사이트 **v4.12.57**(`index.html` ?v=4.12.57 · `sw.js ml-v4.12.57` · `app.js` VERSION · `v480 VERSION/ASSET_V` · `v483 4.12.57`).
- **검증** — `tests/verify_v41257.py` — **로컬 43/43 PASS · 라이브 26/26 PASS(FAIL 0)** · JS 예외 0 · 자사 4xx 0 · 홈 수급 자동 갱신 65초 창에서 60초 주기 재요청 확인 · 실시간 주기(`/kis/futures` 5초 · 네이버 10초 · investing 10초 · 히트맵 8초) 유지.

## v4.12.56 🥊 스트레스 풀기 최신본(물리·연속성·겹겹이 유리창) + 💸 0원 다이어트(CF 체감 0% 낭비 제거) (2026-12-24 · 워커 v1.10.12 유지 · sw ml-v4.12.56)

![v4.12.56 라이브 — 🥊 스트레스 풀기 허브 10종 (390×844)](screenshots/v41256-live-stress-hub.png)
![v4.12.56 라이브 — g6 하한가 유리창: 4겹째 유리 · 누적 3겹 파괴 · 콤보 x12 (12연속 탭 120ms · DEAD_BLOCK 0)](screenshots/v41256-live-g6-layers.png)
![v4.12.56 라이브 — g3 공매도 고래 샌드백: 왼쪽 탭 → 고래 오른쪽(+x) 이동](screenshots/v41256-live-g3-punch.png)
![v4.12.56 라이브 — 홈 정상 (v4.12.56 · 폴링 33.0건/분 · JS 예외 0)](screenshots/v41256-live-home-ok.png)

- **🥊 스트레스 풀기 = `work_stress_game/ml_stress_game.js` 최신본 교체** (`projects/chartlive-site/ml_stress_game.js` · sha256 `d77d6d77…` 일치 · 216,688B)
  - **물리·방향·작용반작용 교정** — 왼쪽 탭 → 오른쪽 이동 · 오른쪽 탭 → 왼쪽 이동 (g1 봉 넉백·tilt·파편, g2 키캡, g3 고래 `squashSide`/`dx`/카메라 `kickX`, g4 flyDir, g5 찢기 법선, g8 반사 벡터, g9 반동, g10 흡입 등).
  - **10종 전수 연속성(끊김 0%)** — 빠른 연속 입력에서 DEAD_BLOCK 0건 (전환 대기 0ms 승격·스폰 즉시 보충).
  - **g6 겹겹이 다층 유리창** — 항상 앞 1겹 + 뒤 3겹(`layers=4`), 5타 와장창 후 0ms 즉시 승격, 12연속 탭(120ms) → 3겹 연속 파괴·콤보 x12 · DEAD 0.
  - 라이브 실측 — g3 왼쪽 탭 → `dx` +13.1ms→+55.9px 오른쪽(반동 kickX −1.2) · 오른쪽 탭 → −7.1→−46.2px 왼쪽(kickX +1.2) · g6 layers 4 · 12탭 destroyed 3 · bestCombo 12 · DEAD 0.
- **💸 0원 다이어트 — 클라우드플레어 체감 0% 낭비만 제거 (선물·현물 실시간 주기 100% 유지)**
  - **#3 short-route no-script 라우트 10개 추가** — `ml_fortune.js*` `ml_stress_game.js*` `ml_xmas.js*` `fortune/*` `heatmap/*` `kimp/*` `liquidation/*` `lotto/*` `night-futures/*` `paper-trade/*` 를 `script: null` 로 추가 (zone routes 42 → **52** = no-script 51 + `marketlive.kr/*`→`marketlive-short-route` 1 · 기존 라우트 삭제 0 · 10개 경로 라이브 200 확인).
  - **#5 비가격 60초 → 120초** — `app.js` `SRC.short`/`SRC.nxt` 120000 · `run('nxt')` 장중 floor 120000 · 매매동향(`/kis/trend/market`×3)·경제 캘린더(`/investing/calendar`) `setInterval` 120000 ×2 · `v483_report.js` `loadAuto` 120e3.
  - **#6 비선물 30초 → 60초** — `SRC.coinall` 60000 · `/kis/hkfront`(항셍 선물) 60초 스로틀(`KIS_OS_MIN_MS`) · `v480_widgets.js` 랭킹 위젯 30e3 → 60e3.
  - **#7 화면 밖 위젯 타이머 정지** — `v480_widgets.js` `offscreenGuard()` (IntersectionObserver · `rootMargin: 120px 0px` · 미지원/실패 환경은 '항상 보임' 안전 폴백 · 다시 들어오면 마지막 갱신이 주기를 넘겼을 때만 즉시 1회 갱신) → 랭킹·섹터/테마·투표 3위젯 `__guard.tick()`.
  - **#8 모의투자 `document.hidden` 가드** — `ml_paper_trade.js` `startFeeds()` 의 주식/코인 폴링·WS 보충 타이머 + 차트 갱신 루프에 `document.hidden` 스킵 추가 · 탭 복귀(`visibilitychange`) 시 즉시 1회 갱신 · 포그라운드 주기(3초/8초/20초) 그대로.
  - **#10 `/kis/futures` 중복 2연발 방지** — `loadKisFutures()` 에 in-flight 락 + 직전 요청 시각(1.5초) 공유(`kisFutDedup`, 같은 키 묶음이면 skip) · `fastTick` 5초 주기 그대로 · `loadKisAll` 의 2배치(3종→나머지)는 정상 유지.
  - ⛔ **실시간 주기 미변경** — `/kis/futures` 5초 · 네이버 국장 주식·지수 10초 · `/investing/futures` 10초 · 히트맵 `/heatmap/quotes/*` 8초 · 업비트 WebSocket · 모의투자 포그라운드 체결/호가.
- **검증** — `tests/verify_v41256.py` — 로컬 **21/21 PASS**(정적 11 · CF 라우트 3 · 로컬 브라우저 7) · 라이브 **14/14 PASS**(FAIL 0) · 라이브 홈 1클라이언트 60초 실측 **33.0건/분**(다이어트 전 실측 52.6건/분) · `/kis/futures` 13회/60초(5.4초 간격 · 중복 0) · `/investing/futures` 10.02초 · 네이버 12회/60초 · JS 예외 0 · 자사 4xx 0 · 워커 v1.10.12 무변경.

## v4.12.55 🤖 트레이딩룸 '실사 루나' 복귀(투명 컷아웃 빌보드) · 🌐 24H 해외가 초기 stale 격리 (2026-12-24 · 워커 v1.10.12 유지 · sw ml-v4.12.55)

![v4.12.55 라이브 — 트레이딩룸에 선 진짜 실사 루나(산타룩 컷아웃 빌보드 · 발밑 그림자·시안 링·이름표 · 390×844)](screenshots/v41255-live-trading-luna-real.png)
![v4.12.55 라이브 — 트레이딩룸 실사 루나 PC(1440×900)](screenshots/v41255-live-trading-luna-real-pc.png)
![v4.12.55 라이브 — 트레이딩룸 캡처 카드에 실사 루나(1080×1400)](screenshots/v41255-live-cap-trading-real.png)
![v4.12.55 라이브 — 24H 해외가 fresh 로딩(24H LIVE · 미니 헤드라인 3종)](screenshots/v41255-live-24h-fresh.png)
![v4.12.55 로컬 — 24H 캐시+실패 시 '직전 참고' 격리(지연 수신 · 61분 지연 · 미니/캡처 제외)](screenshots/v41255-local-24h-cache.png)

- **🤖 트레이딩룸 루나 = 홈 화면의 그 실사 루나로 복귀** (사용자 지적 *"트레이딩룸에 루나 왜 여자캐릭으로 바꿔놨어 ㅠ 루나 실제 모습으로 해라니깐.."*) — v4.12.51 의 인형 3D 캐릭터(`tr3BuildLunaChar`)를 **완전히 폐기**하고, 홈 AI 증시비서 영상(`luna-seamless.mp4`)과 같은 원본(산타룩 실사 생성본)의 크로마 누끼에서 뽑은 **투명 WebP 컷아웃 3종**을 `tr3BuildLunaBillboard` 로 세웠다.
  - `assets/luna-tr-santa.webp`(서 있기 280×660) · `luna-tr-santa-wave.webp`(손 흔들기 280×660) · `luna-tr-suit.webp`(12/26 기본 정장 420×1050) — RGBA · 양 끝 모서리 알파 0 · 초록 스필 despill · 검은 박스/흰 테두리 0 (25KB·27KB·35KB)
  - `PlaneGeometry` + `THREE.TextureLoader` + `MeshBasicMaterial(transparent · alphaTest 0.01 · toneMapped=false)` — `<video>`·`VideoTexture` **0장**(트레이딩룸 `vids 0`) → 폰·PC 어디서나 100% 깨끗한 알파 · 홈과 같은 색.
  - **빌보드(Y축만 카메라 쪽)** — `atan2(camera.pos − 루나)` 로 따라보고 가까우면 플레이어 쪽으로 살짝 · 발밑 접촉 그림자 + 시안 링 · 걷기 바운스 · 호흡 미세 스케일 · 인사(wave/greet)·말하기(talk) 때 **손 흔들기 실사 프레임** 전환 · 댄스 한 바퀴 스핀 · 하트/동전 이펙트 유지.
  - 키: 컷아웃 기준 **≈1.84m**(주인공 ≈1.78m 와 자연스러운 성인 비율 · `planeH 1.90` · `footGap` 로 발바닥 y=0 밀착 · 스프라이트 0.81×1.90m).
  - 12/1~12/25 산타 ↔ **12/26~ 기본 정장 자동**(`lunaOutfitKind` · `localStorage ml.v480.lunaOutfit` 수동 override) · 10스팟 자유 보행(1.55m/s) · 탭 레이캐스트 → AI 비서 시트 · 공유 캡처(`snapCard`, 1080×1400)에 실사 루나 포함 · 방을 떠나면 텍스처·재질·지오메트리 dispose.
- **🌐 24H 해외가 초기 stale 값 격리** (v4.12.54 이월 과제 · 소라 QA P2-7) — 예전엔 `ovLoadCache()` 가 저장 캐시를 곧장 `OV.items` 에 넣어, 새 값을 받기 전까지 실시간처럼('61분 지연 07:22 기준' 값이 LIVE·헤드라인에) 보였다.
  - 이제 캐시는 `OV.cache` 대기 보관만 → fresh 확인 전엔 **`불러오는 중`**(스켈레톤 + ⏳ 문구 · `ovFeedKey` `wait`), 워커·OKX 둘 다 실패했을 때만 **`직전 참고`**로 격리(`OV.fromCache`) · fresh 시각 `OV.freshAt` 은 실제 응답(워커 `applyOvRef` · OKX WS 틱)에서만 세팅.
  - 직전 참고 모드: LIVE 승격 0(`지연 수신`)·카드 상단 경고 배너(**⏳ 직전 참고값 · HH:MM 기준 (N분 지연)** + 다시 시도)·목록 흐림·**미니 헤드라인 3종·순위·캡처에서 제외**(`ovFreshItems()` · 캡처는 `실시간 값을 불러온 뒤 캡처할 수 있어요` 토스트).
  - fresh 를 받으면 바로 LIVE·미니 헤드라인 복귀 · 문구 4개국어(`waitT`·`cacheWarn`·`cacheB`·`capWait`) · `.ov-cachewarn`/`.ov-wait`/`.ov-list.is-cache` 스타일.
- **검증** — `tests/verify_v41255.py` — **정적 15/15 · 로컬 30/30(390·1440 · 누적 45/45) · 24H stale 격리 6/6(누적 21/21) · 라이브 35/35(누적 50/50) = 합계 86 PASS · FAIL 0** · JS 예외 0 · 자사·워커 4xx 0. `?v=4.12.55` 전면 범프 · `sw.js ml-v4.12.55`(+ 루나 스프라이트 3종 SHELL) · 워커는 변경 없음(v1.10.12 · site 4.12.54b 유지) · `ml_stress_game.js` 무수정.

## v4.12.54b 🔧 핫픽스 — 섹터 탭 업종 라벨 · 뉴스 캡처 배지 합계 · 모의투자 토스트 · 리포트 중복 괄호 (2026-12-24 · 워커 v1.10.12 · sw ml-v4.12.54b)

- **[🔥 테마 | 🏭 업종] 탭 라벨 분리** — 테마 개수 갱신이 `modeBtns[1]`(업종 버튼)을 덮어써 두 번째 탭이 `🔥 테마 (263)`으로 바뀌던 버그 수정. `data-v="theme"` 버튼만 갱신하고 업종 탭은 실제 업종 수(`🏭 업종 78`)를 표시, 클릭 시 각각 테마/업종 목록 정상 전환.
- **뉴스 캡처 TOP 10 배지 합계** — `국내 + 해외 + 코인 (+ 속보) === 카드 수(10)`로 교정. 영문 원문 제목을 `해외`로 한 번 더 세어 한글 번역 코인 기사가 해외·코인에 중복 산입되던 로직 제거(카드 분류 칩과 같은 기준), 번역 수 칩은 `🌐 영문기사 한글번역 N`으로 분리.
- **모의투자 토스트 위치** — `.mlp-toast` `top:6px → 58px`(모달 헤더 아래, 전체화면은 `safe-area` 보정) → `통합 모의투자` 제목·닫기 가림 0건.
- **리포트 한눈에 보기 중복 괄호** — `flatSumParens`에 인접 반복 괄호 규칙 추가 + `normalizeReport` 전역 적용. `(CFD) (선물추종·CFD 08:38 KST)` → `(CFD · 08:38 KST)`, `(야간) (야간선물 마감 06:00 KST)` → `(야간선물 마감 06:00 KST)`. 워커 결정형 요약의 `(야간)` 접미 중복 제거(v1.10.12).

## v4.12.54 📊 리포트 [한눈에 요약|상세] 대시보드 · 🔥 테마 기본 탭+개미 친화 명칭 · 🎄 크리스마스 에디션 · 뉴스 캡처 10건 · P0 2건+P1 5건+P2 묶음 (2026-12-24 · 워커 v1.10.11 · sw ml-v4.12.54)

- **📊 리포트 대시보드** — 리포트 모달 상단 `[한눈에 요약 | 상세 리포트]` 세그먼트 토글(기본 **한눈에 요약**). 모바일 2×3 KPI 그리드·한눈에 보기·반도체/DRAM 미니 표·한 줄 전략, 폴드/PC 4×2 KPI + 2컬럼 프로 대시보드. 우측 상단 `[📷 이미지 저장]`으로 기존 공유 카드 PNG 직접 저장(중복 괄호 제거·헤드라인 3줄·DDR5 전일 대비 표시). `상세 리포트`는 기존 4섹션 전문 + 복사 버튼 유지.
- **P0-1 KRX/NXT 종가 분리** — 12/23 삼성전자 **180,800원(+1.06%)**·SK하이닉스 **1,177,000원(-0.42%)** KRX 정규장 종가를 리포트·상세·일봉에 통일하고 NXT 프리/애프터는 별도 라벨. 저장된 12/23·12/24 장전 리포트는 워커 `rptErrata` 정정 + `정정 안내` 배지(KV `krx_close_v2` 초기화).
- **P0-2 모의투자 교차·내 계좌 단일 진실 소스** — 10× 전액 롱에서도 `[교차] 합산 청산가` 정상 표시, 10×→20× 토스트·주문 패널·거래내역·내 계좌 100% 일치, `주문가능 = min(예수금, 교차 여유)`, 레버리지 변경은 거래 횟수에서 제외, 청산가 미리보기 줄바꿈 표시.
- **P1 5건** — ① 홈 선물 수급 개장 전 0/0/0 폐기(직전 확정일 폴백+todayPending) ② 개장 전 급등 TOP·히트맵 0.00% 평탄 → `rank_prev_v1` 직전 거래일 스냅샷/`개장 전 미집계` 정직 표기 ③ 속보 토스트 점프칩 가림 방지·동일 사건 중복 차단(6시간 seen)·클릭 시 기사 모달/원문 복구 ④ 유가·금리 등락 기준 차이 한계 명시 ⑤ 코인 HOME·FOLD·STABLE 등 OKX 무상장 종목 `검증 중` 배지·기본 목록 격리.
- **P2 묶음** — AI 비서 답변 📋 복사 버튼(공통 푸터)·화면 이동 후 대화 복원·마감 배지 자연화 / 주식 목록 `전체 N종 중 상위 M종 표시` / 뉴스 칩 합계 설명 / ETF `-0.00%` 정규화·NAV 종가 기준 병기 / 미장 배지 뉴욕 날짜(마감 12/23 ET) / 캘린더 12/24 미국 조기종료 13:00 ET / 공매도 % 열 설명·5초 게임 자산 라벨·날씨 칩 로테이션 툴팁·말풍선 원문 공백 보존.
- **🔥 섹터별 강도 = 기본 탭 [🔥 테마]** — 개미 친화 짧은 이름(`원전`·`방산`·`로봇·피지컬AI`·`밸류업`·`보안`·`전고체`…, 업종은 `통신·이통주`·`상사·무역`·`스마트폰·부품`·`2차전지·전기` 등). 원본 네이버 테마/업종명은 검색(원본+짧은명+초성)·상세 모달 부제로 그대로 보존.
- **📰 뉴스 캡처 TOP 10** — 상한 7 → 10건(원본이 10건 미만이면 있는 만큼), 카드 높이 자동 확장(1050×~2700px).

![v4.12.54 라이브 — 📊 리포트 [한눈에 요약|상세 리포트] 대시보드(모바일 2×3 KPI · 📷 이미지 저장) · 390×844](screenshots/v41254-live-report-summary-m.png)
![v4.12.54 라이브 — 🔥 섹터별 강도 기본 탭 [테마 264] + 개미 친화 짧은 이름(반도체·방산·로봇·피지컬AI·밸류업·HBM) · 390×844](screenshots/v41254-live-sector-themes-m.png)
![v4.12.54 라이브 — 🎄 크리스마스 리본(✕ 왼쪽 ❄️/🎵 인라인) + 눈송이 · 좌하단 플로팅 알약 폐지 · 390×844](screenshots/v41254-live-xmas-m.png)
![v4.12.54 라이브 — 📰 뉴스 캡처 TOP 10(7→10건 확장 · 1050×2590 · 잘림 0)](screenshots/v41254-live-cap-news-10.png)
![v4.12.54 라이브 — ⚖️ 모의투자 교차 10×→20× · 합산 청산가 90,000,000원(-10.0%) · 주문가능 50,000,000원 · 거래 1회](screenshots/v41254-live-paper-cross-fixed.png)
![v4.12.54 라이브 — 삼성전자 상세 · KRX 정규장 세션(12.23 종가 180,800 보정) · 390×844](screenshots/v41254-live-samsung-krx.png)

- **🎄 크리스마스/연말 에디션 통합** — `ml_xmas.js`(리본·눈송이·로고 산타모자) + `assets/xmas-cafe-jazz.mp3`(카페 재즈, 클릭 시 로드·기본 OFF). 플로팅 ❄️/🎵 알약 폐지 → 시즌 리본 오른쪽 끝(✕ 왼쪽) 컴팩트 아이콘 통합 — 본문 가림 0건. 기간 2026-12-24~12-31 자동, 2027-01-01 00:00 KST 자동 원복.

## v4.12.53 📰 리포트 공유문구 전면 개선(워커 v1.10.10) · 🥊 스트레스 풀기 10종 · 🔮 오늘의 투자 띠별 운세 · /fortune/ SEO 랜딩 (2026-12-24 · 워커 v1.10.10 · sw ml-v4.12.53)

![v4.12.53 개미놀이터 — 미니게임 4장(오늘의 투자 명언 뽑기 · 로또 번호 뽑기 · 🥊 스트레스 풀기 · 🔮 오늘의 투자 띠별 운세) 2열 균형](screenshots/v41253-live-arcade-hub.png)
![v4.12.53 🥊 스트레스 풀기 — 10종 허브(파란봉 때려부수기 · 책상·키보드 박살내기 · 공매도 고래 샌드백 …) · marketlive.kr + 검색 문구](screenshots/v41253-live-stress-hub.png)
![v4.12.53 🔮 오늘의 투자 띠별 운세 — 12띠 카드 그리드 · 오늘의 전체 기운 · 내 띠 칩 · 📸 12띠 카드 저장 / 📋 카톡 복사](screenshots/v41253-live-fortune.png)
![v4.12.53 /fortune/ SEO 랜딩 — 다크골드 템플릿 · 한글 3,003자 · WebApplication·FAQPage JSON-LD · CTA /?nav=fortune · 스크롤 0(닉네임 노출)](screenshots/v41253-live-seo-fortune.png)

- **① 📰 리포트 8종+긴급 공유문구 전면 개선** (`work_report_fix/apply_patch.mjs --write --with-client` · 워커 `v1.10.10` `site 4.12.53`)
  - 워커: `rptSanitizeAi`(문장 정제·이중 괄호 평탄화) · `rptDirectionAudit`(방향·자기모순 감사) · `rptServeReport`(모든 서빙 경로 정제본) · `rptSystemPrompt`/`rptShareText` 교체 · `rptAiGenerate` 숫자/방향 게이트 · `rptBuild` 저장 직전 정제.
  - 클라: `v483_report.js shareTextOf()` — 서버 `shareText` 우선(구 재조합은 폴백).
  - 2026-12-23 `usclose` · 2026-12-24 `pre` `refresh=1` 재생성: `shareText` 1,396자(usclose·AI mistral 통과) · 1,428자(pre·결정형) · `…` 0 · 이중 괄호 0 · 파편 불릿 0 · `▸ 시간외 시장` 반복 0 · 방향 오류 0 · 검색 문구 포함 · `대니` 0.
  - **장전 3건 즉시 수정**: ① DRAMeXchange 현물가 `rptDramChgStr` — `DDR5 16Gb`·`DDR5 UDIMM` 모두 `$49.500 (-1.330, -2.62%) (12.23)`처럼 방향·폭·%·날짜 필수(0이면 `보합`, 누락은 `등락 미제공`) ② 장전 `코스닥 0.00%` — 15:40 `close` 리포트가 KV `rpt_idx_close_v1`에 저장한 확정 종가로 우선 보정 + `/api/index/{code}/price` 직전 거래일 행을 순차·재시도(서브리퀘스트 한도로 KOSDAQ만 실패하던 문제 차단) → `코스닥 740.53 (-0.50%)` ③ `rptDeterministic` 시간외 문장 — 실제 부호가 반대인 종목만 이름 언급(예: `AMD이(가)`), 모두 같은 방향이면 `시간외에서도 정규장과 같은 방향이 이어졌습니다.`
- **② OTHER_SHARE_AUDIT 빠른 저위험 개선**
  - 이중 괄호 정리: 시세 스냅샷 `🌏 미국 지수 선물추종 (CFD·인베스팅닷컴)`(📈 헤딩 중복 해소) · 해외가 `shareTitle` 4개 언어 단일 괄호.
  - 구표기: 패치노트 `CFD 실시간` → `선물추종 (CFD) 실시간`.
  - 공통 푸터 `👉 https://marketlive.kr` + `🔍 구글·다음에서 "마켓라이브" 검색`: AI 채팅 캡처(1,500자 상한·문장 단위·이중 괄호 평탄화 포함) · 로또 `setsText` · 명언 공유문구 (공유 시 중복 링크 덧붙임 제거).
- **③ 🥊 스트레스 풀기 10종 통합** (`ml_stress_game.js` v1.0.0)
  - 개미놀이터 미니게임에 `🥊 스트레스 풀기` 카드(부제 `파란봉·유리창·고래 샌드백 등 10종`) → `MLStressGame.open()` · 10종 Canvas 물리·콤보·점수·합성 SFX·1080×1350 공유 카드(`<a download>`).
  - LIFO 뒤로가기 스택: `stress-share`(공유 카드) → `stress-game`(← 허브) → `stress`(닫기) 1단계씩.
- **④ 🔮 오늘의 투자 띠별 운세 통합** (`ml_fortune.js` v1.0.0)
  - 개미놀이터에 `🔮 오늘의 투자 띠별 운세` 카드(부제 `매일 자동 갱신 · 단톡방 카드 & 로또 연동`) → `MLFortune.open()` · 12띠 결정론(KST 날짜 시드) · 내 띠 저장 · 1080×1350 카드 저장.
  - **카톡 복사 2줄 `└` 구조**: 헤더 2줄(`🔮 오늘의 투자 띠별 운세` / `2026.12.24 (목) · 임신일(壬申) · ★ 4.1`) · 띠마다 `🥇 🐵 원숭이띠 · 98점` + `└ 문장`(▫️ 제거) · `👶 오늘 1위 한마디 (1992년생 원숭이띠)` / `└` · `⚠️ 오늘의 주의` / `└` · `※ 재미용 · 투자 판단은 본인 몫` / `👉 marketlive.kr/fortune/`.
  - **로또 고정수 연동**: 상세 시트 `🍀 행운 숫자로 로또 뽑기` → `ml:fortune-lotto` → `MLLottoGame.setOptions({ fixed: [n1,n2] })` + 운세 닫고 로또 모달(`🎯 고정 2 · 제외 0`).
  - LIFO: `fortune-detail`(상세 시트) → `fortune`(모달) · 딥링크 `?nav=fortune` / `#fortune`.
  - **SEO 랜딩 `/fortune/` 신규**: 다크골드 템플릿 · 한글 3,003자 · `WebApplication`+`FAQPage` JSON-LD · CTA `/?nav=fortune` · 내부 링크 5 · `대니` 0 · `sitemap.xml` 13 URL · `sw.js LANDING_RE`+SHELL · IndexNow 제출.
- **⑤ 소라 QA 알짜 2건** — P2-1 하단 버전 표기 `verLine v4.5.4` → `v4.12.53` · P2-2 `/paper-trade/` 랜딩에 `[교차 | 격리]` 2모드(기본값 교차 · 교차 풀 · 10×→20× · 강제청산) 본문·용어·FAQ·JSON-LD 반영(격리 단독 서술 교체).
- **버전**: `app.js v4.12.53` · `v480_widgets 4.12.53` · `v483_report 4.12.53` · `ml_stress_game 1.0.0` · `ml_fortune 1.0.0` · **워커 v1.10.10 (`site 4.12.53`)** · `sw.js ml-v4.12.53` · `?v=4.12.53`(index·en/ja/zh·SEO 7장·manifest).
- **검증** (`tests/verify_v41253.py`): 로컬 **39/39 PASS** · 라이브 **18/18 PASS** · 리포트 `v41253-local-report.json` · `v41253-live-report.json` · `/fortune/` 390px 가로 넘침 0.
- **참고**: 2026-12-24 08:4x 기준 무료 플랜 서브리퀘스트 한도(50/호출)로 `pre` 리포트 AI 호출이 실패해 결정형(4섹션·2,700자+)으로 저장됨(내용·수치 동일 검증). `usclose`는 mistral AI로 발행됨.

## v4.12.52 ⚖️ 모의투자 코인 선물 [교차 | 격리] 2모드 + ? 비교 도움말 · 더보기 캡처 20종목 2열 · 슬림 다크/골드 토스트 (2026-12-24 · 워커 v1.10.9 유지 · sw ml-v4.12.52)

![v4.12.52 모의투자 교차 모드 — 배율 줄 아래 [교차 | 격리] 세그먼트 + ? 도움말 버튼 · 1억 BTC 10× 전액 매수 후 상단 20× 클릭만으로 '여유 +5,000만원' (청산가 그대로) · 슬림 다크/골드 2줄 토스트](screenshots/v41252-live-paper-mode.png)
![v4.12.52 ? 도움말 — 통장 한 개/봉투 비유 + 2열 미니 비교표(담보 범위 · 청산 속도 · 10×→20× 올릴 때 · 터졌을 때) + 1억 BTC 예시 · LIFO 뒤로가기 1번에 팝업만 닫힘](screenshots/v41252-live-paper-help.png)
![v4.12.52 내 계좌 — 보유 칩·포지션 카드 [교차]/[격리] 배지 · 교차 여유 증거금 2,500만 / 격리 묶인 증거금 2,500만 분리 요약 · 교차 청산가](screenshots/v41252-live-paper-acct.png)
![v4.12.52 더보기 조건별 캡처 — 상위 20종목 대칭 2열(좌 1~10위 | 우 11~20위 · 1050×1518) · 종목코드 생략 · 거래대금·시총이 '…' 없이 전부 표시](screenshots/v41252-live-cap-more-2col.png)

- **① 모의투자 코인 선물 `[교차 | 격리]` 2모드 스위치** (`ml_paper_trade.js` v1.6.2 · `mlp-modrow`)
  - 배율 줄 바로 아래 슬림 세그먼트 **`[교차 | 격리]`** + 작은 원형 **`?`** 버튼 · 오른쪽 1줄 설명(`통장 전체가 같이 버팀 · 기본` / `봉투 따로 떼어 두기`). **기본값 `교차`**.
  - 각 포지션에 `marginMode: 'cross' | 'isolated'` 저장 · **기존 저장 포지션·미체결 주문(모드 없음)은 `isolated` 로 안전 마이그레이션**.
  - **교차(cross)** — 교차 풀 = 주문가능 현금 + 모든 교차 포지션 미실현 손익 − 미체결 교차 예약(주식 보유분 제외) · 필요 증거금 = Σ(수량×평단 ÷ 배율) · **여유 증거금 = max(0, 풀 − 필요 증거금)**.
    - 교차 증거금은 현금에서 차감하지 않고 **필요 증거금 한도**로만 잡는다 → **배율 변경(10×→20×)은 한도만 갱신: 청산가·현금 불변, 여유 증거금만 +5,000만** → 바로 추가 매수 가능!
    - 교차 청산가 = 다른 코인 손익 고정, 이 코인 가격만 움직여 풀이 0이 되는 가격(`B + Q·price − C = 0`) — 포지션·풀 변동 시 실시간 재계산 · 새 주문 예상 청산가는 합산 기준 미리보기.
    - **교차 풀 ≤ 0 → 모든 교차 포지션 일괄 [교차 강제청산]** · 격리 포지션·그 증거금·다른 종목은 무사 · 거래 내역에 `[교차 강제청산]` 기록 + 토스트.
    - 격리 주문도 교차 필요 증거금을 깨지 않는 `min(가용 현금, 교차 여유 증거금)` 안에서만 · 하향 시 부족하면 차단.
  - **격리(isolated)** — 기존 v4.12.51 로직 그대로: 묶인 `margin` 만 담보 · 개별 청산가 · 상향 시 차액 현금 즉시 반환·청산가 당겨짐 · 하향 시 현금 부족 차단.
  - **표시 연동** — 상단 보유 칩 `[롱 20×][교차/격리] 비트코인` · 내 계좌 포지션 카드 `[교차]`/`[격리]` 배지 + `교차 청산가` · 공유 성적표·차트 캡처 카드 `[교차]`/`[격리]` · 내 계좌에 **교차 여유 증거금(풀·필요·건수) / 격리 묶인 증거금(건수)** 분리 요약 카드.
  - 총자산 불변식 유지 · 교차 손실이 증거금을 넘으면 풀 전체(현금·다른 교차 포지션)가 부담.
- **② `?` 초보자 한눈에 비교 도움말** (`mlpModeHelp` · `ui.helpOpen`)
  - 쉬운 비유 2장 — **교차 = 통장 한 개 같이 쓰기(기본)**: 내 계좌 돈 전체가 버텨 줘서 청산이 느림 · 배율(10×→20×) 올려도 추가 주문 안 넣는 한 청산가는 그대로! · 진짜 터지면 코인 포지션·현금 전체 위험 / **격리 = 봉투 따로 떼어 두기**: 그 주문에 넣은 돈만 걸림 · 청산은 더 빠르지만 터져도 다른 현금·종목은 안전! · 10×→20× 올리면 남는 증거금 현금 즉시 반환 + 청산가 당겨짐.
  - **2열 미니 비교표**(담보 범위 · 청산 속도 · 10×→20× 올릴 때 · 터졌을 때) + **1억 원 BTC 예시**(교차: 청산가 그대로·5,000만 추가 매수 여력 / 격리: 5,000만 현금 반환·청산가 0.90억→0.95억) + 하단 공식(교차 풀·여유 증거금·주식 제외).
  - **통합 LIFO 뒤로가기 스택 연동**: `isSubOpen` 에 `helpOpen` 포함 → 뒤로가기 1번에 **팝업만** 닫히고 모의투자 모달은 유지(`paper-sub` → `paper`) · Escape 도 동일.
- **③ `v4.12.51` 눈검수 미세 폴리싱 2건**
  - **더보기 조건별 캡처(`capListCard`) 20종목 대칭 2열** (사용자 지시: *"16종 말고 20종으로 가자 … 앞으로 이런건 최소 20개는 넣자"*): 기본 상한 `Math.max(20, opt.max)` · `capStkViewImage`/`capEtfViewImage`/`capCoinViewImage` max **20** · 좌 1~10위 | 우 11~20위 · 높이 자동 확장 **1050×1518** · 제목/부제 `상위 20종목`.
  - **2열 종목코드 생략** — `KOSDAQ · 0091L0` 같은 시장·코드 접두 제거 → `거래대금 9,179억 · 시총 1조 238억` 핵심 지표만, `…` 없을 때까지 앞 토막을 덜어내 **말줄임 0건**.
  - 전수 확인: 공매도 더보기 캡처(이미 20행)·수급주체별 캡처(30행)·뉴스 TOP 7(명시적 TOP 타이틀)는 그대로 유지.
  - **배율 변경 토스트 슬림 다크/골드 1~2줄**(상단 고정 · 주문 요약 비가림) — `🔁 10×→20× · 여유 +5,000만원 · 청산가 …` / 격리 `🔁 10×→20× · +5,000만원 반환 · 청산가 …` (흰 박스 3줄 제거).
- **버전**: `app.js v4.12.52` · `v480_widgets 4.12.52` · `v483_report 4.12.52` · `ml_paper_trade 1.6.2` · **워커 v1.10.9 유지(무변경)** · `sw.js ml-v4.12.52` · `?v=4.12.52`(index·en/ja/zh·SEO 6장·manifest).
- **검증** (`tests/verify_v41252.py`): 로컬 **34/34 PASS** · 라이브 **7/7 PASS**(app.js·ml_paper_trade ?v=4.12.52 · 모투 1.6.2 · 교차 10×→20× 청산가 불변·여유 5,000만 · ? 도움말 LIFO · 내 계좌 교차/격리 배지 · 더보기 20종목 2열 1050×1518 · JS 예외 0) · 리포트 `v41252-local-report.json` · `v41252-live-report.json`.

## v4.12.51 🚀 메타버스 캡처 속도·찌그러짐·정리 · 루나 3D 캐릭터 · 말풍선 키보드 · 로또 D1 일치 집계 · 더보기 2열 캡처 · 모투 배율 자동 변경 (2026-12-24 · 워커 v1.10.9 · sw ml-v4.12.51)

![v4.12.51 트레이딩룸 — 루나가 홀로그램 패널에서 3D 보행 캐릭터로! 주인공과 같은 키(≈1.78m) · 12/1~12/25 산타 룩(레드 벨벳 미니드레스·화이트 퍼·블랙 니하이·토끼귀 머리띠) → 12/26 자동 기본 정장](screenshots/v41251-live-trading-luna3d.png)
![v4.12.51 트레이딩룸 공유 카드 — 4:3 snapCard 재렌더로 찌그러짐 0 · 제목 중복 이모지 0 · 증시 액자·시세 3줄 제거 · 닉네임+말풍선 1줄 · 1080×1400(동적 높이)](screenshots/v41251-live-cap-trading.png)
![v4.12.51 말풍선 키보드 — 키보드가 올라오면 상단바·빠른바·독·조이스틱·힌트·퀵칩을 숨기고 키보드 바로 위 슬림 1줄 입력바(40px·16px)만 남겨 무대·캐릭터가 훤히 (390×480 실측 · 무대 480px)](screenshots/v41251-live-bubble-kb.png)
![v4.12.51 로또 — 상단 배지 '🎯 생성 번호 중 일치 · 아직 없음 (제 1255회 · 1,234세트 대조)' (0건은 은은한 회색 · 1건 이상이면 🏆 황금)](screenshots/v41251-live-lotto-hits.png)
![v4.12.51 더보기 조건별 캡처(capListCard) — 세로 1열 장형(1050×2298) → 한눈에 2열 그리드(좌 1~8위 | 우 9~16위 · 1050×1313)](screenshots/v41251-live-cap-more-2col.png)
![v4.12.51 모의투자 — 1억 BTC 10× 전액 매수 후 상단 20× 버튼만 누르면 기존 포지션 증거금 5천만원 자동 반환(청산가 재계산 · 총자산 불변식 유지) → 20× 추가 매수 즉시 가능](screenshots/v41251-live-paper-lev.png)

- **① 메타버스 캡처 속도 (0.4~2.6s → 0.15~0.45s 목표 · 실측 캡처 작업 241ms)**
  - 원인: `capture()`가 네트워크 시세 스탬프를 **최대 1.4초 await** · `openCapModal`이 PNG를 **두 번 인코딩**(`toBlob` + 동기 `toDataURL`) · 캡처 버튼 무피드백.
  - 수정: `spEnsureStamp(budgetMs)` — 기본 **160ms 예산**, 스탬프가 있으면 즉시 · 없으면 마지막 값으로 진행 · `switchTo()`에서 `spLoadStampQuotes()` **prewarm** · 트레이딩룸은 스탬프 자체 제거(0ms).
  - 캡처 버튼: 탭 즉시 `.is-busy` 회전 스피너 + `aria-busy` + **재진입 잠금**(`capRun`) — 클릭 처리 0.4ms.
  - app.js: blob이 있으면 `dataUrl` **동기 재인코딩 생략**(FileReader 백그라운드) · 미리보기·복사·다운로드는 `blob:` URL 우선. `view.snap()` → `renderer.render()` 1회.
  - 실측(헤드리스): `snapCard 228ms + 카드 13ms = 241ms` · PNG toBlob 1.45MB(헤드리스 인코더 특성상 ~1.8s → 모달 ~2.0s · 실기기는 더 빠름).
- **② 트레이딩룸 캡처 찌그러짐 박멸** (`v480_widgets.js` `snapCard` · `spDrawCover` · `spaceCardCanvas`)
  - 원인: 전체화면 무대(세로 ≈0.67)를 **4:3 슬롯(384×288)에 비율 무시 스트레치** → 가로 2배 뚱뚱.
  - 수정: 캡처 순간에만 **`view.snapCard(960,720)` 4:3 재렌더**(카메라 dist 6.9 복원, 상태·스무딩 복원 · 화면 깜빡임 0 · 2D 폴백도 동일) + 공통 방어 `spDrawCover` **cover 크롭**(다른 공간의 세로 캔버스 왜곡도 함께 방지).
- **③ 캡처 불필요 정보·중복 이모지 제거**
  - `🖥️ 🖥️ 개인 트레이딩룸` → 단일(`T('spTradingTtl')`) · `🚀 🚀 화성 가즈아 기지`도 같이 수정.
  - 이미지 위 KOSPI/BTC 액자 스탬프 제거(`noStamp`) · `💰 코인 모드…`·시세 3줄·`모니터 6대…` 제거 → **`🏷️ 닉네임 · "말풍선"` 1줄** + 공간 사진(4:3) + 공간명 + `마켓라이브·marketlive.kr`·KST·`🔍 구글·다음에서 "마켓라이브" 검색`.
  - `spaceCardCanvas` **동적 높이**(그린 줄 수에 맞춤 · 빈 공간 0) → 트레이딩 카드 1080×**1400**(기존 1660).
- **④ 트레이딩룸 루나: 홀로그램 → 입체 3D 보행 캐릭터** (`tr3BuildLunaChar` · `lunaOutfitKind` · `LUNA_SPOTS`)
  - `tr3BuildAvatar` 여성 골격·긴 웨이브 헤어 그대로 → **주인공과 같은 키 ≈1.78m**(body 0.56 · head 0.5).
  - 12/1~12/25 KST **산타 룩**(레드 벨벳 미니드레스·화이트 퍼 트림·블랙 니하이 부츠·토끼귀 머리띠) → **12/26 자동 기본 정장**(아이보리 트위드 재킷·네이비 펜슬 스커트·블랙 힐 · `localStorage ml.v480.lunaOutfit`로 수동 전환 가능).
  - `tr3FindPath`/`tr3Blocked`로 10개 스팟 자유 보행(1.55m/s · 플레이어와 0.48m 소프트 분리 · 근접 2.35m 인사·이름표 2.04·말풍선 2.62·탭 레이캐스트·시트·리액션 wave/dance/heart/coin/jump 유지).
  - 트레이딩룸 내 `luna-seamless.mp4`(1.21MB)·`luna-talk.mp4` 로딩 **제거**(홈 AI 카드·로또 MC용 자산은 유지) · 12/25 지나면 시트 이름/포스터는 기존 로직 그대로.
- **⑤ 말풍선 키보드 화면 가림 해결** (`v480_widgets.js` `KB` · `v480_widgets.css` EOF)
  - `focusin/focusout` + `visualViewport` resize/scroll → `.kb-open` 클래스 + `--vvh/--vv-top`.
  - 키보드 열리면 상단바·빠른바·독·조이스틱·힌트·촬영버튼·LIVE/칩·장소라벨 숨김, 키보드 바로 위 **슬림 1줄 입력바(40px · 16px iOS 줌 방지)**만 · 발송 후 `blur()`로 자연 복귀.
  - 실측(390×480): 무대 **480px**(기존 키보드 300px일 때 ≈260px) · 독 `display:none` · 입력바 40px.
- **⑥ 로또 "생성 번호 중 일치" 자동 집계 (Cloudflare 무료 D1 `marketlive-db` · 워커 v1.10.9)**
  - D1 `lotto_draws`(개인정보 0: `id, draw_no, nums, bonus, created_at`) · `lotto_round_stats(round PK, m1~m5, total_sets…)` — 첫 요청/크론에서 자동 `CREATE TABLE IF NOT EXISTS`.
  - `POST /lotto/log`(fire-and-forget `keepalive` · 뽑기 속도 0ms · IP 분20/일300세트 · uid 60초 10세트 · 전역 일 4,000세트 상한) · `GET /lotto/hits`(60초 Edge 캐시 · 60초 스로틀 lazy 보강) · 토요일 20:45~ cron 멱등 대조(일·월 새벽 재시도 창).
  - `ml_lotto_game.js`: 상단 배지(**0건도 은은한 회색 상시** `🎯 생성 번호 중 일치 · 아직 없음 (제 N회 · N세트 대조)`, 1건 이상 `🏆 4등 1건 · 5등 3건`) · 지난 번호 카드 1줄 · 공유 카드·공유 텍스트 조건부 1줄 · `#admin` 새 카드 `🎱 로또 생성 번호 중 일치`.
  - 문구는 항상 **"생성 번호 중 일치"**(과장 문구 금지) · `GET /lotto/stats`(HOT/COLD) 무변경.
- **⑦ 더보기 조건별 캡처(`capListCard`) 2열 그리드** — 세로 1열 장형 → **좌 1~ceil(n/2)위 | 우 나머지** 2열(1050×**1313** · 16종목 기준) · 항목 ≤6이면 1열 · 2열에선 뒤 핵심 지표(거래대금·시총·비중)가 잘리지 않게 앞 토막을 덜어냄.
- **⑧ 모의투자 — 기존 포지션 배율 자동 변경(증거금 반환)** (`ml_paper_trade.js` `levChangePlan`·`changeCoinLev`·`setLev`)
  - 상단 배율 버튼(`1×…20×`)을 누르는 순간 현재 코인 보유 포지션이 있으면 **자동 적용**: `newMargin = qty×entry ÷ newLev` · `freed = oldMargin − newMargin`.
  - **상향(10×→20×)**: `freed` 즉시 `cash +=` 반환(1억 전액 10× → 20× 클릭만으로 **5천만원 반환** → 바로 추가 매수 가능) · `pos.liq` 재계산 · 토스트 `10× → 20× 변경 · 증거금 +50,000,000원 반환 · 청산가 …`.
  - **하향**: 추가 증거금이 가용 현금 이내면 자동 차감, 부족하면 기존 유지 + `추가 증거금 X원이 필요해요 · 가용 현금 Y원 부족` · 변경 즉시 청산되는 가격이면 차단.
  - 불변식 `총자산 = cash + Σ(margin + pnl)` 유지(로컬 실측 1억 → 1억 유지). 레버리지 아래 `🔒 기존 포지션 롱 20× · 묶인 증거금 50,000,000원` 1줄 + 차단 시에만 변경 버튼.
  - 390px 잘림 수정: `.mlp-sum` `white-space:normal`(말줄임 제거 · 2줄) · `.mlp-ohlc` flex-wrap 가운데 정렬.
- **버전**: `app.js v4.12.51` · `v480_widgets 4.12.51` · `v483_report 4.12.51` · `ml_paper_trade 1.6.1` · `ml_lotto_game 1.0.1` · **워커 v1.10.9(site 4.12.51)** · `sw.js ml-v4.12.51` · `?v=4.12.51`(index·en/ja/zh·SEO 6장·manifest).
- **검증** (`tests/verify_v41251.py`): 로컬 **34/34 PASS** · 라이브 라이브 **13/13 PASS**(워커 v1.10.9 · /lotto/log·/lotto/hits·회차식 · /lotto/stats 회귀 없음 · 라이브 산타 루나 3D · 캡처 카드 1080×1400+다운로드 · 말풍선 키보드 · 로또 배지) · 리포트 `v41251-local-report.json`.

## v4.12.50 🛠️ 핵심버그·뒤로가기 스택·캡처·차트·스크롤·번역·섹터 (2026-12-24 · 워커 v1.10.8 · sw ml-v4.12.50)

![v4.12.50 캡처 — 📊 실시간 투자자 매매동향 고밀도 대시보드(1080×1260 · 기존 ~2700px의 절반) · 3시장 한 줄 그리드 · 코스피200 선물 기준 한 줄(야간장 마감 · 주간장 마감 기준 · 12.23 15:45)](screenshots/v41250-live-cap-flow.png)
![v4.12.50 캡처 — 더보기 조건별 공유 카드: 코스닥 · 거래대금순 상위 16종목(선택한 조건만 꽉 차게 · 1050×2298)](screenshots/v41250-live-cap-more-kosdaq.png)
![v4.12.50 차트 — POC 97,190 라벨을 캔들 위가 아니라 우측 가격축 알약 배지로(현재가 배지와 15px 충돌 오프셋 · 캔들 가림 0)](screenshots/v41250-live-chart-labels.png)
![v4.12.50 모의투자 — 20× 선택 · 예상 청산가 갱신 · 가용 현금 0원이면 '가용 현금 0원 · 보유 포지션 정리(청산) 또는 리필 후 이용'으로 정확히 안내](screenshots/v41250-live-paper-lev.png)
![v4.12.50 섹터 카드 개선 — 상승/하락 요약 바 · ▲ 상승 상위 5 / ▼ 하락 하위 5 · 상승/하락 비중 막대 · '78개 중 N위' 순위 표기 · › 관련주 힌트](screenshots/v41250-live-sector.png)

사용자 원문 12건(2026-12-24 새벽) — "특급 속보 눌러도 안 열림 · 카톡 뉴스 뒤로가기 시 사이트 종료 · 더보기→캡처/로또→QR 뒤로가기 스택 · 번역 너무 느림 · 더보기 전/후 캡처 분리 · 캡처 이미지 저장이 공유가 뜸 · 매매동향 캡처 한눈에 리디자인+야선 표기 · 차트 숫자 가림 · 새벽 코스피선물 마지막 봉 널뛰기 · 모의투자 배율↔증거금 · 내부 스크롤 끝단 페이지 스크롤 · 섹터 개선". 메타버스(트레이딩룸 3D/말풍선)와 로또 D1 당첨 집계는 제외(다음 v4.12.51).

- **① 🔔 특급 속보 토스트 탭 → 기사 상세** (`v480_widgets.js` `htEnsure`)
  - 원인: 토스트 본문에 **클릭 핸들러가 없었다** (✕ 닫기 · 스와이프만 바인딩). → `host.click`에서 `cur.link`가 있으면 `openNewsArticle(link, seed)`로 기사 모달(`#artModal`)을 열고 `htDismissNow()`. 스와이프(HT.moved) 뒤에는 무시 · 링크 없으면 🔔 알림함.
- **② 🧱 통합 LIFO 뒤로가기 스택 + 카톡 뉴스 딥링크** (`app.js` `ML_OV` · `mlOverlayTokens` · `mlOverlayStack` · `closeTopOverlay` · `BACK_GUARD` · `styles.css`)
  - 원인 A: 카톡 딥링크(`?nav=news&article=`)는 **뉴스창 열기 전 boot 가드 1칸뿐**이라 뒤로가기 1번에 그 1칸을 소비하며 문서 밖(=사이트 전체 종료)으로 나갔다. → `backGuardInit`에서 `BACK_GUARD.deepArticle`이면 **base 홈 엔트리 `replaceState('/')` + 뉴스창 `pushState('?…&article=…#news-ov')`**. 뒤로가기 1번에 뉴스창만 닫히고 `marketlive.kr` 화면 유지(로컬 실측: 히스토리 len 3 · idx 1 · 뒤로가기 후 artModal 닫힘 · path `/` 생존).
  - 원인 B: `closeTopOverlay()`가 **고정 우선순위**라 겹친 창에서 뒤의 창이 먼저 닫혔고, `#capModal`(z90)이 `.w480-modal-wrap`(z120) **아래**여서 더보기 모달 안 캡처가 뒤에 깔렸다. → 그려진 창을 `MutationObserver`로 감지해 **열린 순번(ord)**을 붙이는 단일 LIFO 스택(도움말 · 로또/QR/공유/고정수 · 명언/공유 · 모투/검색/공유/전체화면 · 위젯 모달(복수) · 3D/미니게임/아바타 · 청산 히트맵 · 알림함 설정 · 캡처 · 리포트 · 캘린더 · DRAM · 기사 · 문서 · 범용 모달 · 종목 상세 · 날씨/한강/용어사전). `closeTopOverlay()`는 **스택의 마지막 1개만** 닫고 `backGuardNeed() = 1 + 스택 길이 + (홈 아닌 탭)`으로 겹친 만큼 가드를 쌓는다. `#capBack/#capModal` z-index **300/301**(모든 모달·전체화면 위).
  - 검증: 더보기 섹터 모달 → 📷 캡처 → 뒤로가기 1번=캡처만 닫힘(모달 유지) · 2번=모달 닫힘. 로또 → QR 카메라 → 1번=QR만 닫힘(로또 유지) · 2번=로또 닫힘. (로또 `isQrOpen/closeQr/isSubOpen/closeSub`, 명언·모투 `isSubOpen/closeSub` API 추가.)
- **③ 🌐 기사 번역 속도 (실측 7.7s → 1~3s)** (`app.js` · `worker/index.js` v1.10.8)
  - 원인: 워커 egress가 구글 gtx에 429를 맞으면 **3초 대기 후 재시도 → 그다음 Workers AI(m2m100)를 문단마다 순차 호출**(8문단이면 1~2초×8) → 실측 7.74s. 그리고 번역 캐시가 Edge 1시간뿐이라 다른 문단/사용자에선 반복 계산.
  - 워커: gtx는 1회만(429면 이 isolate에서 **5분 스킵**) → **Workers AI 문단 병렬(`Promise.all`)** 과 clients5 를 **동시 레이스**로 먼저 오는 쪽 채택 · **D1 `translate_cache` 7일 캐시**(성공분만 · Edge 캐시보다 먼저 조회) · 응답 `cache-control`.
  - 앱: **기기 캐시(localStorage `ml.tr.cache.v2`)** · 영문 기사 본문이 받아지면 **백그라운드 미리번역** → 누를 때 즉시 · 클라이언트 폴백은 **gtx 배치 1회(줄바꿈 구분)** + 실패 문단만 MyMemory 병렬 · 타임아웃 20s→12s.
  - 라이브 실측: 새 문장 계산 **2.15s**(이전 7.74s) · 같은 문장 재호출 **0.19s** · 클라이언트 배치 폴백 0.06~1.25s.
- **④ 📷 모든 캡처 '이미지 저장' = 직접 다운로드** (`app.js` `capSave` · `capDirectDownload`)
  - 원인: `capSave()`가 인앱/설치앱에서 `navigator.share({files})`를 먼저 띄웠다 → "저장 눌렀는데 공유가 뜸". → **공유 시트 분기 완전 제거**, `dataUrl` 우선 + `<a download>`(Blob URL 폴백) 직다운로드만. `공유하기`(capShare)·`이미지 복사`는 유지. 로컬 실측: 클릭 즉시 `market-live-sector-kr-*.png` 다운로드 · `navigator.share` 호출 0.
- **⑤ 📊 매매동향 캡처 리디자인 + 더보기 조건별 캡처** (`v480_widgets.js` `miniTrendCard`/`miniTrendChart(compact)` · `app.js` `capListCard`·`capStkViewImage`·`capEtfViewImage`·`capCoinViewImage`·`capShortTabImage`)
  - 1080×**1260**(기존 ~2700): 3시장 한 줄 그리드(코스피 | 코스닥 | 코스피200 선물) + 거래대금 컴팩트 표 + 일별 막대 42px + 미니 선차트 3열(compact) + 안내 2줄.
  - **코스피200 선물 값 기준**을 카드·앱 UI 양쪽에 명시: `day_live` 주간장 실시간 / `night_live` 야간선물 · 주간장 마감 기준 / `day_close` 주간장 마감 확정 / `night_close` 야간장 마감 · 주간장 마감 기준 + `12.23 주간장 마감(15:45)` 기준 시각.
  - 더보기(시장 탭) 캡처 = 지금 고른 조건 그대로: 주식(국장/미장 · 탭 · 시총/거래대금/상승/하락 · 검색) / ETF(탭·정렬·검색) / 코인(정렬·검색) / 공매도(시장·대금/비중/거래량순) → `capListCard` 16~20행. 예: 코스닥+거래대금순 → `market-live-stk-KR-kosdaq-value-*.png` 상위 16종목(거래대금·시총·현재가·등락률). 홈(더보기 전)은 기존 요약 캡처 유지.
- **⑥ 📈 차트 숫자 가림 해결** (`app.js` `paintProfile` · `drawChart` · `refAxisTags`)
  - 원인: POC 라벨을 차트 안 우측(`padL+plotW-tw-6`)에, 전일 라벨을 좌상단(`padL+2`)에 그려 캔들/매물대 위에 겹쳤다. → 두 라벨을 **우측 가격축 알약 배지**로 이동 · 현재가 배지와 15px 이내면 위/아래로 비켜(클램프) · 배지 폭에 맞춰 `padR` 최대 108. 실측: `POC 97,190` x=292/336(우측 축) · 캔들 영역 기록 0.
- **⑦ 🌙 새벽 코스피200 선물 마지막 봉 널뛰기** (`app.js` `futSessionStateApp`·`futSessActive`·`maybeLiveTick` · `worker/index.js` `minuteChart`)
  - 원인: 프론트 세션 분류가 06:00~08:45을 `day`로 봐서 **직전 야간장(06:00 종료) 대신 어제 주간장 차트**를 불러왔고, 실시간 틱이 세션 무관하게 마지막 봉 고/저/종에 덮여(802.7 vs 790.2) 널뛰었다. → 워커 `futSessionState`와 같은 4국면(`day_live 08:45–15:45` / `night_live 18:00–06:00` / `day_close` / `night_close`)로 정렬 — **06:00~08:45=night**. `maybeLiveTick`에 차트 세션(`futSessActive`) vs 시세 세션(`q.sess`) 불일치 차단 + **이상치 틱 가드(선물 2% · 그 밖 5%)** · 새 봉 구간이면 조용한 새로고침. 워커 `/kis/chart` 마지막 봉이 직전 봉 대비 5% 넘게 튀면 버림. 라이브 실측: 새벽 차트 마지막 봉 점프 <5%.
- **⑧ 🎮 모의투자 배율↔증거금** (`ml_paper_trade.js` v1.6.1 · `coinMarginErr`·`updateOrderPanel`·`openCoin`·`placeCoinLimit`)
  - 계산식은 원래 맞았다: `증거금 = 가용 현금 × 비중%` · `총 포지션 = 증거금 × 배율` · `수량 = 총 포지션 ÷ 가격` (수수료 없음). **버그는 안내 문구** — 첫 주문으로 가용 현금이 0이 되면 배율을 올려도 "주문가능 현금이 없어요"만 뜨거나 증거금 부족과 구분이 안 됐다.
  - 수정: 일봉(1차) `가용 현금 0원 · 보유 포지션 정리(청산) 또는 리필 후 이용할 수 있어요` / `가용 현금 1만 원 미만` / `필요 증거금 X (비중 N%) · 최소 1만 원 미만` / 정상 `필요 증거금 X (가용 현금의 N%) · M× → 총 포지션 Y · 가용 현금 Z`. 배율 변경 즉시(재계산) 예상 청산가·총 포지션·문구 갱신 · `#mlpCoinSum` dataset(`margin/lev/notional/cash`). 실측: 1×→20× 증거금 25,000,000원 동일 · 총 포지션 25M→500M · 가용 0원 안내 정확.
- **⑨ 🖱️ 내부 스크롤 끝단 → 페이지 스크롤 체이닝** (`v480_widgets.css`·`styles.css`·`ml_*_game.js`)
  - 청산맵 강제청산목록 `.w480-liq-feed`를 비롯해 `overscroll-behavior:contain`이 걸려 있던 내부 스크롤(캡처 모달 · 시트 · 도움말 · 로또/명언/모투 본문 · v483 리포트 · `.w480-log/pl-list/al-ilist/rk100-list/ssx-list/thx-list/mon-list/luna-log/wxcard/glocard` 등)을 **`auto`** 로 전환 → 끝에 닿으면 바깥(`#main`)으로 이어 스크롤. 차트 핀치·십자가(`touch-action:none`)와 3D 조이스틱은 그대로 보호. `#main` `overscroll-behavior-y:auto`.
- **⑩ 🏭 섹터 개선** (`v480_widgets.js` `mountSectorStrength`·`sectorItemHtml` · `v480_widgets.css`)
  - 상단에 **상승/하락 요약 바**(`상승 64 · 하락 14 · 평균 +1.42%` · 78개 업종 · 비중 막대) 추가 · 섹션 제목 `▲ 상승 상위 5` / `▼ 하락 상위 5` 색 구분 · 줄 번호는 섹션 안 순서(배지)로 바꾸고 실제 순위는 `상승 7 · 하락 0 · 78개 중 1위`로 명확히(기존 1,2,3,4,6 건너뜀 혼란 해소) · **상승/하락 비중 미니 막대**(빨강/파랑) · 이름 옆 `›`로 "누르면 관련주 전체"임을 표시. 업종 78 + 테마 264 데이터·관련주 클릭→상세 연결 유지.
- **버전**: `app.js v4.12.50` · `v480_widgets 4.12.50` · `v483_report 4.12.50` · `ml_paper_trade 1.6.1` · `ml_lotto_game 1.0.1` · `ml_quote_game 2.0.1` · **워커 v1.10.8(site 4.12.50)** · `sw.js ml-v4.12.50` · `?v=4.12.50`(index·en/ja/zh·SEO 6장·manifest·manifest.webmanifest) · i18n 키 추가(확정/시간/야간선물 시간/주간장 마감 확정/야간선물 마감 확정 · ssSumLine/ssRankOf/ssTopN/ssBottomN/ssSumAria).
- **검증** (`tests/verify_v41250.py`): 로컬 **33/33 PASS** · 라이브 **8/8 PASS**(워커 v1.10.8 · 선물 야간 차트 마지막 봉 점프 0.075% · 번역 새 문장 2.15s/캐시 0.19s) · 리포트 `v41250-local-report.json` / `v41250-live-report.json` · 스크린샷 `screenshots/v41250-live-*.png` 5장. 남은 한계: 장전/주말 시간대엔 매매동향 시간대별 선이 아직 없어 카드에 `데이터 준비 중`으로 표시(장 시작 후 5분 단위 자동 누적) · 번역은 무료 경로(구글 429 시 Workers AI m2m100)라 품질이 구글보다 낮을 수 있음.

## v4.12.49 🚀 3대장 풀세트 — 홈 3단계 반응형(폰 1열 · 폴드 2열 · PC 3열 1440px) · 히트맵 2트랙(8초 가격 덧칠) · 모의투자 v1.6.0 UI 대다이어트 · [추가] 차트 십자가 바깥 터치 해제 · 로또 게이지 추첨 완료 후 차감 (2026-12-23 · 워커 v1.10.7 · sw ml-v4.12.49)

![v4.12.49 라이브 — 📖 폴드 840px 2열 대시보드: 시황 리포트 | AI 루나(우측에 추천 질문 칩·입력창) 2열 나란히 · 24H 풀폭 · 아래 2열 짝 배치 · 좌우 14px 여백만(찌그러짐 0)](screenshots/v41249-live-fold-840.png)
![v4.12.49 라이브 — 🖥️ PC 1440px 3열 대시보드: 리포트(2칸)+AI(1칸) · 컨테이너 최대 1440px · 3열(관심|수급|심리 · TOP10|섹터|공매도 · 속보|일정|김프·청산맵)](screenshots/v41249-live-pc-1440.png)
![v4.12.49 라이브 — 📱 폰 390px 1열 회귀 없음 (기존 그대로 · 가로 넘침 0)](screenshots/v41249-live-phone-390.png)
![v4.12.49 라이브 — 🎮 통합 모의투자 v1.6.0 대다이어트: 총자산·수익률·리필 1줄 · 국장/미장 버튼 줄 삭제('KRX · 현물 1×' 배지) · [📐 지표·도구(2)] 접힘 · [시장가|지정가]+[비중] 1줄](screenshots/v41249-live-paper-diet.png)
![v4.12.49 라이브 — 모의투자 지정가 2줄: [지정가][−][182200][+] 슬림 1줄 · [📐 지표·도구] 펼침(MA·볼린저·거래량·RSI·MACD·추세·수평·↶·🗑)](screenshots/v41249-live-paper-limit-row.png)
![v4.12.49 라이브 — 🗺️ 히트맵 2트랙(폴드 840): 12섹터·144종목 · '장 마감 기준 · 19:15 갱신' 배지 · 열어 둔 동안 /heatmap/quotes/kr 반복 호출로 타일 색·등락률만 덧칠](screenshots/v41249-live-heatmap.png)

사용자 확정(2026-12-23 "응 밀어넣어" / "응 진행하자") — 폴드 실폰 캡처(좌우 시꺼먼 여백)와 히트맵 45~60초 제한, 모의투자 11줄 빽빽함 세 가지를 한 번에 해결하고, 같은 날 추가 요청 두 가지(차트 십자가 바깥 터치 해제 · 로또 게이지 차감 타이밍)를 합쳐 출시했다.

- **① 📱📖🖥️ 홈 3단계 반응형 대시보드** (`styles.css` · `app.js` `homeApplyFloorOrder`)
  - **폰 ~639px**: 기존 1열 그대로(터치 최적화 · 회귀 0 · padding 12px).
  - **폴드·태블릿 640~1099px**: 좌우 패딩 `14px`만 두고 `max-width:100%` 해제 · 1층 `시황 리포트 | AI 증시비서 루나` 2열 나란히(루나 카드 안 우측 빈 공간에 **추천 질문 칩 3개 + 입력창** 배치), `글로벌 마켓(+24H)` 풀폭 · 2~4층 **2열 짝 배치**(`내 관심종목 | 수급`, `TOP 10 | 섹터·테마 264`, `공매도 TOP 5 | 시장 심리`, `실시간 속보 3줄 | 오늘 주요 일정`, `24H/김프·청산맵`).
  - **PC 1100px~**: 컨테이너 최대 **`1440px`**(`padding 24px`) · `시황 리포트(2칸) + AI 루나(1칸)`, `글로벌 마켓(3칸 풀폭)`, 아래 **3열 대시보드**(`관심 | 수급 | 심리`, `TOP10 | 섹터 | 공매도`, `속보 | 일정 | 김프·청산맵`).
  - 홈 4층 층 소제목(`.hm-floor`)은 `grid-column:1 / -1` · **24H 장 마감/주말 자동 승격 규칙 유지** — 승격 시 PC 4층 소제목만 숨겨(`#view-home.ovprom #hmFloor4`) 고아 제목을 없앤다(비승격 장중엔 4층 제목 + 24H 풀폭 정상).
  - `v480_widgets.css`(후로드)가 `#v480HomeTopSlot` 패딩을 덮어쓰지 않도록 신규 규칙은 `#view-home #v480HomeTopSlot` 특이도로 작성. `.ovwrap` 전역 패딩은 `#stkOvWrap`을 깨서 `#view-home > #hOvWrap.ovwrap`로 한정.

- **② 🗺️ 히트맵 2트랙 (워커 v1.10.7 + `app.js`) — 0원 · 네이버 차단 위험 0%**
  - **트랙 1 구조**: `GET /heatmap/kr|us` → 캐시 키 `heatmap_{mkt}_v2` · TTL **15분(장중) / 30분(장외) / 6시간(주말)** (`structTtlMs` 반환) — 무거운 네이버 호출을 10분의 1 이하로.
  - **트랙 2 가격·등락률 덧칠**: `GET /heatmap/quotes/kr|us` → `{quotes:{code:[현재가, 등락률]}, track:2, live, phase, ttl, src}` ~3KB. 국장은 네이버 `polling.finance.naver.com/api/realtime/domestic/stock/{codes}` 1회 배치(144종목), 미장은 CNBC `restQuote` 1회 배치(137심볼). Edge TTL **장중 8초 / 장외 60초 / 주말 300초** · KV 0 · 무거운 구조 캐시 재사용.
  - **프론트**: `heatQuickTick()` 1초 경량 틱(모달 열려 있고 **탭 보이면**만) → `heatFetchQuotes` → `heatMergeQuotes` → `heatPatchQuotes`가 **DOM 재생성 없이** 타일 색·등락률 글씨·섹터 평균(시총 가중)만 제자리 갱신(누르는 중 가드 유지). 구조는 5분마다, 30초마다 전체 재생성 대신 덧칠.
  - **배지**: 장중 `● LIVE · 8초 자동 · HH:MM:SS 갱신` / 장외·주말 `장 마감 기준 · HH:MM 갱신`.

- **③ 🎮 모의투자 UI 대다이어트 (`ml_paper_trade.js` v1.6.0)**
  1. `총자산 · 수익률 · [리필]` 1줄 유지 · 별도 **총 평가손익 줄 삭제**(내 계좌 탭에 그대로) · **내 보유종목 실시간 가로 스크롤 칩 바** 유지 · 보유 없을 땐 안내 숨김.
  2. 국장·미장 버튼 줄 + `현물 전용 · 레버리지 없음 (1×)` 삭제 → 선택 종목 옆 **`KRX · 현물 1×` / `US · 현물 1×`** 배지 하나.
  3. **차트 툴바 2줄 → 1줄**: 타임프레임 바(1분~4시간 · LIVE · 네이버 배지) + **`[📐 지표·도구(N)]`** 접기 토글(기본 접힘 · 활성 지표 수 배지 · `aria-expanded`). 펼치면 `MA · 볼린저 · 거래량 · RSI · MACD | 추세 · 수평 · ↶ · 🗑` 스르륵(0.45s).
  4. 주문 박스: **시장가 = 1줄** `[시장가|지정가] + [25%][50%][75%][전액]`, **지정가 = 2줄**(아래줄 `[지정가][−][가격][+]` 30px 슬림 스테퍼 · `지정가` 라벨 탭 = 현재가 복원) · 중복 안내 문구 제거.
  5. **🏆 랭킹**: TOP 1~3 **포디움 확대**(카드 132/162px · 메달 30/44px · 1위 수익률 26px) · 참가자 0~2명이어도 **빈 자리표시자(`1위 대기` · `👑 도전하기`)**로 꽉 채움(가짜 봇 0 · D1 실데이터만) · 리스트는 **4~10위 TOP 10만**(`11위~` 미노출 · 10위 밖은 `내 순위 · TOP 10 밖`) · 참가자 ≤3명이면 리스트 대신 `👑 지금 바로 이번 주 첫 TOP 3에 도전해 보세요!`.
  6. `v4.12.48b` 완료분(🏆 랭킹 · 차트 최대 줌아웃 · LIVE 배지 위치 · 슬림 `장 마감` 칩 · `by 대니` 제거 · `🔍 종목 검색` · 기본 종목 칩 바 제거) 100% 보존.

- **④ [추가] 차트 십자가 바깥 터치 해제** (`app.js` · `ml_paper_trade.js`)
  - `pointerdown` 캡처(document) — 차트 래퍼(`#chartWrap` · `.mlp-cvwrap`) **바깥**을 누르면 십자가·툴팁 즉시 OFF + 다시 그리기. **`preventDefault()` 호출 0** — 누른 버튼·탭·지표는 원래 동작 그대로(RSI 토글·시장가 전환·지정가 전환 모두 라이브 확인).

- **⑤ [추가] 로또 게이지 차감을 추첨 완료 후로** (`ml_lotto_game.js`)
  - `runDraw` 시작 시 `ui.aura = null`/게이지 초기화 제거 → **`finishDraw`(마지막 공 낙하·결과 세트 확정 직후)에서 `beginGaugeDrain()`** — 0.42초 smoothstep으로 `🔥 과열 게이지` 감소 + 기운 배지 소진. 추첨 중(`ui.busy`)엔 게이지 감소 동결(기운 배지도 유지).
  - 오류·중단 안전: `runDraw` catch는 `busy` 해제만(게이지 보존) · `heat`/`gaugeDrain`은 `_test`로 노출.

- **⑥ 버전·검증** — `?v=4.12.49`(인덱스 31곳 · en/ja/zh · manifest · SEO 6장) · `sw.js ml-v4.12.49`(LANDING_RE 6장 예외 유지) · `app.js VERSION v4.12.49` · `v480_widgets/v483_report 4.12.49` · `ml_paper_trade 1.6.0` · **워커 v1.10.7**(`site 4.12.49` · feats `heatmap/quotes`).
  - `tests/verify_v41249.py` — **로컬 74 PASS · 0 FAIL / 라이브 42 PASS · 0 FAIL** (폰 390 · 폴드 840 · PC 1440 넘침 0 + 2열/3열 배치 · 24H 비승격 · 히트맵 2트랙 mock(8초 덧칠·DOM 유지·저전력) + 실측(144/137종목·ts 캐시·ttl 현재 시각 일치) · 모의투자 다이어트 전항목 · 랭킹 0/3/12/15명 · 십자가 안/밖(모의투자·상세·버튼 동작) · 로또 게이지 동결→완료 후 감소 · JS 예외 0 · 4xx/5xx 0).
  - 리포트: `screenshots/v41249-local-report.json` · `screenshots/v41249-live-report.json`.

## v4.12.48 🏆 주간 모의투자 랭킹 (무료 D1) · 회귀 안정화 · 공유 카드 'by 닉네임' 제거→중앙 marketlive.kr · [v4.12.48b] 모의투자 재연결 슬림화 · 차트 최대 축소 확장 (2026-12-23 · 워커 v1.10.6 · sw ml-v4.12.48b)

![v4.12.48 라이브 — 🏆 주간 모의투자 랭킹 탭(390px 모바일 · 2x): 4탭(주식|코인|내 계좌|🏆 랭킹) · 2026년 12월 4주차 · 참가자 3명 · 내 수익률/순위/닉네임(익명개미5444) · 랭킹 갱신 · TOP 3 금🥇은🥈동🥉 포디움 · 하단 안내](screenshots/v41248-live-paper-ranking.png)
![v4.12.48 라이브 — TCG 명언 카드(닉네임 '대니'로 생성해도 'by 닉네임' 0): 푸터 중앙 marketlive.kr + 그 아래 검색 한 줄](screenshots/v41248-live-tcg-footer.png)
![v4.12.48b 라이브 — 통합 모의투자 삼성전자 1분봉: 기본 종목 칩 바 제거 · LIVE · 네이버 배지가 타임프레임 바 위 우측으로(가림 0) · 차트 중앙 오버레이 0](screenshots/v41248-live-paper-stock-chart.png)
![v4.12.48b 라이브 — 2회 연속 실패 시뮬레이션: 중앙 오버레이 없이 1줄 상태 칩 '장 마감 · 마지막 체결 기준'(calm) · 캔들 유지 · 타임프레임 가림 0](screenshots/v41248-live-paper-stale-chip.png)
![v4.12.48b 라이브 — 모의투자 차트 최대 축소: 로드된 420봉 전체를 한 화면에(1px 얇은 봉) + 십자가 툴팁](screenshots/v41248-live-paper-zoomout.png)
![v4.12.48b 라이브 — 종목 상세 차트(app.js) 최대 축소: 일봉 177봉 전체 한 화면(1px 얇은 봉)](screenshots/v41248-live-detail-zoomout.png)

사용자 확정(2026-12-23 "1번부터 5번까지 전부 다 하자") — 이미 구축된 3대 자산(통합 모의투자 · 전역 닉네임 `window.MLNick` · Cloudflare 무료 D1 `marketlive-db`)을 결합한 **🏆 주간 모의투자 랭킹**을 0원·저부하로 출시하고, 같은 날 실폰 제보로 올라온 통합 모의투자 버그·UI 정리·차트 축소 요청을 `v4.12.48b`로 바로 이어 반영했다.

- **① 워커 v1.10.6 — D1 `paper_rank` + `POST/GET /paper/rank`** (`worker/index.js`)
  - 테이블 `paper_rank(week, uid, nick, return_pct, total_asset, trades, best_symbol, created_at, updated_at · PK(week,uid))` — D1 권한이 없는 배포 토큰 환경이라 **워커가 첫 요청 때 `CREATE TABLE IF NOT EXISTS`를 1회** 실행(DDL 멱등). 인덱스 `(week, return_pct DESC, total_asset DESC)`.
  - `POST /paper/rank { uid, nick, returnPct, totalAsset, trades, bestSymbol }` → KST ISO 주(`YYYY-Www`)로 **upsert** · **uid당 60초 쿨다운**(`ok:false, error:'cooldown', retry` 초) · **sanity clamp** `returnPct [-100, 1000]` · `totalAsset [0, 11억]` · `trades [0, 100000]` · `bestSymbol` 꺽쇠 제거·20자 · **닉네임 서버 2차 검증**(2~10자 · 사칭/욕설, 숫자 치환 우회 `시1발`까지 차단) · `uid`는 응답에 절대 노출하지 않음 · 응답은 신선한 TOP 30 + `me` 즉시 반환.
  - `GET /paper/rank?week=current&uid=...` → TOP 30(순위는 `ROW_NUMBER()` · 수익률↓·총자산↓·갱신순) + 전체 참가자 수 + 내 순위(`me`) · **Edge Cache + isolate 메모리 30초**(`edgeGetJson(ck, 30000)`)로 워커/D1 부하 최소화 · 변경 시 해당 uid 캐시 무효화.
  - `POST /paper/rank { uid, action:'delete' }` → 익명 uid 본인 행 삭제(검증 스크립트 정리용). `/health` → `v:1.10.6, site:4.12.48, feats` 에 `paper/rank` 추가.
- **② `ml_paper_trade.js` v1.5.0 — 🏆 랭킹 탭** (4번째 탭 `📈 주식 | 🪙 코인 | 📊 내 계좌 | 🏆 랭킹` · 390px 4탭 균등·가로 넘침 0)
  - 상단: `2026년 12월 4주차` · `참가자 N명` · **내 수익률(실시간)·내 순위(N위 / N명)·내 닉네임(`MLNick`, 없으면 `익명개미XXXX`)** · `[🏆 랭킹 등록/갱신]` · `✏️ 닉네임 변경`(모의투자 모달을 닫고 앱 **설정 탭**의 전역 닉네임 카드로 이동).
  - 본문: **TOP 1~3 금🥇·은🥈·동🥉 포디움**(2위 왼쪽 · 1위 중앙·더 높음 · 3위 오른쪽 · '나' 테두리 강조) + **4~30위 리스트**(닉네임 · 수익률% · 총자산 · 거래 횟수 · 주력 종목) + 내가 30위 밖이면 리스트 끝 `내 순위 · TOP 30 밖` 행. 참가자 0명 빈 상태 문구.
  - 하단: `※ 재미·모의투자 랭킹 (매주 월요일 00:00 KST 초기화 · 현금화 불가)`.
  - 연결: 탭을 열 때만 GET(30초 내 재열람은 캐시 사용 · **폴링 없음**) · 첫 등록 뒤엔 거래 체결·리필 때 60초 간격으로 **조용히 자동 갱신**(`ml.paper.rank.auto.v1`) · 서버 60초 쿨다운은 토스트로 안내.
- **③ 공유 카드 'by 닉네임' 크레딧 제거 + 중앙 marketlive.kr · 운영자 개인 닉네임 노출 정리** (사용자 추가 지시)
  - `ml_quote_game.js` TCG 명언 카드 푸터: 가운데 `by 닉네임` 삭제 → **그 자리 중앙에 `marketlive.kr`**(등급별 금·은·동 그라데이션 · `x=540 align center`) · 아래 `🔍 구글·다음에서 "마켓라이브" 검색` 정중앙 유지 · 공유 문구 `— marketlive.kr` · 오른쪽에 있던 주소 제거(중복 0).
  - `ml_lotto_game.js` 로또 카드: 헤더 오른쪽 `by 닉네임` 삭제(주소는 기존 푸터 중앙 `marketlive.kr` + 검색 한 줄로 통일) · 공유 문구 `· by` 삭제.
  - 운영자 닉네임 노출: 공개 HTML·JS·manifest·sitemap·SEO 6장 전수 grep → `대니`/`Danny`/`MADE BY` **0건** (워커 AI 프롬프트의 `'대니'` 페르소나도 중립 `마켓라이브 AI 증시 비서`로 교체 · `dannyyoon7.github.io`는 구 도메인 301 화이트리스트 `ALLOWED_ORIGINS`에만 남음). 사용자 익명 닉네임 기능(`ml_nickname.js`)·보유 성적표 제목(`익명개미XXXX의 모의투자 성적표`)은 유지.
- **④ [v4.12.48b] 실폰 제보 긴급 수정 + UI 정리 + 차트 최대 축소** (18:19 KST 캡처 제보 → 같은 날 반영)
  - **재연결 표시 슬림화**: 차트 한가운데를 가리던 `📡 시세 재연결 중…` 큰 오버레이 **폐지** → 차트 위 상태 줄 왼쪽 **1줄 상태 칩**(`.mlp-stchip`, 높이 16px)만 표시. 정규장 마감 시간대(평일 08:00 이전·15:45 이후·주말)엔 `장 마감 · 마지막 체결 기준`(calm)으로 명확히 표기.
  - **고착 방지**: 국장 1분봉은 **'오늘만' 먼저 요청**(응답 절반 → 타임아웃 예방) 후 실패/빈 응답이면 **이틀 범위 폴백**(`fetchOnce(back)` → `fetchOnce(fb)`). 일시 실패 1회는 조용히 2.5초 뒤 재시도, **2회 연속 실패부터 stale 표시** · 재시도 백오프 **2.5→5→10→15초** · 복구되면 자동 해제.
  - **LIVE 배지 위치**: 타임프레임 스크롤 바 안에 있던 `LIVE · 네이버` 배지를 **선택 종목 설명 줄 바로 위 우측**(`.mlp-statrow`)으로 이동 → 타임프레임 10종 **가림 0px²**.
  - **기본 종목 가로 칩 바 제거**: 국장·미국 / 코인 탭의 `삼성전자 · SK하이닉스 · …` 추천 칩 바(`#mlpStockSyms`/`#mlpCoinSyms`) 삭제(검색으로 대체, `🔍 종목 검색` 유지) · **내 보유종목 실시간 칩 바(`#mlpHoldBar`)는 유지**.
  - **차트 최대 축소 확장**: 모의투자 차트 `vb.bars` 상한 140 → **로드된 전체 봉(`candles.length`, 최대 420봉)** · 핀치/휠·팬 오프셋도 전체 봉 기준(`maxBarsOf`/`maxOffsetOf`). 앱 종목 상세 차트(`app.js`) `chartBarRange` `maxBars`도 `plotW/1.2` 제한 → **`n`(로드된 전체 봉)**. 봉 간격이 2.2px 미만이면 **1px 수직 라인**으로 선명 렌더링(모의투자 `thin`, 상세 `thinBar`) — 십자가·현재가선·MA/볼린저/거래량/RSI/MACD 정상.
- **⑤ 검증 `tests/verify_v41248.py`** (정적 + 로컬 모의 + 라이브 실측)
  - **로컬 PASS 50 · FAIL 0** / **라이브 PASS 60 · FAIL 0** (JS 예외 0 · 4xx/5xx 0)
  - 라이브 D1 실사용: `POST` 테스트 행 저장 → `GET` 노출·내 순위 확인 → 같은 uid 재제출 **60초 쿨다운** → clamp(99999→1000 · 총자산→11억 · trades→100000) → 닉네임 거부(`관리자`·`시1발`·`ㄱ`) → **테스트 row 전부 삭제(참가자 0명 원복)**.
  - 라이브 UI: 랭킹 탭 실등록(D1 저장 → 포디움 3 · `2위 / 3명` → 스크린샷 `v41248-live-paper-ranking.png` 780×1688) → 쿨다운 토스트 → `닉네임 변경` → 설정 탭 이동.
  - 회귀: 홈 4층 순서(+24H 자동 승격) · 점프 칩 12개 · 🌊 한강 미니 칩·상세 팝업 · 초성 검색 `ㅅㅅㅈㅈ`→삼성전자 · 공매도 더보기 📷 캡처 1080×1565 · 로또 모달 · SEO 6장 200/canonical — 전부 정상.
  - 공유 카드: `fillText` 후킹으로 닉네임을 `대니`로 두고 생성해도 **`by` 글자 0 · `대니` 0** · TCG `marketlive.kr` `x=540·center` + 검색 한 줄 `y=1318·center` 확인(로컬·라이브) · 스크린샷 `v41248-live-tcg-footer.png`(2160×2800).
  - 실폰 버그: 라이브 삼성전자 1분봉 420봉 정상 · **중앙 오버레이 0** · 타임프레임 가림 0px² · 실패 시뮬레이션(200 빈 배열) → 1회 조용히 → 2회 연속 상태 칩 `장 마감 · 마지막 체결 기준` → 복구 `LIVE · 네이버`. 최대 축소: 모의투자 420봉 한 화면(`bw 0.7px`), 상세 일봉 177봉 한 화면(`barStep 1.59px`), 1px 얇은 봉 색상 컬럼 ≥ plotW×0.9.
- **⑥ 버전** — `?v=4.12.48`(변경된 `app.js`·`ml_paper_trade.js`는 `?v=4.12.48b`) · `sw.js ml-v4.12.48b`(LANDING_RE 6장 예외·랜딩 사전 캐시 유지) · `ml_paper_trade.js 1.5.1` · `app.js VERSION v4.12.48` · `v480_widgets/v483_report 4.12.48` · **워커 v1.10.6** · 커밋 `9a7156f`(기능) + `fbdd2a2`(48b) + 이 문서 커밋.
- **솔직한 한계**: ① 랭킹은 브라우저 익명 uid 기준이라 기기·브라우저를 바꿔도 자동으로 이어지지 않고(닉네임은 전역 `MLNick` 공유), 서버 조작 방지도 clamp·쿨다운·닉네임 검증 수준이지 계좌 증명은 아니다. ② 주 경계는 KST 월요일 00:00이며 이전 주 데이터는 D1에 남지만 화면은 이번 주만 본다(지난주 조회 UI 없음). ③ 18:19 고착의 근본 원인은 그 시각 네이버 분봉 응답 지연/실패로 추정되며(재현 시 현재는 정상), 이번 수정은 **응답 축소·폴백·조용한 백오프·슬림 표시**로 고착과 가림을 막는 방식이다. ④ 해외 지수 분봉(`/kr/overseas-candles`)이 간헐적으로 502를 내는 것은 기존 업스트림 이슈로 이번 범위 밖.

## v4.12.47 🔎 SEO 전용 랜딩 페이지 6장 + sitemap.xml + sw.js 랜딩 예외 (2026-12-23 · sw ml-v4.12.47)

![v4.12.47 라이브 — /lotto/ 로또 번호 생성기 랜딩(390px 모바일): 다크 네이비&골드 · 무료 로또 번호 추천·명당 배출점·당첨 번호 통계 h1 · CTA · 5색 공 화면 예시](screenshots/v41247-live-seo-lotto.png)
![v4.12.47 라이브 — /kimp/ 김치프리미엄 실시간·김프 계산기 랜딩(1280px PC): 히어로 2단 + 김치프리미엄 카드 화면 예시(+5.26%)](screenshots/v41247-live-seo-kimp-pc.png)

사용자 확정(2026-12-23): 메타태그 키워드 나열 대신, 사람들이 **구글·다음·네이버**에 실제로 검색하는 핵심 키워드별 **고품질 독립 SEO 랜딩 페이지 6장**을 확장자 없는 클린 URL(`/{slug}/index.html`)로 구축. 기존 앱 파일 `app.js`·`index.html`은 건드리지 않고 독립 랜딩 HTML + `sitemap.xml` + `sw.js` 버전/예외만 손댔다.

- **① 6개 랜딩 페이지 (`/{slug}/index.html` · 모두 고유 title·description·canonical·OG·Twitter·JSON-LD)**
  | URL | 타겟 키워드 | CTA 딥링크 | 본문(공백 제외) |
  |---|---|---|---|
  | `/lotto/` | 로또 번호 생성기 · 무료 로또 번호 추천 · 로또 명당 배출점 · 로또 당첨 번호 통계 | `/?nav=extra` (개미놀이터) | 3,269자 |
  | `/kimp/` | 김치프리미엄 실시간 · 김프 계산기 · 업비트·바이낸스 · 비트코인 김프 | `/?nav=home` (홈 4층 김프 카드) | 3,431자 |
  | `/liquidation/` | 코인 청산맵 · 비트코인 청산 히트맵 · 선물 청산 지도 | `/?nav=market&cat=coin` (시장 탭 암호화폐 청산맵) | 3,179자 |
  | `/night-futures/` | 코스피200 야간선물 · 나스닥 선물추종 · 해외선물 실시간 시세 | `/?nav=market&cat=fut` (시장 탭 선물 → 야간) | 3,325자 |
  | `/paper-trade/` | 무료 주식 모의투자 · 코인 선물 모의투자 · 로그인 없는 모의투자 | `/?nav=extra` (개미놀이터 → 통합 모의투자) | 3,130자 |
  | `/heatmap/` | 국내주식 히트맵 · 미국주식 히트맵 · 코스피·코스닥 섹터 히트맵 | `/?nav=home` (홈 글로벌 마켓 🗺️ 히트맵 버튼) | 3,070자 |
  - **디자인**: `marketlive.kr` 다크 네이비(`#0b111e`) & 골드(`#f5c451`) 통일 · 기존 로고 `/icons/icon-192.png` 재사용 · 390px 모바일 / 1280px PC 완벽 반응형(가로 넘침 0) · 페이지마다 도구별 CSS 목업을 넣고 전부 **`화면 예시`** 배지로 실제 시세와 구분 · K-Pretendard 시스템 폰트(외부 요청 0)
  - **구조**: 히어로(브레드크럼·eyebrow·h1·리드·CTA·특징 칩) → 주요 기능 카드 4~6 → 사용 방법 4단계 → 용어 설명 6개 → 더 자세히 알아보기 3블록 → FAQ 4문항(접기/펼치기) → ⚠️ 주의사항/면책 → 하단 CTA 밴드 → 다른 5개 도구 내부 링크 그리드 → 푸터(홈·소개·개인정보·문의)
  - **SEO 메타**: 고유 `<title>` · `<meta name="description">`(60자+) · `<link rel="canonical">` = `https://marketlive.kr/{slug}/` · `hreflang ko/x-default` · OpenGraph(`og:title`·`og:description`·`og:image` 1200×630 기존 `og-share.png`·`og:url`) · Twitter `summary_large_image` · `robots index,follow` · **meta keywords 없음**(브리프: 키워드 나열 대신 본문 품질로 승부)
  - **JSON-LD(`@graph`)**: `WebPage` + `WebApplication`(applicationCategory FinanceApplication, lotto는 UtilitiesApplication · `isAccessibleForFree:true` · `offers price 0 KRW` · `featureList`) + **`FAQPage`(4문항 — 본문 FAQ 문구와 100% 일치)** + `BreadcrumbList` · Organization/WebSite는 `/`의 `@id` 참조
  - **전환 CTA**: 상단·하단 2곳에 **`🚀 마켓라이브에서 실시간으로 열기 →`** · 도구별 `?nav=` 딥링크로 해당 탭이 바로 열림(라이브에서 `state.nav`·`state.tab` 일치 확인) · 버튼 아래에 어디를 누르는지 한 줄 안내
  - **내부 링크**: 6개 페이지 하단에 자기 자신을 뺀 **다른 5개 도구 카드 그리드**(크롤러 순환 유입)
  - **추가 기능**: `/kimp/`에 **실제 동작하는 김프 계산기**(업비트 원화가·해외 달러가·원/달러 환율 입력 → 김프/역프 %·색상·문구 즉시 계산 · 1,000단위 콤마 · 빈 값 가드 · 예시 복원 · 전부 브라우저 내 계산, 서버 전송 0)
- **② sitemap.xml** — 6개 신규 URL 모두 `lastmod=2026-12-23` · `changefreq=weekly` · `priority=0.8` 추가(총 12 URL)
- **③ sw.js (`ml-v4.12.47`)**
  - `SHELL`에 `./lotto/`·`./kimp/`·`./liquidation/`·`./night-futures/`·`./paper-trade/`·`./heatmap/` 사전 캐시
  - `LANDING_RE = /^\/(lotto|kimp|liquidation|night-futures|paper-trade|heatmap)\/?$/` — 네트워크 실패 시 navigate 폴백에서 랜딩 페이지를 **앱 홈(`index.html`)으로 덮지 않고** 자기 페이지 캐시 → 없으면 503 오프라인 안내 반환
  - 캐시 이름 `ml-v4.12.46` → **`ml-v4.12.47`**(활성화 시 구 캐시 정리) · 라이브에서 새 SW 활성 후 `/lotto/` 이동 시 랜딩 유지 실측
- **④ 생성기 `tools/build_seo_landings.py`** — 공통 CSS·헤더·푸터·관련 도구 그리드·JSON-LD 빌더 + 페이지별 데이터(기능·단계·용어·추가 가이드·FAQ·주의)로 6장 일괄 생성(재생성: `python3 tools/build_seo_landings.py`)
- **검증 `tests/verify_v41247.py`** — 정적 + 로컬 + 라이브
  - **로컬 PASS 112 · FAIL 0** / **라이브 PASS 124 · FAIL 0** (JS 예외 0 · 랜딩 4xx/5xx 0)
  - 정적: 6장 고유 title/desc/canonical · OG/Twitter · JSON-LD WebApplication+FAQPage(본문 FAQ와 문구 100%) · 내부 링크 5개 · CTA 문구/링크 · 타겟 키워드 본문 반영 · 본문 3,000자+ · sitemap 6 URL · sw.js 버전/가드 · 기존 앱 파일(v4.12.46) 미변경
  - 로컬·라이브 브라우저: 6장 × 390/1280 = 12회 로드 전부 HTTP 200 · title/canonical · h1 · CTA 2곳(첫 화면 포함) · 가로 넘침 0 · 이미지 정상 · FAQ 4 · 본문 3,000자+ · 김프 계산기 4케이스(기본 +5.26% → -2.26% 역프 → 빈 값 – → 복원)
  - 라이브: sitemap.xml/sw.js 배포 확인 · 서비스워커 `ml-v4.12.47` 캐시 생성 + `/lotto/` 홈 덮개 방지 · **CTA 딥링크 6개** 모두 앱 해당 탭(`extra` / `home` / `market·coin` / `market·fut` / `extra` / `home`)으로 열림 확인
- **스크린샷**: `screenshots/v41247-live-seo-lotto.png`(390×844@2x) · `screenshots/v41247-live-seo-kimp-pc.png`(1280×800) · 리포트 `v41247-local-report.json` / `v41247-live-report.json`
- **버전 4.12.47** — `sw.js ml-v4.12.47` · 랜딩 6장 · `sitemap.xml` 갱신 · **`app.js`·`index.html`·manifest `?v=4.12.46` 유지(미변경)** · 워커 변경 없음(v1.10.5 유지) · 커밋 `d213255`(기능) + 이 문서 커밋.
- **솔직한 한계**: ① 목업 숫자·차트·타일은 전부 `화면 예시` 라벨을 단 설명용 디자인이며 실시간 데이터가 아니다(실제 값은 앱에서). ② `/lotto/`의 타겟 키워드 중 '로또 명당 배출점·당첨 번호 통계'는 앱의 회차별 1·2등 배출점·HOT/COLD 통계 기능을 안내하는 것이고, 공식 통계청·복권위원회의 별도 통계 자료를 새로 수집하진 않는다. ③ 랜딩의 CTA 딥링크는 `?nav=` 쿼리로 탭을 여는 방식이라 히트맵·통합 모의투자·청산맵처럼 탭 안의 **모달/버튼**은 페이지 안내 문구대로 한 번 더 눌러야 한다(해시 딥링크는 앱 부팅 가드가 지우는 구조라 쿼리 방식 사용). ④ 검색엔진 색인 반영에는 시간이 걸린다 — 배포 직후 `tools/indexnow_ping.py`로 6개 URL을 IndexNow(Bing·Naver)에 제출해 **200 접수(6개)** 확인했다.

## v4.12.46 🏠 홈 4층 재배치 · 점프 칩 1:1 동기화 · 🌙 24H 자동 승격 · 🌊 한강 수온 헤더 미니 칩 (2026-12-23 · 워커 v1.10.5)

![v4.12.46 라이브 — 홈 4층 순서 전체(390폭 풀 스크롤): 1층 리포트→AI 루나→(장 마감 승격 24H)→글로벌 마켓→관심 / 2층 수급→TOP 10→섹터→공매도→심리 / 3층 속보 3줄→일정 / 4층 김치프리미엄→청산 히트맵](screenshots/v41246-live-home-order.png)
![v4.12.46 라이브 — 상단 상태바 날씨 칩 바로 옆 🌊 한강 7.0°C 미니 칩 + 1층 소제목 + 점프 칩 12개 순서(390×844 헤더 확대)](screenshots/v41246-live-header-hangang.png)
![v4.12.46 라이브 — 🌊 한강 미니 칩 탭 → 상세 팝업(선유 7.0°C · 기준 2026.12.23 17:00 KST · 탄천/중랑천/안양천/선유 측정소별 · 출처 서울 열린데이터광장 · 📷 캡처)](screenshots/v41246-live-hangang-modal.png)
![v4.12.46 라이브 — 한강 수온 캡처 카드(1080×1160): 선유 · 기준 시각 · 출처 서울 열린데이터광장(서울시 수질자동측정망) + 하단 검색 한 줄](screenshots/v41246-live-hangang-cap.png)

사용자 확정(17:06~17:28): **"루나는 1층 유지해야지" · "한강수온 작동 안 하더라" · "1번부터 5번까지 다 해야 되는 거 아니야?" · "한강 수온은 없애버리고 날씨 옆에 작게 넣자."**

- **① 🏠 홈 4층 중요도순 재배치** (역할 분리 · 중복 정리)
  - **1층 · 켜자마자 3초 브리핑** — `📰 시황 리포트`(v483 배너) → `💬 AI 증시비서 루나/레오`(간판 유지) → `🌐 글로벌 마켓`(전광판 티커 + 주요 지수) → `⭐ 내 관심종목`(기존 9번째 → 1층 승격)
  - **2층 · 오늘 장 판세 TOP 5** — `💰 실시간 투자자 매매동향(수급)` → `🔥 급등·급락·거래대금 TOP 10`(기존 하단 슬롯 위젯 → 2층 승격) → `🏭 섹터·테마 강도(업종 + 264 테마)`(하단 → 2층 승격) → `📉 공매도 상위 TOP 5` → `📊 시장 심리(공포·탐욕·VIX)`
  - **3층 · 뉴스·일정** — `⚡ 실시간 속보`(**핵심 3줄만**, 전체는 `[더보기 ›]` → `뉴스` 탭) → `📅 오늘 주요 일정`
  - **4층 · 24시간·코인 특화 & 재미** — `🌙 24시간 해외가(크립토)` → `💰 김치프리미엄` + `💥 청산 히트맵` 바로가기(시장 탭 암호화폐 청산맵으로 이동, 홈 중복 0) *(큰 한강 수온 카드는 제거)*
  - 각 층 사이에 은은한 골드 태그 **층 소제목 4개**(`1층 켜자마자 3초 브리핑` · `2층 오늘 장 판세` · `3층 뉴스·일정` · `4층 24시간·코인 & 재미`) — `#hmFloor1~4` / `.hm-floor`
  - 모든 카드의 `[📷 캡처]` 우측 상단·`[더보기 ›]` 맨 아래 풀폭(v4.12.44) · 공유 카드 하단 검색 한 줄(v4.12.45) 규칙 유지
  - PC(≥1024px) 12열 그리드도 새 4층 순서로 재배치 — 1층(지수 8+관심 4) / 2층(수급 8+심리 4 · 공매도 4 · 랭킹·섹터 12) / 3층(속보 6+일정 6) / 4층(24H 12 · 김프+청산 6+6) / 푸터
- **② 🧭 상단 점프 칩 바(`#homeJumpTrack`) 1:1 동기화** — `📰 리포트 → 💬 AI → 🌐 지수 → ⭐ 관심 → 💰 수급 → 🔥 랭킹 → 🏭 섹터 → 📉 공매도 → 📊 심리 → ⚡ 속보 → 📅 일정 → 🌙 24H` · 12개 칩 모두 클릭 → smooth 스크롤 안착(상단 115px) · `IntersectionObserver` 골드 활성 일치
- **③ 🌙 24H 자동 승격 (`homeOvPromoted` · `homeApplyFloorOrder`)** — 장 마감 **15:45 ~ 익일 08:00** 및 **주말**에는 `#hOvWrap`을 4층에서 **글로벌 마켓 바로 위(1층 상단, `#v480HomeTopSlot` 과 `#homeTicker` 사이)** 로 자동 이동 · 장중엔 4층 맨 위(장중·마감 경계 자동 전환, `renderHome`/`paintHome` 에서 매번 확인)
- **④ 🌊 한강 수온 — 홈 큰 카드 제거 → 상태바 날씨 옆 미니 칩 + 상세 팝업**
  - `#hgChip` 미니 칩(`🌊 한강 7.0°C` / 결측 시 `🌊 한강 –`)을 `#wxChip` 날씨 칩 바로 옆 같은 줄(상태바 우측)에 배치 · 5분마다 갱신 · 탭 → 상세 팝업(`#mlHgModal`): 측정소(선유) · 기준 시각(2026.12.23 17:00 KST) · 구분(한강 본류 · 서울시 수질자동측정망) · 출처(서울 열린데이터광장) · **측정소별 수온**(탄천 점검중 · 중랑천 9.1°C · 안양천 12.2°C · 선유 7.0°C) · `📷 캡처 카드 만들기`(1080×1160) · `새로고침`
  - `mountFunWidgets` 에서 `.w480-hg` 카드 제거(홈 `.w480-hg` 0개) · `window.__ML_HANGANG` 노출 · 한강 캡처 카드 출처 줄 `서울 열린데이터광장 (서울시 수질자동측정망)` · `answerHangang`(AI 비서) 출처도 갱신 · 3D 한강 공간·AI 답변은 기존 `hangang()` 그대로 동작
- **⑤ 🌊 한강 수온 API 실측 진단 & 복구 — 워커 v1.10.5**
  - **원인**: 기존 1순위 `api.ivl.is/hangangtemp/` 가 `{"error":"JSON 디코딩 오류: Syntax error near location 1:1"}` 를 돌려줘 0℃·결측(–). 미러 `hangang.life` 도 서울시 시스템 통신 실패 상태였다.
  - **복구**: 1순위를 **서울 열린데이터광장 `WPOSInformationTime`**(서울시 한강 및 주요지천 수질 측정 자료 · 서울시 수질자동측정망 · 1시간 단위 · 공식)으로 교체 · 워커에서 `http://openapi.seoul.go.kr:8088/{KEY}/json/WPOSInformationTime/1/{n}/` 직접 호출(샘플키는 1회 최대 5건이라 `1/5/`, 실발급키 `SEOUL_API_KEY` 가 있으면 `1/24/`) · 실패 시 **미러 한강물온도.com SSR HTML 파싱(`hgRowsOfMirror`)** → `api.hangang.life` → `api.ivl.is` 순서 · 직전 정상값 30분 유지
  - **대표값 규칙**(`hgBuild`): 최신 시각(YMD+HR) 행 중 **한강 본류 '선유' 우선**, 없으면 같은 시각 유효 측정소 → 0℃ 이하·`점검중` 은 `null`(가짜 0 금지) · `stations` 배열로 측정소별 수온 동봉 · `ageMin>180` 이면 `stale` · 캐시 키 `hangang_v2` (5분) · `/hangang?dbg=1` 은 소스별 진단 반환
  - **실측(2026-12-23 17:00 KST)**: `src: seoul` · **선유 7.0°C** · 탄천 점검중 · 중랑천 9.1°C · 안양천 12.2°C · `ageMin 36~50 · stale false`
- **검증** `tests/verify_v41246.py` — 정적 + 워커 실측 + 로컬 + 라이브: **로컬 PASS 34 · FAIL 0** · **라이브 PASS 37 · FAIL 0** (JS 예외 0 · 주요 요청 4xx/5xx 0). 4층 순서(장중/승격) · 승격 경계(금 15:44/15:45 · 목 07:59/08:00 · 토 11:00 · 목 10:30) · 점프 칩 12개 클릭 스크롤·골드 활성 · 2층 승격 위치 · 속보 3줄→뉴스 탭 · 한강 미니 칩 실측(날씨 옆 같은 줄) · 상세 팝업 · 캡처 카드 · 청산 히트맵 링크 이동까지 전수.
- **스크린샷**: `v41246-live-home-order.png`(780×14202 풀 스크롤) · `v41246-live-header-hangang.png`(헤더 확대) · `v41246-live-hangang-modal.png` · `v41246-live-hangang-cap.png` · 로컬 `v41246-local-*` · 워커 진단 `v41246-worker-hangang.json`
- **버전 4.12.46** — `app.js v4.12.46` · `v480_widgets 4.12.46` · `v483_report 4.12.46` · `sw.js ml-v4.12.46` · HTML/manifest `?v=4.12.46`(에셋 `4.12.42b` 유지) · 워커 **v1.10.5**(`/health` `v:1.10.5, site:4.12.46`) · 커밋 `cff28fc`.
- **솔직한 한계**: 서울시 API 는 키가 없어 공개 샘플키(1회 5건)로 호출한다 — 최신 1시간 4개 측정소는 모두 들어오지만 결측 시 직전 시각까지 내려가는 폴백은 1건 부족하다(그 경우 미러 파싱이 24건을 그대로 읽어 보완). 미러(한강물온도.com)는 독립 운영 사이트라 구조가 바뀌면 파싱이 깨질 수 있고, 그때는 `api.hangang.life`/`ivl.is` 또는 키 발급으로 넘어간다. 24H 승격은 단말 시계 기준 KST 판정이다.

## v4.12.45 🔍 전 공유 카드 하단 "구글·다음에서 마켓라이브 검색" 일괄 적용 (2026-12-23)

![v4.12.45 라이브 — 📊 공매도 현황 한눈에 종합 카드: marketlive.kr 바로 아래 🔍 구글·다음에서 "마켓라이브" 검색 · 출처 줄과 충돌 0](screenshots/v41245-live-cap-short.png)
![v4.12.45 라이브 — 🏆 국장 TOP 10 한눈에 카드: 하단 워터마크 아래 검색 유도 한 줄 정중앙](screenshots/v41245-live-cap-top10.png)
![v4.12.45 라이브 — 🎱 로또 번호 공유 카드(2160px): marketlive.kr 로고+주소 바로 아래 검색 유도 한 줄](screenshots/v41245-live-cap-lotto.png)

사용자 확정(17:04): 모든 공유 카드(📷 캡처 버튼으로 생성되는 이미지)의 하단 워터마크 영역에 `marketlive.kr` 와 함께 **`🔍 구글·다음에서 "마켓라이브" 검색`** 문구를 깔끔하게 일괄 추가했다. 네이버는 아직 색인 반영 중이라 `구글·다음` 으로 표기.

- **공통 문구·헬퍼** — `CAP_SEARCH = '🔍 구글·다음에서 "마켓라이브" 검색'` · `capSearchPrompt(ctx, cx, y, opt)`(app.js 전역 · v480_widgets 내부 동명 헬퍼). 다크 카드용 골드 `#e3c47e` / 라이트 테마는 `T.tx2` · `textAlign='center'` · 폭에 안 들어가면 자동 축소(`capFit`/`sjFit`) · 1080px 기준 23~24px(420/432 논리 px 카드 9.4~9.6px · 로또·모의투자·명언 23px · 리포트 22px · 히트맵 15논리 px=22.5px@2160).
- **① app.js 공용 워터마크 `capWatermark`** — 좌 `마켓라이브 · 실시간 증시` ↔ 우 `🌐 marketlive.kr` 바로 아래 `base + 15` 정중앙(넓은 히트맵 카드는 `base + 24`·15px). 이 공용 푸터를 쓰는 **14개 카드**: `artCardImage`(📰 기사) · `capAiImage`(AI 종합 분석) · `capChartImage`(차트) · `capMainImage`(시장/관심) · `capHomeImage`(홈 요약) · `capMarketImage`(시장 탭) · `capFlowTabImage`(수급주체별 상위) · `capStockShortImage`(종목 공매도) · `capSemiImage`(반도체·D램) · `capCalImage`(경제지표) · `capNewsImage`(뉴스) · `capHeatImage`(히트맵) · `capDramImage`(D램 현물가) · `capCalModalImage`(지표 상세).
- **② app.js 자체 푸터 3종** — `ovCapCanvas`(🌐 해외가 카드, `footY+28`) · `capOvChartImage`(24H 해외가 차트, `footY+28`) · `capShortOverviewImage`(📊 공매도 현황 한눈에, `marketlive.kr` `footY+23` 아래 `footY+40` · 출처(KIS·KRX) 줄은 `footY+56` 로 내려 충돌 0).
- **③ v480_widgets.js 공용 `capFooter`** — `마켓라이브 · marketlive.kr`(baseY) → 시각(baseY+14) → **검색 한 줄(baseY+29)** 3줄 센터 정렬. 사용 **8개 카드**: `themeListCardCanvas`(🔥 테마 목록) · `stocksCardCanvas`(테마·섹터 관련주) · `rk100CardCanvas`(랭킹 100위) · `liqCardCanvas`(💥 청산 히트맵) · `churchCardCanvas`(⛪ 기도예배당) · `spaceCardCanvas`(3D 공간 캡처 — 법당·한강·하와이·거리·화성 등) · `verseCardCanvas`(📜 오늘의 말씀) · `brakeBadgeCanvas`(🛡️ 뇌동 방어 배지).
- **④ v480_widgets.js 자체 푸터 5종** — `sectorCardCanvas`(🏭 섹터별 강도)·`rankCardCanvas`(🏆 급등·급락·거래대금 TOP 10): `marketlive.kr` `footY+24` 아래 `footY+41`(FOOT_H 42→62) · `aiChatCardCanvas`(💬 AI 증시비서): 좌우 푸터 아래 `fy+15`(footH 50→66) · `sajuCardCanvas`(사주 투자운): 각주 아래 `noteEnd+15` · `miniCapFooter`(홈 미니 캡처 — 한강 수온 · 김치프리미엄 · 공포·탐욕 · VIX): `baseY+15` · `miniTrendCard`(📊 투자자 매매동향): `footBase+15`.
- **⑤ 리포트 · 미니게임 4모듈** — `v483_report.js buildCardCanvases`: 책임 문구 아래 32px 정중앙 `🔍 … 검색` 22px GOLD(ops 정렬 `center`, x=720) · `ml_lotto_game.js buildCardCanvas`: 로고+`marketlive.kr`(CH-110) 아래 `CH-76` 23px · `ml_paper_trade.js buildChartShareCanvas`·`buildShareCanvas`: 카드 높이 1080×1350→**1080×1420**, `marketlive.kr`(1322) 아래 1356 23px · `ml_quote_game.js buildShareCard`: 1080×1350→**1080×1400**, 날짜·닉·주소 줄(FY 1274) 아래 `FY+44` 23px.
- **⑥ 여백·겹침 0** — 검색 줄이 들어갈 만큼 각 카드 하단 여백을 15~24px(로또 +26 · 모의투자 +70 · 명언 +50) 늘려 잘림 0 · 출처 줄과 baseline 간격 14~44px · 모든 카드 정확히 가로 정중앙(오차 0px).
- **검증** `tests/verify_v41245.py` — 정적 + 로컬 + 라이브: 로컬 **PASS 38 · FAIL 0** · 라이브 **PASS 23 · FAIL 0** (JS 예외 0 · 주요 요청 4xx/5xx 0). 캔버스 `fillText` 가로채기로 22개 카드 실렌더 문구·정렬·여백·줄 충돌(≥11px)·잘림을 수치 검증. 스크린샷 `v41245-live-cap-short.png`(1080×1565) · `v41245-live-cap-top10.png`(1080×1576) · `v41245-live-cap-lotto.png`(2160×1760) · 로컬 `v41245-local-cap-short.png` · `v41245-local-cap-theme-list.png`(capFooter 3줄) · `v41245-local-cap-saju.png` · `v41245-local-cap-aichat.png`(자체 푸터 2종 추가 눈 검수).
- **버전 4.12.45** — `app.js v4.12.45` · `v480_widgets 4.12.45` · `v483_report 4.12.45` · `sw.js ml-v4.12.45` · HTML/manifest `?v=4.12.45`(에셋 `4.12.42b` 유지) · 워커 변경 없음(v1.10.4 유지).
- **솔직한 한계**: 검색 문구는 사용자 지정 한국어 문구를 모든 언어 모드 카드에 공통 적용했다(브랜드 검색 키워드가 '마켓라이브'라 유지). 모의투자 카드 두 장은 높이가 1350→1420 으로 커져 UI 메타 문구도 `1080×1420 PNG` 로 함께 갱신했다. 일부 희소 카드(AI 비서 대화·사주·법당 등)는 UI 플로우 대신 같은 푸터 함수(`capFooter`/`capSearchPrompt`) 호출과 로컬 실렌더 3종(테마 목록·TOP10·섭터/랭크)으로 확인했다.

## v4.12.44 📉 공매도 더보기 캡처 복구 · 📊 공매도 현황 한눈에 종합 카드 · 📷 캡처/더보기 버튼 전면 통일 · ⏱ 카운트다운 제거 · 🎟️ 로또 사러 가기 (2026-12-23)

![v4.12.44 라이브 — 홈 공매도 캡처: 📊 공매도 현황 한눈에 1080×1520 종합 카드(코스피·코스닥 요약 · 대금순/비중순 TOP 10 · 3색 절대 게이지 · 범례 · KIS/KRX · marketlive.kr)](screenshots/v41244-live-short-home-cap.png)
![v4.12.44 라이브 — 공매도 더보기(시장 탭 공매도) 상단 📷 캡처 → 같은 종합 카드 정상 생성](screenshots/v41244-live-short-more-cap.png)
![v4.12.44 라이브 — 홈 카드 캡처(헤더 우측 끝 28px 알약) · 더보기(카드 맨 아래 36px 풀폭) 전면 통일](screenshots/v41244-live-home-buttons.png)
![v4.12.44 라이브 — 로또 번호 뽑기 하단 🎟️ 로또 사러 가기(공식 동행복권 ↗)](screenshots/v41244-live-lotto-buy.png)

사용자 제보(16:32) "공매도 더보기 누르면 캡처가 안돼" · "홈에서 캡처누르면 정보가 너무 적고" · "더보기버튼 캡처버튼 모양 위치도 전부 제각각이야" · "특히 공매도 캡처 공간아깝게 넣을수있는거 최대한" + 추가 지시(카운트다운 제거 · 로또 사러 가기)를 한 번에 반영했다.

- **① [P0] 공매도 더보기 캡처 복구** — 원인: 홈 [더보기 ›] → 시장 탭 `short` 뷰에서 **상단 📷 캡처(`#capMarket`)** 가 `capMarketImage()` → `visibleItems()`(0종) → `null` → **'캡처할 시세가 없어요'** 토스트. `doCapture()` 라우팅에 `state.tab === 'short' → 'shortTab'` · `'flow' → 'flowTab'` 추가 + `ensureShortBoth()`(코스피·코스닥 상위 30을 캡처 직전 확보 — 기존 `/short/top` 재사용). 공매도 상위 30 헤더 [📷 캡처]·상단 [📷 캡처] 모두 같은 종합 카드 생성.
- **② [P0] 📊 공매도 현황 한눈에 — 1080×1520(432×2.5) 다크&골드 종합 카드** (홈·더보기 공통 `capShortOverviewImage`)
  - 헤더: 로고·마켓라이브 ↔ 발행시각 KST · 그라데이션 제목 `📊 공매도 현황 한눈에` · `2026.12.22(화) 종가 기준 · KIS 공매도 상위종목 코스피 30 + 코스닥 30종목 · 정규장 마감 기준`
  - 시장 요약 바(2박스): 코스피 — 공매도 대금 합계 **2,741억원** · 평균 비중 12.4% · 최고 비중 한미반도체 29.6% · 최대 대금 현대차 531억 · 20%↑ 7종 / 코스닥 — 810억원 · 평균 13.2% · 최고 에코프로비엠 29.3% · 최대 주성엔지니어링 202억 · 20%↑ 6종
  - 본문 2열: 좌 **💰 공매도 대금순 TOP 10** · 우 **📊 비중순 TOP 10** (코스피+코스닥 통합 60종목) — 순위(1~3 금·은·동 원) · 종목명 + 시장 태그 · 공매도 대금 · 비중% · **3색 절대 게이지 바(0~100%: `<10%` 블루 · `10~20%` 골드 · `20%↑` 빨강)** · 등락률
  - 섹션 바 `코스피+코스닥 합산 3,551억원 · 평균 비중 12.8% · 20%↑ 13종` · 하단 3색 범례 + `막대 = 총 거래량 대비 공매도 비중(0~100%)` + **출처 한국투자증권(KIS)·KRX 기준 + marketlive.kr 워터마크**
  - 홈 캡처(`data-minicap="short"`) · 시장 탭 상단 `#capMarket` · `[data-trcap="shortTab"]` 셋 다 같은 카드(공유 문구도 요약+대금순/비중순 TOP 10 전체 텍스트).
- **③ [P1] 📷 캡처 · 더보기 버튼 전면 통일** — 공용 클래스 **`.ml-capbtn`**(헤더 우측 상단 끝 고정 · 높이 28px · 알약 `999px` · `11.5px Bold` · 테두리 `1px rgba(255,255,255,.12)` · 배경 `rgba(255,255,255,.04)` · 아이콘 14px 세로 중앙) · **`.ml-morebtn`**(카드 맨 아래 · 풀폭 · 높이 36px · 모서리 12px · 같은 테두리/배경/폰트).
  - 홈(index.html): 글로벌 마켓 `전체 보기 ›` · 공매도/관심종목/속보 `더보기 ›` · 일정 `캘린더 전체 보기 ›` 를 헤더에서 **카드 맨 아래**로 이동 · `#capHome`·매매동향·공매도 캡처 = `[📷 캡처]` 텍스트 알약(헤더 마지막) · 공포·탐욕/VIX 는 좁은 반쪽 카드라 같은 28px 원형 아이콘(`.ml-capbtn.ic`).
  - 위젯(v480_widgets): AI 비서 · 한강 수온 · 김치프리미엄 · 급등·급락·거래대금 TOP 10 · 섹터별 강도 · 청산맵 캡처 = `[📷 캡처]` 알약(새로고침 **다음**=헤더 우측 끝으로 순서 변경) · 위젯 더보기 3곳(`더보기 (100위까지 보기) →` · `전체 78개 업종 보기 →` · 테마 264) = `.ml-morebtn`.
  - 시장/상세: 24H 카드 `[📷 캡처]` + `더보기 · 총 40종` · 공매도 상위 30/수급주체별 상위/종목 공매도 현황 헤더 캡처 = `.ml-capbtn` · 관련주 모달은 `⛶ · 📷 · ✕` 순서 유지(모달 버튼도 `.ml-capbtn.ic`).
- **④ [P1] 상단 `N초 후 갱신` 카운트다운 제거** — 표시 텍스트만 hidden/빈 값(폴링·`nextTickAt`·자동 갱신 로직 그대로). 상태 바는 `● 16:50:12 갱신 · 자동` + 우측 날씨 칩, 헤더 우상단 `↻` 수동 새로고침 유지.
- **⑤ [P2] 🎟️ 로또 사러 가기** — `ml_lotto_game.js` 하단 메인 CTA(`번호 추첨하기`) 바로 아래에 공식 동행복권 링크 버튼 추가: `href="https://www.dhlottery.co.kr/"` · `target="_blank"` · `rel="noopener noreferrer"` · 문구 `🎟️ 로또 사러 가기 · 공식 동행복권 ↗`(과도한 베팅 유도 문구 없이 공식 사이트 이동 안내 톤, ghost 스타일 38px). URL 은 `curl -L` 로 HTTP 200 확인.
- **⑥ [P2] 기타 홈 캡처 점검** — 공포·탐욕(0~100) · VIX(0~40) 미니 캡처에 **구간 눈금 바**(구간 색 밴드 + 현재 값 위치 마커 + 경계 숫자)를 추가해 큰 숫자·4행 표·해설·푸터와 함께 밀도를 올렸다. 한강 수온·김치프리미엄(4행+해설)·투자자 매매동향(3단 선차트+일별 거래대금)·홈 화면 전체 캡처는 기존대로 충분히 정보량이 있어 유지.
- **검증** `tests/verify_v41244.py` — 정적 + 로컬 + 라이브: 로컬 **PASS 24 · FAIL 0** · 라이브 **PASS 24 · FAIL 0** (JS 예외 0 · 주요 요청 4xx/5xx 0). 스크린샷 `v41244-live-short-home-cap.png`(1080×1520) · `v41244-live-short-more-cap.png` · `v41244-live-home-buttons.png` · `v41244-live-lotto-buy.png`.
- **버전 4.12.44** — `app.js v4.12.44` · `v480_widgets 4.12.44` · `v483_report 4.12.44` · `sw.js ml-v4.12.44` · HTML/manifest `?v=4.12.44`(에셋 `4.12.42b` 유지) · 워커 변경 없음(v1.10.4 유지).
- **솔직한 한계**: 검증 시각이 장 마감 후라 공매도 데이터는 12.22 거래일 확정치다(장중 라이브는 15:40·20:10 공표 주기 그대로). 버튼 통일 검수는 390px 모바일 홈 기준으로 전수 측정했고(캡처 11개 높이 28·글자크기 동일·헤더 마지막, 더보기 8개 높이 36·직전 요소 아래), PC(≥1024px) 홈의 히트맵 등 별도 컨트롤은 기존 규칙 유지.

## v4.12.43 🌅 소라 장중 검수 알짜 6건 — 국장장전 리포트 정정 · 24H 기준 통일·지연 배지 · 초성 검색 · 원/달러 기준 · 선물 수급 문구 · 신뢰도 3종 (2026-12-23 · 워커 v1.10.4)

![v4.12.43 라이브 — 국장 장전 리포트 정정본: 코스피 5,173.41 -2.21% 전일 마감 12.22 · 코스닥 744.27 -1.97% · 코스피200 야간선물 784.05 -0.18% 야간 마감 06:00](screenshots/v41243-live-report-krpre.png)
![v4.12.43 라이브 — 주식 초성 검색 'ㅅㅅㅈㅈ' → 삼성전자·삼성전자우 2건 · 검색 중 24H 카드 접힘](screenshots/v41243-live-search-chosung.png)
![v4.12.43 라이브 — 24H 카드: 기준 '종가=전일 종가(직전 거래일 종가) 대비' · 삼성전자 +1.28% = (181,190 ÷ 178,900 − 1)](screenshots/v41243-live-24h-fx.png)
![v4.12.43 라이브 — 환율 탭 상단 '원/달러 등락 기준: 전일 종가 1,337.03원 대비 · 출처 CNBC · 기준시각'](screenshots/v41243-live-fx-basis.png)

소라 장중 검수(2026-12-23 14:00~14:07) 알짜 6건을 고치고 **오늘 이미 발행된 국장장전 리포트(08:25)도 교정**했다.

- **① [P0] 국장장전(krpre) 리포트 생성 로직 + 오늘 발행분 교체**
  - **워커**: `rptFutBasis()` 야간선물 마감 판정 `mins < 5*60 → 6*60`(06:00 KST — 티커·`futNightWindow` 와 일치) · 프롬프트 문구 `18:00~다음날 05:00 → 06:00` · **장전 지수 0.00% 평탄 보정** — 개장 전 네이버 지수 시세가 등락 0.00% 로 오면 `/api/index/{KOSPI|KOSDAQ}/price` 직전 거래일 행으로 종가·등락률을 채워 '방향'을 정확히(예: 코스피 -2.21%·코스닥 -1.97%) · **선물 수급 0 금지 가드**(네이버 FUT 0 → KV `fut_hist_v1` 직전 거래일 확정치, KV까지 0이면 `null`로 아예 내보내지 않음).
  - **오늘 08:25 발행분 교정**(KV `daily_report:2026-12-23:pre` · `daily_report:latest:pre` · `daily_report:recent` 직접 패치): 코스피 5,173.41 **-2.21%** · 코스닥 744.27 **-1.97%**(전일 마감 12.22) · 코스피200 야간선물 784.05 -0.18% **야간 마감 06:00 KST** · 선물 수급 `(12/23) 외국인 0억원 보합…` → **`(12/22 확정) 외국인 234억 순매수 · 기관 1,434억 순매도 · 개인 885억 순매수`** · "…에 **거래되고 있습니다**" → "전일(12.22) 정규장에서 …에 **마감했습니다**(전일 종가 12.22 기준)" · `shareText`·`summary[2]` 동일 반영.
- **② [P1] 24H 무기한 등락률 기준 통일 + 지연 배지**
  - **계산 기준 하나로**: 워커 `krOvCloses()` 기준가를 `현재가` → **전일 종가(현재가 − 등락)** 으로. 이제 삼성전자 `(181,190 ÷ 178,900 − 1) = +1.28%`로 라벨과 일치(SK하이닉스 +0.21% · 코스피200 +1.11%).
  - **라벨**: `longClose '전일 종가(직전 거래일 종가) 대비'` · `lgClose '전일 종가'` · `legendTxt '종가=전일 종가(직전 거래일 종가) 대비 · 09시=오늘 09시 · 24h=24시간 전'` (4개국어).
  - **지연 배지**: `ovLagMin()` — 24H 기준시각(`OV.ts`)이 지금보다 **2분 이상** 늦으면 `⏱ N분 지연` 배지(2분 미만 숨김) · `ovPaintLive()` 가 주기 갱신.
- **③ [P1] 주식 초성 검색 복구 + 검색 중 24H 카드 가림**
  - 입력 즉시(디바운스 220ms 전) `stkOvToggle()` → `#stkOvWrap` 접고 `stkPaintView()` 즉시 재렌더 · 낡은 응답 가드(`sig !== krSigOf()` → 덮지 않음) · 초기화도 같은 경로.
  - 라이브 실측: `ㅅㅅㅈㅈ` → **삼성전자·삼성전자우 2건** · 24H 카드 `hidden=true` · 결과 가림 0.
- **④ [P1] 원/달러 홈·환율 화면·상세 기준 통일 + 기준 명칭·기준시각**
  - `v480_widgets.js cnbcQuote()` 가 `previous_day_closing`(1,337.03) 대신 **등락폭 역산(현재가 − 등락)** → app.js 와 같은 전일 종가 기준.
  - 환율 탭 첫 제목 아래 `💱 원/달러 등락 기준: 전일 종가 1,337.03원 대비 · 출처 CNBC · 12/23 16:13 기준` · 상세 시트 `등락 기준` 행.
  - 라이브 확인: 홈 전광판·환율 화면 같은 `state.quotes.usdkrw`(p/c/prev 완전 동일) — 홈 −0.91 vs 환율 +0.35 방향 반대 소멸.
- **⑤ [P1] 선물 수급 장중 '마감' 병존 제거 + 합계(3주체) 안내**
  - `futBadgeHtml()`·`futNoteText()` — `futSessionNow().s === 'day'`(08:45~15:45)면 어떤 인자로 들어와도 **장중 배지·실시간 문구**로 강제('주간장 마감' 표기는 15:45 이후에만).
  - 홈 매매동향 아래 한 줄: `합계 = 개인·외국인·기관 3주체만 더한 값이에요(기타법인·기타 주체 미포함). 그래서 세 주체 합이 0과 정확히 맞지 않을 수 있어요.`(`#trSumNote`)
- **⑥ [P2] 저비용 신뢰도 3종 + 보너스**
  - **VIX**: `vixView()` — 시세 결측 순간에도 `localStorage(ml.vix.last.1)` **직전값 + 기준시각(⏱ 직전값 16:03 기준)** 유지 · '시세 없음' 빈 값 노출 금지.
  - **ETF**: 괴리율 라벨 `괴리율(전일 NAV 12/23 기준)` + 툴팁(장중 iNAV 아님) · 상세 `괴리율 (시세 vs 전일 NAV 12/23 기준)`.
  - **원자재/선물 계약월**: `2027년 1월물` 처럼 **연도+계약월 동시 표기**(i18n `contractMonth` · `cmLabelOf`).
  - **뉴스(보너스)**: 칩 툴팁 `전체 기사 158건(48시간 안·중복 제거)` · `⚡ 속보 = 최근 핵심 속보·시장 주요 뉴스 29건(선별 기준)` · 랭킹 헤더 `이슈 121건 · 기사 280건`(같은 사건을 묶은 이슈 vs 기사 건수). **Cloudflare 절약 폴링 주기는 손대지 않음.**
- **검증** `tests/verify_v41243.py` — 로컬 **PASS 22 · FAIL 0** · 라이브 **PASS 22 · FAIL 0**(JS 예외 0 · 주요 요청 4xx/5xx 0). 스크린샷 `v41243-live-report-krpre.png` · `v41243-live-search-chosung.png` · `v41243-live-24h-fx.png` (+`v41243-live-fx-basis.png`).
- **버전 4.12.43** — `app.js v4.12.43` · `v480_widgets 4.12.43` · `v483_report 4.12.43` · `sw.js ml-v4.12.43b` · HTML/manifest `?v=4.12.43`·`app.js?v=4.12.43b`(에셋 `4.12.42b` 유지) · 워커 **v1.10.4**(`/health` `v:1.10.4, site:4.12.43`) · 커밋 `bf59177`.
- **솔직한 한계**: 검증 시각이 장 마감 후(16:10~16:14 KST)라 14:00 장중 상태 자체는 재현하지 못했다 — 장중 전용 조건(마감 문구 가드·지연 배지)은 로컬에서 `OV.ts`·더미 상태로 검증했고, 국장장전 리포트는 KV 교정본을 라이브에서 직접 확인했다. 전일 종가 기준은 소스(네이버 실시간 전일 종가 ↔ KRX 일별 종가)가 1~2% 어긋나는 날이 있어 **네이버 실시간 직전 거래일 종가(현재가−등락)** 로 통일했다.

## v4.12.42 🎮 통합 모의투자 P0 긴급복구 · 차트 10종 타임프레임·십자가 지정가 · 🎅 홈 AI 산타룩 · 🔧 키잉 알파구멍 수정 (2026-12-23)

- **① P0 — 가짜 `DEMO · 데모 데이터` 폴백 완전 폐지 (`ml_paper_trade.js` v1.4.0)**
  - **실제 원인**: 업비트 공개 API 가 429/오프라인일 때 `loadChartData` 가 `demoCandles()` 가짜 캔들로 떨어졌고, 가짜 캔들 마지막 봉만 실시간 가격(fb 폴백가)으로 바뀌어 **수직 급락 + 가짜 손익(-1,501,021원)** 이 계산됐다. 시세 폴백 `FALLBACK_QUOTE` 도 `real:false` 인 가짜 값이었다.
  - **수정 원칙**: 모의투자에서 가짜 시세/데모 캔들 폴백 **0**. ① 업비트 WS/REST → ② 실패 시 바이낸스 공개 WS/REST × 실시간 환율(`ensureFx`) → ③ 워커 캐시 `/coin/tickers?ex=upbit` (워커에 `/coinall` 은 없어 기존 캐시 엔드포인트 사용) → ④ 끝까지 못 받으면 차트·주문 위에 **`📡 시세 재연결 중…`** 오버레이 + `quoteFresh`(코인 15초) 가드로 **주문·청산·체결·가짜 손익 계산을 잠시 보호**(보유 손익 '시세 재연결 중…'·'-'·총자산은 원금 기준). 3초 재시도 타이머로 복구 시 자동으로 차트를 이어서 불러온다.
  - **보강**: 기기 IP 가 업비트 429 를 받아도 **워커(Cloudflare) 경유 `/proxy?url=…` 업비트 캔들**로 이어 간다(다른 출구 IP). LIVE/재연결 배지는 시세가 들어올 때마다 즉시 갱신(`refreshLiveDOM→updateLiveBadges`).
- **② P0 — 코인 탭 상단 UI 증발 · '증거금 0원' 근본 수정**
  - **실제 원인**(실측 재현): DOM/변수 불일치(v4.12.39 이후)가 아니라 **모달 본문 스크롤 위치가 탭 전환·재열기 때 남아** 레버리지·코인 칩·현재가 헤더·🔍 종목 검색 줄이 화면 위로 밀려 사라진 것(68~132px). 사용자 캡처의 '증거금 0원 · 1배 · 총 0원어치 베팅'은 현금 0(전액 베팅) 상태의 정상 계산이었다.
  - **수정**: `setTab`·`openModal` 에서 `els.body.scrollTop = 0`, 탭 전환 때 칩·현재가 헤더·타임프레임·지표 버튼을 항상 재렌더, `selSymId` 유효성 검사, 현금 0원·1만원 미만 안내 문구. 코인 탭에서도 국장과 똑같이 **레버리지(1×~20× 6단) · 코인 칩 5 · 현재가 헤더 · 🔍 종목 검색 · 타임프레임 10종**이 100% 표시(레버리지는 기존 1×~20× 유지, 계획서의 '1×~100×'는 표기 차이).
- **③ 차트 풀업그레이드 (국장·미장·코인 공통)**
  - **타임프레임 10종**: `1분 | 5분 | 15분 | 1시간 | 2시간 | 4시간 | 일봉 | 주봉 | 월봉 | 년봉` (가로 스크롤 슬림 바, 활성 버튼 자동 스크롤). API 가 직접 주지 않는 봉은 OHLCV 규칙 집계: 2h/4h=1h 집계(4h는 업비트 240m UTC 정렬과 동일), 주/월/년=캘린더 경계(월요일·1일·1월1일 00:00 KST), 업비트 weeks/months·나스닥/네이버 일봉 장기 범위(400/900/1900/3800일)·Yahoo 장기 범위 사용. 고배율 봉은 갱신 주기 완화(20s→월/년 5분, 주 2분, 일 1분). 실측 로드: 코인 1m/5m/15m/1h/4h/1d/1w 200 · 2h 100 · 1mo 112 · 1y 10 / 국장 2h 40 · 4h 20 · 1w 129 · 1mo 63 · 1y 11 / 미장 2h 256 · 4h 286 · 1w 262 · 1mo 120 · 1y 10.
  - **현재가 수평 점선 + Y축 우측 현재가 배지** (캔버스 픽셀 검증: 금색 점선 302px · 배지 색상 픽셀 확인).
  - **터치/드래그 십자가 + 툴팁**(시·고·저·종·등락률·거래량, 118×90 박스) — 기본 보기 모드에선 십자가 우선, 작도 도구(수평선·추세선) 활성 시엔 작도 우선. 손을 떠도 십자가·툴팁·지정가 가격 유지.
  - **십자가 가격 → 지정가 자동 입력**: `지정가` 탭이면 십자가 Y 가격이 종목별 **호가 단위 자동 반올림**(KR 1/10/100/500/1000원 · 코인 1/5/10/50/100/500/1000원 · US $0.01)으로 입력칸에 실시간 반영. `시장가` 탭이면 툴팁 아래 **`[이 가격으로 지정가]`** 원터치 칩 → 지정가 전환 + 가격 입력 + 토스트(`🎯 지정가 탭으로 전환 · … 입력했어요`). *(호가창은 사용자 지시대로 넣지 않음)*
  - **핀치 줌(사용자 추가 제보 15:32)**: 차트 캔버스 `touch-action:none` + 두 손가락 `touchstart/touchmove` `preventDefault`(passive:false) → 브라우저 화면 전체 확대·축소 대신 **차트 캔들 핀치 줌**(손가락 가운데 고정, 24~140봉, `gesturestart` 차단). PC 마우스 휠 줌도 동작 확인.
- **④ 🎅 홈 AI 증시비서 산타룩 교체 + 🔧 가슴·퍼 '껌뻑거림' 근본 수정 (사용자 제보 15:18·15:29·15:30 "둘 다")**
  - **원인 규명(3단계 실측)**: 원본 `luna-v2-raw.mp4` 의 퍼 영역은 정상(가슴 퍼 패치 시간 2차 차분 hf 2.43) — 문제는 **키잉**이었다. `keycore.estimate_bg_field` 의 '순수 배경' 판정이 `gn>60` 이라 **경계의 크로마 스필(gn 67~80)** 을 배경으로 잡았고, 그 픽셀의 스무딩 greenness(gn_s)가 프레임에 따라 **−6.6**(프레임 25) 처럼 0/음수로 무너지면 알파 `(gnB−gn)/(gnB−3)` 가 0.22(알파 56)로 떨어져 **흰 퍼·가슴에 알파 구멍**(1프레임 짝)이 생겼다. 홈 합성에선 그 구멍으로 어두운 배경이 비쳐 '껌뻑'(프레임 25 센터 픽셀 231→58→229), 로또 cutout 에선 같은 프레임 **알파 56 무너짐**(프레임 91·101·105·118·125·140 알파구멍 200~560px).
  - **수정**: `pure = (gn_s>120)&(gn>60)` + `gnB=max(gnB,60)` 안전하한 → 키잉 재실행 → 두 에셋 모두 재생성.
    - 홈: `luna-seamless.mp4` 1,211,418B (sha 74587a13…) · 480×854 · 24fps · 288f/12.0s · H.264 Main · 이음새 MAD **0.661**(인접평균 1.204의 0.55× → JUMP 0%) · PSNR 37.99/37.40dB · 포스터 42,024B. **가슴 박스 1프레임 급락(>90 luma) 0건**(수정 전 7프레임: 25·91·101·105·118·125·140).
    - 로또: `luna-lotto-cutout.mp4` 1,795,675B (sha 92fe60b7…) · 1152×1024 SBS · 286f/11.917s · H.264 High · 이음새 MAD **0.45**(0.57×) · 알파 이음새 0.31 · 과거 깜빡 프레임 알파구멍 소멸(최대 158px, 손 흔들기 구간). 포스터 23,928B.
  - **홈 AI 산타룩**: `luna-seamless.mp4`·`leo-seamless.mp4`·`luna-poster.webp`·`leo-poster.webp` 교체(이전 일반 복장 4종 + 로또 cutout 4종은 `assets/backup_normal/` 백업). 루나↔레오 전환 시 `<video poster>` 도 함께 교체. 레오 산타룩은 기존 유지(변경 없음).
  - **캐시버스팅**: 에셋 URL `?v=4.12.42b` (v480_widgets `ASSET_V`, ml_lotto_game `hostAsset`) · 스크립트 쿼리 `ml_paper_trade.js?v=4.12.42c` · `v480_widgets.js?v=4.12.42c` · `ml_lotto_game.js?v=4.12.42c` · `ml_nickname.js?v=4.12.42b` · `sw.js` SHELL 동일 · **캐시 `ml-v4.12.42`**. (Cloudflare 가 `?v=4.12.42` 를 4시간(max-age=14400) 캐시해서 변경분은 b/c 접미로 우회)
- **⑤ 🎱 로또 말풍선 위치**: `.mll-luna` 가로 배치(row) → '행운을 빌어요' 말풍선이 진행자 버튼 오른쪽·위로 이동해 산타 루나 토끼귀 머리띠를 가리지 않음.
- **⑥ 검증** `tests/verify_v41242.py` — 로컬 **PASS 57 · FAIL 0** · 라이브 **PASS 31 · FAIL 0** (JS 예외 0 · 에셋 4xx/5xx 0). 강제 차단 모의(업비트·바이낸스·워커·WS 모두 차단): `DEMO` 0 · 오버레이 · 가짜 손익 0(총자산 1억) · 주문 차단 · 차단 해제 후 3초 자동 복귀. 핀치 줌 64→38→140봉 · 휠 줌 140→134→140.
- **솔직한 한계**: 샌드박스에서 `api.binance.com` 은 451(지역 차단)·업비트 WS/티커는 간간이 429 라 **바이낸스 폴백 경로는 코드만 두고 실측 불가**(사용자 회선에서 업비트 정상). 국장 4시간봉은 네이버 분봉 한도로 20봉. 워커는 **변경 없음**(v1.10.3 · site 4.12.41 그대로).
- **버전 4.12.42** — `ml_paper_trade.js` v1.4.0 · `app.js v4.12.42` · `v480_widgets 4.12.42`(+ASSET_V 4.12.42b · aiHeroSeamless poster) · `ml_lotto_game.js`(hostAsset ?v=4.12.42b · 말풍선 row) · `v483_report 4.12.42` · `sw.js ml-v4.12.42` · HTML/manifest `?v=4.12.42(b/c)` · 에셋 4종 재생성 · README.

## v4.12.41 🔥 네이버 테마 264개 · 카테고리 7분류 · 편입 사유 (2026-12-23 · 워커 v1.10.3)

- **브리프**: `🔍 네이버 테마 260+ 0원 무료 API 실측 조사` 리포트의 확정 API·카테고리 분류(`themes_by_category.json`)를 그대로 사용 — 0원 · 무료 공개 JSON · **KV 쓰기 0**.
- **대원칙**: ① 기존 **업종 78개는 그대로 유지**(합치거나 없애지 않음) ② 테마 간 **종목 중복 허용**(두산에너빌리티가 원전·전력설비 등 여러 테마에 모두 등장) ③ **자동 확장**(네이버 실시간 목록을 그대로 읽어 새 테마 자동 포함, 매핑에 없는 신설 코드는 `산업·소재`로 편입).
- **① 워커 `v1.10.3` — 신규 라우트 2개 (KV 쓰기 0 · Edge Cache)**
  - `GET /themes/kr` — `stock.naver.com/api/stockSecurity/rankings/v2/domestic/themes` **cursor 루프(size=100)** 로 264개 무중복·무누락 전부 수집(실측 3요청) · 시총가중 등락률·거래대금·상승/보합/하락 수·주도주 2개(`topByChangeRate`) · 카테고리 7분류(51/23/21/29/9/36/95) + 인기 20 코드 매핑 · 실측 응답 **200 · total 264 · src naver**(CF 경유 정상) · gzip ~18KB
  - `GET /themes/kr/{no}` — `m.stock.naver.com/api/stocks/theme/{no}?pageSize=100` **전 페이지 루프**(147종목 `27 자동차부품` 등 100종목 초과 3개 테마는 2요청) · 구성 종목 전체(현재가·등락률·거래대금·시총·시장) + **`themeItemInfoMap` 편입 사유 매핑** · 테마 설명(`themeDescription`) · 없는 테마는 404 `ok:false`
  - **캐시 TTL**: 장중 목록 60s / 상세 120s · 마감(15:35~)·개장 전 600s · 주말 6h — `caches.default` + isolate 메모리, 실패 시 Edge stale 폴백(`themes_kr_list_bak_v1`·`themes_kr_item_bak_v1_{no}`) · **KV 쓰기 0** · `/health` `v 1.10.3 · site 4.12.41`
- **② 홈 🏭 섹터별 강도 카드 — `[🏭 업종 78 | 🔥 테마 (264)]` 전환 탭 (업종 78개 그대로)**
  - **카테고리 칩 바(가로 스크롤)**: `⭐ 인기 20` / `AI·반도체` / `에너지·원전` / `2차전지·자동차` / `바이오·헬스` / `방산·우주·로봇` / `금융·정책` / `산업·소재` / `전체 264` (4개국어)
  - **실시간 검색**: 테마명 부분일치(공백 무시 — `유리기판`→`유리 기판`) · 별칭(`원전`→원자력·핵융합) · **초성**(`ㅇㅈㄹ`→원자력발전) · `HBM` 등 · 검색 중엔 칩 비활성 + `'원전' 검색 결과 3개` 문구
  - **정렬 토글** `등락률순 | 거래대금순` · **테마 행** = 순번·테마명·상승/하락 수·등락률·거래대금·**주도주 2개**(주도주 칩 탭 → 종목 상세)
  - 카드 상위 20행 + **`전체 264개 테마 보기 →`** → 테마 전체 모달(같은 칩·검색·정렬로 전체 264행, `⭐ 인기 20` 20행·`AI·반도체` 51행)
  - 기준 시각·출처 각주(`네이버 금융 테마 · 시총가중 등락률 · 14:11 기준`) · 테마 등락률은 **stock.naver 시총가중** 하나로 통일 · 클라 캐시 목록 60초 / 상세 120초
- **③ 테마 행 클릭 → 관련주 전체 모달 (기존 섹터 관련주 모달과 통일 다크/골드)**
  - 헤더: 테마명 · 등락률(목록 값과 일치) · 거래대금 · 테마 설명 2줄 · `등락률순 | 거래대금순` 토글 · `N종목 · 상승 x · 하락 y`
  - 행: 순번 · 종목명·코드·시장 · **현재가(골드) · 등락률 · 거래대금** · **짧은 편입 사유 1~2줄 말줄임**(`themeItemInfoMap`) — 행 탭 → 종목 상세 차트 시트
  - 정렬은 받아 온 목록을 클라이언트에서 즉시 토글(추가 호출 0) · 상세는 클릭 시 **온디맨드**(128KB급 1~2요청, 120초 캐시)
- **④ 🎅 크리스마스 산타룩 로또 MC (루나·레오) 에셋 교체 (사용자 추가 지시 14:13 · "산타 적용해줘")**
  - `work_santa_mc/`의 산타룩 누끼(1152×1024 SBS 컬러+알파 · 핑퐁 무한루프 286프레임 · 576×1024 RGBA 포스터) 4종을 `assets/luna-lotto-cutout.mp4`·`leo-lotto-cutout.mp4`·`luna-lotto-cutout-poster.webp`·`leo-lotto-cutout-poster.webp`로 교체
  - **일반 복장 4종은 `assets/backup_normal/`에 백업**(크리스마스 이후 복원용 · 일반 루나 1.43MB / 산타 루나 2.10MB · 레오 1.49MB → 1.87MB)
  - **캐시버스팅**: `ml_lotto_game.js` `hostAsset()` → `assets/{파일}?v=4.12.41` · `index.html` `ml_lotto_game.js?v=4.12.41b` · `sw.js` `ml-v4.12.41` SHELL 에셋 4종 `?v=4.12.41`(+`./ml_lotto_game.js?v=4.12.41b`) → 기존에 캐시된 일반 복장 영상이 남지 않고 즉시 산타룩
  - 검수 실측: 라이브 로또 모달 `#mllLunaVid` `currentSrc = https://marketlive.kr/assets/luna-lotto-cutout.mp4?v=4.12.41` · readyState 4 · 캔버스 합성 정상 · `v41241-live-lotto-santa.png`
- **⑤ 🖥️ PC 상단 탭 이름 통일 — `개미놀이터` → `모의투자 · 개미놀이터` (사용자 추가 지시 14:15)**
  - `index.html` `#pcNav [data-nav=extra]`: 넓은 PC(≥1200px)에선 **1줄 `모의투자 · 개미놀이터`**(1280×800 버튼 167×38px), 좁은 PC(1024~1199px)에선 모바일처럼 **2줄 중앙 정렬**(`모의투자`/`개미놀이터`) 폴백 — 줄바꿈·높이 어긋남 0px(버튼 6개 모두 top 10 · 38px, 머리글 58px, 가로 넘침 0), 1024px 실측 2줄 중앙 정렬 확인
  - `i18n-data.js` 4개국어 `모의투자 · 개미놀이터` → `Paper trading · Playground` / `模拟投资 · 散户游乐场` / `模擬投資・個人投資家の広場` · JSON-LD 사이트 내비 이름도 갱신 · `v41241-live-pc-nav.png`
- **⑥ 📷 캡처 버튼 누락분 보강 (사용자 지시 14:22 · 14:24 "공매도는 왜 캡쳐안되냐" · 14:29)**
  - 누락 6곳에 기존 다크/골드 통일 **1080px 공유 카드(marketlive.kr 푸터)** + 📷 캡처 버튼 추가 · 이미 있던 곳(업종·테마 캡처, 전체 섹터 모달, 홈 미니 캡처 등)은 유지
  - `app.js` 새 캡처 카드 4종: `capShortHomeImage`(홈 📉 공매도 TOP 5 · `[data-minicap="short"]`) · `capShortTabImage`(시장 공매도 상위 30 · `[data-trcap="shortTab"]`) · `capFlowTabImage`(수급주체별 상위 · `[data-trcap="flowTab"]`) · `capStockShortImage`(종목 상세 📉 공매도 현황 · `[data-trcap="stockShort"]`, 10일 막대+5일 표) · 공용 위임 `bindTrCapBtns()`
  - `v480_widgets.js` 새 카드 2종: `themeListCardCanvas`(🔥 테마 목록 — 테마 모드에서 숨겨 뒀던 `#ssCapBtn` 유지·연결) · `stocksCardCanvas`(🔥 테마 관련주 = **편입 사유 1줄** 포함 / 🏭 섹터 관련주) → `openThemeStocks` 헤더 `w480-thx-cap` · `openSectorStocks` 헤더 `w480-ssx-cap`
  - 말줄임은 `capEllipsis`(고정 크기 + `…`)로 처리해 편입 사유가 거래대금과 겹치지 않음 · 검수 실측: 6곳 모두 클릭 → `#capModal` + `data:image/png`(1050/1080px) · JS 예외 0
- **⑦ 📉 공매도 상위 30 게이지 절대 스케일 · 3단 색 · 정렬 3종 (사용자 지시 14:29)**
  - 게이지 바 = `width: Math.min(100, Math.max(0, rlim))%` **총 거래량 대비 절대 스케일** (예: 한미반도체 29.6% → 막대 29.6% · 나머지 어두운 트랙) — 최대값 기준 상대 스케일 착시 제거
  - 색: `<10%` 연한 블루(`#6cc4ff`) · `10~20%` 골드(`#f5c451`) · `20%↑` 빨강(`#ff5d6c`) — 막대·비중 숫자 동일 색 · 범례 `10% 미만 / 10~20% / 20%↑ · 막대 = 총 거래량 대비 공매도 비중(0~100%)` · 막대 aria-label
  - 정렬 3종 **대금순(기본) · 비중순 · 거래량순** — `SHORT.sort = 'amt'` 기본 · `shortSortedRows()` 3종 · 홈 카드도 같은 정렬 반영(날짜 옆 `· 대금순`) · 캡처 카드 `capShortTabImage`도 절대 스케일·3단 색·정렬 라벨
- **⑧ ⛶ 전체화면 토글 — 테마 관련주 전체 모달 · 섹터 관련주 전체 모달 (사용자 지시 14:23)**
  - `modalFsToggle()` 슬림 헤더 버튼 `w480-fsbtn` (PC 561px↑ 노출 · 모바일은 이미 전체 높이라 숨김) · `.w480-rk100-wrap.fs .w480-modal` = 100vw×100dvh (1280×800 실측 mx/my 0 · 넘침 0) · `aria-pressed` + 아이콘 full↔close
  - 뒤로가기 규칙 유지: `closeTopOverlay()` — 전체화면이면 먼저 해제(1번) → 다시 뒤로가기면 닫힘(2번) · 종목 상세(PC 1080×92dvh 2단)·홈 카드·설정 등 불필요한 곳엔 넣지 않음
- **버전 4.12.41** — `app.js v4.12.41`(+공매도 캡처 4종·게이지 절대 스케일·정렬 3종) · `v480_widgets 4.12.41`(+테마/섹터 캡처 카드·⛶ 전체화면·공지 4개국어) · `v480_widgets.css` · `v483_report 4.12.41` · `ml_lotto_game.js`(`?v=4.12.41b` · 산타룩 에셋 `?v=4.12.41`) · `i18n-data.js` · `styles.css` · 워커 **v1.10.3** · `sw ml-v4.12.41`(+`./ml_nickname.js?v=4.12.41b`) · HTML/manifest `?v=4.12.41` · README. **검수** `tests/verify_v41241.py` — 로컬 **PASS 88 · FAIL 0** · 라이브 **PASS 92 · FAIL 0**

## v4.12.40 📉 공매도 3단 풀세트 · 🔥 수급주체별 상위 · 📐 추정 평단 (2026-12-23 · 워커 v1.10.2)

- **브리프**: `🔍 수급비중·평단선·공매도 0원 무료 API 실측 조사` 리포트의 검증된 KIS/Naver 엔드포인트만 사용(0원 · KV 쓰기 0 · 워커 Edge Cache 장중 120s / 마감 600s).
- **① 워커 `v1.10.2` — 신규 라우트 3개 + `/kis/trend/stock` 금액 필드 (신규 업스트림 호출 0)**
  - `GET /short/top?mkt=kospi|kosdaq|kr` — KIS **`FHPST04820000`** 공매도 상위종목(당일 1일 · 최대 30) · 실측 코스피 1위 한온시스템 23.1만주 8.43% 8.5억 · 코스닥 1위 우리기술 · 비중(`ssts_vol_rlim`)은 % 단위 확인
  - `GET /short/stock?code=005930&days=10` — KIS **`FHPST04830000`** 공매도 일별추이 · 최신 12.22 173,674주 1.23% 311.7억(평단 179,486원) · **오늘(진행 중) 0행은 제외하고 `todayPending:true`** ("오늘 공매도는 장 마감 후 발표" 안내)
  - `GET /supply/top?who=foreign|org&market=ALL&period=DAY|WEEK|MONTH` — 네이버 **`trendForeignOrg`** · ST(주식)만 · **>100% 원천 이상치 제외**(`dropped` 카운트) · 비중 내림차순 30 · 실측 외국인 1주 1위 감성코퍼레이션 73.5%(-98억, 이상치 1건 제외) · 기관 DAY 1위 LG생활건강 50.2%
  - **장중 동작 실측**: 외국인 DAY 는 장중에 `estimated:true`·`accTradeAmount:0`·`dailyTradeVolume=|순매수|` 로 와 비중(100%)이 무의미 → 워커가 **`estimated` 플래그 + `sharePct:null`** 로 내려 주고 앱은 `장중 추정 · 순매수 수량 기준`으로 표시. 기관 DAY·WEEK·MONTH 는 확정치(비중%·금액)
  - `/kis/trend/stock` 응답 `rows[]` 에 **금액·매수/매도 필드 추가**: `pa/fa/oa`(순매수 대금 억원, 백만원÷100) · `pb/fb/ob`(매수량) · `ps/fs/os`(매도량) · `pba/fba/oba`(매수대금 억) · `psa/fsa/osa`(매도대금) · `tv/ta`(거래량·거래대금) — **같은 FHPTJ04160001 응답에 이미 있던 101필드 중 버려지던 것** · 검산 005930 12.22 개인 매수평단 180,168원(리서치 180,169) · 개인 +3,418.8억 / 외국인 -4,377.6억 / 기관 +494억
  - 실패 시 직전 성공본 Edge 폴백(`short_top_stale_*`·`short_stock_stale_*`·`supply_top_stale_*`) · **KV 쓰기 0** · `/health` `v 1.10.2 · site 4.12.40`
- **② 홈 — 점프 칩 `📉 공매도` + 요약 카드 `📉 공매도 상위 TOP 5`**
  - 슬림 점프 칩 바 12개(수급 옆 `📉 공매도` · IntersectionObserver 골드 활성) · 카드 헤더 `12.22 종가 기준` · **`코스피 | 코스닥` 토글**(홈 카드와 시장 탭 공유) · 행 = 순번·종목명·시장배지·코드·`공매도 23.1만주 · 8.5억` / 우측 **비중 8.43%**(골드) + 등락률 · 행 탭 → `openKrx` 상세 시트 · **`더보기 ›` → 시장 탭 공매도 상위 30**
  - PC(≥1024) 홈 12칸 그리드에 `#hShortSec` 좌측 8칸(row5) 배치(아래 블록 row 한 줄씩 내림)
- **③ 시장 탭 — 신규 탭 2개(📉 공매도 · 🔥 수급상위)**
  - `📉 공매도 상위 30` — `코스피 | 코스닥` · `거래량순 | 비중순` · 비중 가로 막대 · 행 `공매도 23.1만주 · 8.5억 · 거래량 274.5만주` · 비중%·등락률·현재가 · 행 탭 → 상세 시트 · 각주에 **잔고·과열종목은 KRX 개통(12.25) 후 추가 예정**
  - `🔥 수급주체별 상위` — `외국인 | 기관` · `오늘 | 1주 | 1개월` · 기준일 라벨(`12.23 장중 추정` / `12.22 마감 기준` / `12.16~12.22 마감 기준`) 를 헤더에 명시 · 확정치는 **비중% + 금액(억) + 비중 막대**, 장중 추정은 순매수 수량 기준 배지
- **④ 종목 상세(국장) — `📉 공매도 현황` 카드 + 수급 고도화**
  - `📉 공매도 현황`: 최근일 **공매도 거래량·비중·대금**(평단) 3칸 + **최근 10거래일 공매도 비중 미니 막대**(30% 이상 빨강 = '공매도 거래 집중' 배지, 과열 지정 아님) + 5거래일 표 + `잔고(T+2)·과열종목은 KRX 개통(12.25) 후 추가 예정` 안내
  - **수급 큰 숫자 3칸** 수량 옆 **금액(억)** 병기(`+20.1만주 / +152억`) · 최근 5일 합계 칩에도 금액
  - **차트 모드 4종** `누적 추세 · 일별 막대 · 금액(억) · 평단` — 금액 모드는 **누적 순매수 금액 선그래프**(억원 축), 평단 모드는 **주체별 누적 매수 평단선(3색) + 현재가 점선**
  - **📐 추정 평단 표**: 주체별 **당일 평단**(최신 거래일 매수 VWAP) · **누적 평단**(보기 기간 Σ매수대금÷Σ매수수량) · **현재가 대비 괴리율(%)** — `추정 = 매수대금 ÷ 매수수량` 기준 명시
  - **🤝 쌍끌이 순매수 / ⚠ 쌍끌이 순매도 N일** 배지(최신일부터 외인·기관 동반 연속) · 일별 표 셀 2줄(수량+금액)
  - 실측 007660(이수페타시스) 12.22: 개인 +20.1만주 +152억 · 외국인 -13.7만주 -104억 · 기관 -6.5만주 -49.2억 → **⚠ 쌍끌이 순매도 1일** · 공매도 7.9만주 15.0% 59.5억
- **버전 4.12.40** — `app.js v4.12.40` · `v480_widgets 4.12.40`(+공지 4개국어) · `v483_report 4.12.40` · 워커 **v1.10.2** · `sw ml-v4.12.40`(+`./ml_nickname.js?v=4.12.40b`) · HTML/manifest `?v=4.12.40` · README. **검수** `tests/verify_v41240.py` — 로컬 **PASS 55 · FAIL 0** · 라이브 **PASS 58 · FAIL 0**

## v4.12.39 🎮 모의투자 '🔍 종목 검색' 버튼 우측 배치 (2026-12-23)

- **지시**: "종목검색 버튼을 한칸내리지? 전종목검색 말고 종목검색 선택된종목이랑현재가 오른쪽에 자리 남네"
- **① '🔍 종목 검색' 버튼을 선택 종목·현재가 카드 오른쪽으로 (`ml_paper_trade.js` v1.3.1 · 워커 v1.10.1 무변경)**
  - 인기 대표 칩 바 오른쪽에 붙어 있던 `🔍 전 종목 검색` 버튼 제거(`.mlp-symrow` 폐지) → **칩 바가 가로 100%(366px)** 사용
  - 바로 아래 **선택 종목·현재가 카드(`.mlp-quote`)** 를 `display:flex; align-items:center; justify-content:space-between` 으로: **좌측 `.mlp-q-main` 종목정보 / 우측 `🔍 종목 검색` 버튼** — 세로 중앙 정렬(centerDiff 0px) · gap 8px · 우측 여백 11px · 다크/골드 톤 · `white-space:nowrap` · 높이 32×폭 79px
  - 문구 `전 종목 검색` → **`종목 검색`** · 검색 오버레이 제목도 **`🔍 종목 검색`** · 입력 `aria-label="종목 검색"`
  - **주식(국장·미장) · 코인 탭 공통** — 버튼을 `renderStockQuoteHeader`/`renderCoinQuoteHeader` 의 innerHTML 에 포함(클릭 이벤트는 기존 모달 위임 그대로)
  - **모바일 390×844 방어**: `.mlp-q-main{flex:1 1 auto;min-width:0;overflow:hidden}` · 종목명 `.mlp-q-nm` 말줄임(37자 ETN `하나 Solactive 2X US Tech Top 10 ETN(H)`도 버튼을 밀지 않음) · `.mlp-q-px{min-width:0;overflow:hidden}` · 모달/본문 가로 넘침 0
- **버전 4.12.39** — `app.js v4.12.39` · `v480_widgets 4.12.39`(+공지 4개국어) · `v483_report 4.12.39` · `ml_paper_trade v1.3.1` · 워커 v1.10.1 **무변경** · `sw ml-v4.12.39`(+`./ml_nickname.js?v=4.12.39b`) · HTML/manifest `?v=4.12.39` · README. **검수** `tests/verify_v41239.py` — 로컬 **PASS 28 · FAIL 0** · 라이브 **PASS 31 · FAIL 0**

## v4.12.38 💸 Worker 폴링 다이어트 · 🏷️ 전역 닉네임 · 🎮 전 종목 검색 · 🏭 섹터 관련주 (2026-12-23)

- **① 💸 0원 Worker 폴링 다이어트 (`app.js` · `v480_widgets.js` · `v483_report.js` · 워커 v1.10.1) — 실브라우저 PC 홈 65초 실측 99.7건/분 → **41.5건/분** (−58% · 65초 108건 → 45건 · PC Chrome 1440×900 홈 · 장중)**
  - **국장 시세**: `loadKisAll` 5종 개별 호출 → **나머지 1회 배치**(`Promise.allSettled([loadKisFutures(rest)])`) · `fastTick` KIS **30초 안전망**(장중 8종 전체를 5초마다 1요청) · `loadKisAll` 안전망 30초
  - **폴링 간격**: `nstk`·`nidx`·`inv`·CNBC 5→10초(CNBC 상세 시트 열림 시 5초) · 코인 WS 불건강 시 REST 15초+ · `coinall` 30초 · `nxt` 60초(폐장 180초) · `ov` 60초(OKX WS 건강 시 120초) · spark 120→300초 · `queueKrSpark` 14→8종 · 경제 캘린더 30→60초 · **매매동향 25→60초 + 홈 `#hTrendSec` 뷰포트 안일 때만**
  - **탭·가시성**: 개미놀이터 플라자·기도 25초 폴링 **`extraTabOn()`(개미놀이터 탭 활성 시만)**, fun 위젯·투표 위젯 타이머 `document.hidden` 체크 · `abortedFetch` `cache:'no-store'`→`'default'` · 리포트 `loadAuto` **55초 스로틀** + `visibilitychange` 중복 차단
  - **워커 `cache-control` 누락 7곳 보완** — `/kis/future`·`/kis/price`·`/kis/kospi200f`·`/kis/hkfront` `public, max-age=2` · `/kis/overseas` `max-age=5` · `/dram/chart` `max-age=300`(이력 없음 30) · `/kis/trend/debug` `no-store` → **유료 플랜 0원 유지**
  - 정적 파일 no-script 라우트에 `marketlive.kr/ml_nickname.js*` 추가(루트 새 파일이 워커를 탐하지 않게 · 라우트 42개)
- **② 🏷️ 전역 닉네임 `ml_nickname.js` 정식 연동 (수정 0 · `?v=4.12.38b` · sw SHELL 등재)**
  - `index.html` 로드 + 설정 탭(`#view-tools .tools`) **언어 카드 바로 뒤 닉네임 카드**(저장/🎲 랜덤 · 사칭·욕설 차단 · 기본 `익명개미XXXX`) — 카드 폭 366px 기존 카드와 일치
  - **① 3D 월드**: 아바타 머리 위 이름표 7곳 전부(`setNick` 확장) · 채팅 `netMe()` 그대로 전역 닉네임 사용 · 변경 즉시 이름표·태그 갱신
  - **② 3D 예배당·법당 기도 작성자**: 수동 입력칸·주사위 제거 → **`닉네임 <전역닉> [변경]`** (`MLNick.openModal`) · `ml:nick-changed` 로 즉시 반영 · **3D 전체화면 하단 독에 `🕯️ 기도` 버튼** 추가(전체화면 안에서 가려져 있던 기도 작성칸을 시트로 열고, 올리면 자동 닫힘)
  - **③ 모의투자 성적표 공유 카드**: 헤더 부제 `{닉네임}의 1억 모의투자 성적표`(fitFont 자동 축소)
  - **④ 로또/명언 공유 카드**: 로또 캔버스 헤더 오른쪽 날짜 아래 `by 닉네임`·공유 문구 끝 `· by 닉네임` / 명언 캔버스 푸터 중앙 `by 닉네임`·문구 끝 `· by 닉네임`
- **③ 🎮 통합 모의투자 전 종목 검색 매매 (`ml_paper_trade.js` v1.3.0)**
  - 인기 대표 칩 바 옆 고정 **`🔍 전 종목 검색`** 버튼(국장·코인) → 오버레이에 **`🇰🇷 국장 | 🇺🇸 미장 | 🪙 코인`** 3탭 · 실시간 검색 · 종목 탭 → 바로 그 종목 시세·차트·지정가/시장가 매매
  - **국장**: `data/krx.json` **4,345종** — 종목명·6자리 코드·**초성(`ㅅㅅㅈㅈ` → 삼성전자)** 실시간(90ms) 검색 → 비고정 종목도 네이버 실시간 폴링·네이버 차트로 바로 매매
  - **코인**: 업비트 원화마켓 **307종**(`/coin/tickers?ex=upbit` 20초 캐시·거래대금순) → 선택 즉시 **업비트 공개 WS(`wss://api.upbit.com/websocket/v1`)** 로 동적 구독(비고정 코인은 바이낸스 건너뜀) → 실시간 틱 매매
  - **미장**: Yahoo 검색(`v1/finance/search` · 320ms 디바운스 · 5분 캐시) → 선택 즉시 CNBC/Yahoo 차트 시세(`v8/finance/chart`)·$ 시세 · 원화 환산·매매
  - 검색 종목은 동적 레지스트리(`ml.paper.syms.v1`)에 저장 → **새로고침 후에도 보유·미체결·차트 유지**(보유 칩 바 가로 버전 3/3 · 종합 1줄 요약 보존)
- **④ 🏭 섹터별 강도 → 관련주 전체 모달 (워커 v1.10.1 `GET /sectors/stocks?mkt=kr|us&code=`)**
  - 홈 `섹터별 강도`(국장 78업종·미장 138섹터)에서 **아무 섹터 행이나 탭**(리더 펼침 제거) → 다크/골드 모달에 **관련주 전체**(예: 기계 105종목 · US 에너지 86종목)
  - **`등락률순 | 거래대금순`** 세그먼트 즉시 로컬 재정렬(추가 호출 0) · 각 종목: 순번 · 이름 · 코드/시장 · 현재가·등락률 · 거래대금 · **탭 → 해당 종목 상세 차트 시트**
  - 데이터: 국장 네이버 업종 종목 API(100개×최대 5p) / 미장 stock.naver 섹터 items(100개 커서, 실패 시 20개×8p) · **Edge Cache**(국장 장중 60초·장외 300초 / 미장 120초 등)·KV 0·실패 시 직전 성공본 → **0원 추가 비용** · 전체 섹터 모달에서도 동일 동작
- **⑤ ⛶ 전체화면 모드 · 📷 차트 캡처 (추가 지시 반영 · `ml_paper_trade.js` 헤더 슬림 버튼 2개, ✕ 왼쪽 · 다크/골드)**
  - **⛶ 전체화면**: 누르면 모달이 **`100vw × 100dvh`**(`border-radius:0` · 여백 0 · 스크롤 잠금)로 펼쳐져 차트·보유 바·주문 패널을 MTS처럼 넓게 본다. 다시 누르기 · `Escape` · 뒤로가기(`popstate` → `app.js closeTopOverlay` 가 `MLPaperTrade.isFs()` 를 먼저 소비) 모두 **전체화면만 끄고 일반 모달로 복귀**(모달 닫힘 X)
  - **📷 캡처**: 주식/코인 차트 탭에서 누르면 **현재 화면(종목명 · 현재가 · 캔들/MA5·MA20/거래량 차트 · 이 종목 보유 손익 · 내 계좌 요약 · `{닉네임}의 모의투자 차트 캡처` · marketlive.kr 푸터)를 1080×1350 PNG 공유 카드**로 즉시 생성해 미리보기·저장(`marketlive-paper-chart-YYYYMMDD-HHMM.png`). `내 계좌` 탭에서 누르면 기존 성적표 공유 카드 실행
- **버전 4.12.38** — `app.js v4.12.38` · `v480_widgets 4.12.38` · `v483_report 4.12.38` · `ml_paper_trade v1.3.0` · 워커 `v1.10.1` · `sw ml-v4.12.38`(+`./ml_nickname.js?v=4.12.38b`) · HTML/manifest `?v=4.12.38` · 공지 4개국어 · README. **검수** `tests/verify_v41238.py` — 로컬 **PASS 85 · FAIL 0** · 라이브 **PASS 89 · FAIL 0** · 폴링 전/후 `screenshots/v41238-poll-{before,after}.json` · *라이브 검수 환경 공용 IP 에서 업비트 공개 API 429 — 코인 전종목 선택·시세·폴백(1.5초 폴링/데모+2.5초 자동 재시도)은 라이브 PASS, 실제 업비트 WS 틱·업비트 캔들은 로컬 PASS*

## v4.12.37 🎨 홈·개미놀이터 카드 간격·테두리·모서리 전면 통일 · 📌 보유 칩 바 가로 버전 (2026-12-23)

- **① 🎨 전 화면 통일 디자인 토큰 (`styles.css` `:root`)** — `--ml-gap:12px` · `--ml-radius:16px`(서브 12px) · `--ml-pad:14px` · `--ml-card-bg:#111827` · `--ml-border:1px solid rgba(255,255,255,.08)` · `--ml-divider:1px solid rgba(255,255,255,.06)` · `--ml-border-gold:1px solid rgba(232,180,62,.55)` (라이트 테마 보정 포함).
  - **세로 간격 12px 완전 동일** — 홈 최상위 블록 15곳(리포트 배너→AI→전광판→24H→글로벌마켓→시장심리→매매동향→관심→일정→속보→안내줄→날씨→김프→랭킹→섹터→푸터)과 개미놀이터 6곳(허브→미니게임→브레이크→사주→공유→푸터) 실측 모두 12px. `.hm-sec` 16→12 · `.v480-slot` flex gap 12 · `.tools` gap 12.
  - **테두리 중화** — 홈의 파란/골드 테두리(리포트 배너 · 24H 카드 · 단톡방 공유 버튼 · 점프 칩)를 은은한 1px `rgba(255,255,255,.08)` 로 통일. 골드 포인트는 **통합 모의투자 hero · 트레이딩룸(대표) · 선택된 탭/칩(`.trm.on`·`.hj-chip.on`·세그먼트)** 에만 남김. 목록 구분선은 `1px rgba(255,255,255,.06)`.
  - **모서리·여백** — 최상위 카드 16px · 내부 타일(`.qc`·`.sg-item`·3D 버튼·미니게임 타일) 12px · 카드 안쪽 14px 통일(24H 카드·목록행도 좌우 14px · `.trt`/`.trm`/`.hlist`/`.site-foot`/`.card`/`.sharecard` 토큰 적용).
- **② 🎡 개미놀이터 정리** — 카드 제목 `🎮 🎮 통합 모의투자 · 3D 입장` 중복 이모지 제거(헤더 아이콘 1개만, `hubTitle` 4개국어), 미니게임 2장 제목(2줄 높이 고정 `min-height:2.5em`)·부제(2줄 `min-height:2.6em`, 말줄임 0) 나란히 정렬 · 부제 `포켓몬 TCG 3등급 · 하루 1회 무료 뽑기`, 뇌동매매 브레이크 4상황 버튼의 4색 테두리 제거 → 토큰, 방어 박스·사주 입력칸 테두리 토큰.
- **③ 📌 통합 모의투자 보유 칩 바 가로 버전 (`ml_paper_trade.js` v1.2.0)** — 위 줄은 버튼 박스가 아닌 **종합 1줄 요약** `총 평가손익 +N원 (+N.NN%)`(실시간 틱 · 수익 빨강/손실 파랑) + 오른쪽 **`N종목 · 내 계좌 ›`**(골드 텍스트 · SVG 화살표 · 탭하면 📊 내 계좌) · 아래 `1px solid rgba(255,255,255,.06)` 구분선 · **2줄 컴팩트 가로 스크롤 칩**(`[현물 / 롱 3×]` 배지 + 종목명 / `+N% +N원` 동시 실시간) · `border-radius:11px` · `width:max-content` · 현재 종목만 골드 테두리 `#e8b43e` · 칩 탭 → 해당 탭·종목 차트 즉시 이동 · 보유 0건은 기존 1줄 안내 · 끝까지 스크롤 시 마지막 칩 오른쪽 테두리 잘림 0%.
- **버전 4.12.37** — app.js `v4.12.37` · v480_widgets 4.12.37 · v483_report 4.12.37 · sw `ml-v4.12.37` · HTML/manifest `?v=4.12.37` · 공지 4개국어 1줄. **검수** `tests/verify_v41237.py` 로컬 PASS 47 · FAIL 0 · 라이브 PASS 85 · FAIL 0(홈 간격 15곳·개미놀이터 6곳 12px 실측 · 카드 토큰 · 중복 이모지 · 미니게임 정렬 · 보유 칩 바 12건) · `tests/verify_paper_trade.py` 재검수 PASS 63 · FAIL 0(보유 칩 바 v1.2.0 4건 갱신). 라이브 스크린샷 `screenshots/v41237-live-home-full.png` · `v41237-live-home-top.png` · `v41237-live-arcade-hub.png` · `v41237-live-paper-holdbar.png`.

## v4.12.36 📌 고정 보유종목 칩 바 · 🎯 시장가/지정가 주문 · ⏳ 미체결 주문 · 🕯️ 개미놀이터 기도매매 전광판 카드 제거 (2026-12-23)

- **① 📌 고정 `내 보유 종목` 미니 칩 바 (`ml_paper_trade.js` v1.1.0)** — 탭 바로 아래 슬림 1줄(`.mlp-hbar` · 32px · `overflow-x:auto` · `-webkit-overflow-scrolling:touch` · 스크롤바 숨김). 보유 0건이면 `보유 종목 없음 · 아래에서 첫 주문을 넣어보세요`, 1건 이상이면 종목별 콤팩트 칩 `[현물] 삼성전자 +2.4%` / `[롱 5×] 비트코인 …`(수익 빨강 · 손실 파랑 · 현재 보고 있는 종목은 골드 테두리). 주식 폴링·코인 WS 틱마다 수익률을 실시간 갱신하고, 칩을 한 번 누르면 해당 탭·종목 차트로 즉시 이동한다.
- **② 🎯 `시장가 | 지정가` 주문** — 주식/코인 주문 패널에 슬림 세그먼트 토글(기본 시장가 = 기존 즉시 체결 100% 유지). 지정가를 고르면 가격 입력창 + `-1%` · `현재가` · `+1%` 퀵 버튼(현재가 자동 채움)과 한 줄 요약 `지정가 N원에 N원어치 주문 대기 · 도달 시 자동 체결`.
  - `localStorage["ml.paper.v1"]` 에 `pending: []` 영구 저장(기존 계좌 데이터와 호환 — 없으면 `[]`).
  - 매수·롱은 주문 금액/증거금을 접수 시 **예약 차감**(매도는 보유 수량·매입 분리 예약) → 취소하면 100% 즉시 환불·환원.
  - 실시간 틱·폴링마다 자동 체결: 매수/롱 `현재가 ≤ 지정가` · 매도/숏 `현재가 ≥ 지정가` → `🎯 지정가 체결! 삼성전자 180,000원` 토스트 + 거래 내역(`limit:true` · `@ 지정가 지정`) + 보유 포지션 반영. 추정예탁자산은 예약분 포함 유지.
- **③ ⏳ 미체결 주문** — 주문 패널 아래 컴팩트 목록(`#mlpStockPend`/`#mlpCoinPend`) + 📊 내 계좌 탭 `미체결 주문` 섹션(`#mlpPendList`) · 각 행 `취소` 버튼(즉시 환불). 무료 리필 시 함께 초기화.
- **④ 🕯️ 개미놀이터 기도매매 전광판 카드 제거 (사용자 지시)** — 3D 메타버스(예배당·법당 등)와 중복되는 `기도매매 전광판` 카드 UI만 개미놀이터 목록에서 숨김(`.w480-pr-arcade-off` · `hidden`). 3D 전체화면(`.w480-sp-world.fs`)이 열렸을 때만 카드 컨테이너를 보이고, 닫으면 다시 숨김. **3D 월드 `worldHost` · `ensureWorld/enterWorld` · 기도 데이터(`getPool`) · `window.__ML_SPACES` API 는 그대로 유지** · 머리말 문구 `통합 모의투자 · 3D 입장 · 미니게임`.
- **버전 4.12.36** — app.js `v4.12.36` · v480_widgets 4.12.36 · v483_report 4.12.36 · sw `ml-v4.12.36` · HTML/manifest `?v=4.12.36` · 공지 4개국어 1줄. **검수** `tests/verify_paper_trade.py` 63 PASS 0 FAIL(v1.1.0 신규 18건 포함) · `tests/verify_v41236.py` 로컬/라이브 PASS · 라이브 스크린샷 `screenshots/v41236-live-01-chips-limit.png` · `v41236-live-02-pending-acct.png` · `v41236-live-arcade-hub.png`.

## v4.12.35 ⚡ 로딩 깜빡임 3종 수정 · 🎮 통합 모의투자·3D 허브 · 🔔 특급 속보 가림방지 · 🎱 로또 멘트 슬램 · 🗄️ D1 단축링크(워커 v1.10.0) (2026-12-23)

- **① ⚡ 로딩 깜빡임(폰·PC) 3종 근본 수정 + 부팅 스켈레톤** (`handoffs/🔍-로딩-깜빡임-폰-pc-뒤로가기-종료-정밀-진단/diagnosis.md` 기반 · 실측 CLS PC 1.03 → 0.07 · 모바일 0.96 → 0.00)
  - **P0 서비스워커 자동 새로고침 금지** — `app.js` `controllerchange`: 보이는 중 `location.reload()` 금지(화면이 `hidden` 일 때만 조용히 새로고침 · 다음 숨김 때 적용) · `sw.js` activate `clients.claim()` 제거(다음 내비게이션부터 새 SW 제어) → 새 배포 직후 3.3초 지점 전체 깜빡임(리로드) 0%.
  - **P1 소개 푸터 선노출 제거** — `index.html` `<footer id="siteFoot" hidden>` · `init()` setNav 완료 뒤 `hidden=false` → 매 방문 0.5초 지점 '소개 카드 → 홈' 통째 교체(CLS 1.03) 0%.
  - **P2 `renderHome()` 시그니처 가드** — `hOvWrap`·`hWatch`·`hCal`·`hNews`·매매동향(`mkTrendSig`) 은 데이터(시그니처)가 그대로면 `innerHTML` 재생성 안 함 · `init` 의 중복 `setTimeout(loadCalendar/loadInvCal)` 정리(홈 시작 시 setNav afterPaint 와 겹침 제거) → 첫 1.7초 5회·25~30초 주기 재생성 깜빡임 0%.
  - **부팅 스켈레톤(사용자 실폰 제보)** — 스크립트 파싱·초기 로딩이 느리거나 멈칫할 때 `캡처·순서 편집` 버튼 + `소개 푸터`가 덩그러니 남던 화면 제거: `#view-market` 은 `hidden` 으로 시작 · `<main>` 맨 위 `#bootSkel`(전광판·카드 골격 + '시세를 불러오고 있어요…' shimmer) 이 첫 페인트를 채우고 `init()` 이 setNav 로 홈을 그리는 순간 숨김(앱은 캐시 데이터로 홈을 먼저 그리고 시세는 비동기로 채움).
- **② ↩️ 뒤로가기 — 명언·모의투자 모달 추가** — `backGuardOverlayOpen()`·`closeTopOverlay()` 에 `MLQuoteGame`(기존 FAIL) · `MLPaperTrade` 추가 → 뒤로가기 1번 = 열린 모달만 닫고 탭 유지(로또·명언·모의투자 동일).
- **③ 🗄️ Cloudflare 무료 D1 단축링크 전환 (`marketlive-db`) — 워커 v1.10.0** — `wrangler.toml` `[[d1_databases]]` + `deploy.py` `{"type":"d1","name":"DB","database_id":"9d8583de-…"}` · `/health` `d1: true` · `shortLookup/shortStore/shortSave` = D1 `short_links` 정본 → KV 하위호환(1회 읽고 D1 자동 백필) → Edge 폴백 · 같은 URL 재공유 `wrote:false` · 레거시 4/6자리 코드 그대로 · 만료 정리 크론(06시 KST). KV 쓰기 1,000/일 → D1 100,000/일.
- **④ 🎮 통합 모의투자 정식 연동 + 개미놀이터 3D 입장 허브(트레이딩룸 대표)** — `ml_paper_trade.js` 를 `index.html`(`?v=4.12.35 defer`)·`sw.js` SHELL 에 정식 등록 · 개미놀이터 맨 위 `.w480-hub`: **🎮 통합 모의투자 (1억 가상머니 · 주식 1× · 코인 20×)** 대표 버튼 → `window.openPaperTrade()` · **🕹️ 3D 월드 입장** 버튼 7개(💻 트레이딩룸 1번·대표 / ⛪ 예배당 / ☸️ 법당 / 🌉 한강 / 🌴 하와이 / 🚀 화성 / 📦 길바닥). 무거운 3D 캔버스는 페이지 열림 때 자동 구동하지 않고 **버튼을 누를 때만** 그 맵으로 전체화면 3D 진입(`mountWorld` 지연 부팅 · `startSpace` · 예배당만 `deferBoot`) → 첫 진입이 가볍고 빠름.
- **⑤ 🎱 로또 섞기/기운 받기 멘트 기계 몸통 슬램 (`ml_lotto_game.js`)** — 사용자 승인 샘플 그대로: 유리 돔 공 45개 · 하단 트레이 7구 · 루나/레오 전신 **0% 가림** · 기계 몸통 위(돔 아래 ~ 트레이 위) 정중앙에 이름 + 칩(🎲 섞기 이펙트 / ✨ 기운 받기 이펙트) + 서브. **섞기 = 네온 시안 글로우 / 기운 받기 = 황금 골드 글로우** · 스케일 `쾅!` 슬램(`mllSlamPop`) + 스파클 12개 + 1.45초 자동 페이드 · 옛 상단 이름 배지는 숨김.
- **⑥ 🔔 특급 속보 선별 + 가림방지 3종 + 좌우/위 스와이프 닫기** — 일반 거시·종목 기사는 **🔔 알림함**(`alertInbox` 최대 40 · 알림 설정 상단 목록)에만 조용히 저장(토스트·OS알림 0) · **진짜 특급 속보**(FOMC·기준금리·CPI·PCE·서킷브레이커·사이드카·전쟁·미사일·지수 급락/급등 등 `HOT_BREAK_RE`)와 급변·목표가·일정·마감 알림만 토스트 `.w480-hot-toast` → **① 헤더 바로 아래**(header bottom + 6px · 겹침 0%) **② 모달(로또·명언·모의투자·차트 상세·리포트·시트) 열려 있으면 자동 대기/숨김** **③ 좌우·위 터치 드래그 스와이프로 즉시 날려 닫기 + 4.5초 자동 닫힘** · 🔔 버튼 안 읽음 점 연동.
- **버전 4.12.35** — app.js `v4.12.35` · v480_widgets 4.12.35 · v483_report 4.12.35 · sw `ml-v4.12.35` · HTML/manifest `?v=4.12.35` · **워커 v1.10.0 / site 4.12.35**. **검수** `tests/verify_v41235.py` (로컬·라이브 Playwright) + `screenshots/v41235-live-*.png` · `screenshots/v41235-live-report.json`.

## v4.12.34 🔥 차트 정합성 3대 버그 · 📸 TOP10 통합 카드 · 🧭 홈 점프 칩 · 📱 2줄 탭 '모의투자 / 개미놀이터' · 소라 장전 검수 5건+2 (워커 v1.9.37) (2026-12-23)

- **① 🔥 차트 정합성 3대 버그 근본 수정**
  - **(1-a) 스파크라인 새 장 리셋** — 스파크마다 세션 날짜(`state.sparkDay`)를 기억하고 `krSparkSession()`(국내 주식·ETF 08:00 KST NXT 프리 / 지수 09:00 KST / 주말은 직전 금요일)이 바뀌면 전일 캐시를 버리고 당일 분봉만 다시 조회. 장 초반 당일 점이 2개 미만이면 전일 종가 → 현재가 2점 직선(`state.sparkReal=false`, 1분마다 재확인). Yahoo 스파크(`loadSparks`)도 거래소 현지 날짜의 마지막 날만 남기고 2점 미만이면 `[chartPreviousClose, regularMarketPrice]`. 그리기 조건도 `length >= 2`. 캐시(`loadCache`)의 전일 스파크는 프리로드 시 삭제.
  - **(1-b) WTI 등 CNBC 선물 분봉 ↔ 헤더 현재가 통일** — `cnbcBarQuoteSync()`: 분봉 마지막 봉이 헤더 호가보다 새로우면(quote.cnbc.com 은 10분 가량 늦는 경우) 그 봉 종가로 현재가·고가·저가·시각을 맞추고 `CNBC_BAR_SYNC` 로 기억해 `applyCnbcList` 가 늦은 호가로 덮어쓰지 않게. 시트 안내에 '현재가와 차트는 같은 CNBC 분봉의 최신 체결 기준' 문구 추가.
  - **(1-c) 국내주식 개장 직후 임시 실시간 봉** — `chartFixStaleBar()`: 네이버 분봉 마지막 봉이 오늘이 아니면(09:00 직후 전일 19:45 봉만 오는 경우) 현재가 기준 임시 봉(`tmp:true`)을 안전하게 append 해 헤더와 차트가 따로 놀지 않게.
- **② 📸 `급등 · 급락 · 거래대금 TOP 10` 2열 1장 통합 공유 카드** — `rankCardCanvas()` (1080px·432×2.5, 섹터별 강도 카드 규격): 헤더 `국장/미장 TOP 10 한눈에` · 상단 좌 `▲ 급등 TOP 10`/우 `▼ 급락 TOP 10` · 하단 좌 `거래대금 1~5위`/우 `6~10위` · 푸터 `marketlive.kr` 중앙. 랭킹 카드 헤더에 골드 SVG `📷`(`#rkCapBtn`) → `openWidgetCap`. 국장 급락(`/ranking/kr?type=down`) 신설.
- **③ 🧭 홈 상단 슬림 점프 칩 바** — `#homeJump`(11칩: 리포트·AI·24H·지수·심리·수급·관심·일정·속보·랭킹·섹터) · 누르면 `scrollTo({behavior:'smooth'})` 로 해당 섹션 이동(`HOME_JUMP_SEL`) · `IntersectionObserver`(root `#main`)로 보이는 섹션 칩 골드 활성 · 390px 가로 스크롤 0px 넘침 · 1280px 한 줄 정렬.
- **④ 📱 하단 탭 2줄 `모의투자 / 개미놀이터`** — `.tab2` · 아이콘↔글씨 `-1px` 밀착 · 높이 59px(다른 5탭과 동일) · `i18n('모의투자')`. 모듈 연동은 v4.12.35.
- **⑤ 📋 소라 `2026-12-23 개장 전` 검수 5건 + 2건** — P0-1 장전 리포트 세션 서술(워커 프롬프트 강화 · `rptNxtPreQuote` 로 NXT 프리마켓 시세를 KRX 전일 종가와 분리 · 야간선물 마감 `06:00 KST` 단일화) · P0-2 장전 수급 0억원(선물 수급 0행이면 KV 직전 거래일 확정치로 폴백 · `trRowsNZ` 로 오늘 0행 버림 · `12.22(월) 확정치 · 개장 전` 캡션 · 합계=개인·외국인·기관 3주체 안내) · P1-1 코인 이상값 괴리 임계 ±10% → **±5%** + 등락 방향 반대 경고 · P1-2 상승률 정렬(`stkKrMerge` 장전 랭킹 0.00%가 시총 목록 등락률을 덮던 문제) + 장전 0.00% 랭킹은 직전 거래일 기준(기준일 `prevDate` 표기) · P1-8 청산맵 현재가가 범위 위면 가격축 자동 확장(히트맵은 겹침 구간만 비례 drawImage) · `-0.00%` → `0.00%` 정규화 · 검색 중 24H 블록 접기.
- **버전 4.12.34** — app.js `v4.12.34` · v480_widgets 4.12.34 · v483_report 4.12.34 · sw `ml-v4.12.34` · HTML/manifest `?v=4.12.34` · **워커 v1.9.37 / site 4.12.34**. **검수** `tests/verify_v41234.py` 로컬·라이브 PASS 100%.

## v4.12.33 🗑️ 투자 성향 테스트 삭제 · 📰 국장 장전 리포트 '전일 마감' 날짜 보정(워커 v1.9.36) (2026-12-23)

- **① 🗑️ `K-개미 투자 성향 테스트` 완전 삭제** (사용자 지시 `"투자 성향 테스트는 삭제하자. 별로더라."`) — `ml_invest_mbti.js` 파일 삭제 · `index.html` 스크립트·`sw.js` SHELL 에서 제거 · `v480_widgets.js` 의 `mgMbtiBtn` 카드·핸들러·i18n(`mgMbtiTtl/mgMbtiSub`)·`mgSub` 문구를 깨끗하게 제거. `ml_quote_game.js`·`ml_lotto_game.js` 는 그대로.
- **② 🎮 개미놀이터 미니게임 2장 2열 균형** — 남은 `🍀 오늘의 투자 명언 뽑기`·`🎱 로또 번호 뽑기` 를 로또 `wide`(한 줄 전체) 대신 같은 행 2열(모바일 164px·PC 285px 동일 폭)로 배치, 부제를 `오늘의 투자 명언 뽑기 · 로또 번호 뽑기` 로 다듬고 로또 부제 앞 중복 🎱 제거.
- **③ 🛠️ 국장 장전(pre) 리포트 '전일 마감' 날짜 보정 (워커 v1.9.36)** — 장전에는 네이버 `localTradedAt` 이 오늘 스냅샷 시각(08:25)이라 코스피·코스닥·삼성전자·SK하이닉스 배지가 `전일 마감 12.23`(발행 당일)으로 찍혔다 → 실제 직전 거래일(수급 확정일 `facts.flow.kospi.date` → 직전 평일)로 `12.22` 표시. `rptCollect` 생성 경로 + `/report/live` 스냅샷 + 저장된 KV 리포트 조회(`rptFixPrePrevLabel`·`rptPrePrevMd`)까지 보정.
- **④ 🛠️ v483 클라이언트 보정** — `normalizeReport` 에서 `type==='pre'` 의 `basis==='전일 마감'` 라벨이 발행 당일에 찍힌 옛 캐시 리포트를 직전 거래일로 고치고 `shareText` 도 `전일 종가 12.22` 로 교체.
- **버전 4.12.33** — app.js `v4.12.33` · v480_widgets 4.12.33 · v483_report 4.12.33 · sw `ml-v4.12.33` · HTML/manifest `?v=4.12.33` · **워커 v1.9.36 / site 4.12.33**. **검수** `tests/verify_v41233.py --live` PASS 47 · FAIL 0 · JS 예외 0 · ml_invest_mbti 요청 0 · 404 0.

## v4.12.32 🛠️ 최신 리포트 노출 수정(워커 v1.9.35) · 🗺️ 히트맵 종목명 · 🎱 로또 기본 보너스 공 제외 · 💬 '선물추종 (CFD)' (2026-12-23)

- **① 📰 최신 리포트 노출 버그 근본 수정 (워커 v1.9.35)** — `rptGuessSlot()` 이 평일 15:50 이후엔 무조건 국장 마감(close)을 먼저 반환해, 22:30 KST 에 막 발행된 미장 장전(uspre)이 22:30~23:59 KST 동안 '최신'에서 가려졌다. 국장·미장 8타임을 정기 발행 에폭(`rptSlotEpoch`)으로 합쳐 비교하는 `rptLatestSlotCandidates()` 로 교체하고 `rptLatestReport()` 는 최신 3타임 → `recent` 최신 리포트 순으로 찾는다. `v483_report.js` 도 `rptSlotEpoch` 기반 `defaultTab()` · '최신' 탭 캐시 건너뛰기 · 열 때 `loadAuto()` · 1분 자동 갱신.
- **② 🗺️ 히트맵 작은 타일 종목명** — `heatTileHtml` 최소 글자 8px 바닥(`fs = Math.min(Math.max(fs,8),…)`) · 최소 2글자 폭 허용 · CSS `text-overflow:ellipsis`(.ht-tk/.ht-pc). 390×844 실측: 국장 이름 47→117개(144타일) · 미장 20→101개(137타일) · 타일 밖 삐짐 0.
- **③ 🎱 로또 '보너스 공 포함' 기본 꺼짐** — `freshState` bonus:false · `sanitizeOpts` 는 `o.bonus === true` 일 때만 포함 · 토글 버튼은 유지(켜면 7구 · localStorage 기억). 지난 번호 조회의 실제 당첨번호(6+보너스)·2등 판별 로직은 그대로.
- **④ 💬 'CFD' → '선물추종 (CFD)' 표기 통일** — 초보자도 읽게 앱·리포트·i18n·워커 프롬프트 전반을 `선물추종 (CFD)` / 좁은 배지 `선물추종·CFD` / `미국 지수 선물추종 (CFD)` 로. 옛 KV 리포트는 `cfdKo/normalizeReport` 로 렌더 시 치환(용어사전 용어 제목 'CFD'는 유지).
- **⑤ 🛠️ 리포트 공유 카드** — 시간외 라벨을 지표 기준 배지(애프터마켓/프리마켓)에서 가져와 06:10 KST 미장 마감 카드의 `프리마켓 06:10` 오표시 수정 · '한눈에 보기' 3줄 줄바꿈(sumLines 3, 높이 ≤1900) · CFD 지표 카드 제목 괄호 티커 생략.
- **⑥ 🔗 단축 링크 KV 한도 폴백** — KV 무료 쓰기 1,000/일 소진(12-22 1,100회)으로 `POST /s` 가 'kv put fail' → 구 `/s?u=` 주소로 폴백하던 문제: 같은 기사 재공유는 KV 쓰기 0, KV 실패 시 Edge Cache+메모리 폴백으로 `https://marketlive.kr/{4자리}` 유지, `marketlive-short-route` v1.1(프록시 probe) · `intradaySnapshot` KV 쓰기 30분 스로틀.
- **⑦ 🎱 로또 누끼 고해상도 대응** — `hostCutSync(v)` 로 캔버스를 `videoWidth/2 × videoHeight`(상한 576×1024, 폴백 288×512)에 동적 동기화(1152×1024 SBS 1:1).
- **버전 4.12.32** — app.js `v4.12.32` · v480_widgets 4.12.32 · v483_report 4.12.32 · sw `ml-v4.12.32` · HTML/manifest `?v=4.12.32`(v483_report `&r=2`) · **워커 v1.9.35 / site 4.12.32**. **검수** `tests/verify_v41232.py --live` PASS 54 · FAIL 0 · JS 예외 0.

## v4.12.31 🎱 로또 번호 뽑기 정식 오픈 · 📊 AI 공유 카드 수급 · 🇰🇷 시장 배지 · 🛠️ 마감 검수 5건 (2026-12-22)

- **① 🎱 개미놀이터 로또 번호 뽑기 정식 연동** — `v480_widgets.js` `mountMiniGames` 에 세 번째 카드 `#mgLottoBtn.wide`(`🎱 로또 번호 뽑기` · 4개국어 `mgLottoTtl/mgLottoSub`) → `window.openLottoGame()`(`ml_lotto_game.js`, `index.html` `ml_lotto_game.js?v=4.12.31 defer`, `sw.js` SHELL + 로또 에셋). 지난 번호 탭 첫 진입 시 최신 회차 자동 조회, 첫 진입 안내문 분리, 실패 문구를 실제 서버 오류 안내로 교체. `closeTopOverlay()`/`backGuardOverlayOpen()` 에 로또 모달 포함.
  - **워커 v1.9.34 `/lotto`** — 동행복권 2026 JSON 프록시: `GET /lotto/latest`·`GET /lotto?round=N`(당첨번호·보너스·1~5등·1·2등 배출점 자동/수동/반자동)·`GET /lotto/stats`(HOT 최다 출현 TOP 5 전체 회차 · COLD 최장 미출현 TOP 5). Edge Cache + isolate 메모리만 사용(**KV 0**) · 최신/회차 6h(토요일 20:30 KST 추첨 직후·일요일 새벽 3분) · 통계 12h.
- **② 🐛 종목 차트 첫 터치에 켜졌다 바로 꺼지던 버그** — 목록·카드 행은 `pointerup` 에서 `openSheet` 를 부르고, 손을 뗀 직후 브라우저가 합성한 click(고스트 클릭)이 방금 나타난 `#backdrop` 의 `onclick=closeSheet` 에 떨어져 방금 연 시트를 도로 닫았다. backdrop 닫기를 `onpointerdown` 에서만(합성 click 무시) 처리하도록 수정 — 첫 터치 1회에 열리고 유지, backdrop 을 누르면 닫힘.
- **③ 🇰🇷 국장 시장 배지 전체 정정 (KOSPI/KOSDAQ)** — `data/krx.json`(거래소 마스터 4,345종)을 단일 소스로 `krxMktMap/krMktOf/krMktLabel/krApplyMasterMarkets` 추가, 프리셋 ITEMS·`ensureKrItem`·`openKrx`(검색 kx:)·관심종목 복원·목록/상세/검색/공유 카드 배지(`badgeCls` KOSPI/KOSDAQ)가 모두 실제 상장 시장을 표시. 신규 상장 16종 마스터 보강. 이수페타시스(007660)=KOSPI, 에코프로(086520)·알테오젠(196170)·리가켐바이오(141080)=KOSDAQ 등 샘플 검증.
- **④ 소라 마감 검수 5건** — ① 코인 이상값(USDS·EDGE·SKY·FOLD 등): 검색·전역 검색 경고 띠(`.anom-sec`·`.r-warn`), 상세 경고 강화(`.d-anom`), 순위·김치프리미엄 계산 제외(`.kimp-off`) ② 수급: `TR_STAB`(값 5분 안정 시 '확정', 변하면 즉시 '잠정') · `잠정/잠정치/마감 잠정` 4개국어 · 리포트 수급 출처/기준시각(`src`·`at`·`flowTag`) ③ 국장 마감 리포트 `15:40 → 15:50` KST(선물 주간장 15:45 마감 이후) · 매크로(달러인덱스·WTI·환율·금리) 실시간 기준시각을 발행 시점으로 통일 ④ 한강 수온 `0.0°C` 결측 → worker `temp<=0` 오류 처리·앱 `–` ⑤ ETF 목록 행 `괴리율` 라벨.
- **버전 4.12.31** — app.js `v4.12.31` · v480_widgets.js 4.12.31 · v483_report.js 4.12.31 · sw.js `ml-v4.12.31` · HTML/manifest `?v=4.12.31` · **워커 v1.9.34 / site 4.12.31** (`/health` feats `lotto` · schedules `*/5 * * * *` 유지 · observability false).
- **검수** — `tests/verify_v41231.py` 로컬 PASS 103 · FAIL 0 · `tests/verify_lotto_game.py` PASS 38 · FAIL 0 · JS 예외 0.

## v4.12.30 🚀 AI 핵심 추세선 · 일별 거래대금 · 관심종목 관리 · 차트 작도 저장 · PC 홈 균형 · 로고→홈 (2026-12-22)

![v4.12.30 라이브 — 이수페타시스(007660) AI 기술적 차트: 3점+ 터치 핵심 하락 추세선(주황) + 돌파 태그 · 장기 금색 외곽선 유지](screenshots/v41230-live-ai-isupetasys.png)
![v4.12.30 라이브 — 삼성전자(005930) AI 기술적 차트: 3점+ 터치 핵심 상승 추세선(하늘색) + 이탈 태그](screenshots/v41230-live-ai-samsung.png)
![v4.12.30 라이브 — SK하이닉스(000660) AI 기술적 차트: 핵심 하락(주황)+상승(하늘) · 중기 유지](screenshots/v41230-live-ai-hynix.png)
![v4.12.30 라이브 — PC 1280×800 홈: 글로벌 지수 5열×2행 · 매매동향 카드 안 일별 거래대금 막대(KRX+NXT) · 우측 관심 8/일정/속보 바닥 정렬](screenshots/v41230-live-home-pc.png)
![v4.12.30 라이브 — PC 홈 전체(긴 화면): 하단 슬롯 펀지수+랭킹 / 섹터강도 2행 span](screenshots/v41230-live-home-pc-full.png)
![v4.12.30 라이브 — ⭐ 관심종목 관리 모달: 초성 'ㅅㅅㅈㅈ' 검색 결과 + 내 관심종목 체크박스·✕·전체 선택·선택 삭제·전체 삭제](screenshots/v41230-live-watchlist-mgr.png)
![v4.12.30 라이브 — 차트 작도: 빈 화면 탭 후 선택 핸들 ⊙──⊙ 해제(선은 유지 · 종목코드|봉주기 자동 저장)](screenshots/v41230-live-chart-draw-clean.png)

- **① AI 기술적 차트 — 3점+ 터치 핵심 중기 추세선 + 돌파/이탈**: `aiTechData` 에 `trendKey` 추가 — 국장·미장·코인 공통 범용 알고리즘(스윙 고점/저점 3점+, 터치 ±1.2%, 터치 사이 관통 0.8% 이하, span 20~140봉). 하락 추세선(고점 저항, k<0)은 **주황** `#fb923c`, 상승 추세선(저점 지지, k>0)은 **하늘색** `#38bdf8`, 터치 지점에 링 표시, 마지막 터치 뒤 뚫으면 `돌파`/`이탈` 태그(멈춤). **기존 장기 외곽 채널(금색 실선 · `trendLong`)은 그대로** — 같은 앵커/끝값 3% 안쪽인 중복 선은 생략. 범례 칩 `핵심하락`/`핵심상승`, 부제 `aiTechCaption`(장기·핵심·단기 / 장기·중기·핵심·단기) 4개국어. 검수: **이수페타시스 007660** 164,400(12)→135,200(58)·3점 [12,34,58]·돌파@97 · **삼성전자 005930** 189,200(77)→264,500(120)·3점 [77,110,120]·이탈@124 · **SK하이닉스 000660** 하락 3점+상승 4점 · **NVDA** 하락·상승 각 3점.
- **② 일별 거래대금 차트 (실시간 투자자 매매동향 카드 안)**: `#hTurnover` 숫자 2줄 바로 아래 **최근 15거래일 KRX+NXT 스택 막대**(골드=KRX 코스피+코스닥 · 보라=NXT 전체) · 오늘 막대는 `state.krxTv`(KRX 실시간)+`state.nxt`(NXT 실시간)로 덮어 장중에도 최신 · 막대 탭 시 그날 값 캡션 · NXT 일별 기록이 없으면 `NXT 일별 기록 없음 · 오늘만 반영` 정직 표기. 데이터: 워커 **v1.9.33 `/turnover/daily?days=15`** = KIS 업종기간별시세(`FHKUP03500100` · `acml_tr_pbmn`, 코스피 0001·코스닥 1001) + NXT `dailyInfoList.do`(`nxtDailyList`, 10분 Edge 캐시 · KV 0). 📷 캡처 버튼은 골드 테두리·배경의 34×26 pill 로 헤더 우측 고정, **캡처 카드(`miniTrendCard`)에도 거래대금 숫자 표 + 일별 막대 차트(`miniTvDailyChart`) 포함**.
- **③ PC 1280px+ 홈 균형 그리드**: `.home` `align-items:start; max-width:1320px; margin:0 auto` · 좌측: 글로벌 지수(행1, **1280px+ 5열×2행으로 10카드 꽉 참**) → 매매동향(행2~4 span) · 우측: 시장 심리(행1 stretch) → 관심종목(PC 8행) → 오늘 일정 → 속보 — 우측 열 바닥과 매매동향 바닥 정렬(실측 2615 vs 2615px) · 하단 슬롯: 펀지수+핫랭킹(좌) / 섹터강도(우 2행 span) · `homeWatchHtml` PC 에서 8행.
- **④ 관심종목 통합 관리 모달 (`#wmModal`)**: 관심종목 탭 헤더 `＋ 추가 · 관리` · 빈 상태 버튼 · 설정 카드 `⭐ 관리` 에서 열림. ① 검색창에 **초성(`ㅅㅅㅈㅈ`)·이름·종목코드** → `searchCatalog`+`searchKrx` 결과에서 `＋ 담기` 즉시 추가(담긴 종목은 `✓ 담김`) ② 체크박스 선택 → `선택 삭제 (N)` · 행 우측 `✕` 개별 삭제 · `전체 선택/해제` ③ `전체 삭제` → 확인 줄(`관심종목 N개를 모두 삭제할까요?` 취소/전체 삭제) 2단 확인. `LS ml.watch.3` 저장 · `etfPersistWatch`/`krPersistWatch` 동기화 · 오버레이/뒤로가기/Escape 연동.
- **⑤ 차트 작도 자동 저장 + 선택 핸들 해제**: `ml.drawings.1` 키를 `종목코드(it.tk|key|id) + '|' + 봉 주기` 로 분리(예 `005930|D` · `NVDA|W`) — 그린 즉시 자동 저장, `setRange` 시 해당 주기 그림 복원, 구버전 `it.id` 키는 한 번 이전, `전체 삭제`(초기화) 시 저장 키 삭제. 일반 모드에서 빈 차트 영역을 클릭/탭하면 `CH.drawSel = null; syncDrawUI(); scheduleDraw()` 로 선택 동그라미 핸들 `⊙──⊙` 깔끔하게 해제(선은 유지 · 다시 탭하면 재선택).
- **⑥ 헤더 좌상단 로고 → 홈 맨 위**: `div.brand` → `<button type="button" class="brand" id="brandHome">` (cursor:pointer · focus-visible 링) — 어느 탭·카테고리·스크롤·열린 모달에서든 `closeTopOverlay()` 로 모달을 모두 닫고 `setNav('home')` + `appScrollTo(0)` + `updateScrollTop()`.
- **버전 4.12.30** — app.js v4.12.30 · v480_widgets.js 4.12.30 · v483_report.js 4.12.30 · sw.js `ml-v4.12.30` · HTML/manifest `?v=4.12.30` · **워커 v1.9.33 / site 4.12.30** (`/health` 확인) · observability false 유지 · `ml_lotto_game.js` 미변경.
- **검수 `tests/verify_v41230.py`** — 로컬 PASS 88 · FAIL 0 · 라이브 PASS 88 · FAIL 0 (실측 후 갱신 · 모바일 390×844 + PC 1280×800 · JS 예외 0 · 자사/워커 4xx·5xx 0 · `v41230-{local,live}-*.png` · `v41230-{local,live}-report.json`).

## v4.12.29 🛡️ 소라 장중 검수 P0 2건 + P1 5건 수정 (2026-12-22)

![v4.12.29 라이브 — 국장 오후 리포트 삼성전자·SK하이닉스 '현재가 14:50' · SK하이닉스 -5.69%](screenshots/v41229-live-report-pm.png)
![v4.12.29 라이브 — 미장 마감 리포트 엔비디아 '전일 종가 12.21' · CFD 'CFD 기준 14:43' · '실시간' 0건](screenshots/v41229-live-report-usclose.png)
![v4.12.29 라이브 — 코인 목록 하단 '⚠ 가격 검증 중 3종' 접힘 영역(인터폴드 FOLD · 유에스디에스 USDS · 디피니티브 EDGE)](screenshots/v41229-live-coin-quar.png)
![v4.12.29 라이브 — 홈 수급 요약 == 코스피 시장 카드(15:07 기준 · +10,832 / -11,955 / -100)](screenshots/v41229-live-home-flow.png)
![v4.12.29 라이브 — 일별 수급 12.22(화) '장중 잠정' 라벨](screenshots/v41229-live-home-flow-day.png)
![v4.12.29 라이브 — 주식목록 초성 'ㅅㅅㅈㅈ' 검색 → 삼성전자·삼성전자우 · 제목 'ㅅㅅㅈㅈ'](screenshots/v41229-live-stk-chosung.png)
![v4.12.29 라이브 — 캘린더 12/25(금) 휴장 배지 · 성탄절 휴장 · 미국 증시 휴장 · Bank Holiday 통화별 1건](screenshots/v41229-live-cal-1225.png)

- **① P0-1 장중 리포트 국내 반도체 '현재가' 매핑 (워커 v1.9.32)**: `krxFixDom` 이 장중(`marketPhase()==='open'`)에도 KRX 종가 맵(전일 종가)으로 삼성전자·SK하이닉스 현재가를 덮어 `185,600원 +4.21%`(전일 종가)로 표시되던 버그 수정 → 장중에는 네이버 KRX 실시간 스냅샷(예: `178,600원 -3.77%`, 발행 시각 14:50 KST)을 현재가로 쓴다. 값이 없으면 비우고 전일 종가를 현재가로 표기하지 않는다.
- **② P0-2 코인 이상값 격리 (`app.js`)**: 괴리 ±10% 초과(스테이블코인 ±3%)·등락 ±30% 초과 종목은 기본 거래대금순·시총순 목록에서 제외 → 목록 하단 접힘 영역 **`⚠ 가격 검증 중 N종`**(`details#coinQuar`)에 사유(`anomWhy`)와 함께 분리. 검색(예: USDS) 중에는 그대로 보인다. OKX 교차가격·시세 갱신으로 격리 대상이 바뀌면 목록을 다시 그린다.
- **③ P1-1 홈 수급 단일 소스**: 요약 카드(`trBigHtml`)과 시장 카드(`trMarketHtml` 3개)가 같은 스냅샷(`trSnapView` = `trLatest`)과 같은 기준시각을 참조 → 같은 `14:41 장중`에 값·시각이 완전히 일치.
- **④ P1-2 일별 수급 라벨**: 오늘 막대가 장중 값이면 **`장중 잠정`**, 장 마감 확정(15:30/15:45) 뒤에만 `종가` — 홈·선물·종목 상세 일별 캡션 공통, i18n 4개국어.
- **⑤ P1-4 리포트 스냅샷 `실시간` 제거 (워커)**: 기준 라벨 `CFD 실시간`→`CFD 기준` · `실시간`→`발행 시점` · `현물 실시간`→`현물 현재가`, 지표마다 실제 기준시각(tLabel) 명시, AI 문장에 남은 '실시간'은 `rptStripLive` 로 정리 → 리포트 내 '실시간' 0건. 공유 문구 푸터도 `시세·차트·수급`.
- **⑥ P1-5 엔비디아 전일 종가 날짜 (워커)**: CNBC `last_time` 이 날짜만(`2026-12-21`)일 때 UTC 00:00 으로 읽어 '전일 종가 12.20'이 되던 것을 뉴욕 날짜(`rptNyDateMs`, 그날 16:00 ET)로 수정 → `12.21`.
- **⑦ P1-6 주식목록 초성 검색·제목 동기화**: 전역 검색 `choHit` 를 `applyKrList` 에도 재사용(서버 `stkChosung` 과 같은 규칙) · `syncStkTitle` 로 입력 즉시 제목을 현재 검색어로 동기화 · Enter·`search` 이벤트에서도 입력값을 다시 읽는다.
- **⑧ P1-7 캘린더**: `data/official.json`·`data/calendar.json` 에 **12/25(금) 성탄절 휴장(KRX·NXT)**·미국 증시 휴장 추가 → 달력 셀 `휴장` 배지 · `fetch_calendar.py` 에 같은 날 같은 통화 해외 휴장(Bank Holiday) 중복 제거 추가(12/25 17건→12건) · `인베스팅 실시간` 문구를 실제 갱신 시각과 함께 **`인베스팅 HH:MM 갱신`** 로 변경.
- **버전 4.12.29** — app.js v4.12.29 · v480_widgets.js 4.12.29 · v483_report.js 4.12.29 · sw.js `ml-v4.12.29` · HTML/manifest `?v=4.12.29` · **워커 v1.9.32 / site 4.12.29** (`/health` 확인) · observability false 유지.
- **검수 `tests/verify_v41229.py`** — 로컬 **PASS 92 · FAIL 0** · 라이브 **PASS 92 · FAIL 0**(모바일 390×844 + PC 1280×800 · JS 예외 0 · 자사/워커 4xx·5xx 0 · 코인 기본 거래대금순·시총순 이상값 0건 · 캡처 `v41229-{local,live}-*.png` · `v41229-live-report.json`).
- **리포트 재생성** — 워커 배포 뒤 `GET /report/daily?type=pm&refresh=1` · `?type=usclose&refresh=1` 로 오늘 저장본을 새 기준으로 갱신.

## v4.12.28 🏭 섹터별 강도 공유 카드 2열 10위 확장 (2026-12-22)

![v4.12.28 라이브 — 국장 섹터별 강도 공유 카드(2열 · ▲ 상승 상위 10 / ▼ 하락 하위 10 · 거래대금순 TOP 10 1~5위·6~10위)](screenshots/v41228-live-sector-cap-kr.png)
![v4.12.28 라이브 — 미장 섹터별 강도 공유 카드(2열 10위)](screenshots/v41228-live-sector-cap-us.png)

- **① 📷 섹터별 강도 공유 카드 2열 10위 확장 (`sectorCardCanvas` · `v480_widgets.js`)**: 사용자 "10위까지 나오게 공간활용 잘 해봐" — v4.12.27 한 열 카드의 가운데 빈 가로 공간을 없애고 **좌/우 2열 고밀도 레이아웃**으로 개편. 상단 `등락률순` = 좌열 **▲ 상승 상위 10** · 우열 **▼ 하락 하위 10**(실제 `r.rank` · 섹터명 · 대장주 1위 · 등락률 빨강/파랑 메인 · 거래대금 보조), 하단 `거래대금순 TOP 10` = 좌열 **1~5위** · 우열 **6~10위**(거래대금 골드 메인 · 등락률 보조). 국장·미장 모두 한 장에 **총 30개 섹터**(10+10+10 · 데이터 부족 시 가진 만큼).
- **② 🧵 칼정렬·말줄임**: 가운데 1px 세로 구분선 + 좌우 기준선 `L=22` · `R=410` — 모든 구분선·열 끝·숫자 우측 정렬이 L/R에 정확히 맞는다(왼쪽 열 숫자 오른끝 207 · 오른쪽 열 410 · 열 폭 185 = 462.5px). 각 열에서 우측 숫자의 실제 폭을 먼저 잰 뒤 남는 폭에 섹터명·대장주를 `…` 말줄임(`capEllipsis` · 폰트 크기 고정) → **겹침 0**. 한 줄에 두 줄 정보(메인 숫자 + 대장주/보조 숫자)를 넣어 **1080×1526px**(1400~1650 목표) — v4.12.27(1080×2235) 대비 32% 짧다.
- **③ 헤더·푸터**: `[로고] 마켓라이브` ↔ `YYYY.MM.DD HH:MM KST` · `🏭 국장/미장 섹터별 강도` · 부제 `네이버 금융 · 업종 등락률·거래대금 · 78개 업종 / 138개 섹터` · 푸터는 `marketlive.kr`만 중앙 정렬(날짜·시각 없음 · KST는 헤더 1회). 홈 섹터 카드 · 거래대금순 탭 · 전체 섹터 모달(전체/주요만) 캡처 모두 같은 카드.
- **④ i18n** — `ssCapTop10` · `ssCapBottom10` · `ssCapVal10` · `ssCapValL` · `ssCapValR` 4개국어(옛 5위 키 제거) · 공지사항 v4.12.28 4개국어 · NOTICE_LATEST 4.12.28.
- **버전 4.12.28** — app.js v4.12.28 · v480_widgets.js 4.12.28 · v483_report.js 4.12.28 · sw.js `ml-v4.12.28` · HTML/manifest `?v=4.12.28` · **워커 v1.9.31 무변경** · observability false 유지.
- **검수 `tests/verify_v41228.py`** — 로컬 **PASS 79 · FAIL 0** · 라이브 **PASS 83 · FAIL 0**(모바일 390×844 + PC 1280×800 · JS 예외 0 · 자사/워커 4xx·5xx 0 · fillText 박스 실측 겹침 0 · L/R 칼정렬 · 라이브 캡처 `v41228-live-sector-cap-kr.png` · `v41228-live-sector-cap-us.png`).

## v4.12.27 🏭 섹터별 강도 공유 카드 통합 · 🧠 성향 테스트 8문항 정정 (2026-12-22)

![v4.12.27 라이브 — 국장 섹터별 강도 공유 카드(등락률순 상승 5·하락 5 + 거래대금순 TOP 5 한 장)](screenshots/v41227-live-sector-cap-kr.png)
![v4.12.27 라이브 — 미장 섹터별 강도 공유 카드](screenshots/v41227-live-sector-cap-us.png)
![v4.12.27 라이브 — 개미놀이터 K-개미 투자 성향 테스트 8문항 표기](screenshots/v41227-live-arcade.png)

- **① 📷 섹터별 강도 공유 카드 한 장 통합 (`sectorCardCanvas` · `v480_widgets.js`)**: 제목 중복(`국장·미장 섹터별 강도 · 국장`) 제거 → 현재 시장만 **`국장 섹터별 강도`** / **`미장 섹터별 강도`**. 위 섹션 **등락률순** — `상승 상위 5` + `하락 하위 5` 구분선과 서버 실제 순위(1~5 · 74~78 …), 아래 섹션 **거래대금순 TOP 5**(거래대금 메인 · 등락률 보조). 캡처 시 `/sectors/{mkt}?sort=changeRate` · `?sort=tradingValue` 를 함께 조회(30초 메모리 캐시 우선 · 한쪽 실패 시 가진 데이터로 정렬 폴백). 하단 푸터는 중복 날짜·시각 삭제하고 **`marketlive.kr`** 주소만 중앙 정렬(테두리 겹침 없음). 홈 섹터 카드 · 전체 섹터 모달(전체/주요만 필터 반영) 공통.
- **② 🧠 개미놀이터 `K-개미 투자 성향 테스트` 부제 1글자 오타 수정**: `12문항` → **`8문항`**(4개국어 동시 수정 · v4.12.26 공지·README 표기도 정정).
- **버전 4.12.27** — app.js v4.12.27 · v480_widgets.js 4.12.27 · v483_report.js 4.12.27 · sw.js `ml-v4.12.27` · HTML/manifest `?v=4.12.27` · **워커 v1.9.31 무변경**.
- **검수 `tests/verify_v41227.py`** — 로컬/라이브 · JS 예외 0 · 라이브 캡처 3종(`v41227-live-sector-cap-kr.png` · `v41227-live-sector-cap-us.png` · `v41227-live-arcade.png`).

## v4.12.26 🍀 오늘의 투자 명언 뽑기 · 🧠 K-개미 투자 성향 테스트 · 🔗 4자리 공유 URL · 🔎 SEO 5종 + 스티어링 6건 (2026-12-22)

- **① 🍀 오늘의 투자 명언 뽑기 (ml_quote_game.js v2.0.0)** — 개미놀이터 맨 위 「개미놀이터 미니게임」 카드 → 포켓몬 TCG 3등급(SSR·SR·R) 카드 모달 → 캡슐 오픈 → 명언 공개 → 1080px+ 공유 카드 PNG. `k16` 문구 = "1,000원짜리 쿠폰 받으려고 앱은 세 번 여는데, 손절 버튼은 평생 못 누른다."
- **② 🧠 K-개미 투자 성향 테스트 (ml_invest_mbti.js)** — 8문항·8유형 · 결과 카드 PNG(1080px+) · `window.openInvestMbti()`.
- **③ 🔗 공유 기사 4자리 주소** — `POST /s` → `https://marketlive.kr/{4자리}` (영소문자+숫자 · 예약어 44종 회피 · salt 재시도 + 무작위 폴백 · 같은 URL 재사용) · 기존 6자리(`/uxpfhu`·`s.marketlive.kr/{6자리}`) 하위호환 유지 · `marketlive-short-route` 위임 실측 · 워커 **v1.9.31 / site 4.12.26**.
- **④ 🔎 SEO 5종** — canonical `https://marketlive.kr/` 고정 · hreflang ko/en/ja/zh/x-default 상호 일치 확인 · JSON-LD Organization/WebSite `alternateName` 에 `마켓 라이브`·`MarketLive` · 메인 정적 소개 푸터(`#siteFoot`, `<noscript>` 포함) + `/about.html` 링크 · `sitemap.xml` lastmod `2026-12-22` · `chartlive.github.io` → `marketlive.kr` 301 + 호스트 리다이렉트 스크립트 · 홈 첫 진입 주소 정규화(`?nav=home`·`#home` 제거).
- **스티어링** — 🗺️ 국장·미장 히트맵 면적 `시총^0.55` 완만 조정 + 섹터 상한 36% + 범례 `(면적 = 시가총액 기반 완만 조정)` · 국장 타일 라벨 한글 종목명 메인(등락률 → 큰 타일만 코드 작게) · 🏅 시안 A 골드 세그먼트 탭(`.w480-seg`·`.heat-seg`·`.seg`) · 📷 섹터별 강도 캡처 카드(카드 헤더 + 전체 모달) · 📷 AI 대화 캡처 컴팩트(질문+본문+출처 1줄) · 🌤️ 날씨 3×3 요약 칩 여유 · 🤖 AI 컴팩트 답변(종목: 한 줄 결론 → 핵심 3줄 불릿 → 리스크 1줄 · 180~260자) · 국장 히트맵 시총 대표주 누락 보완(삼성전자·SK하이닉스).
- **검수** — `tests/verify_v41226.py` 로컬/라이브 (모바일 390×844 + PC 1280×800).

## v4.12.25 🔥 국장·미장 TOP 10 · 🏭 국장·미장 섹터별 강도 · 🗺️ 국장·미장 세부 히트맵 · 📖 비교표 4열 · ⚙️ 설정 위치 (2026-12-22)

![v4.12.25 라이브 — 미장 TOP 10(거래대금·시간외·원화 환산)](screenshots/v41225-live-rank-us.png)
![v4.12.25 라이브 — 국장 섹터별 강도(대장주 TOP 3 펼침)](screenshots/v41225-live-sector-strength-kr.png)
![v4.12.25 라이브 — 미장 섹터별 강도](screenshots/v41225-live-sector-strength-us.png)
![v4.12.25 라이브 — 미장 세부 히트맵(12섹터 · 137종목)](screenshots/v41225-live-heatmap-us.png)
![v4.12.25 라이브 — 국장 히트맵(12업종 · 144종목)](screenshots/v41225-live-heatmap-kr.png)
![v4.12.25 라이브 — 용어 사전 현물·선물·CFD 비교표 4열(390px 무잘림)](screenshots/v41225-live-glossary-compare.png)
![v4.12.25 라이브 — 설정 📖 용어 정리가 ✉️ 문의 바로 아래](screenshots/v41225-live-settings-glossary-pos.png)
![v4.12.25 라이브 — 날씨 SVG 지도 + AI 기상캐스터(모바일)](screenshots/v41225-live-weather-popup.png)
![v4.12.25 라이브 — 날씨 SVG 지도 + AI 기상캐스터(PC 나란히 배치)](screenshots/v41225-live-weather-popup-pc.png)
![v4.12.25 라이브 — AI 비서 헤더 📷 캡처 버튼(? 도움말 옆 32×32)](screenshots/v41225-live-ai-chat-header.png)
![v4.12.25 라이브 — AI 비서 대화 공유 카드(1080px · 높이 동적)](screenshots/v41225-live-ai-chat-card.png)

- **1) 🔥 홈 랭킹 — 🇰🇷 국장 | 🇺🇸 미장 전환 탭**: 미장 TOP 10(급등·거래대금·하락). 워커 `GET /ranking/us`(네이버 `stock.naver.com` `stockSecurity` v2 `aggregate/foreignStock` · 키 없음 · 0원 · Edge Cache + 메모리 · KV 0회). 한국어 종목명 · USD 가격·거래대금 · 원화 환산(≈ …조) · 등락률 · 시간외(`overMarketPriceInfo`) 배지. 급등/하락은 서버 필터(가격≥$2 · 시총≥$3억 · Acquisition/Units/Warrant/Rights 제외). 100위 모달도 국장|미장 × 급등/거래대금/하락.
- **2) 🏭 국장·미장 섹터별 강도 카드**: 국장 78개 업종(`rankings/v2/domestic/industries`, code 25 '기타' 제외) · 미장 138개 섹터(`rankings/v2/foreign/USA/sectors` 2페이지). 등락률순(상승 상위 5 + 하락 하위 5) / 거래대금순(상위 10), 주요 업종 필터(국장 거래대금 100억+ · 미장 $1B+). 줄을 누르면 대장주 TOP 3(`topByTradingValue`) 펼침, 종목 누르면 상세. '전체 78개 업종/138개 섹터 보기' 모달(전체 | 주요만).
- **3) 🗺️ 국장·미장 세부 히트맵**: 히트맵 모달에 `🇰🇷 국장 | 🇺🇸 미장` 탭 신설. 워커 `GET /heatmap/kr|us` — 거래대금 상위 12섹터 × 최대 12종목 = 최대 144종목(미장 137종목). 시가총액 비례 타일 면적 · 등락률 색 · 한국어 종목명 · 타일 탭 → 국장 `openKrx` · 미장 `openSheet`/`openYahoo`.
- **4) 📖 용어 사전 비교표 4열 무잘림**: `table-layout:fixed` + colgroup `22% / 26% / 26% / 26%` + 폰트/패딩 최적화 — 모바일 390px에서 `구분 · 현물 · 선물 · CFD` 4열이 잘리지 않고 한 화면에 들어온다.
- **5) ⚙️ 설정 메뉴 순서**: `📖 용어 정리`(용어 사전) 카드를 `✉️ 문의 · 오류 제보 · 제안` 바로 아래로 이동.
- **6) 공지사항 v4.12.25 1건 추가**(4개국어, 개발 용어 0) · NOTICE_LATEST 4.12.25.
- **7) 🌤️ 전국 9개 도시 날씨 — 시안 B + SVG 지도 + AI 기상캐스터**
  - 워커 `GET /weather/kr`: Open-Meteo 같은 호출에 `daily=temperature_2m_min,temperature_2m_max` 추가(호출 추가 0 · 0원 · Edge Cache 30분 · KV 0회) → 도시별 `min`·`max` 정수 반올림.
  - 3×3 카드 대신 **대한민국 인라인 SVG 지도**(다크 네이비 + 골드/슬레이트 윤곽선 · 외부 지도 API·이미지 0회) 위에 9개 도시 배지(서울·인천·대전·대구·창원·울산·부산·광주·제주) 를 실제 지리 위치에 배치 — 도시명·날씨 아이콘·현재기온 + `최저`(파랑)/`최고`(빨강), 지시선·배지 겹침 **0px²**, 아래 3×3 요약 스트립.
  - 선택된 AI 비서(`ml_ai_assistant` 루나/레오)가 **미니 기상캐스터**로: 기존 `luna-poster.webp`/`leo-poster.webp` 아바타 + 슬림 브리핑 카드(기온·일교차·눈/비·강추위 조건별 템플릿 멘트 · AI 호출 0). PC 1280px에서는 카드가 지도 왼쪽에 나란히(뉴스 기상도 레이아웃).
- **8) 📜 AI 채팅 스크롤 체이닝 수정** — `.w480-log` `overscroll-behavior: contain` → `auto`. 채팅창이 맨 아래/맨 위에 닿았을 때 휠·터치가 홈 전체 스크롤로 이어짐(html·body 잠금 후 `#main` 내부 스크롤 구조라 전체 페이지 스크롤 = `#main.scrollTop`, `window.scrollY`는 v4.8.33부터 0 고정).
- **9) 📷 AI 비서 대화 캡처** — 홈 AI 카드 헤더 `?` 도움말 옆에 32×32 골드 SVG(1.8px) 캡처 버튼(`#aiChatCap`). 최신 질문 1건 + AI 답변 1건 + 루나/레오 미니 아바타 + 뉴스 출처 칩 → **1080px 폭(432×2.5) 공유 카드 PNG**(헤더 `[로고] 마켓라이브 · AI 증시비서 루나/레오 ↔ 발행 YYYY.MM.DD HH:MM KST`, 푸터 `※ 투자 참고용 · AI 자동 정리 ↔ marketlive.kr`, 긴 답변도 높이 동적 계산) → 기존 공유/캡처 모달. 대화가 없으면 `먼저 질문을 입력해 주세요` 토스트.
- **버전 4.12.25** — app.js v4.12.25 · v480_widgets.js 4.12.25 · v483_report.js 4.12.25 · sw.js `ml-v4.12.25` · HTML/manifest `?v=4.12.25` · **워커 v1.9.30 / site 4.12.25**.
- **검수 `tests/verify_v41225.py`** — 로컬 **PASS 92 · FAIL 0** · 라이브 **PASS 92 · FAIL 0** (모바일 390×844 + PC 1280×800 · JS 예외 0 · 자사/워커 4xx·5xx 0 · 워커 신규 엔드포인트 5종 KV 쓰기 0 · 국장 히트맵 개장 후 144종목·등락률 색상 확인 · 스크롤 체이닝 아래/위 · AI 대화 캡처 1080px PNG · 날씨 지도 배지 겹침 0px²).

## v4.12.24 🤖 AI 증시비서 완전 개편(실시간 뉴스 검색·멀티턴·0ms 전송) · 🌤️ 전국 9개 도시 날씨 · 📖 초보자 용어 사전 · Cloudflare 무료 한도 절약 (2026-12-22)

![v4.12.24 라이브 — 온도파이낸스 하락 이유를 실제 뉴스 근거로 답변](screenshots/v41224-live-ai-ondo.png)
![v4.12.24 라이브 — 나스닥 23시간 멀티턴 대화](screenshots/v41224-live-ai-multiturn.png)
![v4.12.24 라이브 — 홈 상단 미니 날씨 칩(창원 포함 9개 도시)](screenshots/v41224-live-home-weather-mob.png)
![v4.12.24 라이브 — 9개 도시 날씨 팝업](screenshots/v41224-live-weather-modal.png)
![v4.12.24 라이브 — 초보자 증시 용어 사전](screenshots/v41224-live-glossary.png)

> 설계서 `handoffs/🧠-ai-증시비서-완전-개편-0원-검색-gemini-실측-설계/blueprint.md` 그대로 구현. 비용 0원 유지.

- **1) AI 증시비서(루나·레오) 완전 개편**
  - **0ms 전송 UX**: 전송 클릭 즉시 입력창 클리어(같은 틱) → 내 말풍선 → 타이핑 점 3개 → 2.5s '시세·뉴스 찾는 중…' → 6s '조금만 더 걸려요…' → ■ 취소(AbortController) → 실패 시 자동 1회 재시도 → 사유 한 줄 + `[다시 시도]`. 폼 submit·버튼·Enter 3중 핸들러를 `submitAsk` 하나로 통일(350ms 가드). 조용한 강등 문구 `AI 없이 실시간 팩트로 정리` → **`실시간 팩트`**. 홈 위젯·3D 홀로그램이 같은 `askRun` 공용.
  - **Intent 라우터 재설계** `routeAsk`: 이유/왜/뉴스/전망/비교/일정/일반대화는 절대 AI 스킵 금지. 유일한 스킵은 '삼성전자 현재가' 같은 단순 현재가 단답(팩트 카드 + '왜?'·'전망은?' 칩). `선물`·`어때`·`기관`·`발표` 단독 룰 제거 → 금융 문맥 결합(`MARKET_LIKE_RE`). 예측·전망 질문엔 미국지수·VIX·환율·코인·선물 팩트를 함께 첨부.
  - **오탐 원천 차단**: `ASK_STOP` 대폭 확장 + 어미 블랙리스트(`-잖아/-더라/-는다는…`) + 2글자 후보 제한 + `ALIAS_GENERIC` 별칭 제외 + 카테고리 우선순위(KR주식>지수>ETF>코인>선물) + 영문 단어경계 완전일치 + 네이버 AC 게이트(`list.length===1` 무조건 채택 삭제, hit3/hit2 3조건, 금융 의도 없으면 AC 0회) + **`app.js` 코코아 선물 `ko:'카카오'→'코코아'`** + TARGETS 경계 정규식·`name` 추가·`ndx` 우선.
  - **멀티턴 기억 6턴**: `sessionStorage` `ml_ai_hist_v1`(12메시지·30분 TTL·40KB 상한) 홈 위젯·3D 공유, `/ai/chat` body `history` + 캐시 키에 history 해시·searchQ 포함. 타깃 없는 후속문('아니 거래시간 바뀐다는…')은 직전 턴 타깃 상속. '대화 지우기' 칩.
  - **미국장 23시간 시계**: `usMarketPhase()` — 2026-12-07부터 주 5일 23시간 거래(KST 월 11:00~토 10:00, 정비 휴장 KST 화~토 10:00~11:00, 정규장 09:30~16:00 ET 유지). 24시간 거래 아님을 프롬프트에 명시.
  - **실시간 뉴스 RAG**: 워커 `GET /ai/search`(Bing News RSS 3.5s 타임아웃 — 워커 egress 실측 200·260ms, 상위 5건 제목·날짜·출처 정규화·중복 제거) Edge Cache 5분·**KV 0회**. 이유·왜·뉴스·전망·최신·제도·거래시간 질문이면 검색어 자동 보정(`24시간→23시간 거래`) → CONTEXT 에 `최신 뉴스 검색결과` 주입 → 프롬프트 `근거: 출처(날짜)` 규칙. 답변 아래 기사 출처 칩.
  - **모델 1순위 전환**: `gemini-3.1-flash-lite` → `gemini-3.5-flash-lite` (8s/모델·16s 총합, 1280 토큰) → Workers AI 폴백. 죽은 모델(2.5/2.0/3.5-flash/flash-latest) 정리. `AI_PROMPT_VER 1.9.30`.
  - **실패 사유 표시**: 429는 `잠시만요! N초 뒤에…`, 네트워크·타임아웃은 `응답이 늦어 끊겼어요`, 그 외 `AI가 잠깐 쉬는 중이에요` + `[다시 시도]`. app.js 클라이언트 10초 차단 토스트 제거.
- **2) 🌤️ 전국 9개 도시 미니 날씨 칩** — 서울·부산·대구·**창원**·인천·광주·대전·울산·제주. 워커 `GET /weather/kr`(Open-Meteo · 키 없음 · Edge Cache 30분 · KV 0회). 상태표 `● HH:MM:SS 갱신 · 자동` 줄 오른쪽에 작은 칩(`☀️ 서울 -3°`), 3.5초마다 페이드 전환, 탭 → 9개 도시 팝업. 모바일 390px 겹침·줄바꿈 0.
- **3) 📖 초보자 증시 용어 사전** (`설정 → 📖 용어 정리`) — 24개 용어(가격·장 구분 6 · 거래·수급 6 · 차트·지표 5 · 코인·파생 7), 쉬운 한 줄 설명 + 💡 비유, 검색 필터, 분류 탭, `현물 vs 선물 vs CFD` 비교표. 모든 `?` 도움말 아래 `📖 용어 사전 보기` 연결.
- **4) Cloudflare 무료 한도 절약** — `worker/deploy.py` 메타 `observability: {enabled: False}`(Workers Logs 적재 중단)+`worker/wrangler.toml` 참고본. AI/날씨 경로 KV 0회(Edge Cache + isolate 메모리만). 날씨 칩은 `document.hidden`이면 전환·갱신 정지 → 복귀 시 오래된 값만 즉시 갱신.
- **5) 공지사항 v4.12.24 1건 추가**(4개국어, 개발 용어 0) · NOTICE_LATEST 4.12.24.
- **버전 4.12.24** — app.js v4.12.24 · v480_widgets.js 4.12.24 · v483_report.js 4.12.24 · sw.js `ml-v4.12.24` · HTML/manifest `?v=4.12.24` · **워커 v1.9.29 / site 4.12.24**.
- **검수 `tests/verify_v41224.py`** — 로컬 **PASS 68 · FAIL 0** · 라이브 **PASS 74 · FAIL 0** (모바일 390×844 + PC 1280×800, JS 예외 0, 4xx/5xx 0) + 라이브 AI 실전 QA 5건(온도파이낸스 이유·나스닥 23시간 멀티턴·카카오·우리 점심·0ms 클리어).

## v4.12.23 🛡️ 소라 팩트체크 타당 버그 수정 · 전 공유 카드 기준·발행일시 통일 · 공지 다이어트 (2026-12-22)

![v4.12.23 라이브 — 연말 캘린더 배지(12/28 배당매수 · 12/29 배당락 · 12/30 마지막거래 · 12/31 휴장)](screenshots/v41223-live-cal-badge.png)
![v4.12.23 라이브 — 삼성전자 상세: KRX 정규장 종가(12/21) + NXT 애프터마켓 최종 별도 줄](screenshots/v41223-live-samsung-krx-nxt.png)
![v4.12.23 라이브 — 홈 화면(헤더 확성기·정식 오픈 배너 제거)](screenshots/v41223-live-home-mob.png)
![v4.12.23 라이브 — 🔔 알림 패널 '중요 알림' 5건](screenshots/v41223-live-alert-notice.png)
![v4.12.23 라이브 — 공지사항 5건 다이어트](screenshots/v41223-live-notice.png)
![v4.12.23 라이브 — 리포트 공유 카드 '나스닥100 (US TECH 100)' 제목 잘림 0](screenshots/v41223-live-report-card.png)
![v4.12.23 라이브 — miniCardCanvas 김치프리미엄(기준 시각·크립토 배지)](screenshots/v41223-live-minicap.png)

> 소라 팩트체크에서 **타당** 판정된 P0/P1 버그 수정(반박·오탐 5건 `P0-4`·`P1-8`·`P1-9`·`P2-2`·`P2-3` 는 손대지 않음) + 사용자 지시 `"다른캡처들도 수정할부분있으면 수정하자"` + `"홈화면 위에 공지사항은 빼자"` + `"확성기를 빼서 공간 확보하자"` + `"알람에 중요알람 넣고"`.

- **1) P0-1 KRX 정규장 종가 vs NXT 애프터마켓 최종가 분리**
  - 워커 `v1.9.28`: KIS 일별 `stck_clpr`(KRX 정규장 종가)를 코드별 맵 `KIS_KV.krx_close_v1` 에 모은다 — `GET /krx/close?codes=…` 신설, `/stocks/kr` 항목에 `krxClose`·`krxDate`·`listedAt`, `/kis/trend/stock` 에 `krxClose`·`krxDate`·`krxPrevClose`, `/etf/kr` 에 `navDate`. 5분 크론이 15:35 이후·아침에 빈 종목을 조금씩 채운다(1회 최대 12종목).
  - 리포트 지표 `삼성전자`·`SK하이닉스`도 KRX 정규장 종가로(새 수집 기준 185,600원 +4.21%) — 이미 저장된 06:45 리포트는 다음 정기 발행부터 반영.
  - 앱: `KRX_MAP(ml.krxmap.1)` ← 워커 맵. NXT 애프터마켓까지 끝난 뒤에는 네이버 `closePrice`(NXT 포함 186,200)를 헤더에 그대로 쓰지 않고 **KRX 정규장 종가 185,600** 을 헤더·목록·상세 현재가로, **NXT 최종 186,200 (+4.55%)** 은 상세 별도 줄(`.d-nxtf`)·목록 보조 줄(`.r-nxtc`)·기준 칩(`KRX 12/21 종가`)으로 분리. KRX 종가를 아직 모르면 `NXT 마감` 배지로 구분.
- **2) P0-2 지수·미국채 일봉 최신 거래일(12/21) 누락 수정**
  - 국내지수(KOSPI·KOSDAQ·KOSPI200) `chartData` 는 **네이버 일봉 1순위** → CNBC 폴백(이전 CNBC 1순위라 12/18에 멈춤).
  - CNBC 일봉이 하루 늦을 때(아침 .SPX·.NDX·NVDA·@CL.1 등) 상단 시세 `qdate` 로 최신 봉을 병합(`mergeQuoteCandle`) — 같은 날 봉이 있으면 고가·저가·종가 동기화, 없으면 봉 추가(일·주·월·연). 국내주식 일봉 마지막 봉 종가도 KRX 종가로 맞춘다.
- **3) P0-3 연말 캘린더 배지 정규식 수정**
  - `calDayBadge` — 휴장: `휴장`·`holiday` 토큰일 때만 · 배당락: `배당락`·`Ex-dividend` 로 시작할 때만. 12/28 `배당매수` · 12/29 `배당락` · 12/30 `마지막거래` · 12/31 `휴장` · 2027-01-04 `개장` (4개국어 라벨).
- **4) P0-5 코인 목록 — 이상값 격리 · 스테이블 통화별 판정**
  - `STABLE_CUR` USD/EUR/JPY 통화별 집합(EURC→유로/원, JPYC→엔/원) — 이름 정규식 `/스테이블|stable/i` 제거(티커 `STABLE` 오탐 0).
  - 모든 코인에 OKX USDT × 원/달러 교차가격 검사(±5% → `괴리`), 등락 ±30% → `이상값`. 기본 거래대금순에서 이상값·괴리 종목을 하단으로 격리(HOME 302위 · USDS 303위, 1위 BTC).
- **5) P1-2 신규상장 배지 · P1-3 ETF NAV 기준일·괴리율 · P2-4 채권 만기순**
  - `listedAt` 30일 이내 → `신규상장` 배지(예: 인터엑스 480200 · 상장 첫날 +58.50% → 안내 "신규상장 종목이라 등락률이 커요").
  - ETF 행: `NAV (12/21) 82,560 -0.18%` — 상세에 `NAV (12/21 기준)`·`괴리율 (시세 vs NAV)`.
  - 채권 ITEMS: `us3m → us2y → us5y → us10y → us30y`.
- **6) 모든 공유/캡처 카드 기준 일시·자산 배지 통일**
  - `capStamp`/`capAtTxt`/`kstStamp` → `YYYY.MM.DD HH:MM KST`(점 날짜). `오늘의 글로벌 증시 요약` → `2026.12.22 글로벌 증시 요약`, `오늘 주요 일정` → `주요 일정`, 기사 카드 `발행 YYYY.MM.DD HH:MM KST`, 뉴스 카드 부제 절대 시각.
  - `capCell`·`capBasisTxt` — 셀마다 `KRX 12/21 종가 · NXT 186,200` / `현물 · 마감` / `CFD · 실시간` / `크립토 · 24시간` / `선물 · …` 한 줄. 차트 캡처 칩에 `현물`·`선물`·`CFD`·`크립토`. 히트맵 `미국 주식 현물 · …`, D램 `현물가 · 2026.12.21 기준`.
  - `miniCardCanvas`(한강 수온·김프·공포탐욕·VIX·매매동향) — 부제·행에 실제 `기준 YYYY.MM.DD HH:MM KST` + `실시간 수온 · 하천 관측` / `크립토 · 업비트·글로벌·원/달러` / `현물 지수 · CBOE 변동성지수` / 실제 날짜 기준.
  - `v483_report.js` **`cardLabelOf`** — `나스닥100 (US TECH 100 · CFD)` 지표 박스 제목이 `…CF…` 로 잘리던 v4.12.22 티끌 수정(아래 `CFD 실시간` 배지가 구분).
- **7) 공지사항 다이어트 · 홈 배너·헤더 확성기 제거 · 🔔 알림 패널 '중요 알림'**
  - `NOTICES` 40여 건 → **5건**(v4.12.23·v4.12.22·v4.12.18·v4.12.6~7·v4.11.4) 4개국어, 개발 용어 0.
  - 홈 상단 `🎉 공식 도메인 marketlive.kr 정식 오픈` 배너(`#openBanner`) 제거 · 헤더 확성기(`#noticeBtn`) 제거 → 도구 버튼 5개(언어·🔔·검색·📷·↻)만.
  - 🔔 알림 패널 맨 위 `📢 중요 알림` — 최신 5건 제목·요약, 첫 항목 NEW, 탭하면 공지사항 모달. 안 읽은 중요 공지가 있으면 🔔 버튼에 빨간 점(`#alertDot`).
  - README 배포 절에 **패치·공지 규칙** 1줄 추가.
- **버전 4.12.23** — `app.js` v4.12.23 · `v480_widgets.js` 4.12.23 · `v483_report.js` 4.12.23 · `sw.js` `ml-v4.12.23` · HTML/manifest `?v=4.12.23` · **워커 v1.9.28 / site 4.12.23**.
- **검수 `tests/verify_v41223.py`** — 로컬 **PASS 69 · FAIL 0** · 라이브 **PASS 78 · FAIL 0** (모바일 390×844 + PC 1280×800, JS 예외 0, 4xx/5xx 0).

## v4.12.22 📰 리포트 가격 기준 배지(현물 마감·정규장 마감·프리마켓·애프터마켓·CFD 실시간·전일 마감) + 발행 일시 · 🏁 미장 마감 06:10 자동 발행 · 🔗 기사 공유 초단축 s.marketlive.kr (2026-12-22)

![v4.12.22 라이브 — 공유 카드 PNG 1440×1890: 상단 '발행 2026.12.22 06:45 KST · 대상: 12.21(월) 미 정규장 마감 기준', 지표 박스·표 행마다 기준 배지(현물 마감 12.21 · CFD 실시간 06:42 · 정규장 마감 12.21 · 전일 마감 12.21 · 실시간 06:45 · 야간 마감 05:00)](screenshots/v41222-live-report-share.png)
![v4.12.22 라이브 — 미장 장전 리포트 모달(390×844): 헤더 '대상: … 기준' + '발행 2026.12.22 06:45 KST', 지표 카드마다 기준 배지 + 거래일/시각](screenshots/v41222-live-report-uspre-mob.png)
![v4.12.22 로컬 — 홈 시황 리포트 카드: '발행 12.22 06:45' + 요약 '미 증시 (현물 정규장 마감 12.21): …'](screenshots/v41222-local-home-mob.png)

> 사용자 지적 4건을 한 패치에 반영: ① `"미장 장전리포트보니깐 가격이 저번거래 종가인지 현재가인지 아무표시도 없어서 엄청 헷갈려"` ② 06:37 KST `"리포트 미장장전으로 뜨네"` ③ `"리포트 언제 발행됐는지 확실히 표기하면 좋을듯"` ④ `"이런거보면 언제 마감인지 현물인지 선물인지 헷갈리잖아"`.

- **1) 가격 기준 배지 — 지표 31개 전부에 `basis` + `tLabel` + `bkind`**
  - 워커 `rptCollect` 가 CNBC `last_time`(ms)·`curmktstatus`·`ExtendedMktQuote.last_time`(ms), Naver `localTradedAt`(ms), 인베스팅 CFD `t`, KIS 선물 `ts`, 업비트 `trade_timestamp` 를 읽어 기준을 데이터로 판정:
    미국 지수 `.DJI/.SPX/.IXIC/.NDX/.SOX/.VIX` → **`현물 마감`**(방금 마감)·**`현물 전일 종가`**(장전·장외)·**`현물 실시간`**(정규장 중) / 개별주 → `정규장 마감`·`전일 종가`·`정규장 현재가` / 시간외 → `프리마켓`·`애프터마켓` / CFD → `CFD 실시간`·`CFD 마감` /
    국내 → `정규장 마감`·`전일 마감`·`현재가` / 코스피200 선물 → `야간 마감`(05:00 KST)·`야간선물`·`선물 현재가`·`선물 마감`(15:45 KST) / 환율·금리·달러·WTI·BTC → `실시간`·`전일 종가`.
  - 기준 시각: 종가·마감류는 **거래일 `12.21`**, 실시간·프리/애프터류는 **`06:42 KST`**.
  - 모달 지표 카드(`v483_report.js`)에 색 구분 배지 — live 민트(`#34d399`)·ext 시안(`#38bdf8`)·close 앰버(`#fbbf24`)·ref 회색 + 기준 시각. 공유 PNG 카드도 동일 배지(지표 박스 4×2·좌우 표 행마다 `rowWithBadge` — 숫자 폭까지 재서 겹침 0).
  - 본문·요약: `미 증시 (현물 정규장 마감 12.21): 다우 +0.45% …`, `미국 지수 CFD (CFD 실시간 06:42 KST): …`, `시간외 시장 (정규장 → 애프터마켓) (애프터마켓 06:45 KST)`, `한국 증시 (전일 마감 12.21)` — AI 프롬프트·DATA 에도 `기준`·`기준시각`·`기준_규칙` 추가.
- **2) 🏁 미장 마감 정기 발행 16:15 → 16:10 ET(한국 06:10·서머 05:10) + auto/latest 타임 선택 수정**
  - 원인: `rptLatestReport` 가 `recent` **저장(갱신) 순서**의 첫 항목을 최신으로 봤는데, 06:27 KST 에 `uspre` 를 refresh 하며 recent 맨 앞으로 올라가 06:37 에도 `auto` 가 `uspre` 를 반환.
  - 수정: `rptLatestReport` 가 `rptGuessSlot()`(지금 시각 기준 최근 타임) 리포트를 우선 보고 없으면 null → `reportDaily latest` 가 그 자리에서 생성. `rptRecent`/`rptSave` 는 `rptSlotEpoch`(정기 발행 시각 UTC 에폭) 순으로 정렬. `RPT_TYPES.usclose.ny = 16*60+10`, 프론트 `defaultTab` 도 06:10.
  - 실측: `GET /report/daily?type=auto` → **`usclose` 2026-12-21**(이전 `uspre`) · `recent` `[usclose, us2, us1, uspre, close]`.
- **3) 발행 일시 3곳 통일 — 실제 `generatedAt` 그대로 `발행 2026.12.22 06:45 KST`**
  - 홈 시황 리포트 카드: 상단 `발행 12.22 06:45` · 아래 줄 `발행 2026.12.22 06:45 KST · 대상 12.21(월) 미 정규장 마감 기준 · 자동 정리`.
  - 리포트 모달 헤더: `대상: 12.21(월) 미 정규장 마감 기준` + `발행 2026.12.22 06:45 KST · 자동 정리`(제목 바로 아래) · 하단 안내·옛 날짜 배너도 같은 문구.
  - 공유 PNG: 우상단 `발행 2026.12.22 06:45 KST` + 부제 `발행 2026.12.22 06:45 KST · 대상: 12.21(월) 미 정규장 마감 기준 · 수집 수치 자동 정리`(기존 `한국 06:15 (서머 05:15) 발행` 제거 — 대상 거래일과 발행 시각 분리).
- **4) 디테일 — 일정 실제 날짜·헤드라인 말줄임표·CFD 행 이름**
  - 주요 일정 `오늘/내일 06:00` → **`12.22 06:00`**(워커 `evFmt`·모달 `parseEventLine`·PNG 칩), 헤드라인 끝 `......` → `…` 1개(`cleanHl`·`parseHeadItem`·결정형 본문), PNG CFD 행 이름 `나스닥100 (US TECH 100)` + 배지 `CFD 실시간 06:42`(겹침 0).
- **5) 🔗 기사 공유 초단축 `https://s.marketlive.kr/{6자리}` — 연결 전 자동 폴백**
  - 워커: 루트 `/:code` 라우트(`/s/:code` 와 공용 `shortLinkResponse`, `s.marketlive.kr` 호스트는 없는 코드도 처리) · `shortSave` 가 5분마다 `s.marketlive.kr/health` 프로브 → 연결 전엔 기존 `chartlive-proxy.chartlive.workers.dev/s/{code}` 반환, 연결 즉시 `https://s.marketlive.kr/{code}` 자동 전환(깨진 도메인 선전환 0).
  - Cloudflare Pages 프로젝트 **`marketlive-short`**(`shortlink-pages/_worker.js` → 워커 프록시, `/` → 302 marketlive.kr) + 커스텀 도메인 `s.marketlive.kr` 등록(현재 `initializing`). `marketlive.kr` 본체 DNS(가비아 NS·GitHub Pages A)는 **변경 없음**.
  - **가비아 DNS 추가 1줄**: `타입 CNAME` · `호스트 s` · `값 marketlive-short.pages.dev` · `TTL 600` (본체 A/NS 는 건드리지 않음). CNAME→workers.dev 직접 연결은 TLS 실패(HTTP 409/1001)라 Pages 프론트를 거친다.
- **실측(라이브 검수 2026-12-22 06:51 KST, 커밋 `05a8404`)**
  - `GET /report/daily?type=auto` → **`usclose` 2026-12-21**(`12.21 (월) 미장 마감 리포트`, `generatedAt 2026-12-22T06:45 KST`) · `type=latest` 동일 · `recent` `[usclose, us2, us1, uspre, close, pm, noon, pre]`.
  - 지표 31개 100% `basis`·`tLabel`·`bkind` — 나스닥/S&P500/다우/나스닥100/필라델피아 반도체/VIX `현물 마감 · 12.21` / CFD 2종 `CFD 실시간 · 06:42 KST` / 엔비디아·마이크론 등 `정규장 마감 · 12.21` / 시간외 3종 `애프터마켓 · 06:45 KST` / 코스피·코스닥·삼성전자·SK하이닉스 `전일 마감 · 12.21` / 코스피200 야간선물 `야간 마감 · 05:00 KST` / 원·달러·달러인덱스·미 10년물·BTC `실시간 · 06:45 KST` / WTI `전일 종가 · 12.21`.
  - 요약 `미 증시 (현물 정규장 마감 12.21): 다우 +0.45% …` · 본문 `미국 증시 (현물 정규장 마감 12.21)`·`시간외 시장 (정규장 → 애프터마켓) (애프터마켓 06:45 KST)` · 일정 `12.22 06:00 한국 한국 생산자물가지수`.
  - 모달 390×844 — 지표 카드 12개 배지(현물 마감 12.21 · CFD 실시간 06:42 · 애프터마켓 06:45 …) 색 구분 close `rgb(251,191,36)` ↔ live `rgb(52,211,153)` · 카드 기준 줄 넘침 0(pageScroll=client 91/91, 카드 높이 90.1 균일) · 기준 줄 y≥변동줄 bottom · 헤더 `대상: 12.21(월) 미 정규장 마감 기준` + `발행 2026.12.22 06:45 KST · 자동 정리`.
  - 홈 카드 `발행 12.22 06:45` + `발행 2026.12.22 06:45 KST · 대상 12.21(월) 미 정규장 마감 기준 · 자동 정리`(넘침 0, 269/269).
  - 공유 PNG **1440×1890**(usclose) · **1440×1854**(uspre) — 상단 `발행 2026.12.22 06:45 KST` · 부제 `발행 … · 대상: … 기준` · 박스/행마다 배지 · 시간외 컬럼 `정규장 12.21` / `애프터마켓 06:45 KST` · 일정 칩 `12.22 06:00` · **텍스트 겹침 전수 0건**(같은 기준선 구간 교차 0) · `......` 0.
  - 초단축 — `POST /s` → 코드 `uxpfhu`(연결 전 폴백 `chartlive-proxy…/s/uxpfhu`) · 워커 `/s/uxpfhu`·루트 `/uxpfhu` 봇 200 OG / 사람 302 · `marketlive-short.pages.dev/health` 200(v1.9.27) · `marketlive-short.pages.dev/uxpfhu` 봇 200 / 사람 302 · Pages `/` 302 `https://marketlive.kr/` · 알 수 없는 단일 경로 404 JSON 유지.
  - DNS — `marketlive.kr` NS 가비아 3개 · A GitHub Pages 4개(변경 없음) · `s.marketlive.kr` NXDOMAIN(가비아 CNAME 추가 대기). Cloudflare Pages 커스텀 도메인 `s.marketlive.kr` 상태 `initializing`(CNAME 추가 시 자동 인증서 발급).
- **버전 4.12.22** — `app.js` v4.12.22 · `v480_widgets.js` 4.12.22 · `v483_report.js` 4.12.22 · `sw.js` `ml-v4.12.22` · HTML/manifest `?v=4.12.22` · 공지 4개국어(v4.12.22 2줄) · **워커 v1.9.27 · `site 4.12.22`**.
- **검수 `tests/verify_v41222.py`** — 로컬 **PASS 82 · FAIL 0** · 라이브 **PASS 122 · FAIL 0**.

## v4.12.21 📊 매매동향 공유 카드 — 코스피·코스닥·코스피200 선물 3단 누적 선차트 + 글씨체 앱 기본 FONT 원복 (2026-12-21)

![v4.12.21 라이브 — 매매동향 공유 이미지 1080×2520: 상단 시장 3행·거래대금 5컬럼 표 그대로 + 아래 코스피·코스닥·코스피200 선물 3단 시간대별 누적 순매수 선차트](screenshots/v41221-live-trend-share-3charts.png)
![v4.12.21 라이브 — 3단 선차트 확대 크롭: 1단 코스피(09:00~15:30 · 우측 상단 미니 범례 1회) · 2단 코스닥(09:00~15:30) · 3단 코스피200 선물(08:45~15:45)](screenshots/v41221-live-trend-charts-crop.png)
![v4.12.21 로컬 — 코스닥 데이터 없음 → 가짜 선 없이 '데이터 준비 중' 1줄(높이 215px 감소 · 0선 2개)](screenshots/v41221-local-trend-share-nodata.png)

> 사용자 지시: ① `"코스피 코스닥 선물 3가지 넣자"` — 공유 카드 하단을 선택 시장 1개 차트에서 **3시장 3단 선차트**로 확장. ② **"글자는 왜 바꼈지? 글씨체"** — v4.12.20에서 자간을 잇으려 넣은 `FONT_NUM`(Roboto 우선) 때문에 글씨체가 앱과 달라 보인다는 지적 → **앱 기본 폰트 `FONT`(Pretendard 우선)로 100% 원복**, 정렬·칼일치는 `letterSpacing='0px'` + 고정 우측 정렬 앵커로 유지.

- **1) 하단 선차트 → 3단 컴팩트 수급 선차트**
  - **1단 `코스피 · 오늘 시간대별 누적 순매수`** (09:00~15:30) — 우측 상단 미니 범례(개인·외국인·기관) **1회만** 공통 표시.
  - **2단 `코스닥 · 오늘 시간대별 누적 순매수`** (09:00~15:30) · **3단 `코스피200 선물 · 오늘 시간대별 누적 순매수`** (08:45~15:45) — 각 단 높이 `CH_H=110 CSS`, 단 사이 `CHG=18` 대칭, 타이틀→차트 8.
  - 각 차트는 v4.12.20 규칙 그대로: X축 눈금 등간격 · `tx = x + xOf(m)`으로 끝 세로선=끝점 ● `padR 0`(R=410) · Y축 라벨 왼쪽 기준선 `L=22` · 0선/± 눈금 점선 · 각 단 자기 Y범위.
  - **데이터 없는 차트**: 가짜 선·막대 없이 `데이터 준비 중` 1줄(높이 24 CSS) — `miniTrendBars` 제거.
- **2) 데이터 소스 — 캡처 직전 3개 시계열 확보 `ensureTrendIntraAll()`**
  - `miniCapPayload('trend')`가 `charts: [{key:'kospi',...},{key:'kosdaq',...},{key:'fut', fut:true}]` 3단을 생성(장마감 확정치 `trFinalIntra`로 마지막 점 보정 → 상단 3행 숫자와 일치).
  - 캡처 버튼(`#hTrendSec [data-minicap="trend"]`) 클릭 시 이미 메모리(`MKT_TREND.intra`)에 오늘 값이 있으면 **재사용(추가 요청 0)**, 빠진 시장이 있으면 `/kis/trend/market?market=…&days=14`를 `Promise.all`로 병렬 보충 뒤 캡처.
- **3) 글씨체 원복 — `FONT_NUM` 제거 · 앱 기본 `FONT`(Pretendard 우선)**
  - v4.12.20의 전용 `FONT_NUM` 상수 삭제, `miniTrendCard`·`miniTrendChart`의 모든 `g.font`를 `FONT`로 — 다른 공유 카드와 같은 글씨체. `letterSpacing='0px'`·`fontKerning='normal'`·우측 정렬 앵커(182/250/318/386) 그대로.
- **실측(라이브 검수 2026-12-21 22:32, 커밋 `743146f`)**
  - 공유 카드 **1080×2520px** · 0선 3개 y `1401 / 1768 / 2138` px.
  - 1단 코스피 눈금 `168 / 433 / 696 / 1026` px(px/분 편차 0.017) · 끝점 ● 중심 1023.5 vs 끝눈금 1026(1.0 CSS) · 첫 선 172 · Y라벨 22.8 CSS.
  - 2단 코스닥 눈금 `158.5 / 425.5 / 693.5 / 1025.5` · 3단 선물 눈금 `158 / 438.5 / 685.5 / 1025.5`(08:45~15:45) · 세 차트 모두 우측 끝 1029px(삐져나감 0) · 왼쪽/오른쪽 선 픽셀 4,689~5,673.
  - 타이틀 1 `22.0 ↔ 범례 410.0` · 타이틀 2/3 범례 없음(오른쪽 끝 174.4 / 218.8) · 차트→다음 타이틀 `21.2 / 22.0` CSS · 타이틀→차트 `17.4` CSS ×3.
  - 상단 유지: 박스 외곽 `22.4~409.2` · 숫자 5컬럼 우측 끝 간격 `68.4 / 68.0 / 68.4` CSS · 헤더↔숫자 잉크 가장자리 최대 차이 2.0 CSS(NXT 글끝 여유) · 헤더/푸터 기준선·구분선 14 대칭·박스 안쪽 18/24 그대로.
  - `ensureTrendIntraAll` — 3개 보유 시 추가 요청 0 · 코스닥·선물 삭제 시 2건 재요청으로 복원(17ms, 24점/36점) · 실제 버튼 클릭 → 공유 모달 1080×2520 정상 · 데이터 없음 폴백 높이 215px 감소·0선 2개·가짜 선 0.
- **버전 4.12.21** — `app.js` v4.12.21 · `v480_widgets.js` 4.12.21 · `v483_report.js` 4.12.21 · `sw.js` `ml-v4.12.21` · HTML/manifest `?v=4.12.21` · 공지 4개국어(v4.12.21 2줄 — 3단 선차트·글씨체 원복·데이터 준비 중, v4.12.20 이력 유지). **워커 무변경(v1.9.26 · `site 4.12.19`)**.
- **검수 `tests/verify_v41221.py`** — 로컬 **PASS 138 · FAIL 0** · 라이브 **PASS 114 · FAIL 0** (모바일 390×844 + PC 1280×800 + en/ja/zh 4개국어 + 3단 차트 픽셀 실측, JS 예외 0 · 자사/워커 4xx/5xx 0). 리포트: `screenshots/v41221-{local,live}-report.json`.

## v4.12.20 📷 매매동향 공유 카드 전면 정돈 — 거래대금 등간격 5컬럼 표 · 좌우 기준선 L~R · 상하 리듬 24/14/18 · 자간 정상화 (2026-12-21)

![v4.12.20 라이브 — 매매동향 공유 이미지 1080×1783: 거래대금 등간격 5컬럼 표(등락·KRX·NXT·통합) · 좌우 기준선 L~R · 상하 리듬 통일](screenshots/v41220-live-trend-share.png)
![v4.12.20 라이브 — 거래대금 표 확대 크롭: 거래대금 (단위: 조원) · 헤더 등락/KRX/NXT/통합 ↔ 숫자 우측 끝 칼일치 · 통합 골드 강조](screenshots/v41220-live-trend-tv-crop.png)
![v4.12.20 라이브 — 상단 코스피/코스닥/코스피200 선물 3행 크롭: L 기준선 · 3열 L~R 3등분 · 구분선 위/아래 14px 대칭](screenshots/v41220-live-trend-rows-crop.png)

> 사용자 실폰 지적: ① "공유 누르면 거래대금에 … 가격이랑 간격이 안맞아서 뭐가뭔지 모르겠는데" ② "위아래 글 좌우 띄어쓰기 등 엉망인데" — 거래대금 박스만이 아니라 **카드 전체의 좌우 기준선·상하 간격·구분선 여백·자간**을 하나의 규칙으로 다시 그렸습니다.

- **1) 거래대금 박스 → 고정 등간격 5컬럼 표 (헤더 1줄 + 데이터 2줄)**
  ```
  거래대금 (단위: 조원)
            등락         KRX        NXT        통합
  코스피   +2.72%     15.61조     7.44조    23.05조
  코스닥   +1.64%      9.23조     2.50조    11.72조
  ```
  - 박스 외곽 `L~R`(22~410) 안쪽 좌우 패딩 **24px 대칭** · 컬럼 폭 `(388−48)/5 = 68px` 등간격 — `col0` 시장명(left, x=46) · `col1~4` 우측 정렬 앵커 `182 / 250 / 318 / 386` · `통합` 열 골드 `#f1c45a` 굵게(850 13px), 헤더 `통합`도 골드 틴트.
  - `→ 통합` 화살표·행마다 반복되던 `KRX`/`NXT` 글자·`🤝` 이모지 제거 — `거래대금 (단위: 조원)` 타이틀 + 골드 3바 마크.
  - **NXT 미연결/실패**: 빈칸 없이 `—`(뮤트) 표시 — `mode`가 `krx`/`nxt`/`none` 이어도 5컬럼 위치 그대로.
  - **4개국어**: `등락`→`Chg`/`涨跌`/`騰落` (i18n 기존 행 갱신) · `통합`→`Total`/`合计`/`合計` · 단위 `거래대금 (단위: 조원)`→`Turnover (tn KRW)`/`成交额 (万亿)`/`売買代金 (兆)` · `trTvPayload`에 `lblChg`·`unitTitle` 추가.
- **2) 카드 전체 좌우 기준선 `L=PAD(22)` · `R=W−PAD(410)` 통일**
  - 헤더 브랜드(`L`)↔시각(`R`) · 제목/부제(`L`) · 시장 3행 시장명(`L`)·`개인/외국인/기관` 3열 `cx = L + j·inner/3` left 고정 · 박스 외곽 `L~R` · 선차트 타이틀(`L`)↔범례(`R`) · 차트 `L~R`(Y축 라벨 왼쪽 `L` 정렬, 플롯 오른쪽 끝 `R` — `padR 0`) · 안내문(`L`) · 푸터 브랜드(`L`)↔`marketlive.kr`(`R`).
- **3) 상하 리듬 상수화 — 실측 계산으로 그린다**
  - `SEC=24`(섹션 간) · `DIVP=14`(구분선 위/아래 대칭) · `BOXPX=24` / `BOXPY=18`(박스 내부 대칭) · 텍스트 잉크 실제 높이(`measureText().actualBoundingBox*`)로 각 행 블록 높이를 계산해 위/아래 여백이 정확히 같게.
  - 카드 상/하 바깥 여백도 대칭(안쪽 테두리 기준 10.6/10.6 CSS) — 높이는 내용에 맞춘 **다이내믹 1080×1783**.
- **4) 숫자·글자 자간 정상화**
  - 매매동향 공유 카드 전용 `FONT_NUM`(`Roboto` → `Helvetica Neue` → `Liberation Sans` → `Arial` → `Pretendard` → `Apple SD Gothic Neo` → `Noto Sans KR`)으로 라틴·숫자를 먼저 잡고, `g.letterSpacing='0px'`·`g.fontKerning='normal'` 명시 — `+13,015`·`NXT`·`0선` 등이 넓게 벌어져 보이던 문제 해소.
- **5) 유지** — v4.12.19의 선차트 15:30 세로선=끝점 ● 일치 · 3행 구성 · 중복 날짜 제거 · 24H LIVE · 선차트 가드 · 워커 무변경(v1.9.26 · `site 4.12.19`).
- **실측(라이브 검수 2026-12-21 22:18, 커밋 `9aaeb02`)**
  - 공유 카드 1080×1783px · 박스 외곽 22.4~409.2 CSS · 박스 내부 상하 18.0/18.4 · 좌우 패딩 23.6/24.0.
  - 5컬럼 우측 끝 — 헤더 `181.2 / 249.2 / 317.6 / 385.2` · 코스피 `181.2 / 249.6 / 317.6 / 386.0` · 코스닥 동일(최대 차이 **0.8 CSS**) · 컬럼 간격 `68.0 / 68.4 / 67.6` CSS.
  - 시장 3행 구분선 위/아래 `14.4 / 14.4` CSS ×2 · 3행→박스 `24.8` · 박스→차트 타이틀 `24.8` · 푸터 구분선 위/아래 `14.0 / 14.4` · 카드 상/하 여백 `10.6 / 10.6`.
  - 선차트 눈금 `59.2 / 167.4 / 275.4 / 410.2` CSS 등간격 · 끝점 ● 중심 1023.5 vs 15:30 선 1025.5(px) · Y축 라벨 왼쪽 22.4 CSS · NXT 미연결 폴백 `—`(폭 30~31px) 확인.
- **버전 4.12.20** — `app.js` v4.12.20 · `v480_widgets.js` 4.12.20 · `v483_report.js` 4.12.20 · `sw.js` `ml-v4.12.20` · HTML/manifest `?v=4.12.20` · 공지 4개국어(v4.12.20 2줄 — 5컬럼 표·기준선·여백, v4.12.19 이력 유지). **워커 무변경(v1.9.26)**.
- **검수 `tests/verify_v41220.py`** — 로컬 **PASS 124 · FAIL 0** · 라이브 **PASS 101 · FAIL 0** (모바일 390×844 + PC 1280×800 + en/ja/zh 4개국어 + 공유 카드 픽셀 실측, JS 예외 0 · 자사/워커 4xx/5xx 0). 리포트: `screenshots/v41220-{local,live}-report.json`.

## v4.12.19 🌐 '24시간 해외가 (크립토)' + ● 24H LIVE 배지 · 📈 매매동향 선차트 가드 · 📷 공유 카드 칼정렬 (2026-12-21)

![v4.12.19 라이브 — 모바일 홈: 🌐 24시간 해외가 (크립토) · ● 24H LIVE 배지(초록 점 + 골드) · 부제 '평일·주말 24시간 돌아가는 해외 거래소 무기한 선물 기준'](screenshots/v41219-live-home-mob.png)
![v4.12.19 라이브 — PC 1280 홈: 24시간 해외가 (크립토) 카드 헤더·배지·부제](screenshots/v41219-live-home-pc.png)
![v4.12.19 라이브 — 📊 실시간 투자자 매매동향 '오늘(장마감 확정) 09:00~15:30 시간대별 누적 순매수' 선차트 전 구간(25점 · 09:03~15:30)](screenshots/v41219-live-trend-line.png)
![v4.12.19 라이브 — 📷 매매동향 공유 이미지 1080×1560: 거래대금 고정 컬럼(코스피 KRX 15.61조 · NXT 7.44조 → 통합 23.05조) + 선택 시장 선차트(15:30 세로선=끝점 ● 일치) + 시각 1곳](screenshots/v41219-live-trend-share.png)

> v4.12.18(`d440797`)로 먼저 배포한 뒤 사용자 실폰 지적(① 15:30 눈금이 안쪽에 찍혀 선·끝점 ●이 오른쪽 밖으로 삐져나감 ② 날짜 5중복 ③ 거래대금 🤝 이모지 ④ 컬럼·간격 비정렬)을 반영해 **v4.12.19**(`fd025cf`)로 재배포했습니다. 서비스워커 캐시(`ml-v4.12.18`→`ml-v4.12.19`)와 `?v=` 쿼리도 함께 올렸습니다.

- **1) 🌐 해외 시세 브랜딩 개편 — `주말·야간 해외 추정가` → `24시간 해외가 (크립토)` + `● 24H LIVE` 배지 (4개국어)**
  - 제목(4개국어): ko `24시간 해외가 (크립토)` · en `24H Global (Crypto)` · zh `24小时海外价 (加密)` · ja `24時間海外価格 (暗号)` — 단계(정규장·장외·야간) 무관 고정 제목. 아이콘 🌙 → 🌐.
  - 부제 `.ov-tagline`: `평일·주말 24시간 돌아가는 해외 거래소 무기한 선물 기준` (en `24h overseas perpetual futures — weekdays & weekends` · zh `工作日·周末24小时运行的海外交易所永续合约基准` · ja `平日・週末24時間取引される海外取引所の無期限先物基準`).
  - 배지 `.ov-badge.ov-live-badge`: 실시간 수신 중(OKX WS healthy 또는 90초 내 수신) **초록 점(#22c55e·pulse) + 골드 `24H LIVE`**, 실패/대기/수동일 때만 상태 라벨(`지연 수신`·`연결 중`·`연결 대기`·`수동 갱신`) · `ovFeedKey()/ovLiveLabel()/ovLiveChipHtml()/ovPaintLive()` — 카드·상세 시트(`.ovs-state`)·전체화면(`.fs-state`) 공용.
  - 경고 배지 `KRX 공식 시세 아님 · 참고가` 유지 · 정규장 괴리 비교 줄(`≠ … OKX 24시간 해외가`) 유지 · 도움말(`ovref` 4개국어)·`about.html` FAQ("24시간 해외가 (크립토)는 무엇인가요?")·`i18n-data.js` 4키·`refreshHint`·데이터 출처 문구 통일. 과거 `NOTICES` 이력(v4.9.9a~k 등)은 역사 기록 그대로 유지.
  - 헤더 배치: 제목이 길어져 `.ov-badges` 첫 칩으로 옮기고 헤더는 `.ov-h .ov-tg{margin-left:auto}` — 390px에서 제목 말줄임 0px.
- **2) 📈 매매동향 선차트 꼬리 버그 — 원인 규명 + 근본 수정 (프론트 + 워커 v1.9.26)**
  - **원인**: 워커 `kisMarketIntraday`가 잘못된 TR(`FHPPG04650201`)·파라미터(`FID_COND_MRKT_DIV_CODE=U`)로 호출 → KIS `ERROR INVALID FID_COND_MRKT_DIV_CODE`로 **항상 빈 응답**. 즉 선차트는 워커 `intradaySnapshot`이 요청 때마다 네이버 누적치를 Edge Cache(콜로별)에 5분 간격으로 쌓은 스냅샷이 유일한 원천이었고, 늦게 쌓인 콜로는 꼬리 2~3점만 가짐 → 프론트 `MKT_TREND.intra = intra` 통째 교체로 **이미 받은 09:00~14:30 전체가 꼬리 3점에 덮어써짐**.
  - **프론트**: 응답 시계열을 같은 날짜끼리 **hm 유니온 병합**(`trIntraUnion`·짧은/빈 응답이 절대 덮어쓰지 못함·160점 상한) + localStorage `ml.tr.intra.v1`에 당일 보관(`trIntraTodayStore`·새로고침·재진입에도 유지) · `loadMktTrendRun`·`loadFutTrend` 모두 `trIntraApply` 경유.
  - **워커 v1.9.26**: 스냅샷을 **전역 KV + Edge 유니온**으로 읽고 저장(빈 KV에는 첫 콜로 스냅샷을 씨앗으로 저장) · 샘플 간격 4분(크론 5분이 빠짐없이 걸리도록) · **크론(`*/5`)이 장중 5분마다 KOSPI·KOSDAQ 스냅샷 직접 샘플** · 마감 확정 15:30점은 스냅샷이 비어 있어도 저장 · KIS 시간대 TR을 올바른 **`FHPTJ04030000`**(`fid_input_iscd=KSP/KSQ` · `fid_input_iscd_2=0001/1001`)으로 교정해 네이버 실패 시 샘플 보조 원천으로 사용(실측: 개인 -8,740 · 외국인 -4,757 · 기관 +13,015 = 화면 값 일치) · `/health` `v:'1.9.26'` · `site:'4.12.19'`.
  - **라이브 실측**: `/kis/trend/market?market=KOSPI` → snapshot 25점 `0903…1530` · KOSDAQ 24점 `0904…1530` · 부분 3점 응답 시뮬레이션에도 25점 유지 · 재진입 후 25점 유지 · 픽셀 검사(왼쪽 45% 선 색상 3,334px).
- **3) 📷 매매동향 공유 이미지 개편(1080×1560) — 거래대금 2줄 · 선택 시장 선차트 · 다이내믹 높이 · 칼정렬**
  - `miniCapPayload('trend')`: 거래대금 구조화 값(`trTvPayload` — 화면 `#hTurnover`와 같은 `state.krxTv`·`state.nxt`·`trJo` 숫자) · 선택 시장(`sel`/`selName`) · 날짜/배지 · 시간대별 `chart.pts`(병합본 `trEffPts`) · 막대 폴백 `bars`.
  - 거래대금 박스: **고정 컬럼 그리드**(이름 x=PAD+12 · 등락률 PAD+54 · KRX PAD+108/값 우측끝 PAD+174 · NXT PAD+184/값 PAD+248 · → PAD+258 · 통합 PAD+274/값 우측끝 W−PAD−12) · 🤝 이모지 제거 → 골드 3바 마크 + `거래대금 (KRX · NXT · 통합)`. 실측: 등락률 시작 x 192/192px · 통합 우측 끝 x 994/994px.
  - 선차트: 09:00~15:30(선물 08:45~15:45) · Y축 ±눈금·0선·점선 가이드 · X축 09:00·11:00·13:00·15:30 **`tx = x + xOf(m)` 오프셋 수정**(이전엔 x 오프셋 누락으로 15:30 세로선이 55px 왼쪽에 찍혀 선·끝점 ●이 오른쪽 밖으로 삐져나옴) · padR 6 · 실측 눈금 x 171/428.5/688.5/1010.5px 등간격 · 끝점 ● 중심 1008.5 vs 15:30 선 1010.5px(≤2.5px) · 삐져나감 0.
  - 시장 3행: 우측 중복 날짜 제거(상단 헤더 `2026-12-21 21:52 KST` + 부제 `(억원) · 12.21 기준 · 장마감`에만) · 개인/외국인/기관 3열 `cx = PAD + j·inner/3` 고정 · 62px 블록 등간격 · 섹션 리듬 14px · 푸터는 브랜드만(`noStamp`) · 콘텐츠 높이에 맞춘 **다이내믹 높이 1080×1560**(이전 빈 여백 130px+ 제거, 최대 연속 공백 67px).
- **4) 버전 · 공지 · 검수**
  - 버전: `app.js` v4.12.19 · `v480_widgets.js` 4.12.19 · `v483_report.js` 4.12.19 · `sw.js` `ml-v4.12.19` · HTML/manifest `?v=4.12.19` · 공지 4개국어(v4.12.19 2줄 — 공유 이미지 칼정렬, v4.12.18 이력 유지).
  - 워커 무변경 유지 항목: SEO 자산·`v480_widgets.css`·`v483_report.css` diff 0 · SVG 아이콘(`__ML_ICONS`) · 루나·레오 19.9초 루프(luna 472,430B · leo 360,003B) · 기도 제출 자리 · 선물 괄호 티커 · KRX·NXT 거래대금 스트립(`#hTurnover`·`trTurnoverHtml`·`paintTurnover`)·`/nxt/market` 모두 그대로.
  - 검수 `tests/verify_v41218.py`(v4.12.19 대상): **로컬 PASS 106 · FAIL 0** · **라이브 PASS 84 · FAIL 0** (모바일 390×844 + PC 1280×800 + en/ja/zh 4개국어 + 상세 시트·도움말·about + 선차트 가드·재진입·캡처 픽셀/정렬 검증, JS 예외 0 · 자사/워커 4xx/5xx 0). 리포트: `screenshots/v41219-{local,live}-report.json`.

## v4.12.17 🤝 코스피·코스닥 KRX / NXT / 통합 거래대금 — 워커 v1.9.25 (2026-12-21)

![v4.12.17 라이브 — 모바일 홈: 실시간 투자자 매매동향 카드 안 코스피·코스닥 KRX / NXT / 통합 거래대금 스트립](screenshots/v41217-live-home-mob-turnover.png)
![v4.12.17 라이브 — PC 1280 홈: 코스피 KRX 15.61조 · NXT 7.44조 → 통합 23.05조 / 코스닥 KRX 9.23조 · NXT 2.50조 → 통합 11.72조](screenshots/v41217-live-home-pc-turnover.png)

- **1) 워커 v1.9.25 — 🆕 `/nxt/market` (넥스트레이드 시장 전체 거래대금)**
  - 넥스트레이드 공식 사이트 내부 API `POST https://www.nextrade.co.kr/menu/refreshMarketData.do` (폼 바디 `scLanguageSe=kor` · 브라우저 `User-Agent` + `Referer: https://www.nextrade.co.kr/main.do` + `X-Requested-With: XMLHttpRequest`)를 워커에서 중계합니다. **Cloudflare Worker IP에서 POST 성공 확인** — 대안·폴백 불필요.
  - 파싱: `stkVO.totalAccTrval`(코스피) · `ksqVO.totalAccTrval`(코스닥) · `totalVO.totalAccTrval`(합계) · `stkVO.nowDd`/`nowTime` · `currentFluc.creTime`/`allDt` · `stkVO.totalIsuCnt`/`ksqVO.totalIsuCnt`. 값은 **NXT 프리(08:00~08:50)+메인(09:00~15:20)+애프터(15:40~20:00) 합산** · 원 단위.
  - 캐시: Edge Cache **30초**(장외 180초) + 직전 성공값 메모리/Edge 폴백(`stale:true`). 실패 시 **가짜 숫자 없이** 200 `{ ok:false, error }` (콘솔 오류 0).
  - **라이브 실측**(2026-12-21 21:05 KST): `{"ok":true,"kospi":{"v":7442540157165,"isu":334},"kosdaq":{"v":2497563086990,"isu":260},"total":9940103244155,"dd":"20261221","time":"2055","creTime":"200000","allDt":"2026-12-21 20:00"}` → **코스피 7.44조 · 코스닥 2.50조 · 합계 9.94조** · `total == kospi + kosdaq` 확인.
  - 부가: `/nxt/market?daily=YYYYMMDD` → NXT 마감 후 **일별 확정 기록**(`dailyInfo/dailyInfoList.do`). 실측 20261221: 프리 1.9338조 · 메인 6.8677조 · 애프터 1.1386조 = **9.9401조**(594종목) — 08:25 장전 리포트의 전일 확정 거래대금용(일별 페이지는 코스피/코스닥 구분 없음).
  - `/health` → `v: '1.9.25'` · `site: '4.12.17'` · `feats`에 `'nxt/market'` 추가.
- **2) 일일 리포트 — `facts.turnover` (KRX / NXT / 통합 · 슬롯별 기준 라벨)**
  - `rptNaverQuotes('index')`가 버리던 `accumulatedTradingValueRaw`를 `tv`(원) · `at`으로 살렸습니다.
  - `rptCollect`: NXT 조회 성공 시 `facts.turnover = { slot, date, label, kospi:{krx,nxt,total}, kosdaq:{krx,nxt,total}, nxtTotal, total, stale }` 추가 · `coverage.nxt`/`coverage.turnover`.
  - **15:40 마감 슬롯(`close`)**: `15:40 기준 · KRX(정규장 마감+시간외 진행)·NXT(프리+메인+애프터 진행) 중간 집계 — 최종 확정은 20:00 이후` (기준일이 같으면 합산). **08:25 장전 슬롯(`pre`)**: NXT 프리마켓이 시작돼 기준일이 달라지면 `nxtDaily(전일)`로 **전일(20:00) 마감 확정** — KRX(정규+시간외+애프터) + NXT 전체(프리+메인+애프터 · 시장 구분 없음). 실패 시 KRX만 + 실패 라벨.
  - AI 데이터(`거래대금_KRX_NXT_통합`) · 결정형 리포트(`거래대금` 불릿) · `rptEnsureSections` 보강까지 연결. **dry 실측**: `close`(20261221) → 15:40 라벨, `pre`(20261222) → `kospi {krx:15608180000000, nxt:7442540157165, total:23050720157165}` · `kosdaq {krx:9226386000000, nxt:2497563086990, total:11723949086990}` · `total: 34774669244155`(34.77조) — 본문 `거래대금` 문단 확인.
- **3) 프론트엔드 v4.12.17 — 홈 `#hTrendSec`(📊 실시간 투자자 매매동향) 카드 안 거래대금 스트립**
  - **KRX(추가 호출 0)**: 이미 5초마다 받는 네이버 지수 polling의 `accumulatedTradingValueRaw`(코스피·코스닥)를 `state.krxTv`에 저장 — 기준은 **정규장(09:00~15:30)+시간외 종가매매+KRX 애프터마켓(16:00~20:00) 당일 전체**.
  - **NXT**: 워커 `/nxt/market`을 **30초**(장외 180초) 간격 폴링 → `state.nxt`. 기준일이 KRX와 다르면 합산하지 않고, 실패해도 화면 깨짐 없이 **KRX만 + `NXT 연결 대기`**(가짜 숫자 0).
  - **배치**: `trSelRow()` 바로 아래 `#hTurnover` — 코스피/코스닥 각 1줄: `코스피 +2.72% | KRX 15.61조 · NXT 7.44조 → 통합 23.05조`(통합 골드) / `코스닥 +1.64% | KRX 9.23조 · NXT 2.50조 → 통합 11.72조` + 작은 회색 안내 1줄 `KRX(정규+시간외+애프터) · NXT(프리+메인+애프터) 기준 · 언론 15:30 정규장 보도치와 다를 수 있어요`. `paintHome()`에서 KRX는 5초마다 제자리 갱신.
  - **디자인**: 다크+골드 톤(기존 변수), v4.12.13 SVG 아이콘 통일 CSS 유지, `.trt`(10px 라운드 · var(--card-2)) — 행 높이 **18px** · `nowrap` · 넘침 0.
  - **4개국어**: `통합` → Total/合计/合計 · `조` → tn/万亿/兆 · `NXT 연결 대기` · 안내 1줄 4개국어(`i18n-data.js`). `?` 도움말(`trend`)에 거래대금 기준 설명 보강(4개국어). 공지사항 v4.12.17(4개국어 2줄).
  - **실측(라이브)**: 모바일 390×844 — 스트립 366px 안 · 행 18px · 넘침 0 · 아이템 겹침 **0px²** · 시장↔금액 간격 6px · 글자 11.24px. PC 1280×800 — 동일 2줄 · 넘침 0 · 겹침 0px². 4개국어(en/ja/zh) 로컬 실측 모두 1줄·겹침 0px².
  - **NXT 실패 폴백 검수**: `/nxt/market`을 `{ok:false}`로 대체 → `KRX 15.61조 NXT 연결 대기` 2줄 · 통합/가짜 숫자 0 · JS 예외 0.
- **버전 4.12.17** — `app.js`·`v480_widgets.js`·`v483_report.js`·`sw.js` `ml-v4.12.17` · 전 `?v=4.12.17` · 공지사항 최상단 v4.12.17. **워커 v1.9.24 → v1.9.25** · **v4.12.16(a3b6311) 대비 SEO 자산·`v480_widgets.css`·`v483_report.css` diff 0 · v4.12.13 SVG 아이콘 · v4.12.14 루나·레오 19.9초 루프 자산 · v4.12.15 기도 자리 · v4.12.16 선물 괄호 티커 1줄 유지**.
- **검수 `tests/verify_v41217.py`** — 로컬 **PASS 81 · FAIL 0** · 라이브 **PASS 60 · FAIL 0**(2026-12-21 21:17~21:18, `https://marketlive.kr/` · 커밋 `b4bf8bb`) · JS 예외 0 · 자사/워커 4xx/5xx 0 — 결과 `screenshots/v41217-local-report.json` · `v41217-live-report.json`.
  - 스크린샷: `v41217-local-home-mob-turnover.png` · `v41217-live-home-mob-turnover.png` · `v41217-local-home-pc-turnover.png` · `v41217-live-home-pc-turnover.png`.

## v4.12.16 📈 미국 지수 CFD 4종 목록 제목에 인베스팅 괄호 티커 복원 — 390px 한 줄 고정 (2026-12-21)

![v4.12.16 라이브 — 시장 → 선물: S&P500 (US 500)·나스닥100 (US TECH 100)·다우 (US 30)·러셀2000 (US 2000) 한 줄 제목 + [CFD] 실시간 두 줄 카드](screenshots/v41216-live-fut-list.png)

- **1) 📈 목록 제목에 인베스팅닷컴 괄호 티커 복원** — 제보 "아 근디 us30 us tech100 이런건 있어야해 괄호해서 그래야 인베스팅닷컴이랑 같은 종목인지 알지":
  - `시장 → 선물` 미국 지수 CFD 4종 `listName`(4개국어)에 괄호 티커를 다시 붙였습니다: **`S&P500 (US 500)` · `나스닥100 (US TECH 100)` · `다우 (US 30)` · `러셀2000 (US 2000)`**. 다른 언어도 같은 형식 — English `S&P 500 (US 500)`·`Nasdaq 100 (US TECH 100)`·`Dow (US 30)`·`Russell 2000 (US 2000)`, 中文 `标普500 (US 500)`·`纳斯达克100 (US TECH 100)`·`道琼斯 (US 30)`·`罗素2000 (US 2000)`, 日本語 `S&P500 (US 500)`·`ナスダック100 (US TECH 100)`·`ダウ (US 30)`·`ラッセル2000 (US 2000)`. `· CFD` 접미사는 붙이지 않았습니다(부제에 `[CFD]` 배지가 이미 있음).
  - **무조건 1줄 고정**: CFD 카드는 `.r-name.fit` — `white-space:nowrap` + `overflow:visible` + `text-overflow:clip` (말줄임 `…`·줄바꿈 없음), `wrap`(2줄) 제외. 폰트만 미세 조정해 390px 폰에서도 가장 긴 `나스닥100 (US TECH 100)`까지 잘리지 않고 들어가게 실측했습니다.
  - **실측(390×844)**: 제목 높이 **21.00px**(코스피200 선물 21.72px — 같은 한 줄 리듬) · `나스닥100 (US TECH 100)` 글자 **13.48px**(CSS 12.6px × 헤드리스 모바일 글자 자동 확대 1.0703 · `line-height:21px`) · 텍스트 폭 153.02px · 오른쪽 여유 **4.98px** · 스파크라인/가격 겹침 **0px²** · 줄바꿈 0 · 말줄임 0 · `scrollWidth = clientWidth = 153`.
  - 다른 언어(가장 긴 `Nasdaq 100 (US TECH 100)`도 여유 ≥ 2px): English 11.77px·여유 3.39px · 中文 11.56px·여유 5.34px · 日本語 11.13px·여유 7.69px — 4개국어 모두 1줄·겹침 0px².
- **2) 📋 목록 부제 중복 코드 제거 (1줄)** — 제목에 `(US 500)` 등이 들어왔으므로 CFD 카드 부제의 `r-tk`(US 500·US TECH 100·US 30·US 2000)를 숨겨 **`[CFD]` 배지 + `실시간`(또는 `마감`)** 만 표시. 다른 선물 카드(`코스피200 선물`: `KRX K2F 3월물 야간`)는 그대로. 카드 높이 **60.44px** = 코스피200 선물 60.44px (차이 0.0px × 4종 · 부제 높이 15.72px 동일).
- **3) 📄 상세 시트 헤더/통계/차트 푸터/AI/리포트** — 기존대로 정식 이름 **`S&P500 (US 500 · CFD)` / `나스닥100 (US TECH 100 · CFD)` / `다우 (US 30 · CFD)` / `러셀2000 (US 2000 · CFD)`** + 부제 `US 500 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS`, 통계 `기준 인베스팅닷컴 CFD 기준`·`출처 인베스팅`·`갱신 HH:MM:SS`, 차트 푸터·안내문·AI 컨텍스트·리포트 문구 유지.
- **버전 4.12.16** — `app.js`·`v480_widgets.js`·`v483_report.js`·`sw.js` `ml-v4.12.16` · 전 `?v=4.12.16` · 공지사항 최상단 v4.12.16(4개국어 2줄). **워커 변경 없음(v1.9.24 유지)** · **v4.12.15(c03f1d5) 대비 SEO 자산·`v480_widgets.css`·`v483_report.css` diff 0 · v4.12.13 SVG 아이콘 통일 · v4.12.14 루나·레오 19.9초 심리스 루프 자산 · v4.12.15 기도 제출 자리 유지 그대로**.
- **검수 `tests/verify_v41216.py`** — 로컬 **PASS 45 · FAIL 0** · 라이브 **PASS 45 · FAIL 0**(2026-12-21 20:15, `https://marketlive.kr/` · 커밋 `bfd3c7c`) · JS 예외 0 · 자사 4xx/5xx 0 — 결과 `screenshots/v41216-local-report.json` · `v41216-live-report.json`.
  - 스크린샷: `v41216-local-fut-list.png` · `v41216-live-fut-list.png`.

## v4.12.15 🙏 기도 제출 예배당 순간이동 버그 수정 + 📈 미국 지수 CFD 4종 카드 2줄 다이어트 (2026-12-21)

![v4.12.15 라이브 — 시장 → 선물: 미국 지수 4종이 S&P500·나스닥100·다우·러셀2000 한 줄 제목 + [CFD] US 500 실시간 두 줄로 코스피200 선물과 같은 높이](screenshots/v41215-live-fut-list.png)
![v4.12.15 라이브 — 트레이딩룸에서 기도 제출 후에도 그 자리 유지: 트레이딩룸 3D 화면 + 캐릭터 말풍선 '기도가 등록됐어요 🙏'](screenshots/v41215-live-trading-stay.png)

- **1) 🐛 기도 제출 시 예배당 강제 순간이동 수정** — 제보 "다른데(트레이딩룸·법당·한강·하와이·길바닥·화성 등)서 기도제목 적으니 예배당으로 순간이동하는데?":
  - 원인: `v480_widgets.js` `__ML_SPACES.ceremony()` 가 현재 공간(`W.cur`)을 확인하지 않고 **무조건 `switchTo('church')`** 로 예배당에 데려가고 예배당 기도 연출을 실행. 기도매매 전광판 `send()` 가 기도 제출 성공 뒤 이 함수를 호출해, 다른 공간에서 기도를 올리면 3D 공간이 예배당으로 바뀌었습니다.
  - 수정: `W.cur === 'church'` 일 때만 기존대로 `acts.church.ceremony()` (기도 연출). 다른 6개 공간에서는 **`switchTo` 없이 현재 공간 그대로** — 그 자리 캐릭터 위 말풍선 `기도가 등록됐어요 🙏` (`prDoneBub` 4개국어)로 가볍게 축하하고, 기존 `🕯️ 기도가 하늘로 올라갔어요` 토스트·기도 이펙트는 그대로.
  - 전수 확인: 소스에 `switchTo('church')`·`setSpace('church')` 잔존 0 · 기도 제출 `send()` 에 스크롤·카메라 리셋 없음(3D 카메라 동일 · 페이지 스크롤 동일).
  - **실측(라이브 390×844)**: 트레이딩룸에서 기도 폼 제출 → 공간 `trading` 유지(탭 `trading` 만 ON) · 예배당 `praying false` · 트레이딩룸 말풍선 `기도가 등록됐어요 🙏` · 카메라 `{yaw:0,pitch:0,zoom:1,heading:3.142,dist:6.91,el:0.34}` 동일 · 스크롤 125→125. 법당·한강·화성·하와이·길바닥 모두 `ceremony()` 후 공간 유지 + 말풍선. 예배당에서는 `praying false→true`(`prayT 4.8`) 정상.
  - 검수에서는 실제 공개 기도 글이 남지 않도록 `/prayer/add`·`/prayer/list` 요청을 가짜 응답으로 대체해 제출 흐름만 검증했습니다.
- **2) 📈 시장 → 선물 미국 지수 4종 카드 2줄 다이어트** — 제보 "너무 과한 느낌인데..." + "괄호안에 CFD는 빼도 되지 않을까?":
  - 목록 카드 제목(1줄 고정, 줄바꿈 0): **`S&P500` · `나스닥100` · `다우` · `러셀2000`** — 배지 `[CFD]` 와 중복이라 CFD 표기 생략 (`listName` 4개국어 · `nmList`).
  - 목록 카드 부제(1줄, 다른 선물과 같은 높이): **`[CFD]` + `US 500` / `US TECH 100` / `US 30` / `US 2000` + `실시간`(또는 `마감`)**. 노란 긴 `인베스팅닷컴 CFD 기준 · HH:MM:SS` 배지는 목록에서 제거.
  - 긴 출처·기준 시각은 **상세 시트 헤더(정식 이름 `S&P500 (US 500 · CFD)` + `US 500 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS`) · 상세 통계(기준/출처/갱신) · 차트 푸터 · AI 컨텍스트 · 리포트**에만 유지.
  - **실측(라이브 390×844)**: 4종 제목 높이 21.72px = 코스피200 선물 21.72px · 부제 높이 15.72px = 15.72px · **카드 높이 60.44px = 코스피200 선물 60.44px (차이 0.0px × 4종)** · 목록에 `인베스팅닷컴 CFD 기준` 텍스트 0건 · `.r-cfd` 0개.
- **버전 4.12.15** — `app.js`·`v480_widgets.js`·`v483_report.js`·`sw.js` `ml-v4.12.15` · 전 `?v=4.12.15` · 공지사항 최상단 v4.12.15(4개국어 2줄). **워커 변경 없음(v1.9.24 유지)** · **v4.12.8 SEO 자산·v4.12.13 CSS 3파일 diff 0 · v4.12.14 루나·레오 19.9초 심리스 루프 자산 유지**.
- **검수 `tests/verify_v41215.py`** — 로컬 **PASS 48 · FAIL 0** · 라이브 **PASS 48 · FAIL 0**(2026-12-21 19:43, `https://marketlive.kr/` · 커밋 `4784919`) · JS 예외 0 · 자사 4xx/5xx 0 — 결과 `screenshots/v41215-local-report.json` · `v41215-live-report.json`.
  - 스크린샷: `v41215-local-fut-list.png` · `v41215-live-fut-list.png` · `v41215-local-trading-stay.png` · `v41215-live-trading-stay.png`.

## v4.12.14 🎞️ 루나·레오 페이드 0% · 점프 0% 19.9초 연속 루프 (2026-12-21)

![v4.12.14 라이브 — PC 홈 AI 증시비서 카드: 루나 19.9초 연속 루프](screenshots/v41214-live-home-pc.png)
![v4.12.14 라이브 — 모바일 트레이딩룸 3D 홀로그램: 루나 19.9초 연속 루프](screenshots/v41214-live-mob-tr.png)

- **1) AI 증시비서 `루나`·`레오` 심리스 영상 교체 — 페이드 0%·점프 0% 19.9초 연속 루프**:
  - `downloads/luna-live-final.mp4` → `assets/luna-seamless.mp4` (**472,430B · 19.9167s · 478프레임**, sha256 `64a6f5f0…` 일치)
  - `downloads/leo-live-final.mp4` → `assets/leo-seamless.mp4` (**360,003B · 19.9167s · 478프레임**, sha256 `393ac9dc…` 일치)
  - 480×854 · 24fps · H.264 Main `yuv420p` · 무음 · 손 인사 → 고개 갸웃 미소 → 설명 제스처 → 자연스러운 복귀 흐름.
  - 첫↔끝 프레임 평균 절대 차이 **루나 2.10 · 레오 1.49**(0~255) — 페이드·점프 없는 루프 경계. `talk` 오버레이(`luna-talk.mp4`·`leo-talk.mp4`)와 포스터는 기존 유지.
  - 홈 AI 증시비서 카드(`<video loop>`)와 개미놀이터 트레이딩룸 3D 홀로그램(`VideoTexture`) 모두 새 자산을 `?v=4.12.14`로 재생.
- **버전 4.12.14** — `app.js`·`v480_widgets.js`·`v483_report.js`·`sw.js` `ml-v4.12.14` · 전 `?v=4.12.14` · 공지사항 최상단 v4.12.14(4개국어 2줄). **v4.12.13 SVG 아이콘 버튼 통일(CSS 3파일) · 워커 v1.9.24 · v4.12.8 SEO 자산(`robots.txt`·`sitemap.xml`·`og-share.png`·IndexNow 키) diff 0**.
- **검수 `tests/verify_v41214.py`** — 로컬 **PASS 53 · FAIL 0** · 라이브 **PASS 53 · FAIL 0**(2026-12-21 19:22, `https://marketlive.kr/` · 커밋 `a5646e0`) · JS 예외 0 · 자사 4xx/5xx 0 — 결과 `screenshots/v41214-local-report.json` · `v41214-live-report.json`
  - 홈(PC 1280×800 / 모바일 390×844): 루나·레오 `<video>` `src` `*-seamless.mp4?v=4.12.14` · `duration 19.917s` · `loop=true` · `currentTime` 전진(1.3s에 +1.30~1.31s) · 루나 루프 경계 끝→처음 복귀 확인.
  - 3D 트레이딩룸: 3D 홀로그램 `luna-seamless.mp4?v=4.12.14` (`19.917s`) · `VideoTexture` 재생 · 방 왕복 2회 모두 나갈 때 video 0장·GL live 1 → 돌아와 video 2장·GL live 1 유지.

## v4.12.13 🎯 3D 상단 버튼 3종(? ⛶ 🔊) · 무대 안 📷 · 전 화면 아이콘 버튼 인라인 SVG 통일 (2026-12-21)

![v4.12.13 라이브 — 3D 상단 [?][⛶][🔊] 3버튼 + 무대 안 📷 촬영 버튼 확대 크롭 (같은 32×32 둥근사각 10px · 1.8px SVG)](screenshots/v41213-live-tr-btns-crop.png)
![v4.12.13 라이브 — 모바일 트레이딩룸 3D: 3버튼·촬영 버튼 통일 · 루나 이름표 겹침 0](screenshots/v41213-live-mob-tr.png)
![v4.12.13 라이브 — 상세 시트 차트 툴바: 📷·⛶·✏️·⟳ 인라인 SVG · 중심선 0px](screenshots/v41213-live-market-chart.png)
![v4.12.13 라이브 — 개미놀이터 기도매매 전광판 상단(도움말·새로고침·공유 아이콘 SVG)](screenshots/v41213-live-prayer.png)

- **1) 3D 상단 도구 3버튼 `[ ? ] [ ⛶ ] [ 🔊/🔇 ]` 완벽 통일 — 개미놀이터 전 7맵 공통**:
  - 제보: "물음표, 전체화면, 사운드 아이콘 뭐가 이상하지 않아? … 정렬위치도 안맞고 겉에 네모는 겹치고" — 기존엔 `?`(18px 원형 테두리) · `⛶`(28×22 둥근사각) · `🔊`(OS 이모지 메가폰)가 제각각 크기·모양에 `.w480-sp-tools` 바깥 테두리까지 겹쳐 **이중 네모**로 보였습니다.
  - 수정: 공용 아이콘 세트 `window.__ML_ICONS` / `window.__ML_SVG` (**viewBox 24 · 단일 굵기 1.8px · round cap/join** · 23종) 신설 → `?` · 전체화면(모서리 4괄호) · 소리/음소거(스피커) · 닫기(✕) · 카메라 · 새로고침 · 리셋 · 연필 · 회전 · 화살표 · 주사위 · 방패 · 별 · 정렬 · 확대/축소 · 메가폰.
  - 3버튼 모두 **32×32 · `border-radius:10px` · 같은 `border:1px solid rgba(241,196,90,.42)` · 같은 `background:rgba(255,205,110,.10)` · `display:inline-flex; align-items:center; justify-content:center`** · 아이콘 18px · `.w480-sp-tools` 겉 테두리/배경 제거 · **`gap:6px`**.
  - 전체화면(`.w480-sp-world.fs`)에서도 같은 32×32(예전 26px/24px 덧씌움 제거) · 전체화면 닫기 버튼은 `✕` SVG로 바뀝니다.
  - **무대 안 `📷` 촬영 버튼(`.w480-cap-instage`)** 도 같은 32×32 둥근사각 10px · 같은 테두리/배경 · 카메라 SVG(18px)로 통일(기존 30px 검은 원 + 컬러 이모지). 트레이딩룸은 ● LIVE 배지 아래 `top:33px` · 전체화면 `top:36px` 유지.
  - **실측(라이브 390×844, 7맵 전부 동일)**: `getBoundingClientRect()` — 3버튼 `32×32` · **높이·너비·Y중심선 차이 0px** · **겹침 0px²** · **간격 6px/6px 일정** · SVG 중심↔버튼 중심 오차 **0px** · 바깥 테두리 0px · 무대 안 📷 `32×32` · 같은 테두리/배경 · SVG 중심 오차 **0px** · 루나 이름표 ↔ 📷/LIVE 겹침 **0px²** 유지.
- **2) 앱 전체 주요 화면 아이콘 버튼 전수 통일** ("다른버튼들도 확인") — OS 이모지·기호 단독 버튼을 전부 같은 1.8px 인라인 SVG 세트로 교체(정적 치환 **120곳** + 동적 `?` 도움말 자동 채움):
  - **상단 헤더**: 공지 `📢` → 메가폰 SVG · 검색/알림/캡처/새로고침/언어 SVG `stroke-width` 전부 1.8로 통일 · 배너 닫기 `✕` SVG.
  - **홈**: `📷 캡처`(4화면 공통) · `📷` 미니 캡처(공포·탐욕/VIX/매매동향/한강/김치) · `↻` 새로고침 · `⇅ 순서 편집` · `?` 도움말 전부(정적 15 + 동적 20).
  - **시장·상세 시트**: `⇅` 순서 편집 · 정렬 행 `↑↓` · 상세 헤더 별/닫기 SVG · 차트 툴바 `📷`·`⛶`·`✏️`·`⟳` SVG · 검색 지우기 `✕`.
  - **뉴스·캘린더**: `↻ 새로고침`(2) · `◀ ▶` 월 이동 SVG · 기사/일정/현물가/히트맵 모달 캡처 `📷`·닫기 `✕` SVG.
  - **개미놀이터·3D 7맵**: 공통 도구 3버튼 + 무대 안 📷 · 미니게임/감시창/루나/말씀함/앨범 닫기 `✕` · 주사위·관리자(방패)·뒤로가기(‹) · 확대/축소(＋/−/←/→/↺) · 모니터 기본값(★/↺) · 사주·뱃지 캡처 `📷`.
  - **설정·모달**: `?` 도움말 · 알림 설정 닫기/삭제 · AI 리포트 공유 `📷` · 시황 리포트 닫기 `✕`·카드 저장 `📷` · 알림/기록 삭제.
  - `mlHelpInit()` → `mlHydrateHelp()` + `MutationObserver` 로 나중에 그려지는 `?` 버튼까지 SVG로 자동 채움 · 문맥 아이콘(🙏 기도·🍜 라면 등 라벨 이모지)은 내용으로 유지.
- **버전 4.12.13** — `app.js`·`v480_widgets.js`·`v483_report.js`·`sw.js` `ml-v4.12.13` · 전 `?v=4.12.13` · 공지사항 최상단 v4.12.13(4개국어 2줄). **워커 변경 없음(v1.9.24 유지)** · **v4.12.8 SEO 자산(`robots.txt`·`sitemap.xml`·`og-share.png`·IndexNow 키) diff 0**.
- **검수 `tests/verify_v41213.py`** — 로컬 **PASS 74 · FAIL 0** · 라이브 **PASS 74 · FAIL 0**(2026-12-21 19:14, `https://marketlive.kr/` · 커밋 `3cb7e3a`) · JS 예외 0 · 자사 4xx/5xx 0 — 결과 `screenshots/v41213-local-report.json` · `v41213-live-report.json`
  - 화면 점검 **16곳** · SVG 아이콘 버튼 **229개** · 남은 OS 이모지 아이콘 버튼 **0개** (홈 25 · 시장 4 · 시트 차트 9 · 개미놀이터 전광판 12 · 3D 7맵 각 12 · 뉴스 4 · 캘린더 6 · 설정 28 · 리포트 모달 30 · 히트맵 모달 27).
  - 크롭 `v41213-live-tr-btns-crop.png` 에 상단 도구 3버튼과 무대 안 📷 를 확대해 함께 확인.
  - 정적: 소스 5개 파일에 남은 단독 기호/이모지 아이콘 버튼 0 · `index.html` 인라인 SVG `stroke-width` 66개 전부 1.8.

## v4.12.12 🖥️ PC 홈 리포트 카드 빈공간 수정 + 📷 트레이딩룸 3D 이름표 겹침 수정 (2026-12-21)

![v4.12.12 라이브 — PC 홈: 리포트 카드가 내용 높이에 맞게 단정하게 + 핵심 지표 칩 6개·요약 2줄](screenshots/v41212-live-home-pc.png)
![v4.12.12 라이브 — 모바일 홈(리포트 카드 기존 그대로 · 칩·추가줄 숨김)](screenshots/v41212-live-mob-home.png)
![v4.12.12 라이브 — 모바일 트레이딩룸 3D: 📷 버튼 왼쪽으로 비켜 앉은 '루나 · AI 비서' 이름표(겹침 0)](screenshots/v41212-live-mob-tr.png)

- **1) PC(1280×800) 홈 — 왼쪽 `마켓라이브 시황 리포트` 카드가 오른쪽 `AI 증시비서 루나` 카드 높이(453px)에 억지로 늘어나 가운데가 시커멓게 비던 문제**:
  - 원인: `#v480HomeTopSlot` 2열 그리드 `align-items:stretch` + `.w483-bn-sum` 의 `margin:auto 0` → 요약 한 줄이 카드 한가운데에 떠서 위아래 152px 씩 빈 공간(실측: 카드 453px · 요약 margin 152.95px).
  - 수정: 그리드 **`align-items:start`** · 요약 `margin:0` · `line-clamp:2` — 카드가 내용 높이에 맞춰 선다(실측 **300px** · 아래 빈 여백 16px=패딩 · 자식 사이 최대 간격 12px · `min-height`/`height:100%` 없음).
  - **PC 넓은 화면 전용 내용 채움**: 최신 리포트의 **핵심 지표 칩 6개**(코스피 · 코스닥 · 코스피200 선물 · 나스닥100 선물 · S&P500 선물 · 필라델피아 반도체 — `/report/daily?type=latest` `metrics` 값·등락 색 그대로) + **요약 2줄**(`summary[1]` 미 선물 실시간 · `summary[3]` 투자자 수급). 모바일에서는 `display:none` 으로 기존 카드 그대로.
  - `reportBannerChips` / `reportBannerMore` — 리포트 로딩 전·실패 시 비움(`class on` 제거). 라이트 테마도 동일(300px).
- **2) 모바일 3D 트레이딩룸 초기 구도 — 우측 상단 `📷` 촬영 버튼이 `루나 · AI 비서` 이름표 오른쪽 끝을 가리던 겹침(441px²)**:
  - 수정: `updateLunaUI()` 에서 이름표 실측 폭·높이(`offsetWidth/Height`)로 박스를 잡고, **● LIVE 배지(오른쪽 8 · 폭 ~101 · 높이 22) · 📷 버튼(오른쪽 8~12 · 폭 30 · 위 33~36 · 높이 30)** 구역에 걸치면 → ① 버튼 왼쪽으로 비켜 앉힘(오른쪽 끝 `dims.w-48`) ② LIVE 배지에 걸치면 배지 바로 아래로 내림 ③ 밀고 나니 왼쪽 밖이면 버튼 아래 줄로.
  - 실측(390×844): 이름표 **x 221~286 · y 44.9~62.9** (📷 버튼 x 296~326 · y 34~64, LIVE x 225.5~326 · y 9~31) → **겹침 0px² ↔ 0px²** · 버튼 왼쪽 여유 10px · 배지 아래 여유 13.9px · 2.5초 관찰 내내 0.
  - 전체화면(390×844 `fs`): 이름표 x 308.5~379.5 · y 185.9~207.4 → 겹침 0 · PC(1280) 트레이딩룸·전체화면도 0.
- **버전 4.12.12** — `app.js`·`v480_widgets.js`·`v483_report.js`·`sw.js` `ml-v4.12.12` · 전 `?v=4.12.12` · 공지사항 최상단 v4.12.12(4개국어 2줄). **워커 변경 없음(v1.9.24 유지)** · **v4.12.8 SEO 자산(`robots.txt`·`sitemap.xml`·`og-share.png`·IndexNow 키) diff 0**.
- **검수 `tests/verify_v41212.py`** — 로컬 **PASS 43 · FAIL 0** · 라이브 **PASS 43 · FAIL 0**(2026-12-21 18:54, `https://marketlive.kr/` · 커밋 `1b1b3f5`) · JS 예외 0 · 자사 4xx/5xx 0 — 결과 `screenshots/v41212-local-report.json` · `v41212-live-report.json`
  - PC: `align-items:start` · 리포트 300px < AI 453px · 아래 빈 여백 16px · 요약 margin 0·clamp 2 · 칩 6개·추가 요약 2줄이 API 값과 일치 · 자식 오른쪽 여유 21px · 라이트 테마 동일.
  - 모바일: 홈 카드 칩·추가줄 숨김(기존 그대로) · 3D 초기 구도 겹침 0px² · 2.5초 관찰 0건.

## v4.12.11 🎞️ 루나·레오 10초 심리스 무한 루프 + talk 오버레이 (2026-12-21)

![v4.12.11 라이브 — 홈 AI 증시비서 카드: 루나 심리스 무한 루프](screenshots/v41211-live-home-pc.png)
![v4.12.11 라이브 — 홈 talk 오버레이(질문 입력 시 0.5s 페이드인 1회)](screenshots/v41211-live-home-talk.png)
![v4.12.11 라이브 — 홈 레오 전환(leo-seamless 무한 루프)](screenshots/v41211-live-home-leo.png)
![v4.12.11 라이브 — 트레이딩룸 3D 홀로그램 루나(seamless 루프)](screenshots/v41211-live-tr-luna.png)
![v4.12.11 라이브 — 트레이딩룸 3D 홀로그램 레오(leo-seamless)](screenshots/v41211-live-tr-leo.png)
![v4.12.11 라이브 — 트레이딩룸 AI 시트 talk 오버레이](screenshots/v41211-live-tr-sheet-ai.png)
![v4.12.11 라이브 — 모바일 홈 AI 카드(seamless 루프)](screenshots/v41211-live-mob-home.png)
![v4.12.11 라이브 — 모바일 트레이딩룸 3D 홀로그램](screenshots/v41211-live-mob-tr.png)
![v4.12.11 라이브 — 모바일 AI 시트 talk 오버레이](screenshots/v41211-live-mob-sheet-ai.png)

- **홈 AI 비서 히어로 + 트레이딩룸 3D 홀로그램 공통 — 기본은 심리스 무한 루프 1개만**:
  - 새 자산 `assets/luna-seamless.mp4`(218KB) · `assets/leo-seamless.mp4`(123KB) — **9.21s · 480×854 24fps · 무음**, 끝↔처음 0.8s 크로스페이드로 이어진 **심리스 무한 루프**(`loop` 속성 켜짐).
  - 평상시 대기 상태에서는 `seamless` 영상 1개만 `loop` 재생 — **임의 타이머 클립 전환·점프 컷 0건**(v4.12.9 의 calm/idle/talk 3클립 랜덤 시퀀서 제거).
  - **상호작용 시에만 talk 오버레이**: 질문 입력(focus/input)·AI 답변 중·장 보고 클릭·댄스 리액션 때만 기존 `assets/luna-talk.mp4`(98KB) / `leo-talk.mp4`(67KB)를 **0.5초 페이드인**으로 1회 재생 → `ended` 시 **0.5초 페이드아웃**으로 다시 심리스 루프 복귀. 심리스 베이스는 오버레이 동안에도 계속 loop 재생.
  - **[루나 | 레오] 전환**: talk 오버레이를 정리하고 새 인물의 `seamless` 루프로 교체(전환도 talk 전환으로 세지 않음).
  - **모바일 데이터 절약**: 첫 화면부터 seamless 즉시 재생(`preload=auto`), talk 오버레이는 유휴 시간(`requestIdleCallback`)에 미리 받아 둠(`preload=none` → 유휴 후 auto).
  - **3D 정리**: 방을 나갈 때 `<video>` 2장 모두 `pause()` + `src` 제거 + `VideoTexture`·재질 `dispose()` · 왕복 2회 GL live 1 유지.
  - `prefers-reduced-motion` — 기존대로 정지 포스터 유지(홈 영상 2장 숨김·3D video 미생성).
- **홈 히어로 DOM/CSS**: `.w480-ai-lseam`(loop, z-index 1) + `.w480-ai-ltalk`(loop 없음, preload=none, z-index 2) 오버레이 · `.w480-ai-lvid` opacity transition **0.5s ease** · talk 는 재생 중 중복 트리거 시 유지, ended 또는 7초 안전 폴백.
- **3D 홀로그램**: 곡면 패널 2장(slot0=seamless 베이스 항상 opacity 1 · slot1=talk 오버레이 renderOrder 5) · `CLIP_FADE = 0.5` · talk ended → 0.5s 페이드아웃 · 리액션 매핑은 **댄스만 talk**(인사·하트·점프는 심리스 유지) · 방 로딩 중에만 `clipReq` 보류, 방을 나가면 보류값 초기화.
- **버전 4.12.11** — `app.js`·`v480_widgets.js`·`v483_report.js`·`sw.js` `ml-v4.12.11` · 전 `?v=4.12.11` · 공지사항 최상단 v4.12.11(4개국어 2줄) · `sw.js` SHELL 에 `luna-seamless.mp4`/`leo-seamless.mp4` 추가. **워커 변경 없음(v1.9.24 유지)** · **v4.12.8 SEO 자산(`robots.txt`·`sitemap.xml`·`og-share.png`·IndexNow 키) diff 0**.
- **검수 `tests/verify_v41211.py`** — 로컬 **PASS 71 · FAIL 0** · 라이브 **PASS 71 · FAIL 0**(2026-12-21 18:28, `https://marketlive.kr/` · 커밋 `41ebb4b`) · JS 예외 0 · 자사 4xx/5xx 0 — 결과 `screenshots/v41211-local-report.json` · `v41211-live-report.json`
  - 홈 12.5초 관찰: 소스 `luna-seamless.mp4` 고정 · loop true · 재생 유지 · kind/trans/log 전부 seamless(전환 0) · talk 오버레이 노출 0 · 무한 루프 경계 1회 통과 · 비정상 뒤로점프 0.
  - 홈 talk: focus → 0.5s 페이드인 중간 opacity 샘플 확인 → 1회 재생(loop false, 4초) → ended → 0.5s 페이드아웃 중간 opacity 샘플 → opacity 0·일시정지·심리스 복귀 로그 `['seamless','talk','seamless']`.
  - 3D: 기본 seamless 루프 · 12.5초 관찰 전환 0 · 댄스 → talk 0.5s 페이드인 → ended → 0.5s 페이드아웃 복귀 · 인사/하트는 전환 0 · 장 보고/AI 보기/AI 질문 talk · 시트 [레오] → leo-seamless · 방 왕복 2회 video 0→2·GL live 1.
  - 모바일(390×844): 홈 카드 seamless loop·넘침 0 · 3D 홀로그램 · 시트 AI 보기 talk → ended 복귀. reduced-motion: 정지 포스터 유지.

## v4.12.10 🔎 CFD 라벨 정확화 + 종목 AI 추세선 재설계 + 소라 QA 5건 올클리어 (2026-12-21)

![v4.12.10 라이브 — 시장 선물 목록: S&P500 (US 500 · CFD) · 나스닥100 (US TECH 100 · CFD) + 인베스팅닷컴 CFD 기준 시각](screenshots/v41210-live-fut-list.png)
![v4.12.10 라이브 — 상세 헤더: US 500 · CFD · 인베스팅닷컴 CFD 기준 · HH:MM:SS](screenshots/v41210-live-sheet-esf.png)
![v4.12.10 라이브 — 이수스페셜티케미컬 AI 리포트: 131,800 → 92,900 고점을 지나 돌파 지점에서 멈춘 금색 장기선 + '돌파' 태그](screenshots/v41210-live-report-457190.png)
![v4.12.10 라이브 — 삼성전자 AI 리포트 2× (비관통 장기·단기 추세선)](screenshots/v41210-live-report-005930.png)
![v4.12.10 라이브 — 원익홀딩스 AI 리포트 2× (비관통 장기·단기 추세선)](screenshots/v41210-live-report-030530.png)
![v4.12.10 라이브 — 코인 탭: 시총순 정렬 + 시총 칩 + 검색창](screenshots/v41210-live-coin-cap.png)
![v4.12.10 라이브 — 주식 목록 초성 검색(ㅅㅅ → 삼성전자)](screenshots/v41210-live-stk-chosung.png)

- **A. 소라 1차 피드백 — `US 500` / `US TECH 100` 라벨 정확화 (값은 그대로 인베스팅닷컴 CFD)**
  - `S&P500 선물 (US 500)` → **`S&P500 (US 500 · CFD)`** · `나스닥100 선물 (US TECH 100)` → **`나스닥100 (US TECH 100 · CFD)`** · `다우 (US 30 · CFD)` · `러셀2000 (US 2000 · CFD)` — 4개국어(i18n NAMES/DESC) 반영, 짧은 슬롯은 `US 500 · CFD` / `US TECH 100 · CFD`
  - `3월물` 만기월·`계약` 행 삭제 (`contractMonthOf`/`cmOf` 가 CFD 를 null) · 배지 `CFD` · 시세 상태 `실시간/마감` · 목록 값은 `/investing/futures` 6초 캐시 그대로(CME/Yahoo 아님)
  - 카드(`r-cfd`)·상세 헤더(`#dCfd`)·상세 통계(기준/출처/갱신)·차트 푸터(`인베스팅닷컴 CFD · 일봉`)·홈 퀵카드·공유문·AI 비서 컨텍스트(`px['출처']=인베스팅닷컴 CFD`, `기준 · HH:MM:SS`)·차트 각주에 **`인베스팅닷컴 CFD 기준 · HH:MM:SS`**
  - 워커 **v1.9.24**: `rptUsFutures`/`rptMetrics` CFD 라벨 + `sub = 인베스팅닷컴 CFD 기준 · HH:MM:SS`(호가 시각) · 리포트 프롬프트 '선물' 금지 · 결정형 문구 `미국 지수 CFD` · Yahoo 폴백은 `(CME)` 표기 유지 · site `4.12.10`
- **B. 종목 AI 분석 2건**
  - **비관통 접선 + 최대 3선(장기/중기/단기)**: 후보 (A,B) 는 A..B 구간에서 어떤 캔들도 선을 0.6% 넘게 뚫지 않는 바깥 접선만 채택(intact 우선). B 뒤에서 뚫히면 **처음 뚫린 지점(breakI)에서 선을 멈추고** 피벗 중요도(직전 30봉 대비 고점)로 앵커를 골라 `돌파`(hi)/`이탈`(lo) 태그 — 이수스페셜티케미컬은 131,800 → **92,900(10/14 핵심 고점)** 을 지나 11/26 돌파 지점에서 멈춤. 장기 시작 앵커는 창의 최고(저) 피벗 제한 · 중기(최근 90봉·라임 보조선)는 실제 피벗 접선이 있고 장기·단기와 앵커/끝값이 겹치지 않을 때만 추가(최대 3선 · 이수·삼성·원익은 2선, 회귀 폴백은 장기만). 연장 끝이 가격 범위를 벗어나 차트에서 잘리지 않게 제한. (워커 변경 없음 — 프론트 `aiTechData`/`aiTechDraw`)
  - **`20일선 기울기 +5.53% 보합` 오표기 수정**: 원인은 리포트 PNG 요약 `aiTipText` 가 없는 필드 `d.slopeBand` 를 읽어 항상 `보합`으로 떨어지던 것 → `aiSlopeBand(v)`/`aiSlopeWord(v)` **단일 판정 함수(±0.3%)** 로 모달 팁·핵심 코멘트·PNG 100% 일치
- **C. 소라 2차 기능 검수 5건**
  1. **주식 목록 초성 검색**: 전역 검색과 같은 공용 `choHit` → 국장(워커 `stkKrShape` `stkChosung`)·미장(`usStkFiltered`) 모두 `ㅅㅅ`→삼성전자, `ㅇㅂ`→엔비디아
  2. **전역 검색 ✕**: 검색어 있으면 **지우기**(검색 화면 유지·포커스), 비어 있으면 **검색 닫기**(직전 화면 복귀) — 항상 노출, 라벨 `지우기`↔`검색 닫기`
  3. **선물(CFD) 카드 첫 클릭 유실**: 자동 갱신이 카드 DOM 을 갈아끼우는 사이 click 이 사라지던 문제 → `#view-home`·`#list` 부모에 **pointerdown→pointerup 위임**(이동 14px·1.5s 초과 취소, click 폴백 700ms 가드) + `renderHome` 이 `#hQuick`/`#hTkTrack` 을 **시그니처가 같으면 다시 그리지 않음** → 10/10 첫 클릭 즉시 열림
  4. **코인 검색 + 정렬**: `시총순 / 상승률 / 하락률 / 거래대금` 칩 · 검색창(이름·티커·초성) · `coinPaintView` 부분 갱신(가격 갱신에도 입력 포커스 유지) · 시총은 워커 신규 `/coin/caps`(CoinMarketCap 공개 data-api → CoinGecko → Coinpaprika 폴백, 10분 Edge 캐시, symbol→KRW 시총 맵) · 시총순일 때 행에 `시총 ○○조` 칩
  5. **모바일 탭 잘림**: `.tabs.fade-l/.fade-r` 스크롤 페이드 마스크(JS `updateTabsFade` — buildTabs·scroll·resize·selectTab) + ≤400px 탭 여백·간격 축소
- **검수**: `tests/verify_v41210.py --local` PASS 83 · `--live` PASS 83 · FAIL 0 · 워커 리포트 드라이빌드 7/7 (A·B·C 전수 + 2× 리포트 PNG 3종 + JS 예외 0 · 자사 4xx/5xx 0) — 결과 `screenshots/v41210-local-report.json` · `v41210-live-report.json`

## v4.12.9 🎞️ 루나·레오 멀티 클립 살아있는 모션 시퀀서 + 실폰 버그 4건 수정 (2026-12-21, `02d9dc7`)

![v4.12.9 라이브 — 홈 AI 증시비서 카드(PC·루나 차분 클립)](screenshots/v4129-live-home-pc.png)
![v4.12.9 라이브 — 트레이딩룸 3D 홀로그램 + '루나에게 말 걸기' 배지(겹침 정리)](screenshots/v4129-live-tr-luna-poi.png)
![v4.12.9 라이브 — AI 채팅 시트 헤더 1줄 통합 + 키보드(vv 480)에서 헤더·답변·입력창 노출](screenshots/v4129-live-mob-sheet-ai-kb.png)
![v4.12.9 라이브 — 390×480 키보드 크기 뷰포트에서 채팅 시트 전체 노출](screenshots/v4129-live-mob-sheet-ai-480.png)
![v4.12.9 라이브 — 모바일 루나 시트(메인) 단일 헤더](screenshots/v4129-live-mob-sheet-main.png)
![v4.12.9 라이브 — 트레이딩룸 AI 채팅 시트(PC) 단일 헤더](screenshots/v4129-live-tr-sheet-ai.png)
![v4.12.9 라이브 — 모바일 3D 홀로그램](screenshots/v4129-live-mob-tr.png)
![v4.12.9 라이브 — 홈 레오 전환(인사 클립)](screenshots/v4129-live-home-leo.png)

- **멀티 클립 모션 시퀀서 (홈 히어로 + 트레이딩룸 3D 홀로그램 공통)**: 단일 `loop` → **3클립 `calm`(차분한 호흡·눈깜빡) · `idle`(인사) · `talk`(설명·끄덕임)** 을 **`<video>` 2장(3D 는 곡면 패널 2장) 더블 버퍼 교차 페이드 0.35s**로 이어 붙임 — 흰 화면·깜빡임 0.
  - 새 자산(무음 4s · 480×854 · 24fps): `assets/luna-calm.mp4`(97KB) · `luna-talk.mp4`(98KB) · `leo-calm.mp4`(46KB) · `leo-talk.mp4`(67KB) — 기존 `luna-idle.mp4`·`leo-idle.mp4` 가 인사 클립.
  - **흐름 가중치** `calm 0.60 · talk 0.22 · idle 0.18` · 유지 시간 `calm 6.0s · talk 3.6s · idle 3.4s`(±8% 지터) → 실제 시간 점유 ≈ **calm 56% · talk 24% · idle 20%** · 바로 앞 클립 제외로 **같은 클립 2번 연속 0**.
  - **이벤트 연동**: [루나|레오] 전환 → `idle`(인사) 먼저 · 질문 입력·AI 답변 중·장 보고 클릭·AI 보기 → `talk` 우선 · 터치 리액션(인사→`idle` · 댄스→`talk` · 하트→`calm`) 즉시 전환.
  - **모바일 데이터 절약**: 첫 화면 poster + `calm` 즉시(`preload=auto`), 스페어 `preload=none` → 유휴 시간(`requestIdleCallback`, max 3s)에 나머지 2클립 백그라운드 preload + 다음 예측 클립을 스페어 슬롯에 미리 로드.
  - **3D 정리**: 방을 나갈 때 `<video>` 2장 모두 `pause()` + `src` 제거 + `VideoTexture` 2개·재질 dispose (워밍용 임시 `<video>` 포함) · 왕복 2회 GL live 1 유지.
  - `prefers-reduced-motion` — 영상 2장 `display:none`·일시정지, 포스터 유지, 3D 는 video 미생성.
- **🐛 실폰 버그 1 — 3D `{name}` 치환 누락**: 근접 배지가 `🤖 {name}에게 말 걸기` 그대로 노출 → `T('lunaPoi', { name: lunaNm() })` 로 수정(**`루나에게 말 걸기` / `레오에게 말 걸기`** · 4개국어). 코드 전체 `T()` 호출 중 `{name}` 포함 키인데 치환 누락 0건(`lunaBtn` 초기 HTML 포함)을 정적 검사로 고정.
- **🐛 실폰 버그 2 — 모바일 키보드에 채팅 가림**: `window.visualViewport` `resize`/`scroll` 리스너(`lunaVvSync`)로 시트 `height=vv.height` · `top=vv.offsetTop` 고정 + `.kb-open` 에서 AI 로그가 남는 높이 전부 사용(flex) + 최신 답변으로 자동 `scrollTop = scrollHeight`. 390×480 키보드 크기 뷰포트 시뮬레이션에서 헤더·답변·입력창 노출 확인.
- **🐛 실폰 버그 3 — 헤더 2줄 중복 + 🤖 로봇 이모지**: 시트 AI 보기 안의 중복 헤더(`‹ [썸네일] 🤖 AI 증시비서 루나`) 제거 → **1줄 헤더**에 뒤로가기 `‹` 통합(AI 보기에서만 표시) · 실사 인물 옆 `🤖` 를 루나·레오 문구 9키 4개국어 전수 제거(`루나 · AI 비서`, `루나에게 말 걸기`, `루나예요` 등).
- **🐛 실폰 버그 4 — 3D 라벨 겹침**: 이름표 Y `1.98 → 2.26` · 말풍선 Y `2.3 → 2.96` · 근접 배지 Y `2.06 → 2.62` · 배지가 보일 때는 이름표 숨김(배지에 이름 포함) · 근접 배지 동안 말풍선 숨김 · 이름표 좌우 클램프. 캐릭터 닉네임·배지·이름표 겹침 0.
- **버전 4.12.9** — `app.js`/`v480_widgets.js`/`v483_report.js`/`sw.js` `ml-v4.12.9` · 전 `?v=4.12.9` · 공지사항 최상단 v4.12.9(4개국어 2줄) · `sw.js` SHELL 에 멀티 클립 4종 추가. **워커 변경 없음(v1.9.23 유지)** · v4.12.8 SEO 자산(`robots.txt`·`sitemap.xml`·`og-share.png`·IndexNow 키 파일) diff 0 · 배포 후 IndexNow 6 URL 200 제출.
- **검수 `tests/verify_v4129.py`** — 로컬 **PASS 84 · FAIL 0** · 라이브 **PASS 84 · FAIL 0** · JS 예외 0 · 자사 4xx/5xx 0.
  - 시퀀서 실측(라이브): 홈 16초 샘플 `talk→calm→talk` 3회 · 교차 페이드 중간 투명도 6샘플 · 슬롯 교대 `[0,1,0,1]` · 3클립 모두 요청 · 레오 전환 → idle(leo-idle) → 자연 복귀 → 질문 talk(leo-talk).
  - 3D 실측(라이브): `<video>` 2장 · 첫 클립 `luna-calm` · 자동 전환·같은 클립 연속 0 · 리액션(인사→idle · 댄스→talk · 하트→calm) · 장 보고 클릭/AI 질문 → talk · 방 왕복 2회 video 0→2·GL live 1.
  - 모바일 실측(라이브): 홈 카드 `<video>` 2장·넘침 0 · 시트 헤더 1줄 42px · vv 480 → 시트 480px·입력창↓447 · offsetTop 120 → top 120px · 390×480 전부 노출.

## v4.12.8 🔎 SEO 풀세팅 + 구조화 데이터 + 4대 검색엔진 색인 재요청 (2026-12-21)

- **`index.html` 메타 개편**: `<title>` `마켓라이브 · 실시간 코스피·야간선물·나스닥 선물·코인`(30자) · description 94자(`코스피·코스닥·야간선물·나스닥 선물·코인 시세를 실시간으로 한 화면에. 외국인·기관 수급, 청산맵, 경제 캘린더, 뉴스 속보, AI 시황 리포트까지 무료·회원가입 없이.`) · og/twitter 동일 문구 · `twitter:site`/`twitter:creator` `@marketlive_kr` · keywords 끝 `chartlive` 잔재 삭제 · `i18n-data.js` `chrome.ko` 도 같은 문구로 동기화(런타임 덮어쓰기 일치).
- **JSON-LD 교체(`index.html`)**: `Organization`(#organization · logo `icon-512.png` · `sameAs` X·YouTube·Facebook) + `WebSite`(publisher 연결) + `WebApplication`(screenshot·sameAs·featureList — 기도예배당 → 기도매매 전광판) + `SiteNavigationElement`(시장·캘린더·뉴스·개미놀이터·시황 리포트).
- **`about.html`**: `AboutPage` + `FAQPage`(7문항) JSON-LD 추가, 본문에 같은 7문항 `<details>` FAQ 아코디언 실제 노출(스니펫 문구 일치) · `3D 메타버스 5대 공간` → **7대 공간(예배당·법당·트레이딩룸·한강·화성·하와이·길바닥)** · AI 증시비서 루나·레오 한 줄 추가 · og:image width/height/alt·twitter 카드 보강.
- **`icons/og-share.png`**: 739,891B → **289,834B(283KB)** — imagequant 192색 팔레트(디더링) 재인코딩, 1200×630 유지, 원본 대비 RMSE 1.54로 화질 손실 사실상 없음(JPEG q90 2.34보다 우수). `og-banner.png`도 동일 압축.
- **`robots.txt`**: `Daumoa`(다음)·`Bingbot` 명시 허용 추가 · **`sitemap.xml`**: 색인 대상 아닌 쿼리 URL 7개(`?nav=…`) 제거, 정적 6개 URL만, `lastmod` 2026-12-21 갱신.
- **버전 4.12.8** — `app.js`/`v480_widgets.js`/`v483_report.js`/`sw.js` `ml-v4.12.8`, 전 `?v=4.12.8`, 공지사항 최상단 v4.12.8(4개국어).
- **IndexNow**: 루트 `cbdf27cb493d4bba9fa615091a4a63c5.txt`(키 파일) + `tools/indexnow_ping.py` 추가 — 배포 후 사이트맵 6개 URL을 `api.indexnow.org`(202)·`bing.com/indexnow`(200)에 제출 완료(Bing·Yandex·Seznam·Naver 등 IndexNow 파트너 공유).
- ⚠️ 4대 검색엔진 색인 재요청(구글 서치콘솔·네이버 서치어드바이저·Bing Webmaster·다음 검색등록)은 브라우저 사용량 한도 소진으로 이번 커밋에서는 미완료.

## v4.12.7 📈 종목 AI 종합 분석 다이어트 — 점수 뜻 한눈에 · 핵심 4줄 코멘트 · 중장기+단기 2단 추세선 · 2× 초고화질(2160px) (2026-12-21, `052c44a`)

![v4.12.7 라이브 — 원익홀딩스 AI 종합 분석 리포트 2160px(2×): 62/100 보통 · 중장기(금색)+단기(청록 점선) 2단 추세선 · 지지/현재가/저항 태그 · AI 핵심 코멘트 4줄](screenshots/v4127-live-wonik-report-2x.png)
![v4.12.7 라이브 — 삼성전자 AI 종합 분석 리포트 2160px(2×): 75/100 양호 · 하락 추세 채널](screenshots/v4127-live-samsung-report-2x.png)
![v4.12.7 라이브 — 모바일 모달(원익홀딩스): 항목별 상태 배지 · 기준 1줄 · 2단 추세선](screenshots/v4127-live-mob-ai-modal.png)
![v4.12.7 라이브 — 모바일 모달 하단: 💡 AI 핵심 코멘트 4줄 + 리포트 이미지로 공유](screenshots/v4127-live-mob-ai-comment.png)

- **점수 기준 통일 — "100점에 가까울수록 유리(좋음)"**: 상단에 `높을수록 유리 · 0~100점` + `70+ 양호 · 45~69 보통 · 44↓ 주의` 1줄. 종합 등급도 애매한 `긍정 우위` 대신 **양호 / 보통 / 주의** 3단계 + **점수 분포 한 줄 판단**(예: `가격 매력·진입 타이밍·뉴스 분위기 양호 · 차트 추세 주의`).
- **헷갈리던 항목명을 쉬운 말로 (4개국어)**: `밸류에이션·현재가 위치` → **가격 매력 (저평가·자리)**, `과열·타이밍` → **진입 타이밍**, `실시간 뉴스 분위기` → **뉴스 분위기**. 항목마다 **1단어 상태 배지** — 부담 적음/보통/비쌈 · 추세 강함/보통/약함 · 여유/보통/과열 · 호재 우세/중립/악재 우세 (70+/45~69/44↓ 색: 파랑/노랑/빨강).
- **군더더기 싹 뺀 다이어트**: 핵심 지표 그리드·밸류/수급/업종 표·관련 뉴스 목록·장문 3문단(aiOpinionHtml/aiStatGrid/aiFactRows)을 리포트에서 제거. 대신 **💡 AI 핵심 코멘트 4줄** — ① 추세·자리 ② 수급·밸류 ③ 체크 가격(지지/저항 + %) ④ 결론·주의. 모달과 공유 PNG 동일 내용.
- **2단계 추세선 (차트 창 90 → 최대 180봉)**: 넓은 **중장기 추세 채널**(금색 `#f0b90b` 굵은 실선 + 옅은 채널 채움, 스윙 고점/저점 최장 짝, 없으면 회귀 채널 폴백) + 최근 46봉 **단기 추세선**(청록 `#22d3ee` 선명한 점선 + 채움). 범례 1줄 `MA20 · MA60 · 중장기 · 단기 · 지지 · 저항`.
- **오른쪽 Y축 태그**: 지지(빨강 · up 색) / **현재가(흰색 · 실시간 시세 state.quotes 기준 — 헤더 현재가와 일치)** / 저항(파랑) + 현재가 가는 점선. POC 태그는 제거(차트 안 얇은 점선만).
- **데이터 모순·이상치·따옴표·반올림 수정**: ① 20일선 기울기가 하락인데 '모두 우상향'이라던 문장 → `5·20·60일선 정배열이지만 20일선 기울기는 -1.71%로 하락`처럼 실제 slope5/20/60 기준. ② 업종 평균 괴리 ±200% 초과(원익홀딩스 vs 삼성전자·SK하이닉스·SK스퀘어, +1367%) → 점수에서 제외 + `업종 비교 참고(편차 큼)` 칩. ③ 이미 따옴표인 헤드라인을 또 감싸던 `“‘원익 계열사'…”` → aiHeadline 1겹. ④ MA20 `30,502.50` vs `30,503원` → 국내 주식 dp=0 반올림 통일.
- **2× 초고화질**: AI 리포트 PNG 논리 420px 좌표계 그대로 캔버스 버퍼만 **2160px 폭**(`AI_CAP_W=2160`, S=2160/420, 2160×~4,800px) → 확대해도 칼선명. 모달 `#aiTechCv` 도 `DPR = Math.min(3, Math.max(2, devicePixelRatio||2))`.
- **버전 4.12.7** — `app.js`/`v480_widgets.js`/`v483_report.js`/`sw.js` `ml-v4.12.7`, 전 `?v=4.12.7`, 공지사항 최상단 v4.12.7(4개국어). 워커 변경 없음(v1.9.23 유지).
- **검수 `tests/verify_v4127.py`** — 로컬 **PASS 83 · FAIL 0** · 라이브 **PASS 83 · FAIL 0** · JS 예외 0 · 자사 4xx/5xx 0.
  - 라이브 실측: 원익홀딩스 62/100 보통(`5·20·60일선 정배열이지만 20일선 기울기는 -1.71%로 하락`, val 45 · trend 73 · heat 75 · news 53, 지지 30,675원 -1.4% / 저항 34,500원 +10.9%, 업종 비교 참고(편차 큼)) · 삼성전자 75/100 양호(val 88 · trend 33 · heat 93 · news 87, 지지 182,835원 / 저항 203,500원) — 차트 태그 현재가 = 헤더 현재가 일치.
  - 픽셀 검증: 캔버스 금색(중장기) 3,056~3,498px · 청록(단기) 441~552px · PNG 차트 영역 금색 9,175~20,622 · 청록 1,293~1,453 · PNG 폭 2160px · 모달 780×1688px 캡처.

## v4.12.6 🤖 AI 비서 '루나(LUNA)'·'레오(LEO)' — 홈 실사 모션 영상 · 트레이딩룸 3D 홀로그램 · 한 줄 장 보고·롱숏 동전·운세·AI 질문 시트 (2026-12-21, `be80d43`)

![v4.12.6 라이브 — 트레이딩룸 밤 모드: 루나 실사 홀로그램](screenshots/v4126-live-tr-luna-night.png)
![v4.12.6 라이브 — 트레이딩룸 낮 모드: 루나 실사 홀로그램](screenshots/v4126-live-tr-luna-day.png)
![v4.12.6 라이브 — 모바일 루나 인터랙션 시트](screenshots/v4126-live-mob-luna-sheet.png)
![v4.12.6 라이브 — 롱·숏 동전 던지기 결과 카드](screenshots/v4126-live-luna-coin.png)
![v4.12.6 라이브 — 홈 AI 증시비서 카드(PC·루나)](screenshots/v4126-live-home-luna.png)
![v4.12.6 라이브 — 홈 AI 증시비서 카드(모바일·루나)](screenshots/v4126-live-mob-home-luna.png)
![v4.12.6 라이브 — 홈 AI 증시비서 카드(PC·레오)](screenshots/v4126-live-home-leo.png)

- **홈 AI 증시비서 카드 — 실사 모션 영상 히어로**: `assets/luna-idle.mp4`(480×854 · 105KB · 무음 루프) / `assets/leo-idle.mp4`(66KB) + 포스터(`luna-poster.webp` 17KB · `leo-poster.webp` 9.5KB). `<video autoplay loop muted playsinline preload="metadata">` — PC 80×142 · 모바일 72×128 세로 슬림 카드, 그라데이션 페이드 · 골드/시안 링. `prefers-reduced-motion: reduce` 면 영상 숨기고 포스터 정지 이미지.
- **트레이딩룸 3D 실사 홀로그램 (루나/레오 VIP 비서석 — 6모니터 데스크 오른쪽, x 3.62 · z 4.12)**: `VideoTexture` 곡면 패널(CylinderGeometry 아크) + 둥근 모서리 알파 마스크(사각 스티커 0) + 골드 상·하 / 시안 좌·우 네온 프레임 + 발광 베이스·빛기둥 + 떠다니는 홀로그램 차트 3개 + 발밑 골드·시안 링. 이름표 `🤖 루나 · AI 비서`.
  - 영상 첫 프레임 전엔 포스터 텍스처, 자동재생 차단 환경은 3초마다 재생 재시도, `prefers-reduced-motion` 은 영상 없이 포스터 패널만.
  - **방을 나가면** `pause()` + `src` 제거 + `VideoTexture`·포스터·마스크 `dispose()`(spKillGl) — 왕복 2회 실측 GL live 1 · video 0→1개.
- **터치/근접 인터랙션 시트** (홀로그램 클릭·레이캐스트 / 근접 배지 `🤖 루나에게 말 걸기` / `🤖 루나 · AI 비서` 버튼 — `document.body` 에 붙여 스크롤·기도 위젯에 가리지 않음):
  1. 📊 **실시간 한 줄 장 보고** — `ctxQ('kospi'|'ndx'|'btc'|'usdkrw')` 실제 quotes 그대로. 가짜 숫자 0(데이터 없으면 "불러오는 중" 폴백) · KST 국장 상태(장중/장전/마감/주말) · 등락 분위기 한 마디.
  2. 🪙 **롱·숏 동전 던지기** — 3D 동전이 루나 앞에서 튀어오르며 회전 → `📈 롱!` / `📉 숏!` / `😐 관망!` + 개미 밈 + `"재미용이에요! 투자 판단은 본인 몫 😉"` 무대 위 결과 카드.
  3. 🎯 **오늘의 트레이딩 운세** — 날짜 시드(같은 날이면 늘 같은 결과) 9종 메시지 + 럭키 숫자 1~99 + 추천 행동(물타기 참기 · 10분 산책하기 · 매매일지 쓰기 등).
  4. 🤖 **AI 증시비서 루나에게 물어보기** — 기존 `answerAsk`(워커 v1.9.23 `/ai/chat`) 그대로 재사용, 빠른 질문 칩 4개, 종목 답변에 상세 열기 링크.
  5. 💃 **리액션** — 인사하기 · 댄스 · 하트 (홀로그램 회전·박동·하트 스프라이트 + 말풍선).
- **비서 선택 [👩 루나 | 👨 레오]** — `localStorage ml_ai_assistant`('luna' 기본 | 'leo'). 홈 카드 히어로·제목·영상, 트레이딩룸 3D 홀로그램 영상·이름표, 시트 제목·포스터·문구·AI 질문 버튼이 즉시 동기화(커스텀 이벤트 `ml:assistant-change`).
- **버전 4.12.6** — `VERSION`, `sw.js` `ml-v4.12.6`(+ SHELL 에 자산 4종), 전 `?v=4.12.6`, 공지사항 최상단 v4.12.6(4개국어). 워커는 변경 없음(v1.9.23 유지).
- **검수 `tests/verify_v4126.py`** — 로컬 **PASS 70 · FAIL 0** · 라이브 **PASS 70 · FAIL 0** · JS 예외 0 · 자사 4xx/5xx 0 · PC(1280×800)·모바일(390×844)·reduced-motion · 방 왕복 2회 WebGL 정상 · v4.12.5 3D 무대 우측 상단 📷 회귀 OK.
  - 라이브 스크린샷: `screenshots/v4126-live-home-luna.png` · `v4126-live-mob-home-luna.png` · `v4126-live-home-leo.png` · `v4126-live-tr-luna-night.png` · `v4126-live-tr-luna-day.png` · `v4126-live-tr-leo.png` · `v4126-live-mob-luna-sheet.png` · `v4126-live-luna-coin.png` · `v4126-live-mob-luna-coin.png` (+ 리포트 2종)

## v4.12.2 📈 미국 지수 선물 4종 차트 = 인베스팅닷컴 CFD OHLC 통일 · 가짜 폭락 음봉 제거 · [P0] /stocks/kr 장전 502 수정 (2026-12-21, `c5ffafa`)

![v4.12.2 라이브 — 나스닥100 선물 15분봉 (상단 27,905.50 = 차트 종가 27,905.50, 가짜 폭락 봉 없음)](screenshots/v4122-live-nqf-15m.png)
![v4.12.2 라이브 — 나스닥100 선물 일봉 (봉 시가 27,805.60·고가 27,915.00·저가 27,805.60·종가 27,889.20 = 상단 값)](screenshots/v4122-live-nqf-day.png)
![v4.12.2 라이브 — S&P500 선물 15분봉](screenshots/v4122-live-esf-15m.png)
![v4.12.2 라이브 — 다우 선물 15분봉](screenshots/v4122-live-ymf-15m.png)

- **🔍 원인** — 미국 지수 선물 4종(`it.src==='inv'`: `nqf` 나스닥100 · `esf` S&P500 · `ymf` 다우 · `rtyf` 러셀2000)은 상단 시세를 인베스팅닷컴 CFD(US Tech 100 27,8xx)로 받는데, 차트는 CNBC 실물 근월물(@ND.1 28,1xx) 캔들에 `maybeLiveTick()` 이 인베스팅 현재가를 그대로 덮어써 08:00 개장 직후 차트 오른쪽 끝에 **-300pt 가짜 폭락 장대음봉**이 생겼다.
- **📈 위·아래 100% 같은 출처 — 인베스팅닷컴 차트 OHLC (워커 v1.9.21)**
  - 인베스팅닷컴 공개 차트 API `endpoints.investing.com/pd-instruments/v1/instruments/{pairId}/charts/candles/{tf}?limit=N` 이 Cloudflare Worker·로컬 모두 200 OK(실측: `api.investing.com`·`tvc4` 는 403/400). pairId `1175151`(US Tech 100)·`1175153`(US 500)·`1175152`(US 30)·`1174944`(US 2000), tf 전 주기(pt1m·pt3m·pt5m·pt15m·pt30m·pt1h·pt2h·pt4h·p1d·p1w·p1m) OK.
  - 워커 `/investing/candles?id=nqf|esf|ymf|rtyf&tf=pt15m&limit=500` — 인베스팅 CFD 캔들 그대로 중계(엣지·메모리 캐시: 분봉 12초 · 일·주·월봉 60초, 실패 시 직전 성공값).
  - `app.js` `invCandles()` — inv 4종은 인베스팅 차트만 쓴다(CNBC·Yahoo·선 폴백도 금지). `src` 표시는 `인베스팅 · 15분`/`인베스팅 · 일봉`. 일·주·월봉은 00:00Z 날짜를 KST 자정 라벨로 옮기고 년봉은 월봉을 해 단위 합산.
  - `maybeLiveTick()` 가드 — `it.src==='inv' && CH.qsrc!=='inv'` 이면 봉 패치 금지(출처 다른 봉에 인베스팅 시세를 절대 덮지 않음). 같은 출처(인베스팅 봉)에는 기존처럼 마지막 봉 종가를 상단 현재가로 맞춘다.
  - **실측 일치** (라이브 08:31): 나스닥100 일봉 봉 고가 27,915 = 상단 고가 · 봉 저가 27,805.60 = 상단 저가 · 종가 27,889.20 = 상단 현재가 · 시가 27,805.60=당일 시가, 15분봉 종가 27,905.50 = 상단 현재가. S&P500 7,314.90 / 다우 49,642.00 / 러셀2000도 동일(4종 모두 PASS).
- **🩹 [P0] `/stocks/kr` 502 수정** — 장전에 네이버 하락률 랭킹 1개가 비면 `naverStkRanking()` 이 throw → 전체 502였음. 빈 배열 허용(`return arr`) + `stkKrRaw()` `Promise.all` → `Promise.allSettled`(실패 항목은 `[]`). 실측 `curl '/stocks/kr?sort=cap&limit=5'` → HTTP 200 · `ok:true` · 삼성전자·SK하이닉스 등 5종.
- **버전 4.12.2** — `VERSION`, `sw.js` `ml-v4.12.2`, 전 `?v=4.12.2`, 공지사항 최상단 v4.12.2(4개국어), 워커 v1.9.21.
- **검수 `tests/verify_v4122.py`** (390×844): 로컬 **PASS 53 · FAIL 0** · 라이브 **PASS 53 · FAIL 0** · JS 예외 0 · 가로 넘침 0 · 4종 일봉/15분봉 가짜 폭락 봉(단일 봉 -1% 이상) 0.
  - 라이브 스크린샷: `screenshots/v4122-live-nqf-15m.png` · `v4122-live-nqf-day.png` · `v4122-live-esf-15m.png` · `v4122-live-ymf-15m.png` (+ 리포트 2종)

## v4.12.1 📲 공유 링크 앱에서 열기 · 🔙 뒤로가기 가드 재설계 · 📢 공지사항 간소화 · ❓ 물음표 정렬 · 🤖 AI 비서 전망 인텐트 (2026-12-21, `b80d887`)

![v4.12.1 라이브 — 설정 공지사항 옆 물음표 정렬](screenshots/v4121-live-settings-notice-q.png)
![v4.12.1 라이브 — 공지사항 간소화](screenshots/v4121-live-notice-simplified.png)
![v4.12.1 라이브 — 뒤로가기 종료 토스트](screenshots/v4121-live-back-toast.png)
![v4.12.1 라이브 — 공유 링크 앱에서 열기](screenshots/v4121-live-share-open-app.png)

- **📲 공유 링크 `/s/:id` 앱 열기 (워커 v1.9.19)** — 사람(Android Chrome·카톡 인앱)에게 302 대신 200 안내 HTML. `📲 마켓라이브 앱에서 열기` 버튼 = `intent://marketlive.kr/?nav=news&article=…#Intent;scheme=https;S.browser_fallback_url=<https URL>;end` · `브라우저에서 열기 →`(https://marketlive.kr/…) 폴백 · iOS 는 JS 로 href 를 https 로 전환. OG 메타(og:type/title/description/image/url · twitter:card) 유지 — 봇(kakaotalk-scrap 등)은 버튼 없이 OG HTML. `manifest.json`·`manifest.webmanifest` 에 `handle_links: "preferred"` · `launch_handler: {client_mode: "navigate-existing"}`.
  카톡 인앱 브라우저는 자동으로 외부 앱을 열지 않으므로 버튼 탭이 필요(정직한 한계).
- **🔙 뒤로가기 가드 재설계 (`app.js`)** — 원인: 부팅 직후엔 가드 항목이 없어 첫 뒤로가기에 바로 종료, v4.11.7 은 popstate 안에서 pushState 를 해 같은 문서 항목 전체가 skippable 이 됨(크롬 History Manipulation Intervention).
  새 설계: `BACK_GUARD.idx` = 소비 가능한 가드 항목 수. 부팅 때 가드 1칸(`history.state.ml=1`) · 제스처(click·touchend·keydown) 핸들러 안에서만 `backGuardNeed()`(홈 1 + 오버레이 1 + 홈이 아닌 탭 1 = 최대 3칸)만큼 pushState · popstate 에서는 pushState 0(idx-- 소비 · replaceState 로 해시만). 뒤로가기 = 열린 오버레이 닫기 → 홈 탭 → `한 번 더 누르면 종료돼요` 토스트 → 다음 뒤로가기 종료. 탭을 12번 눌러도 `history.length` 증가 ≤ 2.
  한계: 터치 전 첫 뒤로가기는 웹 보안 정책(활성화 없는 항목 = skippable)상 막을 수 없다 — 화면을 한 번 만지면 그 순간부터 가드가 산다.
- **📢 공지사항 간소화** — 28개 버전(2026.12.16 v4.0~ → 2026.12.21 v4.12.1) × 4개국어. 버전마다 제목 + 2~4줄, 쉬운 말만. 한국어 기준 버전당 평균 479자 → 147자. 개발 용어(PASS · forceContextLoss · WebGL · CORS · RLS · heading 등) 0.
- **❓ 설정 공지사항 옆 물음표 정렬** — `.notice-hd .card-h{ margin-bottom:10px }` 가 flex 중앙정렬을 5px 위로 밀던 문제. 여백을 `.notice-hd` 로 옮기고 `.card-h{ margin-bottom:0 }` · `?` 16px. 글자 중심 vs 버튼 중심 Y 차이 0.2px.
- **🤖 AI 비서 `askIntent`** — `market` 정규식에 `내일|모레|이번\s*주|전망|어떨까|어때` 추가 → '내일 장 어때?' 도 시장 전체 팩트(선물·환율·수급·BTC·VIX)를 붙여 대니에게. 검수용 `__ML_SPACES.askIntent` 노출.
- **검수** (`tests/verify_v4121.py`, 390×844): 로컬 **PASS 35 · FAIL 0** · 라이브 **PASS 41 · FAIL 0**.

## v4.12.0 🌍 전 7맵 GTA 팔로우캠 통일 · 🔍 핀치줌·항공뷰(최대 81°) · 🗺️ 6개 맵 2× 확장 · 🪙 길바닥 동전 결과 토스트 겹침 제거 (2026-12-20, `2b1ac2c`)

![v4.12.0 라이브 — 예배당 항공뷰(2× 확장 4열 좌석 · 핀치 줌아웃 최대 34m · el 81°)](screenshots/v4120-live-chapel-aerial.png)
![v4.12.0 라이브 — 화성 가즈아 기지 와이드 항공뷰(2× 확장 · 태양광 패널·거주 모듈·크레이터)](screenshots/v4120-live-mars-wide.png)
![v4.12.0 라이브 — 한강 확장 강변 와이드뷰(30m 데크 · 강변 공원)](screenshots/v4120-live-hanriver-wide.png)
![v4.12.0 라이브 — 하와이 익절 해변 항공뷰(2× 확장 · 야자수 15그루·티키 헛·타월·서핑보드)](screenshots/v4120-live-hawaii-aerial.png)
![v4.12.0 라이브 — 길바닥 깡통촌 항공뷰(2× 확장 · 판자집 4채·천막·가로등)](screenshots/v4120-live-street-aerial.png)

- **🌍 전 7맵 GTA 3인칭 추격 카메라 통일** — 트레이딩룸 v4.11.8 표준(공용 `spGtaFollow`)을 예배당·법당·화성·한강·하와이·길바닥 6개 방에 그대로 적용. 캐릭터 뒤·위에서 XZ 를 부드럽게 따라가고, 조이스틱은 **현재 카메라 수평 방향(`getHeading`)** 기준으로 이동하며 좌/우/뒤 입력으로 카메라가 휘둘리지 않는다(실측: 7개 방 모두 heading/yaw/camHead 변동 **0.0 rad** · 캐릭터 회전 lerp 5.5).
- **🔍 두 손가락 핀치 줌 + ⛰️ 항공뷰(최대 약 81°)** — 7개 방 공통.
  - 핀치 인 → 줌아웃(최대 거리 예배당 34 · 법당 32 · 트레이딩룸 26 · 화성 32 · 한강 33 · 하와이 34 · 길바닥 30m), 핀치 아웃 → 가까이 3.6~3.8m. 데스크톱은 마우스 휠. `touch-action: none` 으로 페이지 확대 없음(`visualViewport.scale` 1).
  - 아래로 끌면 피치가 올라가 하늘에서 내려다보는 항공뷰까지(maxPolar 1.44 · minPolar 0.16 → el 0.13~1.411rad). 수직 드래그 감도 `pitchK 0.003`, 좌우 오빗 `yawK 0.0045`. **수직 피치와 거리(dist)는 완전히 분리** — 항공뷰로 기울여도 거리가 갑자기 줄지 않는다(실측: 전 7맵 keep True).
  - **실폰 제보 수정 — "트레이딩룸에서 위에서 볼려고 아래로 드래그하니깐 확대가 확 되어버리네"**: 원인은 트레이딩룸 `camera.position.y > 4.25` 천장 클램프로 항공뷰 시 카메라가 천장에 눌러앉아 거리가 4~5m 로 줄어드는 것. 클램프를 제거해 지상(4.1m 미만)에서만 벽 밖 XZ 를 살짝 가두고, 위로 솟으면 통유리·지붕 위로 자유롭게 지나간다(실내 3방 벽은 안쪽을 향하는 단면 평면 → 컷어웨이). 실측: dist 6.91→6.91(Δ0%) · 카메라 y 8.16m(>4.25) · el 1.411rad · 아바타·방 화면 안.
- **🗺️ 6개 맵 2× 확장** — 예배당 22×25.5(좌석 4열 10줄) · 법당 22×22.5(방석 15) · 한강 30×8.7(데크·난간·아치·가로등·강변 공원) · 하와이 26×15(야자수·티키 헛·해변 소품·요트 3척) · 길바닥 24×20.1(판자집 4채·천막·가로등 5·물웅덩이) · 화성 17.6×14.4(태양광 패널 6·거주 모듈 2·통신 안테나·원경 메사 산맥). 6개 방 모두 마당·담장·가로등·가로수·원경 실루엣·하늘을 채워 항공뷰에서도 검은 허공이 보이지 않는다.
- **🪙 길바닥 동전 줍기 결과 중복 흰색 토스트 제거** — 결과 바(`💸 동전을 다 놓쳤어요` · `다시 시도`)가 이미 뜨는데도 앱 토스트가 버튼 위에 겹치던 것 삭제. `📰 신문지 덮기`(눕기)·`🙏 구걸하기`(큰절)는 그대로 동작.
- **버전 4.12.0** — `VERSION`, `sw.js` `ml-v4.12.0`, 전 `?v=4.12.0`(index·en·ja·zh·about·privacy·manifest), 공지사항 최상단 v4.12.0(2026.12.20 · 4개국어).
- **검증 `tests/verify_v4120.py`**: **로컬 PASS 22 · FAIL 0** / **라이브 PASS 11 · FAIL 0** · JS 예외 0 · 390px 가로 넘침 0 · WebGL 컨텍스트 live ≤ 1.
  - 라이브 스크린샷: `screenshots/v4120-live-chapel-aerial.png`, `v4120-live-mars-wide.png`, `v4120-live-hanriver-wide.png`, `v4120-live-hawaii-aerial.png`, `v4120-live-street-aerial.png` (+ `v4120-live-report.json`)
  - 참고: 한 페이지에서 방을 계속 옮기며 `forceContextLoss` 를 6번 넘게 하면 Chrome 이 새 WebGL 컨텍스트 생성을 잠시 막는다("Web page caused context loss and was blocked" → 2D 폴백). v4.11.7 컨텍스트 수명 관리의 Chrome 한도이므로 검수는 방마다 새 브라우저로 진행했다.

## v4.11.9 ⛶ 전체화면 미니게임·독 겹침 수정 · 📍 장소 ▾ 장소 전환 · 🌃 길바닥 밤하늘 배경 · 🪙 컵라면 소품 제거 (2026-12-20, `d56009f`)

![v4.11.9 라이브 — 길바닥 전체화면 깨끗한 상태(조이스틱·장소 필·밤하늘 배경·컵라면 소품 없음)](screenshots/v4119-live-street-fs-clean.png)
![v4.11.9 라이브 — 미니게임 결과 바가 시트·독 위에 차례로 쌓여 겹침 0](screenshots/v4119-live-street-fs-minigame.png)
![v4.11.9 라이브 — 📍 장소 ▾ 장소 전환 오버레이(7개 방 탭 4+3)](screenshots/v4119-live-street-fs-places.png)

- **⛶ 전체화면 미니게임이 하단 독 뒤에 가려지던 문제 (실폰 제보 "미니게임이 가린다" · "하단에 뒤에 겹쳐서 뜬다")**
  - 원인: 하단 독(`[💬 말풍선][✨ 행동][🎮 미니게임]`)과 드로어 시트가 `position:absolute; bottom:…` 로 3D 무대 위에 떠 있어, 무대 아래쪽에 뜨는 동전 줍기 결과 바(`💸 동전을 다 놓쳤어요`·`다시 시도`·`닫기`)와 힌트가 독 버튼 뒤(z-index 45 > 7)에 깔렸다.
  - 수정: 전체화면 하단을 **무대 → 드로어 시트 → 독** 한 줄기 flex 흐름으로 변경(시트·독 `flex:0 0 auto; position:relative`). 독은 화면 맨 아래 고정 바(53px, safe-area 포함)가 되고 무대는 그 위까지(718px = 85%)만 차지한다. 조이스틱(무대 안 `bottom:14px`)·힌트(`bottom:10px`)도 무대 안쪽으로 들어와 시트를 열어도 보인다.
  - 동전 줍기 패널·결과 바가 무대 아래를 쓰는 동안엔 `st-coin-on` 으로 조이스틱·힌트가 비켜나고, 게임을 닫으면 즉시 복귀한다.
  - **실측(로컬·라이브 동일)**: 결과 바 `y 636.3~680.3` ⊂ 무대(`73~686.3`) · 시트 `686.3~791` · 독 `791~844` → 결과 바 × 독 버튼 겹침 **0px²** · 결과 글자 × 독 버튼 **0px²** · 시트 × 결과 바 0.
- **📍 장소 ▾ — 전체화면 장소 전환 오버레이** — 전체화면에선 숨겨진 장소 탭 대신 왼쪽 위 `📍 장소 ▾` 필을 누르면 상단 바 아래로 7개 방 탭(4+3) 오버레이(z 80)가 뜬다. 다시 누르거나 다른 방을 고르면 닫힌다(7개 방 공통). 평소(비전체화면)엔 기존과 같은 라벨 모양 그대로.
- **🌃 길바닥 깡통촌 밤하늘 배경** — 검은 단색 하늘을 밤하늘 그라데이션 스카이 플레인 + 별 240개(앞쪽 z −34~−70) + 원경 건물 2겹 실루엣(창불 점등) + 먼 가로등 주황 글로우 3개로 채우고, 뒷골목 벽도 벽돌·창문 텍스처로 바꿨다. 세로 폰 카메라 구도도 살짝 조정(`fov 53 · (-0.35, 6.4, 15.6) → (-0.15, 1.55, -3.0)`). 위쪽 배경 픽셀 실측: 휘도 표준편차 24.0 · 최대 244 · 최다 단일색 점유 7%(전엔 단색 검정).
- **🪙 컵라면 소품 상자 제거** — 4.11.8에서 버튼만 빼고 3D에 남아 있던 컵라면·깡통 소품 상자(`ST_NOODLE`/`noodleG`)와 충돌 판정을 삭제.
- **버전 4.11.9** — `VERSION`, `sw.js` `ml-v4.11.9`, 전 `?v=4.11.9`(index·en·ja·zh·about·privacy·manifest), 공지사항 최상단 v4.11.9(2026.12.20).
- **검증 `tests/verify_v4119.py`**: **로컬 PASS 31 · FAIL 0** / **라이브 PASS 20 · FAIL 0** · JS 예외 0 · WebGL 컨텍스트 누수 0(live 1) · 390px 가로 넘침 0.
  - 라이브 스크린샷: `screenshots/v4119-live-street-fs-clean.png`, `v4119-live-street-fs-minigame.png`, `v4119-live-street-fs-places.png` (+ `v4119-live-street-fs-actions.png`)
  - 로컬 스크린샷: 같은 이름의 `v4119-local-*.png`

## v4.11.8 🕹 트레이딩룸 조이스틱·카메라 안정화 · 🖥️ 낮 모니터 잔상 제거 · 📰 신문지 덮기=길바닥 눕기 · 🙏 구걸하기 큰절 · ⛶ 전체화면 모바일 게임형 레이아웃 · 🗓 KST 주말 NPC 멘트 (2026-12-20, `046c01d`)

- **🕹 트레이딩룸 조이스틱·카메라 안정화 (실폰 제보 "조이스틱 감도가 획획 돌아가는데 회전 ㅠㅠ")**
  - 원인: 추격 카메라 방위(`az`)를 캐릭터의 `dir` 에 묶어 두어(`p.dir + π`) 조이스틱을 좌/우/뒤로 미는 순간 카메라가 캐릭터 뒤를 따라 **휘둘렸다**. 게다가 이동 방향을 카메라 오프셋(`fcCam.yaw`)만으로 계산해 드래그로 카메라를 돌리면 이동 기준이 어긋났다.
  - 수정: 카메라 월드 방향 `camHead` 를 고정(끌기만 하면 회전) · 이동은 `view.getHeading()`(현재 카메라 수평 정면) 기준 `spJoyToWorld` · 캐릭터 회전 `TR3_TURN = 5.5`(기존 11 → 완만) · 드래그 회전 감도 `yawK 0.0045 · pitchK 0.003`(기존의 60%) · 조이스틱 중 카메라 자동 정렬 제거(바닥 탭 경로 이동일 때만 1.15/s 아주 천천히).
  - **실측(로컬·라이브 동일)**: 조이스틱 왼쪽/오른쪽/뒤로 밀 때 **카메라 heading Δ 최대 0.0000 rad · yaw Δ 0.000** · 이동 dx `-1.36` / `+1.31` / dz `+1.12` · 캐릭터 dir `4.67`(=3π/2) / `1.67`(=π/2) / `0.03`(≈0) · 드래그 100px → `dyaw = -0.450 rad`(0.0045 rad/px = 기존 0.0075의 60%) · 드래그 후 조이스틱 앞 → 이동 방향·카메라 정면 **dot 1.000** · 카메라 추격 오차 0.03 · 실내 클램프 유지 · 🌃 창밖 뷰 복귀 정상.
- **🖥️ 낮 트레이딩룸 모니터 잔상 제거** — `v4117-live-tr-day-clean.png` 에 보이던 반투명 글자는 모니터 유리가 아니라 **낮 전환 말풍선(`☀️ 화이트&골드 노을 스위트`)이 opacity 페이드(0.22s)로 사라지며 남긴 잔상**이었다. `.w480-tr3-bub{ transition:none !important; }` 로 페이드 제거 → 말풍선 종료 즉시 `opacity 0`(transition 0s, 잔상 0) · 모니터 6대가 낮·밤 모두 깨끗.
- **📰 길바닥 `신문지 덮기` = 길바닥에 눕기** — 등 대고 평평하게 눕고(lying·`gRotX -1.56`·머리 왼쪽), 구겨진 신문지 이불이 가슴~턱까지 덮이며(`paperVisible`, `paperY 0`) **오들오들 떨림**(`bodyRotZ` 진폭 0.022~0.023) · 말풍선 `춥다… 바닥이 차갑네 📰`(4개국어). 걷기 시작하면 자연스럽게 일어섬.
- **🙏 길바닥 `구걸하기`(큰절) 추가 · `컵라면` 버튼 제외** — 무릎 꿇고 몸통 1.35rad·머리 숙여 바닥까지 절(팔 `-2.87` 앞으로 뻗음) → 잠시 일어났다 다시 절(주기 2.8s) · 앞 바닥 깡통이 통통 튀고 짤랑짤랑(`begCanY`·`begCanRotZ` 변동 0.59) · 4개국어 `구걸하기/Beg/乞讨/物乞い` · 390px 6버튼 **3열×2줄**(넘침 0 · 잘림 0).
- **⛶ 전체화면 = 모바일 게임형 레이아웃 (모든 공간 공통)** — 전에는 무대 262px(31%)에 조이스틱이 화면 중앙(y 340)이었다. 지금은 상단 바 73px·장소 탭 숨김·하단 패널을 **슬림 독 + 드로어 시트**로 접어 **무대 728px(86%)** · **조이스틱 y 706~822(엄지 아래쪽)** · 트레이딩룸 86% · 길바닥·예배당 91%. 독 `[💬 말풍선][✨ 행동][🎮 미니게임]` 한 번 탭 → 시트가 무대 위로 올라오고 다시 탭하면 닫힘(조이스틱과 겹침 0).
- **🗓 KST 주말(토·일) NPC·기도 시드 주말 멘트** — `isWeekendKST()` 로 주말엔 평일 장중 멘트(외인·기관·개장·오후장 등)를 빼고 `월요일 갭상 제발`, `주말이라 코인만 보네`, `일요일 저녁 벌써 월요병`, `치킨 먹고 누워있다`, `내일 장 열리기 전에 기도함`, `가족 밥 먹고 옴`, `코인 숏/롱 눈치게임` 등을 섞는다(평일엔 기존 그대로). 클라이언트 3D NPC 6개 풀(`pickNpcSay`) + 예배당 폴백 + **워커 v1.9.17** `PRAYER_SEED_WEEKEND`(시간대 5버킷) · `PRAYER_SEED_VER v4118`. 라이브 확인: 시드 28개 중 평일 장중 멘트 **0건**.
- **버전 4.11.8** — `VERSION`, `sw.js` `ml-v4.11.8`, 전 `?v=4.11.8`(index·en·ja·zh·about·privacy·manifest), 공지사항 최상단 v4.11.8(2026.12.20), 워커 v1.9.17 프로덕션 배포.
- **검증 `tests/verify_v4118.py`**: **로컬 PASS 40 · FAIL 0** / **라이브 PASS 33 · FAIL 0** · JS 예외 0 · WebGL 컨텍스트 누수 0(live 1) · 390px 가로 넘침 0.
  - 라이브 스크린샷: `screenshots/v4118-live-tr-day-clean.png`, `v4118-live-street-newspaper.png`, `v4118-live-street-beg-bow.png`, `v4118-live-tr-fullscreen-thumb.png` (+ `v4118-live-stage-tr-day-clean.png`)
  - 로컬 스크린샷: 같은 이름의 `v4118-local-*.png`

## v4.11.7 🎨 최종 확정 로고 전면 교체 · 🏰 트레이딩룸 2배 확장 + GTA 3인칭 추격 카메라 + 한강 테라스 · 🟢 3D 위 1줄 빠른 바 · ❄️ 눈 날씨·서울 실제 날씨 · ☀️ 모바일 버그 수정 · 🔙 뒤로가기 스택 제거 · 🧹 WebGL 컨텍스트 수명 · 🔥 TOP 10 15초 (2026-12-20)

![v4.11.7 라이브 — 🏰 2배 넓어진 트레이딩룸(밤) · 🟢 3D 위 1줄 빠른 바 [📈 주식|🪙 코인] [🌙 밤|☀️ 낮] · ● LIVE 점 1개 · 📷 무대 안 촬영 버튼](screenshots/v4117-live-tr-night-gta.png)
![v4.11.7 라이브 — ☀️ 낮 트레이딩룸: 한강 눈부심 수정(스카이라인 선명) + 빠른 바 + 📍 장소 줄 [🌤️ 날씨][👕 캐릭터]](screenshots/v4117-live-tr-day-clean.png)
![v4.11.7 라이브 — 🏠 홈: 새 헤더 로고 + `실시간 투자자 매매동향` 한 줄(390px) · TOP 10 라벨 `실시간 · 네이버·한투`](screenshots/v4117-live-home-fixed.png)
![v4.11.7 라이브 — 🎨 헤더 새 최종 로고(라이브 링 + 3바 + 빨간 점) 가까이](screenshots/v4117-live-header-logo.png)

- **① 🎨 최종 확정 로고·OG 배너 전면 교체** (사용자 승인 ‘2번 · 라이브 링 + ● LIVE · 실시간 증시·코인 + marketlive.kr’)
  - 소스: `downloads/final-ml-favicon-base.png`(512 · 마크 전용) · `downloads/final-ml-icon-square.png` · `downloads/final-ml-banner-og.png`(1200×630) → `tools/make_icons_v4117.py` 로 일괄 생성.
  - **아이콘 10종 재생성**: `favicon.ico`(16/32/48) · `icons/icon-{16,32,48,96,192,512}.png` · `icons/favicon-64.png` · `icons/apple-touch-icon.png`(180) · `icons/icon-maskable-512.png`(내용 0.88배 축소 → 안전원 r≤204 안에만) — **전부 100% 불투명 `#0B111E` 풀블리드(투명 픽셀 0)** → 안드로이드·삼성 인터넷 PWA 스플래시 흰 테두리 0.
  - **OG/Twitter 이미지**: `icons/og-share.png` · `og-banner.png` 를 새 배너(1200×630 · 하단 노란 줄 없음 · 하단 어두운 톤)로 교체, `index.html` · `en/` · `ja/` · `zh/` · `about.html` · `privacy.html` 의 og:image·twitter:image · JSON-LD image 모두 `?v=4.11.7` · 워커 `SHARE_FALLBACK_IMG` 도 새 배너.
  - **헤더 브랜드 마크**: `index.html` `.brand-mark` 구 SVG → `<img src="/icons/icon-192.png?v=4.11.7">`(금색 링 섀도) — 앱 크롬도 새 로고와 통일.
  - **캡처·리포트 워터마크**: `v480_widgets.js` `mlMarkCanvas`(`window.__ML_MARK`) 벡터 마크 — 캡처 카드 브랜드 행 · 홈 카드 미니 캡처 · `app.js` `capLogo`(구 파란 사각형 제거) · 시황 리포트 캡처 헤더(`v483_report.js` `mark` op) 전부 새 로고 마크. 구 금색 점·구 파란 로고 잔존 0.
- **② 🏰 트레이딩룸 2배 확장(17×17) + 한강 테라스 + GTA 3인칭 추격 카메라 + PBR** (`createTrading3DView` — 요청대로 트레이딩룸 1곳만)
  - **확장**: 바닥 17×17(구 11×11) · `WL=8.5` · 가구는 클러스터 오프셋(`curG`)으로 새 자리로 이동 — 데스크·6모니터 존(중앙) · 라운지 소파·커피테이블 존(오른쪽) · 벽걸이 TV(뒤 슬랫 월 · 4.5×2.56) · 미니바 아일랜드(통유리 앞) · 침대 존(왼쪽 안쪽) · **한강 테라스**(`buildTerrace()` · 데크·유리 난간·골드 핸드레일·라운지 체어 2·플랜터 3·랜턴 3) · 식물 8 · 파티션.
  - **파노라마**: 원통 반지름 9.8 → **15.9**(`OUT={R:15.9, TH0:2.86, THL:1.53, H:14.03, CY:3.04, K}`) · 윤슬·유람선·항공기·구름·별·불꽃 반사·빗줄기까지 비례 확대 · **모바일 WebGL 안전**: NPOT WebP 를 `ClampToEdgeWrapping` + 밉맵 끔 + `LinearFilter` + 원통 UV 직접 반전(`flipPanoUV`).
  - **GTA 스타일 3인칭 추격 카메라**: `followCam()` — 캐릭터 뒤·위(`dist 6.9 · el 0.34 · fov 42`)를 부드럽게 따라오고, 이동 중에는 드래그 중이 아닐 때 서서히 뒤로 정렬(`fcCam.tYaw → 0`). 터치 드래그 360° 오빗·핀치/휠 줌·조이스틱·바닥 탭 이동·근접 배지·`🌃 창밖 뷰 보기` 그대로. 카메라가 실내 벽/바닥을 벗어나지 않게 클램프(x,z ≥ −8.1 · 0.55 ≤ y ≤ 4.25).
  - **재질·조명 업그레이드(다운로드 0)**: 64×32 등가 CanvasTexture → `PMREMGenerator` 환경맵을 대리석·골드·금속·데스크·프레임·화면 등 선택 재질에만(`envMapIntensity`) · 라디얼 그래디언트 **컨택트 섀도 9곳** · 웜 테라스 라이트(`pTer`) · 캐릭터 키라이트 강화.
- **③ 🟢 3D 화면 바로 위 1줄 빠른 바 + 📱 모바일 실제 버그 수정**
  - **빠른 바**: `[📈 주식 | 🪙 코인]`(왼쪽) · `[🌙 밤 | ☀️ 낮]`(오른쪽) — `.w480-tr3-quickbar` 를 3D 무대 바로 위로 이동(390px 한 줄·`nowrap`), 기존 상태와 단일 진실원으로 동기화 · i18n 4개국어.
  - **낮 한강 눈부심**: 윤슬 `×(1−0.86·thk)` · 불꽃 `fwK = festK·(1−0.6·dayK)`·발사 간격·파티클 수↓ · 광채 `×(1−0.8·thk)` · 낮 구름 0.13 · 파노라마 틴트 — 낮 스카이라인 선명.
  - **● LIVE 점 2개 → 1개**: 3D 필 내부 `<i>` + `LIVE · HH:MM:SS`(문자 ● 제거).
  - **매매동향 제목 줄바꿈**: `#hTrendSec .hm-h b{white-space:nowrap}` + 430px 이하 12.4px/gap 4 — 390px 한 줄.
  - **카운트다운 `3초 후 갱신`**: 자동 갱신은 `AUTO_REFRESH_MS = 5000` 이고 카운트다운이 5→1 을 세는 중간값 — 3000 잔존 없음(검수로 5·1초 왕복 확인).
  - **헤더 정리**: `⚙️ 설정·꾸미기` 버튼 제거 → `📍 장소` 줄 오른쪽 `[🌤️ 날씨]` `[👕 캐릭터]` · 드로어는 탭(`data-spd-tab`)으로 해당 그룹만 표시 · **📷 촬영 버튼은 3D 무대 안**(`.w480-cap-instage`, 트레이딩은 LIVE 필 아래 `top:33px`)으로 이동.
- **④ ❄️ 눈 날씨 · 자동 = 서울 실제 날씨(Open-Meteo) · KST 낮/밤 기본**
  - 수동 선택지 `자동 · ☀️맑음 · 🌧️비 · ❄️눈 · 🎉축제` — 눈은 공용 `spWeatherRig`(260) + 트레이딩룸 전용 `SNOW_N=240` (Points 1 드로우콜, 60fps).
  - **자동**: `https://api.open-meteo.com/v1/forecast?...current=weather_code,is_day&timezone=Asia%2FSeoul` → `localStorage` 15분 캐시 · 미수신 시 맑음 폴백 · 매핑 `71–77·85–86=눈`, `51–67·80–82·95–99=비`, 그 외 맑음 · 칩 `서울 ☀️/🌙 맑음` 등.
  - **낮/밤 기본값**: 저장값(`tr3Theme`)이 없으면 KST `06:30–18:00` 낮, 그 외 밤.
- **⑤ 🔙 뒤로가기 스택 제거 · 🧹 WebGL 컨텍스트 수명 관리**
  - 탭 전환은 `history.replaceState`(활성 항목 해시만 교체) · 가드 항목은 뒤에 1칸뿐 · `pushState` 는 오직 실제 제스처 안에서 딱 1번 — 비홈 탭에서 뒤로 1번 → 홈 · 홈에서 1번 → ‘한 번 더 누르면 종료’ 토스트 · 오버레이 열려 있으면 먼저 닫기.
  - 7개 3D 공간: `activate()` 에서만 `bootView()`(Three.js 뷰 생성) · `deactivate()` → `releaseView()` — RAF 취소 · Resize/IntersectionObserver 해제 · 씬 전체 geometry/material/texture `dispose()` · `renderer.dispose()` + `forceContextLoss()` · 캔버스 새것으로 교체(부팅 시퀀스 토큰으로 늦게 온 콜백 폐기).
  - `webglcontextlost` → `preventDefault()` + 어두운(`#0B111E`) `화면을 다시 불러오는 중…` + `[🔄 다시 열기]`(흰 상자·깨진 아이콘 0) · 1초 뒤 자동 재생성 · `webglcontextrestored` → 즉시 재생성.
- **⑥ ⚡ `급등·거래대금 TOP 10` 15초 캐시** — 워커 `v1.9.16` `/ranking/kr` TTL 20000 → **15000** · 화면 라벨 `실시간 · 네이버·한투`(4개국어) · `?` 도움말 “약 15초마다 조용히 갱신” · 배포 완료(`chartlive-proxy`, `/health` v1.9.16 · `Cache-Control: public, max-age=15`).
- **검수** (`tests/verify_v4117.py`, 390×844): 로컬 **PASS 109 · FAIL 0** · 라이브 **PASS 109 · FAIL 0** — 아이콘 불투명·maskable 안전원 · OG 새 배너 · 헤더 마크 · 빠른 바 위치/동작 · 낮 눈부심 픽셀 · ● LIVE 1점 · 매매동향 한 줄 · `실시간 · 네이버·한투` · GTA 추격 카메라 추적 · 17×17 파노라마 · 눈 날씨(240 파티클) · WebGL 컨텍스트 계수(7개 공간 왕복 2바퀴: created 19 · lost 18 · live 1 · peak 1) · 컨텍스트 유실 → 어두운 안내 → 1초 자동 복구 · 탭 11번 전환 후 history.length 증가 1칸 · 뒤로가기 1번→홈 · 홈에서 1번→‘한 번 더 누르면 종료’ 토스트 · JS 예외 0 · 가로 넘침 0.

## v4.11.6 🌃 시그니엘 60층 실사 한강 파노라마·살아 숨 쉬는 창밖 모션·날씨 연동 · 🌃 창밖 뷰 보기 · 🔐 풀화면 관제센터 (#admin) · 📷 홈 카드 미니 캡처 5곳 (2026-12-20)

![v4.11.6 라이브 — 🌃 트레이딩룸 통유리 창밖 시그니엘 60층 실사 한강 파노라마(밤) · 창밖 뷰 보기](screenshots/v4116-live-tr3-nightview.png)
![v4.11.6 라이브 — 🌧️ 하락장 비 날씨: 유리창 너머 빗줄기 + 유리 빗방울 + 어두운 비 구름 틴트](screenshots/v4116-live-tr3-rain.png)
![v4.11.6 라이브 — 🔐 풀화면 마켓라이브 관제센터 (#admin 로그인 · 설정 맨 아래 v4.11.6 5번 연속 탭 숨은 입구)](screenshots/v4116-live-admin-dash.png)
![v4.11.6 라이브 — 📷 홈 카드 미니 캡처 버튼 5곳 (한강 수온 · 투자자 매매동향 · 김치프리미엄 · 공포·탐욕 · VIX)](screenshots/v4116-live-home-minicap.png)

- **① 🌃 트레이딩룸 초고퀄 실사 한강 파노라마 + 살아 숨 쉬는 모션 + 날씨 연동 수정 + `🌃 창밖 뷰 보기`** (`v480_widgets.js` `createTrading3DView` / `mountTrading` · `window.__ML_TRADING3D.outInfo()`)
  - **실사 파노라마 WebP**: `assets/penthouse-seoul-night.webp` · `assets/penthouse-seoul-day.webp` — 1920×1080 · 품질 82 · 188KB / 184KB. 통유리 창밖을 **곡면(원통 90° 아크) 파노라마**로 감싸(밤·낮 교차 페이드) 기존 스카이라인 평면은 파노라마 로드 후 숨김.
  - **3단 라이브 모션**: ① 강물 윤슬 원호 띠(반짝 패턴 흐름) ② 빌딩 불빛 64개 미세 깜빡임 · 별빛 70개(밤) · 구름 10개 흘러감 ③ 멀리 느릿느릿 지나가는 유람선 불빛 10개 · 항공기 깜빡이는 항등등 — **3D 시차(패럴랙스)**: 카메라 오빗 yaw·틸트 pitch·줌 zoom 에 따라 창밖 그룹이 `rotY = yaw × 0.18` · `posY = −pitch × 0.6` · `scale` 로 깊이감 있게 따라 움직임.
  - **실시간 장중 날씨 수정** — 기존 `setWeather` 가 `S.weather` 만 저장하고 3D 뷰가 읽지 않아 안 보이던 원인을 규명·수정:
    - 🌧️ 하락장: 파노라마 앞 빗줄기 112줄 + 유리창 빗방울 오버레이(흐르는 물방울 텍스처) + 어두운 비 구름 틴트(파노라마 어둡게).
    - 🎆 상승장: 창밖 하늘 불꽃놀이(190 스파크 + 섬광, 0.5초 간격 발사) + **강물 반사** 6겹.
    - ☀️ 맑음: 은은한 광채(파노라마 워밍 + 소프트 글로우).
  - **`🌃 창밖 뷰 보기` 버튼**: 누르면 카메라가 통유리 앞으로 부드럽게 줌인(멍때리기 모드 · 조이스틱·이름표 숨김 · 하단 힌트). 버튼 다시 탭 / `ESC` / 다른 구역 이동·바닥 탭 시 자동 복귀.
- **② 🔐 풀화면 `마켓라이브 관제센터 (#admin)` + 숨은 진입 입구** (`v480_widgets.js` `openAdmin` · `#mlAdminConsole` · `window.__ML_ADMIN`)
  - **숨은 입구**: 설정 탭 맨 아래 `v4.11.6` 버전 숫자 **5번 연속 탭**(1.8초 이내) → 관제센터 오픈. 기존 `https://marketlive.kr/#admin` 직접 접속도 동일 지원, 일반 유저 화면 노출 0.
  - **로그인**: 기존 Supabase Auth(`marketlive.kr@gmail.com`) `signInWithPassword` 그대로 · 비밀번호는 코드에 없음 · 로그아웃/닫기(✕·ESC) 포함.
  - **📊 실시간 방문자 현황**: `https://chartlive-proxy.chartlive.workers.dev/visit` 직결 — 오늘 · 어제 · 누적 순방문자/조회수 카드 + 최근 7일 막대 · 30초 자동 새로고침.
  - **💌 1초 메시지 인박스**: Supabase `public.feedback` (오류 🐞 / 제안 💡 / 문의 ❓ 배지 · 상태 순환 `새 글→확인→완료` · 새 글 카운트 · 2탭 삭제 · `✉️ 빠른 답장` mailto 버튼 · 새로고침).
  - **🩺 시스템 헬스 체크**: `워커 /health` · `Supabase auth/v1/health` · `OKX BTC-USDT` · `data/calendar.json` — 원탭 전체 검사 + 행별 검사 (초록/빨강 점 + 응답 ms + 값).
  - **🚀 관리자 빠른 바로가기**: 구글 서치콘솔 · 네이버 서치어드바이저 · Bing 웹마스터 · Supabase · 가비아 · GitHub · X(`@marketlive_kr`) · 유튜브(`@marketlive_kr`) · 페이스북 페이지(`마켓라이브`).
- **③ 📷 홈 전 항목 1탭 미니 캡처 버튼 5곳** (`v480_widgets.js` `miniCardCanvas` · `window.__ML_MINI_CAP`, `app.js` `bindMiniCap`)
  - `🌊 한강 수온` · `📊 실시간 투자자 매매동향` · `🪙 김치프리미엄` · `😨 크립토 공포·탐욕` · `📉 증시 변동성 (VIX)` 카드 제목 옆 작은 `[📷]` — 누르면 그 카드만 다크&골드 캡처 카드(1080px PNG)로 저장·공유, 하단 **`🌐 https://marketlive.kr`** 워터마크 포함.
- **④ 보존·버전**: `google4c106aeff053445f.html` 유지 · `google-site-verification` 3개 · `naver-site-verification` 2개 · `worker/index.js` 미수정 · 남의 `screenshots/` 스테이징 0 · `chartlive.github.io` 런타임 0건.
  - 버전 일괄: `app.js v4.11.6` · `index.html ?v=4.11.6` · `sw.js ml-v4.11.6`(SHELL 에 파노라마 WebP 2장 추가) · `v480_widgets.js 4.11.6` · `v483_report.js 4.11.6` · `manifest*.json` · `en/ja/zh` · `NOTICE_LATEST = '4.11.6'` 공지 최상단 4개국어.
- **검수** (`tests/verify_v4116.py`, 390×844): 로컬 **PASS 84 · FAIL 0** · 라이브 **PASS 85 · FAIL 0** — JS 예외 0 · 가로 넘침 0 · 밤/낮 파노라마 로딩 · `창밖 뷰 보기`(ESC·구역 이동 복귀 · 패럴랙스) · 비/축제 날씨 픽셀 변화 · 버전 5번 탭 `#admin` 오픈 · 홈 미니 캡처 5곳 동작.
  - 이 환경은 셸 1회 300초 제한이라 `--shard a`(정적+홈 미니 캡처+관제센터) → `--shard b --skip-static`(트레이딩룸 파노라마·뷰·날씨) → `--merge` 순서로 나눠 돌린다.
  - 리포트: `screenshots/v4116-local-report.json` · `screenshots/v4116-live-report.json`
  - 스크린샷: `v4116-live-tr3-nightview.png` · `v4116-live-tr3-rain.png` · `v4116-live-admin-dash.png` · `v4116-live-home-minicap.png`

## v4.11.5 🌴 하와이(익절 해변) · 📦 길바닥(깡통촌) 3D 월드 2종 — 총 7대 3D 월드 · 🏄 서핑 파도 타기 · 🪙 동전 줍기 (2026-12-20)

![v4.11.5 라이브 — 🌴 하와이 익절 해변: 에메랄드 바다·밀려오는 파도 거품·야자수 5그루·선셋 티키 바(ALOHA 네온)·선베드·파라솔·서핑보드·해먹·캠프파이어 + NPC 4명 + 6액션·🏄 서핑 파도 타기](screenshots/v4115-live-hawaii3d.png)
![v4.11.5 라이브 — 📦 길바닥 깡통촌: 밤 골목 아스팔트·골판지 박스 텐트(생존)·신문지 이불·깜빡이는 주황 가로등(빛 원뿔)·빗물 웅덩이·드럼통 불·길냥이 + NPC 4명 + 6액션·🪙 동전 줍기](screenshots/v4115-live-street3d.png)
![v4.11.5 라이브 — 🎮 🏄 서핑 파도 타기 미니게임(초록 파도 존에 포인터가 들어올 때 탭 · 5콤보 클리어 ★ · 그만하기)](screenshots/v4115-live-hawaii-surf.png)
![v4.11.5 라이브 — 🎮 🪙 동전 줍기 미니게임(반짝이는 동전이 손 존에 들어올 때 탭 · 5콤보 클리어 ★ · 그만하기)](screenshots/v4115-live-street-coin.png)

- **① 🌴 하와이(익절 해변) — 6번째 3D 월드** (`v480_widgets.js` `createHawaiiView` / `mountHawaii` · `window.__ML_HAWAII3D`)
  - **비주얼**: 에메랄드빛 투명 바다 + 밀려오는 파도 3겹(하얀 거품) + 해안 거품 라인 · 고운 모래사장 · 살랑 흔들리는 야자수 5그루 · 선셋 티키 바(`ALOHA` 네온 간판) · 선베드 2개 & 파라솔 · 서핑보드 2개 · 해먹 · 캠프파이어(불꽃·불씨 파티클) · 석양 그라데이션 하늘 돔 + 해 + 반짝이는 바다. 날씨를 `🎉 축제`로 바꾸면 별·달·불꽃놀이가 뜨는 **하와이의 밤**.
  - **NPC 4명**: `익절왕` · `하와이이민` · `28478` · `야자수뷰` — 선글라스 코디, 말풍선 `"회사 때려쳤다"` `"망고주스 달다"` `"코인 고맙다"` 등 20종.
  - **행동 버튼 6종**(전부 실제 3D 변화 + Web Audio: 파도 `spFxWave` · 우쿨렐레 `spFxUkulele` · 셔터 `spFxCamera`): `🍹 칵테일 한잔` · `😎 선베드 눕기`(토글·선베드에 눕기) · `🌺 훌라춤`(레이·풀 스커트·꽃잎 훌라) · `🏄 서핑보드 들기`(손에 큰 보드+물보라) · `📸 인생샷`(플래시+폴라로이드+반짝이) · `🔥 캠프파이어`(불꽃·불빛·불씨 강화).
  - **4번째 리액션**: `🌴 익절!` → NPC 떼창 `익절! 플렉스! 🌴` (`kind: 'aloha'`).
  - **🎮 미니게임 `🏄 서핑 파도 타기`**: 포인터가 초록 파도 존에 들어올 때 탭, 5콤보 클리어(3번 놓치면 실패) · 하단 컴팩트 결과 배지 · `그만하기` · 클리어 시 큰 파도 3D 연출 + `clearSet('surf')` ★.
- **② 📦 길바닥(깡통촌) — 7번째 3D 월드** (`createStreetView` / `mountStreet` · `window.__ML_STREET3D`)
  - **비주얼**: 밤 골목 아스팔트 바닥 · 골판지 박스 텐트(지붕 덮개+손글씨 `생존`) · 신문지 이불(개미일보) · 깜빡이는 주황 가로등(빛 원뿔!) · 빗물 웅덩이/반사+파문 · 쓰레기통·쓰러진 드럼통 · 불타는 드럼통 · 지나가는 귀여운 길냥이 1마리(꼬리 살랑·하트) · 컵라면/빈 깡통 소품 · 골목 건물·불 켜진 창.
  - **NPC 4명**: `깡통1호` · `ㅁㄴㅇㄹ` · `영끌사망` · `박스대장` — 말풍선 `"박스 하나만"` `"컵라면 물좀"` `"반등 오겠지"` `"내일은 떡상"` 등 20종.
  - **행동 버튼 6종**(실제 3D 변화 + 효과음 `spFxMeow`·`spFxCanRattle`·`spFxCoin` 등): `📦 박스 들어가기`(토글·플랩 닫힘) · `📰 신문지 덮기` · `🍜 컵라면 불기`(김·입김) · `🔥 드럼통 쬐기`(불꽃·불빛·불씨 강화) · `🐱 길냥이 쓰다듬기`(냥이가 다가와 하트) · `😭 깡통 흔들기`.
  - **4번째 리액션**: `📦 복구각!` → NPC 떼창 `복구각! 📦` · `살려줘…` (`kind: 'bokgu'`).
  - **🌧️ 날씨 연동**: 비(자동 모드에서 KOSPI/BTC `-2%↓`)면 빗줄기가 더 굵어지고(`heavyRain` 260줄·굵은 빗줄기 텍스처) 슬픈 빗소리가 강화(`SP_RAIN` 940Hz·게인 0.095)돼요.
  - **🎮 미니게임 `🪙 동전 줍기`**: 굴러오는 반짝이는 동전이 손 존에 들어올 때 탭, 5콤보 클리어 · 하단 컴팩트 결과 배지 · `그만하기` · 클리어 시 동전 샤워 3D 연출 + `clearSet('coin')` ★.
- **③ ⭐ 황금 별 7종 확장**
  - `CLEAR_DEFS`에 `surf`(하와이 서핑 파도 타기)·`coin`(길바닥 동전 줍기) 추가 → `clearCount()` 최대 7. `starStr()`·오라 `setCount()` 상한 5→7, 오라 단계(`auraLevelOf`)는 5개 이상 전설 황금 오라 유지.
- **④ 🧭 7대 공간 탭 — 390px 4+3 두 줄 정리**
  - `📍 장소` 탭이 7개(`예배당 · 법당 · 트레이딩룸 · 화성 · 한강 · 하와이 · 길바닥`)가 되어 390px에서 12열 그리드로 **1줄 4개 + 2줄 3개**로 정리(버튼 잘림 0). 자유 카메라·조이스틱·코디·미니 펫·별 오라·Supabase 멀티플레이어·근접 배지·말풍선·포토모드·`?` 도움말(4개국어) 7대 공간 동일 지원.
- **버전**: `app.js v4.11.5` · `index.html ?v=4.11.5` · `sw.js ml-v4.11.5` · `v480_widgets.js 4.11.5` · `v483_report.js 4.11.5` · 공지 최신 `v4.11.5`.
- **검수** (`tests/verify_v4115.py`, 390×844): 로컬 **PASS 93 · FAIL 0** · 라이브 **PASS 93 · FAIL 0** · JS 예외 0 · 가로 넘침 0 · `chartlive.github.io` 런타임 0건.
  - 이 환경은 셸 1회 300초 제한이라 `--shard a`(정적+탭 공통+하와이) → `--shard b --skip-static`(길바닥+별 7개) → `--merge` 순서로 나눠 돌린다.
  - 리포트: `screenshots/v4115-local-report.json` · `screenshots/v4115-live-report.json`
  - 스크린샷: `v4115-live-hawaii3d.png` · `v4115-live-street3d.png` · `v4115-live-hawaii-surf.png` · `v4115-live-street-coin.png`

## v4.11.4 🌐 marketlive.kr 정식 오픈 통일 · ⚙️ 문의 카드 이동 · 🔠 보통 글씨 확대 · 🛡️ P0 데이터 신뢰 수정 (2026-12-20)

![v4.11.4 라이브 — 🎉 정식 오픈 슬림 1줄 배너 + 커진 보통 글씨(1.07) + 야간 마감·주말 해외 추정 배지·차이 안내](screenshots/v4114-live-home-banner.png)
![v4.11.4 라이브 — ⚙️ 설정: 언어 바로 아래 ✉️ 문의·오류 제보·제안 카드 + 관리자 링크 숨김](screenshots/v4114-live-settings-contact.png)
![v4.11.4 라이브 — 📷 캡처 카드 워터마크 🌐 https://marketlive.kr](screenshots/v4114-live-cap-watermark.png)

- **① 🌐 `chartlive.github.io` → `marketlive.kr` 전수 교체 (런타임 0건)**
  - `index.html` canonical·hreflang 5종·og:url·og:image·twitter:image·JSON-LD(WebSite/WebApplication)·안드로이드 크롬 인텐트(`intent://marketlive.kr/...`), `app.js` `CAP_SITE = 'marketlive.kr'`·캡처/리포트/기사 카드 워터마크·공유 문구·딥링크, `v480_widgets.js` 3D 포토모드 스탬프·소개/공유 링크, `v483_report.js` 딥링크·캡처 푸터, `manifest*.json`·`sw.js`·`README.md` 라이브 주소까지 전부 교체.
  - `worker/index.js` — `SITE_URL`·`SHARE_FALLBACK_IMG`·`SHARE_BRAND`·`RPT_SITE`·공유 미리보기 publisher·UA 도 marketlive.kr 로 바꿔 재배포. `ALLOWED_ORIGINS`의 `https://chartlive.github.io` 는 구 주소 호환용으로만 유지.
  - GSC 소유확인 `google4c106aeff053445f.html` 유지 · `google-site-verification` 3개(기존 2 + `marketlive.kr` 속성 `lctvsi9…`) · `naver-site-verification` 2개 유지.
- **② 🎉 정식 오픈 공지 — 홈 슬림 1줄 배너 + 공지사항 최상단**
  - 홈 상단 `🎉 공식 도메인 marketlive.kr 정식 오픈! 북마크를 새 주소로 변경해 주세요` `[✕]` — 팝업 아님, 닫으면 `localStorage(ml.openBannerClosed)` 로 영구 닫힘.
  - `NOTICE_LATEST = '4.11.4'` 공지 최상단 카드(4개국어): 공식 도메인 정식 오픈 · 검색엔진 4대장 등록(구글 서치콘솔·Bing/IndexNow·다음·네이버 서치어드바이저) · 1초 관리자 메시지함 개통 · 5대 3D 월드·불꽃놀이 업그레이드 · 글씨 크기·P0 데이터 신뢰 수정.
- **③ ⚙️ 설정 탭 — 문의 카드 이동 + 관리자 링크 숨김**
  - `✉️ 문의 · 오류 제보 · 제안`(marketlive.kr@gmail.com · 주소 복사 · 메일 보내기 · 💬 1초 메시지 보내기) 카드를 **언어 바로 아래 칸**으로 이동.
  - 일반 화면 하단의 `관리자` 링크는 `hidden` — `#admin` URL 직접 접속으로만 열림(기존 그대로, 관리자 비밀번호 입력 화면 확인).
- **④ 🔠 기본 글씨 크기(`보통`) 한 단계 확대**
  - `FONT_SCALES` 보통 `1.0 → 1.07`(작게 0.96 · 크게 1.15 · 아주 크게 1.23). 390px 전 화면 가로 넘침 0.
  - `--tx-2`·`--tx-3` 회색 보조 텍스트 대비를 다크·라이트 모두 소폭 상향.
- **⑤ 🛡️ P0 데이터 신뢰 수정**
  - **코스피200 선물 3곳 기준 규명**: 홈 티커 `791.60` = KRX 코스피200 선물(F 202703) **야간장 마감**(12/19 06:00, 주간 마감 782.55 기준), 주말·야간 해외 추정 카드 `801.90 pt` = **OKX 해외 무기한 선물**(코스피200 현물지수 종가 790.88 대비 +1.39%) 추정, 리포트 `791.60` = **12.18(금) 미장 마감 리포트**(12.19(토) 06:15 KST 발행)의 코스피200 야간선물. 추정 카드에 `주말 해외 추정` 배지 + `홈 791.60(KRX 야간 마감) ≠ 여기 801.90 pt(OKX 추정) — 기준 시장이 달라요` 1줄 안내, 리포트 배너·헤더·본문에 `기준일` 명시 + 오늘 날짜가 아니면 상단에 `📅 이 리포트는 … 기준 · … 발행 리포트예요 (오늘 … 기준 아님)` 안내, 지표 배지 `야간 마감`.
  - **휴장 배지·문구 정리**: 주말 CME 휴장 해외선물은 `선물` 대신 `마감`(`marketState` 가 `futOpenNow()` 확인), AI 증시 비서 헤더 배지는 KRX 정규장(평일 09:00~15:30) 밖이면 빨간 `● 실시간` 대신 회색 `● 마감`. AI 비서 문구 `한도 0` → `무료 이용`(4개국어).
  - **이상값 처리**: 극소 코인은 유효숫자 4자리 이상으로 소수점을 자동 확대(`SHIB 0.004410원`, 변동 `▼ 0.00007000`). 스테이블코인(USDT·USDC·USDS…)이 원/달러 환율과 ±5% 넘게 괴리하면(예: USDS 4,374원 vs 환율 1,344원 → +225%) `⚠ 이상값 괴리`, 등락률 ±30% 초과 종목은 `⚠ 이상값` 배지 — 목록 행·상세 시세 아래 경고 표시.
  - **뉴스 건수 통일**: 48시간 필터·200건 컷을 먼저 적용해 `NEWS.pool = NEWS.items` — 목록·칩·핫뉴스·캡처가 모두 같은 건수를 센다(예: 전체 153 = 목록 153 = pool 153).
  - **추천 관심종목**: 기본 8종목(`DEFAULT_WATCH`, 직접 편집 전)은 홈·관심종목 탭·설정에서 `추천 관심종목`, 담기/빼기로 편집하면 `내 관심종목`.
- **버전**: `app.js v4.11.4` · `index.html ?v=4.11.4` · `sw.js ml-v4.11.4` · `v480_widgets.js 4.11.4` · `v483_report.js 4.11.4` · worker 재배포 · 공지 최신 `v4.11.4`.
- **검수** (`tests/verify_v4114.py`, 390×844): 로컬 **PASS 88 · FAIL 0** · 라이브 **PASS 108 · FAIL 0** · JS 예외 0 · 가로 넘침 0 · `chartlive.github.io` 런타임 0건.
  - 이 환경은 셸 1회 300초 제한이라 `--shard a`(정적+홈·배너·설정·캡처·뉴스) → `--shard b --skip-static`(선물 마감·코인 이상값·리포트 기준일·#admin) → `--merge` 순서로 나눠 돌린다.
  - 리포트: `screenshots/v4114-local-report.json` · `screenshots/v4114-live-report.json`

## v4.11.3 🎆 한강 불꽃놀이 수정·쇼 업그레이드 · 🎹 파이프오르간 3D · 🔔 아멘 종·촛불·⛵ 종이배·🥤 자판기 강화 · 5대 공간 행동 전수검수 (2026-12-20)

![v4.11.3 라이브 — 🎆 한강 불꽃놀이: 맑음(기본) 날씨에서도 정면 밤하늘에 다발로 팡! 팡! · 색색 파티클·섬광·상승 꼬리·강물 반사](screenshots/v4113-live-hanriver-fireworks.png)
![v4.11.3 라이브 — 🎹 예배당 파이프오르간 3D 연주(제단 좌우 파이프 순차 점등 + 금빛 음표 파티클)](screenshots/v4113-live-chapel-organ.jpg)
![v4.11.3 라이브 — 🔔 아멘 종: 종 빛무리 + 금빛 종소리 파동 링 3겹](screenshots/v4113-live-chapel-bell.jpg)
![v4.11.3 라이브 — ⛵ 한강 소원 종이배: 보이는 수면 위를 흐르며 잔물결 링](screenshots/v4113-live-hangang-boat.jpg)

- **① 🎆 한강 불꽃놀이 — 원인 규명 + 수정 + 쇼 업그레이드**
  - **원인**: 불꽃 입자(`fw`)가 `festK > 0.02`, 즉 **날씨가 `축제`일 때만** `visible` 이 켜지고 입자 갱신도 그 안에서만 돌았음. 기본 날씨(`맑음`)에서는 `view.firework()` → `wRig.burst()` 가 배열만 채우고 화면에는 아무것도 안 보였음(말풍선 `🎆 불꽃놀이 펑펑!`·효과음·화면 흔들림만 나옴).
  - **수정**: `spWeatherRig` 불꽃 시스템을 날씨와 무관하게 동작하도록 재작성 — 살아있는 입자(`fLive > 0`)가 있으면 항상 렌더·갱신. 공기저항+중력 포물선 · 깜빡이는 페이드 · 흰색 속살 · 2색 배합 · **터질 때 섬광 스프라이트** · **상승 꼬리(셸) 발사** · **강물 반사 글로우(옵션 `mirrorY`)**.
  - **한강 쇼(`HG_FW_SHOW`, 12발 · 약 4초 발사 · 잔상 포함 약 6초)**: 카메라 정면 하늘 밴드(y 7.6~9.8 · z -11~-15)에서 `-4.4 → 3.8 → 0.2 → -1.6 → 5.4 → -6.2 → 1.4(대형) → 피날레 3발 동시 → 마무리 2발`, 각 발은 상승 꼬리를 그린 뒤 팡! 터짐. 폭죽 소리도 쇼 박자에 맞춰 이어서 재생.
  - `getState().hangang.fwInfo` = `{ fest, live, scheduled, shells, flashes }` (검수용).
- **② 🎹 예배당 파이프오르간 — 소리만 나던 버튼에 3D 연주 추가**
  - 제단 좌우에 **파이프 2뱅크(각 7관 · 금속 파이프 + 월넛 케이싱)** 를 설치하고, 누르면 파이프가 물결처럼 차례로 빛나며(emissive 0.18 → 2.6) 1.75초간 연주. 파이프 봉우리에서 **금빛 음표 파티클**이 솟고 따뜻한 포인트 조명이 깜빡임.
- **③ 🔔 아멘 종 · 🕯️ 촛불 강화**
  - 아멘 종: 종 주변 빛무리 + **금빛 종소리 파동 링 3겹**이 퍼지고 종 위치에서도 금빛 파티클이 솟음(바닥 파동 링도 더 두껍게).
  - 촛불: 촛불대에 **따뜻한 불빛 무리(글로우)** 가 함께 번짐.
- **④ ⛵ 한강 소원 종이배 · 🥤 자판기 캔커피 수정**
  - 종이배: 기존 경로(z -2.4 → -10)는 데크에 가려 안 보였음 → **보이는 수면 밴드(z -11.5 → -19.6)** 를 따라 미끄러지며 **잔물결 링 2겹**을 남기고 크기·글로우를 키움.
  - 자판기 캔: 손에 든 잔만 보이던 것을 **자판기 입구에서 캔이 포물선으로 튀어나와 손으로 날아오는** 연출과 자판기 글로우 펄스를 추가.
- **⑤ 🧭 5대 공간(예배당·법당·트레이딩룸·화성·한강) 행동 버튼 전수검수**
  - `v480_widgets.js` 에 검수용 캔버스 스냅 `snapData(w,h)`(view.snap 동기 render 직후 같은 태스크에서 2D 캔버스로 읽기)를 다섯 세계 api에 추가.
  - Playwright 390×844 실클릭 — 예배당 9 · 법당 9 · 트레이딩룸 구역 5 + 문맥행동 10 + 오버레이 2 · 화성 5 · 한강 9(미니게임 제외) = **모든 행동에서 3D 픽셀 변화 확인**. 버튼만 눌리고 화면이 안 바뀌던 것은 위 ①(불꽃놀이) · ②(오르간) · ④(종이배·자판기) 였고 이번에 전부 실제 3D 동작으로 고침.
- **➕ 네이버 서치어드바이저 2번째 소유확인 메타태그**: `index.html` 기존 `naver-site-verification` 바로 아래에 `021ea983846ee32fa5528f86e4fbe1ed4fd75675` 추가(기존 태그 유지).
- **버전**: `app.js v4.11.3` · `index.html ?v=4.11.3` · `sw.js ml-v4.11.3` · `v480_widgets.js 4.11.3` · 공지 타임라인 최신 `v4.11.3`.
- **검수** (`tests/verify_v4113.py`, 390×844): 로컬 **PASS 110 · FAIL 0** · 라이브 **PASS 90 · FAIL 0** · JS 예외 0 · 사이트 리소스 오류 0 · 가로 넘침 0.
  - 이 환경은 셸 1회 300초 제한이라 `--shard a`(정적+불꽃놀이+예배당+법당) → `--shard b`(화성+한강+트레이딩룸) → `--merge` 순서로 나눠 돌린다(인자 없이 실행하면 전부 한 번에). SwiftShader 저프레임에서 WebGL 컨텍스트가 가끔 끊기면 페이지를 새로 열어 같은 행동만 재시도하고, 컨텍스트 손실을 실패로 세지 않는다.
  - 리포트: `screenshots/v4113-local-report.json` · `screenshots/v4113-live-report.json` · 행동별 픽셀 변화: `screenshots/v4113-{local,live}-actions.json`
  - 스크린샷: `v4113-live-hanriver-fireworks.png` · `v4113-live-chapel-organ.jpg` · `v4113-live-chapel-bell.jpg` · `v4113-live-hangang-boat.jpg` (+ `v4113-live-hangang-vending.jpg`).

## v4.11.2 🎁 출석 도장판·한정 보상 · ✉️ 문의 메일 통일 · 💬 1초 관리자 메시지 · 🧭 장소 탭 정렬 (2026-12-20)

![v4.11.2 라이브 — 🎁 출석 도장판: 1~7일 한 주 스탬프 · 현재/최고/누적 · 오늘의 투자 한 줄 · 3/7/30일 한정 보상(해금/잠금)](screenshots/v4112-live-checkin.png)
![v4.11.2 라이브 — ✉️ 설정 문의 카드(marketlive.kr@gmail.com) + 💬 1초 관리자 메시지 바텀시트(전송 실패 시 메일 복사 폴백)](screenshots/v4112-live-contact-msg.png)
![v4.11.2 라이브 — 🧭 📍 장소 5탭(예배당·법당·트레이딩룸·화성·한강)이 390px에서 전부 또렷이 보이고 ⚙️ 설정·꾸미기는 위 줄로 분리](screenshots/v4112-live-meta-places.png)

- **① 🎁 출석 도장판 + 3/7/30일 한정 무료 보상 (0원!)**
  - 3D 헤더의 **`🔥 N일`** 배지를 누르면 열리는 **출석 도장판 모달**: `1일~7일` 한 주 스탬프판(찍은 날 🔥 · 오늘 강조), **`현재 N일 연속` · `최고 N일` · `누적 N일`**, 오늘의 짧은 투자 한 줄 명언(4개국어, 날짜별 순환).
  - **하루 1회 자동 도장 체크**: 그날 첫 방문에 `ml.v480.streak` 가 자동 누적되고 작은 토스트(`🎁 출석 도장 찍혔어요! 🔥 N일 연속` + **`도장판 보기`** 버튼)가 하루 한 번만 뜬다. 같은 날 재방문은 중복 증가 0.
  - **한정 코스메틱 자동 해금** — 한 번 해금되면 유지(최고 기록 `best` 기준), `👕 코디·펫` 패널에 잠금/해금 상태(`🔒` · `✨`) 표시:
    - **3일 연속** → 한정 액세서리 **`🕶️ 황금 선글라스`** (3D 아바타 금테 선글라스 · 액세서리 5번)
    - **7일 연속** → 한정 레어 펫 **`🐉 황금 드래곤`** (귀여운 저폴리 Three.js — 날갯짝 퍼덕임, 5대 3D 공간에서 뒤따라옴)
    - **30일 연속** → 전설 **`👑 고인물` 왕관 배지**(헤더 오로라 그라데이션) + **오로라 이펙트**(내 아바타 발밑 3겹 초록·하늘·보라 오로라 띠)
  - 저장: `localStorage ml.v480.streak { last, n, best, total }` · `ml.v480.stampToastDay`.
- **② ✉️ 공개 문의 메일 `marketlive.kr@gmail.com` 통일 + AdSense 준비 페이지**
  - **설정 → `✉️ 문의 · 오류 제보 · 제안` 카드**: 메일 주소 표시 · **`📋 주소 복사`** · **`📧 메일 보내기`**(`mailto:marketlive.kr@gmail.com`) · **`💬 1초 메시지 보내기`** 버튼 · `?` 도움말.
  - 정적 페이지 **`about.html`**(서비스 소개 · 주요 기능 · 무료 안내 · 데이터 출처) · **`privacy.html`**(개인정보처리방침 — 로컬 `localStorage` 저장 항목 · 광고 쿠키/애드센스 안내 · 익명 메시지 수집 최소화 · 문의 `marketlive.kr@gmail.com`) 를 한글 기본으로 작성하고 설정 하단 링크(`마켓라이브 소개` · `개인정보처리방침`) · `sitemap.xml` · `sw.js` 셸에 연결.
- **③ 💬 1초 관리자 메시지 보내기 + 오빠 전용 보안 `#admin` 인박스 (Supabase `feedback` + Auth + RLS)**
  - **일반 유저 로그인 없음 유지** — 바텀시트에서 유형(`🐞 오류 신고` / `💡 기능 제안` / `❓ 기타 문의`) · 메시지(필수, 500자 카운터) · 회신 연락처/닉네임(선택) → `POST https://fvcoprscemoithxmksoo.supabase.co/rest/v1/feedback`(publishable key · `Prefer: return=minimal`). 기본 욕설 필터(`***`) · 모든 출력 `esc()` 이스케이프.
  - **실패해도 안 깨짐**: 테이블 미생성(404)·네트워크 오류 시 `"전송이 지연됐어요. 아래 메일 복사 버튼으로 바로 보내 주실 수 있어요!"` + `📋 marketlive.kr@gmail.com 복사` · `📧 메일로 보내기` 폴백. 정상(201)이면 `메시지를 보냈어요!` 완료 화면.
  - **`#admin` 해시(또는 설정 맨 아래 아주 작은 `관리자` 링크)**: 메뉴에 노출되지 않는 관리자 인박스. **하드코딩 비밀번호 0건** — Supabase Auth `POST /auth/v1/token?grant_type=password` 로 로그인해 받은 세션 `access_token` 으로만 `feedback` `SELECT` · 상태 변경(`새 글 → 확인 → 완료`) · 삭제(2번 클릭 확인). 세션은 `sessionStorage` 에만.
  - **SQL 마이그레이션**: `docs/supabase-feedback-rls.sql` — `public.feedback` 테이블 + RLS(`anon` = `INSERT`만 · `SELECT/UPDATE/DELETE` = `auth.jwt() ->> 'email' IN ('marketlive.kr@gmail.com','kangseok1009@gmail.com')` 관리자만) + 권한/시퀀스 grant. 비밀값 없음. (대시보드 SQL Editor 에서 실행, 관리자 계정은 Authentication → Users 에서 생성.)
- **④ 🧭 📍 장소 줄 390px 정렬 수정**
  - `📍 장소` 줄에서 `⚙️ 설정·꾸미기` 를 별도 줄(오른쪽 정렬)로 분리하고 장소 탭 5개를 한 줄 5등분해, 390px에서도 **`예배당 · 법당 · 트레이딩룸 · 화성 · 한강`** 이 잘림 0으로 모두 보인다.
- **➕ 구글 서치콘솔 소유권 확인 메타태그 추가**: `index.html` `<head>` 의 기존 `google-site-verification` 바로 아래에 `x2qVDKSuSo72_PQH5TFE1jvaGJhVG52ssd29Gg6q4q0` 태그를 추가(기존 태그 유지).
- **버전**: `app.js v4.11.2` · `index.html ?v=4.11.2` · `sw.js ml-v4.11.2` · `v480_widgets.js 4.11.2` · 공지 타임라인 최신 `v4.11.2`.
- **검수** (`tests/verify_v4112.py`, 390×844): 정적 + 로컬/라이브 각 **PASS 72 · FAIL 0** · JS 예외 0 · 사이트 리소스 오류 0 · 가로 넘침 0.
  - 리포트: `screenshots/v4112-local-report.json` · `screenshots/v4112-live-report.json` · 스크린샷: `v4112-live-checkin.png` · `v4112-live-contact-msg.png` · `v4112-live-meta-places.png` (+ `v4112-live-checkin7.png` · `v4112-live-checkin30.png` · `v4112-live-dragon.png`).
  - 3일 연속 시드 → 자동 도장 토스트 · 도장판 모달(7칸·3 스탬프·명언·보상 3종) · 🕶️ 선글라스 해금/착용 · 🐉 드래곤 잠금 토스트 · 7일 완주·드래곤 착용(3D 펫 visible) · 30일 고인물 배지+오로라 3겹 · 설정 문의 카드 복사/mailto · 1초 메시지 유효성·POST 본문·404 폴백·201 완료·욕설 필터·XSS 0 · #admin 해시 로그인 폼·실패/성공·목록(토큰 Bearer)·상태 PATCH·삭제 DELETE·로그아웃 · 하드코딩 비번 0 · 📍 장소 5탭 clip 0 · 구글 확인 태그 2개.

## v4.11.1 🌍 한글 메인+다국어 SEO · 🎨 금색 아이콘 통일 · 📜 뉴스 탭 스크롤 유지 · 🙏 공간별 리액션 · 🧭 3D UI 정리 (2026-12-20)

![v4.11.1 라이브 — 🧭 메타버스 3D UI 정리: 상단 2줄(헤더+📍 장소·⚙️ 설정·꾸미기) · 하단 💬 말풍선·리액션 / ✨ 행동 / 🎮 미니게임](screenshots/v4111-live-meta-clean.png)
![v4.11.1 라이브 — ⚙️ 설정·꾸미기 드로어를 펼친 모습(날씨·카메라·캐릭터·👕 코디·펫)](screenshots/v4111-live-meta-drawer.png)
![v4.11.1 라이브 — 🪷 법당에서 4번째 리액션 '성불' 클릭 → NPC 떼창(성불하세요!·나무아미타불·연꽃 피워요) 합장 모션](screenshots/v4111-live-temple-react.png)

- **① 🌍 한글 메인 + 영·일·중 다국어 SEO**: `[#98903]` `[#98923]` `[#98938]`
  - 메인 루트(`https://chartlive.github.io/`)는 `<html lang="ko">` · 한글 `<title>마켓라이브 · 실시간 코스피·미장·선물·코인·환율</title>` · 한글 description · `og:locale=ko_KR` · `og:site_name=마켓라이브` · `og:title`/`og:description`/`twitter:title`/`twitter:description` 전부 한글 기본. JSON-LD `WebSite`+`WebApplication` `name:"마켓라이브"` · `alternateName:["MarketLive","マーケットライブ","市场直播"]` · `inLanguage:"ko-KR"`.
  - `hreflang` 5개 상호 연결(ko `/` · en `/en/` · ja `/ja/` · zh `/zh/` · x-default `/`), `canonical` 자기 자신.
  - 정적 다국어 진입 페이지 `/en/index.html` · `/ja/index.html` · `/zh/index.html` — 각 언어 `lang`/`title`/`description`/`og:*`/`twitter:*`/`hreflang`/`canonical` + 검색엔진이 읽는 해당 언어 소개 본문 + **`/?lang=en|ja|zh`** 앱으로 들어가는 버튼(텍스트 보존, 메타 리프레시 없음).
  - 앱 언어 기본값: URL `?lang=` > `localStorage ml.lang` > **한국어(`ko`)** — 저장된 언어가 없으면 브라우저 언어와 무관하게 항상 한글. `?lang=` 으로 들어오면 저장되어 이어진다. 기존 `KO/EN/中文/日本語` 전환 버튼은 그대로.
  - `manifest.json`(신규 · `manifest.webmanifest` 와 동일 사본) `lang:"ko"` · `name/short_name:"마켓라이브"` · `sitemap.xml` 루트+en+ja+zh+기존 페이지 `lastmod 2026-12-20` 최신화.
- **② 🎨 전 플랫폼 금색 마켓라이브 아이콘 통일**: `[#98913]` `[#98918]`
  - 구글 검색 파란 지구본 대신 금색 마켓라이브 로고: `/favicon.ico`(16/32/48 멀티 ICO) · `/icons/icon-16·32·48·96·192·512.png` · `/icons/apple-touch-icon.png`(180) · `/icons/og-share.png`(1200×630 · 금색 로고 + 한글 **`마켓라이브`** 타이틀).
  - `<head>` 에 `<link rel="icon">`(16~512) · `<link rel="shortcut icon">` · `<link rel="apple-touch-icon">`(180) · `og:image`/`twitter:image` 절대 URL(`https://chartlive.github.io/icons/og-share.png?v=4.11.1`) 연결, `manifest` 아이콘도 4.11.1 로 교체.
  - **[#99166] PWA 스플래시 흰 테두리 제거**: `icon-192` · `icon-512` · `icon-maskable-512` · `apple-touch-icon` **전부 투명 픽셀 0 · #0B111E 불투명 풀블리드**, `icon-maskable-512.png` 로고는 **중앙 62% 안전 원**(반지름 28.5%) 안에 배치하고 바깥은 끝까지 `#0B111E`. `manifest.json` `background_color`/`theme_color` `#0b111e` · `purpose:"any"`(192/512)와 `purpose:"maskable"`(icon-maskable-512) 별도 항목(`"any maskable"` 혼용 없음) · `index.html` `<meta name="theme-color" content="#0b111e">` + 최상단 인라인 `background:#0b111e`(`#splashBg`).
  - ⚠️ 삼성 인터넷(PWA)은 기존 앱 아이콘 삭제 후 재설치해야 새 스플래시 아이콘이 반영됩니다.
- **③ 📜 뉴스 `Top10` 펼친 채 `국내/해외/코인` 탭 전환 시 스크롤 점프 수정**: `[#99021]`
  - 뉴스 서브탭 클릭 핸들러의 `appScrollTo(0, true)` 제거 → `newsHoldScroll()` 이 재렌더 중 목록 최소 높이를 보존하고 렌더 직후 + `requestAnimationFrame` 2회까지 원래 `scrollTop` 을 그대로 복원. Top10 을 펼친 상태에서 국내 → 해외 → 코인을 눌러도 스크롤 점프 0.
- **④ 🙏 공간별 4번째 빠른 리액션 버튼 맞춤 변경**: `[#99036]`
  - 예배당 `🙏 아멘`(NPC: `아멘!`·`할렐루야!`·`주님 믿습니다` + 합장) · 법당 `🪷 성불`(NPC: `성불하세요!`·`나무아미타불`·`반등 기원!` + 합장) · 트레이딩룸 `📈 익절각`(NPC: `익절 가자!`·`원칙 매매!` + 환호) · 화성 `🚀 투더문`(NPC: `달 지나 화성!`·`10만불!`·`산소 아껴!` + 점프) · 한강 `🌊 버티자`(NPC: `수온 괜찮아!`·`같이 버티자!` + 응원).
  - 아멘 떼창에서 타 종교 표현(`성불하자`·`부처님 아멘`) 제거 — 예배당은 기독교 표현만. 트레이딩룸은 NPC가 없어 내 캐릭터가 환호 포즈(`cheer`)와 함께 공간 맞춤 대사를 말풍선으로 이어서 외친다.
- **⑤ 🧭 메타버스 3D UI 깔끔 정리**: `[#99044]`
  - 상단 2줄: 헤더 줄(공간명 · `🔥 N일` · 라벨/툴팁 정리된 `도움말 / 화면 / 소리 / 촬영`) + `📍 장소` 줄(`예배당·법당·트레이딩룸·화성·한강` + 우측 **`⚙️ 설정·꾸미기`** 토글, **기본 접힘**).
  - `⚙️ 설정·꾸미기` 드로어: `🌤️ 날씨`(자동/맑음/비/축제 + 실시간 칩) · `🎥 카메라`(＋/－/↺) · `👤 캐릭터`(남자/여자) · `👕 코디·펫`(코디 패널 · 펫 5종) — 이름표 줄로 정돈.
  - 하단 3구역 소제목: **`💬 말풍선 · 리액션`**(입력창 + 공간 맞춤 4종 리액션) / **`✨ 행동`**(무릎 꿇기·촛불·라면 등 일반 액션) / **`🎮 미니게임`**(황금 말씀 함·목탁 리듬·로켓 등).
  - 기존 기능(펫·코디·날씨·줌·전체화면·소리·캡처·멀티플레이어·별 오라·그만하기) 100% 유지.
- **버전**: `app.js v4.11.1` · `index.html ?v=4.11.1` · `sw.js ml-v4.11.1` · `v480_widgets.js 4.11.1` · 공지 타임라인 최신 `v4.11.1`.
- **검수** (`tests/verify_v4111.py`, 390×844): 정적 + 로컬/라이브 각 **PASS 70 · FAIL 0** · JS 예외 0 · 사이트 리소스 오류 0 · 가로 넘침 0.
  - 한글 기본 lang/title/og/hreflang/JSON-LD · `/en/` `/ja/` `/zh/` HTTP 200 + 언어별 메타 + CTA `/?lang=` → 앱 언어 전환 · favicon.ico/icon-48/96/192/512/og-share HTTP 200 + 실크기 · 전 아이콘 불투명 #0B111E + maskable 62% 안전 원 · manifest purpose 분리 · 뉴스 Top10 펼친 후 국내→해외→코인 스크롤 점프 0 · 5대 공간 4번째 리액션 문구·떼창·모션 · 상단 2줄 접힘/드로어 펼침/하단 3구역 라벨.

## v4.10.6 🐾 미니 펫 4종 · 📣 NPC 떼창 · ✨ 별 오라 · 🔥 출석 불꽃 · ★ NPC 별 · 🚪 그만하기 (2026-12-20)

![v4.10.6 라이브 — 🐾 미니 펫(황소)이 뒤따라오고 ✨ 5별 전설 황금 오라가 빛난다](screenshots/v4106-live-pet-aura.png)
![v4.10.6 라이브 — 📣 가즈아! 1초 리액션 → NPC 전원 떼창(점프·환호 말풍선·폭죽)](screenshots/v4106-live-npc-crowd.png)
![v4.10.6 라이브 — 🥁 목탁 리듬 진행 중 🚪 그만하기 버튼(하단 고정)](screenshots/v4106-live-rhythm-quit.png)

- **① 🐾 나 따라다니는 3D 미니 펫 4종 (`🐂 황소 · 🐻 곰 · 🐕 시바견 · 🤖 미니 로봇` + 없음)**:
  - `👕 코디` 패널 안에 **펫 선택 섹션** 추가 (`없음 / 🐂 황소 / 🐻 곰 / 🐕 시바견 / 🤖 로봇`) → `localStorage ml.v480.avatarStyle.pet` 저장, 새로고침 후에도 유지.
  - 귀여운 저폴리(flatShading) Three.js 펫이 **5대 3D 공간 모두**(⛪ 예배당 · ☸️ 법당 · 🖥️ 트레이딩룸 · 🌉 한강 · 🚀 화성)에서 내 아바타 **뒤·옆(약 0.95m 뒤, 0.42m 옆)**을 부드럽게 따라다닌다 — 장애물·카메라·이동에 전혀 관여하지 않는다(장식 전용, 끼임 0).
  - **실시간 장 연동 모션**: KOSPI/BTC 등락률(`WX.pct`, 절댓값 큰 쪽)이 **상승이면 방방 뛰며 신나하고**(hop·꼬리 흔들기·팔 들썩), **하락이면 풀 죽어 웅크리는** 반응(몸 74%로 웅크림·고개 숙임·다리 접힘·로봇은 눈 흐려짐, `spUpdatePet`).
- **② 📣 NPC 떼창 리액션**:
  - 말풍선 1초 리액션(`🚀 가즈아!`, `😭 살려줘`, `🍜 라면각`, `🙏 아멘`)을 누르면(같은 말을 직접 입력해도) **주변 NPC 전원**이 **0.1~0.6초 시차**로 동시에 반응(`chorusRun` · `chorusDelay` · `chorusStepNpc` · `chorusPoseRig`):
    - `가즈아!` → 다 같이 점프 + 환호 말풍선(`가즈아! 🚀`, `떡상 가즈아!`, `100배 가즈아!` …) + **폭죽 이펙트**(`wRig.burst`)
    - `살려줘` → 다 같이 웅크림 + `나도 물렸다…` · `같이 버티자` · `살려줘 ㅠㅠ`
    - `라면각` → 라면 드립 말풍선 `물 올려` · `김치도 챙겨` · `계란 하나 넣자`
    - `아멘` → 합장(기도) 모션 + `아멘! 🙏` · `성불하자`
  - **실시간 큰 급등락 연출에도 자연스럽게 반응**: 날씨가 축제(KOSPI/BTC ≥ +2%)로 바뀌면 `가즈아` 떼창, 비(≤ -2%)로 바뀌면 `살려줘` 떼창이 자동으로 터진다(`computeWx`).
  - 적용 공간: NPC가 있는 4개 3D 공간(예배당 5명 · 법당 4명 · 한강 3명 · 화성 4명). 트레이딩룸은 원래 NPC가 없다.
- **③ ✨ 황금 별(`★`) 오라 + 일일 출석 불꽃(`🔥 N일`)**:
  - 내 미니게임 클리어 별(`ml.v480.clear`, 0~5개)에 따라 **캐릭터 발밑 오라**(`spBuildAura`):
    - `1~2개` → 은은한 금색 링(level 1)
    - `3~4개` → 회전하는 반짝이 링 8개 + 보조 링(level 2)
    - **`5개` 올클리어** → 화려한 **전설 황금 오라** + 회전 반짝이 + **위로 떠오르는 별 파티클 12개**(level 3)
  - **일일 출석 불꽃(`localStorage ml.v480.streak`)**: 하루 1회 방문 시 KST 날짜 기준으로 연속 출석 일수를 자동 누적(어제 방문 → +1, 오늘 재방문 → 그대로, 오랜만 → 1부터) → 3D 헤더에 작은 배지 **`🔥 N일`** 표시(`streakLoad`).
- **④ ★ NPC 봇에도 랜덤 별(`0~5개`)** (`[#98497] 봇들 별 몇개씩 달아줘 ㅋ`):
  - 고정 시드 해시(`npcStarCount(seed)`)로 4개 3D 공간 NPC 16명의 이름표 위에 **황금 별 0~5개**를 표시 — `0개(뉴비)`부터 `★★★★★(고인물)`까지 골고루 섞였다(예배당 4·1·5·1·2 / 법당 2·4·1·5 / 한강 5·3·0 / 화성 5·0·2·4).
- **⑤ 🚪 미니게임 `그만하기` 버튼** (`[#98556] 미니게임 목탁게임처럼 긴거는 그만하기 버튼 만들자`):
  - `🥁 목탁 리듬`(20초)을 비롯한 **미니게임 5종 패널 전부**에 선명한 빨간 **`그만하기`** 버튼(`.w480-game-quit`): 📜 말씀 함 · 🥁 목탁 리듬 · 📈 5초 급등/급락 · 🍜 황금 라면 · 🚀 로켓 발사.
  - 누르면 타이머·판정·사운드·노트를 즉시 정리하고 패널을 닫는다(`rhQuit` · `gsQuit` · `ramQuit` · `rkQuit` · `closeVerseBox`). **별·점수 오지급 0**(콤보·연승·클리어 기록 그대로).
  - 모바일 390px에서 3D 스테이지(250px) 밖으로 넘쳐 잘리던 패널 머리(🥁 목탁 리듬·📈 급등/급락)는 `그만하기`를 항상 보이는 하단 줄로 옮기고, 급등/급락 차트 높이를 78px로 줄여 패널 전체가 스테이지 안에 들어오게 맞췄다.
  - `👕 코디` 패널을 열어 둔 채 공간 탭을 옮기면 코디 패널이 자동으로 닫힌다.
- **버전**: `app.js v4.10.6` · `index.html ?v=4.10.6` · `sw.js ml-v4.10.6` · `v480_widgets.js 4.10.6` · 공지 타임라인 최신 `v4.10.6`.
- **검수** (`tests/verify_v4106.py`, 390×844): 정적 + 로컬/라이브 각 **PASS 100 · FAIL 0** · JS 예외 0 · 사이트 리소스 오류 0 · 가로 넘침 0.
  - 코디 패널 펫 5종 버튼 · `ml.v480.avatarStyle.pet` 저장 · 5대 3D 공간 펫 생성·뒤따라오기(걷기 전후 좌표) · 장 상승 방방/하락 웅크림 모션(`setMarket`) · 가즈아·살려줘·라면각·아멘 떼창(0.1~0.6초 시차, 점프·웅크림·합장, 말풍선) · 날씨 ±2% 전환 자동 떼창 · 별 0/2/4/5개 오라 level 0/1/2/3 · `🔥 N일` 출석 누적(어제 4일→오늘 5일, 하루 1회) · NPC 별 0~5 분포·고정 시드 · 5종 미니게임 `그만하기` 클릭 즉시 종료·별/점수 오지급 0 · 가로 넘침 0.

## v4.11.0 🌐 실시간 멀티플레이어(Supabase) · 🔙 삼성 인터넷 뒤로가기 · ❓ 물음표 정중앙 정렬 (2026-12-20)

![v4.11.0 라이브 — 같은 법당에 접속한 유저의 원격 아바타와 NPC와 같은 이름표·말풍선](screenshots/v4110-live-multiplayer.png)
![v4.11.0 라이브 — ❓ 물음표 아이콘이 제목 글자 세로 정중앙에 정렬된 설정 화면](screenshots/v4110-live-help-align.png)
![v4.11.0 라이브 — Supabase 차단 시 조용히 싱글(로컬 NPC) 폴백 — 3D 뷰·NPC 별 오라 유지 · 에러 0](screenshots/v4110-live-fallback.png)

- **① 🌐 Supabase Realtime 진짜 멀티플레이어 (Presence + Broadcast 만 · DB 테이블/RLS 없음 · `marketlive-realtime` 서울 리전 · publishable key만 사용)**
  - 공간별 채널 분리 — `ml-space-chapel`(예배당) · `ml-space-temple`(법당) · `ml-space-trading`(트레이딩룸) · `ml-space-mars`(화성) · `ml-space-hanriver`(한강). 공간 탭을 누르면 그 공간 채널로 갈아탄다.
  - **Presence**: 닉네임 · 성별 · 코디(`avatarStyle` outfit/hair/acc) · 펫(`pet`) · 별(`stars`) · 연속 출석(`streak`) · 현재 위치(`x, z, dir`).
  - **Broadcast `move`**: 위치가 바뀔 때만 **400ms 스로틀(최대 초당 2~3회)** 전송 — 정지 상태에서는 0건(무료 월 200만 건 보호).
  - **Broadcast `chat`**: 말풍선·1초 리액션(`가즈아!`, `살려줘`, `라면각`, `아멘`) — **2초 쿨다운** + **클라이언트 욕설 필터**(한국어·영어 대표 비속어 마스킹 `***`, 비속어만 남으면 전송 차단).
  - **원격 유저 렌더링**: 다른 실제 접속자의 **3D 아바타 + 코디 + 미니 펫 + ★별 + 이름표 + 말풍선**, 위치는 **lerp 보간**으로 부드럽게 따라온다. 5대 3D 공간(예배당·법당·트레이딩룸·한강·화성) 모두 지원. **이름표·별 오라 스타일은 NPC 봇과 완전히 동일**(봇/실제 유저 티 없음 — 사용자 요청 `[#98866] 봇들도 사람인척해야지 ㅋ`).
  - **3D 루프 자가 복구**: IntersectionObserver 의 `visible` 플래그가 잠깐 false 로 굳어도 무대가 실제로 화면 안이면 5개 3D 루프가 스스로 깨워 멈추지 않는다.
  - **NPC 봇도 똑같은 별(`★`) 오라**: NPC의 고정 별(0~5개)에 따라 내 캐릭터와 같은 3단계 오라 — `★1~2` 은은한 금색 링 · `★3~4` 회전 반짝이 링 · `★5` 전설 황금 오라 + 떠오르는 별 파티클. 모바일 프레임을 위해 NPC 오라는 **lite**(반짝이 4개·별 파티클 6개·별 텍스처 1장 공유, 별 0개 NPC는 아예 그리지 않음).
  - **안전 폴백(조용히 싱글 모드)**: CDN 차단 · 연결 실패 · 구독 오류/타임아웃 · **429/rate-limit·quota** · **10명 초과 혼잡 보호** · `document.hidden` · 오프라인 → 에러 팝업 없이 조용히 **싱글(로컬 NPC 유지)** 로 자동 전환. **헤더에 접속자 수 배지는 표시하지 않는다**(`[#98996] 실시간 접속자수는 없애자 적어 너무..ㅋㅋ` — 적을 때 `실시간 1명`이 휑해 보이지 않게). 재연결은 **자동 백오프**(3→6→12→20→30초)로 조용히 처리하고, 온라인·화면 복귀 시 바로 재연결한다.
- **② 🔙 삼성 인터넷(PWA) 맞춤 뒤로가기 강화**
  - 똑같은 `#app` 해시 대신 **탭별 실제 해시** — `#home` · `#mkt` · `#cal` · `#news` · `#plaza` · `#set`(모달·시트·도움말·미니게임 등 오버레이가 열려 있으면 `-ov`) — 로 히스토리 항목을 구분해 삼성 인터넷이 1칸으로 합치는 문제를 막는다.
  - 사용자 실제 제스처 **`click` · `touchend` · `keydown`**(캡처에서 동기 장전 + 버블에서 탭 이동·오버레이 열림/닫힘 반영해 한 번 더)에서만 `pushState` — `pointerup` 의존 제거, `popstate`·타이머 안에서는 `pushState` 0건(Chrome History Manipulation Intervention 재발 방지).
  - 우선순위 유지: ① 열린 모달/시트/미니게임 닫기 → ② 홈이 아닌 탭이면 홈으로 → ③ 홈에서 2초 내 한 번 더 누르면 종료 안내.
- **③ ❓ `.ml-help-btn` (`?` 아이콘) 글자 상하 정중앙 정렬** (`[#98777] 그리고 물음표 아이콘 위치가 약간 아랫쪽이야 글자 상하 중간에 맞춰`)
  - `.ml-help-btn` 을 `inline-flex` 중앙정렬 + `line-height:1` + `box-sizing:border-box` 로 원 안의 `?` 글자를 중심에 맞추고, 제목 줄들(`.card-h` 설정 · `.sg-h` · `.dram-sh b` · `.calv-t` 캘린더 · `.news-title` · `.hm-h` · `.w480-liq-m2` 등)을 `flex` 세로 중앙정렬로 정리해 음수 `vertical-align(-1px/-2px)` 을 제거 — 홈·시장·캘린더·뉴스·설정·개미놀이터 전 화면에서 인접 글자의 시각적 세로 정중앙에 맞는다.
- 검수: `tests/verify_v4110.py`(390×844 · 두 독립 컨텍스트 A/B 실시간 검증 · CDN 차단 폴백 · 탭별 해시/popstate · 물음표 정렬 픽셀 실측) → 로컬·라이브 PASS/FAIL 리포트 `screenshots/v4110-{local,live}-report.json`.

## v4.10.5 ⚡ 업비트·OKX WebSocket 실시간 · [자동 | 수동] 2버튼 · 🖥️ 모니터 설정 · 🚀 화성 NPC (2026-12-20)

![v4.10.5 라이브 — 설정 → 자동 갱신 [자동 | 수동] 2버튼 (자동 5초 · WebSocket 실시간 안내)](screenshots/v4105-live-settings-auto.png)
![v4.10.5 라이브 — 트레이딩룸 🖥️ 모니터 설정 ([★ 내 관종 자동] + 6칸 직접 고르기)](screenshots/v4105-live-trading-monitors.png)
![v4.10.5 라이브 — 코인 탭 307종 · 헤더 ● LIVE 초록 + OKX USDT 실시간 보조 줄](screenshots/v4105-live-coin-live.png)
![v4.10.5 라이브 — 🚀 화성 가즈아 기지 NPC 4명 (랜덤 코디 · 화성/코인 말풍선)](screenshots/v4105-live-mars-npcs.png)

- **① ⚡ 업비트 + OKX WebSocket 0.1초 초실시간 직결 (워커 요청 0건)**:
  - **업비트 WebSocket (`wss://api.upbit.com/websocket/v1`)**: 기본 6종(BTC/ETH/XRP/SOL/DOGE/USDT)에 더해 **코인 화면에 보이는 상위 코인·관심 코인·상세 코인(최대 30종)** 까지 `ticker` 구독을 자동 확장(`upbitSubCodes`) — 실시간 체결이 가격·등락률·미니 차트·미세 플래시에 즉시 반영. 탭·관심종목이 바뀌면 구독 목록을 다시 맞춘다(`upbitResync`).
  - **OKX WebSocket (`wss://ws.okx.com/ws/v5/public` 443 우선 → `:8443` 번갈아 재시도)**: 코인 `USDT` 현물(`BTC-USDT`·`ETH-USDT` 등) 틱을 OKX SPOT에 반영해 카드 아래 **`$47,190.1 · +3.17% OKX`** 보조 줄과 상세 `[KRW | USDT]` 차트를 0.1초 단위로 갱신하고, **주말·야간 해외 추정가 34종**(`SAMSUNG-USDT-SWAP` 등) 틱을 `OV.items`에 바로 반영(`okxWsApplySwap` → 추정가 타일 즉시 갱신).
  - **안정성**: 재연결 백오프 **2s→5s→10s**(`WS_BACKOFF`), `readyState` 검사로 중복 소켓 방지, `document.hidden`·오프라인·수동 모드에서 연결을 닫고 재연결하지 않는다. 끊기거나 차단되면 기존 REST(`loadCoins`·`loadOkxSpot`·`loadOvRef`)로 자동 폴백.
  - **● LIVE 표시**: 헤더 LIVE 칩과 코인 헤더 `● LIVE` 칩이 **초록(WebSocket 연결) / 금색(연결 중·폴링 대체) / 회색(수동 모드)**으로 바뀐다(`updateLiveChip`).
- **② ⚙️ 설정 → 자동 갱신 `[자동 | 수동]` 딱 2버튼** (`3초` 선택지 완전 제거):
  - `자동`(기본값, `data-val=5000`): 주식·선물·지수 **5초 주기**(`AUTO_REFRESH_MS=5000` · `scheduleTick` 스케줄러 · CNBC/KIS/네이버 상세 fastTick 5초), 코인·해외 추정가는 WebSocket 실시간. **`document.hidden`·오프라인이거나 휴장(주말·야간 마감)이면 폴링을 멈춰 절전**(`futOpenNow`·`krStockOpen`·`fastMarketOpen`·`cnbcFastNeeded`).
  - `수동`(`data-val=0`): 자동 폴링·WebSocket 모두 정지, 상단 `↻` 를 누를 때만 `tick(true)` 갱신.
  - **기존 사용자 마이그레이션**: `localStorage ml.settings.3` 에 예전 `refresh: 3`(또는 3000·10000 등 숫자)이 저장돼 있어도 불러올 때 **자동(5000)으로 자동 이전**해 저장.
  - 상단 카운트다운은 `N초 후 갱신` / `수동 모드` 로 표시.
- **③ ❓ `?` 도움말·안내 문구 4개국어 정비 (`3초` 잔존 0)**: `setRefresh`(`[자동 | 수동]` + 5초 주기 + 업비트·OKX WebSocket 실시간 + 수동은 ↻만), `setData`(CNBC 5초 폴링·OKX WebSocket), 설정 힌트, 면책 안내, 데이터 출처 목록(OKX WebSocket 행 추가), i18n 사전(`자동`·`수동 모드`·자동 모드 안내 문장·토스트)을 ko/en/zh/ja 로 수정.
- **④ ✨ 가격 변동 빨강/파랑 미세 플래시**: 가격이 오르면 은은한 빨강(`flUp`), 내리면 은은한 파랑(`flDown`)이 **0.45초** 동안 살짝 반짝인다(최대 30%→14%→투명 배경, `prefers-reduced-motion` 존중). 시장 목록 `.px`, 홈 글로벌 마켓·관심종목 카드, 전광판, 상세 시세에 모두 적용.
- **⑤ 🖥️ 트레이딩룸 `🖥️ 모니터 설정` 버튼 · 바텀시트**:
  - **`[★ 내 관종 자동]`** 원클릭: 홈 관심종목 상위 6개로 6모니터 자동 세팅.
  - **모니터 1~6번 직접 고르기**: 슬롯을 누르면 **내 관심종목 목록** 또는 **앱 전체 종목 검색**(카탈로그 + 코인 307 + ETF + 국내 주식 1,199 — `v480SearchItems`)에서 선택, `이 칸 비우기`·`기본 세트로 되돌리기` 지원.
  - 저장 즉시 `localStorage ml.v480.trMonitors` 에 기록되고 **3D 트레이딩룸 6개 CanvasTexture 모니터와 TV에 바로 반영**(`monCustomRows`·`pushRows` — 앱 시세가 바뀌면 1초 이내 동기화). 새로고침 후에도 유지.
- **🚀 (추가) 화성 가즈아 기지 NPC 4명**: `화성1호`·`BTC10만`·`산소아껴`·`로켓대기` — 각자 랜덤 코디(머리색·액세서리)+투명 우주 헬멧, 기지 주변을 가볍게 산책(장애물 회피, `stepMarsNpcs`)하며 **`화성 도착했다` `BTC 10만불 가즈아` `산소 아껴라` `로켓 탑승 대기`** 같은 화성/코인 말풍선을 한 번에 한 명씩 띄운다. 로켓 발사에 성공하면 NPC들이 팔을 들고 환호한다.
- **버전**: `app.js v4.10.5` · `index.html ?v=4.10.5` · `sw.js ml-v4.10.5` · `v480_widgets.js 4.10.5` · 공지 타임라인 최신 `v4.10.5`.
- **검수** (`tests/verify_v4105.py`, 390×844): 정적 + 로컬/라이브 각 **PASS 100 · FAIL 0** · JS 예외 0 · 사이트 리소스 오류 0 · 가로 넘침 0.
  - `refresh: 3` → 자동(5000) 마이그레이션 · 버튼 2개(`자동`·`수동`) · 설정 화면/도움말 `3초` 0건 · 수동 모드 WS·폴링 정지 + `↻` 수동 갱신 + 자동 복귀 재연결 · 업비트·OKX WS 40채널 수신(OKX SPOT·SWAP) · 실시간 틱 미세 플래시 `flUp 0.45s` · 모니터 설정 `[★ 내 관종 자동]`→AAPL 교체→3D `monSig` 반영→새로고침 유지 · 화성 NPC 4명 산책·말풍선·로켓 환호.

## v4.10.4 🪙 OKX USDT 시세·[KRW | USDT] 차트 · ◀ 뒤로가기 원복 · 🎮 버튼 확대 · 🪷 연꽃 겹침 리듬 · ★ 이름표 위 별 1~5개 (2026-12-20)

![v4.10.4 라이브 — 코인 목록 OKX USDT 보조 줄 (업비트 원화 가격은 그대로 크게)](screenshots/v4104-live-coin-usdt.png)
![v4.10.4 라이브 — BTC 상세 [KRW | USDT] 전환 · OKX 현물 $ 테더 차트](screenshots/v4104-live-coin-sheet-usdt.png)
![v4.10.4 라이브 — 🪷 목탁 리듬 중앙 연꽃 타깃 링 겹침 판정 PERFECT!](screenshots/v4104-live-lotus-rhythm.png)
![v4.10.4 라이브 — 3D 아바타 이름표 위 황금 별 ★★★★★](screenshots/v4104-live-avatar-stars.png)

- **① 🪙 OKX USDT 테더 시세 + 상세 `[KRW | USDT]` 차트 전환**: OKX 현물 공개 API(`market/tickers?instType=SPOT` 503종 · `market/candles?instId={SYM}-USDT`)를 브라우저에서 직결 호출. 코인 목록·홈 글로벌 마켓 카드(BTC·ETH)의 **업비트 원화 가격은 그대로 크게** 두고, 카드 아래 작은 보조 줄에 **`$47,153.1 · +3.09% OKX`**(OKX 현물 USDT 시세 + 09:00 KST 기준 등락률)를 표시(OKX 현물 미지원 코인·테더 자체는 표시하지 않음). 코인 상세 시트에 **`[KRW | USDT]` 전환 탭** — USDT 선택 시 OKX 현물 캔들(분봉~년봉 300봉)·현재가·등락률·통계·차트 축 `$`를 테더 기준으로 보여줌.
- **② ◀ 안드로이드 뒤로가기 버그 원복**: v4.10.2의 `backGuardRearm`(로드·타이머·`visibilitychange`·`popstate`에서 `pushState`)을 **완전 삭제**. Chrome History Manipulation Intervention으로 히스토리 전체가 건너뛸 항목이 되어 뒤로가기 1번에 앱이 종료되던 문제를 v4.8.31 규칙으로 원복 — `pushState`는 오직 진짜 사용자 제스처(`click`·`keydown`·터치 `pointerup`·마우스 `pointerdown`) 핸들러 안에서 동기로만 `backGuardArm()` 호출. 우선순위(닫기 → 홈 탭 → 홈 2초 내 재클릭 종료 토스트) 유지.
- **③ 🎮 미니게임 5종 조작 버튼 확대**: 미니게임 카드 뽑기 버튼 50px, `🪷 목탁 리듬` 치기 56px(가로 꽉 채움), `🍜 황금 라면` 타이밍·`🚀 로켓 발사` 점화 58px, `📈 5초 급등/급락` 상승/하락 58px. 결과 시 `.is-result` 하단 44px 컴팩트 배지(v4.10.3)는 유지.
- **④ 🪷 법당 목탁 리듬 연꽃 겹침 판정**: 밋밋한 가로줄을 없애고 **중앙 고정 연꽃(🪷) 타깃 링**(트랙 정중앙 50%)과 내려오는 연꽃이 **겹치는 순간**이 판정선 — 겹침(±0.065)=PERFECT · 살짝 어긋남(±0.12)=GOOD · 그 밖은 MISS(타깃 링 번쩍·팽창/붉게 흔들림 이펙트).
- **⑤ ★ 이름표 위 황금 별 1~5개**: 닉네임 옆 텍스트 칭호(`🍜 라면장인`·`🚀 궤도정복`·`🙏 108배`·`📈 예언가`) 제거 → 5종 미니게임 성공 개수만큼 이름표 위 중앙에 반짝이는 황금 별 ★. **법당은 🥁 목탁 리듬 5콤보 달성**이 별 조건(108배 버튼은 재미용이며 절대 별 조건이 아님 · 5번째 콤보에서 즉시 ★ + '5콤보 달성' 토스트). 나머지는 황금 말씀 함 뽑기 · 5초 급등/급락 정답 · 황금 라면 SSS/꼬들꼬들 · 로켓 궤도 성공. `localStorage ml.v480.clear`에 저장하고 기존 `ml.v480.ach`(ramenSSS·marsOrbit·streak3)는 자동 병합(108배 제외).
- **⑥ 공지·캐시 갱신**: 공지 타임라인 최신 `v4.10.4`, `index.html ?v=4.10.4` · `sw.js ml-v4.10.4`.
- **버전**: `app.js v4.10.4` · `index.html ?v=4.10.4` · `sw.js ml-v4.10.4` · `v480_widgets.js 4.10.4`.
- **검수** (`tests/verify_v4104.py`, 390×844): 정적 + 로컬/라이브 각 **PASS 127 · FAIL 0** · JS 예외 0 · 사이트 리소스 오류 0 · 가로 넘침 0. `app.js` `backGuardRearm` 0건 · `popstate`/타이머 내 `pushState` 0건. 연꽃-타깃 중심 오차 0px · 겹침률 100% → PERFECT/GOOD/MISS · 1~4콤보는 별 0개, 5콤보에서 ★. 결과 배지 중앙 50% 가림 0% · 높이 44px 유지.

## v4.10.3 🎮 미니게임 결과가 3D 장면을 가리지 않게 · 🧭 공간 탭 순서 화성 → 한강 (2026-12-20)

![v4.10.3 라이브 — 🚀 로켓 발사 결과: 하단 44px 컴팩트 배지 뒤로 이륙 장면 풀뷰](screenshots/v4103-live-rocket-result.png)
![v4.10.3 라이브 — 🍜 황금 라면 결과: 하단 컴팩트 배지 + 한강 3D 장면](screenshots/v4103-live-ramen-result.png)
![v4.10.3 라이브 — 📜 황금 말씀 함: 3D 제단을 가리지 않는 반투명 하단 말씀 카드](screenshots/v4103-live-verse-result.png)

- **① 🎮 미니게임 결과 UI — 3D 뷰포트를 가리지 않는 하단 배지**: `🚀 로켓 발사` `🍜 황금 라면` `📜 황금 말씀 함` `🥁 목탁 리듬` `📈 5초 급등/급락` 5종 모두 결과가 확정되는 즉시 게임 패널의 제목·안내·게이지·차트·입력 버튼을 숨기고(`.w480-game.is-result`), 3D 캔버스 하단에 **높이 44px 컴팩트 결과 배지**(칭호·점수·다시·닫기)만 남깁니다. 로켓은 판정 90ms 뒤 이미 하단 배지로 전환되어 이륙·화염·연기·카메라 셰이크가 그대로 보이고, 배지는 닫을 때까지 유지됩니다.
- **② 📜 황금 말씀 함**: 화면 상단 9%의 큰 카드를 없애고 3D 제단 위 **반투명 하단 말씀 카드**로 이동 — 성경 구절·본문·묵상·복사/다시 뽑기/저장/닫기 유지.
- **③ 🥁 목탁 리듬 결과 판정**: 20초 타이머(또는 즉시 마감 API)로 점수·콤보·최고 콤보를 판정해 하단 결과 배지로 표시.
- **④ 🧭 공간 탭 순서 변경**: 사용자 요청(`순서를 화성 다음 한강으로 바꾸자`)에 따라 **예배당 · 법당 · 트레이딩룸 · 화성 · 한강** 순으로 탭·pane·미니게임 카드·도움말을 일관되게 정렬.
- **⑤ 공지·캐시 갱신**: 공지사항 타임라인 최신 `v4.10.3` 추가, `index.html ?v=4.10.3` · `sw.js ml-v4.10.3`.
- **버전**: `app.js v4.10.3` · `index.html ?v=4.10.3` · `sw.js ml-v4.10.3` · `v480_widgets.js 4.10.3`.
- **검수** (`tests/verify_v4103.py`, 390×844): 정적 + 로컬/라이브 각 **PASS 57 · FAIL 0** · JS 예외 0 · 사이트 리소스 오류 0 · 가로 넘침 0. 로켓·라면·리듬·급등급락 결과 배지는 **중앙 50% 가림 0% · 높이 44px · 상단 80%부터**. 말씀 카드는 중앙점 미가림(상단 63~70%부터, 캔버스 가림 26~32%).

## v4.10.2 📢 공지사항·패치노트 타임라인 · 💬 3D 말풍선 · 🏅 칭호 · 📸 포토모드 스탬프 · ❓ 도움말 전 탭 확대 · ◀ 뒤로가기 강화 (2026-12-19)

![v4.10.2 라이브 — 📢 공지사항·패치노트 타임라인 모달 (실제 버전 히스토리 · NEW 점)](screenshots/v4102-live-notice.png)
![v4.10.2 라이브 — 💬 3D 아바타 머리 위 말풍선 '🚀 가즈아!' + 1초 리액션 바](screenshots/v4102-live-bubble.png)
![v4.10.2 라이브 — 🎮 미니게임 별도 구역(법당·한강·화성) + 중복 이모지 제거 버튼](screenshots/v4102-live-buttons.png)
![v4.10.2 라이브 — ⛪ 예배당 장미창 제거 · 개신교 아치형 아이보리 창 + 황금 십자가](screenshots/v4102-live-chapel-clean.png)

- **① 📢 공지사항 / 패치노트 모달 + NEW 알림 점**: 상단 헤더 작은 `📢` 버튼과 ⚙️ 설정 탭 `📢 공지사항 · 패치노트` 행에서 연다. 실제 `git log`·README 기준 최신→과거 타임라인 12개(v4.10.2 → v4.0~v4.1), 4개국어, 안 읽은 업데이트가 있으면 빨간 `NEW` 점(`localStorage ml.noticeReadVer`, 열면 즉시 사라짐).
- **② 4대 손맛 폴리싱**: 3D 뷰 바로 아래 한 줄 말풍선 입력 + 1초 리액션(`🚀 가즈아!` `😭 살려줘` `🍜 라면각` `🙏 아멘`) → 내 3D 아바타 머리 위 통통 튀는 말풍선 4.6초. 바닥 탭 물결 리플 · 걸을 때 발자국 먼지 · 로켓 발사/불꽃놀이/풀매수 미세 카메라 셰이크.
- **③ 🏅 미니게임 칭호 배지**: `localStorage ml.v480.ach` 누적 달성 — 한강 라면 SSS `🍜 라면장인` · 화성 궤도 `🚀 궤도정복` · 법당 108배 `🙏 108배` · 트레이딩룸 3연승 `📈 예언가`. 닉네임 옆 반짝이는 태그.
- **④ 📸 카톡 공유 포토모드 스탬프**: `📷` 캡처 이미지 하단에 `마켓라이브 · {공간명} · 실시간 시세` + 실제 `KOSPI/BTC` 값을 작은 액자로 합성(조이스틱·근접 배지 등 HTML 오버레이는 캔버스 밖이라 자동 제외).
- **⑤ v4.10.1 시각 검수 수정 + 사용자 지적 반영**: `🥁 목탁 리듬` `🍜 황금 라면` `🪂 낙하산 탈출` `🚀 로켓 발사` `📈 5초 급등/급락` 버튼 중복 이모지 제거·말줄임 0. **⛪ 예배당 십자가 위 장미창(원형 스테인드글라스)·분홍 컬러 조명 완전 제거 → 단정한 아치형 아이보리 창 + 은은한 황금 햇빛 + 황금 십자가 강조**(개신교 예배당). **🎮 미니게임 버튼은 일반 행동 버튼과 분리해 아래 `🎮 미니게임` 라벨 강조 카드로 이동**(5대 공간 공통).
- **⑥ ❓ 공용 `?` 도움말 전 탭 확대**: 홈·시장 9개 지표(지수·선물·주식·코인·환율·ETF·반도체·원자재·채권)·캘린더·뉴스·설정·개미놀이터(기도매매 전광판·5대 3D 메타버스·🎮 미니게임·뇌동매매 브레이크·투자 사주·대나무숲)에 `?` 추가. 모든 도움말을 **① 왜 만들었나요? ② 쉽게 이해하기 · 쓰는 법 ③ 참고** 구조로 정리(기존 11개에도 의도 한 줄 추가, 4개국어).
- **⑦ ◀ 뒤로가기 한 번에 종료 방지 강화**: 센티넬을 로드 직후·popstate 처리 후·첫 사용자 인터랙션 때 1칸만 재장전(중복 0). 우선순위 = 열린 도움말/공지·모달·상세시트·3D 전체화면·미니게임·코디 닫기 → 홈이 아닌 탭은 홈으로 → 홈에서는 2초 내 재클릭 종료(`한 번 더 누르면 종료돼요`).
- **버전**: `app.js v4.10.2` · `index.html ?v=4.10.2` · `sw.js ml-v4.10.2` · `v480_widgets.js 4.10.2`.
- **검수** (`tests/verify_v4102.py`): 정적 + 로컬 브라우저 390×844 — **PASS 200 · FAIL 0** · JS 예외 0 · 콘솔 오류 0 · 가로 넘침 0.

## v4.10.0 🏰 3D 초호화 펜트하우스 트레이딩룸 — 낮/밤 전환 · 6모니터 실시간 줌인 · 남/녀 3D 아바타 (2026-12-19)

![v4.10.0 라이브 — 🌙 밤: 한강 야경 네온 펜트하우스 (390×844)](screenshots/v4100-live-tr3d-night.png)
![v4.10.0 라이브 — ☀️ 낮: 화이트&골드 노을 스위트](screenshots/v4100-live-tr3d-day.png)
![v4.10.0 라이브 — 🖥️ 책상 앉기 줌인: 6모니터 실시간 시세](screenshots/v4100-live-tr3d-desk.png)
![v4.10.0 라이브 — 🛏️ 침대 눕기 + Zzz + 디밍](screenshots/v4100-live-tr3d-bed.png)
![v4.10.0 라이브 — 👩 여자 캐릭터 (창가 뷰)](screenshots/v4100-live-tr3d-female.png)

- **기존 2D 트레이딩룸 캔버스를 Three.js 3D 펜트하우스 디오라마로 전면 교체** (`v480_widgets.js` · `v480_widgets.css` · `i18n` 포함 · `index.html`/`sw.js`/`app.js` 버전 4.10.0) — 예배당·법당·한강·트레이딩룸 **4대 성지 모두 3D 완성**. WebGL 실패 시 기존 2D `drawTrading` 폴백 유지.
- **방 구성(승인 컨셉 그대로)**: 양면 통유리(뒤·왼쪽, 창틀 머리언) + **한강·남산타워·스카이라인 백드롭**(절차적 빌딩 + 한강 반짝임 글린트 + 다리) · **6모니터 L자 트레이딩 데스크**(실시간 시세 **CanvasTexture 6장 512×320** · 커브드 배열 · 게이밍 체어 · 컵라면·머그·키보드·마우스·스탠드 조명) · **킹사이즈 침대**(매트리스·베개·이불·헤드보드 + **LED 언더글로우** + 협탁 무드등 2) · **L자 소파·러그·거실 테이블 + 대형 벽걸이 TV**(실시간 차트/뉴스 요약 CanvasTexture 768×432 + 보라/골드 백라이트 · 주식·코인·OFF 채널) · **미니바 아일랜드**(대리석 상판 · 바 스툴 2 · 에스프레소 머신 · 컵라면 2단 진열 선반 · LED 미니 냉장고 · 펜던트 3) · 화분 5 · 헤링본 우드 바닥 · 벽·바닥·천장 간접 LED 트림.
- **☀️ 낮 / 🌙 밤 전환**: 기본 **밤**(한강 야경 네온 — 보라·시안·골드) ↔ **낮**(화이트&골드 노을 스위트 — 벽·바닥·가구·하늘·조명 색온도 보간, 0.8초 부드럽게) · `localStorage ml.v480.tr3Theme` 저장(새로고침 후에도 유지).
- **고퀄리티 남/녀 치비 3D 아바타**: 큰 반짝이는 눈(깜빡임·하이라이트 2개) · 웨이브 다크브라운 헤어 · 목에 건 헤드셋(골드 링) · 흰 스니커즈 · 남=차콜 오버핏 후드+골드 지퍼+블랙 조거 / 여=크림 니트 크롭 카디건+골드 버튼+다크 플리츠 스커트 · 웜 키라이트 · `ml.v480.charSex` 공유(예배당·법당·한강과 같은 토글).
- **자유 이동**: **바닥 탭/클릭**(레이캐스트 → A* 격자 경로로 가구 피해 걸어감) · **가로 드래그 오빗**(시점 회전) · 구역 퀵 버튼 5종(`🖥️ 책상 앉기` `🛏️ 침대 눕기` `🛋️ 소파·TV` `🍜 미니바` `🪟 창가 뷰`) + 컨텍스트 액션.
- **구역별 인터랙티브 액션**:
  - **책상**: 의자 착석 + **카메라 등 뒤/대각선 줌인**(6모니터 숫자 읽힘) · `📈 풀매수!`(광클 + 빨간 상승 화살표·불꽃 파티클) · `📉 손절!`(책상에 엎드림 + 파란 눈물) · `🍜 라면먹기`(컵라면·젓가락·김) · `☕ 커피`(머그 홀짝+김) · `🚶 일어나기` — 액션은 타이머 후 착석 복귀.
  - **침대**: 이불 속 눕기(눈 감음·숨쉬기) + **Zzz 스프라이트** + 방 조명 디밍.
  - **소파·TV**: 앉아서 시청 · `📺 TV 끄기/켜기` · `📈 주식`/`🪙 코인` 채널 전환(TV·6모니터 텍스처 함께 갱신).
  - **미니바**: 바 스툴에 앉아 `🍜 컵라면` `☕ 에스프레소` `🍺 맥주 한잔`(홍조 발그레 + 잔·김) · 스툴 2개.
  - **창가 뷰**: 통유리 앞에서 한강 야경/노을 감상.
- **실시간 시세 100% 유지**: `SP_LIVE_MS=4000` · 주식(코스피·코스닥·삼성전자·SK하이닉스·나스닥100·원/달러) / 코인(BTC·ETH·SOL·XRP·DOGE·김치프리미엄) · 4초 자동 갱신 · 미니 차트 꼬리 · **`● LIVE · HH:MM:SS`** 배지(점멸) · 좌상단 모드 칩 · `⛶` 전체화면 · `🔊` 음소거 · `📷` 캡처(1080px 카드) 유지. 전체화면에서 숨은 공간 pane 이 함께 펴지던 CSS 버그도 수정(`.w480-sp-world.fs .w480-sp-pane:not(.on){display:none}`).
- **검수 (`tests/verify_v4100.py`)**: 정적 12 + 로컬 브라우저 a 42 + b 23 = **77 PASS · 0 FAIL** (390×844 SwiftShader WebGL). 6모니터 숫자 = 네이버·CNBC/업비트 실제 시세 일치 · 4초 자동 갱신 · 낮/밤·새로고침 유지 · 책상 줌인 dist 5.2 · 풀매수/손절/라면/커피 → sit 복귀 · 침대(위치·회전 π/2·눈감음·dimK 1·Zzz) · TV OFF/코인/주식 · 미니바 3종(홍조 1) · 창가 · 여/남 전환 · 바닥 탭 이동 · 드래그 오빗 · 전체화면 390×644 · 음소거 · 캡처 1080px · 4개국어 · JS 예외 0 · 콘솔 오류 0 · 가로 넘침 0.
  - 스크린샷: `screenshots/v4100-{live,local}-tr3d-{night,day,desk,bed,female,female-close,male-close,buy,sell,sofa,tvoff,tvcoin,bar,window}.png`

## v4.9.3a 📷 새창·모달 캡처 버튼 — 히트맵 · D램 현물가 · 경제지표 · 기사 (2026-12-19)

![v4.9.3a 라이브 — 🗺️ 미장 히트맵 📷 → 이미지 공유 모달 (2160×1530 가로형 카드 · 6섹터 44종 · 미국식 초록↑/빨강↓)](screenshots/v493a-live-heat-cap.png)
![v4.9.3a 라이브 — 히트맵 캡처 카드 원본 (2160×1530 · 브랜딩/기준시각 헤더 · 색상 범례 · 하단 출처 푸터)](screenshots/v493a-live-heat-card.png)
![v4.9.3a 라이브 — 모바일 390×844 히트맵 헤더 📷 버튼(색상 토글과 ✕ 사이) → 공유 모달](screenshots/v493a-live-heat-cap-m.png)

- **📷 새창·모달 헤더 캡처 버튼** (`app.js` · `styles.css` · `index.html` · `sw.js` 만): 캡처 버튼이 없던 모달 4곳에 기존 `openCapModal()` 뷰어(공유·복사·저장)로 연결되는 📷 버튼을 추가했다. 누르면 지금 보고 있는 내용을 마켓라이브 캡처 카드 PNG 로 다시 그려 연다.
  - **🗺️ 미장 히트맵 (`#heatModal`, `#heatCap`)**: 헤더의 `미국식/한국식` 토글과 `✕` 사이. 현재 6섹터·44종을 같은 `heatSquarify()` 로 다시 배치하고, **현재 색상 테마 그대로**(미국식 초록↑/빨강↓ ↔ 한국식 빨강↑/파랑↓) + 상단 마켓라이브 브랜딩/기준시각 + 색 범례/색상 모드 칩 + 하단 출처 푸터를 **1440×1020 가로형 · 1.5배 = 2160×1530px** 고화질 PNG로 그린다. 타일 글씨는 화면과 같이 면적 비례 자동 스케일(티커→한글명→등락률), 들어가지 않으면 생략해 **글자 잘림/겹침 0**.
  - **💾 D램 현물가 (`#dramModal`, `#dramCap`)**: 헤더 `✕` 왼쪽. 품목명·기준일·최근가($)·기간 등락률 + 고가/저가/전일 변동 3칸 + 추이 차트(기간 선택 반영) + **같은 섹션 현물가 비교 표** + 출처 안내. 1050px 폭 세로 카드.
  - **📅 경제지표 상세 (`#calModal`, `#calModalCap`)**: 헤더 `✕` 왼쪽. 모달에 그려진 내용 그대로 — 국가/통화 배지·중요도 ★·분류·판정 배지 + 지표명/부제 + **이전/예상/실제** 3칸 + 무엇을 보는 지표/숫자 비교/시장 영향 문단.
  - **📰 기사 읽기 (`#artModal`, `#artCap`)**: 헤더 `✕` 왼쪽 📷 → 기존 `artShareCard()`(대표 이미지 + 제목 + 핵심 요약 + 언론사/시각 + 하단 링크) 카드를 `openCapModal()` 로 연다. `#sheet`·`#landOv` 의 기존 📷 는 그대로 유지.
- **버전**: `app.js v4.9.3` · `index.html ?v=4.9.3`(styles·v480_widgets.js/css·v483_report·v486_news_rank·i18n·app 포함) · `sw.js ml-v4.9.3`.
- **검수** (`tests/verify_v493a.py`): 정적 9 · PC 1440×900 16 · 모바일 390×844 16 = **PASS 41 · FAIL 0** (로컬 동일 41/0 · JS 예외 0 · 콘솔 오류 0) — 스크린샷 `v493a-live-heat-cap.png` · `v493a-live-heat-card.png` · `v493a-live-heat-card-kr.png` · `v493a-live-dram-cap.png` · `v493a-live-cal-cap.png` · `v493a-live-art-cap.png` · `v493a-live-heat-cap-m.png` · 리포트 `v493a-live-report.json`.

## v4.9.2b 🗺️ 미장 시총별 섹터 히트맵 — Finviz 스타일 Squarified Treemap (2026-12-19)

![v4.9.2b 라이브 — PC 1440×900: 미장 히트맵 와이드 모달(44종·6섹터 · 시총 비례 타일 · 큰 글씨 자동 스케일 · 미국식 초록↑/빨강↓)](screenshots/v492b-live-heatmap-pc.png)
![v4.9.2b 라이브 — 모바일 390×844: 화면 꽉 찬 히트맵(빅테크·반도체·금융·헬스케어·소비재·에너지)](screenshots/v492b-live-heatmap-m.png)

- **🗺️ 미장 히트맵 모달** (`app.js` · `styles.css` · `index.html` · `sw.js` 만 — 새 워커 엔드포인트 없음): `홈 > 🌐 글로벌 마켓` 헤더의 **`🗺️ 미장 히트맵`** 버튼과 `시장 > 🏢 주식` 상단 칩(`#stkHeatBtn`)으로 연다. PC(≥1024px)에서는 **1380px 와이드 모달**(1440×900에서 1380×792), 모바일(390×844)에서는 **화면 꽉 찬 전체 화면**(390×844)으로 뜬다. Esc·뒤로가기 가드로 닫힌다.
- **종목 구성 — 6섹터 44종**: 빅테크·소프트웨어(AAPL·MSFT·GOOGL·META·AMZN·ORCL·CRM·ADBE·NFLX·PLTR 10) · 반도체·AI(NVDA·AVGO·AMD·MU·TSM·QCOM·TXN·INTC·ASML·ARM 10) · 금융(BRK.B·JPM·V·MA·BAC·GS 6) · 헬스케어(LLY·UNH·JNJ·ABBV·MRK 5) · 소비재·자동차(TSLA·WMT·COST·HD·MCD·KO·PEP·NKE 8) · 에너지·산업(XOM·CVX·CAT·GE·BA 5). **BRK.B(버크셔해서웨이, CNBC `BRK.B`·Yahoo `BRK-B`)를 ITEMS·미장 목록에 추가**(미장 72종).
- **Squarified Treemap (면적 = 시가총액)**: `heatSquarify()` — 최악 가로세로비(Bruls et al.) 비교로 짧은 변 기준 스트립을 배치한다. 바깥 트리맵 = 6섹터(헤더에 섹터명 + 시총가중 평균 등락률), 안쪽 트리맵 = 종목 타일. 면적은 **CNBC 실시간 `mktcap`**(없으면 2026-12 기준 시가총액 가중치)에 정비례한다(섹터 내 면적 점유율 vs 시총 점유율 최대 오차 0.6%).
- **색 — 등락률 등급**: 보합(`|등락| < 0.03%`) 회색 `#475569` · 상승 `#16A34A`/`#15803D` · 하락 `#DC2626`/`#B91C1C`(±0.8%·±2.5% 경계로 3단 농도) — **기본 미국식(초록↑/빨강↓)**. 상단 **`🟢🔴 미국식 / 🔴🔵 한국식`** 토글을 누르면 상승 빨강 `#DC2626`/`#B91C1C` · 하락 파랑 `#2563EB`/`#1D4ED8`로 즉시 바뀌고 `localStorage ml.heat.col` 에 저장된다.
- **시총 크기별 큰 글씨 자동 스케일**: 타일 면적(`sqrt(w×h)`)에 비례해 **티커 → 한글명 → 등락률** 글씨 크기를 계산하되, 실제 글자폭(티커 0.70em · 등락률 0.74em · 한글명 0.96em)으로 "타일 밖으로 반쯤 잘리지 않는" 크기까지 줄이고, 들어가지 않는 줄은 생략한다(PC 최대 44px · 모바일 최대 28.6px · 글자 잘림 0 · 7.4px 미만이면 색 타일만).
- **클릭 연동 · 실시간**: 타일을 클릭/탭하면 해당 종목의 **기존 상세 차트 시트(`openSheet`)**가 열린다. 히트맵이 열려 있는 동안 기존 `fastTick` CNBC 빠른 폴링에 대표 44종을 함께 넣어 시세·시총이 갱신되면 타일 색·크기를 다시 그리고(700ms 스로틀 · 누르는 중에는 재렌더 금지), `state.quotes` 캐시·`overlayOpen`·`closeTopOverlay`·숨김 스크롤 버튼도 연결했다.
- **버전**: `app.js v4.9.2` · `index.html ?v=4.9.2`(styles·v480_widgets.js/css·v483_report·v486_news_rank·i18n·app 포함) · `sw.js ml-v4.9.2`(v4.9.2 셸 갱신).
- **검수** (`tests/verify_v492b.py`): 정적 16 · PC 1440×900 18 · 모바일 390×844 13 = **PASS 47 · FAIL 0** (로컬 동일 47/0) — 스크린샷 `screenshots/v492b-live-heatmap-pc.png` · `v492b-live-heatmap-m.png` · 한국식 토글 `v492b-live-heatmap-pc-kr.png` · `v492b-live-heatmap-m-kr.png` · 리포트 `v492b-live-report.json`.

## v4.9.1 ⛪ 3D 기도성전(Three.js) · 🕹 가상 조이스틱 · ⛶ 전체화면 · 🤖 AI 동료 개미 NPC · 시간대별 시드 기도 (2026-12-18)

![v4.9.1 라이브 — 개미놀이터 기도매매 전광판 위 Three.js 3D 기도성전(스테인드글라스·십자가·촛불·장의자) + 동료 개미 말풍선](screenshots/v491-live-3d-church.png)
![v4.9.1 라이브 — ⛶ 전체화면 390×844: 3D 예배당 전체 화면으로 조이스틱 조작](screenshots/v491-live-3d-full.png)
![v4.9.1 라이브 — 🕯️ 기도 올리기 직후: 제단 앞 기도 모션·촛불 점화·금빛 파티클 + 하늘로 오르는 빛 이펙트](screenshots/v491-live-3d-pray.png)

- **⛪ 3D 가상 기도성전** (`v480_widgets.js` · `v480_widgets.css` · `worker/index.js`): 개미놀이터 `🕯️ 기도매매 전광판` 안, 전광판 위에 **Three.js 0.160.0**(jsDelivr CDN 을 스크립트로 **1회만 동적 로드** · 로드 실패/WebGL 불가 시 **2D 캔버스 폴백**) 기반 3D 예배당을 렌더한다. 양쪽 **스테인드글라스 창문 5쌍** + 장미창 · 하늘에서 내려오는 **금빛 빛줄기 5개** · 강단(단상) · **촛불 제단**(제단 위 6 + 촛대 2) · **빛나는 금빛 대형 십자가** · **나무 장의자 2열 × 5줄** · 붉은 복도 카펫.
- **🙏 내 3D 캐릭터 + 🕹 작은 가상 조이스틱**: 머리·몸통·팔·다리·더듬이 개미 캐릭터가 걷기 스윙 애니메이션과 닉네임 라벨(전광판 닉네임과 동기화)로 움직인다. 3D 캔버스 왼쪽 아래 반투명 **가상 조이스틱**(터치·마우스 포인터 드래그 360도 이동 · 성전 경계·장의자 충돌) + PC **WASD/방향키**. 제단 앞 빛나는 **기도 존**에 들어가거나 **🕯️ 기도 올리기**를 누르면 제단 앞 기도 자리로 가서 **무릎 꿇고 두 손 모으는 기도 모션 + 제단 촛불 점화 + 금빛 파티클이 하늘로 솟구침**.
- **🖥️ ⛶ 전체화면**: 3D 성전 카드 오른쪽 위 토글 버튼. CSS 고정 오버레이(z-index 145 · 토스트 아래 · body 로 잠깐 이동)로 390×844 화면을 꽉 채워 크게 조이스틱 조작, **✕ 닫기**/Esc 로 원래 자리 복귀.
- **🤖 AI 동료 개미 신도 NPC 5명**: 옷 색이 다른 개미 캐릭터(새벽의촛불·은혜받은개미·적립식성도·마음놓고홀딩·찬양하는직장인)가 중앙 통로·제단 주변을 자연스럽게 산책하다가 제단 앞에서 기도(무릎·합장)하며 **머리 위 2.2~4.0초 말풍선**으로 기도 제목을 띄운다(기도 목록의 실제 기도 제목을 자연스럽게 인용 · 폴백 기도 15종).
- **📜 기도 목록 자연 참여 — KV 쓰기 0**: `GET /prayer/list` 가 **최근 2시간 내 글이 없거나 목록이 5개 미만**이면 3시간 슬롯마다 결정적으로 만드는 **시드 기도**(최근 24시간 · 기도 36종·닉네임 30종 풀 · 기본 아멘 1~12)를 즉석 합성한다. KV 에 저장하지 않아 **KV 부하 0** — v4.8.31b KV 다이어트 유지. 시드 기도에도 🙏 아멘 토글 가능(기존 `st.amens` 기록, 지난 시드 아멘은 자동 정리). 워커 `/health` `v1.9.1` · `site 4.9.1` · `feats: prayer/seeds`.
- 검수: `tests/verify_v491.py` — 정적 16 + 워커 8 + 라이브 브라우저 390×844 18(WebGL 픽셀 검사 · 조이스틱/키보드 이동 · 경계 충돌 · NPC 5명·말풍선 · 기도 올리기 모션·촛불·파티클·게시 · 관리자 삭제 원복 · 전체화면 토글·이동·닫기) **PASS 42 · FAIL 0** (로컬 동일). 스크린샷 `v491-live-3d-church.png` · `v491-live-3d-full.png` · `v491-live-3d-pray.png` · `v491-local-*` · 리포트 `v491-live-report.json`.

## v4.8.30 🎡 대나무숲 4감정 복수 토글 · 🛡️ 관리자 모드 · NXT 20:00 마감 봉/확정가 · 🔮 사주 풀이·초기화 (2026-12-18)

![v4.8.30 라이브 — 대나무숲 4감정 동시 활성(😂·🔥) + 🛡️ 관리자 ON 배지·🗑️ 삭제 버튼](screenshots/v4830-live-admin-plaza.png)
![v4.8.30 라이브 — 삼성전자 1분봉 마지막 봉 12/18 20:00 · 종가 177,700(실제 NXT 마감 확정가)](screenshots/v4830-live-nxt-2000.png)
![v4.8.30 라이브 — 사주 운세 카드 캡처에 일간 기질·오늘 십신·매매 전략 풀이 문단 포함(1050×2178)](screenshots/v4830-live-saju-cap2.png)

- **① 대나무숲 4감정 독립 복수 토글** (`worker/index.js` · `v480_widgets.js`)
  - `POST /plaza/react` 가 글별 `clientId`당 `{ like:true, lol:true }` 맵으로 기록 → `👍 좋아요 · 😂 ㅋㅋ · 😭 ㅠ · 🔥 가즈아` 를 **원하는 만큼 동시에** 켜고 끈다(기존 단일 문자열 기록은 하위 호환).
  - 응답·`GET /plaza/posts` 의 `mine` 은 배열. 프론트는 `mine` 에 든 모든 버튼을 `on` 으로 표시하고, 클릭은 해당 감정만 ±1(낙관적 반영 후 서버 값으로 교체).
- **② 🛡️ 대나무숲 관리자 모드** (`worker/index.js` · `v480_widgets.js/css`)
  - PIN 은 **공개 코드에 없다** — Cloudflare Worker 시크릿 `PLAZA_ADMIN_PIN` 만 사용(`git grep` 0건).
  - `POST /plaza/admin/verify {pin}` → HMAC-SHA256 서명 토큰(`pa1.<만료ms>.<sig>` · 12시간) · 틀린 PIN 401 · 10분 8회 실패 시 429.
  - `POST /plaza/admin/delete` · `POST /plaza/admin/pin` → `token` 또는 `X-Admin-Token` 검증 후 KV `plaza_v1` 글 영구 삭제 / 공지 고정(고정 글은 목록 맨 위).
  - 대나무숲 헤더 오른쪽 **🛡️ 버튼** → PIN 모달 → 로그인 시 `localStorage ml.plazaAdminToken` 저장 + **`🛡️ 관리자 ON`** 배지·로그아웃 + 글마다 **`🗑️ 삭제` · `📌 공지 고정`** 버튼.
- **③ 🔮 사주 풀이 문단 + 🔄 초기화** (`v480_widgets.js/css`)
  - 일간(甲木~癸水) 기본 투자 기질 10종 + 오늘 일진 천간과의 십신(비겁·식상·재성·관성·인성) + 투자운 점수·일지 관계(합·충)·조심할 습관을 묶은 **한국어 풀이 문단(4문장)** — 결과 영역(`.w480-sj-readp`)과 **운세 카드 캡처 PNG**(1050×2178) 둘 다에 반영, 공유 문구에도 포함.
  - **`🔄 초기화`** 버튼(운세 보기 왼쪽) → `localStorage ml.v480.saju` 삭제 · 날짜/시간/성별 기본값 · 결과 영역 즉시 비움(새로고침 후에도 안 뜸).
- **④ 📈 NXT(넥스트레이드) 분봉 마지막 봉 20:00 · 실제 마감 확정가** (`app.js`)
  - 네이버 1분봉은 19:59:00~19:59:59 체결분이 `19:59` 라벨로 오고 종가도 19:59 체결가(177,800)였다 → `fixNxtLastBar()` 가 20:00 에 끝나는 마지막 봉(1m 19:59 · 5m 19:55 · 15m 19:45 · 30m 19:30 · 60m 19:00)을 **20:00 마감 시각**으로 옮기고 종가를 **NXT 마감 확정가**(네이버 `overMarketPriceInfo.overPrice` 177,700 · 20:00)로 맞춘다(`h = max(h,c)`, `l = min(l,c)`). 장중에는 NXT 현재가, 그 밖은 일반 현재가.
  - `applyNaver` 가 마감 후에도 `nx` 정보를 보관하고, `naverLineChart`·실시간 마지막 봉 갱신(`maybeLiveTick`)도 같은 값(`nxtLastPrice`)을 쓴다.
- **버그 수정**: v4.8.29 커밋이 `sw.js` 머리 주석의 `*/` 위치를 깨뜨려 서비스워커 스크립트가 문법 오류로 파싱 불가였던 것 수정.
- **버전**: `app.js v4.8.30` · `index.html ?v=4.8.30` · `manifest ?v=4.8.30` · `sw.js ml-v4.8.30` · 워커 `v1.8.8`(`site 4.8.30` · `plazaAdmin` · feats `plaza/admin`).
- **검수** (`tests/verify_v4830.py`, 라이브 390×844): **PASS 51 · FAIL 0** — 정적 11 · 워커 20 · 브라우저 20. 스크린샷: `v4830-live-admin-plaza.png` · `v4830-live-nxt-2000.png` · `v4830-live-saju-cap2.png` · `v4830-live-saju-read.png` · `v4830-live-saju-card2.png`

## v4.8.29 🏢 주식 탭 국장·미장 개편 · 📅 캘린더 달력형 뷰 · 🕘 넥스트레이드(08:00~20:05) 분봉 · ⚙️ 글씨 크기 · 하단 탭 `개미놀이터` (2026-12-18)

![v4.8.29 라이브 — 🏢 주식 · 🇰🇷 국장 (시총순 · 분류 칩 · 검색 · 시총/거래대금/등락률)](screenshots/v4829-live-stocks.png)
![v4.8.29 라이브 — 🏢 주식 · 🇺🇸 미장 (시총순 71종 · $ 시총/거래대금)](screenshots/v4829-live-stocks-us.png)
![v4.8.29 라이브 — 📅 증시 캘린더 월간 달력 (날짜 클릭 → 그날 일정 · 휴장/배당락 배지)](screenshots/v4829-live-calendar.png)
![v4.8.29 라이브 — ⚙️ 설정 글씨 크기 '아주 크게' (헤더·탭바 유지 · 넘침 0)](screenshots/v4829-live-settings-font.png)
![v4.8.29 라이브 — 삼성전자 1분봉 15:30 이후 넥스트레이드 애프터마켓 19:59까지 연속](screenshots/v4829-live-nxt-1m.png)

- **① 🏢 주식 탭 — 국장·미장 프로 스타일 개편** (`worker/index.js` · `app.js` · `styles.css` · `i18n-data.js`)
  - **워커 `GET /stocks/kr`** (신규 · `v1.8.7`): 네이버 금융 5개 목록을 합쳐 **384종**을 만들고 **20초 KV(`stocks_kr_v1`)·메모리 캐시**.
    - `m.stock.naver.com/api/stocks/marketValue/{KOSPI,KOSDAQ}?page=1&pageSize=100` (시총 상위 · `marketValue` 억원 ×1e8, `accumulatedTradingValue` 백만원 ×1e6, ETF·ETN `stockEndType!=='stock'` 제외)
    - `stock.naver.com/api/domestic/market/stock/ranking?listingType=changeRateDescUpAll|changeRateDescDownAll|tradingValueDesc&size=100` (상승·하락·거래대금 · `tradingValue`·`marketCap` 원)
    - 파라미터 `sort=cap|value|up|down` · `tab=all|kospi|kosdaq|semi|battery|bio|finance|internet|industry` · `q`(이름/코드 공백·대소문자 무시) · `limit=1~200`(기본 60)
    - 섹터 분류 `STK_KR_SECTORS`(코드→키, 236종): 반도체·AI 46 · 2차전지·자동차 15 · 바이오 54 · 금융·지주 33 · 인터넷·SW 34 · 산업·에너지 53, `counts` 9종 반환
    - 응답 행: `code·name·market(KOSPI/KOSDAQ)·price·diff·pct·volume·value·cap·valueText·capText·sector`
  - **프론트 뷰** (`renderStkList` 등): 1단 **`[🇰🇷 국장] [🇺🇸 미장]`** → 2단 **`[시총순] [거래대금] [상승률] [하락률]`** → 3단 분류 칩(국장 9 / 미장 6) → 4단 검색(220ms 디바운스 · 응답 뒤 입력칸을 다시 그리지 않아 **포커스 유지**)
  - 행: 종목명 · `KOSPI`/`KOSDAQ`(또는 `US`) 배지 · 코드/티커 · 섹터 · `시총` · `거래대금` · 현재가 · 등락폭/등락률. 클릭 → **기존 상세 시트**(openSheet) + **`[N] 종토방`**(국내는 `domestic/stock/{코드}`, 미국은 확인된 55종 월드스톡 코드)
  - **미국 주식 59종 추가 → 총 71종**(빅테크·AI 13 / 반도체 17 / 금융·결제 10 / 소비·헬스케어 21 / 에너지·산업 10): ORCL·PLTR·ARM·INTC·QCOM·AMAT·JPM·V·MA·LLY·COST·WMT·NFLX·XOM·CAT 등. CNBC `mktcapView`('3.306T') 파싱(`capNum`)으로 시총 정렬, 거래대금 = 현재가 × 거래량(CNBC 2초 폴링 상위 30종 · 나머지는 배경 폴링)
  - `JONGTO_US` 매핑 55종 확장(네이버 월드스톡 페이지 제목으로 코드 확인: JPM→`JPM`, COST→`COST.O`, PLTR→`PLTR.O`, ARM→`ARM.O` 등)
  - ⭐ 즐겨찾기는 `ml.kr.watch.1`에 정의를 저장해 새로고침 뒤에도 유지 · 기존 ITEMS(삼성전자 등 9종)는 같은 id를 재사용
- **② 📅 캘린더 — 월간 달력 그리드 + 날짜 클릭 일정 조회** (`app.js` · `styles.css`)
  - `#calBody` 맨 위에 **월간 달력**(`#calGrid`): `◀ 2026년 12월 ▶` + `오늘` 버튼 · 요일 7칸(일 빨강·토 파랑) · 오늘 테두리 · 선택 날짜 하이라이트
  - 날짜 칸 표시: **중요(금색 점) · 보통(파랑 점) · 낮음(회색 점)** 종류별 하나씩 + 공식 일정 배지 **`휴장` / `배당락`**(12/29 배당락 · 12/30·31 휴장)
  - **날짜 클릭 → 달력 바로 아래에 그날 일정 리스트**(시간 KST · 국가 배지 · ★중요도 · 지표명 · 이전/예상/발표치 · 탭하면 요약 모달)
  - 일정 없는 날: **`예정된 주요 일정이 없어요`** + **`전체 다가오는 일정 보기`** 버튼 → 14일 목록 + 이후 주요 공식 일정(기존 뷰)
  - 기존 필터 칩(`전체/중요/미국/한국/기타`)과 **달력 점도 연동**(🔥 중요 → 금색 점만) · 4개국어(`CAL_L`) 월 제목·요일·문구
- **③ 🕘 넥스트레이드(NXT) 프리·애프터 분봉** — `naverCandles()`(및 `naverLineChart`) 분봉 요청을 `nstk`(국내 주식·ETF)이면 **`08:00~20:05`**(`startDateTime=YYYYMMDD0800&endDateTime=YYYYMMDD2005`), `nidx` 지수는 기존 `09:00~15:35` 유지
  - 라이브 실측: 삼성전자(005930) 1분봉 **1,269봉** · 15:30 이후 **669봉** · 마지막 봉 **12/18 19:59** (차트 가로축 18:30~19:59 · 19:59 시가 177,700/고가 177,800/저가 177,600/종가 177,800)
- **④ ⚙️ 설정 — 글씨 크기** (`작게 0.92 · 보통 1 · 크게 1.08 · 아주 크게 1.16`)
  - 표시 설정 카드(등락 색상·화면 테마 아래)에 4단 세그 추가 · `localStorage ml.fontScale` 저장·복원 · `html[data-fs]`
  - 모든 CSS 규칙의 `font-size(px)`를 원래 값 기준으로 다시 계산(`applyFontScale`). 헤더(`#hdr`/`.brand`/`.langbtn`/`.clock`)·하단 6칸 탭바(`.tabbar`)·카테고리 탭(`.tabs`)·상태바는 제외해 390px에서 줄바꿈·넘침·브랜드 잘림 0
  - 실측: 13.5px→15.66px(1.16배) · 탭바 9.5px 유지 · `scrollWidth 390` · 새로고침 뒤 복원 확인 · 4개국어 라벨(Small/Normal/Large/Extra large)
- **⑤ 하단 탭 `기타` → `개미놀이터`** — `index.html` 탭바 라벨 변경(6칸 모두 1줄 · 넘침 0, '개미놀이터' 39px) · `i18n-data.js` 4개국어(`Playground`)
- **⑥ 기타 탭 중복 카드 제거** — `#view-extra`의 `주요 경제 일정` 카드(`#calList`·`#calOpen`) 삭제 · `renderExtra()` 정리 (캘린더 탭이 대신) · 워커 대나무숲 리액션 4종(`like/lol/cry/fire`)도 함께 배포(`/plaza/react`)
- **버전**: `app.js v4.8.29` · `index.html ?v=4.8.29` ×15 · `manifest ?v=4.8.29` ×5 · `sw.js ml-v4.8.29` · 워커 `/health feats`에 `stocks/kr`
- **검수** (`tests/verify_v4829.py`, 라이브 390×844): **PASS 92 · FAIL 0**
  - 정적 21 · 워커 14(시총순 60·384종·counts·sort 4종·tab 7종·검색·limit·폴백) · 브라우저 57(국장/미장 정렬·분류·검색·포커스·상세 시트·종토방 2건·달력 셀 35·날짜 클릭 2건·빈 날·전체 보기·월 이동·오늘·중요 필터 연동·글씨 크기 4단·복원·무넘침·탭바 6칸·기타 일정 카드 제거·삼성전자 1분봉 NXT 19:59)
  - JS 예외 0 · 사이트 콘솔 오류 0 · 스크린샷: `v4829-live-stocks.png` · `v4829-live-stocks-us.png` · `v4829-live-calendar.png` · `v4829-live-settings-font.png` · `v4829-live-nxt-1m.png`

## v4.8.28 🎡 종토방 · 개미 놀이터 · AI 24시간 Gemini 백업 · 📷 캡처 버튼 첫 줄 이동 (2026-12-18)

![v4.8.28 라이브 모바일 — 상세 시트 상단 ☆ 왼쪽 [N] 종토방 버튼 (SK하이닉스 · 긴 이름 ETF 나란히)](screenshots/v4828-live-jongto.png)
![v4.8.28 라이브 모바일 — 기타 탭 🎡 개미 놀이터 (대나무숲 · 뇌동매매 브레이크 · 사주 투자운)](screenshots/v4828-live-playground.png)
![v4.8.28 라이브 — AI 비서 '코스피 지금 어때?' → Workers AI 한도 소진 후 무료 Gemini 백업 답변](screenshots/v4828-live-ai-gemini.png)

- **① 상세 시트 `[N] 종토방` 버튼** (`app.js` · `styles.css` · `i18n-data.js`)
  - 상세 헤더 오른쪽 액션 그룹(`☆`, `✕`) 바로 왼쪽에 **`[N] 종토방`** 버튼 — `☆`·`✕` 와 같은 **36px 높이 · 11px 라운딩 · `var(--card)` 배경 · 1px `var(--line)` 테두리 · 4px gap**, `flex:0 0 auto; white-space:nowrap`이라 긴 ETF 이름(`TIGER 미국나스닥100타겟데일리커버드콜`)에서도 안 찌그러진다. 네이버 초록 **`#03C75A`** 둥근 사각 `N` 배지(22×22·radius 6).
  - 국내 주식·국내 ETF(`src==='nstk'`·6자리 코드) → `https://m.stock.naver.com/domestic/stock/{code}/discussion` 새 창(`window.open(url,'_blank','noopener')`).
  - 미국 주식 — 네이버 해외주식 코드가 확인된 종목만 매핑(`NVDA/AAPL/MSFT/AMZN/GOOGL/META/TSLA/AVGO/AMD/MU/ASML → .O`, `TSM → TSM`), 검색으로 추가한 미국 주식은 거래소 배지(NASDAQ/NYSE 계열) 확인 시 `.O`/`.N`. 지수·환율·코인·원자재·채권·선물은 버튼을 아예 표시하지 않는다.
  - i18n: `종토방`(Forum/讨论区/掲示板) · `네이버 종토방 열기` 4개국어.
- **② 📷 차트 캡처 버튼 첫 줄 이동** (`app.js` · `styles.css`)
  - 둘째 줄(`봉 선 ✏️ ⛶ ⟳`)에 있던 `#chartCap` 을 **첫 줄(`분봉 ▾ | 일 주 월 년`) 맨 오른쪽 끝**으로 이동 — `.chartcap-first{ margin-left:auto; width:34px; height:34px; border-radius:10px; }`, 둘째 줄 `.ctype` 에서는 제거(중복 0). 클릭은 기존 `data-cap="chart"` 위임 그대로 캡처 모달 오픈.
  - 실측(390×844): `분봉`(x27·h30) · `일주월년`(x98~212·h34) · `📷`(x329~363·34×34, 차트카드 오른쪽 안쪽 여백과 일치) / 둘째 줄 `.ctype`(x27·y331·폭142) — 가로 넘침 0.
- **③ 기타 탭 → 🎡 개미 놀이터** (`index.html` · `app.js` · `v480_widgets.js` · `v480_widgets.css`)
  - **삭제 3종**: 물타기·평단가 계산기(`mountAvgCalc`·`computeAvgCalc`) · 내 포트폴리오(`renderPortfolio`·`bindPortfolio`·`pfLoad`·`#pfSum/#pfList/#pfCalc`) · 60초 1억 단타 챌린지(`mountScalpingGame`·`GAME`). 기타 탭 헤더·카피·개인정보 안내에서도 포트폴리오 문구 제거. 홈 하단의 **🌊 한강 수온 · 🪙 김치프리미엄 · 🗳️ 내일 증시 1초 투표**는 그대로 유지.
  - **🔥 실시간 한줄 대나무숲**: 자동 랜덤 닉네임(예: `물린 흑우`·`익절 여우`·`존버 거북이` … 🎲 재추첨·직접 수정 가능, `ml.v480.plazaNick`), 최대 120자, HTML 이스케이프(서버도 `<`·태그·링크·전화번호·스팸 차단), IP·브라우저 15초 쿨타임(버튼에 남은 초 표시), `👍 공감` / `😂 ㅋ` 토글(서버 집계), 25초 자동 새로고침.
  - **🧘 뇌동매매 브레이크**: `🧘 지금 추격매수 마렵다` → 10초 원형 카운트다운 + 냉정 멘트 13종(4개국어) 랜덤 · 5초 때 한 번 더 교체 → 종료 시 “사는 이유·틀렸을 때 팔 가격” 판정 멘트 + `다시 10초`, 진행 중 `그래도 참을게요(멈추기)`.
  - **🔮 오늘의 주식 운세 · 사주 재물운**(무료 클라이언트 만세력): 양력 생년월일 + 태어난 시간(24시간·모름) + 성별 → `localStorage(ml.v480.saju)` 저장. 사주 년·월·일·시주 천간·지지(한자·오행 색), 오행 분포 5줄, 오늘 일진(60갑자 · KST), 투자운 점수 0~100(부족 오행 보충·과다 오행 경계·일지 충/합/같음 반영, 같은 날 같은 결과), 잘 맞는 섹터(오행 매칭 3개), 조심할 습관, `📋 단톡방 공유 복사`, 하단 “재미로 보는 참고용” 1줄. 검증: 1990-05-15 = **庚辰(경진)일**, 2000-01-01 = 戊午일, 2003-02-09 = 癸丑일, 2026-12-18 일진 = **丙寅(병인)일**.
  - **워커 `/plaza/posts` · `/plaza/react`** (`worker/index.js`): `KIS_KV 'plaza_v1'` 최근 30개(30일 보존) · `POST /plaza/posts {text≤120, nick≤14, clientId}`(IP+clientId 15초 쿨타임 429 · HTML/링크/광고 400) · `POST /plaza/react {id, type:'like'|'lol', clientId}`(토글 · 글당 브라우저별 1표).
- **④ AI 비서 24시간 무중단 — 무료 Gemini 백업** (`worker/index.js` · `worker/deploy.py`)
  - Workers AI 무료 일일 뉴런(10,000) 소진 **`4006`** 확인 시 `AI_DOWN_UNTIL`(10분)로 건너뛰고 **무료 Gemini API** 로 자동 폴백. 키는 **Worker 시크릿 `GEMINI_KEY`**(쉼표 구분 다중 키, 최대 4)에만 있고 코드·저장소에 하드코딩 0.
  - 모델 순서: `gemini-3.1-flash-lite`(2026-12-18 기준 0.4~0.8초 실제 동작) → `gemini-2.5-flash` · `gemini-2.0-flash`(둘 다 신규 사용자 404 확인) → `gemini-3.5-flash` · `gemini-flash-latest`. 404 모델은 isolate 내에서 재시도하지 않고, 429/403 키는 다음 키로, 요청당 14초 제한·전체 24초 예산.
  - `deploy.py`: `--gemini-file ~/.config/gemini_tts_keys4 --gemini-max 2`(기본) — 파일에서 읽어 `GEMINI_KEY` 시크릿으로 등록하고 값은 출력하지 않는다(`--no-secrets` 와 별개 · `--no-gemini` 로 건너뜀). 이번 배포: `gemini keys: 2`, `secret GEMINI_KEY: 201 True`.
  - `/health` → `{ v:'1.8.7', site:'4.8.28', gemini:2, feats:[… 'plaza/posts','plaza/react' …] }` · `POST /ai/chat {"query":"코스피 지금 어때?"}` → `ok:true, model:'gemini:gemini-3.1-flash-lite'`, 0.04~0.9초.
- **⑤ 부수 수정** — `i18n.js` 클릭 핸들러가 `<html data-lang="ko">` 까지 `closest('[data-lang]')` 로 잡아 **모든 클릭의 기본 동작(폼 제출)을 막던 버그**를 `closest('button[data-lang]')` 로 한정(사주 폼 제출이 이 때문에 막혔음 — `mountSaju` 도 제출 버튼 클릭을 직접 받도록 이중 안전).
- **검증 (`tests/verify_v4828.py`)**: 라이브 **PASS 64 · FAIL 0** (정적 13 + 워커 12 + 라이브 390×844 브라우저 39) · JS 페이지 예외 0. 콘솔 오류는 샌드박스 공용 IP의 업비트 WebSocket 429(기존 환경 한계)뿐.
  - 종토방: `N 종토방` 72×36 · `☆`·`✕` 와 같은 y·같은 radius(11px)·같은 배경 `rgb(17,24,35)`·같은 테두리 `rgb(28,36,49)`·gap 4px · N 배지 `rgb(3,199,90)` · 클릭 `['https://m.stock.naver.com/domestic/stock/000660/discussion','_blank','noopener']` · ETF `486290`(TIGER 미국나스닥100타겟데일리커버드콜) 72×36 한 줄 유지 · NVDA→NVDA.O, TSM→TSM, 지수/환율/코인/금선물 숨김.
  - 캡처: 첫 줄 직계 · `#chartType [data-cap]` 없음 · 클릭 → 캡처 모달(1050×1645 PNG) 오픈 스크린샷 `v4828-live-chartcap.png`.
  - 개미 놀이터: 3카드 · 삭제 3종 요소 0·문구 0 · 홈 위젯 4장 유지 · 대나무숲 글 작성→서버 저장→목록 첫 줄 · 쿨타임 15초 → 14…0 · 👍 공감 1→0 토글 · 브레이크 10→✓ 판정·중단 · 사주 庚午·辛巳·庚辰·시 모름 → 점수 62 · 섹터 3 · 복사문 클립보드 확인 · 새로고침 유지 · AI 비서 Gemini 답변(‘쉬는 중’ 아님).
  - 워커: `/plaza/posts` HTML·링크 400 · 정상 200 · 최근 30개 · 쿨타임 429(retry 15) · `/plaza/react` like/lol 토글 · 없는 글 404. 검수 글은 끝나고 `KIS_KV plaza_v1` 원상 복구(최종 count 0 확인).
- **버전 범프**: `app.js` `v4.8.28` · `index.html` `?v=4.8.28`(15곳) · `manifest.webmanifest` `?v=4.8.28`(5곳) · `sw.js` `ml-v4.8.28` · 워커 `v1.8.7`(`worker/deploy.py --no-secrets`). 커밋 `70b85f2` → `chartlive/chartlive.github.io` `main` 푸시.

## v4.8.27 🧺 국내 ETF 탭 — 워커 `/etf/kr`(전체 1,199종 · 20초 캐시) + 정렬·분류·검색·지표 행 + 기존 상세 시트 연결 (2026-12-18)

![v4.8.27 라이브 모바일 390×844 — 🧺 국내 ETF 탭 (시총순 · 전체 1,199종 중 상위 60 · KODEX 200)](screenshots/v4827-live-etf-list.png)
![v4.8.27 라이브 모바일 — KODEX 200(069500) 행 클릭 → 상세 차트 시트 (ETF 지표 · 일봉 177봉 · AI 종합 분석)](screenshots/v4827-live-etf-detail.png)

- **① 워커 `/etf/kr` 신규** (`worker/index.js`)
  - 네이버 금융 `https://finance.naver.com/api/sise/etfItemList.nhn?etfType=0&targetColumn=market_sum&sortOrder=desc` 1회 호출로 상장 ETF 전체 **1,199종**(EUC-KR 응답 → `TextDecoder('euc-kr')`)을 받아 **20초 KV(`etf_kr_v1`)·인메모리 캐시** 후 서버에서 정렬·분류·검색·limit.
  - 쿼리: `sort=cap`(시총순, 기본) | `value`(거래대금 `amonut` desc) | `up`(등락률 desc) | `down`(등락률 asc) · `tab=0`(전체) | `1`~`7`(`etfTabCode`: 1 국내시장지수·2 국내업종/테마·3 국내파생·4 해외주식·5 원자재·6 채권·7 기타) · `q`(이름/코드, 공백·대소문자 무시) · `limit` 1~200(기본 60).
  - **단위 확인(네이버 원문 대조)**: `amonut` = **백만원** → `val`(원) = `amonut × 1e6` · `valEok`(억원) = `amonut / 100` · `valText` = `wonText(val)` (KODEX 200 `1,414,371` → `1조 4,144억`) / `marketSum` = **억원** → `cap` 그대로 · `capText` (예: `209,756` → `20조 9,756억`).
  - 응답 행: `code`(itemcode)·`name`(itemname)·`tab`(etfTabCode)·`price`(nowVal)·`diff`(changeVal)·`pct`(changeRate)·`nav`·`r3m`(threeMonthEarnRate)·`vol`(quant)·`val`·`valEok`·`valText`·`cap`·`capText` + `counts`(분류별 개수)·`total`·`matched`·`sort`·`tab`·`limit`.
  - 실패 시 직전 성공본(KV)으로 버티고 `src:'stale'`, `/health` `feats` 에 `etf/kr` 추가. **배포**: `python3 worker/deploy.py --no-secrets` (upload 200 · `*/5 * * * *` 유지).
- **② 프론트 — 🧺 국내 ETF 탭** (`app.js` · `styles.css` · `i18n-data.js`)
  - `CATS` 에 `{ id:'etf', label:'국내 ETF', icon:'🧺' }` 추가(`semi` 옆) → 상단 카테고리 탭·스와이프·딥링크(`?nav=market&cat=etf`)·탭 순서 저장 모두 자동 합류.
  - 전용 뷰 `renderEtfList`: **정렬 칩** `시총순/거래대금/상승률/하락률` · **분류 칩** `전체/국내지수/업종·테마/파생·레버/해외/채권`(개수 표시) · **검색 인풋**(이름·코드, 220ms 디바운스 → `q`, 응답 뒤엔 입력칸을 다시 그리지 않아 포커스 유지).
  - 행: 종목명 · `ETF` 배지 · 코드 · 분류 · **NAV · 3개월 수익률** · **거래대금 · 시총** · 현재가(원) · 등락폭/등락률. 머리글 `🧺 국내 ETF · 시총순 60 / 1,199`. 순서 편집 버튼은 ETF 탭에서 숨김.
  - 클릭 시 `etf_<코드>` 임시 항목(`cat:'etf'`, `src:'nstk'`, `key:code`, `badge:'ETF'`, `mk:'KR'`, `ysym: code+'.KS'`)으로 **기존 상세 시트 `openSheet` 그대로** — 분봉·일/주/월/년봉(네이버 OHLC) · AI 종합 분석 · 차트 캡처 · ⭐ 즐겨찾기. 시트 지표에 NAV · 3개월 수익률 · 거래대금 · 시총 · 분류 추가.
  - ⭐ ETF 는 정의를 `ml.etf.watch.1` 에 저장(`etfPersistWatch`/`etfRestoreWatch`) → 새로고침 뒤 관심목록에 유지. `applyNaver`·`itemById`·`tick`(⭐ ETF 코드 네이버 폴링 합류, ETF 탭·상세·⭐ 있을 때만 `/etf/kr` 15초 갱신) 연동.
  - 상세 시트가 열린 첫 프레임에 시세·지표가 비던 공백 수정 — `openSheet` 에서 `sheetOpen = true` 를 `buildSheet` 전에 설정.
  - `i18n-data.js`: `국내 ETF`(Korean ETFs)·`시총순`·`상승률`·`하락률`·`국내지수`·`업종·테마`·`파생·레버`·`3개월`·검색 placeholder·안내 문구 4개국어 추가.
- **검증 (`tests/verify_v4827.py`)**: mock **PASS 53 · FAIL 0**, live **PASS 77 · FAIL 0**. 라이브 390×844 실측 — 시장 → 🧺 국내 ETF → 60행(시총순, KODEX 200 069500 · NAV 80,235 · 3개월 -24.41% · 거래대금 1조 4,144억 · 시총 20조 9,756억 · 80,075원 -0.18%) → 거래대금/상승률/하락률 정렬(sort=value/up/down · 내림/오름차순) → 해외(tab=4 · 392종)/채권(tab=6 · 172종) → 검색 `KODEX 200`(14건 · 포커스 유지)·`069500`(1건) → KODEX 200 클릭 → 상세 시트(일봉 177봉 → 5분 233봉 → 1분 763봉, 네이버 OHLC) → ⭐ → 관심종목 → 새로고침 유지. 워커 단위·정렬·검색·limit·폴백 실측 통과. (샌드박스 공용 IP는 업비트 WS 429만 발생 — 기존 알려진 환경 한계.)
- **버전 범프**: `app.js` `v4.8.27` · `index.html` `?v=4.8.27`(15곳) · `manifest.webmanifest` `?v=4.8.27`(5곳) · `sw.js` `ml-v4.8.27` (`chartlive/chartlive.github.io` `main` 푸시).

## v4.8.26 🔥 랭킹 100위 더보기 · 공유 사진 우선 · 알림 가이드·배너/진동 · manifest #0D111A (2026-12-18)

![v4.8.26 라이브 모바일 390×844 — 급등·거래대금 100위 모달 (1위 다비오 +176.50%)](screenshots/v4826-live-rank100.png)
![v4.8.26 라이브 모바일 — 알림 설정 안내 카드 + 차단 시 3단계 해결 안내](screenshots/v4826-live-alert-guide.png)
![v4.8.26 라이브 모바일 — 테스트 알림 인앱 배너(모달 위 최상단 z-index 230)](screenshots/v4826-live-alert-banner.png)
![v4.8.26 라이브 모바일 — 100위 목록에서 종목 클릭 → 상세 차트 시트](screenshots/v4826-live-detail.png)

- **① 급등·거래대금 `더보기 (100위까지 보기) →` → 100위 모달**
  - 워커 `/ranking/kr`: `limit`(10~100, 기본 10) 지원 — `naverRanking(listingType, marketType, limit)` 은 `size=limit` 으로 요청하고, 네이버가 1회에 20~50개만 주면 `index` 페이지네이션으로 이어 받아 최대 100개까지 수집. `naverUpFallback` 도 `page/pageSize` 로 limit 지원, `rankShape(list, type, market, limit)` 로 행 수 제한.
  - `v480_widgets.js` `mountHotRanking`: TOP 10 카드 아래 버튼 추가 → 전체 화면(390×844에서 390×844)에 가까운 큰 모달. **전체/코스피/코스닥** × **급등률/거래대금** 전환, **종목명·코드 검색**(원 순위 유지), 1~100위 리스트(순위·종목명·코드·시장·현재가·등락률·거래대금). 종목 클릭 시 모달이 닫히고 `CTX.openDetail` 로 상세 차트 시트가 바로 열린다.
  - 실측: `limit=100` → 100행(1위 다비오 0012G0 +176.50% 1조 7,029억 ~ 100위 프리티), 코스피 필터 → 100행 전부 KOSPI, 거래대금 전환 → SK하이닉스 3조 7,260억 1위, 'SK' 검색 5행(원 순위 1·5·19), '000660' 검색 1행 → 클릭 → SK하이닉스 상세 시트 열림.
- **② 어플 뜰 때 흰 테두리 방지**
  - `manifest.webmanifest` `background_color`·`theme_color` → **`#0D111A`**(아이콘 풀블리드 배경색과 동일), `index.html` `theme-color`·`app.js` 다크 `metaTheme` 도 `#0D111A`.
  - `icons`: `icon-192.png`(any) · `icon-512.png`(any) · `icon-maskable-512.png`(maskable) 분리 유지 + `?v=4.8.26`. 세 아이콘 가장자리 2,048/768/2,048픽셀 전부 여백·흰색 0(모두 `rgb(13,17,26)` = `#0D111A`).
- **③ 기사 공유 `og:image` — 원문 사진 우선, 없을 때만 배너**
  - 원인: `app.js` `artWarmShort` 가 기사 모달을 열자마자(사진이 아직 빈 상태로) `POST /s` 를 보내 단축링크에 `img:''` 가 저장되고, 사진이 늦게 도착해 다시 호출해도 `shortUrl` 이 이미 있어 조기 반환 → 워커 `/s/:code` 는 `title` 이 있으면 `shareMeta` 를 건너뛰어 `og-banner.png` 로 떨어졌다.
  - 수정: ① 워커 `/s/:code` — `shareImgOk()` 로 `rec.i` 가 기사 사진인지 판별, 제목이 있어도 사진이 비면 원문 메타(`shareMeta`)를 조회해 원문 `og:image` 를 사용(둘 다 없을 때만 `SHARE_FALLBACK_IMG`). ② `artWarmShort` — 대표사진이 늦게 채워지면(`_shortImg !== A.image`) 같은 단축코드로 `POST /s` 를 한 번 더 보내 KV 에 `img` 저장.
  - 실측(`kakaotalk-scrap/1.0`): `/s/vw3nc4`·`/s?u=https://n.news.naver.com/mnews/article/009/0005779960` 모두 `og:image`·`twitter:image` = `…/news/img?url=https%3A%2F%2Fimgnews.pstatic.net%2Fimage%2F009%2F2026%2F12%2F18%2F0005779960_001_20261218174506557.jpg%3Ftype%3Dw800` (프록시 200 · image/jpeg 800×270).
- **④ 알림 기능 사용법·설명 개선 & 인앱 배너/진동**
  - 옛 `설치형 앱(PWA)으로 열면 백그라운드에서도 옵니다` 문구 삭제. 모달 상단 안내 카드: `화면이 켜져 있는 동안 급등락·지표·목표가를 실시간으로 알려드려요.` / `브라우저 알림이 꺼져 있어도 화면 상단 알림 배너와 진동은 바로 작동해요!`
  - `차단됨`·`지원 안 됨`일 때만 안드로이드 크롬·삼성 인터넷 3단계 해결 안내 박스 표시(허용 시 숨김).
  - `notify()` → OS `Notification` 권한과 무관하게 상단 인앱 배너 `.w480-albanner`(z-index 230 — 모달 120·토스트 220 위) + `navigator.vibrate([100,50,100])`. `testAlert()` 도 `notify()` 를 거쳐 같은 배너·진동을 낸다.
- **검증 (`tests/verify_v4826.py`)**: mock **PASS 42 · FAIL 0**, live **PASS 50 · FAIL 0**. 라이브 390×844 실측 — 100위 모달 100행·필터·검색·상세 시트, 알림 안내 카드·3단계 안내·테스트 배너(상단 y=8·z 230)·진동 `[100,50,100]`, JS 예외 0. (샌드박스 공용 IP는 업비트 WS 429만 발생 — 기존 알려진 환경 한계, 앱 로직 오류 아님.)
- **버전 범프**: `app.js` `v4.8.26` · `index.html` `?v=4.8.26`(15곳) · `manifest.webmanifest` `?v=4.8.26`(5곳) · `sw.js` `ml-v4.8.26` (`chartlive/chartlive.github.io` `main` 푸시). 워커 `python3 worker/deploy.py --no-secrets` 배포 완료.

## v4.8.25 🔔 알림 설정 모달 위에 토스트가 가려지던 z-index 수정 (2026-12-18)

![v4.8.25 라이브 모바일 390×844 — 알림 설정 모달 위에 뜬 토스트](screenshots/v4825-live-alert-toast.png)

- **원인**: 앱 공용 토스트 `.toast`(`styles.css`)의 `z-index: 80` 이 알림 설정 등 위젯 모달 `.w480-modal-wrap`(`v480_widgets.css`)의 `z-index: 120` 보다 낮아, 모달이 열린 상태에서 `알림 허용`·`테스트`·`목표가 추가/삭제` 를 눌러도 토스트가 모달 백드롭 뒤에 완전히 가려져 무반응처럼 보였다.
- **수정**: `.toast` 의 `z-index` 를 `80` → **`220`** 으로 상향 — `.w480-modal-wrap`(120) · `.w480-toasts`(150) · `#capModal`(90) · `.w483-modal`(84) · `.modal`(70) 등 모든 모달·레이어 위 최상단에 표시된다.
- **버전 범프**: `app.js` `v4.8.25` · `index.html` `?v=4.8.25`(15곳) · `manifest.webmanifest` `?v=4.8.25`(5곳) · `sw.js` `ml-v4.8.25` (`chartlive/chartlive.github.io` `main` 푸시).

## v4.8.24 ✂️ 기사 공유 문구에서 홍보 한 줄 제거 — `📰 제목` + 짧은 링크 2줄 (2026-12-18)

- **기사 공유 문구(`app.js` `artShareLink()`)**: `📰 제목` / `📊 마켓라이브에서 실시간 차트·시황 보기` / 링크 3줄 → **`📰 ${A.title}\n${url}` 2줄만** 공유(홍보 문구 제거). `navigator.share` 와 클립보드 복사 모두 같은 2줄 문구를 쓴다.
- **버전 범프**: `app.js` `v4.8.24` · `index.html` `?v=4.8.24`(15곳) · `manifest.webmanifest` `?v=4.8.24`(5곳) · `sw.js` `ml-v4.8.24` (`chartlive/chartlive.github.io` `main` 푸시).

## v4.8.23 🌙 선물 주간·야간·해외 탭 — 야간 미결제(ΔOI) 수급 · 해외선물 CFTC COT · 가격 차트 세션 토글 · 알림 허용 토스트 · 아이콘 (2026-12-18)

![v4.8.23 라이브 모바일 390×844 — 선물 야간 미결제(ΔOI) 수급(18:10 신규 매수(롱) 유입)](screenshots/v4823-live-m-night-sec.png)
![v4.8.23 라이브 모바일 — 해외선물 CFTC 포지션(S&P 500)](screenshots/v4823-live-m-cftc-sec.png)
![v4.8.23 라이브 모바일 — 코스피200 선물 1분봉 야간 세션 차트](screenshots/v4823-live-m-sheet-night1m.png)
![v4.8.23 라이브 데스크톱 1440×900 — 선물 야간 미결제 수급](screenshots/v4823-live-d-night.png)

- **선물 매매동향 [주간 / 야간 / 해외] 탭** (홈 매매동향 '선물' 선택 시 + 코스피200 선물 상세 시트)
  - **주간**: 기존 코스피200 선물 주간장(08:45~15:45) 개인·외인·기관 실시간 꺾은선 & 일별/주별/월별 그대로(선물 선택 시에만 모드 탭, 코스피·코스닥은 기존 유지).
  - **야간**: 야간선물(18:00~06:00 KST) 5분 누적 **가격 · 미결제약정(OI) · ΔOI** 3단 차트 + 현재 수급 국면 배지(`신규 매수(롱) 유입` / `숏커버링 반등` / `신규 매도(숏) 유입` / `기존 롱 청산`) + 안내 `KRX 야간 개인/외인/기관 순매수는 비공개 → 미결제 증감(ΔOI) 기반 수급 추적`. 야간장 전에는 `야간장은 18:00에 시작해요` 대기 안내, 밖에는 직전 야간 세션(예: 12.17 18:00~12.18 06:00)을 그대로 보여준다.
  - **해외**: 나스닥100 · S&P 500 · CME 비트코인 전환 칩 + CFTC 공식 주간 COT 최근 12주 — 자산운용(기관) · 레버리지펀드 · 개인(비보고) 순포지션(Long−Short) 막대 · 전주 대비 · 발표 기준일(`2026.12.14 (월)`).
- **워커 (`worker/index.js`)**
  - `futNightWindow` · `futNightSessionOf` · `futDaySessionOf` · `futNightRegime` · `futNightUpdate` · `futNightView`: 야간장(평일 18:00~익일 06:00, 금요일 밤→토요일 새벽 포함 · 월요일 새벽 휴장) 동안 KIS `CM` 야간선물 현재가(`futs_prpr`) · 미결제약정(`hts_otst_stpl_qty`) · 누적거래량(`acml_vol`)을 KV `fut_night_v1:{거래일}` 에 5분 버킷으로 누적(같은 버킷 55초 스로틀 · 자정을 넘으면 m 1440+ 연속 · 최대 160점 · TTL 14일).
  - `futNightRegime`: ΔP·ΔOI 로 4국면 자동 판정 — 가격▲ ΔOI▲ `long_in` · 가격▲ ΔOI▼ `short_cover` · 가격▼ ΔOI▲ `short_in` · 가격▼ ΔOI▼ `long_exit` · 변화 없음 `flat`.
  - `/kis/trend/market?market=FUT` · `/trend/futures` 응답에 `night: { date, session, live, pts:[{t,m,p,oi,doi,dp,vol,regime}], latest }` 포함 · `scheduled`(`*/5 * * * *`) 크론도 야간장이면 `futNightUpdate` 실행 · 18:00 첫 점부터 실측 누적 확인(18:00 787.05/151,207 → 18:05 786.80/151,221 ΔOI +14 `short_in` → 18:10 ΔOI +38 `long_in`, 가격 787.25→787.70 갱신).
  - `cftcCOT(env)`: 무인증 CFTC 공식 API(`publicreporting.cftc.gov/resource/gpe5-46if.json` · Legacy COT)에서 `209742` E-mini 나스닥100 · `13874A` E-mini S&P500 · `133741` CME 비트코인 최근 12주를 받아 `asset_mgr_positions_long/short` · `lev_money_positions_long/short` · `nonrept_positions_long_all/short_all` · `open_interest_all` 의 순포지션(Long−Short)을 정리. KV `cftc_cot_v1` 6시간 캐시, 실패 시 직전 KV 유지. 라우트 `/trend/cftc` + `/kis/trend/market?market=CFTC`.
  - `/kis/chart?…&sess=day|night|all`: 선물 분봉 세션 필터 — 주간(08:45~15:45) F봉 · 야간(18:00~06:00) CM봉 · 전체(직전 야간+최근 주간 시간순) · 페이지 확충(1분 야간 8페이지 → 세션 필터 710봉 · 주간 411봉 · 전체 1121봉) · 15초 워밍 캐시로 빠른 세션 토글 대응.
  - **배포**: `python3 worker/deploy.py --no-secrets`(17:07 → 17:29 → 18:09 KST) · upload 200 · `*/5 * * * *` 유지.
- **프론트 (`app.js` · `styles.css` · `i18n-data.js`)**
  - `FUT_MODE_TABS` [주간/야간/해외] · `trSelRow()` · `renderMktTrend()` · `bindMktChips()`(홈) / `renderFutTrend()` · `futTrendHtml()`(상세 시트) — 홈·시트 모두 같은 탭. 야간·해외 탭에서는 보기(오늘/일별/주별/월별) 버튼을 숨기고 정적 `hm-h` 헤더 대신 전용 헤더.
  - `futNightNorm()` · `futNightBodyHtml()` · `trDrawNight()`(18:00~06:00 고정 x축 3단 캔버스 196px) · `trNightTipBind()`(가격·OI·ΔOI·국면 툴팁) · 대기/직전 세션/실시간 배지.
  - `cftcBodyHtml()` · `cftcGroups()` · `paintCftc()` · `loadCftc()`(10분 캐시) — 자산 칩(나스닥100/S&P 500/CME 비트코인) · 큰 숫자 3칸(전주 대비) · CFTC 공식/발표 기준일 띠 · 12주 막대(개인·자산운용·레버리지펀드).
  - 가격 차트 세션 토글: `#chartSess`([주간 08:45~15:45] [야간 18:00~06:00] [전체]) — 코스피200 선물 **분봉**에서만 표시 · `futSessActive()`(미선택이면 지금 세션 자동 — 야간이면 야간) · `syncFutSessUI()` · `kisCandles()` `&sess=` + 차트 캐시 키에 세션 포함 · 세션 차트 `CH_BUDGET` 17초 · 응답이 늦게 와도 라벨은 요청 시점 세션 고정 · 이미 표시 중인 세션을 다시 누르면 무시.
  - i18n-data: v4.8.23 새 문구 40여 개 4개국어 추가.
- **알림 허용 버튼 (`v480_widgets.js`)**
  - 제보: "알림 허용 버튼을 눌러도 아무 반응이 없다" — `Notification.requestPermission()` 결과가 조용히 끝나던 문제.
  - `[data-perm]` 클릭 → `granted` `toast('🔔 알림이 허용됐어요!')` + 테스트 알림 1건 · `denied` `toast('브라우저 설정(주소창 왼쪽 아이콘 → 권한 → 알림)에서 알림을 허용해 주세요.')` · `unsupported`(카톡 인앱 등) `toast('현재 브라우저(카톡 인앱 등)에서는 알림이 지원되지 않아요. 크롬 또는 설치한 앱에서 열어주세요.')`.
  - `paintPerm()`: `지원 안 됨` 상태 추가 · 버튼은 허용된 뒤에만 숨김(차단·미지원도 눌러서 안내를 받을 수 있게) · 4개국어 DICT 키 6개 추가.
- **아이콘 5종 (`tools/make_icons_v4823.py`)**
  - 요청: "마켓라이브 아이콘 너무 작아 테두리 없애고 키우는게 좋을듯" — 바깥 금색 테두리 링·안쪽 여백 완전 제거, `#0D111A` 풀블리드 배경, 골드 M 차트 심볼(`ml_mark_7` 실측 기하) + '마켓라이브' 한글 텍스트(IBM Plex Sans KR Bold · 영문 서브 생략).
  - 콘텐츠 폭 **70.5%**(중앙 68~72% 안), 가장자리 3% 띠에 배경 외 픽셀 0 — `icon-512.png` · `icon-192.png` · `apple-touch-icon.png`(180) · `icon-maskable-512.png` · `favicon-64.png` 모두 같은 마스터에서 생성.
- **버전 범프**: `app.js` `v4.8.23` · `index.html` `?v=4.8.23`(15곳) · `manifest.webmanifest` 아이콘 `?v=4.8.23` · `sw.js` `ml-v4.8.23` · 커밋 `9b463ff` → `b8f3dfb` → `0c0e112` (`chartlive/chartlive.github.io` `main` 푸시 → Pages build `built`).
- **부수 수정**: v4.8.22 `sw.js` 주석에 있던 `*/5` 가 블록 주석을 닫아 **서비스워커 스크립트 문법 오류**가 있었음(등록 실패) → `매 5분 크론도`로 고침. 라이브에서 `navigator.serviceWorker.getRegistration()` 활성(activated) 확인.
- **검수(`tests/verify_v4823_night_cftc.py`)**
  - **결정형 PASS 66 · FAIL 0** — 정적 16(버전·라우트·i18n·CSS·아이콘 5종 기준) · 워커 27(창/세션 날짜·4국면·5분 버킷 누적·55초 스로틀·같은 버킷 교체·자정 연속 m=1445·가격 0 무시·창 밖 null·futNightView live/직전 세션·cftcCOT 12주/순포지션/KV 6시간 캐시/실패 stale) · 프론트 mock 23(홈 [주간/야간/해외]·코스피 기존 유지·야간 4국면 배지·대기·직전 세션·CFTC 칩/기준일/전환·시트 야간/해외·세션 토글 sess 3종·`[data-perm]` granted/denied/unsupported 토스트).
  - **라이브 PASS 46 · FAIL 0** — 390×844 모바일 + 1440×900 데스크톱: v4.8.23 · SW activated · 야간 탭 점 3개(= API) `live:true`(18:10 787.25 / 151,259 ΔOI +38 `long_in`) · CFTC 3종목 12주 · 발표 기준일 2026.12.14 (월) · 자산운용 순포지션 78,860 · S&P 500 전환 +899,875 · 시트 야간/해외 · 1분봉 세션 토글(주간 411봉 · 야간 12봉 · 전체 423봉 = 411+12) · JS 예외 0 · 사이트 콘솔 오류 0(외부 업비트 429 7~8건은 분리 기록).
  - 스크린샷: `screenshots/v4823-live-m-night-sec.png` · `v4823-live-m-cftc-sec.png` · `v4823-live-m-sheet-night1m.png` · `v4823-live-d-night.png` · `v4823-live-*-sheet-*.png` · `v4823-mock-*.png` · 리포트 `v4823-mock-report.json` · `v4823-live-report.json`.

## v4.8.22 📈 매매동향·선물 장 마감 확정치(15:30/15:45) 끝까지 반영 (2026-12-18)

![v4.8.22 라이브 모바일 390×844 — 코스피 매매동향 `15:30 장마감` 확정치(상단 3칸·꺾은선 끝점·하단 장마감 카드 일치)](screenshots/v4822-live-m-trend-kospi.png)
![v4.8.22 라이브 모바일 — 코스피200 선물 `15:45 장마감` 확정치(+1,159 / +8,154 / -9,434)](screenshots/v4822-live-m-trend-fut.png)
![v4.8.22 라이브 데스크톱 1440×900 — 코스피 매매동향 확정치](screenshots/v4822-live-d-trend-kospi.png)

- **원인**
  - `worker/index.js` `intradaySnapshot()`: `phase === 'open'`(09:00~15:35)일 때만 스냅샷을 누적하고 15:30 장이 닫히는 순간 멈춰, 코스피·코스닥 꺾은선이 장중 끝점(`15:18`)에서 멈춰 있었다(확정치 -1,955 / -2,974 / +4,221 vs 끝점 -707 / -5,815 / +5,858)
  - `worker/index.js` `futIntradayUpdate()`: `futIntraWindow(p)`(08:45~15:45)를 벗어나면 즉시 중단해 15:45 동시호가·장후 최종 확정치가 `15:45` 점에 반영되지 않았다(오늘 `15:45` 점 외국인 `7,220` → 최종 `8,154`)
  - `app.js`: 장 마감 후에도 홈 매매동향 상단 3칸·꺾은선 끝점이 오래된 장중 스냅샷 끝점(`15:18 장중`)을 보여 하단 `장마감` 카드 확정치와 숫자가 어긋났다
- **워커 (`worker/index.js`)**
  - `intradaySnapshot(env, market, finalRow)`: 정규장 5분 누적은 `09:00~15:30`으로 유지하고(15:30~15:35 `open` 구간에 `15:31` 점이 생기지 않게 함), **장 마감 확정 구간(`closeFinalWindow` · 평일 15:30~18:10 KST)** 에는 오늘 당일 행(`rows[0]`, 없으면 네이버 당일 값)과 마지막 점을 비교해 **`15:30` 확정점(`hm:'1530'`)** 을 추가·갱신. 이미 있으면 쓰기 0 · 값이 바뀌어도 **60초에 1회까지만 KV 쓰기**(`finAt`, 무료 쓰기 한도 보호) · 기존 `1530` 점은 교체(중복 추가 0) · 스냅샷 점이 없으면 만들지 않음(막대 폴백 유지)
  - `futIntradayUpdate(env, nv)`: 08:45~15:45 5분 버킷 누적 유지 + **장 마감 확정 구간(`futFinalWindow` · 평일 15:45~17:30 KST)** 에 `nv.d === today`이면 **`15:45` 최종 확정점(`t:'15:45'`)** 을 추가·갱신(같은 값이면 쓰기 0 · 바뀌면 60초 간격)
  - `scheduled`(`*/5 * * * *`): 15:45~17:30 선물 확정 창에도 `futIntradayUpdate` 를 실행하고, **15:30~16:10 동안 `marketTrend(env,'KOSPI'|'KOSDAQ',14)` 로 스냅샷 확정치를 크론이 한 번 더 보강**
  - **배포**: `python3 worker/deploy.py --no-secrets`(16:56 KST, upload 200 · `*/5 * * * *` 유지) 직후 `/kis/trend/market?market=KOSPI|KOSDAQ|FUT` 호출 → 오늘자 스냅샷이 `hm:'1530'`(-1,953/-2,976/+4,220 · -1,465/+714/+1,053) · 선물 `15:45`(+1,159/+8,154/-9,434)로 즉시 갱신(장마감 직후 확정치가 ±1억 조정될 때는 60초 간격으로 다시 맞춤)
- **프론트 (`app.js`)**
  - `TR_FINAL_HM`(코스피·코스닥 `1530` · 선물 `1545`) · `trFinalized()` · `trFinalIntra()` · `trEffPts()`: 장 마감 뒤 오늘 행(확정치)이 있으면 '오늘' 보기의 꺾은선 마지막 점을 **확정치로 덮어쓰거나(15:30/15:45 점) 이어 붙여(오래된 15:18 끝점)** 그린다 — 워커 스냅샷이 늦거나 ±1 조정돼도 화면은 항상 확정치와 일치
  - `trLatest()` / `trBigCaption()`: 장 마감 확정 시 상단 3칸은 오늘 확정치, 캡션 `15:30 장마감` / `15:45 장마감` (`trFinalized` 가 아니면 기존 `HH:MM 장중` 유지)
  - `renderMktTrend()` · `trViewBanner()`: 확정 뒤 꺾은선 여부를 확정점 반영 점 개수로 판단, 배너 `오늘(장마감 확정)` · 실시간 칩 숨김, i18n `장마감 확정` 4개국어 추가
  - `futTrendHtml()` · `paintFutTrend()`: FUT 상세 시트도 `15:45 장마감` 확정치로 정렬
- **버전 범프**: `app.js` `v4.8.22` · `index.html` `?v=4.8.22`(15곳) · `manifest.webmanifest` 아이콘 `?v=4.8.22` · `sw.js` `ml-v4.8.22` · 커밋 `a7c8cf3` (`chartlive/chartlive.github.io` `main` 푸시 → Pages build `built`)
- **검수(`tests/verify_v4822_close_final.py`)**
  - **결정형 PASS 40 · FAIL 0** — ① 정적 7(버전·확정점 코드·크론 경로) ② 워커 로직(브라우저 JS 엔진에서 `worker/index.js` 그대로 실행 · `Date`/`fetch`/KV 가짜): 15:35 스냅샷 `1530` 추가·같으면 쓰기 0·60초 스로틀·`1530` 교체(중복 0)·18:11/주말/빈 점/장중(10:03) 경계, 선물 15:45 확정점 교체·추가·경계, 크론 15:55(코스피·코스닥 1530 + 선물 1545) / 16:15(코스피·코스닥 그대로 · 선물만 갱신) ③ mock API 프론트: 장 마감 후 `15:18`·`15:45 7,220` 끝점이 와도 상단 3칸·꺾은선 끝점·하단 장마감 카드 모두 확정치, `15:30 장마감`/`15:45 장마감`, 장중(`open · 10:30`)엔 덮지 않음, FUT 상세 시트 `15:45 장마감`
  - **라이브 PASS 30 · FAIL 0** — 390×844 모바일 + 1440×900 데스크톱: v4.8.22 · API 마지막 점이 `1530`(KOSPI `-1,950/-2,977/+4,219` · KOSDAQ `-1,462/+712/+1,051`) · `1545`(FUT `+1,159/+8,154/-9,434`)이고 상위값·홈 상단 3칸·꺾은선 끝점·하단 장마감 카드가 모두 같은 값 · FUT 상세 시트 `15:45 장마감` · JS 예외 0 · 사이트 콘솔 오류 0(외부 업비트 429 6/2건은 분리 기록)
  - 스크린샷: `screenshots/v4822-live-m-trend-kospi.png` · `-kosdaq.png` · `-fut.png` · `v4822-live-m-fut-sheet-trend.png` · `v4822-live-d-trend-*.png` · `v4822-mock-*.png` · 리포트 `v4822-mock-report.json` · `v4822-live-report.json`

## v4.8.21 🪙 코인 업비트 단독 통일 · 기준가/등락률 널뛰기 수정 (2026-12-18)

![v4.8.21 라이브 모바일 390×844 — 암호화폐 탭(업비트 307 · 거래소 필터 제거)](screenshots/v4821-live-m-coin.png)
![v4.8.21 라이브 모바일 — BTC 상세(업비트 캔들 · 업비트 기준 안내)](screenshots/v4821-live-m-coin-sheet.png)

- **원인** — 업비트(전일 종가 09:00 KST 기준)와 빗썸(00:00 KST 기준)의 기준 시각이 달라 같은 시점 BTC 기준가가 `6,076만(+0.34%)` vs `6,236만(-2.22%)`로 크게 달랐고, `loadCoins()`가 `wsHealthy()` 확인 없이 10초마다 `state.quotes`를 덮어쓰며 `upWS.venue`·`coinState.mode`가 3분마다 업비트↔빗썸을 오가 두 거래소의 기준가·등락률이 실시간으로 교차 덮어쓰기(널뛰기)됐음
- **업비트 단독 통일 (빗썸 완전 제거)** — 사용자 최종 결정 「업비트만 쓰자」
  - `loadCoins()`: 빗썸 폴백 삭제 · 업비트 REST 하나만(09:00 KST 기준). `upDeadUntil`(ml.updead) / `coinState.mode='bithumb'` / `bithumbUntil` 제거 → `const upLimit = { fails, until }` 지수 백오프(3→6→12→24→48→96→120초)로 대체. 백오프 중엔 기존 캐시 시세 유지, `prev_closing_price` 없는 비정상 응답은 무시
  - `connectUpbitWS()` / `onWsFail()`: 거래소 인자·빗썸 WebSocket 주소 제거, 업비트 한 곳만(1.2→…→30초 지수 백오프 재연결)
  - `upbitJSON()`: 업비트 직접 호출이 429면 같은 업비트 API를 Cloudflare Worker 릴레이(`/proxy`)로 한 번 더 시도(같은 업비트 데이터·09:00 KST 기준). 직접 호출 429는 3→6→12→24→48→60초 백오프 동안 건너뜀. 릴레이까지 실패하면 지수 백오프 + 캐시 유지
  - 차트: `bithumbCandles`·`bithumbLineChart` 삭제 → `upbitCandles`(업비트 캔들) → Yahoo 장기봉 보충. 동적 코인 Yahoo 심볼은 `SYM-USD`
  - `시장 → 코인` 탭: `COIN_EXS`·`coinBarHtml()`(전체/업비트/빗썸 칩)·`setCoinEx()`·`cb:` 동적 코인 제거 → **업비트 원화마켓 307종**(거래대금 순, 섹션 제목 `🪙 암호화폐 · 업비트 · 거래대금 순 307`). `cu:`·수동 6종만 표시
  - 문구·사전: `index.html` 데이터 출처, `i18n-data.js`(빗썸/Bithumb 키 삭제 · 업비트 기준 4개국어), 상세 안내문·푸터·공유 카드 캡션 모두 '업비트'로 정리
- **기준가·등락률 널뛰기 수정**
  - `loadCoins()`: `wsHealthy()`(WS open + 25초 내 ticker 수신)면 업비트 REST로 `state.quotes`(KRW 코인 6종)를 **덮어쓰지 않고** `state.usd`(김치프리미엄)만 갱신. REST 응답을 기다리는 사이 WS가 살아나도 덮지 않음
  - `applyWsTicker()`: `prev_closing_price`가 누락되거나 0인 비정상 ticker → 기존 `prev` 보존(가격만 반영), 기존 기준가도 없으면 메시지 무시
  - `applyCoinList()`: `prev` 없는 비정상 행 스킵(동일 종목 기준가 혼선 방지 — 업비트 단독이라 이제 거래소 혼합 자체가 없음)
- **버전 범프**: `app.js` `v4.8.21` · `index.html` `?v=4.8.21`(15곳) · `manifest.webmanifest` 아이콘 `?v=4.8.21` · `sw.js` `ml-v4.8.21` · 커밋 `f463a14` → `3c169de` (`chartlive/chartlive.github.io` `main` 푸시)
- **검수(`tests/verify_v4821_upbit.py`)**
  - **결정형(mock WS) PASS 23 · FAIL 0** — 가짜 업비트 WebSocket: `wsHealthy()` 중 `loadCoins()` 3회 호출해도 REST ticker 호출 0 · 독약 prev(99,999,999) 무시, `applyWsTicker` prev 누락/0 보존·무시, 직접 429+릴레이 429 → 백오프 2배·캐시 유지, 직접 429만 → 릴레이로 시세 유지 + 직접 재시도 0, WS 재시도 URL 전부 `wss://api.upbit.com/websocket/v1`
  - **라이브 PASS 16 · FAIL 0** — v4.8.21 · 업비트 307종 · `cb:` 0 · 필터 칩 없음 · 코인 탭/상세 차트(`업비트 캔들 · 일봉`·200봉) 업비트 확인. **32초 관찰 80표본 × 8종(BTC·ETH·XRP·SOL·DOGE·USDT + 상위 동적 2종)**: `prev` 값 종목별 1개 고정 · 부호(▲/▼) 널뛰기 **0건**. 관찰 중 실제 업비트 WS도 연결(44표본 `업비트 실시간`, 초기 429 백오프 후 연결) → REST(`업비트`)→WS(`업비트 실시간`) 전환에도 `prev` 동일(60,769,000)
  - JS 예외 0 · 사이트 콘솔 오류 0 · 동일출처 4xx 0. 외부 업스트림 429(샌드박스 공용 IP: 직접 업비트 REST 3건·WS 핸드셰이크 4건)는 분리 기록 — 사이트 오류 아님
  - 리포트: `screenshots/v4821-mock-report.json` · `v4821-live-report.json`

## v4.8.20 🧩 시장 심리 홈 이동 · 하단 탭 6칸(기타·설정) 개편 · 카톡 OG 배너 캐시 버스터 (2026-12-18)

![v4.8.20 라이브 모바일 390×844 — 홈 시장 심리(공포·탐욕·VIX)](screenshots/v4820-live-m-home-sent.png)
![v4.8.20 라이브 모바일 — 하단 6칸 탭바 · 설정 탭(중요 설정 우선)](screenshots/v4820-live-m-settings.png)
![v4.8.20 라이브 모바일 — 기타 탭(부가 도구·경제 일정·포트폴리오·공유)](screenshots/v4820-live-m-extra.png)
![v4.8.20 라이브 데스크톱 1440×900 — 홈 시장 심리](screenshots/v4820-live-d-home-sent.png)

- **시장 심리 → 홈 이동** — 설정(옛 도구) 탭에 있던 `시장 심리` 카드(크립토 공포·탐욕 게이지 · VIX)를 홈 `#view-home` 의 **글로벌 마켓 바로 아래 · 실시간 투자자 매매동향 위**(`#hSentSec`)로 이동, 설정 탭에서는 제거
  - `app.js`: `loadFng()` 를 홈 진입(`afterPaint`)에서 호출, `paint()` 가 홈에서 2초마다 공포·탐욕 게이지·VIX 시세를 다시 그림(`state.nav === 'home'`) — 기존 `state.nav === 'tools'` 조건을 홈으로 이동
  - 한강 수온·김치프리미엄(`fun` 위젯) · 급등·거래대금 TOP · 1초 투표는 기존처럼 홈 하단 슬롯(`#v480HomeBottomSlot`)
- **하단 탭바 6칸 — 홈 · 시장 · 캘린더 · 뉴스 · 기타 · 설정**
  - `index.html` `#tabbar`: `data-nav="extra"`(기타, 2×2 그리드 아이콘) 추가 + `data-nav="tools"` 라벨 `도구` → `설정`(기어 아이콘 유지). 내부 라우트·딥링크(`?nav=tools` · `data-nav="tools"`) 호환 유지, `?nav=extra` 신규
  - `styles.css`: `.tabbar{grid-template-columns:repeat(6,1fr)}` · 라벨 `9.5px`·`white-space:nowrap`·`min-width:0` — 390×844 에서 6칸 균등 65px, `ko/en/zh/ja` 모두 `scrollWidth ≤ clientWidth`(잘림 0·한 줄)
  - `i18n-data.js`: `['설정','Settings','设置','設定']`(기존 '도구' 행 교체) · `['기타','Others','其他','その他']` 재사용, 새 설정 문구(알림 설정 등) 4개국어 추가, 언어 안내 문구 '도구 화면' → '설정 화면'
- **기타 탭(`#view-extra`) — 잡다한 부가 기능 분리**
  - 부가 도구 위젯(`#v480ToolsSlot` — 물타기·평단가 계산기 + 60초 1억 단타 챌린지, `v480_widgets.js` `toolsTitle` '부가 도구') · 주요 경제 일정 · 내 포트폴리오(물타기 계산기 포함) · 단톡방 공유 문구 복사
  - `app.js`: `renderExtra()` 신설, `setNav('extra')` 분기 · `paint()` 의 포트폴리오 갱신을 기타 탭에서만
- **설정 탭(`#view-tools`) — 순수 앱 설정만 중요도 순**
  - `언어 → 알림 설정 → 표시 설정(등락 색상·화면 테마) → 자동 갱신 → 관심종목 → 탭 순서 → 앱으로 설치 → 데이터 출처(+버전) → 안내`
  - 알림 설정 카드 신설 — `알림 설정 열기`(`#alertSetBtn`) → `ML_V480.openAlertSettings()` 모달(항목 5개)
  - `renderTools()` 는 탭 순서·설치 UI·관심종목 수만 갱신(시장 심리·일정·포트폴리오 제거)
- **카톡 공유 OG 배너 캐시 버스터** — 이전 `og-banner.png` 캐시가 계속 뜨는 문제 대응
  - `index.html` `og:image` · `twitter:image` · JSON-LD `image` → `https://chartlive.github.io/og-banner.png?v=4820`
  - `worker/index.js` `SHARE_FALLBACK_IMG` → 같은 URL, 워커 재배포(`python3 worker/deploy.py --no-secrets` → upload 200 · schedules 200) → `/s` 미리보기 HTML 에 `?v=4820` 확인
- **버전 범프**: `app.js` `v4.8.20` · `index.html` `?v=4.8.20`(15곳) · `manifest.webmanifest` 아이콘 `?v=4.8.20` · `sw.js` `ml-v4.8.20` · 커밋 `adb8b42` → `chartlive/chartlive.github.io` `main` 푸시
- **검수(`tests/verify_v4820_layout.py` — 로컬 54/54 · 라이브 PASS 60 · FAIL 0)**
  - 모바일 390×844 · 데스크톱 1440×900: 하단 탭 6칸 균등 폭·라벨 한 줄·잘림 0(4개국어 라벨 포함), 홈 시장 심리 게이지 SVG·VIX 숫자 렌더 및 섹션 순서(글로벌 마켓 → 시장 심리 → 매매동향), 설정·기타 탭 실제 클릭 전환, 알림 설정 모달(항목 5개) 열림
  - `og:image`·`twitter:image`·JSON-LD·워커 `SHARE_FALLBACK_IMG` 모두 `og-banner.png?v=4820` 확인, SW 캐시 `ml-v4.8.20` 활성
  - JS 예외 0 · 콘솔 오류 0(사이트) · 동일출처 실패·4xx 0 (외부 API 오류 x1 은 샌드박스 공유 IP 노이즈로 분리 기록)
- 스크린샷: `screenshots/v4820-live-m-home-top.png` · `v4820-live-m-home-sent.png` · `v4820-live-m-settings.png` · `v4820-live-m-extra.png` · `v4820-live-d-home-sent.png` · `v4820-live-d-settings.png` · `v4820-live-d-extra.png` · 리포트 `v4820-layout-report.json`

## v4.8.19 ✨ 상단 헤더 로고 다크&골드 심볼 교체 · OG 배너 안전 여백본 · 아이콘 캐시 버스터 (2026-12-18)

![v4.8.19 라이브 모바일 390×844 헤더 — 다크&골드 심볼마크](screenshots/v4819-live-m-brand.png)
![v4.8.19 라이브 데스크톱 1440×900 헤더](screenshots/v4819-live-d-brand.png)

- **헤더 로고(`.brand-mark`) 교체** — 구 파란 그라데이션(`#2547c9→#4f7cff`) SVG 마크 → 확정 다크&골드 1번 심볼(`downloads/ml_mark_7.png` = `icons/icon-192.png`)을 같은 디자인 언어로 옮긴 인라인 벡터
  - 다크 네이비 라운드 스퀘어(`#0b1120`) + 골드 이중 테두리(`#f59e0b` 바깥 1.5 · 안쪽 헤어라인 0.6/opacity .55) + 골드 캔들 4개 + 크림 지그재그 상승선(`#fef3c7`) + 빨강 LIVE 점(`#ef4444`) — 원본 ml_mark_7의 캔들 좌표·높이·상승선 꼭짓점·점 위치를 실측해 32 viewBox로 비례 축소
  - 크기 `28×28px` 정사각 · `border-radius:8px` · `overflow:hidden` · 골드 틴트 테두리 섀도. 글자 없는 심볼 전용이라 28px에서도 또렷(앱 아이콘 텍스트는 헤더 옆 `마켓라이브`가 담당)
  - `.brand` gap `7px → 4px` — 390px 한국어 헤더에서 `마켓라이브`가 말줄임 없이 한 줄에 들어오도록(라이브 v4.8.18: cw 68 = sw 68 유지)
- **아이콘 캐시 버스터** — 어플 아이콘은 이미 골드 세트(v4.8.12)지만 브라우저·PWA가 구 아이콘을 계속 보지 않도록
  - `manifest.webmanifest`: `icons[].src` 3종(192·512·maskable-512)·`shortcuts[].icons`에 `?v=4.8.19`, `name`을 `마켓라이브 · 실시간 증시`로 최신화(`short_name` 유지)
  - `index.html`: `manifest.webmanifest` · `apple-touch-icon` · `favicon-64` · `icon-192` · `icon-512` 링크에 `?v=4.8.19`
- **OG 배너 교체** — 카톡 공유 미리보기 좌우 테두리 잘림(둥근 모서리 클립) 해결을 위해 좌우 안전 여백 안쪽(`x=145~2255`)으로 다시 만든 `downloads/ml_og_vip13_4.png`(1200×630)로 `og-banner.png` 덮어쓰기 — sha256 `7795d9b5c7fc3ca2…` 바이트 동일(로컬·라이브)
- **버전 범프**: `app.js` `v4.8.19` · `index.html` `?v=4.8.19`(10개 쿼리 + 링크) · `sw.js` `ml-v4.8.19` · 커밋 `595126a` → `chartlive/chartlive.github.io` `main` 푸시
- **라이브 실측 검수(`tests/verify_v4819_brand.py` — 로컬 26/26 · 라이브 PASS 32 · FAIL 0)**
  - 모바일 `390×844`(ko-KR): 헤더 좌상단 다크&골드 벡터 28×28 · radius 8px · `y=10`(48px 행 정중앙) · 로고→브랜드명 gap 4px · `마켓라이브` 말줄임 없음(cw 68 = sw 68)
  - 데스크톱 `1440×900`: 로고 28×28·radius 8px·정렬 동일, LIVE 칩과 한 줄
  - manifest 200 · name `마켓라이브 · 실시간 증시` · 아이콘 3종(`?v=4.8.19`) 실제 로드(192·512·512) · 파비콘·apple-touch 링크 4종 `?v=4.8.19`
  - JS 예외 0 · 동일출처 4xx 0 · 실패 요청 0 · 콘솔 오류 0(사이트) — 외부 `api.upbit.com` 429 x1은 샌드박스 공유 IP 레이트리밋으로 분리 기록
  - SW 캐시 `ml-v4.8.19` 활성 · 라이브 `og-banner.png` 해시 = 로컬 해시 · 라이브 `index.html`/`sw.js`에 `?v=4.8.19`·`ml-v4.8.19` 확인
- 스크린샷: `screenshots/v4819-live-m-brand.png` · `v4819-live-d-brand.png` · `v4819-live-m-home.png` · `v4819-live-d-home.png` · 리포트 `v4819-brand-report.json`

## v4.8.18 📊 시황 리포트 '투자자별 수급' 표에 코스피200 선물 행 추가 (2026-12-18)

![v4.8.18 모달 — 투자자별 수급 3행(코스피·코스닥·선물)](screenshots/v4818-rpt-flow-table.png)
![v4.8.18 공유 카드 — 수급 표 3행](screenshots/v4818-rpt-card.png)

- **원인**: 워커 리포트 팩트(`rptCollect`)의 `투자자별 수급` / `전일 투자자별 수급`이 코스피·코스닥(`flK`·`flQ`)만 담고 코스피200 선물(FUT)을 빠뜨림 → 표가 2행뿐이었음
- **워커 `worker/index.js`**
  - `rptCollect` 병렬 수집에 `naverMarketTrend('FUT')` 추가 → `facts.flow.futures`(`{date, personal, foreign, institution, unit}`), 비면 KV `fut_hist_v1` 최신 일별로 폴백 · `coverage.flowF`
  - 결정형 리포트 `flowLine(..., '선물')` → `투자자별 수급` · `전일 투자자별 수급` 줄을 `[flK, flQ, flF].filter(Boolean)` 3행으로 (국장 마감·장전·오전·오후 공통)
  - AI 프롬프트 DATA `수급_억원.선물` + 요약·섹션 가이드·수급 형식 예시에 선물 한 줄 추가, `rptEnsureSections`도 선물 수급 누락 시 보충
- **프론트 `v483_report.js`**
  - `parseFlowLine` 시장 접두 확장 — `코스피200 선물` / `선물` 인식(표시명 `선물`), `buildCardCanvases` 수급 행 상한 2 → 3
  - 모달 4열 표 · 단톡방 복사 텍스트 · 공유 대시보드 카드(1440×1900 이하 1장) 모두 3행(코스피·코스닥·선물)으로 렌더
- **배포·재생성**: 워커 `deploy.py --no-secrets` → 16:07 KST 배포 · `GET /report/daily?type=close&date=2026-12-18&refresh=1`로 오늘 국장 마감 리포트 재생성(`generatedAt 2026-12-18T07:11:36.655Z`, deterministic — 무료 AI 뉴런 10,000 소진으로 AI 실패 → 결정형 폴백, KV `daily_report:2026-12-18:close`·`latest:close` 갱신)
  - `facts.flow.futures = {date:'20261218', personal:2646, foreign:6222, institution:-8996}` → `선물 외국인 6,222억원 순매수 · 기관 8,996억원 순매도 · 개인 2,646억원 순매수`
- **버전 범프**: `app.js` `v4.8.18` · `index.html` `?v=4.8.18` · `sw.js` `ml-v4.8.18` · 커밋 `11993b7` → `chartlive/chartlive.github.io` `main` 푸시
- **검수(`tests/verify_v4818_report_flow.py`, 라이브 실클릭 — PASS 23 · FAIL 0)**
  - 오늘 국장 마감 모달: 4열 표 헤더 `시장/외국인/기관/개인` · 3행 `코스피 → 코스닥 → 선물` · 선물 값 `6,222억원 순매수 / 8,996억원 순매도 / 2,646억원 순매수` · 표 가로 넘침 0
  - 복사 텍스트: `• 선물 수급: 외국인 6,222억원 순매수 · 기관 8,996억원 순매도 · 개인 2,646억원 순매수`
  - 공유 카드: 1장 1440×1896px(≤1900) · 글자 잘림 0 · 겹침 0 · 카드 선물 행 3값 표시 · 미리보기 모달 `1440×1896px · 1장 고화질`
  - 다른 타임(pre) 회귀: 1440×1760px · 잘림/겹침 0 · JS 예외·콘솔 오류 0
- 스크린샷: `screenshots/v4818-rpt-flow-table.png` · `v4818-rpt-modal-flow.png` · `v4818-rpt-card.png` · `v4818-rpt-card-modal.png` · 복사본 `v4818-rpt-copy.txt`

## v4.8.16 📈 선물 장중 실시간 꺾은선 · 조용한 방문자 집계 · 고검색 SEO (2026-12-18)

![v4.8.16 홈 선물 매매동향 — 장중 실시간 꺾은선](screenshots/v4816-live-home-fut.png)
![v4.8.16 선물 상세 — 오늘 꺾은선](screenshots/v4816-live-detail-fut-line.png)

- **워커 `fut_intraday_v1:{YYYYMMDD}`** — 평일 정규장(08:45~15:45 KST)에 네이버 선물 수급(`naverMarketTrend('FUT')`)이 오늘 값이면 5분 버킷 `{ t:'HH:MM', p, f, o }`를 KV에 누적(TTL 7일) · 같은 버킷은 값이 바뀔 때 교체 · `*/5` 크론과 `/kis/trend/market?market=FUT`·`/trend/futures` 요청에서 갱신 · 마감·야간엔 누적 유지
- `/kis/trend/market?market=FUT` 응답에 `intraday: { date, src: pts.length ? 'kv' : 'none', pts }` 추가(기존 `fut_hist_v1` 일별 60거래일 유지)
- **프론트** — 선물도 코스피·코스닥과 같은 차트 경험: `intraday.pts` 2점 이상이면 08:45~15:45 축 실시간 꺾은선(개인·외인·기관), 1점 이하면 막대 1세트 + `자동 누적 대기` 배지·"장중 5분 단위로 실시간 꺾은선이 자동 누적됩니다" 안내
  - 홈 `renderMktTrend`: 선물 보기 배너·안내 문구·큰 숫자 카드(15:40 장중) 연결
  - 선물 상세 `futTrendHtml`: 오늘/일별/주별/월별 탭 + 누적 추세·일별 막대 전환(코스피200 선물 카드 → 상세 시트), `futIntraNorm`으로 `{t:'HH:MM'}`→`hm` 정규화
- **조용한 방문자 집계** — 워커 `POST /visit { clientId, path }` · `GET /visit` → `{ ok, today:{date,uv,pv}, yesterday, total, recent7d }`
  - `visit_stats_v1:{YYYYMMDD}`·`visit_total_v1`에 해시 UV·PV 저장(clientId 원문 미저장), 봇 UA 제외, 같은 clientId 30분 내 재방문은 메모리 캐시로 KV 쓰기 절약, 봇/중복은 counted:false
  - 앱은 초기 로드 시 1회 조용히 POST(`localStorage` `ml.cid.v1` UUID) — 화면 UI 비노출
- **고검색 SEO** — `index.html` `title`·`description`·`keywords`·JSON-LD(`WebSite`/`WebApplication` featureList)에 `실시간 증시·코스피 선물·야간선물·야선·나스닥 선물·외국인 기관 수급·램시세·D램 현물가·경제지표 캘린더·뉴스 속보·AI 시황 리포트` 반영, `.sr-only` 시맨틱 요약 + `<noscript>` 블록 추가, `i18n-data.js` 한국어 `title`·`desc` 동일 정렬 + 새 문구 4개국어
- 버전 범프: `app.js` `v4.8.16` · `index.html` `?v=4.8.16` · `sw.js` `ml-v4.8.16`
- **배포·실측 검수(라이브)**
  - 워커: `deploy.py --no-secrets` 15:36 KST 배포(15:45 마감 전) → 15:30·15:35·15:40 5분 점 3개 누적 확인(같은 버킷 값 갱신 포함), `/trend/futures`에도 `intraday` 반환
  - `/visit`: 테스트 POST 1회 → uv 1·pv 1, 같은 clientId 재전송 pv만 증가, 봇 UA counted:false, 브라우저 실방문 후 오늘 uv 2·pv 3·최근 7일 배열 정상
  - 원격 크롬 실클릭(데스크톱 뷰포트): 홈 선물 탭 → 꺾은선 3점(15:30·15:35·15:40), 선물 상세 카드 → 오늘 꺾은선, 일별(누적/막대)·주별·월별 탭 전환, 1점 이하 폴백(막대+자동 누적 배지·안내) 강제 재현 확인, 코스피 탭 기존 동작(37점) 유지, `window.__errs` 빈 배열
  - 검증 한계: 샌드박스 Chromium은 `libnspr4.so` 누락으로 로컬 Playwright 미실행(기존 조사된 환경 제약) · 390×844 모바일 실측은 공통 컴포넌트(trDrawIntraday·trDrawBars·trDrawCum·trBigHtml) 재사용으로 갈음
  - 스크린샷: `screenshots/v4816-live-home-fut.png` · `v4816-live-detail-fut-line.png` · `v4816-live-detail-fut-bars.png` · `v4816-live-detail-fut-onepoint.png` · `v4816-live-detail-fut-day.png`

## v4.8.15 🔍 검색엔진 등록(SEO) — robots.txt · sitemap.xml · JSON-LD · 구글 서치콘솔 (2026-12-18)

- `robots.txt` 신규 — `User-agent: *` · `Yeti`(네이버) · `Googlebot` 모두 `Allow: /`, `Sitemap: https://chartlive.github.io/sitemap.xml`
- `sitemap.xml` 신규 — 메인 + 주요 진입 8개 URL(`/`, `?nav=market&cat=idx|fut|semi|coin`, `?nav=report`, `?nav=news`, `?nav=calendar`) · sitemaps.org XSD 검증 통과
- `index.html` `<head>` — `description` SEO 문구 교체, `keywords`, JSON-LD(`WebSite`+`WebApplication`, name `마켓라이브`, alternateName `MarketLive`), `google-site-verification`
- `i18n-data.js` 한국어 `desc`를 같은 SEO 문구로 정렬 — 런타임에 `meta[name=description]`을 되돌리지 않게
- 버전 범프: `app.js` `v4.8.15` · `index.html` `?v=4.8.15`(10곳) · `sw.js` `ml-v4.8.15`
- 구글 서치콘솔: URL 접두어 속성 `https://chartlive.github.io/`(계정 unframe77@gmail.com) HTML 태그 소유 확인 → `sitemap.xml` 제출 → `https://chartlive.github.io/` 색인 생성 요청
  - 사이트맵 상태는 "가져올 수 없음" — `*.github.io`에서 GSC 사이트맵 가져오기가 실패하는 알려진 사례가 있음(URL 검사 라이브 테스트로는 200·색인 가능 확인). robots.txt `Sitemap:` 줄로도 알리고 루트 URL 색인 생성 요청으로 색인을 유도.
- 네이버 서치어드바이저: 이 원격 브라우저에서 네이버 로그인이 차단됨("이 환경에서는 로그인할 수 없어요" — 비밀번호·QR 로그인 모두) → 사이트 등록·소유 확인(HTML 태그)·사이트맵 제출은 네이버 로그인이 되는 기기에서 진행 필요.
- 검증: 라이브 `https://chartlive.github.io/` — `robots.txt` 200 · `sitemap.xml` 200, `keywords`·`google-site-verification`·JSON-LD 존재, `?v=4.8.15`, `sw.js` `ml-v4.8.15`, `app.js` `VERSION v4.8.15`.

## v4.8.12 ✨ 골드 심볼마크 앱 아이콘·파비콘 교체 (2026-12-18)

![v4.8.12 아이콘 5종 — 확정 심볼마크(ml_mark_7) 기반](screenshots/v4812-icons.png)

- 확정 심볼마크(`downloads/ml_mark_7.png` — 다크 네이비 + 골드 이중 테두리 + 골드 캔들·상승선 + 빨강 LIVE 점)를 앱 아이콘·파비콘으로 교체 — `tools/make_icons_v4812.py`
  - `icons/icon-512.png`·`icons/icon-192.png`: 마크 그대로(투명 모서리 유지)
  - `icons/apple-touch-icon.png`(180): iOS 홈 화면용 — `#0b1120` 불투명 배경
  - `icons/icon-maskable-512.png`: Android 마스크 세이프존용 — 마크 66% 축소 + `#0b1120` 풀배경
  - `icons/favicon-64.png`: 64×64 파비콘 신규 + `index.html` `<link rel="icon" sizes="64x64">`
- 버전 범프: `app.js` `v4.8.12` · `index.html` `?v=4.8.12` · `sw.js` `ml-v4.8.12`(정적 셸에 `favicon-64.png`·`icon-maskable-512.png` 추가)
- **OG 공유 배너(1200×630)는 보류** — 후보 8종(`downloads/og-banner-candidates/og-banner-1~8.png`, `contact-sheet.png`) 중 사용자 선택 후 확정·적용 예정. 그때까지 `og:image`는 `icons/icon-512.png` 유지, 워커(`worker/index.js`) 기본 배너 연결도 보류.
- 검증: `tests/verify_v4812_icons.py --local` **23/23 통과** · 라이브 **25/25 통과** — 아이콘 5종 200·디코드·크기 확인, 확정 마크 리사이즈와 픽셀 diff 0.00, 실행 중 앱 v4.8.12·하단 '시장'→상단 카테고리 탭 클릭 전환·검색 열림, JS 예외 0·콘솔 오류 0, SW 캐시 `ml-v4.8.12` 활성 및 새 아이콘 5종 캐시 저장 확인.
- 스크린샷: `screenshots/v4812-icons.png` · `v4812-icons-local-home.png` · `v4812-icons-live-home.png`

## v4.8.11 🖼️ 시황 리포트 카드 '단 1장 고화질 2단 대시보드' — 카톡 공유용 한 장 정리

![v4.8.11 단 1장 고화질 2단 대시보드(1440×1896)](screenshots/v4811-rpt-card.png)
![v4.8.11 단일 미리보기 모달 — 1440×1896px · 1장 고화질](screenshots/v4811-rpt-modal.png)

### 1) 단 1장 2단 대시보드 (`v483_report.js` `buildCardCanvases`)
- v4.8.10의 3~4장 분할 대신 **단 1장**에 핵심을 좌우 2단으로 깔끔하게 정리 — "이미지 한 장 고화질로는 안 돼? 단톡방 메시지로 공유할 때 더 정리된 느낌이면 좋겠는데" 요청 반영.
- **규격**: 가로 `1440px` · 세로 `1600~1900px`(현재 12.18 국장 오후 **1440×1896**, 장전 1440×1760, 오전 1440×1896, 미장 마감 1440×1862) · 절대 `2048px` 초과 금지. 본문 폰트 21~26px(핵심 수치 22~50px).
- **헤더**: `📰 마켓라이브 시황 리포트` · 큰 제목 · 날짜·발행 구분 / 우측 타임 뱃지(`⚡ 국장 오후`) + `기준 13:30 KST`.
- **핵심 지표 바**: 4열×2행 컴팩트 카드 8개(코스피·코스피200선물·나스닥100선물·S&P500선물·필라델피아 반도체·마이크론·마이크론 프리마켓·엔비디아 등) + 등락 색.
- **본문 2단**(좌우 각 `656px` · 간격 `32px`):
  - 좌: ① `📌 한눈에 보기` 요약 불릿 ② `📈 국내 증시 & 수급`(코스피·코스닥·선물 리스트 + **투자자별 수급 4열 표** 외국인/기관/개인) ③ `🌙 간밤 미 증시 & 선물`(다우·S&P500·나스닥·필라반도체 + 나스닥100·S&P500 선물)
  - 우: ① `💾 반도체 & 시간외 시장`(**시간외 3열 표** 종목/정규장/프리마켓 + 국내 반도체 대형주 삼성전자·SK하이닉스, AI 리포트는 지표에서 자동 복원) ② `💱 환율 · 금리 · 원자재 · 코인`(원/달러·미 10년물·달러인덱스·WTI·비트코인·김치프리미엄) ③ `📅 주요 일정 & 헤드라인 TOP 3`(오늘/내일 일정 최대 3건 + 헤드라인 최대 3건)
- **하단**: `🎯 한 줄 전략` 골드 테두리 박스 + `실시간 차트·수급 → chartlive.github.io/?nav=report` + 면책 문구.
- 좌우 높이를 `Math.max(leftY, rightY)`로 잡아 전략·푸터를 붙이고, **1,900px을 넘으면 요약(≤8)·시간외(≤6)·일정·헤드라인(≤3) 개수를 단계적으로 자동 축소**(`cfg`)한다. 두 칼럼 끝 높이 차이는 66px(오후 기준).

### 2) 단일 미리보기·공유 (`v483_report.js` `onCard` · `app.js` · `index.html` · `sw.js`)
- 리포트 `📷 카드 이미지 저장/공유` → **단일 고화질 PNG 1장**을 `openCapModal(blob, name, text, cv)`로 열고, 모달 메타에 `1440×1896px · 1장 고화질 · 2307KB` 표시. `📤 공유하기`를 누르면 1장 바로 공유(파일명 `market-live-report-pm-20261218.png`).
- `app.js`의 다중 이미지 배열·`extraCanvases` 지원은 호환용으로 유지(다른 캡처·기존 호출 그대로).
- 버전 범프: `app.js` `v4.8.11` · `index.html` `?v=4.8.11` · `sw.js` `ml-v4.8.11` · `v483_report.js` `4.8.11` · `window.ML_V4811` 별칭.

### 3) 검증
- `tests/verify_v4811_report_single_hd.py --local` **49/49 통과** · 라이브(`https://chartlive.github.io/`) **49/49 통과** — 실제 클릭으로 1장 1440×1896px(≤1900), 글자 겹침 0·잘림 0, 좌우 균형, 모달 메타 `1장 고화질`, 1장 공유·저장, 장전(1760)·오전(1896)·미장 마감(1862) 모두 ≤1900, 단일·다중 캡처 호환, SW 캐시 `ml-v4.8.11` 활성, JS 예외·콘솔 오류 0.
- 산출: `screenshots/v4811-rpt-card.png` · `v4811-rpt-card-pre.png` · `v4811-rpt-card-noon.png` · `v4811-rpt-card-usclose.png` · `v4811-rpt-modal.png` · `v4811-rpt-report.json`.

## v4.8.10 🖼️ 시황 리포트 카드 고화질 분할 공유 — 카톡 강제 축소로 글씨 뭉개짐 해결

![v4.8.10 1/N 요약·전략 카드(1080×1244)](screenshots/v4810-rpt-p1.png)
![v4.8.10 2/N 상세 표·일정 카드(1080×1554)](screenshots/v4810-rpt-p2.png)

### 1) 분할 카드 엔진 (`v483_report.js` `buildCardCanvases`)
- 기존 1장 세로 1080×3,883~4,239px(비율 1:3.6~4) 카드는 카카오톡·안드로이드 공유 시 장변 제한으로 1/3 축소·압축돼 글씨가 뭉개졌다.
- **1/N 요약·전략 카드**: 헤더(`1/N` 뱃지 + 오늘의 타임 뱃지) + 핵심 지표 4×2 + 📌 한눈에 보기 + 🎯 한 줄 전략 + 하단 딥링크 — 1장만 올려도 핵심이 다 보인다.
- **2/N~ 상세 카드**: 섹션 1~4 블록(지수·수급 4열 표·시간외 3열 표·일정·헤드라인)을 **블록 단위**로 끊어 한 장 높이가 1,920px을 넘기 전에 다음 장으로 넘긴다(블록 중간 잘림 없음 · 이어지는 섹션은 `(계속)` 표기). 각 장 상단 미니 헤더(`📰 마켓라이브 시황 리포트 · 2/N`)와 하단 푸터·페이지 번호 유지.
- 가로 1080px 고정 · **장당 세로 1,920px 이하**(최대 2,160px 안전 상한) · 작은 캡션·표 헤더를 19~22px로 키워 가독성 보강.
- 오늘(12.18 국장 오후) 4,239px 리포트 → **4장**(1,244 · 1,554 · 1,816 · 862px) 자동 분할. 장전·오전·미장 마감 리포트는 **3장**으로 분할 확인.

### 2) 다중 미리보기·공유·저장 (`app.js` · `index.html` · `styles.css`)
- `openCapModal(items, name, text)` 다중 배열과 기존 `openCapModal(blob, name, text, cv, extraCanvases)` 4번째 인자 모두 지원 — **기존 단일 캡처(홈·시장·뉴스·차트·기사·AI 카드) 호환 100%**.
- 미리보기 모달: `총 4장 · 1080×1816px 이하 · 고화질 · 5,087KB` 메타 + 모든 장을 **세로 스크롤**로 표시(`1/N` 뱃지 · 장별 `💾 이 장 저장` 버튼).
- **📤 공유하기 (N장)**: `navigator.share({ files: [1..N], text })`로 모든 장을 한 번에 공유. 다중 파일 공유를 지원하지 않는 브라우저는 **1/N 요약 카드 1장 폴백** + 안내 토스트.
- **💾 이미지 저장 (N장)**: 모든 장을 순차 저장(인앱·PWA는 공유 시트로 전체 저장 시도) + 개별 저장·꾹 눌러 저장 안내.
- 버전 범프: `app.js` `v4.8.10` · `index.html` `?v=4.8.10` · `sw.js` `ml-v4.8.10` · `v483_report.js` `4.8.10`.

### 3) 검증
- `tests/verify_v4810_report_hd.py --local` **46/46 통과** · 라이브(`https://chartlive.github.io/`) **46/46 통과** — 실제 클릭으로 분할 카드 1080px·세로 1,920px 이하, 페이지 뱃지, 글자 겹침 0·잘림 0, 다중 모달 메타/스크롤, 전체 공유(N파일), 1장 폴백, 순차·개별 저장, 단일 캡처 호환(홈/뉴스/차트) 확인. SW 캐시 `ml-v4.8.10` 활성 확인.
- 산출: `screenshots/v4810-rpt-p1.png`~`p4.png` · `v4810-rpt-modal.png` · `v4810-rpt-modal-scroll.png` · `v4810-rpt-report.json`.

## v4.8.9 🔥 실시간 핫뉴스 TOP 랭킹 카드 — "TOP10인지 뭔지 설명이 없다" 피드백 반영

![v4.8.9 증시 핫뉴스 TOP 7 — 1위 핫 오렌지·2·3위 시안블루·4위↓ 슬레이트(1050×1955)](screenshots/v489-news.png)
![v4.8.9 해외 증시 핫뉴스 TOP 7 — 🔥 N건 보도·⚡ 속보 배지·한글 번역](screenshots/v489-news-global.png)
![v4.8.9 라이트 테마 — 증시 핫뉴스 TOP 7](screenshots/v489-news-light.png)

### 1) 제목·선별 기준·요약 칩 바 (`app.js` `capNewsImage`)
- **필터별 TOP 제목**: `CAP_NEWS_TOPIC` — `🔥 증시 핫뉴스 TOP 7`(전체) · `🇰🇷 국내 증시 핫뉴스 TOP N` · `🌍 해외 증시 핫뉴스 TOP N` · `🪙 코인 핫뉴스 TOP N` · `⚡ 실시간 속보 TOP N` (N = 실제 담긴 건수, 최대 7건).
- **선별 기준 부제**: `12:45 KST · 전체 164건 중 핵심도·다중 보도 엄선 TOP 7` — 기준 문구(`핵심도·다중 보도 엄선`)를 밝은 파랑으로 강조하고 `TOP N` 은 본문 색으로 마무리.
- **요약 칩 바 1줄**: `📊 시장핵심 위주`(해외/코인/속보 필터는 각 `🌍 해외 위주`·`🪙 코인 위주`·`⚡ 속보 위주`) · `🌐 해외기사 한글번역 N` · `국내 N · 해외 N`(+ 코인 N) · `🔥 다중 보도 N` — 폭이 모자라면 뒤 칩부터 자동 생략·축소.

### 2) 1~3위 시각적 위계 · 이슈 배지
- `capNewsRankLook(i, T)`: **01위** 핫 오렌지 그라데이션 뱃지(30×18) + 1.7px 오렌지 테두리 + 미세 오렌지 틴트 + 제목 14px, **02·03위** 시안블루 뱃지 + 블루 테두리(1.25/1.1px) + 옅은 틴트, **04위 이하** 슬레이트 뱃지 + 기본 테두리.
- 카테고리 칩 옆 **이슈 배지**: `⚡ 속보`(제목 `[속보]`·긴급·breaking 또는 속보 필터) / `🔥 N건 보도`(`MLNewsRank` 클러스터 `size ≥ 2` — 같은 사건 다중 보도 수) — 왜 이 기사가 상위인지 한눈에 보이게.
- 번역 표기 보정 `capNewsKoFix`: `Lutnick→러트닉`·`Nvidia→엔비디아`·`Micron→마이크론`·`Jim Cramer→짐 크레이머`·`Powell→파월`·`Trump→트럼프`·`Fed→연준`·`SK 하이닉스→SK하이닉스`·`칩 주식→반도체주`·`수익이 N배 이상 증가하면서→매출이 N배 이상 늘면서` 등을 동기 치환(속도 영향 없음).

### 3) 여백·비율
- 카드 `PADX 13 · PADY 11 · TOPH 18 · GAP 7 · LH 18.5 · 카드 간 8px · 모서리 13px`, 제목 최대 2줄.
- 7건 기준 **1050×1850~2100px** (모두 2줄일 때 약 2090px, 짧은 제목이 많아도 최소 1850px). 칩 바는 논리 y=112~133, 카드 시작 y=145.
- 버전 범프: `app.js` `v4.8.9` · `index.html` `?v=4.8.9` · `sw.js` `ml-v4.8.9`.

### 4) 검증
- `tests/verify_v489.py --local` **48/48 통과** — 버전·정적 요소, 필터별 제목 4종, 선별 기준 부제/칩, 캔버스 픽셀 세로 스캔으로 **1위 오렌지 1개 → 2·3위 블루 2개 → 4위↓ 슬레이트 4개** 위계 확인, 1050×1850~2100px, 해외 번역 캡처, 라이트 테마, 번역 실패 폴백, JS/콘솔 에러 0.
- 라이브(`chartlive.github.io`) `tests/verify_v489.py --tag v489-live` **48/48 통과** — `v489-live-news.png`(1050×1955) · `v489-live-news-global.png`(1050×2000) · `v489-live-news-light.png`(1050×1955).
- 회귀: `tests/verify_v488.py` **34/34**(로컬·라이브) · `tests/verify_v487.py` **81/81 로컬 · 80/81 라이브**(공용 IP의 외부 업비트 WS 429 콘솔 1건만 제외) — v4.8.8/v4.8.7 테스트의 버전·높이 기대값을 v4.8.9 에 맞게 갱신.
- 산출: `screenshots/v489-news.png`(1050×1955) · `v489-news-global.png`(1050×2000) · `v489-news-light.png`(1050×2000) · `v489-report.json`.

## v4.8.8 🎨 실시간 뉴스 브리핑 카드 개편 · 영문 제목 한글 번역 · 캐시 즉시 갱신 · 저장 보강

![v4.8.8 실시간 뉴스 브리핑 — 카드형 세로 브리핑(1050×1718)](screenshots/v488-news.png)
![v4.8.8 해외 뉴스 — 영문 제목 자동 한글 번역](screenshots/v488-news-global.png)
![v4.8.8 라이트 테마 뉴스 브리핑](screenshots/v488-news-light.png)

### 1) `capNewsImage()` 전면 개편 (`app.js`)
- **카드형 레이아웃**: 가로 구분선 나열을 폐지하고 뉴스마다 **둥근 카드 박스**(`roundRect` · `T.panel` 배경 + `T.line` 테두리 · 카드 간 `10px` · 모서리 12px)로 감쌌습니다.
- **상단 줄**: **번호 뱃지 `01`·`02`…**(파랑 그라데이션) + **카테고리 컬러 칩**(`해외` 청록 · `국내` 파랑 · `코인` 주황 · `속보` 빨강) + 오른쪽 끝 **언론사 · 시각**(`CNBC · 방금`, 최신은 빨간색).
- **본문**: 제목 `13.5px 800` · 줄간격 `19px` · 최대 2줄(초과 시 `…`), 위아래 여백 `padY 12px` 로 글자가 절대 테두리에 닿지 않습니다.
- **출력 규격**: `CAP.W 420` · `CAP.S 2.5` = **1050px 폭**, 6~7장이면 **1650~1900px 내외**(7장이 1900px를 넘으면 6장으로 자동 축소, 최소 660 논리px).
- **비금융 잡기사 제외**: `농축산물 TF`·`마라탕·챗GPT 물가`·`녹조·비료·축산분뇨`·`월드컵/FIFA` 같은 일반 사회·스포츠 기사는 `CAP_NEWS_JUNK` 로 감점·배제하고 **증시·거시·금리·반도체·기업·코인 핵심 뉴스**를 우선 선별합니다(`CAP_NEWS_FIN` + `MLNewsRank` 핫뉴스 상위 가점 + 같은 사건 도배 방지).
- **영문 제목 자동 번역**: `newsNeedKoTitle()` 이 한글 없는 영문 제목을 고르면 캡처 시점에 `capNewsTranslate()` 가 워커 `POST /translate` → 클라이언트 폴백(`translateClientFallback`) 순으로 **2초 내외**에 한글로 바꿔 그립니다. 실패·시간 초과 시 원문 그대로 그립니다.
- `capNewsImage` 는 `async` 가 되었고 `doCapture()` 가 `await` 로 받습니다.
- **기사 카드 `artCardImage`**: 요약 마지막 줄과 하단 구분선 여백을 12px → 22px 로 늘려 줄 끝 글자가 선에 붙지 않게 했습니다.

### 2) 서비스워커·버전 즉시 반영 (`sw.js` · `app.js` · `index.html`)
- `sw.js` 버전 `ml-v4.8.8`: `install` 에서 셸을 `cache:'reload'` 로 새로 받고 `skipWaiting()`, `activate` 에서 옛 캐시 삭제 + `clients.claim()` + `SW_ACTIVATED` 알림, `SKIP_WAITING` 메시지 처리.
- 앱 핵심 파일(`index.html`·`app.js`·`styles.css`·`v480_widgets.js`·`v483_report.js`·`v486_news_rank.js`·`data/calendar.json` 등)은 **Network-First + `cache:'no-cache'` 재검증**, 네트워크 실패 시에만 캐시 폴백.
- `app.js` 서비스워커 등록을 `{ updateViaCache: 'none' }` + `reg.update()`(로드·포그라운드 복귀 시)로 바꾸고, **`controllerchange` 가 오면 이전 컨트롤러가 있던 경우에만 1회 자동 새로고침**(`sessionStorage` 15초 가드로 무한 루프 방지).
- 버전 범프: `app.js` `v4.8.8` · `index.html` `?v=4.8.8` · `sw.js` `ml-v4.8.8`.

### 3) 이미지 저장 보강 (`capSave` — 제보 `[#91820] 저장눌러도 저장안되네`)
- `openCapModal()` 이 **`CAP.dataUrl`(`cv.toDataURL('image/png')`)** 을 함께 보관하고 `#capImg.src` 에 dataURL 을 연결해, 모바일에서 **이미지를 꾹 눌러 바로 사진첩 저장**이 가능합니다. `CAP.url`(blob)은 기존대로 유지.
- `capSave()`: 카톡·네이버·인스타·FB·웹뷰 UA 또는 PWA standalone 이면 `navigator.canShare({files})` 공유 시트를 먼저 열고, 일반 브라우저는 `<a download>` 로 저장 시도 후 **“안 되면 위 이미지를 꾹 눌러 저장해 주세요”** 토스트·안내 문구를 함께 보여줍니다.
- `v480_widgets.js` 캡처 모달에 길게 눌러 저장 안내(`.w480-cap-hint`) 추가, `v483_report.js` 캡처 폴백도 blob 대신 dataURL 사용.

### 4) 검증
- `tests/verify_v488.py --local` **34/34 통과** · 라이브(`chartlive.github.io`) **34/34 통과** (버전·SW 전략·뉴스 선별/카드·영문 번역·폴백·`CAP.dataUrl`·`#capSave` 클릭 콘솔 에러 0, 검수 환경 공용 IP의 외부 업비트 WS 429만 제외).
- `tests/verify_v487.py --local` **81/81 통과** · 라이브 **80/81** (외부 업비트 WS 429 1건만 실패, 기존과 동일 — 8종 캡처 1050px 세로 비율 유지).
- 라이브 서비스워커: `ready`·`controller` 활성, 캐시는 `ml-v4.8.8` 하나만 남음, 재방문 후에도 `v4.8.8`.
- 라이브 캡처: `screenshots/v488-live-news.png`(1050×1718) · `screenshots/v488-live-news-global.png`(1050×1765, 영문→한글 번역).

## v4.8.7 📱 캡처 이미지 세로모드 리디자인 — 모든 공유 캡처가 슬림한 세로 카드

![v4.8.7 상세 차트 캡처 — 1050×1645 세로 카드 + 시세 요약 2×2](screenshots/v487-chart.png)
![v4.8.7 홈 캡처 — 1050×~1880 세로 카드](screenshots/v487-home.png)
![v4.8.7 시장 캡처 — 1열 컴팩트 카드 리스트](screenshots/v487-market.png)
![v4.8.7 반도체 캡처 — 주요 반도체 + D램·낸드 현물가](screenshots/v487-semi.png)
![v4.8.7 캘린더 캡처 — 2줄 일정표](screenshots/v487-cal.png)
![v4.8.7 뉴스 캡처 — 줄 수 자동 행 높이](screenshots/v487-news.png)
![v4.8.7 기사 카드 — 420 논리폭 세로 카드](screenshots/v487-article.png)

### 1) 표준 규격 (`app.js` `CAP`)
| 항목 | 이전(v4.8.6) | v4.8.7 |
|---|---|---|
| 논리 폭 `CAP.W` | 540 | **420** |
| 출력 배율 `CAP.S` | 2배 = 1080px | **2.5배 = 1050px** |
| 여백 `CAP.pad` | 22 | **20** |
| 최소 세로 비율 | 없음(정사각형·가로형) | **`H ≥ W×1.25` (`CAP_MIN_H` 525 → 1312.5px)** |

- 모든 화면별 캡처(홈·시장·반도체·캘린더·뉴스·기사 카드·상세 차트·AI 리포트)가 420px 논리 폭에서 다시 그려져 출력 폭 **1050px**, 세로 비율 **1.25~1.96**(AI 리포트 제외)의 세로 카드가 됩니다.
- `capWatermark` 는 좌우 문구 폭 합이 남는 자리를 넘으면 두 글씨를 함께 줄여 **`마켓라이브 · 실시간 증시` 와 `🌐 https://chartlive.github.io` 가 절대 겹치지 않습니다**(언어별 긴 문구 포함).
- `capShell` 제목·부제도 폭에 맞춰 자동 축소됩니다.

### 2) 함수별 세로 레이아웃
- **상세 차트 `capChartImage`**: 차트 높이 **320px(보조지표 없음) / 340px(있음)**, 차트 좌우 6px 안쪽 여백으로 X축 날짜 라벨이 둥근 모서리에 잘리지 않음. 차트 아래 **시세 요약 2×2 카드(시가·고가·저가·전일종가)** 추가 → `1050×1645` / `1050×1695`.
- **시장 `capMarketImage`**: 2열 그리드 → **1열 컴팩트 카드 리스트(최대 10개, 초과 시 `상위 10종목 · 전체 N종목`)**. 순위·종목명·미니 스파크라인·현재가·등락률이 카드 한 장에.
- **반도체 `capSemiImage`**: 주요 반도체 6종 카드 + D램·낸드 현물가 **최대 10줄(2줄형: 품목명+가격 / 등락률+고·저)**. D램·낸드 기준일을 각각 한 줄에 표시.
- **홈 `capHomeImage`**: 2열 보드(셀 186×54) — 긴 종목명은 괄호 표기를 줄여 온전히 표시. `capTrendBlock` 3열(개인/외국인/기관)은 라벨 폭을 뺀 만큼 수치를 자동 축소해 겹침 0.
- **캘린더 `capCalImage`**: 한 행을 **2줄(윗줄 시각·통화·★·지표 / 아랫줄 이전·예상·실제)** 로 바꿔 420px에서도 지표명이 넉넉히 들어감.
- **뉴스 `capNewsImage`**: 제목 줄 수를 먼저 재서 **1줄 행 38px · 2줄 행 54px** 로 행 높이 자동 — 420px에서 제목이 두 줄로 접혀도 줄이 겹치지 않음.
- **기사 카드 `artCardImage`**: 420px 논리 폭 · 제목 4줄/요약 6줄 초과 시 `…` · 대표 이미지가 없는 기사는 같은 비율의 **브랜드 커버**로 세로 균형 유지.
- **AI 리포트 `capAiImage`**: 점수 영역의 현재가·등락과 오른쪽 타임스탬프가 겹치지 않게 폭 자동 축소.
- 짧은 목록(관심종목 2개 등)도 `CAP_MIN_H` 로 최소 4:5 세로 카드를 보장하고 하단 링크를 맨 아래에 붙입니다.

### 3) 미리보기 모달 (`styles.css`)
- `.cap-prev img` `max-height: 46vh → 60vh` · `width:auto; max-width:100%` 로 세로 캡처를 크게 표시.
- `#capModal` 에 `max-height: calc(100dvh - 16px); overflow-y:auto` 와 상단(sticky) 제목·하단(sticky) 버튼을 적용해 **390×667 같은 작은 화면에서도 공유하기·복사·저장 버튼이 화면 밖으로 밀리지 않음**.

### 4) 검증 `tests/verify_v487.py` (81/81)
```
LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v487.py --local
```
- 390×844 실클릭: 홈 / 시장 / 반도체 / 캘린더 / 뉴스 / 기사 카드 / 상세 차트 / AI 리포트 — 8종 모두 **1050px 폭 · H/W ≥ 1.25**. 홈 1.79(1883px), 시장 1.71(1793px), 반도체 1.96(2058px), 캘린더 1.59(1665px), 뉴스·기사 카드 1.25(1313px), 차트 1.57(1645px), AI 3.63.
- 미리보기 60vh(506px@844, 400px@667) · 버튼 3종 화면 안·클릭 가능(hit-test) · 관심종목 2개 최소 높이(1313px) · JS/콘솔 오류 0.
- 실제 생성 PNG 는 `screenshots/v487-*.png` 로 저장(위 미리보기 그대로).


## v4.8.6 🔥 섹터별 핫뉴스 랭킹 — `지금 핫한 뉴스 TOP 10` (AI 뉴런 0)

![v4.8.6 뉴스 탭 상단 — 섹터 칩 7개·1~3위 메달·관련 보도 N건 배지](screenshots/v486-news-rank-top.png)
![v4.8.6 🔋 2차전지·자동차 섹터](screenshots/v486-sec-batt.png)

### 1) 왜 필요한가
- 최신순 목록만으로는 *지금 시장에서 제일 큰 이슈*가 한눈에 안 들어온다. 사이트 내 방문자가 적은 테스트 단계에서도 **외부 뉴스 피드 자체로 1~10위가 항상 꽉 차게** 만들었다.
- **AI(Workers AI·뉴런) 호출 0%** — 전부 규칙 기반이라 무료 한도와 무관하다.

### 2) 화면 — 뉴스 탭 맨 위 `🔥 지금 핫한 뉴스 TOP 10` (`v486_news_rank.js` / `v486_news_rank.css`)
- **섹터 칩 7개**: `전체 / 💾 반도체·AI / 🔋 2차전지·자동차 / 🧬 바이오·제약 / 🏦 금융·거시 / 🇺🇸 미장 / 🪙 코인·크립토` — 390px 에서 두 줄로 감싸 모두 보인다. 선택은 기억된다.
- **1~3위 메달**(금·은·동) + `관련 보도 N건` 배지 + 섹터 라벨(전체 탭에서만) + 언론사 + 경과 시간(`12분 전`).
- **접기/펼치기** — 헤더에서 접으면 한 줄만 남고 상태는 `localStorage` 에 기억된다.
- 기사를 누르면 **기존 기사 상세 모달(`#artModal`)** 이 그대로 열린다 — 본문·단축 링크 공유·한글 번역·기사 카드 공유 모두 기존 기능 그대로.
- 기존 `⚡ 속보 / 전체 / 검색` 목록과 상태줄은 보드 아래에 그대로 유지(회귀 44/44 통과).

### 3) 화제도 점수 (AI 0 소모)
| 요소 | 점수 |
|---|---|
| 다중 보도(같은 이슈 클러스터 크기) | `(기사 수-1) × 20` · 최대 100 |
| 속보·임팩트 키워드(`[속보]`·`[단독]`·`특징주`·급등/급락·수주·M&A·FDA·FOMC…) | 합산 · 최대 45 |
| 최신성 감쇠 | `42 × e^(-경과/10h)` (하루 지나면 1/10) |
| 매체 다양성(클러스터 내 언론사 수) | `(매체 수-1) × 5` · 최대 24 |
| 사이트 내 반응(열람·공유, 경량 `localStorage`) | 클릭 4점·공유 10점 · 최대 40 |

### 4) 이슈 클러스터링(도배 방지)
- 제목을 토큰화(한글 조사·영어 복수/과거형 꼬리 제거, 불용어 제거)해 **Jaccard 유사도**로 같은 사건을 1건으로 묶고, 묶인 기사 수를 `관련 보도 N건` 으로 표시한다.
- **주체(회사·자산)가 다르면 합치지 않는다** — `삼성전자 HBM4` 기사와 `SK하이닉스 HBM4` 기사는 다른 사건. 같은 주체 + 핵심어 2개 이상이면 `[속보]`와 `(종합)`처럼 표현만 다른 기사도 한 건으로 묶는다.
- **코스피·나스닥 시황 기사**는 같은 지수끼리 그날 한 사건으로 묶어 대표 1건 + `관련 보도 N건` 으로 보여준다.
- 랭킹 후보에서 **인사·부고·칼럼·기자수첩·기자 행간/논설·포럼·행사·기부·모집·홍보성 기사는 제외**하고, 섹터가 분명하거나 속보급 신호가 있는 기사만 올린다(개인 재테크 상담 칼럼 같은 것도 자동 제외).

### 5) 데이터 소스 (모두 무료·외부 공개)
- **RSS**: 뉴시스 경제·산업·**IT·바이오** + CNBC 경제·증시·아시아·**기술**·**제약**·**헬스사이언스**·투자 + MarketWatch Top·MarketPulse + 블록미디어·AMBCrypto·Bitcoin.com.
- **네이버 금융 종목 뉴스**(`m.stock.naver.com/api/news/stock/{코드}` · 워커 프록시 경유) — 삼성전자·SK하이닉스·LG에너지솔루션·삼성SDI·포스코퓨처엠·에코프로·현대차·기아·삼성바이오로직스·셀트리온·KB금융·신한지주·하나금융지주 **13종목**. RSS 만으로 모자란 국내 2차전지·바이오·금융 섹터를 채우고, **여러 언론사가 같은 이슈를 다룬 기사**가 함께 와서 클러스터링이 실제로 동작한다. 5분 캐시(`localStorage`) + 12초 타임아웃, 실패해도 RSS 만으로 보드를 채운다.
- 섹터 기사가 10건이 안 되면 **그 섹터 키워드가 걸린 기사로 빈자리를 채워** 어떤 날에도 1~10위가 빈채로 남지 않는다.
- 랭킹은 목록(최근 48시간 200건)보다 **넓은 풀(최대 400건)** 에서 고른다(`NEWS.pool`).

### 6) 검증 `tests/verify_v486.py` (44/44)
```
LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v486.py --local
```
- 390×844 실클릭: 보드 위치(뉴스 헤더 바로 아래)·칩 7개·1~10위·메달·관련 보도 배지·제목 중복 0·**6개 섹터 모두 10위**·클릭 시 모달 본문 로드·접기 상태 유지·가로 넘침 0px·기존 속보 필터 회귀·JS 오류 0.
- 엔진 단위: 6섹터 분류 정확도·같은 사건 클러스터링·다른 주체 비병합·400건 랭킹 계산 `<250ms`(실측 10ms).



![v4.8.5 리포트 모달 — 최신·국장장전·국장오전·국장오후·국장마감·미장장전·미장전반·미장후반·미장마감](screenshots/v485-report-modal.png)

### 1) 워커 v1.8.5 — 8타임 체제 (`worker/index.js`)
- **타임 정의**: `RPT_TYPES` — 국장 `pre`(평일 08:25) · `noon`(11:30) · `pm`(13:30) · `close`(15:40) / 미장 `uspre`(뉴욕 08:30) · `us1`(11:30) · `us2`(14:00) · `usclose`(16:15). 미장은 **뉴욕 현지 시계(`Intl` + `America/New_York`)**로 판별해 서머타임(한국 22:30→21:30 등)이 자동 대응된다.
- **크론 1개**: `*/5 * * * *` 하나만 등록(`deploy.py`). 워커가 매 실행마다 KST·뉴욕 시각을 읽어 발행 시각 ±4분 창에 든 타임만 생성하고, 같은 날짜·타입이 KV 에 이미 있으면 건너뛴다 — 무료 플랜 크론 개수 제한을 피한다. 미장 리포트의 `date` 는 **미국 거래일(뉴욕 날짜)**.
- **API**: `GET /report/daily?type=latest|pre|noon|pm|close|uspre|us1|us2|usclose|urgent&date=&refresh=&dry=` · `GET /report/list`(8타임 정의+발행 이력) · `GET /report/live`(상단 지표 실시간 스냅샷, 20초 메모 캐시).
- **섹션·지표 타임별 분기**: 미장 타임은 `미장 마감 한눈에 보기 / 빅테크·반도체 마감 체크 / 금리·달러·원자재 마감 / 애프터마켓 & 오늘 국장 영향` 처럼 제목·지표 순서가 바뀐다(지표 31종: 4대 지수·나스닥100·SOX·VIX·NQ/ES 선물·빅테크 10종·시간외·미10년물·달러인덱스·원달러·WTI·BTC·삼성전자·SK하이닉스).
- **수집 확장**: CNBC 심볼에 `AMZN·META·GOOGL·AMD·.NDX` 추가, usclose·pre 는 코스피200 야간선물(CM) 마감도 함께 담는다.
- **AI 비용**: 리포트 생성은 모델 2개(scout → mistral-small)만 시도하고 `max_tokens 2800` — 무료 뉴런 하루 10,000 안에서 8타임을 돌리기 위한 상한. 무료 뉴런 소진(4006) 응답이 오면 즉시 결정형 리포트로 넘어간다.

### 2) 프론트 v4.8.5 — `v483_report.js` / `v483_report.css`
- **8타임 전환 바**: `[최신 | 🌅 국장장전 | ☀️ 국장오전 | ⚡ 국장오후 | 🌇 국장마감 | 🌙 미장장전 | 🇺🇸 미장전반 | 🔥 미장후반 | 🏁 미장마감]` 가로 스크롤 + 최근 발행 칩(날짜·타임).
- **상단 지표 실시간 연동**: 최신 타임을 볼 때 `/report/live` 로 지표 8칸을 현재 수치로 덮어쓰고 `● 실시간 HH:MM 기준 상단 지표 · 본문은 HH:MM 발행 시점 분석` 배지를 띄운다. 지난 타임(날짜 지정)은 발행 시점 수치 그대로.
- **배너·카드·복사**: 배너 배지가 8타임 라벨(국장=주황/보라, 미장=파랑)로 바뀌고, 카드 이미지 배지 색도 타임별로 구분. 단톡방 복사 텍스트 머리는 `📰 마켓라이브 미장 마감 리포트 | 2026.12.17 (목)` 형식 + `chartlive.github.io/?nav=report` 링크 유지. 전략 박스 자동 높이(`56 + 줄×34 + 16`) 유지.

### 3) 통신 스키마 (curl 검증 완료)
```
GET /report/daily?latest → { ok, type:'pre', date, resolved:'latest', report:{ v:'1.8.5', typeLabel, market, metrics[31], summary[8], sections[4], strategy, shareText, generatedAt }, recent[] }
GET /report/live         → { ok, asOfKST:'10:36', asOfET, items:[{key,label,value,pctText,dir,sub}] }
GET /report/list         → { ok, types[9], kst, et, recent[] }
```

## v4.8.4 📰 데일리 리포트 전면 보강 — 야간선물·미 선물·시간외·뉴스 요약·카드 전체 문단 · 📊 선물 매매동향 주간/야간 배지

![v4.8.4 리포트 모달 — 야간선물 814.70 +3.82% · 나스닥100 선물 · 마이크론 시간외 -6.84% · 지표 더 보기](screenshots/v484-report-modal.png)
![v4.8.4 풍성해진 4단 문단 본문](screenshots/v484-report-sections.png)
![v4.8.4 카드 이미지 — 섹션의 모든 문단(최대 3)을 1080px 카드에 렌더](screenshots/v484-report-capture.png)

### 1) 워커 v1.8.4 — `rptCollect` · `rptAiGenerate` · `rptSystemPrompt` · `rptDeterministic` (`worker/index.js`)
- **① 아침 선물 = 코스피200 야간선물(KIS CM)**: `rptNightKospiFut()` — 장전(`pre`) 리포트에서 KIS 야간선물 `CM` 시세를 1순위로 조회(`814.70, +3.82%`), 실패 시 야간(`CM`) 60분봉 마지막 봉 + 직전 정규장 종가 기준으로 계산. 전일 정규장 선물 종가(`futDay`)도 함께 담아 비교 서술.
- **② 미국 지수 선물 실시간**: Yahoo `v8/finance/chart` meta — `NQ=F` 나스닥100 선물 · `ES=F` S&P500 선물 · `YM=F` 다우 선물. 지표 칩(`나스닥100 선물`·`S&P500 선물`)과 본문 "현재 시각 …" 문단에 반영.
- **③ 주요주 시간외(애프터/프리마켓)**: CNBC `exthrs=1` 응답의 `ExtendedMktQuote`(`POST_MKT`/`PRE_MKT`, last·change·change_pct) 파싱 — NVDA·MU·AAPL·MSFT·TSLA·TSM·AVGO. 정규장과 시간외를 분리 표기(예: 마이크론 정규장 +7.24% → 애프터마켓 -6.84%), 모달 지표 칩에도 `마이크론 시간외`·`엔비디아 시간외`·`테슬라 시간외` 추가.
- **④ 뉴스 제목 + 요약 14건**: 뉴시스 경제·산업, CNBC Earnings/Tech/World, 블록미디어(`excerpt`), **네이버 금융 뉴스 API**(`m.stock.naver.com/api/news/stock/{KOSPI,KOSDAQ,005930,000660}` — 제목+본문 120자). 키워드(코스피·반도체·마이크론·엔비디아·실적·시간외…) + 최신성 점수로 고르게 선별, 피드별 6.5초 타임아웃(`rptFetch`)으로 한 피드 지연이 전체를 날리지 않게. (구글 뉴스 RSS 는 워커에서 6초+ 지연으로 제외)
- **⑤ AI 리포트 깊이**: `max_tokens 2800`, 각 섹션 2~3문단·문단 2~3문장(원인·배경 → 수치 비교 → 국내 장 영향) 모닝노트 프롬프트. `rptParseJson` 에 잘린 JSON 복구(`rptRepairJson`) 추가, 품질 게이트(섹션당 문단 2개+·150자+, 전체 900자+)로 토막 리포트는 다음 모델/결정형으로 넘김. `dataStr` 20,000자로 확대, `시장상태`가 장중이면 '현재가'로 안내.
- **⑥ 결정형 폴백**도 야간선물·미 선물 실시간·시간외·헤드라인 요약·수급·DRAM·비트코인을 엮어 3~4문단으로 업그레이드.
- **⑦ `shareText`**: 2,800자까지, 각 섹션 마지막 문단까지 포함하되 하단 딥링크(`👉 실시간 차트·수급: https://chartlive.github.io/?nav=report`)는 항상 보존.

### 2) 프론트 `v483_report.js` / `v483_report.css` (`?v=4.8.4`)
- **카드 이미지 1줄 절단 버그 수정**: 측정·렌더 모두 `s.paras.slice(0, 3)` 의 모든 문단을 줄바꿈해 그린다(첫 문단만 그릴 때 1829px → 전체 2555px). `wrapLines` 말줄임표 처리 보강, `pickCardMetrics` 에 미 선물·시간외 지표 우선순위 반영.
- **모달**: 첫 화면 지표 12칩 + `지표 더 보기 (20)` 토글, 헤드라인 8건에 요약문(`desc`) 표시(`-webkit-line-clamp:3`), 섹션 모든 문단 렌더.
- `index.html ?v=4.8.4`, `sw.js ml-v4.8.4`, `app.js VERSION v4.8.4`, `window.ML_V484` 별칭 추가.

### 3) 📊 코스피200 선물 매매동향 — 주간/야간 구분 · 기준 시각 (`app.js` · `styles.css` · `i18n-data.js`)
- `futSessionNow()` — 평일 **08:45~15:45 `☀️ 주간장 · ● 실시간`** 배지 + `12.18 09:36 기준` 시각 / 평일 **18:00~06:00 `🌙 야간장 (주간 마감 기준)`** 배지 + 안내문 `"야간선물은 실시간 투자자별 매매동향이 제공되지 않아 직전 주간 정규장 마감 수치예요."` / 그 외 **`주간장 마감`** 배지 + 날짜.
- 홈 매매동향 카드(`trMarketHtml` 코드 `FUT`) · 상단 `#hTrendBadge` · 선물 상세시트 `futTrendHtml` 모두 같은 규칙. 코스피·코스닥은 장중 `● 실시간 (HH:MM 기준)` + `12.18 09:36 기준`.
- 홈 매매동향 카드 클릭 시 상세 시트가 열리지 않던 `openItemById`(미정의) → `openSheet` 수정. 새 문구 4개국어 등록.

### 4) 검증 — `tests/verify_v484.py` (390×844 라이브 실클릭, **49/49 통과**)
- 버전·배너·API(`v 1.8.4`, KV 캐시 21ms): 야간선물 `814.70 +3.82%`(KIS CM `A01703`) · 미 선물 3종 · 시간외 6종(마이크론 +7.24% → -6.84%) · 헤드라인 14건(요약 13건) · 섹션 3/3/3/4문단 525/495/299/589자 · shareText 2,571자.
- 모달 실제 클릭: 지표 12→『지표 더 보기』20→접기, 4단 섹션 모든 문단 렌더, 헤드라인 8건 요약문, 복사 텍스트(2,571자·마지막 문단·딥링크), 카드 1080×2555px 2.1MB(첫 문단만일 때 1691px → 전체 2555px), 링크 공유, 탭 전환, `?nav=report` 딥링크, JS 오류 0.
- FUT 매매동향: 주간장 `☀️ 주간장 · ● 실시간` + `12.18 09:36 기준`(홈 카드·상단 배지·상세 시트), 22:30 야간 모의 `🌙 야간장 (주간 마감 기준)` + 안내문, 주말/장외 `주간장 마감`, 코스피·코스닥 `실시간 (09:36 기준)`.

## v4.8.3 📰 마켓라이브 데일리 시황 리포트(장전·장마감) · ⚡ 속보 필터 · 📲 카톡 인앱 설치 안내

![v4.8.3 홈 — 데일리 리포트 배너(AI 증시 비서 위)](screenshots/v483-home-banner.png)
![v4.8.3 리포트 모달 — 장전/장마감 탭·지표 그리드·4단 섹션·액션 3종](screenshots/v483-report-modal.png)
![v4.8.3 카드 이미지 저장/공유 — 1080px 다크 네이비 카드](screenshots/v483-report-capture.png)

### 1) 워커 v1.8.0 — `GET /report/daily` + Cron (`worker/index.js` · `worker/deploy.py`)
- `GET /report/daily?type=pre|close|auto&date=YYYY-MM-DD&refresh=1` — KST 평일 `08:25~15:39` auto=**pre(장전)**, `15:40~23:59` auto=**close(장마감)**, `00:00~08:24`·주말은 최근 생성 리포트.
- **KIS_KV 캐시**: `daily_report:{YYYY-MM-DD}:{type}`(TTL 14일) · `daily_report:latest:{type}` · `daily_report:recent`(최근 7건). 있으면 AI 재호출 없이 즉시(실측 2ms) 반환, 동시 요청은 singleflight(메모리 + KV 소프트 락)로 1회만 생성.
- **실시간 수집**: CNBC(다우·S&P500·나스닥·필라델피아 반도체·VIX·엔비디아·마이크론·애플·TSMC·브로드컴·원/달러·미10년물·WTI·달러인덱스) · 네이버(코스피·코스닥·삼성전자·SK하이닉스) · KIS(코스피200 선물·투자자 수급) · 업비트+KIS환율+Yahoo(비트코인/김프) · DRAMeXchange 현물가 · 인베스팅 캘린더 · 뉴시스/CNBC/블록미디어 헤드라인.
- **Workers AI**(mistral-small-3.1-24b 우선 → llama-3.3-70b 폴백, 무료): 프롬프트에 "제공된 실제 수치·헤드라인만 인용, 없는 숫자·컨퍼런스콜·발언 지어내기 금지" 강제. **숫자 전수 감사**(AI 문단의 모든 숫자가 DATA 에 있는지 검사) 탈락·AI 실패 시에도 수집 수치로 **결정형 4단 리포트**를 반드시 반환하고, AI 문단이 빠뜨린 핵심 항목(수급·DRAM·김프·일정)은 결정형 문단으로 보강.
- 응답에 단톡방 복사용 **`shareText`**(번호 매긴 4단 본문 + `👉 실시간 차트·수급: https://chartlive.github.io/?nav=report`) 포함.
- **Cron Triggers**: `25 23 * * SUN-THU`(KST 평일 08:25 장전) · `40 6 * * 1-5`(KST 평일 15:40 장마감) — `deploy.py` 가 `PUT …/workers/scripts/chartlive-proxy/schedules` 로 등록(KV·AI 바인딩, secret_text 유지). 실패해도 온디맨드 생성이 안전망.
- 발행 시각 전에 장마감 탭을 열면 새로 만들지 않고 저장된 최근 장마감 리포트 또는 "15:40 자동 발행" 안내를 돌려준다.

### 2) 프론트 `v483_report.js` / `v483_report.css` (신규 파일)
- **홈 배너**: `#v480HomeTopSlot` 맨 앞(AI 증시 비서 위) — `📰 마켓라이브 데일리 리포트` + `장전/장마감` 배지 + 날짜 + 한 줄 요약 + 발행시각. 누르면 `#reportModal`.
- **리포트 모달**: `[🌅 장전 | 🌆 장마감]` 탭, 날짜 칩(최신·최근 7건), 상단 지표 그리드(코스피·코스닥·코스피200선물·미 4대 지수·엔비디아·마이크론·원/달러·미10년물·WTI·비트코인·삼성전자·SK하이닉스), `📌 한눈에 보기` 요약, 4단 섹션 카드, `🎯 한 줄 전략`, 헤드라인, 출처·시각.
- **하단 액션 3종**: ① `📋 단톡방 텍스트 복사`(shareText) ② `📷 카드 이미지 저장/공유`(1080px 다크 네이비 세로 자동 캔버스 → 기존 `#capModal` 공유창) ③ `🔗 링크 공유`(`https://chartlive.github.io/?nav=report`). 딥링크로 열면 홈 위에 리포트 모달 자동 오픈, 뒤로가기로 닫힘.
- `index.html` 캐시 태그 `?v=4.8.3`, `sw.js` `ml-v4.8.3`(+ v483 파일 셸 등록), `app.js` `VERSION v4.8.3` + 딥링크·뒤로가기 훅만 최소 추가.

### 3) ⚡ 속보 필터 (`app.js` · `i18n-data.js`)
- `newsIsBreaking(it)` 도입 — `[인사]·[부고]·[동정]·[포토]·[화보]·[칼럼]·[사설]·[기고]`·인터뷰·기부·봉사·캠페인·공모·전시·할인·이벤트·모집·수상·체결식·업무협약 등은 제외, `[속보]·[단독]·[특징주]·긴급·BREAKING·ALERT` 또는 시장 핵심 키워드(금리·FOMC·CPI·관세·사이드카·급등·급락·실적·공시·합병·ETF·환율·유가·반도체·엔비디아·삼성전자·SK하이닉스·마이크론·비트코인·Fed·Trump·Tariff·SEC 등)만 통과.
- 시간창은 최근 6시간(부족 시 12시간). `newsByCat('brk')` 와 홈 `⚡ 실시간 속보` Top3 가 같은 필터를 쓴다. 안내문 "⚡속보 = 최근 핵심 속보·시장 주요 뉴스 · NEW = 최근 30분 기사."(4개국어).

### 4) 📲 카카오톡 인앱 설치 안내 (`app.js` · `i18n-data.js`)
- 카톡 인앱(안드로이드)에서 `앱 설치` → **`🚀 크롬 브라우저로 바로 열기`**(`intent://chartlive.github.io/#Intent;scheme=https;package=com.android.chrome;end`) + 실제 화면 순서대로 4단계: **오른쪽 아래 ⋮ → 다른 브라우저로 열기 → 파란색 앱 설치 → '앱 검사 중…' 뒤 설치 완료**.
- 안드로이드 크롬/삼성 인터넷 · 아이폰 사파리 단계 안내, `beforeinstallprompt` 수락 직후 토스트 "앱 검사가 잠시 진행된 뒤 설치가 완료돼요! 바탕화면이나 앱 목록에서 확인해 보세요."(4개국어).

### 5) 🔗 기사 공유 단축 링크 + 브랜드 노출 (워커 v1.8.1 · `app.js`)
- `POST /s {url,title,img,src}` → 6자리 코드(base36 결정적 해시, 같은 URL 은 같은 코드 재사용) · `KIS_KV` `short:{code}` 30일 보관 → `https://chartlive-proxy.chartlive.workers.dev/s/<6자리>`(쿼리 `?u=%EA%B5%AD…` 제거). 허용 Origin 외 403.
- `GET /s/<code>` — 봇(카카오톡 스크랩 등)에게는 KV 에 저장한 제목·이미지로 즉시 200 OG HTML, 사람에게는 302 `?nav=news&article=`. 기존 `GET /s?u=` 하위호환 유지.
- 기사 모달이 열리면 `artWarmShort()` 가 백그라운드로 단축 URL 을 미리 받아 `ART.cur.shortUrl` 에 두고, 공유 버튼 클릭 즉시 `navigator.share` 호출(제스처 타이밍 유지). 공유 문구는 v4.8.24부터 `📰 제목` / `/s/<6자리>` 2줄(이전에는 그 사이에 `📊 마켓라이브에서 실시간 차트·시황 보기` 안내 줄이 있었다).
- OG 메타: `og:site_name="마켓라이브 · 실시간 증시"`, `og:description` 앞에 `📊 마켓라이브(chartlive.github.io) · ` 접두사 — 카톡 미리보기 하단에 사이트 이름이 보이게.

### 6) 검증 — `tests/verify_v483.py` (390×844 라이브 실클릭, **71/71 통과**)
- 홈 배너 노출·배치, 배너 클릭 → 모달(지표 15·4단 섹션·요약 8·전략), 장전↔장마감 탭 전환, 텍스트 복사 내용 검증, 카드 1080×1422 캡처 → `#capModal`(1.4MB), 링크 공유 payload, ✕/뒤로가기 닫힘, `?nav=report` 딥링크 자동 오픈, ⚡속보 필터(샘플 8종·실기사 전수 통과·시간창), 기사 단축 링크(POST /s→/s/<6자리>·봇 OG·사람 302·브랜드 OG·evil Origin 403·공유 3줄 문구), AI 비서·헤더 캡처·뒤로가기 가드 회귀, 카톡 UA 설치 안내(intent·4단계)·설치 수락 토스트.
- 실측: `/report/daily?type=auto` 캐시 히트 29~87ms · 오늘(2026-12-18) 장전 리포트 `source: ai`(mistral-small-3.1-24b, 숫자 감사 통과, 지표 15·섹션 4·요약 8) · 카드 1080×1422px 1.4MB · 단축 코드 재발급 `reused:true`.

## v4.8.1 🧹 하단 기사 토스트 제거 · ↑ 맨 위로 버튼 · ↩️ 뒤로가기 2회 가드 · 📊 매매동향 날짜 경계 · 💬 AI 비서 확장 (2026-12-18)

![v4.8.1 맨 위로 버튼 — 하단 탭바 바로 위 오른쪽](screenshots/v481-scroll-top.png)
![v4.8.1 홈 증시동향 — 날짜 칸 교차 배경띠·경계선·10칸 라벨](screenshots/v481-trend-home-day-sec.png)
![v4.8.1 삼성전자 매동 막대 — 날짜 경계·라벨 10칸](screenshots/v481-trend-stock-bar-sec.png)
![v4.8.1 삼성전자 매동 누적 — 날짜 지점마다 구분선·라벨](screenshots/v481-trend-stock-cum-sec.png)
![v4.8.1 AI 비서 — 급등 TOP 5 클릭 답변](screenshots/v481-ai-ranking.png)
![v4.8.1 AI 비서 — 도움말](screenshots/v481-ai-help.png)

### 1) 🧹 스크롤·사용 중 하단 기사 토스트 제거 (`v480_widgets.js`)

- 자동 백그라운드 알림(거시 속보·경제지표 5분 전·장마감 브리핑·목표가·사이드카)은 `notify()` → **시스템 알림(`showNotification`/`Notification`)으로만** 보내고 앱 하단 토스트를 띄우지 않는다
- 앱 안 토스트는 사용자가 직접 누른 테스트 버튼(`inApp: true`)·투표/의견·계산기 저장·알림 설정 저장 같은 **직접 동작**에만 뜬다
- 토스트 이중 호출 정리 — `CTX.toast`(앱 `#toast`)가 있으면 그것만, 없을 때만 `.w480-toasts` 모듈 토스트를 쓴다

### 2) ↑ 맨 위로 버튼 (`index.html` · `styles.css` · `app.js`)

- 하단 탭바(`.tabbar`) 바로 위 오른쪽 구석 `position: fixed; right: 14px; bottom: calc(var(--nav-h) + 12px + env(safe-area-inset-bottom)); z-index: 48` — 40×40 원형 반투명(다크/라이트 대응) `#scrollTopBtn`
- `window.scrollY > 240` 일 때만 표시(맨 위·탭 전환 직후 숨김), 클릭 시 `scrollTo({top:0, behavior:'smooth'})`. 모달·시트(위젯 모달 포함)가 열려 있으면 숨긴다

### 3) ↩️ 뒤로가기 2회 가드 수정 (`bindBackGuard`)

- 부팅 시(제스처 없음) `pushState` 를 하지 않는다 — 크로미움 History Manipulation Intervention 이 제스처 없는 항목을 '건너뛸 항목'으로 표시해 첫 뒤로가기에 바로 종료되던 문제
- 첫 **신뢰된 사용자 제스처**(`e.isTrusted` pointerdown·touchstart·click·keydown)에서 `history.pushState({ml:1}, '', '#app')` 를 실제로 1회 만든다
- `popstate`: 오버레이가 있으면 `closeTopOverlay()`(위젯 모달 포함)로 닫고 `setTimeout(...,0)` 뒤 `backGuardArm(true)` 로 재장착. 첫 뒤로가기는 안내 토스트 후 2초 뒤 재장착, 2초 안 두 번째 뒤로가기는 그대로 이탈

### 4) 📊 투자자 매매동향 차트 — 날짜 경계·라벨 (`trDrawBars` · `trDrawCum`)

- 날짜 칸마다 **교차 배경띠**(다크 `rgba(148,163,184,.09)` / 라이트 `rgba(15,23,42,.05)`)와 **선명한 세로 경계선**(`P.sep`, 대비 ≈ 53~58)
- 막대 그룹 전체 폭을 칸의 **68% 이하**(최대 54px)로 줄여 이웃 날짜 막대가 붙지 않게 함
- X축 라벨을 12칸 이하에서 **모든 칸에 표시** — 첫 칸·월이 바뀌는 칸은 `12/04`, 같은 달은 `05`·`08` 식으로 짧게 적고 칸 폭에 맞춰 글자 크기를 줄여 390px 에서 겹침 0. 누적 추세에도 날짜 지점마다 옅은 세로 구분선과 라벨을 동일하게 적용

### 5) 💬 AI 증시 비서 명령 확장 (`v480_widgets.js`)

- 추천 칩 4개 → **12개**(가로 스크롤 한 줄): 급등 TOP 5 · 거래대금 TOP 5 · 미증시·나스닥 · 비트코인·김프 · 환율 · D램 현물가 · 코스닥·선물 수급 · 오늘 주요 속보
- 명령 추가: 급등/거래대금/상한가(`/ranking/kr`), 코스닥·코스피200 선물 수급(`/kis/trend/market`), 미증시(다우·S&P500·나스닥·필반·VIX), 환율(원/달러·100엔·유로·위안·달러인덱스 등 — "달러"·"엔화"·"유로" 키워드), 주요 코인(업비트 BTC·ETH·XRP·SOL·DOGE), D램·낸드 현물가(`/dram/spot`), 오늘 주요 속보(`ctx.news`), **도움말** — 4개국어 라벨·명령어 모두 지원, 한도 0

### 6) 검증

- `tests/verify_v480.py`(v4.8.1 기대값으로 갱신) **50/50 통과**, `tests/verify_v481.py` **57/57 통과** (로컬·라이브 390×844 실클릭)

## v4.8.0 🔔 알림 5종 · 💬 AI 증시 비서 · 🗳️ 1일 1투표 · 🧮 물타기 계산기 · ⏱️ 60초 단타 · 🇰🇷 영어 뉴스 한글 번역 (2026-12-18)

![v4.8.0 홈 — 💬 AI 증시 비서(추천칩 4개)](screenshots/v480-home-ai-widget.png)
![v4.8.0 홈 위젯 — 🌊 한강 수온 · 🪙 김프 · 🔥 급등 TOP10 · 🗳️ 1일 1투표](screenshots/v480-home-bottom-widgets.png)
![v4.8.0 영어 기사 → 🇰🇷 한글 번역](screenshots/v480-5b-article-ko.png)
![v4.8.0 번역된 제목·요약으로 만든 기사 카드(1080px PNG)](screenshots/v480-5c-article-card.png)
![v4.8.0 🔔 알림 설정 — 5종 + 사이드카 테스트](screenshots/v480-2-alert-settings.png)
![v4.8.0 도구 — 🧮 물타기 계산기 · ⏱️ 단타 챌린지](screenshots/v480-6-tools-390x844.png)

### 1) 🇰🇷 영어 뉴스 한글 번역 (사용자 요청)

- 기사 상세 모달(`#artModal`) 상단에 **`🇰🇷 한글 번역`** 칩 버튼. **영어 기사일 때만** 보이고(한글이 하나도 없는 제목·요약·본문 3단락 기준), 한국어 기사에는 나오지 않는다
- 누르면 워커 **`POST /translate`**(구글 공개 번역 → 429면 MyMemory·Workers AI 폴백, 1시간 캐시)로 **제목 + 본문 단락(최대 15개)** 을 한국어로 바꿔 모달에 다시 그린다(스크롤 위치·버튼 유지). 버튼은 **`🌐 원문 보기`** 로 토글되어 원문으로 되돌아간다
- **번역 상태에서 `📷 기사 카드 공유`** 를 누르면 번역된 제목·요약으로 1080px PNG 카드가 만들어지고, 공유 문구도 번역 제목 + `🌐 https://chartlive.github.io` 로 나간다
- 번역 중에는 버튼이 `🇰🇷 번역 중…` 으로 잠기고, 실패하면 "번역을 지금은 할 수 없어요" 토스트만 띄우고 원문을 그대로 둔다. 본문을 다시 읽어 제목이 바뀌면 이전 번역은 버린다

### 2) 🔔 가격·이벤트 알림 5종 (`v480_widgets.js`)

- 헤더 **🔔** 버튼 → 알림 설정 모달: ① **매수·매도 사이드카**(코스피200·코스닥150 선물 ±5% → "매도사이드카 발생!!! / 현재 한강물 온도 …°C") ② **핵심 거시 속보**(FOMC·연준·금리·CPI·고용 등만 필터, 앱 뉴스 1순위) ③ **관심 종목 목표가**(코드+목표가 등록·삭제, `localStorage ml.v480.alerts`) ④ **경제지표 5분 전** ⑤ **15:35~15:45 장마감 브리핑**(코스피·코스닥·수급 한 줄)
- 5종 ON/OFF 저장, 일별 중복 방지, 30초 루프(장외·화면 꺼짐·권한 없음이면 통신 생략), 알림은 `ServiceWorkerRegistration.showNotification` → `Notification` → 앱 토스트 순 폴백
- **`sw.js` `notificationclick`** 추가 — 알림을 누르면 열려 있는 앱 창을 포커스하고, 없으면 `?nav=home` 으로 연다

### 3) 홈 위젯 — 💬 AI 증시 비서 · 🌊 한강 수온 · 🪙 김프 · 🔥 TOP10 · 🗳️ 1일 1투표

- **💬 AI 증시 비서**: 추천칩 4개(삼성전자 어때? / 코스피 수급 어때? / 오늘 주요 일정 / 한강 물 온도 몇도야?) + 자유 질의. 앱이 이미 받아 둔 `state.quotes`·수급·캘린더·뉴스로 **브라우저 안에서** 답을 만들어 **한도 0 · 무제한**(외부 AI 호출 없음). 실측: `180,800원 +3.91% · RSI(14) 44.4 중립 · 20일선 -1.06%·60일선 -15.16% 아래 → 역배열`
- **🌊 한강 수온** 워커 `/hangang`(5분 캐시) → `api.ivl.is` 폴백, **🪙 김치프리미엄** 업비트 KRW ÷ 환율 ÷ 글로벌 BTC −1 (60초 자동 갱신)
- **🔥 오늘의 급등·거래대금 TOP 10** — 워커 `/ranking/kr` 1순위(네이버 폴백), 급등/거래대금 탭 전환, 행을 누르면 **종목 상세 시트**가 바로 열린다
- **🗳️ 내일 증시 1초 투표** — 원클릭 투표 + 실시간 % 게이지 + 한줄 의견(80자). **이미 투표한 사람도 의견은 남길 수 있게** 워커 `POST /poll` 에 예외를 넣었다(집계는 그대로, 스팸·태그·IP 레이트 리미트 유지, 같은 문구 재전송은 1건만)
- **🧮 물타기·평단가 계산기** — 현재 평단/수량 + 추가 단가·금액(또는 수량) + 현재가·목표가 → 새 평단가·평단 변화·총수량·본전 필요 수익률·목표 수익률/수익금. 실측 `82,000/120 + 64,000/1,920,000 → 78,400원 · -4.39% · 150주 · 11,760,000원`. 📷 캡처는 위젯 자체 카드(모달)
- **⏱️ 60초 1억 단타 챌린지** — 1억·10배·60초, 🔥롱/📉숏/💰청산, 실시간 평가손익·순자산·남은시간, 증거금 소진 시 강제 청산, 결과 카드 공유

### 4) 워커 v1.6.0 — 새 엔드포인트 5종 + 오리진 잠금

- `/hangang`(한강 수온) · `/ranking/kr?type=up|value`(국내 급등·거래대금) · `/poll`(1일 1투표 KV `poll_YYYY-MM-DD`) · `/translate`(해외 뉴스 한글, 1시간 캐시) · `/investing/calendar`(경제 캘린더 30초 갱신)
- **오리진 잠금**: `https://chartlive.github.io`·`https://dannyyoon7.github.io`·로컬(localhost/127.0.0.1)만 브라우저 호출 허용, 그 외 오리진은 403. 보안 헤더(`X-Frame-Options: DENY`·`nosniff`·`no-referrer`) 유지
- `worker/deploy.py --no-secrets` 로 배포 — **KIS KV 토큰을 재발급하지 않는다**(Workers AI 바인딩은 `--no-ai` 로 끌 수 있다)

### 5) 함께 들어간 코어 개선

- **첫 화면 체감 속도**: 스켈레톤 1차 표시 → 무거운 데이터(매동·캘린더·뉴스)는 첫 페인트 뒤로 미룸
- **📊 매매동향 직관성**: 차트 위 고정 색 범례(개인·외국인·기관), 큰 숫자 요약 카드, 큰 글자 툴팁, 오늘/일별/주별/월별 전환
- **📅 캘린더 지표 요약 모달**: 지표 행을 누르면 무엇을 보는 지표인지 + 이전/예상/실제 비교 + 시장 영향
- **💾 DRAM 현물가 차트 닫기 복구**(✕·배경), **안드로이드 뒤로가기 가드** 강화(`#app` 해시 + 제스처 재장착)
- **버전/캐시**: `VERSION v4.8.0`, 모든 `?v=4.8.0`, `sw.js` 캐시 `ml-v4.8.0` + `v480_widgets.js/css` 셸 등록
- 통합 중 고친 버그: 위젯 계산기 📷 버튼이 앱 전역 `[data-cap]` 캡처와 겹쳐 엉뚱한 캡처 모달이 위에 뜨던 문제, 랭킹에서 종목을 눌러도 상세가 안 열리던 문제(코드→종목 id 변환)

### 6) ★ 100% 실제 클릭 검수 — `https://chartlive.github.io/` · 390×844

`hidden = true` 같은 DOM 조작 없이 **사용자가 누르는 버튼·행·칩·✕·배경만 클릭**해서 확인했다(`tests/verify_v480.py`, Playwright).

| 구역 | 실제로 누른 것 → 확인한 결과 |
|---|---|
| 홈 | AI 추천칩 → 질문·답변(숫자 포함) / 투표 버튼 → %·내 선택 / 의견 입력·등록 → 서버 목록에 '전송 대기' 없이 표시 / 급등↔거래대금 탭 → TOP10 교체 / 종목 행 → 상세 시트 → 배경 클릭 닫힘 / 매동 차트 → 툴팁(개인·외국인·기관) |
| 알림 | 헤더 🔔 → 설정(스위치 5개) → 사이드카 테스트 → "매도사이드카 발생!!! / 현재 한강물 온도 8.3°C" → **✕ 실제 클릭 닫힘** |
| 반도체 | 💾 탭 → DRAM 행 → `#dramModal` 차트 → **`#dramClose` 실제 클릭 닫힘** → 다시 열어 **배경 클릭 닫힘** |
| 캘린더 | 지표 행 → 요약 모달 → **실제 닫기 버튼** |
| 뉴스 | 해외 영어 기사 → `#artModal` → **🇰🇷 한글 번역 → 한국어 제목·본문** → 📷 기사 카드 → `#capModal` 이 모달 위 최상단 → 공유 문구 = 번역 제목 → ✕ 닫힘 → **🌐 원문 보기 → 원문 복귀** → ✕ 닫힘 / 한국어 기사에는 번역 버튼 숨김 |
| 도구 | 계산기 6칸 실제 입력 → `78,400원` 결과 → 📷 카드 모달 → ✕ / 단타 시작 → 🔥롱 → 💰청산 |
| 공통 | 뒤로가기 1회 → 종료 안내 + 앱 유지 / 4개국어 라벨 전환 / **가로 넘침 0px** / **JS 예외 0건**(콘솔 오류는 업비트 공개 WS 429 1건 — v4.7.x 부터 있던 외부 제한) |

**결과: 50항목 전부 통과**(로컬·라이브 동일). 실행: `LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v480.py`

## v4.7.2 📰 기사 상세·기사 카드 · 📊 KIS 투자자 매매동향 1순위 · 💾 반도체 탭 (2026-12-18)

![v4.7.2 홈 — 매매동향 오늘/일별/주별/월별 + 장마감 배지](screenshots/v472-home-390x844.png)
![v4.7.2 반도체 탭 — 핵심 반도체주 + DRAMeXchange 현물가](screenshots/v472-semi-390x844.png)
![v4.7.2 종목 상세 — 누적 추세선·일별 막대·터치 툴팁](screenshots/v472-sheet-trend.png)
![v4.7.2 종목 상세 — 일별 막대(날짜 그룹 배경띠)](screenshots/v472-sheet-trend-bar.png)
![v4.7.2 뉴스 — 기사 상세 모달(사진·본문·원문 보기)](screenshots/v472-article-390x844.png)
![v4.7.2 기사 카드 — 1080px PNG](screenshots/v472-article-card.png)
![v4.7.2 DRAM 과거 차트 — 30일/90일/1년](screenshots/v472-dram-chart-390x844.png)
![v4.7.2 공유 딥링크 — 열면 기사 상세가 바로](screenshots/v472-deeplink-390x844.png)
![v4.7.2 기사 모달 위 캡처 모달(최상단)](screenshots/v472-article-capture-390x844.png)

### 1) 📰 뉴스 상세 모달 — 앱 안에서 사진·본문까지

- 뉴스 탭·홈 속보에서 기사를 누르면 **외부로 나가지 않고** 앱 안 `📰 기사 상세 모달`이 먼저 열린다. 목록의 RSS 값(제목·언론사·시각·요약)으로 즉시 그리고, 곧바로 워커 `/news/article?url=…` 로 원문을 읽어 **대표 이미지(og:image)·제목·언론사·발행시각·본문 단락**으로 채운다
- 본문 추출은 `og:` 메타 → JSON-LD → `<p>` → **긴 줄(`<br>`·`<div>`) 파싱** 순서. 뉴시스처럼 `<p>` 없이 `<br>` 로만 끊는 매체도 8단락까지 읽는다. 원문이 막히면(401·페이월) RSS 요약 + 원문 링크로 정상 표시 — **빈 화면 없음**
- 하단 버튼: **원문 보기 ↗ · 🔗 링크 공유 · 📷 기사 카드 공유**
- **🔗 링크 공유는 우리 앱 유입 링크** — `https://chartlive.github.io/?nav=news&article=<원문 URL>&title=…&src=…` 를 복사/공유한다. 받은 사람이 그 링크를 누르면 **뉴스 탭이 열리면서 그 기사 상세 모달이 바로 뜬다**(`init()` 딥링크 처리, 뉴스 목록을 기다리지 않고 URL만으로 원문을 읽는다)
- 2026-12-18 00:2x KST 실측: 뉴시스 기사 8단락·대표 사진 표시, 사진은 워커 `/news/img` 프록시로 받아 캔버스가 오염되지 않는다(CORS)

### 2) 📷 기사 카드 — 단톡방 유입용 1080px PNG

- **1080px 고해상도 PNG**(논리 540 × 2배): 언론사·시각 → 제목(최대 4줄) → **대표 이미지(16:9 크롭)** → 핵심 요약(최대 6줄) → 하단 `🌐 https://chartlive.github.io` 링크
- v4.6.0 규격 그대로 **상단 파란선 없음**, 하단 밝은 파랑(`#60A5FA`) 밑줄 링크. 실측 `1080×1172px`, 상단 파란 픽셀 0 · 하단 링크 픽셀 확인
- 카드에는 제목과 링크 문구가 함께 담겨 공유 시 `제목 + 🌐 링크` 텍스트로 붙는다
- **적층 순서**: 캡처(공유) 모달은 기사·DRAM 모달보다 위에 뜬다(`#capBack` 88 · `#capModal` 90 / 기사·DRAM 72·74). 기사 상세를 연 채 `📷 기사 카드 공유`를 눌러도 미리보기·공유·복사·저장이 그대로 동작한다
- 검증: 딥링크 접속 → `#artModal` 자동 표시(제목·본문 6~8단락·대표 사진), 기사 모달 위 캡처 모달이 최상단(요소 적중 확인, `1080×1256px`)

### 3) 📊 한투 KIS 투자자 매매동향 1순위 + 네이버 폴백

- 워커에 **`/kis/trend/market`**·**`/kis/trend/stock`** 신설. 한국투자 KIS OpenAPI를 **1순위**로 조회한다
  - 시장별 일별: `inquire-investor-daily-by-market` (`FHPTJ04040000`, KOSPI `0001`/KSP · KOSDAQ `1001`/KSQ) — **한 번에 약 300거래일**을 준다
  - 종목별 일별: `investor-trade-by-stock-daily` (`FHPTJ04160001`) — 요청 1회당 30거래일, 30일씩 창을 옮겨 최대 160거래일까지 이어 붙인다
  - `오늘`이 거래일이 아니면(`TIME LIMIT 00:00 ~ 15:40`) 성공하는 날짜까지 하루씩 물러나 조회
- **초당 제한(EGW00201) 방지**: 호출 간격 90ms 유지 + EGW 응답이면 3회까지 재시도. 응답은 **메모리 + Cloudflare Cache API 20초 공유 캐시**(주·월 보기는 2~5분)
- **단위 변환**: KIS 거래대금은 백만원 → 앱 표기 억원(`/100`). 2026-12-17 실측 KIS/네이버 일치 — 코스피 개인 -4,618 · 외국인 -4,259 · 기관 +8,578 / 코스닥 -1,397 · +373 · +901
- **폴백·병합**: KIS가 비거나 실패하면 네이버 `m.stock.naver.com/api/index/*/trend`·`/api/stock/*/trend` 를 그대로 쓴다. KIS 당일 잠정치가 아직 없으면 네이버 당일 확정치를 한 줄로 채워 **빈 값 0건**. 코스피200 선물은 네이버(FUT)가 1순위
- 워커 내부 처리에서 **다른 요청의 Promise를 기다리면 안 되는** Cloudflare 제약(`handle_cross_request_promise_resolution`)에 걸리지 않도록 KIS 직렬화를 전역 promise 체인 → '마지막 호출 시각' 숫자 공유로 바꿨다(KOSDAQ이 네이버로 떨어지던 원인)

### 4) 📈 홈 매매동향 — 오늘 · 일별 · 주별 · 월별 그래프

- 카드 머리에 **시장 선택(코스피·코스닥·선물)** 과 **기간 탭(오늘·일별·주별·월별)**. 고른 시장의 그래프가 카드 안에 그려지고 아래에 3주체 게이지가 그대로 남는다
- **오늘(장중)**: X축을 **09:00 ~ 15:30(390분) 고정**하고 09:00·11:00·13:00·15:30 눈금 위에 개인·외국인·기관 **누적 순매수 선**을 왼쪽부터 채운다. 장중이면 현재 시각까지만, 마감 후면 15:30까지. 원천은 KIS `inquire-investor-time-by-market` (`FHPPG04650201`) → 없으면 워커가 장중 5분마다 KV에 쌓은 스냅샷 → 그것도 없으면 **최근 거래일 수급 막대**로 대체(빈 차트 없음)
- **일별/주별/월별**: KIS 일별 시계열을 받아 **일별 최근 10거래일 · 주별 최근 8주(월요일 시작) · 월별 최근 6개월**로 합산. 날짜 그룹마다 **옅은 교차 배경띠 + 세로 구분선**
- 그래프를 누르면 그 날짜/시각의 개인·외국인·기관 값이 **상단 미니 툴팁**으로 뜬다

### 5) 📊 종목 상세 매매동향 — 누적 추세 / 일별 막대 + 툴팁

- AI 종합 분석 아래 `📊 투자자별 매매동향` 에 **`오늘 | 일별 | 주별 | 월별`** 탭과 **`누적 추세 | 일별 막대`** 전환
- **누적 추세**(기본): 최근 10일 누적 순매수 3색 선(0선 기준) — 선 끝에 **이름 없이 값 라벨**(+17,597,638 / -22,082,124 식)을 붙여 누가 계속 사고 누가 계속 파는지 바로 보인다
- **일별 막대**: 10일 그룹마다 배경띠·구분선, 막대 굵기·간격 확대. 누르면 툴팁(예: `12.10 개인 -28.1만 외국인 +25.7만 기관 +3.2만`)
- 표는 일별 10행(일자·종가·개인·외국인·기관·외인%) 또는 주·월 합산 표로 바뀌고, `최근 5일 합계`·`외인 보유 45.61%` 칩은 그대로
- 2026-12-18 00:2x 실측(삼성전자): KIS 14거래일 로드 · 표 10행 · 툴팁 정상 · 가로 넘침 0px

### 6) 🕒 `● 실시간` / `장마감` 배지 (KST 기준)

- **평일 09:00 ~ 15:35** 이고 데이터가 **오늘**이면 빨강 `● 실시간`, 그 밖(장 마감 후·주말)은 회색 `장마감`
- `bizdate` 가 오늘이 아니면(직전 영업일) **장마감**으로만 표시하고, 개장 직후처럼 오늘 확정치가 아직 없을 때는 배지 없이 날짜만 보여 오해가 없다
- 홈 카드 머리·시장 카드·종목 표의 오늘 행에 같은 규칙 적용(ko 실시간·장마감 / en Live·Closed / zh 实时·收盘 / ja リアルタイム·引け)

### 7) 💾 반도체 탭 — 핵심 반도체주·지수 + DRAMeXchange 현물가

- 시장 상단 탭에 **`💾 반도체`** 신설(기본 탭 순서·순서 편집에 자동 포함, ko 반도체 / en Semiconductor / zh 半导体 / ja 半導体)
- 종목: **삼성전자(005930) · SK하이닉스(000660) · 한미반도체(042700) · 필라델피아 반도체(.SOX) · 엔비디아(NVDA) · 마이크론(MU) · TSMC(TSM) · ASML(ASML)** — 기존 가격·풀차트·AI 분석 그대로 연동
- **DRAMeXchange 현물가**: 워커 `/dram/spot` 이 `dramexchange.com` 첫 페이지의 현물가 표를 파싱해 **D램 7종(DDR5 16Gb·DDR5 eTT·DDR4 16Gb·DDR4 8Gb 등) · DDR5 모듈 3종(UDIMM/RDIMM) · 낸드 플래시 4종 · GDDR 2종 · 낸드 웨이퍼 3종** = 19행을 고/저/평균/등락률과 함께 보여준다(120초 캐시)
- 항목을 누르면 **과거 차트 모달**(30일·90일·1년). `chart.dramexchange.com/chart.php` 는 **MI 회원 전용**이라 무료로 열리지 않는다 → ① 앱이 웨이백에 보관된 2025-10~2026-12 dramexchange 공개 스냅샷 51장을 파싱해 만든 **실측 시드 `data/dram-history.json`**(항목별 40~46포인트) ② 워커가 매일 1회 KV(`dram_hist_v1`)에 쌓는 값, 두 가지를 합쳐 그린다(보간·추정 없음)
- 일부 항목이 시계열을 못 채워도 표와 나머지 차트는 그대로 뜨고, 부족하면 `과거 시계열이 아직 없어요` 안내만 나온다

### 8) 캐시·버전 · 검증

- `sw.js` `ml-v4.7.2`, `index.html`·`styles.css`·`app.js`·`i18n.js`·`i18n-data.js` `?v=4.7.2`, 앱 `VERSION='v4.7.2'`, 워커 `1.5.0`
- 워커 배포는 KV 토큰 캐시를 보존하는 `python3 worker/deploy.py --no-secrets`
- 검증(`tests/verify_v472.py`, 390×844): 기사 모달(8단락·사진) + 카드 1080px(상단 파란선 0·하단 링크) · 반도체 탭 8종목 + DRAM 19행 + 30/90/1년 차트 · 홈 그래프(오늘 축 09:00~15:30·일별/주별 8주) · 종목 상세 누적/막대·툴팁·`장마감` 배지 · ko/en/zh/ja · 가로 넘침 0px · JS 예외 0건

## v4.7.1 📊 실시간 투자자 매매동향 · 화면별 캡처 · AI 리포트 풀캡처 (2026-12-17)

![v4.7.1 홈 — 코스피·코스닥·코스피200 선물 투자자 매매동향](screenshots/v471-home-390x844.png)
![v4.7.1 삼성전자 — 투자자별 매매동향 차트·표·실시간 배지](screenshots/v471-sheet-trend-390x844.png)
![v4.7.1 코스피200 선물 — 오늘의 매매동향](screenshots/v471-sheet-fut-390x844.png)
![v4.7.1 홈 캡처 PNG — 매매동향 3줄 포함](screenshots/v471-cap-home.png)
![v4.7.1 AI 리포트 PNG — 전 항목 · 자동 높이](screenshots/v471-ai-report.png)

### 1) 🏠 홈 — `📊 실시간 투자자 매매동향 (억원)` 카드(코스피·코스닥·선물)

- 글로벌 마켓 보드 바로 아래에 **코스피 · 코스닥 · 코스피200 선물** 카드 3장. 각 카드에 **개인 · 외국인 · 기관** 순매수 금액(억원)을 숫자 + **0 기준 게이지 바**로 표시 — 순매수는 오른쪽 빨강(`--up`), 순매도는 왼쪽 파랑(`--down`), 바 길이는 그 시장 최대값 대비 비율
- 데이터: 워커 경유 `GET /proxy?url=https://m.stock.naver.com/api/index/{KOSPI|KOSDAQ|FUT}/trend` 의 `personalValue`·`foreignValue`·`institutionalValue`(억원)·`bizdate`. 워커 20초 캐시 + **홈에서 25초마다 자동 갱신**
- 섹션 머리에 기준일(`bizdate` → `2026.12.17`), ko/en/zh/ja 라벨(개인 Individual·个人·個人 / 외국인 / 기관 / 코스피200 선물 KOSPI 200 Futures)
- 2026-12-17 23:2x KST 실측: **코스피 개인 -4,618 · 외국인 -4,259 · 기관 +8,578 / 코스닥 -1,397 · +373 · +901 / 선물(코스피200) -174 · +2,154 · -1,834** — API 값과 일치

### 2) 국내주식 상세 — `📊 투자자별 매매동향` 차트 + 표(최근 10거래일)

- 개별 종목 상세 시트의 **AI 종합 분석 바로 아래**. `GET /proxy?url=https://m.stock.naver.com/api/stock/{code}/trend` 의 10거래일을 **일자 · 종가 · 개인 · 외국인 · 기관 · 외인%** 6열 표로
- 표 위에 **Canvas 막대 차트** — 0선 위는 순매수(+), 아래는 순매도(-), 개인(노랑)·외국인(로즈)·기관(스카이) 3색 범례 1줄, 날짜 라벨은 시작·중간·끝 3개만
- **오늘(KST) 행 날짜 옆 `실시간` 배지**(빨강 칩) — 어제·그제 기록과 한눈에 구분, ko/en/zh/ja(Live·实时·リアルタイム)
- 상단 **`최근 5일 합계` 칩**(개인·외국인·기관) + **외인 보유비중** 칩. 순매수량은 `만`/`억` 축약, 순매수 빨강 / 순매도 파랑, 종목당 3분 캐시, 표는 `table-layout:fixed` + % 폭으로 **가로 넘침 0px**

### 3) 코스피200 선물 상세 — `📊 오늘의 투자자 매매동향`

- 선물 탭의 **코스피200 선물(`kospi200f`)** 시트에도 같은 날 개인·외국인·기관 순매수 금액(억원) + 게이지 3줄을 표시(`/api/index/FUT/trend`, 60초 캐시)

### 4) 화면별 우측 상단 `📷 캡처` 버튼

| 화면 | 위치 | 만들어지는 리포트 |
|---|---|---|
| `🏠 홈` | 글로벌 마켓 머리 `전체 ›` 옆 | 오늘의 글로벌 증시 요약(+매매동향 3줄) |
| `📊 시장` | 순서 편집 줄 오른쪽 | 지금 카테고리 상위 10종목 시세판 |
| `📅 캘린더` | `↻ 새로고침` 옆 | 지금 필터의 주요 경제지표 일정표 |
| `📰 뉴스` | 우측 상단 `↻ 새로고침` 옆 | 지금 분류 헤드라인 Top 7 |

- 상단 공통 헤더의 `📷` 도 그대로 동작하고, 새 버튼은 각 화면 전용 캡처를 바로 연다. 390px에서 겹침·줄바꿈 없음(가로 넘침 0px)

### 5) 홈 캡처 PNG — 매매동향 3줄 포함

- `capHomeImage()` 가 글로벌 마켓 보드 아래·오늘 일정 위에 **코스피 · 코스닥 · 코스피200 선물** 3줄(개인/외국인/기관 억원, 색상 구분)을 함께 그린다. 캡처 전 최신 값을 한 번 더 확인. 상단 파란선 없음 · 하단 `🌐 https://chartlive.github.io` 유지

### 6) AI 리포트 PNG — 화면 항목 전부, 높이는 내용에 맞춰 자동

- 고정 높이에 맞춰 줄이던 방식을 버리고 **가로 540 논리 px × 2배(1080px)** 로 그리고 **세로 높이는 내용 줄 수에 따라 자동 증가**
- 담는 항목: 종합 점수 링 · 4개 항목 점수/게이지/세부 지표 · **핵심 지표 요약 4타일** · **밸류/목표주가/외국인·기관 수급/동일업종/기본** · **AI 기술적 차트(매물대·추세선·지지/저항·거래량)** · **AI 종합 분석 의견 3문단 전문(말줄임 없이)** · **관련 주요 뉴스 상위 헤드라인** · 유의문구·워터마크
- 삼성전자 실측: `1080×2794px` (의견을 3배로 늘리면 3172px, 뉴스를 빼면 2596px — 내용만큼만 늘어남)

### 7) 뒤로가기 2회 종료 — 안드로이드 크롬/WebAPK 보완

- 원인: `init()` 시점(User Activation 없음)의 `history.pushState` 는 Chromium **History Manipulation Intervention** 이 '건너뛸 수 있는 항목'으로 표시해 첫 뒤로가기에서 앱이 바로 종료됨
- 수정: ① `backGuardArm()` 은 `history.state.ml===1` 이면 중복 `pushState` 를 하지 않음 ② **첫 실제 입력(`pointerdown`·`touchstart`·`keydown`) 시점**에 가드 항목을 다시 얹음 ③ 두 번째 뒤로가기에서는 가드를 얹지 않고 `history.back()` 으로 확실히 이탈 ④ 시트·모달을 닫은 뒤에도 `ml===1` 유지
- 검증(`tests/verify_v471.py`): 가드 항목을 지운 상태(`replaceState`)에서 키 입력 → `ml=1` 복원, 중복 push 없음(`history.length` 동일), 첫 뒤로가기 → 안내 토스트 + 2초 뒤 복원, 시트 닫기 후 `ml=1` 유지, 두 번째 뒤로가기 → `about:blank` 로 이탈

### 8) 검증 (`tests/verify_v471.py`, 390×844)

- 홈: 시장 3개 × 3행 + 게이지, 값·기준일이 KOSPI/KOSDAQ/FUT API 와 일치, 25초 자동 갱신, 가로 넘침 0px
- 삼성전자: 표 10행 × 6열(부호 일치) + 막대 차트(3색 픽셀·0선·범례 1줄) + `실시간` 배지, 가로 넘침 0px
- 선물: `kospi200f` 시트 3행 값이 API 와 일치
- 캡처: 홈 PNG 에 매매동향 3줄(선물 줄 유무로 높이 38px 차), 화면별 `📷` 4개가 각 리포트를 엶
- AI 리포트: 1080px 폭, 전 항목 렌더, 의견 전문 글자수 일치(줄임 없음), 내용에 따른 자동 높이
- JS 예외 0건 · ko/en/zh/ja 확인

## v4.7.0 🏠 홈·전광판 · 실시간 경제캘린더 · 화면별 전용캡처 · 도형 이동 (2026-12-17)

![v4.7.0 홈](screenshots/v470-home-390x844.png)
![v4.7.0 캡처 — 캘린더](screenshots/v470-cap-calendar.png)
![v4.7.0 캡처 — 홈 요약](screenshots/v470-cap-home.png)
![v4.7.0 매물대 왼쪽 · 도형 선택](screenshots/v470-profile-left-390x844.png)
![v4.7.0 AI 기술적 차트](screenshots/v470-ai-tech.png)

### 1) 하단 5탭 재편 + 🏠 홈 · 실시간 전광판

- 하단 탭을 **`🏠 홈 · 📊 시장 · 📅 캘린더 · 📰 뉴스 · 🛠️ 도구`** 로 재편했다. 시장 상단 첫 카테고리 `⭐ 관심종목`과 중복되던 `관심목록` 탭을 없애고 맨 앞에 `홈`을 두었다. 기본 시작 화면은 `home`
- **실시간 전광판** — 코스피·코스닥·코스피200 선물·S&P500 · 나스닥100 · 원/달러 · 비트코인 · 금 8종목이 46초에 한 바퀴 부드럽게 흐른다(좌우 2중 트랙 + CSS `translate3d(-50%)`). 탭하면 해당 종목 상세 시트가 열린다. 값이 갱신돼도 DOM을 다시 그리지 않고 글자만 바꿔 애니메이션이 끊기지 않는다
- **글로벌 마켓 퀵 보드** — 국내외 지수·선물·환율·코인·금 10종목을 2열 카드로, 스파크라인 포함
- **내 관심종목** 최대 4개(더보기 → 시장 > 관심종목) · **오늘 주요 일정 Top 3**(캘린더 연동, 발표된 지표는 `실제` 값 배지) · **실시간 속보 Top 3**(뉴스 연동, 최근 60분 기사 우선)
- 새로고침하면 보던 화면(`?nav=`)을 그대로 복원하는 v4.6.0 규칙은 홈에도 동일하게 적용된다

### 2) 인베스팅닷컴 실시간 경제 캘린더 — 발표 즉시 `실제` 값

- 워커에 **`GET /investing/calendar`** 를 추가했다(`chartlive-proxy` v1.4.0). `kr.investing.com/economic-calendar` 의 `__NEXT_DATA__` → `economicCalendarStore.calendarEventsByDate` 에서 그날 지표(한국어 `event`/`eventLong`·`date`·`time`(UTC→KST)·`currency`·`importance`·`actual`·`actualColor`·`forecast`·`previous`)를 뽑아 **30초 캐시** JSON으로 돌려준다
- 앱의 캘린더 탭은 이 값을 **1순위**로 읽어(실패 시 `data/calendar.json` 폴백) 캘린더·홈을 보는 동안 **30초마다 자동 갱신**한다. 같은 (날짜·시각·통화) 묶음은 인베스팅 값으로 통째 교체해 **같은 지표가 두 줄로 보이거나 실제 값이 엉뚱한 지표에 붙는 일이 없다**
- 2026-12-17 22:15 KST 실측: `유로존 금리결정 이전 2.65% 예상 2.90% 실제 2.90% 발표` · `예금금리 2.75%` · `미국 신규 실업수당청구 181K` — 인베스팅 화면과 같은 값

### 3) 화면별 스마트 전용 캡처 (상단 📷 분기)

| 지금 화면 | 만들어지는 리포트 |
|---|---|
| `🏠 홈` | 오늘의 글로벌 증시 요약 — 핵심 마켓 보드 + 오늘 주요 일정 + 속보 |
| `📊 시장` | 지금 보고 있는 카테고리(지수·선물·주식·원자재·환율·암호화폐·채권·관심종목) **상위 10종목 시세판** |
| `📅 캘린더` | 지금 고른 필터(전체·중요·미국·한국·기타)의 **주요 경제지표 일정표**(시각·통화·중요도 ★·지표·이전/예상/실제) |
| `📰 뉴스` | 지금 고른 분류(전체·속보·국내·해외·코인)의 **헤드라인 Top 7 브리핑** |

- 네 장 모두 v4.6.0 규격 그대로 — **상단 파란선 없음**, 하단 오른쪽 **`🌐 https://chartlive.github.io`** 밝은 파랑(`#60A5FA`) + 밑줄 링크

### 4) 그리기 도구 — 끌어서 놓을 때 확정 · 그린 도형 선택/이동

- `수평선`·`수직선`은 누른 순간 찍히지 않는다. 누른 채 끌면 선과 우측 가격/날짜 라벨이 손가락을 따라 움직이고 **손을 뗄 때 그 자리에 확정**된다
- `추세선`·`4등분선`·`피보나치`는 **한 번 끌어 긋기**(누른 점 → 뗀 점)와 **두 번 탭**(첫 탭으로 p1, 두 번째 탭/드래그로 p2) 모두 동작한다
- 그린 도형의 선·핸들 **18px 이내를 탭하면 선택**되고 양 끝(수평/수직선은 가운데)에 원형 핸들이 나타난다. **핸들을 끌면 그 점만**, **몸통을 끌면 도형 전체가** 시간축·가격축으로 함께 움직이며 손을 뗀 즉시 `ml.drawings.1` 에 저장된다. 선택 상태에서 툴바 `선택 삭제` 로 한 개만 지울 수 있다(되돌리기·전체 삭제 유지)

### 5) 매물대 왼쪽 배치 · AI 기술적 차트 고급화

- 매물대 히스토그램을 오른쪽에서 **차트 왼쪽 벽(x=plotLeft)으로** 옮겼다(폭 26%, 오른쪽 가격축·최근 봉과 겹치지 않음). 최대 매물대(POC) 바만 포인트 컬러, POC 라벨은 오른쪽 끝 가격 필로
- AI 기술적 차트는 **하단 거래량 바(가격 영역의 17%)** 를 넣고, 캔들 몸통·꼬리 대비와 여백을 조정했으며, 지지·저항·POC 값은 차트 안에 띄우지 않고 **오른쪽 Y축 가격 태그** + **상단 1줄 범례 칩(MA20 · MA60 · 매물대 · 지지 · 저항)** 으로 정돈했다. 추세선은 실선(구간)+점선(연장) 1.5px 에 **채널 영역 은은한 채움**을 더했다. 모달과 리포트 PNG(1080×1668)가 같은 코드(`aiTechDraw`)를 쓴다

## v4.6.0 🎨 차트 그리기 · 매물대 · AI 기술적 차트 · 미국주식 한글검색 (2026-12-17)

![v4.6.0 매물대 + 4등분선·추세선](screenshots/v460-draw-390x844.png)
![v4.6.0 AI 기술적 차트](screenshots/v460-ai-tech-390x844.png)
![v4.6.0 AI 리포트 PNG(상단 파란선 제거 · 하단 파란 링크)](screenshots/v460-ai-report.png)
![v4.6.0 차트 캡처 PNG](screenshots/v460-chart-report.png)
![v4.6.0 한글 종목명 검색 — 모더나 → MRNA](screenshots/v460-search-moderna-390x844.png)
![v4.6.0 세로 전체화면 그리기](screenshots/v460-fullscreen-port-390x844.png)

### 1) 일반 차트 그리기 도구 — 추세선 · 수평선 · 수직선 · 4등분선 · 피보나치

- 차트 툴바의 **✏️(그리기)** 버튼으로 도구 모음을 접고 펼친다. 열린 개수는 버튼 위 숫자 배지로 표시되고, 상세·세로 전체화면·가로 회전 세 모드에서 **같은 카드 DOM을 그대로 옮겨** 쓰므로 모두 동일하게 동작한다
- **추세선**은 두 점(탭·탭 또는 드래그), **수평선**·**수직선**은 한 번 탭으로 끝난다. **4등분선**(0·25·50·75·100%)과 **피보나치 되돌림**(0·23.6·38.2·50·61.8·100%)은 두 점을 찍으면 각 비율의 가격 라벨이 오른쪽에 자동으로 붙고, 가까운 라벨끼리는 12px씩 밀어 겹치지 않게 한다
- 그린 그림은 **종목 id별 `localStorage`(`ml.drawings.1`)** 에 시각(t)·가격(v)으로 저장한다(봉 인덱스가 아니라 시각 기준이라 줌·이동·주기 변경 뒤에도 같은 자리). 최대 60개, `되돌리기`(마지막 1개) · `전체 삭제` 제공
- 도구가 켜져 있는 동안에는 **팬·핀치·십자가 대신 그리기 입력만** 받고, 그림을 완성하면 자동으로 도구가 풀려 십자가·팬이 바로 다시 동작한다(그리는 중에는 반투명 미리보기)

### 2) 매물대(Volume Profile) 지표

- 보조지표 칩 `거래량 · 이평선 · 볼린저 · RSI · MACD · 매물대`(ko/en/zh/ja). 켜면 **지금 보이는 봉 구간**의 가격 범위를 **22구간**으로 나눠 각 봉의 거래량을 저가~고가에 고르게 분배해 쌓고, 차트 오른쪽 안쪽에 반투명 가로 히스토그램으로 그린다
- 최대 매물대(**POC**)는 파란 점선 + `POC 258,971` 가격 라벨로 강조. 거래량이 없는 지수·환율은 **봉 빈도**로 대신하고, 거래량 자체가 없으면 그리지 않는다

### 3) AI 기술적 차트 — 모달 + 리포트 PNG

- `runAi()` 가 이미 받아 둔 **일봉 OHLCV만으로(추가 API 호출 0건)** 최근 90봉 캔들 + **MA20/MA60** + **매물대(POC)** + **스윙 고점·저점 2개를 잇는 자동 추세선**(오른쪽 끝까지 연장) + **핵심 지지/저항**(POC·스윙·이동평균 중 현재가 바로 아래/위) 점선과 가격 라벨을 계산한다
- AI 종합 분석 모달의 `AI 기술적 차트` 블록과 **AI 리포트 공유 PNG** 안에 같은 코드(`aiTechDraw`)로 그려 화면과 이미지가 똑같다. 리포트 PNG는 폭 1080px 를 유지한 채 세로로 자연스럽게 길어지고(1668px), 글자 겹침은 라벨 11px 간격 규칙으로 막는다

### 4) 미국주식 한글 검색 — `모더나` → `MRNA (NASDAQ · 미국)`

- 워커 화이트리스트에 `ac.stock.naver.com` 을 추가하고 `POST/PUT` 재배포(v1.3.1). 검색창은 야후 검색과 **네이버 증권 자동완성**(`/ac?q=모더나&target=stock,worldstock,etf,index`)을 워커 `/proxy` 로 **병렬 호출**한다
- 결과는 `모더나 · 주식 · MRNA · NASDAQ · 미국` 처럼 나오고, 한글 종목명이면 야후 검색은 건너뛰어 한도·중복을 줄인다. 클릭하면 `yh:MRNA` 로 저장되어 **상세 시세·일봉 차트·AI 분석**까지 그대로 열린다. 국내 종목(005930 등)은 종목코드로 바로 연다

### 5) 캡처 다듬기 — 상단 파란선 제거 + 하단 주소 링크

- 메인·차트·AI 리포트 모든 캔버스 맨 위에 그리던 **파란 그라데이션 accent 선을 삭제**
- 하단 오른쪽 주소를 `🌐 https://chartlive.github.io` 로 키우고 **#60A5FA + 밑줄** — 어두운 회색 9px 이던 주소가 한눈에 링크로 보인다

### 6) 새로고침해도 보던 화면 유지

- 하단 탭(`market`·`watch`·`calendar`·`news`·`tools`)과 시장 카테고리 탭(선물·코인 등)을 바꿀 때마다 `sessionStorage`(`ml.view.1`)와 주소(`?nav=&cat=`)에 기록하고 `history.replaceState` 로만 갱신한다(뒤로가기 2회 종료 가드의 `history.state` 는 건드리지 않음)
- 390×844 실측: `뉴스` 탭에서 새로고침 → `뉴스` 유지(`?nav=news`), `선물` 탭에서 새로고침 → `선물` 유지(`?nav=market&cat=fut`). 검색 화면은 임시 화면이라 직전 시장 화면으로 복원

### 검증 (390×844 라이브)

- `LD_LIBRARY_PATH=/workspace/.chromeruntime/lib python3 tests/verify_v460.py` — 매물대·4등분선·추세선(저장/새로고침 복원)·전체화면 그리기, `모더나` 검색→MRNA 상세·차트(251봉), 삼성전자 AI 기술적 차트(POC 272,750 · 저항 182,740 · 지지 179,200), 리포트 PNG 1080×1668 · 차트 PNG 1080×988, 상단 accent 픽셀 **0** · 하단 파란 링크 픽셀 **3,068/2,927**, 가로 넘침 **0px**, JS 예외 **0건**

## v4.5.5 🚀 인베스팅 기준 지수 선물 · AI 밸류에이션 확장 · 업비트·빗썸 전체 코인 (2026-12-17)

![v4.5.5 지수](screenshots/v455-idx-390x844.png)
![v4.5.5 선물(인베스팅 기준)](screenshots/v455-fut-390x844.png)
![v4.5.5 AI 밸류에이션](screenshots/v455-ai-390x844.png)
![v4.5.5 AI 밸류에이션 — 삼성전자 목표주가·수급](screenshots/v455-ai-samsung-390x844.png)
![v4.5.5 AI 리포트 PNG](screenshots/v455-ai-report.png)
![v4.5.5 코인 전체](screenshots/v455-coin-all-390x844.png)
![v4.5.5 업비트 필터](screenshots/v455-coin-upbit-390x844.png)
![v4.5.5 빗썸 필터](screenshots/v455-coin-bithumb-390x844.png)
![v4.5.5 동적 코인 차트](screenshots/v455-coin-chart-390x844.png)
![v4.5.5 뒤로가기 종료 안내](screenshots/v455-back-toast-390x844.png)

### 1) 인베스팅닷컴 기준 맞춤 — 지수·선물 괄호 표기 통일 + 실시간 지수 선물가

- **목록 표기**: `나스닥 100 (US TECH 100)`·`러셀2000 선물 (US 2000)` 처럼 긴 이름은 괄호 앞에서 두 줄로 나뉘어 390px 화면에서도 인베스팅 코드가 잘리지 않는다(`.r-name.wrap`)
- **지수 탭**: `다우존스 (US 30)` · `S&P 500 (US 500)` · `나스닥 100 (US TECH 100)`(신규, `.NDX`) · `러셀 2000 (US 2000)` 로 인베스팅 표기를 괄호로 병기. 검색 별칭에 `US 30`·`US30`·`US 500`·`US500`·`US TECH 100`·`USTECH100`·`US100`·`US 2000`·`US2000` 추가(ko/en/zh/ja 이름·설명도 갱신)
- **선물 탭**: `다우 선물 (US 30)` · `S&P500 선물 (US 500)` · `나스닥100 선물 (US TECH 100)` · `러셀2000 선물 (US 2000)`
- **가격 기준을 인베스팅닷컴 실시간 지수 선물(파생/Cash)로 교체** — 워커에 `GET /investing/futures` 를 추가해 `https://kr.investing.com/indices/indices-futures` 의 `__NEXT_DATA__` 를 읽고 `US 30`(1175152)·`US 500`(1175153)·`US Tech 100`(1175151)·`US 2000`(1174944)의 `last`·`change`·`changeOneDayPercent`·`high`·`low` 를 6초 캐시로 내려준다. **Cloudflare Worker IP 에서도 200 OK·파싱 성공을 실제 배포로 확인**(`status:200`, 0.7초). CME 실물 근월물(CNBC `@DJ.1`·`@SP.1`·`@ND.1`)과는 기준이 달라 1% 안팎 차이가 난다 — 예: 같은 시각 CNBC `@ND.1` 27,044 vs 인베스팅 `US Tech 100` 26,768 (인베스팅 화면과 같은 값이 목표)
  - 워커·인베스팅이 동시에 막히면 ①직전 성공값 유지 → ②한 번도 못 받았으면 CNBC 근월물로 임시 표시(출처 `CNBC`), 4종 모두 화면이 비지 않는다
  - 이 4종은 `src:'inv'` 로 분리해 CNBC 폴링이 값을 덮어쓰지 않게 했고, 차트는 같은 심볼(`@DJ.1`·`@SP.1`·`@ND.1`·`RTY=F`)의 실제 OHLC 봉을 그대로 쓴다(계약월 배지는 분기 최근월물 규칙으로 표기)
- **긴급 수정 — 네이버 등락 부호 버그**: `signedBy()` 가 `compareToPreviousPrice.code` `'1'`(UPPER_LIMIT, 상한가)을 하락으로 뒤집어, 상한가 종목이 `-30.00%`·전일종가 392,000원으로 표시되던 문제. 공식 규격대로 `1·2 = +`, `4·5 = -`, `3 = 0` 으로 고쳐 **안랩 `318,500원 ▲73,500 +30.00%` / 전일 종가 `245,000원`** 정상 표시(커밋 8ddd616, 먼저 단독 배포)

### 2) AI 종합 분석 — 동일업종 비교 · 목표주가 · 수급 · 추정PER/시총/외인소진율

- 네이버 `m.stock.naver.com/api/stock/{code}/integration` 응답을 100% 활용: `totalInfos`(PER·PBR·EPS·BPS·추정PER·시가총액·외인소진율·52주) + `consensusInfo`(평균 목표주가·투자의견) + `dealTrendInfos`(최근 5일 외국인·기관 순매수)
- `industryCompareInfo` 의 동일업종 대표 3곳을 워커 `/proxy` 로 **병렬 조회**해 업종 평균 PER·PBR 과 현재 종목의 **저평가/고평가 %** 산출 — 예: 삼성전자 `업종 평균 PER 32.3배 대비 82% 저평가`(SK하이닉스·SK스퀘어·한미반도체), 안랩 `95.1배 대비 17% 저평가`
- 밸류에이션 카드에 `동일업종 · 목표주가(괴리율·투자의견) · 수급(연속 일수·순매수량) · 기본(추정PER·시총·외인소진율)` 4줄을 추가하고, **점수 산정에도 업종PER·목표주가 항목을 반영**
- AI 종합 분석 의견 **1번 문단**에 동일업종 대비 밸류에이션·목표주가 괴리·수급 해석을 넣었다(ko/en/zh/ja 4개 언어). 해외주식·지수·코인·선물은 값이 있는 지표만 표시하고 없는 지표는 만들지 않는다(NVDA는 52주·PER·배당만, BTC는 당일 범위만)

### 3) AI 리포트 공유 PNG — 종목명 확대 + 종목코드·시장 배지

- 오른쪽 위 종목명을 13px → **23px**(폭에 맞춰 자동 축소, 최소 12px)로 키우고, 바로 아래 줄에 `053800 · KRX` · `NVDA · US` · `K2F · KRX` 같은 **종목코드·시장 배지**를 그린다. 카드 높이 계산도 함께 보정

### 4) 업비트(307) · 빗썸(489) 원화마켓 전체 코인 동적 연동

- 코인 탭 상단에 **`전체 496` / `업비트 307` / `빗썸 489`** 필터 칩(개수 표시, 선택은 `ml.coinex.1` 에 저장). `전체`는 두 거래소 합집합(중복 300종 제거)으로 거래대금이 큰 쪽 시세를 쓰고 행에 `업비트·빗썸` 배지를 붙인다
- 워커 `GET /coin/tickers?ex=upbit|bithumb` 가 공식 무료 API(`v1/market/all` + `v1/ticker` 100개 단위 청크)를 서버에서 합쳐 **거래대금 순**으로 압축해 내려준다(업비트 65KB·빗썸 104KB, 5초 캐시). 워커가 막히면 브라우저가 같은 API를 직접 청크 호출
- 수동 6종(비트코인·이더리움·리플·솔라나·도지·테더)은 기존 카탈로그 id 를 그대로 써서 **중복 없이** 한 줄로만 나오고, 나머지는 `cu:SIM`·`cb:SIM` 으로 붙는다
- 동적 코인도 **검색(한글명·영문명·티커)·관심종목 ⭐·상세 시트·실시간 캔들 차트**(업비트 `v1/candles/*` → 빗썸 `public/candlestick/*`)가 모두 동작. 빗썸 전용 종목은 빗썸 캔들을 먼저 시도한다

### 5) 그 밖의 개선

- **뒤로가기 2회 종료(업비트식)**: 상세·AI·검색·캘린더·뉴스·도구·캡처·문서 모달이 열려 있으면 뒤로가기는 그 화면만 닫고, 메인에서 첫 뒤로가기는 `'뒤로' 버튼을 한 번 더 누르시면 종료됩니다.` 토스트(2초)만 띄운 뒤 가드 state 를 다시 얹는다. 2초 안에 다시 누르면 그대로 앱을 빠져나간다
- **차트 십자가 Y축**: 세로선은 봉에 스냅하지만, 가로선·우측 가격 배지는 봉 종가가 아니라 **손가락이 닿은 Y좌표의 가격**을 따라간다(상세·세로 전체화면·가로 회전 3모드 공통)
- 캐시: `sw.js` `ml-v4.5.5.1`, `index.html`·`styles.css`·`app.js`·`i18n.js`·`i18n-data.js` `?v=4.5.5.1`, `VERSION = 'v4.5.5'`(앱 표기 버전) — v4.5.5 배포 뒤 검색 중복 수정분까지 클라이언트가 즉시 받도록 캐시 태그만 한 단계 올렸다

### v4.5.5 라이브 검증 (390×844 · https://chartlive.github.io/)

| 영역 | 검사 | 결과 |
|---|---|---|
| 지수 탭 | 괄호 표기 4종 | `다우존스 (US 30) 47,916.42 +0.43%` · `S&P 500 (US 500) 6,974.08 +1.17%` · `나스닥 100 (US TECH 100) 26,252.68 +2.04%` · `러셀 2000 (US 2000) 2,606.77 +0.82%` (지수 17행) |
| 선물 탭 | 인베스팅 기준 4종 | `다우 선물 (US 30) 48,253.00 +0.71%` · `S&P500 선물 (US 500) 7,060.50 +1.25%` · `나스닥100 선물 (US TECH 100) 26,755.20 +1.91%` · `러셀2000 선물 (US 2000) 2,626.5 +0.76%` · 출처 `인베스팅` · 워커 `/investing/futures` `ok:true` |
| AI 밸류에이션 | 안랩 | `동일업종 업종 평균 PER 95.1배 대비 17% 저평가 · PBR 70% 저평가(엔키화이트햇·엑스게이트·지니언스)` · `수급 외국인 1일 연속 순매수 +90,732주 · 기관 1일 연속 순매수` · `기본 시총 3.54조 · 외인소진율 28.71%` · 의견 1문단에 업종 비교·수급 반영 |
| AI 리포트 PNG | 종목명·종목코드 | `1080×1232` · `안랩`(23px) + `053800 · KRX` 배지 · `318,500원 ▲73,500 +30.00%` |
| AI 밸류에이션(목표주가) | 삼성전자 | `업종 평균 PER 32.3배 대비 82% 저평가 · PBR 78% 저평가(SK하이닉스·SK스퀘어·한미반도체)` · `목표주가 평균 460,000원 · 투자의견 4.00/5` · `수급 외국인 5일 연속 순매도 -18,394,089주 · 기관 4일 연속 순매수` · `추정PER 3.98배 · 시총 1,057조 · 외인소진율 45.64%` |
| 코인 탭 | 필터·개수 | 칩 `전체 496 · 업비트 307 · 빗썸 489` → 업비트 307행 / 빗썸 489행 / 전체 496행, 거래대금 순 |
| 동적 코인 | 차트·검색·즐겨찾기 | `cb:WLD`(월드코인) 상세 `280.0원 +9.38%` · `빗썸 캔들 · 일봉 · 200개` · 검색 `WLD`/`월드코인` 즉시 노출 · ⭐ 담기 → 관심목록 표시 |
| 뒤로가기 | 토스트·가드 | 첫 뒤로가기 `'뒤로' 버튼을 한 번 더 누르시면 종료됩니다.`(2초) · 2초 뒤 가드 state 재적재 · 시트 열린 상태에서는 시트만 닫힘 |
| 십자가 | 가로선 Y | 위쪽 탭 y=44.9(종가와 다른 위치) / 아래쪽 탭 y=159.1 로 가로선·가격 배지가 터치 지점을 따라감 |
| 넘침·오류 | 가로 넘침·JS | 지수·선물·코인·AI·검색 모두 `scrollWidth 390` = **0px** · **페이지 예외 0건** · 실패 요청 0건 |

## v4.5.3 🧹 선물 탭에 섞여 있던 코스피200 현물 지수 정리 (2026-12-17)

- **원인**: 카탈로그 59행 `kospi200` 에 `also:['fut']` 가 붙어 있어, `visibleItems()` 가 같은 종목을 `선물` 탭에 `dupOf` 사본으로 한번 더 그렸습니다. 사본에는 `grp` 가 없어 `지수 선물` 그룹에 "코스피200(현물)"이 섞여 나왔습니다.
- **수정**: `kospi200` 에서 `also:['fut']` 제거 → `지수` 탭에만 남습니다. `선물` 탭은 진짜 선물 33종(지수 선물 5 · 에너지·금속 10 · 농산물 10 · 국채·통화 8)만 나옵니다.
- **전수 확인**: `also` 가 붙은 나머지 항목은 전부 `cat:'fut'` 에 `also:['cmd']` 인 유가·천연가스·구리 선물뿐(원자재 탭에도 같이 보이는 것이 의도된 동작) — 지수·현물 쪽에 잘못 붙은 `also` 는 더 없습니다.
- **캐시 무효화**: `sw.js` `ml-v4.5.3`, `index.html`·`styles.css`·`app.js`·`i18n.js`·`i18n-data.js` `?v=4.5.3`, `VERSION = 'v4.5.3'`
- 라이브 검증(390×844, v4.5.3): 지수 탭 16행에 `코스피200 790.84` 유지 · 선물 탭 33행(지수 선물 5 · 에너지·금속 10 · 농산물 10 · 국채·통화 8)에 `코스피200` **없음**(목록 텍스트 검색 0) · 페이지 예외 0 · 가로 넘침 0px. `screenshots/chartlive-futures-390x844.png`

## v4.5.2 🔗 조직 저장소 이전 — https://chartlive.github.io/ (2026-12-17)

- **주소 이전**: `https://dannyyoon7.github.io/market-live/` → **`https://chartlive.github.io/`** (GitHub 조직 `chartlive` 의 user site 저장소 `chartlive.github.io`, branch `main` / root)
- **앱에 박혀 있던 주소 정리**: 캡처·AI 리포트 PNG 워터마크와 공유 텍스트 `CAP_SITE` = `chartlive.github.io` (`app.js`), 공유 미리보기 `og:url`·`og:image` 절대주소 + `link rel="canonical"` (`index.html`), README·`deploy.sh`·`tools/fetch_calendar.py` UA·검증 스크립트 기본 URL
- **캐시 무효화**: `sw.js` `ml-v4.5.2`, `index.html`·`styles.css`·`app.js`·`i18n.js`·`i18n-data.js` `?v=4.5.2`, `VERSION = 'v4.5.2'` — 이전 주소에서 캐시된 앱이 새 주소로 넘어올 때 옛 셸이 남지 않게
- 루트 도메인이라 `./` 상대경로·`manifest.webmanifest` `id/start_url/scope`·`sw.js` 범위가 모두 `/` 로 해석된다(하위 경로 `/market-live/` 시절과 동일하게 동작)
- 라이브 검증(390×844)은 아래 `v4.5.2 라이브 전수검사` 참고

### v4.5.2 라이브 전수검사 (390×844 · https://chartlive.github.io/)

| 영역 | 검사 | 결과 |
|---|---|---|
| 도메인 | 루트 서빙·Pages | `https://chartlive.github.io/` **HTTP 200**(`/`·`/index.html` 25,136B), Pages `built` · `main` / root · HTTPS 강제. `chartlive.github.io`(슬래시 없음)도 200 |
| 메인 화면 | 지수 16종 수신 | `19:44 갱신 · 자동`, 코스피 `5,153.66 ▲113.97 +2.26%` · 코스닥 `743.46 ▲1.49%` · S&P500 `6,974.08 ▲1.17%` · 나스닥 `23,448.50` · VIX `21.94 ▼7.70%` |
| 대만 가권(신규) | `twii` 시세·상태 | 행 `대만 가권 · TW · TWII · 마감`, `38,267.23 ▲1,400.71 +3.80%`. 상세 시트 `TWII · Taiwan TAIEX · 대만 증시 대표 주가지수` 정상 |
| AI 종합 분석 | 점수·의견·지표 요약 | 종합 `52/100 · 중립`, 4항목(`밸류에이션 52 · 차트 추세 26 · 과열·타이밍 78 · 뉴스 분위기 50`), `💡 AI 종합 분석 의견` 3문단(52주 위치 48%·20일선 -1.52%·볼린저 밴드) 렌더 |
| 증시 캘린더 | 칩·날짜 그룹·3열 | 칩 `전체 54 · 🔥중요 14 · 🇺🇸미국 14 · 🇰🇷한국 2 · 🇯🇵·🇪🇺기타 38`, `12월 17일 (목) 오늘 28`, 카드 `00:00 KST · 🇺🇸 USD · ★☆☆ · 재고자산 전월비 · 이전 0.5% / 예상 0.7% / 실제 -`, `업데이트 12/17 19:08` |
| 캡처 워터마크 | PNG 하단 사이트 표기 | 메인 캡처 `1080×1232px · 229KB` → 하단 `마켓라이브 · 실시간 증시 — chartlive.github.io`, AI 리포트 `1080×1188px · 310KB` → 하단 `chartlive.github.io`. 공유 문구 `https://chartlive.github.io/` |
| 넘침·오류 | 가로 넘침·콘솔·예외 | 메인·캘린더·뉴스·도구·상세 시트 모두 `scrollWidth 390` = **넘침 0px**. **페이지 예외 0건** · 요청 실패 0건. 콘솔 에러는 샌드박스 공용 IP 때문에 막힌 외부 업스트림 2건뿐(`r.jina.ai` Yahoo spark 401 · 업비트 WS 429 → 빗썸 폴백으로 BTC 61,864,000원 표시) — **이전 주소에서도 똑같이 발생** |
| 서비스워커 | 캐시 버전·범위 | 등록 `https://chartlive.github.io/sw.js`, scope `https://chartlive.github.io/`, 캐시 키 `ml-v4.5.2` 하나 |

## v4.5.0 📅 증시 캘린더(하단 탭·자동 수집) · 시장 화면에서 상단 탭 순서 편집 (2026-12-17)

![증시 캘린더](screenshots/v450-calendar-390x844.png)
![다음 주요 공식 일정](screenshots/v450-calendar-official-390x844.png)
![시장 화면 탭 순서 편집](screenshots/v450-tab-reorder-390x844.png)
![앱 설치 (PWA)](screenshots/v450-install-390x844.png)
![중요 일정만](screenshots/v450-calendar-high-390x844.png)
![라이트 테마](screenshots/v450-calendar-light-390x844.png)

- **하단 5탭 개편** — `시장 · 관심목록 · 캘린더 · 뉴스 · 도구`. 하단 `검색` 버튼을 빼고 그 자리에 `📅 캘린더`를 넣었다(상단 헤더 돋보기 `#searchBtn`은 그대로 — 누르면 검색 뷰로 가고 입력칸에 포커스). `?nav=calendar` 지원
- **📅 증시 캘린더(세이브티커 스타일)** — 상단 필터 칩 `전체 / 🔥 중요 / 🇺🇸 미국 / 🇰🇷 한국 / 🇯🇵·🇪🇺 기타`(칩마다 남은 건수), 날짜별 그룹 헤더(`12월 17일 (목) · 오늘 · 28`), 일정 카드에 **발표 시각(KST) · 국기/통화 배지 · 중요도 ★★★/★★☆/★☆☆ · 지표명 · `이전 · 예상 · 실제` 3열**. 지표명은 영문 원문을 사전(약 100종)으로 번역하고, 실제치가 들어오면 파란 `발표` 배지로 강조
  - 도구 탭의 `주요 경제 일정`은 **다가오는 3건 요약 + `📅 캘린더 전체 보기`** 버튼으로 바꿔 중복을 없앴다
  - 오늘부터 14일은 날짜별로, 그 뒤 공식 일정(연말 휴장·신년 개장·금통위·FOMC)은 **`📌 다음 주요 공식 일정`**으로 아래에 모아 D-day 순서로 보여준다
- **0원 자동 수집** — `.github/workflows/update-calendar.yml`이 하루 4회(06:10·12:10·18:10·00:10 KST) + 수동 실행으로 `nfs.faireconomy.media/ff_calendar_thisweek.json`(응답하면 `nextweek`도)을 받아 KST로 바꾸고, `data/official.json`의 공식 확인 일정과 병합해 `data/calendar.json`을 커밋한다(`tools/fetch_calendar.py`, 표준 라이브러리만). FF가 429/점검이면 **파일을 덮어쓰지 않고 종료**해 일정이 사라지지 않는다
  - 화면은 `data/calendar.json` 하나만 읽는다(외부 API 직접 호출 없음 → CORS·차단·지연 없음, 서비스워커 캐시로 오프라인도 표시)
  - 초기 파일은 **실제 FF 응답을 지금 받아 KST 변환해 커밋**(하드코딩 아님). `updatedAt`·`source`·`counts`·`events`
- **검증된 한국 일정 병합** — 한국거래소 2026-12-17 보도자료 기준: **12/29 배당락**(12/28까지 매수) · **12/30 증시 폐장(올해 마지막 거래일, KRX·NXT)** · **12/31 연말 휴장** · **2027-01-04 신년 개장(정규장 10:00, 파생 09:45, NXT 프리마켓 미운영)**. 2027년 금통위·FOMC·CPI·고용·PCE 공식 일정도 함께
- **시장 화면에서 상단 탭 순서 바로 편집** — `⇅ 순서 편집`을 켜면 목록 맨 위에 **상단 탭 순서 바**가 뜬다. 탭 칩을 고르고 `◀ ▶`로 옮기면 상단 탭 바·좌우 스와이프 순서가 즉시 바뀌고 `ml.catorder.1`에 저장된다(도구 탭 `탭 순서` 카드와 같은 저장소). `초기화`도 여기서. 같은 화면에서 종목 `↑ ↓`와 탭 순서를 한자리에서 바꾼다
- **📲 설치 문구 정정** — 안드로이드에서는 홈 화면 바로가기가 아니라 **PWA 앱(WebAPK)으로 설치되어 앱 목록에 들어가므로** 문구를 실제 동작에 맞췄다: 배너 `앱으로 설치하면 더 편하게 볼 수 있어요` · 버튼 `앱 설치`/`📲 앱 설치` · 도구 카드 `앱으로 설치` + `안드로이드는 앱으로 설치되어 앱 목록에, 아이폰은 홈 화면에 추가돼요.` · 설치를 수락하면 토스트 `설치 완료! 바탕화면이나 앱 목록에서 마켓라이브를 열어보세요.`(4개 언어, prompt 수락→`appinstalled` 중복 방지). **iOS 사파리 안내 모달의 실제 메뉴명 `아래 공유(□↑) → 홈 화면에 추가`는 그대로** 두고 모달 제목만 `앱 설치 방법`
- **다국어** — 새 UI 문구 40여 개 + 지표명 표를 `ko/en/zh/ja` 사전에 추가. 날짜·요일·건수·`이전/예상/실제`·`종일`·`업데이트`는 언어별 포맷터로 그려 4개 언어에 남는 한국어가 없다
- 캐시 무효화: `sw.js` `ml-v4.5.0`, `index.html`·`styles.css`·`app.js`·`i18n.js`·`i18n-data.js` `?v=4.5.0`, `VERSION = 'v4.5.0'`

### v4.5.0 라이브 전수검사 (390×844 · https://chartlive.github.io/)

| 영역 | 검사 | 결과 |
|---|---|---|
| 하단 탭 | 5탭 구성·전환 | `시장 · 관심목록 · 캘린더 · 뉴스 · 도구`(60px), 하단 검색 탭 **없음**. `#searchBtn` → 검색 뷰 + `searchInput` 포커스, `?nav=search` URL도 동작 |
| 캘린더 | `?nav=calendar`·필터·3열 수치 | 칩 `전체 54 · 🔥 중요 14 · 🇺🇸 미국 14 · 🇰🇷 한국 2 · 🇯🇵·🇪🇺 기타 38`, 날짜 그룹 `12월 17일 (목) 오늘 28 / 12월 18일 (금) 내일 21 / 12월 19일 (토) 3 / 12월 29일 (화) 1 / 12월 30일 (수) 1`. 카드 `00:00 KST · 🇺🇸 USD · ★☆☆ · 재고자산 전월비 · 이전 0.5% / 예상 0.7% / 실제 –`. 필터별 카드 `중요 26(공식 포함) · 미국 26 · 한국 12(KRX·BOK만) · 기타 38`. `↻ 새로고침` → `일정을 새로 불러왔어요` |
| 도구 탭 | 요약 3건 + 전체 보기 | 3행(`오늘 · 12/17 · 🇪🇺 EUR · 근원 소비자물가 확정치 전년비 · 19:00 KST · ★☆☆` …) → `📅 캘린더 전체 보기` → 캘린더 뷰 |
| 순서 편집 | 시장 화면에서 탭 순서 | `⇅ 순서 편집` → 탭 순서 바(8칩, `5/8`) → `암호화폐` 선택 후 `◀ ◀` → 상단 탭 `watch, idx, fut, stk, coin, cmd, fx, bond` · `ml.catorder.1` 저장 · 새로고침 뒤 유지 · `초기화` 복원. 같은 화면 종목 `↑↓`도 `ml.order.1`에 저장 |
| 4개 언어 | 캘린더·탭 바·순서 편집 바·설치 문구 | en/zh/ja 남은 한국어 **0**(캘린더·탭바·순서 편집 바), 가로 넘침 **0px**(`scrollWidth` 390). 설치 배너 `Install as an app for quick access / 安装为应用，随时快速查看 / アプリとしてインストールして快適に`, 버튼 `Install App / 安装应用 / アプリをインストール` |
| 설치 | PWA 앱 설치 문구·토스트·iOS 안내 | mock `beforeinstallprompt` → 배너 `📲 앱으로 설치하면 더 편하게 볼 수 있어요` · 버튼 `앱 설치` · 도구 카드 `📲 앱 설치` + 안내문. 수락 시 토스트 **`설치 완료! 바탕화면이나 앱 목록에서 마켓라이브를 열어보세요.`** 1회. iOS UA 모달 제목 `앱 설치 방법` · 본문 `아래 공유(□↑) → 홈 화면에 추가` 유지 |
| 공통 품질 | JS 예외 | `window.__errs` **0건**(pageerror 0), 콘솔 오류는 샌드박스가 막은 업비트 WS·429 네트워크 로그뿐 |

## v4.4.0 AI 종합 분석 · 홈 화면에 추가 · 탭·종목 자유 순서 배치 (2026-12-17)

![AI 종합 분석 리포트](screenshots/v440-ai-report-390x844.png)
![AI 리포트 카드 PNG(1080px)](screenshots/v440-ai-card.png)
![영어 리포트](screenshots/v440-ai-report-en-390x844.png)
![순서 편집 모드](screenshots/v440-reorder-390x844.png)
![탭 순서 편집](screenshots/v440-tab-order-390x844.png)
![아이폰 설치 안내](screenshots/v440-install-ios-390x844.png)

### 1) 🤖 종목 상세 `AI 종합 분석` — 0원 · 실시간 데이터 · 4항목 × 100점

- **누를 때만 실행** — 상세 시트 차트 아래 `🤖 AI 종합 분석` 버튼. 열기만 해서는 API를 한 번도 더 부르지 않고, 누른 뒤 지표/차트/뉴스를 계산해 리포트를 그린다. 다시 누르면 재계산
- **4개 항목 각 100점 + 종합 점수(4항목 평균)**

  | 항목 | 계산 근거(전부 앱이 이미 받는 데이터) | 점수 구성 |
  |---|---|---|
  | **밸류에이션 · 현재가 위치** | 국내 주식은 `m.stock.naver.com/api/stock/{code}/integration`을 `jinaFetch`로 **1회** 조회(10분 메모리 캐시)해 PER·PBR·배당수익률·52주 최고/최저를 쓴다. 해외·지수·코인은 CNBC `pe`·`dividendyield`·`yrhiprice/yrloprice`, 업비트 `highest/lowest_52_week_price` | 52주 범위 내 위치(낮을수록 높은 점수) + PER 구간표 + PBR 구간표 + 배당 구간표를 **가용 지표 평균**으로 |
  | **차트 추세** | 일봉 177~200봉에서 직접 계산 | MA5>MA20>MA60 정배열 45점 ~ 역배열 5점 + 현재가의 20일선 이격 25점 + 20일선 5봉 기울기 30점 |
  | **과열 · 타이밍** | 일봉 RSI(14)·MACD(12,26,9)·볼린저(20,2)·거래량 | RSI 구간 + MACD 히스토그램 방향 + 볼린저 %B + 최근 5일/직전 20일 거래량 비율의 평균 |
  | **실시간 뉴스 분위기** | 앱이 수집한 9개 언론사 기사 | 종목 키워드(한글명·영문명·티커·별칭) 매칭 기사 수 + 제목(가중 2)/요약(1)의 호재·악재 키워드 → 50점 기준 가감. **관련 기사가 없으면 중립 50점 + "최근 직접 기사 없음" 명시** |

  - **없는 지표로 0점을 만들지 않는다** — 그 종목에 있는 지표만 평균하고, 어떤 지표를 몇 점으로 썼는지 칩(`52주 27% 73`·`PER 5.64배 100`…)으로 그대로 보여준다. 지표가 하나도 없는 종목(교차환율 등)만 당일 고저 범위 위치로 판단한다. 해외 지수처럼 PER이 없는 종목은 52주 위치·배당만으로 계산
  - **단계별 타임아웃** — 지표 9초 · 일봉 9초 · 뉴스 11초. 한 소스가 막혀도 나머지로 리포트를 내고, 차트가 없으면 "차트 데이터 부족"으로 표시(0점 처리 없음)
- **리포트 화면** — 종합 점수 SVG 게이지 + 4개 항목 100점 바 + 지표 칩과 한 줄 해석 + **현재가 대비 핵심 요약 3줄**(현재가·52주 범위 위치 / 추세·20일선 이격 / 타이밍·뉴스) + `참고용 데이터 분석이며 투자 권유가 아닙니다`
- **`📷 리포트 이미지로 공유`** — 오프스크린 Canvas에 같은 값을 다시 그려 **1080px PNG 한 장**으로 굽고 기존 `#capModal`(공유하기·이미지 복사·저장)로 띄운다. 파일명 `market-live-ai-{종목}-{YYYYMMDD-HHMM}.png`

### 2) 📲 `홈 화면에 추가` 원클릭 설치

- `index.html` head의 인라인 스크립트가 **`beforeinstallprompt`를 app.js보다 먼저 잡아** `window.__bip`에 보관(이벤트는 한 번만 오므로 놓치면 다시 띄울 수 없다). `appinstalled`도 같이 받는다
- 노출 위치 — **시장 화면 상단 배너**(`📲 홈 화면에 추가하면 앱처럼 열려요` + `추가` + `✕`)와 **도구 탭 '앱으로 설치' 카드 버튼**. `display-mode: standalone`(또는 iOS `navigator.standalone`)이면 배너·카드·버튼 모두 숨김. 배너 ✕는 `ml.install.dismiss`로 기기에 저장
- **deferredPrompt가 있으면** 클릭 즉시 `prompt()` → `userChoice` 결과까지 처리(수락 시 토스트). **없으면**(iOS 사파리·카카오톡 등 인앱) 환경에 맞는 안내 모달 —
  - 아이폰·사파리: `아래 공유(□↑) → 홈 화면에 추가`
  - 인앱 브라우저: `우측 상단 ⋮ → 크롬·삼성인터넷으로 열기`
  - 안드로이드·크롬: `오른쪽 위 ⋮ → 홈 화면에 추가`

### 3) 🔀 탭·종목 순서 자유 배치

- **탭 순서** — 도구 탭 `탭 순서` 카드에서 8개 카테고리(관심목록·지수·선물·주식·원자재·환율·암호화폐·채권)를 ↑↓로 옮기고 `기본값 초기화`. `ml.catorder.1`에 저장되고, **상단 탭 바·좌우 스와이프 순서·캡처 카드의 탭 이름**이 모두 같은 순서(`ORDER.cat`)를 쓴다
- **종목 순서** — 시장·관심목록의 `⇅ 순서 편집` 토글을 켜면 행마다 `↑ ↓` 버튼이 생긴다(편집 중에는 행을 `<div>`로 그려 버튼 중첩을 피하고 스파크라인은 숨겨 이름 칸을 넓힌다). `ml.order.1`에 카테고리별로 저장, 새로고침해도 유지. 선물 탭은 지수·에너지/금속·농산물·국채 4그룹의 **화면 표시 순서** 기준으로 옮긴다
- 저장된 순서에 없는 종목(새로 담은 관심종목·검색으로 추가한 종목)은 관심목록은 맨 위, 다른 탭은 맨 아래에 자연 순서로 붙는다. 편집 중에는 행을 눌러도 상세가 열리지 않는다

### 4) 다국어 · 캐시 무효화

- AI 리포트(항목명·등급·해석·요약·유의문구), 설치 배너·안내 모달, 순서 편집 UI 문구 **87개를 ko/en/zh/ja 사전에 추가**. 화면 문구는 `ML.t()`로 그려 언어 전환 뒤에도 남는 한국어가 없다(뉴스 원문 제외)
- 캐시 무효화: `sw.js` `ml-v4.4.0`, `index.html`·`styles.css`·`app.js`·`i18n.js`·`i18n-data.js` `?v=4.4.0`, `VERSION = 'v4.4.0'`

### v4.4.0 라이브 전수검사 (390×844 · https://chartlive.github.io/)

| 영역 | 검사 | 결과 |
|---|---|---|
| AI — 국내주식(삼성전자) | 4항목 점수·가용 지표·요약 3줄 | **82 / 26 / 90 / 53 → 종합 63 '긍정 우위'**. 밸류에이션 지표 `52주 27%→73 · PER 5.64배→100 · PBR 1.93배→70 · 배당 3.40%→84`, 요약 `현재가 179,500원 ▲5,500 +3.16% · 52주 범위 27% 위치 / 추세 역배열 · 20일선 이격 -1.74% / 타이밍 안정 · 뉴스 1건 중립` |
| AI — 해외주식(엔비디아) | 4항목·뉴스 매칭 | **68 / 12 / 47 / 60 → 종합 51**. `52주 4% · PER 13.3배 · 배당 0.81%`, 뉴스 4건(호재 1·악재 1) |
| AI — 리포트 PNG | 캔버스 크기·파일명·모달 | `1080×1016px · 244KB`, `market-live-ai-nvda-20261217-1758.png`, `#capModal` 3버튼 정상 |
| 홈 화면 추가 | mock `beforeinstallprompt` | 버튼이 `📲 홈 화면에 추가`로 바뀌고 클릭 시 `prompt()` 호출·안내모달 없음. iOS UA → `아이폰·사파리 | 아래 공유(□↑) → 홈 화면에 추가`, 카카오톡 UA → `앱 안의 브라우저예요 | 우측 상단 ⋮ → 크롬·삼성인터넷으로 열기`. standalone(=`matchMedia` 스텁)이면 배너·카드·버튼 모두 `hidden` |
| 탭 순서 | 암호화폐를 맨 앞으로 | 탭 바 `coin, watch, idx, fut, stk, cmd, fx, bond` → 스와이프 왼쪽 `coin→watch`, 오른쪽 `watch→coin`, **새로고침 뒤에도 그대로** |
| 종목 순서 | 지수 탭 코스닥 ↑ + 새로고침 | `kospi, kosdaq, …` → `kosdaq, kospi, …`, `ml.order.1` 저장, 새로고침 뒤 첫 4행 `kosdaq, kospi, kospi200, spx` 유지 |
| 4개 언어 | 8탭·뉴스·도구·AI 리포트 가로 넘침 / 남은 한국어 | ko/en/zh/ja **전부 `scrollWidth` 390**, AI 리포트 잔여 한글 **0**(뉴스 원문 `.n-title` 제외). 헤더 언어 버튼으로 ko→ja 전환 시 상세 시트 유지(`?lang=ja&nav=tools&open=samsung`) + 리포트 일본어 재계산 |
| 공통 품질 | JS 예외 | `window.__errs` **0건**. 콘솔 오류는 샌드박스가 막은 `wss://api.upbit.com` 429 네트워크 로그뿐(코인은 빗썸 폴백) |

- **검증 환경 한계(그대로)** — 샌드박스 공용 IP가 `r.jina.ai`에 422/429를 주는 순간이 있어, 국내 통합 지표 조회가 실패하면 그 항목만 '당일 범위'로 내려간다(위 표는 성공한 회차). 같은 조건에서 파싱·점수를 따로 확인하려고 **네이버 원문 응답(`m.stock.naver.com` 그대로)을 그 요청 하나에만 주입**해 돌린 회차도 통과했다(PER 5.64배 100 · PBR 1.93배 70 · 배당 3.40% 84 · 52주 27% 73 → 63 '긍정 우위'). 사용자 회선에서는 jina 1순위가 정상 동작한다
- 헤드리스 셸에서는 blob `<a download>`의 다운로드 이벤트가 잡히지 않아 `이미지 저장`은 토스트까지만 확인했다(저장 코드는 v4.2.3과 동일, 미리보기 PNG 디코드 1080×1016 확인)

## v4.3.0 한국어·영어·중국어·일본어 다국어 · 손가락 추종 스와이프 · 업비트식 십자가 · 차트 캐시 (2026-12-17)

![영어](screenshots/v430-en-390x844.png)
![중국어](screenshots/v430-zh-390x844.png)
![일본어](screenshots/v430-ja-390x844.png)
![탭 고정 십자가 + OHLCV 카드](screenshots/v430-crosshair-390x844.png)

- **다국어(ko·en·zh·ja) 전환** — 헤더 작은 버튼(`#langBtn` → `KO/EN/中/日` 팝오버)과 도구 탭 최상단 칩(`한국어 · English · 中文 · 日本語`) 양쪽에서 바꾼다.
  - 선택값은 `localStorage('ml.lang')`에 저장하고 URL `?lang=en` 이 있으면 그것을 우선한다. 언어를 바꾸면 **보던 화면(탭·상세 시트)을 유지한 채** 그 언어로 다시 그린다(`location.replace`, `?nav=·?tab=·?open=` 보존)
  - 브랜드명은 `마켓라이브 / MarketLive / MarketLive / マーケットライブ`
- **번역 엔진 `i18n.js` + 사전 `i18n-data.js`** — 사전은 `[한국어, English, 中文, 日本語]` 표 한 벌(약 520행) + 숫자·시각이 섞인 문장용 패턴 26종.
  - 앱 코드는 한국어 그대로 두고, MutationObserver가 화면에 붙은 텍스트 노드와 `title·aria-label·placeholder·alt`를 그 자리에서 번역(같은 문자열은 메모)
  - 종목 이름은 **96종목 전부** 중문·일문 이름을 넣고, 상세 시트에 종목별 한 줄 설명(`.d-desc`)을 4개 언어로 표시
  - **검색은 언어 무관** — 한글·초성·영문·중문·일문 어느 쪽으로 쳐도 같은 종목이 걸린다(`ML.itemNames`)
  - 뉴스 기사 제목·요약은 **원문 유지**(`.n-title`·`.n-desc`는 번역 제외). 분류 칩·출처 태그·상태줄·푸터 안내는 번역
  - 차트 주기(`1분`→`1m`, `일봉`→`1D`), 월물(`3월물`→`Mar`/`3月`/`3月限`), 거래량(`1.2억`→`120.0M`), D-day·`3분 전` 같은 조합 문장도 언어별 표기
- **등락 색상 토글** — 도구 탭 `등락 색상`(한국식 ▲빨강 / 글로벌 ▲초록) 유지, 기본은 한국식. 언어를 바꿔도 설정은 그대로
- **헤더 한 줄 유지** — 390px에서 브랜드·LIVE·언어·시계·아이콘이 겹치지 않게 정리(≤460px에서 LIVE 칩 숨김, ja 브랜드 12.5px, 언어 버튼은 `KO/EN/中/日`)
- **손가락 추종 탭 스와이프** — `touchmove` 동안 `#view-market`을 손가락 `dx` 그대로 `translate3d`(1:1 추종)
  - 첫 탭(관심종목)에서 오른쪽·마지막 탭(채권)에서 왼쪽으로 더 당기면 **0.28배 러버밴드**만 주고 넘어가지 않는다
  - `|dx| ≥ 65px` 또는 플릭(`|vx| > 0.45px/ms`)이면 `transform 220ms cubic-bezier(0.22, 1, 0.36, 1)`로 밀려 나가 탭이 바뀌고, 새 탭 내용이 반대쪽에서 들어온다
  - 임계 미만이면 같은 이징으로 제자리 복귀 후 **인라인 `transform`·`transition`을 지운다**(잔여 스타일 0)
  - 세로 스크롤·`.tabs`/`.subchips`·가로 스크롤 영역·시트·차트 전체화면·모달에서는 동작하지 않는다
- **업비트식 탭 고정 십자가** — 차트를 짧게 탭(이동 ≤3px)하면 그 봉에 십자가가 고정된다
  - **Y축 가격 배지**, **X축 날짜 배지**(일봉 이상 `YYYY.MM.DD`, 분봉 `MM/DD HH:mm`), **반투명 플로팅 카드**(전봉 대비 등락률·시가·고가·저가·종가·거래량)를 함께 보여준다. 카드는 Y축 배지를 가리지 않게 가격 거터를 비켜 배치
  - 다른 봉을 탭하면 150ms 이징으로 부드럽게 옮겨가고, **같은 봉을 다시 탭하거나 `초기화`**하면 해제
  - 고정 상태에서 드래그하면 십자가가 봉을 따라 실시간 이동(업비트 방식), 해제 상태 드래그는 1:1 팬. 세로 전체화면(`⛶`)·가로 회전(`⟳`)에서도 동일
- **차트 로딩 개선(폰 저장소 0바이트)** — `localStorage`에 아무것도 쓰지 않고 **JS 메모리 LRU 25개 · TTL 45초** 캐시
  - 같은 종목·주기를 다시 열면 캐시로 **0ms 즉시 렌더**, TTL이 지났으면 화면은 그대로 두고 백그라운드에서 받아 교체(SWR)
  - 소스 하나가 **3.8초**를 넘기면 `AbortController`로 끊고 다음 소스(CNBC ↔ Yahoo)로 넘어간다
- 캐시 무효화: `sw.js` `ml-v4.3.0`, `index.html`·`styles.css`·`app.js`·`i18n.js`·`i18n-data.js` `?v=4.3.0`, `VERSION = 'v4.3.0'`

### v4.3.0 라이브 전수검사 (390×844 · https://chartlive.github.io/)

| 영역 | 검사 | 결과 |
|---|---|---|
| 4개 언어 × 7탭·상세·뉴스·도구·검색 | 가로 넘침 0px, JS 예외 0건, 남은 한국어(뉴스 원문 제외) | ko/en/zh/ja **전부 0** (ko는 한국어가 정상) |
| 종목 이름·설명 | 상세 시트 이름/설명/지표 라벨/출처 | en `S&P 500 · US large-cap benchmark index`, zh `韩国综合股价指数 …`, ja `韓国総合株価指数 …` |
| 탭 스와이프 | 추종/전환/복귀/러버밴드/잔여 스타일 | 추종 `translate3d(-110px)`(1:1) · 110px→`fut` 전환(`220ms cubic-bezier(0.22, 1, 0.36, 1)`) · 30px→복귀 후 `transform:""` · 첫 탭 120px→`33.6px`(0.28배) 후 복귀 |
| 십자가 | 탭 고정 → 이동 → 재탭 해제 · 세로/가로 전체화면 | `pin 135` 카드 `2026.10.13 -1.11% O/H/L/C 7,774.18/7,789.15/7,693.31/7,718.94` · 이동 `pin 101`(중간 프레임 2026.08.30) · 재탭 `pinned:false, tip:false` · `⛶`·`⟳` 모두 표시 |
| 차트 팬 | 1:1 비례 | 60px 드래그 → 뷰 `100→112.46`(60봉 구간/플롯 폭 비례) |
| 차트 캐시 | 재열기 속도·LRU 상한 | 닫고 다시 열기 **10ms** · 40개 삽입 시 `size 25`(최신 유지·최고 오래된 것 축출) |
| 타임아웃 폴백 | CNBC 응답을 영구 대기시킨 뒤 | **3.81초**에 `CNBC 응답 지연`으로 끊고 다음 소스로 진행 |
| 다국어 전환 | 헤더 버튼 → ja | `?lang=ja`, `document.title`·`html lang`·버튼 라벨(`日`) 모두 반영, 화면 유지 |

## v4.2.5 차트 초기화 버튼 분리 · 시장 탭 좌우 스와이프 · 전수검사 (2026-12-17)

![초기 상세 차트 — 툴바 ↺ 없음, 초기화 숨김](screenshots/v425-chart-default-390x844.png)
![확대 시 나타나는 플로팅 초기화](screenshots/v425-chart-zoomed-390x844.png)

- **차트 툴바 정리** — `봉 | 선 | 📷 | ⛶ | ⟳` 로 정리(가로 회전 옆 `↺` 제거 — 반대 방향 회전으로 오해되던 버튼)
- **플로팅 `초기화` 알약 버튼** — 차트 캔버스 왼쪽 위 반투명 알약(`#chartResetFab`, 51×24). 기본 뷰(줌·팬 없음)에서는 `hidden`으로 숨고, 핀치·휠 확대나 좌우 팬으로 뷰가 움직이면 나타난다. 누르면 `resetView()`로 즉시 기본 뷰 복귀·다시 숨김. 상세 시트·세로 전체화면(`⛶`)·가로 회전(`⟳`) 모두 같은 차트 카드 DOM을 따라 동작
- **시장 탭 좌우 스와이프** — `#view-market` 본문 위 한 손가락 수평 스와이프로 이전/다음 탭(`CATS` 순서: 관심종목·지수·선물·주식·원자재·환율·암호화폐·채권)
  - 전환 조건은 **|dx| ≥ 56px 이고 |dx| > |dy| × 1.6** 일 때만 — 세로 스크롤·대각선은 전환하지 않는다
  - 상세 시트(`#sheet`)·차트 전체화면(`#landOv`)·모달(`#capModal`·`#modal`·`#docModal`)이 열려 있으면 차단, `.tabs`·`.subchips`·가로 스크롤 영역에서 시작한 터치도 제외
  - 전환 직후 400ms 클릭 억제(스와이프가 행 클릭으로 이어지지 않게), 활성 탭은 `scrollIntoView({ inline:'center', block:'nearest', behavior:'smooth' })`로 탭 바에 보이게 스크롤
- **곁들여 고침** — 국내 차트 출처 줄 중복 표기(`네이버 일봉 · 일봉 · 177개`)를 `네이버 · 일봉 · 177개`로 정리
- 캐시 무효화: `sw.js` `ml-v4.2.5`, `index.html`·`styles.css`·`app.js` `?v=4.2.5`, `VERSION = 'v4.2.5'`

### v4.2.5 라이브 전수검사 (390×844 · https://chartlive.github.io/)

| 영역 | 검사 항목 | 결과 |
|---|---|---|
| 시장 8탭 | 지수 15 · 관심종목 8 · 선물 34 · 주식 18 · 원자재 6 · 환율 17 · 암호화폐 6 · 채권 5행 / 시세 로딩·행 정렬(전 행 폭 390px·높이 60px·가격 우측 376px)·그룹(선물 4그룹) | 통과 (선물 `rtyf` 1건만 `–` — 샌드박스 Yahoo spark 429, 앱 문제 아님) |
| 탭 스와이프 | 왼쪽 지수→선물, 오른쪽 선물→지수, 4연속 왼쪽→환율, 활성 탭 화면 안(`scrollIntoView`), 세로·대각 유지, 시트/모달 열림 차단, `.tabs` 위 제외 | 통과 |
| 즐겨찾기 | 주식 탭 종목 상세 → ⭐ 추가 → 관심종목 탭에 노출 → ⭐ 해제 → 제거 | 통과 |
| 차트 툴바·초기화 | 툴바 `[봉, 선, 📷, ⛶, ⟳]`(↺ 없음), 초기 `hidden` → 핀치·휠·팬 시 표시 → 클릭 즉시 기본 뷰·숨김, 세로 `⛶`·가로 `⟳`에서도 동일 | 통과 |
| 주기·지표 | 분봉 8종(1m 936봉~240m 17봉)+일 177·주 157·월 73·년 11 모두 로드, 봉/선 전환, 보조지표 5종 on/off(거래량·RSI·MACD 패널 높이 262→320→378px) | 통과 |
| 뉴스 | 소스 9/9·101건, 칩 `전체 101 · ⚡속보 28 · 🇰🇷국내 41 · 🌎해외 26 · 🪙코인 34`, 실제 NEW 배지 19건, 링크·시간 누락 0, 수동 새로고침, **60초 자동 갱신 실측 61.4초** | 통과 |
| 검색 | `삼성` 11건 · 초성 `ㅅㅅㅈㅈ` 3건(삼성전자 포함) · `NVDA` 1건 · `US30` 3건 · `005930` 1건 → 상세 열기 | 통과 |
| 도구 | 공포탐욕 8(극단적 공포)·VIX 23.77·경제일정 6건·물타기 계산(100@70,000+100@60,000→65,000) · 포트폴리오 추가/삭제 · 개인정보·면책 모달 | 통과 |
| 캡처·테마 | 차트 캡처 1080×988(161KB) · 메인 캡처 1080×1232(240KB) · 클립보드 image/png 읽기·저장 파일명 `market-live-idx-20261217-1408.png` · 다크↔라이트 | 통과 |
| 공통 품질 | 시장 8탭·뉴스·검색·도구(라이트 포함) 가로 넘침 **0px**(`scrollWidth` 390), JS 예외 **0건**(샌드박스 `wss://api.upbit.com` 429 콘솔 로그 1건 제외), 실패 요청 0·HTTP 4xx/5xx 0 | 통과 |

## v4.2.4 실시간 뉴스 — 속보·국내·해외·코인 5분류 · 60초 자동 갱신 (2026-12-17)

![실시간 뉴스 5분류](screenshots/v424-news-390x844.png)
![속보 탭](screenshots/v424-news-breaking-390x844.png)

- **rss2json 캐시 지연(1~2시간) 제거** — 뉴스를 `api.rss2json.com` 경유로 받던 구조를 버리고, **언론사 공개 RSS/워드프레스 REST를 브라우저에서 직접** 받는다. 프록시·캐시가 없으니 피드가 갱신되는 즉시 뜬다(실측: 뉴시스 3~20분 · 블록미디어 5~15분 · CNBC 15~40분).
  - 실측 근거: 같은 시각 `rss2json` 경유 연합뉴스는 최신 기사가 **4시간 전**, 직접 받은 뉴시스 경제 RSS는 **7분 전**, 뉴시스 속보 RSS는 **1분 전**이었다(속보 와이어는 시장 무관 톱기사가 섞여 최종 소스에서 제외).
- **소스 9개(직접 수신 · CORS 실측 통과만)**
  | 분류 | 소스 | 최근 기사(실측) |
  |---|---|---|
  | 🇰🇷 국내 | 뉴시스 경제 RSS · 뉴시스 산업 RSS | 3~10분 |
  | 🌎 해외 | CNBC Economy · World Markets · Asia RSS, MarketWatch Top Stories | 5~40분 |
  | 🪙 코인 | 블록미디어(워드프레스 REST) · AMBCrypto(REST) · Bitcoin.com News RSS | 5~15분 |
  - 후보로 테스트하고 **버린** 소스: 연합뉴스·한국경제·매일경제·이데일리·조선비즈·구글뉴스·Yahoo·BBC·Investing·Cointelegraph·CoinDesk RSS(전부 `Access-Control-Allow-Origin` 없음 = 브라우저에서 못 읽음), codetabs·allorigins·corsproxy·cors.lol 등 무료 프록시(521/520/429/401로 전멸), `m.stock.naver.com` 뉴스 API(403)
- **분류 5종 칩** — `전체` / `⚡ 속보` / `🇰🇷 국내` / `🌎 해외` / `🪙 코인`, 칩에 건수 표시(선택한 칩만 숫자 노출, 390px에서 5칩이 한 줄에 다 들어간다)
- **카드** — 카테고리 배지(국내/해외/코인) · 출처(통신사·섹션) · 상대 시간(`방금`·`3분 전`·`2시간 전`·`12/16 21:30`) · 제목 · 요약 2줄. **최근 30분 기사는 빨간 `NEW` 배지 + 카드 좌측 레드 라인**으로 강조(시간이 지나면 자동으로 사라진다)
- **⚡속보 = 최근 60분 기사**(분류 불문, 시간순) — 일반 와이어(연예·지역·스포츠)는 싣지 않아 시장과 무관한 톱기사가 화면을 덮지 않는다
- **실시간 자동 갱신** — 뉴스 탭을 보고 있는 동안 **60초마다** 백그라운드 갱신. 상단에 `● 실시간 자동 갱신 (60초) · 마지막 갱신 HH:MM:SS KST` 상태줄(출처 오류 건수도 표시). 상대 시간은 5초마다 다시 계산되고, **자동 갱신이 읽던 위치를 흔들지 않도록 스크롤 앵커를 잡는다**(실측 0px 이동)
- **탭 전환 쿨타임 3분 → 45초** — 다른 탭에 갔다 뉴스로 돌아와도 늘 최신. 새로고침 버튼·화면 복귀 시에도 갱신
- **중복 제거** — 같은 링크/같은 제목이 여러 피드에 있으면 `국내 > 해외 > 코인` 순으로 한 번만. 48시간이 지난 기사와 200건 초과분은 버린다
- 캐시 무효화: `sw.js` `ml-v4.2.4`, `index.html`·`styles.css`·`app.js` `?v=4.2.4`, `VERSION = 'v4.2.4'`
- **라이브 검증(390×844, v4.2.4 · https://chartlive.github.io/?nav=news)** — 소스 **9/9 성공·실패 0**, 수집 98건. 칩별 실측: `전체 98`(최신 15분 전) · `⚡속보 16`(15~59분) · `🇰🇷국내 37`(23분) · `🌎해외 27`(37분) · `🪙코인 34`(15분), **NEW 강조 8건**. 60초 자동 갱신 **실측 61~63초 간격으로 갱신**(상태줄 13:29:16 → 13:30:19), 스크롤 앵커 유지(드리프트 0px), **가로 넘침 0px**(시장·관심목록·뉴스·검색·도구 5개 화면 `scrollWidth` 390, 뉴스 카드 개별 넘침 0), **JS 예외 0건**
  - 콘솔 오류 1건은 샌드박스가 `wss://api.upbit.com` 핸드셰이크를 429로 막아 생기는 네트워크 로그(이전 버전 라이브와 동일)이며, 뉴스 요청 실패는 0건이다.

## v4.2.3 원클릭 캡처 · 단톡방 공유 (2026-12-17)

- **📷 캡처 버튼 4곳** — 헤더(새로고침 옆) · 상세 차트 툴바(`봉 | 선 | 📷 | ⛶ | ⟳ | ↺`) · **세로 전체화면** 상단 바 · **가로 회전** 상단 바. 모두 `data-cap` 하나로 받아 어디서 눌러도 같은 동작이고, 상세가 열려 있지 않거나 차트가 아직 없으면 안내 토스트만 띄운다
- **외부 라이브러리 0 · 2배 해상도 PNG 합성** — html2canvas 같은 DOM 캡처를 쓰지 않는다. 앱이 이미 가진 데이터(`state.quotes`·`state.sparks`)와 **차트 Canvas를 같은 `drawChart()` 코드로 오프스크린 캔버스에 다시 그려** 540 논리px → **1080px 폭 PNG** 한 장으로 굽는다. DOM을 뜨지 않으므로 **CORS·웹폰트·잘림 오류가 생길 경로 자체가 없다**
  - `drawChart(t)`에 `{canvas, W, H, dpr}`를 넘기면 그 캔버스에 그린다(화면 기하 `CH.geo`는 건드리지 않고, 크로스헤어는 숨겨서 캡처)
  - **상세 차트 카드**: 종목명 · 심볼 · NXT/세션 배지 · 현재가(+단위) · 전일대비(등락폭+등락률) · 주기 칩(`15분봉`·`일봉`…) · 봉/선 · 켜진 보조지표(이평선·볼린저·거래량·RSI·MACD) · 지금 보이는 차트(줌·팬 위치 그대로) · 출처/봉 수/구간 · 생성 시각
  - **메인 목록 카드**: 지금 탭(지수·선물·주식·원자재·환율·암호화폐·채권·관심종목) · 종목 수 · 기준 시각 · 자동 갱신 주기 · **최대 12종목 2열 카드**(종목명·현재가·등락률·스파크라인)
  - 현재 **테마(다크/라이트)**와 **등락 색상(한국식/글로벌)** 을 그대로 반영, 맨 아래 `마켓라이브 · 실시간 증시 — chartlive.github.io` 워터마크
- **공유 모달 3버튼** — ① **공유하기** `navigator.share({files:[png]})`(모바일에서 카카오톡 바로 선택, 미지원 브라우저는 꺼진 모양 + 안내) ② **이미지 복사** `ClipboardItem('image/png')`(카톡에 붙여넣기) ③ **이미지 저장** `<a download="market-live-….png">`. 파일명은 `market-live-{종목|탭}-{YYYYMMDD-HHMM}.png`, 각 동작마다 토스트
- 캐시 무효화: `sw.js` `ml-v4.2.3`, `index.html`·`styles.css`·`app.js` `?v=4.2.3`, `VERSION = 'v4.2.3'`
- **곁들여 고침** — 도구 화면 포트폴리오·물타기 입력칸이 390px 화면에서 그리드 최소폭(`1fr`) 때문에 **552px로 삐져나와** 아래 탭바까지 밀리던 문제: `repeat(2,minmax(0,1fr))` + `min-width:0`로 390px 유지
- **라이브 검증(390×844, v4.2.3)** — 메인 캡처 1080×1232 · 상세 차트 캡처 1080×1096 · 코인 탭 1080×812 · 라이트 테마 1080×812 PNG 실제 생성, **클립보드에 image/png(197KB) 실재**(`navigator.clipboard.read()`로 되읽어 PNG 시그니처 확인), **저장 다운로드** `market-live-idx-20261217-1250.png`(238KB, PNG 시그니처 확인), 세로·가로 전체화면 상단 📷 동작, **가로 넘침 0px**(시장·관심목록·뉴스·검색·도구 5개 화면 전수 `scrollWidth` 390), **JS 예외 0건**
  - 콘솔 오류 1건은 샌드박스가 `wss://api.upbit.com` 핸드셰이크를 429로 막아 생기는 네트워크 로그다(v4.2.2 라이브에서도 동일). 앱은 REST 폴링으로 폴백해 시세·차트·캡처 모두 정상
  - 스파크라인은 샌드박스가 `query1.finance.yahoo.com/v7/finance/spark`를 429로 막아 이번 캡처에는 빠졌고, 같은 데이터를 넣어 렌더링을 따로 확인했다(카드 안 등락률과 겹치지 않음).

## v4.2.2 넥스트레이드(NXT) · 원화 환율 9종 · 차트 전체화면 강화 (2026-12-16)

### 넥스트레이드(NXT) 프리·애프터마켓 표시 (v4.2.1)
- **국내 주식 배지** — 네이버가 내려주는 `overMarketPriceInfo`(`tradingSessionType`·`overMarketStatus`·`overPrice`)를 파싱해 **08:00~08:50 `NXT 프리`**, **15:30~20:00 `NXT 애프터`** 보라 배지로 표시. 그 시간대의 현재가·등락폭도 NXT 체결가 기준으로 갱신되고, 상세를 열면 **3.2초 폴링**이 계속 돈다(정규장과 동일)
  - 정규장(09:00~15:30)은 기존처럼 `장중`, NXT 세션이 끝나면 `마감`. NXT 시간외 응답이 없는 종목(실측: 카카오)은 `마감` 유지 — 데이터에 있는 종목만 배지를 단다
  - 오래된 시세(15분↑)·주말·세션 밖 시간대에는 배지를 띄우지 않는 울타리(프리 08:00~08:50·애프터 15:30~20:00)를 둠
- **상세 시트 비교** — 상태 배지 `NXT 애프터`, 정보 그리드에 `KRX 정규장 종가` / `NXT 애프터 현재가(정규장 대비 차이)` / `NXT 애프터 거래량` 추가(프리면 `NXT 프리`)
  - **KRX 정규장 종가를 따로 내려주는 공개 필드가 없다(실측)**: 네이버 polling·basic·일봉 API와 Daum 모두 15:30 이후 현재가에 NXT 체결을 합쳐서 주고, KRX 종가만 주는 필드가 없음. 그래서 앱이 **정규장(09:00~15:30) 마지막 시세를 그 종목의 정규장 종가로 기기에 기록**(`localStorage: ml.krxclose`)해 비교에 쓴다. 기록이 없는 날은 그 칸을 표시하지 않는다

### 차트 확대 버튼 2개 + 전체화면 현재가 (v4.2.1·v4.2.2)
- **`⛶` 세로 확대** — 화면을 돌리지 않고 **390×844 세로 화면 전체(100vw×100dvh)** 를 차트로 채움(툴바·지표·차트 그대로). **`⟳` 가로 회전** — v4.2.0의 90도 회전 전체화면
  - 두 모드는 같은 차트 카드 DOM을 옮겨 다니므로 줌·팬 위치·보조지표가 유지되고, 모드 버튼을 다시 누르면 닫힘 / 다른 모드 버튼을 누르면 즉시 전환. 오른쪽 위 `✕`·`Esc`로 상세 시트 복귀
  - 세로 모드는 회전이 없으므로 터치 좌표를 일반 좌표로, 가로 모드는 기존 역변환으로 처리(`chartPoint()`)
- **상단 현재가 헤더(v4.2.2)** — 전체화면 상단에 **종목명 + 25px 현재가 + 등락폭/등락률(▲▼) + 세션 배지(NXT 애프터·장중·마감)**. 폴링이 올 때마다 같은 자리에서 갱신(실측 1,734.10 → 1,734.37)
- **차트 안 현재가 점선 + Y축 현재가 배지(v4.2.2)** — 실시간 현재가(범위 밖이면 마지막 봉 종가) 위치에 **가로 점선**과 오른쪽 축 **색상 배지(상승 빨강·하락 파랑)** 를 키움·트레이딩뷰처럼 표시. 크로스헤어가 떠 있을 땐 겹치지 않게 숨기고 기존 크로스헤어 태그에 맡긴다

### 환율 탭 — 원화 기준 환율 9종 (v4.2.2)
- 기존 `원/달러·100엔/원·유로/원·위안/원·달러인덱스` 아래에 **`파운드/원`·`호주달러/원`·`캐나다달러/원`·`스위스프랑/원`·`홍콩달러/원`·`싱가포르/원`·`대만달러/원`·`태국 바트/원`·`100베트남 동/원`** 추가, 맨 아래에 교차환율 `유로/달러·달러/엔·파운드/달러` — **잘 안 보는 것일수록 아래로** 중요도 순 정렬
- **CNBC 심볼 방향을 1개씩 실측 확인**해 크로스 계산: `GBP=`·`AUD=`는 **1통화당 달러(GPB/USD·AUD/USD) → × 원/달러**, `CAD=`·`CHF=`·`HKD=`·`SGD=`·`TWD=`·`THB=`·`VND=`는 **1달러당 통화(USD/CAD 등) → 원/달러 ÷ 환율**, `VND`는 ×100(100동 기준). 차트도 두 기초 통화의 실제 OHLC를 조합(`DERIVE_SRC`)
- **네이버 환율(같은 시각) 대조**: 원/달러 −0.04% · 100엔 −0.02% · 유로 −0.04% · 위안 +0.06% · 파운드 −0.03% · 호주 −0.06% · 캐나다 −0.02% · 스위스 −0.00% · 홍콩 −0.03% · 싱가포르 +0.00% · 대만 +0.00% · 태국 +0.03% · 100동 −0.19% (전부 0.2% 이내)
- 캐시 무효화: `sw.js` `ml-v4.2.2`, `index.html`·`styles.css`·`app.js` `?v=4.2.2`, `VERSION = 'v4.2.2'`
- **라이브 검증(390×844, v4.2.2)**: 국내주식 8종목 중 NXT 상장 7종목 `NXT 애프터`·카카오 `마감`, 삼성전자 상세 `KRX 정규장 종가 174,700 / NXT 애프터 174,900 +200 / NXT 애프터 거래량 764.7만`, 세로 확대 390×844·캔버스 362×712(드래그 팬·크로스헤어 정상)·가로 회전 816×251 회전축 팬 정상·모드 전환·✕ 복귀 정상, 전체화면 헤더 실시간 갱신, 차트 현재가 점선·Y축 배지 렌더링(픽셀 검사), 환율 17행 순서·값 일치, **JS 오류 0건**

## v4.2.0 RSI·MACD 하단지표 · 가로 채움 전체화면 · 실시간 경제 뉴스 (2026-12-16)

- **하단지표 RSI(14) · MACD(12, 26, 9) 추가** — 차트 보조지표 툴바가 `거래량 | 이평선 | 볼린저 | RSI | MACD` 5버튼으로 늘었고 선택은 `localStorage`(`ml.ind.1`)에 저장
  - `RSI(14)`: Wilder 방식(상승폭·하락폭 14기간 지수평활). 하단 별도 패널에 **0~100 고정 스케일**, **70 과매수(빨간 점선)·30 과매도(파란 점선)** 기준선과 50 중간선, 오른쪽 축에 70/30 눈금, 상단 범례에 현재 RSI 값(70 이상 빨강·30 이하 파랑)
  - `MACD(12, 26, 9)`: MACD선(EMA12−EMA26)·Signal선(EMA9)·**0선**·히스토그램(양수 상승색/음수 하락색), 축 눈금 0, 범례에 MACD·Signal·Hist 현재 값
  - `거래량`·`RSI`·`MACD`를 동시에 켜면 하단 서브패널을 **1~3개 세로 스택으로 분배**(패널 높이 자동 축소·최소 높이 보장, 가격 패널이 남는 높이를 차지). 세 패널 모두 차트와 **같은 봉 인덱스 범위(vi0~vi1)·같은 xOf()** 를 쓰므로 확대·축소·좌우 팬·크로스헤어가 픽셀 단위로 동기화됨
  - 하단지표를 켜면 차트 높이가 패널 수에 맞춰 늘어남(`204 + 패널수×58`px, 상세 시트는 스크롤)
- **차트 가로 채움(전체화면) 모드 `⛶`** — 봉/선·`↺` 옆 버튼. 누르면 차트 카드가 `#landRot`(rotate 90deg)로 옮겨가 **세로 화면에서도 가로 전체화면(100dvh × 100dvw)** 으로 펼쳐짐
  - 캔들·분봉/일주월년·봉/선·보조지표 5종·줌/팬/크로스헤어를 모두 같은 DOM으로 그대로 조작(넓은 폭 816×251 캔버스)
  - 회전된 화면에서도 **터치 좌표를 역변환**(`chartPoint()`: 로컬 x = clientY − rect.top, 로컬 y = rect.right − clientX)해 드래그 팬·핀치 줌·탭 크로스헤어가 회전축에 정확히 맞음. 실측: 가로 모드에서 70% 지점 탭 → 기대 인덱스 149 = 실제 크로스헤어 149
  - 콘텐츠 우측 상단 `✕` 로 즉시 상세 시트 복귀(보던 줌 위치·뷰 유지), `Esc` 로도 닫힘. 시트를 닫으면 자동 복귀
- **실시간 경제 뉴스 탭** — 하단 내비게이션을 5탭(`시장 · 관심목록 · 뉴스 · 검색 · 도구`)으로 늘리고 뉴스 화면 추가
  - **공개 RSS만 사용(가짜·하드코딩 기사 없음)**: 연합뉴스 `마켓+`·`경제`, CNBC `Finance`·`Economy`(CORS 허용 → 브라우저 직결), Cointelegraph
  - 헤드라인·출처·시간·요약 2줄 표시, `전체 · 국내 · 해외 · 코인` 필터, 누르면 새 탭에서 원문 기사(`target=_blank rel=noopener`)
  - 중복 기사 링크 제거, 최대 100건, 3분 TTL + 화면을 볼 때만 갱신, 마지막 결과는 `localStorage`(`ml.news.1`)에 캐시해 재방문 시 즉시 표시
  - CORS를 막는 피드(구글뉴스·야후·머니투데이 등)는 `rss2json` 경유로 테스트해 **실제 브라우저에서 열리는 소스만 채택**(구글뉴스는 rss2json에서도 503으로 제외)
- 캐시 무효화: `sw.js` `ml-v4.2.0`, `index.html`·`styles.css`·`app.js` `?v=4.2.0`, `app.js` `VERSION = 'v4.2.0'`
- **라이브 검증(390×844, `v4.2.0`)**: RSI 29.2·MACD Hist +245,629 실값 표시, 서브패널 3개 스택이 plot 영역에 정확히 맞음(need 360 = plotBottom 360), 가로 모드 팬·크로스헤어 좌표 일치, 복귀 후 줌 유지, 뉴스 5/5 출처 성공·87건(잘못된 링크 0건)·기사 클릭 새 탭 열림, 행 정렬 회귀 8탭 전수 0건(`tests/verify_row_layout.py` problems `[]`), JS 오류 0건

## v4.1.2 단위·금현물·계약월·검색 전수 교정 (2026-12-16)

- **농산물 9종 단위 `¢` 교정** — 옥수수·대두·밀은 `¢/bu`(부셸당 센트), 커피·설탕·면화·오렌지주스·생우·돼지는 `¢/lb`(파운드당 센트). 실제 호가가 센트인데 달러(`$`)로 100배 부풀려 보이던 문제 수정. 카카오는 `$/t` 단위가 맞음 확인. 목록·상세·차트 범례·Y축 눈금·크로스헤어 가격태그·공유 문구가 모두 같은 `¢` 단위로 일치
- **포트폴리오 원화 환산 시 센트 처리** — 농산물 9종을 포트폴리오에 담으면 `가격 ÷ 100 × 원/달러`로 환산(이전엔 100배 과대 평가). 포트폴리오 수량 단위도 선물 `계약`, 원자재 `oz·배럴·부셸·파운드·톤` 등으로 표시
- **금·은 현물 등락률·차트를 현물 시세로 교체** — `국제 금(XAU/USD)`·`국제 은(XAG/USD)` 가격·등락률·전일가·시가·고가·저가·차트를 모두 **CNBC 현물(`XAU=`·`XAG=`)과 현물 OHLC 캔들**로 연결. COMEX 선물(`@GC.1`·`@SI.1`) 등락률을 복사하던 `patchMetalChange` 제거, 금·은 상세 차트도 `금 현물`/`은 현물` 기준으로 표시(이전엔 COMEX 선물 차트). 금·은 선물(`금 선물`·`은 선물`)은 그대로 COMEX 선물 별도 종목으로 유지. gold-api는 CNBC 현물이 오기 전 빈칸용 폴백
- **선물 목록 계약월 배지** — CNBC 응답의 `onAirName`·`expiration_date`에서 실제 계약월을 파싱해 목록 각 선물 행에 작게 표시(`1월물`·`2월물`·`3월물`, 툴팁에 연도 포함). 예: WTI `1월물` vs 인베스팅닷컴 `2월물`, S&P500 선물 `3월물`. 난방유(전월 말일 만기)는 계약월 보정, 러셀2000 선물은 같은 분기물인 S&P500 선물 계약월을 따름
- **검색 별칭·우선순위** — `ymf`에 US30·DOW·다우30선물·다우지수선물 / `nqf`에 US100·NAS100·NDX·나스닥선물 / `esf`에 US500·SP500·S&P선물·에스앤피선물 / `rtyf`에 US2000·러셀선물 / `nkf`에 닛케이선물·일본선물 추가. `searchCatalog()`는 별칭 정확 일치를 티커 접두 일치보다 우선해 `US30` 검색 시 **다우 선물**이 맨 위(이전엔 미국채 30년 `US30Y`가 먼저)
- **전 종목 전수 교정** — CNBC `last_time`이 미래 시각으로 내려오던 생우·돼지 갱신 시각을 현재 시각으로 클램프, CNBC 응답에서 간헐적으로 빠지는 심볼(code:1) 1회 재요청, 코인 소수점 표시 일치(테더 `1,365.0원` 1자리 유지·도지 상세 2자리·등락 소수점), 금·은 현물의 부정확한 52주 통계 숨김
- 캐시 무효화: `sw.js` `ml-v4.1.2`, `index.html` `?v=4.1.2`
- 라이브 검증(390×844): `screenshots/v412-futures-390x844.png`(농산물 `¢` 단위·계약월 배지), `screenshots/v412-search-390x844.png`(`US30` → 다우 선물 최상단), `v412-gold-390x844.png`·`v412-corn-390x844.png`(현물·센트 상세), `tests/verify_row_layout.py` 통과(행 정렬·플래시 기하 문제 0), JS 오류 0건

## v4.1.1 차트 줌 품질 수정 (2026-12-16)

- **확대·축소에 따라 봉 너비·심지 굵기 자동 조절** — 봉 한 칸 폭(`barStep = plotW/보이는 봉 수`) 기준 `bodyW = clamp(round(barStep×0.68), 1, 28)`px, 심지 `1 → 1.4 → 2px`. 최대 확대 시 10봉(약 18px 몸통), 최대 축소 시 봉 한 칸이 1.2px보다 좁아지지 않게 제한하고 1px 몸통까지 항상 표시(기존에는 120봉 일봉 기본 화면에서 몸통이 아예 안 그려졌음)
- **Y축 자동 상하 간격(Auto Y-Scale)** — 지금 보이는 인덱스 범위의 봉 고·저가 + 켜진 이평선·볼린저만으로 8% 여백 계산. 분봉에서 **전일 종가가 Y축 최소값을 잡아먹어** 확대·팬을 해도 봉이 납작하게 찌그러지던 문제 수정(전일 종가선은 화면 안에 들어올 때만 보조선으로 표시)
- 거래량 하단 패널도 보이는 구간 최대 거래량·현재 봉 너비로 함께 스케일
- 팬·줌 중 상단 OHLC 범례도 화면에 보이는 가장 오른쪽 봉 기준으로 갱신
- 캐시 무효화: `sw.js` `ml-v4.1.1`, `index.html` `?v=4.1.1&b=2`

## v4.1 업그레이드 (2026-12-16)

- **선물 탭 대폭 확장(5 → 33종)** — `지수 선물`(S&P500·나스닥100·다우·러셀2000·닛케이225) `에너지·금속`(WTI·브렌트·천연가스·휘발유·난방유·금·은·구리·백금·팔라듐) `농산물`(옥수수·대두·밀·커피·설탕·면화·카카오·오렌지주스·생우·돼지) `국채·통화`(미국채 30·10·5·2년·달러인덱스·유로·엔·파운드 FX) 4개 그룹. **전 심볼을 CNBC Quote·Yahoo로 실제 값·OHLC 캔들이 나오는지 먼저 테스트한 뒤 등록**(가짜 수치 없음). 원자재 탭의 WTI·브렌트·천연가스·구리는 같은 선물 심볼을 공유하고, 금·은은 현물(cmd)과 선물(fut)을 구분
- **차트 주기 개편** — `분봉 1·3·5·15·30·60·120·240분` + `일·주·월·년봉`. 기존 기간(1D/1W/1M/3M/1Y) 탭은 없앴고, 마지막 선택 주기를 기억(기본 일봉)
  - 업비트 `minutes/{1,3,5,15,30,60,240}`·`days`·`weeks`·`months` 직접 호출, 120분봉은 60분봉 2개 병합
  - 빗썸 `1m/3m/5m/10m/30m/1h/4h/24h` (+15분=5분×3, 120분=60분×2 병합)
  - CNBC bars `1M/5M/30M/1H/1D/1W` (+3분=1분×3, 15분=5분×3, 120분·240분=60분×2·×4 병합, 월·년=일봉 병합)
  - 네이버 분봉(1분) → 3·5·15·30·60·120·240분 병합, 일봉 → 주·월·년 병합 / Yahoo `1m~60m`·`1wk`·`1mo`
  - 월·년봉은 **연/월 경계에서 정확히 OHLCV 병합**(시가=첫 봉, 고가=max, 저가=min, 종가=마지막 봉, 거래량=합)
- **보조지표 3종 토글**(`localStorage` 저장) — `거래량`(상승 빨강/하락 파랑 반투명 막대, 하단 별도 패널·거래량 없는 종목은 자동 숨김+안내), `이평선`(MA5 노랑·MA20 파랑·MA60 보라 + 값 범례), `볼린저밴드`(20,2 상·중·하단, 밴드 음영). 줌·팬·크로스헤어와 충돌 없이 다시 그림
- **분봉 X축에 날짜 병기** — 여러 날에 걸친 분봉은 `12/16 17:00`처럼 날짜를 함께 표시
- **도구 탭** — ① `시장 심리`: 크립토 공포·탐욕 지수(alternative.me) 반원 게이지 + VIX(CNBC) 구간 표시 ② `주요 경제 일정`: 미국 FOMC·CPI·비농업고용·PCE와 한국은행 금통위를 **공식 일정(federalreserve.gov·BLS/OMB·한국은행) 그대로 KST 환산**해 D-Day·중요도(★)로 표시, 더 보기 ③ `내 포트폴리오`: 종목·수량·평단가 입력 → 실시간 시세·환율로 원화 평가금액·손익·수익률 계산(+물타기 계산기), 전부 기기 저장 ④ `개인정보처리방침`·`투자 유의·면책` 모달(플레이스토어 심사 대비)
- **행 정렬 강화** — 가격 칸을 130px 고정해 자릿수가 바뀌어도 스파크라인 위치가 흔들리지 않음
- 캐시 무효화: `sw.js` `ml-v4.1.0`, `index.html` `?v=4.1.0&b=6`

## v4.0 업그레이드 (2026-12-16)

- **차트 형식 2종 전환: 봉차트(캔들스틱) ↔ 선차트(라인/에어리어)** — 상세 차트 우측 상단 `봉 | 선` 토글, 기본값 **봉차트**, 선택은 `localStorage`에 저장
- **진짜 OHLC 캔들 데이터** — 업비트 캔들 API(코인), CNBC bars API(해외 지수·선물·미국주식·환율·금리·COMEX 귀금속·국내 지수), 네이버 금융 차트 API(국내 주식), Yahoo Finance(검색으로 추가한 종목). 교차환율(100엔/원·유로/원·위안/원)은 두 기초 통화의 실제 OHLC를 조합해 계산
- **줌·팬·크로스헤어** — 마우스 휠/드래그/호버, 터치 핀치 줌/한 손가락 팬/탭 크로스헤어(고정), 더블탭·↺ 초기화. 크로스헤어 시 시가·고가·저가·종가·시각 표시
- **실시간 마지막 봉** — 시세가 갱신될 때마다 차트의 **마지막 봉(시가/고가/저가/종가)·선차트 끝점만** 갱신. 스크롤·줌 위치는 유지(데이터를 다시 불러와도 뷰를 보존). 일봉·주봉은 체결가 한 점으로 봉을 만들지 않고 조용히 새 데이터를 다시 불러옴
- **실시간 가격 변동** — 현재가가 바뀔 때 상승/하락 **가격 플래시** 애니메이션
  - 코인: 업비트 **WebSocket**(`wss://api.upbit.com/websocket/v1`) 직접 연결 → 체결가 수신 즉시 현재가·등락률·마지막 봉 갱신, 끊기면 자동 재연결(1.5초→최대 30초 백오프), REST는 30초 보험용
  - 해외 지수·선물·환율·금리·미국주식·귀금속: CNBC Quote **약 1.9초 무음 폴링**(보이는 목록+열린 상세 종목만 묶어 요청, 실패 시 지수 백오프)
  - 국내 주식·지수: 열린 상세 종목을 `r.jina.ai` 프록시 우선순위로 장중 약 3.2초 폴링(분당 20회 한도 보호를 위해 그동안 목록 폴링·스파크 폴링은 양보)
- **OHLC 미제공 종목 폴백** — 캔들을 전혀 못 구한 종목만 선차트로 자동 전환하고 사유 표시(가짜 OHLC 생성 금지)
- **PWA** — `sw.js` 캐시 버전 `ml-v4.0.2`로 올려 기존 접속자도 즉시 새 버전 수신

## 기능

**앱 셸**
- 상단: 앱 타이틀 · LIVE 인디케이터 · KST 시계 · 검색 · 새로고침
- 카테고리 탭(가로 스크롤): ⭐ 관심종목 · 📊 지수 · 📈 선물 · 🏢 주식 · 🛢️ 원자재 · 💱 환율 · 🪙 암호화폐 · 🏦 채권
- 하단 고정 내비게이션(시장 · 관심목록 · 뉴스 · 검색 · 도구), `env(safe-area-inset-bottom)` 대응
- PWA: `manifest.webmanifest` + 아이콘(192/512/maskable/apple-touch) + 서비스워커 → 주소창 없는 standalone 실행

**시세 목록**
- 종목명 · 티커 · 시장 배지 · 장 상태(장중/마감/선물/24시간) · 현재가 · 등락폭 · 등락률 배지 · 미니 스파크라인
- 국내 주식·지수는 **네이버 금융(한국거래소 기준)**, 해외는 CNBC, 코인은 업비트 WebSocket/빗썸

**통합 검색**
- 카탈로그 87종목: 한글·영문·티커·**초성**(예: `ㅅㅅㅈㅈ`) 즉시 필터
- **국내 전 종목 4,329개**(KOSPI·KOSDAQ·ETF) 이름/코드/초성 검색 → 실시간 시세까지 표시
- 목록에 없는 해외 종목·ETF·지수·코인은 **Yahoo Finance 검색**으로 조회 후 관심종목에 추가

**종목 상세(바텀시트)**
- 현재가·등락·장 상태, 일중 저가~고가 변동폭 바
- **주기 선택 차트** — 분봉 `1·3·5·15·30·60·120·240분` + `일·주·월·년` — 봉차트/선차트 전환, 거래량·이평선·볼린저·**RSI(14)·MACD(12,26,9)** 토글, 줌·팬·크로스헤어, 전일 종가 기준선, **가로 채움 전체화면(⛶)**
- 전일 종가·시가·고가·저가·거래량·52주 최고/최저·출처·갱신 시각
- 관심종목 ⭐ 토글, 코인은 김치프리미엄·달러 환산, 금·은은 1g·1돈 환산

**실시간 경제 뉴스**
- 연합뉴스·CNBC·Cointelegraph RSS 헤드라인·출처·시간·요약, `전체·국내·해외·코인` 필터, 원문 새 탭
- 3분마다 조용히 갱신(뉴스 탭을 보고 있을 때만), 마지막 결과 기기 캐시

**AI 종합 분석 (v4.4.0)**
- 종목 상세의 `🤖 AI 종합 분석` — 밸류에이션·추세·과열·뉴스 4항목 각 100점 + 종합 점수, 리포트 PNG 공유

**📅 증시 캘린더 (v4.5.0)**
- 하단 `캘린더` 탭 — 하루 4회 자동 수집되는 경제 일정(ForexFactory) + 공식 확인 일정(한국거래소·한국은행·연준·BLS)
- 필터 `전체·중요·미국·한국·기타`, 날짜별 그룹, `발표 시각(KST)·국기/통화·중요도 ★·이전/예상/실제`

**도구/설정**
- 탭 순서 편집(↑↓·기본값 초기화) — **시장 화면 `⇅ 순서 편집`에서도** 상단 탭 순서를 `◀ ▶`로 바로 바꾼다, 종목 순서 편집(시장·관심목록 ↑↓), 📲 홈 화면에 추가(원클릭 설치·환경별 안내)
- 시장 심리(공포·탐욕·VIX), 주요 경제 일정 요약 3건 → 캘린더 탭, 내 포트폴리오·물타기 계산기, 개인정보처리방침·면책 안내
- 📋 단톡방 공유 문구 복사(브리핑 텍스트 생성, 실패 시 직접 복사 창)
- 등락 색상: **한국식(▲빨강)** ↔ 글로벌(▲초록)
- 자동 갱신: 3초 / 5초 / 10초 / 수동 (CNBC 2초 실시간·WebSocket은 자동 모드에서 상시)
- 테마: 다크 ↔ 라이트
- 관심종목 기본값 복원, 앱 설치 안내, 데이터 출처 고지

## 실시간 업데이트 방식

| 대상 | 실시간 방식 | 주기/특징 |
| --- | --- | --- |
| 코인 원화 (BTC·ETH·XRP·SOL·DOGE·USDT) | **업비트 WebSocket** `wss://api.upbit.com/websocket/v1` (ticker) | 체결가 수신 즉시. 연결 끊김 시 1.5→3→5→…→30초 백오프 자동 재연결, 백그라운드에서 닫고 복귀 시 즉시 재연결. WS 비정상 시 업비트 REST(3초)→빗썸 폴백 |
| 해외 지수·선물·환율·금리·미국주식·귀금속 | CNBC Quote **빠른 무음 폴링** (CORS 허용) | 약 1.9초 주기, 화면에 보이는 목록+열린 상세 종목에 필요한 심볼만 묶어 1회 요청(약 10~15KB). 실패 시 1.9→3.8→…→15초 백오프 |
| 국내 주식·지수 | 네이버 금융 폴링 (`r.jina.ai` 프록시 경유) | 목록 10~20초. 상세 종목 열면 장중 약 3.2초 우선 폴링(프록시 분당 20회 한도 보호를 위해 목록 폴링 양보), 휴장 중 12초 |

> 한계: 국내 주식·지수는 네이버 금융 API가 브라우저 CORS를 막고 공개 WebSocket도 없어 `r.jina.ai` 프록시를 거칩니다. 프록시 분당 20회 제한 때문에 국내 종목은 1~2초 실시간이 불가능해 장중 상세 종목 약 3.2초가 현실적 최대치이며, 프록시가 막히면(429/401) 지수는 CNBC 폴백, 주식은 직전 정상값 유지 후 백오프 재시도합니다. 코인 WebSocket도 업비트 측 연결 제한(429)에 걸리면 자동으로 REST 폴백으로 버팁니다.

## 데이터 출처

| 대상 | 1순위 | 폴백 |
| --- | --- | --- |
| 국내 지수·주식 시세 | 네이버 금융 polling (`r.jina.ai` 경유) | 지수는 CNBC(폴백), 주식 차트는 Yahoo |
| 해외 지수·선물·환율·금리·미국 주식 | CNBC Quote API (CORS 허용, 2초 폴링) | Yahoo 스파크 |
| 코인 원화 | 업비트 WebSocket 실시간 → 업비트 REST(30초) | 빗썸 개별 시세 |
| 코인 달러·김치프리미엄 | 코인베이스 `/stats` | – |
| 금·은 현물 | CNBC 현물(XAU=·XAG=) 가격·등락·차트, 폴백 gold-api | – |
| 차트 OHLC — 코인 | 업비트 캔들 API (1·3·5·15·30·60·240분/일/주/월) | 빗썸 candlestick, 장기봉은 Yahoo |
| 차트 OHLC — 해외·선물 | CNBC bars API (1·5·30분/1시간/일/주, CORS 허용) | Yahoo chart |
| 차트 OHLC — 국내 지수 | CNBC bars API (`.KS11`·`.KQ11`·`.KS200`) | 네이버 차트 API |
| 차트 OHLC — 국내 주식 | 네이버 차트 API (`api.stock.naver.com`, `r.jina.ai` 경유, 1분봉 병합) | Yahoo chart |
| 시장 심리 | alternative.me 공포·탐욕, CNBC VIX | — |
| 경제 뉴스 | 연합뉴스 마켓+·경제 RSS, CNBC Finance·Economy RSS, Cointelegraph RSS (막히는 피드는 rss2json 경유) | — |
| 경제 일정 | ForexFactory 주간 일정 JSON(`nfs.faireconomy.media`, GitHub Actions가 하루 4회 `data/calendar.json`으로 커밋) | `data/official.json`(한국거래소·한국은행·연준·BLS 공식 확인) |
| 차트 OHLC — 교차환율 | CNBC bars 조합 계산 | Yahoo chart |
| 차트 OHLC — 검색 추가 종목 | Yahoo chart (`r.jina.ai` 경유) | 선차트(종가) 폴백 |

- 김치프리미엄 = (원화가 ÷ (달러가 × 원/달러) − 1) × 100
- 100엔/원 = 100 × (USD/KRW) ÷ (USD/JPY), 유로/원 = EUR/USD × USD/KRW, 위안/원 = (USD/KRW) ÷ (USD/CNY)
- 금 1g = ($/oz × 원/달러) ÷ 31.1034768, 1돈 = 3.75g
- 미국채 금리는 %로 표시하고 등락은 bp(1bp = 0.01%p)로 표기

## 안정성 설계

- **소스별 잠금 + 지수 백오프**: 실패 시 4→8→16→최대 60초로 간격을 늘리고 성공하면 원복
- **프록시 큐**: `r.jina.ai`(분당 20회 제한)로 가는 요청은 직렬 처리 + 380ms 간격, 429를 만나면 25초, 401/403은 60초 쿨다운 후 재시도
- **로컬 캐시**: 마지막 시세·스파크라인을 `localStorage`에 저장해 재방문 시 즉시 표시 후 갱신
- **지연 폴백**: 국내 지수가 막히면 CNBC, 업비트가 막히면 빗썸으로 자동 전환
- 화면이 백그라운드면 폴링·WebSocket 중단, 복귀 시 즉시 갱신·재연결
- 실패해도 직전 정상값 유지 + 상태 표시줄에 `지연 · 재시도 중`

## 파일

- `index.html` — 화면 구조, PWA 메타
- `styles.css` — 다크/라이트 토큰, 모바일 우선 레이아웃, 가격 플래시·차트 스타일
- `app.js` — 데이터 수집·보정·렌더링·캔버스 차트·WebSocket·검색·공유 문구
- `data/krx.json` — 국내 종목 검색 인덱스(4,329종목, 지연 로드)
- `data/calendar.json` — 증시 캘린더(자동 수집 결과 · `updatedAt`·`events`)
- `data/official.json` — 공식 확인 일정(4개 언어 제목·설명) · `tools/build_official.py`로 재생성
- `tools/fetch_calendar.py` — FF 주간 일정 → KST 변환·공식 일정 병합(표준 라이브러리)
- `.github/workflows/update-calendar.yml` — 하루 4회 자동 갱신(커밋·푸시). **저장소에 올리려면 GitHub 웹에서 한 번 만들어야 한다**(아래 '증시 캘린더 자동 갱신 켜기'). 사본: `deploy/update-calendar.workflow.yml`
- `manifest.webmanifest`, `sw.js`, `icons/` — PWA
- `tests/shot.html` — 390×844 미리보기 하니스(`?q=open=btc`, `?q=nav=search`, `?q=nav=news`)
- `tests/logic_check.py` — quickjs로 봉 병합·이평·볼린저·일정·표기 로직 검증
- `tests/probe_*.py` — CNBC·Yahoo 선물 심볼 사전 검증 스크립트
- `tests/verify_v4.py` — v4 차트·실시간 검증 스크립트
- `screenshots/` — 검증 스크린샷

## 배포

GitHub Pages, branch `main` / root. 정적 파일만 있으므로 빌드 단계가 없습니다.

```bash
cd projects/chartlive-site && git add -A && git commit -m "update" && git push
```

푸시 후 1~2분이면 반영됩니다. `index.html`의 `app.js?v=…` 쿼리와 `sw.js`의 `VERSION`을 함께 올리면 기존 접속자도 즉시 새 버전을 받습니다.

> 2026-12-17 조직 저장소 **`chartlive/chartlive.github.io`** 로 이전했습니다. Pickle의 GitHub 연결은 이 저장소에 admin 권한이 있어 **푸시와 Pages API가 모두 동작**합니다(워크플로 권한은 여전히 없어 `.github/workflows/` 파일만 웹에서 한 번 만들어야 합니다).
> Pages는 branch `main` / root (legacy) 로 켜져 있습니다.

### 증시 캘린더 자동 갱신 켜기 (워크플로 1회 등록)
GitHub App 토큰에는 `workflows` 권한이 없어 `.github/workflows/` 파일은 **push 로 올릴 수 없다**.
저장소 웹에서 한 번만 만들면 그 뒤로는 Actions 가 알아서 하루 4회 커밋한다.

1. https://github.com/chartlive/chartlive.github.io → **Add file → Create new file**
2. 파일 이름: `.github/workflows/update-calendar.yml`
3. 내용: `deploy/update-calendar.workflow.yml` 전체를 붙여넣고 **Commit changes**
4. Actions 탭 → `증시 캘린더 자동 갱신` → **Run workflow** 로 한 번 수동 실행해 확인

그 전까지도 `data/calendar.json` 은 이번 배포에 실제 응답으로 채워 두었고, 앱은 그 파일을 그대로 읽는다.
자동 갱신을 켜지 않아도 `↻ 새로고침` 은 동작하지만(같은 파일 재요청) 새 일정은 오지 않는다.

### 패치·공지 규칙
- 공지사항은 일반 사용자가 체감하는 큰 기능 변화만 4~5건으로 짧게, 4개국어로 올린다 — 사소한 버그·픽셀 조정·개발 용어(워커 버전·정규식·KV·API명 등)는 공지에 쓰지 않는다.

### 루트 도메인 호환
- 모든 자산 경로가 상대경로(`./`)라 루트 도메인(`https://chartlive.github.io/`, `https://<프로젝트>.vercel.app/`)과 하위 경로(`https://<계정>.github.io/<저장소>/`)에서 똑같이 동작합니다.
- `manifest.webmanifest`의 `id`·`start_url`·`scope`도 `"./"`(상대)라 루트에서는 `/`, 하위 경로에서는 `/<저장소>/` 로 해석됩니다.
- Vercel 배포(로그인 필요): `vercel deploy --prod --project <프로젝트명> --create-if-missing --yes` — `.vercelignore`로 `tests`·`screenshots`·`.tmp`는 업로드하지 않습니다.

## 검증 기록

### v4.2.2 (2026-12-16)
- **NXT 배지·상세 비교**: 네이버 `overMarketPriceInfo` 실시간 파싱(AFTER_MARKET/PRE_MARKET + OPEN/CLOSE), NXT 시세를 현재가로 사용하고 정규장 종가는 기기에 기록(`ml.krxclose`). 카카오처럼 NXT 시간외 데이터가 없는 종목은 `마감` 유지, 15분 지난 시세·주말·세션 밖은 배지 미표시
- **차트 확대 2모드**: 세로 `⛶`(100vw×100dvh)·가로 `⟳`(rotate 90deg) — 라이브 390×844에서 세로 캔버스 362×712, 가로 816×251, 드래그 팬·크로스헤어·모드 전환·`✕` 복귀 정상, 시트 복귀 후 카드 1개·차트 높이 204px 복원
- **전체화면 현재가 헤더·차트 현재가 점선**: 헤더 25px 현재가가 폴링마다 갱신(1,734.10 → 1,734.37), Y축 배지 픽셀 검사(상승 빨강 2,270px)로 렌더 확인, 크로스헤어 시 배지 숨김
- **환율 13종 네이버 대조**: 전 항목 0.2% 이내 일치(최대 100동 −0.19%), 목록 17행 지정 순서대로

### v4.2.0 (2026-12-16)
- **지표 로직**: `quickjs`로 `rsiOf`·`emaOf`·`macdOf`를 파이썬 Wilder 참조 구현과 120봉 전 구간 대조 → 불일치 **0건**(RSI·EMA12·MACD·Signal·Hist 모두 소수 9자리까지 일치), 계산은 `tests/logic_check.py` 계열 스텁에서 로드 확인
- **하단지표(라이브 390×844)**: BTC 일봉 200봉에 `거래량+RSI+MACD` 동시 활성 → 서브패널 3개(높이 46px)·가격 패널 196px·캔버스 378px, `need(360) = plotBottom(360)` 로 겹침 0. 범례 실제 값 `RSI(14) 29.2 / MACD −6,874,436 / Signal −7,120,065 / Hist +245,629`. RSI만 켜면 패널 1개(57px), MACD만 켜도 정상. 라이트 테마에서도 기준선·라벨 판독 확인
- **가로 채움(라이브 390×844)**: `⛶` → `#landOv` 표시, 캔버스가 화면 기준 **816×251**(가로 폭 753px 플롯)로 확장, 회전 좌표 역변환으로 드래그 팬(`a 79.5 → 65.16`)·70% 지점 탭 크로스헤어(기대 149 = 실제 149) 일치, `✕` 복귀 후 상세 시트에 카드 1개·줌 위치 유지·JS 오류 0
- **뉴스(라이브)**: 5개 출처 모두 성공(87건, 중복 제거 후), 카테고리 필터 `국내 20 / 해외 57 / 코인 10`, 제목·링크 누락 0건, 기사 클릭 시 새 탭 열림, `ml.news.1` 캐시 저장·복원 확인
- **회귀**: `tests/verify_row_layout.py` 8개 탭(지수 15·선물 34·주식 18·원자재 6·환율 8·코인 6·채권 5·관심 8행) 상승/하락 플래시 전수 → `problems []`, 세로 줌/팬/리셋·탭 전환 정상, `window.__errs` 빈 배열
- **검증 환경 한계(그대로)**: 샌드박스 공용 IP가 `r.jina.ai` 401·업비트 WS 429를 받아 국내 시세 폴링과 업비트 실시간이 막혔다(스크린샷의 코인 차트는 빗썸 폴백 `빗썸 캔들 · 일봉`). 사용자 회선에서는 업비트·네이버가 1순위로 동작한다

### v4.1.0 (2026-12-16)
- **선물 심볼 사전 검증**: 후보 60여 개를 실제 호출해 값·OHLC·거래량이 오는 33종만 등록. CNBC에서 미국 외 지수선물(유로스톡스·DAX·항셍·코스피200)은 공개 시세가 없어 제외(가짜 값 금지)
- **주기 전환 실측(라이브 390×844)**: BTC `1분 200개(업비트/빗썸)·60분 200개·120분 100개(60분 병합)` / 코인 `일 200·주 30·월 8(빗썸 200일 한도)·년 10(Yahoo 보충)` / 삼성전자 `일 177·주 262·1분 1012·15분 115(네이버)` / 미국채10년 선물 `5분 262·15분 261(병합)·일 181·월 120(CNBC)` — 모두 실제 OHLC·거래량
- **보조지표**: 거래량·이평선(5/20/60)·볼린저(20,2) 켠 60분 차트 렌더링, 범례 값(MA5/MA20/MA60·거래량) 표시 확인
- **행 정렬**: 선물 34행 가격을 ±0.37% 변동시켜 플래시 34회 발생 → 행 높이·가격 칸 폭·스파크라인 위치 변화 **0건**(`changed:0`)
- **도구 탭**: 공포·탐욕 6(극단적 공포)·VIX 25.40(경계), 경제 일정 6건 D-Day/★ 표시, 포트폴리오 실제 클릭으로 SK하이닉스 3주 추가 → 평가금액·손익 합계 자동 반영, 개인정보처리방침 모달 표시 확인
- 콘솔·런타임 오류 0건(`window.__errs` 빈 배열)
- 스크린샷: `v41-futures-390x844.png`, `v41-chart-ind-390x844.png`, `v41-tf-1m-390x844.png`, `v41-tf-120m-390x844.png`, `v41-tools-390x844.png`, `v41-tools-pf-390x844.png`
- **검증 환경 한계**: 샌드박스 공용 IP가 업비트 REST에 429를 줘 1분봉 1회만 성공하고 나머지는 빗썸 폴백으로 검증했다(코드 경로는 업비트→빗썸→Yahoo 순). 사용자 회선에서는 업비트가 1순위

### v4.0.2 (2026-12-16)
- **버그 수정: 실시간 갱신(가격 플래시) 때 행 정렬이 깨짐** — 제보 `[#86160] 갱신될때 정렬이 깨지는 현상`, `[#86172] 다른애들도 그래`
  - 원인: 플래시 규칙 `td.fl-up, b.fl-up, span.fl-up{ display:inline-block; }` 가 가격 요소의 `.px{ display:block }` 을 덮어써, **상승(▲) 갱신 순간에만** 현재가와 등락이 한 줄로 붙고(`.chg` 가 `inline-flex` 라 나란히 흐름) 가격 칸 폭·스파크라인 위치·행 높이까지 늘어났다. 하락(▼) 갱신은 해당 규칙이 없어 정상 → “어떤 행만 가끔 깨져 보이는” 증상. 실측: 라이브에서 `fl-up` 중 `.px` computed display `inline-block`, 행 높이 61→86.4px, 가격 칸 96→213px
  - 수정: ① 플래시는 **배경색만** 바꾸도록 display 규칙 삭제(+`.px/.d-px` 는 플래시 중에도 `block` 고정 규칙 추가), ② `.r-price` 를 `flex-direction:column; align-items:flex-end` 로 세로 2줄 고정 + `.px/.chg` `white-space:nowrap`, ③ 목록 그리드 가격 열을 `minmax(120px, max-content)` 로 고정해 값이 바뀌어도 칸 폭·스파크라인 위치·행 높이가 불변. 목록·검색 결과(`.row.plain`)·상세 시트 모두 적용(전 탭 공통 CSS)
  - 캐시 무효화: `app.js` v4.0.2, `index.html` `?v=4.0.2`, `sw.js` `ml-v4.0.2`
- **검증 (`tests/verify_row_layout.py`, 라이브 390×844)**: 지수·선물·주식·원자재·환율·암호화폐·채권·관심종목 8개 탭의 전 행에 상승/하락 플래시를 실제로 발생시켜(각 63회) `세로 2줄 유지 / 가격 칸 오른쪽 정렬 / 칸 폭·행 높이·스파크라인 위치 불변 / .px display=block` 확인 → 문제 0건. 실제 시세 갱신 관찰(코인 12초 64회·선물 6초 15회·환율 6초 4회 플래시 샘플, 총 164행 검사)도 문제 0건. 상세 시트 가격 플래시 12회 이상 없음. 콘솔·런타임 오류 0건
- 스크린샷: `screenshots/v4-crypto-fixed-390x844.png`(코인 탭 6행 동시 플래시), `v4-fixed-stk/fut/search/sheet-390x844.png`
- 참고: v4.0.1은 가격 열을 112px로 잡았으나 비트코인 등락 문자열(110~113px)이 경계에 걸려 1px 흔들려 120px로 확정

### v4.0.0 (2026-12-16, 커밋 `836dd23` 이후)
- **로컬 390×844**: 전 종목 62개 1D 차트 + 대표 20종목×4기간(1W/1M/3M/1Y) 80건 모두 실제 OHLC 캔들 로드 확인
  - 업비트 캔들 10분/4시간/일/주봉, CNBC bars 5분/30분/일봉(해외·국내 지수·COMEX), 네이버 분봉·일봉, CNBC 조합 교차환율
- 차트 조작: 봉/선 전환, 마우스 호버·탭 크로스헤어(시가·고가·저가·종가·시각), 휠 줌, 드래그 팬, 핀치 줌, 더블탭·↺ 초기화 모두 동작. 뷰 이동 후 실시간 갱신에도 뷰가 유지됨
- 코인 실시간: 업비트 WebSocket(`wss://api.upbit.com/websocket/v1`) 실체결 수신 → 현재가·등락률·가격 플래시·마지막 봉(시가/고가/저가/종가) 갱신 확인. 오프라인→온라인 시 자동 재연결 확인
- CNBC 2초 폴링: 나스닥100 선물 현재가 26253→26254, USD/KRW 1349.49→1349.44 등 실시간 반영·마지막 봉 갱신(차트 뷰 유지) 확인
- **라이브 URL 390×844 (`tests/verify_v4.py`)**: `v4-candle-390x844.png`·`v4-line-390x844.png`·`v4-main-390x844.png` 저장. 재방문 기준 콘솔 오류 0건, 실패·CORS·429 0건 (`window.__errs` 빈 배열)
- **검증 환경 한계(솔직히)**: 샌드박스 공용 IP는 ① `r.jina.ai`에 401(IP 평판 차단)을 주므로 국내 시세·차트 프록시 응답만 같은 업스트림 본문으로 대체해 검증했고(표시된 값은 실제 네이버 응답), ② 업비트가 `https://dannyyoon7.github.io`(이전 주소) origin에 간헐적으로 WS 429를 주어 첫 방문 시 1회 429 후 빗썸 WebSocket·빗썸 캔들로 자동 우회되는 것을 확인했다(스크린샷의 코인도 빗썸 폴백 경로로 표시됨). `localhost` origin 테스트에서는 업비트 WS·REST·캔들 직결이 0오류로 동작했다. 실제 사용자 회선에서는 업비트가 1순위로 쓰이고, 막히면 자동으로 빗썸으로 넘어간다

### v3.1.2 (2026-12-16)
- 390×844 뷰포트에서 8개 탭 전환, 검색(한글·초성·코드), 상세 시트, 기간 전환(1D/1W/3M), 관심종목 토글, 공유 문구 복사, 테마·색상 전환 실제 클릭으로 확인
- 콘솔 런타임 오류 0건(`window.__errs` 비어 있음)
- PWA: 서비스워커 등록·활성·페이지 제어 확인, 매니페스트 200

> 시세는 참고용입니다. 투자 판단과 책임은 본인에게 있습니다.

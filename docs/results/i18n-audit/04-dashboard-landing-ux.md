# 04. 대시보드 + 랜딩 + 서비스 사용자 문구 영어화 감사

범위: 대시보드, 랜딩(site/), 서비스가 모델 답 밖에서 내는 사용자 문구, 최상위 사용자 문서. 읽기 전용 감사(저장소 파일 수정 없음, 서비스·게임 실행 없음).
표기: `[관찰]` = 이 PC에서 파일을 읽거나 스크립트로 센 것. `[미검증]` = 추정 또는 실행해 보지 않은 것.
세는 법: "문자열 리터럴"은 주석·docstring을 뺀 코드 속 따옴표/백틱 문자열 중 한글이 든 것(AST 또는 토큰 스캔). 주석·docstring은 따로 적는다.

---

## A. 대시보드

### A-1. 한글 문자열 인벤토리 `[관찰]`

| 파일 | 한글 든 코드 문자열 리터럴 | 그중 `${}` 보간 템플릿 | 주석만 한글인 줄 | 비고 |
|---|---|---|---|---|
| dashboard/index.html | 약 16개 텍스트/속성 | 0 | - | 정적. title, 배지, 테마 버튼, `aria-label`, 하단 줄, `noscript`, `<html lang="ko">` |
| dashboard/app.js (3491줄) | 815 (고유 704) | 169 | 271 | 동적(JS). 사전형 상수 약 45개(`VIEWS`, `ERRORS`, `TOOL`, `CAT_NAME`, `FIELD_NAME`, `NPC_KIND` 등) |
| dashboard/providers.js (1238줄) | 223 (고유 203) | 25 | 117 | `BADGE`, `DESC`, `REASON`, `API_ERR`, `LOGIN_ERR`, `FETCH_ERR` 등 코드 -> 문구 표 |
| dashboard/usage.js (343줄) | 52 | 20 | 33 | `MSG` 표 |
| dashboard/playground.js (916줄) | 204 | 26 | 84 | `EXAMPLES`(한국어 예시 질문 3개), `STATE_TEXT`, `ROUTE_ERR` |
| 합계 (HTML 제외) | 약 1,294 | 약 240 | | 한글 글자 약 12,800자 |
| dev_mock.py (2099줄) | 한글 줄 469 | 3 | | 가짜 API 데이터. 영어 시나리오 없음 |
| README.md (dashboard) | 한글 줄 151 | | | 개발 문서 + 용어집(`## 용어집`) |

서버가 내려주는 한글(대시보드 화면에 그대로 닿는 것)은 A-5와 B에서 따로 센다.

### A-2. i18n 장치 유무 `[관찰]`

- `grep lang|locale|i18n` 결과: 대시보드에는 번역 장치가 **없다**. 언어 관련은 `index.html`의 `<html lang="ko">` 하나, `app.js:2955-2956`의 `toLocaleString('ko-KR')` 두 곳뿐이다.
- 사용자 설정은 이미 브라우저 `localStorage`에 둔다: `wowf-faction`(테마), `wask.devmode`, `wowf-theme`. 서비스는 이 값을 모른다.
- pywebview 창은 `private_mode=False` + `storage_path`(쓰기 위치 아래 `webview/`)라서 `localStorage`가 실행 사이에 이어진다(`app_window.py:3,70`).
- 랜딩에는 이미 언어 자동 선택이 있다(`tools/site/langsel.js`: `?lang=` > 저장값 `wask.lang` > `navigator.languages`). 대시보드와 같은 방식(브라우저 localStorage + navigator)이다.
- 애드온은 `WowAskDB.lang`(ko|en|nil=자동, 자동이면 클라이언트 로케일이 koKR일 때만 ko)이고 번역 키가 **한국어 원문**이다(`A.L("원문")` -> `A.EN` 표). 서비스는 이 값을 받지 못한다.
- 서비스는 이미 질문 프레임의 `locale`(= 와우 클라이언트 `GetLocale()`, 예 `koKR`)을 받는다(`claude_runner.py:307`, `Query.lua:186`). 하지만 이것은 **게임 데이터(이름)의 언어**이고(`apply_locale`: koKR이면 `refill_ko`, 아니면 `strip_ko`), 애드온 UI 언어 설정(`/wask lang`)과 다를 수 있다. 서비스가 애드온 UI 언어를 알 방법은 현재 없다.

### A-3. 형식(날짜/숫자/기간/통화) `[관찰]`

- 시각: `HH:MM:SS`, `HH:MM`을 `Date`의 getHours/padStart로 직접 만든다(`app.js:344-352`, `providers.js:109,126`). 언어 중립이라 그대로 둬도 된다.
- 날짜: `usage.js:71`은 `M/D HH:MM`. 언어 중립(영어에서도 "12/15"는 월/일 순서가 미국식과 같다). 그대로 둬도 된다.
- 통화: `$`와 USD만 쓴다(`app.js:362`). `원`, `KRW`, `₩`은 코드에 없다(주석에만 "원문"). 변경 불필요.
- 숫자: `toLocaleString('ko-KR')`는 두 곳(`app.js:2955-2956`, 글자 수). 나머지는 `toFixed(1)`로 만든 소수.
- 단위 접미사가 문자열에 붙은 곳: `${값}초/분/시간/일/개/건/회/자/명/번/줄/단계` 패턴이 app.js 97곳, usage.js 15곳, playground.js 6곳, providers.js 2곳 `[관찰]`. 영어는 단수/복수("1 min", "2 mins")와 어순이 다르다. 예: `${n}분 전`, `진행 중 ${n}건`, `삭제까지 ${n}일`.
- 한국어 조사 처리: `${이름}로` 식 한 곳을 확인했다(`providers.js:710`). 영어 번역에서는 조사가 사라지므로 해당 문장은 문장 단위로 다시 쓴다.
- 길이 한도 표시 `최대 한도 N자`처럼 "글자 수"를 말하는 곳은 영어에서 "characters"로 바뀐다(한도 값 자체는 서버가 준다).

### A-4. 글꼴과 영어 렌더링 `[관찰]`

- 글꼴: `css/fonts.css`의 `WantedWow`(Wanted Sans Regular/Bold/ExtraBold 서브셋 woff2, 각 약 195KB, 글리프 2,710개).
- fontTools로 확인: ASCII 0x20-0x7E **전부 포함**, 한글 2,350자 포함. 영어 렌더링에 폴백 불필요.
- 빠진 글리프: `✓`(U+2713), `↻`(U+21BB), `⊘`(U+2298). 이 중 `↻`와 `⊘`는 providers.js 메뉴 아이콘에 실제로 쓴다(`providers.js:1029`). 언어와 무관하게 시스템 폴백 글꼴로 그려지는 기존 상태이며 영어화의 변경 사항은 아니다.
- 서브셋에 라틴 확장(é 등)이 있는지는 보지 않았다 `[미검증]`. 영어 문구는 ASCII + `·`(U+00B7), `…`, `—`면 충분하다(세 글리프 모두 포함 확인: 0xB7, 0x2026, 0x2014, 0x2013, 0x2019, 0x201C, 0xD7, 0x2192 이 포함 목록에서 누락 없음).
- 폭이 다른 글꼴이므로 같은 뜻이면 영어가 대개 더 길다(랜딩에서 측정한 EN/KO 글자 수 비율의 중앙값 2.07, 최댓값 3.06. 랜딩은 긴 문장 위주라 대시보드 라벨은 이보다 작다 `[미검증]`).

### A-5. 서버가 내려주는 한글 중 대시보드가 그대로 보이는 것 `[관찰]`

대시보드는 이미 "코드 -> 문구 표"를 JS에 갖고 있어(`ERRORS`, `API_ERR`, `LOGIN_ERR`, `REASON`, `STAGE`, `TOOL`…), 서버 `message`는 표에 없는 코드의 폴백으로만 쓰인다. 직접 닿는 곳:

| 경로 | 서버 출처 | 한글 수 | 화면에서 쓰는 방식 | 권장 |
|---|---|---|---|---|
| API 오류 `message` | `connect/errors.py` `API_MESSAGES` 19개, `dashboard_server.py` 10개, `install_api.py` 8개, `write_guard.py` 5개 | 약 42 | `providers.js:191`: `API_ERR[error] ‖ b.message ‖ 상태코드`. 코드 표가 우선 | 수신 측 표를 영어/한국어 모두 채우고, 서버 `message`는 영어 기본(개발자용)으로 둔다 |
| 경로 상태 `status.message` | `runtime.adapter_missing_message`, `limit_hold.status_message`("한도 도달 · 12월 15일 14:17 리셋"), `siwc_auth.MESSAGES` | 약 12 | `providers.js:148`(unavailable일 때만 서버 문구 우선) | 사유 코드(`reason`) + `resets_at`로 수신 측이 조립(이미 `limitStatusText`가 있음). 서버 문구 폴백은 영어 |
| 모델 단계·깊이 라벨 | `connect/model_tiers.py` `TIER_LABELS`("기본/라이트/미디엄/하이"), `EFFORT_LABELS`("낮음/중간/높음/최고") | 9 | `providers.js:698-701` `x.label` | 단계 id(`default/light/medium/high`)를 수신 측 표로 |
| 경로 이름 | `connect/routes.py` `label`("Claude · 로컬 CLI", "Claude · 구독 로그인(OAuth)", "OpenAI · ChatGPT 로그인(SIWC)") | 3 | `r.label` 전역(aria-label, 제목) | 한국어 3곳만 영어로 바꾸면 됨. `gemini.agy`, `openai.codex`는 이미 영문 |
| 고지문 | `connect/notices.py` NOTICES 3개(제목+본문, 버전 `36e-risk-1` 등) | 약 6줄 | `GET /api/providers`의 `notices`를 그대로 대화상자에 출력(`providers.js:256-316`) | **서버 문구가 곧 법적/위험 고지**라 수신 측 표로 옮기기보다 `notices.py`에 `{ko,en}` 두 판을 두고 `?lang=`/설정 언어로 선택. 확인 기록은 `version`만 보므로 언어 판 추가는 버전을 올리지 않아도 되지만 문안 변경이면 올린다 |
| 받기 실패 `job.message` | `claude_fetch.py` `REASONS` 12개 | 12 | `providers.js:942`, 표 `FETCH_ERR`가 이미 있음 | 수신 측 표 우선 확인 |
| 사용량 창 라벨 | `usage.py` `WINDOW_LABELS`("5시간", "주간", "주간 Opus", "일간", "월간", "사용 한도")와 `m<분>` 창 이름("1일", "5시간", "30분") | 11 | 대시보드 `/api/usage` 창 `label`, 애드온 툴팁도 같은 데이터 `[미검증: 애드온 쪽 소비 방식 확인 필요]` | id -> 라벨은 수신 측. 서버는 `id`(`5h`, `week` …)만 정확히 유지 |
| 진행 단계 라벨·확인된 사실 | `progress.py` 라벨 22개 + 사실 문장 조립(" (자료: 로컬 DB)", "연퀘: …", "지도 ID …") | 64 | 대시보드 단계 버튼, "도구가 확인한 사실" 블록(스크린샷 dash-summary.png `[관찰]`). 애드온 말풍선도 같은 문자열 | B-3 참조: 단계는 코드로, 사실 문장은 질문 시점 언어로 서비스에서 만든다 |
| 콘솔 로그 줄 | `service.py` `_say()` 호출 79개 중 한글 75줄(`pub` 인자가 대시보드 쪽) | 약 98 줄 | Console 보기가 `log` 이벤트 `msg`를 그대로 출력 | 1단계는 "진단 로그는 한국어(정식 지원 밖)"로 두고 2단계에서 코드화 |
| 질문 본문·모델 답·`hl`(머리줄) | 모델/사용자 | - | 그대로 표시 | 번역 대상 아님(답 언어는 다른 슬라이스) |
| 게임 데이터 이름(NPC·퀘스트·아이템) | 로컬 DB(`name_ko`, `name_en` 둘 다 있음 `[관찰]` `localdb.py:134`) | - | 질문 상세의 참조(`ref`) 표 | 영어 모드에서 `name_en` 우선 사용 가능 `[미검증: 대시보드가 현재 어느 값을 받는지]` |

### A-6. 레이아웃 위험과 `check_layout_stability.py` `[관찰]`

기존 검사(읽음, 실행 안 함): `dev_mock.py`를 임시 포트로 띄우고 Playwright로 7개 보기(`dashboard, report, console, queries, stats, memory, providers`)를 열어 상단 줄/탭 줄/탭/상태 배지/본문 틀/하단 줄의 x, y, 폭, 높이가 보기 사이에 같은지, 탭이 본문과 겹치지 않는지, 활성 탭이 탭 줄 안인지 본다. 폭 1280/1024/900/800/700, 다크·라이트. **언어 인자가 없고 한국어 문구 길이에 맞춘 상태**다. Playwright가 없으면 종료 코드 2.

영어에서 위험한 CSS(`css/dashboard*.css`, `wow.css`):
- 상단 고정 최소 폭: `#conn, #game {min-width:118px}`, `#running {min-width:150px}`, `#clock {min-width:118px}`(`dashboard.css:677-679`). "게임 확인 중"/"진행 중 0건"의 영어("Checking game…", "0 running")가 들어가면 폭이 달라져 `status` 배지 위치 비교(1000px 이상에서만 검사)가 바뀔 수 있다.
- `white-space: nowrap` 표: `.rtable`, `.qtable`(헤더, 셀), `.mtable-quests`, `.reftable .ref-loc`, `.plist-at`, `.lnum`, `.flow-name`/`.fn-text`(말줄임), `.pv-badge`(`dashboard-providers.css:63`) 등. 영어 헤더("Confidence", "Elapsed", "Question") 때문에 가로 스크롤/잘림이 생길 수 있다.
- `min-width`가 고정 em/px인 곳: `.qtable .hl{min-width:12em;max-width:26em}`, `.mtable-quests th[scope=row]{min-width:12em}`, `.pv-k{min-width:38px}`(라벨 "모델"->"Model"), `.pv-menu-pop{min-width:150px}`, `.pv-mi-note{width:220px}`.
- 탭 줄: `VIEWS` 9개("대시보드, 질문 상세, 콘솔, 질문 이력, 통계, 메모리, 페르소나, 모델 선택, playground") -> 영어("Dashboard, Question detail, Console, History, Stats, Memory, Persona, Model, Playground")는 1024px 이하에서 넘칠 가능성 `[미검증, 실측 필요]`. 모바일(360px) 검토는 하지 않는 방침이라 데스크톱 700px 이상만 본다(MEMORY: no-mobile-ui-review).
- 줄바꿈: 한글은 글자 단위로 끊기지만 영어는 단어 단위라 `overflow-wrap:anywhere`가 이미 여러 곳에 있어(`.items li`, `.ans-lines li` 등) 긴 영어 단어는 괜찮다. 다만 `word-break` 지정은 없다.

확장 제안(작업 F1-17): `--lang ko|en` 추가(페이지 로드 전 `localStorage['wask.lang']` 주입 또는 `?lang=`), `dev_mock.py --lang en`, 보기마다 (1) `document.documentElement.scrollWidth > clientWidth` 가로 넘침, (2) `.badge,.chip,.btn,.view-link` 중 `scrollWidth > clientWidth`(말줄임/잘림) 목록, (3) **한글 누출 검사**(아래 A-8) 를 함께 낸다.

### A-7. 언어 설정 설계: 무엇을 따를 것인가

후보 3가지와 절충안.

| 안 | 장점 | 단점 |
|---|---|---|
| (a) 애드온 `WowAskDB.lang` 따르기 | 게임 안과 한 설정, 사용자가 한 번만 고름 | 대시보드는 게임이 꺼진 상태에서도 쓴다(첫 실행 "모델 선택" 화면, 로그인). 서비스가 값을 받으려면 HELLO/Q 프레임을 바꿔야 하고 세션이 없으면 값이 없다. 정식/dev 애드온이 서로 다를 수 있다. SavedVariables는 로그아웃 때 저장돼 실시간 반영이 안 된다 `[미검증]` |
| (b) OS 로케일 | 설정 없이 첫 실행부터 맞음. 랜딩의 `langsel.js`와 같은 사고방식 | 영어 Windows를 쓰는 한국 사용자는 한국어를 못 고름(재정의 수단이 없으면 막힘). 트레이·CLI(Python)와 대시보드(브라우저 `navigator.language`)가 서로 다른 신호를 읽어 어긋날 수 있다 |
| (c) 독립 설정 + 영속(`settings_store.py`) | 한 곳의 원천. 대시보드·트레이·CLI·서비스가 모두 같은 값. `rev` 낙관적 동시성, 닫힌 집합 검증이 이미 있음 | 언어를 두 번(게임, 대시보드) 골라야 함. 새 UI 한 줄 필요 |

**권장(KISS): (c)를 원천으로, 기본값 `auto`를 (b)로 푼다. 애드온 설정은 건드리지 않는다.**

1. `settings.json`에 닫힌 집합 키 `lang: "auto" | "ko" | "en"`을 `SECTIONS` 한 줄로 더한다(`settings_store.py` 문서에 "키 추가는 schema를 올리지 않는다" 명시 `[관찰]`). 기본 `auto`.
2. `auto`의 해석은 서비스가 한 번 한다: 환경 변수 `WASK_LANG` > Windows UI 언어(`GetUserDefaultLocaleName`, `ko`로 시작하면 ko, 그 밖은 en) `[미검증: 구현 안 함]`. 결과를 `/api/state`의 `lang`(해석된 값)과 `lang_setting`(저장값)으로 준다. 트레이, CLI, 서비스가 만드는 문구가 같은 해석 함수를 쓴다.
3. 대시보드: `blocking="render"` 첫 스크립트가 진영/테마와 같은 방식으로 `<html lang>`을 정한다(번쩍임 방지). 순서: `localStorage['wask.lang']`(마지막으로 본 해석값 캐시) -> `navigator.language` -> `ko`. `/api/state`를 받으면 서버 해석값으로 맞추고 캐시를 갱신. 상단 `theme-ctl` 옆에 `한국어 | English` 두 버튼(`aria-checked`, 기존 `.seg` 재사용)을 놓고 `PUT /api/settings {lang}`.
4. 애드온 쪽 문구는 서비스가 만들어 보내는 것만 문제다(B-3): Q 프레임에 `lang`(애드온 UI 언어, `A.Lang()`)을 **새 필드**로 보낸다. `locale`(클라이언트 데이터 언어)과 섞지 않는다. 서비스는 질문 레코드에 `lang`을 저장하고(대시보드가 나중에 다시 그릴 때도 같은 언어) 진행 라벨, 한도 안내, 폴백 머리말, 사실 문장을 그 언어로 만든다. HELLO에는 넣지 않아도 된다(질문마다 오므로 세션 없이도 일관).
5. 대시보드가 게임 연결 상태(HELLO)를 보고 자동으로 애드온 언어를 따라가는 "연동"은 넣지 않는다: 두 UI가 다른 언어일 때의 혼란보다 규칙이 단순한 쪽이 낫다. 필요하면 후속으로 "게임 언어와 같게" 버튼만 추가.
6. 트레이/CLI: 같은 `lang` 해석 함수를 쓴다. 트레이는 언어 변경을 `control.json` 또는 다음 상태 갱신(주기 5초 `[관찰: tray_app 상태 갱신 주기는 확인 안 함]`)에서 반영.

### A-8. 영어 모드 한글 누출 검사(제안)

브라우저 시험(Playwright, 기존 check_layout_stability 틀 재사용) 또는 노드 시험:
- 각 보기에서 모든 텍스트 노드와 `aria-label`, `title`, `placeholder`, `alt`, `<title>`, `document.documentElement.lang`을 모아 한글(`[가-힣]`)이 든 것을 목록으로 낸다.
- 허용 목록: 사용자가 입력한 질문 원문, 모델 답(`.ans-lines`, `.q-orig`), 로컬 DB 한국어 이름이 올 수 있는 참조 셀(`[미검증]`: 영어 모드에서 `name_en`을 쓰도록 바꾸면 이 허용도 줄어듦), 브랜드 병기 `와스크`(`brand-name`).
- 정적 검사(브라우저 없이): `i18n/en.js`의 값에 한글이 없다. `ko.js`와 `en.js`의 키 집합·자리표시자(`{n}`, `{name}`)·복수형 쌍이 같다.

### A-9. 방식 제안: 번역 키

`app.js`가 `blocking="render"`로 첫 그림 전에 도는 단일 IIFE이고 `@pure-start/@pure-end` 구간을 `test_dashboard.py`가 node로 실행하므로, 키 방식 선택이 시험 구조에도 영향을 준다.

- 권장: **애드온과 같은 규약(한국어 원문을 키로 한 `L("원문 {n}", {n})`)** + `Ln(n, "원문 하나", "원문 여럿")` 복수 보조. 장점: 1,294개를 기계적으로 감쌀 수 있어 diff가 작고, 애드온(`A.L`)과 같은 규약이라 팀 부담이 적으며, 기존 시험이 JS 원문의 한글을 찾는 구조(`test_dashboard.py` 약 40곳, 아래 A-10)가 크게 흔들리지 않는다. 단점: 한국어 문구를 고치면 영어 표 키가 깨진다(키 누락 시험으로 잡음), 조사/어순이 얽힌 문장은 의미 키가 낫다.
- 대안: 의미 키(`providers.err.rev_conflict`). 더 견고하지만 모든 호출부를 바꿔야 하고 시험 쓰기가 늘어난다.
- 둘 중 어느 쪽이든 문구 표는 `dashboard/i18n/en.js`(+ 한국어는 원문 그대로) 같은 **정적 JS 파일**로 두고 `index.html`에서 `app.js` 앞에 `defer blocking`으로 읽는다(CSP `script-src 'self'` 유지, 새 의존성 없음). 순수 구간은 `L`을 인자로 받거나 구간 맨 위에서 `const L = window.WaskI18n.L`을 쓴다.

### A-10. 시험 영향 `[관찰]`

| 시험 | 한글이 든 줄 | 영향 |
|---|---|---|
| test_dashboard.py (2,954줄) | 665 | JS 원문을 읽어 한글 문구를 확인하는 시험이 약 40곳. 예: `assertIn("['providers', '모델 선택']", self.app)`, `assertNotIn("버튼", ...)`, `test_no_internal_keys_as_labels`는 사전 값에 한글이 있는지 요구(`assertRegex(v, "[가-힣]")`), `test_glossary_terms_are_on_screen`은 README 용어집의 화면 표기를 JS/HTML/CSS에서 찾는다. 원문 키 방식이면 대부분 유지, 사전 상수를 i18n 파일로 옮기면 읽는 파일 목록에 `i18n/*.js`를 추가 |
| test_tray.py | 256 | 트레이 메뉴 한글 단언 다수 |
| test_app_shell.py | 169 | 앱 셸/창 메시지 |
| test_playground.py / test_playground_api.py | 138 / 127 | 오류 문구 단언 |
| test_connect_api.py / test_usage.py | 45 / 43 | `message` 단언 |

---

## B. 서비스 사용자 문구(모델 답 밖)

### B-1. 분류별 표

한글 수 = 주석·docstring 제외 문자열 리터럴 `[관찰]`(AST). 참고로 `service.py` 451개 중 상당수는 모델 프롬프트·가짜 러너 시험 데이터·파일 의존성 설명이라 사용자 문구가 아니다. 사용자 문구만 가려 따로 적었다.

| 분류 | 파일(한글 리터럴 수) | 누구에게 보이나 | 권장 처리 |
|---|---|---|---|
| 대시보드 API 오류/상태 문구 | connect/errors.py(35), install_api(8), claude_fetch(13), siwc_auth(3), routes(3), dashboard_server(10), write_guard(5), limit_hold(24) | 대시보드(폴백) | 수신 측 표가 우선. 서버 폴백은 영어로 통일(개발자·테스트용). A-5 |
| 고지문 | connect/notices.py(6) | 대시보드(대화상자) | 서버에 `{ko,en}` 두 판 + 설정 언어 선택. 법적 의미 있는 문안이라 수신 측 표로 분산시키지 않음 |
| 모델 단계/깊이/경로 라벨 | model_tiers(10), routes(3) | 대시보드(+애드온 모델 선택 팝업 `[미검증]`) | id 기반으로 수신 측에서. 서버는 id만 확정 |
| 사용량 창 라벨, 시간 문구 | usage.py(11), limit_hold remain_text/when_text("6일 16시간", "12월 15일 14:17") | 대시보드, 애드온 툴팁/한도 안내 | 구조값(`id`, `resets_at`)만 보내고 수신 측이 포맷. limit 안내 답은 서비스 생성 |
| 한도 안내 답(모델 답이 아닌 서비스 답) | limit_hold.notice_lines, GUIDE 한 줄 | **애드온 답 말풍선** | 질문 `lang`으로 서비스에서 생성(B-3) |
| 진행 단계 라벨·사실 문장·폴백 머리말 | progress.py(64), service.py `FALLBACK_HEAD`, `STALL_LIMITS` 출처 라벨, watchdog.py(10), `_STUB_MAP` | 애드온(말풍선 제목, 진행 줄), 대시보드 | B-3 |
| 트레이 | tray_app.py(44), tray.py(5) | 트레이 메뉴·툴팁·알림(Windows 알림) | 설정 `lang`으로 서비스 쪽 표(`wask/i18n.py` 한 파일, ko/en dict) |
| 앱 셸/창 | app.py(34), app_window.py(4), webview2.py(2), single_instance.py(3), app_lock.py(1) | 터미널 stderr, 창 제목(`와스크`/`와스크 (dev)`), 오류 대화 | 같은 표 |
| CLI | cli.py(306: `--help` 약 100, 메시지/확인 질문 나머지), wask_paths.py(4), ports.py(6), host.py(9), service_control.py(1), addon_link.py(19), addon_select.py(6) | 터미널(`wask --help`, `wask install` 확인문, `wask doctor`) | 같은 표. `--help`는 argparse 생성 시점에 언어를 알아야 하므로 `WASK_LANG`/설정/OS만으로 결정 |
| 파일 로그 | file_log.py(2), 서비스·트레이 로그 줄 `_say`·`log()` 약 199줄(service 98, cli 75 …) | 로그 파일(`tray.log` 등), 대시보드 Console | 1단계는 한국어 유지(진단용). Console `pub` 줄은 2단계에서 코드화 |
| 감사 로그 | audit_log.py(0) | 로그 파일 | 코드(`result`)만 기록. 변경 불필요 |
| 설치/제거 스크립트 | tools/wowf_ask/install.ps1(한글 12/25줄), uninstall.ps1(10/43줄) | **저장소 체크아웃에서 개발자가 실행** | 사용자 경로가 아님(정식 설치는 `wask install`/`uv tool`). 보류 가능, 하려면 메시지만 영어 병기 |
| 개발자 도구(publish_pages 등) | tools/publish_pages.py(111), build_site.py(25) | 유지보수자 터미널 | 변경 불필요 |

### B-2. 애드온이 서비스 문자열을 그대로 보이는가 `[관찰]`

- 예. 진행 라벨은 `Query.lua:492`에서 `rec.progress.label`을 `cleanShort`만 거쳐 저장하고, `Query.lua:577`/`Bubbles.lua:262`가 번역 없이 그대로 보인다(`stageLabel`). `grep "로컬 DB 조회" dev/WowAsk` 결과 없음 -> 애드온 `En_*.lua` 표에도 없다. 즉 **영어 UI에서도 진행 라벨은 한국어로 나온다**.
- 정지 표시 `응답 대기 중 (%s)`의 `%s`(`q.stall`)도 서비스 문자열("로컬 DB", "위키", "웹 검색" …, `STALL_LIMITS`, watchdog.py)이다.
- 말풍선 머리 라벨 `m.label`은 `L(m.label)`로 번역을 거치므로(`Bubbles.lua:94`) 한국어 원문이 `En_*.lua` 표에 있으면 번역된다. 진행 라벨(`progress.label`)은 이 경로를 거치지 않아 빠진다.

### B-3. 서비스 -> 애드온 문구의 권장 처리

원칙: **코드(+구조값)를 보내고 받는 쪽이 문구를 만든다**를 우선하되, 문장 단위 사실(사실 줄, 한도 안내 답)은 서비스가 만든다.

1. **진행 단계**: `progress.stage`(`plan/lookup/web/game/state/wiki/compose`)가 이미 있다. 애드온이 `stage` -> 번역 표로 라벨을 만들고(`A.L`), `label`은 폴백으로만 쓴다. 대시보드는 `STAGE` 표가 이미 이 방식. (작업 F1-10)
2. **정지 출처 라벨**(`q.stall`): 출처 코드(`mcp__wowlocal` 접두 -> `local` 등)를 보내고 애드온이 번역.
3. **한도 안내 답, 폴백 머리말, 사실 문장**: 모델 답과 같은 성격(질문 안의 문장)이므로 Q 프레임 `lang`으로 서비스가 생성. 기록에 `lang`을 남겨 다시 보기에도 같은 언어.
4. 데이터 이름(퀘스트 등)은 `locale`/`apply_locale`이 이미 처리. 변경 없음.
5. 모델 답의 언어와 프롬프트(`prompts.py` 243줄, `persona.py` 등)는 다른 슬라이스. 다만 `lang`을 받는 지점은 같아야 한다(이중 정의 금지).

---

## C. 랜딩 페이지

### C-1. 구조 `[관찰]`

- 원천: `tools/site/template.html`(696줄) + `i18n/ko.json`·`en.json`(각 619 키, 평면 `섹션.번호`) + `install_steps.json`(9단계, 언어별 제목/설명) + `diagrams/architecture.svg`(글자는 `dg.*` 키, 한글 0) + `langsel.js` + `site/guide.js`(공용, 언어는 `<html lang>`로 분기, 한글 문자열 약 10줄은 ko 분기와 주석).
- `build_site.py`가 `{{키}}`(문장), `{{@키}}`(속성, 따옴표 금지) 치환 -> `site/index.html`(122KB), `site/en/index.html`(124KB). 영어 판은 상대 경로 앞에 `../`를 붙인다. 문장 단위 줄바꿈 규칙(`KO_END`, `EN_END`).
- 메타: `<title>`, `description`, `og:title/description/url/locale/locale:alternate`, `canonical`, `hreflang` ko/en + `x-default`(영어), `<html lang>`. **없는 것**: `og:image`, JSON-LD, sitemap, robots `[관찰]` (`grep og:image`, `ld+json` 0건).
- 언어 선택: `langsel.js`가 `?lang=` > `localStorage['wask.lang']` > `navigator.languages[0]`(ko로 시작하면 ko, 그 외는 en)로 정하고 다르면 `location.replace`. 전환 링크 `한국어 | English`(`lang`/`hreflang` 속성, `aria-current`).
- 가이드 기능 기준일 `2026-12-04`, 설치 확인일 `2026-12-07`, 마지막 사이트 변경 커밋 `433c6a7`(2026-12-12).

### C-2. ko.json vs en.json `[관찰]`

| 항목 | 결과 |
|---|---|
| 키 집합 | 619 : 619, 누락 0, 초과 0 |
| 자리표시자 `{…}`, `%s`, 인라인 태그 구조 | 불일치 0 (`test_inline_structure_matches`와 같은 기준으로 재확인) |
| 한국어와 동일한 값(길이 4 초과) | 5개: `cmd.08`(코드), `models.09/12/15/41`(Anthropic/OpenAI/Google). 모두 정당 |
| **영어 값 안에 한글이 남은 것** | **108개 / 619**, 고유 한글 낱말 199종, 등장 451회 |
| 한글 포함 영어 값의 섹션 분포 | window 27/75, read 19/54, first 14/43, models 11/45, cases 8/63, cmd 7/21, start 6/18, nav 6/16, privacy 4/46, faq 2/15, license 2/76, what 1/17, limits 1/12 |
| 생성된 `site/en/index.html` | 한글 1,216자(512 낱말), `alt` 45개 중 15개에 한글 |
| EN/KO 길이 비율 | 중앙값 2.07, 최댓값 3.06(긴 문장 기준) |

한글이 남는 이유 `[관찰]`: 영어 판이 "게임 안 화면 글자(버튼, 탭 이름)는 한국어로 두고 괄호에 영어를 병기"하는 규칙으로 쓰였다. 예: `first.18` "…press <b>전송</b> (Send)", `start.08` "<b>애드온</b> button (AddOns)", `first.06` "추천 사냥터 (Suggested hunting spots)", 트레이/대시보드 `열기`, `모델 선택`, `로그인`, `연결 확인`. `test_site_sync.py::test_english_page_has_no_korean_prose` 도 "게임 안 화면 글자는 한국어로 두므로 비율로 본다"고 명시한다. **애드온 UI가 영어화된 지금(`dev/WowAsk/Locale/En_*.lua`, `/wask lang`) 이 규칙은 오래됐다**: 영어 사용자는 `전송`이 아니라 `Send`를 본다(`32-window-first-en.png`가 증거 `[관찰]`: "New chat", "Send", "Slots left 256/256").

남겨도 되는 한글(실제 게임 데이터 값): 퀘스트/NPC 이름(`티란데 위스퍼윈드`, `연합 둘러보기`, `아늑한 침낭`)은 한국어 클라이언트 스크린샷의 내용이다. 영어 클라이언트 사용자는 영어 이름을 본다. 스크린샷을 영어로 다시 찍지 않는 한 병기 설명이 필요하다.

### C-3. template.html의 하드코딩 한글 `[관찰]`

6줄뿐이다: `27행`(언어 전환 링크 라벨 `한국어`, `English` — 의도적), `514-518행`(슬래시 명령 표의 별칭 `/wask 설정 [탭]`, `테마`, `글꼴`, `언어`, `크기`, 영어 페이지에도 한국어 별칭이 코드로 노출). 별칭 자체는 실제 슬래시 명령이므로 영어 페이지에 남겨도 맞지만 영어 명령(`/wask settings`, `/wask theme`…)이 첫째로 보이도록 표현을 확인 `[미검증: 애드온이 영어 별칭을 모두 받는지는 애드온 슬라이스]`.

### C-4. 이미지 `[관찰]`

- 영어 페이지가 쓰는 이미지 약 45개: `img/user/*.png` 31개 + 대시보드 6개(`dash-evidence/pipeline/route/summary`, `img/dash-providers.png`, `img/dash-stats-live.png`) + `promo/en` 4개 + 영어 전용 2개(`27-model-select-popup-en.png`, `32-window-first-en.png`).
- 영어 쌍이 있는 것: 위 영어 전용 2개 + `promo/en/card-1..4.png`(docs/promo/en에도 사본). 그 밖의 **약 37개는 한국어 UI 스크린샷을 영어 페이지가 그대로 공유**한다(한국어 UI 확인: `dash-summary.png`, `18-ask-route-window.png`를 열어 봄. 나머지는 `[미검증]`: 전부 2026-12-05/09에 촬영·커밋, 영어 UI 도입(Locale 파일 첫 이력 2026-12-06 이후)보다 앞이라 한국어 UI일 가능성이 높음).
- 영어 쌍 만드는 메커니즘은 이미 있다: 속성 키 `{{@models.27s}}`, `{{@first.19s}}`를 `en.json`에서 `-en.png`로 바꾸는 방식. 같은 방식으로 이미지당 키만 추가하면 된다(템플릿에서 `{{@…s}}` 키로 바꾸는 작업 필요, 현재 38개는 템플릿에 경로가 직접 박힘).
- 화면 속 모델 답은 한국어(`18-ask-route-window.png` 확인). 영어 UI 촬영 때도 답 언어(다른 슬라이스)가 영어여야 영어 스크린샷이 완성된다.
- `architecture.svg`는 한글 0(라벨이 `dg.*` 키). 변경 불필요.
- `pending_images.json`은 빈 목록(설명 문자열 1개).

### C-5. 시험과 배포 `[관찰]`

- `tools/test_site_sync.py`(281줄, 시험 18개): 키 집합, 설치 단계 양 언어, 템플릿이 모든 키 사용, 빈/미번역 금지(`hangul_share ≤ 0.5`), 인라인 구조, 속성 키 따옴표 금지, 생성물 최신, 구조/이미지/명령/링크 동일, svg 모양, `test_english_page_has_no_korean_prose`(한글 비율 > 0.5인 줄만 실패), 한 줄 한 문장, 대기 이미지 관리, `test_all_seven_settings_tabs_are_introduced`(영어 표의 괄호 안 한글 탭 이름을 ko와 대조 — **영어 UI 탭 이름으로 바꾸면 이 시험도 바뀌어야 함**), 언어 라벨.
- `tools/test_publish_pages.py`(958줄), `tools/publish_pages.py`(717줄, 한글은 개발자용 오류 메시지 111개): 허용 파일, 외부 URL·이메일·개인 경로 검사. 영어 판 단계 id 검사 포함. 영어화로 바뀔 것은 거의 없다(이미지 파일이 늘면 허용 목록 PNG 검사만 통과하면 됨).
- `.github/workflows/pages.yml`(한글은 주석과 step 이름 6줄), `curseforge.yml`(14), `macos.yml`(8): 개발자용. 변경 불필요.
- `install_steps.json`: 9단계, 영어 값에 한글 0, 명령에 한글 0 `[관찰]`. 변경 불필요.

---

## D. 최상위 사용자 문서

| 문서 | 줄 수 / 한글 줄 | 영어 짝 | 판정 |
|---|---|---|---|
| README.md / README.en.md | 369 / 289 ; 364 / 21 | 있음 | 섹션 12개 모두 짝. 섹션별 비어 있지 않은 줄 수는 `기능` 33 vs 28, `사용법` 20 vs 21, `개인정보와 보안` 47 vs 46, `문서` 17 vs 18, `참고 문헌` 36 vs 34로 거의 같고 표 줄 수·링크 수는 모두 동일. 한 건의 구조적 차이는 없음. **낡은 부분**: (1) 맨 위 "Language notice" ― "The answers the service writes and the dashboard are in Korean. Behavior on an English client has not been checked [unverified]. This English document is an overview only." 영어화 완료 시 삭제/갱신. (2) 영어 문서가 한국어 UI 라벨을 코드로 인용: `열기`, `종료`, `모델 선택`, `로그인`, `연결 확인`, `추천 사냥터` 등 약 17줄(51, 102-103, 108, 110, 125-131, 137, 144, 150, 153, 264). 125행 캡션 "(the screen is in Korean)". (3) 89행 `docs/install-troubleshooting.md` "(Korean)" 링크 |
| pyproject.toml | `description`(한국어), `readme = "README.md"` | 없음 | **PyPI 페이지가 한국어 README**로 나온다 `[관찰: 설정 값만 확인, PyPI 게시본은 미확인]`. 영어를 기본으로 하려면 `readme = "README.en.md"`(또는 두 파일을 한 문서로 병합) + 영어 `description`. `test_wheel.py`가 메타데이터를 보는지 확인 필요 `[미검증]` |
| CONTRIBUTING.md | 118 / 60 | 없음(105행에서 사이트 재생성 방법만 설명) | 기여자는 영어권일 수 있음. 영어 요약본이 있으면 좋음(M) |
| SECURITY.md | 34 / 22 | 없음 | 취약점 신고 창구라 **영어 필요도 높음**(S) |
| NOTICE.md | 244 / 116(표 15행, 산문 101줄) | 없음 | 제3자 고지/라이선스 문서. 법적 근거라 영어 판 가치 큼. 양이 커서 표(요약 표 `## 요약`)를 영어 병기하고 산문은 후순위(L) |
| docs/privacy.md | 103 / 69 | **영어 요약 있음**(`## Summary in English`, 91행부터 13줄 `[관찰]`) | 한국어 본문의 외부 통신 표(`어디로/무엇이/언제/줄이는 방법/근거`)가 영어 요약에 어디까지 반영되는지는 비교하지 않았다 `[미검증]` |
| docs/curseforge-listing.md | 80 / 27 | 문서 자체가 영어 등록 문안(제목 "CurseForge 등록 문안 (영어)", 본문 Description 영어) | 변경 불필요. 한글은 운영 메모 |
| docs/install-troubleshooting.md | 136 / 95 | 없음 | README.en이 "(Korean)"으로 링크, 랜딩에 같은 내용이 있다고 안내. 영어 사용자에게 문제 해결 문서가 없음. `docs/install-troubleshooting.en.md` 필요(M) |
| .github/ISSUE_TEMPLATE/bug.md, feature.md, PULL_REQUEST_TEMPLATE.md | 29/13, 17/8, 19/11 | 없음 | 영어 제목/지침을 한국어 옆에 병기(S). 영어권 이슈가 한국어 양식을 만나면 진입 장벽 |

내부 설계 문서(`docs/NN-*.md`): 영어 번역 불필요(유지보수자 전용, 한국어 SSOT). 외부 기여자가 아키텍처를 보려면 README.en의 "How it works"(+ `docs/img/architecture.en.png`)와 `docs/index`의 한 페이지 영어 안내(`docs/index.en.md`: 문서 지도와 용어 대응표, 1쪽 분량)면 충분하다.

---

## E. 작업 항목 목록 (이 슬라이스)

크기: S(반나절 이하), M(1-2일), L(3일 이상). 의존 열은 "먼저 있어야 하는 것".

### E-1. 기반

| ID | 제목 | 파일 | 크기 | 의존 | 검증 |
|---|---|---|---|---|---|
| F1-01 | 대시보드 번역 장치: `L()`/`Ln()`, `window.WaskI18n`, `<html lang>` 선적용, 순수 구간 주입 규약 | dashboard/index.html, i18n/(신규 `en.js`), app.js 상단 | M | 설계 결정(A-7, A-9) | 키 집합/자리표시자 일치 시험(ko 원문 목록 추출 vs `en.js`), 영어 모드 첫 페인트에 한글 `<html lang>` 없음 |
| F1-02 | 언어 설정 원천: `settings.json` `lang` 섹션 + `/api/state.lang` + `auto` 해석 함수(OS UI 언어, `WASK_LANG`) + 대시보드 `한국어 / English` 버튼 | wask/settings_store.py, wask/dashboard_server.py(state), 새 `wask/i18n.py`(해석+표), dashboard/app.js, index.html | M | F1-01 | `test_settings*`: 잘못된 값 거부/기본 auto/schema 불변. 대시보드 시험: 전환 시 `PUT /api/settings` 호출, 다시 열면 유지 |
| F1-17 | `check_layout_stability.py` 확장: `--lang`, 가로 넘침·잘림 탐지, 한글 누출 목록 | dashboard/check_layout_stability.py, dev_mock.py | S | F1-15 | 영어·한국어 각각 7개 보기에서 종료 코드 0. 한글 누출 0(허용 목록 외) |
| F1-15 | `dev_mock.py` 영어 시나리오(`--lang en`): 영어 질문/단계 이름/사실, 영어 UI 오류 | dashboard/dev_mock.py | M | F1-01 | 레이아웃 검사가 영어 mock 으로 돈다 |

### E-2. 화면 문자열 이관

| ID | 제목 | 파일 | 크기 | 의존 | 검증 |
|---|---|---|---|---|---|
| F1-03 | index.html 정적 16개 + `<title>`, `aria-label`, `noscript`, 하단 줄 | dashboard/index.html, app.js(`footerModel`, `devSwitchLabel`) | S | F1-01 | test_dashboard `index.html` 단언 갱신. 영어 모드에서 한글 없음 |
| F1-04a | app.js 공통 틀(상단 배지, 탭, 테마, 시계, 하단 줄, 사전 상수 `VIEWS/PANEL_TITLE/INTENT/STATUS/CLASS/STEPS/ERRORS/LEVEL/TOOL/STAGE/FACT_SRC`) | dashboard/app.js | M | F1-01 | 키 일치 시험, 노드 순수 구간 시험 통과 |
| F1-04b | app.js 질문 상세/이력/통계(진행 흐름, 증거 검증, 단위 문구 약 100곳) | dashboard/app.js | L | F1-04a, F1-08 | 한글 누출 시험(보기 `report`, `queries`, `stats`) |
| F1-04c | app.js 메모리/페르소나(사전 `CAT_NAME/CAT_DESC/FIELD_NAME/SLOT_NAME`, 페르소나 안내문) | dashboard/app.js | M | F1-04a | `test_memory_category_names_cover_backend` 등 사전 시험이 i18n 파일을 읽도록 갱신 |
| F1-05 | providers.js 이관(223개: 상태/사유/오류/로그인/받기 표) | dashboard/providers.js | M | F1-01 | ProvidersViewTest 갱신. `API_ERR`/`LOGIN_ERR`/`REASON` 키 = 서버 코드 목록 일치 시험(`errors.API_CODES`) |
| F1-06 | usage.js 이관 + 서버가 `WINDOW_LABELS`를 받는 쪽에서 id->라벨로 | dashboard/usage.js, wask/usage.py(라벨 유지는 폴백) | M | F1-01 | test_usage 갱신, 창 id 목록 전부 표에 있음 |
| F1-07 | playground.js 이관(204개) + 예시 질문 3개 영어판 | dashboard/playground.js | M | F1-01 | test_playground* 갱신. 영어 모드에서 예시가 영어 |
| F1-08 | 형식 보조: 단위 접미사(초/분/시간/일/자/건), 복수형, `toLocaleString(lang)`, 한국어 조사 문장 정리 | dashboard/i18n/ | S | F1-01 | 노드 단위 시험: `fmtDur(65)` -> ko "1분 5초", en "1m 5s" 등 |
| F1-16 | test_dashboard/test_playground/test_tray 한글 단언 갱신, 용어집 시험이 i18n 파일을 읽도록 | test_*.py | M | F1-04.. | 모든 시험 통과 |
| F1-18 | dashboard/README.md 갱신(언어 설정, i18n 파일, 용어집은 한국어 SSOT 유지) | dashboard/README.md | S | F1-01 | `test_glossary_terms_are_on_screen` |

### E-3. 서버 문구

| ID | 제목 | 파일 | 크기 | 의존 | 검증 |
|---|---|---|---|---|---|
| F1-09 | 서버 API 오류·고지·라벨 정리: `API_MESSAGES`/`MESSAGES`/`REASONS`/write_guard/dashboard_server의 `message`를 영어 기본으로, 고지문 `{ko,en}`, 모델 단계 라벨을 id만으로 | connect/errors.py, notices.py, model_tiers.py, routes.py, claude_fetch.py, install_api.py, siwc_auth.py, write_guard.py, dashboard_server.py | M | F1-05 | 서버 오류 코드마다 JS 표 항목 존재 시험(코드 목록 교차), `test_connect_api`·`test_write_security` 단언 갱신 |
| F1-10 | 서비스 -> 애드온 진행 문구: `stage` 코드로 애드온이 번역, 정지 출처 코드화, Q 프레임 `lang`(새 필드), 한도 안내·폴백 머리말·사실 문장을 `lang`으로 생성, 기록에 `lang` 저장 | wask/progress.py, watchdog.py, service.py, limit_hold.py, claude_runner.py(Q 검증), dev/WowAsk/Query/*.lua | L | F1-02, 애드온 슬라이스, 답 언어 슬라이스 | `test_progress*`: 같은 입력에서 ko/en 결과, `lang` 누락 시 ko 기본 유지(하위 호환), 애드온 `A.EN` 표에 진행 라벨 키 존재 시험 |
| F1-11 | 트레이/앱 셸/창/단일 실행 메시지 표(`wask/i18n.py` ko/en) | tray_app.py, tray.py, app.py, app_window.py, webview2.py, single_instance.py, app_lock.py | M | F1-02 | test_tray/test_app_shell 갱신(메뉴 항목을 키로 단언), 영어 설정에서 메뉴 라벨 영어 |
| F1-12 | CLI `--help`와 메시지 표 | cli.py(306), wask_paths.py, ports.py, host.py, addon_link.py, addon_select.py | L | F1-11 | `wask --help` ko/en 두 출력, 비 TTY에서도 `WASK_LANG`만으로 결정, `test_connect_cli` 등 갱신 |
| F1-13 | install.ps1/uninstall.ps1: 영어 병기(개발자용이라 선택) | tools/wowf_ask/*.ps1 | S | 없음 | PowerShell 구문 확인 |
| F1-14 | 콘솔 로그 `pub` 줄을 코드화(2단계) | service.py `_say` 호출 79곳 | L | F1-04a | Console 보기 한글 누출 0. 1단계에서는 "진단 로그는 한국어" 안내만 |

### E-4. 랜딩

| ID | 제목 | 파일 | 크기 | 의존 | 검증 |
|---|---|---|---|---|---|
| F2-01 | en.json 한글 108개 값을 영어 UI 라벨 인용으로 바꾸기 + 첫머리 안내 정리 | tools/site/i18n/en.json | M | 애드온 영어 문구(`En_*.lua`) 확정, F1-04(대시보드 라벨) | `test_site_sync` 전부 통과. 영어 페이지 한글 총량이 허용 목록(게임 데이터 이름, 한국어 전환 링크)뿐 |
| F2-02 | 영어 UI 스크린샷 쌍(약 37개: 게임 31 + 대시보드 6) + `alt`/캡션 | site/img/user/*-en.png, template.html(경로를 `{{@키s}}`로), en.json | L | F1 전부(대시보드 영어), 애드온 영어, 답 언어 영어 | 새 이미지가 `publish_pages` PNG 검사(청크/개인정보) 통과. 영어 페이지 `alt`에 한글 0 |
| F2-03 | `test_site_sync` 정책 반전: "게임 화면 글자는 한국어" 가정 제거, 한글 허용 목록(게임 데이터 이름만), `test_all_seven_settings_tabs_are_introduced`를 영어 UI 탭 이름으로 | tools/test_site_sync.py | S | F2-01 | 시험 자체 |
| F2-04 | 슬래시 명령 표: 영어 별칭 우선 표시, 한국어 별칭은 보조 | template.html 514-518, en.json | S | 애드온 슬라이스 확인 | 시험 `test_same_images_commands_links` |
| F2-05 | 메타 보강(선택): `og:image`, JSON-LD, sitemap | template.html, build_site.py, publish_pages 허용 목록 | S | 없음 | 외부 URL/네트워크 호출 금지 검사 통과(이미지는 같은 사이트 경로) |
| F2-06 | PyPI 메타: 영어 `description`, `readme` 영어 우선 | pyproject.toml | S | F3-01 | `test_wheel`/`test_wask_package` 통과, `python -m build` 후 `twine check` `[미검증]` |

### E-5. 문서

| ID | 제목 | 파일 | 크기 | 의존 | 검증 |
|---|---|---|---|---|---|
| F3-01 | README.en.md: Language notice 갱신, 한국어 UI 라벨 인용을 영어 라벨로, "(Korean)" 링크 해소 | README.en.md | S | F1 대시보드 영어화, 애드온 영어 문구 | 한글 줄 0(또는 게임 데이터 이름뿐), 링크 시험 |
| F3-02 | install-troubleshooting 영어판 | docs/install-troubleshooting.en.md(신규), README.en.md 링크 | M | 없음 | 링크 확인, 명령 블록 동일 |
| F3-03 | SECURITY.md 영어 병기 | SECURITY.md | S | 없음 | `test_privacy_routes`류 시험 영향 없음 `[미검증]` |
| F3-04 | CONTRIBUTING 영어 요약 | CONTRIBUTING.md | M | 없음 | - |
| F3-05 | NOTICE 요약 표 영어 병기(산문은 후순위) | NOTICE.md | L | 없음 | 라이선스 이름·URL 불변 확인 |
| F3-06 | 이슈/PR 템플릿 영어 병기 | .github/ISSUE_TEMPLATE/*.md, PULL_REQUEST_TEMPLATE.md | S | 없음 | - |
| F3-07 | docs/index.en.md(문서 지도 1쪽) | docs/index.en.md | S | 없음 | - |

권장 순서: F1-02 설계 확정 -> F1-01 -> F1-03/04a -> F1-05..08 병렬 -> F1-09 -> F1-15/17(영어 레이아웃 검증) -> F1-11/12 -> F1-10(애드온과 조율) -> F2-01 -> F2-02(스크린샷은 모든 영어화가 끝난 뒤 한 번에) -> 문서 F3.

---

## F. 위험과 열린 질문

1. **Q 프레임 `lang` 새 필드**는 애드온·서비스 프로토콜 변경이다. 옛 애드온(필드 없음)과 새 서비스, 새 애드온과 옛 서비스(모르는 필드)가 모두 동작해야 한다(`lang` 없으면 ko). 계약 문서와 `claude_runner.validate` 허용 키 목록(`q.get("locale")` 근처) 수정이 필요 `[미검증: 프레임 길이 한도(한 줄 로그 크기)에 대한 영향]`.
2. **답 언어와 사실 문장의 언어**가 어긋나면(영어 UI + 한국어 답) 영어화가 반쪽이 된다. 이 슬라이스는 "답 밖" 문구만 다룬다. 답 언어 결정은 같은 `lang` 한 필드를 쓰도록 다른 슬라이스와 합의해야 한다.
3. **고지문 번역**은 법적 의미(OAuth 위험 고지, 외부 전송 고지)가 있으므로 번역 후 검수가 필요하다.
4. 게임 데이터 이름은 `name_en` 컬럼이 로컬 DB에 있다(`localdb.py:134`). 대시보드 참조 표가 어느 컬럼을 받는지, 영어 모드에서 `name_en`을 우선하게 바꿀 수 있는지는 확인하지 않았다 `[미검증]`.
5. 영어 스크린샷은 한국어 클라이언트에서 찍으면 NPC/퀘스트 이름이 한국어로 남는다(`32-window-first-en.png`에서도 "고등 마법원 스카이본" 등 확인 `[관찰]`). 영어 클라이언트가 없으면 완전한 영어 스크린샷은 불가능 `[미검증: 영어 클라이언트 보유 여부]`.

---

## HEAD 해시 / 확인한 것 / [미검증]

- HEAD: `433c6a7`(커밋 `버전: 0.2.0`). 작업 트리의 미추적/수정 파일(`docs/index.md` 수정, `CLAUDE.md`, `docs/38-combat-memory.md`, `docs/results/agent-maturity/`, `guest.txt`, `tinker.txt`)은 이번 감사와 무관해 건드리지 않았다.
- 확인한 것: 대시보드 5개 파일의 한글 문자열 수(토큰 스캔)와 구조, `index.html`, `check_layout_stability.py` 전문, `css/*.css`의 고정 폭/nowrap, Wanted Sans 서브셋 글리프 범위(fontTools로 직접 확인), `dashboard_server.py`/`connect/*`/`usage.py`/`limit_hold.py`/`progress.py`/`service.py`/`cli.py`/`tray_app.py`/`app.py` 등의 한글 문자열 수(AST), 설정 저장소 구조, 애드온 `Core/Locale.lua`와 진행 라벨 소비 경로(`Query.lua`, `Bubbles.lua`), Q 프레임 `locale` 경로, 랜딩 `build_site.py`/`template.html`/`langsel.js`/`guide.js`/`install_steps.json`/`ko.json`·`en.json` 대조(키 619:619, 한글 108개 값), 스크린샷 3장 열람(`dash-summary.png` 한국어, `18-ask-route-window.png` 한국어, `32-window-first-en.png` 영어 UI), README 12개 섹션 구조 대조, 최상위 문서 한글 줄 수, `.github` 템플릿과 워크플로.
- 실행하지 않은 것: 대시보드 서버, `dev_mock.py`, Playwright, 어떤 시험도 실행하지 않음(읽기 전용 지시와 서비스 시작 금지 때문). 따라서 영어 길이로 인한 실제 레이아웃 깨짐은 측정하지 못했다.
- `[미검증]`: (1) 영어 탭/배지 폭이 1024px 이하에서 넘치는지 실측. (2) 애드온이 usage `label`과 모델 단계 라벨을 서버에서 받아 그대로 쓰는지. (3) 사이트 스크린샷 31장 중 직접 열어 본 것은 2장(나머지는 촬영·커밋 날짜 추정). (4) `/wask lang`이 영어 슬래시 별칭을 모두 받는지. (5) 영어 모드에서 대시보드 참조 표가 `name_en`을 쓸 수 있는지. (6) PyPI에 실제로 한국어 README가 나오는지(게시본 미확인, `pyproject.toml` 설정만 확인). (7) `privacy.md` 영어 요약이 본문 표를 얼마나 덮는지. (8) Windows UI 언어 읽는 함수의 구현·동작(제안만, 코드 작성 안 함). (9) 서비스 시험이 현재 통과하는지(실행 안 함).

# 05. 애드온 영어화 주장 검증 + 애드온↔서비스 언어 계약 + 개발 전용 애드온

범위: `dev/WowAsk`(정식 애드온), `dev/WowAskDevTools`, `dev/WowAskDevSlots`, `tools/wowf_ask_dev`, 계약 경계(`tools/wowf_ask/wask/*`).
읽기 전용 감사. repo 파일은 수정하지 않았다(`git status` 시작 때와 같음). 임시 스크립트와 시험용 복사본은 (임시 폴더) 에만 있다.
표기: `[관찰]` = 이 PC에서 직접 확인(코드 읽기, 스크립트 실행, 시험 실행), `[미검증]` = 추정 또는 인게임에서 확인 필요.

## 0. 한 줄 결론

- "애드온이 영어화되어 있다"는 주장은 **화면 문구(애드온 소스에 있는 글)에 한해 사실이다** `[관찰]`. 정적 키 504개 중 영어 항목이 없는 것은 한글이 없는 `NPC` 하나뿐이고, 영어 값에 한글·빈 값·형식 불일치는 0건이고, 동적 표 데이터(라이선스 탭 등)까지 포함해도 사용자에게 보이는 번역 누락은 0건이다.
- 그러나 "영어 화면에 한글이 남지 않는다"는 **서비스가 한국어를 보내지 않을 때만** 성립한다 `[관찰: 모의 실험]`. 서비스가 보내는 진행 단계 이름, 단계 목록, 확인된 사실, 멈춤 사유, 출처, 사용량 이름, 페르소나 거부 사유, 답 본문은 전부 한국어이고 애드온은 그대로 찍는다(영어 표는 일부 사용량 이름만 가진다).
- 남은 영어화의 본체는 애드온 문구가 아니라 **서비스→애드온 문자열 계약**(제4절)과, 한글을 전제로 짠 **줄바꿈·금액 강조·상태어 파서**(제3절), **이름 자료(한국어 색인)**(제3절)다.
- 부수 발견: 영어 번역 중 버튼 폭을 넘는 것 3건, 복수형 오류 8건, 슬롯 TOC의 한국어 `Group/Category`, CurseForge 등록 문안의 "English UI not supported" 문장.

---

## 1. 완전성 검사 (스크립트)

스크립트: `...\scratchpad\lx.py`(루아 토큰화기: 이스케이프, `..` 연결, 여러 줄 문자열, `--[[ ]]` 주석, `[[ ]]`), `...\scratchpad\run1.py`. 결과 원본 `...\scratchpad\res1.json`.
대상: `dev/WowAsk/**/*.lua`에서 `Data/`(한국어 이름 색인, 생성 파일)와 `Locale/`·`Core/Locale.lua`를 뺀 46개 파일. 호출 형태는 `A.L(`, `A.N(`, `A.SlashText(`, 파일별 별칭 `local L = A.L`, `Settings.lua:17`의 `local L, N = A.L, A.N`.
영어 표: `Locale/En_{Core,Chat,UI,Panels,Settings}.lua`의 `E["…"] = …` 595개(행 수 `grep -c '^E\['` = 53+111+129+85+217 = 595와 토큰 파서 595가 일치).

### 1.1 (a)~(e) 결과 `[관찰]`

| 항목 | 건수 | 내용 |
|---|---|---|
| 정적 키(리터럴 첫 인자) | 504 | 중복 제거 후. 동적 호출(`L(변수)`)은 94곳으로 따로 센다 |
| 영어 항목 | 595개, 고유 키 594 | |
| (a) 코드에서 쓰는데 영어 항목 없음 | **1** | `Core/NameSearch.lua:7` 의 `A.N("NPC")`. 한글이 없는 키라 영어에서도 "NPC"이고 문제 아님 |
| (b) 영어 항목이 있는데 정적으로는 안 쓰임(오래됨 후보) | 91 | 78개는 코드에 같은 글자의 리터럴이 있고 `L(변수)`로 쓰이는 표 데이터(라이선스 60, 종족·진영 이름, 설정 선택지 등). 13개는 코드 리터럴이 없다(아래) |
| (c) 형식 지시자 `%s %d %%` 종류·순서 불일치 | **0** | 시험 `locale_keys`도 같은 검사 |
| (d) 중복 키 | **1** | `이 애드온은 dev 변형이라 dev 서비스와만 짝입니다…` 가 `Locale/En_Settings.lua:49` 와 `Locale/En_UI.lua:220` 에 두 번(번역이 같으면 무해, 나중 것이 이긴다) |
| (e) 영어 값에 한글 | **0** | 빈 값 0, 키와 같은 값 0 |

(b)의 코드 리터럴 없는 13개 `[관찰]`:

- 서비스가 보내는 한국어 이름을 번역하려고 둔 키 12개: `5시간`, `주간`, `주간 Opus`, `주간 Sonnet`, `주간(추가 포함)`, `일간`, `월간`, `사용 한도`(`tools/wowf_ask/wask/usage.py:41-42` `WINDOW_LABELS`), `낮음`, `중간`, `높음`, `최고`(`tools/wowf_ask/wask/connect/model_tiers.py:46` `EFFORT_LABELS`). 애드온은 `UI/Usage.lua:122-125` `word()` 에서 `L(label)`로 찾는다. 즉 **영어 표의 키가 서비스의 한국어 문자열에 묶여 있다**(서비스에서 문구를 고치면 번역이 조용히 끊긴다).
- `다시 불러오면 적용됩니다.`(`En_Settings.lua:35`): 코드는 더 긴 문장 `UI/Settings.lua:752` 를 쓰고 그 키는 표에 있다. 이 짧은 항목은 진짜 오래된 항목이다 `[관찰]`.

### 1.2 (f) 번역으로 감싸지 않은 한글 리터럴

`Data/`를 뺀 46개 파일에서 한글이 든 문자열 리터럴 중 `A.L/A.N` 첫 인자가 아닌 것: **154개** `[관찰]`.

- 106개: 영어 항목의 키와 일치한다(대부분 표 데이터로 들어 있고 그릴 때 `L(변수)`로 번역되는 경로이며 동적 호출 94곳이 그 경로, 일부는 입력 별칭이 우연히 영어 키와 같은 것: `UI/Window.lua:153-154`, `UI/Kit.lua:428`, `UI/Settings.lua:747`). 대부분 `Core/LicenseData.lua`(생성 파일, 60), `Core/Theme.lua`(17), `UI/Settings.lua`(8), `Core/Main.lua`(5), `UI/Window.lua`(5)다. 시험 `locale_sweep`이 이 경로를 한 번 훑는다.
- 48개: 영어 항목이 없다. 분류:

| 분류 | 건수 | 위치 | 사용자에게 보이나 |
|---|---|---|---|
| 입력 낱말(슬래시·설정 별칭, 한글 입력 허용) | 23 | `Core/Core.lua:19`(`/와스크`), `Core/Main.lua:68,85,89,102,108`(`투명 추천 진단 테마 종족색 크기`), `Core/Theme.lua:89,298,300,305`(`휴먼 하늘종 끄기 끔 공통`), `UI/Kit.lua:428`(`게임 공통 전체공통`), `UI/Settings.lua:603,747`(`라이센스 한국어 영어`), `UI/Window.lua:153-154`(`작게 보통 크게`) | 아니오. 영어 낱말(`theme`, `scale`, `suggest`, `debug`, `lang en`)이 이미 병행 |
| 클라이언트 전역 문자열이 없을 때만 쓰는 한국어 표(서비스로 감) | 13 | `State/State.lua:655` `REP_STANDING_KO`(평판 8단계, 값은 `tools/wowf_ask/wask/rep_standing.py` `STANDING_KO`와 같아야 하고 시험이 대조), `State/State.lua:469-470` `SKILL_KIND`의 `전문 기술/보조 기술/무기 기술`, `Core/Meta.lua:347` `PROF_HEADERS` | 아니오(데이터). 영어 클라이언트는 전역 `FACTION_STANDING_LABELn`이 있어 영어가 나온다 `[미검증: 인게임]` |
| 답 본문 파서 상수(서비스 한국어 답을 해석) | 10 | `UI/Wrap.lua:27-30`(상태어 `진행 중 완료 완료 가능 받을 수 있음 …`), `UI/Wrap.lua:73`(`골드 실버 코퍼`) | 간접(영어 답이면 강조가 안 됨, 제3절) |
| 글자 폭 측정용 | 1 | `UI/Window.lua:791` `"가"` | 아니오(하지만 제3절 글꼴 문제와 연결) |
| 내부 플래그 | 1 | `UI/Refs.lua:375` `"던전 입구"`(truthy 표시용, 표시는 `L("던전 입구를 지도에 표시했습니다: %s")` 로 따로 번역됨) | 아니오 |

`Core/LicenseData.lua`의 한글 리터럴 60개는 전부 영어 항목과 일치한다(초기 파서 버그로 마지막 항목을 놓쳐 1건 누락으로 잘못 셌다가 정정). 사용자에게 보이는 번역 누락의 정적 수는 **0건**이다. 한글 리터럴이 다른 방식으로 화면에 나가는 경로(문자열 연결 `..`로 한글 리터럴을 이어 붙임)는 토큰 검사에서 0건이었다 `[관찰]`.

### 1.3 시험 실행 `[관찰]`

repo 를 건드리지 않으려고 `dev/WowAsk` 를 scratchpad 로 복사해서 `locale_keys`, `locale_sweep`, `locale_setting`, `locale_en` 4개 시나리오만 실행(`...\scratchpad\runcopy.py`, 입력줄 이름표 생성 `ensure_names` 는 끔): **PASS 119/119**. 전체 126개 시나리오는 돌리지 않았다 `[미검증]`.

---

## 2. 조립 문구(한국어 조사, 단위, 복수형)

### 2.1 한국어 조사·조립 `[관찰]`
- `%s은/는/이/가/을/를…` 처럼 인자 뒤에 조사가 직접 붙는 키: **0건**(정규식 `%[sd](은|는|이|가|을|를|과|와|로|으로|의|에|에서|도|만)`). 조사가 인자에 의존하는 문장은 설계 단계에서 피했다.
- 예외 1건: `다음 질문부터 %s 을(를) 씁니다`(`En_UI.lua:196` 키). 영어는 `…`로 풀려 있어 영어 화면 문제 없음.
- 한글 리터럴을 변수에 `..`로 이어 붙이는 곳: 0건. `L(...) .. 값`/`값 .. L(...)` 연결은 32곳이고 전부 구분자(` · `, `\n`, `[ ]`)로 이은 완성된 조각끼리다(`UI/Refs.lua:98-100,344-346`, `UI/Bubbles.lua:74,285,298,304`, `UI/Usage.lua:211,228`, `Core/Meta.lua:569` 등). 영어 어순에도 그대로 쓸 수 있다.
- 문장 조각 조립: `Core/Integrations.lua:122-135` 가 `L("%s 연동: %s%s 감지, %s", name, name, v, L(ad.nofuncText) …)` 처럼 번역된 이름·상태를 다시 `%s`에 끼운다. 영어에서도 동작하지만 어순을 번역자가 못 바꾼다.

### 2.2 단위·카운터 `[관찰]`
`개/건/턴/초/분/시간/일/레벨/부위/줄/자` 단위는 **문장 전체가 키**라 영어 값이 자유롭게 바뀐다(36개 키 확인). 영어 값이 사람 눈에 어색한 것:
- `%sm ago`, `%sh ago`, `%sd ago`(`En_UI.lua:10-12`), `%sd %sh`(`:167`): 의도된 약식.
- `Includes %s earlier turns`(`En_Core.lua:37`), `%d quests in log (showing up to 5)`(`En_Chat.lua:65`), `Over %d chats, so…`(`:8`), `…%d maps…`(`:56`), `The input line allows up to %d lines`(`En_UI.lua:120`), `max %d characters`(`En_Panels.lua:30`, `En_UI.lua:123`), `Name up to %d characters`(`En_Panels.lua:62`): **개수가 1일 때 "1 quests", "1 earlier turns", "1 lines", "1 characters"가 된다**. 복수형 처리 함수가 없다(`A.L`은 `string.format`뿐, `Core/Locale.lua:39-56`).
- `Quests: %s`, `Professions: %s`(`En_Core.lua:28,31`): 이름 뒤에 숫자가 오는 형태로 이미 복수 문제를 피했다.
- 서수·복수 처리 코드는 없음(`grep` 결과 0).
- 영어에서 `Lv`가 하드코딩된 곳: `Chat/Refs.lua:452`(`"(Lv " .. r.lv .. ")"`, 한국어 화면에서도 영어). `ID `(`UI/Bubbles.lua:63,71`), `<직책>`(`Chat/Refs.lua:475`)도 언어 중립.

제안: `A.LN(n, 키_단수, 키_복수, …)`(영어는 `n==1` 구분) 또는 문구를 `Quests in log: %d` 식 숫자 뒤 배치로 바꾼다. 대상은 위 8~10개 키뿐이라 S.

---

## 3. 클라이언트 자료 언어, 글꼴, 줄바꿈, 레이아웃

### 3.1 `A.IsKo()`와 이름 해석 `[관찰]`
- `A.IsKo()` = `GetLocale()=="koKR"` (`Chat/Refs.lua:74-77`). 화면 언어 설정(`WowAskDB.lang`)을 따르지 않는다(`Core/Locale.lua:6` 주석). 사용처 5곳: `Chat/Refs.lua:362,367,381,539` 과 정의.
- 이름 결정 `A.RefName`(`Chat/Refs.lua:360-391`):
  - koKR: `refs.ko` → `WowAskDB.names`(학습 사전) → 클라이언트 API → `refs.lk`(로컬 DB 한국어) → `refs.n`(영어).
  - enUS 등: **클라이언트 API 이름 → `refs.n`** 뿐. `ko`, `lk`, `names` 사전 모두 무시(시험 `locale_en` `run_tests.py:1392-1412`가 확인).
  - 클라이언트 API: NPC는 숨은 툴팁 `unit:Creature-0-0-0-0-<id>-0`(`:174-189`), 스펠 `C_Spell.GetSpellName`, 아이템 `C_Item.GetItemNameByID`(비동기), 퀘스트 `C_QuestLog.GetTitleForQuestID`(`RequestLoadQuestByID` 후 `QUEST_DATA_LOAD_RESULT`), 지역 `C_Map.GetMapInfo`.
  - 이름이 하나도 없으면 `FormatRef`가 빈 문자열(`:427`)이라 토큰이 사라진다.
- `{m:이름@x,y}`: `renderMapToken`(`:492-506`)이 `r.n == name or r.ko == name`로 refs의 지도 지점을 찾아 `r.n`(영어)를 보여 준다. 토큰 안 `name`이 한국어이고 refs에 영어 `n`이 있으면 영어로 바뀌어 보이는 구조. refs 에 없으면 토큰 안 이름을 그대로(30자 자름) 표시한다 `[관찰: 코드]`.
- `A.LearnNames`(`:538`)는 koKR에서만 한글 이름을 서비스로 보낸다(NAMES 프레임). 영어 클라이언트는 학습 없음.
- 서비스가 koKR이 아니면 `ko/sub/dg` 필드를 싣지 않는다: `tools/wowf_ask/wask/service.py:801-813` `KO_ONLY_FIELDS`, `apply_locale`. **영어 클라이언트 NPC 툴팁의 직책(`sub`)·소속 던전(`dg`)은 한국어 DB 값이라 안 나온다.**
- **결정 필요**: "모든 것이 영어"일 때 koKR 클라이언트에서 이름을 한국어로(클라이언트 자료) 보일지, 영어로 통일할지. 지금 구조는 "화면 문구는 언어 설정, 자료 이름은 클라이언트 로케일"이라 영어 UI + koKR 클라이언트 조합에서 영어 문장 안에 한글 이름이 섞인다(`Locale.lua:6`가 의도적으로 허용).

### 3.2 입력줄 이름 추천(색인) `[관찰]`
- `dev/WowAsk/Data/Names_{q,g,s,a}.lua`: 한국어 이름 색인, 합계 약 576KB(`Names_g` 289KB), git 미추적 생성물(`.gitignore:82`), 원천 `tools/gen_name_index.py:30-37` 의 `name_ko` 열.
- 영어 클라이언트/영어 입력에는 한국어 색인이 쓸모없다. `NAME_MIN_CHARS = 2`(`Core/NameSearch.lua:9`, "한글 두 글자" 기준). 영어 색인을 만들려면 `name_en` 열이 필요한데 `items`에는 있다(`localdb.py:134`), `quests/npcs/areas`는 `[미검증]`.

### 3.3 서비스 한국어 텍스트가 오면 애드온은 어떻게 하나 `[관찰]`
- 답 본문 `rec.lines`: 줄 수 16, 줄당 700자, 총 8000바이트로 자르고(`Query/Query.lua:305-326`) 토큰 치환 후 그대로 표시. **번역 없음.**
- 진행 단계: `UpdateProgress`(`Query/Query.lua:487-515`)가 `progress.label`(60자), `steps`(각 60자, 최근 6), `facts[].text`(160자), `src`(16자)를 정리만 하고 말풍선에 그대로 찍는다. `UI/Bubbles.lua:282`는 `L(PendingHead)`로 **영어 표를 조회하지만 서비스 단계 라벨은 표에 없다**(`질문 분석`, `로컬 DB 조회`, `웹에서 검색` 등 12개를 대조해 영어 항목 0건).
- 모의 실험 `[관찰]` (`...\scratchpad\exp_leak.py`, `lang="en"`, `locale=enUS`, 서비스가 진행 레코드로 `로컬 DB 조회`/`질문을 분석하는 중`/`엘윈 숲: 지역 (자료: 로컬 DB)`/`wowdb 18초`/답 `[추천] … 5골드` 를 보냄): 영어 화면에 `로컬 DB 조회.  4s`, `Waiting for response (wowdb 18초)`, `질문을 분석하는 중`, `엘윈 숲: 지역 (자료: 로컬 DB)` 가 한국어로 남았다. 기존 `locale_sweep`이 통과하는 이유는 가짜 서비스 응답이 영어(`answer line`)라서다(`run_tests.py:10135`).

### 3.4 글꼴 `[관찰]`
- 파일 `dev/WowAsk/Fonts/WantedSans-Regular.ttf`(2.29MB). fontTools로 `cmap` 확인: 11,926자. ASCII 인쇄 가능 95/95, Latin-1 96/96, 한글 음절 11,172/11,172(전부), 호환 자모 52/94, 일반 구두점(U+2010-2027) 16/24. 쓰는 기호 `· • — … ↓ →` 모두 있음.
- 없는 글자: `▶ ▼ ◀`(`UI/Threads.lua:54,175`, `UI/SelectMenu.lua:14`)는 `symbol=true`로 항상 게임 글꼴을 쓴다(`UI/Kit.lua:150-153`) → 이미 처리됨.
- **기본 글꼴은 Wanted Sans가 아니라 게임 공통 글꼴이다**(`UI/Kit.lua:126-152`: `GameFontNormal:GetFont()` → `STANDARD_TEXT_FONT` → `Fonts\2002.TTF`; `UI/Settings.lua:32-33`의 선택지 `game`(기본)/`wask`). 영어 텍스트는 어느 쪽에서든 라틴 글리프가 있다.
- `[미검증: 인게임]` 영어 클라이언트의 기본 글꼴(`FRIZQT__.TTF`)에는 한글 글리프가 없을 수 있다(`UI/Settings.lua:169` 주석이 같은 우려를 적음). 그러면 서비스가 보낸 한국어(또는 koKR 데이터)가 네모/공백으로 보인다. 영어 전용 제품이 되면 서비스 한국어는 없어지므로 대부분 해소된다. 그러나 koKR 클라이언트 자료 이름을 영어 UI로 계속 보일 거면 기본 글꼴을 `wask`로 바꾸는 편이 안전하다(번들 글꼴 한글 11,172자 전부).

### 3.5 줄바꿈 `UI/Wrap.lua` `[관찰]`
- 끊는 자리는 공백(어절)뿐이고 어절 하나가 한 줄보다 길 때만 글자 단위(`Wrap.lua:7-8,203-229`). **라틴 단어 줄바꿈과 호환**된다.
- 줄 폭 상한 `A.LINE_COLS = 38`(한글 38자 폭, `:13-15`). Wanted Sans에서 `가` 폭 0.864em, 영어 샘플 문장 평균 0.464em/자 → 16px 기준 525px ≈ **영어 71자/줄**(주석의 "영문 66자 ≈ 한글 33~40자" 가정과 같은 수준, 약간 김). 말풍선 안쪽 폭과 `min`이라 실제는 폭이 정한다.
- **한글 전제 3곳**:
  1. 폭 측정 기준이 한글 `가`(`Wrap.lua:171,174` `measure("\234\176\128…")`)다. 글꼴에 한글 글리프가 없으면 폭이 0/비정상이 되어 `not unit or unit <= 0` 분기(`:192-193`)로 떨어지고 걸이식 줄바꿈이 꺼진다 `[미검증: 인게임]`. 라틴 문자(`M` 또는 `0`)로 바꾸면 해결.
  2. 상태어 `STATUS_LABELS`(`:27-30`)와 금액 `골드/실버/코퍼`(`:73`)가 한국어. 영어 답에서는 `[In progress] {q:1}`이 소제목으로 오인되고(`SplitHeading`, `:61-70`) `3 gold`는 색이 안 입혀진다. 주석(`:27`)에 대시보드 `app.js STATUS_LABELS`와 같게 유지해야 한다고 쓰여 있어 **대시보드 쪽도 같이 고쳐야 한다.** 백엔드 `lines_clean.py normalize_indent`와도 연동.
  3. 머리말 길이 `HEAD_MAX_CHARS = 24`(글자 수)는 영어에서도 동작하나 영어 소제목은 더 길 수 있다.
- `Utf8Truncate`는 글자 수 기준이라(`Chat/Chat.lua:21` `TITLE_MAX=24`, `Usage.lua:18` `LABEL_MAX=40`, `Chat/Refs.lua:93` 30자) 영어는 더 좁은 폭에 같은 글자 수가 들어간다. 바이트 상한 `A.MAX_LINES_BYTES=8000`, `STATE_FRAME_MAX=3500`은 영어가 바이트를 덜 써서 여유가 생긴다.

### 3.6 폭이 고정된 버튼과 영어 문구 `[관찰: Wanted Sans 13px 글리프 폭 계산]` / 인게임 `[미검증]`
기본 글꼴은 게임 글꼴(`UI/Kit.lua:141-152`)이라 실제 폭은 Wanted Sans 계산과 다르다(12px 가정에서도 `Check connection`은 약 98.8px로 96을 넘는다). `UIPanelButtonTemplate` 글자 크기는 템플릿 값을 따르므로(`UI/Kit.lua:226-245` `makeButton`) 아래는 13px 가정이다.

| 위치 | 영어 | 계산 폭(13px) | 버튼 폭 | 판정 |
|---|---|---|---|---|
| `UI/Settings.lua:246,321` `SVC_BTN_W=96` | `Check connection` | 107.0 | 96 | **넘침** |
| `UI/Threads.lua:137` 삭제 `40x18` | `Delete` | 39.2 | 40 | 여백 없음(넘침 가능) |
| `UI/Window.lua:404`, `UI/Popup.lua:338` `84` | `Transparent` | 73.9 | 84 | 빠듯(여백 5px) |
| `UI/Settings.lua:309` `SVC_BTN_W=96` | `How to install` | 80.2 | 96 | 빠듯 |
| `UI/Window.lua:438` `110` | `↓ New answer` | 90.4 | 110 | 여유 |
| `UI/Settings.lua:662` 탭 `70` | `Persona`/`General`/`Memory` | 48-49 | 70 | 여유 |
| 버튼 `Window.lua:444-453` | `Next goal for my class` | 132.6 | 190 | 여유 |

이미 `UI/Window.lua:384`가 영어일 때 `설정` 버튼을 48→64로 넓히는 조건 분기를 가지고 있다. 일반화하려면 버튼 폭을 `GetStringWidth()+패딩`으로 계산하는 `makeButton` 옵션이 필요하다. 영어 값의 평균 길이는 키(한국어)의 1.92배다(글자 수 기준).

---

## 4. 애드온→서비스 계약

### 4.1 애드온이 보내는 것 `[관찰]`
전송 수단: 채팅 로그 줄 프레임 `A.Emit(kind, fields)`(`Core/Core.lua:204`), 종류 `HELLO, Q, THREAD, NAMES, PERSONA, STATE, RPC, SEL, CP, QS, QT, GIVEUP`.
- **UI 언어(`WowAskDB.lang`)는 어떤 프레임에도 실리지 않는다.** 시험이 이를 고정한다: `locale_setting: ko 와 en 의 전송 프레임(HELLO/Q/…)이 같다`(`run_tests.py:10290`, `frame_sig`). 언어 필드를 추가하면 이 시험을 바꿔야 한다.
- 로케일 정보는 `Q`의 `locale`(= `GetLocale()`, `Core/Meta.lua:480`, `Query/Query.lua:186-192`) 하나뿐이다. 서비스는 이 값이 `koKR`인지로만 갈라 쓴다(`service.py:812-813 apply_locale`, `:2659-2665`, `:3185-3201`, `:3410`).
- `Q.race/faction/class`는 영어 토큰(`Orc/Horde/WARRIOR`, 시험 `run_tests.py:280-281`), `zone/subzone`은 클라이언트 현지화 이름, `quests`는 `id,lv,done,title`(현지화 제목), `text`는 사용자가 친 질문(영어 UI의 버튼은 `L(c.text)`를 보내므로 영어 질문, `UI/Window.lua:970`). 프리셋(`hunt/growth`)은 intent id만 가고 사용자 말풍선 글은 `L(A.PRESET_LABEL[intent])`(`Query.lua:741`).
- 페르소나 `PERSONA {n,s}`(`Core/Meta.lua:633-653`): 사용자가 쓴 호칭·말투. 서비스 검수 문구 `persona.py:33-42` `MESSAGES`가 "한글, 영문, 숫자와 ~ ! ? . , ' - 만 쓸 수 있습니다"라 영어 입력은 가능.

### 4.2 서비스가 보내고 애드온이 한국어 그대로 찍는 것 `[관찰]`
서비스→애드온 경로: `LoadAddOn("WowAskSlotNNN")`로 읽는 슬롯 `Data.lua`(`tools/wowf_ask/wask/slots.py:_KEYS`).

| # | 필드(슬롯 레코드) | 서비스 생성 위치 | 애드온 처리 | 한국어 노출 |
|---|---|---|---|---|
| 1 | `lines[]`, `answers[].lines` (답 본문, `{q:ID}` 토큰) | LLM 출력 `claude_runner`/`service.py` | `Query.lua:305-326` 자르기, `Chat/Refs.lua:508` 토큰 치환, `UI/Wrap.lua` 서식 | 답 언어 그대로. 프롬프트가 한국어(`prompts.py`, 이 감사 범위 밖) `[미검증]` |
| 2 | `progress.label`, `progress.stage`(id), `steps[]` | `progress.py:40-63` `_stage_of`(13개 고정 문구), `:114,127,130`, `service.py:1309` | `Query.lua:487-515`, `Bubbles.lua:260-274,282` | 한국어 그대로. `stage` id(`plan lookup web game state wiki compose think`)가 같이 오므로 코드 기반 번역이 바로 가능 |
| 3 | `facts[].text`(`kind`,`src`) | `progress.py:166-300` 템플릿(`레벨 N`, `(자료: 로컬 DB)`, `연퀘:…`) | `Bubbles.lua:297-298`: `src`는 `A.FACT_SRC` 6개 코드→번역, 본문은 그대로 | 본문 한국어. `src` 코드(`local wowdb game web state wiki`)는 번역됨 |
| 4 | `stall` | `service.py:1349,1423,1904,2964` | `Query.lua:568-575` `L("응답 대기 중 (%s)", stall)` | 괄호 안(`wowdb 18초`) 한국어 |
| 5 | `src`(답 출처 한 줄) | `service.py:1930`(`서버 혼잡`/`사용 한도`), `:2815`(`확인된 사실`), 일반 답 `wowdb guide` 등 | `Bubbles.lua:67-70` 그대로 | 한국어 |
| 6 | `conf`(`high/mid/low`) | 코드 | `CONF_KO` 번역(`Bubbles.lua:21`) | 코드 기반이라 OK |
| 7 | `err` | `service.py:3516-3543` `str(res.get("error"))[:60]` | `Query.lua:289-299` `ERR_KO` 5개만 번역, 나머지는 `Backend error: <코드>` | 코드 기반이지만 5개뿐(`deep_timeout`, `giveup`, `slots`, `stall`, `rate_limited` 등은 원 코드 노출) |
| 8 | `usage.windows[].label`, `tier_label`, `effort_label`, `model` | `usage.py:41-42`, `connect/model_tiers.py:32,46` | `UI/Usage.lua:122-125,154-162` `L(label)`로 **한국어 키를 영어 표에서 찾음** | 영어 표에 있는 값(`주간`,`높음` …)만 번역. `라이트/미디엄/하이`는 애드온 `SelectMenu.lua:21` 표가 따로 가짐 |
| 9 | `pe`(코드), `pr`, `pm`(거부 사유 문장) | `persona.py:33-64`, `service.py:2365` | `Core/Meta.lua:694-720`: 코드 `pe`로 저장하고 `L("페르소나를 저장하지 못했습니다. %s", rec.pm)` — `pm`은 그대로 | `pm` 한국어 |
| 10 | `noted`(기억한 것) | `service.py:3506-3510` | `Query.lua:346-359`, `Bubbles.lua:74` `L("기억함: %s", noted)` | 본문 한국어 |
| 11 | `refs[].ko/lk/sub/dg/ds/dx` | `service.py:3396-3475 _addon_fields` | `Chat/Refs.lua:131-220` | 이름은 클라이언트 로케일 의존. `ds/dx` 출처 표기는 `게임 클라이언트@…`(`localdb.py:647`) 한국어 접두 |
| 12 | `want`, `calls`(RPC), `status=sel`(`SEL` 응답) | 코드·id | `Query/Rpc.lua`, `Query/Select.lua:268` `WHY_TEXT`(코드→번역) | 코드 기반 OK. SEL 응답의 구독/모델 `label`은 `addon_select.py:56,161`(서비스 값) |
| 13 | 설치 안내/온보딩(`Onboard.lua`) | 애드온 단독 문구 | `A.L` | 영어 표에 있음 |

### 4.3 제안: 코드 기반 vs `lang` 매개변수

| 방식 | 장점 | 단점 |
|---|---|---|
| **A. 코드 + 파라미터를 보내고 애드온이 번역(권장)** | 이미 `stage` id, `src` 코드, `conf`, `err`, `pe`, `want`, SEL `why`가 코드다. 프레임이 언어와 무관하다는 불변식(시험 `run_tests.py:10290`)과 일치. 대시보드(JS)도 같은 코드로 번역 가능. 슬롯 24KB 상한(`slots.py:DATA_MAX_BYTES`)에 유리(짧은 코드) | 서비스·애드온·대시보드 3곳이 같은 코드표를 가져야 한다. 사실문(`facts[].text`)·`stall` 같은 자유문은 템플릿+인자로 쪼개야 한다(`{kind, name, level…}`) |
| B. `lang`(ui 언어)을 HELLO/Q에 싣고 서비스가 해당 언어 문자열을 만든다 | 서비스에서 한 번에 처리, 애드온 변경 최소 | 서비스가 모든 문구를 2벌(영어 단일이면 1벌)로 가져야 한다. 슬롯에 이미 번역된 글이 들어가 언어 변경(다시 불러오기 필요)과 저장된 대화 기록의 언어가 섞인다. 프레임 불변 시험 수정 필요. 영어 전용이면 `lang` 자체가 불필요 |
| C(혼합, 최소 비용) | 영어만 지원하는 동안은 서비스 문구를 **영어로 바꾸기만** 하고(코드 변경 없음), 코드가 이미 있는 것(2의 `stage`, 3의 `src`, 7의 `err`)은 애드온 표를 영어 기본으로 | 한국어 병행 시 다시 A가 필요 |

권고: 영어 단일 지원이 목표라면 **서비스 문구를 영어로 직접 바꾸되(C) 이미 코드가 있는 필드는 코드 기반으로 유지**하고, 한국어를 살릴 계획이 남아 있으면 A를 택한다. 필드별 우선순위: (2) 단계 라벨, (3) 사실문 템플릿, (4) stall 사유, (5) `src`, (7) `err` 코드표 확대, (8) 사용량 이름을 영어 코드화, (9) `pm` 대신 `pe` 코드만 보내고 애드온이 번역.

저장된 대화 기록 문제 `[관찰]`: `Chat/Chat.lua:22,89`의 `A.NEW_TITLE`이 한국어 `새 채팅`을 **원문 그대로 SavedVariables에 저장하고 비교**한다(주석: 저장·비교는 한국어 원문). `Query/Query.lua:440-455`의 `label`(`빠른 답` 등)은 **번역된 결과**를 `msg.label`에 넣고 `Bubbles.lua:94`가 다시 `L()`을 부른다. 키를 영어로 바꾸는 개편을 하면 기존 사용자의 저장 데이터 이전이 필요하다.

---

## 5. 개발 전용 애드온·도구

| 대상 | 한글 문자열 리터럴(필터 없는 원 개수, 비교용 문자열 포함) | 한글 글자 | 배포 | 권고 |
|---|---|---|---|---|
| `dev/WowAskDevTools/NpcNames.lua` | 34 | 1,760 | 배포 안 함(TOC Notes `Not distributed`, `tools/build_addon_zip.py:6,33-34`는 `dev/WowAsk`만 압축) | **번역 보류(skip)**. 개발자용 채팅 출력·슬래시 안내 |
| `dev/WowAskDevTools/Warm.lua` | 93 | 4,215 | 배포 안 함 | skip. 단 `Warm.lua:879` `한국어 클라이언트에서만 합니다`처럼 **한국어 이름 수집이 목적**이라 제품이 영어 전용이 되면 도구 존재 이유부터 재검토 |
| `dev/WowAskDevTools/WarmIds.lua`, `.toc` | 0 / TOC `Title-koKR/Notes-koKR` | 63 / 43 | 배포 안 함 | 그대로 |
| `dev/WowAskDevSlots/WowAskDevSlot001..256` | 슬롯마다 TOC에 `Title-koKR`, `Notes-koKR`, **`Group: 와스크 (dev)`, `Category: 와스크 (dev)`** 4줄 | | 개발 체크아웃 전용 | `render_toc`(`tools/wowf_ask/wask/slots.py:156`)가 만든다. 정식 슬롯(`WowAskSlotNNN`, 사용자 PC에서 `wask install`이 생성)도 같은 템플릿이라 **정식 사용자의 애드온 목록 그룹명이 영어 클라이언트에서도 `와스크`로 보인다**. `Group`/`Category`는 `-koKR` 변형이 없는 줄이므로 `Wask`로 바꿔야 한다 `[미검증: 클라이언트가 Group 줄을 쓰는지는 slots.py 주석도 미검증]` |
| `tools/wowf_ask_dev/wask_dev/{npc_names,warm_names,extension,launcher}.py` | 서비스 로그 `say()`, argparse 도움말 등 약 97(비-독스트링) | 약 4,500 | 배포 안 함 | skip. 시험 3개(`test_*.py`)는 한글 문자열 리터럴 175개 |
| `dev/WowAsk/README.md` | 644줄 | 31,055 | `build_addon_zip.py:34` `EXCLUDE_FILES`에 있어 **zip에 안 들어감**(CurseForge 업로드 아님) | 영어화는 마지막 순위. 이미 제1절 `## 화면 언어 (한국어/영어)`가 구조를 설명 |
| `dev/WowAsk/WowAsk.toc` | | | 배포 | `Title: Wow Ask`/`Notes: …` 기본(영어) + `Title-koKR/Notes-koKR` 있음. 영어 우선 구조는 이미 맞다 `[관찰]` |
| `.curseforge/listing.md`(영어, 18자 한글) | | | CurseForge 등록 문안 | **`Requirements`에 `WoW Forever, Korean client (koKR). English UI and English answers are not supported yet.`가 남아 있다**(요약 문장 `In-game AI chat for the WoW Forever Korean client`와 설명 첫 문단도 koKR 전제). 영어 지원을 내면 수정 필요 `[관찰]` |
| `.curseforge/README.md`(975자 한글) | | | 저장소 내부 | 기준 경로가 옛 이름(`dev/WowfAsk`)이라 이미 실제와 다름(이 감사 범위 밖) |

---

## 6. 시험(`dev/WowAsk/tests`)

- 규모 `[관찰]`: `run_tests.py` 13,291줄, 한글 74,509자(전체 폴더 약 77k), 시나리오 126개, `check(` 2,393개 중 **조건식에 한글 리터럴이 있는 것 666개**(28%). 많은 순: `sc_usage` 41, `sc_persona_tab` 29, `sc_sel` 27, `sc_quest_tag` 25, `sc_quest_picker` 24, `sc_onboard` 24, `sc_map_fallback` 20, `sc_suggest` 19, `sc_reload_confirm` 17, `sc_quest_tip` 16, `sc_npc_kinds` 16, `sc_info_guide` 15.
- 모의 클라이언트 기본 로케일이 `koKR`(`mock_wow.py:511`)라 기본 시험은 전부 한국어 화면을 전제로 한다. 영어로 도는 시나리오는 명시적으로 `lang="en"` 또는 `MOCK.locale="enUS"`를 주는 것뿐이다(`run_tests.py` 438-439, 611, 625, 1392-1412, 3264, 9417, 10112-10290, 11905-12871).
- **"영어 화면 전체에 한글이 없다"를 검사하는 시험은 이미 있다** `[관찰]`:
  - `sc_locale_sweep`(`run_tests.py:10134`), `locale_sweep_run`(`:10112`), `hangul_leaks`(`:10083`): 영어 로케일 자동 + 한국어 클라이언트에 저장한 영어 설정, 창·설정 탭 전부·슬래시 25종 출력, 오류 5종(`budget daily_budget timeout invalid claude CLI not found`), 무응답, 삭제 확인 팝업, 투명 모드에서 FontString 전부, 모든 프레임 `_text`, 모든 `OnEnter` 툴팁, 채팅 출력을 모아 한글 정규식으로 검사.
  - `sc_locale_keys`(`:10180`): 키 존재·값 비어 있지 않음·`%` 일치·영어 값에 한글 없음. 단 키 추출이 단순 정규식(`KEY_CALL_RE`, `:10173`)이라 여러 줄/연결 키는 못 잡는다.
  - `sc_locale_setting`(`:10220`): 설정 기본 동작, 다시 불러오기, **ko/en 프레임 서명 동일**(`:10290`).
- 한계 `[관찰]`:
  1. 가짜 서비스 응답이 영어(`answer line`, `refs: []`)라서 **서비스 한국어 경로를 전혀 찌르지 않는다**. 제3.3절 모의 실험이 이 구멍을 보였다.
  2. `ok_names = set()`와 `" · Level "` 예외(`:10109`)만 허용. 허용 목록은 거의 없다.
  3. 한글 슬래시 낱말(`/와스크`, `투명`…)은 검사에서 제외된다는 문서가 없고 `KEEP_HANGUL_IN_EN = set()`(`:10206`)가 비어 있다. 지금은 영어 값에 한글 슬래시를 안내하는 문구가 없어 통과한다.
  4. 실제 글꼴 글리프 존재와 버튼 폭 넘침은 검사하지 않는다(모의 환경).
- **제안 시험(개요)**:
  1. **언어 고정 장치**: `mock_wow.MockWoW`에 `locale`, `lang` 인자를 받고, 시험 파일에 `T("닫기")` 같은 도우미(`A.L`을 직접 불러 현재 언어 문구를 돌려줌)를 둬서 666개 한글 단언을 `T(…)`로 바꾼다(기계적 치환, 하루 이상). 환경변수 `WASK_TEST_LANG=en|ko` 두 번 실행(CI 매트릭스).
  2. **서비스 한국어 주입 시험 `sc_locale_service_payload`**: `Backend(parts=[진행 라벨·steps·facts·stall·src·noted·pm·usage 한국어])`로 영어 화면을 돌려 `hangul_leaks`가 비어 있음을 단언한다. 지금은 **실패하는 것이 정상**이다(제4.2절 항목 2-5, 8-10). 서비스가 영어로 바뀐 뒤 통과 기준이 된다. 임시 구현 `...\scratchpad\exp_leak.py`는 진행 라벨·steps·facts·stall·답 본문(제4.2절 2, 3, 4, 1번)만 다룬다. `src`는 `fake_backend.py:213`이 `parts` 모드에서 `"wowdb guide"`로 고정하므로 이 실험에서 검증되지 않았고 5, 8, 9, 10번은 코드 읽기 `[관찰: 코드]` 근거다.
  3. **영어 서비스 본문 서식 시험**: `3 gold`, `[In progress] {q:1}`에서 금액 색과 상태어 분류(`UI/Wrap.lua`)를 단언.
  4. **폭 시험**: 번들 글꼴 `cmap/hmtx`로 영어 값 폭 계산 후 버튼 폭 표(제3.6절)와 비교하는 순수 Python 시험(렌더 없이). `fontTools` 사용.
  5. **복수형 시험**: `n=1,2`로 영어 값을 렌더해 `1 quests`류 정규식(`\b1 [a-z]+s\b`)이 없음을 단언.
  6. `locale_keys`를 토큰화기 기반(`lx.py` 방식)으로 바꿔 여러 줄·연결 키와 `LicenseData`·`Theme`의 동적 키(제1.2절 106개)까지 영어 항목 존재를 검사.

---

## 7. 작업 항목 목록

크기: S = 반나절 이하, M = 1~2일, L = 3일 이상 또는 다른 조각과 협의.

| ID | 제목 | 파일 | 크기 | 선행 | 검증 |
|---|---|---|---|---|---|
| A1-01 | 화면 언어 정책 결정: 기본 영어 고정 여부, 한국어 병행 유지 여부, 슬래시 한글 별칭 | `Core/Locale.lua:20-27`, `UI/Settings.lua:165-235,747`, `README.md`, `tests` `locale_setting` | S | 결정 | `sc_locale_setting`, 기본이 영어인지 `A.Lang()` 단언 |
| A1-02 | 번역 표 정리: 중복 키 1개 삭제(`En_Settings.lua:49`/`En_UI.lua:220`), 오래된 키 `다시 불러오면 적용됩니다.`(`En_Settings.lua:35`) 삭제, `NPC` 키는 유지 | `Locale/En_Settings.lua`, `En_UI.lua` | S | 없음 | 제1절 스크립트(`run1.py`) 재실행: 정적 누락 0·중복 0, `sc_locale_keys` |
| A1-03 | 복수형 처리: `A.LN` 또는 문구 재배치(10개 키) | `Core/Locale.lua`, `Locale/En_Chat.lua:8,56,65`, `En_Core.lua:37`, `En_UI.lua:89,120,123`, `En_Panels.lua:30,62` | S | A1-01 | 복수형 시험(제6절 5) |
| A1-04 | 서비스→애드온 문자열 계약 개편(코드+파라미터 또는 영어 직접): 단계 라벨, 사실문, stall, src, err 코드표, 사용량 이름, `pm`, `noted`, `ds/dx` 접두 | 애드온 `Query/Query.lua:289-299,487-515,568-578`, `UI/Bubbles.lua:21,67-72,238-300`, `UI/Usage.lua:122-162`, `Core/Meta.lua:694-720`; 서비스 `progress.py`, `service.py:1309,1349,1904,1930,2815,3516`, `usage.py:41`, `connect/model_tiers.py:32,46`, `persona.py:33`, `localdb.py:647`; 계약 문서 `docs/11` | L(타 조각 협의) | A1-01, 계약 버전 | 제6절 시험 2, `tools/test_*`, 실제 질문 1건 |
| A1-05 | 본문 서식 파서 언어 중립화: 상태어·금액 단어를 영어 또는 코드로, 폭 측정 기준 문자 `가`→라틴, `LINE_COLS` 재보정 | `UI/Wrap.lua:13-30,73-95,171-174`, `UI/Window.lua:791`, 대시보드 `app.js STATUS_LABELS`, `lines_clean.py normalize_indent` | M | A1-04 | `sc_format*`, `sc_indent*`, 제6절 시험 3 |
| A1-06 | 레이아웃: 영어 버튼 폭 보정(`Check connection`, `Delete`, `Transparent`, `How to install`) 및 `makeButton` 자동 폭 옵션 | `UI/Kit.lua:225-245`, `UI/Settings.lua:246,309,321`, `UI/Threads.lua:137`, `UI/Window.lua:384,404`, `UI/Popup.lua:338` | S | 없음 | 폭 시험(제6절 4), 인게임 `[미검증]` |
| A1-07 | 글꼴 정책: 기본 `game`→`wask` 검토, 한글 글리프 없는 클라이언트 처리 | `UI/Kit.lua:126-170`, `UI/Settings.lua:32-33` | S | A1-01 | 인게임 영어 클라이언트에서 한글 이름 표시 `[미검증]` |
| A1-08 | 이름 자료 언어: `A.IsKo()`/`RefName` 규칙 재정의, 입력줄 추천 색인을 영어(`name_en`)로, `NAME_MIN_CHARS`, 서비스 `KO_ONLY_FIELDS`(`sub`,`dg`) 영어화 | `Chat/Refs.lua:74,360-391,538`, `Core/NameSearch.lua`, `tools/gen_name_index.py:30-37`, `service.py:801-813,3396-3475` | L | A1-01 결정(koKR 클라이언트 이름 표시) | `sc_locale_en`, `sc_single_lang_ko`, `sc_suggest` 수정 |
| A1-09 | 한국어 내부 표 영어화: 평판 폴백 8단계, 스킬 머리글, 종족 별칭 | `State/State.lua:469-470,655`, `Core/Meta.lua:347`, `Core/Theme.lua:89`, `tools/wowf_ask/wask/rep_standing.py` | S | 없음 | 시험 `reputation`(`rep_standing.py` 대조) |
| A1-10 | 저장 데이터 이전: 스레드 제목 `새 채팅`, 저장된 `msg.label` | `Chat/Chat.lua:22,89`, `Query/Query.lua:441-455`, `UI/Bubbles.lua:94` | S | A1-01(키 방식 결정) | 옛 SavedVariables 픽스처로 로드 시험 |
| A1-11 | 슬롯 TOC `Group/Category` 영어화 및 `Title-koKR/Notes-koKR` 유지 여부 | `tools/wowf_ask/wask/slots.py:render_toc`, 슬롯 256개 재생성(정식 `wask install`, 개발 `dev/WowAskDevSlots`), `tools/test_addon_deploy.py` 대조 | S | 없음 | `tools/test_addon_deploy.py`, 인게임 목록 `[미검증]` |
| A1-12 | CurseForge 등록 문안 수정(`Requirements` 문장 삭제·변경) | `.curseforge/listing.md` | S | A1-04~08 완료 후 | 문안 검토 |
| A1-13 | 시험 언어 장치 + 서비스 한국어 주입 시험 + 토큰화기 기반 `locale_keys` | `tests/run_tests.py`, `tests/mock_wow.py`, `tests/fake_backend.py` | M(장치) + M(666개 치환) | A1-01 | 4개 시나리오 119/119 유지 + 새 시험 |
| A1-14 | 개발 전용 도구는 번역 보류, 표기만 `Not distributed` 유지; 한국어 이름 수집 도구의 존치 여부는 제품 결정 | `dev/WowAskDevTools/*`, `tools/wowf_ask_dev/*` | S | 제품 결정 | 없음 |
| A1-15 | `dev/WowAsk/README.md` 영어화(마지막) | `dev/WowAsk/README.md` | M | 나머지 완료 후 | zip에 안 들어감 확인(`tools/test_addon_zip.py`) |

권장 순서: A1-01 → A1-02, A1-06, A1-09, A1-11(서로 독립, 작음) → A1-04(계약) → A1-05 → A1-08 → A1-13 → A1-10 → A1-12.

---

## 부록: 재현 방법

- 완전성 스크립트: `python -X utf8 (임시 폴더) → `res1.json`.
- 시험 복사본 실행: `python -X utf8 (임시 폴더) --only locale_keys --only locale_sweep --only locale_setting --only locale_en` (복사본 `...\scratchpad\wa\WowAsk`, repo 미변경).
- 서비스 한국어 주입 실험: `python -X utf8 ...\scratchpad\exp_leak.py`.

## HEAD 해시 / 확인한 것 / [미검증]

- HEAD: `433c6a7` (버전: 0.2.0). 작업 트리는 시작 때와 같다(`M docs/index.md`, `?? CLAUDE.md`, `?? docs/38-combat-memory.md`, `?? docs/results/agent-maturity/`, `?? guest.txt`, `?? tinker.txt`).
- 확인한 것 `[관찰]`:
  - 정적 키 504, 영어 595항목(고유 594), 정적 누락 1(한글 없는 `NPC`), 중복 1, 형식 불일치 0, 영어 값 한글 0, 빈 값 0.
  - 번역 래핑 안 된 한글 리터럴 154 = 영어 키와 일치 106 + 영어 항목 없음 48(사용자에게 보이는 누락 0, 입력 낱말 23·클라이언트 폴백 13·본문 파서 10·측정 1·내부 1).
  - 시험 4개 시나리오 119/119 통과(복사본), 영어 화면에서 서비스 한국어(진행 라벨, 단계, 사실문, stall)가 그대로 노출됨(모의 실험).
  - 번들 글꼴 cmap(한글 11,172자 전부, 라틴 전부, `▶▼◀`만 없음), 영어 문장 평균 폭으로 줄 폭 71자/줄.
  - 영어 값 폭 계산으로 넘침 후보 3건, 복수형 오류 후보 8~10건.
  - 슬롯 TOC `Group/Category` 한국어, CurseForge 문안의 영어 미지원 문장, `build_addon_zip`이 `tests`·`README.md`를 제외하는 것.
- `[미검증]`:
  - 인게임 렌더링: 영어 클라이언트 기본 글꼴의 한글 글리프 유무, 버튼 폭 넘침(13px는 가정), `UIPanelButtonTemplate` 실제 글자 크기, `Group/Category` 줄 사용 여부, 한글 슬래시 `/와스크` 등록 여부.
  - 전체 126개 시나리오 통과 여부(4개만 실행).
  - `quests/npcs/areas` 테이블의 `name_en` 열 존재.
  - 서비스 프롬프트(`prompts.py`)와 답 언어 결정 로직, 대시보드 `app.js`(이 조각 범위 밖).
  - `GetLocale()`이 koKR일 때 영어 UI를 고른 사용자의 이름 표시 정책(제품 결정).

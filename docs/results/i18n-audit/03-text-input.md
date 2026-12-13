# 03 텍스트 입력 영문화 감사 (읽기 전용)

대상: 사용자가 입력창에 치거나 버튼을 누른 순간부터 질문이 모델에 닿기 전까지. 영어 클라이언트(enUS/enGB)의 영어 플레이어 기준.
HEAD 433c6a7. repo 파일은 수정하지 않았다. 프로브 스크립트와 임시 산출물은 모두 (임시 폴더) 아래(`probe1.py`~`probe5.py`, `probe_ns.py`, `gen_en.py`, `enidx\`).
표기: [관찰] = 이 PC에서 실행·확인, [미검증] = 추정·인게임 확인 필요. 수치 중 `[관찰: lupa]` 는 lupa(Lua 5.1)에서 잰 값이라 인게임 값이 아니다.

## 0. 먼저 읽을 결론 (구조적 발견)

1. **모델 앞단의 결정적 층이 영어에 완전히 눈이 멀었다. 모델 도구는 이미 영어를 알아듣는다.** [관찰] 영어 질문 15개 전부 `categories.plan_for` → 범주 `[]`, `tool_intents` → `[]`, `Prefetcher.plan` → 의도 `general`·조회 0건(아래 2절). 반면 `local_mcp` 의 이름 검색은 `name_en ... COLLATE NOCASE` 를 이미 쓴다(`tools/wowf_ask/wask/local_mcp.py:1057-1071`, `:2387-2391`). 즉 막힌 곳은 하네스 선택·사전 조회·로컬 우선 판정·스레드 정책이고, 도구 쪽 재작성은 필요 없다.
2. **입력 링크의 ID가 전송 전에 버려진다.** 입력줄 링크(`|Hquest:109:0|h[이름]|h`)는 `A.CleanText`→`A.InputPlain` 이 이름 평문으로만 남긴다(`dev/WowAsk/Core/Meta.lua:41-66`). `QueryFields` 에 링크 id 를 싣는 필드가 없다(`Core/Meta.lua:472-518`). 서비스는 이름으로 다시 찾아야 하는데 `grounding.Lexicon.by_norm` 은 한국어 이름만 색인한다(`wask/grounding.py:106-119`, 주석 `:101` "본문 일치에는 쓰지 않음"). 그래서 enUS 에서 퀘스트 고르기·Alt+클릭·(영어 색인이 생긴 뒤의) 이름 추천이 넣은 영어 이름은 서비스에서 아무것도 못 찾는다. 한국어 쪽은 이름을 그대로 넣으면 우연히 맞는 구조다. 근본 해결은 영어 별칭 추가가 아니라 "링크 id 동봉"이다.
3. **언어 필드가 하나뿐이고 그 하나도 의미가 섞여 있다.** Q 프레임의 `locale` 은 `GetLocale()`(클라이언트 자료 언어)이며(`Query/Query.lua:186,192`, `Core/Meta.lua:480`) 표시 언어 `WowAskDB.lang` 은 서비스에 가지 않는다(`Core/Locale.lua:5` "프레임 전송은 언어와 무관"). 서비스는 `locale == "koKR"` 만 본다(`wask/service.py:812-813`, `:3185`, `:2664`). 프롬프트는 한국어 답을 고정한다(`wask/prompts.py:230-233`, `:250`, `:327`). 플레이그라운드는 `locale: "koKR"` 를 하드코딩한다(`wask/playground.py:371`).
4. **색인(애드온)은 한국어 이름만 담고, 영어 색인은 데이터가 이미 있어 만들 수 있다.** 생성기 SQL 이 전부 `name_ko`(`tools/gen_name_index.py:32-39`). DB 에 `name_en` 이 q 6280/npc 15835/spell 30765/area 1464 있다. 영어 색인은 +584KB(zlib +245KB). 단 DB 영어 이름에 내부·테스트 행이 섞여 있어 필터가 필수(3절).
5. **한국어 기준선 자체가 흠이 있다.** 아래 비교표의 KO 열을 정답으로 쓰면 안 된다(예: `스톰윈드 마법사 교관 훈련비 얼마야?` → 범주 `[]`, `마법사 전문기술 뭐가 좋아?` → 능력 목록 조회 `20레벨 기술`, `호드 12레벨 사냥터 추천` → 조회 0건). 골든 표는 "기대값"을 사람이 정해 두 언어에 공통으로 걸어야 한다(T1-01).

범위 정정: `wask/shortcuts.py`(+`test_shortcuts.py`)는 바탕화면 `.lnk` 생성 모듈이라 텍스트 입력과 무관 [관찰: `shortcuts.py:1-18`]. `wask/entities.py` 는 도구 결과에서 엔티티를 수확하는 모듈이지 질문 글 해석기가 아니다 [관찰: `entities.py:52,147,201`]. 질문 글에서 이름을 찾는 곳은 `grounding.find_mentions`/`Lexicon`(`grounding.py:95,491`)과 `prefetch.Prefetcher.plan`(`prefetch.py:511`)이다. `wiki/aliases/slang_aliases.json` 은 런타임에 로드되지 않는다: 소비자는 `test_slang_aliases.py` 뿐이고 `wiki.py`/`wiki_mcp.py` 에 `alias` 가 없다 [관찰: grep]. 은어는 위키 페이지(`wiki/guides/korean-slang*.md`)와 `prefetch` 의 `topic_vocab`(페이지 태그)·`_SPEC_SLANG`(`prefetch.py:66-67`)로만 작동한다.

---

## 1. 사용자 입력을 코드가 해석하는 곳 전수

### 1-A. 애드온(dev/WowAsk)

| # | 위치 | 하는 일 | 언어 가정 | 영어에서 깨지는 점 |
|---|---|---|---|---|
| A1 | `Core/NameSearch.lua:8` `NAME_MIN_CHARS=2`, `:12` `MAX_WORDS=3`, `:22-49` 검색, `:72-100` 질의 후보 | 입력줄 마지막 1~3단어로 색인 접두·가운데 일치 | 한글 두 글자 기준(`:8` 주석), 바이트 일치 대소문자 구분(`:28-30` 평문 find, `:41` gmatch) | 소문자 입력 불일치: `hogger`→0건 [관찰: lupa 영어 색인 시뮬]. `do/to/in/is/my/up/be` 같은 2글자 영어 단어가 120건씩 후보를 만든다(아래 3절 소음 표). 끝 구두점(`Hogger?`)이 질의에 붙어 불일치 |
| A2 | `Data/Names_{q,g,s,a}.lua` (생성물, `.gitignore:82`) | 색인 | 한국어 이름만 | 영어 클라이언트 사용자가 칠 이름이 색인에 없다(예: `Hogger`, `Deadmines`, `Frostbolt`, `Stormwind` 전부 None [관찰: lupa]). 영어 라인이 일부 있으나 DB `name_ko` 가 영어로 비어 있는 행뿐(`Legends of the Earth <NYI>`) |
| A3 | `UI/Suggest.lua:17-33,117-151`, `:14` COLOR_KEY, `Core/NameSearch.lua:7` 종류 라벨 | 팝업·삽입. `A.InputLinkText(it.k, it.id, it.name)` 로 색인의 이름을 링크로 바꿈 | 이름 = 색인 언어(한국어) | enUS 에서 삽입되는 텍스트가 한글 → 영어 문장 속 한글 이름. 기본 글꼴이 게임 글꼴(`UI/Kit.lua:133-136` `db.font=="wask"` 일 때만 Wanted Sans)이라 한글 글리프가 안 나올 수 있다 [미검증: enUS 기본 글꼴의 한글 글리프] |
| A4 | `UI/InputLink.lua:17-52` 커서·조합 | 한글 IME 조합 보정(`endsWithHangul` `:33-39`) | 한글 조합 가정 | 영어에서는 `IsInIMECompositionMode` false 라 무해. 영어 입력에서 보조 판정은 발동 안 함 [관찰: 코드] |
| A5 | `UI/InputLink.lua:109-138` `gameLink`/`InputLinkText`/`RefLinkMake`, `:124` DATA 표 | 링크 만들기. 아이템·기술은 게임이 주는 링크(클라이언트 언어), 그 외는 `RefName` | `RefName`(`Chat/Refs.lua:361-390`)은 `A.IsKo()` 일 때만 `ko/dict/lk`, 아니면 `apiName`→`r.n` | 영어 클라이언트에선 영어 이름이 입력줄에 들어간다(좋음). 그러나 그 이름이 서비스에서 해석 안 됨(0절 2번) |
| A6 | `Core/Meta.lua:41-66` `CleanText`/`InputPlain`, `:7` `TEXT_MAX_CHARS=200`, `:52` `INPUT_RAW_MAX=1000` | 전송 글: 링크→이름, 제어문자→공백(줄바꿈 포함), 200 **문자**(`Utf8Truncate`) | 문자 단위(바이트 아님) | 한·영 동일 200자. 영어는 같은 뜻에 2~3배 글자가 든다. 200자 상한은 영어에 빡빡할 수 있다 [미검증: 사용자 체감]. 줄바꿈은 공백으로 평탄화(언어 무관) |
| A7 | `Core/Meta.lua:525-547` `FitQuery`, `:6` `FRAME_MAX=3500` | 3500 **바이트** 초과 시 items→quests→profs→text 순으로 줄임 | 바이트 | 영어 200자=200바이트, 한글 200자=600바이트. 영어가 더 여유롭다 [관찰: 코드] |
| A8 | `Core/Meta.lua:8` `QUEST_CHARS=30`, `:380-387` `quests()`, `:384` `[,~]` 제거 | 퀘스트 로그 제목을 30자로 잘라 `quests` 필드(`id,lv,done,title` `~` 구분)로 전송 | 한국어 제목 길이 가정 | 영어 퀘스트 제목 8.5%(536/6280)가 30자 초과, 한국어는 0.0%(1/6080) [관찰: DB]. `,`/`~` 포함 제목 영어 81개(한국어 42개)는 글자가 지워진다. 잘리면 서비스의 `_log_quests`/autolink 가 이름 일치에 실패(`service.py:3304-3318`, `autolink.py`) |
| A9 | `Core/Meta.lua:347` `PROF_HEADERS` | 전문기술 헤더 이름 | `Professions`,`Secondary Skills`,`전문 기술`,`보조 기술`만 | 폴백 경로에서 deDE/frFR 등은 미지원. 영어는 OK [관찰: 코드]. `profs` 값 자체는 클라이언트 언어 이름 그대로 서비스 프롬프트에 감(`claude_runner.py:566-567`) |
| A10 | `Query/Query.lua:180-194` `PlayerQuery` | race/class 영어 토큰, `locale=GetLocale()` | locale 은 클라이언트 자료 언어 | 표시 언어(`lang`)·질문 언어는 없다 |
| A11 | `UI/Window.lua:444-457` 버튼, `:969-972` `A.OnChip` | `hunt`/`growth` 는 intent id, `ex1`/`ex2` 는 **번역된 라벨을 질문 글로 전송**(`A.Ask("ask", L(c.text))`) | 예시 버튼 원문이 한국어 일반 문구 | 영어 UI 에서 `Quests to do here`, `Next goal for my class` 가 전송되는데 서비스 분류 결과 둘 다 범주 `[]`(일반) [관찰: probe4]. 한국어(`지금 위치에서 할 퀘스트`→quest·location, `이 직업의 다음 목표`→situation·growth)와 하네스가 갈린다 |
| A12 | `UI/Window.lua:463-486,818-884` 입력줄 | 여러 줄(`SetMultiLine`), Enter 전송, Shift+Enter 줄바꿈, Tab=추천 수락, ↑↓=추천 이동 | 언어 무관 | 영어에서 문제 없음. 줄바꿈 단위 커서(`GetUTF8CursorPosition` vs 바이트) [미검증: SetMaxLetters·커서 단위, 아래 HEAD 블록] |
| A13 | `Core/Main.lua:58-117` 슬래시 | 소문자화 후 분기 | 한글 별칭 병행 | 모든 명령에 영어 별칭 있음: `suggest`(`:85`), `settings/options`(`:93`), `theme`(`:102`), `font`(`:104`), `lang/language`(`:106`), `scale`(`:108`), `ghost`(`:66`), `hunt/growth/new/collect`. 영어 `/wask scale small|medium|large|next`(`Window.lua:153`), 탭 영어 이름(`Settings.lua:601-606`)도 받는다. `/와스크` 한글 별칭(`Core/Core.lua:19`)은 영어 클라이언트에서 쓸 일이 없고 무해. 도움말 문자열은 영어 번역 있음(`En_*`). **슬래시 쪽은 갭 없음** [관찰] |
| A14 | `Core/Onboard.lua`, `UI/Ghost.lua` | 안내 문구·투명 모드 | — | 입력 해석 없음. Ghost.lua 에 placeholder·힌트 없음 [관찰: 전체 읽음]. 입력줄에는 placeholder 가 아예 없다(`Window.lua:463-486`) |
| A15 | `Chat/MsgId.lua:12-13` 알파벳 `23456789ACDEF…`, `Chat/Chat.lua:21` `TITLE_MAX=24` | 질의 ID, 대화 제목(첫 질문 24자 자르기) | ID 는 ASCII 전용, 제목은 문자 단위 | 제목이 영어 문장 중간에서 잘림(`Where do I pick up th…`). 기능 문제 아님 |
| A16 | `Query/Collect.lua` (전체), `Query/Select.lua:1-6` | 수집 루틴(서비스가 요청), 모델 선택 SEL | Collect 는 클라이언트 언어 제목을 보냄 | Select 는 텍스트 해석 없음(모델 선택 프로토콜) [관찰]. Collect 는 `GetLocale`/`IsKo` 게이트가 없고(`CollectEnabled`은 기본 켬 `:98-101`) 서비스 `collect.py:87-91,139-157`(`_clean_title`·`merge`)도 로케일·한글 검사가 없다. 단 수집은 서비스가 `--collect quests` 또는 `data/ask/collect/request.json` 일 때만 요청한다(`collect.py:10`, `:493-518`: 큐가 비면 `idle`). 일반 영어 사용자에게는 발동하지 않고 영어 클라이언트로 수집을 돌리는 운영자가 있을 때만 `quest_titles_ko.json` 이 영어 제목으로 오염된다 [관찰: 코드, 오염 시나리오는 미검증] |
| A17 | `Chat/Refs.lua:74-77` `A.IsKo()`, `:539` `LearnNames` | 클라이언트 자료 언어 판정, 한글 이름 학습(NAMES 프레임) | koKR 전용 | 영어에서는 NAMES 를 보내지 않는다(올바름) [관찰: `run_tests.py:1392-1412` `locale_en`] |

### 1-B. 서비스(tools/wowf_ask/wask)

| # | 위치 | 하는 일 | 언어 가정 | 영어에서 깨지는 점 |
|---|---|---|---|---|
| S1 | `categories.py:35-60` `_KEYS`(7범주 키워드), `:111` `score`, `:126` `top_categories` | 질문→범주 점수 | 100% 한글 정규식(조사 접두 일치 `[가-힣]`), 영어 낱말 없음 | 영어는 전 범주 0점 → `general`. 하네스(`harness_for` `:521`, 퀘스트·성장 등 범주별 지침)가 안 붙고 `answer_shape`·연퀘·진행중·탈것 고지도 꺼진다 |
| S2 | `categories.py:63-76` `_INTENT_KEYS`/`tool_intents` (`:79`) | 도구 의도(talent/rank/spell_stats/ability_list/quest_gate/dungeon/place/recipe/vendor_drop/compare/slang) | 한글 | 영어 `[]`. 사전 조회 계획이 이름 없이 무엇을 먼저 부를지 정하지 못함 |
| S3 | `categories.py:102-104` `_SPLIT`/`_WORD`/`_STOP`, `:162` `plan_for` | 절 나누기(한국어 접속어 `그리고/그런데…`), 연관 판정(공유 낱말) | 영어 접속어(and/also/then…)·영어 불용어 없음. `_WORD` 는 `[A-Za-z]{3,}` 포함이라 영어 낱말도 잡지만 `the/what/where` 가 불용어에 없다 | 영어 복합 질문 쪼개기 불가, 연관 판정 오탐 |
| S4 | `categories.py:30-32` `MONSTER_SPELL`, `:326-339` `_SCOPE_KEYS`/`_GAME_RE`, `:360-382` `_ABSENT_*`, `:435-437` `_MOUNT_*`, `:456` `_SERIES_RE`, `:479` `_ZONE_QUEST_RE`, `:497` `in_log_quest_signal` | 신호별 고지(범위 밖, NPC 부재, 탈것 비용, 연퀘, 지역 퀘스트, 진행 중) | 한글 | 영어는 전부 False [관찰: probe2, 영어 4문장 × 5신호]. 계정·결제·런처 등 범위 밖 질문(`account` 등)을 영어로 해도 `SCOPE_NOTICE` 가 안 붙는다 |
| S5 | `stat_effects.py:31,37,43` `STAT_WORD_RE`/`STAT_POINT_RE`/`EFFECT_RE`, `:65` `find_stat`, `:75` `stat_effect_signal` | 능력치(지능/민첩/정신력) 1포인트 효과 질문 | 한글 | `What does 1 point of intellect do?`→False, `find_stat`→None [관찰: probe2]. 골든 문항 군 하나가 영어에서 통째로 꺼짐 |
| S6 | `grounding.py:95-135` `Lexicon`, `:137-206` `from_sqlite`, `:491-542` `find_mentions` | 질문·답 속 엔티티 이름 찾기(공백 토큰, 최대 6단어, 한국어 조사 떼기 `JOSA`) | `by_norm` = `name_ko` 만(`:112-119`), SQL 이 `WHERE name_ko IS NOT NULL`(`:170,173,175,180,196,199,202`) | 영어 이름 일치 0. 영어 전용 행(npc 4,784 / quest 214 / spell 893 / area 53 / item 1,491 [관찰: DB])은 `by_en` 에도 못 들어간다. `by_en` 은 `{s:Frostbolt}` 같은 **이름 토큰 해석 전용**(`:133`) |
| S7 | `prefetch.py:49-66` 낱말 정규식 12개, `:511-578` `plan`, `:537` | 사전 조회 계획: 체인·주제어(영/한), 엔티티(한), 특성·기술 조회, 탈것·능력치 선행 | 한글 정규식(`퀘스트|임무`, `\d+레벨`, `어디|위치`, `던전|…`), `_TALENT_WORD` `특성|포인트|빌드` | 영어는 `general`·호출 0 [관찰]. 예외: **체인 주제어는 영어 이름도 받는다**(`topic_vocab` `:83-106`, `(?<![가-힣A-Za-z])` `:521`): `Cozy Sleeping Bag`, `Look to the Stars` 는 매칭 [관찰: probe5] — 체인이 DB 에 2개뿐(`chains` 표 2행) |
| S8 | `prefetch.py:537` `if m.token is not None: continue` | 질문에 사용자가 친 `{q:ID}` 토큰은 무시 | — | `Where do I get {q:109}?`→general [관찰: probe5]. id 동봉 경로가 현재 없다는 근거 |
| S9 | `claude_runner.py:293-336` `validate_query`, `:187` `MAX_TEXT_CHARS=200`, `:190` `_LOCALE`, `:307` 기본 `koKR` | 입력 검증, 길이 200자 | 로케일 누락 시 `koKR` 로 간주(애드온은 빈 값이면 `locale` 필드 생략 `Meta.lua:480`) | 영어 클라이언트가 로케일을 못 읽는 예외 경로면 한국어로 처리됨(드문 경우) [관찰: 코드] |
| S10 | `answer_clean.py:22-31` `clean_text`/`clean_name`, `:19` `_NAME_OK` | 제어문자 제거·`<<<`/`>>>`/`|` 제거, 이름은 `\w \s ' ’ - · . , : ( ) 가-힣` 만 | `\w`(re.UNICODE)라 영어 OK | 영어 이름의 `! ? " & /` 는 공백으로 바뀜(`Pools of Vision!` 등). 기능에는 무해 |
| S11 | `claude_runner.py:511-532` `cache_key` | 답 캐시 키 = 의도·진영·종족·직업·레벨구간·지역 + 질문 정규화 해시(소문자) | **locale 이 키에 없다** | 같은 영어 문장을 koKR·enUS 클라이언트가 보내면 같은 키. 지금은 둘 다 한국어 답이라 드러나지 않지만 영어 답이 생기면 교차 오염(출력 슬라이스와 의존) |
| S12 | `claude_runner.py:489-501` `focus_entities`, `:481` `_FOCUS`, `:486` `_FOCUS_ANY` | 지시어 해소(그거/거기/그 퀘스트…) | 한글 | `what about that quest?`→`[]` [관찰: probe2] |
| S13 | `claude_runner.py:920-935` `WEB_NEEDED`, `local_sufficient` | `추천|공략|빌드|…` 가 있으면 로컬 우선 금지 | 한글 | 영어 `what is the best build`→None(매치 없음). 영어에서는 "웹이 필요한 질문" 판정이 사라져 `--local-first` 켜진 환경에서 로컬만으로 답하려 할 위험(현재 `matches` 가 비어 `local_sufficient`=False 라 실제로는 안전 [관찰: 코드 `:926`], 영어 이름이 매칭되게 되면 위험이 현실화) |
| S14 | `thread_policy.py:30` `_FOLLOW`, `:37` `_TAIL`, `:38` `_STOP`, `:64` `is_followup`, `:81` `view` | 이어 묻기 판정, 재질문(difflib 0.8), fresh(공통 낱말 없음) | 한글 지시어·조사·불용어. 영어 `_WORD` 는 있으나 불용어·지시어 없음 | [관찰: probe2] ① 무관한 두 영어 질문이 `what/the/best` 공유로 `keep`(`What is the best weapon…` → `What is the best zone…`). ② 실제 후속 질문(`how do I get there from Stormwind?`, `what about that quest?`)을 `is_followup` 이 못 알아본다(둘 다 False, `_FOLLOW` 에 영어 없음). 전자는 겹치는 낱말이 없어 `fresh`(이전 맥락 소실), 후자는 가짜 답 문장의 `about` 과 겹쳐 `keep` 이 나온 것이라 우연이다(프로브 입력 한계). ③ 재질문(요즘 쓰는 표현만 약간 바꿈)은 `difflib`+casefold 라 영어도 동작(`where is hogger` → requery) |
| S15 | `memory.py:52-60` `_clean`/`_same_q`, `:331-378` `record`, `:416-446` `entities_from_result` | 스레드 저장(질문 Q_MAX, 답 A_MAX, 요지), 대상 추출 | `_same_q` 는 공백·`?!.,~` 만 제거(**대소문자 구분**), 대상 `n=ko or n`, 질문·답 속 지역 추출은 `find_mentions`(한국어 색인) | 영어 질문의 지역은 스레드 대상(`a:<id>`)으로 안 남는다. 대소문자 다른 같은 질문이 `unresolved` 중복 제거에서 다른 질문 취급(소) |
| S16 | `qhistory.py:55-72` `persist_view`, `:23-35` `PERSIST_KEYS` | 질의 기록(JSONL): 질문 200자, UTF-8 안전 | 인코딩 중립 | `locale`/`lang` 이 `PERSIST_KEYS` 에 없어 나중에 한·영 질의를 분리 평가할 수 없다 |
| S17 | `persona.py:25-28` `NAME_MAX=12`/`STYLE_MAX=40`, `:100` `_ALLOWED`, `:296` `_EN_WORD_RX` | 호칭·말투 검수(사용자가 직접 입력하는 텍스트) | 한글+영문+숫자 허용, 영어 지시문 단어 사전 있음 | [관찰: probe3] 영어 8/12 통과(`Talk like a pirate`, `calm, concise and formal` …). 거부: `Speak in a formal and respectful tone please`(44자>40, `too_long`), `be witty, but keep it short & sweet`(`&` → `syntax`), `polite (formal) English`(괄호 → `syntax`). `answer in English`/`reply in French` 는 통과하는데 프롬프트가 "답은 한국어로"를 고정(`prompts.py:233`)해서 말투 필드가 사실상 언어 스위치로 오용될 여지. 거부 문구는 한국어(출력 슬라이스) |
| S18 | `playground.py:371` `locale: "koKR"`, `dashboard/playground.js:846` placeholder·aria-label(한국어), `:871` `maxLength`, `:58-62` 한글 조합 Enter 판정 | 플레이그라운드 입력 | 로케일 고정, UI 한국어 | 영어 질문을 보내도 로케일은 koKR → `refill_ko` 경로. IME/Enter/Shift+Enter 로직은 영어에서 문제 없음. 길이는 JS `.length`(UTF-16)과 Python `len`(코드포인트)이 달라 이모지 입력 시 1~2자 차이 [미검증] |
| S19 | `term_yeonque.py:1-103` | 답 후처리(연작→연퀘) | 한글 | 입력 해석이 아니라 출력 후처리. 영어 답에서는 무동작(무해). 출력 슬라이스로 이관 |
| S20 | `thread_policy.py:33` `_ASSUME`, `categories.py:74` `slang` 의도, `wiki/guides/korean-slang*.md` | 은어·해석 가정 | 한국어 은어 | 영어 은어(`DPS`, `LFG`, `kite`, `tank`)는 어디에도 없음. 영어권 은어는 모델이 알고 있어 필수는 아니나 로컬 위키가 근거를 줄 수 없다 |

---

## 2. 프로브 결과 (영어 15문 vs 한국어 대응문)

도구: `probe1.py`(categories + grounding + prefetch.plan, 로컬 DB `data/db/local.sqlite`·위키 `wiki/`, 읽기 전용, `python -X utf8 -I`). `Prefetcher.plan` 은 모델·네트워크 호출 없이 계획만 만든다. 한국어 대응문의 고유명은 DB `name_en`↔`name_ko` 로 맞췄다.

| # | 영어 질문 | EN 범주 / 의도 / 일치 / 조회 | 한국어 대응문 | KO 범주 / 의도 / 일치 / 조회 |
|---|---|---|---|---|
| 1 | Where do I pick up the quest Report to Gryan Stoutmantle? | `[]` / `[]` / `[]` / general, 0 | 그라이언 스타우트맨틀에게 보고 퀘스트는 어디서 받아? | quest·location / place / quest(109) / `local_quest` |
| 2 | What level should I be to enter Deadmines? | `[]` / `[]` / `[]` / general | 죽음의 폐광은 몇 레벨부터 들어가? | growth·location / dungeon / dungeon·place / `wiki_search`+`local_place` |
| 3 | Best talent build for a Warlock at level 20? | `[]` / `[]` / `[]` / general | 20레벨 흑마법사 특성 빌드 추천해줘 | growth / talent / — / `local_talent` |
| 4 | How much does the Mage trainer charge in Stormwind? | `[]` / `[]` / `[]` / general | 스톰윈드 마법사 교관 훈련비 얼마야? | **`[]`**(KO도 범주 없음) / `[]` / place(스톰윈드) / `local_place` |
| 5 | Hearthstone cooldown | `[]` / `[]` / `[]` / general | 귀환석 쿨타임 | `[]` / spell_stats / item(귀환석) / `local_item` |
| 6 | Where is Hogger? | `[]` / `[]` / `[]` / general | 들창코 어디 있어? | location / place / npc(448) / `local_npc` |
| 7 | recommend my next quest | `[]` / `[]` / `[]` / general | 다음 퀘스트 추천해줘 | quest / quest_gate / — / (quest 의도, 호출 없음) |
| 8 | Where can I buy Linen Bandage? | `[]` / `[]` / `[]` / general | 리넨 붕대 어디서 팔아? | location / place·vendor_drop / item·recipe / `local_recipe`+`local_item` |
| 9 | At what level do I learn Frostbolt rank 2? | `[]` / `[]` / `[]` / general | 얼음 화살 2랭크 몇 레벨에 배워? | growth(5) / rank / item·spell / `local_ability`+`local_item` |
| 10 | best place to grind at level 12 as Horde | `[]` / `[]` / `[]` / general | 호드 12레벨 사냥터 추천 | location / `[]` / — / **general**(KO도 조회 0) |
| 11 | how do I get from Stormwind to Ironforge | `[]` / `[]` / `[]` / general | 스톰윈드에서 아이언포지 가는 길 | location / place / place·uimap ×2 / `local_place`×2 |
| 12 | what should I do next at level 15? | `[]` / `[]` / `[]` / general | 15레벨인데 이제 뭐 해야 돼? | situation·growth / `[]` / — / general |
| 13 | Which professions are best for a Mage? | `[]` / `[]` / `[]` / general | 마법사 전문기술 뭐가 좋아? | profession / ability_list / — / `local_ability` **`20레벨 기술`**(오판 의심: 전문기술 질문에 능력 목록) |
| 14 | Where do I farm Mageweave Cloth for tailoring? | `[]` / `[]` / `[]` / general | 마법 옷감 어디서 파밍해? | location / place / item / `local_item` |
| 15 | how do I get reputation with Stormwind faction | `[]` / `[]` / `[]` / general | 스톰윈드 평판 올리는 법 | reputation / recipe(오판) / place·uimap + 주제어 `평판` / `wiki_search`+`local_place` |

추가 프로브:
- 영어 15/15 가 전 층에서 0이다. 질문 속 일부가 우연히 맞은 것은 체인 이름뿐(`How do I do Cozy Sleeping Bag chain`, `What is Look to the Stars?` → `local_chain`+`wiki_search`) [관찰: probe5].
- 혼합 입력 `Cozy Sleeping Bag 연퀘 어디서`→chain + quest·location. `Gryan Stoutmantle 퀘스트 어디서?`→범주만 맞고 이름은 못 찾음(부분 영어 이름 불일치) [관찰].
- 예시 버튼 문구: `Quests to do here`→`[]`, `Next goal for my class`→`[]`, `Grinding spots`→`[]`, `Next level`→`[]` vs 한국어 원문 `지금 위치에서 할 퀘스트`→quest·location, `이 직업의 다음 목표`→situation·growth [관찰: probe4].
- `thread_policy.view`(영어 스레드 11쌍, probe2): 재질문(`Where is Hogger?`→`where is hogger`)은 requery 로 동작. 무관 질문 쌍은 keep(오탐), 후속 질문은 fresh/keep 혼선(1-B S14).
- `Lexicon.from_sqlite` 의 영어 이름 비중: DB 영어 이름은 q 6,280(>3단어 32.0%), npc 15,835(5.0%), item 27,067(27.7%) — 한국어는 q 11.9%·npc 1.4%·item 15.1% [관찰]. `Lexicon.max_words` 는 이미 6 이라(`grounding.py:119` `min(6, …)`, 실측 6) 영어 다단어 이름의 단어 수 상한은 영어 일치를 켜도 문제없다(62개 6단어 초과 퀘스트만 부분 일치).

---

## 3. 애드온 이름 추천 색인

### 3-1. 지금 무엇을 색인하고 무엇을 삽입하나
- 색인 4종 q(퀘스트)·g(NPC)·s(기술·버프)·a(지역·던전) [관찰: `NameSearch.lua:6`]. **아이템은 색인에 없다**(어느 언어로도). 아이템은 `GetItemInfo` 링크 경로(`UI/InputLink.lua:110-122`)로만 들어간다.
- 생성기 `tools/gen_name_index.py:32-39` 의 SQL 은 전부 `name_ko`(비어 있으면 제외 `:33-38`, `usable` `:46-49`: 2자 미만·숫자만·`|`·탭·줄바꿈 제외). 이름이 같으면 가장 작은 id(`:55-58`). `ensure()`(`:86-101`)가 DB(`data/db/local.sqlite`, 없으면 `datapack/local.sqlite.xz` 해제)에서 만든다. 생성물은 `.gitignore:82` 대상이고 zip 빌드(`tools/build_addon_zip.py:28,90`)·dev 배포(`tools/addon_deploy.py:173`)·애드온 시험(`dev/WowAsk/tests/run_tests.py:13257`)이 `ensure()` 를 부른다.
- 삽입: `A.SuggestAccept`→`A.InputLinkText(it.k, it.id, it.name)`(`UI/Suggest.lua:143-151`). q 는 `|Hquest:id:0|h[이름]|h`, g/s/a 는 `|Hwfa:g|…|h` 등(`InputLink.lua:124-138`). 이름은 **색인 언어(한국어)**.
- enUS 에서 일어나는 일: 영어 이름을 쳐서 한국어 색인이 못 찾음(없음). 퀘스트 고르기·Alt+클릭은 클라이언트 언어(영어)로 삽입하는 반면 이름 추천만 한국어 색인이라 **두 삽입 경로의 언어가 갈린다**. 클라이언트 언어와 DB 이름의 불일치는 "추천"이 아니라 "삽입 이후 서비스 해석"에서 터진다(0절 2번).

### 3-2. 영어 색인 가능성과 비용 (스크래치에서 읽기 전용 생성)
`gen_en.py`: 생성기와 같은 규칙으로 `name_en` 색인을 만들어 스크래치(`...\scratchpad\enidx\Names_{q,g,s,a}_en.lua`)에 썼다. repo 는 건드리지 않았다.

| 종류 | KO 행 | KO 바이트 | KO zlib | EN 행 | EN 바이트 | EN zlib | 대소문자만 다른 충돌 |
|---|---|---|---|---|---|---|---|
| q | 4,555 | 132,977 | 52,775 | 4,638 | 121,713 | 51,334 | 1 |
| g | 10,698 | 289,031 | 108,900 | 14,254 | 317,666 | 134,208 | 1 |
| s | 4,973 | 127,983 | 48,760 | 5,182 | 120,428 | 48,750 | 0 |
| a | 1,132 | 26,593 | 11,134 | 1,190 | 24,424 | 10,928 | 2 |
| 합 | 20,358 | 576,584 | 221,569 | 25,264 | 584,231 | 245,220 | |

- 애드온 크기 영향: 원본 +584KB(+101%), zip 기준 +245KB. 한국어+영어 합 1.16MB [관찰].
- Lua 메모리: 한국어 색인+Meta 적재 후 힙 678.7KB, 영어 4종 추가 후 1,249.3KB(**+570.6KB**) [관찰: lupa 5.1, GC 2회 후]. 적재 시간 85ms(이 값에는 파이썬 파일 읽기 포함) [관찰: lupa]. 인게임 TOC 로드 시간·힙은 [미검증: WoW 클라이언트 Lua]. 긴 문자열 상수라 파일 파싱은 가볍다 [관찰: 한국어 4종이 각 1~3ms].
- 검색 시간 [관찰: lupa]: 한국어 4종 합 한 번 10~16ms. 영어 한 종류당 0.6~11ms, 최악(미스) 12~38ms. `run_tests.py:9563` 의 "평균 50ms 미만" 한도(`dt < 50`)에 영어 가세하면 헤드룸이 줄어든다. WoW 인게임은 이보다 느릴 수 있다 [미검증].
- **필터 필수**: DB 영어 이름에 내부·테스트 행이 많다 [관찰: 정규식 샘플]. q 149/6,280, g 642/15,835, s 281/30,765, a 36/1,464 가 `<UNUSED>`, `[UNUSED] …`, `Waypoint (Only GM can see it)`, `<TEST> …`, `(Old) …`, `… UNUSED`, `Advanced Target Dummy…` 류. 한국어 색인은 `name_ko` 가 비어 있지 않은 행만 쓰므로 이 오염이 덜하다. 영어 색인은 접두 필터(`<`, `[UNUSED]`, `UNUSED`, `zz`, `Copy of`, `World … Trainer` 등)와 NPC 는 `in_data`/배치 여부 기준 필터를 생성기에 넣어야 한다. 영어 색인에서 `Deadmines` 를 치면 `Not Used Deadmines`, `Unused The Deadmines 002` 가 후보에 섞이고 `Frostbolt` 는 `Copy of Frostbolt` 가 섞였다 [관찰].
- **로드 전략은 TOC 한계 때문에 선택해야 한다.** `WowAsk.toc` 는 조건부 로드 문법이 없다(`dev/WowAsk/WowAsk.toc:19-67` 가 파일을 무조건 나열). 선택지 [결정 보류]: (a) 두 색인 모두 항상 로드(+570KB 힙), (b) LoadOnDemand 하위 애드온 `WowAsk_NamesEn` 을 `GetLocale()~="koKR"` 일 때 `LoadAddOn` (TOC 하나 더·CurseForge 프로젝트 분리 필요), (c) 로케일별 zip. (a)가 가장 단순하고 (b)는 한국어 사용자의 메모리를 지킨다.

### 3-3. 영어 검색에서 필요한 검색 규칙 [관찰: 영어 색인 시뮬]
- 대소문자: `hogger`→0건, `frostbolt`→0건(색인은 원형, 검색은 평문 find). 소문자 키 컬럼을 같이 두거나 질의를 단어 첫 글자 변형으로 패턴화해야 한다(영어 색인에서만).
- 소음 [관찰: lupa, `NameSearchKind` 직접 호출이라 `NAME_MIN_CHARS`·대소문자 정책을 우회한 값이니 상한 추정으로 읽을 것]: 일상 영어 낱말 29개 중 18개가 영어 색인에서 후보 1건 이상(`the` 120, `to` 120, `do` 118, `be` 112, `for` 95, `up` 90, `my` 49, `how` 28, `quest` 16). 한국어는 14개 중 9개(`마법사` 53, `목표` 16, `퀘스트` 7). 실제 `NameQueries` 는 2자 미만을 거르므로(`NameSearch.lua:93`) `I`/`a` 는 안 뜨지만 `do/to/in/is/my/up/be` 는 뜬다. 영어는 최소 3자, 불용어 제외, 가운데 일치는 4자 이상만 허용 등 영어 전용 튜닝이 필요하다.
- 끝 구두점: `Hogger?` 의 `?` 가 질의에 포함됨(`NameQueries` 는 `%S+` 분할만, `:88`). 영어 입력은 문장 끝 구두점 제거가 필요.
- 4단어 이상 영어 이름(퀘스트의 32%)은 `MAX_WORDS=3` 이라 접두 일치는 못 하지만 가운데 일치 폴백이 작동한다(`Report to Gryan`→`Report to Gryan Stoutmantle#109` [관찰]).

### 3-4. 삽입 이름과 서비스 해석을 맞추는 방법 (설계 메모)
- 삽입 이름을 클라이언트 언어로 맞추면(영어 색인) 입력은 자연스럽지만 서비스가 해석 못 한다(0절 2번). 따라서 이름 삽입과 별개로 **전송에 `ents`(링크의 종류·id 목록) 필드를 더하는 것이 언어 비의존 해법**이다. 프레임 오버헤드는 링크당 약 10바이트, `FRAME_MAX=3500` 에 충분.

---

## 4. 입력 언어 선택 UX와 한국어 고유 내용

- **프레임의 언어 정보**: `locale`(= `GetLocale()`) 하나뿐(`Query/Query.lua:186-192`, `Core/Meta.lua:480`). 서비스 쪽 파싱은 `service.py:208` 가 `("intent","race","faction","class","level","locale","text")` 를 q 에 옮기고 `claude_runner.validate_query` 가 검증한다(`:307-311`). `lang`(UI 언어)·`qlang`(질문 언어) 필드는 없다.
- 두 설정이 의미가 다르다: 표시 언어 `A.Lang()`(`Core/Locale.lua:20-27`: 저장값 우선, 자동이면 koKR→ko 그 외 en)와 자료 언어 `A.IsKo()`(`Chat/Refs.lua:74-77`: koKR 만). 한국 클라이언트에 영어 UI 를 고른 사용자(`WowAskDB.lang="en"`)나 영어 클라이언트에 한국어 UI 를 고른 사용자의 질문 언어·답 언어를 서비스가 알 길이 없다 [관찰: `run_tests.py:3264` `MOCK.locale="enUS"; WowAskDB={lang="ko"}` 케이스가 이미 존재하나 서비스로의 전송은 검증하지 않음].
- **제안(핵심 한 줄)**: Q 에 `lang`(= 표시 언어, 2자 `ko|en`) 필드를 더한다. 바이트 약 8, 구형 서비스는 `validate_query` 가 모르는 키를 버리므로 호환(키 화이트리스트 `service.py:208`)이고 신형은 이 값으로 답 언어·이름 언어·하네스 사전을 고른다. `locale` 은 이름 사전(ko/en)을 고르는 용도로 남는다. 답 언어는 출력 슬라이스(prompts)와 같이 결정해야 한다.
- **입력 영역의 한국어 고유 콘텐츠**:
  - 입력줄에는 placeholder/힌트가 없다(`Window.lua:463-486`) [관찰].
  - 예시 버튼 두 개(`Window.lua:449-450`) = 한국어 일반 문구이며 은어는 아님. 영어 번역은 있다(`En_UI.lua:32-33`) 그러나 번역된 라벨이 곧 질문 글이라 영어 서비스 분류에 걸려야 의미가 있다(A11).
  - 프리셋 버튼 `추천 사냥터`/`다음 레벨 성장`(`Window.lua:447-448`, `PRESET_LABEL` `Query.lua:342`)은 intent id 로 전송되고 번역 라벨은 표시용이라 안전. 서비스 `PRESET_NAMES`(`service.py:113`)는 한국어이며 출력 슬라이스.
  - 플레이그라운드 `placeholder: '질문을 입력하세요(Enter 전송, Shift+Enter 줄바꿈)'`, `aria-label: '질문'`(`dashboard/playground.js:846`), `'${n}자까지입니다'`(`:430`), `'보내기(Enter)'`(`:875`) — 한국어 하드코딩(대시보드 슬라이스와 겹침).
  - 은어: 위키 `korean-slang*.md`·별칭표(76건, 28 던전/21 개념/17 특성…)는 100% 한국어 은어. 영어 은어 층은 없다.
- 사용자가 눈치채기 쉬운 갭: `/와스크` 한글 별칭(`Core/Core.lua:19`), `/wfa 추천|설정|테마|글꼴|언어|크기` 한글 별칭은 영어 별칭이 모두 병행 지원되므로 갭 아님(A13).

---

## 5. 메모리·질의 기록의 한국어 가정

- `memory.py`(스레드 메모리): 저장 필드 질문(`Q_MAX`)·답(`A_MAX`)은 언어 중립 문자열. 한국어 가정 두 곳: (1) `_same_q`(`:57-59`)가 대소문자를 구분하는 비교라 영어 재질문 중복 제거가 약하다. (2) `entities_from_result`(`:416-446`)의 지역 대상 추출이 `grounding.find_mentions`(한국어 색인) 의존이라 영어 질문의 지역은 스레드 대상에서 빠진다. 결과로 `focus_entities`(지시어 해소 후보)가 영어 질문 뒤에서 비어 있을 수 있다(`claude_runner.py:489-501`). 또 `thread_blocks`(`claude_runner.py:440-478`)의 라벨 `[이전 대화(...)]` 등 프롬프트 골격이 한국어(출력/프롬프트 슬라이스).
- `thread_policy.py`: 1-B S14 참조(영어 지시어·불용어·꼬리 없음).
- `qhistory.py`: 질문 원문(`QUESTION_MAX=200`)은 인코딩 안전하게 저장(`persist_view` `:55-72`). `locale`/`lang` 미기록(S16) → 영어 질의 통계·회귀 분리에 필요.
- `claude_runner.cache_key`(`:511-532`): 질문 해시는 `lower()` 로 영어 대소문자 접힘, 로케일 미포함(S11).
- 영구 `data/ask/queries.jsonl`·스레드 파일은 영어 질문이 들어가도 깨지지 않는다 [관찰: `ensure_ascii=False` + UTF-8].

---

## 6. 작업 항목 (T1-xx)

크기: S ≤ 0.5일, M ≤ 2일, L > 2일. 의존은 선행 ID. 검증 칸의 "기존 시험"은 확장 대상.

| ID | 제목 | 파일 | 크기 | 의존 | 검증 |
|---|---|---|---|---|---|
| **T1-01** | 이중언어 골든 질문 표와 순수 함수 시험 틀 | 새 `tools/wowf_ask/bench/eval_capability_en.json`(영어 문항+기대 범주·의도·일치·조회) 또는 `tools/wowf_ask/test_i18n_input_golden.py`; 기대값은 사람이 정함(KO 기준선이 틀린 3문항 포함) | S | — | 2절의 15쌍을 `plan_for`/`tool_intents`/`Prefetcher.plan` 에 걸어 `expectedFailure` 로 시작해 각 T1-xx 가 풀 때마다 해제. 한·영 같은 기대값 표(`pair_id`, `ko`, `en`, `cats`, `intents`, `tools`) |
| T1-02 | 수집(`QT`) 로케일 게이트 | `dev/WowAsk/Query/Collect.lua`, `tools/wowf_ask/wask/collect.py:87-91,139-157`(`_clean_title`/`merge`) | S | — | 신규: enUS 모의 + `--collect` 켠 서비스에서 `quest_titles_ko.json` 이 영어 제목으로 안 바뀐다; 기존 `test_collect.py` 확장. (운영자 운영 규칙으로 막는 대안도 가능) |
| T1-03 | 전송에 링크 id 동봉(`ents`) + 서비스 사용 | `dev/WowAsk/Core/Meta.lua`(CleanText 짝 함수·`QueryFields`), `claude_runner.validate_query`, `prefetch.py:537` | M | T1-01 | 새 Lua 시험(`run_tests.py` suggest·quest_picker 곁): 링크 3종을 넣고 Q 프레임에 `ents=q109,g448,…` 가 실리는지; 서비스: `plan()` 이 `ents` 를 최우선 엔티티로 쓰는지. 언어 무관이므로 한·영 둘 다 이득 |
| T1-04 | Q 프레임에 `lang` 필드 추가 + 서비스 보존 | `Core/Meta.lua:472-483`, `service.py:208`, `claude_runner.py:293-336`, `qhistory.py:23-35`(PERSIST_KEYS), `playground.py:371` | S | 출력 슬라이스와 정합 | `test_addon_fields.py`(`locale="enUS"` 케이스 `:153,159`) 확장, `run_tests.py:280` Q 기본 필드 검사에 `lang` 추가 |
| T1-05 | 영어 범주·의도 키워드 사전 | `categories.py:35-76`(`_KEYS`, `_INTENT_KEYS`), `:102-104`(`_SPLIT`/`_STOP`), `:326-339`/`:435-479`(신호들), `claude_runner.py:920`(`WEB_NEEDED`) | M | T1-01 | `test_categories.py` 에 영어 클래스 추가(`ClassifyTest` 구조 `:15-40`), `test_categories_golden.json` 해시 표는 한국어 해시 불변 확인(회귀 방지) 후 영어 문항 해시 신설 |
| T1-06 | 영어 엔티티 본문 일치(Lexicon) | `grounding.py:95-206`(`by_norm` 영어 확장·`name_ko IS NOT NULL` 제거), `:491-542`(`find_mentions` 영어 불용어·최소 길이·소유격 `'s` 처리), `prefetch.py:511-578` | M | T1-01, T1-05 | `test_grounding.py`·`test_grounding_svc.py`·`test_local_foreverdb.py` 영어 케이스. 영어 오탐(`the`, `of` 등 영어 일반어 이름: `Light`, `Rage`…) 방지 시험 |
| T1-07 | 영어 prefetch 낱말·레벨 정규식 | `prefetch.py:49-66`(`_QUEST_WORD`,`_LEVEL_WORD`=`level 20`/`lv20`,`_PLACE_WORD`,`_DUNGEON_WORD`,`_TALENT_WORD` 등) | M | T1-05, T1-06 | `test_prefetch.py` 영어 케이스(질문 2·3·6·9) |
| T1-08 | 영어 능력치 질문 | `stat_effects.py:31-43,65-75` | S | T1-05 | `test_int_stat.py`·`bench/eval_int_stat.json` 영어 쌍 추가 |
| T1-09 | `thread_policy`/`focus_entities` 영어화 | `thread_policy.py:30-38,64`(`_FOLLOW`, `_STOP`, `_TAIL`), `claude_runner.py:481-501`(`_FOCUS`) | S–M | T1-01 | 전용 시험이 없다(`thread_policy` 를 쓰는 시험은 `test_int_stat.py`·`test_cache_route.py` 뿐 [관찰: grep]) → 새 `test_thread_policy.py` 에 영어 쌍: 무관 질문은 `fresh`, `how do I get there`·`what about that quest`는 `keep`(probe2 의 6건을 표로 고정) |
| T1-10 | 영어 이름 색인 생성기 + 필터 | `tools/gen_name_index.py`(영어 색인, 소문자 키, `<UNUSED>`·GM·Dummy 필터), `dev/WowAsk/Data/Names_{k}_en.lua`(생성물) | L | T1-11 | `gen_name_index.py --check` 에 영어 포함; 새 시험: 영어 색인 행수·필터 수치(오염 접두 0건), 파일 크기 상한(≤ 600KB) |
| T1-11 | 이름 색인 로드 전략 결정과 적용(항상/LOD/로케일 zip) | `dev/WowAsk/WowAsk.toc`, `tools/build_addon_zip.py:28,90`, `tools/addon_deploy.py:173` | M | — | 크기·힙 수치(인게임 [미검증])를 측정해 정하고 `test_addon_zip.py`·`test_addon_variants.py` 확장 |
| T1-12 | 영어 검색 규칙(대소문자, 최소 3자, 불용어, 구두점, 가운데 일치 4자 이상) | `dev/WowAsk/Core/NameSearch.lua:8-12,22-49,72-100`, `UI/Suggest.lua` | M | T1-10 | `run_tests.py:9423-9567`(`sc_suggest`) 에 enUS 모의(`MOCK.locale="enUS"`, `run_tests.py:1397` 방식) 케이스: `hogger`→`Hogger`, `the`→없음, `Hogger?`→`Hogger`, 평균 검색 시간 한도 유지 |
| T1-13 | 삽입 이름 = 클라이언트 언어, 한국어 이름 삽입 시 글꼴 확인 | `UI/Suggest.lua:143-151`, `UI/InputLink.lua:128-138`, `UI/Kit.lua:133-136` | S | T1-10 | enUS 모의에서 `SuggestAccept` 가 영어 링크를 넣는지, koKR 은 불변(한국어 시험 회귀) |
| T1-14 | 퀘스트 제목 길이·이스케이프 정책 | `dev/WowAsk/Core/Meta.lua:8,380-387`(`QUEST_CHARS` 30→60 등), `claude_runner.py:258`(`clean_name(…,40)`), `service.py:3304-3318`, `autolink.py` | S | — | 신규: 영어 제목 536개 중 상한 초과 수 0 확인 시험, `,`/`~` 제목 81개 처리(이스케이프) 확인; `test_autolink*.py` 영어 케이스 |
| T1-15 | 예시 버튼 영어 분류 보장 | `UI/Window.lua:444-457,969-972`, `categories.py`(T1-05 키워드에 두 문구 포함) | S | T1-05 | `Quests to do here`→quest·location, `Next goal for my class`→situation·growth 단위 시험; 또는 버튼을 intent id(`here_quests`/`next_goal`)로 바꾸는 대안 |
| T1-16 | 플레이그라운드 로케일·언어 선택, 영어 placeholder | `playground.py:371`, `dashboard/playground.js:430,846,875` | S | T1-04 | `test_playground.py`·`test_playground_api.py`에 `locale:"enUS"` 케이스, 대시보드 슬라이스와 문구 공유 |
| T1-17 | 페르소나 영어 정책(길이·문자 허용) 결정 | `persona.py:25-28,100`, `dev/WowAsk/UI/Persona.lua:140-178` | S | 정책 결정 | `test_persona.py`·`persona_cases.py` 에 영어 정상 문장 10개와 `&`,`(…)`,44자 케이스. 말투 필드의 `answer in English` 허용 여부는 출력 슬라이스와 정합 |
| T1-18 | 영어 평가 세트 신설(영어 능력 문항 + 경로 행렬) | `tools/wowf_ask/bench/eval_capability_en.json`, `eval_run.py`/`eval_matrix.py` | M | T1-01 | 현재 모든 평가 세트가 100% 한글이다 [관찰: eval_capability 156/156, route 7/7, int_stat 5/5, route_matrix 12/12, grounding 74/74 한글 포함]. `test_eval_harness.py`·`test_eval_adapter.py` 에서 영어 세트 로딩·채점 확인 |
| T1-19 | 캐시 키·질의 기록에 언어 반영 | `claude_runner.py:511-532`(`cache_key`), `service.py:544`(`answer_sig`), `qhistory.py:23-35` | S | T1-04, 출력 슬라이스 | `test_cache_route.py` 확장: 같은 영어 문장이 `ko`·`en` 에서 다른 키 |
| T1-20 | 영어 은어·영어 별칭층(필요 판단) | `wiki/aliases/`, `wiki/guides/` | M(선택) | T1-06 | 먼저 영어 질문 수집 후 필요성 판단. 별칭표는 런타임 미사용이므로 사용하려면 `prefetch` 연결부터 새로 만들어야 한다 |
| T1-21 | 도움말·슬래시 문서화(영어 사용법) | `dev/WowAsk/Core/Main.lua:115` | S | — | `locale_sweep` 시험(`run_tests.py:10134`)은 이미 한글 잔류를 검사. 슬래시는 갭 없음이라 선택 항목 |

권장 순서: T1-01 → (T1-03, T1-04, T1-14, T1-02) 병렬 → T1-05~T1-09(서비스) → T1-10~T1-13(색인) → T1-18, T1-19. T1-03 이 선행되면 T1-06 의 이름 일치 정확도 요구가 낮아진다(링크로 고른 경우 id 확정).

---

## HEAD 해시 / 확인한 것 / [미검증]

- HEAD: `433c6a7` (브랜치 main, 작업 트리는 감사 시작 때와 동일; repo 파일 수정 없음, 쓴 것은 이 보고서와 스크래치 프로브뿐)
- 확인한 것 [관찰]:
  - 코드 전부 읽음: `Core/NameSearch.lua`, `UI/Suggest.lua`, `UI/InputLink.lua`, `Core/Main.lua`, `Core/Locale.lua`, `UI/Ghost.lua`, `Core/Meta.lua`(1-150, 300-600), `Query/Query.lua`(160-355, 560-768), `UI/Window.lua`(440-520, 810-990), `Chat/Refs.lua`(55-100, 340-400, 520-582), `UI/QuestPicker.lua`(1-120), `tools/gen_name_index.py`, `categories.py`, `thread_policy.py`, `grounding.py`(25-135, 430-545), `prefetch.py`(49-110, 469-580), `claude_runner.py`(293-336, 489-532, 905-1000), `memory.py`, `qhistory.py`, `persona.py`(1-110), `collect.py`(87-170, 493-600), `playground.py:360-395`, `dashboard/playground.js`(전체 grep), `service.py`(2425-2480, 2630-2670, 3175-3210, 3304-3320).
  - 실행: 영어/한국어 15쌍 categories·grounding·prefetch.plan(`probe1.py`), thread_policy·stat_effects·신호(`probe2.py`), persona(`probe3.py`), 예시 버튼(`probe4.py`), 토큰·체인(`probe5.py`), 애드온 `NameSearch`/`NameSuggest` 를 lupa(Lua 5.1)로 실제 Data·Meta.lua 와 함께 구동(`probe_ns.py`), 영어 색인 생성 크기(`gen_en.py`), DB 통계(`name_en` 행수·단어 수·30자 초과·내부 행).
  - 평가 세트 5종 한글 비율(bench/*.json, eval_grounding/questions.json): 영어 문항 0.
  - `slang_aliases.json` 런타임 미사용(소비자는 `test_slang_aliases.py` 뿐).
- [미검증]:
  - 인게임 Lua 힙·TOC 로드 시간·키 입력당 검색 시간(여기 수치는 모두 lupa).
  - `SetMaxLetters(1000)`·`GetUTF8CursorPosition` 단위(문자 vs 바이트), `SetCursorPosition` 단위(`InputLink.lua:17-23`, `Window.lua:842-843` 주석이 이미 [미검증]).
  - enUS 클라이언트에서 `GetItemInfo`/`C_QuestLog.GetInfo`/`C_Spell.GetSpellLink` 가 영어를 돌려주는지(코드는 영어를 전제로 `RefName` 이 `r.n` 으로 폴백; 실제 반환 언어는 클라이언트 확인 필요), enUS 기본 글꼴의 한글 글리프 유무.
  - 영어 질문이 들어왔을 때 모델이 어떻게 답하는지(프롬프트가 한국어 답을 고정해 두었다는 코드 사실만 확인; 출력 슬라이스).
  - T1-02 의 오염 시나리오(영어 클라이언트로 수집을 돌린 운영자): 코드상 가능하다는 것만 확인, 실제 발생 이력 없음.
  - 영어 이름 색인의 내부·테스트 행 필터 규칙의 완전성(정규식 샘플로 개수만 추정).

# 02. 도구 출력 + 데이터 계층 영어화 감사 (읽기 전용)

- 범위: `tools/wowf_ask/wask/{local_mcp,localdb,wowdb,wowdb_proxy_mcp,wowf_io,api_catalog,datapack,entities,collect,routing_geo,wiki,wiki_mcp}.py`, `tools/wowf_db/*`, `data/db/local.sqlite`(읽기 전용 `mode=ro`), `data/db/raw/*`, `wiki/`, 관련 테스트.
- 표기: `[관찰]` = 이 PC에서 코드를 읽거나 실행해 확인, `[미검증]` = 추정·외부 확인 필요. 아래 모든 숫자는 `data/db/local.sqlite`(HEAD 433c6a7 시점 빌드 71346)에서 직접 센 값이다.
- 임시 스크립트(저장소 밖): (임시 폴더), `match2.py`, 결과 `matrix.json`.
- 한 줄 결론: **영어 입력 매칭은 이미 대부분 동작**한다(`name_en` 을 같이 검색). 영어화의 실제 공백은 (a) 도구가 돌려주는 설명 문장·라벨·안내문이 한국어뿐이라는 것, (b) DB 에 영어 설명 열이 없다는 것(원천 일부는 raw 에 이미 있음), (c) 아이템 5,213건에 영어 이름이 없다는 것, (d) 일부 로직이 한국어 문장 정규식에 묶여 있다는 것이다.

---

## 1. 도구별 출력 형태 (한국어 vs 중립, name_ko NULL 처리)

### 1.1 공통 구조 [관찰]

| 항목 | 내용 | 앵커 |
|---|---|---|
| 도구 정의(모델에 보이는 프롬프트) | 29개, 43,936바이트, **한글 5,821자**. 도구 설명과 인자 설명이 전부 한국어 | `local_mcp.py:207-518` (`TOOLS`) |
| 코드 안 한국어 문자열 리터럴 | local_mcp.py 647개, 한글 13,573자(주석·docstring 제외). 그중 모듈 최상위(상수·`TOOLS`·노트) 250개 6,676자 | AST 집계 |
| 한글 총량(주석 포함) | local_mcp.py 26,397자, localdb 1,573, wowf_io 1,280, wiki 1,015, wiki_mcp 418, collect 1,301 | 집계 |
| 오류·빈 결과 문구 | 전부 한국어 평문. 예: `"로컬 DB 에 그 이름의 {kind} 가 없습니다(0건은 정상 결과)…"` | `local_mcp.py:1031`, `NOT_FOUND_NEXT` 559-568, `handle` 6679-6692 |
| 표 없음 안내 | `"로컬 DB(enchants)에 그 이름이 없거나…"` 류 | `_wout/_wfind` 2045-2093 |
| 공통 꼬리 | `forever_note_use`, `forever_note[].text`(17건 전부 한국어), `status_note`, `OM_NOTE`, `DELTA_NOTE`, `WAGO_NOTE` 가 거의 모든 응답에 붙음 | 111-186, 270, `_forever_attach` 6633 |
| 프롬프트 해시 고정 | `test_prompt_hashes.py` 가 `TOOLS` 정의 해시를 고정 → 영어 TOOLS 는 로케일별로 별도 해시가 필요 | `test_prompt_hashes.py:1-6, 30-34` |
| 이름 ko/en 병기 방식 | 키 이름이 `name_ko`/`name_en`(값 NULL 이면 키 생략) | `_ref` 984-1003, `_row` 738-752 |
| name_ko 가 있으면 한국어 우선 코드 | `name_ko or name_en` 형태 39곳, 반대(`name_en or name_ko`)는 **0곳** | grep: 580, 905, 954, 1475, 1570, 1607, 1741, 2036, 2595, 2643, 2650, 2698, 3222, 3281, 3603, 4152, 4296, 4804, 4859, 4921, 5021, 5063, 5072, 5088, 5095, 5155, 5165, 5261, 5315, 6409 … |
| name_ko NULL 처리 3가지 | (A) 키 생략만 하고 표시 없음(`_ref`, `local_search`, `_wrap` 후보, `local_get`/`local_npc`/`local_item` 본문). (B) `display_name` = `영문(한국어 이름 미확인)` + `name_ko_missing:true`. (C) `name_ko or name_en` 로 영어가 조용히 대체 | (B) `MISSING_KO` 183, `_disp` 3726-3730, `_names` 6046-6050, 카탈로그 4957; (B) 사용처: `local_find_text` 3944-3947, `local_zone_quests` 4306-4309·4465-4468, `local_zone_xp` 4768-4770, `_gate` 4080-4105, `local_quest_series` 6082 |
| **`_disp` 의 영어 억제** | 한국어가 있으면 **영어를 버리고 한국어만** 표시(`display_name`). 영어 사용자에게 `display_name` 은 한국어가 된다 | `_disp` 3727: "한국어가 있으면 그것만" |
| 한국어 이름이 없을 때 표시 문자열 | `(한국어 이름 미확인)` 이 영어 이름 뒤에 붙음 → 영어 모드에서는 소음. `autolink.drop_ko_missing`(994-1032)와 `service.py:3199`, `test_ko_missing.py` 가 이 문구를 지우는 로직까지 갖고 있음 | |

### 1.2 도구별 표 (29개) [관찰: `matrix.py` 실행 + 코드]

한글 수 = 영어 쿼리로 실제 호출했을 때 응답 안 한글 글자 수(영어 입력이어도 한국어 문장이 섞여 나옴).

| 도구 | 영어 입력 결과 | 한국어(비중립) 필드·라벨 | 중립 필드 | name_ko NULL 시 | 앵커 |
|---|---|---|---|---|---|
| `local_search` | 동작(영어 정확·접두·부분, 대소문자 무시) | `notes[0]`(지역이면 local_zone_quests 안내 1문장), 오류문 | `kind,id,match,in_data,faction,race_ok,count`; `name_ko`/`name_en` 값 | (A) 키 생략. **한국어만 있는 4,161 아이템은 `name_en` 없음(예: id 202254 는 `in_data:false`)** | 1155-1170, 1053-1085 |
| `local_get` | id 로 행 그대로 | 행 전체 = `description_ko`, `effect_ko`, `subname_ko`, `objectives_ko`, `slot_ko`, `bonding_ko` 등 DB 열 이름 그대로 | 숫자 열 | (A) | 1172-1186, `_row` |
| `local_quest` | 동작 | `objectives_ko`(영어 `objectives_en` 병기), `repeatable_note`, `gate.reason`/`blocked_by` 문구, `progress` 문구(~300자), `xp_estimate` 설명, `series_hint` | `level,min_level,race_mask,faction,pre_quests_mode,gate.state` | (A) | 1188-1237, 1202, 4046-4138, 5432 |
| `local_npc` | 동작 | `subname_ko`(영어 `subname_en`), `gold_per_kill.avg_text`("10코퍼"), `rep_discount.applies_to`("이 교관의 훈련 비용"), `locations_note`, `roaming_note`, `route.pattern_ko`, `locations_by_map[].map_name`(한국어 우선) | 좌표·id | (A). id 200 은 `name_en` 만 | 1381-1412, 870-921, 981 |
| `local_item` | 동작 | `bonding_ko`, `slot_ko`, `effect_ko`/`effect_resolved_ko`(한국어 문장), `description_ko`, `sell_price_text`("팔 수 없음"/"1골드 5실버"), `drop_rates_note`, `overridden.*.source`("QuestieDB(base+delta 계층)"), `note`("품질은 로컬 DB에 없다…") | `quality,item_level,stats{Agility…},class_id,subclass_id,bonding` | (A). 한국어 전용 아이템은 `name_en` 없이 `slot_ko`·`note` 만 | 1841-1913, 127-131, `_money_ko` 175-179 |
| `local_spell` | 동작(대소문자 무시) | `description`·`aura_description`(한국어 문장), `rank_ko`("12 레벨"), `stats.costs[].type_ko`("마나"), `abilities[].skill_line_ko`, `note` | `stats.cast_time_s` 등 수치, `effects[]` | (A). id 4 는 `name_en` 만 | 2262-2297, 2158-2205 |
| `local_ability` | 동작 | `ranks[].desc`(한국어), `rank_ko`, `skill_line_ko`, `train_cost_text`("11골드 50실버"), `train_source`, `rep_discount_note` | `spell_id,learn_level,stats` | (A) | 2374-2456 |
| `local_talent` | `spec`/`class` 영어 동작, `name` 은 이름 일치만 | `specs[].spec`, `nodes[].name`, `pre[]` = **`name_ko or name_en`**(한국어 우선, 설명 `desc_resolved_ko`), `rules_status`, `layout`, `player.note`, `class_ko` | `row,col,max_rank` | (C) 영어로 조용히 대체 | 2519-2713 (2643, 2650, 2698), 2723 |
| `local_recipe` | 동작 (profession "First Aid" 가능) | `profession_ko`, `training_ranks[].rank_ko`, **`rank_en`: "수습(Journeyman)"(한국어+영어 합성)**, `cost_by_standing` 의 **키가 한국어 단계명**("중립적","약간 우호적"…), `cost_text`, `title`(NPC 직함), `note`, `range_hint` | `skill_line, trivial_low/high, reagents` | (A) | 2894-2935, 2754 `RANK_KO`, `rs.STANDING_KO` |
| `local_recipe_range` | 동작 | 위와 동일 + `profession`(한국어 이름으로 정규화되어 반환: "응급치료") | `skill_from/to` | (A) | 2936-3014 |
| `local_enchant` | 동작(`Minor Wizard Oil`), "Enchant Bracer" 는 DB 에 없는 이름(데이터 문제) | 오류문 | `effects` | (A) | 3021-3026 |
| `local_achievement` | 동작(`Explore Elwynn`) | `description_ko`, `reward_ko`, `category_ko` | `points,faction` | `title_ko` NULL 71건 → (A) | 3033-3039 |
| `local_faction` | 동작 | `description_ko`(57행), `parent_ko` | `reputation_index,side` | (A) | 3040-3077 |
| `local_race` | `name`/`token` 동작 | `lore_ko`(34행), "종족 특성" 기술 | `race_mask,faction` | (A) | 3078-3100 |
| `local_dungeon` | `Deadmines` 동작, **`The Deadmines` 실패**(`The ` 접두 미처리) | `map_ko`, 보스 `rank_ko`("정예"), `entrances[].map_name_ko_of_entrance`, `status_note`, `client_levels_note`, `loot_note`, `place_note`, `mobs_note`, `monster_spells`(긴 한국어 지시문) | `level_range`, `instance_kind` | (A) | 3255-3342, 116-117, 149-151 |
| `local_place` | `Westfall/Elwynn Forest/Goldshire/Stormwind` 동작 | `faction_evidence`, `level_range.note`, `coords_approx.note`, `npc_scope.note`, `level_range.zone_ko`, `candidates[].parent_ko` | `faction`, 시설 수 | (A) | 3610-3725 |
| `local_poi` | 동작(`Stormwind City`, `Durotar`) | `status_note`, `note`, 지점 이름은 영어도 포함 | `ui_map_id,x,y,kind` | (A) | 3148-3206 |
| `local_chain` | 이름 일부(`Cozy`, `Stars`) 동작 | **전부 한국어**: `steps[].objective/requires/rewards/notes/giver.name/location.zone`, `summary`, `status_legend`, `progress_note` (큐레이션 18단계+2체인) | `status`, `progress` 값 | 해당 없음 | 5702-5769, 5546 |
| `local_zone_quests` | `Elwynn Forest/Durotar/Elwynn` 동작 | `display_name`(한국어 우선), `objectives`(한국어 먼저), `starter.zone`, `ranking`, `progress_note`, `status_note`, `also_here.note` | `level, id, origin, available, state` | (B) `display_name` 영어+"(한국어 이름 미확인)" | 4354-4536, 4296, 4306, 4333 |
| `local_find_text` | **이름·퀘스트 목표는 영어 가능, 아이템·주문 설명은 한국어만** → 영어 설명 질의("restores health potion")는 0건 | `snippet`(한국어 설명), `display_name` | `kind,id` | (B) | 3892-3956, 3910-3915 |
| `local_catalog` | `mount/trainer/class_quests` 동작 | `price_text`, `price_by_standing` 한국어 키, `note`, `riding.skills[].desc`, `forever_note.text` | `level, price` | (C) `name_ko or name_en`, 교관은 (B) 4957 | 4832-5002 |
| `local_level_route` | 동작 | `criteria.*`, `explain`, `data_gaps`, `current_zone.note`, 지역·비행장 이름(한국어 우선) | `level`, `xp` | (B)/(C) | 5349-5388 |
| `local_distance` | **`place` 는 `uimap` 정확 일치만**: `Goldshire`(하위 지역) 실패, `Stormwind City`/`Elwynn Forest` 성공 | 라벨(한국어 우선), 오류문 | 거리·분 | (C) `name_ko or name_en` | 5117-5190, 5084-5099 |
| `local_route` | `place` 동일 제약 | `legs[].name`, `note`, 속도 노트 | 시간 | (C) | 5211-5305, `routing_geo.py:20-25` |
| `local_list` | `dungeon/gear/elites/pvp_rank` 동작, `slot:"two-hand"` 실패(`two_hand` 는 성공) | `slot_ko`, `armor_ko`, `rank_ko`, `source_line`("몹 드롭(…)/상인 판매"), `sort`("아이템 레벨 높은 순"), `note`, `alliance_ko`/`horde_ko`(+`alliance_en` 병기), `ko_basis` | `stats{}` | (C) | 6367-6587, 133-147, 571 |
| `local_zone_xp` | 동작 | `summary`("엘윈 숲에서 8레벨 기준…"), `must_state`, `limits[]`, `band.rule`, `level_up_note` (**응답 한글 비율이 가장 큰 도구 중 하나**) | `xp_total, by_state` | (B) | 4609-4831, 4802 |
| `local_npc_absent` | 동작 | `unknown[]`, `general_causes`, `try_general[]`, `must_state`, `limits[]`, `quests[].objectives`, `ABS_*` 상수 | 좌표 | (C) | 1415-1580 |
| `local_quest_series` | 동작 | `series_use`, `series_note`, `start_unknown`, 단계 보상 이름(한국어), `map_name` | `n/N`, `pre_mode` | (B) | 6245-6366, 495-506 |
| `wowf_io_lookup` | **`/ko/` 로 시작하는 경로만 허용** | 사실 줄이 한국어 페이지에서 옴, `TERMS_NOTE`, 금액 `'90g 5s'→'90골드 5실버'` | url, 조회 시각 | 해당 없음 | `wowf_io.py:37-50, 62-70`, `local_mcp.py:6606-6615` |

### 1.3 한국어 문장에 로직이 묶인 곳 [관찰]
영어 모드에서 값이 달라지는(조용한 오동작) 지점이다. 출력 문구 번역으로는 해결되지 않는다.

| 위치 | 내용 |
|---|---|
| `local_mcp.py:1242-1251` | `local_quest.xp_estimate` 가 **목표 문장의 한국어 동사·수사**(`처치|해치|죽이…`, `(\d+)\s*(마리|개)`, 대화 낱말)로 처치 대상·마릿수를 판정. 영어는 `kill|slay|…` 일부만. 판정 입력은 `objectives_ko` 먼저, 없으면 `objectives_en`(1307-1308) |
| `local_mcp.py:2790` | `_CAP_RE = "최대 숙련도가 (\d+)"` 로 한국어 설명에서 숙련 상한을 뽑음 |
| `local_mcp.py:589-594` | `_token_like`: 낱말 사이 한국어 조사 보정(영어 낱말 순서 무관 매칭은 없음) |
| `local_mcp.py:379, 3892-3906` | `FT_ONE_CHAR={"힘"}` 한 글자 허용, 낱말 2자 이상 규칙 |
| `local_mcp.py:142-146` | `GEAR_STATS` 키가 한국어(영어 키는 `stat` 이 stats 키 직접 비교로 통과: `Strength`,`Spirit` 동작 확인) |
| `local_mcp.py:3726`, `autolink.py:994-1032`, `service.py:3199` | `(한국어 이름 미확인)` 문구 생성과 삭제가 서로 문자열로 결합 |
| `local_mcp.py:1434, 4333` | 목표 문장 선택이 `objectives_ko or objectives_en` (한국어 우선) |
| `rep_standing.py:20-31`, `local_mcp.py:159-161` | 평판 단계명이 `STANDING_KO` 단일 출처(`STANDING_EN` 은 병기용만). `cost_by_standing` JSON 키로 한국어가 나감 |
| `stat_effects.py` | 한글 596자 문자열 40개(능력치 효과 표) |
| `local_mcp.py` PVP 계급 노트 6548-6550 | "한국어 '장군'은 13계급(Warlord), 영어 General 은 12계급" — 로케일에 따라 의미가 달라지는 사실 |

---

## 2. 입력 매칭 (영어 질의 시험) [관찰]

방법: `LocalServer.handle` 에 `tools/call` 을 직접 보냄(`matrix.py`, `match2.py`). DB 는 읽기 전용. 질의 74건.

### 2.1 구현 요약
- `local_search`: `names_ko`(66,692행: quest/npc/item/object)에서 `name_ko LIKE` **그리고** `name_en LIKE`(둘 다) + 정확 일치(`COLLATE NOCASE`) > 접두 > 부분 > 낱말 사이 와일드카드 순. `names_ko.name_en` 인덱스는 `COLLATE NOCASE`(build.py:703). 코드: `local_mcp.py:1053-1085`.
- 정규화: 대소문자(ASCII)만. **아포스트로피·악센트·하이픈·관사 정규화 없음.** 한국어 `_token_like` 만 낱말 사이 `%` 허용.
- 별칭: `NAME_ALIASES`(551-555) 한국어 속칭 3그룹뿐. 영어 별칭 없음. 위키 은어표(`slang_aliases.json`, 76항목)는 런타임 `local_mcp` 에서 쓰이지 않는다(참조는 categories.py/prefetch.py).
- 지명: `_area_lookup`(5610-5633) `casefold` 정확 일치 + 첫 낱말 별칭(영어 5자 이상, `Mount `·`The ` 제거). `local_distance/route` 의 `place` 는 `areas(kind='uimap')`·`zone_levels` 정확 일치만(5084-5099).
- 퍼지(철자 오류·복수형·어순)는 없음.

### 2.2 결과표 (PASS = 영어 질의로 의도한 엔티티를 찾음)
| 질의 | 도구 | 결과 | 비고 |
|---|---|---|---|
| Defias Bandit / defias bandit | local_search | PASS (npc 116) | 응답 한글 8자(`name_ko`) |
| Hogger | local_search | PASS (npc 448 + quest 176) | |
| Hearthstone kind=item | local_search | PASS 5건 | |
| Linen Cloth | local_search | PASS | 아이템 JSON 8.5KB 로 큼 |
| Elwynn Forest | local_search | PASS(object 3건 = 지명 오브젝트) | 지역 `areas` 는 `local_search` 에 없음 |
| Marshal McBride's Documents | local_search | PASS | |
| **Marshal McBride’s Documents (곡선 아포스트로피)** | local_search | **FAIL 0건** | 정규화 없음 |
| **Marshal McBrides Documents (아포스트로피 생략)** | local_search | **FAIL 0건** | |
| Defias Bandits(복수)/Defias Bandt(오타)/Bandit Defias(어순) | local_search | **FAIL 0건** | 퍼지·어순 없음 |
| Hogger quest | local_search | FAIL 0건 | 모든 낱말이 이름이어야 함 |
| Ragefire Chasm / Orgrimmar(던전·도시) | local_search | 0건 / 일부 | `kind` 에 dungeon·place·spell 없음 → `local_dungeon`/`local_place` 로 가야 함 |
| Fireball | local_search | 1건(아이템 `Tome of Fireball XII` 뿐) | 주문은 `local_spell` |
| Hoggér(악센트) | local_search | FAIL | DB 영어명에 비ASCII 0건이라 입력 쪽 정규화만 필요 |
| Wanted: Hogger | local_quest | PASS(`WANTED: "Hogger"` ← 낱말 사이 `%` 매칭) | |
| Westfall Stew / Kobold Candles | local_quest | PASS | |
| Hogger / Defias Bandit | local_npc | PASS | `locations_note` 등 한국어 |
| Hearthstone / Linen Cloth / Linen Bandage | local_item | PASS | `effect_ko`·`bonding_ko` 한국어 |
| Fireball / Frostbolt / Frost Nova / Lesser Heal | local_spell | PASS | 설명 한국어 |
| Heal / Lesser Heal / Riding / Fireball | local_ability | PASS | |
| Improved Fireball | local_talent | FAIL(DB 에 없는 이름. 데이터 문제) | `class=MAGE spec=Fire/Frost`, `class=Mage`, `name=Impact` 는 PASS |
| Linen Bandage / First Aid / Tailoring / Blacksmithing / Engineering | local_recipe | PASS | |
| First Aid / Engineering / Cooking | local_recipe_range, local_catalog trainer | PASS | |
| Minor Wizard Oil, Rockbiter | local_enchant | PASS | |
| Level 10 | local_achievement | FAIL(DB 에 없는 이름) | `Explore Elwynn` PASS |
| Stormwind / Thorium Brotherhood | local_faction | PASS | |
| Human / Night Elf / Orc / token Scourge | local_race | PASS | |
| Deadmines / Wailing / Stockade / Ragefire Chasm | local_dungeon | PASS | |
| **The Deadmines** | local_dungeon | **FAIL** | 관사 |
| Westfall / Elwynn Forest / Goldshire / Stormwind / Ironforge / Dun Morogh / durotar | local_place | PASS | |
| Elwynn Forest / Stormwind City portal / Durotar | local_poi | PASS | |
| Elwynn Forest / Westfall / Durotar / Elwynn | local_zone_quests, local_zone_xp, local_level_route | PASS | |
| Cozy / Stars | local_chain | PASS | 본문 전부 한국어 |
| wizard oil / gnoll claw (quest) | local_find_text | PASS | |
| restores health potion / fire damage(주문 설명) | local_find_text | **FAIL** 또는 한국어 이름만 일치 | 영어 설명 열 없음. `restores health`(아이템)는 영어 설명이 든 소수 행(`effect_resolved_ko` 에서 한글이 없는 약 12행)에서만 일치 |
| Stormwind City→Ironforge, Elwynn Forest→Westfall | local_distance, local_route | PASS | |
| **Goldshire(하위 지역) place** | local_distance, local_route | **FAIL** (`지명 'Goldshire' 의 지도를 찾지 못했습니다`) | `local_place` 는 되는데 거리·경로는 uimap 만 |
| slot `wrist`/`ring`/`two_hand`, stat `Strength/Stamina/Spirit` | local_list gear | PASS | |
| **slot `two-hand`(하이픈)** | local_list gear | **FAIL**(한국어 안내 오류) | |
| pvp_rank | local_list | PASS | 영어 계급명 포함 |

### 2.3 한국어만 돌려주는 정도 (응답 한글 비중이 높은 호출)
`local_dungeon`(1,077자/8.1KB), `local_chain`(1,540/8.6KB), `local_zone_quests`(1,017-1,173/9.9KB), `local_level_route`(1,206/7.4KB), `local_catalog mount`(1,478/8.8KB), `local_recipe_range`, `local_ability`(636/4.7KB), `local_zone_xp`(630/2.7KB, 약 24%), `local_npc_absent`(812/2.4KB, 약 34%). 영어 질의에도 이 모든 응답이 한국어 문장을 포함한다. 12KB 상한(`MAX_TEXT_BYTES` 30)은 한글 3바이트 때문에 영어화 시 여유가 생길 수 있다(영어는 글자당 1바이트) [추정].

---

## 3. DB 영어 공백표 [관찰: 읽기 전용 쿼리]

### 3.1 이름 열 (영어가 병행 열로 있음)
| table.column | 한국어 있는 행 | 영어 있는 행 | 한국어만(영어 NULL) | 영어만(한국어 NULL) | 영어 원천 |
|---|---|---|---|---|---|
| items.name | 29,737 / 32,280 | 27,067 | **4,161** (영어 NULL 5,213행은 전부 `origin=foreverdb`: 그중 한국어 보유 4,161, 둘 다 없음 1,052) | 1,491 | [관찰] **repo 에 없음**: wago `ItemSparse.enUS`·`.hotfix`가 덮는 것 3건, forever-db `loc.enUS.item`이 덮는 것 0건. 영어 클라이언트 캐시(`Cache/ADB/enUS/DBCache.bin`)가 후보 [미검증] |
| npcs.name | 11,051 / 15,837 | 15,835 | 0 | 4,784 | QuestieDB base(영어) 완비 |
| npcs.subname | 2,130 | 3,425 | 2 | 1,297 | 영어가 상위집합 |
| quests.name | 6,080 / 6,361 | 6,280 | 14 | 214 | 완비에 가까움 |
| quests.objectives | 5,051 (ko) | 5,373 (en) | 6 | 328 | 영어가 상위집합. 둘 다 없는 퀘스트 약 982건 |
| objects.name | 5,730 / 12,125 | 12,039 | 0 | 6,309 | |
| spells.name | 29,872 / 30,778 | 30,765 | 0 | 893 | |
| names_ko(검색 색인) | 52,736 / 66,692 | 59,335 | 6,046 | 12,645 | `names_ko.name_en` 은 NOCASE 인덱스 |
| areas, abilities, recipes, enchants, factions, achievements.title, talents*, skill_lines, item_sets, classes, races, dungeons, zone_levels, taxi_nodes, pvp_ranks, quest_spells, trainer_spells, profession_spells, chain_steps.name | 각 표 한국어 ≤ 영어 | 영어 완비 | 0 | 0~71 | 이미 병행 |

### 3.2 설명·문장 열 (한국어만, `_en` 열 자체가 없음) — 영어화 핵심
| table.column | 한국어 행 | 영어 행(DB) | 영어 원천(repo, [관찰]) / 가져와야 하는 것 |
|---|---|---|---|
| spells.description_ko / description_resolved_ko | 17,932 (한글 17,331/17,874행. 약 1.9MB·2.1MB) | **0** | **repo 에 없음**: `wago.py:33` 가 `("Spell", ("koKR",))` 만 받음(`Spell.koKR.csv`만 존재). wago.tools `Spell` enUS 다운로드 필요 [미검증] |
| spells.aura_description_ko / aura_description_resolved_ko | 8,033 | 0 | 동일 |
| spells.rank_ko | 4,750 (`N 레벨` 4,311, `Rank N` 영어 13, 기타 수습·초급 등 약 400) | 0 | `N 레벨`→`Rank N` 규칙 변환 가능 [추정]; 나머지는 Spell enUS `NameSubtext_lang` [미검증] |
| abilities.rank_ko | 2,420 | 0 | 위와 동일 |
| spells.costs (JSON `type_ko`) | 2,886행 | `type` 은 영문 코드(`mana`) | `type` 코드만으로 출력 가능 (`spell_data.py:158`) |
| items.description_ko | 4,787 | 0 | **raw 에 있음**: `ItemSparse.enUS.csv` Description_lang 4,828행(`.hotfix` 4,968행), 영어 250,204바이트 [관찰] |
| items.effect_ko / effect_resolved_ko | 3,334 | 0 | ItemEffect→Spell 설명에서 생성(`wago_transform.py:764`) → Spell enUS + 영어 풀이기 필요. 일부 행(예: 아이템 23172·23176 `Restores 840 health … over 21초`)은 영어 본문에 한국어 단위가 섞인 오염 행 [관찰, 전체 수는 미집계] |
| talent_entries.desc_ko / desc_resolved_ko | 556 | 0 | `Talent.enUS`·`TraitDefinition.enUS` Description 은 0행(비어 있음) [관찰] → Spell enUS 설명 필요 |
| achievements.description_ko / reward_ko | 394 / 130 | 0 | **raw 에 있음**: `Achievement.enUS` Description 394행, Reward 130행 [관찰] |
| factions.description_ko | 57 | 0 | **raw 에 있음**: `Faction.enUS` 59행 [관찰] |
| factions.parent_ko | 24 | 0 | `parent_id`→`name_en` 조인으로 도출 가능 |
| races.lore_ko | 34 | 0 | **raw 에 있음**: `ChrRaces.enUS` LoreDescription 34행 [관찰] |
| classes.description_ko | 9 | 0 | **raw 에 있음**: `ChrClasses.enUS` 9행 [관찰] |
| dungeons.description_ko | 0행(죽은 열) | - | `LFGDungeons` 설명이 비어 있음 |
| locations.zone_name_ko | 0행(죽은 열, 157,423행 중) | - | 코드는 `areas` 조인 사용 |
| dungeons.encounters (JSON) | 35행에 한글, 보스 `name_ko`+`name_en` 병기 | 병기 | 영어 있음 |
| roaming.far_bearing / legs (JSON) | 481 / 487행: 방위 한국어("북서") | - | `roaming.py:103` 방위명 한국어 상수. 코드(`N,NE…`)로 저장하고 출력 때 변환 필요 |
| chains.summary, chain_steps.{giver_name,zone,objective,requires,rewards,notes} | 2 / 18행 모두 한국어 | name_en 만 | 직접 번역 [미검증]. 한글 약 2,400자 |
| forever_notes.note / source | 17행 모두 한국어(약 3,700자) | 0 | 직접 번역 [미검증]. 모델이 보는 `forever_note.text` |
| quest_titles_ko | 1,824 | - | 클라이언트 수집 사이드카. 영어는 `quests.name_en` 으로 충분 |
| value_overrides/fills/conflicts.source·winner_source | 한국어 출처 문구(7,467·6,302행) | - | 내부 감사 표. 단 `local_item` 의 `overridden.*.source` 로 모델에 노출됨 |
| pvp_ranks | alliance_ko/horde_ko 14 | `alliance_en/horde_en` 14 | 이미 병행 |

### 3.3 코드에만 있는 라벨(DB 표 없음) — 직접 써야 함 [관찰]
- 아이템 품질명, 클래스·서브클래스명(방어구 천/가죽/사슬/판금, 무기 종류), 인벤토리 슬롯명(`INVTYPE_KO` 28개 `local_mcp.py:128-131`), 귀속(`BONDING_KO` 127), 방어구(`ARMOR_KO` 141), 정예 등급(`NPC_RANK_KO` 147), 주문 학파(`DAMAGE_SCHOOL_KO` 170), 평판 단계(`rep_standing.py:20`; `STANDING_EN` 22 있음), 방위(`roaming.py:103`), 획득처 라벨(`_GEAR_SRC_KO` 571), 숙련 단계(`RANK_KO` 2754), 금액 단위(`_money_ko` 175).
- wago raw 에 `ItemSubClass`/`ItemClass` 표가 없다(`Item.enUS.csv` 는 ClassID·SubclassID 숫자만). 서브클래스 이름은 손으로 작성하거나 wago 에서 추가 다운로드해야 한다 [미검증].

### 3.4 빌드 파이프라인의 한국어 하드 가정 (`tools/wowf_db`)
| 위치 | 가정 |
|---|---|
| `wago.py:30-87` | 받을 표·로케일 목록. `Spell` 은 koKR 만, `Talent*` 는 enUS 만, 나머지는 koKR+enUS. **여기 한 줄(`("Spell",("koKR","enUS"))`) 이 영어 주문 설명의 선행 조건** |
| `wago_transform.py:167-170` | `_ko_or_null`: koKR 내보내기가 영어를 그대로 주면 NULL(한글 정규식 `[가-힣]` 검사) |
| `wago_transform.py:174-247` | `_PVP_KO = r"명예 시스템에서 (.+?) 등급"` 한국어 업적 문장에서 계급명을 뽑음. 영어 `pvp_ranks.*_en` 은 이미 별도로 있음 |
| `wago_transform.py:220` | `name_ko LIKE '%의 %'` 한국어 소유격으로 계급 아이템 이름 접두 추출 |
| `wago_transform.py:438-439, 623, 654, 675, 680, 700, 764, 1026-1071` | 한국어 열 채움과 스키마(`rank_ko, description_ko, aura_description_ko, reward_ko, lore_ko, effect_ko…`) |
| `build.py:76-89, 447-455` | QuestieDB `l10n/Forever/lookup{Quests,Npcs,Items,Objects}/koKR.lua` 만 병합(영어는 base 에서) |
| `build.py:678-703` | 스키마가 `names_ko(kind,id,name_ko,name_en,in_data)` 로 표 이름부터 한국어. `quests.objectives_ko/en`, `ko_source` 열 |
| `foreverdb.py:116, 158, 292-313, 319-357` | `_ko()` 는 **한글이 있는 값만** 채택, `loc.koKR` 만 읽음, `ko_source='foreverdb@…'` 되돌림 로직. forever.json 의 `loc.enUS` 는 item 17,712·npc 10,385·obj 8,944·quest 4,433 건뿐(영어가 있어도 안 읽음 `foreverdb.py:158`) |
| `client_wdb.py:28, 49-91, 133-139` | 캐시 경로 `Cache/WDB/koKR/creaturecache.wdb`, 로케일이 koKR 가 아니면 `WdbError`, 이름 정책이 한글 필수 |
| `client_cache.py:34-35, 87-97, 159` | `Cache/ADB/koKR/DBCache.bin`, `gameobjectcache` 로케일 koKR 검사, 한글 구간 추출 |
| `override_policy.json` | 규칙 id 가 `item_name_ko_l10n_override`, `quest_name_ko_client_title`(client_wins), `ko_fill_client_db2`, `ko_fill_foreverdb_delta_only`, `ko_fill_client_wdb` 등 한국어 채움 정책(54회 ko 참조). 영어 채움 정책 없음 |
| `name_coverage.py:20-50` | 채움률을 한글 포함 여부로만 측정 |
| `collect.py:40, 217-218, 246-247` | 수집 대상 = `name_ko` 에 한글 없는 퀘스트. 사이드카 `quest_titles_ko.json`, `quest_lines_ko.json` |
| `spell_desc.py:112-122, 126-196` | `fmt_duration` 이 `초/분/시간/일`, 범위 구분자 `~`(33), 한국어 조사 `|1으로;로;` 처리(받침). **영어는 `8 sec`, `1.5 min`, `$l` 복수 구문, `425 to 541` 형식** [미검증: 영어 툴팁 정확한 포맷 대조 필요] |
| `spell_data.py:158` | `costs[].type_ko` 한국어 마나/분노/기력 |
| `roaming.py:103` | 방위 한국어 |

---

## 4. 데이터 패키징 (datapack) 크기 영향 [관찰 + 추정]

- 현재: `datapack/local.sqlite.xz` 11,376,836바이트(약 11MB, xz preset 6), 원본 `local.sqlite` 92,786,688바이트(`datapack/manifest.json`). 같은 파일이 wheel 에도 실림(`datapack.py:1-20`).
- 실측(lzma preset 6, 열별 개별 압축): 
  - 지금 DB 의 한국어 설명 열 합계(spells 4열+rank, items 2열, talent, achievements, factions, races, classes, abilities.rank): UTF-8 5,582,618바이트 → xz 607,348바이트.
  - 영어 실물 표본: ItemSparse.enUS Description 250,204→44,040(5.7x), Achievement 16,799→3,356, Faction 7,147→3,144, Race 6,193→2,768, Class 3,033→1,656. 같은 원천의 한국어: 322,624→46,772. 즉 **영어의 xz 크기는 한국어와 거의 같다**(영어 바이트는 약 0.78배, 압축률은 약간 낮음).
  - 기존 영어 열 규모 비교: `quests.objectives_en` 553,485→105,276, `items.name_en` 596,930→141,772.
- 추정 [추정]: 영어 설명 열 전부(spells 4열, items 2열, talent 2열, 소형 표) 추가 시 비압축 +5.5~6MB(DB 92.8→약 98.5MB), **압축본 +0.5~0.7MB(약 +5%, 11.4→약 12MB)**. 전체 DB 문맥 압축이 열별보다 낫기 때문에 상한이다. `spells.*_resolved_en` 과 미해결 원문 `*_en` 둘 다 저장하면 약 +1MB. resolved 하나만 저장(원문은 필요할 때 풀이)하면 줄일 수 있다.
- 성장 억제 옵션: (1) `description_resolved` 만 영어로 저장하고 원문은 보관하지 않음, (2) 한국어 설명을 로케일별 DB 두 개(`local.ko.sqlite.xz`, `local.en.sqlite.xz`)로 분리, (3) 지금처럼 열만 추가. 단순성(KISS) 기준 (3)을 권고하고 12MB 대 11.4MB 로 wheel 영향은 작다.
- 부수 효과: `test_datapack.py`, `test_pack_committed.py`, `datapack/manifest.json` sha256·bytes, `meta.schema` 번호(`datapack.py DB_SCHEMAS`) 갱신이 필요. 한 번 커밋하면 이력(git 객체) 증가 약 12MB씩.
- 스키마 호환: 새 열이 없는 옛 DB 를 위해 `_has`/`PRAGMA table_info` 검사 패턴이 이미 있다(예: `local_mcp.py:3925`). 같은 방식으로 `*_en` 열이 없으면 한국어로 폴백.

---

## 5. 위키 (wiki/guides, aliases) [관찰]

### 5.1 조회 방식
- `wiki_mcp.py`(3개 도구 `wiki_search/wiki_read/wiki_list`, 설명 한국어 `wiki_mcp.py:34-52`) → `wiki.py` `WikiStore`. 색인은 BM25 `Bm25Retriever`, 토큰화는 `wiki.py:396-408` `tokenize`: 소문자 영숫자 낱말 + **한글 2-gram**. 영어 낱말은 그대로 토큰이 되므로 영어 질의가 이미 색인과 겹칠 수 있다.
- 실험: "Cozy Sleeping Bag" → cozy-bedroll* 3페이지(점수 17.9-23.1), "Apprentice Riding"·"Black War Steed"·"mount cost riding skill" → forever-mount-costs, "Look to the Stars Darkshire" → stars-darkshire, "What is DPS slang for Korean players" → korean-slang*. **"Westfall Stew", "burning blade", "Marshal Dughan" → 0건**(영어 고유명이 페이지 본문·태그에 없음).
- `wiki_read` 는 페이지 원문(한국어 본문)을 그대로 반환한다. `chain` 블록은 생략(`local_chain` 이 DB 에서 서빙, 한국어).
- 페이지는 12개, 합 144,577바이트. 한글 대 영문자 글자 수는 페이지당 약 1.0~1.6 : 1(예: cozy-bedroll-alliance 한글 3,044/영문자 2,591) — 영어 고유명·URL·표 헤더가 이미 섞여 있다.

### 5.2 페이지 분류
| 페이지 | 성격 | 영어 사용자 필요 |
|---|---|---|
| `forever-differences.md`(12.7KB), `forever-mount-costs.md`(13.4KB), `forever-npc-spawns.md`(5.2KB) | **번역 가능한 사실**(클래식 대 포에버 차이, 탈것 비용, NPC 스폰). 핵심 목적(정합성 보강)에 해당. `forever` 블록 → `forever_notes` 17행이 도구 응답에 자동 첨부됨 | 번역 필요(최우선). 번역 대상은 본문뿐 아니라 `forever` 블록 `text`(→ DB `forever_notes.note`) |
| `cozy-bedroll*.md`(합 37KB), `stars-darkshire.md`(12.2KB) | 번역 가능한 연퀘 공략(`chain` 블록 → `chains/chain_steps` 18행) | 번역 필요. `chain` 블록 스키마에 영어 필드 추가(`name_en` 은 이미 있고 `objective/requires/rewards/notes` 가 한국어 단일) |
| `korean-slang*.md` 5개(합 약 35KB) + `aliases/slang_aliases.json`(76항목: dungeon 28, concept 21, spec 17, 그 밖 10) | **한국 커뮤니티 문화 특화**(한국어 은어 → 정식 이름 매핑) | 번역 대상 아님. 영어 로케일에서는 색인 제외(`locale: ko` frontmatter)하고, 대신 **영어 커뮤니티 약어 별칭표**(SFK, RFC, WC, DM, BRD, UBRS, "Hearth" 등) 신설이 필요 |
| `README.md` 규칙 | `name_ko|null` 규칙, "연퀘" 용어 등 한국어 규약 | 영어판 규약 별도 |

### 5.3 영어 사용자에게 필요한 것
1. 번역 가이드 7개(forever-*, cozy-bedroll*, stars-darkshire) + `forever` 블록의 DB 이관(`forever_notes`)에 영어 열. [미검증] 한국어/영어 이중 frontmatter(`locale`, `translation_of`) 설계.
2. 영어 별칭 계층: 현재 `slang_aliases.json` 은 런타임 미연결(`local_mcp` 가 읽지 않음)이므로 별칭 로더 자체를 `local_search` 정규화(곡선 아포스트로피, 관사 제거, 약어)와 같이 설계.
3. `wiki_search` 의 `tokenize` 는 영어 질의에 그대로 쓸 수 있으나 영어 본문이 없으면 0건이다(위 실험). 따라서 번역 또는 페이지 `tags` 에 영어 고유명(퀘스트·NPC·아이템) 보강이 최소 조건.
4. `wowf_io_lookup` 은 `/ko/` 경로만 허용(`wowf_io.py:42-50`). 영어 판이 `wowf.io/en/...` 에 있는지는 이 감사에서 확인하지 않았다 [미검증: 외부 사이트 조회 안 함, 약관상 질문 단위 소량 조회만 허용].

---

## 6. 작업 목록 (이 슬라이스)

크기: S ≤ 0.5일, M ≈ 1-2일, L ≥ 3일. 의존성은 선행 ID.

| ID | 제목 | 파일 | 크기 | 의존 | 검증 |
|---|---|---|---|---|---|
| D1-00 | 로케일 계약 결정: 서버 인자 `--locale en|ko`(기본 ko)·환경변수·도구 인자 비노출, 응답 이름 필드 규칙(`name` + 반대 로케일은 선택), 영어 모드의 `(한국어 이름 미확인)` 폐지와 `name_missing` 도입, 메시지 카탈로그 위치(`wask/l10n/{ko,en}.py`) | 설계 문서 `docs/`, `local_mcp.py` 헤더 | S | 없음 | 문서 컨펌 후 코드(CLAUDE.md 원칙: 컨펌 전 코드 변경 금지) |
| D1-01 | DB 스키마에 영어 열 추가(`spells.description_en/aura_description_en/rank_en`, 해결본 `*_resolved_en`, `abilities.rank_en`, `items.description_en/effect_en/effect_resolved_en`, `achievements.description_en/reward_en`, `factions.description_en/parent_en`, `races.lore_en`, `classes.description_en`, `talent_entries.desc_en/desc_resolved_en`) 와 `meta.schema` 번호 증가 | `tools/wowf_db/wago_transform.py:1026-1071`, `build.py`, `packer.py`, `wask/datapack.py`(`DB_SCHEMAS`) | M | D1-00 | `test_build.py`, `test_wago.py` 확장, `test_datapack.py`·`test_pack_committed.py` 새 해시 |
| D1-02 | wago 에서 `Spell` enUS 취득(`("Spell",("koKR","enUS"))`), `SOURCES.lock.json` 갱신, raw 보관(약 2.6MB) | `tools/wowf_db/wago.py:33`, `SOURCES.lock.json` | S | D1-01 | `test_wago.py`, 취득 후 `Spell.enUS.csv` 행수(32,545 근처)·`Description_lang` 비어있지 않은 행수 [미검증] |
| D1-03 | 영어 주문 설명 풀이: `fmt_duration` 영어 단위·복수(`$l`), 범위 `X to Y`, 조사 로직 비활성, 로케일 인자 | `tools/wowf_db/spell_desc.py:33, 112-196` | L | D1-02 | `test_spell_desc.py` 에 영어 정답표(예: Fireball rank 12 설명 문장, 지속시간 `8 sec`)를 추가. 영어 원문 대조는 [미검증]이므로 wago/클라이언트 툴팁 표본 필요 |
| D1-04 | raw 에 이미 있는 영어 열 채움: `items.description_en`(ItemSparse.enUS 4,828/hotfix 4,968), achievements 394/130, factions 59, races 34, classes 9, `factions.parent_en` | `wago_transform.py:623-700, 764` | S | D1-01 | 행수 단언(위 숫자), `test_wago.py` |
| D1-05 | `items.name_en` 5,213건 공백 대응: 영어 클라이언트 캐시 수집 경로(`client_cache.py` 로케일 매개변수화) 또는 외부 취득 조사, 그전에 응답에서 `name_en` 누락 시 `name_missing:true` 와 id·슬롯 기반 라벨 | `client_cache.py:34-35,159`, `client_wdb.py:28,137-139`, `foreverdb.py:158`(`loc.enUS` 17,712건 활용 확인) | M | D1-00 | `name_coverage.py` 에 영어 채움률 추가(D1-14), 새 시험 `test_name_en_missing` |
| D1-06 | 로케일 계층 `local_mcp`: 이름·라벨 헬퍼(`_nm(row)`), 39곳 `name_ko or name_en` 치환, `_disp`/`_names`/`MISSING_KO` 재작성, `locations_by_map.map_name` 등 지명 | `local_mcp.py` 39개소(위 표), 183, 3726, 6046, 4957 | L | D1-00 | `test_local_mcp.py`·`test_ko_missing.py`·`test_zone_quests.py` 기존 한국어 동작 불변 + 영어 모드 새 케이스 |
| D1-07 | 라벨 상수 이중화: `BONDING/INVTYPE/ARMOR/NPC_RANK/DAMAGE_SCHOOL/_GEAR_SRC/RANK_KO/_money`, `rep_standing`(`STANDING_EN` 이미 있음), `stat_effects.py`, `routing_geo` 노트, `cost_by_standing` JSON 키는 영어 모드에서 `Neutral/Friendly…` | `local_mcp.py:127-183, 571, 2754`, `rep_standing.py`, `stat_effects.py`, `routing_geo.py:20-25` | M | D1-06 | `test_rep_discount.py`, `test_pvp_rank.py`, `test_int_stat.py`, 새 `test_labels_en.py` |
| D1-08 | 도구 정의·노트·오류문 영어 카탈로그: `TOOLS` 29개(5,821자), 모듈 상수 6,676자, 함수 안 문자열 약 6,900자. 키 기반 카탈로그로 추출하되 `ko` 는 현재 바이트와 동일 유지 | `local_mcp.py:207-518` 외 647개 문자열, `wiki_mcp.py`(214자), `wowf_io.py`(306), `wowdb_proxy_mcp.py:38-40,159-215`(175), `collect.py`(261), `datapack.py`(337) | L | D1-06 | `test_prompt_hashes.py` 에 영어 `TOOLS` 해시를 별도 항목으로 고정, `test_tool_schemas.py` |
| D1-09 | 입력 정규화: 곡선·제거 아포스트로피, 악센트 제거, 관사 `The` 허용, 하이픈/밑줄 동일 취급, 영어 낱말 순서 무관 AND 매칭(`_token_like` 영어 확장), `local_search kind` 에 `spell`·`place`·`dungeon` 추가 검토 | `local_mcp.py:541-595, 1034-1105, 3255, 6426`, 하나의 `_norm_q()` | M | 없음(D1-06 과 병행 가능) | 새 영어 정답표 `bench/lookup_golden.json` 에 실패 항목 추가: `McBride’s`, `McBrides`, `The Deadmines`, `two-hand`, `Bandit Defias`. 현재 영어 인자 33건 포함 146건 → 이 5건 + 별칭 |
| D1-10 | `place` 해석을 `local_distance/route` 에서 `local_place`와 같은 `_area_lookup`(하위 지역 포함)으로 통일(`Goldshire` 실패 해소) | `local_mcp.py:5080-5099, 5610-5633` | S | 없음 | `test_routing_geo.py`, 영어 정답 `Goldshire→Stormwind City` |
| D1-11 | 한국어 문장 결합 로직 영어 대응: `xp_estimate` 처치 판정(`_XPE_*`), `_CAP_RE`, `FT_ONE_CHAR`, 영어 설명 `local_find_text`(D1-04 이후 `description_en/effect_en` 포함) | `local_mcp.py:1242-1346, 2790, 3892-3956` | M | D1-04, D1-06 | `test_xp_estimate.py`, `test_find_text.py` 영어 케이스(영어 목표문 표본 `Slay the gnoll Hogger and bring…`) |
| D1-12 | 데이터 열 중립화: `roaming.far_bearing/legs` 방위를 코드로, `pattern_ko` 영어 생성, `spells.costs.type_ko` 제거(영어는 `type`), 죽은 열(`locations.zone_name_ko`, `dungeons.description_ko`) 정리 | `roaming.py:103`, `spell_data.py:158`, `local_mcp.py:875-921`, `wago_transform.py` | M | D1-01 | `test_roaming.py`, `test_roaming_tools.py`, `test_spell_data.py` |
| D1-13 | 큐레이션 문장 영어화: `chain` 블록 영어 필드(`objective_en` 등), `chains.summary_en`, `forever_notes.note_en`(17행) 와 `forever` 블록 스키마, `local_chain`·`_forever_attach`가 로케일 선택 | `wiki/guides/*`, `tools/wowf_db/curated.py`, `forever_notes.py`, `wask/wiki.py:218-335`, `local_mcp.py:5546-5769, 6617-6653` | M | D1-01 | `test_curated.py`, `test_local_chain.py`, `test_forever_note.py` 영어 케이스 |
| D1-14 | 위키 영어 층: 가이드 7개 번역, `korean-slang*` 는 `locale: ko` 로 영어 색인 제외, 영어 약어 별칭표 + 로더(`local_search`/`wiki` 공용), `wiki_mcp` 도구 설명 영어 | `wiki/guides/`, `wiki/aliases/`, `wiki.py:187-208`, `wiki_mcp.py` | L | D1-13 | `test_wiki.py`, `test_wiki_wiring.py`, `test_slang_aliases.py` 확장 + "영어 질의가 영어 페이지를 찾음" 정답표(Westfall Stew, Marshal Dughan, burning blade 현재 0건) |
| D1-15 | `wowf_io` 영어 경로(`/en/…` 존재 확인 후), 금액 파서 영어 단위, 허용 목록 로케일화 | `wowf_io.py:37-50, 62-70, 77-100` | S | 외부 확인 필요 [미검증] | `test_wowf_io.py` |
| D1-16 | 빌드·수집 파이프라인 한국어 가정 분리: `ko_source`→`loc_source`(별칭 유지), 정책 규칙 id 영어 채움 규칙 추가, `name_coverage.py` 영어 채움률, `collect.py` 영어 수집(`quest_titles_<loc>.json`)·한글 필터 로케일화 | `override_policy.json`, `overrides.py`, `name_coverage.py:20-50`, `collect.py:40,217-247`, `build.py` | M | D1-01 | `test_overrides.py`, `test_name_coverage.py`, `test_collect.py` |
| D1-17 | 데이터 팩 재생성·크기 게이트: 실측으로 압축본 +0.5~0.7MB 확인, 매니페스트·wheel 목록·`test_pack_committed.py` 갱신, 80MB 규칙 대비 | `tools/wowf_db/packer.py`, `datapack/`, `tools/wowf_ask/testdata/wheel_files.txt` | S | D1-01~05 | `test_pack_committed.py`, `test_wheel.py`; 압축본 12.5MB 이하를 CI 임계로 |
| D1-18 | 영어 불변식 시험: 영어 서버 인자로 29개 도구를 고정 질의 세트에 호출해 **허용 목록 밖에 한글이 나오면 실패**(이 감사의 `matrix.py` 를 시험으로 승격), 영어 정답표 `bench/lookup_golden.json` 를 로케일 키로 분리, `name_en` 누락 행 표시 시험 | 새 `tools/wowf_ask/test_local_en.py`, `bench/lookup_golden.json`, `lookup_golden.py` | M | D1-06~08 | 자체. 한국어 모드는 기존 `test_local_*` 전부 불변 |

### 우선순위 제안 (의존성 순)
1. 계약 확정(D1-00) → 2. 병행: 입력 정규화(D1-09)·place 통일(D1-10)은 한국어 모드에도 이득이라 바로 가능 → 3. 데이터: D1-02→D1-03, D1-04, D1-01 → 4. 출력층 D1-06/07/08 → 5. 위키·큐레이션 D1-13/14 → 6. 패키징 D1-17 + 불변식 시험 D1-18.
- 가장 큰 위험: **Spell enUS 설명 풀이 영어 정확도(D1-03)** 와 **아이템 5,213건 영어 이름 공백(D1-05)**. 둘 다 repo 안에 원천이 없다.
- 가장 싼 이득: 이미 raw 에 있는 영어 열 채움(D1-04), 영어 입력 정규화(D1-09), place 통일(D1-10).

---

## HEAD 해시 / 확인한 것 / [미검증]

- HEAD: `433c6a7` (저장소 수정 없음. `git commit/checkout` 없음. DB 는 `file:...?mode=ro` 로만 열어 조회, 임시 파일은 scratchpad 와 이 보고서뿐).
- 확인한 것 [관찰]:
  - 29개 도구 정의의 한글 5,821자, `local_mcp.py` 문자열 리터럴 647개/13,573자.
  - 영어 질의 74건 실행(`matrix.py`, `match2.py`): 영어 이름 매칭은 NOCASE LIKE 로 대부분 PASS, 곡선 아포스트로피·아포스트로피 생략·복수형·오타·어순·`The `·`two-hand`·하위 지역 `place`(거리·경로)는 FAIL. 영어 설명 질의(`local_find_text` 아이템·주문)는 영어 열이 없어 FAIL.
  - 이름 NULL 처리 3유형(키 생략 / `display_name`+`(한국어 이름 미확인)` / `ko or en` 조용한 대체), `_disp` 가 한국어가 있으면 영어를 버림.
  - DB: items 영어 이름 NULL 5,213(한국어 보유 4,161, 둘 다 없음 1,052), 영어 설명 열 부재(spells 17,932·aura 8,033·items 4,787/3,334·talent 556·achievements 394/130·factions 57·races 34·classes 9), 죽은 열 2개, 방위·costs JSON 의 한국어.
  - raw 영어 원천: ItemSparse.enUS Description 4,828(hotfix 4,968), Achievement 394/130, Faction 59, ChrRaces 34, ChrClasses 9; Talent/TraitDefinition enUS 설명은 0행; **Spell enUS 미취득**(`wago.py:33`).
  - 압축 실측: 한국어 설명 열 5.58MB→607KB(xz), 영어 표본이 한국어와 같은 xz 크기. 영어 열 추가 시 압축본 +0.5~0.7MB 추정.
  - 위키: 12페이지 144,577바이트, BM25 토큰화는 영어 낱말 허용, `slang_aliases.json` 은 `local_mcp` 런타임 미연결.
  - `wowdb_tools.json` 은 영어(한글 0자), `wowdb` 원격 `locale` 기본 `enUS`, `claude_runner.py:307` 의 기본 `koKR` 은 서비스 슬라이스 소관. `api_catalog` catalog.json 한글 0자(영어 완비).
- [미검증]:
  - wago.tools 에서 `Spell` enUS CSV 가 실제로 받아지는지, `Description_lang` 채움률.
  - 영어 주문 툴팁의 정확한 포맷(`425 to 541`, `8 sec`, `$l` 복수 구문)과 `spell_desc.py` 수정량.
  - 영어 클라이언트 캐시로 `items.name_en` 5,213건을 채울 수 있는지(영어 클라이언트가 필요).
  - `wowf.io/en/…` 경로 존재 여부(외부 호출은 하지 않음).
  - 영어 모드에서 12KB 상한(한글 3바이트→영어 1바이트)이 도구 응답에 주는 실제 여유.
  - 압축본 +0.5~0.7MB 는 영어 설명을 한국어와 같은 분량으로 가정한 추정(Spell enUS 가 없어 실측하지 못함).
  - 위 작업 크기(S/M/L)는 코드 읽기 기준 추정이다.

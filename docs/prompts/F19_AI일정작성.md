# F19 AI 일정 작성

| 항목 | 내용 |
|---|---|
| 요구사항 | F19 AI 일정 작성 (우선순위 높음), spec 6번 AI 기능 규칙(일정 작성), 순서도 6 |
| 먼저 할 프롬프트 | F18(`trips/ai.py`, `fill_prompt`), F20(일정 모델과 API), F21(고정), F38(숙소 구간), F39(이동 시간 추정 `routes.estimate_minutes`, `walk_limit`, `by_air`) |
| API | 24 `POST /api/v1/trips/{id}/ai-schedules/` |
| 화면 | `/trips/:id/schedule`의 "AI로 일정 짜기" 상자, `ScheduleAvailability.vue`, `scheduleCapacity.js` |

아래 "프롬프트" 아래의 글을 모두 AI 코딩 도구에 보냅니다.

## 프롬프트

AI가 고른 여행지와 숙소를 기준으로 날짜별 일정을 짠다. AI는 날짜마다 갈 곳의 **순서와 머무는 시간만** 고르고, 시각은 코드가 숙소에서 출발해 이동 시간을 더하며 정한다. 그래서 시간이 겹치거나 이동할 틈이 없는 일정은 만들어지지 않는다. 영업시간, 쉬는 날, 점심·저녁, 고정 일정, 하루 이동 시간 상한을 지킨다. 회원 정보, 숙소 이름과 주소, 일정 제목은 AI에 보내지 않는다. AI가 실패해도 원래 일정은 그대로 둔다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

### 1. 상수 (`trips/schedule_ai.py`)

```python
DAY_HOURS = {'여유롭게': (time(10), time(19)), '보통': (time(9, 30), time(20)),
             '알차게': (time(9), time(21))}   # 하루에 다니는 시간 (설문 pace, Q38)
PLACES_PER_DAY = {'여유롭게': 3, '보통': 4, '알차게': 5}
DEFAULT_PACE = '보통'
MEAL_START = {'점심': time(11, 30), '저녁': time(17, 30)}  # 이보다 일찍 먹지 않는다.
LUNCH_UNTIL = time(15)  # 이 시각 전에 가는 맛집은 점심이다.
MEAL_DUE = {'점심': time(12, 30), '저녁': time(18, 30)}  # 이때가 지나면 남은 식사를 먼저 넣는다.
STAY_MINUTES = (30, 180)
DEFAULT_STAY = 60
CANDIDATE_COUNT = 30  # AI에게 보여 줄 장소 수. 여행이 길면 늘린다.
MAX_CANDIDATES = 60
MEAL_COUNT = 8        # 그중 맛집 수
DAY_TRIPS = ('넣기', '숙소 옮기기')  # 설문 Q41(day_trip)이 이 답이면 근교 당일치기 후보도 보여 준다.
MOVE_TITLE = '숙소 이동'
MOVE_MINUTES = 30     # 짐 챙기기와 체크아웃·체크인을 넣은 가장 짧은 숙소 이동
AI_TIMEOUT_SECONDS = 90  # 긴 여행은 답이 길어서 기본(40초)보다 오래 기다린다.
STEP_MINUTES = 10     # 시작 시각을 10분 단위로 올린다.
WEEKDAYS = '월화수목금토일'
CLOCK = r'([01]\d|2[0-3]):([0-5]\d)'
HOURS_LINE = re.compile(rf'(?:-\s*)?{CLOCK}\s*[~–-]\s*{CLOCK}(?:\s*\(.*\))?')
```

`_pace(trip)`은 `preferences['pace']`가 `DAY_HOURS`에 있으면 그 값, 아니면 `보통`.

### 2. AI에 보내는 글 (글자 그대로)

```python
_TASK = '아래 [장소 목록]에서만 골라 날짜마다 갈 곳의 순서와 머무는 시간을 정하세요.'
_RULES = '''지킬 것
- 장소는 목록의 번호로만 쓰고, 한 곳은 한 번만 넣으세요.
- [꼭 갈 곳]은 모두 넣으세요.
- 하루에 관광지는 %s곳쯤 넣고, 가까운 곳끼리 같은 날에 묶으세요. 하루는 숙소에서 출발해 숙소로 돌아옵니다.
- 날마다 점심과 저녁을 넣고, 점심은 12시 무렵, 저녁은 18시 무렵이 되도록 순서를 정하세요. 근처에 목록의 맛집이 있으면 그 번호를 쓰고, 없으면 {"meal": "점심"}이나 {"meal": "저녁"}으로 쓰세요.
- 쉬는 날이 적힌 곳은 그 요일에 넣지 마세요.
- 고정 일정의 시간에는 다른 곳을 넣지 마세요.
- 머무는 시간은 30~180분입니다.
'''
_ANSWER = '''- 결과는 아래 모양의 JSON으로만 쓰세요.
{"days": [{"date": "YYYY-MM-DD", "items": [{"attraction": 번호, "minutes": 90}, {"meal": "점심", "minutes": 60}]}]}

[여행 조건]
%s

[날짜]
%s

[꼭 갈 곳]
%s

[장소 목록]
%s
'''
PROMPT = f'당신은 여행 일정 설계자입니다. {_TASK}\n\n{_RULES}{_ANSWER}'
# 여러 도시에 묵거나 숙소를 옮기는 여행일 때만 [지킬 것]에 더한다.
_STAY_RULES = '''- 숙소를 옮기는 여행입니다. 날마다 [날짜]의 "머무는 도시"에 있는 장소를 넣고, 다른 도시의 장소는 넣지 마세요. 장소 목록의 "도시"가 그 장소가 있는 도시입니다.
- "숙소 이동"이 적힌 날은 아침에 숙소를 옮깁니다. 이동은 따로 넣으므로 쓰지 말고, 그날은 관광지를 1~2곳 적게 넣으세요.
'''
# 장소 목록에 근교 장소가 있을 때만 [지킬 것]에 더한다.
_NEARBY_RULES = '''- "근교"가 적힌 장소는 가까운 도시로 가는 당일치기 후보입니다. 여행이 3일 이상이면 근교 당일치기를 하루쯤 넣고, 근교가 아닌 장소만으로 날짜를 채우기 어려우면 근교에 가는 날을 늘리세요.
- 근교에 가는 날에는 한 근교 도시의 장소만 넣고, 식사는 {"meal": "점심"}이나 {"meal": "저녁"}으로 쓰세요.
'''
```

- `_with_city_rules(prompt, stays, candidates)`: 구간이 2개 이상이면 `_STAY_RULES`를, 후보 중 묵는 도시가 아닌 곳이 있으면 `_NEARBY_RULES`를 `_RULES` 끝에 붙여 `prompt.replace(_RULES, rules, 1)`.
- `%s`는 F18의 `fill_prompt`로 채운다(JSON, `ensure_ascii=False`, `indent=1`). 순서: 하루 관광지 수, 여행 조건, 날짜, 꼭 갈 곳(후보에 있는 번호만 정렬), 장소 목록.

`_describe_trip(trip, stays)` — 회원 정보, 숙소 이름과 주소, 일정 제목은 넣지 않는다:

```python
{'여행지': trip.destination.name,
 '숙소 구간': ['오사카 2박', ...],   # 구간이 2개 이상일 때만
 '대표 목적': trip.purpose, '추가 목적': answers.get('extra_purposes', []),
 '인원': f'{trip.people}명', '교통': trip.transport,
 # 아래는 값이 None, [], '상관없음'이 아닐 때만
 '여유': _pace(trip), '식사': meal_preferences, '혼잡': crowd_preference, '접근성': accessibility,
 '한 번에 걷는 시간(분)': walk_limit_minutes, '하루 이동 시간 상한(분)': daily_travel_limit_minutes}
```

`_describe_days(trip, fixed, begin=None, stays=None)` — 날짜마다:

- `{'date': 'YYYY-MM-DD', '요일': '일', '다니는 시간': '09:30~20:00', '고정 일정': ['10:00~12:00']}`. 고정 일정은 **시간만** 적고 제목은 적지 않는다.
- 구간이 2개 이상이면 `'머무는 도시'`(그날 밤 묵는 도시), 옮기는 날이면 `'숙소 이동'`: 같은 도시면 `같은 도시의 다른 숙소로`, 아니면 `{아침 도시}에서 {밤 도시}(으)로`.
- `begin`(F23)이 있으면 시작을 `max(아침, begin을 10분 단위로 올린 값)`으로 바꾸고, 다닐 시간이 끝난 날은 뺀다. 고정 일정도 `begin` 뒤에 끝나는 것만 적는다.

`_describe_place(place, stays)`:

- `{'번호', '이름', '분류', '위도': round(4), '경도': round(4)}`.
- 묵는 도시가 아니면 `'근교': 그 도시 이름`, 묵는 도시가 여럿이면 `'도시': 이름`.
- `'숙소에서 거리(km)'`: 그 도시에 묵을 때의 숙소(근교는 가장 가까운 숙소)에서 잰 거리, `round(1)`. 숙소 위치를 모르면 뺀다.
- 영업시간 글에서 `쉬는 날`이 든 줄이 있으면 `'쉬는 날': [그 줄들]`.

### 3. 후보 고르기

`candidate_limit(trip)` = `min(60, max(30, 일수 × 하루 관광지 수 + 8))`.

`pick_candidates(trip, must, skip=frozenset(), keep=frozenset(), indoor=False, stays=None)`:

- 목적 = `{대표 목적, *추가 목적} - {'상관없음'}`.
- 정렬 기준(앞이 먼저): 꼭 갈 곳 → (`indoor`이고 자연이면 뒤로) → `keep`(F23의 원래 계획) → 목적에 맞는 곳 → 그 도시 숙소(없으면 도시 중심)들에서 가장 가까운 거리.
- 도시마다 머무는 날수(`_city_days`: 옮기는 날은 밤에 묵는 도시로 센다)의 비율로 나눈다. 도시마다 `math.ceil(limit × 비율)`곳, 그중 맛집은 `math.ceil(8 × 비율)`곳. 맛집이 아닌 곳(꼭 갈 곳이면 맛집도)을 먼저 채우고 맛집을 붙인다. `skip`은 뺀다.
- `day_trip`이 `DAY_TRIPS`일 때만 근교(묵는 도시들의 `nearby_destinations`에서 묵는 도시를 뺀 곳)의 맛집이 아닌 관광지를 더한다. 자리 = `min(max(limit − 고른 수, 하루 관광지 수 × 2), 60 − 고른 수)`(적어도 이틀치). 근교의 식사는 위치 없는 `{"meal"}`로 넣는다.

### 4. 일정 만들기

`make_schedule(trip, must_visit=(), keep_fixed=True)` — 아직 저장하지 않는다:

1. `fixed` = `keep_fixed`면 고정 일정(`select_related('attraction')`), 아니면 `[]`.
2. `taken` = 고정 일정에 이미 있는 관광지. `excluded` = 회원이 지운 관광지 − `must_visit`. `wanted` = 가고 싶은 관광지(F14).
3. `must = ((wanted − excluded) | must_visit) − taken`. 후보는 `skip = taken | excluded`.
4. `ai.ask(..., timeout=AI_TIMEOUT_SECONDS)` → `read_plan` → `build_items`.

`read_plan(answer, trip, candidates)` → `{날짜: [(장소 또는 '점심'·'저녁', 분)]}`:

- `answer['days']`가 list가 아니면 `ai.AiError('AI 응답에 일정이 없습니다.')`.
- 날짜가 아니거나 여행 기간 밖인 날은 버린다. 항목은 dict만 본다.
- 분은 `_stay`: 정수가 아니면 60, 정수면 30~180으로 맞춘다(`type(x) is int`라 `True`도 60).
- `attraction`이 정수이고 후보에 있고 처음 나온 번호면 쓴다. 아니면 `meal`이 `점심`·`저녁`일 때 식사로 쓴다. 목록에 없는 장소와 두 번째로 나온 장소는 버린다.
- 쓴 장소가 하나도 없으면 `ai.AiError('AI가 고른 장소가 없습니다.')`.

`build_items(trip, plan, fixed, begin=None, stays=None)` — 날짜마다:

- `cursor` = 그날 다니는 시간의 시작, `close` = 끝. `here` = 그날 아침 숙소 좌표(숙소 이동을 그대로 두는 날이면 밤 숙소). 숙소가 없으면 None(이동 시간 0, 그날은 여는 시각부터).
- 그날 일정(`fixed`)을 `busy`로 정렬(시작, 끝, 위치).
- 숙소를 옮기는 날이고 그대로 두는 이동이 없으면 `_move_item`을 먼저 넣는다: 시간 = `max(30, 아침 숙소→밤 도시 중심 이동 분)`, 고정 일정과 겹치면 뒤로, 끝이 다음 날로 넘어가면 넣지 않는다. 제목 `숙소 이동: {아침 도시} → {밤 도시}` 또는 `숙소 이동: {도시} 안에서`(숙소 이름은 쓰지 않는다, 100자까지). 그 뒤 `here`는 밤 숙소.
- 그날 넣을 수 있는 관광지는 밤에 묵는 도시의 `schedule_destination_ids`(도시와 근교).
- 이미 먹은 식사(`_meal_taken`: 제목이 `점심 식사`·`저녁 식사`이거나, 맛집 관광지면 15시 전 시작은 점심, 아니면 저녁)는 다시 넣지 않는다.
- 줄에서 하나씩 꺼낸다(`_next_entry`): 지금 시각이 `MEAL_DUE`를 지났고 그 식사를 아직 안 먹었으면 뒤에 남은 식사(또는 맛집)를 먼저 꺼낸다.
  - 맛집이면 `_meal_of`: 15시 전이고 점심 전이면 점심, 아니면 저녁. 그 식사를 이미 먹었으면 건너뛴다(하루에 점심·저녁 한 번씩).
  - `{"meal"}`이면 목표는 지금 위치, 제목 `{점심|저녁} 식사`, 관광지 없음.
  - 관광지가 그 요일 쉬는 날(`closed_on`)이거나 그날 묵는 도시에서 먼 곳이면 건너뛴다.
  - 가장 이른 시작 = 식사면 `MEAL_START`, 영업시간이 한 가지(`open_range`)면 여는 시각도.
  - 이동 분 = `travel_minutes(trip, here, target)`. `daily_travel_limit_minutes`가 있고 오늘 이동 합이 넘으면 건너뛴다.
  - 시작 = `_round_up(max(cursor + 이동, 가장 이른 시작))`(10분 단위로 올림). 고정 일정과 겹치면 그 일정 끝 + (그 일정 위치에서 오는 이동 분)으로 미루고 다시 올린다.
  - 끝이 `close`를 넘으면 그날을 멈춘다(`break`). 영업 끝 시각을 넘으면 그 곳만 뺀다(`continue`).
  - `ScheduleItem(trip, attraction, title=이름[:100], date, start_time, end_time)`을 더하고 `cursor`, `here`, 이동 합을 바꾼다.

`travel_minutes(trip, start, goal)` (일정 사이 비워 둘 이동 시간 추정, 정확한 값은 F39):

- 한쪽이라도 위치가 없으면 0.
- 걷기 분이 `walk_limit(preferences)`(기본 15분) 이하면 걷기 분.
- 아니면 렌터카면 `taxi`, 아니면 `transit` 추정. `by_air('transit', km)`(아주 먼 곳)면 `transit` 추정과 비교해 짧은 쪽.

`closed_on(open_hours, day)`: 줄마다 `rf'쉬는 날:\s*(?:매주\s*)?(?:[월화수목금토일]요일,\s*)*{요일}요일.*'`에 맞으면 True. `open_range(open_hours)`: `HOURS_LINE`에 맞는 줄의 시간이 **한 가지**면 `(여는, 닫는)`(여는 < 닫는일 때만), 계절·요일마다 다르면 None.

### 5. API 24 (`AiScheduleView`, `trips/urls.py`의 `trips/<int:pk>/ai-schedules/`)

- 요청 `AiScheduleRequestSerializer`: `must_visit`(1 이상 정수 목록, 기본 `[]`, 최대 30개, 묵는 도시들의 관광지만 → 아니면 `이 여행지에 속한 관광지를 골라 주세요.`, 겹치면 하나로), `keep_fixed`(기본 True).
- 여행지가 없으면 400 `{'destination': ['여행지를 먼저 골라 주세요.']}`(AI를 부르지 않는다).
- **AI를 기다리는 동안 DB를 잠그지 않는다.** AI가 끝나면 `transaction.atomic` 안에서 여행을 잠그고, 고정하지 않은 일정(`keep_fixed`가 false면 모두)을 지우고 `bulk_create`, 꼭 갈 곳은 `include_again`, `unpublish_if_empty`.
- 201로 고정 일정까지 모든 일정을 돌려준다. 화면은 이 목록으로 바꾼다.
- `ai.AiError`면 `ai_failed(error, 'AI가 일정을 만들지 못했습니다. 다시 시도하거나 직접 작성해 주세요.')`: `logger.warning('AI 일정을 만들지 못했습니다: %s', error)`, `NoKeyError`면 글을 `서버에 AI Key가 없어 AI를 쓸 수 없습니다. 일정을 직접 작성해 주세요.`로 바꾸고 503. 원래 일정은 그대로 남는다.

### 6. 화면

**들어오자마자 짜기** (`startFromRoute`): 숙소를 고르고 오면 `?auto=1`(F37의 `nextStep`, 숙소를 고를 필요가 없는 여행도), 동행인 의견을 반영하고 오면 `?changed=1`(F24). 쿼리는 `router.replace`로 지운다. 여행지가 없으면 아무것도 하지 않는다. `auto`이고 고정하지 않은 일정이 없으면 묻지 않고 `makeWithAi(true)`. 아니면 `changed = true`와 안내 `이미 짠 일정이 있어 그대로 두었습니다. 숙소나 조건을 바꿨다면 다시 짜 주세요.` 또는 `동행인과 정한 곳을 넣어 일정을 다시 짤 수 있습니다.`

**AI 상자** (`section.box.planner`, 여행지가 있을 때, 고친 것이 있으면 `edited` 클래스):

- `BerryCat curious`(짜는 중에는 숨김), 제목 `AI로 일정 짜기`(일정이 있으면 `AI 일정 재추천`), `가까운 장소끼리 묶고 영업시간과 휴무일, 식사와 이동 시간을 고려해요.`
- 짜는 중: `BerryWalk luggage` + `베리가 방문 순서와 시간을 정리하고 있어요.`
- 고친 것이 있으면(`changed` && 일정 있음): `고친 내용이 있어요. 고정한 일정은 그대로 두고, 지운 관광지는 빼고, 동행인과 정한 곳은 넣어서 AI가 나머지를 다시 짭니다.`
- 숙소를 안 고른 구간이 있고 숙소를 고르는 여행이면 `(숙소를 고르지 않은 구간이 있습니다. )숙소를 고르면 숙소를 기준으로 동선을 짭니다.` + `숙소 고르기`. 회원이 정한 숙소인데 위치를 못 찾았으면 `정한 숙소의 위치를 찾지 못해 도시 중심을 기준으로 동선을 짭니다.`
- 고정 일정이 없으면 `이미 정한 일정이 있으면 직접 일정 추가로 넣어 주세요. 직접 넣은 일정은 고정되어 AI가 그 시간은 비워 두고 짭니다.`
- 가고 싶은 관광지가 있으면 `가고 싶은 관광지로 저장한 {n}곳은 따로 고르지 않아도 먼저 넣습니다.` + `동행인 의견 모으기`(F24).
- 지운 관광지가 있으면 `일정에서 지운 관광지는 다시 짤 때 넣지 않습니다.` + 이름마다 `다시 넣기`. 이름은 화면을 열 때 API 13으로 받는다(실패하면 `{번호}번`). `다시 넣기`는 API 20에 나머지 `excluded_attractions`를 보내고 `{이름}을(를) 다시 짤 때 넣을 수 있게 했습니다.` 실패 `되돌리지 못했습니다.`
- `<details>` `꼭 갈 관광지 (선택)` + `AttractionPicker`(여러 도시면 `cities`).
- 일정이 있으면 `고정한 일정은 그대로 둡니다. AI가 바꿔도 되는 일정은 고정 해제를 눌러 주세요.`
- 단추는 `ScheduleAvailability`가 그린다. 이름(`label`): 일정이 없으면 빈 글(기본 이름), 있으면 `AI 일정 재추천`, 고친 것이 있으면 `고친 내용으로 다시 짜기`.

**`makeWithAi(auto)`**: 고정하지 않은 일정이 있고 `auto`가 아니면 `window.confirm('고정하지 않은 일정 {n}개를 AI가 다시 짭니다. 고정한 일정은 그대로 두고, 지운 관광지 {m}곳은 넣지 않습니다. 계속할까요?')`(지운 곳이 없으면 `…그대로 두고 짭니다. 계속할까요?`). `must_visit`과 `keep_fixed: true`를 보낸다. 성공하면 목록을 바꾸고, 꼭 갈 곳은 뺀 목록에서 꺼내고, `changed = false`, 안내는 처음이면 `AI가 일정을 짰습니다. 마음에 드는 일정은 고정하고, 빼고 싶은 일정은 지운 뒤 다시 짜 보세요.`, 다시 짰으면 `AI가 고친 내용을 바탕으로 일정을 다시 짰습니다.` 실패하면 `accountError(err, 'AI가 일정을 만들지 못했습니다. 다시 시도해 주세요.')`(서버 글을 먼저 보인다).

**`ScheduleAvailability.vue`** (props `trip`, `busy`, `label`; emits `generate`, `datesChanged`, `saving`) — 만들기 전에 관광지가 모자라지 않은지 알려 준다:

- 묵는 도시마다 API 11(`nearby` 포함)과 API 12 두 번(전체, `category=맛집`)을 8초 제한으로 부른다. 수는 도시마다 더한다. 근교는 `sights > 0`이고 묵는 도시가 아닌 곳.
- `scheduleCapacity(trip, total, restaurants, nearbySights = 0)` (`scheduleCapacity.js`, 서버와 같은 규칙):
  - `days` = 일수, `daily` = 여유롭게 3 / 알차게 5 / 그 밖 4, `target = daily × days`, `sights = max(0, total − restaurants)`.
  - `limit = min(60, max(30, target + 8))`, `meals = min(restaurants, 8)`, `available = min(sights, limit − meals)`.
  - `dayTrip` = `day_trip`이 `넣기`·`숙소 옮기기`. `room = min(max(limit − available − meals, daily × 2), 60 − available − meals)`, `nearby = dayTrip ? min(nearbySights, max(room, 0)) : 0`.
  - 돌려주는 값 `{days, daily, target, sights, available, nearby, dayTrip, limited: available < sights, short: available + nearby < target}`.
- 세는 중 `관광지 수를 확인하고 있어요.` 실패 `관광지 수를 확인하지 못했어요. 일정은 그대로 생성할 수 있어요.` + `다시 확인`, `확인 없이 생성`.
- 모자라면(`short`) 또는 기간을 고치는 중이면:
  - 굵게 `등록된 관광지가 없어요.`(0곳) 또는 `일부 날짜에 자유 시간이 많을 수 있어요.`
  - `{days}일 동안 하루 {daily}곳씩 방문하려면 총 {target}곳이 필요해요. {도시들}에 등록된 관광지는 맛집을 제외하고 {sights}곳이에요.`
  - `limited`면 `현재 AI가 한 번에 검토할 수 있는 관광지는 맛집을 제외하고 최대 {available}곳이에요.`
  - 근교를 세면 `여러 도시 다니기를 골라서 근교 {이름들}의 관광지 {n}곳도 함께 검토해요.` 근교가 있는데 안 골랐으면 `여행 조건의 여러 도시 다니기에서 근교 당일치기를 고르면 가까운 {이름들}의 관광지 {n}곳도 넣을 수 있어요.` + `조건 다시 입력`.
  - 2박 이상이고 숙소를 고르는 여행인데 구간이 하나면 `숙소를 옮겨 다른 도시에 묵으면 그 도시의 관광지도 넣을 수 있어요.` + `숙소 옮기기`.
  - 관광지가 있으면 `같은 장소를 반복해서 추천하지 않아요. 영업시간과 이동 시간에 따라 방문할 곳이 더 줄어들 수 있어요.`
  - 단추: 관광지가 있으면 `여행 기간 변경`과 `{label 또는 '이대로 일정 생성'}`, 없으면 `다른 여행지 찾기`(trip-recommend).
  - 기간 바꾸기 폼: `저장된 일정의 날짜는 그대로 유지돼요. 기간을 바꾸면 기존 여행지 추천 결과가 초기화돼요.` `시작일`(원래 출발일이 아니면 min 오늘), `종료일`(min 시작일). 지난 출발일이면 F14의 `startProblem` 글. `기간 저장`(바뀐 게 없으면 막음)은 API 20, 실패 `여행 기간을 저장하지 못했습니다.`, 성공하면 `datesChanged`로 알리고 일정 화면은 `여행 기간을 변경했습니다.`. `취소`.
- 모자라지 않으면 단추 하나 `{label 또는 'AI로 일정 짜기'}`. 바쁘면 `처리 중입니다…`.

### 7. 테스트 (실제 AI는 부르지 않는다. `ai.ask`를 바꿔 끼운다)

`trips/test_schedules.py`:

- `test_closed_on`, `test_open_range`: 쉬는 날 줄과 한 가지 영업시간만 읽는다.
- `test_times_follow_the_ai_order`: AI가 정한 순서대로 시각이 정해진다. 숙소에서 1분 걸어 9:31에 닿으면 10분 단위로 올리고, 점심은 11:30 전에 먹지 않는다. 식사 일정은 `attraction`이 없다.
- `test_fixed_items_stay_and_the_rest_is_replaced`: F21.
- `test_closed_days_and_opening_hours`: 일요일에 쉬는 곳은 빠지고, 늦게 여는 곳은 여는 시각(14:00)에 넣는다. AI에 `쉬는 날: 매주 일요일`을 보낸다.
- `test_one_lunch_and_one_dinner_a_day`: 점심과 저녁은 하루 한 번씩.
- `test_a_late_meal_comes_first`: 13:50에 박물관을 나오면 12:30이 지났으므로 공원보다 점심을 먼저 넣는다.
- `test_unusable_parts_of_the_answer_are_dropped`: 없는 번호, 두 번 나온 번호, 이상한 날짜는 버리고, 머무는 시간은 30~180분, 모르면 60분.
- `test_daily_travel_limit_and_transport`: 하루 이동 상한 60분이면 대중교통 49분인 북쪽만 가고, 남쪽까지 66분을 더 가면 넘으므로 뺀다. 렌터카면 차로 36분이라 10:10에 닿는다.
- `test_without_lodging_the_day_starts_at_opening`: 숙소가 없으면 그날 다니는 시간의 시작부터. `여유롭게`면 AI 글에 `하루에 관광지는 3곳쯤`.
- `test_must_visit_and_wanted_places_go_to_the_ai`: [꼭 갈 곳]은 꼭 갈 곳과 가고 싶은 곳의 정렬 목록. 다른 도시 관광지나 이상한 값은 400 `must_visit`.
- `test_deleted_and_fixed_places_are_not_planned_again`: 지운 곳은 가고 싶은 곳이어도 후보에 없고, 고정 일정에 있는 곳도 없다. 꼭 갈 곳으로 다시 고르면 후보에 들어가고 뺀 목록에서도 꺼낸다.
- `test_prompt_has_no_private_data`: 아이디, 별명, 여행 제목, 숙소 이름·주소, 일정 제목, 알레르기·종교가 AI 글에 없다. `한식`(식사), `하루에 관광지는 5곳쯤`(알차게), `"숙소에서 거리(km)": 0.0`은 있다.
- `test_ai_failure_keeps_the_schedule`: AI가 실패하면 503 `다시 시도하거나 직접 작성`, Key가 없으면 503 `AI Key가 없어`이고 서버 기록에 `AI_API_KEY`. 쓸 수 있는 장소가 없는 답도 503. 원래 일정은 남는다.
- `test_needs_destination_and_owner`: 여행지가 없으면 400 `destination`이고 AI를 부르지 않는다. 남의 여행 403, 로그아웃 401.

`frontend/src/views/trips/scheduleCapacity.test.js`:

- `14일 여행에서 15곳만 등록된 도시라면 생성 전에 안내한다`
- `윤일을 포함한 3일 여행에서 설문별 방문 목표와 경계를 확인한다`
- `맛집과 후보 제한을 반영하고 식당만 있는 도시를 구분한다`
- `근교 당일치기를 고르면 근교 관광지도 세고, 고르지 않으면 세지 않는다`

### 8. 끝났는지 확인

- `.env`에 `AI_API_KEY`가 있으면, 숙소를 고른 뒤 일정 화면이 열리자마자 베리가 걷고 일정이 만들어진다. 같은 날 일정끼리 시간이 겹치지 않고, 점심·저녁이 한 번씩 들어 있다.
- Key를 비우면 503 글 `서버에 AI Key가 없어 AI를 쓸 수 없습니다. 일정을 직접 작성해 주세요.`가 보이고 직접 작성은 된다.

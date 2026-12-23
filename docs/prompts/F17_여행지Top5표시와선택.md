# F17 Top 5 표시·선택

| 항목 | 내용 |
|---|---|
| 요구사항 | F17 Top 5 표시·선택 (우선순위 높음), spec 11번 9(다음 순위 보기) |
| 먼저 할 프롬프트 | F16. AI 이유는 F18, 함께 다닐 도시와 나눠서 가기는 F38 |
| API | 22 여행지 추천, 23 추천 결과 조회, 20 여행 수정(여행지 고르기) |
| 화면 | `/trips/:id/recommend` (`TripRecommendView.vue`), `BerryWalk.vue`, `ScoreCoverage.vue`, `loadRecommendations.js` |

아래 "프롬프트" 아래의 글을 모두 AI 코딩 도구에 보냅니다.

## 프롬프트

점수가 높은 여행지 5곳을 보여 주고 회원이 직접 고르게 한다. 10위까지 저장하고 "다음 순위 보기"로 6~10위를 보인다. 5곳보다 적으면 있는 만큼 보여 주고 조건을 바꾸라고 안내한다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

### 1. 모델 `Recommendation` (`trips/models.py`)

| 필드 | 타입 |
|---|---|
| trip | FK Trip, CASCADE, related_name `recommendations` |
| destination | FK Destination, CASCADE, related_name `+` |
| rank | PositiveSmallInteger (순위) |
| score | PositiveSmallInteger (점수) |
| score_detail | JSONField (항목별 점수, 계산할 수 없는 항목은 null) |
| ai_reason | TextField (추천 이유, F18) |
| companions | JSONField list, 기본 [] (F38) |
| stay_plan | JSONField list, 기본 [] (F38) |
| plan_score | PositiveSmallInteger, null (F38) |

`ordering=['rank']`, `UniqueConstraint(['trip','destination'], name='unique_recommendation')`.

### 2. API (`RecommendationView`, `IsAuthenticated` + `IsTripOwner`)

- **22 `POST /api/v1/trips/{id}/recommendations/`**
  - `ranked = rank_destinations(trip, limit=None)`, `results = ranked[:SAVED_COUNT]`.
  - 이유는 **DB를 붙잡지 않도록 저장하기 전에** `make_reasons(trip, results)`(F18)로 만든다.
  - `transaction.atomic()` 안에서 이 여행의 예전 결과를 지우고 `bulk_create`. 점수와 `score_detail`은 `round_score`.
  - 결과가 있으면 201, 없으면 200 `[]`.
- **23 `GET` 같은 주소**: 저장한 결과를 순위대로. 단 렌터카 여행은, 저장한 `score_detail.transport`가 지금 `transport_score(trip)`(프로필의 면허를 바꿨을 수 있음)과 다르면 `[]`을 돌려 화면이 다시 계산하게 한다.
- 응답 줄 `RecommendationSerializer`: `rank, destination, name, country_code, image_url, tags, alert_level, water, toilet, internet, expected_cost, best_months, score, score_detail, ai_reason, companions, stay_plan, plan_score`.
- 점수 조건이 바뀌면 F14의 PATCH가 결과를 지운다.

### 3. 기다리는 화면 (`loadRecommendations.js`)

```js
export async function loadRecommendations(client, url, minimumMs, onCreate,
  { config, showIntro = false, painted = performance.now() } = {}) {
  let { data } = await client.get(url, config)
  if (data.length) {
    if (!showIntro) return data
  } else {
    onCreate?.()
    data = (await client.post(url, null, config)).data
  }
  const start = await painted
  const remaining = minimumMs - (performance.now() - start)
  if (remaining > 0) await new Promise((resolve) => setTimeout(resolve, remaining))
  return data
}
```

저장한 결과가 있으면 바로 보이고, 새로 만들 때만 최소 `minimumMs`(여행지 2,000ms) 동안 기다리는 화면을 보인다. 숙소(F37)도 쓴다.

`recommendationMessage(nickname, kind)`: 별명이 없으면 `여행자`, `님`이 없으면 붙인다. 여행지는 `베리가 {별명}님에게 딱 맞는 여행지를 찾고 있어요!`, 숙소는 `베리가 {별명}님을 위해 편안하게 머물 수 있는 숙소를 찾고 있어요!`.

`BerryWalk.vue` (props `transparent`, `luggage`): `viewBox="0 0 440 112"` `crispEdges` 언덕 그림(해 `#ffe29a`, 구름, 언덕 `#c2dbcc`·`#91ba92`, 흙길 `#f4dcad`와 점선, 양 끝 나무) 위를 `<BerryCat walking>`이 걷는다. `luggage`면 노란 여행 가방(`#ffc454`)을 끈다. `aria-hidden`.

### 4. 화면 `/trips/:id/recommend` (이름 `trip-recommend`, 로그인 필요)

- 상수 `TOP_COUNT = 5`, `SCORES = [{purpose,'여행 목적',35}, {budget,'예산',25}, {season,'여행 시기',20}, {transport,'교통·동행',15}, {hygiene,'물·화장실·인터넷',5}]`, `ALERTS = ['없음','1단계 여행유의','2단계 여행자제','3단계 출국권고','4단계 여행금지']`.
- 머리 `header.intro`: `✦　YOUR NEXT ADVENTURE`, `h1 나에게 맞는 여행지 <em>Top {보이는 수}</em>`. 요약 `2027.01.10 – 2027.01.12`, `n명`, 목적(상관없음이 아니면), `조건 수정`(`trip-new?trip=id`). 오른쪽 `추천 점수와 예상 경비를<br>함께 비교해 보세요.` + `<BerryCat curious>`.
- 불러오기: API 19로 여행을 받고 `loadRecommendations(client, '/trips/{id}/recommendations/', 2000)`. 기다리는 동안 `<BerryWalk luggage>`와 별명 문구. 오류 `내 여행이 아닙니다.`(403), `여행을 찾을 수 없습니다.`(404), `여행지를 추천하지 못했습니다.` + `다시 시도`. 프로필(API 5)도 받는다.
- 0곳: F15의 안내 + `조건 다시 입력`.
- 안내 상자 `.coverage-notice`: `추천 점수와 반영 항목을 함께 확인해 보세요.` / `반영 항목은 취향과 여행지 자료를 바탕으로 실제 점수를 계산한 항목의 수예요.`. 회원이 답하지 않은 항목(목적 상관없음, 예산 없음, 위생 모두 0)이 있으면 `베리의 팁 · {항목들} 조건을 더 알려 주면 취향에 맞는 여행지를 찾는 데 도움이 돼요!` + `조건 더 입력하기 →`.
- 5곳보다 적으면 `조건에 맞는 여행지가 {n}곳입니다. 예산이나 날짜를 바꾸면 더 볼 수 있습니다.`
- 카드 `ol.results > li.result`(1위는 `.first`):
  - `{n}위` 배지, `<PlacePhoto :place="{ name, image_url, source: 'Wikidata' }">`(F11)
  - `h2 {도시} <span class="sub">{한국어 나라 이름}</span>`, AI 이유 `.reason`
  - `.facts`: `예상 현지 경비` `{1,234,000}원` 또는 `확인 필요`; `여행하기 좋은 달` `3, 4, 5월` / `일 년 내내`(12개) / `확인 필요`
  - 경보 1단계 이상이면 `.warning` `여행경보 · {단계}`
  - `<details>` `점수 자세히 보기`: 항목마다 `{점수} / {만점}점`, 답하지 않았으면 `고르지 않음`, 자료가 없으면 `확인 필요`; `여행경보`; `관광지 특징`(tags, 없으면 확인 필요); `나라 전체의 지표: 안전한 물 n% · 위생 시설 n% · 인터넷 이용 n% (World Bank)`
  - 오른쪽 `.result-score`: `추천 점수` `<b>{점수}점</b> / 100점`, 막대(`width: 점수%`), `<ScoreCoverage>`(`반영 항목 {n} / 5개`, 칸 5개 중 채운 수, `role="meter"`. 0점도 계산된 점수다), `여행지 선택 →`(누르는 동안 `저장하는 중`, 모든 버튼 막힘).
- 아래: 5곳보다 많으면 `다음 순위 보기` / `다음 순위 접기`, `조건 다시 입력`.
- `.box.conditions`:
  - `점수에 넣은 조건`: 답한 항목 중 어느 도시라도 점수가 계산된 것(`여행 목적: 문화`, `예산: 1,000,000원`, `여행 시기: 1월`, `교통: 대중교통`, `안전한 물 중요, …`)
  - 숙소 설문을 답했으면 `숙소 조건은 여행지를 고른 뒤 숙소를 추천할 때 씁니다.`
  - `day_trip`을 답했으면 `함께 다니기 좋은 도시는 설문 답({답})에 맞춰 고르고, 점수에는 넣지 않습니다.`
  - `확인이 필요한 조건` / `아직 자료가 없어 점수에 넣지 못했습니다.`: 답했는데 계산되지 못한 항목 + 숙소·Q41을 뺀 선택 설문 답(`describeAnswers`)
  - `주의할 점`: 프로필에 흡연이면 `흡연 규정은 나라마다 다릅니다.`, 음주면 `음주 규정은 나라마다 다릅니다.`, 민감정보에 동의했으면 `알레르기와 종교에 맞는 식당과 방문 예절을 확인해 주세요.`(민감정보 내용은 보이지도 보내지도 않는다)
- 맨 아래 출처 문단: "점수는 자료가 있는 항목만 100점 만점으로 바꾼 값입니다. 예상 현지 경비는 공무원 여비 규정으로 계산한 참고 금액이며, 항공권과 기차표 값은 빠져 있습니다. 여행하기 좋은 달은 NASA POWER의 날씨 자료(2001~2025년)로 골랐습니다. 여행경보는 외교부 자료이며, 떠나기 전에 다시 확인해 주세요."
- 고르기 `choose(place, plan = [])`: API 20 `PATCH {destination}`. 나눠서 가기(F38)를 골랐거나 이미 구간이 있으면 API 47 `PUT stays/ {stays}`. 성공하면 `router.push(nextStep(data))`(F14의 steps.js). 실패하면 서버의 `wanted_attractions[0]`, `destination[0]`, `stays[0]` 중 있는 것, 없으면 `여행지를 저장하지 못했습니다. 다시 시도해 주세요.`

### 5. 테스트

- 백엔드: `test_recommend_and_read_again`(POST 201 → GET 같은 결과), `test_rental_recommendations_use_saved_license_change`(면허를 바꾸면 GET이 []),`test_saves_ten`, `test_no_candidates`(200 []), `test_old_recommendations_are_removed`(조건을 바꾸면 지워짐), 남의 여행 403.
- 프론트: `loadRecommendations.test.js`(저장된 결과는 바로, 없으면 POST 후 최소 시간), `recommendationMessage.test.js`(별명 없음, `님` 중복 없음), `recommendationCoverage.test.js`(0점은 센다, null은 안 셈).

### 6. 끝났는지 확인

- 여행지를 정하지 않고 설문을 마치면 베리가 가방을 끌며 걷는 화면이 2초쯤 보인 뒤 Top 5 카드가 나오고, `여행지 선택 →`을 누르면 숙소 또는 일정 화면으로 간다.

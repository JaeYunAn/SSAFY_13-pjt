# 내가 한 일 (안재윤)

품자는 2026-12-10부터 12-23까지 강현서와 둘이 만든 여행 추천·일정 서비스입니다. 저는 데이터를 모으는 일부터 추천 점수, AI 일정까지 "여행을 짜는 과정"을 맡았습니다.

## 한눈에 보기

| 항목 | 숫자 | 센 방법 |
|---|---|---|
| 커밋 | 151개 (전체 241개) | 병합을 빼면 107개 (전체 179개). GitHub로 옮긴 때의 `master`(704c7f9) |
| 맡은 API | 34개 (전체 60개) | [구현 명세 10번](../spec.md#10-api-60개)을 담당으로 나눔 |
| 백엔드 테스트 | 323개 (전체 381개) | 테스트 함수를 마지막으로 고친 사람 (`git blame`) |
| 모은 데이터 | 여행지 107곳(31개 나라), 관광지 2,198개, 숙소 1,555곳 | fixture를 DB에 넣어 셈 |

코드와 테스트를 쓸 때 AI 코딩 도구(Codex, Claude Code)의 도움을 받았습니다. 도구가 지킬 규칙은 [AGENTS.md](../../AGENTS.md)에 정해 두었습니다.

## 맡은 기능

| 안재윤 | 강현서 |
|---|---|
| 여행지·관광지·숙소 데이터 수집 | 회원가입, 로그인, 프로필 |
| 여행지·숙소 추천 점수와 추천 이유 | 관광지 탐색·상세 화면, 관심 관광지, 지도 |
| 일정 관리, AI 일정, 남은 일정 다시 짜기 | 커뮤니티, 공개 코스 목록·상세·복제 |
| 여러 도시와 숙소 옮기기 | 전체 화면 디자인, 게임형 설문 화면 |
| 동행인 의견 모으기 | 여행 준비물, 업적과 캐릭터 꾸미기 |
| 코스 공개 설정, 코스 추천과 댓글 | 회원·게시글 관리자 |
| 여행지·관광지·숙소 관리자 | 발표 자료 |

여행 관련 화면은 제가 기능을 만들고 강현서가 디자인을 다듬은 곳이 많습니다. 작업별 담당은 [기능 흐름 문서](../flowchart.md#사람별-담당)에 있습니다.

## 직접 정한 설계

### 점수는 규칙으로, 이유는 AI로

추천 순위를 AI에게 맡기면 왜 1위인지 설명하기 어렵습니다. 그래서 점수는 코드가 계산하고, AI는 정해진 점수를 보고 이유 2문장만 씁니다.

| 여행지 점수 | 배점 | 숙소 점수 | 배점 |
|---|---|---|---|
| 여행 목적 | 35 | 위치 | 45 |
| 예산 | 25 | 종류·등급 | 20 |
| 시기 | 20 | 시설 | 20 |
| 교통·동행 | 15 | 가격 | 15 |
| 위생 | 5 | | |

- 자료가 없는 항목은 0점으로 두지 않고 뺀 뒤, 남은 항목의 만점으로 나눠 100점으로 바꿉니다. 화면에는 "반영 항목 5 / 5개"처럼 몇 개로 계산했는지 함께 보여 줍니다.
- AI가 실패하면 점수로 만든 기본 문구를 보여 주므로 추천은 멈추지 않습니다.
- 코드: [여행지 점수](../../backend/trips/scoring.py#L23), [100점으로 바꾸기](../../backend/trips/scoring.py#L76), [숙소 점수](../../backend/trips/lodging_scoring.py#L66)

### AI는 순서만, 시각과 검증은 코드로

AI에는 후보 장소 30~60곳을 번호로 보내고, 날짜별 순서와 머무는 시간만 받습니다.

- 목록에 없는 번호, 두 번 나온 곳, 여행 기간 밖의 날짜는 [답을 읽을 때](../../backend/trips/schedule_ai.py#L243) 버립니다.
- 시각은 [코드가 이동 시간을 더해](../../backend/trips/schedule_ai.py#L278) 정합니다. 고정한 일정, 쉬는 날, 영업시간, 점심·저녁 시간을 지키고 일정이 겹치지 않습니다.
- 잘못된 답을 일부러 섞어 넣는 [테스트](../../backend/trips/test_schedules.py#L305)로 확인합니다.

### 바꾸기 전에 보여 주고, 동의해야 저장

남은 일정 다시 짜기는 기준 시각 뒤의 일정만 바꿉니다. 새로 넣을 일정과 빠질 일정을 먼저 보여 주고, 회원이 동의하면 그때 본 내용 그대로 저장합니다. 저장할 때 AI를 다시 부르지 않습니다. ([코드](../../backend/trips/schedule_ai.py#L134), [테스트](../../backend/trips/test_reschedule.py#L111))

### AI에 보내지 않을 정보

알레르기·종교, 아이디, 별명, 숙소 이름과 주소는 AI에 보내지 않습니다. 다시 짜는 이유도 글로 받지 않고 정해 둔 다섯 가지 중에서 고르게 했습니다. 보내는 글에 개인정보가 없는지 [테스트](../../backend/trips/test_schedules.py#L383)로 확인합니다.

### 외부 API가 실패해도 멈추지 않기

길찾기 Key가 없거나 호출이 실패하면 [직선거리로 추정한 시간](../../backend/trips/routes.py#L118)을 "추정"이라는 표시와 함께 보여 줍니다. 서버 기록에 남기는 오류에서는 Key를 지웁니다.

### 명세와 서버가 어긋나면 테스트가 실패하게

API가 60개로 늘어, 명세의 주소·메서드와 실제 서버를 비교하는 [테스트](../../backend/config/tests.py#L135)를 만들었습니다. 둘 중 하나만 바꾸면 테스트가 실패합니다.

## 데이터 수집

수집 명령이 외부 자료를 받아 fixture(JSON)로 저장하고, `loaddata`로 DB에 넣습니다. 서비스를 쓰는 동안에는 이 자료를 다시 받지 않습니다. 전체 흐름은 [시스템 구성도](architecture.svg)에, 출처별 이용 조건은 [데이터 출처 문서](../../backend/places/fixtures/README.md)에 있습니다.

| 자료 | 출처 | 결과 | 코드 |
|---|---|---|---|
| 관광지 | Wikidata | 1,412개 (국내 469, 해외 943) | [wikidata.py](../../backend/places/collectors/wikidata.py) |
| 국내 관광지, 영업시간 | 한국관광공사 TourAPI | 786개. 국내 1,255개 중 1,058개에 영업시간 | [public_data.py](../../backend/places/collectors/public_data.py) |
| 숙소 | TourAPI(국내), OpenStreetMap(해외) | 455곳, 1,100곳 | [lodgings.py](../../backend/places/collectors/lodgings.py) |
| 여행하기 좋은 달 | NASA POWER 25년치 날씨 | 여행지별 | [climate.py](../../backend/places/collectors/climate.py) |
| 하루 경비 | 공무원 여비 규정, 환율 | 여행지별 | [travel_costs.py](../../backend/places/collectors/travel_costs.py) |
| 새 여행지 후보 | Wikidata, 영어 위키보이지 | 31개 나라에서 43곳 | [candidates.py](../../backend/places/collectors/candidates.py) |

- 이미 모은 것은 건너뛰고, 하루 호출 한도가 끝나면 거기까지 저장해 다음 날 이어서 모읍니다.
- `--only 도시이름`으로 한 도시만 모을 때도 관광지를 [가장 가까운 도시](../../backend/places/collectors/wikidata.py#L262)에 넣어, 옆 도시의 관광지가 섞이지 않게 했습니다.

## 핵심 코드 위치

| 기능 | 코드 | 테스트 |
|---|---|---|
| 여행지 추천 점수 | [scoring.py](../../backend/trips/scoring.py) | [tests.py](../../backend/trips/tests.py) |
| 숙소 추천 점수 | [lodging_scoring.py](../../backend/trips/lodging_scoring.py) | [test_lodgings.py](../../backend/trips/test_lodgings.py) |
| AI 일정과 다시 짜기 | [schedule_ai.py](../../backend/trips/schedule_ai.py) | [test_schedules.py](../../backend/trips/test_schedules.py), [test_reschedule.py](../../backend/trips/test_reschedule.py) |
| 여러 도시와 숙소 구간 | [stays.py](../../backend/trips/stays.py), [companions.py](../../backend/trips/companions.py) | [test_stays.py](../../backend/trips/test_stays.py) |
| 이동 방법 비교 | [routes.py](../../backend/trips/routes.py) | [test_schedules.py](../../backend/trips/test_schedules.py) |
| 동행인 의견 | [votes.py](../../backend/trips/votes.py) | [test_votes.py](../../backend/trips/test_votes.py) |
| 동선 지도 화면 | [ScheduleMap.vue](../../frontend/src/views/trips/ScheduleMap.vue) (강현서와 함께) | [routeChoice.test.js](../../frontend/src/views/trips/routeChoice.test.js) |

어려웠던 문제를 푼 과정은 [문제 해결 기록](troubleshooting.md)에 있습니다.

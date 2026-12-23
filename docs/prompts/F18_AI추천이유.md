# F18 AI 추천 이유

| 항목 | 내용 |
|---|---|
| 요구사항 | F18 AI 추천 이유 (우선순위 높음), spec 6번 AI 기능 규칙, 11번 16(모델) |
| 먼저 할 프롬프트 | F17 |
| 만드는 곳 | `trips/ai.py`(AI를 부르는 함수 하나), `trips/reasons.py` |

아래 "프롬프트" 아래의 글을 모두 AI 코딩 도구에 보냅니다.

## 프롬프트

추천한 여행지마다 AI가 이유를 쉬운 존댓말 2문장으로 쓴다. AI는 1~5위만 한 번에 묻고(여행지 추천 1번당 AI 1번), 6~10위와 AI가 실패한 곳에는 점수로 만든 기본 문구를 쓴다. Key가 없거나 AI가 실패해도 추천은 멈추지 않는다. 개인을 알 수 있는 정보, 알레르기·종교, 선택 설문은 AI에 보내지 않는다. 답변, 주석, 커밋 메시지는 쉬운 한국어로 쓴다.

### 1. AI 호출 (`trips/ai.py`)

```python
URL = 'https://gms.ssafy.io/gmsapi/api.openai.com/v1/chat/completions'
MODEL = 'gpt-6-luna'
TIMEOUT_SECONDS = 40

class AiError(Exception):
    """AI를 쓸 수 없을 때"""

class NoKeyError(AiError):
    """AI Key가 없을 때. 다시 시도해도 소용없다."""
```

- `ask(prompt, timeout=TIMEOUT_SECONDS)`: Key는 `os.getenv('AI_API_KEY', '').strip()`. 없으면 `NoKeyError('AI_API_KEY가 설정되지 않았습니다.')`.
- 본문 `{'model': MODEL, 'messages': [{'role': 'user', 'content': prompt}], 'response_format': {'type': 'json_object'}}`. 헤더 `Authorization: Bearer {key}`, `Content-Type: application/json`, `User-Agent: Pumja/1.0`. 표준 라이브러리 `urllib.request`만 쓴다(새 패키지 없음).
- 돌려주는 값: `json.loads(data['choices'][0]['message']['content'])`.
- 오류: `HTTPError` → `AiError(f'HTTP {code}')`(오류 내용에 Key가 들어 있을 수 있어 상태 코드만), `OSError`·`HTTPException` → 오류 이름, 모양이 틀리면 `AiError('AI 응답 모양이 예상과 다릅니다.')`. 모두 `from None`.
- 자동으로 다시 시도하지 않는다.

### 2. 추천 이유 (`trips/reasons.py`)

```python
AI_COUNT = 5             # 이 순위까지만 AI가 이유를 쓴다.
EXAMPLE_COUNT = 3        # AI에게 알려 줄 관광지 수
MAX_REASON_LENGTH = 400  # 이보다 긴 답은 쓰지 않는다.
SCORE_NAMES = {'purpose': '여행 목적', 'budget': '예산', 'season': '여행 시기',
               'transport': '교통·동행', 'hygiene': '물·화장실·인터넷'}
INDICATOR_NAMES = {'water': '안전한 물', 'toilet': '위생 시설', 'internet': '인터넷 이용'}
LEVELS = {1: '고려하면 좋음', 2: '중요'}
```

AI에 보내는 글 `PROMPT`(그대로 쓴다):

```text
당신은 여행 상담가입니다. 아래 여행 조건과 항목별 점수만 근거로, 여행지마다 추천하는 이유를 쉬운 한국어 존댓말 2문장으로 쓰세요.

지킬 것
- 주어지지 않은 내용은 쓰지 마세요. 가격, 영업시간, 기온과 비, 치안, 숙소, 이동 시간은 자료가 없으므로 쓰지 마세요.
- 예산 점수가 만점이면 현지 경비가 예산 안이라는 뜻입니다. 항공권 같은 교통비는 빠진 값이므로 "현지 경비"라고 쓰고, 금액은 쓰지 마세요.
- 여행 시기는 "여행하기 좋은 달"인지만 쓰세요.
- "확인 필요"인 항목은 좋다거나 나쁘다고 쓰지 마세요.
- 물·화장실·인터넷은 나라 전체의 지표입니다. 도시나 시설의 평가처럼 쓰지 마세요.
- 점수의 숫자는 쓰지 마세요.
- 결과는 아래 모양의 JSON으로만 쓰세요. 번호는 여행지의 번호입니다.
{"reasons": {"번호": "추천하는 이유 2문장"}}

[여행 조건]
%s

[여행지와 항목별 점수]
%s
```

- `fill_prompt(prompt, *values)`: `%s` 자리에 `json.dumps(value, ensure_ascii=False, indent=1)`.
- 여행 조건 `_describe_trip(trip)` — 회원 정보와 선택 설문은 넣지 않는다: `{'여행 목적', '날짜': '2027-01-10 ~ 2027-01-12 (3일)', '인원': '2명', '예산': '정하지 않음' 또는 '1000000원', '교통', '중요하게 보는 것': {'안전한 물': '중요', ...}(고른 것만)}`.
- 여행지 `_describe_result(trip, result, records)`: `{'번호', '이름', '나라 코드', '조사한 관광지의 분류별 수', '관광지 예'(그 목적의 Wikidata 관광지 이름 3개, 목적이 상관없음이면 아무 분류), '항목별 점수': {'여행 목적': '35점 (만점 35점)' / '확인 필요'(답했는데 자료 없음) / '회원이 고르지 않음'}, '여행하기 좋은 달'(없으면 '확인 필요'), '나라 전체의 지표': {'안전한 물': '98% (World Bank, 2022)' 또는 '확인 필요'}}`. 기준 연도는 F08의 `places/data/indicators.json`.
- `ask_reasons(prompt, pks)`: `answer['reasons']`가 dict가 아니면 `AiError('AI 응답에 추천 이유가 없습니다.')`. 번호마다 글자이고 공백을 뺀 길이가 1~400자일 때만 쓰고, 공백을 한 칸으로 정리한다. 이상한 답은 버리고 기본 문구를 남긴다.
- `make_reasons(trip, results)`: 먼저 모두 `basic_reason`으로 채우고, `results[:AI_COUNT]`만 AI에 물어 덮어쓴다. `AiError`면 `logger.warning('AI 추천 이유 대신 기본 문구를 씁니다: %s', error)`.
- 기본 문구 `basic_reason(trip, result)`:
  - 첫 문장: 목적 점수가 없으면 `여행 목적을 뺀 다른 조건으로 {도시}의 점수를 계산했습니다.`, 그 목적 관광지가 있으면 `{도시}에서 조사한 관광지 {합계}곳 중 {n}곳이 {목적} 관광지입니다.`, 없으면 `{도시}에서 조사한 관광지 중에는 {목적} 관광지가 없습니다.`
  - 둘째 문장: 답했는데 자료가 없어 계산하지 못한 항목이 있으면 `{항목들} 점수는 자료가 없어 확인이 필요합니다.`, 없으면 `고른 조건을 모두 점수에 반영했습니다.`

### 3. 테스트 (실제 AI는 부르지 않는다. `ai.ask`를 바꿔 끼운다)

- `test_without_key`: Key가 없으면 `AiError`이고 `urlopen`을 부르지 않는다. 추천은 기본 문구로 저장된다.
- `test_answer`: JSON을 받아 돌려준다. 주소는 `ai.URL`, 모델은 `gpt-6-luna`.
- `test_errors`: Key를 `SECRET`으로 두고 HTTP 401, URLError, TimeoutError, ConnectionResetError, HTML 응답, `[]`, 빈 `choices`, JSON이 아닌 답, `None`이 모두 `AiError`이고 오류 글에 `SECRET`이 없다.
- `test_ai_reason`: AI 답이 1~5위에 들어간다.
- `test_only_five_places_go_to_ai`: AI에 보낸 여행지는 5곳, 6위부터는 기본 문구.
- `test_strange_ai_answers`: 빈 글, 400자 초과, 글자가 아닌 값, 없는 번호는 기본 문구.
- `test_basic_reason_when_purpose_does_not_matter`.
- `test_private_information_is_not_sent_to_ai`: 흡연·음주를 켜고 제목 "비밀 제목", 정한 숙소 "비밀 숙소"/"비밀 주소"로 추천했을 때, AI에 보낸 글에 도시 이름(부산)은 있고 아이디, 별명, "비밀", "흡연", "음주", "알레르기", "종교"는 없다.

### 4. 끝났는지 확인

- `.env`에 `AI_API_KEY`가 있으면 1~5위 카드에 2문장 이유가, 6위부터는 "…곳이 문화 관광지입니다. 고른 조건을 모두 점수에 반영했습니다." 같은 기본 문구가 보인다. Key를 비워도 추천은 그대로 된다.

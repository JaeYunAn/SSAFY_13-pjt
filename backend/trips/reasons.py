"""추천 이유 만들기. AI가 쓰고, 실패하면 점수로 만든 기본 문구를 쓴다."""
import json
import logging

from places.collectors.worldbank import RECORD_PATH
from places.models import Attraction

from . import ai
from .models import Trip
from .scoring import MAX_SCORES, PURPOSE_SOURCE

logger = logging.getLogger(__name__)

AI_COUNT = 5             # 이 순위까지만 AI가 이유를 쓴다.
EXAMPLE_COUNT = 3        # AI에게 알려 줄 관광지 수
MAX_REASON_LENGTH = 400  # 이보다 긴 답은 쓰지 않는다.

SCORE_NAMES = {
    'purpose': '여행 목적', 'budget': '예산', 'season': '여행 시기',
    'transport': '교통·동행', 'hygiene': '물·화장실·인터넷',
}
INDICATOR_NAMES = {'water': '안전한 물', 'toilet': '위생 시설', 'internet': '인터넷 이용'}
LEVELS = {1: '고려하면 좋음', 2: '중요'}

PROMPT = '''당신은 여행 상담가입니다. 아래 여행 조건과 항목별 점수만 근거로, 여행지마다 추천하는 이유를 쉬운 한국어 존댓말 2문장으로 쓰세요.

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
'''


def make_reasons(trip, results):
    """여행지 번호 → 추천 이유"""
    reasons = {
        result['destination'].pk: basic_reason(trip, result) for result in results
    }
    if results:
        try:
            reasons.update(_ask_ai(trip, results[:AI_COUNT]))
        except ai.AiError as error:
            logger.warning('AI 추천 이유 대신 기본 문구를 씁니다: %s', error)
    return reasons


def basic_reason(trip, result):
    """항목별 점수로 만든 2문장"""
    name = result['destination'].name
    counts = result['counts']
    if result['detail']['purpose'] is None:
        first = f'여행 목적을 뺀 다른 조건으로 {name}의 점수를 계산했습니다.'
    elif counts[trip.purpose]:
        first = (
            f'{name}에서 조사한 관광지 {sum(counts.values())}곳 중 '
            f'{counts[trip.purpose]}곳이 {trip.purpose} 관광지입니다.'
        )
    else:
        first = f'{name}에서 조사한 관광지 중에는 {trip.purpose} 관광지가 없습니다.'

    unknown = [SCORE_NAMES[key] for key in _unknown_scores(trip, result)]
    if unknown:
        second = f'{", ".join(unknown)} 점수는 자료가 없어 확인이 필요합니다.'
    else:
        second = '고른 조건을 모두 점수에 반영했습니다.'
    return f'{first} {second}'


def _unknown_scores(trip, result):
    """회원이 답했는데 자료가 없어 계산하지 못한 항목"""
    skipped = {
        'purpose': trip.purpose == Trip.ANY,
        'budget': trip.budget is None,
        'hygiene': not (trip.need_water or trip.need_toilet or trip.need_internet),
    }
    return [
        key for key, score in result['detail'].items()
        if score is None and not skipped.get(key)
    ]


def _ask_ai(trip, results):
    records = json.loads(RECORD_PATH.read_text(encoding='utf-8'))['indicators']
    destinations = [_describe_result(trip, result, records) for result in results]
    return ask_reasons(
        fill_prompt(PROMPT, _describe_trip(trip), destinations),
        [result['destination'].pk for result in results],
    )


def fill_prompt(prompt, *values):
    """AI에 보낼 글의 %s 자리에 JSON을 넣는다."""
    return prompt % tuple(
        json.dumps(value, ensure_ascii=False, indent=1) for value in values
    )


def ask_reasons(prompt, pks):
    """AI가 쓴 이유를 번호 → 이유로 돌려준다."""
    answer = ai.ask(prompt)
    written = answer.get('reasons') if isinstance(answer, dict) else None
    if not isinstance(written, dict):
        raise ai.AiError('AI 응답에 추천 이유가 없습니다.')

    reasons = {}
    for pk in pks:
        reason = written.get(str(pk))
        # 이상한 답은 버린다. 그 번호에는 기본 문구가 남는다.
        if isinstance(reason, str) and 0 < len(reason.strip()) <= MAX_REASON_LENGTH:
            reasons[pk] = ' '.join(reason.split())
    return reasons


def _describe_trip(trip):
    """AI에 보낼 여행 조건. 회원 정보와 선택 설문은 넣지 않는다."""
    levels = {'안전한 물': trip.need_water, '화장실': trip.need_toilet, '인터넷': trip.need_internet}
    return {
        '여행 목적': trip.purpose,
        '날짜': f'{trip.start_date} ~ {trip.end_date} ({trip.days}일)',
        '인원': f'{trip.people}명',
        '예산': '정하지 않음' if trip.budget is None else f'{trip.budget}원',
        '교통': trip.transport,
        '중요하게 보는 것': {
            name: LEVELS[level] for name, level in levels.items() if level
        },
    }


def _describe_result(trip, result, records):
    """AI에 보낼 여행지 정보"""
    destination = result['destination']
    examples = Attraction.objects.filter(
        destination=destination, source=PURPOSE_SOURCE
    )
    if trip.purpose != Trip.ANY:
        examples = examples.filter(category=trip.purpose)

    unknown = _unknown_scores(trip, result)
    scores = {}
    for key, score in result['detail'].items():
        if score is not None:
            scores[SCORE_NAMES[key]] = f'{score:.0f}점 (만점 {MAX_SCORES[key]}점)'
        else:
            scores[SCORE_NAMES[key]] = '확인 필요' if key in unknown else '회원이 고르지 않음'

    indicators = {}
    for key, name in INDICATOR_NAMES.items():
        value = getattr(destination, key)
        record = records[key]['countries'].get(destination.country_code, {})
        indicators[name] = (
            '확인 필요' if value is None
            else f'{value}% (World Bank, {record.get("year", "기준 연도 확인 필요")})'
        )

    return {
        '번호': destination.pk,
        '이름': destination.name,
        '나라 코드': destination.country_code,
        '조사한 관광지의 분류별 수': dict(result['counts']),
        '관광지 예': list(examples.values_list('name', flat=True)[:EXAMPLE_COUNT]),
        '항목별 점수': scores,
        '여행하기 좋은 달': destination.best_months or '확인 필요',
        '나라 전체의 지표': indicators,
    }

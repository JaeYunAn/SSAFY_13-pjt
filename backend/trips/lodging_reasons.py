"""숙소 추천 이유 만들기. AI가 쓰고, 실패하면 점수로 만든 기본 문구를 쓴다."""
import logging

from . import ai
from .lodging_scoring import (
    MAX_SCORES, confirmed_facilities, measured_places, skipped_scores, total_price,
    wanted_places,
)
from .reasons import LEVELS, ask_reasons, fill_prompt

logger = logging.getLogger(__name__)

SCORE_NAMES = {
    'location': '위치', 'kind': '종류·등급', 'facilities': '시설', 'price': '가격',
}
PLACE_NAMES = {
    'city_center': '도심',
    'attractions_nearby': '관광지',
    'transit_nearby': '역·정류장',
    'restaurants_nearby': '식당',
    'shops_nearby': '편의점·마트',
    'medical_access': '병원·약국',
}
FACILITY_NAMES = {
    'wifi': '무료 Wi-Fi', 'breakfast': '조식', 'pool': '수영장', 'gym': '헬스장',
    'parking': '주차장', 'laundry': '세탁 시설', 'climate_control': '냉난방 시설',
    'elevator': '엘리베이터', 'kitchen': '주방 및 취사 시설',
    'luggage_storage': '짐 보관 서비스',
}

PROMPT = '''당신은 여행 상담가입니다. 아래 회원이 고른 숙소 조건과 숙소 정보만 근거로, 숙소마다 추천하는 이유를 쉬운 한국어 존댓말 2문장으로 쓰세요.

지킬 것
- 주어지지 않은 내용은 쓰지 마세요. 치안, 청결, 방음, 전망, 서비스, 평판은 자료가 없으므로 쓰지 마세요.
- 숙소 이름은 주지 않습니다. 이름을 짐작해 쓰지 말고 "이 숙소"라고 쓰세요.
- "확인 필요"인 것과 회원이 고르지 않은 것은 쓰지 마세요. 화면에 따로 보여 줍니다.
- 조건에 맞는 점을 먼저 쓰고, 맞지 않는 점이 있으면 짧게 덧붙이세요.
- 거리는 모두 직선거리입니다. 걷는 시간으로 바꾸지 말고 "직선거리"라고 쓰세요.
- 요금은 "참고 요금"이라고 쓰세요. 예약할 수 있다고 쓰지 마세요.
- 점수의 숫자는 쓰지 마세요.
- 결과는 아래 모양의 JSON으로만 쓰세요. 번호는 숙소의 번호입니다.
{"reasons": {"번호": "추천하는 이유 2문장"}}

[숙소 조건]
%s

[숙소 정보와 항목별 점수]
%s
'''


def make_reasons(trip, results):
    """숙소 번호 → 추천 이유"""
    reasons = {result['lodging'].pk: basic_reason(trip, result) for result in results}
    if results:
        prompt = fill_prompt(
            PROMPT, _describe_trip(trip),
            [_describe_result(trip, result) for result in results],
        )
        try:
            reasons.update(ask_reasons(prompt, list(reasons)))
        except ai.AiError as error:
            logger.warning('AI 숙소 추천 이유 대신 기본 문구를 씁니다: %s', error)
    return reasons


def basic_reason(trip, result):
    """항목별 점수로 만든 2문장"""
    nearest = [
        (meters, PLACE_NAMES[key])
        for key in measured_places(trip.preferences, result['distances'])
        if (meters := result['distances'][key]) is not None
    ]
    if nearest:
        meters, name = min(nearest)
        first = f'이 숙소에서 {name}까지 직선거리로 약 {distance_text(meters)}입니다.'
    else:
        first = '고른 위치 조건까지의 거리는 확인이 필요합니다.'

    unknown = [SCORE_NAMES[key] for key in _unknown_scores(trip, result)]
    confirmed = confirmed_facilities(trip.preferences, result['lodging'])
    if unknown:
        second = f'{", ".join(unknown)} 점수는 자료가 없어 확인이 필요합니다.'
    elif confirmed:
        names = ', '.join(FACILITY_NAMES[code] for code in confirmed)
        second = f'고른 시설 가운데 있다고 확인된 것은 {names}입니다.'
    else:
        second = '고른 숙소 조건을 모두 점수에 반영했습니다.'
    return f'{first} {second}'


def distance_text(meters):
    return f'{meters}m' if meters < 1000 else f'{meters / 1000:.1f}km'


def _unknown_scores(trip, result):
    """회원이 답했는데 자료가 없어 계산하지 못한 항목"""
    skipped = skipped_scores(trip.preferences)
    return [
        key for key, score in result['detail'].items()
        if score is None and key not in skipped
    ]


def _describe_trip(trip):
    """AI에 보낼 숙소 조건. 회원 정보와 다른 설문 답변은 넣지 않는다."""
    answers = trip.preferences
    budget = answers.get('nightly_lodging_budget')
    return {
        '인원': f'{trip.people}명',
        '가까우면 좋은 곳': {
            PLACE_NAMES[key]: LEVELS[weight]
            for key, weight in wanted_places(answers).items()
        },
        '숙소 종류': answers.get('lodging_types') or '상관없음',
        '숙소 수준': answers.get('lodging_grade', '상관없음'),
        '원하는 시설': [
            FACILITY_NAMES[code] for code in answers.get('lodging_facilities', [])
        ] or '상관없음',
        '전체 일행의 1박 예산': '정하지 않음' if budget is None else f'{budget}원',
    }


def _describe_result(trip, result):
    """AI에 보낼 숙소 정보. 숙소 이름과 주소는 넣지 않고 번호로만 구분한다."""
    lodging, distances = result['lodging'], result['distances']
    unknown = _unknown_scores(trip, result)
    scores = {}
    for key, score in result['detail'].items():
        if score is not None:
            scores[SCORE_NAMES[key]] = f'{score:.0f}점 (만점 {MAX_SCORES[key]}점)'
        else:
            scores[SCORE_NAMES[key]] = '확인 필요' if key in unknown else '회원이 고르지 않음'
    price = total_price(trip, lodging)
    return {
        '번호': lodging.pk,
        '종류': lodging.kind,
        '등급': f'{lodging.grade}성' if lodging.grade else '확인 필요',
        '직선거리': {
            name: '확인 필요' if key not in distances
            else '3km 안에서 찾지 못함' if distances[key] is None
            else distance_text(distances[key])
            for key, name in PLACE_NAMES.items()
        },
        '고른 시설': {
            FACILITY_NAMES[code]: {True: '있음', False: '없음'}.get(
                lodging.facilities.get(code), '확인 필요'
            )
            for code in trip.preferences.get('lodging_facilities', [])
        },
        '전체 일행의 1박 참고 요금': '확인 필요' if price is None else f'{price}원',
        '항목별 점수': scores,
    }

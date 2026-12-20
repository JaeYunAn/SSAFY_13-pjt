"""함께 다니기 좋은 도시와 숙소 구간 제안 (설문 Q41). 규칙은 docs/spec.md 5번에 있다.

- 넣지 않기: 제안하지 않는다.
- 넣기·상관없음: 근교(100km 안) 당일치기로 가기 좋은 도시를 보여 준다.
- 숙소 옮기기: 같은 나라에서 500km 안의 도시를 보여 주고, 박 수를 나누는 안과 그 점수를 만든다.
함께 다닐 도시도 추천에서 빠지지 않은(여행경보·예산) 곳이어야 하고, 관광지가 있어야 한다.
비행기나 배로 가야 하는 섬은 함께 다닐 도시로 권하지 않는다(숙소 구간에는 직접 넣을 수 있다).
"""
from django.db.models import Count

from places.models import Attraction
from places.nearby import NEARBY_KM, STAY_KM, nearby_destinations

COMPANION_COUNT = 3
ISLANDS = {('제주', 'KR'), ('오키나와', 'JP'), ('발리', 'ID')}
MOVE = '숙소 옮기기'
ONE_CITY = '넣지 않기'


def round_score(score):
    """반올림. 파이썬의 round()는 2.5를 2로 만들어서 쓰지 않는다."""
    return int(score + 0.5)


def count_sights():
    """여행지 번호 → 맛집을 뺀 관광지 수"""
    rows = (
        Attraction.objects.exclude(category='맛집').order_by()
        .values_list('destination_id').annotate(Count('id'))
    )
    return dict(rows)


def companions_for(trip, destination, ranked, sights):
    """함께 다니기 좋은 도시. [{destination, name, distance_km, score, sights}]

    ranked는 rank_destinations(trip, limit=None)의 결과, sights는 count_sights()의 결과다.
    """
    choice = trip.preferences.get('day_trip')
    if choice == ONE_CITY:
        return []
    scores = {
        result['destination'].pk: result for result in ranked
        if sights.get(result['destination'].pk)
    }
    km = STAY_KM if choice == MOVE else NEARBY_KM
    found = [
        (scores[other.pk], far, other)
        for far, other in nearby_destinations(destination, km)
        if other.pk in scores and (other.name, other.country_code) not in ISLANDS
    ]
    found.sort(key=lambda row: (-round(row[0]['total'], 6), row[1], row[2].pk))
    return [
        {
            'destination': other.pk, 'name': other.name, 'distance_km': round(far),
            'score': round_score(result['total']), 'sights': sights[other.pk],
        }
        for result, far, other in found[:COMPANION_COUNT]
    ]


def stay_plan(trip, destination, score, companions):
    """숙소를 옮기며 다니는 박 수 나누기 안과 그 점수(도시 점수를 박 수로 가중 평균).

    2~4박은 두 도시, 5박부터는 함께 다닐 도시가 둘 이상이면 세 도시로 나눈다.
    대표 여행지에 가장 많이 묵고, 함께 다닐 도시는 점수가 높은 곳을 가까운 순서로 다닌다.
    """
    nights = trip.days - 1
    if trip.preferences.get('day_trip') != MOVE or nights < 2 or not companions:
        return [], None
    count = 3 if nights >= 5 and len(companions) >= 2 else 2
    other = max(1, nights // (count + 1))
    chosen = sorted(companions[:count - 1], key=lambda city: city['distance_km'])
    plan = [{'destination': destination.pk, 'name': destination.name,
             'nights': nights - other * (count - 1)}]
    plan += [{'destination': city['destination'], 'name': city['name'], 'nights': other}
             for city in chosen]
    scores = {destination.pk: score, **{city['destination']: city['score'] for city in chosen}}
    total = sum(scores[row['destination']] * row['nights'] for row in plan) / nights
    return plan, round_score(total)

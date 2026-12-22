"""함께 다니기 좋은 도시와 숙소 구간 제안 (설문 Q41). 규칙은 docs/spec.md 5번에 있다.

- 넣지 않기: 제안하지 않는다.
- 넣기·상관없음: 근교(100km 안) 당일치기로 가기 좋은 도시를 보여 준다.
- 숙소 옮기기: 같은 나라에서 여행 길이에 맞는 거리(3박까지 500km, 6박까지 1,000km,
  7박부터 제한 없음) 안의 도시를 보여 주고, 박 수를 나누는 안과 그 점수를 만든다.
  유럽과 홍콩·마카오는 다른 나라 도시도 같은 거리 안에서 고르고, 7박부터는 1,500km까지다.
함께 다닐 도시도 추천에서 빠지지 않은(여행경보·예산) 곳이어야 하고, 관광지가 있어야 한다.
비행기(섬은 배도)로 가야 하는 도시는 4박부터 권하고, 그 도시에는 2박 이상 묵게 나눈다.
"""
from django.db.models import Count

from places.models import Attraction
from places.nearby import NEARBY_KM, nearby_destinations, stay_km

COMPANION_COUNT = 3
ISLANDS = {('제주', 'KR'), ('오키나와', 'JP'), ('발리', 'ID'), ('호놀룰루', 'US')}
FLIGHT_KM = 500     # 이보다 멀면 비행기로 가는 도시로 본다.
FLIGHT_NIGHTS = 4   # 비행기로 가는 도시는 이 박 수부터 권한다.
FLIGHT_STAY = 2     # 비행기로 가는 도시에는 이만큼 이상 묵는다. 이동에 반나절을 쓰기 때문이다.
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


def by_air(destination, name, km):
    """대표 여행지에서 그 도시로 비행기(섬은 배도)를 타고 가야 하는지"""
    country = destination.country_code
    return (
        km > FLIGHT_KM
        or (destination.name, country) in ISLANDS
        or (name, country) in ISLANDS
    )


def companions_for(trip, destination, ranked, sights):
    """함께 다니기 좋은 도시. [{destination, name, country_code, distance_km, score, sights, flight}]

    ranked는 rank_destinations(trip, limit=None)의 결과, sights는 count_sights()의 결과다.
    """
    choice = trip.preferences.get('day_trip')
    if choice == ONE_CITY:
        return []
    scores = {
        result['destination'].pk: result for result in ranked
        if sights.get(result['destination'].pk)
    }
    nights = trip.days - 1
    move = choice == MOVE
    km = stay_km(nights) if move else NEARBY_KM
    abroad_km = stay_km(nights, abroad=True) if move else NEARBY_KM
    can_fly = move and nights >= FLIGHT_NIGHTS
    found = [
        (scores[other.pk], far, other)
        for far, other in nearby_destinations(destination, km, abroad_km)
        if other.pk in scores and (can_fly or not by_air(destination, other.name, far))
    ]
    found.sort(key=lambda row: (-round(row[0]['total'], 6), row[1], row[2].pk))
    return [
        {
            'destination': other.pk, 'name': other.name, 'country_code': other.country_code,
            'distance_km': round(far),
            'score': round_score(result['total']), 'sights': sights[other.pk],
            'flight': by_air(destination, other.name, far),
        }
        for result, far, other in found[:COMPANION_COUNT]
    ]


def stay_plan(trip, destination, score, companions):
    """숙소를 옮기며 다니는 박 수 나누기 안과 그 점수(도시 점수를 박 수로 가중 평균).

    companions는 companions_for()의 결과다.

    2~4박은 두 도시, 5박부터는 함께 다닐 도시가 둘 이상이면 세 도시로 나눈다.
    함께 다닐 도시는 max(1, 박 수 ÷ (도시 수 + 1))박씩이고, 비행기로 가는 도시는 2박 이상이다.
    대표 여행지에는 어느 도시보다 적지 않게 묵는다. 그럴 수 없으면 도시 수를 줄인다.
    함께 다닐 도시는 점수가 높은 곳을 가까운 순서로 다닌다.
    """
    nights = trip.days - 1
    if trip.preferences.get('day_trip') != MOVE or nights < 2 or not companions:
        return [], None
    most = 3 if nights >= 5 else 2
    for count in range(min(most, len(companions) + 1), 1, -1):
        chosen = companions[:count - 1]
        base = max(1, nights // (count + 1))
        others = [max(base, FLIGHT_STAY if city['flight'] else 1) for city in chosen]
        if nights - sum(others) >= max(others):
            break
    else:
        return [], None
    plan = [{'destination': destination.pk, 'name': destination.name,
             'nights': nights - sum(others)}]
    plan += [
        {'destination': city['destination'], 'name': city['name'], 'nights': stay}
        for city, stay in sorted(zip(chosen, others), key=lambda pair: pair[0]['distance_km'])
    ]
    scores = {destination.pk: score, **{city['destination']: city['score'] for city in chosen}}
    total = sum(scores[row['destination']] * row['nights'] for row in plan) / nights
    return plan, round_score(total)

"""숙소 추천 점수 계산. 기준은 docs/spec.md 5번의 "숙소 추천"에 있다.

선택 설문의 숙소 문항으로 계산한다. 답하지 않았거나 자료가 없는 항목은 None으로 두고,
남은 항목의 만점을 100점으로 바꿔 비교한다.
"""
from places.collectors.common import distance_km
from places.models import Attraction

from .preferences import ANY
from .scoring import total_score

MAX_SCORES = {'location': 45, 'kind': 20, 'facilities': 20, 'price': 15}
SAVED_COUNT = 5
NEAR_SPOTS = 5           # 가고 싶은 관광지가 없을 때 거리를 잴 가까운 관광지 수
FULL_SCORE_METERS = 1000  # 이 거리까지 만점
ZERO_SCORE_METERS = 3000  # 이 거리부터 0점
OVER_BUDGET_LIMIT = 1.5  # 요금이 예산의 이 배수가 되면 0점
DEFAULT_CAPACITY = 2     # 객실 최대 인원을 모를 때

# 위치 문항 → Lodging.nearby에 저장한 이름
NEARBY_KEYS = {
    'transit_nearby': 'transit',
    'restaurants_nearby': 'restaurants',
    'shops_nearby': 'shops',
    'medical_access': 'medical',
}
LOCATION_KEYS = ('city_center', 'attractions_nearby', *NEARBY_KEYS)
GRADES = {'실속형': (1, 2), '표준형': (3,), '고급형': (4, 5)}
# 넓은 섬이라 여행지 좌표가 도심이 아닌 곳. 도심까지의 거리를 재지 않는다.
NO_CENTER = {('제주', 'KR'), ('오키나와', 'JP'), ('발리', 'ID')}


class Distances:
    """여행지에 있는 숙소에서 다른 곳까지의 직선거리(m)를 잰다."""

    def __init__(self, trip):
        city = trip.destination
        self.center = None
        if (city.name, city.country_code) not in NO_CENTER:
            self.center = (city.latitude, city.longitude)
        # 숙소를 옮기는 여행은 구간의 도시에 있는 가고 싶은 관광지만 본다.
        self.wanted = list(
            trip.wanted_attractions.filter(destination=city).values_list('latitude', 'longitude')
        )
        self.spots = self.wanted or list(
            Attraction.objects.filter(destination=city)
            .values_list('latitude', 'longitude')
        )

    def measure(self, lodging):
        """위치 문항 → 거리. 3km 안에서 못 찾았으면 None, 모르면 넣지 않는다."""
        found = {}
        if self.center:
            found['city_center'] = _meters(lodging, self.center)
        if self.spots:
            nearest = sorted(_meters(lodging, spot) for spot in self.spots)
            if not self.wanted:
                nearest = nearest[:NEAR_SPOTS]
            found['attractions_nearby'] = round(sum(nearest) / len(nearest))
        for key, name in NEARBY_KEYS.items():
            if name in lodging.nearby:
                found[key] = lodging.nearby[name]
        return found


def rank_lodgings(trip):
    """고른 여행지의 숙소를 순위대로 돌려준다.

    한 곳은 {'lodging', 'detail', 'total', 'distances'} 모양이다.
    """
    distances = Distances(trip)
    results = []
    for lodging in trip.destination.lodgings.all():
        measured = distances.measure(lodging)
        detail = {
            'location': location_score(trip.preferences, measured),
            'kind': kind_score(trip.preferences, lodging),
            'facilities': facilities_score(trip.preferences, lodging),
            'price': price_score(trip, lodging),
        }
        results.append({
            'lodging': lodging,
            'detail': detail,
            'total': total_score(detail, MAX_SCORES),
            'distances': measured,
        })

    results.sort(key=lambda result: (
        -round(result['total'], 6),
        sum(score is None for score in result['detail'].values()),
        -len(confirmed_facilities(trip.preferences, result['lodging'])),
        result['distances'].get('attractions_nearby', 0),
        result['lodging'].name,
    ))
    return results[:SAVED_COUNT]


def wanted_places(preferences):
    """중요하다고 고른 곳 → 중요도. 고르지 않았으면 관광지까지의 거리를 본다."""
    wanted = {key: preferences[key] for key in LOCATION_KEYS if preferences.get(key)}
    return wanted or {'attractions_nearby': 1}


def measured_places(preferences, distances):
    """거리를 잴 수 있는 곳 → 중요도. 고른 곳을 하나도 못 재면 관광지를 본다."""
    wanted = wanted_places(preferences)
    measured = {key: weight for key, weight in wanted.items() if key in distances}
    if not measured and 'attractions_nearby' in distances:
        return {'attractions_nearby': 1}
    return measured


def location_score(preferences, distances):
    items = [
        (weight, _closeness(distances[key]))
        for key, weight in measured_places(preferences, distances).items()
    ]
    if not items:
        return None
    average = sum(w * value for w, value in items) / sum(w for w, _ in items)
    return MAX_SCORES['location'] * average


def kind_score(preferences, lodging):
    """고른 종류와 등급에 맞으면 만점. 둘 다 골랐으면 반씩 나눈다."""
    matches = []
    if preferences.get('lodging_types'):
        matches.append(lodging.kind in preferences['lodging_types'])
    grades = GRADES.get(preferences.get('lodging_grade'))
    if grades and lodging.grade is not None:
        matches.append(lodging.grade in grades)
    if not matches:
        return None
    return MAX_SCORES['kind'] * sum(matches) / len(matches)


def facilities_score(preferences, lodging):
    """고른 시설 중 있는지 없는지 확인된 것만으로 구한 비율"""
    known = [
        lodging.facilities[code] for code in preferences.get('lodging_facilities', [])
        if code in lodging.facilities
    ]
    if not known:
        return None
    return MAX_SCORES['facilities'] * sum(known) / len(known)


def price_score(trip, lodging):
    """일행의 1박 참고 요금이 예산 안이면 만점, 넘을수록 감점"""
    budget = trip.preferences.get('nightly_lodging_budget')
    cost = total_price(trip, lodging)
    if budget is None or cost is None:
        return None
    if cost <= budget:
        return MAX_SCORES['price']
    limit = budget * OVER_BUDGET_LIMIT
    if cost >= limit:
        return 0
    return MAX_SCORES['price'] * (limit - cost) / (limit - budget)


def room_count(trip, lodging):
    """일행이 묵는 데 필요한 객실 수"""
    capacity = lodging.capacity or DEFAULT_CAPACITY
    return -(-trip.people // capacity)  # 올림


def total_price(trip, lodging):
    """전체 일행의 1박 참고 요금"""
    if lodging.price is None:
        return None
    return lodging.price * room_count(trip, lodging)


def confirmed_facilities(preferences, lodging):
    """고른 시설 가운데 있다고 확인된 시설"""
    return [
        code for code in preferences.get('lodging_facilities', [])
        if lodging.facilities.get(code)
    ]


def skipped_scores(preferences):
    """회원이 답하지 않아서 계산하지 않는 항목"""
    skipped = {
        'kind': (
            not preferences.get('lodging_types')
            and preferences.get('lodging_grade', ANY) == ANY
        ),
        'facilities': not preferences.get('lodging_facilities'),
        'price': preferences.get('nightly_lodging_budget') is None,
    }
    return {key for key, skip in skipped.items() if skip}


def _meters(lodging, point):
    return round(distance_km(lodging.latitude, lodging.longitude, *point) * 1000)


def _closeness(meters):
    """1km 안이면 1, 3km부터 0, 그 사이는 비례"""
    if meters is None:
        return 0
    ratio = (ZERO_SCORE_METERS - meters) / (ZERO_SCORE_METERS - FULL_SCORE_METERS)
    return min(1, max(0, ratio))

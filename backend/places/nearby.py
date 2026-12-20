"""근교 여행지. 당일치기 일정 후보와 일정에 넣을 수 있는 관광지의 범위를 정한다."""
from .collectors.common import distance_km
from .models import Destination

NEARBY_KM = 100  # 같은 나라에서 도시 중심끼리 이 거리(직선) 안이면 근교로 본다.


def nearby_destinations(destination):
    """같은 나라의 근교 여행지를 가까운 순으로 돌려준다. [(거리 km, 여행지)]"""
    if destination is None:
        return []
    found = []
    others = Destination.objects.filter(country_code=destination.country_code).exclude(
        pk=destination.pk
    )
    for other in others:
        km = distance_km(destination.latitude, destination.longitude, other.latitude, other.longitude)
        if km <= NEARBY_KM:
            found.append((km, other))
    return sorted(found, key=lambda pair: (pair[0], pair[1].pk))


def schedule_destination_ids(destination):
    """일정에 넣을 수 있는 관광지의 여행지 번호: 여행지와 근교 여행지"""
    if destination is None:
        return set()
    return {destination.pk, *(other.pk for _, other in nearby_destinations(destination))}

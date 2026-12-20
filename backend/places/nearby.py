"""근교 여행지. 당일치기 일정 후보, 함께 다닐 도시, 일정에 넣을 수 있는 관광지의 범위를 정한다."""
import math

from .collectors.common import distance_km
from .models import Destination

NEARBY_KM = 100  # 같은 나라에서 도시 중심끼리 이 거리(직선) 안이면 근교로 본다.
# 숙소를 옮기며 함께 다니기 좋은 도시로 추천하는 거리(직선). 여행이 길수록 먼 도시도 묶는다.
# (이 박 수까지, km). 서울~부산은 약 325km, 도쿄~후쿠오카는 약 880km. 7박부터는 같은 나라 전체
STAY_KM = ((3, 500), (6, 1000))


def stay_km(nights):
    """숙소를 옮기며 함께 다닐 도시의 거리 한도(km). 7박부터는 한도가 없다."""
    return next((km for most, km in STAY_KM if nights <= most), math.inf)


def nearby_destinations(destination, km=NEARBY_KM):
    """같은 나라에서 km 안에 있는 여행지를 가까운 순으로 돌려준다. [(거리 km, 여행지)]"""
    if destination is None:
        return []
    found = []
    others = Destination.objects.filter(country_code=destination.country_code).exclude(
        pk=destination.pk
    )
    for other in others:
        far = distance_km(destination.latitude, destination.longitude, other.latitude, other.longitude)
        if far <= km:
            found.append((far, other))
    return sorted(found, key=lambda pair: (pair[0], pair[1].pk))


def schedule_destination_ids(destination):
    """일정에 넣을 수 있는 관광지의 여행지 번호: 여행지와 근교 여행지"""
    if destination is None:
        return set()
    return {destination.pk, *(other.pk for _, other in nearby_destinations(destination))}

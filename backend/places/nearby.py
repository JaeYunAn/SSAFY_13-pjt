"""근교 여행지. 당일치기 일정 후보, 함께 다닐 도시, 일정에 넣을 수 있는 관광지의 범위를 정한다.

함께 다니는 범위는 같은 나라다. 다만 국경을 쉽게 넘는 지역(홍콩·마카오, 유럽)은 지역 전체를 본다.
다른 나라 도시도 같은 나라 도시와 같은 거리 한도를 쓰고, 7박부터는 ABROAD_KM 안까지만 묶는다.
"""
import math

from .collectors.common import distance_km
from .models import Destination

NEARBY_KM = 100  # 같은 나라(지역)에서 도시 중심끼리 이 거리(직선) 안이면 근교로 본다.
# 숙소를 옮기며 함께 다니기 좋은 도시로 추천하는 거리(직선). 여행이 길수록 먼 도시도 묶는다.
# (이 박 수까지, km). 서울~부산은 약 325km, 도쿄~후쿠오카는 약 880km. 7박부터는 같은 나라 전체
STAY_KM = ((3, 500), (6, 1000))
# 국경을 쉽게 넘는 지역. 홍콩·마카오는 페리로 1시간쯤이고, 유럽은 기차와 비행기로 나라 사이를 다닌다
# (영국·스위스 포함). 튀르키예는 도시 대부분이 아시아 쪽이라 넣지 않는다.
REGIONS = {
    '홍콩·마카오': frozenset({'HK', 'MO'}),
    '유럽': frozenset({
        'AT', 'BE', 'CH', 'CZ', 'DE', 'DK', 'ES', 'FI', 'FR', 'GB', 'GR', 'HR', 'HU', 'IE',
        'IS', 'IT', 'LU', 'MC', 'NL', 'NO', 'PL', 'PT', 'SE', 'SI', 'SK',
    }),
}
# 7박부터 같은 나라는 거리 한도가 없지만, 다른 나라 도시는 이 거리(직선) 안까지만 묶는다.
# 파리~로마 약 1,100km, 파리~리스본 약 1,450km, 파리~아테네 약 2,100km
ABROAD_KM = 1500


def region_codes(country_code):
    """함께 다닐 수 있는 나라 코드. 묶인 지역이 아니면 그 나라뿐이다."""
    return next(
        (codes for codes in REGIONS.values() if country_code in codes), frozenset({country_code})
    )


def stay_km(nights, abroad=False):
    """숙소를 옮기며 함께 다닐 도시의 거리 한도(km). 7박부터 같은 나라는 한도가 없고 다른 나라는 ABROAD_KM"""
    return next((km for most, km in STAY_KM if nights <= most), ABROAD_KM if abroad else math.inf)


def nearby_destinations(destination, km=NEARBY_KM, abroad_km=None):
    """같은 나라(묶인 지역이면 그 지역)에서 km 안에 있는 여행지를 가까운 순으로 돌려준다.

    다른 나라 도시는 abroad_km(없으면 km) 안이어야 한다. [(거리 km, 여행지)]
    """
    if destination is None:
        return []
    abroad_km = km if abroad_km is None else abroad_km
    found = []
    others = Destination.objects.filter(
        country_code__in=region_codes(destination.country_code)
    ).exclude(pk=destination.pk)
    for other in others:
        far = distance_km(destination.latitude, destination.longitude, other.latitude, other.longitude)
        if far <= (km if other.country_code == destination.country_code else abroad_km):
            found.append((far, other))
    return sorted(found, key=lambda pair: (pair[0], pair[1].pk))


def schedule_destination_ids(destination):
    """일정에 넣을 수 있는 관광지의 여행지 번호: 여행지와 근교 여행지"""
    if destination is None:
        return set()
    return {destination.pk, *(other.pk for _, other in nearby_destinations(destination))}

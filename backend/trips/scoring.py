"""여행지 추천 점수 계산. 기준은 docs/spec.md 5번과 11번에 있다.

점수는 기본 조건으로만 계산한다. 추가 목적과 선택 설문(Q13~Q40)은 넣지 않는다.
계산할 수 없는 항목은 None으로 두고, 남은 항목의 만점을 100점으로 바꿔 비교한다.
"""
from collections import Counter

from django.db.models import Count

from places.models import Attraction, AttractionLike, Destination

from .models import Trip

MAX_SCORES = {'purpose': 35, 'budget': 25, 'season': 20, 'transport': 15, 'hygiene': 5}
SAVED_COUNT = 10          # 저장할 여행지 수. 화면에는 5곳씩 보여 준다.
EXCLUDED_ALERT_LEVEL = 3  # 이 단계(출국권고)부터 추천하지 않는다.
OVER_BUDGET_LIMIT = 1.5   # 예상 경비가 예산의 이 배수를 넘으면 추천하지 않는다.
MIN_ATTRACTIONS = 10      # 관광지가 이보다 적으면 이 수로 나눠 비율을 구한다.
# 국내만 더 모은 TourAPI까지 세면 국내가 유리해지므로 같은 기준으로 모은 것만 센다.
PURPOSE_SOURCE = 'Wikidata'


def rank_destinations(trip, limit=SAVED_COUNT):
    """추천할 여행지를 순위대로 limit곳까지 돌려준다. limit이 None이면 빼지 않은 여행지를 모두 돌려준다.

    한 곳은 {'destination', 'detail', 'total', 'counts'} 모양이다.
    """
    counts = _count_categories()
    best_ratio = max(
        (_ratio(count, trip.purpose) for count in counts.values()), default=0
    )
    likes = Counter(
        AttractionLike.objects.filter(user=trip.user)
        .values_list('attraction__destination_id', flat=True)
    )

    results = []
    for destination in Destination.objects.all():
        if is_excluded(trip, destination):
            continue
        count = counts.get(destination.pk, Counter())
        detail = {
            'purpose': purpose_score(trip, count, best_ratio),
            'budget': budget_score(trip, destination),
            'season': season_score(trip, destination),
            'transport': transport_score(trip),
            'hygiene': hygiene_score(trip, destination),
        }
        results.append({
            'destination': destination,
            'detail': detail,
            'total': total_score(detail),
            'counts': count,
        })

    results.sort(key=lambda result: (
        -round(result['total'], 6),  # 소수 계산의 아주 작은 차이는 동점으로 본다.
        sum(score is None for score in result['detail'].values()),
        -likes[result['destination'].pk],
        -len(result['counts']),
        result['destination'].name,
    ))
    return results[:limit]


def is_excluded(trip, destination):
    """추천에서 뺄 여행지인지 확인한다. 모르는 값 때문에 빼지는 않는다."""
    if (destination.alert_level or 0) >= EXCLUDED_ALERT_LEVEL:
        return True
    cost = expected_cost(trip, destination)
    if cost is None or trip.budget is None:
        return False
    return cost > trip.budget * OVER_BUDGET_LIMIT


def total_score(detail, max_scores=MAX_SCORES):
    """계산한 항목의 만점 합계를 100점으로 바꾼 점수"""
    known = [name for name, score in detail.items() if score is not None]
    if not known:
        return 0
    return (
        100 * sum(detail[name] for name in known)
        / sum(max_scores[name] for name in known)
    )


def purpose_score(trip, count, best_ratio):
    """그 도시의 관광지 중 목적에 맞는 분류의 비율"""
    if trip.purpose == Trip.ANY or not count or not best_ratio:
        return None
    return MAX_SCORES['purpose'] * _ratio(count, trip.purpose) / best_ratio


def budget_score(trip, destination):
    """예산 안이면 만점, 넘을수록 감점"""
    cost = expected_cost(trip, destination)
    if cost is None or trip.budget is None:
        return None
    if cost <= trip.budget:
        return MAX_SCORES['budget']
    limit = trip.budget * OVER_BUDGET_LIMIT
    if cost >= limit:
        return 0
    return MAX_SCORES['budget'] * (limit - cost) / (limit - trip.budget)


def season_score(trip, destination):
    """여행하기 좋은 달이면 만점, 앞뒤 한 달이면 절반"""
    if not destination.best_months:
        return None
    month = trip.start_date.month
    if month in destination.best_months:
        return MAX_SCORES['season']
    before, after = (month - 2) % 12 + 1, month % 12 + 1
    if before in destination.best_months or after in destination.best_months:
        return MAX_SCORES['season'] / 2
    return 0


def transport_score(trip):
    """렌터카를 골랐는데 면허가 없으면 0점"""
    if trip.transport == '렌터카' and not trip.user.has_license:
        return 0
    return MAX_SCORES['transport']


def hygiene_score(trip, destination):
    """회원이 중요하다고 고른 나라 지표(%)의 평균. 중요도가 클수록 많이 반영한다."""
    items = [
        (weight, value) for weight, value in (
            (trip.need_water, destination.water),
            (trip.need_toilet, destination.toilet),
            (trip.need_internet, destination.internet),
        )
        if weight and value is not None
    ]
    if not items:
        return None
    average = sum(w * value for w, value in items) / sum(w for w, _ in items)
    return MAX_SCORES['hygiene'] * average / 100


def expected_cost(trip, destination):
    """일행 모두의 예상 경비. 여행지까지 가는 교통비는 들어 있지 않다."""
    if destination.daily_cost is None:
        return None
    return destination.daily_cost * trip.days * trip.people


def _count_categories():
    """여행지 번호 → 분류별 관광지 수"""
    counts = {}
    rows = (
        Attraction.objects.filter(source=PURPOSE_SOURCE)
        .order_by().values_list('destination_id', 'category').annotate(Count('id'))
    )
    for destination_id, category, number in rows:
        counts.setdefault(destination_id, Counter())[category] = number
    return counts


def _ratio(count, category):
    return count[category] / max(sum(count.values()), MIN_ATTRACTIONS)

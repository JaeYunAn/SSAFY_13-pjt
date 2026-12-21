"""숙소 구간 (API 46, 47). 규칙은 docs/spec.md 6번 "숙소 구간"에 있다.

구간이 없는 여행은 여행 전체가 대표 여행지(Trip.destination)와 고른 숙소(Trip.lodging) 한 구간이다.
구간의 날짜는 여행 시작일부터 박 수를 차례로 더해 정한다. 구간이 바뀌는 날(이동하는 날)은
아침에 앞 구간의 숙소에서 나와 밤에 다음 구간의 숙소에 묵는다.
"""
import copy
import re
from datetime import timedelta

from django.db import transaction

from places.nearby import schedule_destination_ids

from .models import TripStay

MAX_STAYS = 10


def stays_of(trip):
    """여행의 숙소 구간을 순서대로 돌려준다. 구간마다 check_in, check_out(날짜)을 붙인다."""
    if 'stays' in getattr(trip, '_prefetched_objects_cache', {}):
        rows = list(trip.stays.all())
    else:
        rows = list(trip.stays.select_related('destination', 'lodging'))
    if not rows:
        rows = [TripStay(
            trip=trip, order=0, destination=trip.destination, lodging=trip.lodging,
            nights=max(trip.days - 1, 0),
        )]
    day = trip.start_date
    for row in rows:
        row.check_in, row.check_out = day, day + timedelta(days=row.nights)
        day = row.check_out
    return rows


def day_stays(stays, day):
    """그날 아침에 머문 구간과 그날 밤에 묵는 구간. 첫날 아침과 마지막 날 밤은 같은 구간으로 본다."""
    night = next((stay for stay in stays if stay.check_in <= day < stay.check_out), stays[-1])
    morning = next((stay for stay in stays if stay.check_in < day <= stay.check_out), night)
    return morning, night


def is_moving(morning, night):
    return morning is not night


def where(stay):
    """구간 숙소의 위치. 숙소를 고르지 않았으면 None"""
    lodging = stay.lodging
    return (lodging.latitude, lodging.longitude) if lodging else None


def center(stay):
    """구간 숙소의 위치. 숙소를 고르지 않았으면 도시 중심"""
    return where(stay) or (stay.destination.latitude, stay.destination.longitude)


def stay_trip(trip, stay):
    """숙소 추천에 쓸 여행. 여행지, 숙소, 날짜만 그 구간으로 바꾼 복사본이다. 저장하지 않는다."""
    found = copy.copy(trip)
    found.destination = stay.destination
    found.lodging = stay.lodging
    found.start_date, found.end_date = stay.check_in, stay.check_out
    return found


def cities(stays):
    """구간의 여행지를 처음 나온 순서대로, 겹치지 않게"""
    found = []
    for stay in stays:
        if stay.destination_id and stay.destination not in found:
            found.append(stay.destination)
    return found


def trip_destination_ids(trip, stays=None):
    """일정에 넣을 수 있는 관광지의 여행지 번호: 구간의 도시와 그 근교"""
    ids = set()
    for destination in cities(stays if stays is not None else stays_of(trip)):
        ids |= schedule_destination_ids(destination)
    return ids


def _name_key(name):
    """숙소 이름을 비교할 때는 띄어쓰기와 기호, 대소문자를 보지 않는다."""
    return re.sub(r'[\W_]+', '', name).casefold()


def own_lodging(trip, destination):
    """회원이 따로 정한 숙소(Q18)와 이름이 같은 그 도시의 숙소. 없으면 None

    적은 이름과 주소는 밖으로 보내지 않고, 수집해 둔 숙소와 이름만 비교한다.
    """
    name = _name_key((trip.preferences.get('lodging_anchor') or {}).get('name', ''))
    if not (destination and name) or trip.preferences.get('lodging_status') != '정했어요':
        return None
    return next((row for row in destination.lodgings.all() if _name_key(row.name) == name), None)


def end_stays(trip, rows):
    """구간을 지우고 한 구간으로 돌아간다. 대표 여행지 구간에서 고른 숙소는 남긴다."""
    kept = next((row.lodging for row in rows if row.destination_id == trip.destination_id), None)
    trip.stays.all().delete()
    if trip.lodging_id is None and kept:
        trip.lodging = kept
        trip.save(update_fields=['lodging'])


@transaction.atomic
def save_stays(trip, entries):
    """API 47. 구간을 통째로 바꾼다. 같은 자리에 같은 도시가 오면 그 구간(과 숙소 추천)을 그대로 쓴다.

    처음 구간을 만들 때 이미 고른 숙소는 그 도시의 첫 구간으로 옮긴다.
    """
    old = list(trip.stays.select_related('lodging'))
    if not entries:
        if old:
            end_stays(trip, old)
        return
    kept = {
        index: old[index] for index, entry in enumerate(entries)
        if index < len(old) and old[index].destination_id == entry['destination'].pk
    }
    trip.stays.exclude(pk__in=[row.pk for row in kept.values()]).delete()
    carried = trip.lodging
    for index, entry in enumerate(entries):
        row = kept.get(index) or TripStay(trip=trip, order=index, destination=entry['destination'])
        row.nights = entry['nights']
        if 'lodging' in entry:
            row.lodging = entry['lodging']
        elif row.pk is None and carried and carried.destination_id == row.destination_id:
            row.lodging, carried = carried, None
        row.save()
    if trip.lodging_id:
        trip.lodging = None
        trip.save(update_fields=['lodging'])


def fit_stays(trip):
    """여행 기간이 바뀌면 마지막 구간의 박 수를 맞춘다. 0박이 된 구간은 지우고,
    구간이 하나만 남으면 구간을 모두 지운다."""
    rows = list(trip.stays.all())
    if not rows:
        return
    extra = trip.days - 1 - sum(row.nights for row in rows)
    while extra < 0 and rows:
        last = rows[-1]
        cut = min(last.nights, -extra)
        last.nights -= cut
        extra += cut
        if last.nights:
            last.save(update_fields=['nights'])
        else:
            last.delete()
            rows.pop()
    if extra > 0:
        rows[-1].nights += extra
        rows[-1].save(update_fields=['nights'])
    if len(rows) < 2:
        end_stays(trip, rows)

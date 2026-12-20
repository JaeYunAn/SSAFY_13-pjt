"""AI 일정 작성 (API 24). 규칙은 docs/spec.md 6번에 있다.

AI는 날짜마다 갈 곳의 순서와 머무는 시간만 고른다. 시각은 코드가 이동 시간을 더해 정하므로
시간이 겹치거나 이동할 틈이 없는 일정은 만들어지지 않는다.
"""
import math
import re
from datetime import date, datetime, time, timedelta

from places.collectors.common import distance_km
from places.models import Attraction
from places.nearby import nearby_destinations

from . import ai
from .models import ScheduleItem
from .preferences import ANY
from .reasons import fill_prompt
from .routes import DETOUR, estimate_minutes, walk_limit

# 하루에 다니는 시간과 관광지 수. 설문의 "여유"(Q38)를 따른다.
DAY_HOURS = {'여유롭게': (time(10), time(19)), '보통': (time(9, 30), time(20)),
             '알차게': (time(9), time(21))}
PLACES_PER_DAY = {'여유롭게': 3, '보통': 4, '알차게': 5}
DEFAULT_PACE = '보통'
MEAL_START = {'점심': time(11, 30), '저녁': time(17, 30)}  # 이보다 일찍 먹지 않는다.
LUNCH_UNTIL = time(15)  # 이 시각 전에 가는 맛집은 점심이다.
MEAL_DUE = {'점심': time(12, 30), '저녁': time(18, 30)}  # 이때가 지나면 남은 식사를 먼저 넣는다.
STAY_MINUTES = (30, 180)
DEFAULT_STAY = 60
CANDIDATE_COUNT = 30  # AI에게 보여 줄 장소 수. 여행이 길면 하루 관광지 수에 맞춰 늘린다.
MAX_CANDIDATES = 60   # 장소 수의 상한
MEAL_COUNT = 8        # 그중 맛집 수
DAY_TRIP = '넣기'     # 설문 Q41에서 근교 당일치기를 넣겠다고 답한 값
AI_TIMEOUT_SECONDS = 90  # 긴 여행은 AI의 답이 길어서 기본(40초)보다 오래 기다린다.
STEP_MINUTES = 10     # 시작 시각을 10분 단위로 맞춘다.
# 먼 곳(근교 당일치기)은 도시 안 속도로 보면 너무 오래 걸린다. 고속버스·기차(렌터카는 고속도로)로
# 가는 시간과 비교해 짧은 쪽을 쓴다. (시속 km, 터미널이나 큰길까지 가고 기다리는 분)
INTERCITY = {'transit': (60, 40), 'taxi': (70, 25)}
WEEKDAYS = '월화수목금토일'
CLOCK = r'([01]\d|2[0-3]):([0-5]\d)'
# "09:00~18:00", "- 09:00~18:00 (입장 마감 17:00)"처럼 시간만 적힌 줄
HOURS_LINE = re.compile(rf'(?:-\s*)?{CLOCK}\s*[~–-]\s*{CLOCK}(?:\s*\(.*\))?')

_TASK = '아래 [장소 목록]에서만 골라 날짜마다 갈 곳의 순서와 머무는 시간을 정하세요.'
_RULES = '''지킬 것
- 장소는 목록의 번호로만 쓰고, 한 곳은 한 번만 넣으세요.
- [꼭 갈 곳]은 모두 넣으세요.
- 하루에 관광지는 %s곳쯤 넣고, 가까운 곳끼리 같은 날에 묶으세요. 하루는 숙소에서 출발해 숙소로 돌아옵니다.
- 날마다 점심과 저녁을 넣고, 점심은 12시 무렵, 저녁은 18시 무렵이 되도록 순서를 정하세요. 근처에 목록의 맛집이 있으면 그 번호를 쓰고, 없으면 {"meal": "점심"}이나 {"meal": "저녁"}으로 쓰세요.
- 쉬는 날이 적힌 곳은 그 요일에 넣지 마세요.
- 고정 일정의 시간에는 다른 곳을 넣지 마세요.
- 머무는 시간은 30~180분입니다.
'''
_ANSWER = '''- 결과는 아래 모양의 JSON으로만 쓰세요.
{"days": [{"date": "YYYY-MM-DD", "items": [{"attraction": 번호, "minutes": 90}, {"meal": "점심", "minutes": 60}]}]}

[여행 조건]
%s

[날짜]
%s

[꼭 갈 곳]
%s

[장소 목록]
%s
'''
PROMPT = f'당신은 여행 일정 설계자입니다. {_TASK}\n\n{_RULES}{_ANSWER}'
# 장소 목록에 근교 장소가 있을 때만 [지킬 것]에 더한다.
_NEARBY_RULES = '''- "근교"가 적힌 장소는 가까운 도시로 가는 당일치기 후보입니다. 여행이 3일 이상이면 근교 당일치기를 하루쯤 넣고, 근교가 아닌 장소만으로 날짜를 채우기 어려우면 근교에 가는 날을 늘리세요.
- 근교에 가는 날에는 한 근교 도시의 장소만 넣고, 식사는 {"meal": "점심"}이나 {"meal": "저녁"}으로 쓰세요.
'''

# 남은 일정 재설계(API 25). [날짜]에는 남은 시간만 적는다.
RESCHEDULE_PROMPT = (
    '당신은 여행 일정 설계자입니다. 여행 중에 계획이 바뀌어 [날짜]에 적힌 남은 시간만 다시 짭니다. '
    f'{_TASK}\n\n[바뀐 이유]\n%s\n\n{_RULES}'
    '- 이미 다녀온 곳과 고정 일정의 장소는 목록에 없습니다.\n'
    '- [원래 계획]에 있던 장소는 바뀐 이유에 맞으면 되도록 남기세요.\n'
    f'{_ANSWER}\n[원래 계획]\n%s\n'
)
# 회원은 이유를 목록에서 고른다. AI에는 고른 이유와 이 안내만 보내고 회원이 쓴 글은 보내지 않는다.
REASONS = {
    '비가 옴': '비가 와서 바깥 활동이 어렵습니다. 실내에서 즐길 수 있는 곳 위주로 고르고, 자연 분류는 되도록 넣지 마세요.',
    '너무 덥거나 추움': '날씨가 너무 덥거나 추워서 바깥 활동이 어렵습니다. 실내에서 즐길 수 있는 곳 위주로 고르고, 자연 분류는 되도록 넣지 마세요.',
    '피곤함': '여행자가 지쳤습니다. 관광지 수를 줄이고 머무는 시간을 넉넉히 주세요.',
    '일정이 늦어짐': '예정보다 늦어졌습니다. 남은 시간 안에 갈 수 있는 곳만 넣으세요.',
    '기타': '계획이 바뀌었습니다. 남은 시간에 맞게 다시 짜세요.',
}
INDOOR_REASONS = {'비가 옴', '너무 덥거나 추움'}  # 자연 분류를 후보의 뒤로 미룬다.
TIRED_REASON = '피곤함'  # 하루 관광지 수를 1곳 줄인다(2곳까지).


class NoTimeLeft(Exception):
    """기준 시각 뒤로 다닐 시간이 남지 않았을 때"""


def make_schedule(trip, must_visit=(), keep_fixed=True):
    """AI에게 물어 저장할 일정을 만든다. 아직 저장하지 않는다."""
    fixed = list(trip.schedules.filter(is_fixed=True).select_related('attraction')) if keep_fixed else []
    must = {*trip.wanted_attractions.values_list('pk', flat=True), *must_visit}
    candidates = pick_candidates(trip, must)
    answer = ai.ask(fill_prompt(
        _with_nearby_rules(PROMPT, trip, candidates),
        PLACES_PER_DAY[_pace(trip)],
        _describe_trip(trip),
        _describe_days(trip, fixed),
        sorted(pk for pk in must if pk in {place.pk for place in candidates}),
        [_describe_place(trip, place) for place in candidates],
    ), timeout=AI_TIMEOUT_SECONDS)
    return build_items(trip, read_plan(answer, trip, candidates), fixed)


def split_at(items, begin):
    """일정을 그대로 둘 것(시작한 일정과 고정 일정)과 다시 짤 것으로 나눈다."""
    kept, remaining = [], []
    for item in items:
        started = datetime.combine(item.date, item.start_time) < begin
        (kept if item.is_fixed or started else remaining).append(item)
    return kept, remaining


def make_reschedule(trip, begin, reason, kept, remaining):
    """API 25. kept는 두고 begin 뒤의 남은 시간만 AI가 다시 짠다. 아직 저장하지 않는다."""
    days = _describe_days(trip, kept, begin)
    if not days:
        raise NoTimeLeft
    visited = {item.attraction_id for item in kept if item.attraction_id}
    planned = [item.attraction_id for item in remaining if item.attraction_id]
    must = set(trip.wanted_attractions.values_list('pk', flat=True)) - visited
    candidates = pick_candidates(
        trip, must, skip=visited, keep=set(planned), indoor=reason in INDOOR_REASONS
    )
    found = {place.pk for place in candidates}
    per_day = PLACES_PER_DAY[_pace(trip)]
    if reason == TIRED_REASON:
        per_day = max(2, per_day - 1)
    answer = ai.ask(fill_prompt(
        _with_nearby_rules(RESCHEDULE_PROMPT, trip, candidates),
        {'이유': reason, '안내': REASONS[reason]},
        per_day,
        _describe_trip(trip),
        days,
        sorted(must & found),
        [_describe_place(trip, place) for place in candidates],
        [pk for pk in dict.fromkeys(planned) if pk in found],
    ), timeout=AI_TIMEOUT_SECONDS)
    return build_items(trip, read_plan(answer, trip, candidates), kept, begin)


def pick_candidates(trip, must, skip=frozenset(), keep=frozenset(), indoor=False):
    """꼭 갈 곳, 원래 계획에 있던 곳(keep), 목적에 맞는 곳, 숙소에서 가까운 곳 순으로 고른다.

    skip(이미 다녀왔거나 고정한 곳)은 빼고, indoor면 자연 분류를 뒤로 미룬다.
    """
    purposes = {trip.purpose, *trip.preferences.get('extra_purposes', [])} - {ANY}
    origin = _home(trip) or (trip.destination.latitude, trip.destination.longitude)

    def order(place):
        return (
            place.pk not in must,
            indoor and place.category == '자연',
            place.pk not in keep,
            place.category not in purposes,
            distance_km(*origin, place.latitude, place.longitude),
        )

    places = sorted(
        Attraction.objects.filter(destination=trip.destination).exclude(pk__in=skip), key=order
    )
    limit = candidate_limit(trip)
    meals = [place for place in places if place.category == '맛집'][:MEAL_COUNT]
    others = [place for place in places if place.category != '맛집' or place.pk in must]
    picked = others[:limit - len(meals)]
    picked += [place for place in meals if place not in picked]
    if trip.preferences.get('day_trip') != DAY_TRIP:
        return picked

    # 근교 당일치기(Q41): 남은 자리를 채우되, 적어도 이틀치는 보여 준다. 근교의 식사는 위치 없이 넣는다.
    room = max(limit - len(picked), PLACES_PER_DAY[_pace(trip)] * 2)
    room = min(room, MAX_CANDIDATES - len(picked))
    cities = [other.pk for _, other in nearby_destinations(trip.destination)]
    nearby = sorted(
        Attraction.objects.filter(destination__in=cities)
        .exclude(category='맛집').exclude(pk__in=skip).select_related('destination'),
        key=order,
    )
    return picked + nearby[:max(room, 0)]


def candidate_limit(trip):
    """AI에게 보여 줄 장소 수. 기본 30곳이고, 여행이 길면 날짜 × 하루 관광지 수 + 맛집 수까지 늘린다."""
    days = (trip.end_date - trip.start_date).days + 1
    need = days * PLACES_PER_DAY[_pace(trip)] + MEAL_COUNT
    return min(MAX_CANDIDATES, max(CANDIDATE_COUNT, need))


def _with_nearby_rules(prompt, trip, candidates):
    if any(place.destination_id != trip.destination_id for place in candidates):
        return prompt.replace(_RULES, _RULES + _NEARBY_RULES, 1)
    return prompt


def read_plan(answer, trip, candidates):
    """AI의 답에서 쓸 수 있는 것만 남긴다. {날짜: [(장소 또는 "점심"·"저녁", 분)]}"""
    days = answer.get('days') if isinstance(answer, dict) else None
    if not isinstance(days, list):
        raise ai.AiError('AI 응답에 일정이 없습니다.')
    places = {place.pk: place for place in candidates}
    used = set()
    plan = {}
    for day in days:
        if not isinstance(day, dict):
            continue
        try:
            day_date = date.fromisoformat(str(day.get('date')))
        except ValueError:
            continue
        if not trip.start_date <= day_date <= trip.end_date:
            continue
        entries = plan.setdefault(day_date, [])
        items = day.get('items')
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            minutes = _stay(item.get('minutes'))
            pk = item.get('attraction')
            # 목록에 없는 장소와 두 번째로 나온 장소는 버린다.
            if type(pk) is int and pk in places and pk not in used:
                used.add(pk)
                entries.append((places[pk], minutes))
            elif item.get('meal') in MEAL_START:
                entries.append((item['meal'], minutes))
    if not used:
        raise ai.AiError('AI가 고른 장소가 없습니다.')
    return plan


def build_items(trip, plan, fixed, begin=None):
    """날짜마다 숙소에서 출발해 이동 시간을 더하며 시각을 정한다.

    begin이 있으면(남은 일정 재설계) 그 시각 뒤만 짠다. 그날은 마지막으로 간 곳에서 출발한다.
    fixed(그대로 둘 일정)에 있는 식사는 다시 넣지 않는다.
    """
    opening, closing = DAY_HOURS[_pace(trip)]
    limit = trip.preferences.get('daily_travel_limit_minutes')
    items = []
    for offset in range(trip.days):
        day = trip.start_date + timedelta(days=offset)
        if begin and day < begin.date():
            continue
        today = [item for item in fixed if item.date == day]
        cursor = datetime.combine(day, opening)
        close = datetime.combine(day, closing)
        here = _home(trip)
        if begin and day == begin.date():
            cursor = max(cursor, _round_up(begin))
            here = _last_place(today, begin) or here
        busy = sorted(
            (datetime.combine(day, item.start_time), datetime.combine(day, item.end_time),
             _where(item.attraction))
            for item in today
        )
        travelled = 0
        meals = {meal for item in today if (meal := _meal_taken(item))}
        queue = list(plan.get(day, []))
        while queue:
            place, minutes = _next_entry(queue, cursor, meals)
            meal = place if isinstance(place, str) else _meal_of(place, cursor, meals)
            if meal in meals:
                continue  # 점심과 저녁은 하루에 한 번씩만 넣는다.
            if isinstance(place, str):
                target, title = here, f'{place} 식사'
            else:
                if closed_on(place.open_hours, day):
                    continue
                target, title = _where(place), place.name[:100]
            earliest = datetime.combine(day, MEAL_START[meal]) if meal else cursor
            hours = None if isinstance(place, str) else open_range(place.open_hours)
            if hours:
                earliest = max(earliest, datetime.combine(day, hours[0]))
            travel = travel_minutes(trip, here, target)
            if limit and travelled + travel > limit:
                continue
            start = _round_up(max(cursor + timedelta(minutes=travel), earliest))
            # 고정 일정과 겹치면 그 뒤로 미룬다.
            for busy_start, busy_end, busy_place in busy:
                end = start + timedelta(minutes=minutes)
                if start < busy_end and end > busy_start:
                    after = travel_minutes(trip, busy_place or here, target)
                    start = _round_up(busy_end + timedelta(minutes=after))
            end = start + timedelta(minutes=minutes)
            if end > close:
                break
            if hours and end > datetime.combine(day, hours[1]):
                continue  # 문 닫기 전에 나올 수 없는 곳은 뺀다.
            items.append(ScheduleItem(
                trip=trip, attraction=None if isinstance(place, str) else place,
                title=title, date=day, start_time=start.time(), end_time=end.time(),
            ))
            if meal:
                meals.add(meal)
            cursor, here = end, target
            travelled += travel
    return items


def _next_entry(queue, cursor, meals):
    """식사 시간이 지났는데 뒤에 식사가 남아 있으면 그것을 먼저 꺼낸다."""
    for meal, due in MEAL_DUE.items():
        if meal in meals or cursor.time() < due:
            continue
        for index, (place, _) in enumerate(queue):
            if place == meal or (not isinstance(place, str) and place.category == '맛집'):
                return queue.pop(index)
    return queue.pop(0)


def _meal_taken(item):
    """이미 있는 일정이 식사면 점심인지 저녁인지. 아니면 None"""
    for meal in MEAL_START:
        if item.title == f'{meal} 식사':
            return meal
    if item.attraction_id and item.attraction.category == '맛집':
        return '점심' if item.start_time < LUNCH_UNTIL else '저녁'
    return None


def _last_place(today, begin):
    """begin 전에 시작한 일정 가운데 마지막으로 간 관광지의 위치. 모르면 None"""
    started = [
        item for item in today
        if item.attraction_id and datetime.combine(item.date, item.start_time) < begin
    ]
    if not started:
        return None
    return _where(max(started, key=lambda item: (item.end_time, item.start_time)).attraction)


def _meal_of(place, cursor, meals):
    """맛집이면 점심인지 저녁인지 정한다. 맛집이 아니면 None"""
    if place.category != '맛집':
        return None
    if cursor.time() < LUNCH_UNTIL and '점심' not in meals:
        return '점심'
    return '저녁'


def travel_minutes(trip, start, goal):
    """일정 사이에 비워 둘 이동 시간(추정). 정확한 시간은 이동 방법 API로 본다."""
    if not start or not goal:
        return 0
    km = distance_km(*start, *goal)
    walk = estimate_minutes('walk', km)
    if walk <= walk_limit(trip.preferences):
        return walk
    mode = 'taxi' if trip.transport == '렌터카' else 'transit'
    speed, extra = INTERCITY[mode]
    return min(estimate_minutes(mode, km), math.ceil(km * DETOUR / speed * 60 + extra))


def closed_on(open_hours, day):
    """영업시간 글에 그 요일이 정기 휴무로 적혀 있는지"""
    weekday = WEEKDAYS[day.weekday()]
    pattern = rf'쉬는 날:\s*(?:매주\s*)?(?:[월화수목금토일]요일,\s*)*{weekday}요일.*'
    return any(re.fullmatch(pattern, line.strip()) for line in open_hours.splitlines())


def open_range(open_hours):
    """영업시간 글에 시간이 한 가지만 적혀 있으면 (여는 시각, 닫는 시각)"""
    ranges = {
        match.groups() for line in open_hours.splitlines()
        if (match := HOURS_LINE.fullmatch(line.strip()))
    }
    if len(ranges) != 1:
        return None  # 계절·요일마다 다르면 정하지 않는다.
    first_hour, first_minute, last_hour, last_minute = map(int, ranges.pop())
    opening, closing = time(first_hour, first_minute), time(last_hour, last_minute)
    return (opening, closing) if opening < closing else None


def _describe_trip(trip):
    """AI에 보낼 여행 조건. 회원 정보, 숙소 이름과 주소, 일정 제목은 넣지 않는다."""
    answers = trip.preferences
    wanted = {
        '여유': _pace(trip),
        '식사': answers.get('meal_preferences'),
        '혼잡': answers.get('crowd_preference'),
        '접근성': answers.get('accessibility'),
        '한 번에 걷는 시간(분)': answers.get('walk_limit_minutes'),
        '하루 이동 시간 상한(분)': answers.get('daily_travel_limit_minutes'),
    }
    return {
        '여행지': trip.destination.name,
        '대표 목적': trip.purpose,
        '추가 목적': answers.get('extra_purposes', []),
        '인원': f'{trip.people}명',
        '교통': trip.transport,
        **{key: value for key, value in wanted.items() if value not in (None, [], ANY)},
    }


def _describe_days(trip, fixed, begin=None):
    """AI에 보낼 날짜. begin이 있으면 그 뒤의 남은 시간만 적고, 시간이 없는 날은 뺀다."""
    opening, closing = DAY_HOURS[_pace(trip)]
    days = []
    for offset in range(trip.days):
        day = trip.start_date + timedelta(days=offset)
        start = datetime.combine(day, opening)
        if begin:
            start = max(start, _round_up(begin))
            if start >= datetime.combine(day, closing):
                continue  # 지난 날이거나 오늘 다닐 시간이 끝났다.
        days.append({
            'date': day.isoformat(),
            '요일': WEEKDAYS[day.weekday()],
            '다니는 시간': f'{start:%H:%M}~{closing:%H:%M}',
            '고정 일정': [
                f'{item.start_time:%H:%M}~{item.end_time:%H:%M}'
                for item in fixed
                if item.date == day
                and (not begin or datetime.combine(day, item.end_time) > start)
            ],
        })
    return days


def _describe_place(trip, place):
    home = _home(trip)
    found = {'번호': place.pk, '이름': place.name, '분류': place.category,
             '위도': round(place.latitude, 4), '경도': round(place.longitude, 4)}
    if place.destination_id != trip.destination_id:
        found['근교'] = place.destination.name
    if home:
        found['숙소에서 거리(km)'] = round(distance_km(*home, *_where(place)), 1)
    rest = [line.strip() for line in place.open_hours.splitlines() if '쉬는 날' in line]
    if rest:
        found['쉬는 날'] = rest
    return found


def _pace(trip):
    pace = trip.preferences.get('pace')
    return pace if pace in DAY_HOURS else DEFAULT_PACE


def _home(trip):
    lodging = trip.lodging
    return (lodging.latitude, lodging.longitude) if lodging else None


def _where(place):
    return (place.latitude, place.longitude) if place else None


def _stay(minutes):
    if type(minutes) is not int:
        return DEFAULT_STAY
    return min(max(minutes, STAY_MINUTES[0]), STAY_MINUTES[1])


def _round_up(moment):
    extra = -(moment.minute % STEP_MINUTES) % STEP_MINUTES
    return moment.replace(second=0, microsecond=0) + timedelta(minutes=extra)

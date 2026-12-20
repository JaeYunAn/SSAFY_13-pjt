"""숙소를 모아 places/fixtures/lodgings.json에 저장한다.

- 국내: 한국관광공사 TourAPI (Key 필요)
- 해외 숙소와 주변 시설: OpenStreetMap의 Overpass API (Key 필요 없음).
  데이터는 ODbL이라 화면에 "© OpenStreetMap contributors"를 표시한다.

자료에 적혀 있는 값만 저장한다. 모르는 값은 비워 두고 화면에 "확인 필요"로 보여 준다.
"""
import json
import re
import time
import urllib.parse
from pathlib import Path

from places.models import Lodging

from .common import (
    APP_DIR, CollectError, PlaceBook, distance_km, fetch_json, get_public_data_key,
    pick_evenly, plain_name,
)
from .public_data import TOUR_SOURCE, load_city, load_tour, plain_text, to_number

FIXTURE_PATH = APP_DIR / 'fixtures' / 'lodgings.json'
PER_CITY = 15       # 도시마다 모을 숙소 수
NEAR_SPOTS = 5      # 이 수만큼 가까운 관광지까지의 평균 거리로 위치를 비교한다.

HOTEL, RESORT, HOSTEL, PENSION, APARTMENT = Lodging.KINDS
RESORT_WORDS = r'리조트|\bresort\b'

# TourAPI 분류 코드의 앞부분 → 숙소 종류. 모텔과 캠핑장은 모으지 않는다.
TOUR_KINDS = {
    'AC01': HOTEL,
    'AC0201': RESORT,     # 콘도
    'AC0202': APARTMENT,  # 레지던스
    'AC0301': PENSION, 'AC0302': PENSION, 'AC0303': PENSION,  # 펜션, 한옥, 농어촌민박
    'AC0304': HOSTEL,     # 홈스테이
    'AC06': HOSTEL,       # 유스호스텔, 게스트하우스
}
MIN_PRICE = 10000   # 이보다 싸면 잘못 적은 요금으로 본다.
# TourAPI의 부대시설 글에서 찾을 낱말
TOUR_FACILITY_WORDS = {
    'wifi': r'무료 ?(와이파이|wi-?fi|무선 ?인터넷)',
    'breakfast': r'조식',
    'pool': r'수영장|(인피니티|온수|야외|실내|루프탑) ?풀',
    'gym': r'휘트니스|피트니스|헬스장|헬스클럽|체력단련',
    'laundry': r'세탁|빨래방|런드리',
    'elevator': r'엘리베이터|승강기',
    'kitchen': r'공용 ?주방|공동 ?취사',
    'luggage_storage': r'(짐|수하물|물품) ?보관',
}

OSM_SOURCE = 'OpenStreetMap'
# 어느 프로젝트나 쓸 수 있다고 밝힌 서버. overpass-api.de는 OpenStreetMap을 고치는
# 작업에 쓰라고 만든 서버라서 많이 부르지 않는다.
OSM_URL = 'https://overpass.private.coffee/api/interpreter'
OSM_WAIT_SECONDS = 4
# 서버가 붐비면 502나 504를 준다. 이만큼씩 기다렸다가 다시 묻는다.
OSM_RETRY_SECONDS = (20, 40, 80)
OSM_KINDS = {
    'hotel': HOTEL, 'hostel': HOSTEL, 'guest_house': HOSTEL,
    'apartment': APARTMENT, 'chalet': PENSION,
}
# 이 가운데 하나도 적혀 있지 않으면 기숙사나 상가를 잘못 적은 곳이 많아 모으지 않는다.
OSM_DETAIL_TAGS = (
    'website', 'contact:website', 'url', 'phone', 'contact:phone', 'email',
    'contact:email', 'addr:street', 'addr:full', 'addr:housenumber', 'brand',
    'stars', 'internet_access', 'rooms',
)
# 모은 결과를 보고 뺀 곳
OSM_EXCLUDED_IDS = {
    'node/4471082091': 'universal kigyo: 숙소가 아니라 회사',
}
CENTER_METERS = 8000  # 도시 중심에서 찾을 반경
SPOT_METERS = 1500    # 관광지마다 찾을 반경. 관광지가 도심에서 먼 여행지가 있다.
# 시설 → 그 시설을 적는 OpenStreetMap 태그
OSM_FACILITY_TAGS = {
    'breakfast': ('breakfast',),
    'pool': ('swimming_pool',),
    'gym': ('gym', 'fitness_centre'),
    'parking': ('parking',),
    'laundry': ('laundry_service', 'laundry', 'washing_machine'),
    'climate_control': ('air_conditioning',),
    'elevator': ('elevator', 'lift'),
    'kitchen': ('kitchen',),
    'luggage_storage': ('luggage_storage',),
}

# 주변 시설 → 그 시설을 적는 OpenStreetMap 태그와 값
NEARBY_TAGS = {
    'transit': {
        'railway': ('station', 'halt', 'tram_stop', 'subway_entrance'),
        'highway': ('bus_stop',),
    },
    'restaurants': {'amenity': ('restaurant', 'fast_food', 'food_court')},
    'shops': {'shop': ('convenience', 'supermarket')},
    'medical': {'amenity': ('hospital', 'clinic', 'doctors', 'pharmacy')},
}
# 응답을 작게 하려고 좁은 범위부터 찾고, 못 찾은 것만 넓혀서 다시 찾는다.
NEARBY_METERS = (400, 3000)
NEARBY_CITIES = 3  # 한 번에 물어볼 도시 수


class LodgingBook:
    """fixture 파일의 숙소 모음. 이미 있는 숙소의 번호(pk)는 바꾸지 않는다.

    places에 PlaceBook(only=[...])을 주면 그 여행지의 숙소만 모은다.
    """

    def __init__(self, path=FIXTURE_PATH, places=None):
        self.path = Path(path)
        self.places = places or PlaceBook()
        self.rows = []
        if self.path.exists():
            self.rows = json.loads(self.path.read_text(encoding='utf-8'))

    def cities(self, domestic):
        return [
            city for city in self.places.targets()
            if (city['fields']['country_code'] == 'KR') == domestic
        ]

    def spots(self, city):
        """도시에 있는 관광지의 좌표"""
        return [
            (row['fields']['latitude'], row['fields']['longitude'])
            for row in self.places.attractions
            if row['fields']['destination'] == city['pk']
        ]

    def of(self, city):
        """도시에 있는 숙소"""
        return [
            row['fields'] for row in self.rows
            if row['fields']['destination'] == city['pk']
        ]

    def add(self, city, fields):
        """숙소를 추가한다. 이미 있거나 빠진 값이 있으면 False"""
        if not fields['name'] or None in (fields['latitude'], fields['longitude']):
            return False
        for row in self.rows:
            saved = row['fields']
            if (saved['source'], saved['source_id']) == (
                fields['source'], fields['source_id']
            ):
                return False
            if saved['destination'] == city['pk'] and (
                plain_name(saved['name']) == plain_name(fields['name'])
            ):
                return False
        self.rows.append({
            'model': 'places.lodging',
            'pk': max((row['pk'] for row in self.rows), default=0) + 1,
            'fields': {'destination': city['pk'], **fields},
        })
        return True

    def save(self):
        text = json.dumps(self.rows, ensure_ascii=False, indent=2)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(text + '\n', encoding='utf-8', newline='\n')


def collect_korea(book, log):
    """국내 숙소를 넣고, 시설과 요금이 비어 있는 숙소를 채운다."""
    key = get_public_data_key()
    blocked = set()
    cities = book.cities(domestic=True)
    for index, city in enumerate(cities, 1):
        name = city['fields']['name']
        found = []
        if len(book.of(city)) < PER_CITY:
            rows = load_city(key, name, contentTypeId=32)
            found = [fields for fields in map(_from_tour, rows) if fields]
        added = _add_best(book, city, found)
        _fill_tour_details(key, book.of(city), blocked, log)
        book.save()
        log(f'[{index}/{len(cities)}] {name}: {len(found)}곳에서 {added}곳 추가')


def collect_world(book, log):
    """해외 숙소를 넣는다."""
    failed = []
    cities = book.cities(domestic=False)
    for index, city in enumerate(cities, 1):
        name = city['fields']['name']
        if len(book.of(city)) >= PER_CITY:
            continue
        try:
            elements = _ask_osm(_lodging_query(city, book.spots(city)))
        except CollectError as error:
            failed.append(name)
            log(f'[{index}/{len(cities)}] {name}: {error}')
            continue
        found = [fields for fields in map(_from_osm, elements) if fields]
        added = _add_best(book, city, found)
        book.save()
        log(f'[{index}/{len(cities)}] {name}: {len(found)}곳에서 {added}곳 추가')
    _report_failed(failed, log)


def collect_nearby(book, log):
    """숙소마다 가까운 정류장, 식당, 상점, 병원·약국까지의 거리를 채운다."""
    failed = []
    cities = [
        city for city in book.cities(domestic=True) + book.cities(domestic=False)
        if any(not fields['nearby'] for fields in book.of(city))
    ]
    for start in range(0, len(cities), NEARBY_CITIES):
        batch = cities[start:start + NEARBY_CITIES]
        names = [city['fields']['name'] for city in batch]
        progress = f'[{start + len(batch)}/{len(cities)}] {", ".join(names)}'
        try:
            _fill_nearby([book.of(city) for city in batch])
        except CollectError as error:
            failed += names
            log(f'{progress}: {error}')
            continue
        book.save()
        log(f'{progress}: 주변 시설까지의 거리를 넣음')
    _report_failed(failed, log)


def _report_failed(names, log):
    if names:
        log(f'받지 못한 여행지: {", ".join(names)}\n다시 실행하면 이어서 모읍니다.')


def _add_best(book, city, found):
    """종류와 등급이 고르게, 관광지와 가깝고 자료가 많은 숙소부터 넣는다."""
    spots = book.spots(city)

    def order(fields):
        # 자료 하나를 거리 1km와 같은 가치로 본다. 사진은 화면에 바로 보여 더 친다.
        known = len(fields['facilities']) + bool(fields['grade'])
        known += 3 * bool(fields['image_url'])
        return _spot_km(fields, spots) - known, fields['name']

    items = [
        {'category': (fields['kind'], _grade_group(fields['grade'])), 'fields': fields}
        for fields in sorted(found, key=order)
    ]
    need = PER_CITY - len(book.of(city))
    added = 0
    for item in pick_evenly(items, len(items)):
        if added >= need:
            break
        added += book.add(city, item['fields'])
    return added


def _spot_km(fields, spots):
    """가까운 관광지까지의 평균 직선거리"""
    distances = sorted(
        distance_km(fields['latitude'], fields['longitude'], *spot) for spot in spots
    )[:NEAR_SPOTS]
    return sum(distances) / len(distances) if distances else 0


def _grade_group(grade):
    """설문 Q26의 실속형(1~2성), 표준형(3성), 고급형(4~5성)"""
    if grade is None:
        return None
    return 'low' if grade <= 2 else 'middle' if grade == 3 else 'high'


def _kind_by_name(kind, name):
    is_resort = re.search(RESORT_WORDS, name.lower())
    return RESORT if kind == HOTEL and is_resort else kind


# 국내: TourAPI

def _from_tour(row):
    """TourAPI의 한 줄을 숙소로 바꾼다. 모으지 않는 종류면 None"""
    code = row.get('lclsSystm3') or ''
    kind = next((code[:n] for n in (6, 4) if code[:n] in TOUR_KINDS), None)
    latitude, longitude = to_number(row.get('mapy')), to_number(row.get('mapx'))
    if not kind or latitude is None or longitude is None:
        return None
    return {
        'name': row['title'],
        'kind': _kind_by_name(TOUR_KINDS[kind], row['title']),
        'address': f'{row.get("addr1") or ""} {row.get("addr2") or ""}'.strip(),
        'latitude': latitude,
        'longitude': longitude,
        'image_url': (row.get('firstimage') or '').replace('http://', 'https://', 1),
        'grade': None, 'price': None, 'capacity': None,
        'facilities': {}, 'nearby': {},
        'source': TOUR_SOURCE,
        'source_id': str(row.get('contentid') or ''),
    }


def _fill_tour_details(key, lodgings, blocked, log):
    """시설과 요금을 채운다. 하루 호출 수를 다 쓴 조회는 blocked에 넣고 부르지 않는다."""
    for fields in lodgings:
        # 주차 여부는 거의 모든 숙소에 있다. 비어 있으면 아직 채우지 않은 숙소로 본다.
        if 'parking' in fields['facilities']:
            continue
        for operation, read in (('detailInfo2', _read_rooms), ('detailIntro2', _read_intro)):
            if operation in blocked:
                continue
            try:
                read(fields, load_tour(key, operation, {
                    'contentId': fields['source_id'], 'contentTypeId': 32,
                    'numOfRows': 100, 'pageNo': 1,
                }))
            except CollectError as error:
                blocked.add(operation)
                log(f'시설과 요금을 더 받지 못했습니다. 내일 다시 실행하면 이어서 채웁니다. ({error})')


def _read_rooms(fields, rooms):
    """객실 목록에서 요금과 시설을 읽는다."""
    found = {}
    if any(room.get('roomcook') == 'Y' for room in rooms):
        found['kitchen'] = True
    if any(room.get('roomaircondition') == 'Y' for room in rooms):
        found['climate_control'] = True
    _add_facilities(fields, found)
    fields['price'], fields['capacity'] = _cheapest_room(rooms)


def _read_intro(fields, rows):
    """숙소 소개에서 시설을 읽는다."""
    intro = rows[0] if rows else {}
    found = {
        'parking': _yes_or_no(intro.get('parkinglodging')),
        'kitchen': _yes_or_no(intro.get('chkcooking')),
    }
    # 0이나 빈 글은 없다는 뜻인지 확인할 수 없어 넣지 않는다.
    if str(intro.get('fitness')) == '1':
        found['gym'] = True
    text = plain_text(intro.get('subfacility')).lower()
    for code, words in TOUR_FACILITY_WORDS.items():
        if re.search(words, text):
            found[code] = True
    _add_facilities(fields, found)


def _add_facilities(fields, found):
    """시설을 더한다. 한 곳에라도 있다고 적혀 있으면 있는 것으로 본다."""
    saved = fields['facilities']
    for code, value in found.items():
        if value is not None:
            saved[code] = saved.get(code, False) or value


def _yes_or_no(value):
    """'가능', '있음'은 True, '불가', '없음'은 False, 알 수 없으면 None"""
    text = plain_text(value)
    if re.search('불가|없음', text):
        return False
    return True if re.search('가능|있', text) else None


def _cheapest_room(rooms):
    """비수기 주중 요금이 가장 싼 객실의 (1박 요금, 최대 인원)"""
    found = []
    for room in rooms:
        price = _digits(room.get('roomoffseasonminfee1'))
        if price and price >= MIN_PRICE:
            found.append((price, _digits(room.get('roommaxcount')) or None))
    return min(found, key=lambda item: item[0]) if found else (None, None)


def _digits(value):
    text = re.sub(r'[,\s원]', '', str(value or ''))
    return int(text) if text.isdecimal() else None


# 해외 숙소와 주변 시설: OpenStreetMap

def _ask_osm(query):
    for seconds in (OSM_WAIT_SECONDS, *OSM_RETRY_SECONDS):
        time.sleep(seconds)
        try:
            data = fetch_json(OSM_URL, {'data': query}, post=True)
        except CollectError as error:
            problem = error
            continue
        # 시간이 넘으면 오류 대신 일부 자료와 remark를 준다.
        if 'error' not in data.get('remark', ''):
            return data.get('elements', [])
        problem = CollectError(f'OpenStreetMap 조회를 끝내지 못했습니다: {data["remark"]}')
    raise problem


def _lodging_query(city, spots):
    places = [(CENTER_METERS, city['fields']['latitude'], city['fields']['longitude'])]
    places += [(SPOT_METERS, latitude, longitude) for latitude, longitude in spots]
    kinds = '|'.join(OSM_KINDS)
    parts = ''.join(
        f'nwr[tourism~"^({kinds})$"][name](around:{meters},{latitude},{longitude});'
        for meters, latitude, longitude in places
    )
    return f'[out:json][timeout:75];({parts});out tags center;'


def _from_osm(element):
    """OpenStreetMap의 장소를 숙소로 바꾼다. 쓸 수 없으면 None"""
    tags = element['tags']
    latitude, longitude = _point(element)
    if latitude is None or tags.get('access') in ('no', 'private'):
        return None
    source_id = f'{element["type"]}/{element["id"]}'
    if source_id in OSM_EXCLUDED_IDS or not any(map(tags.get, OSM_DETAIL_TAGS)):
        return None
    name = tags.get('name:ko') or tags.get('name:en') or tags['name']
    street = ' '.join(
        tags[key] for key in ('addr:street', 'addr:housenumber') if tags.get(key)
    )
    address = tags.get('addr:full') or ', '.join(
        part for part in (street, tags.get('addr:city')) if street and part
    )
    return {
        'name': name[:200],
        'kind': _kind_by_name(OSM_KINDS[tags['tourism']], name),
        'address': address[:300],
        'latitude': round(latitude, 6),
        'longitude': round(longitude, 6),
        'image_url': _osm_image(tags),
        'grade': _osm_grade(tags),
        'price': None, 'capacity': None,
        'facilities': _osm_facilities(tags), 'nearby': {},
        'source': OSM_SOURCE,
        'source_id': source_id,
    }


def _point(element):
    """건물처럼 넓은 곳은 가운데 좌표를 쓴다."""
    point = element.get('center', element)
    return point.get('lat'), point.get('lon')


def _osm_image(tags):
    """위키미디어 공용에 있는 사진만 쓴다."""
    name = tags.get('wikimedia_commons', '')
    if not name.startswith('File:'):
        return ''
    file = urllib.parse.quote(name.removeprefix('File:').replace(' ', '_'))
    return f'https://commons.wikimedia.org/wiki/Special:FilePath/{file}?width=800'


def _osm_grade(tags):
    match = re.match(r'[1-5](?!\d)', tags.get('stars', '').strip())
    return int(match[0]) if match else None


def _osm_facilities(tags):
    found = {}
    internet, fee = tags.get('internet_access'), tags.get('internet_access:fee')
    # 설문에서 묻는 것은 무료 Wi-Fi라서 요금을 알아야 정할 수 있다.
    if internet == 'no' or fee == 'yes':
        found['wifi'] = False
    elif internet in ('wlan', 'yes', 'wifi') and fee in ('no', 'customers'):
        found['wifi'] = True
    for code, names in OSM_FACILITY_TAGS.items():
        values = {tags[name] for name in names if tags.get(name)}
        if values - {'no'}:
            found[code] = True
        elif values:
            found[code] = False
    return {code: found[code] for code in Lodging.FACILITIES if code in found}


def _fill_nearby(cities):
    """도시마다 묶은 숙소에 주변 시설까지의 직선거리(m)를 넣는다."""
    lodgings = [fields for city in cities for fields in city]
    missing = {(index, kind) for index in range(len(lodgings)) for kind in NEARBY_TAGS}
    nearest = {}
    for meters in NEARBY_METERS:
        if not missing:
            break
        elements = _ask_osm(_nearby_query(lodgings, sorted(missing), meters))
        points = {
            kind: [_point(row) for row in elements if _is_kind(row['tags'], kind)]
            for kind in NEARBY_TAGS
        }
        for index, kind in sorted(missing):
            fields = lodgings[index]
            closest = min((
                distance_km(fields['latitude'], fields['longitude'], *point) * 1000
                for point in points[kind] if None not in point
            ), default=None)
            if closest is not None and closest <= meters:
                nearest[index, kind] = round(closest)
                missing.discard((index, kind))

    # 중간에 실패하면 아무것도 넣지 않도록 다 찾은 뒤에 넣는다.
    first = 0
    for city in cities:
        numbers = range(first, first + len(city))
        first += len(city)
        for kind in NEARBY_TAGS:
            # 그 도시에서 하나도 못 찾았으면 자료가 없는 것으로 보고 넣지 않는다.
            if any((number, kind) in nearest for number in numbers):
                for number in numbers:
                    lodgings[number]['nearby'][kind] = nearest.get((number, kind))


def _nearby_query(lodgings, targets, meters):
    parts = ''.join(
        f'nwr[{key}~"^({"|".join(values)})$"](around:{meters},'
        f'{lodgings[index]["latitude"]},{lodgings[index]["longitude"]});'
        for index, kind in targets for key, values in NEARBY_TAGS[kind].items()
    )
    return f'[out:json][timeout:75];({parts});out tags center qt;'


def _is_kind(tags, kind):
    return any(tags.get(key) in values for key, values in NEARBY_TAGS[kind].items())

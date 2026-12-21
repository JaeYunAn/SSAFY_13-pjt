"""새로 넣을 만한 여행지 후보를 찾는다. Key가 필요 없다 (Wikidata, CC0).

    python manage.py find_cities                  지금 있는 나라 전부
    python manage.py find_cities --countries TR   튀르키예만

1. 영어 위키보이지(여행 안내 위키)에 문서가 있고 한국어 이름이 있는 같은 나라의 마을·도시를 받는다.
   위키보이지 문서가 있다는 것을 여행지라는 뜻으로 본다. 나라 전체를 훑으면 Wikidata가 시간 초과로 실패한다.
   나라는 국가 코드로 찾는다. 네덜란드처럼 국가 코드가 다른 항목에 있는 나라는 COUNTRY_ITEMS의 항목으로도 찾는다.
2. 마을·도시와 기초자치단체만 남긴다. 지역, 언어, 바다와 유적(에페소스처럼 관광지로 모으는 곳)은 뺀다.
   행정 개편으로 '없어진 곳'이라고 적힌 도시(예: 2025년 베트남)도 위키보이지 문서가 있으면 지금의 여행지로 본다.
3. 이미 있는 여행지의 수집 반경(cities.py, 적어도 MERGE_KM) 안이거나 더 알려진 후보와 MERGE_KM 안이면
   같은 곳으로 보고 뺀다. 예: 나하는 오키나와(반경 60km) 안이다.
4. 위키백과 언어 수가 많은 순으로 top곳까지, 수집과 같은 방법(wikidata.py)으로 한국어 관광지를 센다.
   이미 있는 여행지에 더 가까운 관광지는 세지 않는다.
5. 관광지가 min_sights곳 이상이면 후보다. 결과는 places/data/city_candidates.json에 적는다.
   사람이 보고 고른 도시만 cities.py에 넣고 수집 명령에 --only를 붙여 모은다.
   나라를 골라(--countries) 다시 찾으면 그 나라의 결과만 바꾸고 다른 나라의 결과는 그대로 둔다.
"""
import json
import time
from datetime import date

from .cities import CITIES
from .common import APP_DIR, CollectError, distance_km, load_record
from .wikidata import (
    MIN_LINKS, WAIT_SECONDS, _ask, _batches, _find_places, _point, _wikidata_id,
)

RECORD_PATH = APP_DIR / 'data' / 'city_candidates.json'
MIN_SIGHTS = 8    # 한국어 관광지가 이만큼 있어야 후보로 본다.
TOP = 12          # 나라마다 관광지를 세어 볼 도시 수
RADIUS_KM = 20    # 관광지를 셀 반경. cities.py의 도시 대부분과 같다.
MERGE_KM = 20     # 이 안의 두 곳은 같은 여행지로 본다.
# 도시로 보는 종류: 사람이 사는 곳(마을·도시), 기초자치단체.
# 스페인과 포르투갈의 도시는 대부분 기초자치단체로만 적혀 있다.
TOWN_KINDS = ('Q486972', 'Q15284')
# 국가 코드(P297)가 없는 나라 항목. 네덜란드 도시는 대부분 나라가 Q55인데,
# 코드 NL은 Q29999(네덜란드 왕국)에만 있다.
COUNTRY_ITEMS = {'NL': ('Q55',)}
# 관광지로 모으는 곳: 유적, 고대 도시, 폴리스, 고대 그리스 유적
SIGHT_KINDS = {'Q839954', 'Q15661340', 'Q148837', 'Q93342462'}
# 일본 도시는 한국어 이름이 '교토시'처럼 '시'로 끝난다. cities.py에는 '교토'처럼 적는다.
SHORT_NAME_COUNTRIES = {'JP'}


def find(book, log, countries=None, min_sights=MIN_SIGHTS, top=TOP, record_path=RECORD_PATH):
    """나라마다 후보 도시를 찾아 기록하고 {나라: [후보]}를 돌려준다."""
    radius = {name: km for name, _, _, km in CITIES}
    # (위도, 경도, 이 안이면 같은 곳으로 보는 거리)
    existing = [
        (fields['latitude'], fields['longitude'], max(MERGE_KM, radius.get(fields['name'], 0)))
        for fields in (row['fields'] for row in book.destinations)
        if fields['latitude'] is not None
    ]
    codes = countries or sorted({row['fields']['country_code'] for row in book.destinations})
    saved = load_record(record_path) if countries else {}
    result, checked = dict(saved.get('countries', {})), dict(saved.get('checked', {}))
    for code in codes:
        try:
            cities = _travel_cities(code)
        except CollectError as error:
            log(f'{code}: 실패 - {error}')
            continue
        chosen = _not_near(cities, existing)[:top]
        log(f'{code}: 여행 도시 {len(cities)}곳 중 {len(chosen)}곳의 관광지를 셉니다.')
        found = []
        for city in chosen:
            time.sleep(WAIT_SECONDS)
            try:
                city['sights'] = count_sights(city, existing)
            except CollectError as error:
                log(f'  {city["name"]}: 실패 - {error}')
                continue
            log(f'  {city["name"]}: 관광지 {city["sights"]}곳')
            if city['sights'] >= min_sights:
                found.append(_summary(city, code))
        checked[code] = {'cities': len(chosen), 'checked_on': date.today().isoformat()}
        result[code] = sorted(found, key=lambda city: (-city['sights'], -city['links']))
        time.sleep(WAIT_SECONDS)

    record = {
        'source': 'Wikidata (CC0), 영어 위키보이지 문서가 있는 마을·도시',
        'rules': {
            'min_sights': min_sights, 'top': top, 'radius_km': RADIUS_KM, 'merge_km': MERGE_KM,
        },
        'checked': checked,  # 나라마다 관광지를 세어 본 도시 수와 날짜
        'countries': result,
    }
    record_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record, ensure_ascii=False, indent=2)
    record_path.write_text(text + '\n', encoding='utf-8', newline='\n')
    return result


def count_sights(city, existing):
    """수집과 같은 방법으로 센 한국어 관광지 수. 이미 있는 여행지에 더 가까운 곳은 뺀다."""
    target = {'wikidata_id': city['wikidata_id'], 'radius': RADIUS_KM}
    places = _find_places(target, MIN_LINKS)
    if len(places) < MIN_SIGHTS:
        places = _find_places(target, 1)
    mine = 0
    for place in places:
        far = distance_km(city['latitude'], city['longitude'], place['latitude'], place['longitude'])
        if all(
            distance_km(lat, lng, place['latitude'], place['longitude']) > far
            for lat, lng, _ in existing
        ):
            mine += 1
    return mine


def _summary(city, code):
    name = city['name']
    if code in SHORT_NAME_COUNTRIES and len(name) > 2 and name.endswith('시'):
        name = name[:-1]
    return {
        'name': name, 'wikidata_id': city['wikidata_id'], 'sights': city['sights'],
        'links': city['links'], 'latitude': city['latitude'], 'longitude': city['longitude'],
        # cities.py에 그대로 붙여 넣을 수 있는 줄. 이름과 반경은 사람이 보고 고친다.
        'cities_py': f"('{name}', '{code}', '{city['wikidata_id']}', {RADIUS_KM}),",
    }


def _not_near(cities, existing):
    """이미 있는 여행지의 수집 반경 안인 곳, 더 알려진 후보와 MERGE_KM 안인 곳을 뺀다."""
    kept = []
    for city in cities:
        here = (city['latitude'], city['longitude'])
        near = existing + [(other['latitude'], other['longitude'], MERGE_KM) for other in kept]
        if all(distance_km(*here, lat, lng) > km for lat, lng, km in near):
            kept.append(city)
    return kept


def _travel_cities(code):
    """위키보이지 문서가 있는 그 나라의 마을·도시. 위키백과 언어 수가 많은 순"""
    found = {}
    in_country = [f'wdt:P17/wdt:P297 "{code}"']
    in_country += [f'wdt:P17 wd:{item}' for item in COUNTRY_ITEMS.get(code, ())]
    for condition in in_country:
        # 질의 순서를 그대로 따르게 해서(optimizer None) 위키보이지 문서부터 좁힌다.
        for row in _ask(f'''
            SELECT ?city ?name ?links ?xy WHERE {{
              hint:Query hint:optimizer "None" .
              ?article schema:isPartOf <https://en.wikivoyage.org/> ; schema:about ?city .
              ?city {condition} .
              ?city rdfs:label ?name . FILTER(LANG(?name) = "ko")
              ?city wdt:P625 ?xy ; wikibase:sitelinks ?links .
            }}
        '''):
            latitude, longitude = _point(row['xy'])
            if latitude is None:
                continue
            found.setdefault(_wikidata_id(row['city']), {
                'wikidata_id': _wikidata_id(row['city']), 'name': row['name'],
                'links': int(row['links']), 'latitude': latitude, 'longitude': longitude,
            })
        time.sleep(WAIT_SECONDS)
    if not found:
        return []
    kinds = _kinds(list(found))
    towns = _town_kinds({kind for values in kinds.values() for kind in values})
    cities = [
        city for number, city in found.items()
        if kinds.get(number, set()) & towns
        and not kinds[number] & SIGHT_KINDS
    ]
    return sorted(cities, key=lambda city: (-city['links'], city['wikidata_id']))


def _kinds(ids):
    """장소 번호 → 종류(P31)"""
    kinds = {}
    for values in _batches(ids):
        for row in _ask(f'''
            SELECT ?item ?kind WHERE {{
              VALUES ?item {{ {values} }}
              ?item wdt:P31 ?kind .
            }}
        '''):
            kinds.setdefault(_wikidata_id(row['item']), set()).add(_wikidata_id(row['kind']))
        time.sleep(WAIT_SECONDS)
    return kinds


def _town_kinds(kinds):
    """종류 가운데 도시로 보는 종류(TOWN_KINDS)의 하위 종류"""
    found = set()
    # 한 질의에 여러 상위 종류를 섞으면 Wikidata가 500/502 오류를 내므로 하나씩 묻는다.
    for parent in TOWN_KINDS:
        for values in _batches(set(kinds) - found):
            for row in _ask(f'''
                SELECT ?kind WHERE {{
                  VALUES ?kind {{ {values} }}
                  FILTER EXISTS {{ ?kind wdt:P279* wd:{parent} }}
                }}
            '''):
                found.add(_wikidata_id(row['kind']))
            time.sleep(WAIT_SECONDS)
    return found

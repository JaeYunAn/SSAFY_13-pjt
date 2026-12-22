"""Wikidata에서 여행지와 관광지를 모은다. Key가 필요 없고 데이터는 CC0이다."""
import re
import time
import urllib.parse

from .cities import CITIES
from .common import CollectError, distance_km, fetch_json, pick_evenly

SOURCE = 'Wikidata'
SPARQL_URL = 'https://query.wikidata.org/sparql'
WAIT_SECONDS = 2
BATCH_SIZE = 50

# 여행지 한 곳에서 모을 관광지 수
MAX_PER_CITY = 15
# 위키백과 문서가 이 수만큼의 언어로 있어야 관광지로 본다. 덜 알려진 곳을 거른다.
MIN_LINKS = 3
# 관광지가 이보다 적은 도시는 덜 알려진 곳까지 넓혀서 다시 찾는다.
ENOUGH_PLACES = 10

# 장소 종류(Wikidata 번호) → 우리 분류
# 종류가 여러 개인 장소는 위에 있는 분류를 먼저 따른다.
KINDS = {
    '맛집': (
        'Q11707 Q30022 '             # 식당, 카페
        'Q28142754 Q282587 '         # 먹거리 시장, 야시장
        'Q5465533 Q40553563 '        # 음식 테마파크, 식당가
        'Q41796336 Q23812032'        # 한식당, 라멘 가게
    ),
    '쇼핑': (
        'Q11315 Q31374404 Q216107 '  # 쇼핑센터, 쇼핑몰, 백화점
        'Q132510 Q330284 Q37654 '    # 시장
        'Q131690359 Q2080521 '       # 거리 시장, 실내 시장
        'Q1188480 Q385870 '          # 수산 시장, 벼룩시장
        'Q21000333 Q96288605 Q11331980'  # 쇼핑 거리, 상점가, 패션 건물
    ),
    '활동': (
        'Q194195 Q2416723 Q740326 '  # 놀이공원, 테마파크, 워터파크
        'Q43501 Q3363974 Q2281788 '  # 동물원, 동물 테마파크, 수족관
        'Q202570 Q130003'            # 관람차, 스키장
    ),
    '문화': (
        # 박물관과 미술관
        'Q33506 Q207694 Q17431399 Q16735822 Q24699794 Q2772772 Q2087181 '
        'Q588140 Q3329412 Q3867560 Q3867745 Q97662266 Q2398990 Q4409567 '
        'Q1007870 Q3196771 Q10624527 Q18704634 Q787934 Q614316 Q1863818 '
        'Q866133 Q1970365 Q92755865 Q12104174 Q756102 Q667018 Q11341528 '
        'Q842478 Q575727 Q17000324 Q5465500 Q115154402 '
        # 궁궐과 성
        'Q16560 Q53536964 Q15848826 Q2651004 Q751876 Q92026 Q23413 Q57831 '
        'Q27628430 Q82117 Q143912 '
        # 절, 신사, 성당, 교회, 사원
        'Q5393308 Q1566035 Q44539 Q845945 Q697295 Q120680118 Q2977 '
        'Q56242215 Q120560 Q16970 Q1088552 Q44613 Q32815 Q842402 Q3124902 '
        'Q199451 Q108325 '
        # 유적, 기념물, 역사 거리
        'Q839954 Q1081138 Q35112127 Q4989906 Q5003624 Q575759 Q9259 Q210272 '
        'Q10300916 Q162875 Q16190649 Q381885 Q14752696 Q867143 Q109607 '
        'Q488856 Q5952771 Q15243209 Q179700 Q12327290 Q202509 '
        # 고대 도시, 고대 그리스 유적과 신전, 지하 도시
        'Q15661340 Q93342462 Q267596 Q1348073 '
        # 공연장, 광장, 전망대와 이름난 건축물
        'Q153562 Q24354 Q1060829 Q1329623 Q174782 Q1440300 Q2319498 '
        'Q570116 Q11166728 Q3397526'
    ),
    '자연': (
        'Q40080 Q7900097 Q1021711 '  # 해변
        'Q8502 Q46169 Q4421 '        # 산, 국립공원, 숲
        'Q34038 Q23397 Q35509 Q185113 Q170321 Q473972'  # 폭포, 호수, 동굴, 곶, 습지
    ),
    '휴식': (
        'Q22698 Q22746 Q95977092 Q11559043 Q6553474 Q30326995 Q2073106 '  # 공원
        'Q1107656 Q167346 Q47692 Q15835 Q10926872 Q10296456 Q55177716 '   # 정원
        'Q11433351 Q11420231 Q2026833 '                                   # 정원
        'Q655311 Q1341387 Q177380'                                        # 온천
    ),
}
CATEGORY_OF = {
    kind: category for category, kinds in KINDS.items() for kind in kinds.split()
}
PRIORITY = list(KINDS)

# 이 종류가 하나라도 있으면 뺀다.
EXCLUDED_KINDS = (
    'Q19860854 Q96084375 Q21514702 '  # 사라진 건물, 옛 건물, 취소된 계획
    'Q123124127 Q11486287 Q97588309 Q57644089 '  # 옛 박물관, 옛 절, 옛 성당, 사라진 교회
    'Q125547334 Q87487749 '           # 옛 식당, 옛 호텔
    'Q1248784 Q55488 Q4303352 '       # 공항, 기차역, 여객선 터미널
    'Q483110 Q1154710 '               # 경기장, 축구장
    'Q47461344 Q3771738'              # 글, 역사 문서
).split()

# 모은 결과를 사람이 보고 뺀 곳
EXCLUDED_IDS = {
    'Q17047405': '옥포랜드: 문을 닫음',
    'Q11344287': '모자이크 가든: 문을 닫음',
    'Q618114': '21 클럽: 문을 닫음',
    'Q7410518': '삼성플라자: 지금은 없는 이름',
    'Q27311760': '휘닉스스노우파크: 보광 휘닉스 파크와 같은 곳',
    'Q15906285': 'Tâi-lâm: 어떤 곳인지 알 수 없는 이름',
    'Q17095016': '임실향교 대성전: 위치가 군산 근처로 잘못됨',
    'Q624528': '엑스포과학공원: 예전 시설이 대부분 없어짐',
    'Q3190014': '정선 알파인 활강 경기장: 스키장으로 쓰지 않음',
    'Q787902': '두바이랜드: 계획대로 지어지지 않음',
    'Q15212519': '노량진수산시장: 위치가 울산으로 잘못됨',
    'Q2611788': '루벤 샌드위치: 장소가 아니라 음식 이름',
    'Q197889': '중난하이: 들어갈 수 없는 정부 시설',
    'Q61053357': '치뜨랄다궁: 들어갈 수 없는 왕실 시설',
    'Q10911370': '대남경찰서: 예전 이름',
    'Q495276': '조선왕릉: 여러 도시에 흩어진 세계유산',
    'Q66201394': '가야고분군: 여러 도시에 흩어진 세계유산',
    'Q874027': '고도 교토의 문화재: 여러 곳에 흩어진 세계유산',
    'Q200267': '가마쿠라시: 관광지가 아니라 도시 전체',
    'Q1330294': '건강: 난징의 옛 이름',
    'Q1199713': '바타비아: 자카르타의 옛 이름',
    'Q16094642': '계갑일록 및 관련문서: 장소가 아니라 책',
    'Q7297098': '레이스 헬 버거: 문을 닫음',
    'Q943209': '솔파타라산: 화산 활동으로 출입을 막음(2026-12-21 확인)',
}

# 사람이 골라 더한 곳: 장소 번호 → (여행지, 분류, 이름)
# 모으는 종류가 아니거나, 수집 반경 밖이거나, 도시마다 15곳 한도에 걸려 빠진 이름난 곳이다.
# 한도와 상관없이 넣고, 이름은 한국에서 흔히 쓰는 표기로 정한다(2026-12-22).
PICKED = {
    'Q125474': ('상하이', '문화', '와이탄'),  # 강변 산책로라서 모으는 종류가 아님
    'Q1326515': ('상하이', '쇼핑', '신톈디'),  # 동네라서 모으는 종류가 아님
    'Q7800264': ('상하이', '쇼핑', '톈쯔팡'),  # 동네라서 모으는 종류가 아님
    'Q198220': ('상하이', '문화', '주자자오'),  # 물의 마을. 도심에서 40km쯤이라 반경 밖
    'Q27967278': ('상하이', '문화', '상하이 대한민국 임시정부 청사'),  # 15곳 한도에 걸림
}

# 종류만으로는 분류가 어색한 곳
FIXED_CATEGORIES = {
    'Q3113345': '문화',  # 하회마을과 양동마을
    'Q494649': '문화',   # 한국민속촌
    'Q848397': '문화',   # 이스탄불 마이덴 타워
    'Q105893254': '자연',  # 파묵칼레 석회 계단(온천)
}


def collect(book, log):
    """관광지를 모아 book에 넣고 결과 개수를 돌려준다."""
    cities = _load_cities(book)
    log(f'여행지 {len(cities)}곳의 관광지를 모읍니다. 몇 분 걸립니다.')

    # 가까운 도시끼리는 반경이 겹치므로, 관광지마다 가장 가까운 도시에 넣는다.
    nearest = {}
    failed = []
    others = _other_cities(book)
    for index, city in enumerate(cities, 1):
        try:
            places = _find_places(city, MIN_LINKS)
            if len(places) < ENOUGH_PLACES:
                places = _find_places(city, 1)
        except CollectError as error:
            failed.append(city['name'])
            log(f'[{index}/{len(cities)}] {city["name"]}: 실패 - {error}')
            continue
        log(f'[{index}/{len(cities)}] {city["name"]}: {len(places)}곳')
        for place in places:
            place['city'] = city
            place['distance'] = distance_km(
                city['latitude'], city['longitude'],
                place['latitude'], place['longitude'],
            )
            if _is_nearer_to(others, place):
                continue
            saved = nearest.get(place['source_id'])
            if saved is None or place['distance'] < saved['distance']:
                nearest[place['source_id']] = place
        time.sleep(WAIT_SECONDS)

    # 문 닫은 곳을 뺄 것을 생각해 넉넉히 고른 뒤 사진과 주소를 찾는다.
    log('사진과 주소를 찾습니다.')
    chosen = _pick(cities, nearest.values(), MAX_PER_CITY * 2)
    details = _find_details([place['source_id'] for place in chosen])
    opened = [
        place for place in chosen
        if not details[place['source_id']]['closed']
        and _same_country(place['city'], details[place['source_id']]['countries'])
    ]

    counts = {'추가': 0, '중복': 0, '빠진 값': 0}
    for place in _pick(cities, opened, MAX_PER_CITY):
        detail = details[place['source_id']]
        result = book.add_attraction(
            place['city']['pk'],
            name=place['name'],
            category=place['category'],
            address=detail['street'] or detail['area'] or place['city']['name'],
            latitude=place['latitude'],
            longitude=place['longitude'],
            image_url=commons_photo_url(detail['image']),
            source=SOURCE,
            source_id=place['source_id'],
        )
        counts[result] += 1
    for key, value in _add_picked(book, cities, log).items():
        counts[key] += value
    if failed:
        log('실패한 여행지: ' + ', '.join(failed))
    return counts


def collect_picked(book, log):
    """사람이 골라 더한 곳(PICKED)만 넣는다. 다른 관광지는 다시 모으지 않는다."""
    cities = [
        {'pk': row['pk'], 'name': row['fields']['name'],
         'country_code': row['fields']['country_code']}
        for row in book.targets()
    ]
    return _add_picked(book, cities, log)


def _add_picked(book, cities, log):
    counts = {'추가': 0, '중복': 0, '빠진 값': 0}
    by_name = {city['name']: city for city in cities}
    wanted = {i: picked for i, picked in PICKED.items() if picked[0] in by_name}
    if not wanted:
        return counts
    log(f'골라 더한 관광지 {len(wanted)}곳을 넣습니다.')
    ids = ' '.join(f'wd:{i}' for i in sorted(wanted))
    points = {}
    for row in _ask(f'SELECT ?item ?xy WHERE {{ VALUES ?item {{ {ids} }} ?item wdt:P625 ?xy . }}'):
        points.setdefault(_wikidata_id(row['item']), []).append(row['xy'])
    details = _find_details(list(wanted))
    for wikidata_id, (city_name, category, name) in sorted(wanted.items()):
        city, detail = by_name[city_name], details[wikidata_id]
        if detail['closed'] or not _same_country(city, detail['countries']):
            log(f'{name}: 문을 닫았거나 나라가 달라 넣지 않습니다.')
            continue
        xy = points.get(wikidata_id)
        latitude, longitude = _point(min(xy)) if xy else (None, None)
        result = book.add_attraction(
            city['pk'],
            name=name,
            category=category,
            address=detail['street'] or detail['area'] or city_name,
            latitude=latitude,
            longitude=longitude,
            image_url=commons_photo_url(detail['image']),
            source=SOURCE,
            source_id=wikidata_id,
        )
        counts[result] += 1
    return counts


def _other_cities(book):
    """일부 여행지만 모을 때, 모으지 않는 여행지의 (위도, 경도, 수집 반경)"""
    if not book.only:
        return []
    radius = {(name, code): km for name, code, _, km in CITIES}
    return [
        (fields['latitude'], fields['longitude'],
         radius.get((fields['name'], fields['country_code']), 0))
        for fields in (row['fields'] for row in book.destinations)
        if fields['name'] not in book.only and fields['latitude'] is not None
    ]


def _is_nearer_to(others, place):
    """다른 여행지의 수집 반경 안이면서 그 여행지에 더 가까운 관광지인지

    전체를 모을 때처럼 가장 가까운 도시에 넣기 위해서다. 예: 요코하마만 모아도
    도쿄에 더 가까운 곳은 요코하마에 넣지 않는다.
    """
    for latitude, longitude, radius in others:
        distance = distance_km(latitude, longitude, place['latitude'], place['longitude'])
        if distance <= radius and distance < place['distance']:
            return True
    return False


def _pick(cities, places, limit):
    """도시마다 널리 알려진 곳부터 분류를 섞어서 고른다."""
    picked = []
    for city in cities:
        mine = [p for p in places if p['city']['pk'] == city['pk']]
        mine.sort(key=lambda p: (-p['links'], p['source_id']))
        picked += pick_evenly(_without_same_name(mine), limit)
    return picked


def _ask(query):
    data = fetch_json(SPARQL_URL, {'query': query, 'format': 'json'}, post=True)
    try:
        rows = data['results']['bindings']
    except (KeyError, TypeError):
        raise CollectError('Wikidata 응답 모양이 예상과 다릅니다.')
    return [{key: value['value'] for key, value in row.items()} for row in rows]


def _load_cities(book):
    """도시의 좌표와 사진을 받아 여행지로 저장한다."""
    ids = ' '.join(f'wd:{city[2]}' for city in CITIES)
    found = {}
    for row in _ask(f'''
        SELECT ?city ?xy ?image WHERE {{
          VALUES ?city {{ {ids} }}
          ?city wdt:P625 ?xy .
          OPTIONAL {{ ?city wdt:P18 ?image }}
        }}
    '''):
        found.setdefault(_wikidata_id(row['city']), []).append(row)

    cities = []
    for name, country_code, wikidata_id, radius in CITIES:
        rows = found.get(wikidata_id)
        if not rows or (book.only and name not in book.only):
            continue
        latitude, longitude = _point(min(row['xy'] for row in rows))
        destination = book.set_destination(
            name, country_code,
            latitude=latitude,
            longitude=longitude,
            image_url=commons_photo_url(min(row.get('image', '') for row in rows)),
        )
        # 여행경보는 해외만 해당한다. 국내는 경보가 없으므로 0이다.
        if country_code == 'KR':
            destination['fields']['alert_level'] = 0
        cities.append({
            'pk': destination['pk'], 'name': name, 'wikidata_id': wikidata_id,
            'country_code': country_code, 'radius': radius,
            'latitude': latitude, 'longitude': longitude,
        })
    return cities


def _find_places(city, min_links):
    """도시 중심에서 반경 안에 있는 관광지를 찾는다."""
    # P625 좌표, P31 종류. 종류를 여기서 고르면 Wikidata가 시간 초과로 실패하므로
    # 주변 장소를 모두 받은 뒤 아래에서 고른다.
    rows = _ask(f'''
        SELECT ?item ?name ?links ?xy ?kind WHERE {{
          hint:Query hint:optimizer "None" .
          wd:{city['wikidata_id']} wdt:P625 ?center .
          SERVICE wikibase:around {{
            ?item wdt:P625 ?xy .
            bd:serviceParam wikibase:center ?center ;
                            wikibase:radius "{city['radius']}" .
          }}
          ?item wikibase:sitelinks ?links . FILTER(?links >= {min_links})
          ?item rdfs:label ?name . FILTER(LANG(?name) = "ko")
          ?item wdt:P31 ?kind .
        }}
    ''')
    # 종류가 여러 개면 같은 장소가 여러 줄로 온다.
    grouped = {}
    for row in rows:
        grouped.setdefault(_wikidata_id(row['item']), []).append(row)

    places = []
    for wikidata_id, same in grouped.items():
        kinds = {_wikidata_id(row['kind']) for row in same}
        known = {CATEGORY_OF[kind] for kind in kinds if kind in CATEGORY_OF}
        if not known or kinds.intersection(EXCLUDED_KINDS):
            continue
        # 골라 더한 곳은 15곳 한도에 세지 않고 따로 넣는다.
        if wikidata_id in EXCLUDED_IDS or wikidata_id in PICKED:
            continue
        category = min(known, key=PRIORITY.index)
        latitude, longitude = _point(min(row['xy'] for row in same))
        places.append({
            'source_id': wikidata_id,
            # '오봉산 (춘천)'처럼 구분하려고 붙인 괄호는 뗀다.
            'name': re.sub(r'\s*\([^)]*\)$', '', same[0]['name']),
            'links': int(same[0]['links']),
            'category': FIXED_CATEGORIES.get(wikidata_id, category),
            'latitude': latitude,
            'longitude': longitude,
        })
    return places


def _find_details(ids):
    """장소 번호 → 사진, 주소, 나라, 문을 닫았는지"""
    found = {
        i: {'image': '', 'street': '', 'area': '', 'countries': set(), 'closed': False}
        for i in ids
    }
    for values in _batches(ids):
        # P18 사진, P6375 주소, P131 행정구역, P17 나라, P576 없어진 때, P3999 문 닫은 때
        for row in _ask(f'''
            SELECT ?item ?image ?street ?area ?country ?end ?closed WHERE {{
              hint:Query hint:optimizer "None" .
              VALUES ?item {{ {values} }}
              OPTIONAL {{ ?item wdt:P18 ?image }}
              OPTIONAL {{
                ?item wdt:P6375 ?street . FILTER(LANG(?street) IN ("ko", "en"))
                BIND(IF(LANG(?street) = "ko", 0, 1) AS ?order)
              }}
              OPTIONAL {{ ?item wdt:P17/wdt:P297 ?country }}
              OPTIONAL {{ ?item wdt:P576 ?end }}
              OPTIONAL {{ ?item wdt:P3999 ?closed }}
              OPTIONAL {{
                ?item wdt:P131 ?place . ?place rdfs:label ?area .
                FILTER(LANG(?area) = "ko")
              }}
            }} ORDER BY ?item ?order ?image ?street ?area
        '''):
            # 사진이나 주소가 여러 개면 처음 것을 쓴다. 주소는 한국어를 먼저 쓴다.
            detail = found[_wikidata_id(row['item'])]
            for key in ('image', 'street', 'area'):
                detail[key] = detail[key] or row.get(key, '')
            if 'country' in row:
                detail['countries'].add(row['country'])
            if 'end' in row or 'closed' in row:
                detail['closed'] = True
        time.sleep(WAIT_SECONDS)
    return found


def _same_country(city, countries):
    """국경 근처 도시에 이웃 나라의 관광지가 들어가지 않게 한다."""
    # 홍콩과 마카오의 관광지는 나라가 중국으로 적혀 있다.
    if not countries or city['country_code'] in ('HK', 'MO'):
        return True
    return city['country_code'] in countries


def _batches(ids):
    ids = sorted(ids)
    for start in range(0, len(ids), BATCH_SIZE):
        yield ' '.join(f'wd:{i}' for i in ids[start:start + BATCH_SIZE])


def _without_same_name(places):
    names = set()
    result = []
    for place in places:
        if place['name'] not in names:
            names.add(place['name'])
            result.append(place)
    return result


def _wikidata_id(uri):
    return uri.rsplit('/', 1)[1]


def _point(text):
    """'Point(경도 위도)'를 (위도, 경도)로 바꾼다."""
    match = re.fullmatch(r'Point\((\S+) (\S+)\)', text)
    if not match:
        return None, None
    longitude, latitude = map(float, match.groups())
    return round(latitude, 6), round(longitude, 6)


def commons_photo_url(url):
    """위키미디어 공용의 원본 사진 주소를 폭 800px 사진 주소로 바꾼다."""
    if not url:
        return ''
    # 위키백과가 주는 주소에는 '?utm_source=...'가 붙어 있어 파일 이름만 떼어 낸다.
    path = urllib.parse.urlsplit(url).path
    name = urllib.parse.unquote(path.rsplit('/', 1)[1])
    quoted = urllib.parse.quote(name)
    return f'https://commons.wikimedia.org/wiki/Special:FilePath/{quoted}?width=800'

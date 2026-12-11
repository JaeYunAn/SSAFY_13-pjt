"""공공데이터포털에서 국내 관광지와 나라별 여행경보를 모은다. Key가 필요하다.

주소와 항목 이름은 공공데이터포털의 공식 설명을 따랐다.
- 국문 관광정보 서비스: https://www.data.go.kr/data/15101578/openapi.do
- 국가·지역별 여행경보: https://www.data.go.kr/data/15076237/openapi.do

아직 Key가 없어서 실제 응답은 확인하지 못했다. Key를 받으면 먼저 확인한다.
"""
from .common import CollectError, fetch_json, get_public_data_key

TOUR_SOURCE = 'TourAPI'
TOUR_URL = 'https://apis.data.go.kr/B551011/KorService2'
ALERT_URL = 'https://apis.data.go.kr/1262000/TravelAlarmService2/getTravelAlarmList2'

TOUR_RADIUS_METERS = 20000  # TourAPI가 허락하는 최댓값
TOUR_ROWS = 10              # 여행지와 종류마다 모을 관광지 수

# TourAPI 관광타입 → 우리 분류. 12(관광지)는 분류 이름을 보고 정한다.
TOUR_TYPES = {'12': None, '14': '문화', '28': '활동', '38': '쇼핑', '39': '맛집'}
# 분류 이름에 이 낱말이 있으면 해당 분류로 본다. 위에 있는 것을 먼저 본다.
TOUR_WORDS = [
    ('휴식', ['휴양', '휴식', '온천', '공원', '힐링', '웰니스']),
    ('자연', ['자연']),
    ('활동', ['체험', '레저', '레포츠', '테마파크']),
    ('쇼핑', ['쇼핑', '시장']),
    ('문화', ['역사', '문화', '건축', '유적']),
]


def collect_tour(book, log):
    """국내 여행지 주변의 관광지를 book에 넣는다."""
    key = get_public_data_key()
    names = _load_tour_names(key)
    cities = [
        row for row in book.destinations if row['fields']['country_code'] == 'KR'
    ]
    if not cities:
        raise CollectError('국내 여행지가 없습니다. collect_places wikidata를 먼저 실행하세요.')

    counts = {'추가': 0, '중복': 0, '빠진 값': 0}
    for index, city in enumerate(cities, 1):
        fields = city['fields']
        for type_id, category in TOUR_TYPES.items():
            rows = _load_tour(key, 'locationBasedList2', {
                'mapX': fields['longitude'], 'mapY': fields['latitude'],
                'radius': TOUR_RADIUS_METERS, 'contentTypeId': type_id,
                'arrange': 'Q', 'numOfRows': TOUR_ROWS, 'pageNo': 1,
            })
            for row in rows:
                label = names.get(row.get('lclsSystm3'), '')
                address = f'{row.get("addr1", "")} {row.get("addr2", "")}'.strip()
                result = book.add_attraction(
                    city['pk'],
                    name=(row.get('title') or '').strip(),
                    category=category or _tour_category(label),
                    address=address,
                    latitude=_number(row.get('mapy')),
                    longitude=_number(row.get('mapx')),
                    image_url=row.get('firstimage') or '',
                    source=TOUR_SOURCE,
                    source_id=str(row.get('contentid') or ''),
                )
                counts[result] += 1
        log(f'[{index}/{len(cities)}] {fields["name"]}')
    return counts


def collect_alerts(book, log):
    """해외 여행지에 나라의 여행경보 단계를 넣는다.

    나라의 일부 지역에만 내려진 경보는 그 도시에 해당하는지 알 수 없다.
    이럴 때는 비워 두고(확인 필요) 사람이 확인하도록 알려 준다.
    """
    key = get_public_data_key()
    levels = {}
    partial = set()
    for row in _load_alerts(key):
        code = row.get('country_iso_alp2')
        level = _number(row.get('alarm_lvl'))
        if not code or level is None:
            continue
        if row.get('region_ty') == '전체':
            levels[code] = max(int(level), levels.get(code, 0))
        else:
            partial.add(code)

    check = set()
    for row in book.destinations:
        fields = row['fields']
        code = fields['country_code']
        if code == 'KR':
            continue
        fields['alert_level'] = None if code in partial else levels.get(code)
        if fields['alert_level'] is None:
            check.add(code)
    if check:
        log('단계를 정하지 못해 "확인 필요"로 둔 나라: ' + ', '.join(sorted(check)))


def _load_tour(key, operation, params):
    data = fetch_json(f'{TOUR_URL}/{operation}', {
        'serviceKey': key, 'MobileOS': 'ETC', 'MobileApp': 'Pumja',
        '_type': 'json', **params,
    })
    return _rows(data)


def _load_tour_names(key):
    """소분류 코드 → '대분류 중분류 소분류' 이름"""
    rows = _load_tour(key, 'lclsSystmCode2', {
        'lclsSystmListYn': 'Y', 'numOfRows': 1000, 'pageNo': 1,
    })
    return {
        row.get('lclsSystm3Cd'): ' '.join(
            row.get(f'lclsSystm{depth}Nm') or '' for depth in (1, 2, 3)
        )
        for row in rows
    }


def _load_alerts(key):
    rows = []
    page = 1
    while True:
        found = _rows(fetch_json(ALERT_URL, {
            'ServiceKey': key, 'returnType': 'JSON', 'numOfRows': 100, 'pageNo': page,
        }))
        rows += found
        if len(found) < 100:
            return rows
        page += 1


def _rows(data):
    """공공데이터 응답에서 목록을 꺼낸다. 결과가 없으면 items가 빈 문자열로 온다."""
    try:
        response = data['response']
        code = str(response['header']['resultCode'])
        if code not in ('0', '00', '0000'):
            raise CollectError(
                f'공공데이터 오류 {code}: {response["header"].get("resultMsg")}'
            )
        items = response['body'].get('items') or {}
        rows = items['item'] if isinstance(items, dict) and 'item' in items else items
    except (KeyError, TypeError, AttributeError):
        raise CollectError('공공데이터 응답 모양이 예상과 다릅니다.')
    if isinstance(rows, dict):
        return [rows] if rows else []
    return rows


def _tour_category(label):
    for category, words in TOUR_WORDS:
        if any(word in label for word in words):
            return category
    return None


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

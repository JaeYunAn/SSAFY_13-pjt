"""공공데이터포털에서 국내 관광지와 나라별 여행경보를 모은다. Key가 필요하다.

- 국문 관광정보 서비스: https://www.data.go.kr/data/15101578/openapi.do
- 국가·지역별 여행경보: https://www.data.go.kr/data/15076237/openapi.do

TourAPI는 개발 계정으로 하루 1,000번까지 부를 수 있다. 한 번 모을 때 관광지
목록에 약 50번, 영업시간에 관광지마다 1번씩 쓴다. 빈 영업시간을 키워드 검색으로
채울 때(collect_places hours)는 관광지마다 1~2번 쓴다.
"""
import html
import json
import re

from .cities import TOUR_AREAS
from .common import (
    APP_DIR, CollectError, distance_km, fetch_json, get_public_data_key,
    pick_evenly, plain_name,
)

TOUR_SOURCE = 'TourAPI'
TOUR_URL = 'https://apis.data.go.kr/B551011/KorService2'
ALERT_URL = 'https://apis.data.go.kr/1262000/TravelAlarmService2/getTravelAlarmList2'
ALERT_CHECK_PATH = APP_DIR / 'data' / 'alert_checks.json'

TOUR_PAGE_SIZE = 1000
TOUR_PER_CATEGORY = 4  # 도시마다 분류별로 모을 관광지 수

# TourAPI 분류 코드의 앞부분 → 우리 분류. 앞에 적은 종류를 먼저 고른다.
# 여기에 없는 종류(숙박, 축제, 면세점, 편의점, 수영장, 낚시터 등)는 모으지 않는다.
TOUR_KINDS = {
    '휴식': (
        'NA0407 NA0406 EX0501 '   # 수목원·정원, 휴양림, 온천
        'VE0305 VE0301'           # 주제공원, 시민공원
    ),
    '맛집': 'FD01 FD0501 FD0301',  # 관광식당, 카페, 제과점
    '자연': (
        'NA0209 NA0101 NA0208 '   # 해변, 산, 해안절경
        'NA0103 NA0104 NA0205 '   # 폭포, 계곡, 섬
        'NA0301 NA0202 NA0303 '   # 동굴, 호수, 기암괴석
        'NA0401 NA0402 NA0403 NA0404 NA0304 NA0405 '  # 자연공원, 습지, 생태관광지
        'NA0203 NA0201 NA0207'    # 저수지, 강, 포구
    ),
    '문화': (
        'VE0401 HS0106 VE0701 HS0301 '  # 문화거리, 민속마을, 박물관, 절
        'HS0101 HS0102 VE0102 VE0706 '  # 고궁, 성, 전망대, 미술관
        'HS0104 HS0108 VE0402 HS0302 '  # 고택, 옛 무덤, 마을, 성당·교회
        'VE0702 HS0111 HS0112'          # 기념관, 근대 건축물, 역사 유적
    ),
    '쇼핑': (
        'SH0602 SH0601 SH0201 SH0202 SH0101 '  # 시장, 쇼핑몰, 아웃렛, 백화점
        'SH0701 SH0502'                        # 기타 쇼핑시설, 전문상가
    ),
    '활동': (
        'RIDE VE0201 EX0301 EX0701 '  # 탈거리, 테마파크, 체험마을, 유람선
        'VE0203 VE0204 VE0202 '       # 동물원, 수족관, 워터파크
        'LS0208 LS0108 LS0119 '       # 래프팅, 스키, 둘레길
        'EX0302 EX0303 LS0103 '       # 목장, 농장, 카트
        'LS0303 LS0203 VE0205 LS0401'  # 패러글라이딩, 요트, 천문대, 복합 레저
    ),
}
KIND_CATEGORY = {
    kind: category for category, kinds in TOUR_KINDS.items() for kind in kinds.split()
}
KIND_ORDER = list(KIND_CATEGORY)
# 케이블카 같은 탈거리는 여러 분류 코드에 흩어져 있어서 이름으로 찾는다.
RIDE_WORDS = ('케이블카', '레일바이크', '모노레일')
# 이름에 이 낱말이 있으면 여행지로 보기 어려워 모으지 않는다.
EXCLUDED_WORDS = (
    '체육공원', '안전체험', '휴게소', '도매시장', '도매센터', '여객선터미널',
)
# 모은 결과를 보고 뺀 곳. Wikidata에서 모은 관광지와 같은 곳이다.
EXCLUDED_IDS = {
    '125766': '등명낙가사: 등명락가사와 같은 곳',
    '126240': '조계산도립공원: 조계산과 같은 곳',
    '126730': '순천만습지: 순천만과 같은 곳',
    '127411': '팔공산국립공원: 팔공산과 같은 곳',
    '132636': '울산 중앙전통시장: 울산중앙시장과 같은 곳',
    '716410': '지리산 반야봉: 반야봉과 같은 곳',
    '1437568': '언양알프스시장: 언양시장과 같은 곳',
    '2757395': '화성시 향토박물관: 화성시 역사박물관의 옛 이름',
}

# 관광타입 → 영업시간과 쉬는 날이 들어 있는 항목. 타입마다 항목 이름이 다르다.
HOURS_FIELDS = {
    '12': ('usetime', 'restdate'),
    '14': ('usetimeculture', 'restdateculture'),
    '28': ('usetimeleports', 'restdateleports'),
    '38': ('opentime', 'restdateshopping'),
    '39': ('opentimefood', 'restdatefood'),
}
SAME_PLACE_KM = 2  # 이름이 같은 곳을 같은 장소로 볼 거리
KEYWORD_ROWS = 30  # 키워드 검색에서 볼 결과 수
# 키워드 검색에서 이름이 똑같을 때 같은 장소로 볼 거리. 이름 앞뒤만 같으면 SAME_PLACE_KM
SAME_NAME_KM = 5
# 키워드 검색 결과를 보고 뺀 곳. 이름 앞부분만 같은 다른 장소다.
NOT_SAME_PLACE = {
    '3032487': '공릉호: 파주 공릉(왕릉)이 아니라 근처 저수지',
}


def collect_tour(book, log):
    """국내 여행지마다 관광지를 book에 넣고 비어 있는 영업시간을 채운다."""
    key = get_public_data_key()
    cities = [
        row for row in book.targets() if row['fields']['country_code'] == 'KR'
    ]
    if not cities:
        raise CollectError('국내 여행지가 없습니다. collect_places wikidata를 먼저 실행하세요.')

    counts = {'추가': 0, '중복': 0, '빠진 값': 0, '영업시간': 0}
    can_load_hours = True
    for index, city in enumerate(cities, 1):
        name = city['fields']['name']
        rows = load_city(key, name)
        _add_attractions(book, city, rows, counts)
        log(f'[{index}/{len(cities)}] {name}: {len(rows)}곳에서 고름')
        if can_load_hours:
            try:
                _fill_hours(key, book, city, rows, counts)
            except CollectError as error:
                # 하루 호출 수를 다 쓰면 관광지만 저장하고, 영업시간은 다음에 채운다.
                can_load_hours = False
                log(f'영업시간을 더 받지 못했습니다. 내일 다시 실행하면 이어서 채웁니다. ({error})')
    return counts


def collect_alerts(book, log, check_path=ALERT_CHECK_PATH):
    """해외 여행지에 나라의 여행경보 단계를 넣는다.

    나라의 일부 지역에만 경보가 있으면 alert_checks.json에 적어 둔 도시만 채운다.
    그 뒤에 외교부가 경보를 바꿨거나 적어 둔 것이 없으면 비워 둔다(확인 필요).
    """
    key = get_public_data_key()
    alerts = {}
    for row in _load_alerts(key):
        level = to_number(row.get('alarm_lvl'))
        if row.get('country_iso_alp2') and level is not None:
            alerts.setdefault(row['country_iso_alp2'], []).append(
                [int(level), row.get('region_ty') or '', (row.get('remark') or '').strip()]
            )
    checks = json.loads(check_path.read_text(encoding='utf-8'))['countries']

    unknown = []
    for row in book.targets():
        fields = row['fields']
        code = fields['country_code']
        if code == 'KR':
            continue
        found = alerts.get(code, [])
        check = checks.get(code, {})
        if found and all(kind == '전체' for _, kind, _ in found):
            fields['alert_level'] = max(level for level, _, _ in found)
        elif found and sorted(found) == sorted(check.get('alerts', [])):
            fields['alert_level'] = check['cities'].get(fields['name'])
        else:
            fields['alert_level'] = None
        if fields['alert_level'] is None:
            unknown.append(f'{fields["name"]}({code})')
    if unknown:
        log('단계를 정하지 못해 "확인 필요"로 둔 여행지: ' + ', '.join(unknown))


def collect_hours(book, log):
    """영업시간이 빈 국내 관광지를 TourAPI 키워드 검색으로 같은 곳을 찾아 채운다.

    collect_tour는 도시 목록에서 이름이 똑같은 곳만 찾아서, 이름이 조금 다른 곳
    (예: 창덕궁 → 창덕궁 인정문)을 놓친다. 이미 채운 곳은 건너뛰므로 다시 실행해도 된다.
    """
    key = get_public_data_key()
    cities = [
        row['fields']['name'] for row in book.destinations
        if row['fields']['country_code'] == 'KR'
    ]
    targets = {
        row['pk'] for row in book.targets() if row['fields']['country_code'] == 'KR'
    }
    places = [
        row['fields'] for row in book.attractions
        if row['fields']['destination'] in targets and not row['fields']['open_hours']
    ]
    log(f'영업시간이 빈 국내 관광지 {len(places)}곳')

    counts = {'채움': 0, '같은 곳 없음': 0, '영업시간 글 없음': 0}
    calls = 0
    for index, fields in enumerate(places):
        try:
            calls += 1
            rows = load_tour(key, 'searchKeyword2', {
                'keyword': fields['name'], 'numOfRows': KEYWORD_ROWS, 'pageNo': 1,
            })
            found = _same_place(fields, rows, cities)
            if not found:
                counts['같은 곳 없음'] += 1
                continue
            row, distance = found
            calls += 1
            fields['open_hours'] = _load_hours(key, row)
        except CollectError as error:
            # 하루 호출 수를 다 쓰면 여기까지 채운 것만 저장한다.
            counts['남은 곳'] = len(places) - index
            log(f'TourAPI를 더 부르지 못해 멈췄습니다. 내일 다시 실행하면 이어서 채웁니다. ({error})')
            break
        if fields['open_hours']:
            counts['채움'] += 1
            log(f'{fields["name"]} → {row["title"]} ({distance:.2f}km)')
        else:
            counts['영업시간 글 없음'] += 1
    log(f'TourAPI를 {calls}번 불렀습니다.')
    return counts


def load_city(key, name, **filters):
    """도시의 행정구역에 있는 장소를 모두 받는다. filters로 종류를 정할 수 있다."""
    if name not in TOUR_AREAS:
        raise CollectError(f'places/collectors/cities.py의 TOUR_AREAS에 {name}이 없습니다.')
    others = {
        code for city, codes in TOUR_AREAS.items() if city != name
        for code in codes.split()
    }
    rows = []
    for code in TOUR_AREAS[name].split():
        page = 1
        while True:
            params = {
                'lDongRegnCd': code[:2], 'arrange': 'R',
                'numOfRows': TOUR_PAGE_SIZE, 'pageNo': page, **filters,
            }
            if code[2:]:
                params['lDongSignguCd'] = code[2:]
            found = load_tour(key, 'areaBasedList2', params)
            rows += found
            if len(found) < TOUR_PAGE_SIZE:
                break
            page += 1
    # 인천을 조회하면 강화도 함께 나온다. 강화는 다른 여행지이므로 뺀다.
    return [
        {**row, 'title': _clean_title(row.get('title') or '')} for row in rows
        if f'{row.get("lDongRegnCd")}{row.get("lDongSignguCd")}' not in others
    ]


def _add_attractions(book, city, rows, counts):
    """분류마다 정한 수만큼 관광지를 넣는다. 이미 넣은 것도 수에 포함한다."""
    places = {}
    # 인기 순위를 알 수 없어, 사진이 있는 곳 가운데 먼저 등록된 곳부터 고른다.
    for row in sorted(rows, key=lambda r: (r.get('createdtime') or '', r['title'])):
        kind = _kind(row)
        if kind and row.get('firstimage'):
            places.setdefault(KIND_CATEGORY[kind], []).append({'category': kind, 'row': row})

    saved = [
        place['fields']['category'] for place in book.attractions
        if place['fields']['destination'] == city['pk']
        and place['fields']['source'] == TOUR_SOURCE
    ]
    for category in TOUR_KINDS:
        found = places.get(category, [])
        found.sort(key=lambda place: KIND_ORDER.index(place['category']))
        need = TOUR_PER_CATEGORY - saved.count(category)
        for place in pick_evenly(found, len(found)):
            if need <= 0:
                break
            row = place['row']
            latitude, longitude = to_number(row.get('mapy')), to_number(row.get('mapx'))
            if book.has_similar(row['title'], latitude, longitude):
                counts['중복'] += 1
                continue
            result = book.add_attraction(
                city['pk'],
                name=row['title'],
                category=category,
                address=f'{row.get("addr1") or ""} {row.get("addr2") or ""}'.strip(),
                latitude=latitude,
                longitude=longitude,
                image_url=row['firstimage'].replace('http://', 'https://', 1),
                source=TOUR_SOURCE,
                source_id=str(row.get('contentid') or ''),
            )
            counts[result] += 1
            if result == '추가':
                need -= 1


def _fill_hours(key, book, city, rows, counts):
    """영업시간이 비어 있는 관광지를 채운다. Wikidata 관광지는 같은 장소를 찾아 채운다."""
    rows = [row for row in rows if row.get('contenttypeid') in HOURS_FIELDS]
    by_id = {str(row['contentid']): row for row in rows}
    by_name = {}
    for row in rows:
        by_name.setdefault(plain_name(row['title']), []).append(row)

    for place in book.attractions:
        fields = place['fields']
        if fields['destination'] != city['pk'] or fields['open_hours']:
            continue
        if fields['source'] == TOUR_SOURCE:
            row = by_id.get(fields['source_id'])
        else:
            row = _nearest(fields, by_name.get(plain_name(fields['name']), []))
        if row:
            fields['open_hours'] = _load_hours(key, row)
            counts['영업시간'] += bool(fields['open_hours'])


def _nearest(fields, rows):
    """이름이 같은 곳 가운데 같은 장소로 볼 만큼 가까운 곳"""
    found = []
    for row in rows:
        latitude, longitude = to_number(row.get('mapy')), to_number(row.get('mapx'))
        if latitude is None or longitude is None:
            continue
        distance = distance_km(
            fields['latitude'], fields['longitude'], latitude, longitude
        )
        if distance <= SAME_PLACE_KM:
            found.append((distance, row['contentid'], row))
    return min(found)[2] if found else None


def _same_place(fields, rows, cities):
    """키워드 검색 결과에서 관광지와 같은 곳과 그 거리를 고른다. 없으면 None.

    이름이 똑같으면 SAME_NAME_KM, 결과 이름이 관광지 이름으로 시작하거나 끝나면
    SAME_PLACE_KM 안만 본다. 같은 이름, 앞뒤 일치 순이고 그다음은 가까운 순이다.
    """
    name = plain_name(fields['name'])
    found = []
    for row in rows:
        latitude, longitude = to_number(row.get('mapy')), to_number(row.get('mapx'))
        if row.get('contenttypeid') not in HOURS_FIELDS or None in (latitude, longitude):
            continue
        # 캠핑장은 레포츠(28)로도 나오지만 분류가 숙박(AC)이고, 영업시간 대신 입실·퇴실 시간이 있다.
        is_camping = (row.get('lclsSystm3') or '').startswith('AC')
        if is_camping or str(row.get('contentid')) in NOT_SAME_PLACE:
            continue
        titles = _keyword_titles(row.get('title') or '', cities)
        # '…코엑스몰점'처럼 큰 건물 안의 가게 지점은 그 건물이 아니다.
        if not titles or (titles[0].endswith('점') and not name.endswith('점')):
            continue
        distance = distance_km(fields['latitude'], fields['longitude'], latitude, longitude)
        if name in titles and distance <= SAME_NAME_KM:
            rank = 0
        elif distance <= SAME_PLACE_KM and any(
            title.startswith(name) or title.endswith(name) for title in titles
        ):
            rank = 1
        else:
            continue
        found.append((rank, distance, str(row.get('contentid')), row))
    if not found:
        return None
    best = min(found, key=lambda item: item[:3])
    return best[3], best[1]


def _keyword_titles(title, cities):
    """비교할 이름들. 괄호 부분을 떼고, 앞에 도시 이름이 붙었으면 뗀 이름도 더한다.

    '부산 자갈치시장(자갈치어시장)' → ['부산자갈치시장', '자갈치시장']
    관광지 이름에도 도시 이름이 붙은 곳(예: 여수 고락산성)이 있어서 뗀 이름만 쓰지 않는다.
    '서울랜드'처럼 도시 이름 뒤에 띄어쓰기가 없으면 이름의 일부이므로 떼지 않는다.
    """
    title = re.sub(r'\([^()]*\)|\[[^\[\]]*\]', ' ', title).strip()
    titles = [title]
    for city in cities:
        if title.startswith(f'{city} '):
            titles.append(title[len(city):])
            break
    return [name for name in map(plain_name, titles) if name]


def _load_hours(key, row):
    """'09:00~18:00'과 쉬는 날을 합친 글. 모르면 빈 문자열."""
    found = load_tour(key, 'detailIntro2', {
        'contentId': row['contentid'], 'contentTypeId': row['contenttypeid'],
        'numOfRows': 1, 'pageNo': 1,
    })
    hours, closed = (
        plain_text(found[0].get(field)) if found else ''
        for field in HOURS_FIELDS[row['contenttypeid']]
    )
    lines = [hours] if hours else []
    if closed:
        lines.append(f'쉬는 날: {closed}')
    return '\n'.join(lines)


def load_tour(key, operation, params):
    data = fetch_json(f'{TOUR_URL}/{operation}', {
        'serviceKey': key, 'MobileOS': 'ETC', 'MobileApp': 'Pumja',
        '_type': 'json', **params,
    })
    return _rows(data)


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


def _kind(row):
    """모을 종류면 그 코드를, 아니면 None을 돌려준다."""
    code = row.get('lclsSystm3') or ''
    if str(row.get('contentid')) in EXCLUDED_IDS:
        return None
    if any(word in row['title'] for word in EXCLUDED_WORDS):
        return None
    if code[:2] in ('EX', 'LS', 'NA', 'VE') and any(w in row['title'] for w in RIDE_WORDS):
        return 'RIDE'
    return next((code[:n] for n in (6, 4) if code[:n] in KIND_CATEGORY), None)


def _clean_title(title):
    """'경포대(강릉)', '양동마을 [유네스코 세계유산]'처럼 뒤에 붙은 설명을 뗀다."""
    short = re.sub(r'\s*(\([^()]*\)|\[[^\[\]]*\])\s*$', '', title.strip())
    return short or title.strip()


def plain_text(value):
    """<br> 같은 HTML을 없애고 줄을 정리한다."""
    text = re.sub(r'<br\s*/?>', '\n', value or '', flags=re.IGNORECASE)
    text = html.unescape(re.sub(r'<[^>]+>', '', text))
    # 여러 안내가 한 줄에 붙어 있는 곳이 많아 [제목], ※, '- ' 앞에서 줄을 나눈다.
    text = re.sub(r'(?<=\S)\s*(?=[\[※])|(?<=[\d)])(?=- [^\d\s])', '\n', text)
    lines = (re.sub(r'\s+', ' ', line).strip() for line in text.splitlines())
    return '\n'.join(line for line in lines if line)


def to_number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

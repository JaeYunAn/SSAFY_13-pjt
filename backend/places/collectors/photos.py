"""사진이 없는 관광지에 사진 주소를 채운다.

    python manage.py collect_places photos

1. 국내 관광지: TourAPI에서 관광지 둘레 2km 안의 장소를 받아, 이름이 같은 곳의 대표 사진을 쓴다.
   한국관광공사 사진(공공누리)이라 화면에 '한국관광공사'를 출처로 적는다.
2. 남은 곳: 관광지의 위키백과 문서 대표 사진 가운데 자유롭게 쓸 수 있는 위키미디어 공용 사진을 쓴다.
3. 그래도 없으면 비워 둔다. 화면에는 '사진 확인 필요'가 보인다.

사진이 있는 관광지는 건드리지 않으므로 여러 번 실행해도 된다.
TourAPI Key가 없거나 하루 호출 수(1,000건)를 넘으면 1을 건너뛰고 2만 한다.
"""
import re

from .common import CollectError, KeyMissing, fetch_json, get_public_data_key, plain_name
from .public_data import SAME_PLACE_KM, _clean_title, load_tour
from .wikidata import commons_photo_url

TOUR_RADIUS_M = SAME_PLACE_KM * 1000
TOUR_PAGE_SIZE = 1000
WIKIDATA_API = 'https://www.wikidata.org/w/api.php'
WIKIS = ('kowiki', 'enwiki', 'jawiki')  # 위키백과를 찾아보는 차례
BATCH = 50  # 위키 API가 한 번에 받는 문서 수
# 지도, 로고, 빈칸 그림은 관광지 사진이 아니므로 쓰지 않는다. 그런 그림은 대부분 svg나 png다.
PHOTO_ENDINGS = ('.jpg', '.jpeg')
NOT_PHOTO = re.compile(r'\b(map|logo|locator)\b|지도|위치도', re.IGNORECASE)


def collect(book, log):
    targets = {row['pk'] for row in book.targets()}
    missing = [
        row['fields'] for row in book.attractions
        if not row['fields']['image_url'] and row['fields']['destination'] in targets
    ]
    log(f'사진 없는 관광지 {len(missing)}곳')
    cities = {
        row['pk']: row['fields']['name']
        for row in book.destinations if row['fields']['country_code'] == 'KR'
    }
    counts = {'TourAPI': 0, '위키백과': 0}

    domestic = [fields for fields in missing if fields['destination'] in cities]
    if domestic:
        try:
            counts['TourAPI'] = _from_tour(domestic, cities)
        except KeyMissing as error:
            log(f'{error}\n국내 관광지도 위키백과에서만 찾습니다.')
        except CollectError as error:
            # 하루 호출 수를 다 쓰면 찾은 사진까지만 저장한다.
            log(f'TourAPI를 더 부르지 못했습니다. 내일 다시 실행하면 이어서 채웁니다. ({error})')
        log(f'TourAPI 사진 {counts["TourAPI"]}곳')

    missing = [fields for fields in missing if not fields['image_url']]
    try:
        counts['위키백과'] = _from_wikipedia(missing)
    except CollectError as error:
        log(f'위키백과 사진을 받지 못했습니다. ({error})')
    counts['남은 곳'] = sum(not fields['image_url'] for fields in missing)
    return counts


def same_name(name, title, city):
    """'송정해수욕장'과 '송정해변', '강릉중앙시장'과 '강릉 중앙시장'을 같은 이름으로 본다."""
    return _core_name(name, city) == _core_name(title, city)


def _core_name(name, city):
    name = plain_name(name).replace('해수욕장', '해변')
    city = plain_name(city)
    # '광주호'가 '호'만 남는 것처럼 너무 짧아지면 도시 이름을 떼지 않는다.
    if name.startswith(city) and len(name) - len(city) >= 2:
        name = name[len(city):]
    return name


def _from_tour(places, cities):
    """같은 이름이고 2km 안에 있는 TourAPI 장소의 사진을 쓴다. 가까운 곳부터 본다."""
    key = get_public_data_key()
    found = 0
    for fields in places:
        rows = load_tour(key, 'locationBasedList2', {
            'mapX': fields['longitude'], 'mapY': fields['latitude'],
            'radius': TOUR_RADIUS_M, 'arrange': 'E',
            'numOfRows': TOUR_PAGE_SIZE, 'pageNo': 1,
        })
        city = cities[fields['destination']]
        for row in rows:
            title = _clean_title(row.get('title') or '')
            if row.get('firstimage') and same_name(fields['name'], title, city):
                fields['image_url'] = row['firstimage'].replace('http://', 'https://', 1)
                found += 1
                break
    return found


def _from_wikipedia(places):
    """Wikidata에 연결된 위키백과 문서의 대표 사진. 자유 이용 사진만 받는다."""
    ids = [
        fields['source_id'] for fields in places
        if fields['source'] == 'Wikidata' and re.fullmatch(r'Q\d+', fields['source_id'] or '')
    ]
    links = _sitelinks(ids)
    photos = {}
    for wiki in WIKIS:
        wanted = {
            titles[wiki]: item for item, titles in links.items()
            if wiki in titles and item not in photos
        }
        for title, url in _lead_photos(wiki, list(wanted)).items():
            photos[wanted[title]] = url

    found = 0
    for fields in places:
        if fields['source_id'] in photos:
            fields['image_url'] = photos[fields['source_id']]
            found += 1
    return found


def _sitelinks(ids):
    """{'Q1': {'kowiki': '문서 제목', ...}}"""
    links = {}
    for start in range(0, len(ids), BATCH):
        data = fetch_json(WIKIDATA_API, {
            'action': 'wbgetentities', 'ids': '|'.join(ids[start:start + BATCH]),
            'props': 'sitelinks', 'sitefilter': '|'.join(WIKIS),
            'format': 'json', 'formatversion': 2,
        })
        for item, entity in (data.get('entities') or {}).items():
            titles = {wiki: link['title'] for wiki, link in (entity.get('sitelinks') or {}).items()}
            if titles:
                links[item] = titles
    return links


def _lead_photos(wiki, titles):
    """{'문서 제목': 사진 주소}. 위키미디어 공용에 있는 자유 이용 사진만 고른다."""
    photos = {}
    for start in range(0, len(titles), BATCH):
        asked = titles[start:start + BATCH]
        data = fetch_json(f'https://{wiki[:-4]}.wikipedia.org/w/api.php', {
            'action': 'query', 'prop': 'pageimages', 'piprop': 'original|name',
            'pilicense': 'free', 'titles': '|'.join(asked), 'redirects': 1,
            'format': 'json', 'formatversion': 2,
        })
        query = data.get('query') or {}
        # 위키백과는 제목을 고치거나(normalized) 다른 문서로 넘긴다(redirects). 처음 제목으로 되돌린다.
        moved = {
            change['to']: change['from']
            for change in (query.get('normalized') or []) + (query.get('redirects') or [])
        }
        for page in query.get('pages') or []:
            url = (page.get('original') or {}).get('source', '')
            name = page.get('pageimage') or ''
            if (
                '/wikipedia/commons/' not in url
                or not name.lower().endswith(PHOTO_ENDINGS)
                or NOT_PHOTO.search(name.replace('_', ' '))
            ):
                continue
            title = page.get('title')
            for _ in range(3):  # 고친 제목이 다시 넘겨지는 경우까지 본다.
                if title in asked:
                    break
                title = moved.get(title, title)
            if title in asked:
                photos[title] = commons_photo_url(url)
    return photos

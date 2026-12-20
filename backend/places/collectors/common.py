"""외부 데이터를 불러오고 fixture 파일에 모으는 공통 코드"""
import http.client
import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from places.models import Attraction

APP_DIR = Path(__file__).resolve().parent.parent
FIXTURE_PATH = APP_DIR / 'fixtures' / 'places.json'

USER_AGENT = 'Pumja/1.0'
TIMEOUT_SECONDS = 100
MAX_TRIES = 3
RETRY_WAIT_SECONDS = 5
MAX_WAIT_SECONDS = 180
SIMILAR_KM = 1  # 이름이 비슷한 관광지를 같은 곳으로 볼 거리


class CollectError(Exception):
    """수집에 실패했을 때. 메시지를 그대로 화면에 보여 준다."""


class KeyMissing(CollectError):
    """API Key가 없을 때"""


def get_public_data_key():
    key = os.getenv('PUBLIC_DATA_API_KEY', '').strip()
    if not key:
        raise KeyMissing(
            'API Key가 없어서 수집하지 않았습니다.\n'
            '1. 공공데이터포털(https://www.data.go.kr)에서 활용 신청을 합니다.\n'
            '2. backend/.env의 PUBLIC_DATA_API_KEY에 발급받은 Key를 적습니다.\n'
            '3. 이 명령을 다시 실행합니다.'
        )
    # 포털은 인코딩된 Key와 디코딩된 Key를 모두 준다. 어느 쪽을 넣어도 되게 한다.
    return urllib.parse.unquote(key)


def fetch_json(url, params, post=False):
    """JSON을 받아 온다. 실패하면 몇 번 더 시도한다."""
    # 주소에 Key가 들어갈 수 있으므로 오류 메시지에는 서버 이름만 적는다.
    host = urllib.parse.urlsplit(url).netloc
    query = urllib.parse.urlencode(params)
    headers = {'User-Agent': USER_AGENT, 'Accept': 'application/json'}
    if post:
        request = urllib.request.Request(url, query.encode(), headers)
    else:
        request = urllib.request.Request(f'{url}?{query}', headers=headers)

    reason = ''
    for attempt in range(1, MAX_TRIES + 1):
        wait = RETRY_WAIT_SECONDS * attempt
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                return json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as error:
            reason = f'HTTP {error.code}'
            # 429(너무 많이 호출함)면 서버가 알려 준 만큼 기다린다.
            if (seconds := error.headers.get('Retry-After') or '').isdecimal():
                wait = min(int(seconds), MAX_WAIT_SECONDS)
        except (OSError, http.client.HTTPException) as error:
            reason = type(error).__name__
        except ValueError:
            reason = '응답이 JSON이 아닙니다 (Key가 맞는지 확인하세요)'
        if attempt < MAX_TRIES:
            time.sleep(wait)
    raise CollectError(f'{host} 호출에 {MAX_TRIES}번 실패했습니다: {reason}')


def distance_km(lat1, lng1, lat2, lng2):
    """두 좌표 사이의 직선 거리"""
    lat1, lng1, lat2, lng2 = map(math.radians, (lat1, lng1, lat2, lng2))
    half = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 6371 * 2 * math.asin(math.sqrt(half))


def load_record(path):
    """data 폴더에 남긴 출처·기준 기록. 없으면 빈 dict"""
    path = Path(path)
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def plain_name(name):
    """띄어쓰기와 대소문자가 달라도 같은 이름인지 비교하기 위한 이름"""
    return name.replace(' ', '').lower()


def pick_evenly(items, limit):
    """분류가 한쪽으로 몰리지 않게 분류마다 하나씩 돌아가며 고른다.

    items는 먼저 고를 순서로 정렬되어 있어야 한다.
    """
    groups = {}
    for item in items:
        groups.setdefault(item['category'], []).append(item)
    picked = []
    while groups and len(picked) < limit:
        for category in list(groups):
            picked.append(groups[category].pop(0))
            if not groups[category]:
                del groups[category]
    return picked[:limit]


class PlaceBook:
    """fixture 파일의 여행지와 관광지 모음

    이미 있는 데이터의 번호(pk)는 바꾸지 않는다. 그래야 loaddata를 다시 해도
    회원의 여행과 관심 목록이 그대로 이어진다.
    only에 여행지 이름을 주면 그 여행지만 모으고, 다른 여행지의 값은 건드리지 않는다.
    """

    def __init__(self, path=FIXTURE_PATH, only=None):
        self.path = Path(path)
        self.only = set(only or ())
        self.destinations = []
        self.attractions = []
        if self.path.exists():
            for row in json.loads(self.path.read_text(encoding='utf-8')):
                if row['model'] == 'places.destination':
                    self.destinations.append(row)
                else:
                    self.attractions.append(row)
        self._ids = {
            (row['fields']['source'], row['fields']['source_id'])
            for row in self.attractions
        }
        self._names = {
            (row['fields']['destination'], plain_name(row['fields']['name']))
            for row in self.attractions
        }

    def targets(self):
        """모을 여행지. only로 고른 여행지가 있으면 그 여행지만"""
        return [
            row for row in self.destinations
            if not self.only or row['fields']['name'] in self.only
        ]

    @staticmethod
    def _next_pk(rows):
        return max((row['pk'] for row in rows), default=0) + 1

    def set_destination(self, name, country_code, **fields):
        """여행지를 추가하거나, 이미 있으면 받은 값만 바꾼다."""
        for row in self.destinations:
            saved = row['fields']
            if (saved['name'], saved['country_code']) == (name, country_code):
                saved.update(fields)
                return row
        row = {
            'model': 'places.destination',
            'pk': self._next_pk(self.destinations),
            'fields': {
                'name': name, 'country_code': country_code,
                'latitude': None, 'longitude': None, 'image_url': '',
                'alert_level': None, 'daily_cost': None,
                'best_months': [], 'tags': [],
                'water': None, 'toilet': None, 'internet': None,
                **fields,
            },
        }
        self.destinations.append(row)
        return row

    def add_attraction(self, destination_pk, **fields):
        """관광지를 추가하고 결과를 '추가', '중복', '빠진 값' 중 하나로 알려 준다."""
        required = ('name', 'category', 'source', 'source_id')
        if any(not fields.get(key) for key in required):
            return '빠진 값'
        if fields.get('latitude') is None or fields.get('longitude') is None:
            return '빠진 값'
        source_key = (fields['source'], fields['source_id'])
        name_key = (destination_pk, plain_name(fields['name']))
        if source_key in self._ids or name_key in self._names:
            return '중복'
        self._ids.add(source_key)
        self._names.add(name_key)
        self.attractions.append({
            'model': 'places.attraction',
            'pk': self._next_pk(self.attractions),
            'fields': {
                'destination': destination_pk, 'address': '', 'open_hours': '',
                'image_url': '', **fields,
            },
        })
        return '추가'

    def has_similar(self, name, latitude, longitude):
        """이름이 서로 포함되는 가까운 관광지가 있는지 확인한다.

        '해운대'와 '해운대해수욕장'처럼 출처마다 이름이 조금씩 다르기 때문이다.
        """
        if not name or latitude is None or longitude is None:
            return False
        name = plain_name(name)
        for row in self.attractions:
            saved = row['fields']
            saved_name = plain_name(saved['name'])
            if (name in saved_name or saved_name in name) and distance_km(
                latitude, longitude, saved['latitude'], saved['longitude']
            ) <= SIMILAR_KM:
                return True
        return False

    def update_tags(self):
        """도시에 있는 관광지 분류로 여행지의 목적 태그를 만든다."""
        for row in self.destinations:
            found = {
                place['fields']['category'] for place in self.attractions
                if place['fields']['destination'] == row['pk']
            }
            row['fields']['tags'] = [c for c in Attraction.CATEGORIES if c in found]

    def save(self):
        self.update_tags()
        rows = self.destinations + self.attractions
        text = json.dumps(rows, ensure_ascii=False, indent=2)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(text + '\n', encoding='utf-8', newline='\n')

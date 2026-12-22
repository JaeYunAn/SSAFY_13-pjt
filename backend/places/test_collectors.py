"""데이터 수집 테스트. 인터넷에 연결하지 않고 가짜 응답을 쓴다."""
import collections
import io
import json
import tempfile
import urllib.error
from pathlib import Path
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase

from .collectors import (
    candidates, climate, common, photos, public_data, travel_costs, wikidata, worldbank,
)
from .collectors.cities import CITIES, TOUR_AREAS
from .models import Attraction, Destination


def place(name='해운대해수욕장', **fields):
    return {
        'name': name, 'category': '자연', 'latitude': 35.1, 'longitude': 129.1,
        'source': 'Wikidata', 'source_id': name, **fields,
    }


class BookTestCase(SimpleTestCase):
    """임시 폴더에 fixture 파일을 만드는 테스트"""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'places.json'
        self.book = common.PlaceBook(self.path)

    def add_city(self, name='부산', country_code='KR'):
        return self.book.set_destination(
            name, country_code, latitude=35.18, longitude=129.07
        )


class PlaceBookTests(BookTestCase):
    def test_skips_missing_values(self):
        pk = self.add_city()['pk']
        self.assertEqual(self.book.add_attraction(pk, **place(name='')), '빠진 값')
        self.assertEqual(
            self.book.add_attraction(pk, **place(latitude=None)), '빠진 값'
        )
        self.assertEqual(self.book.attractions, [])

    def test_skips_duplicates(self):
        busan, osaka = self.add_city()['pk'], self.add_city('오사카', 'JP')['pk']
        self.assertEqual(self.book.add_attraction(busan, **place()), '추가')
        # 출처 번호가 같으면 다른 도시여도 중복
        self.assertEqual(self.book.add_attraction(osaka, **place()), '중복')
        # 출처가 달라도 같은 도시에 이름이 같으면 중복
        same = place('해운대 해수욕장', source='TourAPI', source_id='1')
        self.assertEqual(self.book.add_attraction(busan, **same), '중복')
        # 다른 도시의 같은 이름은 다른 곳
        self.assertEqual(self.book.add_attraction(osaka, **same), '추가')

    def test_numbers_stay_the_same_after_collecting_again(self):
        pk = self.add_city()['pk']
        self.book.add_attraction(pk, **place())
        self.book.save()

        again = common.PlaceBook(self.path)
        again.set_destination('대구', 'KR', latitude=35.8, longitude=128.6)
        busan = again.set_destination('부산', 'KR', water=99)
        again.add_attraction(pk, **place())
        again.add_attraction(pk, **place('범어사'))

        self.assertEqual(busan['pk'], pk)
        self.assertEqual(busan['fields']['water'], 99)
        self.assertEqual(busan['fields']['latitude'], 35.18)
        self.assertEqual(
            [(row['pk'], row['fields']['name']) for row in again.attractions],
            [(1, '해운대해수욕장'), (2, '범어사')],
        )

    def test_tags_come_from_categories(self):
        busan, empty = self.add_city(), self.add_city('오사카', 'JP')
        self.book.add_attraction(busan['pk'], **place('산'))
        self.book.add_attraction(busan['pk'], **place('절', category='문화'))
        self.book.add_attraction(busan['pk'], **place('바다'))
        self.book.save()
        self.assertEqual(busan['fields']['tags'], ['자연', '문화'])
        self.assertEqual(empty['fields']['tags'], [])

    def test_pick_evenly(self):
        items = [{'category': '문화', 'no': n} for n in range(5)]
        items.append({'category': '자연', 'no': 9})
        picked = common.pick_evenly(items, 3)
        self.assertEqual([item['no'] for item in picked], [0, 9, 1])
        self.assertEqual(len(common.pick_evenly(items, 99)), 6)
        self.assertEqual(common.pick_evenly([], 3), [])


class FetchTests(SimpleTestCase):
    def setUp(self):
        patcher = patch.object(common, 'RETRY_WAIT_SECONDS', 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_tries_again(self):
        responses = [TimeoutError(), io.BytesIO(b'{"ok": 1}')]
        with patch('urllib.request.urlopen', side_effect=responses) as urlopen:
            self.assertEqual(common.fetch_json('https://a.kr/b', {}), {'ok': 1})
        self.assertEqual(urlopen.call_count, 2)

    def test_waits_when_called_too_often(self):
        busy = urllib.error.HTTPError(
            'https://a.kr/b', 429, '', {'Retry-After': '60'}, None
        )
        with (
            patch('urllib.request.urlopen', side_effect=[busy, io.BytesIO(b'{}')]),
            patch('time.sleep') as sleep,
        ):
            common.fetch_json('https://a.kr/b', {})
        sleep.assert_called_once_with(60)

    def test_error_does_not_show_key(self):
        error = urllib.error.HTTPError('https://a.kr/b?key=SECRET', 500, '', {}, None)
        with patch('urllib.request.urlopen', side_effect=error) as urlopen:
            with self.assertRaises(common.CollectError) as caught:
                common.fetch_json('https://a.kr/b', {'key': 'SECRET'})
        self.assertEqual(urlopen.call_count, common.MAX_TRIES)
        self.assertNotIn('SECRET', str(caught.exception))

    def test_not_json(self):
        with patch('urllib.request.urlopen', side_effect=lambda *a, **k: io.BytesIO(b'<xml/>')):
            with self.assertRaises(common.CollectError):
                common.fetch_json('https://a.kr/b', {})


class WikidataTests(BookTestCase):
    CITY = {
        'pk': 1, 'name': '부산', 'wikidata_id': 'Q16520', 'radius': 20,
        'country_code': 'KR',
        'latitude': 35.18, 'longitude': 129.07,
    }

    @staticmethod
    def answer(rows):
        return {'results': {'bindings': [
            {key: {'value': value} for key, value in row.items()} for row in rows
        ]}}

    @staticmethod
    def entity(number):
        return f'http://www.wikidata.org/entity/{number}'

    def near(self, number, name, *kinds, links=9):
        """주변 장소 응답. 종류가 여러 개면 여러 줄로 온다."""
        return [
            {
                'item': self.entity(number), 'name': name, 'links': str(links),
                'xy': 'Point(129.16 35.15)', 'kind': self.entity(kind),
            }
            for kind in kinds
        ]

    def collect(self, cities, *answers, logs=None):
        """가짜 응답을 차례로 돌려주며 수집한다."""
        for city in cities:
            self.add_city(city['name'])
        with (
            patch.object(wikidata, '_load_cities', return_value=cities),
            patch.object(wikidata, 'fetch_json', side_effect=answers),
            patch.object(wikidata, 'WAIT_SECONDS', 0),
            patch.object(wikidata, 'ENOUGH_PLACES', 0),
        ):
            return wikidata.collect(self.book, (logs if logs is not None else []).append)

    def test_collect(self):
        nearby = self.answer([
            *self.near('Q1', '해변', 'Q40080'),
            *self.near('Q2', '지하철역', 'Q928830'),
            *self.near('Q3', '사라진 절', 'Q5393308', 'Q19860854'),
            *self.near('Q4', '문 닫은 시장', 'Q132510'),
            *self.near('Q5', '공원 속 박물관 (부산)', 'Q22698', 'Q33506'),
            *self.near('Q6', '다른 나라 산', 'Q8502'),
            *self.near('Q17047405', '옥포랜드', 'Q194195'),
        ])
        details = self.answer([
            {'item': self.entity('Q1'), 'area': '해운대구',
             'image': 'http://commons.wikimedia.org/wiki/Special:FilePath/A%20B.jpg'},
            {'item': self.entity('Q4'), 'end': '1990-01-01'},
            {'item': self.entity('Q5'), 'street': '부산 남구 공원로 1', 'area': '남구'},
            {'item': self.entity('Q6'), 'country': 'JP'},
        ])
        counts = self.collect([self.CITY], nearby, details)

        # 지하철역, 사라진 절, 문 닫은 시장, 다른 나라, 빼기로 한 곳은 빠진다.
        self.assertEqual(counts['추가'], 2)
        places = {row['fields']['name']: row['fields'] for row in self.book.attractions}
        self.assertEqual(set(places), {'해변', '공원 속 박물관'})
        beach = places['해변']
        self.assertEqual(beach['category'], '자연')
        self.assertEqual((beach['latitude'], beach['longitude']), (35.15, 129.16))
        self.assertEqual(beach['address'], '해운대구')
        self.assertEqual(places['공원 속 박물관']['address'], '부산 남구 공원로 1')
        self.assertEqual(beach['source'], 'Wikidata')
        self.assertEqual(beach['source_id'], 'Q1')
        self.assertEqual(
            beach['image_url'],
            'https://commons.wikimedia.org/wiki/Special:FilePath/A%20B.jpg?width=800',
        )
        # 종류가 둘이면 먼저 볼 분류(문화)를 따른다.
        self.assertEqual(places['공원 속 박물관']['category'], '문화')
        self.assertEqual(places['공원 속 박물관']['image_url'], '')
        self.assertEqual(places['공원 속 박물관']['open_hours'], '')

    def test_place_goes_to_the_nearest_city(self):
        far = {**self.CITY, 'pk': 2, 'name': '대구', 'latitude': 35.8, 'longitude': 128.6}
        nearby = self.answer(self.near('Q1', '해변', 'Q40080'))
        for cities, number in (([self.CITY, far], 1), ([far, self.CITY], 2)):
            self.book = common.PlaceBook(self.path)
            cities = [{**city, 'pk': no} for no, city in enumerate(cities, 1)]
            self.collect(cities, nearby, nearby, self.answer([]))
            found = [row['fields']['destination'] for row in self.book.attractions]
            self.assertEqual(found, [number])

    def test_popular_places_first(self):
        nearby = self.answer([
            row for no in range(1, 41)
            for row in self.near(f'Q{no}', f'산 {no}', 'Q8502', links=no)
        ])
        self.collect([self.CITY], nearby, self.answer([]))
        names = [row['fields']['name'] for row in self.book.attractions]
        self.assertEqual(len(names), wikidata.MAX_PER_CITY)
        self.assertEqual(names[0], '산 40')

    def test_small_city_is_searched_more_widely(self):
        with patch.object(wikidata, 'fetch_json', return_value=self.answer([])) as fetch:
            wikidata._find_places(self.CITY, 1)
        self.assertIn('?links >= 1', fetch.call_args.args[1]['query'])

        near = [{'source_id': f'Q{no}', 'name': f'산 {no}', 'category': '자연',
                 'links': 1, 'latitude': 35.1, 'longitude': 129.1} for no in range(3)]
        with (
            patch.object(wikidata, '_load_cities', return_value=[self.CITY]),
            patch.object(wikidata, '_find_places', side_effect=[near[:1], near]) as find,
            patch.object(wikidata, 'fetch_json', return_value=self.answer([])),
            patch.object(wikidata, 'WAIT_SECONDS', 0),
        ):
            counts = wikidata.collect(self.book, lambda text: None)
        self.assertEqual([call.args[1] for call in find.call_args_list], [3, 1])
        self.assertEqual(counts['추가'], 3)

    def test_picked_places_are_added_without_collecting_again(self):
        shanghai = self.add_city('상하이', 'CN')
        self.book.add_attraction(shanghai['pk'], **place('예원', source_id='Q1'))
        picked = {
            'Q10': ('상하이', '문화', '와이탄'),
            'Q11': ('상하이', '쇼핑', '닫은 거리'),
            'Q12': ('도쿄', '문화', '없는 도시의 곳'),
        }
        points = self.answer([
            {'item': self.entity('Q10'), 'xy': 'Point(121.486 31.238)'},
            {'item': self.entity('Q11'), 'xy': 'Point(121.47 31.22)'},
        ])
        details = self.answer([
            {'item': self.entity('Q10'), 'area': '상하이', 'country': 'CN',
             'image': 'http://commons.wikimedia.org/wiki/Special:FilePath/Bund.jpg'},
            {'item': self.entity('Q11'), 'closed': '2020-01-01'},
        ])
        logs = []
        with (
            patch.object(wikidata, 'PICKED', picked),
            patch.object(wikidata, 'fetch_json', side_effect=[points, details]) as fetch,
            patch.object(wikidata, 'WAIT_SECONDS', 0),
        ):
            counts = wikidata.collect_picked(self.book, logs.append)
        # 주변 장소는 다시 찾지 않고, 고른 곳의 좌표와 사진만 묻는다.
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(counts, {'추가': 1, '중복': 0, '빠진 값': 0})
        self.assertIn('닫은 거리: 문을 닫았거나 나라가 달라 넣지 않습니다.', logs)
        rows = {row['fields']['name']: row['fields'] for row in self.book.attractions}
        self.assertEqual(set(rows), {'예원', '와이탄'})
        bund = rows['와이탄']
        self.assertEqual(
            (bund['category'], bund['address'], bund['source_id']), ('문화', '상하이', 'Q10')
        )
        self.assertEqual((bund['latitude'], bund['longitude']), (31.238, 121.486))
        self.assertTrue(bund['image_url'].endswith('Bund.jpg?width=800'))

        # 다시 실행해도 같은 곳을 두 번 넣지 않는다.
        with (
            patch.object(wikidata, 'PICKED', picked),
            patch.object(wikidata, 'fetch_json', side_effect=[points, details]),
            patch.object(wikidata, 'WAIT_SECONDS', 0),
        ):
            self.assertEqual(wikidata.collect_picked(self.book, logs.append)['중복'], 1)

    def test_picked_places_are_not_counted_in_the_limit(self):
        nearby = self.answer([
            *self.near('Q1', '해변', 'Q40080'),
            *self.near('Q27967278', '임시정부 유적지', 'Q10300916'),
        ])
        with patch.object(wikidata, 'fetch_json', return_value=nearby):
            found = wikidata._find_places(self.CITY, 1)
        self.assertEqual([p['source_id'] for p in found], ['Q1'])

    def test_one_failed_city_does_not_stop_the_rest(self):
        logs = []
        other = {**self.CITY, 'pk': 2, 'name': '대구'}
        counts = self.collect(
            [self.CITY, other],
            common.CollectError('실패'),
            self.answer(self.near('Q1', '해변', 'Q40080')),
            self.answer([]),
            logs=logs,
        )
        self.assertEqual(counts['추가'], 1)
        self.assertIn('실패한 여행지: 부산', logs)


class WorldBankTests(BookTestCase):
    def test_country_without_data_stays_empty(self):
        self.add_city()
        self.add_city('타이베이', 'TW')
        answer = [{}, [
            {'country': {'id': 'KR'}, 'date': '2024', 'value': 98.6},
            {'country': {'id': 'TW'}, 'date': '2024', 'value': None},
        ]]
        record = self.path.parent / 'indicators.json'
        with patch.object(worldbank, 'fetch_json', return_value=answer):
            worldbank.collect(self.book, lambda text: None, record)
        busan, taipei = (row['fields'] for row in self.book.destinations)
        self.assertEqual((busan['water'], busan['toilet'], busan['internet']), (99, 99, 99))
        self.assertIsNone(taipei['water'])
        saved = json.loads(record.read_text(encoding='utf-8'))
        self.assertEqual(saved['indicators']['water']['countries']['KR']['year'], 2024)


class ClimateTests(BookTestCase):
    PLEASANT = (24, 50, 0, 15, 1)  # 최고 기온, 습도, 강수량, 구름, 바람
    STORMY = (40, 90, 80, 100, 25)

    def answer(self, good_months):
        """매달 1일의 날씨. good_months는 날씨가 좋은 달이다."""
        weather = {name: {} for name in climate.WEATHER}
        for month in range(1, 13):
            values = self.PLEASANT if month in good_months else self.STORMY
            for name, value in zip(climate.WEATHER, values):
                weather[name][f'2025{month:02}01'] = value
        return {
            'properties': {'parameter': weather},
            'header': {'fill_value': -999.0, 'api': {'name': 'POWER', 'version': 'v1'}},
        }

    def collect(self, answer):
        record = self.path.parent / 'climate.json'
        with patch.object(climate, 'fetch_json', return_value=answer) as fetch:
            climate.collect(self.book, lambda text: None, record)
        return json.loads(record.read_text(encoding='utf-8')), fetch

    def test_collect(self):
        fields = self.add_city()['fields']
        record, fetch = self.collect(self.answer([4, 10]))
        self.assertEqual(fields['best_months'], [4, 10])
        self.assertEqual(len(record['scores']['부산(KR)'].split()), 12)
        self.assertEqual(fetch.call_args.args[1]['latitude'], 35.18)

    def test_day_score(self):
        # 4 × 더위·추위 + 2 × 구름 + 3 × 비 + 바람
        self.assertEqual(climate.day_score(*self.PLEASANT), 4 * 9 + 20 + 30 + 10)
        self.assertEqual(climate.day_score(*self.STORMY), 0 + 2 - 3 - 10)
        # 같은 기온이라도 습하면 더 덥게 느낀다.
        self.assertGreater(
            climate.day_score(33, 30, 0, 15, 1), climate.day_score(33, 90, 0, 15, 1)
        )

    def test_best_months(self):
        mild = [20] * 12
        self.assertEqual(climate.best_months([69, 70, 71] + [10] * 9, mild), [2, 3])
        # 매우 좋은 달이 없으면 가장 나은 달을 고른다.
        self.assertEqual(climate.best_months([60, 65, 65] + [10] * 9, mild), [2, 3])
        # 폭염인 달은 점수가 높아도 뺀다.
        self.assertEqual(
            climate.best_months([80, 90, 75] + [10] * 9, [20, 35] + [20] * 10), [1, 3]
        )
        self.assertEqual(climate.best_months([90] * 12, [40] * 12), [])

    def test_missing_days_are_skipped(self):
        fields = self.add_city()['fields']
        answer = self.answer([4])
        for name in climate.WEATHER:
            answer['properties']['parameter'][name]['20250402'] = -999.0
        self.collect(answer)
        self.assertEqual(fields['best_months'], [4])

    def test_strange_answer(self):
        fields = self.add_city()['fields']
        empty = self.answer([4])
        for values in empty['properties']['parameter'].values():
            del values['20251201']
        for answer in (None, {}, [], {'properties': None}, empty):
            with self.assertRaises(common.CollectError):
                self.collect(answer)
        self.assertEqual(fields['best_months'], [])


class TravelCostTests(BookTestCase):
    def collect(self, rows):
        record = self.path.parent / 'travel_costs.json'
        logs = []
        with patch.object(worldbank, 'fetch_json', return_value=[{}, rows]):
            travel_costs.collect(self.book, logs.append, record)
        return json.loads(record.read_text(encoding='utf-8')), logs

    RATE = {'country': {'id': 'KR'}, 'value': 1000, 'date': '2025'}

    def test_collect(self):
        for name, code in (('서울', 'KR'), ('부산', 'KR'), ('경주', 'KR'), ('도쿄', 'JP'),
                           ('오사카', 'JP'), ('다낭', 'VN'), ('어딘가', 'XX')):
            self.add_city(name, code)
        record, logs = self.collect([self.RATE])
        costs = {
            row['fields']['name']: row['fields']['daily_cost']
            for row in self.book.destinations
        }
        self.assertEqual(costs, {
            '서울': 150_000, '부산': 130_000, '경주': 120_000,
            # 도쿄만 가 등급, 일본의 다른 도시는 나 등급
            '도쿄': 287_000, '오사카': 226_000, '다낭': 148_000,
            # 등급을 모르면 지어내지 않고 비워 둔다.
            '어딘가': None,
        })
        self.assertIn('어딘가(XX)', logs[-1])
        self.assertEqual(record['exchange_rate']['year'], 2025)

    def test_no_exchange_rate(self):
        fields = self.add_city()['fields']
        with self.assertRaises(common.CollectError):
            self.collect([{**self.RATE, 'country': {'id': 'JP'}}])
        self.assertIsNone(fields['daily_cost'])

    def test_every_country_has_a_grade(self):
        for name, code, *_ in CITIES:
            self.assertIsNotNone(travel_costs.daily_cost(name, code, 1000), name)
        # 목록에서 빠진 도시를 적어 두지 않았는지 확인한다.
        names = {name for name, *_ in CITIES}
        listed = {*travel_costs.CITY_GRADES, *travel_costs.KOREA_CITY_LODGING}
        self.assertEqual(listed - names, set())


@patch.dict('os.environ', {'PUBLIC_DATA_API_KEY': 'test%2Bkey'})
class PublicDataTests(BookTestCase):
    @staticmethod
    def answer(rows):
        return {'response': {
            'header': {'resultCode': '0000'},
            'body': {'items': {'item': rows} if rows else ''},
        }}

    @staticmethod
    def spot(number, title, **fields):
        return {
            'contentid': number, 'contenttypeid': '12', 'title': title,
            'addr1': '부산 해운대구', 'addr2': '', 'mapx': '129.1', 'mapy': '35.1',
            'firstimage': 'https://tong.visitkorea.or.kr/a.jpg',
            'lclsSystm3': 'NA020900', 'lDongRegnCd': '26', 'lDongSignguCd': '350',
            'createdtime': f'2020{number:0>4}', **fields,
        }

    def collect_tour(self, rows, hours=None, logs=None):
        """가짜 목록과 영업시간을 돌려주며 수집한다. 부른 주소의 끝 이름도 돌려준다."""
        calls = []

        def fake(url, params):
            self.assertEqual(params['serviceKey'], 'test+key')
            calls.append(url.rsplit('/', 1)[1])
            if calls[-1] == 'areaBasedList2':
                return self.answer(rows)
            found = (hours or {}).get(params['contentId'], {})
            if isinstance(found, Exception):
                raise found
            return self.answer([found] if found else [])

        with patch.object(public_data, 'fetch_json', side_effect=fake):
            counts = public_data.collect_tour(
                self.book, (logs if logs is not None else []).append
            )
        return counts, calls

    def names(self):
        return [row['fields']['name'] for row in self.book.attractions]

    def test_collect_tour(self):
        self.add_city()
        self.add_city('오사카', 'JP')
        counts, calls = self.collect_tour([
            self.spot('1', '바닷가(부산)'),
            self.spot('2', '바닷가 [국가지질공원]'),                # 같은 곳
            self.spot('3', '좌표 없는 산', mapx=''),
            self.spot('4', '편의점', lclsSystm3='SH040300'),       # 사후면세점
            self.spot('5', '펜션', lclsSystm3='AC030100'),
            self.spot('6', '사진 없는 산', firstimage=''),
            self.spot('7', '시민체육공원', lclsSystm3='VE030500'),
            self.spot('8', '언덕 모노레일', lclsSystm3='EX070200', mapy='35.3'),
            self.spot('9', '홍보관', lclsSystm3='EX070200', mapy='35.4'),
        ])
        # 목록은 국내 도시만 부르고, 영업시간은 넣은 관광지만 부른다.
        self.assertEqual(calls, ['areaBasedList2', 'detailIntro2', 'detailIntro2'])
        self.assertEqual(counts, {'추가': 2, '중복': 1, '빠진 값': 1, '영업시간': 0})
        self.assertEqual(self.names(), ['바닷가', '언덕 모노레일'])
        fields = self.book.attractions[0]['fields']
        self.assertEqual(fields['category'], '자연')
        self.assertEqual((fields['latitude'], fields['longitude']), (35.1, 129.1))
        self.assertEqual((fields['source'], fields['source_id']), ('TourAPI', '1'))
        self.assertEqual(fields['open_hours'], '')
        self.assertEqual(self.book.attractions[1]['fields']['category'], '활동')

    def test_tour_limit_and_order(self):
        self.add_city()
        rows = [
            self.spot(f'{no}', f'산 {no}번지', lclsSystm3='NA010100', mapy=f'35.{no}')
            for no in (25, 24, 23, 22, 21)
        ]
        rows.append(self.spot('99', '큰 바다', mapy='35.99'))
        self.collect_tour(rows)
        # 종류를 번갈아 가며 먼저 등록된 곳부터 고른다.
        self.assertEqual(self.names(), ['큰 바다', '산 21번지', '산 22번지', '산 23번지'])
        # 다시 모아도 정한 수를 넘지 않는다.
        counts, _ = self.collect_tour(rows)
        self.assertEqual(counts['추가'], 0)
        self.assertEqual(len(self.book.attractions), 4)

    def test_tour_skips_another_destination(self):
        self.add_city('인천')
        self.collect_tour([
            self.spot('1', '인천 바다', lDongRegnCd='28', lDongSignguCd='110'),
            self.spot('2', '강화 바다', lDongRegnCd='28', lDongSignguCd='710', mapy='36'),
        ])
        self.assertEqual(self.names(), ['인천 바다'])

    def test_tour_skips_place_from_another_source(self):
        pk = self.add_city()['pk']
        self.book.add_attraction(pk, **place('해운대'))
        rows = [self.spot('1', '해운대 해수욕장'), self.spot('2', '먼 해운대', mapy='36')]
        counts, _ = self.collect_tour(rows)
        self.assertEqual(counts['중복'], 1)
        self.assertEqual(self.names(), ['해운대', '먼 해운대'])

    def test_tour_hours(self):
        pk = self.add_city()['pk']
        self.book.add_attraction(pk, **place('국립 박물관'))
        counts, _ = self.collect_tour([
            self.spot('1', '국립박물관', contenttypeid='14', firstimage=''),
            self.spot('2', '국립박물관', contenttypeid='14', firstimage='', mapy='36'),
            self.spot('3', '바닷가', mapy='35.5'),
        ], hours={
            '1': {
                'usetimeculture': ' 09:00~18:00<br />\n입장 마감 &lt;17:00&gt;',
                'restdateculture': '매주 <b>월요일</b>※ 전화 문의',
            },
            '3': {'usetime': '', 'restdate': '연중무휴'},
        })
        self.assertEqual(counts['영업시간'], 2)
        hours = [row['fields']['open_hours'] for row in self.book.attractions]
        # Wikidata에서 모은 곳도 같은 장소면 채운다.
        self.assertEqual(hours, [
            '09:00~18:00\n입장 마감 <17:00>\n쉬는 날: 매주 월요일\n※ 전화 문의',
            '쉬는 날: 연중무휴',
        ])

    def test_hours_are_split_into_lines(self):
        text = '[여름]09:00~18:00[겨울] 09:00- 17:00※ 문의- 매주 월(1일)- 공휴일 10:00 - 12:00'
        self.assertEqual(public_data.plain_text(text), '\n'.join([
            '[여름]09:00~18:00', '[겨울] 09:00- 17:00', '※ 문의- 매주 월(1일)',
            '- 공휴일 10:00 - 12:00',
        ]))
        self.assertEqual(public_data.plain_text(None), '')

    def test_tour_saves_places_when_hours_fail(self):
        self.add_city()
        self.add_city('대구')
        logs = []
        counts, calls = self.collect_tour(
            [self.spot('1', '바닷가', lDongRegnCd='26')],
            hours={'1': common.CollectError('하루 호출 수를 넘음')}, logs=logs,
        )
        self.assertEqual(counts['추가'], 1)
        # 한 번 실패하면 남은 도시의 영업시간은 부르지 않는다.
        self.assertEqual(calls.count('detailIntro2'), 1)
        self.assertEqual(calls.count('areaBasedList2'), 2)
        self.assertTrue(any('내일 다시' in text for text in logs))

    def collect_hours(self, search, hours=None, logs=None):
        """search: 검색어별 키워드 검색 결과, hours: 장소 번호별 영업시간. 가짜 응답을 쓴다."""
        calls = []

        def fake(url, params):
            operation = url.rsplit('/', 1)[1]
            self.assertEqual(params['serviceKey'], 'test+key')
            if operation == 'searchKeyword2':
                self.assertEqual(params['numOfRows'], 30)
                calls.append((operation, params['keyword']))
                found = search.get(params['keyword'], [])
            else:
                calls.append((operation, params['contentId']))
                found = (hours or {}).get(params['contentId'], [])
            if isinstance(found, Exception):
                raise found
            return self.answer(found if isinstance(found, list) else [found])

        with patch.object(public_data, 'fetch_json', side_effect=fake):
            counts = public_data.collect_hours(
                self.book, (logs if logs is not None else []).append
            )
        return counts, calls

    def hours(self):
        return {row['fields']['name']: row['fields']['open_hours'] for row in self.book.attractions}

    def test_hours_by_keyword(self):
        busan, seoul = self.add_city()['pk'], self.add_city('서울')['pk']
        yeosu = self.add_city('여수')['pk']
        for name in ('자갈치시장', '부산아쿠아리움'):
            self.book.add_attraction(busan, **place(name))
        self.book.add_attraction(yeosu, **place('여수 고락산성'))
        self.book.add_attraction(seoul, **place('서울랜드'))
        logs = []
        counts, calls = self.collect_hours({
            '자갈치시장': [
                self.spot('1', '자갈치시장 회센터', mapy='35.101'),
                # 앞의 도시 이름과 괄호를 떼면 이름이 같아서, 더 가까운 회센터보다 먼저 고른다.
                self.spot('2', '부산 자갈치시장(자갈치어시장)', mapy='35.14'),
            ],
            # 이름 앞뒤만 같으면 가까운 곳부터 고른다.
            '부산아쿠아리움': [
                self.spot('3', '씨라이프부산아쿠아리움', mapy='35.11'),
                self.spot('4', '부산아쿠아리움 매표소', mapy='35.105'),
            ],
            # 관광지 이름에도 도시 이름이 붙어 있으면 뗀 이름과 같지 않아도 찾는다.
            '여수 고락산성': [self.spot('5', '여수 고락산성')],
            # '서울랜드'의 '서울'은 도시 이름이 아니라 이름의 일부다.
            '서울랜드': [self.spot('6', '서울랜드', contenttypeid='28', mapy='35.13')],
        }, hours={
            '2': {'usetime': '05:00~22:00'},
            '4': {'usetime': '10:00~20:00'},
            '5': {'usetime': '상시 개방'},
            '6': {'usetimeleports': '09:30~18:00', 'restdateleports': '연중무휴'},
        }, logs=logs)
        self.assertEqual(counts, {'채움': 4, '같은 곳 없음': 0, '영업시간 글 없음': 0})
        self.assertEqual(self.hours(), {
            '자갈치시장': '05:00~22:00',
            '부산아쿠아리움': '10:00~20:00',
            '여수 고락산성': '상시 개방',
            '서울랜드': '09:30~18:00\n쉬는 날: 연중무휴',
        })
        self.assertEqual([call for call in calls if call[0] == 'detailIntro2'], [
            ('detailIntro2', '2'), ('detailIntro2', '4'),
            ('detailIntro2', '5'), ('detailIntro2', '6'),
        ])
        self.assertIn('자갈치시장 → 부산 자갈치시장(자갈치어시장) (4.45km)', logs)
        self.assertEqual(logs[-1], 'TourAPI를 8번 불렀습니다.')

    def test_keyword_titles(self):
        cities = ['부산', '서울']
        self.assertEqual(
            public_data._keyword_titles('부산 자갈치시장(자갈치어시장)', cities),
            ['부산자갈치시장', '자갈치시장'],
        )
        # 도시 이름 뒤에 띄어쓰기가 없으면 이름의 일부다.
        self.assertEqual(public_data._keyword_titles('서울랜드', cities), ['서울랜드'])
        self.assertEqual(
            public_data._keyword_titles('창덕궁 [유네스코 세계유산] 인정문', cities),
            ['창덕궁인정문'],
        )
        self.assertEqual(public_data._keyword_titles('(휴업)', cities), [])

    def test_hours_distance_and_branch_stores(self):
        pk = self.add_city()['pk']
        for name in ('청계천', '남산', '동백섬', '코엑스몰', '해맞이 전망점'):
            self.book.add_attraction(pk, **place(name))
        counts, calls = self.collect_hours({
            # 이름이 같아도 5km 밖이면, 앞뒤만 같으면 2km 밖이면 다른 곳으로 본다.
            '청계천': [
                self.spot('1', '청계천', mapy='35.15'),
                self.spot('2', '청계천 광장', mapy='35.12'),
            ],
            '남산': [
                self.spot('3', '남산공원', mapy='35.12'),
                self.spot('4', '부산 남산 팔각정', mapy='35.115'),
            ],
            '동백섬': [self.spot('5', '해운대 동백섬', mapy='35.11')],
            '코엑스몰': [
                self.spot('6', '코엑스몰 아쿠아리움점'),             # 몰 안의 가게
                self.spot('7', '코엑스몰', contenttypeid='32'),      # 영업시간이 없는 종류
                self.spot('8', '코엑스몰', mapx=''),                 # 좌표 없음
                # 레포츠로 나오지만 분류가 숙박인 캠핑장
                self.spot('10', '코엑스몰 캠핑장', contenttypeid='28', lclsSystm3='AC050100'),
                self.spot('3032487', '코엑스몰호'),                   # 보고 뺀 곳
            ],
            # 관광지 이름이 '점'으로 끝나면 '…점'도 본다.
            '해맞이 전망점': [self.spot('9', '해맞이전망점')],
        }, hours={'4': {'usetime': '상시 개방'}, '5': {'usetime': '상시'}, '9': {}})
        self.assertEqual(counts, {'채움': 2, '같은 곳 없음': 2, '영업시간 글 없음': 1})
        self.assertEqual(self.hours(), {
            '청계천': '', '남산': '상시 개방', '동백섬': '상시', '코엑스몰': '', '해맞이 전망점': '',
        })
        self.assertIn(('detailIntro2', '9'), calls)

    def test_hours_skip_filled_places(self):
        busan, daegu = self.add_city()['pk'], self.add_city('대구')['pk']
        osaka = self.add_city('오사카', 'JP')['pk']
        self.book.add_attraction(busan, **place('해운대', open_hours='상시 개방'))
        self.book.add_attraction(busan, **place('광안리'))
        self.book.add_attraction(daegu, **place('동성로'))
        self.book.add_attraction(osaka, **place('오사카성'))
        self.book.only = {'부산', '오사카'}  # --only 부산 오사카
        search = {'광안리': [self.spot('1', '광안리')]}
        _, calls = self.collect_hours(search, hours={'1': {'usetime': '상시 개방'}})
        # 해외, --only에 없는 여행지, 이미 채운 곳은 찾지 않는다.
        self.assertEqual(calls, [('searchKeyword2', '광안리'), ('detailIntro2', '1')])
        self.assertEqual(self.hours()['광안리'], '상시 개방')
        # 다시 실행해도 채운 곳은 부르지 않는다.
        _, calls = self.collect_hours(search)
        self.assertEqual(calls, [])

    def test_hours_stop_when_tour_fails(self):
        pk = self.add_city()['pk']
        for name in ('광안리', '송정', '다대포'):
            self.book.add_attraction(pk, **place(name))
        logs = []
        counts, calls = self.collect_hours({
            '광안리': [self.spot('1', '광안리')],
            '송정': common.CollectError('하루 호출 수를 넘음'),
        }, hours={'1': {'usetime': '상시 개방'}}, logs=logs)
        # 실패하면 남은 곳은 부르지 않고, 채운 곳은 남긴다.
        self.assertNotIn(('searchKeyword2', '다대포'), calls)
        self.assertEqual(counts['채움'], 1)
        self.assertEqual(counts['남은 곳'], 2)
        self.assertEqual(self.hours()['광안리'], '상시 개방')
        self.assertTrue(any('내일 다시' in text for text in logs))

    def test_every_domestic_city_has_area_code(self):
        domestic = {name for name, code, *_ in CITIES if code == 'KR'}
        self.assertEqual(set(TOUR_AREAS), domestic)

    def collect_alerts(self, rows, checks=None):
        for name, code in (('오사카', 'JP'), ('방콕', 'TH'), ('푸켓', 'TH'), ('파리', 'FR')):
            self.add_city(name, code)
        check_path = self.path.parent / 'alert_checks.json'
        check_path.write_text(
            json.dumps({'countries': checks or {}}), encoding='utf-8'
        )
        logs = []
        with patch.object(public_data, 'fetch_json', return_value=self.answer(rows)):
            public_data.collect_alerts(self.book, logs.append, check_path)
        levels = {
            row['fields']['name']: row['fields']['alert_level']
            for row in self.book.destinations
        }
        return levels, logs

    ALERTS = [
        {'country_iso_alp2': 'JP', 'alarm_lvl': 1, 'region_ty': '전체', 'remark': '전 지역'},
        {'country_iso_alp2': 'TH', 'alarm_lvl': 1, 'region_ty': '일부', 'remark': '그 밖'},
        {'country_iso_alp2': 'TH', 'alarm_lvl': 3, 'region_ty': '일부', 'remark': '국경'},
    ]

    def test_collect_alerts(self):
        levels, logs = self.collect_alerts(self.ALERTS)
        self.assertEqual(levels['오사카'], 1)
        # 일부 지역만 해당하거나 자료에 없는 나라는 지어내지 않고 비워 둔다.
        self.assertIsNone(levels['방콕'])
        self.assertIsNone(levels['파리'])
        self.assertIn('방콕(TH)', logs[0])

    def test_checked_alerts(self):
        checks = {'TH': {
            'cities': {'방콕': 1}, 'alerts': [[3, '일부', '국경'], [1, '일부', '그 밖']],
        }}
        levels, _ = self.collect_alerts(self.ALERTS, checks)
        self.assertEqual(levels['방콕'], 1)
        self.assertIsNone(levels['푸켓'])

        # 확인한 뒤에 경보가 바뀌면 다시 확인해야 하므로 쓰지 않는다.
        changed = [*self.ALERTS[:2], {**self.ALERTS[2], 'remark': '국경과 방콕'}]
        levels, _ = self.collect_alerts(changed, checks)
        self.assertIsNone(levels['방콕'])

    def test_error_response(self):
        error = {'response': {'header': {'resultCode': '30', 'resultMsg': '오류'}}}
        for answer in (error, {}, [], {'response': None}):
            with patch.object(public_data, 'fetch_json', return_value=answer):
                with self.assertRaises(common.CollectError):
                    public_data.collect_alerts(self.book, lambda text: None)


@patch.dict('os.environ', {'PUBLIC_DATA_API_KEY': 'test%2Bkey'})
class PhotoTests(BookTestCase):
    """사진 없는 관광지 채우기. TourAPI와 위키 API는 가짜 응답을 쓴다."""

    def setUp(self):
        super().setUp()
        self.city = self.add_city('강릉')['pk']
        self.abroad = self.add_city('오사카', 'JP')['pk']

    def add(self, name, destination=None, **fields):
        fields = {**place(name, latitude=37.7, longitude=128.9), **fields}
        self.book.add_attraction(destination or self.city, **fields)
        return self.book.attractions[-1]['fields']

    @staticmethod
    def spot(title, image='https://tong.visitkorea.or.kr/a.jpg'):
        return {'title': title, 'firstimage': image}

    def collect(self, near=None, pages=None, tour_error=None):
        """near: 관광지 이름별 TourAPI 둘레 장소, pages: 위키백과별 대표 사진 응답"""
        calls = []
        names = {
            (row['fields']['latitude'], row['fields']['longitude']): row['fields']['name']
            for row in self.book.attractions
        }

        def fake(url, params):
            calls.append(url.split('/')[2])
            if 'apis.data.go.kr' in url:
                if tour_error:
                    raise tour_error
                self.assertEqual(params['radius'], 2000)
                name = names[(params['mapY'], params['mapX'])]
                return PublicDataTests.answer((near or {}).get(name, []))
            if 'wikidata' in url:
                return {'entities': {
                    item: {'sitelinks': links}
                    for item, links in WIKI_LINKS.items() if item in params['ids'].split('|')
                }}
            return (pages or {}).get(url.split('/')[2], {})

        logs = []
        with patch.object(photos, 'fetch_json', side_effect=fake), \
                patch.object(public_data, 'fetch_json', side_effect=fake):
            counts = photos.collect(self.book, logs.append)
        return counts, calls, logs

    def test_tour_photo_of_the_same_place(self):
        beach = self.add('송정해수욕장', source_id='Q1')
        market = self.add('강릉중앙시장', source_id='Q2', latitude=37.75)
        other = self.add('봉화산', source_id='Q3', latitude=37.8)
        kept = self.add('경포대', source_id='Q4', latitude=37.79, image_url='https://x/old.jpg')
        counts, calls, _ = self.collect(near={
            '송정해수욕장': [self.spot('송정 솔밭'), self.spot('송정해변 (강릉)')],
            '강릉중앙시장': [self.spot('강릉 중앙시장', 'http://tong.visitkorea.or.kr/b.jpg')],
            '봉화산': [self.spot('봉화산', image=''), self.spot('봉화산 등산로')],
        })
        self.assertEqual(beach['image_url'], 'https://tong.visitkorea.or.kr/a.jpg')
        self.assertEqual(market['image_url'], 'https://tong.visitkorea.or.kr/b.jpg')
        # 사진이 없거나 이름이 다른 곳은 쓰지 않고, 사진이 있던 곳은 그대로 둔다.
        self.assertEqual(other['image_url'], '')
        self.assertEqual(kept['image_url'], 'https://x/old.jpg')
        self.assertEqual(calls.count('apis.data.go.kr'), 3)
        self.assertEqual(counts, {'TourAPI': 2, '위키백과': 0, '남은 곳': 1})

    def test_short_name_keeps_the_city(self):
        self.assertTrue(photos.same_name('강릉 올림픽파크', '강릉올림픽파크', '강릉'))
        self.assertTrue(photos.same_name('올림픽파크', '강릉 올림픽파크', '강릉'))
        self.assertFalse(photos.same_name('광주호', '호', '광주'))
        self.assertFalse(photos.same_name('봉화산', '봉화산성', '남원'))

    def test_wikipedia_photo(self):
        temple = self.add('오세암', source_id='Q10', latitude=37.71)
        castle = self.add('오사카성', self.abroad, source_id='Q11', latitude=34.68, longitude=135.5)
        empty = self.add('작은 산', source_id='Q12', latitude=37.72)
        commons = 'https://upload.wikimedia.org/wikipedia/commons/a/ab/'
        counts, _, _ = self.collect(pages={
            'ko.wikipedia.org': {'query': {
                'redirects': [{'from': '오세암', 'to': '오세암 (인제)'}],
                'pages': [
                    {'title': '오세암 (인제)', 'pageimage': 'Oseam.jpg',
                     'original': {'source': commons + 'Oseam.jpg?utm_source=ko.wikipedia.org'}},
                    {'title': '오사카성', 'pageimage': 'Map_of_Osaka.jpg',
                     'original': {'source': commons + 'Map_of_Osaka.jpg'}},
                    {'title': '작은 산', 'pageimage': 'Replace_this_image.svg',
                     'original': {'source': commons + 'Replace_this_image.svg'}},
                ],
            }},
            'en.wikipedia.org': {'query': {'pages': [
                {'title': 'Osaka Castle', 'pageimage': 'Osaka_Castle_02.JPG',
                 'original': {'source': commons + 'Osaka_Castle_02.JPG'}},
            ]}},
        })
        self.assertEqual(
            temple['image_url'],
            'https://commons.wikimedia.org/wiki/Special:FilePath/Oseam.jpg?width=800',
        )
        # 한국어 사진이 지도라서 쓰지 않고, 영어 문서의 사진을 쓴다.
        self.assertIn('Osaka_Castle_02.JPG', castle['image_url'])
        self.assertEqual(empty['image_url'], '')
        self.assertEqual(counts, {'TourAPI': 0, '위키백과': 2, '남은 곳': 1})

    def test_wikipedia_only_uses_free_commons_photos(self):
        params = []

        def fake(url, query):
            params.append(query)
            return {'query': {'pages': [
                {'title': '오세암', 'pageimage': 'Local.jpg',
                 'original': {'source': 'https://upload.wikimedia.org/wikipedia/ko/a/ab/Local.jpg'}},
            ]}}

        with patch.object(photos, 'fetch_json', side_effect=fake):
            found = photos._lead_photos('kowiki', ['오세암'])
        # 위키백과에만 올라간 사진(공정 이용 등)은 쓰지 않는다.
        self.assertEqual(found, {})
        self.assertEqual(params[0]['pilicense'], 'free')

    @patch.dict('os.environ', {'PUBLIC_DATA_API_KEY': ''})
    def test_without_key_uses_wikipedia(self):
        temple = self.add('오세암', source_id='Q10', latitude=37.71)
        counts, calls, logs = self.collect(pages={'ko.wikipedia.org': {'query': {'pages': [
            {'title': '오세암', 'pageimage': 'Oseam.jpg',
             'original': {'source': 'https://upload.wikimedia.org/wikipedia/commons/a/ab/Oseam.jpg'}},
        ]}}})
        self.assertNotIn('apis.data.go.kr', calls)
        self.assertTrue(temple['image_url'])
        self.assertTrue(any('위키백과에서만' in text for text in logs))
        self.assertEqual(counts['위키백과'], 1)

    def test_tour_failure_keeps_going(self):
        self.add('오세암', source_id='Q10', latitude=37.71)
        counts, calls, logs = self.collect(tour_error=common.CollectError('하루 호출 수를 넘음'))
        self.assertEqual(calls.count('apis.data.go.kr'), 1)
        self.assertIn('www.wikidata.org', calls)
        self.assertTrue(any('내일 다시' in text for text in logs))
        self.assertEqual(counts['남은 곳'], 1)


WIKI_LINKS = {
    'Q10': {'kowiki': {'title': '오세암'}},
    'Q11': {'kowiki': {'title': '오사카성'}, 'enwiki': {'title': 'Osaka Castle'}},
    'Q12': {'kowiki': {'title': '작은 산'}},
}


class CommandTests(BookTestCase):
    def run_command(self, source):
        out = io.StringIO()
        with patch(
            'places.management.commands.collect_places.PlaceBook',
            return_value=self.book,
        ):
            call_command('collect_places', source, stdout=out)
        return out.getvalue()

    @patch.dict('os.environ', {'PUBLIC_DATA_API_KEY': ''})
    def test_without_key(self):
        for source in ('tourapi', 'alerts', 'hours'):
            with patch('urllib.request.urlopen') as urlopen:
                message = self.run_command(source)
            self.assertIn('PUBLIC_DATA_API_KEY', message)
            urlopen.assert_not_called()
        self.assertFalse(self.path.exists())

    def test_failure_keeps_the_file(self):
        with patch.object(worldbank, 'fetch_json', side_effect=common.CollectError('실패')):
            with self.assertRaises(CommandError):
                self.run_command('worldbank')
        self.assertFalse(self.path.exists())


class FixtureTests(TestCase):
    """저장소에 있는 fixture가 DB에 들어가는지 확인"""

    @classmethod
    def setUpTestData(cls):
        call_command('loaddata', 'places', verbosity=0)

    def test_enough_places(self):
        self.assertGreaterEqual(Attraction.objects.count(), 500)
        domestic = Attraction.objects.filter(destination__country_code='KR').count()
        self.assertGreater(domestic, 0)
        self.assertLess(domestic, Attraction.objects.count())

    def test_no_duplicates(self):
        keys = collections.Counter(
            Attraction.objects.values_list('source', 'source_id')
        )
        self.assertEqual([key for key, count in keys.items() if count > 1], [])
        names = collections.Counter(
            (a.destination_id, a.name.replace(' ', ''))
            for a in Attraction.objects.all()
        )
        self.assertEqual([key for key, count in names.items() if count > 1], [])
        cities = collections.Counter(
            Destination.objects.values_list('country_code', 'name')
        )
        self.assertEqual([key for key, count in cities.items() if count > 1], [])

    def test_values_are_valid(self):
        for item in [*Destination.objects.all(), *Attraction.objects.all()]:
            item.full_clean(validate_unique=False, validate_constraints=False)
            self.assertTrue(-90 <= item.latitude <= 90, item)
            self.assertTrue(-180 <= item.longitude <= 180, item)

    def test_costs_and_seasons_come_from_the_records(self):
        costs = json.loads(travel_costs.RECORD_PATH.read_text(encoding='utf-8'))
        seasons = json.loads(climate.RECORD_PATH.read_text(encoding='utf-8'))
        rate = costs['exchange_rate']['value']
        for city in Destination.objects.all():
            cost = travel_costs.daily_cost(city.name, city.country_code, rate)
            self.assertEqual(city.daily_cost, cost, city)

            text = seasons['scores'][f'{city.name}({city.country_code})']
            scores = [int(score) for score in text.split()]
            self.assertTrue(city.best_months, city)
            for month in city.best_months:
                good = min(climate.GOOD_SCORE, max(scores))
                self.assertGreaterEqual(scores[month - 1], good, city)

    def test_every_destination_has_attractions(self):
        empty = Destination.objects.filter(attractions=None)
        self.assertEqual(list(empty), [])

    def test_picked_places_are_in_the_fixture(self):
        for wikidata_id, (city, category, name) in wikidata.PICKED.items():
            found = Attraction.objects.get(source='Wikidata', source_id=wikidata_id)
            self.assertEqual(
                (found.destination.name, found.category, found.name), (city, category, name)
            )


class OnlyTests(BookTestCase):
    """--only로 새 도시만 모을 때 다른 도시의 값과 기록은 그대로 둔다."""

    def setUp(self):
        super().setUp()
        self.busan = self.add_city()['fields']
        self.taipei = self.add_city('타이베이', 'TW')['fields']
        self.book.only = {'타이베이'}

    def record(self, name, data):
        path = self.path.parent / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        return path

    def test_targets(self):
        self.assertEqual([row['fields']['name'] for row in self.book.targets()], ['타이베이'])
        self.book.only = set()
        self.assertEqual(len(self.book.targets()), 2)

    def test_wikidata_loads_only_chosen_cities(self):
        cities = [('부산', 'KR', 'Q16520', 20), ('타이베이', 'TW', 'Q1867', 20)]
        rows = [
            {'city': f'http://www.wikidata.org/entity/{number}', 'xy': 'Point(121.5 25.0)'}
            for _, _, number, _ in cities
        ]
        with patch.object(wikidata, 'CITIES', cities), patch.object(
            wikidata, '_ask', return_value=rows
        ):
            found = wikidata._load_cities(self.book)
        self.assertEqual([city['name'] for city in found], ['타이베이'])
        # 고르지 않은 부산은 좌표를 바꾸지 않는다.
        self.assertEqual((self.busan['latitude'], self.taipei['latitude']), (35.18, 25.0))

    def test_wikidata_leaves_places_nearer_to_other_cities(self):
        # 부산은 고르지 않은 여행지다. 부산 반경 안에서 부산에 더 가까운 곳은 새 도시에 넣지 않는다.
        self.book.only = {'창원'}
        changwon = {
            'pk': self.add_city('창원')['pk'], 'name': '창원', 'wikidata_id': 'Q243327',
            'radius': 40, 'country_code': 'KR', 'latitude': 35.18, 'longitude': 128.68,
        }
        places = [
            {'source_id': number, 'name': name, 'links': 9, 'category': '자연',
             'latitude': 35.18, 'longitude': longitude}
            for number, name, longitude in (
                ('Q1', '창원 공원', 128.70), ('Q2', '부산 옆 공원', 129.00),
            )
        ]
        cities = [('부산', 'KR', 'Q16520', 20), ('창원', 'KR', 'Q243327', 40)]
        details = {
            number: {'image': '', 'street': '', 'area': '', 'countries': set(), 'closed': False}
            for number in ('Q1', 'Q2')
        }
        with (
            patch.object(wikidata, 'CITIES', cities),
            patch.object(wikidata, '_load_cities', return_value=[changwon]),
            patch.object(wikidata, '_find_places', return_value=places),
            patch.object(wikidata, '_find_details', return_value=details),
            patch.object(wikidata, 'WAIT_SECONDS', 0),
        ):
            wikidata.collect(self.book, lambda text: None)
        self.assertEqual([p['fields']['name'] for p in self.book.attractions], ['창원 공원'])

    def test_climate_keeps_other_records(self):
        path = self.record('climate.json', {
            'version': 'old', 'collected_on': '2026-12-11', 'scores': {'부산(KR)': '1 2 3'},
        })
        answer = ClimateTests().answer([4, 10])
        with patch.object(climate, 'fetch_json', return_value=answer):
            climate.collect(self.book, lambda text: None, path)
        saved = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual((saved['version'], saved['collected_on']), ('old', '2026-12-11'))
        self.assertEqual(saved['scores']['부산(KR)'], '1 2 3')
        self.assertIn('타이베이(TW)', saved['scores'])
        self.assertEqual(saved['added'][0]['names'], ['타이베이(TW)'])
        self.assertEqual((self.busan['best_months'], self.taipei['best_months']), ([], [4, 10]))

    def test_costs_use_recorded_exchange_rate(self):
        path = self.record('travel_costs.json', {
            'exchange_rate': {'source': 'World Bank', 'value': 1000, 'year': 2025},
        })
        with patch.object(worldbank, 'fetch_json', side_effect=AssertionError('부르지 않음')):
            travel_costs.collect(self.book, lambda text: None, path)
        self.assertEqual((self.busan['daily_cost'], self.taipei['daily_cost']), (None, 226_000))

    def test_worldbank_keeps_other_countries(self):
        path = self.record('indicators.json', {'indicators': {
            'water': {'countries': {'KR': {'value': 98.6, 'year': 2024}}},
        }})
        answer = [{}, [{'country': {'id': 'TW'}, 'date': '2024', 'value': 90}]]
        with patch.object(worldbank, 'fetch_json', return_value=answer):
            worldbank.collect(self.book, lambda text: None, path)
        saved = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(set(saved['indicators']['water']['countries']), {'KR', 'TW'})
        self.assertEqual((self.busan['water'], self.taipei['water']), (None, 90))

        # 이미 기록한 나라는 새 자료가 있어도 다른 도시와 같은 값(90)을 쓴다.
        answer = [{}, [{'country': {'id': 'TW'}, 'date': '2025', 'value': 95}]]
        with patch.object(worldbank, 'fetch_json', return_value=answer):
            worldbank.collect(self.book, lambda text: None, path)
        self.assertEqual(self.taipei['water'], 90)

    def test_lodgings_of_chosen_cities(self):
        from .collectors.lodgings import LodgingBook
        book = LodgingBook(self.path.parent / 'lodgings.json', places=self.book)
        self.assertEqual([city['fields']['name'] for city in book.cities(domestic=False)], ['타이베이'])
        self.assertEqual(book.cities(domestic=True), [])

    def test_unknown_city(self):
        for command in ('collect_places', 'collect_lodgings'):
            with self.assertRaises(CommandError):
                call_command(command, 'costs' if command == 'collect_places' else 'world',
                             '--only', '없는도시', stdout=io.StringIO())


class CandidateTests(BookTestCase):
    """새 여행지 후보 찾기 (find_cities). Wikidata 응답은 가짜다."""

    def city(self, number, name, latitude, links=50):
        return {'wikidata_id': number, 'name': name, 'links': links,
                'latitude': latitude, 'longitude': 129.0}

    def test_skips_cities_near_existing_or_better_ones(self):
        # (위도, 경도, 이 안이면 같은 곳). 섬은 수집 반경이 60km다.
        existing = [(35.0, 129.0, 20), (33.0, 129.0, 60)]
        cities = [
            self.city('Q1', '부산 옆', 35.05),        # 부산에서 약 6km
            self.city('Q2', '먼 도시', 36.0),          # 약 111km
            self.city('Q3', '먼 도시 옆', 36.1, 20),   # 먼 도시에서 약 11km
            self.city('Q4', '더 먼 도시', 37.0),
            self.city('Q5', '섬 안 도시', 33.4),       # 섬 중심에서 약 44km
        ]
        kept = candidates._not_near(cities, existing)
        self.assertEqual([city['name'] for city in kept], ['먼 도시', '더 먼 도시'])

    def travel_cities(self, code, places, towns, by_item=()):
        """가짜 Wikidata로 _travel_cities를 부른다. (찾은 도시, 보낸 질의)를 돌려준다.

        places: 국가 코드로 찾은 곳 [(번호, 이름, 언어 수, [종류])], by_item: 나라 항목으로 찾은 곳
        towns: {상위 종류: 그 하위 종류들}
        """
        entity = WikidataTests.entity
        queries = []

        def ask(query):
            queries.append(query)
            if 'wikivoyage' in query:
                rows = places if 'wdt:P297' in query else by_item
                return [
                    {'city': entity(number), 'name': name, 'links': str(links),
                     'xy': 'Point(27.3 37.9)'}
                    for number, name, links, _ in rows
                ]
            if 'wdt:P31 ' in query:
                return [
                    {'item': entity(number), 'kind': entity(kind)}
                    for number, _, _, kinds in [*places, *by_item] for kind in kinds
                ]
            parents = [parent for parent in towns if f'wdt:P279* wd:{parent} ' in query]
            self.assertEqual(len(parents), 1, '상위 종류는 한 질의에 하나씩 묻는다.')
            return [{'kind': entity(kind)} for kind in towns[parents[0]]]

        with patch.object(candidates, '_ask', side_effect=ask), patch.object(
            candidates, 'WAIT_SECONDS', 0
        ):
            return candidates._travel_cities(code), queries

    def test_travel_cities_are_towns_only(self):
        found, _ = self.travel_cities('TR', [
            ('Q1', '셀추크', 49, ['Q3957']),
            ('Q2', '에게해', 66, ['Q165']),
            ('Q3', '에페소스', 99, ['Q15661340']),
            ('Q4', '콘스탄티노플', 130, ['Q515', 'Q15661340']),  # 도시이면서 고대 도시
        ], {'Q486972': ['Q3957', 'Q15661340', 'Q515'], 'Q15284': []})
        # 바다(에게해)와 유적·고대 도시(에페소스, 콘스탄티노플)는 뺀다.
        self.assertEqual([city['name'] for city in found], ['셀추크'])
        self.assertEqual((found[0]['latitude'], found[0]['longitude']), (37.9, 27.3))

    def test_cities_of_country_item_without_code_are_added(self):
        # 네덜란드 도시는 대부분 나라가 Q55인데, Q55에는 국가 코드가 없다.
        found, queries = self.travel_cities(
            'NL',
            [('Q1', '두 항목에 다 있는 도시', 90, ['Q515'])],
            {'Q486972': ['Q515'], 'Q15284': []},
            by_item=[('Q1', '두 항목에 다 있는 도시', 90, ['Q515']),
                     ('Q2', '로테르담', 150, ['Q515'])],
        )
        self.assertEqual([city['name'] for city in found], ['로테르담', '두 항목에 다 있는 도시'])
        self.assertEqual(sum('wdt:P17 wd:Q55 ' in query for query in queries), 1)
        # 다른 나라는 국가 코드로만 찾는다.
        _, queries = self.travel_cities('TR', [], {})
        self.assertEqual(len(queries), 1)

    def test_municipalities_are_towns(self):
        # 스페인과 포르투갈의 도시는 '기초자치단체'(Q15284)의 하위 종류로만 적혀 있다.
        found, queries = self.travel_cities('ES', [
            ('Q1', '세비야', 180, ['Q2074737']),
            ('Q2', '톨레도', 120, ['Q515']),
            ('Q3', '지중해', 200, ['Q165']),
        ], {'Q486972': ['Q515'], 'Q15284': ['Q2074737']})
        self.assertEqual([city['name'] for city in found], ['세비야', '톨레도'])
        self.assertEqual(sum('wdt:P279*' in query for query in queries), 2)

    def test_reorganized_cities_are_kept(self):
        # 2025년 베트남 행정 개편으로 많은 도시가 '없어진 곳'(P576)이 됐지만 여행지로는 그대로다.
        found, queries = self.travel_cities('VN', [
            ('Q1', '후에', 90, ['Q515']),
        ], {'Q486972': ['Q515'], 'Q15284': []})
        self.assertEqual([city['name'] for city in found], ['후에'])
        self.assertFalse([query for query in queries if 'P576' in query])

    def test_sights_nearer_to_existing_city_are_not_counted(self):
        places = [
            {'latitude': 36.0, 'longitude': 129.0},
            {'latitude': 36.05, 'longitude': 129.0},
            {'latitude': 35.1, 'longitude': 129.0},  # 부산(35.0)에 더 가깝다.
        ]
        with patch.object(candidates, '_find_places', return_value=places) as find:
            count = candidates.count_sights(self.city('Q2', '먼 도시', 36.0), [(35.0, 129.0, 20)])
        self.assertEqual(count, 2)
        # 관광지가 적으면 덜 알려진 곳까지 넓혀서 다시 센다(수집과 같음).
        self.assertEqual([call.args[1] for call in find.call_args_list], [wikidata.MIN_LINKS, 1])

    def test_find_writes_candidates(self):
        self.add_city('도쿄', 'JP')
        record = self.path.parent / 'city_candidates.json'
        cities = [self.city('Q10', '가나자와시', 36.5), self.city('Q11', '작은시', 37.5)]
        with (
            patch.object(candidates, '_travel_cities', return_value=cities),
            patch.object(candidates, 'count_sights', side_effect=[12, 3]),
            patch.object(candidates, 'WAIT_SECONDS', 0),
        ):
            found = candidates.find(self.book, lambda text: None, record_path=record)
        self.assertEqual([city['name'] for city in found['JP']], ['가나자와'])
        saved = json.loads(record.read_text(encoding='utf-8'))
        self.assertEqual(saved['checked']['JP']['cities'], 2)
        self.assertEqual(saved['countries']['JP'][0]['cities_py'], "('가나자와', 'JP', 'Q10', 20),")

    def test_chosen_countries_keep_other_results(self):
        record = self.path.parent / 'city_candidates.json'
        record.write_text(json.dumps({
            'checked': {'TR': {'cities': 12, 'checked_on': '2026-12-20'}},
            'countries': {'TR': [{'name': '앙카라'}], 'JP': [{'name': '옛 후보'}]},
        }, ensure_ascii=False), encoding='utf-8')
        with (
            patch.object(candidates, '_travel_cities', return_value=[]),
            patch.object(candidates, 'WAIT_SECONDS', 0),
        ):
            candidates.find(self.book, lambda text: None, ['JP'], record_path=record)
        saved = json.loads(record.read_text(encoding='utf-8'))
        self.assertEqual(saved['countries'], {'TR': [{'name': '앙카라'}], 'JP': []})
        self.assertEqual(set(saved['checked']), {'TR', 'JP'})

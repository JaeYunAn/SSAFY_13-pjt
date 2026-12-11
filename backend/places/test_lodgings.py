"""숙소 수집 테스트. 인터넷에 연결하지 않고 가짜 응답을 쓴다."""
import collections
import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from .collectors import common, lodgings, public_data
from .models import Lodging


def fields(name='바다호텔', **values):
    return {
        'name': name, 'kind': '호텔', 'address': '', 'latitude': 35.1, 'longitude': 129.1,
        'image_url': '', 'grade': None, 'price': None, 'capacity': None,
        'facilities': {}, 'nearby': {}, 'source': 'TourAPI', 'source_id': name, **values,
    }


class LodgingTestCase(SimpleTestCase):
    """임시 폴더에 fixture 파일을 만드는 테스트"""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'lodgings.json'
        places = common.PlaceBook(Path(folder.name) / 'places.json')
        self.busan = places.set_destination('부산', 'KR', latitude=35.1, longitude=129.1)
        self.osaka = places.set_destination('오사카', 'JP', latitude=34.7, longitude=135.5)
        places.add_attraction(
            self.busan['pk'], name='해변', category='자연',
            latitude=35.1, longitude=129.1, source='Wikidata', source_id='Q1',
        )
        self.book = lodgings.LodgingBook(self.path, places)
        self.logs = []
        for name, value in (('OSM_WAIT_SECONDS', 0), ('OSM_URLS', ('https://a.kr',))):
            patcher = patch.object(lodgings, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def saved(self):
        return [row['fields'] for row in self.book.rows]


class BookTests(LodgingTestCase):
    def test_skips_duplicates_and_missing_values(self):
        self.assertTrue(self.book.add(self.busan, fields()))
        self.assertFalse(self.book.add(self.busan, fields()))
        self.assertFalse(self.book.add(self.busan, fields('바다 호텔', source_id='다른 번호')))
        self.assertFalse(self.book.add(self.busan, fields('')))
        self.assertFalse(self.book.add(self.busan, fields('산호텔', latitude=None)))
        # 다른 도시의 같은 이름은 다른 곳
        self.assertTrue(self.book.add(self.osaka, fields(source_id='오사카')))

    def test_numbers_stay_the_same(self):
        self.book.add(self.busan, fields())
        self.book.save()
        again = lodgings.LodgingBook(self.path, self.book.places)
        again.add(self.busan, fields('새 호텔'))
        self.assertEqual(
            [(row['pk'], row['fields']['name']) for row in again.rows],
            [(1, '바다호텔'), (2, '새 호텔')],
        )

    def test_picks_every_kind_and_near_places_first(self):
        found = [
            fields('먼 호텔', latitude=35.3),
            fields('가까운 호텔'),
            fields('조금 멀지만 사진 있는 호텔', latitude=35.11, image_url='https://a.kr/1'),
            fields('펜션', kind='펜션·독채', latitude=35.2),
        ]
        with patch.object(lodgings, 'PER_CITY', 3):
            self.assertEqual(lodgings._add_best(self.book, self.busan, found), 3)
            self.assertEqual(lodgings._add_best(self.book, self.busan, found), 0)
        self.assertEqual(
            [lodging['name'] for lodging in self.saved()],
            ['조금 멀지만 사진 있는 호텔', '펜션', '가까운 호텔'],
        )


@patch.dict('os.environ', {'PUBLIC_DATA_API_KEY': 'key'})
class KoreaTests(LodgingTestCase):
    @staticmethod
    def row(number, title, code='AC010100', **values):
        return {
            'contentid': number, 'title': title, 'lclsSystm3': code,
            'addr1': '부산 해운대구', 'addr2': '', 'mapx': '129.1', 'mapy': '35.1',
            'firstimage': 'http://a.kr/1.jpg', 'lDongRegnCd': '26', **values,
        }

    def collect(self, rows, rooms=(), intro=None):
        """가짜 목록, 객실, 소개를 돌려주며 수집한다. 부른 조회의 이름도 돌려준다."""
        answers = {
            'areaBasedList2': rows, 'detailInfo2': list(rooms),
            'detailIntro2': [intro] if intro else [],
        }
        calls = []

        def fake(url, params):
            calls.append(url.rsplit('/', 1)[1])
            answer = answers[calls[-1]]
            if isinstance(answer, Exception):
                raise answer
            return {'response': {
                'header': {'resultCode': '0000'},
                'body': {'items': {'item': answer} if answer else ''},
            }}

        with patch.object(public_data, 'fetch_json', side_effect=fake):
            lodgings.collect_korea(self.book, self.logs.append)
        return calls

    def test_kinds(self):
        self.collect([
            self.row('1', '바다호텔'),
            self.row('2', '바다 리조트'),
            self.row('3', '콘도', 'AC020100'),
            self.row('4', '레지던스', 'AC020200'),
            self.row('5', '한옥', 'AC030200'),
            self.row('6', '게스트하우스', 'AC060200'),
            self.row('7', '모텔', 'AC040100'),
            self.row('8', '캠핑장', 'AC050100'),
            self.row('9', '좌표 없는 호텔', mapx=''),
        ])
        self.assertEqual(
            {lodging['name']: lodging['kind'] for lodging in self.saved()},
            {
                '바다호텔': '호텔', '바다 리조트': '리조트', '콘도': '리조트',
                '레지던스': '아파트형', '한옥': '펜션·독채',
                '게스트하우스': '게스트하우스·호스텔',
            },
        )
        first = self.saved()[0]
        self.assertEqual(first['image_url'], 'https://a.kr/1.jpg')
        self.assertEqual((first['source'], first['address']), ('TourAPI', '부산 해운대구'))

    def test_rooms_and_facilities(self):
        self.collect(
            [self.row('1', '바다호텔')],
            rooms=[
                {'roomoffseasonminfee1': '120,000', 'roommaxcount': '4'},
                {'roomoffseasonminfee1': '80000', 'roommaxcount': '2', 'roomcook': 'Y'},
                {'roomoffseasonminfee1': '0', 'roommaxcount': '1', 'roomaircondition': 'Y'},
            ],
            intro={
                'parkinglodging': '가능요금 (무료)', 'chkcooking': '불가', 'fitness': '0',
                'subfacility': '야외 수영장 / 무료 짐 보관소 / 연회장',
            },
        )
        lodging = self.saved()[0]
        self.assertEqual((lodging['price'], lodging['capacity']), (80000, 2))
        # 취사는 객실 자료에 있다고 적혀 있으면 있는 것으로 본다.
        self.assertEqual(lodging['facilities'], {
            'kitchen': True, 'climate_control': True, 'parking': True,
            'pool': True, 'luggage_storage': True,
        })

    def test_unknown_values_stay_empty(self):
        self.collect(
            [self.row('1', '바다호텔')],
            rooms=[{'roomoffseasonminfee1': '0', 'roommaxcount': '0', 'roominternet': 'Y'}],
            intro={'parkinglodging': '주차불가', 'chkcooking': '', 'fitness': '0'},
        )
        lodging = self.saved()[0]
        self.assertEqual((lodging['price'], lodging['capacity']), (None, None))
        # 인터넷이 되는 것만으로는 무료 Wi-Fi인지 알 수 없다.
        self.assertEqual(lodging['facilities'], {'parking': False})

    def test_continues_after_daily_limit(self):
        rows = [self.row('1', '바다호텔'), self.row('2', '산호텔')]
        calls = self.collect(
            rows, rooms=[{'roomoffseasonminfee1': '80000'}],
            intro=None,
        )
        self.assertEqual(calls.count('detailIntro2'), 2)

        # 소개를 못 받아도 객실은 받고, 같은 조회를 되풀이하지 않는다.
        for lodging in self.saved():
            lodging['price'] = None
        answers = [{'roomoffseasonminfee1': '90000'}]
        with patch.object(lodgings, 'load_tour', side_effect=lambda key, name, params: (
            answers if name == 'detailInfo2' else self.fail_call(name)
        )):
            lodgings._fill_tour_details('key', self.saved(), set(), self.logs.append)
        self.assertEqual([lodging['price'] for lodging in self.saved()], [90000, 90000])
        self.assertEqual(self.failed, ['detailIntro2'])
        self.assertIn('내일 다시 실행하면', self.logs[-1])

    failed = None

    def fail_call(self, name):
        self.failed = [*(self.failed or []), name]
        raise common.CollectError('HTTP 429')

    def test_saved_details_are_not_loaded_again(self):
        self.book.add(self.busan, fields(facilities={'parking': True}))
        calls = self.collect([])
        self.assertEqual(calls, ['areaBasedList2'])


class WorldTests(LodgingTestCase):
    @staticmethod
    def place(number, name, tourism='hotel', **tags):
        return {
            'type': 'node', 'id': number, 'lat': 34.7, 'lon': 135.5,
            'tags': {
                'name': name, 'tourism': tourism, 'website': 'https://a.kr', **tags,
            },
        }

    def collect(self, *answers):
        with patch.object(lodgings, 'fetch_json', side_effect=answers) as fetch:
            lodgings.collect_world(self.book, self.logs.append)
        return fetch

    def test_collect(self):
        building = self.place(2, 'ホテル', 'guest_house', **{
            'name:en': 'Hotel Two', 'stars': '3S', 'internet_access': 'wlan',
            'internet_access:fee': 'no', 'breakfast': 'yes', 'parking': 'no',
            'addr:street': '거리', 'addr:housenumber': '1', 'addr:city': '오사카',
            'wikimedia_commons': 'File:Hotel Two.jpg',
        })
        building.update(type='way', center={'lat': 34.71, 'lon': 135.51})
        del building['lat'], building['lon']
        fetch = self.collect({'elements': [
            self.place(1, 'Sea Resort', stars='superior', internet_access='yes'),
            building,
            self.place(3, '닫힌 곳', access='private'),
            self.place(4, '알 수 없는 곳', website=''),
        ]})
        # 해외 도시만 조회한다.
        self.assertEqual(fetch.call_count, 1)
        found = {lodging['name']: lodging for lodging in self.saved()}
        self.assertEqual(set(found), {'Sea Resort', 'Hotel Two'})

        resort, hotel = found['Sea Resort'], found['Hotel Two']
        self.assertEqual((resort['kind'], resort['grade']), ('리조트', None))
        self.assertEqual(resort['facilities'], {})  # 유료인지 알 수 없는 인터넷
        self.assertEqual((hotel['kind'], hotel['grade']), ('게스트하우스·호스텔', 3))
        self.assertEqual(
            hotel['facilities'], {'wifi': True, 'breakfast': True, 'parking': False}
        )
        self.assertEqual((hotel['latitude'], hotel['source_id']), (34.71, 'way/2'))
        self.assertEqual(hotel['address'], '거리 1, 오사카')
        self.assertIn('Special:FilePath/Hotel_Two.jpg', hotel['image_url'])

    def test_failed_city_can_be_collected_again(self):
        self.collect(common.CollectError('HTTP 502'))
        self.assertEqual(self.saved(), [])
        self.assertIn('오사카', self.logs[-1])
        self.collect({'elements': [self.place(1, 'Hotel')]})
        self.assertEqual(len(self.saved()), 1)

    def test_asks_another_server(self):
        with patch.object(lodgings, 'OSM_URLS', ('https://a.kr', 'https://b.kr')):
            fetch = self.collect(
                common.CollectError('HTTP 502'), {'elements': [self.place(1, 'Hotel')]}
            )
        self.assertEqual(
            [call.args[0] for call in fetch.call_args_list], ['https://a.kr', 'https://b.kr']
        )
        self.assertEqual(len(self.saved()), 1)

    def test_unfinished_answer_is_not_used(self):
        self.collect({
            'elements': [self.place(1, 'Hotel')],
            'remark': 'runtime error: Query timed out',
        })
        self.assertEqual(self.saved(), [])


class NearbyTests(LodgingTestCase):
    @staticmethod
    def spot(latitude, **tags):
        return {'type': 'node', 'id': 1, 'lat': latitude, 'lon': 129.1, 'tags': tags}

    def collect(self, *answers):
        with patch.object(lodgings, 'fetch_json', side_effect=answers) as fetch:
            lodgings.collect_nearby(self.book, self.logs.append)
        return fetch

    def test_nearest_place(self):
        self.book.add(self.busan, fields())
        self.book.add(self.busan, fields('먼 호텔', latitude=35.2))
        fetch = self.collect(
            {'elements': [
                self.spot(35.101, highway='bus_stop'), self.spot(35.102, railway='station'),
                self.spot(35.102, amenity='restaurant'), self.spot(35.2, shop='bakery'),
            ]},
            {'elements': [self.spot(35.205, shop='supermarket')]},
        )
        self.assertEqual(fetch.call_count, 2)
        near, far = self.saved()
        # 약국과 병원은 그 도시에서 하나도 못 찾았으므로 넣지 않는다.
        self.assertEqual(near['nearby'], {'transit': 111, 'restaurants': 222, 'shops': None})
        self.assertEqual(far['nearby'], {'transit': None, 'restaurants': None, 'shops': 556})

    def test_stops_when_everything_is_found(self):
        self.book.add(self.busan, fields())
        fetch = self.collect({'elements': [
            self.spot(35.1, highway='bus_stop'), self.spot(35.1, amenity='fast_food'),
            self.spot(35.1, shop='convenience'), self.spot(35.1, amenity='pharmacy'),
        ]})
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(set(self.saved()[0]['nearby'].values()), {0})
        # 이미 채운 도시는 다시 부르지 않는다.
        self.assertEqual(self.collect().call_count, 0)

    def test_failure_leaves_it_empty(self):
        self.book.add(self.busan, fields())
        self.collect(
            {'elements': [self.spot(35.1, highway='bus_stop')]},
            common.CollectError('HTTP 504'),
        )
        self.assertEqual(self.saved()[0]['nearby'], {})
        self.assertIn('부산', self.logs[-1])


class CommandTests(LodgingTestCase):
    @patch.dict('os.environ', {'PUBLIC_DATA_API_KEY': ''})
    def test_without_key(self):
        out = io.StringIO()
        with (
            patch.object(lodgings, 'LodgingBook', return_value=self.book),
            patch('urllib.request.urlopen') as urlopen,
        ):
            call_command('collect_lodgings', 'korea', stdout=out)
        self.assertIn('PUBLIC_DATA_API_KEY', out.getvalue())
        urlopen.assert_not_called()


class FixtureTests(TestCase):
    """저장소에 있는 숙소 fixture가 DB에 들어가는지 확인"""

    @classmethod
    def setUpTestData(cls):
        call_command('loaddata', 'places', 'lodgings', verbosity=0)
        cls.lodgings = list(Lodging.objects.select_related('destination'))

    def test_domestic_and_overseas(self):
        codes = {lodging.destination.country_code for lodging in self.lodgings}
        self.assertIn('KR', codes)
        self.assertGreater(len(codes), 1)
        counts = collections.Counter(lodging.destination_id for lodging in self.lodgings)
        self.assertLessEqual(max(counts.values()), lodgings.PER_CITY)

    def test_values_are_valid(self):
        for lodging in self.lodgings:
            lodging.full_clean(validate_unique=False, validate_constraints=False)
            self.assertLessEqual(set(lodging.facilities), set(Lodging.FACILITIES))
            self.assertLessEqual(set(lodging.facilities.values()), {True, False})
            self.assertLessEqual(set(lodging.nearby), set(lodgings.NEARBY_TAGS))
            self.assertIn(lodging.grade, (None, 1, 2, 3, 4, 5))
            self.assertIn(lodging.source, ('TourAPI', 'OpenStreetMap'))
            self.assertNotEqual(lodging.price, 0)

    def test_lodging_is_in_its_city(self):
        for lodging in self.lodgings:
            city = lodging.destination
            distance = common.distance_km(
                lodging.latitude, lodging.longitude, city.latitude, city.longitude
            )
            self.assertLess(distance, 80, f'{city} {lodging}')

    def test_file_has_no_key(self):
        text = lodgings.FIXTURE_PATH.read_text(encoding='utf-8')
        self.assertNotIn('serviceKey', text)
        self.assertEqual(len(json.loads(text)), len(self.lodgings))

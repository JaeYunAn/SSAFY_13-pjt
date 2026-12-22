"""숙소 추천 테스트. AI는 부르지 않고 가짜 답을 쓴다."""
import json
from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from places.models import Destination, Lodging

from . import lodging_scoring
from .models import LodgingRecommendation, Trip
from .tests import TRIPS, TripTestCase

KM = 1 / 111.195  # 위도로 1km


class LodgingTestCase(TripTestCase):
    """부산의 좌표와 관광지는 모두 위도 35, 경도 129에 있다."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.far = cls.lodging('먼 호텔', 5)
        cls.middle = cls.lodging('중간 펜션', 2, kind='펜션·독채')
        cls.near = cls.lodging('가까운 호텔', 0.5, facilities={'parking': True})
        cls.in_osaka = cls.lodging('오사카 호텔', 0, destination=cls.osaka)

    @classmethod
    def lodging(cls, name, km, **fields):
        return Lodging.objects.create(**{
            'destination': cls.busan, 'name': name, 'kind': '호텔',
            'latitude': 35 + km * KM, 'longitude': 129,
            'source': 'TourAPI', 'source_id': name, **fields,
        })

    def setUp(self):
        super().setUp()
        logs = patch('trips.lodging_reasons.logger')
        logs.start()
        self.addCleanup(logs.stop)
        self.my_trip = self.trip(destination=self.busan)

    def url(self, trip=None):
        return f'{TRIPS}{(trip or self.my_trip).pk}/lodging-recommendations/'

    def recommend(self, **preferences):
        """선택 설문에 답하고 숙소를 추천받는다."""
        self.my_trip.preferences = preferences
        self.my_trip.save()
        response = self.client.post(self.url())
        self.assertEqual(response.status_code, 201, response.data)
        return response.data

    @staticmethod
    def names(rows):
        return [row['name'] for row in rows]


class LodgingRecommendationTests(LodgingTestCase):
    def test_recommend_and_read_again(self):
        rows = self.recommend()
        self.assertEqual(self.names(rows), ['가까운 호텔', '중간 펜션', '먼 호텔'])
        self.assertEqual([row['rank'] for row in rows], [1, 2, 3])
        self.assertEqual([row['score'] for row in rows], [100, 50, 0])
        first = rows[0]
        self.assertEqual(first['lodging'], self.near.pk)
        self.assertEqual(
            (first['latitude'], first['longitude']), (self.near.latitude, self.near.longitude),
        )
        self.assertEqual(first['facilities'], {'parking': True})
        self.assertEqual(
            first['score_detail'],
            {'location': 45, 'kind': None, 'facilities': None, 'price': None},
        )
        self.assertEqual(first['distances'], {'city_center': 500, 'attractions_nearby': 500})
        self.assertEqual(first['price'], None)
        self.assertIn('직선거리로 약 500m', first['ai_reason'])

        self.ask.reset_mock()
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, rows)
        self.ask.assert_not_called()

    def test_recommending_again_replaces_the_result(self):
        self.recommend()
        rows = self.recommend(lodging_types=['펜션·독채'])
        self.assertEqual(LodgingRecommendation.objects.count(), 3)
        self.assertEqual(self.client.get(self.url()).data, rows)

    def test_only_five(self):
        for number in range(5):
            self.lodging(f'새 호텔 {number}', 1)
        self.assertEqual(len(self.recommend()), 5)

    def test_before_choosing_destination(self):
        trip = self.trip()
        self.assertEqual(self.client.get(self.url(trip)).data, [])
        response = self.client.post(self.url(trip))
        self.assertEqual(response.status_code, 400)
        self.assertIn('여행지를 먼저', response.data['detail'])

    def test_city_without_lodgings(self):
        trip = self.trip(destination=self.city('대구', '문화'))
        response = self.client.post(self.url(trip))
        self.assertEqual((response.status_code, response.data), (200, []))
        self.ask.assert_not_called()

    def test_other_persons_trip(self):
        trip = self.trip(user=self.other, destination=self.busan)
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url(trip)).status_code, 403)
            self.assertEqual(method(f'{TRIPS}99999/lodging-recommendations/').status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url(trip)).status_code, 401)

    def test_same_score_order(self):
        Lodging.objects.all().delete()
        self.lodging('나호텔', 0.5)
        self.lodging('가호텔', 0.5)
        self.lodging('더 가까운 호텔', 0.3)
        self.lodging('시설이 더 확인된 호텔', 0.9, facilities={'wifi': True, 'gym': True})
        self.lodging('시설이 하나 확인된 호텔', 0.2, facilities={'wifi': True})
        rows = self.recommend(lodging_facilities=['wifi', 'gym'])
        self.assertEqual({row['score'] for row in rows}, {100})
        self.assertEqual(self.names(rows), [
            '시설이 더 확인된 호텔', '시설이 하나 확인된 호텔',  # 확인된 항목이 많은 곳
            '더 가까운 호텔', '가호텔', '나호텔',                # 가까운 곳, 이름 순서
        ])

    def test_price_for_the_whole_group(self):
        Lodging.objects.filter(pk=self.near.pk).update(price=80000, capacity=2)
        self.my_trip.people = 5
        first = self.recommend(nightly_lodging_budget=240000)[0]
        self.assertEqual((first['rooms'], first['total_price']), (3, 240000))
        self.assertEqual(first['score_detail']['price'], 15)

    def test_wanted_attractions(self):
        # 가고 싶은 관광지를 고르면 그곳까지의 거리로 계산한다.
        self.beach.latitude = 35 + 5 * KM
        self.beach.save()
        self.my_trip.wanted_attractions.set([self.beach])
        self.assertEqual(self.recommend()[0]['name'], '먼 호텔')


class ChooseLodgingTests(LodgingTestCase):
    def test_choose_and_cancel(self):
        response = self.patch(self.my_trip.pk, lodging=self.near.pk)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            (response.data['lodging'], response.data['lodging_name']),
            (self.near.pk, '가까운 호텔'),
        )
        detail = self.client.get(f'{TRIPS}{self.my_trip.pk}/').data
        self.assertEqual(detail['lodging'], self.near.pk)
        response = self.patch(self.my_trip.pk, lodging=None)
        self.assertEqual((response.status_code, response.data['lodging']), (200, None))

    def test_lodging_in_another_city(self):
        response = self.patch(self.my_trip.pk, lodging=self.in_osaka.pk)
        self.assertEqual(response.status_code, 400)
        self.assertIn('여행지에 있는 숙소', response.data['lodging'][0])
        self.assertEqual(self.patch(self.trip().pk, lodging=self.near.pk).status_code, 400)
        self.assertEqual(
            self.patch(
                self.my_trip.pk, destination=self.osaka.pk, lodging=self.in_osaka.pk
            ).status_code, 200,
        )

    def test_list_does_not_show_lodging(self):
        self.patch(self.my_trip.pk, lodging=self.near.pk)
        self.assertNotIn('가까운 호텔', json.dumps(
            self.client.get(TRIPS).json(), ensure_ascii=False
        ))

    def test_choosing_lodging_keeps_the_result(self):
        self.recommend()
        self.patch(self.my_trip.pk, lodging=self.near.pk, title='새 제목')
        self.assertEqual(self.my_trip.lodging_recommendations.count(), 3)

    def test_own_lodging_with_a_known_name_is_the_base(self):
        """따로 정한 숙소(Q18)가 수집한 숙소에 있으면 일정의 거점으로 쓴다."""
        def answers(name):
            anchor = {'name': name, 'address': '부산 어딘가'}
            return {'lodging_status': '정했어요', 'lodging_anchor': anchor}

        response = self.client.post(TRIPS, {
            'purpose': '문화', 'start_date': '2027-01-10', 'end_date': '2027-01-12', 'people': 2,
            'destination': self.busan.pk, 'preferences': answers(' 가까운호텔 '),
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['lodging'], self.near.pk)
        pk = response.data['id']
        # 다른 도시의 숙소, 모르는 이름, 기호만 있는 이름은 거점이 되지 않는다.
        for name in ('오사카 호텔', '없는 호텔', '!!'):
            self.assertIsNone(self.patch(pk, preferences=answers(name)).data['lodging'], name)
        self.assertEqual(
            self.patch(pk, preferences=answers('중간-펜션')).data['lodging'], self.middle.pk
        )
        self.assertIsNone(self.patch(pk, destination=self.osaka.pk).data['lodging'])

    def test_changes_that_remove_lodging(self):
        cases = {
            'destination': (self.osaka.pk, None),
            'preferences': ({'lodging_status': '정했어요'}, None),
            'people': (3, self.near),
            'wanted_attractions': ([self.beach.pk], self.near),
        }
        for name, (value, expected) in cases.items():
            with self.subTest(name):
                self.my_trip = self.trip(destination=self.busan)
                self.recommend()
                self.patch(self.my_trip.pk, lodging=self.near.pk)
                self.assertEqual(self.patch(self.my_trip.pk, **{name: value}).status_code, 200)
                trip = Trip.objects.get(pk=self.my_trip.pk)
                self.assertEqual(trip.lodging, expected)
                # 조건이 바뀌었으므로 추천 결과는 모두 지운다.
                self.assertEqual(trip.lodging_recommendations.count(), 0)


class LodgingReasonTests(LodgingTestCase):
    def answer(self, reasons):
        self.ask.side_effect = None
        self.ask.return_value = reasons

    def test_ai_reason(self):
        self.answer({'reasons': {str(self.near.pk): ' 가깝습니다.\n 좋습니다. ', '0': '없는 숙소'}})
        rows = self.recommend()
        self.assertEqual(rows[0]['ai_reason'], '가깝습니다. 좋습니다.')
        self.assertIn('직선거리', rows[1]['ai_reason'])  # 답이 없으면 기본 문구
        self.assertEqual(self.ask.call_count, 1)

    def test_strange_ai_answers(self):
        for answer in (None, [], {}, {'reasons': []}, {'reasons': {str(self.near.pk): 3}}):
            self.answer(answer)
            self.assertIn('직선거리', self.recommend()[0]['ai_reason'])

    def test_basic_reason(self):
        self.assertIn('자료가 없어 확인이 필요', self.recommend(
            nightly_lodging_budget=100000)[0]['ai_reason'])
        self.assertIn('주차장', self.recommend(
            lodging_facilities=['parking'])[0]['ai_reason'])

    def test_what_is_sent_to_ai(self):
        self.my_trip.wanted_attractions.set([self.beach])
        Lodging.objects.filter(pk=self.near.pk).update(address='부산 비밀로 1')
        self.recommend(
            lodging_facilities=['wifi', 'parking'], city_center=2, lodging_area_safety=2,
            lodging_anchor={'name': '비밀숙소', 'address': '비밀주소'},
            lodging_status='정했어요', meal_preferences=['한식'],
        )
        prompt = self.ask.call_args.args[0]
        for text in ('도심', '무료 Wi-Fi', '500m', '확인 필요', f'"번호": {self.near.pk}'):
            self.assertIn(text, prompt)
        for text in ('me-secret-id', '내비밀별명', '비밀숙소', '비밀주소', '한식', '오사카 호텔'):
            self.assertNotIn(text, prompt)
        # 숙소 이름과 주소는 보내지 않고 번호로만 구분한다(설계 6장).
        for text in ('가까운 호텔', '중간 펜션', '먼 호텔', '부산 비밀로 1'):
            self.assertNotIn(text, prompt)


class LodgingScoreTests(SimpleTestCase):
    @staticmethod
    def lodging(**fields):
        return Lodging(**{'kind': '호텔', **fields})

    def test_location(self):
        score = lodging_scoring.location_score
        # 1km까지 만점, 3km부터 0점
        for meters, expected in ((0, 45), (1000, 45), (2000, 22.5), (3000, 0), (9000, 0), (None, 0)):
            self.assertEqual(score({}, {'attractions_nearby': meters}), expected, meters)
        # 중요도가 클수록 많이 반영한다.
        answers = {'transit_nearby': 2, 'shops_nearby': 1, 'city_center': 0}
        self.assertEqual(score(answers, {'transit_nearby': 100, 'shops_nearby': None}), 30)
        # 자료가 없는 곳은 빼고 계산한다.
        self.assertEqual(score(answers, {'transit_nearby': 100, 'city_center': 9000}), 45)
        # 고른 곳을 하나도 못 재면 관광지까지의 거리로 계산한다.
        self.assertEqual(score(answers, {'city_center': 0, 'attractions_nearby': 2000}), 22.5)
        self.assertIsNone(score(answers, {'city_center': 0}))

    def test_kind(self):
        def score(answers, **fields):
            return lodging_scoring.kind_score(answers, self.lodging(**fields))

        self.assertIsNone(score({}, grade=3))
        self.assertIsNone(score({'lodging_types': [], 'lodging_grade': '상관없음'}, grade=3))
        self.assertEqual(score({'lodging_types': ['호텔', '리조트']}), 20)
        self.assertEqual(score({'lodging_types': ['리조트']}), 0)
        for grade, number in (('실속형', 1), ('실속형', 2), ('표준형', 3), ('고급형', 4), ('고급형', 5)):
            self.assertEqual(score({'lodging_grade': grade}, grade=number), 20)
        self.assertEqual(score({'lodging_grade': '고급형'}, grade=3), 0)
        self.assertIsNone(score({'lodging_grade': '고급형'}))
        both = {'lodging_types': ['호텔'], 'lodging_grade': '고급형'}
        self.assertEqual(score(both, grade=2), 10)
        self.assertEqual(score(both), 20)  # 등급을 모르면 종류로만

    def test_facilities(self):
        def score(wanted, **facilities):
            return lodging_scoring.facilities_score(
                {'lodging_facilities': wanted}, self.lodging(facilities=facilities)
            )

        self.assertIsNone(score([], wifi=True))
        self.assertIsNone(score(['wifi'], pool=True))
        self.assertEqual(score(['wifi', 'pool'], wifi=True, pool=False), 10)
        # 확인되지 않은 시설 때문에 점수를 깎지 않는다.
        self.assertEqual(score(['wifi', 'pool'], wifi=True), 20)

    def test_price(self):
        def score(budget, price=100000, people=2, capacity=None):
            trip = Trip(people=people, preferences={'nightly_lodging_budget': budget})
            return lodging_scoring.price_score(
                trip, self.lodging(price=price, capacity=capacity)
            )

        self.assertIsNone(score(None))
        self.assertIsNone(score(100000, price=None))
        self.assertEqual(score(100000), 15)
        self.assertEqual(score(80000), 7.5)
        self.assertEqual(score(60000), 0)
        self.assertEqual(score(0), 0)
        self.assertEqual(score(200000, people=3), 15)            # 2명씩 객실 2개
        self.assertEqual(score(199999, people=3, capacity=4), 15)  # 객실 1개


class LodgingRealDataTests(TestCase):
    """저장소에 있는 여행지와 숙소로 확인"""

    @classmethod
    def setUpTestData(cls):
        call_command('loaddata', 'places', 'lodgings', verbosity=0)
        cls.user = get_user_model().objects.create_user('real', nickname='회원')

    def rank(self, name, **preferences):
        trip = Trip.objects.create(
            user=self.user, title='여행', purpose='자연', people=2, preferences=preferences,
            start_date=date(2027, 1, 10), end_date=date(2027, 1, 12),
            destination=Destination.objects.get(name=name),
        )
        return lodging_scoring.rank_lodgings(trip)

    def test_wide_islands_have_no_center(self):
        cities = set(Destination.objects.values_list('name', 'country_code'))
        self.assertLessEqual(lodging_scoring.NO_CENTER, cities)
        self.assertNotIn('city_center', self.rank('제주')[0]['distances'])
        self.assertIn('city_center', self.rank('서울')[0]['distances'])

    def test_five_places(self):
        for name in ('서울', '단양'):
            results = self.rank(name, lodging_types=['호텔'], lodging_facilities=['parking'])
            self.assertEqual(len(results), 5)
            self.assertEqual(results[0]['lodging'].kind, '호텔')

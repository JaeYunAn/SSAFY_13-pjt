"""설문에서 여러 도시와 박 수를 함께 고르기(API 17·20의 stay_plan) 테스트. AI는 부르지 않는다."""
from places.models import Attraction, Lodging

from .models import Trip
from .tests import TRIPS, TripTestCase


class StayPlanTests(TripTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.hongkong = cls.city('홍콩', '문화', country_code='HK', latitude=22.2783, longitude=114.1586)
        cls.macau = cls.city('마카오', '문화', country_code='MO', latitude=22.19, longitude=113.5381)
        cls.beijing = cls.city('베이징', '문화', country_code='CN', latitude=39.904, longitude=116.4075)
        cls.ruins = Attraction.objects.get(destination=cls.macau)
        cls.hotel = Lodging.objects.create(
            destination=cls.hongkong, name='홍콩호텔', kind='호텔', address='홍콩 1',
            latitude=22.28, longitude=114.16, source='OpenStreetMap', source_id='hk1',
        )

    def plan(self, *rows):
        return [{'destination': city.pk, 'nights': nights} for city, nights in rows]

    def hongkong_trip(self, *rows, **fields):
        # 1월 10일부터 22일까지 12박
        return self.create(
            destination=self.hongkong.pk, end_date='2027-01-22',
            stay_plan=self.plan(*rows), **fields,
        )

    def stays(self, trip_id):
        return [
            (row['destination_name'], row['nights'], row['lodging_name'])
            for row in self.client.get(f'{TRIPS}{trip_id}/').data['stays']
        ]

    def test_survey_cities_become_stays(self):
        response = self.hongkong_trip((self.hongkong, 9), (self.macau, 3))
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn('stay_plan', response.data)
        self.assertEqual(response.data['destination'], self.hongkong.pk)
        self.assertEqual(
            self.stays(response.data['id']), [('홍콩', 9, None), ('마카오', 3, None)]
        )
        listed = self.client.get(TRIPS).data['results'][0]
        self.assertEqual(listed['cities'], ['홍콩', '마카오'])

    def test_no_limit_on_city_count(self):
        # 10곳을 넘어도 된다. 구간마다 1박 이상이라 12박이면 12구간까지다.
        rows = [(self.hongkong, 1), (self.macau, 1)] * 6
        response = self.hongkong_trip(*rows)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(len(response.data['stays']), 12)
        trip_id = response.data['id']
        response = self.client.put(
            f'{TRIPS}{trip_id}/stays/', {'stays': self.plan(*rows)}, format='json'
        )
        self.assertEqual(response.status_code, 200, response.data)
        response = self.hongkong_trip(*rows, (self.macau, 1))
        self.assertEqual(response.status_code, 400)
        self.assertIn('12박이 되어야', str(response.data['stay_plan']))

    def test_one_city_has_no_stays(self):
        response = self.create(destination=self.hongkong.pk, end_date='2027-01-22', stay_plan=[])
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['stays'], [])

    def test_wanted_places_of_other_cities(self):
        response = self.hongkong_trip(wanted_attractions=[self.ruins.pk])
        self.assertEqual(response.status_code, 400)
        response = self.hongkong_trip(
            (self.hongkong, 9), (self.macau, 3), wanted_attractions=[self.ruins.pk]
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['wanted_attractions'], [self.ruins.pk])

    def test_dropping_a_city_drops_its_places(self):
        response = self.hongkong_trip(
            (self.hongkong, 9), (self.macau, 3), wanted_attractions=[self.ruins.pk]
        )
        trip_id = response.data['id']
        response = self.patch(trip_id, stay_plan=[])
        self.assertEqual(response.status_code, 400)
        self.assertIn('홍콩의 관광지만', str(response.data['wanted_attractions']))
        response = self.patch(trip_id, stay_plan=[], wanted_attractions=[])
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['stays'], [])

    def test_wrong_plan_saves_nothing(self):
        cases = [
            (self.hongkong_trip((self.hongkong, 9), (self.macau, 2)), '12박이 되어야'),
            (self.hongkong_trip((self.hongkong, 9), (self.beijing, 3)), '같은 나라의 여행지만'),
            (self.hongkong_trip((self.macau, 6), (self.macau, 6)), '대표 여행지인 홍콩'),
            (self.hongkong_trip((self.hongkong, 12)), '두 개 이상'),
            (
                self.create(
                    destination=self.hongkong.pk, end_date='2027-01-10',
                    stay_plan=self.plan((self.hongkong, 1), (self.macau, 1)),
                ),
                '2박 이상',
            ),
            (self.hongkong_trip((self.hongkong, 9), (self.macau, 0)), '1'),
        ]
        for response, message in cases:
            self.assertEqual(response.status_code, 400)
            self.assertIn('stay_plan', response.data)
            self.assertIn(message, str(response.data['stay_plan']))
        self.assertFalse(Trip.objects.exists())

    def test_editing_keeps_chosen_lodging_and_can_end_stays(self):
        trip_id = self.hongkong_trip((self.hongkong, 9), (self.macau, 3)).data['id']
        stays = self.client.get(f'{TRIPS}{trip_id}/stays/').data
        response = self.client.patch(
            f'{TRIPS}{trip_id}/stays/{stays[0]["id"]}/', {'lodging': self.hotel.pk}, format='json'
        )
        self.assertEqual(response.status_code, 200, response.data)

        # 같은 도시 순서로 박 수와 기간을 바꾸면 고른 숙소는 그대로다.
        response = self.patch(
            trip_id, end_date='2027-01-20',
            stay_plan=self.plan((self.hongkong, 7), (self.macau, 3)),
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.stays(trip_id), [('홍콩', 7, '홍콩호텔'), ('마카오', 3, None)])

        # 기간과 맞지 않으면 아무것도 바꾸지 않는다.
        response = self.patch(trip_id, stay_plan=self.plan((self.hongkong, 2), (self.macau, 3)))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.stays(trip_id), [('홍콩', 7, '홍콩호텔'), ('마카오', 3, None)])

        # 한 도시로 줄이면 구간을 지우고, 홍콩에서 고른 숙소를 여행의 숙소로 남긴다.
        response = self.patch(trip_id, stay_plan=[])
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['stays'], [])
        self.assertEqual(response.data['lodging'], self.hotel.pk)

    def test_changing_main_city_replaces_stays(self):
        trip_id = self.hongkong_trip((self.hongkong, 9), (self.macau, 3)).data['id']
        response = self.patch(
            trip_id, destination=self.macau.pk,
            stay_plan=self.plan((self.macau, 4), (self.hongkong, 8)),
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.stays(trip_id), [('마카오', 4, None), ('홍콩', 8, None)])

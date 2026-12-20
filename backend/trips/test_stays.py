"""숙소 구간(숙소 옮기기, 여러 도시 여행)과 함께 다닐 도시 추천 테스트. AI는 부르지 않는다."""
from datetime import date, datetime, time
from unittest.mock import patch

from places.models import Attraction, Lodging

from . import routes
from .models import LodgingRecommendation, Recommendation, ScheduleItem, TripStay
from .schedule_ai import build_items, pick_candidates, travel_minutes
from .stays import day_stays, stay_trip, stays_of
from .test_schedules import KEYS, KM, SUNDAY, ScheduleTestCase, fake_server
from .tests import TRIPS

MONDAY, TUESDAY, WEDNESDAY = '2027-01-11', '2027-01-12', '2027-01-13'
SEOUL = 35 + 325 * KM  # 부산(위도 35)에서 북쪽으로 325km


class StayTestCase(ScheduleTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # 부산에서 76km인 경주, 325km인 서울. 오사카는 다른 나라다.
        cls.gyeongju = cls.city('경주', latitude=35 + 76 * KM)
        Attraction.objects.create(
            destination=cls.gyeongju, name='경주 문화', category='문화', latitude=35 + 76 * KM,
            longitude=129, source='Wikidata', source_id='경주문화',
        )
        cls.seoul = cls.city('서울', latitude=SEOUL)
        cls.palace, cls.seoul_food = (
            Attraction.objects.create(
                destination=cls.seoul, name=f'서울 {category}', category=category,
                latitude=SEOUL, longitude=129, source='Wikidata', source_id=f'서울{category}',
            )
            for category in ('문화', '맛집')
        )
        cls.seoul_hotel = Lodging.objects.create(
            destination=cls.seoul, name='서울비밀호텔', kind='호텔', address='서울비밀주소',
            latitude=SEOUL, longitude=129, source='TourAPI', source_id='seoul-hotel',
        )
        cls.second_hotel = Lodging.objects.create(
            destination=cls.busan, name='두번째호텔', kind='호텔', address='부산 2',
            latitude=35 + 2 * KM, longitude=129, source='TourAPI', source_id='second-hotel',
        )

    def setUp(self):
        super().setUp()
        # 1월 10일부터 4박 5일
        self.my_trip.end_date = date(2027, 1, 14)
        self.my_trip.save()

    @property
    def url(self):
        return f'{TRIPS}{self.my_trip.pk}/stays/'

    def put(self, *stays):
        return self.client.put(self.url, {'stays': list(stays)}, format='json')

    def split(self, *stays):
        response = self.put(*stays)
        self.assertEqual(response.status_code, 200, response.data)
        self.my_trip.refresh_from_db()
        return response.data

    def busan_seoul(self):
        return self.split(
            {'destination': self.busan.pk, 'nights': 2},
            {'destination': self.seoul.pk, 'nights': 2, 'lodging': self.seoul_hotel.pk},
        )


class StayApiTests(StayTestCase):
    def test_no_stays_means_one_stay(self):
        self.assertEqual(self.client.get(self.url).data, [])
        stays = stays_of(self.my_trip)
        self.assertEqual(len(stays), 1)
        self.assertEqual(
            (stays[0].destination, stays[0].lodging, stays[0].nights, stays[0].check_out),
            (self.busan, self.hotel, 4, date(2027, 1, 14)),
        )
        self.assertEqual(self.client.get(f'{TRIPS}{self.my_trip.pk}/').data['stays'], [])

    def test_destination_lists_same_country_cities(self):
        response = self.client.get(f'/api/v1/destinations/{self.busan.pk}/')
        self.assertEqual(response.data['country_cities'], [
            {'id': self.gyeongju.pk, 'name': '경주', 'distance_km': 76, 'sights': 1},
            {'id': self.seoul.pk, 'name': '서울', 'distance_km': 325, 'sights': 1},
        ])
        self.assertEqual([city['name'] for city in response.data['nearby']], ['경주'])

    def test_split_moves_chosen_lodging_into_its_city(self):
        data = self.busan_seoul()
        self.assertEqual(
            [(row['destination_name'], row['nights'], row['check_in'], row['check_out'],
              row['lodging_name']) for row in data],
            [('부산', 2, '2027-01-10', '2027-01-12', '비밀호텔'),
             ('서울', 2, '2027-01-12', '2027-01-14', '서울비밀호텔')],
        )
        self.assertEqual(data[1]['lodging_location'], {'lat': SEOUL, 'lng': 129})
        # 고른 숙소는 첫 구간으로 옮겨서 여행의 숙소는 비운다.
        self.assertIsNone(self.my_trip.lodging)
        trip = self.client.get(f'{TRIPS}{self.my_trip.pk}/').data
        self.assertEqual([row['destination_name'] for row in trip['stays']], ['부산', '서울'])
        self.assertEqual(self.client.get(self.url).data, data)
        listed = self.client.get(TRIPS).data['results'][0]
        self.assertEqual(listed['cities'], ['부산', '서울'])

    def test_replacing_keeps_same_city_in_same_place(self):
        first = self.busan_seoul()
        again = self.split(
            {'destination': self.busan.pk, 'nights': 1},
            {'destination': self.seoul.pk, 'nights': 3},
        )
        self.assertEqual([row['id'] for row in again], [row['id'] for row in first])
        self.assertEqual(again[1]['lodging_name'], '서울비밀호텔')  # 보내지 않은 숙소는 둔다.
        changed = self.split(
            {'destination': self.seoul.pk, 'nights': 1},
            {'destination': self.busan.pk, 'nights': 3, 'lodging': None},
        )
        self.assertNotIn(changed[0]['id'], [row['id'] for row in first])
        self.assertIsNone(changed[1]['lodging'])

    def test_same_city_lodging_change(self):
        data = self.split(
            {'destination': self.busan.pk, 'nights': 2},
            {'destination': self.busan.pk, 'nights': 2, 'lodging': self.second_hotel.pk},
        )
        self.assertEqual([row['lodging_name'] for row in data], ['비밀호텔', '두번째호텔'])

    def test_empty_list_goes_back_to_one_stay(self):
        self.busan_seoul()
        self.assertEqual(self.split(), [])
        self.assertEqual(self.my_trip.lodging, self.hotel)  # 대표 여행지 구간의 숙소로 돌아간다.

    def test_rejects_wrong_plans(self):
        busan, seoul = self.busan.pk, self.seoul.pk
        cases = [
            [{'destination': busan, 'nights': 4}],
            [{'destination': busan, 'nights': 2}, {'destination': seoul, 'nights': 1}],
            [{'destination': busan, 'nights': 2}, {'destination': seoul, 'nights': 0}],
            [{'destination': busan, 'nights': 2}, {'destination': self.osaka.pk, 'nights': 2}],
            [{'destination': self.gyeongju.pk, 'nights': 2}, {'destination': seoul, 'nights': 2}],
            [{'destination': busan, 'nights': 2},
             {'destination': seoul, 'nights': 2, 'lodging': self.hotel.pk}],
            [{'destination': busan, 'nights': 1}] * 11,
        ]
        for stays in cases:
            response = self.put(*stays)
            self.assertEqual(response.status_code, 400, stays)
            self.assertIn('stays', response.data)
        self.assertFalse(TripStay.objects.exists())

        no_city = self.trip(end_date=date(2027, 1, 14))
        response = self.client.put(
            f'{TRIPS}{no_city.pk}/stays/', {'stays': cases[1]}, format='json'
        )
        self.assertEqual(response.status_code, 400)
        other = self.trip(user=self.other, destination=self.busan)
        self.assertEqual(self.client.get(f'{TRIPS}{other.pk}/stays/').status_code, 403)

    def test_choose_lodging_for_a_stay(self):
        busan_stay = self.busan_seoul()[0]
        url = f'{self.url}{busan_stay["id"]}/'
        response = self.client.patch(url, {'lodging': self.second_hotel.pk}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['lodging_name'], '두번째호텔')
        self.assertEqual(response.data['check_out'], '2027-01-12')
        response = self.client.patch(url, {'lodging': self.seoul_hotel.pk}, format='json')
        self.assertEqual(response.status_code, 400)
        response = self.client.patch(url, {'lodging': None}, format='json')
        self.assertIsNone(response.data['lodging'])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.patch(f'{self.url}99999/', {}).status_code, 404)

    def test_trip_lodging_is_chosen_per_stay(self):
        self.busan_seoul()
        response = self.patch(self.my_trip.pk, lodging=self.hotel.pk)
        self.assertEqual(response.status_code, 400)
        self.assertIn('lodging', response.data)

    def test_destination_change_removes_stays(self):
        self.busan_seoul()
        response = self.patch(self.my_trip.pk, destination=self.seoul.pk)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(TripStay.objects.exists())

    def test_own_lodging_clears_stay_lodgings(self):
        self.busan_seoul()
        response = self.patch(self.my_trip.pk, preferences={'lodging_status': '정했어요'})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual([row['lodging'] for row in response.data['stays']], [None, None])

    def test_date_change_fits_last_stay(self):
        self.busan_seoul()
        response = self.patch(self.my_trip.pk, end_date='2027-01-16')
        self.assertEqual([row['nights'] for row in response.data['stays']], [2, 4])
        response = self.patch(self.my_trip.pk, end_date='2027-01-13')
        self.assertEqual([row['nights'] for row in response.data['stays']], [2, 1])
        # 서울 구간이 0박이 되면 지우고, 한 구간만 남으면 구간을 모두 지운다.
        response = self.patch(self.my_trip.pk, end_date='2027-01-12')
        self.assertEqual(response.data['stays'], [])
        self.assertEqual(response.data['lodging_name'], '비밀호텔')

    def test_day_stays(self):
        self.busan_seoul()
        stays = stays_of(self.my_trip)
        busan, seoul = stays
        for day, expected in (
            (10, (busan, busan)), (11, (busan, busan)), (12, (busan, seoul)),
            (13, (seoul, seoul)), (14, (seoul, seoul)),
        ):
            self.assertEqual(day_stays(stays, date(2027, 1, day)), expected, day)
        found = stay_trip(self.my_trip, seoul)
        self.assertEqual(
            (found.destination, found.start_date, found.end_date),
            (self.seoul, date(2027, 1, 12), date(2027, 1, 14)),
        )
        self.assertEqual(self.my_trip.destination, self.busan)  # 원래 여행은 그대로다.


class StayLodgingRecommendationTests(StayTestCase):
    def test_recommends_lodgings_of_each_stay(self):
        busan_stay, seoul_stay = self.busan_seoul()
        url = f'{TRIPS}{self.my_trip.pk}/lodging-recommendations/'
        response = self.client.post(f'{url}?stay={seoul_stay["id"]}')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual([row['name'] for row in response.data], ['서울비밀호텔'])
        response = self.client.post(f'{url}?stay={busan_stay["id"]}')
        self.assertEqual({row['name'] for row in response.data}, {'비밀호텔', '두번째호텔'})
        # 구간마다 따로 저장한다.
        self.assertEqual(
            [row['name'] for row in self.client.get(f'{url}?stay={seoul_stay["id"]}').data],
            ['서울비밀호텔'],
        )
        self.assertEqual(LodgingRecommendation.objects.count(), 3)
        self.assertEqual(self.client.get(url).data, [])
        self.assertEqual(self.client.get(f'{url}?stay=99999').status_code, 404)
        self.assertEqual(self.client.get(f'{url}?stay=abc').status_code, 404)

        # 구간을 바꿔도 같은 자리의 같은 도시는 추천을 그대로 둔다.
        self.split(
            {'destination': self.busan.pk, 'nights': 3},
            {'destination': self.seoul.pk, 'nights': 1},
        )
        self.assertEqual(LodgingRecommendation.objects.count(), 3)
        self.split()
        self.assertEqual(LodgingRecommendation.objects.count(), 0)


class StayRouteTests(StayTestCase):
    def test_route_from_stay_lodging(self):
        busan_stay, seoul_stay = self.busan_seoul()
        url = f'{TRIPS}{self.my_trip.pk}/routes/'
        response = self.client.get(url, {'from': f'stay-{busan_stay["id"]}', 'to': 'lodging'})
        self.assertEqual(response.status_code, 400)  # 여행의 숙소는 구간으로 옮겼다.
        response = self.client.get(
            url, {'from': f'stay-{busan_stay["id"]}', 'to': f'stay-{seoul_stay["id"]}'}
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.client.get(url, {'from': 'stay-x', 'to': 'stay-1'}).status_code, 400)


# ODsay의 도시 사이 경로(searchType 1). 요금은 totalPayment에 있고 역 사이 시간만 준다.
INTERCITY = {'result': {'searchType': 1, 'path': [{
    'pathType': 11,
    'info': {'totalTime': 138, 'totalPayment': 54400},
    'subPath': [{'trafficType': 4, 'sectionTime': 138, 'startName': '서울', 'endName': '부산'}],
}]}}


class IntercityRouteTests(StayTestCase):
    def test_reads_intercity_route(self):
        with patch.dict('os.environ', KEYS), patch(
            'trips.routes.urllib.request.urlopen', side_effect=fake_server(INTERCITY)
        ):
            found = routes.route_options((SEOUL, 129), (35, 129), 2, True)
        transit = next(row for row in found['options'] if row['mode'] == 'transit')
        self.assertEqual(transit, {
            'mode': 'transit', 'minutes': 138 + routes.STATION_MINUTES, 'fare': 108800,
            'source': 'ODsay', 'detail': '기차 서울→부산', 'note': routes.STATION_NOTE,
        })

    def test_far_estimate_uses_train_speed(self):
        # 325km를 도시 안 속도(시속 20km)로 보면 1,278분이지만 기차 속도로 보면 279분이다.
        self.assertEqual(routes.estimate_minutes('transit', 325), 279)
        self.assertEqual(routes.estimate_minutes('transit', 10), 49)  # 가까운 곳은 그대로다.


class StayScheduleTests(StayTestCase):
    def make(self, *days):
        self.ask.side_effect = None
        self.ask.return_value = {'days': [{'date': day, 'items': items} for day, items in days]}
        response = self.client.post(f'{TRIPS}{self.my_trip.pk}/ai-schedules/', {}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return [(row['date'], row['start_time'], row['end_time'], row['title']) for row in response.data]

    def prompt(self):
        return self.ask.call_args.args[0]

    def test_travel_estimate_for_far_cities(self):
        # 325km: 기차는 325 × 1.3 ÷ 150km/h + 110분 = 279분, 자동차는 325 × 1.3 ÷ 90km/h + 45분 = 327분
        start, goal = (35, 129), (SEOUL, 129)
        self.assertEqual(travel_minutes(self.my_trip, start, goal), 279)
        self.my_trip.transport = '렌터카'
        self.assertEqual(travel_minutes(self.my_trip, start, goal), 327)

    def test_candidates_come_from_each_city(self):
        self.busan_seoul()
        found = pick_candidates(self.my_trip, set())
        self.assertEqual({place.destination for place in found}, {self.busan, self.seoul})

    def test_prompt_tells_city_of_each_day(self):
        self.busan_seoul()
        self.make((SUNDAY, [{'attraction': self.beach.pk, 'minutes': 60}]))
        prompt = self.prompt()
        self.assertIn('"숙소 구간": [\n  "부산 2박",\n  "서울 2박"\n ]', prompt)
        self.assertIn('"머무는 도시": "서울"', prompt)
        self.assertIn('"숙소 이동": "부산에서 서울(으)로"', prompt)
        self.assertIn('숙소를 옮기는 여행입니다.', prompt)
        places = prompt.split('[장소 목록]\n')[1]
        self.assertIn('"이름": "서울 문화",\n  "분류": "문화",\n  "위도": 37.9228,\n  "경도": 129.0,\n'
                      '  "도시": "서울",\n  "숙소에서 거리(km)": 0.0', places)
        # 숙소 이름과 주소는 AI에 보내지 않는다.
        for secret in ('비밀호텔', '비밀주소'):
            self.assertNotIn(secret, prompt)

    def test_moving_day_starts_with_lodging_move(self):
        self.busan_seoul()
        rows = self.make(
            (TUESDAY, [
                {'attraction': self.beach.pk, 'minutes': 60},  # 부산이라 이날은 넣지 않는다.
                {'attraction': self.palace.pk, 'minutes': 60},
            ]),
            (WEDNESDAY, [{'attraction': self.temple.pk, 'minutes': 60}]),
        )
        # 9:30에 부산 숙소에서 나와 279분 뒤(10분 단위로 올림) 서울 숙소에 닿는다. 서울 문화는 숙소 옆이다.
        self.assertEqual(rows, [
            (TUESDAY, '09:30', '14:10', '숙소 이동: 부산 → 서울'),
            (TUESDAY, '14:20', '15:20', '서울 문화'),
        ])

    def test_same_city_move(self):
        self.split(
            {'destination': self.busan.pk, 'nights': 2},
            {'destination': self.busan.pk, 'nights': 2, 'lodging': self.second_hotel.pk},
        )
        rows = self.make((TUESDAY, [{'attraction': self.beach.pk, 'minutes': 60}]))
        # 2km는 걷는 시간이 길어 대중교통으로 본다. 그래도 30분보다 짧으면 30분이다.
        self.assertEqual(rows[0][:3], (TUESDAY, '09:30', '10:00'))
        self.assertEqual(rows[0][3], '숙소 이동: 부산 안에서')
        self.assertIn('"숙소 이동": "같은 도시의 다른 숙소로"', self.prompt())

    def test_reschedule_after_move_starts_from_new_lodging(self):
        self.busan_seoul()
        stays = stays_of(self.my_trip)
        moved = ScheduleItem.objects.create(
            trip=self.my_trip, title='숙소 이동: 부산 → 서울', date=date(2027, 1, 12),
            start_time=time(9, 30), end_time=time(14, 10),
        )
        begin = datetime(2027, 1, 12, 15)
        plan = {date(2027, 1, 12): [(self.palace, 60)]}
        items = build_items(self.my_trip, plan, [moved], begin, stays)
        # 숙소 이동은 다시 넣지 않고, 서울 숙소 옆의 관광지에 걸어간다.
        self.assertEqual(
            [(item.title, item.start_time) for item in items], [('서울 문화', time(15, 10))]
        )

    def test_schedule_accepts_places_of_stay_cities(self):
        url = f'{TRIPS}{self.my_trip.pk}/schedules/'
        item = {'attraction': self.palace.pk, 'date': WEDNESDAY,
                'start_time': '10:00', 'end_time': '11:00'}
        self.assertEqual(self.client.post(url, item, format='json').status_code, 400)
        self.busan_seoul()
        self.assertEqual(self.client.post(url, item, format='json').status_code, 201)
        response = self.client.post(
            f'{TRIPS}{self.my_trip.pk}/ai-schedules/', {'must_visit': [self.palace.pk]},
            format='json',
        )
        self.assertNotEqual(response.status_code, 400)


class CompanionTests(StayTestCase):
    def recommend(self, answer):
        self.my_trip.preferences = {'day_trip': answer}
        self.my_trip.save()
        response = self.client.post(f'{TRIPS}{self.my_trip.pk}/recommendations/')
        self.assertEqual(response.status_code, 201, response.data)
        return {row['name']: row for row in response.data}

    def test_survey_answer(self):
        response = self.patch(self.my_trip.pk, preferences={'day_trip': '숙소 옮기기'})
        self.assertEqual(response.status_code, 200, response.data)

    def test_move_suggests_far_cities_and_split(self):
        busan = self.recommend('숙소 옮기기')['부산']
        self.assertEqual(
            [(city['name'], city['distance_km']) for city in busan['companions']],
            [(city['name'], city['distance_km']) for city in sorted(
                busan['companions'], key=lambda city: (-city['score'], city['distance_km'])
            )],
        )
        self.assertEqual({city['name'] for city in busan['companions']}, {'경주', '서울'})
        self.assertNotIn('오사카', {city['name'] for city in busan['companions']})
        # 4박이면 대표 여행지 3박, 함께 다닐 도시 1박
        self.assertEqual([row['nights'] for row in busan['stay_plan']], [3, 1])
        self.assertEqual(busan['stay_plan'][0]['name'], '부산')
        partner = next(
            city for city in busan['companions'] if city['name'] == busan['stay_plan'][1]['name']
        )
        expected = (busan['score'] * 3 + partner['score']) / 4
        self.assertEqual(busan['plan_score'], int(expected + 0.5))

    def test_islands_are_not_suggested(self):
        jeju = self.city('제주', '자연', latitude=35 - 270 * KM)
        busan = self.recommend('숙소 옮기기')['부산']
        self.assertNotIn(jeju.pk, [city['destination'] for city in busan['companions']])

    def test_five_nights_use_three_cities(self):
        self.my_trip.end_date = date(2027, 1, 15)
        busan = self.recommend('숙소 옮기기')['부산']
        self.assertEqual([row['nights'] for row in busan['stay_plan']], [3, 1, 1])
        # 함께 다닐 도시는 가까운 순서로 다닌다.
        self.assertEqual([row['name'] for row in busan['stay_plan']], ['부산', '경주', '서울'])

    def test_day_trip_suggests_nearby_only(self):
        busan = self.recommend('넣기')['부산']
        self.assertEqual([city['name'] for city in busan['companions']], ['경주'])
        self.assertEqual(busan['companions'][0]['sights'], 1)
        self.assertEqual((busan['stay_plan'], busan['plan_score']), ([], None))

    def test_one_city_suggests_nothing(self):
        busan = self.recommend('넣지 않기')['부산']
        self.assertEqual(busan['companions'], [])

    def test_changing_answer_clears_recommendations(self):
        self.recommend('넣기')
        self.patch(self.my_trip.pk, preferences={'day_trip': '숙소 옮기기'})
        self.assertFalse(Recommendation.objects.exists())


class StayCourseTests(StayTestCase):
    def test_public_course_shows_cities_without_lodging(self):
        self.busan_seoul()
        ScheduleItem.objects.create(
            trip=self.my_trip, attraction=self.palace, title='서울 문화', date=date(2027, 1, 13),
            start_time=time(10), end_time=time(11),
        )
        self.my_trip.is_public = True
        self.my_trip.save()
        listed = self.client.get('/api/v1/courses/', {'destination': self.seoul.pk}).data
        rows = listed['results'] if isinstance(listed, dict) else listed
        self.assertEqual([row['id'] for row in rows], [self.my_trip.pk])
        self.assertEqual(rows[0]['stays'], [
            {'destination': self.busan.pk, 'name': '부산', 'nights': 2},
            {'destination': self.seoul.pk, 'name': '서울', 'nights': 2},
        ])
        detail = self.client.get(f'/api/v1/courses/{self.my_trip.pk}/')
        self.assertNotIn('비밀호텔', str(detail.content.decode()))
        self.assertNotIn('서울비밀호텔', str(detail.content.decode()))
        empty = self.client.get('/api/v1/courses/', {'destination': self.gyeongju.pk}).data
        self.assertEqual(len(empty['results'] if isinstance(empty, dict) else empty), 0)

        self.client.force_authenticate(self.other)
        response = self.client.post(
            f'/api/v1/courses/{self.my_trip.pk}/copies/', {'start_date': '2027-03-01'},
            format='json',
        )
        self.assertEqual(response.status_code, 201, response.data)
        copied = TripStay.objects.filter(trip_id=response.data['id'])
        self.assertEqual(
            [(stay.destination, stay.nights, stay.lodging) for stay in copied],
            [(self.busan, 2, None), (self.seoul, 2, None)],
        )

"""근교 당일치기(설문 Q41)와 여행 기간에 맞춘 후보 수 테스트. AI는 부르지 않는다."""
from datetime import date, time

from places.models import Attraction
from places.nearby import nearby_destinations, schedule_destination_ids

from .models import ScheduleItem
from .schedule_ai import MAX_CANDIDATES, candidate_limit, pick_candidates, travel_minutes
from .test_schedules import KM, SUNDAY, ScheduleTestCase
from .tests import TRIPS

MONDAY = '2027-01-11'


class DayTripTests(ScheduleTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # 부산(위도 35)에서 북쪽으로 76km인 경주, 300km인 서울. 오사카는 좌표가 같아도 다른 나라다.
        cls.gyeongju = cls.city('경주', latitude=35 + 76 * KM)
        cls.seoul = cls.city('서울', '문화', latitude=35 + 300 * KM)
        cls.bulguksa, cls.forest, _ = (
            Attraction.objects.create(
                destination=cls.gyeongju, name=f'경주 {category}', category=category,
                latitude=35 + 76 * KM, longitude=129, source='Wikidata', source_id=f'경주{category}',
            )
            for category in ('문화', '자연', '맛집')
        )

    def day_trip(self, answer='넣기', **fields):
        self.my_trip.preferences = {'day_trip': answer}
        for name, value in fields.items():
            setattr(self.my_trip, name, value)
        self.my_trip.save()

    def prompt(self):
        return self.ask.call_args.args[0]

    def places_in_prompt(self):
        return self.prompt().split('[장소 목록]\n')[1]

    def test_nearby_is_same_country_within_100km(self):
        self.assertEqual(
            [(round(km), city.name) for km, city in nearby_destinations(self.busan)], [(76, '경주')]
        )
        self.assertEqual(
            schedule_destination_ids(self.busan), {self.busan.pk, self.gyeongju.pk}
        )
        self.assertEqual(nearby_destinations(self.osaka), [])
        self.assertEqual(schedule_destination_ids(None), set())

        response = self.client.get(f'/api/v1/destinations/{self.busan.pk}/')
        self.assertEqual(response.data['nearby'], [
            {'id': self.gyeongju.pk, 'name': '경주', 'country_code': 'KR', 'distance_km': 76,
             'sights': 2},
        ])

    def test_survey_answer(self):
        for answer in ('넣기', '넣지 않기', '상관없음'):
            response = self.client.patch(
                f'{TRIPS}{self.my_trip.pk}/', {'preferences': {'day_trip': answer}}, format='json'
            )
            self.assertEqual(response.status_code, 200, response.data)
        response = self.client.patch(
            f'{TRIPS}{self.my_trip.pk}/', {'preferences': {'day_trip': '예'}}, format='json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('day_trip', response.data['preferences'])

    def test_candidate_limit_follows_trip_length(self):
        self.assertEqual(candidate_limit(self.my_trip), 30)  # 3일 × 4곳 + 맛집 8곳은 30보다 적다.
        self.day_trip('넣지 않기', end_date=date(2027, 1, 17))
        self.assertEqual(candidate_limit(self.my_trip), 40)  # 8일 × 4곳 + 8곳
        self.my_trip.end_date = date(2027, 1, 23)
        self.assertEqual(candidate_limit(self.my_trip), MAX_CANDIDATES)  # 14일 × 4곳 + 8곳 = 64

        for number in range(70):
            self.place(f'관광지 {number}', km=number / 10)
        self.assertEqual(len(pick_candidates(self.my_trip, set())), MAX_CANDIDATES)

    def test_nearby_places_only_when_asked(self):
        self.answer_with(self.beach)
        for answer in ('넣지 않기', '상관없음'):
            self.day_trip(answer)
            self.assertNotIn(self.bulguksa, pick_candidates(self.my_trip, set()))
            self.client.post(f'{TRIPS}{self.my_trip.pk}/ai-schedules/', {}, format='json')
            self.assertNotIn('근교', self.prompt())

        self.day_trip()
        candidates = pick_candidates(self.my_trip, set())
        # 부산의 장소 뒤에 경주의 관광지를 붙인다(목적인 자연이 먼저). 근교의 맛집과 서울은 넣지 않는다.
        self.assertEqual(candidates[-2:], [self.forest, self.bulguksa])
        self.assertTrue(all(place.destination == self.busan for place in candidates[:-2]))
        self.client.post(f'{TRIPS}{self.my_trip.pk}/ai-schedules/', {}, format='json')
        self.assertIn('"근교": "경주"', self.places_in_prompt())
        self.assertIn('근교 당일치기를 하루쯤 넣고', self.prompt())
        self.assertEqual(self.ask.call_args.kwargs, {'timeout': 90})  # 긴 여행은 답이 길다.

    def answer_with(self, *places, day=SUNDAY):
        self.ask.side_effect = None
        self.ask.return_value = {'days': [{'date': day, 'items': [
            {'attraction': place.pk, 'minutes': 60} for place in places
        ]}]}

    def test_ai_schedule_with_a_day_trip(self):
        self.day_trip()
        self.answer_with(self.bulguksa, self.forest, day=MONDAY)
        response = self.client.post(f'{TRIPS}{self.my_trip.pk}/ai-schedules/', {}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        # 숙소에서 76km: 도시 안 속도(대중교통 시속 20km)면 307분이지만 고속버스·기차로 139분이다.
        # 같은 곳 사이에도 1분은 걷는다고 보므로 다음 장소는 13:00에 시작한다.
        self.assertEqual(
            [(row['date'], row['start_time'], row['end_time'], row['title']) for row in response.data],
            [(MONDAY, '11:50', '12:50', '경주 문화'), (MONDAY, '13:00', '14:00', '경주 자연')],
        )

    def test_travel_minutes_between_cities(self):
        home, gyeongju = (35, 129), (35 + 76 * KM, 129)
        self.assertEqual(travel_minutes(self.my_trip, home, gyeongju), 139)  # 98.8분 + 40분
        self.my_trip.transport = '렌터카'
        self.assertEqual(travel_minutes(self.my_trip, home, gyeongju), 110)  # 84.7분 + 25분
        # 가까운 곳은 지금처럼 도시 안 속도로 본다.
        near = (35 + 5 * KM, 129)
        self.assertEqual(travel_minutes(self.my_trip, home, near), 21)

    def test_schedule_can_hold_nearby_places(self):
        url = f'{TRIPS}{self.my_trip.pk}/schedules/'
        body = {'date': SUNDAY, 'start_time': '10:00', 'end_time': '11:00'}
        response = self.client.post(url, {**body, 'attraction': self.bulguksa.pk}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        far = self.seoul.attractions.first()
        response = self.client.post(
            url, {**body, 'start_time': '12:00', 'end_time': '13:00', 'attraction': far.pk},
            format='json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['attraction'], ['이 여행지나 근교 도시의 관광지를 골라 주세요.'])

        # 경주 일정이 있어도 여행지를 다시 보내거나 경주로 바꿀 수 있다. 300km 떨어진 서울로는 못 바꾼다.
        trip_url = f'{TRIPS}{self.my_trip.pk}/'
        self.assertEqual(
            self.client.patch(trip_url, {'destination': self.busan.pk}, format='json').status_code, 200
        )
        self.my_trip.refresh_from_db()
        self.assertEqual(self.my_trip.lodging, self.hotel)
        response = self.client.patch(trip_url, {'destination': self.seoul.pk}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('destination', response.data)

    def test_reschedule_can_save_a_day_trip(self):
        self.day_trip()
        later = ScheduleItem.objects.create(
            trip=self.my_trip, title='해변', date=date(2027, 1, 11), start_time=time(10),
            end_time=time(11), attraction=self.beach,
        )
        response = self.client.post(f'{TRIPS}{self.my_trip.pk}/reschedules/', {
            'from': f'{MONDAY}T09:00', 'reason': '기타', 'removed': [later.pk],
            'items': [{'date': MONDAY, 'start_time': '11:50', 'end_time': '12:50',
                       'title': '경주 문화', 'attraction': self.bulguksa.pk}],
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual([row['title'] for row in response.data], ['경주 문화'])

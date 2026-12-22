"""AI 일정 작성(API 24)과 이동 방법(API 45) 테스트. AI와 길찾기 서버는 부르지 않는다."""
import io
import json
import urllib.error
from datetime import date, time
from unittest.mock import patch

from django.test import SimpleTestCase

from places.models import Attraction, Lodging

from . import ai, routes, schedule_ai
from .models import ScheduleItem
from .tests import TRIPS, TripTestCase

KM = 1 / 111.195  # 위도 1도는 약 111km
SUNDAY = '2027-01-10'
NO_KEYS = {'ODSAY_API_KEY': '', 'NAVER_MAP_CLIENT_ID': '', 'NAVER_MAP_CLIENT_SECRET': ''}
KEYS = {
    'ODSAY_API_KEY': 'odsay-key', 'NAVER_MAP_CLIENT_ID': 'naver-id',
    'NAVER_MAP_CLIENT_SECRET': 'naver-secret',
}
ODSAY = {'result': {'path': [{
    'info': {'totalTime': 35, 'payment': 1500, 'totalWalk': 420},
    'subPath': [
        {'trafficType': 3},
        {'trafficType': 1, 'lane': [{'name': '부산 1호선'}]},
        {'trafficType': 2, 'lane': [{'busNo': '1003'}]},
        {'trafficType': 3},
    ],
}]}}
NAVER = {'code': 0, 'route': {'traoptimal': [{'summary': {
    'distance': 9000, 'duration': 1_230_000, 'taxiFare': 12000, 'tollFare': 0,
}}]}}


def fake_server(odsay=ODSAY, naver=NAVER):
    """ODsay와 네이버 대신 답한다. 예외를 주면 그 예외를 낸다."""

    def urlopen(request, timeout):
        answer = odsay if request.full_url.startswith(routes.ODSAY_URL) else naver
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(json.dumps(answer).encode())

    return urlopen


class ScheduleRuleTests(SimpleTestCase):
    def test_closed_on(self):
        monday, tuesday = date(2027, 1, 11), date(2027, 1, 12)
        self.assertTrue(schedule_ai.closed_on('09:00~18:00\n쉬는 날: 매주 월요일 / 1월 1일', monday))
        self.assertTrue(schedule_ai.closed_on('쉬는 날: 월요일, 화요일', tuesday))
        self.assertFalse(schedule_ai.closed_on('쉬는 날: 매주 월요일', tuesday))
        self.assertFalse(schedule_ai.closed_on('쉬는 날: 연중무휴', monday))
        self.assertFalse(schedule_ai.closed_on('', monday))

    def test_open_range(self):
        self.assertEqual(
            schedule_ai.open_range('09:00~18:00\n쉬는 날: 연중무휴'), (time(9), time(18))
        )
        self.assertEqual(
            schedule_ai.open_range('- 10:00~22:00 (마지막 주문 21:00)'), (time(10), time(22))
        )
        # 계절마다 다르거나, 시간이 없거나, 밤을 넘기면 정하지 않는다.
        for hours in ('09:00~19:00\n09:00~17:00', '- 하절기 09:00~19:00', '상시 개방',
                      '22:00~02:00', ''):
            self.assertIsNone(schedule_ai.open_range(hours), hours)

    def test_estimate_minutes(self):
        self.assertEqual(routes.estimate_minutes('walk', 0), 1)
        self.assertEqual(routes.estimate_minutes('walk', 1), 20)  # 1.3km를 시속 4km로
        self.assertEqual(routes.estimate_minutes('transit', 10), 49)  # 39분 + 기다리기 10분
        self.assertEqual(routes.estimate_minutes('taxi', 10), 37)  # 31.2분 + 5분


@patch.dict('os.environ', KEYS)
class RouteOptionTests(SimpleTestCase):
    start, goal = (35.1, 129.0), (35.18, 129.08)

    def options(self, server, people=2, korea=True, goal=None, walk_minutes=15):
        with patch('trips.routes.urllib.request.urlopen', side_effect=server) as urlopen:
            found = routes.route_options(self.start, goal or self.goal, people, korea, walk_minutes)
        self.assertEqual([option['mode'] for option in found['options']], routes.MODES)
        return {option['mode']: option for option in found['options']}, urlopen, found

    def test_korea_uses_odsay_and_naver(self):
        options, urlopen, found = self.options(fake_server(), people=5)
        self.assertEqual(options['transit'], {
            'mode': 'transit', 'minutes': 35, 'fare': 7500, 'source': 'ODsay',
            'detail': '부산 1호선 → 1003번 버스 (걷기 420m)', 'note': '',
        })
        # 20.5분은 21분으로 올리고, 5명은 택시 2대로 본다.
        self.assertEqual(options['taxi'], {
            'mode': 'taxi', 'minutes': 21, 'fare': 24000, 'source': '네이버',
            'detail': '택시 2대', 'note': '',
        })
        self.assertEqual((options['walk']['fare'], options['walk']['source']), (0, '추정'))
        self.assertIsNone(options['bicycle']['fare'])
        self.assertAlmostEqual(found['distance_m'], 11_500, delta=500)

        odsay, naver = (call.args[0] for call in urlopen.call_args_list)
        self.assertIn('SX=129.0&SY=35.1&EX=129.08&EY=35.18', odsay.full_url)  # 경도가 X
        self.assertIn('start=129.0%2C35.1', naver.full_url)
        self.assertEqual(naver.get_header('X-ncp-apigw-api-key'), 'naver-secret')
        self.assertEqual(odsay.get_header('User-agent'), 'Pumja/1.0')

    def test_overseas_is_estimated_without_calling_servers(self):
        options, urlopen, _ = self.options(fake_server(), korea=False)
        urlopen.assert_not_called()
        self.assertEqual({option['source'] for option in options.values()}, {'추정'})

    @patch.dict('os.environ', NO_KEYS)
    def test_missing_keys(self):
        options, urlopen, _ = self.options(fake_server())
        urlopen.assert_not_called()
        for mode in ('transit', 'taxi'):
            self.assertEqual(options[mode]['source'], '추정')
            self.assertEqual(options[mode]['note'], 'Key가 없어 거리로 추정했습니다.')

    def test_too_close_for_transit(self):
        options, *_ = self.options(fake_server(odsay={'error': [{'code': '-98'}]}))
        self.assertIsNone(options['transit']['minutes'])
        self.assertEqual(options['transit']['note'], '700m 안이라 대중교통 경로가 없습니다.')

    def test_walkable_or_too_close_hops_do_not_call_odsay(self):
        # ODsay는 하루 30번만 부를 수 있다. 직선 1km는 걸어서 20분이다.
        cases = [
            (0.5, 15, None, routes.TOO_CLOSE_NOTE),
            (0.5, 5, None, routes.TOO_CLOSE_NOTE),  # 걷기 싫어도 700m 안은 경로가 없다.
            (1, 20, routes.estimate_minutes('transit', 1), routes.WALKABLE_NOTE),
        ]
        for km, walk_minutes, minutes, note in cases:
            goal = (self.start[0] + km * KM, self.start[1])
            options, urlopen, _ = self.options(fake_server(), goal=goal, walk_minutes=walk_minutes)
            urls = [call.args[0].full_url for call in urlopen.call_args_list]
            self.assertEqual(len(urls), 1, (km, walk_minutes))
            self.assertTrue(urls[0].startswith(routes.NAVER_URL))  # 택시는 그대로 알아본다.
            self.assertEqual(
                (options['transit']['minutes'], options['transit']['source'],
                 options['transit']['note']),
                (minutes, '추정', note),
            )
            self.assertEqual(options['taxi']['source'], '네이버')

        options, urlopen, _ = self.options(fake_server(), goal=(self.start[0] + KM, self.start[1]))
        self.assertEqual(urlopen.call_count, 2)  # 걸어서 20분은 15분을 넘으므로 ODsay를 부른다.
        self.assertEqual(options['transit']['source'], 'ODsay')

    def test_failures_fall_back_to_estimates_without_keys_in_messages(self):
        cases = [
            ({'error': {'code': '-99', 'msg': 'odsay-key'}}, NAVER,
             '대중교통 경로를 찾지 못했습니다.', None),
            (OSError('odsay-key'), {'code': 1, 'message': '같은 곳'},
             '경로 서버에 연결하지 못했습니다.', '자동차 경로를 찾지 못했습니다.'),
            ({'result': {}}, urllib.error.HTTPError(
                f'{routes.NAVER_URL}?naver-secret', 401, 'naver-secret', {}, None),
             '대중교통 응답 모양이 예상과 다릅니다.', '경로 서버가 응답하지 않았습니다(HTTP 401).'),
            (ODSAY, {'code': 0, 'route': {}}, None, '자동차 응답 모양이 예상과 다릅니다.'),
        ]
        for odsay, naver, transit, taxi in cases:
            # 실패한 까닭은 서버 기록에 남기되, ODsay가 돌려준 글에 섞인 Key는 지운다.
            with self.assertLogs('trips.routes', 'WARNING') as logs:
                options, *_ = self.options(fake_server(odsay, naver))
            self.assertNotIn('-key', ''.join(logs.output))
            if odsay is cases[0][0]:
                self.assertIn('ODsay 오류: {"code": "-99"', logs.output[0])
            for mode, error in (('transit', transit), ('taxi', taxi)):
                if error:
                    self.assertEqual(options[mode]['source'], '추정')
                    self.assertEqual(options[mode]['note'], f'{error} 거리로 추정했습니다.')
            text = json.dumps(options, ensure_ascii=False) + ''.join(logs.output)
            for key in KEYS.values():
                self.assertNotIn(key, text)


class ScheduleTestCase(TripTestCase):
    """숙소와 기본 관광지는 모두 위도 35, 경도 129에 있다."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.hotel = Lodging.objects.create(
            destination=cls.busan, name='비밀호텔', kind='호텔', address='비밀주소 1',
            latitude=35, longitude=129, source='TourAPI', source_id='hotel',
        )

    def setUp(self):
        super().setUp()
        self.my_trip = self.trip(destination=self.busan, lodging=self.hotel)

    def place(self, name, category='문화', km=0, open_hours='', city=None):
        return Attraction.objects.create(
            destination=city or self.busan, name=name, category=category,
            latitude=35 + km * KM, longitude=129, open_hours=open_hours,
            source='Wikidata', source_id=name,
        )

    def schedule(self, title='일정', trip=None, start=9, end=10, **fields):
        return ScheduleItem.objects.create(
            trip=trip or self.my_trip, title=title, date=date(2027, 1, 10),
            start_time=time(start), end_time=time(end), **fields,
        )


class AiScheduleTests(ScheduleTestCase):
    def make(self, *days, trip=None, **body):
        """AI가 days처럼 답했을 때 일정을 만든다."""
        self.ask.side_effect = None
        self.ask.return_value = {'days': [{'date': day, 'items': items} for day, items in days]}
        return self.client.post(
            f'{TRIPS}{(trip or self.my_trip).pk}/ai-schedules/', body, format='json'
        )

    def made(self, *days, **body):
        response = self.make(*days, **body)
        self.assertEqual(response.status_code, 201, response.data)
        return [
            (row['date'], row['start_time'], row['end_time'], row['title'], row['is_fixed'])
            for row in response.data
        ]

    def prompt(self):
        return self.ask.call_args.args[0]

    def offered(self):
        """AI에 보낸 장소 목록의 번호"""
        text = self.prompt().split('[장소 목록]\n')[1]
        return {row['번호'] for row in json.JSONDecoder().raw_decode(text)[0]}

    def test_times_follow_the_ai_order(self):
        museum, food, park = self.place('미술관'), self.place('국밥집', '맛집'), self.place('공원')
        rows = self.made((SUNDAY, [
            {'attraction': museum.pk, 'minutes': 90},
            {'attraction': food.pk, 'minutes': 60},
            {'attraction': park.pk, 'minutes': 60},
            {'meal': '저녁', 'minutes': 60},
        ]))
        # 숙소에서 1분 걸어 9:31에 닿고, 10분 단위로 올린다. 점심은 11:30 전에 먹지 않는다.
        self.assertEqual(rows, [
            (SUNDAY, '09:40', '11:10', '미술관', False),
            (SUNDAY, '11:30', '12:30', '국밥집', False),
            (SUNDAY, '12:40', '13:40', '공원', False),
            (SUNDAY, '17:30', '18:30', '저녁 식사', False),
        ])
        self.assertIsNone(self.my_trip.schedules.last().attraction)

    def test_fixed_items_stay_and_the_rest_is_replaced(self):
        old = self.schedule('지난 일정')
        self.schedule('비밀 약속', start=10, end=12, is_fixed=True)
        museum = self.place('미술관')
        rows = self.made((SUNDAY, [{'attraction': museum.pk, 'minutes': 90}]))
        self.assertEqual(rows, [
            (SUNDAY, '10:00', '12:00', '비밀 약속', True),
            (SUNDAY, '12:10', '13:40', '미술관', False),
        ])
        self.assertFalse(ScheduleItem.objects.filter(pk=old.pk).exists())
        # AI에는 고정 일정의 시간만 알린다.
        self.assertIn('10:00~12:00', self.prompt())
        self.assertNotIn('비밀 약속', self.prompt())

        rows = self.made((SUNDAY, [{'attraction': museum.pk, 'minutes': 90}]), keep_fixed=False)
        self.assertEqual(rows, [(SUNDAY, '09:40', '11:10', '미술관', False)])

    def test_closed_days_and_opening_hours(self):
        closed = self.place('일요일 휴관', open_hours='쉬는 날: 매주 일요일')
        short = self.place('일찍 닫는 곳', open_hours='09:00~10:00')
        late = self.place('늦게 여는 곳', open_hours='14:00~18:00\n쉬는 날: 연중무휴')
        rows = self.made((SUNDAY, [
            {'attraction': closed.pk, 'minutes': 60},
            {'attraction': short.pk, 'minutes': 60},
            {'attraction': late.pk, 'minutes': 60},
        ]))
        self.assertEqual(rows, [(SUNDAY, '14:00', '15:00', '늦게 여는 곳', False)])
        self.assertIn('쉬는 날: 매주 일요일', self.prompt())

    def test_one_lunch_and_one_dinner_a_day(self):
        foods = [self.place(name, '맛집') for name in ('국밥집', '밀면집', '횟집')]
        rows = self.made((SUNDAY, [
            {'meal': '점심', 'minutes': 60},
            {'meal': '점심', 'minutes': 60},
            *({'attraction': food.pk, 'minutes': 60} for food in foods),
        ]))
        self.assertEqual(rows, [
            (SUNDAY, '11:30', '12:30', '점심 식사', False),
            (SUNDAY, '17:30', '18:30', '국밥집', False),
        ])

    def test_a_late_meal_comes_first(self):
        first, second, third = self.place('미술관'), self.place('박물관'), self.place('공원')
        rows = self.made((SUNDAY, [
            {'attraction': first.pk, 'minutes': 120},
            {'attraction': second.pk, 'minutes': 120},
            {'attraction': third.pk, 'minutes': 60},
            {'meal': '점심', 'minutes': 60},
        ]))
        # 13:50에 박물관을 나오면 12:30이 지났으므로 공원보다 점심을 먼저 넣는다.
        self.assertEqual(rows, [
            (SUNDAY, '09:40', '11:40', '미술관', False),
            (SUNDAY, '11:50', '13:50', '박물관', False),
            (SUNDAY, '14:00', '15:00', '점심 식사', False),
            (SUNDAY, '15:10', '16:10', '공원', False),
        ])

    def test_unusable_parts_of_the_answer_are_dropped(self):
        museum, park = self.place('미술관'), self.place('공원')
        rows = self.made(
            (SUNDAY, [
                {'attraction': 999_999, 'minutes': 60},
                {'attraction': museum.pk, 'minutes': 999},
                {'attraction': museum.pk, 'minutes': 60},
                {'attraction': str(park.pk)},
                {'attraction': self.castle.pk},
                {'meal': '야식'},
                '미술관',
            ]),
            ('2027-01-11', [{'attraction': park.pk, 'minutes': '두 시간'}]),
            ('2027-02-01', [{'attraction': self.beach.pk}]),
            ('날짜', [{'attraction': self.temple.pk}]),
        )
        # 머무는 시간은 30~180분으로 맞추고, 모르면 60분으로 둔다.
        self.assertEqual(rows, [
            (SUNDAY, '09:40', '12:40', '미술관', False),
            ('2027-01-11', '09:40', '10:40', '공원', False),
        ])

    def test_daily_travel_limit_and_transport(self):
        north, south = self.place('북쪽', km=9.9), self.place('남쪽', km=-9.9)
        plan = (SUNDAY, [{'attraction': north.pk}, {'attraction': south.pk}])
        self.my_trip.preferences = {'daily_travel_limit_minutes': 60}
        self.my_trip.save()
        # 대중교통 49분이면 북쪽에 가고, 남쪽까지 66분(고속버스·기차 추정이 더 짧음)을 더 가면 60분을 넘는다.
        self.assertEqual(self.made(plan), [(SUNDAY, '10:20', '11:20', '북쪽', False)])

        self.my_trip.transport = '렌터카'
        self.my_trip.save()
        self.assertEqual(self.made(plan)[0][1], '10:10')  # 차로 36분

    def test_without_lodging_the_day_starts_at_opening(self):
        self.my_trip.lodging = None
        self.my_trip.preferences = {'pace': '여유롭게'}
        self.my_trip.save()
        museum = self.place('미술관')
        self.assertEqual(
            self.made((SUNDAY, [{'attraction': museum.pk}])),
            [(SUNDAY, '10:00', '11:00', '미술관', False)],
        )
        self.assertIn('하루에 관광지는 3곳쯤', self.prompt())

    def test_must_visit_and_wanted_places_go_to_the_ai(self):
        museum = self.place('미술관')
        self.my_trip.wanted_attractions.add(self.temple)
        self.made((SUNDAY, [{'attraction': museum.pk}]), must_visit=[museum.pk, museum.pk])
        must = self.prompt().split('[꼭 갈 곳]\n')[1].split('[장소 목록]')[0]
        self.assertEqual(json.loads(must), sorted([museum.pk, self.temple.pk]))

        for wrong in ([self.castle.pk], [0], 'x', list(range(1, 32))):
            response = self.make((SUNDAY, []), must_visit=wrong)
            self.assertEqual(response.status_code, 400, wrong)
            self.assertIn('must_visit', response.data)

    def test_deleted_and_fixed_places_are_not_planned_again(self):
        museum, park, tower = self.place('미술관'), self.place('공원'), self.place('전망대')
        self.my_trip.wanted_attractions.add(park)
        self.schedule('미술관', attraction=museum, is_fixed=True)
        dropped = self.schedule('공원', attraction=park, start=11, end=12)
        url = f'{TRIPS}{self.my_trip.pk}/schedules/{dropped.pk}/'
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(set(self.my_trip.excluded_attractions.all()), {park})

        self.made((SUNDAY, [{'attraction': tower.pk}]))
        self.assertIn(tower.pk, self.offered())
        self.assertNotIn(museum.pk, self.offered())  # 고정한 일정에 이미 있다.
        self.assertNotIn(park.pk, self.offered())  # 지운 곳은 가고 싶은 곳이어도 넣지 않는다.
        must = self.prompt().split('[꼭 갈 곳]\n')[1].split('[장소 목록]')[0]
        self.assertEqual(json.loads(must), [])

        # 꼭 갈 곳으로 다시 고르면 넣고, 뺀 목록에서도 꺼낸다.
        self.made((SUNDAY, [{'attraction': park.pk}]), must_visit=[park.pk])
        self.assertIn(park.pk, self.offered())
        self.assertFalse(self.my_trip.excluded_attractions.exists())

    def test_prompt_has_no_private_data(self):
        self.my_trip.preferences = {
            'lodging_status': '정했어요',
            'lodging_anchor': {'name': '비밀숙소', 'address': '비밀동 1'},
            'meal_preferences': ['한식'], 'pace': '알차게',
        }
        self.my_trip.save()
        self.schedule('비밀 약속', is_fixed=True)
        self.made((SUNDAY, [{'attraction': self.beach.pk}]))
        prompt = self.prompt()
        for secret in ('me-secret-id', '내비밀별명', '비밀호텔', '비밀주소', '비밀숙소',
                       '비밀동', '비밀 약속'):
            self.assertNotIn(secret, prompt)
        self.assertIn('한식', prompt)
        self.assertIn('하루에 관광지는 5곳쯤', prompt)
        self.assertIn('"숙소에서 거리(km)": 0.0', prompt)

    def test_ai_failure_keeps_the_schedule(self):
        old = self.schedule('지난 일정')
        url = f'{TRIPS}{self.my_trip.pk}/ai-schedules/'
        with self.assertLogs('trips.views', 'WARNING'):
            response = self.client.post(url, {}, format='json')  # 테스트의 AI는 늘 실패한다.
        self.assertEqual(response.status_code, 503)
        self.assertIn('다시 시도하거나 직접 작성', response.data['detail'])

        # Key가 없으면 다시 시도하라고 하지 않고 까닭을 알린다.
        self.ask.side_effect = ai.NoKeyError('AI_API_KEY가 설정되지 않았습니다.')
        with self.assertLogs('trips.views', 'WARNING') as logs:
            response = self.client.post(url, {}, format='json')
        self.assertEqual(response.status_code, 503)
        self.assertIn('AI Key가 없어', response.data['detail'])
        self.assertIn('AI_API_KEY', logs.output[0])

        # 쓸 수 있는 장소가 하나도 없는 답도 실패로 본다.
        response = self.make((SUNDAY, [{'meal': '점심'}, {'attraction': self.castle.pk}]))
        self.assertEqual(response.status_code, 503)
        self.assertTrue(ScheduleItem.objects.filter(pk=old.pk).exists())

    def test_needs_destination_and_owner(self):
        response = self.make((SUNDAY, []), trip=self.trip())
        self.assertEqual(response.status_code, 400)
        self.assertIn('destination', response.data)
        self.ask.assert_not_called()

        others = self.trip(user=self.other, destination=self.busan)
        self.assertEqual(self.make((SUNDAY, []), trip=others).status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.make((SUNDAY, [])).status_code, 401)


@patch.dict('os.environ', NO_KEYS)
class RouteApiTests(ScheduleTestCase):
    def get(self, start, goal, trip=None):
        url = f'{TRIPS}{(trip or self.my_trip).pk}/routes/'
        return self.client.get(url, {'from': start, 'to': goal})

    def test_between_lodging_and_schedules(self):
        museum = self.schedule('미술관', attraction=self.place('미술관', km=1))
        park = self.schedule('공원', attraction=self.place('공원', km=2), start=11, end=12)
        with patch('trips.routes.urllib.request.urlopen') as urlopen:
            responses = [self.get('lodging', museum.pk), self.get(museum.pk, park.pk),
                         self.get(park.pk, 'lodging')]
        urlopen.assert_not_called()
        for response, km in zip(responses, (1, 1, 2)):
            self.assertEqual(response.status_code, 200, response.data)
            self.assertAlmostEqual(response.data['distance_m'], km * 1000, delta=5)
            modes = [option['mode'] for option in response.data['options']]
            self.assertEqual(modes, routes.MODES)
        transit = responses[0].data['options'][2]
        self.assertEqual(transit['note'], 'Key가 없어 거리로 추정했습니다.')

    @patch.dict('os.environ', KEYS)
    def test_overseas_trip_is_estimated(self):
        osaka_trip = self.trip(destination=self.osaka)
        castle = self.schedule('성', trip=osaka_trip, attraction=self.castle)
        tower = self.schedule('탑', trip=osaka_trip, start=11, end=12,
                              attraction=self.place('탑', km=1, city=self.osaka))
        with patch('trips.routes.urllib.request.urlopen') as urlopen:
            response = self.get(castle.pk, tower.pk, trip=osaka_trip)
        urlopen.assert_not_called()
        self.assertEqual(response.status_code, 200)
        self.assertEqual({option['source'] for option in response.data['options']}, {'추정'})

    @patch.dict('os.environ', KEYS)
    def test_walk_limit_comes_from_my_answers(self):
        museum = self.schedule('미술관', attraction=self.place('미술관', km=1))
        for answers, calls in (({}, 2), ({'walk_limit_minutes': 20}, 1)):
            self.my_trip.preferences = answers
            self.my_trip.save()
            with patch('trips.routes.urllib.request.urlopen',
                       side_effect=fake_server()) as urlopen:
                response = self.get('lodging', museum.pk)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(urlopen.call_count, calls, answers)

    def test_points_without_a_location(self):
        museum = self.schedule('미술관', attraction=self.place('미술관'))
        meal = self.schedule('점심 식사', start=12, end=13)
        elsewhere = self.schedule('남의 일정', trip=self.trip(), attraction=self.beach)
        for start, goal, field in [
            ('', 'lodging', 'from'), ('lodging', 'abc', 'to'), ('lodging', '-1', 'to'),
            ('lodging', meal.pk, 'to'), (elsewhere.pk, museum.pk, 'from'),
        ]:
            response = self.get(start, goal)
            self.assertEqual(response.status_code, 400, (start, goal))
            self.assertIn(field, response.data)

        no_lodging = self.trip(destination=self.busan)
        self.assertEqual(self.get('lodging', 'lodging', trip=no_lodging).status_code, 400)

    def test_map_locations_are_in_my_trip_and_schedules(self):
        museum = self.place('미술관', '문화', km=1)
        museum.address = '미술관로 1'
        museum.save(update_fields=['address'])
        self.schedule('미술관', attraction=museum)
        self.schedule('점심 식사', start=12, end=13)
        trip = self.client.get(f'{TRIPS}{self.my_trip.pk}/').data
        self.assertEqual(trip['lodging_location'], {'lat': 35, 'lng': 129})
        self.assertEqual(trip['lodging_address'], '비밀주소 1')
        self.assertEqual(trip['country_code'], 'KR')
        rows = self.client.get(f'{TRIPS}{self.my_trip.pk}/schedules/').data
        self.assertEqual([row['address'] for row in rows], ['미술관로 1', ''])
        self.assertEqual(
            [(row['category'], row['latitude'] and round(row['latitude'], 3), row['longitude'])
             for row in rows],
            [('문화', 35.009, 129), (None, None, None)],
        )
        # 목록에는 숙소 위치를 넣지 않는다.
        listed = self.client.get(TRIPS).data
        listed = listed.get('results', listed) if isinstance(listed, dict) else listed
        self.assertNotIn('lodging_location', listed[0])
        self.assertNotIn('lodging_address', listed[0])

    def test_owner_only(self):
        others = self.trip(user=self.other, destination=self.busan, lodging=self.hotel)
        self.assertEqual(self.get('lodging', 'lodging', trip=others).status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.get('lodging', 'lodging').status_code, 401)

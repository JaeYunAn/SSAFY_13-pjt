"""남은 일정 재설계(API 25) 테스트. AI는 부르지 않고 정해 둔 답을 쓴다."""
import json
from datetime import date, time

from .models import ScheduleItem
from .test_schedules import SUNDAY, ScheduleTestCase
from .tests import TRIPS

MONDAY = '2027-01-11'
BEGIN = f'{SUNDAY}T13:00'


class RescheduleTests(ScheduleTestCase):
    def setUp(self):
        super().setUp()
        self.url = f'{TRIPS}{self.my_trip.pk}/reschedules/'
        self.museum = self.place('미술관')
        self.indoor = self.place('박물관')
        self.park = self.place('공원', '자연', km=0.5)
        # 13시 기준: 미술관과 점심은 지났고, 공연은 고정, 공원·저녁·다음 날 해변은 다시 짠다.
        self.done = self.schedule('미술관', start=10, end=11, attraction=self.museum)
        self.lunch = self.schedule('점심 식사', start=11, end=12)
        self.show = self.schedule('비밀 공연', start=16, end=17, is_fixed=True)
        self.walk = self.schedule('공원', start=14, end=15, attraction=self.park)
        self.dinner = self.schedule('저녁 식사', start=18, end=19)
        self.beach_day = self.item('해변', date(2027, 1, 11), 10, 11, attraction=self.beach)

    def item(self, title, day, start, end, **fields):
        return ScheduleItem.objects.create(
            trip=self.my_trip, title=title, date=day, start_time=time(start),
            end_time=time(end), **fields,
        )

    def answer(self, *days):
        self.ask.side_effect = None
        self.ask.return_value = {'days': [{'date': day, 'items': items} for day, items in days]}

    def preview(self, reason='비가 옴', begin=BEGIN, **days):
        return self.client.post(self.url, {'from': begin, 'reason': reason}, format='json')

    def prompt(self):
        return self.ask.call_args.args[0]

    def section(self, name, end):
        return json.loads(self.prompt().split(f'[{name}]\n')[1].split(end)[0])

    @staticmethod
    def rows(schedules):
        return [(row['date'], row['start_time'], row['end_time'], row['title']) for row in schedules]

    def test_preview_keeps_started_and_fixed_items(self):
        self.answer(
            (SUNDAY, [
                {'attraction': self.indoor.pk, 'minutes': 60},
                {'meal': '점심', 'minutes': 60},
                {'attraction': self.museum.pk, 'minutes': 60},  # 이미 다녀온 곳
                {'meal': '저녁', 'minutes': 60},
            ]),
            (MONDAY, [{'attraction': self.beach.pk, 'minutes': 60}]),
        )
        response = self.preview()
        self.assertEqual(response.status_code, 200, response.data)
        # 13시에 미술관에서 출발한다(1분 걷고 10분 단위로 올림). 점심은 이미 먹었고,
        # 저녁은 고정 공연 뒤에 넣는다.
        self.assertEqual(self.rows(response.data['schedules']), [
            (SUNDAY, '10:00', '11:00', '미술관'),
            (SUNDAY, '11:00', '12:00', '점심 식사'),
            (SUNDAY, '13:10', '14:10', '박물관'),
            (SUNDAY, '16:00', '17:00', '비밀 공연'),
            (SUNDAY, '17:30', '18:30', '저녁 식사'),
            (MONDAY, '09:40', '10:40', self.beach.name),
        ])
        new = [row for row in response.data['schedules'] if row['id'] is None]
        self.assertEqual(len(new), 3)
        self.assertEqual(
            {row['id'] for row in response.data['removed']},
            {self.walk.pk, self.dinner.pk, self.beach_day.pk},
        )
        self.assertEqual((response.data['from'], response.data['reason']), (BEGIN, '비가 옴'))
        # 미리 보기는 저장하지 않는다.
        self.assertEqual(self.my_trip.schedules.count(), 6)

    def test_prompt_has_only_the_time_left(self):
        self.answer((SUNDAY, [{'attraction': self.indoor.pk}]))
        self.preview()
        days = self.section('날짜', '\n\n[꼭 갈 곳]')
        self.assertEqual([day['date'] for day in days], [SUNDAY, MONDAY, '2027-01-12'])
        self.assertEqual(days[0]['다니는 시간'], '13:00~20:00')
        self.assertEqual(days[0]['고정 일정'], ['16:00~17:00'])  # 지난 일정은 알리지 않는다.
        self.assertEqual(days[1]['다니는 시간'], '09:30~20:00')
        places = [place['번호'] for place in self.section('장소 목록', '\n\n[원래 계획]')]
        self.assertNotIn(self.museum.pk, places)  # 이미 다녀온 곳
        self.assertEqual(self.section('원래 계획', '\n\n'), [self.park.pk, self.beach.pk])
        self.assertEqual(self.section('바뀐 이유', '\n\n')['이유'], '비가 옴')
        for secret in ('비밀 공연', '비밀호텔', '비밀주소', 'me-secret-id', '내비밀별명'):
            self.assertNotIn(secret, self.prompt())

    def test_reasons_change_the_places(self):
        self.answer((SUNDAY, [{'attraction': self.indoor.pk}]))
        self.preview('비가 옴')
        kinds = [place['분류'] for place in self.section('장소 목록', '\n\n[원래 계획]')]
        # 비가 오면 자연은 원래 계획에 있던 곳이라도 뒤로 미룬다.
        self.assertEqual(kinds, sorted(kinds, key=lambda kind: kind == '자연'))
        self.assertIn('하루에 관광지는 4곳쯤', self.prompt())

        self.preview('피곤함')
        self.assertIn('하루에 관광지는 3곳쯤', self.prompt())
        places = [place['번호'] for place in self.section('장소 목록', '\n\n[원래 계획]')]
        self.assertEqual(set(places[:2]), {self.park.pk, self.beach.pk})  # 원래 계획을 먼저 보여 준다.

    def test_save_what_was_previewed(self):
        self.answer((SUNDAY, [{'attraction': self.indoor.pk, 'minutes': 60}]))
        preview = self.preview().data
        new = [row for row in preview['schedules'] if row['id'] is None]
        response = self.client.post(self.url, {
            'from': BEGIN, 'reason': '비가 옴',
            'removed': [row['id'] for row in preview['removed']],
            'items': [
                {key: row[key] for key in ('date', 'start_time', 'end_time', 'title', 'attraction')}
                for row in new
            ],
        }, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(self.rows(response.data), [
            (SUNDAY, '10:00', '11:00', '미술관'),
            (SUNDAY, '11:00', '12:00', '점심 식사'),
            (SUNDAY, '13:10', '14:10', '박물관'),
            (SUNDAY, '16:00', '17:00', '비밀 공연'),
        ])
        self.assertEqual(self.ask.call_count, 1)  # 저장할 때는 AI를 다시 부르지 않는다.
        saved = self.my_trip.schedules.get(title='박물관')
        self.assertEqual((saved.attraction, saved.is_fixed, saved.cost), (self.indoor, False, 0))

    def save(self, *items, removed=None):
        if removed is None:
            removed = [self.walk.pk, self.dinner.pk, self.beach_day.pk]
        return self.client.post(self.url, {
            'from': BEGIN, 'reason': '기타', 'removed': removed,
            'items': [
                {'date': day, 'start_time': start, 'end_time': end, 'title': '새 일정', **extra}
                for day, start, end, extra in items
            ],
        }, format='json')

    def test_save_checks_the_items(self):
        cases = [
            ((SUNDAY, '12:00', '13:00', {}), 400),  # 기준 시각 전
            ((SUNDAY, '15:30', '16:30', {}), 400),  # 고정 공연과 겹침
            (('2027-02-01', '10:00', '11:00', {}), 400),  # 여행 기간 밖
            ((SUNDAY, '15:00', '14:00', {}), 400),  # 거꾸로 된 시간
            ((SUNDAY, '14:00', '15:00', {'attraction': self.castle.pk}), 400),  # 다른 도시
        ]
        for item, code in cases:
            with self.subTest(item=item):
                self.assertEqual(self.save(item).status_code, code)
        overlap = self.save((MONDAY, '10:00', '11:00', {}), (MONDAY, '10:30', '11:30', {}))
        self.assertEqual(overlap.status_code, 400)
        # 미리 본 뒤에 일정이 바뀌었으면 저장하지 않는다.
        changed = self.save((SUNDAY, '14:00', '15:00', {}), removed=[self.walk.pk])
        self.assertEqual(changed.status_code, 409)
        self.assertEqual(self.my_trip.schedules.count(), 6)

        # 아무것도 넣지 않고 남은 일정만 지울 수도 있다.
        self.assertEqual(self.save().status_code, 201)
        self.assertEqual(self.my_trip.schedules.count(), 3)

    def test_when_there_is_nothing_to_redo(self):
        response = self.preview(begin=f'{MONDAY}T12:00')  # 월요일 해변까지 모두 시작했다.
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['detail'],
                         '다시 짤 일정이 없습니다. 기준 시각 뒤에 고정하지 않은 일정이 있어야 합니다.')

        self.item('늦은 산책', date(2027, 1, 12), 21, 22)
        response = self.preview(begin='2027-01-12T20:30')  # 다니는 시간(20시까지)이 끝났다.
        self.assertEqual(response.status_code, 400)
        self.assertIn('시간이 남지 않았습니다', response.data['detail'])

        for body in (
            {'from': '2027-02-01T10:00', 'reason': '기타'},
            {'from': BEGIN, 'reason': '그냥'},
            {'from': '내일', 'reason': '기타'},
            {'reason': '기타'},
        ):
            with self.subTest(body=body):
                self.assertEqual(self.client.post(self.url, body, format='json').status_code, 400)
        self.ask.assert_not_called()

    def test_ai_failure_keeps_the_schedule(self):
        response = self.preview()  # 테스트의 AI는 늘 실패한다.
        self.assertEqual(response.status_code, 503)
        self.assertIn('직접 고쳐', response.data['detail'])
        self.assertEqual(self.my_trip.schedules.count(), 6)

    def test_owner_and_destination(self):
        others = self.trip(user=self.other, destination=self.busan)
        body = {'from': BEGIN, 'reason': '기타'}
        self.assertEqual(
            self.client.post(f'{TRIPS}{others.pk}/reschedules/', body, format='json').status_code, 403
        )
        empty = self.trip()
        response = self.client.post(f'{TRIPS}{empty.pk}/reschedules/', body, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('destination', response.data)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url, body, format='json').status_code, 401)


class FixedMealTests(ScheduleTestCase):
    def test_ai_schedule_skips_a_meal_already_fixed(self):
        """고정한 저녁 식사가 있으면 AI 일정 작성(API 24)도 저녁을 또 넣지 않는다."""
        self.schedule('저녁 식사', start=18, end=19, is_fixed=True)
        museum = self.place('미술관')
        self.ask.side_effect = None
        self.ask.return_value = {'days': [{'date': SUNDAY, 'items': [
            {'attraction': museum.pk}, {'meal': '저녁'},
        ]}]}
        response = self.client.post(f'{TRIPS}{self.my_trip.pk}/ai-schedules/', {}, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(
            [(row['start_time'], row['title']) for row in response.data],
            [('09:40', '미술관'), ('18:00', '저녁 식사')],
        )
        self.assertEqual(ScheduleItem.objects.filter(title='저녁 식사').count(), 1)
        self.assertEqual(time(18), self.my_trip.schedules.get(title='저녁 식사').start_time)

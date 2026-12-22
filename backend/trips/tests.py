"""여행 조건과 추천 테스트. AI는 부르지 않고 가짜 답을 쓴다."""
import io
import json
import urllib.error
from datetime import date, time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APIClient

from places.models import Attraction, AttractionLike, Destination

from . import ai, scoring
from .models import Recommendation, ScheduleItem, Trip

TRIPS = '/api/v1/trips/'


# 테스트의 오늘. 출발일 확인(trips/dates.py)이 실제 날짜에 묶이지 않게 고정한다.
TODAY = date(2026, 12, 1)


def fix_today(test):
    patcher = patch('trips.dates.today', return_value=TODAY)
    patcher.start()
    test.addCleanup(patcher.stop)


class TripTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.me = users.create_user('me-secret-id', nickname='내비밀별명')
        cls.other = users.create_user('other', nickname='남')
        cls.busan = cls.city('부산', '자연', '자연', '문화')
        cls.osaka = cls.city('오사카', '문화', '문화', '쇼핑', country_code='JP')
        cls.beach, _, cls.temple = cls.busan.attractions.all()
        cls.castle = cls.osaka.attractions.first()

    @staticmethod
    def city(name, *categories, source='Wikidata', **fields):
        city = Destination.objects.create(**{
            'name': name, 'country_code': 'KR', 'latitude': 35, 'longitude': 129,
            **fields,
        })
        for number, category in enumerate(categories):
            Attraction.objects.create(
                destination=city, name=f'{name} {category} {number}', category=category,
                latitude=35, longitude=129, source=source, source_id=f'{name}{number}',
            )
        return city

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(self.me)
        # 테스트에서는 진짜 AI를 부르지 않는다.
        patcher = patch('trips.ai.ask', side_effect=ai.AiError('테스트'))
        self.ask = patcher.start()
        self.addCleanup(patcher.stop)
        logs = patch('trips.reasons.logger')
        logs.start()
        self.addCleanup(logs.stop)
        fix_today(self)

    @staticmethod
    def conditions(**fields):
        return {
            'purpose': '자연', 'start_date': '2027-01-10', 'end_date': '2027-01-12',
            'people': 2, **fields,
        }

    def create(self, **fields):
        return self.client.post(TRIPS, self.conditions(**fields), format='json')

    def patch(self, trip_id, **fields):
        return self.client.patch(f'{TRIPS}{trip_id}/', fields, format='json')

    def trip(self, user=None, **fields):
        return Trip.objects.create(**{
            'user': user or self.me, 'title': '여행', 'purpose': '자연', 'people': 2,
            'start_date': date(2027, 1, 10), 'end_date': date(2027, 1, 12), **fields,
        })


class ScheduleListTests(TripTestCase):
    def test_returns_only_this_trip_in_date_and_time_order(self):
        trip = self.trip()
        for day, hour, title in (
            (11, 9, '다음 날'),
            (10, 13, '오후'),
            (10, 10, '오전'),
        ):
            ScheduleItem.objects.create(
                trip=trip, attraction=self.beach, title=title,
                date=date(2027, 1, day), start_time=time(hour), end_time=time(hour + 1),
            )
        ScheduleItem.objects.create(
            trip=self.trip(), title='다른 여행 일정',
            date=date(2027, 1, 10), start_time=time(10), end_time=time(11),
        )

        response = self.client.get(f'{TRIPS}{trip.id}/schedules/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['title'] for item in response.data], ['오전', '오후', '다음 날'])
        self.assertEqual(response.data[0]['date'], '2027-01-10')
        self.assertEqual(response.data[0]['start_time'], '10:00')
        self.assertEqual(response.data[0]['end_time'], '11:00')
        self.assertEqual(response.data[0]['attraction'], self.beach.id)
        self.assertEqual(response.data[0]['warnings'], ['방문 전 영업시간과 쉬는 날을 확인해 주세요.'])

    def test_empty_schedule_returns_an_empty_list(self):
        response = self.client.get(f'{TRIPS}{self.trip().id}/schedules/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_schedule_requires_the_trip_owner(self):
        url = f'{TRIPS}{self.trip(user=self.other).id}/schedules/'
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(url).status_code, 401)


class ExcludedAttractionTests(TripTestCase):
    """회원이 일정에서 지운 관광지는 AI가 다시 짤 때 넣지 않는다."""

    def test_deleting_and_adding_again(self):
        trip = self.trip(destination=self.busan)
        url = f'{TRIPS}{trip.pk}/schedules/'
        body = {'date': '2027-01-10', 'start_time': '10:00', 'end_time': '11:00'}
        made = self.client.post(url, {**body, 'attraction': self.beach.pk}, format='json').data
        meal = self.client.post(url, {**body, 'start_time': '12:00', 'end_time': '13:00',
                                      'title': '점심'}, format='json').data
        for item in (made, meal):
            self.assertEqual(self.client.delete(f"{url}{item['id']}/").status_code, 204)
        self.assertEqual(list(trip.excluded_attractions.all()), [self.beach])
        trip_url = f'{TRIPS}{trip.pk}/'
        self.assertEqual(self.client.get(trip_url).data['excluded_attractions'], [self.beach.pk])

        # 직접 다시 넣으면 꺼낸다.
        self.client.post(url, {**body, 'attraction': self.beach.pk}, format='json')
        self.assertFalse(trip.excluded_attractions.exists())

        # 여행 조건에서 되돌리거나, 가고 싶은 곳으로 다시 고르면 꺼낸다.
        response = self.client.patch(
            trip_url, {'excluded_attractions': [self.beach.pk, self.temple.pk]}, format='json'
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(set(trip.excluded_attractions.all()), {self.beach, self.temple})
        self.client.patch(trip_url, {'wanted_attractions': [self.temple.pk]}, format='json')
        self.assertEqual(list(trip.excluded_attractions.all()), [self.beach])
        self.client.patch(trip_url, {'excluded_attractions': []}, format='json')
        self.assertFalse(trip.excluded_attractions.exists())


class ScheduleWriteTests(TripTestCase):
    def setUp(self):
        super().setUp()
        self.selected_trip = self.trip(destination=self.busan)
        self.url = f'{TRIPS}{self.selected_trip.id}/schedules/'
        self.values = {
            'date': '2027-01-10', 'start_time': '10:00', 'end_time': '11:30',
            'attraction': self.beach.id, 'cost': 8000, 'is_fixed': True,
        }

    def test_create_edit_and_delete_an_attraction_schedule(self):
        response = self.client.post(self.url, self.values, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['title'], self.beach.name)
        self.assertTrue(response.data['is_fixed'])
        self.assertEqual(self.client.get(self.url).data[0]['cost'], 8000)

        item_url = f"{self.url}{response.data['id']}/"
        response = self.client.patch(item_url, {'end_time': '12:00'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['end_time'], '12:00')
        self.assertEqual(self.client.delete(item_url).status_code, 204)
        self.assertEqual(self.client.get(self.url).data, [])

    def test_rejects_invalid_time_date_and_attraction(self):
        for fields, error_field in (
            ({'end_time': '10:00'}, 'end_time'),
            ({'date': '2027-01-13'}, 'date'),
            ({'attraction': self.castle.id}, 'attraction'),
            ({'attraction': None}, 'title'),
        ):
            with self.subTest(fields=fields):
                response = self.client.post(self.url, {**self.values, **fields}, format='json')
                self.assertEqual(response.status_code, 400)
                self.assertIn(error_field, response.data)
        self.assertFalse(self.selected_trip.schedules.exists())

    def test_checks_overlaps_for_create_and_edit_but_accepts_adjacent_times(self):
        first = self.client.post(self.url, self.values, format='json')
        self.assertEqual(first.status_code, 201)
        overlap = self.client.post(
            self.url, {**self.values, 'start_time': '11:00', 'end_time': '12:00'}, format='json'
        )
        self.assertEqual(overlap.status_code, 400)
        second = self.client.post(
            self.url, {**self.values, 'start_time': '11:30', 'end_time': '12:00'}, format='json'
        )
        self.assertEqual(second.status_code, 201)
        second_url = f"{self.url}{second.data['id']}/"
        self.assertEqual(self.client.patch(second_url, {'start_time': '11:29'}, format='json').status_code, 400)
        self.assertEqual(self.selected_trip.schedules.count(), 2)

    def test_other_users_and_other_trips_cannot_modify_a_schedule(self):
        response = self.client.post(self.url, self.values, format='json')
        schedule_id = response.data['id']
        wrong_trip = f'{TRIPS}{self.trip().id}/schedules/{schedule_id}/'
        self.assertEqual(self.client.delete(wrong_trip).status_code, 404)
        self.client.force_authenticate(self.other)
        item_url = f'{self.url}{schedule_id}/'
        self.assertEqual(self.client.post(self.url, self.values, format='json').status_code, 403)
        self.assertEqual(self.client.patch(item_url, {'title': '변경'}, format='json').status_code, 403)
        self.assertEqual(self.client.delete(item_url).status_code, 403)

    def test_warnings_and_existing_schedule_trip_constraints(self):
        self.beach.open_hours = '12:00~18:00\n쉬는 날: 연중무휴'
        self.beach.save(update_fields=['open_hours'])
        response = self.client.post(self.url, self.values, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['warnings'], ['등록된 영업시간을 벗어납니다.'])
        self.assertEqual(self.patch(self.selected_trip.id, start_date='2027-01-11').status_code, 400)
        self.assertEqual(self.patch(self.selected_trip.id, destination=self.osaka.id).status_code, 400)


class TripCreateTests(TripTestCase):
    def test_login_required(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(TRIPS).status_code, 401)
        self.assertEqual(self.create().status_code, 401)

    def test_only_required_fields(self):
        response = self.create()
        self.assertEqual(response.status_code, 201)
        trip = Trip.objects.get(pk=response.data['id'])
        self.assertEqual(trip.user, self.me)
        self.assertEqual(trip.preferences, {})
        self.assertEqual(trip.transport, '상관없음')
        self.assertIsNone(trip.budget)
        self.assertIsNone(response.data['destination'])
        self.assertEqual(response.data['title'], '2027-01-10 여행')

    def test_every_field(self):
        preferences = {
            'extra_purposes': ['문화'], 'general_safety': 2, 'lodging_status': '정했어요',
            'lodging_anchor': {'name': '숙소', 'address': '부산 어딘가'},
            'lodging_facilities': ['wifi', 'laundry'], 'lodging_types': [],
            'nightly_lodging_budget': None, 'walk_limit_minutes': 20,
            'daily_travel_limit_minutes': 1440, 'pace': '여유롭게',
            'neighborhood': '상관없음', 'hard_requirements': ['medical_15min'],
        }
        response = self.create(
            budget=600000, transport='대중교통', destination=self.busan.pk,
            wanted_attractions=[self.beach.pk, self.temple.pk],
            need_water=1, need_toilet=2, need_internet=0, preferences=preferences,
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['preferences'], preferences)
        self.assertEqual(response.data['title'], '부산 여행')
        self.assertEqual(response.data['destination_name'], '부산')
        detail = self.client.get(f'{TRIPS}{response.data["id"]}/')
        self.assertEqual(detail.data, response.data)
        self.assertEqual(
            detail.data['wanted_attractions'], [self.beach.pk, self.temple.pk]
        )

    def test_one_day_trip(self):
        self.assertEqual(self.create(end_date='2027-01-10').status_code, 201)

    def test_owner_and_source_cannot_be_chosen(self):
        origin = self.trip(user=self.other)
        response = self.create(user=self.other.pk, copied_from=origin.pk)
        trip = Trip.objects.get(pk=response.data['id'])
        self.assertEqual(trip.user, self.me)
        self.assertIsNone(trip.copied_from)

    def test_wrong_values(self):
        cases = [
            ('end_date', {'end_date': '2027-01-09'}),
            ('start_date', {'start_date': '1월 10일'}),
            ('purpose', {'purpose': '먹방'}),
            ('purpose', {'purpose': None}),
            ('people', {'people': 0}),
            ('people', {'people': '2'}),
            ('people', {'people': 10 ** 30}),
            ('budget', {'budget': -1}),
            ('budget', {'budget': 1.5}),
            ('transport', {'transport': '비행기'}),
            ('destination', {'destination': 9999}),
            ('wanted_attractions', {'wanted_attractions': [9999]}),
            ('need_water', {'need_water': 3}),
            ('need_toilet', {'need_toilet': True}),
            ('preferences', {'preferences': None}),
            ('preferences', {'preferences': []}),
        ]
        for field, values in cases:
            with self.subTest(values):
                response = self.create(**values)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.data), [field])
        for field in ('purpose', 'start_date', 'end_date', 'people'):
            with self.subTest(field):
                conditions = self.conditions()
                del conditions[field]
                response = self.client.post(TRIPS, conditions, format='json')
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.data), [field])
        self.assertFalse(Trip.objects.exists())

    def test_wrong_preferences(self):
        anchor = {'name': '숙소', 'address': '부산'}
        cases = [
            ('favorite_color', '파랑'),
            ('general_safety', 3), ('general_safety', '2'), ('general_safety', True),
            ('general_safety', None),
            ('walk_limit_minutes', 0), ('walk_limit_minutes', 1.5),
            ('daily_travel_limit_minutes', 1441),
            ('nightly_lodging_budget', -1),
            ('pace', '빨리'), ('pace', []),
            ('lodging_types', '호텔'), ('lodging_types', ['상관없음']),
            ('lodging_types', ['호텔', '호텔']), ('lodging_types', [['호텔']]),
            ('extra_purposes', ['자연']),  # 대표 목적과 같음
            ('lodging_anchor', anchor),    # 숙소를 정하지 않음
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                response = self.create(preferences={key: value})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(list(response.data), ['preferences'])
                errors = response.data['preferences']
                self.assertEqual(list(errors), [key])
                self.assertIsInstance(errors[key], list)
        for value in ({'name': '숙소'}, {**anchor, 'name': ' '}, '숙소',
                      {**anchor, 'address': '가' * 201}, {**anchor, 'phone': '1'}):
            with self.subTest(value):
                response = self.create(preferences={
                    'lodging_status': '정했어요', 'lodging_anchor': value,
                })
                self.assertEqual(list(response.data['preferences']), ['lodging_anchor'])

    def test_error_message(self):
        response = self.create(preferences={'walk_limit_minutes': 0})
        self.assertEqual(
            response.data['preferences']['walk_limit_minutes'],
            ['1 이상의 정수를 입력하세요.'],
        )

    def test_attractions_fill_the_city(self):
        response = self.create(wanted_attractions=[self.beach.pk, self.temple.pk])
        self.assertEqual(response.data['destination'], self.busan.pk)
        self.assertEqual(response.data['title'], '부산 여행')

    def test_attractions_in_several_cities(self):
        wanted = [self.beach.pk, self.castle.pk]
        response = self.create(wanted_attractions=wanted)
        self.assertEqual(response.status_code, 400)
        self.assertIn('도시를 하나', response.data['destination'][0])
        response = self.create(wanted_attractions=wanted, destination=self.busan.pk)
        self.assertEqual(response.status_code, 400)
        self.assertIn('부산', response.data['wanted_attractions'][0])


class TripDetailTests(TripTestCase):
    def test_list_shows_only_mine_without_answers(self):
        mine = self.trip(destination=self.busan, preferences={'pace': '보통'})
        self.trip(user=self.other)
        response = self.client.get(TRIPS)
        self.assertEqual(response.data['count'], 1)
        row = response.data['results'][0]
        self.assertEqual((row['id'], row['destination_name']), (mine.pk, '부산'))
        # 여행 이름 예시를 만들 때 인원을 쓴다.
        self.assertEqual(row['people'], mine.people)
        self.assertNotIn('preferences', row)
        self.assertNotIn('budget', row)

    def test_other_persons_trip(self):
        url = f'{TRIPS}{self.trip(user=self.other).pk}/'
        for address in (url, f'{url}recommendations/'):
            self.assertEqual(self.client.get(address).status_code, 403)
        self.assertEqual(self.client.patch(url, {'people': 3}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertEqual(self.client.post(f'{url}recommendations/').status_code, 403)
        self.assertEqual(self.client.get(f'{TRIPS}9999/').status_code, 404)
        self.assertEqual(
            self.client.post(f'{TRIPS}9999/recommendations/').status_code, 404
        )

    def test_delete(self):
        trip = self.trip()
        self.assertEqual(self.client.delete(f'{TRIPS}{trip.pk}/').status_code, 204)
        self.assertFalse(Trip.objects.exists())

    def test_preferences_are_kept_or_replaced(self):
        trip = self.trip(preferences={'pace': '보통', 'general_safety': 2})
        self.patch(trip.pk, people=3)
        trip.refresh_from_db()
        self.assertEqual(trip.preferences, {'pace': '보통', 'general_safety': 2})
        self.patch(trip.pk, preferences={'pace': '알차게'})
        trip.refresh_from_db()
        self.assertEqual(trip.preferences, {'pace': '알차게'})
        self.patch(trip.pk, preferences={})
        trip.refresh_from_db()
        self.assertEqual(trip.preferences, {})

    def test_patch_checks_saved_values(self):
        trip = self.trip(preferences={'extra_purposes': ['문화']})
        self.assertEqual(
            list(self.patch(trip.pk, end_date='2027-01-09').data), ['end_date']
        )
        self.assertEqual(list(self.patch(trip.pk, purpose='문화').data), ['preferences'])
        trip.destination = self.busan
        trip.save()
        trip.wanted_attractions.set([self.beach])
        self.assertEqual(
            list(self.patch(trip.pk, destination=self.osaka.pk).data),
            ['wanted_attractions'],
        )
        response = self.patch(
            trip.pk, destination=self.osaka.pk, wanted_attractions=[self.castle.pk]
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['wanted_attractions'], [self.castle.pk])

    def test_choose_destination(self):
        trip_id = self.create().data['id']
        response = self.patch(trip_id, destination=self.busan.pk)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['title'], '부산 여행')
        # 회원이 정한 제목은 바꾸지 않는다.
        self.patch(trip_id, title='겨울 여행')
        response = self.patch(trip_id, destination=self.osaka.pk)
        self.assertEqual(response.data['title'], '겨울 여행')

    def test_rename(self):
        trip = self.trip(destination=self.busan, title='부산 여행')
        Recommendation.objects.create(
            trip=trip, destination=self.busan, rank=1, score=90,
            score_detail={}, ai_reason='이유',
        )
        response = self.patch(trip.pk, title='  친구 셋이 떠나는 부산 먹방  ')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['title'], '친구 셋이 떠나는 부산 먹방')
        # 이름만 바꾸면 추천 결과는 그대로 둔다.
        self.assertTrue(Recommendation.objects.filter(trip=trip).exists())
        for title, message in (
            ('   ', '여행 이름을 입력해 주세요.'),
            (None, '여행 이름을 입력해 주세요.'),
            ('가' * 101, '여행 이름은 100자까지 쓸 수 있습니다.'),
        ):
            response = self.patch(trip.pk, title=title)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.data['title'], [message])
        trip.refresh_from_db()
        self.assertEqual(trip.title, '친구 셋이 떠나는 부산 먹방')
        self.assertEqual(self.patch(trip.pk, title='가' * 100).status_code, 200)

    def test_old_recommendations_are_removed(self):
        trip = self.trip()
        row = Recommendation.objects.create(
            trip=trip, destination=self.busan, rank=1, score=90,
            score_detail={}, ai_reason='이유',
        )
        # 여행지를 고르거나 선택 설문을 바꾸는 것은 점수와 상관없다.
        self.patch(trip.pk, destination=self.busan.pk)
        self.patch(trip.pk, preferences={'pace': '보통'})
        self.patch(trip.pk, people=trip.people)
        self.assertTrue(Recommendation.objects.filter(pk=row.pk).exists())
        self.patch(trip.pk, people=3)
        self.assertFalse(Recommendation.objects.exists())


class CoursePublicTests(TripTestCase):
    """F31 코스 공개 설정. 일정이 있어야 공개할 수 있다."""

    def schedule(self, trip, hour=9):
        return ScheduleItem.objects.create(
            trip=trip, title='일정', date=date(2027, 1, 10),
            start_time=time(hour), end_time=time(hour + 1),
        )

    def test_publish_needs_a_schedule(self):
        trip = self.trip()
        response = self.patch(trip.pk, is_public=True)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['is_public'], ['일정을 작성한 여행만 공개할 수 있습니다.'])
        trip.refresh_from_db()
        self.assertFalse(trip.is_public)

        self.schedule(trip)
        response = self.patch(trip.pk, is_public=True)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data['is_public'])
        # 비공개로 돌리는 것은 언제든 된다.
        self.assertFalse(self.patch(trip.pk, is_public=False).data['is_public'])

    def test_a_new_trip_cannot_start_public(self):
        response = self.create(is_public=True)
        self.assertEqual(response.status_code, 400)
        self.assertIn('is_public', response.data)
        self.assertFalse(Trip.objects.exists())
        self.assertEqual(self.create(is_public=False).status_code, 201)

    def test_removing_the_last_schedule_unpublishes(self):
        trip = self.trip(is_public=True)
        first, second = self.schedule(trip), self.schedule(trip, hour=11)
        url = f'{TRIPS}{trip.pk}/schedules/'
        self.assertEqual(self.client.delete(f'{url}{first.pk}/').status_code, 204)
        trip.refresh_from_db()
        self.assertTrue(trip.is_public)
        self.assertEqual(self.client.delete(f'{url}{second.pk}/').status_code, 204)
        trip.refresh_from_db()
        self.assertFalse(trip.is_public)

    def test_an_empty_ai_schedule_unpublishes(self):
        trip = self.trip(destination=self.busan, is_public=True)
        self.schedule(trip)
        with patch('trips.views.make_schedule', return_value=[]):
            response = self.client.post(
                f'{TRIPS}{trip.pk}/ai-schedules/', {'keep_fixed': False}, format='json'
            )
        self.assertEqual(response.status_code, 201)
        trip.refresh_from_db()
        self.assertFalse(trip.is_public)

    def test_list_shows_public_state_and_schedule_count(self):
        empty = self.trip(title='빈 여행')
        full = self.trip(title='일정 있는 여행', is_public=True)
        self.schedule(full)
        self.schedule(full, hour=11)
        results = self.client.get(TRIPS).data['results']
        self.assertEqual([row['id'] for row in results], [full.pk, empty.pk])  # 최근 것부터
        rows = {row['id']: row for row in results}
        self.assertEqual((rows[empty.pk]['schedule_count'], rows[empty.pk]['is_public']), (0, False))
        self.assertEqual((rows[full.pk]['schedule_count'], rows[full.pk]['is_public']), (2, True))


class RecommendationTests(TripTestCase):
    def recommend(self, trip=None, **fields):
        trip = trip or self.trip(**fields)
        return self.client.post(f'{TRIPS}{trip.pk}/recommendations/')

    def names(self, response):
        return [row['name'] for row in response.data]

    def test_recommend_and_read_again(self):
        trip = self.trip()
        url = f'{TRIPS}{trip.pk}/recommendations/'
        self.assertEqual(self.client.get(url).data, [])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.names(response), ['부산', '오사카'])
        first = response.data[0]
        self.assertEqual((first['rank'], first['score']), (1, 100))
        self.assertEqual(first['destination'], self.busan.pk)
        self.assertEqual(first['score_detail'], {
            'purpose': 35, 'budget': None, 'season': None, 'transport': 15,
            'hygiene': None,
        })
        self.assertEqual(self.client.get(url).data, response.data)
        # 다시 추천해도 겹쳐서 쌓이지 않는다.
        self.client.post(url)
        self.assertEqual(Recommendation.objects.count(), 2)

    def test_rental_recommendations_use_saved_license_change(self):
        rental = self.trip(transport='렌터카')
        transit = self.trip(transport='대중교통')
        rental_url = f'{TRIPS}{rental.pk}/recommendations/'
        transit_url = f'{TRIPS}{transit.pk}/recommendations/'
        before = self.recommend(rental).data
        transit_before = self.recommend(transit).data
        self.assertTrue(before)
        self.assertTrue(all(row['score_detail']['transport'] == 0 for row in before))

        profile = self.client.patch('/api/v1/accounts/me/', {'has_license': True}, format='json')
        self.assertEqual(profile.status_code, 200)
        self.assertTrue(profile.data['has_license'])
        self.assertEqual(profile.data['nickname'], self.me.nickname)
        self.assertEqual(self.client.get(rental_url).data, [])
        self.assertEqual(self.client.get(transit_url).data, transit_before)

        after = self.recommend(rental).data
        self.assertTrue(after)
        self.assertTrue(all(row['score_detail']['transport'] == 15 for row in after))
        self.assertEqual(self.client.get(rental_url).data, after)
        self.client.patch('/api/v1/accounts/me/', {'has_license': False}, format='json')
        self.assertEqual(self.client.get(rental_url).data, [])

    def test_cost_and_season(self):
        self.city('대구', '자연', daily_cost=100_000, best_months=[1, 5])
        # 2명이 3일 동안, 1월에 여행한다.
        rows = {row['name']: row for row in self.recommend(budget=500_000).data}
        self.assertEqual(rows['대구']['expected_cost'], 600_000)
        self.assertEqual(rows['대구']['best_months'], [1, 5])
        # 예산 50만 원의 1.2배이므로 만점의 60%
        self.assertEqual(rows['대구']['score_detail']['budget'], 15)
        self.assertEqual(rows['대구']['score_detail']['season'], 20)
        # 자료가 없으면 지어내지 않는다.
        self.assertIsNone(rows['부산']['expected_cost'])
        self.assertEqual(rows['부산']['best_months'], [])

    def test_survey_does_not_change_scores(self):
        self.city('대구', '자연', '문화')
        self.city('경주', '문화')
        base = self.recommend().data
        answers = {
            'extra_purposes': ['문화', '쇼핑'], 'general_safety': 2, 'pace': '여유롭게',
            'hard_requirements': ['medical_15min', 'lodging_elevator'],
            'nightly_lodging_budget': 0, 'walk_limit_minutes': 1,
        }
        other = self.recommend(preferences=answers).data
        for rows in (base, other):
            for row in rows:
                row.pop('ai_reason')
        self.assertEqual(base, other)

    def test_exclusions(self):
        self.city('경보 3단계', '자연', alert_level=3)
        self.city('경보 2단계', '자연', alert_level=2)
        self.city('비싼 곳', '자연', daily_cost=100_001)
        self.city('조금 비싼 곳', '자연', daily_cost=100_000)
        # 2명 × 3일이므로 하루 10만 원이면 60만 원. 예산 40만 원의 1.5배다.
        names = self.names(self.recommend(budget=400_000))
        self.assertNotIn('경보 3단계', names)
        self.assertNotIn('비싼 곳', names)
        # 딱 1.5배인 곳과 자료가 없는 곳은 남는다.
        self.assertEqual(
            set(names), {'부산', '오사카', '경보 2단계', '조금 비싼 곳'}
        )

    def test_no_candidates(self):
        Destination.objects.update(alert_level=4)
        trip = self.trip()
        Recommendation.objects.create(
            trip=trip, destination=self.busan, rank=1, score=1, score_detail={},
            ai_reason='예전 결과',
        )
        response = self.recommend(trip)
        self.assertEqual((response.status_code, response.data), (200, []))
        self.assertFalse(Recommendation.objects.exists())
        self.ask.assert_not_called()

    def test_saves_ten(self):
        for number in range(12):
            self.city(f'도시{number}', '자연')
        response = self.recommend()
        self.assertEqual([row['rank'] for row in response.data], list(range(1, 11)))

    def test_same_score_order(self):
        Destination.objects.all().delete()
        self.city('다', '자연', '문화', '자연')
        plain = self.city('나', '자연', '자연', '문화')
        self.city('가', '자연', '자연', '문화', '쇼핑')   # 분류가 다양함
        self.city('라', '자연', '자연', '문화')
        liked = self.city('마', '자연', '자연', '문화')
        self.city('바', '자연', '자연', '문화', water=100)
        AttractionLike.objects.create(
            user=self.me, attraction=liked.attractions.first()
        )
        AttractionLike.objects.create(
            user=self.other, attraction=plain.attractions.first()
        )
        # 빈 항목이 적은 곳 → 내 관심이 많은 곳 → 분류가 다양한 곳 → 이름 순서
        self.assertEqual(
            self.names(self.recommend(need_water=2)), ['바', '마', '가', '나', '다', '라']
        )

    def test_only_one_source_counts_for_purpose(self):
        self.city('서울', *['자연'] * 9, source='TourAPI')
        rows = {row['name']: row for row in self.recommend().data}
        self.assertEqual(rows['부산']['score_detail']['purpose'], 35)
        self.assertIsNone(rows['서울']['score_detail']['purpose'])

    def test_ai_reason(self):
        self.ask.side_effect = None
        self.ask.return_value = {'reasons': {
            str(self.busan.pk): ' 바다가 가깝습니다.\n산도 있습니다. ',
            str(self.osaka.pk): ['이상한 답'], '9999': '없는 여행지',
        }}
        rows = {row['name']: row['ai_reason'] for row in self.recommend().data}
        self.assertEqual(rows['부산'], '바다가 가깝습니다. 산도 있습니다.')
        self.assertIn('오사카에서 조사한 관광지', rows['오사카'])

    def test_only_five_places_go_to_ai(self):
        for number in range(8):
            self.city(f'도시{number}', '자연')
        self.ask.side_effect = None
        self.ask.return_value = {'reasons': {
            str(city.pk): 'AI가 쓴 이유' for city in Destination.objects.all()
        }}
        reasons = [row['ai_reason'] for row in self.recommend().data]
        self.assertEqual(reasons[:5], ['AI가 쓴 이유'] * 5)
        self.assertNotIn('AI가 쓴 이유', reasons[5:])
        self.assertEqual(self.ask.call_count, 1)

    def test_strange_ai_answers(self):
        self.ask.side_effect = None
        pk = str(self.busan.pk)
        for answer in (None, [], {}, {'reasons': []}, {'reasons': {pk: ''}},
                       {'reasons': {pk: '가' * 1000}}):
            with self.subTest(answer=answer):
                self.ask.return_value = answer
                response = self.recommend()
                self.assertEqual(response.status_code, 201)
                self.assertEqual(
                    response.data[0]['ai_reason'],
                    '부산에서 조사한 관광지 3곳 중 2곳이 자연 관광지입니다. '
                    '여행 시기 점수는 자료가 없어 확인이 필요합니다.',
                )

    def test_basic_reason_when_purpose_does_not_matter(self):
        reason = self.recommend(purpose='상관없음').data[0]['ai_reason']
        self.assertIn('여행 목적을 뺀', reason)

    def test_private_information_is_not_sent_to_ai(self):
        self.me.smokes = self.me.drinks = True
        self.me.save()
        self.recommend(title='비밀 제목', preferences={
            'lodging_status': '정했어요',
            'lodging_anchor': {'name': '비밀 숙소', 'address': '비밀 주소'},
        })
        prompt = self.ask.call_args.args[0]
        self.assertIn('부산', prompt)
        for secret in ('me-secret-id', '내비밀별명', '비밀', '흡연', '음주', '알레르기', '종교'):
            self.assertNotIn(secret, prompt)


class ScoreTests(SimpleTestCase):
    """점수 공식 확인"""

    def trip(self, **fields):
        user = get_user_model()(has_license=fields.pop('has_license', False))
        return Trip(user=user, **{
            'purpose': '자연', 'people': 2, 'start_date': date(2027, 1, 10),
            'end_date': date(2027, 1, 12), **fields,
        })

    def test_purpose(self):
        trip = self.trip()
        # 15곳 중 6곳이면 0.4. 가장 높은 비율이 0.8이면 절반인 17.5점
        count = scoring.Counter({'자연': 6, '문화': 9})
        self.assertAlmostEqual(scoring.purpose_score(trip, count, 0.8), 17.5)
        # 관광지가 10곳보다 적으면 10으로 나눈다.
        few = scoring.Counter({'자연': 2})
        self.assertAlmostEqual(scoring.purpose_score(trip, few, 0.2), 35)
        self.assertEqual(scoring.purpose_score(trip, scoring.Counter(문화=3), 0.2), 0)
        # 관광지 자료가 없거나 목적이 상관없으면 점수를 만들지 않는다.
        self.assertIsNone(scoring.purpose_score(trip, scoring.Counter(), 0.2))
        self.assertIsNone(
            scoring.purpose_score(self.trip(purpose='상관없음'), few, 0)
        )

    def test_budget(self):
        place = Destination(daily_cost=100_000)  # 2명이 3일이면 60만 원
        for budget, score in ((600_000, 25), (480_000, 12.5), (400_000, 0),
                              (10_000_000, 25), (None, None)):
            with self.subTest(budget):
                result = scoring.budget_score(self.trip(budget=budget), place)
                if score is None:
                    self.assertIsNone(result)
                else:
                    self.assertAlmostEqual(result, score)
        self.assertIsNone(scoring.budget_score(self.trip(budget=0), Destination()))
        # 예산이 0원이어도 오류가 나지 않는다.
        free = self.trip(budget=0)
        self.assertTrue(scoring.is_excluded(free, place))
        self.assertEqual(scoring.budget_score(free, Destination(daily_cost=0)), 25)

    def test_season(self):
        trip = self.trip()  # 1월
        for months, score in (([1], 20), ([12], 10), ([2, 7], 10), ([3, 11], 0)):
            with self.subTest(months):
                place = Destination(best_months=months)
                self.assertEqual(scoring.season_score(trip, place), score)
        self.assertIsNone(scoring.season_score(trip, Destination()))
        december = self.trip(start_date=date(2027, 12, 31), end_date=date(2028, 1, 1))
        self.assertEqual(
            scoring.season_score(december, Destination(best_months=[1])), 10
        )

    def test_transport(self):
        self.assertEqual(scoring.transport_score(self.trip(transport='렌터카')), 0)
        licensed = self.trip(transport='렌터카', has_license=True)
        self.assertEqual(scoring.transport_score(licensed), 15)
        self.assertEqual(scoring.transport_score(self.trip(transport='도보 위주')), 15)

    def test_hygiene(self):
        place = Destination(water=100, toilet=40, internet=None)
        trip = self.trip(need_water=1, need_toilet=2, need_internet=2)
        # (100×1 + 40×2) ÷ 3 = 60%. 자료가 없는 인터넷은 뺀다.
        self.assertAlmostEqual(scoring.hygiene_score(trip, place), 3)
        self.assertIsNone(scoring.hygiene_score(self.trip(), place))
        self.assertIsNone(
            scoring.hygiene_score(self.trip(need_internet=2), place)
        )

    def test_total_uses_known_scores_only(self):
        detail = {'purpose': 30, 'budget': 20, 'season': 15, 'transport': 11, 'hygiene': None}
        self.assertEqual(scoring.total_score(detail), 80)
        self.assertEqual(sum(scoring.MAX_SCORES.values()), 100)


class RealDataTests(TestCase):
    """저장소에 있는 데이터로 계산한 결과 확인"""

    @classmethod
    def setUpTestData(cls):
        call_command('loaddata', 'places', verbosity=0)
        cls.user = get_user_model().objects.create_user('me', nickname='나')

    def test_not_too_many_ties(self):
        for purpose in Attraction.CATEGORIES:
            with self.subTest(purpose):
                results = scoring.rank_destinations(Trip(
                    user=self.user, purpose=purpose, people=2,
                    start_date=date(2027, 1, 10), end_date=date(2027, 1, 12),
                ))
                self.assertEqual(len(results), scoring.SAVED_COUNT)
                best = results[0]['total']
                ties = [r for r in results if abs(r['total'] - best) < 1e-6]
                self.assertLessEqual(len(ties), 5)


class AiTests(SimpleTestCase):
    def ask(self, *answers):
        with patch('urllib.request.urlopen', side_effect=answers) as urlopen:
            try:
                return ai.ask('질문')
            finally:
                self.urlopen = urlopen

    @staticmethod
    def answer(content):
        data = {'choices': [{'message': {'content': content}}]}
        return io.BytesIO(json.dumps(data).encode())

    @patch.dict('os.environ', {'AI_API_KEY': ''})
    def test_without_key(self):
        with self.assertRaises(ai.AiError):
            self.ask()
        self.urlopen.assert_not_called()

    @patch.dict('os.environ', {'AI_API_KEY': 'SECRET'})
    def test_answer(self):
        self.assertEqual(self.ask(self.answer('{"a": 1}')), {'a': 1})
        request = self.urlopen.call_args.args[0]
        self.assertEqual(request.full_url, ai.URL)
        self.assertEqual(json.loads(request.data)['model'], 'gpt-6-luna')

    @patch.dict('os.environ', {'AI_API_KEY': 'SECRET'})
    def test_errors(self):
        failures = [
            urllib.error.HTTPError(ai.URL, 401, 'SECRET', {}, io.BytesIO(b'SECRET')),
            urllib.error.URLError('SECRET'), TimeoutError(), ConnectionResetError(),
            io.BytesIO(b'<html>'), io.BytesIO(b'[]'), io.BytesIO(b'{"choices": []}'),
            self.answer('JSON이 아님'), self.answer(None),
        ]
        for failure in failures:
            with self.subTest(failure):
                with self.assertRaises(ai.AiError) as caught:
                    self.ask(failure)
                self.assertNotIn('SECRET', str(caught.exception))

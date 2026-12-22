from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from places.models import Attraction, Destination, Lodging

from .models import ScheduleItem, Trip
from .tests import fix_today


class CourseTests(APITestCase):
    url = '/api/v1/courses/'
    data = {'start_date': '2028-02-28'}

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username='owner', nickname='여행자')
        cls.reader = users.create_user(username='reader', nickname='독자')
        cls.city = Destination.objects.create(
            name='부산', country_code='KR', latitude=35, longitude=129,
        )
        place = dict(destination=cls.city, latitude=35, longitude=129, source='TourAPI', source_id='1')
        hotel = Lodging.objects.create(name='비공개숙소', kind='호텔', **place)
        beach = Attraction.objects.create(name='해운대', category='자연', **place)
        defaults = dict(
            user=cls.owner, purpose='자연', people=4, budget=500000, transport='렌터카',
            start_date='2026-12-30', end_date='2027-01-01', need_water=2,
            lodging=hotel, preferences={'memo': '비공개답변'},
        )
        cls.course = Trip.objects.create(
            title='바다 여행', destination=cls.city, is_public=True, **defaults,
        )
        cls.course.wanted_attractions.add(beach)
        private = Trip.objects.create(title='비공개여행', **defaults)
        Trip.objects.create(title='빈 여행', is_public=True, **defaults)
        for trip in (cls.course, private):
            ScheduleItem.objects.create(
                trip=trip, title='해변', attraction=beach, date='2027-01-01',
                start_time='10:00', end_time='11:00', cost=3000, is_fixed=True,
            )
        ScheduleItem.objects.create(
            trip=cls.course, title='산책', date='2026-12-30', start_time='12:00', end_time='13:00',
        )
        cls.detail = f'{cls.url}{cls.course.pk}/'
        cls.copy = cls.detail + 'copies/'

    def setUp(self):
        fix_today(self)  # 오늘은 2026-12-01

    def test_public_list_and_filter(self):
        result = self.client.get(self.url, {'page': 1})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data['count'], 1)
        self.assertEqual(result.data['results'][0]['nickname'], '여행자')
        for destination, count in ((self.city.pk, 1), (self.city.pk + 1, 0)):
            response = self.client.get(self.url, {'destination': destination})
            self.assertEqual(response.data['count'], count)
        self.assertEqual(self.client.get(self.url, {'destination': 'abc'}).status_code, 400)

    def test_only_public_fields_and_ordered_schedules(self):
        for url in (self.url, self.detail):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            for private in ('lodging', 'preferences', '비공개답변', '비공개숙소', 'budget',
                            'people', 'need_water', 'username', 'is_fixed', 'cost'):
                self.assertNotContains(response, private)
        items = response.data['schedules']
        self.assertEqual([item['title'] for item in items], ['산책', '해변'])
        self.assertIsNone(items[0]['attraction_name'])
        self.assertEqual(items[1]['attraction_name'], '해운대')
        self.assertEqual(items[1]['start_time'], '10:00')

    def test_login_required_for_copy(self):
        self.assertEqual(self.client.post(self.copy, self.data).status_code, 401)

    def test_unpublished_after_view_or_missing(self):
        self.client.force_authenticate(self.reader)
        self.assertEqual(self.client.get(self.detail).status_code, 200)
        self.course.is_public = False
        self.course.save(update_fields=['is_public'])
        for url in (self.detail, self.url + '99999/'):
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url + 'copies/', self.data).status_code, 404)
        self.assertFalse(self.reader.trips.exists())

    def test_private_copy_shifts_dates_and_resets_personal_choices(self):
        self.client.force_authenticate(self.reader)
        response = self.client.post(self.copy, {
            **self.data, 'is_public': True, 'user': self.owner.pk, 'people': 8,
        })
        self.assertEqual(response.status_code, 201)
        copy = self.reader.trips.get()
        self.assertEqual(response.data, {
            'id': copy.pk, 'copied_from': self.course.pk, 'is_public': False,
        })
        self.assertEqual(copy.copied_from, self.course)
        self.assertFalse(copy.is_public)
        self.assertEqual(copy.destination, self.city)
        self.assertEqual(copy.start_date, date(2028, 2, 28))
        self.assertEqual(copy.end_date, date(2028, 3, 1))
        self.assertEqual((copy.purpose, copy.people, copy.budget), (Trip.ANY, 1, None))
        self.assertEqual((copy.preferences, copy.lodging, copy.need_water), ({}, None, 0))
        self.assertEqual(copy.transport, Trip.ANY)
        self.assertFalse(copy.wanted_attractions.exists())
        walk, beach = copy.schedules.all()
        self.assertEqual((walk.date, beach.date), (copy.start_date, copy.end_date))
        self.assertEqual(beach.attraction.name, '해운대')
        self.assertFalse(beach.is_fixed)
        self.assertEqual(beach.cost, 0)
        walk.delete()
        self.assertEqual(self.course.schedules.count(), 2)
        self.assertTrue(self.course.schedules.get(title='해변').is_fixed)

    def test_invalid_dates_leave_no_copy(self):
        self.client.force_authenticate(self.reader)
        for data in ({}, {'start_date': '2027-02-29'}, {'start_date': '9999-12-31'}):
            self.assertEqual(self.client.post(self.copy, data).status_code, 400)
        self.assertFalse(self.reader.trips.exists())

    def test_past_start_date_is_refused(self):
        self.client.force_authenticate(self.reader)
        response = self.client.post(self.copy, {'start_date': '2026-11-30'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('출발일이 이미 지났습니다. 오늘(2026-12-01)', response.data['start_date'][0])
        self.assertFalse(self.reader.trips.exists())
        response = self.client.post(self.copy, {'start_date': '2026-12-01'})
        self.assertEqual(response.status_code, 201, response.data)

    def test_schedule_failure_rolls_back_trip(self):
        self.client.force_authenticate(self.reader)
        with patch.object(ScheduleItem.objects, 'bulk_create', side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(self.copy, self.data)
        self.assertFalse(self.reader.trips.exists())

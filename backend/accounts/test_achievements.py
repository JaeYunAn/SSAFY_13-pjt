from rest_framework.test import APITestCase

from .models import User


class AchievementTests(APITestCase):
    url = '/api/v1/accounts/me/achievements/'

    def test_requires_login(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_only_my_records(self):
        me = User.objects.create_user(username='me', nickname='여행자')
        other = User.objects.create_user(username='other', nickname='다른 사람')
        self.client.force_authenticate(me)
        for user in (me, other):
            trip = user.trips.create(title='산책', people=1, purpose='자연',
                                     start_date='2026-12-01', end_date='2026-12-02')
            trip.schedules.create(title='공원', date='2026-12-01',
                                  start_time='10:00', end_time='11:00')
            user.posts.create(title='기록', category='후기', content='좋았어요')
        me.posts.create(title='질문', category='자유', content='어디로 갈까요?')
        result = self.client.get(self.url).json()
        self.assertEqual(result['user_id'], me.id)
        self.assertEqual(result['posts'], 2)
        self.assertEqual(result['reviews'], 1)
        self.assertEqual(result['likes'], 0)
        self.assertEqual(len(result['trips']), 1)
        row = result['trips'][0]
        self.assertEqual(row['id'], me.trips.get().id)
        self.assertEqual(row['schedule_count'], 1)
        self.assertNotIn('preferences', row)
        self.assertNotIn('lodging', row)
        me.trips.all().delete()
        self.assertEqual(self.client.get(self.url).json()['trips'], [])

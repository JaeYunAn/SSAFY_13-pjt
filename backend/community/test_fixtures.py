from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from trips.models import ScheduleItem, Trip

from .models import Comment, Post, PostLike


class CommunityFixtureTests(APITestCase):
    fixtures = ['places']

    def load_examples(self):
        call_command('load_community', verbosity=0)

    def test_public_examples(self):
        self.load_examples()
        users = get_user_model().objects.all()
        self.assertEqual(users.count(), 3)
        for user in users:
            self.assertFalse(user.has_usable_password())
            self.assertFalse(user.is_active)
            self.assertIn('예시', user.nickname)
        self.assertEqual(Post.objects.count(), 10)
        self.assertEqual(Comment.objects.count(), 15)
        self.assertEqual(PostLike.objects.count(), 20)
        self.assertEqual(set(Post.objects.values_list('category', flat=True)), {'자유', '후기', '코스'})
        for post in Post.objects.select_related('trip'):
            self.assertIn('[예시]', post.title)
            if post.category == '자유':
                self.assertIsNone(post.trip)
                continue
            self.assertEqual(post.user_id, post.trip.user_id)
            if post.category == '후기':
                self.assertLess(post.trip.end_date, timezone.localdate())
                self.assertIn(post.rating, range(1, 6))
            else:
                self.assertTrue(post.trip.is_public)

        self.assertEqual(self.client.get('/api/v1/posts/').data['count'], 10)
        self.assertEqual(self.client.get('/api/v1/courses/').data['count'], 3)
        self.assertEqual(ScheduleItem.objects.count(), 12)
        for trip in Trip.objects.all():
            self.assertEqual(trip.preferences, {})
            self.assertIsNone(trip.lodging_id)
            self.assertEqual(trip.schedules.count(), 4)
            for item in trip.schedules.select_related('attraction'):
                self.assertEqual(item.attraction.destination_id, trip.destination_id)
                self.assertTrue(trip.start_date <= item.date <= trip.end_date)
                self.assertLess(item.start_time, item.end_time)

    def test_existing_member_is_preserved(self):
        member = get_user_model().objects.create_user(pk=9001, username='existing', nickname='기존 회원')
        with self.assertRaises(CommandError):
            self.load_examples()
        member.refresh_from_db()
        self.assertEqual(member.username, 'existing')
        self.assertFalse(Post.objects.exists())

    def test_second_load_preserves_changes(self):
        self.load_examples()
        Post.objects.filter(pk=9001).update(title='수정한 제목')
        with self.assertRaises(CommandError):
            self.load_examples()
        self.assertEqual(Post.objects.get(pk=9001).title, '수정한 제목')

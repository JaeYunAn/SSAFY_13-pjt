from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from places.models import Destination, Lodging
from trips.models import Trip

from .models import Comment, Post, PostLike


class CommunityAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.boss = users.create_superuser(username='boss', nickname='관리자')
        cls.member = users.create_user(username='writer', nickname='회원')
        city = Destination.objects.create(name='부산', country_code='KR', latitude=35, longitude=129)
        hotel = Lodging.objects.create(
            destination=city, name='비공개호텔', kind='호텔', latitude=35, longitude=129,
            source='TourAPI', source_id='1',
        )
        cls.trip = Trip.objects.create(
            user=cls.member, title='부산 여행', purpose='자연', people=2, lodging=hotel,
            start_date='2026-10-01', end_date='2026-10-02', preferences={'test': '비공개답변'},
        )
        cls.post = Post.objects.create(
            title='바닷가', content='갈매기', user=cls.member, trip=cls.trip, category='후기',
        )
        Post.objects.create(title='산', content='단풍', user=cls.boss, category='자유')
        cls.comment = Comment.objects.create(post=cls.post, content='멋져요', user=cls.member)
        cls.posts = reverse('admin:community_post_changelist')
        cls.edit = reverse('admin:community_post_change', args=[cls.post.pk])
        cls.comments = reverse('admin:community_comment_changelist')
        cls.edit_comment = reverse('admin:community_comment_change', args=[cls.comment.pk])

    def setUp(self):
        self.client.force_login(self.boss)

    def test_admin_pages_and_member_access(self):
        self.assertFalse(admin.site.is_registered(PostLike))
        self.assertContains(self.client.get(reverse('admin:index')), '커뮤니티')
        pages = (self.posts, self.edit, self.comments, self.edit_comment)
        for url in pages:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            for private in ('preferences', 'field-lodging', 'name="lodging"', '비공개답변', '비공개호텔', '선택 설문'):
                self.assertNotContains(response, private)
        self.client.force_login(self.member)
        for url in pages:
            self.assertRedirects(self.client.get(url), reverse('admin:login') + '?next=' + url)

    def test_search_and_count(self):
        for query in ('바닷가', '갈매기', 'writer'):
            response = self.client.get(self.posts, {'q': query})
            rows = list(response.context['cl'].result_list)
            self.assertEqual(rows, [self.post])
            self.assertEqual(rows[0].comment_total, 1)

    def test_delete_inline_preserves_trip(self):
        response = self.client.get(self.edit)
        self.assertContains(response, f'{self.trip.pk} · 부산 여행')
        self.assertNotContains(response, 'name="trip"')
        self.assertContains(response, '멋져요')
        response = self.client.post(self.edit, {
            'title': self.post.title, 'category': '후기', 'content': self.post.content,
            'user': self.member.pk, 'trip': '', 'comments-TOTAL_FORMS': '1',
            'comments-INITIAL_FORMS': '1', 'comments-0-id': self.comment.pk,
            'comments-0-post': self.post.pk, 'comments-0-DELETE': 'on',
        })
        self.assertRedirects(response, self.posts)
        self.assertFalse(Comment.objects.filter(pk=self.comment.pk).exists())
        self.post.refresh_from_db()
        self.assertEqual(self.post.trip_id, self.trip.pk)

    def test_delete_post_removes_comments_and_keeps_trip(self):
        url = reverse('admin:community_post_delete', args=[self.post.pk])
        self.assertRedirects(self.client.post(url, {'post': 'yes'}), self.posts)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())
        self.assertFalse(Comment.objects.filter(pk=self.comment.pk).exists())
        self.assertTrue(Trip.objects.filter(pk=self.trip.pk).exists())

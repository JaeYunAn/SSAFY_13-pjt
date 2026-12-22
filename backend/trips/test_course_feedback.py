"""공개 코스 추천과 댓글 (API 56~60), 추천 많은 순 코스 목록 (API 30)."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from community.models import Post
from places.models import Destination

from .models import CourseComment, CourseLike, ScheduleItem, Trip

URL = '/api/v1/courses/'


class CourseFeedbackTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.owner = users.create_user(username='owner', nickname='여행자')
        cls.reader = users.create_user(username='reader', nickname='독자')
        cls.other = users.create_user(username='other', nickname='이웃')
        cls.city = Destination.objects.create(
            name='부산', country_code='KR', latitude=35, longitude=129,
        )
        cls.old = cls.course('먼저 만든 코스')
        cls.new = cls.course('나중에 만든 코스')
        cls.hidden = cls.course('비공개 여행', public=False)

    @classmethod
    def course(cls, title, public=True):
        trip = Trip.objects.create(
            user=cls.owner, title=title, purpose='자연', people=2, destination=cls.city,
            start_date='2027-01-10', end_date='2027-01-11', is_public=public,
        )
        ScheduleItem.objects.create(
            trip=trip, title='해변', date='2027-01-10', start_time='10:00', end_time='11:00',
        )
        return trip

    def like(self, course, user):
        self.client.force_authenticate(user)
        return self.client.post(f'{URL}{course.pk}/likes/')

    def comment(self, course, user, content='좋은 코스네요'):
        self.client.force_authenticate(user)
        return self.client.post(f'{URL}{course.pk}/comments/', {'content': content})

    def titles(self, **params):
        self.client.force_authenticate(None)
        rows = self.client.get(URL, params).data['results']
        return [(row['title'], row['like_count'], row['comment_count']) for row in rows]

    def test_like_counts_once_and_second_press_cancels(self):
        response = self.like(self.old, self.reader)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data, {'liked': True, 'like_count': 1})
        # 같은 회원이 다시 추천해도 한 번만 센다.
        response = self.like(self.old, self.reader)
        self.assertEqual((response.status_code, response.data['like_count']), (200, 1))
        self.like(self.old, self.other)
        self.client.force_authenticate(self.reader)
        response = self.client.delete(f'{URL}{self.old.pk}/likes/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {'liked': False, 'like_count': 1})
        self.assertEqual(list(CourseLike.objects.values_list('user__username', flat=True)), ['other'])

    def test_most_liked_courses_come_first(self):
        # 추천이 같으면 최근에 만든 코스가 먼저다.
        self.assertEqual(self.titles(), [('나중에 만든 코스', 0, 0), ('먼저 만든 코스', 0, 0)])
        self.like(self.old, self.reader)
        self.like(self.old, self.other)
        self.like(self.new, self.reader)
        self.comment(self.new, self.reader)
        self.assertEqual(self.titles(), [('먼저 만든 코스', 2, 0), ('나중에 만든 코스', 1, 1)])
        self.assertEqual(
            self.titles(destination=self.city.pk),
            [('먼저 만든 코스', 2, 0), ('나중에 만든 코스', 1, 1)],
        )

    def test_detail_shows_counts_my_like_and_comments(self):
        self.like(self.old, self.reader)
        self.comment(self.old, self.other, '첫 댓글')
        self.comment(self.old, self.reader, '두 번째 댓글')
        detail = f'{URL}{self.old.pk}/'
        self.client.force_authenticate(self.reader)
        data = self.client.get(detail).data
        self.assertEqual((data['like_count'], data['comment_count'], data['liked']), (1, 2, True))
        self.assertEqual(
            [(c['nickname'], c['content'], c['is_author']) for c in data['comments']],
            [('이웃', '첫 댓글', False), ('독자', '두 번째 댓글', True)],
        )
        self.assertNotIn('preferences', data)
        self.client.force_authenticate(None)
        self.assertFalse(self.client.get(detail).data['liked'])

    def test_detail_links_posts_that_introduce_the_course(self):
        first = Post.objects.create(user=self.reader, trip=self.old, category='코스', title='먼저 쓴 소개', content='가')
        Post.objects.create(user=self.other, trip=self.old, category='코스', title='나중에 쓴 소개', content='나')
        Post.objects.create(user=self.other, trip=self.old, category='자유', title='자유 글', content='다')
        Post.objects.create(user=self.other, trip=self.new, category='코스', title='다른 코스 소개', content='라')
        self.client.force_authenticate(None)
        posts = self.client.get(f'{URL}{self.old.pk}/').data['posts']
        self.assertEqual(
            [(p['title'], p['nickname']) for p in posts], [('나중에 쓴 소개', '이웃'), ('먼저 쓴 소개', '독자')]
        )
        self.assertEqual(set(posts[1]), {'id', 'title', 'nickname', 'created_at'})
        self.assertEqual(posts[1]['id'], first.pk)

    def test_login_needed_and_private_course_hidden(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(f'{URL}{self.old.pk}/likes/').status_code, 401)
        self.assertEqual(
            self.client.post(f'{URL}{self.old.pk}/comments/', {'content': '안녕'}).status_code, 401
        )
        self.assertEqual(self.like(self.hidden, self.reader).status_code, 404)
        self.assertEqual(self.comment(self.hidden, self.reader).status_code, 404)
        self.assertFalse(CourseLike.objects.exists() or CourseComment.objects.exists())

    def test_only_author_edits_or_deletes_comment(self):
        response = self.comment(self.old, self.reader)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['nickname'], '독자')
        self.assertTrue(response.data['is_author'])
        url = f'/api/v1/course-comments/{response.data["id"]}/'
        self.assertEqual(self.comment(self.old, self.reader, '').status_code, 400)

        self.client.force_authenticate(self.owner)  # 코스 주인도 남의 댓글은 못 고친다.
        self.assertEqual(self.client.patch(url, {'content': '바꿈'}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)

        self.client.force_authenticate(self.reader)
        response = self.client.patch(url, {'content': '고친 댓글'})
        self.assertEqual((response.status_code, response.data['content']), (200, '고친 댓글'))
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertFalse(CourseComment.objects.exists())

    def test_unpublished_course_keeps_feedback_hidden(self):
        self.like(self.old, self.reader)
        comment_id = self.comment(self.old, self.reader).data['id']
        Trip.objects.filter(pk=self.old.pk).update(is_public=False)
        self.client.force_authenticate(self.reader)
        url = f'/api/v1/course-comments/{comment_id}/'
        self.assertEqual(self.client.patch(url, {'content': '바꿈'}).status_code, 404)
        self.assertEqual(self.client.delete(f'{URL}{self.old.pk}/likes/').status_code, 404)
        # 다시 공개하면 추천과 댓글이 그대로 보인다.
        Trip.objects.filter(pk=self.old.pk).update(is_public=True)
        data = self.client.get(f'{URL}{self.old.pk}/').data
        self.assertEqual((data['like_count'], data['comment_count']), (1, 1))

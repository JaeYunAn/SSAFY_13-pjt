from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from trips.models import Trip

from .models import Comment, Post, PostLike


class PostApiTests(APITestCase):
    url = '/api/v1/posts/'

    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.writer = users.create_user(username='writer', nickname='여행자')
        cls.other = users.create_user(username='other', nickname='독자')
        cls.data = {'category': '자유', 'title': '부산 여행', 'content': '바다 구경'}
        cls.post = Post.objects.create(user=cls.writer, **cls.data)
        cls.detail = f'{cls.url}{cls.post.pk}/'
        yesterday = timezone.localdate() - timedelta(days=1)
        cls.trip = Trip.objects.create(
            user=cls.writer, title='비공개 일정', purpose='자연', people=1,
            start_date=yesterday, end_date=yesterday, preferences={'secret': '설문 답변'},
        )

    def test_public_search_and_category(self):
        Post.objects.create(user=self.other, title='부산', content='산책', category='코스')
        for query in ('부산', ' 바다 '):
            response = self.client.get(self.url, {'category': '자유', 'q': query})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['count'], 1)
            self.assertEqual(response.data['results'][0]['id'], self.post.pk)
        self.assertEqual(self.client.get(self.url, {'q': '서울'}).data['count'], 0)

    def test_pagination_newest_first(self):
        Post.objects.bulk_create([Post(user=self.other, **self.data) for _ in range(20)])
        response = self.client.get(self.url, {'page': 2})
        self.assertEqual(response.data['count'], 21)
        self.assertEqual([p['id'] for p in response.data['results']], [self.post.pk])

    def test_public_detail_counts_and_comments(self):
        for user in (self.writer, self.other):
            PostLike.objects.create(user=user, post=self.post)
            Comment.objects.create(user=user, post=self.post, content='안녕')
        result = self.client.get(self.detail).data
        self.assertEqual((result['like_count'], result['comment_count']), (2, 2))
        self.assertEqual([c['nickname'] for c in result['comments']], ['여행자', '독자'])
        self.assertFalse(result['is_author'])
        self.assertEqual(self.client.get(self.url + '9999/').status_code, 404)

    def test_anonymous_cannot_write(self):
        self.assertEqual(self.client.post(self.url, self.data).status_code, 401)
        self.assertEqual(self.client.patch(self.detail, self.data).status_code, 401)
        self.assertEqual(self.client.delete(self.detail).status_code, 401)

    def test_only_author_can_change_or_delete(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(self.detail, {'title': '변경'}).status_code, 403)
        self.assertEqual(self.client.delete(self.detail).status_code, 403)
        self.client.force_authenticate(self.writer)
        response = self.client.patch(self.detail, {'title': '새 제목', 'user': self.other.pk})
        self.assertEqual(response.status_code, 200)
        self.post.refresh_from_db()
        self.assertEqual((self.post.title, self.post.user), ('새 제목', self.writer))
        self.assertEqual(self.client.delete(self.detail).status_code, 204)
        self.assertFalse(Post.objects.filter(pk=self.post.pk).exists())

    def test_create_uses_logged_in_user(self):
        self.client.force_authenticate(self.writer)
        result = self.client.post(self.url, {**self.data, 'user': self.other.pk})
        self.assertEqual(result.status_code, 201)
        self.assertTrue(result.data['is_author'])
        self.assertEqual(result.data['nickname'], '여행자')
        self.assertEqual(result.data['like_count'], 0)
        self.assertEqual(result.data['comments'], [])

    def test_invalid_input(self):
        self.client.force_authenticate(self.writer)
        for invalid in ({'title': '  '}, {'content': ''}, {'category': '기타'}, {'rating': 5}):
            self.assertEqual(self.client.post(self.url, {**self.data, **invalid}).status_code, 400)

    def test_review_requires_own_finished_trip_and_rating(self):
        review = {**self.data, 'category': '후기', 'trip': self.trip.pk, 'rating': 5}
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(self.url, review).status_code, 400)
        self.client.force_authenticate(self.writer)
        for invalid in ({'trip': None}, {'rating': None}, {'rating': 0}, {'rating': 6}):
            self.assertEqual(self.client.post(self.url, {**review, **invalid}, format='json').status_code, 400)
        self.trip.end_date = timezone.localdate()
        self.trip.save()
        self.assertEqual(self.client.patch(self.detail, review).status_code, 400)

    def test_course_post_links_only_a_public_course(self):
        course = {**self.data, 'category': '코스', 'trip': self.trip.pk}
        self.client.force_authenticate(self.writer)
        response = self.client.post(self.url, course)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['trip'], ['공개한 코스를 골라 주세요.'])
        Trip.objects.filter(pk=self.trip.pk).update(is_public=True)
        response = self.client.post(self.url, course)
        self.assertEqual(response.status_code, 201)
        # 나중에 코스를 비공개로 돌려도 글의 제목과 내용은 고칠 수 있다.
        Trip.objects.filter(pk=self.trip.pk).update(is_public=False)
        url = f"{self.url}{response.data['id']}/"
        self.assertEqual(self.client.patch(url, {'title': '고친 제목'}).status_code, 200)
        self.assertEqual(self.client.patch(url, {'trip': self.trip.pk}).status_code, 400)

    def test_review_does_not_expose_private_trip_data(self):
        self.client.force_authenticate(self.writer)
        result = self.client.post(self.url, {
            **self.data, 'category': '후기', 'trip': self.trip.pk, 'rating': 4,
        })
        self.assertEqual(result.status_code, 201)
        url = f"{self.url}{result.data['id']}/"
        self.assertEqual(self.client.patch(url, {'rating': 5}).status_code, 200)
        self.client.force_authenticate(None)
        for path in (self.url, url):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            for private in ('preferences', 'lodging', '비공개 일정', '설문 답변', 'username'):
                self.assertNotContains(response, private)


class ReactionApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.writer = users.create_user(username='writer', nickname='글쓴이')
        cls.reader = users.create_user(username='reader', nickname='독자')
        cls.post = Post.objects.create(user=cls.writer, category='자유', title='부산', content='여행')
        cls.detail = f'/api/v1/posts/{cls.post.pk}/'
        cls.likes = cls.detail + 'likes/'
        cls.comments = cls.detail + 'comments/'
        cls.comment = Comment.objects.create(user=cls.reader, post=cls.post, content='반가워요')
        cls.edit = f'/api/v1/comments/{cls.comment.pk}/'

    def setUp(self):
        self.client.force_authenticate(self.reader)

    def test_login_required(self):
        self.client.force_authenticate(None)
        for method, url in (
            ('post', self.likes), ('delete', self.likes), ('post', self.comments),
            ('patch', self.edit), ('delete', self.edit),
        ):
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url, {'content': '댓글'})
                self.assertEqual(response.status_code, 401)

    def test_repeated_likes_and_cancellations(self):
        PostLike.objects.create(user=self.writer, post=self.post)
        for expected in (201, 200):
            response = self.client.post(self.likes)
            self.assertEqual(response.status_code, expected)
            self.assertEqual(response.data, {'liked': True, 'like_count': 2})
        self.assertTrue(self.client.get(self.detail).data['liked'])
        for _ in range(2):
            response = self.client.delete(self.likes)
            self.assertEqual(response.status_code, 204)
            self.assertEqual(response.content, b'')
        detail = self.client.get(self.detail).data
        self.assertFalse(detail['liked'])
        self.assertEqual(detail['like_count'], 1)
        self.assertEqual(self.post.likes.get().user, self.writer)

    def test_comment_create_edit_and_delete(self):
        response = self.client.post(self.comments, {
            'content': '좋은 정보', 'user': self.writer.pk, 'post': 999,
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['nickname'], '독자')
        self.assertTrue(response.data['is_author'])
        url = f"/api/v1/comments/{response.data['id']}/"
        response = self.client.patch(url, {'content': '수정한 댓글', 'user': self.writer.pk})
        self.assertEqual(response.status_code, 200)
        detail = self.client.get(self.detail).data
        self.assertEqual(detail['comment_count'], 2)
        self.assertEqual(detail['comments'][-1]['content'], '수정한 댓글')
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.post.comments.get(), self.comment)

    def test_post_author_cannot_change_another_members_comment(self):
        self.client.force_authenticate(self.writer)
        self.assertFalse(self.client.get(self.detail).data['comments'][0]['is_author'])
        self.assertEqual(self.client.patch(self.edit, {'content': '수정'}).status_code, 403)
        self.assertEqual(self.client.delete(self.edit).status_code, 403)
        self.comment.refresh_from_db()
        self.assertEqual(self.comment.content, '반가워요')

    def test_blank_content(self):
        data = {'content': '   '}
        self.assertEqual(self.client.post(self.comments, data).status_code, 400)
        self.assertEqual(self.client.patch(self.edit, data).status_code, 400)

    def test_missing_post_or_comment(self):
        self.post.delete()
        self.assertEqual(self.client.post(self.likes).status_code, 404)
        self.assertEqual(self.client.delete(self.likes).status_code, 404)
        self.assertEqual(self.client.post(self.comments, {'content': '댓글'}).status_code, 404)
        self.assertEqual(self.client.patch(self.edit, {'content': '수정'}).status_code, 404)
        self.assertEqual(self.client.delete(self.edit).status_code, 404)

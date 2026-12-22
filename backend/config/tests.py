from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from community.models import Post
from config.exceptions import NOT_FOUND, PARSE_ERROR, TOKEN_INVALID


class KoreanErrorTests(TestCase):
    """영어로 남던 오류 문구가 한국어로 나간다."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='error-check', password='Pumja-test-7291', nickname='오류확인'
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_not_found_is_korean(self):
        for url in [
            '/api/v1/trips/999999/',
            '/api/v1/attractions/999999/',
            '/api/v1/destinations/999999/',
            '/api/v1/courses/999999/',
            '/api/v1/posts/999999/',
            '/api/v1/comments/999999/',
            '/api/v1/course-comments/999999/',
        ]:
            method = self.client.delete if 'comments' in url else self.client.get
            response = method(url)
            with self.subTest(url=url):
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json(), {'detail': NOT_FOUND})

    def test_own_korean_message_is_kept(self):
        # 직접 쓴 한국어 문구는 그대로 둔다.
        other = get_user_model().objects.create_user(
            username='error-other', password='Pumja-test-7291', nickname='남'
        )
        post = Post.objects.create(user=other, category='자유', title='글', content='내용')
        response = self.client.patch(f'/api/v1/posts/{post.pk}/', {'title': '바꿈'}, format='json')
        self.assertEqual(response.status_code, 403)
        self.assertNotIn('No ', response.json()['detail'])

    def test_bad_token_is_korean_and_still_401(self):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION='Bearer abc.def.ghi')
        response = client.get('/api/v1/trips/')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {'detail': TOKEN_INVALID, 'code': 'token_not_valid'})
        # 화면은 401을 받으면 토큰을 다시 받는다. 인증 방식 안내 헤더도 그대로 보낸다.
        self.assertTrue(response.has_header('WWW-Authenticate'))

    def test_broken_json_is_korean(self):
        response = self.client.generic(
            'POST', '/api/v1/trips/', '{broken', content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'detail': PARSE_ERROR})

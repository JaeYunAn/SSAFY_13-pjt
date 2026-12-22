import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APIClient

from community.models import Post
from config.cors import DEFAULT_ORIGINS, LOCAL_ORIGIN, allowed_origins, origin_regexes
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


class CorsTests(TestCase):
    """화면 주소가 API를 불러도 되는지 정한다."""

    def test_default_and_extra_origins(self):
        self.assertEqual(allowed_origins(''), DEFAULT_ORIGINS)
        self.assertEqual(
            allowed_origins(' https://pumja.example/ , http://localhost:5173'),
            DEFAULT_ORIGINS + ['https://pumja.example'],
        )

    def test_local_ports_only_when_debug(self):
        self.assertEqual(origin_regexes(False), [])
        self.assertEqual(origin_regexes(True), [LOCAL_ORIGIN])

    def allowed(self, origin):
        response = self.client.options(
            '/api/v1/destinations/',
            HTTP_ORIGIN=origin,
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
        )
        return response.headers.get('Access-Control-Allow-Origin') == origin

    def test_vite_default_port_is_always_allowed(self):
        with self.settings(CORS_ALLOWED_ORIGIN_REGEXES=origin_regexes(False)):
            self.assertTrue(self.allowed('http://localhost:5173'))
            self.assertFalse(self.allowed('http://localhost:5174'))

    def test_other_local_ports_in_debug(self):
        with self.settings(CORS_ALLOWED_ORIGIN_REGEXES=origin_regexes(True)):
            for origin in ['http://localhost:5174', 'http://127.0.0.1:4173']:
                with self.subTest(origin=origin):
                    self.assertTrue(self.allowed(origin))
            # 다른 컴퓨터나 인터넷 주소는 받지 않는다.
            for origin in ['http://192.168.0.10:5173', 'http://localhost.evil.example:5173']:
                with self.subTest(origin=origin):
                    self.assertFalse(self.allowed(origin))


class ApiListTests(TestCase):
    """docs/spec.md 10번의 API 60개와 서버의 실제 주소·메서드가 같다."""

    def documented(self):
        path = settings.BASE_DIR.parent / 'docs' / 'spec.md'
        if not path.exists():
            self.skipTest('docs/spec.md가 없습니다.')
        spec = path.read_text(encoding='utf-8')
        section = spec[spec.index('\n## 10. API'):spec.index('\n## 11. ')]
        found = re.findall(r'^#### \d+\..*\n+`(GET|POST|PUT|PATCH|DELETE) (/api/v1/[^` ?]+)', section, re.M)
        return {(method, re.sub(r'\{[^}]+\}', '{}', url)) for method, url in found}

    def served(self):
        def walk(patterns, prefix=''):
            for pattern in patterns:
                if isinstance(pattern, URLResolver):
                    yield from walk(pattern.url_patterns, prefix + str(pattern.pattern))
                elif isinstance(pattern, URLPattern):
                    yield prefix + str(pattern.pattern), pattern.callback

        found = set()
        for route, view in walk(get_resolver().url_patterns):
            view_class = getattr(view, 'view_class', None)
            if not route.startswith('api/v1/') or view_class is None:
                continue
            for method in view_class.http_method_names:
                if method not in ('head', 'options') and hasattr(view_class, method):
                    found.add((method.upper(), '/' + re.sub(r'<[^>]+>', '{}', route)))
        return found

    def test_spec_matches_server(self):
        documented = self.documented()
        self.assertEqual(len(documented), 60)
        served = self.served()
        self.assertEqual(sorted(documented - served), [], '문서에는 있는데 서버에 없는 API')
        self.assertEqual(sorted(served - documented), [], '서버에는 있는데 문서에 없는 API')

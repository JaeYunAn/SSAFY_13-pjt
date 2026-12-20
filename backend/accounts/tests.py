from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, APITestCase
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import SensitiveInfo, User


class ProtectedView(APIView):
    """기본 설정만 사용하는 테스트용 API"""

    def get(self, request):
        return Response({'username': request.user.username})


class SetupTests(TestCase):
    """공통 틀 설정 확인"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='traveler', password='trip-test-1234', nickname='여행자'
        )
        self.view = ProtectedView.as_view()
        self.factory = APIRequestFactory()

    def test_user_model(self):
        self.assertIs(get_user_model(), User)
        self.assertFalse(self.user.has_license)
        self.assertNotEqual(self.user.password, 'trip-test-1234')

    def test_api_needs_login_by_default(self):
        response = self.view(self.factory.get('/'))
        self.assertEqual(response.status_code, 401)

    def test_api_accepts_access_token(self):
        token = RefreshToken.for_user(self.user).access_token
        request = self.factory.get('/', HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.view(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['username'], 'traveler')

    def test_refresh_token_can_be_blocked(self):
        refresh = RefreshToken.for_user(self.user)
        refresh.blacklist()
        with self.assertRaises(TokenError):
            RefreshToken(str(refresh))

    def test_health_check_is_public(self):
        response = self.client.get('/api/health/')
        self.assertEqual(response.status_code, 200)


class AccountTests(APITestCase):
    base = '/api/v1/accounts/'
    signup = {
        'username': 'traveler',
        'password': 'trip-test-1234',
        'password_confirm': 'trip-test-1234',
        'nickname': '여행자',
    }

    def login(self):
        self.client.post(self.base + 'signup/', self.signup)
        response = self.client.post(self.base + 'login/', {
            'username': self.signup['username'],
            'password': self.signup['password'],
        })
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {response.data["access"]}')
        return response.data['refresh']

    def test_withdrawal_requires_current_password_and_removes_only_self(self):
        url = self.base + 'me/'
        self.assertEqual(self.client.delete(url).status_code, 401)
        refresh = self.login()
        other = User.objects.create_user(username='another', nickname='다른 회원')
        self.client.put(url + 'sensitive/', {'agree': True, 'allergies': '테스트'})
        self.assertTrue(SensitiveInfo.objects.exists())
        for payload in ({}, {'password': 'wrong'}, {'password': 123}):
            self.assertEqual(self.client.delete(url, payload, format='json').status_code, 400)
        self.assertEqual(User.objects.count(), 2)
        response = self.client.delete(url, {
            'password': self.signup['password'], 'id': other.pk,
        }, format='json')
        self.assertEqual(response.status_code, 204)
        self.assertEqual(User.objects.get(), other)
        self.assertFalse(SensitiveInfo.objects.exists())
        self.assertEqual(self.client.get(url).status_code, 401)
        self.client.credentials()
        response = self.client.post(self.base + 'token/refresh/', {'refresh': refresh})
        self.assertEqual(response.status_code, 401)

    def test_signup_and_duplicate_username(self):
        response = self.client.post(self.base + 'signup/', self.signup)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(set(response.data), {'id', 'username', 'nickname'})
        self.assertTrue(User.objects.get(username='traveler').check_password('trip-test-1234'))
        response = self.client.post(self.base + 'signup/', self.signup)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data['username'], ['이미 사용 중인 아이디입니다.'])

    def test_invalid_password_and_confirmation(self):
        for password, confirm, field in [
            ('00000000', '00000000', 'password'),
            ('trip-test-1234', 'trip-test-2345', 'password_confirm'),
        ]:
            with self.subTest(field=field):
                response = self.client.post(self.base + 'signup/', {
                    **self.signup, 'password': password, 'password_confirm': confirm,
                })
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)
        self.assertFalse(User.objects.exists())

    def test_wrong_login(self):
        response = self.client.post(self.base + 'login/', {
            'username': 'unregistered', 'password': 'wrong',
        })
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data['detail'], '아이디 또는 비밀번호가 맞지 않습니다.')

    def test_refresh_then_logout(self):
        refresh = self.login()
        endpoint = self.base + 'token/refresh/'
        response = self.client.post(endpoint, {'refresh': refresh})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {'access'})
        response = self.client.post(self.base + 'logout/', {'refresh': refresh})
        self.assertEqual(response.status_code, 204)
        response = self.client.post(endpoint, {'refresh': refresh})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data['detail'], '다시 로그인해 주세요.')

    def test_other_users_refresh_cannot_be_revoked(self):
        self.login()
        other = User.objects.create_user(username='other')
        refresh = str(RefreshToken.for_user(other))
        response = self.client.post(self.base + 'logout/', {'refresh': refresh})
        self.assertEqual(response.status_code, 400)
        response = self.client.post(self.base + 'token/refresh/', {'refresh': refresh})
        self.assertEqual(response.status_code, 200)

    def test_profile_requires_login_and_only_updates_sent_fields(self):
        endpoint = self.base + 'me/'
        self.assertEqual(self.client.get(endpoint).status_code, 401)
        self.login()
        response = self.client.patch(endpoint, {'nickname': '새별명', 'has_license': True})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {
            'id': User.objects.get().id, 'nickname': '새별명', 'has_license': True,
            'smokes': False, 'drinks': False, 'sensitive_agreed': False,
        })
        self.client.patch(endpoint, {'smokes': True})
        response = self.client.get(endpoint)
        self.assertEqual(response.data['nickname'], '새별명')
        self.assertTrue(response.data['smokes'])

    def test_sensitive_info_requires_consent_and_is_deleted_on_revocation(self):
        endpoint = self.base + 'me/sensitive/'
        self.assertEqual(self.client.put(endpoint, {'agree': True}).status_code, 401)
        self.login()
        for body in ({'allergies': '땅콩'}, {'agree': False, 'religion': '선택 입력'}):
            response = self.client.put(endpoint, body)
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.data['agree'], ['동의가 필요합니다.'])
        self.assertFalse(SensitiveInfo.objects.exists())

        response = self.client.put(endpoint, {'agree': True, 'allergies': '땅콩'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['allergies'], '땅콩')
        self.assertEqual(response.data['religion'], '')
        self.assertTrue(response.data['agreed_at'])
        profile = self.client.get(self.base + 'me/').data
        self.assertTrue(profile['sensitive_agreed'])
        self.assertNotIn('allergies', profile)
        self.assertNotIn('religion', profile)

        self.assertEqual(self.client.delete(endpoint).status_code, 204)
        self.assertFalse(SensitiveInfo.objects.exists())
        self.assertFalse(self.client.get(self.base + 'me/').data['sensitive_agreed'])

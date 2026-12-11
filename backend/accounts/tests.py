from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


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

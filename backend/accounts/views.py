from django.db import IntegrityError, transaction
from django.db.models import Count, F, Q
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.generics import CreateAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import SensitiveInfo, User
from .serializers import (
    DUPLICATE_USERNAME,
    LoginSerializer,
    ProfileSerializer,
    SensitiveInfoSerializer,
    SignupSerializer,
)


class SignupView(CreateAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = SignupSerializer

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError as error:
            if User.objects.filter(username=serializer.validated_data['username']).exists():
                raise serializers.ValidationError({'username': [DUPLICATE_USERNAME]}) from error
            raise


class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except (TokenError, AuthenticationFailed, User.DoesNotExist, serializers.ValidationError):
            return Response({'detail': '다시 로그인해 주세요.'}, status=status.HTTP_401_UNAUTHORIZED)
        return Response(serializer.validated_data)


class LogoutView(APIView):
    def post(self, request):
        serializer = serializers.Serializer(data=request.data)
        serializer.fields['refresh'] = serializers.CharField()
        serializer.is_valid(raise_exception=True)
        try:
            refresh = RefreshToken(serializer.validated_data['refresh'])
        except TokenError:
            # 이미 만료되거나 차단된 토큰은 다시 사용할 수 없다.
            return Response(status=status.HTTP_204_NO_CONTENT)

        user_id = getattr(request.user, api_settings.USER_ID_FIELD)
        if str(refresh.get(api_settings.USER_ID_CLAIM)) != str(user_id):
            raise serializers.ValidationError({'refresh': ['내 로그인 토큰을 입력해 주세요.']})
        refresh.blacklist()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProfileView(APIView):
    def delete(self, request):
        password = request.data.get('password') if isinstance(request.data, dict) else None
        if not isinstance(password, str) or not password or not request.user.check_password(password):
            raise serializers.ValidationError({'password': ['현재 비밀번호를 확인해 주세요.']})
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    def get(self, request):
        return Response(ProfileSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class SensitiveInfoView(APIView):
    def put(self, request):
        serializer = SensitiveInfoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        info, _ = SensitiveInfo.objects.update_or_create(
            user=request.user,
            defaults={
                'allergies': '',
                'religion': '',
                **serializer.validated_data,
                'agreed_at': timezone.now(),
            },
        )
        return Response(SensitiveInfoSerializer(info).data)

    def delete(self, request):
        SensitiveInfo.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AchievementView(APIView):
    """내가 보유한 기록으로 여행 업적을 계산한다."""

    def get(self, request):
        user = request.user
        posts = user.posts.aggregate(
            posts=Count('id'), reviews=Count('id', filter=Q(category='후기'))
        )
        # 브라우저의 준비물 기록과 대조할 최소한의 여행 조건만 내려준다.
        trips = user.trips.values(
            'id', 'start_date', 'end_date', 'transport', 'purpose', 'is_public',
            country_code=F('destination__country_code'),
        ).annotate(schedule_count=Count('schedules'))
        return Response({
            **posts,
            'user_id': user.id,
            'likes': user.attraction_likes.count(),
            'trips': list(trips),
        })

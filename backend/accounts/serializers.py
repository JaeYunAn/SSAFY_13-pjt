from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import SensitiveInfo, User


DUPLICATE_USERNAME = '이미 사용 중인 아이디입니다.'


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ('id', 'username', 'password', 'password_confirm', 'nickname')

        extra_kwargs = {'username': {'validators': User._meta.get_field('username').validators}}

    def validate_username(self, username):
        username = User.normalize_username(username)
        field = self.fields['username']
        field.run_validators(username)
        if User.objects.filter(username=username).exists():
            raise serializers.ValidationError(DUPLICATE_USERNAME)
        return username

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': ['비밀번호가 서로 다릅니다.']})
        user = User(username=attrs['username'], nickname=attrs['nickname'])
        try:
            password_validation.validate_password(attrs['password'], user)
        except ValidationError as error:
            raise serializers.ValidationError({'password': error.messages}) from error
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        return User.objects.create_user(**validated_data)


class LoginSerializer(TokenObtainPairSerializer):
    default_error_messages = {
        'no_active_account': '아이디 또는 비밀번호가 맞지 않습니다.',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password'].trim_whitespace = False


class ProfileSerializer(serializers.ModelSerializer):
    sensitive_agreed = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'nickname', 'has_license', 'smokes', 'drinks', 'sensitive_agreed')

    def get_sensitive_agreed(self, user):
        return SensitiveInfo.objects.filter(user=user).exists()

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save(update_fields=validated_data.keys())
        return instance


class SensitiveInfoSerializer(serializers.ModelSerializer):
    agree = serializers.BooleanField(write_only=True, default=False)

    class Meta:
        model = SensitiveInfo
        fields = ('agree', 'allergies', 'religion', 'agreed_at')
        read_only_fields = ('agreed_at',)

    def validate(self, attrs):
        if not attrs.pop('agree', False):
            raise serializers.ValidationError({'agree': ['동의가 필요합니다.']})
        return attrs

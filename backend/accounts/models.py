from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """품자 회원. 아이디와 비밀번호는 Django 기본 기능을 그대로 사용한다."""

    nickname = models.CharField('별명', max_length=30)
    has_license = models.BooleanField('운전면허', default=False)
    smokes = models.BooleanField('흡연', default=False)
    drinks = models.BooleanField('음주', default=False)


class SensitiveInfo(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sensitive_info'
    )
    allergies = models.CharField('알레르기', max_length=200, blank=True)
    religion = models.CharField('종교', max_length=50, blank=True)
    agreed_at = models.DateTimeField('동의 시각')

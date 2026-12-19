from django.contrib import admin
from django.test import TestCase
from django.urls import reverse

from .models import SensitiveInfo, User


class MemberAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(username='boss', nickname='관리자')
        cls.member = User.objects.create_user(username='member', nickname='바다여행')

    def test_member_cannot_enter_admin(self):
        self.client.force_login(self.member)
        index = reverse('admin:index')
        self.assertRedirects(self.client.get(index), reverse('admin:login') + '?next=' + index)

    def test_search_by_nickname(self):
        self.client.force_login(self.boss)
        self.assertContains(self.client.get(reverse('admin:index')), '회원 관리')
        response = self.client.get(reverse('admin:accounts_user_changelist'), {'q': '바다'})
        self.assertEqual(list(response.context['cl'].result_list), [self.member])

    def test_sensitive_info_is_private(self):
        self.assertFalse(admin.site.is_registered(SensitiveInfo))

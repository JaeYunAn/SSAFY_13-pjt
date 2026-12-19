from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    search_fields = (*UserAdmin.search_fields, 'nickname')
    list_display = ('username', 'nickname', 'is_staff', 'date_joined')
    fieldsets = UserAdmin.fieldsets + (
        ('품자 프로필', {'fields': ('nickname', 'has_license', 'smokes', 'drinks')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('품자 프로필', {'fields': ('nickname',)}),
    )

from django.contrib import admin

from .models import CourseComment


@admin.register(CourseComment)
class CourseCommentAdmin(admin.ModelAdmin):
    list_display = ('content', 'trip', 'user', 'created_at')
    search_fields = ('content', 'trip__title', 'user__username')
    list_filter = ('created_at',)
    readonly_fields = ('created_at',)

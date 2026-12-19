from django.contrib import admin
from django.db.models import Count

from .models import Comment, Post


class CommentInline(admin.TabularInline):
    model = Comment
    fields = readonly_fields = ('user', 'content', 'created_at')
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'user', 'created_at', 'comment_count')
    search_fields = ('title', 'content', 'user__username')
    list_filter = ('category', 'created_at')
    fields = ('title', 'category', 'user', 'content', 'rating', 'created_at', 'trip_summary')
    readonly_fields = ('created_at', 'trip_summary')
    inlines = (CommentInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user').annotate(
            comment_total=Count('comments')
        )

    @admin.display(description='댓글 수', ordering='comment_total')
    def comment_count(self, obj):
        return obj.comment_total

    @admin.display(description='연결된 여행')
    def trip_summary(self, obj):
        if obj.trip_id:
            return f'{obj.trip_id} · {obj.trip.title}'
        return None


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('content', 'post', 'user', 'created_at')
    search_fields = ('content', 'post__title', 'user__username')
    list_filter = ('created_at',)
    readonly_fields = ('created_at',)

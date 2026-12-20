from django.db.models import Count, Prefetch, Q
from rest_framework import generics, permissions

from .models import Comment, Post
from .serializers import PostDetailSerializer, PostListSerializer


class AuthorOrReadOnly(permissions.BasePermission):
    message = '작성자만 수정하거나 삭제할 수 있습니다.'

    def has_object_permission(self, request, view, obj):
        return request.method in permissions.SAFE_METHODS or obj.user_id == request.user.pk


def posts_with_counts():
    return Post.objects.select_related('user').annotate(
        like_count=Count('likes', distinct=True),
        comment_count=Count('comments', distinct=True),
    )


class PostListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PostDetailSerializer
        return PostListSerializer

    def get_queryset(self):
        posts = posts_with_counts().order_by('-created_at', '-pk')
        category = self.request.query_params.get('category')
        query = self.request.query_params.get('q', '').strip()
        if category:
            posts = posts.filter(category=category)
        if query:
            posts = posts.filter(Q(title__icontains=query) | Q(content__icontains=query))
        return posts

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, AuthorOrReadOnly]
    http_method_names = ['get', 'patch', 'delete', 'head', 'options']
    serializer_class = PostDetailSerializer
    queryset = posts_with_counts().prefetch_related(
        Prefetch('comments', queryset=Comment.objects.select_related('user').order_by('created_at', 'pk'))
    )

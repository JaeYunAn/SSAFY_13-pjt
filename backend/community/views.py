from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Comment, Post, PostLike
from .serializers import CommentSerializer, PostDetailSerializer, PostListSerializer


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


class PostLikeView(APIView):
    def post(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        _, created = PostLike.objects.get_or_create(post=post, user=request.user)
        return Response(
            {'liked': True, 'like_count': post.likes.count()},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        post = get_object_or_404(Post, pk=pk)
        post.likes.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CommentCreateView(generics.CreateAPIView):
    serializer_class = CommentSerializer

    def perform_create(self, serializer):
        post = get_object_or_404(Post, pk=self.kwargs['pk'])
        serializer.save(post=post, user=self.request.user)


class CommentDetailView(generics.UpdateAPIView, generics.DestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, AuthorOrReadOnly]
    http_method_names = ['patch', 'delete', 'options']
    queryset = Comment.objects.select_related('user')
    serializer_class = CommentSerializer

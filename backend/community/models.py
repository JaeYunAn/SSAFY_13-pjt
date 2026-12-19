from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Post(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='작성자',
                             on_delete=models.CASCADE, related_name='posts')
    trip = models.ForeignKey('trips.Trip', verbose_name='여행', null=True, blank=True,
                             on_delete=models.SET_NULL, related_name='posts')
    category = models.CharField('분류', max_length=10,
                                choices=[(name, name) for name in ('자유', '후기', '코스')])
    title = models.CharField('제목', max_length=100)
    content = models.TextField('내용')
    rating = models.PositiveSmallIntegerField(
        '별점', null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    created_at = models.DateTimeField('작성일', auto_now_add=True)

    class Meta:
        verbose_name = verbose_name_plural = '게시글'

    def __str__(self):
        return self.title


class Comment(models.Model):
    post = models.ForeignKey(Post, verbose_name='게시글', on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='작성자',
                             on_delete=models.CASCADE, related_name='comments')
    content = models.TextField('내용')
    created_at = models.DateTimeField('작성일', auto_now_add=True)

    class Meta:
        verbose_name = verbose_name_plural = '댓글'

    def __str__(self):
        return self.content[:40]


class PostLike(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='post_likes')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')

    class Meta:
        verbose_name = verbose_name_plural = '좋아요'
        constraints = [
            models.UniqueConstraint(fields=['user', 'post'], name='unique_user_post_like'),
        ]

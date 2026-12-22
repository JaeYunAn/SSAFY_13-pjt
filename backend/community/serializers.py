from django.utils import timezone
from rest_framework import serializers

from trips.models import Trip

from .models import Comment, Post


class CommentSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source='user.nickname', read_only=True)
    is_author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ('id', 'nickname', 'content', 'created_at', 'is_author')

    def get_is_author(self, obj):
        return self.context['request'].user.pk == obj.user_id


class PostListSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source='user.nickname', read_only=True)
    like_count = serializers.IntegerField(read_only=True, default=0)
    comment_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Post
        fields = (
            'id', 'category', 'title', 'nickname', 'rating', 'created_at',
            'like_count', 'comment_count',
        )


class PostDetailSerializer(PostListSerializer):
    comments = CommentSerializer(many=True, read_only=True)
    liked = serializers.SerializerMethodField()
    is_author = serializers.SerializerMethodField()
    trip = serializers.PrimaryKeyRelatedField(
        queryset=Trip.objects.none(), required=False, allow_null=True,
        error_messages={'does_not_exist': '본인의 여행을 선택해 주세요.'},
    )

    class Meta(PostListSerializer.Meta):
        fields = PostListSerializer.Meta.fields + ('content', 'trip', 'comments', 'is_author', 'liked')

    def get_liked(self, obj):
        user = self.context['request'].user
        return user.is_authenticated and obj.likes.filter(user=user).exists()

    def get_fields(self):
        fields = super().get_fields()
        user = self.context['request'].user
        if user.is_authenticated:
            fields['trip'].queryset = Trip.objects.filter(user=user)
        return fields

    def get_is_author(self, obj):
        return self.context['request'].user.pk == obj.user_id

    def validate(self, attrs):
        category = attrs.get('category', getattr(self.instance, 'category', None))
        rating = attrs.get('rating', getattr(self.instance, 'rating', None))
        if category == '후기':
            trip = attrs.get('trip', getattr(self.instance, 'trip', None))
            if not trip or trip.user_id != self.context['request'].user.pk:
                raise serializers.ValidationError({'trip': '본인의 여행을 선택해 주세요.'})
            if trip.end_date >= timezone.localdate():
                raise serializers.ValidationError({'trip': '여행이 끝난 다음 날부터 후기를 쓸 수 있습니다.'})
            if rating is None:
                raise serializers.ValidationError({'rating': '별점을 선택해 주세요.'})
        elif rating is not None:
            raise serializers.ValidationError({'rating': '별점은 후기에만 입력할 수 있습니다.'})
        # 코스 글은 공개한 코스에만 잇는다. 제목이나 내용만 고칠 때는 보지 않는다(그사이 비공개로 바꿨을 수 있음).
        if category == '코스' and {'trip', 'category'} & attrs.keys():
            trip = attrs.get('trip', getattr(self.instance, 'trip', None))
            if trip and not trip.is_public:
                raise serializers.ValidationError({'trip': '공개한 코스를 골라 주세요.'})
        return attrs

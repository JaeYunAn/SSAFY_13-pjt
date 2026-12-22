"""공개 코스 목록과 상세 조회, 내 여행으로 복제 (API 30~32), 추천과 댓글 (API 56~60)."""
from datetime import date

from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from rest_framework import generics, permissions, serializers, status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from community.models import Post

from .dates import check_start
from .models import CourseComment, CourseLike, ScheduleItem, Trip, TripStay


def public_courses():
    schedules = ScheduleItem.objects.filter(trip_id=OuterRef('pk'))
    return Trip.objects.filter(Exists(schedules), is_public=True)


def courses_with_counts():
    """공개 코스에 추천 수와 댓글 수를 붙인다."""
    return public_courses().annotate(
        like_count=Count('course_likes', distinct=True),
        comment_count=Count('course_comments', distinct=True),
    )


class CourseStaySerializer(serializers.ModelSerializer):
    """숙소를 옮기는 코스의 도시와 박 수. 숙소는 공개하지 않는다."""

    name = serializers.CharField(source='destination.name')

    class Meta:
        model = TripStay
        fields = ('destination', 'name', 'nights')


class CourseSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source='user.nickname')
    destination_name = serializers.CharField(source='destination.name', default=None)
    # 숙소를 옮기며 여러 도시를 다닌 코스면 도시마다 박 수를 보여 준다. 아니면 빈 목록이다.
    stays = CourseStaySerializer(many=True, read_only=True)
    like_count = serializers.IntegerField(read_only=True, default=0)
    comment_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Trip
        fields = (
            'id', 'title', 'nickname', 'destination', 'destination_name', 'stays',
            'start_date', 'end_date', 'like_count', 'comment_count',
        )


class PublicScheduleSerializer(serializers.ModelSerializer):
    attraction_name = serializers.CharField(source='attraction.name', default=None)
    start_time = serializers.TimeField(format='%H:%M')
    end_time = serializers.TimeField(format='%H:%M')

    class Meta:
        model = ScheduleItem
        fields = ('title', 'date', 'start_time', 'end_time', 'attraction', 'attraction_name')


class CourseCommentSerializer(serializers.ModelSerializer):
    """코스 댓글. 작성자는 닉네임만 보여 준다."""

    nickname = serializers.CharField(source='user.nickname', read_only=True)
    is_author = serializers.SerializerMethodField()

    class Meta:
        model = CourseComment
        fields = ('id', 'nickname', 'content', 'created_at', 'is_author')

    def get_is_author(self, obj):
        return self.context['request'].user.pk == obj.user_id


class CourseIntroSerializer(serializers.ModelSerializer):
    """이 코스를 소개한 커뮤니티 글("코스" 분류). 제목과 작성자 별명만 보낸다."""
    nickname = serializers.CharField(source='user.nickname', read_only=True)

    class Meta:
        model = Post
        fields = ('id', 'title', 'nickname', 'created_at')


class CourseDetailSerializer(CourseSerializer):
    schedules = PublicScheduleSerializer(many=True, read_only=True)
    comments = CourseCommentSerializer(source='course_comments', many=True, read_only=True)
    liked = serializers.SerializerMethodField()
    posts = CourseIntroSerializer(source='intro_posts', many=True, read_only=True)

    class Meta(CourseSerializer.Meta):
        fields = CourseSerializer.Meta.fields + ('schedules', 'comments', 'liked', 'posts')

    def get_liked(self, obj):
        user = self.context['request'].user
        return user.is_authenticated and obj.course_likes.filter(user=user).exists()


class CourseFilterSerializer(serializers.Serializer):
    destination = serializers.IntegerField(required=False, min_value=1, max_value=2**63 - 1)


class CourseListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CourseSerializer

    def get_queryset(self):
        courses = courses_with_counts().select_related('user', 'destination').prefetch_related(
            'stays__destination'
        )
        filters = CourseFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        city = filters.validated_data.get('destination')
        if city is not None:
            # 숙소를 옮기며 그 도시에 묵은 코스도 찾는다.
            stayed = TripStay.objects.filter(trip_id=OuterRef('pk'), destination_id=city)
            courses = courses.filter(Q(destination_id=city) | Q(Exists(stayed)))
        # 추천을 많이 받은 코스부터, 같으면 최근에 만든 코스부터 보여 준다.
        return courses.order_by('-like_count', '-id')


class CourseDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = CourseDetailSerializer
    queryset = courses_with_counts().select_related('user', 'destination').prefetch_related(
        'schedules__attraction', 'stays__destination',
        Prefetch('course_comments', queryset=CourseComment.objects.select_related('user')),
        Prefetch(
            'posts', to_attr='intro_posts',
            queryset=Post.objects.filter(category='코스').select_related('user').order_by('-created_at', '-id'),
        ),
    )


class CourseLikeView(APIView):
    """API 56·57. 추천하면 1 오르고, 취소하면 내려간다. 같은 회원이 여러 번 눌러도 한 번만 센다."""

    def post(self, request, pk):
        course = get_object_or_404(public_courses(), pk=pk)
        _, created = CourseLike.objects.get_or_create(trip=course, user=request.user)
        return Response(
            {'liked': True, 'like_count': course.course_likes.count()},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        course = get_object_or_404(public_courses(), pk=pk)
        course.course_likes.filter(user=request.user).delete()
        return Response({'liked': False, 'like_count': course.course_likes.count()})


class CourseCommentCreateView(generics.CreateAPIView):
    """API 58. 공개 중인 코스에만 댓글을 단다."""

    serializer_class = CourseCommentSerializer

    def perform_create(self, serializer):
        course = get_object_or_404(public_courses(), pk=self.kwargs['pk'])
        serializer.save(trip=course, user=self.request.user)


class CommentAuthorOnly(permissions.BasePermission):
    message = '작성자만 수정하거나 삭제할 수 있습니다.'

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.pk


class CourseCommentDetailView(generics.UpdateAPIView, generics.DestroyAPIView):
    """API 59·60. 작성자만 고치거나 지운다. 비공개로 바뀐 코스의 댓글은 찾을 수 없다."""

    permission_classes = [permissions.IsAuthenticated, CommentAuthorOnly]
    http_method_names = ['patch', 'delete', 'options']
    serializer_class = CourseCommentSerializer

    def get_queryset(self):
        return CourseComment.objects.select_related('user').filter(trip__in=public_courses())


class CourseCopySerializer(serializers.Serializer):
    start_date = serializers.DateField()


class CourseCopyView(APIView):
    @transaction.atomic
    def post(self, request, pk):
        # 목록을 본 뒤 원본이 비공개로 바뀌었을 수 있어 복제 시점에 다시 확인한다.
        source = get_object_or_404(public_courses().select_for_update(), pk=pk)
        data = CourseCopySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        start = data.validated_data['start_date']
        check_start(start)
        duration = source.end_date - source.start_date
        if start > date.max - duration:
            raise serializers.ValidationError({'start_date': '여행 종료일이 날짜 범위를 벗어납니다.'})

        # 원본의 개인 조건은 가져오지 않고 새 여행의 기본값을 사용한다.
        trip = Trip.objects.create(
            user=request.user, copied_from=source, title=source.title,
            destination_id=source.destination_id, purpose=Trip.ANY, people=1,
            start_date=start, end_date=start + duration, is_public=False,
        )
        ScheduleItem.objects.bulk_create([
            ScheduleItem(
                trip=trip, attraction_id=item.attraction_id, title=item.title,
                date=start + (item.date - source.start_date),
                start_time=item.start_time, end_time=item.end_time,
            )
            for item in source.schedules.all()
        ])
        # 숙소 구간은 도시와 박 수만 가져오고 숙소는 비워 둔다.
        TripStay.objects.bulk_create([
            TripStay(trip=trip, order=stay.order, destination_id=stay.destination_id,
                     nights=stay.nights)
            for stay in source.stays.all()
        ])
        return Response(
            {'id': trip.pk, 'copied_from': source.pk, 'is_public': trip.is_public},
            status=status.HTTP_201_CREATED,
        )

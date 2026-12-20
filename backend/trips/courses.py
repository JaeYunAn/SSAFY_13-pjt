"""공개 코스 목록과 상세 조회, 내 여행으로 복제 (API 30~32)."""
from datetime import date

from django.db import transaction
from django.db.models import Exists, OuterRef
from rest_framework import generics, serializers, status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ScheduleItem, Trip


def public_courses():
    schedules = ScheduleItem.objects.filter(trip_id=OuterRef('pk'))
    return Trip.objects.filter(Exists(schedules), is_public=True)


class CourseSerializer(serializers.ModelSerializer):
    nickname = serializers.CharField(source='user.nickname')
    destination_name = serializers.CharField(source='destination.name', default=None)

    class Meta:
        model = Trip
        fields = (
            'id', 'title', 'nickname', 'destination', 'destination_name',
            'start_date', 'end_date',
        )


class PublicScheduleSerializer(serializers.ModelSerializer):
    attraction_name = serializers.CharField(source='attraction.name', default=None)
    start_time = serializers.TimeField(format='%H:%M')
    end_time = serializers.TimeField(format='%H:%M')

    class Meta:
        model = ScheduleItem
        fields = ('title', 'date', 'start_time', 'end_time', 'attraction', 'attraction_name')


class CourseDetailSerializer(CourseSerializer):
    schedules = PublicScheduleSerializer(many=True, read_only=True)

    class Meta(CourseSerializer.Meta):
        fields = CourseSerializer.Meta.fields + ('schedules',)


class CourseFilterSerializer(serializers.Serializer):
    destination = serializers.IntegerField(required=False, min_value=1, max_value=2**63 - 1)


class CourseListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = CourseSerializer

    def get_queryset(self):
        courses = public_courses().select_related('user', 'destination')
        filters = CourseFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        return courses.filter(**filters.validated_data)


class CourseDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = CourseDetailSerializer
    queryset = public_courses().select_related('user', 'destination').prefetch_related(
        'schedules__attraction'
    )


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
        return Response(
            {'id': trip.pk, 'copied_from': source.pk, 'is_public': trip.is_public},
            status=status.HTTP_201_CREATED,
        )

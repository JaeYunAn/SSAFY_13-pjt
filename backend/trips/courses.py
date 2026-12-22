"""공개 코스 목록과 상세 조회, 내 여행으로 복제 (API 30~32)."""
from datetime import date

from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from rest_framework import generics, serializers, status
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .dates import check_start
from .models import ScheduleItem, Trip, TripStay


def public_courses():
    schedules = ScheduleItem.objects.filter(trip_id=OuterRef('pk'))
    return Trip.objects.filter(Exists(schedules), is_public=True)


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

    class Meta:
        model = Trip
        fields = (
            'id', 'title', 'nickname', 'destination', 'destination_name', 'stays',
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
        courses = public_courses().select_related('user', 'destination').prefetch_related(
            'stays__destination'
        )
        filters = CourseFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        city = filters.validated_data.get('destination')
        if city is None:
            return courses
        # 숙소를 옮기며 그 도시에 묵은 코스도 찾는다.
        stayed = TripStay.objects.filter(trip_id=OuterRef('pk'), destination_id=city)
        return courses.filter(Q(destination_id=city) | Q(Exists(stayed)))


class CourseDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = CourseDetailSerializer
    queryset = public_courses().select_related('user', 'destination').prefetch_related(
        'schedules__attraction', 'stays__destination'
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

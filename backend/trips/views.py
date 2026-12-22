import logging

from django.db import transaction
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from . import ai, lodging_reasons
from .companions import companions_for, count_sights, round_score, stay_plan
from .lodging_scoring import Distances, rank_lodgings
from .models import LodgingRecommendation, Recommendation, ScheduleItem, Trip
from .reasons import make_reasons
from .routes import route_options, walk_limit
from .schedule_ai import NoTimeLeft, make_reschedule, make_schedule, split_at
from .scoring import SAVED_COUNT, rank_destinations, transport_score
from .serializers import (
    LodgingRecommendationSerializer,
    RecommendationSerializer,
    AiScheduleRequestSerializer,
    RescheduleRequestSerializer,
    ScheduleItemSerializer,
    StayLodgingSerializer,
    StayPlanSerializer,
    StaySerializer,
    TripListSerializer,
    TripSerializer,
)
from .stays import save_stays, stay_trip, stays_of

logger = logging.getLogger(__name__)


class IsTripOwner(BasePermission):
    """내 여행만 보고 고칠 수 있다."""

    message = '내 여행이 아닙니다.'

    def has_object_permission(self, request, view, trip):
        return trip.user_id == request.user.pk


def unpublish_if_empty(trip):
    """일정을 모두 지운 여행은 코스로 보여 줄 것이 없으므로 비공개로 돌린다 (F31)."""
    if trip.is_public and not trip.schedules.exists():
        trip.is_public = False
        trip.save(update_fields=['is_public'])


class TripListView(generics.ListCreateAPIView):
    """API 17, 18. 여행 만들기와 내 여행 목록"""

    def get_queryset(self):
        return (
            Trip.objects.filter(user=self.request.user)
            .select_related('destination')
            .prefetch_related('stays__destination')
            .annotate(schedule_count=Count('schedules'))
            # 개수를 세면(GROUP BY) 모델의 기본 정렬이 빠지므로 다시 적는다.
            .order_by('-id')
        )

    def get_serializer_class(self):
        return TripSerializer if self.request.method == 'POST' else TripListSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TripDetailView(generics.RetrieveUpdateDestroyAPIView):
    """API 19~21. 여행 조회, 수정, 삭제"""

    http_method_names = ['get', 'patch', 'delete', 'head', 'options']
    permission_classes = [IsAuthenticated, IsTripOwner]
    queryset = Trip.objects.select_related('destination', 'lodging')
    serializer_class = TripSerializer

    def get_queryset(self):
        if self.request.method == 'PATCH':
            return Trip.objects.select_for_update()
        return super().get_queryset()

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)


class TripScheduleView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, IsTripOwner]
    serializer_class = ScheduleItemSerializer

    def get_trip(self, *, lock=False):
        trips = Trip.objects.select_for_update() if lock else Trip.objects.all()
        trip = get_object_or_404(trips, pk=self.kwargs['pk'])
        self.check_object_permissions(self.request, trip)
        return trip

    def get_serializer_context(self):
        return {**super().get_serializer_context(), 'trip': self.trip}


class ScheduleListView(TripScheduleView):
    """API 26, 27. 내 여행의 일정 조회와 추가"""

    def get(self, request, pk):
        self.trip = self.get_trip()
        schedules = self.trip.schedules.select_related('attraction')
        return Response(self.get_serializer(schedules, many=True).data)

    @transaction.atomic
    def post(self, request, pk):
        self.trip = self.get_trip(lock=True)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save(trip=self.trip)
        include_again(self.trip, item.attraction_id)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ScheduleDetailView(TripScheduleView):
    """API 28, 29. 내 여행의 일정 수정과 삭제"""

    def get_schedule(self, schedule_id):
        self.trip = self.get_trip(lock=True)
        return get_object_or_404(self.trip.schedules.select_related('attraction'), pk=schedule_id)

    @transaction.atomic
    def patch(self, request, pk, schedule_id):
        schedule = self.get_schedule(schedule_id)
        serializer = self.get_serializer(schedule, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        include_again(self.trip, item.attraction_id)
        return Response(serializer.data)

    @transaction.atomic
    def delete(self, request, pk, schedule_id):
        schedule = self.get_schedule(schedule_id)
        if schedule.attraction_id:
            # 회원이 뺀 곳은 AI가 다시 짤 때 넣지 않는다.
            self.trip.excluded_attractions.add(schedule.attraction_id)
        schedule.delete()
        unpublish_if_empty(self.trip)
        return Response(status=status.HTTP_204_NO_CONTENT)


def include_again(trip, *attractions):
    """회원이 직접 넣거나 꼭 가겠다고 고른 관광지는 뺀 목록에서 꺼낸다."""
    found = [pk for pk in attractions if pk]
    if found:
        trip.excluded_attractions.remove(*found)


def ai_failed(error, detail):
    """AI가 실패한 까닭은 서버 기록에 남긴다. Key가 없으면 다시 시도하라고 하지 않는다."""
    logger.warning('AI 일정을 만들지 못했습니다: %s', error)
    if isinstance(error, ai.NoKeyError):
        detail = '서버에 AI Key가 없어 AI를 쓸 수 없습니다. 일정을 직접 작성해 주세요.'
    return Response({'detail': detail}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class AiScheduleView(TripScheduleView):
    """API 24. AI 일정 작성. 고정 일정은 두고 나머지를 새로 만든다."""

    def post(self, request, pk):
        self.trip = self.get_trip()
        if self.trip.destination is None:
            return Response(
                {'destination': ['여행지를 먼저 골라 주세요.']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        options = AiScheduleRequestSerializer(data=request.data, context={'trip': self.trip})
        options.is_valid(raise_exception=True)
        keep_fixed = options.validated_data['keep_fixed']
        try:
            # AI를 기다리는 동안에는 DB를 잠그지 않는다.
            items = make_schedule(
                self.trip, options.validated_data['must_visit'], keep_fixed
            )
        except ai.AiError as error:
            return ai_failed(
                error, 'AI가 일정을 만들지 못했습니다. 다시 시도하거나 직접 작성해 주세요.'
            )
        with transaction.atomic():
            self.trip = self.get_trip(lock=True)
            old = self.trip.schedules.all()
            (old.filter(is_fixed=False) if keep_fixed else old).delete()
            for item in items:
                item.trip = self.trip
            ScheduleItem.objects.bulk_create(items)
            include_again(self.trip, *options.validated_data['must_visit'])
            unpublish_if_empty(self.trip)
        # 고정 일정까지 모두 돌려준다. 화면은 이 목록으로 바꾼다.
        schedules = self.trip.schedules.select_related('attraction')
        return Response(
            self.get_serializer(schedules, many=True).data, status=status.HTTP_201_CREATED
        )


class RescheduleView(TripScheduleView):
    """API 25. 남은 일정 재설계. 시작한 일정과 고정 일정은 두고 기준 시각 뒤만 다시 짠다.

    items 없이 부르면 바뀔 일정을 미리 보여 주기만 하고, 회원이 동의해 items를 보내면 저장한다.
    """

    def post(self, request, pk):
        self.trip = self.get_trip()
        if self.trip.destination is None:
            return Response(
                {'destination': ['여행지를 먼저 골라 주세요.']},
                status=status.HTTP_400_BAD_REQUEST,
            )
        options = RescheduleRequestSerializer(data=request.data, context={'trip': self.trip})
        options.is_valid(raise_exception=True)
        if 'items' in options.validated_data:
            return self.save(options.validated_data)

        begin, reason = options.validated_data['from'], options.validated_data['reason']
        kept, remaining = split_at(self.trip.schedules.select_related('attraction'), begin)
        if not remaining:
            return Response(
                {'detail': '다시 짤 일정이 없습니다. 기준 시각 뒤에 고정하지 않은 일정이 있어야 합니다.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            items = make_reschedule(self.trip, begin, reason, kept, remaining)
        except NoTimeLeft:
            return Response(
                {'detail': '기준 시각 뒤로 다닐 시간이 남지 않았습니다.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ai.AiError as error:
            return ai_failed(
                error, 'AI가 일정을 다시 짜지 못했습니다. 다시 시도하거나 일정을 직접 고쳐 주세요.'
            )
        schedules = sorted([*kept, *items], key=lambda item: (item.date, item.start_time))
        return Response({
            'from': begin.isoformat(timespec='minutes'),
            'reason': reason,
            # 저장할 때 그대로 돌려보낸다. 그사이 일정이 바뀌었는지 확인하는 데 쓴다.
            'removed': self.get_serializer(remaining, many=True).data,
            'schedules': self.get_serializer(schedules, many=True).data,
        })

    def save(self, data):
        with transaction.atomic():
            self.trip = self.get_trip(lock=True)
            kept, remaining = split_at(self.trip.schedules.all(), data['from'])
            if sorted(item.pk for item in remaining) != sorted(set(data['removed'])):
                return Response(
                    {'detail': '그사이 일정이 바뀌었습니다. 남은 일정을 다시 짜 주세요.'},
                    status=status.HTTP_409_CONFLICT,
                )
            new = [ScheduleItem(trip=self.trip, **item) for item in data['items']]
            if _overlaps(new, kept):
                return Response(
                    {'items': ['다른 일정과 시간이 겹칩니다.']},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ScheduleItem.objects.filter(pk__in=[item.pk for item in remaining]).delete()
            ScheduleItem.objects.bulk_create(new)
            unpublish_if_empty(self.trip)
        schedules = self.trip.schedules.select_related('attraction')
        return Response(
            self.get_serializer(schedules, many=True).data, status=status.HTTP_201_CREATED
        )


def _overlaps(new, kept):
    """새 일정끼리, 또는 그대로 두는 일정과 시간이 겹치는지"""
    for index, item in enumerate(new):
        for other in [*new[index + 1:], *kept]:
            if (
                item.date == other.date
                and item.start_time < other.end_time
                and other.start_time < item.end_time
            ):
                return True
    return False


class StayListView(TripScheduleView):
    """API 46, 47. 숙소 구간 조회와 바꾸기. 구간이 없으면 빈 목록이다(한 숙소에 묵는다)."""

    serializer_class = StaySerializer

    def get(self, request, pk):
        self.trip = self.get_trip()
        return Response(self.stays())

    def put(self, request, pk):
        with transaction.atomic():
            self.trip = self.get_trip(lock=True)
            plan = StayPlanSerializer(data=request.data, context={'trip': self.trip})
            plan.is_valid(raise_exception=True)
            save_stays(self.trip, plan.validated_data['stays'])
        return Response(self.stays())

    def stays(self):
        rows = [stay for stay in stays_of(self.trip) if stay.pk]
        return StaySerializer(rows, many=True).data


class StayDetailView(TripScheduleView):
    """API 48. 구간의 숙소 고르기"""

    serializer_class = StaySerializer

    def patch(self, request, pk, stay_id):
        self.trip = self.get_trip()
        stay = get_object_or_404(self.trip.stays.select_related('destination'), pk=stay_id)
        data = StayLodgingSerializer(stay, data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        data.save()
        found = next(row for row in stays_of(self.trip) if row.pk == stay.pk)
        return Response(StaySerializer(found).data)


class RouteView(TripScheduleView):
    """API 45. 두 곳 사이의 이동 방법. from과 to는 lodging, stay-구간 번호(그 구간의 숙소), 일정 번호다."""

    def get(self, request, pk):
        self.trip = self.get_trip()
        points = {}
        for name in ('from', 'to'):
            point = self._point(request.query_params.get(name, ''))
            if point is None:
                return Response(
                    {name: ['위치를 알 수 있는 숙소나 일정이 아닙니다.']},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            points[name] = point
        korea = self.trip.destination is not None and self.trip.destination.country_code == 'KR'
        found = route_options(
            points['from'], points['to'], self.trip.people, korea,
            walk_limit(self.trip.preferences),
        )
        return Response(found)

    def _point(self, value):
        if value == 'lodging':
            lodging = self.trip.lodging
            return (lodging.latitude, lodging.longitude) if lodging else None
        if value.startswith('stay-') and value[5:].isdecimal():
            stay = self.trip.stays.select_related('lodging').filter(pk=int(value[5:])).first()
            lodging = stay.lodging if stay else None
            return (lodging.latitude, lodging.longitude) if lodging else None
        if not value.isdecimal():
            return None
        item = self.trip.schedules.select_related('attraction').filter(pk=int(value)).first()
        if item is None or item.attraction is None:
            return None
        return (item.attraction.latitude, item.attraction.longitude)


class RecommendationView(generics.GenericAPIView):
    """API 22, 23. 여행지 추천과 결과 조회"""

    permission_classes = [IsAuthenticated, IsTripOwner]
    serializer_class = RecommendationSerializer

    def get(self, request, pk):
        trip = self.get_trip(pk)
        # 면허 정보는 프로필에서 바꿀 수 있다. 이전 교통 점수로 저장한 추천은 다시 계산한다.
        if trip.transport == '렌터카':
            score = transport_score(trip)
            details = trip.recommendations.values_list('score_detail', flat=True)
            if any(detail.get('transport') != score for detail in details):
                return Response([], status=status.HTTP_200_OK)
        return self.respond(trip, status.HTTP_200_OK)

    def post(self, request, pk):
        trip = self.get_trip(pk)
        ranked = rank_destinations(trip, limit=None)
        results = ranked[:SAVED_COUNT]
        # AI가 답하는 동안 DB를 붙잡지 않도록 저장하기 전에 부른다.
        reasons = make_reasons(trip, results)
        sights = count_sights()
        rows = []
        for rank, result in enumerate(results, 1):
            city, score = result['destination'], _round(result['total'])
            companions = companions_for(trip, city, ranked, sights)
            plan, plan_score = stay_plan(trip, city, score, companions)
            rows.append(Recommendation(
                trip=trip, destination=city, rank=rank, score=score,
                score_detail=_round_all(result['detail']), ai_reason=reasons[city.pk],
                companions=companions, stay_plan=plan, plan_score=plan_score,
            ))
        with transaction.atomic():
            trip.recommendations.all().delete()
            Recommendation.objects.bulk_create(rows)
        return self.respond(
            trip, status.HTTP_201_CREATED if results else status.HTTP_200_OK
        )

    def get_trip(self, pk):
        trip = get_object_or_404(
            Trip.objects.select_related('user', 'destination'), pk=pk
        )
        self.check_object_permissions(self.request, trip)
        return trip

    def respond(self, trip, status_code):
        rows = trip.recommendations.select_related('destination')
        return Response(self.get_serializer(rows, many=True).data, status=status_code)


class LodgingRecommendationView(RecommendationView):
    """API 43, 44. 숙소 추천과 결과 조회. 숙소를 옮기는 여행은 ?stay=구간 번호로 구간마다 추천한다."""

    serializer_class = LodgingRecommendationSerializer

    def get(self, request, pk):
        trip = self.get_trip(pk)
        return self.respond(trip, self.get_stay(trip), status.HTTP_200_OK)

    def post(self, request, pk):
        trip = self.get_trip(pk)
        if not trip.destination:
            return Response(
                {'detail': '여행지를 먼저 골라 주세요.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        stay = self.get_stay(trip)
        target = stay_trip(trip, stay) if stay else trip
        results = rank_lodgings(target)
        reasons = lodging_reasons.make_reasons(target, results)
        with transaction.atomic():
            trip.lodging_recommendations.filter(stay=stay).delete()
            LodgingRecommendation.objects.bulk_create(
                LodgingRecommendation(
                    trip=trip,
                    stay=stay,
                    lodging=result['lodging'],
                    rank=rank,
                    score=_round(result['total']),
                    score_detail=_round_all(result['detail']),
                    ai_reason=reasons[result['lodging'].pk],
                )
                for rank, result in enumerate(results, 1)
            )
        return self.respond(
            trip, stay, status.HTTP_201_CREATED if results else status.HTTP_200_OK
        )

    def get_stay(self, trip):
        """?stay=로 고른 구간(check_in, check_out이 붙은 것). 없으면 None(여행 전체)"""
        value = self.request.query_params.get('stay')
        if value is None:
            return None
        found = next(
            (stay for stay in stays_of(trip) if stay.pk and str(stay.pk) == value), None
        )
        if found is None:
            raise Http404
        return found

    def respond(self, trip, stay, status_code):
        rows = []
        target = stay_trip(trip, stay) if stay else trip
        if trip.destination:
            rows = trip.lodging_recommendations.filter(stay=stay).select_related('lodging')
        context = {
            **self.get_serializer_context(),
            'trip': target,
            'distances': Distances(target) if trip.destination else None,
        }
        serializer = self.serializer_class(rows, many=True, context=context)
        return Response(serializer.data, status=status_code)


_round = round_score


def _round_all(detail):
    return {
        name: None if score is None else _round(score)
        for name, score in detail.items()
    }

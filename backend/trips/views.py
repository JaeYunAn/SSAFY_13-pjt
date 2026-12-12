from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from . import lodging_reasons
from .lodging_scoring import Distances, rank_lodgings
from .models import LodgingRecommendation, Recommendation, Trip
from .reasons import make_reasons
from .scoring import rank_destinations
from .serializers import (
    LodgingRecommendationSerializer,
    RecommendationSerializer,
    ScheduleItemSerializer,
    TripListSerializer,
    TripSerializer,
)


class IsTripOwner(BasePermission):
    """내 여행만 보고 고칠 수 있다."""

    message = '내 여행이 아닙니다.'

    def has_object_permission(self, request, view, trip):
        return trip.user_id == request.user.pk


class TripListView(generics.ListCreateAPIView):
    """API 17, 18. 여행 만들기와 내 여행 목록"""

    def get_queryset(self):
        return Trip.objects.filter(user=self.request.user).select_related('destination')

    def get_serializer_class(self):
        return TripSerializer if self.request.method == 'POST' else TripListSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TripDetailView(generics.RetrieveUpdateDestroyAPIView):
    """API 19~21. 여행 조회, 수정, 삭제"""

    http_method_names = ['get', 'patch', 'delete', 'head', 'options']
    permission_classes = [IsAuthenticated, IsTripOwner]
    queryset = Trip.objects.select_related('destination')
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
        serializer.save(trip=self.trip)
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
        serializer.save()
        return Response(serializer.data)

    @transaction.atomic
    def delete(self, request, pk, schedule_id):
        self.get_schedule(schedule_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RecommendationView(generics.GenericAPIView):
    """API 22, 23. 여행지 추천과 결과 조회"""

    permission_classes = [IsAuthenticated, IsTripOwner]
    serializer_class = RecommendationSerializer

    def get(self, request, pk):
        return self.respond(self.get_trip(pk), status.HTTP_200_OK)

    def post(self, request, pk):
        trip = self.get_trip(pk)
        results = rank_destinations(trip)
        # AI가 답하는 동안 DB를 붙잡지 않도록 저장하기 전에 부른다.
        reasons = make_reasons(trip, results)
        with transaction.atomic():
            trip.recommendations.all().delete()
            Recommendation.objects.bulk_create(
                Recommendation(
                    trip=trip,
                    destination=result['destination'],
                    rank=rank,
                    score=_round(result['total']),
                    score_detail=_round_all(result['detail']),
                    ai_reason=reasons[result['destination'].pk],
                )
                for rank, result in enumerate(results, 1)
            )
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
    """API 43, 44. 숙소 추천과 결과 조회"""

    serializer_class = LodgingRecommendationSerializer

    def post(self, request, pk):
        trip = self.get_trip(pk)
        if not trip.destination:
            return Response(
                {'detail': '여행지를 먼저 골라 주세요.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        results = rank_lodgings(trip)
        reasons = lodging_reasons.make_reasons(trip, results)
        with transaction.atomic():
            trip.lodging_recommendations.all().delete()
            LodgingRecommendation.objects.bulk_create(
                LodgingRecommendation(
                    trip=trip,
                    lodging=result['lodging'],
                    rank=rank,
                    score=_round(result['total']),
                    score_detail=_round_all(result['detail']),
                    ai_reason=reasons[result['lodging'].pk],
                )
                for rank, result in enumerate(results, 1)
            )
        return self.respond(
            trip, status.HTTP_201_CREATED if results else status.HTTP_200_OK
        )

    def respond(self, trip, status_code):
        rows = []
        if trip.destination:
            rows = trip.lodging_recommendations.select_related('lodging')
        context = {
            **self.get_serializer_context(),
            'trip': trip,
            'distances': Distances(trip) if trip.destination else None,
        }
        serializer = self.serializer_class(rows, many=True, context=context)
        return Response(serializer.data, status=status_code)


def _round(score):
    """반올림. 파이썬의 round()는 2.5를 2로 만들어서 쓰지 않는다."""
    return int(score + 0.5)


def _round_all(detail):
    return {
        name: None if score is None else _round(score)
        for name, score in detail.items()
    }

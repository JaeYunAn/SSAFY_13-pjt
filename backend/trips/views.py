from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from .models import Recommendation, Trip
from .reasons import make_reasons
from .scoring import rank_destinations
from .serializers import (
    RecommendationSerializer,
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
                    score_detail={
                        name: None if score is None else _round(score)
                        for name, score in result['detail'].items()
                    },
                    ai_reason=reasons[result['destination'].pk],
                )
                for rank, result in enumerate(results, 1)
            )
        return self.respond(
            trip, status.HTTP_201_CREATED if results else status.HTTP_200_OK
        )

    def get_trip(self, pk):
        trip = get_object_or_404(Trip.objects.select_related('user'), pk=pk)
        self.check_object_permissions(self.request, trip)
        return trip

    def respond(self, trip, status_code):
        rows = trip.recommendations.select_related('destination')
        return Response(self.get_serializer(rows, many=True).data, status=status_code)


def _round(score):
    """반올림. 파이썬의 round()는 2.5를 2로 만들어서 쓰지 않는다."""
    return int(score + 0.5)

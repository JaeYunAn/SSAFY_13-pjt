from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Attraction, AttractionLike, Destination
from .serializers import (
    AttractionDetailSerializer,
    AttractionListSerializer,
    DestinationDetailSerializer,
    DestinationListSerializer,
)


def filter_region(queryset, region):
    if region == 'domestic':
        return queryset.filter(destination__country_code__iexact='KR')
    if region == 'overseas':
        return queryset.exclude(destination__country_code__iexact='KR')
    if region:
        raise ValidationError({'region': ['domestic 또는 overseas를 선택해 주세요.']})
    return queryset


class DestinationListView(generics.ListAPIView):
    """API 10. 여행지 목록"""

    permission_classes = [AllowAny]
    serializer_class = DestinationListSerializer

    def get_queryset(self):
        params = self.request.query_params
        queryset = Destination.objects.all()
        if country := params.get('country', '').strip():
            queryset = queryset.filter(country_code__iexact=country)
        if q := params.get('q', '').strip():
            queryset = queryset.filter(name__icontains=q)
        if params.get('order') == 'popular':
            queryset = queryset.annotate(
                interests=Count('attractions__likes')
            ).filter(interests__gt=0).order_by('-interests', 'name', 'pk')
        return queryset


class DestinationDetailView(generics.RetrieveAPIView):
    """API 11. 여행지 상세"""

    permission_classes = [AllowAny]
    queryset = Destination.objects.all()
    serializer_class = DestinationDetailSerializer


class AttractionListView(generics.ListAPIView):
    """API 12. 관광지 목록과 검색"""

    permission_classes = [AllowAny]
    serializer_class = AttractionListSerializer

    def get_queryset(self):
        params = self.request.query_params
        queryset = filter_region(
            Attraction.objects.select_related('destination'), params.get('region', '').strip(),
        )
        if country := params.get('country', '').strip():
            queryset = queryset.filter(destination__country_code__iexact=country)
        if destination := params.get('destination', '').strip():
            # 너무 긴 숫자는 DB가 처리하지 못한다.
            if not destination.isdecimal() or len(destination) > 18:
                raise ValidationError({'destination': ['여행지 번호를 숫자로 보내 주세요.']})
            queryset = queryset.filter(destination_id=int(destination))
        if category := params.get('category', '').strip():
            queryset = queryset.filter(category=category)
        if q := params.get('q', '').strip():
            queryset = queryset.filter(name__icontains=q)
        return queryset


class AttractionDetailView(generics.RetrieveAPIView):
    """API 13. 관광지 상세"""

    permission_classes = [AllowAny]
    queryset = Attraction.objects.select_related('destination')
    serializer_class = AttractionDetailSerializer


class AttractionLikeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        attraction = get_object_or_404(Attraction, pk=pk)
        _, created = AttractionLike.objects.get_or_create(user=request.user, attraction=attraction)
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response({'attraction': pk, 'liked': True}, status=response_status)

    def delete(self, request, pk):
        attraction = get_object_or_404(Attraction, pk=pk)
        AttractionLike.objects.filter(user=request.user, attraction=attraction).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MyAttractionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AttractionListSerializer

    def get_queryset(self):
        queryset = (
            Attraction.objects.select_related('destination')
            .filter(likes__user=self.request.user)
            .order_by('-likes__id')
        )
        return filter_region(queryset, self.request.query_params.get('region', '').strip())

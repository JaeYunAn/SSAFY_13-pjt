from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny

from .models import Attraction, Destination
from .serializers import (
    AttractionDetailSerializer,
    AttractionListSerializer,
    DestinationDetailSerializer,
    DestinationListSerializer,
)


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
        queryset = Attraction.objects.select_related('destination')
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

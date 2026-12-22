import math

from django.db.models import Count, F
from rest_framework import serializers

from community.models import Post

from .models import Attraction, Destination
from .nearby import NEARBY_KM, nearby_destinations, stay_km


class DestinationListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = ['id', 'name', 'country_code', 'image_url']


class DestinationDetailSerializer(serializers.ModelSerializer):
    nearby = serializers.SerializerMethodField()
    country_cities = serializers.SerializerMethodField()

    class Meta:
        model = Destination
        fields = [
            'id', 'name', 'country_code', 'latitude', 'longitude', 'image_url',
            'alert_level', 'daily_cost', 'best_months', 'tags',
            'water', 'toilet', 'internet', 'nearby', 'country_cities',
        ]

    def get_nearby(self, destination):
        """근교 여행지(같은 나라나 묶인 지역, 100km 안). sights는 맛집을 뺀 관광지 수"""
        return self._cities(destination, NEARBY_KM)

    def get_country_cities(self, destination):
        """같은 나라(묶인 지역이면 그 지역)의 다른 여행지(숙소를 옮겨 묵을 도시를 고를 때 쓴다). 가까운 순.

        ?nights=가 있으면 다른 나라 도시는 그 박 수의 거리 한도 안만 보여 준다.
        """
        nights = self._nights()
        return self._cities(destination, math.inf, stay_km(nights, abroad=True) if nights else None)

    def _nights(self):
        request = self.context.get('request')
        value = request.query_params.get('nights', '') if request else ''
        return int(value) if value.isdigit() and int(value) > 0 else None

    def _cities(self, destination, km, abroad_km=None):
        found = nearby_destinations(destination, km, abroad_km)
        sights = dict(
            Attraction.objects.filter(destination__in=[other for _, other in found])
            .exclude(category='맛집').order_by().values_list('destination_id')
            .annotate(Count('id'))
        )
        return [
            {'id': other.pk, 'name': other.name, 'country_code': other.country_code,
             'distance_km': round(far), 'sights': sights.get(other.pk, 0)}
            for far, other in found
        ]


class AttractionListSerializer(serializers.ModelSerializer):
    destination_name = serializers.CharField(source='destination.name', read_only=True)

    class Meta:
        model = Attraction
        fields = [
            'id', 'name', 'category', 'destination', 'destination_name',
            'address', 'image_url', 'source', 'source_id',
        ]


class AttractionDetailSerializer(serializers.ModelSerializer):
    destination_name = serializers.CharField(source='destination.name', read_only=True)
    country_code = serializers.CharField(
        source='destination.country_code', read_only=True
    )
    liked = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()

    class Meta:
        model = Attraction
        fields = [
            'id', 'name', 'category', 'destination', 'destination_name',
            'country_code', 'address', 'latitude', 'longitude', 'open_hours',
            'image_url', 'liked', 'source', 'source_id', 'reviews',
        ]

    def get_reviews(self, attraction):
        # 같은 장소를 여러 번 방문했어도 후기 한 건만 보여 준다.
        reviews = Post.objects.filter(
            category='후기', trip__schedules__attraction=attraction, user_id=F('trip__user_id'),
        ).order_by('-created_at', '-pk').values(
            'id', 'title', 'rating', 'created_at', nickname=F('user__nickname'),
        ).distinct()
        return list(reviews)

    def get_liked(self, attraction):
        user = self.context['request'].user
        return user.is_authenticated and attraction.likes.filter(user=user).exists()

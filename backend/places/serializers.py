from django.db.models import F
from rest_framework import serializers

from community.models import Post

from .models import Attraction, Destination
from .nearby import nearby_destinations


class DestinationListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = ['id', 'name', 'country_code', 'image_url']


class DestinationDetailSerializer(serializers.ModelSerializer):
    nearby = serializers.SerializerMethodField()

    class Meta:
        model = Destination
        fields = [
            'id', 'name', 'country_code', 'latitude', 'longitude', 'image_url',
            'alert_level', 'daily_cost', 'best_months', 'tags',
            'water', 'toilet', 'internet', 'nearby',
        ]

    def get_nearby(self, destination):
        """근교 여행지(같은 나라, 100km 안). sights는 맛집을 뺀 관광지 수"""
        return [
            {
                'id': other.pk,
                'name': other.name,
                'distance_km': round(km),
                'sights': other.attractions.exclude(category='맛집').count(),
            }
            for km, other in nearby_destinations(destination)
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

from rest_framework import serializers

from .models import Attraction, Destination


class DestinationListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = ['id', 'name', 'country_code', 'image_url']


class DestinationDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Destination
        fields = [
            'id', 'name', 'country_code', 'latitude', 'longitude', 'image_url',
            'alert_level', 'daily_cost', 'best_months', 'tags',
            'water', 'toilet', 'internet',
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

    class Meta:
        model = Attraction
        fields = [
            'id', 'name', 'category', 'destination', 'destination_name',
            'country_code', 'address', 'latitude', 'longitude', 'open_hours',
            'image_url', 'liked', 'source', 'source_id',
        ]

    def get_liked(self, attraction):
        user = self.context['request'].user
        return user.is_authenticated and attraction.likes.filter(user=user).exists()

import re
from datetime import datetime, time

from django.db import models, transaction
from django.utils import timezone
from rest_framework import serializers

from places.models import Attraction, Destination, Lodging
from places.collectors.common import distance_km
from places.nearby import region_codes, schedule_destination_ids, stay_km

from .dates import check_start
from .lodging_scoring import room_count, total_price
from .models import LodgingRecommendation, Recommendation, ScheduleItem, Trip, TripStay
from .preferences import PreferencesSerializer, StrictIntegerField
from .schedule_ai import REASONS
from .scoring import expected_cost
from .stays import (
    cities, fit_stays, own_lodging, save_stays, stays_of, trip_destination_ids,
)

# 일정에는 여행지(숙소를 옮기면 구간의 도시들)와 근교(같은 나라, 100km 안) 도시의 관광지를 넣을 수 있다.
PLACE_OUTSIDE = '이 여행지나 근교 도시의 관광지를 골라 주세요.'

# 이 조건이 바뀌면 저장해 둔 추천 결과가 맞지 않게 된다.
SCORE_FIELDS = (
    'purpose', 'start_date', 'end_date', 'people', 'budget', 'transport',
    'need_water', 'need_toilet', 'need_internet',
)
# 이 조건이나 가고 싶은 관광지가 바뀌면 숙소 추천 결과가 맞지 않게 된다.
LODGING_SCORE_FIELDS = ('destination', 'people', 'preferences')


class TripListSerializer(serializers.ModelSerializer):
    destination_name = serializers.CharField(
        source='destination.name', default=None, read_only=True
    )
    # 일정이 있어야 코스로 공개할 수 있으므로 목록에서 알려 준다.
    schedule_count = serializers.IntegerField(read_only=True)
    # 묵는 도시. 숙소를 옮기지 않으면 여행지 하나다.
    cities = serializers.SerializerMethodField()

    class Meta:
        model = Trip
        fields = [
            'id', 'title', 'destination', 'destination_name', 'cities',
            'start_date', 'end_date', 'people', 'is_public', 'schedule_count',
        ]

    def get_cities(self, trip):
        return [city.name for city in cities(stays_of(trip))]


class ScheduleItemSerializer(serializers.ModelSerializer):
    start_time = serializers.TimeField(format='%H:%M')
    end_time = serializers.TimeField(format='%H:%M')
    cost = StrictIntegerField(min_value=0, max_value=2_147_483_647, required=False)
    attraction_name = serializers.CharField(source='attraction.name', default=None, read_only=True)
    address = serializers.CharField(source='attraction.address', default='', read_only=True)
    open_hours = serializers.CharField(source='attraction.open_hours', default='', read_only=True)
    # 지도에 표시할 위치와 분류. 관광지가 없는 일정(식사 등)은 null이다.
    category = serializers.CharField(source='attraction.category', default=None, read_only=True)
    latitude = serializers.FloatField(source='attraction.latitude', default=None, read_only=True)
    longitude = serializers.FloatField(source='attraction.longitude', default=None, read_only=True)
    warnings = serializers.SerializerMethodField()

    class Meta:
        model = ScheduleItem
        fields = [
            'id', 'attraction', 'attraction_name', 'title', 'date', 'start_time', 'end_time',
            'cost', 'is_fixed', 'open_hours', 'category', 'latitude', 'longitude', 'address', 'warnings',
        ]
        extra_kwargs = {'title': {'required': False}}

    def validate(self, attrs):
        trip = self.context['trip']
        date = attrs.get('date', getattr(self.instance, 'date', None))
        start = attrs.get('start_time', getattr(self.instance, 'start_time', None))
        end = attrs.get('end_time', getattr(self.instance, 'end_time', None))
        attraction = attrs.get('attraction', getattr(self.instance, 'attraction', None))

        if not trip.start_date <= date <= trip.end_date:
            raise serializers.ValidationError({'date': '여행 기간 안의 날짜를 골라 주세요.'})
        if start >= end:
            raise serializers.ValidationError({'end_time': '종료 시각은 시작 시각보다 늦어야 합니다.'})
        if attraction and attraction.destination_id not in trip_destination_ids(trip):
            raise serializers.ValidationError({'attraction': PLACE_OUTSIDE})

        overlaps = trip.schedules.filter(date=date, start_time__lt=end, end_time__gt=start)
        if self.instance:
            overlaps = overlaps.exclude(pk=self.instance.pk)
        if overlaps.exists():
            raise serializers.ValidationError({'start_time': '다른 일정과 시간이 겹칩니다.'})

        if attraction and 'title' not in attrs and (self.instance is None or 'attraction' in attrs):
            attrs['title'] = attraction.name[:100]
        if not attrs.get('title', getattr(self.instance, 'title', '')):
            raise serializers.ValidationError({'title': '일정 이름을 입력해 주세요.'})
        return attrs

    def get_warnings(self, item):
        if not item.attraction_id:
            return []
        hours = item.attraction.open_hours.strip()
        warnings = []
        lines = hours.splitlines()
        weekday = '월화수목금토일'[item.date.weekday()]
        if any(re.fullmatch(rf'쉬는 날:\s*(?:매주\s*)?{weekday}요일', line) for line in lines):
            warnings.append('정기 휴무 요일입니다. 방문 전 예외 운영을 확인해 주세요.')
        if lines and len(lines) <= 2 and (len(lines) == 1 or lines[1] == '쉬는 날: 연중무휴'):
            clock = r'([01]\d|2[0-3]):([0-5]\d)'
            match = re.fullmatch(rf'{clock}\s*[~–-]\s*{clock}', lines[0])
            if match:
                first_hour, first_minute, last_hour, last_minute = map(int, match.groups())
                opening = time(first_hour, first_minute)
                closing = time(last_hour, last_minute)
                if opening < closing and (item.start_time < opening or item.end_time > closing):
                    warnings.append('등록된 영업시간을 벗어납니다.')
        return warnings or ['방문 전 영업시간과 쉬는 날을 확인해 주세요.']


class AiScheduleRequestSerializer(serializers.Serializer):
    """API 24 요청. 꼭 갈 관광지는 이 여행지의 관광지여야 한다."""

    must_visit = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, default=list,
        max_length=30,
    )
    keep_fixed = serializers.BooleanField(required=False, default=True)

    def validate_must_visit(self, value):
        trip = self.context['trip']
        found = set(
            Attraction.objects.filter(pk__in=value, destination__in=cities(stays_of(trip)))
            .values_list('pk', flat=True)
        )
        if found != set(value):
            raise serializers.ValidationError('이 여행지에 속한 관광지를 골라 주세요.')
        return list(dict.fromkeys(value))


class RescheduleItemSerializer(serializers.Serializer):
    """API 25로 저장할 새 일정 하나. 미리 보기에서 받은 값을 그대로 보낸다."""

    date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    title = serializers.CharField(max_length=100)
    attraction = serializers.PrimaryKeyRelatedField(
        queryset=Attraction.objects.all(), allow_null=True, required=False, default=None
    )


class RescheduleRequestSerializer(serializers.Serializer):
    """API 25 요청. from은 여행지의 현지 시각이다.

    items가 없으면 AI가 다시 짠 일정을 미리 보여 주고, 미리 본 items와 removed를 보내면 저장한다.
    """

    reason = serializers.ChoiceField(choices=list(REASONS))
    items = RescheduleItemSerializer(many=True, required=False, max_length=60)
    removed = serializers.ListField(
        child=serializers.IntegerField(min_value=1), required=False, default=list
    )

    def get_fields(self):
        # from은 파이썬 예약어라 클래스 속성으로 적을 수 없다.
        return {'from': serializers.DateTimeField(), **super().get_fields()}

    def validate(self, attrs):
        trip = self.context['trip']
        begin = attrs['from']
        if timezone.is_aware(begin):
            begin = timezone.localtime(begin)
        begin = begin.replace(tzinfo=None, second=0, microsecond=0)
        if not trip.start_date <= begin.date() <= trip.end_date:
            raise serializers.ValidationError({'from': ['여행 기간 안의 시각을 넣어 주세요.']})
        attrs['from'] = begin

        allowed = trip_destination_ids(trip)
        for item in attrs.get('items', []):
            if not trip.start_date <= item['date'] <= trip.end_date:
                raise serializers.ValidationError({'items': ['여행 기간 안의 날짜만 넣을 수 있습니다.']})
            if datetime.combine(item['date'], item['start_time']) < begin:
                raise serializers.ValidationError({'items': ['기준 시각 뒤의 일정만 넣을 수 있습니다.']})
            if item['start_time'] >= item['end_time']:
                raise serializers.ValidationError({'items': ['종료 시각은 시작 시각보다 늦어야 합니다.']})
            place = item['attraction']
            if place and place.destination_id not in allowed:
                raise serializers.ValidationError({'items': [PLACE_OUTSIDE]})
        return attrs


class StayInputSerializer(serializers.Serializer):
    destination = serializers.PrimaryKeyRelatedField(queryset=Destination.objects.all())
    nights = StrictIntegerField(min_value=1, max_value=365)
    lodging = serializers.PrimaryKeyRelatedField(
        queryset=Lodging.objects.all(), allow_null=True, required=False
    )


def check_stays(main, nights, value):
    """숙소 구간(도시와 박 수)을 확인한다. API 47과 설문의 여러 도시(API 17·20의 stay_plan)가 함께 쓴다.

    main은 대표 여행지, nights는 여행의 박 수다. 빈 목록은 한 숙소에 묵는다는 뜻이다.
    """
    if not value:
        return
    if main is None:
        raise serializers.ValidationError('여행지를 먼저 골라 주세요.')
    if len(value) < 2:
        raise serializers.ValidationError(
            '숙소를 옮기려면 구간을 두 개 이상 넣어 주세요. 한 숙소에만 묵으려면 빈 목록을 보내 주세요.'
        )
    if nights < 2:
        raise serializers.ValidationError('여러 도시에 묵으려면 2박 이상인 여행이어야 합니다.')
    if sum(stay['nights'] for stay in value) != nights:
        raise serializers.ValidationError(f'구간의 박 수를 더하면 {nights}박이 되어야 합니다.')
    for stay in value:
        city = stay['destination']
        if city.country_code != main.country_code:
            _check_abroad(main, city, nights)
        lodging = stay.get('lodging')
        if lodging and lodging.destination_id != city.pk:
            raise serializers.ValidationError(f'{city.name}에 있는 숙소를 골라 주세요.')
    if all(stay['destination'] != main for stay in value):
        raise serializers.ValidationError(f'대표 여행지인 {main.name}을(를) 한 구간에 넣어 주세요.')


def _check_abroad(main, city, nights):
    """다른 나라 도시는 묶인 지역(유럽, 홍콩·마카오)이고, 여행 길이에 맞는 거리 안이어야 한다."""
    if city.country_code not in region_codes(main.country_code):
        raise serializers.ValidationError(
            f'{main.name}와(과) 같은 나라의 여행지만 고를 수 있습니다. '
            '유럽 나라끼리, 홍콩과 마카오는 함께 고를 수 있습니다.'
        )
    limit = stay_km(nights, abroad=True)
    far = distance_km(main.latitude, main.longitude, city.latitude, city.longitude)
    if far > limit:
        raise serializers.ValidationError(
            f'{city.name}은(는) {main.name}에서 {round(far):,}km 떨어져 있어 {nights}박 여행에는 '
            f'너무 멉니다. 다른 나라 도시는 {limit:,}km 안에서 골라 주세요.'
        )


class TripSerializer(serializers.ModelSerializer):
    """여행 조건. 설문 답변이 들어 있으므로 본인에게만 보여 준다."""

    serializer_field_mapping = {
        **serializers.ModelSerializer.serializer_field_mapping,
        models.PositiveIntegerField: StrictIntegerField,
        models.PositiveSmallIntegerField: StrictIntegerField,
    }

    destination_name = serializers.CharField(
        source='destination.name', default=None, read_only=True
    )
    lodging_name = serializers.CharField(
        source='lodging.name', default=None, read_only=True
    )
    # 일정 지도에 쓴다. 본인 여행에서만 보여 준다.
    lodging_location = serializers.SerializerMethodField()
    lodging_address = serializers.CharField(source='lodging.address', default='', read_only=True)
    country_code = serializers.CharField(
        source='destination.country_code', default=None, read_only=True
    )
    wanted_attractions = serializers.PrimaryKeyRelatedField(
        many=True, required=False,
        queryset=Attraction.objects.select_related('destination'),
    )
    preferences = PreferencesSerializer(required=False, write_only=True)
    # 숙소 구간(API 46). 숙소를 옮기지 않으면 빈 목록이다.
    stays = serializers.SerializerMethodField()
    # 설문에서 고른 여러 도시와 박 수. 저장하면 숙소 구간이 된다(API 47과 같은 규칙). 빈 목록이면 구간을 지운다.
    # 도시 수는 따로 막지 않는다. 구간마다 1박 이상이라 여행의 박 수만큼까지 나눌 수 있다.
    stay_plan = StayInputSerializer(many=True, write_only=True, required=False, allow_empty=True)

    class Meta:
        model = Trip
        fields = [
            'id', 'title', 'purpose', 'start_date', 'end_date', 'people', 'budget',
            'transport', 'destination', 'destination_name', 'country_code',
            'lodging', 'lodging_name', 'lodging_location', 'lodging_address', 'stays',
            'stay_plan', 'wanted_attractions', 'excluded_attractions', 'need_water', 'need_toilet',
            'need_internet', 'is_public',
            'preferences', 'copied_from',
        ]
        read_only_fields = ['copied_from']
        # 여행 이름은 회원이 내 여행에서 자유롭게 바꿀 수 있다. 앞뒤 공백은 지운다.
        extra_kwargs = {'title': {'required': False, 'error_messages': {
            'blank': '여행 이름을 입력해 주세요.',
            'null': '여행 이름을 입력해 주세요.',
            'max_length': '여행 이름은 100자까지 쓸 수 있습니다.',
        }}}

    def get_lodging_location(self, trip):
        lodging = trip.lodging
        return {'lat': lodging.latitude, 'lng': lodging.longitude} if lodging else None

    def get_stays(self, trip):
        return StaySerializer([stay for stay in stays_of(trip) if stay.pk], many=True).data

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # 답하지 않은 문항은 키가 없어야 하므로 저장한 그대로 보여 준다.
        data['preferences'] = instance.preferences
        return data

    def validate(self, attrs):
        self._check_dates(attrs)
        self._check_start(attrs)
        self._check_existing_schedules(attrs)
        self._check_public(attrs)
        self._check_extra_purposes(attrs)
        if {'destination', 'wanted_attractions', 'stay_plan'} & set(attrs):
            self._check_city(attrs)
        if attrs.get('lodging'):
            self._check_lodging(attrs)
        if attrs.get('stay_plan'):
            self._check_stay_plan(attrs)
        return attrs

    def _check_stay_plan(self, attrs):
        nights = (self._value(attrs, 'end_date') - self._value(attrs, 'start_date')).days
        try:
            check_stays(self._value(attrs, 'destination'), nights, attrs['stay_plan'])
        except serializers.ValidationError as error:
            raise serializers.ValidationError({'stay_plan': error.detail}) from error

    def _value(self, attrs, name):
        """보낸 값. 보내지 않았으면 저장된 값"""
        return attrs.get(name, getattr(self.instance, name, None))

    def _check_dates(self, attrs):
        if self._value(attrs, 'end_date') < self._value(attrs, 'start_date'):
            raise serializers.ValidationError(
                {'end_date': ['종료일은 시작일보다 빠를 수 없습니다.']}
            )

    def _check_start(self, attrs):
        # 출발일을 새로 고를 때만 본다. 이미 떠난(또는 다녀온) 여행도 다른 조건은 고칠 수 있다.
        start = attrs.get('start_date')
        if start and (self.instance is None or start != self.instance.start_date):
            check_start(start)

    def _check_existing_schedules(self, attrs):
        if not self.instance:
            return
        schedules = self.instance.schedules
        start = self._value(attrs, 'start_date')
        end = self._value(attrs, 'end_date')
        if {'start_date', 'end_date'} & attrs.keys() and schedules.exclude(date__range=(start, end)).exists():
            raise serializers.ValidationError({'start_date': '저장된 일정이 새 여행 기간을 벗어납니다.'})
        # 여행지가 그대로면 보지 않는다. 숙소를 옮기는 여행에는 다른 구간의 관광지도 있다.
        if 'destination' in attrs and attrs['destination'] != self.instance.destination:
            with_attraction = schedules.filter(attraction__isnull=False)
            allowed = schedule_destination_ids(attrs['destination'])
            if with_attraction.exclude(attraction__destination__in=allowed).exists():
                raise serializers.ValidationError({'destination': '저장된 일정에 다른 여행지의 관광지가 있습니다.'})

    def _check_public(self, attrs):
        """일정을 작성한 여행만 코스로 공개할 수 있다 (F31, 순서도 8-2)."""
        if attrs.get('is_public') and not (self.instance and self.instance.schedules.exists()):
            raise serializers.ValidationError(
                {'is_public': ['일정을 작성한 여행만 공개할 수 있습니다.']}
            )

    def _check_extra_purposes(self, attrs):
        preferences = self._value(attrs, 'preferences') or {}
        if self._value(attrs, 'purpose') in preferences.get('extra_purposes', []):
            raise serializers.ValidationError({
                'preferences': {
                    'extra_purposes': ['대표 목적은 추가 목적으로 고를 수 없습니다.']
                }
            })

    def _check_city(self, attrs):
        """고른 여행지와 관광지의 도시가 같은지 확인한다."""
        destination = self._value(attrs, 'destination')
        if 'wanted_attractions' in attrs:
            attractions = attrs['wanted_attractions']
        elif self.instance:
            attractions = list(
                self.instance.wanted_attractions.select_related('destination')
            )
        else:
            attractions = []
        cities = {attraction.destination for attraction in attractions}
        if destination:
            allowed = {destination}
            if 'stay_plan' in attrs:
                # 설문에서 고른 여러 도시. 빈 목록이면 대표 여행지 한 곳이다.
                allowed |= {stay['destination'] for stay in attrs['stay_plan']}
            elif self.instance and destination == self.instance.destination:
                # 숙소를 옮기는 여행은 묵는 도시의 관광지도 넣을 수 있다 (동행인 의견 모으기).
                allowed |= {stay.destination for stay in stays_of(self.instance)}
            if cities - allowed:
                names = ', '.join(sorted({city.name for city in allowed}))
                raise serializers.ValidationError({
                    'wanted_attractions': [f'여행지로 고른 {names}의 관광지만 고를 수 있습니다.']
                })
        elif len(cities) > 1:
            raise serializers.ValidationError({
                'destination': [
                    '고른 관광지가 여러 도시에 있습니다. 여행할 도시를 하나 골라 주세요.'
                ]
            })
        elif cities:
            attrs['destination'] = cities.pop()

    def _check_lodging(self, attrs):
        if attrs['lodging'].destination != self._value(attrs, 'destination'):
            raise serializers.ValidationError(
                {'lodging': ['여행지에 있는 숙소를 골라 주세요.']}
            )
        # 여행지를 바꾸면 구간이 지워지므로 그때는 고를 수 있다.
        if 'destination' not in attrs and self.instance and self.instance.stays.exists():
            raise serializers.ValidationError(
                {'lodging': ['숙소를 옮기는 여행은 구간마다 숙소를 골라 주세요.']}
            )

    @staticmethod
    def _make_title(trip):
        return f'{trip.destination or trip.start_date} 여행'

    @transaction.atomic
    def create(self, validated_data):
        attractions = validated_data.pop('wanted_attractions', [])
        excluded = validated_data.pop('excluded_attractions', [])
        plan = validated_data.pop('stay_plan', None)
        trip = Trip(**validated_data)
        trip.title = trip.title or self._make_title(trip)
        trip.lodging = trip.lodging or own_lodging(trip, trip.destination)
        trip.save()
        trip.wanted_attractions.set(attractions)
        trip.excluded_attractions.set(set(excluded) - set(attractions))
        if plan:
            save_stays(trip, plan)
        return trip

    @transaction.atomic
    def update(self, trip, validated_data):
        attractions = validated_data.pop('wanted_attractions', None)
        excluded = validated_data.pop('excluded_attractions', None)
        plan = validated_data.pop('stay_plan', None)
        before = {
            name: getattr(trip, name) for name in (*SCORE_FIELDS, *LODGING_SCORE_FIELDS)
        }
        before_attractions = set(trip.wanted_attractions.all())
        # 회원이 제목을 정하지 않았으면 여행지에 맞춰 다시 만든다.
        remake_title = (
            'title' not in validated_data and trip.title == self._make_title(trip)
        )
        for name, value in validated_data.items():
            setattr(trip, name, value)
        if remake_title:
            trip.title = self._make_title(trip)

        changed = {name for name, value in before.items() if getattr(trip, name) != value}
        # 도시를 바꿨거나 회원이 숙소를 따로 정했으면 골라 둔 숙소를 지운다.
        # 따로 정한 숙소가 수집해 둔 숙소에 있으면 그 숙소를 거점으로 쓴다.
        found_own = (
            'preferences' in changed
            and trip.preferences.get('lodging_status') == '정했어요'
        )
        if 'lodging' not in validated_data and ('destination' in changed or found_own):
            moving = 'destination' not in changed and trip.stays.exists()
            trip.lodging = None if moving else own_lodging(trip, trip.destination)
        trip.save()
        # 여행지를 바꾸면 숙소 구간을 지운다. 숙소를 따로 정했으면 구간의 숙소만 지운다.
        if 'destination' in changed:
            trip.stays.all().delete()
        elif found_own:
            for stay in trip.stays.select_related('destination'):
                stay.lodging = own_lodging(trip, stay.destination)
                stay.save(update_fields=['lodging'])
        if {'start_date', 'end_date'} & changed:
            fit_stays(trip)
        if plan is not None:
            save_stays(trip, plan)
        if attractions is not None:
            trip.wanted_attractions.set(attractions)
            if set(attractions) != before_attractions:
                changed.add('wanted_attractions')
        if excluded is not None:
            trip.excluded_attractions.set(excluded)
        if attractions is not None:
            # 지웠던 관광지를 다시 가고 싶은 곳으로 고르면 뺀 목록에서 꺼낸다.
            trip.excluded_attractions.remove(*(set(attractions) - before_attractions))
        # 함께 다닐 도시(Q41)도 추천 결과에 들어 있다.
        moves = before['preferences'].get('day_trip') != trip.preferences.get('day_trip')
        if changed & set(SCORE_FIELDS) or moves:
            trip.recommendations.all().delete()
        if changed & {*LODGING_SCORE_FIELDS, 'wanted_attractions'}:
            trip.lodging_recommendations.all().delete()
        return trip


class RecommendationSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='destination.name')
    country_code = serializers.CharField(source='destination.country_code')
    image_url = serializers.CharField(source='destination.image_url')
    tags = serializers.JSONField(source='destination.tags')
    alert_level = serializers.IntegerField(source='destination.alert_level')
    water = serializers.IntegerField(source='destination.water')
    toilet = serializers.IntegerField(source='destination.toilet')
    internet = serializers.IntegerField(source='destination.internet')
    expected_cost = serializers.SerializerMethodField()
    best_months = serializers.JSONField(source='destination.best_months')

    class Meta:
        model = Recommendation
        fields = [
            'rank', 'destination', 'name', 'country_code', 'image_url', 'tags',
            'alert_level', 'water', 'toilet', 'internet', 'expected_cost', 'best_months',
            'score', 'score_detail', 'ai_reason', 'companions', 'stay_plan', 'plan_score',
        ]

    def get_expected_cost(self, recommendation):
        return expected_cost(recommendation.trip, recommendation.destination)


class LodgingRecommendationSerializer(serializers.ModelSerializer):
    """추천한 숙소. context에 trip과 distances(거리를 재는 Distances)가 필요하다."""

    name = serializers.CharField(source='lodging.name')
    kind = serializers.CharField(source='lodging.kind')
    address = serializers.CharField(source='lodging.address')
    grade = serializers.IntegerField(source='lodging.grade')
    price = serializers.IntegerField(source='lodging.price')
    rooms = serializers.SerializerMethodField()
    total_price = serializers.SerializerMethodField()
    facilities = serializers.JSONField(source='lodging.facilities')
    distances = serializers.SerializerMethodField()
    image_url = serializers.CharField(source='lodging.image_url')
    latitude = serializers.FloatField(source='lodging.latitude')
    longitude = serializers.FloatField(source='lodging.longitude')
    source = serializers.CharField(source='lodging.source')
    source_id = serializers.CharField(source='lodging.source_id')

    class Meta:
        model = LodgingRecommendation
        fields = [
            'rank', 'lodging', 'name', 'kind', 'address', 'grade',
            'price', 'rooms', 'total_price', 'facilities', 'distances',
            'image_url', 'latitude', 'longitude', 'source', 'source_id',
            'score', 'score_detail', 'ai_reason',
        ]

    def get_rooms(self, row):
        return room_count(self.context['trip'], row.lodging)

    def get_total_price(self, row):
        return total_price(self.context['trip'], row.lodging)

    def get_distances(self, row):
        return self.context['distances'].measure(row.lodging)


class StaySerializer(serializers.ModelSerializer):
    """숙소 구간. 숙소 위치가 들어 있으므로 본인에게만 보여 준다. check_in, check_out은 stays_of()가 붙인다."""

    destination_name = serializers.CharField(source='destination.name', read_only=True)
    lodging_name = serializers.CharField(source='lodging.name', default=None, read_only=True)
    lodging_location = serializers.SerializerMethodField()
    lodging_address = serializers.CharField(source='lodging.address', default='', read_only=True)
    check_in = serializers.DateField(read_only=True)
    check_out = serializers.DateField(read_only=True)

    class Meta:
        model = TripStay
        fields = [
            'id', 'order', 'destination', 'destination_name', 'nights', 'check_in', 'check_out',
            'lodging', 'lodging_name', 'lodging_location', 'lodging_address',
        ]

    def get_lodging_location(self, stay):
        lodging = stay.lodging
        return {'lat': lodging.latitude, 'lng': lodging.longitude} if lodging else None


class StayPlanSerializer(serializers.Serializer):
    """API 47 요청. 구간을 통째로 바꾼다. 빈 목록이면 구간을 지우고 한 숙소에 묵는다."""

    stays = StayInputSerializer(many=True, allow_empty=True)

    def validate_stays(self, value):
        trip = self.context['trip']
        check_stays(trip.destination, trip.days - 1, value)
        return value


class StayLodgingSerializer(serializers.ModelSerializer):
    """API 48 요청. 구간의 숙소를 고른다. null이면 숙소 없이 다닌다."""

    class Meta:
        model = TripStay
        fields = ['lodging']

    def validate_lodging(self, lodging):
        if lodging and lodging.destination_id != self.instance.destination_id:
            raise serializers.ValidationError(f'{self.instance.destination.name}에 있는 숙소를 골라 주세요.')
        return lodging

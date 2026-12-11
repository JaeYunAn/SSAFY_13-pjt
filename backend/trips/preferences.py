"""선택 설문(Trip.preferences) 검사. 규칙은 docs/spec.md 4번에 있다."""
from rest_framework import serializers

from places.models import Attraction

ANY = '상관없음'


class StrictIntegerField(serializers.IntegerField):
    """"3"이나 3.0을 받지 않고 정수만 받는다."""

    def to_internal_value(self, data):
        if isinstance(data, bool) or not isinstance(data, int):
            self.fail('invalid')
        return super().to_internal_value(data)


class ChoiceListField(serializers.Field):
    """여러 개 고르기. 상관없음은 빈 배열이다."""

    def __init__(self, choices, **kwargs):
        self.choices = choices
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        if not isinstance(data, list):
            raise serializers.ValidationError('배열로 보내 주세요.')
        if any(item not in self.choices for item in data):
            raise serializers.ValidationError(
                f'{", ".join(self.choices)} 중에서 골라 주세요.'
            )
        if len(set(data)) != len(data):
            raise serializers.ValidationError('같은 값을 두 번 고를 수 없습니다.')
        return data


class LodgingAnchorField(serializers.Field):
    """숙소 이름과 주소"""

    KEYS = ('name', 'address')
    MAX_LENGTH = 200

    def to_internal_value(self, data):
        if not isinstance(data, dict) or set(data) != set(self.KEYS):
            raise serializers.ValidationError('숙소 이름과 주소를 보내 주세요.')
        cleaned = {}
        for key in self.KEYS:
            value = data[key].strip() if isinstance(data[key], str) else ''
            if not value:
                raise serializers.ValidationError('숙소 이름과 주소를 모두 적어 주세요.')
            if len(value) > self.MAX_LENGTH:
                raise serializers.ValidationError(
                    f'숙소 이름과 주소는 {self.MAX_LENGTH}자까지 적을 수 있습니다.'
                )
            cleaned[key] = value
        return cleaned


def _number(minimum, maximum=None, **kwargs):
    if maximum is None:
        message = f'{minimum} 이상의 정수를 입력하세요.'
    else:
        message = f'{minimum}~{maximum}의 정수를 입력하세요.'
    return StrictIntegerField(
        required=False, min_value=minimum, max_value=maximum,
        error_messages=dict.fromkeys(('invalid', 'min_value', 'max_value'), message),
        **kwargs,
    )


def _level():
    """중요도: 0 상관없음, 1 고려하면 좋음, 2 중요"""
    return _number(0, 2)


def _one_of(*choices):
    return serializers.ChoiceField(choices=[*choices, ANY], required=False)


def _many_of(*choices):
    return ChoiceListField(choices, required=False)


class PreferencesSerializer(serializers.Serializer):
    extra_purposes = _many_of(*Attraction.CATEGORIES)

    # 안전
    general_safety = _level()
    night_safety = _level()
    lodging_area_safety = _level()
    medical_access = _level()

    # 숙소 위치
    lodging_status = _one_of('정했어요', '아직이에요')
    lodging_anchor = LodgingAnchorField(required=False)
    city_center = _level()
    attractions_nearby = _level()
    transit_nearby = _level()
    restaurants_nearby = _level()
    shops_nearby = _level()
    neighborhood = _one_of('조용한 지역', '번화가')

    # 숙소 수준과 시설
    lodging_types = _many_of('호텔', '리조트', '게스트하우스·호스텔', '펜션·독채', '아파트형')
    lodging_grade = _one_of('실속형', '표준형', '고급형')
    lodging_cleanliness = _level()
    room_comfort = _level()
    noise_control = _level()
    value_for_money = _level()
    nightly_lodging_budget = _number(0, allow_null=True)
    lodging_facilities = _many_of(
        'wifi', 'breakfast', 'pool', 'gym', 'parking', 'laundry',
        'climate_control', 'elevator', 'kitchen', 'luggage_storage',
    )

    # 위생
    restaurant_hygiene = _level()

    # 일정 선호
    walk_limit_minutes = _number(1, allow_null=True)
    daily_travel_limit_minutes = _number(1, 1440, allow_null=True)
    crowd_preference = _one_of('혼잡한 곳 피하기', '한산한 시간대 선호')
    meal_preferences = _many_of('현지 음식', '한식', '채식 메뉴', '간단한 식사', '맛집 중심')
    pace = _one_of('여유롭게', '보통', '알차게')
    accessibility = _many_of('계단 피하기', '엘리베이터 또는 경사로 우선')
    hard_requirements = _many_of('medical_15min', 'lodging_elevator')

    def to_internal_value(self, data):
        if isinstance(data, dict):
            unknown = [key for key in data if key not in self.fields]
            if unknown:
                raise serializers.ValidationError(
                    {key: ['없는 설문 항목입니다.'] for key in unknown}
                )
        return super().to_internal_value(data)

    def validate(self, attrs):
        if 'lodging_anchor' in attrs and attrs.get('lodging_status') != '정했어요':
            raise serializers.ValidationError(
                {'lodging_anchor': ['숙소를 정했을 때만 적을 수 있습니다.']}
            )
        return attrs

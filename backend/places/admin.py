"""관리자 페이지 (F33): 여행지, 관광지, 숙소를 찾아보고 고친다.

- 관심 관광지는 회원의 활동이라 넣지 않는다.
- 여기서 고친 값은 이 컴퓨터의 DB에만 남는다. 팀이 함께 쓰는 places/fixtures/의 파일은
  바뀌지 않고, loaddata를 다시 하면 덮어써진다. 오래 남길 수정은 수집 명령으로 넣는다.
"""
from django.contrib import admin
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html

from .models import Attraction, Destination, Lodging

LOCAL_ONLY = (
    '여기서 고친 값은 이 컴퓨터의 DB에만 남습니다. 팀이 함께 쓰는 데이터 파일은 바뀌지 않고, '
    'loaddata를 다시 하면 원래 값으로 돌아갑니다.'
)


class PhotoFilter(admin.SimpleListFilter):
    title = '사진'
    parameter_name = 'photo'

    def lookups(self, request, model_admin):
        return [('yes', '있음'), ('no', '없음')]

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.exclude(image_url='')
        if self.value() == 'no':
            return queryset.filter(image_url='')
        return queryset


class PlaceAdmin(admin.ModelAdmin):
    """여행지, 관광지, 숙소에 같이 쓰는 설정"""

    list_per_page = 50
    # 출처 번호는 다시 수집할 때 같은 곳을 알아보는 열쇠라, 만든 뒤에는 고치지 않는다.
    source_fields = ()

    def get_readonly_fields(self, request, obj=None):
        fields = ['photo', 'map_link']
        return fields + list(self.source_fields) if obj else fields

    @admin.display(description='사진', boolean=True)
    def has_photo(self, obj):
        return bool(obj.image_url)

    @admin.display(description='사진 미리 보기')
    def photo(self, obj):
        if not obj.image_url:
            return '사진 없음'
        return format_html(
            '<a href="{0}" target="_blank" rel="noopener noreferrer">'
            '<img src="{0}" alt="" style="max-width: 320px; max-height: 240px"></a>',
            obj.image_url,
        )

    @admin.display(description='지도')
    def map_link(self, obj):
        """좌표가 맞는지 보는 링크. 화면처럼 국내는 네이버 지도, 해외는 구글 지도다."""
        if obj.latitude is None or obj.longitude is None:
            return '좌표 없음'
        country = obj.country_code if isinstance(obj, Destination) else obj.destination.country_code
        if country == 'KR':
            url = f'https://map.naver.com/p?c={obj.longitude},{obj.latitude},15,0,0,0,dh'
        else:
            url = f'https://www.google.com/maps/search/?api=1&query={obj.latitude},{obj.longitude}'
        return format_html(
            '<a href="{}" target="_blank" rel="noopener noreferrer">지도에서 보기</a>', url
        )


@admin.register(Destination)
class DestinationAdmin(PlaceAdmin):
    list_display = [
        'name', 'country_code', 'alert_level', 'daily_cost', 'attraction_count', 'lodging_count',
    ]
    list_filter = ['country_code', 'alert_level']
    search_fields = ['name']
    fieldsets = [
        (None, {
            'description': LOCAL_ONLY,
            'fields': ['name', 'country_code', ('latitude', 'longitude'), 'map_link',
                       'image_url', 'photo'],
        }),
        ('추천에 쓰는 값', {
            'fields': ['alert_level', 'daily_cost', 'best_months', 'tags',
                       ('water', 'toilet', 'internet')],
        }),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            attraction_total=Count('attractions', distinct=True),
            lodging_total=Count('lodgings', distinct=True),
        )

    @admin.display(description='관광지', ordering='attraction_total')
    def attraction_count(self, obj):
        return self._list_link('attraction', obj, obj.attraction_total)

    @admin.display(description='숙소', ordering='lodging_total')
    def lodging_count(self, obj):
        return self._list_link('lodging', obj, obj.lodging_total)

    @staticmethod
    def _list_link(model, obj, total):
        """누르면 그 여행지의 관광지나 숙소만 보이는 목록으로 간다."""
        url = reverse(f'admin:places_{model}_changelist')
        return format_html('<a href="{}?destination__id__exact={}">{}곳</a>', url, obj.id, total)


@admin.register(Attraction)
class AttractionAdmin(PlaceAdmin):
    list_display = ['name', 'destination', 'category', 'source', 'has_photo', 'has_hours']
    list_filter = ['category', 'source', PhotoFilter, 'destination__country_code']
    search_fields = ['name', 'address', 'source_id']
    list_select_related = ['destination']
    autocomplete_fields = ['destination']
    source_fields = ('source', 'source_id')
    fieldsets = [
        (None, {
            'description': LOCAL_ONLY,
            'fields': ['destination', 'name', 'category', 'address',
                       ('latitude', 'longitude'), 'map_link', 'open_hours'],
        }),
        ('사진', {'fields': ['image_url', 'photo']}),
        ('출처', {'fields': ['source', 'source_id']}),
    ]

    @admin.display(description='영업시간', boolean=True)
    def has_hours(self, obj):
        return bool(obj.open_hours)


@admin.register(Lodging)
class LodgingAdmin(PlaceAdmin):
    list_display = ['name', 'destination', 'kind', 'grade', 'price', 'source', 'has_photo']
    list_filter = ['kind', 'source', 'grade', PhotoFilter, 'destination__country_code']
    search_fields = ['name', 'address', 'source_id']
    list_select_related = ['destination']
    autocomplete_fields = ['destination']
    source_fields = ('source', 'source_id')
    fieldsets = [
        (None, {
            'description': LOCAL_ONLY,
            'fields': ['destination', 'name', 'kind', 'address',
                       ('latitude', 'longitude'), 'map_link'],
        }),
        ('사진', {'fields': ['image_url', 'photo']}),
        ('등급, 요금, 시설', {
            'fields': ['grade', ('price', 'capacity'), 'facilities', 'nearby'],
        }),
        ('출처', {'fields': ['source', 'source_id']}),
    ]

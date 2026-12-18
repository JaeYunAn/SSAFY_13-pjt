from django.conf import settings
from django.db import models


class Destination(models.Model):
    """여행지(도시). 모르는 값은 비워 두고 화면에 "확인 필요"로 보여 준다."""

    name = models.CharField('이름', max_length=100)
    country_code = models.CharField('나라 코드', max_length=2)
    latitude = models.FloatField('위도')
    longitude = models.FloatField('경도')
    image_url = models.URLField('사진 주소', max_length=1000, blank=True)
    alert_level = models.PositiveSmallIntegerField('여행경보 단계', null=True, blank=True)
    daily_cost = models.PositiveIntegerField('하루 경비(원)', null=True, blank=True)
    best_months = models.JSONField('여행하기 좋은 달', default=list, blank=True)
    tags = models.JSONField('목적 태그', default=list, blank=True)
    # 나라 단위 지표(%). 도시나 시설의 평가가 아니다.
    water = models.PositiveSmallIntegerField('안전한 물', null=True, blank=True)
    toilet = models.PositiveSmallIntegerField('위생 시설', null=True, blank=True)
    internet = models.PositiveSmallIntegerField('인터넷 이용', null=True, blank=True)

    class Meta:
        ordering = ['id']
        verbose_name = verbose_name_plural = '여행지'

    def __str__(self):
        return self.name


class Attraction(models.Model):
    """관광지(여행지 안의 장소)"""

    # 여행 목적과 같은 이름을 쓴다. 여행지의 목적 태그도 이 분류로 만든다.
    CATEGORIES = ['휴식', '맛집', '자연', '문화', '쇼핑', '활동']

    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name='attractions',
        verbose_name='여행지',
    )
    name = models.CharField('이름', max_length=200)
    category = models.CharField(
        '분류', max_length=30, choices=[(name, name) for name in CATEGORIES]
    )
    address = models.CharField('주소', max_length=300, blank=True)
    latitude = models.FloatField('위도')
    longitude = models.FloatField('경도')
    open_hours = models.TextField('영업시간', blank=True)
    image_url = models.URLField('사진 주소', max_length=1000, blank=True)
    source = models.CharField('출처', max_length=30)
    source_id = models.CharField('출처에서 쓰는 번호', max_length=50)

    class Meta:
        ordering = ['id']
        verbose_name = verbose_name_plural = '관광지'
        constraints = [
            models.UniqueConstraint(
                fields=['source', 'source_id'], name='unique_attraction_source'
            ),
        ]

    def __str__(self):
        return self.name


class Lodging(models.Model):
    """숙소. 자료에 없는 값은 비워 두고 화면에 "확인 필요"로 보여 준다."""

    # 설문 Q25의 숙소 유형과 같은 이름을 쓴다.
    KINDS = ['호텔', '리조트', '게스트하우스·호스텔', '펜션·독채', '아파트형']
    # 설문 Q33의 시설 코드
    FACILITIES = [
        'wifi', 'breakfast', 'pool', 'gym', 'parking', 'laundry',
        'climate_control', 'elevator', 'kitchen', 'luggage_storage',
    ]

    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name='lodgings',
        verbose_name='여행지',
    )
    name = models.CharField('이름', max_length=200)
    kind = models.CharField(
        '종류', max_length=30, choices=[(name, name) for name in KINDS]
    )
    address = models.CharField('주소', max_length=300, blank=True)
    latitude = models.FloatField('위도')
    longitude = models.FloatField('경도')
    image_url = models.URLField('사진 주소', max_length=1000, blank=True)
    grade = models.PositiveSmallIntegerField('등급(별 개수)', null=True, blank=True)
    # 가장 싼 객실의 비수기 1박 요금과 그 객실의 최대 인원
    price = models.PositiveIntegerField('1박 참고 요금(원)', null=True, blank=True)
    capacity = models.PositiveSmallIntegerField('객실 최대 인원', null=True, blank=True)
    # {"parking": true, "kitchen": false}. 확인되지 않은 시설은 넣지 않는다.
    facilities = models.JSONField('시설', default=dict, blank=True)
    # {"transit": 120, "shops": null}. 가장 가까운 곳까지의 직선거리(m)이다.
    # 3km 안에서 찾지 못했으면 null, 자료가 없으면 넣지 않는다.
    nearby = models.JSONField('주변 시설까지의 거리', default=dict, blank=True)
    source = models.CharField('출처', max_length=30)
    source_id = models.CharField('출처에서 쓰는 번호', max_length=50)

    class Meta:
        ordering = ['id']
        verbose_name = verbose_name_plural = '숙소'
        constraints = [
            models.UniqueConstraint(
                fields=['source', 'source_id'], name='unique_lodging_source'
            ),
        ]

    def __str__(self):
        return self.name


class AttractionLike(models.Model):
    """관심 관광지"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attraction_likes',
    )
    attraction = models.ForeignKey(
        Attraction, on_delete=models.CASCADE, related_name='likes'
    )
    created_at = models.DateTimeField('등록한 때', auto_now_add=True)

    class Meta:
        ordering = ['-id']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'attraction'], name='unique_attraction_like'
            ),
        ]

    def __str__(self):
        return f'{self.user} - {self.attraction}'

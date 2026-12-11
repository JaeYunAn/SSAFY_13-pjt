from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from places.models import Attraction, Destination, Lodging


def _choices(names):
    return [(name, name) for name in names]


class Trip(models.Model):
    """여행. 회원이 입력한 여행 조건을 담는다."""

    ANY = '상관없음'
    PURPOSES = [*Attraction.CATEGORIES, ANY]
    TRANSPORTS = ['대중교통', '렌터카', '도보 위주', ANY]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='trips'
    )
    destination = models.ForeignKey(
        Destination, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='trips',
    )
    # 고른 숙소. 본인에게만 보여 주고 공개 코스와 복제에는 넣지 않는다.
    lodging = models.ForeignKey(
        Lodging, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    copied_from = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='copies'
    )
    title = models.CharField('제목', max_length=100)
    purpose = models.CharField('대표 목적', max_length=20, choices=_choices(PURPOSES))
    start_date = models.DateField('시작일')
    end_date = models.DateField('종료일')
    people = models.PositiveIntegerField('인원', validators=[MinValueValidator(1)])
    budget = models.PositiveIntegerField('전체 예산(원)', null=True, blank=True)
    transport = models.CharField(
        '교통', max_length=20, choices=_choices(TRANSPORTS), default=ANY
    )
    # 중요도: 0 상관없음, 1 고려하면 좋음, 2 중요
    need_water = models.PositiveSmallIntegerField(
        '물 중요도', default=0, validators=[MaxValueValidator(2)]
    )
    need_toilet = models.PositiveSmallIntegerField(
        '화장실 중요도', default=0, validators=[MaxValueValidator(2)]
    )
    need_internet = models.PositiveSmallIntegerField(
        '인터넷 중요도', default=0, validators=[MaxValueValidator(2)]
    )
    is_public = models.BooleanField('코스 공개', default=False)
    # 추가 목적과 선택 설문(Q13~Q40). 본인에게만 보여 준다.
    preferences = models.JSONField('선택 설문', default=dict, blank=True)
    wanted_attractions = models.ManyToManyField(
        Attraction, through='TripAttraction', related_name='+'
    )

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.title

    @property
    def days(self):
        return (self.end_date - self.start_date).days + 1


class TripAttraction(models.Model):
    """가고 싶은 관광지"""

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE)
    attraction = models.ForeignKey(Attraction, on_delete=models.CASCADE)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(
                fields=['trip', 'attraction'], name='unique_trip_attraction'
            ),
        ]

    def __str__(self):
        return f'{self.trip} - {self.attraction}'


class ScheduleItem(models.Model):
    """일정 한 칸"""

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='schedules')
    attraction = models.ForeignKey(
        Attraction, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    title = models.CharField('제목', max_length=100)
    date = models.DateField('날짜')
    start_time = models.TimeField('시작 시각')
    end_time = models.TimeField('끝 시각')
    cost = models.PositiveIntegerField('비용(원)', default=0)
    # 이미 예약해서 바꾸면 안 되는 일정
    is_fixed = models.BooleanField('고정', default=False)

    class Meta:
        ordering = ['date', 'start_time', 'id']

    def __str__(self):
        return f'{self.date} {self.title}'


class Recommendation(models.Model):
    """여행지 추천 결과"""

    trip = models.ForeignKey(
        Trip, on_delete=models.CASCADE, related_name='recommendations'
    )
    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name='+'
    )
    rank = models.PositiveSmallIntegerField('순위')
    score = models.PositiveSmallIntegerField('점수')
    # 항목별 점수. 계산할 수 없는 항목은 null이다.
    score_detail = models.JSONField('항목별 점수')
    ai_reason = models.TextField('추천 이유')

    class Meta:
        ordering = ['rank']
        constraints = [
            models.UniqueConstraint(
                fields=['trip', 'destination'], name='unique_recommendation'
            ),
        ]

    def __str__(self):
        return f'{self.trip} {self.rank}위 {self.destination}'


class LodgingRecommendation(models.Model):
    """숙소 추천 결과"""

    trip = models.ForeignKey(
        Trip, on_delete=models.CASCADE, related_name='lodging_recommendations'
    )
    lodging = models.ForeignKey(Lodging, on_delete=models.CASCADE, related_name='+')
    rank = models.PositiveSmallIntegerField('순위')
    score = models.PositiveSmallIntegerField('점수')
    # 항목별 점수. 계산할 수 없는 항목은 null이다.
    score_detail = models.JSONField('항목별 점수')
    ai_reason = models.TextField('추천 이유')

    class Meta:
        ordering = ['rank']
        constraints = [
            models.UniqueConstraint(
                fields=['trip', 'lodging'], name='unique_lodging_recommendation'
            ),
        ]

    def __str__(self):
        return f'{self.trip} {self.rank}위 {self.lodging}'

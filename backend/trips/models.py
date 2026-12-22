import secrets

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
    # 추가 목적과 선택 설문(Q13~Q41). 본인에게만 보여 준다.
    preferences = models.JSONField('선택 설문', default=dict, blank=True)
    wanted_attractions = models.ManyToManyField(
        Attraction, through='TripAttraction', related_name='+'
    )
    # 회원이 일정에서 지운 관광지. AI가 일정을 다시 짤 때 넣지 않는다.
    excluded_attractions = models.ManyToManyField(
        Attraction, blank=True, related_name='+', verbose_name='뺀 관광지'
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


class TripStay(models.Model):
    """숙소 구간 (API 46). 숙소를 옮기거나 여러 도시를 다닐 때 여행 기간을 박 수로 나눈다.

    구간이 없으면 여행 전체가 대표 여행지(Trip.destination)와 고른 숙소(Trip.lodging) 한 구간이다.
    구간의 날짜는 여행 시작일부터 순서대로 박 수를 더해 정한다. 숙소는 본인에게만 보여 주고
    공개 코스와 복제에는 넣지 않는다.
    """

    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name='stays')
    order = models.PositiveSmallIntegerField('순서')
    destination = models.ForeignKey(
        Destination, on_delete=models.CASCADE, related_name='+', verbose_name='여행지'
    )
    lodging = models.ForeignKey(
        Lodging, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
        verbose_name='숙소',
    )
    nights = models.PositiveSmallIntegerField('박 수', validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['order']
        constraints = [
            models.UniqueConstraint(fields=['trip', 'order'], name='unique_trip_stay_order'),
        ]

    def __str__(self):
        return f'{self.trip} {self.order + 1}번째 구간 {self.destination}'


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


def make_token():
    """초대 링크에 쓰는, 짐작할 수 없는 글자"""
    return secrets.token_urlsafe(16)


class VoteBoard(models.Model):
    """동행인 의견 모으기 (API 49~54). 여행마다 하나이고, 초대 링크를 가진 회원이 참여한다."""

    trip = models.OneToOneField(Trip, on_delete=models.CASCADE, related_name='vote_board')
    token = models.CharField('초대 링크', max_length=32, unique=True, default=make_token)

    def __str__(self):
        return f'{self.trip} 의견 모으기'


class VoteCandidate(models.Model):
    """찬성과 반대를 고를 관광지"""

    board = models.ForeignKey(VoteBoard, on_delete=models.CASCADE, related_name='candidates')
    attraction = models.ForeignKey(Attraction, on_delete=models.CASCADE, related_name='+')

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(
                fields=['board', 'attraction'], name='unique_vote_candidate'
            ),
        ]

    def __str__(self):
        return f'{self.board} - {self.attraction}'


class Vote(models.Model):
    """한 사람이 관광지 한 곳에 낸 의견. 고르지 않은 곳은 저장하지 않는다."""

    candidate = models.ForeignKey(VoteCandidate, on_delete=models.CASCADE, related_name='votes')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='+'
    )
    agree = models.BooleanField('찬성')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['candidate', 'user'], name='unique_candidate_vote'),
        ]

    def __str__(self):
        return f'{self.candidate} {"찬성" if self.agree else "반대"}'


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
    # 함께 다니기 좋은 도시(설문 Q41). [{destination, name, distance_km, score}]
    companions = models.JSONField('함께 다닐 도시', default=list, blank=True)
    # 숙소를 옮기며 다니는 박 수 나누기 제안. [{destination, name, nights}]. 나누지 않으면 빈 배열
    stay_plan = models.JSONField('숙소 구간 제안', default=list, blank=True)
    # 제안한 구간의 점수. 도시 점수를 박 수로 가중 평균한 값이다.
    plan_score = models.PositiveSmallIntegerField('구간 제안 점수', null=True, blank=True)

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
    # 숙소 구간마다 따로 추천한다. 구간이 없는 여행은 비워 둔다.
    stay = models.ForeignKey(
        TripStay, on_delete=models.CASCADE, null=True, blank=True,
        related_name='lodging_recommendations',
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
                fields=['trip', 'lodging'], condition=models.Q(stay__isnull=True),
                name='unique_lodging_recommendation',
            ),
            models.UniqueConstraint(
                fields=['stay', 'lodging'], condition=models.Q(stay__isnull=False),
                name='unique_stay_lodging_recommendation',
            ),
        ]

    def __str__(self):
        return f'{self.trip} {self.rank}위 {self.lodging}'


class CourseLike(models.Model):
    """공개 코스 추천 (API 56·57). 한 회원이 한 코스에 한 번 누르고, 다시 누르면 취소한다."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='회원',
                             on_delete=models.CASCADE, related_name='course_likes')
    trip = models.ForeignKey(Trip, verbose_name='코스', on_delete=models.CASCADE,
                             related_name='course_likes')
    created_at = models.DateTimeField('추천한 때', auto_now_add=True)

    class Meta:
        verbose_name = verbose_name_plural = '코스 추천'
        constraints = [
            models.UniqueConstraint(fields=['user', 'trip'], name='unique_course_like'),
        ]

    def __str__(self):
        return f'{self.trip} 추천'


class CourseComment(models.Model):
    """공개 코스 댓글 (API 58~60). 작성자만 고치거나 지운다."""

    trip = models.ForeignKey(Trip, verbose_name='코스', on_delete=models.CASCADE,
                             related_name='course_comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name='작성자',
                             on_delete=models.CASCADE, related_name='course_comments')
    content = models.TextField('내용')
    created_at = models.DateTimeField('작성일', auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']
        verbose_name = verbose_name_plural = '코스 댓글'

    def __str__(self):
        return self.content[:40]

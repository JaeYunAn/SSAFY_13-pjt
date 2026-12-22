"""출발일 확인. 여행을 만들거나 고칠 때(API 17·20)와 코스를 복제할 때(API 32) 함께 쓴다."""
from django.utils import timezone
from rest_framework import serializers


def today():
    """오늘 날짜(서울 시간, settings.TIME_ZONE). 테스트는 이 함수를 바꿔 끼워 실제 날짜에 묶이지 않게 한다."""
    return timezone.localdate()


def check_start(start):
    """이미 지난 출발일이면 다시 고르게 한다. 오늘 출발은 된다."""
    now = today()
    if start < now:
        raise serializers.ValidationError({
            'start_date': [
                f'출발일이 이미 지났습니다. 오늘({now.isoformat()})이나 그 뒤의 날짜를 다시 골라 주세요.'
            ]
        })

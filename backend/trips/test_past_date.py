"""지난 출발일은 다시 고르게 한다(trips/dates.py). 테스트의 오늘은 2026-12-01이다(tests.TODAY)."""
from datetime import date

from .models import Trip
from .tests import TripTestCase


class PastStartTests(TripTestCase):
    def test_new_trip_cannot_start_in_the_past(self):
        response = self.create(start_date='2026-11-30', end_date='2026-12-02')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(list(response.data), ['start_date'])
        self.assertEqual(
            response.data['start_date'][0],
            '출발일이 이미 지났습니다. 오늘(2026-12-01)이나 그 뒤의 날짜를 다시 골라 주세요.',
        )
        self.assertFalse(Trip.objects.exists())
        # 오늘 출발은 된다.
        response = self.create(start_date='2026-12-01', end_date='2026-12-01')
        self.assertEqual(response.status_code, 201, response.data)

    def test_started_trip_can_still_be_edited(self):
        trip = self.trip(start_date=date(2026, 11, 28), end_date=date(2026, 12, 3))
        # 설문은 출발일도 함께 보낸다. 출발일이 그대로면 다른 조건은 고칠 수 있다.
        response = self.patch(trip.pk, start_date='2026-11-28', end_date='2026-12-04', people=3)
        self.assertEqual(response.status_code, 200, response.data)
        # 출발일을 다른 지난 날짜로 바꾸면 안 된다.
        response = self.patch(trip.pk, start_date='2026-11-29')
        self.assertEqual(response.status_code, 400)
        self.assertIn('출발일이 이미 지났습니다', response.data['start_date'][0])
        trip.refresh_from_db()
        self.assertEqual(trip.start_date, date(2026, 11, 28))
        # 앞으로의 날짜로는 바꿀 수 있다.
        response = self.patch(trip.pk, start_date='2026-12-05', end_date='2026-12-06')
        self.assertEqual(response.status_code, 200, response.data)

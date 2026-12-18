"""관리자 페이지 테스트 (F33)"""
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import SensitiveInfo
from trips.models import (
    LodgingRecommendation, Recommendation, ScheduleItem, Trip, TripAttraction,
)

from .models import Attraction, AttractionLike, Destination, Lodging


def page(model, action='changelist', *args):
    return reverse(f'admin:places_{model}_{action}', args=args)


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.boss = users.create_superuser(username='boss', password='admin-test-1234', nickname='관리자')
        cls.member = users.create_user(username='member', password='trip-test-1234', nickname='회원')
        cls.busan = Destination.objects.create(
            name='부산', country_code='KR', latitude=35.18, longitude=129.07
        )
        cls.osaka = Destination.objects.create(
            name='오사카', country_code='JP', latitude=34.69, longitude=135.5
        )
        cls.beach = Attraction.objects.create(
            destination=cls.busan, name='해운대해수욕장', category='자연', latitude=35.16,
            longitude=129.16, image_url='https://tong.visitkorea.or.kr/a.jpg',
            source='TourAPI', source_id='1',
        )
        cls.hill = Attraction.objects.create(
            destination=cls.busan, name='봉화산', category='자연', latitude=35.2,
            longitude=129.1, source='Wikidata', source_id='Q1',
        )
        cls.castle = Attraction.objects.create(
            destination=cls.osaka, name='오사카성', category='문화', latitude=34.68,
            longitude=135.53, source='Wikidata', source_id='Q2', open_hours='09:00~17:00',
        )
        cls.hotel = Lodging.objects.create(
            destination=cls.busan, name='바다 호텔', kind='호텔', latitude=35.16,
            longitude=129.16, source='TourAPI', source_id='9',
        )

    def setUp(self):
        self.client.force_login(self.boss)

    def test_only_places_data_is_shown(self):
        for model in (Destination, Attraction, Lodging):
            self.assertTrue(admin.site.is_registered(model), model)
        # 회원의 활동과 민감정보, 여행 조건(설문 답변, 숙소)은 관리자 페이지에 넣지 않는다.
        for model in (
            AttractionLike, SensitiveInfo, Trip, TripAttraction, ScheduleItem,
            Recommendation, LodgingRecommendation,
        ):
            self.assertFalse(admin.site.is_registered(model), model)
        index = self.client.get(reverse('admin:index')).content.decode()
        for name in ('<a href="/admin/">품자 관리자</a>', '여행지 데이터', '>여행지<', '>관광지<', '>숙소<'):
            self.assertIn(name, index)
        self.assertNotIn('민감', index)

    def test_member_cannot_open(self):
        self.client.force_login(self.member)
        response = self.client.get(page('attraction'))
        self.assertRedirects(response, reverse('admin:login') + '?next=' + page('attraction'))

    def test_every_page_opens(self):
        pages = [
            page('destination'), page('attraction'), page('lodging'),
            page('destination', 'change', self.busan.id),
            page('attraction', 'change', self.beach.id),
            page('attraction', 'change', self.castle.id),
            page('lodging', 'change', self.hotel.id),
            page('destination', 'add'), page('attraction', 'add'), page('lodging', 'add'),
            page('attraction') + '?q=해운대&category__exact=자연&destination__country_code=KR',
            page('lodging') + '?kind__exact=호텔&photo=no',
            page('destination') + '?o=5',  # 관광지 수로 정렬
        ]
        for url in pages:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def found(self, url):
        return [row.name for row in self.client.get(url).context['cl'].result_list]

    def test_photo_filter_and_search(self):
        self.assertEqual(self.found(page('attraction') + '?photo=no'), ['봉화산', '오사카성'])
        self.assertEqual(self.found(page('attraction') + '?photo=yes'), ['해운대해수욕장'])
        self.assertEqual(self.found(page('attraction') + '?q=Q2'), ['오사카성'])

    def test_destination_counts_link_to_its_places(self):
        content = self.client.get(page('destination')).content.decode()
        link = f'{page("attraction")}?destination__id__exact={self.busan.id}'
        self.assertIn(f'<a href="{link}">2곳</a>', content)
        self.assertEqual(self.found(link), ['해운대해수욕장', '봉화산'])

    def test_change_page_shows_photo_and_map(self):
        content = self.client.get(page('attraction', 'change', self.beach.id)).content.decode()
        self.assertIn('<img src="https://tong.visitkorea.or.kr/a.jpg"', content)
        self.assertIn('https://map.naver.com/p?c=129.16,35.16,15,0,0,0,dh', content)
        self.assertIn('DB에만 남습니다', content)
        content = self.client.get(page('attraction', 'change', self.castle.id)).content.decode()
        self.assertIn('https://www.google.com/maps/search/?api=1&amp;query=34.68,135.53', content)
        self.assertIn('사진 없음', content)

    def test_source_is_locked_after_creating(self):
        change = self.client.get(page('attraction', 'change', self.beach.id)).content.decode()
        self.assertNotIn('name="source_id"', change)
        add = self.client.get(page('attraction', 'add')).content.decode()
        self.assertIn('name="source_id"', add)

    def test_admin_can_fix_a_place(self):
        response = self.client.post(page('attraction', 'change', self.hill.id), {
            'destination': self.busan.id, 'name': '봉화산', 'category': '자연', 'address': '',
            'latitude': 35.2, 'longitude': 129.1, 'open_hours': '항상 열림',
            'image_url': 'https://commons.wikimedia.org/wiki/Special:FilePath/A.jpg?width=800',
        })
        self.assertRedirects(response, page('attraction'))
        self.hill.refresh_from_db()
        self.assertEqual(self.hill.open_hours, '항상 열림')
        self.assertTrue(self.hill.image_url.endswith('A.jpg?width=800'))
        # 출처 번호는 바뀌지 않는다.
        self.assertEqual((self.hill.source, self.hill.source_id), ('Wikidata', 'Q1'))

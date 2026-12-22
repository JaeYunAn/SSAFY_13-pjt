"""동행인 의견 모으기(API 49~54) 테스트. AI는 부르지 않는다."""
from datetime import date

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from places.models import Attraction, Lodging

from .models import LodgingRecommendation, Trip, TripStay, Vote, VoteBoard
from .schedule_ai import pick_candidates
from .tests import TRIPS, TripTestCase
from .votes import result_of


class VoteTests(TripTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.gyeongju = cls.city('경주', '문화')
        cls.tomb = cls.gyeongju.attractions.get()
        cls.beach, cls.park, cls.temple = cls.busan.attractions.all()
        cls.third = get_user_model().objects.create_user('third', nickname='셋째')
        cls.hotel = Lodging.objects.create(
            destination=cls.busan, name='비밀호텔', kind='호텔', address='비밀주소',
            latitude=35, longitude=129, source='TourAPI', source_id='hotel',
        )

    def setUp(self):
        super().setUp()
        self.trip = Trip.objects.create(
            user=self.me, title='부산 여행', destination=self.busan, purpose='자연', people=3,
            start_date=date(2027, 1, 10), end_date=date(2027, 1, 12), budget=777000,
            lodging=self.hotel, preferences={'memo': '비밀답변'},
        )
        self.url = f'{TRIPS}{self.trip.pk}/votes/'

    def start(self, *places):
        places = places or (self.beach, self.park, self.temple)
        return self.client.put(
            self.url, {'attractions': [place.pk for place in places]}, format='json'
        )

    @property
    def link(self):
        return f'/api/v1/votes/{VoteBoard.objects.get(trip=self.trip).token}/'

    def vote(self, user, opinions):
        """opinions: {관광지: 찬성인지}"""
        client = APIClient()
        client.force_authenticate(user)
        return client.put(self.link, {'votes': [
            {'attraction': place.pk, 'agree': agree} for place, agree in opinions.items()
        ]}, format='json')

    def apply(self, *ties):
        return self.client.post(
            self.url + 'results/', {'ties': [place.pk for place in ties]}, format='json'
        )

    def wanted(self):
        return set(self.trip.wanted_attractions.all())

    def test_result_rule(self):
        self.assertEqual(result_of(2, 1), 'agree')
        self.assertEqual(result_of(1, 2), 'disagree')
        self.assertEqual(result_of(1, 1), 'tie')
        self.assertEqual(result_of(0, 0), 'tie')  # 아무도 고르지 않은 곳은 만든 회원이 정한다.

    def test_start_makes_one_link(self):
        self.assertEqual(self.client.get(self.url).status_code, 404)
        response = self.start()
        self.assertEqual(response.status_code, 201)
        self.assertGreaterEqual(len(response.data['token']), 20)
        self.assertEqual(len(response.data['candidates']), 3)
        self.assertTrue(response.data['is_owner'])
        again = self.start(self.beach)
        self.assertEqual(again.status_code, 200)
        self.assertEqual(again.data['token'], response.data['token'])
        self.assertEqual(self.client.get(self.url).data, again.data)

    def test_candidates_are_checked(self):
        for places in ([], [self.castle.pk], [self.beach.pk, 99999], [0], ['가'],
                       [self.beach.pk] * 31):
            response = self.client.put(self.url, {'attractions': places}, format='json')
            self.assertEqual(response.status_code, 400, places)
            self.assertIn('attractions', response.data)
        self.assertFalse(VoteBoard.objects.exists())
        Trip.objects.filter(pk=self.trip.pk).update(destination=None)
        self.assertIn('destination', self.start().data)

    def test_only_owner_manages(self):
        self.start()
        client = APIClient()
        for user, code in ((None, 401), (self.other, 403)):
            client.force_authenticate(user)
            for response in (
                client.get(self.url), client.delete(self.url),
                client.put(self.url, {'attractions': [self.beach.pk]}, format='json'),
                client.post(self.url + 'results/', {}, format='json'),
            ):
                self.assertEqual(response.status_code, code)
        self.assertEqual(APIClient().get(self.link).status_code, 401)  # 링크도 로그인해야 본다.

    def test_link_shows_only_what_companions_need(self):
        self.start()
        self.client.force_authenticate(self.other)
        response = self.client.get(self.link)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['is_owner'])
        self.assertEqual(response.data['owner'], '내비밀별명')
        self.assertEqual(response.data['cities'], ['부산'])
        for private in ('비밀호텔', '비밀주소', '비밀답변', '777000', 'me-secret-id'):
            self.assertNotContains(response, private)
        self.assertEqual(self.client.get('/api/v1/votes/wrong-token/').status_code, 404)

    def test_vote_counts_and_order(self):
        self.start()
        self.vote(self.me, {self.temple: True, self.park: True})
        self.vote(self.third, {self.temple: True, self.park: False})
        data = self.vote(self.other, {self.temple: True, self.park: False}).data
        rows = [(row['attraction'], row['agree'], row['disagree'], row['result'], row['my_vote'])
                for row in data['candidates']]
        self.assertEqual(rows, [
            (self.temple.pk, 3, 0, 'agree', True),
            (self.park.pk, 1, 2, 'disagree', False),
            (self.beach.pk, 0, 0, 'tie', None),
        ])
        # 여행을 만든 회원은 참여한 동행인에 넣지 않는다.
        self.assertEqual(data['members'], ['남', '셋째'])

    def test_vote_replaces_my_opinion(self):
        self.start()
        self.vote(self.third, {self.beach: True})
        self.vote(self.other, {self.beach: True, self.park: True})
        data = self.vote(self.other, {self.beach: False}).data
        mine = {row['attraction']: row['my_vote'] for row in data['candidates']}
        self.assertEqual(mine, {self.beach.pk: False, self.park.pk: None, self.temple.pk: None})
        self.assertEqual(Vote.objects.filter(user=self.other).count(), 1)
        self.assertEqual(Vote.objects.filter(user=self.third).count(), 1)

    def test_vote_is_checked(self):
        self.start(self.beach)
        self.assertEqual(self.vote(self.other, {self.park: True}).status_code, 400)
        self.client.force_authenticate(self.other)
        for votes in ([{'attraction': self.beach.pk, 'agree': True}] * 2,
                      [{'attraction': self.beach.pk}], '가'):
            response = self.client.put(self.link, {'votes': votes}, format='json')
            self.assertEqual(response.status_code, 400, votes)
        self.assertFalse(Vote.objects.exists())

    def test_changing_candidates_keeps_opinions(self):
        self.start(self.beach, self.park)
        self.vote(self.other, {self.beach: True, self.park: True})
        data = self.start(self.beach, self.temple).data
        counts = {row['attraction']: row['agree'] for row in data['candidates']}
        self.assertEqual(counts, {self.beach.pk: 1, self.temple.pk: 0})

    def test_results_need_a_companion(self):
        self.start()
        self.vote(self.me, {self.beach: True})
        response = self.apply()
        self.assertEqual(response.status_code, 400)
        self.assertIn('초대 링크', response.data['detail'])
        self.assertEqual(self.wanted(), set())

    def test_results_go_to_wanted_attractions(self):
        kept = Attraction.objects.create(
            destination=self.busan, name='후보가 아닌 곳', category='문화', latitude=35,
            longitude=129, source='Wikidata', source_id='kept',
        )
        self.trip.wanted_attractions.set([kept, self.park])
        LodgingRecommendation.objects.create(
            trip=self.trip, lodging=self.hotel, rank=1, score=80, score_detail={}, ai_reason='',
        )
        self.trip.excluded_attractions.set([self.beach, self.park])  # 일정에서 지웠던 곳
        self.start()
        self.vote(self.me, {self.temple: False})
        self.vote(self.other, {self.beach: True, self.park: False, self.temple: True})
        response = self.apply(self.temple)
        self.assertEqual(response.status_code, 200)
        # 함께 가기로 한 곳은 다시 넣고, 반대한 곳은 계속 뺀다.
        self.assertEqual(list(self.trip.excluded_attractions.all()), [self.park])
        self.assertEqual(set(response.data['chosen']), {self.beach.pk, self.temple.pk})
        # 반대가 많은 곳은 빠지고, 후보가 아니었던 곳은 남는다.
        self.assertEqual(self.wanted(), {kept, self.beach, self.temple})
        self.assertFalse(self.trip.lodging_recommendations.exists())
        # AI 일정의 후보에서 맨 앞에 온다.
        must = {place.pk for place in self.wanted()}
        first = pick_candidates(Trip.objects.get(pk=self.trip.pk), must)[:3]
        self.assertEqual({place.pk for place in first}, must)

    def test_unpicked_ties_are_left_out(self):
        self.trip.wanted_attractions.set([self.temple])
        self.start()
        self.vote(self.other, {self.beach: True})
        self.assertEqual(self.apply().status_code, 200)
        self.assertEqual(self.wanted(), {self.beach})

    def test_only_ties_can_be_picked(self):
        self.start()
        self.vote(self.other, {self.beach: True, self.park: False})
        for place in (self.park, self.beach, self.castle):
            self.assertEqual(self.apply(place).status_code, 409, place)
        self.assertEqual(self.wanted(), set())

    def test_moving_trip_uses_every_city(self):
        TripStay.objects.create(trip=self.trip, order=0, destination=self.busan, nights=1)
        second = TripStay.objects.create(
            trip=self.trip, order=1, destination=self.gyeongju, nights=1,
        )
        self.assertEqual(self.start(self.beach, self.tomb).data['cities'], ['부산', '경주'])
        self.vote(self.other, {self.beach: True, self.tomb: True})
        self.assertEqual(self.apply().status_code, 200)
        self.assertEqual(self.wanted(), {self.beach, self.tomb})
        # 여행 조건을 그대로 다시 저장할 수 있다.
        response = self.client.patch(f'{TRIPS}{self.trip.pk}/', {
            'destination': self.busan.pk, 'wanted_attractions': [self.beach.pk, self.tomb.pk],
        }, format='json')
        self.assertEqual(response.status_code, 200)
        # 묵지 않게 된 도시의 후보는 보여 주지 않는다.
        second.delete()
        rows = self.client.get(self.url).data['candidates']
        self.assertEqual([row['attraction'] for row in rows], [self.beach.pk])

    def test_end_closes_link(self):
        self.start()
        link = self.link
        self.vote(self.other, {self.beach: True})
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(self.client.get(link).status_code, 404)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertFalse(Vote.objects.exists())
        # 다시 시작하면 새 링크가 생긴다.
        self.start()
        self.assertNotEqual(self.link, link)

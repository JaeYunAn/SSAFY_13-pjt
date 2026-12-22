from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

from community.models import Post
from trips.models import ScheduleItem, Trip

from .models import Attraction, AttractionLike, Destination


def make_destination(name='부산', country_code='KR', **fields):
    return Destination.objects.create(
        name=name, country_code=country_code, latitude=35.18, longitude=129.07, **fields
    )


def make_attraction(destination, name='해운대해수욕장', **fields):
    values = {
        'category': '자연', 'latitude': 35.15, 'longitude': 129.16,
        'source': 'Wikidata', 'source_id': name, **fields,
    }
    return Attraction.objects.create(destination=destination, name=name, **values)


class ModelTests(TestCase):
    def setUp(self):
        self.busan = make_destination()
        self.beach = make_attraction(self.busan)

    def test_same_source_is_saved_once(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_attraction(self.busan, '이름만 다름', source_id='해운대해수욕장')

    def test_like_is_saved_once(self):
        user = get_user_model().objects.create_user(
            username='traveler', password='trip-test-1234', nickname='여행자'
        )
        AttractionLike.objects.create(user=user, attraction=self.beach)
        with self.assertRaises(IntegrityError), transaction.atomic():
            AttractionLike.objects.create(user=user, attraction=self.beach)

    def test_unknown_values_stay_empty(self):
        for field in ('alert_level', 'daily_cost', 'water', 'toilet', 'internet'):
            self.assertIsNone(getattr(self.busan, field), field)
        self.assertEqual(self.busan.best_months, [])
        self.assertEqual(self.busan.image_url, '')


class DestinationApiTests(TestCase):
    url = '/api/v1/destinations/'

    def setUp(self):
        self.client = APIClient()
        self.busan = make_destination(best_months=[5, 9], alert_level=0)
        self.osaka = make_destination('오사카', 'JP')

    def test_list_without_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(
            dict(response.data['results'][0]),
            {'id': self.busan.id, 'name': '부산', 'country_code': 'KR', 'image_url': ''},
        )

    def test_filter_by_country(self):
        for country in ('JP', 'jp'):
            response = self.client.get(self.url, {'country': country})
            names = [row['name'] for row in response.data['results']]
            self.assertEqual(names, ['오사카'])

    def test_search(self):
        response = self.client.get(self.url, {'q': '부'})
        self.assertEqual([r['name'] for r in response.data['results']], ['부산'])
        response = self.client.get(self.url, {'q': '없는곳'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['results'], [])

    def test_detail(self):
        response = self.client.get(f'{self.url}{self.busan.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], '부산')
        self.assertEqual(response.data['best_months'], [5, 9])
        self.assertEqual(response.data['alert_level'], 0)
        self.assertIsNone(response.data['daily_cost'])

    def test_detail_not_found(self):
        for number in (9999, '9' * 30):
            response = self.client.get(f'{self.url}{number}/')
            self.assertEqual(response.status_code, 404)

    def test_cannot_write(self):
        # 로그인해도 여행지를 만들거나 고칠 수 없다.
        user = get_user_model().objects.create_user(
            username='traveler', password='trip-test-1234', nickname='여행자'
        )
        self.client.force_authenticate(user)
        self.assertEqual(self.client.post(self.url, {}).status_code, 405)
        detail = f'{self.url}{self.busan.id}/'
        self.assertEqual(self.client.delete(detail).status_code, 405)


class AttractionApiTests(TestCase):
    url = '/api/v1/attractions/'

    def setUp(self):
        self.client = APIClient()
        self.busan = make_destination()
        self.osaka = make_destination('오사카', 'JP')
        self.beach = make_attraction(self.busan)
        self.temple = make_attraction(self.busan, '범어사', category='문화')
        self.castle = make_attraction(self.osaka, '오사카성', category='문화')

    def test_popular_destinations_count_all_likes_and_skip_empty_cities(self):
        user = get_user_model().objects.create_user(username='visitor')
        make_destination('서울')
        for place in (self.castle, self.beach, self.temple):
            AttractionLike.objects.create(user=user, attraction=place)
        url = '/api/v1/destinations/'
        result = self.client.get(url, {'order': 'popular'}).data
        self.assertEqual([city['name'] for city in result['results']], ['부산', '오사카'])
        self.assertEqual(self.client.get(url).data['count'], 3)

    def test_detail_shows_each_related_review_once_without_personal_data(self):
        user = get_user_model().objects.create_user(username='visitor', nickname='여행자')
        trip = Trip.objects.create(
            user=user, destination=self.busan, title='비공개여행', purpose='자연', people=1,
            start_date='2026-01-01', end_date='2026-01-02', preferences={'memo': '비공개답변'},
        )
        for day in ('2026-01-01', '2026-01-02'):
            ScheduleItem.objects.create(trip=trip, attraction=self.beach, date=day,
                                        title='산책', start_time='10:00', end_time='11:00')
        Post.objects.create(user=user, trip=trip, category='코스', title='코스', content='내용')
        review = Post.objects.create(user=user, trip=trip, category='후기', title='부산 후기',
                                     content='내용', rating=5)
        response = self.client.get(f'{self.url}{self.beach.pk}/')
        self.assertEqual([r['id'] for r in response.json()['reviews']], [review.pk])
        self.assertEqual(set(response.json()['reviews'][0]), {'id', 'nickname', 'rating', 'title', 'created_at'})
        self.assertEqual(self.client.get(f'{self.url}{self.temple.pk}/').json()['reviews'], [])

    def names(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return [row['name'] for row in response.data['results']]

    def test_list_without_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data['count'], 3)
        row = response.data['results'][0]
        self.assertEqual(row['id'], self.beach.id)
        self.assertEqual(row['name'], '해운대해수욕장')
        self.assertEqual(row['category'], '자연')
        self.assertEqual(row['destination'], self.busan.id)
        self.assertEqual(row['source'], 'Wikidata')

    def test_filters_work_together(self):
        self.assertEqual(
            self.names(destination=self.busan.id), ['해운대해수욕장', '범어사']
        )
        self.assertEqual(self.names(category='문화'), ['범어사', '오사카성'])
        self.assertEqual(
            self.names(destination=self.busan.id, category='문화'), ['범어사']
        )
        self.assertEqual(self.names(q='오사카'), ['오사카성'])
        self.assertEqual(self.names(q='오사카', category='자연'), [])
        self.assertEqual(self.names(country='jp', category='문화'), ['오사카성'])

    def test_domestic_and_overseas_filters_work_with_existing_filters(self):
        paris = make_destination('파리', 'FR')
        make_attraction(paris, '에펠탑')
        self.assertEqual(self.names(region='domestic'), ['해운대해수욕장', '범어사'])
        self.assertEqual(self.names(region='overseas'), ['오사카성', '에펠탑'])
        self.assertEqual(self.names(region='overseas', q='오사카'), ['오사카성'])
        self.assertEqual(self.names(region='domestic', destination=self.osaka.id), [])
        self.assertEqual(self.names(region='overseas', country='KR'), [])
        self.assertEqual(len(self.names(region='')), 4)
        self.assertEqual(self.client.get(self.url, {'region': 'wrong'}).status_code, 400)

    def test_region_is_filtered_before_pagination(self):
        for number in range(25):
            make_attraction(self.busan, f'국내 관광지 {number}')
        for number in range(22):
            make_attraction(self.osaka, f'해외 관광지 {number}')
        first = self.client.get(self.url, {'region': 'overseas'}).data
        second = self.client.get(self.url, {'region': 'overseas', 'page': 2}).data
        self.assertEqual(first['count'], 23)
        self.assertEqual(len(first['results']), 20)
        self.assertEqual(len(second['results']), 3)
        self.assertTrue(all(row['destination'] == self.osaka.id
                            for row in first['results'] + second['results']))

    def test_wrong_destination(self):
        for value in ('부산', '-1', '9' * 30):
            response = self.client.get(self.url, {'destination': value})
            self.assertEqual(response.status_code, 400, value)
            self.assertIn('destination', response.data)
        self.assertEqual(self.names(destination=9999), [])

    def test_pages(self):
        for number in range(30):
            make_attraction(self.osaka, f'가게 {number}', category='쇼핑')
        first = self.client.get(self.url, {'category': '쇼핑'})
        second = self.client.get(self.url, {'category': '쇼핑', 'page': 2})
        self.assertEqual(first.data['count'], 30)
        self.assertEqual(len(first.data['results']), 20)
        self.assertEqual(len(second.data['results']), 10)
        ids = {row['id'] for row in first.data['results'] + second.data['results']}
        self.assertEqual(len(ids), 30)
        no_page = self.client.get(self.url, {'category': '쇼핑', 'page': 9})
        self.assertEqual(no_page.status_code, 404)

    def test_detail_without_login(self):
        response = self.client.get(f'{self.url}{self.beach.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['name'], '해운대해수욕장')
        self.assertEqual(response.data['latitude'], 35.15)
        self.assertEqual(response.data['source'], 'Wikidata')
        self.assertEqual(response.data['open_hours'], '')
        self.assertIs(response.data['liked'], False)

    def test_detail_shows_only_my_like(self):
        users = get_user_model().objects
        me = users.create_user(username='me', password='trip-test-1234', nickname='나')
        other = users.create_user(
            username='other', password='trip-test-1234', nickname='남'
        )
        AttractionLike.objects.create(user=me, attraction=self.beach)

        self.client.force_authenticate(me)
        self.assertIs(self.client.get(f'{self.url}{self.beach.id}/').data['liked'], True)
        self.assertIs(
            self.client.get(f'{self.url}{self.temple.id}/').data['liked'], False
        )
        self.client.force_authenticate(other)
        self.assertIs(
            self.client.get(f'{self.url}{self.beach.id}/').data['liked'], False
        )

    def test_detail_not_found(self):
        self.assertEqual(self.client.get(f'{self.url}9999/').status_code, 404)

    def test_like_endpoints_require_login(self):
        like_url = f'{self.url}{self.beach.id}/likes/'
        self.assertEqual(self.client.post(like_url).status_code, 401)
        self.assertEqual(self.client.delete(like_url).status_code, 401)
        self.assertEqual(self.client.get('/api/v1/accounts/me/likes/').status_code, 401)

    def test_like_lifecycle_is_scoped_to_the_current_user(self):
        users = get_user_model().objects
        me = users.create_user(username='me', nickname='나')
        other = users.create_user(username='other', nickname='남')
        AttractionLike.objects.create(user=other, attraction=self.beach)
        self.client.force_authenticate(me)
        like_url = f'{self.url}{self.beach.id}/likes/'
        list_url = '/api/v1/accounts/me/likes/'

        self.assertEqual(self.client.get(list_url).data['count'], 0)
        for expected_status in (201, 200):
            response = self.client.post(like_url)
            self.assertEqual(response.status_code, expected_status)
            self.assertEqual(response.data, {'attraction': self.beach.id, 'liked': True})
        results = self.client.get(list_url).data['results']
        self.assertEqual([row['id'] for row in results], [self.beach.id])
        self.assertIs(self.client.get(f'{self.url}{self.beach.id}/').data['liked'], True)

        self.assertEqual(self.client.delete(like_url).status_code, 204)
        self.assertEqual(self.client.delete(like_url).status_code, 204)
        self.assertEqual(self.client.get(list_url).data['count'], 0)
        self.assertTrue(AttractionLike.objects.filter(user=other, attraction=self.beach).exists())
        self.assertEqual(self.client.post(f'{self.url}9999/likes/').status_code, 404)
        self.assertEqual(self.client.delete(f'{self.url}9999/likes/').status_code, 404)

    def test_my_likes_can_be_filtered_by_region(self):
        users = get_user_model().objects
        me = users.create_user(username='me')
        other = users.create_user(username='other')
        AttractionLike.objects.create(user=me, attraction=self.beach)
        AttractionLike.objects.create(user=me, attraction=self.castle)
        AttractionLike.objects.create(user=other, attraction=self.temple)
        self.client.force_authenticate(me)
        url = '/api/v1/accounts/me/likes/'
        for region, place in [('domestic', self.beach), ('overseas', self.castle)]:
            response = self.client.get(url, {'region': region})
            self.assertEqual(response.status_code, 200)
            self.assertEqual([row['id'] for row in response.data['results']], [place.id])
        self.assertEqual(self.client.get(url).data['count'], 2)

"""국경을 넘어 함께 다니는 지역(홍콩·마카오, 유럽) 테스트. AI는 부르지 않는다."""
import math
from datetime import date

from places.nearby import ABROAD_KM, nearby_destinations, region_codes, stay_km

from .companions import companions_for
from .tests import TRIPS, TripTestCase


class RegionTests(TripTestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        place = cls.city
        cls.hongkong = place('홍콩', '문화', country_code='HK', latitude=22.2783, longitude=114.1586)
        cls.macau = place('마카오', '문화', country_code='MO', latitude=22.19, longitude=113.5381)
        cls.beijing = place('베이징', '문화', country_code='CN', latitude=39.904, longitude=116.4075)
        # 파리에서 리옹 약 390km(같은 나라), 런던 약 340km, 로마 약 1,100km, 아테네 약 2,100km
        cls.paris = place('파리', '문화', country_code='FR', latitude=48.8566, longitude=2.3522)
        cls.lyon = place('리옹', '문화', country_code='FR', latitude=45.764, longitude=4.8357)
        cls.london = place('런던', '문화', country_code='GB', latitude=51.5074, longitude=-0.1278)
        cls.rome = place('로마', '문화', country_code='IT', latitude=41.9028, longitude=12.4964)
        cls.athens = place('아테네', '문화', country_code='GR', latitude=37.9838, longitude=23.7275)
        cls.istanbul = place('이스탄불', '문화', country_code='TR', latitude=41.0082, longitude=28.9784)

    def names(self, found):
        return [city.name for _, city in found]

    def test_regions(self):
        self.assertEqual(region_codes('HK'), {'HK', 'MO'})
        self.assertTrue({'FR', 'GB', 'IT', 'GR', 'CH'} <= region_codes('FR'))
        self.assertEqual(region_codes('KR'), {'KR'})
        self.assertEqual(region_codes('TR'), {'TR'})

    def test_distance_limit_follows_nights(self):
        self.assertEqual([stay_km(n, abroad=True) for n in (3, 6, 7, 20)], [500, 1000, 1500, 1500])
        self.assertEqual(stay_km(7), math.inf)
        self.assertEqual(ABROAD_KM, 1500)

    def test_nearby_crosses_border_in_region(self):
        # 홍콩에서 마카오는 약 65km라 근교 당일치기 도시다. 베이징은 다른 지역이다.
        self.assertEqual(self.names(nearby_destinations(self.hongkong)), ['마카오'])
        self.assertEqual(self.names(nearby_destinations(self.macau)), ['홍콩'])
        self.assertEqual(self.names(nearby_destinations(self.paris)), [])
        # 같은 나라는 km, 다른 나라는 abroad_km로 자른다. 튀르키예는 유럽으로 묶지 않는다.
        self.assertEqual(
            self.names(nearby_destinations(self.paris, math.inf, 500)), ['런던', '리옹']
        )
        self.assertEqual(
            self.names(nearby_destinations(self.paris, math.inf, 1500)), ['런던', '리옹', '로마']
        )
        self.assertNotIn('이스탄불', self.names(nearby_destinations(self.athens, math.inf)))

    def test_stay_city_list_uses_nights(self):
        def cities(query=''):
            response = self.client.get(f'/api/v1/destinations/{self.paris.pk}/{query}')
            return [(row['name'], row['country_code']) for row in response.data['country_cities']]

        self.assertEqual(cities('?nights=3'), [('런던', 'GB'), ('리옹', 'FR')])
        self.assertEqual(cities('?nights=7'), [('런던', 'GB'), ('리옹', 'FR'), ('로마', 'IT')])
        # 박 수를 모르면 지역 전체
        self.assertEqual([name for name, _ in cities()], ['런던', '리옹', '로마', '아테네'])
        self.assertEqual(cities('?nights=abc'), cities())
        response = self.client.get(f'/api/v1/destinations/{self.hongkong.pk}/?nights=12')
        self.assertEqual(
            [(row['name'], row['distance_km']) for row in response.data['country_cities']],
            [('마카오', 65)],
        )
        self.assertEqual([row['name'] for row in response.data['nearby']], ['마카오'])

    def put_stays(self, main, nights, *stays):
        trip = self.trip(destination=main, end_date=date(2027, 1, 10 + nights))
        return self.client.put(
            f'{TRIPS}{trip.pk}/stays/',
            {'stays': [{'destination': city.pk, 'nights': n} for city, n in stays]},
            format='json',
        )

    def test_stays_cross_border_by_distance_and_nights(self):
        ok = self.put_stays(self.hongkong, 12, (self.hongkong, 9), (self.macau, 3))
        self.assertEqual(ok.status_code, 200, ok.data)
        self.assertEqual([row['destination_name'] for row in ok.data], ['홍콩', '마카오'])
        ok = self.put_stays(self.paris, 3, (self.paris, 2), (self.london, 1))
        self.assertEqual(ok.status_code, 200, ok.data)

        far = self.put_stays(self.paris, 3, (self.paris, 2), (self.rome, 1))
        self.assertEqual(far.status_code, 400)
        self.assertIn('3박 여행에는 너무 멉니다', far.data['stays'][0])
        self.assertIn('500km 안', far.data['stays'][0])
        ok = self.put_stays(self.paris, 7, (self.paris, 4), (self.rome, 3))
        self.assertEqual(ok.status_code, 200, ok.data)
        far = self.put_stays(self.paris, 10, (self.paris, 7), (self.athens, 3))
        self.assertIn('1,500km 안', far.data['stays'][0])

        for main, other in ((self.athens, self.istanbul), (self.hongkong, self.beijing)):
            other_region = self.put_stays(main, 4, (main, 2), (other, 2))
            self.assertEqual(other_region.status_code, 400)
            self.assertIn('같은 나라의 여행지만', other_region.data['stays'][0])

    def test_companions_cross_border(self):
        def companions(main, answer, nights):
            trip = self.trip(
                destination=main, end_date=date(2027, 1, 10 + nights),
                preferences={'day_trip': answer},
            )
            cities = [self.hongkong, self.macau, self.beijing, self.paris, self.lyon,
                      self.london, self.rome, self.athens, self.istanbul]
            ranked = [{'destination': city, 'total': 80} for city in cities]
            found = companions_for(trip, main, ranked, {city.pk: 3 for city in cities})
            return [(city['name'], city['country_code']) for city in found]

        self.assertEqual(companions(self.hongkong, '넣기', 4), [('마카오', 'MO')])
        self.assertEqual(companions(self.hongkong, '숙소 옮기기', 12), [('마카오', 'MO')])
        # 파리 3박은 500km 안(런던, 리옹), 7박이면 로마까지. 아테네(약 2,100km)는 넣지 않는다.
        self.assertEqual(companions(self.paris, '숙소 옮기기', 3), [('런던', 'GB'), ('리옹', 'FR')])
        self.assertEqual(
            companions(self.paris, '숙소 옮기기', 7), [('런던', 'GB'), ('리옹', 'FR'), ('로마', 'IT')]
        )

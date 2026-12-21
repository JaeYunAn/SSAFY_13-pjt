"""새로 넣을 만한 여행지 후보를 찾아 places/data/city_candidates.json에 적는다. Key가 필요 없다.

    python manage.py find_cities                   지금 있는 나라 전부 (2시간쯤)
    python manage.py find_cities --countries TR JP 고른 나라만
    python manage.py find_cities --min 10 --top 20 관광지 10곳 이상, 나라마다 20곳까지 세기

후보를 보고 고른 도시만 places/collectors/cities.py에 넣고, 수집 명령에 --only를 붙여 모은다.
규칙은 places/collectors/candidates.py 맨 위에 있다.
"""
from django.core.management.base import BaseCommand

from places.collectors import candidates
from places.collectors.common import PlaceBook


class Command(BaseCommand):
    help = '한국어 관광지가 충분한 여행지 후보를 Wikidata에서 찾습니다.'

    def add_arguments(self, parser):
        parser.add_argument('--countries', nargs='+', metavar='나라 코드', help='예: TR JP')
        parser.add_argument('--min', type=int, default=candidates.MIN_SIGHTS, help='관광지 수')
        parser.add_argument('--top', type=int, default=candidates.TOP, help='나라마다 세어 볼 도시 수')

    def handle(self, *args, **options):
        countries = [code.upper() for code in options['countries'] or []]
        found = candidates.find(
            PlaceBook(), self.stdout.write, countries or None, options['min'], options['top'],
        )
        total = sum(len(cities) for cities in found.values())
        self.stdout.write(f'후보 {total}곳을 places/data/city_candidates.json에 적었습니다.')
        for code, cities in found.items():
            for city in cities:
                self.stdout.write(f'  {city["cities_py"]}  # 관광지 {city["sights"]}곳')

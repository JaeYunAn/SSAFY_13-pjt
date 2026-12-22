"""여행지와 관광지를 모아 places/fixtures/places.json에 저장한다.

    python manage.py collect_places wikidata    국내외 여행지와 관광지 (Key 필요 없음)
    python manage.py collect_places worldbank   나라별 물·화장실·인터넷 (Key 필요 없음)
    python manage.py collect_places climate     여행하기 좋은 달 (Key 필요 없음)
    python manage.py collect_places costs       하루 경비 (Key 필요 없음)
    python manage.py collect_places tourapi     국내 관광지 (Key 필요)
    python manage.py collect_places alerts      나라별 여행경보 (Key 필요)
    python manage.py collect_places hours       영업시간이 빈 국내 관광지 (Key 필요)
    python manage.py collect_places photos      사진 없는 관광지의 사진 (국내는 Key 필요)
    python manage.py collect_places picked      사람이 골라 더한 관광지만 (Key 필요 없음)

모은 뒤 python manage.py loaddata places 를 실행하면 DB에 들어간다.
--only 셀축 파묵칼레 처럼 여행지 이름을 붙이면 그 여행지만 모으고 다른 여행지는 그대로 둔다.
places/collectors/cities.py에 도시를 새로 넣었을 때 쓴다.
"""
from django.core.management.base import BaseCommand, CommandError

from places.collectors import (
    climate, photos, public_data, travel_costs, wikidata, worldbank,
)
from places.collectors.cities import CITIES
from places.collectors.common import CollectError, KeyMissing, PlaceBook

COLLECTORS = {
    'wikidata': wikidata.collect,
    'worldbank': worldbank.collect,
    'climate': climate.collect,
    'costs': travel_costs.collect,
    'tourapi': public_data.collect_tour,
    'alerts': public_data.collect_alerts,
    'hours': public_data.collect_hours,
    'photos': photos.collect,
    'picked': wikidata.collect_picked,
}
GOAL = 500


class Command(BaseCommand):
    help = '여행지와 관광지 데이터를 모아 fixture 파일로 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('source', choices=COLLECTORS, help='데이터를 모을 곳')
        parser.add_argument('--only', nargs='+', metavar='여행지', help='이 여행지만 모은다')

    def handle(self, *args, **options):
        book = PlaceBook(only=options['only'])
        known = {city[0] for city in CITIES} | {
            row['fields']['name'] for row in book.destinations
        }
        if unknown := book.only - known:
            raise CommandError(
                f'모르는 여행지: {", ".join(sorted(unknown))}. '
                'places/collectors/cities.py에 먼저 넣으세요.'
            )
        try:
            counts = COLLECTORS[options['source']](book, self.stdout.write)
        except KeyMissing as error:
            self.stdout.write(str(error))
            return
        except CollectError as error:
            raise CommandError(f'{error}\nfixture 파일은 바꾸지 않았습니다.')
        book.save()

        if counts:
            self.stdout.write(', '.join(f'{k} {v}개' for k, v in counts.items()))
        total = len(book.attractions)
        self.stdout.write(
            f'저장했습니다: 여행지 {len(book.destinations)}곳, 관광지 {total}곳'
        )
        if total < GOAL:
            self.stdout.write(
                f'관광지가 {GOAL}곳보다 적습니다. '
                'places/collectors/cities.py에 도시를 추가하고 다시 실행하세요.'
            )

"""숙소를 모아 places/fixtures/lodgings.json에 저장한다.

    python manage.py collect_lodgings korea     국내 숙소 (Key 필요)
    python manage.py collect_lodgings world     해외 숙소 (Key 필요 없음)
    python manage.py collect_lodgings nearby    숙소 주변 시설까지의 거리 (Key 필요 없음)

모은 뒤 python manage.py loaddata places lodgings 를 실행하면 DB에 들어간다.
"""
from django.core.management.base import BaseCommand, CommandError

from places.collectors import lodgings
from places.collectors.common import CollectError, KeyMissing

COLLECTORS = {
    'korea': lodgings.collect_korea,
    'world': lodgings.collect_world,
    'nearby': lodgings.collect_nearby,
}


class Command(BaseCommand):
    help = '숙소 데이터를 모아 fixture 파일로 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('source', choices=COLLECTORS, help='모을 데이터')

    def handle(self, *args, **options):
        book = lodgings.LodgingBook()
        try:
            COLLECTORS[options['source']](book, self.stdout.write)
        except KeyMissing as error:
            self.stdout.write(str(error))
            return
        except CollectError as error:
            raise CommandError(f'{error}\n그 전까지 모은 숙소는 저장했습니다.')
        self.stdout.write(f'저장했습니다: 숙소 {len(book.rows)}곳')

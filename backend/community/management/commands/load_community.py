import json
from collections import defaultdict
from pathlib import Path

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError, call_command
from django.db import transaction

from places.models import Attraction


class Command(BaseCommand):
    help = '기존 데이터와 번호가 겹치지 않을 때만 커뮤니티 예시를 추가합니다.'

    @transaction.atomic
    def handle(self, *args, **options):
        path = Path(apps.get_app_config('community').path) / 'fixtures' / 'community.json'
        rows = json.loads(path.read_text(encoding='utf-8'))
        ids = defaultdict(list)
        usernames = []
        places = {}
        for row in rows:
            model, fields = row['model'], row['fields']
            ids[model].append(row['pk'])
            if model == 'accounts.user':
                usernames.append(fields['username'])
            elif model == 'trips.scheduleitem':
                places[fields['attraction']] = fields['title']

        for label, keys in ids.items():
            if apps.get_model(label).objects.filter(pk__in=keys).exists():
                raise CommandError(f'{label}에 예시 번호가 이미 있습니다. 덮어쓰지 않고 중단합니다.')
        if get_user_model().objects.filter(username__in=usernames).exists():
            raise CommandError('예시 회원 아이디가 이미 있습니다. 덮어쓰지 않고 중단합니다.')
        existing = Attraction.objects.filter(pk__in=places).values_list('pk', 'name')
        if dict(existing) != places:
            raise CommandError('관광지 번호와 이름을 확인하세요. 빈 DB에는 먼저 loaddata places를 실행하세요.')

        call_command('loaddata', str(path), verbosity=options['verbosity'], stdout=self.stdout)

"""NASA POWER의 하루 날씨로 여행하기 좋은 달을 고른다. Key가 필요 없다.

날씨 점수는 도시 여행용 휴가 기후 지수(HCI:Urban)로 계산한다.
Scott 외(2016), https://doi.org/10.3390/atmos7060080 (CC BY 4.0)의 식 2와 표 3~6이다.
"""
import json
import time
from datetime import date

from .common import APP_DIR, CollectError, fetch_json, load_record

URL = 'https://power.larc.nasa.gov/api/temporal/daily/point'
YEARS = (2001, 2025)  # 25년 평균
WAIT_SECONDS = 1      # 무료 서버이므로 여행지마다 쉬었다가 부른다.
GOOD_SCORE = 70       # 논문에서 "매우 좋음(Very good)"인 점수
HOT_LIMIT = 35        # 최고 기온의 평균이 이보다 높은 달은 뺀다. 기상청 폭염경보 기준(℃)이다.

# 하루 최고 기온(℃), 평균 습도(%), 강수량(mm), 구름(%), 바람(m/s)
WEATHER = ('T2M_MAX', 'RH2M', 'PRECTOTCORR', 'CLOUD_AMT', 'WS10M')

# 점수표: (이 값 이하, 점수). 마지막 값보다 크면 맨 끝의 점수를 쓴다.
HEAT_BANDS = (
    (-6, 1), (-1, 2), (6, 3), (10, 4), (14, 5), (17, 6), (19, 7), (22, 9), (25, 10),
    (26, 9), (28, 8), (30, 7), (32, 6), (34, 5), (36, 4), (38, 2),
), 0
CLOUD_BANDS = (
    (0, 8), (10, 9), (20, 10), (30, 9), (40, 8), (50, 7), (60, 6), (70, 5),
    (80, 4), (90, 3), (99, 2),
), 1
RAIN_BANDS = ((0, 10), (2.99, 9), (5.99, 8), (8.99, 5), (12, 2), (25, 0)), -1
WIND_BANDS = ((0, 8), (9, 10), (19, 9), (29, 8), (39, 6), (49, 3), (70, 0)), -10

# 여행지 모델에는 달마다의 점수를 적을 칸이 없어서 이 파일에 남긴다.
RECORD_PATH = APP_DIR / 'data' / 'climate.json'


def collect(book, log, record_path=RECORD_PATH):
    """여행지마다 여행하기 좋은 달을 넣는다.

    일부 여행지만 모으면 다른 여행지의 기록은 그대로 두고, 더한 여행지와 날짜를 added에 적는다.
    """
    version = ''
    saved = load_record(record_path) if book.only else {}
    scores = dict(saved.get('scores', {}))
    added = []
    for number, row in enumerate(book.targets()):
        if number:
            time.sleep(WAIT_SECONDS)
        fields = row['fields']
        version, days = _load(fields['latitude'], fields['longitude'])
        monthly, highs = monthly_weather(days)
        fields['best_months'] = best_months(monthly, highs)
        name = f'{fields["name"]}({fields["country_code"]})'
        scores[name] = ' '.join(str(score) for score in monthly)
        added.append(name)
        log(f'{name}: {", ".join(map(str, fields["best_months"]))}월')

    today = date.today().isoformat()
    record = {
        'source': 'NASA POWER',
        'url': 'https://power.larc.nasa.gov',
        'version': saved.get('version', version),
        'collected_on': saved.get('collected_on', today),
        'years': f'{YEARS[0]}~{YEARS[1]}',
        'method': 'HCI:Urban, Scott et al. 2016, https://doi.org/10.3390/atmos7060080',
        'good_score': GOOD_SCORE,
        'hot_limit': HOT_LIMIT,
        'scores': scores,  # 1월부터 12월까지의 점수
    }
    if saved:
        record['added'] = [
            *saved.get('added', []),
            {'collected_on': today, 'version': version, 'names': added},
        ]
    record_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record, ensure_ascii=False, indent=2)
    record_path.write_text(text + '\n', encoding='utf-8', newline='\n')


def best_months(monthly, highs):
    """날씨가 매우 좋은 달. 한 달도 없으면 점수가 가장 높은 달"""
    scores = {
        month: score
        for month, (score, high) in enumerate(zip(monthly, highs), 1)
        if high < HOT_LIMIT
    }
    limit = min(GOOD_SCORE, max(scores.values(), default=0))
    return [month for month, score in scores.items() if score >= limit]


def monthly_weather(days):
    """1월부터 12월까지, 그 달의 (하루 점수의 평균, 최고 기온의 평균)"""
    groups = {month: [] for month in range(1, 13)}
    for day, weather in days:
        groups[int(day[4:6])].append((day_score(*weather), weather[0]))
    if not all(groups.values()):
        raise CollectError('NASA POWER 자료에 날씨가 없는 달이 있습니다.')
    averages = [
        [sum(values) / len(values) for values in zip(*group)]
        for group in groups.values()
    ]
    return [round(score) for score, _ in averages], [high for _, high in averages]


def day_score(temperature, humidity, rain, cloud, wind):
    """하루 날씨의 점수. 100점에 가까울수록 여행하기 좋다."""
    # 실효온도(Houghten 1923). 건조할수록 더위와 추위를 덜 느낀다.
    feels = temperature - 0.4 * (temperature - 10) * (1 - humidity / 100)
    return (
        4 * _rate(round(feels), HEAT_BANDS)
        + 2 * _rate(round(cloud), CLOUD_BANDS)
        + 3 * _rate(rain, RAIN_BANDS)
        + _rate(round(wind * 3.6), WIND_BANDS)  # m/s → km/h
    )


def _rate(value, table):
    bands, last = table
    return next((score for limit, score in bands if value <= limit), last)


def _load(latitude, longitude):
    """(자료의 버전, [(날짜, 하루 날씨)])"""
    data = fetch_json(URL, {
        'parameters': ','.join(WEATHER), 'community': 'AG',
        'latitude': latitude, 'longitude': longitude,
        'start': f'{YEARS[0]}0101', 'end': f'{YEARS[1]}1231', 'format': 'JSON',
    })
    try:
        values = [data['properties']['parameter'][name] for name in WEATHER]
        empty = data['header']['fill_value']
        api = data['header']['api']
        days = [(day, [value[day] for value in values]) for day in values[0]]
        version = f'{api["name"]} {api["version"]}'
    except (KeyError, TypeError):
        raise CollectError('NASA POWER 응답 모양이 예상과 다릅니다.')
    # 관측하지 못한 날은 뺀다.
    return version, [(day, weather) for day, weather in days if empty not in weather]

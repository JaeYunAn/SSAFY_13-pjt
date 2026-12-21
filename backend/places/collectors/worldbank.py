"""World Bank에서 나라별 물·화장실·인터넷 지표를 모은다. Key가 필요 없다 (CC BY 4.0)."""
import json

from .common import APP_DIR, CollectError, fetch_json, load_record

SOURCE = 'World Bank'
URL = 'https://api.worldbank.org/v2/country/all/indicator/{code}'

# 필드 이름 → (지표 코드, 설명)
INDICATORS = {
    'water': ('SH.H2O.SMDW.ZS', '안전하게 관리되는 식수를 쓰는 인구 비율(%)'),
    'toilet': ('SH.STA.SMSS.ZS', '안전하게 관리되는 위생 시설을 쓰는 인구 비율(%)'),
    'internet': ('IT.NET.USER.ZS', '인터넷을 쓰는 인구 비율(%)'),
}

# 여행지 모델에는 기준 연도를 적을 칸이 없어서 출처와 연도를 이 파일에 남긴다.
RECORD_PATH = APP_DIR / 'data' / 'indicators.json'


def collect(book, log, record_path=RECORD_PATH):
    """여행지마다 나라의 지표를 넣고, 지표가 없는 나라를 알려 준다.

    일부 여행지만 모으면 이미 기록한 나라는 그 값을 쓴다. 같은 나라의 다른 도시와
    값이 달라지지 않게 하기 위해서다.
    """
    targets = book.targets()
    codes = sorted({row['fields']['country_code'] for row in targets})
    saved = load_record(record_path).get('indicators', {}) if book.only else {}
    record = {'source': SOURCE, 'license': 'CC BY 4.0', 'indicators': {}}
    for field, (code, label) in INDICATORS.items():
        recorded = saved.get(field, {}).get('countries', {})
        values = {**load_latest(code), **recorded}
        countries = {**recorded, **{c: values[c] for c in codes if c in values}}
        record['indicators'][field] = {
            'code': code, 'label': label, 'countries': countries,
        }
        for row in targets:
            found = values.get(row['fields']['country_code'])
            row['fields'][field] = round(found['value']) if found else None
        missing = [c for c in codes if c not in values]
        log(f'{label}: {len(countries)}개 나라, 자료 없음 {missing or "없음"}')

    record_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record, ensure_ascii=False, indent=2)
    record_path.write_text(text + '\n', encoding='utf-8', newline='\n')


def load_latest(code):
    """나라마다 값이 있는 가장 최근 연도의 지표"""
    data = fetch_json(
        URL.format(code=code), {'format': 'json', 'per_page': 400, 'mrnev': 1}
    )
    try:
        return {
            row['country']['id']: {'value': row['value'], 'year': int(row['date'])}
            for row in data[1] if row['value'] is not None
        }
    except (KeyError, IndexError, TypeError, ValueError):
        raise CollectError('World Bank 응답 모양이 예상과 다릅니다.')

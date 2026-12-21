"""「공무원 여비 규정」으로 여행지별 하루 경비를 정한다. Key가 필요 없다.

하루 경비 = 일비(현지 교통비 등) + 숙박비 상한액 + 식비. 한 사람 기준이며,
항공권이나 기차표처럼 여행지까지 가는 교통비는 들어 있지 않다.
일반 공무원에게 적용하는 "제2호" 금액을 쓴다. 법령은 저작권 보호를 받지 않는다(저작권법 제7조).

규정이 바뀌면 https://www.law.go.kr/법령/공무원여비규정 의 별표 2와 별표 4를 보고
아래 금액과 등급을 고친 뒤 수집 명령을 다시 실행한다.
"""
import json

from .common import APP_DIR, CollectError, load_record
from .worldbank import load_latest

LAW = '공무원 여비 규정 (대통령령 제36728호, 2026-10-02 시행)'
CHECKED_ON = '2026-12-11'

# 별표 2 국내 여비 지급표 (원)
KOREA_DAILY = 25_000
KOREA_MEAL = 25_000
KOREA_LODGING = 70_000
KOREA_CITY_LODGING = {
    '서울': 100_000,
    # 광역시. 강화는 인천광역시에 있고, 광주는 비고 5에 따라 광역시로 본다.
    '부산': 80_000, '대구': 80_000, '인천': 80_000, '강화': 80_000,
    '광주': 80_000, '대전': 80_000, '울산': 80_000,
}

# 별표 4 국외 여비 지급표 (미국 달러): 등급 → (일비, 숙박비, 식비)
GRADE_COSTS = {
    '가': (30, 176, 81), '나': (30, 137, 59), '다': (30, 106, 44), '라': (30, 81, 37),
}
CITY_GRADES = {
    '도쿄': '가', '뉴욕': '가', '런던': '가', '로스앤젤레스': '가', '샌프란시스코': '가',
    '워싱턴 D.C.': '가', '파리': '가', '홍콩': '가', '싱가포르': '가', '베이징': '나',
}
COUNTRY_GRADES = {
    'JP': '나', 'TW': '나', 'AU': '나', 'US': '나', 'CA': '나', 'AE': '나',
    'GR': '나', 'NL': '나', 'DE': '나', 'CH': '나', 'ES': '나', 'GB': '나',
    'AT': '나', 'IT': '나', 'PT': '나', 'FR': '나', 'HU': '나',
    'NZ': '다', 'MY': '다', 'ID': '다', 'CN': '다', 'TH': '다', 'TR': '다', 'CZ': '다',
    'MO': '다',  # 표에 없어서 중국의 등급을 쓴다.
    'VN': '라', 'KH': '라', 'PH': '라',
}

EXCHANGE_CODE = 'PA.NUS.FCRF'  # World Bank의 1달러당 원 (그해 평균)
ROUND_TO = 1000                # 하루 경비는 천 원 단위로 적는다.

# 여행지 모델에는 기준을 적을 칸이 없어서 이 파일에 남긴다.
RECORD_PATH = APP_DIR / 'data' / 'travel_costs.json'


def collect(book, log, record_path=RECORD_PATH):
    """여행지마다 하루 경비를 넣고, 등급을 모르는 여행지를 알려 준다.

    일부 여행지만 모으면 다른 여행지와 같은 환율(기록한 값)로 계산한다.
    """
    saved = load_record(record_path).get('exchange_rate') if book.only else None
    exchange = saved or load_latest(EXCHANGE_CODE).get('KR')
    if not exchange:
        raise CollectError('World Bank 자료에 원화 환율이 없습니다.')

    unknown = []
    for row in book.targets():
        fields = row['fields']
        cost = daily_cost(fields['name'], fields['country_code'], exchange['value'])
        fields['daily_cost'] = cost
        if cost is None:
            unknown.append(f'{fields["name"]}({fields["country_code"]})')
    log(f'환율 1달러 {exchange["value"]:,.0f}원 ({exchange["year"]}년 평균)')
    log(f'등급을 확인할 여행지: {", ".join(unknown) or "없음"}')

    record = {
        'source': LAW,
        'url': 'https://www.law.go.kr/법령/공무원여비규정',
        'checked_on': CHECKED_ON,
        'includes': '한 사람의 하루 일비·숙박비 상한액·식비. 여행지까지 가는 교통비는 빠짐',
        'exchange_rate': {
            'source': 'World Bank', 'license': 'CC BY 4.0', 'code': EXCHANGE_CODE,
            **exchange,
        },
    }
    record_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(record, ensure_ascii=False, indent=2)
    record_path.write_text(text + '\n', encoding='utf-8', newline='\n')


def daily_cost(name, country_code, won_per_dollar):
    """한 사람의 하루 경비(원). 등급을 모르면 None"""
    if country_code == 'KR':
        lodging = KOREA_CITY_LODGING.get(name, KOREA_LODGING)
        return KOREA_DAILY + lodging + KOREA_MEAL
    grade = CITY_GRADES.get(name) or COUNTRY_GRADES.get(country_code)
    if grade is None:
        return None
    return round(sum(GRADE_COSTS[grade]) * won_per_dollar / ROUND_TO) * ROUND_TO

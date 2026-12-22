"""두 곳 사이의 이동 방법과 걸리는 시간. 기준은 docs/spec.md 5번의 "이동 방법"에 있다.

국내 대중교통은 ODsay, 국내 택시는 네이버 Directions 5로 알아본다. Key가 없거나 실패하면
직선거리로 추정하고 "추정"이라고 표시한다. 해외 경로는 화면에서 구글 지도로 구한다.

ODsay는 무료로 하루 30번만 부를 수 있고, 약관(4.5.10)상 결과를 동의 없이 저장하면 안 된다.
그래서 결과를 저장하는 대신 어차피 쓰지 않을 구간은 부르지 않는다.
"""
import http.client
import json
import logging
import math
import os
import urllib.error
import urllib.parse
import urllib.request

from places.collectors.common import distance_km

logger = logging.getLogger(__name__)

MODES = ['walk', 'bicycle', 'transit', 'taxi']
DETOUR = 1.3  # 실제 길은 직선보다 이만큼 길다고 본다.
SPEEDS = {'walk': 4, 'bicycle': 12, 'transit': 20, 'taxi': 25}  # 추정에 쓰는 시속(km)
WAIT_MINUTES = {'transit': 10, 'taxi': 5}  # 기다리는 시간
# 먼 곳은 도시 안 속도로 보면 너무 오래 걸린다. 고속버스·기차(택시·렌터카는 고속도로)로 가는 시간과
# 비교해 짧은 쪽을 쓴다. (시속 km, 터미널·역까지 가고 기다리는 분). 100km쯤까지는 앞의 값이,
# 더 멀면(숙소를 옮기는 날) 뒤의 값이 짧다.
INTERCITY = {'transit': ((60, 40), (150, 110)), 'taxi': ((70, 25), (90, 45))}
# 아주 먼 곳은 비행기가 짧다(대중교통만, 약 300km부터). 공항까지 오가고 수속하고 기다리는 시간을 4시간으로 본다.
FLIGHT = (900, 240)
FLIGHT_DETAIL = '비행기'  # 화면(routeChoice.js)이 이 글자로 비행기 추정임을 안다.
FLIGHT_NOTE = '먼 거리라 비행기로 가는 시간(공항 오가기·수속 4시간 포함)으로 어림잡았습니다.'
# ODsay의 도시 사이 경로(기차·고속버스·시외버스·비행기)는 역·터미널 사이 시간만 준다.
STATION_MINUTES = 60
STATION_NOTE = f'역·터미널까지 오가는 시간 {STATION_MINUTES}분(추정)을 더했습니다.'
INTERCITY_LINES = {4: '기차', 5: '고속버스', 6: '시외버스', 7: '비행기'}
TAXI_SEATS = 4
TIMEOUT_SECONDS = 10
# 설문에 답하지 않았을 때 한 번에 걷는 시간(분). 화면의 routeChoice.js와 같은 값이다.
DEFAULT_WALK_LIMIT = 15

ODSAY_URL = 'https://api.odsay.com/v1/api/searchPubTransPathT'
NAVER_URL = 'https://maps.apigw.ntruss.com/map-direction/v1/driving'
ODSAY_TOO_CLOSE = '-98'  # 출발지와 도착지가 700m 안
ODSAY_MIN_KM = 0.7  # ODsay는 이보다 가까우면 경로를 주지 않는다.
TOO_CLOSE_NOTE = '700m 안이라 대중교통 경로가 없습니다.'
WALKABLE_NOTE = '걸어서 갈 거리라 대중교통은 조회하지 않았습니다.'


class RouteError(Exception):
    """경로를 받지 못했을 때. 메시지를 화면에 보여 준다."""


class KeyMissing(RouteError):
    """Key가 없을 때"""


def _minutes(km, speed, extra):
    return km * DETOUR / speed * 60 + extra


def _ground_minutes(mode, km):
    return min([
        _minutes(km, SPEEDS[mode], WAIT_MINUTES.get(mode, 0)),
        *(_minutes(km, speed, extra) for speed, extra in INTERCITY.get(mode, ())),
    ])


def by_air(mode, km):
    """대중교통 추정에서 비행기가 기차·버스보다 빠른지"""
    return mode == 'transit' and _minutes(km, *FLIGHT) < _ground_minutes(mode, km)


def estimate_minutes(mode, km):
    """직선거리로 추정한 시간(분)"""
    minutes = _minutes(km, *FLIGHT) if by_air(mode, km) else _ground_minutes(mode, km)
    return max(1, math.ceil(minutes))


def walk_limit(preferences):
    """설문의 한 번에 걷는 시간(분). 답하지 않았으면 기본값"""
    return preferences.get('walk_limit_minutes') or DEFAULT_WALK_LIMIT


def route_options(start, goal, people, korea, walk_minutes=DEFAULT_WALK_LIMIT):
    """start와 goal은 (위도, 경도)다. 이동 수단마다 시간과 일행 전체의 요금을 돌려준다.

    walk_minutes는 한 번에 걷는 시간이다. 이 안에 걸어갈 수 있으면 화면이 도보를 추천하므로
    (docs/spec.md 5번) ODsay를 부르지 않는다. 700m 안도 ODsay가 경로를 주지 않으므로 부르지 않는다.
    """
    km = distance_km(*start, *goal)
    options = {mode: _estimate(mode, km) for mode in MODES}
    if korea:
        transit = options['transit']
        if km < ODSAY_MIN_KM:
            transit.update(minutes=None, note=TOO_CLOSE_NOTE)
        elif options['walk']['minutes'] <= walk_minutes:
            transit['note'] = WALKABLE_NOTE
        else:
            _replace(options, 'transit', lambda: _transit(start, goal, people))
        _replace(options, 'taxi', lambda: _taxi(start, goal, people))
    return {'distance_m': round(km * 1000), 'options': [options[mode] for mode in MODES]}


def _estimate(mode, km):
    return {
        'mode': mode,
        'minutes': estimate_minutes(mode, km),
        # 걷기만 돈이 들지 않는다. 다른 요금은 모른다.
        'fare': 0 if mode == 'walk' else None,
        'source': '추정',
        'detail': FLIGHT_DETAIL if by_air(mode, km) else '',
        'note': FLIGHT_NOTE if by_air(mode, km) else '',
    }


def _replace(options, mode, load):
    try:
        options[mode] = load()
    except KeyMissing:
        options[mode]['note'] = 'Key가 없어 거리로 추정했습니다.'
    except RouteError as error:
        logger.warning('%s 경로를 받지 못해 거리로 추정합니다: %s', mode, error)
        options[mode]['note'] = f'{error} 거리로 추정했습니다.'


def _transit(start, goal, people):
    """ODsay의 추천 경로 중 첫 번째. 요금은 어른 1명 요금 × 인원이다."""
    key = os.getenv('ODSAY_API_KEY', '').strip()
    if not key:
        raise KeyMissing()
    data = _get_json(ODSAY_URL, {
        'SX': start[1], 'SY': start[0], 'EX': goal[1], 'EY': goal[0], 'apiKey': key,
    })
    if 'error' in data:
        error = data['error']
        error = error[0] if isinstance(error, list) and error else error
        code = str(error.get('code', '')) if isinstance(error, dict) else ''
        if code == ODSAY_TOO_CLOSE:
            return {
                'mode': 'transit', 'minutes': None, 'fare': None, 'source': 'ODsay',
                'detail': '', 'note': TOO_CLOSE_NOTE,
            }
        # Key 인증 실패(서버 IP를 ODsay LAB에 등록하지 않음)도 여기로 온다. 까닭은 서버 기록에만 남긴다.
        logger.warning('ODsay 오류: %s', _without_keys(json.dumps(error, ensure_ascii=False))[:300])
        raise RouteError('대중교통 경로를 찾지 못했습니다.')
    try:
        path = data['result']['path'][0]
        info = path['info']
        minutes = int(info['totalTime'])
        # 도시 안 경로는 payment, 도시 사이 경로(searchType 1)는 totalPayment에 요금이 있다.
        fare = int(info.get('payment') or info['totalPayment']) * people
        lines = [_line_name(sub) for sub in path.get('subPath', [])]
        walk = int(info.get('totalWalk') or 0)
        intercity = data['result'].get('searchType') == 1
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        raise RouteError('대중교통 응답 모양이 예상과 다릅니다.') from None
    detail = ' → '.join(line for line in lines if line)
    if walk:
        detail += f' (걷기 {walk:,}m)'
    if intercity:
        minutes += STATION_MINUTES
    return {
        'mode': 'transit', 'minutes': minutes, 'fare': fare, 'source': 'ODsay',
        'detail': detail.strip(), 'note': STATION_NOTE if intercity else '',
    }


def _line_name(sub):
    """지하철 노선이나 버스 번호. 걷는 구간은 빈 글자"""
    lanes = sub.get('lane') or [{}]
    if sub.get('trafficType') == 1:
        return lanes[0].get('name', '지하철')
    if sub.get('trafficType') == 2:
        number = lanes[0].get('busNo')
        return f'{number}번 버스' if number else '버스'
    if sub.get('trafficType') in INTERCITY_LINES:
        name = INTERCITY_LINES[sub['trafficType']]
        if sub.get('startName') and sub.get('endName'):
            name += f' {sub["startName"]}→{sub["endName"]}'
        return name
    return ''


def _taxi(start, goal, people):
    """네이버 자동차 길찾기의 택시 요금. 4명이 넘으면 택시를 더 부른다."""
    client_id = os.getenv('NAVER_MAP_CLIENT_ID', '').strip()
    secret = os.getenv('NAVER_MAP_CLIENT_SECRET', '').strip()
    if not (client_id and secret):
        raise KeyMissing()
    data = _get_json(
        NAVER_URL,
        {'start': f'{start[1]},{start[0]}', 'goal': f'{goal[1]},{goal[0]}'},
        {'x-ncp-apigw-api-key-id': client_id, 'x-ncp-apigw-api-key': secret},
    )
    if data.get('code') != 0:
        raise RouteError('자동차 경로를 찾지 못했습니다.')
    try:
        summary = data['route']['traoptimal'][0]['summary']
        minutes = math.ceil(int(summary['duration']) / 60000)  # 밀리초
        cars = math.ceil(people / TAXI_SEATS)
        fare = int(summary['taxiFare']) * cars
    except (KeyError, IndexError, TypeError, ValueError):
        raise RouteError('자동차 응답 모양이 예상과 다릅니다.') from None
    detail = f'택시 {cars}대' if cars > 1 else ''
    return {
        'mode': 'taxi', 'minutes': minutes, 'fare': fare, 'source': '네이버',
        'detail': detail, 'note': '',
    }


def _without_keys(text):
    for name in ('ODSAY_API_KEY', 'NAVER_MAP_CLIENT_ID', 'NAVER_MAP_CLIENT_SECRET'):
        if key := os.getenv(name, '').strip():
            text = text.replace(key, '…')
    return text


def _get_json(url, params, headers=None):
    # 주소와 헤더에 Key가 있으므로 오류 메시지에는 넣지 않는다.
    request = urllib.request.Request(
        f'{url}?{urllib.parse.urlencode(params)}',
        headers={'User-Agent': 'Pumja/1.0', **(headers or {})},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as error:
        raise RouteError(f'경로 서버가 응답하지 않았습니다(HTTP {error.code}).') from None
    except (OSError, http.client.HTTPException, ValueError):
        raise RouteError('경로 서버에 연결하지 못했습니다.') from None
    if not isinstance(data, dict):
        raise RouteError('경로 응답 모양이 예상과 다릅니다.')
    return data

"""두 곳 사이의 이동 방법과 걸리는 시간. 기준은 docs/spec.md 5번의 "이동 방법"에 있다.

국내 대중교통은 ODsay, 국내 택시는 네이버 Directions 5로 알아본다. Key가 없거나 실패하면
직선거리로 추정하고 "추정"이라고 표시한다. 해외 경로는 화면에서 구글 지도로 구한다.
"""
import http.client
import json
import math
import os
import urllib.error
import urllib.parse
import urllib.request

from places.collectors.common import distance_km

MODES = ['walk', 'bicycle', 'transit', 'taxi']
DETOUR = 1.3  # 실제 길은 직선보다 이만큼 길다고 본다.
SPEEDS = {'walk': 4, 'bicycle': 12, 'transit': 20, 'taxi': 25}  # 추정에 쓰는 시속(km)
WAIT_MINUTES = {'transit': 10, 'taxi': 5}  # 기다리는 시간
TAXI_SEATS = 4
TIMEOUT_SECONDS = 10

ODSAY_URL = 'https://api.odsay.com/v1/api/searchPubTransPathT'
NAVER_URL = 'https://maps.apigw.ntruss.com/map-direction/v1/driving'
ODSAY_TOO_CLOSE = '-98'  # 출발지와 도착지가 700m 안


class RouteError(Exception):
    """경로를 받지 못했을 때. 메시지를 화면에 보여 준다."""


class KeyMissing(RouteError):
    """Key가 없을 때"""


def estimate_minutes(mode, km):
    """직선거리로 추정한 시간(분)"""
    minutes = km * DETOUR / SPEEDS[mode] * 60 + WAIT_MINUTES.get(mode, 0)
    return max(1, math.ceil(minutes))


def route_options(start, goal, people, korea):
    """start와 goal은 (위도, 경도)다. 이동 수단마다 시간과 일행 전체의 요금을 돌려준다."""
    km = distance_km(*start, *goal)
    options = {mode: _estimate(mode, km) for mode in MODES}
    if korea:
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
        'detail': '',
        'note': '',
    }


def _replace(options, mode, load):
    try:
        options[mode] = load()
    except KeyMissing:
        options[mode]['note'] = 'Key가 없어 거리로 추정했습니다.'
    except RouteError as error:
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
                'detail': '', 'note': '700m 안이라 대중교통 경로가 없습니다.',
            }
        raise RouteError('대중교통 경로를 찾지 못했습니다.')
    try:
        path = data['result']['path'][0]
        info = path['info']
        minutes = int(info['totalTime'])
        fare = int(info['payment']) * people
        lines = [_line_name(sub) for sub in path.get('subPath', [])]
        walk = int(info.get('totalWalk') or 0)
    except (KeyError, IndexError, TypeError, ValueError):
        raise RouteError('대중교통 응답 모양이 예상과 다릅니다.') from None
    detail = ' → '.join(line for line in lines if line)
    if walk:
        detail += f' (걷기 {walk:,}m)'
    return {
        'mode': 'transit', 'minutes': minutes, 'fare': fare, 'source': 'ODsay',
        'detail': detail.strip(), 'note': '',
    }


def _line_name(sub):
    """지하철 노선이나 버스 번호. 걷는 구간은 빈 글자"""
    lanes = sub.get('lane') or [{}]
    if sub.get('trafficType') == 1:
        return lanes[0].get('name', '지하철')
    if sub.get('trafficType') == 2:
        number = lanes[0].get('busNo')
        return f'{number}번 버스' if number else '버스'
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

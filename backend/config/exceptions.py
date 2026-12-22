"""API 오류 문구를 한국어로 맞춘다.

DRF는 대부분의 오류를 한국어로 보내지만, 아래 셋은 영어로 남아 화면에 그대로 보일 수 있다.
- 찾을 수 없음(get_object_or_404): "No Trip matches the given query."
- 로그인 토큰 오류(SimpleJWT): "Given token not valid for any token type"
- 보낸 JSON을 읽지 못함: "JSON parse error - ..."
"""
from django.http import Http404
from rest_framework import exceptions
from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework_simplejwt.exceptions import InvalidToken

NOT_FOUND = '찾을 수 없습니다. 이미 삭제되었거나 주소가 잘못되었을 수 있습니다.'
TOKEN_INVALID = '로그인이 만료되었습니다. 다시 로그인해 주세요.'
PARSE_ERROR = '보낸 내용을 읽을 수 없습니다. 형식을 확인해 주세요.'


def _english_not_found(message):
    # Django가 만든 문구이거나 문구가 없을 때만 바꾼다. 직접 쓴 한국어 문구는 그대로 둔다.
    return not message or (message.startswith('No ') and message.endswith('matches the given query.'))


def exception_handler(exc, context):
    if isinstance(exc, Http404):
        message = str(exc)
        exc = exceptions.NotFound(NOT_FOUND if _english_not_found(message) else message)
    elif isinstance(exc, InvalidToken):
        # 화면은 401을 보고 토큰을 다시 받으므로 상태 코드와 code는 그대로 둔다.
        replaced = exceptions.AuthenticationFailed({'detail': TOKEN_INVALID, 'code': 'token_not_valid'})
        replaced.auth_header = getattr(exc, 'auth_header', None)
        exc = replaced
    elif isinstance(exc, exceptions.ParseError) and str(exc.detail).startswith('JSON parse error'):
        exc = exceptions.ParseError(PARSE_ERROR)
    return drf_exception_handler(exc, context)

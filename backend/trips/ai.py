"""생성형 AI(SSAFY GMS) 호출"""
import http.client
import json
import os
import urllib.error
import urllib.request

URL = 'https://gms.ssafy.io/gmsapi/api.openai.com/v1/chat/completions'
MODEL = 'gpt-6-luna'
TIMEOUT_SECONDS = 40


class AiError(Exception):
    """AI를 쓸 수 없을 때"""


class NoKeyError(AiError):
    """AI Key가 없을 때. 다시 시도해도 소용없다."""


def ask(prompt, timeout=TIMEOUT_SECONDS):
    """AI에게 묻고 JSON 답을 받는다. 개인을 알 수 있는 정보는 넣지 않는다."""
    key = os.getenv('AI_API_KEY', '').strip()
    if not key:
        raise NoKeyError('AI_API_KEY가 설정되지 않았습니다.')

    body = {
        'model': MODEL,
        'messages': [{'role': 'user', 'content': prompt}],
        'response_format': {'type': 'json_object'},
    }
    request = urllib.request.Request(URL, json.dumps(body).encode(), {
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json',
        'User-Agent': 'Pumja/1.0',
    })
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode('utf-8'))
        return json.loads(data['choices'][0]['message']['content'])
    except urllib.error.HTTPError as error:
        # 오류 내용에 Key가 들어 있을 수 있어 상태 코드만 남긴다.
        raise AiError(f'HTTP {error.code}') from None
    except (OSError, http.client.HTTPException) as error:
        raise AiError(type(error).__name__) from None
    except (ValueError, KeyError, IndexError, TypeError):
        raise AiError('AI 응답 모양이 예상과 다릅니다.') from None

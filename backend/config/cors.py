"""화면(Vue) 주소 가운데 API를 불러도 되는 곳을 정한다. settings.py에서 쓴다."""

# Vite 개발 서버의 기본 주소
DEFAULT_ORIGINS = ['http://localhost:5173', 'http://127.0.0.1:5173']
# 이 컴퓨터의 모든 포트. 5173이 쓰이고 있으면 Vite가 5174로 뜨고, npm run preview는 4173을 쓴다.
LOCAL_ORIGIN = r'^http://(localhost|127\.0\.0\.1):\d+$'


def allowed_origins(extra=''):
    """기본 주소에 .env의 CORS_ALLOWED_ORIGINS(쉼표로 나눔)를 더한다."""
    added = [origin.strip().rstrip('/') for origin in extra.split(',') if origin.strip()]
    return list(dict.fromkeys(DEFAULT_ORIGINS + added))


def origin_regexes(debug):
    """개발할 때(DEBUG)만 이 컴퓨터의 모든 포트를 받는다."""
    return [LOCAL_ORIGIN] if debug else []

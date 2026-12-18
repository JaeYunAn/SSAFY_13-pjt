"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from django.http import JsonResponse

# 관리자 페이지(/admin/) 맨 위와 브라우저 탭에 보이는 이름
admin.site.site_header = '품자 관리자'
admin.site.site_title = '품자 관리자'

def health_check(request):
    return JsonResponse({
        'message': 'Django와 Vue 연결 성공!'
    }, json_dumps_params={'ensure_ascii': False})


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check),
    path('api/v1/accounts/', include('accounts.urls')),
    path('api/v1/', include('places.urls')),
    path('api/v1/', include('trips.urls')),
    path('api/v1/', include('community.urls')),
]

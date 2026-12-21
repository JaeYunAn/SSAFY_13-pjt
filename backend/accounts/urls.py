from django.urls import path
from places.views import MyAttractionListView

from .views import AchievementView, LoginView, LogoutView, ProfileView, RefreshView, SensitiveInfoView, SignupView

app_name = 'accounts'

urlpatterns = [
    path('signup/', SignupView.as_view(), name='signup'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', RefreshView.as_view(), name='refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', ProfileView.as_view(), name='profile'),
    path('me/achievements/', AchievementView.as_view(), name='achievements'),
    path('me/likes/', MyAttractionListView.as_view(), name='likes'),
    path('me/sensitive/', SensitiveInfoView.as_view(), name='sensitive'),
]

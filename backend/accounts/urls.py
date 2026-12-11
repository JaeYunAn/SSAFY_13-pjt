from django.urls import path

from .views import LoginView, LogoutView, ProfileView, RefreshView, SensitiveInfoView, SignupView

app_name = 'accounts'

urlpatterns = [
    path('signup/', SignupView.as_view(), name='signup'),
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', RefreshView.as_view(), name='refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', ProfileView.as_view(), name='profile'),
    path('me/sensitive/', SensitiveInfoView.as_view(), name='sensitive'),
]

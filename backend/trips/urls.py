from django.urls import path

from . import views

app_name = 'trips'

urlpatterns = [
    path('trips/', views.TripListView.as_view()),
    path('trips/<int:pk>/', views.TripDetailView.as_view()),
    path('trips/<int:pk>/recommendations/', views.RecommendationView.as_view()),
    path(
        'trips/<int:pk>/lodging-recommendations/',
        views.LodgingRecommendationView.as_view(),
    ),
]

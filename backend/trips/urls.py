from django.urls import path

from . import views

app_name = 'trips'

urlpatterns = [
    path('trips/', views.TripListView.as_view()),
    path('trips/<int:pk>/', views.TripDetailView.as_view()),
    path('trips/<int:pk>/schedules/', views.ScheduleListView.as_view()),
    path('trips/<int:pk>/schedules/<int:schedule_id>/', views.ScheduleDetailView.as_view()),
    path('trips/<int:pk>/ai-schedules/', views.AiScheduleView.as_view()),
    path('trips/<int:pk>/reschedules/', views.RescheduleView.as_view()),
    path('trips/<int:pk>/routes/', views.RouteView.as_view()),
    path('trips/<int:pk>/recommendations/', views.RecommendationView.as_view()),
    path(
        'trips/<int:pk>/lodging-recommendations/',
        views.LodgingRecommendationView.as_view(),
    ),
]

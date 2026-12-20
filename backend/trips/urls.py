from django.urls import path

from . import courses, views

app_name = 'trips'

urlpatterns = [
    path('courses/', courses.CourseListView.as_view(), name='course-list'),
    path('courses/<int:pk>/', courses.CourseDetailView.as_view(), name='course-detail'),
    path('courses/<int:pk>/copies/', courses.CourseCopyView.as_view(), name='course-copy'),
    path('trips/', views.TripListView.as_view()),
    path('trips/<int:pk>/', views.TripDetailView.as_view()),
    path('trips/<int:pk>/schedules/', views.ScheduleListView.as_view()),
    path('trips/<int:pk>/schedules/<int:schedule_id>/', views.ScheduleDetailView.as_view()),
    path('trips/<int:pk>/ai-schedules/', views.AiScheduleView.as_view()),
    path('trips/<int:pk>/reschedules/', views.RescheduleView.as_view()),
    path('trips/<int:pk>/routes/', views.RouteView.as_view()),
    path('trips/<int:pk>/stays/', views.StayListView.as_view()),
    path('trips/<int:pk>/stays/<int:stay_id>/', views.StayDetailView.as_view()),
    path('trips/<int:pk>/recommendations/', views.RecommendationView.as_view()),
    path(
        'trips/<int:pk>/lodging-recommendations/',
        views.LodgingRecommendationView.as_view(),
    ),
]

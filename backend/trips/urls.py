from django.urls import path

from . import courses, views, votes

app_name = 'trips'

urlpatterns = [
    path('courses/', courses.CourseListView.as_view(), name='course-list'),
    path('courses/<int:pk>/', courses.CourseDetailView.as_view(), name='course-detail'),
    path('courses/<int:pk>/copies/', courses.CourseCopyView.as_view(), name='course-copy'),
    path('courses/<int:pk>/likes/', courses.CourseLikeView.as_view(), name='course-like'),
    path('courses/<int:pk>/comments/', courses.CourseCommentCreateView.as_view(),
         name='course-comment-create'),
    path('course-comments/<int:pk>/', courses.CourseCommentDetailView.as_view(),
         name='course-comment-detail'),
    path('trips/', views.TripListView.as_view()),
    path('trips/<int:pk>/', views.TripDetailView.as_view()),
    path('trips/<int:pk>/schedules/', views.ScheduleListView.as_view()),
    path('trips/<int:pk>/schedules/<int:schedule_id>/', views.ScheduleDetailView.as_view()),
    path('trips/<int:pk>/ai-schedules/', views.AiScheduleView.as_view()),
    path('trips/<int:pk>/reschedules/', views.RescheduleView.as_view()),
    path('trips/<int:pk>/routes/', views.RouteView.as_view()),
    path('trips/<int:pk>/stays/', views.StayListView.as_view()),
    path('trips/<int:pk>/stays/<int:stay_id>/', views.StayDetailView.as_view()),
    path('trips/<int:pk>/votes/', votes.TripVoteView.as_view(), name='trip-votes'),
    path('trips/<int:pk>/votes/results/', votes.VoteResultView.as_view(), name='vote-results'),
    path('votes/<str:token>/', votes.VoteBoardView.as_view(), name='vote-board'),
    path('trips/<int:pk>/recommendations/', views.RecommendationView.as_view()),
    path(
        'trips/<int:pk>/lodging-recommendations/',
        views.LodgingRecommendationView.as_view(),
    ),
]

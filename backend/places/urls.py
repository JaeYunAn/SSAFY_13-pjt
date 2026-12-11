from django.urls import path

from . import views

app_name = 'places'

urlpatterns = [
    path('destinations/', views.DestinationListView.as_view()),
    path('destinations/<int:pk>/', views.DestinationDetailView.as_view()),
    path('attractions/', views.AttractionListView.as_view()),
    path('attractions/<int:pk>/', views.AttractionDetailView.as_view()),
    path('attractions/<int:pk>/likes/', views.AttractionLikeView.as_view()),
]

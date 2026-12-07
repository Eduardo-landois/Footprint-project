from django.urls import path
from . import views

# These live under /feed/ (see config/urls.py)
urlpatterns = [
    path('', views.feed, name='feed'),
    path('privacy/', views.set_privacy, name='feed_privacy'),
]
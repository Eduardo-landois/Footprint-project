from django.urls import path
from . import views

# These live under /stats/ (see config/urls.py)
urlpatterns = [
    path('', views.dashboard, name='stats_dashboard'),
]
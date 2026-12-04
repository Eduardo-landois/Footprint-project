from django.urls import path
from . import views

urlpatterns = [
    path('challenges/', views.quest_board, name='quest_board'),
]
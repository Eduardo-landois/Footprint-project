from django.urls import path
from . import views

<<<<<<< HEAD
# These live under /challenges/ (see config/urls.py)
urlpatterns = [
    path('', views.challenge_list, name='challenge_list'),
    path('add_challenge/', views.add_challenge, name='add_challenge'),
    path('<int:challenge_id>/', views.challenge_detail, name='challenge_detail'),
    path('<int:challenge_id>/edit/', views.edit_challenge, name='edit_challenge'),
    path('<int:challenge_id>/delete/', views.delete_challenge, name='delete_challenge'),
    path('<int:challenge_id>/join/', views.join_challenge, name='join_challenge'),
    path('<int:challenge_id>/leave/', views.leave_challenge, name='leave_challenge'),
]
=======
urlpatterns = [
    path('challenges/', views.quest_board, name='quest_board'),
]
>>>>>>> clean-save-before-merge

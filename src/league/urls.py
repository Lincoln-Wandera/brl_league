from django import views
from django.contrib.auth import views as auth_views
from django.urls import path
from .views import news_page, players_list, standings_view, stats_view, schedule_view, coach_register,create_team, add_player, highlights_list, player_stats_list
from .import views
urlpatterns = [
    path('', news_page, name='news'),
    path('players/', players_list, name='players-list'),
    path('teams/', views.teams_list, name='teams-list'),
    path('standings/', standings_view, name='standings'),
    path('highlights', highlights_list, name='highlights'),
    path('stats/', stats_view, name='stats'),
    path('schedule/', schedule_view, name='schedule'),
    path('results/', views.latest_results_redirect, name='results'),   
    path('results/<int:week_id>/', views.results_view, name='results_view'),
    path('coachregistration/', coach_register, name='registration'),
    path('login/', auth_views.LoginView.as_view(template_name='account/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.coach_dashboard, name='coach_dashboard'),
    path('team/create/', views.create_team, name='create_team'),
    path('coach/add-player/', views.add_player, name='addplayer'),
    path('roster/delete/<int:player_id>/', views.delete_player, name='delete_player'),
    path('coach/roster/', views.manage_roster, name='roster'),
    path('coach/schedule/', views.coach_schedule, name='cschedule'),
    path('coach/player/edit/<int:player_id>/', views.edit_player, name='editplayer'),
    path('coach/player/delete/<int:player_id>/', views.delete_player, name='delete_player'),
    path('game/<int:game_id>/add-stats/', views.add_game_stats, name='addgamestats'),
    path('team/<int:team_id>/schedule/', views.team_schedule, name='team_schedule'),
    path('player-stats/', player_stats_list, name='player_stats')
    
]
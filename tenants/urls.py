from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.tenant_login, name='tenant_login'),
    path('logout/', views.tenant_logout, name='tenant_logout'),
    path('team/', views.team_members, name='team_members'),
    path('team/invite/', views.invite_user, name='invite_user'),
    path('profile/', views.profile, name='profile'),
]

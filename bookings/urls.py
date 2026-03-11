from django.urls import path
from . import views

urlpatterns = [
    path('', views.booking_list, name='booking_list'),
    path('calendar/', views.booking_calendar, name='booking_calendar'),
    path('calendar/events/', views.booking_calendar_events, name='booking_calendar_events'),
    path('new/', views.booking_create, name='booking_create'),
    path('<int:pk>/', views.booking_detail, name='booking_detail'),
    path('<int:pk>/edit/', views.booking_edit, name='booking_edit'),
    path('<int:pk>/cancel/', views.booking_cancel, name='booking_cancel'),
    path('<int:pk>/payment/', views.record_payment, name='record_payment'),
]

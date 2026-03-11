from django.urls import path
from . import views

urlpatterns = [
    path('', views.property_list, name='property_list'),
    path('new/', views.property_create, name='property_create'),
    path('<int:pk>/', views.property_detail, name='property_detail'),
    path('<int:pk>/edit/', views.property_edit, name='property_edit'),
    path('<int:pk>/delete/', views.property_delete, name='property_delete'),
    path('<int:property_pk>/photos/upload/', views.upload_photo, name='upload_photo'),
    path('photos/<int:pk>/delete/', views.delete_photo, name='delete_photo'),
    path('<int:pk>/availability.json', views.property_availability, name='property_availability'),
]

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from tenants import views as tenant_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', tenant_views.landing, name='landing'),
    path('auth/', include('tenants.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('properties/', include('properties.urls')),
    path('bookings/', include('bookings.urls')),
    path('customers/', include('bookings.customer_urls')),
    path('settings/', tenant_views.company_settings, name='company_settings'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

from django.contrib import admin
from .models import Property, PropertyPhoto


class PropertyPhotoInline(admin.TabularInline):
    model = PropertyPhoto
    extra = 1


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'property_type', 'city', 'price_per_night', 'status']
    list_filter = ['property_type', 'status', 'company']
    search_fields = ['name', 'address', 'city']
    inlines = [PropertyPhotoInline]

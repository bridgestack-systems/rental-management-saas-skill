from django.contrib import admin
from .models import Booking, Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'email', 'phone', 'company', 'created_at']
    list_filter = ['company']
    search_fields = ['first_name', 'last_name', 'email', 'phone']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'customer', 'property', 'check_in', 'check_out',
        'status', 'payment_status', 'total_amount', 'company'
    ]
    list_filter = ['status', 'payment_status', 'company', 'source']
    search_fields = ['customer__first_name', 'customer__last_name', 'property__name']
    date_hierarchy = 'check_in'
    readonly_fields = ['nights', 'subtotal', 'total_amount', 'created_at', 'updated_at']

from django.db import models
from django.utils import timezone
from tenants.models import Company
from properties.models import Property


class Customer(models.Model):
    """A customer/tenant who rents properties."""
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='customers')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    id_type = models.CharField(
        max_length=20,
        choices=[
            ('passport', 'Passport'),
            ('drivers_license', "Driver's License"),
            ('national_id', 'National ID'),
            ('other', 'Other'),
        ],
        blank=True
    )
    id_number = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'

    def total_bookings(self):
        return self.bookings.count()

    def total_spent(self):
        from django.db.models import Sum
        result = self.bookings.filter(
            payment_status='paid'
        ).aggregate(total=Sum('total_amount'))
        return result['total'] or 0


class Booking(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_CHECKED_IN = 'checked_in'
    STATUS_CHECKED_OUT = 'checked_out'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_CHECKED_IN, 'Checked In'),
        (STATUS_CHECKED_OUT, 'Checked Out'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    PAYMENT_PENDING = 'pending'
    PAYMENT_PARTIAL = 'partial'
    PAYMENT_PAID = 'paid'
    PAYMENT_REFUNDED = 'refunded'

    PAYMENT_CHOICES = [
        (PAYMENT_PENDING, 'Pending'),
        (PAYMENT_PARTIAL, 'Partial'),
        (PAYMENT_PAID, 'Paid'),
        (PAYMENT_REFUNDED, 'Refunded'),
    ]

    SOURCE_CHOICES = [
        ('direct', 'Direct'),
        ('airbnb', 'Airbnb'),
        ('booking.com', 'Booking.com'),
        ('vrbo', 'VRBO'),
        ('other', 'Other'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='bookings')
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='bookings')
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='bookings')

    check_in = models.DateField()
    check_out = models.DateField()
    num_guests = models.PositiveSmallIntegerField(default=1)

    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    nights = models.PositiveSmallIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    cleaning_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default=PAYMENT_PENDING)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='direct')

    notes = models.TextField(blank=True)
    internal_notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-check_in']

    def __str__(self):
        return f'Booking #{self.pk} - {self.customer} @ {self.property.name}'

    def save(self, *args, **kwargs):
        if self.check_in and self.check_out:
            self.nights = max((self.check_out - self.check_in).days, 1)
            self.subtotal = self.price_per_night * self.nights
            self.total_amount = (
                self.subtotal +
                self.cleaning_fee +
                self.security_deposit -
                self.discount
            )
        if self.amount_paid >= self.total_amount and self.total_amount > 0:
            self.payment_status = self.PAYMENT_PAID
        elif self.amount_paid > 0:
            self.payment_status = self.PAYMENT_PARTIAL
        else:
            self.payment_status = self.PAYMENT_PENDING
        super().save(*args, **kwargs)

    @property
    def balance_due(self):
        return self.total_amount - self.amount_paid

    @property
    def is_upcoming(self):
        return self.check_in >= timezone.now().date() and self.status in ['confirmed', 'pending']

    @classmethod
    def check_availability(cls, property_obj, check_in, check_out, exclude_booking_id=None):
        qs = cls.objects.filter(
            property=property_obj,
            status__in=['pending', 'confirmed', 'checked_in'],
            check_in__lt=check_out,
            check_out__gt=check_in,
        )
        if exclude_booking_id:
            qs = qs.exclude(pk=exclude_booking_id)
        return not qs.exists()

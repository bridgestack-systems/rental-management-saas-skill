from django.db import models
from tenants.models import Company


class Property(models.Model):
    TYPE_APARTMENT = 'apartment'
    TYPE_HOUSE = 'house'
    TYPE_VILLA = 'villa'
    TYPE_STUDIO = 'studio'
    TYPE_CONDO = 'condo'
    TYPE_COMMERCIAL = 'commercial'

    PROPERTY_TYPES = [
        (TYPE_APARTMENT, 'Apartment'),
        (TYPE_HOUSE, 'House'),
        (TYPE_VILLA, 'Villa'),
        (TYPE_STUDIO, 'Studio'),
        (TYPE_CONDO, 'Condo'),
        (TYPE_COMMERCIAL, 'Commercial'),
    ]

    STATUS_ACTIVE = 'active'
    STATUS_INACTIVE = 'inactive'
    STATUS_MAINTENANCE = 'maintenance'

    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
        (STATUS_MAINTENANCE, 'Under Maintenance'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='properties')
    name = models.CharField(max_length=200)
    property_type = models.CharField(max_length=20, choices=PROPERTY_TYPES, default=TYPE_APARTMENT)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    description = models.TextField(blank=True)
    address = models.CharField(max_length=300)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='US')
    zip_code = models.CharField(max_length=20, blank=True)

    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    cleaning_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    security_deposit = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    bedrooms = models.PositiveSmallIntegerField(default=1)
    bathrooms = models.PositiveSmallIntegerField(default=1)
    max_guests = models.PositiveSmallIntegerField(default=2)
    area_sqft = models.PositiveIntegerField(null=True, blank=True)

    amenities = models.TextField(blank=True, help_text='Comma-separated: WiFi, Pool, Gym')
    cover_image = models.ImageField(upload_to='property_covers/', blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Properties'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.company.name})'

    def get_amenities_list(self):
        if self.amenities:
            return [a.strip() for a in self.amenities.split(',') if a.strip()]
        return []

    @property
    def is_available(self):
        return self.status == self.STATUS_ACTIVE


class PropertyPhoto(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='property_photos/')
    caption = models.CharField(max_length=200, blank=True)
    is_cover = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'uploaded_at']

    def __str__(self):
        return f'Photo for {self.property.name}'

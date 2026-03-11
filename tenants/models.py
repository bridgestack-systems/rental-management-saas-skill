from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.text import slugify
import threading

# Thread-local storage for current tenant
_thread_locals = threading.local()


def get_current_tenant():
    return getattr(_thread_locals, 'tenant', None)


def set_current_tenant(tenant):
    _thread_locals.tenant = tenant


class Company(models.Model):
    """Represents a tenant (a company using RentFlow SaaS)."""
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    logo = models.ImageField(upload_to='company_logos/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # Subscription info
    plan = models.CharField(
        max_length=20,
        choices=[('starter', 'Starter'), ('pro', 'Pro'), ('enterprise', 'Enterprise')],
        default='starter'
    )
    trial_ends_at = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name_plural = 'Companies'
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_subdomain_url(self, request=None):
        if request:
            host = request.get_host()
            port = ''
            if ':' in host:
                host, port = host.rsplit(':', 1)
                port = f':{port}'
            # Get base domain (strip any existing subdomain)
            parts = host.split('.')
            if len(parts) > 1:
                base = '.'.join(parts[-2:])
            else:
                base = host
            return f'http://{self.slug}.{base}{port}'
        return f'http://{self.slug}.localhost:8000'


class User(AbstractUser):
    """Custom user model with role-based access."""
    ROLE_ADMIN = 'admin'
    ROLE_MANAGER = 'manager'
    ROLE_STAFF = 'staff'

    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Admin'),
        (ROLE_MANAGER, 'Manager'),
        (ROLE_STAFF, 'Staff'),
    ]

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='users'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STAFF)
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    class Meta:
        ordering = ['first_name', 'last_name']

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_manager(self):
        return self.role in [self.ROLE_ADMIN, self.ROLE_MANAGER]

    @property
    def is_staff_only(self):
        return self.role == self.ROLE_STAFF

    def has_company_access(self, company):
        return self.company == company

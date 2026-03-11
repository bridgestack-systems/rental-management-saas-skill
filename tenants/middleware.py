from django.http import HttpResponseRedirect
from django.urls import reverse
from .models import Company, set_current_tenant


class TenantMiddleware:
    """
    Routes requests based on subdomain to the correct tenant.

    - company1.localhost:8000  → sets tenant to Company(slug='company1')
    - localhost:8000           → no tenant (landing/registration pages)
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        tenant = self._resolve_tenant(request)
        set_current_tenant(tenant)
        request.tenant = tenant

        # If a subdomain is used but company doesn't exist, redirect to landing
        subdomain = self._get_subdomain(request)
        if subdomain and subdomain not in ('www', '') and tenant is None:
            # Unknown tenant subdomain - redirect to main site
            host = request.get_host()
            base = host.split('.')[-1] if '.' in host else host
            # Just redirect to landing page without tenant
            return HttpResponseRedirect('http://localhost:8000/')

        response = self.get_response(request)
        return response

    def _get_subdomain(self, request):
        host = request.get_host()
        # Strip port
        if ':' in host:
            host = host.split(':')[0]
        parts = host.split('.')
        if len(parts) >= 2:
            return parts[0]
        return None

    def _resolve_tenant(self, request):
        subdomain = self._get_subdomain(request)
        if not subdomain or subdomain in ('www', 'localhost', '127'):
            return None
        try:
            return Company.objects.get(slug=subdomain, is_active=True)
        except Company.DoesNotExist:
            return None

from .models import get_current_tenant


def tenant_context(request):
    """Make current tenant available in all templates."""
    tenant = getattr(request, 'tenant', None)
    return {
        'current_tenant': tenant,
        'has_tenant': tenant is not None,
    }

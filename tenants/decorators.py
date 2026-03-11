from functools import wraps
from django.shortcuts import redirect
from django.http import HttpResponseForbidden


def tenant_required(view_func):
    """Ensure the request is made within a tenant context."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.tenant:
            return redirect('landing')
        return view_func(request, *args, **kwargs)
    return wrapper


def role_required(*roles):
    """Require the user to have one of the specified roles."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('tenant_login')
            if request.user.role not in roles:
                return HttpResponseForbidden(
                    f'Access denied. Required role: {", ".join(roles)}'
                )
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

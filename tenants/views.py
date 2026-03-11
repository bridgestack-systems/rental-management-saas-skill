from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden
from .models import Company, User
from .forms import (
    CompanyRegistrationForm, TenantLoginForm,
    UserInviteForm, CompanySettingsForm, UserProfileForm
)
from .decorators import tenant_required, role_required


def landing(request):
    """Public landing page - shown at root domain."""
    if request.tenant:
        if request.user.is_authenticated:
            return redirect('dashboard')
        return redirect('tenant_login')

    companies = Company.objects.filter(is_active=True).count()
    return render(request, 'landing.html', {'total_companies': companies})


def register(request):
    """Register a new company (create new tenant)."""
    if request.tenant:
        return redirect('dashboard')

    if request.method == 'POST':
        form = CompanyRegistrationForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            company = Company.objects.create(
                name=cd['company_name'],
                slug=cd['subdomain'],
                email=cd['company_email'],
                phone=cd.get('company_phone', ''),
            )
            user = User.objects.create_user(
                username=cd['email'].split('@')[0],
                email=cd['email'],
                password=cd['password1'],
                first_name=cd['first_name'],
                last_name=cd['last_name'],
                company=company,
                role=User.ROLE_ADMIN,
            )
            messages.success(
                request,
                f'Company "{company.name}" created! '
                f'Access your dashboard at {company.slug}.localhost:8000'
            )
            return render(request, 'tenants/register_success.html', {
                'company': company,
                'user': user,
            })
    else:
        form = CompanyRegistrationForm()

    return render(request, 'tenants/register.html', {'form': form})


def tenant_login(request):
    """Login page for tenant subdomains."""
    if not request.tenant:
        return redirect('landing')

    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = TenantLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.company != request.tenant:
                messages.error(request, 'Invalid credentials for this workspace.')
                return render(request, 'tenants/login.html', {'form': form})
            login(request, user)
            next_url = request.GET.get('next', '/dashboard/')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = TenantLoginForm()

    return render(request, 'tenants/login.html', {'form': form})


def tenant_logout(request):
    logout(request)
    if request.tenant:
        return redirect('tenant_login')
    return redirect('landing')


@login_required
@tenant_required
def company_settings(request):
    if not request.user.is_admin:
        return HttpResponseForbidden('Admin access required.')

    if request.method == 'POST':
        form = CompanySettingsForm(
            request.POST, request.FILES, instance=request.tenant
        )
        if form.is_valid():
            form.save()
            messages.success(request, 'Company settings updated.')
            return redirect('company_settings')
    else:
        form = CompanySettingsForm(instance=request.tenant)

    return render(request, 'tenants/company_settings.html', {'form': form})


@login_required
@tenant_required
def team_members(request):
    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    users = User.objects.filter(company=request.tenant)
    return render(request, 'tenants/team_members.html', {'users': users})


@login_required
@tenant_required
def invite_user(request):
    if not request.user.is_admin:
        return HttpResponseForbidden('Admin access required.')

    if request.method == 'POST':
        form = UserInviteForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            user = User.objects.create_user(
                username=cd['username'],
                email=cd['email'],
                password=cd['password1'],
                first_name=cd['first_name'],
                last_name=cd['last_name'],
                role=cd['role'],
                phone=cd.get('phone', ''),
                company=request.tenant,
            )
            messages.success(request, f'User {user.get_full_name()} added.')
            return redirect('team_members')
    else:
        form = UserInviteForm()

    return render(request, 'tenants/invite_user.html', {'form': form})


@login_required
@tenant_required
def profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated.')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'tenants/profile.html', {'form': form})

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Sum, Count, Q
from datetime import timedelta
from tenants.decorators import tenant_required
from properties.models import Property
from bookings.models import Booking, Customer


@login_required
@tenant_required
def dashboard(request):
    company = request.tenant
    today = timezone.now().date()
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)

    total_properties = Property.objects.filter(company=company).count()
    active_properties = Property.objects.filter(company=company, status='active').count()

    all_bookings = Booking.objects.filter(company=company)

    today_checkins = all_bookings.filter(check_in=today, status='confirmed').count()
    today_checkouts = all_bookings.filter(check_out=today, status='checked_in').count()

    current_occupancy = all_bookings.filter(
        status='checked_in',
        check_in__lte=today,
        check_out__gt=today
    ).count()

    monthly_revenue = all_bookings.filter(
        check_in__gte=month_start,
        status__in=['confirmed', 'checked_in', 'checked_out']
    ).aggregate(total=Sum('amount_paid'))['total'] or 0

    yearly_revenue = all_bookings.filter(
        check_in__gte=year_start,
        status__in=['confirmed', 'checked_in', 'checked_out']
    ).aggregate(total=Sum('amount_paid'))['total'] or 0

    upcoming = all_bookings.filter(
        check_in__gte=today,
        check_in__lte=today + timedelta(days=30),
        status__in=['confirmed', 'pending']
    ).select_related('property', 'customer').order_by('check_in')[:10]

    occupancy_rate = 0
    if active_properties > 0:
        occupancy_rate = round((current_occupancy / active_properties) * 100, 1)

    unpaid_bookings = all_bookings.filter(
        status__in=['confirmed', 'checked_in', 'checked_out'],
        payment_status__in=['pending', 'partial']
    ).count()

    recent_bookings = all_bookings.select_related(
        'property', 'customer'
    ).order_by('-created_at')[:5]

    chart_data = _get_monthly_revenue(all_bookings, today)

    top_properties = Property.objects.filter(company=company).annotate(
        booking_count=Count('bookings', filter=Q(
            bookings__status__in=['confirmed', 'checked_in', 'checked_out']
        )),
        total_revenue=Sum('bookings__amount_paid', filter=Q(
            bookings__status__in=['confirmed', 'checked_in', 'checked_out']
        ))
    ).order_by('-total_revenue')[:5]

    total_customers = Customer.objects.filter(company=company).count()

    context = {
        'total_properties': total_properties,
        'active_properties': active_properties,
        'current_occupancy': current_occupancy,
        'occupancy_rate': occupancy_rate,
        'today_checkins': today_checkins,
        'today_checkouts': today_checkouts,
        'monthly_revenue': monthly_revenue,
        'yearly_revenue': yearly_revenue,
        'upcoming': upcoming,
        'recent_bookings': recent_bookings,
        'chart_data': chart_data,
        'top_properties': top_properties,
        'total_customers': total_customers,
        'unpaid_bookings': unpaid_bookings,
        'today': today,
    }
    return render(request, 'dashboard/index.html', context)


def _get_monthly_revenue(bookings_qs, today):
    data = []
    for i in range(5, -1, -1):
        month_date = (today.replace(day=1) - timedelta(days=i * 28)).replace(day=1)
        if month_date.month == 12:
            month_end = month_date.replace(year=month_date.year + 1, month=1, day=1)
        else:
            month_end = month_date.replace(month=month_date.month + 1, day=1)

        revenue = bookings_qs.filter(
            check_in__gte=month_date,
            check_in__lt=month_end,
            status__in=['confirmed', 'checked_in', 'checked_out'],
        ).aggregate(total=Sum('amount_paid'))['total'] or 0

        data.append({
            'month': month_date.strftime('%b %Y'),
            'revenue': float(revenue),
        })
    return data

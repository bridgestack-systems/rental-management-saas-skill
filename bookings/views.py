from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.db.models import Q, Sum
from django.utils import timezone
from tenants.decorators import tenant_required
from .models import Booking, Customer
from .forms import BookingForm, CustomerForm, PaymentForm


# ─── Bookings ──────────────────────────────────────────────────────────────────

@login_required
@tenant_required
def booking_list(request):
    bookings = Booking.objects.filter(company=request.tenant).select_related(
        'property', 'customer'
    )

    # Filters
    status = request.GET.get('status', '')
    q = request.GET.get('q', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    if status:
        bookings = bookings.filter(status=status)
    if q:
        bookings = bookings.filter(
            Q(customer__first_name__icontains=q) |
            Q(customer__last_name__icontains=q) |
            Q(property__name__icontains=q) |
            Q(customer__email__icontains=q)
        )
    if date_from:
        bookings = bookings.filter(check_in__gte=date_from)
    if date_to:
        bookings = bookings.filter(check_out__lte=date_to)

    context = {
        'bookings': bookings,
        'status_choices': Booking.STATUS_CHOICES,
        'selected_status': status,
        'q': q,
        'date_from': date_from,
        'date_to': date_to,
        'total_count': bookings.count(),
    }
    return render(request, 'bookings/list.html', context)


@login_required
@tenant_required
def booking_calendar(request):
    """Calendar view - returns bookings as JSON for FullCalendar."""
    return render(request, 'bookings/calendar.html')


@login_required
@tenant_required
def booking_calendar_events(request):
    """API: Return bookings as FullCalendar events."""
    bookings = Booking.objects.filter(
        company=request.tenant,
        status__in=['pending', 'confirmed', 'checked_in', 'checked_out']
    ).select_related('property', 'customer')

    status_colors = {
        'pending': '#ffc107',
        'confirmed': '#0d6efd',
        'checked_in': '#198754',
        'checked_out': '#6c757d',
        'cancelled': '#dc3545',
    }

    events = []
    for b in bookings:
        events.append({
            'id': b.pk,
            'title': f'{b.customer.get_full_name()} @ {b.property.name}',
            'start': b.check_in.isoformat(),
            'end': b.check_out.isoformat(),
            'color': status_colors.get(b.status, '#0d6efd'),
            'url': f'/bookings/{b.pk}/',
            'extendedProps': {
                'status': b.get_status_display(),
                'guests': b.num_guests,
                'amount': str(b.total_amount),
            }
        })

    return JsonResponse(events, safe=False)


@login_required
@tenant_required
def booking_detail(request, pk):
    booking = get_object_or_404(Booking, pk=pk, company=request.tenant)
    return render(request, 'bookings/detail.html', {'booking': booking})


@login_required
@tenant_required
def booking_create(request):
    if request.method == 'POST':
        form = BookingForm(request.tenant, request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.company = request.tenant
            booking.save()
            messages.success(request, f'Booking #{booking.pk} created successfully.')
            return redirect('booking_detail', pk=booking.pk)
    else:
        # Pre-fill property from query param
        initial = {}
        prop_pk = request.GET.get('property')
        if prop_pk:
            from properties.models import Property
            try:
                prop = Property.objects.get(pk=prop_pk, company=request.tenant)
                initial['property'] = prop
                initial['price_per_night'] = prop.price_per_night
                initial['cleaning_fee'] = prop.cleaning_fee
                initial['security_deposit'] = prop.security_deposit
            except Property.DoesNotExist:
                pass
        form = BookingForm(request.tenant, initial=initial)

    return render(request, 'bookings/form.html', {
        'form': form,
        'title': 'New Booking',
        'submit_label': 'Create Booking',
    })


@login_required
@tenant_required
def booking_edit(request, pk):
    booking = get_object_or_404(Booking, pk=pk, company=request.tenant)

    if not request.user.is_manager and request.user.role == 'staff':
        # Staff can only change status
        if request.method == 'POST':
            new_status = request.POST.get('status')
            if new_status in dict(Booking.STATUS_CHOICES):
                booking.status = new_status
                booking.save(update_fields=['status', 'updated_at'])
                messages.success(request, 'Booking status updated.')
            return redirect('booking_detail', pk=booking.pk)

    if request.method == 'POST':
        form = BookingForm(request.tenant, request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, 'Booking updated.')
            return redirect('booking_detail', pk=booking.pk)
    else:
        form = BookingForm(request.tenant, instance=booking)

    return render(request, 'bookings/form.html', {
        'form': form,
        'booking': booking,
        'title': f'Edit Booking #{booking.pk}',
        'submit_label': 'Save Changes',
    })


@login_required
@tenant_required
def booking_cancel(request, pk):
    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    booking = get_object_or_404(Booking, pk=pk, company=request.tenant)

    if request.method == 'POST':
        booking.status = Booking.STATUS_CANCELLED
        booking.save(update_fields=['status', 'updated_at'])
        messages.warning(request, f'Booking #{booking.pk} cancelled.')
        return redirect('booking_list')

    return render(request, 'bookings/confirm_cancel.html', {'booking': booking})


@login_required
@tenant_required
def record_payment(request, pk):
    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    booking = get_object_or_404(Booking, pk=pk, company=request.tenant)

    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            booking.amount_paid += form.cleaned_data['amount']
            booking.save()
            messages.success(
                request,
                f'Payment of ${form.cleaned_data["amount"]:,.2f} recorded.'
            )
            return redirect('booking_detail', pk=booking.pk)
    else:
        form = PaymentForm(initial={'amount': booking.balance_due})

    return render(request, 'bookings/payment.html', {'form': form, 'booking': booking})


# ─── Customers ─────────────────────────────────────────────────────────────────

@login_required
@tenant_required
def customer_list(request):
    customers = Customer.objects.filter(company=request.tenant)

    q = request.GET.get('q', '')
    if q:
        customers = customers.filter(
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q) |
            Q(email__icontains=q) |
            Q(phone__icontains=q)
        )

    return render(request, 'bookings/customers/list.html', {
        'customers': customers,
        'q': q,
        'total_count': customers.count(),
    })


@login_required
@tenant_required
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk, company=request.tenant)
    bookings = customer.bookings.select_related('property').order_by('-check_in')

    context = {
        'customer': customer,
        'bookings': bookings,
        'total_bookings': bookings.count(),
        'total_spent': customer.total_spent(),
    }
    return render(request, 'bookings/customers/detail.html', context)


@login_required
@tenant_required
def customer_create(request):
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.company = request.tenant
            customer.save()
            messages.success(request, f'Customer {customer.get_full_name()} added.')
            # Check if we should redirect to booking creation
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('customer_detail', pk=customer.pk)
    else:
        form = CustomerForm()

    return render(request, 'bookings/customers/form.html', {
        'form': form,
        'title': 'Add Customer',
        'submit_label': 'Add Customer',
    })


@login_required
@tenant_required
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk, company=request.tenant)

    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Customer updated.')
            return redirect('customer_detail', pk=customer.pk)
    else:
        form = CustomerForm(instance=customer)

    return render(request, 'bookings/customers/form.html', {
        'form': form,
        'customer': customer,
        'title': f'Edit {customer.get_full_name()}',
        'submit_label': 'Save Changes',
    })

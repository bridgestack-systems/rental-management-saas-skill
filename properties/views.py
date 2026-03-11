from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.db.models import Q
from tenants.decorators import tenant_required
from .models import Property, PropertyPhoto
from .forms import PropertyForm, PropertyPhotoForm


@login_required
@tenant_required
def property_list(request):
    properties = Property.objects.filter(company=request.tenant)

    # Filtering
    q = request.GET.get('q', '')
    prop_type = request.GET.get('type', '')
    status = request.GET.get('status', '')

    if q:
        properties = properties.filter(
            Q(name__icontains=q) | Q(city__icontains=q) | Q(address__icontains=q)
        )
    if prop_type:
        properties = properties.filter(property_type=prop_type)
    if status:
        properties = properties.filter(status=status)

    context = {
        'properties': properties,
        'property_types': Property.PROPERTY_TYPES,
        'status_choices': Property.STATUS_CHOICES,
        'q': q,
        'selected_type': prop_type,
        'selected_status': status,
        'total_count': properties.count(),
    }
    return render(request, 'properties/list.html', context)


@login_required
@tenant_required
def property_detail(request, pk):
    prop = get_object_or_404(Property, pk=pk, company=request.tenant)
    photos = prop.photos.all()

    # Recent bookings for this property
    from bookings.models import Booking
    recent_bookings = Booking.objects.filter(
        property=prop
    ).select_related('customer').order_by('-check_in')[:5]

    context = {
        'property': prop,
        'photos': photos,
        'recent_bookings': recent_bookings,
    }
    return render(request, 'properties/detail.html', context)


@login_required
@tenant_required
def property_create(request):
    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    if request.method == 'POST':
        form = PropertyForm(request.POST, request.FILES)
        if form.is_valid():
            prop = form.save(commit=False)
            prop.company = request.tenant
            prop.save()
            messages.success(request, f'Property "{prop.name}" created successfully.')
            return redirect('property_detail', pk=prop.pk)
    else:
        form = PropertyForm()

    return render(request, 'properties/form.html', {
        'form': form,
        'title': 'Add New Property',
        'submit_label': 'Create Property',
    })


@login_required
@tenant_required
def property_edit(request, pk):
    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    prop = get_object_or_404(Property, pk=pk, company=request.tenant)

    if request.method == 'POST':
        form = PropertyForm(request.POST, request.FILES, instance=prop)
        if form.is_valid():
            form.save()
            messages.success(request, f'Property "{prop.name}" updated.')
            return redirect('property_detail', pk=prop.pk)
    else:
        form = PropertyForm(instance=prop)

    return render(request, 'properties/form.html', {
        'form': form,
        'property': prop,
        'title': f'Edit {prop.name}',
        'submit_label': 'Save Changes',
    })


@login_required
@tenant_required
def property_delete(request, pk):
    if not request.user.is_admin:
        return HttpResponseForbidden('Admin access required.')

    prop = get_object_or_404(Property, pk=pk, company=request.tenant)

    if request.method == 'POST':
        name = prop.name
        prop.delete()
        messages.success(request, f'Property "{name}" deleted.')
        return redirect('property_list')

    return render(request, 'properties/confirm_delete.html', {'property': prop})


@login_required
@tenant_required
def upload_photo(request, property_pk):
    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    prop = get_object_or_404(Property, pk=property_pk, company=request.tenant)

    if request.method == 'POST':
        form = PropertyPhotoForm(request.POST, request.FILES)
        if form.is_valid():
            photo = form.save(commit=False)
            photo.property = prop
            photo.save()
            messages.success(request, 'Photo uploaded.')
            return redirect('property_detail', pk=prop.pk)
    else:
        form = PropertyPhotoForm()

    return render(request, 'properties/upload_photo.html', {'form': form, 'property': prop})


@login_required
@tenant_required
def delete_photo(request, pk):
    if not request.user.is_manager:
        return HttpResponseForbidden('Manager access required.')

    photo = get_object_or_404(PropertyPhoto, pk=pk, property__company=request.tenant)
    property_pk = photo.property.pk
    photo.delete()
    messages.success(request, 'Photo deleted.')
    return redirect('property_detail', pk=property_pk)


@login_required
@tenant_required
def property_availability(request, pk):
    """API endpoint: returns booked dates for a property as JSON."""
    prop = get_object_or_404(Property, pk=pk, company=request.tenant)
    from bookings.models import Booking
    bookings = Booking.objects.filter(
        property=prop,
        status__in=['confirmed', 'checked_in']
    ).values('check_in', 'check_out', 'id')

    events = []
    for b in bookings:
        events.append({
            'id': b['id'],
            'start': b['check_in'].isoformat(),
            'end': b['check_out'].isoformat(),
            'title': 'Booked',
            'color': '#dc3545',
        })

    return JsonResponse({'events': events})

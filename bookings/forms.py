from django import forms
from .models import Booking, Customer


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        exclude = ['company', 'created_at']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault('class', 'form-control')
        if 'id_type' in self.fields:
            self.fields['id_type'].widget.attrs['class'] = 'form-select'


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = [
            'property', 'customer', 'check_in', 'check_out',
            'num_guests', 'price_per_night', 'cleaning_fee',
            'security_deposit', 'discount', 'amount_paid',
            'status', 'source', 'notes', 'internal_notes',
        ]
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'check_out': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'internal_notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, company, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.company = company
        # Filter to company's properties and customers
        self.fields['property'].queryset = self.fields['property'].queryset.filter(
            company=company, status='active'
        )
        self.fields['customer'].queryset = self.fields['customer'].queryset.filter(
            company=company
        )
        for name, field in self.fields.items():
            if not isinstance(field.widget, (forms.CheckboxInput, forms.DateInput, forms.Textarea)):
                field.widget.attrs.setdefault('class', 'form-control')
        for sel_field in ['property', 'customer', 'status', 'source']:
            if sel_field in self.fields:
                self.fields[sel_field].widget.attrs['class'] = 'form-select'

    def clean(self):
        cleaned_data = super().clean()
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')
        prop = cleaned_data.get('property')

        if check_in and check_out:
            if check_out <= check_in:
                raise forms.ValidationError('Check-out must be after check-in.')

        if check_in and check_out and prop:
            exclude_id = self.instance.pk if self.instance.pk else None
            if not Booking.check_availability(prop, check_in, check_out, exclude_id):
                raise forms.ValidationError(
                    f'"{prop.name}" is not available for the selected dates.'
                )
        return cleaned_data


class PaymentForm(forms.Form):
    amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2}))

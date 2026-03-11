from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import User, Company


class CompanyRegistrationForm(forms.Form):
    """Form for registering a new company (tenant)."""
    # Company info
    company_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'placeholder': 'Acme Property Management'})
    )
    company_email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'company@example.com'})
    )
    company_phone = forms.CharField(max_length=30, required=False)
    subdomain = forms.SlugField(
        max_length=50,
        widget=forms.TextInput(attrs={'placeholder': 'acme'}),
        help_text='Your subdomain: acme.localhost:8000'
    )
    # Admin user info
    first_name = forms.CharField(max_length=100)
    last_name = forms.CharField(max_length=100)
    email = forms.EmailField()
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirm Password', widget=forms.PasswordInput)

    def clean_subdomain(self):
        subdomain = self.cleaned_data['subdomain'].lower()
        if Company.objects.filter(slug=subdomain).exists():
            raise forms.ValidationError('This subdomain is already taken.')
        reserved = ['www', 'admin', 'api', 'app', 'mail', 'smtp', 'localhost']
        if subdomain in reserved:
            raise forms.ValidationError('This subdomain is reserved.')
        return subdomain

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Passwords do not match.')
        return cleaned_data


class TenantLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'placeholder': 'Username', 'autofocus': True})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Password'})
    )


class UserInviteForm(forms.ModelForm):
    password1 = forms.CharField(label='Password', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirm Password', widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'role', 'phone']

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Passwords do not match.')
        return cleaned_data


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'avatar']


class CompanySettingsForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['name', 'email', 'phone', 'address', 'logo']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

import datetime
import re

from django import forms
from django.core.exceptions import ValidationError

from .models import Locality, PG


class VisitRequestForm(forms.Form):
    """Form for prospective tenants to request a PG visit."""

    visitor_name = forms.CharField(max_length=50, label='Your Name')
    phone = forms.CharField(max_length=10, label='Phone Number')
    email = forms.EmailField(label='Email Address')
    visit_date = forms.DateField(
        label='Preferred Visit Date',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    people_count = forms.IntegerField(
        min_value=1,
        max_value=4,
        initial=1,
        label='Number of People (1–4)',
        widget=forms.NumberInput(attrs={'min': 1, 'max': 4}),
    )

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        if not re.fullmatch(r'[6-9]\d{9}', phone):
            raise ValidationError(
                'Enter a valid 10-digit Indian mobile number starting with 6–9.'
            )
        return phone

    def clean_visit_date(self):
        visit_date = self.cleaned_data.get('visit_date')
        if visit_date and visit_date < datetime.date.today():
            raise ValidationError('Visit date cannot be in the past.')
        return visit_date


class PGForm(forms.ModelForm):
    """ModelForm for creating and editing PG listings."""

    class Meta:
        model = PG
        fields = [
            'name',
            'locality',
            'monthly_rent',
            'gender_type',
            'available_beds',
            'photo',
            'latitude',
            'longitude',
        ]
        widgets = {
            'monthly_rent': forms.NumberInput(attrs={'min': 1500, 'max': 40000}),
            'available_beds': forms.NumberInput(attrs={'min': 0, 'max': 20}),
        }
        help_texts = {
            'monthly_rent': 'Rent per bed in ₹',
        }

    def clean_monthly_rent(self):
        rent = self.cleaned_data.get('monthly_rent')
        if rent is not None and (rent < 1500 or rent > 40000):
            raise ValidationError(
                'Monthly rent must be between ₹1,500 and ₹40,000.'
            )
        return rent


class LocalityForm(forms.ModelForm):
    """ModelForm for adding a new Locality."""

    class Meta:
        model = Locality
        fields = ['name', 'city']

import os

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from .models import Profile

ALLOWED_PHOTO_EXTENSIONS = {'.jpg', '.jpeg', '.png'}
MAX_PHOTO_SIZE_BYTES = 1024 * 1024  # 1 MB


class SignupForm(UserCreationForm):
    """Registration form with required email and Owner/Tenant role selection."""

    ROLE_CHOICES = [
        ('Tenant', 'Tenant'),
        ('Owner', 'Owner'),
    ]

    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=ROLE_CHOICES)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    """Form for editing a member's profile details and avatar."""

    class Meta:
        model = Profile
        fields = ['full_name', 'phone', 'photo']

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        if photo and isinstance(photo, UploadedFile):
            ext = os.path.splitext(photo.name)[1].lower()
            if ext not in ALLOWED_PHOTO_EXTENSIONS:
                raise ValidationError(
                    'Only .jpg, .jpeg, and .png image files are allowed.'
                )
            if photo.size > MAX_PHOTO_SIZE_BYTES:
                raise ValidationError('Profile photo size must not exceed 1 MB.')
        return photo


class OtpVerifyForm(forms.Form):
    """Form for entering the 6-digit password reset OTP."""

    otp = forms.CharField(
        max_length=6,
        min_length=6,
        label='6-Digit OTP',
        widget=forms.TextInput(attrs={'placeholder': 'Enter 6-digit OTP'}),
    )

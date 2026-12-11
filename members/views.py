import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.mail import send_mail
from django.shortcuts import redirect, render

from listings.models import Booking, PG

from .forms import OtpVerifyForm, ProfileForm, SignupForm
from .models import Profile
from .sms import send_sms

MAX_OTP_ATTEMPTS = 3


def _ensure_owner_permissions(group):
    """Ensure the Owner group has add, change, and delete permissions on PG."""
    pg_ct = ContentType.objects.get_for_model(PG)
    codenames = ('add_pg', 'change_pg', 'delete_pg')
    perms = Permission.objects.filter(content_type=pg_ct, codename__in=codenames)
    group.permissions.add(*perms)


def signup(request):
    """Register a user and assign them to the Owner or Tenant group."""
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = form.cleaned_data['role']
            group, _ = Group.objects.get_or_create(name=role)
            if role == 'Owner':
                _ensure_owner_permissions(group)
            user.groups.add(group)
            Profile.objects.get_or_create(user=user)
            login(request, user, backend='members.backends.EmailOrUsernameBackend')
            messages.success(request, f'Welcome to StayFinder, {user.username}!')
            return redirect('dashboard')
    else:
        form = SignupForm()
    return render(request, 'members/signup.html', {'form': form})


def login_view(request):
    """Log in a user using username or email via EmailOrUsernameBackend."""
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            next_url = request.POST.get('next') or request.GET.get('next')
            return redirect(next_url or settings.LOGIN_REDIRECT_URL)
    else:
        form = AuthenticationForm(request)
    return render(request, 'members/login.html', {'form': form})


def logout_view(request):
    """Log out the current user and redirect to home."""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')


@login_required
def dashboard(request):
    """Render role-specific dashboard for Owner or Tenant."""
    is_owner = request.user.groups.filter(name='Owner').exists()
    if is_owner:
        my_pgs = PG.objects.select_related('locality').filter(owner=request.user)
        return render(
            request,
            'members/owner_dashboard.html',
            {'pgs': my_pgs},
        )
    recent_bookings = (
        Booking.objects.filter(tenant=request.user)
        .select_related('pg__locality')
        .order_by('-created_at')[:5]
    )
    return render(
        request,
        'members/tenant_dashboard.html',
        {'bookings': recent_bookings},
    )


@login_required
def my_bookings(request):
    """Show all bookings for the authenticated tenant, newest first."""
    bookings = (
        Booking.objects.filter(tenant=request.user)
        .select_related('pg__locality')
        .order_by('-created_at')
    )
    return render(request, 'members/my_bookings.html', {'bookings': bookings})


def profile_edit(request):
    """Allow authenticated users to edit their profile and upload a photo."""
    if not request.user.is_authenticated:
        return redirect(settings.LOGIN_URL)

    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile_edit')
    else:
        form = ProfileForm(instance=profile)

    return render(
        request,
        'members/profile_edit.html',
        {'form': form, 'profile': profile},
    )


def forgot_password(request):
    """Generate a 6-digit session OTP and deliver it via email and SMS."""
    if request.method == 'POST':
        identifier = request.POST.get('identifier', '').strip()
        UserModel = get_user_model()
        user = (
            UserModel.objects.filter(email=identifier).first()
            or UserModel.objects.filter(username=identifier).first()
        )
        if not user:
            messages.error(request, 'No account found with that email or username.')
        else:
            otp = f"{secrets.randbelow(1000000):06d}"
            request.session['otp_code'] = otp
            request.session['otp_user_id'] = user.pk
            request.session['otp_attempts'] = 0
            request.session['otp_verified'] = False
            request.session.set_expiry(settings.OTP_VALIDITY_SECONDS)

            if user.email:
                send_mail(
                    subject='StayFinder Password Reset OTP',
                    message=(
                        f'Your 6-digit password reset OTP is {otp}. '
                        f'It is valid for {settings.OTP_VALIDITY_SECONDS // 60} minutes.'
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                )

            profile = Profile.objects.filter(user=user).first()
            if profile and profile.phone:
                send_sms(
                    profile.phone,
                    f'StayFinder OTP: {otp} (valid for 5 minutes).',
                )

            messages.success(
                request,
                'A 6-digit OTP has been sent. Please enter it below to verify.',
            )
            return redirect('verify_otp')

    return render(request, 'members/forgot_password.html')


def verify_otp(request):
    """Verify the session-stored OTP with a maximum of 3 attempts."""
    if not request.session.get('otp_code') or not request.session.get('otp_user_id'):
        messages.error(request, 'OTP session expired or missing. Please request a new OTP.')
        return redirect('forgot_password')

    if request.method == 'POST':
        form = OtpVerifyForm(request.POST)
        if form.is_valid():
            entered_otp = form.cleaned_data['otp'].strip()
            expected_otp = request.session.get('otp_code')
            attempts = request.session.get('otp_attempts', 0) + 1
            request.session['otp_attempts'] = attempts

            if entered_otp == expected_otp:
                request.session['otp_verified'] = True
                return redirect('reset_password')

            if attempts >= MAX_OTP_ATTEMPTS:
                for key in ('otp_code', 'otp_user_id', 'otp_attempts', 'otp_verified'):
                    request.session.pop(key, None)
                messages.error(
                    request,
                    'Maximum OTP attempts (3) exceeded. Please request a new OTP.',
                )
                return redirect('forgot_password')

            remaining = MAX_OTP_ATTEMPTS - attempts
            messages.error(
                request,
                f'Invalid OTP. {remaining} attempt(s) remaining.',
            )
    else:
        form = OtpVerifyForm()

    return render(request, 'members/verify_otp.html', {'form': form})


def reset_password(request):
    """Reset the user's password once otp_verified is True in the session."""
    if not request.session.get('otp_verified'):
        messages.error(request, 'Please verify your OTP before resetting your password.')
        return redirect('forgot_password')

    user_id = request.session.get('otp_user_id')
    UserModel = get_user_model()
    user = UserModel.objects.filter(pk=user_id).first()
    if not user:
        request.session.flush()
        messages.error(request, 'User account not found.')
        return redirect('forgot_password')

    if request.method == 'POST':
        form = SetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            request.session.flush()
            messages.success(request, 'Password reset successful. Please log in.')
            return redirect('login')
    else:
        form = SetPasswordForm(user)

    return render(request, 'members/reset_password.html', {'form': form})

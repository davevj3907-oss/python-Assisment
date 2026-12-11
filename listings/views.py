import json
import os

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.mail import EmailMultiAlternatives
from django.db.models import Avg, Count, Max, Min, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.html import strip_tags
from django.views.decorators.http import require_POST

from .forms import LocalityForm, PGForm, VisitRequestForm
from .models import Booking, Locality, PG
from .utils import haversine

DEFAULT_LAT = 23.0225
DEFAULT_LNG = 72.5714
DEFAULT_RADIUS_KM = 5.0


def home(request):
    """Render the StayFinder landing page with newest PG listings."""
    featured_pgs = PG.objects.select_related('locality').order_by('-id')[:6]
    return render(request, 'listings/home.html', {'featured_pgs': featured_pgs})


def pg_list(request):
    """List all PGs with locality preloaded."""
    pgs = PG.objects.select_related('locality').all()
    return render(request, 'listings/pg_list.html', {'pgs': pgs})


def pg_detail(request, pk):
    """Show full details, yearly rent calculator, map embed, and booking CTA for a PG."""
    pg = get_object_or_404(PG.objects.select_related('locality', 'owner'), pk=pk)
    return render(request, 'listings/pg_detail.html', {'pg': pg})


@login_required
@permission_required('listings.add_pg', raise_exception=True)
def add_pg(request):
    """Create a new PG listing owned by the logged-in user."""
    if request.method == 'POST':
        form = PGForm(request.POST, request.FILES)
        if form.is_valid():
            pg = form.save(commit=False)
            pg.owner = request.user
            pg.save()
            messages.success(request, f'PG "{pg.name}" added successfully.')
            return redirect('pg_detail', pk=pg.pk)
    else:
        form = PGForm()
    return render(
        request,
        'listings/pg_form.html',
        {'form': form, 'page_title': 'Add New PG'},
    )


@login_required
@permission_required('listings.change_pg', raise_exception=True)
def edit_pg(request, pk):
    """Edit an existing PG listing."""
    pg = get_object_or_404(PG, pk=pk)
    if request.method == 'POST':
        form = PGForm(request.POST, request.FILES, instance=pg)
        if form.is_valid():
            form.save()
            messages.success(request, f'PG "{pg.name}" updated successfully.')
            return redirect('pg_detail', pk=pg.pk)
    else:
        form = PGForm(instance=pg)
    return render(
        request,
        'listings/pg_form.html',
        {'form': form, 'pg': pg, 'page_title': f'Edit {pg.name}'},
    )


@login_required
@permission_required('listings.delete_pg', raise_exception=True)
def delete_pg(request, pk):
    """Confirm deletion on GET and delete the PG only on POST."""
    pg = get_object_or_404(PG, pk=pk)
    if request.method == 'POST':
        name = pg.name
        pg.delete()
        messages.success(request, f'PG "{name}" has been deleted.')
        return redirect('pg_list')
    return render(request, 'listings/delete_pg_confirm.html', {'pg': pg})


@login_required
def add_locality(request):
    """Add a new locality and redirect back to add_pg."""
    if request.method == 'POST':
        form = LocalityForm(request.POST)
        if form.is_valid():
            locality = form.save()
            messages.success(request, f'Locality "{locality}" added.')
            return redirect('add_pg')
    else:
        form = LocalityForm()
    return render(request, 'listings/locality_form.html', {'form': form})


@require_POST
def update_beds(request, pk):
    """AJAX endpoint to update available_beds (0..20) via JSON POST."""
    pg = get_object_or_404(PG, pk=pk)
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    if not isinstance(payload, dict):
        return JsonResponse({'error': 'Expected a JSON object.'}, status=400)

    raw_beds = payload.get('available_beds', payload.get('beds'))
    if isinstance(raw_beds, bool) or not isinstance(raw_beds, int):
        return JsonResponse(
            {'error': 'Available beds must be an integer between 0 and 20.'},
            status=400,
        )
    if raw_beds < 0 or raw_beds > 20:
        return JsonResponse(
            {'error': 'Available beds must be between 0 and 20.'},
            status=400,
        )

    pg.available_beds = raw_beds
    pg.save(update_fields=['available_beds'])
    return JsonResponse(
        {
            'ok': True,
            'pg_id': pg.pk,
            'available_beds': pg.available_beds,
            'message': f'Updated available beds for {pg.name} to {pg.available_beds}.',
        }
    )


def pg_search(request):
    """Search PGs by query, gender, and max rent, excluding sold-out PGs."""
    q = request.GET.get('q', '').strip()
    gender = request.GET.get('gender', '').strip()
    max_rent_raw = request.GET.get('max_rent', '').strip()

    pgs = PG.objects.select_related('locality').exclude(available_beds=0)

    if q:
        pgs = pgs.filter(
            Q(name__icontains=q)
            | Q(locality__name__icontains=q)
            | Q(locality__city__icontains=q)
        )
    if gender in ('Boys', 'Girls', 'Any'):
        pgs = pgs.filter(gender_type=gender)
    if max_rent_raw:
        try:
            max_rent_val = int(max_rent_raw)
            if max_rent_val > 0:
                pgs = pgs.filter(monthly_rent__lte=max_rent_val)
        except ValueError:
            messages.error(request, 'Max rent must be a valid number.')

    return render(
        request,
        'listings/pg_search.html',
        {
            'pgs': pgs,
            'q': q,
            'gender': gender,
            'max_rent': max_rent_raw,
        },
    )


def pg_stats(request):
    """Display aggregate rent statistics and per-locality PG counts."""
    summary = PG.objects.aggregate(
        total_pgs=Count('id'),
        avg_rent=Avg('monthly_rent'),
        min_rent=Min('monthly_rent'),
        max_rent=Max('monthly_rent'),
    )
    localities = Locality.objects.annotate(pg_count=Count('pg')).order_by('-pg_count')
    return render(
        request,
        'listings/pg_stats.html',
        {'summary': summary, 'localities': localities},
    )


def locality_overview(request):
    """List all localities with their prefetched PGs."""
    localities = Locality.objects.prefetch_related('pg_set').all()
    return render(
        request,
        'listings/locality_overview.html',
        {'localities': localities},
    )


def nearby_pgs(request):
    """Find PGs within radius_km of given coordinates, sorted nearest first."""
    lat_raw = request.GET.get('lat', str(DEFAULT_LAT)).strip()
    lng_raw = request.GET.get('lng', str(DEFAULT_LNG)).strip()
    radius_raw = request.GET.get('radius_km', str(DEFAULT_RADIUS_KM)).strip()

    error_message = None
    results = []
    lat = DEFAULT_LAT
    lng = DEFAULT_LNG
    radius_km = DEFAULT_RADIUS_KM

    try:
        lat = float(lat_raw) if lat_raw else DEFAULT_LAT
        lng = float(lng_raw) if lng_raw else DEFAULT_LNG
        radius_km = float(radius_raw) if radius_raw else DEFAULT_RADIUS_KM
        if radius_km < 0:
            raise ValueError('Radius cannot be negative.')
    except ValueError:
        error_message = 'Invalid coordinates or radius. Please enter valid numeric values.'
    else:
        candidates = (
            PG.objects.select_related('locality')
            .filter(latitude__isnull=False, longitude__isnull=False)
        )
        for pg in candidates:
            dist = haversine(lat, lng, pg.latitude, pg.longitude)
            if dist <= radius_km:
                results.append({'pg': pg, 'distance_km': round(dist, 1)})
        results.sort(key=lambda item: item['distance_km'])

    return render(
        request,
        'listings/nearby_pgs.html',
        {
            'results': results,
            'lat': lat_raw or DEFAULT_LAT,
            'lng': lng_raw or DEFAULT_LNG,
            'radius_km': radius_raw or DEFAULT_RADIUS_KM,
            'error_message': error_message,
        },
    )


def visit_request(request):
    """Handle PG visit request form, log to file, and send HTML email."""
    submitted = False
    if request.method == 'POST':
        form = VisitRequestForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            log_path = settings.BASE_DIR / 'visit_requests.txt'
            log_line = (
                f"{data['visitor_name']} | {data['phone']} | {data['email']} | "
                f"{data['visit_date']} | people={data['people_count']}\n"
            )
            with open(log_path, 'a', encoding='utf-8') as f:
                f.write(log_line)

            top_pgs = PG.objects.select_related('locality').all()[:3]
            html_content = render_to_string(
                'listings/emails/visit_email.html',
                {'data': data, 'pgs': top_pgs},
            )
            text_content = strip_tags(html_content)
            email = EmailMultiAlternatives(
                subject='StayFinder Visit Request Confirmation',
                body=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[data['email']],
            )
            email.attach_alternative(html_content, 'text/html')
            email.send()

            submitted = True
            messages.success(
                request,
                'Your visit request has been recorded and a confirmation email has been sent.',
            )
            form = VisitRequestForm()
    else:
        form = VisitRequestForm()

    return render(
        request,
        'listings/visit_request.html',
        {'form': form, 'submitted': submitted},
    )


@login_required
def book_pg(request, pk):
    """Create a pending ₹1,000 token Booking for a PG on POST."""
    pg = get_object_or_404(PG, pk=pk)
    if request.method != 'POST':
        return redirect('pg_detail', pk=pg.pk)

    if pg.available_beds < 1:
        messages.error(request, 'Sorry, no beds are currently available in this PG.')
        return redirect('pg_detail', pk=pg.pk)

    booking = Booking.objects.create(
        tenant=request.user,
        pg=pg,
        token_amount=1000,
        status='pending',
    )
    return redirect('booking_detail', pk=booking.pk)


@login_required
def booking_detail(request, pk):
    """Display booking summary and payment options."""
    booking = get_object_or_404(
        Booking.objects.select_related('pg', 'pg__locality', 'tenant'),
        pk=pk,
        tenant=request.user,
    )
    api_checkout_configured = bool(
        (os.environ.get('RAZORPAY_KEY_ID') and os.environ.get('RAZORPAY_KEY_SECRET'))
        or os.environ.get('STRIPE_SECRET_KEY')
    )
    razorpay_me_base = getattr(settings, 'RAZORPAY_ME_URL', '').rstrip('/')
    razorpay_me_link = razorpay_me_base if razorpay_me_base else ''
    return render(
        request,
        'listings/booking_detail.html',
        {
            'booking': booking,
            'api_checkout_configured': api_checkout_configured,
            'razorpay_me_link': razorpay_me_link,
        },
    )


def _confirm_booking_paid(booking):
    """Mark a pending booking as paid and decrement available_beds by 1."""
    if booking.status == 'pending':
        booking.status = 'paid'
        booking.save(update_fields=['status'])
        if booking.pg.available_beds > 0:
            booking.pg.available_beds -= 1
            booking.pg.save(update_fields=['available_beds'])


@login_required
def create_checkout(request, pk):
    """Initialize Razorpay test checkout (or Stripe fallback) for the ₹1,000 token."""
    booking = get_object_or_404(
        Booking.objects.select_related('pg', 'tenant'),
        pk=pk,
        tenant=request.user,
    )
    if booking.status == 'paid':
        messages.info(request, 'This booking is already paid.')
        return redirect('booking_detail', pk=booking.pk)

    rzp_key_id = os.environ.get('RAZORPAY_KEY_ID')
    rzp_key_secret = os.environ.get('RAZORPAY_KEY_SECRET')
    if rzp_key_id and rzp_key_secret:
        try:
            import razorpay

            client = razorpay.Client(auth=(rzp_key_id, rzp_key_secret))
            amount_paise = booking.token_amount * 100
            order = client.order.create(
                {
                    'amount': amount_paise,
                    'currency': 'INR',
                    'receipt': f'booking_{booking.pk}',
                    'payment_capture': 1,
                }
            )
            booking.razorpay_order_id = order['id']
            booking.save(update_fields=['razorpay_order_id'])
            return render(
                request,
                'listings/razorpay_checkout.html',
                {
                    'booking': booking,
                    'razorpay_key_id': rzp_key_id,
                    'order_id': order['id'],
                    'amount_paise': amount_paise,
                },
            )
        except Exception as exc:
            messages.error(request, f'Razorpay initialization failed: {exc}')
            return redirect('booking_detail', pk=booking.pk)

    stripe_key = os.environ.get('STRIPE_SECRET_KEY')
    if stripe_key:
        try:
            import stripe

            stripe.api_key = stripe_key
            success_url = (
                request.build_absolute_uri(reverse('payment_success'))
                + '?session_id={CHECKOUT_SESSION_ID}'
            )
            cancel_url = request.build_absolute_uri(reverse('payment_cancel'))

            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                mode='payment',
                line_items=[
                    {
                        'price_data': {
                            'currency': 'inr',
                            'unit_amount': 100000,
                            'product_data': {
                                'name': f'Bed Token Booking - {booking.pg.name}',
                            },
                        },
                        'quantity': 1,
                    }
                ],
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={'booking_id': str(booking.pk)},
            )
            booking.stripe_session_id = session.id
            booking.save(update_fields=['stripe_session_id'])
            return redirect(session.url)
        except Exception as exc:
            messages.error(request, f'Payment initialization failed: {exc}')
            return redirect('booking_detail', pk=booking.pk)

    messages.error(
        request,
        'Razorpay is not configured. Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in your environment.',
    )
    return redirect('booking_detail', pk=booking.pk)


def payment_success(request):
    """Verify Razorpay signature or Stripe Checkout session and confirm bed reservation."""
    if request.method == 'POST' and request.POST.get('razorpay_order_id'):
        order_id = request.POST.get('razorpay_order_id', '').strip()
        payment_id = request.POST.get('razorpay_payment_id', '').strip()
        signature = request.POST.get('razorpay_signature', '').strip()

        booking = get_object_or_404(
            Booking.objects.select_related('pg', 'pg__locality'),
            razorpay_order_id=order_id,
        )

        rzp_key_id = os.environ.get('RAZORPAY_KEY_ID')
        rzp_key_secret = os.environ.get('RAZORPAY_KEY_SECRET')
        if rzp_key_id and rzp_key_secret:
            try:
                import razorpay

                client = razorpay.Client(auth=(rzp_key_id, rzp_key_secret))
                client.utility.verify_payment_signature(
                    {
                        'razorpay_order_id': order_id,
                        'razorpay_payment_id': payment_id,
                        'razorpay_signature': signature,
                    }
                )
                booking.razorpay_payment_id = payment_id
                booking.save(update_fields=['razorpay_payment_id'])
                _confirm_booking_paid(booking)
            except Exception as exc:
                booking.status = 'failed'
                booking.save(update_fields=['status'])
                messages.error(request, f'Razorpay verification failed: {exc}')

        return render(request, 'listings/payment_success.html', {'booking': booking})

    session_id = request.GET.get('session_id', '').strip()
    if not session_id:
        messages.error(request, 'Missing payment verification details.')
        return render(request, 'listings/payment_success.html', {'booking': None})

    booking = get_object_or_404(
        Booking.objects.select_related('pg', 'pg__locality'),
        stripe_session_id=session_id,
    )

    stripe_key = os.environ.get('STRIPE_SECRET_KEY')
    if stripe_key:
        try:
            import stripe

            stripe.api_key = stripe_key
            session = stripe.checkout.Session.retrieve(session_id)
            if session.payment_status == 'paid':
                _confirm_booking_paid(booking)
        except Exception as exc:
            messages.error(request, f'Could not verify Stripe session: {exc}')

    return render(request, 'listings/payment_success.html', {'booking': booking})


def payment_cancel(request):
    """Render payment cancellation page."""
    return render(request, 'listings/payment_cancel.html')

# StayFinder Project (PG & Hostel Finder)

A Django application (`stayfinder_project`) with `listings` and `members` apps for discovering PGs & Hostels, searching by filters or GPS distance, requesting visits, managing listings, and reserving beds with Stripe token payments.

## Setup

1. Create and activate a virtual environment, then install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create the MySQL database (`stayfinder_db`) and configure environment variables.

3. Run migrations and start the development server:
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

## Environment Variables

Configure these variables in your environment (never commit secrets):

- `SECRET_KEY` — Django secret key
- `DEBUG` — Set to `1` for development or `0` for production
- `ALLOWED_HOSTS` — Comma-separated hostnames
- `DB_NAME` — MySQL database name (default: `stayfinder_db`)
- `DB_USER` — MySQL username
- `DB_PASSWORD` — MySQL password
- `DB_HOST` — MySQL host (default: `localhost`)
- `DB_PORT` — MySQL port (default: `3306`)
- `USE_SMTP` — Set to `1` to enable SMTP email; otherwise uses console backend
- `EMAIL_HOST` — SMTP server hostname
- `EMAIL_PORT` — SMTP port (default: `587`)
- `EMAIL_HOST_USER` — SMTP username
- `EMAIL_HOST_PASSWORD` — SMTP password
- `DEFAULT_FROM_EMAIL` — Sender email address
- `RAZORPAY_KEY_ID` — Razorpay Key ID (Test mode: `rzp_test_...`) for ₹1,000 token Checkout
- `RAZORPAY_KEY_SECRET` — Razorpay Key Secret for order creation and signature verification
- `STRIPE_SECRET_KEY` — Optional Stripe secret key fallback for INR ₹1,000 token Checkout sessions
- `TWILIO_ACCOUNT_SID` — Twilio Account SID for OTP SMS
- `TWILIO_AUTH_TOKEN` — Twilio Auth Token for OTP SMS
- `TWILIO_FROM` — Twilio sender phone number

## Verification Scripts

- `python structure_check.py` — Prints line counts for core project files and checks `stayfinder_project/models.py`.
- `python haversine_test.py` — Validates the Haversine distance utility.

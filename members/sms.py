import os


def send_sms(to_number, text):
    """Send an SMS via Twilio when configured, or print to terminal as fallback."""
    account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
    auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
    from_number = os.environ.get('TWILIO_FROM')

    if account_sid and auth_token and from_number and to_number:
        try:
            from twilio.rest import Client

            client = Client(account_sid, auth_token)
            client.messages.create(
                body=text,
                from_=from_number,
                to=to_number,
            )
            return True
        except Exception as exc:
            print(f"[SMS ERROR] Could not send SMS to {to_number}: {exc}")

    print(f"[SMS FALLBACK] To: {to_number} | Message: {text}")
    return False

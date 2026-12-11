from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from listings.models import PG


def send_digest(recipients):
    """Send an HTML digest email showcasing the 3 newest PGs to recipients."""
    if not recipients:
        return 0

    newest_pgs = PG.objects.select_related('locality').order_by('-id')[:3]
    html_body = render_to_string(
        'members/emails/digest_email.html',
        {'pgs': newest_pgs},
    )
    text_body = strip_tags(html_body)

    connection = get_connection()
    email = EmailMultiAlternatives(
        subject='StayFinder Digest: Newest PGs & Hostels',
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=list(recipients),
        connection=connection,
    )
    email.attach_alternative(html_body, 'text/html')
    return email.send()

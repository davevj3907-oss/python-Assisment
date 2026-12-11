import time

from django.conf import settings
from django.contrib.auth import logout


class IdleLogoutMiddleware:
    """Log out authenticated users whose session has been idle past IDLE_LIMIT_SECONDS."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            now = time.time()
            last_activity = request.session.get('last_activity')
            idle_limit = getattr(settings, 'IDLE_LIMIT_SECONDS', 900)
            if last_activity is not None and (now - last_activity) > idle_limit:
                logout(request)
            else:
                request.session['last_activity'] = now
        return self.get_response(request)

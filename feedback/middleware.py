import traceback
import logging

from django.core.exceptions import PermissionDenied
from django.http import Http404

from .models import ErrorReport
from .services import create_server_report, notify_admin


class ErrorCaptureMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, (Http404, PermissionDenied)):
            return None

        try:
            route = getattr(getattr(request, 'resolver_match', None), 'route', 'unresolved')
            report = create_server_report(
                page_url='/' + route,
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                exception_type=type(exception).__name__,
                traceback_text='\n'.join(f'{frame.name}:{frame.lineno}' for frame in traceback.extract_tb(exception.__traceback__)),
                user=getattr(request, "user", None),
            )
            request._error_report_id = report.pk
            notify_admin(report)
        except Exception:
            # Reporting must never hide the original error (including database outages).
            logging.getLogger(__name__).error('Server error reporting unavailable; type=%s', type(exception).__name__)
        return None

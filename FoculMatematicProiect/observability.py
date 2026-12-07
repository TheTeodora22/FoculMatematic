import logging
from contextvars import ContextVar
from uuid import uuid4

request_id = ContextVar('request_id', default='-')


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id.get()
        if record.name.startswith(('django.request', 'django.security')):
            record.msg = 'HTTP request rejected or failed; status=%s'
            record.args = (getattr(record, 'status_code', 'unknown'),)
            record.exc_info = None
            record.exc_text = None
        return True


class RequestIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Generate locally: never trust or log arbitrary client-provided strings.
        request.request_id = uuid4().hex
        token = request_id.set(request.request_id)
        try:
            response = self.get_response(request)
            response['X-Request-ID'] = request.request_id
            return response
        finally:
            request_id.reset(token)

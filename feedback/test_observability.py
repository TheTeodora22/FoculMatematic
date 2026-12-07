from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, RequestFactory, override_settings
from .middleware import ErrorCaptureMiddleware
from .models import ErrorReport
from .services import notify_admin


class ObservabilityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user('telemetry-user')
        self.client.force_login(self.user)

    def test_client_report_is_bounded_and_deduplicated(self):
        payload = {'code': 'server', 'question_id': 123, 'request_id': 'a'*32}
        for _ in range(2):
            self.assertEqual(self.client.post('/feedback/client-error/', payload, content_type='application/json').status_code, 202)
        self.assertEqual(ErrorReport.objects.count(), 1)
        self.assertIn('a'*32, ErrorReport.objects.get().traceback)

    def test_client_report_rejects_answer_payloads_and_arbitrary_text(self):
        for data in ({'code': 'server', 'question_id': 123, 'answers': 'secret'},
                     {'code': 'secret error text', 'question_id': 123},
                     {'code': 'server', 'question_id': 123, 'request_id': 'secret'}):
            self.assertEqual(self.client.post('/feedback/client-error/', data, content_type='application/json').status_code, 400)
        self.assertFalse(ErrorReport.objects.exists())

    def test_reporting_database_failure_does_not_replace_original_exception(self):
        request = RequestFactory().get('/fixture/?password=secret')
        with patch('feedback.middleware.create_server_report', side_effect=RuntimeError('database unavailable')):
            self.assertIsNone(ErrorCaptureMiddleware(lambda request: None).process_exception(request, ValueError('secret')))

    def test_server_reports_store_route_pattern_without_reset_tokens(self):
        from types import SimpleNamespace
        request = RequestFactory().get('/accounts/reset/private-user/private-token/?password=secret')
        request.resolver_match = SimpleNamespace(route='accounts/reset/<uidb64>/<token>/')
        ErrorCaptureMiddleware(lambda request: None).process_exception(request, ValueError('private-token'))
        report = ErrorReport.objects.get()
        self.assertEqual(report.page_url, '/accounts/reset/<uidb64>/<token>/')
        self.assertNotIn('private-token', report.traceback)

    @override_settings(FEEDBACK_NOTIFY_EMAIL='alerts@example.invalid')
    def test_duplicate_server_notifications_are_limited(self):
        report = ErrorReport.objects.create(kind='server', page_url='/fixture/', exception_type='Example')
        with patch('feedback.services.send_mail') as send:
            notify_admin(report)
            notify_admin(report)
        self.assertEqual(send.call_count, 1)

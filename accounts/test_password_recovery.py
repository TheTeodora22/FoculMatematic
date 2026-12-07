from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PasswordRecoveryTests(TestCase):
    def test_registered_user_receives_reset_link(self):
        get_user_model().objects.create_user('recover-user', email='recover@example.invalid', password='Private-password-123!')
        response = self.client.post(reverse('password_reset'), {'email': 'recover@example.invalid'})
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/accounts/reset/', mail.outbox[0].body)

    def test_unknown_email_gets_same_public_response_without_mail(self):
        response = self.client.post(reverse('password_reset'), {'email': 'unknown@example.invalid'})
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 0)

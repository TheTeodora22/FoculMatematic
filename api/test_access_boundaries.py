from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from quizzes.models import Quiz, QuizAttempt


class AccessBoundaryTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user('owner')
        self.other = get_user_model().objects.create_user('other')
        self.quiz = Quiz.objects.create(title='Access fixture')
        self.attempt = QuizAttempt.objects.create(user=self.owner, quiz=self.quiz)

    def test_private_api_endpoints_require_authentication(self):
        for name, args in [('api_quiz_list', []), ('api_quiz_detail', [self.quiz.pk]),
                           ('api_attempt_detail', [self.attempt.pk]), ('api_profile', []), ('api_battlepass', [])]:
            self.assertIn(self.client.get(reverse(name, args=args)).status_code, [401, 403])
        response = self.client.post(reverse('api_quiz_submit', args=[self.quiz.pk]), {}, content_type='application/json')
        self.assertIn(response.status_code, [401, 403])

    def test_other_user_cannot_read_owner_attempt(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse('api_attempt_detail', args=[self.attempt.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('quiz_result', args=[self.quiz.pk, self.attempt.pk])).status_code, 404)

    def test_profile_update_cannot_award_xp_or_modify_other_user(self):
        self.client.force_login(self.other)
        self.client.patch(reverse('api_profile'), {'xp': 999999, 'level': 100, 'user': self.owner.pk}, content_type='application/json')
        self.owner.profile.refresh_from_db()
        self.other.profile.refresh_from_db()
        self.assertEqual(self.owner.profile.xp, 0)
        self.assertEqual(self.other.profile.xp, 0)

    def test_analytics_dashboard_is_not_available_to_student(self):
        self.client.force_login(self.other)
        self.assertIn(self.client.get(reverse('analytics_dashboard')).status_code, [302, 403])

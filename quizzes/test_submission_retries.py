from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .mode_services import build_training_payload, submit_training_answer
from .models import AnswerOption, Question, Quiz, QuizAttempt
from .services import QuizSubmitError, submit_quiz_attempt


class SubmissionRetryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('retry-student')
        self.quiz = Quiz.objects.create(title='Retry fixture')
        self.question = Question.objects.create(quiz=self.quiz, text='2+2?', points=10,
                                               explanation='2 + 2 = 4.')
        self.correct = AnswerOption.objects.create(question=self.question, text='4', is_correct=True)
        self.wrong = AnswerOption.objects.create(question=self.question, text='5')
        self.answers = {self.question.pk: self.correct.pk}

    def test_retry_returns_original_attempt_and_does_not_change_xp(self):
        first = submit_quiz_attempt(self.user, self.quiz, self.answers, 'request-a')
        again = submit_quiz_attempt(self.user, self.quiz, self.answers, 'request-a')
        self.assertEqual(first['attempt'].pk, again['attempt'].pk)
        self.assertEqual(again['xp_gained'], 0)
        self.assertEqual(QuizAttempt.objects.count(), 1)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.xp, 10)

    def test_new_attempt_with_same_answers_still_works(self):
        submit_quiz_attempt(self.user, self.quiz, self.answers, 'request-a')
        result = submit_quiz_attempt(self.user, self.quiz, self.answers, 'request-b')
        self.assertEqual(result['xp_gained'], 10)
        self.assertEqual(QuizAttempt.objects.count(), 2)

    def test_cannot_reuse_key_with_different_answers(self):
        submit_quiz_attempt(self.user, self.quiz, self.answers, 'request-a')
        with self.assertRaises(QuizSubmitError):
            submit_quiz_attempt(self.user, self.quiz, {self.question.pk: self.wrong.pk}, 'request-a')
        self.assertEqual(QuizAttempt.objects.count(), 1)

    def test_api_honors_idempotency_header(self):
        self.client.force_login(self.user)
        url = reverse('api_quiz_submit', args=[self.quiz.pk])
        data = {'answers': {str(self.question.pk): self.correct.pk}}
        first = self.client.post(url, data, content_type='application/json', HTTP_IDEMPOTENCY_KEY='api-a')
        second = self.client.post(url, data, content_type='application/json', HTTP_IDEMPOTENCY_KEY='api-a')
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()['xp_gained'], 0)
        self.assertEqual(QuizAttempt.objects.count(), 1)

    def test_web_form_gets_new_key_and_replay_uses_original_attempt(self):
        self.client.force_login(self.user)
        url = reverse('quiz_take', args=[self.quiz.pk])
        first_key = self.client.get(url).context['submission_key']
        data = {f'q_{self.question.pk}': self.correct.pk, 'submission_key': first_key}
        first = self.client.post(url, data)
        retry = self.client.post(url, data)
        self.assertEqual(first.url, retry.url)
        next_key = self.client.get(url).context['submission_key']
        self.assertNotEqual(first_key, next_key)

    def test_training_reveals_answer_and_explanation_only_after_success(self):
        def payload():
            return build_training_payload(self.user, self.quiz, 0, '/submit/')['questions'][0]
        self.assertNotIn('correctOptionId', payload())
        self.assertEqual(payload()['explanation'], '')
        submit_training_answer(self.user, self.question, self.wrong.pk)
        self.assertNotIn('correctOptionId', payload())
        submit_training_answer(self.user, self.question, self.correct.pk)
        self.assertEqual(payload()['correctOptionId'], self.correct.pk)
        self.assertEqual(payload()['explanation'], '2 + 2 = 4.')

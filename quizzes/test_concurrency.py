from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.db import connection, connections, close_old_connections
from django.test import TransactionTestCase, override_settings

from .models import Quiz, Question, AnswerOption, QuizAttempt, UserQuestionProgress
from .services import submit_quiz_attempt
from .mode_services import start_or_resume_generated_session, submit_generated_answer, complete_generated_session, TopicModeError


@skipUnless(connection.vendor == 'postgresql', 'Row locks require PostgreSQL; exercised in CI.')
@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class ConcurrentSubmissionTests(TransactionTestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('parallel-student')
        self.quiz = Quiz.objects.create(title='Concurrency fixture', difficulty='easy')
        self.question = Question.objects.create(quiz=self.quiz, text='2+2?', points=10)
        self.option = AnswerOption.objects.create(question=self.question, text='4', is_correct=True)

    def race(self, operation):
        barrier = Barrier(2)
        def worker():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return operation()
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(worker) for _ in range(2)]
            return [future.result(timeout=30) for future in futures]

    def test_classic_retry_has_one_attempt_and_one_xp_award(self):
        self.race(lambda: submit_quiz_attempt(get_user_model().objects.get(pk=self.user.pk), self.quiz,
                                              {self.question.pk: self.option.pk}, 'same-request'))
        self.assertEqual(QuizAttempt.objects.count(), 1)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.xp, 10)

    def test_concurrent_start_creates_one_session(self):
        sessions = self.race(lambda: start_or_resume_generated_session(
            get_user_model().objects.get(pk=self.user.pk), self.quiz).pk)
        self.assertEqual(sessions[0], sessions[1])

    def test_generated_completion_awards_xp_once(self):
        session = start_or_resume_generated_session(self.user, self.quiz)
        submit_generated_answer(session, session.items.get(), self.option.pk)
        def finish():
            try:
                return complete_generated_session(session)['xp_gained']
            except TopicModeError:
                return 0
        self.assertEqual(sum(self.race(finish)), 10)
        self.assertEqual(UserQuestionProgress.objects.filter(xp_awarded=True).count(), 1)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.xp, 10)

import gzip
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.db import DatabaseError, connection
from django.test import TestCase, TransactionTestCase, SimpleTestCase, override_settings

from FoculMatematicProiect.db_backup import create_backup
from FoculMatematicProiect.restore_verification import restored_database
from quizzes.models import Quiz, Question, AnswerOption, QuizAttempt, QuizAttemptAnswer, UserQuestionProgress


class HealthTests(TestCase):
    def test_live_and_ready_are_public_uncached_and_have_request_ids(self):
        for path in ('/health/live/', '/health/ready/'):
            response = self.client.get(path, HTTP_X_REQUEST_ID='untrusted-secret')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {'status': 'ok'})
            self.assertEqual(response['Cache-Control'], 'no-store')
            self.assertEqual(len(response['X-Request-ID']), 32)
            self.assertNotEqual(response['X-Request-ID'], 'untrusted-secret')

    def test_database_outage_returns_503_without_configuration(self):
        with patch('FoculMatematicProiect.health.connection.cursor', side_effect=DatabaseError('password=secret')):
            response = self.client.get('/health/ready/')
            self.assertEqual(response.status_code, 503)
            self.assertNotContains(response, 'secret', status_code=503)
            self.assertEqual(self.client.get('/health/live/').status_code, 200)


class SQLiteWalBackupTests(SimpleTestCase):
    def test_backup_includes_committed_wal_pages(self):
        if connection.vendor != 'sqlite':
            self.skipTest('SQLite WAL-specific check.')
        from contextlib import closing
        with TemporaryDirectory() as directory:
            source = Path(directory)/'source.sqlite3'
            with closing(sqlite3.connect(source)) as writer:
                writer.execute('PRAGMA journal_mode=WAL')
                writer.execute('CREATE TABLE fixture (value TEXT)')
                writer.execute("INSERT INTO fixture VALUES ('committed-in-wal')")
                writer.commit()
                with override_settings(BACKUP_DIR=Path(directory)), patch.dict(connection.settings_dict, NAME=str(source)):
                    backup = create_backup()
                with restored_database(backup) as restored:
                    self.assertEqual(restored.execute('SELECT value FROM fixture').fetchone()[0], 'committed-in-wal')


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class BackupRoundTripTests(TransactionTestCase):
    def test_restore_keeps_login_progress_and_results_in_separate_database(self):
        user = get_user_model().objects.create_user('restore-student', password='Restore-only-password!')
        quiz = Quiz.objects.create(title='Restore fixture', difficulty='easy')
        question = Question.objects.create(quiz=quiz, text='2+2?')
        option = AnswerOption.objects.create(question=question, text='4', is_correct=True)
        progress = UserQuestionProgress.objects.create(user=user, question=question, training_status='correct')
        attempt = QuizAttempt.objects.create(user=user, quiz=quiz, score=10)
        QuizAttemptAnswer.objects.create(attempt=attempt, question=question, selected_option=option, is_correct=True)
        with TemporaryDirectory() as directory, override_settings(BACKUP_DIR=Path(directory)):
            backup = create_backup()
            with restored_database(backup) as restored:
                cursor = restored.cursor()
                cursor.execute("SELECT password FROM auth_user WHERE username = 'restore-student'")
                self.assertTrue(check_password('Restore-only-password!', cursor.fetchone()[0]))
                cursor.execute(f'SELECT training_status FROM quizzes_userquestionprogress WHERE id = {progress.pk}')
                self.assertEqual(cursor.fetchone()[0], 'correct')
                cursor.execute(f'SELECT score FROM quizzes_quizattempt WHERE id = {attempt.pk}')
                self.assertEqual(cursor.fetchone()[0], 10)
                cursor.execute('SELECT COUNT(*) FROM quizzes_quizattemptanswer')
                self.assertEqual(cursor.fetchone()[0], 1)
                cursor.close()
        self.assertTrue(get_user_model().objects.filter(pk=user.pk).exists())
        self.assertEqual(QuizAttempt.objects.get(pk=attempt.pk).score, 10)

    def test_corrupt_backup_is_rejected(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'sqlite_corrupt.sqlite3.gz'
            with gzip.open(path, 'wb') as output:
                output.write(b'not a database')
            with self.assertRaises(Exception):
                with restored_database(path):
                    self.fail('Corrupt backup was accepted')

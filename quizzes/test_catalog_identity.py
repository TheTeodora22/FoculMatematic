from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from .models import AnswerOption, Question, Quiz, QuizAttempt, QuizAttemptAnswer, UserQuestionProgress
from .seed_loader import sync_quiz_from_dict, SeedValidationError


class CatalogIdentityTests(TestCase):
    def setUp(self):
        self.payload = {'id': str(uuid4()), 'title': 'Identity fixture', 'difficulty': 'easy', 'questions': [
            {'id': str(uuid4()), 'text': '2+2?', 'explanation': '2+2=4', 'options': [
                {'id': str(uuid4()), 'text': '4', 'is_correct': True},
                {'id': str(uuid4()), 'text': '5', 'is_correct': False},
            ]},
        ]}
        self.quiz, _ = sync_quiz_from_dict(self.payload, source_file='identity.json')
        self.question = self.quiz.questions.get()
        self.option = self.question.options.get(is_correct=True)
        self.user = get_user_model().objects.create_user('catalog-student')
        self.progress = UserQuestionProgress.objects.create(user=self.user, question=self.question, training_status='correct')
        self.attempt = QuizAttempt.objects.create(user=self.user, quiz=self.quiz, score=10)
        self.answer = QuizAttemptAnswer.objects.create(attempt=self.attempt, question=self.question,
                                                       selected_option=self.option, is_correct=True)

    def test_edit_and_reimport_preserve_primary_keys_and_history(self):
        self.payload['title'] = 'Renamed lesson'
        self.payload['questions'][0]['text'] = 'Cât este 2 + 2?'
        self.payload['questions'][0]['options'][0]['text'] = 'Patru'
        for _ in range(2):
            quiz, _ = sync_quiz_from_dict(self.payload, source_file='renamed.json')
        self.assertEqual(quiz.pk, self.quiz.pk)
        self.assertEqual(quiz.questions.get().pk, self.question.pk)
        self.answer.refresh_from_db()
        self.assertEqual(self.answer.selected_option_id, self.option.pk)
        self.assertEqual(self.answer.selected_option.text, 'Patru')
        self.assertTrue(UserQuestionProgress.objects.filter(pk=self.progress.pk).exists())

    def test_archive_and_restore_keep_progress(self):
        shortened = deepcopy(self.payload)
        shortened['questions'] = []
        sync_quiz_from_dict(shortened, source_file='identity.json')
        self.assertFalse(Question.objects.filter(pk=self.question.pk).exists())
        self.assertTrue(Question.all_objects.get(pk=self.question.pk).is_archived)
        self.answer.refresh_from_db()
        self.assertEqual(self.answer.question.pk, self.question.pk)
        sync_quiz_from_dict(self.payload, source_file='identity.json')
        self.assertEqual(self.quiz.questions.get().pk, self.question.pk)
        self.assertEqual(UserQuestionProgress.objects.get(pk=self.progress.pk).training_status, 'correct')

    def test_archived_option_stays_in_attempt(self):
        self.payload['questions'][0]['options'] = [self.payload['questions'][0]['options'][1]]
        sync_quiz_from_dict(self.payload, source_file='identity.json')
        self.assertTrue(AnswerOption.all_objects.get(pk=self.option.pk).is_archived)
        self.assertEqual(QuizAttemptAnswer.objects.get(pk=self.answer.pk).selected_option.pk, self.option.pk)

    def test_ambiguous_legacy_mapping_rolls_back(self):
        other = Question.objects.create(quiz=self.quiz, text='Old text')
        Question.objects.create(quiz=self.quiz, text='Old text')
        self.payload['questions'].append({'id': str(uuid4()), 'text': 'New text',
                                           'legacy_texts': ['Old text'], 'explanation': 'Example', 'options': []})
        self.payload['title'] = 'Should roll back'
        with self.assertRaises(SeedValidationError):
            sync_quiz_from_dict(self.payload, source_file='identity.json')
        self.quiz.refresh_from_db()
        self.assertEqual(self.quiz.title, 'Identity fixture')
        self.assertIsNone(Question.objects.get(pk=other.pk).catalog_id)

    def test_duplicate_uuid_rejected_before_update(self):
        self.payload['questions'][0]['id'] = self.payload['id']
        with self.assertRaises(SeedValidationError):
            sync_quiz_from_dict(self.payload, source_file='identity.json')

    def test_regenerated_identifier_for_existing_question_is_rejected(self):
        self.payload['questions'][0]['id'] = str(uuid4())
        with self.assertRaises(SeedValidationError):
            sync_quiz_from_dict(self.payload, source_file='identity.json')
        self.assertEqual(self.quiz.questions.count(), 1)

    def test_dry_run_reports_without_committing(self):
        with TemporaryDirectory() as directory:
            payload = deepcopy(self.payload)
            payload['title'] = 'Dry run rename'
            Path(directory, 'identity.json').write_text(json.dumps(payload), encoding='utf-8')
            output = StringIO()
            with patch('quizzes.management.commands.seed_quizzes.quizzes_data_dir', return_value=Path(directory)):
                call_command('seed_quizzes', dry_run=True, stdout=output)
            self.quiz.refresh_from_db()
            self.assertEqual(self.quiz.title, 'Identity fixture')
            self.assertIn('DRY RUN', output.getvalue())
            self.assertIn('update=1', output.getvalue())

    def test_reorder_preserves_existing_question(self):
        new = deepcopy(self.payload['questions'][0])
        new['id'] = str(uuid4())
        new['text'] = 'Other question'
        for option in new['options']:
            option['id'] = str(uuid4())
        self.payload['questions'].insert(0, new)
        sync_quiz_from_dict(self.payload, source_file='identity.json')
        self.question.refresh_from_db()
        self.assertEqual(self.question.order, 2)
        self.assertEqual(self.progress.question_id, self.question.pk)

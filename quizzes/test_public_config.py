from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Quiz, Question, AnswerOption
from .public_config import config, pair_permutation


class PublicConfigTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('public-data-student')
        self.client.force_login(self.user)
        self.quiz = Quiz.objects.create(title='Public config fixture')

    def test_interactive_answer_keys_are_not_in_unsolved_payload(self):
        question = Question.objects.create(quiz=self.quiz, text='Fixture', question_type='numeric_input',
                                           interactive_data={'answer': 'private-result', 'suffix': 'cm'})
        self.assertNotIn('answer', config(question))
        self.assertEqual(config(question)['suffix'], 'cm')
        self.assertEqual(config(question, solved=True)['answer'], 'private-result')

    def test_answer_dictionary_retains_only_form_field_names(self):
        question = Question.objects.create(quiz=self.quiz, text='Fixture', question_type='algebra_workbench',
                                           interactive_data={'answers': {'x': 'private-root'}, 'fields': ['x']})
        self.assertEqual(config(question)['answers'], {'x': None})

    def test_matching_labels_are_separate_from_correct_pairs_and_submit_works(self):
        pairs = [{'left': '2+2', 'right': '4'}, {'left': '3+3', 'right': '6'}, {'left': '4+4', 'right': '8'}]
        question = Question.objects.create(quiz=self.quiz, text='Match', question_type='factor_match',
                                           interactive_data={'pairs': pairs, 'right_order': [2,0,1]})
        public = config(question)
        self.assertTrue(all('right' not in pair for pair in public['pairs']))
        answers = {str(i): str(public['match_choices'].index(pair['right'])) for i, pair in enumerate(pairs)}
        import json
        response = self.client.post(reverse('training_submit', args=[self.quiz.pk]),
                                    {'question_id': question.pk, 'values': json.dumps(answers)})
        self.assertTrue(response.json()['is_correct'])
        self.assertEqual(response.json()['solvedInteractive']['pairs'], pairs)

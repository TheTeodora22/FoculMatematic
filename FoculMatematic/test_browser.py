"""Real browser flows against Django's temporary database, never student data."""
import os
from pathlib import Path
import sys

from django.contrib.auth import get_user_model
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings, tag
from django.urls import reverse
from playwright.sync_api import sync_playwright, expect

from quizzes.models import Quiz, Question, AnswerOption, UserQuestionProgress


@tag('browser')
@override_settings(DEBUG=True, ANALYTICS_ENABLED=False,
                   PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class BrowserFlowTests(StaticLiveServerTestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('browser-student', password='Browser-only-password!')
        self.quiz = Quiz.objects.create(title='Browser fixture', difficulty='easy')
        self.question = Question.objects.create(quiz=self.quiz, text='Cât este 2 + 2?', explanation='2 + 2 = 4.')
        self.correct = AnswerOption.objects.create(question=self.question, text='4', is_correct=True)
        AnswerOption.objects.create(question=self.question, text='5')

    def flow(self, width, height):
        with sync_playwright() as pw:
            channel = os.getenv('PLAYWRIGHT_CHANNEL') or ('msedge' if sys.platform == 'win32' else None)
            browser = pw.chromium.launch(channel=channel, headless=True)
            try:
                context = browser.new_context(viewport={'width': width, 'height': height}, reduced_motion='reduce')
                context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(self.live_server_url) else route.abort())
                page = context.new_page()
                page.goto(self.live_server_url + reverse('login'), wait_until='domcontentloaded')
                page.get_by_label('Nume utilizator').fill('browser-student')
                page.get_by_label('Parolă', exact=True).fill('Browser-only-password!')
                page.get_by_role('button', name='Conectare', exact=True).click()
                page.wait_for_url(self.live_server_url + '/')
                page.goto(self.live_server_url + reverse('training', args=[self.quiz.pk]))
                option = page.locator(f'input[name="option_id"][value="{self.correct.pk}"]')
                expect(option).to_be_visible()
                # Choose and submit with the keyboard.
                option.focus()
                page.keyboard.press('Space')
                submit = page.get_by_role('button', name='Verifică răspunsul', exact=True)
                submit.focus()
                submit_url = '**/antrenare/raspuns/'
                page.route(submit_url, lambda route: route.abort('failed'))
                page.keyboard.press('Enter')
                expect(page.locator('#training-save-error')).to_be_visible()
                expect(page.locator('#training-save-status')).to_have_text('Salvarea nu a fost confirmată.')
                page.unroute(submit_url)
                retry = page.get_by_role('button', name='Reîncearcă salvarea')
                retry.focus()
                page.keyboard.press('Enter')
                expect(page.locator('#training-save-status')).to_have_text('Răspuns salvat. Corect!')
                page.reload()
                expect(page.locator('#training-save-status')).to_have_text('Răspuns salvat. Corect!')
                page.goto(self.live_server_url + reverse('quiz_take', args=[self.quiz.pk]))
                radio = page.locator(f'input[name="q_{self.question.pk}"][value="{self.correct.pk}"]')
                radio.focus()
                page.keyboard.press('Space')
                page.get_by_role('button', name='Trimite răspunsurile').click()
                expect(page.get_by_role('heading', name='Rezultat', exact=True)).to_be_visible()
                expect(page.locator('.result-score')).to_have_text('10 / 10')
                artifacts = os.getenv('BROWSER_ARTIFACTS_DIR')
                if artifacts:
                    Path(artifacts).mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=str(Path(artifacts)/f'result-{width}.png'), full_page=True)
                context.clear_cookies()
                page.goto(self.live_server_url + reverse('login'))
                page.get_by_label('Nume utilizator').fill('browser-student')
                page.get_by_label('Parolă', exact=True).fill('Browser-only-password!')
                page.get_by_role('button', name='Conectare', exact=True).click()
                page.wait_for_url(self.live_server_url + '/')
                page.goto(self.live_server_url + reverse('training', args=[self.quiz.pk]))
                expect(page.locator('#training-save-status')).to_have_text('Răspuns salvat. Corect!')
            finally:
                browser.close()
        self.assertTrue(UserQuestionProgress.objects.filter(user=self.user, training_status='correct').exists())

    def test_desktop_keyboard_retry_result_and_relogin(self):
        self.flow(1365, 900)

    def test_mobile_viewport_retry_result_and_relogin(self):
        self.flow(390, 844)

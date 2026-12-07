import hashlib
import json

from django.db import transaction
from accounts.models import Profile
from accounts.services import award_quiz_xp
from accounts.utils import get_or_create_profile
from battlepass.services import grant_tier_rewards

from .models import Question, QuizAttempt, QuizAttemptAnswer, UserQuestionProgress


class QuizSubmitError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


@transaction.atomic
def submit_quiz_attempt(user, quiz, answers_by_question_id: dict, submission_key=None):
    """
    Validează și salvează o încercare quiz.
    answers_by_question_id: {question_id (int): option_id (int)}
  Returns dict cu attempt, xp_gained, leveled_up, new_rewards.
    """
    questions = list(
        quiz.questions.filter(question_type=Question.TYPE_MULTIPLE_CHOICE)
        .prefetch_related("options")
        .order_by("id")
    )
    if not questions:
        raise QuizSubmitError("Acest chestionar nu are întrebări.")

    valid_option_ids_by_question = {
        q.id: {opt.id for opt in q.options.all()} for q in questions
    }

    score = 0
    max_score = sum(q.points for q in questions)
    pending_answers = []

    for q in questions:
        if not valid_option_ids_by_question.get(q.id):
            raise QuizSubmitError("Unele întrebări nu au opțiuni de răspuns.")

        raw = answers_by_question_id.get(q.id)
        if raw is None:
            raise QuizSubmitError("Răspunde la toate întrebările.")

        try:
            option_id = int(raw)
        except (TypeError, ValueError):
            raise QuizSubmitError("Răspuns invalid.")

        allowed = valid_option_ids_by_question.get(q.id, set())
        if option_id not in allowed:
            raise QuizSubmitError("Răspuns invalid.")

        correct_ids = {opt.id for opt in q.options.all() if opt.is_correct}
        is_correct = option_id in correct_ids
        if is_correct:
            score += q.points
        pending_answers.append((q, option_id, is_correct))

    # Serialize submissions for this user, including concurrent requests on PostgreSQL.
    profile = get_or_create_profile(user)
    profile = Profile.objects.select_for_update().get(pk=profile.pk)
    canonical_answers = {str(q.pk): option_id for q, option_id, _ in pending_answers}
    if submission_key is None:
        submission_key = hashlib.sha256(
            json.dumps(canonical_answers, sort_keys=True).encode()
        ).hexdigest()
    if not isinstance(submission_key, str) or not 1 <= len(submission_key) <= 64:
        raise QuizSubmitError("Cheie de trimitere invalidă.")
    existing = QuizAttempt.objects.filter(
        user=user, quiz=quiz, submission_key=submission_key,
    ).first()
    if existing:
        previous = {str(a.question_id): a.selected_option_id for a in existing.answers.all()}
        if previous != canonical_answers:
            raise QuizSubmitError("Această trimitere a fost deja salvată cu alte răspunsuri.")
        return {"attempt": existing, "xp_gained": 0, "leveled_up": False,
                "new_level": None, "new_rewards": []}

    attempt = QuizAttempt.objects.create(
        user=user,
        quiz=quiz,
        score=score,
        max_score=max_score,
        submission_key=submission_key,
    )
    QuizAttemptAnswer.objects.bulk_create(
        [
            QuizAttemptAnswer(
                attempt=attempt,
                question=q,
                selected_option_id=option_id,
                is_correct=is_correct,
            )
            for q, option_id, is_correct in pending_answers
        ]
    )
    for question, _option_id, is_correct in pending_answers:
        progress, _ = UserQuestionProgress.objects.get_or_create(
            user=user,
            question=question,
        )
        progress.training_status = (
            UserQuestionProgress.TRAINING_CORRECT
            if is_correct
            else UserQuestionProgress.TRAINING_WRONG
        )
        progress.save(update_fields=["training_status"])

    xp_gained, leveled_up = award_quiz_xp(profile, score)
    new_rewards = []
    if leveled_up:
        new_rewards = grant_tier_rewards(user, profile.level)

    return {
        "attempt": attempt,
        "xp_gained": xp_gained,
        "leveled_up": leveled_up,
        "new_level": profile.level if leveled_up else None,
        "new_rewards": new_rewards,
    }

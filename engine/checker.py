"""
Corrección de respuestas.

Regla de diseño: separar "¿es correcto?" (dato duro, usado por Progress y
Gamification) de "¿qué le decimos al estudiante?" (feedback_state, que en la
Fase 8 alimentará los mensajes de DRAX/MAX). Este módulo solo decide lo
primero y clasifica en un feedback_state; el TEXTO del mensaje se decide
después, en la capa de personajes.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

from content.schemas import Exercise, ExerciseType
from engine.text_utils import similarity

CHOICE_TYPES = {ExerciseType.MULTIPLE_CHOICE, ExerciseType.LISTENING_MCQ, ExerciseType.MATCHING}
OPEN_TEXT_TYPES = {ExerciseType.FILL_BLANK, ExerciseType.WRITING_SENTENCE, ExerciseType.SPEAKING_REPEAT}

ALMOST_THRESHOLD = 0.75  # similitud >= esto pero no exacta => "almost"


class FeedbackState(str, Enum):
    CORRECT = "correct"
    ALMOST = "almost"
    INCORRECT = "incorrect"


@dataclass
class AnswerResult:
    is_correct: bool
    feedback_state: FeedbackState
    similarity_score: float | None = None  # solo relevante en respuestas de texto


def check_answer(exercise: Exercise, given_answer: str) -> AnswerResult:
    if exercise.type in CHOICE_TYPES:
        is_correct = given_answer.strip() == exercise.correct_answer.strip()
        state = FeedbackState.CORRECT if is_correct else FeedbackState.INCORRECT
        return AnswerResult(is_correct=is_correct, feedback_state=state)

    if exercise.type in OPEN_TEXT_TYPES:
        score = similarity(given_answer, exercise.correct_answer)
        if score == 1.0:
            return AnswerResult(True, FeedbackState.CORRECT, score)
        if score >= ALMOST_THRESHOLD:
            # Casi correcto: no cuenta como acierto para el score, pero DRAX
            # debe decir "almost" en vez de "incorrect" (ver Fase 8).
            return AnswerResult(False, FeedbackState.ALMOST, score)
        return AnswerResult(False, FeedbackState.INCORRECT, score)

    raise NotImplementedError(f"No hay corrector para el tipo de ejercicio: {exercise.type}")
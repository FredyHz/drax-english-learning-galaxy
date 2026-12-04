"""
WritingService: evalúa ejercicios de writing (WRITING_SENTENCE,
WRITING_REORDER, FILL_BLANK) en dos pasos deliberadamente separados:

  1. checker.py (Fase 4) decide correct/almost/incorrect — esto ya pasó
     ANTES de tocar la IA, y es lo único que usan Progress/Gamification.
  2. (opcional) el AIFeedbackProvider da una sugerencia de estilo/claridad
     sobre el texto. Es solo informativo para el estudiante — nunca cambia
     el resultado del paso 1.

Si no se pasa un ai_provider, WritingService sigue funcionando igual,
solo sin la sugerencia extra (así el resto del sistema no depende de la IA
para funcionar).
"""
from __future__ import annotations
from dataclasses import dataclass

from content.schemas import Exercise
from engine.checker import check_answer, AnswerResult
from ai.base import AIFeedbackProvider


@dataclass
class WritingResult:
    answer_result: AnswerResult
    ai_feedback: str | None


class WritingService:
    def __init__(self, ai_provider: AIFeedbackProvider | None = None):
        self.ai_provider = ai_provider

    def evaluate(self, exercise: Exercise, student_text: str, grammar_focus: str) -> WritingResult:
        answer_result = check_answer(exercise, student_text)  # paso 1: siempre

        ai_feedback = None
        if self.ai_provider is not None:  # paso 2: opcional, solo informativo
            ai_feedback = self.ai_provider.get_writing_feedback(
                student_text=student_text, prompt=exercise.prompt, grammar_focus=grammar_focus,
            )

        return WritingResult(answer_result=answer_result, ai_feedback=ai_feedback)
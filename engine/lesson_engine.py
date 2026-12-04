"""
Lesson Engine.

Responsabilidad única: dado un Lesson (ya validado por content/schemas.py),
ir sirviendo sus ejercicios uno por uno, corregir cada respuesta y calcular
el resultado final (aciertos, precisión, estrellas).

Lo que este módulo NO hace (a propósito, es de fases posteriores):
- No guarda nada en base de datos (eso es Fase 5, Progress).
- No calcula XP, corazones ni rachas (eso es Fase 6, Gamification).
- No decide el texto del mensaje de DRAX/MAX (eso es Fase 8, Characters).
Así cada pieza se puede probar y cambiar por separado.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from content.schemas import Lesson, Exercise
from engine.checker import check_answer, AnswerResult

STAR_THRESHOLDS = (
    (1.0, 3),   # 100% de aciertos -> 3 estrellas
    (0.8, 2),   # >=80% -> 2 estrellas
    (0.5, 1),   # >=50% -> 1 estrella
)


@dataclass
class ExerciseAttempt:
    exercise: Exercise
    given_answer: str
    result: AnswerResult


@dataclass
class LessonResult:
    lesson: Lesson
    attempts: list[ExerciseAttempt]

    @property
    def total(self) -> int:
        return len(self.attempts)

    @property
    def correct_count(self) -> int:
        return sum(1 for a in self.attempts if a.result.is_correct)

    @property
    def accuracy(self) -> float:
        return self.correct_count / self.total if self.total else 0.0

    @property
    def stars(self) -> int:
        for threshold, stars in STAR_THRESHOLDS:
            if self.accuracy >= threshold:
                return stars
        return 0


class LessonSession:
    """Una sola pasada de un estudiante por una lección."""

    def __init__(self, lesson: Lesson):
        self.lesson = lesson
        self._attempts: list[ExerciseAttempt] = []
        self._index = 0

    @property
    def is_finished(self) -> bool:
        return self._index >= len(self.lesson.exercises)

    @property
    def current_exercise(self) -> Exercise | None:
        if self.is_finished:
            return None
        return self.lesson.exercises[self._index]

    @property
    def progress(self) -> float:
        total = len(self.lesson.exercises)
        return self._index / total if total else 1.0

    def submit_answer(self, given_answer: str) -> AnswerResult:
        if self.is_finished:
            raise RuntimeError("La lección ya terminó; no hay más ejercicios que responder.")
        exercise = self.lesson.exercises[self._index]
        result = check_answer(exercise, given_answer)
        self._attempts.append(ExerciseAttempt(exercise, given_answer, result))
        self._index += 1
        return result

    def summary(self) -> LessonResult:
        if not self.is_finished:
            raise RuntimeError("La lección aún no terminó; faltan ejercicios por responder.")
        return LessonResult(self.lesson, self._attempts)
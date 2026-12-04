"""
ReviewService: repaso adaptativo (Fase 12).

Hace dos cosas:
  1) Repetición espaciada (SM-2) por ejercicio: cada respuesta reprograma
     cuándo debe volver a verse ese ejercicio.
  2) Detección de puntos débiles: agrupa los intentos por tag (ej. "do-does")
     y señala los tags con baja precisión.

build_daily_review() mezcla ambas cosas en una sesión "Daily Review". Es una
sesión APARTE: no bloquea el avance por el mapa (el usuario puede ignorarla).
Todo se calcula con reglas verificables; la IA no interviene aquí.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from content.loader import ContentLoader
from content.schemas import Exercise
from database.models import Attempt, ReviewItem
from engine.lesson_engine import LessonResult
from review.sm2 import SM2State, next_state


@dataclass
class WeakTag:
    tag: str
    accuracy: float
    attempts: int


class ReviewService:
    def __init__(self, db: Session, loader: ContentLoader):
        self.db = db
        self.exercises: dict[str, Exercise] = {
            ex.id: ex
            for level in loader.levels.values()
            for lesson in level.lessons
            for ex in lesson.exercises
        }

    # ---------- Registro (SM-2) ----------
    def record_attempt(self, user_id: str, exercise_id: str, feedback_state: str,
                       today: date | None = None) -> ReviewItem:
        today = today or date.today()
        item = self.db.execute(
            select(ReviewItem).where(ReviewItem.user_id == user_id,
                                     ReviewItem.exercise_id == exercise_id)
        ).scalar_one_or_none()

        if item is None:
            # Valores iniciales explícitos: los default de la columna solo se
            # aplican al hacer INSERT, y aquí los leemos antes de guardar.
            item = ReviewItem(user_id=user_id, exercise_id=exercise_id,
                              ease_factor=2.5, interval_days=0, repetitions=0,
                              next_review_date=today, correct_count=0, wrong_count=0)
            self.db.add(item)

        new_state = next_state(
            SM2State(item.ease_factor, item.interval_days, item.repetitions), feedback_state
        )
        item.ease_factor = new_state.ease_factor
        item.interval_days = new_state.interval_days
        item.repetitions = new_state.repetitions
        item.next_review_date = today + timedelta(days=new_state.interval_days)
        item.last_reviewed = today
        if feedback_state == "correct":
            item.correct_count = (item.correct_count or 0) + 1
        elif feedback_state == "incorrect":
            item.wrong_count = (item.wrong_count or 0) + 1

        self.db.commit()
        return item

    def record_lesson_result(self, user_id: str, result: LessonResult,
                             today: date | None = None) -> None:
        for attempt in result.attempts:
            self.record_attempt(user_id, attempt.exercise.id,
                                attempt.result.feedback_state.value, today)

    # ---------- Consultas ----------
    def due_exercise_ids(self, user_id: str, today: date | None = None) -> list[str]:
        """Ejercicios cuya fecha de repaso ya llegó, los más atrasados primero."""
        today = today or date.today()
        rows = self.db.execute(
            select(ReviewItem.exercise_id)
            .where(ReviewItem.user_id == user_id, ReviewItem.next_review_date <= today)
            .order_by(ReviewItem.next_review_date)
        ).scalars().all()
        return list(rows)

    def weak_tags(self, user_id: str, min_attempts: int = 3,
                  threshold: float = 0.6) -> list[WeakTag]:
        """Tags con precisión por debajo de `threshold`, pidiendo un mínimo de
        intentos para no concluir nada con una sola respuesta fallada."""
        rows = self.db.execute(
            select(Attempt.exercise_id, Attempt.is_correct).where(Attempt.user_id == user_id)
        ).all()

        totals: dict[str, list[int]] = {}  # tag -> [intentos, aciertos]
        for exercise_id, is_correct in rows:
            exercise = self.exercises.get(exercise_id)
            if exercise is None:
                continue  # el ejercicio ya no existe en el contenido cargado
            for tag in exercise.tags:
                counters = totals.setdefault(tag, [0, 0])
                counters[0] += 1
                counters[1] += 1 if is_correct else 0

        weak = [
            WeakTag(tag, correct / attempts, attempts)
            for tag, (attempts, correct) in totals.items()
            if attempts >= min_attempts and correct / attempts < threshold
        ]
        return sorted(weak, key=lambda w: w.accuracy)

    def build_daily_review(self, user_id: str, today: date | None = None, limit: int = 10,
                           min_attempts: int = 3) -> list[Exercise]:
        """Sesión Daily Review: primero lo que toca repasar por SM-2, y si
        sobra espacio, ejercicios de los tags débiles."""
        today = today or date.today()
        chosen: list[Exercise] = []
        seen: set[str] = set()

        for exercise_id in self.due_exercise_ids(user_id, today):
            exercise = self.exercises.get(exercise_id)
            if exercise is not None and exercise_id not in seen:
                chosen.append(exercise)
                seen.add(exercise_id)

        if len(chosen) < limit:
            weak = {w.tag for w in self.weak_tags(user_id, min_attempts=min_attempts)}
            for exercise in self.exercises.values():
                if exercise.id not in seen and weak.intersection(exercise.tags):
                    chosen.append(exercise)
                    seen.add(exercise.id)

        return chosen[:limit]
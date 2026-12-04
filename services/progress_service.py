"""
ProgressService: puente entre el Lesson Engine (Fase 4, en memoria) y la
base de datos. Responde las preguntas que necesitarán el mapa galáctico
(Fase 7) y la gamificación (Fase 6):

- ¿Está desbloqueado este nivel?
- ¿Cuántas estrellas tiene el estudiante en esta lección?
- ¿Cuál es su precisión por habilidad (listening, speaking, etc.)?
"""
from __future__ import annotations
from sqlalchemy.orm import Session
from sqlalchemy import select

from content.schemas import LevelContent
from engine.lesson_engine import LessonResult
from database.models import LearnerProfile, Attempt, LessonProgress

# Con al menos 1 estrella en TODAS las lecciones del nivel anterior se
# desbloquea el siguiente. Ajustable si luego se quiere exigir más precisión.
UNLOCK_MIN_STARS = 1


class ProgressService:
    def __init__(self, db: Session):
        self.db = db

    def ensure_profile(self, user_id: str, username: str) -> LearnerProfile:
        profile = self.db.get(LearnerProfile, user_id)
        if profile is None:
            profile = LearnerProfile(user_id=user_id, username=username)
            self.db.add(profile)
            self.db.commit()
        return profile

    def record_lesson_result(
        self, user_id: str, level: LevelContent, result: LessonResult
    ) -> tuple[LessonProgress, int]:
        """Devuelve (registro_guardado, estrellas_que_tenia_antes) — el segundo
        valor es lo que necesita GamificationService para no pagar XP de más
        si el estudiante repite una lección sin mejorar su marca."""
        for attempt in result.attempts:
            self.db.add(Attempt(
                user_id=user_id,
                level=level.level,
                lesson_id=result.lesson.id,
                exercise_id=attempt.exercise.id,
                exercise_type=attempt.exercise.type.value,
                skill=attempt.exercise.skill.value,
                given_answer=attempt.given_answer,
                is_correct=attempt.result.is_correct,
                feedback_state=attempt.result.feedback_state.value,
            ))

        existing = self.db.execute(
            select(LessonProgress).where(
                LessonProgress.user_id == user_id,
                LessonProgress.lesson_id == result.lesson.id,
            )
        ).scalar_one_or_none()

        previous_stars = existing.stars if existing is not None else 0

        if existing is None:
            existing = LessonProgress(
                user_id=user_id, level=level.level, lesson_id=result.lesson.id,
                stars=result.stars, accuracy=result.accuracy,
            )
            self.db.add(existing)
        elif result.stars > existing.stars:
            # Repetir una lección y sacar peor nota no debe bajar la marca guardada.
            existing.stars = result.stars
            existing.accuracy = result.accuracy

        self.db.commit()
        return existing, previous_stars

    def is_level_unlocked(
        self, user_id: str, level_number: int, lesson_ids_by_level: dict[int, list[str]]
    ) -> bool:
        if level_number <= 1:
            return True
        previous_lessons = lesson_ids_by_level.get(level_number - 1, [])
        if not previous_lessons:
            return True  # nivel anterior aún sin contenido cargado
        done = set(self.db.execute(
            select(LessonProgress.lesson_id).where(
                LessonProgress.user_id == user_id,
                LessonProgress.lesson_id.in_(previous_lessons),
                LessonProgress.stars >= UNLOCK_MIN_STARS,
            )
        ).scalars().all())
        return done == set(previous_lessons)

    def skill_accuracy(self, user_id: str) -> dict[str, float]:
        rows = self.db.execute(
            select(Attempt.skill, Attempt.is_correct).where(Attempt.user_id == user_id)
        ).all()
        totals: dict[str, list[int]] = {}
        for skill, is_correct in rows:
            counters = totals.setdefault(skill, [0, 0])  # [intentos, aciertos]
            counters[0] += 1
            counters[1] += 1 if is_correct else 0
        return {skill: correct / total for skill, (total, correct) in totals.items()}
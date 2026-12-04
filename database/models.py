"""
Modelos de base de datos para el sistema de progreso.

Nota de diseño: todavía no hay Fase de autenticación en el roadmap, así que
`user_id` es por ahora un string libre (ej. "local-user") en vez de una FK
a una tabla de usuarios con login real. Cuando se agregue login, el único
cambio necesario es que ese string pase a ser el id del usuario autenticado
— el resto de las tablas no cambia.
"""
from __future__ import annotations
from datetime import datetime, date, timezone

from sqlalchemy import String, Integer, Float, Boolean, DateTime, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class LearnerProfile(Base):
    __tablename__ = "learner_profiles"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(64))
    xp: Mapped[int] = mapped_column(Integer, default=0)
    streak_current: Mapped[int] = mapped_column(Integer, default=0)
    streak_best: Mapped[int] = mapped_column(Integer, default=0)
    last_activity_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Attempt(Base):
    """Un intento individual de un ejercicio (el dato más granular del sistema)."""
    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("learner_profiles.user_id"))
    level: Mapped[int] = mapped_column(Integer)
    lesson_id: Mapped[str] = mapped_column(String(32))
    exercise_id: Mapped[str] = mapped_column(String(32))
    exercise_type: Mapped[str] = mapped_column(String(32))
    skill: Mapped[str] = mapped_column(String(16))
    given_answer: Mapped[str] = mapped_column(String(256))
    is_correct: Mapped[bool] = mapped_column(Boolean)
    feedback_state: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class LessonProgress(Base):
    """Mejor resultado guardado de un estudiante en una lección (se actualiza solo si mejora)."""
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("learner_profiles.user_id"))
    level: Mapped[int] = mapped_column(Integer)
    lesson_id: Mapped[str] = mapped_column(String(32))
    stars: Mapped[int] = mapped_column(Integer, default=0)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    completed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class UserAchievement(Base):
    """Logro desbloqueado por un estudiante (el catálogo de logros vive en gamification/achievements.py)."""
    __tablename__ = "user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "code", name="uq_user_achievement"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("learner_profiles.user_id"))
    code: Mapped[str] = mapped_column(String(32))
    earned_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ReviewItem(Base):
    """
    Estado de repetición espaciada (SM-2) de un ejercicio para un estudiante.
    Una fila por (usuario, ejercicio); se actualiza cada vez que lo responde.
    """
    __tablename__ = "review_items"
    __table_args__ = (UniqueConstraint("user_id", "exercise_id", name="uq_user_exercise_review"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("learner_profiles.user_id"))
    exercise_id: Mapped[str] = mapped_column(String(32))
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    next_review_date: Mapped[date] = mapped_column(Date)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    wrong_count: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed: Mapped[date | None] = mapped_column(Date, nullable=True)
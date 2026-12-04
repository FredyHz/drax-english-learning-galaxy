"""
GamificationService: XP, racha y logros.

Se usa DESPUÉS de ProgressService.record_lesson_result, que ahora devuelve
(registro, estrellas_previas) — ese segundo valor es lo que evita pagar XP
infinito por repetir una lección sin mejorar (regla #67 del documento
original: evitar que el usuario obtenga XP absurdo repitiendo ejercicios).
"""
from __future__ import annotations
from datetime import date, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from database.models import LearnerProfile, LessonProgress, UserAchievement
from gamification.achievements import ACHIEVEMENTS

# XP acumulado que corresponde a cada nivel de estrellas de una lección.
# Al mejorar de N a M estrellas, se paga solo la diferencia.
XP_PER_STAR_LEVEL = {0: 0, 1: 50, 2: 100, 3: 150}


class GamificationService:
    def __init__(self, db: Session):
        self.db = db

    def _get_profile(self, user_id: str) -> LearnerProfile:
        """Centraliza la búsqueda del perfil y la comprobación de que existe.
        Lanza un error claro (en vez de un AttributeError críptico sobre
        'None') si se llama antes de ProgressService.ensure_profile()."""
        profile = self.db.get(LearnerProfile, user_id)
        if profile is None:
            raise ValueError(
                f"No existe un perfil para user_id={user_id!r}. "
                "Llama a ProgressService.ensure_profile() primero."
            )
        return profile

    # ---------- XP ----------
    def award_lesson_xp(self, user_id: str, previous_stars: int, new_stars: int) -> int:
        if new_stars <= previous_stars:
            return 0
        xp_gained = XP_PER_STAR_LEVEL[new_stars] - XP_PER_STAR_LEVEL[previous_stars]
        profile = self._get_profile(user_id)
        profile.xp += xp_gained
        self.db.commit()
        return xp_gained

    # ---------- Racha ----------
    def register_activity(self, user_id: str, today: date | None = None) -> int:
        """Llamar una vez por sesión de estudio (no por ejercicio). Devuelve
        la racha actual después de registrar la actividad de hoy."""
        today = today or date.today()
        profile = self._get_profile(user_id)

        if profile.last_activity_date == today:
            return profile.streak_current  # ya contado hoy

        was_active_yesterday = profile.last_activity_date == today - timedelta(days=1)
        profile.streak_current = profile.streak_current + 1 if was_active_yesterday else 1
        profile.streak_best = max(profile.streak_best, profile.streak_current)
        profile.last_activity_date = today
        self.db.commit()
        return profile.streak_current

    # ---------- Logros ----------
    def check_achievements(self, user_id: str) -> list[str]:
        """Revisa condiciones y desbloquea los logros que falten. Devuelve los
        códigos recién desbloqueados en esta llamada, para que la Fase 8
        (DRAX/MAX) pueda anunciarlos."""
        already = set(self.db.execute(
            select(UserAchievement.code).where(UserAchievement.user_id == user_id)
        ).scalars().all())

        profile = self._get_profile(user_id)
        total_lessons = self.db.execute(
            select(func.count()).select_from(LessonProgress).where(LessonProgress.user_id == user_id)
        ).scalar_one()
        has_perfect = self.db.execute(
            select(LessonProgress).where(LessonProgress.user_id == user_id, LessonProgress.stars == 3)
        ).first() is not None

        candidates = {
            "FIRST_CONTACT": total_lessons >= 1,
            "PERFECT_MISSION": has_perfect,
            "7_DAY_ORBIT": profile.streak_current >= 7,
            "30_DAY_ORBIT": profile.streak_current >= 30,
        }

        newly_unlocked = [code for code, met in candidates.items() if met and code not in already]
        for code in newly_unlocked:
            self.db.add(UserAchievement(user_id=user_id, code=code))
        if newly_unlocked:
            self.db.commit()
        return newly_unlocked

    def describe(self, code: str) -> dict[str, str]:
        return ACHIEVEMENTS[code]
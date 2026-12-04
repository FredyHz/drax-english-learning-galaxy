"""
Prueba manual de la Fase 6 (Gamification).

Ejecutar con: python test_gamification.py
"""
from content.loader import ContentLoader
from engine.lesson_engine import LessonSession
from database.db import init_db, SessionLocal
from services.progress_service import ProgressService
from services.gamification_service import GamificationService

SIMULATED_ANSWERS = {
    "ex-0001-001": "a",
    "ex-0001-002": "b",
    "ex-0001-003": "A, B, C, D, E",
    "ex-0001-004": "C",
}

init_db()
db = SessionLocal()
progress = ProgressService(db)
gamification = GamificationService(db)

profile = progress.ensure_profile(user_id="local-user", username="Estudiante de prueba")
streak = gamification.register_activity(profile.user_id)
print(f"Racha actual: {streak} día(s)\n")

loader = ContentLoader("content_data").load_all()
level = loader.get_level(1)
if level is None:
    raise SystemExit("No se pudo cargar el Nivel 1.")

for lesson in level.lessons:
    session = LessonSession(lesson)
    while not session.is_finished:
        exercise = session.current_exercise
        session.submit_answer(SIMULATED_ANSWERS.get(exercise.id, ""))
    result = session.summary()

    _, previous_stars = progress.record_lesson_result(profile.user_id, level, result)
    xp_gained = gamification.award_lesson_xp(profile.user_id, previous_stars, result.stars)

    print(f"{lesson.title}: {'⭐' * result.stars or 'sin estrellas'} "
          f"(antes: {'⭐' * previous_stars or 'nada'}) -> +{xp_gained} XP")

unlocked = gamification.check_achievements(profile.user_id)
print(f"\nXP total: {profile.xp}")
print(f"Racha: {profile.streak_current} (mejor: {profile.streak_best})")
if unlocked:
    print("Logros desbloqueados:")
    for code in unlocked:
        info = gamification.describe(code)
        print(f"  🏆 {info['title']} — {info['description']}")
else:
    print("Logros desbloqueados: ninguno nuevo")
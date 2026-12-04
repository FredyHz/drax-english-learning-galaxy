"""
Prueba manual de la Fase 8 (DRAX & MAX).

Ejecutar con: python test_characters.py

Junta TODO lo construido hasta ahora: Lesson Engine (4) + Progress (5) +
Gamification (6) + Characters (8). Es, en chico, el loop completo de una
sesión de estudio.
"""
from content.loader import ContentLoader
from engine.lesson_engine import LessonSession
from database.db import init_db, SessionLocal
from services.progress_service import ProgressService
from services.gamification_service import GamificationService
from characters.character_service import CharacterService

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
characters = CharacterService()

profile = progress.ensure_profile(user_id="local-user", username="Estudiante de prueba")
streak = gamification.register_activity(profile.user_id)
print(f"🐶 MAX: {characters.max_streak(streak)}\n")

loader = ContentLoader("content_data").load_all()
level = loader.get_level(1)
if level is None:
    raise SystemExit("No se pudo cargar el Nivel 1.")

print(f"🐶 MAX: {characters.max_encouragement()}\n")

for lesson in level.lessons:
    print(f"--- Lección: {lesson.title} ---")
    session = LessonSession(lesson)
    while not session.is_finished:
        exercise = session.current_exercise
        assert exercise is not None  # is_finished ya garantiza que hay ejercicio
        answer = SIMULATED_ANSWERS.get(exercise.id, "")
        result = session.submit_answer(answer)
        feedback = characters.drax_exercise_feedback(
            feedback_state=result.feedback_state.value,
            grammar=level.grammar_focus,
            explanation=exercise.explanation,
        )
        print(f"  👽 DRAX: {feedback}")

    lesson_result = session.summary()
    _, previous_stars = progress.record_lesson_result(profile.user_id, level, lesson_result)
    gamification.award_lesson_xp(profile.user_id, previous_stars, lesson_result.stars)
    print()

print(f"👽 DRAX: {characters.drax_level_complete(level.topic)}\n")

unlocked = gamification.check_achievements(profile.user_id)
for code in unlocked:
    info = gamification.describe(code)
    print(f"🐶 MAX: {characters.max_achievement(info['title'])}")

if not unlocked:
    print("(ningún logro nuevo esta vez)")
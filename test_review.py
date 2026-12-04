"""
Prueba manual de la Fase 12 (Repaso adaptativo).

Ejecutar con: python test_review.py

Simula una sesión del Nivel 1 donde el estudiante falla un ejercicio, y
luego pregunta qué le tocaría repasar "mañana" (para que los intervalos de
1 día ya estén vencidos). Requiere haber corrido antes los scripts de fases
anteriores o no: este crea lo que necesita.
"""
from datetime import date, timedelta

from content.loader import ContentLoader
from database.db import init_db, SessionLocal
from engine.lesson_engine import LessonSession
from services.progress_service import ProgressService
from services.review_service import ReviewService

SIMULATED_ANSWERS = {
    "ex-0001-001": "a",
    "ex-0001-002": "b",
    "ex-0001-003": "A, B, C, D, E",
    "ex-0001-004": "D",   # incorrecta a propósito (la correcta es "C")
}

init_db()
db = SessionLocal()
progress = ProgressService(db)
loader = ContentLoader("content_data").load_all()
review = ReviewService(db, loader)

profile = progress.ensure_profile("local-user", "Estudiante de prueba")
level = loader.get_level(1)
if level is None:
    raise SystemExit("No se pudo cargar el Nivel 1.")

today = date.today()
for lesson in level.lessons:
    session = LessonSession(lesson)
    while not session.is_finished:
        exercise = session.current_exercise
        assert exercise is not None
        session.submit_answer(SIMULATED_ANSWERS.get(exercise.id, ""))
    result = session.summary()
    progress.record_lesson_result(profile.user_id, level, result)   # Fase 5: guarda Attempts
    review.record_lesson_result(profile.user_id, result, today)      # Fase 12: agenda el repaso

tomorrow = today + timedelta(days=1)
print(f"Ejercicios por repasar hoy ({today}): {review.due_exercise_ids(profile.user_id, today)}")
print(f"Ejercicios por repasar mañana ({tomorrow}): {review.due_exercise_ids(profile.user_id, tomorrow)}\n")

weak = review.weak_tags(profile.user_id, min_attempts=1, threshold=0.6)
if weak:
    for w in weak:
        print(f"👽 DRAX: Noté que te cuesta '{w.tag}' "
              f"({w.accuracy:.0%} de aciertos en {w.attempts} intento(s)). Vamos a practicarlo.")
else:
    print("Sin puntos débiles detectados todavía.")

print("\nDaily Review de mañana:")
for exercise in review.build_daily_review(profile.user_id, today=tomorrow, limit=10, min_attempts=1):
    print(f"  - {exercise.id} [{exercise.skill.value}] {exercise.prompt}")
"""
Prueba manual de la Fase 5 (Progress).

Ejecutar con: python test_progress.py
(requiere: pip install sqlalchemy, además de pydantic ya instalado)

Crea (o reutiliza) drax.db en la raíz del proyecto, guarda el resultado de
las lecciones del Nivel 1 y luego consulta si el Nivel 2 quedó desbloqueado
y cuál es la precisión por habilidad del estudiante de prueba.
"""
from content.loader import ContentLoader
from engine.lesson_engine import LessonSession
from database.db import init_db, SessionLocal
from services.progress_service import ProgressService

SIMULATED_ANSWERS = {
    "ex-0001-001": "a",
    "ex-0001-002": "b",
    "ex-0001-003": "A, B, C, D, E",
    "ex-0001-004": "C",   # esta vez correcta, para ver el nivel desbloquearse
}

init_db()
db = SessionLocal()
progress = ProgressService(db)
profile = progress.ensure_profile(user_id="local-user", username="Estudiante de prueba")

loader = ContentLoader("content_data").load_all()
print(loader.report())
print()

level = loader.get_level(1)
if level is None:
    raise SystemExit("No se pudo cargar el Nivel 1 — revisa los errores de arriba.")

for lesson in level.lessons:
    session = LessonSession(lesson)
    while not session.is_finished:
        exercise = session.current_exercise
        session.submit_answer(SIMULATED_ANSWERS.get(exercise.id, ""))
    result = session.summary()
    progress.record_lesson_result(profile.user_id, level, result)
    print(f"{lesson.title}: guardado con {'⭐' * result.stars or 'sin estrellas'} "
          f"({result.correct_count}/{result.total})")

lesson_map = loader.lesson_ids_by_level()
unlocked = progress.is_level_unlocked(profile.user_id, level_number=2, lesson_ids_by_level=lesson_map)
print(f"\n¿Nivel 2 desbloqueado? {unlocked}")

print("Precisión por habilidad:", progress.skill_accuracy(profile.user_id))
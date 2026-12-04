"""
Prueba manual del Lesson Engine sobre el contenido real del Nivel 1.

Ejecutar con: python test_lesson_engine.py
(requiere haber hecho `pip install pydantic` y tener la carpeta content_data/
 en el lugar que indica el README)
"""
from content.loader import ContentLoader
from engine.lesson_engine import LessonSession

# Respuestas simuladas por ejercicio, para poder ver los 3 estados
# (correct / almost / incorrect) sin necesitar un usuario real todavía.
SIMULATED_ANSWERS = {
    "ex-0001-001": "a",                      # correcto (multiple choice)
    "ex-0001-002": "b",                      # correcto (multiple choice)
    "ex-0001-003": "A, B, C, D, E",           # correcto (speaking, texto exacto)
    "ex-0001-004": "D",                       # incorrecto (la respuesta correcta es "C")
}

loader = ContentLoader("content_data").load_all()
print(loader.report())
print()

level = loader.get_level(1)
if level is None:
    raise SystemExit("No se pudo cargar el Nivel 1 — revisa los errores de arriba.")

print(f"Nivel {level.level}: {level.topic}\n")

for lesson in level.lessons:
    session = LessonSession(lesson)
    print(f"--- Lección: {lesson.title} ---")
    while not session.is_finished:
        exercise = session.current_exercise
        answer = SIMULATED_ANSWERS.get(exercise.id, "")
        result = session.submit_answer(answer)
        print(f"  {exercise.id}: respuesta='{answer}' -> {result.feedback_state.value}"
              f" (correcto={result.is_correct})")

    summary = session.summary()
    print(f"  Resultado: {summary.correct_count}/{summary.total} correctas "
          f"({summary.accuracy:.0%}) -> {'⭐' * summary.stars or 'sin estrellas'}\n")
"""
Prueba manual de la Fase 11 (Writing + IA).

Ejecutar con: python test_writing.py

Este ejercicio no viene de content_data (el Nivel 1 todavía no tiene un
WRITING_SENTENCE) — lo armamos aquí mismo con el esquema de la Fase 3 para
no esperar a escribir más contenido real.
"""
from content.schemas import Exercise, Option, ExerciseType, Skill
from services.writing_service import WritingService
from ai.mock_provider import MockAIFeedbackProvider

exercise = Exercise(
    id="ex-demo-writing-001",
    type=ExerciseType.WRITING_SENTENCE,
    skill=Skill.WRITING,
    difficulty=3,
    prompt="Write a sentence about yesterday using Past Simple.",
    correct_answer="I went to the store yesterday.",
    explanation="Usa el Past Simple ('went', no 'go') para hablar de ayer.",
)

writing = WritingService(ai_provider=MockAIFeedbackProvider())

ATTEMPTS = [
    "I went to the store yesterday.",   # perfecto
    "i go to the store yesterday",       # verbo mal conjugado, sin mayúscula ni punto
    "Yesterday I went to the store.",    # correcto, orden distinto
]

for text in ATTEMPTS:
    result = writing.evaluate(exercise, text, grammar_focus="Past Simple")
    print(f"Escribió: '{text}'")
    print(f"  Estado: {result.answer_result.feedback_state.value} "
          f"(similitud: {result.answer_result.similarity_score:.0%})")
    print(f"  🤖 Sugerencia de IA: {result.ai_feedback}\n")
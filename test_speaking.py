"""
Prueba manual de la Fase 10 (Speaking).

Ejecutar con: python test_speaking.py

Como no hay micrófono real aquí, "simulamos" grabaciones usando el mismo
MockAudioProvider: synthesize(lo que el estudiante dice) hace de "grabación",
y SpeakingService la transcribe y evalúa igual que haría con audio real.
"""
from content.loader import ContentLoader
from audio.mock_provider import MockAudioProvider
from audio.audio_service import AudioService
from services.speaking_service import SpeakingService
from characters.character_service import CharacterService

loader = ContentLoader("content_data").load_all()
level = loader.get_level(1)
if level is None:
    raise SystemExit("No se pudo cargar el Nivel 1.")

# ex-0001-003: "Say: 'A, B, C, D, E'"  (lección 2 del Nivel 1)
exercise = next(ex for lesson in level.lessons for ex in lesson.exercises if ex.id == "ex-0001-003")

audio_service = AudioService(MockAudioProvider())
speaking = SpeakingService(audio_service)
characters = CharacterService()

SIMULATED_RECORDINGS = [
    "A, B, C, D, E",       # perfecto
    "A, B, D, E",          # se saltó la C
    "banana split pizza",  # no tiene nada que ver
]

for said_text in SIMULATED_RECORDINGS:
    fake_audio = audio_service.provider.synthesize(said_text)  # simula "grabar"
    result = speaking.evaluate(exercise, fake_audio)

    print(f"Dijo: '{said_text}'")
    print(f"  Transcrito: '{result.transcribed_text}'")
    print(f"  Estado: {result.answer_result.feedback_state.value} "
          f"(similitud: {result.answer_result.similarity_score:.0%})")
    if result.missing_words:
        print(f"  Palabras omitidas: {result.missing_words}")
    if result.extra_words:
        print(f"  Palabras de más: {result.extra_words}")

    feedback = characters.drax_exercise_feedback(
        feedback_state=result.answer_result.feedback_state.value,
        grammar=level.grammar_focus,
        explanation=exercise.explanation,
    )
    print(f"  👽 DRAX: {feedback}\n")
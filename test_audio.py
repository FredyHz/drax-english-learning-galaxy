"""
Prueba manual de la Fase 9 (Audio).

Ejecutar con: python test_audio.py
"""
from content.loader import ContentLoader
from audio.mock_provider import MockAudioProvider
from audio.audio_service import AudioService

loader = ContentLoader("content_data").load_all()
print(loader.report())
print()

level = loader.get_level(1)
if level is None:
    raise SystemExit("No se pudo cargar el Nivel 1.")

audio = AudioService(MockAudioProvider())

print("Generando audio para los ejercicios que lo necesitan:")
for lesson in level.lessons:
    for exercise in lesson.exercises:
        if exercise.audio_ref:
            path = audio.ensure_audio_file(exercise.audio_ref, exercise.audio_text or exercise.prompt)
            print(f"  {exercise.id} -> {path}")

print("\nProbando el ciclo completo TTS -> STT (con el mock):")
sample_text = "I went to the store yesterday."
fake_audio = audio.provider.synthesize(sample_text)
recovered_text = audio.transcribe_user_answer(fake_audio)
print(f"  Texto original:   {sample_text}")
print(f"  Texto recuperado: {recovered_text}")
print(f"  ¿Coinciden?       {sample_text == recovered_text}")

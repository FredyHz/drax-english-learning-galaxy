"""
SpeakingService: punto de entrada para ejercicios SPEAKING_REPEAT.

No inventa un motor de pronunciación real — usa el AudioProvider (Fase 9,
mock por ahora) para transcribir, y el checker.py que ya existe desde la
Fase 4 para decidir si es correcto/almost/incorrecto (misma lógica de
similitud de texto que ya usan writing y fill_blank). Lo que sí agrega es
un desglose de palabras reconocidas vs. omitidas vs. extra, para que DRAX
pueda dar feedback específico ("te faltó decir 'went'") en vez de un
genérico "incorrecto".

Nota honesta: con el proveedor mock, la "tolerancia a acentos" que pide el
documento original no es real todavía — eso depende de qué tan bueno sea
el motor de STT que se conecte más adelante (Fase 39 del documento:
Whisper, Web Speech API, etc.). Esta capa ya queda lista para recibirlo
sin cambiar nada de lo de arriba.
"""
from __future__ import annotations
from dataclasses import dataclass

from content.schemas import Exercise
from audio.audio_service import AudioService
from engine.checker import check_answer, AnswerResult
from engine.text_utils import normalize


@dataclass
class SpeakingResult:
    transcribed_text: str
    answer_result: AnswerResult
    missing_words: list[str]   # palabras esperadas que no se detectaron
    extra_words: list[str]     # palabras dichas que no se esperaban


class SpeakingService:
    def __init__(self, audio_service: AudioService):
        self.audio_service = audio_service

    def evaluate(self, exercise: Exercise, recorded_audio: bytes) -> SpeakingResult:
        transcribed = self.audio_service.transcribe_user_answer(recorded_audio)
        answer_result = check_answer(exercise, transcribed)

        expected_words = normalize(exercise.correct_answer).split()
        said_words = normalize(transcribed).split()
        missing = [w for w in expected_words if w not in said_words]
        extra = [w for w in said_words if w not in expected_words]

        return SpeakingResult(
            transcribed_text=transcribed,
            answer_result=answer_result,
            missing_words=missing,
            extra_words=extra,
        )
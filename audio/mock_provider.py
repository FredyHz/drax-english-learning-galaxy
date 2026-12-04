"""
MockAudioProvider: implementación de prueba.

No genera audio real ni reconoce voz real — eso requeriría un proveedor
externo (gTTS, Whisper, Web Speech API en el navegador...) que todavía no
está decidido/conectado. Esta implementación permite construir y probar
TODO el pipeline (ContentLoader -> AudioService -> checker de Speaking en
la Fase 10) sin esa dependencia, dejando claramente marcado dónde se
conecta el proveedor real después.
"""
from __future__ import annotations
from audio.base import AudioProvider

_PREFIX = "[MOCK AUDIO] "


class MockAudioProvider(AudioProvider):
    def synthesize(self, text: str) -> bytes:
        # "Audio" falso: el propio texto codificado, con un prefijo que lo
        # marca como mock (para que nadie lo confunda con un archivo real).
        return (_PREFIX + text).encode("utf-8")

    def transcribe(self, audio_bytes: bytes) -> str:
        # Hace "eco" del texto que el mock de synthesize() guardó adentro.
        # Un proveedor real aquí sí haría reconocimiento de voz de verdad.
        decoded = audio_bytes.decode("utf-8")
        return decoded[len(_PREFIX):] if decoded.startswith(_PREFIX) else decoded
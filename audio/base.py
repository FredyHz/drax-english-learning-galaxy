"""
Contrato de audio. El resto del sistema (AudioService, y después el
checker de Speaking en la Fase 10) habla contra esta interfaz, nunca contra
un proveedor específico — así cambiar de mock a un motor real más adelante
no toca nada fuera de esta carpeta.
"""
from __future__ import annotations
from abc import ABC, abstractmethod


class AudioProvider(ABC):
    @abstractmethod
    def synthesize(self, text: str) -> bytes:
        """Texto -> audio (TTS). Debe devolver bytes reproducibles."""

    @abstractmethod
    def transcribe(self, audio_bytes: bytes) -> str:
        """Audio -> texto (STT)."""
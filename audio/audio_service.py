"""
AudioService: conecta el contenido (Exercise.audio_ref, Fase 3) con un
AudioProvider (Fase 9). No sabe si el proveedor es mock o real — por diseño.
"""
from __future__ import annotations
from pathlib import Path

from audio.base import AudioProvider


class AudioService:
    def __init__(self, provider: AudioProvider, cache_dir: str | Path = "audio_cache"):
        self.provider = provider
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def ensure_audio_file(self, audio_ref: str, text: str) -> Path:
        """Genera el archivo de audio si no existe todavía (cache simple por
        nombre de archivo) y devuelve su ruta local."""
        path = self.cache_dir / Path(audio_ref).name
        if not path.exists():
            path.write_bytes(self.provider.synthesize(text))
        return path

    def transcribe_user_answer(self, audio_bytes: bytes) -> str:
        return self.provider.transcribe(audio_bytes)
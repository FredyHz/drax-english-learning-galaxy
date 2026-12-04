"""Configuración de la API. Todo lo sensible viene de variables de entorno (nunca del código)."""
from __future__ import annotations
import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Falta o es inválida una variable de entorno necesaria."""


@dataclass(frozen=True)
class Settings:
    secret_key: str
    token_minutes: int
    content_dir: str


def load_settings() -> Settings:
    secret = os.environ.get("DRAX_SECRET_KEY", "").strip()
    if len(secret) < 32:
        raise ConfigError(
            "Falta la variable de entorno DRAX_SECRET_KEY (mínimo 32 caracteres).\n"
            "Genera una con:  python -c \"import secrets; print(secrets.token_urlsafe(48))\"\n"
            "y pégala en tu archivo .env (puedes copiar .env.example como punto de partida)."
        )
    try:
        minutes = int(os.environ.get("DRAX_TOKEN_MINUTES", "1440"))
    except ValueError as exc:
        raise ConfigError("DRAX_TOKEN_MINUTES debe ser un número entero (minutos).") from exc
    return Settings(secret_key=secret, token_minutes=minutes,
                    content_dir=os.environ.get("DRAX_CONTENT_DIR", "content_data"))

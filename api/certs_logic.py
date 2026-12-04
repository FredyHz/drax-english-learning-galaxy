"""Lógica pura de las constancias (sin FastAPI, para poder probarla sola)."""
from __future__ import annotations
import re
import secrets

# Sin I, O, 0 ni 1: evita confusiones al leer o dictar un código.
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_RE = re.compile(r"^DRAX-[A-HJ-NP-Z2-9]{4}-[A-HJ-NP-Z2-9]{4}$")
_L = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
_NAME_RE = re.compile(rf"^[{_L}][{_L}' .\-]{{1,78}}[{_L}.]$")


def generate_code(choice=secrets.choice) -> str:
    part = lambda: "".join(choice(ALPHABET) for _ in range(4))
    return f"DRAX-{part()}-{part()}"


def clean_name(raw: str) -> str:
    """Normaliza espacios y exige un nombre con letras, espacios, puntos, apóstrofos o guiones."""
    name = " ".join(raw.split())
    if not _NAME_RE.match(name):
        raise ValueError("Escribe tu nombre usando solo letras, espacios, puntos, apóstrofos o guiones (3 a 80 caracteres).")
    return name

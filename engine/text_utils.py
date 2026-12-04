"""
Comparación de texto para ejercicios de respuesta abierta (writing, speaking).

No usamos igualdad estricta: un estudiante que escribe "i went to the store."
en vez de "I went to the store" no debería marcarse como incorrecto.
"""
from __future__ import annotations
import re


def normalize(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^\w\s]", "", text)   # quita puntuación
    text = re.sub(r"\s+", " ", text)      # espacios repetidos
    return text


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def similarity(a: str, b: str) -> float:
    """1.0 = idéntico, 0.0 = completamente distinto."""
    a, b = normalize(a), normalize(b)
    if not a and not b:
        return 1.0
    dist = levenshtein(a, b)
    longest = max(len(a), len(b))
    return 1 - (dist / longest if longest else 0)
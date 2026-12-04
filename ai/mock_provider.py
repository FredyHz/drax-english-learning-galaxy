"""
MockAIFeedbackProvider: feedback basado en reglas simples (capitalización,
puntuación final, longitud) — SIN ningún modelo de lenguaje real todavía.

Es un placeholder deliberado, igual que MockAudioProvider en la Fase 9:
prueba el pipeline completo (WritingService -> feedback mostrado) sin
depender de una API externa configurada. Conectar un proveedor real
después (por ejemplo la API de Claude) es escribir OTRA clase que
implemente AIFeedbackProvider — nada fuera de /ai cambia.
"""
from __future__ import annotations
from ai.base import AIFeedbackProvider


class MockAIFeedbackProvider(AIFeedbackProvider):
    def get_writing_feedback(self, student_text: str, prompt: str, grammar_focus: str) -> str:
        text = student_text.strip()
        if not text:
            return "No escribiste nada todavía — inténtalo con una oración completa."

        notes = []
        if not text[0].isupper():
            notes.append("recuerda empezar la oración con mayúscula")
        if text[-1] not in ".!?":
            notes.append("te faltó el punto final")
        word_count = len(text.split())
        if word_count < 3:
            notes.append(f"intenta una oración un poco más larga (tienes {word_count} palabra(s))")

        if not notes:
            return f"Buena oración usando {grammar_focus}. Se entiende con claridad."
        return "Sugerencias: " + "; ".join(notes) + "."
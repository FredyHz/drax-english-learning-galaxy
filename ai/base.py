"""
Contrato de feedback de IA. Igual que con audio (Fase 9), el resto del
sistema habla contra esta interfaz, no contra un proveedor específico.

REGLA DE CONTROL (del análisis técnico, Fase 1, punto #38): la IA puede
dar feedback, pero NUNCA decide si una respuesta es correcta ni modifica
XP/estrellas/progreso. Por eso get_writing_feedback() solo devuelve texto
sugerido — WritingService ya calculó lo correcto/incorrecto con checker.py
ANTES de siquiera llamar al proveedor de IA (ver writing_service.py).
"""
from __future__ import annotations
from abc import ABC, abstractmethod


class AIFeedbackProvider(ABC):
    @abstractmethod
    def get_writing_feedback(self, student_text: str, prompt: str, grammar_focus: str) -> str:
        """Devuelve una sugerencia breve en texto plano. Nunca debe influir
        en si el ejercicio se marca correcto o incorrecto."""
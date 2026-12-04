"""
CharacterService: capa delgada que conecta los eventos del sistema (una
respuesta correcta, un logro, una racha) con el banco de mensajes de DRAX y
MAX. No decide NADA de lógica de negocio (eso ya lo hicieron checker.py,
ProgressService y GamificationService en fases anteriores) — solo elige
qué texto mostrar.
"""
from __future__ import annotations
import random

from characters.drax_messages import DRAX_MESSAGES
from characters.max_messages import MAX_MESSAGES


class CharacterService:
    # ---------- DRAX: feedback de ejercicios ----------
    def drax_exercise_feedback(self, feedback_state: str, grammar: str = "", explanation: str = "") -> str:
        template = random.choice(DRAX_MESSAGES[feedback_state])
        return template.format(grammar=grammar, explanation=explanation)

    def drax_hint(self, topic: str) -> str:
        template = random.choice(DRAX_MESSAGES["hint"])
        return template.format(topic=topic)

    def drax_level_complete(self, topic: str) -> str:
        template = random.choice(DRAX_MESSAGES["level_complete"])
        return template.format(topic=topic)

    # ---------- MAX: racha, logros, ánimo ----------
    def max_streak(self, streak: int) -> str:
        template = random.choice(MAX_MESSAGES["streak"])
        return template.format(streak=streak)

    def max_achievement(self, title: str) -> str:
        template = random.choice(MAX_MESSAGES["achievement"])
        return template.format(title=title)

    def max_encouragement(self) -> str:
        return random.choice(MAX_MESSAGES["encouragement"])

    def max_out_of_hearts(self) -> str:
        return random.choice(MAX_MESSAGES["out_of_hearts"])
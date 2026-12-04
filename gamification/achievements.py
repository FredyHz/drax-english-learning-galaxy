"""
Catálogo de logros.

A propósito es solo datos (código -> título/descripción), separado de la
lógica que decide cuándo se ganan (eso vive en GamificationService). Añadir
un logro nuevo a futuro es agregar una entrada aquí + una condición en
GamificationService.check_achievements — no toca el resto del sistema.

Esta es una primera tanda representativa, no las docenas que pide el
documento original; el patrón ya queda listo para expandirla en la Fase 13.
"""

ACHIEVEMENTS: dict[str, dict[str, str]] = {
    "FIRST_CONTACT": {
        "title": "First Contact",
        "description": "Completa tu primera lección.",
    },
    "PERFECT_MISSION": {
        "title": "Perfect Mission",
        "description": "Obtén 3 estrellas en una lección.",
    },
    "7_DAY_ORBIT": {
        "title": "7-Day Orbit",
        "description": "Mantén una racha de 7 días.",
    },
    "30_DAY_ORBIT": {
        "title": "30-Day Orbit",
        "description": "Mantén una racha de 30 días.",
    },
}
"""
Mensajes de DRAX — el tutor.

DRAX da feedback EDUCATIVO, no solo "correcto/incorrecto" (regla del
documento original). Por eso "almost" e "incorrect" siempre llevan
{explanation} — el campo explanation de cada Exercise (Fase 3) — y no son
solo una plantilla genérica.

Varias variantes por estado para que no se sienta repetitivo; se elige una
al azar en CharacterService.
"""

DRAX_MESSAGES: dict[str, list[str]] = {
    "correct": [
        "¡Excelente! 👽 Usaste bien {grammar}.",
        "¡Perfecto! 👽 Dominaste eso.",
        "¡Así es! 👽 {grammar}, bien aplicado.",
        "¡Correcto! 👽 Vas muy bien con {grammar}.",
    ],
    "almost": [
        "¡Casi! 👽 {explanation}",
        "Casi lo tienes. 👽 {explanation}",
        "Muy cerca. 👽 {explanation}",
    ],
    "incorrect": [
        "No pasa nada. 🚀 {explanation}",
        "Vamos de nuevo. 🚀 {explanation}",
        "Sin problema, así se aprende. 🚀 {explanation}",
    ],
    "hint": [
        "Pista: piensa en {topic}. 🔵",
        "Ayuda: esto tiene que ver con {topic}. 🔵",
    ],
    "level_complete": [
        "¡Nivel completado! 🚀 Avanzaste en {topic}.",
        "¡Misión cumplida! 🚀 {topic} dominado.",
    ],
}
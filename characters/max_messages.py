"""
Mensajes de MAX — el compañero motivacional.

MAX NO da feedback de ejercicios (eso es DRAX). Aparece en momentos
específicos: racha, logros, ánimo antes de una lección difícil, o cuando
el estudiante se queda sin corazones. Así los dos personajes tienen
personalidad distinta, como pide el documento original.
"""

MAX_MESSAGES: dict[str, list[str]] = {
    "streak": [
        "Another day in space! ☄️ Llevas {streak} días seguidos.",
        "¡Imparable! ☄️ {streak} días de racha.",
        "¡Sigue así! ☄️ {streak} días seguidos aprendiendo.",
    ],
    "achievement": [
        "¡Lo lograste! 🏆 {title}",
        "¡Nuevo logro desbloqueado! 🏆 {title}",
        "¡Wow! 🏆 Desbloqueaste: {title}",
    ],
    "encouragement": [
        "I believe in you! 🚀",
        "¡Tú puedes! 🚀",
        "¡Vamos, estudiante espacial! 🚀",
    ],
    "out_of_hearts": [
        "Don't worry! Try again. 🐶",
        "Descansa un poco, yo te espero aquí. 🐶",
    ],
}
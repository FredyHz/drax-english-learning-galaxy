"""
SM-2 simplificado (repetición espaciada).

Función pura: no toca base de datos, así se puede probar sola.

Calidad de la respuesta (0-5) que usa el algoritmo original:
  correct   -> 5
  almost    -> 3  (pasa, pero con esfuerzo: el intervalo crece poco)
  incorrect -> 1  (falla: se reinicia el ciclo y vuelve a verse mañana)
"""
from __future__ import annotations
from dataclasses import dataclass

QUALITY_BY_STATE = {"correct": 5, "almost": 3, "incorrect": 1}
MIN_EASE = 1.3


@dataclass
class SM2State:
    ease_factor: float = 2.5
    interval_days: int = 0
    repetitions: int = 0


def next_state(state: SM2State, feedback_state: str) -> SM2State:
    quality = QUALITY_BY_STATE[feedback_state]

    if quality < 3:
        return SM2State(ease_factor=max(MIN_EASE, state.ease_factor - 0.2),
                        interval_days=1, repetitions=0)

    if state.repetitions == 0:
        interval = 1
    elif state.repetitions == 1:
        interval = 6
    else:
        interval = round(state.interval_days * state.ease_factor)

    ease = state.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    return SM2State(ease_factor=max(MIN_EASE, ease), interval_days=interval,
                    repetitions=state.repetitions + 1)
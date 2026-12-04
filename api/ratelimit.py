"""Límite de intentos (en memoria) para frenar la adivinación de contraseñas y el spam de cuentas.

Ventana deslizante: cada clave (por ejemplo "usuario + IP") guarda las horas de sus últimos intentos
fallidos; al llegar al máximo, se bloquea hasta que el más antiguo salga de la ventana.

Limitación conocida: vive en la memoria de UN proceso. Si el servidor se reinicia, o se ejecutan varios
procesos, los contadores no se comparten. Para producción con varias instancias conviene moverlo a
Redis o a un proxy inverso (nginx/Cloudflare). Es suficiente para empezar con un solo servidor.
"""
from __future__ import annotations
import math
import os
import threading
import time
from collections import deque
from typing import Callable


class RateLimiter:
    def __init__(self, max_attempts: int, window_seconds: float,
                 clock: Callable[[], float] = time.monotonic, max_keys: int = 10_000):
        self.max_attempts = max_attempts
        self.window = window_seconds
        self._clock = clock
        self._max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float):
        q = self._hits.get(key)
        if q is None:
            return None
        while q and now - q[0] >= self.window:
            q.popleft()
        if not q:
            del self._hits[key]
            return None
        return q

    def check(self, key: str) -> int:
        """0 si puede intentar; si está bloqueado, los segundos que debe esperar."""
        with self._lock:
            now = self._clock()
            q = self._prune(key, now)
            if q is None or len(q) < self.max_attempts:
                return 0
            return max(1, math.ceil(self.window - (now - q[0])))

    def hit(self, key: str) -> None:
        """Registra un intento (fallido)."""
        with self._lock:
            now = self._clock()
            if key not in self._hits and len(self._hits) >= self._max_keys:
                self._make_room(now)
            self._hits.setdefault(key, deque()).append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def _make_room(self, now: float) -> None:
        for k in list(self._hits):
            self._prune(k, now)
        while len(self._hits) >= self._max_keys:      # sigue lleno: se descarta la clave más antigua
            self._hits.pop(next(iter(self._hits)))


def _int_env(name: str, default: int) -> int:
    try:
        value = int(os.environ.get(name, default))
    except ValueError:
        return default
    return value if value > 0 else default


_WINDOW = 15 * 60
login_id_limiter = RateLimiter(_int_env("DRAX_LOGIN_ATTEMPTS", 5), _WINDOW)          # por usuario + IP
login_ip_limiter = RateLimiter(_int_env("DRAX_LOGIN_ATTEMPTS_PER_IP", 20), _WINDOW)  # por IP, cualquier usuario
register_limiter = RateLimiter(_int_env("DRAX_REGISTER_PER_HOUR", 10), 3600)         # cuentas nuevas por IP


def wait_message(seconds: int) -> str:
    minutes = max(1, math.ceil(seconds / 60))
    return f"Demasiados intentos. Espera {minutes} minuto{'s' if minutes != 1 else ''} e inténtalo de nuevo."

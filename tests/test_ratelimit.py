"""Pruebas del límite de intentos (no necesitan FastAPI)."""
from api.ratelimit import RateLimiter, wait_message


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_allows_until_limit_then_blocks():
    clock = Clock(); rl = RateLimiter(3, 100, clock)
    for _ in range(3):
        assert rl.check("k") == 0
        rl.hit("k")
    assert rl.check("k") == 100          # bloqueado: debe esperar la ventana completa


def test_block_expires_with_time():
    clock = Clock(); rl = RateLimiter(2, 100, clock)
    rl.hit("k"); clock.t = 10; rl.hit("k")
    assert rl.check("k") == 90           # el más antiguo (t=0) sale a los 100 s
    clock.t = 100
    assert rl.check("k") == 0


def test_reset_clears_the_counter():
    rl = RateLimiter(1, 100, Clock())
    rl.hit("k"); assert rl.check("k") > 0
    rl.reset("k"); assert rl.check("k") == 0


def test_keys_are_independent():
    rl = RateLimiter(1, 100, Clock())
    rl.hit("a")
    assert rl.check("a") > 0 and rl.check("b") == 0


def test_memory_stays_bounded():
    rl = RateLimiter(1, 100, Clock(), max_keys=5)
    for i in range(50):
        rl.hit(f"k{i}")
    assert len(rl._hits) <= 5


def test_wait_message_pluralizes():
    assert "1 minuto " in wait_message(30)
    assert "3 minutos" in wait_message(150)

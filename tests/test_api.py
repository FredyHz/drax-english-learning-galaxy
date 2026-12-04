"""Pruebas de la API. Ejecutar desde la raíz del proyecto:  pytest -q tests/test_api.py"""
import os
import tempfile
import uuid

_tmp = tempfile.mkdtemp()  # BD temporal: las pruebas no tocan tu drax.db
os.environ["DRAX_SECRET_KEY"] = "t" * 48
os.environ["DRAX_REGISTER_PER_HOUR"] = "1000"  # las pruebas crean muchas cuentas desde la misma IP
os.environ["DRAX_DATABASE_URL"] = f"sqlite:///{os.path.join(_tmp, 'test.db')}"

import pytest
from fastapi.testclient import TestClient

from api.main import app
from content.loader import ContentLoader

CONTENT = ContentLoader("content_data").load_all()
PASSWORD = "ClaveSegura123"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _register(client):
    name = "u" + uuid.uuid4().hex[:10]
    r = client.post("/api/auth/register",
                    json={"username": name, "email": f"{name}@example.com", "password": PASSWORD})
    assert r.status_code == 201, r.text
    return name, {"Authorization": f"Bearer {r.json()['access_token']}"}


def _perfect_answers(level_number, lesson_index):
    lesson = CONTENT.levels[level_number].lessons[lesson_index]
    return lesson, [{"exercise_id": ex.id, "answer": ex.correct_answer} for ex in lesson.exercises]


def test_register_login_and_me(client):
    name, headers = _register(client)
    for ident in (name, f"{name}@example.com"):
        r = client.post("/api/auth/login", json={"identifier": ident, "password": PASSWORD})
        assert r.status_code == 200 and r.json()["token_type"] == "bearer"
    me = client.get("/api/me", headers=headers).json()
    assert me["username"] == name and me["xp"] == 0


def test_duplicate_registration_is_rejected(client):
    name, _ = _register(client)
    r = client.post("/api/auth/register",
                    json={"username": name, "email": "otro@example.com", "password": PASSWORD})
    assert r.status_code == 409


def test_wrong_password_gives_generic_error(client):
    name, _ = _register(client)
    r = client.post("/api/auth/login", json={"identifier": name, "password": "incorrecta123"})
    assert r.status_code == 401 and "incorrectos" in r.json()["detail"]
    r = client.post("/api/auth/login", json={"identifier": "no-existe", "password": "incorrecta123"})
    assert r.status_code == 401 and "incorrectos" in r.json()["detail"]


def test_invalid_input_is_rejected(client):
    r = client.post("/api/auth/register", json={"username": "ab", "email": "malo", "password": "corta"})
    assert r.status_code == 422


def test_protected_routes_need_login(client):
    assert client.get("/api/map").status_code == 401
    assert client.get("/api/lessons/lesson-0001-a").status_code == 401


def test_map_starts_with_level_1_available(client):
    _, headers = _register(client)
    galaxies = client.get("/api/map", headers=headers).json()["galaxies"]
    first = galaxies[0]["zones"][0]["levels"][0]
    assert first["level"] == 1 and first["status"] == "available"


def test_lesson_never_leaks_answers(client):
    _, headers = _register(client)
    lesson = client.get("/api/lessons/lesson-0001-a", headers=headers).json()
    assert lesson["exercises"]
    for ex in lesson["exercises"]:
        assert "correct_answer" not in ex and "explanation" not in ex


def test_check_exercise_feedback(client):
    _, headers = _register(client)
    lesson, answers = _perfect_answers(1, 0)
    ex_id = answers[0]["exercise_id"]
    ok = client.post(f"/api/exercises/{ex_id}/check", json={"answer": answers[0]["answer"]}, headers=headers).json()
    bad = client.post(f"/api/exercises/{ex_id}/check", json={"answer": "zzzz"}, headers=headers).json()
    assert ok["is_correct"] is True and bad["is_correct"] is False and bad["explanation"]


def test_perfect_lesson_gives_stars_xp_and_achievement(client):
    _, headers = _register(client)
    _, answers = _perfect_answers(1, 0)
    r = client.post("/api/lessons/lesson-0001-a/submit", json={"answers": answers}, headers=headers).json()
    assert r["stars"] == 3 and r["xp_gained"] == 150
    assert any(a["code"] == "FIRST_CONTACT" for a in r["achievements"])


def test_repeating_a_lesson_gives_no_extra_xp(client):
    _, headers = _register(client)
    _, answers = _perfect_answers(1, 0)
    client.post("/api/lessons/lesson-0001-a/submit", json={"answers": answers}, headers=headers)
    again = client.post("/api/lessons/lesson-0001-a/submit", json={"answers": answers}, headers=headers).json()
    assert again["xp_gained"] == 0


def test_incomplete_submission_is_rejected(client):
    _, headers = _register(client)
    _, answers = _perfect_answers(1, 0)
    r = client.post("/api/lessons/lesson-0001-a/submit", json={"answers": answers[:1]}, headers=headers)
    assert r.status_code == 422


def test_locked_level_is_forbidden(client):
    _, headers = _register(client)
    assert client.get("/api/lessons/lesson-0002-a", headers=headers).status_code == 403


def test_login_is_rate_limited(client):
    name, _ = _register(client)
    for _ in range(5):
        r = client.post("/api/auth/login", json={"identifier": name, "password": "incorrecta123"})
        assert r.status_code == 401
    r = client.post("/api/auth/login", json={"identifier": name, "password": "incorrecta123"})
    assert r.status_code == 429 and "Retry-After" in r.headers
    # mientras dure el bloqueo, ni siquiera la contraseña correcta entra
    r = client.post("/api/auth/login", json={"identifier": name, "password": PASSWORD})
    assert r.status_code == 429


def test_security_headers_are_present(client):
    r = client.get("/api/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"

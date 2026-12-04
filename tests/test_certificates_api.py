"""Pruebas de las constancias. Ejecutar desde la raíz del proyecto:  pytest -q tests/test_certificates_api.py"""
import os
import tempfile
import uuid

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DRAX_SECRET_KEY", "t" * 48)
os.environ.setdefault("DRAX_DATABASE_URL", f"sqlite:///{os.path.join(_tmp, 'certs.db')}")
os.environ.setdefault("DRAX_REGISTER_PER_HOUR", "1000")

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
    r = client.post("/api/auth/register", json={"username": name, "email": f"{name}@example.com", "password": PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def graduate(client):
    """Estudiante que completó (con respuestas perfectas) todos los niveles de la primera galaxia."""
    headers = _register(client)
    galaxy = client.get("/api/map", headers=headers).json()["galaxies"][0]
    for zone in galaxy["zones"]:
        for lv in zone["levels"]:
            for lesson in CONTENT.levels[lv["level"]].lessons:
                answers = [{"exercise_id": ex.id, "answer": ex.correct_answer} for ex in lesson.exercises]
                r = client.post(f"/api/lessons/{lesson.id}/submit", json={"answers": answers}, headers=headers)
                assert r.status_code == 200, r.text
    return headers, galaxy["name"]


def test_not_eligible_without_progress(client):
    headers = _register(client)
    info = client.get("/api/certificates", headers=headers).json()
    assert info["galaxies"][0]["eligible"] is False and info["course"]["eligible"] is False
    r = client.post("/api/certificates", json={"kind": "course", "full_name": "Ana López"}, headers=headers)
    assert r.status_code == 403


def test_requires_login(client):
    assert client.get("/api/certificates").status_code == 401


def test_issue_verify_and_idempotence(client, graduate):
    headers, galaxy = graduate
    body = {"kind": "galaxy", "galaxy": galaxy, "full_name": "  Ana   López "}
    r = client.post("/api/certificates", json=body, headers=headers)
    assert r.status_code == 201 and r.json()["full_name"] == "Ana López"
    code = r.json()["code"]
    again = client.post("/api/certificates", json=body, headers=headers)
    assert again.status_code == 200 and again.json()["code"] == code
    public = client.get(f"/api/verify/{code.lower()}")           # sin sesión y sin importar mayúsculas
    assert public.status_code == 200 and public.json()["valid"] is True and public.json()["full_name"] == "Ana López"
    assert client.get("/api/certificates", headers=headers).json()["galaxies"][0]["certificate"]["code"] == code


def test_invalid_name_is_rejected(client, graduate):
    headers, galaxy = graduate
    r = client.post("/api/certificates", json={"kind": "galaxy", "galaxy": galaxy, "full_name": "<script>x</script>"}, headers=headers)
    assert r.status_code == 422


def test_unknown_galaxy_is_404(client, graduate):
    headers, _ = graduate
    r = client.post("/api/certificates", json={"kind": "galaxy", "galaxy": "NO EXISTE", "full_name": "Ana López"}, headers=headers)
    assert r.status_code == 404


def test_verify_unknown_or_malformed_codes_are_404(client):
    assert client.get("/api/verify/DRAX-AAAA-BBBB").status_code == 404
    assert client.get("/api/verify/basura").status_code == 404


def test_verify_page_is_escaped_and_not_indexed(client, graduate):
    headers, galaxy = graduate
    code = client.get("/api/certificates", headers=headers).json()["galaxies"][0]["certificate"]["code"]
    page = client.get(f"/verify/{code}")
    assert page.status_code == 200 and "noindex" in page.text and "Constancia verificada" in page.text
    assert "<script>" not in page.text

"""Pruebas de la normalización de la dirección de la base de datos (no necesitan SQLAlchemy)."""
import pytest
from database.url import normalize_db_url


@pytest.mark.parametrize("raw,expected", [
    ("postgresql://u:p@host/db?sslmode=require", "postgresql+psycopg://u:p@host/db?sslmode=require"),
    ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
    ("  postgresql://u:p@host/db  ", "postgresql+psycopg://u:p@host/db"),
    ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),   # ya normalizada: no se toca
    ("sqlite:///drax.db", "sqlite:///drax.db"),
])
def test_normalize(raw, expected):
    assert normalize_db_url(raw) == expected

"""Normaliza la dirección de la base de datos (sin dependencias, para poder probarla sola)."""
from __future__ import annotations


def normalize_db_url(url: str) -> str:
    """Neon y otros proveedores entregan 'postgres://...' o 'postgresql://...'.
    SQLAlchemy necesita indicar el driver que instalamos (psycopg 3)."""
    url = url.strip()
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url

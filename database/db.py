"""
Configuración de base de datos.

SQLite para desarrollo (archivo local). En producción se define DRAX_DATABASE_URL con la dirección de
PostgreSQL (por ejemplo la de Neon); el resto del código no cambia.
"""
from __future__ import annotations
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from database.url import normalize_db_url

DATABASE_URL = normalize_db_url(os.environ.get("DRAX_DATABASE_URL", "sqlite:///drax.db"))

_is_sqlite = DATABASE_URL.startswith("sqlite")
_connect_args = {"check_same_thread": False} if _is_sqlite else {}
# pool_pre_ping: comprueba la conexión antes de usarla (las bases "serverless" se duermen y cierran conexiones).
engine = create_engine(DATABASE_URL, echo=False, connect_args=_connect_args, pool_pre_ping=True,
                       **({} if _is_sqlite else {"pool_recycle": 300}))
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def init_db() -> None:
    """Crea las tablas si no existen. Llamar una vez al arrancar la app."""
    from database import models, user_models  # noqa: F401 (registran los modelos en Base)
    try:
        from database import cert_models  # noqa: F401
    except ImportError:
        pass
    Base.metadata.create_all(bind=engine)

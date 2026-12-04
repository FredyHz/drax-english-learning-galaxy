"""
Configuración de base de datos.

SQLite para desarrollo. Para migrar a PostgreSQL basta con definir la variable de
entorno DRAX_DATABASE_URL (y tener instalado el driver): el resto del código no cambia.
"""
from __future__ import annotations
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.environ.get("DRAX_DATABASE_URL", "sqlite:///drax.db")

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, echo=False, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def init_db() -> None:
    """Crea las tablas si no existen. Llamar una vez al arrancar la app."""
    from database import models, user_models  # noqa: F401 (registran los modelos en Base)
    Base.metadata.create_all(bind=engine)

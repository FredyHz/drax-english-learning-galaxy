"""Dependencias compartidas de FastAPI: sesión de BD y usuario autenticado."""
from __future__ import annotations
from typing import Iterator

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from api.tokens import decode_token
from database.db import SessionLocal
from database.user_models import User

_bearer = HTTPBearer(auto_error=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Necesitas iniciar sesión.")
    user_id = decode_token(credentials.credentials, request.app.state.settings.secret_key)
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(status_code=401, detail="Tu sesión no es válida o expiró. Inicia sesión de nuevo.")
    return user

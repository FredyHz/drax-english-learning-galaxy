"""Tokens de sesión (JWT firmados con la clave secreta del servidor)."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone

import jwt  # PyJWT


def create_token(user_id: str, secret: str, minutes: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": user_id, "iat": now, "exp": now + timedelta(minutes=minutes)}
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_token(token: str, secret: str) -> str | None:
    """Devuelve el user_id si el token es válido y no ha expirado; si no, None."""
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    sub = payload.get("sub")
    return sub if isinstance(sub, str) else None

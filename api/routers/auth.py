"""Registro, inicio de sesión y perfil."""
from __future__ import annotations
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from api.deps import get_current_user, get_db
from api.passwords import hash_password, verify_password
from api.ratelimit import login_id_limiter, login_ip_limiter, register_limiter, wait_message
from api.schemas import LoginIn, RegisterIn
from api.tokens import create_token
from database.user_models import User
from services.progress_service import ProgressService

router = APIRouter(prefix="/api", tags=["auth"])
log = logging.getLogger("drax.auth")

# Hash de relleno: así el login tarda lo mismo exista o no el usuario (evita enumerar cuentas por tiempo).
_DUMMY_HASH = hash_password("contraseña-de-relleno")


def _client_ip(request: Request) -> str:
    # Detrás de un proxy (hosting) habrá que arrancar uvicorn con --proxy-headers para ver la IP real.
    return request.client.host if request.client else "desconocida"


def _blocked(wait: int) -> HTTPException:
    return HTTPException(status_code=429, detail=wait_message(wait), headers={"Retry-After": str(wait)})


def _token_for(request: Request, user: User) -> dict:
    s = request.app.state.settings
    return {"access_token": create_token(user.id, s.secret_key, s.token_minutes), "token_type": "bearer"}


@router.post("/auth/register", status_code=201)
def register(body: RegisterIn, request: Request, db: Session = Depends(get_db)):
    reg_key = f"reg:{_client_ip(request)}"
    wait = register_limiter.check(reg_key)
    if wait:
        raise _blocked(wait)
    register_limiter.hit(reg_key)
    taken = db.execute(
        select(User.id).where(or_(func.lower(User.username) == body.username.lower(), User.email == body.email))
    ).first()
    if taken:
        raise HTTPException(status_code=409, detail="Ese usuario o correo ya está registrado.")
    user = User(id=uuid.uuid4().hex, username=body.username, email=body.email,
                password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    ProgressService(db).ensure_profile(user.id, user.username)
    log.info("usuario registrado: %s", user.username)
    return _token_for(request, user)


@router.post("/auth/login")
def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    ip = _client_ip(request)
    ident = body.identifier.strip().lower()
    id_key, ip_key = f"id:{ip}:{ident}", f"ip:{ip}"
    wait = max(login_id_limiter.check(id_key), login_ip_limiter.check(ip_key))
    if wait:
        raise _blocked(wait)
    user = db.execute(
        select(User).where(or_(func.lower(User.username) == ident, User.email == ident))
    ).scalar_one_or_none()
    ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok:
        login_id_limiter.hit(id_key)
        login_ip_limiter.hit(ip_key)
        raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos.")
    login_id_limiter.reset(id_key)
    return _token_for(request, user)


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = ProgressService(db).ensure_profile(user.id, user.username)
    return {"username": user.username, "email": user.email, "xp": profile.xp,
            "streak_current": profile.streak_current, "streak_best": profile.streak_best}

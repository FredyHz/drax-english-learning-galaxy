"""Validación de lo que envía el cliente (nunca se confía en datos del navegador)."""
from __future__ import annotations
import re

from pydantic import BaseModel, Field, field_validator

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    username: str
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def _check_username(cls, v: str) -> str:
        if not _USERNAME_RE.match(v):
            raise ValueError("El usuario debe tener 3 a 32 caracteres: letras, números o guion bajo.")
        return v

    @field_validator("email")
    @classmethod
    def _check_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL_RE.match(v):
            raise ValueError("El correo no tiene un formato válido.")
        return v


class LoginIn(BaseModel):
    identifier: str = Field(min_length=1, max_length=254)   # usuario o correo
    password: str = Field(min_length=1, max_length=128)


class CheckIn(BaseModel):
    answer: str = Field(max_length=500)


class AnswerItem(BaseModel):
    exercise_id: str = Field(max_length=32)
    answer: str = Field(max_length=500)


class SubmitIn(BaseModel):
    answers: list[AnswerItem] = Field(min_length=1, max_length=50)

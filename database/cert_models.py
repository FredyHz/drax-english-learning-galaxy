"""Constancias de finalización emitidas a los estudiantes."""
from __future__ import annotations
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from database.db import Base


class Certificate(Base):
    __tablename__ = "certificates"
    __table_args__ = (UniqueConstraint("user_id", "kind", "galaxy", name="uq_cert_user_kind_galaxy"),)

    code: Mapped[str] = mapped_column(String(16), primary_key=True)        # DRAX-XXXX-XXXX
    user_id: Mapped[str] = mapped_column(String(32), index=True)
    kind: Mapped[str] = mapped_column(String(10))                          # "galaxy" | "course"
    galaxy: Mapped[str] = mapped_column(String(64), default="")            # "" para el curso completo
    full_name: Mapped[str] = mapped_column(String(80))
    levels_completed: Mapped[int] = mapped_column(Integer)
    stars: Mapped[int] = mapped_column(Integer)
    xp: Mapped[int] = mapped_column(Integer)
    streak_best: Mapped[int] = mapped_column(Integer)
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

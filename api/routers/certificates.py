"""Constancias de finalización: listado, emisión y verificación pública."""
from __future__ import annotations
import html
import logging
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.certs_logic import CODE_RE, clean_name, generate_code
from api.deps import get_current_user, get_db
from api.ratelimit import RateLimiter
from database.cert_models import Certificate
from database.user_models import User
from services.map_service import MapService
from services.progress_service import ProgressService

router = APIRouter(tags=["certificates"])
log = logging.getLogger("drax.certs")
_verify_limiter = RateLimiter(60, 60)   # máx. 60 consultas de verificación por minuto y por IP
_MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
           "septiembre", "octubre", "noviembre", "diciembre"]
_WEB_DIR = Path(__file__).resolve().parents[2] / "web"


class IssueIn(BaseModel):
    kind: Literal["galaxy", "course"]
    galaxy: str = Field("", max_length=64)
    full_name: str = Field(min_length=3, max_length=80)


def _date_es(d) -> str:
    return f"{d.day} de {_MONTHS[d.month - 1]} de {d.year}"


def _cert_dict(c: Certificate) -> dict:
    return {"code": c.code, "kind": c.kind, "galaxy": c.galaxy, "full_name": c.full_name,
            "levels_completed": c.levels_completed, "stars": c.stars, "xp": c.xp,
            "streak_best": c.streak_best, "issued_at": c.issued_at.date().isoformat()}


def _scope_stats(request: Request, db: Session, user: User):
    """Progreso real del estudiante por galaxia y en total, calculado en el servidor."""
    nodes = MapService(db, request.app.state.loader).build(user.id)
    galaxies = {}
    for galaxy, zones in MapService.group_by_galaxy(nodes).items():
        lv = [n for z in zones.values() for n in z]
        galaxies[galaxy] = {"levels_total": len(lv), "levels_done": sum(1 for n in lv if n.status == "done"),
                            "stars": sum(n.stars for n in lv)}
    total = {k: sum(g[k] for g in galaxies.values()) for k in ("levels_total", "levels_done", "stars")}
    return galaxies, total


def _is_complete(s: dict) -> bool:
    return s["levels_total"] > 0 and s["levels_done"] >= s["levels_total"]


@router.get("/api/certificates")
def list_certificates(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    galaxies, total = _scope_stats(request, db, user)
    issued = {(c.kind, c.galaxy): c for c in db.execute(
        select(Certificate).where(Certificate.user_id == user.id)).scalars()}

    def info(stats, kind, galaxy):
        c = issued.get((kind, galaxy))
        return {**stats, "eligible": _is_complete(stats), "certificate": _cert_dict(c) if c else None}

    return {"galaxies": [{"name": g, **info(s, "galaxy", g)} for g, s in galaxies.items()],
            "course": info(total, "course", "")}


@router.post("/api/certificates")
def issue_certificate(body: IssueIn, request: Request, user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    galaxies, total = _scope_stats(request, db, user)
    if body.kind == "galaxy":
        scope = galaxies.get(body.galaxy)
        if scope is None:
            raise HTTPException(status_code=404, detail="Galaxia no encontrada.")
        galaxy_key = body.galaxy
    else:
        scope, galaxy_key = total, ""
    if not _is_complete(scope):          # la elegibilidad la decide el servidor, nunca el navegador
        raise HTTPException(status_code=403, detail="Aún no completas todos los niveles necesarios para esta constancia.")
    try:
        name = clean_name(body.full_name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    existing = db.execute(select(Certificate).where(
        Certificate.user_id == user.id, Certificate.kind == body.kind, Certificate.galaxy == galaxy_key)).scalar_one_or_none()
    if existing:
        return JSONResponse(_cert_dict(existing), status_code=200)

    profile = ProgressService(db).ensure_profile(user.id, user.username)
    for _ in range(5):                   # reintenta ante la (muy improbable) colisión de códigos
        cert = Certificate(code=generate_code(), user_id=user.id, kind=body.kind, galaxy=galaxy_key, full_name=name,
                           levels_completed=scope["levels_done"], stars=scope["stars"], xp=profile.xp,
                           streak_best=profile.streak_best)
        db.add(cert)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        log.info("constancia emitida: %s (%s)", cert.code, body.kind)
        return JSONResponse(_cert_dict(cert), status_code=201)
    raise HTTPException(status_code=500, detail="No se pudo emitir la constancia. Inténtalo de nuevo.")


def _lookup(code: str, request: Request, db: Session) -> Certificate:
    ip = request.client.host if request.client else "desconocida"
    wait = _verify_limiter.check(ip)
    if wait:
        raise HTTPException(status_code=429, detail="Demasiadas consultas. Espera un momento.", headers={"Retry-After": str(wait)})
    _verify_limiter.hit(ip)
    code = code.strip().upper()
    cert = db.get(Certificate, code) if CODE_RE.match(code) else None
    if cert is None:
        raise HTTPException(status_code=404, detail="No existe una constancia con ese código.")
    return cert


@router.get("/api/verify/{code}")
def verify_json(code: str, request: Request, db: Session = Depends(get_db)):
    c = _lookup(code, request, db)
    return {"valid": True, "code": c.code, "kind": c.kind, "galaxy": c.galaxy, "full_name": c.full_name,
            "levels_completed": c.levels_completed, "issued_at": c.issued_at.date().isoformat()}


@router.get("/verify/{code}", response_class=HTMLResponse)
def verify_page(code: str, request: Request, db: Session = Depends(get_db)):
    c = _lookup(code, request, db)
    e = html.escape                       # todo dato dinámico se escapa: el nombre lo escribió un usuario
    what = "el curso completo de inglés (200 niveles)" if c.kind == "course" else f"la galaxia {c.galaxy}"
    base = str(request.base_url).rstrip("/")
    og_image = f'<meta property="og:image" content="{e(base)}/og.png">' if (_WEB_DIR / "og.png").exists() else ""
    title = f"Constancia DRAX verificada · {c.full_name}"
    desc = f"{c.full_name} completó {what} en DRAX English Learning Galaxy."
    return HTMLResponse(f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>{e(title)}</title>
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">{og_image}
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#0b1026;color:#eef2ff;font-family:system-ui,'Segoe UI',sans-serif}}
main{{max-width:520px;margin:24px;padding:28px;border:2px solid #ffd866;border-radius:18px;background:#141b3a;text-align:center}}
h1{{color:#7dffb0;margin:.2em 0}}.ok{{font-size:3rem}}.name{{font-size:1.6rem;font-weight:800;margin:.4em 0}}
.muted{{color:#a9b8ee}}.code{{font-family:monospace;letter-spacing:.08em}}small{{display:block;margin-top:18px;color:#a9b8ee}}</style></head>
<body><main><div class="ok" aria-hidden="true">✅</div><h1>Constancia verificada</h1>
<p class="muted">Se otorgó a</p><p class="name">{e(c.full_name)}</p>
<p>por completar <b>{e(what)}</b> en DRAX English Learning Galaxy.</p>
<p class="muted">Niveles completados: {c.levels_completed} · Emitida el {e(_date_es(c.issued_at))}</p>
<p class="code">{e(c.code)}</p>
<small>Constancia de la app DRAX. No es una certificación oficial de nivel de idioma.</small></main></body></html>""")

"""Punto de entrada de la API de DRAX.

Ejecutar:   uvicorn api.main:app --reload
Documentación interactiva:   http://127.0.0.1:8000/docs
"""
from __future__ import annotations
import logging
import mimetypes
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from api.config import ConfigError, load_settings
from api.routers import auth, certificates, learning
from content.loader import ContentLoader
from database.db import init_db

try:  # .env es opcional: si python-dotenv no está instalado, se usan las variables del sistema
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("drax")
# En Windows el registro del sistema a veces declara .js como text/plain y el navegador rechaza el service worker.
mimetypes.add_type("application/javascript", ".js")


def create_app() -> FastAPI:
    settings = load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db()
        loader = ContentLoader(settings.content_dir).load_all()
        for err in loader.errors:
            log.warning("contenido omitido: %s", err)
        if not loader.levels:
            raise RuntimeError(f"No se cargó ningún nivel desde '{settings.content_dir}'. Revisa la ruta y el contenido.")
        app.state.loader = loader
        app.state.lesson_ids_by_level = loader.lesson_ids_by_level()
        app.state.lessons = {}
        app.state.exercises = {}
        for level in loader.levels.values():
            for lesson in level.lessons:
                app.state.lessons[lesson.id] = (lesson, level)
                for ex in lesson.exercises:
                    app.state.exercises[ex.id] = (ex, level)
        log.info("contenido cargado: %d niveles, %d ejercicios", len(loader.levels), len(app.state.exercises))
        yield

    app = FastAPI(title="DRAX — English Learning Galaxy", version="0.1.0", lifespan=lifespan)
    app.state.settings = settings
    app.include_router(auth.router)
    app.include_router(learning.router)
    app.include_router(certificates.router)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        return response

    @app.get("/api/health", tags=["system"])
    def health():
        return {"status": "ok"}

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        # Nunca se muestran errores técnicos al usuario; el detalle va al log.
        log.exception("error no controlado en %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Algo salió mal. Inténtalo de nuevo."})

    # La interfaz web (carpeta web/) se sirve en la raíz. Va AL FINAL para no tapar las rutas /api.
    web_dir = Path(__file__).resolve().parent.parent / "web"
    if web_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(web_dir), html=True), name="web")

    return app


try:
    app = create_app()
except ConfigError as exc:
    print(f"\n[DRAX] Configuración incompleta:\n{exc}\n", file=sys.stderr)
    sys.exit(1)

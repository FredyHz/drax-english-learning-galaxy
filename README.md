# 👽 DRAX — English Learning Galaxy

App para aprender inglés por niveles (A1 a C2) con **DRAX**, un tutor alienígena, y **MAX**, su compañero espacial.
200 niveles, 1,915 ejercicios, mapa galáctico, XP, rachas, repaso espaciado, constancias verificables y PWA instalable.

## Qué incluye
- **Motor** en Python: corrección de respuestas, lecciones, progreso, gamificación, repaso espaciado (SM-2).
- **Contenido** en JSON (`content_data/`), un archivo por nivel, validado con `check_content.py`.
- **API** con FastAPI (`api/`): cuentas con contraseñas `scrypt`, sesiones JWT, límite de intentos de login.
- **Interfaz web** (`web/`): mapa, lecciones, resultados, constancias para compartir en redes y PWA.

## Cómo ejecutarlo (Windows / PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env        # y pon tu propia DRAX_SECRET_KEY dentro de .env
python -c "import secrets; print(secrets.token_urlsafe(48))"   # genera una clave
python check_content.py            # debe decir: 200 niveles, 1915 ejercicios
uvicorn api.main:app --reload      # abre http://127.0.0.1:8000
```

## Pruebas
```powershell
pytest -q tests
```

## Estructura
| Carpeta | Contenido |
|---|---|
| `api/` | API FastAPI, seguridad, constancias |
| `content_data/` | Los 200 niveles (JSON) |
| `content/`, `engine/`, `services/` | Esquemas, corrección y lógica de aprendizaje |
| `database/` | Modelos SQLAlchemy |
| `web/` | Interfaz web y PWA |
| `tests/` | Pruebas automáticas |

## Seguridad
- **Nunca** subas tu archivo `.env` ni archivos `.db`. El `.gitignore` ya los excluye.
- Si una clave llegó a subirse por error, genera una nueva: el historial de git conserva lo que se subió.

## Estado
En desarrollo. Pendiente: despliegue en internet con HTTPS, APK/Play Store y mejoras de interfaz.

## Licencia
Por definir. Mientras tanto, todos los derechos reservados.

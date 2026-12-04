# DRAX — API (Fase 14, parte 1)

## Instalar y ejecutar (desde la raíz del proyecto, con el venv activo)
```
pip install -r requirements.txt
Copy-Item .env.example .env          # luego edita .env y pon tu DRAX_SECRET_KEY
python -c "import secrets; print(secrets.token_urlsafe(48))"   # genera una clave para pegar en .env
uvicorn api.main:app --reload
```
Abre http://127.0.0.1:8000/docs para probar los endpoints desde el navegador.

## Pruebas
```
pytest -q tests/test_api.py
```

## Endpoints
| Método | Ruta | Para qué |
|---|---|---|
| POST | /api/auth/register | Crear cuenta (devuelve token) |
| POST | /api/auth/login | Iniciar sesión con usuario o correo |
| GET | /api/me | Perfil, XP y racha |
| GET | /api/map | Mapa galáctico con estado y estrellas |
| GET | /api/lessons/{id} | Ejercicios de una lección (sin respuestas) |
| POST | /api/exercises/{id}/check | Feedback inmediato de un ejercicio (DRAX) |
| POST | /api/lessons/{id}/submit | Entrega oficial: estrellas, XP, racha, logros |
| GET | /api/stats | Precisión por habilidad |
| GET | /api/review/daily | Daily Review (solo niveles desbloqueados) |
| POST | /api/review/submit | Califica y reprograma el repaso |

Las rutas protegidas piden el encabezado `Authorization: Bearer <token>`.

## Seguridad aplicada
- Contraseñas con scrypt y sal aleatoria; nunca en texto plano.
- Clave de firma solo desde variable de entorno; la app no arranca sin ella y dice qué falta.
- El servidor nunca envía la respuesta correcta antes de que el estudiante conteste.
- XP, estrellas y progreso se calculan en el servidor, nunca con datos del cliente.
- Errores técnicos al log; al usuario solo mensajes claros.

## Pendiente (siguientes partes)
Interfaz web (mapa, lección, DRAX y MAX), límite de intentos de login, HTTPS y despliegue.

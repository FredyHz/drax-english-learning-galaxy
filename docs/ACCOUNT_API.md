# API de cuenta y privacidad (T7) — `/api/v1/me`

Todas las rutas exigen sesión. Ninguna recibe un identificador de usuario: siempre se opera sobre el
dueño de la sesión, de modo que nadie puede pedir ni modificar datos ajenos (hay una prueba que lo vigila).

## Perfil
| Método y ruta         | Descripción |
| --------------------- | ----------- |
| `GET /me`             | Cuenta, perfil y modalidades habilitadas. |
| `PATCH /me`           | Cambia `displayName`, `timezone`, `locale`, `interests` y/o `reminders`. Solo estos campos: cualquier otro (`email`, `status`, `userId`, `activeMode`…) se rechaza con `400`. |
| `POST /me/onboarding` | Configuración inicial completa. Se puede repetir; conserva la primera fecha de término. |
| `PUT /me/mode`        | Modalidad activa. `403 MODE_NOT_AVAILABLE` si la cuenta no la tiene habilitada (en V0.1, solo PERSONAL). |

`reminders` **reemplaza** los tres valores (`enabled`, `quietHoursStart`, `quietHoursEnd`): si se omite el
horario de silencio, se borra. Inicio y fin van siempre juntos (formato `HH:mm`).

## Interés en WORKI Profesional
`GET`, `POST` (una sola vez por persona; repetirlo actualiza la nota) y `DELETE` en `/me/professional-interest`.

## Consentimientos
| Método y ruta                  | Descripción |
| ------------------------------ | ----------- |
| `GET /me/consents`             | Estado vigente de cada tipo. |
| `POST /me/consents`            | Otorga uno (`{ type, version }`). Idempotente para la misma versión. |
| `DELETE /me/consents/:type`    | Lo retira. `TERMS` y `PRIVACY_NOTICE` no se pueden retirar (`409 CONSENT_REQUIRED`); la salida es eliminar la cuenta. |

Cada otorgamiento es una fila nueva y retirar solo marca la fecha: el historial se conserva. El estado
vigente es el de la fila más reciente de cada tipo.

## Exportar los datos — `GET /me/export`
- Descarga un JSON (`Content-Disposition: attachment`, `Cache-Control: no-store`), formato `worki-export-v1`.
- Incluye: cuenta, perfil, modalidades, consentimientos, sesiones, interés profesional, actividad de
  seguridad (hasta 1000 eventos) y solicitudes de privacidad.
- **Nunca** incluye hashes de contraseña, de tokens ni de IP, ni datos de otras personas.
- Deja constancia en `privacy_requests` y en la auditoría. Límite: 3 por hora.
- No pide contraseña (basta la sesión). Si más adelante se quiere más rigor, se puede exigir.
- Cuando existan metas, bienestar y voz (V0.2+), cada módulo debe añadir su sección a la exportación.

## Eliminar la cuenta — `DELETE /me`
- Cuerpo: `{ "password": "..." }`. Eliminación **inmediata**, sin periodo de gracia.
- Contraseña incorrecta: `403 PASSWORD_INCORRECT` (no 401, para que el cliente no intente renovar la sesión).
  Los fallos **cuentan para el bloqueo progresivo**, igual que en el inicio de sesión.
- Borra en cascada todos los datos personales. La auditoría y la solicitud de privacidad se conservan
  **anonimizadas** (`user_id = NULL`).
- Limpia las cookies y envía un correo de confirmación. Límite: 3 por hora.

## Cambiar la contraseña — `POST /me/password`
- Cuerpo: `{ "currentPassword", "newPassword" }`. Cierra **las demás** sesiones y conserva la actual.
- La contraseña nueva se valida igual que al registrarse (y no puede contener el correo).
- Avisa por correo. Límite: 5 por hora.

## Pendiente de revisión legal / de producto
1. **Copias de seguridad:** la eliminación inmediata borra la base de datos principal; los datos pueden
   persistir un tiempo en respaldos. Debe documentarse en el aviso de privacidad.
2. **Cambio de correo:** no incluido; requiere su propio flujo de verificación.
3. **Textos legales:** las versiones de consentimiento siguen siendo borradores.

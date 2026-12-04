# Contenido de DRAX — convenciones

Un archivo JSON = un nivel completo (currículum, columna "Level" del Curriculum Master).

## Estructura de carpetas

```
content_data/
  beginner_galaxy/   level_001_*.json ... level_015_*.json
  a1_galaxy/         level_016_*.json ... level_050_*.json
  a2_galaxy/         level_051_*.json ... level_085_*.json
  b1_galaxy/         level_086_*.json ... level_120_*.json
  b2_galaxy/         level_121_*.json ... level_150_*.json
  b2plus_galaxy/     level_151_*.json ... level_165_*.json
  c1_galaxy/         level_166_*.json ... level_185_*.json
  c2_galaxy/         level_186_*.json ... level_195_*.json
  c2plus_galaxy/     level_196_*.json ... level_200_*.json
```

Nombre de archivo: `level_{número con 3 dígitos}_{slug del topic}.json`.

## Por qué un archivo por nivel (y no un JSON gigante con los 200)

- Un error de sintaxis en un nivel no rompe la carga de los otros 199.
- El loader puede reportar exactamente qué archivo falló y por qué.
- Es más fácil de revisar en control de versiones (git) y de repartir entre
  varias personas si en el futuro alguien más escribe contenido.

## Flujo de carga

1. `ContentLoader` recorre `content_data/**/*.json`.
2. Cada archivo se valida contra `content/schemas.py` (`LevelContent`).
3. Si es válido, se hace upsert en las tablas `Level`, `Lesson`, `Exercise` (ver
   modelo de BD de la Fase 1) usando el campo `level`/`id` como clave natural
   — así se puede volver a ejecutar el loader tras editar un archivo sin
   duplicar datos.
4. Si un archivo falla la validación, se registra el error (archivo + campo +
   motivo) y se continúa con el resto.

## IDs

- `lesson.id`: `lesson-{level:04d}-{letra}` (ej. `lesson-0001-a`).
- `exercise.id`: `ex-{level:04d}-{secuencial:03d}` (ej. `ex-0001-001`).

Esto evita colisiones entre los ~296 lecciones y varios miles de ejercicios
que tendrá el curso completo, y hace trazable de qué nivel viene cada intento
guardado en la tabla `Attempt`.

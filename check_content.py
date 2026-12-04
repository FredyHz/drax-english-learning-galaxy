"""
Verificador de contenido de DRAX.

Ejecutar con: python check_content.py

Hace dos cosas:
  1) Reglas pedagógicas y de formato que el esquema Pydantic NO revisa
     (ids únicos, la respuesta correcta existe entre las opciones, opciones sin
     repetir, tipos de ejercicio que el checker sabe corregir, audio completo...).
     Esta parte trabaja sobre los JSON crudos, sin dependencias.
  2) Si pydantic está instalado, también pasa cada nivel por ContentLoader
     (la validación oficial del esquema de la Fase 3).

Termina con código 1 si encuentra problemas, para poder usarlo antes de commitear.
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

CONTENT_DIR = Path("content_data")

# Tipos que engine/checker.py sabe corregir hoy. Usar otro lanza NotImplementedError.
SUPPORTED_TYPES = {"multiple_choice", "listening_mcq", "fill_blank", "writing_sentence", "speaking_repeat"}
CHOICE_TYPES = {"multiple_choice", "listening_mcq"}
NEEDS_AUDIO = {"listening_mcq", "speaking_repeat"}


def check_level(path: Path, data: dict, seen_ids: set[str], problems: list[str], stats: dict) -> None:
    where = path.name
    lesson_orders = [lesson["order"] for lesson in data["lessons"]]
    if sorted(lesson_orders) != list(range(1, len(lesson_orders) + 1)):
        problems.append(f"{where}: el 'order' de las lecciones no es secuencial desde 1")

    for lesson in data["lessons"]:
        if lesson["id"] in seen_ids:
            problems.append(f"{where}: id de lección repetido: {lesson['id']}")
        seen_ids.add(lesson["id"])
        if not lesson["exercises"]:
            problems.append(f"{where}: la lección {lesson['id']} no tiene ejercicios")

        for ex in lesson["exercises"]:
            ref = f"{where} / {ex['id']}"
            stats["exercises"] += 1
            stats["skills"][ex["skill"]] += 1
            if ex["id"] in seen_ids:
                problems.append(f"{ref}: id de ejercicio repetido")
            seen_ids.add(ex["id"])
            if not ex["id"].startswith(f"ex-{data['level']:04d}-"):
                problems.append(f"{ref}: el id no corresponde al nivel {data['level']}")
            if ex["type"] not in SUPPORTED_TYPES:
                problems.append(f"{ref}: tipo '{ex['type']}' sin corrector en engine/checker.py todavía")
            if not ex.get("explanation", "").strip():
                problems.append(f"{ref}: falta la explicación (DRAX la necesita para dar feedback)")
            if not 1 <= ex["difficulty"] <= 10:
                problems.append(f"{ref}: dificultad fuera de 1-10")
            if ex["type"] in NEEDS_AUDIO and not ex.get("audio_ref"):
                problems.append(f"{ref}: falta audio_ref")
            if ex["type"] in NEEDS_AUDIO and not ex.get("audio_text"):
                problems.append(f"{ref}: falta audio_text (lo que debe decir el audio)")
            if ex.get("audio_ref"):
                # AudioService guarda la caché por NOMBRE de archivo: dos ejercicios con el
                # mismo nombre (aunque estén en carpetas distintas) se pisarían entre sí.
                name = Path(ex["audio_ref"]).name
                if name in stats["audio_names"]:
                    problems.append(f"{ref}: el nombre de audio '{name}' ya lo usa {stats['audio_names'][name]}")
                stats["audio_names"][name] = ref

            if ex["type"] in CHOICE_TYPES:
                options = ex.get("options") or []
                ids = [o["id"] for o in options]
                texts = [o["text"].strip().lower() for o in options]
                if len(options) < 3:
                    problems.append(f"{ref}: menos de 3 opciones")
                if len(set(ids)) != len(ids) or len(set(texts)) != len(texts):
                    problems.append(f"{ref}: opciones repetidas")
                if ex["correct_answer"] not in ids:
                    problems.append(f"{ref}: correct_answer '{ex['correct_answer']}' no está entre las opciones")
                else:
                    stats["answer_positions"][ex["correct_answer"]] += 1
            elif not ex["correct_answer"].strip():
                problems.append(f"{ref}: correct_answer vacío")


def main() -> int:
    files = sorted(CONTENT_DIR.rglob("*.json"))
    if not files:
        print(f"No encontré archivos .json en {CONTENT_DIR}/ — ejecuta esto desde la raíz del proyecto.")
        return 1

    problems: list[str] = []
    seen_ids: set[str] = set()
    levels_seen: dict[int, str] = {}
    stats = {"exercises": 0, "skills": Counter(), "answer_positions": Counter(), "audio_names": {}}

    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name}: JSON inválido ({exc})")
            continue
        level = data.get("level")
        if level in levels_seen:
            problems.append(f"{path.name}: el nivel {level} ya existe en {levels_seen[level]}")
        levels_seen[level] = path.name
        check_level(path, data, seen_ids, problems, stats)
        n_lessons = len(data["lessons"])
        n_ex = sum(len(lesson["exercises"]) for lesson in data["lessons"])
        print(f"  Nivel {level:>3}: {data['topic']:<36} {n_lessons} lección(es), {n_ex} ejercicios")

    print(f"\nTotal: {len(levels_seen)} niveles, {stats['exercises']} ejercicios")
    print("Por habilidad:", dict(stats["skills"]))
    print("Posición de la respuesta correcta (opción múltiple):", dict(sorted(stats["answer_positions"].items())))

    try:
        from content.loader import ContentLoader  # requiere pydantic
        loader = ContentLoader(CONTENT_DIR).load_all()
        print("\nValidación oficial del esquema (Pydantic):")
        print(loader.report())
        if loader.errors:
            problems.append(f"{len(loader.errors)} nivel(es) no pasan el esquema de Pydantic (ver arriba)")
    except ImportError:
        print("\n(Pydantic no está instalado aquí: se omitió la validación del esquema.)")

    if problems:
        print(f"\n❌ {len(problems)} problema(s):")
        for p in problems:
            print("  -", p)
        return 1
    print("\n✅ Contenido sin problemas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

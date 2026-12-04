"""
ContentLoader: recorre content_data/**/*.json, valida cada archivo contra
LevelContent y devuelve los niveles válidos. Un archivo roto no debe tumbar
la carga de los otros 199 (ver content_data/README.md).
"""
from __future__ import annotations
import json
from pathlib import Path

from pydantic import ValidationError

from content.schemas import LevelContent


class ContentLoadError:
    def __init__(self, file_path: Path, error: str):
        self.file_path = file_path
        self.error = error

    def __str__(self):
        return f"{self.file_path}: {self.error}"


class ContentLoader:
    def __init__(self, content_dir: str | Path = "content_data"):
        self.content_dir = Path(content_dir)
        self.levels: dict[int, LevelContent] = {}
        self.errors: list[ContentLoadError] = []

    def load_all(self) -> "ContentLoader":
        self.levels = {}
        self.errors = []
        for file_path in sorted(self.content_dir.rglob("*.json")):
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
                level = LevelContent(**data)
            except (json.JSONDecodeError, ValidationError) as exc:
                self.errors.append(ContentLoadError(file_path, str(exc)))
                continue
            if level.level in self.levels:
                self.errors.append(
                    ContentLoadError(file_path, f"nivel duplicado: ya existe Level {level.level}")
                )
                continue
            self.levels[level.level] = level
        return self

    def get_level(self, level_number: int) -> LevelContent | None:
        return self.levels.get(level_number)

    def lesson_ids_by_level(self) -> dict[int, list[str]]:
        return {num: [lesson.id for lesson in level.lessons] for num, level in self.levels.items()}

    def report(self) -> str:
        lines = [f"Niveles cargados correctamente: {len(self.levels)}"]
        if self.errors:
            lines.append(f"Niveles con errores: {len(self.errors)}")
            lines += [f"  - {e}" for e in self.errors]
        return "\n".join(lines)
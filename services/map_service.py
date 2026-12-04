"""
MapService: traduce el contenido cargado (ContentLoader) + el progreso
guardado (ProgressService) en el árbol que necesita el mapa galáctico:

    Galaxy -> Zone -> Level (con estado y estrellas)

Esta es la capa de DATOS del mapa. Cómo se dibuja (planetas, naves, DRAX
parado en el nodo actual) es la Fase 8 — aquí solo se decide QUÉ mostrar.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from collections import OrderedDict

from sqlalchemy.orm import Session
from sqlalchemy import select, func

from content.loader import ContentLoader
from database.models import LessonProgress
from services.progress_service import ProgressService


@dataclass
class LevelNode:
    level: int
    cefr: str
    galaxy: str
    zone: str
    topic: str
    status: str          # "locked" | "available" | "done"
    stars: int           # estrellas acumuladas en este nivel
    max_stars: int        # 3 * cantidad de lecciones del nivel
    lessons_done: int
    lessons_total: int


class MapService:
    def __init__(self, db: Session, loader: ContentLoader):
        self.db = db
        self.loader = loader
        self.progress = ProgressService(db)

    def build(self, user_id: str) -> list[LevelNode]:
        lesson_map = self.loader.lesson_ids_by_level()
        nodes: list[LevelNode] = []

        for level_num in sorted(self.loader.levels):
            level = self.loader.levels[level_num]
            lesson_ids = [lesson.id for lesson in level.lessons]
            lessons_total = len(lesson_ids)

            stars_earned, lessons_done = self.db.execute(
                select(
                    func.coalesce(func.sum(LessonProgress.stars), 0),
                    func.count(LessonProgress.id),
                ).where(
                    LessonProgress.user_id == user_id,
                    LessonProgress.lesson_id.in_(lesson_ids),
                )
            ).one()

            if lessons_total > 0 and lessons_done >= lessons_total:
                status = "done"
            elif self.progress.is_level_unlocked(user_id, level_num, lesson_map):
                status = "available"
            else:
                status = "locked"

            nodes.append(LevelNode(
                level=level_num,
                cefr=level.cefr.value,
                galaxy=level.galaxy,
                zone=level.zone,
                topic=level.topic,
                status=status,
                stars=stars_earned,
                max_stars=lessons_total * 3,
                lessons_done=lessons_done,
                lessons_total=lessons_total,
            ))
        return nodes

    @staticmethod
    def group_by_galaxy(nodes: list[LevelNode]) -> "OrderedDict[str, OrderedDict[str, list[LevelNode]]]":
        """Agrupa en el orden en que aparecen (no alfabético) — así respeta
        la progresión BEGINNER -> A1 -> A2 -> ... del currículum."""
        tree: "OrderedDict[str, OrderedDict[str, list[LevelNode]]]" = OrderedDict()
        for node in nodes:
            zones = tree.setdefault(node.galaxy, OrderedDict())
            zones.setdefault(node.zone, []).append(node)
        return tree
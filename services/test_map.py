"""
Prueba manual de la Fase 7 (Map).

Ejecutar con: python test_map.py

Nota: por ahora solo existe contenido JSON para el Nivel 1 (content_data/
beginner_galaxy/level_001_alphabet_sounds.json). El mapa real tendrá 200
nodos cuando se complete la Fase 13 (expansión de contenido) — aquí solo
se prueba que la lógica arma el árbol correctamente con lo que hay cargado.
"""
from content.loader import ContentLoader
from database.db import init_db, SessionLocal
from services.map_service import MapService

STATUS_ICON = {"locked": "🔒", "available": "🔵", "done": "🟢"}

init_db()
db = SessionLocal()

loader = ContentLoader("content_data").load_all()
print(loader.report())
print()

map_service = MapService(db, loader)
nodes = map_service.build(user_id="local-user")
tree = map_service.group_by_galaxy(nodes)

for galaxy, zones in tree.items():
    print(f"🌌 {galaxy}")
    for zone, levels in zones.items():
        print(f"  🪐 {zone}")
        for node in levels:
            icon = STATUS_ICON[node.status]
            stars = "⭐" * (node.stars // max(node.lessons_total, 1)) if node.lessons_total else ""
            print(f"    {icon} Level {node.level}: {node.topic}  "
                  f"[{node.lessons_done}/{node.lessons_total} lecciones, "
                  f"{node.stars}/{node.max_stars} estrellas]")
import json
from content.schemas import LevelContent

with open("content_data/beginner_galaxy/level_001_alphabet_sounds.json") as f:
    data = json.load(f)

level = LevelContent(**data)
print("OK -", level.level, "-", level.topic)
print("Lecciones:", [l.title for l in level.lessons])
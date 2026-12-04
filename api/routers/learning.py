"""Mapa, lecciones, comprobación de respuestas, entrega y repaso.

Regla de seguridad: el servidor NUNCA envía la respuesta correcta ni la explicación de un
ejercicio antes de que el estudiante conteste, y la calificación que cuenta (XP, estrellas,
progreso) siempre se calcula en el servidor a partir de las respuestas, no de lo que diga el cliente.
"""
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.deps import get_current_user, get_db
from api.schemas import CheckIn, SubmitIn
from characters.character_service import CharacterService
from database.models import LearnerProfile, LessonProgress
from database.user_models import User
from engine.checker import check_answer
from engine.lesson_engine import LessonSession
from services.gamification_service import GamificationService
from services.map_service import MapService
from services.progress_service import ProgressService
from services.review_service import ReviewService

router = APIRouter(prefix="/api", tags=["learning"])
characters = CharacterService()


# ---------- utilidades ----------
def _public_exercise(ex) -> dict:
    """Lo que se le muestra al estudiante ANTES de responder (sin respuesta ni explicación)."""
    return {
        "id": ex.id, "type": ex.type.value, "skill": ex.skill.value, "difficulty": ex.difficulty,
        "prompt": ex.prompt,
        "options": [{"id": o.id, "text": o.text} for o in ex.options] if ex.options else None,
        "audio_ref": ex.audio_ref, "audio_text": ex.audio_text,
    }


def _display_answer(ex) -> str:
    if ex.options:
        return next((o.text for o in ex.options if o.id == ex.correct_answer), ex.correct_answer)
    return ex.correct_answer


def _find_lesson(request: Request, lesson_id: str):
    entry = request.app.state.lessons.get(lesson_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Lección no encontrada.")
    return entry  # (lesson, level)


def _find_exercise(request: Request, exercise_id: str):
    entry = request.app.state.exercises.get(exercise_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Ejercicio no encontrado.")
    return entry  # (exercise, level)


def _is_unlocked(request: Request, db: Session, user: User, level_number: int) -> bool:
    return ProgressService(db).is_level_unlocked(user.id, level_number, request.app.state.lesson_ids_by_level)


def _ensure_unlocked(request: Request, db: Session, user: User, level_number: int) -> None:
    if not _is_unlocked(request, db, user, level_number):
        raise HTTPException(status_code=403, detail="Este nivel aún está bloqueado. Completa el nivel anterior.")


# ---------- mapa y perfil ----------
@router.get("/map")
def get_map(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    loader = request.app.state.loader
    nodes = MapService(db, loader).build(user.id)
    stars = dict(db.execute(
        select(LessonProgress.lesson_id, LessonProgress.stars).where(LessonProgress.user_id == user.id)
    ).all())
    galaxies = []
    for galaxy, zones in MapService.group_by_galaxy(nodes).items():
        zone_list = []
        for zone, levels in zones.items():
            items = []
            for n in levels:
                content = loader.levels[n.level]
                items.append({
                    "level": n.level, "topic": n.topic, "cefr": n.cefr, "status": n.status,
                    "stars": n.stars, "max_stars": n.max_stars,
                    "lessons_done": n.lessons_done, "lessons_total": n.lessons_total,
                    "is_final_challenge": content.is_final_challenge,
                    "lessons": [{"id": l.id, "title": l.title, "stars": stars.get(l.id, 0)} for l in content.lessons],
                })
            zone_list.append({"name": zone, "levels": items})
        galaxies.append({"name": galaxy, "zones": zone_list})
    return {"galaxies": galaxies}


@router.get("/stats")
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    progress = ProgressService(db)
    profile: LearnerProfile = progress.ensure_profile(user.id, user.username)
    skills = {k: round(v * 100) for k, v in progress.skill_accuracy(user.id).items()}
    return {"xp": profile.xp, "streak_current": profile.streak_current,
            "streak_best": profile.streak_best, "skills": skills}


# ---------- lecciones ----------
@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: str, request: Request, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    lesson, level = _find_lesson(request, lesson_id)
    _ensure_unlocked(request, db, user, level.level)
    return {
        "id": lesson.id, "title": lesson.title,
        "level": {"number": level.level, "topic": level.topic, "cefr": level.cefr.value,
                  "grammar_focus": level.grammar_focus, "learning_objective": level.learning_objective},
        "exercises": [_public_exercise(ex) for ex in lesson.exercises],
    }


@router.post("/exercises/{exercise_id}/check")
def check_exercise(exercise_id: str, body: CheckIn, request: Request,
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Feedback inmediato de UN ejercicio (no guarda nada: la calificación oficial es /submit)."""
    ex, level = _find_exercise(request, exercise_id)
    _ensure_unlocked(request, db, user, level.level)
    result = check_answer(ex, body.answer)
    return {
        "is_correct": result.is_correct, "feedback_state": result.feedback_state.value,
        "message": characters.drax_exercise_feedback(result.feedback_state.value, level.grammar_focus, ex.explanation),
        "explanation": ex.explanation, "correct_answer": _display_answer(ex),
    }


@router.post("/lessons/{lesson_id}/submit")
def submit_lesson(lesson_id: str, body: SubmitIn, request: Request,
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lesson, level = _find_lesson(request, lesson_id)
    _ensure_unlocked(request, db, user, level.level)

    answers: dict[str, str] = {}
    for item in body.answers:
        if item.exercise_id in answers:
            raise HTTPException(status_code=422, detail="Hay respuestas repetidas.")
        answers[item.exercise_id] = item.answer
    if set(answers) != {ex.id for ex in lesson.exercises}:
        raise HTTPException(status_code=422, detail="Faltan respuestas o hay ejercicios que no son de esta lección.")

    session = LessonSession(lesson)
    for ex in lesson.exercises:
        session.submit_answer(answers[ex.id])
    result = session.summary()

    progress = ProgressService(db)
    gamification = GamificationService(db)
    review = ReviewService(db, request.app.state.loader)
    progress.ensure_profile(user.id, user.username)
    _, previous_stars = progress.record_lesson_result(user.id, level, result)
    xp_gained = gamification.award_lesson_xp(user.id, previous_stars, result.stars)
    streak = gamification.register_activity(user.id)
    review.record_lesson_result(user.id, result)
    new_codes = gamification.check_achievements(user.id)

    return {
        "correct_count": result.correct_count, "total": result.total,
        "accuracy": round(result.accuracy, 3), "stars": result.stars,
        "previous_stars": previous_stars, "xp_gained": xp_gained, "streak": streak,
        "results": [{"exercise_id": a.exercise.id, "is_correct": a.result.is_correct,
                     "feedback_state": a.result.feedback_state.value,
                     "correct_answer": _display_answer(a.exercise)} for a in result.attempts],
        "achievements": [{"code": c, **gamification.describe(c),
                          "message": characters.max_achievement(gamification.describe(c)["title"])}
                         for c in new_codes],
        "messages": {"drax": characters.drax_level_complete(level.topic), "max": characters.max_streak(streak)},
    }


# ---------- repaso (Daily Review) ----------
@router.get("/review/daily")
def daily_review(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    review = ReviewService(db, request.app.state.loader)
    cache: dict[int, bool] = {}
    exercises = []
    # Se pide de más y se filtra: el repaso no debe mostrar ejercicios de niveles que el estudiante aún no desbloquea.
    for ex in review.build_daily_review(user.id, limit=60):
        _, level = request.app.state.exercises[ex.id]
        if level.level not in cache:
            cache[level.level] = _is_unlocked(request, db, user, level.level)
        if cache[level.level]:
            exercises.append(ex)
        if len(exercises) == 10:
            break
    weak = [{"tag": w.tag, "accuracy": round(w.accuracy, 2)} for w in review.weak_tags(user.id)]
    return {"exercises": [_public_exercise(e) for e in exercises], "weak_tags": weak}


@router.post("/review/submit")
def submit_review(body: SubmitIn, request: Request, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)):
    """Califica y reprograma el repaso (SM-2). No da XP: así no se puede 'farmear' repitiendo."""
    review = ReviewService(db, request.app.state.loader)
    results = []
    for item in body.answers:
        ex, level = _find_exercise(request, item.exercise_id)
        _ensure_unlocked(request, db, user, level.level)
        res = check_answer(ex, item.answer)
        review.record_attempt(user.id, ex.id, res.feedback_state.value)
        results.append({"exercise_id": ex.id, "is_correct": res.is_correct,
                        "feedback_state": res.feedback_state.value, "correct_answer": _display_answer(ex)})
    return {"results": results}

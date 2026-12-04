"""
Esquemas de contenido para DRAX — English Learning Galaxy.

Estos modelos Pydantic son el "contrato" entre el contenido educativo
(archivos JSON en /content_data) y el motor de la aplicación.

Flujo:
    archivo .json  -->  ContentLoader  -->  valida con estos esquemas
                                        -->  si es válido, se guarda/actualiza
                                             en las tablas de BD (Level, Lesson,
                                             Exercise) definidas en /models

Si un archivo de contenido no cumple el esquema, el loader debe rechazarlo
con un mensaje claro (qué archivo, qué campo, qué esperaba) y NO debe
tumbar el resto de la carga: un nivel roto no debe bloquear los otros 199.
"""

from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class CEFRTier(str, Enum):
    BEGINNER = "BEGINNER"
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    B2_PLUS = "B2+"
    C1 = "C1"
    C2 = "C2"
    C2_PLUS = "C2+"


class Skill(str, Enum):
    LISTENING = "listening"
    SPEAKING = "speaking"
    WRITING = "writing"
    READING = "reading"
    GRAMMAR = "grammar"
    VOCABULARY = "vocabulary"


class ExerciseType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    FILL_BLANK = "fill_blank"
    LISTENING_MCQ = "listening_mcq"
    LISTENING_DICTATION = "listening_dictation"
    SPEAKING_REPEAT = "speaking_repeat"
    WRITING_SENTENCE = "writing_sentence"
    WRITING_REORDER = "writing_reorder"
    READING_COMPREHENSION = "reading_comprehension"
    MATCHING = "matching"


class Option(BaseModel):
    id: str = Field(..., description="Identificador corto de la opción, único dentro de la pregunta ('a','b'...)")
    text: str


class Exercise(BaseModel):
    id: str = Field(..., description="ID único global, ej. 'ex-0001-003'")
    type: ExerciseType
    skill: Skill
    difficulty: float = Field(..., ge=1, le=10)
    prompt: str
    options: Optional[list[Option]] = None
    correct_answer: str = Field(..., description="ID de la opción correcta, o el texto esperado si no hay opciones")
    explanation: str = Field(..., description="Por qué esa es la respuesta correcta — se muestra en el feedback de DRAX")
    audio_ref: Optional[str] = Field(None, description="Referencia a un asset de audio, si aplica")
    audio_text: Optional[str] = Field(None, description="Texto exacto que debe decir el audio (para TTS). Si falta, se usa el prompt")
    tags: list[str] = Field(default_factory=list)

    @field_validator("options")
    @classmethod
    def options_required_for_choice_types(cls, v, info):
        exercise_type = info.data.get("type")
        needs_options = exercise_type in {
            ExerciseType.MULTIPLE_CHOICE,
            ExerciseType.LISTENING_MCQ,
            ExerciseType.MATCHING,
        }
        if needs_options and not v:
            raise ValueError(f"exercise type '{exercise_type}' requires at least one option")
        return v


class Lesson(BaseModel):
    id: str = Field(..., description="ID único global, ej. 'lesson-0001-a'")
    title: str
    order: int = Field(..., ge=1, description="Orden dentro del nivel")
    exercises: list[Exercise] = Field(..., min_length=1)


class LevelContent(BaseModel):
    """Un archivo de contenido = un nivel completo del currículum."""

    level: int = Field(..., ge=1, le=200)
    cefr: CEFRTier
    galaxy: str
    zone: str
    topic: str
    grammar_focus: str
    vocabulary_theme: str
    learning_objective: str
    previous_knowledge_required: str
    is_final_challenge: bool = False
    lessons: list[Lesson] = Field(..., min_length=1)

    @field_validator("lessons")
    @classmethod
    def lesson_orders_are_sequential(cls, v: list[Lesson]):
        orders = sorted(l.order for l in v)
        if orders != list(range(1, len(v) + 1)):
            raise ValueError("lesson 'order' values must be sequential starting at 1")
        return v

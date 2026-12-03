"""Redactores de preguntas por los datos faltantes.

`QuestionWriter` es la interfaz que usan los casos de uso. Hay tres implementaciones:
- `TemplateQuestionWriter`: plantillas de texto, sin modelo.
- `ModelQuestionWriter`: un modelo pequeño redacta todas las preguntas en una sola llamada.
- `FallbackQuestionWriter`: intenta el modelo y, por cada pregunta que falle, usa la plantilla.
"""

import logging
from typing import Protocol

from ..domain.numeric import Language, values_in_text
from ..domain.questions import gap_meaning, template_question
from ..domain.template import Gap
from ..domain.validation import ALWAYS_ALLOWED
from .ports import LanguageModel, ModelError

logger = logging.getLogger(__name__)

LANGUAGE_NAMES: dict[Language, str] = {"es": "Spanish", "en": "English"}
MAX_QUESTION_LENGTH = 220

SYSTEM_PROMPT = """You help a user complete a linear programming problem that is missing some data.
For each item you get the expression of the problem where "?" marks the missing value, and what that value is.
The missing value is always a fixed datum of the problem (a profit, cost, usage per unit or available amount),
never how many units to make, buy or use: that is what the problem will compute.
Write one short, natural question that asks the user for that value, using the everyday words of the
problem (for example "¿Cuánto gana la empresa por cada ventana?" or "¿Cuántas horas tiene disponibles la planta 2?").
- Never use technical terms such as coefficient, objective function, constraint, direction or variable.
- If the expression starts with "?", ask whether the goal is to make that quantity as large or as small as
  possible (for example "¿Se busca ganar lo máximo posible o gastar lo mínimo?").
- Ask only for the missing value. Do not explain, do not answer, do not add numbers.
- Write in the language you are told. Each question must end with a question mark.
Reply only with JSON: {"questions": [{"id": "...", "text": "..."}]}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "text": {"type": "string"}},
                "required": ["id", "text"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["questions"],
    "additionalProperties": False,
}


class QuestionWriter(Protocol):
    """Puerto: redacta una pregunta por cada dato faltante."""

    def write(self, gaps: list[Gap], language: Language, problem: str | None) -> dict[str, str]:
        """Pregunta por cada hueco, indexada por su id."""
        ...


class TemplateQuestionWriter:
    """Preguntas de plantilla, sin modelo; siempre devuelve una por hueco."""

    def write(self, gaps: list[Gap], language: Language, problem: str | None) -> dict[str, str]:
        return {gap.id: template_question(gap, language) for gap in gaps}


class ModelQuestionWriter:
    """Puede devolver menos preguntas que huecos: solo las que pasan los controles."""

    def __init__(self, model: LanguageModel):
        self._model = model

    def write(self, gaps: list[Gap], language: Language, problem: str | None) -> dict[str, str]:
        if not problem:
            return {}
        items = "\n".join(f"- id: {gap.id} | expression: {gap.expression} | missing: {gap_meaning(gap)}"
                          for gap in gaps)
        user = f"Language: {LANGUAGE_NAMES[language]}\nProblem: {problem}\nItems:\n{items}"
        data = self._model.complete_json(SYSTEM_PROMPT, user, SCHEMA)
        wanted = {gap.id for gap in gaps}
        known = values_in_text(problem, language) | ALWAYS_ALLOWED
        return {
            item["id"]: item["text"].strip()
            for item in data.get("questions", [])
            if isinstance(item, dict) and item.get("id") in wanted
            and _acceptable(str(item.get("text", "")), language, known)
        }


class FallbackQuestionWriter:
    """Usa `primary` y completa con `fallback` las preguntas que falten o si `primary` falla."""

    def __init__(self, primary: QuestionWriter, fallback: QuestionWriter):
        self._primary = primary
        self._fallback = fallback

    def write(self, gaps: list[Gap], language: Language, problem: str | None) -> dict[str, str]:
        try:
            written = self._primary.write(gaps, language, problem)
        except (ModelError, ValueError, TypeError, AttributeError) as error:
            logger.warning("No se pudieron redactar las preguntas con el modelo: %s", error)
            written = {}
        missing = [gap for gap in gaps if gap.id not in written]
        return written | self._fallback.write(missing, language, problem) if missing else written


def _acceptable(text: str, language: Language, known: set) -> bool:
    """Una sola pregunta corta, que no trae números ajenos al problema."""
    text = text.strip()
    return (0 < len(text) <= MAX_QUESTION_LENGTH and text.endswith("?") and "\n" not in text
            and values_in_text(text, language) <= known)

"""Interpretación de respuestas que Python no entiende por sí solo.

Cuando el usuario responde con una frase ("cada ventana deja 5 dólares"), pregunta algo
("¿qué es coeficiente?") o dice que no sabe, un modelo pequeño extrae el valor o redacta una
explicación sencilla y vuelve a preguntar. Python valida siempre el resultado.
"""

import logging
from dataclasses import dataclass
from typing import Protocol

from ..domain.numeric import Language, parse_answer, parse_sense, values_in_text
from ..domain.questions import gap_meaning
from ..domain.template import Gap
from ..domain.validation import ALWAYS_ALLOWED
from .ports import LanguageModel, ModelError

logger = logging.getLogger(__name__)

LANGUAGE_NAMES: dict[Language, str] = {"es": "Spanish", "en": "English"}
MISSING = "?"
MAX_REPLY_LENGTH = 400

SYSTEM_PROMPT = """You help a user answer one question about missing data in a linear programming problem.
You get the problem, the item where "?" marks the missing value, what that value is, the question asked and
the user's reply. The missing value is a fixed datum of the problem, never how many units to make or buy.
- If the reply gives the missing value, even inside a sentence or in words, put it in value and leave reply "".
  For numbers write it as the user gave it, with digits ("5", "0.25", "25%"). If the item is whether to
  maximize or minimize, write "max" or "min".
- Otherwise (the user asks what something means, does not know, or answers something else) write "?" in value,
  and in reply explain in one sentence, with simple everyday words of the problem, what is being asked, and end
  with one question that asks for that value itself (for example "¿Cuánto dinero gana la empresa por cada
  ventana?"). Do not offer further help. Never use technical terms such as coefficient, objective function,
  constraint or variable. Write reply in the language you are told.
- Never suggest, estimate or invent a value. Never answer for the user.
Reply only with JSON: {"value": "...", "reply": "..."}"""

SCHEMA = {
    "type": "object",
    "properties": {"value": {"type": "string"}, "reply": {"type": "string"}},
    "required": ["value", "reply"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Interpretation:
    """Lo que se entendió de una respuesta: el valor o la aclaración para volver a preguntar."""

    value: str | None = None
    """El valor que dio el usuario, ya comprobado; None si no lo dio."""
    reply: str | None = None
    """Lo que se le dice al usuario cuando no dio el valor; None para usar el aviso de plantilla."""


class AnswerInterpreter(Protocol):
    """Puerto: interpreta una respuesta que Python no pudo leer."""

    def interpret(self, gap: Gap, question: str, answer: str, language: Language,
                  problem: str | None) -> Interpretation:
        ...


class NoAnswerInterpreter:
    """Sin modelo: la respuesta no se interpreta y se repregunta con la plantilla."""

    def interpret(self, gap: Gap, question: str, answer: str, language: Language,
                  problem: str | None) -> Interpretation:
        return Interpretation()


class ModelAnswerInterpreter:
    """Un modelo extrae el valor de la frase o redacta la aclaración; Python valida lo que devuelve."""

    def __init__(self, model: LanguageModel):
        self._model = model

    def interpret(self, gap: Gap, question: str, answer: str, language: Language,
                  problem: str | None) -> Interpretation:
        if not problem:
            return Interpretation()
        user = (f"Language: {LANGUAGE_NAMES[language]}\nProblem: {problem}\nItem: {gap.expression}\n"
                f"Missing: {gap_meaning(gap)}\n"
                f"Question asked: {question}\nUser reply: {answer}")
        try:
            data = self._model.complete_json(SYSTEM_PROMPT, user, SCHEMA)
        except ModelError as error:
            logger.warning("No se pudo interpretar la respuesta con el modelo: %s", error)
            return Interpretation()
        value = str(data.get("value", "")).strip()
        if value and value != MISSING and _given_by_user(value, gap, answer, language):
            return Interpretation(value=value)
        reply = str(data.get("reply", "")).strip()
        known = values_in_text(problem, language) | values_in_text(answer, language) | ALWAYS_ALLOWED
        return Interpretation(reply=reply if _acceptable_reply(reply, language, known) else None)


def _given_by_user(value: str, gap: Gap, answer: str, language: Language) -> bool:
    """El valor extraído debe salir de lo que escribió el usuario: el modelo no puede inventarlo."""
    if gap.kind == "sense":
        return parse_sense(value) is not None
    number = parse_answer(value, language) or parse_answer(value, "en")
    return number is not None and number in values_in_text(answer, language)


def _acceptable_reply(reply: str, language: Language, known: set) -> bool:
    """Corta, termina en pregunta y no trae números que no estén en el problema ni en la respuesta."""
    return (0 < len(reply) <= MAX_REPLY_LENGTH and reply.endswith("?")
            and values_in_text(reply, language) <= known)

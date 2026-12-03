"""Casos de uso: formular un problema y completar sus datos faltantes."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal, Mapping

from ..domain.errors import InvalidTemplate
from ..domain.formulated import FormulatedProblem, formulate
from ..domain.numeric import Language, parse_answer, parse_sense
from ..domain.questions import with_retry_notice
from ..domain.template import SENSE_GAP, Template
from ..domain.validation import clear_invented_values
from .answers import AnswerInterpreter
from .formulation import SCHEMA, SYSTEM_PROMPT, template_from_model
from .ports import LanguageModel
from .questions import QuestionWriter

Status = Literal["complete", "needs_input", "incomplete"]


@dataclass(frozen=True)
class Question:
    id: str
    text: str


@dataclass(frozen=True)
class Outcome:
    """Resultado de un turno: `complete` con el problema, `needs_input` con preguntas o `incomplete`
    cuando se acabaron las rondas."""

    status: Status
    template: Template
    questions: tuple[Question, ...] = ()
    problem: FormulatedProblem | None = None
    """Solo cuando la plantilla está completa."""


class FormulateProblem:
    """El modelo convierte el texto en plantilla; si faltan datos, se redactan las preguntas."""

    ATTEMPTS = 2
    """Si el modelo devuelve una plantilla mal formada, se le pide una vez más."""

    def __init__(self, model: LanguageModel, questions: QuestionWriter):
        self._model = model
        self._questions = questions

    def execute(self, problem: str, language: Language) -> Outcome:
        """Formula el texto y quita los valores que el modelo inventó (los que no aparecen en el texto)."""
        template = clear_invented_values(self._formulate(problem), problem, language)
        return _outcome(template, language, self._questions, problem)

    def _formulate(self, problem: str) -> Template:
        for attempt in range(1, self.ATTEMPTS + 1):
            try:
                return template_from_model(self._model.complete_json(SYSTEM_PROMPT, problem, SCHEMA))
            except InvalidTemplate:
                if attempt == self.ATTEMPTS:
                    raise


@dataclass(frozen=True)
class Answer:
    text: str
    question: str = ""
    """La pregunta que se le hizo; da contexto para interpretar la respuesta."""


class CompleteProblem:
    """Pone las respuestas del usuario en los huecos. No vuelve a formular.

    Python intenta leer cada respuesta; si no puede, el intérprete extrae el valor de la frase
    o redacta una aclaración y vuelve a preguntar.
    """

    def __init__(self, questions: QuestionWriter, interpreter: AnswerInterpreter, max_rounds: int):
        self._questions = questions
        self._interpreter = interpreter
        self._max_rounds = max_rounds

    def execute(self, template: Template, answers: Mapping[str, Answer], language: Language, round_: int,
                problem: str | None = None) -> Outcome:
        """Llena los huecos con las respuestas que sirven y vuelve a preguntar por los que siguen vacíos.

        En la última ronda, si aún faltan datos, devuelve `incomplete`. Lanza `InvalidTemplate` si una
        respuesta es para un hueco que la plantilla no tiene.
        """
        gaps = {gap.id: gap for gap in template.gaps()}
        unknown = set(answers) - set(gaps)
        if unknown:
            raise InvalidTemplate(f"Respuestas para datos que no faltan: {sorted(unknown)}")
        replies: dict[str, str | None] = {}
        for gap_id, answer in answers.items():
            filled = _fill(template, gap_id, answer.text, language)
            if filled is None:
                interpretation = self._interpreter.interpret(
                    gaps[gap_id], answer.question, answer.text, language, problem)
                if interpretation.value is not None:
                    filled = _fill(template, gap_id, interpretation.value, language)
                if filled is None:
                    replies[gap_id] = interpretation.reply
                    continue
            template = filled
        if template.gaps() and round_ >= self._max_rounds:
            return Outcome("incomplete", template)
        return _outcome(template, language, self._questions, problem, replies)


def _fill(template: Template, gap_id: str, text: str, language: Language) -> Template | None:
    """Pone una respuesta en su hueco. None si la respuesta no sirve para ese dato."""
    if gap_id == SENSE_GAP:
        sense = parse_sense(text)
        return None if sense is None else template.with_sense(sense)
    value = parse_answer(text, language)
    return None if value is None else template.with_value(gap_id, value)


def _outcome(template: Template, language: Language, writer: QuestionWriter, problem: str | None,
             replies: Mapping[str, str | None] = MappingProxyType({})) -> Outcome:
    """`replies`: huecos cuya respuesta no sirvió, con la aclaración del intérprete o None."""
    gaps = template.gaps()
    if not gaps:
        return Outcome("complete", template, problem=formulate(template))
    to_write = [gap for gap in gaps if not replies.get(gap.id)]
    texts = writer.write(to_write, language, problem) if to_write else {}
    questions = []
    for gap in gaps:
        if replies.get(gap.id):
            text = replies[gap.id]
        elif gap.id in replies:
            text = with_retry_notice(texts[gap.id], gap, language)
        else:
            text = texts[gap.id]
        questions.append(Question(gap.id, text))
    return Outcome("needs_input", template, tuple(questions))

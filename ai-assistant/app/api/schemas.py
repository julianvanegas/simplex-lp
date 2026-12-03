"""Contrato HTTP del servicio. Los nombres salen en camelCase.

Validación y saneamiento en la frontera: el texto se normaliza (Unicode NFC, sin
caracteres de control, sin espacios sobrantes) antes de medir su largo; los números
son finitos y de magnitud razonable; las listas tienen tope y no se aceptan campos
desconocidos en las peticiones.
"""

import re
import unicodedata
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from ..domain.template import MAX_DIMENSION

Language = Literal["es", "en"]

MAX_ABS_VALUE = 1e12
"""Mayor valor absoluto de un dato; uno mayor no es un dato realista de un problema."""

MAX_TERMS = MAX_DIMENSION + 2
"""Términos en un lado de una restricción: uno por variable, la constante y el total."""

CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f​-‏ -‮⁠-⁤﻿]")


def clean_text(value: str) -> str:
    """Normaliza el texto: NFC, saltos de línea `\\n`, sin caracteres de control ni invisibles, sin espacios de sobra."""
    value = unicodedata.normalize("NFC", value).replace("\r\n", "\n").replace("\r", "\n")
    value = CONTROL_CHARACTERS.sub("", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def clean_line(value: str) -> str:
    """Como `clean_text`, pero en una sola línea."""
    return re.sub(r"\s+", " ", clean_text(value))


def text(min_length: int, max_length: int) -> type[str]:
    """Texto limpio; el largo se mide después de limpiarlo, así un texto de solo espacios no pasa."""
    return Annotated[str, AfterValidator(clean_text), Field(min_length=min_length, max_length=max_length)]


def line(min_length: int, max_length: int) -> type[str]:
    return Annotated[str, AfterValidator(clean_line), Field(min_length=min_length, max_length=max_length)]


MAX_GAPS = 1 + MAX_TERMS * (1 + 2 * MAX_DIMENSION)
"""Datos que pueden faltar: el sentido y cada término del objetivo y de las restricciones."""
Value = Annotated[float, Field(strict=True, allow_inf_nan=False, ge=-MAX_ABS_VALUE, le=MAX_ABS_VALUE)]
GapId = Annotated[str, Field(pattern=r"^(sense|objective\.\d{1,2}|constraints\.\d{1,2}\.(left|right)\.\d{1,2})$")]

PROBLEM_EXAMPLE = (
    "Una carpintería fabrica mesas y sillas. Cada mesa deja 50 dólares de ganancia y cada silla 80. "
    "Una mesa usa 2 horas de carpintería y una silla 1; hay 100 horas. Una mesa usa 1 hora de pintura "
    "y una silla 3; hay 90 horas. ¿Cuántas de cada una conviene fabricar?"
)


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Request(Schema):
    model_config = ConfigDict(extra="forbid")


class TermDTO(Request):
    """Un término de una expresión de la plantilla."""

    variable: line(1, 200) = Field(description="Nombre de la variable, `const` o `$total`.")
    value: Value | None = Field(description="None: el dato falta y se preguntará.")


class ConstraintDTO(Request):
    """Una restricción de la plantilla: izquierda (relación) derecha."""

    left: list[TermDTO] = Field(max_length=MAX_TERMS, description="Términos del lado izquierdo.")
    relation: Literal["<=", ">=", "="] = Field(description="`<=`, `>=` o `=`.")
    right: list[TermDTO] = Field(max_length=MAX_TERMS, description="Términos del lado derecho.")


class TemplateDTO(Request):
    """Plantilla con nombres, tal como la devolvió el servicio en la respuesta anterior."""

    sense: Literal["max", "min"] | None = Field(description="None: el problema no dice si se maximiza o se minimiza.")
    variables: list[line(1, 200)] = Field(
        min_length=1, max_length=MAX_DIMENSION, description="Nombre de cada variable, en el orden x1…xn."
    )
    objective: list[TermDTO] = Field(max_length=MAX_TERMS, description="Términos de la función objetivo.")
    constraints: list[ConstraintDTO] = Field(max_length=MAX_DIMENSION, description="Restricciones.")


class FormulateRequest(Request):
    """Primer turno: el enunciado del problema."""

    model_config = ConfigDict(json_schema_extra={"examples": [{"problem": PROBLEM_EXAMPLE, "language": "es"}]})

    problem: text(10, 4000) = Field(description="Enunciado en lenguaje natural.")
    language: Language = Field(default="es", description="Idioma del enunciado y de las preguntas.")


class AnswerDTO(Request):
    """Respuesta del usuario a una de las `questions`."""

    id: GapId = Field(description="El `id` de la pregunta que se responde.")
    value: line(1, 500) = Field(description="Respuesta del usuario, en número o en frase.")
    question: line(0, 1000) = Field(default="", description="La pregunta que se le hizo; ayuda a interpretar respuestas en frase.")


class CompleteRequest(Request):
    """Turnos siguientes: la plantilla anterior y las respuestas del usuario."""

    template: TemplateDTO = Field(description="La plantilla tal como llegó en la respuesta anterior.")
    answers: list[AnswerDTO] = Field(max_length=MAX_GAPS, description="Una respuesta por cada pregunta contestada.")
    language: Language = Field(default="es", description="Idioma de las preguntas que se devuelvan.")
    round: int = Field(default=1, ge=1, le=100, description="Veces que el usuario ha respondido; limita las repreguntas.")
    problem: text(10, 4000) | None = Field(
        default=None, description="Texto original del problema. Si se envía, las repreguntas se redactan de forma natural."
    )


class QuestionDTO(Schema):
    """Un dato que falta y cómo preguntarlo."""

    id: str = Field(description="Identificador del dato; se devuelve en `answers[].id`.")
    text: str = Field(description="Pregunta lista para mostrar al usuario.")


class ResponseTermDTO(Schema):
    """Un término de una expresión de la plantilla."""

    variable: str = Field(description="Nombre de la variable, `const` (número suelto) o `$total` (suma de todas).")
    value: float | None = Field(description="Valor; null si el dato falta y se preguntará.")


class ResponseConstraintDTO(Schema):
    """Una restricción de la plantilla: izquierda (relación) derecha."""

    left: list[ResponseTermDTO] = Field(description="Términos del lado izquierdo.")
    relation: Literal["<=", ">=", "="] = Field(description="`<=`, `>=` o `=`.")
    right: list[ResponseTermDTO] = Field(description="Términos del lado derecho.")


class ResponseTemplateDTO(Schema):
    """La plantilla que sale del servicio; vuelve como `TemplateDTO`, que es más estricto."""

    sense: Literal["max", "min"] | None = Field(description="`max`, `min`, o null si el problema no lo dice.")
    variables: list[str] = Field(description="Nombre de cada variable, en el orden x1…xn.")
    objective: list[ResponseTermDTO] = Field(description="Términos de la función objetivo.")
    constraints: list[ResponseConstraintDTO] = Field(description="Restricciones.")


JsonNumber = int | float
"""Entero cuando el valor lo es; si no, decimal."""


class FormulatedConstraintDTO(Schema):
    """Una restricción del problema formulado: coeficientes (relación) lado derecho."""

    coefficients: list[JsonNumber] = Field(description="Coeficiente de cada variable, en el orden de `template.variables`.")
    relation: Literal["<=", ">=", "="] = Field(description="`<=`, `>=` o `=`.")
    rhs: JsonNumber = Field(description="Lado derecho; puede ser negativo.")


class FormulatedProblemDTO(Schema):
    """El problema completo: variables a la izquierda y constantes a la derecha."""

    sense: Literal["max", "min"] = Field(description="`max` o `min`.")
    objective: list[JsonNumber] = Field(description="Coeficiente de cada variable en la función objetivo.")
    constraints: list[FormulatedConstraintDTO] = Field(description="Restricciones.")


class OutcomeResponse(Schema):
    """Resultado de un turno de formulación."""

    status: Literal["complete", "needs_input", "incomplete"] = Field(
        description="`complete`: listo para resolver. `needs_input`: responder `questions`. `incomplete`: se acabaron las rondas."
    )
    template: ResponseTemplateDTO = Field(description="Plantilla con nombres; se devuelve tal cual en `POST /api/complete`.")
    questions: list[QuestionDTO] = Field(description="Datos que faltan; vacío si `status` no es `needs_input`.")
    problem: FormulatedProblemDTO | None = Field(description="El problema formulado; solo cuando `status` es `complete`.")


class ErrorResponse(BaseModel):
    """Forma de todas las respuestas de error del servicio."""

    detail: str = Field(description="Mensaje en español, listo para mostrar al usuario.")
    errors: list[str] | None = Field(
        default=None, description="Solo en 422 de validación: todos los problemas encontrados; `detail` es el primero."
    )


class HealthResponse(BaseModel):
    """Estado del servicio."""

    status: Literal["ok"] = Field(default="ok", description="Siempre `ok` si el servicio responde.")

"""Lo que se le pide al modelo: instrucción, esquema de respuesta y lectura de lo que devuelve.

La instrucción y el esquema son fijos para que el proveedor los guarde en caché.
El esquema no usa `null` (no está confirmado en el modo estricto): un dato faltante se escribe "?".
"""

import logging

from ..domain.errors import InvalidTemplate
from ..domain.numeric import parse_answer
from ..domain.template import Constraint, Template, Term

logger = logging.getLogger(__name__)

MISSING = "?"

SYSTEM_PROMPT = """You turn a linear programming word problem into a template. Reply only with the JSON object.
Be strict: use only what the problem states explicitly. Never assume, guess or fill in data from common
sense, typical values or what the question seems to want. Anything not stated explicitly is missing: write "?".
- sense: "max" or "min" only if the problem says explicitly whether to maximize or minimize; otherwise "?".
- variables: the decision variables, named with the words of the problem, in its language.
- objective and each constraint side: a list of terms {variable, value}. The objective holds the value per
  unit of the quantity to optimize (profit, cost, time…) for each variable, even when sense is "?".
- variable is a declared variable, "const" for a plain number, or "$total" for the sum of all variables.
  Example: "at least 30% of all items are chairs" -> left [chairs "1"], relation ">=", right [$total "0.3"].
  "$total" only multiplies the sum of all variables by a share. A plain amount always goes in "const":
  "at least 100 workers in total" -> left [$total "1"], relation ">=", right [const "100"].
- value is a number written with digits and a decimal point, without thousands separators ("1500", "0.3").
  Copy each number from the text. Write percentages as fractions (30% -> "0.3") and other fractions with
  6 decimals (a third -> "0.333333"). Never compute or invent values.
- If the problem needs a number it does not state explicitly, write "?" as its value, even if it seems obvious.
- Keep every limit the problem describes, even if its amount is not stated: if it says how much of a resource
  each variable uses but not how much is available, still write that constraint with "?" as its limit.
- Omit zero coefficients and non-negativity constraints."""

_TERM = {
    "type": "object",
    "properties": {
        "variable": {"type": "string"},
        "value": {"type": "string"},
    },
    "required": ["variable", "value"],
    "additionalProperties": False,
}

SCHEMA = {
    "type": "object",
    "properties": {
        "sense": {"type": "string", "enum": ["max", "min", MISSING]},
        "variables": {"type": "array", "items": {"type": "string"}},
        "objective": {"type": "array", "items": _TERM},
        "constraints": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "left": {"type": "array", "items": _TERM},
                    "relation": {"type": "string", "enum": ["<=", ">=", "="]},
                    "right": {"type": "array", "items": _TERM},
                },
                "required": ["left", "relation", "right"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["sense", "variables", "objective", "constraints"],
    "additionalProperties": False,
}


def template_from_model(data: dict) -> Template:
    """Convierte la respuesta del modelo en plantilla. Falla si la estructura no tiene sentido."""
    try:
        variables = tuple(name.strip() for name in data["variables"])
        # Sin objetivo, cada variable queda con su coeficiente faltante y se pregunta.
        objective = _terms(data["objective"]) or tuple(Term(name, None) for name in variables)
        return Template(
            sense=None if data["sense"] == MISSING else data["sense"],
            variables=variables,
            objective=objective,
            constraints=tuple(
                Constraint(_terms(c["left"]), c["relation"], _terms(c["right"])) for c in data["constraints"]
            ),
        )
    except (KeyError, TypeError, ValueError) as error:
        if isinstance(error, InvalidTemplate):
            raise
        # El detalle técnico queda en el registro; al cliente le llega un mensaje sin datos internos.
        logger.warning("Plantilla mal formada del modelo: %r", error)
        raise InvalidTemplate("No se pudo interpretar el problema. Intenta escribirlo de otra forma.") from None


def _terms(items: list[dict]) -> tuple[Term, ...]:
    return tuple(Term(item["variable"].strip(), _value(item["value"])) for item in items)


def _value(text: str):
    """Valor de un término: None si es "?" o si el texto no se entiende como número."""
    return None if text.strip() == MISSING else parse_answer(text, "en")

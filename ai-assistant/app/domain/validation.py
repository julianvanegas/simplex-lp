"""Revisa que cada número de la plantilla salga del texto del problema."""

from fractions import Fraction

from .numeric import Language, values_in_text
from .template import Template

ALWAYS_ALLOWED = {Fraction(0), Fraction(1)}
"""El 1 se escribe sin nombrarlo ("mesas >= sillas") y el 0 es un lado vacío."""

TOLERANCE = Fraction(1, 10**5)
"""Margen relativo para fracciones escritas en decimal: un tercio llega como 0.333333."""


def clear_invented_values(template: Template, problem: str, language: Language) -> Template:
    """Convierte en faltante cada valor que no aparece en el texto: el modelo lo inventó."""
    known = values_in_text(problem, language) | ALWAYS_ALLOWED
    result = template
    for term_id, term in template.terms():
        if term.value is not None and not _is_known(abs(term.value), known):
            result = result.with_value(term_id, None)
    return result


def _is_known(value: Fraction, known: set[Fraction]) -> bool:
    return any(abs(value - k) <= TOLERANCE * max(Fraction(1), k) for k in known)

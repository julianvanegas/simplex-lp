"""Problema formulado: la plantilla completa escrita como vectores, listo para resolverse.

Las variables quedan a la izquierda y las constantes a la derecha. Los coeficientes siguen
el orden de `Template.variables`, que dice qué representa cada x1…xn.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .errors import IncompleteTemplate
from .template import CONSTANT, TOTAL, Relation, Sense, Template, Term


@dataclass(frozen=True)
class FormulatedConstraint:
    """Una restricción: coeficientes (relación) lado derecho."""

    coefficients: tuple[Fraction, ...]
    relation: Relation
    rhs: Fraction


@dataclass(frozen=True)
class FormulatedProblem:
    """El problema completo, sin datos faltantes."""

    sense: Sense
    objective: tuple[Fraction, ...]
    constraints: tuple[FormulatedConstraint, ...]


def formulate(template: Template) -> FormulatedProblem:
    """Convierte una plantilla sin datos faltantes; con alguno lanza `IncompleteTemplate`."""
    if template.gaps() or template.sense is None:
        raise IncompleteTemplate("La plantilla todavía tiene datos faltantes.")
    objective, _ = _vector(template.objective, template.variables)
    constraints = []
    for constraint in template.constraints:
        left, left_constant = _vector(constraint.left, template.variables)
        right, right_constant = _vector(constraint.right, template.variables)
        constraints.append(FormulatedConstraint(
            coefficients=tuple(a - b for a, b in zip(left, right)),
            relation=constraint.relation,
            rhs=right_constant - left_constant,
        ))
    return FormulatedProblem(template.sense, tuple(objective), tuple(constraints))


def _vector(terms: tuple[Term, ...], variables: tuple[str, ...]) -> tuple[list[Fraction], Fraction]:
    """Coeficiente de cada variable y la constante de un lado. `$total` suma a todas las variables."""
    coefficients = dict.fromkeys(variables, Fraction(0))
    constant = Fraction(0)
    for term in terms:
        if term.variable == CONSTANT:
            constant += term.value
        elif term.variable == TOTAL:
            for name in variables:
                coefficients[name] += term.value
        else:
            coefficients[term.variable] += term.value
    return list(coefficients.values()), constant

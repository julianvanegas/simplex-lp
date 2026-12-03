"""Forma estándar del problema y renglón 0 inicial."""

from __future__ import annotations

from typing import Literal

from .base import BigMValue, ContractModel, Rational
from .problem import Relation


VariableKind = Literal["decision", "slack", "excess", "artificial"]


class StandardVariable(ContractModel):
    """Una variable de la forma estándar."""

    name: str
    """Nombre: `x1`, `S1` (holgura), `E2` (exceso), `R3` (artificial)…"""
    kind: VariableKind
    """`decision`, `slack` (holgura), `excess` (exceso) o `artificial`."""
    constraint: int | None
    """Restricción (desde 1) a la que pertenece; null en las variables de decisión."""


class ObjectiveTerm(ContractModel):
    """Un término de la función objetivo en forma estándar."""

    var: str
    """Nombre de la variable."""
    coef: BigMValue
    """Coeficiente; las artificiales llevan ±M."""


class Term(ContractModel):
    """Un término de una restricción en forma estándar."""

    var: str
    """Nombre de la variable."""
    coef: Rational
    """Coeficiente."""


class StandardConstraint(ContractModel):
    """Una restricción ya convertida en igualdad."""

    index: int
    """Número de la restricción, desde 1."""
    flipped: bool
    """True si se multiplicó por −1 porque el lado derecho era negativo."""
    original_relation: Relation
    """Relación tal como se escribió."""
    normalized_relation: Relation
    """Relación después de multiplicar por −1, si hizo falta."""
    terms: list[Term]
    """Términos del lado izquierdo, con holguras, excesos y artificiales."""
    rhs: Rational
    """Lado derecho, siempre ≥ 0."""


class ObjectiveRow(ContractModel):
    """Renglón 0 del tablero: coeficientes y lado derecho."""

    coefficients: list[BigMValue]
    """Un coeficiente por variable, en el orden de `standardForm.variables`."""
    rhs: BigMValue
    """Lado derecho."""


class StandardForm(ContractModel):
    """Forma estándar del problema, lista para la Gran M y el simplex revisado."""

    min_to_max: bool
    """True si el problema era de minimizar y se maximiza −Z."""
    objective_target: Literal["Z", "-Z"]
    """Función que se maximiza: `Z` o `-Z`."""
    variables: list[StandardVariable]
    """Todas las variables, en el orden de las columnas del tablero."""
    objective: list[ObjectiveTerm]
    """Función objetivo en forma estándar, con la penalización M de las artificiales."""
    constraints: list[StandardConstraint]
    """Restricciones convertidas en igualdades."""
    initial_basis: list[str]
    """Variables básicas iniciales, una por restricción."""
    row0_before_pricing: ObjectiveRow
    """Renglón 0 antes de quitar las M de las artificiales básicas."""
    priced_out_rows: list[int]
    """Restricciones (desde 1) que se restaron del renglón 0 para quitar esas M."""

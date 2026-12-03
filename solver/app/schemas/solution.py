"""Solución leída del tablero óptimo."""

from __future__ import annotations

from typing import Literal

from .base import ContractModel, Rational
from .problem import Relation


class VariableValue(ContractModel):
    """Valor de una variable de decisión."""

    name: str
    """Nombre: `x1`, `x2`…"""
    value: Rational
    """Valor en la solución."""


class ConstraintResult(ContractModel):
    """Cómo queda una restricción original con la solución."""

    index: int
    """Número de la restricción, desde 1."""
    lhs: Rational
    """Lado izquierdo evaluado en la solución."""
    relation: Relation
    """Relación original."""
    rhs: Rational
    """Lado derecho original."""
    kind: Literal["slack", "excess", "equality"]
    """`slack` (holgura, ≤), `excess` (exceso, ≥) o `equality` (igualdad, =)."""
    amount: Rational
    """Holgura o exceso: lo que falta o sobra para llegar al lado derecho; 0 si la restricción está activa."""


class Solution(ContractModel):
    """Solución óptima, leída del tablero final."""

    variables: list[VariableValue]
    """Valor de cada variable de decisión."""
    z: Rational
    """Valor óptimo de Z, con el signo del problema original."""
    constraints: list[ConstraintResult]
    """Holgura o exceso de cada restricción."""

"""Iteraciones del simplex revisado: cada base se calcula a partir de B⁻¹."""

from __future__ import annotations

from typing import Literal

from .base import BigMValue, ContractModel, Rational
from .iterations import Decision


class ReducedCost(ContractModel):
    """Costo reducido de una variable no básica."""

    var: str
    """Nombre de la variable."""
    cost: BigMValue
    """z_j − c_j = c_B B⁻¹ a_j − c_j."""


class RevisedIteration(ContractModel):
    """Una iteración del simplex revisado: se calcula a partir de B⁻¹, sin el tablero completo."""

    index: int
    """Número de la iteración; 0 es la base inicial."""
    phase: Literal["main", "alternate"]
    """`main`, o `alternate` en los pasos hacia otra solución óptima."""
    basis: list[str]
    """Variables básicas, en el orden de las filas de B."""
    basic_costs: list[BigMValue]
    """c_B: costos de las básicas en la función que se maximiza (Z o −Z)."""
    inverse: list[list[Rational]]
    """B⁻¹, fila por fila, con fracciones exactas."""
    values: list[Rational]
    """x_B = B⁻¹ b."""
    objective: BigMValue
    """c_B · x_B, el valor de la función que se maximiza."""
    reduced_costs: list[ReducedCost]
    """Costos reducidos de las variables no básicas."""
    entering_column: list[Rational] | None
    """d = B⁻¹ a_j de la variable que entra; None si no entra ninguna."""
    ratios: list[Rational | None] | None
    """Razones x_B / d de la prueba de la razón mínima (null donde d ≤ 0); null si no entra ninguna variable."""
    decision: Decision
    """Lo que se decide en esta base, con la misma forma que en las iteraciones de la Gran M."""

"""Recorrido de cada método: la Gran M y el simplex revisado."""

from __future__ import annotations

from typing import Literal

from .base import ContractModel
from .iterations import Iteration
from .revised import RevisedIteration
from .solution import Solution


class MethodResult(ContractModel):
    """Lo que es igual en los dos métodos: resultado, solución e indicadores del recorrido."""

    status: Literal["optimal", "infeasible", "unbounded"]
    """`optimal`, `infeasible` (sin solución factible) o `unbounded` (Z no acotada)."""
    solution: Solution | None
    """Solución óptima de este método; null si no hay óptimo."""
    degenerate_iterations: list[int]
    """Iteraciones en las que alguna variable básica valió 0."""
    cycle_detected_at: int | None
    """Iteración en la que se repitió una base; desde ahí se aplica la regla de Bland. null si no hubo ciclo."""


class BigMResult(MethodResult):
    """Resolución por el método de la Gran M: tablero completo en cada iteración."""

    iterations: list[Iteration]
    """Iteraciones de la Gran M, desde el tablero inicial."""


class RevisedResult(MethodResult):
    """Resolución por el simplex revisado: B⁻¹ en cada base, sin el tablero completo."""

    iterations: list[RevisedIteration]
    """Iteraciones del simplex revisado, desde la base inicial."""

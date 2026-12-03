"""Comparación entre los resultados de la Gran M y del simplex revisado."""

from __future__ import annotations

from dataclasses import dataclass

from .simplex import SimplexResult


@dataclass(frozen=True)
class MethodComparison:
    """Si los dos métodos coinciden en estado, solución y recorrido."""

    same_status: bool
    same_solution: bool
    same_bases: bool
    """Las mismas bases en el mismo orden."""


def compare_methods(big_m: SimplexResult, revised: SimplexResult) -> MethodComparison:
    """Compara dos resultados del mismo problema; la solución se compara con valores exactos."""
    return MethodComparison(
        same_status=revised.run.status == big_m.run.status,
        same_solution=revised.solution == big_m.solution,
        same_bases=revised.run.visited_bases == big_m.run.visited_bases,
    )

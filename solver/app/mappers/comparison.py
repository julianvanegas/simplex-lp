"""Comparación de métodos del dominio → `comparison` del contrato."""

from __future__ import annotations

from ..domain import comparison as domain
from ..schemas import MethodComparison


def comparison_model(comparison: domain.MethodComparison) -> MethodComparison:
    return MethodComparison(
        same_status=comparison.same_status,
        same_solution=comparison.same_solution,
        same_bases=comparison.same_bases,
    )

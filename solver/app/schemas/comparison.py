"""Comparación entre la Gran M y el simplex revisado."""

from __future__ import annotations

from .base import ContractModel


class MethodComparison(ContractModel):
    """Comparación de los dos métodos; solo existe cuando los dos resolvieron el problema."""

    same_status: bool
    """True si los dos métodos llegan al mismo resultado (óptimo, infactible o no acotado)."""
    same_solution: bool
    """True si los dos métodos dan la misma solución y el mismo Z."""
    same_bases: bool
    """True si los dos métodos visitan exactamente las mismas bases en el mismo orden."""

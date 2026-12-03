"""Respuesta completa de `POST /api/solve`."""

from __future__ import annotations

from typing import Literal

from .base import ContractModel, Rational
from .comparison import MethodComparison
from .graphical import Graphical
from .methods import BigMResult, RevisedResult
from .sensitivity import Sensitivity
from .solution import Solution
from .standard_form import StandardForm


class SolveResponse(ContractModel):
    """Resultado del problema, el recorrido de cada método y su comparación.

    El resultado (estado, solución, sensibilidad) es el de la Gran M o, si esta falla, el del
    simplex revisado. Un método que falla llega en `null`.
    """

    status: Literal["optimal", "infeasible", "unbounded"]
    """`optimal`, `infeasible` (sin solución factible) o `unbounded` (Z no acotada)."""
    multiple_optima: bool
    """True si hay más de una solución óptima."""
    degenerate: bool
    """True si la solución óptima es degenerada (una variable básica vale 0)."""
    standard_form: StandardForm
    """Forma estándar con holguras, excesos y artificiales; la misma en los dos métodos."""
    solution: Solution | None
    """Solución óptima; null si el problema es infactible o no acotado."""
    alternate_solution: Solution | None
    """Otra solución óptima (otro vértice), si existe; null si no."""
    optimal_ray: list[Rational] | None
    """Dirección en la que los óptimos siguen sin límite, cuando no hay otro vértice óptimo; null si no aplica."""
    sensitivity: Sensitivity | None
    """Análisis de sensibilidad; null si no hay solución óptima."""
    graphical: Graphical
    """Método gráfico; con un número de variables distinto de 2 solo trae `applicable: false`."""
    big_m: BigMResult | None
    """Recorrido por la Gran M; null si no se pudo resolver por este método."""
    revised: RevisedResult | None
    """Recorrido por el simplex revisado; null si no se pudo resolver por este método."""
    comparison: MethodComparison | None
    """Comparación de los dos métodos; null si alguno de los dos falló."""

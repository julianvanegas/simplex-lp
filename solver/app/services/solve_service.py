"""Caso de uso «resolver un problema»: el único punto de entrada al cálculo.

Resuelve el problema por la Gran M y por el simplex revisado, cada uno por separado: si un
método falla, el error se registra, ese método llega en `null` y el resultado sale del otro.
Solo si fallan los dos se lanza `SolveFailed`.

- `domain.simplex`: recorrido de cada método, casos especiales y solución.
- `domain.revised`: lo que el simplex revisado calcula con B⁻¹ en cada base.
- `domain.comparison`: comparación de los dos métodos, cuando los dos resuelven.
- `domain.sensitivity`: a partir del recorrido que da el resultado.
- `domain.graphical`: método gráfico, solo con dos variables.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeVar

from ..domain.comparison import compare_methods
from ..domain.graphical import build_graphical
from ..domain.sensitivity import build_sensitivity
from ..domain.simplex import SimplexResult, solve_big_m, solve_revised
from ..mappers.comparison import comparison_model
from ..mappers.methods import big_m_model, revised_model
from ..mappers.problem import to_linear_program
from ..mappers.response import solve_response
from ..schemas import BigMResult, Problem, RevisedResult, SolveResponse

logger = logging.getLogger(__name__)

Model = TypeVar("Model", BigMResult, RevisedResult)


class SolveFailed(Exception):
    """Ninguno de los dos métodos pudo resolver el problema."""


@dataclass(frozen=True)
class _Solved(Generic[Model]):
    """Un método que resolvió el problema: su resultado en el dominio y en el contrato."""

    result: SimplexResult
    model: Model


def solve(problem: Problem) -> SolveResponse:
    """Resuelve por la Gran M y por el simplex revisado, por separado.

    El estado, la solución y la sensibilidad salen de la Gran M o, si falló, del simplex revisado.
    El método que falla llega en None, igual que la comparación. Si fallan los dos, lanza `SolveFailed`.
    """
    program = to_linear_program(problem)
    big_m = _attempt("la Gran M", lambda: solve_big_m(program), big_m_model)
    revised = _attempt("el simplex revisado", lambda: solve_revised(program), revised_model)
    primary = big_m or revised
    if primary is None:
        raise SolveFailed
    return solve_response(
        primary.result,
        sensitivity=build_sensitivity(program, primary.result.run),
        graphical=build_graphical(program),
        big_m=big_m.model if big_m else None,
        revised=revised.model if revised else None,
        comparison=comparison_model(compare_methods(big_m.result, revised.result)) if big_m and revised else None,
    )


def _attempt(
    method: str, run: Callable[[], SimplexResult], to_model: Callable[[SimplexResult], Model]
) -> _Solved[Model] | None:
    """El método falla también si su recorrido no se puede pasar al contrato."""
    try:
        result = run()
        return _Solved(result, to_model(result))
    except Exception:  # noqa: BLE001
        logger.exception("No se pudo resolver el problema por %s.", method)
        return None

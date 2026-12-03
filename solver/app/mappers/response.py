"""Arma la respuesta completa de `POST /api/solve` a partir de los resultados del dominio."""

from __future__ import annotations

from ..domain.graphical import GraphicalSolution
from ..domain.sensitivity import SensitivityReport
from ..domain.simplex import SimplexResult
from ..schemas import BigMResult, MethodComparison, RevisedResult, SolveResponse
from .graphical import graphical_model
from .sensitivity import sensitivity_model
from .solution import solution_model
from .standard_form import standard_form_model
from .values import to_text


def solve_response(
    result: SimplexResult,
    *,
    sensitivity: SensitivityReport | None,
    graphical: GraphicalSolution | None,
    big_m: BigMResult | None,
    revised: RevisedResult | None,
    comparison: MethodComparison | None,
) -> SolveResponse:
    """`result` es el método que da el resultado: la Gran M o, si falló, el simplex revisado."""
    run = result.run
    return SolveResponse(
        status=run.status,
        multiple_optima=run.multiple_optima,
        degenerate=run.degenerate,
        standard_form=standard_form_model(run.form),
        solution=solution_model(result.solution),
        alternate_solution=solution_model(result.alternate_solution),
        optimal_ray=None if run.optimal_ray is None else [to_text(value) for value in run.optimal_ray],
        sensitivity=sensitivity_model(sensitivity),
        graphical=graphical_model(graphical),
        big_m=big_m,
        revised=revised,
        comparison=comparison,
    )

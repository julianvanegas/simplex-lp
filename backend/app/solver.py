"""Punto único de entrada al cálculo.

`solve` recibe el problema ya validado y arma la respuesta completa del
contrato. Cada parte la aporta un módulo:

- `simplex.py`: `solve_big_m(problem)` da la forma estándar, las iteraciones, los
  casos especiales y la solución, junto con el estado final exacto (`result.run`).
- `graphical.py`: método gráfico a partir del problema.
- `sensitivity.py` (HU-08): calcula el análisis a partir de `result.run`.
- `comparison.py` (HU-17): simplex revisado (`revised_simplex.py`, HU-11) frente a la Gran M.
"""

import logging

from .comparison import build_comparison
from .graphical import build_graphical
from .models import Problem, SolveResponse
from .rational import to_text
from .sensitivity import build_sensitivity
from .simplex import solve_big_m


def solve(problem: Problem) -> SolveResponse:
    result = solve_big_m(problem)
    run = result.run
    return SolveResponse(
        status=run.status,
        multiple_optima=run.multiple_optima,
        degenerate=run.degenerate,
        degenerate_iterations=run.degenerate_iterations,
        cycle_detected_at=run.cycle_detected_at,
        standard_form=run.form.to_model(),
        iterations=run.iterations,
        solution=result.solution,
        alternate_solution=result.alternate_solution,
        optimal_ray=None if run.optimal_ray is None else [to_text(value) for value in run.optimal_ray],
        sensitivity=build_sensitivity(problem, run),
        graphical=build_graphical(problem),
        revised=_comparison(problem, result),
    )


def _comparison(problem: Problem, result):
    """La comparación es una bonificación: si falla, la respuesta obligatoria sale igual."""
    try:
        return build_comparison(problem, result)
    except Exception:  # noqa: BLE001
        logging.getLogger(__name__).exception("No se pudo calcular el simplex revisado.")
        return None

"""Comparación entre la Gran M y el simplex revisado (HU-17).

El cálculo lo hace `revised_simplex.py` (HU-11). Este módulo no resuelve nada:
toma cada base que visitó el simplex revisado, pide su B⁻¹ a ese mismo módulo y
arma lo que muestra la interfaz (B⁻¹, x_B, c_B, costos reducidos, d = B⁻¹ a_j y
razones), además de comparar el resultado con el de la Gran M.
"""

from __future__ import annotations

from .models import (
    MethodComparison,
    PivotDecision,
    Problem,
    ReducedCost,
    RevisedIteration,
    Solution,
    UnboundedDecision,
)
from .rational import BigM, to_text
from .revised_simplex import _tableau_from_basis, solve_revised
from .simplex import BigMResult


def _same_solution(first: Solution | None, second: Solution | None) -> bool:
    if first is None or second is None:
        return first is None and second is None
    return first.z == second.z and first.variables == second.variables


def build_comparison(problem: Problem, big_m: BigMResult) -> MethodComparison:
    revised = solve_revised(problem)
    run = revised.run
    form = run.form
    names = [variable.name for variable in form.variables]
    column_of = {name: column for column, name in enumerate(names)}

    iterations: list[RevisedIteration] = []
    for iteration in run.iterations:
        basis = [column_of[name] for name in iteration.basis]
        tableau, inverse = _tableau_from_basis(form, basis)
        basic_costs = [form.costs[column] for column in basis]

        decision = iteration.decision
        entering = (
            decision.entering_column if isinstance(decision, (PivotDecision, UnboundedDecision)) else None
        )
        # d = B⁻¹ a_j: la columna de la variable que entra, vista desde la base actual.
        direction = None if entering is None else [to_text(row[entering]) for row in tableau.rows]
        ratios = [row.ratio for row in iteration.tableau.rows] if entering is not None else None

        iterations.append(
            RevisedIteration(
                index=iteration.index,
                phase=iteration.phase,
                basis=iteration.basis,
                basic_costs=[cost.to_model() for cost in basic_costs],
                inverse=[[to_text(value) for value in row] for row in inverse],
                values=[to_text(value) for value in tableau.rhs],
                objective=sum((cost * value for cost, value in zip(basic_costs, tableau.rhs)), BigM()).to_model(),
                reduced_costs=[
                    ReducedCost(var=names[column], cost=cost.to_model())
                    for column, cost in enumerate(tableau.row0)
                    if column not in basis
                ],
                entering_column=direction,
                ratios=ratios,
                decision=decision,
            )
        )

    big_m_bases = [iteration.basis for iteration in big_m.run.iterations]
    revised_bases = [iteration.basis for iteration in run.iterations]
    return MethodComparison(
        status=run.status,
        iterations=iterations,
        solution=revised.solution,
        same_status=run.status == big_m.run.status,
        same_solution=_same_solution(revised.solution, big_m.solution),
        same_bases=revised_bases == big_m_bases,
    )


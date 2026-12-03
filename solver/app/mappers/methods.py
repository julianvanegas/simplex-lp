"""Recorrido de cada método del dominio → `bigM` y `revised` del contrato."""

from __future__ import annotations

from ..domain.revised import RevisedStep, revised_steps
from ..domain.simplex import SimplexResult
from ..schemas import BigMResult, ReducedCost, RevisedIteration, RevisedResult
from .iterations import decision_model, iteration_model, ratios_text
from .solution import solution_model
from .values import big_m_value, to_text


def big_m_model(result: SimplexResult) -> BigMResult:
    run = result.run
    return BigMResult(
        status=run.status,
        solution=solution_model(result.solution),
        degenerate_iterations=run.degenerate_iterations,
        cycle_detected_at=run.cycle_detected_at,
        iterations=[iteration_model(record, run.form) for record in run.iterations],
    )


def revised_model(result: SimplexResult) -> RevisedResult:
    run = result.run
    return RevisedResult(
        status=run.status,
        solution=solution_model(result.solution),
        degenerate_iterations=run.degenerate_iterations,
        cycle_detected_at=run.cycle_detected_at,
        iterations=[_revised_iteration(step, run.form.names) for step in revised_steps(result)],
    )


def _revised_iteration(step: RevisedStep, names: list[str]) -> RevisedIteration:
    record = step.record
    return RevisedIteration(
        index=record.index,
        phase=record.phase,
        basis=[names[column] for column in record.tableau.basis],
        basic_costs=[big_m_value(cost) for cost in step.basic_costs],
        inverse=[[to_text(value) for value in row] for row in step.inverse],
        values=[to_text(value) for value in step.values],
        objective=big_m_value(step.objective),
        reduced_costs=[ReducedCost(var=names[column], cost=big_m_value(cost)) for column, cost in step.reduced_costs],
        entering_column=None if step.direction is None else [to_text(value) for value in step.direction],
        ratios=None if step.direction is None else ratios_text(record.ratios, len(record.tableau.rows)),
        decision=decision_model(record.step, record.tableau, names),
    )

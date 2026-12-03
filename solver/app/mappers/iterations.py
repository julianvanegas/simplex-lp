"""Iteraciones del dominio → `iterations` del contrato (tablero, operaciones y decisión)."""

from __future__ import annotations

from fractions import Fraction

from ..domain import tableau as domain
from ..domain.simplex import InfeasibleStep, IterationRecord, OptimalStep, PivotStep, Step, UnboundedStep
from ..domain.standard_form import AugmentedForm
from ..schemas import (
    Decision,
    EliminateOperation,
    InfeasibleDecision,
    Iteration,
    OptimalDecision,
    PivotDecision,
    RowOperation,
    ScaleOperation,
    Tableau,
    TableauObjectiveRow,
    TableauRow,
    UnboundedDecision,
)
from .values import big_m_value, optional_text, to_text


def iteration_model(record: IterationRecord, form: AugmentedForm) -> Iteration:
    names = form.names
    return Iteration(
        index=record.index,
        phase=record.phase,
        tableau=tableau_model(record.tableau, names, record.ratios, form.min_to_max),
        operations=None if record.operations is None else [operation_model(op) for op in record.operations],
        basis=[names[column] for column in record.tableau.basis],
        decision=decision_model(record.step, record.tableau, names),
    )


def decision_model(step: Step, tableau: domain.Tableau, names: list[str]) -> Decision:
    if isinstance(step, PivotStep):
        return _pivot_decision(step, tableau, names)
    if isinstance(step, OptimalStep):
        decision = OptimalDecision(type="alternate-optimal" if step.alternate else "optimal")
        if step.ray_entering is not None:
            # Se asigna aparte: si no hay rayo, el campo opcional se omite del JSON.
            decision.alternate_entering = names[step.ray_entering]
        return decision
    if isinstance(step, InfeasibleStep):
        return InfeasibleDecision(type="infeasible", artificials=[names[j] for j in step.artificials])
    if isinstance(step, UnboundedStep):
        column = step.entering.column
        return UnboundedDecision(
            type="unbounded",
            entering=names[column],
            entering_column=column,
            entering_cost=big_m_value(tableau.row0[column]),
            entering_tie=[names[j] for j in step.entering.tied],
        )
    raise TypeError(f"Decisión desconocida: {type(step).__name__}.")


def _pivot_decision(step: PivotStep, tableau: domain.Tableau, names: list[str]) -> PivotDecision:
    row, column = step.leaving.row, step.entering.column
    decision = PivotDecision(
        type=step.kind,
        rule=step.rule,
        entering=names[column],
        entering_column=column,
        entering_cost=big_m_value(tableau.row0[column]),
        leaving=names[tableau.basis[row]],
        pivot_row=row + 1,
        pivot_value=to_text(tableau.rows[row][column]),
        min_ratio=to_text(step.leaving.ratios[row]),
        entering_tie=[names[j] for j in step.entering.tied],
        leaving_tie=[names[j] for j in step.leaving.tied],
    )
    if step.first_optimal:
        decision.first_optimal = True
    return decision


def operation_model(operation: domain.RowOperation) -> RowOperation:
    if isinstance(operation, domain.ScaleOperation):
        return ScaleOperation(
            kind="scale", target=operation.target, source=operation.source, factor=to_text(operation.factor)
        )
    return EliminateOperation(
        kind="eliminate", target=operation.target, source=operation.source, factor=big_m_value(operation.factor)
    )


def ratios_text(ratios: list[Fraction | None] | None, size: int) -> list[str | None]:
    return [optional_text(ratio) for ratio in (ratios or [None] * size)]


def tableau_model(
    tableau: domain.Tableau, names: list[str], ratios: list[Fraction | None] | None, min_to_max: bool
) -> Tableau:
    return Tableau(
        objective_row=TableauObjectiveRow(
            # En Min el renglón 0 es −Z + c·x = 0.
            z_coefficient=-1 if min_to_max else 1,
            coefficients=[big_m_value(value) for value in tableau.row0],
            rhs=big_m_value(tableau.row0_rhs),
        ),
        rows=[
            TableauRow(
                equation=i,
                basic=names[column],
                coefficients=[to_text(value) for value in row],
                rhs=to_text(rhs),
                ratio=ratio,
            )
            for i, (row, rhs, column, ratio) in enumerate(
                zip(tableau.rows, tableau.rhs, tableau.basis, ratios_text(ratios, len(tableau.rows))), start=1
            )
        ],
    )

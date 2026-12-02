"""Método Simplex revisado con inversión exacta de la base en cada iteración."""

from __future__ import annotations

from fractions import Fraction
from typing import Literal

from .models import (
    InfeasibleDecision,
    Iteration,
    OptimalDecision,
    PivotDecision,
    Problem,
    Tableau as TableauModel,
    UnboundedDecision,
)
from .rational import BigM, to_text
from .simplex import (
    Alternate,
    BigMResult,
    Entering,
    Leaving,
    Rule,
    SimplexRun,
    Tableau,
    _pivot_decision,
    _tableau_model,
    build_solution,
    choose_entering,
    find_alternate,
    positive_artificials,
)
from .standard_form import AugmentedForm, build_standard_form

Phase = Literal["main", "alternate"]
Status = Literal["optimal", "infeasible", "unbounded"]


def _inverse(matrix: list[list[Fraction]]) -> list[list[Fraction]]:
    """Invierte una matriz cuadrada con Gauss-Jordan y aritmética racional."""
    size = len(matrix)
    if any(len(row) != size for row in matrix):
        raise ValueError("La matriz de la base debe ser cuadrada.")

    augmented = [
        list(row) + [Fraction(int(row_index == column)) for column in range(size)]
        for row_index, row in enumerate(matrix)
    ]
    for column in range(size):
        pivot_row = next(
            (row for row in range(column, size) if augmented[row][column] != 0),
            None,
        )
        if pivot_row is None:
            raise ValueError("La base seleccionada es singular.")
        augmented[column], augmented[pivot_row] = augmented[pivot_row], augmented[column]

        pivot = augmented[column][column]
        augmented[column] = [value / pivot for value in augmented[column]]
        for row in range(size):
            if row == column:
                continue
            factor = augmented[row][column]
            if factor != 0:
                augmented[row] = [
                    value - factor * pivot_value
                    for value, pivot_value in zip(augmented[row], augmented[column])
                ]

    return [row[size:] for row in augmented]


def _tableau_from_basis(form: AugmentedForm, basis: list[int]) -> tuple[Tableau, list[list[Fraction]]]:
    """Reconstruye B⁻¹, B⁻¹A, B⁻¹b y los costos reducidos."""
    base = [
        [form.matrix[row][column] for column in basis]
        for row in range(len(form.matrix))
    ]
    inverse = _inverse(base)
    rows = [
        [
            sum(
                (inverse[row][i] * form.matrix[i][column] for i in range(len(form.matrix))),
                Fraction(0),
            )
            for column in range(len(form.variables))
        ]
        for row in range(len(form.matrix))
    ]
    rhs = [
        sum(
            (inverse[row][i] * form.rhs[i] for i in range(len(form.matrix))),
            Fraction(0),
        )
        for row in range(len(form.matrix))
    ]

    basic_costs = [form.costs[column] for column in basis]
    row0 = [
        sum(
            (basic_costs[row] * rows[row][column] for row in range(len(basis))),
            BigM(),
        )
        - form.costs[column]
        for column in range(len(form.variables))
    ]
    row0_rhs = sum(
        (basic_costs[row] * rhs[row] for row in range(len(basis))),
        BigM(),
    )
    return Tableau(row0, row0_rhs, rows, rhs, list(basis)), inverse


def _choose_leaving(
    direction: list[Fraction],
    rhs: list[Fraction],
    basis: list[int],
) -> Leaving:
    """Aplica la razón mínima directamente al vector d = B⁻¹A_entra."""
    ratios = [
        value / coefficient if coefficient > 0 else None
        for coefficient, value in zip(direction, rhs)
    ]
    valid = [ratio for ratio in ratios if ratio is not None]
    if not valid:
        return Leaving(row=None, ratios=ratios, tied=[])

    minimum = min(valid)
    candidates = sorted(
        (row for row, ratio in enumerate(ratios) if ratio == minimum),
        key=lambda row: basis[row],
    )
    tied = [basis[row] for row in candidates] if len(candidates) > 1 else []
    return Leaving(row=candidates[0], ratios=ratios, tied=tied)


def _record(
    iterations: list[Iteration],
    tableau: Tableau,
    form: AugmentedForm,
    decision: PivotDecision | InfeasibleDecision | OptimalDecision | UnboundedDecision,
    ratios: list[Fraction | None] | None = None,
    phase: Phase = "main",
) -> None:
    names = [variable.name for variable in form.variables]
    iterations.append(
        Iteration(
            index=len(iterations),
            phase=phase,
            tableau=_tableau_model(tableau, names, ratios, form.min_to_max),
            operations=None,
            basis=[names[column] for column in tableau.basis],
            decision=decision,
        )
    )


def _alternate_decision(
    tableau: Tableau,
    names: list[str],
    entering: Entering,
    leaving: Leaving,
    first_optimal: bool,
    rule: Rule,
) -> PivotDecision:
    decision = _pivot_decision(
        "alternate-pivot",
        rule,
        tableau,
        names,
        entering,
        leaving,
    )
    if first_optimal:
        decision.first_optimal = True
    return decision


def run_revised_simplex(form: AugmentedForm) -> SimplexRun:
    """Resuelve una forma estándar recalculando B⁻¹ para cada base visitada."""
    basis = list(form.basis)
    iterations: list[Iteration] = []
    degenerate_iterations: list[int] = []
    seen: set[frozenset[int]] = set()
    cycle_detected_at: int | None = None

    while True:
        tableau, inverse = _tableau_from_basis(form, basis)
        if Fraction(0) in tableau.rhs:
            degenerate_iterations.append(len(iterations))

        basis_key = frozenset(basis)
        if cycle_detected_at is None and basis_key in seen:
            cycle_detected_at = len(iterations)
        seen.add(basis_key)
        rule: Rule = "bland" if cycle_detected_at is not None else "dantzig"

        artificials = positive_artificials(tableau, form.variables)
        if artificials and all(cost.m >= 0 for cost in tableau.row0):
            _record(
                iterations,
                tableau,
                form,
                InfeasibleDecision(
                    type="infeasible",
                    artificials=[form.variables[column].name for column in artificials],
                ),
            )
            return _finish(
                form,
                "infeasible",
                tableau,
                iterations,
                degenerate_iterations,
                cycle_detected_at,
            )

        entering = choose_entering(tableau, rule)
        if entering is None:
            break

        direction = [
            sum(
                (inverse[row][i] * form.matrix[i][entering.column] for i in range(len(form.matrix))),
                Fraction(0),
            )
            for row in range(len(form.matrix))
        ]
        leaving = _choose_leaving(direction, tableau.rhs, basis)
        if leaving.row is None:
            decision = UnboundedDecision(
                type="unbounded",
                entering=form.variables[entering.column].name,
                entering_column=entering.column,
                entering_cost=tableau.row0[entering.column].to_model(),
                entering_tie=[form.variables[column].name for column in entering.tied],
            )
            _record(iterations, tableau, form, decision, leaving.ratios)
            return _finish(
                form,
                "unbounded",
                tableau,
                iterations,
                degenerate_iterations,
                cycle_detected_at,
            )

        _record(
            iterations,
            tableau,
            form,
            _pivot_decision("pivot", rule, tableau, [variable.name for variable in form.variables], entering, leaving),
            leaving.ratios,
        )
        basis[leaving.row] = entering.column

    final = tableau
    alternate: Alternate | None = find_alternate(final, form.variables)
    if alternate is None:
        _record(iterations, final, form, OptimalDecision(type="optimal"))
    elif alternate.tableau is None:
        decision = OptimalDecision(type="optimal")
        if alternate.ray_entering is not None:
            decision.alternate_entering = form.variables[alternate.ray_entering].name
        _record(iterations, final, form, decision)
    else:
        names = [variable.name for variable in form.variables]
        for step, move in enumerate(alternate.pivots):
            rule = "dantzig" if cycle_detected_at is None else "bland"
            decision = _alternate_decision(
                move.tableau,
                names,
                move.entering,
                move.leaving,
                first_optimal=step == 0,
                rule=rule if step == 0 else "bland",
            )
            _record(
                iterations,
                move.tableau,
                form,
                decision,
                move.leaving.ratios,
                phase="main" if step == 0 else "alternate",
            )
        _record(
            iterations,
            alternate.tableau,
            form,
            OptimalDecision(type="alternate-optimal"),
            phase="alternate",
        )

    return _finish(
        form,
        "optimal",
        final,
        iterations,
        degenerate_iterations,
        cycle_detected_at,
        alternate,
    )


def _finish(
    form: AugmentedForm,
    status: Status,
    final: Tableau,
    iterations: list[Iteration],
    degenerate_iterations: list[int],
    cycle_detected_at: int | None,
    alternate: Alternate | None = None,
) -> SimplexRun:
    return SimplexRun(
        form=form,
        status=status,
        iterations=iterations,
        final=final,
        degenerate=status == "optimal" and Fraction(0) in final.rhs,
        degenerate_iterations=degenerate_iterations,
        cycle_detected_at=cycle_detected_at,
        alternate=alternate.tableau if alternate else None,
        optimal_ray=alternate.ray if alternate else None,
    )


def solve_revised(problem: Problem) -> BigMResult:
    """Construye la forma estándar y devuelve resultado compatible con Gran M."""
    form = build_standard_form(problem)
    run = run_revised_simplex(form)
    return BigMResult(
        run=run,
        solution=build_solution(problem, form, run.final) if run.status == "optimal" else None,
        alternate_solution=(
            build_solution(problem, form, run.alternate) if run.alternate is not None else None
        ),
    )

"""Lo que el simplex revisado calcula en cada base a partir de B⁻¹.

No resuelve nada: toma cada base que visitó el recorrido y obtiene x_B, c_B, los costos
reducidos y d = B⁻¹ a_j sin el tablero completo.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .rational import BigM
from .simplex import IterationRecord, PivotStep, SimplexResult, UnboundedStep
from .tableau import tableau_from_basis


@dataclass(frozen=True)
class RevisedStep:
    """Una base del simplex revisado y lo que se calcula con su inversa."""

    record: IterationRecord
    inverse: list[list[Fraction]]
    basic_costs: list[BigM]
    values: list[Fraction]
    """x_B = B⁻¹ b."""
    objective: BigM
    """c_B · x_B."""
    reduced_costs: list[tuple[int, BigM]]
    """(columna, z_j − c_j) de cada no básica."""
    direction: list[Fraction] | None
    """d = B⁻¹ a_j de la variable que entra; None si no entra ninguna."""


def revised_steps(revised: SimplexResult) -> list[RevisedStep]:
    """Cada iteración del simplex revisado con B⁻¹, x_B, costos reducidos y el resto de su paso."""
    return [_revised_step(revised, record) for record in revised.run.iterations]


def _revised_step(revised: SimplexResult, record: IterationRecord) -> RevisedStep:
    form = revised.run.form
    basis = record.tableau.basis
    tableau, inverse = tableau_from_basis(form, basis)
    basic_costs = [form.costs[column] for column in basis]
    entering = record.step.entering.column if isinstance(record.step, (PivotStep, UnboundedStep)) else None
    return RevisedStep(
        record=record,
        inverse=inverse,
        basic_costs=basic_costs,
        values=tableau.rhs,
        objective=sum((cost * value for cost, value in zip(basic_costs, tableau.rhs)), BigM()),
        reduced_costs=[(column, cost) for column, cost in enumerate(tableau.row0) if column not in basis],
        direction=None if entering is None else tableau.column(entering),
    )

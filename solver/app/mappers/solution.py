"""Solución del dominio → `solution` del contrato."""

from __future__ import annotations

from ..domain.solution import SolutionValues
from ..schemas import ConstraintResult, Solution, VariableValue
from .values import to_text


def solution_model(solution: SolutionValues | None) -> Solution | None:
    if solution is None:
        return None
    return Solution(
        variables=[VariableValue(name=f"x{j}", value=to_text(value)) for j, value in enumerate(solution.values, 1)],
        z=to_text(solution.z),
        constraints=[
            ConstraintResult(
                index=check.index,
                lhs=to_text(check.lhs),
                relation=check.relation,
                rhs=to_text(check.rhs),
                kind=check.kind,
                amount=to_text(check.amount),
            )
            for check in solution.constraints
        ],
    )

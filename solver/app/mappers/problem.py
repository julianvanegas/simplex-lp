"""Del problema del contrato (floats de JSON) al problema del dominio (fracciones)."""

from __future__ import annotations

from ..domain.problem import LinearConstraint, LinearProgram
from ..domain.rational import to_fraction
from ..schemas import Problem


def to_linear_program(problem: Problem) -> LinearProgram:
    """Convierte cada número una sola vez, al entrar al dominio."""
    return LinearProgram(
        sense=problem.sense,
        objective=[to_fraction(value) for value in problem.objective],
        constraints=[
            LinearConstraint(
                coefficients=[to_fraction(value) for value in constraint.coefficients],
                relation=constraint.relation,
                rhs=to_fraction(constraint.rhs),
            )
            for constraint in problem.constraints
        ],
    )

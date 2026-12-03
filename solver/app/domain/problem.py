"""Problema de programación lineal en números exactos, independiente del contrato HTTP."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

Sense = Literal["max", "min"]
Relation = Literal["<=", ">=", "="]


@dataclass(frozen=True)
class LinearConstraint:
    coefficients: list[Fraction]
    relation: Relation
    rhs: Fraction

    def evaluate(self, values: list[Fraction]) -> Fraction:
        """Lado izquierdo de la restricción en el punto `values`."""
        return dot(self.coefficients, values)


@dataclass(frozen=True)
class LinearProgram:
    """Max o Min c·x sujeto a las restricciones y a x ≥ 0."""

    sense: Sense
    objective: list[Fraction]
    constraints: list[LinearConstraint]

    @property
    def variable_count(self) -> int:
        return len(self.objective)

    def evaluate(self, values: list[Fraction]) -> Fraction:
        """Valor de Z en el punto `values`."""
        return dot(self.objective, values)


def dot(coefficients: list[Fraction], values: list[Fraction]) -> Fraction:
    return sum((a * x for a, x in zip(coefficients, values)), Fraction(0))

"""Solución leída de un tablero óptimo y evaluada en el problema original."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from .problem import LinearProgram, Relation
from .tableau import Tableau

SlackKind = Literal["slack", "excess", "equality"]

SLACK_KIND: dict[Relation, SlackKind] = {"<=": "slack", ">=": "excess", "=": "equality"}


@dataclass(frozen=True)
class ConstraintCheck:
    index: int
    """Número de la restricción, desde 1."""
    lhs: Fraction
    relation: Relation
    rhs: Fraction
    kind: SlackKind
    amount: Fraction
    """Holgura o exceso; 0 en las igualdades."""


@dataclass(frozen=True)
class SolutionValues:
    values: list[Fraction]
    """Valor de x1, x2, …"""
    z: Fraction
    constraints: list[ConstraintCheck]


def read_solution(problem: LinearProgram, tableau: Tableau) -> SolutionValues:
    """Lee la solución del tablero y la evalúa en el problema original.

    Z y los lados izquierdos se calculan con los datos que escribió el usuario, no
    con la forma estándar. Así Z queda con su signo aunque sea Min, y la holgura o
    el exceso corresponden a la relación original aunque el lado derecho fuera negativo.
    """
    basic_values = tableau.basic_values()
    # Las variables de decisión son las primeras columnas; las no básicas valen 0.
    values = [basic_values.get(j, Fraction(0)) for j in range(problem.variable_count)]
    return SolutionValues(
        values=values,
        z=problem.evaluate(values),
        constraints=[
            _check(index, constraint.evaluate(values), constraint.relation, constraint.rhs)
            for index, constraint in enumerate(problem.constraints, start=1)
        ],
    )


def _check(index: int, lhs: Fraction, relation: Relation, rhs: Fraction) -> ConstraintCheck:
    amount = lhs - rhs if relation == ">=" else rhs - lhs
    return ConstraintCheck(index, lhs, relation, rhs, SLACK_KIND[relation], amount)

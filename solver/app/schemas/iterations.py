"""Iteraciones del tablero: decisiones y operaciones de fila."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import Field

from .base import BigMValue, ContractModel, Rational


class TableauRow(ContractModel):
    """Una ecuación del tablero."""

    equation: int
    """Número de la ecuación, desde 1."""
    basic: str
    """Variable básica de la ecuación."""
    coefficients: list[Rational]
    """Un coeficiente por variable, en el orden de `standardForm.variables`."""
    rhs: Rational
    """Lado derecho: el valor de la variable básica."""
    ratio: Rational | None
    """Razón de la prueba de la razón mínima; null si no aplica (coeficiente ≤ 0 o no hay pivote)."""


class TableauObjectiveRow(ContractModel):
    """Renglón 0 del tablero."""

    z_coefficient: Literal[1, -1]
    """Coeficiente de Z: 1, o −1 cuando se minimiza (se maximiza −Z)."""
    coefficients: list[BigMValue]
    """Costos reducidos, uno por variable."""
    rhs: BigMValue
    """Valor actual de la función que se maximiza."""


class Tableau(ContractModel):
    """Tablero completo de una iteración."""

    objective_row: TableauObjectiveRow
    """Renglón 0."""
    rows: list[TableauRow]
    """Ecuaciones 1 a m."""


class PivotDecision(ContractModel):
    """Se pivotea: una variable entra a la base y otra sale."""

    type: Literal["pivot", "alternate-pivot"]
    """`pivot`, o `alternate-pivot` cuando ya se llegó al óptimo y se busca otro óptimo."""
    rule: Literal["dantzig", "bland"]
    """Regla para elegir la variable que entra: `dantzig` (costo más negativo) o `bland` (menor subíndice, tras un ciclo)."""
    entering: str
    """Variable que entra."""
    entering_column: int
    """Columna de la variable que entra, desde 0, en el orden de `standardForm.variables`."""
    entering_cost: BigMValue
    """Costo reducido de la variable que entra."""
    leaving: str
    """Variable que sale."""
    pivot_row: int
    """Ecuación del pivote, desde 1."""
    pivot_value: Rational
    """Elemento pivote."""
    min_ratio: Rational
    """Razón mínima."""
    entering_tie: list[str]
    """Variables empatadas para entrar; vacío si no hubo empate."""
    leaving_tie: list[str]
    """Variables empatadas en la razón mínima; vacío si no hubo empate."""
    first_optimal: bool | None = None
    """Solo en el primer `alternate-pivot`: el tablero de esta iteración ya es óptimo."""


class OptimalDecision(ContractModel):
    """El tablero es óptimo."""

    type: Literal["optimal", "alternate-optimal"]
    """`optimal`, o `alternate-optimal` para el tablero de la otra solución óptima."""
    alternate_entering: str | None = None
    """Variable que puede crecer sin cambiar Z: los óptimos siguen a lo largo de un rayo. Se omite si no aplica."""


class InfeasibleDecision(ContractModel):
    """El tablero es óptimo pero quedan artificiales positivas: no hay solución factible."""

    type: Literal["infeasible"]
    artificials: list[str]
    """Artificiales que siguen en la base con valor positivo."""


class UnboundedDecision(ContractModel):
    """Una variable puede entrar pero ninguna restricción la limita: Z no está acotada."""

    type: Literal["unbounded"]
    entering: str
    """Variable que entraría."""
    entering_column: int
    """Su columna, desde 0."""
    entering_cost: BigMValue
    """Su costo reducido."""
    entering_tie: list[str]
    """Variables empatadas para entrar; vacío si no hubo empate."""


Decision = Annotated[
    Union[PivotDecision, OptimalDecision, InfeasibleDecision, UnboundedDecision],
    Field(discriminator="type"),
]


class ScaleOperation(ContractModel):
    """Operación de fila: (target) ← factor × (source)."""

    kind: Literal["scale"]
    target: int
    """Fila que cambia; 0 es el renglón 0."""
    source: int
    """Fila de origen."""
    factor: Rational
    """Factor que multiplica la fila."""


class EliminateOperation(ContractModel):
    """Operación de fila: (target) ← (target) + factor × (source)."""

    kind: Literal["eliminate"]
    target: int
    """Fila que cambia; 0 es el renglón 0."""
    source: int
    """Fila del pivote."""
    factor: BigMValue
    """Factor; puede llevar M cuando la fila es el renglón 0."""


RowOperation = Annotated[Union[ScaleOperation, EliminateOperation], Field(discriminator="kind")]


class Iteration(ContractModel):
    """Una iteración de la Gran M: tablero, operaciones que lo produjeron y decisión tomada."""

    index: int
    """Número de la iteración; 0 es el tablero inicial."""
    phase: Literal["main", "alternate"]
    """`main`, o `alternate` en los pivotes hacia otra solución óptima."""
    tableau: Tableau
    """Tablero de esta iteración."""
    operations: list[RowOperation] | None
    """Operaciones de fila que llevaron del tablero anterior a este; null en el tablero inicial."""
    basis: list[str]
    """Variables básicas, en el orden de las ecuaciones."""
    decision: Decision
    """Qué se hace con este tablero: pivotear, terminar con un óptimo, o detenerse por infactible o no acotado."""

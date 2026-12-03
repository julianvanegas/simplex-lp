"""Método gráfico (solo para dos variables)."""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import Field

from .base import ContractModel, Rational


class GraphVertex(ContractModel):
    """Vértice de la región factible."""

    label: str
    """Etiqueta: A, B, C…"""
    x1: Rational
    x2: Rational
    z: Rational
    """Valor de Z en el vértice."""
    optimal: bool
    """True si el vértice es óptimo."""
    lines: list[str]
    """Rectas que pasan por el vértice: `R1`, `R2`…, `x1=0`, `x2=0`."""


class InfeasibleCorner(ContractModel):
    """Cruce de dos rectas frontera que queda fuera de la región factible."""

    x1: Rational
    x2: Rational
    z: Rational
    """Valor de Z en el punto."""
    lines: list[str]
    """Rectas que se cruzan en el punto."""


class ObjectiveLine(ContractModel):
    """Recta de la función objetivo en el óptimo: a·x1 + b·x2 = z."""

    a: Rational
    """Coeficiente de x1."""
    b: Rational
    """Coeficiente de x2."""
    z: Rational
    """Valor óptimo de Z."""


class GraphPoint(ContractModel):
    """Punto del plano."""

    x1: Rational
    x2: Rational


class GraphViewBounds(ContractModel):
    """Hasta dónde dibujar los ejes; incluye todos los puntos de interés con un margen."""

    x_max: Rational
    """Límite del eje x1."""
    y_max: Rational
    """Límite del eje x2."""


class GraphNotApplicable(ContractModel):
    """El método gráfico no aplica: el problema no tiene dos variables."""

    applicable: Literal[False]


class GraphApplicable(ContractModel):
    """Método gráfico de un problema con dos variables."""

    applicable: Literal[True]
    region_empty: bool
    """True si ningún punto cumple todas las restricciones."""
    region_bounded: bool
    """True si la región factible es acotada."""
    vertices: list[GraphVertex]
    """Vértices de la región factible."""
    infeasible_corners: list[InfeasibleCorner]
    """Cruces de rectas que quedan fuera de la región."""
    objective_line: ObjectiveLine | None
    """Recta de Z en el óptimo; null si no hay óptimo."""
    status: Literal["optimal", "infeasible", "unbounded"] = "optimal"
    """Resultado según el gráfico."""
    multiple_optima: bool = False
    """True si hay más de un vértice óptimo, o si Z se mantiene óptima a lo largo de un rayo de la región."""
    view_bounds: GraphViewBounds | None = None
    """Límites de los ejes para dibujar."""
    region_polygon: list[GraphPoint] = Field(default_factory=list)
    """Vértices de la región factible en orden, recortada a `viewBounds` si no es acotada; vacío si no hay región."""
    cut_points: list[GraphPoint] = Field(default_factory=list)
    """Puntos donde ese recorte corta la región: indican que sigue más allá del dibujo."""


Graphical = Annotated[Union[GraphNotApplicable, GraphApplicable], Field(discriminator="applicable")]

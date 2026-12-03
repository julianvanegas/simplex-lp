"""Análisis de sensibilidad."""

from __future__ import annotations

from .base import ContractModel, Rational


class VariableSensitivity(ContractModel):
    """Sensibilidad de una variable de decisión, como en el informe del Solver de Excel."""

    name: str
    """Nombre de la variable: `x1`, `x2`…"""
    final_value: Rational
    """Valor en la solución óptima."""
    reduced_cost: Rational
    """Costo reducido."""
    objective_coefficient: Rational
    """Coeficiente en la función objetivo."""
    allowable_increase: Rational | None
    """Cuánto puede subir el coeficiente sin cambiar la base óptima; null = sin límite (1E+30 en Excel)."""
    allowable_decrease: Rational | None
    """Cuánto puede bajar el coeficiente sin cambiar la base óptima; null = sin límite."""


class ConstraintSensitivity(ContractModel):
    """Sensibilidad de una restricción, como en el informe del Solver de Excel."""

    name: str
    """Nombre de la restricción: `R1`, `R2`…"""
    final_value: Rational
    """Lado izquierdo evaluado en la solución."""
    shadow_price: Rational
    """Precio sombra: cuánto cambia Z por cada unidad más en el lado derecho."""
    rhs: Rational
    """Lado derecho."""
    allowable_increase: Rational | None
    """Cuánto puede subir el lado derecho con el mismo precio sombra; null = sin límite."""
    allowable_decrease: Rational | None
    """Cuánto puede bajar el lado derecho con el mismo precio sombra; null = sin límite."""


class Sensitivity(ContractModel):
    """Análisis de sensibilidad a partir de la base óptima de la Gran M."""

    variables: list[VariableSensitivity]
    """Sensibilidad de cada variable de decisión."""
    constraints: list[ConstraintSensitivity]
    """Sensibilidad de cada restricción."""

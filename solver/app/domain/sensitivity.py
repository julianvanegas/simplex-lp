"""Análisis de sensibilidad de la base óptima del simplex."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .problem import LinearConstraint, LinearProgram
from .rational import BigM
from .simplex import SimplexRun
from .standard_form import AugmentedForm
from .tableau import Tableau, pivot

Bound = Fraction | None
"""Límite de un intervalo; None significa sin límite (el 1E+30 del Solver de Excel)."""


@dataclass(frozen=True)
class VariableRange:
    """Sensibilidad de una variable de decisión: costo reducido y rango de su coeficiente en Z."""

    name: str
    final_value: Fraction
    reduced_cost: Fraction
    objective_coefficient: Fraction
    allowable_increase: Bound
    allowable_decrease: Bound


@dataclass(frozen=True)
class ConstraintRange:
    """Sensibilidad de una restricción: precio sombra y rango de su lado derecho."""

    name: str
    final_value: Fraction
    shadow_price: Fraction
    rhs: Fraction
    allowable_increase: Bound
    allowable_decrease: Bound


@dataclass(frozen=True)
class SensitivityReport:
    """Informe de sensibilidad del óptimo, con los valores del problema original."""

    variables: list[VariableRange]
    constraints: list[ConstraintRange]


@dataclass(frozen=True)
class _OptimalBasis:
    """Lo que comparten todos los cálculos: el tablero óptimo sin artificiales en cero."""

    form: AugmentedForm
    tableau: Tableau
    objective_row: list[BigM]
    """z_j − c_j con los costos originales (sin la penalización de las artificiales)."""
    sense_sign: Fraction
    decision_values: list[Fraction]

    def is_artificial(self, column: int) -> bool:
        return self.form.variables[column].kind == "artificial"

    def basic_cost(self, column: int) -> BigM:
        return _original_cost(self.form, column)

    def basis_row_of(self, column: int) -> int | None:
        return next((row for row, basic in enumerate(self.tableau.basis) if basic == column), None)


def build_sensitivity(problem: LinearProgram, run: SimplexRun) -> SensitivityReport | None:
    """Calcula rangos y duales exactos; devuelve None si no existe un óptimo."""
    if run.status != "optimal":
        return None
    basis = _optimal_basis(problem, run)
    return SensitivityReport(
        variables=[
            _variable_range(basis, column, coefficient)
            for column, coefficient in enumerate(problem.objective)
        ],
        constraints=[
            _constraint_range(basis, index, constraint)
            for index, constraint in enumerate(problem.constraints, start=1)
        ],
    )


def _optimal_basis(problem: LinearProgram, run: SimplexRun) -> _OptimalBasis:
    tableau = _remove_zero_artificials(run.final, run.form)
    basic_values = tableau.basic_values()
    return _OptimalBasis(
        form=run.form,
        tableau=tableau,
        objective_row=_objective_row(run.form, tableau),
        sense_sign=Fraction(-1 if problem.sense == "min" else 1),
        decision_values=[basic_values.get(column, Fraction(0)) for column in range(problem.variable_count)],
    )


# Coeficientes de la función objetivo


def _variable_range(basis: _OptimalBasis, column: int, coefficient: Fraction) -> VariableRange:
    reduced_cost = _reduced_cost(basis, column)
    increase, decrease = _objective_allowables(basis, column)
    return VariableRange(
        name=f"x{column + 1}",
        final_value=basis.decision_values[column],
        reduced_cost=reduced_cost,
        objective_coefficient=coefficient,
        allowable_increase=increase,
        allowable_decrease=decrease,
    )


def _reduced_cost(basis: _OptimalBasis, column: int) -> Fraction:
    if column in basis.tableau.basis:
        return Fraction(0)
    return -basis.sense_sign * _rational(basis.objective_row[column], "No se pudo determinar un costo reducido racional.")


def _objective_allowables(basis: _OptimalBasis, column: int) -> tuple[Bound, Bound]:
    row = basis.basis_row_of(column)
    if row is None:
        return _nonbasic_objective_allowables(basis, column)

    lower: Bound = None
    upper: Bound = None
    basic = set(basis.tableau.basis)
    for other in range(len(basis.form.variables)):
        if other in basic or basis.is_artificial(other):
            continue
        reduced = _rational(basis.objective_row[other], "La base final contiene costos reducidos simbólicos.")
        coefficient = basis.tableau.rows[row][other]
        if coefficient > 0:
            lower = _raise_lower(lower, -reduced / coefficient)
        elif coefficient < 0:
            upper = _cap_upper(upper, -reduced / coefficient)

    if basis.sense_sign < 0:
        lower, upper = _negate(upper), _negate(lower)
    return _allowables(lower, upper)


def _nonbasic_objective_allowables(basis: _OptimalBasis, column: int) -> tuple[Bound, Bound]:
    """Una no básica puede empeorar sin límite; mejorar solo hasta su costo reducido."""
    reduced = _rational(basis.objective_row[column], "No se pudo determinar un costo reducido racional.")
    if reduced < 0:
        raise ValueError("La base entregada no es óptima para la función objetivo original.")
    return (reduced, None) if basis.sense_sign > 0 else (None, reduced)


# Lados derechos


def _constraint_range(basis: _OptimalBasis, index: int, constraint: LinearConstraint) -> ConstraintRange:
    column, auxiliary_sign = _added_column(basis.form, index)
    rhs_sign = Fraction(-1 if basis.form.constraints[index - 1].flipped else 1)
    shadow_price = _shadow_price(basis, column, rhs_sign, auxiliary_sign)
    # Cuánto cambia cada básica por unidad del lado derecho original.
    change_per_rhs = [rhs_sign * row[column] / auxiliary_sign for row in basis.tableau.rows]
    increase, decrease = _rhs_allowables(basis, change_per_rhs)
    return ConstraintRange(
        name=f"R{index}",
        final_value=constraint.evaluate(basis.decision_values),
        shadow_price=shadow_price,
        rhs=constraint.rhs,
        allowable_increase=increase,
        allowable_decrease=decrease,
    )


def _shadow_price(basis: _OptimalBasis, column: int, rhs_sign: Fraction, auxiliary_sign: Fraction) -> Fraction:
    dual = sum(
        (basis.basic_cost(basic) * basis.tableau.rows[row][column] for row, basic in enumerate(basis.tableau.basis)),
        BigM(),
    )
    price = _rational(dual, "No se pudo determinar un precio sombra racional.")
    return basis.sense_sign * rhs_sign * price / auxiliary_sign


def _rhs_allowables(basis: _OptimalBasis, change_per_rhs: list[Fraction]) -> tuple[Bound, Bound]:
    """Hasta dónde puede moverse el lado derecho sin que ninguna básica se vuelva negativa."""
    lower: Bound = None
    upper: Bound = None
    for basic, change, value in zip(basis.tableau.basis, change_per_rhs, basis.tableau.rhs):
        if basis.is_artificial(basic):
            if change:
                lower = _raise_lower(lower, Fraction(0))
                upper = _cap_upper(upper, Fraction(0))
        elif change > 0:
            lower = _raise_lower(lower, -value / change)
        elif change < 0:
            upper = _cap_upper(upper, value / -change)
    return _allowables(lower, upper)


def _added_column(form: AugmentedForm, constraint_index: int) -> tuple[int, Fraction]:
    """Obtiene la columna añadida de una fila y su signo (+1 o −1)."""
    candidates = [
        (column, variable)
        for column, variable in enumerate(form.variables)
        if variable.constraint == constraint_index and variable.kind != "decision"
    ]
    if not candidates:
        raise ValueError(f"La restricción R{constraint_index} no tiene columna auxiliar.")
    column, variable = next(
        ((column, variable) for column, variable in candidates if variable.kind != "artificial"),
        candidates[0],
    )
    return column, Fraction(-1 if variable.kind == "excess" else 1)


# Tablero óptimo


def _remove_zero_artificials(tableau: Tableau, form: AugmentedForm) -> Tableau:
    """Cambia artificiales básicas en cero por columnas originales cuando es posible."""
    variables = form.variables
    while True:
        artificial_row = next(
            (row for row, column in enumerate(tableau.basis) if variables[column].kind == "artificial"),
            None,
        )
        if artificial_row is None:
            return tableau
        if tableau.rhs[artificial_row] != 0:
            raise ValueError("Una solución óptima factible no puede tener artificiales positivas.")
        basis = set(tableau.basis)
        entering = next(
            (
                column
                for column, variable in enumerate(variables)
                if column not in basis
                and variable.kind != "artificial"
                and tableau.rows[artificial_row][column] != 0
            ),
            None,
        )
        if entering is None:
            return tableau
        tableau, _ = pivot(tableau, artificial_row, entering)


def _objective_row(form: AugmentedForm, tableau: Tableau) -> list[BigM]:
    """Recalcula z_j − c_j usando costos originales, no la penalización de artificiales."""
    basic_costs = [_original_cost(form, column) for column in tableau.basis]
    return [
        sum((cost * row[column] for cost, row in zip(basic_costs, tableau.rows)), BigM()) - form.costs[column]
        for column in range(len(form.variables))
    ]


def _original_cost(form: AugmentedForm, column: int) -> BigM:
    """Costo de la columna sin la −M de las artificiales."""
    return BigM() if form.variables[column].kind == "artificial" else form.costs[column]


# Intervalos


def _rational(value: BigM, message: str) -> Fraction:
    """Parte racional de un valor que no debería tener M."""
    if value.m != 0:
        raise ValueError(message)
    return value.c


def _raise_lower(current: Bound, candidate: Fraction) -> Fraction:
    return candidate if current is None else max(current, candidate)


def _cap_upper(current: Bound, candidate: Fraction) -> Fraction:
    return candidate if current is None else min(current, candidate)


def _negate(value: Bound) -> Bound:
    return None if value is None else -value


def _allowables(lower: Bound, upper: Bound) -> tuple[Bound, Bound]:
    """Pasa del intervalo [lower, upper] de cambios a (aumento, disminución) permisibles."""
    if (lower is not None and lower > 0) or (upper is not None and upper < 0):
        raise ValueError("El intervalo de sensibilidad no contiene la solución actual.")
    return upper, _negate(lower)

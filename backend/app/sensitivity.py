"""Análisis de sensibilidad de la base óptima del método Simplex."""

from __future__ import annotations

from fractions import Fraction

from .models import (
    ConstraintSensitivity,
    Problem,
    Sensitivity,
    VariableSensitivity,
)
from .rational import BigM, to_fraction, to_text
from .simplex import SimplexRun, Tableau, pivot


def _update_lower(current: Fraction | None, candidate: Fraction) -> Fraction:
    return candidate if current is None else max(current, candidate)


def _update_upper(current: Fraction | None, candidate: Fraction) -> Fraction:
    return candidate if current is None else min(current, candidate)


def _allowables(lower: Fraction | None, upper: Fraction | None) -> tuple[Fraction | None, Fraction | None]:
    if (lower is not None and lower > 0) or (upper is not None and upper < 0):
        raise ValueError("El intervalo de sensibilidad no contiene la solución actual.")
    increase = upper
    decrease = None if lower is None else -lower
    return increase, decrease


def _remove_zero_artificials(tableau: Tableau, run: SimplexRun) -> Tableau:
    """Cambia artificiales básicas en cero por columnas originales cuando es posible."""
    variables = run.form.variables
    while True:
        basis = set(tableau.basis)
        artificial_row = next(
            (
                row_index
                for row_index, column in enumerate(tableau.basis)
                if variables[column].kind == "artificial"
            ),
            None,
        )
        if artificial_row is None:
            return tableau
        if tableau.rhs[artificial_row] != 0:
            raise ValueError("Una solución óptima factible no puede tener artificiales positivas.")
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


def _added_column(run: SimplexRun, constraint_index: int) -> tuple[int, Fraction]:
    """Obtiene la columna añadida de una fila y su signo (+1 o −1)."""
    candidates = [
        (column, variable)
        for column, variable in enumerate(run.form.variables)
        if variable.constraint == constraint_index and variable.kind != "decision"
    ]
    if not candidates:
        raise ValueError(f"La restricción R{constraint_index} no tiene columna auxiliar.")
    column, variable = next(
        ((column, variable) for column, variable in candidates if variable.kind != "artificial"),
        candidates[0],
    )
    return column, Fraction(-1 if variable.kind == "excess" else 1)


def _objective_row(run: SimplexRun, tableau: Tableau) -> list[BigM]:
    """Recalcula y − c usando costos originales, no la penalización de artificiales."""
    basis_costs = [
        BigM() if run.form.variables[column].kind == "artificial" else run.form.costs[column]
        for column in tableau.basis
    ]
    return [
        sum(
            (cost * row[column] for cost, row in zip(basis_costs, tableau.rows)),
            BigM(),
        )
        - run.form.costs[column]
        for column in range(len(run.form.variables))
    ]


def _objective_allowables(
    run: SimplexRun,
    tableau: Tableau,
    objective_row: list[BigM],
    variable_column: int,
    sense_sign: Fraction,
) -> tuple[Fraction | None, Fraction | None]:
    basis_row = next(
        (row_index for row_index, column in enumerate(tableau.basis) if column == variable_column),
        None,
    )
    if basis_row is None:
        reduced_row_value = objective_row[variable_column]
        if reduced_row_value.m != 0:
            raise ValueError("No se pudo determinar un costo reducido racional.")
        if reduced_row_value.c < 0:
            raise ValueError("La base entregada no es óptima para la función objetivo original.")
        if sense_sign > 0:
            return reduced_row_value.c, None
        return None, reduced_row_value.c

    lower: Fraction | None = None
    upper: Fraction | None = None
    basic = set(tableau.basis)
    for column, variable in enumerate(run.form.variables):
        if column in basic or variable.kind == "artificial":
            continue
        reduced = objective_row[column]
        if reduced.m != 0:
            raise ValueError("La base final contiene costos reducidos simbólicos.")
        coefficient = tableau.rows[basis_row][column]
        if coefficient > 0:
            lower = _update_lower(lower, -reduced.c / coefficient)
        elif coefficient < 0:
            upper = _update_upper(upper, -reduced.c / coefficient)

    if sense_sign < 0:
        lower, upper = (
            None if upper is None else -upper,
            None if lower is None else -lower,
        )
    return _allowables(lower, upper)


def build_sensitivity(problem: Problem, run: SimplexRun) -> Sensitivity | None:
    """Calcula rangos y duales exactos; devuelve None si no existe un óptimo."""
    if run.status != "optimal":
        return None

    tableau = _remove_zero_artificials(run.final, run)
    sense_sign = Fraction(-1 if problem.sense == "min" else 1)
    objective_row = _objective_row(run, tableau)
    basic_values = dict(zip(tableau.basis, tableau.rhs))
    decision_values = [
        basic_values.get(column, Fraction(0))
        for column in range(len(problem.objective))
    ]

    variables: list[VariableSensitivity] = []
    for column, (coefficient, final_value) in enumerate(zip(problem.objective, decision_values)):
        if column in tableau.basis:
            reduced_cost = Fraction(0)
        else:
            reduced_row_value = objective_row[column]
            if reduced_row_value.m != 0:
                raise ValueError("No se pudo determinar un costo reducido racional.")
            reduced_cost = -sense_sign * reduced_row_value.c

        allowable_increase, allowable_decrease = _objective_allowables(
            run, tableau, objective_row, column, sense_sign
        )
        variables.append(
            VariableSensitivity(
                name=f"x{column + 1}",
                final_value=to_text(final_value),
                reduced_cost=to_text(reduced_cost),
                objective_coefficient=to_text(to_fraction(coefficient)),
                allowable_increase=(
                    None if allowable_increase is None else to_text(allowable_increase)
                ),
                allowable_decrease=(
                    None if allowable_decrease is None else to_text(allowable_decrease)
                ),
            )
        )

    constraints: list[ConstraintSensitivity] = []
    for index, constraint in enumerate(problem.constraints, start=1):
        column, auxiliary_sign = _added_column(run, index)
        normalized = run.form.constraints[index - 1]
        rhs_sign = Fraction(-1 if normalized.flipped else 1)
        dual = sum(
            (
                (BigM() if run.form.variables[basic].kind == "artificial" else run.form.costs[basic])
                * tableau.rows[row][column]
                for row, basic in enumerate(tableau.basis)
            ),
            BigM(),
        )
        if dual.m != 0:
            raise ValueError("No se pudo determinar un precio sombra racional.")
        shadow_price = sense_sign * rhs_sign * dual.c / auxiliary_sign

        lhs = sum(
            (
                to_fraction(coefficient) * value
                for coefficient, value in zip(constraint.coefficients, decision_values)
            ),
            Fraction(0),
        )
        lower: Fraction | None = None
        upper: Fraction | None = None
        for row, basic in enumerate(tableau.basis):
            change_per_rhs = (
                rhs_sign * tableau.rows[row][column] / auxiliary_sign
            )
            value = tableau.rhs[row]
            if run.form.variables[basic].kind == "artificial":
                if change_per_rhs:
                    lower = _update_lower(lower, Fraction(0))
                    upper = _update_upper(upper, Fraction(0))
            elif change_per_rhs > 0:
                lower = _update_lower(lower, -value / change_per_rhs)
            elif change_per_rhs < 0:
                upper = _update_upper(upper, value / -change_per_rhs)

        allowable_increase, allowable_decrease = _allowables(lower, upper)
        constraints.append(
            ConstraintSensitivity(
                name=f"R{index}",
                final_value=to_text(lhs),
                shadow_price=to_text(shadow_price),
                rhs=to_text(to_fraction(constraint.rhs)),
                allowable_increase=(
                    None if allowable_increase is None else to_text(allowable_increase)
                ),
                allowable_decrease=(
                    None if allowable_decrease is None else to_text(allowable_decrease)
                ),
            )
        )

    return Sensitivity(variables=variables, constraints=constraints)


def interpret_sensitivity(sensitivity: Sensitivity) -> list[str]:
    """Genera una explicación en español por variable y restricción.

    Las interpretaciones se mantienen fuera del JSON porque el contrato no define
    campos de texto para ellas.
    """
    explanations = []
    for constraint in sensitivity.constraints:
        price = to_fraction(constraint.shadow_price)
        if price == 0:
            effect = (
                "el precio sombra es 0: una unidad adicional en el lado derecho no cambia Z "
                "dentro del rango permisible; esa variación no mejora el óptimo "
                "localmente, aunque la restricción aún podría estar activa por degeneración"
            )
        else:
            direction = "aumenta" if price > 0 else "disminuye"
            effect = (
                f"cada unidad adicional permitida en el lado derecho {direction} Z en "
                f"{to_text(abs(price))}"
            )
        explanations.append(
            f"Restricción {constraint.name}: {effect}. "
            f"Aumento permisible: {_span(constraint.allowable_increase)}; "
            f"disminución permisible: {_span(constraint.allowable_decrease)}. "
            f"Rango del lado derecho: "
            f"{_lower_limit(constraint.rhs, constraint.allowable_decrease)} a "
            f"{_upper_limit(constraint.rhs, constraint.allowable_increase)}."
        )

    for variable in sensitivity.variables:
        final_value = to_fraction(variable.final_value)
        if final_value == 0:
            effect = "subir su coeficiente objetivo una unidad no cambia Z mientras la base siga óptima"
        else:
            effect = (
                f"dentro del rango, subir su coeficiente objetivo una unidad cambia Z en "
                f"{to_text(final_value)}"
            )
        explanations.append(
            f"Variable {variable.name}: {effect}. "
            f"Costo reducido: {variable.reduced_cost}; "
            f"aumento permisible del coeficiente: {_span(variable.allowable_increase)}; "
            f"disminución permisible: {_span(variable.allowable_decrease)}. "
            f"Rango del coeficiente objetivo: "
            f"{_lower_limit(variable.objective_coefficient, variable.allowable_decrease)} a "
            f"{_upper_limit(variable.objective_coefficient, variable.allowable_increase)}."
        )
    return explanations


def _span(value: str | None) -> str:
    return "sin límite" if value is None else value


def _lower_limit(base: str, decrease: str | None) -> str:
    if decrease is None:
        return "sin límite inferior"
    return to_text(to_fraction(base) - to_fraction(decrease))


def _upper_limit(base: str, increase: str | None) -> str:
    if increase is None:
        return "sin límite superior"
    return to_text(to_fraction(base) + to_fraction(increase))

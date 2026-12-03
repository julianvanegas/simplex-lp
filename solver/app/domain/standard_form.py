"""Forma estándar del problema y renglón 0 inicial del método de la Gran M.

`build_standard_form` deja el problema listo para iterar, con números exactos.
`mappers.standard_form` lo escribe como el `standardForm` del contrato.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from .problem import LinearProgram, Relation
from .rational import BigM

VariableKind = Literal["decision", "slack", "excess", "artificial"]

ONE_M = BigM(0, 1)

OPPOSITE: dict[Relation, Relation] = {"<=": ">=", ">=": "<=", "=": "="}


@dataclass(frozen=True)
class Variable:
    """Variable de la forma estándar; `constraint` es None en las de decisión."""

    name: str
    kind: VariableKind
    constraint: int | None


@dataclass(frozen=True)
class NormalizedConstraint:
    """Restricción con lado derecho no negativo, antes de agregar S, E o R."""

    index: int
    flipped: bool
    original_relation: Relation
    relation: Relation
    coefficients: list[Fraction]
    rhs: Fraction


@dataclass(frozen=True)
class AugmentedForm:
    """Forma estándar en números exactos. Las columnas siguen el orden de `variables`."""

    min_to_max: bool
    variables: list[Variable]
    constraints: list[NormalizedConstraint]
    costs: list[BigM]
    """Coeficientes de la función que se maximiza (Z o −Z), con −M en las artificiales."""
    matrix: list[list[Fraction]]
    rhs: list[Fraction]
    basis: list[int]
    """Columna de la variable básica inicial de cada fila."""
    priced_out_rows: list[int]
    """Números (desde 1) de las ecuaciones cuya variable básica es artificial."""
    row0_before_pricing: list[BigM]
    row0: list[BigM]
    """Renglón 0 del primer tablero, ya con 0 en las artificiales."""
    row0_rhs: BigM

    @property
    def names(self) -> list[str]:
        """Nombre de la variable de cada columna."""
        return [variable.name for variable in self.variables]


def build_standard_form(problem: LinearProgram) -> AugmentedForm:
    """Arma la forma estándar y el renglón 0 inicial del problema."""
    min_to_max = problem.sense == "min"
    constraints = _normalize(problem)
    variables = _create_variables(problem.variable_count, constraints)
    matrix = [_augmented_row(constraint, variables) for constraint in constraints]
    basis = _initial_basis(constraints, variables)

    costs = [_cost(variable, column, problem) for column, variable in enumerate(variables)]
    # Z − c·x = 0: en el renglón 0 cada costo pasa con el signo cambiado.
    row0_before_pricing = [-cost for cost in costs]
    rhs = [constraint.rhs for constraint in constraints]
    priced_out_rows = [
        constraint.index
        for constraint, column in zip(constraints, basis)
        if variables[column].kind == "artificial"
    ]
    row0, row0_rhs = _price_out(row0_before_pricing, matrix, rhs, priced_out_rows)

    return AugmentedForm(
        min_to_max=min_to_max,
        variables=variables,
        constraints=constraints,
        costs=costs,
        matrix=matrix,
        rhs=rhs,
        basis=basis,
        priced_out_rows=priced_out_rows,
        row0_before_pricing=row0_before_pricing,
        row0=row0,
        row0_rhs=row0_rhs,
    )


def _normalize(problem: LinearProgram) -> list[NormalizedConstraint]:
    """Deja todos los lados derechos no negativos: si es negativo, multiplica por −1."""
    normalized = []
    for index, constraint in enumerate(problem.constraints, start=1):
        coefficients = list(constraint.coefficients)
        rhs = constraint.rhs
        relation = constraint.relation
        flipped = rhs < 0
        if flipped:
            coefficients = [-value for value in coefficients]
            rhs = -rhs
            relation = OPPOSITE[relation]
        normalized.append(
            NormalizedConstraint(
                index=index,
                flipped=flipped,
                original_relation=constraint.relation,
                relation=relation,
                coefficients=coefficients,
                rhs=rhs,
            )
        )
    return normalized


def _create_variables(decision_count: int, constraints: list[NormalizedConstraint]) -> list[Variable]:
    """Ordena las columnas: decisión, luego holguras y excesos, y al final artificiales."""
    decision = [Variable(f"x{j}", "decision", None) for j in range(1, decision_count + 1)]
    added: list[Variable] = []
    artificial: list[Variable] = []
    for constraint in constraints:
        i = constraint.index
        if constraint.relation == "<=":
            added.append(Variable(f"S{i}", "slack", i))
        elif constraint.relation == ">=":
            added.append(Variable(f"E{i}", "excess", i))
        if constraint.relation != "<=":
            artificial.append(Variable(f"R{i}", "artificial", i))
    return decision + added + artificial


def _augmented_row(constraint: NormalizedConstraint, variables: list[Variable]) -> list[Fraction]:
    """Fila de la matriz: coeficientes de decisión y +1 en S, −1 en E, +1 en R."""
    row = list(constraint.coefficients)
    for variable in variables[len(row) :]:
        if variable.constraint != constraint.index:
            row.append(Fraction(0))
        else:
            row.append(Fraction(-1 if variable.kind == "excess" else 1))
    return row


def _initial_basis(constraints: list[NormalizedConstraint], variables: list[Variable]) -> list[int]:
    """En cada fila empieza básica la holgura o, si no tiene, la artificial."""
    column_of = {
        variable.constraint: column
        for column, variable in enumerate(variables)
        if variable.kind in ("slack", "artificial")
    }
    return [column_of[constraint.index] for constraint in constraints]


def _cost(variable: Variable, column: int, problem: LinearProgram) -> BigM:
    """Coeficiente de la variable en la función que se maximiza."""
    if variable.kind == "artificial":
        return -ONE_M
    if variable.kind == "decision":
        cost = BigM(problem.objective[column])
        return -cost if problem.sense == "min" else cost
    return BigM()


def _price_out(
    row0: list[BigM],
    matrix: list[list[Fraction]],
    rhs: list[Fraction],
    priced_out_rows: list[int],
) -> tuple[list[BigM], BigM]:
    """Resta M veces cada fila con artificial, para que su coeficiente quede en 0."""
    row0_rhs = BigM()
    for index in priced_out_rows:
        row = matrix[index - 1]
        row0 = [value - ONE_M * coefficient for value, coefficient in zip(row0, row)]
        row0_rhs = row0_rhs - ONE_M * rhs[index - 1]
    return row0, row0_rhs

"""Iteraciones del método de la Gran M sobre el tablero, con números exactos.

Cada iteración guarda su tablero, la base y la decisión que se toma en él: qué
variable entra, la prueba de la razón mínima, qué variable sale y el pivote.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from .models import (
    EliminateOperation,
    Iteration,
    OptimalDecision,
    PivotDecision,
    RowOperation,
    ScaleOperation,
    Tableau as TableauModel,
    TableauObjectiveRow,
    TableauRow,
)
from .rational import BigM, to_text
from .standard_form import AugmentedForm


@dataclass(frozen=True)
class Tableau:
    """Tablero en números exactos. Las filas y las columnas se cuentan desde 0."""

    row0: list[BigM]
    row0_rhs: BigM
    rows: list[list[Fraction]]
    rhs: list[Fraction]
    basis: list[int]
    """Columna de la variable básica de cada fila."""


@dataclass(frozen=True)
class Entering:
    """Variable que entra. `tied` trae las empatadas, o queda vacía si no hay empate."""

    column: int
    tied: list[int]


@dataclass(frozen=True)
class Leaving:
    """Fila que sale y razones de todas las filas (None donde no hay razón)."""

    row: int | None
    ratios: list[Fraction | None]
    tied: list[int]
    """Columnas de las variables básicas empatadas, o vacía si no hay empate."""


@dataclass(frozen=True)
class SimplexRun:
    """Recorrido completo del método y tablero final."""

    form: AugmentedForm
    iterations: list[Iteration]
    final: Tableau


def run_simplex(form: AugmentedForm) -> SimplexRun:
    """Itera desde la base inicial hasta un tablero óptimo."""
    names = [variable.name for variable in form.variables]
    tableau = Tableau(form.row0, form.row0_rhs, form.matrix, form.rhs, form.basis)
    operations: list[RowOperation] | None = None
    iterations: list[Iteration] = []
    seen: set[frozenset[int]] = set()

    while True:
        base = frozenset(tableau.basis)
        if base in seen:
            raise NotImplementedError("El ciclado todavía no está implementado.")
        seen.add(base)

        entering = choose_entering(tableau)
        if entering is None:
            if any(form.variables[j].kind == "artificial" for j in tableau.basis):
                raise NotImplementedError("Las artificiales en la base final todavía no están implementadas.")
            ratios: list[Fraction | None] = [None] * len(tableau.rows)
            decision = OptimalDecision(type="optimal")
        else:
            leaving = choose_leaving(tableau, entering.column)
            if leaving.row is None:
                raise NotImplementedError("Los problemas no acotados todavía no están implementados.")
            ratios = leaving.ratios
            decision = _pivot_decision(tableau, names, entering, leaving)

        iterations.append(
            Iteration(
                index=len(iterations),
                phase="main",
                tableau=_tableau_model(tableau, names, ratios, form.min_to_max),
                operations=operations,
                basis=[names[j] for j in tableau.basis],
                decision=decision,
            )
        )
        if entering is None:
            return SimplexRun(form=form, iterations=iterations, final=tableau)
        tableau, operations = pivot(tableau, leaving.row, entering.column)


# ---------------------------------------------------------------- reglas del método


def choose_entering(tableau: Tableau) -> Entering | None:
    """Entra el coeficiente más negativo del renglón 0; None si no hay negativos.

    Los empates se rompen por el menor subíndice, que es el orden de las columnas.
    """
    most_negative = min(tableau.row0)
    if most_negative >= 0:
        return None
    candidates = [j for j, cost in enumerate(tableau.row0) if cost == most_negative]
    return Entering(column=candidates[0], tied=_only_ties(candidates))


def choose_leaving(tableau: Tableau, column: int) -> Leaving:
    """Prueba de la razón mínima: solo cuentan los coeficientes positivos de la columna.

    Los empates se rompen por el menor subíndice. Sin coeficientes positivos, la
    variable puede crecer sin límite y `row` es None.
    """
    ratios = [
        rhs / row[column] if row[column] > 0 else None for row, rhs in zip(tableau.rows, tableau.rhs)
    ]
    valid = [ratio for ratio in ratios if ratio is not None]
    if not valid:
        return Leaving(row=None, ratios=ratios, tied=[])
    minimum = min(valid)
    candidates = sorted(
        (i for i, ratio in enumerate(ratios) if ratio == minimum), key=lambda i: tableau.basis[i]
    )
    return Leaving(
        row=candidates[0], ratios=ratios, tied=_only_ties([tableau.basis[i] for i in candidates])
    )


def _only_ties(candidates: list[int]) -> list[int]:
    """Con un solo candidato no hay empate que reportar."""
    return candidates if len(candidates) > 1 else []


def pivot(tableau: Tableau, row: int, column: int) -> tuple[Tableau, list[RowOperation]]:
    """Hace el pivoteo y devuelve el tablero nuevo con las operaciones de fila.

    Primero divide la fila pivote para dejar un 1 en el pivote (scale) y luego
    suma un múltiplo de ella a las demás para dejar ceros en la columna (eliminate).
    """
    # En el contrato las ecuaciones se numeran desde 1; la 0 es el renglón 0.
    source = row + 1
    scale = 1 / tableau.rows[row][column]
    pivot_row = [value * scale for value in tableau.rows[row]]
    pivot_rhs = tableau.rhs[row] * scale
    operations: list[RowOperation] = [
        ScaleOperation(kind="scale", target=source, source=source, factor=to_text(scale))
    ]

    rows: list[list[Fraction]] = []
    rhs: list[Fraction] = []
    for i, (current, current_rhs) in enumerate(zip(tableau.rows, tableau.rhs)):
        if i == row:
            rows.append(pivot_row)
            rhs.append(pivot_rhs)
            continue
        factor = -current[column]
        rows.append([value + factor * p for value, p in zip(current, pivot_row)])
        rhs.append(current_rhs + factor * pivot_rhs)
        if factor != 0:  # si ya hay un 0, la fila no cambia
            operations.append(_eliminate(i + 1, source, BigM(factor)))

    # El renglón 0 se reporta siempre, aunque su factor sea 0.
    factor0 = -tableau.row0[column]
    row0 = [value + factor0 * p for value, p in zip(tableau.row0, pivot_row)]
    row0_rhs = tableau.row0_rhs + factor0 * pivot_rhs
    operations.append(_eliminate(0, source, factor0))

    basis = list(tableau.basis)
    basis[row] = column
    return Tableau(row0, row0_rhs, rows, rhs, basis), operations


def _eliminate(target: int, source: int, factor: BigM) -> EliminateOperation:
    return EliminateOperation(kind="eliminate", target=target, source=source, factor=factor.to_model())


# ---------------------------------------------------------------- salida al contrato


def _pivot_decision(
    tableau: Tableau, names: list[str], entering: Entering, leaving: Leaving
) -> PivotDecision:
    row, column = leaving.row, entering.column
    return PivotDecision(
        type="pivot",
        rule="dantzig",
        entering=names[column],
        entering_column=column,
        entering_cost=tableau.row0[column].to_model(),
        leaving=names[tableau.basis[row]],
        pivot_row=row + 1,
        pivot_value=to_text(tableau.rows[row][column]),
        min_ratio=to_text(leaving.ratios[row]),
        entering_tie=[names[j] for j in entering.tied],
        leaving_tie=[names[j] for j in leaving.tied],
    )


def _tableau_model(
    tableau: Tableau, names: list[str], ratios: list[Fraction | None], min_to_max: bool
) -> TableauModel:
    return TableauModel(
        objective_row=TableauObjectiveRow(
            # En Min el renglón 0 es −Z + c·x = 0.
            z_coefficient=-1 if min_to_max else 1,
            coefficients=[value.to_model() for value in tableau.row0],
            rhs=tableau.row0_rhs.to_model(),
        ),
        rows=[
            TableauRow(
                equation=i,
                basic=names[column],
                coefficients=[to_text(value) for value in row],
                rhs=to_text(rhs),
                ratio=None if ratio is None else to_text(ratio),
            )
            for i, (row, rhs, column, ratio) in enumerate(
                zip(tableau.rows, tableau.rhs, tableau.basis, ratios), start=1
            )
        ],
    )

"""Tablero exacto y las operaciones que comparten la Gran M y el simplex revisado.

Aquí están las reglas de un paso del método (qué variable entra, la prueba de la
razón mínima y el pivoteo) y la reconstrucción del tablero a partir de B⁻¹.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal, Union

from .rational import BigM
from .standard_form import AugmentedForm

Rule = Literal["dantzig", "bland"]


@dataclass(frozen=True)
class Tableau:
    """Tablero en números exactos. Las filas y las columnas se cuentan desde 0."""

    row0: list[BigM]
    row0_rhs: BigM
    rows: list[list[Fraction]]
    rhs: list[Fraction]
    basis: list[int]
    """Columna de la variable básica de cada fila."""

    @staticmethod
    def initial(form: AugmentedForm) -> Tableau:
        return Tableau(form.row0, form.row0_rhs, form.matrix, form.rhs, form.basis)

    def column(self, column: int) -> list[Fraction]:
        return [row[column] for row in self.rows]

    def basic_values(self) -> dict[int, Fraction]:
        """Valor de cada variable básica, por columna; las no básicas valen 0."""
        return dict(zip(self.basis, self.rhs))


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
class ScaleOperation:
    """Ecuación `target` ← `factor` · ecuación `source` (las ecuaciones se numeran desde 1)."""

    target: int
    source: int
    factor: Fraction


@dataclass(frozen=True)
class EliminateOperation:
    """Ecuación `target` ← ecuación `target` + `factor` · ecuación `source` (0 es el renglón 0)."""

    target: int
    source: int
    factor: BigM


RowOperation = Union[ScaleOperation, EliminateOperation]


# Reglas de un paso


def choose_entering(tableau: Tableau, rule: Rule = "dantzig") -> Entering | None:
    """Entra el coeficiente más negativo del renglón 0; None si no hay negativos.

    Los empates se rompen por el menor subíndice, que es el orden de las columnas.
    Con la regla de Bland entra el primer negativo, sin importar cuál es el menor.
    """
    negative = [j for j, cost in enumerate(tableau.row0) if cost < 0]
    if not negative:
        return None
    if rule == "bland":
        return Entering(column=negative[0], tied=[])
    most_negative = min(tableau.row0)
    candidates = [j for j in negative if tableau.row0[j] == most_negative]
    return Entering(column=candidates[0], tied=only_ties(candidates))


def choose_leaving(tableau: Tableau, column: int) -> Leaving:
    """Prueba de la razón mínima: solo cuentan los coeficientes positivos de la columna.

    Los empates se rompen por el menor subíndice. Sin coeficientes positivos, la
    variable puede crecer sin límite y `row` es None.
    """
    ratios = [
        rhs / coefficient if coefficient > 0 else None
        for coefficient, rhs in zip(tableau.column(column), tableau.rhs)
    ]
    valid = [ratio for ratio in ratios if ratio is not None]
    if not valid:
        return Leaving(row=None, ratios=ratios, tied=[])
    minimum = min(valid)
    candidates = sorted(
        (i for i, ratio in enumerate(ratios) if ratio == minimum), key=lambda i: tableau.basis[i]
    )
    return Leaving(
        row=candidates[0], ratios=ratios, tied=only_ties([tableau.basis[i] for i in candidates])
    )


def only_ties(candidates: list[int]) -> list[int]:
    """Con un solo candidato no hay empate que reportar."""
    return candidates if len(candidates) > 1 else []


# Pivoteo


def pivot(tableau: Tableau, row: int, column: int) -> tuple[Tableau, list[RowOperation]]:
    """Hace el pivoteo y devuelve el tablero nuevo con las operaciones de fila.

    Primero divide la fila pivote para dejar un 1 en el pivote (scale) y luego
    suma un múltiplo de ella a las demás para dejar ceros en la columna (eliminate).
    """
    # Las ecuaciones se numeran desde 1; la 0 es el renglón 0.
    source = row + 1
    scale = 1 / tableau.rows[row][column]
    pivot_row = [value * scale for value in tableau.rows[row]]
    pivot_rhs = tableau.rhs[row] * scale
    operations: list[RowOperation] = [ScaleOperation(target=source, source=source, factor=scale)]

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
        if factor != 0:
            operations.append(EliminateOperation(target=i + 1, source=source, factor=BigM(factor)))

    # El renglón 0 se reporta siempre, aunque su factor sea 0.
    factor0 = -tableau.row0[column]
    row0 = [value + factor0 * p for value, p in zip(tableau.row0, pivot_row)]
    row0_rhs = tableau.row0_rhs + factor0 * pivot_rhs
    operations.append(EliminateOperation(target=0, source=source, factor=factor0))

    basis = list(tableau.basis)
    basis[row] = column
    return Tableau(row0, row0_rhs, rows, rhs, basis), operations


# Tablero desde B⁻¹


def inverse(matrix: list[list[Fraction]]) -> list[list[Fraction]]:
    """Invierte una matriz cuadrada con Gauss-Jordan y aritmética racional."""
    size = len(matrix)
    if any(len(row) != size for row in matrix):
        raise ValueError("La matriz de la base debe ser cuadrada.")

    augmented = [
        list(row) + [Fraction(int(row_index == column)) for column in range(size)]
        for row_index, row in enumerate(matrix)
    ]
    for column in range(size):
        pivot_row = next((row for row in range(column, size) if augmented[row][column] != 0), None)
        if pivot_row is None:
            raise ValueError("La base seleccionada es singular.")
        augmented[column], augmented[pivot_row] = augmented[pivot_row], augmented[column]

        pivot_value = augmented[column][column]
        augmented[column] = [value / pivot_value for value in augmented[column]]
        for row in range(size):
            factor = augmented[row][column]
            if row != column and factor != 0:
                augmented[row] = [
                    value - factor * source for value, source in zip(augmented[row], augmented[column])
                ]

    return [row[size:] for row in augmented]


def tableau_from_basis(form: AugmentedForm, basis: list[int]) -> tuple[Tableau, list[list[Fraction]]]:
    """Reconstruye el tablero de una base desde cero: B⁻¹A, B⁻¹b y z_j − c_j."""
    size = len(form.matrix)
    columns = range(len(form.variables))
    base_inverse = inverse([[form.matrix[row][column] for column in basis] for row in range(size)])

    def times_inverse(vector: list[Fraction], row: int) -> Fraction:
        return sum((base_inverse[row][i] * vector[i] for i in range(size)), Fraction(0))

    matrix_columns = [[form.matrix[i][column] for i in range(size)] for column in columns]
    rows = [[times_inverse(matrix_columns[column], row) for column in columns] for row in range(size)]
    rhs = [times_inverse(form.rhs, row) for row in range(size)]

    basic_costs = [form.costs[column] for column in basis]
    row0 = [
        sum((cost * row[column] for cost, row in zip(basic_costs, rows)), BigM()) - form.costs[column]
        for column in columns
    ]
    row0_rhs = sum((cost * value for cost, value in zip(basic_costs, rhs)), BigM())
    return Tableau(row0, row0_rhs, rows, rhs, list(basis)), base_inverse

"""Iteraciones del método de la Gran M sobre el tablero, con números exactos.

Cada iteración guarda su tablero, la base y la decisión que se toma en él: qué
variable entra, la prueba de la razón mínima, qué variable sale y el pivote. Al
final indica si el problema es infactible, no acotado, degenerado o tiene
óptimos múltiples.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from .models import (
    ConstraintResult,
    Decision,
    EliminateOperation,
    InfeasibleDecision,
    Iteration,
    OptimalDecision,
    PivotDecision,
    Problem,
    Relation,
    RowOperation,
    ScaleOperation,
    Solution,
    Tableau as TableauModel,
    TableauObjectiveRow,
    TableauRow,
    UnboundedDecision,
    VariableValue,
)
from .rational import BigM, to_fraction, to_text
from .standard_form import AugmentedForm, Variable, build_standard_form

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
class AlternatePivot:
    """Pivoteo que se mueve entre tableros óptimos sin cambiar Z."""

    tableau: Tableau
    entering: Entering
    leaving: Leaving


@dataclass(frozen=True)
class Alternate:
    """Otra solución óptima: un tablero al que se llega pivoteando, o un rayo."""

    pivots: list[AlternatePivot]
    tableau: Tableau | None
    ray: list[Fraction] | None
    """Dirección en las variables de decisión por la que Z no cambia."""
    ray_entering: int | None


@dataclass(frozen=True)
class SimplexRun:
    """Recorrido completo del método y estado final."""

    form: AugmentedForm
    status: Literal["optimal", "infeasible", "unbounded"]
    iterations: list[Iteration]
    final: Tableau
    """Último tablero de la fase principal; si hay óptimo, el primero que lo es."""
    degenerate: bool
    degenerate_iterations: list[int]
    cycle_detected_at: int | None
    alternate: Tableau | None
    """Tablero de la segunda solución óptima, si existe."""
    optimal_ray: list[Fraction] | None

    @property
    def multiple_optima(self) -> bool:
        return self.alternate is not None or self.optimal_ray is not None


@dataclass(frozen=True)
class BigMResult:
    """Resultado del motor: soluciones listas para el contrato y estado final en `run`.

    La sensibilidad y el simplex revisado usan `run.form` (forma estándar y
    variables) y `run.final` (tablero final y base), que son números exactos.
    """

    run: SimplexRun
    solution: Solution | None
    alternate_solution: Solution | None


def solve_big_m(problem: Problem) -> BigMResult:
    """Resuelve el problema por el método de la Gran M."""
    run = run_simplex(build_standard_form(problem))
    return BigMResult(
        run=run,
        solution=build_solution(problem, run.form, run.final) if run.status == "optimal" else None,
        alternate_solution=(
            build_solution(problem, run.form, run.alternate) if run.alternate is not None else None
        ),
    )


def run_simplex(form: AugmentedForm) -> SimplexRun:
    """Itera desde la base inicial hasta un óptimo o hasta ver que no existe."""
    names = [variable.name for variable in form.variables]
    tableau = Tableau(form.row0, form.row0_rhs, form.matrix, form.rhs, form.basis)
    operations: list[RowOperation] | None = None
    iterations: list[Iteration] = []
    degenerate_iterations: list[int] = []
    seen: set[frozenset[int]] = set()
    cycle_detected_at: int | None = None

    def record(
        phase: Literal["main", "alternate"],
        decision: Decision,
        ratios: list[Fraction | None] | None = None,
    ) -> None:
        iterations.append(
            Iteration(
                index=len(iterations),
                phase=phase,
                tableau=_tableau_model(tableau, names, ratios, form.min_to_max),
                operations=operations,
                basis=[names[j] for j in tableau.basis],
                decision=decision,
            )
        )

    def finish(
        status: Literal["optimal", "infeasible", "unbounded"],
        final: Tableau,
        alternate: Alternate | None = None,
    ) -> SimplexRun:
        return SimplexRun(
            form=form,
            status=status,
            iterations=iterations,
            final=final,
            degenerate=status == "optimal" and 0 in final.rhs,
            degenerate_iterations=degenerate_iterations,
            cycle_detected_at=cycle_detected_at,
            alternate=alternate.tableau if alternate else None,
            optimal_ray=alternate.ray if alternate else None,
        )

    while True:
        if 0 in tableau.rhs:
            degenerate_iterations.append(len(iterations))
        # La base se compara como conjunto: el orden de las filas no importa.
        base = frozenset(tableau.basis)
        if cycle_detected_at is None and base in seen:
            cycle_detected_at = len(iterations)
        seen.add(base)
        rule: Rule = "dantzig" if cycle_detected_at is None else "bland"

        artificials = positive_artificials(tableau, form.variables)
        if artificials and all(cost.m >= 0 for cost in tableau.row0):
            # Ninguna variable puede bajar ya la suma de las artificiales.
            record("main", InfeasibleDecision(type="infeasible", artificials=[names[j] for j in artificials]))
            return finish("infeasible", tableau)

        entering = choose_entering(tableau, rule)
        if entering is None:
            break
        leaving = choose_leaving(tableau, entering.column)
        if leaving.row is None:
            decision = UnboundedDecision(
                type="unbounded",
                entering=names[entering.column],
                entering_column=entering.column,
                entering_cost=tableau.row0[entering.column].to_model(),
                entering_tie=[names[j] for j in entering.tied],
            )
            record("main", decision, leaving.ratios)
            return finish("unbounded", tableau)
        record("main", _pivot_decision("pivot", rule, tableau, names, entering, leaving), leaving.ratios)
        tableau, operations = pivot(tableau, leaving.row, entering.column)

    final = tableau
    alternate = find_alternate(final, form.variables)
    if alternate is None:
        record("main", OptimalDecision(type="optimal"))
        return finish("optimal", final)
    if alternate.tableau is None:
        decision = OptimalDecision(type="optimal")
        if alternate.ray_entering is not None:
            decision = OptimalDecision(type="optimal", alternate_entering=names[alternate.ray_entering])
        record("main", decision)
        return finish("optimal", final, alternate)

    for step, move in enumerate(alternate.pivots):
        # Después del primero se elige por menor subíndice, para no ciclar.
        decision = _pivot_decision(
            "alternate-pivot",
            rule if step == 0 else "bland",
            tableau,
            names,
            move.entering,
            move.leaving,
        )
        if step == 0:
            decision.first_optimal = True
        record("main" if step == 0 else "alternate", decision, move.leaving.ratios)
        tableau, operations = pivot(tableau, move.leaving.row, move.entering.column)
    record("alternate", OptimalDecision(type="alternate-optimal"))
    return finish("optimal", final, alternate)


# ---------------------------------------------------------------- reglas del método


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
    return Entering(column=candidates[0], tied=_only_ties(candidates))


def positive_artificials(tableau: Tableau, variables: list[Variable]) -> list[int]:
    """Columnas de las artificiales básicas con valor positivo."""
    return [
        column
        for column, value in zip(tableau.basis, tableau.rhs)
        if variables[column].kind == "artificial" and value > 0
    ]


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


def find_alternate(tableau: Tableau, variables: list[Variable]) -> Alternate | None:
    """Busca otra solución óptima a partir de un tablero óptimo.

    Solo pueden entrar no básicas con coeficiente 0 en el renglón 0, porque las
    demás empeoran Z. Si la razón mínima es 0 (degeneración) el punto no cambia,
    así que un coeficiente 0 no basta para decir que hay otro óptimo. Por eso se
    maximiza, entre esas columnas, la suma de las que están en 0: hay otro óptimo
    si y solo si esa suma puede crecer. La regla de Bland evita los ciclos.
    """
    allowed = [
        j for j, cost in enumerate(tableau.row0) if cost == 0 and variables[j].kind != "artificial"
    ]
    basic = set(tableau.basis)
    # Renglón auxiliar de «suma − (no básicas permitidas) = 0».
    auxiliary = [Fraction(0)] * len(tableau.row0)
    for j in allowed:
        if j not in basic:
            auxiliary[j] = Fraction(-1)

    pivots: list[AlternatePivot] = []
    while True:
        column = next((j for j in allowed if auxiliary[j] < 0), None)
        if column is None:
            return None
        leaving = choose_leaving(tableau, column)
        if leaving.row is None:
            return Alternate(
                pivots=[],
                tableau=None,
                ray=_decision_ray(tableau, column, variables),
                # Tras pivotes degenerados el rayo sale de otra base, no de la que se muestra.
                ray_entering=column if not pivots else None,
            )
        pivots.append(AlternatePivot(tableau, Entering(column, []), leaving))
        tableau, _ = pivot(tableau, leaving.row, column)
        if leaving.ratios[leaving.row] > 0:
            return Alternate(pivots=pivots, tableau=tableau, ray=None, ray_entering=None)
        factor = auxiliary[column]
        auxiliary = [value - factor * p for value, p in zip(auxiliary, tableau.rows[leaving.row])]


def _decision_ray(tableau: Tableau, column: int, variables: list[Variable]) -> list[Fraction]:
    """Cuánto cambia cada variable de decisión por unidad de la que entra."""
    change = {column: Fraction(1)}
    for basic, row in zip(tableau.basis, tableau.rows):
        change[basic] = -row[column]
    return [change.get(j, Fraction(0)) for j, v in enumerate(variables) if v.kind == "decision"]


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


# ---------------------------------------------------------------- solución

RESULT_KIND: dict[Relation, Literal["holgura", "exceso", "igualdad"]] = {
    "<=": "holgura",
    ">=": "exceso",
    "=": "igualdad",
}


def build_solution(problem: Problem, form: AugmentedForm, tableau: Tableau) -> Solution:
    """Lee la solución del tablero y la evalúa en el problema original.

    Z y los lados izquierdos se calculan con los datos que escribió el usuario, no
    con la forma estándar. Así Z queda con su signo aunque sea Min, y la holgura o
    el exceso corresponden a la relación original aunque el lado derecho fuera negativo.
    """
    basic_values = dict(zip(tableau.basis, tableau.rhs))
    # Las variables de decisión son las primeras columnas; las no básicas valen 0.
    values = [basic_values.get(j, Fraction(0)) for j in range(len(problem.objective))]

    constraints = []
    for index, constraint in enumerate(problem.constraints, start=1):
        lhs = _evaluate(constraint.coefficients, values)
        rhs = to_fraction(constraint.rhs)
        constraints.append(
            ConstraintResult(
                index=index,
                lhs=to_text(lhs),
                relation=constraint.relation,
                rhs=to_text(rhs),
                kind=RESULT_KIND[constraint.relation],
                amount=to_text(lhs - rhs if constraint.relation == ">=" else rhs - lhs),
            )
        )
    return Solution(
        variables=[
            VariableValue(name=variable.name, value=to_text(value))
            for variable, value in zip(form.variables, values)
        ],
        z=to_text(_evaluate(problem.objective, values)),
        constraints=constraints,
    )


def _evaluate(coefficients: list[float], values: list[Fraction]) -> Fraction:
    return sum((to_fraction(a) * x for a, x in zip(coefficients, values)), Fraction(0))


# ---------------------------------------------------------------- salida al contrato


def _pivot_decision(
    kind: Literal["pivot", "alternate-pivot"],
    rule: Rule,
    tableau: Tableau,
    names: list[str],
    entering: Entering,
    leaving: Leaving,
) -> PivotDecision:
    row, column = leaving.row, entering.column
    return PivotDecision(
        type=kind,
        rule=rule,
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
    tableau: Tableau, names: list[str], ratios: list[Fraction | None] | None, min_to_max: bool
) -> TableauModel:
    if ratios is None:
        ratios = [None] * len(tableau.rows)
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

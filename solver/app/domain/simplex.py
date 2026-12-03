"""Recorrido del método simplex sobre la forma estándar de la Gran M, con números exactos.

Cada iteración guarda su tablero, la base y la decisión que se toma en él: qué
variable entra, la prueba de la razón mínima, qué variable sale y el pivote. Al
final indica si el problema es infactible, no acotado, degenerado o tiene
óptimos múltiples.

El recorrido es el mismo para los dos métodos; solo cambia cómo se obtiene el
tablero de la base siguiente (`BaseChange`):

- `TableauPivoting` (Gran M): pivotea el tablero anterior y registra las operaciones de fila.
- `BasisInversion` (simplex revisado): reconstruye el tablero desde B⁻¹ de la base nueva.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Literal, Protocol, Union

from .problem import LinearProgram
from .solution import SolutionValues, read_solution
from .standard_form import AugmentedForm, Variable, build_standard_form
from .tableau import (
    Entering,
    Leaving,
    RowOperation,
    Rule,
    Tableau,
    choose_entering,
    choose_leaving,
    pivot,
    tableau_from_basis,
)

Status = Literal["optimal", "infeasible", "unbounded"]
Phase = Literal["main", "alternate"]


# Decisiones de cada iteración


@dataclass(frozen=True)
class PivotStep:
    """Entra `entering`, sale la fila `leaving.row` y se pivotea."""

    kind: Literal["pivot", "alternate-pivot"]
    rule: Rule
    entering: Entering
    leaving: Leaving
    first_optimal: bool = False
    """En el primer pivote alterno: el tablero desde el que se pivotea ya es óptimo."""


@dataclass(frozen=True)
class OptimalStep:
    """El tablero es óptimo: termina el recorrido o empieza la búsqueda de otro óptimo."""

    alternate: bool = False
    """True en el tablero de la segunda solución óptima."""
    ray_entering: int | None = None
    """Columna que crece sin cambiar Z cuando el otro óptimo es un rayo."""


@dataclass(frozen=True)
class InfeasibleStep:
    """Óptimo con alguna artificial positiva: el problema no tiene solución factible."""

    artificials: list[int]
    """Columnas de las artificiales que siguen positivas."""


@dataclass(frozen=True)
class UnboundedStep:
    """La variable que entra no tiene razón mínima: Z crece sin límite."""

    entering: Entering


Step = Union[PivotStep, OptimalStep, InfeasibleStep, UnboundedStep]


@dataclass(frozen=True)
class IterationRecord:
    """Un tablero del recorrido con sus razones y la decisión que se tomó en él."""

    index: int
    phase: Phase
    tableau: Tableau
    ratios: list[Fraction | None] | None
    operations: list[RowOperation] | None
    """Operaciones que llevaron al tablero; None en el primero y en el simplex revisado."""
    step: Step


# Resultado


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
    status: Status
    iterations: list[IterationRecord]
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

    @property
    def visited_bases(self) -> list[list[int]]:
        return [iteration.tableau.basis for iteration in self.iterations]


@dataclass(frozen=True)
class SimplexResult:
    """Recorrido y soluciones leídas del problema original."""

    run: SimplexRun
    solution: SolutionValues | None
    alternate_solution: SolutionValues | None


# Cambio de base (estrategia)


class BaseChange(Protocol):
    """Cómo se obtiene el primer tablero y el de la base siguiente."""

    def start(self, form: AugmentedForm) -> Tableau:
        """Tablero inicial, con la base de holguras y artificiales."""
        ...

    def advance(
        self, form: AugmentedForm, tableau: Tableau, row: int, column: int
    ) -> tuple[Tableau, list[RowOperation] | None]:
        """Tablero de la base en que `column` entra en la fila `row`, y las operaciones de fila si las hay."""
        ...


class TableauPivoting:
    """Gran M: pivotea el tablero completo y conserva las operaciones de fila."""

    def start(self, form: AugmentedForm) -> Tableau:
        return Tableau.initial(form)

    def advance(
        self, form: AugmentedForm, tableau: Tableau, row: int, column: int
    ) -> tuple[Tableau, list[RowOperation] | None]:
        return pivot(tableau, row, column)


class BasisInversion:
    """Simplex revisado: invierte la base nueva y recalcula el tablero desde B⁻¹."""

    def start(self, form: AugmentedForm) -> Tableau:
        return tableau_from_basis(form, form.basis)[0]

    def advance(
        self, form: AugmentedForm, tableau: Tableau, row: int, column: int
    ) -> tuple[Tableau, list[RowOperation] | None]:
        basis = list(tableau.basis)
        basis[row] = column
        return tableau_from_basis(form, basis)[0], None


def solve_big_m(problem: LinearProgram) -> SimplexResult:
    """Resuelve el problema por el método de la Gran M."""
    return _solve(problem, TableauPivoting())


def solve_revised(problem: LinearProgram) -> SimplexResult:
    """Resuelve el problema por el simplex revisado (misma forma estándar de la Gran M)."""
    return _solve(problem, BasisInversion())


def _solve(problem: LinearProgram, method: BaseChange) -> SimplexResult:
    run = run_simplex(build_standard_form(problem), method)
    return SimplexResult(
        run=run,
        solution=read_solution(problem, run.final) if run.status == "optimal" else None,
        alternate_solution=read_solution(problem, run.alternate) if run.alternate is not None else None,
    )


# Recorrido


@dataclass
class _Trace:
    """Lo que se acumula mientras se itera: tableros, degeneración y ciclos."""

    form: AugmentedForm
    iterations: list[IterationRecord] = field(default_factory=list)
    degenerate_iterations: list[int] = field(default_factory=list)
    cycle_detected_at: int | None = None
    seen: set[frozenset[int]] = field(default_factory=set)
    operations: list[RowOperation] | None = None
    """Operaciones que llevaron al tablero actual."""

    def observe(self, tableau: Tableau) -> Rule:
        """Anota degeneración y ciclos; tras el primer ciclo se cambia a la regla de Bland."""
        if 0 in tableau.rhs:
            self.degenerate_iterations.append(len(self.iterations))
        # La base se compara como conjunto: el orden de las filas no importa.
        base = frozenset(tableau.basis)
        if self.cycle_detected_at is None and base in self.seen:
            self.cycle_detected_at = len(self.iterations)
        self.seen.add(base)
        return "dantzig" if self.cycle_detected_at is None else "bland"

    def record(
        self,
        phase: Phase,
        tableau: Tableau,
        step: Step,
        ratios: list[Fraction | None] | None = None,
    ) -> None:
        self.iterations.append(
            IterationRecord(len(self.iterations), phase, tableau, ratios, self.operations, step)
        )

    def finish(self, status: Status, final: Tableau, alternate: Alternate | None = None) -> SimplexRun:
        return SimplexRun(
            form=self.form,
            status=status,
            iterations=self.iterations,
            final=final,
            degenerate=status == "optimal" and 0 in final.rhs,
            degenerate_iterations=self.degenerate_iterations,
            cycle_detected_at=self.cycle_detected_at,
            alternate=alternate.tableau if alternate else None,
            optimal_ray=alternate.ray if alternate else None,
        )


def run_simplex(form: AugmentedForm, method: BaseChange | None = None) -> SimplexRun:
    """Itera desde la base inicial hasta un óptimo o hasta ver que no existe."""
    method = method or TableauPivoting()
    trace = _Trace(form)
    tableau = method.start(form)
    while True:
        rule = trace.observe(tableau)

        artificials = positive_artificials(tableau, form.variables)
        if artificials and all(cost.m >= 0 for cost in tableau.row0):
            # Ninguna variable puede bajar ya la suma de las artificiales.
            trace.record("main", tableau, InfeasibleStep(artificials))
            return trace.finish("infeasible", tableau)

        entering = choose_entering(tableau, rule)
        if entering is None:
            return _finish_optimal(trace, method, tableau, rule)

        leaving = choose_leaving(tableau, entering.column)
        if leaving.row is None:
            trace.record("main", tableau, UnboundedStep(entering), leaving.ratios)
            return trace.finish("unbounded", tableau)

        trace.record("main", tableau, PivotStep("pivot", rule, entering, leaving), leaving.ratios)
        tableau, trace.operations = method.advance(form, tableau, leaving.row, entering.column)


def _finish_optimal(trace: _Trace, method: BaseChange, final: Tableau, rule: Rule) -> SimplexRun:
    """Registra el óptimo y, si hay otro, los pivotes que llevan a él."""
    alternate = find_alternate(final, trace.form.variables)
    if alternate is None or alternate.tableau is None:
        ray_entering = alternate.ray_entering if alternate else None
        trace.record("main", final, OptimalStep(ray_entering=ray_entering))
        return trace.finish("optimal", final, alternate)

    tableau = final
    for step, move in enumerate(alternate.pivots):
        # Después del primero se elige por menor subíndice, para no ciclar.
        decision = PivotStep(
            "alternate-pivot",
            rule if step == 0 else "bland",
            move.entering,
            move.leaving,
            first_optimal=step == 0,
        )
        trace.record("main" if step == 0 else "alternate", tableau, decision, move.leaving.ratios)
        tableau, trace.operations = method.advance(
            trace.form, tableau, move.leaving.row, move.entering.column
        )
    trace.record("alternate", tableau, OptimalStep(alternate=True))
    return trace.finish("optimal", final, alternate)


# Casos especiales


def positive_artificials(tableau: Tableau, variables: list[Variable]) -> list[int]:
    """Columnas de las artificiales básicas con valor positivo."""
    return [
        column
        for column, value in zip(tableau.basis, tableau.rhs)
        if variables[column].kind == "artificial" and value > 0
    ]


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
    auxiliary = _auxiliary_row(tableau, allowed)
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


def _auxiliary_row(tableau: Tableau, allowed: list[int]) -> list[Fraction]:
    """Renglón auxiliar de «suma − (no básicas permitidas) = 0»."""
    basic = set(tableau.basis)
    return [
        Fraction(-1) if j in allowed and j not in basic else Fraction(0) for j in range(len(tableau.row0))
    ]


def _decision_ray(tableau: Tableau, column: int, variables: list[Variable]) -> list[Fraction]:
    """Cuánto cambia cada variable de decisión por unidad de la que entra."""
    change = {column: Fraction(1)}
    for basic, row in zip(tableau.basis, tableau.rows):
        change[basic] = -row[column]
    return [change.get(j, Fraction(0)) for j, v in enumerate(variables) if v.kind == "decision"]

"""Pruebas de las iteraciones contra los ejemplos y de cada regla por separado."""

from fractions import Fraction
from types import SimpleNamespace

import pytest

from app.domain import simplex
from app.domain.rational import BigM
from app.domain.simplex import run_simplex
from app.domain.standard_form import build_standard_form
from app.domain.tableau import Tableau, choose_entering, choose_leaving, pivot
from app.mappers.iterations import iteration_model, operation_model
from app.mappers.problem import to_linear_program
from app.mappers.solution import solution_model
from app.schemas import Problem
from tests.stored_examples import EXAMPLES

F = Fraction


def solve(problem):
    return run_simplex(build_standard_form(to_linear_program(Problem.model_validate(problem))))


def iterations(run):
    """Iteraciones del recorrido escritas en el contrato."""
    return [iteration_model(record, run.form) for record in run.iterations]


def solve_big_m(problem: Problem) -> SimpleNamespace:
    """Soluciones de la Gran M escritas en el contrato."""
    result = simplex.solve_big_m(to_linear_program(problem))
    return SimpleNamespace(
        solution=solution_model(result.solution),
        alternate_solution=solution_model(result.alternate_solution),
    )


def make_tableau(row0, rows, rhs, basis):
    return Tableau(
        row0=[v if isinstance(v, BigM) else BigM(v) for v in row0],
        row0_rhs=BigM(),
        rows=[[F(v) for v in row] for row in rows],
        rhs=[F(v) for v in rhs],
        basis=basis,
    )


# Ejemplos


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_matches_stored_iterations(example):
    run = solve(example["problem"])
    actual = [i.model_dump(by_alias=True, exclude_unset=True) for i in iterations(run)]
    assert actual == example["response"]["bigM"]["iterations"]


OPTIMAL = [e for e in EXAMPLES if e["response"]["status"] == "optimal"]


@pytest.mark.parametrize("example", OPTIMAL, ids=[e["id"] for e in OPTIMAL])
def test_final_tableau_has_the_optimal_z(example):
    run = solve(example["problem"])
    z = -run.final.row0_rhs if run.form.min_to_max else run.final.row0_rhs
    assert z == F(example["response"]["solution"]["z"])


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_matches_stored_indicators(example):
    run = solve(example["problem"])
    expected = example["response"]
    assert run.status == expected["status"]
    assert run.multiple_optima == expected["multipleOptima"]
    assert run.degenerate == expected["degenerate"]
    assert run.degenerate_iterations == expected["bigM"]["degenerateIterations"]
    assert run.cycle_detected_at == expected["bigM"]["cycleDetectedAt"]
    assert (run.alternate is None) == (expected["alternateSolution"] is None)
    assert run.optimal_ray == expected["optimalRay"]


# Variable que entra


def test_enters_most_negative():
    tableau = make_tableau([-3, -5, 0], [[1, 1, 1]], [4], [2])
    assert choose_entering(tableau).column == 1


def test_m_decides_the_entering_variable():
    tableau = make_tableau([-1000, BigM(50, -1), 0], [[1, 1, 1]], [4], [2])
    assert choose_entering(tableau).column == 1


def test_entering_tie_uses_lowest_index():
    entering = choose_entering(make_tableau([-1, -5, -5, 0], [[1, 1, 1, 1]], [4], [3]))
    assert entering.column == 1
    assert entering.tied == [1, 2]


def test_equal_m_with_different_c_is_not_a_tie():
    entering = choose_entering(make_tableau([BigM(2, -3), BigM(1, -3), 0], [[1, 1, 1]], [4], [2]))
    assert entering.column == 1
    assert entering.tied == []


def test_no_negative_means_optimal():
    assert choose_entering(make_tableau([0, 2, BigM(-9, 1)], [[1, 1, 1]], [4], [0])) is None


# Razón mínima


def test_ratio_only_uses_positive_coefficients():
    leaving = choose_leaving(make_tableau([-1, 0, 0, 0], [[2, 1, 0, 0], [0, 0, 1, 0], [-1, 0, 0, 1]], [3, 1, 1], [1, 2, 3]), 0)
    assert leaving.ratios == [F(3, 2), None, None]
    assert leaving.row == 0
    assert leaving.tied == []


def test_leaving_tie_uses_lowest_index_not_first_row():
    leaving = choose_leaving(make_tableau([-1, 0, 0], [[1, 0, 1], [2, 1, 0]], [2, 4], [2, 1]), 0)
    assert leaving.row == 1
    assert leaving.tied == [1, 2]


def test_zero_rhs_gives_ratio_zero():
    leaving = choose_leaving(make_tableau([-1, 0, 0], [[1, 1, 0], [1, 0, 1]], [0, 5], [1, 2]), 0)
    assert leaving.row == 0
    assert leaving.ratios == [0, 5]


def test_no_positive_coefficients():
    leaving = choose_leaving(make_tableau([-1, 0], [[-1, 1]], [4], [1]), 0)
    assert leaving.row is None


# Pivoteo


def test_pivot_updates_tableau_and_records_operations():
    tableau = make_tableau([BigM(-3, -1), 0, 0], [[2, 1, 0], [0, 0, 1]], [8, 5], [1, 2])
    new, operations = pivot(tableau, 0, 0)
    assert new.rows == [[1, F(1, 2), 0], [0, 0, 1]]
    assert new.rhs == [4, 5]
    assert new.row0 == [0, BigM(F(3, 2), F(1, 2)), 0]
    assert new.row0_rhs == BigM(12, 4)
    assert new.basis == [0, 2]
    # La fila 2 ya tenía 0 en la columna: no se reporta operación.
    assert [operation_model(o).model_dump() for o in operations] == [
        {"kind": "scale", "target": 1, "source": 1, "factor": "1/2"},
        {"kind": "eliminate", "target": 0, "source": 1, "factor": {"c": "3", "m": "1"}},
    ]


def test_pivot_does_not_change_the_original():
    tableau = make_tableau([-1, 0], [[2, 1]], [8], [1])
    pivot(tableau, 0, 0)
    assert tableau == make_tableau([-1, 0], [[2, 1]], [8], [1])


# Casos especiales


def problem(sense, objective, *constraints):
    return {
        "sense": sense,
        "objective": objective,
        "constraints": [{"coefficients": a, "relation": r, "rhs": b} for a, r, b in constraints],
    }


def decision_values(run, tableau):
    value = dict(zip(tableau.basis, tableau.rhs))
    return [value.get(j, 0) for j, v in enumerate(run.form.variables) if v.kind == "decision"]


def test_infeasible_lists_only_positive_artificials():
    # R1 queda positiva; R2 queda básica con valor 0 y no se lista.
    run = solve(problem("max", [1, 1], ([1, 0], "=", 5), ([0, 1], "=", 0), ([1, 0], "<=", 3)))
    assert run.status == "infeasible"
    assert iterations(run)[-1].decision.artificials == ["R1"]
    assert run.degenerate is False


def test_infeasible_wins_over_unbounded_direction():
    """x2 podría crecer sin límite, pero ninguna solución cumple x1 >= 5 y x1 <= 3."""
    run = solve(problem("max", [0, 1], ([1, 0], ">=", 5), ([1, 0], "<=", 3)))
    assert run.status == "infeasible"


def test_unbounded_after_removing_artificials():
    run = solve(problem("max", [1, 1], ([1, -1], ">=", 2)))
    decision = iterations(run)[-1].decision
    assert run.status == "unbounded"
    assert decision.type == "unbounded"
    assert run.final.rhs and all(row.ratio is None for row in iterations(run)[-1].tableau.rows)
    assert run.multiple_optima is False


def test_unbounded_min():
    assert solve(problem("min", [-1, 0], ([0, 1], "<=", 4))).status == "unbounded"


def test_multiple_optima_give_two_points_with_the_same_z():
    run = solve(problem("max", [1, 1], ([1, 1], "<=", 4), ([1, 0], "<=", 3)))
    first, second = decision_values(run, run.final), decision_values(run, run.alternate)
    assert first != second
    assert sum(first) == sum(second) == 4
    assert [i.phase for i in run.iterations][-2:] == ["main", "alternate"]


def test_optimal_ray():
    run = solve(problem("max", [1, 0], ([1, 0], "<=", 4)))
    assert run.status == "optimal"
    assert run.multiple_optima is True
    assert run.alternate is None
    assert run.optimal_ray == [0, 1]
    assert iterations(run)[-1].decision.alternate_entering == "x2"


def test_degenerate_zero_cost_is_not_a_multiple_optimum():
    """En el óptimo hay un costo reducido 0, pero el único punto factible es (0, 0)."""
    run = solve(problem("max", [1, 0], ([1, 1], "<=", 0)))
    assert run.status == "optimal"
    assert run.degenerate is True
    assert run.multiple_optima is False
    assert iterations(run)[-1].decision.type == "optimal"


def test_alternate_found_after_degenerate_pivots():
    """El primer pivote alterno no mueve el punto; el segundo llega a otro óptimo."""
    run = solve(problem("max", [0, 0], ([1, -1], "<=", 0), ([1, 0], "<=", 3), ([0, 1], "<=", 5)))
    assert decision_values(run, run.final) != decision_values(run, run.alternate)
    assert [i.decision.type for i in iterations(run)] == [
        "alternate-pivot",
        "alternate-pivot",
        "alternate-optimal",
    ]
    assert [i.phase for i in run.iterations] == ["main", "alternate", "alternate"]


def test_artificial_at_zero_in_the_optimal_basis():
    """Igualdad repetida: una artificial sobra y queda básica con valor 0."""
    run = solve(problem("max", [1, 2], ([1, 1], "=", 4), ([2, 2], "=", 8)))
    assert run.status == "optimal"
    assert run.degenerate is True
    assert run.final.row0_rhs == 8


def test_bland_takes_the_first_negative():
    tableau = make_tableau([-1, -5, 0], [[1, 1, 1]], [4], [2])
    assert choose_entering(tableau, "bland").column == 0


# Solución


def dump(solution):
    return None if solution is None else solution.model_dump(by_alias=True)


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_matches_stored_solutions(example):
    result = solve_big_m(Problem.model_validate(example["problem"]))
    assert dump(result.solution) == example["response"]["solution"]
    assert dump(result.alternate_solution) == example["response"]["alternateSolution"]


def test_min_reports_the_original_z():
    result = solve_big_m(Problem.model_validate(problem("min", [2, 3], ([1, 1], ">=", 4))))
    assert result.solution.z == "8"


def test_negative_rhs_keeps_the_original_constraint():
    """−x1 >= −6 se reporta como la escribió el usuario, no como x1 <= 6."""
    result = solve_big_m(Problem.model_validate(problem("max", [1], ([-1], ">=", -6), ([1], "<=", 4))))
    first = result.solution.constraints[0]
    assert (first.lhs, first.relation, first.rhs) == ("-4", ">=", "-6")
    assert (first.kind, first.amount) == ("excess", "2")


def test_solution_is_exact():
    result = solve_big_m(Problem.model_validate(problem("max", [0.1, 0.2], ([0.3, 0.7], "<=", 0.1))))
    assert [v.value for v in result.solution.variables] == ["1/3", "0"]
    assert result.solution.z == "1/30"
    assert result.solution.constraints[0].amount == "0"


@pytest.mark.parametrize(
    "unsolvable",
    [
        problem("max", [1], ([1], ">=", 5), ([1], "<=", 3)),
        problem("max", [1], ([1], ">=", 5)),
    ],
    ids=["infeasible", "unbounded"],
)
def test_without_optimum_there_is_no_solution(unsolvable):
    result = solve_big_m(Problem.model_validate(unsolvable))
    assert result.solution is None
    assert result.alternate_solution is None

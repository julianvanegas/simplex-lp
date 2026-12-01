"""Pruebas de las iteraciones contra los ejemplos y de cada regla por separado."""

from fractions import Fraction

import pytest

from app.models import Problem
from app.rational import BigM
from app.simplex import Tableau, choose_entering, choose_leaving, pivot, run_simplex
from app.standard_form import build_standard_form
from tests.test_models import EXAMPLES

F = Fraction

# Casos especiales que se agregan en HU-04.
SPECIAL = {"multiples", "infactible", "no-acotado", "ciclado-beale"}
REGULAR = [e for e in EXAMPLES if e["id"] not in SPECIAL]


def solve(problem):
    return run_simplex(build_standard_form(Problem.model_validate(problem)))


def make_tableau(row0, rows, rhs, basis):
    return Tableau(
        row0=[v if isinstance(v, BigM) else BigM(v) for v in row0],
        row0_rhs=BigM(),
        rows=[[F(v) for v in row] for row in rows],
        rhs=[F(v) for v in rhs],
        basis=basis,
    )


# ---------------------------------------------------------------- ejemplos


@pytest.mark.parametrize("example", REGULAR, ids=[e["id"] for e in REGULAR])
def test_matches_stored_iterations(example):
    run = solve(example["problem"])
    actual = [i.model_dump(by_alias=True, exclude_unset=True) for i in run.iterations]
    assert actual == example["response"]["iterations"]


@pytest.mark.parametrize("example", REGULAR, ids=[e["id"] for e in REGULAR])
def test_final_tableau_is_the_last_iteration(example):
    run = solve(example["problem"])
    names = [v.name for v in run.form.variables]
    assert [names[j] for j in run.final.basis] == example["response"]["iterations"][-1]["basis"]
    z = -run.final.row0_rhs if run.form.min_to_max else run.final.row0_rhs
    assert z == F(example["response"]["solution"]["z"])


# ---------------------------------------------------------------- variable que entra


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


# ---------------------------------------------------------------- razón mínima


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


# ---------------------------------------------------------------- pivoteo


def test_pivot_updates_tableau_and_records_operations():
    tableau = make_tableau([BigM(-3, -1), 0, 0], [[2, 1, 0], [0, 0, 1]], [8, 5], [1, 2])
    new, operations = pivot(tableau, 0, 0)
    assert new.rows == [[1, F(1, 2), 0], [0, 0, 1]]
    assert new.rhs == [4, 5]
    assert new.row0 == [0, BigM(F(3, 2), F(1, 2)), 0]
    assert new.row0_rhs == BigM(12, 4)
    assert new.basis == [0, 2]
    # La fila 2 ya tenía 0 en la columna: no se reporta operación.
    assert [o.model_dump() for o in operations] == [
        {"kind": "scale", "target": 1, "source": 1, "factor": "1/2"},
        {"kind": "eliminate", "target": 0, "source": 1, "factor": {"c": "3", "m": "1"}},
    ]


def test_pivot_does_not_change_the_original():
    tableau = make_tableau([-1, 0], [[2, 1]], [8], [1])
    pivot(tableau, 0, 0)
    assert tableau == make_tableau([-1, 0], [[2, 1]], [8], [1])

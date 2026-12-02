"""HU-17: comparación entre la Gran M y el simplex revisado."""

from fractions import Fraction

import pytest

from app.comparison import build_comparison
from app.models import Problem
from app.simplex import solve_big_m
from app.solver import solve
from tests.test_models import EXAMPLES

RUBRIC_2 = {
    "sense": "min",
    "objective": [4, 1],
    "constraints": [
        {"coefficients": [3, 1], "relation": "=", "rhs": 3},
        {"coefficients": [4, 3], "relation": ">=", "rhs": 6},
        {"coefficients": [-1, -2], "relation": ">=", "rhs": -4},
    ],
}


def compare(data: dict):
    problem = Problem.model_validate(data)
    return build_comparison(problem, solve_big_m(problem))


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_both_methods_agree_on_every_example(example):
    comparison = compare(example["problem"])
    assert comparison.status == example["response"]["status"]
    assert comparison.same_status
    assert comparison.same_solution


def test_inverse_times_basis_is_identity():
    """B⁻¹ de cada iteración es de verdad la inversa de las columnas básicas de A."""
    problem = Problem.model_validate(RUBRIC_2)
    form = solve_big_m(problem).run.form
    names = [variable.name for variable in form.variables]
    for iteration in compare(RUBRIC_2).iterations:
        inverse = [[Fraction(value) for value in row] for row in iteration.inverse]
        basis = [names.index(name) for name in iteration.basis]
        size = len(basis)
        for i in range(size):
            for j in range(size):
                value = sum(inverse[i][k] * form.matrix[k][basis[j]] for k in range(size))
                assert value == (1 if i == j else 0)


def test_values_and_entering_column():
    comparison = compare(RUBRIC_2)
    first = comparison.iterations[0]
    # La base inicial es la identidad: x_B = b y B⁻¹ = I.
    assert first.values == ["3", "6", "4"]
    assert first.inverse == [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]]
    assert first.entering_column is not None and first.ratios is not None
    last = comparison.iterations[-1]
    assert last.decision.type == "optimal"
    assert last.entering_column is None
    # Z = 17/5 en el problema original, que es Min: se maximiza −Z = −17/5.
    assert last.objective.c == "-17/5" and last.objective.m == "0"
    assert comparison.solution is not None and comparison.solution.z == "17/5"


def test_reduced_costs_only_for_nonbasic_variables():
    for iteration in compare(RUBRIC_2).iterations:
        assert not {cost.var for cost in iteration.reduced_costs} & set(iteration.basis)


def test_api_includes_comparison():
    response = solve(Problem.model_validate(RUBRIC_2)).model_dump(mode="json", by_alias=True, exclude_unset=True)
    revised = response["revised"]
    assert revised["sameSolution"] is True
    assert {"basis", "basicCosts", "inverse", "values", "reducedCosts", "enteringColumn"} <= revised["iterations"][0].keys()

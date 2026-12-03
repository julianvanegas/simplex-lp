"""Comparación entre la Gran M y el simplex revisado."""

from fractions import Fraction

import pytest

from app.domain.comparison import compare_methods
from app.domain.simplex import solve_big_m, solve_revised
from app.mappers.methods import revised_model
from app.mappers.problem import to_linear_program
from app.schemas import Problem
from app.services.solve_service import solve
from tests.stored_examples import EXAMPLES

MINIMIZATION = {
    "sense": "min",
    "objective": [4, 1],
    "constraints": [
        {"coefficients": [3, 1], "relation": "=", "rhs": 3},
        {"coefficients": [4, 3], "relation": ">=", "rhs": 6},
        {"coefficients": [-1, -2], "relation": ">=", "rhs": -4},
    ],
}


def revised(data: dict):
    return revised_model(solve_revised(to_linear_program(Problem.model_validate(data))))


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_both_methods_agree_on_every_example(example):
    program = to_linear_program(Problem.model_validate(example["problem"]))
    big_m, revised_result = solve_big_m(program), solve_revised(program)
    comparison = compare_methods(big_m, revised_result)
    assert revised_result.run.status == example["response"]["status"]
    assert comparison.same_status
    assert comparison.same_solution


def test_inverse_times_basis_is_identity():
    """B⁻¹ de cada iteración es de verdad la inversa de las columnas básicas de A."""
    form = solve_big_m(to_linear_program(Problem.model_validate(MINIMIZATION))).run.form
    names = [variable.name for variable in form.variables]
    for iteration in revised(MINIMIZATION).iterations:
        inverse = [[Fraction(value) for value in row] for row in iteration.inverse]
        basis = [names.index(name) for name in iteration.basis]
        size = len(basis)
        for i in range(size):
            for j in range(size):
                value = sum(inverse[i][k] * form.matrix[k][basis[j]] for k in range(size))
                assert value == (1 if i == j else 0)


def test_values_and_entering_column():
    result = revised(MINIMIZATION)
    first = result.iterations[0]
    # La base inicial es la identidad: x_B = b y B⁻¹ = I.
    assert first.values == ["3", "6", "4"]
    assert first.inverse == [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]]
    assert first.entering_column is not None and first.ratios is not None
    last = result.iterations[-1]
    assert last.decision.type == "optimal"
    assert last.entering_column is None
    # Z = 17/5 en el problema original, que es Min: se maximiza −Z = −17/5.
    assert last.objective.c == "-17/5" and last.objective.m == "0"
    assert result.solution is not None and result.solution.z == "17/5"


def test_reduced_costs_only_for_nonbasic_variables():
    for iteration in revised(MINIMIZATION).iterations:
        assert not {cost.var for cost in iteration.reduced_costs} & set(iteration.basis)


def test_api_includes_both_methods_and_comparison():
    response = solve(Problem.model_validate(MINIMIZATION)).model_dump(mode="json", by_alias=True, exclude_unset=True)
    assert response["comparison"] == {"sameStatus": True, "sameSolution": True, "sameBases": True}
    assert response["bigM"]["solution"] == response["revised"]["solution"] == response["solution"]
    keys = {"basis", "basicCosts", "inverse", "values", "reducedCosts", "enteringColumn"}
    assert keys <= response["revised"]["iterations"][0].keys()

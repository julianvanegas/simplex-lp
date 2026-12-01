"""Los 7 problemas de ejemplo de la rúbrica (punto 5) con sus resultados esperados.

scipy solo se usa aquí, para verificar; nunca para producir resultados.
"""

import random

import pytest
from scipy.optimize import linprog

from app.models import Problem
from app.rational import to_fraction
from app.solver import solve


def make(sense, objective, *constraints):
    return Problem.model_validate(
        {
            "sense": sense,
            "objective": objective,
            "constraints": [{"coefficients": a, "relation": r, "rhs": b} for a, r, b in constraints],
        }
    )


P1 = make("max", [50, 80], ([2, 1], "<=", 100), ([1, 3], "<=", 90), ([0, 1], "<=", 40))
P2 = make("min", [4, 1], ([3, 1], "=", 3), ([4, 3], ">=", 6), ([-1, -2], ">=", -4))
P3 = make("max", [3, 2, 5], ([1, 2, 1], "<=", 430), ([3, 0, 2], "<=", 460), ([1, 4, 0], "<=", 420))
P4 = make("max", [1, 1], ([1, 1], "<=", 2), ([1, 1], ">=", 5))
P5 = make("max", [1, 1], ([1, -1], "<=", 1), ([-1, 1], "<=", 2))
P6 = make("max", [2, 4], ([1, 2], "<=", 5), ([1, 1], "<=", 4))
P7 = make("max", [3, 9], ([1, 4], "<=", 8), ([1, 2], "<=", 4))
RUBRIC = [P1, P2, P3, P4, P5, P6, P7]


def values(solution):
    return [v.value for v in solution.variables]


def assert_solution(response, expected_values, z):
    assert response.status == "optimal"
    assert values(response.solution) == expected_values
    assert response.solution.z == z
    assert response.iterations[-1].decision.type in ("optimal", "alternate-optimal")


# ---------------------------------------------------------------- los 7 problemas


def test_1_redundant_constraint():
    response = solve(P1)
    assert_solution(response, ["42", "16"], "3380")
    assert response.multiple_optima is False
    assert response.degenerate is False
    # La restricción 3 es redundante: le sobra holgura en el óptimo.
    assert [c.amount for c in response.solution.constraints] == ["0", "0", "24"]
    assert response.graphical.applicable is True


def test_2_minimization_with_artificials():
    response = solve(P2)
    assert_solution(response, ["2/5", "9/5"], "17/5")
    assert response.standard_form.min_to_max is True
    assert [c.flipped for c in response.standard_form.constraints] == [False, False, True]
    assert response.standard_form.initial_basis == ["R1", "R2", "S3"]
    assert [c.kind for c in response.solution.constraints] == ["igualdad", "exceso", "exceso"]


def test_3_three_variables():
    response = solve(P3)
    assert_solution(response, ["0", "100", "230"], "1350")
    assert response.graphical.applicable is False


def test_4_infeasible():
    response = solve(P4)
    assert response.status == "infeasible"
    assert response.iterations[-1].decision.type == "infeasible"
    assert response.iterations[-1].decision.artificials == ["R2"]
    assert response.solution is None


def test_5_unbounded():
    response = solve(P5)
    assert response.status == "unbounded"
    assert response.iterations[-1].decision.type == "unbounded"
    assert response.solution is None


def test_6_multiple_optima():
    response = solve(P6)
    assert response.multiple_optima is True
    assert response.solution.z == response.alternate_solution.z == "10"
    ends = {tuple(values(response.solution)), tuple(values(response.alternate_solution))}
    assert ends == {("0", "5/2"), ("3", "1")}


def test_7_degenerate():
    response = solve(P7)
    assert_solution(response, ["0", "2"], "18")
    assert response.degenerate is True
    assert len(response.iterations) - 1 in response.degenerate_iterations
    assert "0" in [row.rhs for row in response.iterations[-1].tableau.rows]
    assert response.multiple_optima is False


# ---------------------------------------------------------------- verificación con scipy


def check_with_scipy(problem):
    sign = -1 if problem.sense == "max" else 1
    upper, upper_rhs, equal, equal_rhs = [], [], [], []
    for constraint in problem.constraints:
        if constraint.relation == "=":
            equal.append(constraint.coefficients)
            equal_rhs.append(constraint.rhs)
        else:
            factor = 1 if constraint.relation == "<=" else -1
            upper.append([factor * a for a in constraint.coefficients])
            upper_rhs.append(factor * constraint.rhs)
    data = {
        "A_ub": upper or None,
        "b_ub": upper_rhs or None,
        "A_eq": equal or None,
        "b_eq": equal_rhs or None,
    }
    expected = linprog([sign * c for c in problem.objective], **data)
    response = solve(problem)

    status = {0: "optimal", 2: "infeasible", 3: "unbounded"}.get(expected.status)
    if status is None:  # «infactible o no acotado»: se distingue con objetivo cero
        feasible = linprog([0] * len(problem.objective), **data).status == 0
        status = "unbounded" if feasible else "infeasible"
    assert response.status == status
    if status == "optimal":
        assert float(to_fraction(response.solution.z)) == pytest.approx(sign * expected.fun, abs=1e-6)


@pytest.mark.parametrize("problem", RUBRIC, ids=[f"problema-{i}" for i in range(1, 8)])
def test_rubric_agrees_with_scipy(problem):
    check_with_scipy(problem)


@pytest.mark.parametrize("seed", range(150))
def test_random_problems_agree_with_scipy(seed):
    """Problemas al azar con los tres tipos de restricción y lados derechos negativos."""
    rng = random.Random(seed)
    n = rng.randint(1, 5)
    constraints = [
        ([rng.randint(-3, 9) for _ in range(n)], rng.choice(["<=", "<=", ">=", "="]), rng.randint(-5, 20))
        for _ in range(rng.randint(1, 5))
    ]
    check_with_scipy(make(rng.choice(["max", "min"]), [rng.randint(-5, 9) for _ in range(n)], *constraints))

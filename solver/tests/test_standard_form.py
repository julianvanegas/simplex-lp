"""Pruebas de la forma estándar contra los ejemplos y casos límite."""

from fractions import Fraction

import pytest

from app.domain import standard_form
from app.domain.rational import BigM
from app.mappers.problem import to_linear_program
from app.mappers.standard_form import standard_form_model
from app.mappers.values import big_m_value
from app.schemas import Problem
from tests.stored_examples import EXAMPLES


def build_standard_form(problem: Problem):
    return standard_form.build_standard_form(to_linear_program(problem))


def build(sense, objective, *constraints):
    return build_standard_form(
        Problem.model_validate(
            {
                "sense": sense,
                "objective": objective,
                "constraints": [
                    {"coefficients": coefficients, "relation": relation, "rhs": rhs}
                    for coefficients, relation, rhs in constraints
                ],
            }
        )
    )


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_matches_stored_standard_form(example):
    form = build_standard_form(Problem.model_validate(example["problem"]))
    assert standard_form_model(form).model_dump(by_alias=True) == example["response"]["standardForm"]


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_matches_first_tableau(example):
    """El renglón 0 sin artificiales y las filas son los del primer tablero guardado."""
    form = build_standard_form(Problem.model_validate(example["problem"]))
    tableau = example["response"]["bigM"]["iterations"][0]["tableau"]
    assert [big_m_value(v).model_dump() for v in form.row0] == tableau["objectiveRow"]["coefficients"]
    assert big_m_value(form.row0_rhs).model_dump() == tableau["objectiveRow"]["rhs"]
    assert [[str(v) for v in row] for row in form.matrix] == [row["coefficients"] for row in tableau["rows"]]
    assert [str(v) for v in form.rhs] == [row["rhs"] for row in tableau["rows"]]


def test_numbers_are_exact():
    form = build("min", [0.1, 0.2], ([0.3, 0.7], ">=", 0.6))
    numbers = [v for row in form.matrix for v in row] + form.rhs
    assert all(isinstance(v, Fraction) for v in numbers)
    assert form.matrix[0][:2] == [Fraction(3, 10), Fraction(7, 10)]


def test_columns_are_grouped_and_numbered_by_constraint():
    form = build("max", [1], ([1], "=", 1), ([1], ">=", 1), ([1], "<=", 1))
    assert [v.name for v in form.variables] == ["x1", "E2", "S3", "R1", "R2"]
    assert [form.variables[column].name for column in form.basis] == ["R1", "R2", "S3"]
    assert form.priced_out_rows == [1, 2]


def test_basic_columns_form_an_identity():
    form = build("min", [1, 1], ([1, 2], ">=", 4), ([3, 1], "=", 3), ([-1, 1], ">=", -2))
    for i, row in enumerate(form.matrix):
        assert [row[column] for column in form.basis] == [int(i == k) for k in range(len(form.basis))]
    assert all(form.row0[column] == 0 for column in form.basis)


@pytest.mark.parametrize(("relation", "normalized"), [("<=", ">="), (">=", "<="), ("=", "=")])
def test_negative_rhs_flips_the_constraint(relation, normalized):
    form = build("max", [1, 1], ([2, -3], relation, -4))
    constraint = standard_form_model(form).constraints[0]
    assert constraint.flipped is True
    assert constraint.original_relation == relation
    assert constraint.normalized_relation == normalized
    assert form.matrix[0][:2] == [-2, 3]
    assert form.rhs == [4]


@pytest.mark.parametrize("rhs", [0, -0.0])
def test_zero_rhs_is_not_flipped(rhs):
    form = build("max", [1], ([1], ">=", rhs))
    assert standard_form_model(form).constraints[0].flipped is False
    assert standard_form_model(form).constraints[0].rhs == "0"


def test_without_artificials_row0_does_not_change():
    form = build("max", [3, 5], ([1, 1], "<=", 4))
    assert form.priced_out_rows == []
    assert form.row0 == form.row0_before_pricing == [BigM(-3), BigM(-5), BigM()]
    assert form.row0_rhs == 0


def test_min_changes_the_objective_sign():
    form = build("min", [4, -1], ([1, 1], "<=", 4))
    assert standard_form_model(form).objective_target == "-Z"
    assert form.costs[:2] == [BigM(-4), BigM(1)]
    assert form.row0[:2] == [BigM(4), BigM(-1)]


def test_zero_coefficients():
    """Los ceros se omiten en las restricciones y se conservan en el objetivo."""
    model = standard_form_model(build("max", [0, 2], ([0, 0], "=", 0), ([0, 1], "<=", 3)))
    assert [t.var for t in model.constraints[0].terms] == ["R1"]
    assert [t.var for t in model.constraints[1].terms] == ["x2", "S2"]
    assert [t.var for t in model.objective] == ["x1", "x2", "R1"]

"""Pruebas del cálculo gráfico contra los ejemplos y casos límite del contrato."""

import pytest

from app.domain import graphical
from app.mappers.graphical import graphical_model
from app.mappers.problem import to_linear_program
from app.schemas import Problem
from tests.stored_examples import EXAMPLES


def build_graphical(problem: Problem):
    """Método gráfico del dominio escrito en el contrato."""
    return graphical_model(graphical.build_graphical(to_linear_program(problem)))

TWO_VARIABLE_EXAMPLES = [example for example in EXAMPLES if len(example["problem"]["objective"]) == 2]


@pytest.mark.parametrize("example", TWO_VARIABLE_EXAMPLES, ids=[example["id"] for example in TWO_VARIABLE_EXAMPLES])
def test_graphical_output_matches_stored_examples(example):
    result = build_graphical(Problem.model_validate(example["problem"]))
    serialized = result.model_dump(mode="json", by_alias=True)
    expected = example["response"]["graphical"]
    assert {key: serialized[key] for key in expected} == expected
    if result.applicable:
        assert result.status == example["response"]["status"]
        assert result.multiple_optima == example["response"]["multipleOptima"]


def test_graph_is_not_applicable_unless_there_are_two_variables():
    problem = Problem.model_validate(
        {
            "sense": "max",
            "objective": [1],
            "constraints": [{"coefficients": [1], "relation": "<=", "rhs": 2}],
        }
    )
    assert build_graphical(problem).model_dump(mode="json", by_alias=True) == {"applicable": False}


def test_unbounded_region_can_still_have_a_finite_optimum():
    problem = Problem.model_validate(
        {
            "sense": "max",
            "objective": [1, 0],
            "constraints": [{"coefficients": [1, 0], "relation": "<=", "rhs": 4}],
        }
    )
    result = build_graphical(problem)
    assert result.region_bounded is False
    assert result.objective_line.model_dump(mode="json", by_alias=True) == {"a": "1", "b": "0", "z": "4"}
    assert [vertex.label for vertex in result.vertices if vertex.optimal] == ["A"]


def test_unbounded_objective_has_view_bounds_and_cut_points():
    example = next(example for example in TWO_VARIABLE_EXAMPLES if example["id"] == "no-acotado")
    result = build_graphical(Problem.model_validate(example["problem"]))
    assert result.status == "unbounded"
    assert result.view_bounds.model_dump(mode="json", by_alias=True) == {"xMax": "24/5", "yMax": "6/5"}
    assert result.cut_points == result.region_polygon[-2:]
    assert len(result.cut_points) == 2


def test_multiple_optima_are_detected_from_adjacent_vertices():
    example = next(example for example in TWO_VARIABLE_EXAMPLES if example["id"] == "multiples")
    result = build_graphical(Problem.model_validate(example["problem"]))
    assert result.status == "optimal"
    assert result.multiple_optima is True
    assert [vertex.label for vertex in result.vertices if vertex.optimal] == ["C", "D"]


def test_equal_nonoptimal_adjacent_vertices_are_not_multiple_optima():
    problem = Problem.model_validate(
        {
            "sense": "max",
            "objective": [1, 0],
            "constraints": [{"coefficients": [1, 1], "relation": "<=", "rhs": 1}],
        }
    )
    result = build_graphical(problem)
    assert result.multiple_optima is False
    assert [vertex.label for vertex in result.vertices if vertex.optimal] == ["B"]


def test_infeasible_region_has_empty_clipped_polygon():
    example = next(example for example in TWO_VARIABLE_EXAMPLES if example["id"] == "infactible")
    result = build_graphical(Problem.model_validate(example["problem"]))
    assert result.status == "infeasible"
    assert result.region_empty is True
    assert result.region_polygon == []


def test_greater_equal_constraint_keeps_the_half_plane_not_only_its_boundary():
    problem = Problem.model_validate(
        {
            "sense": "max",
            "objective": [1, 0],
            "constraints": [{"coefficients": [1, 0], "relation": ">=", "rhs": 2}],
        }
    )
    result = build_graphical(problem)
    assert [point.model_dump(mode="json", by_alias=True) for point in result.region_polygon] == [
        {"x1": "2", "x2": "0"},
        {"x1": "12/5", "x2": "0"},
        {"x1": "12/5", "x2": "6/5"},
        {"x1": "2", "x2": "6/5"},
    ]


def test_parallel_contradictory_constraints_are_infeasible():
    problem = Problem.model_validate(
        {
            "sense": "max",
            "objective": [1, 1],
            "constraints": [
                {"coefficients": [1, 0], "relation": "<=", "rhs": 1},
                {"coefficients": [1, 0], "relation": ">=", "rhs": 2},
            ],
        }
    )
    result = build_graphical(problem)
    assert result.status == "infeasible"
    assert result.region_empty is True
    assert result.region_polygon == []


def test_unbounded_optimal_face_is_reported_as_multiple_optima():
    problem = Problem.model_validate(
        {
            "sense": "max",
            "objective": [0, 1],
            "constraints": [{"coefficients": [0, 1], "relation": "<=", "rhs": 1}],
        }
    )
    result = build_graphical(problem)
    assert result.status == "optimal"
    assert result.multiple_optima is True

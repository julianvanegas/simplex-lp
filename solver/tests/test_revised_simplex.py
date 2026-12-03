import pytest

from app.domain.simplex import solve_big_m, solve_revised
from app.mappers.iterations import iteration_model
from app.mappers.problem import to_linear_program
from app.schemas import Problem
from tests.stored_examples import EXAMPLES


def _iterations(run):
    return [iteration_model(record, run.form) for record in run.iterations]


def _iteration_snapshot(run):
    return [
        (
            iteration.phase,
            iteration.basis,
            iteration.decision.model_dump(mode="json", by_alias=True),
            iteration.tableau.model_dump(mode="json", by_alias=True),
        )
        for iteration in _iterations(run)
    ]


@pytest.mark.parametrize("example", EXAMPLES, ids=[example["id"] for example in EXAMPLES])
def test_revised_simplex_matches_big_m(example):
    problem = to_linear_program(Problem.model_validate(example["problem"]))
    revised = solve_revised(problem)
    big_m = solve_big_m(problem)

    assert revised.run.status == big_m.run.status
    assert revised.run.multiple_optima == big_m.run.multiple_optima
    assert revised.run.degenerate == big_m.run.degenerate
    assert revised.solution == big_m.solution
    assert revised.alternate_solution == big_m.alternate_solution
    assert _iteration_snapshot(revised.run) == _iteration_snapshot(big_m.run)

    for iteration in _iterations(revised.run):
        serialized = iteration.model_dump(mode="json", by_alias=True)
        assert set(serialized) == {"index", "phase", "tableau", "operations", "basis", "decision"}


def test_revised_iterations_record_the_current_basis_as_identity_columns():
    data = Problem.model_validate(
        {
            "sense": "max",
            "objective": [3, 5],
            "constraints": [
                {"coefficients": [1, 0], "relation": "<=", "rhs": 4},
                {"coefficients": [0, 2], "relation": "<=", "rhs": 12},
                {"coefficients": [3, 2], "relation": "<=", "rhs": 18},
            ],
        }
    )
    run = solve_revised(to_linear_program(data)).run
    column_by_name = {
        variable.name: column for column, variable in enumerate(run.form.variables)
    }

    for iteration in _iterations(run):
        for row_index, basic_name in enumerate(iteration.basis):
            row = iteration.tableau.rows[row_index].coefficients
            for other_name in iteration.basis:
                expected = "1" if other_name == basic_name else "0"
                assert row[column_by_name[other_name]] == expected

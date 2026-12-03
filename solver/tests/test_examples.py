"""El motor reproduce exactamente las respuestas guardadas de los 12 ejemplos.

Si una prueba falla porque el motor cambió a propósito, las respuestas se
actualizan a mano en `tests/data/examples.json`.
"""

import pytest

from app.schemas import Problem
from app.services.solve_service import solve
from tests.stored_examples import EXAMPLES

FIELDS = [
    "status",
    "multipleOptima",
    "degenerate",
    "standardForm",
    "solution",
    "alternateSolution",
    "optimalRay",
    "sensitivity",
    "bigM",
    "revised",
    "comparison",
]


def test_there_are_twelve_examples():
    assert len(EXAMPLES) == 12


@pytest.mark.parametrize("field", FIELDS)
@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_matches_stored_response(example, field):
    response = solve(Problem.model_validate(example["problem"]))
    actual = response.model_dump(by_alias=True, exclude_unset=True)
    assert actual[field] == example["response"][field]


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_matches_stored_graphical(example):
    response = solve(Problem.model_validate(example["problem"]))
    actual = response.model_dump(mode="json", by_alias=True, exclude_unset=True)["graphical"]
    assert actual == example["response"]["graphical"]

"""El motor reproduce exactamente las respuestas de los 12 ejemplos del sprint 1."""

import pytest

from app.models import Problem
from app.solver import solve
from tests.test_models import EXAMPLES

# La sensibilidad se agrega a esta lista cuando exista (HU-08).
FIELDS = [
    "status",
    "multipleOptima",
    "degenerate",
    "degenerateIterations",
    "cycleDetectedAt",
    "standardForm",
    "iterations",
    "solution",
    "alternateSolution",
    "optimalRay",
    "sensitivity",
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
    actual = solve(Problem.model_validate(example["problem"])).graphical.model_dump(by_alias=True)
    # El gráfico agrega campos opcionales que los ejemplos guardados no tienen.
    expected = example["response"]["graphical"]
    assert {key: actual[key] for key in expected} == expected

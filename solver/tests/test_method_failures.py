"""Si un método falla, el resultado sale del otro; si fallan los dos, la API responde 500."""

import pytest
from fastapi.testclient import TestClient

from app.api.errors import SOLVE_FAILED
from app.main import app
from app.services import solve_service
from tests.stored_examples import EXAMPLES

client = TestClient(app, raise_server_exceptions=False)

RESULT_FIELDS = [
    "status",
    "multipleOptima",
    "degenerate",
    "standardForm",
    "solution",
    "alternateSolution",
    "optimalRay",
    "sensitivity",
    "graphical",
]


def fail(*_args):
    raise RuntimeError("falla simulada")


@pytest.mark.parametrize("failed, kept", [("bigM", "revised"), ("revised", "bigM")])
@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_one_method_fails_and_the_other_gives_the_result(monkeypatch, example, failed, kept):
    monkeypatch.setattr(solve_service, "solve_big_m" if failed == "bigM" else "solve_revised", fail)
    response = client.post("/api/solve", json=example["problem"])
    assert response.status_code == 200
    body, expected = response.json(), example["response"]
    assert body[failed] is None
    assert body["comparison"] is None
    assert body[kept] == expected[kept]
    for field in RESULT_FIELDS:
        assert body[field] == expected[field], field


def test_a_method_also_fails_if_its_result_cannot_be_mapped(monkeypatch):
    monkeypatch.setattr(solve_service, "revised_model", fail)
    body = client.post("/api/solve", json=EXAMPLES[0]["problem"]).json()
    assert body["revised"] is None
    assert body["bigM"] is not None


def test_both_methods_fail(monkeypatch):
    monkeypatch.setattr(solve_service, "solve_big_m", fail)
    monkeypatch.setattr(solve_service, "solve_revised", fail)
    response = client.post("/api/solve", json=EXAMPLES[0]["problem"])
    assert response.status_code == 500
    assert response.json() == {"detail": SOLVE_FAILED}

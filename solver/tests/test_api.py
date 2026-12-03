import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas import SolveResponse
from app.services import solve_service
from tests.stored_examples import EXAMPLES

client = TestClient(app)

WYNDOR = {
    "sense": "max",
    "objective": [3, 5],
    "constraints": [
        {"coefficients": [1, 0], "relation": "<=", "rhs": 4},
        {"coefficients": [0, 2], "relation": "<=", "rhs": 12},
        {"coefficients": [3, 2], "relation": "<=", "rhs": 18},
    ],
}


def with_changes(**changes):
    return {**WYNDOR, **changes}


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_solve_matches_stored_response(example):
    """La respuesta HTTP es idéntica a la guardada para el ejemplo."""
    response = client.post("/api/solve", json=example["problem"])
    assert response.status_code == 200
    assert response.json() == example["response"]


def test_solve_sends_the_optimal_ray_as_text():
    body = {
        "sense": "max",
        "objective": [2, 0],
        "constraints": [{"coefficients": [2, -1], "relation": "<=", "rhs": 4}, {"coefficients": [1, 0], "relation": "<=", "rhs": 3}],
    }
    response = client.post("/api/solve", json=body).json()
    assert response["multipleOptima"] is True
    assert response["alternateSolution"] is None
    assert response["optimalRay"] == ["0", "1"]


def test_solve_returns_contract_json(monkeypatch):
    """La API devuelve en camelCase lo que entrega el motor."""
    stored = EXAMPLES[0]["response"]
    monkeypatch.setattr(solve_service, "solve", lambda problem: SolveResponse.model_validate(stored))
    response = client.post("/api/solve", json=WYNDOR)
    assert response.status_code == 200
    assert response.json() == stored


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (with_changes(sense="maximo"), "El sentido de la optimización (max o min) tiene un valor no permitido."),
        (with_changes(objective=[]), "El número de variables debe estar entre 1 y 20."),
        (with_changes(objective=[3, "abc"]), "El coeficiente de x2 en la función objetivo debe ser un número."),
        (with_changes(constraints=[]), "El número de restricciones debe estar entre 1 y 20."),
        (
            with_changes(constraints=[{"coefficients": [1], "relation": "<=", "rhs": 4}]),
            "La restricción 1 tiene 1 coeficientes, pero la función objetivo tiene 2 variables.",
        ),
        (
            with_changes(constraints=[{"coefficients": [1, 0], "relation": "<", "rhs": 4}]),
            "El tipo de restricción de la restricción 1 tiene un valor no permitido.",
        ),
        (
            with_changes(constraints=[{"coefficients": [1, 0], "relation": "<="}]),
            "Falta el lado derecho de la restricción 1.",
        ),
        (
            with_changes(constraints=[{"coefficients": [1, None], "relation": "<=", "rhs": 4}]),
            "El coeficiente de x2 en la restricción 1 debe ser un número.",
        ),
    ],
)
def test_invalid_problems_get_spanish_messages(body, message):
    response = client.post("/api/solve", json=body)
    assert response.status_code == 422
    assert response.json()["detail"] == message


def test_negative_rhs_is_solved():
    body = with_changes(constraints=[{"coefficients": [-1, -2], "relation": ">=", "rhs": -4}])
    response = client.post("/api/solve", json=body)
    assert response.status_code == 200
    assert response.json()["standardForm"]["constraints"][0]["flipped"] is True

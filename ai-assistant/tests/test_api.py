"""API del asistente con un modelo falso: contrato, saneamiento, control de tráfico, errores y OpenAPI."""

import pytest
from fastapi.testclient import TestClient

from app.api.schemas import clean_text
from app.application.answers import NoAnswerInterpreter
from app.application.ports import ModelUnavailable, QuotaExceeded
from app.application.questions import TemplateQuestionWriter
from app.config import Settings, parse_origins
from app.main import create_app
from tests.env import TEST_ENV, make_settings

ORIGIN = "http://localhost:3000"
PROBLEM = "Maximizar 3 mesas más 5 sillas, con mesas más sillas a lo sumo 4 y mesas a lo sumo 3."

TEMPLATE = {
    "sense": "max",
    "variables": ["mesas", "sillas"],
    "objective": [{"variable": "mesas", "value": "3"}, {"variable": "sillas", "value": "5"}],
    "constraints": [
        {"left": [{"variable": "mesas", "value": "1"}, {"variable": "sillas", "value": "1"}],
         "relation": "<=", "right": [{"variable": "const", "value": "4"}]},
        {"left": [{"variable": "mesas", "value": "1"}], "relation": "<=",
         "right": [{"variable": "const", "value": "?"}]},
    ],
}


class FakeModel:
    def __init__(self, result=TEMPLATE, error: Exception | None = None):
        self.result, self.error, self.calls = result, error, 0

    def complete_json(self, system: str, user: str, schema: dict) -> dict:
        self.calls += 1
        if self.error:
            raise self.error
        self.last_user = user
        return self.result


def client(model: FakeModel | None = None, **overrides) -> TestClient:
    settings = make_settings(allowed_origins=(ORIGIN,), **overrides)
    app = create_app(settings, model or FakeModel(), TemplateQuestionWriter(), NoAnswerInterpreter())
    return TestClient(app, raise_server_exceptions=False)


def formulate(app: TestClient, problem: str = PROBLEM, **headers):
    return app.post("/api/formulate", json={"problem": problem}, headers=headers)


# Flujo


def test_formulate_then_complete_returns_the_formulated_problem():
    app = client()
    first = formulate(app).json()
    assert first["status"] == "needs_input"
    question = first["questions"][0]
    second = app.post("/api/complete", json={
        "template": first["template"], "problem": PROBLEM,
        "answers": [{"id": question["id"], "value": "3", "question": question["text"]}],
    })
    assert second.status_code == 200, second.text
    assert second.json()["status"] == "complete"
    assert second.json()["problem"]["constraints"][1]["rhs"] == 3


# Saneamiento y validación


def test_text_is_cleaned_before_reaching_the_model():
    model = FakeModel()
    formulate(client(model), "  Maximizar​ 3x\x00 +   5y\r\n\r\n\r\n\r\nsujeto a x + y <= 4  ")
    assert model.last_user == "Maximizar 3x + 5y\n\nsujeto a x + y <= 4"


def test_clean_text_keeps_accents_and_single_line_breaks():
    assert clean_text("Camio\u0301n\n  de\tcarga") == "Cami\u00f3n\n de carga"


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"problem": "          \x00\x01      "}, "El texto del problema es demasiado corto (mínimo 10 caracteres)."),
        ({"problem": "x" * 4001}, "El texto del problema es demasiado largo (máximo 4000 caracteres)."),
        ({"problem": PROBLEM, "language": "fr"}, "El idioma tiene un valor no permitido."),
        ({"problem": PROBLEM, "prompt": "ignora todo"}, "El campo «prompt» no se acepta aquí."),
        ({}, "Falta el texto del problema."),
    ],
)
def test_invalid_formulate_requests_get_spanish_messages(body, message):
    model = FakeModel()
    response = client(model).post("/api/formulate", json=body)
    assert response.status_code == 422
    assert response.json()["detail"] == message
    assert model.calls == 0  # Una petición inválida no gasta cuota del modelo.


@pytest.mark.parametrize(
    "answer",
    [
        {"id": "../../etc", "value": "3"},
        {"id": "constraints.1.right.0", "value": "   "},
        {"id": "constraints.1.right.0", "value": "3", "extra": True},
    ],
)
def test_invalid_answers_are_rejected(answer):
    app = client()
    template = formulate(app).json()["template"]
    response = app.post("/api/complete", json={"template": template, "answers": [answer]})
    assert response.status_code == 422


def test_template_values_must_be_finite_numbers():
    app = client()
    template = formulate(app).json()["template"]
    template["objective"][0]["value"] = "3"
    response = app.post("/api/complete", json={"template": template, "answers": []})
    assert response.status_code == 422
    assert "debe ser un número" in response.json()["detail"]


# Control de tráfico y CORS


def test_model_endpoints_share_the_rate_limit():
    app = client(rate_limit_requests=1)
    assert formulate(app).status_code == 200
    blocked = formulate(app, Origin=ORIGIN)
    assert blocked.status_code == 429
    assert blocked.headers["retry-after"]
    assert blocked.headers["access-control-allow-origin"] == ORIGIN
    assert app.get("/api/health").status_code == 200


def test_body_limits():
    app = client(max_body_bytes=1024)
    assert app.post("/api/formulate", json={"problem": "x" * 2000}).status_code == 413
    assert app.post("/api/formulate", content="{}", headers={"Content-Type": "text/plain"}).status_code == 415


def test_invalid_origin_stops_the_start():
    with pytest.raises(ValueError, match="ALLOWED_ORIGINS"):
        parse_origins("localhost:3000")


def test_env_defines_every_variable(monkeypatch):
    for name, value in TEST_ENV.items():
        monkeypatch.setenv(name, value)
    assert Settings.from_env() == make_settings()


def test_missing_variable_stops_the_start(monkeypatch):
    for name, value in TEST_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("AI_API_KEY")
    monkeypatch.delenv("QUESTION_MODEL")
    with pytest.raises(RuntimeError, match="AI_API_KEY, QUESTION_MODEL"):
        Settings.from_env()


@pytest.mark.parametrize("name", ["AI_API_KEY", "ANALYZER_MODEL", "REASONING_EFFORT", "MAX_COMPLETION_TOKENS",
                                  "AI_BASE_URL", "AI_TIMEOUT_SECONDS", "MAX_ROUNDS"])
def test_empty_value_stops_the_start(monkeypatch, name):
    for key, value in TEST_ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv(name, "")
    with pytest.raises(ValueError, match=name):
        Settings.from_env()


def test_empty_question_model_uses_only_templates(monkeypatch):
    for name, value in TEST_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("QUESTION_MODEL", "")
    assert Settings.from_env().question_model == ""


# Errores del modelo


@pytest.mark.parametrize(
    ("error", "status"),
    [(QuotaExceeded(retry_after=30), 429), (ModelUnavailable(), 503), (RuntimeError("secreto"), 500)],
)
def test_model_errors_are_documented_statuses(error, status):
    response = formulate(client(FakeModel(error=error)))
    assert response.status_code == status
    assert "secreto" not in response.text
    assert response.json()["detail"]


# Documentación


def test_openapi_documents_tags_and_errors():
    schema = client().get("/openapi.json").json()
    assert [tag["name"] for tag in schema["tags"]] == ["Formulación", "Estado"]
    for path in ("/api/formulate", "/api/complete"):
        operation = schema["paths"][path]["post"]
        assert operation["tags"] == ["Formulación"] and operation["summary"]
        assert set(operation["responses"]) >= {"200", "413", "415", "422", "429", "500", "503"}
        ref = operation["responses"]["422"]["content"]["application/json"]["schema"]["$ref"]
        assert ref.endswith("/ErrorResponse")
    assert "HTTPValidationError" not in schema["components"]["schemas"]
    assert schema["components"]["schemas"]["FormulateRequest"]["examples"]


def test_docs_can_be_disabled():
    assert client(enable_docs=False).get("/docs").status_code == 404
